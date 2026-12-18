# Kubernetes 1.13：kubeadm 简化集群管理、Container Storage Interface（CSI）与 CoreDNS 成为默认 DNS 均已正式可用

> 原文标题：Kubernetes 1.13: Simplified Cluster Management with Kubeadm, Container Storage Interface (CSI), and CoreDNS as Default DNS are Now Generally Available
> 原文链接：https://kubernetes.io/blog/2018/12/03/kubernetes-1-13-release-announcement/
> 发布日期：2018-12-03
> 原文作者：Kubernetes v1.13 Release Team

---

## 核心要点

- Kubernetes 1.13 是 2018 年第四个也是最后一个版本，**开发周期只有 10 周**，是当时最短的发布之一，主题仍是稳定性与可扩展性。
- 本周期有三个特性从 beta 毕业到 GA：**kubeadm**、**Container Storage Interface（CSI）**、**CoreDNS 成为默认 DNS**，都集中在存储与集群生命周期两个领域。
- CSI 从 v1.9 的 alpha、v1.10 的 beta 一路走到 GA，[规范本身](https://github.com/container-storage-interface/spec)也达到 1.0；存储卷层由此真正可扩展，第三方存储厂商不必改核心代码就能写插件。
- CoreDNS 用一个单可执行文件、单进程取代了由多个容器组成的 kube-dns，且用 Go 编写、内存安全；kube-dns 至少还会再支持一个版本，但迁移该提上日程了。
- 多项能力同步推进：**第三方设备监控插件**进入 alpha，**Kubelet Device Plugin Registration**、**Topology Aware Volume Scheduling** 转为 stable，**APIServer DryRun**、**kubectl diff**、**raw block volume** 转为 beta。
- 社区规模数据：累计超过 **25,000** 名个人贡献者，活跃社区超过 **51,000** 人；过去一年平均每月有 **347** 家公司、**2,372** 名个人参与贡献。

## 导读

这是一份标准的 Kubernetes 版本发布公告，回答的问题是「1.13 里有什么值得我现在就关心的」。答案是三件毕业到 GA 的事：kubeadm 结束了 beta，集群生命周期管理有了稳定工具；CSI 让存储从 in-tree 走向 out-of-tree，插件作者可以按自己的节奏发版；CoreDNS 正式取代 kube-dns 成为默认 DNS，同时意味着 kube-dns 的退役计时开始了。除此之外，一批设备插件、拓扑感知调度、dry-run 相关的增强也各自推进了一档。读完之后，你应该能判断：哪些是「可以立刻用起来的稳定能力」，哪些是「先规划迁移」，哪些只是「知道一下就好」。

---

我们很高兴宣布 Kubernetes 1.13 发布，这是 2018 年第四个也是最后一个版本！

Kubernetes 1.13 是迄今为止最短的发布之一，只有 10 周。本次发布继续聚焦 Kubernetes 的稳定性与可扩展性，本周期有三个主要特性在存储与集群生命周期领域毕业为正式可用（GA）。这个版本里值得关注的毕业特性包括：用 kubeadm 简化集群管理、Container Storage Interface（CSI），以及 CoreDNS 作为默认 DNS。

对用户和运维者来说，这些稳定毕业是一个重要的里程碑，因为它决定了可以对外承诺什么样的支持预期。此外，本次发布也为社区持续、稳定地带去了大量内部改进和新的 alpha 特性，这些特性在下文「其他值得关注的特性更新」一节中讨论。

这三个特性虽然一起在 1.13 毕业，但各自的起点和节奏并不相同：

![CSI 从 v1.9 的 alpha 走到 v1.13 的 GA，kubeadm 与 CoreDNS 则分别沿集群生命周期与 DNS 两条线推进；同一版本里的「毕业」是三条独立曲线的交点。](/images/posts/kubernetes/253-kubernetes-1-13-release-announcement/01-ga-timeline.svg)

下面深入看看本次发布的关键特性：

## kubeadm 正式 GA，Kubernetes 集群管理得到简化

大多数真正上手过 Kubernetes 的人，多少都用过 kubeadm。它是管理集群生命周期的必备工具，覆盖从创建、配置到升级的全过程；而现在 kubeadm 正式 GA 了。[kubeadm](https://kubernetes.io/docs/reference/setup-tools/kubeadm/) 负责在既有硬件上引导生产集群、以最佳实践的方式配置 Kubernetes 核心组件、为新节点提供安全又简便的加入流程，并支持便捷的升级。这次 GA 发布值得注意的地方在于那些已经毕业的高级特性，特别是围绕可插拔性与可配置性的部分。kubeadm 的定位是同时面向管理员和上层自动化系统的工具箱，而这个版本朝着这个方向迈出了重要一步。

## Container Storage Interface（CSI）进入 GA

Container Storage Interface（[CSI](https://github.com/container-storage-interface)）在 v1.9 以 alpha 引入、v1.10 进入 beta，现在正式 GA。借助 CSI，Kubernetes 的卷层变得真正可扩展。这给第三方存储厂商提供了机会：他们可以编写与 Kubernetes 互操作的插件，而不必改动核心代码。[规范本身](https://github.com/container-storage-interface/spec)也已经达到 1.0 状态。

CSI 稳定之后，插件作者可以在核心仓库之外、按自己的节奏开发存储插件。示例驱动与生产驱动可以在 [CSI 文档](https://kubernetes-csi.github.io/docs/drivers.html)中找到。

> 💡 **译注**：in-tree 到 out-of-tree 的意义不只是「解耦」这么抽象。以前每接一家存储，都要在 `kubernetes/kubernetes` 里加代码、过一遍核心仓库的评审与发版节奏，云厂商于是被迫绑在 Kubernetes 的发布列车上；一个存储 bug 的修复要等下一个 minor 版本。CSI 把接口固化成 gRPC 规范后，插件变成了可以独立部署的 DaemonSet/Deployment，升级与排障都不再触碰控制平面。这也是后来绝大多数存储集成的默认形态。

## CoreDNS 成为 Kubernetes 的默认 DNS 服务器

在 1.11 中，我们宣布 CoreDNS 在基于 DNS 的服务发现上达到正式可用。到了 1.13，[CoreDNS 取代 kube-dns 成为 Kubernetes 的默认 DNS 服务器](https://github.com/kubernetes/features/issues/566)。CoreDNS 是一个通用、权威的 DNS 服务器，提供与 Kubernetes 向后兼容但可扩展的集成。相比之前的 DNS 服务器，CoreDNS 的活动部件更少——它是一个单一可执行文件、单一进程——并且通过创建自定义 DNS 记录支持灵活的使用场景。它还用 Go 编写，因此是内存安全的。

CoreDNS 现在是 Kubernetes 1.13+ 推荐的 DNS 方案。项目已经把公共测试基础设施默认切换到 CoreDNS，我们也建议用户跟进切换。kube-dns 至少还会再支持一个版本，但现在是开始规划迁移的时候了。许多开源安装工具已经完成了切换，包括 [1.11 中的 kubeadm](https://kubernetes.io/blog/2018/07/10/coredns-ga-for-kubernetes-cluster-dns/)。如果你使用的是托管方案，请与你的供应商确认这会带来什么影响。

## 其他值得关注的特性更新

[对第三方设备监控插件的支持](https://github.com/kubernetes/features/issues/606)作为 alpha 特性引入。它把当前设备相关的专属知识从 kubelet 中移出，从而让未来那些需要设备专属知识的用例可以走 out-of-tree 的路子。

[Kubelet Device Plugin Registration](https://github.com/kubernetes/features/issues/595) 毕业为 stable。它建立了一套统一的 Kubelet 插件发现模型，可以被不同类型的节点级插件（例如设备插件、CSI 和 CNI）用来与 Kubelet 建立通信通道。

[拓扑感知的卷调度](https://github.com/kubernetes/enhancements/issues/490)（Topology Aware Volume Scheduling）现已稳定。它让调度器能感知 Pod 所使用卷的拓扑约束，例如可用区或节点。

[APIServer DryRun](https://github.com/kubernetes/features/issues/576) 毕业为 beta。它把「apply」与声明式对象管理从 `kubectl` 移到 `apiserver`，以修复目前无法修复的许多既有缺陷。

[Kubectl Diff](https://github.com/kubernetes/features/issues/491) 毕业为 beta。它让用户可以运行一条 `kubectl` 命令，查看本地声明的对象配置与线上对象当前状态之间的差异。

[使用持久卷源提供原始块设备](https://github.com/kubernetes/features/issues/351)毕业为 beta。它让原始块设备（非网络设备）可以通过 Persistent Volume Source 被消费。

社区内的每个特别兴趣小组（SIG）都在持续为自己负责的领域交付呼声最高的增强、修复与功能。完整的按 SIG 归类清单请见[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG-1.13.md#113-release-notes)。

## 获取方式

Kubernetes 1.13 已可[从 GitHub 下载](https://github.com/kubernetes/kubernetes/releases/tag/v1.13.0)。想开始使用 Kubernetes，可以看看这些[交互式教程](https://kubernetes.io/docs/tutorials/)。你也可以用 [kubeadm](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm/) 轻松安装 1.13。

## 特性博客系列

如果你想更深入地探索这些特性，明天回来看看我们的「5 Days of Kubernetes」系列，我们会提供以下特性的详细讲解：

- 第 1 天 - 用 Kubeadm 简化 Kubernetes 集群创建
- 第 2 天 - Out-of-tree CSI 卷插件
- 第 3 天 - 把默认 DNS 插件切换到 CoreDNS
- 第 4 天 - 新的 CLI 技巧（Kubectl Diff 与 APIServer Dry run）
- 第 5 天 - Raw Block Volume

## 发布团队

本次发布得以实现，靠的是数百位贡献了技术与非技术内容的个人。特别感谢由 Google 软件工程师 Aishwarya Sundar 带领的[发布团队](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.13/release_team.md)。发布团队中的 39 位成员协调了发布的方方面面，从文档到测试、验证以及特性的完整性。

随着 Kubernetes 社区不断壮大，我们的发布流程已经成为开源软件开发中协作精神的一次出色展示。Kubernetes 仍在快速获得新用户。这种增长形成了一个正向反馈循环：更多贡献者提交代码，生态更加繁荣。截至目前，Kubernetes 已有超过 25,000 名个人贡献者，以及超过 51,000 人的活跃社区。

## 项目活跃度

CNCF 一直在持续改进 DevStats——一个雄心勃勃的项目，用来可视化投入到这个项目中的海量贡献。[K8s DevStats](https://devstats.k8s.io) 展示了来自主要公司贡献者的贡献构成，也提供了一组令人印象深刻的预置报表，覆盖从个人贡献者到 PR 生命周期时长的一切。过去一年平均下来，每月有 347 家不同公司、超过 2,372 名个人为 Kubernetes 做出贡献。[去看看 DevStats](https://devstats.k8s.io)，了解更多关于 Kubernetes 项目与社区整体活跃度的信息。

## 用户亮点

成熟、全球化的组织正在以超大规模[在生产中使用 Kubernetes](https://kubernetes.io/case-studies/)。社区最近发布的用户故事包括：

- **IBM Cloud**，领先的公有云、私有云与混合云功能提供商，正在使用[云原生技术做高可用部署](https://kubernetes.io/case-studies/ibm/)，在五个区域各跨两个可用区部署三个实例，并配有带故障转移支持的负载均衡。
- **美国保险监督官协会（NAIC）**，美国的准则制定与监管支持组织，借助 Kubernetes [在两天内做出快速原型](https://kubernetes.io/case-studies/naic/)，而同样的事情此前至少要一个月。
- **Ocado**，全球最大的纯线上杂货零售商，在测试环境中用 Kubernetes 托管同样的应用，[硬件资源少用了 15–25%](https://kubernetes.io/case-studies/ocado/)。
- **Adform**，为跨设备数字广告提供广告技术的厂商，[用 Kubernetes 降低了硬件资源占用率](https://kubernetes.io/case-studies/adform/)，容器的效率比虚拟机高出 2–3 倍。

Kubernetes 帮到了你的团队吗？[把你的故事分享](https://docs.google.com/a/google.com/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)给社区。

## 生态更新

- CNCF 最近以中文发布了[两年一次的 CNCF 调查](https://www.cncf.io/blog/2018/11/13/cncf-survey-china-november-2018/)结果，发现亚洲的云使用量自 2018 年 3 月以来增长了 135%。
- CNCF 扩展了认证体系，新增 Certified Kubernetes Application Developer 考试。CKAD 考试认证个人为 Kubernetes 设计、构建、配置并暴露云原生应用的能力。更多信息见[这里](https://www.cncf.io/blog/2018/03/16/cncf-announces-ckad-exam/)。
- CNCF 新增了一个合作伙伴类别：Kubernetes Training Partners（KTP）。KTP 是经过审核的培训提供商层级，在云原生技术培训方面有深厚经验。查看合作伙伴并了解更多见[这里](https://www.cncf.io/certification/training/)。
- CNCF 还提供[在线培训](https://www.cncf.io/certification/training/)，教授创建和配置真实 Kubernetes 集群所需的技能。
- Kubernetes 文档现在提供了[用户旅程](https://k8s.io/docs/home/)：根据读者是谁、想做什么而设计的特定学习路径。对初学者来说，学习 Kubernetes 比以往更容易；更有经验的用户则可以找到面向集群管理员和应用开发者的任务旅程。

## KubeCon

全球最大的 Kubernetes 聚会 KubeCon + CloudNativeCon 将于 2018 年 12 月 10–13 日来到[西雅图](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-north-america-2018/)，并于 2019 年 5 月 20–23 日来到[巴塞罗那](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-europe-2019/)。大会将包含技术演讲、案例研究、开发者深度解析、沙龙等环节。[注册](https://www.cncf.io/community/kubecon-cloudnativecon-events/)将于 2019 年初开放。

## 网络研讨会

1 月 10 日太平洋夏令时上午 9 点，欢迎参加 Kubernetes 1.13 发布团队成员的网络研讨会，了解本次发布的主要特性。在[这里](https://zoom.us/webinar/register/WN_A2FZovz-TIWn_Xvrb5uERQ)注册。

## 参与进来

参与 Kubernetes 最简单的方式，是加入众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）中与你兴趣相符的那一个。有什么想向 Kubernetes 社区广播的？在我们的每周[社区会议](https://github.com/kubernetes/community/tree/master/communication)上，或通过下面的渠道，说出你的声音。

感谢你一直以来的反馈与支持。

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 加入 [Discuss Kubernetes](https://discuss.kubernetes.io/) 上的社区讨论
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Slack](http://slack.k8s.io/) 上与社区聊天
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)。

---

## 总结

- **判断标准是「毕业」而非「新增」。** 1.13 的三个 GA 特性都属于「能力早就有，但现在可以承诺支持」的类型；把它们列入升级计划的前提，是你的团队需要对外承诺版本支持周期。
- **CSI GA 是三条里影响最长远的一条。** 它决定了存储集成的分发形态：从「等 Kubernetes 发版」变成「独立部署插件」，这条路线在后续所有版本里都没再回头。
- **CoreDNS 迁移要主动排期，不能等。** kube-dns 只承诺再支持一个版本；自建集群应确认 kubeadm 版本是否已切到 CoreDNS，托管集群则要找供应商确认默认值。
- **kubeadm GA 的真正价值在 `phase` 与 `v1beta1` 配置。** 前者让你把 `init` 拆成可审计的细粒度步骤，后者让集群定义能进 Git 做成 GitOps——这两点比「命令变稳定了」重要得多。
- **容易忽略的两条：** APIServer DryRun 与 kubectl diff 把「声明式管理的判定逻辑」从客户端挪到服务端，这才让 `apply` 的语义变得可靠；而 Topology Aware Volume Scheduling 解决的是「Pod 调度到了，卷却挂不上」这类跨可用区问题。
- **一句话概括：** 1.13 没有引入新的大概念，它做的是把 2018 年积累的几项能力从「能用」推到「敢用」。
