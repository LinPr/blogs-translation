# ClickHouse 与 PostgreSQL：天作之合（上）

> 原文标题：ClickHouse and PostgreSQL - a Match Made in Data Heaven - part 1
> 原文链接：https://clickhouse.com/blog/migrating-data-between-clickhouse-postgres
> 发布日期：2022-12-20

---

## 核心要点

- ClickHouse 访问 Postgres 有三条路：`postgresql()` 表函数（每条查询建一次连接）、`PostgreSQL` 表引擎（把整张表映射成一个 ClickHouse 表）、`PostgreSQL` 数据库引擎（映射整个库，还支持 DDL）。
- 关键机制是**谓词下推**：只有 `=`、`!=`、`>`、`>=`、`<`、`<=`、`IN` 这类简单条件能推给 Postgres 用索引；一旦掺入 ClickHouse 专有函数，就只能全表扫描再把整份数据流回 ClickHouse。
- 用 2800 万行的英国房价数据集做对比：同一条「伦敦各邮编 20 年涨幅」查询，Postgres 里 `8903 ms`、走 `postgresql()` 函数 `59.9 s`、改写成 `medianIf` 后 `36.2 s`、落成 MergeTree 本地表后 **`0.079 s`**。
- Postgres 的查询计划器会因为低基数而放弃索引：`type='flat'` 只占全表约 1/6，分布在几乎每个数据块里，顺序扫描反而更便宜，于是二十八秒的全表扫描无可避免。
- 把数据搬进 ClickHouse 只需 `INSERT INTO x SELECT * EXCEPT id FROM postgresql(...)`；但 Supabase 免费层有 **2 分钟**的语句超时，必须按低基数列切分批次才能搬完。
- 文末坦白了基准的不对等：ClickHouse Cloud 开发实例是 8 GB 内存 + 2 核，且每条查询取 5 次中的最快值，主键也针对查询优化过。

## 导读

这是「ClickHouse 与 Postgres 集成」系列的第一篇，回答的是同一批数据如何在事务库和分析库之间来回搬。作者先用三条查询给出 Postgres 的真实耗时与执行计划，解释为什么有些查询快、有些慢；再用 ClickHouse 的三种集成对象（表函数、表引擎、库引擎）重跑同样的查询，逐条对比差异；最后演示反方向的 `INSERT INTO ... SELECT`，并踩到了 Supabase 的语句超时。读完你会知道什么时候该把过滤条件留在 Postgres、什么时候该把整张表镜像进 ClickHouse。

---

> 本文中的许多做法仍然有效，但内容写于 2023 年。关于从 Postgres 迁移数据到 ClickHouse 的最新指引，建议查阅更新的资料——主要是 ClickPipes，即 ClickHouse Cloud 的托管数据摄入管道，它现在已支持[通过 CDC 把 Postgres 数据摄入 ClickHouse](https://clickhouse.com/docs/integrations/clickpipes/postgres)。

![clickhouse-postgresql.png](https://clickhouse.com/uploads/large_clickhouse_postgresql_1d123677ea.png)

## 简介

PostgreSQL 和 ClickHouse 各自代表了开源数据库中的一流水平，以各自的长处和短处服务不同的用例。我们最近在 ClickHouse Cloud 中开放了 PostgreSQL（以及 MySQL）集成，正好借这个机会提醒用户这些强大的集成都能怎么用。虽然本文聚焦 Postgres，但所有函数都有对应的 MySQL 版本，很容易推导出来。

在本系列的第一篇里，我们会看 PostgreSQL 函数和表引擎。第二篇会探讨数据库引擎，并演示如何把 Postgres 与 ClickHouse 字典结合起来用。

如果你想更深入地动手这些例子，ClickHouse Cloud 是个很好的起点——用免费试用起一个集群，把数据导进去，基础设施交给我们，然后开始查就是了。

**想在 ClickHouse Cloud 里试试 Postgres 集成？[立刻开始](https://clickhouse.cloud/signUp?loc=blog&ajs_aid=b44bb600-929d-4c35-9f15-21edd1872094)，附 30 天 300 美元免费额度。**

我们用的是 ClickHouse Cloud 里的开发版服务——生产服务当然也行，两者都可以。Postgres 实例则用 [Supabase](https://supabase.com/)，它提供的免费层额度相当慷慨，足够跑我们的例子。

Supabase 提供的东西远不止一个 Postgres 数据库，它是完整的 Firebase 替代品，包含认证、即时 API、Edge Functions、实时订阅和存储。如果你想用本文的数据搭一个真实应用，Supabase 会加快你的开发和部署。

## 互补关系

PostgreSQL（简称 Postgres）是一个免费开源的关系型数据库管理系统，关注可扩展性、SQL 合规性，以及通过事务保证的 ACID 属性。作为世界上最[流行的开源 OLTP（在线事务处理）数据库](https://db-engines.com/en/ranking)，它被用于数据高度事务化、需要支撑数千并发用户的场景。

ClickHouse 是一个开源的列式 OLAP（在线分析处理）数据库，面向实时分析负载。它专注于支撑极快的分析查询，通常服务于实时分析、可观测性和数据仓库这类用例。

最近浮现出一种成功的架构模式：把 ClickHouse 与 PostgreSQL 配合，为分析能力提供一层「加速层」。在这个范式里，PostgreSQL 是事务性的真相源，承担以行级操作为主的运维用例；而复杂的分析查询则更适合交给 ClickHouse，用它的列式模型在毫秒级完成聚合计算。这种[互补](https://thenewstack.io/two-sizes-fit-most-postgresql-and-clickhouse/)关系，因两种开源技术之间已有的紧密集成而受益巨大。

![postgres-clickhouse-integration.png](https://clickhouse.com/uploads/postgres_clickhouse_integration_7fb994367a.png)

{{< figure src="/images/posts/clickhouse/blog-0651-migrating-data-between-clickhouse-postgres/01-flow.svg" caption="Postgres 与 ClickHouse 的分工：过滤条件下推到事务库走索引，聚合与 JOIN 回到列式引擎完成，数据不必先落一份副本。" >}}

## 业务场景与数据集

场景：我们在运营一个房产挂牌网站，服务数千名用户。房价会被更新，房源下架或降价时对应的行也会被删除。这非常适合 Postgres，它持有数据的真相源。我们这家虚构的公司还想对这些数据做分析，于是产生了在 Postgres 与 ClickHouse 之间搬数据的需求。

例子里我们用相对小的实例：ClickHouse Cloud 的开发者层（最多 1 TB 存储、16 GB 总内存）和 [Supabase 的免费层](https://supabase.com/pricing)。后者把数据库大小限制在 500 MB。因此我们选了一个规模适中、既符合业务场景又放得进这些实例的数据集：[英国房价数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)。它在我们文档里被广泛使用，只有 2800 万行，基本满足要求。每一行代表过去 20 年英国的一笔房屋交易，字段包括价格、日期和位置。字段的完整说明见[这里](https://www.gov.uk/guidance/about-the-price-paid-data#explanations-of-column-headers-in-the-ppd)。

我们以 Postgres 兼容的 SQL 形式分发这个数据集，可直接插入，从[这里](https://datasets-documentation.s3.eu-west-3.amazonaws.com/uk-house-prices/postgres/uk_prices.sql.tar.gz)下载。

## 加载数据

注册 Supabase 之后，在免费层下新建一个项目，设一个足够安全的密码，然后从设置里拿到数据库端点。

![supabase-db-settings.png](https://clickhouse.com/uploads/supabase_db_settings_7d78deb846.png)

例子中我们全部用 `psql` 客户端执行查询。Supabase 也提供网页客户端，给想远离终端的人。我们的 Postgres schema 如下。我们还建了几个索引，后续查询按理说应该能用上。

```sql
CREATE TABLE uk_price_paid
(
   id integer primary key generated always as identity,
   price INTEGER,
   date Date,
   postcode1 varchar(8),
   postcode2 varchar(3),
   type varchar(13),
   is_new SMALLINT,
   duration varchar(9),
   addr1 varchar(100),
   addr2 varchar(100),
   street varchar(60),
   locality varchar(35),
   town varchar(35),
   district varchar(40),
   county varchar(35)
)

psql -c "CREATE INDEX ON uk_price_paid (type)"
psql -c "CREATE INDEX ON uk_price_paid (town)"
psql -c "CREATE INDEX ON uk_price_paid (extract(year from date))"
```

![supabase-load.gif](https://clickhouse.com/uploads/supabase_load_fbf2381660.gif)

## 几条基础分析查询

在把数据加载进 ClickHouse 之前，先回想一下为什么我们可能要把分析负载挪出 Postgres。注意下面查询的耗时。给出的结果是五次执行中最快的一次。我们也尽量做了优化以利用索引，但欢迎更多建议！

### 英国公寓的年度平均价格

```sql
psql -c "\timing" -c "SELECT
	extract(year from date) as year,
	round(avg(price)) AS price
FROM uk_price_paid
WHERE type = 'flat'
GROUP BY year
ORDER BY year"

 year | price
------+--------
 1995 |  59004
 1996 |  63913
…
 2021 | 310626
 2022 | 298977
(28 rows)

Time: 28535.465 ms (00:28.535)
```

这比预期慢。这条查询的 `EXPLAIN`（[见这里](https://gist.github.com/gingerwizard/1488c3e9701e0ff4f952bfff9250e656)）显示 type 索引没被用上，导致了一次全表扫描。原因是查询计划器依赖表的统计信息。type 列的基数非常低——只有 5 个取值，意味着 3400 万行里有 630 万行是 `flat`，约占总数据集的 1/6。由于 `type='flat'` 的行散布在所有数据块里（每块约 24 行），任意单个数据块里含有 `flat` 值的概率非常高（每块 24 行时是 1/6）。于是查询计划器判断，并行顺序扫描比「读索引再去数据里找对应行」更高效。

> 💡 **译注**：这里的取舍是**选择性（selectivity）**而非索引本身的问题。B-tree 索引的价值在于「只读很少一部分行」，但当命中率高达 1/6、且目标行又均匀散落在所有页里时，走索引变成大量随机 I/O，还不如顺序扫一遍。这也是为什么低基数、分布均匀的过滤条件在 OLTP 库里往往用不上索引——同样的道理在 ClickHouse 里则表现为「主键前缀没命中，只能全扫」。

我的同事 [Vadim Punski](https://github.com/vadimp) 其实提出了一个能显著加速这条查询的办法。解法我们贴在[这里](https://gist.github.com/gingerwizard/429dc2faed3468c2016e5a069939b90a)，但没有采用，因为它对 Postgres 而言是相当糟糕的用法，会带来很大的存储占用。而且这些表结构变更在 Supabase 免费层上也跑不完，因为有 120 秒的查询超时。

### 某个城市里最贵的邮编

从上面的查询我们知道，如果线性扫描更便宜，Postgres 就不会用索引，因为过滤条件的值存在于大多数数据块中。如果我们改按一个不那么常见的城市过滤，比如 Bristol，索引就能被利用起来，查询性能提升非常显著。

```sql
psql -c "\timing" -c "SELECT
      postcode1,
      round(avg(price)) AS price
FROM uk_price_paid WHERE town='BRISTOL'
GROUP BY postcode1
ORDER BY price DESC LIMIT 10"

 postcode1 | price
-----------+--------
 BS1    	| 410726
 BS19  	| 369000
 BS18  	| 337000
 BS40  	| 323854
 BS9   	| 313248
 BS8   	| 301595
 BS41  	| 300802
 BS6   	| 272332
 BS35  	| 260563
 BS36  	| 252943
(10 rows)

Time: 543.364 ms
```

[对应的查询计划](https://gist.github.com/gingerwizard/4c6681954976d0fd5f056d77488333ac)显示我们的索引被用上了。如果你把城市换掉（比如换成 London），Postgres 可能会改用顺序扫描，具体取决于目标城市成交的房产数量。

### 过去 20 年伦敦涨幅最大的邮编

```sql
psql -c "\timing"  -c "SELECT med_2002.postcode1, median_2002, median_2022, round(((median_2022 - median_2002)/median_2002) * 100) AS percent_change FROM (
  SELECT postcode1, PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY price) AS median_2002 FROM uk_price_paid WHERE town = 'LONDON' AND extract(year from date) = '2002' GROUP BY postcode1

) med_2002 INNER JOIN (
  SELECT postcode1, PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY price) AS median_2022 FROM uk_price_paid WHERE town = 'LONDON' AND extract(year from date) = '2022' GROUP BY postcode1
) med_2022 ON med_2002.postcode1=med_2022.postcode1 ORDER BY percent_change DESC LIMIT 10"

 postcode1 | median_2002 | median_2022 | percent_change
-----------+-------------+-------------+----------------
 EC3A  	|   	260000 |	16000000 |        	6054
 SW1A  	|   	525000 |	17500000 |        	3233
 EC2M  	|   	250000 |   4168317.5 |        	1567
 EC3R  	|   	230000 | 	2840000 |        	1135
 W1S   	|   	590000 | 	6410000 |         	986
 WC2A  	|   	255000 | 	2560000 |         	904
 W1K   	|   	550000 | 	5000000 |         	809
 W1F   	|   	280000 | 	2032500 |         	626
 WC1B  	|   	390000 | 	2205000 |         	465
 W1J   	|   	497475 | 	2800000 |         	463
(10 rows)

Time: 8903.676 ms (00:08.904)
```

这条查询其实相当高效。它对 `town` 和 `extract(year from date)` 两个索引都做了[位图扫描](https://www.cybertec-postgresql.com/en/postgresql-indexing-index-scan-vs-bitmap-scan-vs-sequential-scan-basics/)。这显著减少了需要读取的数据量，[查询计划](https://gist.github.com/gingerwizard/97dba6dc9ace47fbd7b8e53bdf8d1887)也印证了这一点，从而加速了查询。

作为 ClickHouse 专家，我们欢迎对这些查询的进一步优化，也欢迎除了「强行走索引」之外的替代思路！

后面我们会在 ClickHouse 的开发者实例上执行这些查询。这不是一次公平的基准测试，因为底层硬件和可用资源不同。我们也可以利用其他 PostgreSQL 特性进一步优化这些查询，比如 [CLUSTER](https://www.postgresql.org/docs/current/sql-cluster.html)。但我们应该会看到显著的改善，足以说明为什么要把这类负载挪到 ClickHouse。

## 从 ClickHouse 查询 Postgres

我们有好几种在 ClickHouse 里访问 Postgres 数据的方式：

* 使用 [postgresql](https://clickhouse.com/docs/en/sql-reference/table-functions/postgresql) 函数。它为每条查询建立一次连接，把数据流式读进 ClickHouse。简单的 WHERE 子句会在可能时下推（比如用了 ClickHouse 专有函数就不会下推），用来定位匹配的行。匹配行返回之后，聚合、JOIN、排序和 LIMIT 都在 ClickHouse 里完成。
* 用 [PostgreSQL 表引擎](https://clickhouse.com/docs/en/engines/table-engines/integrations/postgresql/#creating-a-table)在 ClickHouse 里建一张表。这样可以把整张 Postgres 表镜像到 ClickHouse。实现上它与 [postgresql](https://clickhouse.com/docs/en/sql-reference/table-functions/postgresql) 函数没有区别，即行的选择仍然尽量下推，但查询语法大幅简化——我们可以像用 ClickHouse 里任何一张表那样用它。
* 用 [PostgreSQL 数据库引擎](https://clickhouse.com/docs/en/engines/database-engines/postgresql)建一个库。这种情况下我们镜像整个数据库，可以使用它所有的表。它还允许我们执行 DDL 命令来修改、删除底层 PostgreSQL 实例中表的列。

前两种在 ClickHouse Cloud 里都已可用，后者很快也会开放。下面我们用前面那几个函数重新跑一遍查询。注意此时数据仍然留在 PostgreSQL，只是在查询执行期间被流式读入 ClickHouse——它不会被持久化到本地 MergeTree 表。这主要用于临时分析和把小的数据集 JOIN 到本地表上。另外，我们的 ClickHouse Cloud 实例与 Supabase 数据库在同一个 AWS 区域，以最小化网络延迟、最大化带宽。

![clickhouse-postgres-options.png](https://clickhouse.com/uploads/clickhouse_postgres_options_217fcacd7b.png)

### 英国公寓的年度平均价格

```sql
SELECT
	toYear(date) AS year,
	round(avg(price)) AS price
FROM postgresql('db.zcxfcrchxescrtxsnxuc.supabase.co', 'postgres', 'uk_price_paid', 'postgres', '<password>')
WHERE type = 'flat'
GROUP BY year
ORDER BY year ASC


┌─year─┬──price─┐
│ 1995 │  59004 │
│ 1996 │  63913 │
...
│ 2021 │ 310626 │
│ 2022 │ 298977 │
└──────┴────────┘

28 rows in set. Elapsed: 26.408 sec. Processed 4.98 million rows, 109.59 MB (175.34 thousand rows/s., 3.86 MB/s.)
```

上面的查询在 Postgres 里同样是一次全扫，结果流到 ClickHouse 后在那里做聚合。性能与直接在 Postgres 上执行相当。

### 某个城市里最贵的邮编

```sql
SELECT
      postcode1,
      round(avg(price)) AS price
FROM postgresql('db.zcxfcrchxescrtxsnxuc.supabase.co', 'postgres', 'uk_price_paid', 'postgres', '<password>') WHERE town='BRISTOL' AND postcode1 != ''
GROUP BY postcode1
ORDER BY price DESC LIMIT 10

┌─postcode1─┬──price─┐
│ BS1    	│ 410726 │
│ BS19  	│ 369000 │
│ BS18  	│ 337000 │
│ BS40  	│ 323854 │
│ BS9   	│ 313248 │
│ BS8   	│ 301595 │
│ BS41  	│ 300802 │
│ BS6   	│ 272332 │
│ BS35  	│ 260563 │
│ BS36  	│ 252943 │
└───────────┴────────┘

10 rows in set. Elapsed: 2.362 sec. Processed 424.39 thousand rows, 15.11 MB (143.26 thousand rows/s., 5.10 MB/s.)
```

这次 town 条件被下推到 Postgres，索引在那里被利用起来，减少了返回给 ClickHouse 的数据量。性能很大程度上取决于两个数据库之间的带宽和连通性。尽管处于同一个 AWS 区域，我们仍观察到一些额外开销，但性能依然可比。

### 过去 20 年伦敦涨幅最大的邮编

```sql
SELECT
	med_2002.postcode1,
	median_2002,
	median_2022,
	round(((median_2022 - median_2002) / median_2002) * 100) AS percent_change
FROM
(
	SELECT
    	postcode1,
    	median(price) AS median_2002
	FROM postgresql('db.zcxfcrchxescrtxsnxuc.supabase.co', 'postgres', 'uk_price_paid', 'postgres', '<password>')
	WHERE (town = 'LONDON') AND (toYear(date) = '2002')
	GROUP BY postcode1
) AS med_2002
INNER JOIN
(
	SELECT
    	postcode1,
    	median(price) AS median_2022
	FROM postgresql('db.zcxfcrchxescrtxsnxuc.supabase.co', 'postgres', 'uk_price_paid', 'postgres', '<password>')
	WHERE (town = 'LONDON') AND (toYear(date) = '2022')
	GROUP BY postcode1
) AS med_2022 ON med_2002.postcode1 = med_2022.postcode1
ORDER BY percent_change DESC
LIMIT 10

┌─postcode1─┬─median_2002─┬─median_2022─┬─percent_change─┐
│ EC3A  	│   	260000 │	16000000 │        	6054 │
│ SW1A  	│   	525000 │	17500000 │        	3233 │
│ EC2M  	│   	250000 │   4168317.5 │        	1567 │
│ EC3R  	│   	230000 │ 	2840000 │        	1135 │
│ W1S   	│   	590000 │ 	6410000 │         	986 │
│ WC2A  	│   	255000 │ 	2560000 │         	904 │
│ W1K   	│   	550000 │ 	5000000 │         	809 │
│ W1F   	│   	280000 │ 	2032500 │         	626 │
│ WC1B  	│   	390000 │ 	2205000 │         	465 │
│ W1J   	│   	497475 │ 	2800000 │         	463 │
└───────────┴─────────────┴─────────────┴────────────────┘

10 rows in set. Elapsed: 59.859 sec. Processed 4.25 million rows, 157.75 MB (71.04 thousand rows/s., 2.64 MB/s.)
```

这条查询明显比直接在 Postgres 上执行慢很多。这主要可归因于 `toYear(date)` 没能下推到 Postgres——在那里 `(extract(year from date))` 索引本可以被利用。此外这条查询会从 Postgres 流式读取两次结果——JOIN 的每一侧各一次。

不过我们可以改写这条查询，用 ClickHouse 的条件聚合函数 [medianIf](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators/#-if)。它既更简单直观，也更快——因为它避免了 JOIN 和对 Postgres 表的两次读取。

```sql
SELECT
	postcode1,
	medianIf(price, toYear(date) = 2002) AS median_2002,
	medianIf(price, toYear(date) = 2022) AS median_2022,
	round(((median_2022 - median_2002) / median_2002) * 100) AS percent_change
FROM postgresql('db.zcxfcrchxescrtxsnxuc.supabase.co', 'postgres', 'uk_price_paid', 'postgres', '<password>')
WHERE town = 'LONDON'
GROUP BY postcode1
ORDER BY percent_change DESC
LIMIT 10

┌─postcode1─┬─median_2002─┬─median_2022─┬─percent_change─┐
│ EC3A  	│   	260000 │	16000000 │        	6054 │
│ SW1A  	│   	525000 │	17500000 │        	3233 │
│ EC2M  	│   	250000 │   4168317.5 │        	1567 │
│ EC3R  	│   	230000 │ 	2840000 │        	1135 │
│ W1S   	│   	590000 │ 	6410000 │         	986 │
│ WC2A  	│   	255000 │ 	2560000 │         	904 │
│ W1K   	│   	550000 │ 	5000000 │         	809 │
│ W1F   	│   	280000 │ 	2032500 │         	626 │
│ WC1B  	│   	390000 │ 	2205000 │         	465 │
│ W1J   	│   	497475 │ 	2800000 │         	463 │
└───────────┴─────────────┴─────────────┴────────────────┘

10 rows in set. Elapsed: 36.166 sec. Processed 2.13 million rows, 78.88 MB (58.79 thousand rows/s., 2.18 MB/s.)
```

改用表引擎在语法上更简单。最简单的建法是下面这个 `CREATE AS` 语法。ClickHouse 在本地建表时，会把 Postgres 里的类型映射成等价的 ClickHouse 类型——随后的 `SHOW CREATE AS` 语句可以看到结果。注意我们用了 `external_table_functions_use_nulls = 0` 这个设置，确保 Null 值以默认值表示（而不是 `Null`）。如果设为 1（默认值），ClickHouse 会为每一列创建 [Nullable](https://clickhouse.com/docs/en/sql-reference/data-types/nullable/) 变体。

```sql
CREATE TABLE uk_price_paid_postgresql AS postgresql('db.zcxfcrchxescrtxsnxuc.supabase.co', 'postgres', 'uk_price_paid', 'postgres', '<password>')

SHOW CREATE TABLE uk_price_paid_postgresql

CREATE TABLE default.uk_price_paid_postgresql
(
	`id` Int32,
	`price` Int32,
	`date` Date,
	`postcode1` String,
	`postcode2` String,
	`type` String,
	`is_new` Int16,
	`duration` String,
	`addr1` String,
	`addr2` String,
	`street` String,
	`locality` String,
	`town` String,
	`district` String,
	`county` String
) AS postgresql('db.zcxfcrchxescrtxsnxuc.supabase.co', 'postgres', 'uk_price_paid', 'postgres', '[HIDDEN]')
```

这样我们之前的查询就简单了一点，结果相同。

```sql
SELECT
	postcode1,
	medianIf(price, toYear(date) = 2002) AS median_2002,
	medianIf(price, toYear(date) = 2022) AS median_2022,
	round(((median_2022 - median_2002) / median_2002) * 100) AS percent_change
FROM uk_price_paid_postgresql
WHERE town = 'LONDON'
GROUP BY postcode1
ORDER BY percent_change DESC
LIMIT 10

┌─postcode1─┬─median_2002─┬─median_2022─┬─percent_change─┐
│ EC3A  	│   	260000 │	16000000 │        	6054 │
│ SW1A  	│   	525000 │	17500000 │        	3233 │
│ EC2M  	│   	250000 │   4168317.5 │        	1567 │
│ EC3R  	│   	230000 │ 	2840000 │        	1135 │
│ W1S   	│   	590000 │ 	6410000 │         	986 │
│ WC2A  	│   	255000 │ 	2560000 │         	904 │
│ W1K   	│   	550000 │ 	5000000 │         	809 │
│ W1F   	│   	280000 │ 	2032500 │         	626 │
│ WC1B  	│   	390000 │ 	2205000 │         	465 │
│ W1J   	│   	497475 │ 	2800000 │         	463 │
└───────────┴─────────────┴─────────────┴────────────────┘

10 rows in set. Elapsed: 28.531 sec. Processed 2.13 million rows, 78.88 MB (74.52 thousand rows/s., 2.76 MB/s.)
```

我们也可以显式定义表类型，而不依赖 `SHOW CREATE AS`。

```sql
CREATE TABLE default.uk_price_paid_v2
(
	`price` UInt32,
	`date` Date,
	`postcode1` String,
	`postcode2` String,
	`type` Enum8('other' = 0, 'terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4),
	`is_new` UInt8,
	`duration` Enum8('unknown' = 0, 'freehold' = 1, 'leasehold' = 2),
	`addr1` String,
	`addr2` String,
	`street` String,
	`locality` String,
	`town` String,
	`district` String,
	`county` String
)
ENGINE = PostgreSQL('db.zcxfcrchxescrtxsnxuc.supabase.co', 'postgres', 'uk_price_paid', 'postgres', '<password>')
```

关于性能，有几点值得记下：

* 如果过滤条件足够简单，即 `=`、`!=`、`>`、`>=`、`<`、`<=` 和 `IN`，ClickHouse 可以把它们下推，从而有可能利用 Postgres 的索引。如果条件里含 ClickHouse 专有函数（或者 Postgres 自己判断全表扫描是最佳执行方式），就会做全表扫描，Postgres 索引不会被利用。因为整个数据集需要流回 ClickHouse，这会导致查询在不同位置执行的性能差异巨大。如果带宽不是瓶颈，而且即便直接执行 Postgres 也必须全表扫描，那么性能差异就不明显了。
* 如果用 `postgres` 函数或表引擎，要留意从 Postgres 发起的查询数量。在前面的例子里，我们尽量减少函数调用次数来加速。要在这一点和「利用 Postgres 索引减少流回 ClickHouse 的数据量」之间取得平衡。

## 从 Postgres 到 ClickHouse

到目前为止，我们只是把查询下推到 Postgres。虽然这对临时分析和查询小数据集偶尔有用，但你最终会想利用 ClickHouse 的 MergeTree 表及其在分析查询上的性能。在 Postgres 与 ClickHouse 之间搬数据，简单到只需 `INSERT INTO x SELECT FROM` 语法。

![postgres-db-engine.png](https://clickhouse.com/uploads/postgres_db_engine_026ea3f9f2.png)

下面的例子里，我们建一张表，尝试把 Supabase 上托管的 Postgres 实例里的数据插进去：

```sql
CREATE TABLE default.uk_price_paid
(
   `price` UInt32,
   `date` Date,
   `postcode1` LowCardinality(String),
   `postcode2` LowCardinality(String),
   `type` Enum8('other' = 0, 'terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4),
   `is_new` UInt8,
   `duration` Enum8('unknown' = 0, 'freehold' = 1, 'leasehold' = 2),
   `addr1` String,
   `addr2` String,
   `street` LowCardinality(String),
   `locality` LowCardinality(String),
   `town` LowCardinality(String),
   `district` LowCardinality(String),
   `county` LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY (type, town, postcode1, postcode2)

INSERT INTO uk_price_paid_v2 SELECT * EXCEPT id
FROM postgresql('db.zcxfcrchxescrtxsnxuc.supabase.co', 'postgres', 'uk_price_paid', 'postgres', '<password>')

↘ Progress: 21.58 million rows, 3.99 GB (177.86 thousand rows/s., 32.89 MB/s.)                                                                                                                                                                                                                   	(0.5 CPU, 39.00 MB RAM)
0 rows in set. Elapsed: 121.361 sec. Processed 21.58 million rows, 3.99 GB (177.86 thousand rows/s., 32.89 MB/s.)

Received exception from server (version 22.11.1):
Code: 1001. DB::Exception: Received from oxvdst5xzq.us-west-2.aws.clickhouse.cloud:9440. DB::Exception: pqxx::sql_error: Failure during '[END COPY]': ERROR:  canceling statement due to statement timeout
. (STD_EXCEPTION)
```

在上面的例子里，我们试图从 Supabase 拉取全部 2800 万行。可惜由于 Supabase 施加了[查询全局 2 分钟时限](https://supabase.com/docs/guides/database/timeouts)，这条查询跑不完。绕开的办法是按 type 列过滤，分几次取子集——每条查询都能利用下推的过滤条件，在 2 分钟内完成。

```sql
INSERT INTO uk_price_paid SELECT * EXCEPT id FROM postgresql('db.zcxfcrchxescrtxsnxuc.supabase.co', 'postgres', 'uk_price_paid', 'postgres', '<password>') WHERE type = 'other'

INSERT INTO uk_price_paid SELECT * EXCEPT id FROM postgresql('db.zcxfcrchxescrtxsnxuc.supabase.co', 'postgres', 'uk_price_paid', 'postgres', '<password>') WHERE type = 'detached'

INSERT INTO uk_price_paid SELECT * EXCEPT id FROM postgresql('db.zcxfcrchxescrtxsnxuc.supabase.co', 'postgres', 'uk_price_paid', 'postgres', '<password>') WHERE type = 'flat'

INSERT INTO uk_price_paid SELECT * EXCEPT id FROM postgresql('db.zcxfcrchxescrtxsnxuc.supabase.co', 'postgres', 'uk_price_paid', 'postgres', '<password>') WHERE type = 'terraced'

INSERT INTO uk_price_paid SELECT * EXCEPT id FROM postgresql('db.zcxfcrchxescrtxsnxuc.supabase.co', 'postgres', 'uk_price_paid', 'postgres', '<password>') WHERE type = 'semi-detached'
```

截至本文写作时，要绕开这些查询限制，用户需要按一个基数合适的列切分数据。不过其他服务或自管理实例可能不会有这个限制。

有了新的 MergeTree 表，我们就可以直接在 ClickHouse 里执行之前的查询。

### 英国公寓的年度平均价格

```sql
SELECT
	toYear(date) AS year,
	round(avg(price)) AS price
FROM uk_price_paid
WHERE type = 'flat'
GROUP BY year
ORDER BY year ASC

┌─year─┬──price─┐
│ 1995 │  59004 │
│ 1996 │  63913 │
│ 1997 │  72302 │
│ 1998 │  80775 │
│ 1999 │  93646 │
...
│ 2019 │ 300938 │
│ 2020 │ 319547 │
│ 2021 │ 310626 │
│ 2022 │ 298977 │
└──────┴────────┘

28 rows in set. Elapsed: 0.079 sec. Processed 5.01 million rows, 35.07 MB (63.05 million rows/s., 441.37 MB/s.)
```

### 某个城市里最贵的邮编

```sql
SELECT
	postcode1,
	round(avg(price)) AS price
FROM uk_price_paid
WHERE (town = 'BRISTOL') AND (postcode1 != '')
GROUP BY postcode1
ORDER BY price DESC
LIMIT 10

┌─postcode1─┬──price─┐
│ BS1    	│ 410726 │
│ BS19  	│ 369000 │
│ BS18  	│ 337000 │
│ BS40  	│ 323854 │
│ BS9   	│ 313248 │
│ BS8   	│ 301595 │
│ BS41  	│ 300802 │
│ BS6   	│ 272332 │
│ BS35  	│ 260563 │
│ BS36  	│ 252943 │
└───────────┴────────┘

10 rows in set. Elapsed: 0.077 sec. Processed 27.69 million rows, 30.21 MB (358.86 million rows/s., 391.49 MB/s.)
```

### 过去 20 年伦敦涨幅最大的邮编

```sql
SELECT
	postcode1,
	medianIf(price, toYear(date) = 2002) AS median_2002,
	medianIf(price, toYear(date) = 2022) AS median_2022,
	round(((median_2022 - median_2002) / median_2002) * 100) AS percent_change
FROM uk_price_paid
WHERE town = 'LONDON'
GROUP BY postcode1
ORDER BY percent_change DESC

┌─postcode1─┬─median_2002─┬─median_2022─┬─percent_change─┐
│ EC3A  	│   	260000 │	16000000 │        	6054 │
│ SW1A  	│   	525000 │	17500000 │        	3233 │
│ EC2M  	│   	250000 │   4168317.5 │        	1567 │
│ EC3R  	│   	230000 │ 	2840000 │        	1135 │
│ W1S   	│   	590000 │ 	6410000 │         	986 │

191 rows in set. Elapsed: 0.062 sec. Processed 2.62 million rows, 19.45 MB (41.98 million rows/s., 311.48 MB/s.)
```

这里的查询性能差异是巨大的。为保持透明，除了「ClickHouse 在分析查询上更快」之外还有一些原因：

* 这是 ClickHouse Cloud 里的开发者实例，8 GB 内存、2 个核。我们看不到每个 Supabase 实例分到的资源，但那很可能更多。
* 所有查询都执行了 5 次，取其中最小值。这样能保证我们用到两个数据库的「热」性能，并利用文件系统缓存。
* 我们为 ClickHouse 表优化了主键，以尽量减少扫描的行数。

尽管有这些差异，ClickHouse 在线性扫描和分析型查询上明显更强，尤其是当主键能被利用时——这一点也被我们[更严格的基准测试](https://benchmark.clickhouse.com)反复证实。

## 结论

在这个系列的第一篇里，我们展示了 ClickHouse 与 Postgres 如何互补，并用例子演示了如何借助 ClickHouse 原生的函数和表引擎在两者之间毫不费力地搬数据。下一篇我们会展示如何用 Postgres 支撑字典，让字典自动保持同步，并用来加速 JOIN 查询。

与此同时，如果你想进一步了解我们的 Postgres 集成，我们有[关于数据摄入的免费培训课程](https://learn.clickhouse.com/visitor_catalog_class/show/912833/)，对这些话题有充分覆盖。

---

## 总结

- **三条集成路径按「持久化」程度区分**：`postgresql()` 函数是每条查询现连现读、不落盘；表引擎把一张表映射成 ClickHouse 表，语法更短；库引擎映射整个库并能下发 DDL——前者适合临时分析和小表 JOIN，后两者才适合常态化查询。
- **下推是性能的决定因素**：`=`、`!=`、`>`、`>=`、`<`、`<=`、`IN` 可以下推，`toYear(date)` 这类 ClickHouse 函数不行。这解释了为什么「伦敦涨幅」查询走函数版要 59.9 秒，而改写成 `medianIf` 后只要 36.2 秒。
- **不要用 OLTP 库硬扛分析**：`type='flat'` 占 1/6、且均匀散落，索引反而比顺序扫描更贵；Postgres 的计划器做了正确的选择，只是这个选择对分析型负载来说太慢。
- **数据搬运用 `INSERT INTO ... SELECT`**，但要注意源端的语句超时。Supabase 免费层限 2 分钟，必须按低基数列（如 `type`）切批；自建实例通常没有这个限制。
- **基准的公允性要自己打折扣**：作者明确列出三条不对等因素（实例规格、取 5 次最快、主键针对性优化），并指向更严格的 benchmark.clickhouse.com。
- 一句话概括：Postgres 管事实与事务，ClickHouse 管聚合与扫描，两者之间的桥接点只有一个变量——过滤条件能否下推。
