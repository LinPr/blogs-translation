# 用 FinOps 工具做 Pod 级 Kubernetes 成本管理

> 原文标题：Adopting FinOps tool for pod-level Kubernetes cost management
> 原文链接：https://www.cncf.io/blog/2022/05/11/adopting-finops-tool-for-pod-level-kubernetes-cost-management/
> 发布日期：2022-05-11
> 原文作者：Asaf Liveanu

---

## 核心要点

- Kubernetes 成本失控的主因不是单价，而是**超配**：开发者习惯高估资源申请量，实际用量远低于申请量，差额就是白付的钱。
- 三个高频成本黑洞：资源不对称（CPU/内存/GPU/高速存储混布）、用量持续波动（导致反复调度与重建）、以及**缺省 requests/limits**——一个没设 limit 的 Pod 能吃掉整个节点的资源，把邻居饿死。
- 成本归因的最小可行粒度是 Pod：先把 namespace 用 [ResourceQuota](https://kubernetes.io/docs/concepts/policy/resource-quotas/) 切开，再用 label 映射到团队／服务／业务线，最后才谈优化。
- 优化手段有固定顺序：先 right-size requests/limits，再靠 QoS 分级（Guaranteed / Burstable / Best Effort）引导调度与驱逐顺序，最后才上 HPA / VPA 做动态伸缩。
- 用 affinity 与 taints/tolerations 把专用节点（例如 GPU 节点）隔离出来，否则不消费该资源的 Pod 占上去就是纯浪费。
- 原文引用的调研称超过 88% 的组织已在生产使用 Kubernetes——这意味着成本治理不再是少数人的问题，而是默认课题。

## 导读

这篇文章回答一个很具体的问题：账单是按实例（instance）出的，但你真正关心的是 Pod，中间那段「集群资源怎么摊到每个 Pod」的映射该怎么建立。作者先拆解 Pod 级成本控制的三个结构性难点（资源不对称、用量波动、requests/limits 缺失），再给出一套可落地的 FinOps 动作清单：right-size、namespace 隔离、label 归因、引入成本监控工具、QoS 分级、HPA/VPA 伸缩、affinity 与污点隔离。读完你能把「这个 Pod 花了多少钱」变成一条可计算的链路，并且知道每一步该配哪个 Kubernetes 原生对象。

---

对于快速转向基于 Kubernetes 的开源与云原生项目的组织来说，成本优化正成为一个日益突出的问题。灵活性一直是 Kubernetes 的关键优势之一，但它常常导致过度支出，原因是对工作负载资源的过度配置。在 Kubernetes 成本管理生态中，成本预测与控制的首要挑战在于复杂性，以及缺乏对「Kubernetes 集群资源如何与底层基础设施叠加」的可视性。在 Kubernetes 中，要管理总体成本，重要的是识别 Pod 级资源消耗，并评估它如何影响工作负载。

本文讨论控制 Pod 级消耗的挑战，以及你可以在 Pod 级实施以实现高效成本监控与管理的 FinOps 策略。

## 控制 Kubernetes Pod 资源成本消耗的挑战

涉及 Kubernetes 时，无论是初创公司还是成熟组织，控制资源消耗的成本都很困难。分析每个 Pod 产生的成本尤其令人困惑且复杂，因为开发者倾向于高估资源分配，结果花的钱远多于实际用量。虽然挑战因用例而异，以下是最常见的一些限制成本达到最优控制的问题。

### 资源不对称

一个典型的 Kubernetes 生态可能由多个资源需求各不相同的工作负载构成。应用依赖不同类型的资源，从 CPU、内存这类常见资源，到 GPU 加速器或高速存储这类更专门的资源。这种资源不对称由 kube-scheduler 处理，它用一个打分算法为每个工作负载分配正确的节点。这个打分算法通常是多种因素的组合，包括资源可用性与用户定义的条件。因此，理解一个节点在何时、以何种方式被分配给某个工作负载可能相当复杂。

### 资源消耗波动

与控制消耗成本相关的另一个关键因素，是 Kubernetes 工作负载对资源使用的变化。由于资源用量对动态工作负载而言持续变化，这些消耗变化可能导致节点内 Pod 的新建、重新对齐或销毁。

### 缺失 Requests 与 Limit

Request 与 Limit 参数帮助在节点内为 Pod 工作负载最优地分配资源。在一个有多个 Pod 的节点上，如果其中一个 Pod 没有定义 request 与 limit，它往往会消耗节点上所有可用资源。在这种情况下，其他 Pod 永远拿不到它们所需的资源，从而影响集群的整体性能与成本。

> 💡 **译注**：这里说的并不是「没设 limit 就真的能无限用」这么简单——关键在于调度与隔离是两个不同的环节。**调度器只看 requests**：没写 request 的 Pod 在调度阶段被当作「零需求」，于是能被塞进任何节点；而 **cgroup 的 limit 才管运行时**，没写 limit 的容器几乎不受内存上限约束。两个环节都留空，结果就是「调度时被低估、运行时又超发」：节点被塞到超卖，一旦某个 Pod 内存飙升触发节点级 OOM，被杀的往往不是它自己，而是评分最低的邻居。所以设 limits 不只是为了控成本，更是为了让驱逐行为可预测。

## 在 Pod 级成本分摊中实施 FinOps 方法论

FinOps 方法论通过帮助跨职能的业务条线协作达成云支出目标，来提升业务价值。这个模型还通过把财务问责与数据驱动决策推到前台，帮助整合所有业务单元的费用。

在 Kubernetes 成本管理生态上使用 FinOps 方法论，将帮助你基于对不同参数（包括资源、对象、基础设施组件、特性等）的使用情况来管理成本。本节我们探讨 Pod 级一些常见的成本管理 FinOps 策略。

{{< figure src="/images/posts/cncf/211-adopting-finops-tool-for-pod-level-kubernetes-cost-management/01-cost-attribution.svg"
    caption="Pod 级成本归因链：从云账单逐层下钻到 namespace、Pod，再由 label 映射回业务单元；每一层都依赖一个 Kubernetes 原生对象（allocatable、ResourceQuota、requests/limits、label）。" >}}

### 设置 Pod 的 Requests 与 Limits

为 Pod 做 right-size 是限制预算超支最被推荐的做法之一。Request 与 Limit 是两个帮助定义并控制 Pod 内各容器资源使用的参数。由于一个 Pod 可以包含多个容器，你应当为所有容器设置这些参数，以得到该 Pod 所需的聚合 request 与 limit。

基于这些参数的值，Kubernetes Pod 调度器可以为 Pod 选择节点。这让 Pod 能正常运行，确保更好的稳定性与更少的资源浪费。为 limit 定义正确的值，也能确保 Pod 只拿到 limit 所要求的资源量，并防止因资源不可用而饿死其他 Pod。

### 为 Kubernetes 组件实施租户级逻辑隔离

Kubernetes 集群可以在逻辑上划分为小的虚拟分区，称为 namespace。你可以把这些分区分配给不同的服务或团队，让每个 namespace 相互隔离地独立运行。使用 [ResourceQuota](https://kubernetes.io/docs/concepts/policy/resource-quotas/) 对象，可以为每个 namespace 分配对象数量配额以及集群资源的公平份额，包括：

- 内存 limit
- 内存 request
- CPU limit
- CPU request

把集群拆成多个 namespace 并逐个监控，有助于识别哪个团队或服务存在更高的成本开销，以及优化的方向。

### 用 Label 按使用情况为每个租户分摊云成本

在识别 Kubernetes 对象并把它们归组这件事上，Kubernetes label 是一种流行的做法。Label 是键值对，可以附加到 Pod 等 Kubernetes 对象上。这让 FinOps 团队能够识别不同环境或应用在 Pod 级的资源使用情况。

用 label 打标也有助于识别过度配置的资源。基于使用情况，可以为各个团队、应用或服务分摊或调整成本。建议为所有产生云成本管理的业务单元映射 label，并让它们与共享资源的消耗日志对齐。这让各个团队、服务或业务线的成本分析、报告与优化都更容易。

### 使用云成本监控工具避免超支

由于云原生工具在跟踪费用方面提供的功能有限，企业常常采用第三方成本管理工具来预测预算并监控集群开销。这些工具提供 Pod 级资源利用率的实时可见性，并就产生的费用提供有洞察力的报告。自动化是这类工具最关键的特性之一，帮助在资源使用异常对成本造成不利影响之前检测、分析并报告它们。一些流行的成本监控工具包括 [Kubecost](https://www.kubecost.com/)、[CloudZero](https://www.cloudzero.com/)、[Harness](https://harness.io/) 与 [Loft](https://loft.sh/)。

### 为每个 Pod 配置服务质量（QoS）

Kubernetes 配置为 Pod 提供三种服务质量（QoS）等级：Guaranteed、Burstable 与 Best Effort。这些等级帮助实现更高的节点资源利用率，从而减少浪费、带来更多成本收益。基于[已定义的资源 limit 与 request 参数](https://kubernetes.io/docs/tasks/configure-pod-container/quality-service-pod/)，你可以把 Pod 归入这三个等级之一。QoS 等级帮助 Kubernetes 调度器决定 Pod 在节点上的调度方式，确保节点资源被最大化利用。当节点资源不足时，它们也决定[Pod 驱逐优先级](https://kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/#eviction-policy)的顺序。

### 利用垂直与水平自动伸缩优化工作负载的分配

Kubernetes 的自动伸缩功能确保只为已消耗的资源付费。Kubernetes 提供两种 Pod 自动伸缩机制：

- [HorizontalPodAutoscaler](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/)：基于 Pod 资源利用率增加或删除 Pod
- [VerticalPodAutoscaler](https://github.com/kubernetes/autoscaler/tree/master/vertical-pod-autoscaler)：提高或降低 Pod 容器的资源（CPU 与内存）request 以匹配实际用量

借助自动伸缩，Kubernetes 可以通过确保使用大小与数量合适的 Pod，快速适应需求变化。这在减少资源浪费与成本的同时改善了性能。

### 用 Affinity 与 Taints/Tolerations 控制 Pod 调度

Kubernetes 的 [Affinity](https://kubernetes.io/docs/tasks/configure-pod-container/assign-pods-nodes-using-node-affinity/) 与 [Taints and Tolerations](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/) 允许用户控制 Pod 在集群中被调度到哪里。当集群中存在专门用于运行特定工作负载（例如 CPU 加速型工作负载）的节点时，这一点尤其重要。如果一个并不消费这些资源的 Pod 被分配到这种节点上，就会造成资源浪费。通过定义 affinity 与 taints/tolerations，可以限制哪些 Pod 允许被调度上去。这确保那些真正会用到这些专门资源的工作负载的 Pod 会被调度到该节点。

## 结论

最近一项调研预计，[超过 88% 的组织](https://www.javelynn.com/cloud/kubernetes-adoption-security-and-market-trends-report-2021/)已经使用 Kubernetes 支撑其生产工作负载。尽管这印证了 Kubernetes 在支撑容器编排方面日益增长的受欢迎程度，但这个复杂的生态也有其固有挑战。对于运行复杂 Kubernetes 集群以支撑动态工作负载的组织来说，过度配置计算资源是一种常见构造。虽然按需利用资源支持了高可用，但这些组织常常不得不应对成本超支。

计算资源消耗及相关成本的传统方法大多行不通，或者手工实现起来过于令人困惑。随着组织成熟，你可能希望通过策略性地使用资源来优化支出。FinOps 方法论通过把成本、敏捷性与质量在 Pod 级融合起来，帮助实现云成本管理。

**为什么选 Finout**：AWS 按实例向你收费，而你真正关心的是 Pod。无需 agent 集成，利用你现有的 Datadog 或 Prometheus，就能拿到 Pod 级粒度的支出明细。换句话说——把 AWS kubernetes 加进你的 CUR。[联系我们了解更多](http://finout.io/contact)。

---

## 总结

- **成本治理的起点是「能算」，不是「能省」。** 没有 Pod 级归因，任何优化都无法验证效果。归因链路的顺序是固定的：云账单（CUR）→ 集群 → namespace（ResourceQuota 已限定份额）→ Pod（requests/limits 决定分摊权重）→ label（映射到业务单元）。任何一环缺失，下游就只能是估算。
- **requests 与 limits 承担了两件不同的事，别混为一谈。** requests 影响**调度与分摊**（Pod 占了多少可分配资源、账单该记多少），limits 影响**运行时隔离与驱逐**（超了会不会被杀）。只设 limits 不设 requests，成本会被低估；只设 requests 不设 limits，邻居会被饿死。
- **QoS 是调度器的隐性输入。** Guaranteed / Burstable / Best Effort 不是标签而是行为契约：节点压力出现时，驱逐顺序由它决定。想清楚哪些工作负载可以牺牲，比统一把所有 Pod 调成 Guaranteed 更实际——后者往往意味着更高的资源预留与更低利用率。
- **HPA 与 VPA 解决的是不同层次的浪费。** HPA 调**副本数**（应对负载波动），VPA 调**单副本的 request**（应对长期高估）。两者同时开启需要小心：HPA 依据的是利用率百分比，而 VPA 会改分母，历史上二者并行容易产生振荡。
- **专用节点必须配污点。** 给 GPU 或高主频节点打 taint、只让需要它的工作负载 tolerate，是把「资源不对称」变成成本收益的前提；否则这些昂贵节点会被普通 Pod 占满，你为没用到的能力付费。
- 一句话：Kubernetes 的成本问题本质上是**申请量与真实用量的偏差**，FinOps 做的事是把这个偏差变得可见、可归因、可收敛。
