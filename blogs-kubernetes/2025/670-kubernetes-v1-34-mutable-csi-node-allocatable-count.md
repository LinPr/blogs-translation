# Kubernetes v1.34：可变的 CSI 节点可分配卷数量晋级 Beta

> 原文标题：Kubernetes v1.34: Mutable CSI Node Allocatable Graduates to Beta
> 原文链接：https://kubernetes.io/blog/2025/09/11/kubernetes-v1-34-mutable-csi-node-allocatable-count/
> 发布日期：2025-09-11

---

## 核心要点

- 让 CSI 驱动动态更新节点可挂载卷数量的能力（[KEP-4876](https://kep.k8s.io/4876)）在 v1.33 以 Alpha 引入，v1.34 晋级 **Beta**。
- 提供两种刷新机制：`CSIDriver.spec.nodeAllocatableUpdatePeriodSeconds` 驱动的周期性刷新，以及挂载失败返回 `ResourceExhausted`（gRPC code 8）触发的即时刷新。
- 周期的最小值为 10 秒，用于平衡准确性与资源开销；Beta 需在 `kube-apiserver` 和 `kubelet` 上启用 `MutableCSINodeAllocatableCount` 特性门控。
- 它修的是"静态上限过期"这个老问题：驱动初始化时上报的挂载上限，会被外部挂载、动态网卡/GPU、多驱动互相挤占等变化打破。
- 即时刷新之后，kubelet 会把受影响 Pod 标记为 Failed，交给控制器重建，避免 Pod 永久卡在 `ContainerCreating`。

## 导读

CSI 驱动在节点启动时上报"这台机器最多能挂多少块卷"，然后这个数字通常就不再变。但现实会变：有人在 Kubernetes 外面手工挂了一块盘、插了张网卡或 GPU、或者另一个驱动先占走了槽位。数字一旦失真，调度器就会把 Pod 放到"看起来有容量"的节点上，然后 attach 失败、Pod 卡在 `ContainerCreating`。这篇短文讲 v1.34 的两个解法——按周期刷新、以及失败时立刻刷新——以及它们各自适合什么场景。它不改变你的卷语义，改的是"调度器看到的信息有多新"。

---

让 CSI 驱动更新节点上可挂载卷数量信息的能力（[KEP-4876](https://kep.k8s.io/4876)），在 Kubernetes v1.33 首次以 Alpha 引入，现已在 Kubernetes v1.34 版本晋级 **Beta**！这是一个重要里程碑：它通过减少"因可挂载卷容量信息过期而导致的失败"，提升了有状态 Pod 调度的准确性。

## 背景

传统上，Kubernetes 的 [CSI driver](https://kubernetes-csi.github.io/docs/introduction.html) 在初始化时上报一个静态的最大卷挂载上限。然而，在节点的生命周期中，实际的挂载容量会因各种原因发生变化，例如：

- 在 Kubernetes 控制之外进行的手工或外部操作，挂载/卸载了卷。
- 动态挂载的网络接口或专用硬件（GPU、NIC 等）占用了可用槽位。
- 多驱动场景：一个 CSI 驱动的操作影响了另一个驱动上报的可用容量。

静态上报会让 Kubernetes 把 Pod 调度到"看起来有容量、实际却没有"的节点上，导致 Pod 卡在 `ContainerCreating` 状态。

## 动态自适应 CSI 卷上限

有了这项新特性，Kubernetes 允许 CSI 驱动在运行时动态调整并上报节点的挂载容量。这确保调度器以及其他依赖该信息的组件，始终拥有最新、最准确的节点容量视图。

### 工作原理

Kubernetes 支持两种机制来更新上报的节点卷上限：

- **周期性更新（Periodic Updates）**：CSI 驱动指定一个间隔，周期性刷新节点的可分配容量。
- **响应式更新（Reactive Updates）**：当卷挂载因资源耗尽（`ResourceExhausted` 错误）而失败时，立即触发一次更新。

{{< figure src="/images/posts/kubernetes/670-kubernetes-v1-34-mutable-csi-node-allocatable-count/01-periodic-update.svg"
    caption="周期性更新链路：CSIDriver 声明间隔，kubelet 按间隔调用 NodeGetInfo，把真实可分配数写回 CSINode 供调度器读取。" >}}

### 启用该特性

要使用这项 beta 特性，必须在以下组件中启用 `MutableCSINodeAllocatableCount` 特性门控：

- `kube-apiserver`
- `kubelet`

### CSI 驱动配置示例

下面是一个把 CSI 驱动配置为每 60 秒执行一次周期性更新的例子：

```
apiVersion: storage.k8s.io/v1
kind: CSIDriver
metadata:
  name: example.csi.k8s.io
spec:
  nodeAllocatableUpdatePeriodSeconds: 60
```

这份配置指示 kubelet 每隔 60 秒调用一次 CSI 驱动的 `NodeGetInfo` 方法，更新节点的可分配卷数量。Kubernetes 强制要求更新间隔最小为 10 秒，以平衡准确性与资源开销。

> 💡 **译注**：为什么这个数字必须"可刷新"？因为挂载上限并不是 Kubernetes 独占的资源账本。节点上可能还有集群外的挂载、由设备插件分配走的插槽、或者另一个 CSI 驱动已经占用的位置；这些变化都不会经过这台节点的 kubelet 记账。调度器唯一的输入就是 CSINode 里那个数字，数字旧了，调度决策就必然错。也正因为如此，"周期刷新"和"失败后立即刷新"要成对出现——前者让信息不至于长期失真，后者保证一旦真撞上墙，纠正发生在秒级而不是等下一个周期。

### 挂载失败时的立即更新

当卷挂载操作因 `ResourceExhausted` 错误（gRPC code `8`）失败时，Kubernetes 会立即更新可分配数量，而不是等下一次周期性更新。随后 kubelet 把受影响的 Pod 标记为 Failed，使其控制器可以重建这些 Pod。这避免了 Pod 永久卡在 `ContainerCreating` 状态。

{{< figure src="/images/posts/kubernetes/670-kubernetes-v1-34-mutable-csi-node-allocatable-count/02-reactive-update.svg"
    caption="响应式更新：attach 报 ResourceExhausted 时立即刷新可分配数，并把卡住的 Pod 标记为 Failed，由控制器重建后重新调度。" >}}

## 开始使用

要在你的 Kubernetes v1.34 集群中启用该特性：

1. 在 `kube-apiserver` 与 `kubelet` 组件上启用特性门控 `MutableCSINodeAllocatableCount`。
2. 通过设置 `nodeAllocatableUpdatePeriodSeconds` 更新你的 CSI 驱动配置。
3. 观察并监控调度准确性与 Pod 放置可靠性的改善。

## 下一步

该特性目前处于 beta，Kubernetes 社区欢迎你的反馈。试用它、分享你的经验，帮助引导它走向 GA 稳定性。

欢迎加入 [Kubernetes Storage Special Interest Group（SIG-Storage）](https://github.com/kubernetes/community/tree/master/sig-storage)的讨论，共同塑造 Kubernetes 存储能力的未来。

## 总结

- **问题本质**：节点可挂载卷上限是会被外部因素改写的物理约束，而 CSI 驱动只在上报一次；静态数字 + 动态现实 = 误调度。
- **两个机制各管一段**：周期性刷新处理"缓慢漂移"（外部挂载、硬件占用），响应式刷新处理"已经撞墙"的瞬间，二者互补，不能只留一个。
- **10 秒下限是权衡**：更频繁的 `NodeGetInfo` 换不来更多准确性，只会增加驱动与 apiserver 的负担。
- **别忘了 Pod 状态这一环**：只刷新数字不会让已经卡住的 Pod 自己走出来，把它们标为 Failed 才能让控制器重建、重新调度。
- **与调度器扩展的区别**：这不是新增调度插件或打分规则，而是修正调度器读取的输入数据；Pod 最终落到哪里，仍由原有调度流程决定。
