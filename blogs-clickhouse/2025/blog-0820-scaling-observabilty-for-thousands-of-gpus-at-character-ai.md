# Character.AI 的可观测性扩容：数千张 GPU、10 倍日志量、成本腰斩

> 原文标题：Scaling observability at Character.AI: thousands of GPUs, 10x logs, and 50% lower cost with ClickStack
> 原文链接：https://clickhouse.com/blog/scaling-observabilty-for-thousands-of-gpus-at-character-ai
> 发布日期：2025-08-22
> 原文作者：ClickHouse

---

## 核心要点

- Character.AI 每月产生 **450 PB** 原始日志（未采样约 300 万亿行），跑在数千张 GPU、多个云厂商的多个 Kubernetes 集群上，峰值数千 QPS、100 万并发连接。
- 采样策略是关键决策：error/warning 全量保留，backbone 服务的 info 日志按 **1/10000** 采样，其它服务 info 按 **1%** 采样——最终仍有约 **500 亿条/月**。
- 迁移后摄取的数据量是原来的 **10 倍**，总成本却下降 **50%**；按列压缩比 **4x–15x**（部分列 10x–20x，极端到 50x），三到四个月的压缩+采样日志约 **150 TB** 全量留存。
- 架构刻意保持简单：每节点一个 OTel Collector DaemonSet 直读容器日志，**不引入自定义摄取层、不加 sidecar**，靠 `asynchronous inserts` + batch size 调优压写放大，再交给 ClickHouse Cloud auto-scaling。
- 性能提升是量级上的：查最近 10 分钟从 1–2 分钟降到「眨眼的功夫」，查 15 天前的日志从不可行降到 1 分钟内。
- 踩过的最大坑是 **OTel Collector 配置**本身——忘记批处理、摄取未采样日志都曾直接引发故障、被迫重置管线；作者认为这是 OpenTelemetry 该改进的地方，也认可 ClickStack 提供的 opinionated 发行版。

## 导读

这是一篇客户访谈：Character.AI 的第一位 SRE Mustafa Yildirim 讲他如何把一份散落在多个厂商、查一次要几分钟的日志体系，收敛成一套基于 ClickHouse Cloud + ClickStack 的中心化平台。文章真正有价值的部分不是「ClickHouse 很快」，而是三组具体决策：**采样怎么定**（为什么 info 日志按万分之一采、debug 日志为什么根本不该进生产）、**架构为什么刻意做薄**（agent 直连、不加网关层、不加 sidecar）、**schema 怎么调**（主键对齐查询模式、物化视图抽 JSON 字段、skip index 有加有减）。他也讲了未走完的路：网关层、原生 JSON 类型、以及等 PromQL 支持到位后再统一指标。

---

Character.AI 运行着数千张 GPU。这些 GPU 支撑着每天数十亿的活跃用户秒数，以及由数百万月活用户使用的数百万个 AI 角色。这样的规模每月产生超过 450 PB 的日志数据——这些数据对监控服务的性能与可靠性至关重要。

我们采访了 Mustafa Yildirim，Character.AI 的第一位站点可靠性工程师（SRE），了解团队如何从零散破碎的日志方案，迁移到一套建立在 ClickHouse 与 ClickStack 之上的中心化可观测性平台，以监控数千张 GPU 和每月 450 PB 的日志。
Character.AI 需要的是速度、规模和简单性。我们覆盖了架构决策、schema 与摄取优化，以及那些帮助 Mustafa 为全球增长最快的 AI 公司之一交付大规模可靠可观测性的实战经验。

效果立竿见影：日志检索时间从分钟级降到秒级，所有团队之间的可见性都提升了，而成本砍掉一半——即便日志量涨了 10 倍。

## 构建可扩展的基础设施

Mustafa 在 2024 年加入 Character.AI 时，公司已经在以惊人的规模运营。当时没有专门的可观测性栈，Mustafa 的任务很明确：建一套能跟上公司创新节奏的基础设施。

> 「我加入 Character.AI 时，他们已经建好了出色的、可扩展的基础设施，前方有一条清晰的路径可以搭建可观测性栈。」

Mustafa 有很好的基础可以依托，但没有专门的可观测性栈。在 8–9 个月里他是唯一的 SRE，不只负责推理基础设施，还负责移动端和 Web，因此他需要一套简单且成本可控的可观测性方案。

## 走进 Character.AI 的基础设施

Character.AI 运行着当今生产环境中最苛刻的 AI 平台之一——每秒处理数千次查询、100 万并发连接，背后是横跨多个云厂商、多个 Kubernetes 集群的数千张 GPU。可观测性是提供可运营服务的基础，而由于跨多个云厂商、多个区域，它也很有挑战性。

Mustafa Yildirim 加入时，继承的是一套令人印象深刻但支离破碎的基础设施。日志分散在多个厂商之间，导致调试困难、查询缓慢、成本不可预测。

日志来自非常广泛的来源：后端微服务、移动端与 Web 应用，以及推理基础设施。Backbone 服务产生了约 60% 的日志和巨量数据——不采样、保持原始的话，单它一个月就产生约 300 万亿行日志、450 PB 原始文本！其余日志数据来自其它微服务。

用一个很小的团队管理这套系统，简单性和可扩展性至关重要。Mustafa 很早就决定日志必须被智能采样——error 和 warning 全量存储，但 backbone 服务的 info 级别日志按 **万分之一** 采样。其它服务的 info 级别日志按 **1%** 采样。即便如此，每月仍会产生约 500 亿条日志记录。

Mustafa 在这件事上的理念很明确：在生产环境保留 debug 日志很少是合理的。如果你需要 debug 日志才能解决问题，那这个问题很可能需要在 staging 环境做更深入的排查。相反，error 日志应该提供足够的信号，用来识别、隔离问题，并在开启了完整日志级别的 staging 环境里复现它。

> 「在我们这个规模上还发 debug 日志，那是疯了。」

得益于这个经过深思熟虑的设计决策，尽管管理的是当今生产 AI 系统中数得着的规模，Mustafa 的团队依然保证了中心化日志的成本可控。

> 💡 **译注**：为什么把 info 日志压到万分之一，反而比「全量存但只留 7 天」更划算？因为日志的成本结构不是线性的：存储可以靠压缩和 S3 摊薄，但**摄取**（解析、建索引、写 part、merge）和**查询**（扫描的数据量）直接随行数增长。采样砍掉的是行数，也就是同时砍掉了摄取和查询两侧的开销；而缩短保留期只砍存储这一项，还把排查窗口一起砍没了。这里的取舍逻辑是：error/warning 保留全量以保证「发现与定位」，info 只留统计意义上的样本以保证「趋势与基线」，debug 干脆不进生产——真正需要 debug 时，去 staging 复现。

## 在 Character.AI 引入 ClickStack

Mustafa 此前在 Zoom 已经亲眼见过 ClickHouse 的性能——在那里他管理着每天 1 PB 指标的摄取——所以他立刻开始寻找一套 ClickHouse 驱动的可观测性栈，并确信 ClickHouse 能应对一个在数千 QPS 下运行的 AI 平台的可观测性挑战。

ClickHouse 在 Character.AI 本来就被用于其它实时分析负载。基于这段正面经验，整个组织立刻支持至少先探索一个基于 ClickHouse 的平台。

但有个问题：ClickHouse 缺少一个易用的界面。而对一个两人的 SRE 团队来说，从零自建也不现实。ClickHouse 的 Grafana 插件虽然提供了强大的看板能力，却没有提供 Character.AI 所需要的原生日志探索能力。

当 ClickHouse 宣布收购 HyperDX 时，一切立刻对上了。Mustafa 开始测试 ClickStack 和 ClickHouse Cloud，很快就证明了它在生产中的价值。

过去破碎而缓慢的东西，现在有望变得统一而实时，指向一个可观测性中心化、快速、为规模而生的未来。

> 「一听说 HyperDX 被收购，我就下载了开源版本，开始用 ClickHouse Cloud 测试。立刻就对上了。」

> **上手 ClickStack**
> 几秒钟就能体验世界上最快、最可扩展的开源可观测性栈。
> [立即试用](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started?loc=blog-o11y-global-cta&utm_source=clickhouse&utm_medium=web&utm_campaign=blog)

他发现的变化是颠覆性的：ClickHouse 熟悉的性能与效率，配上现代 UI、丰富的查询能力和极快的检索性能。以前要几分钟的查询，现在几秒甚至更短就返回。自然语言搜索让快速获得洞察变得很容易。

> 「以前查最近 10 分钟要 1–2 分钟。用 ClickStack，就是看我眨眼有多快。性能是真的。当你在故障期间深挖日志时，每一秒都重要。」

ClickStack 与 ClickHouse Cloud 的组合给了 Mustafa 他正好需要的东西：一套开箱即用的可观测性栈，性能可预期、成本低、功能强大，而且不需要重新发明轮子。

> 「我第一次把 POC 展示给团队时，他们惊呆了。搜索 15 天前的日志不到一分钟就完成了。他们简直不敢相信。」

## 演进中的可观测性：转向 ClickStack 与 ClickHouse Cloud

POC 成功之后，Character.AI 只用几周就带着 ClickStack 上了生产。虽然 Mustafa 起初探索过自托管 ClickHouse，但 ClickHouse Cloud 提供了无可匹敌的性价比、无缝的 auto-scaling，以及通过 S3 实现的廉价长期保留。

> 「建个 DB、分享凭证，两分钟你就有日志了——这很了不起。」

Character.AI 选择 ClickHouse Cloud 来摄取更多数据并降低成本。这个平台现在摄取的数据量是原来的 **10 倍**——每月产生 450 PB 数据——而支出仍比此前少 **50%**。得益于 ClickHouse 每列 4 倍到 15 倍的压缩率，Character.AI 可以存下三到四个月的压缩并采样后的日志，总量超过 150 TB，并全量保留。

## 走向生产：schema 调优与摄取优化

虽然把日志灌进 ClickStack 很直接，但要扩到每天数十亿条日志，就需要多做一些规划。

从一开始，Mustafa 就强调简单和高效。团队把 OpenTelemetry Collector 作为 DaemonSet 部署在每个 Kubernetes 节点上，直接读取容器日志。这避免了对应用日志配置做侵入式改动，也不需要改任何代码就能无缝摄取。

{{< figure src="/images/posts/clickhouse/blog-0820-scaling-observabilty-for-thousands-of-gpus-at-character-ai/01-layers.svg" caption="Character.AI 当前的三段链路：agent 层负责采集与过滤，写入侧靠批量与 auto-scaling 扛住峰值，查询侧用 ClickStack 直接读 ClickHouse——刻意不设中间网关层。" >}}

但要从数千个 collector 大规模摄取日志，也暴露出新挑战。每个应用都直接往 ClickHouse 推，这意味着必须针对高吞吐摄取做优化。批处理变得必不可少。通过开启[异步插入](https://clickhouse.com/docs/optimize/asynchronous-inserts)并调优 batch size，他们在保持低摄取延迟的同时把写放大压到了最小。

> 「我们不需要复杂的基础设施。我们就是用 OTel collector 直接把日志发过去。」

ClickHouse Cloud 的[auto-scaling](https://clickhouse.com/docs/manage/scaling) 也被证明至关重要。Mustafa 一开始从最小的实例起步，根据流量模式逐步调整 auto-scaling 阈值。如今他们的集群在设定的 min/max 边界之间自动伸缩，以应对日间的负载波动，同时尽量压低支出。

即便没有利用 ClickHouse Cloud 的计算存储分离能力（用来隔离读写），性能表现依然强劲。auto-scaling 加上快速的 S3 后端存储，以及从原始数据约 15 倍的压缩率，让他们得以保持低成本与低查询延迟。

> 「ClickHouse 达到的压缩率真的让我印象深刻。有些列给了我们 10 倍，有些 20 倍——某些情况下甚至到 50 倍。平均下来，我们看到 15–20 倍压缩！」

## 经验教训与给其他人的建议

摄取稳定之后，注意力转向 schema 和查询优化。默认 schema 虽然能用，但没有针对 Character.AI 的访问模式做优化。这导致某些查询变慢、资源效率偏低。与 ClickHouse 团队紧密合作，他们做了这些事：

* [**优化主键**](https://clickhouse.com/docs/primary-indexes)，让它对齐常见的按时间范围和按服务的查询。

* 增加[**物化视图**](https://clickhouse.com/docs/materialized-views)，把 JSON payload 里的关键字段（如 cluster_name、service_name、error_type）抽到独立的列里。

* 仔细评估并[**增加了 skip index**](https://clickhouse.com/docs/optimize/skipping-indexes)（比如 Bloom filter 或 min/max），同时也**移除没用的那些**，以降低内存开销和复杂度，比如 `ScopeAttributes` 上的索引。

* 重排列顺序并调优压缩设置，以获得更好的性能与存储效率。

总的来说，Mustafa 建议尽早在优化上下功夫，因为小的改动在规模上会带来巨大差别。

> 「哪怕很小的优化在规模上也会产生巨大影响。越早调越好。」

尽管取得了巨大成功，有一个反复出现的挑战格外突出：**OpenTelemetry collector 的配置**。把 collector 配置弄对需要时间——尤其是在采样、批处理和韧性方面。早期的错误，比如忘记批处理或者摄取了未采样的日志，曾直接引发故障、迫使他们重置管线。如今一切稳定了，但 Mustafa 说得很清楚：这是 OpenTelemetry 应该改进的地方，他也欢迎 ClickStack 现在提供的这套有明确取舍的发行版（opinionated distribution）。

## ClickStack 的关键特性

Character.AI 的基础设施非常庞大——但 ClickStack 的部署却出人意料地精简。真正打动 Mustafa 的是速度、简单性，以及若干在日常根因分析和问题定位中切实有用的功能。

Mustafa 从高性能的日志实时追踪（live tail）中获得了巨大价值，它在 4000 多台服务器上提供实时可见性。

> 「如果部署一个应用后看到新错误，我可以立刻把它们关联到某个具体版本。」

![clickstack-live-tail.gif](https://clickhouse.com/uploads/clickstack_live_tail_b00feb4c2c.gif)

ClickStack 的降噪（denoise）功能对 Character.AI 来说是个改变游戏规则的东西。在一个绝大多数日志都是重复的、且常常由稳定系统高频吐出的环境里，有意义的事件很容易被埋掉。Denoise 会自动把常见日志行折叠起来并帮助浮出离群项，让工程师能立刻发现异常行为，尤其是在发布期间。

![clickstack-denoise.gif](https://clickhouse.com/uploads/clickstack_denoise_63ebae9e69.gif)

同样，Event Patterns 功能会把常见的日志消息分组，并把它们随时间如何演变可视化出来。对 Character.AI 来说这尤其有价值——它不仅浮出异常，还提供关联事件、理解这些事件随时间如何发生所需的周边上下文，帮助 SRE 理解根因。同样因为大多数日志重复性很强，这种基于模式的视图对快速锁定真正异常之处必不可少。

![clickstack-event-deltas.gif](https://clickhouse.com/uploads/clickstack_event_deltas_36ff0281fb.gif)

最重要的是，Lucene 风格的关键词搜索，对 Character.AI 工程师排查生产系统的方式至关重要。与基于标签的系统不同——那种系统里你必须事先知道日志的结构——Lucene 支持跨所有字段的自由形式搜索。这非常适合混乱或不熟悉的故障模式。它让工程师可以贴入错误或堆栈跟踪里的一段话，立刻开始排查，而不必预先定义过滤条件或标签。

最后，虽然没那么光鲜，Mustafa 也很欣赏一些更简单的功能，比如 Saved Queries，它让常用过滤条件一次点击即可复用，加速重复性工作流；以及检查某个具体事件时查看周边上下文的能力。

> 「如果你不知道出了什么事，你就从日志或代码里粘一句话进去，按回车。」

## Character.AI 可观测性栈的下一步

往前看，Character.AI 计划进一步精简它的可观测性管线。今天，所有过滤和变换都在 agent 层完成，用的是作为 DaemonSet 部署的 OTel collector；这虽然好维护，但在规模上带来了部分不必要的开销。Mustafa 正在考虑引入一个中心化的网关层——把处理从边缘 agent 上卸下来，并在摄取进 ClickHouse 之前实现更高效的批处理与变换。

![character.ai-new-architecture.png](https://clickhouse.com/uploads/character_ai_new_architecture_c9efdf275d.png)

团队也在评估迁移到 ClickHouse 的原生 JSON 类型（现在 ClickStack 已支持），以提升 `LogAttributes` 上的查询性能。

目前 Character.AI 自己托管这套栈里的 HyperDX 组件。随着最近[宣布 HyperDX 在 ClickHouse Cloud 中可用](https://clickhouse.com/blog/announcing-clickstack-in-clickhouse-cloud)，他们希望这能进一步简化架构，并利用这种部署方式提供的集成认证能力。

最后一件事是**指标的统一**：Character.AI 希望把指标和日志放进同一个平台——解锁用于关联和告警的统一视图。这次迁移取决于 ClickStack 对原生 PromQL 的支持，后者目前正在积极开发中。

> 「你需要在同一个地方有日志、指标和追踪，这样一切才能被关联起来做真正的根因分析。对我们来说，这个地方就是 ClickHouse。」

> **今天就用 ClickStack**
> 一条命令部署世界上最快、最可扩展的开源可观测性栈。
> [开始使用](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started?loc=blog-o11y-global-cta&utm_source=clickhouse&utm_medium=web&utm_campaign=blog)

## 集中式日志与开发者赋能

Character.AI 的基础设施非常庞大，横跨数千个 Kubernetes 节点和 GPU，但他们的可观测性设置依然出奇地精简。得益于 ClickStack，他们达到了此前无法企及的可见性水平。凭借极快的性能、成本效率，以及 Event Patterns、Denoise 这类内建功能，转向集中式日志的过程很顺滑。没有自定义摄取层，没有 sidecar 开销，只有简单的 DaemonSet、优化过的 schema，以及扛下重活的 ClickHouse Cloud auto-scaling。

> 「去年我们的开发者看不到日志……现在我可以说了：我们有日志了。它们快、集中、可搜索。」

这次转变带来了真实的业务价值。开发者现在能自信地排查故障、实时关联日志、更快地解决问题。真正打动人的不只是 ClickStack 的原始性能或更低的成本——而是两者兼得，再配上以用户为中心的聪明功能，让根因分析变得毫不费力。这就是规模上的可观测性，而且没有运营负担。

---

## 总结

- **采样是这套系统里性价比最高的一个决策**。450 PB/月如果全量入库，任何方案的账单都撑不住；把 backbone 的 info 日志压到 1/10000、其余服务压到 1%，量级从 300 万亿行降到 500 亿条/月，而 error/warning 仍然全量——保留的是「用来定位和复现」的信号，丢的是「事后基本不看」的噪声。
- **debug 日志不该进生产**，这个判断值得抄。用 debug 日志排查问题，说明问题需要在开了全量日志的 staging 环境里复现；生产里留 debug 只会同时放大成本和检索噪声。
- **架构薄是刻意的，不是没想清楚**。agent 直读容器日志、直推 ClickHouse、不加 sidecar、不加网关层，换来的是「建个 DB、两分钟就有日志」的上手速度。作者也没有把这一点说成终极形态——下一步恰恰是要加网关层，因为在数千 collector 的规模上，边缘做变换的开销开始变得不划算。
- **写放大要靠批处理解决，而不是靠更大的机器**。`asynchronous inserts` 配合 batch size 调优，是在不牺牲摄取延迟的前提下压住写放大，这比单纯纵向扩容便宜得多。
- **schema 调优的收益在规模上才显现**：主键对齐「时间范围 + 服务」的查询模式、物化视图把 JSON 里的高频字段抽成独立列、skip index 有加也有减（`ScopeAttributes` 上的索引就该删）。1% 的查询加速在单机测试里看不出来，在每天数十亿行上是可观的资源差。
- **最容易出事的地方是 OTel Collector 的配置本身**，而不是 ClickHouse。忘记批处理、摄取未采样日志这两件事都直接导致过故障并迫使重置管线——这也是「opinionated distribution」存在的价值：把容易配错的地方固化下来。一句话收束：收益不是「换了个更快的数据库」，而是用采样换规模、用薄架构换运维简单、用 schema 调优换查询效率，三者叠起来才是「10 倍数据、一半成本」。
