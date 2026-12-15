# ClickHouse 26.8 中的管道式 SQL（Pipelined SQL）

> 原文标题：Pipelined SQL in ClickHouse 26.8
> 原文链接：https://clickhouse.com/blog/pipelined-sql-26.8
> 发布日期：2026-09-16
> 原文作者：Mark Needham

---

## 核心要点

- ClickHouse 26.8 引入 `|>` 运算符，支持把查询写成一串阶段：`FROM` → `WHERE` → `AGGREGATE` → `ORDER BY` → `LIMIT`，从上往下读就是执行顺序。
- 传统 SQL、`FROM` 前置写法（自 22.12 起支持）与管道写法三者结果完全一致，管道只是**语法糖**：执行前会被翻译成标准 SQL。
- 用 `EXPLAIN SYNTAX` 可以看到翻译结果——一串嵌套的 `SELECT`；但 ClickHouse 不会物化中间结果，而是在完整查询上统一优化。
- `EXTEND` 在保留所有已有列的前提下追加计算列，等价于 `SELECT *, round(price / 1000000, 2) AS price_millions`；管道阶段也可以接在聚合之后，上一阶段的别名（如 `district_median`）直接成为下一阶段的列，省掉手写子查询或 CTE。
- 阶段顺序会改变语义：把 `LIMIT 10` 移到第二次聚合之前，第二次聚合就只在那 10 行上算（且因无 `ORDER BY` 而不确定）。
- 管道可用在一切期望 `SELECT` 的位置：子查询、`INSERT ... SELECT` 和视图定义。

## 导读

这是一篇讲语法演进的短文，作者 Mark Needham 用英国房产成交价数据集演示了 ClickHouse 26.8 的新 `|>` 运算符。它回答的问题是：SQL 的书写顺序一直是「先说要什么列」，而人思考的顺序是「先拿数据、再过滤、再聚合」，这个错位能不能消除。答案是可以，而且代价很小——管道会被翻译回标准 SQL 再执行，不会带来额外的物化开销。读完你能拿到三种写法的对照、`EXTEND` 与聚合复用的用法，以及一个很容易踩的顺序陷阱：`LIMIT` 放在管道哪一步，决定了后续聚合看到多少行。

---

SQL 查询并不总是按我们思考的顺序书写。我们可能先挑一张表、过滤它的行、聚合，最后排序结果；但传统 SQL 一上来先描述查询要返回哪些列。

从 ClickHouse 22.12 起，我们就可以把 `FROM` 子句放在 `SELECT` 之前了。ClickHouse 26.8 用一个新的 `|>` 运算符把这种写法又推进一步：管道式 SQL 让我们能把查询写成一串转换。

本文会用[英国房产成交价数据集](https://clickhouse.com/docs/get-started/sample-datasets/uk-price-paid)对比传统写法、`FROM` 前置写法和管道写法，然后用管道构建那些原本需要嵌套子查询或 CTE 才能表达的查询。

<iframe width="768" height="432" src="https://www.youtube.com/embed/KcwVSzE1TtA?si=GbfIob7hMSecDuS-" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

## 一个传统 SQL 查询

先从一个查询开始：找出 2024 年以来房价中位数最高的伦敦行政区。

```sql
SELECT district, count() AS sales, round(median(price)) AS median_price
FROM uk_price_paid
WHERE (town = 'LONDON') AND (date >= '2024-01-01')
GROUP BY district
ORDER BY median_price DESC
LIMIT 10;
```

```shell
┌─district───────────────┬─sales─┬─median_price─┐
│ KENSINGTON AND CHELSEA │  2694 │      1125000 │
│ RICHMOND UPON THAMES   │   708 │       960000 │
│ CITY OF WESTMINSTER    │  3830 │       900000 │
│ CITY OF LONDON         │   367 │       842000 │
│ HARROW                 │     2 │       806750 │
│ HOUNSLOW               │   660 │       780000 │
│ CAMDEN                 │  3200 │       760000 │
│ HAMMERSMITH AND FULHAM │  3312 │       730000 │
│ ISLINGTON              │  3316 │       650000 │
│ WANDSWORTH             │  7155 │       625000 │
└────────────────────────┴───────┴──────────────┘
```

## 把 `FROM` 放到最前面

ClickHouse SQL 有个不太为人知的特性：我们可以把 `FROM` 子句放在 `SELECT` 之前，所以下面这段同样是合法查询。

```sql
FROM uk_price_paid
SELECT district, count() AS sales, round(median(price)) AS median_price
WHERE (town = 'LONDON') AND (date >= '2024-01-01')
GROUP BY district
ORDER BY median_price DESC
LIMIT 10;
```

把数据源放最前面能让查询更容易在脑中成像。我们先确定在操作哪份数据，再依次描述列、过滤、聚合、排序和限制。除了把 `FROM` 挪了位置，这仍然是一个传统 SQL 查询。

## 构建一条管道

ClickHouse 26.8 用管道式 SQL 把这种自顶向下的风格推得更远。`|>` 运算符把一个阶段的结果传给下一个阶段，让转换的序列变得显式：读一张表、过滤它的行、聚合、排序结果，最后应用限制。

下面是同一个查询的管道写法：

```sql
FROM uk_price_paid
|> WHERE (town = 'LONDON') AND (date >= '2024-01-01')
|> AGGREGATE count() AS sales, round(median(price)) AS median_price
   GROUP BY district
|> ORDER BY median_price DESC
|> LIMIT 10;
```

传统写法、`FROM` 前置写法和管道写法返回的结果完全相同。

虽然我们也能逐步简化普通 SQL，但每个 `|>` 都提供了一个显式的检查点——在这一点上，前面的管道本身已是一个完整查询。这让「一次构建并检视一个转换阶段」变得格外方便。

{{< figure src="/images/posts/clickhouse/blog-0748-pipelined-sql-26.8/01-flow.svg" caption="管道式查询的执行路径：`|>` 逐级传递结果，每个箭头处的前缀都是一条合法查询；整条管道在执行前被翻译成嵌套 SELECT，但 ClickHouse 在完整查询上统一优化，不物化中间结果。" >}}

## ClickHouse 如何翻译管道？

管道式查询在执行前会被转换成标准 SQL。
我们可以在查询前面加上 [`EXPLAIN SYNTAX`](https://clickhouse.com/docs/reference/statements/explain#explain-syntax)（我是在写这篇博客时才知道有这东西的！），看看我们的管道被翻译成了什么传统 SQL：

```sql
EXPLAIN SYNTAX
FROM uk_price_paid
|> WHERE (town = 'LONDON') AND (date >= '2024-01-01')
|> AGGREGATE count() AS sales, round(median(price)) AS median_price
   GROUP BY district
|> ORDER BY median_price DESC
|> LIMIT 10
FORMAT LineAsString;
```

```sql
SELECT * FROM (
    SELECT * FROM (
        SELECT district, count() AS sales, round(median(price)) AS median_price
        FROM (
            SELECT * FROM (
                SELECT *
                FROM uk_price_paid
            )
            WHERE and(equals(town, 'LONDON'), greaterOrEquals(date, '2024-01-01'))
        )
        GROUP BY district
    )
    ORDER BY median_price DESC
)
LIMIT 10;
```

虽然转换后的查询里包含好几层嵌套的 `SELECT`，但 ClickHouse 不会物化每一个中间结果——它会在执行前对完整查询做优化。

> 💡 **译注**：这里的「不物化中间结果」正是管道语法敢用的根本原因。`EXPLAIN SYNTAX` 输出的嵌套 `SELECT` 只是语法树的形状，查询规划器会把它们重新展平成一张算子图（读表 → 过滤 → 聚合 → 排序 → limit），谓词下推、`LIMIT` 下推这些优化照常生效。如果每一层 `|>` 都真的先算完再喂给下一层，那管道写法的性能会和手写子查询一样差，这个特性也就只是排版上的好看。反过来也要知道：`EXPLAIN SYNTAX` 看到的是「翻译后的 SQL」，不是执行计划——想知道真正跑什么，得用 `EXPLAIN` 或 `EXPLAIN PIPELINE`。

## 用 EXTEND 添加列

`EXTEND` 添加计算列，同时保留管道中已有的全部列。

```sql
FROM uk_price_paid
|> WHERE town = 'LONDON' AND date >= '2024-01-01'
|> EXTEND round(price / 1000000, 2) AS price_millions
|> SELECT date, district, price, price_millions
|> ORDER BY price DESC
|> LIMIT 3;
```

```shell
┌───────date─┬─district──────┬─────price─┬─price_millions─┐
│ 2024-03-20 │ TOWER HAMLETS │ 164300000 │          164.3 │
│ 2024-03-20 │ TOWER HAMLETS │ 164300000 │          164.3 │
│ 2024-03-20 │ TOWER HAMLETS │ 161890000 │         161.89 │
└────────────┴───────────────┴───────────┴────────────────┘
```

在这个例子里，用 `EXTEND` 等价于 `SELECT *, round(price / 1000000, 2) AS price_millions`。该查询的 `EXPLAIN SYNTAX` 输出如下：

```sql
SELECT * FROM (
      SELECT date, district, price, price_millions
      FROM (
          SELECT *, round(divide(price, 1000000), 2) AS price_millions
          FROM (
              SELECT *
              FROM (
                  SELECT *
                  FROM uk_price_paid
              )
              WHERE and(equals(town, 'LONDON'), greaterOrEquals(date, '2024-01-01'))
          )
      )
      ORDER BY price DESC
  )
  LIMIT 3;
```

## 复用中间结果

你也可以用管道语法扩展一个已有的聚合。例如下面这个查询计算每个行政区的房价中位数，并按郡（county）分组。

```sql
SELECT county, district, median(price) AS district_median
FROM uk_price_paid
WHERE date >= '2024-01-01'
GROUP BY county, district
```

`district_median` 这个别名会成为一列，可以在下一个管道阶段使用。这让我们能再次聚合它，而不必自己写嵌套子查询或 CTE。

于是我们可以扩展这个查询，为每个郡计算这些行政区级中位数的平均值，然后返回数值最高的十个郡：

```sql
SELECT county, district, median(price) AS district_median
FROM uk_price_paid
WHERE date >= '2024-01-01'
GROUP BY county, district
|> AGGREGATE round(avg(district_median)) AS average_district_median
   GROUP BY county
|> ORDER BY average_district_median DESC
|> LIMIT 10;
```

```shell
┌─county─────────────────┬─average_district_median─┐
│ GREATER LONDON         │                  558476 │
│ WINDSOR AND MAIDENHEAD │                  520000 │
│ SURREY                 │                  497455 │
│ WOKINGHAM              │                  478000 │
│ HERTFORDSHIRE          │                  452250 │
│ BUCKINGHAMSHIRE        │                  443870 │
│ ISLES OF SCILLY        │                  430000 │
│ BRIGHTON AND HOVE      │                  405000 │
│ OXFORDSHIRE            │                  400451 │
│ BRACKNELL FOREST       │                  400000 │
└────────────────────────┴─────────────────────────┘
```

## 阶段顺序很重要

需要记住的是，管道各阶段的顺序会影响结果。如果我们把 `LIMIT 10` 移到第二次聚合之前，它就会把中间结果限制成十行行政区中位数。于是郡的平均值只根据这十行计算，而不是全部行政区：

```sql
SELECT county, district, median(price) AS district_median
FROM uk_price_paid
WHERE date >= '2024-01-01'
GROUP BY county, district
|> LIMIT 10
|> AGGREGATE round(avg(district_median)) AS average_district_median
   GROUP BY county
|> ORDER BY average_district_median DESC;
```

```shell
┌─county──────────────────────────────┬─average_district_median─┐
│ BUCKINGHAMSHIRE                     │                  443000 │
│ BRIGHTON AND HOVE                   │                  405000 │
│ BRACKNELL FOREST                    │                  400000 │
│ BATH AND NORTH EAST SOMERSET        │                  390000 │
│ BEDFORD                             │                  330000 │
│ BOURNEMOUTH, CHRISTCHURCH AND POOLE │                  325000 │
│ BRIDGEND                            │                  205000 │
│ BLACKBURN WITH DARWEN               │                  150000 │
│ BLAENAU GWENT                       │                  126250 │
│ BLACKPOOL                           │                  125000 │
└─────────────────────────────────────┴─────────────────────────┘
```

> **Note**
>
> 因为第一个 `LIMIT` 之前没有 `ORDER BY`，被选中的那十行行政区是不确定的，所以具体结果可能会变化。

## 在其他语句中使用管道

管道并不局限于以 `SELECT` 开头的查询，凡是 ClickHouse 期望一个 `SELECT` 查询的地方都能用，包括子查询、`INSERT ... SELECT` 语句和视图。

在下面的例子里，我们把一条管道用作视图背后的查询：

```sql
CREATE VIEW million_pound_london_sales AS
FROM uk_price_paid
|> WHERE town = 'LONDON' AND price >= 1000000
|> SELECT date, price, district, postcode1, postcode2;
```

然后我们可以用传统 SQL 语法查询这个视图：

```sql
SELECT *
FROM million_pound_london_sales
ORDER BY price DESC
LIMIT 3;
```

```shell
┌───────date─┬─────price─┬─district────────────┬─postcode1─┬─postcode2─┐
│ 2017-07-31 │ 594300000 │ CITY OF WESTMINSTER │ W1U       │ 8EW       │
│ 2018-02-08 │ 569200000 │ CITY OF WESTMINSTER │ W1J       │ 7BT       │
│ 2019-11-20 │ 542540820 │ CAMDEN              │ NW5       │ 2HB       │
└────────────┴───────────┴─────────────────────┴───────────┴───────────┘
```

我们也可以把管道用作 `INSERT` 的数据源。例如，假设我们有下面这张表，用来存伦敦的高价房产：

```sql
CREATE TABLE expensive_london_sales
  (
      date Date,
      price UInt32,
      district LowCardinality(String)
  )
  ENGINE = MergeTree
  ORDER BY (district, date);
```

传统的 `INSERT ... SELECT` 查询把要选出的列放在源表之前：

```sql
INSERT INTO expensive_london_sales (date, price, district)
SELECT date, price, district
FROM uk_price_paid
WHERE town = 'LONDON' AND price >= 1000000;
```

用管道语法，我们可以按处理顺序写同样的操作：选择目标、读取源、过滤行、选出要插入的列：

```sql
INSERT INTO expensive_london_sales (date, price, district)
FROM uk_price_paid
|> WHERE town = 'LONDON' AND price >= 1000000
|> SELECT date, price, district;
```

## 结语

管道式 SQL 给了我们另一种表达 ClickHouse 查询的方式。它不会取代传统 SQL，但把查询写成一串转换，可以让多阶段的查询更易构建、更易理解。

欢迎告诉我们你怎么看它，以及你有没有用它简化过自己的查询。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟就能在 ClickHouse Cloud 上开始，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-2049-get-started-today-sign-up&utm_blogctaid=2049)

---

## 总结

- **管道是语法层的改写，不是执行层的魔法。**`EXPLAIN SYNTAX` 显示它被翻译成嵌套 `SELECT`，但优化器会在完整算子上工作、不物化中间结果，所以性能不会因为「多包了几层」而下降。
- **每个 `|>` 都是一个可独立运行的检查点。**这是它与普通 SQL 混写最大的实用差别：调一条长查询时，可以先跑前两段看中间结果，再接着写后面的阶段，不必反复拆子查询。
- **`EXTEND` 与「聚合后接着聚合」是省掉 CTE 的两把钥匙。**`EXTEND` 等价于 `SELECT *, <表达式> AS 别名`，保留全部已有列；在既有聚合后直接接 `|> AGGREGATE ...`，上一阶段的别名就是下一阶段的输入列。
- **顺序即语义。**同一个 `LIMIT 10` 放在第二次聚合之前还是之后，得到的是两种完全不同的结果；而且前面没有 `ORDER BY` 时，被截断的那 N 行本身是不确定的，结果不可复现。
- **可用范围比想象中宽。**凡是 ClickHouse 期望 `SELECT` 的地方——子查询、`INSERT ... SELECT`、视图定义——都能换成管道，`INSERT` 甚至可以按「选目标 → 读源 → 过滤 → 选列」的处理顺序来写。
- 一句话概括：如果你觉得复杂查询的书写顺序和思考顺序对不上，`|>` 值得一试；但别指望它带来性能收益，它换的是可读性与可调试性。
