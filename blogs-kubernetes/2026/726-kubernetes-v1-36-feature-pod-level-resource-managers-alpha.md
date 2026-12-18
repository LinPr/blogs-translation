# Kubernetes v1.36：Pod 级资源管理器（Alpha）

> 原文标题：Kubernetes v1.36: Pod-Level Resource Managers (Alpha)
> 原文链接：https://kubernetes.io/blog/2026/05/01/kubernetes-v1-36-feature-pod-level-resource-managers-alpha/
> 发布日期：2026-05-01
> 原文作者：Kevin Torres Martinez（Google）

---

## 核心要点

- v1.36 引入 **Pod-Level Resource Managers**（Alpha），把 Topology / CPU / Memory Manager 从「严格按容器分配」扩展为「以 Pod 为中心」。
- 解决的核心矛盾：要让主容器拿到 NUMA 对齐的独占资源，过去必须给**每一个**容器（含轻量 sidecar）都分配整数 CPU，既浪费又可能丢失 Guaranteed QoS。
- 支持两种 Topology Manager scope：`pod` 作用域下整个 Pod 做一次 NUMA 对齐，剩余额度组成 **pod shared pool** 给 sidecar 共用；`container` 作用域下只给需要的主容器独占，sidecar 留在节点全局共享池。
- CFS 隔离分两类：独占容器在容器级**关闭** CPU CFS quota，不被调度器节流；pod shared pool 里的容器由 **Pod 级** CFS quota 约束。
- 开启条件：`PodLevelResources` + `PodLevelResourceManagers` 两个特性门控、Topology Manager 策略非 `none`、scope 设为 `pod` 或 `container`、CPU Manager 用 `static`、Memory Manager 用 `Static`。
- 新增三个 kubelet 指标：`resource_manager_allocations_total`、`resource_manager_allocation_errors_total`、`resource_manager_container_assignments`（后者带 `assignment_type`：`node_exclusive` / `pod_exclusive` / `pod_shared`）。

## 导读

对延迟敏感的工作负载来说，NUMA 对齐和独占 CPU 是性能的基本盘；但现代 Pod 几乎都带 sidecar，而 Pod 级资源模型此前只能二选一：要么给所有容器都分独占整数 CPU（sidecar 白占核），要么放弃整个 Pod 的 Guaranteed QoS。v1.36 的 Pod-Level Resource Managers 提供第三条路——**混合分配**。文章用两个真实场景把机制讲透：紧耦合数据库（pod scope，sidecar 共享一个池）与 ML 工作负载（container scope，sidecar 落到节点共享池），并说明了两类容器在 CFS quota 上的不同处置。这是个 Alpha 特性，配置门槛高，但方向值得提前理解。

---

Kubernetes v1.36 以 Alpha 形式引入 [Pod 级资源管理器](https://kubernetes.io/docs/concepts/resource-management/resource-managers/#pod-level-resource-managers)，为性能敏感的工作负载带来更灵活、更强大的资源管理模型。该增强扩展了 kubelet 的 Topology、CPU 和 Memory Manager，使其支持 Pod 级资源声明（`.spec.resources`），把它们从严格按容器分配的模型演进为以 Pod 为中心的模型。

> 💡 **译注**：kubelet 侧的三个管理器分工不同但相互牵制。Topology Manager 是「仲裁者」，收集 CPU 与 Memory Manager 的候选分配方案，判断能否落在同一个 NUMA 节点上；CPU Manager 用 `static` 策略把整数 CPU 从共享池挪进独占池；Memory Manager 同理按 NUMA 节点划分内存。过去这三者都以「容器」为决策单元，因此只要有一个 sidecar 不申请独占资源，整个 Pod 的 Guaranteed 资格就可能失守。Pod 级支持改的是决策单元的粒度。

## 为什么需要 Pod 级资源管理器？

运行诸如机器学习（ML）训练、高频交易应用或低延迟数据库这类性能关键的工作负载时，你常常需要给主应用容器独占、NUMA 对齐的资源，以保证性能可预测。

然而，现代 Kubernetes Pod 很少只包含一个容器。它们经常带有用于日志、监控、服务网格或数据接入的 sidecar 容器。

在本特性之前，这就形成了一个取舍：要为主应用拿到 NUMA 对齐的独占资源，你必须给 Pod 里的**每一个**容器都分配独占的、整数化的 CPU 资源。对轻量 sidecar 来说这可能是浪费。而如果不这么做，你就彻底失去了 Pod 的 Guaranteed QoS 类别，也失去了随之而来的性能收益。

## 认识 Pod 级资源管理器

为资源管理器开启 Pod 级资源支持（通过 `PodLevelResourceManagers` 与 `PodLevelResources` 特性门控），kubelet 就能创建**混合资源分配模型**。这在不牺牲 NUMA 对齐的前提下，为高性能工作负载带来了灵活性与效率。

### 真实场景

以下是一些实际场景，展示该特性可以如何应用——具体取决于所配置的 Topology Manager scope：

#### 1. 紧耦合数据库（Topology Manager 的 pod scope）

设想一个延迟敏感的数据库 Pod，包含主数据库容器、一个本地指标 exporter 以及一个备份 agent sidecar。

当配置为 `pod` Topology Manager scope 时，kubelet 基于整个 Pod 的预算执行一次 NUMA 对齐。数据库容器从该 NUMA 节点获得自己的独占 CPU 与内存切片。Pod 预算中剩余的资源组成一个新的 **pod shared pool**。指标 exporter 与备份 agent 运行在这个 pod shared pool 里。它们彼此共享资源，但与数据库的独占切片以及节点其余部分严格隔离。

这让你可以把辅助容器安全地与主工作负载共置在同一个 NUMA 节点上，而不用为它们浪费专用核。

```
apiVersion: v1
kind: Pod
metadata:
  name: tightly-coupled-database
spec:
  # Pod-level resources establish the overall budget and NUMA alignment size.
  resources:
    requests:
      cpu: "8"
      memory: "16Gi"
    limits:
      cpu: "8"
      memory: "16Gi"
  initContainers:
  - name: metrics-exporter
    image: metrics-exporter:v1
    restartPolicy: Always
  - name: backup-agent
    image: backup-agent:v1
    restartPolicy: Always
  containers:
  - name: database
    image: database:v1
    # This Guaranteed container gets an exclusive 6 CPU slice from the pod's budget.
    # The remaining 2 CPUs and 4Gi memory form the pod shared pool for the sidecars.
    resources:
      requests:
        cpu: "6"
        memory: "12Gi"
      limits:
        cpu: "6"
        memory: "12Gi"
```

![pod scope 下，8 CPU 的 Pod 预算先在单个 NUMA 节点上整体对齐：6 CPU / 12 GiB 划给 database 作独占切片，剩下的 2 CPU / 4 GiB 成为 pod shared pool，由两个 sidecar 共用。](/images/posts/kubernetes/726-kubernetes-v1-36-feature-pod-level-resource-managers-alpha/01-pod-scope.svg)

#### 2. 带基础设施 sidecar 的 ML 工作负载（Topology Manager 的 container scope）

设想一个 Pod 同时运行 GPU 加速的 ML 训练工作负载与一个通用的服务网格 sidecar。

在 `container` Topology Manager scope 下，kubelet 逐个评估每个容器。你可以给 ML 容器独占、NUMA 对齐的 CPU 与内存以获得最高性能。与此同时，服务网格 sidecar 不需要 NUMA 对齐，它可以运行在节点范围的通用共享池里。总体资源消耗仍由 Pod 的整体 limits 安全兜住，但你只把 NUMA 对齐的独占资源分配给真正需要它的那些容器。

```
apiVersion: v1
kind: Pod
metadata:
  name: ml-workload
spec:
  # Pod-level resources establish the overall budget constraint.
  resources:
    requests:
      cpu: "4"
      memory: "8Gi"
    limits:
      cpu: "4"
      memory: "8Gi"
  initContainers:
  - name: service-mesh-sidecar
    image: service-mesh:v1
    restartPolicy: Always
  containers:
  - name: ml-training
    image: ml-training:v1
    # Under the 'container' scope, this Guaranteed container receives exclusive,
    # NUMA-aligned resources, while the sidecar runs in the node's shared pool.
    resources:
      requests:
        cpu: "3"
        memory: "6Gi"
      limits:
        cpu: "3"
        memory: "6Gi"
```

![container scope 下没有 pod shared pool：ml-training 拿 3 CPU / 6 GiB 的独占 NUMA 切片，service-mesh sidecar 直接从节点共享池取资源，整 Pod 仍受 4 CPU / 8 GiB 的聚合上限约束。](/images/posts/kubernetes/726-kubernetes-v1-36-feature-pod-level-resource-managers-alpha/02-container-scope.svg)

### CPU 配额（CFS）与隔离

在一个 Pod 内运行这类混合工作负载时，隔离的执行方式依分配类型而不同：

- **独占容器**：获得独占 CPU 切片的容器，其 CPU CFS quota 在容器级被**关闭**，从而可以在不被 Linux 调度器节流的情况下运行。
- **pod shared pool 中的容器**：落入 pod shared pool 的容器，其 CPU CFS quota 在 **Pod 级**执行，确保它们不会消耗超过 Pod 剩余预算的资源。

![独占容器的 cgroup 不设 cpu.max 配额，靠 cpuset 独占；pod shared pool 的容器则在 Pod 级 cpu.max 下共同受限，超额时一起被节流。](/images/posts/kubernetes/726-kubernetes-v1-36-feature-pod-level-resource-managers-alpha/03-cfs.svg)

> 💡 **译注**：这里用的两个内核机制经常被混淆。**cpuset** 决定「能用哪些核」——独占容器拿到的是具体的一组物理核，别的进程根本不会跑上去，因此不存在被抢的问题；**CFS quota**（`cpu.max`）决定「一段时间内最多用多少 CPU 时间」——是时间维度的限速，超额就被 throttle 到下一个周期。独占容器之所以要关掉 CFS quota，是因为它的 cpuset 已经保证了容量，再加一层配额只会让它在自己的核上被无谓地节流。

## 如何启用 Pod 级资源管理器

使用该特性需要 Kubernetes v1.36 或更新版本。要启用它，你必须用合适的特性门控和策略配置 kubelet：

1. 启用 `PodLevelResources` 与 `PodLevelResourceManagers` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)。
2. 把 [Topology Manager](https://kubernetes.io/docs/tasks/administer-cluster/topology-manager/#topology-manager-policies) 配置为非 `none` 的策略（即 `best-effort`、`restricted` 或 `single-numa-node`）。
3. 通过 [`KubeletConfiguration`](https://kubernetes.io/docs/reference/config-api/kubelet-config.v1beta1/) 中的 `topologyManagerScope` 字段，把 [Topology Manager scope](https://kubernetes.io/docs/tasks/administer-cluster/topology-manager/#topology-manager-scopes) 设为 `pod` 或 `container`。
4. 把 [CPU Manager](https://kubernetes.io/docs/tasks/administer-cluster/cpu-management-policies/) 配置为 `static` 策略。
5. 把 [Memory Manager](https://kubernetes.io/docs/tasks/administer-cluster/memory-manager/) 配置为 `Static` 策略。

## 可观测性

为帮助集群管理员监控和调试这些新的分配模型，特性门控开启后我们引入了若干新的 kubelet 指标：

- `resource_manager_allocations_total`：统计某个管理器执行的独占资源分配总次数。`source` 标签（`"pod"` 或 `"node"`）用来区分分配是从节点级资源池取的，还是从预分配的 Pod 级资源池取的。
- `resource_manager_allocation_errors_total`：统计独占资源分配过程中遇到的错误，按预期的分配 `source`（`"pod"` 或 `"node"`）区分。
- `resource_manager_container_assignments`：跟踪以特定分配类型运行的容器的累计数量。`assignment_type` 标签（`"node_exclusive"`、`"pod_exclusive"`、`"pod_shared"`）让你看清工作负载是如何分布的。

## 当前限制与注意事项

虽然这项特性打开了新的可能性，但在 Alpha 阶段有几点需要留意。关于兼容性、要求和降级步骤的完整细节，请务必阅读官方文档中的[限制与注意事项](https://kubernetes.io/docs/concepts/resource-management/pod-level-resource-managers/#limitations-and-caveats)。

## 上手与反馈

想深入了解该特性的技术细节与配置，请查阅官方概念文档：

- [Pod 级资源管理器](https://kubernetes.io/docs/concepts/resource-management/pod-level-resource-managers/)

想了解 Pod 级资源特性的整体情况以及如何为 Pod 分配资源，参见：

- [为 Pod 分配 CPU 和内存资源](https://kubernetes.io/docs/tasks/configure-pod-container/assign-pod-level-resources/)

在该特性处于 Alpha 阶段时，你的反馈非常宝贵。请通过 Kubernetes 的标准沟通渠道报告问题或分享经验：

- Slack：[#sig-node](https://kubernetes.slack.com/messages/sig-node)
- [邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)
- [开放的社区 Issue/PR](https://github.com/kubernetes/community/labels/sig%2Fnode)

---

## 总结

- **核心收益是「只给需要的容器独占资源」**：sidecar 不必再占用整数核，同时整个 Pod 仍可保持 Guaranteed——这正是旧模型里无法同时满足的两件事。
- **scope 决定 sidecar 去哪儿**：`pod` scope 把剩余额度收进 pod shared pool（与主容器同 NUMA 节点、但不占专用核），`container` scope 把 sidecar 放回节点通用共享池（可能跨 NUMA，但完全不占 pod 预算的独占份额）。
- **两种隔离机制不能混谈**：独占靠 cpuset 划走物理核并关闭 CFS quota，共享靠 Pod 级 `cpu.max` 限额；理解这一点才能解释「为什么独占容器不会被 throttle」。
- **配置门槛是硬性的**：两个特性门控、Topology Manager 策略非 `none`、scope 显式设定、CPU Manager 与 Memory Manager 都用静态策略，任一项缺失都会让分配退化回旧的按容器模型。
- **看 `assignment_type` 判断落地效果**：如果预期是 `pod_exclusive` / `pod_shared` 却出现了大量 `node_exclusive`，说明 scope 或策略配置没生效。
- Alpha 阶段的兼容性与降级路径务必先读官方文档，再考虑上生产。
