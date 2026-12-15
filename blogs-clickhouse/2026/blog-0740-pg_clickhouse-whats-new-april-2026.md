# pg_clickhouse 新特性一览——JSONB 支持、SQL 值函数、流式返回，还有更多

> 原文标题：What's New in pg_clickhouse - JSONB Support, SQL value functions, Streaming, and more
> 原文链接：https://clickhouse.com/blog/pg_clickhouse-whats-new-april-2026
> 发布日期：2026-08-17

---

## 核心要点

- [pg_clickhouse](https://github.com/ClickHouse/pg_clickhouse) 近期几个版本的主题只有一个：**下推，下推，还是下推**。
- v0.1.10 把 [JSONB](https://www.postgresql.org/docs/18/datatype-json.html) 的 `->`、`->>`、`jsonb_extract_path()`、`jsonb_extract_path_text()` 下推到 `SELECT` 之外的子句（`WHERE`、`ORDER BY`、`HAVING`），做法是把属性访问器翻译成 ClickHouse 的[子列语法](https://clickhouse.com/docs/sql-reference/data-types/newjson#reading-json-paths-as-sub-columns)。
- v0.2.0 修好了「current」类日期时间函数的下推：`CURRENT_DATE` 变成 `toDate(now('时区'))`，`CURRENT_TIMESTAMP` 变成 `now64(6, '时区')`，精度与会话时区都跟着 Postgres 走；`clock_timestamp()` 等则映射到 `nowInBlock64`。
- 同一版本新增一批[数组函数](https://www.postgresql.org/docs/18/functions-array.html)下推：`array_cat` → `arrayConcat`、`array_to_string` → `arrayStringConcat`、`string_to_array` → `splitByString`。
- v0.1.10 给 http 驱动加了结果集流式返回：内存里只缓约 50MB 一批，`nyc_taxi` 全表查询的内存峰值从 **601.8MiB 降到 86MiB 以内**，还略快一点。
- 路线图上还有窗口函数下推与正则兼容性。

## 导读

这是一篇版本特性合集，把社区反馈最密集的几处缺口一次补齐：JSON 属性访问能不能下推、`CURRENT_DATE` 为什么和 `date_trunc()` 一起用就出问题、数组函数覆盖到哪、以及结果集太大时 Postgres 为什么会 OOM。每个特性都配了 `EXPLAIN (VERBOSE)` 的 `Remote SQL` 作为证据——那才是判断「到底推没推下去」的唯一可靠依据。读完之后，你手上会多一套诊断下推是否生效的方法。

---

我们很欣慰 [pg_clickhouse](https://github.com/ClickHouse/pg_clickhouse) 在社区得到的反响。它是从 Postgres 查询 ClickHouse 数据库的扩展。近期的采用带来了大量反馈，我们在最近几个版本里一直在认真处理。这些改动都围绕 pg_clickhouse 那套不变的口头禅：下推，下推，下推！下面快速走一遍。

## 准备工作 {#setup}

如果你想跟着做，下面的例子基于这张 ClickHouse 表：

```sql
CREATE TABLE events (
    id    UInt32,
    event String,
    tags  Array(String),
    at    DateTime64,
    props JSON
) ENGINE = MergeTree ORDER BY (event, id);

INSERT INTO events VALUES
    (
        1, 'order', ['a', 'b', 'c'], '2025-12-28 10:42:35.342',
        '{"cid": "C100", "address": {"city": "Paris, France", "code": "75001"}}'
    ),
    (
        2, 'order', ['d', 'e', 'f'], '2026-02-22 05:26:26.982',
        '{"cid": "C200", "address": {"city": "London, UK", "code": "SW1A"}}'
    ),
    (
        3, 'return', ['😀', '⚽️'], now64() - 86400 * 2,
        '{"cid": "C200", "address": {"city": "Manchester, UK", "code": "M2 1AB"}}'
    ),
    (
        4, 'order', ['x', 'y', 'z'], now64() - 86400,
        '{"cid": "C300", "address": {"city": "New York, USA", "code": "10030"}}'
    ),
    (
        5, 'deliver', [], now64(),
        '{"cid": "C500", "address": {"city": "Portland, USA", "code": "97212"}}'
    )
;
```

以及 Postgres 里这份 pg_clickhouse foreign table 配置：

```sql
CREATE SERVER ch FOREIGN DATA WRAPPER clickhouse_fdw OPTIONS(driver 'http');
CREATE USER MAPPING FOR CURRENT_USER SERVER ch;
CREATE EXTENSION pg_clickhouse;
CREATE SCHEMA customer;
IMPORT FOREIGN SCHEMA "default" FROM SERVER ch INTO customer;
```

## JSONB 访问器 {#jsonb-accessors}

对于映射到 ClickHouse [JSON 类型](https://clickhouse.com/docs/sql-reference/data-types/newjson)[^http] 的 Postgres [JSONB](https://www.postgresql.org/docs/18/datatype-json.html) 列，pg_clickhouse [v0.1.10](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.1.10) 增加了 [JSONB 访问器运算符与函数](https://www.postgresql.org/docs/18/functions-json.html)在 `SELECT` 子句之外（通常是 `WHERE`、`ORDER BY`、`HAVING`）的下推。它的做法是把 JSON 属性访问器转换成 ClickHouse 的[子列语法](https://clickhouse.com/docs/sql-reference/data-types/newjson#reading-json-paths-as-sub-columns)。

比如下面这个用 `->>` 把 JSON 对象值与字符串做比较的 `EXPLAIN`，看它的 `Remote SQL` 输出：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
SELECT id, event, props
FROM customer.events
WHERE props ->> 'cid' = 'C200';
```

```shell
                                        QUERY PLAN
------------------------------------------------------------------------------------------
 Foreign Scan on customer.events
   Output: id, event, props
   Remote SQL: SELECT id, event, props FROM "default".events WHERE ((props.cid = 'C200'))
(3 rows)
```

这让 ClickHouse 直接过滤 `"C200"`。输出和你预期的一样：

```sql
SELECT id, event, props
FROM customer.events
WHERE props ->> 'cid' = 'C200';
```

```shell
 id | event  |                                  props
----+--------+--------------------------------------------------------------------------
  2 | order  | {"cid": "C200", "address": {"city": "London, UK", "code": "SW1A"}}
  3 | return | {"cid": "C200", "address": {"city": "Manchester, UK", "code": "M2 1AB"}}
(2 rows)
```

对于返回 JSONB 值的 `->` 运算符，pg_clickhouse 会让 ClickHouse 把[子列语法](https://clickhouse.com/docs/sql-reference/data-types/newjson#reading-json-paths-as-sub-columns)返回的值转成 JSON，以便按 Postgres 的方式比较：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
SELECT id, event, props
FROM customer.events
WHERE props -> 'cid' = '"C300"'::jsonb;
```

```shell
                                                QUERY PLAN
----------------------------------------------------------------------------------------------------------
 Foreign Scan on customer.events
   Output: id, event, props
   Remote SQL: SELECT id, event, props FROM "default".events WHERE ((toJSONString(props.cid) = '"C300"'))
(3 rows)
```

执行这条查询，结果是预期的：

```sql
SELECT id, event, props
FROM customer.events
WHERE props -> 'cid' = '"C300"'::jsonb;
```

```shell
 id | event |                                 props
----+-------+------------------------------------------------------------------------
  4 | order | {"cid": "C300", "address": {"city": "New York, USA", "code": "10030"}}
(1 row)
```

同样的模式适用于 [JSONB 函数](https://www.postgresql.org/docs/18/functions-json.html) `jsonb_extract_path()` 与 `jsonb_extract_path_text()`，它们还允许多个路径层级去取嵌套值，从这个计划的 `Remote SQL` 里能看到：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
SELECT id, event, props FROM customer.events
WHERE jsonb_extract_path_text(props, 'address', 'city') = 'Paris, France';
```

```shell
                                                 QUERY PLAN
------------------------------------------------------------------------------------------------------------
 Foreign Scan on customer.events
   Output: id, event, props
   Remote SQL: SELECT id, event, props FROM "default".events WHERE ((props.address.city = 'Paris, France'))
(3 rows)
```

执行当然返回预期结果：

```sql
SELECT id, event, props
FROM customer.events
WHERE jsonb_extract_path_text(props, 'address', 'city') = 'Paris, France';
```

```shell
 id | event |                                 props
----+-------+------------------------------------------------------------------------
  1 | order | {"cid": "C100", "address": {"city": "Paris, France", "code": "75001"}}
(1 row)
```

用 `jsonb_extract_path()` 把比较下推到 JSON 值上也是同样的情况：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
SELECT id, event, props
FROM customer.events
WHERE jsonb_extract_path(props, 'address', 'city') = '"New York, USA"';
```

```shell
                                                         QUERY PLAN
----------------------------------------------------------------------------------------------------------------------------
 Foreign Scan on customer.events
   Output: id, event, props
   Remote SQL: SELECT id, event, props FROM "default".events WHERE ((toJSONString(props.address.city) = '"New York, USA"'))
(3 rows)
```

```sql
SELECT id, event, props
FROM customer.events
WHERE jsonb_extract_path(props, 'address', 'city') = '"New York, USA"';
```

```shell
 id | event |                                 props
----+-------+------------------------------------------------------------------------
  4 | order | {"cid": "C300", "address": {"city": "New York, USA", "code": "10030"}}
(1 row)
```

> 💡 **译注**：`->` 与 `->>` 的差别在这里变成了两种 `Remote SQL` 写法，这不是实现上的随意选择，而是语义要求。`->>` 返回 text，所以可以直接用 `props.cid = 'C200'` 做字符串比较，索引/子列裁剪都能生效；`->` 返回的是 jsonb 值，Postgres 的比较规则是「按 JSON 类型比」，于是必须让 ClickHouse 先 `toJSONString()` 再造一个同构的字面量，否则 `"C300"` 这种带引号的 JSON 字符串会和裸文本 `C300` 比错。换言之，**返回类型决定了能不能省掉那一层包裹**，也决定了这条查询还能不能吃到下推带来的性能。

## SQL 值函数 {#sql-value-functions}

我们有一位客户把查询从 Postgres 迁移到 pg_clickhouse 表上，结果在某些[日期与时间函数](https://www.postgresql.org/docs/18/functions-datetime.html)上失败了，比如 `CURRENT_DATE` 和 `CURRENT_TIMESTAMP`。pg_clickhouse 当时不下推这些函数，而它们一旦和 `date_part()`、`date_trunc()` 这类**会**下推的函数组合使用，问题就出现了。

pg_clickhouse [v0.2.0](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.2.0) 改进了所有「current」类日期时间函数的下推，现在它们都能下推，而且生成的取值相对本地 Postgres 配置更正确。

例如，要查看 `CURRENT_DATE` 之前的记录，pg_clickhouse 生成这样的计划：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
SELECT id FROM customer.events WHERE AT < CURRENT_DATE;
```

```shell
                                          QUERY PLAN
----------------------------------------------------------------------------------------------
 Foreign Scan on customer.events
   Output: id
   Remote SQL: SELECT id FROM "default".events WHERE ((at < toDate(now('America/New_York'))))
(3 rows)
```

它使用 Postgres 会话当前设置的时区，确保日期是相对预期时区的。对 `CURRENT_TIMESTAMP` 也一样，同时指定精度 `6`——Postgres 时间戳的默认精度：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
SELECT id
FROM customer.events
WHERE AT < CURRENT_TIMESTAMP;
```

```shell
                                        QUERY PLAN
-------------------------------------------------------------------------------------------
 Foreign Scan on customer.events
   Output: id
   Remote SQL: SELECT id FROM "default".events WHERE ((at < now64(6, 'America/New_York')))
(3 rows)
```

显式指定的精度当然也会传递下去：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
SELECT id
FROM customer.events
WHERE AT < CURRENT_TIMESTAMP(3);
```

```shell
                                        QUERY PLAN
-------------------------------------------------------------------------------------------
 Foreign Scan on customer.events
   Output: id
   Remote SQL: SELECT id FROM "default".events WHERE ((at < now64(3, 'America/New_York')))
(3 rows)
```

除了这些 SQL 标准的 current 日期时间关键字，我们还为 Postgres 特有的时间戳函数 `clock_timestamp()`、`statement_timestamp()`、`transaction_timestamp()` 加了下推，它们都映射到最接近的 ClickHouse 等价物 [nowInBlock64](https://clickhouse.com/docs/sql-reference/functions/date-time-functions#nowInBlock64)：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
SELECT id
FROM customer.events
WHERE AT < clock_timestamp();
```

```shell
                                            QUERY PLAN
--------------------------------------------------------------------------------------------------
 Foreign Scan on customer.events
   Output: id
   Remote SQL: SELECT id FROM "default".events WHERE ((at < nowInBlock64(6, 'America/New_York')))
(3 rows)
```

这些函数与其他可下推函数（比如 `date_part`）配合正常：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
SELECT id, at FROM customer.events
WHERE date_part('year', at) < date_part('year', CURRENT_DATE);
```

```shell
                                                                  QUERY PLAN
----------------------------------------------------------------------------------------------------------------------------------------------
 Foreign Scan on customer.events
   Output: id, at
   Remote SQL: SELECT id, at FROM "default".events WHERE ((toYear(at) < toYear(cast(toDate(now('America/New_York')), 'Nullable(DateTime)'))))
(3 rows)
```

```sql
SELECT id, at
FROM customer.events
WHERE date_part('year', at) < date_part('year', CURRENT_DATE);
```

```shell
 id |             at
----+----------------------------
  1 | 2025-12-28 05:42:35.342-05
(1 row)
```

`date_trunc` 也一样——哪怕中间夹了区间日期运算：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
SELECT id, at
FROM customer.events
WHERE date_trunc('day', at) >= date_trunc('day', CURRENT_DATE) - INTERVAL '1 day';
```

```shell
                                                               QUERY PLAN
-----------------------------------------------------------------------------------------------------------------------------------------
 Foreign Scan on customer.events
   Output: id, at
   Remote SQL: SELECT id, at FROM "default".events WHERE ((toStartOfDay(at) >= (toStartOfDay(toDate(now('America/New_York'))) - 86400)))
(3 rows)
```

```sql
SELECT id, at
FROM customer.events
WHERE date_trunc('day', at) >= date_trunc('day', CURRENT_DATE) - INTERVAL '1 day';
```

```shell
 id |             at
----+----------------------------
  5 | 2026-04-17 17:29:47.046-04
  4 | 2026-04-16 17:29:47.046-04
(2 rows)
```

## 数组函数 {#array-functions}

在 [v0.1.4](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.1.4) 里对 http 驱动数组解析做了改进之后，pg_clickhouse [v0.2.0](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.2.0) 又为一大批[数组函数](https://www.postgresql.org/docs/18/functions-array.html)加了下推支持。例如 `array_cat` 映射到 [arrayConcat](https://clickhouse.com/docs/sql-reference/functions/array-functions#arrayConcat)：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
SELECT id, tags FROM customer.events WHERE array_cat(tags, ARRAY['🥏']) = ARRAY['😀','⚽️','🥏'];
```

```shell
                                                 QUERY PLAN
------------------------------------------------------------------------------------------------------------
 Foreign Scan on customer.events
   Output: id, tags
   Remote SQL: SELECT id, tags FROM "default".events WHERE ((arrayConcat(tags, ['🥏']) = ['😀','⚽️','🥏']))
(3 rows)
```

```sql
SELECT id, tags
FROM customer.events
WHERE array_cat(tags, ARRAY['🥏']) = ARRAY['😀','⚽️','🥏'];
```

```shell
 id |  tags
----+---------
  3 | {😀,⚽️}
(1 row)
```

`array_to_string` 映射到 [arrayStringConcat](https://clickhouse.com/docs/sql-reference/functions/splitting-merging-functions#arrayStringConcat)：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
SELECT id, tags
FROM customer.events
WHERE array_to_string(tags, '|') = 'a|b|c';
```

```shell
                                              QUERY PLAN
------------------------------------------------------------------------------------------------------
 Foreign Scan on customer.events
   Output: id, tags
   Remote SQL: SELECT id, tags FROM "default".events WHERE ((arrayStringConcat(tags, '|') = 'a|b|c'))
(3 rows)
```

```sql
SELECT id, tags
FROM customer.events
WHERE array_to_string(tags, '|') = 'a|b|c';
```

```shell
 id |  tags
----+---------
  1 | {a,b,c}
(1 row)
```

而 `string_to_array` 映射到 [splitByString](https://clickhouse.com/docs/sql-reference/functions/splitting-merging-functions#splitByString)，这里它还和[前面提到的 JSONB 访问器](#jsonb-accessors)组合使用：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
SELECT id, event, jsonb_extract_path_text(props, 'address', 'code')
FROM customer.events
WHERE string_to_array(jsonb_extract_path_text(props, 'address', 'city'), ', ') = ARRAY['Portland', 'USA'];
```

```shell
                                                                  QUERY PLAN
----------------------------------------------------------------------------------------------------------------------------------------------
 Foreign Scan on customer.events
   Output: id, event, tags, at, props
   Remote SQL: SELECT id, event, tags, at, props FROM "default".events WHERE ((splitByString(', ', props.address.city) = ['Portland','USA']))
(3 rows)
```

```sql
SELECT id, event, jsonb_extract_path_text(props, 'address', 'code')
FROM customer.events
WHERE string_to_array(jsonb_extract_path_text(props, 'address', 'city'), ', ') = ARRAY['Portland', 'USA'];
```

```shell
 id |  event  | jsonb_extract_path_text
----+---------+-------------------------
  5 | deliver | 97212
(1 row)
```

我们还映射了多得多的函数！覆盖范围见[完整列表](https://pgxn.org/dist/pg_clickhouse/doc/pg_clickhouse.html#Pushdown.Functions)。

## HTTP 结果集流式返回 {#http-result-set-streaming}

当然，我们不是只盯着下推；有时候需要解决反向的「推回来」，可以这么说。

默认情况下，Postgres 的 foreign data wrapper 执行一个外部查询时，会先把所有结果收在内存里，再返回给调用方。这对于小型结果集——比如典型的 ClickHouse 聚合查询返回的那点数据——完全没问题。但有时应用需要自己处理大量数据，这会导致内存压力问题：Postgres 会把整个数据集拉进内存。小心 [OOM Killer](https://linuxhandbook.com/oom-killer/)！

在 pg_clickhouse [v0.1.10](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.1.10) 里，我们给 http 驱动加上了查询结果流式返回：它在内存里缓存有限的一批结果（默认约 50MB），返回之后再复用这块内存处理下一批。为了看它实际效果，我们把 [NYC taxi 数据集](https://clickhouse.com/docs/getting-started/example-datasets/nyc-taxi)加载进 ClickHouse，然后启动一个尚未支持流式的 [pg_clickhouse v0.6.1 OCI 镜像](https://github.com/ClickHouse/pg_clickhouse/pkgs/container/pg_clickhouse/773843442?tag=18-0.1.6)，用 `http` 驱动把 `trips_small` 表导入 `nyc_taxi` schema：

```bash
docker run --name pg_clickhouse -p 6432:5432 -e POSTGRES_HOST_AUTH_METHOD=trust -d ghcr.io/clickhouse/pg_clickhouse:18
```

```bash
docker exec -it pg_clickhouse bash -c 'apt-get update && apt-get install ca-certificates'
```

```sql
psql -U postgres -h localhost -p 6432 <<EOF
CREATE EXTENSION pg_clickhouse;
CREATE SERVER my_ch FOREIGN DATA WRAPPER clickhouse_fdw OPTIONS(
    driver 'http', host 'abcdefghij.us-east-1.aws.clickhouse.cloud', port '8443'
);
CREATE USER MAPPING FOR CURRENT_USER SERVER my_ch OPTIONS(user 'default', password 'xxxxxxxxxxxxx');
CREATE SCHEMA nyc_taxi;
IMPORT FOREIGN SCHEMA nyc_taxi FROM SERVER my_ch INTO nyc_taxi;
EOF
```

我们启动了一个进程，持续测量这个 OCI 容器的内存占用[^pg-mem]：

```bash
while true; do
    docker stats --no-stream --format "{{.MemUsage}}" pg_clickhouse | \
        cut -d '/' -f 1 | xargs printf "%s %s\n" "$(date +%T)" | sed -e 's/MiB//g'
done
```

最后执行查询：

```bash
psql -U postgres -h localhost -p 6432 -c 'SELECT * FROM nyc_taxi.trips_small' > /dev/null
```

然后用启用了流式的 [pg_clickhouse v0.2.0 OCI 镜像](https://github.com/ClickHouse/pg_clickhouse/pkgs/container/pg_clickhouse/795048501?tag=18-0.2.0)重复这些步骤，比较结果。下面这张图很好地概括了差异：

![HTTP 内存占用对比图](https://clickhouse.com/uploads/HTTP_Memory_Graph_e91a81ea9e.png)

把时间点对齐整理后的数据也一样能说明问题：

| 秒数 | v0.1.10 | v0.2.0 |
| ------: | ------: | -----: |
|       0 |   26.65 |   49.7 |
|       2 |   26.63 |   49.6 |
|       4 |    50.8 |   60.5 |
|       6 |    95.6 |  101.4 |
|       8 |   118.7 |  101.4 |
|      10 |   155.0 |  101.4 |
|      12 |   205.2 |   79.9 |
|      14 |   257.2 |   79.9 |
|      16 |   292.1 |   79.9 |
|      18 |   333.6 |   79.9 |
|      20 |   381.6 |   79.9 |
|      22 |   420.4 |   79.9 |
|      24 |   459.1 |   85.5 |
|      26 |   499.6 |   85.5 |
|      28 |   538.6 |   85.5 |
|      30 |   573.8 |   85.5 |
|      32 |   601.8 |   85.5 |
|      34 |   601.8 |   37.7 |
|      36 |   601.8 |   37.7 |
|      38 |   601.8 |   37.7 |
|      40 |   35.78 |   37.7 |
|      42 |   35.78 |   37.7 |

旧版本会一路冲到 600MiB 以上，而启用了流式的 v0.2.0 从未超过 86 MiB。它还稍微快一点！当然，结果集越大，省下的内存越多。我们计划在未来的版本里把流式也引入 binary 驱动。

{{< figure src="/images/posts/clickhouse/blog-0740-pg_clickhouse-whats-new-april-2026/01-compare.svg" caption="全量缓冲与流式返回的差别：FDW 默认先把结果收齐再交出去，内存随结果集线性增长；分批缓冲则把峰值钉在一个批次的大小上，剩下的内存复用于下一批。" >}}

> 💡 **译注**：原文在这里写的是「v0.6.0 spikes up to over 600MiB」，与表格列头的 `v0.1.10` 不一致——从上下文（对照上方那台「尚未支持流式」的镜像）看，这里指的应是**没有流式能力的旧版本**，不是某个叫 v0.6.0 的发布。这类版本号笔误在翻译时保留原样，但读者按「旧版 vs 新版」理解即可，别去 GitHub 找一个 v0.6.0 的 release 来对照数字。

## 下一步 {#whats-next}

我们还有更多在做的东西。关注这里，等窗口函数下推与正则兼容性的消息。在那之前，欢迎来 [PGConf.dev](https://2026.pgconf.dev/) 听我们讲[构建一个 Foreign Data Wrapper](https://2026.pgconf.dev/session/510) 的经验。

[^http]: 目前仅 http 驱动支持。

[^pg-mem]: 正如 Postgres 核心黑客 [Andres Freund 所解释的](https://blog.anarazel.de/2020/10/07/measuring-the-memory-overhead-of-a-postgres-connection/)，这种粗暴的内存测量方式得到的结果并不准确，绝对数值上通常会显示 Postgres 用了远超实际的内存。不过在这里，我们认为用于相对比较是可以接受的。

---

## 试用 ClickHouse 托管的 Postgres

对于需要规模化的应用，ClickHouse + Postgres 已成为统一数据栈。随着 Managed Postgres 在 ClickHouse Cloud 上线，这套栈从第一天起就是可选项。

[获取访问权限](https://clickhouse.com/cloud/postgres?loc=blog-cta-1558-try-postgres-managed-by-clickhouse-get-access&utm_blogctaid=1558)

---

## 总结

- **判断下推是否生效，只看 `Remote SQL`**：`EXPLAIN (VERBOSE, COSTS OFF)` 里那段发往 ClickHouse 的语句才是事实。原查询写法一模一样，`Remote SQL` 里出现 `props.address.city` 就是推下去了，出现 `{p1:Int32}` 这类参数占位符就是退回本地求值了。
- **返回类型决定下推的写法**：`->>` 走裸子列比较，`->` 必须 `toJSONString()` 包一层。写查询时优先用 `->>`，能少一层包裹、少一次类型转换。
- **「current」类函数必须带时区**：`CURRENT_DATE` 被翻译成 `toDate(now('America/New_York'))` 而不是 `today()`，因为 Postgres 的语义是「按会话时区算今天」。如果你的 ClickHouse 集群时区与会话时区不同，这类查询的结果差异就来自这里。
- **流式解决的是「结果集本身很大」**，不是「查询很慢」：聚合查询结果小，加不加流式没区别；`SELECT *` 拉全表时才见真章——600MiB 的峰值本质上就是结果集大小。
- **两条下推路径都要有兜底**：`pg_clickhouse` 遇到不支持的写法会回退到本地求值，功能正确但性能断崖。升级后值得把关键查询的 `EXPLAIN` 重跑一遍，确认它们还在下推的那一侧。
- 一句话：这一轮更新把「JSON、时间、数组」这三类最容易退回本地求值的表达式补上了，剩下的大头是窗口函数与正则。
