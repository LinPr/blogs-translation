# 用 ClickHouse 为 Bluesky 数据搭建 Medallion 架构

> 原文标题：Building a Medallion architecture for Bluesky data with ClickHouse
> 原文链接：https://clickhouse.com/blog/building-a-medallion-architecture-for-bluesky-json-data-with-clickhouse
> 发布日期：2024-12-18
> 原文作者：PME Team

---

## 核心要点

- 用 Jetstream API 采集 Bluesky 全量事件，21 天就攒下 **14.8 亿行**；`gcs()` 表函数直接查询，`count()` 耗时 72 秒、扫 205 GB。
- 数据自带四类质量问题：畸形 JSON、时间戳字段随事件类型漂移、未来时间戳与「早于 Bluesky 上线」的时间戳、以及最多相隔 **24 小时**的重复事件。
- Bronze 层用 **24.8 引入的 `JSON` 类型**加 `SKIP` 子句接住不确定结构，并用 `cityHash64` 对除 `time_us` 外的全部路径做 `dedup_hash`，`ReplacingMergeTree` 在后台合并时去重。
- Silver 层把「无限期去重」变成「**20 分钟分区内去重**」：`PARTITION BY toStartOfInterval(bluesky_ts, toIntervalMinute(20))`，配 24 小时 TTL 与 `ttl_only_drop_parts=1`，分区总数控制在 72 个以内。
- Gold 层用 **Refreshable Materialized View** 每 20 分钟搬一个「已经不再收新数据」的分区，并用 `do_not_merge_across_partitions_select_final=1` 把 `FINAL` 的开销限制在单分区内；代价是 Gold 固定滞后 40 分钟。
- 对 Gold 层再挂增量物化视图做预聚合后，同一个「统计事件类型 Top 10」查询从 **6.4 秒降到 0.042 秒**，快 150 倍以上。

## 导读

这是前一篇《用 ClickHouse 构建 Medallion 架构》的实战篇：把 Bronze/Silver/Gold 三层理论套到一份真实的、脏得很有代表性的数据上——Bluesky 的 Jetstream 事件流。文章的价值全在细节里：采样发现 42000 条 commit 事件的时间戳在未来、400 万条早于 Bluesky 上线时间；重复事件大部分落在 20 分钟窗口内，于是「去重窗口」这个设计就有了数据依据。三层之间靠物化视图衔接，而 Gold 层那个「怎么安全地搬一个分区」的四步判断逻辑，是全篇最值得细读的部分。读完你能拿到一套可直接复用的、用原生 ClickHouse 做分层清洗的完整 DDL。

## 背景：Bluesky 是什么

和整个数据社区一样，我们对 BlueSky 社交网络及其 API 最近的人气飙升感到兴奋——它让你能访问正在被发布的洪流般的内容。

这份数据集包含一条高流量的事件流，每秒有数千条 JSON 事件。我们觉得把数据开放给社区查询会是件有趣的事。

> **只对查询 Bluesky 数据感兴趣？**
> 只想尽快把 Bluesky 数据写入 ClickHouse 的用户，建议直接跳到[这里](/blog/building-a-medallion-architecture-for-bluesky-json-data-with-clickhouse#bronze-layer-for-raw-data)。示例分析查询与使用说明可以在[这里](/blog/building-a-medallion-architecture-for-bluesky-json-data-with-clickhouse#materialized-views-for-common-queries)找到。

在探索数据的过程中，我们意识到很多事件的时间戳畸形或不正确。数据集里还有大量重复。因此，我们不能只是导入数据就完事——得做点清理。

这正好是试验我们在[近期一篇博客](https://clickhouse.com/blog/building-a-medallion-architecture-with-clickhouse)里讨论过的 Medallion 架构的绝佳机会。本文会用一个实战例子把这些概念落到实处。

我们会构建一条工作流来应对这些挑战，把数据集组织成三个不同的层：Bronze、Silver 和 Gold。我们遵循 Medallion 架构的原则，并大量使用新发布的 `JSON` 类型。每一层都会在我们的演示环境 sql.clickhouse.com 上开放公共查询，读者可以亲自探索和操作结果。我们还准备了几个示例分析查询帮你[上手](https://sql.clickhouse.com/?query_id=8YAFPZQXXCGD75842UKE2W&)！

![Medallion_with_Bluesky_01_3caa10e174.png](https://clickhouse.com/uploads/Medallion_with_Bluesky_01_3caa10e174.png)

## Bluesky 是什么？

对社交媒体不那么活跃的读者来说，可能错过了 [Bluesky](https://bsky.app/profile/clickhouse.com) 的崛起——它目前每天新增近 **100 万**用户。Bluesky 是一个类似 X 的社交网络，但与之不同，它完全开源且去中心化！

Bluesky 构建在 [AT Protocol（ATProto）](https://docs.bsky.app/docs/advanced-guides/atproto)之上，是一个去中心化社交媒体平台，允许用户独立托管自己的内容。默认情况下，数据存放在 Bluesky Personal Data Server（PDS）上，但用户可以选择自己托管这些服务器（以及内容）。这种做法反映了向早期 Web 原则的回归——个人掌控自己的内容与连接，而不是依赖那些主导并拥有用户数据的中心化平台。

每个用户的数据都被管理在一个轻量的开源框架里，[用单个 SQLite 数据库承担存储](https://github.com/bluesky-social/atproto/pull/1705)。这套设计实现了互操作性，并确保内容所有权始终属于个人，即使某个中心化平台下线或改变政策。对底层架构及其演进感兴趣的读者，我们推荐这篇文章。

对我们来说最重要的是：和早年的 Twitter 一样，Bluesky 提供了免费实时获取事件（例如帖子）的途径，随着网络人气增长，这开启了一个潜在巨大的分析数据集。

## 读取 Bluesky 数据

为写入 Bluesky 数据，我们使用最近发布的 [Jetstream API](https://docs.bsky.app/blog/jetstream)，它通过提供 JSON 编码的流简化了 Bluesky 事件的消费。原始的 firehose 需要处理二进制 CBOR 数据和 CAR 文件，而 Jetstream 降低了复杂度，让开发实时应用的工程师更容易上手。这个 API 与我们的用例完美契合，让我们能从 Bluesky 帖子中每秒过滤并处理数千条事件，同时应对畸形数据与高重复率这类常见挑战。

在我们的实现里，我们连接一个公开的 Jetstream 实例，消费持续的 JSON 编码事件流用于写入。为此我们用一个简单的 bash 脚本处理来自 Jetstream 的实时 JSON 事件流。完整脚本见[这里](https://github.com/ClickHouse/sql.clickhouse.com/blob/main/load_scripts/bluesky/ingest.sh)。概括来说，它做了这些：

1. 在 GCS bucket 里检查最新的 `.csv.gz` 文件，提取其时间戳（用作游标），并用它从正确位置恢复 Jetstream 订阅。这保证了数据连续性并把重复降到最低。
2. 用 [`websocat`](https://github.com/vi/websocat) 工具连接 Jetstream API、订阅事件，并把 JSON 流管道给后续处理。`wantedCollections` 参数用于过滤出相关事件，`cursor` 保证增量获取，即 `websocat -Un --max-messages-rev $MAX_MESSAGES "$WS_URL/subscribe?wantedCollections=app.*&cursor=$cursor" > "$OUTPUT_FILE"`。
3. 把传入的 JSON 数据切成 50 万行的块，每块是一个文件，用最后的时间戳作为文件标识。我们用 [`clickhouse-local`](https://clickhouse.com/docs/en/operations/utilities/clickhouse-local) 把文件转成 CSV 并压缩成 `gz`，然后用 [`gsutil`](https://cloud.google.com/storage/docs/gsutil) 上传到 GCS bucket。

这个脚本运行在一个 [ClickHouse Docker 容器](https://github.com/ClickHouse/sql.clickhouse.com/blob/main/load_scripts/bluesky/Dockerfile)里，由 Google Cloud Run Job 每 3 分钟执行一次。

![Medallion_with_Bluesky_02_ce19c982eb.png](https://clickhouse.com/uploads/Medallion_with_Bluesky_02_ce19c982eb.png)

注意文件按「最后一条事件的时间戳」命名，因此天然有序。这对后续高效地增量读取 GCS bucket 至关重要。这个脚本也不保证能捕获所有 Bluesky 事件。

## 采样数据

在撰写本文时，我们采集了约 21 天，已捕获近 **15 亿**行事件。我们可以用 [gcs ClickHouse 函数](https://clickhouse.com/docs/en/sql-reference/table-functions/gcs)就地查询数据，确认原始行总数。

```sql
clickhouse-cloud :) SELECT count()
FROM gcs('https://storage.googleapis.com/pme-internal/bluesky/*.gz', '<HMAC KEY>', '<HMAC SECRET>', 'CSVWithNames')

┌────count()─┐
│ 1484500000 │ -- 1.48 billion
└────────────┘

1 row in set. Elapsed: 72.396 sec. Processed 1.48 billion rows, 205.07 GB (20.51 million rows/s., 2.83 GB/s.)
Peak memory usage: 4.85 GiB.
```

我们也可以用同一个函数采样数据，把每一行转成 `JSON` 类型，并用 `PrettyJSONEachRow` 格式得到可读结果。

```sql
SET allow_experimental_json_type = 1

SELECT data::'JSON' AS event
FROM gcs('https://storage.googleapis.com/pme-internal/bluesky/*.gz', '<GCS_HMAC_KEY>', '<GCS_HMAC_SECRET>', 'CSVWithNames')
LIMIT 1
FORMAT PrettyJSONEachRow

{
  "account": {
    "active": true,
    "did": "did:plc:kjealuouxn3l6v4byxh2fhff",
    "seq": "706717212",
    "time": "2024-11-27T18:00:02.429Z"
  },
  "did": "did:plc:kjealuouxn3l6v4byxh2fhff",
  "kind": "account",
  "time_us": "1732730402720719"
}

1 row in set. Elapsed: 0.233 sec.
```

上面的输出虽然能让我们一窥事件结构，但并未完整反映数据的复杂性、多变性与不一致性。`kind` 字段基本决定了后续结构，API 会给出 `commit`、`identity` 和 `account` 三类事件。这些事件类型的完整细节见[这里](https://skyware.js.org/docs/jetstream/enums/EventType/)，概括来说：

- `commit`：commit 事件表示某条记录的创建、更新或删除。它应占绝大多数事件，包括帖子、点赞和关注。
- `identity`：某个账号的身份被更新。
- `account`：某个账号的状态被更新。

等数据装进 Bronze 层之后，我们会进一步探索。

## Bluesky 数据的挑战

JetStream API 交付的 Bluesky 数据有一系列挑战，包括：

- **畸形 JSON**——我们偶尔会看到[畸形 JSON 事件](https://pastila.nl/?0008448f/c8bda6e9869af1babb8389390861fb18#epNRk1llYbYND/FcRwY60A==)。虽然罕见，但它们会中断整个文件的处理。我们用函数 `isValidJSON` 剔除它们，只让返回 1 的行进入 Bronze 层。
- **结构不一致**——虽然每个事件的采集时间戳是统一的（`time_us` 字段），但「事件发生时间」所在的 JSON 路径取决于事件类型。我们的工作流需要按条件抽出一个一致的时间戳列。简单分析表明：
    - `commit` 事件可用 `commit.record.createdAt`
    - `identity` 事件用 `identity.time`
    - `account` 事件用 `account.time`
- **未来时间戳或非法时间戳**——有些事件的时间戳在未来。例如在写作时采样，有 [4.2 万条 commit 事件](https://pastila.nl/?00213dff/a624b1222524486f6bc735071fdecad1#4rDoLclW6QnZLKtacqzhFA==)的时间在未来。另有[约 400 万条 commit 事件](https://pastila.nl/?0b5cf55d/7c388c221ef9e4b857666b3c8cd71f42#tyBLhpsHhwfgrBfKUxwu9A==)的时间戳早于[ Bluesky 作为服务上线](https://en.wikipedia.org/wiki/Bluesky)。
- **重复结构**——有些 JSON 里出现了看起来[深度递归的结构](https://pastila.nl/?001a2a93/571ae3faf9e5ca3d6036e98d78358eca#hcM3zAI7qhJoEh/UbZl/Jw==)。这产生了超过 [1800 条唯一 JSON 路径](https://pastila.nl/?00002557/56def99bbb09c1ada04fb11c03378608#vaw2ZWnNDGAlxg+eyH4M3g==)，其中大部分大概对内容没什么增益。
- **重复事件**——尽管我们努力维护游标，Jetstream API 仍会[产生重复](https://pastila.nl/?02904849/d7507aa69a1691971f6e446fdeede386#Sf9qbeSt5Y1+UUW7ROIYsw==)（内容完全相同，只有采集时间戳不同）。出乎意料的是，这些重复可以跨越很宽的时间范围——某些情况下相隔[长达 24 小时](https://pastila.nl/?002f3b9c/e66fb13bc906cdcd493d349089714468#HBoYIdgvgBenSMP/BlpxLQ==)。探索数据时的一个重要观察是：大多数重复发生在[ 20 分钟的时间窗口内](https://pastila.nl/?00d6750c/dfb434e2a1a7967544ff7da4e538647d#adr+P0WnnfTnxv+rz3PdNw==)。

以上并不构成数据质量问题的完整清单——我们还在不断发现新的挑战！不过出于示例目的和篇幅考虑，我们的 Medallion 工作流只聚焦上述几项。

## JSON 数据类型

JSON 在为 Bluesky 数据实现 Medallion 架构中扮演关键角色，它让系统能在 Bronze 层存储高度动态、半结构化的数据。ClickHouse 在 **24.8** 版本引入的新 JSON 数据类型，解决了[早期实现](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#challenge-1-true-column-oriented-storage)面临的关键挑战。

传统做法为每条 JSON 路径推断单一类型，往往导致类型强制或类型转换；ClickHouse 的 `JSON` 类型则不同，它把每条唯一路径、每种类型的值存进独立子列。这确保了高效存储、把不必要的 I/O 降到最低，并避免了查询期类型转换的陷阱。

![Medallion_with_Bluesky_03_fed469d780.png](https://clickhouse.com/uploads/Medallion_with_Bluesky_03_fed469d780.png)

例如，当两条 JSON 路径以不同类型插入时，ClickHouse 会把每种[具体类型的值存进各自独立的子列](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#storage-extension-for-dynamically-changing-data)。这些子列可以独立访问，把不必要的 I/O 降到最低。注意查询一个含多种类型的列时，其值仍会作为单一列式响应返回。

此外，通过[利用 offset 机制](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#dense-data-storage)，ClickHouse 确保这些子列保持稠密，不为缺失的 JSON 路径存储默认值。这最大化了压缩率，并进一步减少 I/O。

![Medallion_with_Bluesky_04_7e8743e550.png](https://clickhouse.com/uploads/Medallion_with_Bluesky_04_7e8743e550.png)

更进一步，该类型也不会因唯一 JSON 路径数量过多而产生子列爆炸问题。这对 Bluesky 数据尤为重要——不做过滤的话它有超过 1800 条唯一路径。注意这并不妨碍这些路径被存储；只是在超过限制后，新路径被存进单个共享数据列（并带有统计信息以加速查询）。

![Medallion_with_Bluesky_05_b1c1b69a07.png](https://clickhouse.com/uploads/Medallion_with_Bluesky_05_b1c1b69a07.png)

这种对 JSON 的优化处理，确保像 Bluesky 这样复杂的半结构化数据集能高效存储在架构的 Bronze 层。想了解这个新列类型实现细节的读者，我们推荐阅读我们[这篇详细的博客](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)。

> 💡 **译注**：这里的关键取舍是「按路径 × 类型开子列」。传统方案要么把整条 JSON 存成一个 String（读一个字段也要解整条），要么为每条路径推断一个统一的公共类型（丢失类型精度）。按「路径 × 具体类型」拆列之后，`data.commit.collection` 这种热点字段的读取就变成了纯列扫描，而且不同类型不会互相污染；代价是路径种类越多、元数据文件越多，所以才需要 `max_dynamic_paths` 与共享数据列兜底——Bluesky 的 1800 条路径正是这套兜底机制存在的理由。

## Bronze 层：原始数据

虽然 Bronze 层的原始定义不鼓励任何过滤或变换，但我们在这里没那么教条——我们认为最小限度的、非破坏性的过滤与数据变换，对问题排查、以及让数据未来可重放是有用的。至于变换，我们建议只用[物化列](https://www.youtube.com/watch?v=3H-_pwSp34I)能实现的那些，如下方 Bronze 层 schema 所示：

```sql
CREATE TABLE bluesky.bluesky_raw
(
	`data` JSON(SKIP `commit.record.reply.root.record`, SKIP `commit.record.value.value`),
	`_file` LowCardinality(String),
	`kind` LowCardinality(String) MATERIALIZED getSubcolumn(data, 'kind'),
	`scrape_ts` DateTime64(6) MATERIALIZED fromUnixTimestamp64Micro(CAST(getSubcolumn(data, 'time_us'), 'UInt64')),
	`bluesky_ts` DateTime64(6) MATERIALIZED multiIf(getSubcolumn(data, 'kind') = 'commit', parseDateTime64BestEffortOrZero(CAST(getSubcolumn(data, 'commit.record.createdAt'), 'String')), getSubcolumn(data, 'kind') = 'identity', parseDateTime64BestEffortOrZero(CAST(getSubcolumn(data, 'identity.time'), 'String')), getSubcolumn(data, 'kind') = 'account', parseDateTime64BestEffortOrZero(CAST(getSubcolumn(data, 'account.time'), 'String')), toDateTime64(0, 6)),
	`dedup_hash` String MATERIALIZED cityHash64(arrayFilter(p -> ((p.1) != 'time_us'), JSONExtractKeysAndValues(CAST(data, 'String'), 'String')))
)
ENGINE = ReplacingMergeTree
PRIMARY KEY (kind, bluesky_ts)
ORDER BY (kind, bluesky_ts, dedup_hash)
```

关于这份 schema 的几点重要说明：

- **JSON 类型**——`data` 列使用新的 `JSON` 类型，包含整个事件。我们用 [`SKIP` 子句把特定路径排除在 JSON 之外](https://clickhouse.com/docs/en/sql-reference/data-types/newjson)，分析表明正是这些路径造成了前面提到的结构重复。
- **保留元数据**——`_file` 列会记录该行来自哪个文件。
- **物化列**——其余列都是物化列，在插入时从 `data` 列计算得出。`scrape_ts` 是事件交付的时间，从 JSON 字段 `time_us` 提取。`kind` 列描述事件类型，如前所述。`bluesky_ts` 列执行条件逻辑，按 `kind` 提取事件时间戳——这解决了结构不一致的问题，确保所有事件都有一致的时间戳。最后，我们在 `dedup_hash` 列计算事件的哈希。为此我们用函数 `JSONExtractKeysAndValues` 生成一个包含全部 JSON 路径及其值的数组，排除 `time_us`（它在重复事件之间不同）。`cityHash64` 函数消费这个数组，产出一个唯一哈希。
- **ReplacingMergeTree**——这里用 [ReplacingMergeTree 引擎](https://clickhouse.com/docs/en/guides/replacing-merge-tree)来消除共享同一排序键值（`ORDER BY`）的重复条目，去重在后台合并时异步发生。这些合并发生在不确定的时刻，无法直接控制——因此去重只是最终一致的。在我们的 schema 里，`ORDER BY` 键包含 `kind` 和 `bluesky_ts`，既能高效读取，又通过把相似属性的行聚在一起保证强压缩。我们把 `dedup_hash` 追加在后面以唯一标识行用于去重，但不把它放进 `PRIMARY KEY`。后一种配置是一种优化，避免把 `dedup_hash` 的索引加载进内存——这是合理的选择，因为我们不直接按哈希查询。关于 ReplacingMergeTree 的详细指南见[这里](https://clickhouse.com/docs/en/guides/replacing-merge-tree)。

我们的 Bronze 层通过物化列做最少的数据变换，同时提供去重能力。重要的是，这里选 ReplacingMergeTree 是可选的，与后续层解耦。用户可能更愿意用标准 MergeTree 来检查重复。我们的选择主要出于压缩存储开销的考虑。

### 从对象存储写入数据

![Medallion_with_Bluesky_06_6f7832a7a4.png](https://clickhouse.com/uploads/Medallion_with_Bluesky_06_6f7832a7a4.png)

如上所述，我们的写入 pipeline 用 [`websocat`](https://github.com/vi/websocat) 工具从 JetStream API 流式取数，把事件存成 Google Cloud Storage（GCS）里的 `.csv.gz` 文件。这个中间步骤有几个好处：支持数据重放、保留原始数据的副本，并且与很多用户从对象存储写入数据的方式一致。

为把这些文件从 GCS 读进 Bronze 表 `bluesky_raw`，我们使用 [S3Queue 表引擎](https://clickhouse.com/docs/en/engines/table-engines/integrations/s3queue)。该引擎从兼容 S3 的对象存储读取数据，自动处理加入 bucket 的新文件，并通过物化视图插入指定表。创建这张表需要一点 DDL：

```sql
CREATE TABLE bluesky.bluesky_queue
(
	`data` Nullable(String)
)
ENGINE = S3Queue('https://storage.googleapis.com/pme-internal/bluesky/*.gz', '<HMAC_KEY>', '<HMAC_SECRET>', 'CSVWithNames')
SETTINGS mode = 'ordered', s3queue_buckets = 30, s3queue_processing_threads_num = 10;
```

注意我们如何指定包含 gzip 文件的 GCS bucket，以及如何通过 schema 声明把每一行定义为一个 String。重要的是，我们通过设置 `mode = 'ordered'` 启用了「有序模式」。这强制文件按字典序处理，保证顺序写入。代价是按更早排序加入的文件会被忽略，但换来了高效增量处理，并避免了文件没有天然顺序时所需的大规模集合差分。

> 我们前面用时间戳给文件命名，确保数据按顺序处理，且新文件能被 S3Queue 表引擎快速识别。

我们用来加载数据的 [sql.clickhouse.com](http://sql.clickhouse.com) 环境有三个节点，每个 60 vCPU。`s3queue_processing_threads_num` 设置的是每台服务器上用于文件处理的线程数。此外，有序模式还引入了 `s3queue_buckets` 设置。按[官方建议](https://clickhouse.com/docs/en/engines/table-engines/integrations/s3queue#ordered-mode)，我们把它设成副本数（3）乘以处理线程数（10）。

要从这个队列消费行，我们需要挂一个增量物化视图。这个视图从队列读取，对行执行一条 `SELECT` 语句，结果送往 Bronze 层表 `bluesky_raw`。

```sql
CREATE MATERIALIZED VIEW bluesky.bluesky_mv TO bluesky.bluesky_raw
(
	`data` Nullable(String)
)
AS SELECT
	data,
	_file
FROM bluesky.bluesky_queue
WHERE isValidJSON(data) = 1
```

注意我们在这层做了基础过滤，通过 `isValidJSON(data) = 1` 只把合法 JSON 的行送进 Bronze 表，并带上元数据列 `_file`，确保每行都能追溯到来源 gzip 文件。

### 把 Bluesky 直接流进 ClickHouse

注意 ClickHouse 可以通过 JSON 输入格式直接流式写入，[我们的 CTO Alexey Milovidov 最近演示过](https://www.youtube.com/watch?v=jmVxfGEN0QQ&feature=youtu.be)。这可以通过组合 `JSON` 数据类型与 JSON 输入格式实现。例如：

```bash
websocat -n "wss://jetstream1.us-east.bsky.network/subscribe?wantedCollections=app.*" | pv -l | split -l 1000 --filter='clickhouse-client --host sql-clickhouse.clickhouse.com --secure --password "<password>" --query "INSERT INTO bluesky.bluesky_raw (data) FORMAT JSONAsObject"'
```

### ClickHouse Cloud 的 ClickPipes

虽然 S3Queue 表引擎能让我们从对象存储把数据流进 ClickHouse，但它确实有局限。除了被限制在兼容 S3 的存储上，它只提供 at-least-once 语义。ClickHouse Cloud 用户可能更愿意用 ClickPipes——一个托管的写入服务，提供 exactly-once 语义、支持更多数据源（例如 Kafka），并把写入资源与集群解耦。通过引导式向导，可以用最小配置替换上面架构里的 S3Queue。

### 查询 Bronze 层

虽然我们不建议把 Bronze 表暴露给下游消费者，但我们选择的排序键确实能让我们高效地探索数据、发现进一步的质量问题，或在需要时把数据重放到后续层。

我们提到过 ReplacingMergeTree 在合并时用 `ORDER BY` 列的值作为唯一标识识别重复行，只保留版本最高的那条。不过这仅提供最终一致性——它不保证行一定被去重，你不应依赖它。要得到正确答案，用户需要把后台合并与查询期去重、删除标记移除结合起来。这可以通过 `FINAL` 运算符实现。它带来资源开销，会负面影响查询性能——这是我们不建议把 Bronze 表暴露给消费者的另一个原因。

我们在上面的查询里省略了 `FINAL` 运算符，接受数据探索场景下少量重复的存在。commit 事件占数据的大多数：

```sql
SELECT kind, formatReadableQuantity(count()) AS c
FROM bluesky_raw
GROUP BY kind
FORMAT PrettyCompactMonoBlock
┌─kind─────┬─c──────────────┐
│ commit   │ 614.55 million │
│ account  │ 1.72 million   │
│ identity │ 1.70 million   │
└──────────┴────────────────┘

3 rows in set. Elapsed: 0.124 sec. Processed 617.97 million rows, 617.97 MB (5.00 billion rows/s., 5.00 GB/s.)
Peak memory usage: 139.03 MiB.
```

在这些 commit 事件内部，我们可以用 [JSON 类型路径语法](https://clickhouse.com/docs/en/sql-reference/data-types/newjson#reading-json-paths-as-subcolumns)检查事件类型：

```sql
SELECT
	data.commit.collection AS collection,
	count() AS c,
	uniq(data.did) AS users
FROM bluesky_raw
WHERE kind = 'commit'
GROUP BY ALL
ORDER BY c DESC
LIMIT 10
FORMAT PrettyCompactMonoBlock

┌─collection───────────────┬─────────c─┬───users─┐
│ app.bsky.feed.like   	   │ 705468149 │ 7106516 │
│ app.bsky.graph.follow	   │ 406406091 │ 8629730 │
│ app.bsky.feed.post   	   │ 137946245 │ 4323265 │
│ app.bsky.feed.repost 	   │  90847077 │ 2811398 │
│ app.bsky.graph.block 	   │  25277808 │ 1523621 │
│ app.bsky.graph.listitem  │   8464006 │  166002 │
│ app.bsky.actor.profile   │   8168943 │ 4083558 │
│ app.bsky.graph.listblock │	643292 │  216695 │
│ app.bsky.feed.threadgate │	559504 │   94202 │
│ app.bsky.feed.postgate   │	275675 │   38790 │
└──────────────────────────┴───────────┴─────────┘

10 rows in set. Elapsed: 19.923 sec. Processed 1.38 billion rows, 122.00 GB (69.50 million rows/s., 6.12 GB/s.)
Peak memory usage: 1003.91 MiB.
```

可以看到，绝大多数事件是点赞和关注，这在意料之中。

## Silver 层：干净数据

Silver 层代表 Medallion 工作流的下一阶段，把 Bronze 层的原始数据变换成更一致、结构更好的形态。这层处理数据质量问题，做更多过滤、统一 schema、执行变换，并确保所有重复都被移除。在 ClickHouse 里，我们通常看到 Bronze 表被直接映射为 Silver 等价表。

我们知道重复事件会有相同的 `bluesky_ts`（以及其他列），只有 `scrape_ts` 不同，而后者可能晚得多——尽管前面已经确认大多数[重复发生在 20 分钟窗口内](https://pastila.nl/?00d6750c/dfb434e2a1a7967544ff7da4e538647d#adr+P0WnnfTnxv+rz3PdNw==)。为确保没有重复数据流入 Gold 层，我们在 Silver 层引入**有限去重窗口**的概念。事件会按 `bluesky_ts` 值相对于当前时间的偏移被分配进不同的去重窗口。这些「窗口」会定期刷入 Gold 层，并保证每个事件只传输一份。

这些去重窗口意味着我们不需要在无限期区间上去重。这能节省大量资源，也让问题更可控——如下所示，这在 ClickHouse 里可以高效实现。

![Medallion_with_Bluesky_07_b5491ba977.png](https://clickhouse.com/uploads/Medallion_with_Bluesky_07_b5491ba977.png)

把事件分配进去重窗口（窗口跟踪实时时间并定期刷出）依赖于数据及时送达、没有明显延迟。

通过查询 Bronze 表我们可以确认：

- 90% 的事件，其 `bluesky_ts` [距离到达时间在 20 分钟以内](https://pastila.nl/?0102378d/242240b7ac7225004a0fa4e522db8837#UdkLeR2XIumBfqtVW+apmg==)（就 Bronze 层而言）。这里我们假设「到达时间」是从 GCS 文件名中提取的时间。这依赖于：
    - 每次处理 100 万条消息不会引入明显延迟。
    - 从 S3Queue 处理与读取的时间不显著。我们可以用系统表检查这个处理时间。
    - 从文件名提取的时间接近上传时间。我们可以通过查询 GCS 确认。
- 对超过 94% 的事件，[ `scrape_ts` 与 `bluesky_ts` 的差小于 20 分钟](https://pastila.nl/?00fb6091/f95b30a064eeeeec2391be4adc57470b#gx+UbwZj1usY4sPyTRCPEg==)（[90% 的情况下甚至小于 10 秒](https://pastila.nl/?0721a811/bc9f93d3cf93c52579d0cc658d893a55#ANCrjF+T3stZryoFv6FuSQ==)）。这意味着 `scrape_ts` 相对到达时间也没有明显延迟。

知道事件通常在 `bluesky_ts` 之后 20 分钟内送达，我们就能可靠地在 Silver 层创建去重窗口。做法是在 ClickHouse 里为每 20 分钟一个区间创建一个分区——一个分区实际上就等于一个窗口。事件按落入的区间被分配到对应分区，使用函数 `toStartOfInterval(bluesky_ts, toIntervalMinute(20))`。得到的 Silver 表 schema：

```sql
CREATE TABLE bluesky.bluesky_dedup
(
	`data` JSON(SKIP `commit.record.reply.root.record`, SKIP `commit.record.value.value`),
	`kind` LowCardinality(String),
	`scrape_ts` DateTime64(6),
	`bluesky_ts` DateTime64(6),
	`dedup_hash` String
)
ENGINE = ReplacingMergeTree
PARTITION BY toStartOfInterval(bluesky_ts, toIntervalMinute(20))
ORDER BY dedup_hash
TTL toStartOfMinute(bluesky_ts) + toIntervalMinute(1440) SETTINGS ttl_only_drop_parts=1
```

虽然我们用的是 ReplacingMergeTree，但我们会自己在每个分区内去重，即合并只会在分区内发生。注意我们用[ TTL 让数据过期](https://clickhouse.com/docs/en/guides/developer/ttl)，超过 1440 秒（24 小时）后失效。设置 `ttl_only_drop_parts=1` 确保只有当一个 part 里所有行都过期时才丢弃该 part。

> 分区数量过多会导致 part 数量庞大，进而影响查询性能并引发[「Too many parts」错误](https://clickhouse.com/docs/en/knowledgebase/exception-too-many-parts)。我们通过只在 Silver 表里保留一天的分区（共 72 个）来缓解，用 [TTL 规则](https://clickhouse.com/docs/en/guides/developer/ttl)让更早的数据过期。

### 用于过滤的增量物化视图

对 Bronze 数据应用过滤与去重规则时，用户常把负面匹配保留下来送到死信表做进一步分析。由于我们计划定期把 Silver 层最近的分区送到 Gold 层，我们不希望事件来得太晚。因此，也为了演示死信队列原则，我们会把 Bronze 层中 `scrape_ts` 与 `bluesky_ts` 差大于 20 分钟的事件送到死信队列。延迟小于该阈值的事件会被插入 Silver 表中对应的分区。

为此我们使用两个增量物化视图。每个视图对插入 `bluesky_raw` Bronze 表的行执行一条 `SELECT`，把结果分别送往死信队列或 `bluesky_dedup` Silver 表。两个视图除了目标表不同，区别只在过滤条件。

![Medallion_with_Bluesky_08_2463687143.png](https://clickhouse.com/uploads/Medallion_with_Bluesky_08_2463687143.png)

用于把行送往 Silver 表的视图：

```sql
CREATE MATERIALIZED VIEW bluesky.bluesky_dedup_mv TO bluesky.bluesky_dedup
(
	`data` JSON,
	`kind` LowCardinality(String),
	`scrape_ts` DateTime64(6),
	`bluesky_ts` DateTime64(6),
	`dedup_hash` String
)
AS SELECT
	data,
	kind,
	scrape_ts,
	bluesky_ts,
	dedup_hash
FROM bluesky.bluesky_raw
WHERE abs(timeDiff(scrape_ts, bluesky_ts)) < 1200
```

死信队列表的 schema 及其关联物化视图：

```sql
CREATE TABLE bluesky.bluesky_dlq
(
	`data` JSON(SKIP `commit.record.reply.root.record`, SKIP `commit.record.value.value`),
	`kind` LowCardinality(String),
	`scrape_ts` DateTime64(6),
	`bluesky_ts` DateTime64(6),
	`dedup_hash` String
)
ENGINE = MergeTree
ORDER BY (kind, scrape_ts)

CREATE MATERIALIZED VIEW bluesky.bluesky_dlq_mv TO bluesky.bluesky_dlq
(
	`data` JSON,
	`kind` LowCardinality(String),
	`scrape_ts` DateTime64(6),
	`bluesky_ts` DateTime64(6),
	`dedup_hash` String
)
AS SELECT
	data,
	kind,
	scrape_ts,
	bluesky_ts,
	dedup_hash
FROM bluesky.bluesky_raw
WHERE abs(timeDiff(scrape_ts, bluesky_ts)) >= 1200
```

注意死信队列用的是标准 MergeTree。

### 把数据送往 Gold 层

上述过程会在 Silver 层留下已填充的分区。我们想定期把这些数据搬到 Gold 层，并保证事件已被完全去重。我们希望这个过程足够及时，以确保 Gold 层有近期数据可供分析。

我们用一个[可刷新物化视图](https://clickhouse.com/docs/en/materialized-view/refreshable-materialized-view)实现这种定期刷出。这类视图定期对 Silver 层表执行，能实现高级变换（例如复杂的 join），在写入 Gold 层表之前把数据反范式化。

在我们的场景里，我们只想定期把「不应该再收新数据」的最新分区插入 Gold 表。这条查询应带 `FINAL` 子句执行，以确保所有事件都被去重。虽然这通常比普通查询计算代价更高，但我们可以利用两个性质：

- 查询只定期执行——在我们的场景里是每 20 分钟一次，把成本转移到了写入侧，而不是用户查询时。
- 每次执行只针对单个分区。我们可以用设置 [`do_not_merge_across_partitions_select_final=1`](https://clickhouse.com/docs/en/guides/replacing-merge-tree#exploiting-partitions-with-replacingmergetree)把查询期去重限制在目标分区，进一步优化该查询、减少所需工作量。

![Medallion_with_Bluesky_09_15f7878bcb.png](https://clickhouse.com/uploads/Medallion_with_Bluesky_09_15f7878bcb.png)

{{< figure src="/images/posts/clickhouse/blog-0130-building-a-medallion-architecture-for-bluesky-json-data-with-clickhouse/02-loop.svg" caption="可刷新物化视图的 20 分钟周转：只搬一个不再收新数据的分区，Gold 层因此固定滞后 40 分钟。" >}}

这样我们每次只需要确定要刷入 Gold 层的分区。我们的逻辑已由上图表达，概括如下：

1. 用 `_partition_id` 元数据字段找出 Silver 表 `bluesky_dedup` 的最新分区。从该 `partition_id`（本身是时间戳）减去 40 分钟，得到两个时间窗口之前的分区，即 X - 2。我们称之为 `current_partition`。
2. 目标 Gold 层表 `bluesky` 有一个由可刷新物化视图填充的 `_rmt_partition_id` 列，记录每个事件来自哪个 Silver 分区。我们用它找出最近一次成功搬运的分区，再加 20 分钟，得到下一个要处理的分区，称为 `next_to_process`。
3. 如果 `next_to_process` 等于 1200，说明 `bluesky` 表是空的（0 + 1200 秒 = 1200），Gold 层还没有任何事件插入，即视图第一次执行。此时我们直接用 `current_partition` 的值，插入所有 `_partition_id = current_partition` 的事件。
4. 如果 `next_to_process` 大于 1200，说明我们已经搬过分区。此时若 `current_partition >= next_to_process`，就意味着我们比最新分区至少落后 40 分钟（两个分区），于是用 `next_to_process` 的值，插入所有 `_partition_id = next_to_process` 的事件。若 `current_partition < next_to_process`，则返回 `noop`（0），不搬数据。

以上逻辑被设计成能容忍执行不是完美的每 20 分钟一次，例如重复执行、执行延迟或失败。我们最终的可刷新物化视图把上述逻辑封装在 `SELECT` 语句里：

```sql
CREATE MATERIALIZED VIEW bluesky.blue_sky_dedupe_rmv
REFRESH EVERY 20 MINUTE APPEND TO bluesky.bluesky
(
	`data` JSON(SKIP `commit.record.reply.root.record`, SKIP `commit.record.value.value`),
	`kind` LowCardinality(String),
	`bluesky_ts` DateTime64(6),
	`_rmt_partition_id` LowCardinality(String)
)
AS WITH
	(
          --step 1
    	  SELECT toUnixTimestamp(subtractMinutes(CAST(_partition_id, 'DateTime'), 40))
    	  FROM bluesky.bluesky_dedup
    	  GROUP BY _partition_id
    	  ORDER BY _partition_id DESC
    	  LIMIT 1
	) AS current_partition,
	(
          --step 2
    	  SELECT toUnixTimestamp(addMinutes(CAST(max(partition_id), 'DateTime'), 20))
    	  FROM bluesky.latest_partition
	) AS next_to_process
SELECT
	data,
	kind,
	bluesky_ts,
	_partition_id AS _rmt_partition_id
FROM bluesky.bluesky_dedup
FINAL
--step 3 & 4
WHERE _partition_id = CAST(if(next_to_process = 1200, current_partition, if(current_partition >= next_to_process, next_to_process, 0)), 'String')
SETTINGS do_not_merge_across_partitions_select_final = 1
```

这个视图每 20 分钟执行一次，把干净、去重后的数据送到 Gold 层。注意数据在这里可用之前会有 40 分钟延迟，不过用户可以在需要时查询 Silver 层获取更新的数据。

细心的读者可能注意到，第 2 步的查询以及前面的图里用的是 `latest_partition` 表，而不是去查 `bluesky` Gold 表里的 `_rmt_partition_id`。这张表由一个增量物化视图产生，是一项让「找出下一个分区」更高效的优化。该视图如下，它跟踪插入 Gold 表的最新分区：

```sql
CREATE MATERIALIZED VIEW bluesky.latest_partition_mv TO bluesky.latest_partition
(
	`partition_id` UInt32
)
AS SELECT max(CAST(_rmt_partition_id, 'UInt32')) AS partition_id
FROM bluesky.bluesky

CREATE TABLE bluesky.latest_partition
(
	`partition_id` SimpleAggregateFunction(max, UInt32)
)
ENGINE = AggregatingMergeTree
ORDER BY tuple()
```

> 💡 **译注**：为什么要绕这么一圈建 `latest_partition`？因为可刷新物化视图的 `SELECT` 里做子查询时，如果直接扫 Gold 表的 `_rmt_partition_id`，随 Gold 表增长，这个「找最大值」的代价会越来越大；而用 `SimpleAggregateFunction(max, UInt32)` + `AggregatingMergeTree`，每次插入只贡献一个增量状态，`max` 在合并时被折叠成极少量行，`ORDER BY tuple()` 又让它只有单行单 part，读取近乎零成本。

## Gold 层：数据分析

上面的可刷新物化视图定期把数据送往 Gold 层表 `bluesky`。该表 schema 如下：

```sql
CREATE TABLE bluesky.bluesky
(
	`data` JSON(SKIP `commit.record.reply.root.record`, SKIP `commit.record.value.value`),
	`kind` LowCardinality(String),
	`bluesky_ts` DateTime64(6),
	`_rmt_partition_id` LowCardinality(String)
)
ENGINE = MergeTree
PARTITION BY toStartOfInterval(bluesky_ts, toIntervalMonth(1))
ORDER BY (kind, bluesky_ts)
```

由于数据在插入前已完全去重，我们可以用标准 MergeTree。这里的排序键完全按消费者的访问模式挑选，并兼顾压缩。表按月分区，主要是为了数据管理，也因为我们预期大多数查询读取最近的数据。

注意虽然这一层我们仍然利用 `JSON` 类型，但我们可以在前面的可刷新物化视图里做更多变换，例如把常查列抽到根上，或用 ALIAS 列简化查询语法。

### 服务常见查询的物化视图

Gold 层应完全针对下游应用与消费者的查询优化。虽然排序键为此提供了支持，但并非所有访问模式都一样。到目前为止，增量物化视图最常见的用途是层间过滤与数据插入。不过我们前面用视图计算下一个分区的做法，已经暗示了还可以怎样优化其他查询。

![Medallion_with_Bluesky_10_412cff2857.png](https://clickhouse.com/uploads/Medallion_with_Bluesky_10_412cff2857.png)

除了允许过滤、并把数据子集以不同排序键（针对其他访问模式优化）送往目标表之外，物化视图还可以在行插入 Gold 表时预计算聚合。这些聚合结果是原始数据更小的表示（聚合场景下是部分 sketch）。这不仅让读取目标表结果的查询本身变简单，还确保查询时间快于在原始数据上做同样计算，从而把计算（以及查询延迟）从查询时移到插入时。物化视图的完整指南见[这里](https://clickhouse.com/docs/en/materialized-view)。

举例来说，回顾前面那条计算最常见 commit 事件类型的查询：

```sql
SELECT data.commit.collection AS collection, count() AS c, uniq(data.did) AS users
FROM bluesky
WHERE kind = 'commit'
GROUP BY ALL
ORDER BY c DESC
LIMIT 10

┌─collection───────────────┬─────────c─┬───users─┐
│ app.bsky.feed.like   	   │ 269979403 │ 5270604 │
│ app.bsky.graph.follow	   │ 150891706 │ 5631987 │
│ app.bsky.feed.post   	   │  46886207 │ 3083647 │
│ app.bsky.feed.repost 	   │  33249341 │ 1956986 │
│ app.bsky.graph.block 	   │   9789707 │  993578 │
│ app.bsky.graph.listitem  │   3231676 │  102020 │
│ app.bsky.actor.profile   │   1731669 │ 1280895 │
│ app.bsky.graph.listblock │	263667 │  105310 │
│ app.bsky.feed.threadgate │	215715 │   49871 │
│ app.bsky.feed.postgate   │ 	 99625 │   19960 │
└──────────────────────────┴───────────┴─────────┘

10 rows in set. Elapsed: 6.445 sec. Processed 516.53 million rows, 45.50 GB (80.15 million rows/s., 7.06 GB/s.)
Peak memory usage: 986.51 MiB.
```

对 5 亿条事件，这条查询耗时约 6 秒。要把它转成增量物化视图，我们需要先准备一张接收增量聚合结果的表：

```sql
CREATE TABLE bluesky.top_post_types
(
	`collection` LowCardinality(String),
	`posts` SimpleAggregateFunction(sum, UInt64),
	`users` AggregateFunction(uniq, String)
)
ENGINE = AggregatingMergeTree
ORDER BY collection
```

注意我们需要用 AggregatingMergeTree，并把排序键指定为分组键——该列上值相同的聚合结果会被合并。增量结果需要以特殊列类型 `SimpleAggregateFunction` 与 `AggregateFunction` 存储，为此必须指定函数及关联类型。

对应的物化视图（在行插入 Gold 表时填充这张表）如下。注意我们用 `-State` 后缀显式生成聚合状态：

```sql
CREATE MATERIALIZED VIEW top_post_types_mv TO top_posts_types
AS
SELECT data.commit.collection AS collection, count() AS posts,
	uniqState(CAST(data.did, 'String')) AS users
FROM bluesky
WHERE kind = 'commit'
GROUP BY ALL
```

查询这张表时，我们用 `-Merge` 后缀合并聚合状态。

```sql
SELECT collection,
       sum(posts) AS posts,
       uniqMerge(users) AS users
FROM top_post_types
GROUP BY collection
ORDER BY posts DESC
LIMIT 10

10 rows in set. Elapsed: 0.042 sec.
```

查询性能提升了 **150 倍以上**！

下面是展示全部层的最终架构图：

![Medallion_with_Bluesky_11_009af5408a.png](https://clickhouse.com/uploads/Medallion_with_Bluesky_11_009af5408a.png)

{{< figure src="/images/posts/clickhouse/blog-0130-building-a-medallion-architecture-for-bluesky-json-data-with-clickhouse/01-flow.svg" caption="Bluesky 数据的三层流转：Bronze 落原始 JSON，Silver 按 20 分钟分区去重，Gold 每 20 分钟搬一个分区，再由增量物化视图做预聚合。" >}}

### 示例查询与可视化 @ sql.clickhouse.com

以上只是一个非常简单的示例。这些数据在 sql.clickhouse.com 上可用，上述 Medallion 工作流在那里持续执行。我们还提供了更多物化视图作为高效查询的示例。

例如，要查询 Bluesky 上人们点赞、发帖、转发的热门时段，用户可以运行以下查询：

```sql
SELECT event, hour_of_day, sum(count) as count
FROM bluesky.events_per_hour_of_day
WHERE event in ['post', 'repost', 'like']
GROUP BY event, hour_of_day
ORDER BY hour_of_day;

72 rows in set. Elapsed: 0.007 sec.
```

这条查询耗时 7 毫秒。

你可以[在我们的 playground 里运行这条查询](https://sql.clickhouse.com/?query_id=51KVUJ5FGJUQV9XU13JKL3&chart=eyJ0eXBlIjoiYmFyIiwiY29uZmlnIjp7InRpdGxlIjoiTnVtYmVyIG9mIGV2ZW50cyBwZXIgaG91ciBvZiBkYXkiLCJ4YXhpcyI6ImhvdXJfb2ZfZGF5IiwieWF4aXMiOiJjb3VudCIsInNlcmllcyI6ImV2ZW50Iiwic3RhY2siOmZhbHNlfX0&run_query=true&tab=charts)把结果渲染成图表：

![Medallion_with_Bluesky_12_e76f620200.png](https://clickhouse.com/uploads/Medallion_with_Bluesky_12_e76f620200.png)

下面是对应的物化视图及其目标表，它会在行插入 Gold 表时被填充：

```sql
CREATE TABLE bluesky.events_per_hour_of_day
(
    event LowCardinality(String),
    hour_of_day UInt8,
    count SimpleAggregateFunction(sum, UInt64)
)
ENGINE = AggregatingMergeTree
ORDER BY (event, hour_of_day);


CREATE MATERIALIZED VIEW bluesky.events_per_hour_of_day_mv TO bluesky.events_per_hour_of_day
AS SELECT
    extract(data.commit.collection, '\\.([^.]+)$') AS event,
    toHour(bluesky_ts) as hour_of_day,
    count() AS count
FROM bluesky.bluesky
WHERE (kind = 'commit')
GROUP BY event, hour_of_day;
```

完整的查询与对应视图清单见[这里](https://github.com/ClickHouse/sql.clickhouse.com/tree/main/load_scripts/bluesky/clickhouse_ddl/medallion/03_gold#materialized-views-for-common-queries)。你也可以直接查询 Gold 或 Silver 表！下面是一些上手示例：

- [总事件数](https://sql.clickhouse.com/?query_id=P2VKEOGYQVHFPA8F5IFZ2P&run_query=true&tab=results)
- [人们什么时候用 BlueSky](https://sql.clickhouse.com/?query_id=51KVUJ5FGJUQV9XU13JKL3&run_query=true&tab=charts)
- [事件类型 Top](https://sql.clickhouse.com/?query_id=9WMMTPMMP7TAIWO5ZGWZZE&run_query=true&tab=results)
- [按数量的事件类型 Top](https://sql.clickhouse.com/?query_id=RJR6SMBYEKJSSWWUXFHP1U&run_query=true&tab=charts)
- [按唯一用户数的事件类型 Top](https://sql.clickhouse.com/?query_id=5C6SW7OHKEVFLRDMED2WNB&run_query=true&tab=charts)
- [点赞最多的帖子](https://sql.clickhouse.com/?query_id=8YAFPZQXXCGD75842UKE2W&run_query=true&tab=results)
- [关于 ClickHouse 的点赞最多帖子](https://sql.clickhouse.com/?query_id=7ICWGHB7HIIEWCMYFAWIAE&run_query=true&tab=results)
- [转发最多的帖子](https://sql.clickhouse.com/?query_id=BP4SSVSKXB4EJCMFHU8B6D&run_query=true&tab=results)
- [使用最多的语言](https://sql.clickhouse.com/?query_id=ATT83TXCQE8DUDCM84GB6E&run_query=true&tab=charts)
- [被点赞最多的用户](https://sql.clickhouse.com/?query_id=H2CYZJDRCXCFYLPXMJVRCR&run_query=true&tab=results)
- [被转发最多的用户](https://sql.clickhouse.com/?query_id=SH7GXXK4BYPHELXM5AHWDJ&run_query=true&tab=results)

## 结语

本篇博客中，我们展示了一套完全用 ClickHouse 实现、真正落地的 Medallion 架构，演示了它强大的特性如何把原始半结构化数据转化为高质量、可直接查询的数据集。通过 Bronze、Silver、Gold 三层，我们解决了畸形数据、结构不一致以及大量重复等常见挑战。借助 ClickHouse 的 `JSON` 数据类型，我们高效处理了天然半结构化、高度动态的数据，同时保持出色的性能。

虽然这套架构提供了健壮而灵活的工作流，但它确实会因为数据在层间移动而引入固有延迟。在我们的实现里，去重窗口帮助把这些延迟压到最低，但在「实时交付数据」与「确保高质量数据」之间仍存在权衡。这使得 Medallion 架构特别适合重复率高、对实时性要求不那么苛刻的数据集。

我们鼓励用户在我们的公开演示环境 [sql.clickhouse.com](sql.clickhouse.com) 上进一步探索。在那里你可以免费查询这些数据，并亲手试验这套工作流。

---

## 总结

- **先量化数据质量问题，再设计层次**：42000 条未来时间戳、400 万条早于服务上线、90% 重复落在 20 分钟窗口内——这些数字直接决定了 Bronze 用 `SKIP` 排除递归路径、Silver 用 20 分钟窗口去重，而不是拍脑袋定 TTL。
- **去重从「无限期」改成「有限窗口」是本篇最大的工程价值**：把 `PARTITION BY toStartOfInterval(bluesky_ts, toIntervalMinute(20))` 与 `FINAL` + `do_not_merge_across_partitions_select_final=1` 组合起来，去重成本从「随数据量线性增长」变成「只看当前窗口」。
- **`ORDER BY dedup_hash` 而非 `ORDER BY (kind, bluesky_ts, dedup_hash)`**：Silver 层只关心去重，排序键直接设为去重键，让合并时的比较最便宜；`PRIMARY KEY` 与 `ORDER BY` 分离（Bronze 层）则是为了不把大哈希索引载入内存。
- **可刷新物化视图要写「幂等 + 可重入」的位点逻辑**：四步判断（`next_to_process == 1200` 表示首次执行、`current_partition >= next_to_process` 才搬）保证了重复执行、延迟执行、失败重试都不会重复搬或漏搬。
- **容易踩的坑**：`ttl_only_drop_parts=1` 必须配「分区粒度 TTL」（这里是整 20 分钟），否则一个 part 里只要有一行没过期就整个 part 留不下来；Silver 分区数要有上界（这里靠 24 小时 TTL 压到 72 个），否则会撞「Too many parts」。
- 一句话概括：分层架构的成本不在 DDL，而在「每层之间的搬运什么时候发生、搬多少、搬错了怎么恢复」——这篇的物化视图位点逻辑就是这个问题的标准答案。
