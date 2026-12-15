# IBM Instana 的 ClickHouse 性能监控方案

> 原文标题：IBM Instana’s solution for monitoring ClickHouse performance
> 原文链接：https://clickhouse.com/blog/ibm-instance-monitoring-clickhouse-performance
> 发布日期：2025-01-17
> 原文作者：IBM

---

## 核心要点

- IBM Instana 用 ClickHouse 存储并查询驱动其监控能力的全部遥测数据，因此「监控监控系统本身」成了一个绕不开的难题。
- 最初尝试用 ClickHouse 的 materialized view 导出 telemetry span，但因为额外开销和「侵入性」被放弃——不能往客户系统里塞不必要的东西。
- 最终方案是自研 span exporter：基于 ClickHouse 对 OpenTelemetry 的支持，用一行命令安装、自动适配配置、在数据到达后端前完成预处理。
- exporter 用滑动窗口按固定间隔查询 ClickHouse 的 `opentelemetry_span` 表，确保不丢数据的同时不拖慢系统。
- 收益是双向的：内部团队能清晰定位查询瓶颈，客户侧则得到更快的故障定位与更可靠的性能。

## 导读

这篇文章讲的是观测平台自身的一个悖论：当 ClickHouse 成了 Instana 存放全部遥测数据的底座，怎么监控 ClickHouse，而又不因为监控它而拖慢它。Instana 软件开发者 Joshua Hildred 在 2025 年多伦多 ClickHouse meetup 上给出的答案是自研 span exporter——放弃 materialized view 路径，改用 OpenTelemetry 生态里的自定义导出组件，在数据进入后端之前就完成过滤与格式化。读完能拿到的是这个 exporter 的六条设计目标、它如何与既有的 Instana agent 协作，以及为什么「非侵入」在 SaaS 观测产品里是一条硬约束。

---

作为实时可观测性平台，[IBM Instana](https://www.ibm.com/products/instana) 为 DevOps 团队和工程师提供在分布式系统出问题之前就发现并修掉它们的工具。平台的核心是 ClickHouse，它承担了存储与查询全部遥测数据的重活，这些数据驱动着 Instana 的各项监控能力。

但 ClickHouse 对 Instana 架构如此基础，也就带来一个独特的挑战：你怎么去监控那个正在监控其他一切的系统？又怎么在不增加复杂度、不拖慢任何东西的前提上做到？

在最近一场[多伦多 ClickHouse meetup](https://clickhouse.com/videos/monitoring-clickhouse-using-opentelemetry) 上，Instana 的软件开发者 Joshua Hildred 分享了团队如何用一个自定义 span exporter 解决这个问题——这个方案改变了 Instana 监控 ClickHouse 性能的方式。

## 监控系统，但不压垮它

理解系统性能的关键之一是 tracing。tracing 捕捉请求在分布式系统中的流转，把它拆成 span——即一个个独立的工作单元，从而看出时间与资源花在了哪里。对 Instana 来说，成功取决于能否提供高保真、秒级的可观测性，因此对 ClickHouse 操作做 tracing，就意味着能洞察性能瓶颈与系统行为。

「ClickHouse 是我们系统的根本，所以团队非常在意对它的监控，」Joshua 解释说。处理来自用户的请求对 ClickHouse 来说很轻松，但分析系统内部发生了什么则是更大的挑战。团队需要在不干扰 ClickHouse 作为 Instana 可观测性平台底座这一职责的前提下，实时 trace 并监控它的性能。

最初，他们尝试用 ClickHouse 的 [materialized view](https://clickhouse.com/docs/en/materialized-view) 来导出 telemetry span。理论上有效，但这个做法有代价。一方面，materialized view 带来了不必要的开销，可能影响 ClickHouse 的性能。更重要的是，它是「侵入式」的——给客户系统引入额外复杂度，也就引入了风险。「我们不想往客户的系统里塞不需要的东西，」Joshua 说。

## 为效率而生的自定义方案

Joshua 和 Instana 团队没有依赖现成工具，而是决定自研一个 span exporter，在提供丰富性能洞察的同时，不给它要监控的系统增加负担。

正在成为遥测数据采集与传输标准的 [OpenTelemetry](https://clickhouse.com/docs/en/observability/integrating-opentelemetry) 提供了基础。「ClickHouse 支持 OpenTelemetry，这对 tracing 性能来说太棒了，」Joshua 说。「它让我们能深入 ClickHouse，不仅捕捉流经我们分布式系统的调用流，还能追踪这些调用在 ClickHouse 内部是如何执行的，从而清楚地看到 ClickHouse 在做什么。」

据 Joshua 介绍，这个自定义 span exporter 在设计时明确了六个主要目标：

1. **易于安装** - exporter 必须部署简单，一行命令即可完成安装，让团队能快速上手。

2. **自动重新配置** - 它必须能就地适配系统变化，把维护工作量降到最低，并在动态环境中保持可靠。

3. **非侵入** - 为了不干扰客户系统、不增加 ClickHouse 运行的复杂度，exporter 的资源占用必须极小。

4. **预处理 span** - 在数据到达后端之前完成预处理，exporter 可以分担计算工作，提升系统整体效率。

5. **配置更新方便** - 能够无缝推送更新，才能让 exporter 跟上 Instana 的需求演进。

7. **支持 metrics 与 profiling** - 除 tracing 之外，exporter 还被设计为可采集 metrics 与 profiling 数据，为监控团队提供更多价值。

最终，这套设计让 Instana 既能监控 ClickHouse，又能把对系统性能的影响压到最低，同时兼顾内部团队与客户两方的需求。

## 从概念到落地

目标明确之后，Instana 团队开始把这个自定义 span exporter 集成进他们的架构。Josh 说，在一个成熟生态里做开发的好处之一，就是能直接用上 Instana agent 这类现成工具——一个轻量、支持自动发现的监控代理。部署之后，agent 会识别正在运行的 ClickHouse 实例、拉取所需的 sensor、开始采集数据，全程无需手工配置。

> 「这些都是白得的，挺舒服，」Joshua 说。

exporter 本身采用[滑动窗口](https://clickhouse.com/docs/en/sql-reference/window-functions)的方式，按固定间隔查询 ClickHouse 的 `opentelemetry_span` 表。这种做法既能保证不漏数据，又能让系统保持高效。过滤与格式化 span 这类预处理任务都在数据到达 Instana 后端之前完成，减少了后端系统的计算负载。处理完成后，span 在后端被拼接起来并可视化，为 Instana 提供关于 ClickHouse 性能的可执行洞察。

## 对所有人来说都更好的系统

自研 span exporter 上线后，Instana 各团队监控和优化 ClickHouse 的方式变了。内部用户能以从未有过的清晰度 trace ClickHouse 的性能，定位瓶颈、改进查询执行。对客户而言，更强的监控能力意味着更快的故障定位和更可靠的系统表现。

但收益不止于排障。这次集成加深了 Instana 对 ClickHouse 如何嵌入更广义分布式系统的理解。通过可视化 ClickHouse 与其他组件的交互方式，团队既能调优数据库，也能优化整个平台，从而更好地服务内外部相关方。

「这个自定义 span exporter 帮我们把整个系统做得更可靠，也让我们离『为每个人提供实时可观测性』的使命更近一步，」Joshua 说。

## 拓展可观测性的边界

Instana 对「如何监控 ClickHouse」这个问题的巧妙回答，展示了 Joshua 和团队如何把一个棘手难题变成创新机会。借助 ClickHouse 对 OpenTelemetry 的支持来构建自定义 span exporter，他们做出了一个简单、有效、并为自身需求定制的方案。最重要的是，他们提升了交付高保真洞察的能力——而这正是 DevOps 团队每天依赖的东西。

自定义 span exporter 的成功也说明了 Instana 的本质：给团队提供能快速、有把握行动的工具。对 Instana 的工程师来说，它让理解并优化 ClickHouse 在架构中的位置变得更容易；对客户来说，它意味着更快的修复、更好的性能，以及在一个建立在分布式系统之上的世界里更多的信任。

想了解更多 ClickHouse 的价值、看看它能如何改变你们公司的数据操作，[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。

> 💡 **译注**：这里真正的约束不是「能不能监控 ClickHouse」，而是「监控组件的开销必须和被测系统解耦」。materialized view 方案的问题在于它把监控写进了 ClickHouse 自己的执行路径——每次写入都要多跑一次顶层查询，客户的数据量越大、成本越高，而客户并没有为此付费。自研 exporter 把这项工作挪到了 ClickHouse 进程之外：它只读 `opentelemetry_span` 表，用滑动窗口保证不漏行。这是 SaaS 观测产品的一个通用原则——**任何「为了观测」而加到客户数据面上的工作，都必须能随时关掉且不改变数据面语义**。

## 总结

- **监控悖论**：把 ClickHouse 当底座的产品，必须回答「谁监控监控者」。Instana 的答案是让监控逻辑跑在 ClickHouse 进程之外，只读取它写入 span 的 `opentelemetry_span` 表。
- **materialized view 为什么不够**：语义上它能导出 span，但会把开销叠加到客户的每次写入上，且属于「侵入式」改动，在 SaaS 场景不可接受。
- **六条设计目标的实质**：一行安装、自动重配、非侵入、预处理、可远程更新配置、覆盖 metrics/profiling——本质都在压低「部署与运维成本」，而不是追求功能完整。
- **滑动窗口是取舍点**：按固定间隔查 `opentelemetry_span` 表，牺牲的是延迟（间隔内的数据要等下一轮），换来的是不丢数据与可控的系统压力。
- **生态复用省掉了自研**：Instana agent 的自动发现让 exporter 无需自行处理实例发现与 sensor 分发，这一点被作者明确列为「白得的」收益。
