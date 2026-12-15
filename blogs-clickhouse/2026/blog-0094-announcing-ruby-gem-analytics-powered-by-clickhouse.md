# 宣布由 ClickHouse 与 Ruby Central 支持的 Ruby Gem 分析

> 原文标题：Announcing Ruby Gem analytics powered by ClickHouse and Ruby Central
> 原文链接：https://clickhouse.com/blog/announcing-ruby-gem-analytics-powered-by-clickhouse
> 发布日期：2026-07-28

---

## 核心要点

- Ruby 社区的 gem 下载分析已在 [ClickGems](https://clickgems.clickhouse.com/) 上线：在 [sql.clickhouse.com](https://sql.clickhouse.com) 上用纯 SQL 就能查 2017 年至今的全部下载记录，超过 **1800 亿行**。
- 数据集来自 Ruby Central 提供的每小时 GCS 增量文件：gzip 压缩的 NDJSON，落库后从 9.5 TB gzip（解压 160 TB）压缩到 ClickHouse 里不到 **5 TB**。
- 摄取全程只用 ClickHouse 原生构件：历史回填用 `INSERT INTO SELECT` 读 GCS/S3，增量用 **S3Queue** 表引擎 + 增量物化视图，两条 DDL 搞定，没有额外代码。
- 2018 年全年（约 100 亿行、12 万个文件、530 GB gzip）用一次并行化 `INSERT INTO SELECT` 在约 **22 分钟**内导入完成。
- 预聚合与元数据表分别用 **refreshable materialized view** 和 **ReplacingMergeTree** 维护：前者每周全量刷新、`APPEND` 造成重复由后者在后台合并去重。
- 用 **SummingMergeTree** 承接增量物化视图后，查 bundler 每日下载从原始表的约 7–10 秒降到聚合表上的毫秒级——计算从查询时搬到了写入时。

## 导读

这篇文章讲的是一件很具体的事：把 RubyGems 的下载日志变成 SQL 能查的公共数据集，放在 sql.clickhouse.com 上免费开放。它先交代缘起——ClickPy 在 Python 社区大获成功之后，Ruby Central 主动找上门来问「能不能给 RubyGems 也做一个」——然后逐段落到工程细节：数据长什么样、分成哪几个数据集、各自用什么方式加载、为什么会选择 `unordered` 模式的 S3Queue、为什么要每天重建一次队列、预聚合表怎么设计排序键。文章后半段给出一批可直接点击运行的示例查询，涵盖最热 gem、新兴 gem、按 Ruby 版本/操作系统维度的下载趋势，以及用字典把 id 和名字互相映射。读完你会得到一套可复用的模式：面对「源头只能给你一堆排好序都不保证的文件」这种现实，如何用 ClickHouse 的原生能力做到零编排的持续摄取。

---

RubyGems 分析现已上线 [ClickGems](https://clickgems.clickhouse.com/)。详见[公告博客](https://clickhouse.com/blog/announcing-clickgems)。

![Blog_RubyGemsLaunch_202504_V2.0.png](https://clickhouse.com/uploads/Blog_Ruby_Gems_Launch_202504_V2_0_0fc2c42e41.png)

Ruby 开发者们，好消息！继 ClickPy 在 Python 社区取得巨大成功之后，我们很高兴与 Ruby Central 合作，通过 [sql.clickhouse.com](https://sql.clickhouse.com/?query_id=HVMKR3JXFT4DA8NMAPGXKM&chart=eyJ0eXBlIjoibGluZSIsImNvbmZpZyI6eyJ0aXRsZSI6IkdlbSBkb3dubG9hZHMgb3ZlciB0aW1lIiwieGF4aXMiOiJkYXRlIiwieWF4aXMiOiJ0b3RhbF9kb3dubG9hZHMifX0) 免费提供 Ruby gem 分析。这让 Ruby 社区只用 SQL 就能对 2017 年以来的全部下载做 gem 分析——超过 **1800 亿行**。

```sql
SELECT toStartOfMonth(date) as month, sum(count) as total_downloads
FROM rubygems.downloads_per_day
GROUP BY month
ORDER BY month ASC
```

如果你对这个服务是怎么来的感兴趣，请继续读下去；否则可以直接跳到下面的[示例查询](#示例查询)，或者前往[公共服务](https://sql.clickhouse.com/?query_id=HVMKR3JXFT4DA8NMAPGXKM&chart=eyJ0eXBlIjoibGluZSIsImNvbmZpZyI6eyJ0aXRsZSI6IkdlbSBkb3dubG9hZHMgb3ZlciB0aW1lIiwieGF4aXMiOiJkYXRlIiwieWF4aXMiOiJ0b3RhbF9kb3dubG9hZHMifX0)。

## 一切从 Python 开始

![clickpy (2).png](https://clickhouse.com/uploads/clickpy_2_eca9a343e8.png)

2024 年初，我们上线了 [ClickPy](https://clickpy.clickhouse.com)：一个提供 Python 包下载分析的小应用。ClickPy 背后的数据集记录了通过 PyPI 仓库发生的每一次 Python 包下载——开发者每跑一次 `pip install`，ClickHouse 里就多一行。

仅仅九个月，[数据集就突破了 1 万亿行](https://clickhouse.com/blog/clickpy-one-trillion-rows)，如今下载总量[已超过 1.43 万亿](https://sql.clickhouse.com/?query=U0VMRUNUIGZvcm1hdFJlYWRhYmxlUXVhbnRpdHkoY291bnQoKSkgRlJPTSBweXBpLnB5cGk&run_query=true)，并以[每天超过 20 亿行](https://sql.clickhouse.com/?query=U0VMRUNUIGRhdGUsIGZvcm1hdFJlYWRhYmxlUXVhbnRpdHkoc3VtKGNvdW50KSkgQVMgdG90YWwgRlJPTSBweXBpLnB5cGlfZG93bmxvYWRzX3Blcl9kYXkgV0hFUkUgZGF0ZSA-IHRvZGF5KCkgLSBJTlRFUlZBTCAxIFdFRUsgR1JPVVAgQlkgZGF0ZSBPUkRFUiBCWSBkYXRlIEFTQw)的速度增长。

```sql
SELECT formatReadableQuantity(count()) as number_rows FROM pypi.pypi
```

```sql
SELECT date, sum(count) AS total
FROM pypi.pypi_downloads_per_day
GROUP BY date
ORDER BY date ASC
```

除了 Web 界面，包维护者和爱好者还可以通过 [sql.clickhouse.com](https://sql.clickhouse.com/?query_id=FSGUF4Z8QW3F1PQGGQFRXN) 只用 SQL 直接查询这个数据集。这个免费服务极受欢迎，现在**每月处理超过 50 万次查询**！（上面的示例查询用的就是这个服务。）

> 如果你好奇，我们[写过博客](https://clickhouse.com/blog/clickpy-one-trillion-rows)，也[记录了 ClickPy 的工作原理](https://github.com/ClickHouse/clickpy?tab=readme-ov-file#how-is-this-all-soo-fast-whats-the-secret-sauce)，包括它借助了哪些 ClickHouse 特性来在超过一万亿行的数据集上实现毫秒级性能，以及我们如何维护一个稳定、让用户能公平使用的公共服务。

## 欢迎 Ruby Central

在 ClickHouse，我们热爱大数据集。所以当 [Ruby Central](https://rubycentral.org/) 的 [Marty Haught](https://www.linkedin.com/in/martyhaught) 联系过来，问我们能否为 Ruby 社区提供类似服务时，我们非常兴奋：

> Hi Dale，
>
> RubyGems 团队的几位成员看到 ClickPy 网站后赞叹不已，想知道我们能不能为 RubyGems 做点类似的东西。你知道 ClickHouse 是否愿意为 OSS 包仓库托管分析数据吗？
>
> 谢谢，
> Marty

除了 PyPI 数据集，sql.clickhouse.com 还托管了 35 个以上的公共数据集，全部有文档说明、可以免费查询。再托管一个包数据集的机会——尤其是这样一个对开源社区有价值、技术上有趣、而且足够大的数据集——实在难以拒绝。

与 Marty 和 Ruby Central 团队的 [Samuel Giddens](https://segiddins.me/) 通了一次电话后，我们确认了一件或许并不意外的事：RubyGems 的数据结构与 PyPI 的数据非常相似。

## Ruby 数据集

[Ruby Central](https://rubycentral.org/) 是一家支持 Ruby 语言及其生态的非营利组织。除了别的事，他们还维护 RubyGems 包仓库和 `gem` 命令行工具——这是 Ruby 社区的基础设施。

如果你装过 Ruby 包（或叫「gem」），你就用过 RubyGems。和 Python 的 pip 很像，Ruby 开发者用一条简单命令安装包——`gem install rails`。

在幕后，这会向 RubyGems.org（Ruby Central 维护的中心包仓库）发起请求。开发者每安装一个 gem，就会记录下包名、版本、平台、时间戳等元数据。

这产生了几份有意思的数据集。

### 下载日志

每一行包含时间戳、包名与版本、平台信息，以及关于客户端环境的大量元数据，例如 Ruby 版本、操作系统、这次下载是否由 Bundler 或 CI 触发、以及国家和城市这类地理位置数据。它还记录了请求与响应的技术细节，包括 TLS 版本、HTTP 状态码、响应时间和缓存行为。这使它非常适合用来探索 Ruby 生态中的下载趋势、采用模式和使用场景。

下载日志是最大的数据集（截至 2025 年 4 月超过 1800 亿行），数据从 2017 年开始，也是我们最希望能尽量保持最新的那个。考虑到这个数据集的体量，Ruby Central 主动提出通过 GCS bucket 提供，采用 gzip 压缩的 NDJSON 格式，每小时交付一次文件。

### 每日聚合下载量

Ruby Central 还[发布了一份预聚合数据集](https://github.com/segiddins/gem-daily-downloads)，包含每个 gem 的按日统计。每行包括包名、日期、当天发生的下载次数（`daily_downloads`），以及截至该日的累计下载总量（`total_downloads`）。这份数据集会定期更新，可以[从 GitHub 下载](https://github.com/segiddins/gem-daily-downloads)。虽然它的元数据粒度和广度不如上面的原始数据集，但这个预聚合版本适合快速分析，不必扫描原始下载日志就能轻松看趋势。

> 有经验的 ClickHouse 用户可能会问：既然有原始数据，为什么还需要这份数据集？确实，我们可以在 ClickHouse 里用物化视图原生生成每日聚合下载量（见下文），甚至只是在查询里按天 `group by`。但这些聚合统计可以回溯到 2013 年，所以依然有用。

### 每周数据导出

Ruby Central 还[把 gem 元数据每周导出到 GitHub](https://github.com/segiddins/rubygems-org-db-dumps)，思路类似于 PyPI 提供的项目元数据数据集。它们提供的不只是下载量，而是关于 Ruby 生态的更丰富视角：

* **attestations** – 包含特定 gem 版本的签名元数据，其中有 SBOM 和安全证明（attestation），以 JSON blob 存储。
* **deletions** – 跟踪被移除的 gem 版本，记录 gem 名、版本、平台以及删除操作的用户。
* **dependencies** – 记录声明的 gem 依赖及其版本要求和作用域（例如 runtime 或 development）。
* **gem_downloads** – 存储每个 gem 版本的总下载次数，可用于某一时间点的流行度快照。
* **linksets** – 包含与每个 gem 关联的链接，例如主页、文档、源码和 issue tracker 的 URL。
* **rubygems** – 所有 gem 的主列表，带有名称、创建时间和组织信息等基础元数据。
* **versions** – 每个已发布 gem 版本的详细记录，包括作者、描述、许可证、依赖要求、校验和，以及是否已被 yank。

这些数据集让分析包的元数据、依赖和随时间变化的趋势变得容易——从 dashboard 到供应链洞察都由它们驱动。

后两份数据集通常在 GitHub 上按周更新。每日聚合下载量数据集采用增量更新，为最近 7 天新增文件；而每周数据导出的各张表则是整体替换当前文件。

另外，我们想确保所有加载都使用 ClickHouse 原生构件完成——尽量减少摄取逻辑和处理。

## 加载数据

### 下载日志

尽管是最大的数据集，下载日志实际上是最容易加载的。该数据集的结构如下：

```sql
CREATE TABLE rubygems.downloads
(
	`timestamp` DateTime,
	`request_path` String,
	`request_query` String,
	`user_agent` Tuple(
    	agent_name String,
    	agent_version String,
    	bundler String,
    	ci String,
    	command String,
    	jruby String,
    	options String,
    	platform Tuple(
        	cpu String,
        	os String,
        	version String),
    	ruby String,
    	rubygems String,
    	truffleruby String),
	`tls_cipher` String,
	`time_elapsed` Int64,
	`client_continent` String,
	`client_country` String,
	`client_region` String,
	`client_city` String,
	`client_latitude` String,
	`client_longitude` String,
	`client_timezone` String,
	`client_connection` String,
	`request` String,
	`request_host` String,
	`request_bytes` Int64,
	`http2` Bool,
	`tls` Bool,
	`tls_version` String,
	`response_status` Int64,
	`response_text` String,
	`response_bytes` Int64,
	`response_cache` String,
	`cache_state` String,
	`cache_lastuse` Float64,
	`cache_hits` Int64,
	`server_region` String,
	`server_datacenter` String,
	`gem` String,
	`version` String,
	`platform` String
)
ENGINE = MergeTree
ORDER BY (gem, toDate(timestamp))
```

Ruby Central 把这些日志以压缩 JSON 的形式推送到 GCS bucket。ClickHouse 原生支持从 GCS 读取 JSON 和 gzip 文件。例如，我们可以就地查询这些文件：

```sql
SELECT
  toStartOfMonth(timestamp) AS month,
  count()
FROM gcs('https://storage.googleapis.com/clickhouse-rubygems/backfill/2017//**/*.json.gz', '<HIDDEN>', '<HIDDEN>')
GROUP BY month
ORDER BY month DESC
LIMIT 12

┌──────month─┬───count()─┐
│ 2017-12-01 │ 662622048 │
│ 2017-11-01 │ 716549049 │
│ 2017-10-01 │ 693602509 │
│ 2017-09-01 │ 686176096 │
│ 2017-08-01 │ 608606033 │
│ 2017-07-01 │ 556639959 │
│ 2017-06-01 │ 487825551 │
└────────────┴───────────┘

7 rows in set. Elapsed: 252.989 sec. Processed 4.41 billion rows, 236.12 GB (17.44 million rows/s., 933.34 MB/s.)
Peak memory usage: 902.94 MiB.
```

要把历史数据加载进 ClickHouse，我们只是用 `INSERT INTO SELECT` 导入。例如下面这条查询导入了 2018 年全年数据（约 100 亿行，来自 12 万个文件、共 530 GB 压缩 JSON），耗时约 20 分钟。

```sql
INSERT INTO rubygems.downloads_2018
FROM s3Cluster('default', 'https://storage.googleapis.com/clickhouse-rubygems/backfill/2018/**/*.json.gz', '<HIDDEN>', '<HIDDEN>')
SETTINGS max_insert_threads = 16, min_insert_block_size_rows = 0, min_insert_block_size_bytes = 2083333333, parallel_distributed_insert_select = 2

0 rows in set. Elapsed: 1317.014 sec. Processed 10.14 billion rows, 562.52 GB (7.70 million rows/s., 427.12 MB/s.)
Peak memory usage: 47.25 GiB.
```

> 你可能注意到我们为这条查询调了参数。这些设置给导入分配了更多资源，并把 insert 在所有节点上并行化（[`parallel_distributed_insert_select = 2`](https://clickhouse.com/docs/operations/settings/settings#parallel_distributed_insert_select)），目的是尽量缩短加载时间。关于如何调优类似的导入，我们推荐这篇指南：[《Optimizing for S3 Insert and Read Performance》](https://clickhouse.com/docs/integrations/s3/performance)。

历史回填解决了，要消费新文件并插入 ClickHouse，我们用的是 [S3Queue 表引擎](https://clickhouse.com/docs/engines/table-engines/integrations/s3queue)。

（原文此处嵌入一段 S3Queue 讲解视频：<https://www.youtube.com/embed/lnbWFjfZxZ4>。）

这个表引擎支持从 S3（兼容 GCS）流式消费数据。随着文件被加入 bucket（每小时一次），ClickHouse 会自动处理这些文件并插入到指定表。有了这个能力，用户无需额外代码就能搭出简单的增量管道。

![s3_queue.gif](https://clickhouse.com/uploads/s3_queue_4b0b6ca7cb.gif)

这个引擎的工作方式是定期轮询 bucket、跟踪其中存在的文件，并把状态存在 ClickHouse Keeper 节点里。默认情况下，每次轮询取到的文件列表会与已存储的列表比对，从而识别出新文件。上图展示了新文件如何被处理（并加入 Keeper）以及插入到队列表中。队列表本身并不存储数据，但[增量物化视图](https://clickhouse.com/docs/materialized-view/incremental-materialized-view)可以订阅它，在把行插入到可查询的表之前做转换。

{{< figure src="/images/posts/clickhouse/blog-0094-announcing-ruby-gem-analytics-powered-by-clickhouse/01-flow.svg"
    caption="RubyGems 下载日志的摄取链路：Ruby Central 每小时把 gzip NDJSON 推到 GCS，S3Queue 表引擎轮询发现新文件并交给增量物化视图，最终写入原始表与日聚合表。" >}}

要搭建我们的管道，只需要两条 DDL 命令——一条建队列，另一条建增量物化视图，由它订阅变更并把结果推送到上面的 downloads 表。

```sql
CREATE TABLE rubygems.downloads_queue_2025_04_01
(
	`timestamp` DateTime,
	`request_path` String,
	`request_query` String,
    ...
	`gem` String,
	`version` String,
	`platform` String
)
ENGINE = S3Queue('https://storage.googleapis.com/clickhouse-rubygems/incremental/**/*.json.gz', '<HIDDEN>', '[HIDDEN]', 'JSONEachRow', 'gzip')
SETTINGS mode = 'ordered', s3queue_polling_min_timeout_ms='6000', s3queue_polling_max_timeout_ms='9000', s3queue_buckets = 30, s3queue_processing_threads_num = 10;
```

```sql
CREATE MATERIALIZED VIEW rubygems.downloads_2025_04_01_mv TO rubygems.downloads
AS SELECT *
FROM rubygems.downloads_queue_2025_04_01
```

几点重要说明：

* 文件本身的命名（在一小时之内）没有天然顺序。因此我们让 S3Queue 引擎工作在 `unordered` 模式。这要求表引擎跟踪所有文件（存在 Keeper 里），而不是利用天然排序（`ordered` 模式）。

  使用 ordered 模式需要保证文件按序交付。该模式的原理是维护一个「字典序最大的文件名」游标，用它来识别每次迭代中的新文件。如果文件乱序到达，就可能漏掉文件。当前的文件导出逻辑尚不能提供这种保证——所以用 `unordered` 模式。

  虽然 ordered 模式导入更高效（只需跟踪最后见过的文件），但它对文件的导出方式施加了额外约束。考虑到数据量（接近 2000 亿行），Ruby Central 团队希望导出能并行执行。这让排序变得不切实际：他们每小时每个 Fastly 区域产生一个文件，每个文件到达都会触发一个 Lambda 函数独立处理。这些 Lambda 调用是并发发生的，也没有可靠或可取的办法把它们的交付串行化。

  考虑到可能乱序交付，我们在 S3Queue 上使用 unordered 模式。

* 我们每天新建一个 S3Queue 和物化视图，同时删掉两天前的队列和视图。这样每个队列不必跟踪过多文件（少于 1000 个）。每天新建的队列也因此有 48 小时的多余窗口，以防文件迟到。

* 我们调整了队列的默认值，增大最小和最大轮询时间，并把可跟踪文件数提高到 2000。

* 注意 `**/*.json.gz` 这个模式提供了递归处理文件的能力。

* 我们用来加载这些数据的 [sql.clickhouse.com](https://sql.clickhouse.com) 环境有三个节点，每个 60 vCPU。设置项 `s3queue_processing_threads_num` 指定每台服务器用于文件处理的线程数。此外，ordered 模式还引入了 `s3queue_buckets` 设置。[按官方建议](https://clickhouse.com/docs/en/engines/table-engines/integrations/s3queue#ordered-mode)，我们把它设为副本数（3）乘以处理线程数（10）。

> 💡 **译注**：这里原文正文明确说「使用 `unordered` 模式」，但上面给出的 DDL 里写的是 `mode = 'ordered'`，两者矛盾——这是原文自身的不一致，本文照实保留。判断应以正文与后面两条理由为准：Ruby Central 的导出是「每区域每小时一个文件、由并发 Lambda 各自上传」，无法保证字典序交付，而 ordered 模式靠「最大文件名词典序游标」识别新文件，一旦乱序就会静默漏文件。漏文件在数据管道里是最坏的一类错误——不报错，只是数字偏小。宁可让 Keeper 多跟踪一些文件名（unordered 模式的代价），也不要冒静默丢数据的风险，这也是为什么他们要进一步「每天重建队列」把待跟踪文件数压回一千以内。

有了这些，数据就开始流动了。下面这条示例查询探索 [bundler gem](https://rubygems.org/gems/bundler) 的每小时下载量：

```sql
SELECT
	toStartOfHour(timestamp) AS hour,
	count()
FROM rubygems.downloads
WHERE gem = 'bundler' AND timestamp > today() - INTERVAL 1 WEEK
GROUP BY hour
ORDER BY hour ASC
```

把 2017 年以来的全部数据加载完成后，这个数据集总计约 1800 亿行，从约 9.5 TB 的 gzip JSON（解压后 160 TB）压缩到 ClickHouse 里不到 5 TB：

```sql
SELECT
   `table`,
   formatReadableSize(sum(data_compressed_bytes)) AS total_size
FROM system.columns
WHERE (database = 'rubygems') AND (`table` = 'downloads')
GROUP BY `table`
ORDER BY sum(data_compressed_bytes) DESC
```

### 每日聚合下载量

我们的第二份数据集托管在 GitHub 上，定期更新（大约每周一次）。

为了回填这份数据，我们只是克隆仓库，然后运行下面这条命令，用 clickhouse-local 解析文件并插入到我们的 Cloud 实例：

```bash
clickhouse local --query "SELECT replaceOne( _file, '.csv','')::Date as date, * FROM file('/data/rubygems/gem-daily-downloads/**/*.csv') FORMAT Native" | clickhouse client --host sql-clickhouse.clickhouse.com --secure --password <PASSWORD> --query "INSERT INTO rubygems.daily_downloads FORMAT Native"
```

要增量更新这份数据集，我们用一个简单脚本。

[这个 bash 脚本](https://pastila.nl/?00055456/4a1fc7fff4a462817198cb08730d3d96#HOieFBEhqSsNQsTVzQr+Pg==)通过向 ClickHouse 查询已摄取的最新日期，再从 [RubyGems GitHub 仓库](https://github.com/segiddins/gem-daily-downloads)下载缺失的 CSV 文件，来增量更新每日聚合下载量数据集。它循环遍历后续每一天，检查文件是否存在，若存在就用 ClickHouse 原生命令摄取。这确保数据集以最少的逻辑保持最新，且不需要外部编排。

与通过 GCS 和 S3Queue 引擎流式摄取的下载日志不同，这份数据集更小、已预聚合、且每周才更新一次——因此非常适合简单的「拉取并加载」模式。通过结合 ClickHouse 查询远程文件并就地摄取的能力，脚本保持轻量的同时确保 [sql.clickhouse.com](https://sql.clickhouse.com) 上公共数据集的连续性。

我们在 [Google Cloud Run](https://cloud.google.com/run?hl=en) 上运行这个脚本。

**截至 2025 年 4 月，这份数据集约 6 亿行。**

### 每周数据导出

每周数据导出同样放在 GitHub 上，但它们是整体更新的，即每次更新替换所有文件。属于某个数据集的所有文件都可以在一个目录里找到，例如 [Ruby Gems 及其元数据的完整列表](https://github.com/segiddins/rubygems-org-db-dumps/tree/main/tables/rubygems)。

这让文件很容易消费。我们直接用一个 [refreshable materialized view](https://clickhouse.com/docs/materialized-view/refreshable-materialized-view)，它会周期性执行一条导入查询，把结果发送到目标表。同样的方式既能用于初次加载，也能用于增量加载。

![refreshable-mv-simple.gif](https://clickhouse.com/uploads/refreshable_mv_simple_099e709037.gif)

例如，下面这个 refreshable materialized view 每周执行一次，用 [url 函数](https://clickhouse.com/docs/sql-reference/table-functions/url)从 [GitHub 目录](https://raw.githubusercontent.com/segiddins/rubygems-org-db-dumps/refs/heads/main/tables/rubygems/part_{0..100}.csv)读取 Ruby Gems 包文件。

```sql
CREATE MATERIALIZED VIEW rubygems.rubygems_mv
REFRESH EVERY 1 WEEK APPEND TO rubygems.rubygems
(
	`id` UInt32,
	`name` String,
	`created_at` DateTime64(6),
	`updated_at` DateTime64(6),
	`indexed` LowCardinality(String),
	`organization_id` LowCardinality(String)
)
AS SELECT *
FROM url('https://raw.githubusercontent.com/segiddins/rubygems-org-db-dumps/refs/heads/main/tables/rubygems/part_{0..100}.csv', 'CSVWithNames')
```

这个视图把数据发送到 `rubygems.rubygems` 表：

```sql
CREATE TABLE rubygems.rubygems
(
	`id` UInt32,
	`name` String,
	`created_at` DateTime64(6),
	`updated_at` DateTime64(6),
	`indexed` LowCardinality(String),
	`organization_id` LowCardinality(String)
)
ENGINE = ReplacingMergeTree
ORDER BY (name, id)
```

> 想把这些数据以及每周数据导出中的其他表加载到自己的 ClickHouse 实例的用户，只需创建上面这张表并运行 `INSERT INTO SELECT * FROM url('https://raw.githubusercontent.com/segiddins/rubygems-org-db-dumps/refs/heads/main/tables/rubygems/part_{0..100}.csv', 'CSVWithNames')`。其他表的结构可以看这条 [sql.clickhouse.com 查询](https://sql.clickhouse.com/?query=U0hPVyBDUkVBVEUgVEFCTEUgcnVieWdlbXMudmVyc2lvbnM)。

关于这个视图和排序键，有几点重要说明。

该视图使用了 `APPEND` 子句。这意味着所有行都会**追加**到目标表 `rubygems.rubygems`，而不是默认的替换策略。

上述策略意味着 Ruby Gems 数据会包含重复行。为解决这个问题，我们使用 ReplacingMergeTree，它基于排序键的唯一取值（上面的例子中是 `name` 和 `id`——这两者唯一标识一个包）去重。这个去重过程是最终一致的，重复行会在后台合并过程中被移除。

要应对这一点，我们可以在查询这些表时使用 `FINAL` 关键字，在查询时移除仍未合并的重复行；或者确保按排序键做聚合。这里开销预计可以忽略，因为数据量很小，只有约几百万行。

注意这些表（对 ClickHouse 而言）都相对较小，主要提供元数据。正如我们下面要演示的，这对把数据与其他数据集 join 起来很有用：

```sql
SELECT
	name,
	formatReadableQuantity(total_rows) AS total_rows,
	formatReadableSize(total_bytes_uncompressed) AS total_size
FROM system.tables
WHERE (database = 'rubygems') AND (engine LIKE '%ReplacingMergeTree')
```

## 物化视图

和 ClickPy 类似，我们想创建增量物化视图来加速用户的常见查询。

在最简单的形式下，增量物化视图就是一条在向某张表插入数据时被触发的查询。

关键在于这样一个概念：物化视图本身不持有任何数据。它们只是对插入的行执行一条查询，并把结果发送到另一张「目标表」存储。

重要的是，运行的查询可以把行聚合为更小的结果集，让针对目标表的查询跑得更快。这种做法实际上把工作从**查询时**搬到了**插入时**。

（原文此处嵌入一段物化视图讲解视频：<https://www.youtube.com/embed/QUigKP7iy7Y>。）

举个例子，我们可以用原始下载日志的数据重建每日聚合下载量。

> 这里的主要动机是：聚合日志实际上是估计值且每周更新，而物化视图的结果是精确的、每小时更新。这也算一个简单的例子 :)

```sql
CREATE MATERIALIZED VIEW rubygems.downloads_per_day_mv TO rubygems.downloads_per_day
AS SELECT
	toDate(timestamp) AS date,
	gem,
	count() AS count
FROM rubygems.downloads
GROUP BY
	date,
	gem
```

这个视图会在数据块插入 `downloads` 表时，对数据块执行下面的聚合。

```sql
SELECT
	toDate(timestamp) AS date,
	gem,
	count() AS count
FROM rubygems.downloads
GROUP BY
	date,
	gem
```

结果被发送到「目标表」`rubygems.downloads_per_day`。这张表有一个特殊的引擎配置：

```sql
CREATE TABLE rubygems.downloads_per_day
(
	`date` Date,
	`gem` String,
	`count` UInt64
)
ENGINE = SummingMergeTree
ORDER BY (gem, date)
```

[SummingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/summingmergetree) 会把具有相同 `ORDER BY` 键（此处是 gem 和 date）的所有行替换为一行，该行对数值类型的列存放汇总值。相同项目取值的行会被异步合并，计数被求和——这就是「Summing」的由来。这种求和特性意味着它可以随着新数据进入 `downloads` 表而增量更新。

为了说明这有多有用，假设我们想查看 bundler gem 的每日下载量。用原始的 `downloads` 表：

```sql
SELECT toDate(timestamp) as date, count() AS count
FROM rubygems.downloads WHERE gem = 'bundler'
GROUP BY gem, date ORDER BY date ASC
```

对大多数人来说，这条查询大概要跑 7–10 秒。对比一下使用物化视图表 `dowloads_per_day` 的等价查询：

```sql
SELECT date, sum(count) AS count
FROM rubygems.downloads_per_day WHERE gem = 'bundler'
GROUP BY gem, date ORDER BY date ASC
```

肯定快了一点点！这就是增量物化视图的威力——我们把计算从查询时移到了插入时。

我们还维护了另外几个物化视图，会在下面的查询中用到，并计划随着时间推移和按需扩展它们。

## 示例查询

为了让用户能快速上手，我们整理了一些示例查询。它们大体上覆盖了 ClickPy 中使用的查询。欢迎试用下面的任意查询，或者前往 [sql.clickhouse.com](https://sql.clickhouse.com/?query_id=HVMKR3JXFT4DA8NMAPGXKM&chart=eyJ0eXBlIjoibGluZSIsImNvbmZpZyI6eyJ0aXRsZSI6IkdlbSBkb3dubG9hZHMgb3ZlciB0aW1lIiwieGF4aXMiOiJkYXRlIiwieWF4aXMiOiJ0b3RhbF9kb3dubG9hZHMifX0) 查看完整目录。

### 下载量最高的 gem

使用上面那个物化视图：

```sql
SELECT
   gem,
   sum(count) AS total_downloads
FROM rubygems.downloads_per_day
GROUP BY gem
ORDER BY total_downloads DESC
LIMIT 5
```

### 新兴 gem

这条查询使用物化视图 [`gems_downloads_max_min`](https://sql.clickhouse.com/?query=U0hPVyBDUkVBVEUgVEFCTEUgcnVieWdlbXMuZ2Vtc19kb3dubG9hZHNfbWF4X21pbg)，它维护每个 gem 被下载的最早和最晚日期。

```sql
WITH (
   SELECT max(max_date)
   FROM rubygems.gems_downloads_max_min
) AS max_date
SELECT
   gem,
   sum(count) AS c
FROM rubygems.downloads_per_day
WHERE gem IN (
   SELECT name
   FROM rubygems.gems_downloads_max_min
   GROUP BY name
   HAVING min(min_date) >= (max_date - toIntervalMonth(3))
)
GROUP BY gem
ORDER BY c DESC
LIMIT 7
SETTINGS enable_analyzer=0
```

### 某个 gem 的下载量随时间变化

如果按天粒度就够，可以用 `downloads_per_day` 视图。以 bundler gem 为例：

```sql
SELECT
	date,
	sum(count) AS total_downloads
FROM rubygems.downloads_per_day
WHERE (gem = 'bundler')
GROUP BY date
ORDER BY date ASC
```

需要更细粒度分析时，可以使用全保真的下载事件（这种情况下我们建议加上日期范围过滤）。

```sql
SELECT 
  toStartOfHour(timestamp) as hour,
  count() as total_downloads
FROM rubygems.downloads
WHERE (gem = 'bundler') AND timestamp > now() - INTERVAL 2 DAYS
GROUP BY hour
ORDER BY hour ASC
```

### 按 Ruby 版本统计的下载量随时间变化

以 bundler gem 为例：

```sql
--Daily gem downloads by version over time. NOTE - We recommended applying a time range (weeks max) to avoid quota limits.
WITH top_versions AS
	(
    	SELECT user_agent.ruby
    	FROM rubygems.downloads
    	WHERE (timestamp BETWEEN '2025-01-01' AND '2025-04-03') AND (gem = 'bundler')
    	GROUP BY user_agent.ruby
    	ORDER BY count() DESC
    	LIMIT 10
	)
SELECT
	user_agent.ruby AS ruby_version,
	toStartOfHour(timestamp) AS hour,
	count() AS downloads
FROM rubygems.downloads
WHERE (timestamp BETWEEN '2025-01-01' AND '2025-04-03') AND (gem = 'bundler') AND user_agent.ruby IN top_versions
GROUP BY
	hour,
	ruby_version
ORDER BY
	hour DESC,
	ruby_version ASC
```

> 未来我们会提供物化视图来加速这条查询。

### 按操作系统统计的下载量随时间变化

以 bundler gem 为例：

```sql
WITH systems AS
	(
    	SELECT user_agent.platform.os
    	FROM rubygems.downloads
    	WHERE (timestamp BETWEEN '2025-01-01' AND '2025-04-03')AND (gem = 'bundler') AND (user_agent.platform.os NOT IN ('', 'unknown'))
    	GROUP BY user_agent.platform.os
    	ORDER BY count() DESC
    	LIMIT 5
	)
SELECT
	user_agent.platform.os AS name,
	toStartOfHour(timestamp) AS hour,
	count() AS total_downloads
FROM rubygems.downloads
WHERE (timestamp BETWEEN '2025-01-01' AND '2025-04-03') AND (gem = 'bundler') AND (user_agent.platform.os IN (systems))
GROUP BY
	name,
	hour
ORDER BY
	hour ASC,
	name DESC
```

> 未来我们会提供物化视图来加速这条查询。

### 最新 gem 版本的下载量（使用字典）

有些查询需要我们使用不止一张表。每周元数据表对更复杂的查询尤其有用。

我们还提供了一些字典供用户加速查询。这些内存结构支持键值查找。例如，下面两个字典让用户可以从 gem 名查到 id，反之亦然：

```sql
CREATE DICTIONARY rubygems.name_to_id
(
	`name` String,
	`id` UInt64
)
PRIMARY KEY name
SOURCE(CLICKHOUSE(QUERY 'SELECT name, id FROM rubygems.rubygems'))
LIFETIME(MIN 86400 MAX 90000)
LAYOUT(COMPLEX_KEY_HASHED())

CREATE DICTIONARY rubygems.id_to_name
(
	`id` UInt64,
	`name` String
)
PRIMARY KEY id
SOURCE(CLICKHOUSE(QUERY 'SELECT id, name FROM rubygems.rubygems'))
LIFETIME(MIN 86400 MAX 90000)
LAYOUT(FLAT())
```

> 想进一步了解字典，我们推荐[「Dictionary」文档指南](https://clickhouse.com/docs/dictionary)。

例如，查询 bundler gem 的 id：

```sql
SELECT dictGet(rubygems.name_to_id, 'id', 'bundler') AS gem_id
```

反过来，从 id `19969` 查名字：

```sql
SELECT dictGet(rubygems.id_to_name, 'name', 19969) AS gem_name
```

这在每周数据集中特别有用，因为并非所有表都带 gem 名。例如，要查某个 gem 的最新版本，我们可以用 `versions` 表，借助上面的字典拿到所需的 id：

```sql
SELECT canonical_number
FROM rubygems.versions
WHERE rubygem_id = dictGet(rubygems.name_to_id, 'id', 'bundler')
ORDER BY arrayMap(x -> toUInt8OrDefault(x, 0), splitByChar('.', canonical_number)) DESC
LIMIT 1
```

现在我们可以把它和 `downloads` 表结合起来，查该 gem 最新版本的每周下载量。

```sql
WITH (
    	SELECT canonical_number
    	FROM rubygems.versions
    	WHERE rubygem_id = dictGet(rubygems.name_to_id, 'id', 'bundler')
    	ORDER BY arrayMap(x -> toUInt8OrDefault(x, 0), splitByChar('.', canonical_number)) DESC
    	LIMIT 1
	) AS latest_version
SELECT
	toStartOfWeek(timestamp) AS week,
	count() AS downloads
FROM rubygems.downloads
WHERE (gem = 'bundler') AND (version = latest_version)
GROUP BY week
ORDER BY week ASC
```

## 结论与后续计划

我们才刚开始做 Ruby Gem 分析，还有很多规划。

接下来：我们会增加更多物化视图，并改造 ClickPy 的 UI 以支持 Ruby 数据集，让开发者能通过交互式 Web 体验轻松探索 gem 趋势。ClickGems，有人要吗？

在那之前，研究者、维护者和好奇的开发者都可以在 [sql.clickhouse.com](https://sql.clickhouse.com) 上自由查询这些数据，既支持原始下载日志，也支持预聚合的每日统计。

非常感谢 Marty、Samuel 以及更广泛的 Ruby Central 社区的合作、鼓励和持续支持，让这件事成为可能。

## 总结

- **零编排摄取的关键是 S3Queue + 增量物化视图这对组合**：S3Queue 负责「发现并消费新文件」，物化视图负责「消费即转换」，两条 DDL 就把每小时文件流接进了可查询的表，不需要外部调度器。
- **unordered 与 ordered 的取舍本质是「谁保证顺序」**：ordered 模式便宜（只记一个游标）但要求源端保证乱序不发生，一旦破坏就静默丢文件；unordered 模式靠 Keeper 记录全部文件名换正确性，代价是状态膨胀——所以他们每天重建队列，把跟踪量压到一千以内。
- **压缩率是这类公开数据集能存在的经济前提**：9.5 TB gzip（解压 160 TB）落进 ClickHouse 不到 5 TB，比源端 gzip 还小，因为列式存储 + 排序键 `(gem, toDate(timestamp))` 让同 gem 的数据高度相似。
- **「计算搬到写入时」是物化视图的唯一卖点**：bundler 日下载从 7–10 秒降到毫秒级，不是因为索引更聪明，而是因为聚合已经在插入时做完了。代价是插入路径变长、且只对「可增量聚合」的查询有效。
- **预聚合数据集与自建聚合互为校验**：Ruby Central 的 `gem-daily-downloads` 是估计值、每周更新，回溯到 2013 年；自建物化视图精确、每小时更新，但只从 2017 年起。两者不是替代关系。
- **`APPEND` + `ReplacingMergeTree` 是一个常用但需记住代价的搭配**：重复行靠后台合并最终消除，查询时要么加 `FINAL`，要么自己按排序键聚合——数据量小时可忽略，数据量大时会变成真实的查询成本。
