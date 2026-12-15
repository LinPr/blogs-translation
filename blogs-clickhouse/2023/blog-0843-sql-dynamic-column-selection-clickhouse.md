# 用 ClickHouse 做 SQL 动态列选择

> 原文标题：SQL Dynamic Column Selection with ClickHouse
> 原文链接：https://clickhouse.com/blog/sql-dynamic-column-selection-clickhouse
> 发布日期：2023-11-28

---

## 核心要点

- ClickHouse 支持用 `COLUMNS('regex')` 按正则动态选取列，不需要把列名一个个敲出来，列越多收益越大。
- `APPLY(fn)` 把函数应用到选中的每一列上，`APPLY` 还可以链式叠加，也可以用 lambda 做带参数的调用，例如 `APPLY(col -> round(col, 2))`。
- `REPLACE(expr AS col, ...)` 只替换指定列的表达式，其余列原样保留；`EXCEPT(col)` 则把某列从选区里剔除。
- 这三个子句可以自由组合：`COLUMNS(...) EXCEPT(...) REPLACE(...) APPLY(...) APPLY(...)`，一条查询里完成「选列 → 剔列 → 改列 → 聚合 → 取整」。
- 示例用 2023 年 1 月的 NYC 黄色出租车 Parquet 数据（约 19 列），`COLUMNS('.*_amount|fee|tax')` 一次命中 6 个金额相关列。

## 导读

当一张表有几十上百列时，写聚合查询最烦的不是聚合逻辑，而是把列名一个个敲出来。这篇文章演示 ClickHouse 的动态列选择语法：`COLUMNS` 用正则选列，`APPLY` 对每列套函数，`REPLACE` 改单列，`EXCEPT` 剔列。四者可以串起来用，原文用 NYC 出租车数据集逐条给出了查询与真实输出。读完你会知道怎么把一大段重复的 SQL 收成几行。

---

处理列数很多的表时，我们常常只想对其中一部分列做聚合。

把要操作的列全部手写出来相当繁琐，所以当我发现 ClickHouse 支持动态列选择时非常高兴。

（视频：https://www.youtube.com/watch?v=moabRqqHNo4）

## 导入 NYC 出租车数据集

我们用 NYC 出租车数据集，具体是 2023 年 1 月的黄色出租车数据。先下载当月的 Parquet 文件，然后启动一个 ClickHouse Local 实例把数据摄进去：

```sql
./clickhouse local -m
```

```sql
CREATE TABLE trips ENGINE MergeTree
ORDER BY (tpep_pickup_datetime) AS
from file('yellow tripdata Jan 2023.parquet', Parquet)
select *
SETTINGS schema_inference_make_columns_nullable = 0;
```

我们可以跑下面这条查询看看表结构：

```sql
DESCRIBE TABLE trips
SETTINGS describe_compact_output = 1;
```

```text
┌─name──────────────────┬─type──────────┐
│ VendorID              │ Int64         │
│ tpep_pickup_datetime  │ DateTime64(6) │
│ tpep_dropoff_datetime │ DateTime64(6) │
│ passenger_count       │ Float64       │
│ trip_distance         │ Float64       │
│ RatecodeID            │ Float64       │
│ store_and_fwd_flag    │ String        │
│ PULocationID          │ Int64         │
│ DOLocationID          │ Int64         │
│ payment_type          │ Int64         │
│ fare_amount           │ Float64       │
│ extra                 │ Float64       │
│ mta_tax               │ Float64       │
│ tip_amount            │ Float64       │
│ tolls_amount          │ Float64       │
│ improvement_surcharge │ Float64       │
│ total_amount          │ Float64       │
│ congestion_surcharge  │ Float64       │
│ airport_fee           │ Float64       │
└───────────────────────┴───────────────┘
```

## 动态选列

现在假设我们只想处理列名里带 `_amount` 的那些列。与其一列列手打，不如用 `COLUMNS` 子句按正则返回匹配的列。返回金额类列前 10 行的查询如下：

```sql
FROM trips
SELECT COLUMNS('.*_amount')
LIMIT 10;
```

```text
┌─fare_amount─┬─tip_amount─┬─tolls_amount─┬─total_amount─┐
│           0 │          0 │            0 │            0 │
│         120 │          0 │            0 │        120.3 │
│          45 │       9.06 │            0 │        54.36 │
│          75 │      15.06 │            0 │        90.36 │
│          55 │      14.45 │            0 │        72.25 │
│         4.5 │          0 │            0 │         6.55 │
│          10 │          0 │            0 │         10.8 │
│         115 │          5 │            0 │        120.3 │
│          78 │      15.76 │            0 │        94.56 │
│        19.5 │          0 │            0 │        21.55 │
└─────────────┴────────────┴──────────────┴──────────────┘
```

再假设我们还想返回列名里带 `fee` 或 `tax` 的列。把正则扩充一下即可：

```sql
FROM trips
SELECT
  COLUMNS('.*_amount|fee|tax')
ORDER BY rand()
LIMIT 3
FORMAT Vertical;
```

```text
Row 1:
──────
fare_amount:  9.3
mta_tax:      0.5
tip_amount:   0
tolls_amount: 0
total_amount: 13.3
airport_fee:  0

Row 2:
──────
fare_amount:  10
mta_tax:      0.5
tip_amount:   2
tolls_amount: 0
total_amount: 16
airport_fee:  0

Row 3:
──────
fare_amount:  18.4
mta_tax:      0.5
tip_amount:   1
tolls_amount: 0
total_amount: 23.4
airport_fee:  0
```

## 对所有列套用函数

我们也可以用 `APPLY` 把函数应用到每一列上。比如想求这些列各自的最大值，可以跑：

```sql
FROM trips
SELECT
  COLUMNS('.*_amount|fee|tax')
  APPLY(max)
FORMAT Vertical;
```

```text
Row 1:
──────
max(fare_amount):  1160.1
max(mta_tax):      53.16
max(tip_amount):   380.8
max(tolls_amount): 196.99
max(total_amount): 1169.4
max(airport_fee):  1.25
```

或者我们想看平均值：

```sql
FROM trips
SELECT
  COLUMNS('.*_amount|fee|tax')
  APPLY(avg)
FORMAT Vertical;
```

```text
Row 1:
──────
avg(fare_amount):  18.36706861234277
avg(mta_tax):      0.48828997712900174
avg(tip_amount):   3.3679406710521764
avg(tolls_amount): 0.5184906575852216
avg(total_amount): 27.020383107155837
avg(airport_fee):  0.10489592293640923
```

这些值小数位太多，好在我们可以把函数串起来解决。这里先应用 `avg`，再应用 `round`：

```sql
FROM trips
SELECT
  COLUMNS('.*_amount|fee|tax')
  APPLY(avg)
  APPLY(round)
FORMAT Vertical;
```

```text
Row 1:
──────
round(avg(fare_amount)):  18
round(avg(mta_tax)):      0
round(avg(tip_amount)):   3
round(avg(tolls_amount)): 1
round(avg(total_amount)): 27
round(avg(airport_fee)):  0
```

但这样是把平均值取整到整数。如果我们想保留比如 2 位小数，也可以做到。除了接受函数名，`APPLY` 还接受 lambda，这让我们可以灵活地让 `round` 把平均值保留 2 位小数：

```sql
FROM trips
SELECT
  COLUMNS('.*_amount|fee|tax')
  APPLY(avg)
  APPLY(col -> round(col, 2))
FORMAT Vertical;
```

```text
Row 1:
──────
round(avg(fare_amount), 2):  18.37
round(avg(mta_tax), 2):      0.49
round(avg(tip_amount), 2):   3.37
round(avg(tolls_amount), 2): 0.52
round(avg(total_amount), 2): 27.02
round(avg(airport_fee), 2):  0.1
```

> 💡 **译注**：`APPLY` 两种形式的分工值得留意——`APPLY(round)` 直接按名字调用，函数接收的入参就是该列本身，所以 `round` 用默认精度取整；而 `APPLY(col -> round(col, 2))` 里 lambda 的形参同样代表列，你因此能额外传第二个参数。后者是拿到 `round(x, N)`、`quantile(0.95)(x)` 这类需要固定参数的函数的唯一途径，也是动态选列时最容易卡住的地方。

## 替换列

到这儿一切顺利。但假设我们想调整其中一个值、其他列保持不动。比如把总金额翻倍、把 MTA 税除以 1.1。这可以用 `REPLACE` 子句完成——它替换指定的列，其余列保持不变。

```sql
FROM trips
SELECT
  COLUMNS('.*_amount|fee|tax')
  REPLACE(
    total_amount*2 AS total_amount,
    mta_tax/1.1 AS mta_tax
  )
  APPLY(avg)
  APPLY(col -> round(col, 2))
FORMAT Vertical;
```

```text
Row 1:
──────
round(avg(fare_amount), 2):               18.37
round(divide(avg(mta_tax), 1.1), 2):      0.44
round(avg(tip_amount), 2):                3.37
round(avg(tolls_amount), 2):              0.52
round(multiply(avg(total_amount), 2), 2): 54.04
round(avg(airport_fee), 2):               0.1
```

可以看到这两列都被替换了，其余列与上一条查询保持一致。

## 排除列

我们也可以用 `EXCEPT` 子句把某个字段排除掉。比如要去掉 `tolls_amount` 列，查询这样写：

```sql
FROM trips
SELECT
  COLUMNS('.*_amount|fee|tax') EXCEPT(tolls_amount)
  REPLACE(
    total_amount*2 AS total_amount,
    mta_tax/1.1 AS mta_tax
  )
  APPLY(avg)
  APPLY(col -> round(col, 2))
FORMAT Vertical;
```

```text
Row 1:
──────
round(avg(fare_amount), 2):               18.37
round(divide(avg(mta_tax), 1.1), 2):      0.44
round(avg(tip_amount), 2):                3.37
round(multiply(avg(total_amount), 2), 2): 54.04
round(avg(airport_fee), 2):               0.1
```

`tolls_amount` 现在被移除了，其余列都还在。

## 结语

希望你看出来了：即便这个数据集的列并不算多，ClickHouse 的动态列选择功能也能帮我们在 SQL 查询里省下大量打字。

拿这些子句在你自己的数据上试试，也欢迎告诉我们效果如何。

## 总结

- **`COLUMNS('regex')` 是选列的入口**，正则作用于列名，`'.*_amount|fee|tax'` 这种写法一次就能覆盖多类命名。
- **`APPLY` 按顺序串行叠加**：`APPLY(avg) APPLY(round)` 相当于 `round(avg(col))`，输出列名也会如实反映嵌套结构，方便核对。
- **需要额外参数就用 lambda**：`APPLY(col -> round(col, 2))`；直接写 `APPLY(round)` 只会用默认精度。
- **`REPLACE` 与 `EXCEPT` 都作用于已选出的列集合**，顺序上先选列、再剔列、再替换，替换不存在的列会直接报错而不是静默忽略。
- **适用边界**：这对宽表（几百列、列名有规整前缀或后缀）收益最大；列名毫无规律时，正则本身就成了新的维护负担，不如显式列清单。

一句话概括：`COLUMNS` + `APPLY` + `REPLACE` + `EXCEPT` 四个子句让 SQL 从「枚举列名」变成「描述列集合」，宽表聚合从此少写一大段重复。
