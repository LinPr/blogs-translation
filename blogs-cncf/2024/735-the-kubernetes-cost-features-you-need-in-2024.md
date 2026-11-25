# 2024 年你需要的 Kubernetes 成本能力

> 原文标题：The Kubernetes cost features you need in 2024
> 原文链接：https://www.cncf.io/blog/2024/02/29/the-kubernetes-cost-features-you-need-in-2024/
> 发布日期：2024-02-29

---

## 核心要点

- 成本治理的第一步是集中化：把多云、多集群的云支出汇总到一个统一视图，团队才能同时看到整体花费与单个应用/服务的成本。
- 浪费的主要来源是资源请求与限制设置不当；Goldilocks 这类开源工具用 VPA 的推荐值帮你把 requests/limits 调到正确区间。
- 集群数量增长后，「每个集群是否过度或不足预留」必须单独分析，否则节点伸缩的效率损失会被整体账单掩盖。
- 成本要按 workload、namespace、label 三个维度分摊，并接入云厂商的账单数据，让分摊结果基于真实用量而不是估算。
- QoS 类别同时决定 Pod 的调度优先级与驱逐顺序，所以降本必须与 QoS 一起调，否则省下的钱会以稳定性为代价。
- 这一整套能力最终要落进 FinOps 框架：让团队对自己的云用量负责，并利用 Kubernetes 的自动伸缩在满足需求的同时不产生过量支出。

## 导读

Kubernetes 的成本问题很少是「单价太贵」，而更多是「看不见」和「调不准」：集群一堆、团队一堆、namespace 一堆，账单却只有一个总数。这篇文章把成本能力当成一组可交付的功能来组织，从集中化视图、跨团队口径统一，到浪费识别、跨集群容量分析、workload 级分摊、接入云账单，最后收在 QoS 与 FinOps 上。它的实用之处在于给出了一条清晰的推进顺序：先能看见，再能归因，最后才能优化，而且每一步都指出了具体的开源工具或产品能力。全文的 TL;DR 七条可以直接当作平台团队的成本能力清单。

---

在快速演进的 Kubernetes 生态里，有效管理成本和保证运行效率同样关键。要在 2024 年把向云原生技术的转型收益最大化，你需要一份 Kubernetes 成本优化的路线图，涵盖如何把资源调到合适规格、如何集中管理成本、如何对齐团队、以及如何消除浪费的云支出。对平台工程与开发团队来说，这意味着要更好地理解跨多个集群、多个团队的云成本。那么，在接下来这一年里，你需要哪些 Kubernetes 成本能力，才能更有效地管理 K8s 云用量，同时又保住可靠性与安全性？

## TL;DR

1. 用真实的云支出与工作负载用量，分析跨集群、跨聚合维度、跨时间区间的历史成本
2. 逐个评估应用，找到在不负面影响应用性能的前提下降低成本的机会
3. 通过合理设置资源 requests 与 limits，把 CPU 与内存利用率提到最高
4. 把 Kubernetes 用量成本按开发团队与应用拆分后报给财务团队
5. 分析跨多个集群的集群容量与用量
6. 与云厂商的账单集成，按 workload、namespace 或 label 计算 Kubernetes 成本，以改进成本分析
7. 改进服务质量（QoS）控制，提升效率与性能

## 集中管理 Kubernetes 成本

集中管理 Kubernetes 成本，是在 K8s 环境里建立有效财务监督的第一步。要就「什么在起作用、什么不起作用」做出有依据的决策，你需要一个清晰统一的云支出视图。这让组织内各团队能看到 Kubernetes 支出的全貌，也能洞察单个应用与服务的成本，帮助开发者做出优化云支出的决策。集中式[成本管理](https://www.fairwinds.com/blog/kubernetes-platform-cost-management-reporting)确保你能快速识别并处理差异与可能的超支。

## 跨团队对齐成本口径

在短暂易变的云原生环境里，不同团队可能有各自独特的资源使用方式，导致整体成本管理出现不一致。把成本管理实践在各团队间标准化，能确保做法统一，降低预算超支风险，并培育一种包含财务可见性与问责的[自助服务文化](https://www.fairwinds.com/blog/7-building-blocks-for-a-successful-internal-developer-platform-for-kubernetes)。

## 减少 Kubernetes 成本浪费

过度或低效的[资源利用](https://www.fairwinds.com/blog/how-to-correctly-set-resource-requests-and-limits)是 Kubernetes 环境里云支出浪费最常见的来源之一。寻找能识别低利用率资源的工具，可以显著降低成本，例如 Goldilocks。[Goldilocks](https://www.fairwinds.com/goldilocks) 是一个开源工具，帮你把资源 requests 与 limits 设对。

> 💡 **译注**：为什么 requests/limits 设错会同时造成「浪费」和「不稳定」？在 Kubernetes 里，**requests** 决定调度器把 Pod 放到哪个节点（节点上 requests 之和不能超过可分配资源），**limits** 决定 cgroup 层面的硬上限。requests 设得过低，节点会被超卖、Pod 争抢 CPU 并触发节流；设得过高，节点看起来很忙但实际利用率很低，集群自动伸缩器（Cluster Autoscaler）会误判需要扩容，于是你为闲置容量付费。Goldilocks 的做法是读取 VPA 在 Recommendation 模式下给出的历史用量推荐值，把「真实用量」摆到你面前，而不是让你凭直觉填数字。

## 跨集群优化 K8s 成本

随着组织越来越多地采用 Kubernetes，大多数组织开始运行多个 Kubernetes 集群。集群数量增长后，理解并优化每个集群的成本就比以往更重要。要做到这一点，你需要分析集群用量、识别过度或不足预留的集群，并相应地调整资源分配，以实现[最优成本效率](https://www.fairwinds.com/blog/how-to-implement-finops-and-increase-your-kubernetes-cost-avoidance)。

下图示意从多集群原始用量到可执行成本决策的链路：

{{< figure src="/images/posts/cncf/735-the-kubernetes-cost-features-you-need-in-2024/01-cost-pipeline.svg"
    caption="成本能力的四个阶段：先把多集群数据集中，再按 workload/namespace/label 归因，然后接入云账单校准，最后用 rightsizing 与 QoS 控制把优化真正落地。" >}}

### 分摊工作负载成本

在细粒度上跟踪成本（包括针对具体工作负载的分析），是准确[成本分摊](https://www.fairwinds.com/blog/kubernetes-cost-allocation-updates-to-fairwinds-insights)的关键。提供细致的视图，能让你的开发团队与组织理解云支出流向了哪里，以及哪些工作负载最耗资源。这使预算决策更有依据。

### 优化 Kubernetes 成本

评估单个应用与工作负载的成本效率，是 Kubernetes [成本优化](https://www.fairwinds.com/blog/6-kubernetes-cost-control-strategies-you-need-for-2023)的关键一环。你可以通过评估资源是否被有效使用、再做调整来实现这一点。使用能提供准确、最新数据的[方案](https://www.fairwinds.com/insights)，可以帮助你在不牺牲应用性能的前提下降低成本。

### 把 Kubernetes 工作负载调到合适规格

[Rightsizing](https://www.fairwinds.com/blog/setting-rightsizing-kubernetes-workloads)（规格调优）指的是调整 CPU 与内存资源分配，使其匹配应用的真实用量需求。这不仅能提升整体效率，也能帮你确保应用拿到发挥最佳性能所需的资源。Rightsizing 既能帮你避免过度预留（因而浪费支出），也能帮你避免潜在的性能问题（导致应用或服务的用户不满）。

### 在 Kubernetes 中实施成本回显

[成本回显（cost showback）](https://www.fairwinds.com/blog/finops-maturity-model-applied-to-kubernetes)要求把用量成本回报给负责构建与维护这些消耗云支出的应用和服务的团队或部门。成本回显带来的透明度会鼓励问责，帮助团队理解自己对整体预算的影响，并促使他们按需优化资源使用。

### 分析多集群成本与用量

分析[多个集群](https://www.fairwinds.com/blog/three-steps-to-streamlining-kubernetes-multi-cluster-management)的成本与用量，能提供关于整体支出模式的洞察，包括闲置资源的成本与节点伸缩的效率。如果你的组织希望在多个运营领域优化 Kubernetes 环境的云支出，这一层分析至关重要。

### 集成云账单

[集成云账单数据](https://www.fairwinds.com/blog/kubernetes-cost-allocation-updates-to-fairwinds-insights)能确保你的云成本计算基于真实用量，从而对支出提供更准确、更深入的可见性。这种集成是让 Kubernetes 支出与整体业务目标对齐的关键方式。

### 服务质量与成本控制

在成本优化与[服务质量](https://www.fairwinds.com/blog/check-out-the-specifics-of-our-new-goldilocks-upgrade)（[QoS](https://kubernetes.io/docs/tasks/configure-pod-container/quality-service-pod/)）之间取得平衡至关重要，因为 QoS 决定 Pod 如何被调度与驱逐（Kubernetes 会给 Pod 分配 QoS 类别）。

对应用规格调优实施控制与建议（使用 Goldilocks 或 [Fairwinds Insights](https://www.fairwinds.com/insights)），是你确保成本节省不以应用性能与可靠性为代价的另一条途径。

## 采用 FinOps 框架

上述所有成本能力都能帮你管理 Kubernetes 成本，并直接对应到[采用 FinOps 方法](https://www.fairwinds.com/blog/how-to-implement-finops-and-increase-your-kubernetes-cost-avoidance)。这让财务管理与云计算动态变化的特性相匹配。FinOps 框架鼓励持续优化与财务责任，帮助你的组织把 Kubernetes 投资用到极致。有了合适的方案，FinOps 能够：

- 让团队对自己使用的 Kubernetes 云资源负起责任
- 即使在短暂易变的环境中也能做数据驱动的决策
- 利用 Kubernetes 的自动伸缩能力满足需求，而不产生过量的云支出

如果你的组织希望提升 Kubernetes 成本管理，采用这些实践能帮你优化工作负载，在成本与性能、安全之间取得平衡，构建可持续的云原生未来。

Fairwinds Insights 可以帮你把容器工作负载调到合适规格、自动化安全、简化合规，并通过自动化策略执行来确保合规。[今天就开始吧！](https://www.fairwinds.com/insights-getstarted)

## 总结

- **顺序不能颠倒**：集中化视图 → 跨团队口径 → 浪费识别 → 跨集群容量 → workload 分摊 → 云账单校准 → QoS 控制，每一步都依赖前一步的数据。
- **requests/limits 是最大的杠杆**：它同时决定调度、超卖、节流与扩缩容判断，设错的代价既体现为账单也体现为稳定性。
- **分摊必须基于账单而非估算**：接入云厂商 billing 数据后，workload/namespace/label 维度的成本才有意义，否则只是按比例摊派的假象。
- **QoS 是成本与可靠性的交界点**：Guaranteed/Burstable/BestEffort 决定驱逐顺序，激进降本会先牺牲 BestEffort 的负载。
- **cost showback 是治理手段，不只是报表**：把成本回报给负责团队，才能把「优化」从平台团队的独角戏变成各团队自己的目标。
- **最终形态是 FinOps**：持续优化、数据驱动、用自动伸缩匹配需求，这三件事同时成立时，Kubernetes 的成本才算被真正管住。
