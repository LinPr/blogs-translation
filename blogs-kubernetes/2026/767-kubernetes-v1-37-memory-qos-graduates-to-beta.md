# Kubernetes v1.37：Memory QoS 晋升 Beta

> 原文标题：Kubernetes v1.37: Memory QoS Graduates to Beta
> 原文链接：https://kubernetes.io/blog/2026/09/14/kubernetes-v1-37-memory-qos-graduates-to-beta/
> 发布日期：2026-09-14
> 原文作者：Qi Wang (Red Hat), Sohan Kunkerkar (Red Hat)

---

## 核心要点

- Memory QoS 在 Kubernetes v1.37 晋升 Beta 并默认开启，但默认配置不写任何 cgroup 值，**升级本身不会改变现有集群的运行时行为**。
- `memoryThrottlingFactor` 的默认值从 Alpha 时期的 `0.9` 改成 `null`：特性门控默认打开后，不再自动给容器写 `memory.high`。
- 两个开关彼此独立：`memoryThrottlingFactor` 控制 Burstable / BestEffort 容器的 `memory.high` 限流；`memoryReservationPolicy: TieredReservation` 通过 `memory.min` / `memory.low` 提供分层内存预留。
- `memoryReservationPolicy` 是**节点级**策略，无法按 Pod 粒度退出：Guaranteed Pod 一律拿 `memory.min`，Burstable Pod 一律拿 `memory.low`。
- 硬预留覆盖容器 cgroup 记账的一切（含 page cache），一个读大文件的 Pod 可能占住内核本可回收给邻居的内存；这两点由 SIG Node 在 [kubernetes/kubernetes#140246](https://github.com/kubernetes/kubernetes/issues/140246) 跟踪。
- 特性只作用于运行 cgroup v2 的 Linux 节点；关闭门控后 kubelet 会在启动时把残留的 `memory.min` / `memory.low` 复位为 0，容器上过期的 `memory.high` 会在重启、resize 等 reconcile 路径上复位为 `max`。

## 导读

Memory QoS 最早在 v1.22 以 Alpha 形态出现，v1.36 补上分层内存预留，到 v1.37 正式进入 Beta 并默认开启——但「默认开启」在这里并不意味着「默认生效」：没有显式配置时，kubelet 一个 cgroup 值都不会写。同时这一版把 `memoryThrottlingFactor` 的默认值从 `0.9` 改成 `null`，正是为了让升级路径上的行为保持静默。v1.37 究竟改了什么、Beta 晋升对集群运维意味着什么、想启用限流或分层预留时配置该怎么写，都能在下面找到；文章还坦白了一个当前设计的硬边界——内存预留是整节点策略，不能按 Pod 挑。

---

Memory QoS 在 Kubernetes v1.37 晋升 Beta，并且默认开启。在运行 cgroup v2 的 Linux 节点上，该特性利用 memory controller，让内核更清楚地知道该如何对待容器的内存。它最早在 v1.22 作为 Alpha 引入，并在 v1.36 通过分层内存预留（tiered memory reservation）得到扩展。

本文介绍 v1.37 中发生了什么变化、Beta 晋升对集群运维意味着什么，以及如何配置这个特性。

## v1.37 中的变化

### Memory QoS 进入 Beta 并默认开启

`MemoryQoS` 特性门控在 v1.37 进入 Beta。这意味着每个 v1.37 的 `kubelet` 都不需要任何配置改动，门控就是打开的。之所以能安全地默认打开，是因为默认的 `kubelet` 配置既不启用内存限流、也不启用内存预留：除非你显式配置，否则不会往 cgroup 里写任何 `memory.high`、`memory.min` 或 `memory.low`。

具体行为通过 `kubelet` 配置字段来选择：

1. 设置 `memoryThrottlingFactor`（例如 `0.9`），为 Burstable 和 BestEffort 容器启用 `memory.high` 限流。默认值是 `null`，即不限流。
2. 把 `memoryReservationPolicy` 设为 `TieredReservation`，通过 `memory.min` 和 `memory.low` 启用分层内存保护。默认值是 `None`，即不做内存预留。

> 💡 **译注**：三个 cgroup v2 内存旋钮的语义差别是理解这个特性的关键。`memory.high` 是**软上限**：超过它内核不 OOM kill，而是让进程变慢（直接回收 + 限流），适合给 Burstable / BestEffort 加压；`memory.min` 是**硬保护**：只要 cgroup 用量没低于这个值，内核在任何内存压力下都不得从它这里回收；`memory.low` 是**软保护**：有未受保护的 cgroup 可以回收时优先回收它们，实在没有余量时仍然会动 `memory.low` 保护的内存。所以 `TieredReservation` 给 Guaranteed 用的是 `memory.min`、给 Burstable 用的是 `memory.low`，分级正好对应 QoS 类的强弱承诺。

![v1.37 只往这棵树里写三样东西：Guaranteed 的 memory.min、Burstable 的 memory.low 与 memory.high、BestEffort 的 memory.high；两个配置字段都不设时，一个值都不写。](/images/posts/kubernetes/767-kubernetes-v1-37-memory-qos-graduates-to-beta/01-cgroup-knobs.svg)

### `memoryThrottlingFactor` 的默认值改为 null

在更早的 Alpha 版本里，`memoryThrottlingFactor` 默认是 `0.9`，也就是说打开特性门控本身就会让 `kubelet` 给容器设置 `memory.high`。v1.37 的默认值改成 `null`，`kubelet` 只在你配置了值之后才设置 `memory.high`。

做这个改动的原因是：门控现在默认打开，如果 `memory.high` 也自动生效，那些原本跑在无限流环境里的工作负载就会被限流。把默认值设成 `null`，可以保证升级到 v1.37 不会改变既有集群的运行时行为。

如果你的 `kubelet` 配置文件里已经显式写了 `memoryThrottlingFactor`，升级过程中这个值会被保留，限流照旧工作。如果配置文件里没有 `memoryThrottlingFactor`，`kubelet` 就会使用新的 `null` 默认值，不再设置 `memory.high`。这种情况下想继续限流，需要显式补上：

```
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
memoryThrottlingFactor: 0.9
```

## 在 v1.37 中配置 Memory QoS

配置 Memory QoS 的完整说明见 [Memory QoS with cgroup v2](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/#memory-qos-with-cgroup-v2)、[Configuring memory reservation](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/#configuring-memory-reservation) 和 [System requirements](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/#system-requirements)。

### 只启用内存限流

把 `memoryThrottlingFactor` 设成 0 到 1 之间的值。`kubelet` 用这个系数为 Burstable 和 BestEffort 容器计算 `memory.high`。各个 QoS 类的 `memory.high` 具体怎么算，见 [Memory throttling](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/#memory-throttling)。

```
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
memoryThrottlingFactor: 0.9
```

### 同时启用内存限流与分层预留

```
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
memoryThrottlingFactor: 0.9
memoryReservationPolicy: TieredReservation
```

### 只启用分层预留、不做限流

```
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
memoryReservationPolicy: TieredReservation
```

### 完全关闭 Memory QoS

升级后想关掉该特性，把特性门控设为 `false`，并确保 kubelet 配置兼容。如果 `memoryThrottlingFactor` 被设成旧默认值 `0.9` 以外的任何值，或者 `memoryReservationPolicy` 是 `TieredReservation`，`kubelet` 会拒绝该配置——如果你设过这些字段，需要把它们删掉或调整。

```
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
featureGates:
  MemoryQoS: false
```

当特性门控关闭，或 `memoryReservationPolicy` 不是 `TieredReservation` 时，`kubelet` 会在 cgroup v2 节点启动时清理残留的保护值：根 kubepods cgroup 上的 `memory.min=0`、`memory.low=0`，以及 Burstable QoS cgroup 上的 `memory.low=0`。对容器而言，残留的 `memory.high` 会在重启、resize 等 reconcile 路径上被复位为 `max`。

> 💡 **译注**：这段「启动时复位」很重要，因为 cgroup 是内核里的持久对象，不是随配置漂移的声明式资源。上一版 kubelet 写进去的 `memory.min`，在容器重启后仍然挂在同一个 cgroup 路径上；如果关闭特性时不做清理，节点会继续按旧策略保护一批已经没人负责的内存，出现「配置里看不到、但内核里还在生效」的隐性状态。

## 已知限制：内存预留是节点级的

`memoryReservationPolicy` 作用于节点上的每一个 Pod。开启 `TieredReservation` 后，每个 Guaranteed Pod 都会拿到 `memory.min`，每个 Burstable Pod 都会拿到 `memory.low`；没有办法让单个 Pod 选择加入或退出。一台节点如果同时有需要硬预留的工作负载和应当保持可回收的工作负载，就只能给它们统一选一个策略。

硬预留还会覆盖容器 cgroup 记账的一切，包括 page cache，所以一个读取大文件的 Pod 可能把内核原本可以回收、用来服务邻居的内存占住。

SIG Node 在 [kubernetes/kubernetes#140246](https://github.com/kubernetes/kubernetes/issues/140246) 跟踪这两个问题。如果它们影响到了你，那个 issue 是描述你的工作负载最合适的地方。

## 接下来会怎样

Memory QoS 的下一个里程碑是晋升 GA。Beta 用户的反馈会决定在那之前还要做哪些调整。如果遇到问题，请在 [kubernetes/kubernetes](https://github.com/kubernetes/kubernetes/issues) 提 issue。

## 从哪里可以了解更多

- [KEP-2570: Memory QoS](https://www.kubernetes.dev/resources/keps/2570/)
- [Pod Quality of Service Classes](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/)
- [Memory QoS with cgroup v2](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/#memory-qos-with-cgroup-v2)
- [Managing Resources for Containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/)
- [Kubernetes cgroups v2 support](https://kubernetes.io/docs/concepts/architecture/cgroups/)
- [Linux kernel cgroups v2 documentation](https://docs.kernel.org/admin-guide/cgroup-v2.html)

## 参与进来

这个特性由 [SIG Node](https://www.kubernetes.dev/community/community-groups/sigs/node/) 推动。如果你有兴趣贡献或想给反馈，可以通过以下渠道联系：

- Slack: [#sig-node](https://kubernetes.slack.com/messages/sig-node)
- [Mailing list](https://groups.google.com/forum/#!forum/kubernetes-sig-node)
- [SIG Node meetings](https://www.kubernetes.dev/community/community-groups/sigs/node/#meetings)

---

## 总结

- **默认开启 ≠ 默认生效。** v1.37 的 `MemoryQoS` 门控默认打开，但 `memoryThrottlingFactor: null` + `memoryReservationPolicy: None` 意味着一个 cgroup 值都不写；想让特性真正起作用，必须显式配置其中一个开关。
- **升级前先确认配置文件里有没有 `memoryThrottlingFactor`。** 有，限流行为不变；没有，升级后就不再有 `memory.high`——这是 v1.37 唯一一处会让「限流悄悄消失」的路径。
- **限流和预留是两个正交能力。** 只想要抗内存尖刺（避免邻居被拖慢）配 `memoryThrottlingFactor`；想要保住关键 Pod 的内存不被回收配 `TieredReservation`；两者都配也能工作。
- **预留是整节点一家之言。** 混合负载节点无法对部分 Pod 开硬预留、对另一部分保持可回收，只能整节点统一；页缓存也计入硬预留，读大文件的 Pod 会显得「占内存」。
- **仅限 cgroup v2 的 Linux 节点。** 关闭特性时 kubelet 会复位残留的 `memory.min` / `memory.low` / `memory.high`，不需要手工清理 cgroup。
