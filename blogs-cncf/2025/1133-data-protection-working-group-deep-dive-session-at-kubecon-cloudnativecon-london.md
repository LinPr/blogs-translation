# Kubernetes 数据保护工作组深度解读专场（KubeCon + CloudNativeCon 伦敦）

> 原文标题：Data Protection Working Group Deep Dive Session at KubeCon + CloudNativeCon London
> 原文链接：https://www.cncf.io/blog/2025/03/03/data-protection-working-group-deep-dive-session-at-kubecon-cloudnativecon-london/
> 发布日期：2025-03-03

---

## 核心要点

- Kubernetes 数据保护工作组（WG）将在 **2025 年 4 月 2 日 16:15**（伦敦 KubeCon + CloudNativeCon）做深度解读专场，讲者包括 Broadcom/VMware 的 Xing Yang 与 Veeam 的 Dave Smith-Uchida。
- 核心议题是 **CBT（Changed Block Tracking，变更块追踪）**：记录两次快照之间变化的块，让大卷的备份与复制不必全量扫描；对应的 Kubernetes API 已在 **Kubernetes 1.32 进入 Beta**（KEP-3314）。
- **Volume Group Snapshots（卷组快照）** 解决多卷应用的一致性问题：逐卷快照会让卷与卷之间出现时间差，产出的备份可能根本不可用（KEP-3476）。
- 工作组正在编写新白皮书 **《Best Practices to Prepare Kubernetes Applications for Data Protection》**，覆盖崩溃一致性、应用一致性、RTO/RPO、Operator 的备份恢复设计、远程复制与威胁模型。
- 一个容易被忽略的点：**Kubernetes 自身也存状态**——原生应用会把工作信息写进 API server，所以「无状态集群」这个前提已经不成立了。
- 想参与就到数据保护工作组的 Slack 频道（`kubernetes.slack.com/archives/CSD93RUGM`）；相关开源实现 Kanister 已是 CNCF Sandbox 项目。

## 导读

这篇文章是 KubeCon + CloudNativeCon 伦敦一场专场的会前导览，但内容本身值得当成一篇「Kubernetes 数据保护现状速览」来读。作者给出的判断很直接：当数据库、对象存储和有状态应用都搬进 Kubernetes 之后，备份不再是「给 PV 打个快照」这么简单——多卷之间要一致、大卷之间要增量、应用与 Operator 要配合。文章按这两条主线（CBT、卷组快照）解释了最近落地的 API，再加上一份正在写的白皮书，构成了当前工作组的技术议程。想判断自己团队该不该关注，可以看一个信号：你的应用是否在多个 PVC 上有逻辑耦合。

---

Kubernetes 上的数据是一个正在成长的领域，数据库、对象存储和其他有状态应用都在往这个平台上迁移。数据保护工作组（Data Protection Working Group）专注于 Kubernetes 上的数据可用性与持久性——包括备份、恢复、远程复制，以及让这些流程更容易被编排的手段。

在 [KubeCon + CloudNativeCon 伦敦的数据保护工作组深度解读专场](https://kccnceu2025.sched.com/event/1tcyW/kubernetes-data-protection-wg-deep-dive-dave-smith-uchida-veeam)（2025 年 4 月 2 日下午 4:15），Broadcom/VMware 云原生存储技术负责人 Xing Yang 和我将覆盖以下主题：

- Kubernetes 数据保护的必要性
- Changed Block Tracking 的最新进展
- Volume Group Snapshots 的最新进展
- 我们正在编写的白皮书《Best Practices to Prepare Kubernetes Applications for Data Protection》
- 数据保护工作组的组织结构
- 如何加入数据保护工作组

下面我们把这些主题展开讲一讲。

## Kubernetes 数据保护的必要性

Kubernetes 最初的使命是充当无状态容器的编排器——数据存储交给外部服务。而它现在已经演变成一个支持集群内数据存储与状态的平台。状态不仅存在 Persistent Volume（PV）里，也存在于 Kubernetes 资源中：原生的 Kubernetes 应用会利用 Kubernetes API server 来存放自己的工作信息。

Kubernetes 向有状态平台的这种演进，催生了保护集群内数据、使其免受丢失、损坏以及勒索软件攻击等威胁的需求。数据保护工作组发布过一份白皮书，阐述了在什么情况下需要在 Kubernetes 中做数据保护。我们会在 KubeCon 的专场里讲其中的要点，但也建议你完整读一遍：<https://github.com/kubernetes/community/blob/master/wg-data-protection/data-protection-workflows-white-paper.md>

> 💡 **译注**：为什么「状态也存进 API server」这件事对备份策略影响这么大？因为传统备份工具的对象是卷，而 API server 里的内容（CRD 实例、Controller 的状态、Secret、ConfigMap）根本不在卷里。只备份 PV 的后果是：灾难恢复时数据回来了，但描述「这些数据该怎么被使用」的那层元数据丢了。这也是为什么白皮书要先讨论「工作流」而不是先讨论「快照」。

## Changed Block Tracking 最新进展

数据保护工作组一直在推动把 Changed Block Tracking（CBT）加进 Kubernetes 和容器存储接口（CSI）。CBT 通过追踪两次快照之间发生变化的块，来提升大卷备份与复制的性能。在 KubeCon 上，我们会介绍 CBT 的最新进展，包括它能做什么、以及各实现目前的状态。

Veeam Kasten 一直是 Kubernetes 数据保护领域使用专有 CBT 系统的先行者，我们也很自豪地参与了 Kubernetes Changed Block Tracking API 的创建，该 API 目前随 **Kubernetes 1.32 处于 Beta 阶段**。

Changed Block Tracking KEP：<https://github.com/kubernetes/enhancements/issues/3314>

> 💡 **译注**：CBT 的价值可以用一个数字直觉来理解。假设一个 1 TiB 的卷，每天变化 10 GiB。全量备份每天要搬 1 TiB，增量备份只要搬 10 GiB——差了 100 倍。但「知道哪些块变了」这件事本身需要基础设施配合：CSI 驱动必须能查询块级 diff，否则备份工具只能退回到「扫一遍整个卷再比对」的老路，省下的只是传输量、不是扫描时间。这就是为什么 CBT 是一个 KEP 级别的 API，而不是某个备份产品的功能。

## Volume Group Snapshots 最新进展

Volume Group Snapshots（卷组快照）是另一项支持数据保护的 Kubernetes 增强。当一个应用使用多个卷时，对所有卷取一致的快照非常重要。然而在应用运行过程中逐个取快照，可能导致卷与卷之间不一致，从而产出一个根本不可用的备份。

下面这张图对比了两种取快照的方式：

{{< figure src="/images/posts/cncf/1133-data-protection-working-group-deep-dive-session-at-kubecon-cloudnativecon-london/01-snapshot-compare.svg"
    caption="逐卷快照会让卷与卷之间留下时间差，恢复时跨卷事务断裂；卷组快照通过统一时间点与 quiesce 换取一致性。" >}}

Volume Group Snapshot KEP：<https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/3476-volume-group-snapshot>

## 《Best Practices to Prepare Kubernetes Applications for Data Protection》白皮书

Kubernetes 现在已经具备了许多数据保护所需的构件，包括卷快照和 CBT。很多应用无需任何改动就能被备份和恢复；但随着应用变得越来越复杂、与 Kubernetes 的集成越来越深，确保它们能从灾难中存活下来就变得重要了。确定一套符合自身恢复目标和预算的数据保护策略，是这段旅程中的重要一步。策略确定之后，你需要理解应用与你所选策略之间的交互方式，以及是否需要改动应用来支撑这套策略。

我们已经开始撰写一份新白皮书《Best Practices to Prepare Kubernetes Applications for Data Protection》，覆盖应用开发者或 Kubernetes 管理员在为自己的应用做数据保护准备时需要了解的内容。

在 KubeCon 的专场里，我们会讨论这些话题：

- 崩溃一致性（Crash consistency）
- 应用一致性（Application consistency）
- 恢复相关的问题
- RTO（Recovery Time Objective）与 RPO（Recovery Point Objective）
- 为备份与恢复设计 Operator
- 远程复制的注意事项
- 威胁模型
- 面向应用的最佳实践
- 面向 Operator 的最佳实践

这是一个进行中的项目，我们邀请所有人加入进来，分享你们的需求、经验，以及「怎样让应用为数据保护做好准备」的想法。如果有兴趣，请在[数据保护工作组 Slack 频道](https://kubernetes.slack.com/archives/CSD93RUGM)联系我们。

## 数据保护工作组的组织结构

数据保护工作组由使用 Kubernetes、并为该平台构建应用、存储与数据保护方案的参与者组成。我们对任何关心自己在 Kubernetes 上数据安全的人开放。欢迎来参加我们的专场，交换想法、学点新东西、了解如何做贡献，也告诉我们你的需求是什么！

[点击这里进一步了解 Kubernetes 数据保护工作组。](https://github.com/kubernetes/community/blob/master/wg-data-protection/README.md)

## 来 KubeCon 找我们

欢迎到 Veeam 的 S181 展位，现场观看我们的数据保护产品 Veeam Kasten 的演示，并与我们的主题专家交流。

## Kanister

Kanister 是一个在 Kubernetes 上做数据保护与数据管理的开源框架。它是 CNCF Sandbox 项目，地址：<https://www.kanister.io/>

---

## 总结

- **「无状态」这个前提已经失效**：一旦应用把工作信息写进 API server、把数据写进 PV，备份的对象就从「卷」变成「卷 + 资源」两部分，缺一不可。
- **CBT 是性能问题，不是功能问题**：没有它备份照样能做完，只是大卷的全量扫描会让备份窗口不可接受；Kubernetes 1.32 的 Beta 意味着这条路开始标准化。
- **卷组快照是正确性问题**：多卷应用逐卷快照会留下时间差，这种备份「看起来有」但恢复时会暴露不一致，属于最危险的一类故障。
- **RTO / RPO 必须先定下来再选工具**：白皮书把恢复目标放在策略讨论的起点，因为不同的 RTO 对应完全不同的技术组合（快照、复制、还是备份到对象存储）。
- **这份材料的用法**：如果你要参会，按 CBT → 卷组快照 → 白皮书 的顺序听；如果不参会，两份 KEP 加一份白皮书就是当前最浓缩的技术地图。
