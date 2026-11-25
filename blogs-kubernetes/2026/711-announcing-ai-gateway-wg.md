# 宣布 AI Gateway 工作组正式成立

> 原文标题：Announcing the AI Gateway Working Group
> 原文链接：https://kubernetes.io/blog/2026/03/09/announcing-ai-gateway-wg/
> 发布日期：2026-03-09
> 原文作者：Keith Mattix、Nir Rozenbaum、Morgan Foster、Flynn

---

## 核心要点

- Kubernetes 社区成立新的 AI Gateway Working Group（[wg-ai-gateway](https://github.com/kubernetes-sigs/wg-ai-gateway)），把「AI 流量的网关策略」从各家实现的自定义配置收敛为跨项目标准。
- AI Gateway 不是新产品品类，而是「实现 Gateway API 规范 + 针对 AI 工作负载增强」的一类网关基础设施，核心能力包括基于 token 的限流、推理 API 的细粒度访问控制、载荷检查与 AI 专属协议支持。
- 目前有两份主要提案：payload processing 提案（第 7 号）负责对完整 HTTP 请求/响应体做检查与转换，egress gateways 提案（第 10 号）负责安全地把流量路由到集群之外的外部 AI 服务。
- 工作组的产出定位是「为各 SIG 及其子项目提交方案」，而不是直接往 Kubernetes 核心 API 里塞东西；首批实现已经在多个 gateway 项目里开始落地。
- 与 SIG Network 的协作重点是 Gateway API 增强，因此这套标准最终会长在 Gateway API 的 listener / route / backendRef 模型之上，而不是另起一套 API。
- WG 每周四 EST 下午 2 点开例会，Slack 频道 `#wg-ai-gateway`，2026 年 KubeCon + CloudNativeCon Europe（阿姆斯特丹）有专场分享。

## 导读

AI 工作负载对网关提出的要求，和传统 Web 流量很不一样：要按 token 而不是按请求数限流，要能看懂请求体里的 prompt 才能做语义路由和护栏，还要能把推理请求安全地转发到集群外的 OpenAI、Vertex AI、Bedrock。这些需求此前散落在各家网关产品的私有配置里，用户一旦选定实现就很难迁移。这个新成立的工作组要把它们变成标准提案，而标准的技术核心只有三个词：可组合、可插拔、有序处理——顺序错了，语义就错了。

---

Kubernetes 社区包含多个 Special Interest Group（SIG）与 Working Group（WG），它们推动有兴趣的贡献者在重要议题上展开讨论。今天，我们很高兴宣布 [AI Gateway Working Group](https://github.com/kubernetes-sigs/wg-ai-gateway) 成立——这是一个新举措，聚焦于为 Kubernetes 环境中支撑 AI 工作负载的网络基础设施制定标准与最佳实践。

## 什么是 AI Gateway？

在 Kubernetes 语境下，*AI Gateway* 指的是网络网关基础设施（包括代理服务器、负载均衡器等），它通常实现 [Gateway API](https://gateway-api.sigs.k8s.io/) 规范，并针对 AI 工作负载增加了增强能力。AI Gateway 并不是在定义一个独立的产品品类，而是描述这样一类基础设施：它被设计用来对 AI 流量施加策略，包括：

- 针对 AI API 的基于 token 的限流。
- 针对推理 API 的细粒度访问控制。
- 载荷检查（payload inspection），支撑智能路由、缓存与护栏（guardrails）。
- 对 AI 专属协议与路由模式的支持。

> 💡 **译注**：为什么这个工作组选择「Gateway API + 增强」来定义 AI Gateway，而不是另造一套 API？因为 AI 流量与传统流量的差异不在转发语义（还是 HTTP/gRPC 的 L7 转发），而在策略层：要读得到 body 才能按 prompt 做路由和过滤，要按 token 计数才能公平计费，要理解模型名才能做后端选择。这些能力附着在 Gateway API 已有的 listener / route / backendRef 模型上做增量扩展，现有实现（Envoy Gateway、Istio、agentgateway 等）就能平滑演进；代价是短期内这些能力只能以各实现的扩展字段或 CRD 形式存在，因此 WG 的首要交付物是「提案与标准」，而不是立刻把字段推进上游 API。

## 工作组章程与使命

AI Gateway Working Group 在一份明确的 [charter](https://github.com/kubernetes/community/blob/master/wg-ai-gateway/charter.md) 之下运作，使命是为 Kubernetes 的各 Special Interest Group（SIG）及其子项目提出方案。其主要目标包括：

- **标准制定**：为 Kubernetes 中的 AI 工作负载网络创建声明式 API、标准与指导。
- **社区协作**：围绕 AI 基础设施的最佳实践推动讨论、建立共识。
- **可扩展架构**：确保 AI 专属网关扩展具备可组合性、可插拔性与有序处理能力。
- **基于标准的路线**：构建在既有的网络基础之上，把 AI 专属能力叠加在成熟标准之上。

## 活跃提案

WG AI Gateway 目前有多份 [活跃提案](https://github.com/kubernetes-sigs/wg-ai-gateway/tree/main/proposals)，针对 AI 工作负载网络中的关键挑战：

### 载荷处理

[payload processing 提案](https://github.com/kubernetes-sigs/wg-ai-gateway/tree/main/proposals/7-payload-processing.md) 回应了 AI 工作负载对「检查并转换完整 HTTP 请求与响应载荷」的关键需求。它使以下能力成为可能：

#### AI 推理安全

- 防御恶意 prompt 与 prompt injection 攻击。
- 对 AI 响应做内容过滤。
- 对 AI 流量做基于签名的检测与异常检测。

#### AI 推理优化

- 基于请求内容的语义路由。
- 智能缓存，降低推理成本、改善响应时间。
- 集成 RAG（Retrieval-Augmented Generation）系统以增强上下文。

该提案为声明式的载荷处理器配置、有序处理流水线以及可配置的失败模式定义了标准——这些对生产级 AI 工作负载部署都是必需的。

### 出口网关

现代 AI 应用越来越依赖外部推理服务，无论出于使用专用模型、做故障转移，还是优化成本的考虑。[egress gateways 提案](https://github.com/kubernetes-sigs/wg-ai-gateway/tree/main/proposals/10-egress-gateways.md) 旨在为「安全地把流量路由到集群之外」定义标准。关键特性包括：

#### 外部 AI 服务集成

- 安全访问云端 AI 服务（OpenAI、Vertex AI、Bedrock 等）。
- 为第三方 AI API 提供托管式认证与 token 注入。
- 区域合规与故障转移能力。

#### 高级流量管理

- 面向外部 FQDN 与服务的 backend resource 定义。
- TLS 策略管理与证书颁发机构（CA）控制。
- 跨集群路由，用于集中式 AI 基础设施。

#### 我们要解决的用户故事

- 平台运维者对外提供受管的外部 AI 服务访问入口。
- 开发者需要跨多个云厂商的推理故障转移。
- 合规工程师对 AI 流量执行区域限制。
- 组织把 AI 工作负载集中到专用集群上。

## 即将到来的活动

### KubeCon + CloudNativeCon Europe 2026，阿姆斯特丹

AI Gateway 工作组的成员将在阿姆斯特丹的 [KubeCon + CloudNativeCon Europe](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 上演讲，讨论 AI 与网络交汇处的问题，包括工作组的活跃提案，以及 AI gateway 与 Model Context Protocol（MCP）、agent 网络模式的交叉点。
该场次会展示 AI Gateway 工作组的提案如何为下一代 AI 部署与通信模式提供所需的基础设施。
场次还会覆盖塑造 WG 路线图的初始设计、早期原型与新兴方向。
更多细节见我们的场次：

- [AI'm at the Gate! Introducing the AI Gateway Working Group in Kubernetes](https://kccnceu2026.sched.com/event/2EF5t/aim-at-the-gate-introducing-the-ai-gateway-working-group-in-kubernetes-morgan-foster-nir-rozenbaum-red-hat-shachar-tal-palo-alto-networks?iframe=yes&w=100%&sidebar=yes&bg=no)

## 参与进来

AI Gateway Working Group 体现了 Kubernetes 社区对标准化 AI 工作负载网络的承诺。随着 AI 在现代应用中日益不可或缺，我们需要健壮、标准化的基础设施来支撑推理工作负载的独特需求，同时维持 Kubernetes 用户所期待的安全、可观测性与可靠性水平。
我们的提案目前正在积极开发中，各 gateway 项目已开始实现。我们正与 SIG Network 紧密合作推进 Gateway API 的增强，并与更广泛的云原生社区协作，确保标准能满足真实的生产需求。

无论你是 gateway 实现者、平台运维者、AI 应用开发者，还是仅仅对 Kubernetes 与 AI 的交集感兴趣，我们都欢迎你的意见。工作组遵循开放的贡献模式——你可以审阅我们的提案、参加每周例会，或在我们的 GitHub 仓库发起讨论。
了解更多：

- 访问工作组的伞形 [GitHub 仓库](https://github.com/kubernetes-sigs/wg-ai-gateway)。
- 阅读工作组的 [charter](https://github.com/kubernetes/community/blob/master/wg-ai-gateway/charter.md)。
- 参加每周四 EST 下午 2 点的[周会](https://docs.google.com/document/d/1nRRkRK2e82mxkT8zdLoAtuhkom2X6dEhtYOJ9UtfZKs)。
- 在 [Slack（#wg-ai-gateway）](https://kubernetes.slack.com/messages/wg-ai-gateway) 上联系工作组（邀请入口见 <https://slack.k8s.io/>）。
- 加入 AI Gateway [邮件列表](https://groups.google.com/a/kubernetes.io/g/wg-ai-gateway)。

Kubernetes 中 AI 基础设施的未来正在今天被建造，加入我们，了解你可以如何贡献，并帮助塑造 Kubernetes 中 AI 感知网关能力的未来。

---

## 总结

- **定位**：AI Gateway = Gateway API 的实现 + AI 专属策略能力（token 限流、推理访问控制、载荷检查、AI 协议支持），目标是让这些能力有共同语义，而不是再造一个产品品类。
- **两份关键提案**：payload processing（读 body、做有序处理流水线、定义失败模式）解决「看得见」的问题；egress gateways（外部 FQDN backend、TLS 策略、跨集群路由）解决「出得去」的问题。
- **技术基调**：章程里的「可组合、可插拔、有序处理」意味着载荷处理被设计成一条可声明顺序的处理器链——这与 Envoy 的 filter chain 同源思路，顺序错了语义就错了，所以「有序」被单列为一条目标。
- **落地节奏**：提案仍在开发中，实现已经开始分散到各个 gateway 项目；短期内用户要依赖具体实现的扩展配置，长期才会收敛到上游标准。
- **参与方式**：GitHub 仓库提 issue/PR、周四 EST 14:00 周会、Slack `#wg-ai-gateway`、邮件列表，四条路都开着。
