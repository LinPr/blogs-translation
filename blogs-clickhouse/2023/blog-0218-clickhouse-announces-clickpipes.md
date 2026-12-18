# ClickHouse 发布 ClickPipes：面向 ClickHouse Cloud 的持续数据摄取服务

> 原文标题：ClickHouse Announces ClickPipes: A Continuous Data Ingestion Service for ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/clickhouse-announces-clickpipes
> 发布日期：2023-09-26
> 原文作者：Nick Peart

---

## 核心要点

- ClickPipes 正式 GA（general availability），把外部数据源直接接入 ClickHouse Cloud，用户「点几下」就能搭起持续运行的数据管道。
- 首发集成三家：Confluent Cloud、Amazon MSK 与 Apache Kafka，官方明确表示还会继续扩充连接器名单。
- 建一条 ClickPipe 的流程被压缩到 **1 分钟以内**：选数据源与格式 → 调整 schema → 建成管道。
- ClickPipes 不只是「一堆连接器」，官方把它定位为 ClickHouse Cloud **serverless 摄取体验的地基**。
- 时机背景：ClickHouse Cloud 于 2022 年 12 月作为全托管服务上线，同期货架上的还有专有的 `SharedMergeTree` 表引擎，且已同时登陆 AWS 与 Google Cloud。
- 试用政策：30 天试用期，含 **300 美元**免费额度。

## 导读

这篇是 ClickHouse 官方新闻稿，宣布 ClickPipes 从预览走向 GA。它要回答的问题是：一家已经在跑 Kafka 的公司，把流式数据灌进 ClickHouse 到底要付多少运维代价。结论是把这段活儿收进托管服务——用户只声明「从哪来、什么格式、什么 schema」，持续搬运和故障恢复由 ClickHouse Cloud 负责。文中还交代了 ClickHouse Cloud 的上线时间、`SharedMergeTree` 表引擎和双云可用性，读完全文你能看清 ClickPipes 在 ClickHouse 产品版图里的位置：它是摄取侧的入口，而不是一个新的查询引擎。

---

**旧金山——(BUSINESS WIRE)——** ClickHouse Inc. 是为[实时分析](https://clickhouse.com/resources/engineering/what-is-real-time-analytics)而设计的流行开源列式数据库的创造者，今天宣布 [ClickPipes](https://clickhouse.com/cloud/clickpipes?loc=clickpipes-press-release) 正式 GA，它把外部数据源直接连进 ClickHouse Cloud。ClickPipes 让用户只需点几下就能搭好持续数据管道，首发即提供 Confluent Cloud、Amazon MSK 与 Apache Kafka 的集成，并计划增加更多。

> 「搭建可靠的数据管道是件枯燥的活儿。通过为 ClickHouse Cloud 提供一个易用的持续摄取体验，用户现在可以专注于真正重要的事：从数据中提炼洞察。」ClickHouse, Inc. 联合创始人兼 CEO Aaron Katz 说。「除了已有的连接器，ClickPipes 还代表着 ClickHouse Cloud serverless 摄取体验的基础。这会让我们能够扩充可用连接器列表，确保我们在用户所在之处与他们相遇。」

ClickHouse Cloud 于 2022 年 12 月作为全托管云服务上线，其基础是已在 eBay、Uber、Disney 等公司生产环境使用的开源实时分析技术。作为一个独特地能每秒处理数十亿事件的数据库，它迅速被广谱客户采用，包括可观测性、流处理与营销领域的公司。如今通过推出 ClickPipes，它为这些公司——比如[使用 Apache Kafka 的那 80% 的财富 100 强](https://kafka.apache.org/powered-by)——打开了一条路，把流式数据源插入到面向实时应用与分析的最快、资源效率最高的数据库里。

ClickPipes 的关键特性包括：

* **简单直观的管道创建**，把数据接入的复杂性抽象掉。整个流程不到一分钟：选择数据源与格式、调整 schema、建好一条 ClickPipe。
* **全托管摄取**：高可用管道持续搬运数据，不需要人工看管。
* **可扩展的基础设施**：以「ClickHouse 速度」灵活应对不断增长的数据量，系统能从容承接未来需求。

> 💡 **译注**：为什么「持续摄取」值得单独做成一个产品？因为实时分析的瓶颈通常不在查询侧，而在摄取侧的持续性工作：offset 怎么记、重启后从哪里续、schema 变了怎么办、一条消息重复消费了谁来去重、历史数据怎么补。这些东西写一遍不难，长期稳定跑却需要有人盯着。ClickPipes 把这些挪进托管服务，用户只声明意图，正是新闻稿里「把复杂性抽象掉」的实际含义。

ClickPipes 的 GA 紧随 ClickHouse Cloud 一年的业务势头与平台扩张之后。公司最近宣布了专有 [`SharedMergeTree`](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates) 表引擎的登场，提升了 ClickHouse Cloud 的性能；其全托管云产品现在同时可在 Google Cloud Platform 与 Amazon Web Services 上使用。

ClickHouse Cloud 提供 30 天试用，含 300 美元免费用量额度。要开始使用，请在[此处](https://clickhouse.cloud/signUp?loc=clickpipes-ga-press-release)注册。

**关于 ClickHouse**

ClickHouse 是全球最快、资源效率最高的在线分析列式数据库管理系统。如今它以安全、可扩展的 serverless 形态在云上提供，ClickHouse Cloud 让任何人都能毫不费力地享受高效的实时分析处理。

**媒体联系**

Nick Peart
ClickHouse 市场副总裁
+44 208 051 6775
[nick.peart@clickhouse.com](mailto:nick.peart@clickhouse.com)

---

## 总结

- **定位是摄取入口，不是新引擎**：ClickPipes 解决的是「数据怎么进来」，查询与存储仍由 ClickHouse Cloud 承担；官方自己也把它称作 serverless 摄取体验的基础，意味着后续连接器会持续加。
- **首发只覆盖 Kafka 生态**：Confluent Cloud、Amazon MSK、Apache Kafka 三家，本质是同一协议的三种托管形态，所以真正被覆盖的场景是「已经有 Kafka」的公司；其他数据源要等后续连接器。
- **卖点是省掉运维而不是省掉配置**：仍需用户自己选格式和调 schema，被托管掉的是 offset 跟踪、管道高可用、扩缩容和故障恢复这些持续性工作。
- **看时间线要知道它很年轻**：2023 年 9 月 GA，距 ClickHouse Cloud（2022 年 12 月）上线不到一年，所以文中的特性清单应当作「起点」而非「终点」来读。
- **原文日期口径**：新闻稿通篇为发布当日口径，未在正文标注具体日期，此处发布日期取自文章元数据。
