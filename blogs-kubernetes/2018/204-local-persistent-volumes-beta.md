# Kubernetes 本地持久卷进入 Beta

> 原文标题：Local Persistent Volumes for Kubernetes Goes Beta
> 原文链接：https://kubernetes.io/blog/2018/04/13/local-persistent-volumes-beta/
> 发布日期：2018-04-13

---

## 核心要点

- Kubernetes 1.10 把 **Local Persistent Volumes** 推进到 beta：可以直接挂载的本地磁盘可以作为 PersistentVolume 声明，并被之前只支持远程卷类型的 StatefulSet 消费。
- 它要解决的是 `hostPath` 的三个老问题——可移植性差、磁盘计量缺失、调度的拓扑约束无人负责；本地卷把「这块盘只在这台机器上」这件事显式写进 PV 的 `nodeAffinity`。
- 关键开关是 StorageClass 的 `volumeBindingMode: WaitForFirstConsumer`：PVC 创建后不立即绑定，等 Pod 被调度时再由调度器选盘，这样绑定结果天然满足资源、selector、亲和性等全部约束。
- beta 阶段**不支持动态供给**，所有本地 PV 必须静态创建；磁盘需管理员预先分区、格式化、挂载，回收策略只能是 `Retain`，释放后要人工清理才能复用。
- 官方提供的 local volume manager 监视一个 discovery 目录，自动为新增挂载点创建 PV，并在 PVC 删除后清空目录、删除 PV，把生命周期后半段自动化。
- 明确警告：本地卷只适合能容忍节点故障与数据丢失的工作负载（缓存、跨节点分片的分布式存储如 Cassandra / Gluster / Ceph），绝大多数应用应继续用高可用远程存储。

## 导读

1.10 里本地持久卷进入 beta，意味着 StatefulSet 终于可以正经地用上节点上的 SSD：盘不再是 `hostPath` 那种「拿宿主机目录凑合」，而是一个带节点亲和性、能被 PVC 认领、能被调度器纳入决策的 PV。文章围绕三件事展开：为什么 `hostPath` 在生产里撑不住、为什么绑定必须推迟到调度之后、以及管理员日常怎么把这个流程自动化。它同时给了一段不太客气的免责声明——本地卷会把你钉死在某一台机器上，大多数应用不该用它。

---

[Local Persistent Volumes](https://kubernetes.io/docs/concepts/storage/volumes/#local) 是 Kubernetes 1.10 中的 beta 特性，它让你可以在 StatefulSet 中利用本地磁盘。你可以把直接挂载的本地磁盘声明为 PersistentVolume，并用与以往完全相同的 PersistentVolumeClaim 对象在 StatefulSet 中使用它们——而在此之前，这类 PVC 只支持远程卷类型。

持久化存储对于运行有状态应用至关重要，Kubernetes 已经通过 StatefulSet、PersistentVolumeClaim 和 PersistentVolume 支持这类工作负载。这些原语很好地支持了远程卷类型——这类卷可以从集群中任意节点访问——却不支持本地卷，因为本地卷只能从特定节点访问。随着在 Kubernetes 中运行更多工作负载的需求增长，在可复制的有状态工作负载中使用本地高速 SSD 的需求也在增长。

## 应对 hostPath 的挑战

先前通过 hostPath 卷访问本地存储的机制有许多挑战。hostPath 卷在生产环境中大规模使用很困难：使用 hostPath 卷时，运维人员需要自己照看本地磁盘管理、拓扑以及单个 Pod 的调度，并且无法使用许多 Kubernetes 特性（比如 StatefulSet）。既有的、使用远程卷的 Helm chart 无法轻易改造成使用 hostPath 卷。Local Persistent Volumes 特性旨在解决 hostPath 卷在可移植性、磁盘计量和调度方面的挑战。

## 免责声明

在详细介绍如何使用 Local Persistent Volumes 之前，请注意本地卷并不适合大多数应用。使用本地存储会把你的应用绑定到那个特定节点上，让应用更难调度。如果该节点或本地卷发生故障、变得不可访问，那么对应的 Pod 也会变得不可访问。此外，许多云服务商对本地存储并不提供广泛的数据持久性保证，因此某些场景下你可能会丢失全部数据。

出于这些原因，大多数应用应继续使用高可用、可远程访问的持久存储。

## 适合的工作负载

一些适合使用本地存储的用例包括：

- 对数据集做缓存，利用数据引力（data gravity）实现快速处理
- 在多个节点之间分片或复制数据的分布式存储系统。例子包括 Cassandra 这类分布式数据存储，或 Gluster、Ceph 这类分布式文件系统。

适合的工作负载能够容忍节点故障、数据不可用和数据丢失。它们为集群的其余部分提供关键的、对延迟敏感的基础设施服务，因此相比其他工作负载应当以更高优先级运行。

## 启用更聪明的调度与卷绑定

管理员必须为本地持久卷启用更聪明的调度。在为本地 PersistentVolume 创建任何 PersistentVolumeClaim 之前，必须先创建一个 `volumeBindingMode` 设为 `WaitForFirstConsumer` 的 StorageClass：

```
kind: StorageClass
apiVersion: storage.k8s.io/v1
metadata:
  name: local-storage
provisioner: kubernetes.io/no-provisioner
volumeBindingMode: WaitForFirstConsumer
```

这个设置告诉 PersistentVolume 控制器不要立即绑定 PersistentVolumeClaim。相反，系统会等到需要一个卷的 Pod 被调度时才动手。随后调度器会考虑 Pod 的其他调度约束与策略，挑选一个合适的本地 PersistentVolume 进行绑定。这确保了初始的卷绑定与 Pod 的资源需求、selector、亲和性与反亲和性策略等全部兼容。

下图示意这条延迟绑定的链路：

![WaitForFirstConsumer 把 PV 绑定推迟到 Pod 调度阶段：调度器先按 nodeAffinity 等方法选定节点，再在同节点上完成绑定与挂载。](/images/posts/kubernetes/204-local-persistent-volumes-beta/01-binding-flow.svg)

> 💡 **译注**：为什么非要等到调度之后再绑定？因为本地 PV 的可用性取决于「哪台机器」，而这恰恰是调度器才掌握的信息。如果在 PVC 创建时就按容量随手绑一个 PV，很可能绑到 A 节点的盘上，而 Pod 因为资源或亲和性最终被调度到 B 节点——要么调度失败，要么被迫把 Pod 拉回 A 节点、牺牲其他约束。把绑定时机往后挪，就让「选盘」和「选节点」变成同一个决策；这也正是 `volumeBindingMode` 这个字段被放在 StorageClass 上、而不是写死在 PV 里的原因——绑定策略属于存储类别的属性。

注意 beta 阶段不支持动态供给。所有本地 PersistentVolume 都必须以静态方式创建。

## 创建本地持久卷

在这个初始 beta 版本中，本地磁盘必须先由管理员预先分区、格式化并挂载到本地节点上。共享文件系统上的目录也受支持，但同样必须在使用前创建好。

本地卷准备好之后，你就可以为它创建 PersistentVolume 了。在下面这个例子里，本地卷挂载在节点 `my-node` 的 `/mnt/disks/vol1` 上：

```
apiVersion: v1
kind: PersistentVolume
metadata:
  name: example-local-pv
spec:
  capacity:
    storage: 500Gi
  accessModes:
  - ReadWriteOnce
  persistentVolumeReclaimPolicy: Retain
  storageClassName: local-storage
  local:
    path: /mnt/disks/vol1
  nodeAffinity:
    required:
      nodeSelectorTerms:
      - matchExpressions:
        - key: kubernetes.io/hostname
          operator: In
          values:
          - my-node
```

注意 PersistentVolume 对象里新增了一个 `nodeAffinity` 字段：Kubernetes 调度器正是通过它理解这个 PersistentVolume 绑在某个特定节点上。`nodeAffinity` 对本地 PersistentVolume 是必填字段。

当像这样手工创建本地卷时，唯一支持的 `persistentVolumeReclaimPolicy` 是 `Retain`。当 PersistentVolume 从 PersistentVolumeClaim 释放后，管理员必须手动清理并重新设置本地卷，才能再次使用。

## 自动化本地卷的创建与删除

手工创建和清理本地卷是很大的管理负担，所以我们写了一个简单的 local volume manager 来自动化其中一部分工作。它位于 [external-storage 仓库](https://github.com/kubernetes-incubator/external-storage/tree/master/local-volume)，是一个可选程序，你可以把它部署到集群里，仓库中附有说明与示例部署 spec。

要使用它，本地卷仍然必须先由管理员在本地节点上设置并挂载好。管理员需要把本地卷挂载到一个可配置的「discovery 目录」里，local volume manager 能识别这个目录。共享文件系统上的目录也受支持，但必须 bind-mount 进 discovery 目录。

这个 local volume manager 会监视 discovery 目录，寻找任何新的挂载点。对每一个检测到的新挂载点，管理器会创建一个带有相应 `storageClassName`、`path`、`nodeAffinity` 和容量的 PersistentVolume 对象。这些 PersistentVolume 对象最终可以被 PersistentVolumeClaim 认领，然后挂载到 Pod 中。

当一个 Pod 用完这个卷、并删除了对应的 PersistentVolumeClaim 之后，local volume manager 会通过删除其中所有文件来清理本地挂载，然后删除 PersistentVolume 对象。这会触发发现循环：系统为该卷创建一个新的 PersistentVolume，它可以被新的 PersistentVolumeClaim 复用。

一旦管理员完成了本地卷挂载的初始设置，这个 local volume manager 就接管 PersistentVolume 生命周期的其余部分，不再需要管理员的任何进一步干预。

下图示意这个发现循环：

![local volume manager 的发现循环：监视 discovery 目录生成 PV，PVC 删除后清空卷并删掉 PV，下一轮发现又把它注册成可复用的新 PV。](/images/posts/kubernetes/204-local-persistent-volumes-beta/02-discovery-loop.svg)

## 在 Pod 中使用本地卷

经过上面这些管理员工作之后，用户到底要怎么把本地卷挂载进自己的 Pod？从用户视角看很幸运：请求本地卷的方式与其他任何 PersistentVolume 类型完全一样——通过 PersistentVolumeClaim。只要在 PersistentVolumeClaim 对象里为本地卷指定合适的 `StorageClassName`，剩下的系统都会处理！

```
kind: PersistentVolumeClaim
apiVersion: v1
metadata:
  name: example-local-claim
spec:
  accessModes:
  - ReadWriteOnce
  storageClassName: local-storage
  resources:
    requests:
      storage: 500Gi
```

或者在 StatefulSet 中作为 `volumeClaimTemplate`：

```
kind: StatefulSet
...
 volumeClaimTemplates:
  - metadata:
      name: example-local-claim
    spec:
      accessModes:
      - ReadWriteOnce
      storageClassName: local-storage
      resources:
        requests:
          storage: 500Gi
```

## 文档

Kubernetes 网站提供了[本地持久卷](https://kubernetes.io/docs/concepts/storage/volumes/#local)的完整文档。

## 未来的增强

本地持久卷的 beta 特性还远未完成。一些正在开发中的重要增强：

- 从 1.10 起，本地 raw block 卷作为 alpha 特性可用。这对于需要直接访问块设备并管理自己数据格式的工作负载很有用。
- 使用 LVM 对本地卷做动态供给正在设计中，alpha 实现会出现在未来的版本里。只要工作负载的性能要求能够容忍共享磁盘，这就会消除当前管理员预先分区、格式化并挂载本地卷的需要。

## 互补特性

[Pod 优先级与抢占](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/)是另一个与本地持久卷互补的 Kubernetes 特性。当你的应用使用本地存储时，它必须被调度到本地卷所在的那个特定节点上。你可以给本地存储工作负载较高的优先级，这样如果该节点没有空间运行你的工作负载，Kubernetes 可以抢占低优先级的工作负载来腾出位置。

对于那些必须维持法定人数（quorum）的工作负载，[Pod 中断预算](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/)也非常重要。为工作负载设置中断预算，可以确保它不会因为资源自愿性中断事件（例如升级期间的节点 drain）而掉到 quorum 以下。

[Pod 亲和性与反亲和性](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/#inter-pod-affinity-and-anti-affinity-beta-feature)确保你的工作负载要么放在一起、要么分散到不同故障域。如果你在单个节点上有多个可用的本地持久卷，那么最好指定一个 Pod 反亲和性策略，把工作负载分散到多个节点上。注意，如果你想让多个 Pod 共享同一个本地持久卷，则不需要指定 Pod 亲和性策略。调度器理解本地持久卷的位置约束，会把你的 Pod 调度到正确的节点上。

## 参与进来

如果你对这个特性有反馈，或者有兴趣参与设计与开发，请加入 [Kubernetes Storage Special-Interest-Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。我们正在快速成长，始终欢迎新的贡献者。

特别感谢来自多家公司、帮助把这个特性推进到 beta 的所有贡献者，包括 Cheng Xing（[verult](https://github.com/verult)）、David Zhu（[davidz627](https://github.com/davidz627)）、Deyuan Deng（[ddysher](https://github.com/ddysher)）、Dhiraj Hedge（[dhirajh](https://github.com/dhirajh)）、Ian Chakeres（[ianchakeres](https://github.com/ianchakeres)）、Jan Šafránek（[jsafrane](https://github.com/jsafrane)）、Matthew Wong（[wongma7](https://github.com/wongma7)）、Michelle Au（[msau42](https://github.com/msau42)）、Serguei Bezverkhi（[sbezverk](https://github.com/sbezverk)）和 Yuquan Ren（[nickrenren](https://github.com/nickrenren)）。

---

## 总结

- **本地卷的本质是给 PV 加上节点身份**。`nodeAffinity` 不是可选优化而是必填项，它让调度器能在「盘在哪」和「Pod 能去哪」之间做联合决策；少了它，本地卷就退化成一个容易绑错的静态目录。
- **`WaitForFirstConsumer` 是这套机制的地基**。它把 PV 绑定从 PVC 创建时刻挪到 Pod 调度时刻，牺牲了「PVC 立刻 Pending→Bound」的直观性，换来绑定结果与 Pod 的资源需求、selector、亲和性策略全部一致。若沿用默认的 `Immediate` 模式，PVC 在 Pod 出现之前就绑定了，绑定结果与 Pod 的调度约束无关，多节点集群里很容易绑到盘不在的那台机器上。
- **beta 的边界要记清楚**：无动态供给、只能静态建 PV、回收策略只有 `Retain`、磁盘要先分区格式化挂载。这些不是设计缺陷，而是「本地盘没有可编程的管理接口」这一现实在 API 上的投影——LVM 动态供给当时还在设计。
- **自动化只覆盖了后半程**。local volume manager 从 discovery 目录开始接管，但挂盘、格式化、把盘 bind-mount 进 discovery 目录仍要人做；共享文件系统上的目录必须 bind-mount，否则发现不到。
- **别把它当通用存储**。适用对象是能容忍节点故障的缓存层与自带副本的分布式存储；对这类负载，配套的优先级抢占（保住关键节点上的位置）和 Pod 中断预算（保住 quorum）不是加分项，而是运行前提。
