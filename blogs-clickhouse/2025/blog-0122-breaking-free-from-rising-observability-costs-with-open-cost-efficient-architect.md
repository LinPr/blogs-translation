# 用开放、低成本架构摆脱不断上涨的可观测性账单

> 原文标题：Breaking free from rising observability costs with open, cost-efficient architectures
> 原文链接：https://clickhouse.com/blog/breaking-free-from-rising-observability-costs-with-open-cost-efficient-architectures
> 发布日期：2025-09-18
> 原文作者：Mike Shi

---

## 核心要点

- 可观测性成本失控的根源是**计价模型**，不是数据量本身：从 Splunk 的「按摄取量计费」到 Datadog 的「按主机计费 APM/traces」，文中引用的一则报道称，某大型加密货币交易所一年在 Datadog 上花了约 **6500 万美元**。
- 为了压成本而拆出的「三大支柱专用存储」（Prometheus 存指标、Loki 存日志、Tempo 存链路）只是把账单换成了**数据孤岛**：三套引擎各自要运维、扩容、加固，靠预定义标签才能关联。
- 作者主张的技术答案是**列式存储 + 统一引擎**：高压缩、高基数聚合快、按列裁剪、Bloom filter 类索引、原生 JSON 与 wide events、完整 SQL——把可观测性当成「又一个数据问题」。
- ClickHouse 相对 Apache Pinot、Apache Druid 的差异点在**实时性**：稀疏主索引契合可观测性的访问模式，并行执行引擎 + [skip index](https://clickhouse.com/docs/optimize/skipping-indexes) + [全文索引](https://clickhouse.com/docs/engines/table-engines/mergetree-family/invertedindexes) 支撑探索式查询，存算分离让长期保留变得可负担。
- ClickHouse 的 [JSON 类型](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse) 保留 schema 与类型信息，避免了早期 schema-on-write 系统「第一个插入值决定列类型」的坑。
- 缺的最后一块是**面向可观测性的专用 UI**：自建需要专属工程团队，Grafana 又要求用户会 SQL；ClickStack 的定位就是「OTel-native 但不 OTel-exclusive」的开源界面。

## 导读

这是一篇立场鲜明的架构论证，回答的是「为什么可观测性账单会失控，以及技术上有没有出路」。作者先把二十年的工具演进铺开——grep、syslog、Splunk、ELK、Datadog、三大支柱专用存储——指出每一代都在解决上一代的问题，同时把成本模型或数据模型的新债留给下一代。然后他给出自己的药方：用统一的列式引擎把日志、指标、链路和业务数据放在一起，让压缩、高基数聚合、schema 灵活性和 SQL 表达力在同一套架构里解决，最后用 ClickStack 补上「不是每个人都是 SQL 专家」这一环。读这篇文章要有辨别力：它是 ClickHouse 员工写的厂商论述，结论指向自家产品，但其中关于计价模型、支柱模型如何制造孤岛、列式存储为什么契合可观测性负载的分析是可独立验证的，值得逐条对照自己的环境。

---

可观测性本应让团队在出问题时更有底气。可一旦系统上规模，它往往变成基础设施预算中最大的一笔开销。原本用来防故障、防入侵的保障，很快变成成本失控的源头。

团队于是被困住了：不停争论哪些数据还留得起，工作流从「解决问题」变成「管理支出」。[换平台看上去又很吓人](https://clickhouse.com/engineering-resources/best-open-source-observability-solutions)。沉没成本、专有技术、供应商锁定带来的惯性，压得人不敢动。

> 可观测性成本能膨胀到惊人的量级。据报道，[2022 年一家大型加密货币交易所](https://news.ycombinator.com/item?id=35837330)每年在 [Datadog](https://clickhouse.com/resources/engineering/datadog-alternatives/) 上要花约 6500 万美元。

但事情不必如此。我们是怎么走到这一步的？更重要的是，**怎样才能摆脱？**

## 我们怎么走到这一步——可观测性的演进

![时间轴：可观测性计价方式从 Syslog 到 ClickHouse 的演进。](https://clickhouse.com/uploads/o11y_timeline_9527a6741e.png)

最初，工具很简单。1970 年代，工程师用 grep 翻日志，纯手工。到了 1980 年代，syslog 让我们能把跨机器的日志集中起来。很基础，但有效，那时没人担心成本。

### Splunk 时代

然后是 Splunk，随之而来的是新时代。日志第一次能在大规模下被查询、实时可视化，并通过 SPL 探索——一门强大的查询语言，支持 **schema-on-read**（不必在插入前先定义表结构）。这种灵活性是变革性的，但 Splunk 也立下了一个至今仍在塑造行业的先例：**按摄取的数据量收费**。

### 开源与基于搜索的可观测性

2010 年代初，Elasticsearch 带来了开源替代。ELK 栈比 Splunk 便宜，但有代价：UX 较弱、工作流笨重、架构只为中等数据量和低基数数据设计。随着用量增长，Elasticsearch 撞上硬限制——水平扩展受 JVM 约束、依赖倒排索引、分片执行是单线程的。它在[高基数指标](https://clickhouse.com/resources/engineering/high-cardinality-slow-observability-challenge)、慢聚合、磁盘占用大、数据搬迁昂贵这些问题上很吃力，因此不适合 PB 级规模。

> Elastic 确实在计价上做过创新，较早转向了基于资源的模型。理论上它让用户能优化成本，但实践上抬高了入门门槛。团队必须理解分片分配这类内部机制，对只想「发数据、查数据」的用户来说，系统反而更难采用。

### 基于云的方案

> **上手 ClickStack**
>
> 几秒钟就能拉起世界上最快、扩展性最好的开源可观测性栈。
>
> [立即试用](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started?loc=blog-o11y-global-cta&utm_source=clickhouse&utm_medium=web&utm_campaign=blog)

与此同时，基于云的可观测性方案出现了，Datadog 成为其中最成功的。Elastic 缺少必要的抽象，Splunk 又不是为云设计的，于是 Datadog 交出了最好的用户体验。它把 Elastic 的许多架构问题抽象掉了，却造出了新问题：**规模一大就管不住的成本**。

Datadog 还引入了有争议的计价方式。除了按摄取计费，它普及了 APM 与 traces 的**按主机**模型。这迫使工程团队在「能部署多少主机、用什么实例类型」上做艰难取舍。在某些情况下，这种模型下的可观测性成本超过了运行基础设施本身的成本——这是 [Kubernetes 可观测性](https://clickhouse.com/resources/engineering/mastering-kubernetes-observability-guide)里的常见困境。

### 面向单一支柱的数据存储

![可观测性的三大支柱（日志、指标、链路）在传统架构里制造了数据孤岛。](https://clickhouse.com/uploads/logs_traces_metrics_749d9af7c9.png)

为了应对成本上涨，行业把可观测性拆开，为每种单一数据类型构建在资源和成本上专门优化的存储。

Prometheus 成为专用的指标存储，聚合效率高，但基数一爆炸就吃力。它的模型启发了 Loki（日志）和 Tempo（链路）。这些系统按设计确实更便宜，但代价是做妥协——比如削减查询能力，放弃快速检索高基数数据（例如用户 ID）的能力。

结果是权衡。数据散落在各个存储里，只能通过预定义的标签互相连接，团队得在多个看板之间来回切换、手工关联。在 Splunk 或 Datadog 里很自然的探索式工作流，因为性能太慢而变得不可能。而且，每个系统单独看或许高效，同时跑三套引擎却会叠加开销——团队必须学会分别运维、扩容、加固每一个，为每个单点方案缴一份税。我们没有解决计价问题，只是造出了新问题：**可观测性数据的孤岛**。

「日志、指标、链路是可观测性三大支柱」这个说法，是在 Splunk、Prometheus、Zipkin 这类专用存储已经存在之后才出现的。支柱模型继续把这些孤岛制度化、强化它们，鼓励更多单一用途的系统，让碎片化显得不可避免。今天，这些支柱本身就是问题的一部分。

## 我们现在的处境

今天摆在团队面前的选择很严峻，而且两条路都不可持续。一边是专有可观测性平台，承诺在一个地方覆盖一切，但代价是规模一大成本就不成立。另一边是碎片化的开源与专用工具生态，每个都为单一信号（日志、指标或链路）优化，却从不给出全貌。

这种碎片化又带来自己的问题。单点方案单独看可能更便宜，但它们导致数据孤岛，让关联变得困难。往好里说，用户只能靠 trace ID 或简单标签把事件拼起来；往坏里说，整类探索式工作流、以及现代团队依赖的高基数分析，直接变得不可能。

简言之，我们被困在「财务上不可持续的工具」和「技术上受限的工具」之间二选一。两条路都没解决可观测性的真正目标：在团队最需要的时候给他们信心和清晰度。

## 一个低成本、开放的可观测性架构应该长什么样？

![CNCF.png](https://clickhouse.com/uploads/CNCF_2c991bfa62.png)

_OpenTelemetry 是 CNCF 中活跃度第二高的项目，仅次于 Kubernetes。通过统一埋点与数据格式，它让团队只采集一次数据，然后发往[多个后端](https://clickhouse.com/engineering-resources/top-opentelemetry-compatible-platforms/)_

_图片来源：CNCF，原始出处：[cncf.io](https://www.cncf.io/blog/2023/01/11/a-look-at-the-2022-velocity-of-cncf-linux-foundation-and-top-30-open-source-projects/)_

OpenTelemetry 已经开始松动厂商锁定的钳制。通过统一埋点与数据格式，它让团队只采集一次数据就能发往多个后端，给开发者带来了专有世界里几乎不可能的迁移自由。这份灵活性把主要挑战转移到了「选哪个后端」上——因为并非所有[兼容 OpenTelemetry 的平台](https://clickhouse.com/engineering-resources/top-opentelemetry-compatible-platforms/)都能扛住随之而来的数据量和基数。由于多数厂商现在都支持 OTel，采用可以是渐进的：新服务直接用 OTel SDK，老系统逐步迁移，不必一次性推倒重来。

但并非所有用户都准备好采用 OTel。任何方案还得足够灵活，能支持所有事件格式。

如果 OTel 是地基，下一步就该问：**可观测性的完整蓝图应该长什么样？**

## 我们真正需要可观测性提供什么

![what-we-need-o11y.png](https://clickhouse.com/uploads/what_we_need_o11y_0ce0afc75c.png)

_可观测性的核心要素_

答案不是又一个专用存储，也不是又一个专有黑箱。我们需要**一个统一引擎**，让日志、指标、链路住在一起，并且能和业务数据、应用数据一起关联。

我们需要**规模下的效率与性能**。任何可用的存储都必须扛住高写入速率，同时给出**对高基数数据的快聚合**。

任何系统都应该把**对象存储**作为一等公民，以实现**可负担的长期保留**。

它应该提供**灵活的 schema 处理**：在有需要的地方支持 **schema-on-read**，同时也支持 **schema-on-write**，以便高效承载 JSON 与 wide events。

我们还需要**有表达力的查询**。SQL 仍是通用语，但对热数据来说全文搜索依然有价值，而自然语言或 DSL 式的外层（SPL、PromQL、ES|QL）能进一步降低门槛。

方案必须是 **OTel-native**，但重要的是**不 OTel-exclusive**：既支持熟悉的数据类型，也认识到 wide events 的潜力。

最后，我们需要**部署灵活性**。专有厂商证明了托管方案「简单」的价值，开源运动则证明了「可控」的重要。未来的方案必须两者都支持：给想要的人一个零运维的托管云，也给所有人一个能在本地跑起来的简单开源版本。没有这种平衡，锁定就是必然。

可观测性不该逼团队在「负担得起什么」和「需要什么」之间做取舍。正确的方案必须同时给出上面所有属性，同时让保留成本和使用成本可预测、可持续。归根结底，这是一个数据与分析问题——解法是把现代数据栈的经验拿过来用在可观测性上，而不是把可观测性当成一个注定要锁定、注定有孤岛、注定被惩罚性计价模型统治的特例。

## 为什么该选列式存储

![columnar copy.gif](https://clickhouse.com/uploads/columnar_copy_001790b5b3.gif)

_列式存储把各列分开存放在磁盘上，对列做排序，并支持 Delta 之类的编码方式。结果是高压缩和更少的 I/O。_

对可观测性来说，这个契合是天然的。列式存储提供**高压缩与存储效率**，在规模下直接削减成本。它擅长**对高基数数据的快聚合**和**选择性过滤**——只扫描需要的列，从而支撑看板与探索式工作流。它把**快速写入与高效索引**（比如 Bloom filter）结合起来，现代引擎还额外提供列级的可选**全文搜索**，在日志需要时启用。

列式数据库也已经进化到同时支持 **schema-on-read** 与 **schema-on-write**，内置了快速解析半结构化数据的函数，并原生支持 JSON 与 wide events。又因为它们内置**完整的 SQL 支持**，团队不必再学一门新的 DSL 就能写出有表达力的查询。

简言之，列式存储把可观测性重新定义成**又一个数据问题**。压缩、基数、查询速度、schema 灵活性在同一套架构里被解决，这正是前几代工具拿不出的地基。

{{< figure src="/images/posts/clickhouse/blog-0122-breaking-free-from-rising-observability-costs-with-open-cost-efficient-architect/01-compare.svg" caption="两代架构的分野：左侧三大支柱各配一个专用存储，语义强但只能靠标签关联；右侧把三种信号与业务数据放进同一个列式引擎，关联在同一次查询里完成。" >}}

> 💡 **译注**：为什么「三大支柱」这个比喻反而有害？它把**数据模型的划分**（日志是文本、指标是数字、链路是树）和**存储的划分**混为一谈。日志、指标、链路在写入时的确形状不同，但真正难的问题——「这个延迟尖峰是不是由那次发布引起的」——需要把它们放在一起查。一旦每种信号被关进独立引擎，跨信号的关联就只能靠预先设计的标签或 trace ID，而那些恰恰是你在事后调查时最缺的东西。统一引擎的代价是写入端要处理异构格式（这就是 OTel 与 JSON 类型要解决的问题），收益是事后不必再猜该去哪张表找线索。

## 为什么 ClickHouse 最合适

ClickHouse 不是唯一的列式数据库。Apache Pinot 和 Apache Druid 这类系统共享许多相同的架构优势，也都成功承载过大规模分析负载。但一落到可观测性上，ClickHouse 靠**对实时性的侧重**脱颖而出。

稀疏主索引让过滤更高效，贴合可观测性的访问模式；并行执行引擎把查询摊到大数据集上。[Skip index](https://clickhouse.com/docs/optimize/skipping-indexes) 与[全文搜索支持](https://clickhouse.com/docs/engines/table-engines/mergetree-family/invertedindexes)扩展了这些能力，支撑探索式工作流。

![Parallel Replicas-animation-01.gif](https://clickhouse.com/uploads/Parallel_Replicas_animation_01_5c34c23bfa.gif)

_ClickHouse 内的查询执行完全并行化，用满一台机器上所有可用核心_

ClickHouse 的存储架构原生支持对象存储和存算分离。结合列式压缩之后，这让**以可负担的方式长期保留大量数据**成为可能，同时又能随着需求变化独立扩展计算资源。

![compute-compute.png](https://clickhouse.com/uploads/compute_compute_2c1773ae70.png)

_存储与计算分离让长期保留变得可负担、让负载彼此隔离，并允许按需扩展计算_

ClickHouse 的 [JSON 类型也很独特](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)：它保留 schema 与类型信息，同时避开早期 schema-on-write 系统的坑——那种系统里第一个插入的值就决定了列类型。团队可以「先把 JSON 发进来」以获得快速采用，同时仍能在源头没有结构时，通过优化的字符串解析得到高效的 schema-on-read。

这些特性已经在大规模可观测性部署中得到验证。[Tesla](https://clickhouse.com/blog/how-tesla-built-quadrillion-scale-observability-platform-on-clickhouse)、[Anthropic](https://clickhouse.com/blog/how-anthropic-is-using-clickhouse-to-scale-observability-for-ai-era)、[OpenAI](https://clickhouse.com/blog/why-openai-uses-clickhouse-for-petabyte-scale-observability) 和 [Character.AI](https://clickhouse.com/blog/scaling-observabilty-for-thousands-of-gpus-at-character-ai) 等公司都依赖 ClickHouse 在 PB 级规模上分析可观测性数据，证明它有能力承载现代负载的需求。

> 「ClickHouse 在帮助我们开发和交付 Claude 4 的过程中起了关键作用。有了 ClickHouse，数据库是绿的，查询快如闪电，钱也没有在烧。ClickHouse 在帮助我们构建最先进的语言模型上已经交付了显著价值。」
>
> —— Anthropic，[案例文章](https://clickhouse.com/blog/how-anthropic-is-using-clickhouse-to-scale-observability-for-ai-era)

> 「以前查最近 10 分钟的数据要花 1–2 分钟。用 ClickStack，就看我眨眼有多快。这个性能是真的。事故期间翻日志时，每一秒都算数。」
>
> —— Character.AI，[案例文章](https://clickhouse.com/blog/scaling-observabilty-for-thousands-of-gpus-at-character-ai)

## 可观测性需要一个专用 UI

列式数据库天然适合可观测性，许多早期采用者已经意识到了。[Anthropic](https://clickhouse.com/blog/how-anthropic-is-using-clickhouse-to-scale-observability-for-ai-era)、[OpenAI](https://clickhouse.com/blog/why-openai-uses-clickhouse-for-petabyte-scale-observability) 和 [Netflix](https://clickhouse.com/videos/meetupsf_march_2025_04) 这些公司都在 ClickHouse 之上建了强大的系统，证明这个模型是成立的。但这些组织的共同点不只是选了哪个数据库——而是他们有能力投资自建 UI。这条路需要专职工程团队和可观投入，实际上只有在极端规模下才可行。

![grafana_clickhouse.png](https://clickhouse.com/uploads/grafana_clickhouse_ccda76d9e8.png)

_Grafana 仍是查询 ClickHouse 的强大工具，但要求使用者精通 SQL_

其他用户转向 Grafana，它长期是可观测性技术栈的标配。它依然是统一多源数据的强手，但同样有代价。用 Grafana 查 ClickHouse 要求用户熟悉 SQL，并且把查询优化的责任交到用户手上。对只想快速排查问题的开发者，这个门槛可能太高——**不是每个人都是可观测性专家**。

每一天，开发者都需要能用来做临时排查的工具。SQL 在深度分析上永远有价值，但它不适合「快速搜索、立即得到答案」这种直觉式工作流。

需要的是**一个面向 ClickHouse 的可观测性专用界面**。它必须对开发者友好、开放、易用，同时在需要时又能直连底层数据库。至关重要的是，它应该开源，否则只是换一种方式被锁定。

## 为什么是 ClickStack

许多公司已经认定 ClickHouse 是可观测性的正确数据库，并在其上建了平台。但多数方案引入了新问题：有些只支持 OTel，忽略了 wide events 这类灵活模型；有些是封闭的专有系统，把我们一直想逃离的孤岛又重建了一遍，阻断与业务数据的关联，也砍掉了 ClickHouse 更广泛的能力。

![hyperdx_ui.png](https://clickhouse.com/uploads/hyperdx_ui_7729b66577.png)

ClickStack 走的是另一条路。它释放 ClickHouse 的全部能力，同时避开排他与锁定的陷阱。**OTel-native 但不 OTel-exclusive**，所以 wide events 同样是一等公民。**开源**，团队可以在本地简单地跑，也可以在规模要求时上云。

在 ClickHouse Cloud 中，ClickStack 继承了数据库本身的优势：存算分离、业界领先的压缩、极低的每 TB 成本。同样重要的是，它把你所有数据聚在一处——可观测性信号、业务指标、应用分析——让你能跨它们关联而没有孤岛。

> **上手 ClickStack**
>
> 几秒钟就能拉起世界上最快、扩展性最好的开源可观测性栈。
>
> [立即试用](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started?loc=blog-o11y-global-cta&utm_source=clickhouse&utm_medium=web&utm_campaign=blog)

## 结论

过去的系统把我们带到了这里：列式数据库是可观测性的天然地基。它们提供了现代负载所需的压缩、性能和 schema 灵活性。Wide events 通过在单条记录里捕捉完整上下文，把我们带出了日志、指标、链路的旧支柱，而 ClickHouse 已经证明这些想法在超大规模下成立。此前缺的是「易得性」——一个开放、对开发者友好的界面，把列式存储的能力带给所有人，而不只是有资源自建方案的组织。

ClickStack 的目标很简单：让可观测性民主化。有了 ClickStack，任何人几条命令就能上手，不必牺牲深度、规模或开放性。这是没有孤岛、没有锁定、也没有过去那种惩罚性价签的可观测性。

---

## 总结

- **先看计价模型，再看数据量**。按摄取量计费（Splunk）和按主机计费（Datadog APM）都会让成本随系统增长而非随价值增长。评估可观测性方案时，第一步应该是把计费维度与自己的增长曲线对齐，而不是直接比单价。
- **支柱模型是组织划分，不是数据模型**。日志、指标、链路写入时形状不同，但调查时几乎总要一起看。为每种信号单独跑一套引擎，省下的是单点存储成本，付出的是关联能力、运维复杂度和探索式查询的可能性。
- **列式存储确实是可观测性的好地基**，因为它同时解决了高压缩、高基数聚合、按列裁剪和 schema 灵活性。但要清楚它擅长的是「扫描与聚合」，不是点查或强事务。
- **厂商论述需要交叉验证**。本文出自 ClickHouse 员工之手，结论指向自家产品；Pinot、Druid 同样具备列式优势，作者只用「实时性」一句话带过，没有给出基准对比。文中的成本数字（6500 万美元/年）来自 2022 年的公开报道，应视为轶事而非统计。
- **UI 是经常被忽略的最后一块**。选对数据库不等于团队能用起来——自建 UI 需要专职团队，Grafana 要求 SQL 能力。判断标准应该是「值班的初级工程师能否在事故中 30 秒内拿到答案」。
- 一句话：可观测性的成本问题本质是架构问题，解法是让压缩、基数、查询速度和 schema 灵活性在同一套引擎里成立，而不是在三种专用存储之间搬运数据。
