# 我们如何把 1000 亿行的裸 GROUP BY 压到一秒以内

> 原文标题：How we scaled raw GROUP BY to 100 B+ rows in under a second
> 原文链接：https://clickhouse.com/blog/clickhouse-parallel-replicas
> 发布日期：2025-09-03

---

## 核心要点

- ClickHouse Cloud 的 **parallel replicas** 让单条查询（包括复杂的 GROUP BY）自动摊到集群**所有节点的所有核**上：100 个节点、89 核/节点就是 8,900+ 核参与同一条查询。
- 同一份查询、同样的数据，**1000 亿行**在单节点 89 核上是 **16.581 秒**，打开 parallel replicas 后是 **414 毫秒**，吞吐 **241.83 B 行/秒（1.45 TB/s）**，且没有预聚合、没有数据重分布。
- 单节点纵向扩展在 GROUP BY 上几乎线性：**100 亿行**从 1 核 78.7 秒降到 64 核 1.9 秒，说明「每核一条流水线 + 合并可合并的局部状态」这个模型本身不浪费核。
- 横向扩展在数据量大时才划算：**100 亿行**从 1 节点 14.2 秒到 100 节点 0.55 秒；**1 万亿行**时 10→20 节点提速 **2.02 倍**、20→40 节点 **2.28 倍**，超过线性。
- 局部状态的大小决定效率：`sum`/`count` 状态只有一两个数，`uniq` 状态约 **58 MiB/节点**，`uniqExact` 约 **225 MiB/节点**（约 4 倍），网络回传与合并开销随之上升。
- 两个护栏决定「要不要用、用几个」：`parallel_replicas_min_number_of_rows_per_replica` 判断每个副本能不能分到足够多的行，`max_parallel_replicas`（默认 1000）封顶节点数。

## 导读

这篇文章要回答的是：ClickHouse 一直以 GROUP BY 快著称，但当数据涨到千亿、万亿行，单机 89 核也扛不住的时候怎么办？答案是 parallel replicas——把一条查询在运行时切成 granule 片段，分发给集群里所有无状态计算节点，每个节点只回传可合并的部分聚合状态，由 coordinator 做最终合并。文章先用大量动画演示「30M → 1B → 100B」的量级跃迁，再回头解释执行模型为什么能这么切，最后给出纵向/横向扩展的完整基准数据和两个决定是否启用的护栏设置。读完你会知道这套机制什么时候真的省钱省时间，什么时候协调开销会把收益吃掉。

---

想象一条千亿行的查询，响应速度却像在操作交互式表格。

ClickHouse Cloud 现在可以把**单条查询**——哪怕是复杂的 **GROUP BY**——自动摊到**成千上万个核**上。

我们把这个能力叫作 **parallel replicas**，但名字不重要，重要的是效果：

**1000 亿行聚合在不到半秒内完成，不需要预聚合，也不需要重分布数据。**

加节点，然后跑就行：

![t1_414ms.gif](https://cms.clickhouse-dev.com:1337/uploads/t1_414ms_socials_3df382020f.gif)

*注：同一条查询在循环里反复重跑。第一次跑得太快，你几乎看不见，所以动画让查询不断重复，好让速度变得可见。*

* **耗时：**0.414 秒

* **处理行数：**100 B

* **吞吐：**241.8 B 行/秒（1.45 TB/s）

## 无限的横向查询扩展

那个演示不是障眼法。它由 ClickHouse Cloud 的一项新能力驱动——**[parallel replicas](https://clickhouse.com/docs/deployment-guides/parallel-replicas)**，它解锁了我们追了很多年的东西：**无限的横向查询扩展**。

在云上扩展查询可以像拧旋钮：**加节点，结果更快。**

本质上这是**按需的虚拟分片**，而且不需要任何数据搬动。

![Parallel Replicas-animation-05.gif](https://cms.clickhouse-dev.com:1337/uploads/Parallel_Replicas_animation_05_37a80e1eca.gif)

这是一个开源特性，目前在 Cloud 上处于 beta（很快 GA）。它让 ClickHouse 把「一台 90 核的机器」和「100 台共 9,000 核的机器」看得一样。

> 一条查询不再绑定在单个计算节点上，它可以跑在集群里**所有节点的所有核**上。

这意味着：

* **弹性**——加节点，查询立刻变快。

* **简单**——不需要重排数据，改一个设置就行。

* **规模化下的交互速度**——1000 亿行以上仍在一秒内。

如果你来自 Spark 或 BigQuery、Snowflake 这类经典云数仓，这个感觉会很熟悉：大规模并行处理（[MPP](https://en.wikipedia.org/wiki/Massively_parallel)），但**更轻**。

眼下，可以把 parallel replicas 当作 GROUP BY 性能的新基准：这个定义分析速度的操作，现在会随着你给它的核数线性扩展。

## 为什么 GROUP BY 是分析的心跳

有些最优雅的系统只把一件事做到极致。钢笔的存在是为了把墨水优雅地落到纸上。grep 这类 Unix 工具只做一件事，但做到完美。ClickHouse 起步时也是同样的精神：**把 GROUP BY 做得比任何东西都快**。

![Parallel Replicas.001.png](https://cms.clickhouse-dev.com:1337/uploads/Parallel_Replicas_001_99219ab333.png)

> "It was intended to solve just a single task: to filter and aggregate data as fast as possible. In other words, just to do GROUP BY." — Alexey Milovidov，ClickHouse 的发明者，[在 BDTC 2019 上](https://www.youtube.com/watch?v=ZOZQCQEtrz8&t=103s)
>（它本来只是为了解决一个任务：尽可能快地过滤和聚合数据。换句话说，就是做 GROUP BY。）

想象一下，对上百万甚至数十亿行做聚合，快到你怀疑是不是出错了。那是我[第一次被 ClickHouse 震住](https://www.youtube.com/watch?v=xqdoVSZYtT8)的瞬间：*"肯定哪里出问题了。不可能这么快吧？真的假的？"*

**GROUP BY 几乎处在每条分析查询的核心**，它驱动着[可观测性仪表盘](https://clickhouse.com/use-cases/observability)、支撑着把自然语言变成 SQL 的[对话式 AI](https://www.linkedin.com/posts/alasdair-brown_how-does-your-choice-of-database-affect-your-activity-7359584224250585089-QgQ1)、[面向 agent 的分析](https://clickhouse.com/blog/agent-facing-analytics)，以及两者之间的一切。把 GROUP BY 做快，几乎所有分析负载都会变快。

> VLDB 2025 上一项针对真实 BI 负载的研究[发现](https://www.vldb.org/pvldb/vol18/p5126-bress.pdf)，**超过一半的查询包含 GROUP BY**，印证了它在分析中的中心地位。

ClickHouse 就是为此而建的。但随着负载增长、查询变复杂，期望也在抬高。即使数据量爆炸、集群扩展到上百个节点，引擎也必须让 GROUP BY 保持快。

这篇文章讲我们如何应对这个挑战：先来一个快速演示，然后详细剖析执行模型——它让 GROUP BY 从单核干净地扩到几千核。

## 以 ClickHouse 的速度做 GROUP BY

聊性能容易陷进毫秒数和图表里。不如直接*感受*一下快意味着什么。我们会用同一条 GROUP BY，在不同数量级的数据集上跑，从单机几百万行到集群上的数千亿行。

### 从小处开始：几百万行依然重要

四年前我第一次在 ClickHouse 里跑聚合时，以为哪里坏了：几百万行处理得比我眼睛能跟上的速度还快。

真实负载里几百万行依然有意义，所以先从一个简单的聚合开始，数据用 [UK property prices 数据集](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid)（截至 2025 年 8 月约 3000 万行，由英国政府持续更新）。这条查询按城镇汇总销售额并返回前三名：

```
USE uk_base; -- ~30M rows

SELECT
    town,
    formatReadableQuantity(sum(price)) AS total_revenue
FROM uk_price_paid
GROUP BY town
ORDER BY sum(price) DESC
LIMIT 3
SETTINGS
    enable_parallel_replicas = false;
```

### 单节点 3000 万行（89 核）

我们通过 clickhouse-client 连到 ClickHouse Cloud，关闭 parallel replicas（`enable_parallel_replicas = 0`）。

**注：**这是**同一条查询在循环里反复重跑**。第一次跑得太快你几乎看不见，所以动画反复执行同一条查询，让速度可见。

![M30-33ms.gif](https://cms.clickhouse-dev.com:1337/uploads/M30_33ms_cd62cb2804.gif)

* 耗时：**33 毫秒**

* 处理行数：**3,045 万**

* 吞吐：**9.212 亿行/秒**，**4.61 GB/s**

> 一次[眨眼](https://www.ucl.ac.uk/news/2005/jul/blink-and-you-miss-it)要 100–150 毫秒。这条查询 33 毫秒跑完，大约只有**四分之一次眨眼**，接近[相机快门按下的时间](https://www.davemorrowphotography.com/shutter-speed-chart?utm_source=chatgpt.com#Shutter_Speed_Chart_Camera_Technique_Video)。

### 往大处扩：十亿成了新的百万

今天的数据集经常是十亿、万亿甚至千万亿级别。[Tesla 曾为压测往 ClickHouse 灌入超过一千万亿行](https://clickhouse.com/blog/how-tesla-built-quadrillion-scale-observability-platform-on-clickhouse#proving-the-system-at-scale)。

那就扩吧。

### 10 亿行：眨两次眼

我们对 **10 亿行**跑**同一条查询**，仍然在单节点 89 核上：

```
USE uk_b1; -- 1B rows dataset

SELECT
    town,
    formatReadableQuantity(sum(price)) AS total_revenue
FROM uk_price_paid
GROUP BY town
ORDER BY sum(price) DESC
LIMIT 3
SETTINGS
    enable_parallel_replicas = false;
```

![B1-207ms.gif](https://cms.clickhouse-dev.com:1337/uploads/B1_207ms_cf8596da1f.gif)

* 耗时：**207 毫秒**

* 处理行数：**10 亿**

* 吞吐：**48.3 亿行/秒**，**29.01 GB/s**

> 大约眨两次眼的时间，十亿行就分好组了。

### 1000 亿行：打个响指

现在跳到 **1000 亿行**，再跑同一条查询（单节点 89 核）：

```
USE uk_b100; -- 100B rows dataset

SELECT
    town,
    formatReadableQuantity(sum(price)) AS total_revenue
FROM uk_price_paid
GROUP BY town
ORDER BY sum(price) DESC
LIMIT 3
SETTINGS
    enable_parallel_replicas = false;
```

```
┌─town───────┬─total_revenue────┐
│ LONDON     │ 3.92 quadrillion │
│ BRISTOL    │ 359.61 trillion  │
│ MANCHESTER │ 266.83 trillion  │
└────────────┴──────────────────┘

3 rows in set. Elapsed: 16.581 sec. Processed 100.00 billion rows, 600.00 GB (6.03 billion rows/s., 36.19 GB/s.)
Peak memory usage: 572.19 MiB.
```

1000 亿行约 17 秒跑完。

吞吐不错（60.3 亿行/秒，36.19 GB/s），但耗时太长，没法做成动画循环展示。

该按下涡轮开关了。

**打开 parallel replicas** 之后，同一条查询会扇出到服务里**所有节点的所有核**：

```
USE uk_b100; -- 100B rows dataset

SELECT
    town,
    formatReadableQuantity(sum(price)) AS total_revenue
FROM uk_price_paid
GROUP BY town
ORDER BY sum(price) DESC
LIMIT 3
SETTINGS
    enable_parallel_replicas = true;
```

![t1-414ms.gif](https://cms.clickhouse-dev.com:1337/uploads/t1_414ms_734962036f.gif)

* 耗时：**414 毫秒**

* 处理行数：**1000 亿**

* 吞吐：**2418.3 亿行/秒**，**1.45 TB/s**

> **414 毫秒**是一次[打响指](https://en.wikipedia.org/wiki/Finger_snapping)或一次鼓掌的时间。就在那一刻，ClickHouse 以**每秒超过 1 TB** 的速度聚合了 **1000 亿行**。

BOOM。1000 亿行的亚秒级聚合，吞吐达到 TB/s 级。

那么 ClickHouse 是怎么做到的？让我们拆开看底层发生了什么，先从「ClickHouse 如何在单节点上把 GROUP BY 做快」讲起。

## ClickHouse 如何让 GROUP BY 变快

ClickHouse 快，是因为它把每条查询并行化到所有 CPU 核上：在[查询流水线](https://clickhouse.com/docs/guides/developer/understanding-query-execution-with-the-analyzer#query-pipeline)（物理查询计划）里使用**并行流**（*想象成高速公路的车道*）来构建**局部聚合状态**。

### 列式存储搭好舞台

ClickHouse 使用[列式存储](https://clickhouse.com/docs/parts)：查询只读被引用的列，因为列内压缩率高所以扫过的字节更少，并在连续内存上做向量化（SIMD）运算。结果是低 I/O、高算术密度——这正是「每个 CPU 核跑一条并行查询流水线流」的完美前提。

### 每个核一条流

ClickHouse **为每个 CPU 核跑一条并行查询流水线流**。每条流扫行、应用过滤、并行构建局部聚合状态。

查询引擎内部发生的是这些：

![Parallel Replicas-animation-01.gif](https://cms.clickhouse-dev.com:1337/uploads/Parallel_Replicas_animation_01_5c34c23bfa.gif)

**① 同时读多个 part 区间**

ClickHouse 同时从多个[data part](https://clickhouse.com/docs/parts)区间（经过[索引分析](https://clickhouse.com/docs/primary-indexes)选出的连续行块）读数据，分发到不同的流。

**② 并行过滤 + 聚合**

每条流处理自己的（不重叠的）区间，用[向量化执行](https://clickhouse.com/blog/cpu-dispatch-in-clickhouse)（SIMD）过滤行并更新局部状态。

**③ 合并局部状态**

所有流的局部状态合并成最终结果。这个合并步骤一般**在多个合并线程上并行执行**。不过也有一些特化的 GROUP BY 变体并非总是如此；[我们在持续扩展这些实现，让合并也能完全并行](/blog/clickhouse-release-25-11#parallel-merge-for-small-group-by)。

*（另外，如果查询计算**多个聚合**，比如 COUNT、SUM、MAX，每个聚合各自维护自己的局部状态，它们的**合并彼此并行**。）*

**④ 排序 + 限制**

合并后的结果排序，并应用查询里的 LIMIT 子句（如果有）。

**⑤ 返回答案**

最终结果发回客户端。

这个设计之所以成立，是因为流水线流并不直接算出最终值，而是构建**可合并的局部状态**，之后组合成唯一正确的结果。

### 为什么局部状态很重要

> 局部状态让并行成为可能。

*没有它*，GROUP BY 就无法在核之间、更无法在节点之间被高效切分。每个核（或节点）都必须看到某个分组的所有行。*有了它*，任何核（或节点）都能独立处理任意行子集，并输出可合并的状态，组合成一个正确结果。

这种灵活性带来了：

* **高效而直接的流水线流调度**：流不需要数据预先按 key 分区，它们可以扫任意区间。

* **动态负载均衡**：如果某条流碰上数据倾斜，[行可以被改道](https://clickhouse.com/docs/academic_overview#4-2-multi-core-parallelization)给其他流，保持整体吞吐；唯一重要的只是产出可合并的状态。

ClickHouse 把全部 [170+ 个聚合函数](https://sql.clickhouse.com/?query=U0VMRUNUICogCkZST00gc3lzdGVtLmZ1bmN0aW9ucwpXSEVSRSBpc19hZ2dyZWdhdGUKQU5EIGVtcHR5KGFsaWFzX3RvKQpPUkRFUiBCWSBuYW1l&chart=eyJ0eXBlIjoibGluZSIsImNvbmZpZyI6eyJ4YXhpcyI6InllYXIiLCJ5YXhpcyI6Ijk5dGhfYXZnX3RlbXAiLCJzZXJpZXMiOiJjb3VudHJ5IiwidGl0bGUiOiJUZW1wZXJhdHVyZSBieSBjb3VudHJ5IGFuZCB5ZWFyIn19&run_query=true&tab=results)（以及它们的[组合器](https://www.youtube.com/watch?v=7ApwD0cfAFI)）跨核并行化，并且如我们将展示的，也跨节点并行化。

现在再往里钻一层，看查询流水线的聚合阶段内部。

### GROUP BY 执行流水线内部

GROUP BY 查询由每条流水线流独立处理，使用*哈希聚合算法*：每条流维护一个内存哈希表，每个 key（例如 `town`）指向一个局部聚合状态。

> **GROUP BY 背后的哈希表**
>
> ClickHouse 并不只用一个哈希表，而是[30 多种特化变体](https://clickhouse.com/blog/hash-tables-in-clickhouse-and-zero-cost-abstractions)，由分组 key 的类型、基数、负载等因素自动选取。
>
> 正如 Andy Pavlo（CMU）[所说](https://www.youtube.com/watch?v=Vy2t_wZx4Is&t=3579s)："ClickHouse 是个变态系统——你们居然有 30 个版本的哈希表！"正是这种对底层细节的执念，让 GROUP BY 跑得这么快。

下面的动画展示了它在一条「按城镇求均价、再排序取第一」的查询上的运作：

![Parallel Replicas-animation-02.gif](https://cms.clickhouse-dev.com:1337/uploads/Parallel_Replicas_animation_02_7c5d14f827.gif)

**① 每条流构建自己的哈希表**

* **流 1**：London → (sum=500k, count=2)；Oxford → (sum=600k, count=1)

* **流 2**：Oxford → (sum=400k, count=1)；London → (sum=400k, count=1)

*（现实中所有流是并行跑的；动画为了清晰按顺序展示。我们也简化了哈希表：实际存储的是指向共享内存 arena 的指针，聚合状态在那里分配和更新。）*

**② 合并局部结果**

sum 和 count 组合成全局结果：

* **Oxford**：(600k+400k) / (1+1) = **500k**

* **London**：(500k+400k) / (2+1) = **300k**

> **为什么不直接对平均值再求平均？**
>
> 如果流 1 里 London 是 250k，流 2 里 London 是 400k，朴素地求平均得到 325k，是错的。通过合并 sum + count，ClickHouse 得到正确的 300k。

**③ 排序 + 限制**

合并后的分组排序、应用 LIMIT，返回最终结果。

### 优雅的并行

总之，局部状态同时带来了**独立性**和**正确性**：

* 独立性，因为任意流水线流都可以聚合任意行。

* 正确性，因为合并每次都能产出正确的最终结果。

这个想法美得简单：不妥协的并行。这正是 ClickHouse GROUP BY 的精髓。

### GROUP BY 局部状态的内存

**分组 key 的基数**（比如城镇数量）决定峰值内存：distinct 值越多，每条查询流水线流的哈希表条目越多。

ClickHouse 提供了一些优化：

* 如果分组 key 是**表排序 key 的前缀**，就可以按序扫描并[边扫边聚合](https://clickhouse.com/docs/sql-reference/statements/select/group-by#group-by-optimization-depending-on-table-sorting-key)。这样每条流一次只处理一小批分组的行，某个分组结束后就把结果往前推。这能压低内存，但限制了并行度，所以默认关闭。

* 如果内存耗尽，[ClickHouse 会把局部状态溢写到磁盘](https://clickhouse.com/docs/sql-reference/statements/select/group-by#group-by-in-external-memory)。

内存占用也取决于所选的**聚合函数**：

* **极小的局部状态** → `sum`、`count`、`min`、`max`、`avg`（就一两个数）

* **中等的局部状态** → `groupArray`（有界数组）

* **较大的局部状态** → `uniqExact`（按类型存储原始 distinct 值或其哈希；合并方式是求并集）

这些差异同时影响**内存占用**和**跨节点可扩展性**，是我们后面会 revisit 的主题。

所有这些优化叠加起来，让 GROUP BY 的性能随核数、随节点数扩展。我们来量一下。

## 我们如何测量

为了让结果清晰可复现，下面是所有基准使用的配置。我们跑了不同规模的 ClickHouse Cloud 服务，从单节点到启用 parallel replicas 的多节点集群。每个测试都用相同的数据集和查询，以便隔离并公平比较扩展效果。

所有基准都**完全可复现**。代码在[公开的 GitHub 仓库](https://github.com/ClickHouse/examples/tree/main/blog-examples/ParallelReplicasBench)里，可以跑在任何数据集/查询集上。框架支持**纵向扩展**（单节点更多核）和**横向扩展**（更多节点），并包含一个大规模 UK property prices 数据集的生成器。

生成器**复制已有行**。这听起来有点人造，但我们测试查询的 **GROUP BY key（county、town、district）保持不变**，所以结果会像自然增长那样扩展（Oxford 不会因为卖了更多房子就变成一个新城镇）。

我们用了：

* 一个跑 **ClickHouse v25.6** 的 **ClickHouse Cloud 服务**，**计算节点数可变**，区域为 **AWS us-east-2**

* 一台专用的 **EC2 m6i.8xlarge**（32 vCPU、128 GB 内存，同区域）通过 `clickhouse-client` 压测

每个配置下，每条查询跑 10 次。我们记录：

* **cold** —— 第一次跑（缓存关闭）

* **hot** —— 最快的热跑

* **hot_avg** —— 热跑的平均值

为清晰起见，本文只展示 **hot 结果**；仓库里有**完整数据**（cold、hot、hot_avg）以及关于 parallel replicas 执行的详细资料。

配置说清楚了，可以看结果了。先从纵向扩展开始——这里的性能取决于 GROUP BY 对单节点额外核的利用程度。

## 纵向扩展 GROUP BY（单节点更多核）

> **向上扩展变得简单**：所有基准都跑在 [ClickHouse Cloud](https://clickhouse.com/cloud) 上，那里[计算与存储解耦](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#clickhouse-cloud-enters-the-stage)。给节点加更多 CPU 核只是改个规格，ClickHouse 会自动把 GROUP BY 并行到这些核上。核更多 → 查询更快。

### 单节点并行还站得住吗？

下图展示我们那条示例 GROUP BY 查询在 **100 亿行**上，随核数增加在单节点上的扩展情况：

![Parallel Replicas.002.png](https://cms.clickhouse-dev.com:1337/uploads/Parallel_Replicas_002_e3637fba3f.png)

*完整结果（含行数、字节数、耗时的细分）在基准 GitHub 仓库的[这里](https://github.com/ClickHouse/examples/blob/3b6da4b0d0607d4debe5783021ffd2019058637e/blog-examples/ParallelReplicasBench/results/2025-08-30_vert_uk_b10_n1_c1-2-4-8-16-32-64-89_r10_nocachedrop/summary_matrix-nodes-1_cores-1_2_4_8_16_32_64_89_2025-08-30_130631.json)。*

**1 核**时，查询端到端耗时 **78.7 秒**，约 **1.27 亿行/秒（约 728 MiB/s）**。核数翻倍几乎就把耗时减半，同时抬高吞吐：

* **2 核** → 39.6 秒，**2.53 亿行/秒（约 1.4 GiB/s）**
* **4 核** → 19.9 秒，**5.03 亿行/秒（约 2.8 GiB/s）**
* **8 核** → 10.0 秒，**9.98 亿行/秒（约 5.3 GiB/s）**
* **16 核** → 5.3 秒，**19 亿行/秒（约 10.6 GiB/s）**
* **32 核** → 2.6 秒，**37 亿行/秒（约 20.7 GiB/s）**
* **64 核** → 1.9 秒，**55 亿行/秒（约 30.6 GiB/s）**

一句话：GROUP BY 随核数几乎线性扩展。每个核在自己的数据切片上构建局部状态，引擎再高效地把它们合并。

### 纵向扩展撞到天花板的地方

下一条查询对 100 亿行数据集里**每个 (county, town, district)** 计算聚合：

* **COUNT()** —— 成交套数

* **SUM(price)** —— 成交总额

* **AVG(price)** —— 平均成交价

它按成交总额排序，返回**前 10 个区域**，也就是最赚钱的地区。

```
USE uk_b10; -- 10B rows dataset

SELECT
    county,
    town,
    district,
    formatReadableQuantity(count())    AS properties_sold,
    formatReadableQuantity(sum(price)) AS total_sales_value,
    formatReadableQuantity(avg(price)) AS average_sale_price
FROM uk_price_paid
GROUP BY
    county,
    town,
    district
ORDER BY sum(price) DESC
LIMIT 10
SETTINGS
enable_parallel_replicas = false;
```

![terminal_04_135e95e200.gif](https://cms.clickhouse-dev.com:1337/uploads/terminal_04_135e95e200.gif)

在**顶配 89 核节点**上，耗时 **14.4 秒**（约 6.92 亿行/秒）。速度还行，但不交互——14 秒在仪表盘或即席分析里已经算长了。

> 大约等于系鞋带、等一个红灯、或者用微波炉热一片披萨的时间（向意大利读者致歉）。

对这类固定基数的负载（英国不会新增郡或城镇），[增量物化视图](https://clickhouse.com/docs/materialized-view/incremental-materialized-view)是显然的答案。按地理维度预聚合会大幅削减数据量，并[保证](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#final-takeaways-for-clickhouse-users)毫秒级响应。

> **物化视图：把局部状态存到磁盘上**
>
ClickHouse 的增量物化视图扩展了局部聚合状态这个思路：不在查询时重算 GROUP BY，而是在插入时捕获局部聚合状态、存进 data part，再让后台合并逐步组合它们。可以理解为聚合在后台流水线里持续运行。我们会在后续文章里详细展开。

但预聚合并不总是可行。在[可观测性](https://clickhouse.com/use-cases/observability)场景里，每一行日志都算数，即席查询可能切任意维度；分组基数不固定时也一样。那替代方案就是硬碰硬：当一个大盒子——哪怕 89 核——不够用时，唯一的选项就是横向扩展。这就是 **parallel replicas** 登场的地方。

## 横向扩展 GROUP BY（用 parallel replicas）

> **向外扩展变得简单**：在 ClickHouse Cloud 里计算与存储解耦，新计算节点瞬间上线。

不做物理[分片](https://clickhouse.com/docs/shards)，ClickHouse Cloud 里所有节点都从对象存储中那个唯一的无限分片读数据，扮演*虚拟副本*。有了 **parallel replicas**，这些节点变成**同一条查询的额外并行处理流**。节点更多 → 查询更快。由一个 coordinator 编排，在运行时动态把数据切给各节点（可以理解为**按需的虚拟分片**）：

![Parallel Replicas-animation-03.gif](https://cms.clickhouse-dev.com:1337/uploads/Parallel_Replicas_animation_03_49f48777c7.gif)

*（该特性目前在 ClickHouse Cloud 上处于 beta；你今天就可以为部分负载开启，GA 即将到来。）*

没有 parallel replicas 时，一条 GROUP BY 只能用单节点的核（我们的配置里是 89 个）。有了 parallel replicas，每个节点的核都加入同一条查询：

* 默认 **3 节点**时，你已经从 89 核扩到 **267 核**。

* **10 节点** → **890 核**。

* **20 节点** → **1,780 核**。

* **100+ 节点**时，你把一条 GROUP BY 摊到 **8,900+ 核**（以及 35,600+ GiB 内存）上。

这一切**不需要分片或搬数据**，只是增加无状态计算节点。**一次点击**（或一次 API 调用）。

***本文我们只做到 100 节点**；"还能扩到哪"的探索留到 parallel replicas GA 之后的专文。*

> parallel replicas 同样能加速**标量聚合**和**普通 SELECT**：对标量聚合（如不带 GROUP BY 的 SUM/AVG），计算节点构建、发送、合并上述同样的局部状态；对非聚合 SELECT，各节点并行处理数据并发送子结果，由 coordinator 做最终的 SORT/LIMIT。

### 工作如何在副本间切分

下图展示我们那条 **100 亿行 GROUP BY** 随节点数（每节点 89 核）的扩展：

![Parallel Replicas.003.png](https://cms.clickhouse-dev.com:1337/uploads/Parallel_Replicas_003_15a267088a.png)

*上图背后的完整结果在[这里](https://github.com/ClickHouse/examples/blob/3b6da4b0d0607d4debe5783021ffd2019058637e/blog-examples/ParallelReplicasBench/results/2025-08-29_horiz_uk_b10_n1-3-10-20-40-80-100_c89_r10_nocachedrop/summary_matrix-nodes-1_3_10_20_40_80_100_cores-89_2025-08-29_101110.json)。*

1 节点时，查询耗时 **14.2 秒**，约 7.03 亿行/秒（约 5.9 GiB/s）。

增加节点会削减耗时（并抬高吞吐）：

* **3 节点 → 5.2 秒**，
* **10 节点 → 2.0 秒**，
* **20 节点 → 1.3 秒**，
* **40 节点 → 0.85 秒**，
* **80 节点 → 0.56 秒**，
* **100 节点 → 0.55 秒**。

图表还展示了**每节点的工作参与度**、**每节点读取数据量（未压缩）** 和**网络流量**（每个节点把局部状态发给 coordinator，coordinator 从所有节点接收并合并）。

> **再往数字背后看一眼**：我们的压测驱动记录了更多细节：**每节点处理行数**、**压缩/未压缩扫描字节**、**内存使用**、**扫描 vs 聚合耗时**、**cold/warm/hot 状态**。为了让图表干净我们没画，但[完整结果在 GitHub 仓库](https://github.com/ClickHouse/examples/tree/main/blog-examples/ParallelReplicasBench)。

扩展并不是完全线性的，节点翻倍不总能耗时减半，但很接近。1 个节点扫约 84 GiB；3 节点各约 28 GiB；10 节点各约 8 GiB。到 80–100 节点时，每个副本只处理约 1 GiB 甚至更少，协调开销（例如通过网络把局部状态发给 coordinator）开始占主导，曲线在较小数据集上变平。

### 1 万亿行级别的扩展

当每节点的工作小到不足以抵消 parallel replicas 的协调开销时，这条曲线就会变平。为验证这一点，我们在同样的计算节点（每节点 89 核）上，对**大 100 倍的数据集：1 万亿行**重跑了同一条查询。

![Parallel Replicas.004.png](https://cms.clickhouse-dev.com:1337/uploads/Parallel_Replicas_004_2e1de3a30e.png)

*完整结果在[这里](https://github.com/ClickHouse/examples/blob/3b6da4b0d0607d4debe5783021ffd2019058637e/blog-examples/ParallelReplicasBench/results/2025-08-30_horiz_uk_t1_n1-3-10-20-40-80-100_c89_r10/summary_matrix-nodes-1_3_10_20_40_80_100_cores-89_2025-08-30_165307.json)。*

节点数少时，每个节点都过载：单节点必须扫并聚合 **8.2 TiB**，3 节点时每节点仍接近 **3 TiB**。

到 **10 节点**，每节点读取量降到 **约 910 GiB**，扩展性就开始漂亮地发挥出来。之后节点翻倍是线性甚至更好的：

* 10 → 20 节点：**快 2.02 倍**
* 20 → 40 节点：**快 2.28 倍**
* 40 → 80 节点：**快 2.17 倍**
* 80 → 100 节点：**快 1.39 倍**（好于线性的 1.25 倍预期）

即使在 **100 节点**，每个副本仍处理**约 90 GiB**，这个工作量足以支撑 parallel replicas 的协调开销，所以扩展性依然强劲。

*是的，在 1 万亿行数据集上扩到 100 节点以上还会继续变快，但正如前面所说，我们把"还能扩到哪"的深入探讨留到 parallel replicas GA 之后的专文。*

parallel replicas 的效果还取决于**局部状态大小**；接下来我们看这个。

## 当 GROUP BY 变重

并不是所有 GROUP BY 都一样。到目前为止我们展示的都是 SUM、AVG 这类轻量聚合，局部状态极小。但当 GROUP BY 变重，比如 **COUNT DISTINCT**，会发生什么？这时扩展的形态就不一样了，局部状态大小开始起决定作用。

为了演示，我们在 100 亿行数据集上，按郡、按季度统计有成交的 distinct 街道数。

```
USE uk_b10; -- 10B rows dataset

SELECT
  county,
  toStartOfQuarter(date) AS qtr,
  uniq(street) AS distinct_streets_with_sales
FROM
  uk_price_paid
GROUP BY
  county, qtr
ORDER BY
  qtr, county;
```

查询本身很简单；聚合函数的选择才是关键。

*注：本基准关注不同聚合函数产生的不同局部状态大小。因为用的是一条全新的 GROUP BY 查询（与前面基准不同），**我们跑在 16 核节点上而不是 89 核**，这也顺带说明 parallel replicas 的扩展效率与核数无关。*

### 轻量场景：uniq

`uniq` 聚合函数是近似的，但很高效。它使用自适应采样（最多 65,536 个哈希），状态保持紧凑。

![Parallel Replicas.005.png](https://cms.clickhouse-dev.com:1337/uploads/Parallel_Replicas_005_3b0ca1a948.png)

*完整结果去[这里](https://github.com/ClickHouse/examples/blob/9884ee05fbd20223cd9c67ab736dfdbc1024c133/blog-examples/ParallelReplicasBench/results/2025-09-02_horiz_uniq_uk_b10_n1-3-10-20-40-80-100_c16_r10/summary_matrix-nodes-1_3_10_20_40_80_100_cores-16_2025-09-02_050856.json)看。*

* **每节点发送的状态：**从 **约 58 MiB**/*发送节点*（3 节点时有 2 个发送者）到 100 节点时的 **约 4.2 MiB**/节点

* **coordinator 接收总量：**3 节点时 **约 115 MiB**（2×58 MiB），100 节点时 **约 416 MiB**（99×4.2 MiB）

→ coordinator 的扇入保持很小；节点越多，每节点流量越小。

### 重量场景：uniqExact

`uniqExact` 聚合函数计算真正的 COUNT DISTINCT。局部状态会变大，因为每个节点都必须记录它看到的所有 distinct 值——按类型存原始值或哈希——再由 coordinator 合并。

![Parallel Replicas.006.png](https://cms.clickhouse-dev.com:1337/uploads/Parallel_Replicas_006_2bd7005e5d.png)

*完整结果在[这里](https://github.com/ClickHouse/examples/blob/9884ee05fbd20223cd9c67ab736dfdbc1024c133/blog-examples/ParallelReplicasBench/results/2025-09-02_horiz_uniqExact_uk_b10_n1-3-10-20-40-80-100_c16_r10/summary_matrix-nodes-1_3_10_20_40_80_100_cores-16_2025-09-02_055212.json)。*

* **每节点发送的状态：**从 **约 225 MiB**/*发送节点*（3 节点时有 2 个发送者）到 100 节点时的 **约 16 MiB**/节点

* **coordinator 接收总量：**3 节点时 **约 450 MiB**（2×225 MiB），100 节点时 **约 1.5 GiB**（99×16 MiB）

状态比 `uniq` 大**约 4 倍**，所以网络扇入和合并耗时更明显，尽管耗时仍在改善。

但这并不普遍：`uniqExact` 的状态大小随**基数**增长。我们的数据里，每个 (county, quarter) 的 distinct 街道数最多约 1.7 万并且稳定，所以这个例子相对温和。

> **基数告诫：**当 distinct 值爆炸时（例如对上亿用户做 `uniqExact(user_id)`，或对整个 web 做 `uniqExact(url)`），状态可能比 `uniq` **大几个数量级**，网络开销也随之增长。

### 关于 distinct 的要点

parallel replicas 能让全部 170+ 聚合函数扩展，但局部状态的大小决定效率：

* **轻量状态**（如 *sum*、*count*、*uniq*）：扩展良好。

* **重量状态**（*uniqExact*）：也能扩展，但网络/合并成本更高。

* **其他选项**（*uniqHLL12*）：固定约 2.5 KB 状态，对 1 万–1 亿个 distinct 值有约 1–2% 误差；在极小集合上不够准，超过 1 亿后精度退化；对某些负载是实用的折中。

重量聚合仍然能扩展，但更大的局部状态会增加网络流量和合并成本。这笔交易是否划算，取决于每个节点要处理多少数据。这就引出 ClickHouse 用来保持 parallel replicas 高效的两个护栏。

## 扩展的边界与护栏

一条查询不总是加节点就更快。

在**较小数据集（如 100 亿行）** 上，parallel replicas 在低节点数时扩展良好，但节点数高时，节点可能分不到活，协调开销开始占主导。

在**较大数据集（如 1 万亿行）** 上情况相反：节点数少时会被压垮，节点数高时反而扩展干净，因为每个节点仍有大量行要处理，协调成本是值得的。

ClickHouse 用两个护栏让 parallel replicas 保持高效：

* [parallel_replicas_min_number_of_rows_per_replica](https://clickhouse.com/docs/operations/settings/settings#parallel_replicas_min_number_of_rows_per_replica) —— 只有当某个节点能分到足够多的行、值得这份开销时，才把它变成并行副本。

* [max_parallel_replicas](https://clickhouse.com/docs/operations/settings/settings#max_parallel_replicas) —— 封顶一条查询最多用多少个节点做并行副本（默认 1000）。

底层上，查询规划器会估算 **rows_to_read**（例如通过索引分析），即它预计查询实际会扫描和处理的行数。上面两个设置一起决定 parallel replicas 是否值得用、以及用几个：

* **启用规则**：只有满足
```
rows_to_read >= 2* parallel_replicas_min_number_of_rows_per_replica
```
时，才对这条查询启用 parallel replicas。否则禁用，查询在单节点上跑。

* **限制规则**：如果按上面的规则启用了，则用作并行副本的节点数（number_of_replicas_to_use）被限制为
```
rows_to_read / parallel_replicas_min_number_of_rows_per_replica

(仍会被 min(cluster size, max_parallel_replicas) 封顶)
```
如果这个值 ≤ 1，parallel replicas 同样被禁用，查询回退到普通单节点执行。

换句话说：小数据集完全跳过 parallel replicas；大数据集用，但只用到每个节点仍有有意义工作的程度。

**示例**：假设一条查询**要读 100 亿行**，`max_parallel_replicas = 100`，`parallel_replicas_min_number_of_rows_per_replica = 1B`。

* 启用规则：10B ≥ 2×1B → **通过**（启用 parallel replicas）。

* 限制规则：10B ÷ 1B = 10 → **这条查询用 10 个节点做并行副本**（不是 100 个）。

每个被激活的节点随后处理约 10 亿行，工作量足以支撑开销。

**默认行为**：默认 `parallel_replicas_min_number_of_rows_per_replica` 是 0，等于关掉这个护栏。这种情况下 parallel replicas 总是启用，受 `max_parallel_replicas`（默认 1000）或集群规模中较小者封顶。在较小数据集上这会带来不必要的协调开销，所以生产环境建议调整这个设置。你也可以用 `enable_parallel_replicas` 按查询开关 parallel replicas，并在需要时为该查询覆盖 `max_parallel_replicas`。

这两个护栏共同确保 parallel replicas 只在能减少查询时间、而不是增加时间的时候才生效。

接下来，我们深入底层，看 parallel replicas 实际如何把工作分发到各节点。

## parallel replicas 如何分发工作

*（我们已经发布了一篇[关于 parallel replicas 如何分发的详细指南](https://clickhouse.com/docs/deployment-guides/parallel-replicas)；这里只做要点总结。）*

收到查询的那个节点（在 ClickHouse Cloud 里是负载均衡器选中的那个）总是成为该查询的 **coordinator**。重要的是，coordinator 同时也是一个完整的并行副本，它自己也执行自己那份工作，如前面动画所示。

查询到达后，coordinator 按 [granule](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes#data-is-organized-into-granules-for-parallel-data-processing) 区间来规划工作（granule 是 ClickHouse 里的最小处理单元，默认约 8,192 个连续行，由[索引分析](https://clickhouse.com/docs/primary-indexes)选出）。它把 granule 分配给参与的副本，包括它自己。

每个副本在本地扫描分配给自己的 granule，计算**局部聚合状态**，再把这些状态流式回传。coordinator 随后做**最终合并**并返回结果。

这种基于 granule 的模型带来**细粒度负载均衡**：

* **动态协调**：副本完成前一批任务后就请求新任务，所以更快的副本会自动多拿活。

* **任务窃取**：如果某个副本落后，其他副本可以抢走它剩余的 granule。

* **缓存局部性**：通过一致性哈希，重复查询时同样的节点处理同样的 granule，复用缓存数据。这在用满整个集群时效果最好（集群规模 ≤ `max_parallel_replicas`）；否则节点分配是随机的。

底层细节到这里够了。该拉高视角，看看 GROUP BY 在我们的云这个大背景下是如何演进的。

{{< figure src="/images/posts/clickhouse/blog-0299-clickhouse-parallel-replicas/01-flow.svg" caption="parallel replicas 下的 GROUP BY：coordinator 按 granule 把扫描范围切给各副本，每条流水线流只产出可合并的局部聚合状态，最终由 coordinator 合并、排序并应用 LIMIT。" >}}

## 云规模的 GROUP BY

在 ClickHouse Cloud 里，GROUP BY 现在能以两种互补的方式弹性扩展到节点集群：

* **查询间扩展**：加更多节点，你就能**同时跑更多查询**。[负载均衡器](https://clickhouse.com/docs/cloud/reference/architecture)只是有了更大的计算池来路由请求，所以整体吞吐随集群规模上升。

* **查询内扩展**（本文重点）：让**一条查询更快**，办法是把它拆到许多节点上。启用 **parallel replicas** 后，ClickHouse 会把查询并行到所有可用节点的所有可用 CPU 核上。

在**开源 ClickHouse** 里，单条查询也能靠[分片](https://clickhouse.com/docs/shards)或 parallel replicas 扩展。分片把数据分散到各节点，但要**扩容就得重新分片**，可能是几小时甚至几天的工作。parallel replicas 也行，但在 shared-nothing 部署里，它需要**数据的完整物理副本**。

**在云上，这个模型更亮眼**：计算与存储解耦，每个节点实际上是一个从共享对象存储读数据的无状态虚拟副本。节点可以瞬间增删，不用拷贝或重排数据，单查询加速就是一个开关的事。

**云还带来更多加持**。[分布式缓存](https://clickhouse.com/blog/building-a-distributed-cache-for-s3)把热数据放在计算节点附近，加速整个集群上的重复查询。[Shared Catalog](https://clickhouse.com/blog/clickhouse-cloud-stateless-compute)集中管理数据库元数据，让新节点几秒内上线；GROUP BY 还能无缝跑在 **Iceberg、Delta Lake 这类开放表格式**上，与原生表并存。

> **对外部格式的查询**使用我们在本文探讨的同一套局部聚合状态执行模型。对原生表，parallel replicas 按 *granule* 切工作。对外部格式，你需要用 […Cluster 系列函数](https://clickhouse.com/blog/clickhouse-release-25-03#automatic-parallelization-for-external-data)——比如 [s3Cluster](https://clickhouse.com/docs/sql-reference/table-functions/s3Cluster)、[azureBlobStorageCluster](https://clickhouse.com/docs/sql-reference/table-functions/azureBlobStorageCluster)、[deltaLakeCluster](https://clickhouse.com/docs/sql-reference/table-functions/deltalakeCluster)、[icebergCluster](https://clickhouse.com/docs/sql-reference/table-functions/icebergCluster) 以及[更多](https://clickhouse.com/docs/sql-reference/table-functions)——它们按*文件*切工作（例如 [Iceberg 里的 Parquet 文件](https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics)）。

换句话说，无论数据在原生表里还是以开放格式存在外部，ClickHouse Cloud 都能把一条 GROUP BY 扇出到它的无状态计算节点上，并且仍然以交互速度返回结果。

## 从单节点到云

这篇文章记录了我自己的旅程：从「不相信单节点查询能比眨眼还快」，到看着**同一套执行模型**无缝铺展到成群的机器上。

> GROUP BY 处在几乎所有分析查询的核心：驱动可观测性仪表盘、支撑对话式 AI、面向 agent 的分析，以及两者之间的一切。

ClickHouse 就是为快速跑 GROUP BY 而建的。在云上，这个设计演进成了更大的东西：有了 **parallel replicas**（ClickHouse Cloud 里的开源特性，今天 beta，很快 GA），「每核一条处理流」的模型变成了**无限的横向查询扩展**，把一条查询扇出到所有节点的所有核，**不需要重新分片或搬数据**。结果就是：任意形态、任意规模的数据上都能有交互速度。

![Parallel Replicas-animation-05.gif](https://cms.clickhouse-dev.com:1337/uploads/Parallel_Replicas_animation_05_37a80e1eca.gif)

它的优雅在于简单：**每条处理流各产出局部状态，在任意规模下合并成正确结果**。

**就像那支钢笔，ClickHouse 依然只把一件事做到极致：GROUP BY——只是现在这个规模和速度，已经能从你的笔记本无缝延伸到云上。**

*parallel replicas 目前处于 beta，很快会在 ClickHouse Cloud 正式可用。你现在就可以为部分负载启用，亲身感受这份加速。*

> 💡 **译注**：为什么「可合并的局部状态」是整个设计的关键，而不是「切得越细越好」？因为 GROUP BY 的中间结果无法像 `count()` 那样简单相加——`avg` 要同时带 sum 和 count，`uniq` 要带一组哈希，`uniqExact` 要带全部 distinct 值（或其哈希）。只要每个副本产出的状态满足「可结合、可合并」，切分点就可以任意选：核之间切、节点之间切、甚至跨查询缓存复用。反过来，任何不可合并的算子（比如依赖全局顺序的 LIMIT 之前那一步排序）都必须被推到最后一步由单一 coordinator 完成——这也解释了为什么文章反复强调 coordinator 的扇入与合并开销，它是这套模型唯一的中心化环节。

## 总结

- **能线性扩展的是「扫描 + 局部聚合」，不是「整条查询」**。单节点 1 核 → 64 核在 100 亿行 GROUP BY 上几乎线性（78.7 秒 → 1.9 秒）；但到了排序、LIMIT、最终合并这些必须集中完成的部分，收益就封顶了。判断一条查询能不能从 parallel replicas 里吃到全部收益，先看它的聚合是不是可合并的。
- **横纵扩展各有最优区间**。100 亿行数据集上，100 节点时每副本只剩约 1 GiB 工作，协调开销开始主导，曲线变平；1 万亿行数据集上，100 节点时每副本仍有约 90 GiB，节点翻倍拿到 2.0–2.3 倍加速，甚至超过线性（80 → 100 节点拿到 1.39 倍，好于理论 1.25 倍）。数据集小的时候，「加节点」不是免费的。
- **聚合函数的选择直接决定跨节点效率**。`uniq` 的每节点状态约 58 MiB，`uniqExact` 约 225 MiB，差 4 倍；而这个倍数还会随 distinct 基数增长。对高基数 COUNT DISTINCT，要么用 `uniq`/`uniqHLL12` 接受近似，要么接受网络与合并成本的上升。
- **两个设置必须一起调**。默认 `parallel_replicas_min_number_of_rows_per_replica = 0` 等于不设防，小数据集上会白白付协调开销；生产环境应把它设成「每个副本至少该处理多少行」，再让 `max_parallel_replicas`（默认 1000）封顶。启用与限制两条规则要合起来看：`rows_to_read >= 2 × min_rows` 才启用，`rows_to_read / min_rows` 决定用几个节点。
- **云上真正的差异化是「计算与存储解耦」**。开源版要用 parallel replicas 得给每个节点准备完整物理数据副本，或走分片（扩容要重分片）；云上每个节点是无状态虚拟副本，读同一份对象存储，加节点不用搬数据。这也是同一个特性在 Cloud 上体验完全不同的原因。
- 一句话概括：ClickHouse 把 GROUP BY 从「单机多核」推进到「整集群多核」，代价是必须为每个算子想清楚它的状态能不能合并。
