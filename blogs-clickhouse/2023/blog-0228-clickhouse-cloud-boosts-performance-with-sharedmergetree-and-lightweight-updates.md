# ClickHouse Cloud 借助 SharedMergeTree 与轻量更新提升性能

> 原文标题：ClickHouse Cloud boosts performance with SharedMergeTree and Lightweight Updates
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates
> 发布日期：2023-08-15
> 原文作者：Tom Schreiber

---

## 核心要点

- **SharedMergeTree** 是为 ClickHouse Cloud 从零实现的新表引擎，是 `ReplicatedMergeTree` 在云上的等价替换：数据放共享对象存储、元数据放 Keeper，计算节点因此变成**无状态**单元。
- 它解决了 `ReplicatedMergeTree` 在云上的两个根本矛盾：**不需要显式数据复制**（对象存储本身已高可用），也**不需要分片**（所有节点访问同一份数据即可扩展并行度）。
- **zero-copy replication 并不够用**：元数据仍与服务器耦合、持久性依赖对象存储 + Keeper + 本地盘三个组件、且复制日志与锁在高节点数下争用严重。
- 基准测试：WikiStat 数据即 2022 年前六个月、约 **260 亿行**，节点数 3 → 10 → 20 → 80 时后台 merge 吞吐近似线性扩展；80 节点下 260 亿行插入 **67 秒**完成，约 **3.88 亿行/秒**。
- 同规模下 `ReplicatedMergeTree` 在 20 节点时出现瓶颈：插入虽更早结束，但活跃 part 涨到约 1 万，复制队列处理花了近 **45 分钟**。
- **Lightweight Updates** 由 SharedMergeTree 放大效果：打开 `apply_mutations_on_fly=1` 后，更新在 SELECT 时于内存中即时应用，不必等 mutation 落盘；随后由后台 merge 物化，查询性能自动恢复。

## 导读

这篇文章回答的是一个架构问题：ClickHouse Cloud 把数据放到共享对象存储之后，原本为 shared-nothing 集群设计的 `ReplicatedMergeTree` 为什么不合适了。答案分两层——数据层不需要再复制，元数据层却被复制机制绑在了每台服务器的本地盘上，于是节点一多，复制日志和锁的争用就把扩展性吃掉了。作者先讲清 merge tree 系列与复制机制的原理，再逐步拆解 zero-copy replication 留下的三个遗留问题，然后引出 SharedMergeTree 的设计，并用 260 亿行的实测数据证明 merge 吞吐能随节点数线性扩展。最后一节介绍与之协同的 Lightweight Updates：为什么传统的 `ALTER UPDATE` 是重操作，以及「在读取时即时应用更新」如何绕开重写整个 part 的代价。读完你能理解 Cloud 上这两项能力之间的因果关系。

---

## 目录

- [引言](#introduction)
- [MergeTree 表引擎是 ClickHouse 的核心](#mergetree-table-engines-are-the-core-of-clickhouse)
- [ClickHouse Cloud 登场](#clickhouse-cloud-enters-the-stage)
- [在 ClickHouse Cloud 运行 ReplicatedMergeTree 的挑战](#challenges-with-running-replicatedmergetree-in-clickhouse-cloud)
- [zero-copy replication 并未解决这些挑战](#zero-copy-replication-does-not-address-the-challenges)
- [面向云原生数据处理的 SharedMergeTree](#sharedmergetree-for-cloud-native-data-processing)
- [ClickHouse Cloud 用户获得的收益](#benefits-for-clickhouse-cloud-users)
- [新的 ClickHouse Cloud 默认表引擎](#the-new-clickhouse-cloud-default-table-engine)
- [SharedMergeTree 实测](#sharedmergetree-in-action)
- [介绍 Lightweight Updates，由 SharedMergeTree 加持](#introducing-lightweight-updates-boosted-by-sharedmergetree)
- [总结](#summary)

## 引言 {#introduction}

ClickHouse 是面向实时应用与分析的最快、最省资源的数据库。来自 MergeTree 表引擎家族的表是 ClickHouse 快速数据处理能力的核心组件。本文介绍这个家族的新成员——SharedMergeTree 表引擎——背后的动机与机制。

在 [ClickHouse Cloud](https://clickhouse.com/cloud) 中，这个表引擎是 `ReplicatedMergeTree` 表引擎更高效的等价替换，并且是面向云原生数据处理设计与优化的。我们将深入这个新表引擎的内部，解释它的收益，并用一次基准测试展示它的效率。此外还有一件事：我们要介绍 Lightweight Updates，它与 SharedMergeTree 之间有协同效应。

## MergeTree 表引擎是 ClickHouse 的核心 {#mergetree-table-engines-are-the-core-of-clickhouse}

MergeTree 家族的表引擎是 ClickHouse 中的主要[表引擎](https://clickhouse.com/docs/en/engines/table-engines)。它们负责存储 insert 查询收到的数据、在后台合并这些数据、应用引擎特有的数据变换，等等。MergeTree 家族中的大多数表都通过 `ReplicatedMergeTree` 基础表引擎的复制机制支持自动[数据复制](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replication)。

在传统的 [shared-nothing](https://en.wikipedia.org/wiki/Shared-nothing_architecture) ClickHouse [集群](https://clickhouse.com/company/events/scaling-clickhouse)中，通过 `ReplicatedMergeTree` 复制来获得数据可用性，并可用[分片](https://clickhouse.com/docs/en/architecture/horizontal-scaling)来做集群扩展。[ClickHouse Cloud](https://clickhouse.com/cloud) 采用了一种新思路来构建基于 ClickHouse 的云原生数据库服务，下面介绍。

## ClickHouse Cloud 登场 {#clickhouse-cloud-enters-the-stage}

ClickHouse Cloud 于 2022 年 10 月[进入](https://clickhouse.com/blog/clickhouse-cloud-public-beta)公测，它采用了一套为云彻底重写的[架构](https://clickhouse.com/docs/en/cloud/reference/architecture)（我们也[介绍过](https://clickhouse.com/blog/building-clickhouse-cloud-from-scratch-in-a-year)如何用一年时间从零把它建起来）。通过把数据存放在近乎无限的[共享](https://en.wikipedia.org/wiki/Shared-disk_architecture)[对象存储](https://en.wikipedia.org/wiki/Object_storage)中，存储与计算得以分离：所有可[水平](https://en.wikipedia.org/wiki/Scalability#Horizontal_or_scale_out)与[垂直](https://en.wikipedia.org/wiki/Scalability#Vertical_or_scale_up)扩展的 ClickHouse 服务器都访问同一份物理数据，实质上就是单个无限[分片](https://clickhouse.com/docs/en/architecture/horizontal-scaling#shard)的多个副本：

![smt_01.png](https://clickhouse.com/uploads/smt_01_d28f858be6.png)

### 用共享对象存储实现数据可用性

由于 ClickHouse Cloud 把所有数据存在共享对象存储里，就不需要再在不同服务器上显式创建数据副本了。Amazon AWS [Simple Storage Service](https://aws.amazon.com/s3/)、Google GCP [Cloud Storage](https://cloud.google.com/storage) 和 Microsoft Azure [Blob Storage](https://azure.microsoft.com/en-us/products/storage/blobs/) 这类对象存储实现会保证存储本身是高可用、容错的。

注意 ClickHouse Cloud 服务带有一层多级[读穿透](https://en.wiktionary.org/wiki/read-through)与[写穿透](https://en.wikipedia.org/wiki/Cache_(computing)#WRITE-THROUGH)缓存（落在本地 [NVM](https://en.wikipedia.org/wiki/Non-volatile_memory)e SSD 上），这层缓存是为在对象存储之上原生工作而设计的，以便在底层主数据存储访问延迟较高的情况下仍然给出快速的分析查询结果。对象存储的访问延迟更高，但能提供高并发吞吐与很大的聚合带宽。ClickHouse Cloud 对此加以利用：[使用](https://clickhouse.com/docs/knowledgebase/async_vs_optimize_read_in_order#asynchronous-data-reading)多个 I/O 线程访问对象存储数据，并异步[预取](https://clickhouse.com/docs/en/whats-new/cloud#performance-and-reliability-3)数据。

### 自动集群扩缩容

ClickHouse Cloud 不用分片来扩展集群规模，而是让用户直接增加在共享、近乎无限的对象存储之上运行的服务器的大小与数量。这会提高 INSERT 与 SELECT 查询两边的数据处理并行度。

注意 ClickHouse Cloud 的服务器实质上是单个无限分片的多个副本，但它们不同于 shared-nothing 集群里的副本服务器。它们并不各自持有同一份数据的本地副本，而是都访问存储在共享对象存储中的同一份数据。这就把这些服务器变成了动态的计算单元（计算节点），其大小与数量可以很方便地适配负载，无论是手动还是完全[自动](https://clickhouse.com/docs/en/cloud/reference/architecture#compute)。下图说明了这一点：

![smt_02.png](https://clickhouse.com/uploads/smt_02_a2d0b54be6.png)

① 通过 scale up 与 ② scale down 操作，我们可以改变一个节点的大小（CPU 核数与内存）。而通过 ③ scale out，我们可以增加参与并行数据处理的节点数量。无需对数据做任何物理重分片或重平衡，我们就能自由地增删节点。

对于这种集群扩展方式，ClickHouse Cloud 需要一个能支持大量服务器访问同一份共享数据的表引擎。

## 在 ClickHouse Cloud 运行 ReplicatedMergeTree 的挑战 {#challenges-with-running-replicatedmergetree-in-clickhouse-cloud}

`ReplicatedMergeTree` 表引擎对 ClickHouse Cloud 的目标架构来说并不理想，因为它的复制机制是为在少数副本服务器上创建数据的物理副本而设计的。而 ClickHouse Cloud 需要的引擎要能在共享对象存储之上支持大量服务器。

### 不再需要显式数据复制

我们先简要说明 `ReplicatedMergeTree` 表引擎的复制机制。这个引擎使用 [ClickHouse Keeper](https://clickhouse.com/docs/en/guides/sre/keeper/clickhouse-keeper)（也称「Keeper」）作为协调系统，通过[复制日志](https://youtu.be/vBjCJtw_Ei0?t=1150)完成数据复制。Keeper 充当复制相关元数据与表结构的中央存储，并作为分布式操作的[共识](https://en.wikipedia.org/wiki/Consensus_(computer_science))系统。Keeper 保证按顺序分配合适的块号用于 part 命名，并通过其共识机制把[合并](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#data-needs-to-be-batched-for-optimal-performance)与 [mutation](https://clickhouse.com/docs/en/sql-reference/statements/alter#mutations)分配给特定副本服务器。

下图勾画了一个带 3 台副本服务器的 shared-nothing ClickHouse 集群，并展示了 `ReplicatedMergeTree` 表引擎的复制机制：

![smt_03.png](https://clickhouse.com/uploads/smt_03_21a5b48f65.png)

当 ① server-1 收到一个 insert 查询，② server-1 就在本地磁盘上为该查询的数据创建一个新的数据 [part](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#mergetree-data-storage)。③ 通过复制日志，其他服务器（server-2、server-3）得知 server-1 上出现了一个新 part。在 ④ 处，其他服务器各自从 server-1 下载（「fetch」）这个 part 到自己的本地文件系统。在创建或接收 part 之后，三台服务器也都会更新自己在 Keeper 中描述自身 part 集合的元数据。

注意我们只展示了新创建的 part 如何被复制。part 的合并（以及 mutation）以类似方式复制。如果某台服务器决定合并一组 part，其他服务器会自动在本地 part 副本上执行同样的合并操作（或者直接[下载](https://clickhouse.com/docs/en/operations/settings/merge-tree-settings#always_fetch_merged_part)合并后的 part）。

在本地存储完全丢失或新增副本的情况下，`ReplicatedMergeTree` 会从已有副本克隆数据。

ClickHouse Cloud 使用持久化的共享对象存储来保证数据可用性，因此不需要 `ReplicatedMergeTree` 的显式数据复制。

### 不再需要靠分片做集群扩展

shared-nothing ClickHouse [集群](https://clickhouse.com/company/events/scaling-clickhouse)的用户可以把复制与[分片](https://clickhouse.com/docs/en/architecture/horizontal-scaling)结合，用更多服务器处理更大的数据集。表数据以[分片](https://clickhouse.com/docs/en/architecture/horizontal-scaling#shard)（表的数据 part 的不同子集）形式分散在多台服务器上，每个分片通常有 2–3 个副本以保证存储与数据可用性。摄取与查询处理的并行度可以通过增加分片来[提高](https://clickhouse.com/company/events/scaling-clickhouse)。注意 ClickHouse 把拓扑更复杂的集群抽象在[分布式表](https://clickhouse.com/docs/en/engines/table-engines/special/distributed)之下，让你能像执行本地查询一样执行分布式查询。

ClickHouse Cloud 不需要用分片做集群扩展，因为所有数据都存在近乎无限的共享对象存储里，并行数据处理的水平可以简单地通过增加能访问共享数据的服务器来提高。然而 `ReplicatedMergeTree` 的复制机制最初是设计在 shared-nothing 集群架构的本地文件系统之上、面向少量副本服务器工作的。让 `ReplicatedMergeTree` 拥有大量副本是一种[反模式](https://en.wikipedia.org/wiki/Anti-pattern)：服务器会在复制日志上造成过多[争用](https://en.wikipedia.org/wiki/Resource_contention)，并给服务器间通信带来额外开销。

## zero-copy replication 并未解决这些挑战 {#zero-copy-replication-does-not-address-the-challenges}

ClickHouse Cloud 提供服务器的自动垂直扩展——服务器的 CPU 核数与内存会根据 CPU 与内存压力自动适配负载。我们一开始让每个 ClickHouse Cloud 服务固定使用 3 台服务器，后来引入了到任意数量服务器的水平扩展。

为了在共享存储之上用 `ReplicatedMergeTree` 支持这些高级扩展操作，ClickHouse Cloud 使用了一种名为 [zero-copy replication](https://clickhouse.com/docs/en/operations/storing-data#zero-copy) 的特殊改造，让 `ReplicatedMergeTree` 表的复制机制适配共享对象存储。

这一改造基本沿用原有的复制模型，区别只在于对象存储中只保存一份数据副本，因此得名 zero-copy replication。服务器之间不复制任何数据，只复制元数据：

![smt_04.png](https://clickhouse.com/uploads/smt_04_712af233a0.png)

当 ① server-1 收到一个 insert 查询，② 服务器把插入的数据以 part 形式写入对象存储，③ 并把关于这个 part 的元数据（例如 part 在对象存储中的位置）写入本地磁盘。④ 通过复制日志，其他服务器得知 server-1 上出现了新 part，尽管真正的数据存在对象存储里。⑤ 其他服务器各自从 server-1 下载（「fetch」）元数据到自己的本地文件系统。为了确保在所有指向同一对象的副本都删除元数据之前数据不被删除，这里使用了分布式的引用计数机制：在创建或接收元数据之后，三台服务器也都会更新自己在 ClickHouse Keeper 中的 part 元数据集。

为此，以及为了把合并、mutation 之类的操作分配给特定服务器，zero-copy replication 机制依赖在 Keeper 中创建互斥的[锁](https://zookeeper.apache.org/doc/r3.1.2/recipes.html#sc_recipes_Locks)。这意味着这些操作会互相阻塞，必须等待当前正在执行的操作完成。

zero-copy replication 并未充分解决 `ReplicatedMergeTree` 在共享对象存储之上遇到的挑战：

* 元数据仍与服务器耦合：元数据的存储没有与计算分离。zero-copy replication 仍要求每台服务器有一块本地磁盘来存放 part 的元数据。本地盘是额外的故障点，其可靠性取决于副本数量，而副本数量又绑定了为高可用付出的计算开销。
* zero-copy replication 的持久性依赖三个组件的保证：对象存储、Keeper 和本地存储。组件数量越多，复杂度与开销就越高，因为这套栈是搭建在既有组件之上的，而不是作为云原生方案重新设计的。
* 它仍然是为少量服务器设计的：元数据更新沿用同一套最初为「少量副本服务器的 shared-nothing 集群架构」设计的复制模型。服务器一多，复制日志上的争用就过大，锁与服务器间通信的开销也变得很高。此外，实现副本之间数据复制与克隆的代码本身复杂度很高，而且由于元数据是各自独立变更的，无法对所有副本做原子提交。

## 面向云原生数据处理的 SharedMergeTree {#sharedmergetree-for-cloud-native-data-processing}

我们决定（并且从一开始就[计划](https://github.com/ClickHouse/ClickHouse/issues/44767)）为 ClickHouse Cloud 从零实现一个名为 SharedMergeTree 的新表引擎——后缀里的 **Shared** 指的正是「共享存储」。SharedMergeTree 是我们实现以下目标的云原生方式：(1) 让 MergeTree 相关代码更直接、更易维护；(2) [支持](changes)服务器的垂直与水平自动扩缩容；(3) 为 Cloud 用户启用未来的能力与改进，例如更高的一致性保证、更好的持久性、时间点恢复、数据时间旅行等等。

这里我们简要说明 [SharedMergeTree](https://clickhouse.com/docs/en/guides/developer/shared-merge-tree) 如何原生支持 ClickHouse Cloud 的自动集群扩缩容[模型](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#automatic-cluster-scaling)。回顾一下：ClickHouse Cloud 的服务器是可以访问同一份共享数据、大小与数量可自动改变的计算单元。为此，SharedMergeTree 把数据与元数据的存储完全从服务器上分离出去，并使用与 Keeper 的接口从所有服务器读写、修改共享元数据。每台服务器有一个持有元数据子集的本地缓存，并通过订阅机制自动获知数据变更。

下图勾画了在 SharedMergeTree 下新增一台服务器进集群的过程：

![smt_05.png](https://clickhouse.com/uploads/smt_05_a45df09927.png)

当 server-3 被加入集群时，这台新服务器 ① 在 Keeper 中订阅元数据变更，并把当前元数据的一部分拉取到本地缓存。这不需要任何锁机制；新服务器基本上只是说一句「我来了，请持续把所有数据变更告诉我」。新加入的 server-3 通过只从 Keeper 拉取必要的那部分共享元数据，就能知道存在哪些数据、它们在对象存储的什么位置，因此几乎可以立刻参与数据处理。

下图展示了所有服务器如何得知新插入的数据：

![smt_06.png](https://clickhouse.com/uploads/smt_06_dbf29bf0dc.png)

当 ① server-1 收到一个 insert 查询，② 服务器把该查询的数据以 part 形式写入对象存储。③ Server-1 也会把关于这个 part 的信息存到自己的本地缓存和 Keeper 中（例如这个 part 包含哪些文件、这些文件对应的 blob 在对象存储中的位置）。之后 ④ ClickHouse 向查询的发送方确认这次插入。其他服务器（server-2、server-3）通过 ⑤ Keeper 的订阅机制自动获知对象存储中出现了新数据，并把元数据更新拉取到本地缓存。

![SharedMergeTree 的一次写入：数据块直接落对象存储，元数据登记到 Keeper，其他节点靠订阅拿到变更，节点本身不持有任何持久状态。](/images/posts/clickhouse/blog-0228-clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates/01-flow.svg)

注意 insert 查询的数据在步骤 ④ 之后即已持久化。即使 Server-1 崩溃，或者其他任何一台乃至所有服务器都崩溃，part 依然存在高可用的对象存储里，元数据也存在 Keeper 里（Keeper 自身至少有 3 台服务器的高可用部署）。

从集群中移除一台服务器同样是简单、快速的操作。要做优雅下线，服务器只需把自己从 Keeper 中注销，以便正在进行的分布式查询能被妥善处理，而不会抛出「服务器缺失」的告警信息。

## ClickHouse Cloud 用户获得的收益 {#benefits-for-clickhouse-cloud-users}

在 ClickHouse Cloud 中，SharedMergeTree 表引擎是 `ReplicatedMergeTree` 表引擎更高效的等价替换，为 ClickHouse Cloud 用户带来以下强大收益。

### 无缝集群扩缩容

ClickHouse Cloud 把所有数据存在近乎无限、持久、高可用的共享对象存储里。SharedMergeTree 表引擎为所有表组件增加了共享元数据存储，从而让运行在这份存储之上的服务器能够近乎无限地扩展。服务器实际上是无状态的计算节点，我们可以几乎瞬间改变它们的大小与数量。

#### 示例

假设某个 ClickHouse Cloud 用户目前使用三个节点，如下图所示：

![smt_07.png](https://clickhouse.com/uploads/smt_07_9e7ecdd514.png)

要把算力翻倍非常直接（手动或自动皆可）：要么把每个节点的大小翻倍，要么（例如在达到单节点最大规格时）把节点数从三个翻倍到六个：

![smt_08.png](https://clickhouse.com/uploads/smt_08_a32f622149.png)

这会[翻倍](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#sharedmergetree-in-action)摄取吞吐。对 SELECT 查询而言，增加节点数会同时提升并发查询执行与[单条查询并发执行](https://clickhouse.com/blog/clickhouse-release-23-03#parallel-replicas-for-utilizing-the-full-power-of-your-replicas-nikita-mikhailov)的并行数据处理水平。注意在 ClickHouse Cloud 中增减节点数不需要对实际数据做任何物理重分片或重平衡。我们可以自由增删节点，效果等同于 shared-nothing 集群里的手动分片。

而在 shared-nothing 集群中改变服务器数量需要更多工作与时间。如果一个集群目前由三个分片、每分片两个副本组成：

![smt_09.png](https://clickhouse.com/uploads/smt_09_52c758d36c.png)

那么把分片数翻倍需要对现有存储的数据做重分片与重平衡：

![smt_10.png](https://clickhouse.com/uploads/smt_10_43b84bbb96.png)

### 为 insert 查询自动提供更强的持久性

使用 `ReplicatedMergeTree` 时，你可以用 [insert_quorum](https://clickhouse.com/docs/en/operations/settings/settings#settings-insert_quorum) 设置来保证数据持久性：配置成只有当查询的数据（在 zero-copy replication 的情况下是元数据）已经存到指定数量的副本上时，insert 查询才向发送方返回。对 SharedMergeTree 来说，`insert_quorum` 不再需要。如上所示，当一个 insert 查询成功返回给发送方时，该查询的数据已经存在高可用的对象存储中，元数据也集中存放在 Keeper 里（Keeper 至少有 3 台服务器的高可用部署）。

### 为 select 查询提供更轻量的强一致性

如果你的用例要求「每台服务器都返回相同查询结果」这样的一致性保证，你可以执行 [SYNC REPLICA](https://clickhouse.com/docs/en/sql-reference/statements/system#sync-replica) 系统语句——在 SharedMergeTree 下这是一个轻量得多的操作。服务器之间不需要同步数据（在 zero-copy replication 下则是同步元数据），每台服务器只需从 Keeper 取回当前版本的元数据。

### 提升后台 merge 与 mutation 的吞吐与可扩展性

使用 SharedMergeTree 时，服务器数量增加不会带来性能退化。只要 Keeper 有足够资源，后台 merge 的吞吐就会随服务器数量一起扩展。[mutation](https://clickhouse.com/docs/en/sql-reference/statements/alter#mutations) 也是如此——它们是通过显式触发、并且（[默认](https://clickhouse.com/docs/en/operations/settings/settings#mutations_sync)）异步执行的 merge 来实现的。

这对 ClickHouse 里其他新特性有正面影响，比如 [Lightweight Updates](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#introducing-lightweight-updates-powered-by-sharedmergetree)，它从 SharedMergeTree 获得性能提升。同样，引擎特有的[数据变换](https://clickhouse.com/docs/en/guides/developer/cascading-materialized-views)（[AggregatingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/aggregatingmergetree) 的聚合、[ReplacingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree) 的去重等）也受益于 SharedMergeTree 更好的 merge 吞吐。这些变换是在后台 part 合并过程中增量应用的。为了在存在未合并 part 时仍能保证正确的查询结果，用户需要在查询时利用 [FINAL](https://clickhouse.com/docs/en/sql-reference/statements/select/from#final-modifier) 修饰符，或者使用带聚合的显式 GROUP BY 子句，把未合并的数据合并起来。在这两种情况下，这些查询的执行速度都会受益于更好的 merge 吞吐——因为那时查询时需要做的数据合并工作更少。

## 新的 ClickHouse Cloud 默认表引擎 {#the-new-clickhouse-cloud-default-table-engine}

SharedMergeTree 表引擎现在已正式可用，作为 ClickHouse Cloud 中新创建 Development 层服务的默认表引擎。如果你希望创建一个使用 SharedMergeTree 表引擎的新 Production 层服务，请联系我们。

ClickHouse Cloud [支持](https://clickhouse.com/docs/en/whats-new/cloud-compatibility#database-and-table-engines)的所有 MergeTree 家族表引擎都会自动基于 SharedMergeTree。例如当你创建一个 [ReplacingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree) 表时，ClickHouse Cloud 会在底层自动创建一个 SharedReplacingMergeTree 表：

```sql
CREATE TABLE T (id UInt64, v String)
ENGINE = ReplacingMergeTree
ORDER BY (id);

SELECT engine
FROM system.tables
WHERE name = 'T';

┌─engine───────────────────┐
│ SharedReplacingMergeTree │
└──────────────────────────┘
```

注意已有的服务会逐步从 `ReplicatedMergeTree` 迁移到 SharedMergeTree 引擎。如果你想讨论这件事，请联系 ClickHouse Support 团队。

另请注意，当前版本的 SharedMergeTree 尚未支持 `ReplicatedMergeTree` 里的一些更高级能力，例如[异步 insert 的去重](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#inserts-are-idempotent)和静态加密，但这些支持已在未来版本的规划中。

## SharedMergeTree 实测 {#sharedmergetree-in-action}

这一节我们演示 SharedMergeTree 无缝的摄取性能扩展能力。SELECT 查询的性能扩展我们另写一篇博客探讨。

### 摄取场景

在我们的示例中，我们把 S3 存储桶中 [WikiStat](https://clickhouse.com/docs/en/getting-started/example-datasets/wikistat) 数据集的 2022 年前六个月[加载](https://gist.github.com/tom-clickhouse/d11e56ea677be787dac1198017a64141)到 ClickHouse Cloud 的一张[表](https://gist.github.com/tom-clickhouse/7c88c3a231c602b44382f2ffdf98148c)里。为此 ClickHouse 需要从约 4300 个压缩文件（一个文件代表某一天某个特定小时）中加载约 260 亿条记录。我们使用 [s3Cluster 表函数](https://clickhouse.com/docs/en/sql-reference/table-functions/s3Cluster)配合 [parallel_distributed_insert_select](https://clickhouse.com/docs/en/operations/settings/settings#parallel_distributed_insert_select) 设置，以利用集群所有计算节点。我们使用四种配置，每种节点数不同。每个节点有 30 个 CPU 核与 120 GB 内存：

* 3 个节点
* 10 个节点
* 20 个节点
* 80 个节点

注意前两种集群配置都使用一套专用的 3 节点 ClickHouse Keeper 服务，每节点 3 个 CPU 核与 2 GB 内存。对 20 节点和 80 节点的配置，我们把 Keeper 加大到每节点 6 个 CPU 核与 6 GB 内存。数据加载期间我们监控了 Keeper，确保 Keeper 资源不是瓶颈。

### 结果

并行使用的节点越多，数据加载（但愿）越快，但每单位时间产生的 part 也越多。要达到 [SELECT 查询](https://clickhouse.com/docs/en/sql-reference/statements/select)的最大性能，必须[最小化](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#data-needs-to-be-batched-for-optimal-performance)需要处理的 part 数量。为此，ClickHouse 里每个 MergeTree 家族表引擎都会在[后台](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#background_pool_size)持续[合并](https://www.youtube.com/watch?v=QDAJTKZT8y4&t=428s)数据 part，形成[更大](https://clickhouse.com/docs/en/operations/settings/merge-tree-settings#max-bytes-to-merge-at-max-space-in-pool)的 part。一张表（每个[分区](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/custom-partitioning-key)）默认的健康 part 数量[是](https://clickhouse.com/docs/en/operations/settings/merge-tree-settings#parts-to-throw-insert) `3000`（过去是 `300`）。

因此我们对每次数据加载运行都测量：从数据加载开始，引擎把摄取期间产生的 part 合并到低于 3000 这个健康数量所需的时间。为此我们通过一个 ClickHouse [系统表](https://clickhouse.com/blog/clickhouse-debugging-issues-with-system-tables)上的 SQL [查询](https://gist.github.com/tom-clickhouse/0c45c9306c9af393d8fdba48217005db)来探查（并可视化）[活跃](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#data-needs-to-be-batched-for-optimal-performance) part 数量随时间的变化。

注意我们也选择性地列出了使用 zero-copy replication 的 `ReplicatedMergeTree` 引擎做数据摄取运行的数字。如上所述，这个引擎并非为支持大量副本服务器而设计，我们在此想把这一点突显出来。

下图展示了把所有 part 合并到低于 3000 这一健康数量所需的时间（秒）：

![smt_11.png](https://clickhouse.com/uploads/smt_11_45ee5ae47f.png)

SharedMergeTree 支持无缝集群扩缩容。可以看到，在我们的测试运行中，后台 merge 的吞吐随节点数相当线性地扩展。当我们把节点数从 3 大约翻三倍到 10 时，吞吐也翻了三倍。而当我们再把节点数翻 2 倍到 20、再翻 4 倍到 80 时，吞吐也分别大约翻倍和翻四倍。正如预期，随着副本节点数量增加，使用 zero-copy replication 的 `ReplicatedMergeTree` 的扩展性不如 SharedMergeTree（在更大的集群规模下甚至会让摄取性能下降），因为它的复制机制从未被设计为支持大量副本。

为完整起见，下面的图展示合并到剩余不足 300 个 part 所需的时间：

![smt_12.png](https://clickhouse.com/uploads/smt_12_ba6edc8307.png)

### 详细结果

#### 3 个节点

下图可视化了 3 副本节点集群上基准测试运行期间活跃 part 的数量、成功加载数据所花的秒数（见 `Ingest finished` 标记），以及把 part 合并到低于 3000 和 300 个活跃 part 所花的秒数：

![smt_13.png](https://clickhouse.com/uploads/smt_13_fae20cde02.png)

可以看到两种表引擎在此处的表现非常接近。

可以看到两种引擎在数据加载期间执行的 merge 操作数量大致相同：

![smt_14.png](https://clickhouse.com/uploads/smt_14_1e5485ee98.png)

#### 10 个节点

在 10 个副本节点的集群上，我们能看到差异：

![smt_15.png](https://clickhouse.com/uploads/smt_15_d618b9e3c8.png)

摄取时间的差异只有 19 秒。但摄取结束时活跃 part 的数量，两种引擎差别很大：使用 zero-copy replication 的 `ReplicatedMergeTree` 多出三倍以上，而且它把 part 合并到低于 3000 与 300 所需的时间是两倍。这意味着用 SharedMergeTree 我们能更早得到更快的查询性能。摄取结束时约 4 千个活跃 part 仍算可以查询，而约 1.5 万个则不可行。

两种引擎在为摄取 WikiStat 数据子集约 260 亿行而创建约 2.3 万个初始 part（每个约 10 MB、含约 [100 万](https://clickhouse.com/docs/en/operations/settings/settings#min-insert-block-size-rows)行）这一点上是相同的：

```sql
WITH
    'default' AS db_name,
    'wikistat' AS table_name,
    (
        SELECT uuid
        FROM system.tables
        WHERE (database = db_name) AND (name = table_name)
    ) AS table_id
SELECT
    formatReadableQuantity(countIf(event_type = 'NewPart')) AS parts,
    formatReadableQuantity(avgIf(rows, event_type = 'NewPart')) AS rows_avg,
    formatReadableSize(avgIf(size_in_bytes, event_type = 'NewPart')) AS size_in_bytes_avg,
    formatReadableQuantity(sumIf(rows, event_type = 'NewPart')) AS rows_total
FROM clusterAllReplicas(default, system.part_log)
WHERE table_uuid = table_id;

┌─parts──────────┬─rows_avg─────┬─size_in_bytes_avg─┬─rows_total────┐
│ 23.70 thousand │ 1.11 million │ 9.86 MiB          │ 26.23 billion │
└────────────────┴──────────────┴───────────────────┴───────────────┘
```

而这约 2.3 万个初始 part 的创建在 10 个副本节点之间是均匀分布的：

```sql
WITH
    'default' AS db_name,
    'wikistat' AS table_name,
    (
        SELECT uuid
        FROM system.tables
        WHERE (database = db_name) AND (name = table_name)
    ) AS table_id
SELECT
    DENSE_RANK() OVER (ORDER BY hostName() ASC) AS node_id,
    formatReadableQuantity(countIf(event_type = 'NewPart')) AS parts,
    formatReadableQuantity(sumIf(rows, event_type = 'NewPart')) AS rows_total
FROM clusterAllReplicas(default, system.part_log)
WHERE table_uuid = table_id
GROUP BY hostName()
    WITH TOTALS
ORDER BY node_id ASC;

┌─node_id─┬─parts─────────┬─rows_total───┐
│       1 │ 2.44 thousand │ 2.69 billion │
│       2 │ 2.49 thousand │ 2.75 billion │
│       3 │ 2.34 thousand │ 2.59 billion │
│       4 │ 2.41 thousand │ 2.66 billion │
│       5 │ 2.30 thousand │ 2.55 billion │
│       6 │ 2.31 thousand │ 2.55 billion │
│       7 │ 2.42 thousand │ 2.68 billion │
│       8 │ 2.28 thousand │ 2.52 billion │
│       9 │ 2.30 thousand │ 2.54 billion │
│      10 │ 2.42 thousand │ 2.68 billion │
└─────────┴───────────────┴──────────────┘

Totals:
┌─node_id─┬─parts──────────┬─rows_total────┐
│       1 │ 23.71 thousand │ 26.23 billion │
└─────────┴────────────────┴───────────────┘
```

但 SharedMergeTree 引擎在数据加载运行期间合并 part 的效率高得多：

![smt_16.png](https://clickhouse.com/uploads/smt_16_203c52f971.png)

#### 20 个节点

当 20 个节点并行插入数据时，使用 zero-copy replication 的 `ReplicatedMergeTree` 难以应对每单位时间新创建的 part 数量：

![smt_17.png](https://clickhouse.com/uploads/smt_17_fd501062b2.png)

虽然 `ReplicatedMergeTree` 比 SharedMergeTree 更早完成数据摄取过程，但活跃 part 数量继续增长到约 1 万个，因为该引擎还有 insert 操作留在[队列](https://clickhouse.com/docs/en/operations/system-tables/replication_queue)里，仍需在 20 个节点之间复制。请看 `Inserts in replication queue` 这条线，它的数值来自这个[查询](https://gist.github.com/tom-clickhouse/8fe01e952076dceb3be909da5d891edb)。处理这个队列花了将近 45 分钟。20 个节点每单位时间创建大量新 part，会在复制日志上造成过大争用，并在锁与服务器间通信上带来过高开销。缓解办法之一是手动调一些 insert 查询的设置来限制新创建 part 的数量，例如[减少](https://clickhouse.com/docs/en/operations/settings/settings#settings-max-insert-threads)每个节点上的并行 insert 线程数，[增加](https://clickhouse.com/docs/en/operations/settings/settings#min-insert-block-size-rows)每个新 part 写入的行数。注意后者会增加内存占用。

注意测试运行期间 Keeper 的硬件并未过载。下面的截图展示两种表引擎下 Keeper 的 CPU 与内存使用：

![smt_19.png](https://clickhouse.com/uploads/smt_19_16d0097257.png)

#### 80 个节点

在 80 个节点的集群上，我们只把数据加载到 SharedMergeTree 表中。前面已经展示过，使用 zero-copy replication 的 `ReplicatedMergeTree` 并非为更高的副本节点数而设计。

![smt_18.png](https://clickhouse.com/uploads/smt_18_d4aa0bc425.png)

260 亿行的插入在 67 秒内完成，约合 3.88 亿行/秒。

## 介绍 Lightweight Updates，由 SharedMergeTree 加持 {#introducing-lightweight-updates-boosted-by-sharedmergetree}

SharedMergeTree 是一个强大的构件，我们把它视为云原生服务的基础。它让我们能够构建新能力、改进已有能力——这些在以前要么无法实现，要么实现起来过于复杂。许多特性都因为工作在 SharedMergeTree 之上而受益，让 ClickHouse Cloud 更高效、更持久、更易用。其中之一就是「Lightweight Updates」——一种优化，能在使用更少资源的同时，让 `ALTER UPDATE` 查询的结果立即可见。

### 传统分析数据库中的更新是重操作

ClickHouse 中的 [ALTER TABLE … UPDATE](https://clickhouse.com/docs/en/sql-reference/statements/alter/update) 查询是以 [mutation](https://clickhouse.com/docs/en/sql-reference/statements/alter#mutations) 实现的。mutation 是重操作，会重写 part，同步或异步执行皆可。

#### 同步 mutation

![smt_20.png](https://clickhouse.com/uploads/smt_20_fc56fe2e17.png)

在上面我们的示例场景中，ClickHouse ① 收到对一张初始为空的表的 insert 查询，② 把查询的数据写入存储上的一个新数据 part，③ 确认这次插入。接着 ClickHouse ④ 收到一个 update 查询，并通过 ⑤ 对 Part-1 做 mutation 来执行该查询：part 被加载进主内存，修改完成，改动后的数据被写入存储上一个新的 Part-2（Part-1 被删除）。只有当这次 part 重写完成之后，⑥ 该 update 查询的确认才返回给发送方。后续的 update 查询（也可以删除数据）以同样方式执行。对较大的 part 而言，这是非常重的操作。

#### 异步 mutation

[默认](https://clickhouse.com/docs/en/operations/settings/settings#mutations_sync)情况下，update 查询是异步执行的，以便把收到的多个更新熔合进一次 mutation，从而缓解重写 part 带来的性能影响：

![smt_21.png](https://clickhouse.com/uploads/smt_21_f1b7f214ce.png)

当 ClickHouse ① 收到一个 update 查询，该更新会被加入一个[队列](https://clickhouse.com/docs/en/operations/system-tables/mutations)并异步执行，② 同时该 update 查询立即获得确认。

注意在更新 ⑤ 通过后台 mutation 被物化之前，对该表的 SELECT 查询看不到这次更新。

另外注意 ClickHouse 可以把队列中的多个更新熔合成一次 part 重写操作。因此最佳实践是批量更新，用一条查询发送成百上千个更新。

### 轻量更新

上面提到的「必须显式批量发送 update 查询」不再必要：从用户视角看，单条 update 查询带来的修改，即使在异步物化的过程中，也会立即生效。

下图勾画了 ClickHouse 中这套新的轻量、即时更新[机制](https://clickhouse.com/docs/en/guides/developer/lightweght-update)：

![smt_22.png](https://clickhouse.com/uploads/smt_22_e303a94b55.png)

当 ClickHouse ① 收到一个 update 查询，该更新被加入队列并异步执行。② 此外，该 update 查询的更新表达式被放进主内存；这个更新表达式也会存到 Keeper 并分发到其他服务器。当 ③ ClickHouse 在更新尚未通过 part 重写被物化时收到 SELECT 查询，ClickHouse 会照常执行该 SELECT 查询——使用[主索引](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)减少需要从 part 流式读入内存的行集合，然后 ② 中的更新表达式会被即时（on the fly）应用到这些流出的行上。这就是我们把这套机制称作 `on [the] fly` mutation 的原因。当 ④ ClickHouse 收到另一个 update 查询，⑤ 该查询的更新（此处是删除）表达式同样保留在主内存中，⑥ 后续的 SELECT 查询在执行时会把两个（② 与 ⑤）更新表达式都即时应用到流入内存的行上。当 ⑦ 所有排队中的更新都通过下一次后台 mutation 被物化之后，这些即时更新表达式就会从内存中移除。⑧ 新收到的更新与 ⑩ SELECT 查询按上述方式执行。

这套新机制只需把 `apply_mutations_on_fly` 设置为 `1` 即可启用。

#### 收益

用户不必等待 mutation 物化。ClickHouse 会立即给出更新后的结果，同时消耗更少资源。这也让更新对 ClickHouse 用户更容易使用——他们发送更新时不必再考虑如何把它们批量合并。

#### 与 SharedMergeTree 的协同

从用户视角看，轻量更新带来的修改会立即生效；但在更新物化之前，SELECT 查询性能会略有下降，因为这些更新是在查询时于内存中对流出的行执行的。随着更新在后台作为 merge 操作的一部分被物化，对查询延迟的影响会消失。SharedMergeTree 表引擎带来了[更好的后台 merge 与 mutation 吞吐和可扩展性](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#improved-throughput-and-scalability-of-background-merges-and-mutations)，因此 mutation 完成得更快，轻量更新之后的 SELECT 查询也能更快回到全速。

> 💡 **译注**：为什么 SharedMergeTree 的收益不止「快一点」？关键在于它把元数据也搬出了计算节点。`ReplicatedMergeTree` 时代，每台服务器都要在本地盘上维护一份 part 清单，并靠复制日志和其他节点对齐——这条路径上的每一次写入、每一次 merge 都要经过 Keeper 的共识和锁，节点越多争用越重。SharedMergeTree 改成「写数据到对象存储 + 在 Keeper 登记元数据 + 其他节点订阅」之后，节点之间不再有服务器的间复制流量，也不再需要为一致性加锁。这解释了基准测试里那个反直觉的现象：`ReplicatedMergeTree` 在 20 节点时插入反而「更早完成」，但复制队列要花 45 分钟才消化完，活跃 part 涨到 1 万——插入被确认了，数据却还没真正可用。也解释了轻量更新为什么依赖它：即时更新表达式要分发到所有节点、并靠后台 merge 物化，这条链路只有在前者扩展性不成问题时才成立。

#### 接下来

上面描述的轻量更新机制只是第一步。我们已经在规划后续的实现阶段，以进一步改善轻量更新的性能并消除当前的[限制](https://clickhouse.com/docs/en/guides/developer/lightweght-update)。

## 总结 {#summary}

在这篇博客中，我们探讨了 ClickHouse Cloud 新表引擎 SharedMergeTree 的机制。我们解释了为什么有必要引入一个原生支持 ClickHouse Cloud 架构的新表引擎——在那个架构里，可垂直与水平扩展的计算节点与存放在近乎无限共享对象存储中的数据是分离的。SharedMergeTree 让存储之上的计算层能够无缝、近乎无限地扩展。insert 与后台 merge 的吞吐可以轻松扩展，这又让 ClickHouse 的其他特性受益，例如轻量更新与引擎特有的数据变换。此外，SharedMergeTree 为 insert 提供了更强的持久性，为 select 查询提供了更轻量的强一致性。最后，它为新的云原生能力与改进打开了大门。我们用一次基准测试展示了这个引擎的效率，并介绍了一个由 SharedMergeTree 加持的新特性——Lightweight Updates。

我们期待看到这个新的默认表引擎在实际使用中为你的 ClickHouse Cloud 用例提升性能。

- **换引擎的理由是架构错配，不是性能调优**：ClickHouse Cloud 把数据放进了共享对象存储，计算节点不再需要各自持有一份物理副本；`ReplicatedMergeTree` 的复制机制却是为「少量副本服务器 + 本地盘」设计的，于是元数据成了唯一还绑在服务器上的东西。SharedMergeTree 把元数据也搬进 Keeper，节点才真正变成无状态计算单元。
- **zero-copy replication 是补丁，不是答案**：它省掉了数据复制，但留下三个问题——元数据仍与服务器耦合、持久性依赖「对象存储 + Keeper + 本地盘」三个组件、复制日志与锁在节点数上升时争用严重。文中 20 节点时 `ReplicatedMergeTree` 插入更早结束、复制队列却要 45 分钟才消化完，就是这三个问题叠在一起的直接后果。
- **扩展性数字值得记住**：3 → 10 → 20 → 80 节点时后台 merge 吞吐近似线性（约 3 倍、2 倍、4 倍），80 节点下 260 亿行插入 67 秒、约 3.88 亿行/秒。这是「加节点就能加吞吐」在实测层面的证据。
- **`insert_quorum` 与 `SYNC REPLICA` 在 Cloud 上换了一种含义**：前者不再需要（数据落共享对象存储即持久），后者从「在服务器之间同步数据」退化为「从 Keeper 取一版元数据」，因此轻得多。
- **轻量更新的收益依赖 SharedMergeTree**：`apply_mutations_on_fly=1` 让更新在 SELECT 时于内存即时应用，不必等 part 重写；但这期间查询会略慢，要靠后台 merge 把更新物化才能恢复全速——而 merge 吞吐正是 SharedMergeTree 改善的那一项。
- **当时的边界要记住**：异步 insert 去重与静态加密尚未支持，已规划的后续版本才有；已有服务从 `ReplicatedMergeTree` 迁到 SharedMergeTree 是「逐步」进行，不是一次性切换。
