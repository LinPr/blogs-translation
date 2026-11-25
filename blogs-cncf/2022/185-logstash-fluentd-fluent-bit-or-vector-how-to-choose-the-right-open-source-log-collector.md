# Logstash、Fluentd、Fluent Bit 还是 Vector？如何选对开源日志采集器

> 原文标题：Logstash, Fluentd, Fluent Bit, or Vector? How to choose the right open-source log collector
> 原文链接：https://www.cncf.io/blog/2022/02/10/logstash-fluentd-fluent-bit-or-vector-how-to-choose-the-right-open-source-log-collector/
> 发布日期：2022-02-10

---

## 核心要点

- 评估日志采集器只有六个硬指标：吞吐、可靠性、可扩展性、格式覆盖、源与目的地覆盖、安全。
- Logstash 插件生态最大（数百个 input / filter / output 插件），但它是 Java 写的、依赖 JVM，内存占用决定了它不适合嵌入式与 IoT。
- Fluent Bit 的常驻内存典型值小于 1MB，能在 Kubernetes、裸金属、虚拟机、嵌入式设备上跑，还支持用 SQL 做流处理。
- Fluentd 与 Fluent Bit 同为 CNCF 项目、用 Apache 2.0 许可，是「厂商中立」这一条的决定性优势。
- Vector 用 Rust 写成，在内存安全与效率上有结构性优势，提供自定义 DSL 做转换，可当 agent 也可当 aggregator。
- 没有能通吃全场的采集器：资源受限选 Vector 或 Fluent Bit，要中立性选 Fluentd / Fluent Bit。

## 导读

这篇文章回答的是「我的环境该用哪个开源日志采集器」。作者没有给出单一冠军，而是先把评估维度拆成六条（吞吐、可靠性、扩展性、格式、源与目的、安全），再逐个过一遍 Logstash、Fluentd、Fluent Bit、Vector 的实际特征与代价。结论指向一个按场景分流的选型方式：重处理选 Logstash，资源受限选 Fluent Bit 或 Vector，要厂商中立选两个 CNCF 项目。读完你能拿到一份可执行的对照表，也能避开「只看插件数量」这个最常见的误判。

---

本文讨论最流行的几款日志采集器，包括 Logstash、Fluentd、Fluent Bit 和 Vector。

无论你已经在用某个开源日志采集器，还是正准备为环境挑一个或几个，都值得先弄清楚采集器要满足哪些关键需求，这些需求直接决定日常运维顺不顺。需求包括：高数据吞吐、可靠性、可扩展性、灵活性、安全性，以及资源消耗（CPU、内存）。本文就来讨论最流行的几款开源日志采集器：Logstash、Fluentd、Fluent Bit 与 Vector。

## 评估日志采集器时要考虑的关键需求

在深入具体实现之前，先看评估日志采集器时值得考虑的重要需求。

### 高数据吞吐

要成功定位问题，工程团队需要每秒处理高数量的日志、并保持低延迟。为了避免影响业务的中断或故障，工程师必须快速拿到关键日志数据，这正是高吞吐采集器更可取的地方。

### 可靠性

日志采集器应当保证处理后数据的高完整性。即使在吞吐上升时，数据的完整性也应被保持。采集器丢数据的频率与数量应当有界，并且理想情况下在任何条件下都应避免。

### 可扩展性

让采集器处理大流量数据的策略有好几种，例如过滤掉优先级不高的日志、解析或压缩复杂日志，这些只是其中几项。同时也要意识到，这类数据处理会带来 CPU 与内存占用的上升，这是换取扩展能力的代价。此外，当数据速率上升时，资源消耗会更高，还可能出现背压（backpressure），这同样会影响采集器的扩展能力。

### 处理多种数据格式

日志来自云应用与基础设施的各个部件，格式五花八门。容器与微服务用不同的编程语言或框架开发，日志格式的做法也各不相同。如果不需要为了覆盖这些格式而引入一个以上的采集器，整体复杂度就能降下来。

### 支持多种数据源与目的地

采集器从各种云环境取数据。日志数据源还可能包括 Kafka、Redis、RabbitMQ 这类消息队列与流平台。采集器把数据发往不同目的地，例如日志管理工具与存储归档。采集器能处理多种源与目的地，直接决定了它的灵活性与可用性。

### 安全

在评估任何采集器时，都应当考虑它处理敏感信息的能力：能否匿名化或排除机密字段，能否以安全的方式把日志发送到存储后端。

下面讨论具体的开源采集器及其关键特征。

{{< figure src="/images/posts/cncf/185-logstash-fluentd-fluent-bit-or-vector-how-to-choose-the-right-open-source-log-collector/01-selection.svg" caption="日志采集器选型的两条主轴：左侧偏向处理能力与插件生态（Logstash 需 JVM、Fluentd 用 Ruby），右侧偏向资源效率（Fluent Bit 常驻内存典型小于 1MB、Vector 用 Rust）。" >}}

## Logstash

[Logstash](https://www.elastic.co/logstash/) 是最流行的日志采集器之一，也是 ELK（Elasticsearch、Logstash、Kibana）栈的一部分。

Logstash 的关键优势：

- 能处理结构化与非结构化数据。
- 支持通过匿名化或排除敏感字段来提升数据安全性。
- 支持数百个插件，包括 input、filter、output 插件。其中 filter 插件负责聚合、解析等日志处理工作。

Logstash 是一个可靠、日志处理选项丰富的采集器，但如果内存占用小是关键要求，本文介绍的其他采集器可能更合适。因为 Logstash 用 Java 写成，需要 JVM 支持。如果你打算从嵌入式设备和 IoT 应用采集日志，它不是最佳选择。

## Fluentd

[Fluentd](https://www.fluentd.org/) 是一款内存占用小的日志采集器，能处理多种日志源与目的地。它支持的众多插件可以连接多种类型的源与目的地。与其他采集器一样，Fluentd 的典型源包括应用、基础设施与消息队列平台，常见的目的地是日志管理工具与存储归档。

Fluentd 的主要优势：

- 支持多种日志源与目的地
- 解析选项灵活且可扩展，支持大量输入格式
- 生态庞大，有数百个插件，还能用 Ruby 自己写插件
- 使用 Apache License 2.0
- 厂商中立（CNCF 项目）

如果你看重厂商中立，Fluentd 是个好选择。它在 Kubernetes 与容器化环境中的使用也非常普遍。

## Fluent Bit

[Fluent Bit](https://fluentbit.io/) 在 Kubernetes 集群这类容器化环境里表现良好。同时，Fluent Bit 因为占用小，既能扩展又能省资源。虽然它常被用于 Kubernetes 环境，也可以部署在裸金属服务器、虚拟机和嵌入式设备上。

Fluent Bit 的主要优势：

- 轻量设计，内存占用极低（通常小于 1MB）
- 易于横向扩展的架构
- 可插拔架构，配有一系列 input、filter、output 插件
- 同时支持基于 metric 与基于 log 的载荷
- 支持通过安全连接把日志发送到存储后端
- 支持用 SQL 做流处理
- 使用 Apache License 2.0
- 厂商中立（CNCF 项目）

与其他采集器一样，Fluent Bit 从各种源采集日志与 metric 并发送到不同目的地。它真正出彩的地方是嵌入式、边缘这类资源受限环境——在这些场景里，精简的运行时加上丰富的输入/输出选项至关重要。Fluent Bit 不仅是日志采集器，还能当流处理器用，也能作为 shipper 把日志转发给 Fluentd。

{{< figure src="/images/posts/cncf/185-logstash-fluentd-fluent-bit-or-vector-how-to-choose-the-right-open-source-log-collector/02-two-stage.svg" caption="两段式采集拓扑：Fluent Bit 以 DaemonSet 形式铺满每个节点做采集与过滤，再通过 forward 协议把日志交给可横向扩展的聚合层，最后由聚合层批量投递到后端。" >}}

> 💡 **译注**：Fluent Bit「小于 1MB」指的是常驻内存的典型量级，而不是二进制体积，也不包含你启用的插件与缓冲区。实际部署里真正吃内存的是三样东西：挂起的输出缓冲（尤其是后端不可达时的重试队列）、多行日志解析器（multiline parser）持有的状态，以及每条记录上带的元数据。所以「1MB」应当理解为一个下限参照，而不是容量规划的输入——按它算容量一定会超。

## Vector

[Vector](https://vector.dev/docs/) 定位为高性能日志采集器。与本文讨论的其他采集器相比，它是相对较新的产品。

Vector 的主要优势：

- 内存与 CPU 消耗高效，数据吞吐高
- 可靠性好，具备正确性与投递保证
- 内置自定义 DSL，以安全且高性能的方式对数据做实时转换
- 同时支持基于 metric 与基于 log 的载荷
- 大量输入与输出集成
- 既可以作为 agent 部署，也可以作为 aggregator 部署

Vector 是一个出色且灵活的选择：部署选项多、同时支持 metric 与 log、集成数量也可观。另外，因为 Vector 用 Rust 写成，它提供的内存安全与效率保证让它在既有产品中显得独特。无论你的环境是新的还是旧的，它都值得仔细看一看。

Vector 还引入了单元测试框架，让维护复杂的采集器拓扑变得更容易。此外，Vector 的软件组件会努力为投递到目的地的日志与事件提供投递保证，用户也能拿到关于组件整体代码稳定性的保证。

## 小结

很难找到一个能统治这个领域的单一采集器。选对采集器取决于你的具体需求。举例来说，如果你为 IoT 应用找采集器、要求资源消耗小，那么 Vector 或 Fluent Bit 比 Logstash 更合适。如果你看重厂商中立，Fluentd 和 Fluent Bit 这类由 CNCF 支持的项目是好选择。

仔细考察性能、资源消耗、对不同输入输出格式的支持灵活性、可扩展性、可靠性、厂商锁定与安全需求，能帮你找到适合自己的日志采集器。

幸运的是，无论你选哪个采集器，都有可能以可接受的成本、实时地搜索与分析日志。

想了解 EraSearch 如何与 Fluentd 集成，请阅读 [Connecting Fluentd to EraSearch](https://era.co/blog/connecting-fluentd-to-erasearch) 这篇博客。想了解 EraSearch 与 Vector 的集成，可以读这两篇：[Shipping Kubernetes Logs to EraSearch Using Vector](https://era.co/blog/k8s-to-erasearch) 与 [Collect All Cloudflare Logs Cost-Effectively](https://era.co/blog/vector-setup-for-cloudflare-ingestion)。

## 总结

- **先定约束，再选工具。** 六条需求里有两条通常是硬约束——资源上限（边缘 / IoT / 每节点 DaemonSet）和协议覆盖（Kafka、Redis、OTLP 之类）。把这两条先钉死，候选集往往只剩一两个，剩下的吞吐对比才有意义。
- **Logstash 的代价是 JVM。** 它的插件生态与 filter 表达力仍是四者里最强的，适合集中式聚合与重加工；但把 JVM 塞进每个节点的 DaemonSet 里不划算，这也正是「采集 / 聚合」两段式架构的由来。
- **Fluent Bit 与 Fluentd 是同一族的两个档位。** 前者轻、后者重但插件与解析能力更全，常见做法是 Fluent Bit 做 node agent、Fluentd 做 aggregator，两者之间的协议与 tag 路由是原生打通的。
- **Vector 的优势是「单一二进制 + 单一配置语言」。** 用 Rust 换来内存安全，用 VRL（Vector Remap Language）换来在配置里做转换而不用写插件；代价是生态与既有 Fluentd 插件资产不通用，迁移需要重写 pipeline。
- **容易踩的坑：把「支持 SQL 流处理」当成「可以替代流平台」。** Fluent Bit 的 SQL 处理器适合在采集侧做过滤与轻量聚合，但不提供 Kafka 那样的持久化、分区与多消费者语义。
- **一句话概括：** 采集器选型不是选最强的，而是选那个能被你的资源预算和运维能力长期兜住的。
