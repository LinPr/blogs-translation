# 聚焦 SIG Storage

> 原文标题：Spotlight on SIG Storage
> 原文链接：https://kubernetes.io/blog/2026/06/15/sig-storage-spotlight-2026/
> 发布日期：2026-06-15
> 原文作者：Darshan Murthy（Apple）

---

## 核心要点

- VolumeGroupSnapshot 在 Kubernetes v1.36 升为 GA，可为应用使用的多个 PV 做崩溃一致（crash-consistent）的同一时间点原子快照。
- CSI Changed Block Tracking（CBT）同样在 v1.36 进入 Beta，只上报上次快照后变更的块，显著缩小增量备份需要传输的数据量。
- VolumeAttributesClass 在 v1.34 升为 GA，IOPS、吞吐这类卷属性可以不经重建、不停机地通过 Kubernetes API 动态调整。
- COSI 正在迁往 `v1alpha2`，目标是把对象存储的 bucket 管理标准化成 CSI 之于块/文件存储那样，并计划在后续版本进入 Beta。
- 社区希望拿到反馈的两件事：v1.35 引入的 Alpha 特性 Mutable PV Affinity（KEP 4762），以及仍在 DP WG 讨论阶段的卷复制（volume replication）。
- 面向 AI 的四条趋势：更聪明的 CSI 驱动与数据管理、对象存储成为一等公民、NVMe-oF 与并行文件系统、按数据位置而非 CPU/内存调度的 data-aware scheduling。

## 导读

这是 SIG Spotlight 系列对 SIG Storage 的一次访谈，受访者是联合主席 Xing Yang。话题从「Kubernetes 一开始只打算跑无状态负载」讲起，串起 PersistentVolume 的 in-tree 时代、CSI 把驱动移出核心代码、到今天 COSI 想把对象存储也拉进同一套抽象。中段是最有信息量的部分：v1.36 里 VolumeGroupSnapshot 升 GA、CBT 进 Beta，v1.34 里 VolumeAttributesClass 升 GA，以及为什么「Day 2 运维」和「数据移动性」比「怎么把库跑起来」更难。最后落到 AI 时代存储的四个走向，以及想参与该从哪里进门。如果你在给平台选存储方案或评估备份策略，这篇可以当作 SIG Storage 目前的路线图快照来读。

---

在持续进行的 SIG Spotlight 系列中，我们把光打向那些推动 Kubernetes 项目前进的团队。这一次，我们与 [SIG Storage](https://github.com/kubernetes/community/tree/master/sig-storage) 做了交流——这个小组负责持久化数据、卷管理，以及把 Kubernetes 工作负载与其底层存储系统连接起来的那些接口。

我们与 [Xing Yang](https://github.com/xing-yang) 聊了 SIG 的历史、最近几个 Kubernetes 版本交付的特性，以及在 AI 工作负载成为常态之后，Kubernetes 里的存储将走向哪里。她是 SIG Storage 的联合主席，也是 VMware by Broadcom 的软件工程师。

## 自我介绍

**能否介绍一下你自己，以及你在 SIG Storage 中担任的角色？**

我叫 [Xing Yang](https://github.com/xing-yang)，是 VMware by Broadcom 的软件工程师。我是 SIG Storage 的联合主席，另一位联合主席是来自 Google 的 [Saad Ali](https://github.com/saad-ali)。SIG Storage 还有两位 Tech Lead：来自 Google 的 [Michelle Au](https://github.com/msau42) 和来自 Red Hat 的 [Jan Šafránek](https://github.com/jsafrane)。

**最初是什么把你吸引到 Kubernetes 的存储领域？你又是怎么开始贡献的？**

我一直都在存储领域工作，所以当我开始学 Kubernetes 时，SIG Storage 自然就是我的起点。我开始参加 [SIG Storage 会议](https://github.com/kubernetes/community/blob/main/sig-storage/README.md#meetings)，试着搞清楚自己能帮上什么忙。那还是在[容器存储接口](https://github.com/container-storage-interface/spec/blob/master/spec.md)（CSI）第一个版本发布之前——很多东西都还在演进中。那是一个非常激动人心的时期。

**你今天主动维护或评审哪些子项目或领域？**

我是 Kubernetes CSI 的 maintainer。CSI 有多个 sidecar——比如 `csi-provisioner`、`csi-attacher`、`csi-resizer` 和 `csi-snapshotter`——每个 Kubernetes 版本发布后，我们都要跟着发布它们。我还是[数据保护工作组](https://github.com/kubernetes/community/blob/main/wg-data-protection/README.md)（Data Protection WG）的联合主席，这个工作组由 SIG Storage 与 [SIG Apps](https://github.com/kubernetes/community/tree/main/sig-apps) 共同赞助。该工作组产出了若干特性，用来填补 Kubernetes 内数据保护支持的空白。其中之一是[卷组快照](https://kubernetes.io/docs/concepts/storage/volume-group-snapshots/)（Volume Group Snapshot），它为应用使用的多个卷提供崩溃一致的组快照。[变更块追踪](https://github.com/kubernetes/enhancements/issues/3314)（Changed Block Tracking，CBT）是 DP WG 的另一个关键特性，用来支撑高效的备份。

## 关于 SIG Storage

**对新人来说：用你自己的话讲，SIG Storage 是什么？你们试图解决 Kubernetes 里的哪些问题？**

SIG Storage 是一个[特别兴趣小组](https://github.com/kubernetes/community/blob/main/governance.md)（Special Interest Group），关注的是如何为跑在 Kubernetes 集群里的容器提供存储。我们定义标准接口，让存储厂商可以写一个驱动，就让自己底层的存储系统被 Kubernetes 里的容器使用。

**为什么 Kubernetes 需要一个专门的存储 SIG？在分布式系统里，存储为什么难？**

Kubernetes 刚推出时，只面向无状态工作负载。容器应用被视为短暂的，因此不需要持久化数据。但情况发生了巨大变化。有状态工作负载开始在 Kubernetes 上运行，我们需要一个专门的 SIG 来应对随之而来的存储挑战。PersistentVolumeClaim、PersistentVolume 和 StorageClass 都是在这个背景下引入的，用于为 Kubernetes 中运行的应用提供数据卷。

**SIG Storage 最初是怎么成立的？它的使命随时间发生了哪些变化？**

SIG Storage 成立是为了解决在 Kubernetes 内处理持久化数据的挑战。早期 PersistentVolume 是以 in-tree 插件的形式实现的，SIG 在开发 PersistentVolume 和 PersistentVolumeClaim 这些核心存储原语的同时，也管理着这些插件。

容器存储接口（CSI）后来被引入，在简化存储集成的过程中起了关键作用，它让第三方存储提供者可以开发和维护自己的 out-of-tree 插件，而无需改动 Kubernetes 核心代码。

> 💡 **译注**：为什么 CSI 是 SIG Storage 的分水岭？在 in-tree 时代，每接一家存储都要往 kubernetes/kubernetes 里提交驱动代码，这意味着驱动和 Kubernetes 一起走发布节奏、一起受核心代码的兼容性约束，而且任何驱动 bug 都会变成核心项目的 bug。CSI 把「接口」和「实现」切开：接口是标准化的 gRPC 服务定义，实现由厂商在集群外自己发布。代价是生态里多了一组必须与 Kubernetes 同版本的 sidecar（`csi-provisioner` 等）——这也是为什么 Xing Yang 要把「每个 Kubernetes 版本后发布 sidecar」当成自己的一项固定工作。

基本集成问题被 CSI 解决之后，SIG 的使命扩展到包含利用这套新接口的高级存储特性。SIG 还通过[容器对象存储接口](https://github.com/kubernetes-sigs/container-object-storage-interface)（COSI）把范围扩大到了对象存储。

## 当前工作与路线图

**SIG Storage 目前正在积极推动的头部特性有哪些？**

数据保护工作组一直在做几个令人兴奋的特性：

- **VolumeGroupSnapshot** 是一个 Kubernetes 特性，能够对多个 PersistentVolume 同时做崩溃一致的、某一时间点的快照。它通过在完全相同的时间点原子地捕获组内所有卷，为依赖多个卷的应用（比如数据库）保证数据完整性。它刚刚在 Kubernetes v1.36 升为 GA。
- **CSI 变更块追踪（CBT）** 支持高效的增量备份。它让存储系统只上报自上次快照以来发生变更的块，从而显著减少需要传输的数据量。它刚刚在 Kubernetes v1.36 进入 Beta。

另一个值得强调的特性是**容器对象存储接口（COSI）**。COSI 提供了一个标准接口，用于在 Kubernetes 中供应和使用对象存储 bucket——它为容器化应用标准化对象存储，就像 CSI 当初为块存储和文件存储所做的那样。COSI 现在正在迁往 `v1alpha2`，并计划在未来的某个版本晋升为 Beta。

**SIG Storage 最近有哪些工作，你认为对用户是一场「胜利」？**

[VolumeAttributesClass](https://kubernetes.io/docs/concepts/storage/volume-attributes-classes/) 在 Kubernetes v1.34 升为 GA，对管理有状态工作负载的用户来说是一场重大胜利。以前，修改 IOPS、吞吐这类卷属性需要带外操作或会造成中断的操作。现在，用户可以直接通过 Kubernetes API 动态调整 IOPS、吞吐这类存储属性——为峰值负载扩容，或为优化成本降配——无需外部流程，也不必停机。

VolumeAttributesClass 使得在不重建卷的前提下动态修改存储特性成为可能。它补全了整幅图景：用户现在既能动态调整容量，也能调整其他存储属性，就像今天可以为计算资源同时调整 CPU 与内存一样。

**往后看一两个版本，路线图上有什么值得关注的？**

我想提一下 [Volume Health](https://github.com/kubernetes/enhancements/issues/1432) 特性。这个特性旨在为持久卷的运行状态与完整性提供关键的可见性。通过让存储驱动和 Kubernetes 控制面都能上报问题，它使得对卷相关问题做主动监控和识别成为可能。

目前，卷健康信息是通过非持久化的 event 上报的。我们正在积极研究对这个特性的增强，目标是未来支持自动化的修复能力。

**有没有哪些领域你特别希望社区展开更多讨论或提供帮助？**

我们一直需要社区的帮助：修 bug、补测试、帮忙评审。

我们也希望拿到对 Alpha 特性 [Mutable PV Affinity](https://github.com/kubernetes/enhancements/issues/4762) 的反馈，它在 Kubernetes v1.35 引入。使用场景包括把卷从 zonal 存储迁移到 regional 存储，或从一种磁盘类型迁移到另一种。

另一个话题是**卷复制（volume replication）**。它在 [KubeCon Atlanta](https://www.cncf.io/reports/kubecon-cloudnativecon-north-america-2025/) 上被提出，并已在数据保护工作组中讨论。对这个话题感兴趣的社区成员欢迎参加 DP WG 的会议。

**今天用户在 Kubernetes 上运行有状态工作负载时，面临的最大挑战是什么？**

虽然 Kubernetes 已经把数据库、AI pipeline 这类有状态工作负载带进了主流，但在一个为「短暂性」设计的系统里管理「状态」依然困难：

- **数据引力与存储局部性**：Pod 几秒就能搬走，数据却有引力。如果一个节点故障，使用本地存储的 Pod 就卡住了。运维人员必须判断这次故障是暂时的还是永久的——这是个高风险决策。这也正是我们在增强 Volume Health 特性的原因：提供自动化恢复决策所需的可见性。
- **Day 2 复杂度**：把一个数据库搭起来很容易；长期维持它的健康才是真正的挑战。StatefulSet 这类标准 Kubernetes 对象提供了一个基线，但它们缺少 schema 升级、引擎打补丁、集群级 Kubernetes 升级这类任务所需的运维逻辑。
- **数据移动性**：搬动持久化数据仍然是一道显著的坎——无论是在存储层级之间迁移、跨可用区搬工作负载，还是迁移到另一个集群。这个挑战还包括为高可用与灾难恢复而做的持续同步与复制。

## 存储与 AI

**随着 AI/ML 工作负载增长，你如何看待未来几年 Kubernetes 中存储的演进？**

当 Kubernetes 从容器编排器演化为 AI 的「操作系统」时，我看到几个影响存储的趋势：

- **更智能的数据管理**：我们会看到重心转向更聪明的 CSI 驱动和数据管理工具，它们提供自动分层、快照、迁移、复制这类高级能力——专门针对高性能 AI/ML 工作流和大数据平台做优化。
- **对象存储成为一等公民**：AI 数据集如今常常达到 EB 级，使对象存储成为 AI 工作负载的首选。COSI 正在把 bucket 管理标准化，就像 CSI 当初对磁盘所做的那样，让数据科学家用 BucketClaim 就能原生地供应 S3 兼容存储，并把对象、文件、块存储统一到同一条工作流里。
- **性能与低延迟**：对 AI/ML 来说，存储需要跟上 GPU 的处理速度。这会加速高性能并行文件系统和 NVMe-over-Fabrics（NVMe-oF）技术的采用，并由 Kubernetes 原生管理。传统块/文件存储与内存级速度存储之间的界线会继续模糊。
- **数据感知调度**：Kubernetes 调度器不再只考虑 CPU 和 RAM，而会越来越多地依据数据位置来决定 Pod 的落点——在「搬数据」与「搬计算」之间计算成本，以维持大规模数据平台的性能。

---

SIG Storage 持续攻坚 Kubernetes 里最难的一些问题：让有状态应用可靠运行、让存储操作透明且可组合，如今还要扩展到满足 AI 时代工作负载的需求。无论你是在生产环境里管理数据库的用户，还是对存储内部实现好奇的开发者，SIG Storage 里都有你的位置。

如果你想参与，可以看看 [SIG Storage 社区页面](https://www.kubernetes.dev/community/community-groups/sigs/storage/)，并加入[双周会议](https://github.com/kubernetes/community/tree/master/sig-storage#meetings)。你也可以在 Slack 上找到 SIG：[#sig-storage](https://kubernetes.slack.com/messages/sig-storage)。

- [SIG Storage 邮件列表](https://groups.google.com/a/kubernetes.io/g/sig-storage)
- [SIG Storage 的 Slack 频道](https://kubernetes.slack.com/messages/sig-storage)
- [数据保护工作组](https://github.com/kubernetes/community/blob/master/wg-data-protection/README.md)

---

## 总结

- **这一年的主线是「补齐自动化运维的缺口」**：VolumeGroupSnapshot（v1.36 GA）与 CBT（v1.36 Beta）解决的是备份的一致性与增量效率，VolumeAttributesClass（v1.34 GA）解决的是「不重建卷就能调性能」。
- **COSI 是下一个 CSI 级抽象**：把 bucket 的供应与消费标准化，`v1alpha2` 之后计划进 Beta；它出现的动因是 AI 数据集已达 EB 级，对象存储成为首选而非补充。
- **最难的三个问题不在「跑起来」而在「跑下去」**：数据引力决定故障时 Pod 能不能迁走，Day 2 逻辑（schema 升级、引擎打补丁）StatefulSet 提供不了，数据移动性则牵涉同步与复制。
- **值得关注的开放项**：Volume Health 目前只通过非持久化 event 上报，目标是支撑自动修复；Mutable PV Affinity 仍是 v1.35 的 Alpha，需要社区反馈；卷复制还在 DP WG 讨论阶段。
- **参与门槛很低**：修 bug、补测试、评审都缺人手，双周会议有欧美与欧亚两个时段，Slack 上的 `#sig-storage` 是最快的入口。
