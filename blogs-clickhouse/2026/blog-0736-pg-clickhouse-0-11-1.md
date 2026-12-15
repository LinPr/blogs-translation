# pg_clickhouse 0.11.1：支持 pgvector、UPDATE 与 DELETE 下推

> 原文标题：pg_clickhouse 0.11.1: Now with pgvector, UPDATE, DELETE pushdown
> 原文链接：https://clickhouse.com/blog/pg-clickhouse-0-11-1
> 发布日期：2026-11-19
> 原文作者：David Wheeler

---

## 核心要点

- 版本号只加了补丁位，但 [pg_clickhouse v0.11.1](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.11.1) 带来的是功能性更新：`UPDATE`、`DELETE`、`TRUNCATE` 与 [pgvector](https://github.com/pgvector/pgvector) 检索下推。
- 用显式 `CREATE FOREIGN TABLE`（而不是 `IMPORT FOREIGN SCHEMA`）把 ClickHouse 的 `Array(Float32)` / `Array(Float64)` 列映射成 PostgreSQL 的 `vector` 列。
- pgvector 的 `=`、`<>`、`<->`、`<+>`、`<=>`、`<#>` 以及 `inner_product()`、`vector_dims()` 都会下推成对应的 ClickHouse 函数，`<->` 落到 `L2Distance`。
- 下推的 `UPDATE` / `DELETE` 走 ClickHouse 的 lightweight update / lightweight delete，`TRUNCATE` 走 `TRUNCATE`；`UPDATE` 需要先在表上打开 `enable_block_number_column` 与 `enable_block_offset_column`。
- PostgreSQL 的 `UPDATE` / `DELETE` 允许省略 `WHERE`，pg_clickhouse 会补上 `WHERE true` 来对齐语义——但 ClickHouse 的轻量更新设计上只适合约 10% 以内的行，删全表请用 `TRUNCATE`。
- 聚合函数改为推 `sumOrNull`、`avgOrNull`、`minOrNull` 等变体，无匹配行时返回 `NULL` 而不是 ClickHouse 的默认值 `0`；`regr_*` 线性回归族函数在 ClickHouse 26.9+ 上也支持下推。

## 导读

这是一篇插件版本发布说明，主角是 ClickHouse 官方维护的 PostgreSQL 扩展 pg_clickhouse：它让 Postgres 把 ClickHouse 当成外部表来查，把能下推的部分推给 ClickHouse 执行。0.11.1 虽然是补丁位版本，却塞进了几件实事：pgvector 的类型映射与算子/索引下推，`UPDATE`/`DELETE`/`TRUNCATE` 的下推，聚合函数在空结果上的 `NULL` 语义对齐，以及 `regr_*` 线性回归函数、JSONB 下标、TimeZone、无约束 `NUMERIC` 的一系列细节修正。每一节都附了 `EXPLAIN (VERBOSE)` 输出，可以直接看到生成的 Remote SQL——这也是判断下推是否真的生效的唯一可靠方式。

---

别被小版本号骗了：上周发布的 [pg_clickhouse v0.11.1](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.11.1) 带来了一大批改进与缺陷修复，包括 `UPDATE`、`DELETE`、`TRUNCATE` 以及 [pgvector](https://github.com/pgvector/pgvector) 检索下推。

{{< figure src="/images/posts/clickhouse/blog-0736-pg-clickhouse-0-11-1/01-flow.svg" caption="pg_clickhouse 的下推路径：PostgreSQL 侧的 planner 判断能推多少，重写成 Remote SQL 发给 ClickHouse 执行，返回结果再按 PostgreSQL 语义补齐——所以只看 EXPLAIN 里的 Remote SQL 行，就知道哪些工作真的落在 ClickHouse 上。" >}}

## pgvector 类型映射 {#pgvector_type_mapping}

先从后者说起：[pgvector](https://github.com/pgvector/pgvector) 类型映射。给定下面这张 ClickHouse 表：

```sql
CALL clickhouse_perform('ch_server', $$
    CREATE TABLE items (
        id       Int32,
        category String,
        v        Array(Float32)
    ) ENGINE = MergeTree ORDER BY (id);
$$);
```

[pg_clickhouse v0.11.1](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.11.1) 允许我们把 `v` 列映射为 `vector` 类型：

```sql
CREATE EXTENSION vector;
CREATE FOREIGN TABLE items (
    id       int NOT NULL,
    category text NOT NULL,
    v        vector(4) NOT NULL
) SERVER ch_server;
```

我们用的是显式的 [CREATE FOREIGN TABLE](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/reference#create-foreign-table)，而不是 [IMPORT FOREIGN SCHEMA](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/reference#import-foreign-schema)，以此把 ClickHouse 的 `Array(Float32)` 列映射到 PostgreSQL 的 `vector` 列。它对 ClickHouse 的 `Array(Float64)` 列同样有效。现在可以插入 `vector` 数组值了：

```sql
INSERT INTO items VALUES (0, 'a', '[0,0,0,0]');

INSERT INTO items
SELECT i, (ARRAY['a', 'b', 'c'])[i % 3 + 1],
       format('[%s,%s,%s,%s]', sin(i), cos(i), sin(i * 2), cos(i * 3))::vector
  FROM generate_series(1, 100) i;
```

当然也可以把它们查出来：

```sql
SELECT * FROM items ORDER BY id LIMIT 5;
```

```shell
 id | category |                       v
----+----------+-----------------------------------------------
  0 | a        | [0,0,0,0]
  1 | b        | [0.84147096,0.5403023,0.9092974,-0.9899925]
  2 | c        | [0.9092974,-0.41614684,-0.7568025,0.96017027]
  3 | a        | [0.14112,-0.9899925,-0.2794155,-0.91113025]
  4 | b        | [-0.7568025,-0.6536436,0.98935825,0.84385395]
(5 rows)
```

> 💡 **译注**：为什么这里必须用显式 `CREATE FOREIGN TABLE`，而不能靠 `IMPORT FOREIGN SCHEMA` 自动导入？因为自动导入只能按名字对齐列类型，而 `Array(Float32)` → `vector(4)` 这种映射需要知道向量维度（4 就是 `vector(4)` 里的 4），这个信息在 ClickHouse 表定义里并没有单独存着——它藏在数据里。所以维度必须由人在 DDL 里写死；写错了不会在创建时失败，而是在插入或检索时才报维度不匹配。

### pgvector 算子下推

[pg_clickhouse v0.11.1](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.11.1) 还会下推一批 [pgvector](https://github.com/pgvector/pgvector) 算子与函数，其中最简单的是 `=`，从 `EXPLAIN (VERBOSE)` 输出的 "Remote SQL" 行就能看到：

```sql
EXPLAIN (COSTS OFF, VERBOSE) SELECT * FROM items WHERE v = '[0,0,0,0]';
```

```shell
                                               QUERY PLAN
---------------------------------------------------------------------------------------------------------
 Foreign Scan on public.items
   Output: id, category, v
   Remote SQL: SELECT id, category, v FROM default.items WHERE ((v = cast([0,0,0,0] as Array(Float32))))
(3 rows)
```

结果毫无意外：

```sql
SELECT * FROM items WHERE v = '[0,0,0,0]';
```

```shell
 id | category |     v
----+----------+-----------
  0 | a        | [0,0,0,0]
(1 row)
```

更好的是，pg_clickhouse 还会下推 [pgvector 的距离算子](https://pgxn.org/dist/vector/#Querying)。比如 `<->` 会下推成 ClickHouse 的 [L2Distance](https://clickhouse.com/docs/reference/functions/regular-functions/distance-functions#L2Distance) 函数，同样可以在 `EXPLAIN (VERBOSE)` 的 "Remote SQL" 行里看到：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
SELECT id FROM items ORDER BY v <-> '[0.3,-0.2,0.5,0.1]' LIMIT 5;
```

```shell
                                                               QUERY PLAN
-----------------------------------------------------------------------------------------------------------------------------------------
 Foreign Scan on public.items
   Output: id, (v <-> '[0.3,-0.2,0.5,0.1]'::vector)
   Vector Search: L2Distance on v
   Vector Index: none
   Vector Index Not Used: column "v" has no vector index
   Remote SQL: SELECT id, v FROM default.items ORDER BY L2Distance(v, cast([0.3,-0.2,0.5,0.1] as Array(Float32))) ASC NULLS LAST LIMIT 5
(6 rows)
```

下面是结果：

```sql
SELECT id FROM items ORDER BY v <-> '[0.3,-0.2,0.5,0.1]' LIMIT 5;
```

```shell
 id
----
  0
 33
 77
 58
 14
(5 rows)
```

以下是下推到 ClickHouse 函数的 pgvector 算子与函数的完整清单：

| pgvector 算子 | pgvector 函数 | 名称 | ClickHouse |
| ------------- | ------------- | ---- | ---------- |
| `=` |  | [equals](https://clickhouse.com/docs/reference/functions/regular-functions/comparison-functions#equals) | `=` |
| `<>` |  | [notEquals](https://clickhouse.com/docs/reference/functions/regular-functions/comparison-functions#notEquals) | `<>` |
| `<->` | `l2_distance()` | L2 距离 | [L2Distance](https://clickhouse.com/docs/reference/functions/regular-functions/distance-functions#L2Distance) |
| `<+>` | `l1_distance()` | L1 距离 | [L1Distance](https://clickhouse.com/docs/reference/functions/regular-functions/distance-functions#L1Distance) |
| `<=>` | `cosine_distance()` | 余弦距离 | [cosineDistance](https://clickhouse.com/docs/reference/functions/regular-functions/distance-functions#cosineDistance) |
| `<#>` |  | （取负的）内积 | [dotProduct](https://clickhouse.com/docs/reference/functions/regular-functions/array-functions#arrayDotProduct) |
|  | `inner_product()` | 内积 | [dotProduct](https://clickhouse.com/docs/reference/functions/regular-functions/array-functions#arrayDotProduct) |
|  | `vector_dims()` | 维度数 | [length](https://clickhouse.com/docs/reference/functions/regular-functions/array-functions#length) |

> 💡 **译注**：注意 `<#>` 那一行多了一个「（取负的）」说明。pgvector 的 `<#>` 返回的是**负**内积，因为 PostgreSQL 的索引只支持升序扫描，把内积取负之后「值越小越相似」才与升序方向一致；而 ClickHouse 的 `dotProduct` 返回的是正的、值越大越相似。所以这两者虽然都落到 `dotProduct`，下推时符号和排序方向必须一并处理，不能简单地把算子换成一个函数名——这也是为什么表格要把同一个距离概念拆成「算子形态」和「函数形态」两行分别列出。

### pgvector 索引下推

眼尖的读者会注意到执行计划里的 "Vector" 几行：

```shell
   Vector Search: L2Distance on v
   Vector Index: none
   Vector Index Not Used: column "v" has no vector index
```

`Vector Index Not Used` 这行明确告诉我们：这次查询没有用到[向量相似度索引](https://clickhouse.com/docs/reference/engines/table-engines/mergetree-family/annindexes#vector-similarity-index)。但它能用吗？加个索引试试：

```sql
CALL clickhouse_perform('ch_server', $$
    ALTER TABLE items ADD INDEX v_idx v TYPE vector_similarity('hnsw', 'L2Distance', 4);
$$);
```

再用一次 L2 距离算子：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
SELECT id FROM items ORDER BY v <-> '[0.3,-0.2,0.5,0.1]' LIMIT 5;
```

```shell
                                                               QUERY PLAN
-----------------------------------------------------------------------------------------------------------------------------------------
 Foreign Scan on public.items
   Output: id, (v <-> '[0.3,-0.2,0.5,0.1]'::vector)
   Vector Search: L2Distance on v
   Vector Index: v_idx
   Remote SQL: SELECT id, v FROM default.items ORDER BY L2Distance(v, cast([0.3,-0.2,0.5,0.1] as Array(Float32))) ASC NULLS LAST LIMIT 5
(5 rows)
```

瞧！它现在检测到 ClickHouse 表上有一个 `L2Distance()` 索引，ClickHouse 执行器可能会用它来跑这条查询。结果保持不变：

```sql
SELECT id FROM items ORDER BY v <-> '[0.3,-0.2,0.5,0.1]' LIMIT 5;
```

```shell
 id
----
  0
 33
 77
 58
 14
(5 rows)
```

pg_clickhouse 会用与所支持算子相对应的相似度函数（[cosineDistance](https://clickhouse.com/docs/reference/functions/regular-functions/distance-functions#cosineDistance)、[L1Distance](https://clickhouse.com/docs/reference/functions/regular-functions/distance-functions#L1Distance) 等）来检测并报告 ClickHouse 对 `vector_similarity` 索引的使用情况。

## UPDATE、DELETE、TRUNCATE {#update_delete_truncate}

[pg_clickhouse v0.11.1](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.11.1) 还引入了对 [MergeTree](https://clickhouse.com/docs/reference/engines/table-engines/mergetree-family/mergetree) 家族表上 `UPDATE`、`DELETE` 和 `TRUNCATE` 语句的支持。它把 `UPDATE` 和 `DELETE` 分别下推为轻量的 [UPDATE](https://clickhouse.com/docs/reference/statements/update) 或 [DELETE](https://clickhouse.com/docs/concepts/features/operations/delete/lightweight-delete) 语句，`TRUNCATE` 自然就下推为 [TRUNCATE](https://clickhouse.com/docs/reference/statements/truncate) 语句。

我们把它们用在 `items` 表上。首先，[UPDATE](https://clickhouse.com/docs/reference/statements/update) 需要打开两个 ClickHouse 设置：

```sql
CALL clickhouse_perform('ch_server', $$
    ALTER TABLE items
    MODIFY SETTING enable_block_number_column = 1, enable_block_offset_column = 1;
$$);
```

现在就可以做更新了：

```sql
UPDATE items SET v = '[1,1,1,1]' WHERE id = 0;
```

核对一下结果：

```sql
select * FROM items where id = 0;
```

```shell
 id | category |     v
----+----------+-----------
  0 | a        | [1,1,1,1]
(1 row)
```

接着是 `DELETE`：

```sql
DELETE FROM items where id = 0;
```

删掉了吗？是的：

```sql
select * FROM items where id = 0;
```

```shell
 id | category | v
----+----------+---
(0 rows)
```

但要注意，PostgreSQL 的 `UPDATE` 和 `DELETE` 与 ClickHouse 的不同，它们不要求带 `WHERE` 子句。缺少 `WHERE` 时，pg_clickhouse 会插入 `WHERE true` 来对齐 PostgreSQL 的行为。但你肯定不会想更新或删除 ClickHouse 表里的每一行！正如[文档所说](https://clickhouse.com/docs/reference/statements/update)：

> 轻量更新设计用于更新少量行（大约不超过表的 10%）。

与其逐行删干净，不如用 `TRUNCATE`：

```sql
TRUNCATE items;
```

全没了：

```sql
select COUNT(*) from items;
```

```shell
 count
-------
     0
(1 row)
```

> 💡 **译注**：为什么「不写 `WHERE` 就等于全表更新」这件事在 ClickHouse 上格外危险？因为 PostgreSQL 的 `UPDATE`/`DELETE` 是原地重写行并保留完整事务语义，而 ClickHouse 的轻量更新/删除只是往表里写一个「标记」，真正的物理生效要等后续 merge。全表标记会在 merge 时产生巨大的重写压力，并且在此期间查询同时要处理原数据和标记。`WHERE true` 这种自动补全在 Postgres 侧是正确语义，到了 ClickHouse 侧就成了「刻意触发最坏路径」，所以这里必须靠 `TRUNCATE` 分流。

## 其他亮点 {#other_highlights}

### 线性回归聚合函数下推

在 ClickHouse 26.9 或更高版本上，[pg_clickhouse v0.11.1](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.11.1) 还增加了 `regr_*` 线性回归聚合函数族的下推——[ClickHouse 也是在这个版本加入它们的](https://www.linkedin.com/posts/alasdair-brown_clickhouse-269-adds-the-regr-family-familiar-ugcPost-7507187538965688320-ChAW/)。包括：

*   [regr_avgx](https://clickhouse.com/docs/reference/functions/aggregate-functions/regr_avgx)
*   [regr_avgy](https://clickhouse.com/docs/reference/functions/aggregate-functions/regr_avgy)
*   [regr_count](https://clickhouse.com/docs/reference/functions/aggregate-functions/regr_count)
*   [regr_intercept](https://clickhouse.com/docs/reference/functions/aggregate-functions/regr_intercept)
*   [regr_r2](https://clickhouse.com/docs/reference/functions/aggregate-functions/regr_r2)
*   [regr_slope](https://clickhouse.com/docs/reference/functions/aggregate-functions/regr_slope)
*   [regr_sxx](https://clickhouse.com/docs/reference/functions/aggregate-functions/regr_sxx)
*   [regr_sxy](https://clickhouse.com/docs/reference/functions/aggregate-functions/regr_sxy)
*   [regr_syy](https://clickhouse.com/docs/reference/functions/aggregate-functions/regr_syy)

示例：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
      SELECT regr_avgy(b, a) FROM agg_bin.agg_numbers;
```

```shell
                              QUERY PLAN
----------------------------------------------------------------------
 Foreign Scan
   Output: (regr_avgy((b)::double precision, (a)::double precision))
   Relations: Aggregate on (agg_numbers)
   Remote SQL: SELECT regr_avgyOrNull(b, a) FROM agg_test.agg_numbers
(4 rows)
```

### 聚合函数的 NULL 结果

上一段示例输出里出现的 `regr_avgyOrNull()` 已经剧透了这条消息：这个版本还让「应返回 NULL」的聚合函数在一行都没聚合到时真的返回 `NULL`，而不是 ClickHouse 的默认值（例如 `0`）。pg_clickhouse 现在下推的是 `sumOrNull`、`avgOrNull`、`minOrNull` 等，而不是 `sum`、`avg`、`min`，以此对齐 Postgres 的行为：

```sql
EXPLAIN (VERBOSE, COSTS OFF) SELECT SUM(id) FROM items;
```

```shell
                      QUERY PLAN
-------------------------------------------------------
 Foreign Scan
   Output: (sum(id))
   Relations: Aggregate on (items)
   Remote SQL: SELECT sumOrNull(id) FROM default.items
(4 rows)
```

```sql
SELECT SUM(id) FROM items;
```

```shell
 sum
-----

(1 row)
```

### JSON 下标下推

JSONB 的下标语法 `data['a']['b']` 现在会下推为 ClickHouse 的列「点号记法」：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
      SELECT id FROM json_http.events WHERE props['address']['city'] = '"Paris"';
```

```shell
                                              QUERY PLAN
------------------------------------------------------------------------------------------------------
 Foreign Scan on json_http.events
   Output: id
   Remote SQL: SELECT id FROM json_test.events WHERE ((toJSONString(props.address.city) = '"Paris"'))
(3 rows)
```

### TimeZone 下推

在 ClickHouse 23.6+ 上，pg_clickhouse 现在总是把 `session_timezone` 设置成与 PostgreSQL 的 `TimeZone` 一致，并把 PostgreSQL 的 `TimeZone` 传给 DateTime 函数，从而保证 `timestamp` 与 `timestamptz` 值的兼容性：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
      SELECT percentile_cont(0.95) WITHIN GROUP (
        ORDER BY date_part('epoch', timezone('UTC', c))
      ) FROM t1;
```

```shell
                                                                  QUERY PLAN
----------------------------------------------------------------------------------------------------------------------------------------------
 Foreign Scan
   Output: (percentile_cont('0.95'::double precision) WITHIN GROUP (ORDER BY (date_part('epoch'::text, timezone('UTC'::text, c)))))
   Relations: Aggregate on (t1)
   Remote SQL: SELECT quantileOrNull(0.95)(toUnixTimestamp(toDateTime64(toString(c, 'America/Los_Angeles'), 6, 'UTC'))) FROM functions_test.t1
(4 rows)
```

### 无约束的 NUMERIC

对于裸 `numeric` 列，pg_clickhouse 现在使用 `Decimal(76, 38)`——ClickHouse 十进制类型可能的最大尺寸——并在值更长时报错。得益于一项[社区贡献](https://github.com/ClickHouse/pg_clickhouse/pull/459)，它还会正确地去掉这类值的尾随零：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
      SELECT round(regr_syy(b, a)::numeric, 4), regr_syy(b, a)::numeric FROM agg_numbers;
```

```shell
                                                                                QUERY PLAN
---------------------------------------------------------------------------------------------------------------------------------------------------------------------------
 Foreign Scan
   Output: (round((regr_syy((b)::double precision, (a)::double precision))::numeric, 4)), ((regr_syy((b)::double precision, (a)::double precision))::numeric)
   Relations: Aggregate on (agg_numbers)
   Remote SQL: SELECT round(cast(regr_syyOrNull(b, a), 'Nullable(Decimal(76, 38))'), 4), cast(regr_syyOrNull(b, a), 'Nullable(Decimal(76, 38))') FROM agg_test.agg_numbers
(4 rows)
```

跑这条查询，输出以前是：

```shell
                    round                     |                   regr_syy
----------------------------------------------+----------------------------------------------
 68756.21570000000000000000000000000000000000 | 68756.21569392930381649593538520770884423405
(1 row)
```

现在则是：

```shell
   round    |                   regr_syy
------------+----------------------------------------------
 68756.2157 | 68756.21569392930381649593538520770884423405
(1 row)
```

## 以及其余部分 {#and_the_rest}

以上这些变更涵盖了主要亮点；完整清单请翻阅 [changelog](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.11.1)。当然，[pg_clickhouse v0.11.1](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.11.1) 现在已经可以在所有新建和既有的 [ClickHouse Managed Postgres](https://clickhouse.com/cloud/postgres) 服务器上使用。作为一个次要版本，所有安装都会自动受益于这些改进，无需任何操作。但如果你是从 v0.10 或更早版本升级，请记得执行 `ALTER EXTENSION pg_clickhouse UPDATE;`。

---

## 立即开始使用 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟就能在 ClickHouse Cloud 上开始，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-3096-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=3096)

---

## 总结

- **判断下推是否生效，只看 Remote SQL 行**。`EXPLAIN (VERBOSE)` 里的 `Remote SQL` 才代表真正发给 ClickHouse 的语句；写了 `EXPLAIN` 但没开 `VERBOSE`，你看到的只是 Postgres 自己的估算计划。
- **pgvector 维度必须手写**。`Array(Float32)` → `vector(4)` 的映射需要显式 `CREATE FOREIGN TABLE`，因为维度信息不在 ClickHouse 的表定义里；写错维度不会在 DDL 阶段报错。
- **距离算子方向要对齐**。`<#>` 是负内积、`dotProduct` 是正内积，下推时靠 `ASC NULLS LAST` 等排序方向修正来补偿；自己写类似的跨系统映射时要特别留意这类「含义接近但方向相反」的函数。
- **`UPDATE` / `DELETE` 的两个前置条件不能漏**：ClickHouse 侧要开 `enable_block_number_column` 与 `enable_block_offset_column`；并且语义上只适合约 10% 以内的行，全表操作应当改用 `TRUNCATE`。
- **空结果语义是跨系统查询的经典坑**。Postgres 的 `SUM()` 对空集返回 `NULL`，ClickHouse 的 `sum()` 返回 `0`；`OrNull` 变体就是为了抹平这个差异，否则上层应用会拿到「0 销售额」而不是「没有销售」。
- **升级动作**：新装用户自动获得 0.11.1；从 v0.10 或更早升级需要手动执行 `ALTER EXTENSION pg_clickhouse UPDATE;`。
