# CNCF 与可持续性：云原生项目如何塑造绿色科技运动

> 原文标题：CNCF and sustainability: how cloud native projects are shaping the green tech movement
> 原文链接：https://www.cncf.io/blog/2024/10/01/cncf-and-sustainability-how-cloud-native-projects-are-shaping-the-green-tech-movement/
> 发布日期：2024-10-01
> 原文作者：Maryam Tavakkoli

---

## 核心要点

- 数据中心约占全球用电量的 1%，资源过度供给（over-provisioning）是最容易消除的浪费来源。
- Kubernetes 的三层扩缩容（HPA / VPA / Cluster Autoscaler）解决的是"按需取用"问题：工作负载只消耗它真正需要的资源。
- KEDA 把扩缩容的触发信号从 CPU/内存扩展到事件源，让"没人用的时候就不该有副本"成为默认行为。
- KubeGreen 走另一条路：在夜间、周末等低峰时段直接关停非关键工作负载，属于"计划性休眠"而非弹性伸缩。
- KubeEdge 把计算推到数据产生的地方，减少长距离数据传输带来的能耗与带宽开销，对 IoT 场景尤其关键。
- Prometheus 提供的是"可见性"这一前置条件——没有资源用量的实时指标，其余优化都无从判断是否必要；而 Karpenter 与 Green Software Foundation 虽不属于 CNCF，分别补上了节点供给效率与低能耗编码两块拼图。

## 导读

云计算的能耗问题很容易被讲成道德议题，但真正能改变数字的是工程手段：少开机器、开得刚好、不用时关掉、把计算搬到数据旁边。这篇文章按这个顺序盘点了 CNCF 生态里与绿色科技直接相关的项目——Kubernetes、KEDA、KubeGreen、KubeEdge、Prometheus，并顺带提到生态外的 Karpenter 与 Green Software Foundation。它的价值不在于给出精确的节能量（文中没有），而在于把"可持续"拆成了一条可执行的链路：先观测，再决策，再供给，最后休眠。

---

本文将探讨那些直接贡献于绿色技术、帮助企业对齐可持续性目标的 CNCF 项目。

近年来，围绕可持续性的讨论已经走出传统行业，进入技术领域。随着数据中心、云平台和数字服务对现代生活变得愈发关键，它们的环境影响已经无法被忽视。通过让企业优化资源消耗、减少碳足迹、提升运营效率，CNCF 项目正在为更可持续的技术实践做好准备。

## 云的环境足迹

云计算的环境足迹相当可观。为全球数百万台服务器供电需要巨大的能源，而低效的资源利用会带来浪费。根据研究，数据中心大约占全球用电量的 1%。不过，云原生技术——如 Kubernetes 以及其他 CNCF 项目——提供了一条新路径：优化资源使用、减少浪费，并支撑更可持续的基础设施管理。

> 💡 **译注**：为什么"1% 的全球用电"值得单独做一套技术栈？因为这个数字的分母极大，1% 已经相当于一个中等国家的用电量；而且它与传统行业的关键差异在于自动化程度——数据中心的负载曲线、资源配额、节点生命周期全都在软件控制之下。也就是说，这里的浪费几乎全部是"可以靠配置和调度消除的浪费"，而不是物理定律决定的损耗。这是云原生能对可持续性做出实质贡献的根本原因。

下图把这几个项目按"观测 → 决策 → 供给 → 休眠"串成一条链路，可以看出它们并不互相替代，而是各管一环：

{{< figure src="/images/posts/cncf/950-cncf-and-sustainability-how-cloud-native-projects-are-shaping-the-green-tech-movement/01-energy-chain.svg"
    caption="资源效率的四段链路：Prometheus 提供用量事实，HPA/VPA/KEDA 据此决策，Karpenter 决定开多少节点，KubeGreen 在低峰时段把非关键负载关掉。" >}}

## 1. Kubernetes：规模化的资源优化

CNCF 绿色技术生态的核心是 **Kubernetes**——容器编排事实上的平台。Kubernetes 通过按需动态伸缩资源，让组织能够高效地运行容器化应用。

[**Horizontal Pod Autoscaler**](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale-walkthrough/)、[**Vertical Pod Autoscaler**](https://github.com/kubernetes/autoscaler/tree/9f87b78df0f1d6e142234bb32e8acbd71295585a/vertical-pod-autoscaler) 与 [**Cluster Autoscaler**](https://github.com/kubernetes/autoscaler/tree/master/cluster-autoscaler) 等能力，确保工作负载只消耗它们需要的资源，通过避免过度供给来降低能耗。Kubernetes 优化基础设施使用的能力，在最小化大规模云环境的能源足迹方面起着关键作用，让数据中心以高效且可持续的方式运行。

## 2. KEDA：事件驱动的自动伸缩

[**KEDA**](https://keda.sh/)（Kubernetes Event-Driven Autoscaling）是另一个在资源效率上扮演关键角色的 CNCF 项目。KEDA 允许 Kubernetes 基于事件驱动的模式来伸缩工作负载，确保资源随实际需求动态调整。通过自动伸缩应用，KEDA 帮助避免过度供给并最小化能耗。

有了 KEDA，应用只在被特定事件触发时才消耗资源，这使它成为希望优化基础设施、减少云原生环境能源浪费的组织的理想方案。

## 3. KubeGreen：Kubernetes 集群里的节能

[**KubeGreen**](https://kube-green.dev/) 是 Kubernetes 生态中的一个项目，专门用于降低集群能耗。它的做法是在需求低迷的时段——比如非高峰时段或周末——伸缩或直接停掉非关键工作负载。

通过在不需要时暂停工作负载、保留资源，KubeGreen 让组织能够显著降低其 Kubernetes 集群的能源足迹。这一特性使 KubeGreen 成为希望把基础设施管理实践与可持续性目标对齐的企业的关键工具。

## 4. KubeEdge：可持续的边缘计算

边缘计算的兴起是降低云基础设施能源需求的另一个重要因素。[**KubeEdge**](https://kubeedge.io/) 是 CNCF 项目，把 Kubernetes 延伸到边缘，让应用运行在离数据产生地更近的地方，从而减少长距离数据传输的需要。

通过在边缘处理数据，KubeEdge 降低了集中式云数据中心的能耗与带宽消耗。这对 **IoT 环境**尤其重要——在那里，大量数据被持续不断地生产出来。KubeEdge 帮助组织优化电力消耗，为边缘侧更可持续的技术运营做出贡献。

## 5. Prometheus：为可持续基础设施做监控

[**Prometheus**](https://prometheus.io/) 是领先的开源监控与告警工具包，在让云基础设施更可持续这件事上扮演着关键角色。通过提供资源使用的实时指标，Prometheus 让组织能够密切监控 CPU、内存与网络消耗。这种可见性帮助团队识别低效之处，并优化工作负载以最小化能耗。

Prometheus 能揭示资源瓶颈与利用不足的基础设施，这让企业可以采取主动措施降低环境影响，例如关停闲置服务器，或为效率而优化工作负载。

## 6. Karpenter：Kubernetes 的高效自动伸缩

[**Karpenter**](https://karpenter.sh/) 虽然不属于 CNCF，但它是 AWS 的一个开源项目，增强了 Kubernetes 中的集群自动伸缩能力，与追求可持续性的组织高度相关。通过实时把计算资源调整到合适大小并优化节点放置，Karpenter 减少了闲置基础设施与能源浪费。它的动态伸缩策略让工作负载只消耗所需资源，从而显著降低成本和能耗。

## 7. Green Software Foundation：推进节能编码

[**Green Software Foundation**](https://greensoftware.foundation/) 通过聚焦节能软件开发，补足了 CNCF 的可持续性目标。这一非营利倡议推广可持续的编码实践，帮助开发者构建能耗与碳足迹更低的应用程序。

虽然它不是 CNCF 项目，但其最佳实践、工具包与研究为更广泛的绿色科技运动做出了贡献，确保为云原生基础设施提供动力的软件，与基础设施本身一样节能。

## 结语：超越 CNCF——为更绿色的未来协作

虽然 Kubernetes、KEDA、Prometheus 等 CNCF 项目正在推动绿色云原生基础设施的创新，更广泛的开源生态同样扮演着关键角色。Karpenter 这样的工具与 Green Software Foundation 这样的倡议表明，可持续性并不局限于任何单一组织或项目。跨技术领域的协作是降低数字基础设施环境足迹的关键；随着越来越多项目采纳绿色实践，云原生技术的未来有望更加可持续。

> *我很想听听你对这篇文章的想法与反馈。* ***让我们一起继续学习、分享、演进！****下次见！*

我的全部链接都放在[**这里**](https://linktr.ee/maryamtavakkoli)。

---

## 总结

- **可持续性在云原生语境下等于资源效率**：不是买绿电，而是让 CPU、内存、节点都别闲着也别过配。
- **清单要按作用层理解**：Kubernetes 提供机制，KEDA 扩展触发信号，KubeGreen 管低峰关停，KubeEdge 换计算位置，Prometheus 提供事实依据——它们不是并列的"七个方案"。
- **"看不见就管不了"是这一领域最硬的约束**：没有 Prometheus 这类指标系统，HPA 的阈值、Karpenter 的节点选择、KubeGreen 的关停窗口都只是拍脑袋。
- **生态边界要看清**：文中 7 项里明确属于 CNCF 的只有 Kubernetes、KEDA、KubeEdge、Prometheus 四项；KubeGreen 是 Kubernetes 生态项目，Karpenter 由 AWS 开源，Green Software Foundation 是独立基金会，并称会让人误判支持来源。
- **节能量要自己量**：原文只给出"数据中心约占全球用电 1%"这一个宏观数字，没有任何单项优化的实测收益，落地时务必先建基线再谈效果。
- 一句话概括：绿色云原生的真正抓手是"按需"，而按需的前提是"可观测"。
