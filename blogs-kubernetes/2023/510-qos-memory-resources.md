# Kubernetes 1.27：内存资源的服务质量（QoS）（Alpha）

> 原文标题：Kubernetes 1.27: Quality-of-Service for Memory Resources (alpha)
> 原文链接：https://kubernetes.io/blog/2023/05/05/qos-memory-resources/
> 发布日期：2023-05-05
> 原文作者：Dixita Narang (Google)

---

## 核心要点

- Kubernetes v1.27 修正了 Memory QoS（Alpha）中 `memory.high` 的计算公式，此前的公式会在 request 接近 limit 时算出低于 request 的限流线，等于完全不限流。
- 新公式为 `memory.high = floor[(requests.memory + memoryThrottlingFactor × (limits.memory 或节点可分配内存 − requests.memory)) / pageSize] × pageSize`，`memoryThrottlingFactor` 默认 0.9。
- Memory QoS 把 cgroups v2 的三个接口与 Pod spec 对应起来：`memory.max` ← `limits.memory`，`memory.min` ← `requests.memory`，`memory.high` ← 上述公式。
- 1.27 新增按 QoS 类别决定是否限流：`Guaranteed` Pod **不设** `memory.high`，只有 `Burstable` 与 `BestEffort` 会被限流。
- `memory.high` 只在容器级 cgroup 设置，而 `memory.min` 在容器、Pod、节点三级都要设置，由 kubelet 用 libcontainer 维护层级。
- 该特性仍是 Alpha，需要 kubelet 配置里显式设置 `MemoryQoS: true`，且要求节点使用 cgroups v2、CRI 运行时为 containerd 或 CRI-O。

## 导读

内存和 CPU 不一样：CPU 超了会被限流，应用只是变慢；内存超了直接被 OOM Kill，进程原地消失。所以「给容器设了 memory limit」在生产里其实是一把双刃剑——它保证了隔离，却把「超额」这件事的代价从「变慢」变成了「被杀」。cgroups v2 的 `memory.high` 提供了一个中间档位：越过这条线不杀进程，而是施加强制回收与限流压力，让应用有机会自己把内存降下来。Memory QoS 就是把这套机制接进 Kubernetes 的那层胶水，而 1.27 做的是修正公式——让限流线永远落在 request 之上，并且对本来就不超卖的 Guaranteed Pod 干脆关掉限流。读完你会知道三个 cgroup 文件分别对应 spec 里的哪个字段，以及为什么这个特性依然只敢停留在 Alpha。

---

Kubernetes v1.27（2023 年 4 月发布）对 Memory QoS（Alpha）做了改动，以增强 Linux 节点上的内存管理能力。

对 Memory QoS 的支持最初在 Kubernetes v1.22 中加入，之后人们发现了 [`memory.high` 计算公式](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2570-memory-qos#reasons-for-changing-the-formula-of-memoryhigh-calculation-in-alpha-v127)的一些局限。这些局限在 Kubernetes v1.27 中得到解决。

## 背景

Kubernetes 允许你在 Pod spec 中可选地为每个容器声明需要多少资源。最常声明的资源是 CPU 与内存。

例如，一个定义容器资源需求的 Pod manifest 可能长这样：

```
apiVersion: v1
kind: Pod
metadata:
  name: example
spec:
  containers:
  - name: nginx
    resources:
      requests:
        memory: "64Mi"
        cpu: "250m"
      limits:
        memory: "64Mi"
        cpu: "500m"
```

- `spec.containers[].resources.requests`

  当你为 Pod 中的容器指定 resource request 时，[Kubernetes 调度器](https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/#kube-scheduler)会用这个信息决定把 Pod 放到哪个节点。调度器确保对每种资源类型而言，已调度容器的 request 之和小于节点上总的可分配资源。
- `spec.containers[].resources.limits`

  当你为 Pod 中的容器指定 resource limit 时，kubelet 会强制执行这些限制，使运行中的容器不被允许使用超过你所设 limit 的资源。

当 kubelet 作为 Pod 的一部分启动容器时，它会把容器的 CPU 与内存 request、limit 传给容器运行时。容器运行时会同时为容器分配 CPU request 与 CPU limit。只要系统还有空闲 CPU 时间，容器就能保证获得与 request 一样多的 CPU；容器不能使用超过所配置 limit 的 CPU，也就是说，若容器在给定时片内使用的 CPU 超过指定 limit，它会被限流。

在 Memory QoS 特性出现之前，容器运行时只使用内存 limit，而丢弃了内存 `request`（request 过去是、现在也仍然用于影响[调度](https://kubernetes.io/docs/concepts/scheduling-eviction/#scheduling)）。如果容器使用的内存超过所配置的 limit，Linux 的 Out Of Memory（OOM）killer 就会被触发。

我们来对比一下 Linux 上的容器运行时在 cgroups 中通常如何配置内存 request 与 limit——有 Memory QoS 与没有 Memory QoS 两种情况：

- **内存 request**

  内存 request 主要由 kube-scheduler 在（Kubernetes）Pod 调度期间使用。在 cgroups v1 中，没有任何控制项可以指定 cgroup 必须始终保留的最小内存量，因此容器运行时并不使用 Pod spec 中设置的 request 内存值。

  cgroups v2 引入了 `memory.min` 设置，用于指定对于给定 cgroup 内的进程而言，应始终可用的最小内存量。如果一个 cgroup 的内存使用量处于其有效 min 边界之内，那么在任何情况下该 cgroup 的内存都不会被回收。如果内核无法为该 cgroup 内的进程维持至少 `memory.min` 字节的内存，内核就会触发 OOM killer。换句话说，内核要么保证这么多内存可用，要么终止进程（这些进程可能在该 cgroup 之外）以腾出更多内存。Memory QoS 把 `memory.min` 映射到 `spec.containers[].resources.requests.memory`，以保证 Kubernetes Pod 中容器的内存可用性。
- **内存 limit**

  `memory.limit` 指定内存上限，一旦容器尝试分配超过这个上限的内存，Linux 内核就会以 OOM（Out of Memory）kill 终止某个进程。如果被终止的进程是容器内的主进程（或唯一进程），容器就可能退出。

  在 cgroups v1 中，使用 `memory.limit_in_bytes` 接口设置内存使用上限。然而与 CPU 不同，这里无法实施内存限流：容器一旦越过内存上限，就会被 OOM kill。

  在 cgroups v2 中，`memory.max` 类似于 cgroup v1 里的 `memory.limit_in_bytes`。Memory QoS 把 `memory.max` 映射到 `spec.containers[].resources.limits.memory`，用以指定内存使用的硬上限。如果内存消耗超过这一水位，内核就会触发 OOM Killer。

  cgroups v2 还新增了 `memory.high` 配置。Memory QoS 用 `memory.high` 来设置内存使用限流水位。一旦越过 `memory.high`，违规的 cgroup 会被限流，内核会尝试回收内存，从而有可能避免一次 OOM kill。

下图是这三者与 spec 字段的映射关系：

![三个 cgroup 文件构成三道水位：memory.min 是不可回收的保留量，memory.high 是限流线，memory.max 是不可越过的硬上限。](/images/posts/kubernetes/510-qos-memory-resources/01-cgroup-mapping.svg)

## 工作原理

### cgroups v2 内存控制器接口与 Kubernetes 容器资源的映射

Memory QoS 使用 cgroups v2 的内存控制器来保证 Kubernetes 中的内存资源。该特性用到的 cgroup v2 接口有：

- `memory.max`
- `memory.min`
- `memory.high`

#### memory.max 映射到 limits.memory

`memory.max` 映射到 Pod spec 中指定的 `limits.memory`。kubelet 与容器运行时在相应的 cgroup 中配置该上限，内核强制执行它，防止容器使用超过所配置的资源上限。如果容器中的某个进程试图消耗超过指定上限的内存，内核会以 Out of Memory（OOM）错误终止该进程。

#### memory.min 映射到 requests.memory

`memory.min` 映射到 `requests.memory`，其效果是预留出一部分内存资源，内核永不回收这部分。Memory QoS 正是以此保证 Kubernetes Pod 的内存可用性。如果没有可用的、未受保护的可回收内存，就会触发 OOM killer 来腾出更多内存。

#### memory.high 的计算公式

为了提供内存保护，在原有的「限制内存使用」方式之外，Memory QoS 还会对接近内存上限的工作负载进行限流，确保系统不会被内存使用的偶发尖峰淹没。启用 MemoryQoS 特性时，KubeletConfiguration 中有一个新字段 `memoryThrottlingFactor`，默认值为 0.9。`memory.high` 被映射到用 `memoryThrottlingFactor`、`requests.memory`、`limits.memory` 按下述公式算出的限流水位，并将结果向下取整到最近的页大小：

```
memory.high = floor[(requests.memory + memoryThrottlingFactor *
              (limits.memory - requests.memory)) / pageSize] * pageSize
```

#### 注意：

如果容器没有指定内存 limit，公式中的 `limits.memory` 会用节点可分配内存替代。

**小结：**

| 文件 | 说明 |
| --- | --- |
| memory.max | `memory.max` 指定容器允许使用的最大内存上限。如果容器内的进程试图消耗超过所配置上限的内存，内核会以 Out of Memory（OOM）错误终止该进程。*它映射到 Pod manifest 中指定的容器内存 limit。* |
| memory.min | `memory.min` 指定 cgroup 必须始终保留的最小内存量，即系统永不回收的内存。如果没有可用的未受保护可回收内存，就会触发 OOM kill。*它映射到 Pod manifest 中指定的容器内存 request。* |
| memory.high | `memory.high` 指定内存使用限流水位，是控制 cgroup 内存使用的主要机制。如果 cgroup 的内存使用越过此处指定的 high 边界，该 cgroup 内的进程会被限流，并承受沉重的回收压力。*Kubernetes 使用一个公式来计算 `memory.high`，其输入包括容器的内存 request、内存 limit 或节点可分配内存（当容器内存 limit 为空时），以及一个限流因子。公式细节请参考 [KEP](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2570-memory-qos)。* |

#### 注意：

`memory.high` 只在容器级 cgroup 上设置，而 `memory.min` 会在容器、Pod、节点三级 cgroup 上设置。

> 💡 **译注**：为什么 `memory.high` 刻意不在 Pod 级设置？因为 Pod 级 cgroup 是所有容器共享的父节点：一旦在 Pod 级设了限流线，某个容器突增的内存用量就会把整个 Pod 推到 high 之上，于是**同 Pod 里无辜的其他容器**也一并被限流。把限流线限制在容器级，才能保证「谁超卖谁受罚」。反观 `memory.min` 必须在三级都设，是因为内核要求祖先 cgroup 的 `memory.min` 也显式配置，否则子 cgroup 的保留量无法生效——这是个纯机械的约束，不是设计选择。

### cgroups 层级的 `memory.min` 计算

当容器内存 request 被设定后，kubelet 会在创建容器时通过 CRI 的 `Unified` 字段把 `memory.min` 传给后端的 CRI 运行时（例如 containerd 或 CRI-O）。对于 Pod 中的第 i 个容器，容器级 cgroup 中的 `memory.min` 会被设为：

```
memory.min =  pod.spec.containers[i].resources.requests[memory]
```

由于 `memory.min` 接口要求祖先 cgroup 目录都已设置，Pod 级与节点级的 cgroup 目录也需要被正确设置。

对于 Pod 中的第 i 个容器，Pod 级 cgroup 中的 `memory.min` 为：

```
memory.min = \sum_{i=0}^{no. of pods}pod.spec.containers[i].resources.requests[memory]
```

对于节点上第 i 个 Pod 中的第 j 个容器，节点级 cgroup 中的 `memory.min` 为：

```
memory.min = \sum_{i}^{no. of nodes}\sum_{j}^{no. of pods}pod[i].spec.containers[j].resources.requests[memory]
```

kubelet 会直接使用 libcontainer 库（来自 runc 项目）管理 Pod 级与节点级 cgroup 的层级结构，而容器级 cgroup 的限制由容器运行时管理。

### 对 Pod QoS 类别的支持

基于用户对 Kubernetes v1.22 中该 Alpha 特性的反馈，一些用户希望**按 Pod 粒度**选择退出 MemoryQoS，以确保不会出现提前限流。因此，在 Kubernetes v1.27 中，Memory QoS 也支持按 Pod 的 Quality of Service（QoS）类别来设置 `memory.high`。按 QoS 类别，`memory.high` 的处理有以下几种情况：

1. **Guaranteed Pod** 按其 QoS 定义要求 memory request = memory limit，且不存在超卖。因此 MemoryQoS 特性在这些 Pod 上被禁用——不设置 `memory.high`。这确保了 Guaranteed Pod 可以在其设定的 limit 之内充分使用内存 request，不会撞上限流。
2. **Burstable Pod** 按其 QoS 定义要求 Pod 中至少有一个容器设置了 CPU 或内存的 request 或 limit。

   - 当 `requests.memory` 与 `limits.memory` 都已设置时，公式按原样使用：

     ```
     memory.high = floor[(requests.memory + memoryThrottlingFactor *
                   (limits.memory - requests.memory)) / pageSize] * pageSize
     ```

   - 当 `requests.memory` 已设置而 `limits.memory` 未设置时，公式中的 `limits.memory` 用节点可分配内存替代：

     ```
     memory.high = floor[(requests.memory + memoryThrottlingFactor *
                   (node allocatable memory - requests.memory)) / pageSize] * pageSize
     ```

3. **BestEffort** 按其 QoS 定义不要求任何内存或 CPU 的 limit 或 request。这种情况下，Kubernetes 令 `requests.memory = 0`，并在公式中用节点可分配内存替代 `limits.memory`：

   ```
   memory.high = floor[(memoryThrottlingFactor * node allocatable memory) / pageSize] * pageSize
   ```


下图把「按 QoS 类别决定是否限流」的分支画了出来：

![Guaranteed 是唯一被豁免的类别——既然 requests 等于 limits，限流线必然落在 limit 之下，设了只会带来无意义的提前限流。](/images/posts/kubernetes/510-qos-memory-resources/02-qos-class-decision.svg)

**小结**：只有 `Burstable` 与 `BestEffort` 这两类 QoS 的 Pod 会设置 `memory.high`。Guaranteed QoS 的 Pod 不设置 `memory.high`，因为它们的内存是有保证的。

## 怎么用

在你的 Linux 节点上启用 Memory QoS 特性，前置条件是：

1. 确认与 [Kubernetes 对 cgroups v2 的支持](https://kubernetes.io/docs/concepts/architecture/cgroups/)相关的[要求](https://kubernetes.io/docs/concepts/architecture/cgroups/#requirements)已满足。
2. 确保 CRI 运行时支持 Memory QoS。截至本文写作时，只有 containerd 与 CRI-O 提供了与 Memory QoS（Alpha）兼容的支持。相关实现见以下 PR：
   - Containerd：[Feature: containerd-cri support LinuxContainerResources.Unified #5627](https://github.com/containerd/containerd/pull/5627)。
   - CRI-O：[implement kube alpha features for 1.22 #5207](https://github.com/cri-o/cri-o/pull/5207)。

Memory QoS 在 Kubernetes v1.27 中仍是 Alpha 特性。你可以在 kubelet 配置文件中设置 `MemoryQoS=true` 来启用它：

```
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
featureGates:
  MemoryQoS: true
```

## 如何参与

衷心感谢所有参与该特性设计、实现与评审的贡献者：

- Dixita Narang ([ndixita](https://github.com/ndixita))
- Tim Xu ([xiaoxubeii](https://github.com/xiaoxubeii))
- Paco Xu ([pacoxu](https://github.com/pacoxu))
- David Porter([bobbypage](https://github.com/bobbypage))
- Mrunal Patel([mrunalp](https://github.com/mrunalp))

对于有兴趣参与 Memory QoS 特性后续讨论的人，可以通过多种方式联系 SIG Node：

- Slack：[#sig-node](https://kubernetes.slack.com/messages/sig-node)
- [邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)
- [Open Community Issues/PRs](https://github.com/kubernetes/community/labels/sig%2Fnode)

---

## 总结

- **公式修的是「下限」**：v1.22 的 `memory.high = factor × limit` 在 request 接近 limit 时会低于 request，触发不了任何限流；1.27 改为从 request 起算、按比例向 limit 插值，保证 high ≥ request。
- **三道水位各有分工**：`memory.min` 保命（不可回收），`memory.high` 施压（限流 + 回收），`memory.max` 兜底（OOM）。
- **Guaranteed 被豁免是有道理的**：request = limit 时不超卖，限流线只会落在 limit 之下造成提前限流，收益为负。
- **`memory.high` 只在容器级**：Pod 级设置会让一个容器的尖峰连累同 Pod 的其他容器。
- **启用条件不算低**：cgroups v2 + containerd/CRI-O + kubelet 显式 `MemoryQoS: true`，三者缺一不可，这也是它仍为 Alpha 的现实原因。
- **调 `memoryThrottlingFactor` 要谨慎**：把它调低会让 `memory.high` 更靠近 request，等于更早开始限流；默认 0.9 是为了避免这种「早早踩刹车」的行为。