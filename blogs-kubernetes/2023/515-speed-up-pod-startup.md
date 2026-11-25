# Kubernetes 1.27：加速 Pod 启动的若干更新

> 原文标题：Kubernetes 1.27: updates on speeding up Pod startup
> 原文链接：https://kubernetes.io/blog/2023/05/15/speed-up-pod-startup/
> 发布日期：2023-05-15
> 原文作者：Paco Xu (DaoCloud), Sergey Kanzhelev (Google), Ruiwen Zhao (Google)

---

## 核心要点

- v1.27 把 kubelet 的默认 API 配额从 `kubeAPIQPS=5`／`kubeAPIBurst=10` 提升到 **50／100**，直接缓解多 Pod 同时启动时的 apiserver 请求排队。
- 关闭 `serializeImagePulls` 后镜像可并发拉取，新增的 `maxParallelImagePulls` 在节点级设并发上限（KEP-3673），避免并发拉取把节点打满。
- Evented PLEG（KEP-3386）在 v1.27 进入 Beta 但**默认仍关闭**，改用事件驱动替代轮询来感知容器状态变化。
- `memoryThrottlingFactor` 默认值从 0.8 上调到 0.9，降低 MemoryQoS 对大内存分配型 Pod 启动速度的影响。
- SELinux Relabeling with Mount Options（KEP-1710）进入 Beta，用挂载选项携带标签替代递归 relabel 卷内每个文件。
- v1.26 起新增 `pod_start_sli_duration_seconds` 直方图指标，把启动延迟拆成可直接做 SLI/SLO 的观测项。

## 导读

大集群里「Pod 起得慢」几乎总会被归到调度或控制器身上，但真正拖时间的往往是 kubelet 侧的若干次等待：等 apiserver 的配额、等前一个镜像拉完、等卷被递归 relabel、等内存回收让路。这篇文章不做全景综述，而是把 kubelet 这一段的耗时逐项拆开，说明 v1.27 在每一段上改了什么默认值、加了什么开关。读完你能判断自己集群的瓶颈落在哪一段，以及哪些改动可以直接调默认值拿到收益、哪些需要显式打开特性门。文中还给出一条实测建议：节点上 Pod 数超过 50 时，把 `kubeAPIQPS`/`kubeAPIBurst` 手动抬到 20/40 往往能消掉 `volume mount timeout`。

---

在大集群的节点上，怎样才能加快 Pod 启动？这是集群管理员经常面对的问题。

本文聚焦于从 kubelet 侧加速 Pod 启动的手段。它不涉及 controller-manager 通过 kube-apiserver 创建 Pod 所花的时间，也不包含 Pod 的调度时间，或在其上执行的 webhook 时间。

这里列出的是从 kubelet 视角值得考虑的一些重要因素，但并非穷尽清单。随着 Kubernetes v1.27 发布，本文重点介绍 v1.27 中那些有助于加速 Pod 启动的显著变化。

下图把 kubelet 这一段的启动链路拆成五段，右侧对应各段在 v1.27 里的可调整项：

{{< figure src="/images/posts/kubernetes/515-speed-up-pod-startup/01-startup-chain.svg"
    caption="kubelet 侧的 Pod 启动被拆成五段：同步状态与依赖对象、拉镜像、挂卷、启动期内存回收、感知生命周期事件。v1.27 的改动分散在这五段上，改的都是「等」和「轮询」，不是调度本身。" >}}

## 并行拉取容器镜像

拉取镜像总是要花时间，更糟的是默认情况下镜像是串行拉取的。换句话说，kubelet 同一时刻只向 image service 发送一个镜像拉取请求，其他拉取请求必须等正在处理的这个完成。

要启用并行镜像拉取，在 kubelet 配置中把 `serializeImagePulls` 字段设为 false。当 `serializeImagePulls` 被禁用后，镜像拉取请求会立即发送给 image service，多个镜像可以并发拉取。

下图展示关闭串行开关之后，`maxParallelImagePulls` 如何充当并发闸门：

{{< figure src="/images/posts/kubernetes/515-speed-up-pod-startup/02-parallel-pulls.svg"
    caption="以 n=3 为例：前三个 pull 并发进行，第四个及之后的请求阻塞等待槽位，既不失败也不丢弃。限流只改变排队位置，因此前提是运行时的 image service 本身扛得住并发。" >}}

### 限制并行拉取数量，避免节点被拉镜像压垮

我们在 kubelet 中引入了一个新特性，在节点级别限制并行镜像拉取的数量。这个上限约束了同一时刻可以拉取的最大镜像数。如果某个拉取请求超出了这个上限，它会被阻塞，直到某个正在进行的拉取完成。在启用这个特性之前，请先确认容器运行时的 image service 能够有效处理并行镜像拉取。

要限制同时进行的镜像拉取数量，可以在 kubelet 中配置 `maxParallelImagePulls` 字段。把 `maxParallelImagePulls` 设为 *n*，就只有 *n* 个镜像会被并发拉取，超出这个数量的拉取请求会等待，直到至少有一个进行中的拉取完成。

更多细节见对应的 KEP：[Kubelet limit of Parallel Image Pulls](https://kep.k8s.io/3673)（KEP-3673）。

## 上调 kubelet 的默认 API QPS 上限

要在节点上存在多个 Pod 的场景下改善 Pod 启动，尤其是突发的扩容场景，kubelet 需要同步 Pod 状态，并准备 configmap、secret 或 volume。这需要相当大的带宽去访问 kube-apiserver。

在 v1.27 之前的版本中，默认的 `kubeAPIQPS` 是 5，`kubeAPIBurst` 是 10。而 v1.27 的 kubelet 把这两个默认值分别提高到 50 和 100，以便在 Pod 启动期间获得更好的性能。值得注意的是，这并不是我们提高 kubelet API QPS 上限的唯一原因。

1. 它现在有被严重限流的可能（默认 QPS = 5）
2. 在大集群里，这类客户端数量众多，本来就会产生可观的负载
3. 它们有专属的 PriorityLevel 和 FlowSchema，我们可以很容易地控制

以前，我们经常在 Pod 数超过 50 的节点上、于 Pod 启动期间遇到 kubelet 报 `volume mount timeout`。我们建议集群运维人员把 `kubeAPIQPS` 提到 20、`kubeAPIBurst` 提到 40，尤其是在使用裸金属节点时。

> 💡 **译注**：为什么把 QPS 从 5 抬到 50 不算「给 apiserver 加负载」？因为 kubelet 的请求走的是专门的 PriorityLevel 与 FlowSchema——API 优先级与公平性（APF）机制会给它一个独立配额。原先的 5 QPS 是客户端自我设限，节点上的 Pod 一多，kubelet 想同步状态却只能排在自设的队尾，于是表现为卷挂载超时这种看起来毫不相关的错误。抬高的只是客户端侧的闸门，服务端仍有 APF 兜底。

更多细节见 KEP <https://kep.k8s.io/1040> 以及 pull request [#116121](https://github.com/kubernetes/kubernetes/pull/116121)。

## 事件驱动的容器状态更新

`Evented PLEG`（PLEG 是 "Pod Lifecycle Event Generator" 的缩写）在 v1.27 中进入 Beta。Kubernetes 为 kubelet 提供了两种方式来检测 Pod 生命周期事件，例如容器中最后一个进程退出。

在 Kubernetes v1.27 中，*基于事件*的机制已晋级到 Beta，但仍默认关闭。如果你显式切换到事件驱动的生命周期变化检测，kubelet 启动 Pod 的速度会快于依赖轮询的默认方式。默认机制——轮询生命周期变化——会带来明显的额外开销；它影响 kubelet 并行处理不同任务的能力，并导致性能与可靠性问题。基于这些原因，我们建议把节点切换为使用事件驱动的 Pod 生命周期变化检测。

更多细节见 KEP <https://kep.k8s.io/3386> 以及[从轮询切换到基于 CRI 事件更新容器状态](/docs/tasks/administer-cluster/switch-to-evented-pleg/)。

## 必要时上调 Pod 的资源限制

启动期间，某些 Pod 可能消耗相当多的 CPU 或内存。如果 CPU 限制过低，这会显著拖慢 Pod 的启动过程。为了改善内存管理，Kubernetes v1.22 给 kubelet 引入了一个名为 MemoryQoS 的特性门。该特性让 kubelet 能够在 cgroup v2 环境下，在容器、Pod 和 QoS 三个层级设置内存 QoS，从而在运行时更好地保护并保证内存质量。尽管它有好处，但如果 Pod 启动时消耗大量内存，启用这个特性门有可能影响 Pod 的启动速度。

kubelet 配置现在包含 `memoryThrottlingFactor`。这个系数会乘以内存限制或节点可分配内存，用来设置 cgroupv2 的 `memory.high` 值，以实施 MemoryQoS。调低这个系数会为容器 cgroup 设置更低的上限，从而增加回收压力；调高这个系数则会减少回收压力。默认值最初是 0.8，在 Kubernetes v1.27 中将改为 0.9。这个参数调整可以降低该特性对 Pod 启动速度的潜在影响。

> 💡 **译注**：这里的因果容易被读反——`memory.high` 是「软上限」，超过它内核会先做回收而不是直接 OOM kill。启动期的 Pod 恰恰是内存分配最猛的阶段，如果 `memory.high` 压得太低，进程就会在分配内存时被反复拉去做同步回收，表现为启动慢而不是启动失败。把系数从 0.8 抬到 0.9 就是把这条软上限往上挪一格，用更少的回收压力换更快的启动。

更多细节见 KEP <https://kep.k8s.io/2570>。

## 还有什么？

在 Kubernetes v1.26 中，新增了一个直方图指标 `pod_start_sli_duration_seconds`，用于 Pod 启动延迟的 SLI/SLO 细节。此外，kubelet 日志现在会显示更多与 Pod 启动相关的时间戳信息，如下所示：

> Dec 30 15:33:13.375379 e2e-022435249c-674b9-minion-group-gdj4 kubelet[8362]: I1230 15:33:13.375359 8362 pod\_startup\_latency\_tracker.go:102] "Observed pod startup duration" pod="kube-system/konnectivity-agent-gnc9k" podStartSLOduration=-9.223372029479458e+09 pod.CreationTimestamp="2022-12-30 15:33:06 +0000 UTC" firstStartedPulling="2022-12-30 15:33:09.258791695 +0000 UTC m=+13.029631711" lastFinishedPulling="0001-01-01 00:00:00 +0000 UTC" observedRunningTime="2022-12-30 15:33:13.375009262 +0000 UTC m=+17.145849275" watchObservedRunningTime="2022-12-30 15:33:13.375317944 +0000 UTC m=+17.146157970"

SELinux Relabeling with Mount Options 特性在 v1.27 中进入 Beta。该特性通过使用正确的 SELinux 标签挂载卷，而不是递归地修改卷上的每一个文件，来加速容器启动。更多细节见 KEP <https://kep.k8s.io/1710>。

要定位 Pod 启动慢的原因，分析指标和日志会有帮助。其他可能影响 Pod 启动的因素还包括容器运行时、磁盘速度，以及节点上的 CPU 与内存资源。

SIG Node 负责保证 Pod 启动时间尽可能短，而处理大集群中的问题也属于 SIG Scalability 的职责范围。

---

## 总结

- **v1.27 的改动集中在「等」上**：等配额、等前一个镜像、等 relabel、等内存回收、等下一轮轮询。逐项拆开之后，每一段都有对应的旋钮，而不是只有一句「Pod 起得慢」。
- **默认值改动是免费的，特性门需要显式打开**：`kubeAPIQPS`／`kubeAPIBurst` 与 `memoryThrottlingFactor` 是默认值调整，升级即生效；Evented PLEG 与 `maxParallelImagePulls` 需要主动配置，前者默认仍然关闭。
- **并行拉镜像要先看运行时**：`serializeImagePulls=false` 只是解除 kubelet 侧的串行限制，真正的并发能力由 image service 决定；没有 `maxParallelImagePulls` 时，突发扩容可能反过来把这个服务压垮。
- **`volume mount timeout` 先查 QPS，而不是查存储**：节点 Pod 数超过 50 时的卷挂载超时，很可能是 kubelet 自设的 5 QPS 造成的排队，把 `kubeAPIQPS` 抬到 20 即可验证这个猜测。
- **启动慢要能被观测**：`pod_start_sli_duration_seconds` 与 kubelet 里那串时间戳把一次启动拆成「创建 → 开始拉取 → 拉取完成 → 运行」，先有分段数据，再谈优化哪一段。
