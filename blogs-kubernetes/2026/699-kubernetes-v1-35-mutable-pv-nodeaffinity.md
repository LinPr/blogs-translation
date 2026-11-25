# Kubernetes v1.35：可变 PersistentVolume Node Affinity（alpha）

> 原文标题：Kubernetes v1.35: Mutable PersistentVolume Node Affinity (alpha)
> 原文链接：https://kubernetes.io/blog/2026/01/08/kubernetes-v1-35-mutable-pv-nodeaffinity/
> 发布日期：2026-01-08
> 原文作者：Weiwen Hu（Alibaba Cloud）、YuanHui Qiu（Alibaba Cloud）

---

## 核心要点

- PersistentVolume 的 `spec.nodeAffinity` 从 v1.10 起一直是不可变字段，v1.35 把它变成可变（alpha），只需在 APIServer 上开启 `MutablePVNodeAffinity` 特性门控。
- 驱动力是区域盘：存储商已支持把 zonal 盘在线迁移成 regional 盘，但 PV 里还记着旧的 zone 亲和性，调度器仍把 Pod 挡在其他 zone 之外。
- 改 PV 的 node affinity 本身**不会**改变底层卷的可达性——必须先在存储侧完成迁移，再用这个字段把 Kubernetes 的认知同步过去。
- 放宽亲和性安全；收紧亲和性存在竞态窗口：调度器缓存可能还是旧 PV，Pod 会被绑到已经访问不到该卷的节点上，卡在 `ContainerCreating`。
- 缓解方案（kubelet 在挂载前校验 PV node affinity）尚未落地，所以现在用这个功能要自己盯住更新后新建的 Pod。
- 长期方向是把它接进 VolumeAttributesClass：普通用户改 PVC 就能触发存储侧更新，PV 亲和性自动跟着变，无需集群管理员介入。

## 导读

这篇文章回答一个很具体的运维问题：存储侧已经能把卷从单 zone 升级成跨 region，为什么 Kubernetes 还是不让 Pod 调度到别的 zone？原因是 PV 对象上的 node affinity，而这个字段一直是不可改的。v1.35 把它打开成 alpha，等于承认「卷的可达性会变」这一现实。作者说清了两个典型场景、试用的正确顺序（先改存储、再改 PV），以及收紧亲和性时那段无法完全消除的竞态窗口。

---

PersistentVolume 的 [node affinity](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#node-affinity) API 可以追溯到 Kubernetes v1.10。它被广泛用来表达「这块卷并非所有节点都能同等访问」。这个字段过去是不可变的，而在 Kubernetes v1.35（alpha）中它变成了可变。这一改动为更灵活的在线卷管理打开了一扇门。

## 为什么要把 node affinity 变成可变？

这里有个显而易见的问题：为什么是现在？

像 Deployment 这样的无状态工作负载可以随意修改，改动会通过重建每个 Pod 自动铺开；而 PersistentVolume（PV）是有状态的，重建它很容易丢数据。

然而存储提供方在演进，存储需求也在变。最值得注意的是，现在有多家厂商提供 regional 盘，其中一些甚至支持从 zonal 盘在线迁移到 regional 盘而不中断工作负载。这种变化可以通过 [VolumeAttributesClass](https://kubernetes.io/docs/concepts/storage/volume-attributes-classes/) API 表达，该 API 刚在 1.34 毕业为 GA。但即便卷已经迁移到 regional 存储，Kubernetes 仍会因为 PV 对象里记录的 node affinity 而阻止把 Pod 调度到其他 zone。这种情况下，你可能想把 PV 的 node affinity 从：

```
spec:
  nodeAffinity:
    required:
      nodeSelectorTerms:
      - matchExpressions:
        - key: topology.kubernetes.io/zone
          operator: In
          values:
          - us-east1-b
```

改成：

```
spec:
  nodeAffinity:
    required:
      nodeSelectorTerms:
      - matchExpressions:
        - key: topology.kubernetes.io/region
          operator: In
          values:
          - us-east1
```

换个例子：厂商有时会推出新一代磁盘。新盘不一定能挂载到集群里的老节点上。这种可达性同样可以通过 PV node affinity 表达，从而保证 Pod 被调度到正确的节点。但当磁盘升级之后，使用这块盘的新 Pod 仍可能被调度到老节点上。为了阻止这种情况，你可能想把 PV 的 node affinity 从：

```
spec:
  nodeAffinity:
    required:
      nodeSelectorTerms:
      - matchExpressions:
        - key: provider.com/disktype.gen1
          operator: In
          values:
          - available
```

改成：

```
spec:
  nodeAffinity:
    required:
      nodeSelectorTerms:
      - matchExpressions:
        - key: provider.com/disktype.gen2
          operator: In
          values:
          - available
```

所以它现在是可变了，这是迈向更灵活的在线卷管理的第一步。虽然从代码上看只是去掉了 API server 里的一条校验，但要和 Kubernetes 生态良好整合，我们还有很长的路要走。

下图是这块字段在调度链路里的位置：亲和性写在 PV 上，但真正读它做决策的是调度器，kubelet 要等 Pod 绑定之后才按结果挂卷。

{{< figure src="/images/posts/kubernetes/699-kubernetes-v1-35-mutable-pv-nodeaffinity/01-scheduling-path.svg"
    caption="PV node affinity 在调度链路里的位置：调度器据此过滤节点，kubelet 在绑定之后才挂载卷，因此改 PV 与挂载之间存在时间差。" >}}

> 💡 **译注**：为什么这个字段当初要做成不可变？因为它不是卷自身的属性，而是「卷与节点集合的关系」，一旦被调度器缓存并用于决策，改动就会和已绑定的 Pod 产生冲突。Kubernetes 早期宁可让它不可变，让用户重建 PV/PVC，也不愿引入「已调度 Pod 的卷突然访问不到」这种状态。v1.35 之所以敢放开，是因为存储侧先有了在线迁移能力——现实世界已经出现了「卷的可达性变了但 PV 还没变」的窗口，堵不如疏。

## 试用

如果你是一名 Kubernetes 集群管理员，你的存储提供方允许在线更新、你想利用这些更新、而这些更新可能影响卷的可达性，那么这就是为你准备的功能。

注意，只改 PV 的 node affinity 并不会真正改变底层卷的可达性。使用这个功能之前，你必须先在存储提供方那边更新底层卷，并弄清楚更新之后哪些节点能访问这块卷。然后你才能开启该特性，让 PV 的 node affinity 与之保持同步。

目前该特性处于 alpha 阶段，默认关闭，未来可能变化。想试用的话，在 APIServer 上开启 `MutablePVNodeAffinity` 特性门控，之后就可以编辑 PV 的 `spec.nodeAffinity` 字段了。通常只有管理员能编辑 PV，请确认你拥有正确的 RBAC 权限。

### 更新与调度之间的竞态

能影响调度决策的、Pod 之外的因素并不多，PV node affinity 是其中之一。通过放宽 node affinity 让更多节点可以访问这块卷是没有问题的，但当你试图收紧 node affinity 时就会出现竞态：调度器在自己的缓存里究竟看到的是修改前还是修改后的 PV，并不确定，因此存在一个小窗口，调度器可能把 Pod 放到已经无法访问该卷的旧节点上。这种情况下 Pod 会卡在 `ContainerCreating` 状态。

目前正在讨论的一种缓解方案，是让 kubelet 在 PersistentVolume 的 node affinity 被违反时让 Pod 启动失败。这个方案还没有落地。所以如果你现在就想试用，请盯住使用更新后 PV 的那些新 Pod，确认它们被调度到了确实能访问该卷的节点上。如果你在脚本里更新完 PV 就立刻启动新 Pod，可能不会按预期工作。

{{< figure src="/images/posts/kubernetes/699-kubernetes-v1-35-mutable-pv-nodeaffinity/02-race-tighten.svg"
    caption="收紧 nodeAffinity 时的竞态窗口：调度器缓存尚未失效，Pod 会被绑到已经访问不到卷的节点上，最终停在 ContainerCreating。" >}}

## 未来与 CSI（Container Storage Interface）的集成

目前需要集群管理员自己去改 PV 的 node affinity 和存储提供方那边的底层卷。但手工操作既容易出错又耗时。更理想的做法是最终把它与 VolumeAttributesClass 集成起来，这样无特权用户就能通过修改自己的 PersistentVolumeClaim（PVC）来触发存储侧的更新，而 PV node affinity 会在合适的时机自动更新，无需集群管理员介入。

## 欢迎用户和存储驱动开发者反馈

前面说过，这仅仅是第一步。

如果你是 Kubernetes 用户，我们想了解你如何使用（或打算如何使用）PV node affinity。在你的场景里，在线更新它有帮助吗？

如果你是 CSI 驱动开发者，你愿意实现这个特性吗？你希望 API 长什么样？

请通过以下渠道提供反馈：

- Slack 频道 [#sig-storage](https://kubernetes.slack.com/messages/sig-storage)。
- 邮件列表 [kubernetes-sig-storage](https://groups.google.com/a/kubernetes.io/g/sig-storage)。
- KEP issue [Mutable PersistentVolume Node Affinity](https://kep.k8s.io/5381)。

任何与本特性相关的疑问或具体问题，请联系 [SIG Storage 社区](https://github.com/kubernetes/community/tree/master/sig-storage)。

---

## 总结

- **能力边界**：v1.35 只做了一件事——去掉 API server 里对 `spec.nodeAffinity` 的不可变校验。它不感知存储侧发生了什么，也不会替你去迁移卷。
- **正确顺序**：先在存储提供方完成迁移，确认更新后哪些节点能访问卷，再开启 `MutablePVNodeAffinity` 并把 PV 的 node affinity 改到与之一致。反过来做只会让调度器基于错误的前提决策。
- **放宽安全、收紧危险**：放宽亲和性最多让更多节点可以访问卷，不会造成不可用的绑定；收紧则会撞上调度器缓存未失效的窗口，结果就是 Pod 卡在 `ContainerCreating`。
- **当前的兜底只有人**：kubelet 侧那层校验还没实现，所以更新 PV 之后新建的 Pod 必须人工确认落点，尤其在脚本化流程里。
- **演进方向**：接进 VolumeAttributesClass 之后，PVC 的修改就能触发整条链路，用户不需要管理员权限，也不需要手工同步两份状态。
- 一句话概括：这是一个「打开阀门」的 alpha 特性，阀门打开后管道有没有水，还得你自己确认。
