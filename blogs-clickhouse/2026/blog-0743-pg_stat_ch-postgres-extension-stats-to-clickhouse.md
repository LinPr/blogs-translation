# pg_stat_ch：把每一条指标都导出到 ClickHouse 的 PostgreSQL 扩展

> 原文标题：pg_stat_ch: a PostgreSQL extension that exports every metric to ClickHouse
> 原文链接：https://clickhouse.com/blog/pg_stat_ch-postgres-extension-stats-to-clickhouse
> 发布日期：2026-02-13
> 原文作者：Kaushik Iska

---

## 核心要点

- [**pg_stat_ch**](https://github.com/ClickHouse/pg_stat_ch) 以 Apache 2.0 开源，支持 PostgreSQL 16 到 18：它把每一次查询执行变成一条**固定约 4.6KB** 的事件，流式写入 ClickHouse。
- 事件包含 **45 个字段**（计时、buffer I/O、WAL、CPU 与 JIT、错误详情、客户端上下文）；查询文本上限 **2KB**，超出部分截断但保留 `query_id` 指纹。
- 热路径成本被压到一次 `memcpy` 进共享内存环形缓冲区；后台 worker **每秒**排空最多 **1 万条**事件，用 native 二进制协议 + LZ4 写入 ClickHouse——**所有聚合都在 ClickHouse 做，不在 Postgres 做**。
- 吞吐代价实测：pgbench TPC-B（scale 10、32 客户端、8 线程）下 TPS 从 **41,309 降到 36,656**、平均延迟从 **0.775ms 升到 0.873ms**，约 **11%**；而 CPU 时间开销仅约 **2%**，差额来自入队锁的竞争放大。
- 压缩比惊人：7.7M 条事件（约 35GB 原始结构体）压到 **426MB**，约 **83:1**；折算到 10K QPS 的真实负载，每月存储约 **930GB**、成本约 **74 美元/月**（S3 冷层约 19 美元/月）。
- 设计上**主动放弃背压**：队列溢出的新事件直接丢弃，导出失败的事件也不重入队——因为一条 `10ms` 的停顿就会把 5 万 QPS 系统的 p99 从 5ms 推到 15ms。

## 导读

大多数 Postgres 可观测性工具都停在「聚合后的计数器」这一层，你能看到某条语句总共花了多少时间，但回答不了「昨天下午两点到三点之间发生了什么变化」。pg_stat_ch 换了个思路：不做聚合，只做采集，把每一次查询执行作为独立事件搬进 ClickHouse，让时间序列分析、百分位、错误追踪这些事在列存引擎里完成。这篇文章值得读的地方不在功能清单，而在取舍——为什么事件必须定长、为什么缓存行要手工对齐、为什么宁可丢数据也绝不做背压、为什么用 native 协议而不是 HTTP。读完你大概能判断这套东西适不适合自己的 Postgres 集群，以及那 11% 的吞吐代价从哪来。

---

我们正在开源 [**pg_stat_ch**](https://github.com/ClickHouse/pg_stat_ch)：一个 PostgreSQL 扩展，它把每一次查询执行变成一条固定大小、约 4.6KB 的事件，并流式送入 ClickHouse。

事件进入 ClickHouse 之后，你就能像用 APM 那样切片、下钻查询行为：随时间变化的 p50 到 p99 延迟、按运行时间排序的 top 查询、按应用分类的错误，以及跨越多天乃至多月历史的「下午两点到三点之间到底变了什么」。

它是开源的，Apache 2.0 许可，支持 PostgreSQL 16 到 18。想试试的话，[照着 quickstart 走一遍](https://github.com/ClickHouse/pg_stat_ch?tab=readme-ov-file#quickstart)。

这篇文章会讲清它在内部如何工作、我们做了哪些权衡，以及它跟现有扩展相比处在什么位置。

## 为什么要做 pg_stat_ch？

今年一月我们发布了 [Postgres managed by ClickHouse](https://clickhouse.com/cloud/postgres)。我们需要了解自己托管的集群运行得怎么样，也希望把同等程度的洞察提供给客户。

ClickHouse 这个我们最广为人知的分析型数据库，自带一系列内部系统表，收集服务器内发生的一切。它本身就是为分析而建，所以你可以直接在 ClickHouse 里分析自己的 ClickHouse 使用情况。ClickHouse Cloud 的托管服务依赖这套机制，我们的客户也一样。

Postgres 开箱没有这种程度的自省能力，也不是为分析而建的。所以我们想要一种方式，既能拿到关于 Postgres 内部发生了什么、同等细节的数据，又能有同等水平的分析能力去处理它。[下面有例子，展示用 pg_stat_ch 能拿到什么样的洞察](https://clickhouse.com/blog/pg_stat_ch-postgres-extension-stats-to-clickhouse#what-you-can-actually-do-with-raw-events)。

我们经常使用 [pg_stat_statements](https://www.postgresql.org/docs/current/pgstatstatements.html)、[pg_stat_monitor](https://github.com/percona/pg_stat_monitor) 和 [pg_tracing](https://github.com/DataDog/pg_tracing) 这类扩展，它们覆盖了问题的一部分，但我们有三个它们没有覆盖的核心目标：

* 捕获 PostgreSQL 集群做的一切：每一条 SELECT、INSERT、DDL，乃至失败的查询。

* 把事件送往外部分析系统。

* 给 PostgreSQL 带来的开销尽可能小。

我们还没有把 pg_stat_ch 投入生产，但正把它作为 ClickHouse 托管 Postgres 工作的一部分积极推进到那一步。今天它会把每查询事件流式写入 ClickHouse，查询文本上限 2KB，且尚未支持执行计划捕获。

如果你在大规模运营 PostgreSQL，我们很想听你的反馈；等它逐步硬化，我们也会持续分享学到的东西。

---

## 30 秒讲清架构

在内部，pg_stat_ch 做尽可能少的工作：热路径上它只是把数据 [memcpy](https://en.cppreference.com/w/cpp/string/byte/memcpy.html) 进一个共享内存环形缓冲区。一个后台 worker 每秒醒来一次，把缓冲区里的内容批量打包，用 ClickHouse 的 native 二进制协议配合 LZ4 压缩刷出去。

![pg_stat_ch 架构图](https://clickhouse.com/uploads/Logo_Architecture_Diagrams_for_pg_stat_ch_Release_Blog_1365_Open_e095fb2920.png)

PostgreSQL 每执行一条语句——无论是 SELECT、INSERT、DDL，还是因语法错误而失败的查询——`pg_stat_ch` 都会把它记录成一条固定大小的事件。每条事件包含 45 个字段，覆盖计时、buffer I/O、WAL、CPU 与 JIT 统计、错误详情以及基本的客户端上下文。

接着 backend 做一次快速的拷贝，把事件放进共享内存环形缓冲区，然后继续干活。每秒一次，后台 worker 排空最多 10,000 条事件，把它们打包成一个列式 block，用 LZ4 压缩，再通过 native 二进制协议发给 ClickHouse。

在 ClickHouse 一侧，原始事件落进 [`events_raw` 表](https://github.com/ClickHouse/pg_stat_ch/blob/main/docker/init/00-schema.sql)，四个物化视图把它们预聚合成可以直接查询的看板：

| 视图 | 作用 |
| :---- | :---- |
| events_recent_1h | 滚动 1 小时的副本，回答「此刻正在发生什么」 |
| query_stats_5m | 5 分钟分桶，用 quantilesTDigest 算 p95/p99 |
| db_app_user_1m | 按 database/app/user 归因负载，1 分钟粒度 |
| errors_recent | 滚动 7 天窗口内的每一条错误，含完整上下文 |

这里最关键的一点是：**所有聚合都发生在 ClickHouse，不在 PostgreSQL。** Postgres 采集事件并推出去，ClickHouse 负责压缩、存储并回答分析查询。

![pg_stat_ch 的数据通路：Postgres 侧只做定长事件采集与环形缓冲区 memcpy，后台 worker 每秒批量出队、以列式块 + LZ4 送入 ClickHouse，再由四个物化视图增量预聚合。](/images/posts/clickhouse/blog-0743-pg_stat_ch-postgres-extension-stats-to-clickhouse/01-flow.svg)

## 工程决策

### 决策 1：定长事件

事件数据我们有两个选项：变长（按查询文本大小逐事件分配，就像 pg_stat_monitor 用 [PostgreSQL 的 DSA 分配器](https://tselai.com/pg-dsm-registry-allocations)那样），或者定长。

我们选了定长。memcpy 本身很快，真正的成本在于 LWLock 获取、名字解析（`get_database_name`、`GetUserNameFromId`、`GetClientAddress`），以及取 CPU 计时用的 `getrusage()`。[测得的开销见下文。](https://clickhouse.com/blog/pg_stat_ch-postgres-extension-stats-to-clickhouse#overhead-on-postgresql)

定长更大的优势是内存占用可预测，启动时就能算清楚：

```
queue_capacity = 65,536 events (default)
event_size     = ~4.6 KB
total memory   = 65,536 × 4.6 KB = 294.4 MB
```

你在 `shared_preload_libraries` 阶段就知道自己需要多少共享内存。队列容量与事件大小都是可配置项，可以按负载调节。

代价是：超过 2KB（或配置的事件大小）的查询文本会被截断。你仍然能拿到指纹（`query_id`）和全部 45 个指标。如果那条语句还在跑，可以拿 `query_id` 去 pg_stat_statements 里查完整文本。

### 决策 2：确保对 Postgres 的影响可以忽略

环形缓冲区是这个扩展里最热的数据结构。每个 backend 进程都往里写（生产者），只有一个后台 worker 从里面读（消费者）。在一台繁忙的 32 核机器上，这意味着潜在的数十个并发写者。

布局如下：

```
┌───────────────────────────────────────────┐
│ [Rarely changed]                          │
│   LWLock* lock                            │
│   uint32  capacity                        │
│                                           │
│ ─── CACHE LINE BOUNDARY (64 bytes) ───────│
│                                           │
│ [Producer-hot: many backends write]       │
│   atomic_uint64 head                      │
│   atomic_uint64 enqueued                  │
│   atomic_uint64 dropped                   │
│   atomic_flag   overflow_logged           │
│                                           │
│ ─── CACHE LINE BOUNDARY ──────────────────│
│                                           │
│ [Consumer-hot: bgworker reads/writes]     │
│   atomic_uint64 tail                      │
│   atomic_uint64 exported                  │
│                                           │
│ ─── CACHE LINE BOUNDARY ──────────────────│
│                                           │
│ [Stats: bgworker writes, anyone reads]    │
│   atomic_uint64 send_failures             │
│   TimestampTz   last_success_ts           │
│   TimestampTz   last_error_ts             |
│   char          last_error_text[256]      │
│   atomic_uint32 bgworker_pid              │
└───────────────────────────────────────────┘
```

各区块之间用 `PG_CACHE_LINE_SIZE` 填充，这是最关键的细节。如果没有这段填充，后台 worker 每次更新 `tail` 都会让每个生产者 CPU 核上包含 `head` 的那条缓存行失效。这就是**伪共享（false sharing）**——在多路系统上，一次访问可能付出 50–100ns。分隔之后，生产者核与消费者核各自操作独立的缓存行，互不干扰。

![环形缓冲区按访问模式切段：很少变化的头部、生产者热点区、消费者热点区、统计区，段间填充到缓存行边界，避免生产者的每次写入都让消费者的缓存行失效。](/images/posts/clickhouse/blog-0743-pg_stat_ch-postgres-extension-stats-to-clickhouse/02-layers.svg)

容量永远是 2 的幂（1,024 到 65,536），所以槽位寻址用位掩码（`index & (capacity - 1)`）而不是取模。热路径上少一条除法指令。

### 决策 3：不做背压

事件丢失只有两种可能，两种都是有意为之：

1. **队列溢出。** 环形缓冲区被填满的速度快于后台 worker 排空的速度。新事件被丢弃——生产者原子自增一个 `dropped` 计数器，然后以纳秒级返回。

2. **导出失败。** 后台 worker 出队一批，然后 ClickHouse 写入失败。这些事件就没了，我们不会重新入队。

另一条路是背压。那意味着当 ClickHouse 变慢或下线时，PostgreSQL 也会跟着有感觉，你的查询会变慢。**对我们来说，这是不可接受的。**

对一个每秒 5 万次查询的 OLTP 系统，如果 ClickHouse 打个嗝期间背压给每条查询加 10ms 停顿，p99 延迟就会从 5ms 变成 15ms。这会对 SLO 产生实质影响，用户一定察觉得到。为了监控付出这种代价并不划算。

这跟基于 UDP 的指标系统（[StatsD](https://www.etsy.com/codeascraft/measure-anything-measure-everything#:~:text=brag%20about%20them.-,Why%20UDP%3F,-So%2C%20why%20do), [DogStatsD](https://pkg.go.dev/github.com/DataDog/datadog-agent/cmd/dogstatsd?utm_source=chatgpt.com#section-readme:~:text=datadog/dogstatsd%3Alatest-,Why%20UDP%3F,-Like%20StatsD%2C%20DogStatsD)）背后的哲学一致：丢几个数据点，远好过影响你正在观测的系统。

**可观测性应该观测，而不是阻挠。**

丢弃计数可以通过随扩展提供的 `pg_stat_ch_stats()` 函数看到，你可以据此监控溢出并调节 `queue_capacity`。实际上，在 1 秒刷写间隔、1 万条批量大小的配置下，你需要持续 65K QPS 且 ClickHouse 完全卡死，才会开始丢弃。

### 决策 4：把锁竞争降到最低

入队路径用三级结构来压低锁竞争：

![pg_stat_ch 入队路径](https://clickhouse.com/uploads/Dark_Mode_New_Diagram_0807f482fc.png)

1. **第一步**是安全阀。只用原子操作检查是否溢出。如果环满了，丢弃事件并立即返回。溢出处理全程不取锁。

2. **第二步**是常规路径。我们尝试以非阻塞方式拿 [LWLock](https://doxygen.postgresql.org/lwlock_8h_source.html)。没有竞争时，入队看起来就像最朴素的设计：取锁、memcpy 进槽位、推进 `head`、放锁。

3. **第三步**让它在大量 backend 同时运行时（比如 32 个以上）还能扩展。与其让每个 backend 为每条查询去争同一把排他锁，不如让每个 backend 把事件先攒在进程本地的小缓冲区里，每个事务刷一次。在 TPC-B 上，每个事务大约 5 条查询，这个设计把锁获取次数从约 15 万次/秒降到约 3 万次/秒，大约 5 倍。

那个进程本地缓冲区放在静态 [BSS](https://en.wikipedia.org/wiki/.bss) 段里，每个 backend 约 37KB（8 条事件 × 约 4.6KB）。pg_stat_ch 还注册了一个 [`on_shmem_exit`](https://doxygen.postgresql.org/ipc_8h.html) 处理器，在 backend 退出时把剩下的内容刷出去——即便某个 backend 在事务中途退出，已缓冲的事件也会被导出。

### 决策 5：native 协议配 LZ4

我们用 clickhouse-cpp（静态链接进扩展的 .so）走 ClickHouse 的 native 二进制协议，而不是 HTTP。三个理由：

1. **LZ4 块压缩**——每秒要送数千条事件时，这对降低带宽至关重要

2. **列式编码**——数据按列发送，ClickHouse 可以直接摄取，不需要行转列的转置

3. **类型安全的二进制编码**——没有 JSON 解析开销

我们把 clickhouse-cpp 客户端编译成静态库放进扩展。这让部署变简单：除了 PostgreSQL（以及可选的 OpenSSL）之外没有额外的运行时依赖。代价是体积——静态链接把扩展推到 20MB 以上，但只要能让「在我机器上是好的」这类意外更少，我们接受这个权衡。

我们特意把 socket 超时设成 30 秒。后台 worker 仍然需要响应 PostgreSQL 的信号，尤其是在 `DROP DATABASE` 这类操作期间（通过 `procsignal_sigusr1_handler`）。如果用无限超时且到 ClickHouse 的网络卡住，我们可能把 `DROP DATABASE` 一直挂到 socket 解开为止，这不可接受。

## 我们如何挂进 PostgreSQL

PostgreSQL 给扩展提供了若干 hook。pg_stat_ch 接入这些 hook，在 Postgres 拆掉我们需要的那部分状态之前，于正确时机采集正确的数据。下面是我们用到的 hook、在每个 hook 里做什么，以及为什么放在那里。

| Hook | pg_stat_ch 做什么 | 为什么在这里？ |
| :---- | :---- | :---- |
| ExecutorStart | 记录 `query_start_ts`、通过 `getrusage()` 取 CPU 基线、启用 `INSTRUMENT_ALL` | 需要在任何工作开始**之前**有一个时间零点参考。如果不在这里启用插桩，Postgres 根本不会采集 buffer/WAL/计时统计。 |
| ExecutorRun | 增加/减少嵌套层级（用 `PG_FINALLY` 保证异常安全） | 跟踪 CTE、子查询、函数调用的查询嵌套。否则嵌套查询的指标会渗进父查询。 |
| ExecutorFinish | 同样的嵌套层级跟踪 | AFTER 触发器在这里执行，而它可能跑嵌套查询——不跟踪就会破坏嵌套计数。 |
| ExecutorEnd | **主要采集点。** 收尾计时、计算 CPU 增量、提取全部 45 个字段、入队事件。 | 必须在 `standard_ExecutorEnd()` **之前**发生，因为后者会把 `estate`、`planstate`、`totaltime` 置空。 |
| ProcessUtility | 快照 buffer/WAL/CPU 计数器、执行、计算增量 | DDL/COPY/VACUUM 完全绕过执行器——没有 QueryDesc，也没有插桩。我们手工算增量。 |
| emit_log_hook | 捕获错误的 SQLSTATE、severity、消息文本 | 只靠执行器 hook 不可能做错误追踪。语法错误、权限拒绝、约束冲突——它们都到不了 `ExecutorEnd`。 |

所有 hook 都会链到前一个 hook 的值，所以 pg_stat_ch 能与 pg_stat_statements、auto_explain、pg_tracing 以及其他任何扩展共存。链式顺序遵循 `shared_preload_libraries` 的加载顺序。

![pg_stat_ch 的 PostgreSQL hook](https://clickhouse.com/uploads/Logo_Architecture_Diagrams_for_pg_stat_ch_Release_Blog_1365_Open_1_8cdff66547.png)

> 💡 **译注**：为什么非得挂到六个 hook、而不能只在 `ExecutorEnd` 里收一次数？因为「一次查询」在 Postgres 里并不是一个干净的执行区间：DDL 和 VACUUM 走 `ProcessUtility`，根本不进执行器；语法错误在解析阶段就失败，连 `ExecutorStart` 都没到；嵌套查询（CTE、子查询、函数内 SQL）会在执行器里递归进出。任何单点采集都会漏掉一整类事件。而 `ExecutorEnd` 必须排在 `standard_ExecutorEnd()` 之前调用，则是更硬的技术约束——后者会把 `estate`、`planstate`、`totaltime` 设为 NULL，之后再去读就是空指针。这正是「扩展开发者必须读懂执行器生命周期」的典型例子。

## PostgreSQL 上的开销

我们在一台 [AMD Ryzen AI MAX+ 395（16c/32t，64MB L3，128GB RAM）](https://frame.work/desktop)上对 PostgreSQL 18 跑 pgbench（TPC-B，scale factor 10，32 客户端，8 线程，30 秒），分别在启用与不启用 pg_stat_ch 的情况下测试。ClickHouse 跑在本地 Docker 里。

|  | TPS | 平均延迟 |
| ----- | ----- | ----- |
| 不启用 pg_stat_ch | 41,309 | 0.775 ms |
| 启用 pg_stat_ch | 36,656 | 0.873 ms |
| 开销 | ~11% | ~11% |

在 36.6K TPS 下，pg_stat_ch 在 30 秒内捕获了 **770 万条事件**，**零丢弃**（`queue_capacity=4M`、`flush_interval=100ms`、`batch_max=100K`）。每个数字都是连续两次运行的平均值。

火焰图如下：

![带 pg_stat_ch 的 pgbench 火焰图](https://clickhouse.com/uploads/image2_c36d949269.png)

我们还用 perf record 配合 DWARF 调用图对 8 个 backend 做了 10 秒采样：

```
Overhead Component                    % of CPU
──────────────────────────────────────────────────
Enqueue (try-lock fast path)            0.94%    ← was 2.32% before batching
  Batch flush (XactCallback → batch)    0.54%    ← new: amortized lock path
BuildEvent (QueryDesc → struct)         0.33%
ProcessUtility overhead                 0.08%
InstrAlloc (enable instrumentation)     0.05%
Nesting tracking (Run + Finish)         0.05%
──────────────────────────────────────────────────
TOTAL pg_stat_ch CPU overhead          ~2.0%
```

所以 pg_stat_ch 实测的 CPU 开销约为 2%。基准里看到的约 11% TPS/延迟开销，来自入队锁上的竞争放大。这个 pgbench TPC-B 场景是亚毫秒级的超短事务、高并发，因此哪怕一小段串行化也可能折算成明显的 TPS 下降。

在[非阻塞尝试 + 本地批处理](https://clickhouse.com/blog/pg_stat_ch-postgres-extension-stats-to-clickhouse#decision-4-minimize-lock-contention)这次改动之前，pg_stat_ch 对每条查询都要获取入队 LWLock。在这个负载下那把锁成了热点，TPS 下降约 24%。非阻塞尝试 + 本地批处理把它降到约 11%：backend 现在先尝试非阻塞入队，如果锁有竞争就把事件缓冲在本地、每个事务刷一次。TPC-B 每个事务约 5 条查询，这把锁获取次数从约 15 万次/秒降到约 3 万次/秒（5 倍），显著减少了竞争。

这也解释了约 2% 的 CPU 开销与约 11% 的 TPS 开销之间看似矛盾的现象。2% 是花在 pg_stat_ch 代码本身的时间（构造事件、入队快路径、批量刷写），不含锁竞争的连带效应。剩下的差额是围绕共享入队路径的锁竞争与调度效应损失的时间，它表现为吞吐下降，而不是扩展里花掉的 CPU 时间。

32 客户端的 TPC-B 大概是这种效应的最坏情况；我们预期大多数真实负载受到的影响更小。发布后不久我们会公布更具代表性负载的数字，以量化锁压力较低时的开销。

## ClickHouse 里的存储与压缩

每个 `PschEvent` 在 PostgreSQL 共享内存里都是定长的。我们把 770 万条 pgbench 事件送到 ClickHouse，并测量了实际磁盘占用：

```
7.7M events × ~4.6KB ≈ 35 GB as raw structs
ClickHouse compressed:     426 MB
compression ratio:         ~83:1 (from raw event size)
bytes per row:             ~36 bytes compressed
```

按列拆解可以看出压缩收益来自哪里：

| 列 | 压缩后 | 压缩比 | 字节/行 |
| :---- | :---- | :---- | :---- |
| query（文本） | 119 MB | 5.6:1 | 10.0 |
| ts_start | 44 MB | 2.2:1 | 3.7 |
| cpu_user_time_us | 33 MB | 2.9:1 | 2.8 |
| duration_us | 32 MB | 3.0:1 | 2.7 |
| query_id | 30 MB | 3.2:1 | 2.5 |
| db | 317 KB | 230:1 | ~0 |
| username | 440 KB | 221:1 | ~0 |
| app | 440 KB | 221:1 | ~0 |

低基数字符串（`db`、`username`、`app`）几乎压没了——字典编码把它们降到每行几个 bit。`query` 列以 119MB 占主导，但 pgbench 只有寥寥几种不同的查询文本、重复上百万次，所以它也能压到 5.6:1。

真实负载的查询更多样，压缩表现会不同——`query` 列会更大，但低基数列仍然接近零。结论不变：几个月的查询遥测占用的空间小得令人意外。

对 10K QPS 的真实负载，我们预计存储成本在每月 100 美元以下：

```
events per day:       10,000 × 86,400 = 864M
raw event size:       864M × 4.6KB ≈ 4 TB/day
at 36 bytes/row:      864M × 36 = ~31 GB/day
monthly storage:      31 × 30 = ~930 GB/month

cloud block storage:  ~$0.08/GB/month = ~$74/month
S3-backed cold tiers: ~$0.02/GB/month = ~$19/month
```

考虑到它能提供的洞察深度，我们认为对一个 10K QPS 的负载来说这相当合理。

---

## 用原始事件到底能做什么

把每查询的原始事件放进 ClickHouse 之后，你就能问出聚合式系统根本回答不了的问题。以下是几条真实查询：

**找出造成缓存未命中的具体查询：**

```sql
SELECT
    query_id,
    any(query) AS sample_query,
    count() AS executions,
    avg(shared_blks_read) AS avg_physical_reads,
    sum(shared_blks_read) AS total_physical_reads
FROM events_raw
WHERE ts_start > now() - INTERVAL 24 HOUR
  AND shared_blks_read > 1000
GROUP BY query_id
ORDER BY total_physical_reads DESC
LIMIT 20;
```

**展示最昂贵的查询及其百分位分布：**

```sql
SELECT
    query_id,
    any(query) AS sample_query,
    count() AS executions,
    round(100 * sum(duration_us) / (
        SELECT sum(duration_us)
        FROM pg_stat_ch.events_raw
        WHERE ts_start > now() - INTERVAL 24 HOUR
    ), 2) AS pct_runtime,
    count() AS cnt,
    round(sum(duration_us) / 1e6, 2) AS total_seconds,
    round(quantile(0.50)(duration_us) / 1000, 0) AS p50_ms,
    round(quantile(0.90)(duration_us) / 1000, 0) AS p90_ms,
    round(quantile(0.99)(duration_us) / 1000, 0) AS p99_ms
FROM pg_stat_ch.events_raw
WHERE ts_start > now() - INTERVAL 24 HOUR
GROUP BY query_id
ORDER BY sum(duration_us) DESC
LIMIT 20;
```

它能在很大的回溯窗口上给出关于 Postgres 数据库健康度的重要细节，几秒钟内跑完你全部历史洞察——这要感谢 ClickHouse。

事实上，ClickHouse 让一些真正有意思的查询成为可能。我们现在能看到 pgbench 基准测试期间哪条查询跑得最多。不是查询的*类型*，而是***确切***的那条查询：

```sql
SELECT
    query,
    cmd_type,
    count(*) AS c
FROM events_raw
WHERE (query_id > 0) AND (cmd_type != 'UTILITY') AND (cmd_type != 'SELECT')
GROUP BY
    query,
    cmd_type
ORDER BY c DESC
LIMIT 5

Query id: abfc5785-48d8-4111-bfb9-2696a010a6d3
┌─query────────────────────────────────────┬─cmd_type─┬──c─┐
│ UPDATE pgbench_branches SET bbalance...  │ UPDATE   │ 26 │
│ UPDATE pgbench_branches SET bbalance...  │ UPDATE   │ 26 │
│ UPDATE pgbench_branches SET bbalance...  │ UPDATE   │ 26 │
│ UPDATE pgbench_branches SET bbalance...  │ UPDATE   │ 26 │
│ UPDATE pgbench_branches SET bbalance...  │ UPDATE   │ 25 │
└──────────────────────────────────────────┴──────────┴────┘
5 rows in set. Elapsed: 10.268 sec. Processed 63.33 million rows, 3.43 GB (6.17 million rows/s., 333.55 MB/s.)
```

物化视图也能处理这件事。[\*State() / \*Merge() 模式](https://clickhouse.com/docs/sql-reference/aggregate-functions/combinators#-state)意味着聚合是增量维护的——看板不需要重扫原始数据：

```sql
CREATE MATERIALIZED VIEW query_stats_5m TO query_stats_5m_target AS
SELECT
    toStartOfFiveMinutes(ts_start) AS bucket,
    db, query_id, cmd_type,
    countState()                                    AS calls,
    quantilesTDigestState(0.95, 0.99)(duration_us)  AS duration_quantiles,
    sumState(shared_blks_hit)                       AS total_shared_blks_hit,
    sumState(shared_blks_read)                      AS total_shared_blks_read
FROM events_raw
GROUP BY bucket, db, query_id, cmd_type;
```

看板查 `query_stats_5m`，下钻查 `events_raw`。两者始终是最新的。

用这些，我们可以搭建监控看板来跟踪需要了解的东西：

![用 pg_stat_ch 监控 Postgres 的 ClickHouse Cloud 看板](https://clickhouse.com/uploads/postgres_dashboard_4d510ac57a.png)

## 与其他扩展的比较

Postgres 指标采集领域已经有几个好工具，它们解决的是有重叠但不同的问题。

### pg_stat_statements

[pg_stat_statements](https://www.postgresql.org/docs/current/pgstatstatements.html) 是每个 DBA 都熟悉的基线。

它不需要额外基础设施，保存完整查询文本，且经过十多年实战检验。如果你只需要基本的「按总时间排序的 top 查询」，别的都不要，那它很完美。

它没为我们解决的是：时间序列分析（事件带时间戳）、百分位（不只是 mean/min/max）、错误追踪（SQLSTATE + 消息 + severity）、以及无限期保留。如果你要回答「昨天下午两点到三点之间变了什么」，pg_stat_statements 不是答案。

两者使用相同的 `query_id` 指纹，所以天然可以关联，你也可以两个都跑。

### pg_stat_monitor

Percona 的 [pg_stat_monitor](https://docs.percona.com/pg-stat-monitor/) 是这个方向上最有野心的扩展。它在 pg_stat_statements 之上加了时间分桶直方图、查询计划捕获、错误追踪和客户端 IP 追踪。

pg_stat_monitor 包含查询计划捕获，而 pg_stat_ch 还没有——这是最大的单项功能差距。另外：没有外部依赖，`CREATE EXTENSION` 之后就完事了。

不过 pg_stat_ch 有无限期保留（pg_stat_monitor 在 N 个共享内存桶之间轮转——最多几小时）、原始事件粒度而非预聚合分桶、更低的热路径开销（memcpy 对比每查询的哈希表查找 + 更新），以及 ClickHouse SQL 在临时分析上的全部能力。还有 ClickHouse 压缩：一条典型事件在磁盘上压到约 100–200 字节，而它在 Postgres 共享内存里是约 4.6KB。

### pg_tracing

[pg_tracing](https://github.com/DataDog/pg_tracing) 为每条查询生成 OpenTelemetry span，包括针对单个计划节点（SeqScan、HashJoin 等）、触发器和并行 worker 的子 span。它为 PostgreSQL 加上分布式追踪。

这些扩展解决不同的问题：pg_tracing 回答「*这条特定查询*为什么慢」（是 HashJoin？IndexScan？还是某个触发器？），而 pg_stat_ch 回答「哪些查询慢、它们随时间如何变化」。

同样，你可以两个都跑：pg_stat_ch 做全集群可观测性与告警，pg_tracing 在 pg_stat_ch 提示某处异常时做单条慢查询分析。

### OpenTelemetry Collector

[OTel Collector 的 PostgreSQL Receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/receiver/postgresqlreceiver/README.md) 是一个外部抓取器，按可配置间隔轮询 `pg_stat_*` 视图。

如果你已经有 OTel 管道，它能很轻松地插进去，不用太多重新配置。它还采集 pg_stat_ch 没有的系统级指标（连接数、锁、复制延迟）。

然而，一个 10 秒间隔的外部抓取器永远无法捕获单次查询执行。它只能看到预聚合的计数器增量。如果你需要知道「3:00:00 到 3:00:05 之间执行了哪些查询」，只有进程内扩展能告诉你。

---

## 下一步

我们正在积极开发：

* **查询计划捕获**：把执行计划作为独立事件存储

* **采样支持**：面向无法承担全量采集的极高吞吐系统

* **[ClickStack](https://clickhouse.com/clickstack) 与 Grafana 看板模板**：面向常见模式的预置看板

* **生产硬化**：压力测试、边界情况、更多版本覆盖

pg_stat_ch 也天然与 [pg_clickhouse](https://clickhouse.com/blog/introducing-pg_clickhouse) 搭配，那是我们从 PostgreSQL 查询 ClickHouse 的扩展。用 pg_stat_ch 推送遥测，再用外部表查回来，全程不离开 psql。

我们很想听你的反馈。如果你在生产环境跑 PostgreSQL 并在意可观测性，试试 pg_stat_ch，告诉我们哪些好用、哪些坏了。来我们的[社区 Slack](https://clickhouse.com/slack) 聊聊！

## 试用统一数据栈

ClickHouse + Postgres 已经成为可规模化应用的统一数据栈。随着 Managed Postgres 在 ClickHouse Cloud 中可用，这个数据栈已经是一个第一天就该做的决定。

[注册](https://clickhouse.com/cloud/postgres?loc=blog-cta-62-try-the-unified-data-stack-get-access&utm_blogctaid=62)

---

## 总结

- **定位很清晰：pg_stat_ch 是采集器，不是分析器。** PostgreSQL 侧只做定长事件捕获与 memcpy，聚合、百分位、保留期全部交给 ClickHouse——这也是它能做到「无限期保留 + 原始粒度」的原因。
- **代价账要分开算。** CPU 开销约 2%，但吞吐开销约 11%（TPC-B 最坏情况），差额来自入队锁竞争。上生产前先用自己真实的负载复测，短事务高并发场景的损耗会比长查询场景大。
- **丢数据是设计而非缺陷。** 队列溢出与导出失败都会静默丢事件，换来的是 ClickHouse 故障永远不会反噬 PostgreSQL。若不能接受丢点，得先改掉这个前提，而不是调大 `queue_capacity`。
- **内存预算可以精确规划。** 默认 65,536 × 约 4.6KB ≈ 294MB 共享内存，在 `shared_preload_libraries` 时就要定下来；再加上每个 backend 约 37KB 的 BSS 缓冲。
- **压缩比决定了这套方案的经济性。** 83:1 的整体压缩让 10K QPS 的月存储落到约 930GB、约 74 美元；低基数列（db/username/app）能压到 200 倍以上，真正的成本中心是 `query` 文本列。
- **接口兼容性没问题，但功能仍有缺口。** 与 pg_stat_statements / pg_tracing 靠 hook 链共存、共用 `query_id` 指纹，可以并行部署；但计划捕获、采样这两项还没做，重度依赖执行计划分析的团队暂时还得留在 pg_stat_monitor + pg_tracing。
