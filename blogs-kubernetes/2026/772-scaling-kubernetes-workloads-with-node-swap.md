# 用 Node Swap 提升 Kubernetes 工作负载密度

> 原文标题：Scaling Kubernetes Workloads with Node Swap
> 原文链接：https://kubernetes.io/blog/2026/10/05/scaling-kubernetes-workloads-with-node-swap/
> 发布日期：2026-10-05
> 原文作者：Ocean Xie, Yuan Wang

---

## 核心要点

- 内存往往比 CPU 先成为集群瓶颈；agentic 工作负载启动时吃大量内存，之后长时间 idle 等下一个 prompt，这份驻留内存既贵又限死了节点能装多少 Pod。
- Kubernetes 对启用 swap 的节点支持在 **v1.34 GA**；把 swap 放在 NVMe Local SSD 上，可以换出休眠内存，在三种基准负载上最多带来 **3 倍** 的密度提升，且往往几乎没有延迟代价。
- Linux 内核编译：无 swap 时容器内存下限 600 MB，配 Local SSD swap 后压到 **300 MB** 仍能跑完，耗时 374s 对比基线 433s；但压到 200 MB 时活跃工作集被挤进 swap，耗时增加 **40% 以上**。
- 无沙箱 `runc` 基准：不配 swap 时 512 个 Pod 就耗尽物理内存，配上 Local SSD swap 可撑到 **768 个**（c4-standard-32，32 vCPU / 120 GB RAM）。
- 安全沙箱会放大内存开销，swap 正好吸收这部分：gVisor 从 80 涨到 **160** 个并发 Pod（+100%），Kata 从 40 涨到 **50** 个（+25%），隔离 Python 沙箱从 80 涨到 **240** 个（+200%）。
- 用法只有两个关键点：kubelet 配 `failSwapOn: false` + `swapBehavior: LimitedSwap`，工作负载配成 Burstable QoS（limit 高于 request）；峰值密度下的延迟上升主要来自 Pod 抢 CPU，而非 swap I/O。

## 导读

这篇文章回答一个很具体的问题：把节点的 swap 打开、并放到本地 NVMe SSD 上，究竟能换来多少 Pod 密度，代价是什么。作者用三类负载做了实测——CI/CD 的内核编译、Kata 与 gVisor 隔离的无头浏览器、以及隔离 Python 运行时——给出的结论是密度最多提升到 3 倍，延迟代价主要来自 CPU 争抢而非换页。文章同时划出了边界：swap 是突发内存的保险，一旦活跃工作集被压进 swap，耗时立刻恶化。读完你能判断自己的负载适不适合这条路，以及 kubelet 该怎么配。

---

内存通常是 Kubernetes 集群撞上的第一道硬限制。

节点往往在 CPU 用尽之前很久就先耗尽 RAM，而新一波 agentic AI 工作负载让这件事更严重。

这类工作负载在启动和运行不受信任代码时需要很大的内存占用，之后就闲在那里等下一个 prompt。

这份空闲但仍驻留的内存很贵，而且限死了单个节点能承载多少 Pod。这正是 swap 派上用场的地方。Kubernetes 对「在启用 swap 的节点上运行」的支持已在 v1.34 达到 General Availability；用高速 NVMe 固态硬盘（SSD）承载这份 swap，节点就能把休眠内存换出，从而塞进多得多的 Pod。

本文介绍我们如何在三类负载上对这个方案做基准测试，包括 CI/CD 内核构建、沙箱化无头浏览器和隔离的 Python 运行时；结果是密度最高提升 3 倍，而且往往几乎没有延迟代价。

## 节点密度问题

Kubernetes 生态已经触及一个根本性的物理资源约束：硬件内存的严格上限，与 agentic 时代对动态、突发型工作负载日益增长的需求之间的矛盾。

从历史上看，为内存密集型工作负载做规划的运维人员一直面对一个两难：内存 limit 设得太高，就在昂贵的硬件上浪费空闲 RAM；设得太低，又有被 OOM（Out-Of-Memory）杀死的风险。

当使用 [`agent-sandbox`](https://github.com/kubernetes-sigs/agent-sandbox) 框架这类安全执行环境部署自主 AI agent 时，这个冲突会被放大。这些 agentic Pod 需要很大的内存占用才能初始化并执行不受信任的代码。然而在一阵活动爆发之后，它们通常进入长尾的空闲阶段，等着用户的下一个 prompt。把这份空闲状态留在物理 RAM 里，会压低集群密度，让 AI 基础设施的运营成本居高不下。

## 解法：Kubernetes 节点 swap

随着 Kubernetes 对「启用 swap 的节点」的支持引入（在 v1.34 达到 General Availability），这个范式发生了转变。通过允许 Linux 内核把匿名内存换页到磁盘，*节点 swap* 在流量尖峰或内存严重超卖的时段充当缓冲垫。

历史上，Kubernetes 不鼓励使用 swap，原因有两个。第一是内存记账。在 cgroup v1 下，控制项把 memory 和 swap 当作一个合并的 limit，而不是让运维人员为磁盘 swap 单独设限。没有独立跟踪，进程就可以把大量匿名内存换页到磁盘，使容器的真实内存用量变得不可预测、难以隔离。Kubernetes 的 swap 支持通过依赖 cgroup v2 解决了这一点，cgroup v2 把磁盘 swap 独立记账。第二个原因是换页到慢速机械盘的延迟代价，而高速 NVMe Local SSD 基本消除了它。这两点合起来，使得在不牺牲集群稳定性的前提下提高 Pod 密度、缓冲内存尖峰变得可行。

> 💡 **译注**：为什么 cgroup v1 下的 swap 记账是致命问题？因为 v1 只有一个 `memory.limit_in_bytes`，swap 用量被并进同一个数字里，kubelet 无法判断容器到底占了多少物理内存、又换出了多少。节点层面的后果是：一个容器可以把整台机器交换到几乎停滞，而调度器看到的「已用内存」仍低于总量。cgroup v2 的 `memory.current` / `memory.swap.current` 分开暴露，才让 `LimitedSwap` 这种「只在限额内换出」的策略有实现的可能——这也是这条路线必须绑定 cgroup v2 的原因。

## 基准测试数据

为了量化 Local SSD 承载的节点 swap 的性能边界与降本潜力，这次分析覆盖三类不同的负载：面向 CI/CD 流水线的传统构建负载、高密度浏览器沙箱，以及隔离 Python 沙箱。

| 负载画像 | 基线容量（无 swap） | Local SSD swap 容量 | 密度提升 |
| --- | --- | --- | --- |
| **Linux CI/CD 内核构建** | 600 MB 内存 limit | 300 MB 内存 limit | **内存占用 -50%** |
| **无头 Chrome（Kata）** | 40 个并发 Pod | 50 个并发 Pod | **Pod 密度 +25%** |
| **无头 Chrome（gVisor）** | 80 个并发 Pod | 160 个并发 Pod | **Pod 密度 +100%** |
| **Python 沙箱（gVisor）** | 80 个并发 Pod | 240 个并发 Pod | **Pod 密度 +200%** |

### 1. 传统负载：Linux 内核构建

在探索专门的 agentic 架构之前，我们先拿经典批处理负载验证 swap：跑一次完整的 [Linux 6.1.1 内核](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux-stable.git/tag/?h=v6.1.1) 构建。内核编译过程会用到并发工作线程，内存会膨胀以容纳编译出的目标文件，并且在短暂链接阶段需要一次大的内存尖峰。

这个负载的内存行为与企业 CI/CD 流水线相似。因为随着流水线推进，早先编译出的目标对象已不再活跃但仍留在内存里，CI/CD 任务经常囤着大量未使用的物理 RAM，这让它们很适合用节点 swap 做压缩。

在无 swap 的基线节点上，防止编译期间 OOM 崩溃所需的最低内存 limit 是 600 MB。把 swap 路由到 Local SSD 后，容器内存 limit 降低了 50% 到 300 MB，而执行没有任何变慢（实际上用了 374s，基线是 433s）。但作为明确的取舍，把 limit 继续压到 200 MB 会迫使活跃工作集进入 swap，造成长时间 I/O 等待，执行时间增加 40% 以上。这印证了 swap 是突发内存的保险单，而不是活跃 RAM 的替代品。

下图是这个「换出什么、留在哪」的分界：

{{< figure src="/images/posts/kubernetes/772-scaling-kubernetes-workloads-with-node-swap/01-swap-path.svg" caption="swap 的作用路径：容器内存记账由 cgroup v2 分开跟踪，kubelet 在 LimitedSwap 限额内把不活跃的匿名页经 Local SSD 换出，缺页时再换回；活跃工作集始终留在 RAM，这才是密度提升不带来延迟代价的前提。" >}}

### 2. 高密度 agent 负载：无头浏览器运行时

AI agent 工作负载经常需要通过 Chromium 操作无头浏览器。然而，信任外部代码执行通常需要比标准 Linux namespace 更严格的隔离。这次基准交叉评估了多个容器运行时环境。默认运行时的原始日志与测试方法可以在 [Agent Sandbox 的 GKE Swap 目录](https://github.com/kubernetes-sigs/agent-sandbox/tree/main/examples/gke-swap) 找到。

- **无沙箱基线（`runc`）：** 为了测试不带安全运行时开销时的环境上限，我们在 c4-standard-32 节点（32 vCPU、120 GB RAM）上对纯 runc 容器做扫描。无 swap 时，节点耗尽物理内存，超过 512 个 Pod 就失败。启用 Local SSD swap 后，节点可以支撑 768 个并发 Pod。
- **高级安全运行时（例如 gVisor、Kata Containers）：** 启用严格的安全沙箱会增加内存开销，通常还会降低 Pod 密度。但内存 swap 天然吸收了这部分开销惩罚。无 swap 时，gVisor 环境在 80 个 Pod 处撞上硬限制。Local SSD swap 把这容量翻倍，单节点可跑 160 个并发 gVisor Pod。类似地，Kata Containers 微虚拟机在无 swap 时 40 个并发 Pod 就耗尽物理内存，但使用 GCP Local SSD swap 后，在 CPU 饱和之前可以扩展到 50 个稳定的 Kata 微虚拟机。

在这些最大密度下，单 Pod 的延迟增加主要来自 Pod 之间争抢 CPU，而不是 swap I/O。如果运维人员要按某个具体延迟目标做调优，实际运行的密度会低于这里的峰值数字，延迟代价也会按比例更小。

关于 gVisor 与 Kata 的完整架构拆解和密度指标，见 [Agent Sandbox 的 GKE Swap Runtimes 目录](https://github.com/kubernetes-sigs/agent-sandbox/tree/main/examples/gke-swap/runtimes)。

### 3. 浏览器之外：沙箱化 Python 运行时

节点 swap 的优势也延伸到不受信任的隔离代码执行环境。

这次扫描同时部署多个 Python 沙箱会话，每个会话分析 MovieLens 20M 数据集中的 500 万行数据，每次执行需要约 375 MiB 的常驻内存占用。

这次扫描的详细扩缩结果与部署代码可以在 [Agent Sandbox 的 GKE Swap Python Density 目录](https://github.com/kubernetes-sigs/agent-sandbox/tree/main/examples/gke-swap/python-density) 查看。

无 swap 时，重并发突发会耗尽物理内存，节点撞上 RAM 硬限制，在 80 个并发会话处失败。

启用 Local SSD swap 后，休眠的匿名内存被换出，物理 RAM 得到释放，节点的 page cache 也得以保留。

这让节点能扩展到 240 个并发隔离 Python 沙箱——密度提升 3 倍。

与浏览器负载一样，峰值密度下的延迟上升主要来自沙箱之间争抢 CPU，而不是 swap 本身。

## 怎么用

如果你为开发者环境、浏览器测试农场、JVM 应用或 AI 执行运行时管理 Kubernetes 基础设施，利用 Local SSD swap 可以成倍提升密度效率。

在 Kubernetes v1.34+ 中，节点 swap 已 Generally Available。你通过 kubelet 配置启用它：

```
kind: KubeletConfiguration
apiVersion: kubelet.config.k8s.io/v1beta1
failSwapOn: false
memorySwap:
  swapBehavior: LimitedSwap
```

把这个上游配置与云厂商的高速本地磁盘配对，就得到动态的内存平衡。例如 Google Kubernetes Engine 通过 [Node Memory Swap](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/node-memory-swap) 在 Local SSD 规格上原生支持这一点。

要拿到这些收益，请把工作负载配成 Burstable QoS：把容器的内存 limit 设得高于它的 request。节点会根据应用的空闲内存使用情况自动分配高速 swap 空间，同时保持活跃进程的响应性。

下图对比了这条路线的收益与它救不了的场景：

{{< figure src="/images/posts/kubernetes/772-scaling-kubernetes-workloads-with-node-swap/02-swap-boundary.svg" caption="swap 的适用边界：它能在 limit 压到工作集以下时吸收突发和空闲内存，从而抬高密度；但一旦活跃工作集本身被挤进 swap，换页延迟会直接变成执行时间，这就是 200 MB limit 让内核编译慢 40% 的原因。" >}}

## 结论

随着 Kubernetes 生态进入 agentic 时代，运维人员面对的是有限的硬件内存上限与 AI 工作负载突发行为之间日益加剧的冲突。Agent Sandbox 这类框架提供了运行不受信任 agent 所需的安全隔离，但这种隔离传统上要求大量空闲内存开销。

通过给 kubelet 配置 `LimitedSwap` 并把 swap 路由到 Local SSD，你可以缓解这个冲突。高速 swap 把空闲 agent 的休眠状态换出，让你在同一套基础设施上提高 Pod 密度和节点利用率，同时不破坏安全边界。

---

## 总结

- **收益来自「换出不活跃的」**：swap 压缩的是空闲但驻留的匿名内存（agent 等 prompt、CI 编译已完成的目标对象），活跃工作集留在 RAM，所以密度提升不以延迟为代价。
- **密度数字**：内核编译的内存下限从 600 MB 降到 300 MB；runc 从 512 涨到 768 个 Pod；gVisor 80→160；Kata 40→50；隔离 Python 80→240。
- **边界很清楚**：limit 压到活跃工作集以下（200 MB 那组）会让内核编译慢 40% 以上——swap 是保险不是替代，配置时先测出真实工作集再往下压。
- **安全隔离的开销可以被吸收**：gVisor、Kata 那部分额外的内存惩罚正好是「休眠内存」，是 swap 最擅长处理的部分，这也是沙箱场景密度提升最明显的原因。
- **落地两个动作**：kubelet 设 `failSwapOn: false` 与 `swapBehavior: LimitedSwap`，swap 后端用 NVMe Local SSD（GKE 上即 Node Memory Swap + Local SSD）；工作负载声明成 Burstable QoS，limit 高于 request，节点才有腾挪空间。
- **别把峰值延迟归因于 swap**：密度打满时延迟上升主要来自 CPU 争抢；按具体 SLO 调优时用低于峰值的密度，代价会按比例缩小。
