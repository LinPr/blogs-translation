# ClickHouse 26.7 发布：Top-N 聚合提速 313 倍，QBit 向量检索全面增强

> 原文标题：ClickHouse Release 26.7
> 原文链接：https://clickhouse.com/blog/clickhouse-release-26-07
> 发布日期：2026-08-24
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 26.7 包含 **61** 个新功能、**112** 项性能优化、**329** 个 bug 修复。
- `GROUP BY ... ORDER BY ... LIMIT` 现在可以走「有序聚合 + LIMIT 下推」的融合流水线：TPC-H SF=100 上同一查询从 **2.814 秒 / 17.33 GiB** 降到 **0.009 秒 / 29.97 MiB**，即 **313 倍**提速、峰值内存降低 **592 倍**。
- JOIN 侧三项改进：右表可在读取前剪掉左表整块 granule（**6.2 倍**提速、**8.8 倍**内存下降）；hash 表行引用压缩为 8 字节（中位 **12%** 提速）；新增 `dpsub` 连接顺序算法。
- `QBit` 支持 `Int8` 量化、stride 分维度读取、随机 Hadamard 旋转与量化 codec，两阶段暴力检索的第一阶段 I/O 最多降到 **1/8**，1-bit 编码体积只有 `BFloat16` 的 **1/16**。
- 文本索引支持词位置信息，短语搜索 `hasPhrase` 在 HackerNews 数据集上从 1.343 秒降到 0.033 秒（**40 倍**以上）；新增 `EXPLAIN ANALYZE` 输出实际执行耗时与并行度。
- 新增 `Remote`/`RemoteSecure` 表引擎、`url` 按 scheme 自动调度后端、`DateTime64` 扩展到 0000–9999 年、`groupFormat` 聚合函数、可执行 UDF driver，以及正则 JIT 编译（约 **2.5 倍**）。

## 导读

26.7 的主线是「把已有的优化接成流水线」。Top-N 聚合此前已经有 `optimize_aggregation_in_order` 让分组沿排序键流式完成，这次新增 `optimize_aggregation_in_order_limit` 把 `LIMIT` 推进去，凑够 N 组就停止读取——于是内存从「装下所有 group」变成「只装当前一组」，实测两个数量级的时间与内存收益都来自这里。JOIN 方向则是把右表的连接键复用为运行期索引，在读取前就跳过不可能命中的 granule。向量检索部分把 `QBit` 从「可截断的位平面」扩展成「位精度 × 维度数 × 量化方式」三个正交旋钮，配合 codec 可以自动维护一份紧凑副本做两阶段检索。其余是工程性补齐：可执行 UDF 终于可以纯 SQL 定义，内嵌 Web UI 长成了真正的 SQL 工作台。

---

又过了一个月，这意味着又到了发布新版本的时候！

ClickHouse 26.7 版本包含 61 个新功能 🌻、112 项性能优化 ⛱️、329 个 bug 修复 🍉。

本次发布带来了 `GROUP BY ... ORDER BY ... LIMIT` 的提速、三项 JOIN 改进、基于 `QBit` 的更快的向量检索、带位置信息的短语搜索、`EXPLAIN ANALYZE`、统一的 URL 访问方式，以及更多内容！

## 新贡献者

特别欢迎 26.7 的所有新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

下面是新贡献者的名字：

*Aditya Kumar, Ali Ayman, Andre Murbach Maidl, Antonio Álvarez Caballero, Arbin, Arup Chauhan, Bala Vignesh S, Blackmorse, ClickGap Bot, David Meng, Din, Eduardo Gomez Saldias, GalBenMoshe, Gaurav Dubey, Goutam Adwant, Jitendra, Keguang Xu, Kermit, Lalit Yadav, Manuel Cadarso, Maoyao233, Matheus Agio Nerone, Mihir G, Murphy, NIKTONIKTO717, Oranje AI, S Bala Vignesh, SBALAVIGNESH123, Samuel Krempaský, Sayantanu Dey, Stack Slayer AI, Tamish Mhatre, Umang Agrawal, Vismay, Yang Hu, Yanjun Qiu, adityaksolves, ashishch432, cadarso77, clickhouse-docs-bot, clickhouse-robot-gh, coderashed, fidelaggio, gaurav0107, jaehanbyun, jitendra, jordiori, kgeg401, lefteris gilmaz, linhaojie, lzp, malgamves, mintlify[bot], motsc, slach, unintended, vismaytiwari, wandersofb, ymy*

提示：如果你好奇我们是怎么生成这份名单的，[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

> 发布视频：[YouTube 回放](https://www.youtube.com/watch?v=mKBNLaFOVDA)

也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2026-release-26.7)。

## 更快的 GROUP BY ... ORDER BY ... LIMIT

### 由 Konstantin Bogdanov 和 Nihal Z. Miaji 贡献

Top-N 查询在分析场景里无处不在：

- “给我看最新的事件。”
- “今天最贵的订单是哪些？”
- “按主键顺序返回前 10 条结果。”

它们共享同一个熟悉的 SQL 模式：

```sql
... ORDER BY ... LIMIT N
```

ClickHouse 把 Top-N 当作一等查询模式对待。随着时间推移，引擎已经积累了好几种互补的优化，包括[流式](https://clickhouse.com/docs/sql-reference/statements/select#implementation-details)执行、[按序读取](https://clickhouse.com/blog/clickhouse-faster-queries-with-projections-and-primary-indexes#utilize-indexes-for-preventing-resorting-and-enabling-short-circuiting)、[惰性读取](https://clickhouse.com/blog/clickhouse-gets-lazier-and-faster-introducing-lazy-materialization)以及 [granule 级数据跳过](https://clickhouse.com/blog/clickhouse-top-n-queries-granule-level-data-skipping)。

### 为什么 GROUP BY 通常要读完所有数据

但如果 ClickHouse 必须先做聚合呢？

如果不利用表的排序性质，传统的 `GROUP BY` 必须 ① 把所有分组都留在内存里，直到读完所有行。以 `count()` 为例，ClickHouse 要保留每个 key，并在出现同 key 的新行时递增计数。只有到那时，② `ORDER BY ... LIMIT` 才能丢弃除前 N 个分组以外的所有内容：

![常规 GROUP BY 需要把全部分组保留在内存中](https://clickhouse.com/uploads/Blog_release_26_07_001_8ea05a4d36.png)

### 第一步：不带排序的 GROUP BY ... LIMIT

在 26.5 中，我们[优化](https://clickhouse.com/blog/clickhouse-release-26-05#user-content-group_by_limit_no_order_by)了这个模式的一个版本：不带 `ORDER BY` 的 `GROUP BY ... LIMIT`。ClickHouse 仍然扫描全部输入，但只在内存里保留 N 个任意分组。

### 融合流水线里的两项优化

在 26.7 中，我们通过组合两项优化来解决带排序的场景。

已有的 `optimize_aggregation_in_order` 能识别出分组键恰好是表排序键的前缀的情形，然后按序聚合分组。以 `count()` 为例，这意味着 ① 内存里只有当前的 key 和它的计数。当 key 变化时，ClickHouse 知道这个分组已经完整，② 输出它的计数，并开始计数下一个 key：

![有序聚合只保留当前分组](https://clickhouse.com/uploads/Blog_release_26_07_002_f8200c63e6.png)

26.7 新增的 `optimize_aggregation_in_order_limit` 把 `LIMIT` 推进这条已有的有序聚合流水线。一旦完成并输出了 N 个分组，③ ClickHouse 就停止读取。

**两项优化合在一起，把 `GROUP BY → ORDER BY → LIMIT` 变成了一条低内存、可提前终止的流式流水线。**

### 基准测试：313 倍提速、内存降低 592 倍

为了评估影响，我们在 AWS EC2 `m6i.8xlarge`（32 vCPU、128 GiB 内存）上创建并加载了 [scale factor 为 100 的 TPC-H schema](https://clickhouse.com/docs/getting-started/example-datasets/tpch)。

我们基准测试一个简单的订单汇总查询。它按 order key 返回前 10 个订单，以及它们的行项目数、总数量和折扣与税前的总金额。由于 `lineitem` 按 `(l_orderkey, l_linenumber)` 排序，`GROUP BY` 和 `ORDER BY` 都跟随排序键的首列——正好是这项优化所针对的模式。

```sql
SELECT
    l_orderkey,
    count() AS line_items,
    sum(l_quantity) AS total_quantity,
    sum(l_extendedprice) AS gross_value
FROM lineitem
GROUP BY l_orderkey
ORDER BY l_orderkey
LIMIT 10;
```

首先，我们同时关闭 `optimize_aggregation_in_order` 和 `optimize_aggregation_in_order_limit`，连续跑了三次：

```text
10 rows in set. Elapsed: 2.814 sec. Processed 600.04 million rows, 12.00 GB (213.21 million rows/s., 4.26 GB/s.)
Peak memory usage: 17.33 GiB.

10 rows in set. Elapsed: 2.818 sec. Processed 600.04 million rows, 12.00 GB (212.92 million rows/s., 4.26 GB/s.)
Peak memory usage: 17.35 GiB.

10 rows in set. Elapsed: 2.832 sec. Processed 600.04 million rows, 12.00 GB (211.86 million rows/s., 4.24 GB/s.)
Peak memory usage: 17.35 GiB.
```

接着，我们启用两项优化，重复同样的三轮测试：

```text
10 rows in set. Elapsed: 0.009 sec. Processed 1.77 million rows, 35.39 MB (197.78 million rows/s., 3.96 GB/s.)
Peak memory usage: 29.97 MiB.

10 rows in set. Elapsed: 0.010 sec. Processed 1.77 million rows, 35.39 MB (183.80 million rows/s., 3.68 GB/s.)
Peak memory usage: 34.83 MiB.

10 rows in set. Elapsed: 0.009 sec. Processed 1.77 million rows, 35.39 MB (194.19 million rows/s., 3.88 GB/s.)
Peak memory usage: 30.34 MiB.
```

取每种配置最快的一次：

| Setting       | 运行时间     | 处理行数       | 处理数据量     | 峰值内存    |
|---------------|-------------|----------------|----------------|-------------|
| 两者都关闭     | 2.814 秒    | 6.0004 亿行    | 12.00 GB       | 17.33 GiB   |
| 两者都开启     | 0.009 秒    | 177 万行       | 35.39 MB       | 29.97 MiB   |
| 提升          | **快 313 倍** | **少读 339 倍** | **少读 339 倍** | **少用 592 倍** |

两项优化合在一起带来 **313 倍**提速、处理行数减少 **339 倍**、峰值内存降低 **592 倍**。

> 💡 **译注**：这里的收益不是「代码写得更快」，而是「少读数据」。在没有优化时，`GROUP BY` 必须读完 6 亿行才能确定前 10 个分组，因为后读到的行可能属于排序更靠前的 key；而一旦承认输入已按 `l_orderkey` 有序，第一个 key 的计数在 key 切换的那一刻就已经是终值，可以立刻输出，于是第 11 个 key 出现时整个查询就可以结束——处理行数下降 339 倍正是「只读前 10 组所覆盖的 granule」的结果。这类优化有严格的适用前提：分组键必须是排序键前缀，否则 `optimize_aggregation_in_order` 根本不会触发，调大 `LIMIT` 也无法换来收益。

## JOIN 的右表现在可以裁剪左表

### 由 Shankar Iyer 贡献

每个 ClickHouse 版本都会带来 JOIN 改进，26.7 带来了三项。我们先从一项让右侧引导左侧索引裁剪的优化说起：build 侧的连接键现在可以在读取任何行之前就消除整个 probe 侧的 granule。

这针对分析型负载里一种常见模式：大事实表与一张小得多（或被高选择性过滤条件缩小）的表之间的选择性 JOIN。

我们的 [TPC-H](https://clickhouse.com/docs/getting-started/example-datasets/tpch)（scale factor 100）示例连接查询正是这种形状。它计算属于 `o_totalprice > 500000` 的订单的 `lineitem` 行的收入：

```sql
SELECT
    sum(l.l_extendedprice * (1 - l.l_discount)) AS revenue
FROM lineitem AS l
INNER JOIN orders AS o
    ON l.l_orderkey = o.o_orderkey
WHERE o.o_totalprice > 500000;
```

### 26.7 之前：读取时过滤行

对于默认的[并行 hash join 算法](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#parallel-hash-join)，ClickHouse 会自动把 6 亿行的 `lineitem` 表放在左侧作为 probe 侧，把过滤后的 `orders` 表放在右侧作为 build 侧。ClickHouse 还会应用[运行期过滤](https://clickhouse.com/blog/clickhouse-fast-joins#runtime-filters-in-joins)：

![26.7 之前：运行期过滤在读取之后才剔除行](https://clickhouse.com/uploads/Blog_release_26_07_003_1836daafcc.png)

从右往左读查询流水线（物理查询执行计划）：

① ClickHouse 先对 `orders` 应用 `o_totalprice > 500000` 谓词。

② 用幸存的 `o_orderkey` 值构建一个紧凑的[运行期过滤器](https://clickhouse.com/blog/clickhouse-fast-joins#runtime-filters-in-joins)——一个 Bloom filter 或 min/max 区间。

③ 同一批过滤后的 `orders` 行填充 hash 表。图中使用 `max_threads = 2`，因此并行构建两张 hash 表；通常情况下 `max_threads` 由引擎可用的 CPU 核心数决定。

④ 当 `lineitem` 行到达时，它们的 `l_orderkey` 值会被拿去和运行期过滤器比对。这个检查很轻量：过滤器比步骤 ⑤ 里的 hash 表小得多，通常还留在 CPU 的 L1 或 L2 缓存里。

⑤ 只有通过运行期过滤器的行才会进入更昂贵的 hash 表查找。

这套已有的运行期过滤通过在 hash 表查找之前剔除不匹配的 probe 侧行，减少了 hash join 中浪费掉的 probe 侧工作。但到步骤 ④ 时，ClickHouse 已经选好了 `lineitem` 的 [granule](https://clickhouse.com/docs/guides/clickhouse/data-modelling/sparse-primary-indexes#data-is-organized-into-granules-for-parallel-data-processing)（ClickHouse 中最小的处理单元，默认每个覆盖 8,192 行），并且在处理它们的全部行。

### 26.7 新增：读取之前就跳过 granule

26.7 在已有的行级过滤之前插入了一个额外的运行期阶段。

ClickHouse ④ 复用运行期过滤器里收集到的连接键——一个值集合或一个 min/max 区间——对 `lineitem` 做主键和 skip 索引分析。借助我们在[流式二级索引那篇文章](https://clickhouse.com/blog/streaming-secondary-indices)里描述的增量索引求值技术，它跳过那些不可能包含匹配行的整个 granule。那些 granule 根本不会被读取：

![26.7：先用连接键剪掉 granule，再读取](https://clickhouse.com/uploads/Blog_release_26_07_004_251892a7c4.png)

步骤 ①–③ 保持不变：ClickHouse 过滤 build 侧、构建运行期过滤器、填充 hash 表。

原本的 probe 阶段各后移一步：

⑤ 幸存 granule 里的行拿去和运行期过滤器比对。

⑥ 只有通过的行才进入更昂贵的 hash 表查找。

### 基准测试：6.2 倍提速、内存降低 8.8 倍

为了衡量影响，我们沿用上一节的 TPC-H scale factor 100 数据集和同一台 AWS EC2 `m6i.8xlarge` 实例，32 vCPU、128 GiB 内存。

提醒一下，我们的示例查询计算属于 `o_totalprice > 500000` 的订单的 `lineitem` 行的收入：

```sql
SELECT
    sum(l.l_extendedprice * (1 - l.l_discount)) AS revenue
FROM lineitem AS l
INNER JOIN orders AS o
    ON l.l_orderkey = o.o_orderkey
WHERE o.o_totalprice > 500000;
```

我们对比了三项相关 JOIN 与索引优化在关闭与开启两种情况下的表现。两种配置里查询条件缓存都保持关闭，以免影响结果：

| Setting                                      | 关闭   | 开启   |
|----------------------------------------------|--------|--------|
| `enable_join_runtime_filters`                | `0`    | `1`    |
| `enable_join_runtime_filters_index_analysis` | `0`    | `1`    |
| `use_skip_indexes_on_data_read`              | `0`    | `1`    |
| `use_query_condition_cache`                  | `0`    | `0`    |

首先，三项优化全部关闭，连续跑三次：

```text
1 row in set. Elapsed: 0.600 sec. Processed 750.04 million rows, 13.23 GB (1.25 billion rows/s., 22.03 GB/s.)
Peak memory usage: 19.70 MiB.

1 row in set. Elapsed: 0.597 sec. Processed 750.04 million rows, 13.23 GB (1.26 billion rows/s., 22.14 GB/s.)
Peak memory usage: 29.58 MiB.

1 row in set. Elapsed: 0.599 sec. Processed 750.04 million rows, 13.23 GB (1.25 billion rows/s., 22.10 GB/s.)
Peak memory usage: 25.74 MiB.
```

接着，三项优化全部开启，重复同样的三轮测试：

```text
1 row in set. Elapsed: 0.099 sec. Processed 162.98 million rows, 1.41 GB (1.65 billion rows/s., 14.29 GB/s.)
Peak memory usage: 3.90 MiB.

1 row in set. Elapsed: 0.097 sec. Processed 162.98 million rows, 1.41 GB (1.68 billion rows/s., 14.51 GB/s.)
Peak memory usage: 6.84 MiB.

1 row in set. Elapsed: 0.097 sec. Processed 162.98 million rows, 1.41 GB (1.67 billion rows/s., 14.48 GB/s.)
Peak memory usage: 3.38 MiB.
```

取每种配置最快的一次：

| Setting      | 运行时间       | 处理行数       | 处理数据量     | 峰值内存     |
|--------------|----------------|----------------|----------------|--------------|
| 全部关闭      | 0.597 秒       | 7.5004 亿行    | 13.23 GB       | 29.58 MiB    |
| 全部开启      | 0.097 秒       | 1.6298 亿行    | 1.41 GB        | 3.38 MiB     |
| 提升         | **快 6.2 倍**   | **少读 4.6 倍** | **少读 9.4 倍** | **少用 8.8 倍** |

三项优化全部开启后，查询快约 **6.2 倍**、处理行数减少 **4.6 倍**、处理数据量减少 **9.4 倍**、峰值内存降低 **8.8 倍**。

## 用紧凑行引用缩小 JOIN hash 表

### 由 Harikrishnan Prabakaran 贡献

第一项 JOIN 改进减少了到达 join 的 probe 侧数据量。第二项则让 build 侧的 hash 表本身变小。

如上所示，ClickHouse 在 build 阶段把右侧的行插入内存中的 hash 表，每个表项携带一个指向对应行的引用。在 26.7 中，ClickHouse 把该引用存成紧凑的、**对所有 key 类型都适用的 8 字节索引值**。

结果是，`ALL` join 的 hash 表项现在和 `ANY` join 一样紧凑，从而降低内存占用、改善缓存效率。

在包含 1 亿到 3 亿行的 join 上，这一改动带来中位数 **12%** 的提速和 **15%** 的峰值内存下降。对于 `UInt64` 键上的 `INNER` join，提升达到 **21%** 的执行提速和 **38%** 的内存下降。

## DPsub：第三种 JOIN 排序算法

### 由 Fisnik Kastrati 贡献

上面描述的前两项 JOIN 改进优化的是 hash join 算法本身的效率：一项减少 probe 侧输入，另一项缩小 build 侧 hash 表。

第三项则在更高一层工作：自动决定多表查询应该如何安排这些 join。

在上面的第一个 JOIN 小节里，我们看到 ClickHouse 自动把较小的输入放到两表并行 hash join 的右侧（build 侧）。ClickHouse 也早就支持在更大的 join 图上自动重排。

如[这里](https://clickhouse.com/blog/clickhouse-fast-joins#statistics-based-join-reordering)更详细的描述，ClickHouse 使用列统计估算中间结果的大小，并选出好的 join 树。到目前为止，它对较小的 join 图使用穷举式 `dpsize` 搜索，对较大的使用更快的 `greedy` 算法。

26.7 增加了第三个选项：`dpsub`，它在表子集上做动态规划：

```text
SET query_plan_optimize_join_order_algorithm = 'dpsub';
```

`dpsub` 会考虑所有合法的连接顺序并选出代价最低的计划，优化开销比 `dpsize` 更低。它还支持非 inner join。

算法可以串起来提供兜底：

```text
SET query_plan_optimize_join_order_algorithm = 'dpsub,greedy';
```

ClickHouse 按顺序尝试，当某个算法无法处理该查询时回退到下一个。

## 基于 QBit 的更快的向量检索

向量检索通过比较 embedding（底层数据的高维数值表示）来找到语义相似的条目——相关文档、商品或图片。

ClickHouse 26.7 引入了多项改进来更高效地检索这些向量：`QBit` 的 `Int8` 支持、用于少读维度的 stride 存储、用于改善量化的随机 Hadamard 旋转，以及用于快速两阶段检索的量化 codec。下面逐一展开。

理解这些改进最好的方式是看它们跑起来。Alexey Milovidov 构建了 [embeddings.info](https://embeddings.info/)，一个由 ClickHouse 驱动、可交互探索数百万张图片 embedding 的浏览器。

![embeddings.info 交互式向量检索演示](https://clickhouse.com/uploads/623612659_58de543d_aa71_41f5_872a_5d8202c5e420_400b7737c7.png)

选一张图片找它的最近邻，然后切换 embedding 模型、数值表示、旋转、位精度或维度数，观察它们对检索速度和质量的影​​响。完整实现和数据管道在 [ClickHouse/embeddings 仓库](https://github.com/ClickHouse/embeddings)里。

先快速回顾一下 `QBit`。[25.10 引入](https://clickhouse.com/blog/clickhouse-release-25-10#qbit-data-type)、[自 26.2 起生产可用](https://clickhouse.com/blog/clickhouse-release-26-02#user-content-production-ready-text-index-and-qbit-data-type)的 `QBit` 是一种[为存储向量 embedding 而设计](https://clickhouse.com/blog/qbit-vector-search)的数据类型：

```sql
CREATE TABLE vectors
(
    id UInt64,
    name String,
    vec QBit(BFloat16, 1536),
    ...
)
ORDER BY (...);
```

这里 `QBit(BFloat16, 1536)` 存储一个 1,536 维的 embedding，每个坐标使用 `BFloat16` 类型。

`QBit` 特别的地方在于，查询可以选择读取这些向量的精确程度。`BFloat16` 每个坐标用 16 位，`QBit` 把这些位组织成从最高有效位到最低有效位的、可独立读取的平面。因此一个距离查询可以只读前 N 个平面：

```sql
SELECT id, name
FROM vectors
ORDER BY L2DistanceTransposed(vec, target, 10)
LIMIT 10;
```

最后一个参数告诉 ClickHouse 使用 16 位中的 10 个最高有效位。读更少的位意味着更少的 I/O 和更快的距离计算；读更多则提供更高精度和召回。

这在规模化时才显出意义。十亿个 1,536 维的 `BFloat16` 向量包含约 3 TB 未压缩数值数据。读 10 个位平面而不是全部 16 个，可把向量数据读取量减少 37.5%。当速度比完美召回更重要时，查询还可以进一步降到 8 位甚至 4 位。

用更少的位不可避免地损失一些信息。那怎样才能在更低精度下保住更多检索质量？

这就引出了 26.7 的第一项 QBit 改进：`Int8` 量化。

## QBit：灵活的 Int8 量化

### 由 Alexey Milovidov 贡献

读取更少的位平面让向量检索更快，但也丢弃了信息。ClickHouse 26.7 增加了一个更高效的起点：embedding 现在可以被量化成 `Int8` 并直接存进 `QBit`。

**给非数学背景的读者**：[量化](https://en.wikipedia.org/wiki/Quantization) 用更少的位表示 embedding 值，在尽可能保住检索精度的前提下减少存储、加快距离计算。

`QBit(Int8, N)` 保留了 QBit 的运行期灵活性。数据按八个位平面存储，每个查询可以从「一个二进位」到「全部八位」之间任选精度。

ClickHouse 的 Int8 量化器使用 256 个非均匀桶，专为高斯分布的 embedding 坐标设计。桶边界经过调优，以最小化量化数据上距离计算的均方误差。这不需要扫描数据、估算分布或按数据集校准。专用的 `quantizeBFloat16ToInt8` 和 `dequantizeInt8ToBFloat16` 函数暴露了这项能力：

```sql
CREATE TABLE images
(
    id UInt64,
    emb QBit(Int8, 2048),
    ...
)
ORDER BY (...);

INSERT INTO images
SELECT
    id,
    quantizeBFloat16ToInt8(embedding * sqrt(2048)),
    ...
FROM src;
```

对于单位归一化的 embedding，乘以维度数的平方根可以把坐标带到量化器期望的量级。之后查询可以在运行期选择精度：

```sql
SELECT id
FROM images
ORDER BY cosineDistanceTransposedQuantized(emb, target, 4)
LIMIT 10;
```

这里 ClickHouse 只读四个最高有效位平面，是完整八位表示所需向量数据的一半。距离函数直接解释量化值，在计算过程中把它们重建出来。因此同一份存储的向量既支持 1-bit 二值量化，也支持完整的 8-bit 精度。在测试数据集上，用满八位可以达到约 99–99.5% 的召回，更低精度则带来逐步增大的 I/O 节省。

位精度只是减少工作量的一种方式。下一项改进让 ClickHouse 还能少读向量维度。

## QBit：用 stride 存储少读维度

### 由 Alexey Milovidov 贡献

位平面让查询可以控制在每个向量坐标上读多少位。ClickHouse 26.7 增加了第二个控制项：读多少个维度。

一个可选的第三个 `QBit` 参数——stride——把向量的维度划分成可独立读取的组：

```sql
emb QBit(Int8, 1024, 256)
```

这会把 1,024 个维度存成四组、每组 256 个。在每组内部，八个 `Int8` 位平面作为独立的磁盘流存储：

![stride 存储把维度分组，每组内部再按位平面拆流](https://clickhouse.com/uploads/Screenshot_2026_08_05_at_12_21_14_bbbf452a64.png)

因此一个查询可以同时选择位精度和维度数：

```sql
...ORDER BY cosineDistanceTransposedQuantized(
    emb,
    target,
    4,     -- 读四个位平面
    256    -- 只读前 256 个维度
)
```

这个查询只从向量的前四分之一读取四位：32 条可用流里的四条，约为等效 Float32 向量数据量的 3%。

stride 存储对用 [Matryoshka Representation Learning](https://arxiv.org/abs/2205.13147) 训练的 embedding 特别有用。这类模型在训练时安排信息，使得向量的前缀——比如前 256 或 512 维——本身仍然是可用的表示。于是查询可以在不为每份 embedding 存多个版本的前提下，用一点召回换大幅减少的 I/O 和更快的距离计算。

QBit 现在可以同时调整读取的位数和维度数。

下一项改进关注的是：当这些向量被量化时，如何保住更多检索质量。

## 用随机 Hadamard 旋转改善量化

### 由 Alexey Milovidov 贡献

当信息均匀分布在向量各维度上时，量化效果最好。真实的 embedding 并不总是这么配合：有些维度可能承载远大于其他的数值或变化幅度，导致低精度量化损失掉不成比例的信息。

常见的解决办法是在量化之前旋转向量空间。对每个已存向量和查询向量施加同一个正交旋转，可以保持它们原有的距离，同时把信息更均匀地铺到各维度上，于是量化能带来更小的误差。

一般的随机旋转需要昂贵的矩阵乘法。Hadamard 变换能以高得多的效率提供同类的混合效果。ClickHouse 26.7 引入了 `randomHadamardTransform`，作为向量量化流水线的构件：

```sql
SELECT randomHadamardTransform(
    [1., 2., 3., 4.]::Array(Float32)
);

-- [0, 2, 1, -5]
-- 一个正交、保范数的旋转
```

这个变换是确定性的：同一个 seed 产生同一个旋转，因此可以在写入和检索时一致地应用：

```sql
SELECT randomHadamardTransform(v, seed);
```

可选的第三个参数会把变换后的向量截断到指定维度数：

```sql
SELECT randomHadamardTransform(v, seed, 256);
```

这产生一个 Johnson–Lindenstrauss 风格的随机投影：一个更小、但近似保持距离的表示。

随机 Hadamard 旋转让显式构建更高质量的量​​化流水线成为可能。

下一项改进把这项工作打包成一个 codec，于是 ClickHouse 可以自动管理量化后的表示。

## 量化 codec：快速两阶段向量检索

### 由 Shankar Iyer 贡献

前面的改进提供了自定义量化流水线的构件：旋转向量、量化它们、存储结果表示、调用合适的距离函数。

ClickHouse 26.7 现在可以通过量化 codec 自动管理这些。这个 codec 在全精度向量旁边存一份紧凑的量化副本：

```sql
CREATE TABLE vecs
(
    id UInt32,
    v Array(BFloat16) CODEC(Quantized('rabitq', 384)),
    ...
)
ORDER BY (...);
```

支持的方法包括 `int8`、1-bit 的 `rabitq`、2-bit 的 `turboquant`、`mrl` 以及乘积量化（`pq`）。codec 负责所需的变换，并同时维护两份表示。

量化编码使得无需向量索引也能做快速两阶段暴力检索：

```sql
SET vector_search_use_quantized_codes = 1;

SELECT id
FROM vecs
ORDER BY L2Distance(v, target)
LIMIT 10;
```

第一阶段，ClickHouse 扫描小得多的量化表示，用近似距离挑出有希望的候选。第二阶段，只为这些候选读取全精度向量并重算精确距离。

每一个向量仍然都被考虑到，但昂贵的全精度工作被限制在一个很小的候选清单上。量化的第一阶段最多可减少 **8 倍** I/O，而 1-bit 编码的体积只有原始 `BFloat16` 向量的 **1/16**。

查询本身保持不变：开启量化编码检索后，ClickHouse 会自动先做近似扫描、再做全精度重打分。

26.7 的向量检索改进到此为止。

接下来看文本搜索和更快的短语匹配。

## 为短语匹配存储位置

### 由 Elmi Ahmadov 贡献

文本索引现在会存储 token 位置，这是高效短语搜索所必需的。该特性目前是实验性的，需要开启 `allow_experimental_text_index_phrase_search` 设置。

我们用可靠的 [HackerNews 数据集](https://clickhouse.com/docs/getting-started/example-datasets/hacker-news)来试一下，先建一张带短语搜索文本索引的表：

```sql
CREATE TABLE hackernews
(
    `id` Int64,
    `deleted` Int64,
    `type` String,
    `by` String,
    `time` DateTime64(9),
    `text` String,
    `dead` Int64,
    `parent` Int64,
    `poll` Int64,
    `kids` Array(Int64),
    `url` String,
    `score` Int64,
    `title` String,
    `parts` Array(Int64),
    `descendants` Int64,
     INDEX idx_text text TYPE text(
       tokenizer = 'splitByNonAlpha', support_phrase_search = 1)

)
ORDER BY time
SETTINGS allow_experimental_text_index_phrase_search = 1;
```

我们还会在 ClickHouse 26.6 上建一张（不支持短语搜索的）同样的表用于对比，然后写入数据：

```sql
INSERT INTO hackernews
SELECT *
FROM url('https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/hacknernews.csv.gz', 'CSVWithNames');
```

接着统计有多少帖子包含短语 `Google web search`：

```sql
SELECT count() FROM hackernews WHERE hasPhrase(text, 'Google web search');
```

在 26.6 上：

```text
┌─count()─┐
│      82 │
└─────────┘

1 row in set. Elapsed: 1.343 sec. Processed 22.67 million rows, 7.57 GB (16.88 million rows/s., 5.64 GB/s.)
Peak memory usage: 247.40 MiB.

┌─count()─┐
│      82 │
└─────────┘

1 row in set. Elapsed: 1.645 sec. Processed 22.67 million rows, 7.57 GB (13.78 million rows/s., 4.60 GB/s.)
Peak memory usage: 280.37 MiB.

┌─count()─┐
│      82 │
└─────────┘

1 row in set. Elapsed: 1.448 sec. Processed 22.67 million rows, 7.57 GB (15.66 million rows/s., 5.23 GB/s.)
Peak memory usage: 282.45 MiB.
```

在 26.7 上：

```text
┌─count()─┐
│      82 │
└─────────┘

1 row in set. Elapsed: 0.033 sec. Processed 22.67 million rows, 22.67 MB (681.49 million rows/s., 681.49 MB/s.)
Peak memory usage: 42.51 MiB.

1 row in set. Elapsed: 0.034 sec. Processed 22.67 million rows, 22.67 MB (668.31 million rows/s., 668.31 MB/s.)
Peak memory usage: 42.16 MiB.

1 row in set. Elapsed: 0.039 sec. Processed 22.67 million rows, 22.67 MB (588.34 million rows/s., 588.34 MB/s.)
Peak memory usage: 38.66 MiB.
```

26.6 上最好的一次是 1.343 秒，26.7 上是 33 毫秒，26.7 快了 40 倍以上。

## EXPLAIN ANALYZE

### 由 Kirill Kopnev 贡献

ClickHouse 的 [EXPLAIN 子句](https://clickhouse.com/docs/reference/statements/explain)家族让你在逐级加深的处理阶段检视一条查询：从解析出的抽象语法树（`AST`）和被分析的查询树，到尚未考虑可用执行并行度的逻辑执行计划（`PLAN`），再到物理执行计划——也就是流水线——展示这些逻辑计划步骤如何在可用 CPU 核心数下分发到并行处理线程（`PIPELINE`）。

它还能跑索引分析，展示主键索引和 skip 索引会剔除哪些 part 和 granule，而且全程不执行完整查询。

`EXPLAIN` 家族一直在长大。在 26.6 中，[hypothetical skip indexes](https://clickhouse.com/blog/clickhouse-release-26-06#user-content-hypothetical_skip_indexes) 与 [EXPLAIN WHATIF](https://clickhouse.com/docs/reference/statements/explain#explain-whatif) 一起到来，让你在把索引真正落盘之前评估它的潜在效果。

在 26.7 中，[EXPLAIN ANALYZE](https://clickhouse.com/docs/reference/statements/explain#explain-analyze) 补上了「计划」与「实测」之间的差距。它会跑完每一个查询处理阶段：创建并优化逻辑执行计划、构建物理流水线、执行该流水线。然后它丢弃结果行，把实际执行期间采集到的测量值标注到逻辑执行计划树上。

### 计划时间、执行时间与并行度

`EXPLAIN ANALYZE` 把查询的两个主要阶段分开显示：**计划时间**，涵盖逻辑计划创建、计划优化与物理计划（流水线）构建；以及**执行时间**，涵盖该流水线的实际运行。

最值得注意的是，`EXPLAIN ANALYZE` 揭示每个阶段观察到的**并行度**——即并行工作的 CPU 线程平均数与该阶段可用最大值的对比。这有助于找出潜在瓶颈，尤其是那些明明有更强并行能力却基本串行运行的阶段。

拿上一节的短语匹配查询试试：

```sql
EXPLAIN ANALYZE
SELECT count()
FROM hackernews
WHERE hasPhrase(text, 'Google web search');
```

```text
┌─explain─────────────────────────────────────────────────────────────────────────────────────┐
│ Query summary:                                                                              │
│   Time:        29.32 ms (planning 1.74 ms · execution 27.58 ms)                             │
│   Read:        22.67 million rows, 22.67 MB (822.00 million rows/s., 822.00 MB/s.)          │
│   Peak memory: 42.13 MiB                                                                    │
│                                                                                             │
│ Output: count()                                                                             │
│                                                                                             │
│ Expression ((Project names + Projection))                                                   │
│ │  I/O: rows 1 → 1 · 8 B → 8 B                                                              │
│ │    time 1.33 us (0.0%) · parallelism 0.94/1                                               │
│ └──Aggregating                                                                              │
│    │  Keys:                                                                                 │
│    │  Aggregates: count()                                                                   │
│    │  Skip merging: 0                                                                       │
│    │  I/O: rows 82 → 1 (1.22%) · 0 B → 8 B                                                  │
│    │    Stage (partial aggregation): time 100.30 us (0.4%) · parallelism 0.96/12            │
│    │    Stage (final aggregation): time 2.83 us (0.0%) · parallelism 1.00/1                 │
│    └──Expression (Before GROUP BY)                                                          │
│       │  I/O: rows 82 → 82                                                                  │
│       │    time 16.87 us (0.1%) · parallelism 0.60/12                                       │
│       └──Filter                                                                             │
│          │  Filter column: __text_index_idx_text_hasPhrase_df63d4eb06569fbf3c4f7c773f7332ac │
│          │  I/O: rows 22.67 million → 82 (0.00%) · 22.67 MB → 0 B                           │
│          │    time 2.68 ms (9.7%) · parallelism 2.24/12                                     │
│          └──ReadFromMergeTree (default.hackernews)                                          │
│                Read type: Default                                                           │
│                Parts: 6 | Granules: 3533                                                    │
│                Output: __text_index_idx_text_hasPhrase_df63d4eb06569fbf3c4f7c773f7332ac     │
│                Indexes:                                                                     │
│                  PrimaryKey                                                                 │
│                    Condition: true                                                          │
│                    Parts: 6/6                                                               │
│                    Granules: 3533/3533                                                      │
│                  Skip                                                                       │
│                    Name: idx_text                                                           │
│                    Description: text GRANULARITY 100000000                                  │
│                    Condition: (mode: All; tokens: ["Google", "search", "web"])              │
│                    Parts: 6/6                                                               │
│                    Granules: 3533/3533                                                      │
│                  Ranges: 6                                                                  │
│                I/O: rows 0 → 22.67 million · 0 B → 22.67 MB                                 │
│                  time 27.18 ms (98.6%) · parallelism 11.59/12                               │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
```

顶部把 **29.32 ms 的总运行时间**拆成 **1.74 ms 计划时间**和 **27.58 ms 执行时间**。它还报告了总读取数据量、吞吐和峰值内存。

摘要之下，标注过的计划展示了每一步流过多少数据、消耗多少执行时间、各阶段达到多少并行度。

自底向上读计划，`ReadFromMergeTree` 先从 `hackernews` 里读出选中的 6 个 part 和 3,533 个 granule，产出 **2,267 万行、22.67 MB**。这一阶段主导了执行，耗 **27.18 ms，占执行时间的 98.6%**，平均使用 **12 个可用 CPU 线程中的 11.59 个**，几乎满并行。

`Filter` 步骤接着应用 `hasPhrase(text, 'Google web search')`，把这 **2,267 万候选行缩减到仅 82 个匹配**。它耗时 **2.68 ms，占执行时间 9.7%**，平均并行度是 **12 个 CPU 线程中的 2.24 个**。

最后，聚合把 82 个匹配行变成单个 `count()` 结果。它的 partial 阶段平均约一个线程，final 聚合是单线程的。数据已经这么少，再拆分也没有收益。

一眼就能看出查询把时间花在哪、数据在流水线中如何被削减，以及每个阶段对可用 CPU 并行度的利用效率。

## Remote 与 RemoteSecure 引擎

### 由 Alexey Milovidov 贡献

[数据联邦](https://en.wikipedia.org/wiki/Federated_database_system) 是 ClickHouse 的核心能力。查询引擎可以直接从 [60 多个](https://play.clickhouse.com/play?user=play&tab=Query%20A#V0lUSCBib3RoIEFTICgKICAgICAgICBTRUxFQ1QgbmFtZSwgJ1RhYmxlIGZ1bmN0aW9uJyBhcyBjYXRlZ29yeQogICAgICAgIEZST00gc3lzdGVtLnRhYmxlX2Z1bmN0aW9ucyAKICAgIFVOSU9OIEFMTAogICAgICAgIFNFTEVDVCBuYW1lLCAnVGFibGUgZW5naW5lJyBhcyBjYXRlZ29yeQogICAgICAgIEZST00gc3lzdGVtLnRhYmxlX2VuZ2luZXMKKQpTRUxFQ1QgKiAKRlJPTSBib3RoCldIRVJFIAogICAgTk9UIG5hbWUgaWxpa2UgJyVtZXJnZVRyZWUlJyBBTkQKICAgIE5PVCBuYW1lIGlpa2UgJyV2aWV3JScgQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJXZhbHVlcyUnIEFORAogICAgTk9UIG5hbWUgaWxpa2UgJyclemVyb3MlJyBBTkQKICAgIE5PVCBuYW1lIGlsaWtlICclY29zbiUnIEFORAogICAgTk9UIG5hbWUgaWxpa2UgJyVjb3NuJScgQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJWJ1ZmZlciUnIEFORAogICAgTk9UIG5hbWUgaWxpa2UgJyVyZXBsaWNhJScgQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJWRpc3RyaWJ1dGVkJScgQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJWpzb24lJyBBTkQKICAgIE5PVCBuYW1lIGlsaWtlICclcmFuZG9tJScgQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJW1lcmdlJSdBTkQKICAgIE5PVCBuYW1lIGlsaWtlICclbnVsbCUnQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJW51bWJlcnMlJ0FORAogICAgTk9UIG5hbWUgaWxpa2UgJyVvc3MlJ0FORAogICAgTk9UIG5hbWUgSU4gWydjbHVzdGVyJywgJ2Zvcm1hdCcsICdpbnB1dCcsICdKb2luJywgJ0tlZXBlck1hcCcsICdMb2cnLCAnTWVtb3J5JywgJ1NldCcsICdTdHJpcGVMb2cnLCAnVGlueUxvZyddICAgIApPUkRFUiBCWSBsb3dlcihuYW1lKQ==) 外部系统和 [100 多种格式](https://play.clickhouse.com/play?user=play&tab=Query%20B#U0VMRUNUICogCkZST00gc3lzdGVtLmZvcm1hdHMKT1JERVIgQlkgbmFtZSA=)读取和连接数据，无需先把数据导入 ClickHouse。

这可以通过[表函数](https://clickhouse.com/docs/reference/functions/table-functions)完成，它们把远程数据源暴露成一张表，可以像本地 ClickHouse 表一样在 `SELECT`——对许多数据源还包括 `INSERT`——中使用。很多表函数还有[对应的表引擎](https://clickhouse.com/docs/reference/engines/table-engines/index#integration-engines)，让连接可以定义一次，而不必在每条查询里重复。

长期存在的 `remote` 和 `remoteSecure` 表函数提供 ClickHouse 到 ClickHouse 的联邦能力：一个集群可以读写另一个集群托管的表。ClickHouse 26.7 新增了专用的 `Remote` 和 `RemoteSecure` 表引擎，用于持久地定义这些连接。

持久化的远程表简化了多区域分析、跨隔离部署的集中报表，以及用 `INSERT SELECT` 做迁移或回填。它们在 ClickHouse Cloud 里尤其有用：`RemoteSecure` 可以把另一个服务或区域的表以普通本地表名的形式暴露出来。

### **示例**

假设 `prod` 服务器的 `default` 数据库里有一张 `events` 表。我们可以把它以持久化的本地表名暴露出来：

```sql
CREATE TABLE events_on_prod
ENGINE = Remote('prod:9000', default, events);
```

不需要列清单：ClickHouse 会从远程表推断结构。建出来的表就是一个持久链接，读写都会转发到 `prod`：

```sql
SELECT count()
FROM events_on_prod;

INSERT INTO events_on_prod
SELECT *
FROM local_events;
```

`RemoteSecure` 通过 TLS 提供同样的能力。两个引擎都支持 `host{1..3}:9000` 这类集群式地址模式，TLS 下则是 `host{1..3}:9440`。

## URL 的统一

### 由 Alexey Milovidov 贡献

`url` 表函数和 `URL` 表引擎现在会根据 URL scheme 分派到正确的后端。

它适用于文件路径、S3、GCS、Azure 和 HDFS，HTTP 则和以前一样继续可用。

下面是从 S3 bucket 查询 [Amazon reviews 数据集](https://clickhouse.com/docs/getting-started/example-datasets/amazon-reviews)的例子：

```sql
SELECT count(), avg(star_rating)
FROM url('s3://datasets-documentation/amazon_reviews/amazon_reviews_2015.snappy.parquet');
```

```text
┌──count()─┬──avg(star_rating)─┐
│ 41905631 │ 4.249571829618793 │
└──────────┴───────────────────┘
```

对于需要凭据的后端，凭据可以作为额外参数传入，或以环境变量提供。

例如查询 S3 时可以这样传凭据：

```sql
SELECT count()
FROM url(
  's3://not/public/file.parquet',
  '<AWS_ACCESS_KEY_ID>',
  '<AWS_SECRET_ACCESS_KEY>',
  '<AWS_SESSION_TOKEN>'
);
```

或者（在使用 [clickhouse-local](https://clickhouse.com/docs/operations/utilities/clickhouse-local) 时）以环境变量提供：

```text
export AWS_ACCESS_KEY_ID="<AWS_ACCESS_KEY_ID>"
export AWS_SECRET_ACCESS_KEY="<AWS_SECRET_ACCESS_KEY>"
export AWS_SESSION_TOKEN="<AWS_SESSION_TOKEN>"
```

```sql
SELECT count()
FROM url(
 's3://not/public/file.parquet',
);
```

## DateTime64：0000 到 9999 年

### 由 Alexey Milovidov 贡献

在 ClickHouse 26.7 之前，`DateTime64` 类型支持 1900 到 2299 年的值。自 26.7 发布起，它支持 0000-01-01 到 9999-12-31。

我们借一份包含历史与未来事件的小数据集看看它怎么工作：

```sql
SELECT *
FROM s3('s3://public-pme/26.7/history_events.parquet')
LIMIT 10;
```

```text
┌─event────────────────────────────────────────────┬─happened────────────────┬─category────┐
│ Eruption of Mount Vesuvius buries Pompeii        │ 0079-08-24 13:00:00.000 │ disaster    │
│ Roman Emperor Hadrian begins the wall in Britain │ 0122-01-01 00:00:00.000 │ politics    │
│ Diocletian splits the Roman Empire               │ 0285-01-01 00:00:00.000 │ politics    │
│ Council of Nicaea convenes                       │ 0325-05-20 00:00:00.000 │ religion    │
│ Fall of the Western Roman Empire                 │ 0476-09-04 00:00:00.000 │ politics    │
│ Justinian's Corpus Juris Civilis published       │ 0534-01-01 00:00:00.000 │ law         │
│ The Hijra: Muhammad travels to Medina            │ 0622-09-24 00:00:00.000 │ religion    │
│ Coronation of Charlemagne as Holy Roman Emperor  │ 0800-12-25 12:00:00.000 │ politics    │
│ Leif Erikson reaches North America               │ 1000-01-01 00:00:00.000 │ exploration │
│ Norman conquest at the Battle of Hastings        │ 1066-10-14 09:00:00.000 │ military    │
└──────────────────────────────────────────────────┴─────────────────────────┴─────────────┘
```

建一张表：

```sql
CREATE TABLE history
(
    event    String,
    happened DateTime64(3),
    category LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY happened;
```

然后写入数据：

```sql
INSERT INTO history
SELECT *
FROM s3('s3://public-pme/26.7/history_events.parquet');
```

接着可以算出事件距今多久：

```sql
SELECT event, age('year', happened, now()) AS years_ago
FROM history
WHERE category != 'future'
ORDER BY years_ago DESC
LIMIT 10;
```

```text
┌─event────────────────────────────────────────────┬─years_ago─┐
│ Eruption of Mount Vesuvius buries Pompeii        │      1946 │
│ Roman Emperor Hadrian begins the wall in Britain │      1904 │
│ Diocletian splits the Roman Empire               │      1742 │
│ Council of Nicaea convenes                       │      1702 │
│ Fall of the Western Roman Empire                 │      1550 │
│ Justinian's Corpus Juris Civilis published       │      1492 │
│ The Hijra: Muhammad travels to Medina            │      1403 │
│ Coronation of Charlemagne as Holy Roman Emperor  │      1225 │
│ Leif Erikson reaches North America               │      1027 │
│ Norman conquest at the Battle of Hastings        │       960 │
└──────────────────────────────────────────────────┴───────────
```

我们还能从一个日期推算一千年后，而如果结果超过 2299 年，这在以前是做不到的：

```sql
SELECT event, happened, happened + INTERVAL 1000 YEAR AS one_millennium_later
FROM history
WHERE happened > '1300-01-01'
ORDER BY happened
LIMIT 5;
```

```text
┌─event──────────────────────────────────┬────────────────happened─┬────one_millennium_later─┐
│ The Black Death reaches Europe         │ 1347-10-01 00:00:00.000 │ 2347-10-01 00:00:00.000 │
│ Gutenberg completes the printing press │ 1440-01-01 00:00:00.000 │ 2440-01-01 00:00:00.000 │
│ Fall of Constantinople to the Ottomans │ 1453-05-29 06:00:00.000 │ 2453-05-29 06:00:00.000 │
│ Columbus reaches the Americas          │ 1492-10-12 06:00:00.000 │ 2492-10-12 06:00:00.000 │
│ Vasco da Gama reaches India by sea     │ 1498-05-20 00:00:00.000 │ 2498-05-20 00:00:00.000 │
└────────────────────────────────────────┴─────────────────────────┴─────────────────────────┘
```

## groupFormat

### 由 Yang Hu 贡献

`groupFormat` 是一个聚合函数，它把每个分组的行用任意输出格式格式化，并把结果作为字符串返回。

这个函数适合把分组数据发往 LLM 或 webhook，也适合做报表。

下面的查询把历史数据集按世纪分组，并为每组返回 JSON 格式的事件名与年份：

```sql
SELECT intDiv(toYear(happened), 100) + 1  AS century,
       groupFormat('JSONEachRow')(event, toYear(happened))
FROM history
GROUP BY century HAVING length(groupArray(happened)) > 1
ORDER BY century
LIMIT 5;
```

```text
┌─century─┬─groupFormat('JSONEachRow')(event, toYear(happened))────────────────┐
│      11 │ {"c1":"Leif Erikson reaches North America","c2":1000}             ↴│
│         │↳{"c1":"Norman conquest at the Battle of Hastings","c2":1066}      ↴│
│         │↳{"c1":"First Crusade captures Jerusalem","c2":1099}               ↴│
│      13 │ {"c1":"Signing of the Magna Carta","c2":1215}                     ↴│
│         │↳{"c1":"Marco Polo departs for Asia","c2":1271}                    ↴│
│      15 │ {"c1":"Gutenberg completes the printing press","c2":1440}         ↴│
│         │↳{"c1":"Fall of Constantinople to the Ottomans","c2":1453}         ↴│
│         │↳{"c1":"Columbus reaches the Americas","c2":1492}                  ↴│
│         │↳{"c1":"Vasco da Gama reaches India by sea","c2":1498}             ↴│
│      16 │ {"c1":"Luther posts the Ninety-five Theses","c2":1517}            ↴│
│         │↳{"c1":"Magellan's expedition circumnavigates the globe","c2":1522}↴│
│         │↳{"c1":"Copernicus publishes On the Revolutions","c2":1543}        ↴│
│         │↳{"c1":"Defeat of the Spanish Armada","c2":1588}                   ↴│
│      17 │ {"c1":"Galileo observes the moons of Jupiter","c2":1610}          ↴│
│         │↳{"c1":"The Mayflower reaches Plymouth","c2":1620}                 ↴│
│         │↳{"c1":"Newton publishes the Principia","c2":1687}                 ↴│
└─────────┴────────────────────────────────────────────────────────────────────┘
```

## 可执行 UDF 的 driver

### 由 Daniil Timižev 和 Alexey Milovidov 贡献

ClickHouse 早已支持[可执行用户定义函数](https://clickhouse.com/docs/reference/functions/regular-functions/udf#executable-user-defined-functions)，但此前创建这样一个函数需要在 SQL 之外做两件独立的事：准备可执行文件本身，以及编写描述如何运行它的 ClickHouse 配置。

ClickHouse 26.7 引入了实验性的**可执行 UDF driver**。一旦在服务器上为某种编程语言或工具链配置好了 driver，用户就可以**直接在标准的 SQL `CREATE FUNCTION` 语句里**用 C、Rust、Python 或任何受支持的语言写完整个 UDF。这一条语句就是用户需要做的全部：没有单独的源文件、编译步骤、可执行文件部署，也没有可执行 UDF 的配置。

driver 负责其余一切。它从 `CREATE FUNCTION` 里取出函数签名和内嵌源码，编译、解释或以其他方式处理它，产出 ClickHouse 已经知道如何加载和运行的可执行文件与配置。

driver 是在 XML 或 YAML 中定义的服务端配方。它声明：

* 通过 `CREATE FUNCTION ... ENGINE` 暴露的名称。
* 创建可执行 UDF 的命令。
* 可选的清理命令。
* 可选的、经过校验的参数，用于从 SQL 配置这个 driver。
* 可选的、提供给其命令的环境变量。

`CREATE FUNCTION` 里接受什么语言由选中的 driver 决定。

[PR](https://github.com/ClickHouse/ClickHouse/issues/71172) 里的概念验证 `GVisorC` driver 是专门为 C 构建的：它的创建脚本接受一段 C 函数体，把它包装并编译，产出一个可执行 UDF：

```xml
<clickhouse>
   <driver>
       <name>GVisorC</name>

       <create_command>
           ../user_defined_executable_function_drivers/gvisor_c_create.sh
       </create_command>

       <drop_command>
           ../user_defined_executable_function_drivers/gvisor_c_drop.sh
       </drop_command>

       <env>
           <CLICKHOUSE_C_DRIVER_MEMORY>256m</CLICKHOUSE_C_DRIVER_MEMORY>
           <CLICKHOUSE_C_DRIVER_CPUS>1.0</CLICKHOUSE_C_DRIVER_CPUS>
           <CLICKHOUSE_C_DRIVER_GVISOR_BINARY>runsc</CLICKHOUSE_C_DRIVER_GVISOR_BINARY>
       </env>
   </driver>
</clickhouse>
```

引用的 [gvisor_c_create.sh](https://github.com/ClickHouse/ClickHouse/blob/1f3d1e875c192e0f2afc0287e963dc26e97a65bc/programs/server/user_defined_executable_function_drivers/gvisor_c_create.sh) 和 [gvisor_c_drop.sh](https://github.com/ClickHouse/ClickHouse/blob/1f3d1e875c192e0f2afc0287e963dc26e97a65bc/programs/server/user_defined_executable_function_drivers/gvisor_c_drop.sh) 脚本随 PR 一起提供，属于概念验证 driver 的一部分。它们实现了配置里引用的创建与清理步骤。

因为 `ENGINE = GVisorC()` 选中了这个 C 专用 driver，`AS` 子句可以直接包含完整的 C 函数体：

```sql
CREATE FUNCTION add
ARGUMENTS (x UInt8, y UInt8)
RETURNS Int64
ENGINE = GVisorC()
AS 'return (int64_t) x + (int64_t) y;';

SELECT add(40, 2);
```

```text
42
```

完整的创建流程是这样的：

1. `ENGINE = GVisorC()` 选中配置名为 `GVisorC` 的 driver。
2. ClickHouse 调用它的 `create_command`，把函数名、返回类型、参数签名以及声明过的引擎参数传过去。函数体通过标准输入发送，同时带上配置好的环境变量。
3. `GVisorC` driver 生成外围的可执行 UDF 代码，编译它，返回标准的可执行 UDF 配置。
4. ClickHouse 通过已有的可执行 UDF 机制存储并加载该配置。
5. 原始定义以 `ATTACH FUNCTION` 语句的形式持久化，因此函数能挺过服务器重启。
6. `DROP FUNCTION` 调用可选的 `drop_command`，删除生成的配置与工作文件。

`GVisorC` 这个例子编译 C 函数体，并在 [gVisor](https://gvisor.dev/) 沙箱里运行生成的可执行文件。PR 里还有 `DockerC` 和 `UnsafeC` 示例，但 driver 机制本身与语言、工具链无关：部署方可以为 Python、Rust、C 或其他环境定义 driver。

这就是为什么这些组件叫 **driver**：它们把一段紧凑的、语言相关的函数定义翻译成 ClickHouse 已经知道如何运行的可执行文件与配置。driver 正是 ClickHouse 让可执行 UDF 直接对用户可用的方式。

注意，随附的 C driver 是概念验证，不随 ClickHouse 软件包安装。参见[实现 PR](https://github.com/ClickHouse/ClickHouse/pull/105131) 和完整的 [GVisorC driver 配置](https://github.com/ClickHouse/ClickHouse/blob/1f3d1e875c192e0f2afc0287e963dc26e97a65bc/programs/server/user_defined_executable_function_drivers_config.d/gvisor_c_driver.xml)。

## 内建 Web UI 长成真正的 SQL 工作台

### 由 Alexey Milovidov 贡献

ClickHouse 26.7 给它的开源内嵌 Web UI（[/play 端点](https://clickhouse.com/docs/concepts/features/interfaces/http#web-ui)）带来了一次大升级。它最初只是一个方便的浏览器查询控制台，现在感觉像一个完整的 SQL 工作台：

* 在标签页里同时处理多条查询。标题、参数和小的结果快照在刷新后保留，状态集成进浏览器历史和 URL。
* 从改进后的数据库面板浏览库、表和列，包括数据类型、压缩与未压缩大小以及压缩比。
* 借助 schema 感知的自动补全、键盘导航、匹配标识符与括号高亮、行内语法错误和改进的缩进，更快地写查询。
* 用按列的条形图、热力图或分类着色探索结果，在横向滚动宽表时固定重要列。
* 运行参数化查询，并在查询执行期间观察结果[逐步](https://clickhouse.com/blog/clickhouse-release-25-02#withprogress-formats-for-http-event-streaming)更新。

![新版内嵌 Web UI 的多标签 SQL 工作台](https://clickhouse.com/uploads/Screenshot_2026_08_05_at_16_52_48_e611d55354.png)

这些特性列出来很长，但结果更适合直接看演示。界面快、精致，用起来确实舒服。自己看吧——下面的视频直接跳到 Alexey 的演示：

> Web UI 演示视频：[YouTube（从 39:55 开始）](https://www.youtube.com/watch?v=mKBNLaFOVDA&t=2395s)

## 即时、与版本匹配的参考文档

### 由 Alexey Milovidov 贡献

内嵌 Web UI 现在有了天然的伙伴：每个 ClickHouse 服务器都在 `/docs` 暴露可搜索的参考文档。

![服务器内建的 /docs 参考文档页](https://clickhouse.com/uploads/Screenshot_2026_08_05_at_16_52_31_aa5bd01bf1.png)

这个页面会搜索 `system.documentation`，覆盖函数、设置、表引擎、数据类型、格式等，然后渲染出完整的参考页面，带语法高亮、数学公式和交叉链接。因为一切都来自服务器自身，它无需联网即可工作，并且始终与你正在运行的 ClickHouse 版本匹配。

在底层，搜索就是对一张 ClickHouse 系统表的查询，所以结果瞬间出现。

看它跑起来——下面的视频直接从 Alexey 的演示开始：

> `/docs` 演示视频：[YouTube（从 36:33 开始）](https://www.youtube.com/watch?v=mKBNLaFOVDA&t=2193s)

最后我们用另外两种「快」收尾：更快的正则表达式处理，以及在 macOS 上明显更快的 ClickHouse。

## 正则表达式编译成本地机器码

### 由 Alexey Milovidov 贡献

ClickHouse 用它所能找到的最快的库。对于正则表达式，起点是 Russ Cox 创建的 [RE2](https://github.com/google/re2)。ClickHouse 还使用 [Vectorscan](https://github.com/VectorCamp/vectorscan)，它用 SIMD 加速适合的模式。

但连这都还不够快。

在 26.7 中，ClickHouse 增加了自己的 JIT 编译正则引擎。对于受支持的模式，它用 LLVM 在运行期把正则表达式编译成为执行该查询的 CPU 优化的本地机器码：

```sql
SELECT count()
FROM logs
WHERE match(line, '^[a-z]+[0-9]+@example[0-9]+\\.com$');
```

新引擎加速 `match`、`extract`、`extractAll`、`replaceRegexpOne`、`replaceRegexpAll` 和 `LIKE`。它通过 `compile_regular_expressions` 默认开启；不受支持的模式会透明地回落到替代库。

没有需要重写或配置的东西：升级到 26.7，已有的正则查询在可能时自动走更快的路径。

在一个对 2,000 万个字符串跑 `match()` 的测试中，执行时间从 **2.7 秒降到 1.1 秒——约 2.5 倍**。

## ClickHouse 在 macOS 上更快了

### 由 Alexey Milovidov 和 Raúl Marín 贡献

ClickHouse 26.7 也补上了 macOS 上的若干性能与功能缺口：

* `jemalloc` 现在在后台线程里回收脏页，而不是急于回收，与它在 Linux 上的行为一致。递归 CTE 这类分配密集的负载运行速度约**快 2 倍**。

* 按 CPU 的 `jemalloc` arena 与分配分析现在已启用。

* 从远程副本的异步读取现在可以通过一层基于 `kqueue` 的 `epoll` 兼容层工作，让分布式查询能并发读取各分片而不是串行。

* SSD 缓存字典和 `FileLog` 引擎现在可在 macOS 上工作。

* `STREAM` 查询现在受支持。

对在 Apple 硬件上本地运行 ClickHouse 的开发者来说，26.7 既更快也更完整。

## 总结

- **Top-N 聚合的收益来自「少读」而非「算得快」**：`optimize_aggregation_in_order` + `optimize_aggregation_in_order_limit` 只对「分组键是排序键前缀」的表生效，313 倍的提速是在这个前提下测出来的；不满足前提时该优化不会触发，调参也不会有效果。
- **JOIN 侧三项改进可以叠加**：运行期过滤键剪 granule（少读 probe 侧）、8 字节行引用（缩小 build 侧 hash 表）、`dpsub`（更优的连接顺序）分别作用在不同层次，官方基准里三项全开拿到 6.2 倍与 8.8 倍内存下降。
- **QBit 的三个旋钮是正交的**：位精度（`L2DistanceTransposed` 的最后一个参数 / `cosineDistanceTransposedQuantized`）、维度数（stride）、量化方式（`Int8` 或 codec 里的 `rabitq`/`turboquant`/`pq`）可以分别调，代价与召回要按数据集实测，官方给出的 99–99.5% 召回是 8-bit 全精度的结果。
- **量化 codec 的两阶段检索不需要向量索引**：第一阶段扫量化副本筛候选、第二阶段只对候选读全精度，I/O 最多省 8 倍；但它不改变「每个向量都被检查」的事实，收益上限由候选集大小决定。
- **两个实验特性记得开开关**：短语搜索需要 `allow_experimental_text_index_phrase_search`，可执行 UDF 的 driver 不随软件包安装，需要自己部署 `create_command`/`drop_command` 脚本。
- **`EXPLAIN ANALYZE` 的真正价值是并行度**：它把每个阶段实际用到的线程数与该阶段可用的最大值并列显示，`11.59/12` 与 `2.24/12` 这种对比比单纯看耗时更容易定位瓶颈。
