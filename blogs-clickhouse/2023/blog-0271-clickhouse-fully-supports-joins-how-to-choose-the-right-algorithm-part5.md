# 如何选择正确的 join 算法

> 原文标题：Choosing the Right Join Algorithm
> 原文链接：https://clickhouse.com/blog/clickhouse-fully-supports-joins-how-to-choose-the-right-algorithm-part5
> 发布日期：2023-06-27
> 原文作者：Tom Schreiber

---

## 核心要点

- **默认行为**：ClickHouse 根据 join 类型、严格度与被连接表的引擎，在 `direct` 与 `hash` 之间自动选择；把 `join_algorithm` 设为 `auto` 时先试 hash，一旦碰到 `max_bytes_in_join` 限制就在途切换到 `partial_merge`。
- **Direct join 在右表可预载为字典、且 `LEFT ANY JOIN` 语义够用时压倒性最快**：`flat` 字典布局下比 `hash` 快约 **25 倍**（imdb_large）、约 **32 倍**（imdb_xlarge，1 亿行左侧只花约 1 秒）。
- **物理行序是否匹配 join key 排序序，是最大的分水岭**：匹配时 `full_sorting_merge` 能跳过排序阶段，内存最低且速度可与哈希类算法持平甚至更快。
- **右表装不进内存时没有唯一答案**：`full_sorting_merge`、`partial_merge`、`grace_hash` 三者都需要落盘，谁最快取决于数据量、列类型与 join key 取值分布，必须用真实数据量做基准测试；其中 `grace_hash` 最灵活，靠 `grace_hash_join_initial_buckets` 在内存与速度之间连续换档。
- **imdb_xlarge 上 `hash` 反而变慢**：因为大右表的哈希表填充是单线程的，`full_sorting_merge` 的三次运行（②③④）都比 `hash`（⑤）快且峰值内存更低。
- **测试环境**：ClickHouse **23.5.1**，ClickHouse Cloud 单节点 **30 核 / 120 GB** 内存，`max_threads` 取默认值 30。

## 导读

这是 join 系列的收官篇，回答一个非常实际的问题：手上这条 join，到底该设哪个 `join_algorithm`。作者没有给一句「用 X 就好」的结论，而是把选择拆成三个正交因素——执行速度、内存占用、join 类型支持——并为前两者各画了一棵决策树。判断顺序是固定的：右表能否预载成低延迟 KV（字典）并接受 `LEFT ANY JOIN` 语义？表在磁盘上的物理行序是否恰好等于 join key 的排序序？右表能否装进内存？这三个问题把 6 种算法切成互不重叠的候选集。随后作者用 `imdb_large`（1 亿行）与 `imdb_xlarge`（11 亿行）两套数据、10 次查询运行的实测曲线，说明为什么同一个算法在小数据上最优、在更大数据上却输给排序类算法。读完你能为自己的表选出一个起点，并知道该往哪个方向调。

---

## 本文是系列文章的一部分

- [Join Types supported in ClickHouse](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1)
- [ClickHouse Joins Under the Hood - Hash Join, Parallel Hash Join, Grace Hash Join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2)
- [ClickHouse Joins Under the Hood - Full Sorting Merge Join, Partial Merge Join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-full-sort-partial-merge-part3)
- [ClickHouse Joins Under the Hood - Direct Join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-direct-join-part4)

![header.png](https://clickhouse.com/uploads/header_051b18afd6.png)

前三篇里我们深入剖析了为 ClickHouse 开发的 6 种不同 join 算法。在这最后一篇里，我们会汇总并直接比较所有 ClickHouse join 算法的执行时间与内存占用。在此基础上，我们给出决策树以及一张 join 类型支持总览，你可以用它们来判断哪种 join 算法最适合你的具体场景。

## ClickHouse join 算法总览

到目前为止，为 ClickHouse 开发了以下 6 种 join 算法：

- [Direct join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-direct-join-part4#direct-join)
- [Hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2#hash-join)
- [Parallel hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2#parallel-hash-join)
- [Grace hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#grace-hash-join)
- [Full sorting merge join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part3#full-sorting-merge-join)
- [Partial merge join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part3#partial-merge-join)

这些算法决定了一条 join 查询如何被规划与执行。**默认情况**下（见[设置说明](https://clickhouse.com/docs/en/operations/settings/settings#settings-join_algorithm)），ClickHouse 会根据所用的 [join 类型](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1#join-types-supported-in-clickhouse)、[严格度](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1#join-types-supported-in-clickhouse)以及被连接表的[引擎](https://clickhouse.com/docs/en/engines/table-engines)，使用 direct 或 hash 算法。另一种做法是把 ClickHouse 配置成在运行时[自适应](https://clickhouse.com/docs/en/about-us/distinctive-features#adaptive-join-algorithm)地选择并动态切换 join 算法，取决于资源的可用性与占用：当 [join_algorithm](https://clickhouse.com/docs/en/operations/settings/settings#settings-join_algorithm) 设为 `auto` 时，ClickHouse 先试 hash join 算法；如果违反该算法的[内存上限](https://clickhouse.com/docs/en/operations/settings/query-complexity#settings-max_bytes_in_join)，就当场切换到 partial merge join。你可以通过 [trace 日志](https://clickhouse.com/docs/knowledgebase/send_logs_level)观察到最终选中了哪个算法。ClickHouse 也允许用户自己[指定](https://clickhouse.com/docs/en/operations/settings/settings#settings-join_algorithm)想要的 join 算法。下图按相对内存消耗与执行时间给出了 ClickHouse join 算法的总览：

![algorithms.png](https://clickhouse.com/uploads/algorithms_caf4c65123.png)

[Direct join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-direct-join-part4#direct-join) 是 ClickHouse 最快的 join 算法，适用于右侧表底层[存储](https://clickhouse.com/docs/en/engines/table-engines)支持低延迟[键值](https://en.wikipedia.org/wiki/Key%E2%80%93value_database)请求、并且 `LEFT ANY JOIN` 语义足够的场合。尤其在右侧表很大时，direct join 在[执行时间上](#comparisons)以显著优势击败所有其他 ClickHouse join 算法。

有三种 ClickHouse join 算法基于内存[哈希表](https://clickhouse.com/blog/hash-tables-in-clickhouse-and-zero-cost-abstractions)：

- [Hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2#hash-join) 快但受内存限制，是最通用的 join 算法，支持所有 [join 类型](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1#join-types-supported-in-clickhouse)与[严格度设置](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1#join-types-supported-in-clickhouse)。该算法会被高内存占用拖累。此外，从 join 的右侧表构建内存哈希表的过程是[单线程](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#query-pipeline-1)的，如果右侧表非常大，就会成为 join 执行时间的瓶颈。
- [Parallel hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2#parallel-hash-join) 通过[并发构建](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#description-1)多个哈希表，在右侧表很大时可以更快，但需要更多内存。
- [Grace hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#grace-hash-join) 是非内存受限的版本，会把数据临时溢写到磁盘，且**不需要对数据做任何排序**。这绕开了其他同样溢写磁盘、但要求先对数据排序的非内存受限 ClickHouse join 算法的一些性能挑战。

ClickHouse 还提供两种基于[外部排序](https://en.wikipedia.org/wiki/External_sorting)的非内存受限 join 算法：

- [Full sorting merge join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part3#full-sorting-merge-join) 基于内存排序或外部排序，可以利用被连接表的[物理行序](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#data-is-stored-on-disk-ordered-by-primary-key-columns)来[跳过](https://clickhouse.com/blog/clickhouse-fully-supports-joins-full-sort-partial-merge-part3#utilizing-physical-row-order)排序阶段。在这种情形下，join 性能可以与上图中某些哈希 join 算法竞争，同时通常需要显著更少的主存。
- [Partial merge join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part3#partial-merge-join) 为「大表 join 时最小化内存占用」而优化，总是先通过外部排序把右表**完整**排序。左表也总是被排序，但只是[按 block](https://clickhouse.com/docs/en/operations/settings/settings#setting-max_block_size) 在内存中排序。如果左表的物理行序与 join key 的排序序一致，join 匹配过程会更高效。

## 选择正确的 join 算法

join 算法的选择主要取决于三个因素：

- 性能
- 内存
- join 类型支持

下面三节就这三个因素给出指引。

{{< figure src="/images/posts/clickhouse/blog-0271-clickhouse-fully-supports-joins-how-to-choose-the-right-algorithm-part5/01-decision.svg" caption="选算法的判断顺序：先问右表能否变成字典（direct）、再问物理行序是否已按 join key 排好（full_sorting_merge）、再问右表装不装得进内存（hash / parallel_hash），都不满足才落到三种落盘算法。" >}}


### 性能

除了上面那张总览图，当主要标准是「让 join 尽可能快」时，可以用下面这棵决策树来选择正确的 join 算法：

![choosing_join_1.png](https://clickhouse.com/uploads/choosing_join_1_49e51159c2.png)

① 如果右侧表的数据可以预载进一个内存中的低延迟键值结构（例如[字典](https://clickhouse.com/docs/en/sql-reference/dictionaries)），并且 join key 与底层键值存储的 key 属性一致，并且 `LEFT ANY JOIN` 语义足够——那么 **direct join** 适用，它提供最快的路径。

② 如果你的表[物理行序](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#data-is-stored-on-disk-ordered-by-primary-key-columns)与 join key 的排序序一致，那么要看情况。这种情况下 **full sorting merge join** 会[跳过](https://clickhouse.com/blog/clickhouse-fully-supports-joins-full-sort-partial-merge-part3#utilizing-physical-row-order)排序阶段，从而显著降低内存占用；并且取决于数据量与 join key 取值分布，执行时间可能比某些哈希 join 算法[更快](#imdb-x-large-join-runs)。不过，如果 ③ 右表能装进内存，哪怕把 **parallel hash join** 额外的内存[开销](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#summary)也算上，那么这个算法或 **hash join** 可能更快。这取决于 join key 列的数据量、数据类型与取值分布。

④ 如果右表装不进内存，那又要看情况。ClickHouse 提供三种非内存受限的 join 算法，三者都会把数据临时溢写到磁盘。**full sorting merge join** 与 **partial merge join** 要求先对数据排序，而 **grace hash join** 则是从数据构建哈希表。根据数据量、join key 列的数据类型与取值分布，会出现「从数据构建哈希表比排序数据更快」的场景，反过来也一样。

> 💡 **译注**：为什么「物理行序是否匹配 join key 排序序」会有这么大的决定性？因为 MergeTree 表在磁盘上是**按主键排序落盘**的，所以「行序匹配」等价于说「这张表已经排好序了」。排序类算法（full sorting merge）最贵的一步就是排序，一旦这步免费，它剩下的只是顺序流式归并——几乎不占内存。反过来，若行序不匹配，就得先把整张表外部排序一遍，代价立刻反超哈希表。所以决策树里这一问排在「内存够不够」之前：它问的不是算法偏好，而是「数据已经替你做完多少工作了」。

Partial merge join 为「大表 join 时最小化内存占用」而优化，牺牲的是 join 速度——它相当慢，尤其当左表的物理行序与 join key 排序序不一致时。

Grace hash join 是三种非内存受限算法中最灵活的，通过 [`grace_hash_join_initial_buckets`](https://github.com/ClickHouse/ClickHouse/blob/23.5/src/Core/Settings.h#L759) 设置，它能很好地控制内存占用与 join 速度之间的权衡。当 [bucket](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#description-2) 数量被选成使两种算法的内存占用大致对齐时，grace hash 可能[更快](#imdb-large-join-runs)也可能[更慢](#imdb-x-large-join-runs)。而当 grace hash join 的内存占用被配置成与 `full sorting merge` 大致对齐时，在我们的[测试运行](#comparisons)里 full sorting merge 总是更快。

三种非内存受限算法里哪个最快，取决于数据量、join key 列的数据类型与取值分布。最好的做法永远是用真实数据量、真实数据跑一些基准测试，来确定哪个算法最快。

### 内存

如果你要优化的目标是最低内存占用而不是最快执行时间，那么改用下面这棵决策树：

![choosing_join_2.png](https://clickhouse.com/uploads/choosing_join_2_727dfc9731.png)

① 如果你的表物理行序与 join key 排序序一致，那么 **full sorting merge join** 的内存占用[已经是](#comparisons)能到的最低水平。额外的好处是 join 速度不错，因为排序阶段被[禁用](https://clickhouse.com/blog/clickhouse-fully-supports-joins-full-sort-partial-merge-part3#utilizing-physical-row-order)了。

② **grace hash join** 可以通过[配置](https://github.com/ClickHouse/ClickHouse/blob/23.5/src/Core/Settings.h#L759)大量 [bucket](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#description-2) 调到极低的内存占用，代价是 join 速度。**partial merge join** 有意使用少量的主存。**full sorting merge join** 在启用外部排序时，通常比 partial merge join 使用[更多](#comparisons)内存（假设行序与 key 排序序不一致），换来的是显著[更好](#comparisons)的 join 执行时间。

### join 类型支持

选择正确的 join 算法不只关乎执行速度与内存消耗，还取决于你需要的 [join 类型](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1#join-types-supported-in-clickhouse)是否被该算法支持。为此我们做了这张总览图：

![choosing_join_3.png](https://clickhouse.com/uploads/choosing_join_3_06784eadcc.png)

## 比较 {#comparisons}

下面我们来比较所有 ClickHouse join 算法的执行时间与峰值内存消耗。

### 测试环境

我们使用第二篇[介绍过](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#test-data-and-resources)的那些表。

所有 join 查询运行都使用 `max_threads` 的默认值。执行查询的 [ClickHouse Cloud](https://clickhouse.com/cloud) 节点有 30 个 CPU 核（以及 120 GB 主存），因此 `max_threads` 默认为 30。查询运行使用的 ClickHouse 版本是 **23.5.1**。

### join 查询

我们对同一条 join 查询（较大的表在 join 右侧）使用不同的 join 算法设置来运行：

```sql
SELECT *
FROM actors AS a
JOIN roles AS r ON a.id = r.actor_id
FORMAT `Null`
SETTINGS join_algorithm = ...;
```

### 数据集

#### IMDB Large 表

回顾一下，前几篇里我们用了 [imdb_large](https://gist.github.com/tom-clickhouse/5d391b45a1c19948ed6d43c87cf7e788) 库中的 `actors` 与 `roles` 表。下面的查询列出每张表的行数与未压缩数据量：

```sql
SELECT
    table,
    formatReadableQuantity(sum(rows)) AS rows,
    formatReadableSize(sum(data_uncompressed_bytes)) AS data_uncompressed
FROM system.parts
WHERE (database = 'imdb_large') AND active
GROUP BY table
ORDER BY table ASC;

┌─table──┬─rows───────────┬─data_uncompressed─┐
│ actors │ 1.00 million   │ 21.81 MiB         │
│ roles  │ 100.00 million │ 2.63 GiB          │
└────────┴────────────────┴───────────────────┘
```

#### IMDB X-Large 表

为了进一步比较 join 算法，我们生成了一个更大的 [imdb_xlarge](https://gist.github.com/tom-clickhouse/67945d368093fc468d3d6eb7b6511202) 库：

```sql
SELECT
    table,
    formatReadableQuantity(sum(rows)) AS rows,
    formatReadableSize(sum(data_uncompressed_bytes)) AS data_uncompressed
FROM system.parts
WHERE (database = 'imdb_xlarge') AND active
GROUP BY table
ORDER BY table ASC;

┌─table──┬─rows───────────┬─data_uncompressed─┐
│ actors │ 100.00 million │ 2.13 GiB          │
│ roles  │ 1.00 billion   │ 26.33 GiB         │
└────────┴────────────────┴───────────────────┘
```

下一节我们会用图表展示示例查询在两个库的表上、分别配每种 join 算法的运行结果比较。

### Direct join 有点特殊

注意我们为 direct join 算法单独用了一组图表，因为只有把它与类似的、受内存限制且不做排序的算法（例如 hash 与 parallel hash）相比才有意义。正如[上一篇](https://clickhouse.com/blog/clickhouse-fully-supports-joins-direct-join-part4)所说，右表由字典支撑的 direct join 实际上也是 `LEFT ANY JOIN`：

```sql
SELECT *
FROM actors AS a
LEFT ANY JOIN roles AS r ON a.id = r.actor_id
FORMAT `Null`
SETTINGS join_algorithm = ...;
```

### IMDB Large 的 join 运行

下图汇总了同一条[示例 join 查询](#join-query)在 [imdb_large](#imdb-large-tables) 表上的峰值内存占用与执行时间，条件是：

- 较大的表在 join 右侧
- 不同的 join 算法设置
- 节点有 `30 CPU cores`，`max_threads` 取默认值 30

注意这 10 次查询运行按执行时间排序，最快的运行在图的最左侧：

![imdb_large.png](https://clickhouse.com/uploads/imdb_large_5b5d3f45ee.png)

对我们的示例表来说，最快的 join 算法（见 ① 与 ②）用了最多的内存。显著的例外是 ③ `full sorting merge`：当表在磁盘上的物理行序与 join key 排序序一致、因而排序阶段可以被[跳过](https://clickhouse.com/blog/clickhouse-fully-supports-joins-full-sort-partial-merge-part3#utilizing-physical-row-order)时，full sorting merge 的执行时间就变得能与哈希 join 算法竞争（甚至更好——见下面第二张图），同时所需内存显著更少。这种情况下，因为两张表的数据都是[按 block](https://clickhouse.com/docs/en/operations/settings/settings#setting-max_block_size)、且按顺序[流式](https://clickhouse.com/blog/clickhouse-fully-supports-joins-full-sort-partial-merge-part3#description)通过查询引擎，合并时同时只有少数几个数据 block 在内存里。

④ 对两张被 join 的表都做内存排序时，full sorting merge join 的内存消耗更高。⑤ 改用外部排序（排好序的数据溢写到磁盘而不是内存排序）后，内存消耗下降，代价是执行速度。

`Grace hash` 是三种非内存受限 join 算法之一，它把数据临时溢写到磁盘以减少内存消耗。与另外两种算法——`full sorting merge` 和 `partial merge`——不同的是，grace hash 允许根据配置的 [bucket](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#description-2) 数量来控制内存占用。我们想比较的是：当 grace hash 使用的内存与另外两种非内存受限算法大致相同、或更少时，它的 join 速度如何。为此我们用三种不同的 [bucket 数量](https://github.com/ClickHouse/ClickHouse/blob/23.5/src/Core/Settings.h#L759)运行 grace hash。在 ⑥ 这次用 4 个 bucket 的运行中，我们把 grace hash 的内存占用对齐到 `full sorting merge` 的 ⑤ 那次运行。这种情况下，grace hash 在连接我们这两张示例表时比 full sorting merge 慢。在 ⑦ 这次用 8 个 bucket 的运行中，我们把内存占用大致对齐到 ⑨ 里的 `partial merge` 运行，此时 grace hash 的运行快了两倍。再加一次 ⑧ 用 32 个 bucket 的运行，内存占用降到了 partial merge 各次运行之下，同时仍然更快。

对连接我们的示例表来说，`partial merge` 各次运行（见 ⑨ 与 ⑩）是最慢的。[回想一下](https://clickhouse.com/blog/clickhouse-fully-supports-joins-full-sort-partial-merge-part3#partial-merge-join)：partial merge join 先把右表完整排序，把排好序的 block 连同 min-max 索引文件一起临时写到磁盘；然后把左表的每个 block 与磁盘上右表排好序的 block 排序并比较，同时利用 min-max 索引跳过不匹配的 block。对我们的示例表来说这很省内存，但很慢——尤其 ⑩ 那次运行里左表的物理行序[与](https://pastebin.com/G6XDueBR) join key 排序序不一致。

总体可以看到，在识别 join 匹配之前显式地对表排序，在执行时间上比直接从其中一张表构建哈希表更昂贵。

但要记住，我们的基准测试只覆盖了一个特定的 imdb 数据集。根据数据量、join key 列的数据类型与取值分布，会出现「对数据 block 排序比构建哈希表更快」的场景。举个例子，见下面这张图。

### IMDB X-Large 的 join 运行

下图汇总了被连接的表来自 [imdb_xlarge](#imdb-x-large-tables) 库时的查询运行：

![imdb_xlarge.png](https://clickhouse.com/uploads/imdb_xlarge_f43011336d.png)

与上一张图一样，parallel hash join 那次运行 ① 最快，但也用了最多内存。与上一张图不同的是，连接 `imdb_xlarge` 库里两张更大的表时，full sorting merge 的三次运行 ②、③、④ 都比 `hash` 的那次运行 ⑤ 更快，同时峰值主存更低。如前所述，hash join 从右侧表构建内存哈希表的过程是单线程的，显然在右侧表非常大时会成为瓶颈。

当 ⑥ 那次用 8 个 bucket 的 `grace hash` 运行的内存占用被大致对齐到 ④ 启用外部排序的 full sorting merge 运行时，与上一张图一样，grace hash 在连接我们这两张示例表时比 full sorting merge 慢。在 ⑧ 那次用 64 个 bucket 的运行中，内存占用被大致对齐到 partial merge 各次运行（见 ⑦ 与 ⑨），而这一次与上一张图相反：partial merge join 比 grace hash join 更快。对我们这张有 10 亿行的示例右侧表来说，构建与溢写排好序的 block 并基于 min-max 索引扫描（`partial_merge`）比构建、溢写并扫描 64 个哈希表（`grace_hash` 用 64 个 bucket）更快。partial merge 还受益于这样一个事实：左表按 join key 排序，这使得对这张超大右表的排好序 block 做基于 min-max 索引的扫描非常高效。

然而，在 ⑨ 那次运行中左表的物理行序[与](https://pastebin.com/QF09TGGe) join key 排序序不一致时，右表排好序的 block 的 min-max 索引就帮不上那么多忙了；最坏情况下，实际上会在两张表的 block 之间产生笛卡尔积：对左表的每个 block，都要从磁盘加载右表一大批评好序的 block。结果显然是极高的执行时间，尤其在表非常大时。

### Direct Join 的运行

#### IMDB Large 的 join 运行

下图汇总了同一条示例 `LEFT ANY JOIN` [查询](#direct-join-is-a-bit-special)在 [imdb_large](#imdb-large-tables) 库上的峰值内存占用与执行时间，条件是：

- 较大的表在 join 右侧
- 不同的 join 算法设置
- 节点有 `30 CPU cores`，`max_threads` 取默认值 30

这 4 次查询运行按执行时间排序，最快的运行在图的最左侧：

![direct_imdb_large.png](https://clickhouse.com/uploads/direct_imdb_large_b265315910.png)

`direct` join 快到了极限。① 当右侧表由 `flat` 内存布局的字典支撑时，该算法比 ④ `hash` join 快约 **25 倍**，比 ③ `parallel hash` 快约 **15 倍**，比 ② 用 `hashed` 内存布局字典支撑右侧表的 direct join 快约 **2.5 倍**。无论字典布局是哪种，总体峰值内存消耗都比 hash 算法各次运行低。

#### IMDB X-Large 的 join 运行

下图汇总了被连接的表来自 [imdb_xlarge](#imdb-x-large-tables) 库时 direct join 算法的对比运行：

![direct_imdb_xlarge.png](https://clickhouse.com/uploads/direct_imdb_xlarge_ffa868a1ad.png)

① 右侧表由 `flat` 内存布局字典支撑的 `direct` join 算法，连接左表的 1 亿行只用了约 **1 秒**。这很快！它比 ④ `hash` 算法快约 **32 倍**，比 ③ `parallel hash` 算法快约 **22 倍**，比 ② 用 `hashed` 内存布局字典支撑右侧表的 direct join 快 **4 倍**。与上一张图一样，direct join 各次运行的总体峰值内存消耗都比 hash 算法各次运行低。

至此我们结束了对 ClickHouse join 算法的探索。

在下一个 join 系列里，我们会探索 ClickHouse 中的分布式 join 执行，敬请期待！

---

## 总结

- **选算法的三个正交问题**：右表能否预载为低延迟 KV（字典）且接受 `LEFT ANY JOIN`？物理行序是否等于 join key 排序序？右表装得进内存吗？按这个顺序问下来，候选算法会收敛到一两个，剩下的交给实测。
- **direct join 的收益是数量级的，但有硬前提**：字典 + key 属性一致 + `LEFT ANY JOIN` 语义。`flat` 布局比 `hashed` 布局还快 2.5–4 倍，因为前者是一次数组寻址、后者要走哈希。前提不满足时不要硬套。
- **物理行序匹配时，排序类算法不是「慢」的代名词**：`full_sorting_merge` 跳过排序阶段后，既能拿到最低内存，速度也能与 hash 持平甚至反超，尤其在右表极大时——因为 hash 的建表阶段是单线程的。
- **右表装不进内存时没有普适答案**：`grace_hash` 与 `partial_merge` 谁快取决于数据量、类型分布以及左表是否已按 join key 有序。文中 imdb_large 上 grace hash 更快，imdb_xlarge 上同样是 grace hash 更快但差距缩小，而左表行序不匹配时 partial merge 会急剧劣化。
- **`join_algorithm = 'auto'` 的兜底路径是 hash → partial_merge**：这是一个「先快后稳」的策略，但切换到 partial_merge 之后速度会明显下降，所以生产环境里值得显式指定算法，而不是完全依赖 auto。
- 一句话概括：join 算法没有最优解，只有「在给定数据量、给定行序、给定内存预算下」的最优解——决策树给你起点，基准测试给你结论。
