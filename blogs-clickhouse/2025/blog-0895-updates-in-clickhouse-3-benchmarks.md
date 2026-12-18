# 我们如何让 ClickHouse 的 UPDATE 快了 1,000 倍（三）：基准测试

> 原文标题：How we made ClickHouse UPDATEs 1,000× faster (Part 3: Benchmarks)
> 原文链接：https://clickhouse.com/blog/updates-in-clickhouse-3-benchmarks
> 发布日期：2025-08-06
> 原文作者：Tom Schreiber

---

## 核心要点

- 测试环境：AWS m6i.8xlarge（32 核 / 128 GB 内存）、gp3 EBS（16k IOPS）、Ubuntu 24.04、**ClickHouse 25.7**；数据集是 TPC-H `lineitem` scale factor 100，约 **6 亿行、26.69 GiB 压缩（57.85 GiB 未压缩）**，且是单个 merge 完成后的 part。
- **批量 UPDATE 可见延迟**：lightweight update（patch part）比经典 mutation 最高快 **1,700 倍**；on-the-fly mutation 也即时可见，但代价在后面。
- **单行 UPDATE 可见延迟**：`ReplacingMergeTree` 插入最快（0.03–0.04 s，最高 4,700×），lightweight update 紧追其后（0.04–0.07 s，最高 2,400×），mutation 最慢（90–170 s）。
- **查询侧代价正好相反**：单行场景下 patch-on-read 只慢 7–18%（均值约 12%），而 `ReplacingMergeTree` + `FINAL` 慢 21–550%（均值约 280%）、内存涨到 20–200 倍。
- 批量场景里 on-the-fly mutation 的查询代价最高（12–427%，均值 149%），内存可从约 0.7 MiB 飙到约 302 MiB。
- 结论：**高频小改动用 lightweight update（≤ 表的 10%），大而低频的批量改写仍应用经典 mutation**。

## 导读

这是三部曲的收官篇，回答一个很实际的问题：三种 UPDATE 实现到底差多少。答案是差异大到不像同一个功能——批量更新从 100 秒压到 60 毫秒，单行更新从 90 秒压到 0.04 秒；但代价会转移到查询侧，patch 越大、`FINAL` 要回溯的版本越多，SELECT 就越慢。这篇文章把两组基准（批量更新、单行更新）、四类方法的延迟与查询开销全部摊开，并给出分界线：改动覆盖面在表的 10% 以内用 lightweight update，超过就该退回经典 mutation。读完你能为自己的写入频率和改动比例直接挑出一个方案。

---

## ClickHouse 里飞快的 SQL UPDATE：基准测试与喝浓缩咖啡的松鼠

想象一只松鼠。小巧、敏捷，在几个储藏点之间窜来窜去，把新坚果塞进去。

现在想象那只松鼠**喝了浓缩咖啡**——快得离谱，在你眨眼之前就已经在储藏点之间跑了好几个来回。

这就是 **ClickHouse 里的 lightweight update** 的感觉：在数据 part 之间穿梭，塞进一枚枚小 patch，立即生效，并且**让查询保持快速**。

> **剧透**：这些是完整的标准 SQL UPDATE，由一个轻量的 patch part 机制实现。在我们的基准里，一次批量标准 SQL UPDATE 用 **60 ms 完成了本该 100 s 的工作，比经典 mutation 快 1,600 倍**，而最坏情况下的查询几乎和跑在全量重写过的数据上一样。

这篇文章是我们「ClickHouse 快速 UPDATE」深潜的**第 3 部分**，**全部关于基准测试**。（如果你想看我们*怎么*拿到这个加速，去看**[第 2 部分：SQL 式 UPDATE](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates)**。）

这里我们把**每一种 UPDATE 方式并排测试**：

- **经典 mutation 与 on-the-fly mutation**
- **lightweight update（patch part）**
- **ReplacingMergeTree 插入**

我们关注两件事：

1. **更新速度与可见性**——每种方法多久能让改动生效

2. **merge 前的查询影响**——物化之前，更新如何影响延迟

一切**完全可复现**，脚本和查询都开源。

我们先**介绍数据集与测试环境**，然后逐项看结果。

## 数据集与测试环境

### 数据集

在[第 1 部分](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines)和[第 2 部分](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates)里，我们用一个小的 orders 表来说明基本的更新场景。

这次基准延续同样的「订单」主题，但用 **[TPC-H](https://clickhouse.com/docs/getting-started/example-datasets/tpch) 的 lineitem 表**把它放大——这张表建模的是客户订单中的条目。这是更新的典型场景：数量、价格或折扣在初始插入之后可能发生变化：

```sql
CREATE TABLE lineitem (
    l_orderkey       Int32,
    l_partkey        Int32,
    l_suppkey        Int32,
    l_linenumber     Int32,
    l_quantity       Decimal(15,2),
    l_extendedprice  Decimal(15,2),
    l_discount       Decimal(15,2),
    l_tax            Decimal(15,2),
    l_returnflag     String,
    l_linestatus     String,
    l_shipdate       Date,
    l_commitdate     Date,
    l_receiptdate    Date,
    l_shipinstruct   String,
    l_shipmode       String,
    l_comment        String)
ORDER BY (l_orderkey, l_linenumber);
```

我们用的是这张表 **scale factor 100** 的版本，大约 **6 亿行**（约 1.5 亿个订单里约 6 亿个条目），占用**约 30 GiB 压缩空间**（约 60 GiB 未压缩）。

在我们的基准里，lineitem 表存成**单个 [数据 part](https://clickhouse.com/docs/parts)**。它约 30 GiB 的压缩体积远低于 ClickHouse 150 GiB 的压缩 merge [阈值](https://clickhouse.com/docs/operations/settings/merge-tree-settings#max_bytes_to_merge_at_max_space_in_pool)——超过这个阈值后台 merge 就不再往更大的 part 合并。这保证这张表自然就是一个完全合并过的单一 part，使它成为一个真实的更新场景。

下面是我们所有基准运行所用的 lineitem [基础表](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/init.sh#L68) 的快速确认，验证了它的单 part 体积：

```sql
SELECT
    formatReadableQuantity(sum(rows)) AS row_count,
    formatReadableQuantity(count()) AS part_count,
    formatReadableSize(sum(data_uncompressed_bytes)) AS size_uncomp,
    formatReadableSize(sum(data_compressed_bytes)) AS size_comp
FROM system.parts
WHERE active AND database = 'default' AND `table` = 'lineitem_base_tbl_1part';
```

```text
┌─row_count──────┬─part_count─┬─size_uncomp─┬─size_comp─┐
│ 600.04 million │ 1.00       │ 57.85 GiB   │ 26.69 GiB │
└────────────────┴────────────┴─────────────┴───────────┘
```

### 硬件与操作系统

我们使用 **AWS m6i.8xlarge** EC2 实例（32 核、128 GB 内存），配 **gp3 EBS 卷**（16k IOPS，最大吞吐 1000 MiB/s），运行 **Ubuntu 24.04 LTS**。

### ClickHouse 版本

所有测试都在 **ClickHouse 25.7** 上完成。

### 自己跑一遍

你可以用我们[在 GitHub 上的基准脚本](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-fast-updates)复现全部结果。

仓库包括：

- 更新语句集合（批量与单行）
- 运行基准并收集耗时的脚本
- 检查数据 part 体积与查询影响的辅助脚本

环境与数据集就绪，现在可以看不同更新方法的表现，先从批量更新开始——那是大多数管道的主干。

## 批量 UPDATE

从批量更新开始，因为它们是批处理管道的主干，也是经典 mutation 最常见的负载。

我们对 **10 个典型的批量更新**用三种方法做了基准测试，每个都链接到 GitHub 上对应的 SQL 脚本：

1. **[Mutations](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/multi-row-updates/SMALL/mutation_updates.sql)**——触发受影响数据 part 的**完整重写**。

2. **[Lightweight updates](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/multi-row-updates/SMALL/lightweight_updates.sql)**——只把**小型 patch part** 写到磁盘。（使用[标准 SQL UPDATE 语句](https://www.w3schools.com/sql/sql_update.asp)；「lightweight」这个名字只指高效的 patch part 实现。）

3. **[On-the-fly mutations](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/multi-row-updates/SMALL/mutation_updates.sql)**——使用**与 mutation 相同的语法**，但**只把更新表达式存在内存里**、在读取时套用。完整的列重写异步发生。

**注意：**

- 这里我们聚焦声明式更新。像 **ReplacingMergeTree** 这样的专用引擎被排除在多行基准之外，因为用逐行插入做批量更新并不现实。（后面我们会覆盖这些引擎的**单行更新**。）

- 我们没有单独测 `DELETE`。一次 `DELETE` 要么是[重写](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#stage-15-lightweight-deletes-still-mutations-but-faster) `_row_exists` 的经典 mutation，要么是该掩码的[轻量 patch](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#featherweight-deletes)，两种机制上面都已涵盖。

（后面有图表！如果你只想看结果，可以跳过每节里的「我们如何测量」区块。）

> **我们如何测量——批量更新耗时**
> 1. 若 `lineitem` 表存在则[删除](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/multi-row-updates/run_updates_sequential.sh#L84)它。
> 2. 从基础表[克隆](https://clickhouse.com/blog/clickhouse-release-24-10#table-cloning)一个全新的 `lineitem` 表。
> 3. [执行更新并测量其耗时](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/multi-row-updates/run_updates_sequential.sh#L96)。
>
> 每种方法**重复 3 次**以计算平均耗时；**10 个批量更新**全部按此流程重复。

### 批量更新对查询可见所需的时间

对于 10 个批量 UPDATE 中的每一个，下图测量**从发出 UPDATE 到其改动对查询可见**的时间，并对三种方法做对比。

我们还展示了 lightweight update 相对经典 mutation **快多少（百分比）**——后者必须先重写受影响的数据 part，查询才能看到改动。

> **图上的其他关键指标**
> - **Rows upd / Cols upd**：这次 UPDATE 触及的行数与列数
> - **Full cols size**：经典 mutation 会重写的字节数
> - **Upd data size**：lightweight update 实际写入的字节数

![Blog-updates Part 3.001.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_3_001_9bb4cf35e5.png)

- **On-the-fly mutation——**[更新表达式被存在内存里](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#stage-2-on-the-fly-updates-for-instant-visibility)，可以*立即*作用于被查询的数据。

- **经典 mutation——**最慢的路径；每次变更都要在查询看到新数据**之前**在磁盘上[重写整列](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#stage-1-classic-mutations-and-column-rewrites)。

- **Lightweight update——**通过[写入极小的「patch part」](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#how-patch-parts-work)、让查询即时套用来达到**最高 1,700 倍**的加速。

*这些图背后 JSON 文件的[原始基准结果见此](https://github.com/ClickHouse/examples/tree/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/multi-row-updates/results)。*

*这些方法为什么在速度上有差异，我们会在后面的深入分析里逐条解释。*

更新快很好，但前提是它不伤害查询。我们来看每种方法对查询性能的影响。

### 更新后最坏情况查询时间——批量更新

> **完全物化之后，无论用哪种更新方法，查询性能都相同。**

后台处理一旦完成，表的数据 part 就完全更新了，查询以基线速度运行，与所用 UPDATE 方法无关：

- **Mutation**——数据 part 立即[被重写](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#stage-1-classic-mutations-and-column-rewrites)。

- **On-the-fly mutation**——后台列重写[最终会物化](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#stage-2-on-the-fly-updates-for-instant-visibility)内存中的更新表达式。

- **Lightweight update**——patch part 由常规后台 merge [合并](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#how-patch-parts-work)进主数据 part。

因此我们报告的是**更新后最坏情况的查询时间**，这是我们对性能最保守的视角，定义为*一次查询命中了刚被更新、但改动尚未完全物化到磁盘的行时的运行时间*。

然后我们展示这比基线慢多少（用百分比表示）——基线是同一查询在经典 mutation 已把所有更新写完盘之后访问数据的耗时。

> **我们如何测量——批量更新后的最坏情况查询时间**
> - 我们使用[10 条分析查询](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/multi-row-updates/SMALL/analytical_queries.sql)，与 10 个更新一一配对。
> - 每个更新之后，其配对查询[运行](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/multi-row-updates/run_updates_sequential.sh#L141) 3 次，测量**平均运行时间与内存占用**。
>
> **注意：**
> - **每条查询至少会碰到被更新的行与列**，但很多会扫描更广的数据以贴近真实分析。
> - 为了拿到**最坏情况延迟**，基准[禁用了后台 merge](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/multi-row-updates/run_updates_sequential.sh#L92)：
>     - **On-the-fly mutation** 完全停留在内存里。
>     - **Lightweight update** 依赖 patch-on-read（隐式 FINAL）。

下一张图展示了每类批量 UPDATE 之后、[10 条查询](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/multi-row-updates/SMALL/analytical_queries.sql)各自的**更新后最坏情况查询时间**，与完全物化的基线对比：

> **图上的其他关键指标**
> - **Slowdown %**：相对完全物化（mutation）基线的额外耗时
> - **Memory (MiB)**：查询的峰值内存
> - **Memory Δ (%)**：相对基线的内存变化

![Blog-updates Part 3.002.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_3_002_dd391239df.png)

- **经典 mutation（基线）**→ 一次同步 mutation 已把受影响数据 part 完全重写之后，查询的运行时间。

- **Lightweight update** → 默认开销极小（平均 15%），在[快速 merge 模式](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#fast-source-part-matching-via-index)下只慢 8–21%。

- **少见的 lightweight update 回落** → 如果源 part 在 patch 创建期间并发合并，就会落到[较慢的 join 模式](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#patch-application-via-join-on-block-based-system-columns)（39–121% 开销）。

- **On-the-fly mutation** → 即时可见，但造成**最高的慢化**（12–427%，平均 149%）。

**内存影响** → on-the-fly 可能从约 0.7 MiB 飙到约 302 MiB；lightweight 保持在很温和的水平。

*[原始基准结果在此 →](https://github.com/ClickHouse/examples/tree/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/multi-row-updates/results)*

*这些慢化和内存变化背后的机制，会在后面的深入分析里展开。*

批量更新是批处理管道的主干，但很多真实应用依赖频繁的单行更新。我们来看看这些方法在那里的表现。

## 单行更新

我们也对**单行更新**做了基准，以代表适合 **ReplacingMergeTree** 或 **CoalescingMergeTree** 的负载。

- 之前的**10 个更新**现在每一个只针对 **1 行**（而不是成千上万行）。
[查看 SQL 文件 →](https://github.com/ClickHouse/examples/tree/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/single-row-updates/10x1)

- 对 **ReplacingMergeTree**，我们为每次更新插入一条新行；未被更新的列重复既有值。
[Replacing 插入 →](https://github.com/ClickHouse/examples/tree/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/single-row-updates/10x1)

    - （**CoalescingMergeTree** 可以避免重复未更新的列，但要求所有被更新的列都是 [Nullable](https://clickhouse.com/docs/sql-reference/data-types/nullable#storage-features)。）

**注意：** 这里我们只基准了 **ReplacingMergeTree**，作为[第 1 部分](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines)里专用更新引擎的代表。**CoalescingMergeTree** 和 **CollapsingMergeTree** 的性能会类似。

为了把 **ReplacingMergeTree** 的**更新性能**与其他方法对比，我们也把**同样的 10 个单行更新**表达为 **mutation**、**on-the-fly mutation** 和 **lightweight update**（[标准 SQL UPDATE 语法](https://www.w3schools.com/sql/sql_update.asp)，用 patch part 实现）。
[查看 SQL 文件 →](https://github.com/ClickHouse/examples/tree/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/single-row-updates/10x1)

> **我们如何测量——单行更新耗时**
> 单行（点）更新我们使用**同样的流程**：[删除](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/single-row-updates/run_updates_sequential.sh#L84)并[克隆](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/single-row-updates/run_updates_sequential.sh#L86)表、[应用](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/single-row-updates/run_updates_sequential.sh#L103)更新、[测量](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/single-row-updates/run_updates_sequential.sh#L153)三次耗时并取平均，**每种方法 10 个更新**。

### 单行（点）更新对查询可见所需的时间

与批量更新一样，对 10 个单行（点）UPDATE 中的每一个，下一张图展示了**从发出 UPDATE 到改动对查询可见**的耗时，涵盖全部四种方法。

我们同样展示 **lightweight update 与 replacing 插入相对经典 mutation 基线快多少（百分比）**——后者只有在所有受影响数据 part 都被重写之后才可见。

> **图上的其他关键指标**
> - **Rows upd / Cols upd**：这次 UPDATE 触及的行数与列数
> - **Full cols size**：经典 mutation 会重写的字节数
> - **Upd data size**：lightweight update 实际写入的字节数

![Blog-updates Part 3.003.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_3_003_a1a6769c68.png)

- **On-the-fly mutation** → 即时可见（约 0.03 s），因为更新表达式只是存在内存里；完整重写稍后在后台发生。

- **ReplacingMergeTree 插入** → 原始速度最快（0.03–0.04 s），只写新行；比完整 mutation 快**最高 4,700 倍**；完全不需要查找行，但后续查询必须解析多个行版本，直到后台 merge 完成。

- **Lightweight update** → 几乎一样快（0.04–0.07 s），比完整 mutation 快**最高 2,400 倍**，写入极小的 patch part；因为要做行查找而略慢一点，但查询时高效得多。

- **Mutation** → 最慢（90–170 s），由于要重写所有受影响的列，哪怕只改一行。

[原始基准结果在此 →](https://github.com/ClickHouse/examples/tree/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/single-row-updates/results)

*与批量结果一样，我们会在后面的深入分析里解释这些模式的成因。*

更新速度也只是事情的一半，单行更新如何影响查询？

### 更新后最坏情况查询时间——单行更新

单行基准里，我们**复用与多行测试相同的[10 条分析查询](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/single-row-updates/10x1/analytical_queries.sql)**。

本节与批量更新测试一样，基准**更新后最坏情况查询时间**——即查询命中刚被更新、改动尚未完全物化到磁盘的行时所需的时间——并报告慢化百分比，也就是相对同一条查询在经典 mutation 完全物化更新之后（基线）的耗时。

> **我们如何测量——点更新后的最坏情况查询时间**
> - 每条查询与其更新一一配对；我们[记录](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/single-row-updates/run_updates_sequential.sh#L153)三次运行的**平均运行时间与内存**。
>
> **注意：**
> - **每条查询至少会碰到被更新的行与列**，但很多会扫描更广的数据以贴近真实分析。
> - 为了拿到**最坏情况延迟**，基准[禁用了后台 merge](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/single-row-updates/run_updates_sequential.sh#L99)：
>     - **On-the-fly mutation** 完全停留在内存里。
>     - **Lightweight update** 依赖 patch-on-read（隐式 FINAL）。
>     - **ReplacingMergeTree** 查询带[显式 FINAL](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/single-row-updates/run_updates_sequential.sh#L148) 运行。

下图展示了[10 条分析查询](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/single-row-updates/10x1/analytical_queries.sql)在每类更新之后各自的**更新后最坏情况查询时间**，与完全物化的基线对比：

> **图上的其他关键指标**
> - **Slowdown %**：相对完全物化（mutation）基线的额外耗时
> - **Memory (MiB)**：查询的峰值内存
> - **Memory Δ (%)**：相对基线的内存变化

![Blog-updates Part 3.004.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_3_004_b700981c01.png)

- **经典 mutation（基线）**→ 一次同步 mutation 已把受影响数据 part 完全重写之后，查询的运行时间。

- **Lightweight update** → 对查询最友好；慢化 7–18%（平均约 12%），内存 +20%–210%。*为保持图表可读，只展示**快速 merge 模式**。*

- **On-the-fly mutation** → 即时可见，且常常比 ReplacingMergeTree + FINAL 更快，但如果大量更新在内存里堆积，会急剧变慢（此处未展示）。

- **ReplacingMergeTree + FINAL** → 查询最重；慢化 21–550%（平均约 280%），内存是基线的 20–200 倍，因为查询必须读取所有行版本。

*[原始基准结果在此 →](https://github.com/ClickHouse/examples/tree/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/single-row-updates/results)*

结果相当醒目。现在我们钻到引擎盖下面，理解 ClickHouse 为什么会这样表现。

![两条路的分界线：改动覆盖面小、频率高时 patch part 更划算；覆盖面大时经典 mutation 一次重写反而更干净。](/images/posts/clickhouse/blog-0895-updates-in-clickhouse-3-benchmarks/01-flow.svg)

## 深入分析：结果为什么长这样

[第 1 部分](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines)和[第 2 部分](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates)已经探讨过每种更新方法在引擎盖下的机制：经典 mutation、lightweight update，以及 ReplacingMergeTree 这类专用引擎。

这里我们再深入一层，把这些方法并排比较，揭示基准图为什么呈现这样的形状，以及 ClickHouse 内部到底在发生什么。

### 为什么 lightweight update 感觉像插入

> 尽管名字如此，这些都是普通的 [SQL UPDATE 语句](https://www.w3schools.com/sql/sql_update.asp)，ClickHouse 只是通过写 patch part 而不是重写整列来优化它们。

[lightweight update 写入极小的 patch part](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#how-patch-parts-work)，而不是重写整列。

[查询只需在内存里叠加这些 patch（patch-on-read）](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#how-patch-on-read-work)，所以应用一个小改动感觉和插入新行差不多快。

具体来说，一次 lightweight update 写入的 patch part 只包含：

- **更新后的值**
- 少量**[定位元数据](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#patch-parts-at-scale-tracking-targeting-merging)**：`_part`、`_part_offset`、`_block_number`、`_block_offset`、`_data_version`

这些元数据**精确**指向需要更新的行，因此 ClickHouse 不必扫描或重写任何无关数据。

更新性能大致相当于一次只写入变更值及其行元数据的 [INSERT INTO … SELECT](https://clickhouse.com/docs/sql-reference/statements/insert-into#inserting-the-results-of-select)：

```sql
-- Lightweight update statement:

UPDATE lineitem
SET l_discount = 0.045, l_tax = 0.11, ...
WHERE l_commitdate = '1996-02-01' AND l_quantity = 1;
```

≈

```sql
-- Roughly equivalent:

INSERT INTO patch
SELECT 0.045 as l_discount, 0.11 as l_tax, ...,
       _part, _part_offset, _block_number, _block_offset
FROM lineitem
WHERE l_commitdate = '1996-02-01' AND l_quantity = 1;
```

这就是为什么 lightweight update 感觉和小插入一样快——它们避免了扫描或重写无关数据。

> 因为它们的机制刻意建立在 ClickHouse 快速高效的插入机制之上，**你能以插入的频率做 lightweight update**。

### 什么时候该用 lightweight update（以及什么时候不该）

> **lightweight update 是为频繁、小范围的改动设计的（大约 ≤ 表的 10%）**。
>
> 当你希望更新几乎即时呈现、并且几乎不带来[更新后最坏情况](https://clickhouse.com/blog/updates-in-clickhouse-3-benchmarks#worst-case-post-update-query-time--bulk-updates)查询慢化时，就用它。

lightweight update 在**小而频繁的更正**上表现最好，比如每次只更新表里几个百分点。

然而大更新会生成**很大的 patch part**，它们：

- 在 merge 之前**每次查询都必须在内存中应用**（[patch-on-read](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#how-patch-on-read-works)），

- 在物化之前带来 **CPU 和 RAM 开销**，

- 最终会**合并进源 part**。

对**大改动**来说，这意味着在 patch 被下一次常规后台 merge 物化之前，查询可能变得慢很多。
通常**更好的做法是跑一次[经典 mutation](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#stage-1-classic-mutations-and-column-rewrites)**，**只**等**一次**久一点（等更新把 part 重写完），之后就能享受**基线查询性能**。

> 把 lightweight update 想成**便利贴**，非常适合快速、精确的修改。
> **但如果你要给整面墙重新贴纸，换新壁纸（一次 mutation）才更快更干净。**

我们用两张示意图把这一取舍画出来。

#### 图 1——更新延迟

图 1 展示更新延迟如何随被修改行的比例增长而变化。

![Blog-updates Part 3.007.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_3_007_1697d78f3d.png)

- **Mutation（灰线）**重写每个受影响的列，因此延迟保持平坦。

- **Lightweight update（黄线）**只写一个 patch part，所以对极小改动最快，随着更新覆盖表比例上升，逐渐收敛到 mutation 的延迟。

#### 图 2——批量更新之后的查询运行时间

图 2 估算一条代表性查询在批量（多行）更新之后、更新完全物化之前的慢化程度。

![Blog-updates Part 3.008.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_3_008_a384ebe49b.png)

- 用**同步 mutation** 时，数据 part 在查询运行**之前**就被重写，所以运行时间保持平坦。

- 用 **patch-on-read** 时，ClickHouse 在**执行期间**叠加 patch part；patch 越大，查询按比例变慢。

**因此，小规模、高频的批量改动用 lightweight update（最多约表的 10%）：** patch-on-read 会随着 patch part 增大引入查询慢化，但后台 merge 一旦完成，你就回到基线性能。再大的改动，就继续用经典（同步）mutation。

### patch-on-read 的两种模式：快速与 join 回落

我们[前面](https://clickhouse.com/blog/updates-in-clickhouse-3-benchmarks#worst-case-post-update-query-time--bulk-updates)看到，在我们的数据集里，当 patch part 通过 **[快速 merge 模式](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#fast-source-part-matching-via-index)的 patch-on-read** 应用——也就是原始源 part 仍然存在时——慢化范围是 **8% 到 21%**，**平均 15.3%**。

如[第 2 部分](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates)所解释，多数情况下 **patch 的源 part 仍然存在**，无论 patch 最终被下一次后台 merge 物化，还是在 merge 之前被查询通过 patch-on-read **在内存中**应用。

少数情况下会出现一次**良性的时序重叠**：patch part 是针对 **UPDATE 开始时源 part 的[快照](https://clickhouse.com/blog/clickhouse-release-25-06#single-snapshot-for-select)** 创建的，但如果那些 part 在 patch 写入期间**被并发合并**，patch 现在指向的源 part 就已经不再活跃（对快速 merge 模式的 patch-on-read 而言）。

这时 ClickHouse 会**自动回落**到 **[较慢的 join 模式](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#patch-application-via-join-on-block-based-system-columns)的 patch-on-read**——正如我们[前面](https://clickhouse.com/blog/updates-in-clickhouse-3-benchmarks#worst-case-post-update-query-time--bulk-updates)所见，它有更高的开销：在我们基准里是 **39% 到 121%**，平均 **68%**。这个模式会在 patch 与合并后数据之间做一次**内存 join**。

> **我们如何测量——较慢的 join 模式 patch-on-read**
> 为了显式测量这个场景，我们用[禁用 `apply_patches_on_merge`](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/multi-row-updates/run_updates_sequential.sh#L121) 的方式，[强制对表的单一数据 part 做一次自合并](https://github.com/ClickHouse/examples/blob/71456ae42e3bd75d23b41f5636fa7e593b941b16/blog-examples/clickhouse-fast-updates/multi-row-updates/run_updates_sequential.sh#L126)。这次合并用新名字重写了该 part，使 patch 的[源索引](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#patch-part-indexes)失效，从而在查询时触发较慢的 join 模式回落。

### 为什么 ReplacingMergeTree 插入在原始速度上占优

ReplacingMergeTree [把更新建模为插入一条新行](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines#replacingmergetree-replace-rows-by-inserting-new-ones)，只把新行写到磁盘。

- **不需要任何查找**来定位旧行，这使它成为实践中最快的更新方法。

- 在我们的基准里，更新通常 **0.03–0.04 s** 完成，比经典 mutation 快**最高 4,700 倍**。

#### lightweight update 几乎一样快

在单行（点）UPDATE 下，lightweight update 写一个**极小的 patch part** 到磁盘，往往只有几十字节。

- 首先，ClickHouse 要**定位被更新的行**在原始 part 中的位置，以生成它的[定位元数据](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#precise-targeting-metadata-in-patch-parts)：`_part`、`_part_offset`、`_block_number`、`_block_offset`、`_data_version`。

- 然后只写**更新后的值**加上那一小段元数据 patch。

这次额外的查找让 lightweight update 比 ReplacingMergeTree 插入**略慢一点**，但**查询时高效得多**，因为 patch-on-read 确切知道要叠加哪些行。

下一节我们会把这一行为与 ReplacingMergeTree 的机制做对比。

### 为什么 FINAL 比 patch-on-read 慢

> [FINAL](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines#getting-up-to-date-results-with-final) 查询必须**发现**最新行；[patch-on-read](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#how-patch-on-read-works) 查询**已经知道**那些行在哪里。

#### 两张简图说明差异。

**图 1——FINAL**：ClickHouse *无法*判断哪个 part 有最新行，于是它加载相关 part，在内存中即时[合并](https://clickhouse.com/docs/merges#replacing-merges)它们，按排序键只保留最新的行，然后再交给[查询引擎](https://clickhouse.com/docs/optimize/query-parallelism)继续处理。

![Blog-updates Part 3.005.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_3_005_9f0a05cc39.png)

这里不展开细节，但 FINAL 的合并过程近几年已经被大量[优化](https://clickhouse.com/blog/clickhouse-release-23-12#optimizations-for-final)。也有[最佳实践](https://clickhouse.com/docs/guides/replacing-merge-tree#exploiting-partitions-with-replacingmergetree)可以帮助减少 FINAL 处理期间需要做的工作量。

**图 2——patch-on-read**：patch part 告诉 ClickHouse *确切*哪些行变了，于是它只在内存中即时[叠加](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#how-patch-on-read-works)这些行，不需要大范围合并。

![Blog-updates Part 3.006.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_3_006_b83131702c.png)

patch part 通过 `_part`、`_part_offset`、`_block_number`、`_block_offset` 精确引用目标行，从而实现**真正外科手术式的定点叠加**。

#### 小结表

| FINAL（ReplacingMergeTree） | Patch-on-read（lightweight update） |
|----------------------------|-------------------------------------|
| **不知道**哪些 part 含有最新的行版本。 | **确切知道**哪些行被更新、它们存在哪里（patch part）。 |
| **必须合并所有候选区间**（跨所有 part），并按排序键与插入时间解析出最新版本。 | patch part 通过 `_part`、`_part_offset`、`_block_number`、`_block_offset` **直接引用它要更新的行**。 |
| 行版本解析是**大范围探索式的**，需要大量处理。 | 合并是**外科手术式、有目标的**，只叠加已知被更新的行。 |
| 历史上比普通读取慢得多；如今已被大量优化，但仍比 patch-on-read 重。 | 高效、轻量、可预测。 |

机制清楚了，下面用一份并排速览把一切串起来。

> 💡 **译注**：`FINAL` 慢的根因是**信息缺失**：仅凭 part 内容，引擎无法预知哪一行是"最新"的，只能把所有候选版本捞出来比一遍。patch part 的价值不只是"写得更少"，而是**额外存下了定位信息**（`_part_offset` 等），把"事后搜索"变成"直接寻址"。这也解释了为什么单行更新的查询开销（7–18%）远低于 `FINAL`（21–550%）——差的不是数据量，而是有没有索引。

## UPDATE 方法一览

*收尾之前，先把各种 UPDATE 方法并排放在一起看：*

- **经典 mutation**——最慢的路径；在查询看到新数据之前，先在磁盘上重写整列。

- **On-the-fly mutation**——瞬时；把更新表达式存在内存里，查询变慢。

- **ReplacingMergeTree 插入**——写入快，但带 `FINAL` 查询会变重。

- **Lightweight update**——几乎和 INSERT 一样快，同时把查询影响保持在低水平。

**速查表：** 每种更新方法在哪里最闪光，以及它的代价。

| 方法 | 最适合 | 最坏情况查询代价 | 注意事项 |
|------|--------|------------------|----------|
| Mutation | 大而低频的批量改动 | 基线 | 应用慢 |
| On-the-fly mutation | 需要立即可见的临时大改动 | ↑ 12–427% | **之后仍会重写 part**；堆积多了查询变慢 |
| ReplacingMT + FINAL | 高频单行更新 | ↑ 21–550% | 必须带 `FINAL` 子句 |
| Lightweight update（patch part） | 高频小改动（≤ 表的 10%） | ↑ 7–21% | 源 part 被合并掉时落到较慢的 join 模式 |

机制清楚了，并排结果也拿到了，下面看这些对真实负载意味着什么。

## ClickHouse 更新达到 1,000 倍速：关键结论

ClickHouse 现在支持**标准 SQL UPDATE**，实现为**基于 patch part 的 lightweight update**——这条路终于补上了列式存储在性能上的一个长期缺口。

在我们的基准里：

- **批量 SQL UPDATE** 比经典 mutation 快**最高 1,700 倍**

- **单行 SQL UPDATE** 达到**快 2,400 倍**

- 而（最坏情况下的）查询开销都很温和

这意味着：

- **高频小更新**可以用熟悉的 SQL 语法完成，而不拖慢查询

- **改动立即可见**，适合实时与流式负载

- **可扩展的管道**，把批量和交互式更新无缝混合

ClickHouse 现在能处理过去只有行存才擅长的更新模式，同时在分析负载上依然表现出色。

*[所有基准脚本与查询都在 GitHub 上](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-fast-updates)。*

这就是我们「为 ClickHouse 列式存储打造快速 UPDATE」**三部曲**的终章。如果你错过了前面的文章，去看[第 1 部分：专用引擎](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines)和[第 2 部分：SQL 式 UPDATE](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates)。

## 总结

- **数字要成对看**：写入侧 1,700×（批量）/ 2,400×（单行）的加速，是用查询侧 7–21% 的额外开销换来的；只看写入速度会误判。
- **`ReplacingMergeTree` 写入最快但查询最贵**：0.03–0.04 s 的原始速度建立在"完全不查找行"之上，代价全部转嫁给 `FINAL`——慢 21–550%、内存涨 20–200 倍。
- **分界线是改动比例**：patch-on-read 的开销与 patch 大小成正比，约 10% 是经验阈值；超过它，跑一次经典 mutation、只等一次，总体更划算。
- **join 回落是低频但要注意的尾部延迟**：源 part 在 patch 应用前被合并掉时，会从 8–21% 跳到 39–121%；写入节奏与 merge 频率接近的负载要留意。
- **结论落到选型**：高频小改动用 lightweight update；需要立即可见且能接受后续重写用 on-the-fly；大而低频的批量修正用经典 mutation；高频单行且查询不重（或不带 `FINAL`）才考虑 `ReplacingMergeTree`。
