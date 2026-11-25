# Kubernetes v1.14 为 Windows 节点与 Windows 容器带来生产级支持

> 原文标题：Kubernetes v1.14 delivers production-level support for Windows nodes and Windows containers
> 原文链接：https://kubernetes.io/blog/2019/04/01/kubernetes-v1.14-delivers-production-level-support-for-windows-nodes-and-windows-containers/
> 发布日期：2019-04-01

---

## 核心要点

- Kubernetes **v1.14** 把 Windows 节点支持从 beta 转为 **stable**：可以正式把 Windows Server 2019 作为工作节点加入集群并调度 Windows 容器。
- 走到 stable 用了 **3 年**：v1.5 发 alpha、v1.9 进 beta、v1.14 转 stable，期间 Microsoft、Docker、VMware、Pivotal、Cloudbase Solutions、Google、Apprenda 等公司参与贡献。
- 关键转折有 3 个：Windows Server 容器网络支持 CNI 插件、半年通道版本（最终收敛到 Windows Server 2019 LTS）、以及采用 **KEP** 流程把目标与交付物写清楚。
- **控制平面仍然只跑在 Linux 上**，用户无需为 Windows 单独建集群——这是「运维一致性」而非「让 Windows 变成 Linux」。
- 需区分**操作系统差异**与**运维限制**：Linux 特有的文件系统特性、UID/权限在 Windows 上不生效属于前者；Windows Pod 的内存预留、Windows kubelet 仍在开发中属于后者。
- 已知待补能力：CRI-ContainerD 与 Hyper-V 隔离、Flannel overlay 的 stable 版本、以及在 Windows 上用 kubeadm 创建异构集群。

## 导读

这篇是 SIG-Windows 两位主席合写的阶段性总结，回答的是「Windows 支持转 stable 到底意味着什么、以及还差什么」。文章先回顾三年演进路径和三个关键转折点，再从运维者、开发者、CIO 三个视角说明收益，然后明确划出「操作系统固有差异」与「尚未完成的运维能力」这条界线，最后给出后续路线图。读完你能判断自己的 Windows 工作负载现在是否适合迁到 Kubernetes，以及哪些限制是设计使然而非缺陷。

---

2019 年 Kubernetes 的第一个版本带来了一个备受期待的特性——对 Windows 工作负载的生产级支持。在此之前，Kubernetes 对 Windows 节点的支持一直处于 beta，让许多用户得以试验并看到 Kubernetes 对 Windows 容器的价值。在 beta 期间，Kubernetes 社区的开发者与 Windows Server 团队一起改进容器运行时、建立持续测试流程，并补齐良好用户体验所需的功能。现在 Kubernetes 正式支持把 Windows 节点作为工作节点加入集群并调度 Windows 容器，使庞大的 Windows 应用生态能够利用这一平台的能力。

过去几年里，随着 Windows 开发者与 DevOps 工程师逐步采用容器，他们一直在寻找用统一界面管理全部工作负载的方式。Kubernetes 已在容器编排领域取得领先地位，这让用户无论工作负载需要跑在 Linux 还是 Windows 上，都能用一致的方式管理容器。

让 Windows 在 Kubernetes 中走到 stable 并非一路坦途。社区在 Windows 支持上已经工作了 3 年：v1.5 发布 alpha，v1.9 进入 beta，如今 v1.14 达到 stable。如果没有广泛的支持以及来自 Microsoft、Docker、VMware、Pivotal、Cloudbase Solutions、Google 和 Apprenda 等公司的重要贡献，我们不会走到今天。在这段历程中，有 3 个关键时刻显著推进了我们的进展。

1. Windows Server 容器网络方面的进步，为创建 CNI（Container Network Interface）插件提供了基础设施
2. Windows Server 半年通道版本中交付的增强，使 Kubernetes 的开发得以继续推进——最终收敛到长期服务通道（Long-Term Servicing Channel）上的 Windows Server 2019。这是运行容器的最佳 Windows Server 版本。
3. 采用 KEP（Kubernetes Enhancement Proposals）[流程](https://github.com/kubernetes/enhancements/blob/master/keps/README.md)。Windows KEP 基于多个 SIG 相关方的评审与反馈，勾勒出一套清晰且达成一致的目标、预期与交付物。这形成了一份 SIG-Windows 可以遵循的清晰计划，为走向 stable 铺平了道路。

在 v1.14 中，我们宣布 Windows 节点支持是稳定的、经过充分测试的，并已准备好在生产场景中采用。这是里程碑式的一步，原因有很多。对 Kubernetes 而言，它强化了在行业中的地位，使庞大的 Windows 应用生态能够部署在这一平台上。对 Windows 运维者与开发者而言，这意味着他们可以用同一套工具与流程管理 Windows 与 Linux 工作负载，充分享受 Kubernetes 驱动的云原生生态带来的效率。下面稍作展开。

## 运维者的收益

- 复用已有的解决方案、工具与技术投资，用与 Linux 容器相同的方式管理 Windows 容器，从而获得运维效率
- 容器编排方面的知识、培训与专业能力可以迁移到 Windows 容器支持上
- IT 部门可以向 Linux 与 Windows 开发者提供一个可扩展的自助式容器平台

## 开发者的收益

- 容器简化了开发与测试期间应用的打包与部署。现在你还能借助 Kubernetes 的优势，构建可靠、安全、可扩展的分布式应用
- Windows 开发者现在可以利用不断壮大的云原生与容器原生工具生态，更快地构建和部署，从而缩短应用上市时间
- 借助 Kubernetes 在容器编排领域的领先地位，开发者只需学习 Kubernetes 的用法，这套技能可以在不同开发环境和不同云之间迁移

## CIO 的收益

- 利用 Kubernetes 带来的运维与成本效率
- 把现有的 .NET 应用或基于 Windows 的工作负载容器化，从而淘汰老旧硬件或利用率不足的虚拟机，并简化从已停止支持的 OS 版本的迁移。你保留了应用为业务带来的价值，同时降低了维持它运行的成本

「在 Windows 上使用 Kubernetes 让我们可以把内部 Web 应用以微服务形式运行。这带来了对负载的快速伸缩、更平滑的升级，也让不同开发组可以各自构建而不必担心其他组的版本依赖。我们节省了成本，因为开发时间更短，运维也不必把时间花在维护多套虚拟机环境上。」——Jeremy，某跨国法律事务所的资深 DevOps 工程师，也是 Windows on Kubernetes 的早期采用者之一。

本次发布还公开了许多特性。我们想请你关注其中几个 Windows 支持的关键特性和使能项。完整的功能支持列表可以阅读我们的[文档](https://kubernetes.io/docs/setup/windows/intro-windows-in-kubernetes/#supported-functionality)。

- 现在可以加入 Windows Server 2019 工作节点
- 现在可以使用 deployment、pod、service 与工作负载控制器来调度 Windows 容器
- 为 Azure、OVN-Kubernetes 和 Flannel 提供了 out-of-tree 的 CNI 插件
- 容器可以使用多种 in-tree 与 out-of-tree 存储插件
- 对 metrics/quota 的支持得到改进，与 Linux 容器所提供的能力更为接近

谈到 Kubernetes 对 Windows 的支持，很多人会开始与 Linux 容器做比较。尽管其中一些指出限制的对比是公允的，但重要的是区分**操作系统层面的运维限制与 Windows 和 Linux 之间的差异**。从容器管理的角度看，我们必须在「保持应用兼容性所必需的 OS 特有行为」与「在 Kubernetes 中跨多个操作系统达到运维一致性」之间取得平衡。举例来说，某些通过 Kubernetes 暴露的、Linux 特有的文件系统特性以及用户 ID 与权限，目前在 Windows 上不会生效，而这些根本性差异用户是熟悉的。我们也会增加对 Windows 特有配置的支持，以满足 Linux 上可能并不存在的 Windows 客户需求，Windows Group Managed Service Accounts 的 alpha 支持就是一个例子。其他方面，比如 Windows Pod 的内存预留与 Windows kubelet，仍在推进中，属于运维层面的限制。未来版本中，我们会根据社区关心的重点继续处理这些运维限制。

目前，Kubernetes 的主控组件仍将继续运行在 Linux 上。这样一来，用户可以在不创建独立 Kubernetes 集群的前提下加入 Windows 节点。一如既往，我们的未来方向由社区决定，因此会有更多组件、特性和部署方式逐步到来。用户应当理解 Windows 与 Linux 的差异，并利用各自平台的优势。

> 💡 **译注**：为什么 Windows 节点只能做工作节点、控制平面必须留在 Linux？因为 kube-apiserver、etcd 等组件当时只构建 Linux 二进制，而 Windows 节点通过 kubelet 与 apiserver 通信，这一层是无状态的、可跨平台。把差异限制在节点侧，才能在不 fork 控制平面的前提下同时支持两种 OS——这也是「运维一致性」而非「操作系统统一」的含义。本次发布的目标不是让 Windows 与 Linux 可以互换，也不是回答「Windows 还是 Linux」这个问题。我们提供的是管理上的一致性。没有自动化的工作负载管理既繁琐又昂贵，而重写或重新架构工作负载更加昂贵。无论应用跑在 Linux 还是 Windows 上，容器都提供了一条清晰的前进路径，而 Kubernetes 为 IT 组织带来了运维一致性。

{{< figure src="/images/posts/kubernetes/274-kubernetes-v1.14-delivers-production-level-support-for-windows-nodes-and-windows-containers/01-hybrid.svg"
    caption="混合集群的关键约束：控制平面留在 Linux，Windows 只作为工作节点加入，两类节点共用同一个 apiserver。" >}}

作为社区，我们的工作还没有结束。如前所述，我们仍有相当一部分[限制](https://kubernetes.io/docs/setup/windows/intro-windows-in-kubernetes/#limitations)和一份内容充实的[路线图](https://kubernetes.io/docs/setup/windows/intro-windows-in-kubernetes/#what-s-next)。我们会继续推进并增强 Kubernetes 中的 Windows 容器支持，其中一些值得注意的即将到来的特性包括：

- 支持 CRI-ContainerD 与 Hyper-V 隔离，在 Pod 之间引入 hypervisor 级隔离以增强安全性，并扩展容器与节点的兼容性矩阵
- 更多网络插件，包括 Flannel overlay 支持的 stable 版本
- 在 Windows 上使用 kubeadm 简单地创建异构集群

我们欢迎你参与进来、加入社区分享反馈与部署故事，并以任何形式为代码、文档和改进做出贡献。

- 阅读我们的入门与贡献者指南，其中包含社区会议与历史录制的链接：<https://github.com/kubernetes/community/tree/master/sig-windows>
- 浏览我们的文档：<https://kubernetes.io/docs/setup/production-environment/windows/>
- 在 [Slack](https://kubernetes.slack.com/messages/sig-windows) 或 [Kubernetes 社区论坛](https://discuss.kubernetes.io/c/general-discussions/windows) 上与我们聊聊 Kubernetes 中的 Windows 容器

谢谢，如有任何问题，欢迎单独联系我们。

---

## 总结

- **stable 的准确定义**：可以正式在生产中把 Windows Server 2019 作为工作节点接入既有集群，用 Deployment/Service/控制器调度 Windows 容器；但它不等于 Windows 与 Linux 能力对等。
- **划清两类限制**：Linux 特有文件系统语义、UID/权限不生效属于 OS 固有差异，不会「修好」；Windows Pod 内存预留、Windows kubelet 属于开发中的运维缺口，会随版本补齐。
- **CNI 是这条路线的前提**：Windows 容器网络的进展才让 out-of-tree 插件（Azure-CNI、OVN-Kubernetes、Flannel）成为可能，选型时要先确认目标 CNI 在 Windows 节点上的成熟度。
- **容易踩的坑**：把「Kubernetes 支持 Windows」理解为所有 Linux 上的调度特性、存储插件、监控栈都能照搬；实际上 DaemonSet、hostPath、部分 metrics 语义在 Windows 上表现不同，迁移前需逐项核对文档的支持矩阵。
- 一句话概括：1.14 让 Windows 工作负载可以用同一套 Kubernetes 运维流程管理，代价是要接受两份 OS 能力矩阵。
