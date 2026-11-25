# 把 SaaS 可观测性做对

> 原文标题：SaaS observability done right
> 原文链接：https://www.cncf.io/blog/2023/06/02/saas-observability-done-right/
> 发布日期：2023-06-02
> 原文作者：Dotan Horovits

---

## 核心要点

- SaaS 的四大成功要素——**频繁发布 + fail-fast、自下而上的 PLG、按量计费、服务可用性与性能**——每一个都直接依赖可观测性才能被度量。
- 按量计费（consumption-based pricing）是 SaaS 模式流行的关键，但它要求跨多个 KPI 做**用量计量**（消息数、摄入流量 MB、API 调用量），没有计量就没有定价。
- 可观测性要覆盖**用户旅程的每个接触点**：前端（Mixpanel / Amplitude / Heap）、API（Kong / Apigee / Moesif）、客户数据整合（Segment / mParticle / RudderStack）、后端（Prometheus / Elasticsearch / Jaeger）。
- 自下而上的模型没有销售逐单谈价，**公开定价只能靠用量数据来调**；对 PLG 公司来说，这是数据驱动定价的唯一抓手。
- SaaS 天然比本地部署更易受云厂商故障波及，因此可用性与性能监控、明确的 SLO（部分还绑定合同 SLA）是必备项，而非加分项。

## 导读

这是一篇播客对谈整理稿，主题是「SaaS 公司到底需要什么样的可观测性」。作者把 SaaS 的业务特征逐一拆开，指出每一个特征背后都对应一类遥测数据：快速迭代需要对发布管线和用户行为做观测，PLG 需要看免费用户的参与度与转化，按量计费需要精确的用量计量，云端托管则需要对可用性和性能有先发发现能力。随后文章按接触面给出工具分层——前端、API、客户数据平台、后端——并说明它们各自解决什么问题。适合 SaaS 创始人、产品经理和负责站点可靠性的工程师对照自查。

---

*SaaS（software as a service，软件即服务）*是当今许多企业的通用模式。就连 Cisco、Microsoft 这样的老牌巨头，也在战略性地把软件产品转向 SaaS 与订阅收入模型（想想 Office 从买断的 Office 迁移到 Office365）。

这些 SaaS 企业需要敏捷性，才能快速行动并保持竞争力。这意味着 IT 栈的敏捷，也意味着业务模型的敏捷，以支撑自下而上的 GTM（go-to-market）和产品驱动增长（product-led growth，PLG）。*可观测性*就是让 SaaS 组织做到这一点的眼睛、耳朵和传感器。

这是我在一期 [OpenObservability Talks](https://anchor.fm/openobservability/episodes/SaaS-Observability-Done-Right---OpenObservability-Talks-S2E08-e1d14q7) 中与 Aviad Mizrachi 讨论的话题。Aviad 是 Frontegg 的 CTO 兼联合创始人，这家创业公司为 SaaS 公司提供用户管理工具，让它们能构建自己的服务（如果你喜欢递归模式，可以理解为一个 SaaS-as-a-Service 平台）。

本文会看一个成功 SaaS 由哪些要素构成、需要什么样的可观测性来支撑这些要素，以及为此推荐的 SaaS 技术栈。无论你是创始人、产品经理、工程师还是 UX 设计师——这篇都是写给你的。

本期对谈的视频：[SaaS Observability Done Right — OpenObservability Talks S2E08](https://www.youtube.com/embed/ZcneTMeBPeg?start=400&enablejsapi=1&origin=https%3A%2F%2Flogz.io)。

## SaaS 的成功驱动因素：自下而上、产品驱动增长、自助服务、敏捷、可靠

我们来看看一个成功的 SaaS 需要哪些要素，以及支撑每个要素所需的可观测性：

### 带有 fail-fast 心态的频繁发布

创业公司必须跑得快。它们要尽快搭出 beta 版本推给用户，然后监控用户活动，以精益创业的方式做调整。这种敏捷性至关重要，它带来高发布频率，以及用数据驱动的方式分析用户旅程。而采集和分析这些数据，正是*可观测性*发挥作用的地方，在保障软件[发布流水线](https://betanews.com/2022/01/26/overcoming-observability-challenges/)本身这件事上同样如此。

### 自下而上与产品驱动增长策略

许多创业公司选择自下而上的模式。Slack 或 Zoom 就是例子。自下而上、产品驱动增长意味着购买决策的达成过程中没有销售人员参与。良好的自助体验让个人能够自行注册并试用产品，随后产品驱动的体验帮助他们快速找到与自身用例契合的价值，并把它最大化。

确保这种自助的、应用内的体验以及向付费的转化，让*可观测性*对创业公司创始人来说更加关键——他们需要据此分析自己的 PLG 表现，正如 Mizrachi 所说：

> 「作为创始人，我需要搞清楚：谁是我的 freemium 用户？他们的参与度如何？我预计他们多快会转化付费？还是说他们会永远是免费用户？」

### 按使用量计费

另一个重要因素是消费驱动的定价，正是它让 SaaS 模式如此流行。你用什么就付什么，就这么简单。但支撑这个模型并不简单，因为它要求应用内跨多个 KPI 做广泛的用量计量——是已发送消息数、摄入流量的 MB 数，还是 API 调用量，取决于产品和用法。

对这些用量数据的可观测性，还能帮助自下而上的 SaaS 公司确定并调整其公开定价（与自上而下的业务不同，你没有销售代表去为每笔交易松动价格）。

### 服务可用性与性能

由于 SaaS 是从云端交付的产品，它更容易受到服务中断的影响。看看近期的 [AWS 故障](https://horovits.medium.com/retrospect-on-the-aws-outage-and-resilient-cloud-based-architecture-cc513a32747)就知道了，它把 Slack、Hulu 这样知名的 SaaS 公司一起拖下水。Mizrachi 分享了公司如何使用 [Frontegg](https://frontegg.com/) 的服务为自家产品提供登录能力：

> 「如果我们挂了，我们的客户以及客户的客户就都无法登录他们的产品……可观测性对我们来说至关重要，因为我们必须比客户更早知道出了问题。」

但这远不止于可用性。人们已经习惯了令人愉悦的用户体验，并期待 SaaS 应用的响应速度能像本地部署应用一样。他们并不真的关心你的产品托管在遥远的数据中心、也不关心由此带来的网络延迟或抖动。

这意味着对系统与底层基础设施做可用性、性能监控，是 SaaS 可观测性的一条准则；公司会有非常明确的 SLO（service level objectives，服务等级目标）来追踪最终用户体验，有些甚至与合同中的 SLA（service level agreement，服务等级协议）挂钩。

## 推荐的 SaaS 工具与可观测性类型

既然已经理解了 SaaS 的关键要素，我们来看看需要哪些类型的可观测性。

下图把同一条用户旅程映射到四类可观测性切面：

{{< figure src="/images/posts/cncf/418-saas-observability-done-right/01-four-planes.svg"
    caption="SaaS 可观测性的四个切面：同一条用户旅程在 UI、API、事件汇聚与后端遥测上留下不同形态的数据，需要分别采集再汇合分析。" >}}

### 前端可观测性

理解用户如何通过 UI（user interface）与你的产品交互至关重要。*Mixpanel*、*Amplitude* 和 *Heap* 这类 SaaS 用户分析工具可以帮助追踪这一点，并提供重要的数据与洞察。这类工具在产品经理和 UX 设计师中广泛使用。

通过工具如 *Hotjar*、*Fullstory* 或 *Smartlook* 观察单个用户会话（无论录制还是实时），你能对 UI 交互获得更深的洞察；但这些手段相当耗时，通常需要人工去分析会话或热力图。

### API 可观测性

对于开发者平台，用户与产品的大部分互动不是通过 UI，而是以程序化的方式发生的。PaaS（Platform as a Service）产品为用户提供丰富的 API 套件，这些 API 需要被监控，以收集分析数据、理解用户旅程——就像我们对 UI 交互所做的那样。

许多 SaaS 公司使用 *Amazon API Gateway*、*Kong* 和 *Apigee*（现属 Google Cloud）这类 API 管理工具来加速 API 的开发与搭建。API 管理类 SaaS 通常内置 API 分析能力，可以提供这种可观测性。即使没有使用完整的 API 管理工具，像 *Moesif* 这样的服务也能为你的 API 及其客户端交互提供监控。

### 客户数据整合

从如此多的来源接收并整合客户数据可能成为挑战。*Segment*、*mParticle* 和 *RudderStack* 这类客户数据平台（Customer Data Platform，CDP）帮助从各个来源采集和聚合事件数据，并发送给不同的下游工具来分析用户行为。你还可以对采集到的事件做增强，附加上下文信息，比如账号 ID 或类别。这些 SaaS 产品让构建这类数据管道变得容易，而且不需要数据工程方面的专业知识。

### 后端可观测性

开发者、DevOps、SRE 和系统管理员需要监控 IT 系统，确保基础设施与应用代码的可用性、性能以及正确工作。对云原生环境，流行的技术栈基于[开源工具](https://logz.io/blog/open-source-for-better-observability/)：*Prometheus* 做指标监控，*Elasticsearch* 及其开源分支 *OpenSearch* 做日志管理，*Jaeger* 做分布式追踪。

与客户数据类似，跨不同信号类型和 IT 系统整合并关联 IT 遥测数据也是一项挑战。[Logz.io](https://logz.io/) 把这些开源工具作为[统一可观测性](https://logz.io/platform/) SaaS 平台来提供，不仅省去你自己部署开源的麻烦，还能跨不同工具整合并关联数据。

## 最后几点

构建一个成功的 SaaS，需要在用户旅程的各个环节、在多个接触点与接口上都有良好的可观测性。市面上有许多 SaaS 平台可以帮助搭建这类能力：生成并采集原始数据，以及聚合与分析数据。

如果你想了解更多，可以在播客应用中收听 *OpenObservability Talks: SaaS Done Right* 这一期：

- [Spotify](https://open.spotify.com/episode/0FNFdDJRRm21ZtwbzbPyHy)
- [Apple Podcasts](https://podcasts.apple.com/gb/podcast/saas-observability-done-right-openobservability-talks/id1521240652?i=1000549583456)
- [Spotify for Podcasters](https://podcasters.spotify.com/pod/show/openobservability/episodes/SaaS-Observability-Done-Right---OpenObservability-Talks-S2E08-e1d14q7)

> 💡 **译注**：为什么文章把「按量计费」和可观测性绑得这么紧？因为在这个模型里，计费不再是一次性授权，而是由应用侧持续产生的事件流决定：一条消息、1 MB 日志、一次 API 调用都要被计量、聚合、去重并对齐到账期。计量链路本身就是一条采集与聚合管道，它的准确性和延迟直接变成收入和账单争议——这就是「用量数据的可观测性 = 定价能力」的原因。

## 总结

- **可观测性是 SaaS 业务模型的基础设施，不只是运维工具。** PLG 的转化判断、按量计费的计量、SLO/SLA 的兑现，都建立在遥测数据之上。
- **漏掉任一接触点，用户旅程就是断的。** 只看后端指标看不到 UI 里的流失，只看前端埋点解释不了 API 侧的错误；四个切面必须能按会话/租户关联起来。
- **免费用户与付费用户要分开看。** 自下而上的模型里，freemium 群体的参与度是转化预测的先行指标，需要独立的产品分析口径。
- **API 优先的产品要优先做 API 可观测性。** 开发者平台的「用户旅程」发生在 API 调用里，UI 分析工具在这类产品上几乎失效。
- **SaaS 的可用性风险是外生的。** 云厂商故障会直接变成你的故障，所以除了自身 SLO，还要能快速判断「是我的问题还是上游的问题」。
