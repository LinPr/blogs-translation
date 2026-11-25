# Flagger vs Argo Rollouts vs Service Mesh：Kubernetes 渐进式交付指南

> 原文标题：Flagger vs Argo rollouts vs service meshes: a guide to progressive delivery in Kubernetes
> 原文链接：https://www.cncf.io/blog/2024/02/27/flagger-vs-argo-rollouts-vs-service-meshes-a-guide-to-progressive-delivery-in-kubernetes/
> 发布日期：2024-02-27
> 原文作者：Scott Rigby

---

## 核心要点

- 渐进式交付不是替代发布前测试，也不是替代发布后监控，而是把「新版本是否达标」的判定拆到发布过程的每一步，让问题在触达全量用户之前就被发现并回滚。
- 三种部署策略对应三种流量来源：Canary 用百分比切真实流量（任意用户可能命中任一版本）、A/B 用 header / cookie 把选定用户钉在新版本上、Blue/Green 用模拟流量测完再一次性切流。
- Service Mesh 是可选件但很关键：Canary 的会话保持（sticky session）与 Blue/Green 的流量镜像（mirroring）都依赖它才能实现。
- 架构上两者路线完全不同：Flagger 用没有 Pod spec 的 CRD 引用你已有的 Deployment，再创建一个影子 Deployment，不改你的工作负载，可以随时装上卸下；Argo Rollouts 则用一个 CRD 直接替换标准 Deployment，内含两个 ReplicaSet，迁移需要用户自己做。
- GitOps 兼容性没有锁定：Flagger 属于 Flux、Argo Rollouts 属于 Argo，但 Flagger 可以配 ArgoCD（ArgoCD 甚至内置了它的 health check），Argo Rollouts 也可以配 Flux（有已知小问题）。
- 默认值取向是两者最大的分野：Flagger 的默认值面向自动化发布与自动回滚，5 分钟跑通、更省心，但出问题时更难推理；Argo Rollouts 默认值面向需要人工把关的场景，搭建更费工，但出问题时更容易排查。

## 导读

这篇文章要回答的是一个很实际的选择题：在 Kubernetes 上做渐进式交付，到底该选 Flagger 还是 Argo Rollouts，以及 Service Mesh（文中以 Linkerd 为例）在其中扮演什么角色。作者的立场相对克制——两者能做到的事几乎一样，真正拉开差距的是**默认值面向谁**，以及**出问题时你想不想得清楚**。文中对架构差异的拆解（影子 Deployment vs 替换式 CRD）是全文最有用的一段，因为它直接解释了为什么 Flagger 更容易上手、却更难 debug。最后还顺带澄清了一个时间点问题：SMI 已经归档，Gateway API 已经 GA，网络抽象层不用再犹豫。

---

渐进式交付是确保新代码能安全部署到生产、并在出问题时自动提供保护的关键手段。但在 Kubernetes 上我们怎么做到这一点？Argo、Flux，乃至 Linkerd 这类 Service Mesh 各自提供了拼图的不同部分。本文会带你把在 Kubernetes 上顺畅落地渐进式交付需要知道的东西走一遍。

本文先总结在 Kubernetes 上实现渐进式交付的概念与选项，说清 Linkerd 这样的 Service Mesh 额外带来了什么，并解释你会在何时、为何想用某种部署策略。如果你对这些已经很清楚了，可以直接[跳到文末的对比](https://buoyant.io/blog/flagger-vs-argo-rollouts-for-progressive-delivery-on-linkerd#comparison)。

我会把两个领先的渐进式交付工具——[Flagger](https://flagger.app/) 与 [Argo Rollouts](https://argoproj.github.io/rollouts/)——放到擂台上做一次正面对决，争夺渐进式交付的王冠！我会讲它们如何不同、如何重叠，与 GitOps 工具的兼容性，以及各自主要服务哪些用例。读完这篇文章，你应当对「如何针对自己独特的部署需求做渐进式交付决策」有足够的洞察。

## 什么是渐进式交付？

渐进式交付是一项强大的技术，它让你在发布过程本身就能发现并回滚新版本应用的任何问题。它不是发布前测试的替代品，也不是「发布后监控、必要时整体回滚」这套策略的替代品。相反，渐进式交付通过增量地推出新版本，让每一步的成功与否都能被评估、并在需要时随时回滚，从而把「事后整体回滚」的需求降到最低——所有这一切都发生在版本触达你的全部用户之前。

这种增量测试可以是自动的、手动的，或两者的组合。后文做工具对比时我们会进一步展开。但无论哪种方式，最终目标都一样：在完全部署之前，搞清楚这次发布更新是否达到了你定义的成功标准。这些标准可以包括内部错误率阈值、延迟检查，以及任何其它可度量的服务等级指标信息，只要契合你们团队的 SLO 或 SLA。

要拿到这些可度量的信息，你的应用需要流量，而流量可以按需用不同方式产生。你可以让流量来自随机用户、一小群选定用户，或模拟流量——这些选择直接对应渐进式交付中已知的几种部署策略。那么这些策略是什么？

## 部署策略的选择

可以把这些策略理解为：在把应用或系统从上一版本更新到新版本的过程中，末端用户流量在**哪个阶段**被如何处理。

### Canary Release（金丝雀发布）

金丝雀发布是按百分比把生产流量从应用的旧版本渐进地切到新版本，过程中持续做分析，一旦分析结果不符合预期，随时可以回滚。在这次流量切换期间，任何用户都可能经历应用的任一版本。更多内容参见 CNCF 术语表中的 [Canary Deployment](https://glossary.cncf.io/canary-deployment/)。

### A/B Testing 或 Experiments（A/B 测试）

A/B 测试的关键在于：确保一小群选定用户在整个测试期间都停留在新版本上。这对需要会话保持（session affinity）的应用（比如许多前端应用）至关重要，对某些较大的变更也是如此，通常用 HTTP header 匹配或 cookie 实现。有时也被称为 A/B/C 测试，因为你可能想从多个用户子集中收集测试不同特性的数据。Argo Rollouts 把这类做法称为「experiments」。

### Blue/Green（蓝绿部署）

蓝绿部署的关键在于：先在没有末端用户参与的情况下测试，测试通过后一次性把线上流量切到新版本。测试通常是对 green 环境打模拟流量，直到所有人都满意。green 上线之后，blue 会保留一段时间，以防真实线上流量暴露出需要回滚的问题。更多内容参见 CNCF 术语表中的 [Blue-Green Deployment](https://glossary.cncf.io/blue-green-deployment/)。

想进一步了解这些策略之间的差异，可以看 Flagger 的[部署策略](https://docs.flagger.app/usage/deployment-strategies)文档，以及 Argo Rollouts 关于 [Canary](https://argo-rollouts.readthedocs.io/en/stable/features/canary/)、[Experiments](https://argo-rollouts.readthedocs.io/en/stable/features/experiment/)、[Blue/Green](https://argo-rollouts.readthedocs.io/en/stable/features/bluegreen/) 的文档和它们 [Concepts](https://argo-rollouts.readthedocs.io/en/stable/concepts/) 页上的概述。

> 💡 **译注**：为什么「流量从哪来」这件事会被提升到策略分类的高度？因为渐进式交付的判定依据全部来自指标，而指标来自被路由到新版本的请求。没有流量就没有数据，没有数据就无法判定，Rollback 就退化成「靠人盯日志」。所以选策略本质上是在选「用哪种方式、从哪批用户身上、在多长时间内取到可判定的样本」——Canary 要的是统计意义上的代表性，A/B 要的是同一批用户的连续性，Blue/Green 要的是零外部干扰。

## Service Mesh 对渐进式交付意味着什么？

Service Mesh 是渐进式部署策略里的可选组件，但它很有分量。一大好处是：它带来了额外的部署策略选项。上面列出的策略中有若干扩展，只有在加上一个兼容的 Service Mesh 之后才可能实现。取决于你的部署规模和愿意承受的风险量，像 Linkerd 这样的 Service Mesh 可以成为你渐进式部署策略的关键组成部分。

### Canary 的会话保持

如果你想给 Canary 加上 sticky session，Flagger 和 Argo Rollouts 都支持，效果上等于把 Canary 和 A/B 测试混在一起：一旦某个用户通过基于权重的路由被分到 Canary，从那一刻起，他后续的请求都会通过 cookie 被固定路由到该版本。对那些「用户在后续请求中被切回旧版本就会出问题」的应用，这很有帮助。更多细节见 Flagger 的 [Canary Release with Session Affinity](https://fluxcd.io/flagger/usage/deployment-strategies/#canary-release-with-session-affinity) 和 Argo Rollouts 的 [基于 header 值的 Canary 流量路由](https://argoproj.github.io/argo-rollouts/features/traffic-management/#traffic-routing-based-on-a-header-values-for-canary)。

### Blue/Green 的流量镜像

你还可以用流量镜像（mirroring，也叫 shadowing）来扩展 Blue/Green。在配合某些 Service Mesh（包括 Linkerd）时，Flagger 和 Argo Rollouts 都支持这么做。流量镜像会把发往主版本的请求同时复制一份发给 canary，canary 的响应不会返回给用户——镜像的目的只是收集指标、判断 canary 的健康状况。只有当请求被处理两次也不会损害你的应用时，才应该使用它。参见 Flagger 的 [Blue/Green Traffic Mirroring](https://fluxcd.io/flagger/usage/deployment-strategies/#bluegreen-with-traffic-mirroring) 与 Argo Rollouts 的[流量镜像](https://argoproj.github.io/argo-rollouts/features/traffic-management/#traffic-routing-mirroring-traffic-to-canary)文档。

## SMI vs Gateway API

等等，这不是另一篇博客的主题吗？先容我说一句：Gateway API 和下面要讨论的渐进式交付[部署策略](https://docs.google.com/document/d/1u3yT37p0GKYhSRBRvfqA1uHLV20NtJ4_Ud1BNxhCoTY/edit#heading=h.i5kh9nmxk4y3)直接相关。

简而言之，如果你也属于那批不确定 SMI（Service Mesh Interface）还要继续用多久、以及何时（或是否）该转向更新的 Gateway API 的人，那么现在这个选择容易多了。从上个月起，新项目采用、存量项目升级到 Gateway API 已经是官方立场。

一条让你安心的简要时间线：去年夏天，SMI 维护者与 Gateway API 这个 Kubernetes 子项目联手，把[服务网格支持](https://kubernetes.io/blog/2023/08/29/gateway-api-v0-8/)统一收敛到 Gateway API 之下，在原本支持南北向流量（集群与末端用户或外部服务之间的入口/出口）的基础上，补上了东西向流量（Kubernetes 集群内服务到服务、服务到数据存储）的能力。两个月前，CNCF 宣布 [SMI 项目已归档](https://www.cncf.io/blog/2023/10/03/cncf-archives-the-service-mesh-interface-smi-project/)，并建议贡献者参与合并后的 GAMMA 计划。最后，上个月 Gateway API 宣布了 [v1.0 正式可用（GA）](https://kubernetes.io/blog/2023/10/31/gateway-api-ga/)版本，也就是说它可以上生产了。

Gateway API 也被 [Flagger](https://www.cncf.io/blog/2022/04/11/flagger-adds-gateway-api-support/) 原生支持；Argo Rollouts 则通过[插件](https://github.com/argoproj-labs/rollouts-plugin-trafficrouter-gatewayapi)支持它，相关介绍见这期[线上活动](https://www.cncf.io/online-programs/cloud-native-live-new-gateway-api-plugin-for-argo-rollouts-%F0%9F%90%99/)。

所以，既然和 Linkerd 搭配时你会用 Gateway API 作为网络抽象层，那渐进式交付该用什么工具？

## Flagger vs Argo Rollouts 🍿

两者分别属于广受欢迎的 CNCF 毕业项目 Flux 与 Argo，各自都能与 GitOps 无缝衔接。两者都支持 Canary Release、A/B 测试、Blue/Green 部署这类高级持续交付技术。两者配合 Linkerd 这样的 Service Mesh 都能提供扩展能力。那么，落到渐进式交付上，你该怎么选？

### 架构对比

Flagger 和 Argo Rollouts 在渐进式交付上能做到的事其实一样，但它们的架构不同，这会影响你与那些负责这件事的 Kubernetes 对象打交道的方式。简要拆解如下：

Flagger 有一个 Custom Resource Definition（CRD），用来承载你所选部署策略的配置。这个 CRD 里**不含 Pod spec**，只引用一个已存在的 Kubernetes Deployment 对象。基于被引用的 Deployment，Flagger 会创建一个第二份、影子（shadow）Deployment。所以一共有两个 Kubernetes Deployment 对象：一个对应已经部署的应用版本，一个对应正在被评估的新版本。Flagger 不会以任何方式修改你的应用 Deployment/ReplicaSet。这让你可以立刻在现有工作负载上用上 Flagger，也可以随时移除它，两个方向都不需要迁移。

Argo Rollouts 走的是另一条路。它不与你已有的 Deployment 协作，而是用一个自定义 CRD 直接替换标准的 Kubernetes Deployment，这个 CRD 内含两个 ReplicaSet，而普通 Deployment 只会创建一个。把现有应用[从 K8s Deployment 迁移](https://argo-rollouts.readthedocs.io/en/stable/migrating/)到 Argo Rollouts CRD，需要用户自己来做。不过，这通常被认为比 Flagger 的影子 Deployment 方案更容易理解，因此一旦出问题，Rollouts 更容易应付。

下图把两条路线并排放在一起——左边是「不改你的工作负载、额外造一份影子」，右边是「替换你的工作负载、内部管两份」：

{{< figure src="/images/posts/cncf/729-flagger-vs-argo-rollouts-vs-service-meshes-a-guide-to-progressive-delivery-in-kubernetes/01-arch-compare.svg"
    caption="架构差异：Flagger 的 CRD 只引用已有 Deployment 并额外创建一个影子 Deployment，可随时装卸；Argo Rollouts 用 CRD 替换标准 Deployment，内部持有两个 ReplicaSet，需要一次性迁移。" >}}

除了这个路线上的重大差异，Flagger 与 Argo Rollouts 的工作方式基本只有一些小差别。Flux 和 Argo Rollouts 事实上能完成同样的事——只是付出的力气不同，多花在搭建侧（Argo Rollouts）或多花在概念学习曲线上（Flagger）。

### 可扩展性与灵活性

Flagger 和 Argo Rollouts 都灵活、都可扩展，只是用不同方法，按用例不同所需投入也不同。

Flagger 的 webhook 为渐进式交付增加了额外的灵活性。Flagger 在分析的每个阶段都会调用 webhook。这里有一个 [Blinkit 发布的案例](https://lambda.blinkit.com/canary-rollouts-how-were-trying-to-safely-deploy-to-kubernetes-3f67848392e8)，讲他们如何通过增加一个额外的 webhook 来扩展 Flagger 的能力以满足需求。现在，每完成一个流量百分比增量，Flagger 都会告知你结果如何，所以你随时可以发一个 webhook，在发现结果不符预期时回滚部署。可参考 [Flagger webhooks 文档](https://fluxcd.io/flagger/usage/webhooks/)。

Argo Rollouts 也有 webhook，可以在 Analysis 阶段做人工卡点。你可以让分析流程对一个端点发起 HTTP 调用，然后解释响应来决定是否可以继续。如果你不想写 webhook，也可以通过 patch rollout 对象来暂停，这样 canary 不会进入下一步，直到通过另一次 patch 解除暂停（它们的 CLI 和 Web UI 都提供了方便的做法）。除了 web metric，Argo Rollouts 还允许你使用 job，从而用脚本实现方案。如果这些都不适合你的用例，你还可以自己写插件。参见 Argo Rollouts 的 [web metrics](https://argoproj.github.io/argo-rollouts/analysis/web/#web-metrics) 与[插件系统](https://argo-rollouts.readthedocs.io/en/stable/plugins/)文档。

### GitOps 兼容性

如果你想用 GitOps 来做渐进式交付呢？

Argo Rollouts 和 Flagger 都可以独立于其它任何工具运行。但如果你同时也想用 GitOps 管理系统，那你有福了。

Flagger 是 Flux 项目的一部分；因此它会定期被测试，以确保两者无缝配合。同理，Argo Rollouts 是作为 Argo 套件的一部分构建的，并定期被测试以确保与——你猜对了——ArgoCD 无缝协作。

但这是否意味着做 GitOps + 渐进式交付时，你总该把 Flagger 配 Flux、把 Argo Rollouts 配 ArgoCD？不一定。Argo Rollouts 也可以与 Flux 一起用，尽管有一些已知的小问题被反馈过（细节见[这个讨论](https://github.com/fluxcd/flux2/discussions/1476)）。Flagger 同样可以与 ArgoCD 协作，ArgoCD 甚至内置了一个 [Flagger health check](https://github.com/argoproj/argo-cd/blob/master/resource_customizations/flagger.app/Canary/health.lua)（ArgoCD 维护者[已确认](https://github.com/argoproj/argo-cd/issues/4581)）。多数用户会从同一个生态里选渐进式交付工具，但如果你对本文提到的 Rollouts 与 Flagger 之间某个差异有强烈偏好，而它恰好不在你所选 GitOps 工具的生态里，那你可能想跨过去。无论原因是什么，只要你决定把 GitOps 与渐进式交付一起用，Flagger 或 Argo Rollouts 都可以配 Flux 或 ArgoCD，不必担心兼容性锁定。

### 眼见为实

我们来看看在可视化渐进式交付活动的 Web UI 方面，Flagger 和 Argo Rollouts 各自表现如何。

当两者各自独立使用时，甚至在与各自的父项目（分别是 Argo CD 与 Flux）一起使用时，这一项是 Argo Rollouts 胜出。Argo Rollouts 自带[独立 UI](https://argo-rollouts.readthedocs.io/en/stable/dashboard/)。不过，Rollouts 的维护者更推荐 Argo CD 的 [rollout 扩展](https://github.com/argoproj-labs/rollout-extension)来获得更好的可视化体验——前提是你也在用 ArgoCD。相比之下，Flagger 没有独立 UI。Flagger 的开发者 Weaveworks 确实为 Weave GitOps Enterprise 做了一个展示 Flagger 活动的仪表盘，但这个功能在 Weave GitOps OSS（免费）版本里还没有。

对 Flagger 来说好消息是？当它与其它工具搭配时，有不错的可视化选项。Flagger 自带一个专为 Canary 分析做的 Grafana Dashboard。不过 Flagger 团队并没有专门为 Flagger 做一个 Linkerd 仪表盘，原因很简单——没必要！[Linkerd UI](https://youtu.be/_tl33hMybLA?si=uKyXmjZZ3hN0NqXf) 已经提供了易于跟随的 Flagger 活动可视化，而且被 Flagger 维护者推荐为查看其活动的最佳仪表盘。这是因为 Linkerd 理解 Flagger 所做的一切，并且——不像 Rollouts——Flagger 会创建两个 deployment（见[架构对比](#架构对比)），所以你可以实时看到流量切换过程中发生的一切。

*Flagger 文档：[Monitoring](https://docs.flagger.app/usage/monitoring)*

*Linkerd 仪表盘：smiley 工作负载 25% 的 canary*

至于「在 Argo CD 里看 Argo Rollouts」与「在 Linkerd 里看 Flagger」哪个用户体验更好，最终取决于用户偏好。在我看来，两者都能把监控渐进式交付所需的信息可视化出来，无论你是全自动还是人工引导，这个判断都成立。

### 手动分析还是自动分析

重要的是问自己：你是想把渐进式交付自动化，还是想手动监控并推进流量切换？不过，你并不需要在动手之前就完全想清楚答案。

如上所述，你可以把 Flagger 和 Argo Rollouts 配置成做大致相同的事。两者都能支持全自动或人工引导的渐进式交付体验，也支持其间的许多用例。然而两者最大的差异之一在于：它们的默认值主要服务哪些用例。

简而言之，Flagger 的默认值面向自动化渐进式发布与回滚的用例，而 Argo Rollouts 的默认值面向需要人工引导这些流程的用例。Flux 更容易搭建、更容易上手、也更快看到价值；Argo Rollouts 在出问题时更容易推理。

用 Flagger，你可以跟着一个教程走，5 分钟内就在 Linkerd 上用示例应用跑起上述任一部署策略。Flagger 对基于常见指标的自动回滚有合理的默认值，且易于配置和扩展。它自带一个自动流量生成器，让你能在非生产环境里先测好渐进式交付配置，再上生产（毕竟所有这些部署策略都需要流量），还有许多为了顺滑开发者体验而设计得「让人注意不到」的贴心细节。这些默认值对现代应用——无论无状态还是有状态——特别好用，因为它们更容忍在无需开发或平台团队人工介入的情况下回滚。Flagger 还为主流 Service Mesh 和 Ingress controller 都包含了预置的默认模板，让你能立刻开跑。但代价是：正因为所有这些无缝集成都是有意隐藏在背后的，当自动化出问题时，Flagger 更难推理和调试。

Argo Rollouts 需要更多手动配置，才能得到 Flux 开箱即有的同类自动化。Argo Rollouts 提供的是基础而灵活的原语和积木，但更有观点的默认值更少，也没有为其它 Service Mesh 和 Ingress controller 提供预置的默认模板和示例。不过，虽然搭建更复杂，Argo Rollouts 在出问题时更容易理解和排查，恰恰因为它在底层做的事更少、更少「魔法」。

而且，正如 Argo Rollouts 允许你在愿意投入的前提下搭出全自动化，Flagger 也允许你设置同样的暂停、闸门和其它步骤，以获得更偏人工引导的体验。每个工具在支持自己的非默认用例时，都需要额外花一些功夫。

### 放在一起会不会更好？

大概不会。但也许？当然，没有任何东西阻止你在同一个集群里，用 Flagger 和 Argo Rollouts 分别做不同应用的渐进式交付，只要注意几个前提。同理，你也可以在同一个集群上同时运行它们各自关联的 GitOps 项目——Flux 与 Argo CD，只要别把两者配成去管理同一批资源。出于评估目的，把这几样全跑在同一个集群里甚至可能是个好主意，谁知道呢，也许你会发现团队乐于同时使用它们——确实有一些已知用例需要这样。开源互操作性万岁！

## 结语

哪个工具能拿下渐进式交付的王冠，真的取决于你的用例。👑🙋

可以问自己这几个问题：

- 哪些部署策略能让我的每个应用在升级期间给末端用户最顺滑的体验？
- 我是想对现有工作负载做渐进式交付，还是只对新工作负载做？
- 我对渐进式交付活动的可视化需要到什么程度？
- 我的应用能承受自动发布与自动回滚，还是需要人工引导？
- 我希望上手体验是为「立刻用常见的自动化」量身定制，还是为「构建定制方案」量身定制？

记住，渐进式交付是一段旅程而非终点，所以它本身也可以是……渐进的！从你现在所在的位置开始，去试验什么最适合你。你随时可以增加、修改或替换。

## **试一试！**

希望到这里，我们已经引导你走完了 Argo 与 Flux 之间的选择。现在该动手试试，亲眼看看它怎么工作了。[今天就安装 Linkerd](https://docs.buoyant.io/)，释放你渐进式交付策略的全部潜力！

*💖 特别感谢三个项目的各位——Jesse Suen（Argo Rollouts 维护者）、Ishita Sequeira（ArgoCD 维护者）、Stefan Prodan（Flagger 创建者与维护者）、Sanskar Jaiswal（Flagger 维护者）、Jason Morgan 与 Flynn（Linkerd 布道者）——他们在本文构思之初就同意接受访谈，并全程审阅了这篇文章。*

## 总结

- **先想清楚失败模式，再选工具**：Flagger 的取舍是「上手快、默认值聪明、出问题难 debug」，Argo Rollouts 的取舍是「搭建费工、原语透明、出问题好推理」。这不是功能差异，是运维姿势的差异。
- **架构差异决定了迁移成本**：Flagger 不改你的工作负载，因此存量集群可以零迁移接入、也可以随时摘除；Argo Rollouts 要求把 Deployment 换成 CRD，一次性成本高，但换来的是更直白的两份 ReplicaSet。
- **Service Mesh 不是必需品，但它是策略的放大器**：会话保持和流量镜像这两项能力只有 Mesh 在场才能做，而它们恰好覆盖了「前端应用不能来回切版本」和「Blue/Green 需要真实请求做预演」这两类硬需求。
- **网络抽象层的选择已经收敛**：SMI 归档、Gateway API v1.0 GA，新项目没有理由再犹豫；Flagger 原生支持，Argo Rollouts 走插件。
- **易踩的坑**：把「自动化默认值」当成人不用管——Flagger 的自动化越顺滑，异常时的可观测性就越依赖 Linkerd 这类外部工具；反过来，Argo Rollouts 需要你意识到「暂停与闸门要自己配」。
