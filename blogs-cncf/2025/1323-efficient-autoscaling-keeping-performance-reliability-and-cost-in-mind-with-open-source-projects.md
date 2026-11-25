# 高效自动扩缩容：用开源项目同时守住性能、可靠性与成本

> 原文标题：Efficient autoscaling: Keeping performance, reliability, and cost in mind with open source projects
> 原文链接：https://www.cncf.io/blog/2025/10/16/efficient-autoscaling-keeping-performance-reliability-and-cost-in-mind-with-open-source-projects/
> 发布日期：2025-10-16
> 原文作者：Christian Melendez（AWS）

---

## 核心要点

- 自动扩缩容本质是**三角权衡**：性能、可靠性、成本三者互斥，任何优化都在挤压另外两个角。
- **性能**别盯 CPU / 内存：真正该看的是 requests per second、延迟、队列深度、time-to-first-token、tokens per second，或云厂商的外部事件指标；没有放之四海皆准的「黄金指标」，组合通常最好。
- **降本**靠两层协作：KEDA 决定 Pod 数（right-size 工作负载），Karpenter 决定节点数（just-in-time 供给 + 模拟驱逐后合并节点）。
- **可靠性**先定 SLO：文中示例是 500 ms 延迟 @ 3,500 rps，没有这类约束就不要过度设计；再用 PDB / NDB、`terminationGracePeriodSeconds`（默认 30s，可考虑延到 90s）、`preStop`、`readinessProbe` 兜住优雅终止。
- **PDB / NDB 只管自愿中断**：spot 回收这类非自愿事件不受预算保护，必须单独测应用对突发终止的容忍度。
- `whenUnsatisfiable: ScheduleAnyway` 的拓扑分布能让 Pod 跨可用区摊开、避免过度供给，代价是可能为均匀分布多开节点。

## 导读

这是一篇把「自动扩缩容」从操作手册拉回到决策框架的文章。作者的切入点是 Kelsey Hightower 在 ContainerDays 上的一句反问——「为什么我们还在谈容器？」——由此展开：即便在 AI 时代，大家在打磨的仍然是编排、扩展与效率这些基本功。文章用三角模型把性能、可靠性、成本摆到互相拉扯的位置上，然后逐个支柱给出测量方法与开源工具：性能层面用 k6 造流量、用 VPA / krr / Goldilocks 摸资源效率；成本层面解释 KEDA 与 Karpenter 怎么一上一下配合；可靠性层面给出四条可直接抄的配置建议。最后一节把结论收在「没有银弹，扩缩容是持续过程」上，并提醒这套原则同样适用于 AI/ML 负载。文中给了一个具体的 SLO 数字（500 ms @ 3,500 rps），这是全篇最可操作的锚点。

---

*在汉堡的 ContainerDays 上，Kelsey Hightower 提了一个简单但有力的问题：「为什么我们还在谈容器？」他的观点让我深有共鸣——即便在 AI 时代，云原生社区仍在打磨容器编排、扩展性与效率的基本功。在这篇文章里，我会探讨 KEDA、Karpenter 这类开源项目如何帮你在 Kubernetes 自动扩缩容中平衡性能、可靠性与成本。*

### Kubernetes 自动扩缩容自带取舍

当我们谈 **Kubernetes 自动扩缩容**时，谈的不只是「需求涨就加副本加节点、需求降就减掉」。你必须平衡**性能**、**可靠性**和**成本**——三股力量持续互相拉扯。

我喜欢把这三个支柱想成一个**三角形**，如下图。

{{< figure src="/images/posts/cncf/1323-efficient-autoscaling-keeping-performance-reliability-and-cost-in-mind-with-open-source-projects/02-tradeoff-triangle.svg"
    caption="性能、可靠性、成本构成的三角：加资源换性能会推高成本，削资源省成本会压到可靠性，而跨区摊开 Pod 又会同时影响另外两个角。" >}}

这三个支柱天生互相拉扯。在应用性能开始下降之前，你需要加资源——这会推高成本。为了省钱，你缩资源——这又可能伤到可靠性。那怎么找到正确的平衡？我们逐个支柱看看工具与建议。

### 性能

动手扩缩容之前，你要先搞清楚**到底是什么在影响应用性能**——也就是你的用户和利益相关方真正在意的东西。多数时候，他们并不直接关心 CPU 或内存占用。这些可能是信号，但往往讲不出完整故事。

在自动扩缩容上做得成功的团队，通常跟踪的指标是 **requests per second、延迟、队列深度、time-to-first-token、tokens per second**，甚至是来自云厂商这类外部源的**事件驱动指标**。没有哪一个「黄金指标」适用于所有负载。通常，一个指标组合效果最好。

这正是 [**KEDA**](https://keda.sh/) 发光的地方。即便你现在按 CPU 或内存扩缩容，KEDA 也支持这些指标——但它同时打开了**自定义触发器与组合扩缩容规则**的门，用来应对更复杂的负载。

当你知道哪些指标真正影响性能，就能设计更聪明的扩缩容策略与阈值。目标是确保你不会以牺牲用户体验为代价去缩资源。

找到正确扩缩容配置的一个实用办法是**压测你的负载**：

- 用 **k6** 这类压测工具发送合成流量。
- 用 **VPA**、**krr** 或 **Goldilocks** 做实验，理解资源效率。
- 找出单 Pod、多 Pod，以及真实观测场景下的拐点。

即便听起来工作量不小，从这个方法起步能帮你更好地理解自己的扩缩容模式——之后可以再自动化。一个很好的自动化例子是通过 VPA 做**原地 Pod 调整（in-place pod resize）**，它能实现更动态的调优。

## 成本

自动扩缩容最大的动机之一是**效率**——只在你需要的时候、只用你需要的资源。

**KEDA** 通过聪明地扩缩 Pod 来给负载 right-size，而 [**Karpenter**](https://karpenter.sh/) 则与之互补，以成本优化的方式**即时供给节点（just-in-time）**。

它们是这样配合的：

1. 需求上升时，**KEDA 增加 Pod** 来承接增长的负载。

当 Pod 因容量不足而无法调度时，**Karpenter 供给新节点**来满足这部分需求。

Karpenter 保证只启动**必需的容量**——不多不少。

{{< figure src="/images/posts/cncf/1323-efficient-autoscaling-keeping-performance-reliability-and-cost-in-mind-with-open-source-projects/01-keda-karpenter.svg"
    caption="KEDA 与 Karpenter 的分工：扩容时后者补容量，缩容时后者合并节点；Pod 数与节点数这两个决策点，就是三角张力的落点。" >}}

需求下降时，**KEDA 缩掉 Pod**，**Karpenter** 则可以合并或移除利用率不足的节点。它会模拟节点驱逐，判断工作负载能否被塞进更少、更便宜的节点上，从而释放容量。

如果你想看实际效果，可以看我录的 **KEDA 与 Karpenter 协同**演示，或者我和 KEDA 维护者 Jan Wozniak 在 **KCD Czech & Slovak** 上共同做的分享。两者都展示了智能扩缩容如何带来显著的**成本下降与集群效率提升**。

### 可靠性

第三个支柱——**可靠性**——通常是麻烦所在。自动扩缩容会动态增删 Pod 与节点，如果你的应用没做好优雅终止或应对突变的准备，稳定性就会受影响。

动手处理可靠性之前，先明确定义你的 **SLA 与 SLO**。如果你的服务水平要求并不需要，就不要过度设计或过度花钱。举例来说，如果你的 SLA 是**在 3,500 requests per second 下延迟 500 ms**，那就按这个来设计——理解你的**错误预算**，并用它来指导取舍。

下面是一些在动态扩缩容的同时维持可靠性的实用做法：

- **把 Pod 分散到多个可用区。** 用 **pod topology spread constraints** 配合 `whenUnsatisfiable: ScheduleAnyway`，在不超配的前提下拿到高可用。注意这可能会略微抬升成本，因为为了均匀分布会多开节点。
- **使用 Pod Disruption Budgets（PDBs）与 NodePool Disruption Budgets（NDBs）**（如果你用 Karpenter）。它们能帮你管理节点合并、升级这类自愿中断。但记住——对 spot 回收这类非自愿事件，这些预算不适用。始终要测试你的应用对意外终止的容忍度。
- **优雅处理终止。** 配置 `terminationGracePeriodSeconds`（默认 30s，可考虑延长到 90s），加 `preStop` hook 做清理任务，并实现 `readinessProbe`，避免流量被路由到正在终止的 Pod。如果可能，直接在应用代码里处理 `SIGTERM` 信号。
- **主动监控节点健康。** **Node Problem Detector** 这类工具能提前暴露问题，**Karpenter 的 Node Auto Repair** 可以自动替换不健康的节点。

做对了，这些策略能让你在**不牺牲可靠性**的前提下高效扩缩容。

### 一切都是取舍

自动扩缩容没有**银弹**。每一次优化都会引入**成本**、**性能**、**可靠性**之间的取舍。

你可能从优化成本开始，然后发现性能受损；或者你专注性能，成本却膨胀起来。关键在于**把自动扩缩容当成一个持续的过程**——一段由测量、实验、精炼组成的持续旅程。

持续关注 **KEDA 与 Karpenter 的演进**——这两个项目都在快速迭代，新特性让扩缩容变得更聪明、更简单。另外记住：本文的大部分原则同样适用于 **AI 与 ML 负载**，它们带来了新的扩缩容挑战，值得未来单独探讨。

**欢迎到 AWS 展台 #210 找我聊聊**

### *作者简介*

***Christian Melendez** 是 AWS 首席专家解决方案架构师、EMEA 计算方向负责人，拥有深厚的 Kubernetes 平台工程背景，也是《Kubernetes Autoscaling》一书的作者。Christian 从 2017 年开始使用 Kubernetes，帮助大型企业（包括电信、航空、网约车公司）优化工作负载。他是 **Karpenter Blueprints** 项目的创建者，也是云原生领域自动扩缩容方案的活跃贡献者。Christian 经常就 Karpenter 与 Kubernetes 优化策略做分享和 workshop。*

> 💡 **译注**：为什么作者坚持先把 SLO 定下来再谈扩缩容？因为「该扩到多少」这个问题本身没有独立答案——它只在某个延迟目标下才有答案。给了 500 ms @ 3,500 rps 这样的约束，阈值就有了参照系：低于这个 SLO 的延迟余量是浪费的钱，高于它的延迟是欠下的债。反过来，如果不先定 SLO，团队就会陷入「按 CPU 70% 扩缩容」这种与用户体验脱钩的规则里——CPU 70% 时延迟可能早就崩了，也可能离崩还很远。

---

## 总结

- **框架**：自动扩缩容是性能 / 可靠性 / 成本的三角权衡，不是一个可以单独调好的参数；先定 SLO，才知道往哪个角让步。
- **性能侧**：用业务指标（rps、延迟、队列深度、TTFT、tokens/s）而非资源指标做扩缩容信号；用 k6 + VPA / krr / Goldilocks 找出真实拐点，再自动化。
- **成本侧**：KEDA 管 Pod 数、Karpenter 管节点数；缩容方向的关键动作是节点合并（先模拟驱逐，再决定能否塞进更少的节点）。
- **可靠性侧**：PDB / NDB 只覆盖自愿中断，spot 回收这类非自愿事件要靠应用自身容忍；`terminationGracePeriodSeconds`、`preStop`、`readinessProbe`、`SIGTERM` 处理是优雅终止的四件套。
- **容易踩的坑**：把 `ScheduleAnyway` 当成免费的跨区高可用——它确实避免超配，但会为了均匀分布多开节点，成本要单独算。
- 一句话：扩缩容不是一个要调对的旋钮，而是一段要持续测量和重新取舍的旅程。
