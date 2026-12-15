# ClickHouse 23.6 版本发布

> 原文标题：ClickHouse Release 23.6
> 原文链接：https://clickhouse.com/blog/clickhouse-release-23-06
> 发布日期：2023-08-09
> 原文作者：ClickHouse

---

## 核心要点

- 23.6 包含 **10 个新功能、12 项性能优化、31 个 bug 修复**，是这三个版本中功能数最少的一版，篇幅只展开 MongoDB 与 `transform` 两项。
- `mongodb` 表函数与 `MongoDB` 表引擎更新到支持 **Mongo 6.x**，修掉了 Mongo 5.1 引入的协议变更导致的兼容问题。
- `transform` 函数支持**所有数据类型**，不再要求源值与目标值类型相同；`DateTime64`、`Decimal` 和 `Nullable` 输入都可处理。
- 新增对**「近似有序」数据的利用**：即使某列不在 `ORDER BY` 排序键里，只要它在数据中大体单调递增，ClickHouse 也会利用这一性质加速查询。
- 迁移路径更顺：Mongo 集合可以先用表引擎映射成 ClickHouse 表，再用 `CREATE TABLE ... AS SELECT` 落到 `MergeTree`。
- 两个已知缺口：Mongo 的 `Decimal128` 字段暂不支持（因此 Airbnb 示例里不能用 `price`），schema 推断也留待后续版本。

## 导读

这篇文章介绍 ClickHouse 23.6 的更新，篇幅只覆盖两件事：MongoDB 集成升级到 6.x，以及 `transform` 函数放开类型限制。作者用 MongoDB 官方的 Airbnb 样例数据集演示了三种用法——表函数即席查询、表引擎映射、以及把数据真正迁移进 MergeTree；又用英国房价数据集的导入脚本说明了 `transform` 在类型转换上的旧限制，并用一段 23.5 与 23.6 的对照输出展示修复效果。最后一段预告了对「近似有序」数据的利用，这是本版本对查询性能影响最隐蔽也最普适的一项改动。读者读完可以判断自己的 Mongo 数据源能否直接接到 ClickHouse，以及历史脚本里哪些 `transform` 写法现在可以简化。

---

发布列车继续向前。

我们非常高兴分享 23.6 中一大波出色的特性。

另外，23.7 的发布日期已经确定，请[立即注册](https://clickhouse.com/company/events/v23-7-community-release-call)，参加 7 月 27 日上午 9:00（PDT）/ 下午 6:00（CEST）的社区电话会议。

## 发布摘要

10 个新功能。
12 项性能优化。
31 个 bug 修复。

下面只是精选特性的一个小子集。但值得一提的是，有若干特性现在已可用于生产，或已默认开启。你可以在本文末尾找到它们。

<iframe width="768" height="432" src="https://www.youtube.com/embed/cuf_hYn7dqU" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>

## 支持 Mongo 6.x

如果说有哪个数据存储在现代 Web 应用栈里几乎无处不在，那就是 MongoDB。MongoDB 是一个面向文档的数据库，用于存储和检索类 JSON 数据。得益于它对 JSON 的专注和易用性，Mongo 自 2009 年诞生以来已证明自己是数据存储的瑞士军刀，也是 Web 应用中状态存储的常见组件。

虽然 ClickHouse 早就通过表函数支持 MongoDB，但 Mongo v5.1 引入了协议变更，需要更新这一集成。现在我们很高兴宣布支持到最新的 v6。

对不熟悉 ClickHouse 表函数的用户：这类函数提供查询外部数据源的能力。它适用于数据迁移任务——从数据源拉取数据并通过 `INSERT INTO SELECT` 命令插入 ClickHouse，也适用于在 ClickHouse 中[填充字典](https://clickhouse.com/docs/en/sql-reference/dictionaries)。另一种做法是用等价的表引擎，把由外部存储支撑的表暴露到 ClickHouse 中，这些表又可以与存放在 MergeTree 中的数据做 join。

[Mongo 样例数据集](https://www.mongodb.com/docs/atlas/sample-data/)提供了一些有用的示例来测试这个特性。假设你已经把它们[加载](https://www.mongodb.com/docs/atlas/sample-data/)到自己的 Mongo 或 Atlas 实例中，那么用表函数查询它们就变得轻而易举。在下面的示例中，我们查询 [Airbnb 房源数据集](https://www.mongodb.com/docs/atlas/sample-data/sample-airbnb/#sample-airbnb-listings-dataset)（为简洁起见只取字段的一个子集），指定 `sample_airbnb` 数据库和 `listingsAndReviews` 集合：

_提示：如果查询 Mongo Atlas，用户需要包含设置 `connectTimeoutMS=10000&ssl=true&authSource=admin`，如下所示。Atlas 暴露的连接端点也不是一个合法主机名。数据库的主机名可以通过 atlas cli 和命令 `atlas process list -o json` 确定。_

```sql
SELECT listing_url, name, summary
FROM mongodb('<host>:27017', 'sample_airbnb', 'listingsAndReviews', 'default', '<password>', 'listing_url String, name String, summary String, space String, description String, room_type UInt32, bed_type UInt32, minimum_nights UInt32, maximum_nights UInt32, bedrooms UInt16, beds UInt16,number_of_reviews UInt16, amenities Array(String)', 'connectTimeoutMS=10000&ssl=true&authSource=admin')
LIMIT 1
FORMAT Vertical

Row 1:
──────
listing_url: https://www.airbnb.com/rooms/10006546
name:    	Ribeira Charming Duplex
summary: 	Fantastic duplex apartment with three bedrooms, located in the historic area of Porto, Ribeira (Cube) - UNESCO World Heritage Site. Centenary building fully rehabilitated, without losing their original character.

1 row in set. Elapsed: 0.483 sec.
```

_注意：Mongo 中的 Decimal128 字段目前不受支持，这使我们无法在这里使用 price。这个问题以及 schema 推断将在后续版本中处理。_

同一个函数也可以用来在 Mongo 上计算聚合，其中过滤条件会被下推以尽量减少数据传输。在下面的示例中，我们按房型与卧室数计算平均床位数。

```sql
SELECT room_type, bedrooms, round(avg(beds), 2) AS avg_beds
FROM mongodb('<host>:27017', 'sample_airbnb', 'listingsAndReviews', 'default', '<password>', 'listing_url String, name String, summary String, space String, description String, room_type String, bed_type UInt32, minimum_nights UInt32, maximum_nights UInt32, bedrooms UInt16, beds UInt16,number_of_reviews UInt16, amenities Array(String)', 'connectTimeoutMS=10000&ssl=true&socketTimeoutMS=10000&authSource=admin')
GROUP BY 1, 2
ORDER BY room_type ASC, bedrooms ASC

┌─room_type───────┬─bedrooms─┬─avg_beds─┐
│ Entire home/apt │    	0    │ 	   1.34 │
│ Entire home/apt │    	1    │ 	   1.53 │
│ Entire home/apt │    	2    │ 	   2.81 │
│ Entire home/apt │    	3    │ 	   4.13 │
│ Entire home/apt │    	4    │ 	   5.56 │
│ Entire home/apt │    	5    │ 	   6.26 │
│ Entire home/apt │    	6    │ 	   8.14 │
│ Entire home/apt │    	7    │      8.5 │
│ Entire home/apt │    	8    │ 	   8.67 │
│ Entire home/apt │    	9    │ 	   15.5 │
│ Entire home/apt │   	10   │ 	   14.5 │
│ Private room	  │    	0    │ 	   1.23 │
│ Private room	  │    	1    │ 	   1.25 │
│ Private room	  │    	2    │ 	   2.45 │
│ Private room	  │    	3    │  	2.3 │
│ Private room	  │    	4    │ 	   3.62 │
│ Private room	  │    	5    │  	7.5 │
│ Private room	  │    	6    │    	  7 │
│ Private room	  │    	7    │    	  1 │
│ Private room	  │   	15   │    	  2 │
│ Private room	  │   	20   │   	 25 │
│ Shared room 	  │    	1    │ 	   2.53 │
└─────────────────┴──────────┴──────────┘

22 rows in set. Elapsed: 0.760 sec. Processed 5.55 thousand rows, 149.26 KB (7.31 thousand rows/s., 196.32 KB/s.)
```

如果为 Mongo 实例创建表引擎，上面的查询还可以进一步简化。这让我们能把 Mongo 集合作为 ClickHouse 中的表暴露出来。在下面的示例中，我们用它把数据集加载到 MergeTree 表引擎中。

```sql
CREATE TABLE listings_mongo
(
	`listing_url` String,
	`name` String,
	`summary` String,
	`space` String,
	`description` String,
	`room_type` String,
	`bed_type` UInt32,
	`minimum_nights` UInt32,
	`maximum_nights` UInt32,
	`bedrooms` UInt16,
	`beds` UInt16,
	`number_of_reviews` UInt16,
	`amenities` Array(String)
)
ENGINE = MongoDB('<host>:27017', 'sample_airbnb', 'listingsAndReviews', 'default', '<password>', 'connectTimeoutMS=10000&ssl=true&socketTimeoutMS=10000&authSource=admin')

— simpler syntax now possible
SELECT room_type, bedrooms, round(avg(beds), 2) AS avg_beds
FROM listings_mongo
GROUP BY 1, 2
ORDER BY room_type ASC, bedrooms ASC

— migrate data to ClickHouse
CREATE TABLE listings_merge
ENGINE = MergeTree
ORDER BY listing_url AS
SELECT *
FROM listings

Ok.

0 rows in set. Elapsed: 1.369 sec. Processed 5.55 thousand rows, 11.42 MB (4.06 thousand rows/s., 8.34 MB/s.)
```

最后，Mongo 数据集也常被用作字典的数据源。进一步细节见[这里](https://clickhouse.com/docs/en/sql-reference/dictionaries#mongodb)。

> 💡 **译注**：为什么表函数里要手写那一长串 field list？因为 ClickHouse 连 Mongo 时拿不到可靠的 schema——文档型数据库的字段可以逐条不同，也没有列类型声明。这串声明就是「把无模式数据适配到列式存储」的桥梁：类型写窄了会溢出，写宽了浪费内存。也正因为如此，文中把 schema 推断列为后续要补的能力，它比 `Decimal128` 支持更根本地影响易用性。

## transform 函数

数据处理中一个常见问题是需要做取值映射——通常是把代码映射成更有意义的名称。这类任务最好在 SQL 里用 [transform 函数](https://clickhouse.com/docs/en/sql-reference/functions/other-functions#transform)完成。这个函数在 ClickHouse 中支持数字、日期和字符串已有一段时间（前提是源值与目标值是同一类型），它甚至被用来加载流行的英国房价数据集，如下所示。这里我们在插入时把房屋类型的代码映射成更可读的取值。

```sql
CREATE TABLE uk_price_paid
(
	price UInt32,
	date Date,
	postcode1 LowCardinality(String),
	postcode2 LowCardinality(String),
	type Enum8('terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4, 'other' = 0),
	is_new UInt8,
	duration Enum8('freehold' = 1, 'leasehold' = 2, 'unknown' = 0),
	addr1 String,
	addr2 String,
	street LowCardinality(String),
	locality LowCardinality(String),
	town LowCardinality(String),
	district LowCardinality(String),
	county LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY (postcode1, postcode2, addr1, addr2);

INSERT INTO uk_price_paid
WITH
   splitByChar(' ', postcode) AS p
SELECT
	toUInt32(price_string) AS price,
	parseDateTimeBestEffortUS(time) AS date,
	p[1] AS postcode1,
	p[2] AS postcode2,
	transform(a, ['T', 'S', 'D', 'F', 'O'], ['terraced', 'semi-detached', 'detached', 'flat', 'other']) AS type,
	b = 'Y' AS is_new,
	transform(c, ['F', 'L', 'U'], ['freehold', 'leasehold', 'unknown']) AS duration, addr1, addr2, street, locality, town, district, county
FROM url(
'http://prod.publicdata.landregistry.gov.uk.s3-website-eu-west-1.amazonaws.com/pp-complete.csv', 'CSV','uuid_string String, price_string String, time String, postcode String, a String, b String, c String, addr1 String, addr2 String, street String, locality String, town String, district String, county String, d String, e String'
) SETTINGS max_http_get_redirects=10;
```

在 23.6 中，我们为该函数增加了对所有数据类型的支持。`transform` 函数现在可以把列转换成其他类型。`DateTime64` 和 `Decimal` 这类类型也受支持，并且能够处理 Null 值。举个简单的例子，对比下面 23.5 和 23.6 的响应差异：

```sql
--23.5
SELECT transform(number, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine'], NULL) AS numbers
FROM system.numbers
LIMIT 10

┌─numbers─┐
│ ᴺᵁᴸᴸ	  │
│ ᴺᵁᴸᴸ	  │
│ ᴺᵁᴸᴸ	  │
│ ᴺᵁᴸᴸ	  │
│ ᴺᵁᴸᴸ	  │
│ ᴺᵁᴸᴸ	  │
│ ᴺᵁᴸᴸ	  │
│ ᴺᵁᴸᴸ	  │
│ ᴺᵁᴸᴸ	  │
│ ᴺᵁᴸᴸ	  │
└─────────┘

10 rows in set. Elapsed: 0.003 sec.

--23.6
SELECT transform(number, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine'], NULL) AS numbers
FROM system.numbers
LIMIT 10

┌─numbers─┐
│ zero	  │
│ one 	  │
│ two 	  │
│ three   │
│ four	  │
│ five	  │
│ six 	  │
│ seven   │
│ eight   │
│ nine	  │
└─────────┘

10 rows in set. Elapsed: 0.001 sec.
```

## 对近似有序数据排序

ClickHouse 喜欢有序数据。作为列式数据库，插入时对数据排序是查询性能的根本，也是用户在建表需要指定 [`ORDER BY`](https://clickhouse.com/docs/en/sql-reference/statements/select/order-by) 子句时最早接触的概念之一。该子句指定按哪些列在磁盘上排序数据，这些列应当与用户的访问模式对齐以确保最佳查询性能。虽然这些排序键是每个 ClickHouse 用户调优性能的第一件工具，但把所有列都写进去仍然不现实。尽管如此，有些列本身就是自然有序的，与这些排序键一致。

在 23.6 中，ClickHouse 现在会利用数据中任何自然的有序模式来提升查询性能。这尤其适用于这样一种情况：某列在多数情况下是单调递增的，但它并不属于排序键。

> 💡 **译注**：为什么这一项值得单独拎出来？因为 ClickHouse 的稀疏主键索引只覆盖排序键的前缀，不在 `ORDER BY` 里的列通常只能靠「扫 granule 内的全部行」来过滤。而现实中大量列——自增 ID、时间戳、日志行号——虽然没进排序键，却几乎与插入顺序同增。一旦优化器能确认这种单调区间关系，就能像对待索引列一样直接跳过不相交的 granule，把扫描量从「整列」压到「几段」。这类优化不需要改表结构，也不引入额外开销，属于「升级即白拿」的性能提升。

## 新贡献者

特别欢迎 23.6 的所有新贡献者！ClickHouse 的流行在很大程度上归功于社区的努力。看到社区成长总是令人谦卑。

如果你在这里看到自己的名字，请联系我们……不过我们也会在 Twitter 等地方找到你。

>Chang Chen, Dmitry Kardymon, Hongbin Ma, Julian Maicher, Thomas Panetti, YalalovSM, kevinyhzou, tpanetti, 郭小龙

## 总结

- 23.6 的功能数量是当年最少的（10 个新功能），但 Mongo 6.x 支持对仍在跑旧集成的团队是硬需求——Mongo 5.1 的协议变更会让旧版本直接不可用。
- Mongo 集成目前仍是「读优先」：`Decimal128` 不支持、schema 需要手写，因此它适合做迁移和字典填充，不适合作为长期在线查询的主路径。
- `transform` 放开类型限制的直接收益是脚本可以简化——过去需要 `CAST` 绕过的写法，现在可以在一次调用里完成类型切换和空值处理。
- 「近似有序」优化不需要任何配置，原文只说明它在列「多数情况下单调递增」时生效；这种性质本身取决于数据写入时的物理分布，不是建表时能声明的东西。
- 结合前几版看，23.6 更像是一个「补齐兼容性 + 打磨读取路径」的版本，而非引入大特性。
