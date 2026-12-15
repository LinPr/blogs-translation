# ClickHouse 与 PostgreSQL：天作之合（下）

> 原文标题：ClickHouse and PostgreSQL - a Match Made in Data Heaven - part 2
> 原文链接：https://clickhouse.com/blog/migrating-data-between-clickhouse-postgres-part-2
> 发布日期：2023-01-26

---

## 核心要点

- 本篇解决两件事：用 **Postgres 支撑的字典**替代 JOIN 加速查询，以及用**「反向 ETL」**把分析结果推回 Postgres。
- 同一个「按 ISO 3166-2 区域统计 20 年涨幅」的查询：Postgres 直跑 `48.5 s`，ClickHouse 里 JOIN Postgres 表引擎 `4.1 s`，换成字典后 **`0.44 s`**——快了约 9 倍，且不再需要 JOIN。
- 字典的关键配置是 `LIFETIME(300)` 加 `invalidate_query 'SELECT max(id) as mid FROM uk_postcode_to_iso'`：前者定时兜底，后者靠单值变化触发真正重载。
- 映射表留在 Postgres 的理由是它会**频繁变更**（皇家邮政会调整邮编），而 `LAYOUT(complex_key_hashed())` 让这份 127 万行的映射在 ClickHouse 里以内存哈希表存在。
- 反向 ETL 用 `CREATE TABLE ... AS postgresql(...)` 把 ClickHouse 表指向 Postgres 目标表，再 `INSERT INTO summary_prices SELECT ...` 直接写回，耗时 `25.7 s`、处理 2769 万行。
- 预计算摘要让面向用户的应用只跑一条按 `postcode1`、`type`、`is_new`、`duration` 过滤的简单查询，重计算完全留在 ClickHouse。

## 导读

第二篇接着上一篇的数据集往下走，但方向变了：不再是「把 Postgres 的数据拉过来算」，而是「让 Postgres 成为 ClickHouse 的一部分」。作者先演示一个三表 JOIN 的慢查询，再把它替换成 Postgres 支撑的字典，性能从 4 秒掉到 0.44 秒。后半段反过来，把按月、按邮编聚合的价格分位数结果写回 Postgres 的摘要表，供面向用户的站点直接读取。读完你会知道字典里 `invalidate_query` 到底在做什么，以及「反向 ETL」在什么场景下值得做。

---

> 本文中的许多做法仍然有效，但内容写于 2023 年。关于从 Postgres 迁移数据到 ClickHouse 的最新指引，建议查阅更新的资料——主要是 ClickPipes，即 ClickHouse Cloud 的托管数据摄入管道，它现在已支持[通过 CDC 把 Postgres 数据摄入 ClickHouse](https://clickhouse.com/docs/integrations/clickpipes/postgres)。

![clickhouse-postgresql.png](https://clickhouse.com/uploads/clickhouse_postgresql_1d123677ea.png)

## 简介

本文延续我们关于 ClickHouse 中 Postgres 集成的系列。在[上一篇](https://clickhouse.com/blog/migrating-data-between-clickhouse-postgres)里，我们探讨了 Postgres 函数和表引擎，演示了用户如何把事务数据从 Postgres 搬到 ClickHouse 做分析负载。本篇里，我们展示 Postgres 数据还可以与流行的 ClickHouse 字典特性结合，用来加速查询——具体来说就是 JOIN。最后，我们演示如何用 Postgres 表引擎把分析查询的结果从 ClickHouse 推回 Postgres。这个「反向 ELT」流程适用于这样的场景：用户需要在面向最终用户的应用里展示汇总数据，但希望把这些统计的重计算卸载给 ClickHouse。

如果你想更深入地动手这些例子并复现它们，ClickHouse Cloud 是个很好的起点——[起一个集群，领 300 美元免费额度](https://clickhouse.cloud/signUp?loc=blog&ajs_aid=b44bb600-929d-4c35-9f15-21edd1872094)，把数据导进去，基础设施交给我们，然后开始查。

本篇的例子依然只用 ClickHouse Cloud 里的开发实例。Postgres 实例我们也继续用 [Supabase](https://supabase.com/)，它提供的免费层额度相当慷慨，足够跑这些例子。我们假设用户已按[上一篇博客](https://clickhouse.com/blog/migrating-data-between-clickhouse-postgres)的步骤把英国房价数据集加载进了 ClickHouse。这个数据集也可以不经过 Postgres，按[这里](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid/)的步骤直接加载。

{{< figure src="/images/posts/clickhouse/blog-0652-migrating-data-between-clickhouse-postgres-part-2/01-flow.svg" caption="字典的运作方式：映射表仍留在 Postgres，ClickHouse 只在内存里维护一份哈希索引，靠 LIFETIME 与 invalidate_query 决定何时重载。" >}}

## 用 Postgres 支撑字典

正如我们在[之前的博客](https://clickhouse.com/blog/faster-queries-dictionaries-clickhouse)里强调过的，字典可以用来加速 ClickHouse 查询，尤其是涉及 JOIN 的那些。考虑下面这个例子：我们想找出英国（按 ISO 3166-2）过去 20 年价格涨幅最大的区域。注意 ISO 3166-2 编码与邮编不同，代表更大的区域范围；但更重要的是，它便于在 Superset 这类工具里做数据可视化。

这个 JOIN 需要我们使用一份邮编到区域编码的映射表，可以下载并加载到 `codes` 表里，如下所示。它有超过 100 万行，载入我们的 Supabase 免费层实例大约需要一分钟。我们先假设这份数据目前只在 Postgres 里，所以就在 Postgres 里做 JOIN 来回答这个查询。

注意：我们的邮编到 ISO 3166-2 编码映射，是从房价数据集结合 play.clickhouse.com 环境里存在的[区域编码清单](https://gist.github.com/gingerwizard/07044995d259c5f82582da4d6f9cf3f8)生成的。因此这个数据集虽然够我们用，但并不完整也不穷尽，只覆盖房价数据集里出现过的邮编。生成文件的查询见[这里](https://gist.github.com/gingerwizard/b863d765e9df46994145982d7f7a6c82)。

```sql
wget https://datasets-documentation.s3.amazonaws.com/uk-house-prices/postgres/uk_postcode_to_iso.sql

psql -c "CREATE TABLE uk_postcode_to_iso
(
        id serial,
    	postcode varchar(8) primary key,
    	iso_code char(6)
);"

psql -c "CREATE INDEX ON uk_postcode_to_iso (iso_code);"
psql < uk_postcode_to_iso.sql

psql -c "select count(*) from uk_postcode_to_iso;"
  count
---------
 1272836
(1 row)

psql -c "\timing" -c "SELECT iso_code, round(avg(((median_2022 - median_2002)/median_2002) * 100)) AS percent_change FROM (
  SELECT postcode1 || ' ' || postcode2 AS postcode, PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY price) AS median_2002 FROM uk_price_paid WHERE extract(year from date) = '2002' GROUP BY postcode
) med_2002 INNER JOIN (
  SELECT postcode1 || ' ' || postcode2 AS postcode, PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY price) AS median_2022 FROM uk_price_paid WHERE extract(year from date) = '2022' GROUP BY postcode
) med_2022 ON med_2002.postcode=med_2022.postcode INNER JOIN (
	SELECT iso_code, postcode FROM uk_postcode_to_iso
) postcode_to_iso ON med_2022.postcode=postcode_to_iso.postcode GROUP BY iso_code ORDER BY percent_change DESC LIMIT 10;"

Timing is on.

iso_code | percent_change
----------+----------------
 GB-TOF   |        	403
 GB-KEC   |        	380
 GB-MAN   |        	360
 GB-SLF   |        	330
 GB-BGW   |        	321
 GB-HCK   |        	313
 GB-MTY   |        	306
 GB-AGY   |        	302
 GB-RCT   |        	293
 GB-BOL   |        	292
(10 rows)

Time: 48523.927 ms (00:48.524)
```

这条查询相当复杂，也[比上一篇里的查询更贵](https://clickhouse.com/blog/migrating-data-between-clickhouse-postgres)——上一篇只算了伦敦涨幅最大的邮编。这里没机会利用 town 索引，虽然我们可以用 `EXTRACT(year FROM date)` 索引，[EXPLAIN 也证实了这一点](https://gist.github.com/gingerwizard/029bd291cbd028c292153f63dada0868)。

我们也可以把这份 ISO 编码数据加载进一张 ClickHouse 表，然后重做这个 JOIN，必要时调整语法。另一种做法是，我们可能倾向于把映射留在 Postgres，因为它会[相当频繁地变更](https://www.centralmailing.co.uk/blog/royal-mail-is-celebrating-40-years-since-the-introduction-of-post-codes/)。如果在 ClickHouse 里做 JOIN，得到的查询如下。注意我们用 [PostgreSQL 表](https://clickhouse.com/docs/en/engines/table-engines/integrations/postgresql)引擎建了 `uk_postcode_to_iso`，相比用 [postgres 函数](https://clickhouse.com/docs/en/sql-reference/table-functions/postgresql)简化了查询语法。

![postgres_table_join.png](https://clickhouse.com/uploads/postgres_table_join_5668fc2fb7.png)

```sql
CREATE TABLE uk_postcode_to_iso AS postgresql('db.zcxfcrchxescrtxsnxuc.supabase.co', 'postgres', 'uk_postcode_to_iso', 'postgres', '<password>')

SELECT
	iso_code,
	round(avg(percent_change)) AS avg_percent_change
FROM
(
	SELECT
    	postcode,
    	medianIf(price, toYear(date) = 2002) AS median_2002,
    	medianIf(price, toYear(date) = 2022) AS median_2022,
    	((median_2022 - median_2002) / median_2002) * 100 AS percent_change
	FROM uk_price_paid
	GROUP BY concat(postcode1, ' ', postcode2) AS postcode
	HAVING isNaN(percent_change) = 0
) AS med_by_postcode
INNER JOIN uk_postcode_to_iso ON uk_postcode_to_iso.postcode = med_by_postcode.postcode
GROUP BY iso_code
ORDER BY avg_percent_change DESC
LIMIT 10

┌─iso_code─┬─avg_percent_change─┐
│ GB-TOF   │            	403 │
│ GB-KEC   │            	380 │
│ GB-MAN   │            	360 │
│ GB-SLF   │            	330 │
│ GB-BGW   │            	321 │
│ GB-HCK   │            	313 │
│ GB-MTY   │            	306 │
│ GB-AGY   │            	302 │
│ GB-RCT   │            	293 │
│ GB-BOL   │            	292 │
└──────────┴────────────────────┘

10 rows in set. Elapsed: 4.131 sec. Processed 29.01 million rows, 305.27 MB (7.02 million rows/s., 73.90 MB/s.)
```

这个性能还不理想。与其为映射建一张 ClickHouse 表，我们可以按下面这样建一个 Postgres 支撑的字典：

```sql
CREATE DICTIONARY uk_postcode_to_iso_dict
(
`postcode` String,
`iso_code` String
)
PRIMARY KEY postcode
SOURCE(POSTGRESQL(
   port 5432
   host 'db.ebsmckuuiwnvyiniuvdt.supabase.co'
   user 'postgres'
   password '<password>'
   db 'postgres'
   table 'uk_postcode_to_iso'
   invalidate_query 'SELECT max(id) as mid FROM uk_postcode_to_iso'
))
LIFETIME(300)
LAYOUT(complex_key_hashed())

//force loading of dictionary
SELECT dictGet('uk_postcode_to_iso_dict', 'iso_code', 'BA5 1PD')

┌─dictGet('uk_postcode_to_iso_dict', 'iso_code', 'BA5 1PD')─┐
│ GB-SOM                                                	│
└───────────────────────────────────────────────────────────┘

1 row in set. Elapsed: 0.885 sec.
```

这个字典会按 `LIFETIME` 子句周期性更新，自动同步任何变更。本案例中我们还定义了一个 [`invalidate_query`](https://clickhouse.com/docs/en/sql-reference/dictionaries/external-dictionaries/external-dicts-dict-sources#postgresql) 子句，它通过返回单个值来控制何时需要从源重新加载数据集。如果这个值变了，字典就重载——在本例中，就是 max id 变化时。在生产场景里，我们可能更希望写一条能通过修改时间字段检测更新的查询。

> 💡 **译注**：`LIFETIME(300)` 和 `invalidate_query` 解决的不是同一个问题。`LIFETIME` 是**兜底**：即便什么都没变，300 秒后也要重新拉一次，避免映射悄悄过期；`invalidate_query` 是**提前判断**：每轮只需在源端跑一条极轻的 `SELECT max(id)`，值没变就跳过整表重传。所以前者决定「最迟多久」，后者决定「能不能更早」。用 `max(id)` 只在纯追加表上成立——如果有 UPDATE，就得换成 `max(updated_at)` 之类的字段。

![postgres_dictionary.png](https://clickhouse.com/uploads/postgres_dictionary_7319d09577.png)

有了这个字典，我们现在可以改写查询，利用「这张表常驻内存、查找极快」这一点。注意我们同时也避开了 JOIN：

```sql
SELECT
	iso_code,
	round(avg(percent_change)) AS avg_percent_change
FROM
(
	SELECT
    	dictGet('uk_postcode_to_iso_dict', 'iso_code', postcode) AS iso_code,
    	medianIf(price, toYear(date) = 2002) AS median_2002,
    	medianIf(price, toYear(date) = 2022) AS median_2022,
    	((median_2022 - median_2002) / median_2002) * 100 AS percent_change
	FROM uk_price_paid
	GROUP BY concat(postcode1, ' ', postcode2) AS postcode
	HAVING isNaN(percent_change) = 0
)
GROUP BY iso_code
ORDER BY avg_percent_change DESC
LIMIT 10

┌─iso_code─┬─avg_percent_change─┐
│ GB-TOF   │            	403 │
│ GB-KEC   │            	380 │
│ GB-MAN   │            	360 │
│ GB-SLF   │            	330 │
│ GB-BGW   │            	321 │
│ GB-HCK   │            	313 │
│ GB-MTY   │            	306 │
│ GB-AGY   │            	302 │
│ GB-RCT   │            	293 │
│ GB-BOL   │            	292 │
└──────────┴────────────────────┘

10 rows in set. Elapsed: 0.444 sec. Processed 27.73 million rows, 319.84 MB (62.47 million rows/s., 720.45 MB/s.)
```

好多了。有兴趣的读者可以把这份数据画在 Superset 这类能解释 ISO 编码的工具里——类似例子见[我们之前关于 Superset 的博客](https://clickhouse.com/blog/visualizing-data-with-superset)。

![uk_codes.png](https://clickhouse.com/uploads/uk_codes_32da86b9b0.png)

## 把结果推回 Postgres

到目前为止，我们演示了把数据从 Postgres 搬到 ClickHouse 做分析负载的价值。如果把这看成 ETL 流程，那么很可能在某个时刻我们会想反过来，把分析结果加载回 Postgres。用本系列前面提过的同一个[表引擎](https://clickhouse.com/docs/en/engines/table-engines/integrations/postgresql#usage-example)就能做到。

![postgres_insert_select.png](https://clickhouse.com/uploads/postgres_insert_select_d8dc6cb3c7.png)

假设我们想把每月成交的汇总统计推回 Postgres，按邮编、类型、是否新房、以及产权是 freehold 还是 leasehold 分组。我们那个虚构的网站会在每个房源页面上展示这些统计，帮用户理解某个区域的历史市场行情。此外，他们还希望能按时间展示这些统计。为了降低生产 Postgres 实例的负载，他们把这项计算卸载到 ClickHouse，并定期把结果推回一张摘要表。

> 实际上这并不是一条特别重的查询，大概也可以直接在 Postgres 里定时跑。

下面我们先建一个由 Postgres 支撑的 ClickHouse 数据库，再建表并插入分析查询的结果。

```sql
CREATE TABLE summary_prices(
postcode1 varchar(8),
            	type varchar(13),
            	is_new SMALLINT,
            	duration varchar(9),
            	sold integer,
            	month Date,
            	avg_price integer,
            	quantile_prices integer[]);

// create Postgres engine table in ClickHouse
CREATE TABLE summary_prices AS postgresql('db.zcxfcrchxescrtxsnxuc.supabase.co', 'postgres', 'summary_prices', 'postgres', '<password>')

//check connectivity
SELECT count()
FROM summary_prices

┌─count()─┐
│       0 │
└─────────┘

1 row in set. Elapsed: 0.337 sec.

// insert the result of our query to Postgres
INSERT INTO summary_prices SELECT
	postcode1,
	type,
	is_new,
	duration,
	count() AS sold,
	month,
	avg(price) AS avg_price,
	quantilesExactExclusive(0.25, 0.5, 0.75, 0.9, 0.95, 0.99)(price) AS quantile_prices
FROM uk_price_paid
WHERE postcode1 != ''
GROUP BY
	toStartOfMonth(date) AS month,
	postcode1,
	type,
	is_new,
	duration
ORDER BY
	postcode1 ASC,
	type ASC,
	is_new ASC,
	duration ASC,
	month ASC

0 rows in set. Elapsed: 25.714 sec. Processed 27.69 million rows, 276.98 MB (775.43 thousand rows/s., 7.76 MB/s.)
```

现在我们的网站只需跑一条简单查询，就能取到某个区域、某种房型的历史价格统计。

```sql
postgres=> SELECT postcode1, month, avg_price, quantile_prices FROM summary_prices WHERE postcode1='BA5' AND type='detached' AND is_new=0 and duration='freehold' LIMIT 10;
 postcode1 |   month    | avg_price |              quantile_prices
-----------+------------+-----------+--------------------------------------------
 BA5       | 1995-01-01 |    108000 | {64000,100000,160000,160000,160000,160000}
 BA5       | 1995-02-01 |     95142 | {86500,100000,115000,130000,130000,130000}
 BA5       | 1995-03-01 |    138991 | {89487,95500,174750,354000,354000,354000}
 BA5       | 1995-04-01 |     91400 | {63750,69500,130000,165000,165000,165000}
 BA5       | 1995-05-01 |    110625 | {83500,94500,149750,170000,170000,170000}
 BA5       | 1995-06-01 |    124583 | {79375,118500,173750,185000,185000,185000}
 BA5       | 1995-07-01 |    126375 | {88250,95500,185375,272500,272500,272500}
 BA5       | 1995-08-01 |    104416 | {67500,95000,129750,200000,200000,200000}
 BA5       | 1995-09-01 |    103000 | {70000,97000,143500,146000,146000,146000}
 BA5       | 1995-10-01 |     90800 | {58375,72250,111250,213700,223000,223000}
(10 rows)
```

## 结论

在这个系列中，我们展示了 ClickHouse 与 Postgres 如何互补，并用例子演示了如何借助 ClickHouse 原生的函数和表引擎在两个数据库之间毫不费力地搬数据。具体到本篇，我们讲了一个 Postgres 支撑的字典，以及如何用它来加速那些涉及频繁变更数据集的查询里的 JOIN。最后我们做了一次「反向 ETL」，把分析查询的结果推回 Postgres，供可能面向用户的应用读取。

---

## 总结

- **字典的定位是「把 JOIN 变成点查」**：`complex_key_hashed()` 把 127 万行映射常驻内存，`dictGet(...)` 逐行查表，省掉了 JOIN 的构建与探测成本，4.1 秒降到 0.44 秒。
- **`LIFETIME` 与 `invalidate_query` 分工明确**：前者是最大陈旧时间的兜底，后者用一条极轻的源端查询判断是否需要提前重载；纯追加表用 `max(id)` 就够，有更新就必须换成时间戳字段。
- **映射表留在 Postgres 是刻意的选择**：皇家邮政会调整邮编，这类数据的所有权在事务库一侧；用字典而不是复制表，等于只把「索引」搬过来，把「事实」留在原地。
- **反向 ETL 的价值在卸载计算而非省事**：`INSERT INTO summary_prices SELECT ...` 一次 25.7 秒算出按月分组的分位数，之后面向用户的应用只查预计算好的摘要表。
- **容易踩的坑**：`percent_change` 在除以零或空值时会产出 `NaN`，必须用 `HAVING isNaN(percent_change) = 0` 过滤掉，否则会污染 `avg` 和分组结果。
- 一句话概括：字典把 Postgres 变成一张常驻内存的查找表，反向 ETL 把 ClickHouse 变成一台离线的预计算引擎，两者都不用复制全量数据。
