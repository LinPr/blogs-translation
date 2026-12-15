# ClickHouse 26.1 发布：异步插入去重覆盖物化视图、投影索引新语法、Variant 全函数支持

> 原文标题：ClickHouse Release 26.1
> 原文链接：https://clickhouse.com/blog/clickhouse-release-26-01
> 发布日期：2026-07-30
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 26.1 包含 **25** 个新功能 🧤、**43** 项性能优化 🛷、**176** 个 bug 修复 ⛄。
- **异步插入的去重现在覆盖依赖的增量物化视图**：重试的 INSERT 会在基表和 MV 目标表上**各自独立**被过滤，不再出现「基表干净、MV 里数据翻倍」的问题。
- 投影索引有了**声明式新语法**：`PROJECTION by_time INDEX date TYPE basic` 取代 `PROJECTION by_time (SELECT _part_offset ORDER BY date)`，语义不变但更短。
- `DISTINCT` 在 `LowCardinality` 列上直接操作**字典编码**而非物化完整值，减少 CPU 并改善缓存局部性——继 25.11 并行化 `GROUP BY` 合并之后，同一类优化扩展到第二个算子。
- 新增 **`system.zookeeper_info` 表**、**Keeper 内置 Web UI 与 HTTP API**、`system.parts.files` 列，以及 `mergeTreeAnalyzeIndexes` 表函数——后者能显示查询时索引**实际**裁掉了哪些行区间。
- **Variant 类型在所有函数中都受支持**；`reverseBySeparator` 一步完成按分隔符反转；**文本索引**新增 `sparseGrams` tokenizer（索引体积从 2.00 GiB 涨到 16.19 GiB，换取约 36% 查询提速）；QBit 进入 beta；**官方 Kubernetes Operator 开源**。

## 导读

26.1 的两块内容各自成体系。一块是把 25.11 的异步插入去重补完：此前源表能去重、物化视图写出的转换结果却可能重复，现在去重按表独立进行、端到端一致，重试才真正可以放心。另一块是「用 SQL 观察自己」的继续深化，Keeper 有了系统表、Web UI 和 HTTP API，`system.parts` 能看到每个 part 有多少文件，`mergeTreeAnalyzeIndexes` 则能把「索引到底裁掉了哪些行」摊开给你看。功能侧 Variant 全函数支持、`sparseGrams` tokenizer 和 Kubernetes Operator 开源，分别补齐了类型系统、全文检索和部署方式上的缺口。读完这篇你能知道该先升级哪些能力。

---

又过了一个月，这意味着又到了发布新版本的时候！

ClickHouse 26.1 版本包含 **25** 个新功能 🧤、**43** 项性能优化 🛷、**176** 个 bug 修复 ⛄。

本次发布带来了异步插入与物化视图的去重、投影索引的新语法、所有函数对 Variant 的支持，以及更多内容！

## 新贡献者

特别欢迎 26.1 的所有新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

下面是新贡献者的名字：

*Aleksandr Tolkachev, Alex Soffronow Pagonidis, Alexey Bakharew, Andrew Slabko, Arsen Muk, Binnn-MX, Cole Smith, Daniel Muino, Fabian Ponce, Govind R Nair, Hechem Selmi, JIaQi, Jack Danger, JasonLi-cn, Jeremy Aguilon, Josh Carp, Julio Jordan, Karun, Karun Anantharaman, Kirill Kopnev, LeeChaeRok, MakarDev, Matt Klein, Michael Jarrett, Paresh Joshi, Revertionist, Sam Kaessner, Seva Potapov, Shaurya Mohan, Sümer Cip, Xuewei Wang, Yonatan-Dolan, alsugiliazova, gayanMatch, ggmolly, htuall, ita004, jetsetbrand, lijingxuan92, matanper, mostafa, pranavt84, punithns97, rainac1, speeedmaster, withlin*

提示：如果你好奇我们是怎么生成这份名单的，[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

> 发布视频：[YouTube 回放](https://www.youtube.com/embed/fWuYt4M0xE4)

也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2026-release-26.1/)。

## 异步插入与物化视图的去重

### 由 Sema Checherinda 贡献

ClickHouse 通过在没有全局同步的情况下写出独立 [data part](https://clickhouse.com/docs/parts)、之后再在后台[合并](https://clickhouse.com/docs/concepts/why-clickhouse-is-so-fast#storage-layer-merge-time-computation)它们，从而获得[高插入吞吐](https://clickhouse.com/docs/concepts/why-clickhouse-is-so-fast#storage-layer-concurrent-inserts-are-isolated-from-each-other)。然而创建和合并过多小 part 代价很高，所以**为达到最优性能，插入必须批量化**。

正如[最初介绍异步插入的那篇博客](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#data-needs-to-be-batched-for-optimal-performance)所说：使用 ClickHouse 就像驾驶一辆 F1 赛车 🏎️。动力是有的，但你得挂对挡位才能拿到最高插入速度。

批量化可以由客户端**手动**完成，也可以由 ClickHouse 用**异步插入**自动完成——后者在服务端透明地做批量合并。

### 为什么光有批量还不够

同样如最初介绍异步插入的那篇博客[所述](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#idempotent-inserts)，在真实的数据摄取管道里，光做批量并不够。插入还必须[**幂等**](https://en.wikipedia.org/wiki/Idempotence)。网络故障、超时或节点崩溃会让「这次插入到底有没有落到持久存储」变得不确定，从而迫使客户端重试同一个插入。

### 幂等插入的自动去重

ClickHouse 长期[支持](https://clickhouse.com/docs/guides/developer/deduplicating-inserts-on-retries#enabling-insert-deduplication-on-retries)对使用 *MergeTree 系列引擎的表做**幂等插入的自动去重**。启用后，ClickHouse 为每次插入分配一个去重标识符——它可以由插入数据的哈希推导，也可以由客户端通过插入去重令牌显式提供。这些标识符记录在 [Keeper](https://clickhouse.com/blog/clickhouse-keeper-a-zookeeper-alternative-written-in-cpp) 里，用来在重试时检测并忽略重复插入。这个机制让客户端侧的批量插入可以安全重试，而不必冒数据重复的风险。

### 异步插入的去重

异步插入建立在同一基础之上，但去重发生在**刷盘时**，而不是按客户端请求逐个进行。各个 INSERT 先被收集到内存缓冲区。缓冲区刷盘时，ClickHouse 为批次中包含的**每个源 INSERT 各算一个去重哈希（或令牌）**。

### 依赖物化视图带来的问题（26.1 之前）

然而在 ClickHouse 26.1 之前，当表带依赖的[**增量物化视图**](https://clickhouse.com/docs/materialized-view/incremental-materialized-view)时，这个机制并不能可靠工作。源表能正确地对重试的异步插入去重，但物化视图写出的转换后数据仍可能重复，使得在依赖视图的管道里使用异步插入并不安全。

**本次发布修复了这个问题。** 现在去重对异步插入**及其依赖的物化视图**端到端生效。重试在所有涉及的表上被一致处理，即使在复杂的摄取管道里，异步插入也可以安全重试而不产生重复数据。

为了讲具体，下面的例子展示了在存在依赖物化视图的情况下，异步插入和重试如何端到端去重。

### 例子：带物化视图的去重异步插入

我们先从一个存放原始值的简单基表开始：

```sql
CREATE TABLE events
(
    value UInt64
)
ENGINE = MergeTree
ORDER BY value;
```

物化视图的目标表存放所有插入基表的原始值之和：

```sql
CREATE TABLE events_mv_target
(
    sum UInt64
)
ENGINE = SummingMergeTree
ORDER BY tuple();
```

物化视图响应所有插入基表的操作，把新插入值之和写入目标表。由于目标表使用 `SummingMergeTree` 引擎，物化视图写出的部分聚合会通过[后台 data part 合并](https://clickhouse.com/docs/merges#what-are-part-merges-in-clickhouse)被增量合并：

```sql
CREATE MATERIALIZED VIEW events_mv
TO events_mv_target
AS
SELECT
    sum(value) AS sum
FROM events;
```

有了这套 schema，下面的图示展示了异步 INSERT 如何被缓冲、去重，并同时写入基表和物化视图目标表。首先是初始批次，然后是重试。

### 图 1：带依赖物化视图的首次异步插入

![image1.png](https://clickhouse.com/uploads/image1_016bbc96cf.png)

① 三个独立的 INSERT 被缓冲，② 作为单个批次一起刷盘。刷盘期间，被缓冲的插入被拼接成一个（或多个）内存 [block](https://clickhouse.com/docs/development/architecture#block)，大小受 [max_insert_block_size](https://clickhouse.com/docs/operations/settings/settings#max_insert_block_size) 限制。ClickHouse 为每个源 INSERT 计算一个去重哈希，并在插入处理过程中随数据一起携带这些哈希。

得到的内存 block 首先交给 ③ 基表处理，其中每个去重哈希都会独立地与 Keeper 中基表的去重状态比对。任何重复的 mini-block 都会被过滤掉，之后剩余数据按主键排序，并以压缩形式写成新的基表 [data part](https://clickhouse.com/docs/parts)。

同一个内存 block 和去重哈希也被交给 ④ 物化视图处理。去重针对物化视图目标表独立进行，之后数据用视图的 `SELECT` 查询做转换，并以压缩形式写成物化视图目标表中的一个 data part。

### 图 2：带依赖物化视图的重试

![image3.png](https://clickhouse.com/uploads/image3_68db2d67e5.png)

① 第二批异步 INSERT 被缓冲，其中包含一次重试的 INSERT 和一次新的 INSERT。② 缓冲区刷盘时，ClickHouse 为两者都计算去重哈希，并检测到那个重试的 INSERT 已被处理过。

在 ③ 基表处理期间，重试 INSERT 对应的 mini-block 用 Keeper 中存储的去重状态被过滤掉。只有新数据被排序并写成新的基表 data part。

同样的过滤也在 ④ 物化视图处理期间独立发生。重试的 mini-block 在**应用物化视图转换之前**就被丢弃，从而确保只有新数据参与聚合结果。

图中展示**后台合并**只是为了完整性；它们与异步插入和去重无关，是 [MergeTree 正常运转](https://clickhouse.com/docs/merges)的一部分。

**关键结论**：在 ClickHouse 中去重的范围是**按表**的。基表和物化视图各自独立追踪重复。因此重试在所有涉及的表上被一致过滤，物化视图绝不会因为基表先看到过对应数据就跳过或重复数据。

> 💡 **译注**：为什么要「每表独立」而不是「基表去重一次、MV 跟随」？因为 MV 的目标表可能是 `SummingMergeTree`、`AggregatingMergeTree` 这类会累积数据的引擎，同一份输入如果在 MV 侧被重复应用一次，聚合值就永久错了且无法事后修正；而反向依赖（MV 已写、基表未写）同理。所以两边的去重状态必须各自持久化在 Keeper 里，好在同一次刷盘中共用同一批哈希计算，代价只是多一次状态查询。真正需要注意的是：去重只覆盖异步插入的**重试**，如果同一份数据被当作两次不同的插入提交（哈希不同），仍然会写入两次。

## 投影索引的新语法

### 由 Amos Bird 贡献

在 ClickHouse 25.6 和 25.11 中，我们让[投影表现得像真正的二级索引](https://clickhouse.com/blog/projections-secondary-indices)。投影不必存储完整数据副本，而可以只存排序键加一个指回基表的 `_part_offset` 指针，大幅降低存储开销。

在下面的 schema 中，我们用这项技术创建 `by_time` 和 `by_town` 两个投影：

```sql
CREATE OR REPLACE TABLE uk.uk_price_paid_with_proj
(
    price UInt32,
    ...
    PROJECTION by_time (
        SELECT _part_offset ORDER BY date
    ),
    PROJECTION by_town (
        SELECT _part_offset ORDER BY town
    )
)
ENGINE = MergeTree
ORDER BY (postcode1, postcode2, addr1, addr2);
```

在 ClickHouse 26.1 中，我们有了索引投影的新语法。可以改写成这样来定义 `by_time` 和 `by_town` 投影：

```sql
CREATE OR REPLACE TABLE uk.uk_price_paid_with_proj
(
    price UInt32,
    ...
    PROJECTION by_time INDEX date TYPE basic,
    PROJECTION by_town INDEX town TYPE basic
)
ENGINE = MergeTree
ORDER BY (postcode1, postcode2, addr1, addr2);
```

## LowCardinality 列上更快的 DISTINCT

### 由 Nihal Z. Miaji 贡献

ClickHouse 早已把 [LowCardinality 列](https://clickhouse.com/docs/sql-reference/data-types/lowcardinality)当作一等优化目标。在最近一次发布中，我们通过并行化聚合合并阶段，显著[提升了](https://clickhouse.com/blog/clickhouse-release-25-11#parallel-merge-for-small-group-by) `LowCardinality` 键上 **GROUP BY** 的性能，消除了小型固定键聚合长期存在的瓶颈。*（做出那项优化的工程师也[写文章](https://clickhouse.com/blog/parallelizing-fixed-hashmap-aggregation-merge-in-clickhouse)记录了他的历程。）*

在 ClickHouse 26.1 中，**DISTINCT** 加入 `GROUP BY` 的行列，成为又一个受益于专用 `LowCardinality` 优化的算子。

这项优化最初是作为一份圣诞工程礼物引入的，[配套文章里有更详细的说明](https://clickhouse.com/blog/christmas-gifts-2025#optimize-distinct-transform-for-lowcardinality-columns)。

概括地说：当 `DISTINCT` 查询作用在 `LowCardinality` 列上时，ClickHouse 现在可以直接在该列的字典表示上操作，而不必物化完整值，从而避免不必要的工作。这减少了 CPU 开销、改善了缓存局部性，并显著加快去重值很少的列上的 `DISTINCT` 查询。

两项优化合起来，让 `GROUP BY` 和 `DISTINCT` 在 `LowCardinality` 数据上都快得多——而这正是状态码、类别、地区或枚举这类维度列的分析负载中极常见的模式。

## MergeTree 表与 Keeper 的内省与诊断

ClickHouse 在设计上就深度可观测，用 [SQL 来观察](https://clickhouse.com/blog/the-state-of-sql-based-observability)自身。从[系统表](https://clickhouse.com/blog/clickhouse-debugging-issues-with-system-tables)和日志到专门的内省函数，查询、合并、part、复制、协调等内部行为都可以直接用跑在 ClickHouse 上的 SQL 检查。

ClickHouse 26.1 延续这个思路增加了若干新工具。本次发布引入新的系统表、扩展现有系统表，并新增一个表函数，以提升对 **MergeTree 内部结构**和 **Keeper 状态**的可见性。这些特性让排查性能问题、推断索引使用情况、以及大规模可靠运维 ClickHouse 都更容易。

### 新系统表 zookeeper_info，由 Smita Kulkarni 贡献

新的系统表 [zookeeper_info](https://clickhouse.com/docs/operations/system-tables/zookeeper_info) 让你可以内省 [Keeper](https://clickhouse.com/blog/clickhouse-keeper-a-zookeeper-alternative-written-in-cpp) 集群，提供集群规模、延迟、领导状态、数据量等信息。

```sql
SELECT *
FROM system.zookeeper_info;
```

```shell
Row 1:
──────
zookeeper_cluster_name:   zookeeper
host:                     localhost
port:                     9181
index:                    0
is_connected:             1
is_readonly:              0
version:                  v26.2.1.90-testing-a44e1...
avg_latency:              1
max_latency:              100
min_latency:              0
packets_received:         4598
packets_sent:             4738
```

### Keeper 的 Web UI 与 HTTP 接口，由 Alexander Tolkachev 和 Artem Brustovetskii 贡献

除了新的系统表（见上一节），ClickHouse 26.1 还为 Keeper 引入了[内置 Web 面板](https://clickhouse.com/docs/operations/utilities/clickhouse-keeper-http-api)，用于监控、健康检查和存储管理。该面板让你可以浏览 Keeper 中存储的数据、查看节点内容，甚至直接在 UI 里编辑节点内容。

你可以在发布网络研讨会里[看 Alexey 演示这个面板](https://www.youtube.com/live/fWuYt4M0xE4?si=bF5b-BvaJPphhrEZ&t=1629)。

除面板之外，现在还提供了[API](https://clickhouse.com/docs/operations/utilities/clickhouse-keeper-http-api)，让运维人员通过浏览器或 HTTP 客户端查看集群状态、执行命令、管理 Keeper 存储。

系统表、Web UI 和 HTTP API 三者合起来，提供了检查与操作 Keeper 的多种方式，取决于你偏好 SQL、浏览器界面还是程序化访问。

### system.parts 中的文件信息，由 Gayan Match 贡献

ClickHouse 把数据存成不可变的 [part](https://clickhouse.com/docs/parts)：磁盘上的目录，内含压缩的列文件、索引和元数据。

系统表 [system.parts](https://clickhouse.com/docs/operations/system-tables/parts) 让你可以内省当前存在的所有 part。在 ClickHouse 26.1 中它新增了 `files` 列，从而可以查看每个 part 由多少个文件组成——这是理解磁盘布局、schema 复杂度以及插入、查询、合并行为的有用信号。

```sql
SELECT name, rows, marks, bytes, files
FROM system.parts
WHERE database = 'default' AND table = 'github_events';
```

```shell
┌─name─────────────┬───────rows─┬─marks──┬──────────bytes─┬─files─┐
│ all_0_0_0_288     │ 4430017383 │ 576807 │ 332974330897   │   145 │
│ all_1_1_0_288     │     853559 │    108 │     77871986   │   196 │
│ all_2_2_0_288     │   22523075 │   2783 │   1618742341   │   196 │
│ all_3_3_0_288     │     855252 │    107 │     42151604   │   202 │
│ all_4_4_0_288     │  612539497 │  75810 │  45082755883   │   188 │
│ all_5_5_0_288     │ 1082739624 │ 138264 │ 123406140554   │   145 │
│ all_6_6_0_288     │ 1546160205 │ 191296 │ 101227190998   │   198 │
│ all_7_2820_6_288  │ 2225987644 │ 278473 │ 157837202094   │   192 │
└───────────────────┴────────────┴────────┴────────────────┴───────┘
```

### mergeTreeAnalyzeIndexes 表函数，由 Azat Khuzhin 贡献

现有的 [mergeTreeIndex](https://clickhouse.com/docs/sql-reference/table-functions/mergeTreeIndex) 表函数可以用来内省 MergeTree 表的[主索引](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes#the-primary-index-has-one-entry-per-granule)与 [marks](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes#mark-files-are-used-for-locating-granules) 文件内容。换句话说，看**磁盘上这些文件里到底有什么**。

在 ClickHouse 26.1 中，我们引入一个互补的表函数 `mergeTreeAnalyzeIndexes`，用来展示**这些索引在查询时实际是怎么被应用的**。给定一个查询，它返回每个 data part 中，在应用主索引和数据跳过索引之后会被扫描的确切行区间。

这让「ClickHouse 在查询执行期间如何裁剪数据」变得可见：触碰了哪些 part、哪些区间通过了索引过滤、最终读了什么——这是理解和调试索引有效性的强有力工具。

```sql
SELECT *
FROM mergeTreeAnalyzeIndexes(
    default, github_events, repo_name = 'ClickHouse/ClickHouse'
);
```

```shell
SELECT * FROM mergeTreeAnalyzeIndexes(
    default, github_events, repo_name = 'ClickHouse/ClickHouse')
```

**表（ASCII）：**

```text
┌─part_name──────────┬─ranges──────────────────────────────────────────────────┐
│ all_0_0_0_288      │ [(101,102),(2149,2150),(6938,6940),(81644,...           │
│ all_1_1_0_288      │ [(0,1),(10,11),(12,15),(18,19),(20,22),(27...           │
│ all_2_2_0_288      │ [(0,1),(8,9),(32,33),(295,296),(300,301),(...           │
│ all_3_3_0_288      │ [(0,2),(9,13),(15,18),(21,22),(26,27),(98,...           │
│ all_4_4_0_288      │ [(21,22),(309,310),(1041,1043),(10038,1003...           │
│ all_5_5_0_288      │ [(55,56),(854,855),(2423,2424),(22336,2233...           │
│ all_6_6_0_288      │ [(64,65),(893,894),(2721,2723),(24902,2490...           │
│ all_7_2820_6_288   │ [(12,13),(207,208),(2688,2691),(32469,3247...           │
└────────────────────┴─────────────────────────────────────────────────────────┘
```

> 💡 **译注**：`mergeTreeIndex` 看的是「索引里存了什么」，`mergeTreeAnalyzeIndexes` 看的是「这些索引对这条查询到底裁掉了什么」——后者才是排查「为什么没走索引」时真正想要的答案。上面输出里 ranges 是碎片化的短区间（`(101,102)`、`(2149,2150)`……），说明过滤条件的选择性很高但分布散：granule 级裁剪只能跳到这些小区间，读放大主要来自相邻 granule 之间的空洞，而不是索引失效。

## reverseBySeparator

### 由 Xuewei Wang 贡献

ClickHouse 26.1 还引入了 `reverseBySeparator` 函数。它在不转换成数组的前提下反转一个带分隔符的集合。

例如：

```sql
SELECT reverseBySeparator('benchmark.clickhouse.com', '.') AS x
```

```shell
┌─x────────────────────────┐
│ com.clickhouse.benchmark │
└──────────────────────────┘
```

以前我们可能得用 `arrayStringConcat`、`reverse` 和 `splitByChar` 这几个函数来实现同样效果：

```sql
SELECT arrayStringConcat(
  reverse(
    splitByChar('.','benchmark.clickhouse.com')
  ),
  '.'
) AS x;
```

## 所有函数都支持 Variant

### 由 Bharat Nallan 贡献

[在 ClickHouse 24.1 引入](https://clickhouse.com/blog/clickhouse-release-24-01#variant-type)的 Variant 类型，现在在所有函数中都受支持。

来看看一个在 26.1 能跑、在之前版本跑不了的查询。

```sql
SELECT length('ClickHouse'::Variant(String, UInt32));
```

这个查询以前会抛这样的错误：

```text
Received exception:
Code: 43. DB::Exception: Illegal type Variant(String, UInt32) of argument of function length: In scope SELECT length(CAST('ClickHouse', 'Variant(String, UInt32)')). (ILLEGAL_TYPE_OF_ARGUMENT)
```

而现在会返回字符串 `ClickHouse` 的长度：

```shell
┌─length(CAST(⋯ UInt32)'))─┐
│                       10 │
└──────────────────────────┘
```

或者，假设我们有下面这张表并插入了这些值：

```sql
CREATE TABLE test (
  v Variant(UInt32, String, Array(String))
);

INSERT INTO test VALUES
('ClickHouse'),
(42),
(10),
(['We', 'Love', 'Clickhouse']);
```

假设我们想返回值大于 `10` 的行：

```sql
SELECT *
FROM test
WHERE v > 10;
```

在 ClickHouse 26.1 之前，会看到这样的错误：

```shell
Received exception:
Code: 43. DB::Exception: Illegal types of arguments (`Variant(Array(String), String, UInt32)`, `UInt8`) of function `greater`: In scope SELECT * FROM test WHERE v > 10. (ILLEGAL_TYPE_OF_ARGUMENT)
```

而在 26.1 中，我们看到：

```shell
┌─v──┐
│ 42 │
└────┘
```

## 文本索引的改进

本次发布包含对[文本索引](https://clickhouse.com/blog/clickhouse-release-25-12#text-index-is-beta)的几项改进——它在 ClickHouse 25.12 中进入 beta。

首先是现在支持 `sparseGrams` tokenizer，由 Anton Popov 和 Konstantin Vedernikov 贡献。

[sparseGrams 函数本身](https://clickhouse.com/blog/new-functions-2025#sparsegrams)是在 ClickHouse 25.5 中加入的。它找出给定字符串中所有长度至少为 n 的子串，条件是子串边界处的 (n-1) gram 的哈希**严格大于**子串内部任何 (n-1) gram 的哈希。它使用 CRC32 作为哈希函数。

搜索时，查询引擎可以从搜索串中取最长的 ngram，并忽略被覆盖的更短 ngram。这样它用到的 token 更少、更具体、更稀有。

我们用 [Hacker News 数据集](https://clickhouse.com/docs/getting-started/example-datasets/hacker-news)来看看这怎么工作。先建一张用 `splitByNonAlpha` tokenizer 的表：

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
    INDEX inv_idx(text) TYPE text(
        tokenizer = 'splitByNonAlpha'
    )
    GRANULARITY 128
)
ENGINE = MergeTree
ORDER BY time;
```

然后另一张表用 `sparseGrams` tokenizer：

```sql
CREATE TABLE hackernews_sparseGrams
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
    INDEX inv_idx(text) TYPE text(
        tokenizer = sparseGrams(3, 20, 5),
        preprocessor = lower(text)
    )
    GRANULARITY 128
)
ENGINE = MergeTree
ORDER BY time;
```

在一台 Apple M2 Max 上，向 `hackernews` 表插入约 2800 万条记录耗时如下：

```shell
28737557 rows in set. Elapsed: 120.358 sec. Processed 28.74 million rows, 4.98 GB (238.77 thousand rows/s., 41.36 MB/s.)
Peak memory usage: 1.36 GiB.
```

而 `hackernews_sparseGrams` 表：

```shell
28737557 rows in set. Elapsed: 1162.247 sec. Processed 28.74 million rows, 4.98 GB (24.73 thousand rows/s., 4.28 MB/s.)
Peak memory usage: 4.37 GiB.
```

我们还可以看到各个文本索引占了多少空间：

```sql
SELECT table,
       formatReadableSize(sum(data_compressed_bytes)) AS data,
       formatReadableSize(sum(secondary_indices_compressed_bytes)) AS secondaryIndices
FROM system.parts
WHERE table LIKE 'hackernews%'
GROUP BY ALL;
```

```shell
┌─table──────────────────┬─data─────┬─secondaryIndices─┐
│ hackernews             │ 6.77 GiB │ 2.00 GiB         │
│ hackernews_sparseGrams │ 6.77 GiB │ 16.19 GiB        │
└────────────────────────┴──────────┴──────────────────┘
```

使用 sparse grams 的那张表，二级索引占 14 GiB，而另一张只占 2 GiB。该表总占用 23 GiB，对比之下不到 9 GiB——增长相当可观。

我们来查询数据集，找出谈论关系型数据库最多的用户。先针对 `hackernews`：

```sql
SELECT by, count()
FROM hackernews
WHERE text LIKE '%relational database%'
GROUP BY ALL
ORDER BY count() DESC
LIMIT 10;
```

```shell
10 rows in set. Elapsed: 1.482 sec. Processed 28.74 million rows, 9.77 GB (19.39 million rows/s., 6.59 GB/s.)
Peak memory usage: 169.01 MiB.

10 rows in set. Elapsed: 1.454 sec. Processed 28.74 million rows, 9.77 GB (19.76 million rows/s., 6.72 GB/s.)
Peak memory usage: 168.84 MiB.

10 rows in set. Elapsed: 1.392 sec. Processed 28.64 million rows, 9.74 GB (20.58 million rows/s., 7.00 GB/s.)
Peak memory usage: 169.69 MiB.
```

最短查询时间 1.392 秒。现在对 `hackernews_sparseGrams` 跑同一个查询：

```sql
SELECT by, count()
FROM hackernews_sparseGrams
WHERE text LIKE '%relational database%'
GROUP BY ALL
ORDER BY count() DESC
LIMIT 10;
```

```shell
10 rows in set. Elapsed: 0.934 sec. Processed 22.18 million rows, 6.09 GB (23.76 million rows/s., 6.52 GB/s.)
Peak memory usage: 184.26 MiB.

10 rows in set. Elapsed: 0.883 sec. Processed 22.03 million rows, 6.05 GB (24.94 million rows/s., 6.85 GB/s.)
Peak memory usage: 192.22 MiB.

10 rows in set. Elapsed: 1.043 sec. Processed 22.18 million rows, 6.09 GB (21.26 million rows/s., 5.84 GB/s.)
Peak memory usage: 185.10 MiB.
```

这一次最短查询时间 0.883 秒，大约快 **36%**。

其次，文本索引现在可以作用于 `String` 或 `FixedString` 的数组。例如我们可以建这样一张表：

```sql
CREATE TABLE tab
(
    key UInt64,
    val Array(String),
    INDEX idx(val) TYPE text(
        tokenizer = 'splitByNonAlpha', preprocessor = lower(val))
);
```

然后就能写下面这个会用到索引的查询：

```sql
SELECT count() FROM tab
WHERE hasAllTokens(val, 'clickhouse');
```

## QBit 晋升为 beta

### 由 Raufs Dunamalijevs 贡献

[QBit](https://clickhouse.com/blog/qbit-vector-search) 是用于向量嵌入的数据类型，允许在运行时调整搜索精度，在 ClickHouse 25.10 中引入。

自 ClickHouse 26.1 起，它已进入 beta。

## 开源的 Kubernetes Operator

### 由 Grigory Pervakov 贡献

最后，多年来我们收到了许多希望开源 Kubernetes Operator 的请求。

现在它开源了，支持自动化集群开通、纵向与横向扩缩容、配置管理等能力。

更多内容见这篇博客：[Introducing the Official ClickHouse Kubernetes Operator: Seamless Analytics at Scale](https://clickhouse.com/blog/clickhouse-kubernetes-operator)。

## 总结

- **异步插入的去重现在可以放心用在带 MV 的管道里**，但要记住去重范围是「按表独立」：基表与 MV 目标表各自持有 Keeper 里的去重状态，同一次刷盘共用同一批哈希。它防的是**同一插入的重试**，防不了业务层用两次不同哈希提交同一份数据。
- **投影索引新语法是纯语法糖**：`PROJECTION x INDEX col TYPE basic` 与 `SELECT _part_offset ORDER BY col` 等价，升级时旧写法仍然可用，新表建议直接写短的那一种。
- **`LowCardinality` 上的 `DISTINCT` 直接走字典编码**，与 25.11 的 `GROUP BY` 并行合并是同一套思路的延续——维度列（状态码、类别、地区、枚举）上的去重和分组都显著变快。
- **Keeper 的运维入口一次补齐三个**：`system.zookeeper_info`（SQL）、内置 Web UI（浏览与直接编辑节点）、HTTP API（程序化）。直接编辑节点很强大，但也意味着误操作能绕过客户端校验，生产环境务必限制访问。
- **`mergeTreeAnalyzeIndexes` 是排查索引问题的正确工具**：`mergeTreeIndex` 告诉你索引里存了什么，它告诉你这条查询实际裁掉了哪些行区间，两者配合能定位「索引存在但没生效」。
- **`sparseGrams` tokenizer 是存储换速度的明确取舍**：二级索引从 2.00 GiB 涨到 16.19 GiB（表总空间约 9 GiB → 23 GiB），换来 `%relational database%` 这类多词查询约 36% 提速、读取行数少 23%。词表大、写多读少的场景先算清存储再启用。
