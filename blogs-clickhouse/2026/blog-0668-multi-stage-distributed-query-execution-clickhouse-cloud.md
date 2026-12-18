# ClickHouse Cloud 引入多阶段分布式查询执行

> 原文标题：Introducing multi-stage distributed query execution in ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/multi-stage-distributed-query-execution-clickhouse-cloud
> 发布日期：2026-05-28
> 原文作者：Alexander Gololobov

---

## 核心要点

- 多阶段分布式执行给 ClickHouse Cloud 补上了缺失的原语：**在执行的 stage 之间重新分区中间数据**，而此前的 Distributed 表与并行副本只能扇出、不能重分布。
- 早期 TPC-H（scale factor 100，约 100GB）结果是：**1 节点总耗时 117.6s，8 节点 54.7s，整体 2.1×**；join 密集的 Q09 达到 **3.4×**。
- 扫描主导的查询接近线性扩展：Q01（6 亿行全表扫描 + 聚合）在 8 节点上 **7.4×**。
- 大 join 不再让每个节点各建一遍完整右表哈希表：按 join key 洗牌后，每个 worker 只持有 **1/N** 的桶；单节点需要 16 GiB 内存的 join，在 8 节点上约 **2 GiB/worker**。
- 高基数 `GROUP BY` 不再被单节点最终合并卡住：按分组键洗牌后每个 worker 拥有**完整分组**，可本地算出最终聚合值。
- 传输有 **streaming exchange**（默认，自定义二进制协议走 TCP、流水化）与 **persisted exchange**（写共享对象存储，为容错与溢写预留）两种模式；功能本身是**实验性**的，仅通过 ClickHouse Cloud 的 private preview 提供（截至文中 2026 年 5 月），Q02 因 runtime filter 未完全支持而出现 **0.6×** 回退。

## 导读

这篇是 ClickHouse 查询执行模型的一次结构性扩展公告：把「一个查询只能扇出到多节点、再由单点合并」改成「查询计划切成多个 stage，stage 之间用 exchange 算子按 key 重新分区」。它回答的问题很具体——PB 级负载下，大 join 的构建侧和高基数聚合的最终合并为什么永远是单点瓶颈，以及需要什么样的机制才能把它们也摊到全集群。文中用一条 TPC-H 三表 join 逐步拆解了广播、洗牌、本地 join、再洗牌聚合、汇总这五步，并给出 22 条查询的逐项加速比。读完你能判断自己的查询形状是否吃得到这个收益，也能看清哪些场景目前仍是回退的。

---

> **TL;DR**
>
> 多阶段分布式执行给 ClickHouse Cloud 提供了把一个查询扩展到多节点的新方式。它在 stage 之间重新分区中间数据，从而消除了大 join 与高基数聚合中的关键瓶颈。
>
> 早期 TPC-H 结果显示，join 密集的查询最高有 **3.4×** 加速，同时聚合仍保持接近线性的扩展：8 节点比 1 节点快 **7.4×**。

## 把一个查询扩展到多个节点

ClickHouse 一直有能力把单个查询扩展到多个节点。在 shared-nothing 部署里，用户靠物理分片和 `Distributed` 表引擎做到这一点。在 ClickHouse Cloud 中，并行副本（parallel replicas）把查询内扩展能力带到了共享存储之上。

这些机制对许多分析查询都很好用，但对现代 PB 级负载来说并不是最终答案。它们可以把工作扇出到各节点，却**无法在执行 stage 之间自由地重新分区中间结果**。这就限制了 ClickHouse 在高基数聚合、尤其是大 join 上能扩展到的程度。

多阶段分布式查询执行是下一步。它给 ClickHouse Cloud 提供了把单个查询并行铺到所有可用节点的 CPU 与内存上的新方式，而不带此前执行模型的那些瓶颈。

本文介绍 ClickHouse 查询执行模型的这一新扩展，并逐步讲清它的工作方式。我们用多表 join 作为贯穿的例子，因为 join 是最难扩展的分析负载之一，但这套机制适用范围要广得多：它是 ClickHouse Cloud 中分布式查询执行的新基础。

在看新机制之前，先回顾一下此前的做法，以及为什么那些做法对现代 PB 级负载来说不够用。

## 为什么已有的分布式执行不够

![两种分布式执行模型的差别：旧模型只扇出、不重分布，所以中间结果无法在 stage 之间重新分区](/images/posts/clickhouse/blog-0668-multi-stage-distributed-query-execution-clickhouse-cloud/02-compare.svg)


已有的分布式执行很有用，但对 PB 级负载来说弹性不够。

在 shared-nothing 的开源部署中，ClickHouse 通过在节点间对数据做物理[分片](https://clickhouse.com/docs/shards)、再通过 [Distributed 表](https://clickhouse.com/docs/engines/table-engines/special/distributed)查询这些分片来扩展查询。每个节点处理自己本地的切片，发起方合并结果。

![Blog-Distributed_JOINS-introduction.001.png](https://clickhouse.com/uploads/Blog_Distributed_JOINS_introduction_001_bf34c79f03.png)

这能工作，但容量被绑在分片布局上。

> **瓶颈：容量被绑在分片布局上**
>
> 加算力并不会自动让单个查询变快。大表必须先被重新分布到更多分片上。

跨物理分片表的大 join 暴露了第二个限制。join 只有在匹配的行落到同一台机器上时才成立。用分布式 JOIN 时，每个节点保留本地左表，从其他节点拉取缺失的右表分片，构建出一份完整的右表哈希表，再把自己本地的 join 结果返回给发起方。

![Blog-Distributed_JOINS-introduction.002.png](https://clickhouse.com/uploads/Blog_Distributed_JOINS_introduction_002_68e4f2362c.png)

`GLOBAL JOIN` 通过只计算一次右表并广播到每个节点，减少了多对多的网络往返。

![Blog-Distributed_JOINS-introduction.003.png](https://clickhouse.com/uploads/Blog_Distributed_JOINS_introduction_003_69a7171fae.png)

但核心问题依旧：大的右表仍然要被复制到整个集群。

> **瓶颈：大的右表被复制到所有地方**
>
> 分布式 JOIN 和 GLOBAL JOIN 处理网络流量的方式不同，但两者都还是让每个分片对着完整的右表做 join。

[ClickHouse Cloud](https://clickhouse.com/cloud) 通过转向[共享存储](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates)消除了物理分片的问题。任何节点都能访问同一份表数据，而[并行副本](https://clickhouse.com/docs/deployment-guides/parallel-replicas)让多个节点参与同一个查询。节点的增减可以即时完成，无需复制数据或重排数据。

![Blog-Distributed_JOINS-introduction.004.png](https://clickhouse.com/uploads/Blog_Distributed_JOINS_introduction_004_1af1e0a189.png)

这让 ClickHouse Cloud 里的[查询内扩展](https://clickhouse.com/blog/clickhouse-parallel-replicas)弹性好了很多。但并行副本仍有一个结构性限制：它们能把工作拆到多个副本上，却无法在执行 stage 之间自由地重新分区中间数据。

这体现在两个地方。

第一，join。在单节点上，ClickHouse 可以[把它默认哈希 join 策略的两侧都并行化](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#parallel-hash-join)：按 join key 把行分到多个哈希表里，于是构建（build）与探测（probe）两侧的工作都能铺到多个 CPU 核上。使用并行副本时，每个节点内部同样如此。

限制在高一层。跨多个节点时，要把 build 侧本身切开，就需要一个 shuffle 阶段在两个输入之间按 join key 重新分区。并行副本没有这个机制。退一步的办法是按[主索引裁剪](https://clickhouse.com/docs/primary-indexes)之后分发左表的读取区间。这确实把 probe 侧的工作并行到了各节点，但这些区间**并不是按 join key 分区的**。左表某个区间里的一行，可能匹配右表任意位置的行，所以每个节点仍然需要完整的右表来构建自己的本地哈希表，然后才能探测本地那一片。

![Blog-Distributed_JOINS-introduction.005.png](https://clickhouse.com/uploads/Blog_Distributed_JOINS_introduction_005_8a9fda944e.png)

> **瓶颈：build 侧无法横向扩展**
>
> 左表的 probe 被分到了各节点，但 build 侧没有。每个节点仍然从完整右表构建同一张哈希表，于是 build 步骤是被重复执行，而不是被分摊到整个集群。

第二，聚合。各节点可以并行扫描并本地聚合。但如果不按 `GROUP BY` 的键做 shuffle，ClickHouse 就无法保证同一个 `GROUP BY` 键的所有行都落在同一个节点上。

![Blog-Distributed_JOINS-introduction.006.png](https://clickhouse.com/uploads/Blog_Distributed_JOINS_introduction_006_72425a40cd.png)

> **瓶颈：最终聚合仍然是单节点**
>
> 部分分组必须由一个协调节点合并。对于高基数 `GROUP BY`，这次最终合并受限于单个节点的 CPU 与内存，而不是整个集群。

两个问题有同一个根因：**没有一种通用的办法在执行 stage 之间重新分区中间数据**。这正是多阶段分布式执行补上的东西。

## 认识多阶段分布式执行

多阶段分布式执行补上了缺失的那个原语：它让 ClickHouse Cloud 能在查询运行过程中在节点之间搬运中间数据。

ClickHouse 不再把一个查询当成「一次分布式扇出 + 一次最终合并」来执行，而是把查询计划切成多个 stage，在 worker 节点上并行运行。在 stage 之间，由 exchange 算子把中间结果整理成下一个 stage 所需的形状。

![一条 join 型查询的执行链路：每个 stage 只做自己能独立完成的事，stage 之间由 exchange 按 key 重分布，worker 因此变成可互换的计算单元。](/images/posts/clickhouse/blog-0668-multi-stage-distributed-query-execution-clickhouse-cloud/01-flow.svg)

![Blog-Distributed_JOINS-introduction.007.png](https://clickhouse.com/uploads/Blog_Distributed_JOINS_introduction_007_f6cb8aa8b8.png)

举例来说，数据可以按 join key 洗牌，让每个 worker 收到两个 join 输入中相互匹配的那一片。也可以按 `GROUP BY` 键洗牌，让每个 worker 拥有完整的分组。小输入可以广播给所有 worker。最终结果可以由协调节点汇总。

> **此前的瓶颈被消除：数据可以在 stage 之间移动**
>
> 大 join 不再需要每个节点构建完整的右表哈希表。高基数聚合不再需要一个协调节点去合并所有部分分组。

核心抽象是 **exchange 算子**，这是并行查询执行里的一个经典构件，最早随 [Volcano 系统](https://scholar.colorado.edu/concern/reports/sj139272m)提出，被 Teradata、Greenplum 这类 MPP 数据库以及 SQL Server 使用。

exchange 算子在计划 stage 之间重新分布数据。多阶段分布式执行主要使用三种 exchange：

1. **GatherExchange**（N 对 1）：把 worker 的输出送到协调节点，通常位于计划顶部用来产出最终结果。

2. **ShuffleExchange**（M 对 N）：按某个键重新分区行，例如 join key 或 `GROUP BY` 键。这正是让每个 worker 拥有下一个算子完整、互不相交的一片数据的原因。

3. **BroadcastExchange**（1 对 N）：把一份小输入复制到每个 worker，适用于 join 的一侧小到可以廉价复制的场景。

此外还有 **ScatterExchange**，它把行随机分散到各 worker。

以上是抽象层面的机制。要看清它们为什么重要，最直观的方式是跟着一条查询走一遍各个 stage。

### 一条分析型 join 查询如何避开旧瓶颈

我们用一个类 [TPC-H](https://clickhouse.com/docs/getting-started/example-datasets/tpch) 查询把它坐实，这条查询同时命中上一节的两个瓶颈：一个不该被复制到每个 worker 的大 join 侧，以及一个不该坍缩成单节点最终合并的聚合。

这条查询计算每个国家的发货总收入：先把 `lineitem` 与 `supplier` 做 join，再与很小的 `nation` 表 join，按 `n_name` 分组，最后按收入排序。

```sql
SELECT n_name, sum(l_extendedprice) AS revenue
FROM lineitem
JOIN supplier ON l_suppkey = s_suppkey
JOIN nation ON s_nationkey = n_nationkey
WHERE l_shipdate >= '1994-01-01' AND l_shipdate < '1995-01-01'
GROUP BY n_name
ORDER BY revenue DESC;
```

分布式计划（通过 [EXPLAIN](https://clickhouse.com/docs/sql-reference/statements/explain) 查看）包含一个 BroadcastExchange、两个 ShuffleExchange 和一个 GatherExchange：

```text
┌─explain──────────────────────────────────────────────────┐
│ Output: n_name, sum(l_extendedprice)                     │
│                                                          │
│ GatherExchange (sorted by (sum(l_extendedprice) DESC))   │
│ └──Sorting (Sorting for ORDER BY)                        │
│    └──Aggregating                                        │
│       └──ShuffleExchange (by hash([n_name]))             │
│          └──JoinLogical                                  │
│             ├──ShuffleExchange (by hash([l_suppkey]))    │
│             │  └──ReadFromMergeTree (sf100.lineitem)     │
│             └──ShuffleExchange (by hash([s_suppkey]))    │
│                └──JoinLogical                            │
│                   ├──ReadFromMergeTree (sf100.supplier)  │
│                   └──BroadcastExchange                   │
│                      └──ReadFromMergeTree (sf100.nation) │
└──────────────────────────────────────────────────────────┘
```

从下往上读，计划先构建小的 `supplier ⋈ nation` join：`nation` 被广播，`supplier` 被读取，每个 worker 产出一份增广过的 `supplier ⋈ nation` 侧。这份增广侧随后按 `s_suppkey` 重新分区，而 `lineitem` 被读取并按 `l_suppkey` 重新分区，于是匹配的行在同一个 worker 上相遇。join 出来的行再按 `n_name` 洗牌以便聚合，最后排序好的结果由协调节点汇总。

我们逐步走一遍。

#### 第 1 步：把 supplier 与 nation 做 join

ClickHouse 先把极小的 `nation` 表广播到每个 worker，构建一份小的本地 `nation` 哈希表。

![Blog-Distributed_JOINS-introduction.008.png](https://clickhouse.com/uploads/Blog_Distributed_JOINS_introduction_008_9f01f1a3b7.png)

然后每个 worker 读取自己那一片 `supplier`……

![Blog-Distributed_JOINS-introduction.009.png](https://clickhouse.com/uploads/Blog_Distributed_JOINS_introduction_009_9d34292f7b.png)

……并探测这份本地哈希表。

得到的结果是一份增广过的 `supplier ⋈ nation` 侧。

![Blog-Distributed_JOINS-introduction.010.png](https://clickhouse.com/uploads/Blog_Distributed_JOINS_introduction_010_ec2f2a7c59.png)

此时还没有发生任何洗牌：每个 worker 仍然持有来自它原始 `supplier` 切片的行。

#### 第 2 步：让 lineitem 与增广后的 supplier 行同处一地

接下来 ClickHouse 准备更大的 join：`lineitem` ⋈（`supplier` ⋈ `nation`）。

各 worker 先读取 `lineitem` 的切片……

![Blog-Distributed_JOINS-introduction.011.png](https://clickhouse.com/uploads/Blog_Distributed_JOINS_introduction_011_535d471633.png)

……然后两侧都按 supplier 键重新分区：`lineitem` 按 `l_suppkey`，增广后的 `supplier ⋈ nation` 行按 `s_suppkey`。

![Blog-Distributed_JOINS-introduction.012.png](https://clickhouse.com/uploads/Blog_Distributed_JOINS_introduction_012_82b5335d17.png)

洗牌之后，每个 worker 拥有一个互不相交的 supplier 键桶，桶里包含来自两侧的匹配行；而第 1 步产出的增广 `supplier ⋈ nation` 行成为 build 侧。

> **旧瓶颈被消除：不再有完整的 build 侧副本**
>
> 以前每个节点都需要把 join 的完整右侧装进内存。洗牌之后，每个 worker 节点只拥有一个互不相交的 supplier 键桶，因此只构建哈希表中自己那一份。

#### 第 3 步：在每个 supplier 键桶内本地 join

洗牌之后，每个 worker 拥有一个 supplier 键桶。对这个桶而言，它握有 join 的两侧：匹配的 `lineitem` 行与增广后的 `supplier ⋈ nation` 行。

现在每个 worker 都可以通过探测桶内本地的哈希表在本地完成 join。没有 worker 需要完整的 build 侧，这次 join 也不需要任何额外的网络交换。

![Blog-Distributed_JOINS-introduction.013.png](https://clickhouse.com/uploads/Blog_Distributed_JOINS_introduction_013_65c74d64b3.png)

#### 第 4 步：按 GROUP BY 键洗牌以做最终聚合

join 的输出仍然按 supplier 键分区，而不是按 `n_name`。所以同一个国家可能出现在多个 worker 上。ClickHouse 按 `GROUP BY` 键 `n_name` 对 join 结果再洗牌一次，让每个 worker 拥有完整分组，从而能独立计算 `sum(l_extendedprice)`。

![Blog-Distributed_JOINS-introduction.014.png](https://clickhouse.com/uploads/Blog_Distributed_JOINS_introduction_014_1ef92c67b0.png)

> **旧瓶颈被消除：不再有单节点的最终聚合合并**
>
> 以前各节点能在本地产出部分分组，但同一个 `GROUP BY` 键可能出现在多个节点上，所以必须由一个协调节点合并所有部分状态。按 `GROUP BY` 键洗牌之后，每个 worker 拥有完整分组，可以在本地算出自己那些键的最终聚合值。

这里 `n_name` 只有 25 个不同值，所以最终合并本来就很小。但对于高基数 `GROUP BY`，按分组键洗牌才避开了单协调节点合并的瓶颈。我们会在文末回到这个计划选择的权衡。

#### 第 5 步：本地排序并汇总最终结果

每个 worker 按收入对自己聚合出的结果排序。GatherExchange（第 3 行）在协调节点把各 worker 的有序结果合并，产出最终输出。

![Blog-Distributed_JOINS-introduction.015.png](https://clickhouse.com/uploads/Blog_Distributed_JOINS_introduction_015_227587d6be.png)

> **旧瓶颈被避开：协调节点只汇总最终行**
>
> 协调节点仍然要接收查询结果，但昂贵的计算已经在各 worker 上完成。它汇总的是已排序、已聚合的行；它不需要合并大量部分分组，也不需要构建大 join 的哈希表。

上面的例子展示了逻辑上的数据流动：此处洗牌、彼处广播、末尾汇总。在底层，ClickHouse Cloud 需要一个能在 worker 之间高效搬运这些中间数据块的传输层。

### 数据如何在 stage 之间移动

exchange 有两种搬运数据的方式。

默认是 **streaming exchange**。各 worker 通过自定义二进制协议经 TCP 直接把数据块发给其他 worker。数据一产出就开始流动：某个正在读 `lineitem` 的 worker 可以立即把数据块送进 ShuffleExchange，而接收方无需等完整输入到齐就开始消费。换句话说，exchange 是流水化的，而不是「全部写完，再全部读取」。

第二种模式是 **persisted exchange**。ClickHouse 不直接在 worker 之间发送中间数据块，而是把它们写到共享对象存储。这对未来的故障恢复有用，也能在查询超出集群内存时把中间结果溢写到磁盘。

streaming exchange 针对快速交互式查询做了优化，也是默认选项。如果某个 worker 挂了，查询就失败，由客户端重试。对这类负载来说，重跑查询通常比给每次 exchange 做检查点更便宜。

### 为什么 ClickHouse Cloud 才能做到这件事

多阶段分布式执行依赖 worker 之间可互换。一个 stage 只有在任何 worker 都能访问到它所需的数据和元数据时，才能跑在任意 worker 上。

#### 共享存储让 worker 变得可互换

ClickHouse Cloud 已经具备这个基础。表数据放在共享对象存储里，每个节点都能访问读取它所必需的元数据。因此协调节点可以动态地把 stage 分配到整个集群：任何 worker 都能扫描表数据、接收洗牌后的行、构建自己那一份哈希表、聚合分配到的分组，或者对本地结果排序。

#### 洗牌改善了内存利用率

这也改善了内存利用率。当一个 ShuffleExchange 把一个大 join 分到 8 个 worker 上时，每个 worker 大约收到 1/8 的行、构建大约 1/8 的哈希表。一个在单节点上需要 16 GiB 内存的 join，在 8 个节点上可以改成每个 worker 约 2 GiB。

#### 共享存储可以省掉一部分广播

共享存储还打开了未来的优化空间。对于小表，worker 可能根本不需要通过网络接收广播；它可以直接从对象存储读取该表，并放进本地 SSD 缓存供后续读取。这对 `nation` 或 `supplier` 这类维度表很有用——本地缓存读取可能比通过 exchange 层广播整张表更便宜。

#### 走向无状态 worker

更长远的方向是完全无状态的 worker：节点按需出现，领取某个查询的一部分工作，从共享存储读取所需数据，干完就消失。没有固定归属，也没有手工的数据摆放。多阶段分布式执行是朝这个模型迈出的一步。

### 那单节点查询呢？

ClickHouse 的单节点执行路径没有变化。列式 MergeTree 存储、向量化执行和激进的流水线并行，仍然是查询性能的基础。

多阶段分布式执行是一条额外的、可选择的路径，服务于那些能从跨节点扩展中获益的查询。它扩展了 ClickHouse 的执行模型，并不取代单节点引擎。

## 多阶段分布式查询执行的 TPC-H 基准结果

TPC-H 是分析型查询处理的行业标准基准，包含 8 张表上的 22 条查询，从简单扫描到复杂的多表 join，用来模拟真实世界的决策支持负载。

我们在 scale factor 100（约 100GB 数据）上运行它，各表的行数如下：

- `lineitem`（6 亿行）
- `orders`（1.5 亿行）
- `partsupp`（8000 万行）
- `part`（2000 万行）
- `supplier`（100 万行）
- `nation`（25 行）

基准跑在 ClickHouse Cloud 的 staging 机器上，ARM（Graviton）、8 核、32 GB 内存。我们使用 ClickHouse 的 SharedMergeTree，服务端版本 26.2.1.261。

下表给出每条查询在 1 个节点（基线）与 8 个节点上使用多阶段分布式查询执行的结果。每条查询跑三次，取最好成绩。

| 查询 | 1 节点 | 8 节点 | 加速比 | 备注 |
|---|---:|---:|---:|---|
| Q01 | 14.36s | 1.94s | 7.4x | 全表扫描 + 聚合，接近线性 |
| Q02 | 1.33s | 2.31s | 0.6x | runtime filter 支持不完整 |
| Q03 | 3.67s | 1.27s | 2.9x | 三表 join |
| Q04 | 3.13s | 0.74s | 4.2x | `EXISTS` 子查询转 join |
| Q05 | 6.16s | 2.31s | 2.7x | 六表 join |
| Q06 | 0.65s | 0.16s | 4.1x | 单表扫描 |
| Q07 | 3.21s | 1.24s | 2.6x | 六表 join |
| Q08 | 5.61s | 2.65s | 2.1x | 八表 join |
| Q09 | 15.42s | 4.60s | 3.4x | 六表 join |
| Q10 | 5.90s | 2.39s | 2.5x | 四表 join |
| Q11 | 1.04s | 0.58s | 1.8x | 三表 join |
| Q12 | 2.45s | 0.81s | 3.0x | 两表 join |
| Q13 | 5.18s | 1.56s | 3.3x | 两表 join，两级聚合 |
| Q14 | 0.49s | 0.21s | 2.3x | 两表 join |
| Q15 | 0.07s | 0.07s | 1.0x | 本来就很快 |
| Q16 | 1.12s | 0.58s | 1.9x | 三表 join |
| Q17 | 5.99s | 2.88s | 2.1x | 两表 join + 子查询 |
| Q18 | 16.07s | 16.32s | 1.0x | `EXISTS` 子查询未被规则式优化器分布式化 |
| Q19 | 8.09s | 1.78s | 4.5x | 两表 join |
| Q20 | 1.54s | 1.10s | 1.4x | 四表 join |
| Q21 | 14.83s | 8.77s | 1.7x | 四表 join，含 `EXISTS` / `NOT EXISTS` |
| Q22 | 1.31s | 0.38s | 3.4x | 两表 join |
| **合计** | **117.6s** | **54.7s** | **2.1x** |  |

### 为什么 Q02 变慢了？

有些单节点优化在分布式模式下尚未完全支持，例如 runtime filter（跨 join 的 Bloom filter 下推）。Q02 正因为这一点出现回退。

> 💡 **译注**：这条回退值得单独留意，因为它是「分布式执行不是无脑开」的直接证据。runtime filter 是单节点上靠「先扫小表、把结果做成 Bloom filter 再下推给大表扫描」省掉大量读放大的技巧；一旦计划被切成多个 stage，两侧的扫描可能发生在不同节点上，bloom filter 下推的时机就消失了。换句话说，多阶段执行在拿到并行度的同时，也丢掉了跨算子的短路优化——这正是下文要引入基于代价的优化器的原因。

### 哪些查询扩展得好？

**扫描主导的查询接近线性扩展。**
Q01（6 亿行的全表扫描 + 聚合）在 8 节点上达到 7.4x。

这些工作几乎全是读取与聚合，能均匀切到各 worker，exchange 开销极小。

**多 join 查询有不错的扩展（2–5x）。**
Q19（4.5x）、Q04（4.2x）、Q06（4.1x）、Q09（3.4x）、Q22（3.4x）、Q13（3.3x）、Q12（3.0x）、Q03（2.9x）。

对这些查询来说，shuffle 开销不算小——每次 exchange 都要序列化、网络传输、反序列化——但与并行化之后的 join 计算相比，它的占比是小的。

### 哪些地方还留给更聪明的计划？

基于规则的策略对大多数查询有效，但有些计划并非最优。

Q08 对 join 的两侧都做了洗牌，而其中一侧过滤后只有 13.4 万行——改成广播就能省下 6 亿行的重洗牌。

Q18 的 `EXISTS` 子查询限制了并行度。像 `supplier`（100 万行）这样的小表被通过网络洗牌，尽管每个 worker 都可以直接从共享对象存储读取它。

这些限制并非执行引擎的根本缺陷。引擎能执行任何交给它的计划，问题在于该给它哪个计划。

## 下一步

我们正在为多阶段分布式查询执行开发基于代价的优化器，预计会进一步提升查询性能。

其中一个重要方向是自动选择正确的聚合策略。有些查询适合按 `GROUP BY` 键洗牌、让每个 worker 拥有完整分组；另一些则更适合本地做部分聚合、再做一次最终合并。基于代价的优化器可以根据基数、数据规模和集群形态在两种策略之间选择。

请期待后续文章。

## 我该如何使用多阶段分布式查询执行？

截至本文写作时（2026 年 5 月），多阶段分布式执行处于**实验性**阶段，仅在 ClickHouse Cloud 中作为 private preview 计划的一部分提供。

如需申请访问权限，请联系你的 ClickHouse 客户团队，或发邮件至 support@clickhouse.com。

## 总结

- **它补的是原语，不是调优参数**：此前 Distributed 表与并行副本只能决定「谁读哪一段」，多阶段执行则让中间结果能在 stage 之间按 key 重分布。大 join 的 build 侧和高基数聚合的单点合并，都是这一个缺失导致的后果。
- **收益的形状高度依赖查询类型**：扫描主导接近线性（Q01 7.4x），多 join 落在 2–5x（Q09 3.4x），而已经很快或退化的查询几乎没有收益（Q15 1.0x、Q18 1.0x、Q02 0.6x）。TPC-H 总计 2.1x，是个平均数，不代表任何单条查询。
- **内存账要按 worker 算**：原来单节点 16 GiB 的 join，洗牌到 8 个节点后约 2 GiB/worker。这既是扩展的来源，也意味着 shuffle 期间的网络带宽成为新的、需要盯住的资源。
- **两种传输模式应对不同可靠性要求**：默认 streaming exchange 追求交互式延迟，worker 失败就让查询失败并由客户端重试；persisted exchange 面向故障恢复与内存溢写，但会付出落对象存储的代价。选哪种取决于业务能不能接受重跑。
- **容易踩的坑**：不要指望开了多阶段就整体变快——runtime filter 这类跨算子优化在分布式模式下尚未完整支持，小表也可能被无谓地通过网络洗牌（Q08、Q18）。规则式计划器目前还不会自动在这些选择间做最优取舍。
- **适用边界**：现阶段是 ClickHouse Cloud 的 private preview 实验特性，且单节点执行路径保持不变。它是一条可选的加速通路，不是对单机引擎的替代。
