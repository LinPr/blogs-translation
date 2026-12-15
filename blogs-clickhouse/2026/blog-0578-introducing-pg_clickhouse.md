# 正式发布 pg_clickhouse：在 Postgres 里查询 ClickHouse 的扩展

> 原文标题：Introducing pg_clickhouse: A Postgres extension for querying ClickHouse
> 原文链接：https://clickhouse.com/blog/introducing-pg_clickhouse
> 发布日期：2026-07-14
> 原文作者：David Wheeler

---

## 核心要点

- `pg_clickhouse` v0.1.0 正式发布，Apache 2 许可，是一个 PostgreSQL 扩展（FDW），让 PostgreSQL 直接、透明地把分析查询放到 ClickHouse 上执行，现有 SQL 基本不用改。
- 目标是「数据迁完，查询跟着迁」：把 ClickHouse 表映射成结构完全一致的外部表，只改 `search_path` 就能让原有查询照常运行。
- 支持 PostgreSQL 13–18 与 ClickHouse 22–25；binary protocol 和 HTTP API 都支持 TLS 连接，这是接 ClickHouse Cloud 的前提。
- 聚合下推覆盖到有序集聚合：`percentile_cont(0.5) WITHIN GROUP (ORDER BY price)` 会被改写成 `quantile(0.5)(price)`，`FILTER (WHERE)` 会被改写成带 `-If` 后缀的组合子函数。
- 加上 SEMI JOIN 下推后，TPC-H（SF=1）的 22 条查询里有 21 条在 1 秒内跑完，12 条完全下推；在此之前只有 3 条完全下推。
- 前身是 `clickhouse_fdw`（Ildus Kurbangaliev 于 2019 年基于 `postgres_fdw` 与 ClickHouse C++ 库的 fork 开发），上游自 2020 年底起基本只做维护。

## 导读

这篇文章回答的是「数据已经用 ClickPipes 迁到 ClickHouse 了，那些写死在 dashboard、ORM 和 cron job 里的分析 SQL 怎么办」。ClickHouse 的选择不是让你重写查询，而是做一个 PostgreSQL 扩展，把查询原样接住、整段下推。文中把技术路线讲得很细：为什么用 FDW、怎么把 `percentile_cont` 映射成 `quantile`、`FILTER (WHERE)` 怎么变成 `-If` 组合子、SEMI JOIN 下推如何把 TPC-H 的 `EXISTS` 子查询从「两段 Foreign Scan」变成单条远程 SQL。读完你能判断自己的 PostgreSQL 分析负载有多少能靠它零改动迁走，也能看清它现在还缺什么。

---

过去一年里，我们在把分析负载迁到 ClickHouse Cloud 的客户身上看到一个很强的规律：仅次于自建 ClickHouse，[PostgreSQL](https://www.postgresql.org/) 是最常见的迁移来源。[ClickPipes](https://clickhouse.com/cloud/clickpipes) 让这些场景的数据复制和迁移变得容易。但我们发现，用户在把查询和应用代码从 PostgreSQL 迁到 ClickHouse 时仍然面临不小的挑战。为此，几个月前我们开始研究如何简化、缩短从 PostgreSQL 迁移分析查询的过程。

今天，我们很高兴发布 [pg_clickhouse](https://github.com/ClickHouse/pg_clickhouse/) v0.1.0，这是一个 Apache 2 许可的 PostgreSQL [扩展](https://www.postgresql.org/docs/current/sql-createextension.html)，让你直接在 PostgreSQL 里透明地对 ClickHouse 执行分析查询。

从以下渠道下载 pg_clickhouse：

* [PGXN](https://pgxn.org/dist/pg_clickhouse)
* [GitHub](https://github.com/ClickHouse/pg_clickhouse/releases)

或者起一个 Docker 实例先试试手感：

```bash
docker run --name pg_clickhouse -e POSTGRES_PASSWORD=my_pass
       -d ghcr.io/clickhouse/pg_clickhouse:18
```

建议先从[教程](https://github.com/ClickHouse/pg_clickhouse/blob/main/doc/tutorial.md)入手，或者看下面的视频里 Sai 带着走一遍教程。

视频地址：[在 YouTube 上看 Sai 走一遍 pg_clickhouse 教程](https://www.youtube.com/watch?v=zK9N5HZC2wA)

## 目标

设想一个常见场景：一家公司用 Postgres 支撑自己的应用，里面不只有业务数据和事务处理，还有日志和指标。随着产品成长，用户流量和数据量呈指数增长。结果是，支撑实时面向客户功能的分析查询，以及支撑可观测性系统的查询，都开始变慢。

开发者常常用 PostgreSQL 只读副本来缓解这些问题，但这顶多是一个临时方案。最终他们会考虑把负载迁到 ClickHouse 这样专门做分析的数据库上。[ClickPipes](https://clickhouse.com/cloud/clickpipes) 能支撑快速的数据迁移，但那些已有的、针对这批数据的 PostgreSQL 查询怎么办？它们往往由 SQL 库或 [ORM](https://en.wikipedia.org/wiki/Object%E2%80%93relational_mapping) 生成。

> 耗时的部分不是搬数据，ClickPipes 已经把那块做得很扎实。真正耗时的是重写几个月、甚至几年积累下来、已经固化在 dashboard、ORM 和 cron job 里的分析 SQL。

我们设想了一个 PostgreSQL 扩展，把「迁移这些查询」的需求降到最低：数据迁完之后，只要把这些查询指向一个新的 Postgres 数据库或 schema，负载就跟着迁完了。

于是我们带着几个目标开始构建 pg_clickhouse：

1. 从 PostgreSQL 发起 ClickHouse 查询执行
2. 让现有 PostgreSQL 查询无需修改即可运行
3. 把查询执行下推到 ClickHouse
4. 为查询与[下推](https://www.postgresql.org/about/featurematrix/detail/postgres_fdw-pushdown/)能力的持续演进打基础

如果 ClickHouse 的表看起来就像普通的 PostgreSQL 表呢？比如它们和现有的 Postgres 分析表放在不同的 schema 里，但提供完全一致的结构。这个模式能让现有查询照常工作，只需要改一下 [search_path](https://www.postgresql.org/docs/current/ddl-schemas.html#DDL-SCHEMAS-PATH)。

{{< figure src="/images/posts/clickhouse/blog-0578-introducing-pg_clickhouse/01-flow.svg" caption="pg_clickhouse 的取数路径：PostgreSQL 解析出外部表的扫描计划后，把整段 SQL 改写并下推给 ClickHouse 执行，只把结果集收回 Postgres，聚合与过滤都在远端完成。" >}}

## 历史

[SQL/MED](https://en.wikipedia.org/wiki/SQL/MED) 恰好就是为这个场景而生的：它提供一类数据库扩展，叫做*外部数据包装器（foreign data wrapper）*，允许通过 SQL 管理外部数据。PostgreSQL 从 2011 年的 9.3 版本起就支持[外部数据包装器](https://www.postgresql.org/docs/current/ddl-foreign-data.html)，此后这些年里长出了一[整套成熟的 “FDW” 扩展](https://wiki.postgresql.org/wiki/Foreign_data_wrappers)。

我们找了一圈现成方案，很快发现并验证了 [clickhouse_fdw](https://github.com/ildus/clickhouse_fdw)，它由 [Ildus Kurbangaliev](https://github.com/ildus) 为 [Adjust](https://www.adjust.com/) 开发，基于 [Percona](https://www.percona.com) 的 [Ibrar Ahmed](https://github.com/ibrarahmad) 的[早期工作](https://github.com/Percona-Lab/clickhousedb_fdw)。它不只支持原始数据访问，还支持查询[下推](https://www.postgresql.org/about/featurematrix/detail/postgres_fdw-pushdown/)，包括部分 `JOIN` 和聚合函数。

这个项目起源于 2019 年，从 PostgreSQL FDW 的权威参考实现 [postgres_fdw](https://www.postgresql.org/docs/current/postgres-fdw.html) 的 fork 出发，同时 fork 了 [ClickHouse C++ 库](https://github.com/clickHouse/clickhouse-cpp/)。遗憾的是，自 2020 年底以来它只得到基础的维护工作，大多是为了兼容更新版本 PostgreSQL 的补丁。clickhouse_fdw 是一个很好的起点，但没能受益于 PostgreSQL FDW API 近年在下推上的改进，包括对高级聚合、SEMI JOIN、子查询等的支持。它也缺少测试、缺少 Linux 之外平台的支持，对新的大版本 PostgreSQL 的更新也滞后。和 Ildus 聊过之后，我们把大部分功能导入了一个新项目 [pg_clickhouse](https://github.com/ClickHouse/pg_clickhouse/)，并沿用 [Apache 2 许可](https://github.com/clickHouse/pg_clickhouse?tab=Apache-2.0-1-ov-file#readme)以保持分发上的一致。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 $300 免费额度。

[立即注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1302-get-started-today-sign-up&utm_blogctaid=1302)

---

## 改进

虽然 [clickhouse_fdw](https://github.com/ildus/clickhouse_fdw) 及其前身 [postgres_fdw](https://www.postgresql.org/docs/current/postgres-fdw.html) 为我们的 FDW 打下了基础，我们仍然决定把代码与构建流程现代化，修复 bug、补齐短板，并把它工程化成一个完整产品，对分析查询与聚合做到接近全覆盖的[下推](https://www.postgresql.org/about/featurematrix/detail/postgres_fdw-pushdown/)。

这些改进包括：

* 采用 PostgreSQL 扩展标准的 [PGXS](https://www.postgresql.org/docs/current/extend-pgxs.html) 构建流水线
* 增加对预备（prepared）`INSERT` 的支持，并升级到当前支持的最新版 [ClickHouse C++ 库](https://github.com/clickHouse/clickhouse-cpp/)
* 建立测试用例和 CI [工作流](https://github.com/ClickHouse/pg_clickhouse/actions)，确保它在 PostgreSQL 13–18 与 ClickHouse 22–25 上都能工作
* 支持 [binary protocol](https://clickhouse.com/docs/native-protocol/basics) 与 [HTTP API](https://clickhouse.com/docs/interfaces/http) 的 TLS 连接，这是接 [ClickHouse Cloud](https://clickhouse.com/cloud) 所必需的
* 支持 Bool、Decimal 与 JSON 类型
* 透明的聚合函数下推，包括[有序集聚合](https://www.postgresql.org/docs/current/functions-aggregate.html#FUNCTIONS-ORDEREDSET-TABLE)，例如 `percentile_cont()`
* [SEMI JOIN](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1#left--right-semi-join) 下推

最后两项显著提升了一个外部数据包装器对分析数据库的适配度。毕竟，全部意义就在于享受在专用高效引擎上跑分析负载的速度。如果它只是把几百万行数据取回 PostgreSQL 再聚合，那价值就很有限了。

## 聚合下推

有序集聚合是最难在两个引擎之间做映射的函数之一，因为语法无法直接翻译。理想情况下，一个聚合函数应当完整下推到 ClickHouse 高效执行。看这个改编自我们 [HouseClick](https://github.com/ClickHouse/HouseClick) 项目的查询：

```sql
SELECT
    type,
    round(min(price)) + 100 AS min,
    round(max(price)) AS max,
    round(percentile_cont(0.5) WITHIN GROUP (ORDER BY price)) AS median,
    round(percentile_cont(0.25) WITHIN GROUP (ORDER BY price)) AS "25th",
    round(percentile_cont(0.75) WITHIN GROUP (ORDER BY price)) AS "75th"
FROM
    uk.uk_price_paid
GROUP BY
    type
```

这个查询用了 3 个聚合函数。`min()` 和 `max()` 会自动下推，因为它们在 ClickHouse 和 PostgreSQL 里同名。但 `percentile_cont()` 不会——它计算（或平均出）落在全体值某个百分比位置上的最高值。ClickHouse 里没有这样的函数，也不支持 `WITHIN GROUP (ORDER BY x)` 这种有序集聚合语法。

不过 ClickHouse 提供了[参数化聚合函数](https://clickhouse.com/docs/sql-reference/aggregate-functions/parametric-functions)，包括 `quantile`，它实现了有序集聚合语法的一个子集。因此 pg_clickhouse 把查询改写成这样发给 ClickHouse：

```sql
SELECT
    type,
    (round(min(price)) + 100),
    round(max(price)),
    round(quantile(0.5)(price)),
    round(quantile(0.25)(price)),
    round(quantile(0.75)(price))
FROM
    uk.uk_price_paid
GROUP BY
    type
```

注意这里做了透明的转换：`percentile_cont()` 的*直接参数*（`0.5`、`0.25`、`0.75`）变成 `quantile()` 的*参数化常量*，后面的 `ORDER BY` 参数变成*函数参数*：

```
percentile_cont(0.5) WITHIN GROUP (ORDER BY price) => quantile(0.5)(price)
```

> 💡 **译注**：这个映射的关键在于两套语法的「参数位置」语义不同。PostgreSQL 把分位点当直接参数、把排序键当聚合输入；ClickHouse 的参数化聚合则把分位点塞进函数名本身的括号里，聚合输入另写一次。因此改写不是简单换名字，而是要把两个位置对调。另外，`percentile_cont` 是插值式（continuous）分位数，ClickHouse 的 `quantile` 家族默认走近似算法；如果业务对分位数精度敏感，迁移后要拿边界数据对一遍结果，必要时改用精确实现。

更进一步，pg_clickhouse 和它的前身 clickhouse_fdw 一样，会把 [PostgreSQL 聚合](https://www.postgresql.org/docs/current/sql-expressions.html#SYNTAX-AGGREGATES)的 `FILTER (WHERE)` 表达式翻译成 ClickHouse 的 [-If 组合子](https://clickhouse.com/docs/sql-reference/aggregate-functions/combinators#-if)。下面是 [HouseClick](https://github.com/ClickHouse/HouseClick) 里的完整 PostgreSQL 查询：

```sql
SELECT
    type,
    round(min(price)) + 100 AS min,
    round(min(price) FILTER (WHERE town='ILMINSTER' AND district='SOUTH SOMERSET' AND postcode1='TA19')) AS min_filtered,
    round(max(price)) AS max,
    round(max(price) FILTER (WHERE town='ILMINSTER' AND district='SOUTH SOMERSET' AND postcode1='TA19')) AS max_filtered,
    round(percentile_cont(0.5) WITHIN GROUP (ORDER BY price)) AS median,
    round(percentile_cont(0.5) WITHIN GROUP (ORDER BY price) FILTER (WHERE town='ILMINSTER' AND district='SOUTH SOMERSET' AND postcode1='TA19')) AS median_filtered,
    round(percentile_cont(0.25) WITHIN GROUP (ORDER BY price)) AS "25th",
    round(percentile_cont(0.25) WITHIN GROUP (ORDER BY price) FILTER (WHERE town='ILMINSTER' AND district='SOUTH SOMERSET' AND postcode1='TA19')) AS "25th_filtered",
    round(percentile_cont(0.75) WITHIN GROUP (ORDER BY price)) AS "75th",
    round(percentile_cont(0.75) WITHIN GROUP (ORDER BY price) FILTER (WHERE town='ILMINSTER' AND district='SOUTH SOMERSET' AND postcode1='TA19')) AS "75th_filtered"
FROM
    uk.uk_price_paid
GROUP BY
    type
```

用 `EXPLAIN` 跑一下，看查询计划：

```shell
                    QUERY PLAN
---------------------------------------------------
 Foreign Scan  (cost=1.00..-0.90 rows=1 width=112)
   Relations: Aggregate on (uk_price_paid)
```

完全下推了！这个改写避免了把几百万行数据搬回 PostgreSQL，重的活儿都留在 ClickHouse 里。用 `EXPLAIN (VERBOSE)` 还能看到发给 ClickHouse 的查询（此处重新排版过）：

```sql
SELECT
    type,
    (round(min(price)) + 100),
    round(minIf(price,((((town = 'ILMINSTER') AND (district = 'SOUTH SOMERSET') AND (postcode1 = 'TA19'))) > 0))),
    round(max(price)),
    round(maxIf(price,((((town = 'ILMINSTER') AND (district = 'SOUTH SOMERSET') AND (postcode1 = 'TA19'))) > 0))),
    round(quantile(0.5)(price)),
    round(quantileIf(0.5)(price,((((town = 'ILMINSTER') AND (district = 'SOUTH SOMERSET') AND (postcode1 = 'TA19'))) > 0))),
    round(quantile(0.25)(price)),
    round(quantileIf(0.25)(price,((((town = 'ILMINSTER') AND (district = 'SOUTH SOMERSET') AND (postcode1 = 'TA19'))) > 0))),
    round(quantile(0.75)(price)),
    round(quantileIf(0.75)(price,((((town = 'ILMINSTER') AND (district = 'SOUTH SOMERSET') AND (postcode1 = 'TA19'))) > 0)))
FROM
    uk.uk_price_paid
GROUP BY
    type
;
```

注意每个 `FILTER (WHERE)` 表达式都被换成了带 `-If` 后缀的 ClickHouse 函数，由它来计算等价的过滤。换句话说，这个表达式：

```sql
min(price) FILTER (WHERE town='ILMINSTER' AND district='SOUTH SOMERSET' AND postcode1='TA19')
```

变成了：

```sql
minIf(price,((((town = 'ILMINSTER') AND (district = 'SOUTH SOMERSET') AND (postcode1 = 'TA19'))) > 0))
```

## SEMI JOIN 下推

把 pg_clickhouse 的基础打牢之后，我们开始用 [TPC-H](https://www.tpc.org/tpch/) 测试下推——这是历史悠久的「决策支持负载」数据库基准，我们以 scaling factor 1 把它导入 ClickHouse。起初，在加上 Decimal 类型支持之后，22 条查询里有 10 条跑得很快；其中只有 3 条从 pg_clickhouse 外部表完整下推到 ClickHouse 数据源。其中一条是[查询 3](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/3.sql) 的 join：

```shell
EXPLAIN (ANALYZE, COSTS)
-- using default substitutions
select
    l_orderkey,
    sum(l_extendedprice * (1 - l_discount)) as revenue,
    o_orderdate,
    o_shippriority
from
    customer,
    orders,
    lineitem
where
    c_mktsegment = 'BUILDING'
    and c_custkey = o_custkey
    and l_orderkey = o_orderkey
    and o_orderdate < date '1995-03-15'
    and l_shipdate > date '1995-03-15'
group by
    l_orderkey,
    o_orderdate,
    o_shippriority
order by
    revenue desc,
    o_orderdate
LIMIT 10;
                                            QUERY PLAN
---------------------------------------------------------------------------------------------------
 Foreign Scan  (cost=0.00..-10.00 rows=1 width=44) (actual time=60.146..60.162 rows=10.00 loops=1)
   Relations: Aggregate on (((customer) INNER JOIN (orders)) INNER JOIN (lineitem))
   FDW Time: 0.106 ms
 Planning:
   Buffers: shared hit=230
 Planning Time: 6.973 ms
 Execution Time: 61.567 ms
(7 rows)
```

然而其余失败的查询里，有很多在 `WHERE` 子句里用了指向子查询的 `JOIN`，或者 `EXISTS` 子查询。[查询 4](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/4.sql) 是后者的完美例子（这里关掉了 `ANALYZE`，因为跑得太久）：

```shell
EXPLAIN (COSTS, VERBOSE, BUFFERS)
-- using default substitutions
select
    o_orderpriority,
    count(*) as order_count
from
    orders
where
    o_orderdate >= date '1993-07-01'and o_orderdate < date(date '1993-07-01' + interval '3month')
    and exists (select * from lineitem where l_orderkey = o_orderkey and l_commitdate < l_receiptdate)
group by
    o_orderpriority
order by
    o_orderpriority;
                                                                                                                                                                                           QUERY PLAN
----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
 Sort  (cost=-80.86..-80.36 rows=200 width=40)
   Output: orders.o_orderpriority, (count(*))
   Sort Key: orders.o_orderpriority
   ->  HashAggregate  (cost=-90.50..-88.50 rows=200 width=40)
         Output: orders.o_orderpriority, count(*)
         Group Key: orders.o_orderpriority
         ->  Nested Loop  (cost=3.50..-93.00 rows=500 width=32)
               Output: orders.o_orderpriority
               Join Filter: (orders.o_orderkey = lineitem.l_orderkey)
               ->  HashAggregate  (cost=2.50..4.50 rows=200 width=4)
                     Output: lineitem.l_orderkey
                     Group Key: lineitem.l_orderkey
                     ->  Foreign Scan on tpch.lineitem  (cost=0.00..0.00 rows=0 width=4)
                           Output: lineitem.l_orderkey, lineitem.l_partkey, lineitem.l_suppkey, lineitem.l_linenumber, lineitem.l_quantity, lineitem.l_extendedprice, lineitem.l_discount, lineitem.l_tax, lineitem.l_returnflag, lineitem.l_linestatus, lineitem.l_shipdate, lineitem.l_commitdate, lineitem.l_receiptdate, lineitem.l_shipinstruct, lineitem.l_shipmode, lineitem.l_comment
                           Remote SQL: SELECT l_orderkey FROM tpch.lineitem WHERE ((l_commitdate < l_receiptdate))
               ->  Foreign Scan on tpch.orders  (cost=1.00..-0.50 rows=1 width=36)
                     Output: orders.o_orderkey, orders.o_custkey, orders.o_orderstatus, orders.o_totalprice, orders.o_orderdate, orders.o_orderpriority, orders.o_clerk, orders.o_shippriority, orders.o_comment
                     Remote SQL: SELECT o_orderkey, o_orderpriority FROM tpch.orders WHERE ((o_orderdate >= '1993-07-01')) AND ((o_orderdate < '1993-10-01')) ORDER BY o_orderpriority ASC NULLS LAST
 Planning:
   Buffers: shared hit=236
(20 rows)
```

这么简单的查询，计划深处却埋着两个 foreign scan，效率永远不可能好！

我们开始用两种手段解决这些情况：

1. 调整代价估算，鼓励 PostgreSQL 规划器下推查询，这正符合分析场景的需要
2. 更重要的是，我们加上了 [SEMI JOIN](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1#left--right-semi-join) 下推

这些改动让 22 条查询中的 21 条获得了高效执行（低于 1 秒），12 条实现完全下推，包括[查询 4](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/4.sql)：

```shell
EXPLAIN (ANALYZE, COSTS, VERBOSE, BUFFERS)
-- using default substitutions
select
    o_orderpriority,
    count(*) as order_count
from
    orders
where
    o_orderdate >= date '1993-07-01'and o_orderdate < date(date '1993-07-01' + interval '3month')
    and exists (select * from lineitem where l_orderkey = o_orderkey and l_commitdate < l_receiptdate)
group by
    o_orderpriority
order by
    o_orderpriority;
                                                                                                                                                              QUERY PLAN
-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
 Foreign Scan  (cost=1.00..5.10 rows=1000 width=40) (actual time=51.835..51.847 rows=5.00 loops=1)
   Output: orders.o_orderpriority, (count(*))
   Relations: Aggregate on ((orders) LEFT SEMI JOIN (lineitem))
   Remote SQL: SELECT r1.o_orderpriority, count(*) FROM  tpch.orders r1 LEFT SEMI JOIN tpch.lineitem r3 ON (((r3.l_commitdate < r3.l_receiptdate)) AND ((r1.o_orderkey = r3.l_orderkey))) WHERE ((r1.o_orderdate >= '1993-07-01')) AND ((r1.o_orderdate < '1993-10-01')) GROUP BY r1.o_orderpriority ORDER BY r1.o_orderpriority ASC
   FDW Time: 0.056 ms
 Planning:
   Buffers: shared hit=242
 Planning Time: 6.583 ms
 Execution Time: 54.937 ms
(9 rows)
```

> 💡 **译注**：`EXISTS` 子查询之所以能变成 `LEFT SEMI JOIN`，是因为语义上它只关心「右表有没有匹配行」，不产生右表的任何列，也不会把左表一行放大成多行。SEMI JOIN 正好表达这种「只做存在性过滤」的连接，因此结果基数与左表相同、还能把过滤条件下推到远端；如果换成普通 `JOIN`，一旦右表有重复键就会把 `count(*)` 算重。

下表比较了普通 PostgreSQL 表、引入 SEMI JOIN 之前的 pg_clickhouse、以及带 SEMI JOIN 的 pg_clickhouse（今天发布的版本）在查询性能上的差异。测试在导入 TPC-H SF=1 数据的 PostgreSQL 与 ClickHouse 表上运行；✅ 表示完全下推，短横线表示 1 分钟后取消查询：

| Query | Postgres Runtime | Original Runtime | SEMI JOIN Runtime |
| ----- | ----- | ----- | ----- |
| [1](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/1.sql) | 4478ms | ✅ 82ms | ✅ 73ms |
| [2](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/2.sql) | 560ms | - | - |
| [3](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/3.sql) | 1454ms | ✅ 74ms | ✅ 74ms  |
| [4](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/4.sql) | 650ms | - | ✅ 67ms  |
| [5](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/5.sql) | 452ms | - | ✅ 104ms  |
| [6](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/6.sql) | 740ms | ✅ 33ms | ✅ 42ms  |
| [7](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/7.sql) | 633ms | - | ✅ 83ms  |
| [8](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/8.sql) | 320ms | - | ✅ 114ms  |
| [9](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/9.sql) | 3028ms | - | ✅136ms  |
| [10](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/10.sql) | 6ms | 10ms | ✅ 10ms  |
| [11](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/11.sql) | 213ms | - | ✅ 78ms  |
| [12](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/12.sql) | 1101ms | 99ms | ✅ 37ms  |
| [13](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/13.sql) | 967ms | 1028ms | 1242ms |
| [14](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/14.sql) | 193ms | 168ms | ✅ 51ms  |
| [15](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/15.sql) | 1095ms | 101ms | 522 ms |
| [16](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/16.sql) | 492ms | 1387ms | 1639ms |
| [17](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/17.sql) | 1802ms | - | 9ms |
| [18](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/18.sql) | 6185ms | - | 10ms |
| [19](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/19.sql) | 64ms | 75m | 65ms |
| [20](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/20.sql) | 473ms | - | 4595ms |
| [21](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/21.sql) | 1334ms | - | 1702ms |
| [22](https://github.com/Vonng/pgtpc/blob/master/tpch/queries/22.sql) | 257ms | - | 268ms |

注意在 SEMI JOIN 支持下，几乎所有针对 pg_clickhouse 外部表的查询都有整体性能提升。但也有几例——查询 13、15、16——查询优化器选到了更慢的计划，而查询 2 的性能显然还需要我们查清楚原因。不过其他查询的整体性能提升是不可否认的。

## 未来

我们对这些改进非常满意，也很高兴在这个首个版本里带给大家。但我们远未完成。当前的首要重点是在加入 DML 特性之前，先把分析负载的下推覆盖面补全。我们的路线图：

1. 让剩余 10 条尚未下推的 [TPC-H](https://www.tpc.org/tpch/) 查询得到最优计划
2. 测试并修复 [ClickBench](https://github.com/ClickHouse/ClickBench/) 查询的下推
3. 支持所有 PostgreSQL 聚合函数的透明下推
4. 支持所有 PostgreSQL 函数的透明下推
5. 实现完整的子查询下推
6. 允许通过 `CREATE SERVER` 与 `CREATE USER` 设置服务级、用户级的 [ClickHouse settings](https://clickhouse.com/docs/operations/settings)
7. 支持所有 ClickHouse 数据类型
8. 支持轻量级 [DELETE](https://clickhouse.com/docs/sql-reference/statements/delete) 与 [UPDATE](https://clickhouse.com/docs/sql-reference/statements/update)
9. 支持通过 [COPY](https://www.postgresql.org/docs/current/sql-copy.html) 批量写入
10. 增加一个函数，执行任意 ClickHouse 查询并把结果当表返回
11. 支持 UNION 查询的下推，前提是它们都查远程库

还有更多；可做的事太多了！从 [GitHub](https://github.com/ClickHouse/pg_clickhouse/releases) 和 [PGXN](https://pgxn.org/dist/pg_clickhouse) 的发布页安装 pg_clickhouse，在真实负载上试一遍。哪里下推断了，通过[项目 issue](https://github.com/ClickHouse/pg_clickhouse/issues) 告诉我们，我们会修。

---

## 想试试这个新扩展？

在项目的 GitHub 仓库里跟一遍 pg_clickhouse 教程。

[跟着教程做一遍](https://github.com/ClickHouse/pg_clickhouse/blob/main/doc/tutorial.md?loc=blog-cta-1303-interested-in-trying-out-the-new-extension-try-out-the-tutorial&utm_blogctaid=1303)

---

## 总结

- **它解决的是「查询迁移」而不是「数据迁移」**：ClickPipes 已经能搬数据，真正拖工期的是写死在 dashboard、ORM、cron job 里的分析 SQL。pg_clickhouse 让这批 SQL 原样留在 PostgreSQL 侧，靠 FDW 下推执行。
- **架构上是标准 FDW**：ClickHouse 表映射成结构一致的外部表，换 `search_path` 即可切换，代价是外部表的统计信息与代价估算不如本地表准，规划器仍可能选到坏计划。
- **下推能力是核心竞争力**：聚合（含有序集聚合与 `FILTER` → `-If`）、SEMI JOIN 都有专门改写；SEMI JOIN 上线后 TPC-H 22 条查询中 21 条进入 1 秒内、12 条完全下推。
- **边界要清楚**：本版本优先补分析类下推，DML（轻量 `DELETE`/`UPDATE`、`COPY` 批量写）仍在路线图上；子查询下推、ClickBench 查询、全部数据类型和全部函数也还没覆盖。
- **迁移前先拿真实查询验证**：分位数这类跨引擎语义不完全等价的函数（`percentile_cont` 插值 vs `quantile` 近似）应当对拍结果；查询 13/15/16 出现「下推了反而更慢」也提醒我们，下推并非总是更快，需要用 `EXPLAIN (VERBOSE)` 看 Remote SQL 判断。
- 一句话：它把「Postgres 应用 + ClickHouse 分析」变成同一条 SQL 路径上的两段，而不是两套代码。
