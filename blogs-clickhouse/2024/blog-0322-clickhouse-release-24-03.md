# ClickHouse 24.3 版本发布

> 原文标题：ClickHouse Release 24.3
> 原文链接：https://clickhouse.com/blog/clickhouse-release-24-03
> 发布日期：2024-04-05
> 原文作者：ClickHouse

---

## 核心要点

- 24.3 包含 **12 个新特性、18 项性能优化、60 个缺陷修复**。
- **Analyzer 默认启用**（beta 状态），这是重写过的查询分析与优化基础设施；不想用可通过 `SET allow_experimental_analyzer = 0` 关闭，计划在 24.4 或 24.5 转正并移除旧的查询分析实现。
- `ATTACH PARTITION ... FROM` 现在支持**远程磁盘**，可以直接把 GitHub 仓库里的数据库文件挂到本地表上，实测把一条原本 3.249 秒的查询压到 0.045 秒。
- 新增 **S3 Express One Zone** 支持：`count()` 从 219.9 秒降到 29.5 秒（约 7 倍），但存储单价从 $0.023/GB 涨到 $0.16/GB，同样是约 7 倍。
- 有了 Analyzer，嵌套 CTE 与 JOIN 的查询不再报 `UNKNOWN_IDENTIFIER`，同一查询里可以写多个 `ARRAY JOIN`，还支持为 lambda 函数起别名。

## 导读

这是 ClickHouse 24.3 的版本发布说明，主题只有一个：**Analyzer 上位**。过去几年积累的查询分析器重写在这个版本里从实验状态转为默认开启（beta），连带解锁了以前做不到的语法——嵌套 CTE 上的 JOIN、多次 `ARRAY JOIN`、lambda 别名。其余两个特性偏运维与成本侧：`ATTACH PARTITION` 支持远程磁盘，让"从对象存储/GitHub 直接搬库文件"变快；S3 Express One Zone 则是用 7 倍存储成本换 7 倍低延迟的真实取舍。读完这篇你能判断自己该不该立刻信任 Analyzer、以及什么样的查询适合搬到 Express 存储层上。

---

北半球已经入春，又到了新一版 ClickHouse 发布的时候。

ClickHouse 24.3 版本包含 **12 个新特性** 🎁 **18 项性能优化** 🛷 **60 个缺陷修复** 🐛

## 新增贡献者

和往常一样，我们要特别欢迎 24.3 的所有新贡献者！ClickHouse 的流行很大程度上归功于社区的努力。看到社区不断壮大，总是让人心怀谦卑。

以下是新贡献者名单：

> _johnnymatthews, AlexeyGrezz, Aliaksei Khatskevich, Aris Tritas, Artem Alperin, Blacksmith, Blargian, Brokenice0415, Charlie, Dan Wu, Daniil Ivanik, Eyal Halpern Shalev, Fille, HowePa, Jayme Bird, Joshua Hildred, Juan Madurga, Kirill Nikiforov, Lino Uruñuela, LiuYuan, Maksim Alekseev, Marina Fathouat, Mark Needham, Mathieu Rey, MochiXu, Nataly Merezhuk, Nickolaj Jepsen, Nikita Fomichev, Nikolai Fedorovskikh, Nikolay Edigaryev, Nikolay Monkov, Nikolay Yankin, Oxide Computer Company, Pablo Musa, PapaToemmsn, Peter, Pham Anh Tuan, Roman Glinskikh, Ronald Bradford, Shanfeng Pang, Shaun Struwig, Shuai li, Shubham Ranjan, Tim Liou,  Waterkin, William Schoeffel, YenchangChan, Zheng Miao, avinzhang, beetelbrox, bluikko, chenwei, conicliu, danila-ermakov, divanik, edpyt, jktng, josh-hildred,  mikhnenko, mochi, nemonlou, qaziqarta, rogeryk, shabroo, shuai-xu, sunny, sunny19930321, tomershafir, una, unashi, Кирилл Гарбар, 豪肥肥_

提示：如果你好奇这份名单是怎么生成的……[点这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

原文此处嵌入了一段 YouTube 演示视频：[ClickHouse 24.3 版本发布讲解](https://www.youtube.com/watch?v=FGhdXXXTuTg)。

你也可以[查看这次演讲的幻灯](https://presentations.clickhouse.com/release_24.3/)。

## Analyzer 默认启用

### 由 Maksim Kita、Nikolai Kochetov、Dmitriy Novik、Vladimir Cherkasov、Igor Nikonov、Yakov Olkhovskiy 等人贡献

Analyzer 是 ClickHouse 中的一套新查询分析与优化基础设施，已经开发了两年多。它提供了更好的兼容性与功能完备度，并支撑复杂的查询优化。

我们此前已经实验性地支持 Analyzer 一段时间，但从 24.3 版本开始，该特性进入 beta 并默认启用。

如果你不想用它，仍然可以通过配置下面这个设置来关闭：

```
SET allow_experimental_analyzer = 0;
```

在 24.4 或 24.5 版本中，我们计划把 Analyzer 提升为生产可用，并移除旧的查询分析实现。

旧的查询运行时一直处理不太好的一类场景，是使用了嵌套 CTE 和 JOIN 的查询。举个例子，下面这个查询应该返回数字 1：

```sql
WITH example AS (
    SELECT '2021-01-01' AS date, 1 AS node, 1 AS user
)
SELECT extra_data
FROM (
    SELECT join1.*
    FROM example
    LEFT JOIN (
        SELECT '2021-01-01' AS date, 1 AS extra_data
    ) AS join1
    ON example.date = join1.date
LEFT JOIN (
    SELECT '2021-01-01' AS date
) AS join2
ON example.date = join2.date);
```

但如果用旧的查询运行时执行它（在 24.3 里可以设置 `allow_experimental_analyzer = 0` 来模拟），我们反而会得到下面这个错误：

```
Received exception:
Code: 47. DB::Exception: Missing columns: 'extra_data' while processing query: 'WITH example AS (SELECT '2021-01-01' AS date, 1 AS node, 1 AS user) SELECT extra_data FROM (SELECT join1.* FROM example LEFT JOIN (SELECT '2021-01-01' AS date, 1 AS extra_data) AS join1 ON example.date = join1.date LEFT JOIN (SELECT '2021-01-01' AS date) AS join2 ON example.date = join2.date) SETTINGS allow_experimental_analyzer = 0', required columns: 'extra_data' 'extra_data'. (UNKNOWN_IDENTIFIER)
```

Analyzer 还支持在同一查询中使用多个 `ARRAY JOIN` 子句，这在以前是做不到的。

设想我们有下面这个 JSON 文件，里面包含订单、产品和评论。

```json
[
  {
    "order_id": 1,
    "products": [
      {
        "product_id": 101,
        "name": "Laptop",
        "reviews": [
          {"review_id": 1001, "rating": 5, "comment": "Excellent product!"},
          {"review_id": 1002, "rating": 4, "comment": "Very good, but could be cheaper."}
        ]
      },
      {
        "product_id": 102,
        "name": "Smartphone",
        "reviews": [
          {"review_id": 2001, "rating": 5, "comment": "Best phone I've ever had."},
          {"review_id": 2002, "rating": 3, "comment": "Battery life could be better."}
        ]
      }
    ]
  },
  {
    "order_id": 2,
    "products": [
      {
        "product_id": 103,
        "name": "Headphones",
        "reviews": [
          {"review_id": 3001, "rating": 5, "comment": "Great sound quality!"},
          {"review_id": 3002, "rating": 2, "comment": "Stopped working after a month."}
        ]
      },
      {
        "product_id": 104,
        "name": "E-book Reader",
        "reviews": [
          {"review_id": 4001, "rating": 4, "comment": "Makes reading so convenient!"},
          {"review_id": 4002, "rating": 5, "comment": "A must-have for book lovers."}
        ]
      }
    ]
  }
]
```

我们想把数据摊平，好让每条评论带着产品信息逐行展示。用下面这个查询就能做到：

```sql
SELECT
    review.rating AS rating,
    review.comment,
    product.product_id AS id,
    product.name AS name
FROM `products.json`
ARRAY JOIN products AS product
ARRAY JOIN product.reviews AS review
ORDER BY rating DESC
```

```text
   ┌─rating─┬─review.comment───────────────────┬──id─┬─name──────────┐
1. │      5 │ Excellent product!               │ 101 │ Laptop        │
2. │      5 │ Best phone I've ever had.        │ 102 │ Smartphone    │
3. │      5 │ Great sound quality!             │ 103 │ Headphones    │
4. │      5 │ A must-have for book lovers.     │ 104 │ E-book Reader │
5. │      4 │ Very good, but could be cheaper. │ 101 │ Laptop        │
6. │      4 │ Makes reading so convenient!     │ 104 │ E-book Reader │
7. │      3 │ Battery life could be better.    │ 102 │ Smartphone    │
8. │      2 │ Stopped working after a month.   │ 103 │ Headphones    │
   └────────┴──────────────────────────────────┴─────┴───────────────┘
```

现在我们可以把 tuple 的元素当作列来对待，这意味着可以把 `review` tuple 的所有元素整体传进去做格式化输出：

```sql
SELECT format('{}: {} [{}]', review.*) AS r
FROM `products.json`
ARRAY JOIN products AS product
ARRAY JOIN product.reviews AS review;
```

```
   ┌─r──────────────────────────────────────────┐
1. │ Excellent product!: 5 [1001]               │
2. │ Very good, but could be cheaper.: 4 [1002] │
3. │ Best phone I've ever had.: 5 [2001]        │
4. │ Battery life could be better.: 3 [2002]    │
5. │ Great sound quality!: 5 [3001]             │
6. │ Stopped working after a month.: 2 [3002]   │
7. │ Makes reading so convenient!: 4 [4001]     │
8. │ A must-have for book lovers.: 5 [4002]     │
   └────────────────────────────────────────────┘
```

我们还可以为 lambda 函数创建别名：

```sql
WITH x -> round(x * 1.2, 2) AS addTax
SELECT
    round(randUniform(8, 20), 2) AS amount,
    addTax(amount)
FROM numbers(5)
```

```
   ┌─amount─┬─addTax(amount)─┐
1. │  15.76 │          18.91 │
2. │  19.27 │          23.12 │
3. │   8.45 │          10.14 │
4. │   9.46 │          11.35 │
5. │  13.02 │          15.62 │
   └────────┴────────────────┘
```

还有一堆其他改进，可以在[演讲幻灯](https://presentations.clickhouse.com/release_24.3/)里读到。

> 💡 **译注**：Analyzer 之所以是这版的重点，是因为它换掉的不只是"优化器"，而是从语法解析到执行计划生成的整条链路。旧实现里 CTE 被当作子查询做文本级替换，别名作用域靠简单的 AST 遍历推断，所以一旦 CTE 出现在 JOIN 的右侧、或者需要跨层解析列引用，就会把 `extra_data` 这类本应可见的列判成"缺失"。新 Analyzer 建的是带作用域的查询树，列解析在树结构上做，这也是它顺便支持多个 `ARRAY JOIN`、lambda 别名的原因。代价是它还不够稳定，所以官方给的是"默认开启但标 beta"这种折中姿态。

## 从远程磁盘 ATTACH PARTITION

### 由 Unalian 贡献

[从另一块磁盘上挂载表](https://clickhouse.com/docs/en/sql-reference/statements/attach#attach-existing-database)这个功能在 ClickHouse 里已经存在一段时间了，但在看下一个特性前，先快速回顾一下它怎么用。

[ClickHouse/web-tables-demo](https://github.com/ClickHouse/web-tables-demo/tree/main) 仓库里放着英国房价数据集的数据库文件。我们可以通过执行下面的命令挂载那张表：

```sql
ATTACH TABLE uk_price_paid_web UUID 'cf712b4f-2ca8-435c-ac23-c4393efe52f7'
(
    price UInt32,
    date Date,
    postcode1 LowCardinality(String),
    postcode2 LowCardinality(String),
    type Enum8('other' = 0, 'terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4),
    is_new UInt8,
    duration Enum8('unknown' = 0, 'freehold' = 1, 'leasehold' = 2),
    addr1 String,
    addr2 String,
    street LowCardinality(String),
    locality LowCardinality(String),
    town LowCardinality(String),
    district LowCardinality(String),
    county LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY (postcode1, postcode2, addr1, addr2)
SETTINGS disk = disk(type = web, endpoint = 'https://raw.githubusercontent.com/ClickHouse/web-tables-demo/main/web/');
```

UUID 必须原样保留，否则挂载会不正常。执行 `ATTACH TABLE` 命令时你不会看到任何错误，但随后的查询不会返回任何结果。

接着我们可以执行下面的查询，找出最近 10 年按年份分组的平均房价：

```sql
SELECT
    toYear(date) AS year,
    round(avg(price)) AS price,
    bar(price, 0, 1000000, 80)
FROM uk_price_paid_web
GROUP BY year
ORDER BY year ASC;
```

```
    ┌─year─┬──price─┬─bar(price, 0, 1000000, 80)──────┐
 1. │ 2022 │ 387415 │ ██████████████████████████████▉ │
 2. │ 2021 │ 382166 │ ██████████████████████████████▌ │
 3. │ 2020 │ 376855 │ ██████████████████████████████▏ │
 4. │ 2019 │ 352562 │ ████████████████████████████▏   │
 5. │ 2018 │ 350913 │ ████████████████████████████    │
 6. │ 2017 │ 346486 │ ███████████████████████████▋    │
 7. │ 2016 │ 313543 │ █████████████████████████       │
 8. │ 2015 │ 297282 │ ███████████████████████▊        │
 9. │ 2014 │ 280029 │ ██████████████████████▍         │
10. │ 2013 │ 256928 │ ████████████████████▌           │
    └──────┴────────┴─────────────────────────────────┘

10 rows in set. Elapsed: 3.249 sec. Processed 27.40 million rows, 164.42 MB (8.43 million rows/s., 50.60 MB/s.)
Peak memory usage: 209.20 MiB.
```

这个查询耗时多少，取决于你运行它的机器的互联网带宽——数据并不存在本地，所以在查询能跑之前必须先把数据拉下来。

24.3 里 `ATTACH PARTITION` 命令得到更新，允许你从另一块/远程磁盘挂载数据，这样就能轻松把数据库从 GitHub 复制到我们的机器上。先创建一个 schema 相同的表：

```sql
CREATE TABLE uk_price_paid_local
(
    price UInt32,
    date Date,
    postcode1 LowCardinality(String),
    postcode2 LowCardinality(String),
    type Enum8('other' = 0, 'terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4),
    is_new UInt8,
    duration Enum8('unknown' = 0, 'freehold' = 1, 'leasehold' = 2),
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
```

然后就可以把 `uk_price_paid_web` 的数据挂到 `uk_price_paid_local` 上：

```sql
ALTER TABLE uk_price_paid_local
ATTACH PARTITION () FROM uk_price_paid_web;

0 rows in set. Elapsed: 4.669 sec.
```

这条命令把数据库文件从 GitHub 仓库复制到我们的机器上。这比执行 `INSERT INTO...SELECT AS` 查询要快得多——后者需要先把 GitHub 上的数据反序列化成内存中的数据结构，再重新序列化成我们机器上的数据库文件。

现在用本地表跑一下查询，找出平均成交价：

```sql
SELECT
    toYear(date) AS year,
    round(avg(price)) AS price,
    bar(price, 0, 1000000, 80)
FROM uk_price_paid_local
GROUP BY year
ORDER BY year DESC
LIMIT 10;
```

```
    ┌─year─┬──price─┬─bar(price, 0, 1000000, 80)──────┐
 1. │ 2022 │ 387415 │ ██████████████████████████████▉ │
 2. │ 2021 │ 382166 │ ██████████████████████████████▌ │
 3. │ 2020 │ 376855 │ ██████████████████████████████▏ │
 4. │ 2019 │ 352562 │ ████████████████████████████▏   │
 5. │ 2018 │ 350913 │ ████████████████████████████    │
 6. │ 2017 │ 346486 │ ███████████████████████████▋    │
 7. │ 2016 │ 313543 │ █████████████████████████       │
 8. │ 2015 │ 297282 │ ███████████████████████▊        │
 9. │ 2014 │ 280029 │ ██████████████████████▍         │
10. │ 2013 │ 256928 │ ████████████████████▌           │
    └──────┴────────┴─────────────────────────────────┘

10 rows in set. Elapsed: 0.045 sec.
```

快多了！

> 💡 **译注**：这里快的原因不是"缓存生效"，而是完全绕过了数据格式转换。ClickHouse 的 MergeTree 数据在磁盘上就是按 part 组织的一堆列文件，`ATTACH PARTITION` 本质上是把这些文件原样搬过来再登记进元数据；而 `INSERT INTO ... SELECT` 必须走完整的读取—反序列化—转换—再序列化—写盘流程。3.2 秒 vs 0.045 秒的差距，量级上就是"搬文件"和"重写数据"的差距。注意 `ATTACH PARTITION ()` 里的空括号表示"全部分区"，这是这条语法的特殊写法。

## 支持 S3 Express One Zone

### 由 Nikita Taranov 贡献

2023 年 11 月，Amazon 宣布支持 [S3 Express One Zone 存储类](https://aws.amazon.com/s3/storage-classes/express-one-zone/)，目标是提供更低的延迟和更高的每秒读取次数，但[价格高出很多（7 倍）](https://aws.amazon.com/s3/pricing/ )，[可用性也更低](https://aws.amazon.com/s3/faqs/)。

支持这个新存储类需要更新 AWS/S3 库，从 24.3 版本起，ClickHouse 支持对这些 bucket 的读写。更多信息见 [S3 Express 文档](https://clickhouse.com/docs/en/integrations/s3#s3express)。

我们来看看如何查询 S3 Express bucket 中的数据，以及可能获得怎样的性能收益。

我们最近参加了[一万亿行挑战](https://clickhouse.com/blog/clickhouse-1-trillion-row-challenge)，当时需要查询分布在 S3 bucket 中 10 万个 Parquet 文件里的一万亿行数据。我们把这些文件全部复制到了一个 S3 Express bucket 里。

接着，我们在与该 S3 Express bucket 相同的 region 和相同的可用区创建了一个 EC2 实例（这一点很重要，因为 express 是可用区级别的）。我们用的是 [c7gn.16xlarge](https://instances.vantage.sh/aws/ec2/c7gn.16xlarge) 实例类型，网络带宽 125 GB/s——对我们的需求来说绰绰有余。

然后我们下载并安装了 ClickHouse，并在配置文件里为 S3 express bucket 添加了一条配置：

```
<s3>
    <perf-bucket-url>
        <endpoint>https://super-fast-clickhouse--use1-az4--x-s3.s3express-use1-az4.us-east-1.amazonaws.com</endpoint>
        <region>us-east-1</region>
    </perf-bucket-url>
</s3>
```

`region` 属性在查询 bucket 时会用到，如果不指定这个配置，你会得到下面这个错误：

```
Region should be explicitly specified for directory buckets
```

配置好了，现在来看查询。首先，我们要统计所有文件里的记录数。由于查询的是 Parquet 文件，结果可以直接从每个文件的 Parquet 元数据算出来，因此不需要下载每一个文件。

先在普通 S3 bucket 上跑：

```sql
SELECT count()
FROM s3('https://clickhouse-1trc.s3.amazonaws.com/1trc/measurements-*.parquet', '<key>', '<secret>') SETTINGS schema_inference_use_cache_for_s3=0;


1 row in set. Elapsed: 219.933 sec. Processed 1.00 trillion rows, 11.30 MB (4.55 billion rows/s., 51.36 KB/s.)
```

现在换成 S3 express。S3 express API 不支持文件路径里的 glob 表达式，所以我们改为返回 bucket 中的所有文件。这也会把根目录一并返回，我们用 `WHERE` 子句把它去掉（这个问题我们还得处理）。

```sql
SELECT count()
FROM s3('https://super-fast-clickhouse--use1-az4--x-s3.s3express-use1-az4.us-east-1.amazonaws.com/1trc/*', '<key>', '<secret>', 'Parquet')
WHERE _file LIKE '%.parquet'
SETTINGS schema_inference_use_cache_for_s3 = 0

   ┌───────count()─┐
1. │ 1000000000000 │ -- 1.00 trillion
   └───────────────┘


1 row in set. Elapsed: 29.544 sec. Processed 1.00 trillion rows, 0.00 B (33.85 billion rows/s., 0.00 B/s.)
Peak memory usage: 99.29 GiB.
```

我们把这几个查询跑了几遍，结果相近。对这个查询来说，性能提升了将近 7 倍。

把数据存在 S3 Express 的成本是每 GB $0.16，而普通 bucket 是每 GB $0.023。所以那 7 倍的性能提升，对应的是 7 倍的存储成本增长。

再看看跑一万亿行挑战里的实际查询会怎样——它计算按站点分组的最小值、最大值和平均值。这个查询需要我们下载全部 10 万个文件，ClickHouse 会并行下载。对这个查询来说延迟没那么重要，所以性能提升应该不如 `count` 查询那么明显。

先看普通 bucket：

```sql
SELECT
    station,
    min(measure),
    max(measure),
    round(avg(measure), 2)
FROM s3('https://clickhouse-1trc.s3.amazonaws.com/1trc/measurements-*.parquet', '', '')
GROUP BY station
ORDER BY station ASC
FORMAT `Null`

0 rows in set. Elapsed: 3087.855 sec. Processed 1.00 trillion rows, 2.51 TB (323.85 million rows/s., 813.71 MB/s.)
Peak memory usage: 98.87 GiB.
```

刚好超过 51 分钟。那 S3 Express 呢？

```sql
SELECT
    station,
    min(measure),
    max(measure),
    round(avg(measure), 2)
FROM s3('https://super-fast-clickhouse--use1-az4--x-s3.s3express-use1-az4.us-east-1.amazonaws.com/1trc/*', '', '', 'Parquet')
WHERE _file LIKE '%.parquet'
GROUP BY station
ORDER BY station ASC
FORMAT `Null`
SETTINGS schema_inference_use_cache_for_s3 = 0

0 rows in set. Elapsed: 1227.979 sec. Processed 1.00 trillion rows, 2.51 TB (814.35 million rows/s., 2.05 GB/s.)
Peak memory usage: 98.90 GiB.
```

刚好超过 20 分钟，所以这次的提升大约是 2.5 倍。

总结一下：S3 Express 显著降低了查询延迟，代价是价格同比例上涨。这在"大量小文件、延迟主导查询时间"的场景里很重要。而在必须下载大文件、且查询本身并行度足够的场景里，Express 层的好处就没那么明显了。

---

## 总结

- **Analyzer 从实验走向默认是 24.3 的核心事件。** 它在 24.3 里是 beta，计划在 24.4/24.5 转正并删除旧实现，因此现在正是拿自己的查询负载回归验证的窗口期：先跑一遍默认配置，出错再临时用 `allow_experimental_analyzer = 0` 回退并上报。
- **`ATTACH PARTITION ... FROM` 支持远程磁盘，改变了"搬数据"的成本结构。** 它绕过序列化/反序列化，直接把 part 文件复制登记，适合在环境之间迁移静态数据集；但它不解决"数据源在远端所以查询慢"的问题，只有在数据落本地之后才快。
- **S3 Express One Zone 性价比要按查询类型算。** 小文件多、延迟主导（如只看 Parquet 元数据的 `count()`）能拿到约 7 倍收益；需要下载大文件、并行度已打满的聚合查询只有约 2.5 倍。而存储单价同样是 7 倍，所以只值得给热数据或元数据密集的场景用。
- **多个 `ARRAY JOIN` 是 JSON 摊平的实用补充。** 过去要把"订单→产品→评论"三层嵌套展开成行，得靠多次子查询或 `arrayJoin` 配合手工下标；现在一条语句串两个 `ARRAY JOIN` 即可，并且 tuple 可以用 `review.*` 整体传入 `format()`。
- **小坑**：`ATTACH TABLE` 使用 web 磁盘时 UUID 必须原样保留，写错了不报错但查询返回空结果——这类"静默失败"在迁移脚本里最容易漏测。
