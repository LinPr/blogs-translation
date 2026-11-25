# Kubernetes v1.33：可变 CSI 节点可分配卷数量

> 原文标题：Kubernetes v1.33: Mutable CSI Node Allocatable Count
> 原文链接：https://kubernetes.io/blog/2025/05/02/kubernetes-1-33-mutable-csi-node-allocatable-count/
> 发布日期：2025-05-02
> 原文作者：Eddie Torres（Amazon Web Services）

---

## 核心要点

- v1.33 新增 alpha 特性 *mutable CSI node allocatable count*：CSI 驱动可以在运行时更新它上报的「节点最多能挂多少卷」，而不再只在初始化时上报一次静态值。
- 特性门控为 `MutableCSINodeAllocatableCount`，必须在 `kube-apiserver` 与 `kubelet` 两个组件上同时开启。
- 两条更新机制：周期性更新（CSI 驱动在 `CSIDriver` 里通过 `nodeAllocatableUpdatePeriodSeconds` 指定间隔）与响应式更新（卷挂载因资源耗尽失败、即 gRPC 状态码 `ResourceExhausted`（8）时立即刷新）。
- Kubernetes 强制最小更新间隔 10 秒，用于在准确性与资源开销之间取平衡。
- 典型起因：Kubernetes 之外的挂载/卸载、动态接入的网卡或 GPU 占用槽位、以及多驱动互相影响。
- 静态上报的后果是 Pod 被调度到「看起来有容量、实际没有」的节点上，卡在 `ContainerCreating`。

## 导读

有状态应用能否稳定调度，取决于调度器对节点剩余资源的认知是否准确；而卷数量这件事一直是个盲区——CSI 驱动只在上线时报一次数。v1.33 的 alpha 特性让这个数字变成可变的：驱动可以定时刷新，也可以在挂载失败当场纠正。文章交代了两种更新机制的触发条件、特性门控怎么开、以及 `CSIDriver` 里那个间隔字段怎么写。读完你能判断自己的集群是否属于「静态数字不准」的高风险场景。

---

调度有状态应用是否可靠，很大程度上取决于节点资源可用性信息是否准确。

Kubernetes v1.33 引入了一个名为 *mutable CSI node allocatable count* 的 alpha 特性，允许 Container Storage Interface（CSI）驱动动态更新它所上报的「节点最多能处理多少个卷」。这项能力显著提升了 Pod 调度决策的准确性，并减少了因卷容量信息过时导致的调度失败。

## 背景

传统上，Kubernetes 的 CSI 驱动在初始化时会上报一个静态的最大卷挂载上限。然而在节点的生命周期里，实际的挂载容量会因为多种原因发生变化，例如：

- 在 Kubernetes 控制之外，由人工或外部操作进行的卷挂载/卸载。
- 动态接入的网络接口或专用硬件（GPU、网卡等）占用了可用槽位。
- 多驱动场景：某个 CSI 驱动的操作会影响到另一个驱动所上报的可用容量。

静态上报会让 Kubernetes 把 Pod 调度到「看起来有容量、实际没有」的节点上，导致 Pod 卡在 `ContainerCreating` 状态。

## 动态适配 CSI 卷上限

借助新的特性门控 `MutableCSINodeAllocatableCount`，Kubernetes 允许 CSI 驱动在运行时动态调整并上报节点的挂载容量。这保证了调度器持有的是最准确、最新的节点容量视图。

### 工作机制

启用该特性后，Kubernetes 支持两种更新节点卷上限的机制：

- **周期性更新**：CSI 驱动指定一个间隔，定期刷新节点的可分配容量。
- **响应式更新**：当卷挂载因资源耗尽（`ResourceExhausted` 错误）而失败时，立即触发一次更新。

{{< figure src="/images/posts/kubernetes/636-kubernetes-1-33-mutable-csi-node-allocatable-count/01-update-loop.svg" caption="两条纠正路径：定时器按 nodeAllocatableUpdatePeriodSeconds 触发周期性刷新，挂载失败则以 ResourceExhausted 为信号触发即时刷新，最终都会刷新节点上报的可分配卷数量。" >}}

> 💡 **译注**：为什么「挂载失败时顺手纠正一次」比单纯的定时刷新更关键？因为定时刷新有间隔（最小 10 秒），而容量是在挂载那一刻被真实消耗的。如果驱动只在定时器上将数字改小，中间这段时间里调度器仍会继续往这台节点上塞 Pod，形成一串本可避免的 `ContainerCreating`。把失败当作容量信号的副作用是：错误路径上的那次徒劳挂载，恰好成了最实时的探针。

### 启用该特性

要使用这个 alpha 特性，你必须在以下组件上启用 `MutableCSINodeAllocatableCount` 特性门控：

- `kube-apiserver`
- `kubelet`

### CSI 驱动配置示例

下面是一个配置 CSI 驱动、使其每 60 秒执行一次周期性更新的例子：

```
apiVersion: storage.k8s.io/v1
kind: CSIDriver
metadata:
  name: example.csi.k8s.io
spec:
  nodeAllocatableUpdatePeriodSeconds: 60
```

这份配置指示 kubelet 每 60 秒调用一次 CSI 驱动的 `NodeGetInfo` 方法，更新节点的可分配卷数量。Kubernetes 强制要求最小更新间隔为 10 秒，以在准确性与资源开销之间取得平衡。

### 挂载失败时的即时更新

除了周期性更新，Kubernetes 现在还会对挂载失败做出反应。具体来说，如果卷挂载以 `ResourceExhausted` 错误（gRPC 状态码 `8`）失败，就会触发一次即时更新，及时纠正可分配数量。

这种主动纠错避免了反复出现的调度错误，有助于维持集群健康。

## 上手试用

要在你的 Kubernetes v1.33 集群里试验可变 CSI 节点可分配卷数量：

1. 在 `kube-apiserver` 与 `kubelet` 组件上启用特性门控 `MutableCSINodeAllocatableCount`。
2. 通过设置 `nodeAllocatableUpdatePeriodSeconds` 更新你的 CSI 驱动配置。
3. 观察并监控调度准确性与 Pod 放置可靠性的改善。

## 下一步

该特性目前处于 alpha 阶段，Kubernetes 社区欢迎你的反馈。试用它、分享你的经验，帮助引导它走向 beta 与 GA 稳定性。

加入 [Kubernetes Storage Special Interest Group（SIG-Storage）](https://github.com/kubernetes/community/tree/master/sig-storage)的讨论，共同塑造 Kubernetes 存储能力的未来。

## 总结

- 这个特性修正的问题不是「数字算错了」，而是「数字本来就不该是常量」：卷上限取决于节点当下的硬件与外部状态，任何一次性的静态上报都会随时间衰减。
- 周期性更新负责长期漂移（比如外部挂载），响应式更新负责突发消耗（比如同一时刻的多次挂载），两者互补；只开前者会在两个刷新点之间留出错误的调度窗口。
- 10 秒的最小间隔是一条务实的分界线：`NodeGetInfo` 是同步的 gRPC 调用，间隔设得过小会让 kubelet 频繁打断驱动，把「更准」变成「更慢」。
- 这是 alpha 特性，需要在 `kube-apiserver` 和 `kubelet` 两侧同时开门控，并且驱动本身要实现可变上报——三者缺一，`nodeAllocatableUpdatePeriodSeconds` 不会生效。
- 如果你的集群里有多个 CSI 驱动共享同一批设备槽位，或者卷挂载并不完全由 Kubernetes 发起，那么你正是这个特性要解决的场景。
