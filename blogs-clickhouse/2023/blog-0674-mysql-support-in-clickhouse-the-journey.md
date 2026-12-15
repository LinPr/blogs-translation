# 一段 MySQL 兼容之路

> 原文标题：A MySQL Journey
> 原文链接：https://clickhouse.com/blog/mysql-support-in-clickhouse-the-journey
> 发布日期：2023-10-05

---

## 核心要点

- ClickHouse Cloud 通过 MySQL 协议接上了 Looker Studio 与 Tableau Online，用户不必等厂商出官方驱动，就能在 TiB 级数据上直接搭可视化。
- 最先补齐的是两条探测语句 `SHOW COLUMNS` 与 `SHOW KEYS`——BI 工具连上数据库的第一件事就是摸清 schema 与索引。
- 一批 MySQL 函数以别名方式落地：`<=>`、`MAKEDATE`、`STR_TO_DATE`、`REGEXP`、`INSTR`、`TO_DAYS`、`DATE_FORMAT`、`STD`；其中 `DATE_FORMAT` 还顺带补了 `a`、`b`、`c`、`h`、`i`、`k`、`l`、`r`、`s`、`W` 等格式符，ClickHouse 原生用户同样受益。
- 预编译语句（prepared statements）是最大的一笔工作量：Tableau Online 必需，而 `COM_STMT_EXECUTE` 用二进制协议而非文本协议返回结果，实现容错度低得多。
- Cloud 侧还必须改 Istio Proxy：MySQL 要求服务端先发第一个包再升级 TLS，而多数客户端在握手中不发送 SNI，于是改用 `mysql4<subdomain>` 形式的数据库用户名承载路由信息。
- 官方仍建议条件允许时改写成原生语法：同一个需求用 `argMax` 替掉 `INNER JOIN` 后，耗时 0.098 s → 0.047 s，峰值内存 871 MiB → 421 MiB。

## 导读

「把 ClickHouse 接到 BI 工具上」看起来是件小事，但背后动的层次比想象中多：语法、协议、以及 Cloud 的代理层。结论是：在线 BI 工具（Looker Studio、Quicksight、Tableau Online）不开放自定义驱动，也没有公开 SDK，所以最短路径不是写驱动，而是把 ClickHouse 已有的 MySQL 接口补到「够用」。文中列出的每一处语法补齐都对应一个真实的测试阻塞点，读者可以看到 `SHOW COLUMNS`、`<=>`、`TO_DAYS` 这些不起眼的东西如何一步步解锁整条链路。最后还给出了迁移建议：能改写成原生语法就改，`argMax` 这类函数不只是写起来短，跑起来也更快。

---

![mysql journey darker path.png](https://clickhouse.com/uploads/mysql_journey_darker_path_bb3de4e1fe.png)

## 引言

> “Simplicity is the ultimate sophistication.”（简约是终极的精致）—— Leonardo da Vinci

在 ClickHouse，我们很喜欢为用户发布新功能，但有时候这些功能表面上越简单、价值越直白，背后为了让它成立所花的力气和复杂度反而越容易被掩盖。最近[我们宣布](https://clickhouse.com/blog/clickhouse-cloud-compatible-with-mysql)支持通过 MySQL 协议连接 Looker Studio、Tableau Online 这类 BI 工具，就是最典型的例子。对用户来说，能把它们接上 ClickHouse 的价值一目了然：用自己熟悉的工具，在 TiB 级数据上轻轻松松搭出可视化。

**_读者可能会好奇，为什么我们选择通过 MySQL 接口来支持这些工具。这个决定主要出于「最快把东西交到用户手里」的考虑。Looker Studio、Quicksight、Tableau Online 这类纯在线工具不允许用户使用自定义驱动，也没有公开可用的 SDK。我们当然会继续和这些工具的厂商合作开发官方 ClickHouse 支持，但那注定是更长期的项目。我们现有的 MySQL 支持已经覆盖了所需能力的 90%，因此在这上面做增强，是满足用户需求、释放这些工具与 ClickHouse 组合威力的最短路径。_**

不过，要支持这些工具，需要 ClickHouse 内部多个团队一起走完一段旅程：从集成团队拿 ClickHouse 的 MySQL 接口去逐个评估、测试这些工具，到 ClickHouse 核心为支持特定 MySQL 语法所做的改动，再到后来为了让这套协议在 Cloud 里可用而对代理层做的改进。本文就来聊聊其中的一些改进。

除了借这个机会感谢更广泛的社区贡献，这次努力也顺带展示了核心产品的一些改进，用户可以在 BI 工具之外用上它们。具体来说，MySQL 语法的改进有望让从 MySQL 或其他 OLTP 数据存储迁过来的新用户上手更顺。至于用户为什么可能想把负载从 MySQL/Postgres 挪到 ClickHouse，[我们推荐看这篇博客](https://clickhouse.com/blog/migrating-data-between-clickhouse-postgres)。

## 一切从测试开始

去年底宣布 ClickHouse Cloud 时，我们立刻看到了把 ClickHouse 里的数据可视化的潜在需求。Grafana、Superset 这类工具确实提供了强大的仪表盘能力，但它们要么聚焦特定场景，要么缺少企业团队所需的功能成熟度。更重要的是，用户往往只是想用自己熟悉、用得顺手的工具。本着「到用户所在的地方去」的精神，我们开始评估：要让 Google 的 Looker Studio、Tableau Online 这类工具「开箱即用」，ClickHouse 对 MySQL 协议的支持还需要补多少。

**_截至本文撰写时，我们已经可以通过 MySQL 协议支持 Looker Studio 与 Tableau Online。还有一些改进正在进行中，完成后用户就能用上 AWS QuickSight。_**

要做到这一点，需要一段测试期。Looker 这类工具是通过查询构建器和用户交互（比如加过滤条件）来生成 SQL 的，于是测试过程暴露出 MySQL 语法支持上的明显缺口。这既费时又让人沮丧：常常只是缺了一个表达式或一种语法结构，整个工具就完全不可用，测试只能停在那里等修复；修好之后又冒出新的问题，看不到尽头，这种测试方式像是一个不断递归的循环。所幸在 ClickHouse 核心团队与集成团队的多轮协作与增强之后，我们很高兴地宣布 ClickHouse 开源版已支持这些工具。下面我们就来看看其中一些增强，以及现在能做什么。

**_虽然我们对 MySQL 语法的支持已经足以支撑 BI 工具，但仍有一些未解决的问题，例如 [[1]](https://github.com/ClickHouse/ClickHouse/issues/53066) [[2]](https://github.com/ClickHouse/ClickHouse/issues/53482)。我们希望能提供尽可能高的兼容性，但不太可能保证 100% 兼容——硬要这么做，多半会引入不想要的依赖和行为 [[1]](https://github.com/ClickHouse/ClickHouse/pull/46581#discussion_r1117044078) [[2]](https://github.com/ClickHouse/ClickHouse/issues/43755#issuecomment-1482894628)。不过我们承诺持续改进，主要方向是尽量缩小与 ANSI SQL 的差异，也欢迎提交 issue 和改进。_**

## 语法增强

为了让例子保持简单，下面统一使用流行的 [英国房价数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)。它包含 1995 年至本文撰写期间英国每一笔房屋成交记录。

### SHOW COLUMNS

在支持任何额外的 MySQL 查询语法之前，必须先支持基础的 DDL 探测操作。这类查询通常由 BI 工具在初次连接时发出，用于发现 schema 与索引。第一个是 [`SHOW COLUMNS`](https://github.com/ClickHouse/ClickHouse/issues/49168)，用来发现表的列。更多细节见 [ClickHouse](https://clickhouse.com/docs/en/sql-reference/statements/show#show-columns) 与 [MySQL](https://dev.mysql.com/doc/refman/8.0/en/show-columns.html) 文档。

```sql
SHOW COLUMNS FROM uk_price_paid FROM default LIKE'%'

┌───────────┬─────────────────────────────────────────────────────────────────────────────────────┬──────┬─────────┬─────────┬───────┐
│ field     │ type                                                                                │ null │ key     │ default │ extra │
├───────────┼─────────────────────────────────────────────────────────────────────────────────────┼──────┼─────────┼─────────┼───────┤
│ addr1     │ String                                                                              │ NO   │ PRI SOR │ ᴺᵁᴸᴸ    │       │
│ addr2     │ String                                                                              │ NO   │ PRI SOR │ ᴺᵁᴸᴸ    │       │
│ county    │ LowCardinality(String)                                                              │ NO   │         │ ᴺᵁᴸᴸ    │       │
│ date      │ Date                                                                                │ NO   │         │ ᴺᵁᴸᴸ    │       │
│ district  │ LowCardinality(String)                                                              │ NO   │         │ ᴺᵁᴸᴸ    │       │
│ duration  │ Enum8('unknown' = 0, 'freehold' = 1, 'leasehold' = 2)                               │ NO   │         │ ᴺᵁᴸᴸ    │       │
│ is_new    │ UInt8                                                                               │ NO   │         │ ᴺᵁᴸᴸ    │       │
│ locality  │ LowCardinality(String)                                                              │ NO   │         │ ᴺᵁᴸᴸ    │       │
│ postcode1 │ LowCardinality(String)                                                              │ NO   │ PRI SOR │ ᴺᵁᴸᴸ    │       │
│ postcode2 │ LowCardinality(String)                                                              │ NO   │ PRI SOR │ ᴺᵁᴸᴸ    │       │
│ price     │ UInt32                                                                              │ NO   │         │ ᴺᵁᴸᴸ    │       │
│ street    │ LowCardinality(String)                                                              │ NO   │         │ ᴺᵁᴸᴸ    │       │
│ town      │ LowCardinality(String)                                                              │ NO   │         │ ᴺᵁᴸᴸ    │       │
│ type      │ Enum8('other' = 0, 'terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4) │ NO   │         │ ᴺᵁᴸᴸ    │       │
└───────────┴─────────────────────────────────────────────────────────────────────────────────────┴──────┴─────────┴─────────┴───────┘

14 rows in set. Elapsed: 0.009 sec.
```

### SHOW KEYS

工具还会尝试识别索引，以便尽可能优化查询。这需要支持 [`SHOW KEYS`](https://github.com/ClickHouse/ClickHouse/issues/49140) 语句。更多细节见 [ClickHouse](https://clickhouse.com/docs/en/sql-reference/statements/show#show-index) 与 [MySQL](https://dev.mysql.com/doc/refman/8.0/en/show-index.html) 文档。

```sql
SHOW INDEXES FROM uk_price_paid
FORMAT Vertical

Row 1:
──────
table:      	uk_price_paid
non_unique:	1
key_name:   	PRIMARY
seq_in_index:  1
column_name:   addr1
collation: 	A
cardinality:   0
sub_part:   	ᴺᵁᴸᴸ
packed:    	ᴺᵁᴸᴸ
null:      	ᴺᵁᴸᴸ
index_type:	PRIMARY
comment:
index_comment:
visible:   	YES
expression:

4 rows in set. Elapsed: 0.007 sec.

```

### NULL 安全相等

越过最初这些「连接期查询」之后，很快就暴露出 BI 工具会生成复杂查询。例如在[「取 top 结果」](https://github.com/ClickHouse/ClickHouse/issues/53061)时，需要一个使用 [NULL 安全相等](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html#operator_equal-to)运算符（也叫 [IS NOT DISTINCT FROM](https://github.com/ClickHouse/ClickHouse/issues/53061)）的 JOIN。MySQL 的 NULL 安全相等运算符（`<=>`）用于 JOIN 与比较中处理 NULL 值：它允许比较两个表达式，并把 NULL 视为彼此相等。这与普通的相等运算符（`=`）形成对照——后者把 NULL 当作未知值，不能直接用来比较 NULL。

### MAKEDATE

用「年 + 一年中的第几天」两个值构造日期，这项能力 ClickHouse [从 23.3 起](https://github.com/ClickHouse/ClickHouse/pull/35628)就已经具备，但 MySQL 里该函数名的大小写不同，因此[需要加别名](https://www.google.com/url?q=https://github.com/ClickHouse/ClickHouse/issues/49143&sa=D&source=docs&ust=1695652376986628&usg=AOvVaw22HavKHghx9JpKNjmLUgDP)。这类小差异在测试中屡见不鲜，所幸通常[只需简单修一下](https://github.com/ClickHouse/ClickHouse/pull/49603/files)。

假设我们想知道一年中哪个月份买房平均最便宜，并用这个月份去算最贵那一年的平均价格。

```sql
WITH (
    	SELECT toYear(date) AS year
    	FROM uk_price_paid
    	GROUP BY year
    	ORDER BY avg(price) DESC
    	LIMIT 1
	) AS most_expensive_year,
	(
    	SELECT toMonth(date) AS month
    	FROM uk_price_paid
    	GROUP BY month
    	ORDER BY avg(price) ASC
    	LIMIT 1
	) AS cheapest_month
SELECT round(avg(price))
FROM uk_price_paid
WHERE date = MAKEDATE(most_expensive_year, cheapest_month)

┌─round(avg(price))─┐
│        	499902  │
└───────────────────┘

1 row in set. Elapsed: 0.173 sec. Processed 85.49 million rows, 409.36 MB (493.15 million rows/s., 2.36 GB/s.)
Peak memory usage: 264.63 MiB
```

### STR_TO_DATE

在使用「字符串转日期」的计算列时，QuickSight 会发出带 MySQL [STR_TO_DATE 函数](https://dev.mysql.com/doc/refman/8.0/en/date-and-time-functions.html#function_str-to-date)的查询。该函数在 ClickHouse 里的等价物是 parseDateTime，它在 23.3 中加入，允许在解析字符串时指定日期模式。虽然已经[为 STR_TO_DATE 加了别名](https://github.com/ClickHouse/ClickHouse/issues/43755)，但用户需要注意 ClickHouse 的实现[稍有不同](https://github.com/ClickHouse/ClickHouse/issues/43755#issuecomment-1482894628)。举个例子，下面是加载英国房价数据集时修改过的语句（[原始文档里](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid#preprocess-import-data)的 INSERT 用的是 [parseDateTimeBestEffortUS](https://clickhouse.com/docs/en/sql-reference/functions/type-conversion-functions#parsedatetimebesteffortus)）。

```sql
INSERT INTO uk_price_paid
WITH
  splitByChar(' ', postcode) AS p
SELECT
   toUInt32(price_string) AS price,
   STR_TO_DATE(time, '%Y-%m-%d 00:00') AS date,
   --parseDateTimeBestEffortUS(time) AS date,
   p[1] AS postcode1,
   p[2] AS postcode2,
   transform(a, ['T', 'S', 'D', 'F', 'O'], ['terraced', 'semi-detached', 'detached', 'flat', 'other']) AS type,
   b = 'Y' AS is_new,
   transform(c, ['F', 'L', 'U'], ['freehold', 'leasehold', 'unknown']) AS duration, addr1, addr2, street, locality, town, district, county
FROM url('http://prod.publicdata.landregistry.gov.uk.s3-website-eu-west-1.amazonaws.com/pp-complete.csv', 'CSV', 'uuid_string String, price_string String, time String, postcode String, a String, b String, c String, addr1 String, addr2 String, street String, locality String, town String, district String, county String, d String, e String'
) SETTINGS max_http_get_redirects=10;
```

### 字符串函数 - REGEXP 与 INSTR(str,substr)

Looker Studio 需要的 MySQL [REGEXP 函数](https://dev.mysql.com/doc/refman/8.0/en/regexp.html)提供了用正则做字符串匹配的能力。它可比于 ClickHouse 已有的 match 运算符，但存在一些[关键差异](https://github.com/ClickHouse/ClickHouse/issues/47530#issuecomment-1478462064)——主要是 ClickHouse 使用 [re2 库](https://github.com/google/re2/wiki/Syntax)，而不是 [MySQL 的 ICU](https://dev.mysql.com/doc/refman/8.0/en/regexp.html#regexp-syntax)，导致两者支持的语法不同。

INSTR 函数用于返回子串首次出现的下标。要在 ClickHouse 里实现它，只需要[给等价的 positionCaseInsensitive 函数加个别名](https://github.com/ClickHouse/ClickHouse/pull/47535)。

作为这两个函数的示例，下面这条查询统计英国最常见的「lane」名字。

```sql
SELECT
  substring(street, 1, INSTR(street, 'LANE') - 2) AS lane,
  count(*) AS c
FROM uk_price_paid
WHERE street REGEXP '.*\\sLANE'
GROUP BY lane
ORDER BY c DESC
LIMIT 10

┌─lane───┬─────c─┐
│ CHURCH │ 35470 │
│ GREEN  │ 30077 │
│ MILL   │ 25847 │
│ SCHOOL │ 17642 │
│ PARK   │ 17099 │
│ CHAPEL │ 12407 │
│ SANDY  │ 10857 │
│ LONG   │  8888 │
│ BACK   │  8820 │
│ WOOD   │  7979 │
└────────┴───────┘

10 rows in set. Elapsed: 0.086 sec.
```

### TO_DAYS

在转换 DateTime 列时，即在表列类型探测阶段，[需要用到 TO_DAYS 函数](https://github.com/ClickHouse/ClickHouse/issues/54277)。为此 ClickHouse 新增了函数 [toDaysSinceYearZero](https://github.com/ClickHouse/ClickHouse/pull/54479/files)，并给 TO_DAYS 加了别名。这个函数给出某个日期自公元 0 年起经过的天数。

下面我们用这条查询算出：从本世纪初开始，哪个地区最快把房价涨了 10%。

```sql
SELECT
	district,
	start_price,
	avg_price AS final_price,
	TO_DAYS(final_month::Date) - TO_DAYS(buy_date::Date) AS days_taken
FROM
(
	SELECT
    	CAST('2000-01-01', 'Date') AS buy_date,
    	district,
    	round(avg(price)) AS start_price
	FROM uk_price_paid
	WHERE toStartOfMonth(date) = buy_date
	GROUP BY district
) AS start_price
INNER JOIN
(
	SELECT
    	district,
    	toStartOfMonth(date) AS final_month,
    	round(avg(price)) AS avg_price
	FROM uk_price_paid
	WHERE toYear(date) >= 2000
	GROUP BY
    	district,
    	final_month
	ORDER BY
    	district ASC,
    	final_month ASC
) AS over_time ON over_time.district = start_price.district
WHERE (avg_price * 0.1) >= start_price
ORDER BY days_taken ASC
LIMIT 1 BY district
LIMIT 10

┌─district──────────────────┬─start_price─┬─final_price─┬─days_taken─┐
│ SOMERSET WEST AND TAUNTON │  	133667    │ 	1350000 │    	305  │
│ SOMERSET              	│   56500     │  	685000  │   	1796 │
│ CITY OF LONDON        	│  	245099    │ 	7811526 │   	5053 │
│ HILLINGDON            	│  	125364    │ 	1401759 │   	5083 │
│ BASILDON              	│   97028     │ 	1840461 │   	5114 │
│ BUCKINGHAMSHIRE       	│  	201000    │ 	2346333 │   	5234 │
│ TRAFFORD              	│  	100800    │ 	1024667 │   	5265 │
│ MANCHESTER            	│   55875     │  	579583  │   	5479 │
│ IPSWICH               	│   62656     │  	876525  │   	5538 │
│ RUSHMOOR              	│  	109029    │ 	1285046 │   	5569 │
└───────────────────────────┴─────────────┴─────────────┴────────────┘

10 rows in set. Elapsed: 0.127 sec. Processed 28.50 million rows, 227.79 MB (223.69 million rows/s., 1.79 GB/s.)
Peak memory usage: 53.59 MiB.
```

### DATE_FORMAT

把日期转成格式化字符串是分析查询里的常见需求。ClickHouse 通过 [formatDateTime](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions#formatDateTime) 函数支持这件事，而 MySQL 语法暴露的是 Looker Studio 使用的 DATE_FORMAT 函数。除了加别名，MySQL 还支持一批额外的格式替换符（`a`、`b`、`c`、`h`、`i`、`k`、`l`、`r`、`s`、`W`）。在确保[这些替换符被 DATE_FORMAT 函数支持](https://github.com/ClickHouse/ClickHouse/issues/46184)之后，使用 [formatDateTime](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions#formatDateTime) 的 ClickHouse 用户也一并受益。下面这个例子里，我们算出一年十二个月中各自最流行在星期几买房。注意我们还复用了前面提到的 STR_TO_DATE，它也享受同样的替换符改进。

```sql
SELECT
    DATE_FORMAT(date, '%b') AS month,
    DATE_FORMAT(date, '%W') AS day
FROM uk_price_paid
GROUP BY
    month,
    day
ORDER BY
    STR_TO_DATE(month, '%b') ASC,
    count() DESC
LIMIT 1 BY month

┌─month─┬─day────┐
│ Jan   │ Friday │
│ Feb   │ Friday │
│ Mar   │ Friday │
│ Apr   │ Friday │
│ May   │ Friday │
│ Jun   │ Friday │
│ Jul   │ Friday │
│ Aug   │ Friday │
│ Sep   │ Friday │
│ Oct   │ Friday │
│ Nov   │ Friday │
│ Dec   │ Friday │
└───────┴────────┘

12 rows in set. Elapsed: 0.205 sec. Processed 28.57 million rows, 57.14 MB (139.69 million rows/s., 279.37 MB/s.)
Peak memory usage: 1.31 MiB.
```

这只是兼容性工作中新增的众多 MySQL 函数的一个样本。其他例子还有：

* [MySQL 的 STD 函数](https://dev.mysql.com/doc/refman/8.0/en/aggregate-functions.html#function_std)现在[通过别名](https://github.com/ClickHouse/ClickHouse/pull/54382/files)映射到 ClickHouse 的 [stddevPop](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/stddevpop) 函数。
* 支持在 DateTime 字符串中[解析小数秒](https://github.com/ClickHouse/ClickHouse/pull/48420)`%f`。

### 再上一个量级……预编译语句！

上面这些基本都属于简单的新增与函数别名。朝着更好的兼容性迈进过程中，分量最重的一项工作是预编译语句（prepared statements），Tableau Online 需要它。

我们集成团队的 Serge 决定挽起袖子，为 ClickHouse 做出他的第一批贡献。在核心团队 Robert Schulze 的指导下，他花了几天时间读 MySQL 服务端源码，以及 Go、Java、Rust 客户端驱动（官方协议文档有些地方写得不够清楚）。经过几轮评审，他拿出了[第一版实现](https://github.com/ClickHouse/ClickHouse/pull/54115)。

预编译语句支持是测试中「阻塞点」的最好例证之一，它让开发只能线性推进：不实现这个功能，连连接到 Tableau Online 去做、去发现其他不兼容之处都做不到。

> 我们也想感谢 [PX 的 Mark](https://www.linkedin.com/in/mark-van-heyningen/)，他在测试中帮了很大忙，并提供了非常宝贵的指导。

我们对预编译语句的初步实现只是第一版，并未 100% 完成。Tableau Online 使用的是不带参数的预编译语句——把所有值都硬编码进查询，而不是用问号占位；这种实现方式虽然少见，但确实让我们可以先跳过参数支持。目前预编译语句并不做解析：在 `COM_STMT_PREPARE` 阶段，关联的查询只是以特定 ID 存在内部，收到 `COM_STMT_EXECUTE` 命令时再执行；`COM_STMT_CLOSE` 命令触发清理。

然而真正的主要挑战并不是缺了哪些命令支持，而是：与负责 MySQL 接口里大多数「常规」查询的 `COM_QUERY` 不同，`COM_STMT_EXECUTE` 用二进制协议而不是文本协议返回结果，实现复杂度显著高于文本版本，对实现（不）精确的宽容度也低得多。

> 💡 **译注**：为什么偏偏是二进制协议最难啃？因为文本协议里「多一个空格」「整型写成 `1.0`」这类偏差通常还能被解析器容忍，而二进制协议按固定字节布局逐列读取——长度前缀、字节序、`DateTime64` 的精度单位只要错一位，客户端就会把整段数据读歪，且往往不会报错而是给出静默的错误值。这也是为什么文章前面那些「加个别名」的改动可以快速上线，而这一项要读四个客户端驱动的源码才敢动手。

## 还没完全到位

上面的语法改进让开源版 ClickHouse 用户可以用上自己喜欢的工具连 MySQL 协议，但要让 Cloud 用户也能用，还有额外的工作。ClickHouse Cloud 里实例的原生接口并不对公网暴露——要做到这一点，每个 Cloud 实例都得有独立公网 IP，随着用户规模增长显然不可行。此外，还有一些网络层特性 ClickHouse 并不（也可能永远不会）支持，比如跨集群的连接负载均衡。出于这些原因，所有通信都经由我们基于 Istio 的代理层路由。

要在 Istio Proxy 里完整支持 MySQL，我们也遇到了一些挑战。连接建立后，必须由服务端先发出第一个数据包，然后把连接升级到 TLS。我们改造了 Istio Proxy，使其能够协调这样的 TLS 升级过程。另外，许多 MySQL 客户端在 TLS 握手中不发送 [SNI 信息](https://knowledge.digicert.com/quovadis/ssl-certificates/ssl-general-topics/what-is-sni-server-name-indication.html#:~:text=Server%20Name%20Indication%20(SNI)%20is,IP%20address%20and%20port%20number.)，而做路由决策恰恰需要它。为此我们创建了形如 `mysql4<subdomain>` 的专用数据库用户，用户名的后缀就是服务域名的前缀。这样代理就能在握手中拿到用户名时把它提取出来并继续传递，用于判断该路由到哪些 ClickHouse 实例。

{{< figure src="/images/posts/clickhouse/blog-0674-mysql-support-in-clickhouse-the-journey/01-flow.svg" caption="BI 工具的连接在 Cloud 里要穿过四层：MySQL 协议兼容层负责语法，Istio Proxy 负责 TLS 升级与路由——因为原生端口不对外暴露，而客户端又常常不发送 SNI，只能把服务名塞进用户名。" >}}

## 更多选择与可能

有了上面这些改进，ClickHouse 的新用户可能会想干脆直接写自己熟悉的 MySQL SQL。这当然是被支持的，也确实提供了一条简单的应用迁移路径；但在人力与时间允许的情况下，我们仍然建议用户把查询改写成 ClickHouse 原生语法。主要动机有两条。

第一，ClickHouse 的分析函数常常能让查询写得简单得多。

考虑这样一个构造：我们想取某一列的值，条件是用另一列的最大值来定位，而那一列并不在 GROUP BY 里。更具体一点，对房价数据集来说，假设我们想找出伦敦每个区里最贵的那套房子是在哪一年卖出的。

用 MySQL 语法，大概要这么写：

```sql
SELECT
	uk.district,
	ukp.date AS most_expensive_year
FROM uk_price_paid AS ukp
INNER JOIN
(
	SELECT
    	district,
    	MAX(price) AS max_price
	FROM uk_price_paid
	WHERE town = 'LONDON'
	GROUP BY district
) AS uk ON (ukp.district = uk.district) AND (ukp.price = uk.max_price)
WHERE town = 'LONDON'
ORDER BY uk.district ASC
LIMIT 10

┌─uk.district──────────┬─most_expensive_year─┐
│ BARKING AND DAGENHAM │      	2016-12-14   │
│ BARNET           	   │      	2017-10-31   │
│ BEXLEY           	   │      	2014-07-17   │
│ BRENT            	   │      	2022-03-25   │
│ BROMLEY          	   │      	2019-08-09   │
│ CAMDEN           	   │      	2022-04-22   │
│ CITY OF BRISTOL  	   │      	2020-01-06   │
│ CITY OF LONDON   	   │      	2019-04-04   │
│ CITY OF WESTMINSTER  │      	2017-07-31   │
│ CROYDON          	   │      	2021-03-29   │
└──────────────────────┴─────────────────────┘

10 rows in set. Elapsed: 0.098 sec. Processed 56.99 million rows, 275.41 MB (580.03 million rows/s., 2.80 GB/s.)
Peak memory usage: 871.14 MiB.
```

在 ClickHouse 里，`argMax` 能大幅简化这件事，连 INNER JOIN 都不需要：

```sql
SELECT
	district,
	CAST(argMax(date, price), 'Date') AS most_expensive_year
FROM uk_price_paid
WHERE town = 'LONDON'
GROUP BY district
ORDER BY district ASC
LIMIT 10

┌─district─────────────┬─most_expensive_year─┐
│ BARKING AND DAGENHAM │      	2016-12-14   │
│ BARNET           	   │      	2017-10-31   │
│ BEXLEY           	   │      	2014-07-17   │
│ BRENT            	   │      	2022-03-25   │
│ BROMLEY          	   │      	2019-08-09   │
│ CAMDEN           	   │      	2022-04-22   │
│ CITY OF BRISTOL  	   │      	2020-01-06   │
│ CITY OF LONDON   	   │      	2019-04-04   │
│ CITY OF WESTMINSTER  │        2017-07-31   │
│ CROYDON              │        2021-03-29   │
└──────────────────────┴─────────────────────┘

10 rows in set. Elapsed: 0.047 sec. Processed 28.50 million rows, 53.30 MB (603.85 million rows/s., 1.13 GB/s.)
Peak memory usage: 420.94 MiB.
```

除了让这类分析查询更容易写，这些函数通常也让 ClickHouse 能更高效地执行查询——从上面的执行时间与内存占用就能看出来。

有些情况下用户会有选择：要么用某工具的 ClickHouse 原生集成，要么退回 MySQL 接口、沿用该工具现成的驱动。大多数情况下我们建议尽量选前者，理由与「改写成原生语法」相同——原生集成通常会生成对 ClickHouse 更高效的查询。

以 Tableau 为例。Tableau Online 不提供贡献驱动的途径，除非与厂商进行漫长的合作，因此连接 MySQL 是解锁用户的最佳路径。反过来，更传统的 Tableau 桌面版允许用户使用自定义驱动，所以我们也维护了一个 ClickHouse 驱动，确保走的是更优的 ClickHouse 语法。

如果拿不准，欢迎随时提问，联系我们的支持团队或[通过公开 Slack 频道](http://clickhouse.com/slack)找我们。

## 鸣谢

这项工作需要集成团队、核心团队以及更广泛的 ClickHouse 社区的大量协作。我们想对下列所有贡献者表示感谢，是你们让这件事成为可能。

[@JakeBamrah](https://github.com/JakeBamrah) [@ucasfl](https://github.com/ucasfl) [@rschu1ze](https://github.com/ClickHouse/ClickHouse/pull/48017) [@slvrtrn](https://github.com/slvrtrn) [@yariks5s](https://github.com/yariks5s) [@vdimir](https://github.com/vdimir) [@evillique ](https://github.com/evillique) [@tpanetti](https://github.com/tpanetti)

## 结语

本文梳理了为了让 MySQL 语法支持足以让用户把 Looker、Tableau Online 这类 BI 工具接到 ClickHouse 上，我们做了哪些改动。除了介绍 Cloud 代理层的改进，我们也给出了一些通用建议，帮助打算从 MySQL 迁移负载的用户判断什么时候该用这套语法支持。如果读者对 Looker Studio 更感兴趣，[我们最近的公告博客](https://clickhouse.com/blog/clickhouse-cloud-compatible-with-mysql)有更多细节。

## 总结

- **兼容性的最短路径往往是补齐已有接口，而不是写新驱动。** 在线 BI 工具不开放自定义驱动、也没有公开 SDK，因此把已有 MySQL 接口补到 90% → 可用，比等厂商合作快得多。
- **BI 工具的语法需求是可枚举的小集合。** 连接期的 `SHOW COLUMNS`、`SHOW KEYS`，加上 `<=>`、`MAKEDATE`、`STR_TO_DATE`、`REGEXP`、`INSTR`、`TO_DAYS`、`DATE_FORMAT`、`STD` 这一批函数，就足以让主要工具跑起来——多数改动只是别名加少量格式符。
- **真正的成本在协议层，不在语法层。** `COM_STMT_EXECUTE` 的二进制响应格式要求逐列精确编码，容错度远低于文本协议；这一项需要读 MySQL 源码和多个语言客户端驱动才能做对。
- **Cloud 场景下代理层是隐藏的主角。** 原生端口不对外、需要 TLS 升级协调、客户端不发 SNI，这三件事叠在一起，最终靠 `mysql4<subdomain>` 用户名携带路由信息解决。
- **兼容不等于最优。** 官方明确建议能改写就改写成原生语法：同一个「每个区最贵房的年份」需求，`argMax` 版本比 `INNER JOIN` 版本快一倍、内存减半，而且不保证 100% MySQL 兼容是刻意的取舍——强求全兼容会引入不想要的依赖与行为。
