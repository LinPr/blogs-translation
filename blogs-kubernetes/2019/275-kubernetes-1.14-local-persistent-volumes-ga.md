# Kubernetes 1.14：本地持久卷（Local Persistent Volumes）正式 GA

> 原文标题：Kubernetes 1.14: Local Persistent Volumes GA
> 原文链接：https://kubernetes.io/blog/2019/04/04/kubernetes-1.14-local-persistent-volumes-ga/
> 发布日期：2019-04-04

---

## 核心要点

- Local Persistent Volumes 在 **Kubernetes 1.14 晋升 GA**：1.7 为 alpha、1.10 为 beta，GA 后 API 受 [弃用政策](https://kubernetes.io/docs/reference/using-api/deprecation-policy/) 保护，可用于生产。
- 与 HostPath 的根本区别在**调度器感知卷所属节点**：使用 Local PV 的 Pod 永远被调度回同一节点，HostPath 则可能被挪走导致数据丢失。
- GA 唯一新增的大特性是**支持裸块设备**，由 Kubernetes 自动格式化并挂载文件系统；此前需要人工预先格式化。
- GA 仍**不支持动态供给**，需要用 [sig-storage-local-static-provisioner](https://github.com/kubernetes-sigs/sig-storage-local-static-provisioner) 这个外部静态 provisioner 管理 PV 生命周期。
- 必须配 `volumeBindingMode: WaitForFirstConsumer` 的 StorageClass，否则 PVC 会在 Pod 调度前就被绑定，拓扑感知失效。
- 只适合**应用层自己做复制与备份**的工作负载（分布式数据库、软件定义存储）；Uber 的 M3DB 单实例可跑到 **60 万写/秒**。

## 导读

这篇文章回答的是「Local Persistent Volume 到底解决什么问题、GA 之后能放心用了吗、什么场景不该用」。作者先厘清它与 HostPath 的本质差异——不是「都能挂本地盘」，而是调度器是否知道卷在哪台机器上；然后给出 GA 版本的能力边界（无动态供给、必须 `WaitForFirstConsumer`）和一段可直接照抄的 StatefulSet 示例；后半篇由 Uber 讲 M3DB 的实战：60 万写/秒的性能、盘故障时 Pod 卡在 `ContainerCreating`/`Unknown` 的运维细节、以及为什么本地卷反而是跨 on-prem 与云的可移植抽象。读完你能判断自己的有状态服务该不该上本地卷，以及上了之后要提前准备哪些故障预案。

---

[Local Persistent Volumes](https://kubernetes.io/docs/concepts/storage/volumes/#local) 特性已在 Kubernetes 1.14 中晋升为 GA。它最早在 Kubernetes 1.7 以 alpha 形式引入，随后在 Kubernetes 1.10 [晋升 beta](https://kubernetes.io/blog/2018/04/13/local-persistent-volumes-beta/)。GA 里程碑意味着 Kubernetes 用户可以依赖该特性及其 API 用于生产环境。GA 特性受 Kubernetes [弃用政策](https://kubernetes.io/docs/reference/using-api/deprecation-policy/) 的保护。

## 什么是本地持久卷？

本地持久卷表示直接挂载到单个 Kubernetes Node 上的本地磁盘。

Kubernetes 提供了强大的卷插件系统，让 Kubernetes 工作负载可以用[多种](https://kubernetes.io/docs/concepts/storage/volumes/#types-of-volumes)块存储与文件存储来持久化数据。这些插件大多提供的是远程存储——远程存储系统持久化数据时不依赖于数据来源所在的 Kubernetes 节点。而远程存储通常无法提供本地直挂存储那样稳定的高性能保证。有了 Local Persistent Volume 插件，Kubernetes 工作负载现在可以用应用开发者早已熟悉的同一套卷 API 来消费高性能本地存储。

## 它与 HostPath 卷有何不同？

要更好地理解本地持久卷的价值，把它和 [HostPath 卷](https://kubernetes.io/docs/concepts/storage/volumes/#hostpath)对比一下很有帮助。HostPath 卷把宿主节点文件系统上的一个文件或目录挂载进 Pod；类似地，本地持久卷把一块本地磁盘或分区挂载进 Pod。

最大的区别是：**Kubernetes 调度器知道某个本地持久卷属于哪个节点**。使用 HostPath 卷时，引用了 HostPath 卷的 Pod 可能被调度器挪到另一个节点，结果就是数据丢失。而使用本地持久卷时，Kubernetes 调度器会确保使用该本地持久卷的 Pod 始终被调度到同一个节点上。

HostPath 卷既可以通过 PersistentVolumeClaim（PVC）引用，也可以直接在 Pod 定义里内联引用；而本地持久卷**只能**通过 PVC 引用。这带来了额外的安全收益：PersistentVolume 对象由管理员管理，Pod 因此无法随意访问宿主机上的任意路径。

此外还有两个好处：支持在挂载时格式化块设备，以及通过 fsGroup 设置卷的所有者。

![HostPath 与 Local PV 的差异不在「挂的是本地盘」，而在于调度器是否知道卷绑定在哪台节点，这决定了 Pod 被挪走后数据会不会丢。](/images/posts/kubernetes/275-kubernetes-1.14-local-persistent-volumes-ga/01-hostpath-vs-local-pv.svg)

## GA 带来了哪些新东西？

自 1.10 以来，我们主要专注于提升该特性的稳定性与可伸缩性，使其达到生产可用状态。

唯一一项重大的新特性是：可以指定一个裸块设备，由 Kubernetes 自动格式化并挂载文件系统。这减轻了此前「必须先把设备格式化并挂载好，再交给 Kubernetes」的负担。

## GA 版本的局限

在 GA 阶段，本地持久卷**不支持**[动态卷供给](https://kubernetes.io/docs/concepts/storage/dynamic-provisioning/)。不过有一个[外部控制器](https://github.com/kubernetes-sigs/sig-storage-local-static-provisioner)可以帮助管理节点上各块磁盘的本地 PersistentVolume 生命周期，其中包括创建 PersistentVolume 对象、在应用释放磁盘后清理并复用这些磁盘。

## 如何使用本地持久卷？

工作负载可以用与远程存储后端相同的 PersistentVolumeClaim 接口来申请本地持久卷。这让跨集群、跨云、跨 on-prem 环境替换存储后端变得很容易。

首先应当创建一个 StorageClass，设置 `volumeBindingMode: WaitForFirstConsumer` 以启用[卷拓扑感知调度](https://kubernetes.io/docs/concepts/storage/storage-classes/#volume-binding-mode)。该模式指示 Kubernetes 延迟绑定 PVC，直到使用它的 Pod 被调度为止。

```
kind: StorageClass
apiVersion: storage.k8s.io/v1
metadata:
  name: local-storage
provisioner: kubernetes.io/no-provisioner
volumeBindingMode: WaitForFirstConsumer
```

然后，可以[配置并运行](https://github.com/kubernetes-sigs/sig-storage-local-static-provisioner#user-guide)外部静态 provisioner，为节点上的所有本地磁盘创建 PV。

```
$ kubectl get pv
NAME                CAPACITY   ACCESS MODES   RECLAIM POLICY   STATUS      CLAIM  STORAGECLASS   REASON      AGE
local-pv-27c0f084   368Gi      RWO            Delete           Available          local-storage              8s
local-pv-3796b049   368Gi      RWO            Delete           Available          local-storage              7s
local-pv-3ddecaea   368Gi      RWO            Delete           Available          local-storage              7s
```

之后，工作负载就可以通过创建 PVC 和 Pod，或使用带 volumeClaimTemplates 的 StatefulSet 来使用这些 PV。

```
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: local-test
spec:
  serviceName: "local-service"
  replicas: 3
  selector:
    matchLabels:
      app: local-test
  template:
    metadata:
      labels:
        app: local-test
    spec:
      containers:
      - name: test-container
        image: registry.k8s.io/busybox # 发布后更新（原先使用 k8s.gcr.io/busybox）
        command:
        - "/bin/sh"
        args:
        - "-c"
        - "sleep 100000"
        volumeMounts:
        - name: local-vol
          mountPath: /usr/test-pod
  volumeClaimTemplates:
  - metadata:
      name: local-vol
    spec:
      accessModes: [ "ReadWriteOnce" ]
      storageClassName: "local-storage"
      resources:
        requests:
          storage: 368Gi
```

StatefulSet 启动运行后，PVC 就都绑定成功了：

```
$ kubectl get pvc
NAME                     STATUS   VOLUME              CAPACITY   ACCESS MODES   STORAGECLASS      AGE
local-vol-local-test-0   Bound    local-pv-27c0f084   368Gi      RWO            local-storage     3m45s
local-vol-local-test-1   Bound    local-pv-3ddecaea   368Gi      RWO            local-storage     3m40s
local-vol-local-test-2   Bound    local-pv-3796b049   368Gi      RWO            local-storage     3m36s
```

当磁盘不再需要时，可以删除 PVC。外部静态 provisioner 会清理该磁盘，并让对应的 PV 重新变为可用。

```
$ kubectl patch sts local-test -p '{"spec":{"replicas":2}}'
statefulset.apps/local-test patched

$ kubectl delete pvc local-vol-local-test-2
persistentvolumeclaim "local-vol-local-test-2" deleted

$ kubectl get pv
NAME                CAPACITY   ACCESS MODES   RECLAIM POLICY   STATUS      CLAIM                            STORAGECLASS   REASON      AGE
local-pv-27c0f084   368Gi      RWO            Delete           Bound       default/local-vol-local-test-0   local-storage              11m
local-pv-3796b049   368Gi      RWO            Delete           Available                                    local-storage              7s
local-pv-3ddecaea   368Gi      RWO            Delete           Bound       default/local-vol-local-test-1   local-storage              19m
```

你可以在 Kubernetes 网站上找到该特性的完整[文档](https://kubernetes.io/docs/concepts/storage/volumes/#local)。

> 💡 **译注**：`WaitForFirstConsumer` 是本地卷能用起来的前提，而不是可选优化。默认的 `Immediate` 模式会在创建 PVC 时立刻挑一个 PV 绑定，而那时 Pod 还没调度，于是 PVC 可能绑到 A 节点的盘、Pod 却被调度到 B 节点——绑定关系一旦成立就不可更改，Pod 只能一直 Pending。改成 `WaitForFirstConsumer` 后，绑定推迟到调度决策时发生，调度器可以同时考虑「盘在哪台机器」和「Pod 想去哪台机器」。

## 哪些场景适合使用？

本地持久卷相对远程持久存储的首要好处是性能：与远程存储系统相比，本地磁盘通常提供更高的 IOPS 与吞吐量，以及更低的延迟。

不过，使用本地持久卷时有几项重要限制与注意事项需要考虑：

- 使用本地存储会把你的应用绑定到特定节点，使应用更难调度。使用本地存储的应用应当声明较高的优先级，这样在必要时可以抢占那些不需要本地存储的低优先级 Pod。
- 如果该节点或本地卷发生故障、变得不可访问，那么该 Pod 也就变得不可访问。从这类状况中恢复可能需要人工干预、外部控制器或 operator。
- 大多数远程存储系统实现了同步复制，而大多数本地磁盘方案不提供数据持久性保证。也就是说，磁盘或节点丢失可能导致该磁盘上的全部数据丢失。

基于这些原因，本地持久存储只应考虑用于在应用层做数据复制与备份的工作负载，从而使得即便单块磁盘层面缺少这类保证，应用依然能容忍节点或数据故障与不可用。

合适的工作负载示例包括软件定义存储系统与做了复制的数据库。其他类型的应用应当继续使用高可用、可远程访问、持久性有保证的存储。

## Uber 如何使用本地存储

[M3](https://eng.uber.com/m3/) 是 Uber 自研的指标平台，它大规模试点了本地持久卷，用于评估 Uber 开源的分布式时序数据库 [M3DB](https://m3db.io/)。M3DB 的一个显著特性是能把指标分片成多个分区，按三副本复制，然后把这些副本均匀分散到不同的故障域。

在本地持久卷试点之前，M3DB 只运行在 Uber 自管的环境中。随着时间推移，内部出现了一些需要 M3DB 在依赖更少的环境中运行的使用场景，于是团队开始探索各种方案。作为一个开源项目，我们希望以开源技术栈为社区提供尽可能简单地运行 M3DB 的方式，同时满足 M3DB 对高吞吐、低延迟存储以及自身横向扩容能力的要求。

Kubernetes 的 Local Persistent Volume 接口凭借其高性能、低延迟的保证，很快浮出水面，成为在其之上构建的理想抽象。使用本地持久卷，单个 M3DB 实例可以轻松处理每秒 60 万次写入。对于通常每秒处理数百万指标的集群来说，这留下了充足的峰值余量。

由于 M3DB 本身也能优雅地处理单个节点或卷的丢失，本地持久卷在数据持久性方面的有限保证并不构成问题。如果某个节点故障，M3DB 会找到合适的替代节点，新节点开始从另外两个对等节点流式拉取数据。

得益于 Kubernetes 调度器对卷拓扑的智能处理，M3DB 能够以编程方式把副本均匀分散到所有可用云可用区中的多个本地持久卷上；在 on-prem 集群的情况下，则分散到所有可用的机架上。

## Uber 的运维经验

如前所述，本地持久卷虽然带来很多好处，但在生产环境采用之前也需要仔细规划、仔细权衡各项约束。在思考 M3DB 的本地卷策略时，Uber 有几件事必须考虑。

其中之一是 Kubernetes 集群中节点的硬件配置。例如，每个节点集群会有多少块本地磁盘？它们如何分区？

本地静态 provisioner 提供了一些[指导](https://github.com/kubernetes-sigs/sig-storage-local-static-provisioner/blob/master/docs/best-practices.md)来帮助回答这些问题。最好的做法是能为每个本地卷独占一整块磁盘（用于 IO 隔离）、每个卷独占一个完整分区（用于容量隔离）。在我们的云环境中这比较容易，因为可以自由搭配本地磁盘。但如果在 on-prem 使用本地卷，受可用磁盘数量及其特性的限制，硬件约束可能成为瓶颈。

在最初测试本地卷时，我们希望彻底理解（计划内与计划外的）[中断](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/)会对使用本地存储的 Pod 造成什么影响，因此开始测试一些故障场景。我们发现，当本地卷变得不可用而节点仍然可用时（例如对磁盘进行维护），使用该本地卷的 Pod 会卡在 ContainerCreating 状态，直到它能挂载该卷为止。如果节点变得不可用，例如被从集群中移除或被 [drain](https://kubernetes.io/docs/tasks/administer-cluster/safely-drain-node/)，那么该节点上使用本地卷的 Pod 会卡在 Unknown 或 Pending 状态，具体取决于节点是否被优雅地移除。

要把 Pod 从这些中间状态中恢复，必须删除把 Pod 绑定到其本地卷的 PVC，然后删除 Pod 使其得以重新调度（或者等到节点与磁盘重新可用）。我们在为 M3DB 构建 [operator](https://github.com/m3db/m3db-operator) 时考虑到了这一点：当 Pod 被重新调度时，operator 会相应调整集群拓扑，使新 Pod 能从剩余的两个对等节点优雅地拉取数据。最终我们计划把删除与重新调度的过程完全自动化。

针对 Pod 状态的告警有助于让人注意到卡住的本地卷，而工作负载专属的控制器或 operator 可以自动修复这些问题。由于存在这些约束，最好把带有本地卷的节点排除在自动升级或自动修复之外——事实上，一些云厂商明确把这一点写成了最佳实践。

## on-prem 与云之间的可移植性

本地卷在 Uber 决定用 Kubernetes 构建 M3DB 编排这件事上起了很大作用，部分原因在于它是一种在 on-prem 与云环境中表现一致的存储抽象。远程存储方案在不同云厂商之间特性各不相同，而一些用户可能根本不愿意在自己的数据中心里使用网络存储。另一方面，本地磁盘相对普遍，并且性能特性更可预测。

在云上（那里更容易把 Kubernetes 跑起来）用本地磁盘编排 M3DB，让我们有信心在不做任何修改的情况下，用同一个 operator 在 on-prem 环境里运行 M3DB。在我们继续研究如何在 on-prem 运行 Kubernetes 的过程中，解决掉这样一个重要的悬而未决的问题让人松了一口气。

## 本地持久卷的下一步

正如从 Uber 的 M3DB 所看到的，本地持久卷已经成功用于生产环境。随着本地持久卷的采用持续增长，SIG Storage 仍在持续收集改进该特性的反馈。

最常见的诉求之一，是希望有一个控制器能帮助从故障节点或磁盘中恢复——目前这仍是手工过程（或者必须内建在 operator 里）。SIG Storage 正在研究创建一个通用控制器，供那些恢复流程简单且相似的工作负载使用。

另一个热门诉求是支持使用 lvm 的动态供给。这可以简化磁盘管理并提升磁盘利用率。SIG Storage 正在评估该特性在性能上的取舍，以判断其可行性。

## 参与其中

如果你对该特性有反馈，或有意参与设计与开发，欢迎加入 [Kubernetes Storage Special-Interest-Group](https://github.com/kubernetes/community/blob/master/sig-storage/README.md)（SIG）。我们正在快速成长，始终欢迎新的贡献者。

特别感谢所有帮助该特性走到 GA 的贡献者，包括 Chuqiang Li (lichuqiang)、Dhiraj Hedge (dhirajh)、Ian Chakeres (ianchakeres)、Jan Šafránek (jsafrane)、Michelle Au (msau42)、Saad Ali (saad-ali)、Yecheng Fu (cofyc) 和 Yuquan Ren (nickrenren)。

## 总结

- **一句话结论**：本地卷换性能、不换可靠性保证——它用「Pod 钉死在节点上」的代价，换本地磁盘的低延迟与高 IOPS。
- **选型边界**：只在应用层已经做了多副本复制与备份时使用（M3DB 三副本、软件定义存储）；单副本有状态服务上本地卷等于把可用性押在一块盘上。
- **两个必做配置**：StorageClass 必须是 `volumeBindingMode: WaitForFirstConsumer`；使用本地卷的 Pod 应给高优先级，以便必要时抢占不需要本地盘的 Pod。
- **GA 不等于功能齐全**：没有动态供给（要靠外部静态 provisioner），也没有内置的节点/磁盘故障恢复控制器，这部分目前得靠自己写 operator。
- **容易踩的坑**：盘故障时 Pod 会卡在 `ContainerCreating`，节点被移除或 drain 时卡在 `Unknown`/`Pending`，恢复要先删 PVC 再删 Pod；把带本地盘的节点纳入自动升级/自动修复，几乎必然触发这类卡死。
