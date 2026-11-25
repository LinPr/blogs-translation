# 用 NGINX 和 OpenTelemetry 为 AI agent 画一条网络边界

> 原文标题：Network boundary for AI agents using NGINX and OpenTelemetry
> 原文链接：https://www.cncf.io/blog/2026/07/08/network-boundary-for-ai-agents-using-nginx-and-opentelemetry/
> 发布日期：2026-07-08
> 原文作者：Marko Sluga（F5）

---

## 核心要点

- 起因很朴素：KCD 上有人直说「不会把 agent 放进我的网络，因为我们不知道它到底干什么」——而这正是网络边界要回答的问题。
- 方案不引入新基础设施，只用两个成熟组件：**NGINX 做流量控制面，OpenTelemetry 做审计面**；同一台 NGINX 对入向是反向代理并终结 TLS，对出向是正向代理，agent 每个请求必经此处。
- 边界的强制性来自架构而非约定：用 `iptables` 规则丢弃其余所有出向流量，于是不存在第二条路径。
- NGINX 原生 OpenTelemetry 模块为每个请求产出 OTEL span，可由 Collector 落成审计日志，或送进 Jaeger、Grafana、SIEM。
- 验证环境是单节点 Kubernetes，同 namespace 内跑四个负载：NGINX、Ollama、OpenClaw、OpenTelemetry Collector，跑在一块消费级 NVIDIA GPU 上。
- 边界只控制网络行为、不理解 agent 意图；它必须作为纵深防御的一层，与身份、策略、运行时安全、应用级 guardrail 并用。

## 导读

这是一篇动手型短文：一位 F5 工程师因为听到「不敢让 agent 上网」的抱怨，做了一个把 agent 出入流量都夹在 NGINX 里的实验。核心思路是把两个已经存在的开源件拼起来——正向/反向代理负责「能不能出去、能去哪」，OpenTelemetry span 负责「出去干了什么、可追溯」。它在单节点 Kubernetes 上用 NGINX + Ollama + OpenClaw + Collector 跑通，并用 iptables 兜住旁路。文章同样诚实地写清了局限：管得住网络，管不住意图。读者能拿到的是可直接复刻的架构骨架与配置位置。

---

最近在一场 KCD 上，我和一位参会者聊起 OpenClaw，他说不会把 agent 放进自己的网络，因为「我们不知道那东西到底干什么」。这让我想了很久：agentic 自主性有巨大潜力去自动化过去需要人做的事，但同时这种能力也带来了新的运维与安全挑战。这促使我启动一个业余项目，为 AI agent 造一条网络边界。

你可能会想，这不就是 guardrail 存在的理由吗？理解 agent 意图以影响其生成确实重要，但对 agent 使用的工具进行网络访问控制同样必要。强制执行网络流量的安全策略是基本功，市面上已有很多方案可用。

那如果造一条**同时具备强制性与可观测性**、又不需要引入全新基础设施的网络边界呢？答案出乎意料地简单：用两个在云原生环境里已经很常见的成熟开源组件——NGINX 作为流量控制面，OpenTelemetry 作为审计面。它们让我们既能获得可观测性，又能造出一条高效的边界，在其中实施细粒度、应用感知的流量整形规则。

下图是请求流的两个方向：

{{< figure src="/images/posts/cncf/1531-network-boundary-for-ai-agents-using-nginx-and-opentelemetry/01-boundary.svg"
    caption="同一台 NGINX 两侧夹住 agent：入向作为反向代理终结 TLS 并转发请求，出向作为正向代理承载每一个外部调用；iptables 丢弃其余所有 egress，使「没有第二条路」成为架构属性。每个请求在此产生 OTEL span，由 Collector 落到审计日志或送进 Jaeger / Grafana / SIEM。" >}}

因为 NGINX 处在流量的两侧：对入向流量它扮演反向代理角色，终结 TLS，并把请求转发给 agent；对出向流量，同一个实例充当正向代理，agent 的每个请求都必须经过它。我们可以用 `iptables` 规则控制流向，丢弃其余所有出向流量，这样就不存在第二条路径。这让边界成为架构的属性，而不是一个我们指望应用自觉遵守的策略。

NGINX 原生的 OpenTelemetry 模块让我们为每个请求产出 OTEL span。现在我们用工具链本来就懂的格式获得了流量可观测性，可以把用户交互与 agent 代其发起的外部调用关联起来。OpenTelemetry Collector 可以把这些 span 持久化为审计日志，也可以把它们送入 Jaeger、Grafana 或 SIEM 平台这类可观测性与安全工具。

> 💡 **译注**：为什么强调「边界是架构属性，而非策略」？guardrail 与应用内策略的共性是：它们运行在被约束对象同一侧，agent 若能改写自己的配置、换一个 HTTP client、或直接调用底层 socket，就可能绕开。而把出口封在 iptables 这一层，绕过它的成本等于攻破节点网络栈——这是「默认拒绝 + 唯一出口」的网络分段思路，和我在受限环境里强制走代理的做法完全一致。代价是它只管得到 L3/L4 与可解析的 L7，管不到加密隧道里的语义。

## 验证这个想法

为验证设计，我部署了一个单节点 Kubernetes 集群，在同一个 namespace 里运行四个负载：NGINX、Ollama、OpenClaw 和一个 OpenTelemetry Collector。

我们的实例配了一块消费级 NVIDIA GPU，但这个设计可以照搬到很广的平台范围内，从边缘设备到企业级 AI 基础设施。只要它能跑 Kubernetes 负载，这个模式就适用。

收集到的 OTEL span 提供了足够的信息，让我们开始建立规则，对 OpenClaw 实例可访问的源内容实施更细粒度的控制。

## 为什么是现在

云原生生态在认证、准入控制、运行时威胁检测、可观测性等方面已有成熟工具。仍在演进的是那些可复用的模式——用来界定并审计自主 AI 负载的**出向**网络行为。

用 NGINX 和 OpenTelemetry，我们造出了一个基于开放标准、可在 Kubernetes 上用熟悉的运维工具部署的 AI agent 边界。虽然这个实现用 NGINX 作为执行点，类似模式也可以用其他代理技术、服务网格 egress gateway 或网络策略方案来实现。

## 局限与后续工作

这个方案聚焦于控制和观测网络行为，而不理解 agent 意图。限制 agent 能跟谁通信，并不保证它的决策正确或安全。

此外，基于代理的强制执行又引入了一个必须被保护和监控的运维组件。与任何网络控制一样，它应被视为更广泛纵深防御策略中的一层，与身份、策略、运行时安全和应用级 guardrail 并列。

后续工作将聚焦探索网络层控制如何与自主系统更高层的治理机制互补。

如果你想自己试这个部署，可以看 OpenClaw Network Boundary 仓库，里面有部署到 Kubernetes 的代码。

## 关于 NGINX、NGINX Ingress Controller 与 NGINX Gateway Fabric

现在你可能会想：本文介绍的 [NGINX](https://github.com/nginx/nginx) 能力与你自己的部署是什么关系？你可能在跑 [NGINX Ingress Controller](https://github.com/nginx/kubernetes-ingress)（NIC），或者已经迈出 Kubernetes Gateway API 那一大步、在跑 [NGINX Gateway Fabric](https://github.com/nginx/nginx-gateway-fabric)（NGF）。NIC 和 NGF 会随着时间继承核心 NGINX 代理中发布的功能，正向代理正是其中之一。NGINX Ingress Controller 和 NGINX Gateway Fabric 的开发团队每天都在跟踪这些更新、缩小差距。

AI 的世界充满可能性。如果你有兴趣和我们一起探索这个世界，欢迎加入 [NGINX 社区](https://community.nginx.org/)。NIC 和 NGF 也有定期的社区电话会，你可以与维护者交流、提问、提出想法。NIC 社区电话会[在这里](https://community.nginx.org/n/nginx-ingress-controller-community-call/165)报名，NGF 社区电话会分 [AMER](https://community.nginx.org/n/nginx-gateway-fabric-community-calls-amer-hours/9066) 和 [EMEA](https://community.nginx.org/n/nginx-gateway-fabric-community-calls-emea-hours/9081) 两个时区。

---

## 总结

- **这套方案的价值在「复用」而不是「新建」。** NGINX 和 OpenTelemetry 在多数云原生环境里已经存在，边界只是把它们重新组合，因此落地成本主要是配置而非采购与迁移。
- **强制点必须只有一个。** 反向代理管入向、正向代理管出向、iptables 兜住旁路——三者构成一条唯一通路。如果还留着第二条出网路径（比如允许直连、或 pod 用 hostNetwork），边界就退化成「建议」。
- **span 让边界从「禁止」变成「可回答」。** 有了逐请求的 OTEL span，你能回答「这个 agent 在几点访问了哪个域、为完成哪次用户交互」；这正是事后审计与规则调优的输入，也让 `Jaeger` / `Grafana` / `SIEM` 的既有能力直接复用。
- **它不理解意图，所以不能单独使用。** 限制通信对象不保证决策正确；必须与身份、策略、运行时安全、应用级 guardrail 叠加成纵深防御。
- **代理本身也是被攻击面。** 引入代理就多了一个要加固、要监控、要高可用的组件；把它当成「多加一层」而不是「免费获得安全」来规划。

