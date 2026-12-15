# 用 ClickHouse 生成随机数据

> 原文标题：Generating Random Data in ClickHouse
> 原文链接：https://clickhouse.com/blog/generating-random-test-distribution-data-for-clickhouse
> 发布日期：2022-12-29
> 原文作者：Denys Golotiuk

---

## 核心要点

- ClickHouse **22.10** 起提供一整套按概率分布生成随机数的函数，`randCanonical()`、`randUniform()` 之外还有 `randNormal()`、`randBinomial()`、`randPoisson()`、`randExponential()`、`randLogNormal()`、`randChiSquared()`、`randStudentT()`、`randFisherF()`、`randNegativeBinomial()`、`randBernoulli()`。
- 均匀分布的 `randUniform(5,10)` 返回 `5...9.9(9)` 的浮点数；取整数要用 `floor()` 而不是 `round()`，否则区间两端的 5 和 10 出现频率会低于中间值。
- 真实数据几乎不可能是均匀的：它会集中在某些值附近、分布在特定区间、并且**在时间上有峰**。用 `randNormal()` 模拟「午间高峰」、`randPoisson()` 模拟时间间隔，才能测出真实负载下的表现。
- 把随机生成函数塞进 `INSERT INTO ... SELECT`，一条语句就能造出百万级带真实分布的表，例如 `INSERT INTO purchases SELECT now() - randUniform(1, 1000000.), number, 15 + round(randExponential(1 / 10), 2) FROM numbers(1000000)`。
- 用 `geohash` 之外的思路得不到的「多峰分布」可以用 `number % 3` 分组把同一份分布重复三次得到；`randBernoulli(0.9)` 用一行就能造出 90% 成功 / 10% 失败的状态列。
- 最终示例是一次性灌入 **1000 万条**点击事件，30 天窗口、午间为正态峰值、状态按 90% 成功率分布，插入耗时 3.7 秒。

## 导读

造测试数据难的地方在于：真实世界的数据从来不是随机的，而 `generateRandom()` 造出来的数据恰恰太随机，测不出系统在真实分布下的表现。这篇文章从 22.10 版本新增的分布函数讲起，先逐个演示均匀分布、正态分布以及十几种概率分布各自的用途和一条可复制粘贴的 SQL，再用它们组合出一张 `purchases` 销售表、一张按小时有峰值的 `events` 表、一张随时段起伏的 `metrics` 指标表，最后合成一份 30 天、1000 万条的点击流数据集。读完你能直接拿走这些 SQL，把「用无关数据测系统」换成「用接近真实的数据测系统」。

---

## 引言

生成测试数据并不容易，因为真实世界的数据从来不是随机的。[`generateRandom()`](https://clickhouse.com/docs/en/sql-reference/table-functions/generate/) 函数是把表快速填满的好手段，但用带有真实世界特性的数据来生成，才能让系统在更接近现实的场景下被测试。真实数据有其独特性质——它被某个范围限制、会向特定值聚集、并且在时间上从来不是均匀分布的。从 22.10 起，ClickHouse 新增了一批能力很强的函数，可以高度灵活地生成随机数据。我们来看看其中一些，并实际生成一些有用的测试数据！

本文所有示例都可以在 [play.clickhouse.com](https://sql.clickhouse.com) 环境中复现。另外，本文所有示例都是在 [ClickHouse Cloud](https://clickhouse.com/cloud) 的开发者实例上创建的——你可以在那里几分钟内免费试用起一个集群，基础设施交给我们，你只管开始查询！

概率分布的知识虽然有用，但并不是理解本文所必需的。大多数示例只要简单复制粘贴就能复用。我们会先逐个介绍随机函数，每个配一个简单示例，然后再把它们组合起来生成一份真正有用的数据集。

## 均匀随机分布

某些场景下数据可以是均匀分布的，也就是数据点之间的间隔是常数。这类函数在 ClickHouse 里已经存在一段时间了，对于分布可预测的列依然有用。

### 0…1 区间的标准随机数

ClickHouse 有一个所有数据库和编程语言都有的标准随机函数。这个函数返回从 0（含）到 1（不含）之间均匀分布的伪随机值：

```sql
SELECT randCanonical()
```

### X…Y 区间的随机数

要在给定区间内生成随机数（含下界、不含上界），可以用 [`randUniform`](https://clickhouse.com/docs/en/sql-reference/functions/random-functions/#randuniform)：

```sql
SELECT randUniform(5,10)
```

这个函数生成 `5...9.9(9)` 区间内的随机浮点数。`randUniform()` 使用均匀分布，意思是（在多次调用时）我们会在整个区间内看到数量相同的随机值。换句话说——它给出的是给定区间内真正随机的数字。

### 随机整数

要生成随机整数，我们可以用 [`floor()`](https://clickhouse.com/docs/en/sql-reference/functions/rounding-functions/#floorx-n) 函数取整：

```sql
SELECT floor(randUniform(5, 10)) AS r
```

这会输出 `5...9` 区间内的随机整数。

> **Note**
> 由于均匀分布的性质，这里不能用 `round()`，否则 6 到 9（区间内部的值）出现的频率会高于 5 和 10（区间边缘的值）。

## 非均匀随机分布

ClickHouse 的 22.10 版本带来了能生成非均匀（且连续）分布的随机函数。非均匀分布意味着多次调用这类函数时，某些随机数会比另一些出现得更频繁。生成的分布形态由具体函数决定。关于非均匀分布及其常见应用，可以另外查阅资料。

最流行的分布是正态分布，由 `randNormal()` 函数实现：

```sql
SELECT randNormal(100, 5)
```

这个函数第一个参数是均值，第二个是[方差](https://en.wikipedia.org/wiki/Variance)，输出围绕均值（上例中为 100）的浮点数。我们来看看这些生成的数字是如何分布的：

```sql
SELECT
    floor(randNormal(100, 5)) AS k,
    count(*) AS c,
    bar(c, 0, 50000, 100)
FROM numbers(100000) GROUP BY k ORDER BY k ASC
```

```text
45 rows in set. Elapsed: 0.005 sec. Processed 130.82 thousand rows, 1.05 MB (24.44 million rows/s., 195.53 MB/s.)
```

![正态分布](https://clickhouse.com/uploads/small_normal_2046d3daa2.png)

这里我们用 `randNormal()` 生成 10 万个随机数，取整后统计每个数字出现的次数。可以看到，大多数时候函数生成的随机数更接近给定均值（这正是正态分布的工作方式）。

当我们把许多独立变量相加时，就会出现正态分布，例如系统中各类错误的汇总数量。其他可用的非均匀随机分布有：

### randBinomial()

[`randBinomial()`](https://clickhouse.com/docs/en/sql-reference/functions/random-functions/#randbinomial)：常用于建模一串是/否问题中成功次数的概率，比如抛硬币时正面朝上的总次数。可视化后与正态分布相似。

![randBinomial 分布](https://clickhouse.com/uploads/rand_Binomial_4a86fd1c30.png)

```sql
SELECT
    floor(randBinomial(100, 0.85)) AS k,
    bar(count(*), 0, 50000, 100) AS b1
FROM numbers(100000)
GROUP BY k
ORDER BY k ASC
```

### randNegativeBinomial()

[`randNegativeBinomial()`](https://clickhouse.com/docs/en/sql-reference/functions/random-functions/#randnegativebinomial)：概念上类似二项分布，但用于建模达成某个二元事件所需的尝试次数，例如在一串抛硬币中得到指定次数反面需要抛多少次。

![randNegativeBinomial 分布](https://clickhouse.com/uploads/small_rand_Negative_Binomial_73529c9882.png)

```sql
SELECT floor(randNegativeBinomial(100, 0.85)) AS k,
    bar(count(*), 0, 50000, 100) AS b1
FROM numbers(100000)
GROUP BY k
ORDER BY k ASC
```

### randLogNormal()

[`randLogNormal()`](https://clickhouse.com/docs/en/sql-reference/functions/random-functions/#randlognormal)：右偏的连续分布，通常用于建模自然现象，如故障率、对局时长（例如国际象棋）和收入分布。

![randLogNormal 分布](https://clickhouse.com/uploads/rand_Log_Normal_b9a0693593.png)

```sql
SELECT
    floor(randLogNormal(1 / 100, 0.75)) AS k,
    bar(count(*), 0, 50000, 10) AS b1
FROM numbers(100000)
GROUP BY k
ORDER BY k ASC
```

### randExponential()

[`randExponential()`](https://clickhouse.com/docs/en/sql-reference/functions/random-functions/#randexponential)：适合建模通话时长或客户的销售总额。

![randExponential 分布](https://clickhouse.com/uploads/rand_Exponential_920e39b434.png)

```sql
SELECT
    floor(randExponential(1 / 2)) AS k,
    bar(count(*), 0, 50000, 10) AS b1
FROM numbers(100000)
GROUP BY k
ORDER BY k ASC
```

### randChiSquared()

[`randChiSquared()`](https://clickhouse.com/docs/en/sql-reference/functions/random-functions/#randchisquared)：主要用于统计假设检验——特别是判断数据集是否符合某种分布。

![randChiSquared 分布](https://clickhouse.com/uploads/small_random_Chi_Squared_2ca6519a65.png)

```sql
SELECT
    floor(randChiSquared(10)) AS k,
    bar(count(*), 0, 10000, 10) AS b1
FROM numbers(100000)
GROUP BY k
ORDER BY k ASC
```

### randStudentT()

[`randStudentT()`](https://clickhouse.com/docs/en/sql-reference/functions/random-functions/#randstudentt)：与正态分布相似，但「尾巴」更长。

![randStudentT 分布](https://clickhouse.com/uploads/small_rand_Student_T_8c8a50b396.png)

```sql
SELECT
    floor(randStudentT(4.5)) AS k,
    bar(count(*), 0, 10000, 10) AS b1
FROM numbers(100000)
GROUP BY k
ORDER BY k ASC
```

### randFisherF()

[`randFisherF()`](https://clickhouse.com/docs/en/sql-reference/functions/random-functions/#randfisherf)：主要用于统计检验，判断两个总体的变异在分布意义上是否相同。

![randFisherF 分布](https://clickhouse.com/uploads/rand_Fisher_F_263e81b4c0.png)

```sql
SELECT
    floor(randFisherF(3, 20)) AS k,
    bar(count(*), 0, 10000, 10) AS b1
FROM numbers(100000)
GROUP BY k
ORDER BY k ASC
```

### randPoisson()

[`randPoisson()`](https://clickhouse.com/docs/en/sql-reference/functions/random-functions/#randpoisson)：可用于建模一段时间内某类事件的发生次数（比如一场足球赛的进球数），或事件之间的间隔，例如日志消息。

![randPoisson 分布](https://clickhouse.com/uploads/rand_Poisson_194e80bf50.png)

```sql
SELECT
    floor(randPoisson(10)) AS k,
    bar(count(*), 0, 15000, 10) AS b1
FROM numbers(100000)
GROUP BY k
ORDER BY k ASC
```

### randBernoulli()

[`randBernoulli()`](https://clickhouse.com/docs/en/sql-reference/functions/random-functions/#randbernoulli)：二元分布，适合建模某个具体操作的成功与失败。

```sql
SELECT
    floor(randBernoulli(0.75)) AS k,
    count(*) as c
FROM numbers(100000)
GROUP BY k
ORDER BY k ASC
```

`randBernoulli(0.75)` 的示例输出如下：

```text
┌─k─┬─────c─┐
│ 0 │ 24821 │
│ 1 │ 75179 │
└───┴───────┘
```

### 生成随机数据

我们可以按需求选用任意一种随机生成器，把测试数据填进表里。下面往一张表示商品销售的 `purchases` 表里灌数据：

```sql
CREATE TABLE purchases
(
    `dt` DateTime,
    `customer_id` UInt32,
    `total_spent` Float32
)
ENGINE = MergeTree
ORDER BY dt
```

我们用 [`randExponential()`](https://clickhouse.com/docs/en/sql-reference/functions/random-functions/#randexponential) 为 `total_spent` 列生成数据，以模拟客户消费额的分布：

```sql
INSERT INTO purchases SELECT
    now() - randUniform(1, 1000000.),
    number,
    15 + round(randExponential(1 / 10), 2)
FROM numbers(1000000)
```

客户 ID 用了流水号，时间用了均匀随机偏移来把数据摊开。可以看到 `total_spent` 的值按指数规律分布，向 15 这个值靠拢（假设 `$15.00` 是可能的最低消费额）：

```sql
SELECT
    floor(total_spent) AS s,
    count(*) AS n,
    bar(n, 0, 350000, 50)
FROM random.purchases
GROUP BY s
ORDER BY s ASC
```

![purchases 表的消费额分布](https://clickhouse.com/uploads/small_pruchases_distribution_3ba051d183.png)

注意我们是如何用[指数分布](https://en.wikipedia.org/wiki/Exponential_distribution)得到消费总额的逐步下降形态的。我们也可以换成[正态分布](https://en.wikipedia.org/wiki/Normal_distribution)（使用 [`randNormal()`](https://clickhouse.com/docs/en/sql-reference/functions/random-functions/#randnormal) 函数）或任何其他分布，得到不同的峰值和形态。

### 生成按时间分布的数据

前面的例子我们是用随机分布来建模数值，其实时间同样可以建模。假设我们按下面的表收集客户端事件：

```sql
CREATE TABLE events
(
    `dt` DateTime,
    `event` String
)
ENGINE = MergeTree
ORDER BY dt
```

现实中，一天中某些小时发生的事件会更多。[泊松分布](https://clickhouse.com/docs/en/sql-reference/functions/random-functions/#randpoisson)是建模时间上一串独立事件的好办法。要模拟时间的分布，我们只需把生成的随机值加到时间列上：

```sql
INSERT INTO events SELECT
    toDateTime('2022-12-12 12:00:00') - (((12 + randPoisson(12)) * 60) * 60),
    'click'
FROM numbers(100000)

0 rows in set. Elapsed: 0.014 sec. Processed 100.00 thousand rows, 800.00 KB (7.29 million rows/s., 58.34 MB/s.)
```

这里我们插入了 10 万个点击事件，分布在约 24 小时的区间内，中午（示例中的 12:00）是事件高峰：

```sql
SELECT
    toStartOfHour(dt) AS hour,
    count(*) AS c,
    bar(c, 0, 15000, 50)
FROM random.events
GROUP BY hour
ORDER BY hour ASC
```

```text
750 rows in set. Elapsed: 0.095 sec. Processed 20.10 million rows, 80.40 MB (211.36 million rows/s., 845.44 MB/s.)
```

在这个例子里，我们不是在生成数值，而是用随机函数把新记录插到计算出来的时间点上：

![events 表按小时的分布](https://clickhouse.com/uploads/events_distribution_cf139b3541.png)

### 生成与时间相关的值

在上一个例子的基础上，我们可以用分布生成依赖时间的数值。比如想模拟 CPU 利用率、内存占用这类硬件指标采集，写进下面这张表：

```sql
CREATE TABLE metrics
(
    `name` String,
    `dt` DateTime,
    `val` Float32
)
ENGINE = MergeTree
ORDER BY (name, dt)
```

在真实场景中，我们肯定会有 CPU 满载的高峰时段，也会有负载较低的时段。为了建模这一点，我们可以用所需分布的随机函数同时计算指标值和对应的时间点：

```sql
INSERT INTO metrics SELECT
    'cpu',
    t + ((60 * 60) * randCanonical()) AS t,
    round(v * (0.95 + (randCanonical() / 20)), 2) AS v
FROM
(
    SELECT
        toDateTime('2022-12-12 12:00:00') - INTERVAL k HOUR
 AS t,
        round((100 * c) / m, 2) AS v
    FROM
    (
        SELECT
            k,
            c,
            max(c) OVER () AS m
        FROM
        (
            SELECT
                floor(randBinomial(24, 0.5) - 12) AS k,
                count(*) AS c
            FROM numbers(1000)
            GROUP BY k
            ORDER BY k ASC
        )
    )
) AS a
INNER JOIN numbers(1000000) AS b ON 1 = 1
```

```text
0 rows in set. Elapsed: 3.952 sec. Processed 1.05 million rows, 8.38 MB (265.09 thousand rows/s., 2.12 MB/s.)
```

这里我们先用[二项分布](https://clickhouse.com/docs/en/sql-reference/functions/random-functions/#randbinomial)生成 1000 个随机值，得到每个生成值及其出现次数。然后用[窗口最大值函数](https://clickhouse.com/docs/en/sql-reference/window-functions/)算出这些值的最大值，作为一列附加到每行结果上。最后在外层查询里，用「该次数除以最大值」生成指标值，得到一个 `0...100` 区间的随机数，对应可能的 CPU 负载。我们还用 [`randCanonical()`](https://clickhouse.com/docs/en/sql-reference/functions/random-functions/#randcanonical) 给 `time` 和 `val` 加了噪声，并用 `numbers` 做连接来生成 100 万条指标事件。我们来看看这些值是如何分布的：

```sql
SELECT
    toStartOfHour(dt) AS h,
    round(avg(val), 2) AS v,
    bar(v, 0, 100)
FROM random.metrics
GROUP BY h
ORDER BY h ASC
```

![metrics 表按小时的均值分布](https://clickhouse.com/uploads/metrics_distribution_16f0422a3e.png)

### 生成多峰分布

前面所有例子生成的都是只有一个峰值（最优值）的数据。[多峰分布](https://en.wikipedia.org/wiki/Multimodal_distribution)包含多个峰，适合模拟真实世界的事件，例如销售的多个季节性高峰。我们可以把生成的值按某个流水号分组，从而把生成的分布重复若干次：

```sql
SELECT
    floor(randBinomial(24, 0.75)) AS k,
    count(*) AS c,
    number % 3 AS ord,
    bar(c, 0, 10000)
FROM numbers(100000)
GROUP BY
    k,
    ord
ORDER BY
    ord ASC,
    k ASC
```

这会把我们的二项分布数据重复三次：

![多峰分布](https://clickhouse.com/uploads/small_multi_modal_257f1e6b8f.png)

这是一个聚合查询的例子。后面在「生成一份真实数据集」一节里，我们会再次用到这个思路，把多峰分布的数据真正插入表中。

### 模拟二元状态

[`randBernoulli()`](https://clickhouse.com/docs/en/sql-reference/functions/random-functions/#randbernoulli) 函数按给定概率返回 `0` 或 `1`。例如想以 90% 的概率得到 `1`，可以这样写：

```sql
SELECT randBernoulli(0.9)
```

这在为失败/成功这类二元状态生成数据时很有用：

```sql
SELECT
    If(randBernoulli(0.95), 'success', 'failure') AS status,
    count(*) AS c
FROM numbers(1000)
GROUP BY status
```

```text
┌─status──┬───c─┐
│ failure │  49 │
│ success │ 951 │
└─────────┴─────┘

2 rows in set. Elapsed: 0.004 sec. Processed 1.00 thousand rows, 8.00 KB (231.05 thousand rows/s., 1.85 MB/s.)
```

这里生成了 95% 的 `success` 状态和仅 5% 的 `failure`。

### 为 Enum 生成随机值

我们可以把数组和随机函数组合起来，从某个子集中取值，用它来填充 ENUM 列：

```sql
SELECT
    ['200', '404', '502', '403'][toInt32(randBinomial(4, 0.1)) + 1] AS http_code,
    count(*) AS c
FROM numbers(1000)
GROUP BY http_code
```

```text
┌─http_code─┬───c─┐
│ 403       │   5 │
│ 502       │  43 │
│ 200       │ 644 │
│ 404       │ 308 │
└───────────┴─────┘

4 rows in set. Elapsed: 0.004 sec. Processed 1.00 thousand rows, 8.00 KB (224.14 thousand rows/s., 1.79 MB/s.)
```

这里我们用二项分布来得到 4 种可能 HTTP 响应码各自的请求数。通常我们会期望 200 比错误多，所以按这样的形态建模。

### 生成随机字符串

ClickHouse 也支持用 [`randomString()`](https://clickhouse.com/docs/en/sql-reference/functions/random-functions/#randomstring)、[`randomStringUTF8()`](https://clickhouse.com/docs/en/sql-reference/functions/random-functions/#randomstring) 和 [`randomPrintableASCII()`](https://clickhouse.com/docs/en/sql-reference/functions/random-functions/#randomstring) 生成随机字符串。这些函数都接受字符串长度作为参数。要造一份带随机字符串的数据集，我们可以把字符串生成和随机函数组合起来，得到任意长度的字符串。下面我们用这个办法生成 10 个可读字符、长度在 5 到 25 之间的随机字符串：

```sql
SELECT
    randomPrintableASCII(randUniform(5, 25)) AS s,
    length(s) AS length
FROM numbers(10)
```

```text
┌─s────────────────────┬─length─┐
│ (+x3e#Xc>VB~kTAtR|!  │     19 │
│ "ZRKa_               │      6 │
│ /$q4I/^_-)m;tSQ&yGq5 │     20 │
│ 2^5$2}6(H>dr         │     12 │
│ Gt.GO                │      5 │
│ 0WR4_6V1"N^/."DtB!   │     18 │
│ ^0[!uE               │      6 │
│ A&Ks|MZ+P^P^rd\      │     15 │
│ '-K}|@y$jw0z?@?m?S   │     18 │
│ eF(^"O&'^'           │     10 │
└──────────────────────┴────────┘
10 rows in set. Elapsed: 0.001 sec.
```

### 生成含噪声的数据

现实世界中，数据总会包含错误。在 ClickHouse 里可以用 [fuzzBits()](https://clickhouse.com/docs/en/sql-reference/functions/random-functions/#fuzzbits) 函数来模拟。这个函数按指定概率随机翻转比特位，从用户给定的合法值出发生成带错误的数据。假设我们要给某个字符串字段的值加上错误，下面的语句会基于初始值随机生成错误：

```sql
SELECT fuzzBits('Good string', 0.01)
FROM numbers(10)
```

```text
┌─fuzzBits('Good string', 0.01)─┐
│ Good�string                    │
│ g/od string                   │
│ Goe string                    │
│ Good strhfg                   │
│ Good0string                   │
│ Good0spring                   │
│ Good string                   │
│ �ood string                    │
│ Good string                   │
│ Good string                   │
└───────────────────────────────┘

10 rows in set. Elapsed: 0.001 sec.
```

务必调好这个概率，因为生成的错误数量取决于你传给函数的值的长度。用更低的值可以得到更少的错误：

```sql
SELECT
    IF(fuzzBits('Good string', 0.001) = 'Good string', 1, 0) AS has_errors,
    count(*)
FROM numbers(1000)
GROUP BY has_errors
```

```text
┌─has_errors─┬─count()─┐
│          0 │     295 │
│          1 │     705 │
└────────────┴─────────┘

2 rows in set. Elapsed: 0.004 sec. Processed 1.00 thousand rows, 8.00 KB (276.99 thousand rows/s., 2.22 MB/s.)
```

这里我们用了 0.001 的概率，得到约 25% 带错误的值：

## 生成一份真实数据集

最后来收个尾：我们模拟 30 天的点击流，一天之内的分布接近真实情况、中午为峰值。这里用正态分布。每个事件还会有两种可能状态之一：`success` 或 `fail`，用 Bernoulli 函数分布。表结构如下：

```sql
CREATE TABLE click_events
(
    `dt` DateTime,
    `event` String,
    `status` Enum8('success' = 1, 'fail' = 2)
)
ENGINE = MergeTree
ORDER BY dt
```

往这张表里灌 1000 万条事件：

```sql
INSERT INTO click_events SELECT
    (parseDateTimeBestEffortOrNull('12:00') - toIntervalHour(randNormal(0, 3))) - toIntervalDay(number % 30),
    'Click',
    ['fail', 'success'][randBernoulli(0.9) + 1]
FROM numbers(10000000)
```

```text
0 rows in set. Elapsed: 3.726 sec. Processed 10.01 million rows, 80.06 MB (2.69 million rows/s., 21.49 MB/s.)
```

我们用 `randBernoulli()` 设了 90% 的成功概率，所以 `status` 列十次里有九次是 `success`。用 `randNormal()` 生成了事件的时间分布。用下面的查询把数据可视化出来：

```sql
SELECT
    dt,
    count(*) AS c,
    bar(c, 0, 100000)
FROM random.click_events
GROUP BY dt
ORDER BY dt ASC
```

```text
722 rows in set. Elapsed: 0.045 sec. Processed 10.00 million rows, 40.00 MB (224.41 million rows/s., 897.64 MB/s.)
```

输出结果如下：

![click_events 表 30 天内按小时的分布](https://clickhouse.com/uploads/large_click_events_distribution_f070075669.png)

## 小结

利用 22.10 起可用的强大随机函数，我们演示了如何生成接近真实情况的数据。这份数据可以用来在接近真实世界的场景下测试你的方案，而不是拿一堆毫无意义的生成数据去测。

> 💡 **译注**：为什么值得花力气去「造得像真的」？因为引擎的性能和正确性都依赖数据分布：均匀随机数据的基数、重复度、局部性都远好于真实数据，压缩率会虚高，`GROUP BY` 和 `JOIN` 的哈希表会偏小，索引的选择性也对不上。用真实分布造数据，才能在上线前看到「压缩后体积、内存峰值、慢查询形态」这些真正会出问题的指标。这也是 `numbers()` 配合分布函数比 `generateRandom()` 更有价值的原因。

---

## 总结

- **先想清楚要模拟哪种分布**：数值型（消费额、时长）用 `randExponential()` / `randLogNormal()`，二值状态用 `randBernoulli()`，计数或时间间隔用 `randPoisson()`，多变量叠加的总和用 `randNormal()`。
- **取整数用 `floor()` 不用 `round()`**：`round()` 会让区间两端的值出现频率偏低，造的分布就不均匀了。
- **时间维度不要漏**：真实流量有峰谷，直接用均匀随机时间会低估峰值压力。把分布函数的输出作为时间偏移量（`now() - randUniform(...)`、`base - INTERVAL k HOUR`）就能造出有峰值的时序。
- **多峰就分组重复**：`number % N` 分组可以把同一份分布复制 N 份，模拟多个季节性高峰；再做聚合即可直接插表。
- **概率要按取值长度调**：`fuzzBits()` 的错误率与输入长度相关，0.001 在 11 字符的字符串上就已经产生约 25% 的错误，不要凭直觉设。
- **一条语句造百万行，但注意版本边界**：所有示例都是 `INSERT INTO ... SELECT ... FROM numbers(N)`，不需要外部脚本，本文最终示例 3.7 秒写入 1000 万条带真实分布的点击事件；这些分布函数从 **22.10** 起才可用，更早版本只能用 `rand()` / `randCanonical()` / `randUniform()` / `generateRandom()`。
