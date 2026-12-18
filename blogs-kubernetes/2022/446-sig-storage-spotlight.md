# 聚焦 SIG Storage：持久化存储、CSI 与正在进行的迁移

> 原文标题：Spotlight on SIG Storage
> 原文链接：https://kubernetes.io/blog/2022/08/22/sig-storage-spotlight/
> 发布日期：2022-08-22
> 原文作者：Frederico Muñoz (SAS)

---

## 核心要点

- SIG Storage 由 2 位 co-chair（Saad Ali、Xing Yang）和 2 位 tech lead（Michelle Au、Jan Šafránek）领导，每两周开一次例会跟进各版本的特性状态。
- 一个 PVC 被 Pod 使用要经过多个组件协作：AttachDetachController 与 external-attacher 负责挂载到节点，kubelet 负责挂载到 Pod，CSI driver 参与全程，多组件协调时会出现竞态。
- CSI 驱动已超过 100 个，且各存储系统的能力差异很大，因此「设计一套通用 API」本身就是 SIG 的长期挑战。
- v1.25 中 CSI Migration 核心 KEP 转 GA；GCE PD、AWS EBS 的迁移转 GA；vSphere 的 feature gate 默认开启但仍为 Beta；Ceph RBD 与 Portworx 转 Beta 且默认关闭；Ceph FS 转 Alpha。
- COSI（Container Object Storage Interface）在 v1.25 进入 Alpha，KEP 刚合并；CSI Ephemeral Volume 自 1.15 引入，在 v1.25 转 GA。
- Volume Snapshot API 虽是 CRD，却被视为 SIG Storage 的核心特性；多数发行版不部署其 controller 与 validation webhook，责任落到存储厂商身上，多驱动场景下容易冲突。

## 导读

SIG Storage 覆盖的问题比名字听起来复杂得多：临时与持久、本地与远端、文件与块设备，还要在不同厂商之间保证弹性与数据一致性。这篇访谈里，VMware 技术负责人、SIG Storage co-chair Xing Yang 把组织方式、CSI 的由来、CRD 带来的部署责任问题，以及 1.25 里那批存储相关 KEP 都讲了一遍。其中「一个 PVC 从创建到被 Pod 用上要经过哪些组件」这段，是理解 Kubernetes 存储复杂度最短的路径。

---

从 Kubernetes 诞生之初，持久化数据以及如何满足有状态应用的需求就是一个重要话题。对无状态部署的支持是天然的、从一开始就存在，也因此获得了大量关注并广为人知。更好地支持有状态应用的工作同样很早就已开始，每个版本都在扩大能在 Kubernetes 上运行的工作负载范围。

消息队列、数据库、集群文件系统：这些都是存储需求各不相同的解决方案的例子，而今天它们越来越多地被部署在 Kubernetes 上。处理临时与持久存储、本地与远端、文件与块设备，来自众多不同厂商，同时还要考虑如何提供用户所期待的弹性与数据一致性——这些全都在 SIG Storage 的伞下。

在这次 SIG Storage 聚焦中，[Frederico Muñoz](https://twitter.com/fredericomunoz)（SAS 云与架构负责人）与 [Xing Yang](https://twitter.com/2000xyang)（VMware 技术负责人、SIG Storage co-chair）聊了 SIG 的组织方式、当前的挑战，以及任何人可以如何参与和贡献。

## 关于 SIG Storage

**Frederico（FSM）**：你好，感谢给我这个机会了解更多关于 SIG Storage 的情况。能否介绍一下你自己、你的角色，以及你是如何参与到 SIG Storage 中的？

**Xing Yang（XY）**：我是 VMware 的技术负责人，从事云原生存储方面的工作，同时也是 SIG Storage 的 co-chair。我在 2017 年底开始参与 K8s SIG Storage，起点是为 [VolumeSnapshot](https://kubernetes.io/docs/concepts/storage/volume-snapshots/) 项目做贡献。当时 VolumeSnapshot 项目还处在实验性的 pre-alpha 阶段，需要贡献者，所以我自告奋勇去帮忙。之后我与其他社区成员一起，把 VolumeSnapshot 推到 2018 年 K8s 1.12 的 Alpha、2019 年 K8s 1.17 的 Beta，最终在 2020 年的 1.20 成为 GA。

**FSM**：只看 [SIG Storage 章程](https://github.com/kubernetes/community/blob/master/sig-storage/charter.md) 就能看出 SIG Storage 覆盖的范围很广，能否描述一下这个 SIG 是如何组织的？

**XY**：SIG Storage 有两位 co-chair 和两位 tech lead。来自 Google 的 Saad Ali 和我担任 co-chair，来自 Google 的 Michelle Au 和来自 Red Hat 的 Jan Šafránek 是 tech lead。

我们每两周开一次会，过一遍针对各个具体版本正在做的特性、确认状态、确保每个特性都有开发 owner 和 reviewer 在推进，并提醒大家发布截止时间等。关于这个 SIG 的更多信息在[社区页面](https://github.com/kubernetes/community/tree/master/sig-storage)上。人们也可以把需要关注的 PR、需要讨论的设计提案以及其他议题加到会议议程文档里。我们会在项目跟踪环节结束后过一遍这些内容。

我们还有其他例会，例如 CSI 实现会议、Object Bucket API 设计会议，以及必要时针对特定主题的一次性会议。还有一个由 SIG Storage 和 SIG Apps 共同赞助的 [K8s 数据保护工作组](https://github.com/kubernetes/community/blob/master/wg-data-protection/README.md)。SIG Storage 拥有或共同拥有在数据保护工作组中讨论的那些特性。

## 存储与 Kubernetes

**FSM**：存储在太多方面都是基础组件，尤其在 Kubernetes 中：你认为在存储管理方面，Kubernetes 特有的挑战是什么？

**XY**：在 Kubernetes 中，一次卷操作会涉及多个组件。例如，创建一个使用 PVC 的 Pod 就涉及多个组件。有 AttachDetachController 和 external-attacher 负责把 PVC 挂载到 Pod 上，有 kubelet 负责把 PVC 挂载到 Pod 内，当然 CSI driver 也参与其中。在多个组件之间协调时，有时会出现竞态条件。

另一个挑战与核心 API 和 [Custom Resource Definitions](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/)（CRD）之分有关，这个不算存储特有。CRD 是在不给 Kubernetes 核心本身增加太多代码的前提下扩展其能力的好办法。然而，这也意味着运行一个 Kubernetes 集群时需要许多外部组件。

从 SIG Storage 的角度看，最典型的一个例子是 Volume Snapshot。Volume Snapshot API 被定义为 CRD，API 定义和控制器都在树外。有一个通用的 snapshot controller 和一个 snapshot validation webhook，应该像部署 kube-controller-manager 那样部署在控制平面上。虽然 Volume Snapshot 是 CRD，但它是 SIG Storage 的核心特性。我们建议 K8s 集群发行版部署 Volume Snapshot 的 CRD、snapshot controller 和 snapshot validation webhook，然而大多数时候我们看不到发行版部署它们。于是这就成了存储厂商的问题：现在部署这些与驱动无关的通用组件成了他们的责任。如果客户想使用不止一个存储系统、部署不止一个 CSI driver，这可能导致冲突。

![一次卷操作的组件接力：控制平面的 AttachDetachController 与 external-attacher 负责 attach，节点上的 kubelet 负责 mount，CSI driver 贯穿两侧。任何一段状态对不上，Pod 就停在 ContainerCreating。](/images/posts/kubernetes/446-sig-storage-spotlight/01-volume-attach-mount.svg)

**FSM**：问题不只是单个存储系统的复杂性，你还要考虑它们在 Kubernetes 里如何一起使用？

**XY**：是的，有很多不同的存储系统可以为 Kubernetes 中的容器提供存储。它们的工作方式并不相同。要找到一套对所有人都有效的方案是很有挑战性的。

**FSM**：Kubernetes 中的存储还涉及与外部解决方案交互，可能比其他部分更甚。与厂商和外部提供商的这种交互有挑战吗？随时间有没有演变？

**XY**：是的，绝对有挑战。最初 Kubernetes 存储有 in-tree 卷插件接口。多个存储厂商实现了 in-tree 接口，并在 Kubernetes 核心代码库中拥有卷插件。这带来了很多问题：如果某个卷插件里有 bug，它会影响到整个 Kubernetes 代码库；所有卷插件都必须随 Kubernetes 一起发布；存储厂商想修自己插件里的 bug，或者想与自家产品发布节奏对齐，都没有弹性。

**FSM**：这就是 CSI 登场的地方？

**XY**：正是。于是有了 [Container Storage Interface](https://kubernetes-csi.github.io/docs/)（CSI）。这是一个行业标准，试图设计通用的存储接口，让存储厂商写一个插件就能在一系列容器编排系统（CO）上工作。现在 Kubernetes 是主要的 CO，但 CSI 刚起步时，除了 Kubernetes 还有 Docker、Mesos、Cloud Foundry。CSI 驱动在树外，因此 bug 修复和发布可以按自己的节奏进行。

与 in-tree 卷插件相比，CSI 绝对是巨大的进步。Kubernetes 对 CSI 的实现[自 1.13 版本起](https://kubernetes.io/blog/2019/01/15/container-storage-interface-ga/)已经 GA。它走了很长一段路。SIG Storage 已经有好几个版本在推进把 in-tree 卷插件迁移到树外 CSI 驱动。

> 💡 **译注**：为什么 in-tree 插件一定是问题，而 CSI 能解决？关键不在代码写得好不好，而在于「发版耦合」。in-tree 插件的代码和 kubelet 一起编译、一起发布，这意味着存储厂商要修一个三行的 bug，也得等 Kubernetes 出一个补丁版本；反过来，Kubernetes 想升级依赖也会被厂商拖住。CSI 把这条边界切成 gRPC 接口：接口稳定、实现自由。所以 CSI Migration 的真正价值不是多了一层抽象，而是把「修复周期」从「Kubernetes 发版周期」解耦成「厂商自己的周期」。

**FSM**：把驱动从 Kubernetes 主代码树搬到 CSI 是一项重要的改进。

**XY**：CSI 接口相对 in-tree 卷插件接口是改进，但仍然有挑战。存储系统太多了，目前 [CSI 驱动文档里列出的驱动超过 100 个](https://kubernetes-csi.github.io/docs/drivers.html)。这些存储系统也非常多样，所以要设计一套对所有人都有效的通用 API 很难。我们在 CSI driver 层面引入了 capabilities，但当同一个驱动提供的卷行为不一致时，仍然有挑战。前几天我们刚开了一个会讨论 Per Volume CSI Driver Capabilities——当同一个驱动同时支持块卷和文件卷时，我们在区分某些 CSI driver 能力上遇到了问题。我们会继续开会讨论这个问题。

## 持续中的挑战

**FSM**：具体到 [1.25 版本](https://github.com/kubernetes/sig-release/tree/master/releases/release-1.25)，可以看到流水线上有一批数量可观的存储相关 [KEP](https://bit.ly/k8s125-enhancements)，你会说这个版本对 SIG 特别重要吗？

**XY**：我不会说某个版本比其他版本更重要。在任何给定的版本里，我们都在处理几件非常重要的事情。

**FSM**：确实，不过有没有 1.25 特有的、你想特别指出的亮点？

**XY**：有的。对于 1.25 版本，我想强调以下几点：

- [CSI Migration](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/625-csi-migration) 是 SIG Storage 已经做了好几个版本的持续工作。目标是把手里的 in-tree 卷插件迁移到树外 CSI 驱动，并最终移除 in-tree 卷插件。1.25 中我们目标有 7 个 KEP 与 CSI 迁移相关。有一个通用的 CSI Migration 核心 KEP，目标是在 1.25 转 GA。GCE PD 和 AWS EBS 的 CSI Migration 目标也是 GA。vSphere 的 CSI Migration 目标是让 feature gate 默认开启，但在 1.25 仍保持 Beta。Ceph RBD 和 PortWorx 目标是 Beta，feature gate 默认关闭。Ceph FS 目标是 Alpha。
- 我想强调的第二项是 [COSI，Container Object Storage Interface](https://github.com/kubernetes-sigs/container-object-storage-interface-spec)。这是 SIG Storage 下的一个子项目。COSI 提出面向对象存储的 Kubernetes API，以支持为 Kubernetes 工作负载编排对象存储操作；它还引入了 gRPC 接口，让对象存储提供商可以编写驱动来制备 bucket。COSI 团队在这个项目上已经做了两年多。COSI 特性在 1.25 中目标是 Alpha，KEP 刚刚合并，COSI 团队正在按更新后的 KEP 更新实现。
- 我还想提另一个特性：[CSI Ephemeral Volume](https://github.com/kubernetes/enhancements/issues/596) 支持。这个特性允许在 Pod spec 中直接指定 CSI 卷以用于临时场景。它们可以用来把任意状态——例如配置、secret、身份信息、变量或类似信息——通过挂载卷直接注入 Pod 内部。它最初在 1.15 作为 alpha 特性引入，现在目标是 1.25 转 GA。

**FSM**：如果一定要挑出一个，你认为 SIG 正在处理的最紧迫的领域是什么？

**XY**：CSI 迁移绝对是 SIG 投入了大量精力的一个领域，已经持续了好几个版本。它也涉及多个云厂商和存储厂商的工作。

## 社区参与

**FSM**：Kubernetes 是一个社区驱动的项目。对于想参与 SIG Storage 工作的人，你有什么建议？他们应该从哪里开始？

**XY**：先看看 [SIG Storage 社区页面](https://github.com/kubernetes/community/tree/master/sig-storage)，上面有很多关于如何开始的信息。还有 [SIG 年度报告](https://github.com/kubernetes/community/blob/master/sig-storage/annual-report-2021.md)，会告诉你我们每年做了什么。看看 Contributing 指南，里面有指向一些演示材料的链接，能帮你熟悉 Kubernetes 存储概念。

参加我们[每两周一次、周四的例会](https://github.com/kubernetes/community/tree/master/sig-storage#meetings)，了解 SIG 如何运作、我们为每个版本在做什么。找一个你感兴趣的项目然后帮忙。就像我之前提到的，我就是通过为 Volume Snapshot 项目做贡献而开始参与 SIG Storage 的。

**FSM**：你有没有想补充的收尾想法？

**XY**：SIG Storage 一直欢迎新贡献者。我们需要贡献者帮助构建新特性、修 bug、做代码评审、写测试、监控 test grid 健康度、改进文档等等。

**FSM**：非常感谢你的时间和关于 SIG Storage 运作方式的洞见！

本文是[原文](https://www.kubernetes.dev/blog/2022/08/22/sig-storage-spotlight-2022/)的镜像。

---

## 总结

- **一次卷操作是好几个组件的接力**：AttachDetachController + external-attacher 做 attach，kubelet 做 mount，CSI driver 贯穿两侧。排障时「Pod 卡在 ContainerCreating」往往就是这条链上某一环的协调没对上，而不是存储本身坏了。
- **CRD 化把部署责任推给了厂商**：Volume Snapshot 是 SIG 的核心特性，却因为定义成 CRD，controller 和 webhook 要由发行版或厂商自行部署；多 CSI driver 场景下会在同名 CRD 上撞车。
- **CSI 解决了发版耦合，没解决多样性**：100 多个驱动、块与文件两种卷形态、同一驱动内行为不一致，导致 capabilities 的粒度问题（Per Volume CSI Driver Capabilities）至今仍在讨论。
- **1.25 的存储清单值得逐项核对**：CSI Migration 核心 GA、GCE PD / AWS EBS GA、vSphere 门控默认开但仍 Beta、Ceph RBD / Portworx Beta 默认关、Ceph FS Alpha、COSI Alpha、CSI Ephemeral Volume GA。门控默认值决定了升级后行为会不会变。
- **入门路径就是「参与一个具体项目」**：Xing Yang 本人从 pre-alpha 的 VolumeSnapshot 做起，一路陪到 GA——这比任何抽象的贡献指南都更能说明路径。
