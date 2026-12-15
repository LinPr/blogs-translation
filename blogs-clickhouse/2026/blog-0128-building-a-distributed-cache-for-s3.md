# 为 S3 构建分布式缓存

> 原文标题：Building a Distributed Cache for S3
> 原文链接：https://clickhouse.com/blog/building-a-distributed-cache-for-s3
> 发布日期：2026-07-30
> 原文作者：Tom Schreiber

---

## 核心要点

- ClickHouse Cloud 新增**分布式缓存**：把原本每个计算节点各自持有的本地 filesystem cache 变成一张共享网络服务，让所有计算节点都能以低延迟读到同一份热数据。
- 热数据缓存历经三个阶段：本地 **OS page cache** → 云上本地 **filesystem cache** → 共享的**分布式缓存**。
- 真正拖慢对象存储的不是带宽而是**延迟**：S3 尾延迟约 **500 ms**、SSD 约 **1 ms**、内网 **100–250 µs**、内存 **250 ns**；小查询和分散读无法靠多线程把延迟摊薄。
- 三档延迟/吞吐对比：S3 500 ms / 5K IOPS / 2 GB/s，SSD 1 ms / 100K IOPS / 4 GB/s，内存 250 ns / 100M IOPS / 100 GB/s。
- 基准测试用 Amazon reviews 数据集（**1.51 亿行、76 GB 未压缩、32 GB 压缩**）：全表扫描冷启动从 self-managed SSD 的 **29.7 s** 降到分布式缓存的 **10.3 s**，6 个并行节点更降到 **4.4 s**，比对方**热跑**还快。
- 分散读延迟基准：分布式缓存冷启动 **0.21 s**，接近 self-managed SSD 的 0.18 s；热跑 59 ms，与内存路径持平——**完全不占本地磁盘**。
- 分布式缓存目前支持 S3 与 GCS，Azure Blob Storage 支持在路上；私有预览已开放注册。

## 导读

这篇回答一个云原生数据库绕不开的问题：存储和计算解耦之后，热数据离计算节点越来越远，怎么办。ClickHouse Cloud 原来的方案是给每个计算节点挂本地 SSD 做 filesystem cache，但缓存是孤岛——换节点、扩节点、重启，热数据全部作废，冷启动从头再拉一遍。作者的解法是把这套缓存逻辑原封不动搬到一个共享网络服务里，靠现代数据中心内网的低延迟（100–250 µs）把「共享」这件事做快，再用一致性哈希把热数据分片到多个缓存节点上并行取。文中给出了完整的基准测试：全表扫描和分散读两类查询、五种配置、冷热两种状态，数字相当直观。读完你能理解为什么延迟比带宽更致命、为什么共享缓存能让「冷启动比别人的热跑还快」成立。

---

## TL;DR

我们为云对象存储建了一个分布式缓存：一个共享的低延迟层，让所有计算节点都能快速访问热数据。

本文掀开引擎盖：过去热数据缓存是怎么工作的、对象存储为什么让它变难、新架构又如何解决。文中附基准测试。

→ 分布式缓存私有预览现已开放注册。[点此申请访问权限](https://clickhouse.com/cloud/distributed-cache-waitlist)。

## 如果热数据能一直保持「热」呢？

设想一个数据库：你可以自由地纵向扩容——换上更大的计算节点；也可以横向扩容——加更多节点，而完全不必担心失去对已缓存热数据的访问。再设想每个节点都能立刻受益于其他节点已经做过的工作。没有冷启动，没有对存储的重复读取，没有白费的力气。

听起来像做梦？在今天这种存算解耦的云数据库里，让热数据保持连续性是个实打实的难题。

我们宣布为 ClickHouse Cloud 带来分布式缓存：一个共享缓存层，解决一个长期存在的挑战——即使节点扩容、缩容或迁移，也让热数据紧贴计算。

下面我们会带你走过 ClickHouse 缓存的演进史、分布式缓存的工作方式，以及它为性能和弹性解锁了什么。

最后，我们会把它与之前的方案做基准对比，包括一台配 SSD 的自管理服务器。（剧透：我们赢了。冷启动状态下也赢。）

要理解为什么「把热数据缓存在靠近查询引擎的地方」很重要、以及我们为什么要造分布式缓存，得先看看缓存里到底存了什么。

## 什么是「热表数据」，它为什么重要？

ClickHouse 几乎为[所有东西](https://clickhouse.com/docs/operations/caches)都内置了[缓存](https://www.youtube.com/watch?v=-N6N-WKEiLs)：DNS 记录、输入文件 schema、表元数据、稀疏主键索引数据与 mark 文件、未压缩的表数据、编译后的表达式、与[查询条件](https://clickhouse.com/blog/introducing-the-clickhouse-query-condition-cache)匹配的表数据，甚至[完整查询结果](https://clickhouse.com/docs/operations/query-cache)。每一种都在加速查询执行中扮演角色，未来可能有专文展开。

本文聚焦其中影响最大的技术之一：在内存中缓存**热表数据**。

它与 ClickHouse 的[分层 I/O 优化](https://clickhouse.com/blog/clickhouse-gets-lazier-and-faster-introducing-lazy-materialization#the-building-blocks-of-io-efficiency-in-clickhouse)配合工作——后者会极力压缩「需要读多少数据」这个量。这些优化一旦生效，只有*必要的*数据——也就是*热表数据*——会被流式载入内存，交给[查询引擎](https://clickhouse.com/docs/academic_overview#4-query-processing-layer)处理。为了让这个流式过程更快（尤其对重复查询），ClickHouse 会在执行开始前就缓存热表数据，最理想的位置是本地内存，尽可能贴近查询引擎。

> **为什么这很重要？**<br/>从内存读比从磁盘读快得多。我们说的是纳秒对毫秒、约 100 GB/s 对几 GB/s 的差距——延迟上百万倍，吞吐上若干数量级。

这些数字后面会拆解。先定义一下实践中的「热表数据」到底指什么。

下图展示了一条跑在表上的简化查询：

![简化查询示意](https://cms.clickhouse-dev.com:1337/uploads/Blog_caches_001_896ceab178.png)

**① 查询**<br/>
一条 `SELECT` 指向列 c1，`WHERE` 子句过滤特定行。

**② 需要的 granule**<br/>
表被划分成 **granule**，这是 ClickHouse 最小的查询处理单元，默认每个覆盖 8,192 行。在这个简化示意里，我们让每个 granule 只含 4 行。通过索引分析，Granule 3 被选中，因为它可能包含匹配查询的行。

**③ ④ 需要的列文件与 block**<br/>
磁盘上的每一列都存为一个独立文件（位于 [data part](https://clickhouse.com/docs/parts) 目录内），由若干**压缩 block** 组成，每个 block 跨多个 granule。本例中每个 block 覆盖 2 个 granule。查询引擎据此确定要从 `c1.bin` 这个列文件读取，并判定该文件的 block 2 包含被选中的 granule。于是这个 block 就是本次查询的**热表数据**。

> **什么是「热表数据」？**<br/>
技术上讲，一次查询的热数据指的是**列文件片段**，即包含被选中 granule 的那些压缩 block 区间。这些片段从磁盘读出并缓存在内存中，以加速后续查询。

## ClickHouse 中热数据缓存的演进

一路走来，ClickHouse 对热表数据的缓存经历了三个主要阶段：

1. 起点是本地磁盘上的 **OS page cache**，简单、快，但与单台机器紧绑定。
2. 到了云上，我们引入了本地 **filesystem cache**，在对象存储与内存执行之间搭桥。
3. 现在，我们迈出下一步：把这个 filesystem cache 变成共享的网络服务。新的**分布式缓存**封装了同样的缓存逻辑，但让所有计算节点都能使用，从而带来一致性、弹性和对热数据的即时访问。

下面逐阶段走过，看看它们如何把我们引向分布式缓存。

## 阶段 1：本地 OS page cache

在传统的 [shared-nothing](https://en.wikipedia.org/wiki/Shared-nothing_architecture) ClickHouse 集群里，靠[分片](https://clickhouse.com/docs/shards#what-are-table-shards-in-clickhouse)横向扩展，每台服务器只存储并访问自己磁盘上的数据。在这种架构中，ClickHouse 依赖操作系统的 [page cache](https://en.wikipedia.org/wiki/Page_cache)，它在查询过程中透明、自动地缓存从磁盘加载的列文件片段。

下面的动画演示了这一过程（点击可全屏查看）：

![阶段 1 动画](https://cms.clickhouse-dev.com:1337/uploads/animation_01_f638eedb98.gif)

**① 查询到达：**<br/>
一条查询抵达 ClickHouse 服务器。服务器[分析索引文件](https://clickhouse.com/docs/primary-indexes)，确定满足查询需要哪些压缩列 block。

**② 数据加载：**<br/>
如果*需要的* block 尚未被缓存，就从本地 SSD（例如 NVMe Gen3）读出，并自动放入 OS page cache。

**③ 内存内处理：**<br/>
压缩 block 以 50–100 GB/s 从 OS page cache 流入查询引擎，此时瓶颈是内存带宽而非磁盘。ClickHouse 以流式方式、逐 block 地在内存中完整处理数据，并使用多条独立的[并行车道](https://clickhouse.com/docs/optimize/query-parallelism)做解压、过滤、聚合与排序。

这些车道的数量由 `max_threads` 设置控制，其默认值等于可用 CPU 核数。

> 同一个设置也决定了在数据尚未缓存时用多少条并发流从磁盘读取，从而实现并行加载、最大化吞吐，正如动画所示。

**④ 结果生成：**<br/>
处理后的数据按需[合并](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#-multi-core-parallelization)并限制行数，最终查询结果返回给客户端。

### 内存缓存策略

ClickHouse 依赖 OS page cache，它对读写都透明。这带来了**读穿透缓存**（read-through caching，数据读过之后留在内存中）和**写穿透缓存**（write-through caching，新写入的数据立刻被缓存，因而无需落到磁盘即可查询）。只要数据装得进内存，它就留在缓存里；装不下，操作系统就按 LRU 淘汰最久未使用的页，给新页腾位置。

为了进一步降低延迟，ClickHouse 还提供可选的[**未压缩 block 缓存**](https://www.youtube.com/watch?v=-N6N-WKEiLs&t=202s)。它把高频访问 block 的未压缩版本留在内存里，消除热数据的解压开销。虽然解压本身很快，但对频繁的短查询而言，完全跳过解压既能降延迟也能提吞吐。

这个缓存[默认关闭](https://clickhouse.com/docs/operations/settings/settings#use_uncompressed_cache)，因为未压缩 block 占用的内存远多于压缩 block——尤其考虑到 ClickHouse 通常有很高的压缩比。

> 有意思的是，正如 Alexey Milovidov 在[这个演讲](https://presentations.clickhouse.com/2021-meetup53/optimizations/)中展示的，**在内存中处理压缩数据，往往比处理未压缩数据更快**。

当数据位于传统 shared-nothing 部署的本地磁盘时，这些优化效果很好。可当存储不再是本地的，会发生什么？

## 阶段 2：云上计算节点的本地缓存

在 ClickHouse Cloud 里，缓存的工作方式与传统 shared-nothing 集群不同。计算与存储是[解耦](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#clickhouse-cloud-enters-the-stage)的，所有计算节点读取同一份共享对象存储。它们不再管理独立分片，而是作为副本，从一个几乎无限大的分片读取。

但共享存储带来了新挑战，尤其是在性能方面。

### 对象存储真正的瓶颈：延迟

对象存储的吞吐可以相当不错，但它的高访问延迟往往才是真正的性能瓶颈。为缓解这一点，ClickHouse Cloud 的计算节点直挂 SSD，用作本地 [filesystem cache](https://youtu.be/-N6N-WKEiLs?si=YPu4rElfPOkC86Vd&t=354)，在「慢但持久」的对象存储与「快但易失」的内存之间提供中间层。

下面是这几层的对比：

| 层级 | 延迟（99.99%） | IOPS | 吞吐 |
|------|----------------|----------|--------------|
| S3 | 500 ms | 5K | 2 GB/sec |
| SSD | 1 ms | 100K | 4 GB/sec |
| Memory | 250 ns | 100M | 100 GB/sec |

> 与本文描述的分布式缓存工作完全独立，我们也在试验把 **Amazon S3 Express One Zone**——AWS 上最快的云对象存储类别，提供**个位数毫秒延迟**——接入我们的**主存储**和**缓存层**，以探索潜在的性能与成本改进。[了解更多 →](https://aws.amazon.com/blogs/storage/clickhouse-cloud-amazon-s3-express-one-zone-making-a-blazing-fast-analytical-database-even-faster/)

如表所示，内存的尾延迟（99.99 百分位）比 S3 快上百万倍，吞吐也高出若干数量级。SSD 居于中间——比 S3 快得多，但仍远不及内存。

而 S3 与 SSD 之间的**吞吐差距**（在典型 EC2 机器上，比如 m7gd.16xlarge，典型 ClickHouse Cloud 配置下是 2 GB/s 对 4 GB/s）看起来不大，但这个数字本身已经是重度优化的结果。

> S3 的原始吞吐通常只有每线程几百 MB/s。ClickHouse 用**多线程读取**和**异步预取**才做到多 GB/s。细节可看 [Kseniia 的深入讲解](https://www.youtube.com/watch?v=gA5U6RZOH_o&list=PL0Z2YDlm0b3iNDUzpY1S3L_iV4nARda_U&index=17)，她就是本节所述 filesystem cache 的核心开发者。

但即便如此，**延迟差距依然是压倒性的**：数百毫秒对微秒或纳秒。与吞吐不同，延迟很难被隐藏或并行化。当每次读都要几百毫秒时，再多的多线程读取也救不回来。对象存储就是访问慢，仅此而已。

这就是为什么在许多真实分析型查询中，延迟成为主导瓶颈。你没法靠扇出足够的 I/O 把这份延迟藏起来。

{{< figure src="/images/posts/clickhouse/blog-0128-building-a-distributed-cache-for-s3/01-layers.svg" caption="四层存储的延迟与吞吐：S3 慢在尾延迟（约 500 ms），SSD 便宜量大但仍是毫秒级，内网互联接近微秒级，内存才是纳秒级——分布式缓存就插在 SSD 与内存之间。" >}}

* **短查询**通常只触及少数几个压缩 block。
* **分散访问模式**涉及许多小的、不相邻的读。

两种情况下带宽都帮不上忙，**延迟才是上限**。

这就是为什么**把热数据缓存在贴近查询引擎的地方**如此关键——不只是为了带宽，更是为了那种「感觉是瞬间」的速度。filesystem cache 干的正是这件事：让查询免于对象存储的高延迟。

### filesystem cache：不止于热数据

除了缓存热表数据，ClickHouse Cloud 中基于磁盘的 filesystem cache 还会：

* **缓存表元数据**，比如二级[数据跳过索引](https://clickhouse.com/docs/optimize/skipping-indexes)与 [mark 文件](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes#mark-files-are-used-for-locating-granules)。

* **存储查询中间数据**，用于聚合、排序和 join（即 spill-to-disk）。

* **缓存外部文件**，来自远端数据源（例如[查询 Parquet 文件](https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics)时）。

### filesystem cache 如何工作

filesystem cache 同时处理读和写：

* **写穿透缓存：** 新数据写入时，同时落到 filesystem cache 和对象存储。这不仅包括 `INSERT`，也包括[后台合并](https://clickhouse.com/docs/merges)产生的 merged part。这保证了持久性，但并不能掩盖对象存储的写延迟。幸运的是，OS page cache 会自动把刚写过的文件留在内存里，构成一个快速的二级缓存：SSD + RAM。

* **读穿透缓存：** 当数据从对象存储（例如 S3）流式读入时，会写入本地 filesystem cache。这避免了重复下载，让后续查询能以本地磁盘速度访问远端数据。

如果缓存盘写满，filesystem cache 会淘汰最久未使用的数据以腾出空间。而且由于 ClickHouse [table part](https://clickhouse.com/docs/parts)中的列文件是不可变的，通常无需显式让缓存失效。

下面的动画展示了读穿透缓存在实践中的样子（点击可全屏查看）：

![读穿透缓存动画](https://cms.clickhouse-dev.com:1337/uploads/animation_02_156e1149a3.gif)

ClickHouse Cloud 中热表数据的高层流程与传统 shared-nothing 服务器相似，但有几处重要差异：

**① 查询到达**<br/>
查询被路由到 ClickHouse Cloud 的一个计算节点。与传统服务器不同，这个节点访问的是对象存储（例如 S3）里的共享数据，而不是本地磁盘。

**② 从对象存储加载数据**<br/>
如果所需数据尚未缓存，它会以多线程读取加异步预取的方式从共享对象存储流入（如上动画所示），并写入基于磁盘的 filesystem cache。

**③ 内存缓存**<br/>
当 block 从 filesystem cache 载入时，OS page cache 会自动加速后续访问，就像传统本地磁盘部署一样。

**④ ⑤ 内存内执行**<br/>
查询引擎并行、逐 block 地处理数据，从 OS page cache 以约 50–100 GB/s 流入执行车道，瓶颈是内存带宽。

### 为什么我们需要更好的东西

下面的动画展示了 ClickHouse Cloud 传统热数据缓存的一个根本局限（点击可全屏查看）：

![缓存孤岛动画](https://cms.clickhouse-dev.com:1337/uploads/animation_03_bb8f9f8001.gif)

动画内容是这样的：

**查询路由**（①–②）<br/>
查询到达 ClickHouse Cloud 的负载均衡器，被路由到某个计算节点（例如 node 2；对这条查询而言 node 1 和 node 2 都从冷缓存开始）。

**本地缓存**（③）<br/>
Node 2 处理查询，从对象存储拉取所需热表数据，并存入自己的本地 filesystem cache 与 OS page cache。

### 缓存孤岛

如果一条 ④ 后续查询被 ⑤ 路由到 node 1，它访问不到 node 2 缓存的数据，必须重新从对象存储拉取同一份数据，把自己的缓存从零焐热。

本地、按节点的 filesystem cache 对单节点稳定性来说是够用的。但在这个弹性、无状态计算的世界里，它们不够：

* **热数据不可迁移**：每个节点有自己孤立的缓存。
* **缓存努力无法共享**：一个节点做的工作帮不到其他节点。
* **扩容等于从头开始**：增加或替换节点会丢弃所有热数据。

落实在实践中，这意味着：

* 你纵向扩到更大的节点，但它以冷状态启动，没有任何缓存数据。
* 你加一个节点横向扩容，但它必须从对象存储重新拉取全部数据。
* 几秒前还很快的查询，会在等待数据重新流入时卡住。
* 计算拓扑一变，热数据立刻变冷。

一句话，本地缓存能提升重复查询的性能，但只对做过工作的那个节点有效。要让缓存在云原生世界里真正有效，我们需要一个共享的方案。

## 阶段 3：分布式缓存

孤立的缓存、重复的工作、冷启动，这些拦住了云原生的弹性。于是我们构建了分布式缓存：一个共享网络服务，封装 filesystem cache，让热数据能被所有 ClickHouse 计算节点快速访问。节点不再本地重建缓存，而是把读写请求发往同一个共享缓存。

下面掀开引擎盖，看分布式缓存凭什么快、凭什么可扩展、凭什么适应云环境。

### 技术栈里的新一层：网络

ClickHouse Cloud 把本地 filesystem cache 变成了共享网络服务——之所以可行，全靠现代网络的高带宽与低延迟。

在 AWS 上，同一个可用区内的网络延迟可以低至 100–250 µs，比 S3 约 500 ms 的尾延迟快几百倍。网络吞吐通常为 1.5 到 12.5 GB/s，往往追平甚至超过本地 SSD。高吞吐实例可达 100 Gbps（12.5 GB/s），特殊配置还能更高。

下面是网络层与其他存储层在延迟和吞吐上的对比：

| 层级 | 延迟 | IOPS | 吞吐 |
|---------|----------------|----------|---------------------|
| S3 | 500 ms | 5K | 2 GB/sec |
| SSD | 1 ms | 100K | 4 GB/sec |
| Network | 100–250 µs | | 1.5–12.5 GB/sec |
| Memory | 250 ns | 100M | 100 GB/sec |

得益于这些特性，走网络的分布式缓存把延迟落在了 SSD 与内存之间——位置刚好。而且和之前的本地 filesystem cache 一样，它**解决了对象存储的核心瓶颈**：延迟。

**它还能扩展。** 因为热表数据现在**分布在多个缓存节点上**，ClickHouse 可以**并行**取 block，把吞吐拉满。节点足够多时，这种**叠加吞吐**足以媲美内存速度——**几十乃至上百 GB/s**（稍后细说原理）。

与前任一样，分布式缓存把热数据拉近查询引擎：先进 SSD，再直接进计算节点内存，支撑实时分析所需的低延迟执行。

### 为无状态计算而建

这套架构让 ClickHouse 计算节点可以是无盘、无状态的机器，而分布式缓存节点则是磁盘优化、专门为以高吞吐低延迟管理与服务热数据而打造的。

### 按可用区部署

分布式缓存按可用区部署，避免跨区流量及其成本。它既可以区内部署（延迟更低），也可以跨区部署（命中率更高，但延迟和成本也更高）。缓存被多个 ClickHouse Cloud 服务共享，但每个服务都通过完善的认证与加密完全隔离。

### 不止于表数据

分布式 filesystem cache 也承担本地缓存此前的那些附加职责：缓存表元数据（比如二级数据跳过索引与 mark 文件）、存放临时数据（例如 spill-to-disk），以及缓存外部文件（包括数据湖表文件）。

### 如何工作

与之前的本地按节点 filesystem cache 一样，分布式缓存同时使用**读穿透缓存**（在查询过程中填充自己）和**写穿透缓存**（在 `INSERT` 与 table part 合并之后让新数据保持热、随时可查）。

下一个动画展示 ClickHouse Cloud 分布式缓存的读穿透缓存（点击可全屏查看）：

![分布式缓存读穿透](https://cms.clickhouse-dev.com:1337/uploads/animation_04_3e2f8be0e5.gif)

**① 查询到达：**<br/>
查询抵达 ClickHouse Cloud 服务，由负载均衡器选择由哪个计算节点处理。

**② 节点选择：**<br/>
查询被路由到某个计算节点（例如 node 2）。一开始 node 1 和 node 2 对这条查询都是冷缓存。

**③ 缓存查找与加载：**<br/>
如果所需数据不在计算节点内存中（见下文「用户态 page cache」），就从分布式缓存取。该服务运行在同一可用区内多台专用缓存节点上。每台节点通过[一致性哈希](https://en.wikipedia.org/wiki/Consistent_hashing)拥有一部分热表数据，从对象存储拉取缺失的 block，存到本地 SSD，并透明地通过 OS page cache 留在内存中。

**④ 并行取数：**<br/>
计算节点并行地从多个缓存节点拉取所需 block。如前所述，缓存预热后的数据访问延迟介于 SSD 与内存之间，聚合吞吐可以超过本地 SSD，达到 50–100 GB/s 甚至更高。

{{< figure src="/images/posts/clickhouse/blog-0128-building-a-distributed-cache-for-s3/02-flow.svg" caption="分布式缓存的读路径：计算节点先查内存中的 userspace page cache，未命中则按一致性哈希并行向多个缓存节点取 block，缓存节点负责回源对象存储并把数据留在本地 SSD 与内存里。" >}}

### 其他节点可即时复用缓存

预热之后，分布式缓存真正的威力在于任何计算节点都能立刻复用缓存数据。如果 ⑤ 下一条查询被 ⑥ 路由到另一个节点（例如 node 1），它可以直接从低延迟的分布式缓存取走热数据，完全不必访问高延迟的对象存储。

### 用用户态 page cache 做 RAM 缓存

RAM 依然是最快的一层，所以把热数据缓存在内存里对查询速度至关重要。由于 ClickHouse Cloud 计算节点不再用本地磁盘做缓存，也就无法依赖 OS page cache，我们引入了[用户态 page cache](https://clickhouse.com/docs/operations/userspace-page-cache)：一个内存层，用于缓存从分布式缓存或远端文件读出/写入的数据。

到这里拼图就完整了：一套完全解耦的缓存架构，提供低延迟、随并行度扩展，并支撑无状态计算。

接下来看整套缓存栈的表现，与传统的部署方式以及 ClickHouse Cloud 此前各阶段做对比。

## ClickHouse 热数据缓存基准测试

我们测试了每个缓存阶段，看它们实践中的表现。

> 分布式缓存仍在测试中，尚未完全优化或扩到最大规模，因此这里的结果还不代表最终的生产性能。

我们在同一份数据集上测了两条查询：

* **吞吐型查询** —— 全表扫描，测试聚合读取带宽。

* **延迟敏感型查询** —— 一条带分散、不相邻读取的小查询，压的是访问延迟。

我们在三个缓存阶段上都[跑过](https://github.com/ClickHouse/examples/tree/main/blog-examples/caches/hot-data)这些基准：

1. 一台配 **SSD 的 shared-nothing 自管理服务器**。

2. **使用传统本地 filesystem cache 的 ClickHouse Cloud**。

3. **使用新分布式 filesystem cache 的 ClickHouse Cloud**。

所有环境硬件相近：

* **自管理服务器**：m6i.8xlarge EC2 实例（32 核、128 GB RAM）。

* **ClickHouse Cloud 计算节点**：每节点 30 核、120 GB RAM。

* **分布式缓存后端**：每个可用区 8 台专用缓存节点。

为确保热查询只命中缓存数据，我们用了 [Amazon reviews 数据集](https://clickhouse.com/docs/getting-started/example-datasets/amazon-reviews)，它压缩后能完整装进 RAM（32 GB）：

```sql
SELECT
    formatReadableQuantity(sum(rows)) AS rows,
    round(sum(data_uncompressed_bytes) / 1e9) AS data_size_gb,
    round(sum(data_compressed_bytes) / 1e9) AS compressed_size_gb
FROM system.parts
WHERE active AND database = 'amazon' AND table = 'amazon_reviews';
```

```text
┌─rows───────────┬─data_size_gb─┬─compressed_size_gb─┐
│ 150.96 million │           76 │                 32 │
└────────────────┴──────────────┴────────────────────┘
```

### 吞吐基准：全表扫描

我们这样跑全表扫描：

```sql
SELECT count()
FROM amazon.amazon_reviews
WHERE NOT ignore(*);
```

这次扫描触及所有压缩列，非常适合测试端到端缓存吞吐。

下图是结果：

![全表扫描结果](https://cms.clickhouse-dev.com:1337/uploads/Blog_caches_002_4142f575eb.png)

下面五种配置跑的都是同一个全表扫描。结果如下：

**① shared-nothing 自管理服务器**<br/>
这是 SSD + OS page cache 的基线。SSD 是 gp3 EBS 卷，16k IOPS、最大吞吐 1000 MiB/s，是该 m6i.8xlarge 实例上最快的 EBS 选项。

* 冷跑：[29.7 s](https://github.com/ClickHouse/examples/tree/main/blog-examples/caches/hot-data/shared-nothing#cold-query-run) —— 从 SSD 全表扫描，无缓存命中。

* 热跑：[5.4 s](https://github.com/ClickHouse/examples/tree/main/blog-examples/caches/hot-data/shared-nothing#hot-query-run) —— OS page cache 把所有热数据留在内存中。

**② 使用本地 filesystem cache 的 ClickHouse Cloud**<br/>
单个计算节点，直挂 SSD 作为 S3 的本地缓存。

* 冷跑：[18.7 s](https://github.com/ClickHouse/examples/tree/main/blog-examples/caches/hot-data/cloud-today#cold-query-run---single-node) —— 虽然是从对象存储取数，[多线程读取与预取](https://www.youtube.com/watch?v=gA5U6RZOH_o&list=PL0Z2YDlm0b3iNDUzpY1S3L_iV4nARda_U&index=16)仍然跑赢了自管理环境里的全 SSD 扫描。

* 热跑：[3.8 s](https://github.com/ClickHouse/examples/tree/main/blog-examples/caches/hot-data/cloud-today#hot-query-run---single-node) —— OS page cache 把热数据留在内存中，执行很快。
  注意：核数与 ① 相近，性能上的小幅差异来自 CPU 型号。

**③ 分布式缓存（初次预热）**<br/>
单节点把数据加载进冷的分布式缓存和自己的用户态 page cache。

* 冷跑：[19.1 s](https://github.com/ClickHouse/examples/tree/main/blog-examples/caches/hot-data/cloud-distributed-cache#initial-warm-up-run---cold---single-node) —— 与 ② 相近。

* 热跑：[3.9 s](https://github.com/ClickHouse/examples/tree/main/blog-examples/caches/hot-data/cloud-distributed-cache#initial-warm-up-run---hot---single-node) —— 用户态 page cache 把所有热数据留在内存中。

**④ 分布式缓存（后续节点）**<br/>
第二个节点，用户态 page cache 是冷的，从已经预热的分布式缓存取热数据。

* 冷跑：[10.3 s](https://github.com/ClickHouse/examples/tree/main/blog-examples/caches/hot-data/cloud-distributed-cache#subsequent-node-run---cold---single-node) —— 不必碰对象存储，直接从分布式缓存走网络取。值得注意的是，这比从 S3 取数**快了近 2 倍**，比自管理 SSD 环境**快约 3 倍**。而且这个性能**还能继续扩展**：加更多缓存节点、提高并行度、把可用网络带宽吃满。<br/><br/>

* 热跑：[3.8 s](https://github.com/ClickHouse/examples/tree/main/blog-examples/caches/hot-data/cloud-distributed-cache#subsequent-node-run---hot---single-node) —— 与此前热用户态 page cache 的各种配置完全一致。

**⑤ 分布式缓存（6 个后续并行节点）**<br/>

六个冷启动的计算节点并行查询，全部从已预热的分布式缓存读取。

* 冷跑：[4.4 s](https://github.com/ClickHouse/examples/tree/main/blog-examples/caches/hot-data/cloud-distributed-cache#6-subsequent-parallel-nodes---cold-run) —— 比 ① 的*热*跑还快。

* 热跑：[0.7 s](https://github.com/ClickHouse/examples/tree/main/blog-examples/caches/hot-data/cloud-distributed-cache#6-subsequent-parallel-nodes---hot-run) —— 比 ① 的*热*跑快 8 倍，这得益于并行读取与共享缓存状态带来的[超线性](https://www.youtube.com/watch?v=ISaGUjvBNao&t=2035s)扩展。<br/><br/>我们只是往集群里加了**更多无状态计算节点**，就这些。在自管理的 shared-nothing 部署上，要达到同等并行度需要手工**重新分片、在节点间重分布数据**，这是个复杂耗时的操作；缩回去还得再来一遍。在 ClickHouse Cloud 里，这只是弹性伸缩。

> 共享缓存 + 弹性计算 = 即便冷启动也把本地 SSD 甩在身后的性能。

### 延迟基准：分散读

查询变小时，瓶颈就从吞吐变成了**延迟**。这个基准用的是一条带**分散、不相邻读取**的小查询，数据量小到无法把 I/O 打满，因此延迟成为主导因素：

```sql
SELECT *
FROM amazon.amazon_reviews
WHERE review_date in ['1995-06-24', '2015-06-24', …]
FORMAT Null;
```

对这类查询，ClickHouse 没办法扇出足够多的 I/O 请求用带宽把延迟藏起来，性能取决于每一次小读有多快完成。

结果如下：
![分散读结果](https://cms.clickhouse-dev.com:1337/uploads/Blog_caches_003_5834a2afa1.png)

下面拆解各配置在延迟敏感基准上的表现：

**① shared-nothing 自管理服务器**<br/>
低延迟访问的基线：SSD + OS page cache。

* **冷跑**：[0.18 s](https://github.com/ClickHouse/examples/tree/main/blog-examples/caches/hot-data/shared-nothing#cold-run) —— 直接从 SSD 读。

* **热跑**：[65 ms](https://github.com/ClickHouse/examples/tree/main/blog-examples/caches/hot-data/shared-nothing#hot-run) —— 通过 OS page cache 达到内存级访问。

**② 使用本地 filesystem cache 的 ClickHouse Cloud**<br/>
一个计算节点，用本地 SSD 缓存 S3，外加 OS page cache。

* 冷跑：[0.46 s](https://github.com/ClickHouse/examples/tree/main/blog-examples/caches/hot-data/cloud-today#cold-run---one-node) —— 因为要等第一次 S3 访问的延迟，比 ① 慢。

> 与上面的吞吐基准不同——那里多线程读取与预取让 ClickHouse Cloud 即便从 S3 取数也能跑赢基于 SSD 的服务器——这个优势在这里消失了。对小的分散读，往往没有足够数据可以高效分发到多个 I/O 线程。即便读是并行发出的，查询性能最终仍被尾延迟卡住，也就是最慢的那一次单读。此时瓶颈是延迟而非带宽，于是 S3 反而不如 SSD。

* 热跑：[60 ms](https://github.com/ClickHouse/examples/tree/main/blog-examples/caches/hot-data/cloud-today#hot-run---one-node) —— 与 ① 几乎一致。

**③ 分布式缓存（初次预热）**<br/>
分布式缓存和用户态 page cache 都是冷的。

* **冷跑**：[0.42 s](https://github.com/ClickHouse/examples/tree/main/blog-examples/caches/hot-data/cloud-distributed-cache#initial-warm-up-run---cold---single-node-1) —— 与 ② 相近。

* **热跑**：[59 ms](https://github.com/ClickHouse/examples/tree/main/blog-examples/caches/hot-data/cloud-distributed-cache#initial-warm-up-run---hot---single-node-1) —— 与其他热用户态 page cache 的结果一致。

**④ 分布式缓存（后续节点）**<br/>
分布式缓存是热的，但这个计算节点的用户态 page cache 仍是冷的。

* 冷跑：[0.21 s](https://github.com/ClickHouse/examples/tree/main/blog-examples/caches/hot-data/cloud-distributed-cache#subsequent-node-run---cold---single-node-1) —— 数据走网络从分布式缓存拉取，完全绕开 S3。这几乎和配 SSD 的自管理 shared-nothing 服务器一样快，而本地什么都没存。<br/><br/>

* 热跑：[59 ms](https://github.com/ClickHouse/examples/tree/main/blog-examples/caches/hot-data/cloud-distributed-cache#subsequent-node-run---hot---single-node-1) —— 与最快的路径持平。

> 我们同时拿到了 SSD 级延迟和内存级延迟，且零本地存储。

## 影响与下一步

通过把缓存从计算中解耦，分布式缓存让 ClickHouse Cloud 的弹性、无状态计算节点都能获得快速、一致的热数据访问。

它带来：

* **更快的预热**：任何计算节点都能从分布式缓存取到缓存数据，延迟远低于对象存储，冷启动时无需再从存储重新下载。

* **缓存努力共享**：一个节点做过的工作，其他节点都受益。

* **弹性伸缩**：随意增删计算节点或调整规格，都不会丢缓存数据。

* **无状态计算**：无需在本地持久化数据，重启后也不必重建缓存。

在测试数据集上的基准展示了这如何转化为真实性能收益，有两个关键胜利：

* **吞吐**：在全表扫描中，冷查询比自管理 SSD 环境快最多 **4 倍**，靠的是共享缓存与计算节点间的并行取数。

* **延迟**：对小规模分散读，冷查询达到 SSD 级性能；热查询做到 **60 ms 以内**的内存级延迟。全程没有本地存储。

这些结果表明，云原生缓存可以交付 SSD 级甚至更好的性能，而不依赖本地磁盘。这是一个基础性的转变，让 ClickHouse Cloud 更快、更有弹性、运维更简单——尤其在动态、高并发的环境里。

分布式缓存目前支持 S3 与 GCS，对 Azure Blob Storage 的支持正在路上。

想试试吗？分布式缓存私有预览现已开放。[申请早期访问](https://clickhouse.com/cloud/distributed-cache-waitlist)，一起塑造低延迟分析的未来。

## 总结

- **瓶颈是延迟，不是带宽**：S3 的尾延迟约 500 ms，比 SSD 慢两个数量级、比内存慢六个数量级；分散读和短查询无法靠多线程扇出摊薄，所以必须把热数据挪到近处。
- **三级演进是同一套逻辑的迁移**：OS page cache → 本地 filesystem cache → 共享分布式缓存，读穿透与写穿透的语义没变，变的只是缓存坐在哪、谁能用。
- **共享缓存改变了扩容的成本模型**：本地缓存时代，加节点意味着冷启动重拉；分布式缓存时代，新节点直接复用别人已焐热的数据，于是「冷启动比对手热跑还快」成为可能。
- **一致性哈希 + 并行取数是吞吐来源**：热数据按哈希分散到多个缓存节点，计算节点并行拉取，聚合吞吐可超过本地 SSD，达到 50–100 GB/s。
- **代价与边界**：按可用区部署以避免跨区流量；分布式缓存仍在测试期，数字不代表最终生产性能；目前支持 S3 与 GCS，Azure Blob 尚未就绪。
- 一句话：把缓存从「节点的一部分」变成「共享的一层」，是存算解耦架构补齐最后一块短板的关键动作。
