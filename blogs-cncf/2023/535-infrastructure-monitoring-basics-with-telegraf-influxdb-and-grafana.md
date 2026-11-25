# 用 Telegraf、InfluxDB 与 Grafana 搭建基础设施监控基础

> 原文标题：Infrastructure monitoring basics with Telegraf, InfluxDB, and Grafana
> 原文链接：https://www.cncf.io/blog/2023/09/21/infrastructure-monitoring-basics-with-telegraf-influxdb-and-grafana/
> 发布日期：2023-09-21

---

## 核心要点

- InfluxDB 3.0 由 Apache Arrow、Parquet 与 DataFusion 三项开源技术驱动，官方给出的指标是每秒可写入 400 万个值，查询响应达到毫秒级。
- 「监控」与「可观测性」的分工在于：监控面向已知问题（预定义阈值 + 告警），可观测性面向未知问题（通过关联多源数据做根因定位）。
- Telegraf 提供 300 多个插件，同时支持 pull 与 push 两种采集方式，能解析 Prometheus、JSON、XML、CSV 等多种格式，因此被社区称为「采集侧的瑞士军刀」。
- InfluxDB 3.0 用单一存储同时承载 metrics、logs 与 traces，避免为每种信号各建一套存储、再在查询时做 join。
- Grafana 侧的 FlightSQL 插件让 InfluxDB 与 Grafana 之间可以用原生 SQL 建面板，配合 `$__` 变量做动态查询。

## 导读

这篇文章源自作者在 Open Source Summit North America 的一场演讲，讲的是 InfluxDB 最老的本行——基础设施监控。它用一个虚构的「Whisper GPT」案例，把监控拆成网络、服务器、APM、云基础设施四个子领域，然后逐层套上 TIG 技术栈（Telegraf + InfluxDB + Grafana）与 OpenTelemetry。

读完之后你能得到一张完整的架构蓝图：数据怎么采、存在哪、怎么用，以及 InfluxDB 3.0 为什么要在存储层重写。文中的取舍判断（schema on write、单一存储、SQL 查询）对选型讨论有直接参考价值。

---

今年早些时候，我有幸在 [Open Source Summit North America](https://www.youtube.com/watch?v=ESub4SAKouI&list=PLbzoR-pLrL6osxY8Ao02UdjFIYux9I-Qi&index=164) 做了一场演讲。在挑题目时，我觉得是时候回到本源，聊聊当年让 InfluxDB 一举成名的主题：基础设施监控。

尤其让我兴奋的是，有机会向开源社区展示 [InfluxDB 3.0 的新能力](https://www.influxdata.com/resources/influxdb-3-0-vs-oss/)，并解释它们对基础设施监控场景的未来意味着什么。

本文把那场演讲的要点拆解开来，并对这些话题做更深入的探讨，给出进一步的洞察与讨论。

## 监控 vs 可观测性

InfluxDB 有能力同时应对监控与可观测性两类场景。3.0 不仅提升了两者的性能，也让可观测性场景在大规模下变得可行。在进入细节之前，我们先对齐一下概念：讨论[监控与可观测性](https://www.influxdata.com/blog/observability-vs-monitoring-understanding-differences)之间究竟有什么区别。

**监控（Monitoring）：**

监控涉及对指标、日志与事件的采集和分析，用以跟踪系统性能。监控过程使用预定义的规则与阈值，检测潜在问题，并在阈值被突破时产生告警，从而帮助维持系统健康。这种方法可以应用于各类基础设施，无论物理世界还是数字世界。

**可观测性（Observability）：**

可观测性在监控之上更进一步，把代码与基础设施的埋点（instrumentation）也纳入进来，以暴露相关数据。这使团队能深入理解系统的行为。通过关联来自不同来源的数据，它有助于诊断问题、定位根因，进而提供可执行的洞察，支撑有效的问题解决。追踪（tracing）——把请求或事务在系统各组件间的行程描绘出来——是最典型的可观测性工具。

乍看之下，监控与可观测性似乎在服务同一个目的，但它们从不同角度切入系统健康。监控是主动的：设定预定义规则与阈值，确保系统运行在期望参数之内，关注的是「一切是否在轨」，偏离时告警。而可观测性更偏诊断性质：关注「为什么」发生了某件事，并下钻到系统行为之中。两者都旨在维持系统健康与性能，但监控更偏向发现已知问题，可观测性则聚焦探索未知问题。不过在现代系统管理的图景里，两者是互补的：合在一起，它们提供系统健康、性能与行为的整体视角，同时保障健壮性与韧性。

### 监控与可观测性的领域

我们可以进一步把这些概念归入几个不同的领域，每个领域有其专注点与应用场景：

**[网络监控（Network monitoring）](https://www.influxdata.com/resources/network-monitoring-with-influxdata/)**：观察路由器、交换机、防火墙等网络组件的性能，以确保数据传输高效、发现瓶颈、识别安全威胁。

**服务器监控（Server monitoring）**：跟踪物理或虚拟服务器的性能与可用性，包括 CPU 使用率、内存消耗、磁盘空间与响应时间，以确保性能最优并减少停机。

**[应用性能监控（APM）](https://www.influxdata.com/resources/application-performance-monitoring-apm-using-the-influxdb-time-series-platform)**：监控软件应用的性能，识别代码、数据库或基础设施组件中的问题、瓶颈与低效之处。（应用性能监控在原文中以蓝色标示，因为它同样可以归入可观测性范畴，我们稍后会讲到。）

**云基础设施监控（Cloud infrastructure monitoring）**：跟踪虚拟机、存储、数据库等云服务的性能与可用性，以优化资源分配、压低成本。

## 一个待解决的问题

现在进入有意思的部分！我一直觉得，当你手上有一个问题要解决时，先了解你打算采用的方案，会更容易下手。我们让 ChatGPT 编一个基础设施问题，其中涉及为前面讨论的每个领域设计监控方案。

基于这个问题，我们可以把架构拆解成监控与可观测性的各个子领域：

**网络监控**：监控网络流量，尤其是对模型的请求。

**服务器监控**：跟踪承载主力模型的 Whisper GPT 服务器的性能，重点是 CPU 与 GPU 指标。

**应用性能监控（APM）**：这包含两个方面：

1. 监控运行在裸金属基础设施上的 Kubernetes 集群。
2. 为开发者提供工具，以便主动分析 Whisper 平台内的代码。

**云基础设施监控**：利用 App Runner 或 Amazon EKS 之类的服务做前端管理。

## 解决问题

接下来我会展示如何用 TIG 技术栈（[Telegraf](https://www.influxdata.com/time-series-platform/telegraf/)、[InfluxDB 3.0](https://www.influxdata.com/products/influxdb-overview/) 与 [Grafana](https://www.influxdata.com/partners/grafana/)）以及 [OpenTelemetry](https://www.influxdata.com/blog/opentelemetry-tutorial-collect-traces-logs-metrics-influxdb-3-0-jaeger-grafana/) 来处理这些问题。不过在展开之前，我们先画一张架构蓝图。

### 数据采集

Telegraf 是我们首选的开源数据采集 agent，专门为采集指标与事件而设计。它配备了 [300 多个插件](https://www.influxdata.com/products/integrations/)，覆盖数据的输入、转换与输出，是一个用途广泛的时间序列数据 agent。社区称它为监控与可观测性数据采集的「瑞士军刀」，因为按插件用法不同，它既能以 pull 方式采集，也能以 push 方式采集。它还能解析相当多的数据格式，包括 Prometheus、JSON、XML、CSV 以及[更多](https://github.com/influxdata/telegraf/tree/master/plugins/parsers)。

来看看我们可能会用哪些插件来解决 Whisper GPT 的问题：

| **领域** | **插件** |
| --- | --- |
| 网络监控 | [gNMI](https://github.com/influxdata/telegraf/blob/master/plugins/inputs/gnmi/README.md) [Net](https://github.com/influxdata/telegraf/tree/master/plugins/inputs/net) [SNMP](https://github.com/influxdata/telegraf/blob/master/plugins/inputs/snmp/README.md) |
| 服务器监控 | [CPU](https://github.com/influxdata/telegraf/blob/master/plugins/inputs/cpu/README.md) [Disk](https://github.com/influxdata/telegraf/blob/master/plugins/inputs/disk/README.md) [Diskio](https://github.com/influxdata/telegraf/blob/master/plugins/inputs/diskio/README.md) [Mem](https://github.com/influxdata/telegraf/blob/master/plugins/inputs/mem/README.md) [Processes](https://github.com/influxdata/telegraf/tree/master/plugins/inputs/processes) [Nvidia SMI](https://github.com/influxdata/telegraf/tree/master/plugins/inputs/nvidia_smi) [System](https://github.com/influxdata/telegraf/tree/master/plugins/inputs/system) |
| APM | [Kubernetes Inventory](https://github.com/influxdata/telegraf/tree/master/plugins/inputs/kube_inventory) [Kubernetes](https://github.com/influxdata/telegraf/tree/master/plugins/inputs/kubernetes) [OpenTelemetry](https://github.com/influxdata/telegraf/tree/master/plugins/inputs/opentelemetry) [Prometheus](https://github.com/influxdata/telegraf/tree/master/plugins/inputs/prometheus) |
| 云基础设施监控 | [CloudWatch](https://github.com/influxdata/telegraf/tree/master/plugins/inputs/cloudwatch) [Kubernetes Inventory](https://github.com/influxdata/telegraf/tree/master/plugins/inputs/kube_inventory) [Kubernetes](https://github.com/influxdata/telegraf/tree/master/plugins/inputs/kubernetes) |

按设计，Telegraf 表现得像一条数据流水线：你可以在数据到达最终输出之前，让它流经不同的插件完成处理与聚合。下面这张架构图很好地展示了这一点。

{{< figure src="/images/posts/cncf/535-infrastructure-monitoring-basics-with-telegraf-influxdb-and-grafana/01-telegraf-pipeline.svg"
    caption="Telegraf 的插件流水线：input 负责拉/推采集与解析，processor 做聚合与转换，aggregator 汇总，最后经 output 写出。" >}}

在演讲的这个位置，我深入讲了 Telegraf 的最佳实践与初次部署。强烈推荐去看我们的 [InfluxDB University 的 Telegraf 课程](https://university.influxdata.com/courses/telegraf-basics-tutorial/)了解更多。

### 数据存储

数据采集这一项打勾之后，接下来建立基础设施监控架构的拱心石……数据存储。

InfluxDB 3.0 是为大规模处理指标、追踪与日志、支撑实时分析而专门构建的时间序列数据库。这由我们构建数据库引擎所用的三项核心开源技术驱动：[Apache Arrow](https://www.influxdata.com/glossary/apache-arrow/)、[Parquet](https://www.influxdata.com/glossary/apache-parquet/) 与 [DataFusion](https://www.influxdata.com/glossary/apache-datafusion/)。若想了解更多关于我们如何部署这些技术的内容，强烈推荐看这篇[博客](https://www.influxdata.com/blog/influxdb-3-0-system-architecture/)。

> 💡 **译注**：这三项技术各自解决一个硬约束。Arrow 提供列式内存格式，让查询引擎跨语言零拷贝交换数据；Parquet 提供列式磁盘格式，把压缩率和扫描效率同时提上来；DataFusion 是可嵌入的查询执行引擎，负责把 SQL 编译成对 Arrow 数据的算子。三者拼起来的效果是：写入的列式数据可以直接被 SQL 引擎扫描，不需要先转成行式再查——这是「单库同时装 metrics/logs/traces」在工程上成立的前提，也是 3.0 相对 OSS 版性能提升的结构性原因。

就其核心而言，InfluxDB 在我们的场景下带来了一些相当可观的收益：

| 收益 | 说明 |
| --- | --- |
| 写入时定义 schema（Schema on write） | 在监控场景里这是明摆着的优势。使用传统数据库时，schema 设计是开发者最费钱费时的任务之一。而且这个问题不会消失，因为随着 Whisper GPT 的演进而 schema 也会变。InfluxDB 在首次写入数据时构建 schema，无需从零设计，这让 schema 能随方案一起演进。 |
| 写入与查询性能 | 在多数监控场景中，用户需要对正在写入的数据获得近实时的可见性，而这些数据可能来自数百个数据源、每天产生 GB 级的时间序列。InfluxDB 每秒可写入超过 400 万个值，同时提供毫秒级的查询返回时间。强烈推荐看这篇[博客了解我们的部分性能数据](https://www.influxdata.com/blog/influxdb-3-0-is-2.5x-45x-faster-compared-to-influxdb-open-source/)。 |
| 单一数据存储 | 监控与可观测性领域最有意思的问题之一，是如何存储不同类型的时间序列数据：traces、metrics 与 logs。多数成熟的提供商为每种信号使用不同的存储技术，然后在查询时提供一个接口来 join 这些结果。InfluxDB 3.0 让我们把所有东西放在单一存储里，降低了总体拥有成本。 |
| 查询支持 | 在 InfluxDB 3.0 中，我们希望强调「在开发者所在之处与他们相遇」，这意味着提供大多数用户——无论新老——都能上手的查询语言。InfluxQL 与 SQL 为开发者提供了高效的接口选择，它们也为使用这两种语言的第三方方案提供了丰富的生态。 |

在演讲的这个位置，我再次讨论了最佳实践与 InfluxDB 3.0 的上手方式。强烈推荐看 [InfluxDB 3.0 Essentials 课程](https://university.influxdata.com/courses/influxdbu-essentials-iox/)补上这部分内容。

### 让数据发挥作用

我们已经到达第二个里程碑。此时，我们的 Whisper GPT 基础设施监控流程已经在采集与存储数据了。

接下来需要拿这些数据做点事。取决于你自己的规划或公司现有基础设施，你可能已经很清楚这部分会怎么展开。为了完整起见，我们来讨论一些思路。

Grafana 是一个开源的数据可视化与监控平台。它允许用户创建交互式面板，用于实时数据分析以及跨多种数据源跟踪指标。它是与 InfluxDB 搭配使用最广泛的平台之一。关于 Grafana 与 InfluxDB 的组合已有数百篇博客与文章，所以我们聚焦 3.0 带来的新东西。

[FlightSQL 插件](https://grafana.com/grafana/plugins/influxdata-flightsql-datasource/)为 InfluxDB 与 Grafana 之间提供了一种新的连接方式，允许用户用原生 SQL 构建面板。下表给出了 Grafana 中一些有用的 SQL 查询。

注意我们可以使用 `$__` 变量让查询动态化。上面的示例展示了随时间监控 CPU 使用率、以及读取最近一次总内存读数的方法。

你可以在[这里](https://github.com/InfluxCommunity/InfluxDB-3-Quick-Starts)找到完整面板。

{{< figure src="/images/posts/cncf/535-infrastructure-monitoring-basics-with-telegraf-influxdb-and-grafana/02-tig-architecture.svg"
    caption="TIG 栈的整体分层：Telegraf 采集侧按领域接不同插件，InfluxDB 3.0 用 Arrow/Parquet/DataFusion 单库承载三类信号，Grafana 经 FlightSQL 用 SQL 查询。" >}}

### OpenTelemetry

最后想提的一点是 OpenTelemetry。InfluxDB 3.0 为指标、日志与追踪提供单一数据存储。我们正在努力提供所需的各种集成，让 InfluxDB 成为 OpenTelemetry 技术栈的「即插即用」方案。最终目标是通过 Grafana 这块「单一玻璃面板」，让追踪能与指标并排可视化和检查。

我们用 Killercoda 提供了一个在线交互式演示，你可以[在这里](https://killercoda.com/influxdata/course/demos/otel)试用。

## 最后的润色

构建基础设施监控平台的三步里程碑。

我冒昧地往「数据发挥价值」清单里又加了一些集成。最后，把它应用到我们的 Whisper GPT 平台上作为收尾。

通过整合 Telegraf、InfluxDB 与 Grafana（也就是 TIG 技术栈），我们设计出一个可扩展的方案，能够在多个领域内采集、存储与处理基础设施数据。

我希望这篇博客不仅让你了解 InfluxDB 3.0 与基础设施监控的旅程，也能点燃你对开源广阔世界的兴趣。开放架构带来大量收益，你挖得越深，发现越多。如果你对 InfluxDB、Telegraf 或基础设施监控有任何问题或意见，欢迎通过 [Slack](https://www.influxdata.com/slack) 联系我。我很乐意听到你的反馈。

---

## 总结

- **先分清监控与可观测性的边界，再谈选型。** 监控回答「是否在轨」（阈值 + 告警），可观测性回答「为什么偏离」（关联 traces/metrics/logs 做根因），前者是后者的输入而不是替代品。
- **TIG 栈的分工是按数据生命周期切的。** Telegraf 管采集与解析（300+ 插件、pull/push 双模式），InfluxDB 管存储与查询，Grafana 管可视化；每一层都能单独替换，这是它比一体化方案更容易落地的地方。
- **schema on write 是监控场景的真实收益。** 监控数据的「schema」本质上是标签集合，随业务演进不断变化；写入时推导 schema 省掉了预建模，代价是写入路径上多一次判断。
- **单一存储的价值在查询侧才兑现。** 把 traces、metrics、logs 放进同一个库，省掉的不只是存储成本，更是「查询时跨库 join」带来的延迟与一致性妥协。
- **SQL 作为查询接口降低了上手门槛。** FlightSQL 让 Grafana 面板直接用原生 SQL 查询 InfluxDB，`$__` 变量做动态时间窗；但复杂的降采样与填充仍可能需要 InfluxQL 或 Flux 的表达力。

一句话概括：TIG 栈并不新，真正变化的是存储层——Arrow + Parquet + DataFusion 让「一个库装下三种信号」从愿景变成了可测的性能数字。
