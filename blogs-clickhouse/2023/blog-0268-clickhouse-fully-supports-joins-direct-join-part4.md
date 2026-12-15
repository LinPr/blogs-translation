# ClickHouse 连接算法内幕 —— Direct Join

> 原文标题：ClickHouse Joins Under the Hood - Direct Join
> 原文链接：https://clickhouse.com/blog/clickhouse-fully-supports-joins-direct-join-part4
> 发布日期：2023-06-07
> 原文作者：Tom Schreiber

---

## 核心要点

- **Direct join** 是 ClickHouse 六种 join 算法里最快的一种，前提是右表的底层存储支持**低延迟 key-value 请求**。满足这个条件的引擎有三个：`Join`、`EmbeddedRocksDB` 和 `Dictionary`。
- 它只支持 **LEFT ANY** 一种 join 类型，且 join key 必须与被引用的 key-value 存储的 key 属性一致。
- 因为右表数据**已经在内存里**（字典布局），direct join 不需要 build 阶段：查询计划里出现的是 `FilledJoin` 而不是 `JOIN FillRightFirst`。
- 字典布局决定性能：`flat` 用数组下标做 `O(1)` 查找，`hashed` 用哈希表。同样数据下 `flat` 比 `hashed` 快 **~2.5 倍**，实测 0.044 秒 vs 0.113 秒。
- 与哈希类算法对比，在 3000 万 vs 1 亿行的同一查询上：`flat` 字典的 direct join（0.044 秒）比 `parallel_hash`（0.690 秒）快 **~15 倍**，比 `hash`（1.133 秒）快 **~25 倍**，且峰值内存低得多。
- 注意内存统计口径：`query_log.memory_usage` **不含字典自身占用的内存**，做公平比较时必须加上 `system.dictionaries.bytes_allocated`。

## 导读

这是 ClickHouse join 算法系列六篇中的第四篇，讲的是其中最快的那一个。前三篇已经把六种算法的全景、三种基于哈希表的、以及两种基于外部排序的都讲完了，这一篇处理剩下的 direct join：它之所以快，不是因为算法更聪明，而是因为它**跳过了「把右表加载进内存」这一步**——前提是右表本身就是一个常驻内存的 key-value 结构，也就是字典。文章用一个 IMDb 的 actors/roles 数据集实测了四种组合（hash、parallel_hash、hashed 字典、flat 字典），并顺带解释为什么 flat 布局能得到 `O(1)` 查找、为什么字典会对 key 做去重、以及为什么用字典意味着你实际得到的是 `LEFT ANY JOIN`。读完你会知道在什么条件下该把右表换成字典，以及比较内存时那个容易被忽略的统计口径问题。

![header.png](https://clickhouse.com/uploads/header_5a87a1a6dd.png)

本文是一个系列的一部分：

* [ClickHouse 支持的 Join 类型](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1)
* [ClickHouse 连接算法内幕 —— Hash Join、Parallel Hash Join、Grace Hash Join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2)
* [ClickHouse 连接算法内幕 —— 全排序归并连接、部分归并连接](https://clickhouse.com/blog/clickhouse-fully-supports-joins-full-sort-partial-merge-part3)
* [如何选择合适的 Join 算法](https://clickhouse.com/blog/clickhouse-fully-supports-joins-how-to-choose-the-right-algorithm-part5)

本文完成我们对 ClickHouse 六种 join 算法的探索。作为提醒：这些算法决定了 join 查询如何被规划与执行。ClickHouse 可以配置为根据资源可用性与使用情况[自适应地](https://clickhouse.com/docs/en/about-us/distinctive-features#adaptive-join-algorithm)选择并在运行时动态切换所用的 join 算法。不过 ClickHouse 也允许用户自己[指定](https://clickhouse.com/docs/en/operations/settings/settings#settings-join_algorithm)想要的算法。下面这张图按相对内存消耗与执行时间概览了这些算法：

![algorithms.png](https://clickhouse.com/uploads/algorithms_199193002c.png)

在[第二篇](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2)文章里，我们详细描述并[对比](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2#summary)了上图中三个基于内存[哈希表](https://clickhouse.com/blog/hash-tables-in-clickhouse-and-zero-cost-abstractions)的 join 算法：

* [Hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2#hash-join)
* [Parallel hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2#parallel-hash-join)
* [Grace hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2)

作为提醒：**Hash join** 与 **parallel hash join** 很快但受内存约束。右表被连接的数据必须能放进内存。**Grace hash join** 是前者不受内存约束的版本，它把数据临时溢写到磁盘，且不需要对数据做任何排序。这克服了其他溢写磁盘且需要预先排序的 join 算法的一部分性能难题。

在[第三篇](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part3)文章里，我们探索并[对比](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part3#summary)了上图中两个基于[外部排序](https://en.wikipedia.org/wiki/External_sorting)的算法：

* [全排序归并连接](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part3#full-sorting-merge-join)
* [部分归并连接](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part3#partial-merge-join)

作为提醒：**全排序归并连接**不受内存约束，基于内存排序或外部排序，并且能利用被连接表的[物理行序](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#data-is-stored-on-disk-ordered-by-primary-key-columns)来跳过排序阶段。这种情况下它的 join 性能可以与上图中某些[哈希 join 算法](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2)竞争，同时通常显著少用主内存。**部分归并连接**针对大表 join 时的内存最小化做了优化，且总是先通过外部排序把右表完整排序。左表也总是被排序，以块为单位在内存中完成。如果左表的物理行序与 join key 的排序顺序一致，匹配过程会更高效。

我们把最好的留到了最后，本文用上图中 ClickHouse 最快的 join 算法收尾：

* Direct join

当右表的底层[存储](https://clickhouse.com/docs/en/engines/table-engines)支持低延迟的 [key-value](https://en.wikipedia.org/wiki/Key%E2%80%93value_database) 请求时，就可以使用 direct join 算法。尤其在右表很大时，direct join 能击败所有其他 ClickHouse join 算法，执行时间显著改善。

## 测试环境

我们使用与[第二篇](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2)相同的两张表和同一个 [ClickHouse Cloud](https://clickhouse.com/cloud) 服务实例。

所有示例查询运行都使用 [max_threads](https://clickhouse.com/docs/en/operations/settings/settings#settings-max_threads) 的默认设置。执行查询的节点有 30 个 CPU 核，因此 `max_threads` 默认为 30。对于所有[查询流水线](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#query-pipeline)可视化，为了保持简洁可读，我们通过设置 `max_threads = 2` 人为限制 ClickHouse 查询流水线内部的并行度。

## Direct Join

### 描述

当右表的底层存储支持低延迟的 key-value 请求时，就可以使用 direct join 算法。ClickHouse 有三个[表引擎](https://clickhouse.com/docs/en/engines/table-engines)提供这种能力：[Join](https://clickhouse.com/docs/en/engines/table-engines/special/join)（基本上就是一张预先算好的[哈希表](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2#hash-join)）、[EmbeddedRocksDB](https://clickhouse.com/docs/en/engines/table-engines/integrations/embedded-rocksdb) 和 [Dictionary](https://clickhouse.com/docs/en/engines/table-engines/special/dictionary)。这里我们基于字典来描述 direct join 算法，但这三个引擎的机制是相同的。

[字典](https://clickhouse.com/docs/en/sql-reference/dictionaries)是 ClickHouse 的一个[关键特性](https://clickhouse.com/blog/faster-queries-dictionaries-clickhouse)，它以内存中的 [key-value](https://en.wikipedia.org/wiki/Key%E2%80%93value_database) 形式表示来自各种内部与外部[数据源](https://clickhouse.com/docs/en/sql-reference/dictionaries#dictionary-sources)的数据，针对超低延迟的查找查询做了优化。

这在很多场景下很方便，例如在不拖慢摄取流程的前提下对流式摄入的数据做即时富化，以及整体提升查询性能——JOIN 尤其受益。

下面我们画出 direct join 算法的[查询流水线](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#query-pipeline)：

![direct_1.png](https://clickhouse.com/uploads/direct_1_185d6c76d1.png)

direct join 算法要求右表由字典支撑，这样该表中待连接的数据已经以低延迟 key-value 数据结构的形式存在于内存中。然后 ① 左表的所有数据被 2 个流并行流式送入查询引擎（因为 `max_threads = 2`），这些行再被 ② 两个 join 阶段并行处理，通过查询右表底层字典完成连接。

### 支持的 join 类型

只支持 **LEFT ANY** 这一种 join [类型](https://clickhouse.com/docs/en/sql-reference/statements/select/join#supported-types-of-join)。注意 join key 需要匹配底层 key-value 存储的 key 属性。

### 示例

为了演示 direct join，我们得先创建一个字典。为此需要[选择](https://clickhouse.com/blog/faster-queries-dictionaries-clickhouse#choosing-a-layout)一种[布局](https://clickhouse.com/docs/en/sql-reference/dictionaries#ways-to-store-dictionaries-in-memory)，它决定字典内容如何存放在内存中。我们将使用 [flat](https://clickhouse.com/docs/en/sql-reference/dictionaries#flat) 选项，为了对比也使用 [hashed](https://clickhouse.com/docs/en/sql-reference/dictionaries#hashed) 布局。两种布局都要求 key 属性的数据类型与 [UInt64](https://clickhouse.com/docs/en/sql-reference/data-types/int-uint) 兼容。flat 布局在所有布局中性能最好，它分配一个内存[数组](https://en.wikipedia.org/wiki/Array_(data_structure))，其容量等于 key 属性的最大值。例如最大值是 10 万，数组就能容纳 10 万个条目。这种数据布局允许 `O(1)` [时间复杂度](https://en.wikipedia.org/wiki/Time_complexity)的极快 key-value 查找，因为只需要做一次简单的数组下标访问。下标就是传入的 key 值，该下标位置的条目包含对应的值。这非常适合我们的 actors 与 roles 数据——源表里 key 列（分别是 `id` 和 `actor_id`）的值是密集的、从 0 开始单调递增的，因此每个分配的数组条目都会被用到。而在 hashed 布局下，字典内容存在[哈希表](https://en.wikipedia.org/wiki/Hash_table)里。hashed 布局更通用，例如当 key 属性值不是从 0 开始的密集值时，不会浪费内存空间。但如我们后面会看到的，访问速度会慢 2–5 倍。

我们[创建](https://clickhouse.com/docs/en/sql-reference/statements/create/dictionary)一个使用 flat 布局的字典，把 roles 表的内容完整加载进内存以支持低延迟 key-value 查找。我们用 `actor_id` 作为 key 属性。注意我们用 `max_array_size` 设置来指定初始与最大数组大小（默认值 500,000 太小了）。同时通过把 `LIFETIME` 设为 0 禁用字典的[内容更新](https://clickhouse.com/blog/faster-queries-dictionaries-clickhouse)：

```sql
CREATE DICTIONARY imdb_large.roles_dict_flat
(
    created_at DateTime,
    actor_id   UInt32,
    movie_id   UInt32,
    role       String
)
PRIMARY KEY actor_id
SOURCE(CLICKHOUSE(db 'imdb_large' table 'roles'))
LIFETIME(0)
LAYOUT(FLAT(INITIAL_ARRAY_SIZE 1_000_000 MAX_ARRAY_SIZE 1_000_000));
```

接下来创建一个类似的字典，但使用 hashed 布局：

```sql
CREATE DICTIONARY imdb_large.roles_dict_hashed
(
    created_at DateTime,
    actor_id   UInt32,
    movie_id   UInt32,
    role       String
)
PRIMARY KEY actor_id
SOURCE(CLICKHOUSE(db 'imdb_large' table 'roles'))
LIFETIME(0)
LAYOUT(hashed());
```

注意在 [ClickHouse Cloud](https://clickhouse.com/cloud) 里，字典会自动在所有节点上创建。对 OSS 版本，只有使用 [Replicated](https://clickhouse.com/docs/en/engines/database-engines/replicated/) 数据库时才有这种行为。其他配置需要手动在所有节点上创建字典，或使用 [ON CLUSTER](https://clickhouse.com/docs/en/sql-reference/distributed-ddl) 子句。

我们查询[字典系统表](https://clickhouse.com/docs/en/operations/system-tables/dictionaries)来检查一些指标：

```sql
SELECT
    name,
    status,
    formatReadableSize(bytes_allocated) AS memory_allocated,
    formatReadableTimeDelta(loading_duration) AS loading_duration
FROM system.dictionaries
WHERE startsWith(name, 'roles_dict_')
ORDER BY name;


┌─name──────────────┬─status─┬─memory_allocated─┬─loading_duration─┐
│ roles_dict_flat   │ LOADED │ 1.52 GiB         │ 12 seconds       │
│ roles_dict_hashed │ LOADED │ 128.00 MiB       │ 6 seconds        │
└───────────────────┴────────┴──────────────────┴──────────────────┘
```

`loading_duration` 列显示把源表内容加载进字典内存布局花了多久。`status` 表示加载已完成。我们还能看到为字典分配了多少主内存。

用上面的字典 DDL 创建字典会自动创建一个由该字典支撑的、使用[字典表引擎](https://clickhouse.com/docs/en/engines/table-engines/special/dictionary)的表。我们通过查询 [tables](https://clickhouse.com/docs/en/operations/system-tables/tables) 系统表来确认：

```sql
SELECT
    name,
    engine
FROM system.tables
WHERE startsWith(name, 'roles_dict_')
ORDER BY name;


┌─name──────────────┬─engine─────┐
│ roles_dict_flat   │ Dictionary │
│ roles_dict_hashed │ Dictionary │
└───────────────────┴────────────┘
```

有了这样的表，字典就能当作一等表实体使用，直接用熟悉的 `SELECT` 子句读取数据。

注意与普通（[MergeTree 引擎家族](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family)）的 ClickHouse 表不同，字典里的 key 属性是（自动）唯一的。例如 roles 表里有很多行具有相同的 `actor_id` 值，因为一般来说一个演员有不止一个角色。当这些行以 `actor_id` 为 key 属性加载进字典时，相同 key 值的行会互相覆盖。实际上字典里只保留特定 `actor_id` 最后一次插入的那行数据。

我们可以通过从字典的 `roles` 源表和自动创建的字典表分别取 count 来验证：

```sql
SELECT formatReadableQuantity(count()) as count FROM roles;

┌─count──────────┐
│ 100.00 million │
└────────────────┘

SELECT formatReadableQuantity(count()) as count FROM roles_dict_flat;

┌─count────────┐
│ 1.00 million │
└──────────────┘
```

100 万正好是 `actors` 表里唯一演员的数量。也就是说 roles 字典里每个演员只保留了一个角色的数据：

```sql
SELECT formatReadableQuantity(count()) as count FROM actors;

┌─count────────┐
│ 1.00 million │
└──────────────┘
```

现在我们用这个字典，把 `roles` 表里的信息富化到 `actors` 表的行上。注意我们使用 [dictGet](https://clickhouse.com/docs/en/sql-reference/functions/ext-dict-functions#dictget-dictgetordefault-dictgetornull) 函数来做低延迟 key-value 查找。对 `actors` 表的每一行，我们用 `id` 列的值在字典里查一次，并以[元组](https://clickhouse.com/docs/en/sql-reference/data-types/tuple)形式请求 `created_at`、`movie_id` 和 `role`：

```sql
WITH T1 AS (
    SELECT
        id,
        first_name,
        last_name,
        gender,
        dictGet('roles_dict_flat', ('created_at', 'movie_id', 'role'), id) as t
    FROM actors)
SELECT
    id,
    first_name,
    last_name,
    gender,
    id AS actor_id,
    t.1 AS created_at,
    t.2 AS movie_id,
    t.3 AS role
FROM T1
LIMIT 1
FORMAT Vertical;

Row 1:
──────
id:         393216
first_name: Wissia
last_name:  Breitenreiter
gender:     F
actor_id:   393216
created_at: 2023-05-12 13:03:09
movie_id:   373614
role:       Gaston Binet

1 row in set. Elapsed: 0.019 sec. Processed 327.68 thousand rows, 12.74 MB (17.63 million rows/s., 685.25 MB/s.)
```

注意如果字典里没有某个演员 `id` 值对应的 key 条目，那么请求的属性会返回配置的[默认值](https://clickhouse.com/docs/en/sql-reference/statements/create/table#default-values)。另外如前面提到的，因为字典会基于 `actor_id` 列对加载的数据去重，实际只返回找到的第一个匹配。因此上面查询的行为等价于 [LEFT ANY JOIN](https://clickhouse.com/blog/clickhouse-fully-supports-joins#left--right--inner-any-join)。

在 ClickHouse 里还有一种更简单、更紧凑的方式来表达上面的查询。我们前面展示过，创建了某个名字的字典之后，ClickHouse 会自动创建一个同名表，由字典表引擎支撑。这张表让我们可以用 `direct` join 算法的 join 查询表达与上面相同的逻辑：

```sql
SELECT *
FROM actors AS a
JOIN roles_dict_flat AS r ON a.id = r.actor_id
LIMIT 1
SETTINGS join_algorithm='direct'
FORMAT Vertical;


Row 1:
──────
id:         393216
first_name: Wissia
last_name:  Breitenreiter
gender:     F
actor_id:   393216
created_at: 2023-05-12 13:03:09
movie_id:   373614
role:       Gaston Binet

1 row in set. Elapsed: 0.023 sec. Processed 327.68 thousand rows, 12.74 MB (14.28 million rows/s., 555.30 MB/s.)
```

在内部，ClickHouse 通过对支撑右表的字典做高效 key-value 查找来实现这个 join。这与上面用 `dictGet` 函数做查找的查询类似。我们可以通过 [EXPLAIN PLAN](https://clickhouse.com/docs/en/sql-reference/statements/explain#explain-plan) 子句[审视查询计划](https://youtu.be/hP6G2Nlz_cA)来验证：

```sql
EXPLAIN PLAN
SELECT *
FROM actors AS a
JOIN roles_dict_flat AS r ON a.id = r.actor_id
SETTINGS join_algorithm='direct';


┌─explain───────────────────────────────────────────────┐
│ Expression ((Projection + Before ORDER BY))           │
│   FilledJoin (JOIN)                                   │
│     Expression ((Convert JOIN columns + Before JOIN)) │
│       ReadFromMergeTree (imdb_large.actors)           │
└───────────────────────────────────────────────────────┘
```

可以看到 ClickHouse 使用了一个特殊的 [FilledJoin](https://github.com/ClickHouse/ClickHouse/blob/23.4/src/Processors/QueryPlan/JoinStep.h#L44) 步骤，表示右表不需要做任何准备或加载——它的内容已经以极快的 key-value 查找数据结构形式存在于内存中。已就绪、正合适执行 join。

{{< figure src="/images/posts/clickhouse/blog-0268-clickhouse-fully-supports-joins-direct-join-part4/01-flow.svg" caption="direct join 的执行路径：左表数据被并行流式读入，两个 join 阶段直接对右表底层的字典做 key-value 查找，没有 build 阶段。" >}}

作为对比，我们可以审视同一个 join 查询改用哈希算法时的查询计划：

```sql
EXPLAIN PLAN
SELECT *
FROM actors AS a
JOIN roles AS r ON a.id = r.actor_id
SETTINGS join_algorithm='hash';

┌─explain──────────────────────────────────────────────────────────────────────────────────────┐
│ Expression ((Projection + Before ORDER BY))                                                  │
│   Join (JOIN FillRightFirst)                                                                 │
│     Expression (Before JOIN)                                                                 │
│       ReadFromMergeTree (imdb_large.actors)                                                  │
│     Expression ((Joined actions + (Rename joined columns + (Projection + Before ORDER BY)))) │
│       ReadFromMergeTree (imdb_large.roles)                                                   │
└──────────────────────────────────────────────────────────────────────────────────────────────
```

现在我们看到 `JOIN FillRightFirst` 步骤，表示右表数据会先被加载进内存（进哈希表），然后才能执行哈希 join。

现在我们来对比同一 join 查询在执行时间上的差异，分别使用

* [hash 算法](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2#hash-join)
* [parallel hash 算法](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2#parallel-hash-join)
* 右表由 hashed 布局字典支撑的 direct 算法
* 右表由 flat 布局字典支撑的 direct 算法

注意如前面所说，右表由字典支撑的 direct join 实际上是 [LEFT ANY JOIN](https://clickhouse.com/blog/clickhouse-fully-supports-joins#left--right--inner-any-join)。因此为了公平比较，哈希算法的查询运行也使用这种 join 类型。

我们运行 hash join：

```sql
SELECT *
FROM actors AS a
LEFT ANY JOIN roles AS r ON a.id = r.actor_id
SETTINGS join_algorithm='hash'
FORMAT Null;

0 rows in set. Elapsed: 1.133 sec. Processed 101.00 million rows, 3.67 GB (89.13 million rows/s., 3.24 GB/s.)
```

我们运行 parallel hash join：

```sql
SELECT *
FROM actors AS a
LEFT ANY JOIN roles AS r ON a.id = r.actor_id
SETTINGS join_algorithm='parallel_hash'
FORMAT Null;

0 rows in set. Elapsed: 0.690 sec. Processed 101.00 million rows, 3.67 GB (146.38 million rows/s., 5.31 GB/s.)
```

我们运行 direct join，右表的底层字典使用 hashed 内存布局：

```sql
SELECT *
FROM actors AS a
JOIN roles_dict_hashed AS r ON a.id = r.actor_id
SETTINGS join_algorithm='direct'
FORMAT Null;

0 rows in set. Elapsed: 0.113 sec. Processed 1.00 million rows, 38.87 MB (8.87 million rows/s., 344.76 MB/s.)
```

最后，我们运行 direct join，右表的底层字典使用 flat 内存布局：

```sql
SELECT *
FROM actors AS a
JOIN roles_dict_flat AS r ON a.id = r.actor_id
SETTINGS join_algorithm='direct'
FORMAT Null;

0 rows in set. Elapsed: 0.044 sec. Processed 1.00 million rows, 38.87 MB (22.97 million rows/s., 892.85 MB/s.)
```

现在看看最后四次查询运行的运行时统计：

```sql
SELECT
    query,
    query_duration_ms,
    (query_duration_ms / 1000)::String || ' s' AS query_duration_s,
    formatReadableSize(memory_usage) AS memory_usage,
    formatReadableQuantity(read_rows) AS read_rows,
    formatReadableSize(read_bytes) AS read_data
FROM clusterAllReplicas(default, system.query_log)
WHERE (type = 'QueryFinish') AND (hasAll(tables, ['imdb_large.actors', 'imdb_large.roles']) OR arrayExists(t -> startsWith(t, 'imdb_large.roles_dict_'), tables))
ORDER BY initial_query_start_time DESC
LIMIT 4
FORMAT Vertical;


Row 1:
──────
query:             SELECT *
                   FROM actors AS a
                   JOIN roles_dict_flat AS r ON a.id = r.actor_id
                   SETTINGS join_algorithm='direct'
                   FORMAT Null;
query_duration_ms: 44
query_duration_s:  0.044 s
memory_usage:      83.66 MiB
read_rows:         1.00 million
read_data:         37.07 MiB

Row 2:
──────
query:             SELECT *
                   FROM actors AS a
                   JOIN roles_dict_hashed AS r ON a.id = r.actor_id
                   SETTINGS join_algorithm='direct'
                   FORMAT Null;
query_duration_ms: 113
query_duration_s:  0.113 s
memory_usage:      102.90 MiB
read_rows:         1.00 million
read_data:         37.07 MiB

Row 3:
──────
query:             SELECT *
                   FROM actors AS a
                   LEFT ANY JOIN roles AS r ON a.id = r.actor_id
                   SETTINGS join_algorithm='parallel_hash'
                   FORMAT Null;
query_duration_ms: 689
query_duration_s:  0.689 s
memory_usage:      4.78 GiB
read_rows:         101.00 million
read_data:         3.41 GiB

Row 4:
──────
query:             SELECT *
                   FROM actors AS a
                   LEFT ANY JOIN roles AS r ON a.id = r.actor_id
                   SETTINGS join_algorithm='hash'
                   FORMAT Null;
query_duration_ms: 1084
query_duration_s:  1.084 s
memory_usage:      4.44 GiB
read_rows:         101.00 million
read_data:         3.41 GiB
```

Row 1 的 direct join 运行——右表由 flat 内存布局的字典支撑——比 Row 3 的 parallel hash join 快 **约 15 倍**，比 Row 4 的 hash join 快 **约 25 倍**，比 Row 2 中右表由 hashed 内存布局字典支撑的 direct join 快 **约 2.5 倍**。这确实很快！

主要原因在于右表的数据已经在内存中。相反，hash 与 parallel hash 算法需要先把数据加载进内存。此外如前面所说，flat 布局字典的内存数组允许 `O(1)` 时间复杂度的极快 key-value 查找，因为只需要做一次简单的数组下标访问。

注意 `query_log` 系统表的 [memory_usage](https://clickhouse.com/docs/en/operations/system-tables/query_log) 列**不包含**字典自身分配的内存。因此为了公平比较峰值内存消耗，我们需要加上字典系统表 [bytes_allocated](https://clickhouse.com/docs/en/operations/system-tables/dictionaries) 列中的对应值——见上面我们对那个系统表的查询。这件事我们在本文后面的总结部分做。你会看到，即使把字典的 `bytes_allocated` 加到 direct join 运行的 `memory_usage` 上，峰值内存消耗仍显著低于 hash 与 parallel hash join 运行。

### 查询流水线

我们来审视 `max_threads` 设为 2 时 direct join 查询的实际查询流水线：

```bash
clickhouse client --host ekyyw56ard.us-west-2.aws.clickhouse.cloud --secure --port 9440 --password <PASSWORD> --database=imdb_large --query "
EXPLAIN pipeline graph=1, compact=0
SELECT *
FROM actors AS a
JOIN roles_dict_flat AS r ON a.id = r.actor_id
SETTINGS max_threads = 2, join_algorithm = 'direct';" | dot -Tpdf > pipeline.pdf
```

我们用了与上面抽象图相同的圈号来标注流水线，稍微简化了主要阶段的名称，并加上了字典和左表，以便让两张图对齐：

![direct_2.png](https://clickhouse.com/uploads/direct_2_0ee044672d.png)

可以看到真实的查询流水线与我们上面的抽象版本一致。

## 小结

本文描述了 ClickHouse 最快的 join 算法：**Direct Join**。当右表的底层存储支持低延迟 key-value 请求时，这个算法就适用。尤其在右表很大时，direct join 能击败所有其他 ClickHouse join 算法，执行时间显著改善。

下图总结并对比了本文各次 join 查询运行的内存使用与执行时间。为此我们始终运行同一个查询、连接同一批数据，较大表在右侧，节点有 30 个 CPU 核（因此 `max_threads` 为 30）：

![direct_summary.png](https://clickhouse.com/uploads/direct_summary_39c0a5d248.png)

上图很清楚。`direct` join 快到极限。① 当右表由 `flat` 内存布局的字典支撑时，该算法比 `hash` join 快 **约 25 倍**，比 `parallel hash` 快 **约 15 倍**，比 ② 右表由 `hashed` 内存布局字典支撑的 direct join 快 **约 2.5 倍**。无论字典布局是哪种，整体峰值内存消耗（把字典的 [bytes_allocated](https://clickhouse.com/docs/en/operations/system-tables/dictionaries) 加到 direct join 运行的 [memory_usage](https://clickhouse.com/docs/en/operations/system-tables/query_log) 上）都低于哈希算法运行。

这就完成了我们对 6 种 ClickHouse join 算法的三部分深度探索。

在本系列的下一篇里，我们会总结并直接对比全部 6 种 ClickHouse join 算法。我们还会提供一份好用的决策树 + join 类型支持概览，供你判断哪种 join 算法最适合自己的具体场景。

敬请期待！

> 💡 **译注**：为什么 direct join 能快到这个程度，而又为什么它的适用范围这么窄？关键在于它把「join」这件事从「算法问题」降级成了「数据结构问题」。哈希 join 每次执行都要先付一笔 build 成本——把右表读出来、算哈希、装进哈希表，这笔成本与右表大小成正比，且每次查询都要重付。字典把这件事提前做完了：加载一次、常驻内存，之后每次 join 只是查表。代价是字典必须能装进内存、key 必须唯一（重复 key 会被覆盖，所以天然是 ANY 语义而不是 ALL）、而且不能像普通表那样参与谓词下推与过滤。所以判断标准不是「右表大不大」，而是「右表的 key 是否稳定、是否会被反复 join」——如果是，一次加载换来的收益会非常大；如果只是一次性的临时 join，反而是哈希算法更划算。

## 总结

- **Direct join 的本质是消除 build 阶段**：右表已以 key-value 结构常驻内存，查询计划里是 `FilledJoin`。这也解释了为什么它只支持 `LEFT ANY`——字典的 key 唯一性天然决定了「每条左行最多匹配一条右行」。
- **字典布局比算法更影响性能**：`flat` 用数组下标做 `O(1)` 查找，`hashed` 走哈希表，同一查询下 0.044 秒 vs 0.113 秒。`flat` 的前提是 key 为从 0 开始的密集整数，并把 `INITIAL_ARRAY_SIZE` / `MAX_ARRAY_SIZE` 设得足够大。
- **实测差距来自「要不要搬数据」**：hash 1.133 秒 / 4.44 GiB、parallel_hash 0.690 秒 / 4.78 GiB、hashed 字典 0.113 秒 / 102.90 MiB、flat 字典 0.044 秒 / 83.66 MiB。哈希类算法的耗时与内存几乎全部花在把 1 亿行右表装进内存这一步。
- **比较内存时要加上字典占用**：`query_log.memory_usage` 不含字典分配的内存，正确口径是 `memory_usage + system.dictionaries.bytes_allocated`。忽略这一点会得出「direct join 几乎不占内存」的错误结论。
- **适用边界**：字典必须能放进内存、key 必须唯一且稳定、join 类型受限。右表小且只 join 一次时，哈希算法更合适；右表大且被反复 join 时，direct join 的预加载成本才划得来。
