# Kubernetes v1.36：Pod 级资源的原地垂直扩缩容晋升 Beta

> 原文标题：Kubernetes v1.36: In-Place Vertical Scaling for Pod-Level Resources Graduates to Beta
> 原文链接：https://kubernetes.io/blog/2026/04/30/kubernetes-v1-36-inplace-pod-level-resources-beta/
> 发布日期：2026-04-30
> 原文作者：Narang Dixita Sohanlal（Google）

---

## 核心要点

- Pod 级资源的原地垂直扩缩容在 **v1.36 晋升 Beta**，通过 `InPlacePodLevelResourcesVerticalScaling` 特性门控**默认开启**。
- 可以直接修改运行中 Pod 的聚合资源预算 `.spec.resources`，多数情况下**不需要重启容器**。
- 是否重启由每个容器自己的 `resizePolicy` 决定：`NotRequired` 走动态改 cgroup，`RestartContainer` 则重启容器；**Pod 级 `resizePolicy` 目前尚不支持**。
- 扩容时先放大 Pod 级 cgroup 再放大容器 cgroup，缩容时先压容器 cgroup 再缩 Pod 级 cgroup，避免资源「过冲」。
- 节点接纳结果通过 **Pod Condition** 暴露：`PodResizePending`（含 `Deferred` / `Infeasible`）表示还没被接纳，`PodResizeInProgress` 表示已接纳但 cgroup 尚未改完。
- 前提条件较硬：cgroup v2、支持 `UpdateContainerResources` 的运行时（如 containerd v2.0+ 或 CRI-O）、四个特性门控全开、**仅限 Linux**。

## 导读

v1.34 Pod 级资源进入 Beta、v1.35 原地垂直扩缩容转 GA，v1.36 把这两条线合并：现在可以原地调整整个 Pod 的共享资源池，而不用重建 Pod。这对有 sidecar 的 Pod 尤其有意义——容器没有各自 limits 时，它们的有效边界会自动跟随 Pod 级的新尺寸。文章的实操脉络很清晰：先给出一个共享 2 CPU 池的 Pod，用 `kubectl patch --subresource resize` 翻倍到 4 CPU，再讲 kubelet 的可行性检查、cgroup 更新顺序，以及用 Pod Condition 追踪进度。如果你在评估要不要把 VPA 的推荐值改成原地执行，这篇是前置阅读。

---

在 Pod 级资源于 v1.34 晋升 Beta、原地 Pod 垂直扩缩容于 v1.35 正式可用（GA）之后，Kubernetes 社区很高兴宣布：**Pod 级资源的原地垂直扩缩容已在 v1.36 晋升 Beta！**

该特性现在通过 `InPlacePodLevelResourcesVerticalScaling` 特性门控默认启用。它允许用户更新运行中 Pod 的聚合资源预算（`.spec.resources`），**而且通常不需要重启容器。**

> 💡 **译注**：Pod 级资源与原地扩缩容是两条独立的演进线。前者（`PodLevelResources`）改变的是「资源边界画在 Pod 上还是容器上」——有了它，容器可以不写 limits，共享 Pod 的总额度；后者（`InPlacePodVerticalScaling`）改变的是「改 resources 要不要重建 Pod」。v1.36 的特性是两者的交叉点：既能只改 Pod 的聚合预算，又能在原地生效。这也解释了为什么它需要同时开启多个特性门控，缺一个都不成立。

## 为什么要做 Pod 级原地扩缩容？

Pod 级资源模型通过允许容器共享一个公共资源池，简化了复杂 Pod（例如带 sidecar 的 Pod）的管理。在 v1.36 中，你现在可以动态调整这个聚合边界。

对于那些容器没有单独定义 limits 的 Pod，这尤其有用。这些容器会自动把有效边界调整到新的 Pod 级尺寸，让你在需求高峰时扩容共享池，而不必手工逐个容器重算。

## 资源继承与 `resizePolicy`

当发起一次 Pod 级扩缩容时，kubelet 会把这次变更视为「所有从 Pod 级预算继承 limits 的容器」各自发生了一次 resize 事件。为了判断是否需要重启，kubelet 会查询各个容器内定义的 `resizePolicy`：

- **非打断性更新**：如果容器的 `restartPolicy` 设为 `NotRequired`，kubelet 会尝试通过 Container Runtime Interface（CRI）动态更新 cgroup limits。
- **打断性更新**：如果设为 `RestartContainer`，容器会被重启，以便安全地应用新的聚合边界。

> **注意：** 目前 Pod 级不支持 `resizePolicy`。kubelet 始终以各容器自己的设置为准，来决定更新能否原地应用、还是需要重启。

## 示例：扩容一个共享资源池

在这个场景里，Pod 定义了 2 CPU 的 Pod 级 limit。由于各容器没有自己的 limits，它们共享这个总额度。

### 1. 初始 Pod 声明

```
apiVersion: v1
kind: Pod
metadata:
  name: shared-pool-app
spec:
  resources: # Pod-level limits
    limits:
      cpu: "2"
      memory: "4Gi"
  containers:
  - name: main-app
    image: my-app:v1
    resizePolicy: [{resourceName: "cpu", restartPolicy: "NotRequired"}]
  - name: sidecar
    image: logger:v1
    resizePolicy: [{resourceName: "cpu", restartPolicy: "NotRequired"}]
```

### 2. 执行扩缩容

要把 CPU 容量翻倍到 4 CPU，用 `resize` subresource 打一个 patch：

```
kubectl patch pod shared-pool-app --subresource resize --patch \
  '{"spec":{"resources":{"limits":{"cpu":"4"}}}}'
```

## 节点侧的现实：可行性与安全

打好 resize patch 只是第一步。kubelet 会执行若干检查并遵循特定顺序来保证节点稳定：

### 1. 可行性检查

在接纳一次 resize 之前，kubelet 会检查新的聚合 request 是否落在节点的可分配容量之内。如果节点已经超卖，这次 resize 不会被直接忽略；`PodResizePending` condition 会反映 `Deferred` 或 `Infeasible` 状态，立即反馈这个「信封」为什么没长大。

> 💡 **译注**：`Deferred` 与 `Infeasible` 的区别很关键。`Deferred` 是「现在不行、以后可能行」——比如节点暂时没有空闲 CPU，等别的 Pod 退出后 kubelet 会重试；`Infeasible` 是「这个请求本身就不可能被满足」——比如聚合 request 超过了节点可分配总量，无论等多久都不会成功。运维告警应当只对 `Infeasible` 响应，否则容易被 `Deferred` 的抖动淹没。

### 2. 更新顺序

为防止资源「过冲」，kubelet 按特定顺序协调 cgroup 更新：

- **扩容时**：先扩大 Pod 级 cgroup，腾出「空间」，再扩大各容器 cgroup。
- **缩容时**：先节流各容器 cgroup，然后才收缩聚合的 Pod 级 cgroup。

{{< figure src="/images/posts/kubernetes/725-kubernetes-v1-36-inplace-pod-level-resources-beta/01-resize-order.svg" caption="扩容必须自上而下（先扩 Pod 池再扩容器），缩容必须自下而上（先压容器再缩池）；反过来则会出现「子 cgroup 限额之和 > 父 cgroup 限额」的瞬间，触发限流甚至 OOM。" >}}

## 可观测性：追踪扩缩容状态

随着晋升 Beta，Kubernetes 使用 **Pod Condition** 追踪一次 resize 的生命周期：

- **`PodResizePending`**：spec 已更新，但节点尚未接纳变更（例如受容量限制）。
- **`PodResizeInProgress`**：节点已接纳 resize（`status.allocatedResources`），但变更尚未完全落到 cgroup（`status.resources`）。

```
status:
  allocatedResources:
    cpu: "4"
  resources:
    limits:
      cpu: "4"
  conditions:
  - type: PodResizeInProgress
    status: "True"
```

## 约束与要求

- **仅支持 cgroup v2**：准确执行聚合限额所必需。
- **CRI 支持**：需要容器运行时支持 `UpdateContainerResources` CRI 调用（例如 containerd v2.0+ 或 CRI-O）。
- **特性门控**：需要 `PodLevelResources`、`InPlacePodVerticalScaling`、`InPlacePodLevelResourcesVerticalScaling` 与 `NodeDeclaredFeatures`。
- **仅限 Linux**：目前仅适用于基于 Linux 的节点。

## 下一步

在走向正式可用（GA）的过程中，社区正聚焦于**垂直 Pod 自动扩缩器（VPA）集成**，让 VPA 能够给出 Pod 级资源建议并自动触发原地执行。

## 上手与反馈

我们鼓励你试用该特性并通过 Kubernetes 的标准沟通渠道反馈：

- Slack：[#sig-node](https://kubernetes.slack.com/messages/sig-node)
- [邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)
- [开放的社区 Issue/PR](https://github.com/kubernetes/community/labels/sig%2Fnode)

---

## 总结

- **一句话定位**：v1.36 让「改 Pod 的聚合资源预算」变成在线操作，代价通常只是一次 cgroup 写入而不是容器重启。
- **restartPolicy 决定打断性**：想让扩容完全无损，就得给每个容器把对应资源的 `restartPolicy` 设为 `NotRequired`；写 `RestartContainer` 意味着每次 resize 都会重启容器，业务要有承受力。
- **两个 condition 分工明确**：`PodResizePending` 是节点还没答应（看它的 `Deferred` / `Infeasible` 原因），`PodResizeInProgress` 是已经答应但没落完；`status.allocatedResources` 与 `status.resources` 之间的差就是还没落地的部分。
- **顺序不是实现细节而是安全前提**：扩容先父后子、缩容先子后父，否则子 cgroup 之和会短暂超过父 cgroup，内核要么拒绝写入要么直接 OOM。
- **门槛不低**：cgroup v2 + 支持 `UpdateContainerResources` 的运行时 + 四个特性门控 + Linux，四项缺一不可；在混合运行时或 cgroup v1 节点上，这个特性不会生效。
- 真正的价值要等 VPA 集成落地才完全显现——手动 patch 只是应急手段，自动闭环才是目标形态。
