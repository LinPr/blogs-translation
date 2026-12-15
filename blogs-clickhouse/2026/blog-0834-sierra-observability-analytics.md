# Sierra 如何用 ClickHouse 打通可观测性与分析

> 原文标题：How Sierra uses ClickHouse to bridge observability and analytics
> 原文链接：https://clickhouse.com/blog/sierra-observability-analytics
> 发布日期：2026-05-14

---

## 核心要点

- Sierra 把原本分属两套栈的可观测性与业务分析合并到 ClickHouse 一个来源上，用同一份事件流同时支撑实时告警和产品分析。
- Sierra 采用**按结果计费**（outcome-based pricing），所以一次 HTTP 错误不只影响可用性，还直接决定这笔交易是否收费——这从商业上取消了「可观测性与分析分家」的理由。
- ClickHouse 的列式存储、向量化执行和 materialized view 让 Sierra 不再为了性能丢弃高基数维度，「不再害怕基数」。
- 告警链路是：事件写入 ClickHouse → materialized view 每分钟聚合 → ClickHouse 的 web query API 以 **Prometheus 线格式**暴露指标 → Prometheus 每分钟抓一次并负责告警评估、调度与投递。
- 下一步是自助告警：让看分析看板的客户自己点击配置业务指标告警，「可观测性与分析是同一枚硬币的两面」。

## 导读

这篇来自 ClickHouse 2025 Open House 的用户分享，讲的是 Sierra（用 AI agent 改造客户体验的平台）如何把「运维看的那套」和「业务看的那套」合成一套。作者是 Sierra 的软件工程师 Arup Malakar，他的核心论点是：分栈是过去技术限制下的妥协，不是需求本身，因为「归根到底都是数据」。文章没有停留在理念层面，而是把告警链路的具体实现（materialized view 聚合 + Prometheus 线格式）讲清楚了，对正在考虑统一可观测与产品分析的团队有直接的参考价值。

---

多年来，[可观测性](https://clickhouse.com/resources/engineering/what-is-observability)与分析各自栖居在两座独立的岛上，各有自己的工具、团队和优先级。在可观测性岛上，居民监控系统健康、配置告警、实时响应故障。隔着水的那边，分析部落构建看板、跑 A/B 测试、试图预测业务表现。

但对 [Sierra](https://sierra.ai/) 的软件工程师 Arup Malakar 来说，这道分界已经说不通了。既然一座桥就能把工程师和分析师连进同一个共享系统、共享同一种语言、共享同一个现实视角，为什么还要继续建两个遥遥相望的定居点？

「归根到底，都是数据，」Arup 说。「我们需要的只是一个访问它的方式。」

在 [ClickHouse 2025 Open House 用户大会](https://clickhouse.com/openhouse#video-Sierraai)上，Arup 分享了 Sierra——一个用 AI 构建更好客户体验的平台——如何用 ClickHouse 从单一可信来源同时支撑实时可观测性和高层分析。

## 为 AI 优先的客户体验打地基

Sierra 相信我们正站在一次重大转变的门槛上——agent 将成为品牌与其用户之间的主要界面。

「如果你看看技术随时间演进的方式，它总会带来新的体验，」Arup 说。他把它比作 1990 和 2000 年代网站的兴起，或者 2010 年代移动应用的爆发。「在这个新世界里，我们相信每家企业都会有一个用户可以交互的 agent。企业将在这里建立品牌，让客户交互更快、更简单、更高效。」

这个愿景已经在一些全球最大品牌内部成型。CLEAR 依靠 Sierra agent 帮助旅客管理会员身份、回答问题。ADT 用它们排查告警故障、解决账单问题。Sonos 部署 AI agent 来缩短一个他们称为「time to music」的关键上手指标。

[Sierra 的 Agent OS](https://sierra.ai/product/build-your-ai-agent) 是唯一同时支持无代码与编程式 agent 开发的平台。它的基础是 Agent SDK，即 Sierra 用于以代码构建 agent 的 platform as a service。它让任何开发者都能定义自己的客户旅程，也就是描述 agent 该做什么、怎么做的 workflow。Sierra 的 Agent SDK 也能无缝融入既有的软件开发生命周期，具备版本控制、发布门禁、持续集成、交付与部署、审计等能力。

Agent Studio 是 Sierra 的无代码工具。它让任何团队都能基于客户体验与运营团队现有的流程，用自然语言定义客户旅程。它由 ClickHouse 驱动，团队用它衡量 agent 表现、跑实验，并把产品里发生的事与客户对话里发生的事连起来。

「agent 非常有意思，因为每一次交互都记录了用户在哪里遇到麻烦，」Arup 解释道。「这往往能塑造一家公司如何看待自己的路线图。你能确切知道摩擦点在哪、人们想从产品得到什么。而这件事我们用 ClickHouse 来做。」

## 可观测性与分析是如何分道扬镳的

在 Sierra 正在构建的世界里，每一次用户交互都充满信号，无论这些信号是技术性的、行为性的还是业务性的。但传统上，用来捕获这些信号并据此行动的工具，被拆在两个非常不同的栈里。

一边是可观测性，为速度和系统健康而优化。SRE 和 DevOps 团队监控延迟、错误和告警。基础设施工程师管理部署、规划容量。安全与合规团队处理审计、扫描异常。

另一边是分析，关注更长期的趋势和用户行为。产品经理看功能采纳率和实验结果。数据分析师跑分群与归因报告。高管跟踪顶层 KPI、预测业务表现。

这些工作流深度相互依赖，却很少共享同一套底层系统。正如 Arup 所解释的，「分栈是一种变通，不是一项要求」——它是对 ClickHouse 这类方案出现之前那些技术限制的回应。

可观测性栈需要毫秒级查询时间和接近零的写入延迟。「我们希望查询快，因为我们要每分钟评估一次错误是否超过阈值，」他说。「而且我们要知道错误是发生在上一分钟内，而不是十分钟前。」这通常意味着限制维度、丢弃高基数字段，并且为快速告警而不是深度探索做优化。

相比之下，分析系统通常优先考虑灵活性而非速度，支持复杂 join、更丰富的上下文和长期存储。在多数公司，结果是两条不同的 pipeline、两套不同的看板、两种不同的理解「正在发生什么」的方式。

## 用 ClickHouse 架起这座桥

对 Sierra 来说，把可观测性和分析分开说不通。因为他们采用按结果计费，客户退货 API 上的一个 HTTP 错误不只影响可用性；它还影响用户的问题能否解决、以及公司能否收到钱。

「如果系统挂了、交易失败，我们会升级给人工，并且不对那笔交易收费，」Arup 解释道。「那是一个直接绑定到业务结果的系统指标。」

与其把可观测性和分析当成两座优先级相互竞争的岛，Sierra 开始把它们看作一个统一的数据问题——同一条事件流的两个视图。

ClickHouse 让这次转变成为可能。Arup 提到[列式存储](https://clickhouse.com/docs/faq/general/columnar-database)、[向量化查询执行](https://clickhouse.com/docs/development/architecture)和 [materialized view](https://clickhouse.com/docs/materialized-views)这类特性，说：「所有这些技术让我们能在规模下跑非常非常快的查询。」他还强调了 ClickHouse「惊人的实时写入」能力——借助与 [Kafka](https://clickhouse.com/docs/integrations/kafka)、[Kinesis](https://clickhouse.com/docs/integrations/clickpipes/kinesis) 和 [S3](https://clickhouse.com/docs/integrations/s3) 的集成，实时看板和告警都变得更容易。

在处理高基数数据时，这个数据库尤其有价值。传统可观测性系统常常为了保护性能而丢弃字段，而 ClickHouse 让 Sierra 在不牺牲速度的前提下保留完整上下文，并且用标准 SQL 查询这一切。

「我们不再害怕基数了，」Arup 说。「为了查询性能我们还是得整形数据，但有了 materialized view 和预聚合这些技巧，我们不担心它。我们基本上可以把所有数据放在一个地方，用它回答所有问题。」

## 开始使用 ClickStack

几秒钟就能拉起世界上最快的、最具扩展性的开源可观测性栈。

[立即试用](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started?loc=blog-o11y-global-cta&utm_source=clickhouse&utm_medium=web&utm_campaign=blog)

> 💡 **译注**：传统可观测性系统怕高基数，是因为它们多按「指标名 + 标签集」建倒排索引，每个新的标签值组合都会生成一条新的时间序列，索引本身就吃掉内存和写入带宽。列式存储的模型不一样：基数只影响单列的字典大小和压缩率，不影响「序列数量」，所以像 `user_id`、`request_id` 这种在标签模型里等于自杀的维度，在 ClickHouse 里可以照留——代价从「查询不可用」变成「压缩率下降若干倍」。

## 把查询变成实时告警

除了看板和分析，ClickHouse 还驱动着 Sierra 的实时告警。每一次用户交互，无论是语音还是聊天，都会产生一个结构化事件写入 ClickHouse。这些事件流入一张中心表，由 materialized view 负责按分钟聚合关键指标。

![Google Keep Note (9).png](https://clickhouse.com/uploads/Google_Keep_Note_9_064dfe9fd2.png)

一个跟踪客户 API 错误的 materialized view，近实时更新。

为了暴露这些指标，Sierra 使用了 ClickHouse 的 web query API，它支持 Prometheus 线格式。「我们可以把 Prometheus 指向 ClickHouse 的端点，」Arup 说，「它每分钟左右抓一次这些指标。」Prometheus 负责告警评估、调度和投递，让 Sierra 在出问题时通知客户。

正如 Arup 所解释的，当前这套设置还在演进。告警目前是手工配置的，但目标是让它们完全自助。「我们希望正在看我们分析看板的客户，能够点击并针对他们在意的业务指标配置告警，」他说。「可观测性和分析是同一枚硬币的两面。」

## 一座岛，一种语言

Sierra 正在改变企业与客户对话的方式，用会学习、会适应、会随时间变好的 AI agent 取代静态的客服流程。这次转变背后还有另一次转变：重新思考团队如何跨技术与业务领域使用数据。

对 Arup 和团队来说，长期愿景超越了基础设施本身。它关乎拆除旧的孤岛——在技术上，通过在 ClickHouse 内统一系统；在文化上，通过给团队一种共享的语言和对「什么重要」的共同理解。

「一切都只是一个事件，」他说。从系统错误和故障，到用户行为和产品洞察，全都流经同一条流。以 ClickHouse 为引擎，Sierra 可以存储这些数据、用 SQL 分析它，并用它把各个层面的表现连起来。

在 Sierra，结果已经可见。「产品经理现在用系统指标说话，」Arup 说。「平台工程师会思考基础设施变更如何影响业务表现。关键就在于数据住在一起。ClickHouse 在这上面非常出色。」

Arup 想象着一个这道分界彻底消失的未来。「如果我们不再把可观测性和分析当成两座不同的岛，而只是一个数据问题、由一个像 ClickHouse 这样真正优秀的计算引擎驱动，那就太酷了。」

想进一步了解 ClickHouse、看看它如何为你的团队数据运营带来速度和扩展性，[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。

---

## 总结

- **分栈是历史妥协，不是必然。**约束真实存在过：可观测性要毫秒级、要近零延迟、要能丢弃维度；分析要灵活、要丰富上下文、要长期存储。ClickHouse 把这两组约束放到了同一套引擎里，前提是你接受「整形数据」这项工作仍然要做。
- **按结果计费让「统一」从技术偏好变成商业必需。**当一次 API 错误直接决定这笔交易是否收费时，系统指标和业务指标的界线本来就该消失。
- **告警链路的可复用性值得注意。**用 materialized view 做分钟级预聚合、再用 web query API 以 Prometheus 线格式暴露，等于把 ClickHouse 当成 Prometheus 的远端指标源——既保留了 Prometheus 成熟的告警评估与投递，又不用为指标单独维护一套 TSDB。
- **「不怕基数」是有条件的。**列式存储让高基数维度变得可存，但查询性能仍要靠 materialized view、预聚合和合适的数据整形来保；把这句话理解为「随便加维度都不会慢」会踩坑。
- **适用边界：**自助告警（客户自己点选业务指标配告警）目前还没实现，仍是手工配置；把它作为成品能力对外承诺之前要留出余量。
- 一句话概括：Sierra 的实践说明，可观测性与分析的分界线在数据层可以不存在，但在产品层需要设计——让同一条事件流喂出「运维的问题」和「业务的问题」两种视图。
