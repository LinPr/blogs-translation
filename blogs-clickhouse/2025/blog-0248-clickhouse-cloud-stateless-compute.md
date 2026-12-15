# 不再需要磁盘：ClickHouse Cloud 无状态计算背后的架构

> 原文标题：No more disks: the architecture behind stateless compute in ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-stateless-compute
> 发布日期：2025-07-02
> 原文作者：Tom Schreiber

---

## 核心要点

- ClickHouse Cloud 的计算层现在**完全无状态**：计算节点不在本地存任何东西，没有同步、没有预热，拉起、跑查询、消失。
- 最后一块拼图是 **Shared Catalog**（由 Keeper 支撑的集中式、版本化元数据目录），它把数据库元数据从本地磁盘里摘了出来，让新的 Shared 数据库引擎成为纯内存引擎。
- 整个演进分四步：Stage 0 共享无（shared-nothing）本地盘 → Stage 1 **SharedMergeTree** 把数据搬进对象存储 → Stage 2 **分布式缓存 + userspace page cache** 把缓存解耦 → Stage 3 **Shared Catalog** 把元数据解耦。
- 元数据从「全局锁」改为**选择性失效 + Keeper 多写事务**：每类 DDL 只 bump 它依赖的那些对象的版本，冲突方因版本过期而失败并自动重取状态，从而在高并发下保持线性一致。
- 对象有了**分阶段生命周期**（INTENTION → CREATED → DROP_SCHEDULED → DROP_IN_PROGRESS），于是 DROP 不再依赖节点在线（宽限期默认 8 小时），并解锁了 UNDROP、跨库 RENAME 和原子 INSERT … SELECT。
- 同一套性能分层（Shared Catalog → 分布式缓存 → userspace page cache → 并行内存执行）现在也作用于 Iceberg / Delta Lake 等开放格式，原生表与数据湖走同一条执行路径。

## 导读

这篇文章回答的是「ClickHouse Cloud 怎么把计算节点变成完全无盘的」，但它真正的价值在于把这件事拆成了四个可以分别理解的历史阶段：先解耦数据、再解耦缓存、最后解耦元数据。每一阶段都标出了当时的具体瓶颈——本地盘、对象存储延迟、必须预先建库——以及新组件（SharedMergeTree、Replicated、分布式缓存、Shared Catalog）是怎么消掉它的。文中两段深挖分别讲并发 DDL 的一致性和带阶段的对象生命周期，这两块是「无状态」之所以能成立的真实原因。读完你不仅知道现在的架构长什么样，还能理解为什么 DDL 的原子性、DROP 的可靠性这类看似无关的特性，其实是同一套元数据设计带来的副产品。

> **TL;DR**
>
> ClickHouse Cloud 的计算现在完全无状态了。本文介绍让它成为可能的最后一块拼图：一个由 **Shared Catalog** 驱动的新内存数据库引擎，它消除了对本地磁盘的最后一点依赖。
>
> 我们会走过这一路是怎么来的、Shared Catalog 解锁了什么，以及它如何让无状态计算跑在任何东西之上，包括数据湖。

## 无状态计算，完成

ClickHouse Cloud 不再需要磁盘了。计算节点不在本地存任何东西。没有同步。没有预热。只有快速、弹性的无状态计算：拉起、执行你的查询、然后消失。

这不是原型。这就是现在。

自 2022 年 10 月[发布](https://clickhouse.com/blog/clickhouse-cloud-public-beta) ClickHouse Cloud 以来，我们一直在把计算层里最后一点本地状态刮掉。本文会带你逐阶段走过这段旅程，并说明我们是怎么抵达完全无状态计算的。

最后一块积木是一个 **Shared Catalog**，它把数据库元数据从磁盘上解耦出来。

这立即带来若干好处，后面我们会逐一展开：

* **新的 DDL 能力**，包括原子 INSERT … SELECT、跨库重命名、以及 UNDROP

* **更健壮的 DROP 操作**，不再依赖有活跃的计算节点

* **为快速、无需预热的开通而构建**，为低延迟的横向扩容、纵向扩容和快速唤醒打下基础

* **跨原生格式与开放格式的无状态计算**，包括 Iceberg 和 Delta Lake

这就是目前支撑 ClickHouse Cloud 部署的架构。

{{< figure src="/images/posts/clickhouse/blog-0248-clickhouse-cloud-stateless-compute/01-stages.svg" caption="四步演进：Stage 0 元数据与数据都在本地盘，Stage 1 把数据搬进对象存储，Stage 2 把热数据缓存移出计算节点，Stage 3 把元数据搬进 Shared Catalog，计算节点最终只剩 CPU 与内存。" >}}

让我们倒回到起点：每个节点把所有东西都存在本地。

## Stage 0：ClickHouse 的起点

ClickHouse 起步于经典的[共享无（shared-nothing）架构](https://en.wikipedia.org/wiki/Shared-nothing_architecture)，存储与计算紧密耦合。每个 server 在本地磁盘上存储并访问自己的数据，横向扩容通过[分片](https://clickhouse.com/docs/shards)实现。

下图展示了这种设置下查询处理是怎么工作的。

> 随着我们走过架构的每个阶段，我们会逐步改造这张图，直到抵达完全无状态、云原生的终态。

![Blog-shared_catalog.001.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_shared_catalog_001_7222d4b8f9.png)

**① DDL 语句与 catalog 查找：由 Atomic 数据库引擎处理**

在更早的 ClickHouse 版本里，DDL 语句和像 SHOW TABLES 或 SHOW CREATE TABLE 这样的元数据查询由 [Atomic 数据库引擎](https://clickhouse.com/docs/engines/database-engines/atomic)处理，它在 [20.10 版本](https://clickhouse.com/docs/whats-new/changelog/2020#clickhouse-release-v2010330-2020-10-28)成为默认（取代了更早的 `Ordinary` 引擎）。

Atomic 给每张表分配一个持久 UUID，把数据与名字解耦，从而实现安全、原子的 DDL 操作。它把所有元数据（定义保存为 .sql 文件）存在本地磁盘上，从而把每个计算节点都绑在了持久状态上。

*（图中未展示：在集群里，CREATE、DROP、ALTER、RENAME 这类 DDL 语句可以用 [ON CLUSTER](https://clickhouse.com/docs/sql-reference/distributed-ddl) 子句广播，通过 [Keeper](https://clickhouse.com/blog/clickhouse-keeper-a-zookeeper-alternative-written-in-cpp) 协调。这个机制把 DDL 命令追加到一个 DDL log/queue，并不绑定到任何特定的数据库引擎。然而 Keeper 并不存储完整的元数据状态，所以新节点加入时不会知道之前发生了什么，需要手工设置来重建表。）*

这在小型集群里工作良好，但让动态扩容变得困难。要走向无状态，我们必须去掉这个本地依赖。

**② 数据存储：由 MergeTree 表引擎处理**

与表数据本身相关的一切（插入、删除、更新）都由 [MergeTree 家族](https://clickhouse.com/docs/engines/table-engines/mergetree-family)的表引擎处理，它把磁盘上的数据组织成一组不可变的[数据 part](https://clickhouse.com/docs/parts)。

ReplicatedMergeTree 表引擎通过自动把数据[复制](https://clickhouse.com/docs/shards#what-are-table-replicas-in-clickhouse)到其他节点来实现高可用，复制过程通过 Keeper 里的一份复制日志协调。

**③ 内存内查询执行：使用操作系统 page cache**

对于 SQL SELECT 查询，所有必要的数据都完全在内存里处理。如果还没被缓存，就从本地磁盘读出来并透明地放进[操作系统 page cache](https://en.wikipedia.org/wiki/Page_cache)。从那里，数据被流式送入[查询引擎](https://clickhouse.com/docs/academic_overview#4-query-processing-layer)，并以[高度并行](https://clickhouse.com/docs/optimize/query-parallelism)的方式处理，充分利用 CPU 和内存带宽来达到最大性能。

这套设置在单机或小集群部署里是合理的，但把元数据和数据紧绑在本地磁盘上，在云里就成了瓶颈。为了打破这种耦合、支持无状态计算，我们必须重新思考 ClickHouse 在每一层如何管理元数据和数据。

但首先，让我们澄清一个支撑后面所有内容的基础概念。

## 元数据与数据是分别怎么管理的

在深入 ClickHouse Cloud 里无状态计算的演进之前，值得先澄清一个关键概念：**数据库引擎**与**表引擎**的区分。

* **[数据库引擎](https://clickhouse.com/docs/engines/database-engines)** 管理数据库和表的定义。它处理 CREATE、DROP、RENAME 这类 DDL 操作，并支撑 SHOW TABLES 这样的元数据查找。在集群里，取决于具体引擎，它还可能把 DDL 变更复制到其他节点。

* **[表引擎](https://clickhouse.com/docs/engines/table-engines)** 管理表的实际数据：数据怎么存、怎么建索引、怎么读、怎么写。这涵盖 INSERT、DELETE、UPDATE，以及对存储（本地或远端）的访问。

把元数据管理与数据存储解耦，能在每一层带来更大的灵活性、可扩展性和专门化。这种分离是 ClickHouse Cloud 架构的核心，在走向无状态计算的旅程中尤其关键。

正如我们将看到的，让计算完全无状态需要两侧同时创新：**解耦数据的表引擎**，以及**解耦元数据的数据库引擎**。

让我们逐阶段走过这段演进，分别解耦数据、缓存和元数据。

## Stage 1：用 SharedMergeTree 解耦数据

走向无状态计算的第一大步，是把数据存储从计算中分离出来。它始于 **SharedMergeTree**——一个面向对象存储的表引擎，以及 **Replicated**——一个简化了 bootstrap 的数据库引擎。

下面是每一层各自的贡献：

![Blog-shared_catalog.002.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_shared_catalog_002_2bf35d5d5d.png)

**① DDL 语句与 catalog 查找：由 Replicated 数据库引擎处理**

把存储与计算分离，使两者能独立扩缩。为了支撑 ClickHouse Cloud 里节点可随意加入或替换的弹性计算，我们在 21.3 版本引入了一个新的数据库引擎：**[Replicated](https://clickhouse.com/docs/engines/database-engines/replicated)**。它最早以实验性形态出现在 ClickHouse Cloud 之前，后来经过打磨并在云上达到生产可用。

Replicated 建在 Atomic 引擎之上，仍然把元数据以 .sql 文件形式存在本地，但同时会把 CREATE、DROP、RENAME 这类元数据变更通过写入 Keeper 的 DDL log 复制到各节点，而且是自动的、不需要 ON CLUSTER 子句。

*（注：Replicated 引擎使用 Keeper 里的 DDL log 复制元数据变更，图中为清晰起见省略了这一点。同样未展示的还有：表元数据会缓存到磁盘，而被访问的表元数据与数据库元数据都会通过操作系统 page cache 透明地缓存在内存里以便快速访问。）*

与之前那个简单、有长度限制的 DDL log 机制不同，Replicated 数据库引擎在 Keeper 里按数据库存储完整的元数据状态，让新节点能够（按预先创建好的数据库）完整地自我 bootstrap，无需进一步手工设置。

**② 表元数据访问：由 SharedMergeTree 表引擎处理**

表存储通过 [SharedMergeTree 表引擎](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates)与计算解耦，它通过 Keeper 里的一个表层元数据来协调对共享对象存储的访问。这一层记录每张表有哪些数据 part、以及对应文件在对象存储里的位置。

> **里程碑：** ClickHouse Cloud 发布时，我们是以 ReplicatedMergeTree 起步的。所有新服务早已使用 SharedMergeTree，而截至本文发布，所有存量服务也都已完成迁移。共享存储现在已是全面的基础。

**③ 共享表数据：存放在对象存储**

使用 SharedMergeTree 表引擎之后，表数据不再绑定本地磁盘。它被存放在共享对象存储里，持久、容量近乎无限、且任何计算节点都能访问。这带来了弹性伸缩、容错和运维简化，因为计算节点不再需要复制或管理数据的本地副本。

> **底层机制：** 为了交付用户期望的 ClickHouse 性能，我们远不止做基本的对象存储访问。系统会做**激进重试**、**把大对象切成并行 chunk**、并使用**带异步预取的多线程读**，一切都是为了**最大化吞吐与韧性**。*（关于读侧优化的更多内容，见演讲[让对象存储读取快 100 倍](https://youtu.be/gA5U6RZOH_o?si=uBS9EY_Q4VXSyVhw)。）*

**④ 查询加速：用 filesystem cache 隐藏对象存储延迟**

对象存储持久且可扩展，但访问延迟高。为了让查询不受这个延迟影响，ClickHouse Cloud 引入了本地 [filesystem cache](https://clickhouse.com/blog/building-a-distributed-cache-for-s3#stage-2-local-cache-on-cloud-compute-nodes)：数据从对象存储流出时，会被本地缓存以备复用。这层缓存与操作系统 page cache 协同工作，使重复查询能以内存速度执行。

**⑤ 查询执行：在内存里使用操作系统 page cache**

就像经典共享无 server 上一样，ClickHouse Cloud 完全在内存里处理数据。数据经操作系统 page cache 流进查询引擎，实现快速、并行的执行。

本地 filesystem 缓存加快了重复查询，但它只对执行这些查询的同一个计算节点有好处。而在弹性计算的世界里，绑在单个节点上的缓存已经不够了。

## Stage 2：用分布式缓存解耦缓存

把热数据缓存在查询引擎附近，是加速分析最有效的手段之一。但到目前为止在 ClickHouse Cloud 里，缓存都是本地进行的、绑定在特定计算节点上。要让缓存云原生化、弹性化，我们需要再往前一步。于是我们构建了分布式缓存。

下图展示了分布式缓存如何嵌入 ClickHouse Cloud 的架构，把热数据从计算中解耦，并使它能在所有节点间即时访问。

> 为了让每个阶段更容易跟上，我们用全彩标出新组件，把已经讲过的组件调暗。随着架构演进，你会看到这个模式在后续阶段继续沿用。

![Blog-shared_catalog.003.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_shared_catalog_003_5fbea01cb0.png)

**① 共享热数据：缓存在分布式缓存服务里**

[分布式缓存](https://clickhouse.com/blog/building-a-distributed-cache-for-s3)是一个共享的网络服务，把被访问过的表数据存放在专用缓存节点上。计算节点并行地从它取所需数据，避开对象存储的延迟，让先前缓存过的数据即便跨不同节点也能即刻复用。

**② 内存内执行：由 userspace page cache 加速**

本地 RAM 仍然是最快的一层，所以把热数据缓存在内存里对查询速度至关重要。由于 ClickHouse Cloud 的计算节点不再用本地磁盘做缓存、因而也不能依赖操作系统 page cache，我们引入了 [userspace page cache](https://clickhouse.com/docs/operations/userspace-page-cache)：一个内存层，用来缓存从分布式缓存读到的数据。

热数据缓存现在已完全从计算中解耦，但还剩下一个依赖：数据库元数据仍然活在本地磁盘上。要完成无状态架构，我们必须把那也重新设计。

> 💡 **译注**：为什么这里非得上 userspace page cache，而不能继续用操作系统的 page cache？区别在于「谁来兜住缺页」。OS page cache 的语义是「磁盘上的文件被映射进内存」，它的回写、淘汰、脏页管理都假设背后有一块块设备；而计算节点不再挂盘之后，背后是远端分布式缓存，缺页就得走网络。userspace page cache 把这个「取数据」的动作搬到进程内自己做，于是缓存可以跨节点共享、可以按查询优先级调度，也不受内核 page cache 淘汰策略的摆布——对 MySQL 这类内存占用固定的系统它是性能优化，对无盘架构它是必要条件。

## Stage 3：用 Shared Catalog 解耦元数据

**Replicated 数据库引擎**让在 ClickHouse Cloud 里弹性增加或替换计算节点变得更容易。节点可以自动 bootstrap 出「一个数据库里有哪些表」的视图。但它仍然不是完全云原生的：

* **绑在本地磁盘和手工编排上：** 元数据存在本地文件系统上，而且数据库必须在每个节点上预先创建。

* **脆弱的故障恢复：** 崩溃可能留下孤儿元数据或不一致的元数据。

* **缺少可扩展的 DDL 支持：** DROP 要求所有节点在线，而跨库 RENAME、原子 INSERT … SELECT 这类特性很难干净地实现，所以我们就没做。

因此，就像对待 SharedMergeTree 表引擎一样，我们回到画板前，设计了一个新的、云原生的、无状态的 [Shared 数据库引擎](https://clickhouse.com/docs/cloud/reference/shared-catalog#shared-database-engine)，由 [Shared Catalog](https://clickhouse.com/docs/cloud/reference/shared-catalog) 驱动。

在深入 Shared 数据库引擎和 catalog 怎么工作之前，下一张图展示它们如何嵌入更大的系统：把数据库元数据从本地磁盘解耦，从而实现真正无状态的计算节点：

![Blog-shared_catalog.004.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_shared_catalog_004_233b0fd1ce.png)

Shared 数据库引擎仍然负责 ① 处理所有 DDL 语句与 catalog 查找，只是现在由 Shared Catalog 而非本地文件支撑。

这一架构转变解锁了 Shared 引擎背后的下一条关键原则：完全无状态、无盘的计算。

**真正无状态：没有磁盘，也没问题**

由旧 Replicated 引擎管理的数据库元数据，是计算节点还需要本地磁盘的最后原因。新的 Shared 数据库引擎彻底去掉了这个依赖：它是一个纯内存引擎。至此，**计算节点完全不再需要磁盘，只需要 CPU 和内存**。

**集中式元数据：在 Keeper 里复制并版本化**

Shared 数据库引擎把所有数据库和表定义存在一个由 Keeper 支撑的集中式 *Shared Catalog* 里。它不写本地磁盘，而是维护一份在所有计算节点间共享的、*版本化*的*全局状态*。

每个节点只记录自己最后应用到的版本，启动时拉取最新状态——没有本地文件、没有手工设置，只有快速、一致的 bootstrap。

*（虽然图中未展示，元数据也会透明地缓存在内存里。这加速了 SHOW TABLES 或 DESCRIBE 这类元数据查询。我们会在下面「架构实战」动画那节再回来看这一点。）*

有了这个转变，ClickHouse Cloud 的计算变得真正无状态。而它带来的好处远不止无盘 bootstrap。

## Shared Catalog 解锁了什么

元数据现在集中化并版本化了，于是我们可以重新思考大规模下 DDL 该怎么工作。结果呢？一套新的协调模型与对象生命周期模型，解锁了：

1. **云规模的 DDL**，即便在高并发下也一样

2. **更健壮的删除，以及新的 DDL 操作**

3. **快速拉起与唤醒**，因为无状态节点现在启动时不再有磁盘依赖

4. **跨原生格式与开放格式的无状态计算**，包括 Iceberg 和 Delta Lake

下面我们逐一走过。

> **提醒：从这里开始会比较深**
>
> 接下来两节会深入 Shared 数据库引擎和 catalog 的实际工作原理，涵盖协调、一致性，以及我们不得不解决的各种刁钻边界情况。
>
> 如果你好奇底层魔法是怎么发生的，继续读，好好享受！
> 如果你只想看高层要点，可以[直接跳到后面](/blog/clickhouse-cloud-stateless-compute#3-provisioning-built-for-speed-and-getting-faster)，我们不会介意。

### 1. 通过细粒度协调实现云规模 DDL

它解锁的第一个能力是：**云规模的 DDL 协调**，即便在高并发和节点频繁变动的情况下也能成立。

#### 挑战：跨众多节点快速、一致地协调元数据

不同客户端可能并发地向不同节点发送 DDL 命令，因此系统必须维护一致的全局元数据状态——既对所有现有节点一致，也对任何加入的新节点一致（无论是纵向还是横向扩容）。这个协调必须 (1) 快、(2) 支持高并发。

一种直白的做法是全局锁：谁先拿到锁，谁就拉取最新元数据状态以避免冲突（比如重命名一个已被另一节点删掉的数据库），应用自己的 DDL 变更，然后释放锁。这么做是正确的，但它把所有 DDL 串行化了，[并非最优](https://youtu.be/ZOZQCQEtrz8?si=Ju6ac-8-w223CTCv&t=37)，也没满足「(1) 协调快」和「(2) 高并发」这两条。

#### 选择性失效：更聪明的方案

我们不使用全局锁，而是采用更聪明的做法：每一类 DDL 命令只让一小部分可能冲突的并发 DDL 失效——也就是那些可能冲突的——直到这些节点拉取并应用最新状态。

#### Keeper 如何在并发下保证正确性

Shared Catalog 让这一切成立的方式，是把所有 DDL 更新都过一遍 [Keeper](https://clickhouse.com/blog/clickhouse-keeper-a-zookeeper-alternative-written-in-cpp) 的共识算法，它保证写入[线性一致](https://en.wikipedia.org/wiki/Linearizability)。每个计算节点把自己的 DDL 变更作为一次[多写事务（multi-write transaction）](https://zookeeper.apache.org/doc/r3.4.3/api/org/apache/zookeeper/ZooKeeper.html#multi(java.lang.Iterable))提交。Keeper 确保总有一个节点的事务先被应用。如果另一个节点提交了冲突的变更，它的 multi-write 请求会因为引用过期的对象版本而失败。那个节点随后可以先拉取并应用更新后的状态。这就在不牺牲并发的前提下保证了正确性。

#### 架构实战

下面这个动画勾勒了我们的做法。它展示了 Shared Catalog 的全局状态，该状态存放在 Keeper 里。这个状态由三个主要的 Keeper 节点组成：

* `/uuids`：把 UUID 映射到对象元数据（例如 CREATE 查询、版本）

* `/names`：把对象名映射到 UUID（用于查找与重命名）

* `/replicas`：跟踪每个计算节点已应用的最新元数据版本

全局 DB 元数据状态的版本就是 `/uuids` 节点的 [Znode 版本](https://zookeeper.apache.org/doc/r3.4.6/zookeeperOver.html)。它是唯一的真相来源。

在 Shared Catalog 之上，你会看到三个计算节点，每个都有自己的本地内存 DB 元数据。这些节点订阅 catalog 变更，并通过 Keeper 基于 [watch](https://zookeeper.apache.org/doc/current/zookeeperProgrammers.html#ch_zkWatches) 的通知机制保持最新。

![_blog_animation01.gif](https://cms.clickhouse-dev.com:1337/uploads/blog_animation01_22ab77476b.gif)

**① 节点 3 收到并执行一条 DDL 命令**

节点 3 收到一条 DDL 命令，要在 `db2` 里创建表 `tbl`，其中一列 `val` 使用 DEFAULT 表达式，在插入时通过查找 `db1` 里已有的 `dic` 字典来计算。

要执行这条命令，节点 3 的 **DDL 执行线程**会发送一个 Keeper 多请求，它会：

* **② 校验依赖**：检查所有必需的对象（db1、dic、db2）存在且处于预期版本。如果另一个节点刚刚重命名或删除了其中之一，版本检查就会失败，操作会向用户返回错误。不过在此期间，节点会在后台拉取并应用更新后的元数据状态，所以如果用户重试，它已经准备好重跑这个操作。

* **③ bump 版本**：递增每个依赖对象的版本。这起到**细粒度锁**的作用：只有这条 DDL 命令触及的那些对象，版本会被递增。修改同样对象的其他节点会检测到版本不匹配并中止。全局状态的其他部分不受影响，从而支持高并发。

* **④ 应用变更**：把新表 tbl 写入全局状态，并递增全局元数据版本（例如从 5 到 6），同时通知所有其他节点（通过 Keeper watch 通知，见下文）。

**⑤ 后台线程在所有计算节点上更新状态**

每个计算节点都跑着一个**后台线程**，通过 Keeper 的 watch 机制监听变更。当它发现全局状态版本被 bump 了（例如从 5 到 6），它会：

* 从 Keeper 拉取新状态。
* 把变更合并进本地内存。
* 更新自己在 Keeper 里的 `/replicas` 版本，表示自己已是最新。

在我们的例子里，变更就是节点 3 做的，所以它不需要合并变更；只需要更新版本标记。

> **保证 DDL 跨节点可见**：[distributed_ddl_output_mode](https://clickhouse.com/docs/operations/settings/settings#distributed_ddl_output_mode) 设置控制 DDL 执行线程在应用变更之后（第 ④ 步）做什么。比如，它可以等到所有（或所有活跃的）计算节点都更新了本地元数据——也就是各自的后台线程完成了最后的更新步骤（⑤）——再向客户端返回成功。最长等待时间由 [distributed_ddl_task_timeout](https://clickhouse.com/docs/operations/settings/settings#distributed_ddl_task_timeout) 设置控制。

为简单起见，我们在第 ④ 步里略过了一些内部细节。每个对象都会经历一个由若干阶段构成的生命周期，比如「打算创建」→「已创建」，这些记录在对象的 stage 字段里（就像上面动画里勾勒的那样）。下一节我们会解释这种分阶段做法为什么重要、以及它解锁了什么。

### 2. 通过分阶段的元数据生命周期，实现可靠的删除与 DDL

Shared 数据库引擎引入了**分阶段对象生命周期**，这是一个新的内部机制，显式地跟踪每个对象的状态。它解决了老引擎把计算与元数据紧耦合所带来的那些长期问题：可靠删除、恢复、以及跨对象一致性。

先从删除说起。在更早的引擎里，删除与节点存活状态紧耦合：

* **MergeTree 表引擎：** 执行 DROP 命令的节点负责立即删除数据，因为数据存在本地磁盘上。

* **SharedMergeTree 表引擎：** 在使用共享存储的多节点设置里，最后一个复制到这条 DROP 的节点负责删除数据。因为 SharedMergeTree 使用共享存储，这种延迟确保数据只在任何节点都不再需要它之后才被删除。

在[计算-计算分离（compute-compute separation）](https://clickhouse.com/blog/introducing-warehouses-compute-compute-separation-in-clickhouse-cloud)的设置里，这很脆弱。如果一个服务发出 DROP，对该服务来说表在逻辑上已被移除，但物理删除会被推迟到所有节点都确认之后。只要有一个节点（或另一个服务）空闲或卡住，删除就停滞——有时会停滞好几周。

分阶段设计通过让删除具备生命周期感知、并由独立的后台线程异步处理，解决了这个问题。我们来走一遍这个生命周期。

#### 理解对象生命周期

Shared Catalog 里的每个对象都会经过一小撮定义良好的阶段（记录在对象的 `stage` 字段里，就是上面「架构实战」动画里看到的那个），确保从创建到删除的转换是安全的：

{{< figure src="/images/posts/clickhouse/blog-0248-clickhouse-cloud-stateless-compute/02-lifecycle.svg" caption="Shared Catalog 的对象生命周期：DDL 先以 INTENTION 写入元数据，成功后才转 CREATED；DROP 只推进到 DROP_SCHEDULED 并留给后台线程物理删除，宽限期内因此可以 UNDROP。" >}}

**① INTENTION：准备创建**

这是任何对象的初始阶段。例如，当一条 CREATE TABLE 被发出，DDL 执行线程会把新表的元数据（比如 `create_query` 语句）以 stage = INTENTION 写入 Keeper。此时表还不存在。

* 如果创建成功，stage 更新为 **② CREATED**。

* 如果失败，stage 被设为 **④ DROP_IN_PROGRESS**，元数据被清理掉。

> **不再有孤儿元数据：** 如果 DDL 线程崩溃（比如因为节点故障或 Keeper 断连），对象会停留在 INTENTION。一个独立的后台清理线程会监控这类情况，并删除在该阶段停留过久的元数据。
>
> 这保证了不留残留元数据，不像 Replicated 数据库引擎那样，孤儿条目可能在 Keeper 里一直挂着。

**② CREATED：对象活着**

这是元数据对象创建成功后的正常、活跃阶段。

* DETACH 命令把对象移到 **⑤ DETACHED** 阶段，ATTACH 命令把它移回 **CREATED**。

* DROP 命令把它转为 **③ DROP_SCHEDULED**，在那里删除会被异步处理；UNDROP 命令则把它移回 **CREATED**（见下文）。

**③ DROP_SCHEDULED：软删除，宽限期生效中**

该对象（比如一张表）对计算节点不再可见；它在逻辑上已被删除。

* 经过一个可配置的超时（例如 8 小时）后，一个独立于任何计算节点运行的后台删除线程会物理删除该对象的数据。

* 这种延迟删除让表在宽限期内能被安全地 **UNDROP**，因为它的元数据与数据都还在。如果 UNDROP 成功，对象回到 **② CREATED** 阶段。

> **真正解耦的删除：** 系统不再依赖任何特定节点来完成删除工作，从而避开了旧引擎的存活性问题。

**④ DROP_IN_PROGRESS：最终删除进行中**

这是不可回头的那一点，对象再也无法复活。它表示后台删除线程正在积极地移除对象：先从对象存储删数据，再从 Keeper 删元数据。

#### 由生命周期阶段驱动的新 DDL 操作

这种分阶段模型让那些过去很脆弱或难以干净实现的 DDL 特性得以干净、可靠地实现。

**UNDROP**：
处于 DROP_SCHEDULED 的表，只要元数据与数据都还在，就能被安全恢复。

**原子 CREATE TABLE AS SELECT（CTAS）**：
以前，如果 SELECT 失败，CTAS 可能会留下创建了一半的表。现在：

* 让表从 INTENTION 阶段开始

* 往里灌数据

* 成功就把它提升为 CREATED

* 否则移到 DROP_IN_PROGRESS 丢弃它

结果是：**全有或全无语义**，不需要手工清理。

**跨库 RENAME**：
老引擎把元数据存在按数据库分开的日志里，使跨库操作难以协调。Shared Catalog 用单一来源的元数据 + 经 Keeper 的 multi-write 事务解决了这个问题。

所有这些都受益于同一个保证：生命周期感知的元数据确保转换干净，无论你的负载有多分布式。

但生命周期协调只是 Shared Catalog 所解锁的一部分。它还移除了即时开通的最后一个瓶颈，让计算节点能比以往更快地拉起。

### 3. 为速度而生的开通流程（而且还在变快）

从 ClickHouse Cloud 的第一天起，降低启动延迟就是目标，而这次发布为实现它打下了基础。有了 Shared Catalog，计算节点不再依赖本地磁盘或手工编排。它们可以从任何地方干净地拉起，没有任何东西需要同步到磁盘。

### 4. 跨原生格式与开放格式的无状态计算

Shared Catalog 支撑的不只是内部元数据。它还支撑像 [DataLakeCatalog](/docs/engines/database-engines/datalakecatalog) 这样的[集成数据库引擎](https://clickhouse.com/docs/engines/database-engines)，让无状态计算节点能无缝连接外部 catalog，比如 [Hive](https://clickhouse.com/blog/clickhouse-release-25-05#hive-metastore-catalog-for-iceberg)、[AWS Glue](https://clickhouse.com/blog/clickhouse-release-25-03#aws-glue-and-unity-catalogs)、[Unity](https://clickhouse.com/blog/clickhouse-release-25-03#aws-glue-and-unity-catalogs) 或 [Polaris](https://clickhouse.com/blog/clickhouse-release-24-12#iceberg-rest-catalog-and-schema-evolution-support)。这些集成让 ClickHouse 能[直接](https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics)列举并查询 Iceberg、Delta Lake 这类外部开放表格式。

同样的性能分层依然适用，和原生表一样：

**① Shared catalog** 支撑对外部表无缝的元数据访问。

**② 分布式缓存** 加速对远端对象存储里冷数据的访问。

**③ userspace page cache** 保证 **④ 高度并行的内存内查询执行**。

![Blog-shared_catalog.006.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_shared_catalog_006_d688ca47fe.png)

我们为原生表构建的同一批性能分层，现在也加速数据湖查询，而 ClickHouse Cloud 的计算节点随时可以查询任何东西。不管是你自己的 MergeTree 表，还是外部的 Iceberg 或 Delta Lake 表，引擎和执行路径都是同一条。

## 下一步往哪走

**Shared Catalog** 是最后一块积木。有了它，我们不只是完成了无状态架构，还解锁了一大批架构层面的改进：

* **弹性**：无需预热的开通、无盘的横向与纵向扩容，计算节点可以从任何地方拉起。

* **韧性**：即便节点挂了，DROP 操作也能干净完成。

* **正确性**：像 INSERT … SELECT、UNDROP、跨库 RENAME 这样的原子 DDL，保证要么成功、要么干净回滚。

* **开放性**：跨原生表与 Iceberg、Delta Lake 等开放格式的无状态计算。

**无状态计算，完成。**

而我们才刚开始。

> 想象一群**无状态 worker**，瞬间拉起以加速你的查询。或者想象一种**真正的 serverless 体验**——你甚至不需要去想集群或机器。只管发出查询，然后快速拿到结果。

![_blog_animation02b.gif](https://cms.clickhouse-dev.com:1337/uploads/blog_animation02b_8c7add88fc.gif)

那就是我们要去的地方。有了 Shared Catalog，我们已经构建出一个真正无状态的引擎，为下一章做好了准备。
敬请期待。

## 总结

- **「无状态」不是一次改动，而是四次解耦**：数据（SharedMergeTree → 对象存储）、缓存（分布式缓存 + userspace page cache）、元数据（Shared Catalog → Keeper）、编排（无需预建库）。每次只消掉一个依赖，才使得每一步都能独立上线并验证。
- **Shared Catalog 的关键不是「把元数据搬到 Keeper」，而是版本化 + 选择性失效**：全局锁能保证正确性但会把 DDL 串行化；换成「只 bump 依赖对象版本 + multi-write 事务」后，冲突方因版本过期而失败重试，正确性与并发同时成立。
- **删除的可靠性来自「不再等节点」**：老设计里删除依赖最后一个复制到 DROP 的节点，任何节点卡住都能让物理删除停滞数周。分阶段生命周期把删除交给独立后台线程 + 宽限期，顺带换来 UNDROP。
- **原子性、跨库 RENAME 这些特性是同一套设计的副产品**：CTAS 先 INTENTION 再 CREATED，失败就转 DROP_IN_PROGRESS；跨库操作难做，是因为老引擎的元数据按库分日志，单一来源的 catalog 才让它变得可协调。
- **同一批性能分层现在同时服务原生表和数据湖**：Iceberg / Delta Lake 走的是与 MergeTree 完全相同的缓存与执行路径，差别只在元数据来源是从外部 catalog 读的。
- **架构约束**：如果读的对象存储延迟高又没缓存层，无状态节点的「无需预热」会立刻变成「每次都冷启动」。这也是为什么分布式缓存和 userspace page cache 不是可选项，而是这套架构成立的前提。
