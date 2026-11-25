# 提升 Kubernetes 长期容量规划与云成本的 4 种方法

> 原文标题：4 ways to improve long term Kubernetes capacity and cloud costs in Kubernetes
> 原文链接：https://www.cncf.io/blog/2023/09/07/4-ways-to-improve-long-term-kubernetes-capacity-and-cloud-costs-in-kubernetes/
> 发布日期：2023-09-07
> 原文作者：Danielle Cook

---

## 核心要点

- Kubernetes 把资源抽象成 namespace / workload / cluster，这层抽象在简化管理的同时切断了「资源用量」与「实际云账单」之间的直接对应关系，是 FinOps 落地 K8s 的第一道坎。
- 第一步不是省钱而是**看清**：先用 namespace 与 label 建立「架构方案（architectural scheme）」，才能按命名空间、按工作负载、按集群三个维度切分用量。
- 有了分组之后，Prometheus 负责按 namespace / label 追踪支出，Goldilocks 负责校准 CPU 与内存的 request / limit 配置，避免长期过配。
- 成本数据要**累积**：按月、按季度复盘，攒满 12 个月才能识别用量的陡增陡降，进而做容量规划与成本预测。
- 最后一步是归因与 chargeback：把成本按构建/项目回摊到业务单元，既能发现不再需要的资源与「被过度服务」的工作负载，也能让每个团队的云支出有明确的预算边界。
- 容量规划的正确姿势是用历史真实数据反推该预留多少硬件，而不是拍脑袋——有时为了提高可靠性，反而应该上调 limits、接受成本上升。

## 导读

云成本优化几乎是所有团队当下的必答题，而当生产负载迁到 Kubernetes 之后，问题的性质变了：Kubernetes 用共享节点承载多个工作负载，成本效率提高了，但「这个 namespace 到底花了多少钱」变得难以回答。这篇文章来自 Fairwinds，给出的不是一堆省钱技巧，而是一条从可见性到归因的递进路径——先建分组，再追踪支出，再聚合趋势，最后做归因与容量规划。它最实用的地方在于明确了顺序：没有第一步的 namespace 与 label 体系，后面三步都无从落地。读完之后你能拿到一套可以直接照着排期的四步实施清单。

---

如今，谁**不**在寻找降本增效的办法呢？不确定的经济环境让许多组织重新审视云成本，思考如何把它变得更具效率。云计算与云原生技术帮助很多公司在这个商业环境中保持了竞争力，因此不少团队正在把[生产负载](https://www.fairwinds.com/blog/scale-kubernetes-without-leaving-security-and-operational-excellence-behind)迁移到 Kubernetes。那么，团队该如何更好地理解自己的云成本，并在不牺牲可扩展性与可靠性的前提下学会在 Kubernetes 里管理它们？

## FinOps + Kubernetes

FinOps 已经帮助许多团队把云支出拆解到单元成本，让工程、财务、技术和业务团队坐到一起，基于数据做支出决策。这种对齐，加上对云支出更强的归属感，确实带来了收益；但迁移到 Kubernetes 给 FinOps 团队带来了新的挑战，包括：

- 对 Kubernetes 环境内的支出缺乏细粒度可见性
- 无法准确监控与预测 Kubernetes 成本
- 不确定如何把既有流程套用到 Kubernetes 上

Kubernetes 集群部署在共享的云实例上，这意味着同一个集群可以承载多个工作负载与应用。这虽然是一种高性价比的部署与管理方式，却也使[追踪支出](https://www.fairwinds.com/blog/5-problems-with-kubernetes-cost-estimation-strategies)变得困难。Kubernetes 引入的抽象层简化了容器化应用的管理，但同时也让「资源用量」与「实际云成本」之间的对应关系变得更难建立。对于想把 [FinOps 落到 Kubernetes](https://www.fairwinds.com/blog/how-to-implement-finops-and-increase-your-kubernetes-cost-avoidance) 上的组织来说，关键是通过理解 namespace、workload 与 cluster 各自如何消耗云资源来获得成本可见性。

> 98% 的利益相关者认为 Kubernetes 带来了运营收益，包括资源利用率提升、软件开发周期缩短，以及混合模式效率提高。
>
> [*VMWare: The State of Kubernetes 2023*](https://tanzu.vmware.com/content/ebooks/stateofkubernetes-2023)

> 💡 **译注**：为什么必须在 K8s 上「重建」一套成本体系？因为在虚拟机时代，账单条目和业务单元几乎一一对应——一台机器就是一个应用。到了 K8s，一个 Node 上可能跑着五个团队的二十个 Pod，云厂商的账单只认得那张共享实例的发票。抽象层带来的正是这种「账单粒度」与「业务粒度」的错位，所以可见性必须先于优化：先能把用量切回业务单元，才谈得上优化谁。

这四步构成一个闭环——前一步的产出是后一步的输入，而积累下来的历史数据最终回流到容量与成本规划：

{{< figure src="/images/posts/cncf/512-4-ways-to-improve-long-term-kubernetes-capacity-and-cloud-costs-in-kubernetes/01-finops-loop.svg"
    caption="FinOps 落地 Kubernetes 的四步闭环：先用 namespace 与 label 建立分组，再追踪支出、聚合趋势、做成本归因，最后用累积的历史数据回流驱动容量规划与 limits 调整。" >}}

## 1. 提升成本可见性

许多团队按「架构方案」来追踪成本。这样做可以把 Kubernetes 资源组织成逻辑分组，在多个方面都有帮助，包括管理资源、按开发团队或业务单元追踪成本，以及优化性能。

要建立架构方案，第一步是创建 namespace。有了这一层，你才能在这个 namespace 之内继续构建更细的架构概念。

以这种方式对资源分组，可以帮助你在大规模场景下理解自己的用量。借助 namespace 与 label，你可以探索多种分组方式，从而拿到容量规划与成本规划所需的可见性。你可以按 namespace、按 workload、按 cluster 来分组资源。

## 2. 追踪云支出

当你通过创建 namespace 与 label 搭好了架构方案、并用它们对资源分组之后，就可以开始追踪[云支出](https://www.fairwinds.com/blog/kubernetes-cost-monitoring)了。诸如 [Prometheus](https://prometheus.io/docs/introduction/overview/) 这样的[开源工具](https://www.fairwinds.com/open-source-software)可以帮你按 namespace 与 label 追踪支出。[Goldilocks](https://www.fairwinds.com/goldilocks) 是另一件工具，可以帮你确认工作负载配置了合适的 CPU 与内存分配。你创建的分组提供了洞察：每个 namespace、每个集群、每个工作负载各自花了多少钱。理想情况下，你还应该收集、存储并分析这些成本数据。云支出会随需求变化，因此收集足够多的数据来做跨时间的成本分析是很有帮助的。

> 82% 的组织（无论大型企业还是小企业）把管理云支出列为他们最大的云挑战。
>
> [Flexera State of the Cloud Report 2023](https://info.flexera.com/CM-REPORT-State-of-the-Cloud)

## 3. 聚合用量与成本数据

当你开始理解 Kubernetes 中的成本与用量之后，下一步就是优化性能，并把成本归属到应用、开发团队或跨集群的共享工作负载上。聚合后的信息可以帮助各个团队调整云资源使用方式，让自己的应用与服务更高效。

随着 Kubernetes 云成本数据不断累积，你可以按月、按季度回顾并[分析云用量](https://www.fairwinds.com/blog/fairwinds-insights-release-notes-12.3-12.10)，发现随时间变化的趋势。一旦你有了 12 个月的数据，就能识别应用用量的陡增或陡降，这会帮助你做更多的容量规划、成本预测与成本优化工作。

## 4. 分析构建成本

对于为他人开发应用的团队来说，分析[构建成本](https://www.fairwinds.com/kube-clinic-cost-mgmt-reg)是决定「该收多少钱」的重要依据。对于构建内部应用与服务的团队，理解云资源被消耗了多少同样有帮助。借助你的架构方案，追踪与特定构建或项目相关的资源会容易得多。它还能帮你发现那些不再需要的资源，并识别出[被过度服务的工作负载](https://www.fairwinds.com/blog/how-to-correctly-set-resource-requests-and-limits)。

成本归因模型可以让你把成本回摊给产生它的业务单元。这能提升成本的透明度，并以可视化、具体的方式向财务团队展示云支出流向了哪里。它还能帮你把内部的各个开发团队当作独立的业务实体来管理，各自有明确的预算边界。使用 chargeback（费用回摊）模型，你可以转移责任，并鼓励每个团队对云支出负责。

## 为今天，也为明天做规划

收集并分析 Kubernetes 资源数据，可以让你基于工作负载的历史真实表现，对「该预留和申请多少硬件」做出长期推断。在某些情况下，这意味着要[调整 limits](https://www.fairwinds.com/blog/kubernetes-resource-limits)、接受成本上升，以换取更好的可靠性与性能。

[Fairwinds Insights](https://www.fairwinds.com/insights) 监控云支出成本，并给出建议，帮助团队提升 Kubernetes 计算资源的效率。它的做法是提供 Kubernetes 成本的集中视图，让各团队在成本上对齐，并消除 Kubernetes 成本浪费。Insights 会收集、存储并分析云支出与工作负载用量，帮助团队理解跨多个集群、多种聚合方式以及自定义时间段内的历史成本。如果你想亲自看看 Insights 的成本能力，可以试试[免费版](https://www.fairwinds.com/insights-pricing)，或了解 Team 与 Enterprise 版本。

Kubernetes 是复杂的，[上手](https://www.fairwinds.com/kubernetes-maturity-model)并高效、有效地使用它可能颇具挑战。当你把应用与服务迁移到 Kubernetes 生产环境时，你需要知道如何监控指标、收集数据。这些信息将支撑你完成长期的 Kubernetes 成本与容量规划。

*了解如何分配并优化 Kubernetes 云资源消耗——阅读 [eBook: Understand Kubernetes Impact on Cloud Spend](https://www.fairwinds.com/understand-kubernetes-impact-on-cloud-spend)。*

---

## 总结

- **顺序不能颠倒。** 可见性 → 追踪 → 聚合 → 归因是一条有依赖的链路；跳过 namespace / label 分组直接买成本工具，最后拿到的仍然是一张切不开的账单。
- **分组维度决定分析能力。** 按 namespace、workload、cluster 三个维度打标签，才能回答「哪个团队」「哪个应用」「哪个集群」三类不同的成本问题。
- **数据要攒够周期。** 一个月的账单看不出趋势，12 个月的数据才能区分「季节性高峰」与「真实增长」，这也是容量规划和预留实例决策的前提。
- **归因不是财务动作，是管理动作。** chargeback 把预算边界显式化，让团队对云支出负责；同时它也是发现孤儿资源与过度配置最有效的手段。
- **省钱的另一面是可靠性。** 过紧的 limits 会把成本问题转化成故障问题，长期规划的目标是用真实数据找到那条平衡线，而不是把成本压到最低。

一句话概括：Kubernetes 的成本优化不是砍预算，而是先把抽象层下的用量重新对齐回业务单元，再用时间维度上的数据把「省」和「稳」调到同一个刻度上。
