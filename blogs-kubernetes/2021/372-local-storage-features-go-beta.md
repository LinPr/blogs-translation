# 本地存储：容量追踪、分布式供应与通用临时卷进入 Beta

> 原文标题：Local Storage: Storage Capacity Tracking, Distributed Provisioning and Generic Ephemeral Volumes hit Beta
> 原文链接：https://kubernetes.io/blog/2021/04/14/local-storage-features-go-beta/
> 发布日期：2021-04-14
> 原文作者：Patrick Ohly（Intel）

---

## 核心要点

- Kubernetes 1.21 把「通用临时卷」与「存储容量追踪」两个特性推进到 beta，同时配合 CSI external-provisioner 的分布式供应能力，让节点本地存储驱动的开发与部署显著简化。
- 分布式供应从 external-provisioner v2.1.0（随 Kubernetes 1.20 发布）开始支持：每个节点部署一个实例，各实例协作建卷，不再需要中心组件，节点之间也不需要通信。
- 存储容量追踪于 1.19 引入、1.21 进入 beta，做法是让驱动把容量信息发布成 `CSIStorageCapacity` 对象，由调度器自己过滤节点，从而彻底摆脱 scheduler extender。
- 通用临时卷补上了 CSI 临时卷的关键缺陷：它由控制器按 Pod 生命周期创建并管理 PVC，因此调度失误后走正常的重试恢复路径，而不会把 Pod 永久卡住。
- 已知限制有四条：两者都会增加 API server 负载；调度决策对容量的影响未被建模，可能把多个 Pod 挤到同一节点；集群自动伸缩器暂时无法为需要卷的 Pod 扩容；分布式快照与扩容尚未支持。
- 从 alpha 到 beta，通用临时卷的 API 完全没变；另外两个特性相互独立，可以只启用其中一个。

## 导读

节点本地存储（Local PV、PMEM）在 Kubernetes 上一直有点别扭：镜像能跑，但驱动得自己造一套调度协调机制。1.21 的三项改动正是针对这个别扭：供应改成分布式、容量信息交给调度器直接读、临时卷改用 PVC 来表达。文章先讲清楚旧方案为什么复杂（中心组件、scheduler extender、CSI 临时卷的不可恢复性），再逐条说明新特性怎么把复杂度消掉，最后坦白列出还没有解决的问题。读完你会明白什么时候该用通用临时卷、什么时候仍需避开多卷 Pod。

---

Kubernetes 中的[「通用临时卷」](https://kubernetes.io/docs/concepts/storage/ephemeral-volumes/#generic-ephemeral-volumes)与[「存储容量追踪」](https://kubernetes.io/docs/concepts/storage/storage-capacity/)两个特性，在 Kubernetes 1.21 中晋升为 beta。配合 CSI external-provisioner 的[分布式供应支持](https://github.com/kubernetes-csi/external-provisioner#deployment-on-each-node)，那些管理节点本地存储的 Container Storage Interface（CSI）驱动的开发与部署都变得容易了很多。

这篇博客解释这类驱动以前是怎么工作的，以及用这些新特性可以把驱动做得多简单。

## 我们在解决什么问题

已经有针对本地存储的驱动，例如面向传统磁盘的 [TopoLVM](https://github.com/cybozu-go/topolvm) 和面向[持久内存](https://pmem.io/)的 [PMEM-CSI](https://intel.github.io/pmem-csi/latest/README.html)。它们能工作，今天在更老的 Kubernetes 版本上也已经可用，但当初做到这一步并不轻松。

### 需要一个中心组件

第一个问题是卷供应：它是通过 Kubernetes 控制面处理的。必须有某个组件对 [PersistentVolumeClaim](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#persistentvolumeclaims)（PVC）做出反应并创建卷。通常这由一个中心部署的 [CSI external-provisioner](https://kubernetes-csi.github.io/docs/external-provisioner.html) 加上一个随后连接存储后端的 CSI 驱动组件来完成。但对于本地存储，根本不存在这样的后端。

TopoLVM 的解法是让它自己的各个组件通过 Kubernetes API server 互相通信——创建自定义资源，然后各自对其做出反应。于是，尽管 TopoLVM 基于 CSI 这个与具体容器编排器无关的标准，它却只能在 Kubernetes 上工作。

PMEM-CSI 则自建了一条存储后端通道，通过 gRPC 调用通信。保护这条通道依赖 TLS 证书，这让驱动部署变得更复杂。

### 让 Pod 调度器知道容量

下一个问题是调度。当卷与 Pod 独立创建（即「立即绑定」）时，CSI 驱动必须在完全不了解将要使用该卷的 Pod 的情况下选定一个节点。拓扑信息随后会迫使这些 Pod 只能运行在卷所在的节点上。如果那个节点上的内存或 CPU 等其他资源已经耗尽，Pod 就起不来。要避免这种情况，可以在 StorageClass 里配置卷创建应当等待第一个使用该卷的 Pod（`volumeBinding: WaitForFirstConsumer`）。在这种模式下，Kubernetes 调度器先根据其他约束试探性地选一个节点，然后要求 external-provisioner 在该节点上创建可用的卷。如果本地存储耗尽了，provisioner [可以请求](https://github.com/kubernetes-csi/external-provisioner/blob/master/doc/design.md)再跑一轮调度。但在不知道可用容量的情况下，调度器可能每次都挑中同一个不合适的节点。

TopoLVM 和 PMEM-CSI 都用 scheduler extender 解决了这个问题。这确实能用，但部署驱动时很难配置，因为 kube-scheduler 与驱动之间的通信方式高度依赖于集群当初是怎么搭起来的。

### 重新调度

本地存储的一个常见用途是临时空间（scratch space）。对于这种用途，比持久卷更合适的是随 Pod 创建、随 Pod 销毁的临时卷。最初用 CSI 驱动支持临时卷的 API（因此被称为 [「*CSI* 临时卷」](https://kubernetes.io/docs/concepts/storage/ephemeral-volumes/#csi-ephemeral-volumes)）是[为轻量卷设计的](https://github.com/kubernetes/enhancements/blob/master/keps/sig-storage/20190122-csi-inline-volumes.md)——那种卷创建基本不会失败。它的卷创建发生在 Pod 已经永久调度到某个节点之后，与传统的供应方式（先尝试创建卷，再把 Pod 调度到节点上）正好相反。CSI 驱动必须专门修改才能支持「CSI 临时卷」，TopoLVM 和 PMEM-CSI 都做了这个改造。但由于该特性在 Kubernetes 中的设计，一旦节点上的存储容量耗尽，Pod 可能永久卡住。scheduler extender 试图避免这种情况，但没法做到 100% 可靠。

下图对比了这两种供应思路：

![把「中心协调」换成「各自发布状态 + 调度器读状态」，是 1.21 这两个特性共同的思路。](/images/posts/kubernetes/372-local-storage-features-go-beta/02-provisioning-compare.svg)

## Kubernetes 1.21 中的增强

### 分布式供应

从随 Kubernetes 1.20 发布的 [external-provisioner v2.1.0](https://github.com/kubernetes-csi/external-provisioner/releases/tag/v2.1.0) 开始，供应可以由[部署在每个节点上、与 CSI 驱动放在一起](https://github.com/kubernetes-csi/external-provisioner#deployment-on-each-node)的 external-provisioner 实例来处理，这些实例相互协作完成建卷（即「分布式供应」）。不再需要中心组件，因此至少对供应而言，也不再需要节点之间的通信。

### 存储容量追踪

scheduler extender 仍然需要某种办法来了解每个节点上的容量。PMEM-CSI 在 v0.9.0 切换到分布式供应时，是通过查询本地驱动容器暴露的 metrics 数据来实现的。但彻底消除对 scheduler extender 的需求对用户也更好，因为驱动部署会变得更简单。[存储容量追踪](https://kubernetes.io/docs/concepts/storage/storage-capacity/)（[1.19 引入](https://kubernetes.io/blog/2020/09/01/ephemeral-volumes-with-storage-capacity-tracking/)，1.21 晋升 beta）实现了这一点。它的做法是把容量信息发布到 `CSIStorageCapacity` 对象里。调度器自己用这些信息过滤掉不合适的节点。由于信息可能不够新，Pod 仍有可能被分配到存储不足的节点，只是概率更低；等信息刷新之后，该 Pod 的下一轮调度尝试应该会成功。

### 通用临时卷

所以 CSI 驱动仍然需要具备从糟糕调度决策中恢复的能力，而这对「CSI 临时卷」来说被证明是无法实现的。[「*通用*临时卷」](https://kubernetes.io/docs/concepts/storage/ephemeral-volumes/#generic-ephemeral-volumes)是 1.21 中晋升 beta 的另一个特性，它没有这个限制。该特性新增了一个控制器，按 Pod 的生命周期创建并管理 PVC，因此正常的恢复机制对它们同样有效。已有的存储驱动无需为这个新场景增加任何新逻辑，就能处理这些 PVC。

下图示意容量追踪的路径：

![本地 CSI 驱动按节点发布容量，调度器读取 CSIStorageCapacity 过滤节点，再由每节点一个的 external-provisioner 就地建卷。](/images/posts/kubernetes/372-local-storage-features-go-beta/01-capacity-tracking.svg)

> 💡 **译注**：为什么把容量写成 `CSIStorageCapacity` 对象就能替掉 scheduler extender？关键在于「谁是数据的所有者」。extender 是把驱动插进调度流程里回答问题，这意味着驱动的部署必须知道 kube-scheduler 的地址、证书、以及集群特有的调度配置，跨集群就不可移植。而 `CSIStorageCapacity` 只是 API server 里的普通对象，驱动负责写、调度器负责读，中间靠标准的 watch 机制解耦，双方都不需要知道对方在哪。代价是信息有延迟——这也是原文特别说明「Pod 仍可能被分到容量不足的节点，只是概率更低」的原因。

## 已知限制

通用临时卷与存储容量追踪都会增加 API server 的负载。这是否构成问题，很大程度上取决于工作负载类型，尤其是有多少 Pod 挂着卷、这些卷的创建与销毁有多频繁。

我们没有尝试去建模调度决策会如何影响存储容量，因为这种影响会因存储系统的实现方式而有很大差异。带来的后果是：多个带未绑定卷的 Pod 可能被分配到同一个节点，即使容量只够一个 Pod。调度应该能恢复，但如果调度器对存储知道得更多，效率会更高。

由于存储容量是由运行中的 CSI 驱动发布的，而集群自动伸缩器需要关于一个尚未创建出来的节点的信息，它目前不会为需要卷的 Pod 扩容集群。关于[如何提供这类信息](https://github.com/kubernetes/autoscaler/pull/3887)已有想法，但这个方向还需要更多工作。

分布式快照（distributed snapshotting）与扩容（resizing）目前还不支持。改造对应的 sidecar 应该是可做的，external-snapshotter 与 external-resizer 都已经有跟踪 issue，只是还需要有人认领。

对于挂载多个卷的 Pod，从糟糕调度决策中恢复可能会失败，尤其当这些卷都是节点本地的时候：如果一个卷已经创建成功，而另一个卷发现存储不足，那么第一个卷会继续存在，从而迫使调度器把这个 Pod 放到该卷所在的节点上。关于如何处理这种情况[已有想法](https://github.com/kubernetes/enhancements/pull/1703)——回滚卷的供应，但这还处于头脑风暴的极早期，连 KEP 都还没合入。就目前而言，最好避免创建挂载多于一个持久卷的 Pod。

## 启用新特性与下一步

随着这些特性在 1.21 中进入 beta，启用它们不需要任何额外操作。通用临时卷在 CSI 驱动不做改动的情况下也能工作。更多信息见[文档](https://kubernetes.io/docs/concepts/storage/ephemeral-volumes/#generic-ephemeral-volumes)以及之前那篇[相关博客](https://kubernetes.io/blog/2020/09/01/ephemeral-volumes-with-storage-capacity-tracking/)。从 alpha 到 beta，API 完全没有变化。

对于另外两个特性，external-provisioner 的文档说明了 CSI 驱动开发者必须如何修改驱动的部署方式，以支持[存储容量追踪](https://github.com/kubernetes-csi/external-provisioner#capacity-support)与[分布式供应](https://github.com/kubernetes-csi/external-provisioner#deployment-on-each-node)。这两个特性相互独立，因此只启用其中一个也没问题。

如果你正在使用这些新特性，[SIG Storage](https://github.com/kubernetes/community/tree/master/sig-storage) 很想听到你的反馈。可以通过[邮件](https://groups.google.com/forum/#!forum/kubernetes-sig-storage)、[Slack](https://slack.k8s.io/)（频道 [`#sig-storage`](https://kubernetes.slack.com/messages/sig-storage)）以及[例行的 SIG 会议](https://github.com/kubernetes/community/tree/master/sig-storage#meeting)联系我们。描述一下你的工作负载会非常有用，有助于验证设计决策、搭建性能测试，并最终把这些特性推向 GA。

## 致谢

非常感谢社区中为这些特性做出贡献或提供反馈的成员，包括 SIG Scheduling、SIG Auth 的成员，当然还有 SIG Storage 的成员！

---

## 总结

- 三个特性解决的是同一个根源问题：本地存储没有共享后端，所以「谁来决定卷放在哪」必须重新设计。
- 分布式供应把中心组件拆成每节点一个实例，节点间不需要通信；容量追踪把「驱动知道的事」变成调度器能读的 API 对象；通用临时卷把临时卷落到 PVC 上，换来可恢复性。
- 三者的耦合度很低：通用临时卷开箱即用且 CSI 驱动无需改动，另外两个可以单独启用。
- 最大的实际约束是「避免一个 Pod 挂多个持久卷」——目前没有回滚机制，第一个建成的卷会锁死调度结果。
- 集群自动伸缩器暂时不会为需要卷的 Pod 扩容，如果你的场景依赖 autoscaler，这一点要先评估。
- 信息延迟是这套设计的固有代价：`CSIStorageCapacity` 不是实时真相，调度器只能降低出错概率，不能保证不出错。
