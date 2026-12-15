# 把数据导入 ClickHouse 之三：使用 S3

> 原文标题：Getting Data Into ClickHouse - Part 3 - Using S3
> 原文链接：https://clickhouse.com/blog/getting-data-into-clickhouse-part-3-s3
> 发布日期：2022-09-20
> 原文作者：Dale McDiarmid & Tom Schreiber

---

## 核心要点

- S3 有两种用法，选择权在一个函数名上：`s3()` / `s3Cluster()` **就地查询**，或者 `INSERT INTO ... SELECT FROM s3()` **导入后再查**。前者零存储成本但要线性扫描，后者付存储换 20–100 倍速度。
- 总量对照：**115.8 亿行、509.59 GB** 的外汇 tick 数据，`avg(ask - bid)` 全量聚合单节点 583 秒；把 `max_download_threads` 调到 12 降到 435 秒（+33%）；换成 `s3Cluster` 用上两个节点降到 **226 秒**（2.25 GB/s）。
- 导入成 `MergeTree` 之后同样口径的窗口查询从 **365 秒降到 2.257 秒**（约 100 倍），涉及 GBP 的宽松查询从 **236 秒降到 13.1 秒**（约 20 倍），差距来源是 `ORDER BY (base, quote, datetime)` 让扫描行数从 115.8 亿掉到 2.47 亿 / 21.2 亿。
- 压缩比是这条路线的隐藏红利：原始 509.59 GB 的 csv.zst 导入后未压缩 280.52 GiB、压缩后 **102.97 GiB**，压缩比 0.367。
- 用 S3 做「数据湖」并不要求全量导入：`INSERT SELECT` 可以带 `WHERE`，只把最近 10 年、`base = 'USD'` 的子集落到 `forex_usd`，存储只为关心的子集付费。

## 导读

上一篇我们用 Hacker News 数据摸索了 JSON 类型，这一篇换了个更朴素的场景：20 年的外汇 tick 数据，schema 只有 5 个字段，但数据量到了 115.8 亿行、解压后近 600 GB。作者用同一份数据、几乎同一套 SQL，把「数据留在 S3 里直接查」和「先导进 MergeTree 再查」这两条路都跑了一遍，并把每一步的耗时、扫描行数、数据量都摊开给你看。读完之后你能拿到一个可复用的判断方法——什么样的数据集值得付存储成本导入、什么样的留在湖里更划算，以及 `max_download_threads`、`max_insert_threads`、`max_threads` 这三个参数各自在哪个阶段起作用。文中还顺带用窗口函数、`argMax`、`corr` 做了几次有实际意义的分析（9·11 当天的点差、英国脱欧公投、油价与挪威克朗的相关性），可以当作 ClickHouse 分析写法的范例来读。

---

![currency](https://clickhouse.com/uploads/large_currency_f285001273.jpg)

本篇是「把数据导入 ClickHouse」系列的一部分：

- [把数据导入 ClickHouse 之一](https://clickhouse.com/blog/getting-data-into-clickhouse-part-1)
- [把数据导入 ClickHouse 之二：一次 JSON 绕路](https://clickhouse.com/blog/getting-data-into-clickhouse-part-2-json)

本文继续「把数据导入 ClickHouse」这个系列。在上一篇里，我们演示了[加载 Hacker News 数据集的基础操作](https://clickhouse.com/blog/getting-data-into-clickhouse-part-1)，又[绕了一小段路去看了看 JSON 的世界](https://clickhouse.com/blog/getting-data-into-clickhouse-part-2-json)。在本文中，我们继续探索把数据导入 ClickHouse 的各种方式，重点是用 Amazon S3 存储**既作为数据来源、又作为一个本身就可查询的数据仓库**。本文还会引入一个新的数据集：过去 20 年的外汇（"forex"）数据。它的 schema 简单得不能再简单，但在属性上很有用，也让我们可以探索[窗口函数](https://clickhouse.com/docs/en/sql-reference/window-functions/)。

Amazon S3（Amazon Simple Storage Service）是 AWS 提供的一项通过 Web 服务接口提供对象存储的服务。在过去 10 年里，它作为**数据存储层**（参见 [ClickHouse Cloud](https://clickhouse.cloud/signUp)）和**文件分发手段**都已经变得[几乎无处不在](https://www.zdnet.com/article/aws-s3-storage-now-holds-over-100-trillion-objects)。我们越来越多地遇到这样的 ClickHouse 用户：他们把 S3 当作数据湖，然后要么想把这些数据导入 ClickHouse，要么想就地查询这些数据。本文展示如何用 ClickHouse 实现这两种做法。

虽然我们的示例使用的是 [ClickHouse Cloud](https://clickhouse.cloud/signUp)，但这些做法同样适用于自管理实例，在任何一台中等配置的笔记本上都能跑。

## 一点外汇背景知识…

本文不是讲外汇交易的——那是个很复杂的话题，会涉及一些[复杂的策略](https://www.investopedia.com/advanced-forex-trading-concepts-4689675)！不过为了给后面的 ClickHouse 查询提供一些上下文、也为了让你对数据有个基本理解，我们简要解释一下核心概念。理解外汇交易并不是读懂本文技术部分的必要条件，但它有助于解释那些查询背后的动机。

外汇交易是把不同国家的货币两两相互交易，比如美元对欧元。任何货币交易都发生在一对货币之间。买入一个货币对涉及两方，比如交易者和经纪商。交易者可以用**计价货币**（quote）从经纪商那里买入**基础货币**（base），或者卖出**基础货币**换回**计价货币**。这个货币对以 X/Y 的形式报价，X 是基础货币，Y 是计价货币。例如下面这份 2022 年的样例数据展示了 EUR/USD（一个[主要货币对](https://www.vantagemarkets.com/education/types-of-forex-currency-pairs-majors-v-minors-v-exotic-v-currency-crosses/)）的 bid 与 ask 价格。

基于上述定义，**ask 报价**（或 ask 价格）表示经纪商愿意为它卖出的每一单位基础货币接受的计价货币价格，也就是它「要多少」。交易者以此开 BUY（多头）仓位。

**bid 报价**（或 bid/offer 价格）是经纪商愿意用计价货币买入（BID）基础货币的价格。交易者以此价格开 SELL（空头）仓位。

ask 报价永远高于 bid 报价。交易者买入这个货币对的价格永远高于他能卖回的价格。bid 与 ask 之间的差就是点差（spread），它实质上是经纪商的利润空间，也是机构赚钱的方式。

举例来说，看下面这份 2022 年 9 月 2 日来自 [forex.com](https://www.forex.com/en/forex-trading/eur-usd/) 的 EUR/USD 报价。

![eur_usd.png](https://clickhouse.com/uploads/eur_usd_c629e859e3.png)

## Pip 与 Tick

交易货币对时的最小计量单位是 Point in Price，简称 PiP。对大多数主要货币对来说这通常是[小数点后第 4 位](https://mytradingskills.com/what-is-tick-size)，某些情况下是第 2 位，比如涉及日元的货币对。货币对的价格通常再多记一位小数。注意点差也是以 pip 计量的。

[Tick 记录](https://www.valutrades.com/en/blog/pips-points-and-ticks-whats-the-difference)的是股票或商品价格发生一个预定幅度（或分数幅度）变化的时刻，也就是说，当价格向上或向下变动一个特定幅度（或分数幅度）时就产生一个 tick。在外汇中，当货币对的 bid 或 ask 价格变动一个 pip 时就会产生一个 tick。

## 数据

本文使用的数据集下载自 [www.histdata.com](http://www.histdata.com)。该数据集包含约 115 亿行/tick，解压后接近 600GB，共 66 个货币对。它覆盖 2000 年 5 月到 2022 年 8 月这段时间，但并非均匀分布——后面年份的 tick 数明显多于 2000 年，我们稍后会展示这一点。这更可能是数据可得性的因素而非市场活跃度，而且[数据采集本来就是「尽力而为」](https://www.histdata.com/)。因此，任何一种货币的行数很可能并不是交易活跃度的好指标。

我们为 ClickHouse 测试提供了一份清洗过的 tick 数据版本。希望获得更新版本数据或持续更新的用户，应查阅 [www.histdata.com](http://www.histdata.com)，它提供收费低廉的多种格式付费更新。

原始数据有几种变体，文档在[这里](https://www.histdata.com/f-a-q/data-files-detailed-specification/)。我们专门关注提供最高粒度级别的 Ascii tick 数据。本文中我们聚焦于使用清洗过的数据版本，跳过下载和准备步骤。感兴趣的读者可以看我们[这里](https://gist.github.com/gingerwizard/d8d94edede460289b591d30f67589439)记录的下载与清洗步骤。

我们处理后的数据包含 5 列，每行一个 tick，含毫秒级精度的时间、基础货币与计价货币的标识，以及 ask 和 bid 报价。

```csv
"datetime","bid","ask","base","quote"
"2022-01-02 17:03:54.650",1.1369,1.13776,"EUR","USD"
"2022-01-02 17:04:28.267",1.13689,1.13776,"EUR","USD"
"2022-01-02 17:05:07.458",1.13692,1.13776,"EUR","USD"
"2022-01-02 17:06:51.613",1.13668,1.1369,"EUR","USD"
```

需要强调的是，tick 数据并不代表真实的成交/兑换。每秒的成交/兑换笔数远高于「每秒几次」这个量级！它也没有记录成交价格，或实际兑换的货币数量（在源数据中逻辑上是 [0](https://www.histdata.com/f-a-q/)，因此被忽略）。它只是标记出该货币对的 bid 或 ask 价格变动了一个 pip 的时刻。

数据本身以两种格式分发：`zst` 压缩的 `csv` 和 parquet。每套数据每月/每年一个文件，各产生 269 个文件。这些数据集位于 S3 bucket `s3://datasets-documentation/forex/parquet/year_month` 和 `s3://datasets-documentation/forex/csv/year_month/` 下。

{{< figure src="/images/posts/clickhouse/blog-0499-getting-data-into-clickhouse-part-3-s3/01-flow.svg" caption="S3 的两条路：s3()/s3Cluster() 把 S3 当外部表就地扫，INSERT SELECT 把数据搬进 MergeTree 换取主键跳数——同一份数据、同一套 SQL，代价差 20–100 倍。" >}}

## 就地查询数据

![s3-01.png](https://clickhouse.com/uploads/s3_01_338d6d017d.png)

对于频繁访问的数据集，把它们加载进一个像 ClickHouse 这样的分析型数据库是好主意，这样你就能非常快地查询它。但对于不常使用的数据集，有时更有用的是把它们留在 S3 这样的「数据湖」里，同时具备就地跑即席分析查询的能力。在 AWS 生态里，用户可能熟悉 [Amazon Athena](https://aws.amazon.com/athena/) 这类技术，它提供了直接用标准 SQL 分析 Amazon S3 中数据的能力。但是，要查询结构化表里的数据，用户还得再用一个像 [Redshift](https://aws.amazon.com/redshift/) 这样的分析型数据仓库，并在两个工具之间来回切换。

ClickHouse 用一项技术同时解决了这两个需求，简化了使用方式，并让用户通过选择不同的函数来选取合适的做法。需要一个带有无与伦比查询速度的优化表格式？ClickHouse 提供了多种组织数据的方式（例如 [MergeTree 家族](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/)表引擎）来实现快速查询。需要就地查询数据？对于那些只需偶尔分析的数据集，ClickHouse 提供了直接用 [S3 表函数](https://clickhouse.com/docs/en/sql-reference/table-functions/s3/)这类函数查询 S3 外部表的能力，如下所示。

下面我们计算 2021 年每个货币对的 tick 数。注意我们可以用一个 glob 通配模式来限制文件。

```
SELECT
    base,
    quote,
    count() AS total
FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/forex/csv/year_month/2011*', 'CSVWithNames')
GROUP BY
    base,
    quote
LIMIT 10
FORMAT PrettyMonoBlock
┏━━━━━━┳━━━━━━━┳━━━━━━━━━━┓
┃ base ┃ quote ┃    total ┃
┡━━━━━━╇━━━━━━━╇━━━━━━━━━━┩
│ EUR  │ NOK   │  3088787 │
├──────┼───────┼──────────┤
│ USD  │ JPY   │  1920648 │
├──────┼───────┼──────────┤
│ USD  │ TRY   │  2442707 │
├──────┼───────┼──────────┤
│ XAU  │ USD   │ 10529876 │
├──────┼───────┼──────────┤
│ USD  │ CAD   │  3264491 │
├──────┼───────┼──────────┤
│ EUR  │ PLN   │  1840402 │
├──────┼───────┼──────────┤
│ EUR  │ AUD   │  8072459 │
├──────┼───────┼──────────┤
│ GRX  │ EUR   │  8558052 │
├──────┼───────┼──────────┤
│ CAD  │ JPY   │  5598892 │
├──────┼───────┼──────────┤
│ BCO  │ USD   │  5620577 │
└──────┴───────┴──────────┘

10 rows in set. Elapsed: 26.290 sec. Processed 423.26 million rows, 11.00 GB (16.10 million rows/s., 418.59 MB/s.)
```

Tick 数并不是市场活跃度的最佳指标。不过，交易最活跃的货币对会有[最高的流动性——在正常市场条件下](https://www.dailyfx.com/education/forex-trading-basics/forex-spread-trading-strategies-and-tips.html)，这通常表现为很低的点差。提醒一下，点差就是 ask 与 bid 价格之差。我们把整个数据集上所有货币对的这个值算一下。我们依赖 schema 推断，因此完全不指定 schema。

```
SELECT
    base,
    quote,
    avg(ask - bid) AS spread
FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/forex/csv/year_month/*.csv.zst', 'CSVWithNames')
GROUP BY
    base,
    quote
ORDER BY spread ASC
LIMIT 10

┌─base─┬─quote─┬─────────────────spread─┐
│ EUR  │ USD   │ 0.00009969029669160744 │
│ EUR  │ GBP   │ 0.00013673935811218818 │
│ AUD  │ USD   │ 0.00015432083736303172 │
│ NZD  │ USD   │  0.0001697723724941787 │
│ EUR  │ CHF   │  0.0001715531048879742 │
│ USD  │ CAD   │ 0.00017623255399539916 │
│ GBP  │ USD   │ 0.00019109680654318212 │
│ USD  │ SGD   │ 0.00021710273761740704 │
│ USD  │ CHF   │ 0.00021764358513112766 │
│ CAD  │ CHF   │  0.0002664969070414096 │
└──────┴───────┴────────────────────────┘

10 rows in set. Elapsed: 582.913 sec. Processed 11.58 billion rows, 509.59 GB (19.87 million rows/s., 874.21 MB/s.)
```

这个结果与最[热门的货币对](https://www.investopedia.com/top-6-most-tradable-currency-pairs-4773389)并不完全吻合，主要是因为有些货币的 pip 是两位小数。虽然这在整个数据集上可能不是一个现实场景的查询，但我们已经处理了 11.58 十亿行数据，在不到 10 分钟内拿到了结果，速度接近每秒 2000 万行。执行这条命令的用户可能会注意到我们的吞吐量在持续上升。这是数据的特性——后几个月的文件更大，因而能从并行化中获益更多。在尝试更有意思的查询之前，我们看看能不能做得更好。

## 加速

![s3-02.png](https://clickhouse.com/uploads/s3_02_97d3494282.png)

为了达到最优性能并利用机器所有资源，ClickHouse 会尽可能并行化工作，以流式方式处理文件。对 S3 而言，这意味着在查询被求值之前（求值同样尽可能并行）同时并行化**下载**和[文件解析](https://clickhouse.com/docs/en/operations/settings/settings/#input-format-parallel-parsing)——对技术兴趣更浓的读者，这里有一段[有意思的代码注释](https://github.com/ClickHouse/ClickHouse/blob/22.8/src/Processors/Formats/Impl/ParallelParsingInputFormat.h#L27)。默认情况下，大多数步骤会用到可用的核心数。

我们每个 [ClickHouse Cloud](https://clickhouse.cloud/signUp) 节点有 8 个核心。通过设置 [`max_download_threads`](https://clickhouse.com/docs/en/integrations/s3/s3-optimizing-performance/#using-threads)，我们提高第一阶段的并行度，并行下载更多文件——代价是更高的内存消耗。

```
SELECT
    base,
    quote,
    avg(ask - bid) AS spread
FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/forex/csv/year_month/*.csv.zst', 'CSVWithNames')
GROUP BY
    base,
    quote
ORDER BY spread ASC
LIMIT 10
SETTINGS max_download_threads = 12

// 为简洁起见省略结果

10 rows in set. Elapsed: 435.508 sec. Processed 11.58 billion rows, 509.59 GB (26.59 million rows/s., 1.17 GB/s.)
```

继续增加线程数不太可能带来性能收益，因为我们会遭遇更多切换开销和更差的数据访问模式。虽然这给查询带来了约 33% 的加速，但它也不是灵丹妙药——我们仍然受限于接收该查询的那一个节点。

![s3-03.png](https://clickhouse.com/uploads/s3_03_4e90e2e81a.png)

[ClickHouse Cloud](https://clickhouse.cloud/signUp) 是一个无服务器产品，负责计算的节点不止一个。理想情况下，我们会利用集群的所有资源来查询 S3，把工作分发到各个节点上。这可以通过简单使用 `s3Cluster` 函数并指定集群来实现（在 Cloud 的情况下就是 `default`）。

```
SELECT
    base,
    quote,
    avg(ask - bid) AS spread
FROM s3Cluster('default', 'https://datasets-documentation.s3.eu-west-3.amazonaws.com/forex/csv/year_month/*.csv.zst', 'CSVWithNames')
GROUP BY
    base,
    quote
ORDER BY spread ASC
LIMIT 10
SETTINGS max_download_threads = 12

// 为简洁起见省略结果

10 rows in set. Elapsed: 226.449 sec. Processed 11.58 billion rows, 509.59 GB (51.14 million rows/s., 2.25 GB/s.)
```

2 倍的加速表明我们的集群里有 2 个节点，而且至少初始阶段是线性扩展的——用一个简单查询就能确认：

```
SELECT *
FROM system.clusters
FORMAT Vertical

Query id: 280a41fc-3d4d-4539-9947-31e41e2cc4cf

Row 1:
──────
cluster:                 default
shard_num:               1
shard_weight:            1
replica_num:             1
host_name:               c-orange-kq-53-server-0.c-orange-kq-53-server-headless.ns-orange-kq-53.svc.cluster.local
host_address:            10.21.142.214
port:                    9000
is_local:                0
user:
default_database:
errors_count:            0
slowdowns_count:         0
estimated_recovery_time: 0

Row 2:
──────
cluster:                 default
shard_num:               1
shard_weight:            1
replica_num:             2
host_name:               c-orange-kq-53-server-1.c-orange-kq-53-server-headless.ns-orange-kq-53.svc.cluster.local
host_address:            10.21.101.87
port:                    9000
is_local:                1
user:
default_database:
errors_count:            0
slowdowns_count:         0
estimated_recovery_time: 0

2 rows in set. Elapsed: 0.001 sec.
```

进一步优化超出了本文的范围、留待以后，但通过利用集群的全部资源，我们已经能以每秒 5000 万行的速度查询超过 500GB 的数据。

> 💡 **译注**：`s3()` 换成 `s3Cluster()` 为什么几乎白拿 2 倍？因为在 `s3()` 下，文件列表的展开、下载、解析全都发生在**接收查询的那一个节点**上，其他节点即使在集群里也完全闲着；`s3Cluster()` 则把 glob 展开后的文件列表切分给各分片，每个节点只下载并解析自己那部分，`GROUP BY` 产生的局部聚合状态再汇总。这也解释了为什么加速比刚好等于副本数、而不是「核数」——瓶颈在文件级并行度上，而文件数（269 个）远多于节点数，所以切分没有出现长尾。

## 来个稍微有意思一点的

交易货币对时，交易者总是很在意点差扩大。它代表着最高的潜在成本，配合杠杆就可能引发[可怕的追加保证金通知](https://www.dailyfx.com/education/forex-trading-basics/what-is-margin-call-in-forex-trading.html)。点差的突然变化可能意味着灾难，通常与世界事件引发的波动和市场流动性不足有关。下面我们用[窗口函数](https://clickhouse.com/docs/en/sql-reference/window-functions/#clickhouse-specific-window-functions)找出 EUR/USD 货币对中点差最大的单日变化。这里我们出于示例目的使用 parquet 文件。注意这并不总是像用 csv 文件那样高效，因为 parquet 文件无法并行解析，会略微降低吞吐。

```
SELECT
    base,
    quote,
    day,
    spread - any(spread) OVER (PARTITION BY base, quote ORDER BY base ASC, quote ASC, day ASC ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS change
FROM
(
    SELECT
        base,
        quote,
        avg(ask - bid) AS spread,
        day
    FROM s3Cluster('default', 'https://datasets-documentation.s3.eu-west-3.amazonaws.com/forex/parquet/year_month/*.parquet')
    WHERE (base = 'EUR') AND (quote = 'USD')
    GROUP BY
        base,
        quote,
        toYYYYMMDD(datetime) AS day
    ORDER BY
        base ASC,
        quote ASC,
        day ASC
)
ORDER BY change DESC
LIMIT 5

┌─base─┬─quote─┬──────day─┬─────────────────change─┐
│ EUR  │ USD   │ 20010911 │  0.0008654604016672505 │
│ EUR  │ USD   │ 20201225 │ 0.00044359838480680655 │
│ EUR  │ USD   │ 20161225 │ 0.00022978220019175227 │
│ EUR  │ USD   │ 20081026 │ 0.00019250897043647882 │
│ EUR  │ USD   │ 20161009 │  0.0001777101378453994 │
└──────┴───────┴──────────┴────────────────────────┘

5 rows in set. Elapsed: 365.092 sec. Processed 11.58 billion rows, 613.82 GB (31.72 million rows/s., 1.68 GB/s.)
```

2001 年的 9 月 11 日那天波动剧烈是可以理解的，它是[现代史上最关键的转折点之一](https://en.wikipedia.org/wiki/September_11_attacks)。圣诞节看起来可能有点意外，但[市场通常在这个时期变得波动](https://www.poundsterlingforecast.com/2012/12/what-happens-to-exchange-rates-over-christmas-steve-eakins/)，因为成交量很低，导致点差扩大。2008 年那个数据点很可能与金融危机有关。

如果我们假设某一天的最后一个 ask 价格就是该货币对的收盘价（一个近似），就能看到任何货币对中变化最大的那些。用 [argMax](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/argmax/) 函数可以得到这个价格。下面我们聚焦 2010 年以来的 GBP——用 `LIMIT BY` 为每个货币对选出一个值。

```
WITH daily_change AS
    (
        SELECT
            base,
            quote,
            day,
            close,
            close - any(close) OVER (PARTITION BY base, quote ORDER BY base ASC, quote ASC, day ASC ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS change
        FROM
        (
            SELECT
                base,
                quote,
                day,
                argMax(ask, datetime) AS close
            FROM s3Cluster('default', 'https://datasets-documentation.s3.eu-west-3.amazonaws.com/forex/csv/year_month/20{1,2}*.csv.zst', 'CSVWithNames')
            WHERE (quote = 'GBP') OR (base = 'GBP')
            GROUP BY
                base,
                quote,
                toStartOfDay(datetime) AS day
            ORDER BY
                base ASC,
                quote ASC,
                day ASC
        )
        ORDER BY
            base ASC,
            quote ASC,
            day ASC
    )
SELECT base || '/' || quote as pair, day, round(close,3) as close, round(change,3) as change
FROM daily_change
WHERE day > '2016-01-02 00:00:00'
ORDER BY abs(change) DESC
LIMIT 1 BY
    base,
    quote
SETTINGS max_download_threads = 12

┌─pair────┬─────────────────day─┬────close─┬───change─┐
│ UKX/GBP │ 2020-03-15 00:00:00 │ 5218.507 │ -465.515 │
│ XAU/GBP │ 2016-06-23 00:00:00 │   994.92 │   139.81 │
│ GBP/JPY │ 2016-06-23 00:00:00 │  135.654 │  -19.225 │
│ GBP/NZD │ 2016-06-23 00:00:00 │     1.92 │   -0.141 │
│ GBP/CAD │ 2016-06-23 00:00:00 │    1.758 │   -0.138 │
│ GBP/USD │ 2016-06-23 00:00:00 │    1.345 │   -0.135 │
│ GBP/AUD │ 2016-06-23 00:00:00 │    1.833 │   -0.135 │
│ GBP/CHF │ 2016-06-23 00:00:00 │    1.312 │   -0.107 │
│ EUR/GBP │ 2016-06-23 00:00:00 │    0.817 │     0.05 │
└─────────┴─────────────────────┴──────────┴──────────┘

9 rows in set. Elapsed: 236.885 sec. Processed 10.88 billion rows, 478.74 GB (45.93 million rows/s., 2.02 GB/s.)
```

不出所料，英国脱欧公投那天[交易 GBP 相当刺激](https://www.theguardian.com/business/2016/jun/23/british-pound-given-boost-by-projected-remain-win-in-eu-referendum)！

我们的数据集里还包含追踪布伦特原油价格的 BCO/USD 货币对。石油与货币[本质上相互关联，一方的变化可能显著影响另一方](https://www.investopedia.com/articles/forex/092415/oil-currencies-understanding-their-correlation.asp)。这种相关性在 USD 货币对上更明显——计价货币所属经济体严重依赖原油出口。而那些与更多元化经济体相关联的货币，比如日元，通常相关性更松。我们可以用 ClickHouse 的[相关系数](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/corr/)函数来验证这个假设。下面的查询计算 NOK（挪威克朗）、CAD（加拿大元）和 JPY（日元）相对 BCO 价格的相关性。这些货币代表了各经济体对原油的不同依赖程度——挪威最依赖，日本最不依赖。注意我们的 glob 模式意味着只分析 2011 年之后的文件，那是 BCO 数据可用的最早日期。

```
SELECT
    corr(bco, cad),
    corr(bco, nok),
    corr(bco, jpy)
FROM
(
    SELECT
        day,
        anyIf(close, base = 'BCO') AS bco,
        anyIf(close, quote = 'CAD') AS cad,
        anyIf(close, quote = 'NOK') AS nok,
        anyIf(close, quote = 'JPY') AS jpy
    FROM
    (
        SELECT
            day,
            base,
            quote,
            argMax(ask, datetime) AS close
        FROM s3Cluster('default', 'https://datasets-documentation.s3.eu-west-3.amazonaws.com/forex/csv/year_month/20{1,2}{1,2}*.csv.zst', 'CSVWithNames')
        WHERE (datetime > '2011-01-01 00:00:00') AND (((base = 'USD') AND ((quote = 'CAD') OR (quote = 'NOK') OR (quote = 'JPY'))) OR (base = 'BCO'))
        GROUP BY
            toStartOfDay(datetime) AS day,
            quote,
            base
        ORDER BY
            day ASC,
            base ASC
    )
    GROUP BY day
    ORDER BY day ASC
)

┌─corr(bco, cad)─┬─corr(bco, nok)─┬─corr(bco, jpy)─┐
│    -0.82993394 │     -0.7567768 │    -0.55350846 │
└────────────────┴────────────────┴────────────────┘

1 row in set. Elapsed: 104.829 sec. Processed 3.39 billion rows, 149.33 GB (32.37 million rows/s., 1.42 GB/s.)
```

果然如预期，NOK 和 CAD 与油价紧密相关，而 BCO 的变化对 JPY 的影响则小得多。

我们本可以继续就地查询数据，但你可能已经注意到，这些查询耗时让任何分析都变得相当费时。要做更实时的分析，就需要把数据插入我们的 ClickHouse 节点。

## 用 S3 作为数据源

![s3-04.png](https://clickhouse.com/uploads/s3_04_db23ded956.png)

前面的查询都用 ClickHouse 的 S3 函数就地查询数据。这提供了灵活性，对即席分析很有用。我们所有 S3 查询的一个共同主题是：必须对整个数据集做一次线性扫描。除了通过命名来组织文件并用 glob 模式做限制，我们没有索引、也无法优化查询。

到某个阶段，用户会愿意支付额外的存储成本，通过把数据导入 ClickHouse 换取显著改善的查询性能（很可能还有生产力）。由于 ClickHouse 能高效压缩数据，随之而来的存储开销往往只是原始大小的一小部分。

为此，我们先建表，然后使用 `INSERT SELECT` 结构。

```
CREATE TABLE forex
(
    `datetime` DateTime64(3),
    `bid` Decimal(11, 5),
    `ask` Decimal(11, 5),
    `base` LowCardinality(String),
    `quote` LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY (base, quote, datetime)

INSERT INTO forex
SELECT *
FROM s3Cluster('default', 'https://datasets-documentation.s3.eu-west-3.amazonaws.com/forex/csv/year_month/*.csv.zst', 'CSVWithNames')
SETTINGS max_download_threads = 12, max_insert_threads = 8
```

注意我们这里的主键是为性能精心选择的。bid 和 ask 价格用 [Decimal(11, 5)](https://clickhouse.com/docs/en/sql-reference/data-types/decimal) 表示，足以表达我们需要的精度。为加速这次插入，我们使用了 [`max_insert_threads`](https://clickhouse.com/docs/en/operations/settings/settings/#settings-max-insert-threads) 设置，把它提到 8。用户应对这个设置保持谨慎，因为它会增加内存开销，还可能干扰集群的后台操作（merge）。`s3Cluster` 函数再次让我们能把工作分发到集群各节点。从 ClickHouse 22.8 版本开始，这种情况下查询和插入都[完全分布式执行](https://github.com/ClickHouse/ClickHouse/issues/34670)。用一个简单查询就能确认 ClickHouse 达到的压缩效果。如你所见，原始数据大小被显著缩减了。

```
SELECT
    table,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
    sum(data_compressed_bytes) / sum(data_uncompressed_bytes) AS compression_ratio
FROM system.columns
WHERE (database = currentDatabase()) AND (table = 'forex')
GROUP BY table
ORDER BY table ASC

┌─table─┬─compressed_size─┬─uncompressed_size─┬──compression_ratio─┐
│ forex │ 102.97 GiB      │ 280.52 GiB        │ 0.36706997621862225│
└───────┴─────────────────┴───────────────────┴────────────────────┘
```

> [在 SQL Playground 中运行这条查询](https://sql.clickhouse.com?query_id=6B6MXXER1XG8J2QVTY3NMA)

上面这种做法真正的威力在于可以**有选择地**插入数据。我们实际上可以对数据做切片和切块以便更快分析，只为关心的子集支付存储成本。上面那个 `SELECT` 语句很容易改造成只插入最近 10 年、以 USD 为基础货币的数据。假设我们有一个 schema 与上面完全相同的表 `forex_usd`。

```
INSERT INTO forex_usd SELECT *
FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/forex/csv/year_month/2012*.csv.zst', 'CSVWithNames')
WHERE (datetime > (now() - toIntervalYear(10))) AND (base = 'USD')

Ok.

0 rows in set. Elapsed: 32.980 sec. Processed 598.28 million rows, 31.71 GB (18.14 million rows/s., 961.47 MB/s.)

SELECT
    base,
    quote,
    min(datetime)
FROM forex_usd
GROUP BY
    base,
    quote

Query id: c9f9b88b-dbb7-41f8-8cb9-3c22cf9ced8c

┌─base─┬─quote─┬───────────min(datetime)─┐
│ USD  │ HUF   │ 2012-09-09 17:01:19.220 │
│ USD  │ NOK   │ 2012-09-09 17:01:26.783 │
│ USD  │ TRY   │ 2012-09-09 17:01:17.157 │
│ USD  │ DKK   │ 2012-09-09 17:01:05.813 │
│ USD  │ PLN   │ 2012-09-09 17:01:12.000 │
│ USD  │ MXN   │ 2012-09-09 17:01:08.563 │
│ USD  │ CZK   │ 2012-09-09 17:01:23.000 │
│ USD  │ SEK   │ 2012-09-09 17:01:06.843 │
│ USD  │ ZAR   │ 2012-09-09 17:01:19.907 │
│ USD  │ SGD   │ 2012-09-09 17:01:03.063 │
│ USD  │ JPY   │ 2012-09-09 17:00:13.220 │
│ USD  │ CAD   │ 2012-09-09 17:00:15.627 │
│ USD  │ HKD   │ 2012-09-09 17:01:17.500 │
│ USD  │ CHF   │ 2012-09-09 17:00:17.347 │
└──────┴───────┴─────────────────────────┘
```

> [在 SQL Playground 中运行这条查询](https://sql.clickhouse.com?query_id=NUJZCPYKAMVRNRMWCXZTSY)

## 实时分析

我们把之前的查询用一张加载了全量数据的 `MergeTree` 表重跑一遍，看性能提升有多可观：

首先，用我们的表而不是 `s3` 函数重跑那个计算 EUR/USD 高点差时段的查询。

```
SELECT
    base,
    quote,
    day,
    spread - any(spread) OVER (PARTITION BY base, quote ORDER BY base ASC, quote ASC, day ASC ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS change
FROM
(
    SELECT
        base,
        quote,
        avg(ask - bid) AS spread,
        day
    FROM forex
    WHERE (base = 'EUR') AND (quote = 'USD')
    GROUP BY
        base,
        quote,
        toYYYYMMDD(datetime) AS day
    ORDER BY
        base ASC,
        quote ASC,
        day ASC
)
ORDER BY change DESC
LIMIT 5 SETTINGS max_threads = 24

// 为简洁起见隐藏结果

5 rows in set. Elapsed: 2.257 sec. Processed 246.77 million rows, 4.44 GB (109.31 million rows/s., 1.97 GB/s.)
```

> [在 SQL Playground 中运行这条查询](https://sql.clickhouse.com?query_id=RKVF4YKRGPSSNGJ3DACN79)

3.5 秒，比 365 秒快 100 倍！注意我们的主键避免了全线性扫描，减少了处理的行数。

那评估涉及 GBP 的货币对大幅变动时段的查询呢？

```
WITH daily_change AS
    (
        SELECT
            base,
            quote,
            day,
            close,
            close - any(close) OVER (PARTITION BY base, quote ORDER BY base ASC, quote ASC, day ASC ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS change
        FROM
        (
            SELECT
                base,
                quote,
                day,
                argMax(ask, datetime) AS close
            FROM forex
            WHERE (quote = 'GBP') OR (base = 'GBP')
            GROUP BY
                base,
                quote,
                toStartOfDay(datetime) AS day
            ORDER BY
                base ASC,
                quote ASC,
                day ASC
        )
        ORDER BY
            base ASC,
            quote ASC,
            day ASC
    )
SELECT *
FROM daily_change
WHERE day > '2016-01-02 00:00:00'
ORDER BY abs(change) DESC
LIMIT 1 BY
    base,
    quote
SETTINGS max_threads = 24

// 为简洁起见隐藏结果

9 rows in set. Elapsed: 13.143 sec. Processed 2.12 billion rows, 29.71 GB (161.43 million rows/s., 2.26 GB/s.)
```

> [在 SQL Playground 中运行这条查询](https://sql.clickhouse.com?query_id=FELR1JPYR2UGMNEUC1MTRN)

由于约束更宽松，这次的加速没那么夸张，但仍然有 20 倍！

一般来说，我们的性能收益取决于主键和 schema 配置的有效程度。优化键和编码是个很大的话题，超出本文范围，但我们鼓励读者从这篇[指南](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-intro)开始探索。眼尖的读者会注意到我们还用了 `max_threads` 设置来提高查询的并行度。这个设置通常设为核数，但提高它可以在更高内存代价下改善某些查询。到某个点，CPU 上下文切换会抵消进一步的收益，最优值往往因查询而异。

## 该可视化了

识别趋势和相关性往往需要可视化表示。秒级而不是分钟级的响应时间，让可视化表示变得更可行。幸运的是，ClickHouse 还集成了许多流行的开源工具。下面我们用 Grafana 把三个货币对的价格与油价做对比可视化：CAD（加拿大元）、NOK（挪威克朗）和 JPY（日元）。

所有查询都采用这个形式：

```
SELECT
    day,
    argMax(ask, datetime) AS price
FROM forex
WHERE (datetime > '2010-01-01 00:00:00') AND (base = 'BCO') AND (quote = 'USD')
GROUP BY toStartOfDay(datetime) AS day
ORDER BY day ASC
```

> [在 SQL Playground 中运行这条查询](https://sql.clickhouse.com?query_id=QEB835S62CZDPVTOVPBUH9)

![bco.png](https://clickhouse.com/uploads/bco_39e7735987.png)

货币对的剧烈市场波动往往被视为[极佳的交易机会](https://www.valutrades.com/en/blog/the-best-volatility-indicators-to-use-in-your-forex-trading)。在外汇交易中，这被计算为每日价格变化的标准差，例如过去 30 天的。如果当日变化大于这个值，我们就进入了波动期，也就可能存在机会。我们把分析限定在 GBP/USD 上，并把它与价格一起画出来。

```
SELECT
    day,
    stddevPop(change) OVER (PARTITION BY base, quote ORDER BY day ASC ROWS BETWEEN 30 PRECEDING AND CURRENT ROW) AS volatility,
    if(abs(change) > volatility, 'true', 'false') AS volatile
FROM
(
    SELECT
        base,
        quote,
        day,
        close,
        close - any(close) OVER (PARTITION BY base, quote ORDER BY base ASC, quote ASC, day ASC ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS change
    FROM
    (
        SELECT
            base,
            quote,
            day,
            argMax(ask, datetime) AS close
        FROM forex
        WHERE (quote = 'USD') AND (base = 'GBP') AND (datetime > '2010-01-01 00:00:00')
        GROUP BY
            base,
            quote,
            toStartOfDay(datetime) AS day
        ORDER BY
            base ASC,
            quote ASC,
            day ASC
    )
    ORDER BY
        base ASC,
        quote ASC,
        day ASC
)
ORDER BY
    base ASC,
    quote ASC,
    day ASC
SETTINGS max_threads = 24
```

> [在 SQL Playground 中运行这条查询](https://sql.clickhouse.com?query_id=VHWZWZ4XWZTFP167AU9JAG)

![volatility.png](https://clickhouse.com/uploads/volatility_fe70752bc7.png)

很明显，市场在金融危机、英国脱欧以及新冠疫情的早期阶段都极为波动。

[K 线图](https://www.dailyfx.com/education/candlestick-patterns/forex-candlesticks.html)是外汇交易中常见的可视化手法。它用带影线的柱体展示开盘价、收盘价、最低价和最高价。K 线的颜色表示价格方向。如果收盘价高于开盘价，说明价格在向上走，K 线是绿色；如果 K 线是红色，说明收盘价低于开盘价。幸运的是，Grafana 支持 K 线图。下面我们用一个简单查询展示 GBP/USD 货币对的 K 线图。

![candlestick.png](https://clickhouse.com/uploads/candlestick_db5a0560a7.png)

[布林带](https://www.valutrades.com/en/blog/how-to-use-bollinger-bands-for-technical-analysis)可以提供一种跟踪趋势的简单手段，用于在窄时间点上做更细致的分析。它对过去 20 天取简单移动平均（SMA），并在均值两侧各跟踪一个标准差，最终可视化为一条简单移动平均线加上上轨和下轨。两条轨道之间的距离变大，说明该货币的市场波动加剧；距离变小则相反，意味着波动降低。

![bollinger.png](https://clickhouse.com/uploads/bollinger_8d88795100.png)

交易者用布林带与 K 线的交叉来判断买卖信号。更多细节见[这里](https://www.dailyfx.com/education/candlestick-patterns/forex-candlesticks.html)和[这里](https://www.dailyfx.com/education/candlestick-patterns/how-to-read-candlestick-charts.html)。不幸的是，Grafana 不允许把这两种可视化叠加，但希望它们能给你一些灵感。

## 小结

在这篇博客中，我们探索了用 ClickHouse 查询 S3 中的外汇数据，以应对即席查询需求——即用户不需要频繁访问某数据集，因而把这些数据存进 ClickHouse 的成本难以合理化。这种做法与另一种互补：把 S3 作为数据源、通过插入到表中来充分利用 ClickHouse 的全部能力做实时分析。最后，我们还让读者初步感受了一些与 ClickHouse 兼容的可视化工具，后续文章会结合我们的外汇数据集更多地使用它们。

---

## 总结

- **选择的标准是访问频率，不是数据量**。偶发即席分析留在 S3 用 `s3()`，零存储成本、只付扫描时间；每天要跑几十遍的仪表盘才值得导进来。文中同一份 115.8 亿行数据，就地查询 583 秒、导入后 2.3 秒——这个 100 倍的差距就是存储成本的标价。
- **S3 表函数没有任何索引，只剩一个调节旋钮：文件组织方式**。`year_month/2011*`、`20{1,2}{1,2}*.csv.zst` 这类 glob 是唯一能裁剪数据的手段，所以文件命名和分区策略必须在写 S3 时就想好，事后补不回来。
- **三个线程参数管三个不同阶段，别混用**：`max_download_threads` 管 S3 下载并行度（12 线程 +33%），`max_insert_threads` 管 `INSERT SELECT` 的写入并行度（会挤压后台 merge），`max_threads` 管查询执行的并行度（通常等于核数，再高会被上下文切换吃掉）。
- **`s3Cluster()` 的加速比约等于节点数**，因为并行单位是「文件」而不是「核」：269 个文件切给 2 个节点几乎是完美的均分。文件数远多于节点数时，这条路才有意义。
- **压缩带来的隐性折扣值得算清楚**：509.59 GB 的 csv.zst 导入后未压缩 280.52 GiB、压缩后 102.97 GiB，压缩比 0.367。也就是说「导入很贵」这个直觉对磁盘并不成立，真正贵的是把数据搬过网络那一次。
- **parquet 不总是更好的选择**。文中明确指出 parquet 文件无法并行解析，用 parquet 那几次查询吞吐都低于 csv；格式选择要看 ClickHouse 的解析器能不能并行，而不是看压缩率。
