# VictoriaLogs vs Loki、Elasticsearch、OpenSearch、SigNoz 和 ClickStack：结构化日志写入对比

> 原文标题：VictoriaLogs vs Loki, Elasticsearch, OpenSearch, SigNoz and ClickStack on structured log ingestion
> 原文链接：https://victoriametrics.com/blog/structured-log-ingestion-benchmark/
> 发布日期：2026-10-29

---


## 核心要点

- VictoriaLogs 在每个速率下用的内存都最少，在 40k 行/秒时比 Loki 少 14 倍
- 它与 Elasticsearch 在 2 个默认值上不同
- 为了让测试简单，每个系统都以单机模式运行在自己独立的 Kubernetes 节点上（GCP 上的 n2d-standard-8，8 vCPU、32 GB 内存）
- 测试环境：一个写入器把相同的日志发给 6 个系统
- 速率从 10k 行/秒开始，每 10 分钟增加 10k，直到 180k 行/秒

## 导读

在 VictoriaMetrics，我们持续对自己的产品做基准测试。这帮助我们保持竞争力，并让每个版本都更好。随着 VictoriaLogs 被更多团队采用，越来越多人问我们：它适合哪些用例，切换到它能得到什么。所以我们把基准测试发布成一个[公开仓库](https://github.com/VictoriaMetrics/logs-benchmark)，任何人都可以跑来复现我们的结果，我们也会继续公开地开发它。（全文分 5 个小节展开。）

---

这不是一篇让你「无论什么情况都该换用 VictoriaLogs」的营销文。相反，如果你在收集结构化日志——在 Kubernetes 上或任何其他地方——它应该能帮你选到合适的工具，以及适合你的那些取舍。

对比不同系统的基准测试总是充满争议，因为每个系统擅长的用例不同。本文只测一种情况：写入结构化日志，也就是每一行都有命名字段的那种，Kubernetes 上很多服务就是这么写的。每个系统都跑在同一规格的一台机器上。查询性能、集群模式与对象存储会在后续文章里覆盖。

单看写入速度并不能告诉你该选哪个系统，所以本文也会扒一扒它们的内部：

- 为什么 Loki 写入量最高，一块简单的仪表盘查询却要花几分钟？
- 为什么 SigNoz 和 ClickStack 落后于 VictoriaLogs，尽管三者都把日志存成列？
- 为什么 Elasticsearch 和 OpenSearch 需要那么多磁盘？

这些答案能帮你规划硬件和成本，并在日志增长时避免意外。

## 测试与环境

我们测试了截至 2026 年 10 月的 6 个系统的近期版本，设置尽量贴近默认值：

- VictoriaLogs [v1.53.0](https://github.com/VictoriaMetrics/VictoriaLogs/releases/tag/v1.53.0)
- Loki [3.7.8](https://github.com/grafana/loki/releases/tag/v3.7.8)
- Elasticsearch [9.5.5](https://github.com/elastic/elasticsearch/releases/tag/v9.5.5)
- OpenSearch [3.9.0](https://github.com/opensearch-project/OpenSearch/releases/tag/v3.9.0)
- SigNoz [v0.145.0](https://github.com/SigNoz/signoz/releases/tag/v0.145.0)
- ClickStack [2.39.1](https://github.com/hyperdxio/hyperdx/releases/tag/%40hyperdx/app%402.39.1)

我们改了几项设置，以便每个系统都能在单节点上跑到自己设计的极限，比如 Loki 的写入限制。VictoriaLogs 不需要任何改动，因为它被设计成开箱即用就给出最好的性能（[文档](https://docs.victoriametrics.com/victorialogs/#tuning)）。[仓库](https://github.com/VictoriaMetrics/logs-benchmark/tree/main/deploy/systems)里解释了每一处改动。

为了让测试简单，每个系统都以单机模式运行在自己独立的 Kubernetes 节点上（GCP 上的 n2d-standard-8，8 vCPU、32 GB 内存）。SigNoz 和 ClickStack 把日志存在 ClickHouse 里，而 ClickHouse 自己无法接收日志采集器发来的日志。所以每个技术栈都在同一节点上跑一个自己的 collector（基于 OpenTelemetry collector），与 ClickHouse 并列。

[](https://victoriametrics.com/blog/structured-log-ingestion-benchmark/setup.webp)测试环境：一个写入器把相同的日志发给 6 个系统。

我们同时把相同的日志发给每个系统。速率从 10k 行/秒开始，每 10 分钟增加 10k，直到 180k 行/秒。一个系统的最大写入速率，就是它成功存储过的最高速率，按完整 10 分钟一档取平均。如果某个系统崩了，我们只统计它第一次崩溃之前的档位，因为崩溃就是它的极限。

[](https://victoriametrics.com/blog/structured-log-ingestion-benchmark/ramp.webp)最大写入速率是怎么读出来的。

我们统计每个系统**实际存储**的行数，而不是它**接收**的行数。比如 SigNoz 和 ClickStack，collector 一收到行就应答，所以 collector 崩溃时会丢掉那些已经被接收的行。Loki 是个例外：它没有低成本的方式统计已存储的行数，但它在应答之前会把每一行写进 write-ahead log，所以对 Loki 我们统计已接收的行数。

> 💡 **译注**：这个区分很关键。「已接收」是客户端视角的成功，而「已存储」才是系统真正的持久化能力。很多日志平台的压测报告只报接收速率，一旦在链路中加入缓冲/异步应答，数字就会虚高。本文用 write-ahead log 作为 Loki 的兜底统计口径，是这类对比里比较克制的一种处理。

写入速率只是故事的一半。为了展示它与查询速度的关系，我们用相同的日志以 35k 行/秒给 VictoriaLogs、Elasticsearch 和 Loki 灌了 4 小时，然后在冷缓存下给几个常见查询计时。查询部分我们会在后续文章里深入。

下图示意整个压测的阶梯式上升过程，以及「最大写入速率」是怎么从崩溃点反推的：

```
  写入速率 (千行/秒)
   180 ┤                                    ┌──── ✗ 崩溃/跟不上的起点
   170 ┤                              ┌─────┘
     …  │                        ……
    40 ┤            ┌─────────────┘
    30 ┤      ┌─────┘
    20 ┤┌─────┘
    10 ┤┘
       └──┬────┬────┬────┬────┬────┬────┬────▶ 时间
          10m  20m  30m  40m  50m  60m  70m

  每一档持续 10 分钟；最大写入速率 = 「崩溃前最后一档」的平均速率
```

## 每个系统收到的负载

日志可以是任何东西，从纯文本到带几百个字段的宽事件（wide event）。这次测试取中间值：一条带 30 到 40 个字段的结构化日志行，这在 Kubernetes 上很典型。应用自己写其中大约 20 到 30 个字段，日志采集器再加上约 10 个，比如 namespace、node 和 labels。

设想一个 125 个节点的 Kubernetes 集群，每个节点跑着 40 个不同应用的 pod。每个 pod 的日志构成一条 log stream，所以这个集群有 5,000 条 log stream。这是一个中等规模的集群，与我们在 VictoriaLogs 用户中见到的很多集群类似。

[](https://victoriametrics.com/blog/structured-log-ingestion-benchmark/workload.webp)测试中的一条日志行，字段按变化频率分组。

我们想看到每个系统在自身设计下能走多远。所以每个系统收到的是它偏好的格式。比如 Loki 通常从 Grafana Alloy 接收 protobuf。我们不会把同一种格式（比如 OTLP）发给所有系统。如果那么做，我们也会在测量每个系统转换该格式的能力，而不只是它存储日志的能力。

实践中，日志常常先是 stdout 上的 JSON。所以日志采集器必须做转换，这也要消耗 CPU。如果有足够多的读者要求，我们也可以用一个统一格式（比如 JSON 或 OTLP）来跑这个测试。

> 💡 **译注**：把「原生格式」作为默认口径，是在尽量剥离「格式转换开销」这一与存储引擎无关的变量。这对存储引擎是公平的，但对运维现实不够公平——生产里你通常只能给某个采集器一种输出格式。作者在文末也坦承了这个取舍，并留了统一格式的测试作为后续。

## 结果

主写入测试我们跑了 3 次，下面的结果是 3 次运行的中位数。完整表格在[仓库](https://github.com/VictoriaMetrics/logs-benchmark/tree/main/results/2026-10-ingest)里。

对 SigNoz 和 ClickStack，CPU 与内存数字包含了 collector、ClickHouse 及其辅助服务。

本文提到的少数额外测试（比如查询那部分）是仓库之外的一次性运行。

### 最大写入速率（行/秒）

[](https://victoriametrics.com/blog/structured-log-ingestion-benchmark/max-rate.webp)各系统的最大写入速率。

- **Loki** 写入最多，139k 行/秒。
- **VictoriaLogs** 第二，120k。
- **Elasticsearch、OpenSearch 和 ClickStack** 达到 28k 到 48k。
- **SigNoz** 达到 10k 行/秒，在 20k 时崩溃。

一行大约是 930 字节 JSON，所以 120k 行/秒约等于 106 MiB/s，或者说每天约 9 TiB 的原始日志。

这些数字每一个都带着查询速度、成本或日志类型上的取舍。我们在[为什么结果是这样](#why-the-results-look-this-way) 一节里解释。

### CPU 使用（核）

各写入速率下的平均 CPU 核数。每条线终止于该系统的最大写入速率。

[](https://victoriametrics.com/blog/structured-log-ingestion-benchmark/cpu-by-rate2.webp)各写入速率下的 CPU 使用。

- 在 10k 行/秒——唯一一个所有系统都能处理的速率——**VictoriaLogs 和 Loki** 用了 0.4 核，**ClickStack** 0.9 核，**Elasticsearch** 1.0 核，**OpenSearch** 1.5 核，**SigNoz** 4.2 核。
- 差距随速率扩大。在 40k 行/秒时，**VictoriaLogs 和 Loki** 用了 1.6 核，**ClickStack** 4.0 核，**Elasticsearch** 5.2 核。
- 在 120k 行/秒时，**Loki** 用了 6.1 核，**VictoriaLogs** 7.2 核。

在这个测试里，CPU 是大多数系统的瓶颈。

### 内存使用（GiB）

各写入速率下的峰值内存，不含操作系统 page cache。一条线终止于该系统还能跟得上的最后一个速率。

[](https://victoriametrics.com/blog/structured-log-ingestion-benchmark/memory-by-rate.webp)各写入速率下的内存使用。

- **VictoriaLogs** 在每个速率下用的内存都最少，在 40k 行/秒时比 Loki 少 14 倍。
- **Elasticsearch 和 OpenSearch** 无论速率高低都约占 17 GiB，因为它们在启动时就预留了固定大小的 heap。默认情况下 Elasticsearch 把它设为机器内存的一半（[源码](https://github.com/elastic/elasticsearch/blob/v9.5.5/distribution/tools/server-cli/src/main/java/org/elasticsearch/server/cli/MachineDependentHeap.java#L128-L143)）。OpenSearch 不会自动计算，所以我们给了它同样的大小。
- **ClickStack** 在 10k 行/秒时用 1.3 GiB，40k 行/秒时用 2.2 GiB。
- **SigNoz** 在 10k 行/秒时用 3.1 GiB，这也是它在图上的唯一一个点。

内存决定了机器必须多大、多贵，也决定了还剩多少内存可以用来做缓存和查询。

### 磁盘空间

这张图展示每个系统存一百万行日志需要多少磁盘。作为参照，一百万行原始 JSON 大约是 887 MiB。SigNoz 是 N/A，因为它的 collector 一直崩溃，存下的行太少，而且不同运行之间数字变化太大、无法比较。

[](https://victoriametrics.com/blog/structured-log-ingestion-benchmark/disk-space.webp)每一百万行所需的磁盘空间。

- **VictoriaLogs** 需要的磁盘最少，其次是 **ClickStack** 和 **Loki**。
- **Elasticsearch** 需要的磁盘将近是 VictoriaLogs 的 5 倍，**OpenSearch** 是 10 倍。

日志往往要保留数周，所以磁盘增长很快。举例来说，50k 行/秒跑 30 天的日志，在 VictoriaLogs 里约占 7 TiB，在 Loki 里 12 TiB，在 Elasticsearch 里 33 TiB。

### 磁盘写入

这张表展示每个系统每存一行要向磁盘写多少字节。这比最终的磁盘占用更大，因为每个系统都会不时重写自己的数据，以保持紧凑和可检索。N/A 表示该系统跟不上那个速率。

| System | 10k | 20k | 40k | 80k | 120k | 150k |
| --- | --- | --- | --- | --- | --- | --- |
| Loki (protobuf) | 1,108 | 1,234 | 1,411 | 1,251 | 1,210 | N/A |
| VictoriaLogs | 323 | 284 | 226 | 223 | 163 | N/A |
| Elasticsearch | 1,393 | 1,815 | 1,917 | N/A | N/A | N/A |
| OpenSearch | 2,295 | 3,197 | N/A | N/A | N/A | N/A |
| SigNoz | 1,420 | N/A | N/A | N/A | N/A | N/A |
| ClickStack | 414 | 461 | 572 | N/A | N/A | N/A |

VictoriaLogs 每行写入磁盘的字节也最少，而且在更高速率下更少，因为它一次写入更多行时压缩得更好。Loki 每行的写入量是 3 到 7 倍，取决于速率。

这很重要，因为每块磁盘每秒能写多少字节都有上限，而更快的磁盘更贵。我们的测试用的是 GCP 上 500 GiB 的 pd-balanced 磁盘，最多能写 280 MiB/s，所以没有系统在耗尽 CPU 之前触到这个上限。尽管如此，VictoriaLogs 让你可以用更便宜的磁盘，而在你自己的硬件上，它会慢得多地磨损你的 SSD。

下图把「写入放大」这件事画出来——同一行日志，不同系统对磁盘造成的实际写入量差异：

```
  每存 1 行日志，向磁盘写入的字节数 (10k 行/秒 档)

  OpenSearch     ████████████████████████████████████████  2,295
  Elasticsearch  ████████████████████████                  1,393
  SigNoz         █████████████████████████                 1,420
  Loki           ███████████████████                       1,108
  ClickStack     ███████                                     414
  VictoriaLogs   █████                                       323

  └─ 数字越小 = 磁盘寿命压力越小、可用更便宜的盘 ────────────┘
```

## 为什么结果是这样

本节各小节解释结果背后的设计原因。

### Loki

Loki 的高写入速率让我们意外，但它的设计解释了这一点。Loki 的构建目标是存储大量日志，之后再在较短时间范围内读少量 stream。所以它只索引 stream label（在这里是 node 和 app），并把每一行原样存储。相比之下，VictoriaLogs 把每一行拆成字段、并分别存储每个字段，所以之后的查询更快。这让它在 120k 行/秒时比 Loki 多花约 18% 的 CPU。

你把日志发给 Loki 的方式也很重要。Grafana Alloy 和 Vector 默认发 protobuf，而 Fluent Bit、Fluentd 和 Logstash 发 JSON。用 JSON 时，Loki 在另一次运行里只达到约 99k 行/秒，低于 VictoriaLogs，因为处理 JSON 对它来说比 protobuf 贵得多。所以如果你跑 Loki，优先用 Alloy 或 Vector。

Loki 的设计有 3 项代价。第一项是内存。Loki 把每条 stream 最新的行留在内存里，以便一起压缩。这意味着它的内存随 stream 数量增长。集群更大，stream 就更多；任何集群在部署期间也会如此，因为每个新 pod 都开启新 stream。为了看清这要占多少内存，我们又用 10,000 和 15,000 条 stream 跑了测试。

[](https://victoriametrics.com/blog/structured-log-ingestion-benchmark/loki-streams.webp)Loki 与 VictoriaLogs 在 5,000、10,000 和 15,000 条 stream 下的表现。

在 15,000 条 stream 时，Loki 在 60k 行/秒处内存耗尽被杀掉。VictoriaLogs 在 stream 数量为 3 倍时只多用了 0.2 GiB。更多内存意味着更大的机器，以及留给查询缓存的更少内存。

第二项代价是磁盘。Loki 把行当纯文本压缩。它不像 VictoriaLogs 和 ClickHouse 那样利用行内部的字段做更好的压缩，所以它需要的磁盘是 VictoriaLogs 的 1.8 倍。

第三项代价——也是最要紧的——是查询时间。Loki 只能靠 label 缩小查询范围。其他任何东西，一个词或一个字段值，都意味着要对匹配 stream 的每一行做解压和扫描。在同一批日志上，环境里那些查询的耗时如下。

| Question | Time range | VictoriaLogs (s) | Loki (s) |
| --- | --- | --- | --- |
| Count the errors of one app | 1 hour | 0.06 | 3.5 |
| Count the errors of every app | 1 hour | 0.59 | 171 |
| Newest 100 lines with a common word | 1 hour | 2.5 | 32 |
| p99 latency of every app | 1 hour | 1.9 | 302 |
| Top 10 request paths | 1 hour | 8.8 | refused, more than 500 series |

> 💡 **译注**：最后一行 Loki「拒绝查询」不是性能问题，而是高基数保护：Loki 对查询能涉及的 series 数量有上限（`max_query_series`），防止一条查询把整个集群拖垮。这也侧面说明，在 Loki 里「按某字段做 Top N 聚合」这类需求本身就和它的索引模型不对付。

这些在调查事故或构建仪表盘、告警时都是日常问题。除了第一条，Loki 在所有这些上都花了半分钟以上，或者干脆拒绝回答。第一条查询通过 label 只读一个应用，即便这样也比 VictoriaLogs 慢了将近 60 倍。

Loki 正在加入更快搜索字段的手段，比如 Bloom filter，但它们仍是实验性的、默认关闭，且在单节点上不可用，所以我们没有开启。

这些慢查询并不说明 Loki 一般意义上不适合日志。它的设计目标是把日志低成本地存放在对象存储里，并在你需要跑大查询时横向扩展到大量 query worker。在我们的单机上，统计所有应用一小时的错误数花了 171 秒，用掉 8 核里的大约一半。粗略估算，要在大约 2 秒内回答，同样的扫描需要约 300 核。所以如果你想把大量日志廉价地存在对象存储里，并且只读取其中一小部分，或者愿意为很多核付费来快速搜索，Loki 适合你。

如果这比你愿意付出的更多，而你仍然需要仪表盘和搜索在数秒内给出答案，那就继续往下读。

### Elasticsearch 与 OpenSearch

OpenSearch 是 Elasticsearch 的一个 fork，所以这一节主要讲 Elasticsearch，最后说明 OpenSearch 的不同之处。

Loki 几乎不建索引，并在查询时为此付出代价。Elasticsearch 正相反。它把每一行存成 3 种形态：

- **该行的原始 JSON。**
- **一个倒排索引（inverted index）**，一个把每个词和每个值映射到包含它的那些行的字典，这样搜索可以直接跳到匹配的行。
- **再把字段以列的形式存一遍**（doc values），用于排序和聚合。

[](https://victoriametrics.com/blog/structured-log-ingestion-benchmark/inverted-index.webp)倒排索引如何找到一个词。

这些让写入变得昂贵。在 40k 行/秒时，Elasticsearch 用了 5.2 核，而 VictoriaLogs 和 Loki 是 1.6 核，并且在约 48k 行/秒时耗尽 CPU。瓶颈是 CPU，不是磁盘。Elasticsearch 在应答之前把每个请求写入磁盘，但当我们在另一次运行里关掉这一点时，速率基本没变。

我们的测试用了 [LogsDB](https://www.elastic.co/search-labs/blog/elasticsearch-logsdb-index-mode)，这是 Elasticsearch 较新、更紧凑的日志索引模式。但 Elasticsearch 仍然用了比 Loki 多 2.6 倍、比 VictoriaLogs 多近 5 倍的磁盘。

作为回报，Elasticsearch 在查找东西上比 Loki 快得多。在 Loki 要花几分钟的那些查询上，Elasticsearch 用几秒甚至更少就答完了。下面是它在几种常见查询上与 VictoriaLogs 的对比。

| Question | Time range | VictoriaLogs (s) | Elasticsearch (s) |
| --- | --- | --- | --- |
| Count the lines that contain a common word | 1 hour | 6.5 | 0.10 |
| Count the errors of every app | 1 hour | 0.59 | 0.46 |
| p99 latency of every app | 1 hour | 1.9 | 3.9 |
| Top 10 request paths | 1 hour | 8.8 | 14.7 |
| Count the lines that contain a two-word phrase | 1 hour | 4.4 | 175 |

Elasticsearch 几乎瞬间就能找到一个单词或一个值，在简单计数（比如所有应用的错误数）上也更快。而一个短语，比如 "connection timeout"，它花了大约 3 分钟。

为了省磁盘，它对日志的默认配置不存储每个词在行内的位置，所以它必须回读这些行，看两个词是否相邻。VictoriaLogs 在这方面更快，在百分位数和 top 值上也更快。

Elasticsearch 流行是因为它能快速搜索任何字段。常见的抱怨集中在 2 件事上。

- **成本。** 给每个字段建索引要消耗大量 CPU、内存和磁盘。
- **运维。** 运维大型集群需要大量工作。

Uber 两个问题都遇到了。索引很贵，而且 Uber 每个区域跑了 20 多个集群，这样单个集群故障不会搞挂一切（[Uber](https://www.uber.com/en/blog/logging/)）。Cloudflare 不得不对部分日志采样，因为全量存储要花几百 TB（[Cloudflare](https://blog.cloudflare.com/log-analytics-using-clickhouse/)）。两家都把部分最大的日志负载迁到了 ClickHouse。

OpenSearch 的写入量略多于 Elasticsearch 的一半（28k 对 48k 行/秒），磁盘用量约为两倍。它与 Elasticsearch 在 2 个默认值上不同。

- 它没有类似 LogsDB 的模式，所以它对每一行的原始 JSON 压缩得没那么紧（[OpenSearch 文档](https://docs.opensearch.org/latest/im-plugin/index-codecs/)），也不会先做排序。
- 它没有内建的日志模板，所以它把大多数字符串字段索引两遍，一遍按词、一遍按精确值。

OpenSearch 与 Elasticsearch 共享同样内核，所以靠更强的压缩、排序和完整的日志模板，很可能能补上大部分差距。我们有意让它贴近默认值，以展示开箱即用的效果。

Loki 以查询速度为代价换取快速写入。Elasticsearch 以写入速度和存储为代价换取快速搜索。那么 VictoriaLogs 提供了什么？

### VictoriaLogs

今天，很多公司都在写结构化日志，每一行都有命名字段，比如日志级别、HTTP 状态码或请求时长。VictoriaLogs 利用这类日志的 2 个特性，让写入和查询都很快。

1. 同一 stream 的日志长得很像。它们的字段几乎相同，而且其中很多几乎不变。namespace 在每一行都一样，日志级别只有几个值。VictoriaLogs 把每条 stream 的日志放在一起、把每个字段存进自己的列，这比整行压缩效果好得多。
2. 很多查询只需要少数几个字段。比如统计所有应用的错误数，只需要 app 和 level。VictoriaLogs 只读取查询需要的那几列。

[](https://victoriametrics.com/blog/structured-log-ingestion-benchmark/columns.webp)VictoriaLogs 如何存储一条 stream 的行。

这样存日志已经让 VictoriaLogs 在磁盘上很紧凑、在聚合上很快，所以它在写入时只建轻量索引和少量 metadata。这就是为什么它能写入 120k 行/秒，是 Elasticsearch 的 2.5 倍，同时磁盘用量少 4.7 倍。只有 Loki 写入更快，正如上面所见。细节见[VictoriaLogs 如何存储你的日志](https://victoriametrics.com/blog/victorialogs-internals-columnar-storage-on-disk/)。

在查询侧，VictoriaLogs 对每个查询都在数秒内给出答案，并且在所有这些查询上都比 Loki 快。对 Elasticsearch，结果有好有坏，我们会在关于查询的文章里细看。VictoriaLogs 不建完整倒排索引，以保持写入和存储廉价。代价是：搜索一个常见词（在很多行里都出现的词）会慢一些。而罕见词，比如某个用户 ID，依然很快，因为它的 bloom filter 能让它跳过不可能包含该词的数据。

VictoriaLogs 用的内存也少得多。在 40k 行/秒时，Loki 多用约 14 倍（11.4 对 0.8 GiB），在 120k 行/秒时多用约 5 倍（12.8 对 2.5 GiB）。这些空闲内存不会被浪费。操作系统会用它缓存最近写入或读取的数据，所以很多查询——尤其是针对近期日志的查询——直接从内存读而不是从磁盘读。它也为同时跑很多查询留出了空间，我们计划在后续关于查询的文章里测试这一点。

公平地说，这个基准测试用的是结构化日志，这正好发挥了 VictoriaLogs 的强项。这类日志上的日常工作很大一部分也是为仪表盘、告警和分析做聚合，而这正是列式存储最能帮上忙的地方。如果你的日志是非结构化的，比如老应用和网络设备的纯文本日志，VictoriaLogs 依然能很好地写入和搜索，但你获得的收益不如结构化日志那样多。

下图示意 VictoriaLogs 的列式布局，以及「查询只读需要的列」带来的差异：

```
  一条 stream 的列式存储 (每个字段一列，按 stream 聚集)

   _time   │ level │ service  │ status │ path      │ duration_ms
  ─────────┼───────┼──────────┼────────┼───────────┼────────────
   ...+1s  │ info  │ checkout │  200   │ /cart     │  12
   ...+1s  │ info  │ checkout │  200   │ /cart     │  15
   ...+2s  │ error │ checkout │  500   │ /pay      │ 480
   ...+1s  │ info  │ checkout │  200   │ /cart     │   9

  查询: 统计 level="error" 的行数
        └──▶ 只读「level」这一列，其他 5 列完全不碰

  查询: 求 duration_ms 的 p99
        └──▶ 只读「duration_ms」这一列

  ⇒ 列式布局让「少读」成为默认行为，而不是优化选项
```

> 💡 **译注**：这正是 ClickHouse 系列引擎的核心优势，但 VictoriaLogs 与通用列式数据库的差别在于「无 schema」——它为每一行里出现的**每一个字段**都建独立列，而不是只给预先定义的固定字段建列。配合 Bloom filter 做「肯定不存在」的剪枝，就形成了「写入轻索引 + 查询少读列」的组合。

### SigNoz 与 ClickStack

SigNoz 和 ClickStack 比 Loki 更让我们意外。两者都把日志存在 ClickHouse 里，一个和 VictoriaLogs 一样的列式数据库，所以我们预期它们会接近 VictoriaLogs。并没有。ClickStack 达到 46k 行/秒，SigNoz 只有 10k，而 VictoriaLogs 是 120k。磁盘空间上 ClickStack 排第二，但仍然每一百万行需要 82 MiB，是 VictoriaLogs 的 1.5 倍。

较低的写入速率来自两个技术栈都必须在 ClickHouse 前放置的 collector。ClickHouse 是通用数据库，无法直接接收日志的常见格式，所以需要一个 OpenTelemetry collector 先把它们变成行。那个 collector 比 ClickHouse 本身用的 CPU 还多。在 10k 行/秒的 SigNoz 里，它用 2.7 核而 ClickHouse 用 1.5 核；在 ClickStack 的最大速率下，是 3.3 对 2.2。

[](https://victoriametrics.com/blog/structured-log-ingestion-benchmark/collector-cpu.webp)各技术栈中 collector 与 ClickHouse 的 CPU。

更大的磁盘占用很可能来自两个技术栈存储字段的方式。它们把日志存在一张固定列的 ClickHouse 表里，但 [OpenTelemetry 日志格式](https://opentelemetry.io/docs/specs/otel/logs/data-model/)只有少数固定字段，外加可以承载任意自定义数据的 attributes。固定字段（比如 Timestamp、SeverityText 和 TraceId）各自有列，压缩得很好。attributes 则被塞进少数几个 Map 列，很多字段的值混在一起，所以压缩效果差、查询也更慢。

VictoriaLogs 受 ClickHouse 启发，但它只为日志而构建（[FAQ](https://docs.victoriametrics.com/victorialogs/faq/#what-is-the-difference-between-victorialogs-and-clickhouse)）。它与 ClickHouse 有 2 点不同，这很可能解释了写入速率和磁盘空间上的大部分差距。

- **不需要 collector。** VictoriaLogs 直接接收日志采集器已经在发的格式，比如 OpenTelemetry、Loki、Elasticsearch、Datadog 和 Splunk。
- **没有 schema。** 一行里的每个字段都有自己的列，而不只是少数固定字段。

在这个测试里，SigNoz 在同样的设计上用的 CPU 几乎是 ClickStack 的 5 倍，主要花在它的 collector 上。collector 把这些 CPU 花在额外的 metadata 上，用来加速查询并支撑它的 UI——这个取舍我们会在关于查询的文章里看。它发布时也没有内存限制，我们保留了这个默认值。所以当它跟不上时，它把行留在内存里，直到 Kubernetes 把它杀掉。其他用户也报告过 collector 的类似崩溃（[GitHub issue](https://github.com/SigNoz/signoz/issues/6128)）。

公平地说，SigNoz 和 ClickStack 是完整的可观测性技术栈，它们把 logs、metrics 和 traces 汇到一处，并把每条 trace 与它的 logs 关联起来。这个测试只测了它们的一部分：日志写入。两个技术栈也都建议随着体量增长增加更多 collector。ClickHouse 的文档给出的规模估算是：一个 collector 在 3 核下约处理 60k events/s（[ClickHouse 文档](https://clickhouse.com/docs/clickstack/ingesting-data/collector)），而 SigNoz 自己的基准测试在 16 核机器上用 3 个 collector 配合 ClickHouse 达到了约 55k 行/秒（[SigNoz](https://signoz.io/blog/logs-performance-benchmark/)）。在我们的测试里，每个系统只分到一台 8 核机器，为的是对大家公平，所以 collector 必须和 ClickHouse 共享它。一个各部分都能独立扩展的集群测试，会显示它们从更大机队中获益多少，这也在我们的计划中。

## 关键结论

每个系统都做出了不同的取舍，取决于它把什么放在首位、以及它是怎么构建的。

- **Loki** 写入最多，因为它索引得最少。它为此付出查询缓慢的代价——除非你愿意为更多核付费来让查询变快。
- **Elasticsearch 和 OpenSearch** 给每一行的每个词建索引。这让它们能极快地找到词和精确值。但你为此付出写入时的高 CPU 和大量存储。
- **SigNoz 和 ClickStack** 把日志存在 ClickHouse 里。ClickHouse 并非专为日志而建，所以两个技术栈都需要额外组件，这会拖慢写入并增加成本。如果你想把 OTLP 的 logs、metrics 和 traces 放在一处，它们适合你。
- **VictoriaLogs** 受 ClickHouse 启发，但它是直接为日志而构建的。它利用现代结构化日志做到写入快、查询在数秒内、内存和磁盘成本最低。如果你的日志是纯文本，收益会小一些。

本文在一台机器上用常规云磁盘测试了结构化日志。后续文章里，我们计划深入覆盖查询、集群模式，以及 VictoriaLogs [支持之后](https://github.com/VictoriaMetrics/VictoriaLogs/pull/1155)的对象存储。

你可以用我们的[基准测试仓库](https://github.com/VictoriaMetrics/logs-benchmark)复现主要的写入结果，并用[快速开始指南](https://docs.victoriametrics.com/victorialogs/quickstart/)试用 VictoriaLogs。如果你发现我们环境里有错误，或者知道如何把其中某个系统调得更好，请在[仓库](https://github.com/VictoriaMetrics/logs-benchmark/issues)开 issue，或通过 [VictoriaMetrics 的 Slack](https://slack.victoriametrics.com/) 联系我们。

- [victorialogs](https://victoriametrics.com/blog/tags/victorialogs/)
- [loki](https://victoriametrics.com/blog/tags/loki/)
- [elasticsearch](https://victoriametrics.com/blog/tags/elasticsearch/)
- [opensearch](https://victoriametrics.com/blog/tags/opensearch/)
- [signoz](https://victoriametrics.com/blog/tags/signoz/)
- [clickstack](https://victoriametrics.com/blog/tags/clickstack/)
- [clickhouse](https://victoriametrics.com/blog/tags/clickhouse/)
- [kubernetes](https://victoriametrics.com/blog/tags/kubernetes/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)

---

## 总结

**关键结论**

- VictoriaLogs 在每个速率下用的内存都最少，在 40k 行/秒时比 Loki 少 14 倍
- 它与 Elasticsearch 在 2 个默认值上不同
- 为了让测试简单，每个系统都以单机模式运行在自己独立的 Kubernetes 节点上（GCP 上的 n2d-standard-8，8 vCPU、32 GB 内存）

**行文脉络**

- 测试与环境
- 每个系统收到的负载
- 结果
- 为什么结果是这样
- 关键结论

*（本段由正文结构与核心要点自动整理。）*
