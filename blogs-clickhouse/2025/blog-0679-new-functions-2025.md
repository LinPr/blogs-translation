# 2025 年你可能错过的那些新函数

> 原文标题：New functions you might have missed in 2025
> 原文链接：https://clickhouse.com/blog/new-functions-2025
> 发布日期：2025-12-17
> 原文作者：Mark Needham

---

## 核心要点

- 2025 年 ClickHouse 一共引入了 **119** 个新函数；查询 `system.functions` 里 `introduced_in LIKE '25%'` 即可自行统计。
- 单版本新增数量峰值在 **25.7（25 个）**，其次 25.5 与 25.8 各 18 个；25.1、25.2 与 25.12 各只有 2 个。
- **`mapContainsValueLike`**（25.5）用 `LIKE` 模式匹配 Map 的值，一条查询就能在人员画像类数据里做模糊筛选。
- **`perimeterCartesian` / `perimeterSpherical`**（25.10）分别按平面与球面计算 Geometry 周长；球面版本返回单位球上的弧度，需乘地球半径才得到米或公里。
- **`HMAC`**（25.12）支持 sha256 等算法做消息签名；**`argAndMin` / `argAndMax`**（25.11）一次返回「极值 + 对应维度值」的元组，省掉一次 `argMax` 查询。
- **`sparseGrams`**（25.5，GitHub 团队发明）可直接替代 n-gram 建搜索索引；**`stringBytesUniq`**（25.6）、**`financialInternalRateOfReturn`**（25.7）、**`toInterval`**（25.4）、**`timeSeriesRange`**（25.8）分别补齐字符串、金融、时间间隔与时间序列生成能力。

## 导读

ClickHouse 每次发版都有发布博客，但受篇幅所限，总有一批新函数没被写进去——2025 年这样的函数有 119 个。Mark Needham 从 `system.functions` 表出发，先教你怎么自己统计和列举这些函数，再挑出九个有代表性的做实例演示：Map 模糊匹配、几何周长、HMAC 签名、argMax 的元组版本、稀疏 n-gram、唯一字节数统计、内部收益率、统一的 `toInterval`，以及时间序列生成。每个函数都配了可直接跑的 SQL 和真实输出，读完你能判断哪些值得替换掉手头现有的写法。文中还顺带演示了两个实用技巧：用 UDF 对语义化版本号排序，以及如何用 `system.functions` 的 `description` 字段做函数发现。

---

我的同事 Tom Schreiber 和我每次发版后都会写一篇博客，重点讲该版本的重要变化，比如新的数据湖 catalog 或 join 性能的改进。

但在每个版本里，往往还有一些新函数我们来不及覆盖。这篇博客里，我要挑几个 2025 年引入、但可能被你忽略的新函数来讲讲。

## 2025 年一共引入了多少个函数？

先说个冷知识：你可以用下面这条查询查出一共有多少个函数是在 2025 年引入的：

```sql
select count()
FROM system.functions
WHERE introduced_in LIKE '25%';
```

```shell
┌─count()─┐
│     119 │
└─────────┘
```

我们还可以统计每个版本分别引入了多少个。为此，我们借用[一个对语义化版本号排序的用户定义函数](https://clickhouse.com/blog/semantic-versioning-udf)：

```sql
CREATE FUNCTION sortableSemVer AS version ->
  arrayMap(
    x -> toUInt32OrZero(x),
    splitByChar('.', extract(version, '(\d+(\.\d+)+)'))
  );
```

然后就可以写出下面这条查询：

```sql
SELECT introduced_in, count()
FROM system.functions
WHERE introduced_in LIKE '25%'
GROUP BY ALL
ORDER BY sortableSemVer(introduced_in);
```

```shell
┌─introduced_in─┬─count()─┐
│ 25.1          │       2 │
│ 25.2          │       2 │
│ 25.3          │       3 │
│ 25.4          │       7 │
│ 25.5          │      18 │
│ 25.6          │      17 │
│ 25.7          │      25 │
│ 25.8          │      18 │
│ 25.9          │       8 │
│ 25.10         │      10 │
│ 25.11         │       7 │
│ 25.12         │       2 │
└───────────────┴─────────┘
```

我们还可以用下面这条查询拿到函数清单：

```sql
 SELECT
    name,
    introduced_in AS version,
    if(length(description) > 80,
       substring(description, 1, 80) || '...',
       description) AS description
FROM system.functions
WHERE introduced_in LIKE '25%'
ORDER BY sortableSemVer(introduced_in);
```

为节省篇幅，结果只截取十行：

```shell
Row 1:
──────
name:        variantElement
version:     25.2
description:
Extracts a column with specified type from a `Variant` column.


Row 2:
──────
name:        numericIndexedVectorPointwiseMultiply
version:     25.7
description:
Performs pointwise multiplication between a numericIndexedVector and either ano...

Row 3:
──────
name:        __patchPartitionID
version:     25.5
description:
Internal function. Receives the name of a part and a hash of patch part's colum...

Row 4:
──────
name:        readWKBPolygon
version:     25.5
description:
                Parses a Well-Known Binary (WKB) representation of a Polygon ge...

Row 5:
──────
name:        initialQueryStartTime
version:     25.4
description:
Returns the start time of the initial current query.
`initialQueryStartTime` re...
```

接下来看看其中一些新函数。

## mapContainsValueLike

[mapContainsValueLike](https://clickhouse.com/docs/sql-reference/functions/tuple-map-functions#mapcontainsvaluelike) 在 ClickHouse 25.5 中加入，用于检查一个 map 里是否存在用 `LIKE` 运算符匹配指定模式的值。

假设我们有下面这条查询，它返回公司名与用例详情：

```sql
SELECT
        'Netflix' AS company,
        map('use_case', 'streaming analytics', 'scale', '5 petabytes daily') AS details
    UNION ALL
    SELECT
        'Tesla',
        map('use_case', 'observability platform', 'scale', 'quadrillion rows', 'feature', 'vector search')
    UNION ALL
    SELECT
        'Anthropic',
        map('use_case', 'AI observability', 'scale', 'billions of events')
    UNION ALL
    SELECT
        'Uber',
        map('use_case', 'ride analytics', 'scale', 'petabyte scale')
FORMAT Vertical;
```

```shell
Row 1:
──────
company: Netflix
details: {'use_case':'streaming analytics','scale':'5 petabytes daily'}

Row 2:
──────
company: Tesla
details: {'use_case':'observability platform','scale':'quadrillion rows','feature':'vector search'}

Row 3:
──────
company: Anthropic
details: {'use_case':'AI observability','scale':'billions of events'}

Row 4:
──────
company: Uber
details: {'use_case':'ride analytics','scale':'petabyte scale'}
```

然后我们可以写下面这条查询，检查这些 map 里是否有值包含 `obser`、`petabyte` 或 `vector` 这几个词：

```sql
WITH useCases AS (
    SELECT
        'Netflix' AS company,
        map('use_case', 'streaming analytics', 'scale', '5 petabytes daily') AS details
    UNION ALL
    SELECT
        'Tesla',
        map('use_case', 'observability platform', 'scale', 'quadrillion rows', 'feature', 'vector search')
    UNION ALL
    SELECT
        'Anthropic',
        map('use_case', 'AI observability', 'scale', 'billions of events')
    UNION ALL
    SELECT
        'Uber',
        map('use_case', 'ride analytics', 'scale', 'petabyte scale')
)
SELECT
    company,
    details,
    mapContainsValueLike(details, '%observ%') AS is_observability,
    mapContainsValueLike(details, '%petabyte%') AS petabyte_scale,
    mapContainsValueLike(details, '%vector%') AS has_vector_search
FROM useCases
FORMAT Vertical;
```

会得到如下结果：

```shell
Row 1:
──────
company:           Netflix
details:           {'use_case':'streaming analytics','scale':'5 petabytes daily'}
is_observability:  0
petabyte_scale:    1
has_vector_search: 0

Row 2:
──────
company:           Tesla
details:           {'use_case':'observability platform','scale':'quadrillion rows','feature':'vector search'}
is_observability:  1
petabyte_scale:    0
has_vector_search: 1

Row 3:
──────
company:           Anthropic
details:           {'use_case':'AI observability','scale':'billions of events'}
is_observability:  1
petabyte_scale:    0
has_vector_search: 0

Row 4:
──────
company:           Uber
details:           {'use_case':'ride analytics','scale':'petabyte scale'}
is_observability:  0
petabyte_scale:    1
has_vector_search: 0
```

## perimeterCartesian

[`perimeterCartesian`](https://clickhouse.com/docs/sql-reference/functions/geo/geometry#perimetercartesian) 在 ClickHouse 25.10 中加入，用于在笛卡尔（平面）坐标系里计算给定 Geometry 对象的周长。

我们来看看计算一个正方形周长时会怎样：

```sql
SELECT perimeterCartesian(readWKT('POLYGON((0 0,1 0,1 1,0 1,0 0))'));
```

```shell
┌─perimeterCar⋯ 1,0 0))'))─┐
│                        4 │
└──────────────────────────┘
```

我们还有 [`perimeterSpherical`](https://clickhouse.com/docs/sql-reference/functions/geo/geometry#perimeterspherical)，它在球面上计算 Geometry 对象的周长。所以如果想算环绕伦敦的 M25 高速公路的周长，可以改用 `perimeterSpherical`：

```sql
WITH
    readWKT('POLYGON((0.13870239257812503 51.2968127854147, 0.16342163085937503 51.37403072457134, 0.212860107421875 51.41516045575089, 0.27053833007812506 51.483627853536014, 0.27328491210937506 51.54686881000932, 0.25405883789062506 51.633894901713354, 0.13870239257812503 51.67308742846449, 0.08102416992187501 51.695224736990404, -0.023345947265625003 51.68500886266592, -0.12222290039062501 51.69352225137908, -0.29525756835937506 51.71224607096211, -0.37490844726562506 51.71905281158759, -0.44631958007812506 51.68330599278565, -0.49850463867187506 51.64412230646439, -0.5259704589843751 51.55028473901506, -0.5039978027343751 51.51440469156115, -0.5369567871093751 51.44255973575031, -0.5177307128906251 51.37403072457134, -0.41061401367187506 51.30883300776494, -0.29525756835937506 51.30539897974217, -0.15243530273437503 51.272762896039936, 0.04531860351562501 51.272762896039936, 0.13870239257812503 51.2968127854147))') AS m25,
    perimeterSpherical(m25) AS per_rad
SELECT
    per_rad,
    per_rad * 6371000 AS per_meters,
    per_rad * 6371 AS per_km;
```

这个函数返回的是单位球上的弧度长度，所以需要乘地球半径才能得到以米或公里为单位的结果：

```shell
┌──────────────per_rad─┬─────────per_meters─┬─────────────per_km─┐
│ 0.027954722202348813 │ 178099.53515116428 │ 178.09953515116428 │
└──────────────────────┴────────────────────┴────────────────────┘
```

这条高速公路的实际长度是 188 公里，所以我们的结果差得不算多——差距就归咎于我多边形画得不好吧。

## HMAC

[HMAC](https://clickhouse.com/docs/sql-reference/functions/encryption-functions)（Hash-based Message Authentication Code，基于哈希的消息认证码）是一种密码学构造，用于同时验证消息的完整性与真实性。ClickHouse 25.12 加入了这个函数。

我们拿单词 "ClickHouse" 生成签名，来看看怎么用它。结果以十六进制返回，所以我们用 [`hex`](https://clickhouse.com/docs/sql-reference/functions/encoding-functions#hex) 函数把它转成字符串：

```sql
SELECT hex(HMAC('sha256', 'ClickHouse', 'mySecretKey'))
```

```shell
┌─hex(HMAC('sha256', 'ClickHouse', 'mySecretKey'))─────────────────┐
│ 5A79F3AA2874164CFD9811F9D1DBCEBE428C9BC52A7F57303EC6BAFCD6C9377B │
└──────────────────────────────────────────────────────────────────┘
```

消息 "ClickHouse" 及其签名随后可以发给另一方。接收方用自己的那份密钥重新计算 HMAC，再与收到的签名比对，就能验证这条消息的真实性。

## argAndMin 与 argAndMax

ClickHouse 25.11 引入了 [argAndMax](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/argandmax) 和 [argandMin](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/argandmin) 函数。我们用[英国房价数据集](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid)来探索这两个函数。

假设我们想找出 2025 年售出的最贵房产，可以写这条查询：

```sql
SELECT max(price)
FROM uk_price_paid
WHERE toYear(date) = 2025;
```

```shell
┌─max(price)─┐
│  127700000 │ -- 127.70 million
└────────────┘
```

那怎么拿到与最高价对应的城镇呢？可以用 `argMax` 函数：

```sql
SELECT argMax(town, price)
FROM uk_price_paid
WHERE toYear(date) = 2025;
```

```shell
┌─argMax(town, price)─┐
│ PURFLEET-ON-THAMES  │
└─────────────────────┘
```

`argAndMax` 函数让我们既能拿到城镇，又能拿到对应的最高价：

```sql
SELECT argAndMax(town, price)
FROM uk_price_paid
WHERE toYear(date) = 2025;
```

```shell
┌─argAndMax(town, price)───────────┐
│ ('PURFLEET-ON-THAMES',127700000) │
└──────────────────────────────────┘
```

同样地，用 `argAndMin` 可以找出城镇及对应的最低价：

```sql
SELECT argAndMin(town, price)
FROM uk_price_paid
WHERE toYear(date) = 2025;
```

```shell
┌─argAndMin(town, price)─┐
│ ('CAMBRIDGE',100)      │
└────────────────────────┘
```

这看起来像脏数据，毕竟 2025 年一套房产卖 100 英镑实在不太可能！

> 💡 **译注**：`argAndMax` / `argAndMin` 的价值不在「少写一次查询」，而在**保证两个值来自同一行**。此前要拿「最高价 + 对应城镇」，常见写法是 `SELECT max(price), argMax(town, price)`——这能对，是因为两个聚合都在同一批行上求值且极值唯一；但一旦极值并列（多行同为最高价），或者你想同时取三个以上关联字段，就要写多次 `argMax`，而 ClickHouse 并不保证这几次 argMax 落在同一行上。返回元组的 `argAndMax` 把「极值」和「取到极值的那一行的其它列」绑定成原子结果，语义上等价于 SQL 标准的 `MAX(...) KEEP (DENSE_RANK FIRST ORDER BY ...)`，既避免了并列时的歧义，也让执行器只维护一份状态。

## sparseGrams

[`sparseGrams`](https://clickhouse.com/docs/sql-reference/functions/string-functions#sparseGrams) 在 ClickHouse 25.5 中加入，用于找出给定字符串中所有长度至少为 `n` 的子串，条件是：这些子串边界处的 `(n-1)`-gram 的哈希值，严格大于该子串内部任何 `(n-1)`-gram 的哈希值。它使用 CRC32 作为哈希函数。

> 视频：[sparseGrams 讲解](https://www.youtube.com/watch?v=K5LzKT4geq8)

我们来看看它怎么工作：

```sql
SELECT sparseGrams('ClickHouse') FORMAT Vertical;
```

```shell
Row 1:
──────
sparseGrams('ClickHouse'): ['Cli','lic','ick','lick','ckH','kHo','ckHo','lickHo','Hou','ous','Hous','use']
```

这个函数由 GitHub 团队发明，在构建搜索索引时可以作为 n-gram 的合适替代。

## stringBytesUniq

[`stringBytesUniq`](https://clickhouse.com/docs/sql-reference/functions/string-functions#stringBytesUniq) 在 ClickHouse 25.6 中引入，用于统计一个字符串里不同字节的数量。看几个例子：

```sql
SELECT
    stringBytesUniq('ClickHouse') AS ch,
    stringBytesUniq('Alexey Milovidov') AS alexey,
    stringBytesUniq('AAAAA') AS a;
```

```shell
┌─ch─┬─alexey─┬─a─┐
│ 10 │     11 │ 1 │
└────┴────────┴───┘
```

## financialInternalRateOfReturn

[`financialInternalRateOfReturn`](https://clickhouse.com/docs/sql-reference/functions/financial-functions) 在 ClickHouse 25.7 中引入，用来算出「按年计」的收益率（例如某笔投资的年化收益率）。

假设我们在 2020 年以 113 美元买入苹果股票，2021、2022、2023、2024 年什么都不做，然后在 2025 年以 231 美元卖出。可以用下面这条查询算出内部收益率：

```sql
SELECT financialInternalRateOfReturn([-113, 0, 0, 0, 0, 231])
```

```shell
┌─financialInt⋯0, 0, 231])─┐
│      0.15373669910090634 │
└──────────────────────────┘
```

这相当于 2020 到 2025 年间每年获得 15% 的回报。我们可以用下面这条查询验证这个逻辑：

```sql
SELECT 113 * power(1.15373669910090634, 5);
```

```shell
┌─multiply(113⋯009064, 5))─┐
│       230.99999999999997 │
└──────────────────────────┘
```

还有一个姊妹函数 [`financialInternalRateOfReturnExtended`](https://clickhouse.com/docs/sql-reference/functions/financial-functions#financialInternalRateOfReturnExtended)，用于现金流发生在不规则时间间隔（即具体日期）时的收益率计算。

所以我们可以用同一个苹果股票的例子，但这次使用实际买入与卖出的日期：

```sql
SELECT financialInternalRateOfReturnExtended(
  [-113, 231],
  [toDate('2020-09-11'), toDate('2025-03-05')]
);
```

```shell
┌─financialInt⋯5-03-05')])─┐
│      0.17295574412431242 │
└──────────────────────────┘
```

这一次收益率略高于 17%。

## toInterval

[`toInterval`](https://clickhouse.com/docs/sql-reference/functions/type-conversion-functions#toInterval) 在 ClickHouse 25.4 中引入，用于从数值和单位字符串构造一个 interval 值。

我们本来已经有各自独立的函数来做这件事（例如 `toIntervalSecond`、`toIntervalMinute`、`toIntervalDay` 等），而这个函数把它们统一到一个入口下。

看看怎么用：

```sql
SELECT
    toInterval(5, 'second') AS seconds,
    toTypeName(seconds) AS secType,
    toInterval(3, 'day') AS days,
    toTypeName(days) AS daysType,
    toInterval(2, 'month') AS months,
    toTypeName(months) AS monthsType;
```

```shell
┌─seconds─┬─secType────────┬─days─┬─daysType────┬─months─┬─monthsType────┐
│       5 │ IntervalSecond │    3 │ IntervalDay │      2 │ IntervalMonth │
└─────────┴────────────────┴──────┴─────────────┴────────┴───────────────┘
```

我们还可以用它给已有的 DateTime 加时间，如下所示：

```sql
WITH toDateTime('2025-12-17 12:32:12') AS currentTime
SELECT
    currentTime,
    currentTime + toInterval(7, 'day') + toInterval(23, 'hour') AS nextWeek;
```

```shell
┌─────────currentTime─┬────────────nextWeek─┐
│ 2025-12-17 12:32:12 │ 2025-12-25 11:32:12 │
└─────────────────────┴─────────────────────
```

## timeSeriesRange

[`timeSeriesRange`](https://clickhouse.com/docs/sql-reference/functions/time-series-functions#timeSeriesRange) 在 25.8 版本中引入，用于生成一段连续的时间戳。它像 `range` 函数，只是面向 DateTime。

它返回一个数组，但我们可以用 `arrayJoin` 函数把数组展开成多行：

```sql
SELECT arrayJoin(
  timeSeriesRange(
    '2025-06-01 00:00:00'::DateTime,
    '2025-06-01 00:01:00'::DateTime,
    10
)) AS ts;
```

```shell
┌──────────────────ts─┐
│ 2025-06-01 00:00:00 │
│ 2025-06-01 00:00:10 │
│ 2025-06-01 00:00:20 │
│ 2025-06-01 00:00:30 │
│ 2025-06-01 00:00:40 │
│ 2025-06-01 00:00:50 │
│ 2025-06-01 00:01:00 │
└─────────────────────┘
```

接着我们可以算出从每个时间点到现在的时长：

```sql
WITH toDateTime('2025-12-17 12:32:12') AS currentTime
SELECT arrayJoin(
  timeSeriesRange(
    '2025-06-01 00:00:00'::DateTime,
    '2025-06-01 00:01:00'::DateTime,
    10
)) AS ts,
  formatReadableTimeDelta(now() - ts) AS timeAgo;
```

```shell
┌──────────────────ts─┬─timeAgo────────────────────────────────────────────────┐
│ 2025-06-01 00:00:00 │ 6 months, 16 days, 14 hours, 10 minutes and 41 seconds │
│ 2025-06-01 00:00:10 │ 6 months, 16 days, 14 hours, 10 minutes and 31 seconds │
│ 2025-06-01 00:00:20 │ 6 months, 16 days, 14 hours, 10 minutes and 21 seconds │
│ 2025-06-01 00:00:30 │ 6 months, 16 days, 14 hours, 10 minutes and 11 seconds │
│ 2025-06-01 00:00:40 │ 6 months, 16 days, 14 hours, 10 minutes and 1 second   │
│ 2025-06-01 00:00:50 │ 6 months, 16 days, 14 hours, 9 minutes and 51 seconds  │
│ 2025-06-01 00:01:00 │ 6 months, 16 days, 14 hours, 9 minutes and 41 seconds  │
└─────────────────────┴────────────────────────────────────────────────────────┘
```

---

## 总结

- **函数发现能力本身就是一项技能**：`system.functions` 的 `introduced_in` 与 `description` 字段让「某个版本加了什么」变成一条 SQL 就能回答的问题，不必翻 changelog。
- **`argAndMax` / `argAndMin` 是本次最值得替换旧写法的函数**：把极值和取到极值那一行的其它列绑定成元组，消除了并列极值下的语义歧义。
- **几何函数要注意坐标系单位**：`perimeterCartesian` 返回平面单位长度，`perimeterSpherical` 返回单位球上的弧度，必须自行乘地球半径才是米/公里——这是最容易算错一步的地方。
- **`sparseGrams` 对搜索索引有实际意义**：相比固定 n-gram，它按哈希边界切分，索引体积与召回质量的取舍更灵活，且已经在 GitHub 的生产实践中验证。
- **金融函数的差别在现金流节奏**：`financialInternalRateOfReturn` 假设等间隔（按年），`financialInternalRateOfReturnExtended` 接受具体日期，两者结果可能差几个百分点（文中例子是 15% vs 17%）。
- 一句话：2025 年的新函数大多不是新概念，而是把过去要用 UDF 或多次查询拼出来的表达收进标准函数表——升级后值得回头重写一遍那些绕远的查询。
