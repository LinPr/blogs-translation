# ClickHouse 的原生随机采样

> 原文标题：Native random sampling in ClickHouse
> 原文链接：https://clickhouse.com/blog/native-random-sampling
> 发布日期：2026-05-22

---

## 核心要点

- 采样键必须**高基数且均匀分布**：用 `sipHash64(postcode1, postcode2)` 分 10 个桶，每桶占比落在 9.87%–10.2%；换成低基数的 `county`（只有 132 个唯一值），桶占比就歪到 4.6%–18.22%。
- `SAMPLE BY` 指定的键必须出现在 `ORDER BY` 里，且要**放在最前面**，采样才能退化成一次主键区间裁剪。
- `SAMPLE 0.1` 在 3045 万行的表上返回 310 万行；`SAMPLE 100000` 返回 10.3 万行（「至少」10 万）。
- 聚合里依赖总量的部分必须乘 `_sample_factor` 才能还原全量：`sum(price)` 在 10% 采样下是 7416 亿，乘上因子后是 7.42 万亿。
- `avg`、`count`、`quantile` 不需要调整；采样后的总量估算误差约 2–3%。
- 真实分析查询从 687 ms 降到 141 ms（约 80%），执行计划显示只扫了 **384/3719** 个 granule；代价是销量数字偏差 7–8%。

## 导读

全表聚合跑不动的时候，ClickHouse 允许你只对数据的一个随机子集执行查询，前提是建表时就留好了采样键。这篇文章用一个 3045 万行的英国房价数据集，把整件事拆成可验证的步骤：先证明某个键的哈希分布是否均匀，再建带 `SAMPLE BY` 的表，然后分别用比例和行数两种模式采样，最后用一个真实的分析查询对比全量与 10% 采样的耗时与精度。读完你能拿到判断「某个列能不能当采样键」的量化方法，以及一条最容易踩的坑——`sum` 类聚合不乘 `_sample_factor` 会直接少算一个数量级。

---

## 建表与导数

我们用[英国房价数据集](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid)，它包含略多于 3000 万条房产成交记录。先建表：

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
```

然后导入数据：

```sql
INSERT INTO uk_price_paid
SELECT
    toUInt32(price_string) AS price,
    parseDateTimeBestEffortUS(time) AS date,
    splitByChar(' ', postcode)[1] AS postcode1,
    splitByChar(' ', postcode)[2] AS postcode2,
    transform(a, ['T', 'S', 'D', 'F', 'O'], ['terraced', 'semi-detached', 'detached', 'flat', 'other']) AS type,
    b = 'Y' AS is_new,
    transform(c, ['F', 'L', 'U'], ['freehold', 'leasehold', 'unknown']) AS duration,
    addr1,
    addr2,
    street,
    locality,
    town,
    district,
    county
FROM url(
    'http://prod1.publicdata.landregistry.gov.uk.s3-website-eu-west-1.amazonaws.com/pp-complete.csv',
    'CSV',
    'uuid_string String,
    price_string String,
    time String,
    postcode String,
    a String,
    b String,
    c String,
    addr1 String,
    addr2 String,
    street String,
    locality String,
    town String,
    district String,
    county String,
    d String,
    e String'
) SETTINGS max_http_get_redirects=10;
```

接着可以用下面这条查询数出表里全部行数：

```sql
SELECT count()
FROM uk_price_paid;
```

结果：

```shell
┌──count()─┐
│ 30452463 │ -- 30.45 million
└──────────┘

1 row in set. Elapsed: 0.002 sec.
```

## 选一个采样键

现在假设我们想在这份数据的样本上跑聚合查询，因为对全量数据跑这些查询不够快。要做到这一点，建表时必须指定采样键（sample key）。

采样键是一个表达式，它决定采样时哪些行会被纳入。这个键应当是无符号整数（例如某个哈希值）、基数高、并且在其值域上分布均匀。符合条件的一个函数是 [`sipHash64`](https://clickhouse.com/docs/sql-reference/functions/hash-functions#sipHash64)，它是一个返回 64 位值的加密哈希函数。

我们可以通过检查它对 `postcode1` 和 `postcode2` 的分布是否均匀来验证这一点。下面这条查询对 `postcode1` 和 `postcode2` 算 `sipHash64`，再把哈希值向下取整分成 10 个桶，每个桶应当容纳大约 10% 的值。

```sql
WITH pow(2, 64) AS maxUInt64, 10 AS numBuckets
SELECT
    floor(sipHash64(postcode1, postcode2) / (maxUInt64 / numBuckets)) AS bucket,
    count() AS rows,
    round(count() / (SELECT count() FROM uk_price_paid) * 100, 2) AS pct
FROM uk_price_paid
GROUP BY bucket
ORDER BY bucket;
```

跑出来会看到：

```shell
┌─bucket─┬────rows─┬───pct─┐
│      0 │ 3106578 │  10.2 │
│      1 │ 3025622 │  9.94 │
│      2 │ 3043133 │  9.99 │
│      3 │ 3033438 │  9.96 │
│      4 │ 3063534 │ 10.06 │
│      5 │ 3048884 │ 10.01 │
│      6 │ 3005960 │  9.87 │
│      7 │ 3053378 │ 10.03 │
│      8 │ 3029517 │  9.95 │
│      9 │ 3042419 │  9.99 │
└────────┴─────────┴───────┘
```

每个桶都恰好落在 10% 附近——有的少一点，有的多一点，但都非常接近。因此 `postcode1` 与 `postcode2` 会是个不错的选择。

反过来，我们看看换成对 `county` 做哈希会怎样：

```sql
WITH pow(2, 64) AS maxUInt64, 10 AS numBuckets
SELECT
    floor(sipHash64(county) / (maxUInt64 / numBuckets)) AS bucket,
    count() AS rows,
    round(count() / (SELECT count() FROM uk_price_paid) * 100, 2) AS pct
FROM uk_price_paid
GROUP BY bucket
ORDER BY bucket;
```

```shell
┌─bucket─┬────rows─┬───pct─┐
│      0 │ 2853723 │  9.37 │
│      1 │ 2543953 │  8.35 │
│      2 │ 4568680 │    15 │
│      3 │ 1402093 │   4.6 │
│      4 │ 5547516 │ 18.22 │
│      5 │ 1402865 │  4.61 │
│      6 │ 4854564 │ 15.94 │
│      7 │ 2820334 │  9.26 │
│      8 │ 2649867 │   8.7 │
│      9 │ 1808868 │  5.94 │
└────────┴─────────┴───────┘
```

这次每个桶的数据量从 4.6% 到 18% 不等，分布远不如前者均匀。因此 `county` 就不是个好选择。原因在于 `county` 是低基数列，只有 132 个唯一值。于是我们只算出 132 个哈希值，把它们摊到 10 个桶里，平均每桶大约 13 个郡；而每桶的行数取决于这些郡卖出了多少套房子。

下面这条查询展示了各郡成交量的分布有多不均匀：

```sql
SELECT county,
       round((100 * count()) / sum(count()) OVER (), 2) AS pct
FROM uk_price_paid
GROUP BY county
ORDER BY pct DESC
LIMIT 10
```

```shell
┌─county─────────────┬──pct─┐
│ GREATER LONDON     │ 12.7 │
│ GREATER MANCHESTER │ 4.45 │
│ WEST MIDLANDS      │  3.8 │
│ WEST YORKSHIRE     │  3.8 │
│ KENT               │ 2.84 │
│ ESSEX              │ 2.77 │
│ HAMPSHIRE          │  2.6 │
│ LANCASHIRE         │ 2.29 │
│ SURREY             │ 2.23 │
│ MERSEYSIDE         │ 2.13 │
└────────────────────┴──────┘
```

大伦敦占了全部成交的将近 13%，所以它落到哪个桶，那个桶就会严重偏斜。

作为对比，`postcode1`/`postcode2` 的组合有 132 万个不同取值，足以让哈希函数发挥出均匀分散数据的作用。

> 💡 **译注**：这里的关键不是「哈希好不好」，而是**哈希的输入有多少个不同取值**。哈希函数只保证「不同的输入映射到值域上近似均匀」，它并不知道每个输入对应多少行。所以当输入只有 132 个（郡），你最多只能得到 132 个均匀散落的点，而每个点背后背着多少行完全取决于现实世界的分布——大伦敦就是那个背着 12.7% 的点。要让采样准，选一个行数分布本身就接近均匀、且取值足够多的列。

## 建带采样键的表

接下来，我们用采样键建一个新版本的表。[`SAMPLE BY`](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree#sample-by) 键必须是主键（也就是 `ORDER BY` 表达式）的一部分。我们把 `sipHash64(postcode1, postcode2)` 加到 `ORDER BY` 的最前面，这样从采样中获得的收益最大。

```sql
CREATE TABLE uk_price_paid_sample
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
ORDER BY (sipHash64(postcode1, postcode2), postcode1, postcode2, addr1, addr2)
SAMPLE BY sipHash64(postcode1, postcode2);
```

现在把原表的数据插进新表：

```sql
INSERT INTO uk_price_paid_sample
SELECT *
FROM uk_price_paid;
```

## 在表上采样

表准备好了，开始采样！数据采样是确定性的，也就是说同一条 `SELECT .. SAMPLE` 查询的结果永远相同。`SAMPLE` 子句有两种模式。

第一种是**按比例**，我们给一个 0 到 1 之间的值，查询就在那一比例的数据上执行。

```sql
SELECT count()
FROM uk_price_paid_sample
SAMPLE 0.1;
```

这条查询取哈希值域的前 10%，也就是所有满足 `sipHash64(postcode1, postcode2) < 2^64 * 0.1` 的行。结果如下：

```shell
┌─count()─┐
│ 3106578 │ -- 3.11 million
└─────────┘

1 row in set. Elapsed: 0.043 sec.
```

表里共有 3045 万行，10% 就是 304.5 万行，与我们拿到的 311 万相当接近。

第二种是**按行数**，我们指定一个希望返回的最小行数：

```sql
SELECT count()
FROM uk_price_paid_sample
SAMPLE 100000;
```

这会返回*至少* 10 万行。ClickHouse 计算出一个阈值 `(100000 / estimated_table_rows) * 2^64`，然后选出哈希值低于该阈值的行。查询结果如下：

```shell
┌─count()─┐
│  103347 │
└─────────┘

1 row in set. Elapsed: 0.009 sec.
```

两种情况下，由于哈希值本身是主索引的一部分，ClickHouse 都能快速跳过哈希值高于阈值的 granule。

{{< figure src="/images/posts/clickhouse/blog-0675-native-random-sampling/01-flow.svg" caption="采样为什么快：哈希值既是采样键又是排序键的首列，于是「取 10% 的数据」等价于「取哈希值域的前 10% 区间」，查询只需按主键做一次区间定位并跳过其余 granule。" >}}

## `_sample_factor` 虚拟列

使用采样时，我们还可以用 `_sample_factor`——这是一个虚拟列，告诉你每一条被采样到的行代表全量数据中的多少行。没有采样时它是 1；10% 采样时是 10；按行数采样时大约是 304.5。

如果我们要估算总行数，可以把 `_sample_factor` 求和，如下所示：

```sql
SELECT 'None' AS sampleType, count(), sum(_sample_factor)
FROM uk_price_paid_sample

UNION ALL

SELECT 'Fraction (0.1)' AS sampleType, count(), sum(_sample_factor)
FROM uk_price_paid_sample SAMPLE 0.1

UNION ALL

SELECT 'Number (100,000)' AS sampleType, count(), sum(_sample_factor)
FROM uk_price_paid_sample SAMPLE 100000;
```

```shell
┌─sampleType───────┬──count()─┬─sum(_sample_factor)─┐
│ None             │ 30452463 │            30452463 │
│ Fraction (0.1)   │  3106578 │            31065780 │
│ Number (100,000) │   103347 │  31471706.936610293 │
└──────────────────┴──────────┴─────────────────────┘
```

两种采样方式把总行数都高估了 2–3%，这已经相当不错。

同样的原理适用于其他聚合。如果我们在 10% 样本上跑 `sum(price)`，拿到的会大致是真实总量的 10%：

```sql
SELECT sum(price)
FROM uk_price_paid_sample
SAMPLE 0.1;
```

```shell
┌───sum(price)─┐
│ 741594301263 │ -- 741.59 billion
└──────────────┘
```

要得到全量估算值，需要乘以 `_sample_factor`：

```sql
SELECT sum(price * _sample_factor)
FROM uk_price_paid_sample
SAMPLE 0.1;
```

```shell
┌─sum(multiply⋯le_factor))─┐
│            7415943012630 │ -- 7.42 trillion
└──────────────────────────┘
```

`avg` 与 `count` 在样本上无需调整就是安全的——对一个子集求平均或计数，结果与全量数据集相同；但任何依赖「总体总量」的聚合，比如 `sum`，都需要用 `_sample_factor` 缩放回去。

要记住，采样总会带来一点误差——这是我们为了更快的查询时间所付出的代价。

## 对真实分析查询采样

现在我们把采样用在一个真实的分析查询上。对给定年份里的每个郡、城镇和房产类型，我们想要总销量、平均价格与中位数。我们按郡和城镇各限一行，否则结果会被大伦敦刷屏。

```sql
SELECT county, town, type,
       toYear(date) AS year,
       sum(_sample_factor) AS sales,
       round(avg(price)) AS avgPrice,
       round(quantile(0.5)(price)) AS median
FROM uk_price_paid_sample
GROUP BY county, town, type, year
ORDER BY sales DESC
LIMIT 1 BY county, town
LIMIT 5;
```

```shell
┌─county─────────────┬─town───────┬─type─────┬─year─┬─sales─┬─avgPrice─┬─median─┐
│ GREATER LONDON     │ LONDON     │ flat     │ 2006 │ 65567 │   296793 │ 242500 │
│ GREATER MANCHESTER │ MANCHESTER │ terraced │ 2004 │  9896 │    80212 │  71000 │
│ WEST MIDLANDS      │ BIRMINGHAM │ terraced │ 2002 │  8266 │    73946 │  67500 │
│ MERSEYSIDE         │ LIVERPOOL  │ terraced │ 2003 │  6507 │    52895 │  42500 │
│ WEST YORKSHIRE     │ LEEDS      │ terraced │ 2002 │  5921 │    64886 │  55000 │
└────────────────────┴────────────┴──────────┴──────┴───────┴──────────┴────────┘

```

我跑了几次，耗时如下：

```shell
5 rows in set. Elapsed: 0.687 sec. Processed 30.45 million rows, 290.09 MB (44.36 million rows/s., 422.55 MB/s.)
Peak memory usage: 481.82 MiB.

5 rows in set. Elapsed: 0.721 sec. Processed 30.45 million rows, 290.09 MB (42.22 million rows/s., 402.20 MB/s.)
Peak memory usage: 496.21 MiB.

5 rows in set. Elapsed: 0.748 sec. Processed 30.45 million rows, 290.09 MB (40.69 million rows/s., 387.62 MB/s.)
Peak memory usage: 500.59 MiB.
```

现在看看只采样 10% 数据会怎样：

```sql
SELECT county, town, type,
       toYear(date) AS year,
       sum(_sample_factor) AS sales,
       round(avg(price)) AS avgPrice,
       round(quantile(0.5)(price)) AS median
FROM uk_price_paid_sample SAMPLE 0.1
GROUP BY county, town, type, year
ORDER BY sales DESC
LIMIT 1 BY county, town
LIMIT 5;
```

```shell
┌─county─────────────┬─town───────┬─type─────┬─year─┬─sales─┬─avgPrice─┬─median─┐
│ GREATER LONDON     │ LONDON     │ flat     │ 2006 │ 70500 │   287644 │ 240000 │
│ GREATER MANCHESTER │ MANCHESTER │ terraced │ 2004 │ 10380 │    75479 │  66000 │
│ WEST MIDLANDS      │ BIRMINGHAM │ terraced │ 2002 │  8480 │    73869 │  68000 │
│ MERSEYSIDE         │ LIVERPOOL  │ terraced │ 2004 │  6640 │    78769 │  68000 │
│ WEST YORKSHIRE     │ LEEDS      │ terraced │ 2002 │  6320 │    64598 │  54050 │
└────────────────────┴────────────┴──────────┴──────┴───────┴──────────┴────────┘
```

同样再跑三次：

```shell
5 rows in set. Elapsed: 0.169 sec. Processed 2.91 million rows, 38.31 MB (17.23 million rows/s., 226.97 MB/s.)
Peak memory usage: 238.06 MiB.

5 rows in set. Elapsed: 0.141 sec. Processed 3.15 million rows, 41.49 MB (22.30 million rows/s., 294.09 MB/s.)
Peak memory usage: 177.00 MiB.

5 rows in set. Elapsed: 0.185 sec. Processed 2.12 million rows, 27.82 MB (11.45 million rows/s., 150.14 MB/s.)
Peak memory usage: 179.40 MiB.
```

取各次中的最好成绩：采样时耗时 141 毫秒，全量查询时 687 毫秒，约提升 80%。

采样查询的执行计划如下：

```shell
    ┌─explain──────────────────────────────────────────────────────┐
 1. │ Expression (Project names)                                   │
 2. │   Limit                                                      │
 3. │     LimitBy                                                  │
 4. │       Expression ((Before LIMIT BY + (Before ORDER BY + Proj⋯│
 5. │         Sorting (Sorting for ORDER BY)                       │
 6. │           Expression ((Before ORDER BY + Projection))        │
 7. │             Aggregating                                      │
 8. │               Expression ((Before GROUP BY + Change column n⋯│
 9. │                 ReadFromMergeTree (default.uk_price_paid_sam⋯│
10. │                 Indexes:                                     │
11. │                   PrimaryKey                                 │
12. │                     Keys:                                    │
13. │                       sipHash64(postcode1, postcode2)        │
14. │                     Condition: (sipHash64(postcode1, postcod⋯│
15. │                     Parts: 9/9                               │
16. │                     Granules: 384/3719                       │
17. │                     Search Algorithm: binary search          │
18. │                   Ranges: 9                                  │
    └──────────────────────────────────────────────────────────────┘
```

从第 16 行可以看到，查询只扫描了 384/3719 个 granule，这解释了查询时间为何缩短。

从结果看，销量数字偏差约 7–8%，平均价格更接近，中位数也略有偏差。对探索性工作来说，这大概是合理的。

## 小结

当你需要快速的近似答案、并且能容忍少量误差时，采样就很有用。如果你只想从本文记住三件事：选一个高基数列作为采样键，把采样键放在 `ORDER BY` 最前面以获得最快的查询，并用 `_sample_factor` 缩放 `sum` 类聚合。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟就能用上 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-661-get-started-today-sign-up&utm_blogctaid=661)

---

## 总结

- **采样键的选择是唯一需要认真研究的决策。** 判断方法很具体：把候选列的 `sipHash64` 分 10 个桶统计行数占比，接近 10% ± 小偏差才能用；低基数列（本例 `county` 只有 132 个值）必然出现 4.6%–18% 这类偏斜。
- **`SAMPLE BY` 的键必须进 `ORDER BY` 且放最前**，这样采样才能变成主键区间裁剪——执行计划里 `Granules: 384/3719` 就是这一点的直接证据。
- **两种模式语义不同**：`SAMPLE 0.1` 是「值域前 10%」，`SAMPLE 100000` 是「至少 10 万行」，后者按 `(目标行数 / 估算总行数) * 2^64` 反算阈值。
- **只对 `sum` 类聚合做缩放。** `avg`、`count`、`quantile` 直接在样本上算即可；凡是依赖总体总量的（`sum`、依赖 `sum` 的比率）都要乘 `_sample_factor`，否则结果会差一个数量级。
- **精度换速度的账要提前算清楚。** 本例 80% 的时间节省对应 7–8% 的销量偏差、2–3% 的总量高估；用于探索性分析与趋势判断没问题，用于对外报表或计费则不合适。采样是确定性的（同一查询结果稳定），但误差不会随重复执行而消失。
