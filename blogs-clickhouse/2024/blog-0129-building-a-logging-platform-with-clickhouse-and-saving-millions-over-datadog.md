# 我们如何用 ClickHouse 搭起 19 PiB 的日志平台，省下数百万美元

> 原文标题：How we Built a 19 PiB Logging Platform with ClickHouse and Saved Millions
> 原文链接：https://clickhouse.com/blog/building-a-logging-platform-with-clickhouse-and-saving-millions-over-datadog
> 发布日期：2024-03-26
> 原文作者：Rory Crispin and Dale McDiarmid

---

## 核心要点

- 仅 AWS 各区域，LogHouse 就存了 **超过 19 PiB 未压缩数据、37 万亿行**，压缩后约 1.13 PiB，压缩比 **17 倍**。
- 当前 AWS 侧基础设施按目录价约 **每月 12.5 万美元**，折算未压缩 **每 TiB/月 23.76 美元**；同样负载在 Datadog 上至少贵 **200 倍**。
- 若按 30 天保留期估算，Datadog 对当前 5.4 PiB/月、10.17 万亿行/月的写入量开价约 **每月 2600 万美元**，且这远低于他们实际需要的 6 个月保留。
- 整个平台由 **1.5 个全职工程师**在**不到三个月**内建成，架构上刻意砍掉了 Kafka 缓冲层，只保留 OTel agent → gateway → ClickHouse 三段。
- 写入路径是 gateway 写 **Null 表**，挂在其上的物化视图在插入时执行 `SELECT`，把 `LogAttributes` / `ResourceAttributes` 里热点 key 抽成独立列落到 `SharedMergeTree` 目标表。
- 排序键 `(PodName, Timestamp)`、`LowCardinality(String)`（基数低于 10000 唯一值时启用）、`ZSTD(1)` 编码与 `bloom_filter` 跳数索引，共同支撑起多 PB 级的查询性能。

## 导读

ClickHouse 自己的可观测性团队要把公司内部的日志平台从 Datadog 换掉，这篇文章是他们的一手复盘：从「账单不可持续」这个动机开始，一路讲到 OTel collector 的部署形态、gateway 的批大小与缓冲策略、物化视图驱动的 schema 变换、跨区域查询怎么省掉无效扫描。最有价值的部分不是结论（ClickHouse 更便宜，这不用猜），而是他们在多 PB 规模上做的那些**取舍**：为什么不要 Kafka、为什么第一版把日志当纯文本存是个错误、为什么 gateway 宁可丢队头事件也不对 agent 反压。读完你能拿到一套可直接照搬的日志平台设计骨架，以及一份把成本量化到「每 TiB 每月多少美元」的模型。

## 目录

- 引言
- 选择 ClickHouse
- 问题的规模
- ClickHouse Cloud 基础设施
- 在 ClickHouse Cloud 之上构建
- 理解你的用户
- 几个早期的设计决定
- 选择 OpenTelemetry（OTel）
- 架构总览
- 写入处理
- Schema
- 增强 Grafana
- 跨区域查询
- 性能与成本
- 展望
- 结论

## 引言

我们信奉尽可能 dogfooding（吃自己的狗粮）自家技术，尤其是在那些我们认为 ClickHouse 解决得最好的问题上。去年我们详细讲过如何用 ClickHouse 搭一个[内部数据仓库](https://clickhouse.com/blog/building-a-data-warehouse-with-clickhouse)，以及遇到的挑战。这篇文章探讨的是另一个内部用例：可观测性——我们如何用 ClickHouse 满足内部需求，并存放 ClickHouse Cloud 产生的海量日志数据。往下读你会看到，这每年替我们省下数百万美元，让 ClickHouse Cloud 服务可以放心扩容，而不必担心[可观测性成本失控](https://clickhouse.com/resources/engineering/observability-tco-cost-reduction)，也不必在日志保留范围上妥协。

为了让别人也能从这段旅程中受益，我们把自家这套 ClickHouse 驱动的日志方案细节公开出来——**仅 AWS 区域就超过 19 PiB 未压缩、37 万亿行**。作为总体的设计哲学，我们力求把活动部件数量降到最低，并让设计尽可能简单、可复现。

> 正如后文[成本分析一节](/blog/building-a-logging-platform-with-clickhouse-and-saving-millions-over-datadog#cost-analysis)所示，按 Datadog 与 AWS 的目录价计算（ClickHouse 托管成本与 S3 存储成本），对我们这类负载而言 ClickHouse 至少比 Datadog 便宜 200 倍。

## 一支小团队，一个巨大挑战

一年多前我们[首次发布 ClickHouse Cloud](https://clickhouse.com/blog/clickhouse-cloud-generally-available) 时，不得不做些妥协。当时我们已经意识到 ClickHouse 可以用来搭可观测性方案，但优先级是先把 Cloud 服务本身做出来。为了尽快交付世界级的服务，我们起初选了 Datadog——云可观测性领域公认的市场领导者——来缩短上市时间。

这确实让我们把 ClickHouse Cloud 快速推到了 GA，但很快账单就变得不可持续。这个挑战并不只是 Datadog 的问题；很多现代工程团队在 [New Relic 这类厂商按席位计价的模式](https://clickhouse.com/resources/engineering/new-relic-alternatives/)上都会遇到类似情况。对规模化团队来说这是常态，而数据平台的选择往往是任何[基础设施监控工具对比](https://clickhouse.com/resources/engineering/top-infrastructure-monitoring-tools-comparison/)中最重要的因素。由于 ClickHouse server 与 Keeper 的日志占我们采集量的 98%，我们的数据量实际上随部署的集群数量线性增长。

面对这个挑战，我们的第一反应是做了大多数 Datadog 用户大概都被迫做的事——考虑限制数据保留期，或者[采用激进的日志采样来降本](https://clickhouse.com/resources/engineering/managing-petabyte-scale-logs-without-sampling)。把保留期压到 7 天确实是控成本的有效手段，但它直接冲突于用户（也就是排查问题的核心工程师与支持工程师）的需求，也冲突于「提供一流服务」这个首要目标。一旦 ClickHouse 出了问题（是的，我们有 bug），核心工程师需要能跨所有集群搜索最长 **6 个月**的全部日志。

按 30 天保留期算（离我们 6 个月的要求还差很远），在任何折扣之前，Datadog 的目录价是每百万事件 2.5 美元、每 GB 写入 0.1 美元（假设签年框）。对照我们当前每月 5.4 PiB / 10.17 万亿行的量，这意味着一笔每月 **2600 万美元**的预估开销。至于按所需的 6 个月保留期——这么说吧，压根没往那想。

## 选择 ClickHouse

基于大规模运维 ClickHouse 的经验、知道同样负载在它上面会明显更便宜，以及看到已有公司在 ClickHouse 上搭日志方案（例如 [highlight.io](http://highlight.io) 与 [Signoz](https://signoz.io/)），我们把日志存储迁移到 ClickHouse 列为优先事项，并组建了内部 Observability 团队。就这样，一支 **1.5 个全职工程师**的小团队，用**不到三个月**做出了这套 ClickHouse 驱动的日志平台「LogHouse」。

> 我们的内部 Observability 团队职责远不止 LogHouse。更宽的职责范围是让 ClickHouse 的工程师能看清我们运行的 ClickHouse Cloud 里所有集群的状态，因此我们提供多项服务，其中包括一个告警服务，用于发现那些应当被主动处理的集群行为模式。

## 问题的规模

截至写作时，ClickHouse Cloud 已在 9 个 AWS 区域和 4 个 GCP 区域可用，Azure 支持即将推出。仅我们最大的一个区域，每秒就产生**超过 110 万行日志**。跨所有 AWS 区域汇总，数字相当惊人：

![logging_01.png](https://clickhouse.com/uploads/logging_01_782b16807d.png)

这里最直观的大概是我们达到的压缩水平——19 PiB 压缩到约 1.13 PiB，也就是 **17 倍**。ClickHouse 达到的这种压缩率对项目的成功至关重要，它让我们能在保持良好查询性能的同时，以合理的成本扩展。

> 我们 LogHouse 环境的总量目前已超过 19 PiB。这个数字仅包含 AWS 环境。

## ClickHouse Cloud 基础设施

我们在[之前的文章](https://clickhouse.com/blog/building-clickhouse-cloud-from-scratch-in-a-year)里讨论过 ClickHouse Cloud 背后的架构。这套架构中与我们日志方案最相关的特性是：ClickHouse 实例以 pod 形式部署在 Kubernetes 上，由自定义 operator 编排。

Pod 把日志写到 `stdout` 与 `stderr`，按标准配置被 [Kubernetes 捕获为文件](https://kubernetes.io/docs/concepts/cluster-administration/logging/#how-nodes-handle-container-logs)。然后由 OpenTelemetry agent 读取这些日志文件并转发给 ClickHouse。

虽然大部分数据来自 ClickHouse server（某些实例在重负载下每秒可打 4000 行日志）与 Keeper 日志，我们也采集云数据面的数据，即运行在节点上的 operator 与支撑服务的日志。ClickHouse 集群编排依赖 [Keeper（我们核心团队开发的 C++ ZooKeeper 替代品）](https://clickhouse.com/blog/clickhouse-keeper-a-zookeeper-alternative-written-in-cpp)，它会产出涉及集群操作的详细日志。任何时刻 Keeper 日志约占流量的 50%（ClickHouse server 日志占 49%，数据面占 1%），但这份数据集的保留期更短，只有 1 周（server 日志是 6 个月），因此它在总数据量中的占比小得多。

## 在 ClickHouse Cloud 之上构建

既然我们要监控的是 ClickHouse Cloud，承载 LogHouse 的集群就不能放在 ClickHouse Cloud 基础设施内部——否则就等于在被监控系统与监控工具之间制造依赖。

但我们仍然想受益于 ClickHouse Cloud 背后的技术——具体说，是通过 [SharedMergeTree](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates) 表引擎实现的存算分离。它的主要好处是：数据存在 S3、本地有大块 NVMe 做缓存，同时集群可以近乎无限地横向扩展。以我们的体量（而且随着客户增加只会更大），我们不希望陷入「因为磁盘不够就得再开集群和节点」的麻烦。把所有数据放在 S3、节点只用本地 NVMe 做缓存，我们就能轻松扩展，把注意力放回数据本身。

![logging_02.png](https://clickhouse.com/uploads/logging_02_1f8a02b436.png)

因此，我们在每个区域跑一套自己的「迷你 ClickHouse Cloud」（见下图），连 Kubernetes operator 都用 ClickHouse Cloud 的。能用上「cloud」这套东西，是我们能在这么短时间内建成方案、并以小团队管理基础设施的根本原因。我们确实是站在巨人的肩上（也就是 ClickHouse 核心团队）。

这套方案是为我们的需求量身定制的，但它等价于 ClickHouse Cloud 的 [Dedicated Tier](https://clickhouse.com/pricing)：客户的集群部署在专属基础设施上，可以控制部署的某些方面，比如升级与维护窗口。最重要的是，想复刻这套方案的其他用户不会受同样的循环依赖约束，直接用一套 ClickHouse Cloud 集群就行。

> 我们目前正在把内部集群（比如 LogHouse）迁进 ClickHouse Cloud 基础设施。届时它会隔离在一个独立的 Kubernetes 集群里，但除此之外就是一套与客户所用完全相同的「标准」ClickHouse Cloud 集群。

## 理解你的用户

用 ClickHouse 存日志，要求用户[接受基于 SQL 的可观测性](https://clickhouse.com/blog/the-state-of-sql-based-observability)。主要含义是：用户得习惯用 SQL 和 ClickHouse [丰富的字符串匹配函数](https://clickhouse.com/docs/en/sql-reference/functions/string-search-functions)与[分析函数](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference)来搜日志。有了 Grafana 这类可视化工具，这个转变会容易些——它提供了[常见可观测性操作的查询构建器](https://clickhouse.com/blog/clickhouse-grafana-plugin-4-0)。

在我们这里，用户是 ClickHouse 的支持工程师与核心工程师，对 SQL 极为熟悉。好处是查询通常高度优化，但也带来另一类挑战。最突出的是：这些是高级用户，可视化工具只用于初步分析，之后他们就想用 ClickHouse client 直连 LogHouse 实例。这意味着我们需要一种简单方式，让用户在任意仪表盘与 client 之间自由切换。

多数情况下，对 Cloud 问题的排查始于 Prometheus 采集的集群指标触发的告警。这些告警捕捉的是可能有问题、应当被调查的行为（比如 part 数量过多）。另一种情况是客户通过支持渠道报障，反馈某种异常行为或无法解释的错误。

只有当需要更深层分析时，日志才登场。到这一步，支持工程师或核心工程师已经定位了客户集群、所在区域以及对应的 Kubernetes namespace。这意味着大多数搜索会同时按时间和一组 pod 名过滤——后者可以很容易从 Kubernetes namespace 推出来。

我们后面展示的 schema 就是针对这些具体工作流优化的，也是我们能在多 PB 规模上交付优秀查询性能的原因之一。

## 几个早期的设计决定

以下这些早期决定深刻影响了最终架构。

### 不跨区域传输数据

首先，我们不跨区域发送日志数据。考虑到即使小区域产出的数据量也很大，从数据出境成本看，集中式日志不可行。取而代之，我们在每个区域部署一套 LogHouse 集群。下文会讲，用户依然可以跨区域查询。

### 不用 Kafka 队列做消息缓冲

用 Kafka 队列做消息缓冲是日志架构里很流行的模式，由 ELK 技术栈带火。它有几个好处：主要是有助于提供更强的消息投递保证、缓解背压。消息从采集 agent 发到 Kafka 并写盘。理论上，集群化的 Kafka 实例应该能提供高吞吐的消息缓冲，因为把数据线性写盘的计算开销低于解析处理消息——比如在 Elastic 里，分词与索引的开销就相当可观。把数据从 agent 移走，还能降低因源端[日志轮转](https://kubernetes.io/docs/concepts/cluster-administration/logging/#log-rotation)而丢消息的风险。最后，它还提供一定的消息重放与跨区域复制能力，对某些用例可能有吸引力。

但是，ClickHouse 插入数据非常非常快——中等硬件上每秒数百万行。来自 ClickHouse 的背压很罕见**。**所以在我们这个规模上，用 Kafka 队列并不划算，反而意味着不必要的架构复杂度和成本。选定这套架构时，我们也接受了一条重要原则——**不是所有日志都需要同样的投递保证**。在我们的场景里，对传输中数据丢失的容忍度更高，因为日志还有第二份副本（就在实例本身上），需要时可以取——尽管我们仍努力把传输中丢包降到最低，因为缺失消息可能干扰排查。

#### 改善传输中的数据丢失

目前的传输中丢包率高于我们觉得舒服的水平。我们把它归因于几个因素：

1. 写入层缺少自动扩缩容，在 ClickHouse Cloud 里发生特定事件（例如升级）时容易受流量尖峰冲击。尽管有第 2 点，这仍是我们打算开发的能力。
2. 我们发现 OTEL collector 存在一个问题：agent 与 gateway 之间的连接分布不均，导致 gateway 上出现「热点」，单个 collector 承担了过高比例的负载。这个 collector 被打爆，叠加第 1 点，就造成了更高的传输中丢日志率。我们正在解决这个问题，并打算把修复回馈给社区，让其他人也受益。

我们目前没有启用 ClickHouse Cloud 的自动扩缩容，因为来自 ClickHouse 自身的背压出现频率很低。不过，随着上述问题被逐项解决，我们的 ClickHouse 实例可能会遇到更多流量尖峰。到目前为止，collector 的既有问题实际上起了缓冲作用，替 ClickHouse 挡住了这些波动。往后我们可能就需要探索 ClickHouse Cloud 自动扩缩容器的潜在收益，以更好地应对预期中的需求增长。

尽管有这些挑战，我们并不后悔不用 Kafka 的决定。坚持这条原则让我们的架构更简单、更便宜、延迟更低；而且我们有信心，通过上述动作能把传输中丢包率降到可接受水平。

### 结构化日志

我们很想说，自家日志从一开始就是结构化的、干净地插进一套完美 schema。可惜并非如此。最初的部署把日志当作纯文本字符串发送，用户靠 ClickHouse 的字符串函数去抽取元数据。这么做的动因是用户更喜欢以原始形态消费日志。虽然这样压缩率依然很好，但查询性能受损，因为每条查询都要做线性扫描。这是一个原始架构上的错误，我们希望你不要重蹈覆辙。

在与用户讨论利弊之后，我们转向结构化日志，让 ClickHouse 实例以 JSON 打日志。如下文所述，这些 JSON key 默认存进 `Map(String, String)` 类型。不过，我们预期会被频繁查询的部分字段会在插入时抽出来作为完整列。这些列随后可用于排序键，并配置成能利用[二级索引](https://clickhouse.com/docs/en/optimize/skipping-indexes)和[专用编解码器](https://clickhouse.com/blog/optimize-clickhouse-codecs-compression-schema)。这使得 `pod_name` 这类列上的查询得以优化，保证最常见的工作流享有优化的查询性能。用户依然可以访问 Map 里的 key 以获取不常访问的元数据。不过按我们的经验，这类查询很少不带针对已优化列的过滤条件。

## 选择 OpenTelemetry（OTel）

选择 [OpenTelemetry](https://clickhouse.com/engineering-resources/opentelemetry-otel) 是我们最大的设计决定，因此值得单开一节。这也是我们起初最没底的决定，因为项目启动时 [ClickHouse OTel exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/exporter/clickhouseexporter/README.md) 在日志采集方面（相较于 tracing）还相对未经检验——它处于 alpha 阶段，我们也不知道有谁在我们的规模上用过。我们决定投入，基于几个因素：

- **社区采用度**——整个 OTel 项目获得了惊人的采用。我们也看到其他公司成功使用 ClickHouse exporter，尽管它还是 alpha。此外，一批 ClickHouse 驱动的可观测性公司，例如 [highlight.io](http://highlight.io) 与 [Signoz](https://signoz.io/)，都把 OTel 作为写入标准。
- **投资未来**——项目本身已经达到一定的成熟度与采用度，预示它将成为采集日志、链路与指标的事实标准。Dynatrace、Datadog、Splunk 等商业可观测性厂商的投入，说明业界普遍接受它崛起为标准。
- **不止于日志**——我们也考虑过其他日志采集 agent，特别是 Fluentd 与 Vector，但我们想要一套能让 LogHouse 日后轻松扩展到指标与链路的栈。

### 自定义 processor

OTel 常见的挫败之一是必须在 YAML 里声明复杂 pipeline，把 receiver、processor、sender 串起来。我们在 OTel collector 实例（位于 gateway 层——见下文）里做了大量处理，还需要按来源做条件路由，例如 ClickHouse 实例、数据面与 Keeper 日志要分别进入不同 schema 优化过的表。

按我们的经验，维护这段 YAML 容易出错、也难测试。与其依赖它，我们[用 Go 开发了一个自定义 processor](https://github.com/ClickHouse/opentelemetry-collector-contrib/tree/main/processor/loghouseprocessor) 来承载全部所需的变换逻辑。代价是要部署一个自定义构建的 OTel collector，好处是任何处理逻辑的改动都能轻易测试。这条使用自定义 processor 的内部 pipeline 也比用声明式方式拼出来的等价实现更快，进一步省资源、降低端到端延迟。

## 架构总览

高层看，我们的 pipeline 长这样：

![logging_03.png](https://clickhouse.com/uploads/logging_03_eace7ea686.png)

我们把 OTel collector 既作为每个 Kubernetes 节点上的 agent 用于日志采集，也作为 gateway 用于把消息处理后再送往 ClickHouse。这是 [OpenTelemetry 文档](https://opentelemetry.io/docs/collector/deployment/gateway/)里经典的 agent-gateway 架构，好处是把日志处理的开销从节点本身移走。这有助于把 agent 的资源占用压到最低，因为它只负责把日志转发给某个 gateway 实例。由于 gateway 承担全部消息处理，它必须随着 Kubernetes 节点数（也就是日志量）增加而扩容。如下文所示，这套架构让每个节点上有一个 agent，其资源按底层实例类型分配。依据是：更大的实例类型上 ClickHouse 活动更多，因而日志更多。这些 agent 再把日志转发给一组 gateway「银行」做处理，gateway 按总日志吞吐量扩容。

展开来说，单个区域（AWS 或 GCP，很快会有 Azure）大致如下：

![logging_04.png](https://clickhouse.com/uploads/logging_04_a3a7e63e33.png)

最直观的一点是架构有多简单。对此有几点重要说明：

{{< figure src="/images/posts/clickhouse/blog-0129-building-a-logging-platform-with-clickhouse-and-saving-millions-over-datadog/01-flow.svg" caption="LogHouse 采集链路：节点上的 OTel agent 只负责转发，gateway 做批处理与变换，最终经 Null 表与物化视图落进 SharedMergeTree。" >}}

- 我们的 ClickHouse Cloud 环境（AWS）目前混用 `m5d.24xlarge`（96 vCPU、384GiB 内存）、`m5d.16xlarge`（64 vCPU、256GiB 内存）、`m5d.8xlarge`（32 vCPU、128GiB 内存）、`m5d.2xlarge`（8 vCPU、32GiB 内存）和 `r5d.2xlarge`（8 vCPU、64GiB）。由于 ClickHouse Cloud 允许用户创建总资源规模各异的集群（固定 1:4 的 vCPU:内存比），通过纵向与横向伸缩，ClickHouse pod 的实际规格会不同。这些 pod 如何打包到节点上本身是个话题，我们推荐[这篇博客](https://clickhouse.com/blog/packing-kubernetes-pods-more-efficiently-saving-money)。但总体而言，这意味着更大的实例类型承载更多 ClickHouse pod（它们产出我们的大部分日志数据）。所以实例规格与需要由 agent 转发的日志量之间存在强相关。
- OTel Collector agent 以 [DaemonSet 形式部署在每个 Kubernetes 节点上](https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/)。分配给它们的资源取决于底层实例规格。总体我们有三档 T 恤尺码：small、medium、large。对 `m5d.16xlarge` 实例，我们使用 large agent，分配 1 vCPU 与 1GiB 内存。这足以在该节点被完全占满时仍采集节点上 ClickHouse 实例的日志。我们在 agent 层做最少的处理以压低资源开销，只从日志文件里抽时间戳来覆盖 Kubernetes 观测到的时间戳。给 agent 分配更多资源的影响不止是托管成本：更重要的，它们会影响我们 [operator 在节点上高效打包 ClickHouse 实例的能力](https://clickhouse.com/blog/packing-kubernetes-pods-more-efficiently-saving-money)，可能导致驱逐和资源闲置。下表是节点规格到 agent 资源的映射（仅 AWS）：

| Kubernetes 节点规格 | Collector agent 尺码 | 分配给 collector agent 的资源 | 日志速率 |
|----------------------|------------------------------|------------------------------|--------------|
| m5d.16xlarge         | Large                        | 1 CPU, 1GiB                  | 10k/秒   |
| m5d.8xlarge          | Medium                       | 0.5 CPU, 0.5GiB              | 5k/秒    |
| m5d.2xlarge          | Small                        | 0.2CPU, 0.2GiB               | 1k/秒    |

- OTel collector agent 通过一个配置了[拓扑感知路由](https://kubernetes.io/docs/concepts/services-networking/topology-aware-routing/)的 Kubernetes service 把数据发给 gateway 实例。由于每个区域在每个可用区至少有一个 gateway（为了高可用），这默认就能把数据路由到同一可用区（尽可能）。在日志吞吐更高的大区域，我们会部署更多 gateway 来扛负载。例如在我们最大的区域，目前用 16 个 gateway 处理每秒 110 万行。每个 gateway 有 11 GiB 内存和 3 个核。
- 由于 LogHouse 实例位于另一个 Kubernetes 集群，为了与 Cloud 保持隔离，gateway 通过该集群的 NLB 把流量转发过去。这个 NLB 目前不是可用区感知的，导致跨可用区通信多于最优水平。因此我们正在确保它利用新发布的 [Availability Zone DNS affinity](https://aws.amazon.com/about-aws/whats-new/2023/10/aws-nlb-availability-performance-capabilities/)。
- 我们的 gateway 与 agent 全部由 Helm chart 部署，Helm chart 作为 CI/CD pipeline 的一部分自动部署，由 [ArgoCD](https://argo-cd.readthedocs.io/en/stable/) 编排，配置放在 Git 里。
- collector gateway 通过 Prometheus 指标监控，并有告警在它们出现资源压力时触发。
- ClickHouse 实例使用与 Cloud 相同的部署架构——3 个 Keeper 实例分布在不同可用区，ClickHouse 也相应分布。
- 我们最大的 LogHouse ClickHouse 集群由 5 个节点组成，每个 200GiB 内存、57 核，跑在 `m5d.16xlarge` 上，每秒处理超过 100 万行插入。
- 每个区域目前部署一套单实例 Grafana，其流量通过 NLB 在本地 LogHouse 集群上负载均衡。不过如下文详述，每套 Grafana 都能访问其他区域（通过 TailScale VPN 与 IP 白名单）。

### 调优 gateway 与处理背压

由于 gateway 承担了我们的大部分数据处理，从它们身上榨出性能是降本与提升吞吐的关键。测试中我们确认，每个 3 核的 gateway 大约能处理 **每秒 6 万个事件**。

gateway 不做任何数据落盘，只在内存里缓冲事件。目前 gateway 分配 11 GiB，每个区域部署足够数量，以便在 ClickHouse 不可用的罕见情况下提供最长 **2 小时**的缓冲。因此，当前的内存/CPU 比与 gateway 数量是在吞吐量和「ClickHouse 挂掉时有足够内存缓冲日志消息」之间的折中。我们更偏好横向扩展 gateway，因为容错更好（若某台 EC2 节点出问题，我们的风险更小）。

重要的是，如果缓冲区满了，队列前端的事件会被丢弃，也就是说 gateway 始终接受来自 agent 的事件，我们在那里不做反压。不过 2 小时的窗口已被证明足够，OTel pipeline 的问题很少影响我们的数据保留质量。话虽如此，我们目前也在探索让 OTel collector 为 gateway 缓冲到磁盘的能力——这可能让我们对下游问题有更强的韧性，同时还有可能降低 gateway 的内存占用。

![logging_05.png](https://clickhouse.com/uploads/logging_05_fc59835ed8.png)

![logging_06.png](https://clickhouse.com/uploads/logging_06_ff9e1225c7.png)

初次部署时我们做了一些粗略测试来确定最优批大小。这是在「高效写入 ClickHouse」与「日志能及时可搜」之间的折中。更具体说，虽然更大的批通常对 ClickHouse 插入更优，但这必须与数据可用性和 gateway 上的内存压力（以及极大批次时 ClickHouse 的压力）平衡。我们最终把 [batch processor](https://github.com/open-telemetry/opentelemetry-collector/blob/main/processor/batchprocessor/README.md) 的批大小定为 **15K 行**，既能提供所需吞吐，也满足我们「数据 2 分钟内可查」的 SLA。

最后，我们确实会遇到低吞吐时段。因此我们还会在 5 秒后强制 flush gateway 里的 batch processor（见 [`timeout`](https://github.com/open-telemetry/opentelemetry-collector/blob/main/processor/batchprocessor/README.md)），确保数据在上述 SLA 内可用。由于这可能导致较小的插入，我们遵循 ClickHouse 最佳实践，依赖[异步插入](https://clickhouse.com/docs/en/cloud/bestpractices/asynchronous-inserts)。

> 💡 **译注**：这里「不落盘、队列满丢队头」的设计值得多想一层——它把 gateway 变成一个纯粹的**无状态高速管道**，代价是最坏情况下丢数据。之所以敢这么选，是因为日志在源端（实例本地文件）还有一份副本，且丢少量日志不会让排查失效；如果换成金融流水这种「丢一条就是事故」的负载，就必须改成落盘缓冲或端到端确认，此时 Kafka 那样的持久队列反而会重新变得合理。

## 写入处理

### 物化视图

OTel collector 把字段汇进两个主要的 map：`ResourceAttributes` 与 `LogAttributes`。前者包含 agent 实例添加的字段，在我们的场景里主要是 Kubernetes 元数据，比如 pod 名与 namespace。`LogAttributes` 则包含日志消息的实际内容。由于我们以结构化 JSON 打日志，这里可以有多个字段，例如线程名与产生日志的源码行号。

```json
{
  "Timestamp": "1710415479782166000",
  "TraceId": "",
  "SpanId": "",
  "TraceFlags": "0",
  "SeverityText": "DEBUG",
  "SeverityNumber": "5",
  "ServiceName": "c-cobalt-ui-85-server",
  "Body": "Peak memory usage (for query): 28.34 MiB.",
  "ResourceSchemaUrl": "https://opentelemetry.io/schemas/1.6.1",
  "ScopeSchemaUrl": "",
  "ScopeName": "",
  "ScopeVersion": "",
  "ScopeAttributes": "{}",
  "ResourceAttributes": "{
      \"cell\":\"cell-0\",
      \"cloud.platform\":\"aws_eks\",
      \"cloud.provider\":\"aws\",
      \"cluster_type\":\"data-plane\",
      \"env\":\"staging\",
      \"k8s.container.name\":\"c-cobalt-ui-85-server\",
      \"k8s.container.restart_count\":\"0\",
      \"k8s.namespace.name\":\"ns-cobalt-ui-85\",
      \"k8s.pod.name\":\"c-cobalt-ui-85-server-ajb978y-0\",
      \"k8s.pod.uid\":\"e8f060c5-0cd2-4653-8a2e-d7e19e4133f9\",
      \"region\":\"eu-west-1\",
      \"service.name\":\"c-cobalt-ui-85-server\"}",
  "LogAttributes": {
      \"date_time\":\"1710415479.782166\",
      \"level\":\"Debug\",
      \"logger_name\":\"MemoryTracker\",
      \"query_id\":\"43ab3b35-82e5-4e77-97be-844b8656bad6\",
      \"source_file\":\"src/Common/MemoryTracker.cpp; void MemoryTracker::logPeakMemoryUsage()\",
      \"source_line\":\"159\",
      \"thread_id\":\"1326\",
      \"thread_name\":\"TCPServerConnection ([#264])\"}"
}
```

重要的是，这两个 map 里的 key 都可能变化，属于半结构化。比如随时可能引入新的 Kubernetes label。ClickHouse 的 Map 类型很适合收集任意键值对，但它提供不了最优的查询性能。在 24.2 版本里，对 Map 列的查询需要解压并读取整个 map 的值——即使只访问一个 key。我们建议用户用物化视图把最常查询的字段抽到专用列里，这在 ClickHouse 里做起来很简单，且能显著提升查询性能。例如，上面那条消息可能变成：

```json
{
  "Timestamp": "1710415479782166000",
  "EventDate": "1710374400000",
  "EventTime": "1710415479000",
  "TraceId": "",
  "SpanId": "",
  "TraceFlags": "0",
  "SeverityText": "DEBUG",
  "SeverityNumber": "5",
  "ServiceName": "c-cobalt-ui-85-server",
  "Body": "Peak memory usage (for query): 28.34 MiB.",
  "Namespace": "ns-cobalt-ui-85",
  "Cell": "cell-0",
  "CloudProvider": "aws",
  "Region": "eu-west-1",
  "ContainerName": "c-cobalt-ui-85-server",
  "PodName": "c-cobalt-ui-85-server-ajb978y-0",
  "query_id": "43ab3b35-82e5-4e77-97be-844b8656bad6",
  "logger_name": "MemoryTracker",
  "source_file": "src/Common/MemoryTracker.cpp; void MemoryTracker::logPeakMemoryUsage()",
  "source_line": "159",
  "level": "Debug",
  "thread_name": "TCPServerConnection ([#264])",
  "thread_id": "1326",
  "ResourceSchemaUrl": "https://opentelemetry.io/schemas/1.6.1",
  "ScopeSchemaUrl": "",
  "ScopeName": "",
  "ScopeVersion": "",
  "ScopeAttributes": "{}",
  "ResourceAttributes": "{
      \"cell\":\"cell-0\",
      \"cloud.platform\":\"aws_eks\",
      \"cloud.provider\":\"aws\",
      \"cluster_type\":\"data-plane\",
      \"env\":\"staging\",
      \"k8s.container.name\":\"c-cobalt-ui-85-server\",
      \"k8s.container.restart_count\":\"0\",
      \"k8s.namespace.name\":\"ns-cobalt-ui-85\",
      \"k8s.pod.name\":\"c-cobalt-ui-85-server-ajb978y-0\",
      \"k8s.pod.uid\":\"e8f060c5-0cd2-4653-8a2e-d7e19e4133f9\",
      \"region\":\"eu-west-1\",
      \"service.name\":\"c-cobalt-ui-85-server\"}",
  "LogAttributes": "{
      \"date_time\":\"1710415479.782166\",
      \"level\":\"Debug\",
      \"logger_name\":\"MemoryTracker\",
      \"query_id\":\"43ab3b35-82e5-4e77-97be-844b8656bad6\",
      \"source_file\":\"src/Common/MemoryTracker.cpp; void MemoryTracker::logPeakMemoryUsage()\",
      \"source_line\":\"159\",
      \"thread_id\":\"1326\",
      \"thread_name\":\"TCPServerConnection ([#264])\"}"
}
```

为了完成这个变换，我们利用 ClickHouse 的物化视图。gateway 并不把数据插入 MergeTree 表，而是插入一张 [Null 表](https://clickhouse.com/docs/en/engines/table-engines/special/null)。这张表类似 `/dev/null`，不持久化收到的数据。但挂在它上面的物化视图会对插入的数据块执行 `SELECT` 查询，查询结果被送往目标 SharedMergeTree 表，由后者存储最终变换后的行。下图示意这个过程：

![logging_07.png](https://clickhouse.com/uploads/logging_07_ab9e5280d1.png)

{{< figure src="/images/posts/clickhouse/blog-0129-building-a-logging-platform-with-clickhouse-and-saving-millions-over-datadog/02-mv.svg" caption="插入期的行变换：写 Null 表只是入口，物化视图对每个插入块执行 SELECT，把 Map 里的热点 key 抽成独立列后落到目标 SharedMergeTree 表。" >}}

借助这个机制，我们获得了一条灵活且原生的 ClickHouse 行变换路径。要改变从 map 中抽取哪些列、如何组织 schema，只需[先修改目标表，再更新视图以抽取所需列](https://clickhouse.com/docs/en/sql-reference/statements/alter/view)。

## Schema

我们的数据面与 Keeper 日志各有专用 schema。由于大部分数据来自 ClickHouse server 日志，下面聚焦这份 schema。这是接收物化视图数据的目标表：

```sql
CREATE TABLE otel.server_text_log_0
(
	`Timestamp` DateTime64(9) CODEC(Delta(8), ZSTD(1)),
	`EventDate` Date,
	`EventTime` DateTime,
	`TraceId` String CODEC(ZSTD(1)),
	`SpanId` String CODEC(ZSTD(1)),
	`TraceFlags` UInt32 CODEC(ZSTD(1)),
	`SeverityText` LowCardinality(String) CODEC(ZSTD(1)),
	`SeverityNumber` Int32 CODEC(ZSTD(1)),
	`ServiceName` LowCardinality(String) CODEC(ZSTD(1)),
	`Body` String CODEC(ZSTD(1)),
	`Namespace` LowCardinality(String),
	`Cell` LowCardinality(String),
	`CloudProvider` LowCardinality(String),
	`Region` LowCardinality(String),
	`ContainerName` LowCardinality(String),
	`PodName` LowCardinality(String),
	`query_id` String CODEC(ZSTD(1)),
	`logger_name` LowCardinality(String),
	`source_file` LowCardinality(String),
	`source_line` LowCardinality(String),
	`level` LowCardinality(String),
	`thread_name` LowCardinality(String),
	`thread_id` LowCardinality(String),
	`ResourceSchemaUrl` String CODEC(ZSTD(1)),
	`ScopeSchemaUrl` String CODEC(ZSTD(1)),
	`ScopeName` String CODEC(ZSTD(1)),
	`ScopeVersion` String CODEC(ZSTD(1)),
	`ScopeAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
	`ResourceAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
	`LogAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
	INDEX idx_trace_id TraceId TYPE bloom_filter(0.001) GRANULARITY 1,
	INDEX idx_thread_id thread_id TYPE bloom_filter(0.001) GRANULARITY 1,
	INDEX idx_thread_name thread_name TYPE bloom_filter(0.001) GRANULARITY 1,
	INDEX idx_Namespace Namespace TYPE bloom_filter(0.001) GRANULARITY 1,
	INDEX idx_source_file source_file TYPE bloom_filter(0.001) GRANULARITY 1,
	INDEX idx_scope_attr_key mapKeys(ScopeAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
	INDEX idx_scope_attr_value mapValues(ScopeAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
	INDEX idx_res_attr_key mapKeys(ResourceAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
	INDEX idx_res_attr_value mapValues(ResourceAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
	INDEX idx_log_attr_key mapKeys(LogAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
	INDEX idx_log_attr_value mapValues(LogAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
	INDEX idx_body Body TYPE tokenbf_v1(32768, 3, 0) GRANULARITY 1
)
ENGINE = SharedMergeTree
PARTITION BY EventDate
ORDER BY (PodName, Timestamp)
TTL EventTime + toIntervalDay(180)
SETTINGS index_granularity = 8192, ttl_only_drop_parts = 1;
```

关于这份 schema 的几点观察：

- 排序键用 `(PodName, Timestamp)`。这是针对我们的查询访问模式优化的——用户通常按这两列过滤。其他用户应基于自己的预期工作流调整。
- 除基数极高的列之外，所有 String 列都用 `LowCardinality(String)` 类型。它会用字典编码字符串值，已被证明能改善压缩，从而提升读性能。我们目前的经验法则是：基数低于 **10000** 个唯一值的字符串列都套这层编码。
- 所有列的默认压缩编解码器都是 level 1 的 ZSTD。这是由数据存在 S3 这一点决定的。虽然 ZSTD 压缩速度可能慢于 LZ4 等替代品，但换来了更好的压缩比和始终很快的解压速度（[波动约 20%](https://engineering.fb.com/2016/08/31/core-data/smaller-and-faster-data-compression-with-zstandard/)）。用 S3 做存储时，这些特性更可取。
- 继承自 [OTel schema](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/exporter/clickhouseexporter/exporter_logs.go#L131)，我们对所有 map 的 key 与 value 都使用了 [`bloom_filters`](https://clickhouse.com/docs/en/optimize/skipping-indexes#bloom-filter-types)。这为 map 的键和值提供了基于 Bloom filter 数据结构的二级索引。Bloom filter 是一种能以空间高效的方式测试集合成员资格的数据结构，代价是存在少量误判概率。理论上，这让我们能快速判断[磁盘上的 granule](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#mark-files-are-used-for-locating-granules) 里是否包含某个 map key 或 value。这个过滤逻辑上说得通，因为某些 map key/value 应当与 pod 名、时间戳这些排序键存在相关性，即特定 pod 会有特定属性。但也有些 key 存在于每个 pod 上——我们并不指望在这些值上的查询会被加速，因为至少有一行命中过滤条件的概率非常高（在这套配置里 `GRANULARITY=1`，即一个 block 就是一个 granule）。关于为什么需要在排序键与列/表达式之间存在相关性，详见[这里](https://clickhouse.com/docs/en/optimize/skipping-indexes#skip-best-practices)。这条通用规则也已考虑用于 `Namespace` 等其他列。总的来说，这些 Bloom filter 是「慷慨」加上的，需要优化——这是待办事项。0.01 的误判率同样没有调过。

### 让数据过期

所有 schema 都按 `EventDate` 分区，带来多项好处——见上面 schema 里的 `PARTITION BY EventDate`。首先，由于大部分查询只覆盖最近 6 小时的数据，这提供了一条快速过滤到相关 part 的途径。虽然这意味着在较宽日期范围上需要查询的 part 数量更多，但我们没有发现这对这类查询有明显影响。

最重要的是，它让我们能高效地让数据过期。借助 ClickHouse 的[核心数据管理能力](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#mergetree-table-ttl)，我们只需丢弃超出保留时间的任何分区——见 `TTL EventTime + toIntervalDay(180)` 声明。对 ClickHouse server 日志来说这是 **180 天**，正如上面 schema 所示，因为核心团队用它来排查已发现问题在历史上的流行情况。其他日志类型（例如 Keeper 的日志）保留需求短得多，因为它们在初次问题定位之后用处有限。这种分区方式还让我们能用 [`ttl_only_drop_parts`](https://clickhouse.com/docs/en/operations/settings/settings#ttl_only_drop_parts) 来高效丢弃数据。

## 增强 Grafana

Grafana 是我们推荐的 ClickHouse 可观测性数据可视化工具。最近发布的 4.0 版本让从 Explore 视图快速查询日志变得容易得多，内部工程师也很认可。虽然我们开箱即用地使用该插件，但也通过一个额外的 [scenes 插件](https://grafana.com/developers/scenes)扩展了 Grafana 以满足自身需求。这个应用我们称为 LogHouse UI，观点鲜明、针对我们的特定负载做了优化，并与 Grafana 插件紧密集成。几个需求促成了它的诞生：

- 有些特定可视化对诊断是必需的。虽然可以用仪表盘来做，但我们希望它们与日志浏览体验紧密结合——可以理解为 Explore 与 Dashboard 的混合体。仪表盘需要用变量，我们有时觉得不太顺手；同时我们希望查询尽可能针对最常见的访问模式优化。
- 用户在处理问题时通常按 namespace 或 cluster id 查询。LogHouse UI 能自动把查询收敛到按 pod 名（外加用户的时间限制）过滤，从而确保排序键被高效利用。
- 由于不同数据类型有各自的专用 schema，LogHouse UI 插件会根据查询自动切换底层 schema，为用户提供无缝体验。
- 我们实际的表 schema 会变。多数情况下我们能在不影响 UI 的前提下完成修改，但界面具备 schema 感知显然更好。因此我们的插件确保在查询特定时间范围时使用正确的 schema。这让我们能够改 schema 而不必担心破坏用户体验。
- 用户对 SQL 极为熟练，往往在 UI 里做完初步排查后就想切到 ClickHouse client 查询日志。我们的应用会为任何可视化提供带对应 SQL 的 clickhouse-client 快捷命令。这让用户能一键在工具之间切换：典型工作流从 Grafana 开始，之后通过 client 做更深入分析，在那里写出高度聚焦的 SQL 查询。
- 我们的应用还启用了跨区域查询，下文详述。

总体而言，我们与日志数据相关的工作负载大部分是探索性的，仪表盘通常基于指标数据。因此，定制化的日志浏览体验是合理的，也被证明值得投入。

![logging_08.png](https://clickhouse.com/uploads/logging_08_2db04edd26.png)

## 跨区域查询

我们始终追求为用户提供最好的体验，因此希望有一个单一入口可以查询任意 ClickHouse 集群，而不需要用户跑到各区域的 Grafana 实例去查本地数据。

如前所述，我们的数据量太大，任何跨区域复制都不可行——仅数据出境费用就会超过当前运行 ClickHouse 基础设施的成本。因此我们需要确保任意 ClickHouse 集群都能从 Grafana 所在区域（及其对应的故障转移区域）被查询到。

最初朴素的做法是直接使用 ClickHouse 的 [Distributed 表](https://clickhouse.com/docs/en/engines/table-engines/special/distributed)，这样任意节点都能查询所有区域。这需要我们在每个 LogHouse 区域配置一个逻辑集群，[由每个区域一个分片组成](https://clickhouse.com/docs/en/engines/table-engines/special/distributed#distributed-clusters)，分片内含相应节点。这实际上创建了一个连接所有区域所有 LogHouse 节点的单一巨型集群。

这能工作，但查询 Distributed 表时必须向每个节点发出请求。由于我们不跨区域复制数据，任一查询只有某一个区域的节点拥有相关数据。这种缺乏地理感知的设计意味着其他集群会白费资源去评估一个永远匹配不到数据的查询。对于带排序键（pod 名）过滤的查询，开销很小。但更宽泛的探索性查询——尤其是涉及线性扫描的——会浪费大量资源。

我们曾通过巧妙使用 [cluster](https://clickhouse.com/docs/en/sql-reference/table-functions/cluster) 函数解决这一点，但它让查询变得相当笨重、不必要的复杂。于是我们改用 Grafana 和我们自己的插件来做必要的路由，使应用具备区域感知能力。

![logging_09.png](https://clickhouse.com/uploads/logging_09_0033938f33.png)

这要求把每个集群都配置成一个数据源。当用户查询某个 namespace 或 pod 时，我们定制的插件确保只查询与该 pod 所在区域关联的数据源。

## 性能与成本

### 成本分析

> 以下分析不考虑 LogHouse 的 GCE 基础设施，只聚焦 AWS。我们的 GCE 环境确实与 AWS 有相似的线性价格特征，只是基础设施成本有些波动。

当前 AWS LogHouse 基础设施成本为**每月 12.5 万美元**（按目录价），每月处理 5.4 PiB（未压缩）吞吐。

> 这 12.5 万美元包含托管 gateway 的硬件。需要说明，这些 gateway 同时承载我们的指标 pipeline，并非专用于日志处理。因此作为 LogHouse 写入侧的硬件成本，这个数字是高估的。

这套基础设施存储六个月的数据，总计 19 PiB 未压缩，压缩后仅略超 1 PiB，存在 S3 上。虽然很难给出精确的成本模型，但我们按每月 TiB 吞吐量来预估成本。这需要几个假设：

- 我们的 EC2 基础设施会随吞吐线性扩展。我们有信心 OTel gateway 在资源与每秒事件数上会线性扩展。更大的吞吐需要更多 ClickHouse 资源用于写入，我们同样假设这是线性的。反过来说，较小的吞吐需要更少的基础设施。
- ClickHouse 为我们的数据维持约 **17 倍**的压缩比。
- 假设数据量增长时用户数不变，并忽略 S3 GET 请求费用——它与查询和插入次数相关，我们不认为它显著。
- 为简化，假设 30 天保留期。

最近一个月我们写入了 5532TB 数据。用这个数字和上面的成本可以算出每 TiB 每月的 EC2 成本：

`每 TiB 每月的 EC2 成本是 ($125,000/5542) = $22.55`

使用 [S3 每 GiB 0.021 美元](https://aws.amazon.com/s3/pricing/)的成本和 17 倍压缩比，我们得到一个函数：

T = 每月吞吐的 TiB 数（未压缩）

**`Cost ($) = EC2 Cost (Ingest/Query) + Retention (S3) = (22.55 * T) + ((T*1024 )/17 * 0.021) = 23.76T`**

**由此得到每 TiB（未压缩）每月的成本为 23.76 美元。**

![logging_10.png](https://clickhouse.com/uploads/logging_10_f756246996.png)

![logging_11.png](https://clickhouse.com/uploads/logging_11_5de2b0777f.png)

> 这里的黄线其实就是 ClickHouse！200 倍的价格差让 ClickHouse 在 Datadog 的量级上看起来是一条水平线。仔细看，它并不完全平 :)

现实中我们存 6 个月数据，AWS LogHouse 承载 19 PiB 未压缩日志。不过这只影响存储成本，不改变我们使用的基础设施规模。这得益于用 S3 实现了存算分离。代价是当需要线性扫描时（例如历史分析），查询性能会变慢。我们接受这一点，以换取更低的每 TiB 总体价格，如下所示：

`(1.13 PiB (compressed) * 1048576 * 0.021) =  $24,883 + $125000 ≈ $150,000`

所以每月 15 万美元支撑 19.11 PiB 未压缩日志，即每 TiB **7.66 美元**。

### 成本对比

鉴于我们从未认真把 Datadog、[New Relic](https://clickhouse.com/resources/engineering/new-relic-alternatives/) 或 Elastic 等其他方案视为在价格上有哪怕一点竞争力，很难说我们具体省了多少。

如果考虑 Datadog 并把保留期限制在 30 天，我们可以估算一下价格。假设我们完全不查询（可能有点乐观），则需要支付每 GiB 写入 0.1 美元。按当前的事件大小（见前面的核心指标），1 TiB 约等于 18.85 亿个事件。Datadog 还对每百万日志事件每月另收 2.50 美元。

于是我们每 TiB 未压缩每月的成本为：

**`Cost ($) = Ingest + Retention = (T*1000*0.1) + (T*1885*2.5) = 100T+4712T=4812T`**

即每 TiB 未压缩吞吐约 **4230 美元**。**这比 ClickHouse 贵 200 倍以上**。这个巨大差距凸显了选择高效架构的财务影响，而这也是[降低可观测性 TCO](https://clickhouse.com/resources/engineering/observability-tco-cost-reduction) 的核心原则。

### 性能

我们最大的 ClickHouse LogHouse 集群由 5 个节点组成，每个 200 GiB 内存、57 核，容纳超过 10 万亿行，数据压缩超过 17 倍。每个云区域一套集群，目前 LogHouse 在 **13 个集群/区域、48 个节点**上共承载超过 **37 万亿行、19 PiB** 数据。

![metrics_loghouse_67cec905a4.png](https://clickhouse.com/uploads/metrics_loghouse_67cec905a4.png)

我们的查询延迟略超一分钟。需要说明，这个性能一直在改善，并且被核心团队做的分析型查询严重拉偏（从 50 分位数就能看出）——这类查询会扫全部 37 万亿行去定位某个特定日志模式（比如确认某个客户遇到的问题，过去 6 个月里是否有其他用户也遇到过）。用查询耗时直方图最能说明这一点。

![query_times_loghouse_7b99162b70.png](https://clickhouse.com/uploads/query_times_loghouse_7b99162b70.png)

## 展望

从 ClickHouse 核心数据库开发的角度看，Observability 团队对若干工作很期待，其中最重要的是[半结构化数据](https://github.com/ClickHouse/ClickHouse/issues/54864)：

近期把 JSON 类型推向生产可用的努力，将非常适用于我们的日志用例。这个特性目前正在重构，`Variant` 类型的开发为更健壮的实现打下基础。就绪后，我们预期它会取代我们现在的 map，提供类型更强（即非统一类型）、而且可能具备层级的元数据结构。

从集成角度看，我们会继续支持可观测性方向，确保整条 pipeline 上的集成能力持续升级。这体现在升级用于采集与聚合的 ClickHouse OpenTelemetry exporter，以及一个更强、观点更鲜明的 ClickHouse Grafana 插件。

## 结论

这篇文章里，我们分享了构建 ClickHouse 驱动日志方案的历程细节——今天它仅 AWS 区域就存储了超过 19 PiB 数据（压缩后 1.13 PiB）。

我们回顾了这套平台背后的架构与关键技术决定，希望能对同样想用「各自领域最好的工具」搭可观测性平台、而不是用 Datadog 这类开箱即用服务的读者有帮助。

最后，我们证明了对我们这类可观测性负载，ClickHouse 至少比 Datadog 便宜 200 倍——Datadog 在 30 天保留期下的预估成本是惊人的**每月约 2600 万美元**！

---

## 总结

- **成本结构是驱动力**：ClickHouse 路线折算下来是每 TiB 未压缩每月 23.76 美元（30 天保留假设），6 个月实际保留时约 7.66 美元/TiB，而 Datadog 同口径约 4230 美元/TiB，差距 200 倍量级。
- **架构要敢做减法**：砍掉 Kafka 缓冲层的前提是「日志在源端还有第二份副本」以及「对传输中丢失有容忍度」。这条前提不成立（金融流水、审计日志）时，持久队列会重新变得必要。
- **写入路径靠物化视图而非应用侧加工**：写 Null 表 → 物化视图插入期 `SELECT` → 目标 SharedMergeTree 表，schema 演进只需改目标表再改视图，不必动 gateway。
- **schema 设计三条硬规则**：排序键对齐真实查询模式（这里是 `(PodName, Timestamp)`）、基数低于 10000 的字符串用 `LowCardinality`、S3 存储场景默认 `ZSTD(1)`。Bloom filter 要按「是否与排序键相关」决定加不加，不要一律堆。
- **容易踩的坑**：第一版把日志当纯文本 String 存，压缩率还行但查询被迫线性扫描，这是原文自认的架构错误；`PARTITION BY EventDate` 配 `ttl_only_drop_parts` 才能高效过期数据。
- 一句话概括：能不能省下钱，取决于你能不能把「查询模式」和「存储布局」对齐到同一个排序键上——ClickHouse 只是让这件事的代价变得很低。
