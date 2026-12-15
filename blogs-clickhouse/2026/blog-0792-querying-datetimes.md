# 在 ClickHouse 里查询 DateTime

> 原文标题：Querying DateTimes in ClickHouse
> 原文链接：https://clickhouse.com/blog/querying-datetimes
> 发布日期：2026-03-25

---

## 核心要点

- 取整用 `toStartOfHour`、`toStartOfFifteenMinutes` 这类函数把 `DateTime` 向下对齐到时间桶，再用 `formatDateTime(..., '%r')` 转成人看得懂的 `08:45 AM`。
- 想跨所有日期看同一天内的时间规律，把 `toStartOfHour(pickup_datetime)` 强转成 `::Time` —— 日期被剥掉，所有天自然合并到同一个桶。
- 过滤「只看一天中的某段」不需要日期：`pickup_datetime::Time BETWEEN '06:00:00'::Time AND '09:59:59'::Time`。
- 算时长和速度用 `dateDiff('minute', pickup_datetime, dropoff_datetime)`，同时在 `WHERE` 里用它过滤掉 0 分钟的脏数据。
- `bar(avgSpeed, 0, (SELECT max(avgSpeed) FROM buckets), 20)` 可以在结果里画 ASCII 条形图，不用任何客户端渲染。
- 数据结论：NYC 出租车的早高峰从 **6:30** 起量、**8:45** 见顶；平均车速从 6 点的 **19.3 mph** 一路掉到 8:45 的 **10.8 mph**；工作日 9 点后行程数开始下降，周末则继续爬升到 9:45。

## 导读

这篇是把「按时间查数据」这件事拆成具体函数来写：怎么把时间戳对齐到小时或 15 分钟窗口，怎么只按「几点钟」而不按日期过滤，怎么用两个时间戳算时长和均速，以及怎么做工作日/周末的对比。示例用的是 300 万行的 NYC 出租车数据集，每个结论都能直接照抄成 SQL。读完你能拿到一套可复用的时间查询套路 —— 尤其是 `::Time` 这个强转，它把「按日期分组」和「按一天内的时间分组」这两件事彻底分开了。

---

这篇要讲 ClickHouse 里一些最实用的、用于按日期和 DateTime 查询与过滤的函数 —— 比如四舍五入到最近的小时或 15 分钟窗口、按一天中的时间过滤，以及计算两个时间戳之间的时长。

如果你手上是原始日期字符串或需要先转换的时间戳，可以看看我写的另一篇关于[在 ClickHouse 里解析日期与 DateTime](https://clickhouse.com/blog/parsing-dates-datetimes)的文章。这篇从那里接着往下讲，聚焦在数据已经落在 `DateTime` 列里之后该做什么。

[视频：Querying DateTimes in ClickHouse](https://www.youtube.com/embed/odWa7rAtI5k)

## 导入 New York City 出租车数据集 {#importing_the_new_york_city_taxi_dataset}

我们选用的数据集是 [New York City 出租车数据集](https://clickhouse.com/docs/getting-started/example-datasets/nyc-taxi)，先把它装进 ClickHouse。先创建 database：

```sql
CREATE DATABASE nyc_taxi;
```

再建表：

```sql
CREATE TABLE nyc_taxi.trips_small (
    trip_id             UInt32,
    pickup_datetime     DateTime,
    dropoff_datetime    DateTime,
    pickup_longitude    Nullable(Float64),
    pickup_latitude     Nullable(Float64),
    dropoff_longitude   Nullable(Float64),
    dropoff_latitude    Nullable(Float64),
    passenger_count     UInt8,
    trip_distance       Float32,
    fare_amount         Float32,
    extra               Float32,
    tip_amount          Float32,
    tolls_amount        Float32,
    total_amount        Float32,
    payment_type        Enum('CSH' = 1, 'CRE' = 2, 'NOC' = 3, 'DIS' = 4, 'UNK' = 5),
    pickup_ntaname      LowCardinality(String),
    dropoff_ntaname     LowCardinality(String)
)
ENGINE = MergeTree
PRIMARY KEY (pickup_datetime, dropoff_datetime);
```

然后执行下面这条命令导入数据：

```sql
INSERT INTO nyc_taxi.trips_small
SELECT
    trip_id,
    pickup_datetime,
    dropoff_datetime,
    pickup_longitude,
    pickup_latitude,
    dropoff_longitude,
    dropoff_latitude,
    passenger_count,
    trip_distance,
    fare_amount,
    extra,
    tip_amount,
    tolls_amount,
    total_amount,
    payment_type,
    pickup_ntaname,
    dropoff_ntaname
FROM s3(
    'https://datasets-documentation.s3.eu-west-3.amazonaws.com/nyc-taxi/trips_{0..2}.gz',
    'TabSeparatedWithNames'
);
```

这条查询导入了略多于 300 万条记录，从下面的输出可以看到：

```shell
3000317 rows in set. Elapsed: 32.077 sec. Processed 3.00 million rows, 256.38 MB (93.53 thousand rows/s., 7.99 MB/s.)
Peak memory usage: 536.51 MiB.
```

如果想导入更多数据，调整 URI 里的 `{0..2}` 把更多文件包进来即可。

数据装好了，该写查询了。我们会主要用到 `pickup_datetime` 和 `dropoff_datetime` 这两列：

{{< figure src="/images/posts/clickhouse/blog-0792-querying-datetimes/01-flow.svg" caption="按时间查询的四步套路：先把 DateTime 对齐到时间桶，再按时间范围过滤，最后才聚合；::Time 强转把日期从分组维度里摘掉。" >}}

## 按小时看行程 {#trips_by_hour}

先从 2015 年 7 月 1 日的出租车行程开始。我们用 [`toStartOfHour`](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions#tostartofhour) 把 DateTime 向下取整到整点，用 [`toDate`](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions#todate) 过滤出单日，再用 [`toHour`](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions#tohour) 限定在上午时段：

```sql
SELECT
  toStartOfHour(pickup_datetime) as hour,
  count() as trips,
  round(avg(passenger_count), 1) as avg_passengers
FROM nyc_taxi.trips_small
WHERE toDate(pickup_datetime) = '2015-07-01'
AND toHour(pickup_datetime) < 13
GROUP BY hour
ORDER BY hour;
```

```shell
┌────────────────hour─┬─trips─┬─avg_passengers─┐
│ 2015-07-01 00:00:00 │   663 │            1.7 │
│ 2015-07-01 01:00:00 │   381 │            1.6 │
│ 2015-07-01 02:00:00 │   249 │            1.8 │
│ 2015-07-01 03:00:00 │   155 │            1.6 │
│ 2015-07-01 04:00:00 │   159 │            1.5 │
│ 2015-07-01 05:00:00 │   197 │            1.5 │
│ 2015-07-01 06:00:00 │   530 │            1.6 │
│ 2015-07-01 07:00:00 │   849 │            1.6 │
│ 2015-07-01 08:00:00 │  1034 │            1.6 │
│ 2015-07-01 09:00:00 │  1033 │            1.7 │
│ 2015-07-01 10:00:00 │   898 │            1.7 │
│ 2015-07-01 11:00:00 │   900 │            1.6 │
│ 2015-07-01 12:00:00 │   961 │            1.7 │
└─────────────────────┴───────┴────────────────┘
```

夜里很安静，6 点左右行程开始起量，8–9 点见顶。但 7 月 1 日是典型情况吗？去掉日期过滤，看所有天数。做法是把 `toStartOfHour` 的结果用 [`::Time`](https://clickhouse.com/docs/en/sql-reference/data-types/time) 强转成 `Time` 类型 —— 日期被剥掉，只剩时间，于是所有天都被归到同一个桶里：

```sql
SELECT
  toStartOfHour(pickup_datetime)::Time as hour,
  count() as trips,
  round(avg(passenger_count), 1) as avg_passengers
FROM nyc_taxi.trips_small
WHERE toHour(pickup_datetime) < 13
GROUP BY hour
ORDER BY hour;
```

```shell
┌─────hour─┬──trips─┬─avg_passengers─┐
│ 00:00:00 │ 118268 │            1.7 │
│ 01:00:00 │  86495 │            1.7 │
│ 02:00:00 │  65246 │            1.7 │
│ 03:00:00 │  47377 │            1.7 │
│ 04:00:00 │  34840 │            1.7 │
│ 05:00:00 │  32328 │            1.6 │
│ 06:00:00 │  68644 │            1.6 │
│ 07:00:00 │ 107494 │            1.6 │
│ 08:00:00 │ 132596 │            1.6 │
│ 09:00:00 │ 136228 │            1.6 │
│ 10:00:00 │ 134286 │            1.7 │
│ 11:00:00 │ 137561 │            1.7 │
│ 12:00:00 │ 145282 │            1.7 │
└──────────┴────────┴────────────────┘
```

拉通所有天来看，夜里行程依然会减少，但起量时间早了两个小时，从 6 点变成 7 点。之后四个多小时里行程数保持相对平稳。

> 💡 **译注**：为什么 `::Time` 这一步是关键？如果不强转，`GROUP BY toStartOfHour(pickup_datetime)` 的分组键仍然是完整的 `DateTime`，每个小时都是独立的一组 —— 2015-07-01 08:00 和 2015-07-02 08:00 会被算成两组。`Time` 类型只保留时分秒（内部就是一个秒偏移），所以按它分组等价于「把日期维度投影掉」。这也是为什么 `WHERE` 里仍然可以用 `toHour(...) < 13` 这种基于完整 `DateTime` 的过滤 —— 过滤发生在分组之前，两者互不干扰。

## 15 分钟窗口看早高峰 {#rush_hour}

早高峰到底从几点开始？我们用 [`toStartOfFifteenMinutes`](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions#tostartoffifteenminutes) 按 15 分钟分桶放大看，并用 [`formatDateTime`](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions#formatdatetime) 让输出可读。`WHERE` 里把 `pickup_datetime` 强转成 `Time`，纯粹按一天中的时间过滤 —— 不需要日期：

```sql
SELECT
  formatDateTime(toStartOfFifteenMinutes(pickup_datetime), '%r') AS timeWindow,
  count() as trips,
  round(avg(trip_distance), 2) as avgDistance
FROM nyc_taxi.trips_small
WHERE pickup_datetime::Time BETWEEN '06:00:00'::Time AND '09:59:59'::Time
AND trip_distance > 0
GROUP BY timeWindow
ORDER BY timeWindow;
```

```shell
┌─timeWindow─┬─trips─┬─avgDistance─┐
│ 06:00 AM   │ 11601 │        4.47 │
│ 06:15 AM   │ 14645 │        3.97 │
│ 06:30 AM   │ 19033 │        3.67 │
│ 06:45 AM   │ 22795 │         3.2 │
│ 07:00 AM   │ 23179 │        3.27 │
│ 07:15 AM   │ 25465 │        3.12 │
│ 07:30 AM   │ 28350 │        3.04 │
│ 07:45 AM   │ 29914 │        2.89 │
│ 08:00 AM   │ 30444 │           3 │
│ 08:15 AM   │ 32063 │        2.91 │
│ 08:30 AM   │ 34293 │         2.8 │
│ 08:45 AM   │ 35116 │        2.63 │
│ 09:00 AM   │ 33776 │        2.74 │
│ 09:15 AM   │ 33800 │        2.72 │
│ 09:30 AM   │ 33694 │        2.73 │
│ 09:45 AM   │ 34235 │        2.63 │
└────────────┴───────┴─────────────┘
```

激增从 6:30 开始，一路加速到 7:30，在 8:45 见顶。

## 早高峰到底什么感受？{#rush_hour_speed}

我们知道早高峰什么时候开始了 —— 但如果你坐在出租车里，感受如何？我们可以用 [`dateDiff`](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions#datediff) 以分钟为单位计算行程时长，从而算出平均速度。我们还在 `WHERE` 里用 `dateDiff` 过滤掉时长为 0 的行程（脏数据）：

```sql
WITH buckets AS (
  SELECT
    formatDateTime(toStartOfFifteenMinutes(pickup_datetime), '%r') AS timeWindow,
    count() as trips,
    round(avg(trip_distance), 2) as avgDist,
    round(avg(dateDiff('minute', pickup_datetime, dropoff_datetime)), 1) AS avgDuration,
    round(avg(
      trip_distance /
      (dateDiff('minute', pickup_datetime, dropoff_datetime) / 60)
    ), 1) AS avgSpeed
  FROM nyc_taxi.trips_small
  WHERE pickup_datetime::Time BETWEEN '06:00:00'::Time AND '09:59:59'::Time
  AND trip_distance > 0
  AND dateDiff('minute', pickup_datetime, dropoff_datetime) > 0
  GROUP BY timeWindow
  ORDER BY timeWindow
)
SELECT timeWindow, trips, avgDuration, avgDist, avgSpeed,
       bar(avgSpeed, 0, (SELECT max(avgSpeed) FROM buckets), 20) AS speedBar
FROM buckets
ORDER BY timeWindow ASC;
```

```shell
┌─timeWindow─┬─trips─┬─avgDuration─┬─avgDist─┬─avgSpeed─┬─speedBar─────────────┐
│ 06:00 AM   │ 11562 │        13.2 │    4.48 │     19.3 │ ████████████████████ │
│ 06:15 AM   │ 14609 │        13.1 │    3.98 │     18.2 │ ██████████████████▊  │
│ 06:30 AM   │ 18993 │        12.5 │    3.67 │     17.3 │ █████████████████▉   │
│ 06:45 AM   │ 22754 │        11.5 │    3.21 │     16.1 │ ████████████████▋    │
│ 07:00 AM   │ 23139 │        12.3 │    3.27 │     15.4 │ ███████████████▉     │
│ 07:15 AM   │ 25428 │        12.7 │    3.12 │     14.3 │ ██████████████▊      │
│ 07:30 AM   │ 28313 │        13.9 │    3.04 │     13.5 │ █████████████▉       │
│ 07:45 AM   │ 29873 │        13.8 │    2.89 │     12.7 │ █████████████▏       │
│ 08:00 AM   │ 30411 │        14.2 │       3 │       12 │ ████████████▍        │
│ 08:15 AM   │ 32017 │        15.2 │    2.91 │     11.5 │ ███████████▉         │
│ 08:30 AM   │ 34258 │        15.4 │     2.8 │       11 │ ███████████▍         │
│ 08:45 AM   │ 35071 │        14.9 │    2.64 │     10.8 │ ███████████▏         │
│ 09:00 AM   │ 33718 │        15.3 │    2.74 │     10.9 │ ███████████▎         │
│ 09:15 AM   │ 33754 │        15.3 │    2.72 │     10.8 │ ███████████▏         │
│ 09:30 AM   │ 33657 │        15.4 │    2.73 │     10.8 │ ███████████▏         │
│ 09:45 AM   │ 34188 │        14.8 │    2.63 │     10.9 │ ███████████▎         │
└────────────┴───────┴─────────────┴─────────┴──────────┴──────────────────────┘
```

[`bar`](https://clickhouse.com/docs/en/sql-reference/functions/other-functions#bar) 函数会按最大值缩放画出一条 ASCII 条形图 —— 这是把相对值就地可视化的顺手工具。

6 点时出租车刚过 19 mph。到 8 点已经掉到 12 mph 左右 —— 慢，但对高峰期的大城市来说挺正常。随着上午推进，它还会继续变慢。

## 工作日 vs 周末 {#weekdays_vs_weekends}

我们已经确认早高峰确实存在 —— 但周末也有吗？我们可以用 [`countIf`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators#-if) 配合 [`toDayOfWeek`](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions#todayofweek) 把工作日和周末的行程分开：取值 1–5 是工作日，6–7 是周末。然后用 [`lag`](https://clickhouse.com/docs/en/sql-reference/window-functions) 窗口函数计算相邻 15 分钟窗口之间行程数的变化百分比：

```sql
WITH trips AS (
  SELECT
    formatDateTime(toStartOfFifteenMinutes(pickup_datetime), '%r') AS timeWindow,
    countIf(toDayOfWeek(pickup_datetime) <= 5) as wdTrips,
    countIf(toDayOfWeek(pickup_datetime) > 5) as weTrips
  FROM nyc_taxi.trips_small
  WHERE trip_distance > 0
  AND pickup_datetime::Time BETWEEN '06:00:00'::Time AND '09:59:59'::Time
  GROUP BY timeWindow
  ORDER BY timeWindow
)
SELECT timeWindow, wdTrips,
  round((
    (wdTrips - lag(wdTrips) OVER (ORDER BY timeWindow)) /
    lag(wdTrips) OVER (ORDER BY timeWindow)) * 100,
  1) as wdPctChange,
  weTrips,
  round(
    ((weTrips - lag(weTrips) OVER (ORDER BY timeWindow)) /
    lag(weTrips) OVER (ORDER BY timeWindow)) * 100,
  1) as wePctChange
FROM trips
ORDER BY timeWindow;
```

```shell
┌─timeWindow─┬─wdTrips─┬─wdPctChange─┬─weTrips─┬─wePctChange─┐
│ 06:00 AM   │    9398 │         inf │    2203 │         inf │
│ 06:15 AM   │   12254 │        30.4 │    2391 │         8.5 │
│ 06:30 AM   │   16106 │        31.4 │    2927 │        22.4 │
│ 06:45 AM   │   19727 │        22.5 │    3068 │         4.8 │
│ 07:00 AM   │   20285 │         2.8 │    2894 │        -5.7 │
│ 07:15 AM   │   22129 │         9.1 │    3336 │        15.3 │
│ 07:30 AM   │   24494 │        10.7 │    3856 │        15.6 │
│ 07:45 AM   │   25681 │         4.8 │    4233 │         9.8 │
│ 08:00 AM   │   26259 │         2.3 │    4185 │        -1.1 │
│ 08:15 AM   │   27509 │         4.8 │    4554 │         8.8 │
│ 08:30 AM   │   28891 │           5 │    5402 │        18.6 │
│ 08:45 AM   │   29154 │         0.9 │    5962 │        10.4 │
│ 09:00 AM   │   27872 │        -4.4 │    5904 │          -1 │
│ 09:15 AM   │   27268 │        -2.2 │    6532 │        10.6 │
│ 09:30 AM   │   26426 │        -3.1 │    7268 │        11.3 │
│ 09:45 AM   │   26070 │        -1.3 │    8165 │        12.3 │
└────────────┴─────────┴─────────────┴─────────┴─────────────┘
```

工作日在 6:15–6:30 出现急升，7:15–7:30 有第二次（较小的）上升，8:45 见顶后走平。周末则不同：6:30 的上升更平缓，行程数一路稳步增长，整个上午都在爬。

> 💡 **译注**：第一行的 `inf` 是 `lag()` 的必然产物 —— 第一个窗口没有前一行，`lag` 返回 0（对数值列而言），于是 `(x - 0) / 0` 得到 `inf`（无穷大），而不是报错。这正好是「变化率从这个点开始算」的自然表达；如果你要把它喂给下游画图或写回表，记得用 `WHERE wdPctChange != inf` 或 `if(isFinite(x), x, NULL)` 处理掉。另外注意 `countIf(toDayOfWeek(...) <= 5)`：`toDayOfWeek` 在默认设置下周一为 1、周日为 7，所以 `<= 5` 是周一到周五，这个边界对 `first_day_of_week` 设置敏感。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元的免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-255-get-started-today-sign-up&utm_blogctaid=255)

---

## 总结

- **先对齐再聚合**：`toStartOfHour` / `toStartOfFifteenMinutes` / `toStartOfDay` 这一族负责把 `DateTime` 向下对齐到桶，`formatDateTime` 只影响展示；分组键用哪种对齐方式，决定了结果的时间粒度。
- **日期与一天内时间的分离靠 `::Time`**：`GROUP BY toStartOfHour(ts)::Time` 把所有天压到同一个桶；`WHERE ts::Time BETWEEN ...` 则是纯时间过滤。两者都不需要 `toDate` 参与。
- **时长和速度用 `dateDiff`**：`dateDiff('minute', pickup, dropoff)` 给出分钟数，除以 60 换算小时再除距离即得速率。同时要在 `WHERE` 里用它剔除 0 时长，否则 `avg` 的分母会混进脏数据（对比 6:00 的 11601 与 11562 两组数字，差值正是被剔掉的行）。
- **就地可视化用 `bar`**：`bar(value, 0, max_value, 20)` 直接在结果集里画条形图，上界用标量子查询或窗口函数算，不用导出到前端。
- **工作日/周末用 `countIf` + `toDayOfWeek`**：一次 `GROUP BY` 就能同时拿到两条曲线，再用 `lag()` 算环比；注意 `lag` 在首行产生 `inf`，且 `toDayOfWeek` 的 1 是周一，对 `first_day_of_week` 设置敏感。
- **结论层面**：早高峰 6:30 起、8:45 顶、车速从 19.3 mph 掉到 10.8 mph，而周末的行程增长一直延续到 9:45 —— 同样是「按 15 分钟分桶 + 按时间过滤」，换一个分组维度就得到完全不同的故事。
