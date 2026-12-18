# ClickHouse 26.9 发布：LIMIT 边界条件、增量物化视图与 DISTINCT 落盘

> 原文标题：ClickHouse release 26.9
> 原文链接：https://clickhouse.com/blog/clickhouse-release-26-09
> 发布日期：2026-09-24
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 26.9 包含 **56** 个新功能、**135** 项性能优化、**464** 个 bug 修复。
- `LIMIT` 新增边界条件 `AFTER` / `UNTIL` / `ALL`：可以「从第一个 5xx 开始」「到第一个非 5xx 停止」「每次匹配都重新应用」，按有序结果流中的值起停，据官方称目前没有其他数据库提供该能力。
- 可刷新物化视图支持 `APPEND INCREMENTAL`：每次刷新只处理上次刷新以来新提交的行，配合 block number/offset 游标，可把追加型事件流增量复制到 Iceberg。
- 高基数 `DISTINCT` 可以落盘（`max_bytes_before_external_distinct`）：1 亿个不同值的查询在 150 MB 内存上限下从 OOM 变为 **1.676 秒 / 105.63 MiB**。
- `min`/`max`/`count` 可以直接从列统计回答（`use_statistics_for_min_max_aggregation`），计划里出现 `ReadFromPreparedSource (_statistics_min_max_projection)` 即表示没有读列数据。
- `CREATE TOKEN` 提供有时限、权限可裁剪的凭据（默认 30 分钟），泄露影响面小于主密码；另新增 `system.session_query_ids`、表级/库级容量限制、`DateTime` 与 `Time` 运算，以及 ClickHouse Cloud 上的 PromQL 私有预览。

## 导读

26.9 的三条主线分别是「SQL 表达力」「增量维护」和「内存边界」。`LIMIT ... AFTER/UNTIL/ALL` 把日志分析里最常见的「从第一次故障往后看一段」变成了一条 SQL 语句，而不是靠窗口函数或应用侧循环；`APPEND INCREMENTAL` 让可刷新物化视图从「每次全表重扫」变成「只搬新提交的行」，把 ClickHouse → Iceberg 的同步变成增量管道；`DISTINCT` 与 `IN` 子查询的落盘则延续了 `GROUP BY`/`ORDER BY` 已经走过的路——用磁盘换内存，让查询在硬上限下仍能完成。此外还有一批权限与运维侧的能力：时限 token、会话查询历史、表与库的容量上限。读完这篇你大概能判断：哪些改动能直接简化现有的日志分析 SQL，哪些需要在建表阶段就预留好列（比如增量刷新需要的 block number）。

---

九月到了，ClickHouse 26.9 带着又一批功能如约而至。

ClickHouse 26.9 版本包含 56 个新功能 🍁、135 项性能优化 🍎、464 个 bug 修复 🐿️。

本次发布带来了 `LIMIT` 的条件边界、追加型物化视图的增量刷新，以及高基数 `DISTINCT` 查询的磁盘落盘。

我们还会看有时限的访问令牌、更快的 `min`、`max` 和 `count` 查询、扩展的 PromQL 支持，以及若干易用性改进。

## 新贡献者

特别欢迎 26.9 的所有新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

下面是新贡献者的名字：

*Aaron Harlap, Actuele AI, Alex Francoeur, Alex Prabhat Bara, AlexF, Anand Kumar Shaw, Anton Kovalenko, Aparajita Pandey, Brandon Pereira, Claude, Denys Stetsenko, Dmitrii Bezrukov, Evandro Leopoldino Gonçalves, Friedrich ten Hagen, George Viamontes, Gülçin Yıldırım Jelinek, Hamza Wasim, Hank Hoffmeier, Héctor Pablos, Itamar Tempelhof, Ivan N. Taranov, Ivan Tkachev, Ivan Tkatchev, Jithin Zachariah, Jordan Bertasso, Jords, Joshua, Juanjo, Kelly Toole, Lucas, Luis Neves, Luís Lizardo, Marat Dulin, Mike Shi, Navneet Kumar, Pablo Francisco Pérez Hidalgo, Paul Annesley, Philip Li, Pratham Nayak, Pratheesh, SamWolfberg, Sankalp Thakur, Sebastian Vercruyssse, Serhiy Bzhezytskyy, Takayuki Enomoto, Thien Phan, Vadim Ilves, XanderYoon, Yongqiang Tian, alexprabhat99, anand-tradesea, aparajita, bakhtiiartashbolotov, cuishuang, jithinzac, kasimtj, key-arg, kyungryun, linsen, maederm, mariahlynnenagy, miao tang, mosya415, ngagejason, sakshichitnis27, sleepingeight, statxc, t, tars, zhanglangning*

提示：如果你好奇我们是怎么生成这份名单的，[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

> 发布视频：[YouTube 回放](https://www.youtube.com/watch?v=wLrTlU5LLWI)

也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2026-release-26.9)。

## DateTime 与 Time 之间的算术运算

### 由 Yarik Briukhovetskyi 贡献

自 ClickHouse 26.9 起，你可以在对 `DateTime` 值做加减时把 `Time` 值用作偏移量。结果保留 `DateTime` 值的时区。

看几个简单的例子：

```sql
SELECT
    now() AS now,
    now + toTime('02:00:00'),
    toTime('04:00:00') + now,
    now64() AS now64,
    now64 - toTime('02:00:00'),
    now64 - toTime64('02:00:00.417', 3)
FORMAT Vertical;
```

```text
Row 1:
──────
now:                      2026-09-21 13:49:06
plus(now, to⋯02:00:00')): 2026-09-21 15:49:06
plus(toTime(⋯:00'), now): 2026-09-21 17:49:06
now64:                    2026-09-21 13:49:06.440
minus(now64,⋯02:00:00')): 2026-09-21 11:49:06.440
minus(now64,⋯0.417', 3)): 2026-09-21 11:49:06.023
```

如果计算结果落在结果类型支持的范围之外，[`date_time_overflow_behavior`](https://clickhouse.com/docs/reference/settings/formats/date-time#date_time_overflow_behavior) 决定 ClickHouse 是抛异常、把结果截断到最近的边界，还是放任溢出不管。

`DateTime` 能存储的最大值是 `2106-02-07 06:28:15`。看看给这个时间加一秒会发生什么：

```sql
  SELECT
      toDateTime('2106-02-07 06:28:15', 'UTC')
      + toTime('00:00:01');
```

```text
┌─plus(toDateT⋯00:00:01'))─┐
│      1970-01-01 00:00:00 │
└──────────────────────────┘
```

它溢出回到了 `DateTime` 的最小值，这是预期的，因为 `date_time_overflow_behavior` 的默认值是 `ignore`。但也许我们更希望溢出时抛异常：

```sql
SELECT toDateTime('2106-02-07 06:28:15', 'UTC') + toTime('00:00:01')
SETTINGS date_time_overflow_behavior = 'throw';
```

```text
Received exception:
Code: 321. DB::Exception: Value 4294967296 is out of bounds of type DateTime: In scope SELECT toDateTime('2106-02-07 06:28:15', 'UTC') + toTime('00:00:01') SETTINGS date_time_overflow_behavior = 'throw'. (VALUE_IS_OUT_OF_RANGE_OF_DATA_TYPE)
```

或者我们可以用 `saturate`，此时它会返回该类型的最大值：

```sql
SELECT toDateTime('2106-02-07 06:28:10', 'UTC') + toTime('00:00:10')
SETTINGS date_time_overflow_behavior = 'saturate';
```

```text
┌─plus(toDateT⋯00:00:10'))─┐
│      2106-02-07 06:28:15 │
└──────────────────────────┘
```

最后，我们跑一下初始值和计算结果的时区：

```sql
SELECT
    now() AS now,
    timezoneOf(now),
    now + toTime('02:00:00') AS future,
    timezoneOf(future)
FORMAT Vertical;
```

```text
Row 1:
──────
now:                2026-09-21 14:37:21
timezoneOf(now):    Europe/London
future:             2026-09-21 16:37:21
timezoneOf(future): Europe/London
```

## PromQL 私有预览

### 由 Vitaly Baranov、Nikita Mikhaylov、Valery Petrov、Minh Vu 贡献

ClickHouse 26.9 扩展了 PromQL 支持，带来更多函数、更多 Prometheus HTTP API 端点，以及直接对 TimeSeries 表执行 `SELECT` 查询的能力。

PromQL 与 TimeSeries 表引擎现已在 ClickHouse Cloud 上以私有预览形式提供，让你把指标存进 ClickHouse，并从 ClickStack、Grafana、clickhouse-client 或 SQL 查询它们。

更多内容见博客文章 [Introducing ClickHouse's new TimeSeries engine](https://clickhouse.com/blog/introducing-promql)。

## CREATE TOKEN

### 由 Alexey Milovidov 贡献

ClickHouse 26.9 引入了 [CREATE TOKEN](https://github.com/ClickHouse/ClickHouse/pull/116957)，让用户可以为应用、脚本、CI 任务和 agent 创建一个有时限的凭据，而不必暴露或更换自己的主密码。

令牌可以被限制在用户已有权限的一个子集内，从而降低凭据泄露的影响面。

看看它怎么用。先建一张小表：

```sql
CREATE TABLE ourTable
(
    id UInt8
);

INSERT INTO ourTable VALUES (1);
```

接下来创建一个名为 `alexey` 的用户：

```sql
CREATE USER alexey IDENTIFIED WITH sha256_password BY 'main-password';
GRANT SELECT, INSERT ON ourTable TO alexey;
GRANT CREATE TOKEN ON *.* TO alexey;
```

`alexey` 在这张表上有 `SELECT` 和 `INSERT` 权限，还能为自己创建令牌。

接着我们以 `alexey` 身份连接，创建一个有效期 30 天、只能对 `ourTable` 执行 `SELECT` 的令牌：

```sql
CREATE TOKEN
VALID FOR INTERVAL 30 DAY
GRANTS (SELECT ON ourTable);
```

该语句返回生成的令牌及其过期时间：

```text
┌─token────────────────────────────┬─────────valid_until─┐
│ NXuRnBywn4HcHCIyBWC2WHT2Cfn4xQLb │ 2026-10-21 15:07:57 │
└──────────────────────────────────┴─────────────────────┘
```

ClickHouse 只显示令牌一次，所以务必抄下来。

然后我们可以用这个令牌连接并执行一条 `SELECT`：

```text
./clickhouse client \
--user alexey \
--password 'NXuRnBywn4HcHCIyBWC2WHT2Cfn4xQLb' \
--query "SELECT * FROM ourTable"
```

```text
1
```

如我们所料，工作正常。但如果我们试图用这个令牌往表里插入呢？

```text
./clickhouse client \
--user alexey \
--password 'NXuRnBywn4HcHCIyBWC2WHT2Cfn4xQLb' \
--query "INSERT INTO ourTable VALUES (2)"
```

```text
Code: 497. DB::Exception: alexey: Not enough privileges. To execute this query, it's necessary to have the grant INSERT(id) ON db.`table`. (ACCESS_DENIED)
```

这不行，因为用令牌认证时 `alexey` 只有 `SELECT` 权限。

令牌永远不会授予超过用户已有权限的特权，并且会在过期或用户被删除时失效。如果你不提供 `VALID UNTIL` 或 `VALID FOR`，默认寿命是 30 分钟。

## 带边界条件的 LIMIT

### 由 Zakhar Kravchuk 和 Nihal Miaji 贡献

ClickHouse 26.9 扩展了 `LIMIT`，增加了基于有序结果流中的值来开始和停止输出的边界条件——据我们所知，目前其他数据库还没有这个能力。

* `AFTER` 包含匹配其条件的那一行。
* `UNTIL` 在匹配行之前停止。
* 可以加上 `ALL`，让边界在每次条件匹配时都重新应用。

试一下下面的不同组合，看看每条查询返回哪些行。

> 交互式演示：[How LIMIT with boundary conditions works in ClickHouse 26.9](https://clickhouse.com/uploads/limit_boundaries_embed_b0ba495982.html)

这个功能对分析日志数据特别有用，所以我们用[《用列存储把 nginx 日志压缩 170 倍》](https://clickhouse.com/blog/log-compression-170x)一文里用到的 Nginx 数据集来探索一下。

先建一张表：

```sql
CREATE TABLE nginx_logs
(
    timestamp DateTime,
    ip String,
    method LowCardinality(String),
    path String,
    status UInt16,
    response_bytes UInt64,
    referer String,
    user_agent String
)
ENGINE = MergeTree
ORDER BY (timestamp, ip, path);
```

接着写入数据：

```sql
INSERT INTO nginx_logs
WITH extractGroups(
    line,
    '^(\\S+) - \\S+ \\[([^\\]]+)\\] "(\\S+) (.*) [^ ]+" (\\d+) (\\d+) "([^"]*)" "(.*)"$'
) AS fields
SELECT
    assumeNotNull(parseDateTimeBestEffortOrNull(fields[2])) AS timestamp,
    fields[1] AS ip,
    fields[3] AS method,
    fields[4] AS path,
    toUInt16(fields[5]) AS status,
    toUInt64(fields[6]) AS response_bytes,
    fields[7] AS referer,
    fields[8] AS user_agent
FROM s3(
    'https://datasets-documentation.s3.eu-west-3.amazonaws.com/http_logs/nginx-66.log.gz',
    LineAsString
)
WHERE length(fields) = 8
  AND parseDateTimeBestEffortOrNull(fields[2]) IS NOT NULL;
```

现在快速看一眼数据概况。

```sql
SELECT
    count() AS rows,
    min(timestamp) AS first_timestamp,
    max(timestamp) AS last_timestamp,
    countIf(status >= 500) AS server_errors
FROM nginx_logs;
```

```text
Row 1:
──────
rows:            66514081 -- 6651 万
first_timestamp: 2019-01-24 00:00:00
last_timestamp:  2019-02-24 00:00:00
server_errors:   69857
```

下面的查询从第一个 `5xx` 响应开始，返回五个请求。`AFTER` 是包含式的，所以满足条件的那条请求会被包含进来。

```sql
SELECT timestamp, path, status
FROM nginx_logs
WHERE ip = '91.243.160.31'
  AND timestamp >= '2019-01-24 00:00:00'
  AND timestamp < '2019-02-03 00:00:00'
ORDER BY timestamp, ip, path, method, status, response_bytes
LIMIT 5 AFTER status >= 500;
```

```text
┌───────────timestamp─┬─path─────────────────────────────────────────────────────────┬─status─┐
│ 2019-01-24 06:54:01 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-01-24 06:54:02 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-01-24 06:54:06 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-01-24 06:54:15 │ /product/552/1168/مایکروفر-رومیزی-ال-جی-مدل-MS93SCR          │    200 │
│ 2019-01-24 06:54:16 │ /image/552/product/50x50                                     │    200 │
└─────────────────────┴──────────────────────────────────────────────────────────────┴────────┘
```

`UNTIL` 是排除式的。下面的查询从第一个服务器错误开始，在第一个状态低于 `500` 的响应之前停止：

```sql
SELECT timestamp, path, status
FROM nginx_logs
WHERE ip = '91.243.160.31'
  AND timestamp >= '2019-01-24 00:00:00'
  AND timestamp < '2019-02-03 00:00:00'
ORDER BY timestamp, ip, path, method, status, response_bytes
LIMIT 100
    AFTER status >= 500
    UNTIL status < 500;
```

```text
┌───────────timestamp─┬─path─────────────────────────────────────────────────────────┬─status─┐
│ 2019-01-24 06:54:01 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-01-24 06:54:02 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-01-24 06:54:06 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
└─────────────────────┴──────────────────────────────────────────────────────────────┴────────┘
```

`AFTER` 边界只应用一次，除非我们用 `ALL`，它会在又有行匹配时重新应用。下面的查询返回每一个服务器错误以及其后的两个请求：

```sql
SELECT timestamp, path, status
FROM nginx_logs
WHERE ip = '91.243.160.31'
  AND timestamp >= '2019-01-24 00:00:00'
  AND timestamp < '2019-02-03 00:00:00'
ORDER BY timestamp, ip, path, method, status, response_bytes
LIMIT 3 AFTER status >= 500 ALL;
```

```text
┌───────────timestamp─┬─path─────────────────────────────────────────────────────────┬─status─┐
│ 2019-01-24 06:54:01 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-01-24 06:54:02 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-01-24 06:54:06 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-01-24 06:54:15 │ /product/552/1168/مایکروفر-رومیزی-ال-جی-مدل-MS93SCR          │    200 │
│ 2019-01-24 06:54:16 │ /image/552/product/50x50                                     │    200 │
│ 2019-01-28 23:27:00 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-01-28 23:27:01 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-01-28 23:27:05 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-01-28 23:27:14 │ /product/552/1168/مایکروفر-رومیزی-ال-جی-مدل-MS93SCR          │    200 │
│ 2019-01-28 23:27:15 │ /image/552/product/50x50                                     │    200 │
│ 2019-02-02 13:43:29 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-02-02 13:43:30 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-02-02 13:43:34 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-02-02 13:43:43 │ /product/552/1168/مایکروفر-رومیزی-ال-جی-مدل-MS93SCR          │    200 │
│ 2019-02-02 13:43:44 │ /image/552/product/50x50                                     │    200 │
└─────────────────────┴──────────────────────────────────────────────────────────────┴────────┘
```

这段时间里有三段独立的故障，分别在第 2、7、12 行开始。在每一段爆发内，每个 500 响应都会重新应用那个三行边界。

因此连续失败会延长活跃窗口，直到最后一次失败之后出现两个连续的非 5xx 请求。在这个例子里，两者都是成功的 200 响应。

`ALL` 也可以在 `UNTIL` 终止每段区间的同时重新应用起始边界：

```sql
SELECT timestamp, path, status
FROM nginx_logs
WHERE ip = '91.243.160.31'
  AND timestamp >= '2019-01-24 00:00:00'
  AND timestamp < '2019-02-03 00:00:00'
ORDER BY timestamp, ip, path, method, status, response_bytes
LIMIT 100
    AFTER status >= 500 ALL
    UNTIL status < 500;
```

```text
┌───────────timestamp─┬─path─────────────────────────────────────────────────────────┬─status─┐
│ 2019-01-24 06:54:01 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-01-24 06:54:02 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-01-24 06:54:06 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-01-28 23:27:00 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-01-28 23:27:01 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-01-28 23:27:05 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-02-02 13:43:29 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-02-02 13:43:30 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
│ 2019-02-02 13:43:34 │ /product/28579/57435/اجاق-گاز-صفحه-ای-داتیس-مدل-DG-503-Ultra │    500 │
└─────────────────────┴──────────────────────────────────────────────────────────────┴────────┘
```

与上一条查询不同，这个输出排除了每段故障爆发之后的成功请求。`UNTIL` 在第一个非 5xx 响应处关闭区间，而 `ALL` 继续扫描下一段爆发。

> 💡 **译注**：这三个关键字的语义不是「分页」，而是「按值划定一个窗口」。`AFTER`/`UNTIL` 判断的依据是行在**有序结果流**里的值，所以查询必须先有确定的 `ORDER BY`，且边界条件最好跟随该排序键，否则「第一行满足条件的行」在并行读取下并不稳定。`ALL` 的存在说明窗口可以被重新打开：每个匹配行都会重新起始一段，这也是它能把「连续故障 + 其后两条成功请求」识别成一段的原因——它匹配的是运维直觉，而不是 SQL 的常规集合语义。

## 增量可刷新物化视图

### 由 Smita Kulkarni 贡献

ClickHouse 26.9 为[可刷新物化视图](https://clickhouse.com/docs/concepts/features/materialized-views/refreshable-materialized-view)增加了 `APPEND INCREMENTAL`。ClickHouse 不再在每次刷新时扫描整个源表，而是只处理上次刷新以来提交的行。

这可以用来把追加型数据增量复制到另一张 ClickHouse 表，或把事件流从 MergeTree 表复制到 Iceberg 数据湖。

我们看看怎么配合 Iceberg 使用这个特性。

我们会在 ClickHouse 里创建一条只追加的订单事件流，并定期把它们复制到一张 Iceberg 表，以此演示每次刷新只处理新提交的行。

先创建 ClickHouse 表：

```sql
CREATE TABLE order_events
(
    event_id UInt64,
    event_time DateTime,
    order_id UInt64,
    event_type LowCardinality(String),
    country LowCardinality(String),
    amount Decimal(10, 2)
)
ORDER BY (event_time, order_id, event_id)
SETTINGS
    enable_block_number_column = 1,
    enable_block_offset_column = 1,
    add_minmax_index_for_block_number_column = 1,
    add_minmax_index_for_block_offset_column = 1,
    part_minmax_index_columns = 'with_block_number_offset';
```

block number 和 block offset 两列提供了 ClickHouse 用来识别「上次刷新之后提交的行」的游标。

接着，我们开启 Iceberg 插入，并在本地文件系统上创建一张 Iceberg 表：

```sql
SET allow_insert_into_iceberg = 1;
CREATE TABLE lake_order_events
(
    event_id UInt64,
    event_time DateTime,
    order_id UInt64,
    event_type String,
    country String,
    amount Decimal(10, 2)
)
ENGINE = IcebergLocal('lake_order_events', 'Parquet');
```

`lake_order_events` 目录里放着 Iceberg 元数据、manifest 和 Parquet 数据文件。

最后，我们创建物化视图，每小时把新提交的事件复制到 Iceberg：

```sql
CREATE MATERIALIZED VIEW order_events_to_iceberg
REFRESH EVERY 1 HOUR APPEND INCREMENTAL
TO lake_order_events
AS
SELECT event_id, event_time, order_id, event_type, country, amount
FROM order_events;
```

该写入一些数据了！

```sql
INSERT INTO order_events VALUES
    (1, '2026-09-22 09:05:00', 1001, 'placed', 'UK',       0),
    (2, '2026-09-22 09:17:00', 1002, 'placed', 'Germany',  0),
    (3, '2026-09-22 09:20:00', 1001, 'paid',   'UK',      89.99),
    (4, '2026-09-22 09:31:00', 1002, 'paid',   'Germany', 129.00);
```

这些事件会在物化视图每小时触发时被复制到 Iceberg 表，但为了快点，我们手动触发一次刷新：

```sql
SYSTEM REFRESH VIEW order_events_to_iceberg;
SYSTEM WAIT VIEW order_events_to_iceberg;
```

然后查询 Iceberg 表：

```sql
SELECT * FROM lake_order_events;
```

```text
┌─event_id─┬─────────────────event_time─┬─order_id─┬─event_type─┬─country─┬─amount─┐
│        1 │ 2026-09-22 09:05:00.000000 │     1001 │ placed     │ UK      │      0 │
│        2 │ 2026-09-22 09:17:00.000000 │     1002 │ placed     │ Germany │      0 │
│        3 │ 2026-09-22 09:20:00.000000 │     1001 │ paid       │ UK      │  89.99 │
│        4 │ 2026-09-22 09:31:00.000000 │     1002 │ paid       │ Germany │    129 │
└──────────┴────────────────────────────┴──────────┴────────────┴─────────┴────────┘
```

所有记录都过去了。接下来再插几行，模拟这些订单的变化：

```sql
INSERT INTO order_events VALUES
    (5, '2026-09-22 10:03:00', 1001, 'shipped',  'UK',        0),
    (6, '2026-09-22 10:11:00', 1002, 'refunded', 'Germany', -129.00),
    (7, '2026-09-22 10:28:00', 1003, 'placed',   'France',     0);
```

我们再手动刷新一次物化视图，然后重新查询 Iceberg 表：

```text
┌─event_id─┬─────────────────event_time─┬─order_id─┬─event_type─┬─country─┬─amount─┐
│        1 │ 2026-09-22 09:05:00.000000 │     1001 │ placed     │ UK      │      0 │
│        2 │ 2026-09-22 09:17:00.000000 │     1002 │ placed     │ Germany │      0 │
│        3 │ 2026-09-22 09:20:00.000000 │     1001 │ paid       │ UK      │  89.99 │
│        4 │ 2026-09-22 09:31:00.000000 │     1002 │ paid       │ Germany │    129 │
│        5 │ 2026-09-22 10:03:00.000000 │     1001 │ shipped    │ UK      │      0 │
│        6 │ 2026-09-22 10:11:00.000000 │     1002 │ refunded   │ Germany │   -129 │
│        7 │ 2026-09-22 10:28:00.000000 │     1003 │ placed     │ France  │      0 │
└──────────┴────────────────────────────┴──────────┴────────────┴─────────┴────────┘
```

可以看到三个新事件都在。

对于 Iceberg 目标，ClickHouse 把增量游标存在 snapshot summary 里。因此游标和新追加的数据会在同一个 Iceberg snapshot 里提交。我们可以查 `system.iceberg_history` 看到这一点：

```sql
SELECT
    made_current_at, operation,
    summary['added-records'] AS added_records,
    summary['total-records'] AS total_records,
    summary['total-data-files'] AS total_data_files,
    summary['clickhouse.refresh-cursor'] != '' AS has_refresh_cursor
FROM system.iceberg_history
WHERE table = 'lake_order_events'
ORDER BY made_current_at;
```

```text
┌─────────made_current_at─┬─operation─┬─added_records─┬─total_records─┬─total_data_files─┬─has_refresh_cursor─┐
│ 2026-09-22 11:03:47.549 │ APPEND    │ 4             │ 4             │ 1                │                  1 │
│ 2026-09-22 11:04:36.247 │ APPEND    │ 3             │ 7             │ 2                │                  1 │
└─────────────────────────┴───────────┴───────────────┴───────────────┴──────────────────┴────────────────────┘
```

第一次刷新加了四条记录，第二次只加了三个新事件，把总数从四推到七。也可以看到两个 snapshot 都带刷新游标。

ClickHouse 把这个游标和新追加的数据一起存进 Iceberg snapshot。如果 ClickHouse 重启，下一次刷新会从那个位置继续，而不是重放同样的事件。游标只在追加成功时才前进，所以它始终与数据保持同步。

这个方案最适合只追加的数据，比如事件、日志、审计记录和其他不可变事实。

## 从列统计得到 min、max 和 count

### 由 Alexey Milovidov 贡献

ClickHouse 在每个 data part 里为数值类列存储最小值和最大值。自 26.9 起，它可以用这些统计来回答 min、max 和 count 查询，而不读取底层列数据。

我们用前面那个 Nginx 日志表试试。这里用 `response_bytes` 而不是 `timestamp`：因为 `timestamp` 是表排序键的第一列，ClickHouse 本来就能从已有元数据回答那条查询。

我们在查询前加上 `EXPLAIN`，以便看到查询计划：

```sql
EXPLAIN
SELECT
    min(response_bytes),
    max(response_bytes),
    count()
FROM nginx_logs;
```

```text
┌─explain──────────────────────────────────────────────────────────┐
│ Output: min(response_bytes), max(response_bytes), count()        │
│                                                                  │
│ Aggregating                                                      │
│ │  Keys:                                                         │
│ │  Aggregates: min(response_bytes), max(response_bytes), count() │
│ │  Skip merging: 0                                               │
│ └──ReadFromPreparedSource (_statistics_min_max_projection)       │
└──────────────────────────────────────────────────────────────────┘
```

看最后一行，可以看到 ClickHouse 没有读取 `response_bytes` 列，而是从列统计准备好结果。

我们可以用 `use_statistics_for_min_max_aggregation` 设置关掉这项优化，此时 ClickHouse 不得不扫描 `response_bytes` 列来计算结果，如下面的查询所示：

```sql
EXPLAIN
SELECT
    min(response_bytes),
    max(response_bytes),
    count()
FROM nginx_logs
SETTINGS use_statistics_for_min_max_aggregation = 0;
```

```text
┌─explain──────────────────────────────────────────────────────────┐
│ Output: min(response_bytes), max(response_bytes), count()        │
│                                                                  │
│ Aggregating                                                      │
│ │  Keys:                                                         │
│ │  Aggregates: min(response_bytes), max(response_bytes), count() │
│ │  Skip merging: 0                                               │
│ └──ReadFromMergeTree (default.nginx_logs)                        │
│       Read type: Default                                         │
│       Parts: 5 | Granules: 8122                                  │
│       Output: response_bytes                                     │
└──────────────────────────────────────────────────────────────────┘
```

## `system.session_query_ids`

### 由 Vladimir Cherkasov 贡献

ClickHouse 26.9 引入了新的系统表 `system.session_query_ids`，它按执行顺序跟踪当前会话里的所有查询 id。

我们可以这样查询那张表：

```sql
SELECT * FROM system.session_query_ids;
```

```text
┌─sequence_number─┬─query_id─────────────────────────────┐
│               1 │ 8ebdec91-0636-44e7-9d1a-66974c2d0fe3 │
│               2 │ 471e8bef-2042-4394-9a08-3538f4ebcf85 │
│               3 │ f9757bd2-8fe3-4b14-b681-8e938a396880 │
│               4 │ 36903bb2-9f85-420b-b37b-66f0d23ce41e │
│               5 │ 4127be18-3e58-45f6-8153-5ff9a0d04675 │
│               6 │ a81309ab-3498-4ba9-9217-8145406a168d │
└─────────────────┴──────────────────────────────────────┘
```

`system.query_log` 表每条记录都带一个 `query_id`，这意味着我们现在可以查到刚跑过哪些查询，而不必在查询那张表时手工指定查询 id：

```sql
SELECT query, query_duration_ms FROM system.query_log
WHERE query_id IN (SELECT query_id FROM system.session_query_ids)
AND type = 'QueryFinish'
ORDER BY event_time_microseconds;
```

```text
┌─query─────────────────────────────────────────────────────────────┬─query_duration_ms─┐
│ SELECT * FROM lake_order_events;                                  │                10 │
│ system flush logs;                                                │                 0 │
│ SELECT query, query_duration_ms FROM system.query_log            ↴│                 3 │
│↳WHERE query_id IN (SELECT query_id FROM system.session_query_ids)↴│                   │
│↳  AND type = 'QueryFinish' ORDER BY event_time_microseconds;      │                   │
│ SELECT * FROM system.session_query_ids;                           │                 0 │
│ set output_format_pretty_row_numbers=0;                           │                 0 │
│ SELECT * FROM system.session_query_ids;                           │                 0 │
└───────────────────────────────────────────────────────────────────┴───────────────────┘
```

## 表大小与表数量限制

### 由 Alexey Milovidov 贡献

ClickHouse 26.9 允许我们限制单张表能长到多大，以及一个数据库里能建多少张表。

这对多租户、临时和演示环境很有用——我们不希望某一个负载把所有资源吃光。

先建一张最多包含三行的表：

```sql
CREATE TABLE limited_events
(
    id UInt64,
    message String
)
ENGINE = MergeTree
ORDER BY id
SETTINGS max_table_size_rows = 3;
```

我们插入三行：

```sql
INSERT INTO limited_events VALUES
    (1, 'started'),
    (2, 'processing'),
    (3, 'finished');
```

如果再插一行，它仍然会成功：

```sql
INSERT INTO limited_events VALUES
    (4, 'one past limit');

SELECT count()
FROM limited_events;
```

```text
┌─count()─┐
│       4 │
└─────────┘
```

限制是在 `INSERT` 开始时对表的当前大小做检查的。这意味着把表从三行推到四行的那次 `INSERT` 可以完成。下一次 `INSERT` 看到表已经超限，就会被拒绝：

```sql
INSERT INTO limited_events VALUES
    (5, 'rejected');
```

```text
Code: 1016. DB::Exception: Table size limit exceeded: the total number of rows in active data parts of table default.limited_events is 4, which exceeds the 'max_table_size_rows' setting value (3). (TABLE_SIZE_LIMIT_EXCEEDED)
```

我们也可以用 `max_table_size_bytes_compressed` 和 `max_table_size_bytes_uncompressed` 按压缩或未压缩大小限制表。

我们还能限制数据库里的表数量。创建一个最多容纳两张表的数据库：

```sql
CREATE DATABASE tenant
ENGINE = Atomic
SETTINGS max_tables = 2;
```

照常创建前两张表：

```sql
CREATE TABLE tenant.events (id UInt64)
ENGINE = MergeTree
ORDER BY id;

CREATE TABLE tenant.users (id UInt64)
ENGINE = MergeTree
ORDER BY id;
```

但如果我们试图创建第三张表，ClickHouse 会拒绝：

```sql
CREATE TABLE tenant.audit_log (id UInt64)
ENGINE = MergeTree
ORDER BY id;
```

```text
Code: 724. DB::Exception: Too many tables in database `tenant`. The limit (database setting `max_tables`) is set to 2, the current number is 2. (TOO_MANY_TABLES)
```

## 外存中的 DISTINCT

### 由 Nihal Z. Miaji 贡献

概念上，`DISTINCT` 需要跟踪它已经见过的值。ClickHouse 有多项优化来减少这项工作，但高基数查询仍可能需要维护一个很大的内存集合。

ClickHouse 26.9 可以把这个 hash 集合溢写到磁盘，就像 `GROUP BY` 和 `ORDER BY` 那样，而不是让它一直长到查询耗尽内存。

我们用一串一亿个数字里所有不同的值来看看效果，同时用 [`max_memory_usage`](https://clickhouse.com/docs/reference/settings/session-settings/max-memory-usage#max_memory_usage) 把查询限制在 150 MB 内存内：

```sql
SELECT DISTINCT number
FROM numbers_mt(100_000_000)
FORMAT `NULL`
SETTINGS max_memory_usage = 150_000_000
```

```text
Received exception:
Code: 241. DB::Exception: Query memory limit exceeded: would use 244.33 MiB (attempt to allocate chunk of 127.00 MiB), maximum: 143.05 MiB: While executing ExternalDistinctTransform. (MEMORY_LIMIT_EXCEEDED)
```

内存不够，它处理不了这条查询。我们可以通过设置 [`max_bytes_before_external_distinct`](https://clickhouse.com/docs/reference/settings/session-settings/max-bytes#max_bytes_before_external_distinct) 允许 `DISTINCT` 把中间状态溢写到磁盘：

```sql
SELECT DISTINCT number
FROM numbers_mt(100_000_000)
FORMAT `NULL`
SETTINGS
    max_memory_usage = 150_000_000,
    max_bytes_before_external_distinct = 25_000_000;
```

```text
0 rows in set. Elapsed: 1.676 sec. Processed 100.00 million rows, 800.00 MB (59.65 million rows/s., 477.21 MB/s.)
Peak memory usage: 105.63 MiB.
```

这次 ClickHouse 在达到约 25 MB 时开始把 `DISTINCT` 数据写入临时文件。整个查询最多可用 150 MB，留给最后读回并合并那些文件。

使用这个特性时还有一件有意思的事要记住。溢写到磁盘降低了内存占用，但它并没有完全消除对内存的需求。ClickHouse 仍然需要内存给缓冲区、查询流水线，以及合并它溢写到磁盘的临时文件。

看看把整体查询上限降到 100 MB、同时保持 25 MB 落盘阈值会发生什么：

```sql
SELECT DISTINCT number
FROM numbers_mt(100_000_000)
FORMAT `NULL`
SETTINGS
    max_memory_usage = 100_000_000,
    max_bytes_before_external_distinct = 25_000_000;
```

```text
Received exception:
Code: 241. DB::Exception: Query memory limit exceeded: would use 98.94 MiB (attempt to allocate chunk of 4.13 MiB), maximum: 95.37 MiB: While executing BufferingFromFileSource. (MEMORY_LIMIT_EXCEEDED)
```

数据已经顺利落盘，但 ClickHouse 在把临时文件读回来时内存耗尽。从 `BufferingFromFileSource` 可以看出，失败发生在处理已落盘文件期间，而不是构建原始内存集合期间。

要修好它，我们需要把 `max_memory_usage` 调回 150 MB。

> 当 [`max_bytes_ratio_before_external_distinct`](https://clickhouse.com/docs/reference/settings/session-settings/max-bytes#max_bytes_ratio_before_external_distinct) 设为 `0.5` 时，ClickHouse 会自动启用外部 `DISTINCT`。这意味着 `DISTINCT` 在达到可用内存的一半时开始溢写。

> 💡 **译注**：落盘阈值和查询上限是两个完全不同的东西，这一点从这个例子里看得很清楚。`max_bytes_before_external_distinct = 25 MB` 说的是「攒到 25 MB 就去写磁盘」，它是一个**触发点**；`max_memory_usage = 100 MB` 说的是「超过就报错」，它是一道**硬墙**。把墙压到阈值附近，数据虽然落了盘，读回阶段仍然要缓冲区，于是照样撞墙——所以阈值通常要明显低于上限（官方例子里 128 MiB 阈值配 512 MiB 上限），给读回与合并留出余量。

## JSON 子列的方括号语法

### 由 Pavel Kruglov 贡献

ClickHouse 26.9 为访问 `JSON` 值中的路径增加了方括号语法。这让处理包含点号或空格等字符的 key 的嵌套路径更容易写。

我们用一个人造的内存示例看看它怎么工作：

```sql
WITH '{
    "user": {"name": "Alex"},
    "release.version": "26.9",
    "first name": "Alexey",
    "tags": ["database", "analytics"]
}'::JSON AS json
SELECT
    json.user.name AS dot_notation,
    json['user']['name'] AS bracket_notation,
    json['release.version'] AS release_version,
    json['first name'] AS first_name;
```

```text
┌─dot_notation─┬─bracket_notation─┬─release_version─┬─first_name─┐
│ Alex         │ Alex             │ 26.9            │ Alexey     │
└──────────────┴──────────────────┴─────────────────┴────────────┘
```

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内用 ClickHouse Cloud 起步，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-2268-get-started-today-sign-up&utm_blogctaid=2268)

## 总结

- **`LIMIT` 边界条件是给日志分析设计的**：`AFTER` 包含匹配行、`UNTIL` 排除匹配行、`ALL` 每次匹配都重开窗口，三者组合能把「一次故障及其后续若干请求」这类窗口写成一条 SQL；前提是结果已按边界依赖的列排序。
- **增量刷新需要建表时就预留游标列**：`APPEND INCREMENTAL` 依赖 `enable_block_number_column` / `enable_block_offset_column` 以及对应的 minmax 索引；这些设置建表时没开，后面改不了就要重建表。
- **游标与数据在同一 snapshot 提交**是这套机制可靠的关键：Iceberg 目标把游标写进 snapshot summary，重启后从游标继续，追加失败则不前进，因此不会重复也不会丢。
- **落盘阈值不是内存上限**：`max_bytes_before_external_distinct` 只是触发点，读回与合并临时文件仍需内存，阈值贴近 `max_memory_usage` 会以 `BufferingFromFileSource` 的形式失败。
- **列统计回答 min/max 要确认计划**：`ReadFromPreparedSource (_statistics_min_max_projection)` 才代表真的没读列数据；如果计划里仍是 `ReadFromMergeTree` 并列出 `Output: <column>`，说明优化没有生效。
- **有容量限制的表是软上限**：`max_table_size_rows` 在 `INSERT` **开始时**检查当前大小，因此把表从 3 行推到 4 行的那次插入会成功，下一次才被拒。
