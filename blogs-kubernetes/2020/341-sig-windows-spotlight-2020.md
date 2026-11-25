# SIG-Windows 聚焦

> 原文标题：SIG-Windows Spotlight
> 原文链接：https://kubernetes.io/blog/2020/06/30/sig-windows-spotlight-2020/
> 发布日期：2020-06-30

---

## 核心要点

- Kubernetes 的控制面永远跑在 Linux 上，SIG-Windows 的目标不是「Windows-only 集群」，而是让 Windows 节点作为 worker 加入同一个集群。
- Windows 容器与 Linux 容器是**两种不同技术**：前者隔离原生 Windows 进程，容器机制由 Windows 内核提供，与 Linux 的 cgroups / namespaces 只是目标相同。
- Windows 上其实有两类容器：原生的 Windows Server 容器，以及跑在轻量 Hyper-V 虚拟机里的 Linux 容器，两者的隔离边界完全不同。
- 大多数用户把业务关键型基础设施留在 Windows 上的原因是成本、时间、合规，而不是技术偏好；容器化 + Kubernetes 是它们上云的迁移路径。
- SIG-Windows 的贡献路径是渐进的：先旁听会议、再提 issue、再改文档、最后改代码；有长期贡献的人可以成为 technical lead 或 chair。
- 每周二 12:30 EST 的社区会议只有 30 分钟，会议录像保存了三年，是新人最快的切入方式。

## 导读

Kubernetes 从诞生起就是 Linux 的，这一点没有变，也不会变。但企业里大量跑在 Windows Server 上的业务并不能说搬就搬——成本、时间、合规都是理由。这篇文章是 SIG-Windows 两位 co-chair 的访谈，讲清了三件事：Windows 容器与 Linux 容器在隔离机制上到底差在哪、为什么「Windows-only 集群」不是目标、以及一个新人要怎样从旁听会议走到能改代码。如果你所在的组织正在评估把 Windows 工作负载迁到 Kubernetes，这篇能帮你判断边界在哪。

---

*本文讲述 Kubernetes 贡献者如何协作，做出一个既能跑 Linux 也能跑 Windows 的容器编排器。*

大多数熟悉 Kubernetes 的人可能习惯把它与 Linux 联系在一起。这个联想是合理的，因为 Kubernetes 从最初就运行在 Linux 上。然而，许多正在采用 Kubernetes 的团队和组织需要具备在 Windows 上编排容器的能力。自 Docker 发布、容器流行起来之后，社区和 Microsoft 自身都一直在努力，让容器技术在 Windows 系统上也能像在 Linux 系统上一样易用。

在 Kubernetes 社区里，那些热心于让 Kubernetes 服务于 Windows 社区的人，可以在 Windows Special Interest Group（特别兴趣小组）找到归属。为了解 SIG-Windows 以及 Kubernetes 在 Windows 上的未来，我采访了 co-chair [Mark Rossetti](https://github.com/marosset) 和 [Michael Michael](https://github.com/michmike)，聊了这个 SIG 的目标，以及其他人可以怎样参与贡献。

## Windows 容器与 Kubernetes 入门

Kubernetes 是编排容器工作负载最流行的工具，所以要理解 Kubernetes 项目中的 Windows 特别兴趣小组（SIG），首先得弄清楚「在 Windows 上运行容器」到底指什么。

---

*「谈到 Kubernetes 对 Windows 的支持，」SIG co-chair Mark Rossetti 和 Michael Michael 说，「很多人会开始拿它和 Linux 容器做比较。有些指出局限性的比较是公允的，但要区分『运维层面的限制』与『Windows 和 Linux 两个操作系统本身的差异』。Windows 容器运行的是 Windows 操作系统，Linux 容器运行的是 Linux。」*

---

本质上，任何「容器」不过是运行在宿主机操作系统上的一个进程，外加一些关键工具把这个进程及其依赖与环境其余部分隔离开。目标是在占用尽可能少系统资源的前提下，让这个运行中的进程获得安全的隔离。在 Linux 上，用来隔离进程、造出「容器」的工具通常归结为 cgroups 和 namespaces（以及另外少数几样），它们本身是 Linux 内核内置的机制。

#### *如果狗是进程：容器化就像用 cgroups 给每只狗分配自己的资源——玩具和食物，再用 namespaces 把爱惹事的狗隔开。*

原生 Windows 进程是运行在（或必须运行在）Windows 操作系统上的进程。这让它们与运行在 Linux 操作系统上的进程有本质区别。既然 Linux 容器是由 Linux 内核的 cgroups 和 namespaces 隔离出来的 Linux 进程，那么要把原生 Windows 进程容器化，就意味着要在 Windows 内核内部实现类似的隔离工具。因此，「Windows 容器」和「Linux 容器」是根本不同的技术，尽管它们目标相同（隔离进程），在某些方面的工作方式也相似（都使用内核级容器化）。

所以，在 Windows 上运行容器时，其实有两个非常重要的概念需要考虑：

- 以原生 Windows Server 容器形式运行的原生 Windows 进程；
- 以及运行在 Linux 内核上的传统 Linux 容器，它们一般承载在一台轻量 Hyper-V 虚拟机里。

可以在 Microsoft 的这篇[教程](https://docs.microsoft.com/en-us/virtualization/windowscontainers/deploy-containers/linux-containers)中进一步了解 Linux 与 Windows 容器。

> 💡 **译注**：这里的「两类」常被误解成「新旧两代」，其实它们是**按隔离边界划分的两种运行方式**。Windows Server 容器复用宿主内核，启动快、开销小，但要求容器镜像与宿主 Windows 版本兼容；Hyper-V 隔离在容器与宿主之间插一层轻量虚拟机，换来内核版本独立与更强的安全边界，代价是启动慢一点、内存开销大一点。也正因如此，在 Windows 节点上跑 Linux 容器只能走 Hyper-V 这条路——Linux 进程不可能被 Windows 内核直接隔离。

下图对比这两类容器：

{{< figure src="/images/posts/kubernetes/341-sig-windows-spotlight-2020/01-windows-containers.svg"
    caption="左侧是原生 Windows 进程，隔离由 Windows 内核提供；右侧是真正的 Linux 内核跑在轻量 Hyper-V 虚拟机里，用来在 Windows 主机上承载 Linux 容器。" >}}

### Windows 上的 Kubernetes

Kubernetes 最初是围绕 Linux 容器设计的，本身也被设计为运行在 Linux 系统上。正因如此，Kubernetes 的许多功能都涉及 Linux 独有的能力。针对 Linux 的工作是有意为之的——我们都希望 Kubernetes 在 Linux 上跑得最好——但市场对 Windows 服务器获得同等优化的需求正在增长。对于需要在 Windows 上编排容器的场景，SIG-Windows 的贡献者社区已经把针对 Windows 特定用例的功能合入了进来。

---

*「我们经常被问到的一个问题是，我能不能有一个 Windows-only 集群。答案是：不能。Kubernetes 控制面组件将继续基于 Linux，而 SIG-Windows 专注的是在 Kubernetes 集群中拥有 Windows worker 节点的体验。」*

---

SIG-Windows 社区并没有把「Windows Kubernetes」和「Linux Kubernetes」拆成两个概念，而是致力于往主干的 Kubernetes 项目里增加功能，让它能处理 Windows 的用例。这些 Windows 能力与 Kubernetes 自 2014 年发布以来一直服务的 Linux 用例相对应，在某些情况下还为后者增加了独有的功能（想了解更多历史，可以翻翻这份[原始设计文档](https://github.com/kubernetes/kubernetes/blob/e2b948dbfbba62b8cb681189377157deee93bb43/DESIGN.md)）。

## SIG-Windows 做什么

---

*「SIG-Windows 实际上就是 Kubernetes 里所有 Windows 相关事务的中心，」* SIG chair Mark 和 Michael 说，*「我们主要关注计算这一侧，但凡是与在 Windows 上运行 Kubernetes 有关的事，都在 SIG-Windows 的范围内。」*

---

为了更好地服务用户，SIG-Windows 努力让 Windows 与 Linux 用户的 Kubernetes 使用体验尽可能一致。但有些用例本来就只适用于某一种操作系统，因此 SIG-Windows 也在为 Windows 独有工作负载打造专属功能。

Kubernetes 里的许多 SIG（特别兴趣小组）聚焦范围很窄，让成员能在某项技术的某个侧面深入钻研。虽然专业能力当然受欢迎，但对 SIG-Windows 感兴趣的人会发现，这是一个能建立跨多个 Kubernetes 关注领域广泛理解的好社区。「我们 SIG 的成员会与存储、网络、测试、集群生命周期等小组打交道。」

### SIG-Windows 的用户是谁？

理解一个小组做出的技术，最好的方式往往是理解它的客户或用户是谁。

#### 「与我们打过交道的用户，大多数都有多年积累、运行在 Windows 上的业务关键型基础设施，由于成本、时间、合规等各种原因，他们没法把这些工作负载迁到 Linux，」两位 SIG chair 分享道。「通过把这些工作负载搬进 Windows 容器、在 Kubernetes 里运行，他们得以快速现代化自己的基础设施，并推动它上云。」

任何在 Kubernetes 领域里的人都清楚，世界各地、各行各业的公司都把 Kubernetes 视为基础设施现代化的路径。这通常涉及重新架构，甚至彻底重塑他们做生意的方式。目标是让系统更具可扩展性、更健壮、更能应对未来的任何变化。但并不是每个应用或工作负载都能、或者都应该更换它所运行的核心操作系统，因此许多团队需要具备在 Windows、Linux 或两者之上大规模运行容器的能力。

「有时候推动 Windows 容器的是一次现代化改造，有时候则是因为当前操作系统的硬件保修即将到期、或支持周期即将结束。我们在 SIG-Windows 的努力，让 Windows 开发者能够利用云原生工具和 Kubernetes 更快地构建与部署分布式应用。这很令人兴奋！本质上，用户可以在降低成本的同时保住应用可用性带来的收益。」

## SIG-Windows 是谁

这些为 Kubernetes 启用 Windows 工作负载的贡献者是谁？可能就是你！

与其他 Kubernetes SIG 一样，SIG-Windows 的贡献者既可能是独立爱好者，也可能是供职于各种公司的专业人士。他们来自世界各地，带来了各不相同的技能。

*「和大多数 Kubernetes SIG 一样，我们是一个非常欢迎新人、非常开放的社区，」* SIG co-chair Michael Michael 和 Mark Rosetti 解释道。

### 成为贡献者

对于任何想入门的人，两位 co-chair 补充说：「新贡献者可以在 GitHub 上看以往社区会议（我们把过去三年的每一次会议都录了下来）、读我们的文档、参加新的社区会议、当面或在 Slack 上提问，也可以在 GitHub 上提一些 issue。我们还会参加所有 KubeCon 大会，举办 1–2 场 session、一场贡献者 session，以及 maintainer 见面答疑时间。」

两位 co-chair 还描绘了成为 SIG-Windows 社区成员的大致路径：

「我们鼓励新贡献者一开始只是加入社区、旁听，然后开始提一些问题，学习 Windows 上的 Kubernetes 知识。当他们觉得自在了，可以进阶到改进文档、提一些 bug/issue，最终通过修一些 bug 成为代码贡献者。如果他们对 Windows 有长期、持续的实质性贡献，就可能成为 SIG-Windows 的 technical lead 或 chair。你不开始，就永远不知道自己会不会爱上这个领域 :) 想开始的话，[访问这个入门页面](https://github.com/kubernetes/community/tree/master/sig-windows)。它是一个一站式入口，链到了 Kubernetes 中与 SIG-Windows 相关的所有东西。」

被问到新贡献者有没有什么有用的技能时，两位 co-chair 说：

「我们一直在找 Go、网络和存储方面的专才，以及对 Windows 的热情。这些都是非常宝贵的技能。不过我们并不要求具备这些技能，我们欢迎任何背景、任何技能组合的贡献者。有不懂的东西，我们会帮你掌握。」

你可以在 SIG-Windows 的 [Slack 频道](https://kubernetes.slack.com/archives/C0SJ4AFB7)联系他们，或者参加他们的例会——目前是每周二 12:30 EST，时长 30 分钟！例会链接、往期会议记录与录像都可以在 GitHub 上的 [SIG-Windows README](https://github.com/kubernetes/community/tree/master/sig-windows#readme) 里找到。

最后是来自 SIG-Windows 的一句话：

---

#### *「欢迎你参与进来、加入我们的社区，分享反馈与部署故事，为代码、文档以及任何形式的改进做贡献。」*

---

## 总结

- **先分清「两种容器」再谈支持**：Windows Server 容器与 Linux 容器共享的是「隔离进程」这个目标，不共享内核与实现；把二者混为一谈，会得出很多错误结论。
- **控制面永远是 Linux**：这意味着 Windows 节点必须能跑 kubelet、kube-proxy、CNI 等节点侧组件，也意味着 Windows 相关的 API 设计要能在「Linux 控制面 + Windows 数据面」这个组合下自洽。
- **迁移的真实驱动力往往是运维性的**：硬件保修到期、操作系统支持周期结束、合规要求，而不是「想用云原生」；这决定了 Windows 容器方案必须优先保证业务连续性，而非架构优雅。
- **贡献路径是可预期的**：旁听 → 提问 → 改文档 → 提 issue → 修 bug → technical lead / chair，SIG-Windows 把这个阶梯明确写了出来，降低了新人的不确定感。
- **一句话**：Kubernetes 支持 Windows，不是把 Linux 那套复制过去，而是在同一个控制面下承认两种内核的技术差异。
