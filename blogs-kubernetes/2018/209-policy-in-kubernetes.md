# Kubernetes 策略（Policy）的现状

> 原文标题：Current State of Policy in Kubernetes
> 原文链接：https://kubernetes.io/blog/2018/05/02/policy-in-kubernetes/
> 发布日期：2018-05-02

---

## 核心要点

- Kubernetes 的策略能力散落在 **identity、networking、storage、multi-cluster federation、RBAC** 等组件里，成熟度与动机各不相同，因此「策略」在平台上没有一个统一视图。
- 「可扩展」本身没有共识：有的组件允许插件化扩展策略，有的则强制端到端的内建方案，社区对「可扩展可插拔架构」并没有统一偏好。
- 四个被明确点名的核心问题是：缺全局图景、缺组件间的协作与共同语言、缺可扩展策略创建的一致性、缺一致的可审计性。
- 受监管行业（PCI、HIPAA、GDPR）的合规要求会迫使集群证明自己符合法规，其中 GDPR 场景建议的方案是让一个 **datapolicy controller** 负责审计。
- 三个关键场景定了三个提案：cluster policy → *Kubernetes Security Profile*；capacity leasing → *scheduling policy*；service 路由亲和 → *topology service policy*。
- 工作组的定位是「梳理与补缺」，不是重新定义或替换已经达成共识的既有实现；最终目标是给出一个能同时覆盖现状与未来提案的整体架构。

## 导读

2018 年 Kubernetes 的策略（policy）是个典型的「长出来的系统」：每个组件各自实现了自己的准入与约束逻辑，用得顺手，但拼在一起就没有人能回答「这个集群到底允许什么」。这篇文章是 Kubernetes Policy WG 成立时的宣言，价值在于它把问题**分类**了：不是缺某一个策略引擎，而是缺共同语言、缺可扩展性共识、缺统一审计。然后它用三个真实场景（合规、容量租借、集群安全）把抽象问题落到具体提案上，并明确划界——不重写已有实现，只做总结与补缺。读这篇能理解为什么后来 OPA/Gatekeeper、PodSecurityPolicy 乃至 Kyverno 这些方案会以「策略层」而非「核心 API」的形态出现。

---

Kubernetes 对行业的影响急剧增长；随着这种快速增长，我们开始看到各组件在「如何定义与应用策略」上出现了差异。

目前，与策略相关的组件可以在身份服务、网络服务、存储服务、多集群联邦、RBAC 以及许多其他领域找到，它们的成熟度各不相同，针对具体问题的动机也各不相同。在每个组件内部，有些策略是可扩展的，有些则不是。每个项目用来表达意图的语言，因最初的作者和经验不同而不同。要在整个领域内推动一致的策略视图，是一项令人生畏的任务。

在受监管行业采用 Kubernetes，也会带来一种需求：确保部署的集群符合各种法律要求，例如 PCI、HIPPA 或 GDPR。这些合规标准中的每一个都会在用户信息、数据和隔离方面强制实施一定级别的隐私保护。

当前 Kubernetes 策略实现的核心问题被归纳如下：

- 缺乏跨平台的全局图景
- 不同策略组件之间缺乏协作与共同语言
- 缺乏跨平台的、可扩展策略创建的一致性。
  - 有些领域的策略组件是可扩展的，也有些领域强制推行严格的端到端解决方案。对于「可扩展、可插拔架构」这一偏好，尚未建立共识。
- 缺乏一致的审计能力——既包括在 Kubernetes 架构中被创建、修改或禁用的策略，也包括代表这些被应用的策略所执行的动作。

## 成立 Kubernetes Policy WG

我们成立了一个新的工作组（WG），来直接应对这些问题。我们打算提供一个整体架构，既描述当前与策略相关的实现，也描述 Kubernetes 中未来与策略相关的提案。通过协作的方式，我们希望给开发者和最终用户呈现一个关于 Kubernetes 策略的统一视图。

我们并不打算重新定义或替换那些经过充分讨论并达成共识的既有实现。我们的目标是建立一份对当前实现的汇总评述，并针对我们在初始设计提案中定义的广泛端到端场景，补齐其中的缺口。

Kubernetes Policy WG 一直聚焦于设计提案文档，并通过每周会议在 WG 成员之间讨论。这份设计提案勾勒了我们成立该 WG 的背景与动机、据以推导出缺口/需求分析的具体用例、整体架构，以及容器策略接口（container policy interface）提案。

## Kubernetes 中的关键策略场景

在工作组头脑风暴出的若干用例中，最终有三个主要场景脱颖而出。

第一个是立法/监管合规，它要求 Kubernetes 集群符合相应的规范。合规场景以 GDPR 作为立法示例，讨论中得出的建议策略架构是让一个 **datapolicy controller** 负责审计。

第二个场景是容量租借（capacity leasing），也就是传统 IaaS 概念中的多租户配额。它处理的是：当一家大型企业想把它拥有的资源控制权下放给各个业务线（Lines Of Business）时，Kubernetes 集群该如何配置一套策略驱动的机制来执行配额体系。多租户工作组正在推进的多租户控制器设计，可能成为配额策略控制器的理想执行点（enforcement point），而后者又可以参考 kube-arbitrator 获取灵感。

最后一个场景是集群策略（cluster policy），指的是通用的、面向安全与资源的策略控制。集群策略会同时涉及集群级与 namespace 级的策略控制与执行，Policy WG 成员正在开发一个名为 **Kubernetes Security Profile** 的提案，为该用例提供 PoC。

## Kubernetes 策略架构

基于这三个场景，WG 目前正与 sig-arch、sig-auth 及其他相关项目一起推进三个具体提案。除了面向集群策略用例的 Kubernetes security profile 提案之外，我们还有部分针对容量租借用例的 **scheduling policy** 提案，以及处理「基于服务需求的亲和性以及在路由层执行」的 **topology service policy** 提案。

等这些具体提案更清晰之后，WG 就能提供一份高层次的 Kubernetes 策略架构——这也正是成立 Policy WG 的动机之一。

{{< figure src="/images/posts/kubernetes/209-policy-in-kubernetes/01-scenario-to-proposal.svg"
    caption="三个场景各自对应一个提案与一个执行点：工作组做的是把散落在各组件里的策略收敛成一张可对照的图，而不是替换已有实现。" >}}

## 迈向云原生策略驱动架构

策略绝对是超越 Kubernetes、适用于更广泛云原生语境的东西。我们在 Kubernetes Policy WG 中的工作，将为构建一个 CNCF 层面的策略架构打下基础——把 Kubernetes 与各种其他云原生组件（例如 open policy agent、Istio、Envoy、SPIFEE/SPIRE 等）集成起来。Policy WG 已经与 CNCF SAFE WG（正在筹建中）团队展开协作，并将推进更多对齐工作，以确保设计出一个社区驱动的云原生策略架构。

> 💡 **译注**：这篇文章值得注意的不是它列了哪些提案（scheduling policy、topology service policy 大多没有成为最终形态），而是它对「策略」的定义方式：策略不是某个控制器，而是**散落在各组件里的准入与约束判断的集合**。正因如此，工作组给出的第一条问题是「缺乏全局图景」——你无法回答「这个集群允许什么」，因为答案分散在 RBAC 的规则、NetworkPolicy 的 selector、admission plugin 的代码和 storage class 的参数里。这个判断解释了后来生态的走向：OPA/Gatekeeper 与 Kyverno 选择的正是「在 API server 之外、用统一语言（Rego/CEL）表达所有约束」这条路，于是一个 Rego 策略就能同时覆盖本属于不同组件的判断。换句话说，社区没有去统一各组件的内建策略，而是把策略抽出来做成了一层。

---

## 总结

1. **问题的本质是碎片化，不是能力缺失**。Kubernetes 在 2018 年已经能表达很多策略，但每个组件用自己的语言、自己的扩展机制，导致「集群整体允许什么」无法回答，也无法审计。
2. **「是否应该可扩展」在社区里没有共识**。有的组件鼓励插件化，有的坚持端到端内建方案，这个分歧直接导致了策略实现风格不一致——这也是工作组把「缺一致性」单列为一条核心问题的原因。
3. **合规是推动力，而不是附属需求**。PCI、HIPAA、GDPR 要求集群能证明自己符合规范，这使「策略」从运维便利问题升级为法律问题；GDPR 场景给出的 datapolicy controller 提案就是这种压力的产物。
4. **三个场景对应三个提案，边界是「补缺」而非「重写」**。Security Profile 面向集群安全策略，scheduling policy 部分覆盖容量租借，topology service policy 处理服务路由层的亲和性执行。原文明确说不替换既有实现，这个自我约束让工作组的工作能落地。
5. **这篇文档的长期价值在于它的问题清单**。它列出的四条（全局图景、共同语言、扩展一致性、统一审计），恰好是后来 Gatekeeper/Kyverno 这类「策略即一层」方案要解决的清单；原文提到的 open policy agent 也在同一段里出现，可以看作后续路线的伏笔。
