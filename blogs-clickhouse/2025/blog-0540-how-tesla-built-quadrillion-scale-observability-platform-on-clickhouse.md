# Tesla 如何在 ClickHouse 上构建千万亿行级的可观测性平台

> 原文标题：How Tesla built a quadrillion-scale observability platform on ClickHouse
> 原文链接：https://clickhouse.com/blog/how-tesla-built-quadrillion-scale-observability-platform-on-clickhouse
> 发布日期：2025-07-09
> 原文作者：ClickHouse

---

## 核心要点

- Tesla 自研了指标平台 **Comet**，底层用 ClickHouse，对外提供 PromQL 和与 Prometheus 逐字节一致的 API 响应。
- 选型时直接否掉了 Prometheus：它无法横向扩展、纵向也有上限，且单机架构不满足 Tesla 的可用性要求——「它挂了，指标就没了」。
- Comet 目前每秒摄入**数千万行**，已存**数十万亿个**样本，时间序列规模达到**数百亿条**。
- 压测中把写入推到**每秒 10 亿行**、连续跑 **11 天**，累计摄入**超过 1000 万亿（one quadrillion）行**，「内存平稳、CPU 消耗平稳，没有一个 hiccup」。
- 架构分两条管线：OTel Collector → Kafka 兼容队列 → 自研 ETL 转 OTLP 成结构化行 → 写入 ClickHouse；查询侧由 **transpiler** 把 PromQL 实时翻译成 ClickHouse SQL。
- 结果逐字节对齐 Prometheus 的 API，因此 Grafana 看板与告警规则零改造；测试套件对同一批 PromQL 同时打 Prometheus 和 Comet 做结果比对。

## 导读

这是一篇客户案例，讲 Tesla 为什么要自己造一个 Prometheus 兼容的指标平台，以及它是怎么在 ClickHouse 上落地的。文章回答的问题是：当一家公司的指标量大到 Prometheus 的架构根本装不下、但又不能要求工程师换掉 PromQL 和既有看板时，正确的解法是什么。结论是「把可观测性当成数据分析问题」——数据放 ClickHouse，查询语言用 transpiler 翻译回 PromQL，对外接口伪装成 Prometheus。压测数字（10 亿行/秒 × 11 天 = 1000 万亿行）是全文最有说服力的部分，也是最容易被误读的部分。

---

地球上很少有公司能跑到 Tesla 这个量级。从巨型 Gigafactory 到关键能源系统，再到全球联网的车队，要让这么多运转中的部件保持同步，就必须对「各处正在发生什么」有实时可观测性。

「Tesla 不是个小摊子，」高级主任软件工程师 Alon Tal 说，「我们产生的指标量极其庞大，而我们想把这些数据用于长期分析、预测和异常检测。」

![unnamed (1).jpg](https://cms.clickhouse-dev.com:1337/uploads/unnamed_1_25d5e12aef.jpg)

在要建一套新的可观测性系统时，Alon 和团队把市面上常见的候选都看了一遍。对许多成长中的公司来说，重新评估的动因来自商业平台的局限——从[按席位数计价的模型到供应商锁定](https://clickhouse.com/resources/engineering/new-relic-alternatives/)。这个转折点是一个普遍的架构难题，因为直接[对比主流基础设施监控工具](https://clickhouse.com/resources/engineering/top-infrastructure-monitoring-tools-comparison/)时，人们常常忽略底层数据平台的扩展能力。而像 [Prometheus 这样的工具](https://clickhouse.com/engineering-resources/best-open-source-observability-solutions)理念虽好，却并不是为 Tesla 的规模设计的。「你没法横向扩展它，纵向扩展也有上限，」他解释道，「而且作为单机系统，它不满足我们的可用性要求。它一挂，指标就没了。这完全不可接受。」

他们需要更快、更持久、更易扩展的东西。一套每秒能摄入数千万行、能保留数年数据、并且在重负载下依然响应灵敏的系统。于是他们选择了 ClickHouse，并在其上构建了 **Comet**——一个达到 Tesla 规模的平台，对外提供 Prometheus 式的简洁接口，内里是 ClickHouse 级的性能与可靠性。

本案例研究探讨 Tesla 如何构建 Comet、为什么把 ClickHouse 选作底座，以及一次千万亿行级的负载测试如何证明这套系统能扩展到远超 Tesla 严苛要求的程度。

> 观看 Alon 在 ClickHouse 首届 2025 Open House 用户大会上的演讲。[观看视频](https://clickhouse.com/videos/tesla)。

## 一长串不可让步的要求

从一开始，团队就有一份清晰的需求清单。Alon 说，最首要的是「它必须能扩展」。对 Tesla 而言，这意味着要实时处理海量数据，并且要有信心：当数据量继续增长时，新系统跟得上。

可用性同样重要。「在 Tesla，丢掉指标会产生真实世界里的物理后果，」Alon 说。既然代价如此之高，系统必须是刀枪不入的。

保留期是另一个优先项。团队需要能回看数月甚至数年，找出规律、预测问题。持久性是底线：一个指标一旦被接收，就必须留存下来，即便经历重启也不能丢。速度则不可谈判。「没人喜欢卡顿的看板，尤其是在你排查故障的时候，」Alon 说。

灵活性也很重要。他们希望能自由地提出复杂问题、跑自定义分析、支撑多种内部用例。「我们希望能对数据提出有意思的问题，而不被一门过于简单的领域专用语言限制住。」

最后，这一切都必须能跟 PromQL 配合——那是 Tesla 做指标分析时选择的查询语言。「这是我们的工程师熟悉且偏好的语言，」Alon 说。他们还有一座庞大的既有看板与告警规则库。「没人想把这些重写一遍。」

> **Note**：了解 ClickStack——探索这套由 ClickHouse 驱动、为大规模 OpenTelemetry 场景打造的开源可观测性栈。[了解更多](https://clickhouse.com/use-cases/observability?loc=blog-o11y-global-cta&utm_source=clickhouse&utm_medium=web&utm_campaign=blog)。

## 为什么是 ClickHouse

在开启可观测性之旅时，有几个显而易见的起点。「提到 PromQL，脑子里立刻想到 Prometheus，」Alon 说。它是这门语言背后的参考实现，被广泛采用，也易于使用。但考虑 Tesla 的规模和其它要求，它并不是可行选项。「所以我们决定自己造一个，」他说。

第一个、也是「最根本」的决定是把数据放在哪里。团队考察了若干工具，而 ClickHouse 凭性能与灵活性脱颖而出。

> 「在我们看来，数据放在 ClickHouse 里比放在任何其它地方都更好，」Alon 说，「没有别的系统能让你这样切分、组合数据，提出有意思的问题，并在可接受的时间内拿到答案。」

这种思路把可观测性框定成一个数据分析问题，也正是我们[构建高性价比可观测性架构的 playbook](https://clickhouse.com/resources/engineering/observability-cost-optimization-playbook) 里详述的核心原则。

「ClickHouse 把每一项都勾上了，」他补充道，「我们有可用性、有速度、有持久性。我们想要的一切它都有。」它甚至还提供了意想不到的优势，比如支持[可执行用户定义函数（UDF）](https://clickhouse.com/docs/sql-reference/functions/udf)。这一点后来被证明特别有用，因为正如 Alon 所说，「并不是所有东西都能轻易用 SQL 表达。有 UDF 作为一个逃生出口，非常好。」

最终，选择变得毫无悬念。ClickHouse 给了 Tesla 在目标规模下所需的性能，也给了他们信心去造一个既强大又熟悉的东西。「市面上没有什么能跟 ClickHouse 竞争，」Alon 说。

## 走进 Comet 的架构

以 ClickHouse 为底座，Alon 和团队开始设计一套能满足 Tesla 需求的架构。成果就是 Comet——一个专门打造的指标平台，内含两条主管线：一条负责摄入海量数据，另一条负责即时翻译并执行 PromQL 查询。

在摄入侧，部署在 Tesla 基础设施各处的 OpenTelemetry collector 把指标发送到一个 Kafka 兼容队列。之后，一组完全自研的定制 ETL 进程把数据从 OTLP 格式转换成结构化行，攒批写入 ClickHouse。这套架构设计成易于横向扩展，即便在流量尖峰时也能保持性能平稳。「这是一条扩展性非常好的管线，」Alon 说。

![tesla2.png](https://cms.clickhouse-dev.com:1337/uploads/tesla2_05960a7b2d.png)

*Comet 的摄入管线用 Kafka 和 OTLP 把指标攒批写入 ClickHouse。*

但真正的魔法发生在 transpiler 里。这是把 PromQL 实时转换成 ClickHouse SQL 的引擎，也是 Comet 之所以强大的原因。Tesla 的工程师不需要学一门新的查询语言；他们可以像以往一样继续写 PromQL，同时充分享用 ClickHouse 的速度与灵活性。

![tesla3.png](https://cms.clickhouse-dev.com:1337/uploads/tesla3_645ba8ac56.png)

*Comet 把 PromQL 翻译成 ClickHouse SQL，并保持与 Grafana 及告警工具的兼容。*

查询跑完之后，Comet 会把结果格式化得与 Prometheus 的 API 响应**逐字节相同**。这意味着看板、告警以及 Tesla 已在使用的所有工具都无需重写或专用连接器就能继续工作。「没人知道这不是一个标准的 Prometheus 环境，」Alon 说。

为了保证可靠，一套专门的测试套件会把相同的 PromQL 查询同时打到 Prometheus 和 Comet 上，确保结果完全一致。告警层同样支持 Tesla 此前在用的规则与集成，不需要任何改造。

> 💡 **译注**：为什么「逐字节对齐 Prometheus 的 API 响应」比「语义等价」重要得多？因为下游消费者不是人，而是 Grafana、Alertmanager、Thanos 兼容查询层这类按固定 JSON 结构解析的工具。它们对字段名、字段顺序、`matrix`/`vector` 的类型标签、甚至时间戳的精度都有硬编码假设；只要有一处不一致，前端就会静默渲染成空白，而且极难定位。特斯拉的做法本质上是把这层协议当作 ABI 来对待——用一套「同一批查询同时打两个后端做 diff」的测试守住它，这是替换掉一个被广泛依赖的组件的通用工程手法。

## 在规模上验证这套系统

> 最终战果：摄入超过 **1000 万亿行**——「没有一次 hiccup，没有一个问题。内存平稳、CPU 消耗平稳。那景象真的很美。」

如今，Comet 每秒摄入数千万行。「而且系统还没跑满，」Alon 说，并指出他们仍在接入多个内部团队。

谈到时间序列，Tesla 处的规模是极少系统能应付的。每条序列代表一串相关的指标样本，随着时间推移，Tesla 已累积了**数百亿条**序列。既然每条序列都包含许多独立数据点，总行数就成倍地高。「光是这一点，对 Comet 的竞争对手们就已经是个问题了，」Alon 说，「它们对高基数时间序列超级敏感。」

Comet 目前存储着**数十万亿个**样本，而 Alon 说团队「非常有信心它能扩到比这高得多」。他没有夸张。为了证明这一点，他们把摄入推到**每秒 10 亿行**，并连续运行了 **11 天**。最终战果：摄入超过 **1000 万亿（one quadrillion）行**——「没有一次 hiccup，没有一个问题。内存平稳、CPU 消耗平稳。那景象真的很美。」

> 了解 ClickHouse 如何借助 [ClickStack](https://clickhouse.com/use-cases/observability) 支撑超大规模可观测性。

![tesla4.jpg](https://cms.clickhouse-dev.com:1337/uploads/tesla4_9b16a90718.jpg)

*一条 count 查询显示 Comet 的摄入行数突破 1000 万亿，且「没有一次 hiccup」。*

## Tesla 与 ClickHouse 的下一步

Comet 已经在规模下平稳运行，Tesla 也已经开始向新的用例拓展，比如分布式追踪。沿用同一套基于 transpiler 的思路，他们加上了对 TraceQL 的支持，让工程师能像查指标一样轻松地查追踪数据。

团队还在探索把 Comet 开源的可行性。「如果我们能做到，所有人都能拿它来试驾一下，」Alon 说。

Comet 是 Tesla 每天都在发生的那种创新的绝佳范例。它构建在 ClickHouse 之上，通过 PromQL 交付，设计目标是提供横跨巨型工厂与数百万辆联网车辆的实时洞察——它给了工程师所需的一切，去管理 Tesla 级别的可观测性。

「我想感谢每一位为 ClickHouse 工作的人，」Alon 在 Open House 上说，「你们在打造一款了不起的产品，它让我的项目成为可能。」

> 🎬 视频：Alon Tal 在 2025 Open House 上的完整演讲，[点此观看](https://www.youtube.com/watch?v=z5t3b3EAc84)。

想进一步了解 ClickHouse、看看它能如何改造你团队的数据业务？[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。

## 总结

- **协议兼容比功能强大更难**：Comet 真正的护城河不是性能，而是让 Grafana 和告警规则零改造继续工作；用「同一批 PromQL 打两个后端做 diff」的测试守住这层兼容性，是可替换被广泛依赖组件时的标准打法。
- **把可观测性当数据分析问题**：Tesla 没有为指标另造一套存储，而是复用 ClickHouse 的列存与 SQL 能力，再在查询入口做一层语言翻译——换语言比换存储引擎便宜得多。
- **压测数字要读懂口径**：10 亿行/秒 × 11 天 ≈ 1000 万亿行，这是**摄入总量**而非「常驻可查询数据量」；Comet 实际存储的是数十万亿个样本。两者差着数量级，别混为一谈。
- **高基数才是真正的门槛**：数百亿条时间序列意味着竞品方案会在索引和基数上先崩掉，行数反而是次要指标。
- **逃生出口很有价值**：可执行 UDF 让「SQL 表达不了的东西」有地方可去，这类扩展点在自研平台里往往比性能更影响长期可用性。
- 一句话概括：底座选存储引擎，入口保协议兼容，中间层用 transpiler 把两者粘起来。
