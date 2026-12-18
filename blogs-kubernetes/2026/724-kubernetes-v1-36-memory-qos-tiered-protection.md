# Kubernetes v1.36：Memory QoS 的分层内存保护

> 原文标题：Kubernetes v1.36: Tiered Memory Protection with Memory QoS
> 原文链接：https://kubernetes.io/blog/2026/04/29/kubernetes-v1-36-memory-qos-tiered-protection/
> 发布日期：2026-04-29
> 原文作者：Qi Wang（Red Hat）、Sohan Kunkerkar（Red Hat）

---

## 核心要点

- v1.36 把 Memory QoS 的**限流与预留拆开**：特性门控只负责开启 `memory.high` 限流，预留改由新的 kubelet 字段 `memoryReservationPolicy` 单独控制。
- `memoryReservationPolicy` 有两个取值：`None`（默认，既不写 `memory.min` 也不写 `memory.low`）与 `TieredReservation`（按 QoS 分级保护）。
- 分级规则：**Guaranteed 写 `memory.min`（硬保护，内核任何情况下都不回收）、Burstable 写 `memory.low`（软保护，仅在系统级 OOM 前才可回收）、BestEffort 两者都不写**。
- 这是对 v1.27 行为的关键纠正：旧实现给所有带 request 的容器都写 `memory.min`，一台 8 GiB 节点上 7 GiB 的 Burstable request 会被全部锁死，把内核与系统守护进程挤到没有余量。
- 新增两个 alpha 指标 `kubelet_memory_qos_node_memory_min_bytes` 与 `kubelet_memory_qos_node_memory_low_bytes`，用来判断节点上的硬预留是否正在逼近物理内存。
- 内核低于 5.9 时 `memory.high` 限流可能触发 [内核 livelock](https://lore.kernel.org/all/a4e23b59e9ef499b575ae73a8120ee089b7d3373.1594640214.git.chris@chrisdown.name/)，v1.36 会在启动时检查并打警告，但不阻断。

## 导读

Memory QoS 从 v1.22 就在，但此前只要打开特性门控，所有带内存 request 的容器都会拿到硬预留 `memory.min`，结果是在内存吃紧的节点上把可回收空间压到几乎为零。v1.36 的做法是把「节流」和「预留」分成两个开关：特性门控继续管 `memory.high`，新增的 `memoryReservationPolicy` 才决定要不要写 `memory.min` / `memory.low`，并且按 QoS 类别分级。这篇文章讲清了分级规则、cgroup v2 的父级约束、映射到四个 cgroup 接口的完整表格，以及升级前必须确认的内核版本前提。对节点侧的平台团队来说，这是规划节点密度时必须读懂的一篇。

---

我们代表 SIG Node 很高兴宣布 Kubernetes v1.36 中 Memory QoS 特性（alpha）的更新。Memory QoS 使用 cgroup v2 的 memory controller，给内核提供更好的指导，说明该如何对待容器内存。它最早在 v1.22 引入，v1.27 做过更新。在 Kubernetes v1.36 中，我们引入了：可选的（opt-in）内存预留、按 QoS 类别的分层保护、可观测性指标，以及针对 `memory.high` 的内核版本警告。

> 💡 **译注**：cgroup v2 的 memory controller 有四个关键接口，语义差别很大。`memory.max` 是硬上限，超过就触发 OOM；`memory.high` 是节流阈值，超过就让进程变慢、逼它自己回收，而不是杀进程；`memory.min` 是硬保护，内核在任何情况下都不会回收这块内存；`memory.low` 是软保护，正常压力下不回收，但若替代方案是整个系统 OOM，内核可以突破它。Memory QoS 的价值就在于把 Kubernetes 的 request/limit 语义映射到这四个不同「硬度」的旋钮上，而不是只用 max 一刀切。

## v1.36 的新变化

### 用 `memoryReservationPolicy` 选择是否预留

v1.36 把节流与预留拆开。打开特性门控会开启 `memory.high` 节流（kubelet 依据 `memoryThrottlingFactor` 设置 `memory.high`，默认 0.9），但内存预留现在由另一个独立的 kubelet 配置字段控制：

- **`None`**（默认）：不写 `memory.min` 或 `memory.low`。通过 `memory.high` 的节流仍然有效。
- **`TieredReservation`**：kubelet 按 Pod 的 [QoS 类别](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/)写入分层内存保护：

**Guaranteed** Pod 通过 `memory.min` 获得硬保护。例如一个请求 512 MiB 内存的 Guaranteed Pod 会得到：

```
$ cat /sys/fs/cgroup/kubepods.slice/kubepods-pod6a4f2e3b_1c9d_4a5e_8f7b_2d3e4f5a6b7c.slice/memory.min
536870912
```

内核在任何情况下都不会回收这块内存。如果无法兑现该保证，它会对其他进程调用 OOM killer 来释放页。

**Burstable** Pod 通过 `memory.low` 获得软保护。同样请求 512 MiB 的 Burstable Pod：

```
$ cat /sys/fs/cgroup/kubepods.slice/kubepods-burstable.slice/kubepods-burstable-pod8b3c7d2e_4f5a_6b7c_9d1e_3f4a5b6c7d8e.slice/memory.low
536870912
```

内核在正常压力下会避免回收这块内存，但如果另一种选择是整个系统 OOM，它可能回收其中一部分。

**BestEffort** Pod 既没有 `memory.min` 也没有 `memory.low`。它们的内存完全可回收。

#### 与 v1.27 行为的对比

在更早的版本中，打开 MemoryQoS 特性门控会立刻给每个带内存 request 的容器设置 `memory.min`。`memory.min` 是硬预留，无论内存压力多大，内核都不会回收。

设想一台 8 GiB 内存的节点，上面 Burstable Pod 的 request 合计 7 GiB。在更早的版本中，这 7 GiB 会被锁成 `memory.min`，只给内核、系统守护进程或 BestEffort 工作负载留下很少余量，OOM kill 的风险随之上升。

采用 v1.36 的分层预留后，这些 Burstable request 映射到 `memory.low` 而不是 `memory.min`。正常压力下内核仍保护这块内存，但在极端压力下它可以回收其中一部分，以避免整个系统 OOM。只有 Guaranteed Pod 使用 `memory.min`，硬预留因此保持在较低水平。

有了 v1.36 的 `memoryReservationPolicy`，你可以先开启节流、观察工作负载行为，等确认节点还有足够余量时再选择开启预留。

下图对比两种策略在同一条节点上的效果：

![v1.27 把所有带 request 的容器都钉成 memory.min，8 GiB 节点上 7 GiB 变成不可回收；v1.36 的 TieredReservation 只让 Guaranteed 走 memory.min，Burstable 退为 memory.low，极端压力下内核仍有腾挪空间。](/images/posts/kubernetes/724-kubernetes-v1-36-memory-qos-tiered-protection/01-min-vs-low.svg)

### 可观测性指标

kubelet 的 `/metrics` endpoint 暴露两个 alpha 稳定级别的指标：

| 指标 | 说明 |
| --- | --- |
| `kubelet_memory_qos_node_memory_min_bytes` | 所有 Guaranteed Pod 的 `memory.min` 之和 |
| `kubelet_memory_qos_node_memory_low_bytes` | 所有 Burstable Pod 的 `memory.low` 之和 |

这两个指标对容量规划很有用。如果 `kubelet_memory_qos_node_memory_min_bytes` 正在逼近节点的物理内存，说明硬预留开始紧张了。

```
$ curl -sk https://localhost:10250/metrics | grep memory_qos
# HELP kubelet_memory_qos_node_memory_min_bytes [ALPHA] Total memory.min in bytes for Guaranteed pods
kubelet_memory_qos_node_memory_min_bytes 5.36870912e+08
# HELP kubelet_memory_qos_node_memory_low_bytes [ALPHA] Total memory.low in bytes for Burstable pods
kubelet_memory_qos_node_memory_low_bytes 2.147483648e+09
```

### 内核版本检查

在低于 5.9 的内核上，`memory.high` 节流可能触发[内核 livelock](https://lore.kernel.org/all/a4e23b59e9ef499b575ae73a8120ee089b7d3373.1594640214.git.chris@chrisdown.name/) 问题。该 bug 在内核 5.9 中修复。在 v1.36 中，特性门控开启时，kubelet 会在启动时检查内核版本，若低于 5.9 则记录一条警告。特性仍然继续工作——这是提示性的，不是硬性阻断。

### Kubernetes 如何把 Memory QoS 映射到 cgroup v2

Memory QoS 使用四个 cgroup v2 memory controller 接口：

- **`memory.max`**：硬内存上限——与之前版本一致
- **`memory.min`**：硬内存保护——在 `TieredReservation` 下只对 Guaranteed Pod 设置
- **`memory.low`**：软内存保护——在 `TieredReservation` 下对 Burstable Pod 设置
- **`memory.high`**：内存节流阈值——与之前版本一致

下表展示当配置 `memoryReservationPolicy: TieredReservation` 时，Kubernetes 的容器资源如何映射到 cgroup v2 接口。使用默认的 `memoryReservationPolicy: None` 时，不会设置任何 `memory.min` 或 `memory.low` 值。

| QoS 类别 | memory.min | memory.low | memory.high | memory.max |
| --- | --- | --- | --- | --- |
| **Guaranteed** | 设为 `requests.memory`（硬保护） | 不设置 | 不设置（requests == limits，节流没有意义） | 设为 `limits.memory` |
| **Burstable** | 不设置 | 设为 `requests.memory`（软保护） | 依据带节流因子的公式计算 | 设为 `limits.memory`（若指定） |
| **BestEffort** | 不设置 | 不设置 | 依据节点可分配内存计算 | 不设置 |

### cgroup 层级

cgroup v2 要求父 cgroup 的内存保护至少不小于其所有子 cgroup 之和。kubelet 通过以下方式维持这条约束：把 kubepods 根 cgroup 的 `memory.min` 设为所有 Guaranteed 与 Burstable Pod 内存 request 之和，并把 Burstable QoS cgroup 的 `memory.low` 设为所有 Burstable Pod 内存 request 之和。这样内核才能正确执行每个容器和每个 Pod 的保护值。

kubelet 使用 runc 的 libcontainer 库直接管理 Pod 级和 QoS 类级 cgroup，而容器级 cgroup 由容器运行时（containerd 或 CRI-O）管理。

下图是这棵 cgroup 树的形状：

![父级保护值必须不小于子级之和，所以 kubepods 根节点的 memory.min 是全部 Pod request 的总和，Burstable 分组再把自己的 memory.low 设为该类别 request 之和。](/images/posts/kubernetes/724-kubernetes-v1-36-memory-qos-tiered-protection/02-cgroup-tree.svg)

> 💡 **译注**：这条「父不小于子」的约束常被忽略。假设 Burstable 分组下有两个 Pod 各要 4 GiB，而分组自己的 `memory.low` 只写了 4 GiB，内核会认为分组整体只能保护 4 GiB，两个子 cgroup 的保护就无法同时成立——保护值会被按比例摊薄。所以 kubelet 必须把汇总值写到父级，这不是冗余，而是让分层保护真正生效的前提。

## 我怎么用？

### 前提条件

1. Kubernetes v1.36 或更高版本
2. 使用 cgroup v2 的 Linux。建议内核 5.9 或更高——更早的内核也能工作，但可能遇到 livelock 问题。可以通过 `mount | grep cgroup2` 确认 cgroup v2 已启用。
3. 支持 cgroup v2 的容器运行时（containerd 1.6+、CRI-O 1.22+）

### 配置

要启用带分层保护的 Memory QoS：

```
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
featureGates:
  MemoryQoS: true
memoryReservationPolicy: TieredReservation  # Options: None (default), TieredReservation
memoryThrottlingFactor: 0.9  # Optional: default is 0.9
```

如果你只想要 `memory.high` 节流、不要内存保护，省略 `memoryReservationPolicy` 或把它设为 `None`：

```
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
featureGates:
  MemoryQoS: true
memoryReservationPolicy: None  # This is the default
```

## 在哪里了解更多？

- [KEP-2570: Memory QoS](https://kep.k8s.io/2570)
- [Pod 的 QoS 类别](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/)
- [管理容器的资源](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/)
- [Kubernetes 对 cgroups v2 的支持](https://kubernetes.io/docs/concepts/architecture/cgroups/)
- [Linux 内核 cgroups v2 文档](https://docs.kernel.org/admin-guide/cgroup-v2.html)

## 参与进来

这项特性由 [SIG Node](https://github.com/kubernetes/community/tree/master/sig-node) 推动。如果你有兴趣贡献或有反馈，可以在 [Slack](https://kubernetes.slack.com/messages/sig-node)（#sig-node）、[邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)，或定期的 [SIG Node 会议](https://github.com/kubernetes/community/tree/master/sig-node#meetings)上找到我们。请在 [kubernetes/kubernetes](https://github.com/kubernetes/kubernetes/issues) 提交 bug，在 [kubernetes/enhancements](https://github.com/kubernetes/enhancements/issues/2570) 提交增强提案。

---

## 总结

- **两个开关，两种风险**：特性门控管节流（可恢复的变慢），`memoryReservationPolicy` 管预留（不可回收的内存）。先开节流观察，再考虑开预留，是 v1.36 推荐的升级路径。
- **分级的意义在于「可回收性」**：Guaranteed 的硬预留换来绝对稳定，代价是这部分内存在任何压力下都不能被内核动用；Burstable 一旦从 `memory.min` 退到 `memory.low`，节点在极端压力下就多了一条不 OOM 的出路。
- **`memoryReservationPolicy` 默认 `None`**：升级到 v1.36 不会自动改变节点行为，想拿到分层保护必须显式配置 `TieredReservation`，这一点与 v1.27 的「开门控即生效」相反。
- **必须核对内核版本**：低于 5.9 的内核存在 `memory.high` livelock，kubelet 只打警告不阻断，实际部署前应当自行检查。
- **容量规划看两个字节数指标**：`kubelet_memory_qos_node_memory_min_bytes` 逼近物理内存意味着 Guaranteed 已经把节点锁满，此时再加 Guaranteed Pod 只会更容易触发 OOM。
