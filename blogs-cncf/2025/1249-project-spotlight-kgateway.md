# Kgateway——面向 Kubernetes、AI 与 Agent 的下一代网关

> 原文标题：Kgateway – The Next-Gen Gateway for Kubernetes, AI, and Agents
> 原文链接：https://www.cncf.io/blog/2025/07/23/project-spotlight-kgateway/
> 发布日期：2025-07-23

---

## 核心要点

- Kgateway 的前身是 2018 年诞生的 Gloo，2024 年 11 月捐给 CNCF、改名为 kgateway，2025 年 4 月 1 日发布 v2.0.0，如今已有来自 6 个以上组织的 maintainer。
- 它把入口网关、API 网关、Istio ambient mesh 的 waypoint 三种角色统一到同一个 Envoy 数据面与 Gateway API 配置语言上，消除「南北向 + 东西向两套网关」的重复建设。
- v2.0.0 内置自研 MCP proxy，支持工具自动发现、单端点多路复用（MCP multiplexing）、多租户鉴权与全链路可观测性，后续将由 Rust 写的 Agent Gateway 取代。
- Inference Gateway 通过 Gateway API Inference Extension 做"推理感知路由"，读取 Prometheus 里的 LLM 队列深度与可用 GPU 显存来决定把请求发到哪个 Pod，而不是简单轮询。
- AI gateway 提供模型级 A/B 测试、灰度发布、故障切换、prompt 富化与 prompt 防护，把对 LLM 供应商的调用纳入统一的流量与安全策略。

## 导读

网关这个词在云原生里被用得很杂：入口网关管南北向流量，API 网关管鉴权和限流，服务网格里的 waypoint 管东西向的 L7 处理。过去这三类通常由三套不同产品实现，配置、可观测性和排障经验互不通用。Kgateway 的论点很直接——既然底下都是 Envoy、上面都是 Gateway API，就没必要分三套。文章先梳理传统云原生网络的三层角色，再讲清 kgateway 如何用一种控制面同时覆盖它们；随后进入 AI 场景，说明 LLM 流量为什么需要不同于 HTTP 的调度方式，以及 MCP、A2A 这类 Agent 协议对数据面提出了什么新要求。

---

Kgateway 对 CNCF 来说是新人，但对市场来说并不新：它 2018 年以「Gloo」的名字诞生，目标是在 Kubernetes 内提供现代化的 API 管理。在云原生从单体走向微服务的第一次大演进中，Gloo 积累了大量用户。到了 2025 年，又一次演进正在发生——用户正从 API 走向 Agent，新负载带来了新的连接需求。Kgateway 既继承了过往扎实的基础，也带来了创新，使它成为面向未来的网关选择：既能调用和托管 LLM，也能增强 agentic AI 的使用体验。

# 传统云原生网络

### Ingress

Ingress、边缘路由器或应用网关，是一种把流量路由到 Kubernetes 环境内服务的服务。（它可能直接从互联网可达，也可能由另一个企业网关转发过来。）

传统上，这类服务由一个同样叫 Ingress 的 Kubernetes 对象来管理，因此在 Kubernetes 语境里，「ingress」通常指的是这样一种 operator 配置：由控制面去配置一个硬件或软件代理服务器。这里的流量可以是 API 流量，也可以是网页、图片这类通用流量。

任何 ingress 方案都由三个主要组件构成：

- 控制面（control plane）
- 数据面（proxy server）
- 配置语言（configuration language）

Kubernetes Gateway API 这个项目的目标就是标准化配置语言，用一个可扩展的 API 在全行业取代旧的 Ingress API。

因此，各 ingress 项目的差异主要体现在数据面（Envoy、HAProxy、NGINX、Traefik 等）和控制面上。

Envoy 是云原生七层（L7）处理上面向未来的引擎：它从设计之初就是为这类用例打造的。Kgateway（当时的 Gloo）是最早采用 Envoy 的项目之一。

取决于控制面的实现方式，性能与可伸缩性可能有相当大的差异。Kgateway 的控制面是面向 Envoy 最快、经过最多实战检验的控制面之一，[反映变更更快，且占用更少的内存与 CPU](https://kgateway.dev/blog/design-kgateway-for-scalability/)。

### API 网关

API 网关是一种为 API 流量提供集中式网关能力的服务。随着面向服务架构在 2005–2015 年间流行起来，这个概念开始起飞，早期厂商主要面向跑在 Java 上的后端。随着 Kubernetes 与微服务流行，出现了提供与之集成的 API 网关能力的需求；这正是 Gloo 最初的用例。

在传统 ingress 之上，Kgateway 还支持许多 API 用例：

- **路由与聚合**：与 ingress 类似，把来自不同后端服务（包括 serverless 函数）的 API 暴露在单个端点、单个 API key 之后。
- **限流**：按身份、负载或成本等参数，限制可以调用某些 API 的用户数量。
- **安全**：提供认证与授权，以及 Web 应用防火墙能力。
- **日志与监控**：追踪并展示用量，为系统提供可见性，支撑 API 管理、调试和精确计费等用例。

这些进阶特性都以 Gateway API 扩展的形式实现，这意味着你可以使用一套一致、经过深思熟虑的 API，而永远不必"破窗"去直接配置 Envoy。

### 服务网格 waypoint

[Ambient mesh](https://ambientmesh.io/) 是 [Istio 服务网格](https://istio.io/)中新的无 sidecar 数据面模式。ambient mesh 的关键创新之一，是把 Istio 的功能拆成两个不同的层次：一个轻量、安全的 overlay 层（由专门构建的节点代理实现），以及一个七层处理层（由称为 waypoint 的 L7 代理实现）。ambient mesh 的设计有意让安全 overlay 层保持极轻、功能最少；而 L7 层则被设计成功能丰富、可插拔，让你可以用自己偏好的 L7 代理作为 waypoint。

Kgateway 是第一个可以作为 Istio 可插拔 waypoint 使用的项目。它构建在与 Istio waypoint 实现相同的 Envoy 引擎之上，但仍有差异点，使 kgateway 作为 waypoint 成为一个有吸引力的替代方案。

- 大多数 Istio 用户有两套完全不同的网关实现：用于入口（或"南北向"流量）的代理，以及用于内部服务间通信（或"东西向"流量——在传统模型中由 sidecar 代理网格实现）的代理。用 kgateway 同时承担两者，意味着两个方向的流量只有一套系统，管理和排障都更容易。配置（Gateway API）、可观测性、调试和运维体验都一致，从而降低维护多套网关方案的复杂度。
- Kgateway 为限流、header 操作、请求转换、外部认证与处理提供了一等的 API。这些特性中有许多是 Istio 参考 waypoint 实现做不到的。

[进一步了解如何用 Kgateway as a waypoint 扩展 ambient mesh](https://kgateway.dev/blog/extend-istio-ambient-kgateway-waypoint/)

## AI 用例

几乎在一夜之间，大语言模型（LLM）和生成式 AI 成了 API 的终极用例。对于需要与外部服务（比如云 API 或 OpenAI 这类 LLM 供应商）通信的应用来说，流量控制变得更加关键。在这种情况下，用 kgateway 作为 egress 网关可以帮助管理成本、API key 安全和缓存，同时确保敏感数据不外泄。

### 用 AI gateway 安全地使用 LLM

AI Gateway 通过提供统一的 API 接口，让开发者可以访问和消费来自多个 LLM 供应商的 AI 服务，从而释放开发者生产力、加速 AI 创新。你可以对发往 LLM 供应商的请求施加额外的流量管理、安全和弹性策略。这组策略让你能够集中地治理、保护、控制和审计对 LLM 供应商的访问。

kgateway 的 AI gateway 特性包括：

- **模型流量管理**：在两个或多个模型版本之间做 A/B 测试，把模型灰度发布给一部分请求，或者在主模型故障或不可用时切换到备用供应商
- **Prompt 富化**：预先配置和重构 system prompt 与 user prompt，抽取公共的 AI 供应商设置以便跨请求复用，按需动态追加或前置 prompt，并在单条路由级别覆盖默认设置
- **Prompt 防护**：确保与语言模型之间基于 prompt 的交互是安全的、恰当的、符合预期用途的。对 LLM 的输入输出做过滤、阻断、监控和控制，以过滤冒犯性内容、防止滥用，保障符合伦理的负责任 AI 使用

### 用 Inference Gateway 托管模型

与传统 Web 流量不同，AI 推理请求有独特的特性，使常规负载均衡技术效果打折。推理请求处理时间往往长得多，可能是分钟级而不是毫秒级，且载荷显著更大。单个请求就可能占满一整块 GPU，使调度决策的影响远大于标准 API 负载。有时请求需要在队列中等待，等前面的请求处理完。

为应对这些挑战，[Kubernetes Gateway API Inference Extension](https://gateway-api-inference-extension.sigs.k8s.io/) 引入了推理感知路由的 API，并在 Kgateway 中实现。Kgateway 不会把请求直接转给 Envoy 的负载均衡池，而是调用一个推理感知的端点选择扩展。该扩展通过监听 Prometheus 指标来评估模型服务实例的实时状态，考虑 LLM 队列深度和可用 GPU 显存等因素。基于这些实时指标，它为请求挑选最合适的模型服务 Pod，从而实现更好的资源利用率和更低的延迟。一旦路由决策确定，请求就被转发到选中的 Pod，响应以流式返回给客户端。

下图对比了传统负载均衡与推理感知路由的决策依据：

{{< figure src="/images/posts/cncf/1249-project-spotlight-kgateway/01-inference-routing.svg" caption="传统 Envoy 负载均衡按连接数或轮询把请求分给任一后端；推理感知路由先读取各模型服务实例的 Prometheus 指标（队列深度、GPU 显存），挑出最优 Pod 再转发，响应流式回传。" >}}

这种方式确保对 AI/LLM 模型的请求在可用 GPU 之间高效分布，避免特定实例过载，同时最大化整体系统性能。通过把推理感知逻辑引入路由层，Kubernetes 对延迟和 GPU 利用率的优化程度远超传统负载均衡或调度技术所能达到的水平。

[进一步了解推理扩展以及它们如何在 Kgateway 中实现](https://kgateway.dev/blog/deep-dive-inference-extensions/)

## 为 MCP 与 A2A 协议引入优化数据面

随着 Agentic AI 改变组织构建和交付应用的方式，组织面临的挑战是：要在碎片化环境中快速采用新技术和互操作协议，把 Agent 与工具连接起来。为加速 Agent 开发，需要能超越这快速变化格局的基础设施。

例如，[Model Context Protocol（MCP）](https://modelcontextprotocol.io/introduction)是一个开放协议，标准化了 LLM 应用如何连接各种外部数据源和工具。没有 MCP 时，你需要为 LLM 应用要访问的每个工具实现自定义集成。这种做法难以维护，且在需要扩展环境时会引发问题。有了 MCP，你可以显著加快、简化和标准化这类集成。

虽然 MCP 为 Agent 与工具之间的互操作提供了极好的基础，但在把 MCP 客户端与 MCP 工具服务器实现集成起来时，仍有需要解决的挑战。Kgateway v2.0.0 包含一个自研的 MCP proxy，解决了在保护、扩展和集成 MCP 客户端与工具服务器时的常见摩擦点，包括：

- **简化工具接入**：自动发现和注册 MCP 工具服务器；为开发者提供一个集中式的 MCP 工具注册表，覆盖位置各异的异构工具服务器
- **MCP 多路复用**：通过创新的 MCP multiplexing，用单个端点访问任意 MCP 工具，把由数千个工具组成的整个生态虚拟化成一个 MCP 工具服务器
- **保护 MCP 工具服务器实现**：为多租户消费提供一致的认证与授权控制
- **增强可观测性**：通过集中式的指标、日志和链路追踪，为所有工具调用提供对 AI Agent 与工具集成的深入洞察

kgateway 背后的团队已把 MCP proxy 扩展为 [Agent Gateway](https://agentgateway.dev/)，这是一个新的基于 Rust 的代理服务器，让你可以在任何环境中（包括裸金属、VM、容器和 Kubernetes）连接、发现、联邦和保护 Agent 到 Agent、Agent 到工具的通信。Agent Gateway 支持 MCP 和 [A2A](https://google.github.io/A2A/) 等流行的 Agent 协议，并能把既有 REST API 集成为 Agent 原生工具。与 Envoy 一样，Agent Gateway 可以用 xDS 控制面来配置，这使 kgateway 成为 AI 用例的理想控制面。对 Agent Gateway 的支持将在即将发布的版本中取代 MCP proxy。

## 从 Gloo 到 kgateway

今天，Gloo 作为 tier-0 应用运行在数千个生产环境中。你很可能每天都在用它而并不自知——仅在美国，就有数百万人在刷信用卡、点快餐或订购新 iPhone 时用到了 Gloo。

去年 11 月，我的同事 Idit 和 Keith [站在 KubeCon + CloudNativeCon 北美站的舞台上](https://www.youtube.com/watch?v=psZi_T1np4U)，宣布 Solo.io 有意把 Gloo 捐赠给 CNCF。TOC 很快[投票接受了这个项目](https://github.com/cncf/sandbox/issues/319)，项目更名为 kgateway，我们在 4 月 1 日发布了[首个 kgateway 主要版本](https://kgateway.dev/docs/reference/release-notes/#v200)（v2.0.0）——不是玩笑！

Gloo 现在是 kgateway 的下游，Solo 将继续在那里开发企业特性。我们已经有来自另外六个组织的 maintainer，并期待随着 kgateway 进入第八个年头的开发，有更多采用者和 maintainer 加入。我们最近接受了来自一位 kgateway 最终用户的[一项重要新特性——全局限流](https://github.com/kgateway-dev/kgateway/pull/11169)（谢谢 Mayowa！）

继续向前向上——南、北、东、西！

> 💡 **译注**：文中的"north-south / east-west"是网络流量的行业惯例说法：南北向指集群内外之间的流量（客户端 → ingress），东西向指集群内部服务之间的流量。Kgateway 的卖点正是让同一个 Envoy 数据面与控制面同时处理两个方向，而不是像多数 Istio 部署那样 ingress 用一套网关、服务间通信用另一套 sidecar 网格。

---

## 总结

1. **一个控制面，三种角色**：kgateway 同时承担 ingress、API gateway 和 Istio ambient waypoint。对已经用 Istio 的团队，这意味着一套 Gateway API 配置、一套可观测性、一套排障经验，而不是两套并存。
2. **数据面仍押注 Envoy**：差异不在代理本身，而在控制面——更快的配置下发、更低的内存与 CPU 占用，是它相对其他 Envoy 系 ingress 的实际竞争力。
3. **AI 流量改变了调度假设**：推理请求是分钟级、大载荷、可能占满整卡，轮询式负载均衡会让 GPU 空转或排队溢出。Inference Gateway 的解法是把"队列深度 + 可用显存"这两类实时指标接进路由决策。
4. **MCP 是 Agent 时代的"API 网关问题"**：工具数量多、位置分散、需要多租户鉴权，于是需要发现、注册、多路复用和统一审计——这正是 MCP proxy 在 v2.0.0 中解决的事。
5. **路线图上的换代**：MCP proxy 只是过渡，Rust 编写、支持 xDS、覆盖 MCP 与 A2A 的 Agent Gateway 会在后续版本接替它；选型时值得把这条迁移路径算进去。
