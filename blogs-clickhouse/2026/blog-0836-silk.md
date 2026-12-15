# 发布 Silk：为 ClickHouse 打造的丝滑 fiber 运行时

> 原文标题：Announcing Silk: a silky smooth fiber runtime for ClickHouse
> 原文链接：https://clickhouse.com/blog/silk
> 发布日期：2026-06-25
> 原文作者：James Cunningham、Vadim Skipin

---

## 核心要点

- Silk 是一个 **stackful fiber 库兼调度器**：含跨 CPU 偷任务时单次 fiber yield 约 **3.6 纳秒**，一次 `io_uring` ping-pong 约 **7.6 微秒**，工作配置下实测 **590 万**文件 IOPS。
- 每个 CPU 一个绑核的 OS 线程，各自持有一个 `ProcessorState`：有界 ready queue（Vyukov MPMC、槽按 cache line 对齐）、一条 `io_uring` ring、一棵按 deadline 排序的 sleep tree，以及兼作唤醒门铃的 `eventfd`。
- 偷任务按 CPU 拓扑分档定价：超线程兄弟约 **1 微秒**、同 socket 核约 **50 微秒**、跨 socket 核约 **500 微秒**，因此优先从便宜的地方偷。
- 单连接吞吐约为 `boost::asio` 的 **15 倍**，高并发下约 **4 倍**；32 线程时借助 `rseq` 的 per-CPU 无锁栈比全局无锁栈最高快 **2068 倍**。
- 第一个接入点是分布式 cache：一万个并发 S3 风格请求下，fiber 执行器的 99.9 分位比等价线程池执行器好约 **65%**。
- 边界也很明确：**只支持 Linux**（依赖 `io_uring`/`eventfd`/`rseq`）、调度器是进程级单例、fiber 入口参数上限 **64 字节**。

## 导读

这篇是 ClickHouse 开源 Silk 的发布文，但它讲的其实是一个更普遍的问题：当数据库引擎的长杆子从「某个线程做了大量计算」变成「一万个微小 I/O 操作的最慢那个决定了尾部延迟」时，线程模型本身就成了瓶颈。文章论证了为什么在这里 stackful fiber 优于 OS 线程和 C++20 stackless 协程，给出了调度器、偷任务与零分配热路径的具体实现，也逐一回应了把 stackful fiber 判死刑的那篇 Photon 论文。最后它诚实地列了四条限制：只支持 Linux、单例调度器、64 字节参数上限、profiler 还不识别 fiber。读完你能判断自己的负载是否落在这个收益区间里，以及这套东西的代价在哪。

---

## 摘要 {#tldr}

*Silk 是一个 stackful fiber 库兼调度器：偷任务循环具备 NUMA 感知，把 `io_uring` 当作 I/O 的唯一事实来源，并且稳态热路径上零堆分配。我们是为 ClickHouse 造的它，而第一个打算接入的位置是我们的分布式 cache。*

## 什么是 fiber？Silk 又是什么？{#what-are-fibers-what-is-silk}

Fiber 是一种用户态的轻量执行单元，和线程有点像。区别在于：线程用的是抢占式多任务，fiber 用的是协作式多任务——于是 fiber 可以主动「让出」手上的工作，而不是阻塞在它上面。这个特性最适合异步 I/O，而在 CPU 越来越快、集群越来越大的今天，I/O 正在分布式系统里越来越频繁地成为瓶颈。

与线程不同，fiber 没有一套成熟的语言生态，这正是我们造 Silk 的原因。Silk 是一个 C++ 库，提供协作式的 fiber 调度器；它的底座是每 CPU 一个调度器，用 `io_uring` 做异步 I/O，并在本地队列干涸时跨核偷任务。它执行高并发网络 I/O 非常出色（暗示：ClickHouse），执行高并发文件 I/O 也非常出色（惊喜：还是 ClickHouse）。

这个名字是对 Cilk 的致敬——1994 年 MIT 那个偷任务调度器，它的名字本身就是 "silk" 加 C 的混成词。Silk 想把自己放在这条谱系上。fiber 像丝线这个比喻，算是附带的好处。

让我们不去拿现成的运行时、而是自己写一个的原因，是我们需要它同时具备下面这一组属性：

1. 一次 fiber yield 在几十纳秒量级
2. 偷任务尊重 CPU 拓扑
3. 稳态下零堆分配
4. 把 `io_uring` 当作 I/O 的唯一事实来源，而不是往旧 reactor 设计上外挂一个后端

现成的方案没有一个能同时满足这四条。所以我们写了一个能同时满足的，并且随它一起交付 harness、GDB 扩展和 BPF profiler——这些东西证明我们确实打算在 ClickHouse 里依赖它。

## 为什么要 fiber、为什么是这种 fiber、为什么是现在？{#why-fibers-why-these-fibers-and-why-now}

ClickHouse 已经有一套并发模型，而且它工作得很好。对引擎里那些看起来像查询执行的部分，它也是正确的模型：长时间运行的线程做真正的 CPU 工作，每线程开销被数百万行的计算摊薄。

但引擎的其余部分需要 silk。如果你追踪一条查询穿过 ClickHouse Cloud 的路径，会发现越来越长的那根杆子并不是「某个线程做了大量计算」，而是「一万个微小的操作必须按特定顺序完成，而其中最慢的那个决定了尾部」。这指向的优化目标是对象存储 I/O、分布式 cache 查找、副本协调、HTTP 扇出。这些组件全是 I/O 密集、高并发、且由 99 分位和 99.9 分位决定的。它们恰恰是那种「一个在途请求的成本应该是一个栈指针，而不是一个内核线程」的负载。

支持 stackful fiber、而不是 OS 线程或 stackless C++20 协程的理由，基本上是这样：OS 线程太贵，不能当作数据库引擎里并发的首要单位。一次上下文切换几微秒、几 KB 栈，而且数量有限——超过之后内核自己就会陷在上下文切换里死掉。stackless 协程便宜但会传染：挂起路径上的每个函数都必须标成可用 `co_await` 的，而且编译器的堆分配消除优化（HALO）在协程 handle 逃逸到真实调度器队列的那一刻就会稳定失效。stackful fiber 给你廉价的挂起，却没有语言面的足迹：任何函数都能让出，而栈就是一根普通栈。

> 💡 **译注**：HALO 之所以「可靠地失效」，是因为它依赖编译器能证明协程帧的生命周期不超出调用者。一旦 handle 被塞进调度器队列、等别的线程来恢复，这个证明就不成立了，编译器只能保守地在堆上分配帧。这也是为什么「C++20 协程零开销」的说法只在调度器足够简单（内联、不真的形成队列）的微基准里成立——而生产调度器恰恰要跨线程传递 handle。

对 stackful fiber 的历史性反对意见，可以追溯到阿里巴巴那篇 Photon 论文，说的是 cache aliasing：从 slab 里分配出来的 fiber，其栈可能映射到同一批 L1 cache 行，从而产生病态的逐出。Photon 论文实测由此带来 13% 的调度器层面开销。Silk 的回应是：这个问题是「用 slab 分配栈」这一具体做法的属性，不是 stackful fiber 本身的属性。每个 fiber 的栈都是从按 fiber 划分的池子里 `mmap` 出来的，两侧带 guard page。没有 slab，也就没有 aliasing。那 13% 的成本在我们的 benchmark 里不出现，因为它成立的前提不存在。

> 💡 **译注**：L1 的组索引只由地址低位决定，而 slab 分配器会把同一批页反复分配给不同 fiber 的栈。多个活跃 fiber 的栈顶因此可能落在同一组 cache set 上，互相把对方的行挤出去——这就是「aliasing」。给每个栈单独 `mmap` 一份映射、并让内核做物理页着色，等于打散了「同一虚拟偏移 → 同一 cache set」的对应关系，前提自然消失。

按 silk 自己对标业界的 benchmark，它大致交付了这些：

- 含跨 CPU 偷任务时，单次 fiber yield 约 3.6 纳秒
- 一次 `io_uring` ping-pong 约 7.6 微秒
- 在合适的工作配置下达到 590 万文件 IOPS
- 单连接下吞吐约为 `boost::asio` 的 15 倍，高并发下约为 4 倍
- 32 线程时，借助 `rseq` 的 per-CPU 无锁栈比全局无锁栈最高快 2068 倍

想自己验证这些数字？它们来自仓库里的一个 benchmark harness（`./bb`）：同一批负载分别跑 silk 和对照工具，CPU 绑定受控、预热时间固定、跟踪分位数、输出 JSON，任何人都能重跑并核对。方法论是 silk 展示自己这件事里最强的一环。

## Silk 是怎么工作的？{#how-does-silk-work}

调度器每个 CPU 跑一个 OS 线程，绑核。每个调度线程拥有一个每 CPU 的 `ProcessorState`，里面有：一个有界 ready queue（Vyukov MPMC 队列，生产者/消费者槽按 cache line 对齐）、一条用于异步 I/O 和定时器到期的 `io_uring` ring、一棵按 deadline 排序的 sleep tree，以及一个兼作唤醒门铃的 `eventfd`。所有携带 fiber 的操作（提交一次 I/O、唤醒一个等待者、调度一个新 fiber）都尽可能在发起它的那个 CPU 上完成。当某个 CPU 的 ready queue 空了，调度线程会靠挂在 `eventfd` 上的常驻 `IORING_OP_POLL_ADD_MULTI` 醒来，跑一个服务循环：排空自己的 CQ ring、处理已到期的 sleep、并寻找可偷的工作。

{{< figure src="/images/posts/clickhouse/blog-0836-silk/01-flow.svg" caption="Silk 的每 CPU 调度器结构：fiber 操作尽量落在发起它的 CPU 上，只有本地队列干涸时才靠 eventfd 门铃醒来去偷任务。" >}}

偷任务是拓扑感知的。启动时 silk 从 `/sys` 读出系统 CPU 拓扑，为每个 CPU 构建一张偷取候选表，按估算代价排序：先是超线程兄弟（约 1 微秒），然后是同 socket 的核（约 50 微秒），最后是跨 socket 的核（约 500 微秒）。一个 CPU 偷任务时，按代价顺序遍历候选表，每一档内随机打散以避免热点。这手法是对「NUMA 感知」调度器的具体实现：不只是「我们有各自的队列」，而是「我们知道从哪些 CPU 偷便宜，并优先从那偷」。

拓扑感知调度之外，silk 还有另一个重要的性能属性：**稳态运行时不做任何堆分配。** fiber 的栈来自初始化时 `mmap` 出来、此后永不释放的池子。`FiberFuture`、`IoFuture`、`SleepFuture` 和 `MultipleWaitState` 全部活在调用者的栈上；`waitForMultiple` 里那份 `outstandingCount` 记账之所以存在，正是因为状态在栈上、函数在所有在途信号完成之前不能返回。每个容器都是侵入式的：队列节点、挂起链表项、无锁栈挂钩、等待者表挂钩，全都是 **`Fiber` 对象自身的字段**，不是另外的分配。一个 fiber 可以同时挂在三个不同的容器里，而代价是 0 字节额外堆内存。`SleepFuture` 同理，它自带 `StackEntry` 和 `TreeEntry` 字段，分别用于取消队列和按 deadline 排序的树。初始化之后，热路径完全不做分配。不是「比其他库少」，是零。

我们随 silk 一起交付的最后一项重要性能属性，是它与 `boost::asio` 的对比：`boost::asio` 为每个异步操作做一次分配，C++20 stackless 协程也默认在堆上为每个协程帧分配，除非 HALO 触发（而在真实调度器下它通常不触发）。在生产级通用异步运行时里，「热路径零分配」这条属性几乎只属于为实时场景工程的系统：DPDK、Seastar，或者 Linux 内核自身的一部分。Silk 是刻意选择进入这个类别的，后果是它可以被部署在那些「分配器行为本身就是 SLA 一部分」的地方：内存压力下的查询执行、绕过内核的路径，或者延迟敏感的热循环——在那里，落在错误页面上的一个 `malloc` 就意味着错过 deadline。这正是一个高性能分布式数据库的所有关键热点。

## 有哪些设计取舍？{#what-are-some-of-the-design-choices}

**同步原语的形状是教科书式的。** `FiberFuture` 的打包状态模式、`FiberSequencer` 的 flat-combining 循环、`FiberMutex` 的加锁与标志竞态处理，每一个都是某个模式的规范实现——而这些模式出错的方式往往很微妙，做对的次数比做错的少。每一条内存栅栏都有配对的对手方。每次 CAS 都用必要的、不更强的最严格内存序。

**HALO 在承担生产负载的调度器里不会触发。** C++20 stackless 协程的标准卖点是「因为 HALO，所以零开销」。HALO 要求协程 handle 永不逃逸到调度器队列。每个真实调度器都违反这个条件，于是「零开销」的说法在调度器微不足道的合成 benchmark 里成立，在调度器承担真实负载的真实应用里破掉。

**park-then-wake 的竞态处理是吞吐的关键。** 每一个会挂起 fiber 的原语都是同一个形状：乐观地尝试操作；失败时置一个「有等待者」的标志；通过一个在 fiber 完全停驻之后才执行的回调来挂起它；在回调里把 fiber 注册成等待者，并重新检查是否有错过的唤醒。一旦你在 `FiberFuture` 里仔细读过一遍，futex、mutex 和 sequencer 读起来都会很快。

**整个同步层是一个模式。** 当你能在 700 行里实现六个同步原语——因为它们全是「打包状态 + 标志 CAS + 队列或表 + 会重新检查的挂起回调」的变体——你就找对了抽象。这个库的构建过程中，每个原语都是刻意建在前一个之上的。六个原语、两个模式、一份底层的挂起回调契约。

**公开 API 很小。** `FiberScheduler` 里总共八个动词：initialize、destroy、run、schedule、yield、suspend、enqueue/release waiters，以及那些 I/O 原语。头文件不到 400 行，读起来像 API 参考文档。stackful 相关状态被当作实现细节，而不是需要用户围绕它组合的东西。

**benchmark 是可复现的。** 每次比较都是同条件对同条件，每次运行都能用一条命令复现。silk 对 asio 的比较，是 silk 对 asio 的*更好*配置：打开 asio 的 `io_uring` 后端反而让它更慢，不是更快。silk 对 fio 的比较，是 silk 对 fio 的 `--ioengine=io_uring`，不是对 `psync`。

**运维工具和代码一样严肃。** 一个可用的 GDB 扩展，同时支持 x86_64 和 aarch64，frame 布局取自 Boost.Context 的汇编源文件。一个 BPF profiler，支持 on-CPU 与 off-CPU 采样，并按 capability 门控以支持非特权使用。一个 benchmark harness，为每类负载跑与参考工具的比较（网络 I/O 用 asio，文件 I/O 用 fio，TCP 延迟用 sockperf，HTTP 用 nginx）。GDB 扩展在 CTest 里有自己的集成测试。我们想交付一个在我们自己作者之外也有用的库。

**这是对 Photon 的 cache aliasing 反驳。** Photon 论文多年来作为「stackful fiber 很慢」的标准参考在流传。它测到的 13% 调度器层面 miss 率是「用 slab 分配栈」的产物、而不是 stackful fiber 本身的产物，而「池化 `mmap` 加 guard page 可以完全绕开它」这个论点，此前没有被以 silk 现在呈现的形式发表过。benchmark 支持它：silk 的每次 yield 成本在纳秒级，而不是一个「13% miss 率的运行时」会让你预期的微秒级。

## 好，但它不是完美的，对吧？{#ok-but-its-not-perfect-right}

虽然我们为自己写出来的东西感到骄傲，我们也承认局限与约束。

首先也是最重要的，Silk 只支持 Linux。它依赖 `io_uring`、`eventfd`、带 guard page 的 `mmap`、`rseq`，以及现代 Linux 的 capability 模型。没有为 macOS、Windows 或老内核准备的移植层。这是刻意的范围选择：目标是服务器级 Linux，而支持 kqueue 或 IOCP 会让面积翻倍，只为团队并不存在的用例。

第二，调度器是进程级单例，通过 `FiberScheduler` 的静态方法访问。没法在同一个进程里实例化两个互相隔离的调度器。这让 API 顺手，但排除了测试场景，以及像「一个调度器跑延迟关键工作、一个跑批处理」这样的高级用法。我们刻意把多调度器排除在库当前的范围之外，因为以后再补会是一次破坏性的 API 变更。

第三，fiber API 要求入口参数塞进 64 字节（`FIBER_PARAMETERS_SIZE`）。更大的载荷需要堆分配后按指针传入。这避免了常见情况下每 fiber 的分配抖动，但确实是真实约束，会在编译期通过 `static_assert` 暴露出来。

最后同样重要的，随库交付的 profiler 在当前形态下是一个通用的 on-CPU / off-CPU 采样 profiler。它有用，但还不会识别 fiber 身份——按 fiber 归因在我们的路线图上。架构基础已经就位：silk 知道每个线程上正在跑哪个 fiber（通过 `threadFiber` TLS），GDB 扩展已经演示了可以从外部遍历挂起的 fiber 栈，而 BPF profiler 的结构也便于增量添加探针。缺的是读取 TLS 的 BPF 程序更新，外加大概一两个挂在 suspend/resume 边界上的 USDT 探针。

## ClickHouse 会先在哪里用它？{#where-will-clickhouse-utilize-this-first}

虽然有很多位置可以靠 fiber 提升性能，第一个可能的目标是我们的[**分布式 cache**](https://clickhouse.com/blog/building-a-distributed-cache-for-s3)。它受网络约束、扇出很高，一条查询有可能碰到上百个 cache 节点。它对尾延迟敏感，而尾延迟正是决定查询延迟的东西。每个 cache 请求都能干净地映射到一个 fiber：扇入、做 `io_uring` 读、扇出、返回。它的 I/O 本来就是 `io_uring` 形状的，工作集由短命请求主导而不是长跑查询，所以 silk 的稳态零分配属性恰好在这里最显眼。我们预期最可见的收益在尾部：99 分位和 99.9 分位——在那两个点上，OS 调度器抖动和数千并发线程下的分配器停顿是主要贡献者，而 silk 的按 CPU 绑核与热路径零分配让内核和分配器都没有可畏缩的地方。我们在内部 benchmark 上已经看到这个形状：一万个并发的 S3 风格请求下，fiber 执行器的 99.9 分位比等价的线程池执行器好约 65%，即使中位吞吐相同、且两边瓶颈都在 MinIO。分布式 cache 是 silk 最先跑顺的地方；引擎的其余部分在另一条时间线上，每落一处集成我们都会写一篇。

## 还能在哪里看到更多？{#where-can-i-see-more}

Silk 发布在 [github.com/ClickHouse/silk](http://github.com/ClickHouse/silk)。仓库包含这个库、benchmark harness、GDB 扩展、BPF profiler，以及四份值得先打开的文档：[`docs/scheduler.md`](https://github.com/ClickHouse/silk/blob/main/docs/scheduler.md)、[`docs/sync.md`](https://github.com/ClickHouse/silk/blob/main/docs/sync.md)、[`docs/coroutines.md`](https://github.com/ClickHouse/silk/blob/main/docs/coroutines.md) 和 [`docs/perf.md`](https://github.com/ClickHouse/silk/blob/main/docs/perf.md)。本文里的每个 benchmark 都能从一份干净 checkout 复现。如果你在做 Linux 服务器级的 C++ 系统，而负载看起来像有严格尾延迟要求的高并发 I/O（分布式 cache、对象存储客户端、RPC 网格、HTTP 扇出），silk 已经处于「值得拿来踢两脚」的状态。读文档、跑 benchmark、提 issue。ClickHouse 跑得快，是因为它下面的每一层都很精确。Silk 是再下面的那一层，也正是我们需要的那一层。

最后，随着我们把 Silk 织进 ClickHouse，我们会写更多关于它如何提升性能的文章。请保持关注！

---

## Get started today

想看看 ClickHouse 在你自己的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[Sign up](https://console.clickhouse.cloud/signUp?loc=blog-cta-1103-get-started-today-sign-up&utm_blogctaid=1103)

---

## 总结

- **判断标准是「在途请求的成本」而不是「单次计算的成本」。** 引擎里凡是 I/O 密集、高并发、由 99/99.9 分位决定的路径（对象存储、分布式 cache、副本协调、HTTP 扇出），都适合换成 fiber；而长时间做 CPU 计算、能把每线程开销摊薄到数百万行的查询执行，继续用线程反而更合适。两套模型并存是设计，不是过渡状态。
- **stackful 相对 stackless 的关键差别是「不传染」。** 协程要求整条挂起路径都标 `co_await`，而且 HALO 在一 handle 逃逸到调度器队列时就不再成立；fiber 则让任何普通函数都能 yield。代价是栈必须自己管——Silk 用池化 `mmap` + guard page 来解决，也顺带消掉了 Photon 论文里那 13% 的 cache aliasing 前提。
- **零分配不是优化项，而是可部署性约束。** 稳态零堆分配意味着在内存压力、内核旁路、延迟敏感热循环里不会因为一次 `malloc` 撞上缺页而错过 deadline。要做到这点，所有容器都得是侵入式的——队列节点、挂起项、等待者挂钩都是 `Fiber` 自己的字段。
- **偷任务的收益全在「按拓扑定价」。** 超线程兄弟 1 微秒、同 socket 50 微秒、跨 socket 500 微秒，差了两个数量级；按代价排序遍历、档内随机打散，才是「NUMA 感知」的实质，仅仅「每核一条队列」并不够。
- **容易踩的坑：** 它是 Linux-only 且调度器是进程级单例，所以不能在一个进程里跑「一个调度器给延迟关键工作、一个给批处理」；fiber 入口参数上限 64 字节，超了会在编译期被 `static_assert` 拦下；profiler 目前还不按 fiber 归因，排查挂起 fiber 得靠 GDB 扩展。
- 一句话概括：Silk 把「一个在途 I/O 的成本」从内核线程降到了一个栈指针，代价是把可移植性和多调度器灵活度交了出去。
