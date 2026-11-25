# Splunk 的全方位网络安全实践

> 原文标题：Comprehensive network security at Splunk
> 原文链接：https://www.cncf.io/blog/2023/04/17/comprehensive-network-security-at-splunk/
> 发布日期：2023-04-17
> 原文作者：Bernard Van De Walle（Splunk）、Mitch Connors（Aviatrix）

---

## 核心要点

- Splunk Cloud 的 Kubernetes 基础设施跑在 **35+ 个** AWS 与 GCP 全量复制集群上，安全靠 AWS、Kubernetes、Istio、Envoy、Aviatrix 五层叠加实现。
- 每个集群用 **"cookie cutter VPC"** 模式：独立的 Pod/Node 私网子网、公网子网、集群间内网子网，各集群 Pod 与 Node 完全隔离，同时避免多集群下的 RFC 1918 私网地址耗尽。
- L3/L4 靠 Network ACL、Security Group 与 Aviatrix 的分段（按域）实现；Kubernetes 层用 **Validating Webhook** 拦截不安全对象、用 `NetworkPolicy` 限制 Pod 互访。
- L7 用 Istio 注入 Envoy sidecar 做**全网 mTLS**，应用发出的是明文 HTTP，加密对应用完全透明。
- 团队写了一个 controller 作为抽象层，一键生成 VirtualService、DestinationRule、Gateway、证书与 DNS——同时保留直接配置的逃生通道。
- 已知痛点很具体：sidecar 数量与 Pod 数量 1:1、单应用无法单独调 sidecar 资源、必须重启 Pod 才能生效；**Istio Ambient 模式**（1.18 进入 Alpha）被视为解法。

## 导读

大多数关于服务网格安全的文章只讲「某个工具能做什么」，这篇讲的是一套五层工具叠起来之后，一个请求究竟怎么被逐层检查。作者来自 Splunk 与 Aviatrix，把 VPC 设计、Kubernetes 准入控制、Istio 的 mTLS 与 ExtAuthZ、以及抽象控制器的作用串成了一条完整的链路。最有价值的是「Pain Points」那一节：它把 sidecar 模式的资源浪费、升级必须重启、注入的「魔法」讲得很直白，也解释了 Istio 为什么要做 ambient 模式。如果你的集群也在用 sidecar 做 mTLS，这一节基本就是你的运维日常。

---

市面上有几十种用于保护网络的工具，很容易找到教程和演示，说明这些单一工具如何通过为流量加上身份、策略和可观测性来让网络更安全。但不太清楚的是：这些工具如何协同起来，在生产环境中为网络提供全面保护？你需要多少种工具？网络什么时候才算「足够安全」？

本文探讨 Splunk 用于保护其 Kubernetes 网络基础设施的工具与实践，从 VPC 设计与连通性开始，一路向上到基于 HTTP 请求的安全。在此过程中，我们会看到为云原生技术栈提供全面网络安全究竟需要什么、这些工具如何互操作，以及其中哪些还有改进空间。Splunk 使用多种工具来保护其网络，包括：

- AWS 能力
- Kubernetes
- Istio
- Envoy
- Aviatrix

下图是这套分层的全貌，后文会逐层展开：

{{< figure src="/images/posts/cncf/374-comprehensive-network-security-at-splunk/01-defense-layers.svg"
    caption="Splunk 的分层防御：网络层只认地址，Kubernetes 层管准入与连通性，L7 层才认身份——每一层都在补别层的短板。" >}}

## Splunk 的用例背景

Splunk 是一家技术公司，提供一个用于收集、分析和可视化各类来源数据的平台。它主要通过一个 Web 风格的界面，对机器生成的大数据进行搜索、监控和分析。Splunk Cloud 是一项把 Splunk 内部基础设施迁移到云原生架构的计划。今天，Splunk Cloud 由遍布全球各区域的 **35 个以上**位于 AWS 与 GCP 的全量复制集群组成。

## 保护 L3/L4：AWS、Aviatrix 与 Kubernetes

在 Splunk Cloud，我们采用一种叫"cookie cutter VPC"的模式：每个集群都有自己的 VPC，其中包含完全相同的私网子网（用于 Pod 与 Node IP）、一个用于与公网之间进出流量的公网子网，以及一个用于集群间通信的内网子网。这样不同集群的 Pod 与 Node 彼此完全隔离，同时集群之外的流量可以在公网与内网子网上被施加特定规则。此外，这种模式在使用大量集群时避免了 RFC 1918 私网地址耗尽的可能。

在每个 VPC 内，Network ACL 与 Security Group 用来把连通性限制到绝对必要的范围。举例来说，我们把公网连通性限制在 Ingress 节点上（这些节点会部署 Envoy ingress gateway）。除了常规的东西向与南北向流量，Splunk 还有一些每个集群都需要访问的共享服务。Aviatrix 用于提供重叠 VPC 的访问能力，同时施加一些高层安全规则（按域分段）。

Splunk 技术栈中的下一个安全层是 Kubernetes 本身。Validating Webhook 用于阻止部署那些会在集群内放开不安全流量的 K8S 对象（通常与 NLB 和 service 相关）。Splunk 还依赖 `NetworkPolicies` 来保护与限制 Pod 到 Pod 的连通性。

## 保护 L7：Istio

Splunk 用 Istio 基于每个请求的细节在应用层执行策略。Istio 还会输出 Telemetry 数据（metrics、logs、traces），这些数据可用于校验请求级别的安全。

Istio 注入 Envoy sidecar 的一个关键好处是：Istio 能为整个网格提供传输中加密，而无需对应用做任何改动。应用发出的是明文 HTTP 请求，但 Envoy sidecar 会拦截流量并实施 Mutual TLS 加密，以防被拦截或篡改。

Istio 管理着 Splunk 的 ingress gateway，这些 gateway 从公网与内网的 NLB 接收流量。gateway 由平台团队管理，运行在 Istio Gateway namespace 中，用户可以接入但不能修改它们。Gateway service 还预置了证书以默认强制 TLS，Validating Webhook 则确保服务只能连接到属于自己主机名的 gateway。此外，gateway 会在入口处强制请求认证——在流量有可能影响到应用 Pod 之前。

由于 Istio 及相关 K8S 对象配置起来相对复杂，Splunk 做了一层抽象：一个为服务配置一切的 controller，包括 virtual service、destination rule、gateway、证书等等。它会配置直接指向正确 NLB 的 DNS。对于端到端的网络部署来说，这是一键式方案。对于更复杂的用例，服务团队仍然可以绕过这层抽象，直接配置这些设置。

## 痛点

虽然 Splunk 的架构满足了我们许多需求，但有几个痛点值得讨论。Istio 的工作方式是创建与业务 Pod 数量相同的 Envoy Sidecar，这对资源是一种低效使用。此外，当某个应用对其 sidecar 有独特需求（例如额外的 CPU 或内存）时，很难只调整这一个而不调整网格中所有 sidecar。Istio 的 sidecar 注入包含大量"魔法"：它使用 mutating webhook，在每个 Pod 创建时为其添加一个 sidecar 容器，这意味着这些 Pod 不再与对应的 Deployment 匹配。另外，注入只能发生在 Pod 创建时刻，因此每当 sidecar 版本或参数更新，所有 Pod 都必须重启才能拿到新设置。总的来说，这种"魔法"让在生产环境运行服务网格变得复杂，也给应用带来了大量运维上的不确定性。

Istio 项目已经意识到这些限制，并认为新的 Ambient 模式会带来实质性改善。在该模式下，身份与加密这类 L4 构件由一个运行在节点上的 Daemon 施加，而不在应用所在的同一个 Pod 内。L7 特性仍由 Envoy 处理，但 Envoy 会作为它自己的 deployment 运行在相邻的 Pod 中，不再依赖 sidecar 注入的魔法。在 ambient 模式下，应用 Pod 不会被以任何方式修改，这应该会给服务网格运维带来相当程度的可预测性。Ambient 模式预计在 Istio 1.18 达到 Alpha 质量。

{{< figure src="/images/posts/cncf/374-comprehensive-network-security-at-splunk/03-sidecar-vs-ambient.svg"
    caption="两种数据面形态的对比：sidecar 把 Envoy 塞进业务 Pod，ambient 把 L4 交给节点 Daemon、L7 交给独立 deployment。" >}}

## 结论

面对 Splunk Cloud 网络安全的这么多层，退后一步、审视一个请求如何穿过这些层会很有帮助。当客户端发出请求，它首先连接到 NLB，这一步会被 `VPC ACLs` 允许或阻断。然后 NLB 把请求代理到某个 ingress 节点，该节点终结 TLS 并在 L7 检查请求，决定允许还是阻断。接着 Envoy Gateway 使用 `ExtAuthZ` 校验请求，确保它被正确认证，并满足配额限制，才被放行进入集群。之后 Envoy Gateway 把请求向上游代理，Kubernetes 的 network policy 再次生效，确保这次代理是被允许的。工作负载上的上游 sidecar 检查 L7 请求，如果允许，它会解密请求并以明文发送给工作负载。

{{< figure src="/images/posts/cncf/374-comprehensive-network-security-at-splunk/02-request-path.svg"
    caption="请求路径：NLB 与 VPC ACL 决定「能不能进来」，Envoy Gateway 决定「是不是合法身份」，NetworkPolicy 决定「能不能横向到达」，sidecar 负责最后的解密投递。" >}}

在为 Splunk 的云原生网络技术栈提供保护、同时满足这家大型企业的可扩展性需求时，每一层都需要细致的安全规划。

虽然在技术栈的每一层都施加身份、可观测性与策略原则乍看之下显得冗余，但每一层都能弥补其他层的短板，因此这些层合在一起，构成了一道紧密而有效的屏障，把不想要的访问挡在外面。

如果你有兴趣深入了解 Splunk 的网络安全技术栈，可以观看我们在 Cloud Native SecurityCon 的[演讲](https://youtu.be/OuRQnJKIEaM)。

> 💡 **译注**：为什么「每一层都做身份、可观测性、策略」不是过度设计？因为每层能看到的信号不同。VPC ACL 只看得到 IP 和端口，它无法区分「这是同一个 ServiceAccount 的合法调用」还是「被人拿到内网地址后的横向移动」；Istio 看得到请求身份（mTLS 中的 SPIFFE ID），但它管不到 Node 级别的地址暴露；而 NetworkPolicy 只能表达「哪些 Pod 之间可以连通」，表达不了「这个请求到底是谁发的」。攻击者要打穿的是整条链，防守方自然需要在链上多个位置留下独立的判定点——这也解释了 Splunk 为什么要在入口和出口各放一次 NetworkPolicy。

## 总结

- 这套架构的真正价值不在选型，而在**分层互补**：网络层认地址、Kubernetes 层管准入与连通、L7 层认身份，任何单层被绕过都还有下一层。
- "cookie cutter VPC" 是处理多集群规模问题的关键模式：子网结构统一让安全规则可以模板化，独立 VPC 又避免了私网地址耗尽。
- 平台团队用自研 controller 把 Istio 的复杂度包起来，但保留「直接配置」的逃生通道——这是平台工程里少见的务实取舍，既降低默认门槛，又不封死高级用法。
- Pain Points 那一节才是全文最有价值的部分：sidecar 的资源与升级代价，是 sidecar 模式的结构性问题，不是配置问题。
- 如果正在评估服务网格，ambient 模式值得作为「下一个版本再上」的理由记录在案；但注意文中明确说它是 1.18 的 Alpha，不是生产就绪。
- 最后那个请求穿透的叙述值得抄进自己的架构文档：把一个请求按层拆解，比画一张组件图更能暴露「哪一层其实是空的」。
