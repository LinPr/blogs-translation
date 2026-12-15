# ClickPipes for Kafka：ClickHouse Cloud 的托管摄取服务

> 原文标题：ClickPipes for Kafka - ClickHouse Cloud Managed Ingestion Service
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-clickpipes-for-kafka-managed-ingestion-service
> 发布日期：2023-07-14
> 原文作者：Ryadh Dahimene

---

## 核心要点

- ClickPipes for Kafka 发布：用户可直接连接远端 Kafka broker，把数据摄取进 ClickHouse Cloud 服务，配置一条持续摄取管道**不到一分钟**。
- 当时 ClickPipes 处于 **private preview**（私有预览）阶段，需通过 waitlist 申请；官方计划在当年晚些时候转为 GA。
- 首批支持的数据源是 **Confluent Cloud** 与 **Apache Kafka**，合作来自 Confluent 的 **Connect with Confluent（CwC）** 计划。
- 定位是在已有 `clickhouse-kafka-connect` sink 的基础上再进一步：把集成路径做成原生的「零配置」体验，而不是手搭连接器。
- 官方列出的四条优势：直观的数据接入、为持续摄取而建、为速度与规模设计、释放实时分析价值。
- 路线图上写着 Kinesis、Google Pub/Sub、Azure Event Hub 等云原生事件源，也开放接受对象存储监控、CDC 场景的建议。

## 导读

这篇是 ClickPipes for Kafka 的发布公告，核心论点很朴素：团队在实时分析上花的时间，常常被「把数据从 A 搬到 B」吃掉了，而这部分工作并不产生业务价值。ClickPipes 的做法是把摄取层做成 ClickHouse Cloud 的原生能力，用户只选数据源与格式、调好 schema，剩下的持续摄取由服务负责。文章交代了发布时间点的状态（private preview）、首批数据源（Confluent Cloud 与 Apache Kafka）、与 Confluent 的合作关系，以及接下来要扩到哪些流式系统。读完你能知道这项能力当时能做什么、还不能做什么，以及它和已有 Kafka Connect 方案的分工。

---

今天在 ClickHouse，我们很高兴宣布 ClickPipes for Kafka 发布。这项新的 ClickHouse Cloud 体验让用户能够简单地连上远端 Kafka broker，并立即开始把数据摄取进自己的 ClickHouse 服务。这个新特性释放了 ClickHouse Cloud 的全部潜力，让用户能够利用近实时的数据去做洞察与分析。

ClickPipes 是 ClickHouse Cloud 的一项原生能力，目前处于私有预览阶段。你可以[在这里加入等待名单](https://clickhouse.com/cloud/clickpipes#joinwaitlist)。

（原文此处嵌入一段 YouTube 演示视频：[视频演示](https://www.youtube.com/watch?v=rSUHqyqdRuk)。）

## 「实时分析 ❤️ 实时数据」

Apache Kafka 是一个无处不在的事件流平台，成千上万家公司用它构建高性能数据管道、流式分析、数据集成和关键业务应用，并且常常与 ClickHouse 搭配使用。正因如此，对我们来说，先为 ClickPipes 提供世界级的 Kafka 支持是显而易见的选择。

![choose_datasource.png](https://clickhouse.com/uploads/choose_datasource_70485c8655.png)

为了这件事，我们与 Confluent 的朋友们通过 Connect with Confluent（CwC）计划紧密合作。作为领先的企业级 Kafka 提供方，Confluent 提供完全托管的云环境，用户可以在其中部署和运维 Kafka 集群、Kafka Connect connector 等等。

今年早些时候我们宣布了官方 [clickhouse-kafka-connect](https://clickhouse.com/blog/kafka-connect-connector-clickhouse-with-exactly-once) sink 的可用性，并演示了如何通过[自定义连接器特性](https://clickhouse.com/blog/real-time-event-streaming-with-kafka-connect-confluent-cloud-clickhouse)在 Confluent Cloud 中使用它。有了 ClickPipes，我们实际上把这条集成路径又推进了一步，提供了一个原生的「零配置」体验来打通 ClickHouse 与 Confluent Cloud。

## 为什么还要另一个摄取方案？

从实时分析应用中提取的有价值洞察，往往取决于输入数据是否新鲜、质量是否够好。用户花相当多时间和精力去构建、维护一套复杂的摄取层，这并不罕见。这个关键组件会很快变得复杂，并且会决定整条数据链路的价值。

用 ClickHouse 时，用户可以依靠[繁荣的集成生态](https://clickhouse.com/docs/en/integrations)来完成这件事。但把时间花在把数据从 A 点搬到 B 点上，意味着留给用例本身、留给从数据中提取价值的时间就更少了。

有了 ClickPipes，我们把这份复杂度抽象掉了，提供一个开箱即用的数据摄取体验。用 ClickPipes 配置一条持续摄取作业不到一分钟。

![clickpipes_1mn.gif](https://clickhouse.com/uploads/clickpipes_1mn_88c2bc30a1.gif)

> 💡 **译注**：为什么「少一分钟」这件事值得单独发一篇公告？因为摄取层的成本从来不只是配置时间，而是配置完之后你要一直负责它——broker 换了、schema 改了、消费位点卡住了、吞吐上不去，这些都要有人处理。把摄取做成云服务的原生能力，实质是把「运维一个组件」换成「订阅一项能力」：配置动作被压到一分钟只是表象，真正的变化是这套管道随服务一起被托管，故障与扩缩容不再由用户承担。这也是原文反复强调「turnkey」「zero setup」而不是「更快」的原因。

ClickPipes 的主要优势是：

* **简单直观的数据接入**：配置一条新的摄取管道只需几步。选择数据源与格式、调整好 schema，然后让管道自己跑起来。
* **为持续摄取而构建**：ClickPipes 替你管理持续摄取管道，你不必操心。配好管道，剩下的交给我们。
* **为速度与规模设计**：ClickPipes 提供你需要的可扩展性来处理不断增长的数据量，让你的系统能轻松应对未来需求。
* **释放实时分析能力**：ClickPipes 建立在我们对实时数据管理系统的深厚经验之上，它处理实时摄取的复杂性，以达到最优性能。

## 除了 Confluent Cloud 与 Apache Kafka，接下来还有什么？

（发布时）ClickPipes [支持](https://clickhouse.com/docs/en/integrations/clickpipes#supported-data-sources) Confluent Cloud 与 Apache Kafka。我们会很快扩充受支持的数据源与系统列表，把 ClickPipes 变成一个 ClickHouse Cloud 的完整连接平台。

在 Kafka 之后，我们决定把精力放在支持其他类型的流式技术上，比如云原生的事件源（Amazon Kinesis、Google Pub/Sub、Azure Event Hub）。我们也很想知道社区希望接下来看到什么，所以请随时通过我们的[联系表单](https://clickhouse.com/company/contact)告诉我们。从被监控的对象存储到 Change-Data-Capture 场景，我们都乐意去探索。

## 我怎样才能用上 ClickPipes？

ClickPipes Beta 已经以私有预览的形式提供。你可以填写[这个表单](https://clickhouse.com/cloud/clickpipes#joinwaitlist)加入等待名单，一旦有可测试的名额，我们会主动联系你。这个私有预览阶段对我们验证平台的可靠性与生产就绪度至关重要。

在这个阶段之后，我们会于今年晚些时候在 ClickHouse Cloud 中让 ClickPipes 正式可用（GA）。

你可以在下面这些页面找到更多信息：

* [ClickPipes 网站](https://clickhouse.com/cloud/clickpipes)
* [视频演示](https://www.youtube.com/watch?v=rSUHqyqdRuk)
* [文档](https://clickhouse.com/docs/en/integrations/clickpipes)

---

## 总结

- **这次发布解决的是运维负担，而非功能缺失**：Kafka 到 ClickHouse 的链路此前已经能用 `clickhouse-kafka-connect` 搭起来，ClickPipes 改变的是「谁来运维这条管道」。
- **状态要说清**：发布时是 private preview、需要 waitlist，官方口径是当年晚些时候 GA；把它当生产方案引入之前，这个阶段标签要一并考虑。
- **首批数据源只有两种**：Confluent Cloud 与 Apache Kafka，其他流式系统（Kinesis、Pub/Sub、Event Hub）当时只是路线图。
- **与 Confluent 的合作是这条路径的关键**：CwC 计划让 Confluent Cloud 上的用户能用原生方式接入，而不必自己部署连接器。
- **「不到一分钟」只覆盖初始配置**：schema 调优、数据质量、吞吐与消费延迟仍需自己关注，把它当「配完就不用管」容易出问题。
