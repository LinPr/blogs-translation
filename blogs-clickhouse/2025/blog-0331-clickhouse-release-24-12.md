# ClickHouse 24.12 版本发布

> 原文标题：ClickHouse Release 24.12
> 原文链接：https://clickhouse.com/blog/clickhouse-release-24-12
> 发布日期：2025-01-09
> 原文作者：ClickHouse

---

## 核心要点

- 24.12 共包含 **16 项新功能、16 项性能优化、36 个 bug 修复**。
- Enum 的 `LIKE`、`=`、`IN` 不再因类型或未知取值报错：`subreddit_type LIKE '%e%'` 从抛 `ILLEGAL_TYPE_OF_ARGUMENT` 变成直接返回分组结果，`IN ('Foo','public')` 也不再抛 `UNKNOWN_ELEMENT_OF_ENUM`。
- `allow_experimental_reverse_key` 让 MergeTree 排序键支持降序（如 `ORDER BY (time DESC, key)`），Top N 类时序查询受益。
- JSON 子列可做**主键**：1 亿条 Bluesky 事件上同一查询从 0.607 s / 337.52 MiB 降到 0.011 s / 2.18 MiB——快 50 倍、内存省 150 倍。
- `query_plan_join_swap_table` 默认 `auto` 会自动把**小表**放到 build 侧：TPC-H（SF=100）上从 55.687 s / 24.39 GiB 降到 9.447 s / 4.72 GiB。
- `optimize_extract_common_expressions` 从 `ON (a=b AND x) OR (a=b AND y)` 里提取公因子 `a=b`；同一 TPC-H 查询从「30 分钟只跑到 3%」变成 3.021 s。

## 导读

这是 ClickHouse 的圣诞版，主题几乎全落在 JOIN 和索引上。JOIN 一侧有三件事：`query_plan_join_swap_table` 把「哪张表进内存建哈希表」的决定从人手里拿走、`optimize_extract_common_expressions` 把 `OR` 链的公因子提出来以合并哈希表、以及非等值 JOIN 正式转正。索引一侧的关键进展是 JSON 子列可以当主键用，这让「半结构化文档 + 主键裁剪」第一次能同时成立。另有 Enum 易用性和降序排序键两处实用改动。文中所有性能数字都来自同一台 32 vCPU / 128 GiB 的 m6i.8xlarge，可直接横向比较。

---

又过了一个月，又到了新版本发布的时候！

ClickHouse 24.12 包含 **16** 项新功能 🦃 **16** 项性能优化 ⛸️ **36** 个 bug 修复 🏕️

在这个版本里，我们有 Enum 的易用性改进、Iceberg REST catalog 与 schema evolution 支持、表的反向排序、可以把 JSON 子列用作主键、自动 JOIN 重排序，以及更多内容！

## 新贡献者

一如既往，我们要特别欢迎 24.12 中所有的新贡献者！ClickHouse 的流行很大程度上归功于社区贡献者的努力。看到社区不断壮大，总是让人心生敬意。

以下是新贡献者的名字：

*Emmanuel Dias, Xavier Leune, Zawa\_ll, Zaynulla, erickurbanov, jotosoares, zhangwanyun1, zwy991114, “JiaQi*

提示：如果你好奇这份名单是怎么生成的……[点这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

<iframe width="768" height="432" src="https://www.youtube.com/embed/bv-ut-Q6vnc?si=ArCQA08_5cNGdZjB" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

你也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/release_24.12/)。

## Enum 易用性改进

### 由 ZhangLiStar 贡献

这个版本也带来了 Enum 使用上的易用性改进。我们借用 [Reddit 评论数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/reddit-comments)来探索这些改进。先建一张只包含几列的表：

```sql
CREATE TABLE reddit
(
    subreddit LowCardinality(String),
    subreddit_type Enum(
        'public' = 1, 'restricted' = 2, 'user' = 3,
        'archived' = 4, 'gold_restricted' = 5, 'private' = 6
    ),
)
ENGINE = MergeTree
ORDER BY (subreddit);
```

可以这样插入数据：

```sql
INSERT INTO reddit
SELECT subreddit, subreddit_type
FROM s3(
  'https://clickhouse-public-datasets.s3.eu-central-1.amazonaws.com/reddit/original/RC_2017-12.xz',
  'JSONEachRow'
);
```

假设我们想按 `subreddit_type` 统计帖子数量，且只保留类型字符串里含 `e` 的那些。可以用 `LIKE` 运算符写这样一条查询：

```sql
SELECT
    subreddit_type,
    count() AS c
FROM reddit
WHERE subreddit_type LIKE '%restricted%'
GROUP BY ALL
ORDER BY c DESC;
```

如果在 24.12 之前运行这条查询，会看到这样的错误：

```
Received exception:
Code: 43. DB::Exception: Illegal type Enum8('public' = 1, 'restricted' = 2, 'user' = 3, 'archived' = 4, 'gold_restricted' = 5, 'private' = 6) of argument of function like: In scope SELECT subreddit, count() AS c FROM reddit WHERE subreddit_type LIKE '%e%' GROUP BY subreddit ORDER BY c DESC LIMIT 20. (ILLEGAL_TYPE_OF_ARGUMENT)
```

如果在 24.12 里运行，会得到下面这个结果：

```
   ┌─subreddit_type─┬──────c─┐
1. │ restricted     │ 698263 │
2. │ user           │  39640 │
   └────────────────┴────────┘
```

相等运算符和 `IN` 运算符现在也接受未知取值。例如下面这条查询会返回类型为 `Foo` 或 `public` 的所有记录：

```sql
SELECT count() AS c
FROM reddit
WHERE subreddit_type IN ('Foo', 'public')
GROUP BY ALL;
```

如果在 24.12 之前运行这条查询，会看到这样的错误：

```
Received exception:
Code: 691. DB::Exception: Unknown element 'Foo' for enum: while converting 'Foo' to Enum8('public' = 1, 'restricted' = 2, 'user' = 3, 'archived' = 4, 'gold_restricted' = 5, 'private' = 6). (UNKNOWN_ELEMENT_OF_ENUM)

```

如果在 24.12 里运行，会得到下面这个结果：

```
   ┌────────c─┐
1. │ 85235907 │ -- 85.24 million
   └──────────┘
```

> 💡 **译注**：Enum 在 ClickHouse 内部的物理表示是 `Int8`/`Int16`，字符串只是字典里的标签，所以对 Enum 列做 `LIKE` 在旧版本里直接被类型检查挡住——它没法把标签当字符串模糊匹配，除非先转成 `String`。24.12 的做法是在类型检查里对这种「对标签做字符串运算」的场景放行，把 Enum 按标签字符串参与计算。同理 `IN ('Foo', ...)` 以前会把 `'Foo'` 当转换目标去查字典，找不到就报 `UNKNOWN_ELEMENT_OF_ENUM`；现在的语义变成「未知标签匹配不上任何行」，更贴近 SQL 里 `IN` 的直觉。代价是这类查询无法走 Enum 的整数比较优化，会退化为字符串比较，扫描时略慢——但它至少能跑了，而以前是直接报错。

## 表的反向排序

### 由 Amos Bird 贡献

这个版本新增了一个 MergeTree 设置 `allow_experimental_reverse_key,`，用于支持 MergeTree 排序键中的降序排序。下面是一个用法示例：

```sql
ENGINE = MergeTree
ORDER BY (time DESC, key)
SETTINGS allow_experimental_reverse_key=1;
```

这张表会按 `time` 字段降序排序。

这种排序能力对[时序分析](https://clickhouse.com/blog/working-with-time-series-data-and-functions-ClickHouse)很有用，尤其是 Top N 查询。

## 把 JSON 子列用作表主键

### 由 Pavel Kruglov 贡献

提醒一下，ClickHouse [新的强大 JSON 实现](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)把每个唯一 JSON 路径的值以真正的列式方式存储：

![0_release_24_12.png](https://clickhouse.com/uploads/0_release_24_12_10b4d050d4.png)

上图勾勒了 ClickHouse 如何把任意插入的 JSON 键路径当作原生子列来存储（以及读取），从而实现高数据压缩率，并在查询时保持经典类型上的那种性能。

这个版本开始支持把 JSON 子列用作表的主键列：

```sql
CREATE TABLE T
(
    data JSON()
)
ORDER BY (data.a, data.b);
```

这意味着写入的 JSON 文档（在每个 [table part](https://clickhouse.com/docs/en/parts) 内部）在磁盘上是按被用作主键列的 JSON 子列[排序](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#data-is-stored-on-disk-ordered-by-primary-key-columns)存放的。此外，ClickHouse 还会为主键列自动创建 [primary index](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes) 文件，以[加速](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#the-primary-index-is-used-for-selecting-granules)那些按主键列过滤的查询：

![1_release_24_12.png](https://clickhouse.com/uploads/1_release_24_12_64853e1e91.png)

更进一步，只要主键列按基数升序排列，把 JSON 子列用作主键列就能让这些子列的 `*.bin` 数据文件获得[最优压缩率](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#optimal-compression-ratio-of-data-files)。

我们来看一个更具体的例子。

我们用一台 AWS EC2 `m6i.8xlarge` 实例作为测试机，32 个 vCPU、128 GiB 主内存，并用 [Bluesky 数据集作为测试数据](https://clickhouse.com/blog/building-a-medallion-architecture-for-bluesky-json-data-with-clickhouse)。

我们把 1 亿条 Bluesky 事件（每条事件一个 JSON 文档）加载到两张 ClickHouse 表中。

第一张表不使用任何 JSON 子列作主键：

```sql
CREATE TABLE bluesky_100m_raw
(
    data JSON()
)
ORDER BY ();
```

第二张表把一些 JSON 子列用作主键列（另外还可以给这些列加一些[类型提示](https://clickhouse.com/docs/en/sql-reference/data-types/newjson)，以消除查询中的一些类型转换）：

```sql
CREATE TABLE bluesky_100m_primary_key
(
    data JSON(
        kind LowCardinality(String),
        commit.operation LowCardinality(String),
        commit.collection LowCardinality(String),
        time_us UInt64
    )
)
ORDER BY (
    data.kind,
    data.commit.operation,
    data.commit.collection,
    fromUnixTimestamp64Micro(data.time_us)
);
```

两张表包含同样的 1 亿条 JSON 文档。

现在我们在没有主键的那张表上运行一条查询（「人们在 BlueSky 上什么时候拉黑别人」——改编自「人们什么时候使用 BlueSky？」这条可以在 [ClickHouse SQL playground 上运行](https://sql.clickhouse.com/?query_id=51KVUJ5FGJUQV9XU13JKL3&run_query=true&tab=charts)的查询）：

```sql
SELECT
    toHour(fromUnixTimestamp64Micro(data.time_us::UInt64)) AS hour_of_day,
    count() AS block_events
FROM bluesky_100m_raw
WHERE (data.kind = 'commit')
AND (data.commit.operation = 'create')
AND (data.commit.collection = 'app.bsky.graph.block')
GROUP BY hour_of_day
ORDER BY hour_of_day ASC;
```

```text
    ┌─hour_of_day─┬─block_events─┐
 1. │           0 │        89395 │
 2. │           1 │       143542 │
 3. │           2 │       154424 │
 4. │           3 │       162894 │
 5. │           4 │        65893 │
 6. │           5 │        39556 │
 7. │           6 │        34359 │
 8. │           7 │        35230 │
 9. │           8 │        30812 │
10. │           9 │        35620 │
11. │          10 │        31094 │
12. │          16 │        33359 │
13. │          17 │        65555 │
14. │          18 │        65135 │
15. │          19 │        65775 │
16. │          20 │        70096 │
17. │          21 │        65640 │
18. │          22 │        75840 │
19. │          23 │       143024 │
    └─────────────┴──────────────┘

19 rows in set. Elapsed: 0.607 sec. Processed 100.00 million rows, 10.21 GB (164.83 million rows/s., 16.83 GB/s.)
Peak memory usage: 337.52 MiB.

```

我们在有主键的那张表上运行同一条查询（注意查询过滤的是主键列的一个前缀）：

```sql
SELECT
    toHour(fromUnixTimestamp64Micro(data.time_us)) AS hour_of_day,
    count() AS block_events
FROM bluesky_100m_primary_key
WHERE (data.kind = 'commit')
AND (data.commit.operation = 'create')
AND (data.commit.collection = 'app.bsky.graph.block')
GROUP BY hour_of_day
ORDER BY hour_of_day ASC;
```

```text
    ┌─hour_of_day─┬─block_events─┐
 1. │           0 │        89395 │
 2. │           1 │       143542 │
 3. │           2 │       154424 │
 4. │           3 │       162894 │
 5. │           4 │        65893 │
 6. │           5 │        39556 │
 7. │           6 │        34359 │
 8. │           7 │        35230 │
 9. │           8 │        30812 │
10. │           9 │        35620 │
11. │          10 │        31094 │
12. │          16 │        33359 │
13. │          17 │        65555 │
14. │          18 │        65135 │
15. │          19 │        65775 │
16. │          20 │        70096 │
17. │          21 │        65640 │
18. │          22 │        75840 │
19. │          23 │       143024 │
    └─────────────┴──────────────┘

19 rows in set. Elapsed: 0.011 sec. Processed 1.47 million rows, 16.16 MB (129.69 million rows/s., 1.43 GB/s.)
Peak memory usage: 2.18 MiB.
```

效果惊人：查询快了 50 倍，内存占用少了 150 倍。

> 💡 **译注**：这里发生的关键变化不是「JSON 变快了」，而是**「JSON 第一次能被主键裁剪」**。此前 `data JSON()` 整列对外看起来是一个整体，`ORDER BY` 只能作用在整列上（甚至只能 `ORDER BY ()`），于是查询里再怎么过滤 `data.kind`，执行器也只能全量扫完再筛——这就是 0.607 s 那条路径。把子列纳入排序键后，每个 part 内部物理上已按 `kind → operation → collection → time` 有序，主键索引能直接跳过绝大多数 granule，扫 100M 行变成扫 1.47M 行。要让这个收益真正兑现，条件很硬：查询必须过滤**排序键的前缀**，且子列基础的基数要按从小到大排（低基数字段在前，扫描时能更快把值域收窄）。

## Iceberg REST catalog 与 schema evolution 支持

### 由 Daniil Ivanik 和 Kseniia Sumarokova 贡献

这个版本引入了对查询 [Apache Iceberg REST catalog](https://iceberg.apache.org/concepts/catalog/) 的支持。目前支持 Unity 和 Polaris 两种 catalog。我们先使用 [Iceberg 表引擎](https://clickhouse.com/docs/en/engines/table-engines/integrations/iceberg)创建一张表：

```
CREATE TABLE unity_demo
ENGINE = Iceberg('https://dbc-55555555-5555.cloud.databricks.com/api/2.1/unity-catalog/iceberg')
SETTINGS
  catalog_type = 'rest',
  catalog_credential = 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee:...',
  warehouse = 'unity',
  oauth_server_uri = 'https://dbc-55555555-5555.cloud.databricks.com/oidc/v1/token',
  auth_scope = 'all-apis,sql';
```

然后就可以查询 catalog 底层表中的数据：

```

SHOW TABLES FROM unity_demo;
SELECT * unity_demo."webinar.test";
```

Iceberg 表函数支持 schema evolution，包括随时间新增或删除的列、重命名的列，以及基础类型之间变更的数据类型。

## 并行 hash join 默认化的实际效果

### 由 Nikita Taranov 贡献

[每一次](https://clickhouse.com/blog/clickhouse-release-24-05#cross-join-improvements) ClickHouse 版本发布都会带来 JOIN 改进，而既然这是我们的圣诞特别版，那它自然装满了整整一雪橇的 JOIN 增强！✨

在 [24.11 的发布文章](https://clickhouse.com/blog/clickhouse-release-24-11#parallel-hash-join-is-the-default-join-strategy)中，我们简单提到过[并行 hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#parallel-hash-join) 现在已是 ClickHouse 的[默认 join 策略](https://clickhouse.com/docs/en/operations/settings/settings#join_algorithm)。这篇文章里，我们用一个具体例子来展示这一变更带来的性能提升。

我们使用一台 AWS EC2 m6i.8xlarge 实例作为测试机，32 个 vCPU、128 GiB 主内存。

我们用 scaling factor 为 100 的 [TPC-H 数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/tpch)作为表 join 的测试数据，也就是说所有表中存储的数据总量是 100 GB。
我们[按照文档里的说明](https://clickhouse.com/docs/en/getting-started/example-datasets/tpch#data-generation-and-import)创建并加载了 8 张表（模拟一个批发供应商的数据仓库）。

现在，我们用 ClickHouse 之前的默认 join 策略——[hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#hash-join)——来运行 [TPC-H 标准基准查询集](https://clickhouse.com/docs/en/getting-started/example-datasets/tpch#queries)中的第 3 号查询：

```sql
SELECT
    l_orderkey,
    sum(l_extendedprice * (1 - l_discount)) AS revenue,
    o_orderdate,
    o_shippriority
FROM
    customer,
    orders,
    lineitem
WHERE
    c_mktsegment = 'BUILDING'
    AND c_custkey = o_custkey
    AND l_orderkey = o_orderkey
    AND o_orderdate < DATE '1995-03-15'
    AND l_shipdate > DATE '1995-03-15'
GROUP BY
    l_orderkey,
    o_orderdate,
    o_shippriority
ORDER BY
    revenue DESC,
    o_orderdate
FORMAT Null
SETTINGS join_algorithm='hash';
```

```
0 rows in set. Elapsed: 38.305 sec. Processed 765.04 million rows, 15.03 GB (19.97 million rows/s., 392.40 MB/s.)
Peak memory usage: 25.42 GiB.
```

接下来，我们用 ClickHouse 新的默认 join 策略——[并行 hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#parallel-hash-join)——运行同一条查询：

```sql
SELECT
    l_orderkey,
    sum(l_extendedprice * (1 - l_discount)) AS revenue,
    o_orderdate,
    o_shippriority
FROM
    customer,
    orders,
    lineitem
WHERE
    c_mktsegment = 'BUILDING'
    AND c_custkey = o_custkey
    AND l_orderkey = o_orderkey
    AND o_orderdate < DATE '1995-03-15'
    AND l_shipdate > DATE '1995-03-15'
GROUP BY
    l_orderkey,
    o_orderdate,
    o_shippriority
ORDER BY
    revenue DESC,
    o_orderdate
FORMAT Null
SETTINGS join_algorithm='default';
```

```
0 rows in set. Elapsed: 5.099 sec. Processed 765.04 million rows, 15.03 GB (150.04 million rows/s., 2.95 GB/s.)
Peak memory usage: 29.65 GiB.
```

使用并行 hash join 后，这条查询大约快了 8 倍。

## 自动 JOIN 重排序

### 由 Vladimir Cherkasov 贡献

我们圣诞版的下一个 JOIN 改进是自动 join 重排序。

提醒一下，ClickHouse [最快的](https://clickhouse.com/blog/clickhouse-fully-supports-joins-how-to-choose-the-right-algorithm-part5#imdb-large-join-runs) join 算法（包括它新的默认算法[并行 hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#parallel-hash-join)）都基于内存中的哈希表，工作方式分两步：① 先把 join 查询右侧表的数据加载进哈希表（这也叫 build 阶段），② 然后流式读取左侧表的数据，通过查哈希表完成 join（这叫 scan 阶段）：

![2_release_24_12.png](https://clickhouse.com/uploads/2_release_24_12_a52f673ebf.png)

注意，由于 ClickHouse 会取右侧表并在内存中为其数据建哈希表，把**较小的表放在 JOIN 右侧**更省内存，而且通常快得多。

类似地，ClickHouse 另外那些不受内存限制、基于外部排序的 [join 算法](https://clickhouse.com/blog/clickhouse-fully-supports-joins-how-to-choose-the-right-algorithm-part5#overview-of-clickhouse-join-algorithms)（比如 [partial merge join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-full-sort-partial-merge-part3#partial-merge-join)）也有 build 和 scan 两个阶段。例如 partial merge join 会先构建右表的有序版本，再扫描左表。因此把较小的表放在 JOIN 右侧通常快得多。

现在 ClickHouse 不再总是用 join 的右表做 build 阶段，而是新增了一个设置——[query\_plan\_join\_swap\_table](https://clickhouse.com/docs/en/operations/settings/settings#query_plan_join_swap_table) ——来决定应该用哪一侧作为 build 表。可选值有：

* `auto`（默认值）：在这个模式下，ClickHouse 会尝试选择行数最少的表做 build 阶段。几乎对每个 join 查询都有利。
* `false`：从不交换表（右表是 build 表）。
* `true`：总是交换表（左表是 build 表）。

我们将用另一条针对 TPC-H 表的查询来演示新设置 `query_plan_join_swap_table` 的 `auto` 模式（建表和加载的说明、以及测试硬件信息见上一节），这条查询 join `lineitem` 和 `part` 两张表。

首先，我们查一下这两张表的大小：

```sql
SELECT
    table,
    formatReadableQuantity(sum(rows)) AS rows,
    formatReadableSize(sum(bytes_on_disk)) AS size_on_disk
FROM system.parts
WHERE active AND (table IN ['lineitem', 'part'])
GROUP BY table
ORDER BY table ASC;
```

```
   ┌─table────┬─rows───────────┬─size_on_disk─┐
1. │ lineitem │ 600.04 million │ 26.69 GiB    │
2. │ part     │ 20.00 million  │ 896.47 MiB   │
   └──────────┴────────────────┴──────────────┘
```

可以看到，`lineitem` 表比 `part` 表大得多。

接下来这条查询 join `lineitem` 和 `part`，并且把大得多的 `lineitem` 表放在 join 右侧：

```sql
SELECT 100.00 * sum(
  CASE
  WHEN p_type LIKE 'PROMO%'
  THEN l_extendedprice * (1 - l_discount)
  ELSE 0 END) / sum(l_extendedprice * (1 - l_discount)) AS promo_revenue
FROM part, lineitem
WHERE l_partkey = p_partkey;
```

我们把新设置 `query_plan_join_swap_table` 设为 `false` 来跑这条查询，意味着照旧用右表做 build 表，于是 ClickHouse 先把非常大的 `lineitem` 表的数据加载进主内存（由于[并行 hash join 是默认 join 算法](https://clickhouse.com/blog/clickhouse-release-24-11#parallel-hash-join-is-the-default-join-strategy)，会并行装入多个哈希表）：

```sql
SELECT 100.00 * sum(
  CASE
  WHEN p_type LIKE 'PROMO%'
  THEN l_extendedprice * (1 - l_discount)
  ELSE 0 END) / sum(l_extendedprice * (1 - l_discount)) AS promo_revenue
FROM part, lineitem
WHERE l_partkey = p_partkey
SETTINGS query_plan_join_swap_table='false';
```

```
   ┌──────promo_revenue─┐
1. │ 16.650141208349083 │
   └────────────────────┘

1 row in set. Elapsed: 55.687 sec. Processed 620.04 million rows, 12.67 GB (11.13 million rows/s., 227.57 MB/s.)
Peak memory usage: 24.39 GiB.
```

接下来，我们把新设置 `query_plan_join_swap_table` 设为 `auto`（默认值）来跑同一条查询。现在 ClickHouse 会用表大小的估算值来决定哪一侧应该做 build 表。于是 ClickHouse 先把小得多的 `part` 表的数据加载进主内存的哈希表，然后再流式扫描并 join `lineitem` 表的数据：

```sql
SELECT 100.00 * sum(
  CASE
  WHEN p_type LIKE 'PROMO%'
  THEN l_extendedprice * (1 - l_discount)
  ELSE 0 END) / sum(l_extendedprice * (1 - l_discount)) AS promo_revenue
FROM part, lineitem
WHERE l_partkey = p_partkey
SETTINGS query_plan_join_swap_table='auto';
```

```
   ┌──────promo_revenue─┐
1. │ 16.650141208349083 │
   └────────────────────┘

1 row in set. Elapsed: 9.447 sec. Processed 620.04 million rows, 12.67 GB (65.63 million rows/s., 1.34 GB/s.)
Peak memory usage: 4.72 GiB.
```

可以看到，这条查询快了 5 倍以上，内存占用也少了 5 倍。

> 💡 **译注**：`auto` 之所以能带来 5 倍收益，是因为 join 的代价几乎完全被 build 侧决定——build 侧的数据要整份装进内存并建哈希表，scan 侧则是流式流过、内存占用恒定。所以把 600M 行的 `lineitem` 从 build 侧换到 scan 侧，等于把「24 GiB 哈希表」换成「896 MiB 哈希表 + 流式扫描 600M 行」。这也解释了为什么它只在「两侧规模悬殊」时才有效：如果两张表差不多大，交换与否只影响常数，却可能因为统计信息不准而误判，反而更慢。要稳定复现这种收益，得保证表统计信息（`system.parts` 的 `rows`）是新鲜的，做过大批量删除或 mutation 之后最好重算。

## JOIN 表达式的优化

### 由 János Benjamin Antal 贡献

对于带有一串由 `OR` 分隔的条件的 join，如下面这个抽象示例……

```sql
JOIN ... ON (a=b AND x) OR (a=b AND y) OR (a=b AND z)
```

……ClickHouse 会为每个条件各建一个哈希表（在使用[基于哈希表的 join 算法](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2)之一时）。

要减少哈希表数量、并支持更好的谓词下推，一个办法是从上例 JOIN 的 ON 子句中提取公共表达式：

```sql
JOIN ...ON a=b AND (x OR y OR z)
```

这个行为可以通过把新设置 `optimize_extract_common_expressions` 设为 `1` 来启用。由于这个设置目前还是实验性的，默认值是 `0`。

我们用另一条针对 TPC-H 表的查询来演示这个新设置（建表与加载的说明、以及所用硬件信息见上一节）。

我们运行下面这条带有一串由 `OR` 分隔的条件的 join 查询，把 `optimize_extract_common_expressions` 设为 `0`（即禁用该设置）：

```sql
SELECT
  sum(l_extendedprice * (1 - l_discount)) AS revenue
FROM
  lineitem, part
WHERE
(
        p_partkey = l_partkey
    AND p_brand = 'Brand#12'
    AND p_container in ('SM CASE', 'SM BOX','SM PACK', 'SM PKG')
    AND l_quantity >= 1 AND l_quantity <= 1 + 10
    AND p_size BETWEEN 1 AND 5
    AND l_shipmode in ('AIR', 'AIR REG')
    AND l_shipinstruct = 'DELIVER IN PERSON'
)
OR
(
        p_partkey = l_partkey
    AND p_brand = 'Brand#23'
    AND p_container in ('MED BAG', 'MED BOX', 'MED PKG', 'MED PACK')
    AND l_quantity >= 10 AND l_quantity <= 10 + 10
    AND p_size BETWEEN 1 AND 10
    AND l_shipmode in ('AIR', 'AIR REG')
    AND l_shipinstruct = 'DELIVER IN PERSON'
)
OR
(
        p_partkey = l_partkey
    AND p_brand = 'Brand#34'
    AND p_container in ('LG CASE', 'LG BOX', 'LG PACK', 'LG PKG')
    AND l_quantity >= 20 AND l_quantity <= 20 + 10
    AND p_size BETWEEN 1 AND 15
    AND l_shipmode in ('AIR', 'AIR REG')
    AND l_shipinstruct = 'DELIVER IN PERSON'
)
SETTINGS optimize_extract_common_expressions = 0;
```

在我们的测试机上，这条查询跑了 30 分钟才到 3% 的进度……因此我们中止了它，改为在启用 `optimize_extract_common_expressions` 设置的情况下运行同一条查询：

```sql
SELECT
  sum(l_extendedprice * (1 - l_discount)) AS revenue
FROM
  lineitem, part
WHERE
(
        p_partkey = l_partkey
    AND p_brand = 'Brand#12'
    AND p_container in ('SM CASE', 'SM BOX','SM PACK', 'SM PKG')
    AND l_quantity >= 1 AND l_quantity <= 1 + 10
    AND p_size BETWEEN 1 AND 5
    AND l_shipmode in ('AIR', 'AIR REG')
    AND l_shipinstruct = 'DELIVER IN PERSON'
)
OR
(
        p_partkey = l_partkey
    AND p_brand = 'Brand#23'
    AND p_container in ('MED BAG', 'MED BOX', 'MED PKG', 'MED PACK')
    AND l_quantity >= 10 AND l_quantity <= 10 + 10
    AND p_size BETWEEN 1 AND 10
    AND l_shipmode in ('AIR', 'AIR REG')
    AND l_shipinstruct = 'DELIVER IN PERSON'
)
OR
(
        p_partkey = l_partkey
    AND p_brand = 'Brand#34'
    AND p_container in ('LG CASE', 'LG BOX', 'LG PACK', 'LG PKG')
    AND l_quantity >= 20 AND l_quantity <= 20 + 10
    AND p_size BETWEEN 1 AND 15
    AND l_shipmode in ('AIR', 'AIR REG')
    AND l_shipinstruct = 'DELIVER IN PERSON'
)
SETTINGS optimize_extract_common_expressions = 1;
```

```
   ┌───────revenue─┐
1. │ 298937728.882 │ -- 298.94 million
   └───────────────┘

1 row in set. Elapsed: 3.021 sec. Processed 620.04 million rows, 38.21 GB (205.24 million rows/s., 12.65 GB/s.)
Peak memory usage: 2.79 GiB.
```

现在查询 3 秒钟就返回了结果。

> 💡 **译注**：`(a=b AND x) OR (a=b AND y) OR (a=b AND z)` 这种写法在逻辑上等价于 `a=b AND (x OR y OR z)`，但**对执行器不等价**：前者要求为每个 `OR` 分支各建一个哈希表、各扫一遍右表，三份哈希表并存；后者只建一份，公因子 `a=b` 还能被下推到 join 之前，让 `x / y / z` 变成对单表数据的过滤。所以「跑了 30 分钟只到 3%」不是慢，是哈希表数量和右表扫描次数都翻了 3 倍，属于复杂度级差异。这个优化之所以默认关闭，是因为提取公因子依赖表达式等价性的判断，遇到带副作用的函数、`NULL` 语义敏感的比较、或类型不一致的隐式转换时可能误判——等自动等价性判定积累到足够信心再默认开。

## 默认支持非等值 JOIN

### 由 Vladimir Cherkasov 贡献

从 24.05 版本起，ClickHouse [对 JOIN 的 ON 子句中的非等值条件](https://clickhouse.com/blog/clickhouse-release-24-05#non-equal-join)提供了实验性支持：

```sql
-- Equi join
SELECT t1.*, t2.* FROM t1 JOIN t2 ON t1.key = t2.key;

-- Non-equi joins
SELECT t1.*, t2.* FROM t1 JOIN t2 ON t1.key != t2.key;
SELECT t1.*, t2.* FROM t1 JOIN t2 ON t1.key > t2.key

```

在当前版本中，这项支持不再处于实验阶段，并且默认启用。

敬请期待今年接下来的版本，[正如承诺的那样](https://clickhouse.com/blog/clickhouse-release-24-05#cross-join-improvements)，会带来更多 JOIN 改进！

---

## 总结

- **JOIN 的三处改动各管一件事**：`query_plan_join_swap_table=auto` 决定「谁进内存」（小表进，快 5 倍、省 5 倍内存）；`optimize_extract_common_expressions` 决定「建几个哈希表」（提取公因子，把 3 份合成 1 份，30 分钟→3 秒）；并行 hash join 默认化决定「建表能否并行」（快 8 倍）。三者互不替代，值得分别评估。
- **`auto` 依赖表统计信息**：它按估算的行数选 build 侧，统计不准时会选错。大批量删除、mutation 之后要留意 `system.parts` 的数据是否仍然可信。
- **JSON 子列做主键是「半结构化 + 索引」的转折点**：50 倍加速的前提是查询过滤排序键前缀，且子列基数按升序排布；不符合这个前提时，主键只会增加写放大而不带来查询收益。
- **`optimize_extract_common_expressions` 仍是实验性（默认 0）**：公因子提取依赖表达式等价性判定，遇到有副作用的函数或 NULL 语义敏感的情况要自己先验证。
- **Enum 的易用性改进以放宽类型检查为代价**：`LIKE` / `IN` 现在能作用于 Enum 标签，但这会把整数比较退化成字符串比较，高频过滤路径上应改用等值匹配。
- **`allow_experimental_reverse_key` 还带 experimental 前缀**：降序排序键适合 Top N 时序查询，但排序键一旦改变会触发已有数据重写，生产表上先在小表验证。
