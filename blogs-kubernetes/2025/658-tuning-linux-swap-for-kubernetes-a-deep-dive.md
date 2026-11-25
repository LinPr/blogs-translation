# 为 Kubernetes 调优 Linux Swap：深入解析

> 原文标题：Tuning Linux Swap for Kubernetes: A Deep Dive
> 原文链接：https://kubernetes.io/blog/2025/08/19/tuning-linux-swap-for-kubernetes-a-deep-dive/
> 发布日期：2025-08-19
> 原文作者：Ajay Sundar Karuppasamy（Google）

---

## 核心要点

- NodeSwap 特性很可能在 v1.34 转为 stable，它让 Linux 节点在物理内存耗尽时使用次级存储，目标是提升资源利用率、减少 OOM kill。
- 默认内核参数（`swappiness=60`、`min_free_kbytes=68MB`、`watermark_scale_factor=10`）在高速分配内存的压力测试下会立刻 OOM，甚至导致节点意外重启。
- 关键改动只有三个：`vm.min_free_kbytes` 提到 500MB 量级、`vm.watermark_scale_factor` 提到 2000、`swappiness` 按负载在 0–90 之间选择。
- `swappiness=0` **不等于关闭 swap**：内存压力高时内核依然会把匿名页换出，它只是优先丢弃文件缓存。
- 调大 watermark 的本质是把 `low` 与 `min` 之间（本例从约 337MB 拉到约 591MB）的「换出窗口」撑开，给 `kswapd` 争取时间，让 kubelet 的驱逐抢在 OOM killer 之前发生。
- 代价是三类风险：活跃工作集被换出导致 thrashing、内存泄漏被掩盖、参数不当反而绕过 kubelet 驱逐；swap 建议放在 SSD 上。

## 导读

Kubernetes 长期建议关闭 swap 以换取性能可预测性，NodeSwap 打破了这个惯例，但「打开 swap」本身不会自动变好：文章用一组 GKE 压测说明，真正决定节点在内存压力下是稳还是崩的，是三个内核参数与 kubelet 驱逐阈值的配合。作者给出了默认值下 OOM、活锁甚至节点重启的现场，也给出了从 `/proc/zoneinfo` 读出 watermark 的方法，以及一套可以直接抄的起始配置。读完你会知道为什么「换出窗口」比 swap 分区大小更重要。

---

Kubernetes 的 [NodeSwap 特性](/docs/concepts/cluster-administration/swap-memory-management/)很可能在即将到来的 Kubernetes v1.34 发布中晋级为 *stable*，它允许使用 swap——这与「为了让性能可预测而禁用 swap」的传统做法相比是一次重大转变。本文专门讨论在支持该特性的 Linux 节点上调优 swap。通过允许 Linux 节点在物理 RAM 耗尽时使用次级存储作为额外的虚拟内存，节点 swap 支持旨在提升资源利用率并减少内存不足（OOM）导致的 kill。

不过，启用 swap 并不是一个「一开就灵」的方案。在内存压力下，节点的性能与稳定性严重依赖一组 Linux 内核参数。配置不当会导致性能退化，并干扰 kubelet 的驱逐逻辑。

在这篇博文中，我会深入讲解支配 swap 行为的关键 Linux 内核参数。我会探讨这些参数如何影响 Kubernetes 工作负载的性能、swap 利用率，以及至关重要的驱逐机制。我会展示各种测试结果，说明不同配置带来的影响，并分享我关于如何取得稳定且高性能的 Kubernetes 集群最优设置的发现。

## Linux swap 简介

从高层看，Linux 内核以页（page）为单位管理内存，通常每页 4KiB。当物理内存变得紧张时，内核的页替换算法决定把哪些页移到 swap 空间。虽然确切的逻辑是一套复杂的优化，但这个决策过程受几个关键因素影响：

1. 页的访问模式（页面最近被访问的频繁程度）
2. 页的脏状态（页面是否被修改过）
3. 内存压力（系统有多急迫地需要空闲内存）

### 匿名内存 vs 文件支撑内存

有一点很重要：并非所有内存页都是一样的。内核区分匿名内存与文件支撑内存。

**匿名内存**：这是不由磁盘上某个具体文件支撑的内存，例如程序的堆与栈。从应用的角度看这是私有内存，当内核需要回收这些页时，必须把它们写入专门的 swap 设备。

**文件支撑内存**：这部分内存由文件系统上的文件支撑。它包括程序的可执行代码、共享库，以及文件系统缓存。当内核需要回收这些页时，只要它们没有被修改过（「干净」），就可以直接丢弃；如果页被修改过（「脏」），内核必须先把改动写回文件，然后才能丢弃。

没有 swap 的系统在内存压力下仍然可以通过丢弃干净的文件支撑页来回收内存，但它无法把匿名内存挪走。启用 swap 就提供了这个能力，让内核可以把访问不那么频繁的内存页移到磁盘，以此节省内存、避免系统 OOM kill。

下图对比了两类页在回收路径上的差别：

{{< figure src="/images/posts/kubernetes/658-tuning-linux-swap-for-kubernetes-a-deep-dive/01-page-reclaim.svg"
    caption="文件支撑页有「丢弃」这条捷径（脏页需先回写），匿名页在没有 swap 时无路可走；启用 swap 相当于给匿名页补上了第二条回收路径，这正是减少 OOM kill 的机制来源。" >}}

### swap 调优的关键内核参数

为了有效调优 swap 行为，Linux 提供了几个可以通过 `sysctl` 管理的内核参数。

- `vm.swappiness`：这是最广为人知的参数。取值 0 到 200（旧内核为 0 到 100），控制内核在换出匿名内存页与回收文件支撑内存页（页缓存）之间的偏好。
  - **高值（例如 90+）**：内核会积极地换出较少使用的匿名内存，为文件缓存腾出空间。
  - **低值（例如 < 10）**：内核会强烈倾向于丢弃文件缓存页，而不是换出匿名内存。
- `vm.min_free_kbytes`：该参数告诉内核要保留多少最小空闲内存作为缓冲。当空闲内存低于这个安全缓冲时，内核开始更积极地回收页（换出，最终触发 OOM kill）。
  - **作用**：它是一根安全杠杆，确保内核有足够内存应对无法推迟的关键分配请求。
  - **对 swap 的影响**：把 `min_free_kbytes` 设得更高，实际上抬高了空闲内存的地板线，使内核在内存压力下更早开始 swap。
- `vm.watermark_scale_factor`：该设置控制不同 watermark 之间的间隔：`min`、`low` 与 `high`，它们基于 `min_free_kbytes` 计算。
  - **watermark 说明**：
    - `low`：当空闲内存低于此标记时，内核进程 `kswapd` 被唤醒，在后台回收页。一次 swap 周期就是从这时开始。
    - `min`：当空闲内存触到这一最低水平时，激进的页回收将阻塞进程的内存分配。若回收失败，就会触发 OOM kill。
    - `high`：一旦空闲内存回升到这一水平，内存回收停止。
  - **影响**：更高的 `watermark_scale_factor` 会在 `low` 与 `min` 之间造出更大的缓冲。这给 `kswapd` 更多时间在系统进入临界状态之前逐步回收内存。

在典型的服务器工作负载中，你可能有一个长期运行的进程，其中一部分内存已经「变冷」。更高的 `swappiness` 值可以通过换出冷内存来释放 RAM，供其他能因保留文件缓存而受益的活跃进程使用。

通过调优 `min_free_kbytes` 与 `watermark_scale_factor` 把 swap 窗口前移，能为 `kswapd` 腾出更多余地，把内存卸载到磁盘，从而在内存突然飙高时避免 OOM kill。

下图是这三个 watermark 在节点内存空间上的位置，以及它们与 kubelet 驱逐阈值的叠放关系：

{{< figure src="/images/posts/kubernetes/658-tuning-linux-swap-for-kubernetes-a-deep-dive/02-watermark-zones.svg"
    caption="从空闲内存多到少：high 以上不再回收，high→low 之间是回收准备区，low→min 之间是 kswapd 的换出窗口，min 以下进入直接回收与 kubelet 驱逐、直至 OOM kill。调优的目标就是让换出窗口足够宽。" >}}

> 💡 **译注**：为什么「换出窗口」比 swap 分区大小更重要？swap 分区决定「最多能挪走多少」，watermark 决定「多快能开始挪」。内存分配速度可达每秒数百 MB，而 `kswapd` 回收并写盘是毫秒到秒级的过程；窗口太窄意味着 `kswapd` 还没腾出空间，分配者就已经撞到 `min` 水位、进入同步直接回收（direct reclaim），此时所有申请内存的进程一起卡住，表现为整节点延迟飙升甚至活锁。所以扩容 swap 只提高上限，调宽窗口才改变「有没有时间反应」。

## swap 测试与结果

为了解这些参数的真实影响，我设计了一系列压力测试。

### 测试环境

- **环境**：Google Cloud 上的 GKE
- **Kubernetes 版本**：1.33.2
- **节点配置**：`n2-standard-2`（8GiB RAM，在 `pd-balanced` 磁盘上 50GB swap，未加密），Ubuntu 22.04
- **工作负载**：一个自定义 Go 应用，按可配置速率分配内存、制造文件缓存压力，并模拟不同的内存访问模式（随机 vs 顺序）。
- **监控**：一个 sidecar 容器，每秒采集一次系统指标。
- **保护**：通过在各自 cgroup 中设置 `memory.swap.max=0`，阻止关键系统组件（kubelet、容器运行时、sshd）被换出。

### 测试方法

我在不同 swappiness 设置（0、60、90）的节点上运行压力测试 Pod，并改变 `min_free_kbytes` 与 `watermark_scale_factor` 参数，观察在重度内存分配与 I/O 压力下的结果。

#### 可视化 swap 的运行过程

下面这张图来自一次 100MBps 的压力测试，展示了 swap 的实际运作。随着空闲内存（"Memory Usage" 图）减少，swap 使用量（`Swap Used (GiB)`）与换出活动（`Swap Out (MiB/s)`）增加。关键在于，随着系统越来越依赖 swap，I/O 活动与相应的等待时间（"CPU Usage" 图中的 `IO Wait %`）也随之上升，表明 CPU 承受压力。

### 发现

我最初用默认内核参数（`swappiness=60`、`min_free_kbytes=68MB`、`watermark_scale_factor=10`）做的测试，在高内存压力下很快导致 OOM kill，甚至出现意料之外的节点重启。只要选对合适的内核参数，就能在节点稳定性与性能之间取得良好平衡。

#### `swappiness` 的影响

swappiness 参数直接影响内核在回收匿名内存（换出）与丢弃页缓存之间的选择。为观察这一点，我跑了一个测试：先由一个 Pod 制造并保持文件缓存压力，随后第二个 Pod 以 100MB/s 分配匿名内存，观察内核在回收上的偏好：

我的发现揭示了一个清晰的权衡：

- `swappiness=90`：内核主动换出非活跃的匿名内存以保住文件缓存。这导致 swap 使用量高且持续，以及显著的 I/O 活动（"Blocks Out"），进而引起 CPU 上 I/O wait 的尖峰。
- `swappiness=0`：内核倾向于丢弃文件缓存页，从而推迟 swap 消耗。然而，必须清楚理解一点：这**并不会禁用 swap**。当内存压力很高时，内核仍然会把匿名内存换出到磁盘。

这个选择取决于工作负载。对 I/O 延迟敏感的工作负载，更低的 swappiness 更可取。对依赖大容量且高频访问文件缓存的工作负载，更高的 swappiness 可能更有益——前提是底层磁盘足够快，能承受这份负载。

#### 调优 watermark 以避免驱逐与 OOM kill

我遇到的最关键挑战，是快速内存分配与 kubelet 驱逐机制之间的相互作用。当我的测试 Pod（被刻意配置为超量申请内存）以高速率（例如 300–500 MBps）分配内存时，系统很快耗尽空闲内存。

在默认 watermark 下，用于回收的缓冲区太小了。还没等 `kswapd` 通过换出释放出足够内存，节点就已进入临界状态，导致两种可能的结局：

1. **kubelet 驱逐**：如果 kubelet 的驱逐管理器检测到 `memory.available` 低于其阈值，它会驱逐 Pod。
2. **OOM killer**：在某些高速率场景下，OOM Killer 会在驱逐完成之前启动，有时会杀掉并非压力来源的高优先级 Pod。

为缓解这一点，我调优了 watermark：

1. 把 `min_free_kbytes` 提高到 512MiB：这迫使内核更早得多地开始回收内存，提供更大的安全缓冲。
2. 把 `watermark_scale_factor` 提高到 2000：这拉宽了 `low` 与 `high` watermark 之间的间隔（在我测试节点的 `/proc/zoneinfo` 中，从约 337MB 变为约 591MB），有效扩大了 swap 窗口。

这个组合给 `kswapd` 更大的活动区域和更多时间，在内存飙高期间把页换出到磁盘，成功地在我的测试运行中同时避免了过早驱逐与 OOM kill。

下表对比了 `/proc/zoneinfo`（非 NUMA 节点）中的 watermark 水平：

| `min_free_kbytes=67584KiB` 且 `watermark_scale_factor=10` | `min_free_kbytes=524288KiB` 且 `watermark_scale_factor=2000` |
| --- | --- |
| Node 0, zone Normal   pages free 583273   boost 0   min 10504   low 13130   high 15756   spanned 1310720   present 1310720   managed 1265603 | Node 0, zone Normal   pages free 470539   min 82109   low 337017   high 591925   spanned 1310720   present 1310720   managed 1274542 |

下图表明，内核缓冲区大小与缩放因子在决定系统如何响应内存负载方面起着关键作用。只要这些参数搭配得当，系统就能有效地利用 swap 空间来避免驱逐并保持稳定。

### 风险与建议

在 Kubernetes 中启用 swap 是一件强大的工具，但它自带风险，必须通过仔细调优来管理。

- **性能退化风险**：swap 比访问 RAM 慢几个数量级。如果应用的活跃工作集被换出，其性能会因高 I/O 等待（thrashing）而急剧下降。swap 最好配置在 SSD 支撑的存储上以提升性能。
- **掩盖内存泄漏的风险**：swap 可以掩盖应用中的内存泄漏，而这些泄漏在没有 swap 时本会很快导致 OOM kill。有了 swap，一个有泄漏的应用可能随时间缓慢拖垮节点性能，使根因更难诊断。
- **让驱逐失效的风险**：kubelet 会主动监控节点的内存压力并终止 Pod 以回收资源。调优不当会导致 OOM kill 发生在 kubelet 有机会优雅驱逐 Pod 之前。正确配置 `min_free_kbytes` 对于确保 kubelet 的驱逐机制保持有效至关重要。

### Kubernetes 语境

内核 watermark 与 kubelet 驱逐阈值共同在节点上构造出一系列内存压力区。需要调整驱逐阈值参数，使 Kubernetes 管理的驱逐发生在 OOM kill 之前。

如该图所示，理想配置是造出一个足够大的「swap 区」（位于 `high` 与 `min` watermark 之间），让内核能在可用内存掉进驱逐/直接回收区之前，通过换出来应对内存压力。

### 推荐的起始点

基于这些发现，我推荐以下配置作为启用 swap 的 Linux 节点的起始点。你应该用自己的工作负载做基准测试。

- `vm.swappiness=60`：Linux 的默认值对通用工作负载是个不错的起点。不过理想值取决于工作负载，对 swap 敏感的应用可能需要更细致的调优。
- `vm.min_free_kbytes=500000`（500MB）：把它设成一个合理的高值（例如节点总内存的 2–3%），给节点一个合理的安全缓冲。
- `vm.watermark_scale_factor=2000`：为 `kswapd` 造出更大的工作窗口，在内存分配突然飙高时避免 OOM kill。

我建议你在首次为 Kubernetes 集群配置 swap 时，在测试环境中用自己的工作负载跑基准测试。swap 性能对 CPU 负载、磁盘类型（SSD vs HDD）和 I/O 模式等环境差异很敏感。

---

## 总结

- **换出窗口（`low` 到 `min` 的距离）是这套参数的核心。** 它由 `min_free_kbytes` 与 `watermark_scale_factor` 共同决定；把它撑宽，`kswapd` 才有时间在分配者撞上 `min` 水位之前把页写出去，否则就会进入所有人一起阻塞的直接回收。
- **`swappiness` 是策略而不是开关。** 它只在「换出匿名页」与「丢弃文件缓存」之间表达偏好；设为 0 时内核在高压力下依然会 swap，所以不能用它来「关掉 swap」。
- **默认参数在高速分配场景下不安全。** 作者在 300–500 MBps 的分配速率下用默认值复现了 OOM kill 与节点重启，这说明 kubelet 驱逐阈值与内核水位之间必须留出足够缓冲。
- **参数之间会互相抵消。** 只调大 `min_free_kbytes` 而不动 `watermark_scale_factor`，会得到一条很高但很窄的窗口；反过来只调 scale factor，则窗口绝对值仍然太小。两者要一起调。
- **三类风险无法靠参数消除。** 活跃工作集被换出造成 thrashing、内存泄漏被 swap 掩盖、以及调优不当让 OOM 抢在驱逐之前——这些只能靠容量规划、监控与 SSD 支撑的 swap 设备来缓解。
- **推荐的起始点是 60 / 500MB / 2000**，但它只是起点：作者反复强调要按自己的 CPU 负载、磁盘类型与 I/O 模式重新做基准测试。

一句话概括：开启 swap 只改变了「能不能换出」，三个内核参数才决定「来不来得及换出」。
