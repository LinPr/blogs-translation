# 容器 CPU Requests 与 Limits 详解，以及 GOMAXPROCS 调优

> 原文标题：Container CPU Requests & Limits Explained with GOMAXPROCS Tuning
> 原文链接：https://victoriametrics.com/blog/kubernetes-cpu-go-gomaxprocs/
> 发布日期：2025-04-11

---


## 核心要点

- 这个 100ms 值与 Linux 内核自己使用的默认值一致
- 所以容器在每个 100ms 窗口里允许使用 250ms 的 CPU 时间
- 如果 A 运行 10ms，它的 vruntime 增加 10ms (1024 / 1024) = 10ms
- 如果 B 运行 10ms，它的 vruntime 增加 10ms (1024 / 2048) = 5ms
- 所以 2.7 个 CPU 的配额会变成 GOMAXPROCS=2

## 导读

本文会覆盖几件可能一直困扰你的事——如果你在 Kubernetes 里跑应用，尤其是 Go 应用：（全文分 9 个小节展开。）

---

- Kubernetes 与 Linux 内核如何处理容器的 CPU
- Go runtime 对 CPU 做了什么，以及你是否该操心 `GOMAXPROCS`
- 哪些指标才真正值得关注

也许你在观察应用时见过其中一些指标，但没完全搞懂它们的含义。本文应该能帮你理清。

## cgroups 概览

Kubernetes 用所谓 *cgroups*（control groups 的缩写）来管理与约束节点上每个 pod 与容器的资源使用——比如 CPU 与内存。可以把它想成一个分层结构：

Kubernetes 用于 pod 资源控制的 cgroup 层级

结构顶部是 `root` cgroup。那是起点。从这里开始，Kubernetes（通过 kubelet，即每个节点上运行的主要 agent）建立一个节点级 cgroup，通常名为 `kubepods`，来管理所有工作负载。

在其下，按 QoS class（Quality of Service 的缩写）再分。每个 pod 根据自己的 CPU 与内存 requests/limits 定义，归入三类之一：

- **Guaranteed** pod 的 CPU *与*内存 requests 与 limits 完全相等。它们获得最好的性能与优先级。
- **Burstable** pod 的 request 低于 limit——所以有保底基线，但有余量时可以用更多。
- **Best-Effort** pod 不定义任何 requests 或 limits。它使用剩下的资源，在资源紧张时最先被限流或驱逐。

这里有个常让人栽跟头的点：如果一个 pod 的 CPU requests 与 limits 相等，但内存 requests 与 limits *不*相等，它就不算 Guaranteed。它没满足第二个条件。

那为什么这重要？当节点资源紧张时，Kubernetes 用这些 QoS class 决定先让谁慢下来或踢出去。例如在内存压力下，`Best-Effort` pod 最先被杀掉，然后是 `Burstable`，而 `Guaranteed` pod 被保留得最久。

- 对 Burstable QoS 工作负载，把内存 limit 设得高于 request，以便容纳波动。
- 对关键工作负载，为 Guaranteed QoS 设置完全相同的内存 requests 与 limits。我们对 `vmstorage` 这类 VictoriaMetrics 组件也这样推荐：[VictoriaMetrics 的 Kubernetes 最佳实践](https://docs.victoriametrics.com/bestpractices/#kubernetes)

在幕后，QoS class 影响 pod 的 *OOM score*（Out Of Memory 分数），它影响内存即将耗尽时 Linux 内核优先杀哪个进程。

OOM score 越低，进程被杀的可能性越小：

- **Guaranteed 容器**的 OOM score 通常是 -997。这是非常低的分数，所以不太可能被杀。
- **Burstable 容器**的分数在 2 到 1000 之间。你 request 得越多，分数越低。
- **Best-Effort 容器**分数最高——1000——排在最先被杀的位置。

Eviction 与 OOM Kill 的区别

- **Eviction（驱逐）**：由 kubelet 处理。这是一个更干净的过程——Kubernetes 给 pod 时间优雅关闭（除非是 hard eviction）。你会在日志里看到正常的状态更新与事件。
- **OOM kill**：由 Linux 内核在内存快速耗尽时发起。它发生在进程级别，没有预警，没有宽限期——直接就没了。

pod 落到节点上之后，kubelet 会在正确的 QoS class 下为它建立新的 cgroup。随后容器运行时介入，把容器放进 pod cgroup 里各自的 cgroup。

资源设置是这样换算的：

- CPU requests 被翻译成 `cpu.shares`（cgroup v1）或 `cpu.weight`（cgroup v2）
- CPU limits 变成 `cpu.cfs_quota_us` 与 `cpu.cfs_period_us`（v1），或直接是 `cpu.max`（v2）

Kubernetes 如何把 CPU 设置翻译成 cgroups

*你现在还不用操心这些值转换的确切细节——下一节就讲。*

这里涉及两个角色：Linux 内核，以及 Kubernetes（或你使用的任何容器编排器）。

- **Linux 内核**在 `/sys/fs/cgroup` 下建立 cgroups 虚拟文件系统。这基本上是进程配置与控制 CPU、内存等资源分配的接口。所以是内核创建了你可能见过的那些文件——`cpu.max`、`cpu.cfs_quota_us`、`cpu.cfs_period_us`、`cpu.shares` 等等。
- **Kubernetes 与容器运行时**（如 containerd 或 CRI-O）做两件主要的事：

  - 它们在 `/sys/fs/cgroup/` 下创建目录结构，按内核能理解的方式组织 pod 与容器。你会得到类似 `/sys/fs/cgroup/kubepods/pod{UID}/{container-UID}` 的路径。
  - 然后它们把你写在 pod spec 中 `resources.*.cpu` 与 `resources.*.memory` 下的内容，翻译成正确格式并写入内核文件。例如 Kubernetes 可能把你的 CPU limits 直接写入 `/sys/fs/cgroup/kubepods/pod{UID}/{container-UID}/cpu.max`。

你可以直接在节点上验证这一切。进入 `/sys/fs/cgroup/` 就能找到与我们所述一致的布局：

```
/sys/fs/cgroup/kubepods/burstable/pod03ca2395-...-39011eb41a40
├── cpu.max:        max 100000
├── cpu.weight:     4
├── memory.max:     536870912
│
├── /sys/fs/cgroup/kubepods/burstable/pod03ca2395-...-39011eb41a40/098b...2abe
│   ├── cpu.max:        max 100000
│   ├── cpu.weight:     4
│   └── memory.max:     536870912
│
└── /sys/fs/cgroup/kubepods/burstable/pod03ca2395-...-39011eb41a40/984d...8aba
    ├── cpu.max:        max 100000
    ├── cpu.weight:     1
    └── memory.max:     max
```

即使你的 pod 只有一个容器，你大概仍会看到 2 个目录：一个给你的容器，另一个给 [pause 容器](https://github.com/kubernetes/kubernetes/blob/82ac28cc529c287e0f7e62d44a24ac714e6f42ee/build/pause/linux/pause.c#L42)。不必操心那个——它与我们要讨论的内容无关。

另外，Kubernetes 里有个叫 **CPU Manager** 的东西，它支持两种策略：`none` 与 `static`。目前我们只关注 `none`，因为它是默认值。

`static` 策略是干什么的？

用 `static`，Kubernetes 可以给某些容器**独占的 CPU 核访问权**。但它只在容器满足以下条件时生效：

- 处于 Guaranteed QoS class
- 请求整数个 CPU（比如 `1` 或 `2`，而不是 `0.5`）

假设你有一个延迟敏感的应用需要稳定性能。你可以把它跑在请求 2 个 CPU 的 Guaranteed pod 里。CPU Manager 会把该容器钉在 2 个专用 CPU 核上，其他任何东西都不许在这些核上运行。这对不适应 CPU 共享或需要强缓存局部性的应用非常有用。

所有其他容器——Burstable、Best-Effort，以及请求分数 CPU 的 Guaranteed 容器——以常规方式通过 CFS（Completely Fair Scheduler）共享剩余的核。

## CPU Request

`none` 策略是 Kubernetes 默认使用的。在这种设置下，CPU 共享由 Linux 内核的 Completely Fair Scheduler（CFS）处理。CFS 做的事是把 CPU 时间分给运行的进程——于是容器共享 CPU 核，而内核决定**谁得到多少时间、什么时候得到**。

假设你有一个 4 核节点跑着多个容器。这些容器中的任何一个都可以跑在任何一个核上。内核根据需要与公平性在它们之间切换。

当你在 pod spec 中设置 CPU request（`resources.requests.cpu`），你影响两件事：

### 1. 调度行为

这是 pod *必须*获得、才能被调度到节点上的最小 CPU 量。

Kubernetes 调度器会检查它正在放置的所有 pod 的 CPU requests，确保节点有足够的未预留 CPU 容量来满足该 pod 的 request。如果没有，这个 pod 就等待——或者可能被调度到别处。

假设你有一个 3 核的节点，要放置三个 CPU requests 不同的 pod：A 请求 1.5，B 请求 1，C 请求 1。

Pod C 无法被调度——没有空闲 CPU

这种情况下，pod A 与 B 可以被放到节点上，而 C 不行。这不是因为节点 CPU 用光了，而是因为没有*未分配的*已请求 CPU 剩余了。Kubernetes 把那部分容量留着，以确保这些 requests 被兑现。

### 2. CPU 压力下的运行时行为

当多个 pod 都在狠压 CPU 时，CPU requests 就重要了。内核仍会共享 CPU，但它也保证每个 pod 拿到自己请求的份额——即便另一个 pod 试图霸占 CPU。

例如，pod A 正好用它请求的 1.5 核。pod B 处于高流量下，想要尽可能多的 CPU：

CPU requests 用于抵御资源争抢

只要节点没被打满，pod B 就可以使用任何空闲的额外 CPU——如果设了 limit，就到 limit 为止。
但即便它很饿，也不会侵占 pod A 的公平份额。这正是 CPU requests 的意义——它给你一个下限。

接下来是：如果 pod A 与 pod B *都*想要比保底更多的 CPU 会怎样？

内核按 request 比例切分额外 CPU

在这种 CPU 争抢下，pod 获得的 CPU 时间**与其请求量成比例**。

所以如果 pod A 请求 `1.5` 核、pod B 请求 `1` 核，pod A 的权重更大。具体来说，按相对权重，A 会得到 60% 的 CPU 份额，B 得到 40%。

这意味着如果有 `0.5` 核的空闲 CPU 容量，A 会得到其中的 60%（`0.3` 核），B 得到 40%（`0.2` 核）。

这确保即使在高负载下，CPU 资源也以公平且可预测的方式共享。

## CPU Limit

CPU limit（`resources.limits.cpu`）用于封顶容器能使用的 CPU 时间——即便旁边还有空闲 CPU。

一旦容器触达 limit，它就会被限流。也就是说内核强制它等到下一个调度周期才能再获得 CPU 时间。

这种限流不管系统整体负载如何都会生效。所以即使节点有空闲 CPU，容器仍得等。对 CPU 密集型工作负载，这会导致响应变慢或整体性能变差。

这里有一点很重要——CPU limits 不影响调度。即使所有容器的 CPU *limits* 之和超过节点实际容量，pod 仍能被调度到该节点上。

那么……你该干脆不用 CPU limits 吗？

Natan Yelin 有一篇很有说服力的文章：[别再在 Kubernetes 上使用 CPU Limits](https://home.robusta.dev/blog/stop-using-cpu-limits)。核心观点是：当出现 CPU 争抢时，Kubernetes 仍会保证你请求的量，或公平份额。但如果你设了 limit，你就阻止了 pod 使用任何空闲 CPU——即使它可用。

拿前面的例子来说。如果 pod B 被限制在 1 核，它就无法使用节点上额外的 0.5 核。而如果 pod A 没用自己的全部 1.5，那闲置部分就白放着。pod B 即便需要也拿不到。

不过，是否使用 CPU limit 很大程度上取决于你跑的工作负载类型。有些应用实际上依赖知道 CPU limit 来在内部做决策。

几个例子——VictoriaMetrics、一些 Go 应用，以及基于 JVM 的应用。它们有时用 CPU limit 值来调整内部调度器或运行时行为。也就是说，应用的表现可能随这个值而变化。

如果你不设 CPU limit，容器可能假定自己可以使用节点的全部 CPU 容量。

在 Go 生态里，甚至有一个关于让 `GOMAXPROCS` 在 Linux 上更感知 CFS limits 的 open issue：[github.com/golang/go/issues/33803](https://github.com/golang/go/issues/33803)

*我们会在文章最后再谈这对 Go 具体意味着什么。*

## CPU Weight

### CPU Weight 如何计算

容器运行时，它本质上就是 Linux 系统上的一个进程。Linux 内核用 Completely Fair Scheduler（CFS）决定哪个进程能运行、运行多久。这个决策基于**权重**，而非固定的 CPU 值。

要理解的关键点是：Kubernetes spec 中的 `resources.requests.cpu` 会被翻译成一个权重。重要的是相对权重——不是绝对 CPU 请求。换句话说，重要的是**容器 A 的 CPU request 相较于容器 B 的比例**。

例如，如果你有 2 个容器：

- A 请求 `100m`
- B 请求 `200m`

内核看待它的方式，与 A 请求 `1` 核、B 请求 `2` 核，或 A 请求 `3`、B 请求 `6` 完全一样。从调度器视角看，全是比例问题。

比例才是关键。如果节点有负载，容器 B 最终会拿到容器 A 两倍的 CPU 时间。

在 pod YAML 里你这样定义：

```
resources:
  requests:
    cpu: "100m"  # 0.1 cores
```

随后 Kubernetes 取这个值并把它转换成 Linux 能理解的形式。对 cgroup v1，request 变成 `cpu.shares` 值。该数字被限制在 `2` 到 `262144` 之间，公式是：

```
cgroup_v1.shares = (milliCPU * 1024) / 1000
cgroup_v1.shares = clamp(cgroup_v1.shares, 2, 262144)
```

所以如果你不指定 CPU request，或设为 `0m`，Kubernetes 会给容器最小的 2 shares。另一端，这种方式能干净表示的上限约为 256 核（`256000m`），再往上就顶到最大值。

接下来，这个 `shares` 值对 cgroup v2 被转换成 `cpu.weight`：

```
cgroup_v2.weight = (((cgroup_v1.shares - 2) * 9999) / 262142) + 1
cgroup_v2.weight = clamp(cgroup_v2.weight, 1, 10000)
```

这把 cgroup v1 `shares` 的全部可能范围（2–262144）映射到 cgroup v2 的 `weights`（1–10000）。

示例结果：

CPU request 映射到 cgroup 值

运行时，`weight` 只在 CPU 有竞争时才起作用。如果你的容器请求 `100m`，而节点有空闲 CPU，它仍可能拿到多得多——也许一到两个完整的核。

但一旦其他容器开始争抢 CPU，这个 `weight` 就生效了。Linux 调度器用它决定如何公平切分 CPU 时间。

如果没有争抢，唯一可运行的任务将独占 CPU，不管它的 `weight` 是多少。这与我们前面讨论的一致。

Kubernetes 起初围绕 cgroup v1 构建，使用 `cpu.shares` 这样的值。cgroup v2 后来出现，并在近期 Linux 发行版中成为默认。如今 Kubernetes 两者都支持，并在需要时互相映射。

### 哪个容器获得更多 CPU 时间？

权重告诉调度器该容器相较其他容器应获得多少 CPU 时间。所以如果一个容器权重是 `1024`、另一个是 `2048`，**当两者都繁忙时**，第二个预期获得约两倍的 CPU 时间。

为公平管理这一切，调度器使用所谓**虚拟时间**。每个线程跟踪自己的虚拟时间（`vruntime`），它基本上是该线程已获得的 CPU 时间——按其权重调整过。

调度器通常**挑 `vruntime` 最低的进程下一个运行**。这样，尚未获得多少 CPU 时间的线程就有机会追上。

巧妙之处在于 `vruntime` 根据任务（或线程）权重以不同速率增长：

```
vruntime += actual_runtime * (default_weight / task_weight)
```

如果线程权重（`task_weight`）更高，它的 `vruntime` 增长更慢。这让它看起来像等了更久，从而增加被选中运行的机会。

具体拆解如下：

- 如果你的线程是默认权重（`1024`），虚拟时间与实际时间同速前进。
- 如果线程权重更大，比如 `2048`，`vruntime` 增长更慢。
- 如果线程权重更小，比如 `512`，它在虚拟时间里走得更快，在争抢时获得的 CPU 更少。

用数字说话。假设你有 2 个线程：

- 线程 A 权重 `1024`
- 线程 B 权重 `2048`

两者都繁忙，都想尽可能多拿 CPU。

- 如果 A 运行 `10ms`，它的 `vruntime` 增加 `10ms * (1024 / 1024) = 10ms`
- 如果 B 运行 `10ms`，它的 `vruntime` 增加 `10ms * (1024 / 2048) = 5ms`

于是 B 的 `vruntime` 保持更低，意味着调度器认为 B 还没拿到公平份额——它会继续让 B 更频繁地运行。这就是这里的公平机制：你按权重比例获得 CPU 时间。

如果某线程暂时不需要 CPU——也许在睡眠或等 I/O——它就从运行队列里被移除。

当它醒来，会被分配一个反映系统当前状态的新 `vruntime`。这样它不会落后太多，能相对公平地追上其他线程。

底线——权重只在有竞争时才重要。如果没人要 CPU，你的容器尽管用，哪怕权重很低。

## CPU Max

CPU max 与 CPU weight 不同。权重只在 CPU 争抢时生效，而 CPU max 始终强制执行——不管系统有多少空闲 CPU。

当你在 pod spec 中设置 CPU limit——比如 `500m`——Kubernetes 会把它转换成形如 `50000 100000` 的 `cpu.max` 值。这两个数字分别代表 quota（配额）与 period（周期），单位都是微秒。

CPU limits 如何变成 'cpu.max'

这个设置意味着，在每个 100ms 窗口内，容器总共只能使用 50ms 的 CPU 时间。换算下来是单核的 50%。

这个计算看起来是这样：

```
cgroups_v1.cpu_quota = cores * period

// request = 500m 
// -> quota = 0.5 * 100000 = 50ms
```

问题！

“为什么周期是 `100ms`？”

Kubernetes 用 100000 微秒（100ms）的 CPU 周期在 Linux cgroups 中配置 CPU 配额。这个值在 Kubernetes 代码库里定义为常量：

```
// 100000 microseconds is equivalent to 100ms
QuotaPeriod = 100000
```

这个 100ms 值与 Linux 内核自己使用的默认值一致：

```
/*
 * default period for cfs group bandwidth.
 * default: 0.1s, units: nanoseconds
 */
static inline u64 default_cfs_period(void)
{
	return 100000000ULL;
}
```

所以如果你的容器配额很小——比如 `10ms`——它每 `100ms` 周期只能用这么多 CPU 时间。如果它提前用完配额，内核会把容器挂起，直到下一个周期开始才再调度它。每个新周期开始时，配额重置。

要记住一点：如果*没有*设置 CPU limit，容器可以使用节点上所有可用的 CPU。但在 CPU 压力下，它实际能拿到多少时间取决于它相对其他容器的 CPU request。

那么，如果你的 CPU limit 是 `2.5` 核呢？那会翻译成 `cpu.max` 为 `250000 100000`。所以容器在每个 `100ms` 窗口里允许使用 `250ms` 的 CPU 时间。

多核时 quota 可以超过 period

乍一看这有点奇怪——为什么 quota 比 period 还大？

limit 并不只针对单个 CPU。quota 是**所有核合计**的 CPU 时间总量。所以 `250ms` 意味着容器可以在任意多个核上使用这么多时间。

例如，如果你的节点有 4 核而你的容器开了 4 个繁忙线程，它每 `1ms` 真实时间就烧掉 `4ms` CPU 时间。这种情况下，它会在 `62.5ms` 墙钟时间后用尽 `250ms` 配额：

并行 CPU 时间也计入配额

这就是算术。`4 核 × 62.5ms = 250ms`。所以尽管时间以每毫秒 1 毫秒前进，容器每秒毫秒消耗的是 `4ms` CPU。一旦触达 limit，它就会被限流直到下一个窗口开始。

这是假设容器在所有核上均匀分布 CPU 使用，但实践中 `250ms` 是怎么达到的并不重要。只要所有线程用掉的 CPU 时间总计达到 `250ms`，内核就会在该组达到时对其限流。

> 💡 **译注**：`cpu.weight` 与 `cpu.max` 是完全不同的两个机制，混淆它们是最常见的误判来源。`weight`（来自 request）是**争抢时的相对份额**，只有别人也要 CPU 时才生效，永远不阻止你使用空闲 CPU；`cpu.max`（来自 limit）是**绝对上限**，不管有没有空闲 CPU 都强制生效，超过就被 throttle 到下一个周期。所以「request 小」只在繁忙节点上有影响，而「limit 小」在任何时候都可能拖慢你。

## GOMAXPROCS

在 Go 中，`runtime.NumCPU()` 返回当前进程可用的逻辑 CPU 数，由操作系统决定。另一方面，`runtime.GOMAXPROCS(-1)` 返回当前设置的最大可同时执行 CPU 数而不改变它。文档说明 `GOMAXPROCS` “默认为 [runtime.NumCPU] 的值”。

结果是，默认情况下 Go runtime 把 `GOMAXPROCS` 设为机器的 CPU 核数：

```
func main() {
  fmt.Println(runtime.NumCPU())
  fmt.Println(runtime.GOMAXPROCS(-1)) 
}

// Output:
// 8
// 8
```

在 Kubernetes 中，这就变成了*节点*上的总核数，而不是容器实际可用的核数。

那么，如果你的容器 CPU limit 是 1 核，但它跑在 8 核节点上会怎样？这时就错配了。你可能觉得用满 8 核听起来更好——更多并发，对吧？

其实并不尽然。

情况是这样的。Go runtime 看到 8 核，就创建 8 个逻辑处理器来匹配。但你的容器因为 1 核 limit，每 100ms 周期只有 100ms 的 CPU 时间预算。

现在想象 runtime 同时调度 8 个线程，且它们都在做 CPU 密集型工作。容器把 CPU 时间并行分散到 8 个核上。那是 8 个线程在仅 `12.5ms` 的*真实*时间里用掉 `100ms` 总量（`8 × 12.5ms = 100ms`）

一旦容器触达这 `100ms` 的 limit，内核就限流它。所有线程暂停，直到下一个周期。这可能发生得非常快。

但如果设 `GOMAXPROCS=1`，Go runtime 一次只跑一个线程。那个线程就能用满 `100ms` 而不提前触达配额。

问题！

“这是否意味着线程全程被钉在一个核上？”

完全不是。即使 `GOMAXPROCS=1`，线程也可以跑在任意核上。它只是不会*同时在多个核上*运行。

内核可以自由地在 CPU 之间移动它，取决于负载、功耗或缓存考虑。但同一时刻只有一个线程在跑 Go 代码。

在这种设置下使用 `GOMAXPROCS=1` 有几个好理由：

1. Linux 调度器除非必要，否则避免在核之间移动线程。迁移有成本，所以线程一旦运行起来往往粘在同一个核上。
2. 在 OS 线程之间切换相对昂贵。但在 Go goroutine 之间切换非常快。Go 调度器能以极低开销暂停一个 goroutine 并启动另一个——只要一切都在单线程上运行。
3. 如果多个线程在不同时间被限流，垃圾回收会受影响。

第三点值得再挖一挖。

假设你的 Go 应用用 8 个 OS 线程，`GOMAXPROCS=8`。某个时刻垃圾回收开始，需要 stop the world——短暂暂停所有 goroutine。为此，每个由 Go 管理的线程都必须抵达安全点并确认就绪

但如果其中某个线程当前正被内核限流——因为你已经用尽 CPU 配额——那它就无法响应 GC 信号。这会拖住整个进程。应用必须等那个线程重新获得 CPU 时间，GC 才能完成。

这就是容器「线程超额配置、CPU 时间供给不足」时暴露出来的隐藏问题之一。

## 如何设置 `GOMAXPROCS`？

如果你一路跟到现在，大概已对 `uber-go/automaxprocs` 库做什么有了清晰概念。

它在你以空导入方式引入的那一刻就启动：

```
import _ "go.uber.org/automaxprocs"
```

这会触发该包的 `init()` 函数。它的步骤如下：

1. 如果你已手动设置 `GOMAXPROCS`，它就不动它，直接采用。
2. 在 Linux 上，它用 cgroup 值检查 CPU limits。它同时支持 cgroup v1 与 v2：
   - 对 cgroup v1，读 `cpu.cfs_quota_us` 与 `cpu.cfs_period_us`
   - 对 cgroup v2，读 `cpu.max`
3. 它用 quota 除以 period（`quota / period`）算出有多少逻辑 CPU 可用。我们前面已经过了一遍这个公式。
4. 它向下取整到最接近的整数，下限为 1。
   - 所以 2.7 个 CPU 的配额会变成 `GOMAXPROCS=2`。
5. 最后，它把 `GOMAXPROCS` 设为算出的数字。

这个包专为 Linux 构建——在 macOS、Windows 或 FreeBSD 等平台上它什么也不做。

问题！

“它从哪里读 `cpu.cfs_quota_us`、`cpu.cfs_period_us` 或 `cpu.max`？”

回到本文开头附近，我们看过 `/sys/fs/cgroup`——一切都在那里。这个路径在容器*内部*同样可见，不只是宿主机上。

当容器从 `/sys/fs/cgroup` 读取时，它看到的 cgroup 树是仅作用于自己 cgroup 的视图。你可以自己验证：

```
$ cat /sys/fs/cgroup/cpu.max
max 100000
```

不过，事情并不总是这么直白。在底层，容器运行时建立新的 mount namespace，其中包含挂载在 `/proc` 的 `procfs`。

`uber-go/automaxprocs` 更多工作在这里完成。它用两个关键文件：

- `/proc/self/cgroup` 告诉你当前进程属于哪个 cgroup。在 cgroup v2 中，通常是 `0::/` 之类。
- `/proc/self/mountinfo` 给出 cgroup2 挂载位置的详细信息——通常是 `/sys/fs/cgroup`。

该库读这些文件来找到 cgroup 路径以及 cgroup 文件系统的挂载点。然后它取出 quota 与 period 数据来计算可用 CPU 时间。

举例：

- 库读 `/proc/self/cgroup`，找到 unified hierarchy 条目 `0::/`，从而确定自己在 cgroup 树的哪一部分。
- 然后它看 `/proc/self/mountinfo` 定位 cgroup2 文件系统挂载处——通常是 `/sys/fs/cgroup`。

那么，你能不能做一个自己的 `automaxprocs`，用 CPU **requests** 而非 **limits**？可以，完全可能。既然 CPU requests 可以通过 `/sys/fs/cgroup/cpu.weight` 获得，而我们已经知道把 weight 转成 request 的公式，就完全可行。

你会从这个文件读出 weight（或 cgroup v1 的 shares），反推计算，然后算出有效的 `GOMAXPROCS`。

## 指标

所有核心的 CPU 与限流指标都来自 cAdvisor，它作为 Kubelet 的一部分运行。你可以把这些指标抓取到 VictoriaMetrics 这类监控系统中开始分析。

### CPU 统计

cAdvisor 上报的大部分内容直接来自 `/sys/fs/cgroup/../cpu.stat` 这类文件。

```
$ cat /sys/fs/cgroup/cpu.stat

usage_usec 2618589
user_usec 2102728
system_usec 515861
nr_periods 309
nr_throttled 164
throttled_usec 15383840
nr_bursts 0
burst_usec 0
```

这些值与你通常会看到的指标是这样对应的：

1. `container_cpu_usage_seconds_total` 是容器所有核合计使用的总 CPU 时间。它来自 `cpu.stat` 中的 `usage_usec` 字段。
2. `container_cpu_user_seconds_total` 与 `container_cpu_system_seconds_total` 跟踪用户态与内核态花费的时间，取自 `user_usec` 与 `system_usec`。
3. `container_cpu_cfs_periods_total` 告诉你已过去多少个 100ms CPU 窗口。它来自 `nr_periods`。
4. `container_cpu_cfs_throttled_periods_total` 统计这些周期中有多少被限流。如果你的容器在 50 个窗口里有 30 个被限流，这就是 30。它映射到 `nr_throttled`。
5. `container_cpu_cfs_throttled_seconds_total` 显示容器被限流的总时间。如果它在 10 个周期里各被暂停 30ms，这会显示 300000 微秒（300ms）。它来自 `throttled_usec`。

如果你的容器没设 CPU limit，从 `nr_periods` 往下的字段通常全为 0。没有 limit 就没有限流。

如果你开始看到高限流比例——比如 10% 或更高——这通常意味着 CPU limit 对你的容器想做的事来说太低了。你可能只看平均 CPU 使用率都发现不了，但性能影响确实存在。

提醒一下，cAdvisor 不跟踪 `nr_bursts` 或 `burst_usec`。这两个字段与 CFS burst 特性相关。

它们显示容器有多少次通过动用之前周期攒下的 CPU 时间而超出标准配额。例如，如果你的容器通常每 `100ms` 得到 `50ms`，且有 `20ms` 的 burst 额度，它在高负载周期内可以用 `60ms`。这就算一次 burst。

### CPU 压力

cAdvisor 还用 `cpu.pressure` 文件采集 CPU 压力数据。

这个文件来自 Linux 的 PSI（Pressure Stall Information）系统，它跟踪任务因资源争抢而被延迟或停滞的情况——基本上就是 CPU 太忙无法立即处理一切的时候。

看一下这个文件：

```
$ cat /sys/fs/cgroup/cpu.pressure

some avg10=12.02 avg60=15.07 avg300=14.00 total=87546620
full avg10=12.02 avg60=15.06 avg300=13.98 total=87399907
```

每一行告诉你什么：

- `some` 是容器中至少有一个任务想要 CPU 但不得不等待的时间。它是 CPU 争抢的信号，但事情仍在推进——只是稍有延迟。
- `full` 更严重。它是容器中每个可运行任务都被停滞的时间。那段时间里没有任何东西取得进展。
- `avg10`、`avg60`、`avg300` 是 10、60、300 秒的指数加权移动平均。所以 `avg10=4.23` 意味着在过去 10 秒内，任务约有 4.23% 的时间被停滞。
- `total` 是自 PSI 启动以来任务被停滞的总时间（微秒）。

由此 cAdvisor 暴露两个指标：

1. `container_pressure_cpu_stalled_seconds_total`：容器中**所有**任务都被停滞的总时间。它来自 `full.total` 值。
2. `container_pressure_cpu_waiting_seconds_total`：**至少部分**任务被停滞的总时间。它取自 `some.total`。

这两个指标让你能相当直接地看到容器正承受多少 CPU 压力——而原始 CPU 使用率数字并不总能清楚展示这一点。

这两个指标也为本文画上句号。enjoy！

下图串起 request/limit 从 spec 到内核再到 Go runtime 的路径：

```
  pod spec                    Kubernetes / 容器运行时          Linux 内核
  ┌────────────────┐          ┌──────────────────────┐      ┌────────────────────┐
  │ requests.cpu   │─────────▶│ 调度器：预留容量决策  │      │                    │
  │   500m         │          │（不够则 pod 不调度）  │      │                    │
  └───────┬────────┘          └──────────────────────┘      │                    │
          │                                                   │                    │
          ▼                                                   │                    │
  ┌────────────────┐          ┌──────────────────────┐      │ cpu.weight         │
  │ 换算：          │─────────▶│ cpu.shares (v1)      │─────▶│  争抢时才生效      │
  │ shares=512     │          │   ↓ 映射             │      │  低权重不阻止      │
  └────────────────┘          │ cpu.weight  (v2)     │      │  使用空闲 CPU      │
                              └──────────────────────┘      │                    │
                                                             │                    │
  ┌────────────────┐          ┌──────────────────────┐      │ cpu.max            │
  │ limits.cpu     │─────────▶│ cpu.cfs_quota_us     │─────▶│  "50000 100000"    │
  │   500m         │          │ cpu.cfs_period_us    │      │  始终强制          │
  └───────┬────────┘          │  或 cpu.max (v2)     │      │  超额即 throttle   │
          │                    └──────────────────────┘      └─────────┬──────────┘
          │                                                            │
          │  automaxprocs 读 cpu.max / quota+period                     │
          ▼                                                            ▼
  ┌─────────────────────────────────────┐              ┌──────────────────────────┐
  │ GOMAXPROCS = floor(quota / period)  │              │ 被限流的周期 → GC 停顿   │
  │ 未引入 automaxprocs 时 = 节点核数   │              │ 被拖长，尾延迟上升       │
  └─────────────────────────────────────┘              └──────────────────────────┘
```

## 关于我们

如果你想监控服务、跟踪指标并观察一切表现，你也许该看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它是一种快速、**开源**且省钱的方式，守护你的基础设施。

而我们是 Gopher，热衷于研究、实验并分享关于 Go 及其生态的知识。如果你发现任何过时内容或有疑问，别犹豫，联系我们。你可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

相关文章：

- [VictoriaMetrics 的 Golang 系列](https://victoriametrics.com/categories/go-@-victoriametrics)
- [Go 数组如何工作，以及 for-range 的坑](https://victoriametrics.com/blog/go-array/)
- [Go 中的切片：要么长，要么回家](https://victoriametrics.com/blog/go-slice/)
- [Go Map 详解：键值对究竟是如何存储的](https://victoriametrics.com/blog/go-map/)
- [Golang Defer：从基础到陷阱](https://victoriametrics.com/blog/defer-in-go/)
- [Vendoring 或 go mod vendor：它是什么？](https://victoriametrics.com/blog/vendoring-go-mod-vendor/)

- [kubernetes](https://victoriametrics.com/blog/tags/kubernetes/)
- [cpu](https://victoriametrics.com/blog/tags/cpu/)
- [memory](https://victoriametrics.com/blog/tags/memory/)
- [go](https://victoriametrics.com/blog/tags/go/)
- [cgroups](https://victoriametrics.com/blog/tags/cgroups/)
- [cadvisor](https://victoriametrics.com/blog/tags/cadvisor/)
- [cpu manager](https://victoriametrics.com/blog/tags/cpu-manager/)
- [cpu request](https://victoriametrics.com/blog/tags/cpu-request/)
- [cpu limit](https://victoriametrics.com/blog/tags/cpu-limit/)
- [cpu max](https://victoriametrics.com/blog/tags/cpu-max/)
- [cpu scheduler](https://victoriametrics.com/blog/tags/cpu-scheduler/)
- [cpu weight](https://victoriametrics.com/blog/tags/cpu-weight/)

---

## 总结

**关键结论**

- 这个 100ms 值与 Linux 内核自己使用的默认值一致
- 所以容器在每个 100ms 窗口里允许使用 250ms 的 CPU 时间
- 如果 A 运行 10ms，它的 vruntime 增加 10ms (1024 / 1024) = 10ms

**行文脉络**

- cgroups 概览
- CPU Request
- CPU Limit
- CPU Weight
- CPU Max
- GOMAXPROCS
- 如何设置 `GOMAXPROCS`？
- 指标

*（本段由正文结构与核心要点自动整理。）*
