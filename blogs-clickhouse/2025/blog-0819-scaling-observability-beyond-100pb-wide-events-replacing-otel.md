# 拥抱宽事件、替换 OTel：我们的可观测性平台如何撑过 100 PB

> 原文标题：Scaling our Observability platform beyond 100 Petabytes by embracing wide events and replacing OTel
> 原文链接：https://clickhouse.com/blog/scaling-observability-beyond-100pb-wide-events-replacing-otel
> 发布日期：2025-06-19
> 原文作者：Rory Crispin、Dale McDiarmid

---

## 核心要点

- LogHouse 从 19 PiB / 37 万亿行增长到 **100 PB 未压缩数据、近 500 万亿行**，其中 93.6 PB、431 万亿行来自自研的 SysEx，OTel 只占 14.5 PB / 16.7 万亿行。
- SysEx（System Tables Exporter）对源端 system 表做**逐字节拷贝**，全程不反序列化；配合 `clickhouse-go` 的改动绕过客户端内部 marshalling。
- 效率对比：OTel Collector 用 **800+ CPU 核**送 200 万条日志/秒，SysEx 只用 **70 核**送 3700 万条/秒；要在 OTel 管线上不丢数据地跑 2000 万行/秒，估算需要 **8000 核**。
- SysEx 一旦遇到 schema 变化就新建一张表（如 `text_log_6`），查询时用 **Merge 表引擎**把所有版本统一成一个逻辑视图，实现向前兼容。
- SysEx 走拉取模式，天然免疫背压：LogHouse 短暂不可用或源端突发时不会丢日志，靠**回扫历史窗口**完成回填；代价是服务崩溃循环时抓不到数据，那种场景仍要靠 OTel 读 `stdout`/`stderr`。
- 数据模型全面转向**宽事件 / 高基数**：每一行保留全部维度，聚合推迟到查询时；同一个事件既能用 Lucene 搜，也能直接写 SQL（`ASOF JOIN` 关联 K8s 事件算 Pod 重启耗时）。

## 导读

这篇文章是 ClickHouse 内部日志平台 LogHouse 一年后的复盘：一年前它存 19 PiB，现在超过 100 PB、近 500 万亿行。真正值得读的不是这些数字，而是「为什么要把 100% 走 OpenTelemetry 的采集链路换成自研的 SysEx」这件事的推理过程——OTel 对通用日志很好用，但它的成本结构（JSON→内存结构→OTel 格式→ClickHouse 原生格式，来回转换）和 agent 的资源上限，在 2000 万条/秒时同时导致 CPU 浪费和**边缘丢数据**。文章详细讲了 SysEx 的三个关键设计（逐字节拷贝、动态 schema 版本化、拉取式滑窗）、它的边界（服务宕机时失效），以及为什么 OTel 依然是 ClickStack 的默认选择。后半部分转到数据模型：宽事件取代三支柱，`store everything, aggregate nothing`，以及这如何让「查一下 Pod 重启的 p95 耗时」从「我发个新指标吧」变成一句 SQL。

---

## TLDR

**规模化可观测性：** 我们的内部系统从 19 PiB 未压缩日志、约 40 万亿行，增长到 100 PB、500 万亿行。

**效率突破：** 我们吸收了 20 倍的事件量增长，而 CPU 用量不到此前的 10%。

**OTel 的坑：** OpenTelemetry 中必需的事件解析与 marshalling 被证明是瓶颈、无法扩展——我们自建的管线解决了这个问题。

**HyperDX 登场：** 一个 ClickHouse 原生的可观测性 UI，支持用类 Lucene 语法做无缝探索、关联与根因分析。

## 引言 {#introduction}

大约一年前，我们[分享了 LogHouse 的故事](https://clickhouse.com/blog/building-a-logging-platform-with-clickhouse-and-saving-millions-over-datadog)——这是我们为监控 ClickHouse Cloud 而构建的内部日志平台。当时它管理着 19 PiB 数据，那感觉已经是个庞大的数字。LogHouse 不只解决了我们的可观测性挑战，还通过替掉一份越来越不可持续的 Datadog 账单，帮我们省下了数百万美元。那篇文章的反响超出预期。显然，我们的经历引起了那些同样在传统可观测性厂商身上受苦的人的共鸣，也凸显了在规模上做有效的数据管理有多关键。

一年之后，LogHouse 的增长超出了我们所有的预期，现在存储着超过 100 PB 的未压缩数据、接近 500 万亿行。这样的规模迫使我们做了一系列架构改动、引入新工具，也换来了不少辛苦得来的教训——我们认为这些值得分享，尤其是「OpenTelemetry（OTel）并不总是可观测性的万灵药」这一点（尽管我们依然很喜欢它），以及有时候自定义管线是必不可少的。

**在我们的案例里，这次转变让我们能用不到 10% 的 CPU 承接最关键的某个数据源上 20 倍的事件量增长——这个转变对成本和效率的影响是巨大的。**

我们技术栈的其它部分也变了，部分原因是 [ClickHouse 收购了 HyperDX](https://clickhouse.com/blog/clickhouse-acquires-hyperdx-the-future-of-open-source-observability)。这不仅给了我们一个第一方的 ClickHouse 原生 UI，还促成了 [ClickStack 的诞生](https://clickhouse.com/blog/clickstack-a-high-performance-oss-observability-stack-on-clickhouse)——一套围绕 ClickHouse 构建的、有明确取舍的端到端可观测性栈。借助 HyperDX，我们开始从基于 Grafana 的自建 UI 迁移，转向更一体化的探索、关联与根因分析体验。

随着越来越多团队用 ClickHouse 做可观测性、并意识到他们能以多低的成本存下和查询多少数据，我们希望这些洞察和第一篇一样有用。如果你对这段历程、对 OTel 到底何时何处适用、以及我们如何把日志管线扩到 100 PB 感兴趣……请继续读下去。

> **下载 ClickStack**
> 没有搭建的麻烦——几秒钟就能跑起世界上最快、最可扩展的开源可观测性栈。
> [立即试用](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started?loc=blog-o11y-global-cta&utm_source=clickhouse&utm_medium=web&utm_campaign=blog)

## 超越通用：在规模上演进可观测性

过去一年，我们的可观测性思路经历了显著转变。我们继续用 OpenTelemetry 采集通用日志，但随着系统规模扩大，我们开始触到它的极限。OTel 依然是我们工具箱里有价值的一部分，但它无法完全提供我们在最苛刻负载上需要的性能与精度。这促使我们为关键系统开发专用工具，并重新思考通用方案到底该放在哪儿。这一路下来，我们拓宽了采集的数据范围，也改造了向工程师呈现洞察的方式。

### 一个新的规模边界

上次写 LogHouse 时，我们为能处理 19 PiB 未压缩数据、37 万亿行而自豪。今天，那些数字像是遥远的回忆。LogHouse 现在存储超过 100 PB 未压缩数据，对应接近 500 万亿行。
快速看一下拆分：

| 系统 | 未压缩大小 | 存储行数 |
|:----:|:----------:|:--------:|
| SysEx | 93.6 PB | 431 万亿 |
| OTel | 14.5 PB | 16.7 万亿 |

这些数字本身也在讲故事。在最初那篇文章里，100% 的遥测都流经 OpenTelemetry，每一行日志都通过同一条通用管线采集。但随着数据规模和复杂度增长，专业化的需求也增长了。
虽然总量涨了 5 倍以上，但拆分结果揭示了一次有意的策略转向：今天，绝大多数数据来自「SysEx」——我们为处理 ClickHouse 自身的高吞吐、高保真系统日志而开发的新专用 exporter。这次转向标志着我们对可观测性管线思考方式的转折点，也把我们带到了第一个关键话题。

我们希望下面这些内容能帮助理解 LogHouse 运行所处的规模。

### OpenTelemetry 在极端规模下的效率挑战

最初，我们用 OpenTelemetry（OTel）做全部日志采集。这是一个很好的起点，也是既有的行业标准，让我们能快速建立一个基线：Kubernetes 环境里的每个 pod 都把日志送到 ClickHouse。然而随着规模扩大，我们发现了两个关键原因，促使我们为投递 ClickHouse 服务端的核心遥测另造一个专用工具。

第一，OTel 虽然能通过 stdout 采集 ClickHouse 的文本日志，但那只是 ClickHouse 暴露的遥测中很窄的一小片。任何 ClickHouse 专家都知道，真正的金矿在它的**system 表**里——那是一批丰富、结构化的日志、指标与运行洞察，远远超出打印到标准输出的内容。这些表记录了从查询执行细节到磁盘 I/O、后台任务状态的一切，而且与转瞬即逝的日志不同，它们可以在集群内无限期保留。对实时排障和历史分析来说，这些数据都极其宝贵。我们想把它全部纳入 LogHouse。

第二，随着规模扩大，OTel 管线在这项特定任务上的低效变得非常明显。

![loghouse.png](https://clickhouse.com/uploads/loghouse_041bc14329.png)

数据的旅程是这样的：

1. 客户的 ClickHouse 实例把日志以 JSON 写到 stdout。
2. kubelet 把这些日志持久化到 `/var/log/…`。
3. 一个 OTel collector 从磁盘采集这些日志，解析 JSON 并 marshal 成内存表示。
4. collector 再把它们转换成 OTel log 格式——又是一层内存表示。
5. 最后，它们通过 native 格式插回另一个 ClickHouse 实例（LogHouse），这一步在 ClickHouse Go 客户端内部又需要一次转换。

> **Note**：这里描述的架构是简化过的。现实中我们的 OTel 管线更复杂。日志先在边缘以 JSON 采集，转换成 OTel 格式，通过 OTLP 发到一组 gateway 实例。这些 gateway（同样是 OTel collector）做额外处理，最后把数据转成 ClickHouse 的 native 格式以便摄取。每一步都引入开销、延迟和更多复杂度。

在我们的规模上，这条管线带来了两个关键问题：低效和数据丢失。首先，我们在反复的数据转换上烧掉了大量算力。ClickHouse 的原生类型被摊平成 JSON、映射成 OTel log 格式、再重新摄取——只为了在对端被 ClickHouse 重新解释一遍。这不仅浪费 CPU 周期，还损害了数据的保真度。
更重要的是，我们撞上了 collector 自身的硬资源上限。它们作为 agent 部署在每个 Kubernetes 节点上，受标准的 Kubernetes limits 约束，CPU 和内存都有严格上限。流量一尖峰，很多 collector 就跑得过热、开始直接丢日志行——跟不上 ClickHouse 吐出的量。数据在边缘就丢了，压根没机会到达 LogHouse。
我们发现自己站在十字路口：要么大幅提高 OTel agent（和 gateway）的资源占用，要么重新思考整个摄取模型。我们选了后者。

> **Note**：为把成本放进视角——要以不丢事件的方式让每秒 2000 万行走过 OpenTelemetry 管线，估算需要 agent 与 collector 合计 **8000 个 CPU 核**。那是纯粹为了日志采集而专设的庞大占用，也说明通用方案在我们的规模上不可持续。

### 构建 SysEx：为 ClickHouse 到 ClickHouse 的传输而生的专用系统

我们的方案是开发 **System Tables Exporter**，简称 **SysEx**。这是一个专用工具，专门尽可能高效地把数据从一个 ClickHouse 实例传到另一个 ClickHouse 实例。我们希望直接从客户 pod 里的 system 表走到 LogHouse 里的表，保留 ClickHouse 原生类型、消除所有中间转换。这带来一个极好的附带好处：工程师用来排查线上实例的任何查询，都能轻松改造成在 LogHouse 里查询全车队的历史数据，因为表结构完全一致，只是多了些富化列（比如 Pod Name、ClickHouse 版本等）。

首先必须强调：SysEx 做的是源到目标的**逐字节拷贝**。这保留了完整保真度、消除了不必要的 CPU 开销，也避开了反复 marshalling 的坑。

![loghouse-diagram.png](https://clickhouse.com/uploads/loghouse_diagram_5e4e1a0646.png)

这套架构简单但有力量。我们运行一组 SysEx scraper，连接到客户的 ClickHouse 实例。一个哈希环把每个客户 pod 分配给特定的 scraper 副本以分摊负载。这些 scraper 对源 pod 的 system 表执行 SELECT 查询，把数据直接流式送进 LogHouse，全程不做任何反序列化。scraper 只是协调并转发字节。

抓取 system 表需要小心处理，以确保不会因缓冲区刷写而漏数据。幸运的是，几乎所有 system 表数据本质上都是时间序列。SysEx 利用这一点：在一个滑动时间窗内查询，并且刻意落后于真实时间一个小的缓冲——通常是五分钟。这个延迟让内部缓冲区有机会刷写，确保 scraper 查询某个节点时，该时间窗内的所有相关行都已存在且完整。这个策略被证明可靠，并满足了我们在事件及时、完整送达 LogHouse 方面的内部 SLA。

{{< figure src="/images/posts/clickhouse/blog-0819-scaling-observability-beyond-100pb-wide-events-replacing-otel/01-flow.svg" caption="SysEx 的抓取路径：scraper 按哈希环认领源实例，在落后 5 分钟的滑动窗口上 SELECT system 表，把 Native 字节流直接写进 LogHouse；schema 变了就新建版本表，查询时用 Merge 引擎跨版本统一。" >}}

SysEx 是用 Go 写的，和我们在 ClickHouse Cloud 的大多数基础设施组件一样。这自然会给熟悉 Go ClickHouse 客户端的人带来一个问题：读写 ClickHouse 时，我们怎么避开客户端内建的 marshalling/unmarshalling？默认情况下，客户端会把数据转成 Go 原生类型，这会让逐字节拷贝失去意义。为解决这个问题，我们[向 Go 客户端提交了改进](https://github.com/ClickHouse/clickhouse-go/pull/1233)，让它能够**完全绕过内部 marshalling**，从而让 SysEx 以原生格式把数据从源集群直接流到 LogHouse——不解码、不重新编码、不分配中间数据结构。

这个方法大致等价于一条简单的 bash 命令：

```bash
curl -s -u 'default:<password>' "https://sql-clickhouse.clickhouse.com:8443/?query=SELECT+*+FROM+system.query_log+FORMAT+Native" | curl -s -X POST --data-binary @- 'http://localhost:8123/?query=INSERT+INTO+query_log+FORMAT+Native'
```

好奇的读者可以在[这里](https://pastila.nl/?00740eb5/722157a76fc25f54212d7097b805253b#OSfprbH3wM1dGgtyMAnmuw==)找到一个实际的 Go 实现。

最重要的是，得益于拉取式模型，SysEx 不需要 OTel 那样重的缓冲。因为 scraper 以稳定、受控的速率查询数据，当 LogHouse 暂时不可用、或源端出现遥测尖峰时，我们都不会丢日志。相反，SysEx 通过抓取历史窗口天然地完成回填，既保证可靠投递，又不会压垮系统，也不需要复杂的重试缓冲区。

> 💡 **译注**：为什么「拉取 + 落后 5 分钟」能替代一整套重试缓冲？因为推送模型里可靠性必须由**发送端**兜住：数据一旦离开 agent 就没人记得它，所以只能用内存或磁盘队列扛住下游故障，队列满了就只能丢。而拉取模型把「哪些数据还没送到」编码在**时间**里——scraper 记住自己上次读到哪个窗口，下游恢复后从那个窗口继续 SELECT 即可，源端 system 表本身就是那份持久化队列。代价也很真实：这要求源实例活着且能响应查询，所以崩溃循环时 SysEx 无能为力，那正是 OTel 不可替代的地方。

![pipeline.png](https://clickhouse.com/uploads/pipeline_9940023a4b.png)

### 动态 schema 生成

SysEx 方案的一个关键挑战是：它假设源和目标的 schema 一致。但现实中，任何 ClickHouse 用户都知道，system 表的 schema 变化很频繁。工程师不断加入新指标和新列来支撑新特性、加速问题诊断，这意味着 schema 是个移动靶。

为此我们动态生成 schema。当 SysEx 遇到一张 system 表时，它会检查并哈希其 schema，以判断 LogHouse 里是否已存在匹配的表。如果存在，数据就插进去。如果不存在，就为这张 system 表创建一个新的 schema 版本，比如 `text_log_6`。

在查询时，我们用 ClickHouse 的 [Merge 表引擎](https://clickhouse.com/blog/clickhouse-release-25-01#better-merge-tables)把所有 schema 迭代统一成一个逻辑视图。这让我们能跨一张 system 表的多个版本无缝查询。该引擎会自动处理 schema 差异：只选取在各表之间兼容的列，或者把查询限制在包含所需列的表上。这给了我们在 schema 演进中的向前兼容，同时不牺牲查询的简洁性，也不需要人工管理 schema。

### 状态快照

随着我们继续扩展并打磨可观测性能力，一个重点方向是采集内存态 system 表，比如 `system.processes`。相比我们一直在采集的时间序列数据，这些表提供的是服务器在某一特定时刻的状态快照。为此我们实现了一个周期性快照流程，把这类内存表抓下来存进 LogHouse。

这个方法不仅让我们能捕获集群在任意时刻的状态，还提供了对表结构、集群设置这类关键细节的「时间旅行」。有了这些额外数据，我们能做集群级乃至 ClickHouse Cloud 级的分析，从而增强诊断能力。我们可以把它和服务设置、查询特征（比如 `used_functions`）做 join 来定位异常，从而在问题出现时更容易找到根因。通过把查询与特定 schema 关联，我们进一步提升了主动发现并解决客户性能或可靠性问题的能力。

### 全车队查询

SysEx 解锁的众多强大能力之一，是把客户用来监控单个 ClickHouse 实例的同一批 [Advanced Dashboard 查询](https://clickhouse.com/blog/common-issues-you-can-solve-using-advanced-monitoring-dashboards)，在我们整个客户实例车队的范围内同时运行。

对发布分析来说，我们现在可以在部署前后执行那些已经验证过的诊断查询，立刻识别出整个车队里的行为变化。这已经并入我们完整的发布分析流程。那些分析查询性能模式、资源利用趋势和错误率的查询能实时完成，让我们能快速发现回归或在车队规模上验证改进。

其次，我们的支持看板现在可以嵌入客户所依赖的同一批深度诊断查询，但附带来自中心化遥测的富化上下文。排查客户问题时，支持工程师可以运行熟悉的 Advanced Dashboard 查询，同时与网络日志、Kubernetes 事件、数据平面和控制平面事件做关联——全都在同一个界面里。

![在 Grafana 里关联网络日志与 ClickHouse 遥测](/uploads/grafana_zoom_67ef33f55d.gif)

### 20 倍数据、少 90% CPU：重写背后的数字

这次 SysEx 带来的效率提升是惊人的。看看 LogHouse 的这些数据：

* **OTel Collectors：** 用 800 多个 CPU 核投递每秒 200 万条日志。
* **LogHouse Scrapers（SysEx）：** 只用 70 个 CPU 核投递每秒 3700 万条日志。

这个专用方案让我们能用不到 10% 的 CPU 占用，承接最重要的那个数据源上 20 倍的事件量增长。最重要的是，我们不再在边缘丢事件了。要用此前基于 OTel 的管线达到同样的可靠性，**我们需要 8000 个以上 CPU 核**。SysEx 只用其中一小部分资源就做到了，同时保持完整保真度和稳定投递。

## 什么时候 OpenTelemetry 才是对的选择

读到这你可能在想：那什么时候 OpenTelemetry 仍然是对的？它还值得用吗？
我们坚信它值得。虽然我们的架构已经演进来应对极端规模的挑战——比如每秒解析和处理超过 2000 万行日志——OpenTelemetry 依然是我们技术栈的关键部分。它提供了标准化、厂商中立的格式，为新用户提供了极好的上手体验，因此也是 ClickStack 的默认选择。与紧贴 ClickHouse 内部实现的 SysEx 不同，OpenTelemetry 把生产者和消费者解耦，这是重大的架构优势，尤其对希望在不同可观测性平台间保持灵活的用户。

它也非常适合 SysEx 无法工作的场景。SysEx 是拉取式的，依赖查询活的 system 表，这意味着服务必须健康且有响应。如果服务在崩溃循环或者已经宕机，SysEx 就抓不到数据，因为需要的 system 表不可用。相比之下，OpenTelemetry 是被动工作的。它采集发往 `stdout` 和 `stderr` 的日志，即使服务已处于故障状态也能采到。这让我们能在故障期间收集日志、在服务从未完全健康的情况下也能做根因分析。
因此，我们在所有 ClickHouse 服务上继续运行 OpenTelemetry。关键差别在于我们采什么。以前我们什么都摄取，包括 trace 级别的日志。现在我们只采 info 级别及以上。这显著降低了数据量，让 OTel collector 和 gateway 能以少得多的资源运行。结果是一条更小、更聚焦的管线，但它仍然对应前面提到的每秒 200 万行日志。

## 用 HyperDX 改善体验

采集到所有这些数据只是开始。让它可用、可及才是真正重要的。在 LogHouse 的第一个迭代里，我们在 Grafana 之上构建了高度定制的可观测性体验。它服务得很好，但随着我们内部数据源增长和多样化，特别是 SysEx 和宽列遥测的引入，我们很明显需要一些与 ClickHouse 集成更深的东西。

这个挑战并非我们独有。许多在 ClickHouse 上构建可观测性方案的团队都遇到过同样的问题。把数据放进 ClickHouse 很直接，但构建一个能完全释放其价值的 UI 需要大量工程投入。对较小团队或没有专职前端资源的公司来说，ClickHouse 驱动的可观测性往往遥不可及。

HyperDX 改变了这一点。它提供了一个第一方、ClickHouse 原生的 UI，支持在规模上做日志与 trace 的探索、关联和分析。它的工作流是带着 ClickHouse 来设计的，优化查询、压低延迟。在收购前评估 HyperDX 时，我们就已经清楚它解决了我们和其他人遇到的许多痛点。用 Lucene 语法查询的能力极大简化了数据探索，而且往往已经够用。重要的是，它仍然允许我们用 SQL 查询——对更复杂的事件分析我们依然觉得这必不可少，详见「用 SQL 做更复杂的分析」。

HyperDX 之所以如此契合，一个关键原因是 [v2.0 引入的](https://clickhouse.com/blog/clickstack-a-high-performance-oss-observability-stack-on-clickhouse)schema 无关（schema-agnostic）方案。它不要求日志表遵循单一、僵化的结构。这种灵活性对 LogHouse 这样的系统至关重要，因为它从众多来源摄取数据：

* 它能无缝处理来自我们 **OpenTelemetry** 管线的标准化但持续演进的数据格式。
* 更重要的是，它对 **SysEx** 和其它自建 exporter 产出的高度专用宽列表开箱即用。它无需事先了解 SysEx 的 schema，也不需要复杂的 *grok pattern* 定制。它只是背后检查 schema 然后适配。

这意味着我们的工程团队能给 LogHouse 加入具有独特、最优 schema 的新数据源，而完全不必担心弄坏或重新配置用户界面。把 HyperDX 强大的 UI 与会话回放能力，和 LogHouse 庞大的数据仓库结合起来，我们为工程师创造了一体化且自适应的可观测性体验。

![hypdx-1.png](https://clickhouse.com/uploads/hypdx_1_061a1fbb5e.png)
![hyperdx-2.png](https://clickhouse.com/uploads/hyperdx_2_32705dc4b0.png)

值得强调的是，Grafana 在我们的可观测性栈里依然有它的位置。我们内部基于 Grafana 的应用有一些独特优势，特别是在路由和查询范围控制上。用户必须指定他们想查询的 namespace（实际上对应一个客户服务）。在背后，应用清楚每个服务的数据具体在哪，能把查询直接路由到 LogHouse 里合适的 ClickHouse 实例。这最大程度减少了跨无关服务的多余查询执行，有助于保持资源使用效率。

在我们这样的环境里这尤其重要——我们在多个区域运营 LogHouse 数据库。正如上一篇文章所述，在这些分布式系统之间高效查询对性能和可靠性至关重要。我们目前正在探索如何把这套路由逻辑下推到 ClickHouse 本身，让 HyperDX 也能享受同样的优化……敬请期待。

除了路由能力，Grafana 依然是我们许多长期存在的看板和告警的家，尤其是那些基于 Prometheus 指标的。它们仍然有价值，迁移它们目前不是优先项。举例来说，`kube_state_metrics` 几乎已成为集群健康监控事实上的标准。这些高层指标很适合做告警，哪怕它们不适合深入排查。目前它们继续有效地发挥着作用。

就目前而言，这两个工具承担互补的职责，在我们的可观测性栈里有效共存。

## 拥抱高基数可观测性

*全存下来，不做聚合*

SysEx 的开发带来的不只是技术收益。它推动了我们对可观测性思考方式的文化转变。通过打开那些此前不可用的 system 表（之前只采集了标准输出日志），我们拥抱了一个以宽事件和高基数数据为中心的模型。

有人把这称作 Observability 2.0。**我们干脆叫它 LogHouse 加上 ClickStack。**

这个方法用更强大的东西取代了[传统三支柱模型](https://clickhouse.com/resources/engineering/what-is-observability)：一个中心化仓库，能存储来自众多来源的高基数遥测。每一行都包含丰富上下文——查询标识符、pod 名、版本元数据、网络细节——而不需要为了塞进指标存储的限制去做预聚合或丢弃维度。

作为工程师，我们已经适应了这个新模型，抛下了那些关于基数爆炸的过时担忧。我们不在摄取时做汇总，而是原样存储一切，把聚合推到查询时。这个方法允许深度检查和灵活探索，同时不牺牲保真度。

我们发现有一个模式特别有影响力：把时间序列属性写进宽事件日志，用来替代传统指标。比如，下面是一行来自 SysEx 的日志，记录从源 ClickHouse 实例推送到 LogHouse 集群的数据：

```json
{
  "level": "info",
  "ts": 1728437333.011701,
  "caller": "scrape/scrape.go:334",
  "msg": "pushed",
  "podName": "c-plum-qa-31-server-zkmrfei-0",
  "podIP": "10.247.29.9",
  "spokenName": "plum-qa-31",
  "azTopoName": "us-east1-c",
  "srcTable": "part_log",
  "windowSize": 120,
  "insertDuration": 0.00525254,
  "insertLag": 300.011693981,
  "startGTE": 1728436913,
  "stopLT": 1728437033
}
```

这时你可能会问：**这跟 Prometheus 那样的传统指标存储有什么不同？**

关键差别在于我们存储**每一个数据点**。我们不会对 `insertDuration` 这类字段做预聚合；相反，我们捕获并保留每一个值，把它们存在一起。

相比之下，Prometheus 这样的系统通常要么为每个序列存一个 gauge，要么更常见地把值预聚合成 histogram 以支持高效查询。这种设计带来显著限制。举例来说，在 Prometheus 里为所有 label 组合存时间序列会导致基数爆炸。在我们的环境里，有数万个唯一 pod 名，仅为了保留查询时的灵活性，每个 label 组合就需要自己的时间序列。用 histogram 预聚合有助于控制资源使用，但代价是保真度。它让某些问题变得无法回答，比如：

> 「insertDuration 上的这个尖峰对应的是哪一次具体的插入——精确到具体实例、具体表和具体时间窗？」

用我们的方法，就完全避开了这些取舍。我们把每个事件记成一行宽行，完整捕获所有相关维度和指标。这把聚合与汇总推到查询时，同时保留了必要时下钻到单个事件的能力。

这个模型并不全新。Elasticsearch 这类系统早就鼓励摄取宽事件和灵活文档结构。差别在于 ClickHouse 让这个方法在规模上运营可行。它的列式设计让我们能高效存储高基数、高体量的事件数据——没有那种传统上限制这类事件存储方案的失控存储成本或查询延迟。

### 借用数据科学工具做可观测性分析

这个方法的力量在于：我们可以用同一个事件，通过可视化它的各种特征得出许多不同结论，并且随时能从图上的任意一点跳回原始日志。

首先，我们可以聚焦某个特定服务，逐条看它的插入记录。这是数据最原始的视角。

![rawevents.png](https://clickhouse.com/uploads/rawevents_d715a31ab5.png)

我们可以轻而易举地为这个单独实例的所有表可视化插入延迟……

![lag.png](https://clickhouse.com/uploads/lag_8f0d10b565.png)

我们还可以上升一层，可视化某个区域内所有延迟超过期望值的服务器的插入延迟。

![lag-2.png](https://clickhouse.com/uploads/lag_2_9f238dec2c.png)

而且，因为可观测性不过是*另一个数据问题*，我们可以把数据科学领域的所有工具借来用于可观测性数据，从而在任意我们选择的工具里可视化日志——只要 ClickHouse [能直接集成](https://clickhouse.com/docs/integrations/data-visualization)或[通过客户端库](https://clickhouse.com/docs/integrations/language-clients)接入。比如在 Jupyter notebook 里用 Plotly：

```python
import plotly.express as px
import pandas as pd
import clickhouse_connect

client = clickhouse_connect.get_client(
…
)
query = """
SELECT
    toInt64(toFloat64(LA['ts'])) AS ts,
    toInt64(LA['startGTE']) AS start,
    toInt64(LA['stopLT']) AS stop
FROM otel.generic_logs_0
WHERE (PodName LIKE 'loghouse-scraper-%'
    AND Timestamp >= '2025-06-10 16:14:00'
    AND Timestamp <= '2025-06-10 18:35:00'
    AND EventDate = '2025-06-10'
    AND Body = 'pushed'
    AND LA['srcTable'] = 'text_log'
    AND LA['podName'] = 'c-plum-qa-31-server-zzvuyka-0'
)
ORDER BY EventTime DESC
"""

df = client.query_df(query)

# Convert the 'start' and 'stop' columns from Unix timestamps to datetime objects
df['start'] = pd.to_datetime(df['start'], unit='s')
df['stop'] = pd.to_datetime(df['stop'], unit='s')

fig = px.timeline(df, x_start="start", x_end="stop", y="ts")

fig.update_traces(width=40)
fig.update_layout(bargap=0.1)

fig.show()
```

![scrapes.png](https://clickhouse.com/uploads/scrapes_f12b77f0da.png)

> 这张图展示抓取时间与墙上时间的关系，让我们能逐个事件检查是否有重复。用 Plotly，我可以把矩形的宽度设成精确的起止时间。标注突出了发生重复抓取的窗口，确认该区间存在重叠数据。

![insert-duration.png](https://clickhouse.com/uploads/insert_duration_a21a14df73.png)

> 这张图展示了 LogHouse Scraper 采集的某些表在插入耗时上的变化。

虽然我个人更偏好 Plotly，但我们知道别人可能更青睐更新的可视化库。得益于 ClickHouse 广泛的集成支持，我们的 SRE 可以为自己的工作流挑最合适的工具。不管是 Hex、Bokeh、Evidence，还是任何其它支持 SQL 驱动分析的平台，他们都可以自由选择最适合自己的做法。

这里我们看到了同一个事件的五种视图——这证明了我们在查询时选择渲染方式的灵活性：换不同的图表工具，同时始终保留下钻到逐行原始事件的能力。

### 当日志搜索不够用：用 SQL 做复杂查询

HyperDX 提供了一个健壮的事件搜索界面，使用 Lucene 语法，非常适合快速查找和过滤。然而要回答更复杂的可观测性问题，就需要更有表达力的查询语言。有了 ClickHouse 作为 LogHouse 背后的引擎，我们随时可以落到完整 SQL。

SQL 让我们能表达 join、基于时间的运算，以及那些在典型日志查询工具里很难或根本做不到的转换。一个例子是通过关联 Kubernetes 事件流来定位 pod 终止时间。下面的查询用 `ASOF JOIN` 把同一个容器的 Killing 和 Created 事件对齐，计算从终止到重启之间的时长：

```sql
WITH
    KE AS
    (
        SELECT *
        FROM loghouse.kube_events
        WHERE (FirstTimestamp >= '2025-03-10 01:00:00') AND (FirstTimestamp <= '2025-03-11 01:00:00') AND (Reason IN ['Killing']) AND (FieldPath LIKE 'spec.containers{c-%-server}')
    ),
    CE AS
    (
        SELECT *
        FROM loghouse.kube_events
        WHERE (FirstTimestamp >= '2025-03-10 01:00:00') AND (FirstTimestamp <= '2025-03-11 01:00:00') AND (Reason IN ['Created']) AND (FieldPath LIKE 'spec.containers{c-%-server}')
    )
SELECT
    Name,
    KE.FirstTimestamp AS killTime,
    CE.FirstTimestamp AS createTime,
    createTime - killTime AS delta,
    formatReadableTimeDelta(createTime - killTime) AS readableDelta
FROM KE
ASOF LEFT JOIN CE ON (CE.Name = KE.Name) AND (CE.FirstTimestamp >= KE.FirstTimestamp)
HAVING createTime > '1970-01-01 00:00:00'
ORDER BY delta DESC
LIMIT 5

```

```
┌─Name─────────────────────────────┬────────────killTime─┬──────────createTime─┬─delta─┬─readableDelta─────────────────────┐
│ c-emerald-tu-48-server-p0jw87g-0 │ 2025-03-10 19:01:39 │ 2025-03-10 20:15:59 │  4460 │ 1 hour, 14 minutes and 20 seconds │
│ c-azure-wb-13-server-648r93g-0   │ 2025-03-10 11:30:23 │ 2025-03-10 12:28:50 │  3507 │ 58 minutes and 27 seconds         │
│ c-azure-wb-13-server-3mjrr1g-0   │ 2025-03-10 11:30:23 │ 2025-03-10 12:28:47 │  3504 │ 58 minutes and 24 seconds         │
│ c-azure-wb-13-server-v31soea-0   │ 2025-03-10 11:30:23 │ 2025-03-10 12:28:46 │  3503 │ 58 minutes and 23 seconds         │
└──────────────────────────────────┴─────────────────────┴─────────────────────┴───────┴───────────────────────────────────┘

4 rows in set. Elapsed: 0.099 sec. Processed 17.78 million rows, 581.49 MB (180.05 million rows/s., 5.89 GB/s.)
Peak memory usage: 272.88 MiB.
```

当然，我们可以写个组件把它记成一个指标，但 ClickHouse 的力量就在于我们不必这么做。存一个宽事件的仓库，在查询时从中推导出我们需要的指标，这就够了。所以当同事问「Pod 在收到终止请求后的 p95 替换时间是多少」，我们只要找到一组相关事件，而不是回答「等发个新指标」，再等下一个版本发布后给他答案。

### 扩展数据宇宙

既然认清了在高性能分析引擎里拥有深度、结构化遥测的巨大价值，我们一直在忙着给 LogHouse 增加更多数据落地目标，主要是应我们工程和支持团队的请求——他们喜欢用 LogHouse，希望所有关键数据都活在仓库里。今年，我们拥抱了一场向着高基数、基于宽事件的可观测性的文化转变，如上所示。

我们新增的一些遵循宽事件哲学的数据源包括：

* **kubenetmon：** 我们用于监控 Kubernetes 网络的开源工具，给我们对集群流量的深度洞察。`kubenetmon` 使用 Linux 的 conntrack 系统来捕获带字节/包计数的 L3/L4 连接数据。这提供了三项关键能力：取证（带每分钟带宽的时间序列连接记录）、归因（把连接映射到具体工作负载和 pod）、计量（对跨区域出口这类昂贵数据传输做成本追踪）。系统每分钟处理数百万条连接观测，帮我们识别昂贵的跨区域下载、追踪跨 AZ 流量模式，并把网络使用与实际成本关联。项目地址：[https://github.com/ClickHouse/kubenetmon](https://github.com/ClickHouse/kubenetmon)。
* **Kubernetes Event Exporter：** 我们 fork 了这个流行的 exporter 并加上原生 ClickHouse sink，让我们能大规模分析 Kubernetes API 事件。我们的 fork 在[这里](https://github.com/ClickHouse/kubernetes-event-exporter)。这对理解 K8s 里事物为什么随时间变化极其有用。不过我们不止步于此！我们已经在制定计划，不只摄取事件，而是把整个 k8s 对象模型都装进 LogHouse，并在每次变更时做快照。这将让我们能对过去六个月里任意时刻的所有集群全状态建模，并逐步回放所有变更。我们不再只知道「Pod X 在 15:47 被终止」，而能看到变更前后的完整集群状态，理解依赖关系、资源约束以及变更的级联影响。
* **控制面数据：** 我们采集控制面部门的所有运维数据——他们此前还没接入 LogHouse。
* **真实用户监控（RUM）：** 在一个仍在进行中的项目里，我们采集用户浏览器的前端性能指标，这些指标通过一个公共 gateway 推入我们的 OTel 管线。
* **Istio 访问日志：** 我们摄取来自 Istio 服务网格的 HTTP 层流量数据，捕获请求/响应模式、延迟和路由决策。结合 ClickHouse 的 `system.query_log` 和 kubenetmon 的网络流，这形成了强大的三维关联能力。当网络使用出现尖峰时，我们的支持团队能还原完整故事：当时在执行哪些具体的 SQL 查询、是什么 HTTP 请求触发了它们、以及确切的包流模式。这种跨层可见性把调试从猜测变成精确的根因分析——如果我们看到异常的出向流量，就能立刻判断它是来自昂贵的跨区域查询、备份操作，还是意外的复制，让排障对支持团队来说极其高效。

## 下一步与前方道路

对 LogHouse 来说，这是成长惊人地快的一年。通过走出「一刀切」的思路、拥抱专用且高效的工装，我们把可观测性平台扩展到了新的高度，同时显著改善了成本性能。集成 HyperDX 是这次演进的关键一环，在我们的 PB 级数据仓库之上提供了灵活而强大的用户体验。我们很期待看到明年会带来什么，我们会继续在这个坚实的基础上构建。

### 走向零影响抓取

虽然 SysEx 在设计上就注重效率和资源节制，客户偶尔还是会在自己的日志和指标里注意到我们的抓取查询。这些查询**带有严格的内存上限约束**，但当它们出错时（有时确实会），会引起担忧。虽然真正的资源影响微乎其微，但我们理解哪怕轻量的查询也可能在敏感环境里造成噪声或困惑。

为解决这一点，我们正在探索所谓的**零影响抓取**——SysEx 的下一次进化。目标是彻底消除集群内的查询执行，把抓取与运行中的系统完全解耦。一个有前途的方向是利用 **[S3 上的 plain rewritable 磁盘](https://clickhouse.com/docs/operations/storing-data#s3-plain-rewritable-storage)**——ClickHouse 本来就把自己的服务日志写在那里。在这个模型里，一组 SysEx worker 会直接挂载这些基于磁盘的日志表，绕过查询运行中 ClickHouse 实例的需要。这个设计会带来当前系统的所有好处——原生格式、高保真、最少转换——同时连「有运营影响」的观感也一并消除。

OpenTelemetry 依然是我们平台的关键组件，特别是在服务表还不可用之前的早期数据捕获阶段。这在崩溃循环时尤其有用——那种情况下结构化日志可能拿不到。不过，如果我们的零影响抓取方案被证明成功，它就能通过在集群整个生命周期提供高保真、低干扰的日志摄取路径，进一步降低我们对 OTel 的依赖。

这项工作仍在进行中，等我们在生产环境验证之后会分享更多。

### 迁移到 JSON

JSON 类型在 ClickHouse 里已经可用一段时间了，并且[最近在 25.3 版本达到 GA](https://clickhouse.com/blog/clickhouse-release-25-03)。它提供了一种灵活高效的方式来存储半结构化数据，在新字段出现时动态创建带合适类型的列。它甚至支持[多类型字段](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)，并能优雅地处理 schema 爆炸。

尽管有这些优势，我们仍在评估 JSON 在规模上有多契合常见的可观测性访问模式。举例来说，在一个完整的 JSON blob 里查一个字符串，实际上可能意味着扫描数千个列。有变通办法——比如在结构化数据之外再存一份 JSON 的原始字符串版本——但我们仍在这方面摸索最佳实践。

在文化层面，我们也逐渐认识到 Map 类型的实际边界——它此前一直服务得很好。我们大多数日志和资源属性都足够小、足够稳定，Map 依然是合适的选择。我们发现单层 JSON 日志往往就是你要的全部，而对例外情况，像 HyperDX 这样的工具会自动把 map 访问翻译成 [JSONExtract](https://clickhouse.com/docs/sql-reference/functions/json-functions#jsonextract) 函数。我们计划更广泛地采用 JSON，但这仍在进行中。预计我们会在未来的更新里分享更多。

## 结论

过去一年，LogHouse 从一个雄心勃勃的日志系统，演进成了支撑 ClickHouse Cloud 上从性能分析到实时调试一切工作的基础可观测性平台。最初只是一项省钱措施，如今成了文化与技术双重转型的催化剂，把我们推向大规模、高保真、基于宽事件的遥测。通过把 SysEx 这样的专用工具与 OpenTelemetry 这样的通用框架结合，再叠上 HyperDX 这样灵活的界面，我们构建的系统不仅能跟上我们的增长，还解锁了全新的工作流。这段旅程远未结束，但扩展到 100 PB 和 500 万亿行的这些教训，仍在塑造我们如何把可观测性当成一个在仓库规模上求解的核心数据问题。

## 致谢

我们内部可观测性方案的成功上线，离不开可观测性团队的不懈努力：Rory Crispin、Xander Garbett、Tommy Li 和 Vlad Seliverstov。

---

## 总结

- **这条管线的真正成本不在查询，而在格式转换的往返**。原生 ClickHouse 类型 → JSON → OTel log 格式 → 再被 ClickHouse 重新解释，每次转换都吃 CPU 并降低保真度。SysEx 的价值一半来自省下这些转换，一半来自「src 和 dst 表结构相同」这个副产品带来的全车队查询能力。
- **OTel 的失效模式是资源上限，而不是功能缺失**。当 collector 作为 DaemonSet 受 Kubernetes limits 约束时，流量尖峰下它只能丢数据——而且是丢在边缘、在数据到达 LogHouse 之前。这是最难被发现的一类数据丢失。
- **拉取式架构天然免疫背压**。scraper 按受控速率查询，LogHouse 不可用或源端突发都不会丢；代价是服务崩溃循环时抓不到数据。所以两者不是替代关系，而是分工：SysEx 拿结构化 system 表，OTel 拿 `stdout`/`stderr` 的临终遗言。
- **动态 schema 的正确解法是版本化 + Merge 引擎**。system 表 schema 是移动靶，硬同步 schema 必然失败；为每个新 schema 建一张表、查询时用 Merge 引擎统一成逻辑视图，既向前兼容又不牺牲查询简洁性。
- **「存一切、查询时聚合」是有前提的**。它之所以在 ClickHouse 上可行，是因为列式存储让高基数宽事件的存储成本可控；换到 Prometheus 那种按 label 组合建序列的模型里，同样的做法会直接基数爆炸。这一节最好理解为「ClickHouse 让 Observability 2.0 变得可运营」，而不是「指标存储都是错的」。
- 一句话：100 PB 不是靠更强的通用采集器撑起来的，而是靠「对关键数据绕开通用采集器」撑起来的。
