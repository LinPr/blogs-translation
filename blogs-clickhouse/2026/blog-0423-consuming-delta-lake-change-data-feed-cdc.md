# 消费 Delta Lake 的 Change Data Feed 做 CDC

> 原文标题：Consuming the Delta Lake Change Data Feed for CDC
> 原文链接：https://clickhouse.com/blog/consuming-delta-lake-change-data-feed-cdc
> 发布日期：2026-07-30
> 原文作者：Pete Hampton & Kelsey Schlarman

---

## 核心要点

- 在已有 Postgres、MySQL、MongoDB 三类 CDC 连接器之后，ClickPipes 团队开始做数据湖方向的 CDC，首个目标是 Delta Lake；配套开源了一份 **MIT 许可、Python 写的 Delta Lake → ClickHouse CDC 参考实现**。
- 目标表用 `ReplacingMergeTree(_commit_version)` 承接变更：把 UPDATE／DELETE 当作 INSERT 写入，靠版本列在后台合并时收敛到最新状态。
- Delta Lake 的 CDF 不是 WAL，而是**由元数据拼出来的逻辑抽象**：INSERT 靠 `min/max` 统计做数据跳过，UPDATE／DELETE 的变更记录落在 `_change_data/` 子目录的 Parquet 文件里。
- 参考实现的批大小取 **~8 万行**；在 `c5.large`（2 vCPU / 4 GiB）上把 8 万行写入 ClickHouse 约需 **1.2 秒**，再加大机器规格吞吐不再提升。
- 快照回填用一条 `INSERT INTO ... SELECT` 从 Delta Lake 表灌入，**20 亿行**耗时 **1,936 秒（约 32 分钟）**，内存稳定在 700 MB–2 GB，压缩后仅占 **45.44 GiB**。
- 关键差异：快照与 CDF 消费**可以同时跑**，因为 CDF 的版本号高于快照版本号，最终会自动收敛；而 RDBMS 的 CDC ClickPipes 必须等初始加载完成。

## 导读

这篇是 ClickPipes 团队对「怎么从 Delta Lake 增量同步到 ClickHouse」的完整调研记录，同时也是他们开源参考实现的说明书。文章最有价值的部分是把 Delta Lake CDF 的物理形态讲透了：它不是数据库的 WAL，而是从 `_delta_log` 与 `_change_data` 两类文件里重建出来的变更流，因此天生带着「顺序不可依赖」「schema 变更不可见」这些约束。读完你能明白为什么这里必须用 `ReplacingMergeTree` 而不是 `MergeTree`、为什么快照和增量可以并行、以及为什么列重命名会让整条链路崩掉。文末还列出了他们已知的四个短板：偏移量追踪、更新／删除、schema 演化、删除支持。

---

作为 ClickHouse 的 ClickPipes 团队，我们开发高性能的托管连接器，把各种数据源的数据搬到 ClickHouse。在完成了 [Postgres](https://clickhouse.com/docs/integrations/clickpipes/postgres)、[MySQL](https://clickhouse.com/docs/integrations/clickpipes/mysql) 和 [MongoDB](https://clickhouse.com/cloud/clickpipes/mongodb-cdc-connector) 的 Change Data Capture（CDC）连接器之后，我们现在开始考虑支持来自数据湖数据源的 CDC，从 [Delta Lake](https://delta.io/) 起步。

在这篇文章里，我们分享在调研 [Delta Lake 的 Change Data Feed（CDF）](https://docs.delta.io/latest/delta-change-data-feed.html) 过程中学到的一切。此外，我们[开源了一份 MIT 许可的、用 Python 写的 Delta Lake → ClickHouse CDC 参考实现](https://github.com/ClickHouse/deltalake-cdc)。

> 我们计划在未来几个月内为 ClickPipes 增加生产级的 Delta Lake CDC 支持。如果你有兴趣作为设计合作伙伴与我们合作，请发邮件到 **clickpipes@clickhouse.com**。

## Delta Lake 与 ClickHouse

Delta Lake 在对象存储之上提供了一层事务型存储，适合摄入和处理 PB 级数据量。而 ClickHouse 是一个开源列式数据库，针对高性能分析查询做了优化。把两者结合起来，用户就能同时用到各自的强项：Delta Lake 负责[数据湖仓（data lakehouse）](https://clickhouse.com/resources/engineering/data-lakehouse)相关的关注点，ClickHouse 负责快速、实时的数据访问。目前已经可以用 **DeltaLake** 或 **deltaLakeCluster** 表引擎，把 ClickHouse 当作 Delta Lake parquet 数据上的只读查询引擎使用，[写入支持](https://github.com/ClickHouse/ClickHouse/issues/79603)也在路上。

```sql
CREATE TABLE my_delta_table
ENGINE = DeltaLake('s3://path/to/deltalake/table', 'access-key', 'secret-key')
```

schema 会从 Delta Lake 元数据自动推断，然后就可以这样查询：

```sql
SELECT col1, col2, col3, _file, _time, …etc
FROM my_delta_table
```

对于更临时的查询，可以用表函数 **deltaLake** 和 **deltaLakeCluster** 直接就地查询数据：

```sql
SELECT col1, col2, col3, _file, _time, …etc
FROM deltaLake('s3://path/to/deltalake/table', 'access-key', 'secret-key')
```

如果你的数据大部分是冷数据、查询不频繁，并且你能接受远程对象存储读取的性能代价、不需要在湖仓与数据仓库之间做数据复制，那么把 ClickHouse 当作 Delta 表的查询层是一种有效策略。但有些用户会受益于频繁的、对延迟敏感的读取——他们很可能把 ClickHouse 当作实时数据访问层，供其他系统使用，比如 API、仪表板、推荐系统或其他面向用户的应用。此时即便用了缓存之类的优化手段，远程对象存储扫描依然可能更慢、更贵，把数据驻留在 ClickHouse 里就成了这类场景更有说服力的接口。

Change Data Capture（CDC）是一个从 Delta Lake 表复制增量变更（通常是在一份数据快照之后）的过程。它降低了数据传输开销，并确保 ClickHouse 始终以最小延迟反映 Delta 表中数据的最新状态。

## 流水线的关键组件

一条从 Delta Lake 到 ClickHouse 的 CDC 流水线会涉及以下核心组件：

* **Delta Lake 表**：源数据湖，数据实际持久化在这里。
* **Change Data Feed（CDF）**：Delta Lake 捕获行级变更的机制。
* **ClickHouse**：目标数据库，让数据可用于实时场景。

### 数据建模

由于上游状态是最终一致地对账（reconcile）出来的，我们使用 ClickHouse 的 `ReplacingMergeTree` 表引擎——它是 MergeTree 的一个变体，在 CDC 工作流中用来解决重复数据或乱序摄入（例如先 insert、再 delete、再 update 这样的操作序列）。这些做法大体上[与以往给出的 Postgres 数据建模建议一致](https://clickhouse.com/blog/postgres-to-clickhouse-data-modeling-tips-v2)。可以用下面的 DDL 创建 ClickHouse 表，把 `name` 和 `age` 作为排序键，把 Delta 表 CDF 里的 `_commit_version` 作为版本键。如果是只有追加、没有 update 或 delete 的工作流，用 `MergeTree` 表会提供更优的查询条件。

```sql
CREATE TABLE default.new_cdc_table
(
    `id` String,
    `name` String,
    `age` Int64,
    `created_at` DateTime,
    `_change_type` String,
    `_commit_version` Int64,
    `_commit_timestamp` DateTime
)
ENGINE = ReplacingMergeTree(`_commit_version`)
PARTITION BY toYYYYMM(`created_at`)
ORDER BY (`name`, `age`)
```

这个表定义基于主键配置去重。当合并过程中发现重复行时，ClickHouse 对每个唯一键组合只保留一行。加上版本列（这里是 **_commit_version**）会告诉 ClickHouse 保留 commit 版本最高的那一行。如果不指定版本列，ClickHouse 默认保留最后插入的那一行，而对 CDC 这类最终一致场景来说，这通常不是最优选择。这种数据插入模式已经很成熟，也正是我们在 ClickPipes 与 PeerDB 内部处理 [Postgres](https://clickhouse.com/docs/integrations/clickpipes/postgres) 和 [MySQL](https://clickhouse.com/docs/integrations/clickpipes/mysql) CDC 时采用的做法。

用 `ReplacingMergeTree` 对 CDC 数据建模时有几点需要注意。第一是合并时机——与传统 RDBMS 的 UPSERT 不同，重复行不会在插入时立即被删除。数据去重只在后台合并操作中发生，而合并由 ClickHouse 自动控制。可以通过对表查询加 `FINAL` 来规避这一点。另一些用户会碰到的情况是「已删除记录仍然存在」——由于是软删除，这行会带着最后的值或 ClickHouse 的默认值继续存在于目标表中。我们流水线中的示例脚本目前不支持删除事件。

> 💡 **译注**：`ReplacingMergeTree(version)` 的语义决定了 CDC 的正确性边界。它在后台 merge 时才消除重复，所以「写入完成」并不等于「读到最新状态」——查询必须加 `FINAL`，或者用 `argMax(col, _commit_version)` 显式取最新版本，否则你会读到同一主键的多个历史版本。这也解释了为什么文中强调 `_commit_version` 必须来自 Delta 的 commit version 而不是本地时间戳：只有提交版本号才是单调且跨重放稳定的，本地时间一乱序，去重就会保留错的那一行。

## 在 Delta Lake 中准备数据

[一个示例数据加载脚本](https://github.com/ClickHouse/deltalake-cdc?tab=readme-ov-file#1-generate-sample-data)用于创建一张未分区的 Delta Lake 表（尽管对非常大的表建议做分区），并持续写入合成数据。脚本使用 DataFrame 库 Polars 按指定的批大小生成记录。一个数据生成的性能基准示例是：每次生成并写入 20,000 条记录，约合 10 MB 数据写入 Delta Lake 表；在与 S3 bucket 同区域的、2 vCPU / 4 GB 内存的 `c5.large` AWS EC2 实例上，每秒可以生成这样一批；批大小可配置，也能在笔记本这样的普通硬件上运行。如果 Delta Lake 表不存在，数据加载脚本会创建它，并在创建时启用 CDF，这对插入的影响可以忽略不计。当 Delta Lake 表里积累了足够多的 commit 之后，数据就可以开始摄入 ClickHouse 了。

## Change Data Capture

CDC 可能是个有挑战的过程，取决于数据源和所涉及的协议。像 Delta Lake 和 Apache Iceberg 这样的开放表格式（Open Table Format，OTF）相比 Postgres 这类传统事务型数据库，给 CDC 引入了额外的复杂度。Postgres 有内建的 Write-Ahead log（WAL），在事务边界内按时间顺序记录每一次变更；而开放表格式必须从分布式存储上的文件级操作中重建变更流。这些格式依赖元数据层和 commit 版本差异来跟踪变化，这在维护顺序、处理并发写入，以及确保消费者能可靠识别「表版本之间到底改了什么」等方面都带来挑战。幸运的是，Delta Lake 提供了 [Change Data Feed（CDF）](https://docs.delta.io/latest/delta-change-data-feed.html)，它支持对行级数据进行操作，并能被 ClickHouse、ClickPipes 这样的下游系统处理。变更数据作为事务的一部分提交，并在新数据提交到表的同时就变得可用。这个设置可以在创建 Delta Lake 表时启用：

```sql
CREATE TABLE my_cdc_table (id STRING, name STRING, age INT, created_at TIMESTAMP) TBLPROPERTIES (delta.enableChangeDataFeed = true)
```

也可以加到已有的表上：

```sql
ALTER TABLE my_cdc_table SET TBLPROPERTIES (delta.enableChangeDataFeed = true)
```

与 RDBMS 的 CDC 机制不同，CDF 是一个**由多个组件构造出来的逻辑抽象**——查询变更数据时它是被临时拼出来的，而不是从某个物理存储里直接读取显式的变更记录。数据一旦提交，就会被记录在事务日志（`_delta_log` 目录内）中，日志引用数据文件，并可作为一串 record batch 被读取。对于只有 INSERT（追加）的负载就是这种情况，此时记录（如下例）标识了特定时间范围内的变化。Delta Lake 会[利用 min/max 统计跳过不可能包含相关变更的数据文件](https://docs.databricks.com/aws/en/delta/data-skipping)。这种数据跳过减少了计算变更事件所需读取的数据量。事务日志的内容看起来如下所示：

```json
{
  "add": {
    "path": "part-00001-bcb81f71-8bd9-4626-9186-0580428941d0-c000.snappy.parquet",
    "partitionValues": {},
    "size": 489819,
    "modificationTime": 1752068897913,
    "dataChange": true,
    "stats": {
      "numRecords": 10000,
      "minValues": {
        "id": "000bcedc-d231-40f7-9897-189010d9d7f5",
        "name": "AABCX",
        "age": 18,
        "created_at": "2025-07-09T13:48:13.648587Z"
      },
      "maxValues": {
        "id": "fff6a0e8-bccb-46be-9af4-0d7d3c5d37172",
        "name": "ZZZTR",
        "age": 65,
        "created_at": "2025-07-09T13:48:13.650625Z"
      },
      "nullCount": {
        "id": 0,
        "name": 0,
        "age": 0,
        "created_at": 0
      }
    },
    "tags": null,
    "baseRowId": null,
    "defaultRowCommitVersion": null,
    "clusteringProvider": null
  }
}
{
  "commitInfo": {
    "timestamp": 1752068897913,
    "operation": "WRITE",
    "operationParameters": {
      "mode": "Append"
    },
    "clientVersion": "delta-rs.py-1.0.2",
    "operationMetrics": {
      "execution_time_ms": 1213,
      "num_added_files": 1,
      "num_added_rows": 10000,
      "num_partitions": 0,
      "num_removed_files": 0
    }
  }
}
```

当涉及对 Delta Lake 表的 update 和 delete 时，变更会记录在一个 `_change_data` 子目录里，其中只包含存放被修改记录的 Parquet 文件。记录过 update 的事务日志看起来像这样：

```json
{ "add": { "path": "part-00001-bf9a82c5-0eda-433a-a2e6-8ec7c8757f23-c000.snappy.parquet", ... }}
{ "cdc": { "path": "_change_data/part-00001-5482b246-deb0-4338-a82c-d56a32d38ac3-c000.snappy.parquet", ... }}
{ "add": { "path": "part-00001-e653da14-92ee-4b6d-a03d-86333a1a56a5-c000.snappy.parquet", ... }}
{ "cdc": { "path": "_change_data/part-00001-3acf8a12-71aa-4f0c-8c61-e24046633a98-c000.snappy.parquet", ... }}
{ "remove": { "path": "part-00001-ec06b026-ca3b-48ec-8687-bafd2706a877-c000.snappy.parquet", ... }}
{ "remove": { "path": "part-00001-93252f4b-72ae-4bf3-8be0-ae2031441ab8-c000.snappy.parquet", ... }}
{ "commitInfo": { "timestamp": 1753784155897, "operation": "MERGE", ... }}
```

上面这段记录了一次 merge 操作：它基于条件 `target.id = source.id`，把 100 条源记录与目标表中 100 条已有记录匹配并做了更新。于是创建了 2 个包含被更新记录的新数据文件，并创建了 2 个 CDC 文件来跟踪变更。此外，还删除了 2 个旧数据文件。

要列出变更数据事件文件，你可以直接看原始数据，也可以这样从 ClickHouse 查询：

```sql
select _file from s3(
   's3://path/to/deltalake/table/_change_data/*.parquet',
   '[HIDDEN]',
   '[HIDDEN]'
)
```

```
part-00001-08d3c1e5-87e9-4455-8b48-ea7398277003-c000.snappy.parquet
part-00001-08d3c1e5-87e9-4455-8b48-ea7398277003-c000.snappy.parquet
part-00001-08d3c1e5-87e9-4455-8b48-ea7398277003-c000.snappy.parquet
part-00001-08d3c1e5-87e9-4455-8b48-ea7398277003-c000.snappy.parquet
part-00001-08d3c1e5-87e9-4455-8b48-ea7398277003-c000.snappy.parquet
part-00001-08d3c1e5-87e9-4455-8b48-ea7398277003-c000.snappy.parquet
part-00001-08d3c1e5-87e9-4455-8b48-ea7398277003-c000.snappy.parquet
part-00001-08d3c1e5-87e9-4455-8b48-ea7398277003-c000.snappy.parquet
…
```

`_change_data` 里的 part 文件可以用 ClickHouse 就地查询：

```sql
select *, _file, _time from s3(
   's3://path/to/deltalake/table/_change_data/*.parquet',
   '[HIDDEN]',
   '[HIDDEN]'
)
```

```
431cbe31-e33f-4a8c-9d4d-5d0b0f1b38c1	XUBSG	53	2025-07-09 14:38:21.646311	update_preimage	part-00001-08d3c1e5-87e9-4455-8b48-ea7398277003-c000.snappy.parquet	2025-07-28 13:04:52
431cbe31-e33f-4a8c-9d4d-5d0b0f1b38c1	WDMGN	43	2025-07-28 13:03:49.198168	update_postimage	part-00001-08d3c1e5-87e9-4455-8b48-ea7398277003-c000.snappy.parquet	2025-07-28 13:04:52
07edd0c9-adc2-4110-8cc3-448b99ec1900	OJSSL	29	2025-07-09 13:48:50.254035	update_preimage	part-00001-08d3c1e5-87e9-4455-8b48-ea7398277003-c000.snappy.parquet	2025-07-28 13:04:52
07edd0c9-adc2-4110-8cc3-448b99ec1900	GEKKK	38	2025-07-28 13:03:49.198218	update_postimage	part-00001-08d3c1e5-87e9-4455-8b48-ea7398277003-c000.snappy.parquet	2025-07-28 13:04:52
…
286e746a-eb0f-4474-a72f-0323a95b79d9	TURGH	46	2025-07-09 13:56:11.702183	delete	part-00001-8421b723-9407-47aa-826e-1c594698e5cc-c000.snappy.parquet	2025-07-28 13:05:55
26c54093-5aae-4bf6-93a8-58912ec41655	SFYVN	53	2025-07-09 14:15:59.204611	delete	part-00001-8421b723-9407-47aa-826e-1c594698e5cc-c000.snappy.parquet	2025-07-28 13:05:55
26c54093-5aae-4bf6-93a8-58912ec41655	SFYVN	53	2025-07-09 14:15:59.204611	delete	part-00001-8421b723-9407-47aa-826e-1c594698e5cc-c000.snappy.parquet	2025-07-28 13:05:55
```

可以看到，对 update 操作会记录 2 个变更事件——`update_preimage` 反映操作前的数据，`update_postimage` 是操作后的数据。`delete` 事件则是单条记录，指出哪些行被删除了，也可以在下游把它们标记为删除。这些数据随后可以插入 ClickHouse。与上文讨论的元字段类似，我们会在插入 ClickHouse 时带上 `_change_type`、`_commit_version` 和 `_commit_type` 这些元数据。它们配合上一节描述的表 DDL，让我们能在发生 update 时解析出最新版本。一般建议是：让 `ReplacingMergeTree` 表引擎以最终一致的方式去解析表的状态，而不是在程序内存里或在源端做对账，因为后者既昂贵又慢。

## Delta Lake → ClickHouse CDC 的 Python 原型

我们的[参考实现](https://github.com/ClickHouse/deltalake-cdc)使用 [DeltaLake Python 库](https://pypi.org/project/deltalake/)，它通过 [delta-rs](https://github.com/delta-io/delta-rs) 绑定从 Delta Lake 读取数据。从高层看，其底层算法会遍历指定范围内的每个版本（从起始版本开始持续轮询），逐个版本读取事务日志，并把日志中的 action 归类为 CDC／add row／remove row 操作。针对每种文件类型，会创建各自独立的 DataFusion 执行计划。随后它把这 3 类操作合并起来，并投影出带 CDF 元数据列（_change_type、_commit_version、_commit_timestamp）的最终 schema。

底层库支持从某个版本或时间戳开始消费 CDF，但在我们的示例里，我们选择只支持版本。每次收到的记录数会随该版本提交时改动的大小而变化。为了控制这一点，我们按约 80,000 条一组做批处理——这是我们实测在收集 CDF 记录并写入 ClickHouse 时最优的批大小；一旦待处理的变更数据记录达到或超过这个批大小，就会刷入 ClickHouse。一个基准示例是：在与 Delta Lake S3 bucket 和 ClickHouse 服务同区域的 `c5.large` AWS EC2 实例（2 vCPU、4 GiB 内存、10 Gbps 网络带宽）上，我们的参考 CDF 读写器可以在约 1.2 秒内把约 80,000 条记录写入 ClickHouse。把实例规格继续加大，并没有提升这个负载的吞吐。一个潜在的优化方向是引入多个 ClickHouse writer，按读取 CDF 实际物化出来的数据量，分别插入 10,000–100,000 条记录的批次——这对突发型负载可能很理想，比如由批处理任务引起、而非数据持续流式写入 Delta Lake 表的情况。

```shell
$ python main.py
 -p "s3://path/to/deltalake/table"
 -r "us-east-2"
 -t "default.my_cdc_table"
 -H "[service].us-east-2.aws.clickhouse.cloud"
 -v 28000
 -b 80000
```

```
2025-07-23 10:56:54,143 - INFO - Using provided AWS credentials
2025-07-23 10:56:54,625 - INFO - Starting continuous processing from version 28000
2025-07-23 10:56:55,064 - INFO - Processing changes from version 28000 to 28252
2025-07-23 10:57:02,185 - INFO - Processed batch 1: 81920 rows (total: 81920) in 1.55 seconds
2025-07-23 10:57:03,411 - INFO - Processed batch 2: 83616 rows (total: 165536) in 1.23 seconds
2025-07-23 10:57:04,535 - INFO - Processed batch 3: 83616 rows (total: 249152) in 1.12 seconds
2025-07-23 10:57:05,651 - INFO - Processed batch 4: 81920 rows (total: 331072) in 1.12 seconds
2025-07-23 10:57:06,754 - INFO - Processed batch 5: 81920 rows (total: 412992) in 1.10 seconds
...
```

{{< figure src="/images/posts/clickhouse/blog-0423-consuming-delta-lake-change-data-feed-cdc/01-flow.svg" caption="Delta Lake CDC 的两条输入路径：一条从 _delta_log 与 _change_data 重建行级变更后分批写入，一条用 INSERT INTO SELECT 做全量快照；两者写入同一张 ReplacingMergeTree，由 _commit_version 决定最终保留哪一版。" >}}

## 快照

在数据湖里捕获变更是一项值得注意的技术挑战。对于之前没有启用 CDF 的表，在快照发生之前的这段时间里做数据回填需要额外关注。如果 CDF 是在建表时就启用的，那么严格来说不需要快照，因为可以从 Delta 表的版本 0 开始消费。但如果表已经积累了很多版本，这样做未必最优。Delta Lake 每 100 次提交会写一次 checkpoint，作为 Delta 表的聚合状态；如果 CDF 已启用，可以利用它从某个特定版本开始查询来做更高效的回填，而不必从版本 0 读起。如果表上除了 INSERT 还有其他操作，回填还能利用数据跳过。我们知道，同时使用数据湖的 ClickHouse 用户，其表规模往往在 TB 到 PB 级别，一次性搬这么多数据量很大。可以用 ClickHouse 通过以下查询异步搬完：

```sql
CREATE TABLE my_delta_table
   ENGINE = DeltaLakeCluster('"s3://path/to/deltalake/table"');

INSERT INTO
 `default`.`my_cdc_table`
SELECT
 *, 'snapshot', 0, now()
FROM
 `default`.`my_delta_table``
LIMIT 2000000000;
```

这条 **INSERT INTO SELECT** 查询会用 `'snapshot'`、`0`、`now()` 填充表的元数据列，好让 `ReplacingMergeTree` 在数据摄入并经过 ClickHouse 后台合并的过程中解析出正确的上游状态。作为参考，这个示例查询把 20 亿行从一张 Delta Lake 表搬到关闭了自动扩缩容的 ClickHouse Cloud 服务上，Delta Lake 表与 ClickHouse 服务位于同一区域。内存占用稳定保持在 700 MB 到 2 GB 之间。这样出色的性能得益于支撑数据湖表函数与引擎的对象存储引擎，它们利用了并行化和预取。这次快照在 1,936 秒内完成（约 32 分钟）。

![快照期间的 ClickHouse 资源使用](https://clickhouse.com/uploads/cdf_img1_9e2fba7587.png)

这条查询对 ClickHouse 集群的资源利用率影响可以忽略。吞吐还可以通过增加查询使用的线程数进一步调优。

![快照吞吐与线程数](https://clickhouse.com/uploads/cdf_image2_73ee373f5c.png)

另一个好处是：如果 Delta Lake 表背后是对象存储，这些读取不会给表本身带来压力——这不同于其他 CDC ClickPipes，那些场景必须非常小心源数据库，免得造成不良影响，比如把数据库服务器打崩。可以用下面的查询查看已经写入 ClickHouse 的数据。

```sql
SELECT
   hostName(),
   database,
   table,
   sum(rows) AS rows,
   formatReadableSize(sum(bytes_on_disk)) AS total_bytes_on_disk,
   formatReadableSize(sum(data_compressed_bytes)) AS total_data_compressed_bytes,
   formatReadableSize(sum(data_uncompressed_bytes)) AS total_data_uncompressed_bytes,
round(sum(data_compressed_bytes) / sum(data_uncompressed_bytes), 3) AS compression_ratio
FROM system.parts
WHERE database != 'system'
GROUP BY
   hostName(),
   database,
   table
ORDER BY sum(bytes_on_disk) DESC FORMAT Vertical
```

```
hostName():                    c-creamaws-by-66-server-pzltzls-0
database:                      default
table:                         new_cdc_table
rows:                          2000000000 -- 2.00 billion
total_bytes_on_disk:           45.44 GiB
total_data_compressed_bytes:   45.43 GiB
total_data_uncompressed_bytes: 141.56 GiB
compression_ratio:             0.321
```

另一种提升快照性能的方式是并行跑多条这样的 `INSERT INTO SELECT` 查询，每条针对一个分区组（前提是数据已按某种方式合理分区）。否则快照过程就得自行推断一个合适的列来充当分区键。这需要做批次追踪，但会以更高的 CPU 与内存占用为代价换来显著的性能收益。

把这种做法与上面的 CDF 读取器结合起来，有一个值得注意也有趣的地方：理论上两者可以同时运行。传统的 RDBMS CDC ClickPipes 会先执行初始加载（如果选择了的话），再消费数据库专属的 CDC 日志；而 Delta Lake 的过程可以同时发生，因为 CDF 日志的版本号高于快照版本号，最终会自动收敛到正确状态。在 RDBMS CDC ClickPipes 里，从快照做初始加载与并行跑 CDC 并不简单，实现上很困难。以 MySQL 为例，它并不给我们提供快照或复制槽。这意味着如果同时读快照和 binlog，就无法保证事件会按时间顺序同步。目前在所有 CDC ClickPipes 中，如果 1 张表需要重新同步，通常所有 CDC 操作都会停住，等那个快照完成。Delta Lake CDC 则不必如此——表可以重新同步，而不影响其他表的 CDF 消费，从而提升跨多张表的 CDF 消费吞吐。

## 参考实现的局限

这个参考实现是生产级 ClickPipe 的前身，有明显局限。它尚未可用于生产。它提供的是一个基础，你可以在此基础上扩展，集成到你现有的编排与处理工具（比如 Spark 或 Airflow）中，构建出可用于生产的 Delta Lake → ClickHouse 复制／CDC 方案。

### 容错

目前，启动 CDC 过程时必须由用户指定版本。如果脚本因任何原因失败并停止工作，用户必须记下最后处理到的版本，然后重启脚本或重新启动它。偏移量追踪是所有 CDC ClickPipes 的关键特性。对大型快照也是如此，因为查询可能因各种原因无法完成。

更新与删除
我们对包含 update 和 delete 操作的 CDC 负载使用 `ReplacingMergeTree` 表——本质上是把这些 DML 操作当作 INSERT 操作处理。这就会导致我们上面描述的最终一致的表状态。

ClickHouse 和大多数列式存储一样，最初并不是为快速行级更新而设计的。不过，[从 2025 年 6 月起，ClickHouse v25.7 已支持高性能、符合 SQL 标准的 UPDATE](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates)。

`ReplacingMergeTree` 已被用于所有 ClickPipe CDC 连接器，多年来在生产环境中被证明可靠且性能良好；因此我们继续沿用这个模式。

### Schema 演化

对表初始状态做快照不太会带来麻烦，因为此时 schema 是固定的。Delta Lake CDF 在处理 schema 变更时有局限，因为这类 DDL 变更事件没有在协议层面被表示出来。非可加的 schema 变更，比如列重命名、删除列或数据类型变更，可能彻底破坏 CDF 消费。这要求用户小心管理 schema 演化的时间线，否则就只能停掉 CDC 过程并重新同步表状态。一种可行做法是借助 catalog 支持——我们的脚本只提供 IAM 凭证支持，我们也清楚需要支持多种认证协议，才能适配客户现有的环境。可能需要支持多种 catalog，比如 Amazon Glue catalog、Open Metadata、Hive MetaStore 或 Unity Catalog。

### 删除支持

支持删除是 CDC 流水线的一项关键特性。它对快照不相关（如果适用的话），因为得益于 Delta Lake 表的 ACID 特性，删除已经被视为物化过了。我们的原型目前忽略变更日志中的删除。与我们其他的 CDC ClickPipes 一样，我们计划支持软删除：把行标记为已删除，主键和元数据字段继续保留，但该行的其他所有字段被设为对应 ClickHouse 类型的默认值。出于性能原因，我们建议不要在墓碑（tombstone）记录里使用 null 值，因为那会影响压缩效果。

## 计划中的改进

如你所见，构建这样一个原型，也暴露出了 ClickHouse 在处理 Delta 表时的一些现存局限。如果能直接这样写会很方便：

```sql
SELECT * FROM table_changes(‘default.my_delta_table’, 5, 10);
```

然后拿到版本 5 到 10 之间发生变化的数据。或者能查询某个特定快照，就像 ClickHouse 已经对 Iceberg 支持的那样：

```sql
SELECT * FROM deltaLakeCluster(‘s3://path/to/deltalake/table’) SETTINGS snapshot_version=5;
```

和 ClickHouse 数据湖集成的许多改进一样，这两个功能也即将进入 ClickHouse：[#73704](https://github.com/ClickHouse/ClickHouse/issues/73704) 和 [#85070](https://github.com/ClickHouse/ClickHouse/issues/85070)，它们可以用来改善 CDC 体验。

## 结语

构建一条[从 Delta Lake 作为源到 ClickHouse 的 CDC 流水线](https://github.com/ClickHouse/deltalake-cdc)，为设计实时分析应用提供了一个有吸引力的方案。通过发挥两项技术各自的强项，并仔细考虑架构组件与实现细节，组织可以获得一套可靠且可扩展的数据复制方案。这让基于最新数据的更快洞察和更明智决策成为可能。

再提醒一下，[ClickPipes](https://clickhouse.com/cloud/clickpipes) 已经为 [Postgres](https://clickhouse.com/docs/integrations/clickpipes/postgres)、[MySQL](https://clickhouse.com/docs/integrations/clickpipes/mysql) 和 [MongoDB](https://clickhouse.com/cloud/clickpipes/mongodb-cdc-connector) 的变更数据捕获提供了企业级连接器，同时对[对象存储](https://clickhouse.com/docs/integrations/clickpipes/object-storage%20)和[流式数据源](https://clickhouse.com/docs/integrations/clickpipes/kafka/)提供了稳健的摄入支持。

我们计划在未来几个月内为 ClickPipes 增加生产级的 Delta Lake CDC 支持。如果你有兴趣作为设计合作伙伴与我们合作，请发邮件到 **clickpipes@clickhouse.com**。

## 总结

- **CDF 不是 WAL，这是理解一切约束的起点。** Delta Lake 的变更流是从 `_delta_log`（INSERT，靠 min/max 统计跳过文件）和 `_change_data/*.parquet`（UPDATE／DELETE，带 `update_preimage`／`update_postimage`／`delete` 标记）重建出来的逻辑视图，因此顺序性和 schema 可见性都弱于 RDBMS 的 binlog。
- **有 update／delete 就必须用 `ReplacingMergeTree(version)`，纯追加才用 `MergeTree`。** 版本列取 Delta 的 `_commit_version`，它单调且跨重放稳定；读侧要接受最终一致，用 `FINAL` 或 `argMax` 取最新版本。
- **快照与增量可以并行，这是相对 RDBMS CDC 的结构性优势。** 因为 CDF 版本号高于快照版本号，两者写入同一张表后由版本列自动收敛；MySQL 之类没有复制槽，并行读快照和 binlog 无法保证时序，所以只能串行。
- **性能数字的适用边界要看清。** 8 万行/1.2 秒与 20 亿行/32 分钟都是「同区域 + `c5.large` 级别机器 + 关了自动扩缩容」条件下的结果；再加大规格吞吐不再提升，说明瓶颈在远程对象存储读取与单 writer 串行，而不是 CPU。
- **四个已知短板决定了它现在只能当参考实现。** 无偏移量追踪（失败后要手工记版本重启）、忽略 delete 事件、schema 非可加变更会直接打断消费、只支持 IAM 凭证而不支持多种 catalog。
- 一句话概括：Delta Lake CDC 的可行性成立，难点全在「如何在最终一致的语义下把版本号对齐」——把 `_commit_version` 这条线管好，剩下的都是工程补齐。
