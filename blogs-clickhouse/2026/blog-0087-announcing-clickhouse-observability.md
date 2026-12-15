# 宣布 ClickHouse Observability：ClickHouse Cloud 上的全托管可观测性

> 原文标题：Announcing ClickHouse Observability - fully managed observability on ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/announcing-clickhouse-observability
> 发布日期：2026-11-19
> 原文作者：Mike Shi

---

## 核心要点

- ClickHouse Observability 进入 public beta，把 ClickStack 变成 ClickHouse Cloud 上的全托管可观测性服务：只需往托管 OTLP endpoint 发数据，容量规划、schema 调优、摄取运维都由平台承担；定价只有两个维度——日志与链路 `$0.20/GB`、指标 `$0.10/百万 data point`，public beta 期间均 5 折。
- 指标按 **data point** 而不是按 time series 收费，因此增加有用的维度不会引入额外的基数（cardinality）费用。
- 摄取与查询使用彼此独立的计算资源，平台可以随调查请求的增长自动调整查询容量，不需要用户提前 sizing。
- 同一份遥测既能在 ClickStack UI 里看，也能通过内置的 ClickStack MCP server 与 SQL 交给 Agent 使用；预设工具之外的问题用 SQL 补足。
- 同时发布 **ClickHouse Observability Apps**（private preview）：用自然语言描述需求，由 Agent 生成查询、可视化和页面，跑在沙箱里、只读、沿用当前用户权限。
- 原有的 Managed ClickStack 转为 ClickHouse Observability 里的 self-managed 选项（资源计价不变），ClickStack 继续开源。

## 导读

这篇博文宣布 ClickHouse Observability 进入 public beta——把事情从「在 ClickHouse 上搭一套可观测性」推进到「买一个跑在 ClickHouse 上的可观测性」。文章解释了为什么在 Managed ClickStack 之后还要再往前走一步：数据库专业知识和摄取运维一直是很多团队不愿意承担的部分，而 Agent 大量发起调查之后，容量的波动也不该再由人来反复核算。定价部分是重点：只按摄取体积和 data point 计费，Beta 期五折，保留期 30 天。后半篇介绍 Observability Apps，以及 Managed ClickStack 与开源 ClickStack 在新体系里的位置。读完你能判断自己该用托管版还是自管版，也能算清账单大概长什么样。

---

今天，我们推出 **ClickHouse Observability** 的 public beta：一套面向 SRE 及其 Agent 的全托管可观测性方案，由 ClickHouse Cloud 与开源 ClickStack 驱动。

把 OpenTelemetry 数据发到托管 OTLP endpoint，剩下的交给我们。你拿到的是 ClickHouse 的查询性能，同时不必自己去 sizing 计算资源、调优数据库与 schema，也不用管摄取。

得益于 ClickHouse 的效率，我们可以用全托管服务的形式给出市场领先的价格，并且把计费做得很简单：日志与链路按摄取 GB 数计价（`$0.20/GB`），指标按摄取 data point 数计价（`$0.10/百万`）。

> **试用 ClickHouse Observability，现已进入 public beta。**
>
> 已经在用 ClickHouse？按[入门指南](https://clickhouse.com/docs/clickstack/observability/getting-started)在现有服务里打开可观测性。
>
> [注册](https://console.clickhouse.cloud/signUp?intent=o11y&loc=blog-cta-2921-try-clickhouse-observability-now-in-public-beta-sign-up)

几分钟内就能把 ClickHouse 用于可观测性，日志、指标、链路都是全保真的，随时可以开始调查。你可以在 ClickStack UI 里探索遥测，也可以让自带的 Agent 通过专门构建的 MCP 工具与 SQL 接入。把精力放在理解生产环境、解决故障上，平台由我们运营。

[视频：ClickHouse Observability 演示](https://www.youtube.com/embed/Gu1HS7nsNaU)

我们还同时宣布 **ClickHouse Observability Apps 进入 private preview**。ClickHouse Observability 让 ClickHouse 的优势更容易获得，而 Apps 要回答一个更大的问题：如果 Agent 能自己做调查、软件能自己适配任务，那可观测性的界面为什么还要是固定的？

用 Observability Apps，你描述自己需要什么，就能围绕你的公司、你的用例、你的团队、你的角色，甚至一次具体的调查，构建一个交互式的自定义可观测性 UI。Agent 可以用专门构建的调查工具与 SQL，把这些问题变成一种你能探索、能修改、也能分享的体验。

## 为什么要做 ClickHouse Observability

ClickHouse 在可观测性上的优势已经被反复验证。Netflix、Anthropic、Twilio、OpenAI 等领先企业都用它来存储和查询超大规模遥测数据。

这靠的是高压缩率、快查询和高效的存储，让「不做采样、保留更长历史、维持全保真遥测」在实践中可行。再配合表达力强的 SQL，工程师和 Agent 就拿到了调查与定位问题所需的丰富上下文。

ClickHouse 的效率改变了团队「留得起什么、查得动什么」。过去一年里我们通过[开源版本](https://clickhouse.com/blog/clickstack-a-high-performance-oss-observability-stack-on-clickhouse)和 [Managed ClickStack](https://clickhouse.com/blog/introducing-managed-clickstack-beta)持续降低获得这些优势的门槛，但数据库专业知识、摄取管理、基础设施运维始终还是等式的一部分。

对那些有专业能力、也有规模来支撑这笔投入的团队来说，这种控制权依然有价值。但很多团队只想调查自己的应用，不想顺带把一个可观测性数据库也运维起来。而随着 Agent 发起越来越多的调查，团队也不该为了给 Agent 腾容量而反复重做容量决策。

有了 ClickHouse Observability，我们把这些要求去掉了。

[视频：从 Managed ClickStack 到 ClickHouse Observability](https://clickhouse.com/uploads/managed_to_fully_2555c1822c.html)

> "ClickHouse 支撑着 Buildkite 的 Test Engine，每天摄取数十亿次测试执行，摄取延迟只有 10 秒。我们很高兴在这个基础上用 ClickHouse Observability 更好地理解自己的 CI。在 private preview 里，把 Buildkite 的 OpenTelemetry 集成接到 ClickStack UI 的 OTLP endpoint 非常直接。ClickStack 的 Agent 几分钟就建好了一个仪表盘，让我们能下钻到单个 job、跟踪整条流水线随时间的表现，还能按步骤、Agent 标签等维度切片分析。我们很期待 Buildkite 客户用自己的流水线试一试。"
>
> —— Chris Atkins，Buildkite 杰出工程师

ClickHouse Observability 把这件事变成我们的责任。你决定发什么遥测、问什么问题；数据库与它背后的基础设施由我们管。发数据，然后开始调查就行。

## 发遥测，然后开始调查

上手的第一步是创建一个 ClickHouse Observability 服务，拿到托管 OTLP endpoint 和凭证。把 OpenTelemetry collector 指向这个 endpoint 即可，现有的埋点和采集管道都保留。

[视频：服务创建与上手流程](https://clickhouse.com/uploads/onboarding_hd_601850858b.mp4)

从这里开始，摄取、schema 与存储由我们负责。摄取与查询使用彼此独立的计算资源，因此我们可以随着需求增长自动调整调查容量，而不需要你去 sizing 或调优底层服务。

![ClickHouse Observability 服务创建后的概览页](https://clickhouse.com/uploads/2026_11_08_14_58_03_048a269c19.png)

{{< figure src="/images/posts/clickhouse/blog-0087-announcing-clickhouse-observability/01-flow.svg" caption="ClickHouse Observability 的数据通路：OTel Collector 照旧采集，只需把 exporter 指向托管 OTLP endpoint；摄取与查询的计算分离，所以调查量突增时由平台扩查询侧，用户不必预先 sizing。" >}}

遥测一到，就能开始调查了。在 ClickStack UI 里搜日志、看指标、跟链路，把有用的查询沉淀成团队会反复回来看的仪表盘与告警。

![ClickStack UI 里的日志搜索](https://clickhouse.com/uploads/search_f944dcc932.png)

同一份遥测也通过内置的 ClickStack MCP server 提供给 Agent。专门构建的工具让它们能搜日志、跟链路、分析事件模式与增量；SQL 让它们能走得更远——把多个信号 join 起来、对比历史行为、验证预设工具覆盖不到的问题。

> "这绝对是关键能力：我们要以一个小团队的规模持续交付大量功能，同时维持服务质量。没有那种常开的、AI 辅助的分诊，这根本不可能；而用一个现成的 Agent 加上 ClickHouse Observability 的访问权限，效果惊人。"
>
> —— Matt Matheson，Trunk.io 联合创始人兼 CTO

[视频：Trunk.io 使用 ClickHouse Observability](https://www.youtube.com/embed/chmN0NQbaFI)

> 💡 **译注**：为什么 ClickHouse 要把 MCP 工具和 SQL 两条路同时留出来？因为预设工具解决的是「高频、形状固定」的调查动作（搜日志、跟链路、比 delta），它们的价值在于稳定和快；但真实故障的形态是不可穷举的，Agent 一旦需要跨信号 join 或者对比历史基线，就只能靠 SQL。反过来说，只给 SQL 也不行——每次都让模型从零写查询既慢又容易错。两条路并存的实质是：把确定性的路径固化，把开放性问题留给通用语言，这也是为什么文章后面强调 App 生成出来的 SQL 仍然「可供检查」。

## 简单的按量定价

过去在 ClickHouse Cloud 上跑可观测性，意味着为计算和存储付费。这给了团队控制权，但要估算账单，得先理解自己的工作负载需要多少资源。理解不了，团队往往会为了保险而超配，为用不到的容量付钱。

我们也认为定价应该容易理解，维度越少越好。于是选了两个熟悉的度量：你发送的日志与链路的体积，以及指标 data point 的数量。指标按 data point 而不是按独立 time series 收费，意味着增加有用的维度不会带来单独的基数费用——ClickHouse 不怕基数，你也不该为此付费。

public beta 期间，两项都是 5 折。

| 信号 | 标准价 | public beta 价 |
|:---:|:---:|:---:|
| 日志与链路 | 摄取 `$0.20/GB` | 摄取 `$0.10/GB` |
| 指标 | `$0.10/百万 data point` | `$0.05/百万 data point` |

日志与链路按每月摄取的未压缩体积计费，指标按每月摄取的 data point 计费。public beta 期间两者都包含 30 天保留期，正式可用（GA）时会提供更长的保留期。

## ClickHouse Observability Apps

通过托管体验把 ClickHouse 的能力开放出来，让更多团队能拿到全保真遥测，而不必背负运维数据库的负担。

下一步是给这些团队塑造「怎么调查」的自由。搜日志、跟链路这些核心工作流依然重要，但每个业务都有自己的系统、职责和问题，厂商的页面不可能全都照顾到。**你的可观测性体验，不该等着别人把它排进 roadmap。**

ClickHouse Observability Apps 现已进入 private preview：你描述想要的体验，就能围绕实时数据构建一个自定义应用，不用写应用代码。Agent 负责生成查询、自定义可视化和相互连接的页面；你可以用对话方式继续修改，并把应用分享给团队。SQL 提供了探索单个客户、租户和交易的自由，而且这些查询是可以打开来检查的。

[视频：Observability Apps 演示](https://www.youtube.com/embed/XNqc44M4ZsQ)

比如一个支付团队可以拿各支付渠道的成功率跟它平时的表现做对比，顺着异常追到受影响的订单，看哪些在重试之后成功了。从某笔订单出发，他们能打开底层链路，让上下文贯穿整个调查。客服可能需要另一个起点——围绕客户那笔没完成的购买来组织。

一个应用可以只为一次调查而生，然后慢慢长成团队每天都用的东西。每个用户、每个团队都有自由围绕自己的问题去构建体验，同时熟悉的调查工具仍然留在工作流里。

[视频：从单次调查到日常应用](https://www.youtube.com/embed/tS0uNbeAtBU)

我们围绕三条原则设计 Observability Apps：安全、实时数据、与 ClickStack 集成的交互体验。生成的代码在沙箱里运行，查询是只读的，并且使用当前查看用户的数据库权限。Apps 复用了调查工具和 MCP server 背后的 API 层，超出这些既有操作范围的分析则用 SQL 完成。

为某次具体故障做一个应用，然后分享给团队，并在数据变化时继续复用。ClickStack 的时间选择器、链路查看器和日志查看器把自定义页面接回熟悉的调查工具，让你能顺着一个问题追到背后的证据，同时不丢上下文。

团队可以随着问题的演变塑造自己的体验，不必等厂商把每个页面都设计好。核心调查工具变成可复用的组件，嵌进围绕各自需求搭建的应用里。我们在[另一篇专文](https://clickhouse.com/blog/observability-ui-is-dead-whats-next)里讨论了这对可观测性意味着什么，以及要让生成出来的体验既一致又正确还需要做哪些工作。

## 参与塑造接下来的方向

beta 期间，我们专注于改进自动扩缩容和 schema 优化。我们在 [On-Demand Compute](https://clickhouse.com/docs/products/cloud/features/infrastructure/on-demand-compute) 这类能力的基础上继续建设，让查询容量能更快响应工程师和 Agent 发起的调查突发。我们也在改进服务如何根据你的遥测与查询模式自适应 schema，把更多调优决策从团队手上拿走。

把你的遥测和真实的调查工作流带过来。在我们走向正式可用的过程中，你的反馈会决定我们优先改什么。

## Managed ClickStack 和开源 ClickStack 会怎样

Managed ClickStack 成为 ClickHouse Observability 里的 **self-managed 选项**。还是同一个 Managed ClickStack 产品，还是按 CPU 和内存的资源计价，跟以前一样。**如果你正在用这个产品，什么都不会变。**你继续拥有 ClickStack UI 和调查工具，也继续掌控数据库、schema、调优和计算配置。

> 自配置的 ClickHouse Observability 仍然适合那些有数据库专业知识、并且规模足以支撑这笔工程投入、以换取最低单位成本的团队。对大多数团队来说，默认体验才是起点：发遥测、做调查，数据库运维交给我们。

**ClickStack 继续开源**，我们也继续全力投入它的开发。我们会持续投资开源根基，为那些想自己在 ClickHouse 上跑可观测性的团队提供开箱即用的体验。你可以把整套栈部署在自己的基础设施上、按需改造，并通过 MCP 与 SQL 接入自己的 Agent。ClickStack 仍然是 ClickHouse Observability 的基础。

## 今天就开始用 ClickHouse Observability

用户今天就能在几分钟内上手：创建一个 ClickHouse Observability 服务，把遥测发到托管 endpoint，然后开始调查。在 ClickStack UI 里探索数据，或者通过 MCP 与 SQL 接入 Agent。平台我们管，你专注理解生产环境。

> **试用 ClickHouse Observability，现已进入 public beta。**
>
> 已经在用 ClickHouse？按[入门指南](https://clickhouse.com/docs/clickstack/observability/getting-started)在现有服务里打开可观测性。
>
> [注册](https://console.clickhouse.cloud/signUp?intent=o11y&loc=blog-cta-2921-try-clickhouse-observability-now-in-public-beta-sign-up)

---

## 加入 Observability Apps private preview

加入 Observability Apps 的 private preview，帮助塑造 ClickHouse Observability 里生成式应用的方向。

[报名](https://clickhouse.com/cloud/clickhouse-observability-apps-waitlist?loc=blog-cta-3088-join-the-observability-apps-private-preview-sign-up)

---

## 总结

- **定位变化**：ClickHouse Observability 把「在 ClickHouse 上自己搭可观测性」变成「买一套跑在 ClickHouse 上的可观测性」。你只负责发 OTLP 数据和提问题，摄取、schema、存储、查询容量都由平台承担。
- **计费只有两个维度**：日志与链路按未压缩摄取体积（`$0.20/GB`），指标按 data point（`$0.10/百万`），Beta 期均五折，保留期 30 天。按 data point 而非 time series 收费，是为了让加维度不等于加钱。
- **Agent 是一等公民**：同一份遥测既有 UI 入口，也有 MCP 工具与 SQL 入口；预设工具覆盖高频动作，SQL 覆盖开放性问题，且生成出来的 SQL 可以人工检查。
- **关注自动扩缩与 schema 自适应**：这两项是 beta 期的主要改进方向，也是「不用你 sizing」这句承诺能否兑现的关键。
- **三条产品线并存**：全托管的 ClickHouse Observability 面向大多数团队；Managed ClickStack 转为 self-managed 选项（资源计价不变）；开源 ClickStack 继续作为底座。选哪条取决于你是否愿意用工程投入换更低的单位成本。
- **容易踩的坑**：Beta 期的 30 天保留期明显短于自管部署能配的 TTL，需要长期回溯的场景要提前规划；Observability Apps 生成的应用应在分享前检查它生成的 SQL，只读与权限继承能兜底，但兜不住「查错了东西」。
