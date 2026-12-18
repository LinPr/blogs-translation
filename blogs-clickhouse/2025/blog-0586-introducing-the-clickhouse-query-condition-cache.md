# 推出查询条件缓存

> 原文标题：Introducing the query condition cache
> 原文链接：https://clickhouse.com/blog/introducing-the-clickhouse-query-condition-cache
> 发布日期：2025-03-28

---

## 核心要点

- ClickHouse 25.3 引入 **query condition cache**，以 granule 为粒度记录某个过滤条件在哪些数据块里命中过，重复执行时直接跳过没命中的整块数据。
- 官方基准用 1 亿条 Bluesky JSON 事件（5 个 data part、36 GiB 未压缩）：同一个谓词第二次执行从 **0.529 秒 / 9946 万行** 降到 **0.037 秒 / 216 万行**，快 14 倍。
- 主键索引在这种查询上几乎无效：12,211 个 mark 只剪掉 70 个；缓存命中后只需读 **168 个 granule / 73 个区间**，32 路并发读取降到 18 路。
- 内存开销极低——每个「过滤条件 × granule」只占 **1 bit**，默认 `query_condition_cache_size` 为 **100 MB**，可容纳约 **8.39 亿** 条 granule 记录（单列约 6.8 万亿行）。
- 缓存的键是**谓词**而不是整条查询：同一 WHERE 换成 `GROUP BY language`（55 ms）或按小时分桶画 bar 图（36 ms）同样命中，关掉缓存则分别是 0.601 秒和近全表扫描。
- 该功能**默认未开启**，需 `SETTINGS use_query_condition_cache = true`；ReplacingMergeTree / AggregatingMergeTree 上的 `FINAL` 等边界场景仍在加固。

## 导读

仪表盘、告警、交互式分析这类真实负载，往往对着同一份（或不断增长的）数据反复跑同样的 WHERE 条件，而 ClickHouse 每次都得老老实实扫一遍。这篇是查询条件缓存的发布说明加完整实测：作者用 1 亿条 Bluesky JSON 事件搭出一张主键索引帮不上忙的表，先看 trace log 证明主键几乎不剪枝，再打开缓存，把同样的谓词跑第二遍，观察扫描量从近亿行掉到两百万行。文章还解释了缓存的键怎么构造、为什么一个 granule 只存一位就够了、以及它和 query result cache 的本质区别。读完你能判断自己的重复查询值不值得打开这个开关，以及怎么用 `system.query_condition_cache` 和 `query_log` 里的 ProfileEvents 验证它真的生效了。

---

真实世界的负载——仪表盘、告警、交互式分析——经常对同一份数据、或者像可观测性场景那样对持续增长的数据，反复执行相同的过滤条件（WHERE）。ClickHouse 虽然快，但这些重复扫描会累积成本，尤其是当过滤条件具有选择性、却跟表的主键索引对不齐的时候。

为了解决这个问题，ClickHouse 25.3 引入了 [query condition cache](https://clickhouse.com/docs/operations/query-condition-cache)：一种轻量、省内存的方式，用来缓存哪些数据范围匹配（或不匹配）某个给定过滤条件。缓存工作在 granule 级别，使得 ClickHouse 在重复执行查询时能跳过大量数据，即使整条查询的形态发生了变化。

[在 YouTube 上观看本文配套视频](https://www.youtube.com/watch?v=MG15Ioq708E)

为庆祝新 JSON 类型的 [GA](https://clickhouse.com/blog/clickhouse-release-25-03#json-data-type-is-production-ready)，我们会用一个真实的 JSON 数据集来演示查询条件缓存怎么工作：从热门社交平台 [Bluesky](https://bsky.social/about) [抓取](https://clickhouse.com/blog/building-a-medallion-architecture-for-bluesky-json-data-with-clickhouse#reading-bluesky-data) 的事件流。过程中我们也会钻到引擎内部，看看 ClickHouse 如何处理数据、以及查询条件缓存在这个流程里插在哪一环。剧透：它很快、很紧凑，效果出人意料地好——哪怕只是用来在帖子里找椒盐卷饼 emoji 这种小众需求。

开始吧。

## 搭台：加载 1 亿条 JSON 事件

我们先在一台 32 核测试机上建一张简化的表：

```sql
CREATE TABLE bluesky
(
    data JSON(
        kind LowCardinality(String),
        time_us UInt64)
)
ORDER BY (
    data.kind,
    fromUnixTimestamp64Micro(data.time_us))
SETTINGS index_granularity_bytes = 0;
```

注意：设置 `index_granularity_bytes = 0` 会关闭[自适应粒度](https://clickhouse.com/docs/whats-new/changelog/2019#experimental-features-1)阈值。生产环境不建议这么做，这里只是为了让 granule 大小固定、便于说明。

接下来，我们把 100 个存放在 S3 上的文件中的 1 亿条 Bluesky 事件加载进表：

```sql
INSERT INTO bluesky
SELECT *
FROM s3('https://clickhouse-public-datasets.s3.amazonaws.com/bluesky/file_{0001..0100}.json.gz', 'JSONAsObject')
SETTINGS
    input_format_allow_errors_num = 100,
	input_format_allow_errors_ratio = 1,
	min_insert_block_size_bytes = 0,
    min_insert_block_size_rows = 20_000_000;
```

注意：

* `input_format_allow_errors_*` 这两个设置让 ClickHouse 不会因为偶尔几个格式错误的 JSON 文档而中止。
* `min_insert_block_size_*` 这两个设置有助于[加速](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2)写入并减少 [part 合并](https://clickhouse.com/docs/merges)压力，但会增加内存占用。内存较小的系统应考虑降低行数阈值。

在解释查询条件缓存之前，我们先岔开一下，简单看看 ClickHouse 是如何为处理组织数据的。

## ClickHouse 如何为处理组织数据

现在表里有 5 个 [data part](https://clickhouse.com/docs/parts)，合计 1 亿行、36 GiB 未压缩数据：

```sql
SELECT
    count() AS parts,
    formatReadableQuantity(sum(rows)) AS rows,
    formatReadableSize(sum(data_uncompressed_bytes)) AS data_size
FROM system.parts
WHERE active AND (database = 'default') AND (`table` = 'bluesky');
```

```text
┌─parts─┬─rows───────────┬─data_size─┐
│     5 │ 100.00 million │ 35.87 GiB │
└───────┴────────────────┴───────────┘
```

为了处理，这 1 亿行会被切分成 [granule](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes#data-is-organized-into-granules-for-parallel-data-processing)——ClickHouse 数据处理机制所操作的最小单位。我们可以查看这 5 个 data part 各自包含多少个 granule：

```sql
SELECT
    part_name,
    max(mark_number) AS granules
FROM mergeTreeIndex('default', 'bluesky')
GROUP BY part_name;
```

```text
┌─part_name───┬─granules─┐
│ all_9_9_0   │     1227 │
│ all_10_10_0 │     1194 │
│ all_8_8_0   │     1223 │
│ all_1_6_1   │     7339 │
│ all_7_7_0   │     1221 │
└─────────────┴──────────┘
```

注意：这些 part 名称的各组成部分有特定含义，出处记录在[这里](https://github.com/ClickHouse/ClickHouse/blob/f90551824bb90ade2d8a1d8edd7b0a3c0a459617/src/Storages/MergeTree/MergeTreeData.h#L130)，感兴趣可以深入探究。

[默认](https://clickhouse.com/docs/operations/settings/merge-tree-settings#index_granularity)情况下，一个 granule 是 8192 行。我们验证一下这张表的情况：

```sql
SELECT avg(rows_in_granule)
FROM mergeTreeIndex('default', 'bluesky');
```

```text
┌─avg(rows_in_granule)─┐
│                 8192 │
└──────────────────────┘
```

既然已经理清了 ClickHouse 如何为处理组织数据，我们来看第一个能从查询条件缓存中受益的例子。

## 一个得不到主键索引助力的查询

作为一个住在西班牙的德国人，我很想念椒盐卷饼 🥨，退而求其次的办法就是追踪社交媒体上关于它的帖子。在我们的数据集里，一条这样的帖事件长这样：

![Blog-query condition cache.001.png](https://clickhouse.com/uploads/Blog_query_condition_cache_001_e8768cd721.png)

下面这条查询统计所有包含椒盐卷饼 emoji 的帖子：

```sql
SELECT count()
FROM bluesky
WHERE
    data.kind = 'commit'
    AND data.commit.operation = 'create'
    AND data.commit.collection = 'app.bsky.feed.post'
    AND data.commit.record.text LIKE '%🥨%';
```

```text
┌─count()─┐
│      69 │
└─────────┘

1 row in set. Elapsed: 0.529 sec. Processed 99.46 million rows, 7.96 GB (187.85 million rows/s., 15.03 GB/s.)
Peak memory usage: 240.27 MiB.
```

注意这条查询从[主键索引](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes)那里几乎得不到好处——主键索引基于 `kind` 和 `data.time_us` 这两个 JSON 路径——最终它扫描了将近整张表。

## 第一次 trace log 分析

我们让 ClickHouse 服务端返回该查询执行期间产生的所有 trace 级日志：

```sql
SELECT count()
FROM bluesky
WHERE
    data.kind = 'commit'
    AND data.commit.operation = 'create'
    AND data.commit.collection = 'app.bsky.feed.post'
    AND data.commit.record.text LIKE '%🥨%'
SETTINGS send_logs_level='trace';
```

```text
① <Trace> ...: Filtering marks by primary keys
① <Debug> ...: Selected ... 12141/12211 marks by primary key,
② <Debug> ...: 12141 marks to read from 10 ranges
③ <Trace> ...: Spreading mark ranges among streams
③ <Debug> ...: Reading approx. 99459072 rows with 32 streams
```

可以看到：

* ① 主键索引几乎没剪掉任何 granule（在 trace 日志里显示为 `marks`）
* ② ClickHouse 需要检查 10 个数据区间上的 12,141 个 granule（分布在表的 5 个 data part 中）
* ③ 在 32 核机器上，ClickHouse 把这 10 个区间分给 32 条并行处理流

## 打开查询条件缓存重跑

注意：查询条件缓存目前还没有默认开启。我们仍在加固它的行为，尤其是 ReplacingMergeTree 和 AggregatingMergeTree 上 `FINAL` 查询这类边界情况，之后才会全局打开。

我们打开查询条件缓存，跑同一条查询：

```sql
SELECT count()
FROM bluesky
WHERE
    data.kind = 'commit'
    AND data.commit.operation = 'create'
    AND data.commit.collection = 'app.bsky.feed.post'
    AND data.commit.record.text LIKE '%🥨%'
SETTINGS use_query_condition_cache = true;
```

```text
┌─count()─┐
│      69 │
└─────────┘

1 row in set. Elapsed: 0.481 sec. Processed 99.43 million rows, 7.96 GB (206.78 million rows/s., 16.54 GB/s.)
Peak memory usage: 258.10 MiB.
```

查询行为一样，基本还是全表扫描，耗时和内存也相近。不过这次启用了查询条件缓存，ClickHouse 会把检查过的每个 granule 的信息存进缓存。我们画个图说明：

![Blog-query condition cache.002.png](https://clickhouse.com/uploads/Blog_query_condition_cache_002_e474c9cd4d.png)

如[上面的](https://clickhouse.com/blog/introducing-the-clickhouse-query-condition-cache#initial-trace-log-analysis) trace 日志所示，被选中的 granule 由 ① 32 条并行处理流（图中的蓝色虚线）送进查询引擎，② 执行一条统计 Bluesky 事件的查询，用 ③ 一个筛选带椒盐卷饼 emoji 帖子的谓词。每条流 ④ 处理特定的 granule 区间，⑤ 用查询谓词过滤每个 granule 里的所有行，⑥ 统计匹配的行数，所有部分结果 ⑦ 合并成最终输出。

在第 ⑤ 步中，对每个处理过的 granule，⑧ 会往 ⑨ 查询条件缓存里写一条记录：缓存键由表 ID、该 granule 所属的 data part 名称、以及查询谓词的哈希三部分构成。它映射到一个数组，数组每个位置对应 granule 在 data part 内的索引，值表示谓词是没有任何行匹配（`0`）还是至少有一行匹配（`1`）。对于选择性过滤（只放行少数行的过滤条件），数组里会有大量 0。

⊛ 要注意的是，如果处理不当，读写缓存本身就可能变成性能问题。为了避免缓存成为瓶颈，ClickHouse 会把多个 granule 攒成一批，一次性把它们的匹配结果写入缓存。

![查询条件缓存的剪枝链路：谓词先在主键索引处几乎无损地通过，再按「表 ID + part 名 + 谓词哈希」查到 0/1 位图，位图为 0 的 granule 整块跳过，引擎只读剩下的部分。](/images/posts/clickhouse/blog-0586-introducing-the-clickhouse-query-condition-cache/01-flow.svg)

> 💡 **译注**：缓存键取的是**谓词哈希**而不是整条 SQL 的哈希，这是它比 query result cache 更通用的根本原因——仪表盘换个 `GROUP BY`、换个排序，只要 WHERE 那一段没变，就能复用同一份「哪些 granule 里根本没有匹配行」的知识。反过来，这也意味着谓词里出现非确定性函数、或者参数值总在变（例如 `WHERE user_id = ?` 每次不同），缓存的命中率会很低。

## 检查查询条件缓存

我们可以通过 [query_condition_cache](https://clickhouse.com/docs/operations/system-tables/query_condition_cache) 系统表来查这个缓存：

```sql
SELECT table_uuid, part_name, key_hash, matching_marks
FROM system.query_condition_cache LIMIT 1 FORMAT Vertical;
```

```text
table_uuid:     6f0f1c9d-3e98-4982-8874-27a18e8b0c2b
part_name:      all_9_9_0
key_hash:       10479296885953282043
matching_marks: [1,1,1,0,0,0, ...]
```

## 有缓存与无缓存的对比

现在第一个示例查询的谓词已经在查询条件缓存里有了记录，我们再次打开缓存执行同一条查询：

```sql
SELECT count()
FROM bluesky
WHERE
    data.kind = 'commit'
    AND data.commit.operation = 'create'
    AND data.commit.collection = 'app.bsky.feed.post'
    AND data.commit.record.text LIKE '%🥨%'
SETTINGS use_query_condition_cache = true;
```

```text
┌─count()─┐
│      69 │
└─────────┘

1 row in set. Elapsed: 0.037 sec. Processed 2.16 million rows, 173.82 MB (59.21 million rows/s., 4.76 GB/s.)
Peak memory usage: 163.38 MiB.
```

这一次查询快得多，ClickHouse 只扫描约 200 万行而不是约 1 亿行。得益于查询条件缓存，它跳过了所有不含匹配行的 granule。

## 在 trace log 里确认缓存命中

我们可以用 trace 日志观察到这一点：

```sql
SELECT count()
FROM bluesky
WHERE
    data.kind = 'commit'
    AND data.commit.operation = 'create'
    AND data.commit.collection = 'app.bsky.feed.post'
    AND data.commit.record.text LIKE '%🥨%'
SETTINGS use_query_condition_cache = true, send_logs_level='trace';
```

```text
① <Trace> ...: Filtering marks by primary keys
...
② <Debug> QueryConditionCache: Read entry for table_uuid:
        6f0f1c9d-3e98-4982-8874-27a18e8b0c2b, part: all_1_6_1,
        condition_hash: 10479296885953282043, ranges: [0,0,...]
...
② <Debug> ...: Query condition cache has dropped 11970/12138 granules for WHERE condition and(equals(data.kind, 'commit'_String), equals(data.commit.operation, 'create'_String), equals(data.commit.collection, 'app.bsky.feed.post'_String), like(data.commit.record.text, '%🥨%'_String)).
...
③ <Debug> ...: 168 marks to read from 73 ranges
④ <Trace> ...: Spreading mark ranges among streams
④ <Debug> ...: Reading approx. 1376256 rows with 18 streams
```

在 ① 主键索引剪掉少量 granule 之后，ClickHouse 查了查询条件缓存，② 找到匹配记录，跳过了大部分 granule。[相比](https://clickhouse.com/blog/introducing-the-clickhouse-query-condition-cache#initial-trace-log-analysis)必须扫描 10 个大区间上的约 12,000 个 granule，现在 ③ 只需读取 73 个更小区间上的 168 个 granule。因为只有约 130 万行需要处理，ClickHouse ④ 在这台 32 核机器上用了 18 条而不是 32 条流——每条流都必须用[足够](https://clickhouse.com/docs/operations/settings/settings#merge_tree_min_rows_for_concurrent_read)的工作量来证明自己存在的价值。

下面我们图示基于查询条件缓存的 granule 剪枝：

![Blog-query condition cache.003.png](https://clickhouse.com/uploads/Blog_query_condition_cache_003_7bff771069.png)

对我们的 ① 查询——给定表、它的 data part、以及 ② 查询谓词——ClickHouse 在 ③ 查询条件缓存里找到匹配记录。④ 所有标记为 `0` 的 granule 都可以跳过处理。

## 查询条件缓存的内存效率

要注意查询条件缓存的内存效率非常高，每个「过滤条件 × granule」只存 1 bit。它的大小可通过 [query_condition_cache_size](https://clickhouse.com/docs/operations/server-configuration-parameters/settings#query_condition_cache_size) 配置（默认 100 MB）。按 100 MB 算，它可以容纳约 8.39 亿（100 * 1024 * 1024 * 8）条 granule 记录——每个 granule 覆盖 8192 行——对应单列最多约 6.8 万亿行。实践中这个总量要除以过滤条件里用到的列数。这与 [query result cache](https://clickhouse.com/docs/operations/query-cache) 形成鲜明对比：后者把查询映射到完整结果集，每条缓存记录通常占用多得多的内存。

> 💡 **译注**：一个 granule 只存一位，是因为对选择性过滤来说我们只关心「这块里有没有」，不关心「有几行」。这也解释了为什么它在高选择性的场景收益最大：位图里 0 越多，能跳过的数据越多；如果谓词命中了 90% 的 granule，缓存只是多了一层查表开销，省不下扫描时间。

## 复用谓词：椒盐卷饼帖子的语言分布

新查询条件缓存最妙的地方在于，它作用在**查询谓词**这一层，而不是整条查询。这意味着任何使用同一谓词的查询都能以同样方式受益，不管这条查询还在做别的事情。相比之下，`query result cache` 存的是整条查询的完整结果，所以它（[目前](https://github.com/ClickHouse/ClickHouse/issues/57490)）无法在不同查询之间复用，即使它们共享同样的过滤逻辑。

我们用另一个椒盐卷饼帖子分析查询来展示这个优势，它返回发帖量最高的语言：

```sql
SELECT
    arrayJoin(CAST(data.commit.record.langs, 'Array(String)')) AS language,
    count() AS count
FROM bluesky
WHERE
    data.kind = 'commit'
    AND data.commit.operation = 'create'
    AND data.commit.collection = 'app.bsky.feed.post'
    AND data.commit.record.text LIKE '%🥨%'
GROUP BY language
ORDER BY count DESC
SETTINGS use_query_condition_cache = true;
```

```text
┌─language─┬─count─┐
│ en       │    38 │
│ de       │    10 │
│ ja       │     8 │
│ es       │     5 │
│ pt       │     2 │
│ nl       │     1 │
│ zh       │     1 │
│ el       │     1 │
│ fr       │     1 │
└──────────┴───────┘

9 rows in set. Elapsed: 0.055 sec. Processed 1.08 million rows, 98.42 MB (19.83 million rows/s., 1.80 GB/s.)
Peak memory usage: 102.66 MiB.
```

对一条本来要扫全表的查询来说，55 ms 快得令人印象深刻。得益于前面查询建立的查询条件缓存记录，ClickHouse 可以跳过绝大部分 granule，从而跳过绝大部分行。

作为对比，我们关闭查询条件缓存跑同一条查询：

```sql
SELECT
    arrayJoin(CAST(data.commit.record.langs, 'Array(String)')) AS language,
    count() AS count
FROM bluesky
WHERE
    data.kind = 'commit'
    AND data.commit.operation = 'create'
    AND data.commit.collection = 'app.bsky.feed.post'
    AND data.commit.record.text LIKE '%🥨%'
GROUP BY language
ORDER BY count DESC
SETTINGS use_query_condition_cache = false;
```

```text
┌─language─┬─count─┐
│ en       │    38 │
│ de       │    10 │
│ ja       │     8 │
│ es       │     5 │
│ pt       │     2 │
│ nl       │     1 │
│ zh       │     1 │
│ el       │     1 │
│ fr       │     1 │
└──────────┴───────┘

9 rows in set. Elapsed: 0.601 sec. Processed 99.43 million rows, 9.00 GB (165.33 million rows/s., 14.96 GB/s.)
Peak memory usage: 418.93 MiB.
```

现在我们又回到了几乎全表扫描，因为这条查询从表的主键索引那里得不到什么好处。

## 复用谓词：椒盐卷饼发帖高峰时段

我们用第三条查询来结束这轮椒盐卷饼帖子分析，它同样使用之前的谓词，展示 Bluesky 上椒盐卷饼帖子一天中最热门的时段：

```sql
SELECT
    toHour(fromUnixTimestamp64Micro(data.time_us)) AS hour_of_day,
    count() AS count,
    bar(count, 0, 10, 30) AS bar
FROM bluesky
WHERE
    data.kind = 'commit'
    AND data.commit.operation = 'create'
    AND data.commit.collection = 'app.bsky.feed.post'
    AND data.commit.record.text LIKE '%🥨%'
GROUP BY hour_of_day
SETTINGS use_query_condition_cache = true;
```

```text
┌─hour_of_day─┬─count─┬─bar──────────────────────┐
│           0 │     2 │ ██████                   │
│           1 │     6 │ ██████████████████       │
│           2 │     6 │ ██████████████████       │
│           3 │     6 │ ██████████████████       │
│           4 │     1 │ ███                      │
│           5 │     4 │ ████████████             │
│           6 │     3 │ █████████                │
│           7 │     3 │ █████████                │
│           9 │     6 │ ██████████████████       │
│          10 │     8 │ ████████████████████████ │
│          16 │     2 │ ██████                   │
│          17 │     2 │ ██████                   │
│          18 │     4 │ ████████████             │
│          19 │     2 │ ██████                   │
│          20 │     2 │ ██████                   │
│          21 │     3 │ █████████                │
│          22 │     2 │ ██████                   │
│          23 │     7 │ █████████████████████    │
└─────────────┴───────┴──────────────────────────┘

Query id: 5ccec420-6f13-43c2-959e-403054d9243a

18 rows in set. Elapsed: 0.036 sec. Processed 884.74 thousand rows, 78.37 MB (24.38 million rows/s., 2.16 GB/s.)
Peak memory usage: 83.42 MiB.
```

## 在 query log 里确认缓存命中

不用翻 trace 日志，我们可以借助上面这次运行返回的 `Query id` 去查 `query_log` 系统表，验证这条查询是否受益于查询条件缓存：

```sql
SELECT
    ProfileEvents['QueryConditionCacheHits'] AS num_parts_with_cache_hits,
    ProfileEvents['QueryConditionCacheMisses'] AS num_parts_with_cache_misses
FROM system.query_log
WHERE
    type = 'QueryFinish'
    AND query_id = '5ccec420-6f13-43c2-959e-403054d9243a';
```

```text
┌─num_parts_with_cache_hits─┬─num_parts_with_cache_misses─┐
│                         5 │                           0 │
└───────────────────────────┴─────────────────────────────┘
```

对被查询表的全部 5 个 data part，ClickHouse 都在缓存里找到了记录。

## 收尾

查询条件缓存是 ClickHouse 一个小巧但有力的补充。它在背后悄悄提升性能——尤其是对带选择性过滤的重复查询——而你完全不需要改 schema，也不用手工调索引。不管你是在搭仪表盘、分析事件流，还是在一股 JSON 数据洪流里追踪社交媒体上的零食，查询条件缓存都能让 ClickHouse 少做点活、更快出结果。

试试看，我们认为你会感到惊喜。

---

## 总结

- **它缓存的是「谓词 × granule 的命中位」，不是结果集。** 键由表 ID、所属 data part 名称和谓词哈希组成，值是一个 0/1 数组，所以同一 WHERE 下的任何查询形态都能复用。
- **收益取决于选择性。** 1 亿行里只有 69 行命中，位图几乎全是 0，扫描量从 9946 万行降到 216 万行；如果过滤条件命中大部分 granule，就只剩查表开销，不会有加速。
- **主键索引救不了的查询才是它的主场。** 本例的 `ORDER BY (kind, time_us)` 只剪掉 12,211 个 mark 中的 70 个，剩下全靠缓存补刀；反过来，如果过滤条件本身跟主键前缀对得齐，缓存带来的增量收益就有限。
- **内存代价可以忽略。** 每条件每 granule 一位，默认 100 MB 上限约等于 8.39 亿条 granule 记录；比起按查询存完整结果的 query result cache，量级完全不同。
- **默认关闭，需要显式打开。** `SETTINGS use_query_condition_cache = true`，并用 `system.query_condition_cache` 看条目、用 `query_log` 里的 `QueryConditionCacheHits` / `QueryConditionCacheMisses` 确认命中。
- **容易踩的坑**：缓存键里带着 data part 名称，所以条目是绑在 part 上的——后台 merge 重写出新 part 之后，旧 part 的条目对不上新 part，需要重新积累；参数化且取值频繁变化的谓词（例如每次不同的 `user_id`）命中率会很低；ReplacingMergeTree / AggregatingMergeTree 上的 `FINAL` 仍在加固中，别急着在关键链路上默认开启。
