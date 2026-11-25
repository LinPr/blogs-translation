# Kubernetes v1.34：Pod 可上报 DRA 资源健康状态

> 原文标题：Kubernetes v1.34: Pods Report DRA Resource Health
> 原文链接：https://kubernetes.io/blog/2025/09/17/kubernetes-v1-34-pods-report-dra-resource-health/
> 发布日期：2025-09-17

---

## 核心要点

- Kubernetes v1.34 引入 alpha 特性 `ResourceHealthStatus`：DRA 驱动可以把设备健康状态直接写进 Pod 的 `.status`，不必再靠外挂监控拼凑。
- 新增 gRPC 服务 `DRAResourceHealth`（API 组 `dra-health/v1alpha1`），其中 `NodeWatchResources` 是服务端流式 RPC，上报 `Healthy` / `Unhealthy` / `Unknown` 三种状态。
- kubelet 的 `DRAPluginManager` 会为每个实现了该服务的驱动建立长连接流，DRA Manager 把更新写进可跨 kubelet 重启存活的 `healthInfoCache`。
- `v1.ContainerStatus` 新增 `allocatedResourcesStatus` 字段，逐个列出分配给该容器的设备及其当前健康状态。
- 使用门槛：必须在 kube-apiserver 与 kubelet 上同时开启 `ResourceHealthStatus` 门控，并使用实现了 `v1alpha1 DRAResourceHealth` 服务的 DRA 驱动。

## 导读

GPU、TPU、FPGA 这类专用硬件跑一跑就坏，坏的时候 Pod 往往表现为莫名其妙的 `CrashLoopBackOff`，排查方向全在应用代码上——这是 AI/ML 负载运维的老问题。v1.34 的这条 alpha 特性把设备健康接进了 Pod 状态：驱动通过 gRPC 流上报健康，kubelet 缓存后写入 `allocatedResourcesStatus`。文章讲清了这条链路上的三个组件、一个可直接照抄的 `kubectl describe` 输出样例，以及社区在 Beta 之前准备补的三件事。

---

AI/ML 以及其他高性能工作负载的兴起，让 GPU、TPU、FPGA 这类专用硬件成为许多 Kubernetes 集群的关键组成部分。然而，正如[此前一篇关于处理带设备 Pod 故障的博客文章](/blog/2025/07/03/navigating-failures-in-pods-with-devices/)所讨论的，当这些硬件出故障时，诊断会非常困难，进而造成可观的停机时间。随着 Kubernetes v1.34 的发布，我们很高兴地宣布一项新的 alpha 特性，它为这些设备的健康状态带来了急需的可见性。

这项工作扩展了 [KEP-4680](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/4680-add-resource-health-to-pod-status) 的功能，该 KEP 最初引入了上报 Device Plugin 所管理设备健康的机制。如今，这项能力被扩展到了 *Dynamic Resource Allocation（DRA）*。该增强由 `ResourceHealthStatus` 特性门控控制，允许 DRA 驱动把设备健康直接上报到 Pod 的 `.status` 字段中，为运维人员和开发者提供关键的信息。

## 为什么要把设备健康暴露在 Pod 状态里？

对于有状态应用或长时间运行的作业，一次设备故障可能造成中断和高昂代价。通过把设备健康暴露在 Pod 的 `.status` 字段中，Kubernetes 为用户和自动化工具提供了一种标准化的方式来快速诊断问题。如果某个 Pod 正在失败，你现在可以检查它的状态，确认是否是不健康的设备导致了问题，从而省下本来要花在调试应用代码上的宝贵时间。

## 它是怎么工作的？

这项特性在 kubelet 与 DRA 驱动之间引入了一条新的、可选的通信通道，它由三个核心组件构成。

### 一个新的 gRPC 健康服务

一个新的 gRPC 服务 `DRAResourceHealth` 定义在 `dra-health/v1alpha1` API 组中。DRA 驱动可以实现该服务，把设备健康更新以流的方式发送给 kubelet。该服务包含一个 `NodeWatchResources` 服务端流式 RPC，用于发送它所管理设备的健康状态（`Healthy`、`Unhealthy` 或 `Unknown`）。

### kubelet 侧集成

kubelet 的 `DRAPluginManager` 会发现哪些驱动实现了健康服务。对每个兼容的驱动，它会启动一条长期存活的 `NodeWatchResources` 流来接收健康更新。随后 DRA Manager 消费这些更新，并把它们存入持久化的 `healthInfoCache`，该缓存可以跨 kubelet 重启存活。

### 填充 Pod 状态

当某个设备的健康状态发生变化时，DRA Manager 会找出所有受此变化影响的 Pod，并触发一次 Pod 状态更新。`v1.ContainerStatus` API 对象中现在新增了 `allocatedResourcesStatus` 字段，kubelet 会用它填入分配给该容器的每个设备的当前健康状态。

下图是这条健康上报链路的全貌：

{{< figure src="/images/posts/kubernetes/674-kubernetes-v1-34-pods-report-dra-resource-health/01-health-flow.svg" caption="DRA 驱动实现 DRAResourceHealth 服务并向 kubelet 推送健康流，DRA Manager 缓存后在设备状态变化时更新 Pod 的 allocatedResourcesStatus。" >}}

## 一个实际例子

如果某个 Pod 处于 `CrashLoopBackOff` 状态，你可以用 `kubectl describe pod <pod-name>` 查看它的状态。如果分配给它的某个设备已经故障，输出中现在会包含 `allocatedResourcesStatus` 字段，明确地指出问题所在：

```
status:
  containerStatuses:
  - name: my-gpu-intensive-container
    # ... other container statuses
    allocatedResourcesStatus:
    - name: "claim:my-gpu-claim"
      resources:
      - resourceID: "example.com/gpu-a1b2-c3d4"
        health: "Unhealthy"
```

这个显式的状态让「问题出在底层硬件而不是应用」变得一目了然。

现在你可以改进失败检测逻辑，针对与该 Pod 关联的不健康设备做出反应——比如把该 Pod 取消调度（de-scheduling）。

## 如何使用这项特性

由于这是 Kubernetes v1.34 中的 alpha 特性，你必须执行以下步骤才能使用它：

1. 在 kube-apiserver 和 kubelet 上启用 `ResourceHealthStatus` 特性门控。
2. 确保你使用的 DRA 驱动实现了 `v1alpha1 DRAResourceHealth` gRPC 服务。

> 💡 **译注**：为什么 `healthInfoCache` 要强调「能跨 kubelet 重启存活」？因为设备健康是外部事实，kubelet 重启后如果缓存清零，那些已经坏掉、但驱动还没来得及重新上报的设备就会短暂显示为正常或未知，Pod 状态随之翻转。把缓存持久化，等于让 kubelet 重启前后对「这块卡是好是坏」的判断保持连续；这也是为什么设计上选择由 kubelet 落盘缓存，而不是每次查询时现问驱动。

## 对 DRA 驱动的建议

如果你正在开发 DRA 驱动，请务必考虑设备故障的检测策略，并确保你的驱动与这项特性集成。这样一来，你的驱动将改善用户体验，并简化硬件问题的可调试性。

## 下一步是什么？

这是更宏大努力的第一步，目标是改进 Kubernetes 处理设备故障的方式。在收集关于这项 alpha 特性的反馈的同时，社区计划在晋级 Beta 之前完成几项关键增强：

- *更详细的健康消息*：为改善排障体验，我们计划在 gRPC API 中增加一个人类可读的 message 字段。这将允许 DRA 驱动为某个健康状态提供具体上下文，比如「GPU 温度超过阈值」或「NVLink 连接断开」。
- *可配置的健康超时*：把设备健康标记为「Unknown」的超时时间目前是硬编码的。我们计划让它可配置，很可能是按驱动配置，以更好地适配不同硬件各异的健康上报特征。
- *改进事后排障（post-mortem）*：我们将解决一个已知限制——健康更新可能不会应用到已经终止的 Pod 上。这项修复将确保设备在故障时刻的健康状态被保留下来，这对排查批处理作业以及其他「跑完即结束」的工作负载至关重要。

这项特性是作为 [KEP-4680](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/4680-add-resource-health-to-pod-status) 的一部分开发的，在我们推进它晋级 Beta 的过程中，社区反馈至关重要。我们在 k8s 的设备故障处理上还有更多改进，欢迎你试用并把体验分享给 SIG Node 社区！

## 总结

- **价值在于「把根因挪到离现象最近的地方」**：设备坏了，`kubectl describe pod` 就能看到 `health: Unhealthy`，而不是从应用日志里反推。
- **链路只有三个角色**：驱动实现 `DRAResourceHealth` 并推流、kubelet 的 `DRAPluginManager` 订阅、DRA Manager 缓存并回写 Pod 状态，职责边界清晰。
- **alpha 的两个前置条件缺一不可**：控制面与节点的 `ResourceHealthStatus` 门控，加上实现了该服务的 DRA 驱动；只开一半不会生效。
- **`allocatedResourcesStatus` 是容器级字段**：健康是按「分配给该容器的设备」给出的，同一个 Pod 内不同容器看到的设备健康可以不同。
- **已知边界要提前接受**：健康消息目前没有细节、超时硬编码、已终止 Pod 拿不到更新——这三项都是 Beta 之前的待办，别把它们当 bug 报。
