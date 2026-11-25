# 不再是新手：我第一次以演讲者身份参加 KubeCon + CloudNativeCon 的收获

> 原文标题：Newbie No More: Lessons from My First KubeCon + CloudNativeCon as a Speaker
> 原文链接：https://www.cncf.io/blog/2025/06/10/newbie-no-more-lessons-from-my-first-kubecon-cloudnativecon-as-a-speaker/
> 发布日期：2025-06-10
> 原文作者：Sandipan Panda

---

## 核心要点

- 作者在 KubeCon + CloudNativeCon Europe 2025 完成人生第一场线下演讲，与 Hezhi Xie 在 Kubeflow Summit 分享「Empowering ML Workloads with Kubeflow」。
- 演讲覆盖 Kubeflow 的两条新能力：Training Operator 支持在 Kubernetes 上跑 JAX 分布式训练，以及一个自动化 LLM 超参调优的高层 API。
- 大会最受关注的技术主线是 Dynamic Resource Allocation（DRA），至少十场 session 以它为主题或关键参照。
- Kind 可以用来在本地模拟大规模集群复现 DNS / kube-proxy 性能问题，benchmark 中 nftables 的表现比 iptables 高出数个数量级。
- Datadog 通过给 Cluster Autoscaler 加 gRPC expander、配合 Node Group Set 与 Instance Score Controller，在数十个集群上优化装箱、节省了数百万美元成本。
- 作者观察到的三条趋势：云原生 MLOps 走向生产就绪、基础设施可观测性与测试前置、以及社区文化本身成为议题。

## 导读

这篇文章是一个首次演讲者的会议笔记：一半是「我讲了什么」，一半是「我听了什么」。Kubeflow 那条线讲的是 MLOps 在 Kubernetes 上真正开始处理生产问题——多租户隔离、成本感知调度、全生命周期元数据。他选的五场演讲则拼出了 2025 年基础设施层的关注点：用 Kind 做规模化测试、用扩展版 Cluster Autoscaler 省成本、给 DaemonSet 做垂直扩缩、以及 DRA 这个贯穿全场的新主题。对打算投稿第一次演讲的人，文末那份「该听什么」的清单比技术细节更有参考价值。

---

### 引言

四月的伦敦从未如此带电。从踏进 ExCeL 展馆的第一步，到走廊里的闲聊，KubeCon + CloudNativeCon Europe 2025 是一场由新想法、熟面孔和那些我们都为之而活的「啊哈」时刻组成的旋风。作为第一次线下演讲的人——而且是我人生第一场会议——我带着同样的兴奋与紧张抵达现场。下面我把这些经历、我听过的演讲，以及正在塑造我们这个生态的更宏观趋势逐一展开。

### 我的演讲：「用 Kubeflow 赋能 ML 工作负载」

#### 铺垫

我和 Hezhi Xie 在 Kubeflow Summit 上共同演讲了[「Empowering ML Workloads with Kubeflow: JAX Distributed Training and LLM Hyperparameter Optimization」](https://sched.co/1u5iT)。

我们深入讲了两项对 Kubeflow 能力的重大扩展：

**JAX 分布式训练**
我们展示了 Kubeflow Training Operator 现在如何支持在 Kubernetes 上使用 JAX 运行分布式训练负载，让高性能计算能够无缝扩展。

**LLM 超参自动调优**
我们演示了一个用于调优 LLM 超参的高层 API，它把 Kubernetes 中的超参优化过程自动化。

感谢 [DevZero](https://www.devzero.io/) 团队放大这项工作，也感谢你们一路以来的支持与鼓励。❤️

{{< figure src="/images/posts/cncf/1225-newbie-no-more-lessons-from-my-first-kubecon-cloudnativecon-as-a-speaker/01-kubeflow-tracks.svg"
    caption="两条能力扩展挂在同一套 Training Operator 之上：向下把 JAX 的分布式训练编排进 Kubernetes，向上用一个高层 API 把 LLM 超参搜索自动化。" >}}

### 我听过的演讲

整个活动期间，我把日程围绕那些能推动 Kubernetes、MLOps 与基础设施效率前进的场次来安排。以下是几个亮点：

**1.**[**用 Kind 测试 Kubernetes 极限的技术与洞见**](https://sched.co/1uSO2)

来自 Google 的 Antonio Ojea 和 Katarzyna Lach 展示了 Kind 如何模拟大规模集群，从而在本地定位 DNS 与 kube-proxy 性能问题的根因。他们强调把问题拆解成窄范围的 API 交互、并脚本化可复现的测试，这一点令人大开眼界——在他们的 benchmark 里，nftables 的表现比 iptables 高出数个数量级。

**2.**[**更聪明地扩缩，而非更费力：扩展 Cluster Autoscaler 如何省下数百万**](https://sched.co/1txA8)

演讲者：Rahul Rangith 与 Ben Hinthorne，Datadog

Datadog 的分享详细介绍了他们如何用一个 gRPC expander 扩展 Cluster Autoscaler，在选择实例类型时同时评估成本、性能与可靠性。他们展示的 Node Group Set 与 Instance Score Controller 模式，让他们能通过优化数十个集群上的装箱（bin-packing）节省数百万美元。

**3.**[**下一代 DaemonSet 自动扩缩**](https://sched.co/1tx8F)

Adam Bernot（Google Cloud）与 Bryan Boreham（Grafana Labs）提出了一项 Vertical Pod Autoscaler 增强，用于按节点粒度调整 DaemonSet 的资源 requests。他们演示了作用域化的 VPA 如何在无需手工调参的情况下适配 CPU 分配，凸显出 Kubernetes 正在演进以更高效地处理异构集群。

**4.**[**辛辣观点：Kubernetes「Paintainers」带来火力**](https://sched.co/1txH0)

Ian Coldwater、Marly Salazar、Jeffrey Sica、Kat Cosgrove 和 Xander Grzywinski 以 Hot Ones 的风格登台，激发出关于治理、被高估的流行词（AI/LLM 与 GitOps 的 UX 高居榜首）以及如何防止倦怠的坦率洞见。他们关于设定边界、为身心健康发声的诚恳建议，有力地提醒了人们开源中「人」的那一面。

**5.**[**学习 lounge：CNCF Kubernetes 认证**](https://sched.co/1vpxc)

演讲者：Chad M. Crowell（KubeSkills）

- 一次对 CKA/CKS 考试技巧的快速串讲——非常适合想验证自身 Kubernetes 功底的新人。

### 正在浮现的趋势

**云原生 MLOps 的成熟**

Kubeflow 相关场次密集围绕生产就绪展开：多租户隔离、成本感知调度，以及全生命周期的元数据追踪。很明显，云原生世界里的 ML 不再是实验性的东西——它正在成为企业标配。

**基础设施可观测性与测试**

从 Kind 驱动的混沌测试到 autoscaler expander，社区正在加倍投入内置可观测性与投产前验证。「尽早测试、处处监控」是我听到最多的一句箴言。

Dynamic Resource Allocation（DRA）今年成了一个重要主题，至少十场会议以它为主要焦点或关键参照点。

**社区与文化关注**

KubeClash 这类圆桌讨论与社交活动再次印证：即使在混合办公时代，人与人之间的连接仍然是开源的心跳。

### DevZero 展台与社区氛围

场次之间，我在 DevZero 展台待了一段时间，我们关于云成本优化的现场演示吸引了稳定的观众。亮点包括：

- 由现场插画师定制的 LEGO 小人仔
- 复古电脑与 LEGO 套装的抽奖
- 与平台和 DevOps 负责人的早餐圆桌

展台上的对话让一件事变得很清楚：各团队都在积极寻找更好的办法，在不牺牲性能的前提下减少云上浪费。这正是我们在 DevZero 正在构建的东西——一个[Kubernetes 成本优化](https://www.devzero.io/platform)平台，根据真实工作负载行为自动调整 CPU 与内存规格。

从走廊闲聊到会后派对（KubeClash 太赞了！），我们都应该留出时间给有意义的连接。

### 最后的一些想法

KubeCon + CloudNativeCon EU 2025 不只是一场会议——它提醒了我云原生生态有多么活跃、演进有多么快，尤其是在与 ML 交叉的地带。我带着满电的状态离开伦敦，也对这个驱动开源前进的社区有了更深的感激。

> 💡 **译注**：为什么一个「会议笔记」值得读？因为 KubeCon 的议程本身就是一份行业路标——真正值得关注的不是某场演讲的结论，而是**同一个主题在多少场 session 里反复出现**。作者点出 DRA 出现在至少十场会议里，这比任何单场分享都更能说明 2025 年基础设施层正在往哪走：从「按 Pod 申请资源」走向「由驱动动态分配设备与资源」。同理，Kind 与 autoscaler 的两场分享指向同一条工程习惯——把「生产环境才会暴露的问题」尽可能提前到本地与投产前验证。

---

## 总结

- **DRA 是 2025 年的主线**：至少十场 session 以 Dynamic Resource Allocation 为主题或关键参照，说明资源分配模型正在从静态 request 转向动态分配。
- **测试正在左移**：Kind 模拟大规模集群复现 DNS / kube-proxy 问题，把根因定位从生产环境搬回本地，配合脚本化测试做到可复现。
- **成本优化靠的是调度策略而非砍资源**：Datadog 用 gRPC expander + Node Group Set + Instance Score Controller 优化装箱，在数十个集群上省下数百万美元。
- **DaemonSet 也开始做垂直扩缩**：按节点粒度调整 requests，解决异构集群里「一套 request 打天下」的浪费。
- **MLOps 已过实验期**：Kubeflow 场次讨论的是多租户隔离、成本感知调度与元数据追踪，都是生产问题而非 demo 问题。
- 一句话概括：第一次演讲的最大收获，是发现自己的题目恰好落在社区正在集体转向的方向上。
