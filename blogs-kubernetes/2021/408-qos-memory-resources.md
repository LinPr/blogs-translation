# 内存资源的服务质量（QoS）

> 原文标题：Quality-of-Service for Memory Resources
> 原文链接：https://kubernetes.io/blog/2021/11/26/qos-memory-resources/
> 发布日期：2021-11-26
> 原文作者：Tim Xu（腾讯云）

---

## 核心要点

- Kubernetes v1.22 引入 alpha 特性 Memory QoS，让 Linux 节点上的 `requests.memory` 第一次真正生效：它被映射为 cgroup v2 的 `memory.min`，由内核保证不被回收。
- 在此之前，cgroup v1 的容器运行时完全忽略内存 requests，内存也无法像 CPU 那样被「压缩」——超限只有 OOM Kill 一条路。
- `limits.memory` 仍映射为 `memory.max`，但新增 `memory.high` 作为节流点：默认取 `limits.memory × 0.8`，只有乘出来的值大于 requests 时才会设置。
- `memory.min` 必须在 node / pod / container 三层逐级设置才生效；祖先目录未配好，子目录的值等于没写。
- 启用门槛：Kubernetes v1.22+、runc v1.0.0-rc93+、containerd 1.4+ / CRI-O 1.20+、内核 4.15+（建议 5.2+），并开启 `MemoryQoS` feature gate；该特性数据面依赖 CRI 的 `Unified` 字段。

## 导读

Kubernetes 早就能为 CPU 做服务质量保证，内存却一直只有「限流或杀死」这两种粗糙手段。v1.22 的 Memory QoS 借 cgroup v2 的新接口把这件事补齐：requests 变成内核不可回收的保留量，limits 之外再加一道节流阀。这篇文章解释了两组接口各自对应 Kubernetes 的哪个字段、为什么必须逐层设置，以及当时（alpha）的启用条件与生态支持进度。如果你关心「为什么我的 Pod 明明声明了 requests 还会被 OOM」，这篇是理解起点。

---

Kubernetes v1.22 于 2021 年 8 月发布，引入了一个新的 alpha 特性，用于改进 Linux 节点实现内存资源 requests 与 limits 的方式。

在之前的版本中，Kubernetes 并不支持内存的服务质量保证。例如，如果你这样设置容器资源：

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

`spec.containers[].resources.requests`（例如 cpu、memory）是为调度而设计的。当你创建 Pod 时，Kubernetes 调度器会为 Pod 选择一个要运行的节点。每个节点对每种资源类型都有一个最大容量：它能提供给 Pod 的 CPU 与内存数量。调度器确保对每种资源类型，已调度容器的资源 requests 之和小于节点容量。

`spec.containers[].resources.limits` 在 kubelet 启动容器时被传递给容器运行时。CPU 被认为是「可压缩（compressible）」资源。如果你的应用开始触到 CPU 限制，Kubernetes 会开始限流（throttle）你的容器，让应用性能可能变差，但它不会被终止。这就是「可压缩」的含义。

在 cgroup v1 中，以及在这个特性之前，容器运行时从不考虑、实际上是忽略了 `spec.containers[].resources.requests["memory"]`。这一点与 CPU 不同——对 CPU，容器运行时同时考虑 requests 与 limits。更进一步说，在 cgroup v1 中内存实际上无法被压缩：既然没有办法对内存使用做限流，容器一旦越过内存限制，就会被内核以 OOM（Out of Memory）kill 终止。

幸运的是，cgroup v2 带来了新的设计与实现，可以对内存实现完整保护。这个新特性依赖 cgroups v2，而当前大多数 Linux 操作系统发行版都已经提供它。有了这个实验性特性，[Pod 与容器的服务质量](/docs/tasks/configure-pod-container/quality-service-pod/) 的覆盖范围就从 CPU 时间扩展到了内存。

## 它是怎么工作的？

Memory QoS 使用 cgroup v2 的内存控制器来为 Kubernetes 保证内存资源。Pod 中容器的内存 requests 与 limits 被用来设置内存控制器提供的特定接口：`memory.min` 与 `memory.high`。当 `memory.min` 被设置为内存 requests 时，这部分内存资源就被保留下来，永远不会被内核回收；Memory QoS 正是以此保证 Kubernetes Pod 的内存可用性。而如果容器设置了内存 limits，就意味着系统需要限制容器的内存使用——Memory QoS 使用 `memory.high` 对接近其内存上限的工作负载进行节流，确保系统不会被瞬时的内存分配压垮。

下图示意三个 cgroup v2 接口分别由哪个 Kubernetes 字段决定：

{{< figure src="/images/posts/kubernetes/408-qos-memory-resources/01-mapping.svg"
    caption="Memory QoS 的映射关系：requests.memory 落到 memory.min，limits.memory 落到 memory.max，并由 limits × 节流系数算出 memory.high。" >}}

> 💡 **译注**：这里的关键差别是「保护」与「限制」来自两个不同方向。`memory.min` 是**下限保护**：它告诉内核「这块内存不许动」，因此当节点内存紧张时，内核会先去回收没有保护的页，而不是把正在跑的容器打掉——这就把 `requests` 从「调度用的小字备注」变成了运行时真正兑现的承诺。`memory.high` 则是**上限缓冲**：它不杀进程，只是让分配变慢、促使应用自己回收，从而避免直接撞上 `memory.max` 触发 OOM Kill。两者一起，才让内存有了类似 CPU shares + throttling 的分层语义。

下表详细说明这两个参数的具体作用，以及它们如何对应到 Kubernetes 的容器资源。

| 文件 | 说明 |
| --- | --- |
| memory.min | `memory.min` 指定该 cgroup 必须始终保留的最小内存量，即永远不会被系统回收的内存。如果该 cgroup 的内存使用达到这个下限却无法继续增长，就会调用系统的 OOM killer。*我们把它映射到容器的内存 request* |
| memory.high | `memory.high` 是内存使用的节流上限，是控制 cgroup 内存用量的主要机制。如果 cgroup 的内存使用超过这里指定的 high 边界，该 cgroup 的进程就会被节流，并承受很强的回收压力。默认值是 `max`，表示没有限制。*我们用一个公式计算 `memory.high`，取决于容器的内存 limit 或节点可分配内存（当容器没有设置内存 limit 时），以及一个节流系数。公式的更多细节请参考 KEP。* |

当容器设置了内存 requests 时，kubelet 会在创建容器期间通过 CRI 的 `Unified` 字段把 `memory.min` 传给后端 CRI 运行时（可能是 containerd、cri-o）。容器级 cgroup 的 `memory.min` 会被设置为：

```
memory.min = pod.spec.containers[i].resources.requests[memory]
```

其中 i 表示一个 Pod 中的第 i 个容器。

由于 `memory.min` 接口要求祖先 cgroup 目录都已设置，Pod 与 node 的 cgroup 目录也需要被正确设置。

Pod 级 cgroup 的 `memory.min`：

```
memory.min = sum(pod.spec.containers[i].resources.requests[memory])
```

其中 i 表示一个 Pod 中的第 i 个容器。

node 级 cgroup 的 `memory.min`：

```
memory.min = sum(pod[i].spec.containers[j].resources.requests[memory])
```

其中 i 表示一个 node 上的第 i 个 Pod，j 表示一个 Pod 中的第 j 个容器。

kubelet 会直接使用 runc 的 libcontainer 库来管理 Pod 级与 node 级 cgroup 的层级结构，而容器级 cgroup 的限制由容器运行时管理。

下图示意这三层 cgroup 的关系：

{{< figure src="/images/posts/kubernetes/408-qos-memory-resources/02-cgroup-hierarchy.svg"
    caption="memory.min 的三层设置：node 级是所有 Pod 所有容器 requests 之和，pod 级是 Pod 内容器之和，容器级是自己的 requests。" >}}

对于内存 limits，除了原有的限制内存使用的方式之外，Memory QoS 还增加了对内存分配进行节流的额外能力。这里引入一个节流系数作为乘数（默认是 0.8）。如果内存 limits 乘以该系数的结果大于内存 requests，kubelet 就会把 `memory.high` 设为该值，并通过 CRI 的 `Unified` 传递。而如果容器没有指定内存 limits，kubelet 就改用节点可分配内存。容器级 cgroup 的 `memory.high` 被设置为：

```
memory.high = (limits.memory 或 node allocatable memory) × 0.8
```

只有当乘出来的结果大于 `requests.memory` 时，kubelet 才会设置这个值；否则该容器就没有节流点。

这有助于在 Pod 内存使用增长时提升稳定性，确保内存在接近上限时就被节流。

## 我该怎么用它？

以下是在你的 Linux 节点上启用 Memory QoS 的前提条件，其中一些与 [Kubernetes 对 cgroup v2 的支持](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2254-cgroup-v2) 有关。

1. Kubernetes v1.22 及以后
2. [runc](https://github.com/opencontainers/runc) v1.0.0-rc93 及以后；[containerd](https://containerd.io/) 1.4 及以后；[cri-o](https://cri-o.io/) 1.20 及以后
3. Linux 内核最低版本：4.15，推荐版本：5.2+
4. 启用了 cgroupv2 的 Linux 镜像，或手动启用 cgroupv2 的 `unified_cgroup_hierarchy`

像 runc 与 crun 这样的 OCI 运行时已经支持 cgroups v2 的 [`Unified`](https://github.com/opencontainers/runtime-spec/blob/master/config-linux.md#unified)，Kubernetes CRI 也做了相应改动来支持传递 [`Unified`](https://github.com/kubernetes/kubernetes/pull/102578)。不过，CRI 运行时本身也需要支持。Alpha 阶段的 Memory QoS 设计为支持 containerd 与 cri-o。相关 PR [Feature: containerd-cri support LinuxContainerResources.Unified #5627](https://github.com/containerd/containerd/pull/5627) 已经合并，将在 containerd 1.6 中发布。CRI-O 的 [implement kube alpha features for 1.22 #5207](https://github.com/cri-o/cri-o/pull/5207) 仍在进行中（WIP）。

满足这些前提条件后，你就可以启用 memory QoS feature gate（参见[通过配置文件设置 kubelet 参数](/docs/tasks/administer-cluster/kubelet-config-file/)）。

> 💡 **译注**：这条链路上有四个环节必须同时到位，缺一环特性就是"启用但不生效"：内核要有 cgroup v2 的 memory controller，runc 要能把 `Unified` 里的键值写进 cgroupfs，CRI 运行时（containerd/CRI-O）要肯转交这份 `Unified` 映射，kubelet 要打开 feature gate。文章特意点出 CRI-O 的 PR 还是 WIP，就是在提醒：当时选 CRI-O 的集群即使开了 gate 也大概率看不到 `memory.min` —— 排查时应该先 `cat /sys/fs/cgroup/.../memory.min`，而不是去查 Pod 的 YAML。

## 想了解更多？

你可以从以下资料找到更多细节：

- [Support Memory QoS with cgroup v2](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2570-memory-qos/#readme)
- [cgroup v2](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2254-cgroup-v2/#readme)

## 如何参与？

你可以通过几种方式联系 SIG Node：

- Slack：[#sig-node](https://kubernetes.slack.com/messages/sig-node)
- [邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)
- [开放的社区 Issue/PR](https://github.com/kubernetes/community/labels/sig%2Fnode)

你也可以直接联系我：

- GitHub / Slack：@xiaoxubeii
- 邮箱：[xiaoxubeii@gmail.com](mailto:xiaoxubeii@gmail.com)

---

## 总结

- **`requests` 从此不只是调度参数**：Memory QoS 把 `requests.memory` 写成 `memory.min`，让它在运行时变成内核承诺不回收的内存，这是「服务质量」四个字真正的落点。
- **内存不可压缩，所以只能靠节流与 OOM 两道闸**：cgroup v1 时代内存超限只有 OOM Kill；v2 的 `memory.high` 提供了一个「先减速、别杀」的缓冲带，默认值取 limits 的 80%。
- **`memory.high` 有一个前置判断**：只有 `limits × 0.8` 大于 requests 才会设置，否则这个容器等于没有节流点——限制与请求贴得很近的容器（典型是 Guaranteed QoS）本就不需要它。
- **三层 cgroup 必须一起写**：`memory.min` 的语义要求祖先目录已配置，kubelet 因此同时写 node / pod / container 三层；这也是为什么排查时看到 node 级 `memory.min` 是总和，而不是某个 Pod 的值。
- **alpha 阶段的坑在生态支持**：containerd 1.6 才正式支持转交 `Unified`，CRI-O 当时还在 WIP，内核要 4.15+、强烈建议 5.2+。特性「能开」和「真生效」之间隔着一整条工具链。
- **一句话概括**：Memory QoS 用 `memory.min` / `memory.high` 两个 cgroup v2 旋钮，把 Kubernetes 的内存 requests / limits 从「纸面声明」变成了内核层面的下限保护与节流缓冲。
