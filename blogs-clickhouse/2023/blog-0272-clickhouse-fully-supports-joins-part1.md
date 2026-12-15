# ClickHouse 支持的 JOIN 类型

> 原文标题：Join Types supported in ClickHouse
> 原文链接：https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1
> 发布日期：2023-03-02
> 原文作者：Tom Schreiber

---

## 核心要点

- ClickHouse **完整支持标准 SQL JOIN**：INNER、LEFT/RIGHT/FULL OUTER、CROSS 全都在，另外还提供 SEMI、ANTI、ANY、ASOF 四类面向分析与时序场景的扩展 JOIN。
- 执行一个 join 时有 **6 种算法**可选（`hash`、`parallel_hash`、`grace_hash`、`full_sorting_merge`、`partial_merge`、`direct`），也可以让查询规划器在运行时按资源占用自适应切换。
- **CROSS JOIN 会被自动改写**成 `ALL INNER JOIN`：只要 WHERE 里有连接表达式，ClickHouse 22.x/23.x 就会做这个重写，并显式补上 `ALL` 关键字以保住笛卡尔积语义。
- **ASOF JOIN 用 ON 做精确匹配、用 AND 做「最近一次」匹配**，2019 年由 Martijn Bakker 与 Artem Zuikov 贡献（PR #4774、#6211），能把时序对齐查询从自连接 + 窗口函数压缩成一条语句。
- 示例数据规模不大：`movies` 全表扫描 78.3 万行、21.5 MB，INNER JOIN 跑 **0.126 秒**，CROSS JOIN 改写后跑 **0.150 秒**。
- 目前的限制是：ClickHouse **还不支持 join key 完全不做精确匹配**的连接，ASOF JOIN 的 ON 子句里必须至少有一个等值条件。

## 导读

很多人以为 ClickHouse 不支持 join，只能靠宽表打天下——这篇是这个系列的第一篇，专门用来辟这个谣。它先解释为什么分析型数据库倾向于反规范化、什么情况下又不得不保留规范化表，然后把 ClickHouse 支持的 JOIN 类型逐个摆开：每种类型配一张 Venn 图、一段语义说明，以及可以直接在 playground 里复现的查询和真实执行耗时。除了标准 SQL 的那几种，重点在四个「分析型彩蛋」：SEMI/ANTI 用于存在性判断、ANY 用于去重式关联、ASOF 用于时序的最近邻对齐。读完你能准确判断手上这个查询该写哪种 JOIN，而不是一律 `LEFT JOIN` 了事。

---

## 本文是系列文章的一部分

- [ClickHouse Joins Under the Hood - Hash Join, Parallel Hash Join, Grace Hash Join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2)
- [ClickHouse Joins Under the Hood - Full Sorting Merge Join, Partial Merge Join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-full-sort-partial-merge-part3)
- [ClickHouse Joins Under the Hood - Direct Join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-direct-join-part4)
- [Choosing the Right Join Algorithm](https://clickhouse.com/blog/clickhouse-fully-supports-joins-how-to-choose-the-right-algorithm-part5)

![join-types.png](https://clickhouse.com/uploads/join_types_5ac2865246.png)

ClickHouse 是一个开源的列式 DBMS，为「在海量数据上做超低延迟分析查询」这类场景而构建和优化。要让分析型应用拿到最好的性能，通常的做法是把表合并起来，这个处理过程称为数据[反规范化](https://en.wikipedia.org/wiki/Denormalization)。打平后的宽表通过避开 join 来压低查询延迟，代价是 ETL 变得更复杂——只要换回的是亚秒级查询，这个交换一般都能接受。

但我们清楚，对某些工作负载（例如从传统数据仓库迁过来的那些），反规范化并不总是可行；而且分析查询所需的源数据里，有时必须有一部分保持[规范化](https://en.wikipedia.org/wiki/Database_normalization)状态。这些规范化表占用更少存储、在数据组合上更灵活，但对某些类型的分析来说，就要求在查询时做 join。

幸运的是，与一些误解相反：**ClickHouse 完整支持 join**。除了支持全部[标准 SQL JOIN 类型](https://en.wikipedia.org/wiki/Join_(SQL))，ClickHouse 还提供对分析型负载与时序分析有用的[额外 JOIN 类型](https://clickhouse.com/docs/en/sql-reference/statements/select/join/#supported-types-of-join)。你可以从 [6 种不同的算法](https://clickhouse.com/docs/en/operations/settings/settings#settings-join_algorithm)中挑选（本系列的后续文章会详细拆解）来执行 join，也可以交给查询规划器，让它在运行时根据资源的可用性与占用情况自适应选择并动态切换算法。

即使是大表之间的 join，在 ClickHouse 里也能拿到不错的性能，但恰恰是这个场景，目前仍要求用户针对自己的查询工作负载仔细选择并调优 join 算法。虽然我们[预期这块会越来越自动化](https://github.com/ClickHouse/ClickHouse/issues/44767)、越来越由启发式规则驱动，但这个系列文章的目的是把 ClickHouse 中 join 执行的内部机制讲透，好让你能针对应用中常见的查询优化 join。

本文我们用一个规范化的关系库示例 schema，来演示 ClickHouse 中可用的各种 join 类型。后续文章会深入 ClickHouse 里这 6 种 join 算法的内部；我们会看清 ClickHouse 如何把这些算法接到自己的[查询流水线（query pipeline）](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#query-pipeline)上，从而尽快执行各类 join。再往后会有一篇专门讲分布式 join。

## 测试数据与资源

我们用 Venn 图和示例查询，在来自 [relational dataset repository](https://relational.fit.cvut.cz/dataset/IMDb) 的规范化 [IMDB](https://en.wikipedia.org/wiki/IMDb) 数据集上，解释 ClickHouse 中可用的 join 类型。

建表与加载数据的说明在[这里](https://clickhouse.com/docs/en/integrations/dbt/dbt-setup/)。想复现查询的读者也可以直接用我们 [playground](https://sql.clickhouse.com?query_id=AACTS8ZBT3G7SSGN8ZJBJY) 里的这份数据集。

我们使用示例数据集中的 4 张表：

![imdb_schema.png](https://clickhouse.com/uploads/imdb_schema_918235cf83.png)

这 4 张表里的数据代表**电影（movies）**。一部电影可以有一个或多个**类型（genres）**。电影里的**角色（roles）**由**演员（actors）**扮演。上图里的箭头表示[外键到主键的关系](https://en.wikipedia.org/wiki/Foreign_key)，例如 genres 表某一行的 `movie_id` 列存的就是 movies 表某一行的 `id` 值。

movies 与 actors 之间是[多对多关系](https://en.wikipedia.org/wiki/Many-to-many_(data_model))。借助 roles 表，这个多对多关系被规范化成两个[一对多关系](https://en.wikipedia.org/wiki/One-to-many_(data_model))：roles 表的每一行都包含 movies 表与 actors 表中 `id` 列的值。

{{< figure src="/images/posts/clickhouse/blog-0272-clickhouse-fully-supports-joins-part1/01-schema.svg" caption="示例数据模型的连接关系：movies 是中心，genres 与 roles 都通过 movie_id 外键指回它；roles 同时带有 actor_id，把「电影 ↔ 演员」的多对多拆成两个一对多。" >}}


## ClickHouse 支持的 JOIN 类型

- [INNER JOIN](#inner-join)
- [OUTER JOIN](#left--right--full-outer-join)
- [CROSS JOIN](#cross-join)
- [SEMI JOIN](#left--right-semi-join)
- [ANTI JOIN](#left--right-anti-join)
- [ANY JOIN](#left--right--inner-any-join)
- [ASOF JOIN](#asof-join)

## INNER JOIN {#inner-join}

![inner_join.png](https://clickhouse.com/uploads/inner_join_3a7e3ab818.png)

对于每一对在 join key 上匹配的行，INNER JOIN 返回左表该行的列值，与右表该行的列值拼接后的结果。如果一行有多个匹配，那么所有匹配都会返回（也就是说，对 join key 匹配的行会产生[笛卡尔积](https://en.wikipedia.org/wiki/Cartesian_product)）。

下面这个查询把 movies 表和 genres 表连起来，找出每部电影的类型：

```sql
SELECT
    m.name AS name,
    g.genre AS genre
FROM movies AS m
INNER JOIN genres AS g ON m.id = g.movie_id
ORDER BY
    m.year DESC,
    m.name ASC,
    g.genre ASC
LIMIT 10;

┌─name───────────────────────────────────┬─genre─────┐
│ Harry Potter and the Half-Blood Prince │ Action    │
│ Harry Potter and the Half-Blood Prince │ Adventure │
│ Harry Potter and the Half-Blood Prince │ Family    │
│ Harry Potter and the Half-Blood Prince │ Fantasy   │
│ Harry Potter and the Half-Blood Prince │ Thriller  │
│ DragonBall Z                           │ Action    │
│ DragonBall Z                           │ Adventure │
│ DragonBall Z                           │ Comedy    │
│ DragonBall Z                           │ Fantasy   │
│ DragonBall Z                           │ Sci-Fi    │
└────────────────────────────────────────┴───────────┘

10 rows in set. Elapsed: 0.126 sec. Processed 783.39 thousand rows, 21.50 MB (6.24 million rows/s., 171.26 MB/s.)
```

注意 `INNER` 关键字可以省略。

INNER JOIN 的行为可以通过下面这些 join 类型来扩展或改变。

## (LEFT / RIGHT / FULL) OUTER JOIN {#left--right--full-outer-join}

![outer_join.png](https://clickhouse.com/uploads/outer_join_847744b478.png)

LEFT OUTER JOIN 的行为与 INNER JOIN 相同；此外，对于左表中没有匹配的行，ClickHouse 会返回右表各列的[默认值](https://clickhouse.com/docs/en/sql-reference/statements/create/table/#default-values)。

RIGHT OUTER JOIN 与之对称：它也返回右表中未匹配行的值，同时左表各列取默认值。

FULL OUTER JOIN 则是 LEFT 与 RIGHT OUTER JOIN 的组合：左表和右表里未匹配的行都会返回，对应另一侧的各列分别取默认值。

注意 ClickHouse 可以[配置](https://clickhouse.com/docs/en/operations/settings/settings#join_use_nulls)成返回 [NULL](https://clickhouse.com/docs/en/sql-reference/syntax/#null) 而不是默认值（不过出于[性能原因](https://clickhouse.com/docs/en/sql-reference/data-types/nullable/#storage-features)，不太推荐这么做）。

下面这个查询找出所有没有类型的电影：它取出 movies 表中在 genres 表里没有匹配的所有行，这些行在查询时会拿到 `movie_id` 列的默认值 0：

```sql
SELECT m.name
FROM movies AS m
LEFT JOIN genres AS g ON m.id = g.movie_id
WHERE g.movie_id = 0
ORDER BY
    m.year DESC,
    m.name ASC
LIMIT 10;

┌─name──────────────────────────────────────┐
│ """Pacific War, The"""                    │
│ """Turin 2006: XX Olympic Winter Games""" │
│ Arthur, the Movie                         │
│ Bridge to Terabithia                      │
│ Mars in Aries                             │
│ Master of Space and Time                  │
│ Ninth Life of Louis Drax, The             │
│ Paradox                                   │
│ Ratatouille                               │
│ """American Dad"""                        │
└───────────────────────────────────────────┘

10 rows in set. Elapsed: 0.092 sec. Processed 783.39 thousand rows, 15.42 MB (8.49 million rows/s., 167.10 MB/s.)
```

注意 `OUTER` 关键字可以省略。

## CROSS JOIN {#cross-join}

![cross_join.png](https://clickhouse.com/uploads/cross_join_b56f0c751c.png)

CROSS JOIN 不考虑 join key，直接产生两张表的完整笛卡尔积：左表的每一行与右表的每一行组合一次。

因此下面这个查询把 movies 表的每一行与 genres 表的每一行组合起来：

```sql
SELECT
    m.name,
    m.id,
    g.movie_id,
    g.genre
FROM movies AS m
CROSS JOIN genres AS g
LIMIT 10;

┌─name─┬─id─┬─movie_id─┬─genre───────┐
│ #28  │  0 │        1 │ Documentary │
│ #28  │  0 │        1 │ Short       │
│ #28  │  0 │        2 │ Comedy      │
│ #28  │  0 │        2 │ Crime       │
│ #28  │  0 │        5 │ Western     │
│ #28  │  0 │        6 │ Comedy      │
│ #28  │  0 │        6 │ Family      │
│ #28  │  0 │        8 │ Animation   │
│ #28  │  0 │        8 │ Comedy      │
│ #28  │  0 │        8 │ Short       │
└──────┴────┴──────────┴─────────────┘

10 rows in set. Elapsed: 0.024 sec. Processed 477.04 thousand rows, 10.22 MB (20.13 million rows/s., 431.36 MB/s.)
```

单看这个查询没什么意义，但它可以加上 WHERE 子句把匹配的行关联起来，从而复现 INNER join 的行为，找出每部电影的类型：

```sql
SELECT
    m.name AS name,
    g.genre AS genre
FROM movies AS m
CROSS JOIN genres AS g
WHERE m.id = g.movie_id
ORDER BY
    m.year DESC,
    m.name ASC,
    g.genre ASC
LIMIT 10;

┌─name───────────────────────────────────┬─genre─────┐
│ Harry Potter and the Half-Blood Prince │ Action    │
│ Harry Potter and the Half-Blood Prince │ Adventure │
│ Harry Potter and the Half-Blood Prince │ Family    │
│ Harry Potter and the Half-Blood Prince │ Fantasy   │
│ Harry Potter and the Half-Blood Prince │ Thriller  │
│ DragonBall Z                           │ Action    │
│ DragonBall Z                           │ Adventure │
│ DragonBall Z                           │ Comedy    │
│ DragonBall Z                           │ Fantasy   │
│ DragonBall Z                           │ Sci-Fi    │
└────────────────────────────────────────┴───────────┘

10 rows in set. Elapsed: 0.150 sec. Processed 783.39 thousand rows, 21.50 MB (5.23 million rows/s., 143.55 MB/s.)
```

CROSS JOIN 的另一种写法是在 FROM 子句里写多张表、用逗号分隔。

如果查询的 WHERE 部分出现了连接表达式，ClickHouse 会把 CROSS JOIN [重写](https://github.com/ClickHouse/ClickHouse/blob/23.2/src/Core/Settings.h#L896)成 INNER JOIN。

我们可以用 [EXPLAIN SYNTAX](https://clickhouse.com/docs/en/sql-reference/statements/explain/#explain-syntax) 对上面的示例查询验证这一点（它会返回查询在[执行](https://youtu.be/hP6G2Nlz_cA)之前被重写成的语法优化版本）：

```sql
EXPLAIN SYNTAX
SELECT
    m.name AS name,
    g.genre AS genre
FROM movies AS m
CROSS JOIN genres AS g
WHERE m.id = g.movie_id
ORDER BY
    m.year DESC,
    m.name ASC,
    g.genre ASC
LIMIT 10;

┌─explain─────────────────────────────────────┐
│ SELECT                                      │
│     name AS name,                           │
│     genre AS genre                          │
│ FROM movies AS m                            │
│ ALL INNER JOIN genres AS g ON id = movie_id │
│ WHERE id = movie_id                         │
│ ORDER BY                                    │
│     year DESC,                              │
│     name ASC,                               │
│     genre ASC                               │
│ LIMIT 10                                    │
└─────────────────────────────────────────────┘

11 rows in set. Elapsed: 0.077 sec.
```

在语法优化后的 CROSS JOIN 版本里，INNER JOIN 子句带了 `ALL` 关键字，这个关键字是被显式加进去的，为的是：即使被重写成 INNER JOIN（而 INNER JOIN 的笛卡尔积是可以通过 [`join_default_strictness`](https://clickhouse.com/docs/en/operations/settings/settings#settings-join_default_strictness) [关掉](https://clickhouse.com/docs/en/operations/settings/settings#settings-join_default_strictness)的），CROSS JOIN 的笛卡尔积语义也要保住。

> 💡 **译注**：为什么不直接保留 `CROSS JOIN`，或者写成普通 `INNER JOIN` 就完了？因为「严格度（strictness）」是独立于 join 类型的一个维度。`join_default_strictness` 可以被设成 `ANY`、`SEMI`、`ANTI`、`ASOF` 等值，一旦默认值不是 `ALL`，改写后的 `INNER JOIN` 就只返回每个 key 的第一个匹配，笛卡尔积会静默消失。而 `CROSS JOIN` 的语义要求「全都配上」，所以重写器必须显式钉住 `ALL`，让结果不随会话配置漂移。这也解释了 `ALL` 为什么是可选项：它本来就是用来覆盖默认严格度的开关。

又因为前面说过 RIGHT OUTER JOIN 里的 `OUTER` 关键字可以省略，而可选的 `ALL` 关键字可以加上，所以你写 `ALL RIGHT JOIN` 也完全能用（原文在这里玩了把 `all right` / `alright` 的双关）。

## (LEFT / RIGHT) SEMI JOIN {#left--right-semi-join}

![semi_join.png](https://clickhouse.com/uploads/semi_join_abb66358e8.png)

LEFT SEMI JOIN 返回左表中、在右表里至少有一个 join key 匹配的每一行的列值。只返回找到的第一个匹配（笛卡尔积被禁用）。

RIGHT SEMI JOIN 与之对称：返回右表中在左表里至少有一个匹配的所有行，同样只返回第一个找到的匹配。

下面这个查询找出 2023 年出演过电影的演员。注意如果换成普通的（INNER）join，同一个演员只要在 2023 年有多个角色就会重复出现多次：

```sql
SELECT
    a.first_name,
    a.last_name
FROM actors AS a
LEFT SEMI JOIN roles AS r ON a.id = r.actor_id
WHERE toYear(created_at) = '2023'
ORDER BY id ASC
LIMIT 10;

┌─first_name─┬─last_name──────────────┐
│ Michael    │ 'babeepower' Viera     │
│ Eloy       │ 'Chincheta'            │
│ Dieguito   │ 'El Cigala'            │
│ Antonio    │ 'El de Chipiona'       │
│ José       │ 'El Francés'           │
│ Félix      │ 'El Gato'              │
│ Marcial    │ 'El Jalisco'           │
│ José       │ 'El Morito'            │
│ Francisco  │ 'El Niño de la Manola' │
│ Víctor     │ 'El Payaso'            │
└────────────┴────────────────────────┘

10 rows in set. Elapsed: 0.151 sec. Processed 4.25 million rows, 56.23 MB (28.07 million rows/s., 371.48 MB/s.)
```

## (LEFT / RIGHT) ANTI JOIN {#left--right-anti-join}

![anti_join.png](https://clickhouse.com/uploads/anti_join_5a91c309ef.png)

LEFT ANTI JOIN 返回左表中所有**未匹配**行的列值。

类似地，RIGHT ANTI JOIN 返回右表中所有未匹配行的列值。

前面那个外连接示例查询还有另一种写法：用 anti join 找出数据集中没有类型的电影：

```sql
SELECT m.name
FROM movies AS m
LEFT ANTI JOIN genres AS g ON m.id = g.movie_id
ORDER BY
    year DESC,
    name ASC
LIMIT 10;

┌─name──────────────────────────────────────┐
│ """Pacific War, The"""                    │
│ """Turin 2006: XX Olympic Winter Games""" │
│ Arthur, the Movie                         │
│ Bridge to Terabithia                      │
│ Mars in Aries                             │
│ Master of Space and Time                  │
│ Ninth Life of Louis Drax, The             │
│ Paradox                                   │
│ Ratatouille                               │
│ """American Dad"""                        │
└───────────────────────────────────────────┘

10 rows in set. Elapsed: 0.077 sec. Processed 783.39 thousand rows, 15.42 MB (10.18 million rows/s., 200.47 MB/s.)
```

## (LEFT / RIGHT / INNER) ANY JOIN {#left--right--inner-any-join}

![any_join.png](https://clickhouse.com/uploads/any_join_141ebcdad4.png)

LEFT ANY JOIN 是 LEFT OUTER JOIN 与 LEFT SEMI JOIN 的组合：ClickHouse 为左表每一行返回列值，要么与右表某个匹配行的列值拼接，要么在没有匹配时与右表的默认列值拼接。如果左表的某一行在右表中有多个匹配，ClickHouse 只返回第一个找到的匹配所拼接的列值（笛卡尔积被禁用）。

类似地，RIGHT ANY JOIN 是 RIGHT OUTER JOIN 与 RIGHT SEMI JOIN 的组合。

而 INNER ANY JOIN 就是禁用了笛卡尔积的 INNER JOIN。

我们用两张通过 [values](https://github.com/ClickHouse/ClickHouse/blob/23.2/src/TableFunctions/TableFunctionValues.h) [表函数](https://clickhouse.com/docs/en/sql-reference/table-functions/)构造的临时表（left_table 和 right_table）来演示 LEFT ANY JOIN：

```sql
WITH
    left_table AS (SELECT * FROM VALUES('c UInt32', 1, 2, 3)),
    right_table AS (SELECT * FROM VALUES('c UInt32', 2, 2, 3, 3, 4))
SELECT
    l.c AS l_c,
    r.c AS r_c
FROM left_table AS l
LEFT ANY JOIN right_table AS r ON l.c = r.c;

┌─l_c─┬─r_c─┐
│   1 │   0 │
│   2 │   2 │
│   3 │   3 │
└─────┴─────┘

3 rows in set. Elapsed: 0.002 sec.
```

同样的查询换成 RIGHT ANY JOIN：

```sql
WITH
    left_table AS (SELECT * FROM VALUES('c UInt32', 1, 2, 3)),
    right_table AS (SELECT * FROM VALUES('c UInt32', 2, 2, 3, 3, 4))
SELECT
    l.c AS l_c,
    r.c AS r_c
FROM left_table AS l
RIGHT ANY JOIN right_table AS r ON l.c = r.c;

┌─l_c─┬─r_c─┐
│   2 │   2 │
│   2 │   2 │
│   3 │   3 │
│   3 │   3 │
│   0 │   4 │
└─────┴─────┘

5 rows in set. Elapsed: 0.002 sec.
```

换成 INNER ANY JOIN：

```sql
WITH
    left_table AS (SELECT * FROM VALUES('c UInt32', 1, 2, 3)),
    right_table AS (SELECT * FROM VALUES('c UInt32', 2, 2, 3, 3, 4))
SELECT
    l.c AS l_c,
    r.c AS r_c
FROM left_table AS l
INNER ANY JOIN right_table AS r ON l.c = r.c;

┌─l_c─┬─r_c─┐
│   2 │   2 │
│   3 │   3 │
└─────┴─────┘

2 rows in set. Elapsed: 0.002 sec.
```

## ASOF JOIN {#asof-join}

![asof_join.png](https://clickhouse.com/uploads/asof_join_57c875d6d0.png)

ASOF JOIN 于 2019 年由 [Martijn Bakker](https://github.com/ClickHouse/ClickHouse/pull/4774) 与 [Artem Zuikov](https://github.com/ClickHouse/ClickHouse/pull/6211) 为 ClickHouse 实现，它提供**非精确匹配**能力：如果左表的某一行在右表里没有精确匹配，那么就用右表中最接近的那一行作为匹配。

这对时序分析特别有用，能大幅降低查询复杂度。

我们以股票市场数据的时序分析为[例](https://gist.github.com/tom-clickhouse/58eae026d0893444d9d02012f4adab7d)。**quotes** 表按一天中的具体时刻存放股票代码的报价，在示例数据里价格每 10 秒更新一次。**trades** 表列出股票成交——某个代码在某个时刻被买入了特定数量：

![asof_example.png](https://clickhouse.com/uploads/asof_example_c59061db40.png)

要算出每笔成交的具体成本，我们需要把成交匹配到时间上最接近的报价。

用 ASOF JOIN 做这件事既简单又紧凑：ON 子句指定精确匹配条件，AND 子句指定最接近的匹配条件——对某个具体代码（精确匹配），我们找 quotes 表中时刻恰好等于、或早于该代码某笔成交时刻（非精确匹配）的「最近」那一行：

```sql
SELECT
    t.symbol,
    t.volume,
    t.time AS trade_time,
    q.time AS closest_quote_time,
    q.price AS quote_price,
    t.volume * q.price AS final_price
FROM trades t
ASOF LEFT JOIN quotes q ON t.symbol = q.symbol AND t.time >= q.time
FORMAT Vertical;

Row 1:
──────
symbol:             ABC
volume:             200
trade_time:         2023-02-22 14:09:05
closest_quote_time: 2023-02-22 14:09:00
quote_price:        32.11
final_price:        6422

Row 2:
──────
symbol:             ABC
volume:             300
trade_time:         2023-02-22 14:09:28
closest_quote_time: 2023-02-22 14:09:20
quote_price:        32.15
final_price:        9645

2 rows in set. Elapsed: 0.003 sec.
```

注意 ASOF JOIN 的 ON 子句是必需的，它要给出一个精确匹配条件，与 AND 子句的非精确匹配条件配合使用。

ClickHouse 目前（还）不支持 join key 完全不做精确匹配的 join。

## 小结

本文展示了 ClickHouse 如何支持全部标准 SQL JOIN 类型，以及为分析查询准备的专用 join。我们描述并演示了所有受支持的 JOIN 类型。

在本系列的后续文章里，我们会考察 ClickHouse 如何把经典 join 算法适配到自己的查询流水线上，从而尽可能快地执行本文描述的那些 join 类型。

敬请期待！

---

## 总结

- **先想语义，再想算法**：INNER / OUTER / SEMI / ANTI / ANY / ASOF 决定的是「哪些行留下来」，6 种 join 算法只决定「用多少内存、多快跑完」。写查询时先选对类型，「用 `LEFT JOIN` + `IS NULL` 过滤」这类写法在 ClickHouse 里可以直接换成 `LEFT ANTI JOIN`，语义更清楚也更快。
- **ANY JOIN 是去重式关联的利器**：当右表一个 key 可能对应多行、而你只想要其中任意一行（典型场景：维表存在重复）时，`LEFT ANY JOIN` 能避免结果行数膨胀，而 `LEFT JOIN` 会让行数炸开。
- **ASOF JOIN 解决时序对齐**：`ON <等值条件> AND <左.时间 >= 右.时间>` 就是「取最近一次报价」的标准写法，比自连接 + 窗口函数短得多，也快得多。但要记住它要求至少一个等值匹配条件。
- **CROSS JOIN 不是禁区，但要看住重写**：带 WHERE 连接条件的 CROSS JOIN 会被重写成 `ALL INNER JOIN`。如果你的 `join_default_strictness` 被改成 `ANY`，理解 `ALL` 的作用能解释为什么结果没有变化。
- **小数据量下的耗时不能外推**：文中的 0.126 秒、0.150 秒都是几十万到几百万行级别的数据；到了几十亿行，算法选择（下一篇的主题）就会成为主导因素。
- 一句话概括：ClickHouse 的 join 能力从「类型」到「算法」都是完整的，坑不在有没有，而在选得对不对。
