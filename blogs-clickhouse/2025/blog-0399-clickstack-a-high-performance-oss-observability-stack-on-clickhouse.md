# ClickStack：构建在 ClickHouse 之上的高性能开源可观测性栈

> 原文标题：ClickStack: A High-Performance OSS Observability Stack on ClickHouse
> 原文链接：https://clickhouse.com/blog/clickstack-a-high-performance-oss-observability-stack-on-clickhouse
> 发布日期：2025-05-28
> 原文作者：Mike Shi

---

## 核心要点

- ClickHouse 正式发布 **ClickStack**：一套基于 ClickHouse、由 HyperDX 提供 UI 的完整开源可观测性栈，开箱覆盖 logs、metrics、traces 与 session replay。
- 栈内自带一个「有主见」的 OpenTelemetry collector 作为唯一入口，默认 schema 针对宽事件（wide events）设计，无需用户自行设计表结构。
- 定位是补齐 ClickHouse 在可观测性上缺失的那一层：此前用户要么用通用可视化工具，要么自建，导致要么写长 SQL、要么用不上 ClickHouse 的性能。
- ClickHouse 自家内部日志系统已存放超过 **43 PB** 的 OpenTelemetry 数据，替代 Datadog 后成本下降 **200 倍以上**，节省数百万美元。
- 栈是 **OpenTelemetry-native 但不 OpenTelemetry-exclusive**：schema 开放，HyperDX 可以接用户已有的数据管道与表结构；各层可独立横向扩展。

## 导读

这篇是 ClickStack 的发布公告，回答的问题是「ClickHouse 用了这么多年做可观测性后端，为什么现在才自己做前端」。作者的论证线索很清楚：可观测性本质是数据问题，宽事件模型能消除 logs/metrics/traces 三支柱割裂，而此前只有 Netflix、eBay 这种量级的团队才养得起自建的采集链路、schema 和 UI。ClickStack 的思路是把这三件事打包：collector + 默认 schema + 为 ClickHouse 而生的 UI，并保留直接用 SQL 的出口。读完能明白它和「在 Grafana 里接一个 ClickHouse 数据源」到底差在哪，以及各层如何独立扩容。

---

## 宣布 ClickStack

今天我们很高兴发布 [ClickStack](https://clickhouse.com/o11y)，一套基于 ClickHouse 构建的全新[开源可观测性方案](https://clickhouse.com/engineering-resources/best-open-source-observability-solutions)。ClickStack 为 logs、metrics、traces 和 session replay 提供完整、开箱即用的体验——底层是 ClickHouse 的性能与效率，但产品形态是一整套完整的可观测性栈：开放、易得、人人可用。

想开始用 ClickStack，先看文档里的[快速上手](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started)指南。

![HyperDX 落地页](https://clickhouse.com/uploads/hyperdx_landing_c7bdd6582c.png)

多年来，Netflix、eBay 这类规模化工程团队一直把 ClickHouse 当作可观测性的首选数据库。它的列式设计、压缩能力与高吞吐向量化查询引擎，使其非常适合存储宽事件——那种上下文丰富、高基数、把 logs/metrics/traces 统一在一条记录里的数据。这种现代可观测性思路（有人称之为「Observability 2.0」）摆脱了传统「三支柱」模型，也消除了拼接割裂的遥测数据源所带来的复杂性。

在此之前，这种模型的全部好处基本只有那些有余力在 ClickHouse 之上自建可观测性体验的团队才享受得到。其他人呢？他们要么用通用可视化工具，要么用以 ClickHouse 为底座的第三方商业平台。这些工具虽然给 ClickHouse 提供了基础界面，但做日常可观测性工作时往往需要手写长 SQL，也没能充分利用 ClickHouse 的性能与开放架构。

从今天起，这种情况改变了。随着 ClickStack 发布——由 HyperDX 驱动——我们把这个门槛拉平了。这套完全开源的栈包含开箱即用的 OpenTelemetry collector、为宽事件设计的 UI、自然语言查询、session replay、告警等等。

而这一切都跑在同一个高性能、高压缩的 ClickHouse 引擎上——可观测性领域最大的几个名字信任的正是它。

**今天就试试 ClickStack**

上手全球最快、最易扩展的开源可观测性栈，只需要一条命令。

[开始使用](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started?loc=blog-o11y-global-cta&utm_source=clickhouse&utm_medium=web&utm_campaign=blog)

在此之前，团队往往被迫在[昂贵的闭源 SaaS 产品](https://clickhouse.com/resources/engineering/new-relic-alternatives)与自己拼装开源方案之间二选一，这也是评估 [OpenTelemetry 兼容平台](https://clickhouse.com/engineering-resources/top-opentelemetry-compatible-platforms/)时的常见难题。搜索引擎能提供快速灵活的查询，但在规模化运维并达成快速聚合性能上很吃力。指标存储的聚合性能更好，但要求僵化的预聚合，且缺乏深度检索能力。两种方案都处理不好高基数数据，把它们拼在一起只增加复杂度、没解决核心问题——这也是[搞定 Kubernetes 可观测性](https://clickhouse.com/resources/engineering/mastering-kubernetes-observability-guide)时常见的瓶颈。

用 ClickStack，你不必二选一——在高基数宽事件数据上同时获得快速检索与快速聚合。规模化。开源。而且现在，人人可用。

[观看发布视频](https://www.youtube.com/embed/qb87h5ScI5k)

## ClickHouse 面向可观测性的演进

![ClickStack 时间线](https://clickhouse.com/uploads/clickstack_timeline_c2f60d65eb.png)

### 不过是另一个数据问题

ClickHouse 的早期使用者认识到了一个根本事实：[可观测性是个数据问题](https://clickhouse.com/resources/engineering/what-is-observability)。你选的数据库决定了可观测性平台的成本、规模与能力上限——所以在自建或创办可观测性公司时，选对[时序数据库](https://clickhouse.com/resources/engineering/what-is-time-series-database)往往是最重要的架构决策。

这正是 ClickHouse 多年来一直处在可观测性栈核心的原因。从 [Netflix](https://www.youtube.com/watch?v=HRh5setqGCU)、[eBay](https://clickhouse.com/videos/monitorama-pdx-2024-distributed-tracing-all-the-warning-signs-were-out-there) 这样的行业巨头，到 Sentry、Dash0 这样的可观测性创业公司，ClickHouse 在超大规模上支撑着 logs、metrics 与 traces。它的列式存储、激进压缩与向量化执行引擎大幅降低成本，并带来工程师排查线上系统所需的亚秒级查询——不必再等慢工具。

**开始使用 ClickStack**

准备好探索全球最快、最易扩展的开源可观测性栈了吗？几秒钟就能在本地跑起来。

[开始探索](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started?loc=blog-o11y-global-cta&utm_source=clickhouse&utm_medium=web&utm_campaign=blog)


### 你需要的只是宽事件……再加一个列式存储

在此前的文章[《基于 SQL 的可观测性现状》](https://clickhouse.com/blog/the-state-of-sql-based-observability)以及随后的[跟进文章](https://clickhouse.com/blog/evolution-of-sql-based-observability-with-clickhouse)里，我们深入探讨过这一趋势——虽然当时没给它起名字，但它与今天的 Observability 2.0 运动完全一致：一个[围绕宽事件](https://isburmistrov.substack.com/p/all-you-need-is-wide-events-not-metrics)而不是支柱构建的统一模型。太长时间以来，团队为 logs、metrics、traces 分别用独立的存储，导致碎片化、手工关联和不必要的复杂度。宽事件把所有可观测性信号收敛进一个可查询的结构，从而消除这些割裂。

一条宽事件在单条记录里承载完整的应用上下文——用户、服务、HTTP 路径、状态码、缓存命中结果等等。这种统一结构是消除割裂、并在高基数数据上实现快速检索与聚合的关键——前提是你有一个能高效压缩和存储它的存储引擎！

搜索引擎这类 No-SQL 方案接受了这种结构，却缺乏兑现承诺所需的聚合性能——擅长检索、「在星系里找针」，但要跨大范围聚合就不行了。ClickHouse 解决这个问题的秘诀没变：列式存储、丰富的编解码器库做深度压缩，以及为分析型负载优化的大规模并行引擎。

### 资源高效且可扩展

在 ClickHouse Cloud 里我们走得更远，拥抱对象存储来实现存算分离——如果你要把可观测性扩到 PB 级乃至更大、并且需要弹性伸缩，这是必需的。为了支撑更高要求的场景，我们还引入了计算与计算分离（compute-compute separation），让用户能把计算资源专供特定负载，同时读取同一份数据，例如写入与查询各用一套计算。

随着可观测性需求变复杂，我们意识到对半结构化事件的原生 JSON 支持已是必备能力。ClickHouse 随之演进，为半结构化数据加入一等支持，同时保留列式处理的好处。数据到达时列会被自动创建，类型提升与列增长也由 ClickHouse 自动管理。这就是可观测性需要的 schema-on-write，同时具备现代分析引擎应有的性能、压缩与灵活性。

> 💡 **译注**：为什么「自动建列」这件事在可观测性里这么重要？宽事件的属性是长尾且不断新增的——今天多一个 `http.route`，明天多一个 `deployment.id`。如果用传统的关系表，每条新属性都要走一次 DDL，运维上根本跟不上；如果退化成把属性塞进一个 Map，那么查询时就无法只读需要的子列，压缩率和扫描量都会崩。原生 JSON 类型在这里的意义正是兼得两者：写入端自由加字段，查询端仍能按子列裁剪、按子列压缩。

### OpenTelemetry 的崛起

这一演进正好与 OpenTelemetry（OTel）的崛起同期发生，后者如今已是跨 logs、metrics、traces 采集遥测数据的事实标准。我们开始正式支持并参与贡献 **OpenTelemetry Exporter for ClickHouse。**

OpenTelemetry 对整个生态是一大解锁。它提供了标准化、厂商中立的方式来采集和导出可观测性数据，而 Collector 可以配置成用我们现在参与维护的 exporter 把数据直接送进 ClickHouse。我们与社区紧密合作，确保这个 exporter 足够健壮、可扩展，并与 ClickHouse 的核心原则一致。

我们早期攻克的最难问题之一是 schema 设计。可观测性[没有放之四海皆准的 schema](https://clickhouse.com/blog/clickhouse-and-open-telemtry)，每个团队的查询模式、保留需求和微服务架构都不同。所以 exporter 为 logs、metrics、traces 各带了默认 schema，对大多数用户够用，但我们鼓励团队按自己的负载去定制。

### 既有的 ClickHouse 可观测性方案缺了什么？

但很快我们就明白，光有一个好数据库、好 schema 和健壮的采集写入手段是不够的。工程师需要开箱即用的写入、可视化、告警，以及一个贴合自己工作流的 UI。在此之前，这意味着采集靠 OpenTelemetry、看板靠 Grafana。

这样其实也够用——连我们[自己的可观测性团队都把 Datadog 换掉](https://clickhouse.com/blog/building-a-logging-platform-with-clickhouse-and-saving-millions-over-datadog)了，改成基于 ClickHouse 的栈，省下数百万美元，实现了超过 [200 倍的成本下降](/resources/engineering/observability-cost-optimization-playbook)。今天，我们的内部日志系统存放了超过 43 PB 的 OpenTelemetry 数据，schema 和主键都是专门针对这个量级调过的。它证明了这套方案在性能与成本上的优势——但我们知道体验可以更简单。

我们想要一个更有主见的东西，一条让用户更容易上手的路径。而最重要的是：一个为 ClickHouse 而生的 UI。不只是一般的 UI，而是懂得如何构造高效查询、能把宽事件里的模式呈现出来、并交付出色用户体验、同时又不掩藏数据库本身能力的 UI。

最后，我们相信基于 SQL 的可观测性在巩固宽事件模型上起了重要作用，但我们也知道必须迁就用户已有的习惯。ELK 这类搜索引擎之所以成功，是因为它们提供了直观的东西：一种查询日志的自然语言。我们希望用户也能有这种体验，但背后由 ClickHouse 驱动。

## 欢迎 HyperDX

就在这时我们找到了 **HyperDX**——一个专为 ClickHouse 构建的开源可观测性层。HyperDX 在 2024 年末把 v2 UI 开源后，我们在内部做了测试，很快意识到这就是缺的那块拼图。部署过程顺畅，开发者体验出色，我们知道自己的用户也值得同样的东西。

HyperDX 带来了我们想要的一切：

* **基于标准的数据采集**：HyperDX 从第一天就拥抱 OpenTelemetry，与我们在 ClickHouse OpenTelemetry exporter 上的投入完全契合。
* **开源优先**：我们相信强大的可观测性工具应该人人可用，HyperDX 也持同样的理念。它的云原生设计带来了简单、低成本的运维体验。

除了符合标准，HyperDX 还是「带着 ClickHouse 意识」构建的。这个团队认真对待查询优化，所以用户不必操心。UI 与引擎紧密耦合，确保在毫秒必争的场景——尤其是故障排查时——依然快速可靠。

再配上内置的 OpenTelemetry collector 入口，以及为 HyperDX UI 优化的 schema，ClickStack 把写入、存储与可视化整合成统一的体验。默认 schema 按「开箱即用」设计，用户不必想它——除非想针对自己的需求做定制。

![ClickStack 简图](https://clickhouse.com/uploads/clickstack_simple_6ae8ee85d0.png)

ClickStack 的简洁性意味着每一层都能独立扩展。需要更高的写入吞吐？加更多 OpenTelemetry collector 网关。需要更多查询或存储容量？直接扩 ClickHouse。这种模块化设计让栈能随数据和团队一起成长——不必推倒重来。

{{< figure src="/images/posts/clickhouse/blog-0399-clickstack-a-high-performance-oss-observability-stack-on-clickhouse/01-flow.svg" caption="ClickStack 的三层结构：数据只经 OpenTelemetry collector 进入 ClickHouse，HyperDX UI 通过 SQL 查询；三层各自独立扩展。" >}}

收购 HyperDX 之后，我们专注于简化产品并增强灵活性。你可以用默认 schema 获得开箱即用的体验，也可以带自己的 schema 按需定制。就像 ClickHouse 本身一样，我们清楚从来没有「一刀切」，灵活性才是扩展的关键。

![ClickStack 演示](https://clickhouse.com/uploads/simple_clickstack_3546eb282e.gif)

与此同时，我们没忘掉自己的 SQL 根基。SQL 仍是数据的通用语言，对许多 ClickHouse 老手来说，它依旧是最具表达力、最高效的探索方式。所以 HyperDX UI 支持原生 SQL 查询，让高级用户直接访问引擎，不打折扣。

![ClickStack 演示](https://clickhouse.com/uploads/clickstack_sql_1eb4e0e9a2.gif)

我们还加了新功能，让排查和探索更容易。一个例子是 event deltas，它帮助用户快速定位异常与性能回归。UI 通过对某个属性的不同取值进行采样，把性能差异与偏差呈现出来，让人更容易理解「变了什么」以及「为什么变」。

![ClickStack 演示](https://clickhouse.com/uploads/event_deltas_6e27437203.gif)

也许最重要的是，这套栈现在更简单了。随着 OpenTelemetry 成为事实上的通用标准，所有数据都通过 OTel collector 进入。默认配置使用一套为快速上手而设计的、有主见的 schema，但用户可以按需修改或扩展。这套栈是 **OpenTelemetry-native** 的，但不是 **OpenTelemetry-exclusive**——得益于开放的 schema，HyperDX 同样能对接你已有的数据管道和表结构。

## 结论与展望

ClickStack 代表着 ClickHouse 在可观测性生态上持续加码的下一步：交付一套直观、有主见、由开源与开放标准驱动的全栈体验。把 ClickHouse 的高性能列式引擎、OpenTelemetry 的埋点标准，以及 HyperDX 专门打造的 UI 整合成一个连贯方案，我们终于让现代可观测性思路变得人人可达。

我们对开源的承诺确保 ClickStack 始终对所有人开放——从单服务部署到多 PB 级系统。我们会继续投入核心数据库以支撑高性能可观测性，同时继续投入与 Grafana 等成熟工具的集成，确保与既有可观测性栈无缝互通。

有了 ClickStack，我们提供的不只是又一个工具——而是一个统一的基础：所有遥测信号汇聚到同一个高性能列式数据库，开箱即有自然语言查询、session replay 和告警能力。

想开始用 ClickStack，先看文档里的[快速上手](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started)指南。

---

## 总结

- **ClickStack 补的是「最后一公里」**：ClickHouse 做可观测性后端已被 Netflix、eBay、Sentry 验证多年，缺的是采集入口、默认 schema 和贴合工作流的 UI，这三件事由 collector + HyperDX + 开放 schema 一起填上。
- **宽事件模型是整套设计的地基**：单条记录承载完整上下文，才能在一条 `SELECT` 里同时做检索与聚合；代价是必须靠列存 + 深度压缩 + 原生 JSON 才能扛住高基数。
- **各层独立扩展**：写入吃紧加 collector 网关，查询/存储吃紧扩 ClickHouse，Cloud 上还能用计算与计算分离为写入和查询各配计算资源。
- **不自缚于 OTel**：默认 schema 好用但不是唯一选择，开放 schema 让已有管道可以接入；SQL 也保留为原生能力，高级用户不必被 UI 挡住。
- **成本数字值得记住**：内部 43 PB 级日志系统、替换 Datadog 后 200 倍以上的成本下降——这是「可观测性是数据问题」最直接的证据。
