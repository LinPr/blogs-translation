# 取代 HDB：用 ClickHouse 存储历史 tick 数据

> 原文标题：Replacing the HDB: ClickHouse for historical ticker data
> 原文链接：https://clickhouse.com/blog/historical-ticker-data
> 发布日期：2026-07-15
> 原文作者：Mark Needham

---

## 核心要点

- 用 Binance 公开归档数据实测：5 个最活跃的 USD-M 永续合约、1 个月数据，**3.73 亿条 trades + 19.97 亿条 quotes** 从 191 GiB 原始 CSV 压到 **10 GiB**，压缩比约 **19 倍**。
- 扩到 10 个月（2023-05 至 2024-03）：**162 亿行**压缩后占 **76 GiB**，在 ClickHouse Cloud 上按 $25.30/TB/月 计价，每月成本约 **1.88 美元**。
- 历史 tick 数据是换数据库**风险最低**的一层：不碰实盘交易链路、不需要微秒级延迟、负载模式清晰，因此适合先在这里验证。
- 交易台日常三类查询——**VWAP**、**OHLC 蜡烛**、**ASOF JOIN**——全部是标准 SQL，任何分析师都能读、能写、能改。
- 主键 `(symbol, ts)` 让索引真正生效：一条 60 秒窗口的 ASOF JOIN 只读了 `trades` 的 383,083 个 granule 中的 **4 个**、`quotes` 的 1,597,699 个中的 **13 个**，即约 **0.001%** 与 **0.0008%** 的数据。
- 压缩收益来自 tick 数据本身的四个特征：时间戳等间隔递增、价格缓慢漂移、symbol 基数极低、`trade_id` 单调递增——正好对上 `DoubleDelta`、`LowCardinality`、ZSTD 这类编码。

## 导读

这篇文章回答的是一个很具体的问题：历史行情库（HDB）这类"每天只有追加、查询总要带 symbol 和时间"的负载，该不该换成 ClickHouse。作者用 Binance 的公开归档跑了一遍完整流程——建表、摄入、算 VWAP、出 OHLC 蜡烛、用 ASOF JOIN 把成交和当时的盘口报价对齐——并在单机和 ClickHouse Cloud 上各做了一轮。结论是：压缩比约 19 倍、月存储成本不到 2 美元、16 亿行规模下查询延迟几乎不变。读完你能拿到可直接复用的建表语句、codec 选择理由，以及"为什么它不是万能的"这条边界。

---

在金融服务里，行情数据系统通常分成两层：实时层与历史层。

实时层负责实时流和当前交易日，服务那些需要在微秒内拿到答案的查询。而历史层是过去每一个交易日的持久归档，服务研究、回测、交易成本分析（TCA）和监管重建这类查询。

历史层同时也是试用新数据库**风险最低**的地方——它不碰实盘交易链路，不需要微秒级延迟，负载模式也清晰易懂（因此容易测试）。

本文我们从 Binance 的公开归档里加载真实的 tick 数据，展示 ClickHouse 如何以很低的成本存下它、以很快的速度查询它，并正确处理交易台真正在意的那些操作：VWAP、OHLC 蜡烛和 as-of join。

## 为什么用 ClickHouse 存历史 tick 数据？ {#why-clickhouse-for-historical-ticker-data}

在进入实操示例之前，先简单说一下为什么 ClickHouse 适合这类负载。归根到底就两点：它怎么存数据，以及你怎么查数据。

### 成本效率 {#cost-efficiency}

与逐条记录存储的行式数据库不同，ClickHouse 按列存储，同一列的值在磁盘上连续放在一起。对分析型负载来说，这对存储效率有重大影响。

把相似的数据放在相邻位置，就能施加压缩技术来减少它们占用的空间。例如：

* 当某一列基数很低时，字典编码（dictionary encoding）能省下大量空间。相比把同一个字符串存上几千次，我们只存一张去重值的字典，再为每一行存一个整数引用。
* 增量编码（delta encoding）对时间戳这类"相邻值单调递增且差值很小"的列非常有效。它不每次都存完整值，而是只存与前一个值的差。
* 游程编码（run-length encoding）把一串相同的相邻值替换成一个值加一个计数。

tick 数据往往压缩得特别好，因为它恰好具备这些性质：时间戳以很小且规律的步长递增、价格缓慢漂移、symbol 重复数百万次、trade ID 单调递增。

![Replacing HDB ClickHouse Diagram (1).jpg](https://clickhouse.com/uploads/Replacing_HDB_Click_House_Diagram_1_4f1038d953.jpg)

除了这些专门编码之外，把相似的值放在一起还会产生高度重复的字节模式，通用的压缩算法（如 ZSTD 和 LZ4）也能利用这一点。它们被施加到每一列上，以减少存储的数据量。

### 查询的可及性 {#query-accessibility}

考虑用 ClickHouse 存历史 tick 数据的第二个原因，是查询的容易程度。ClickHouse 使用 SQL——数据工程、分析和商业智能共同的语言。根据 2025 年 Stack Overflow 开发者调查，[58.6% 的开发者](https://survey.stackoverflow.co/2025/technology#most-popular-technologies)在使用它。

不需要学专门的查询语言，不需要从很小的人才池里招人，也不存在"每个问题都得排队找会写查询的人"这种瓶颈。下面的实操示例会体现这一点。

## 实操示例：用 ClickHouse 查询历史 tick 数据 {#a-worked-example-using-clickhouse-for-historical-ticker-data}

现在来看一个实操示例，展示如何用 ClickHouse 查询历史 tick 数据。
我们使用 [Binance 的公开行情归档](https://data.binance.vision/)——一个免费、可公开再分发的数据集，包含数十亿条记录。

{{< figure src="/images/posts/clickhouse/blog-0516-historical-ticker-data/01-flow.svg" caption="完整链路：ZIP 归档由 file() 直接读取并 INSERT 进 trades / quotes 两张 MergeTree 表，压缩与索引都在写入时一次完成，查询走标准 SQL。" >}}

### 在 clickhouse-local 上跑一个月数据 {#one-month-of-data-on-clickhouse-local}

我们先从一个你能在自己电脑上跑的例子开始——2024 年 1 月的 USD-M 永续合约，覆盖五个最活跃的 symbol：BTC、ETH、SOL、BNB 和 XRP。

这样我们就有了数亿笔成交和接近 20 亿条报价。你可以用这个脚本下载数据，它由 155 个 ZIP 文件组成，共 21 GB。

#### 成交（Trades） {#trades}

先从成交开始。一笔成交就是一次已执行的交易——买卖双方就价格达成一致、数量易手的那一刻。

每笔成交都有一个 symbol、一个时间戳（精确到毫秒），以及易手的价格和数量。此外还有成交的名义价值 `quote_qty`（价格 × 数量，单位 USDT）、一个唯一且单调递增的 trade ID，以及一个标记 `is_buyer_maker`，指明哪一方是主动方。

```sql
CREATE TABLE trades
(
    symbol     LowCardinality(String),
    ts         DateTime64(3) CODEC(DoubleDelta, ZSTD(1)),
    price      Decimal(12, 2)     CODEC(ZSTD(1)),
    qty        Decimal(16, 6)     CODEC(ZSTD(1)),
    quote_qty  Decimal(20, 6)     CODEC(ZSTD(1)),
    trade_id   UInt64 CODEC(DoubleDelta, ZSTD(1)),
    is_buyer_maker Boolean CODEC(ZSTD(1))
)
ENGINE = MergeTree
ORDER BY (symbol, ts);
```

接着把成交数据摄入表里：

```sql
INSERT INTO trades SELECT
    splitByChar('-', _file)[1] AS symbol,
    fromUnixTimestamp64Milli(time),
    price, qty, quote_qty, id, is_buyer_maker
FROM file('data/*-trades-*.zip :: *.csv', CSVWithNames);
```

你会注意到我们可以[直接查询归档文件](https://clickhouse.com/videos/querying-archive-files-with-clickhouse)——这个特性从 23.8 版起就在 ClickHouse 里了。摄入这批数据花了不到 90 秒：

```shell
373502424 rows in set. Elapsed: 81.706 sec. Processed 373.50 million rows, 19.38 GB (4.57 million rows/s., 237.17 MB/s.)
Peak memory usage: 226.02 MiB.
```

成交数据加载完之后，我们来算单日所有 symbol 的成交量加权平均价（VWAP）。

VWAP 是一项资产成交的平均价格，按各价位上的成交量加权。它是交易台上最常用的基准之一：基金拿它衡量执行质量，算法试图跟踪它，而回答"今天这项资产的公允价格是多少"时，标准答案就是它。

它的算法是把每笔成交的名义价值（`quote_qty`，即价格 × 数量）求和，再除以总成交量。下面这条查询里，我们按名义成交额（易手的金额）而不是按成交单位数给 symbol 排序：

```sql
WITH
    sum(quote_qty) AS raw_volume_usdt,
    sum(qty) AS raw_volume_base
SELECT
    symbol,
    round(sum(quote_qty) / sum(qty), 2) AS vwap,
    formatReadableQuantity(raw_volume_base) AS volume_base,
    formatReadableQuantity(raw_volume_usdt) AS volume_usdt,
    bar(raw_volume_usdt, 0, 13440000000, 20) AS chart
FROM trades
WHERE toDate(ts) = '2024-01-31'
GROUP BY symbol
ORDER BY raw_volume_usdt DESC;
```

```shell
┌─symbol──┬─────vwap─┬─volume_base─────┬─volume_usdt────┬─chart────────────────┐
│ BTCUSDT │ 42940.53 │ 313.07 thousand │ 13.44 billion  │ ████████████████████ │
│ ETHUSDT │   2314.4 │ 2.61 million    │ 6.04 billion   │ ████████▉            │
│ SOLUSDT │    99.82 │ 36.56 million   │ 3.65 billion   │ █████▍               │
│ XRPUSDT │      0.5 │ 1.47 billion    │ 740.63 million │ █                    │
│ BNBUSDT │   303.86 │ 883.20 thousand │ 268.37 million │ ▍                    │
└─────────┴──────────┴─────────────────┴────────────────┴──────────────────────┘

5 rows in set. Elapsed: 0.126 sec. Processed 12.36 million rows, 308.92 MB (97.74 million rows/s., 2.44 GB/s.)
Peak memory usage: 621.91 KiB.
```

从成交量（单位数）看，XRP 最活跃，但每一枚只值 0.50 美元，因此按成交金额只能排第四。BTC 的 134 亿美元远超其他，尽管它的成交单位数最少。

接下来，我们写一条查询，为某个 symbol 在某一天生成 OHLC（开盘、最高、最低、收盘）蜡烛。下面这条算的是比特币 2024 年 1 月 16 日每小时的数据：

```sql
SELECT toStartOfInterval(ts, INTERVAL 1 HOUR)::Time AS bucket,
       argMin(price, ts) AS open,
       max(price)        AS high,
       min(price)        AS low,
       argMax(price, ts) AS close,
       round(sum(qty), 2) AS volume
FROM trades
WHERE symbol = 'BTCUSDT' AND toDate(ts) = '2024-01-16'
GROUP BY bucket
ORDER BY bucket;
```

```shell
┌───bucket─┬────open─┬────high─┬─────low─┬───close─┬───volume─┐
│ 00:00:00 │   42515 │   42679 │ 42466.1 │ 42604.7 │  4807.99 │
│ 01:00:00 │ 42604.6 │ 42733.7 │ 42556.6 │ 42591.7 │  4728.84 │
│ 02:00:00 │ 42591.7 │ 42732.8 │   42552 │ 42702.1 │  5519.02 │
│ 03:00:00 │ 42702.1 │   42942 │ 42695.7 │ 42921.2 │  7032.13 │
│ 04:00:00 │ 42919.3 │   42945 │ 42759.9 │ 42805.2 │  5516.79 │
│ 05:00:00 │ 42805.2 │ 42932.5 │   42759 │ 42765.3 │  4148.77 │
│ 06:00:00 │ 42765.4 │ 42779.1 │ 42648.3 │ 42744.4 │  5399.94 │
│ 07:00:00 │ 42744.5 │ 42788.1 │ 42600.5 │   42788 │  4965.14 │
│ 08:00:00 │ 42788.5 │ 43029.7 │ 42718.8 │ 43021.5 │  8975.58 │
│ 09:00:00 │ 43021.5 │ 43164.9 │ 42899.6 │   42937 │ 12361.57 │
│ 10:00:00 │ 42937.1 │ 42969.1 │ 42850.1 │   42870 │   4996.4 │
│ 11:00:00 │   42870 │   42944 │ 42753.6 │ 42895.3 │  5799.53 │
│ 12:00:00 │ 42894.6 │   43170 │ 42854.7 │ 43160.1 │ 10657.02 │
│ 13:00:00 │ 43160.1 │ 43181.7 │ 42705.6 │ 42805.7 │ 13452.14 │
│ 14:00:00 │ 42805.6 │ 42954.9 │   42050 │ 42700.1 │ 55063.01 │
│ 15:00:00 │ 42700.1 │   43333 │ 42545.6 │ 43251.7 │ 42560.65 │
│ 16:00:00 │ 43250.6 │   43450 │ 43003.2 │ 43249.8 │ 24381.08 │
│ 17:00:00 │ 43249.8 │ 43249.8 │ 43027.6 │ 43046.6 │  8896.75 │
│ 18:00:00 │ 43051.4 │ 43159.9 │ 42825.5 │ 43008.8 │ 10532.47 │
│ 19:00:00 │ 43008.8 │ 43182.3 │ 42940.8 │ 43164.8 │  6539.24 │
│ 20:00:00 │ 43164.8 │ 43376.2 │ 43061.7 │ 43195.9 │    13191 │
│ 21:00:00 │ 43195.9 │   43589 │ 43181.6 │ 43427.5 │ 14845.85 │
│ 22:00:00 │ 43427.4 │ 43499.2 │   43200 │ 43208.6 │  6772.76 │
│ 23:00:00 │ 43208.6 │   43285 │ 43105.2 │   43133 │  6063.55 │
└──────────┴─────────┴─────────┴─────────┴─────────┴──────────┘

24 rows in set. Elapsed: 0.041 sec. Processed 3.62 million rows, 90.24 MB (87.39 million rows/s., 2.18 GB/s.)
Peak memory usage: 5.28 MiB.
```

下图是用 [plot.ly](http://plot.ly) 生成的可视化（[原图](https://clickhouse.com/uploads/btcusdt_candles_600822539a.html)）：

价格全天缓慢上行，从 42,515 美元开盘，收在 43,133 美元，日内涨幅 1.5%。

14:00 这一小时最值得注意。在这一小时里，价格短暂崩到 42,050 美元（比这一小时的起点低约 750 美元），然后收复。交易活动也异常猛烈：55,063 枚 BTC 易手，是常规小时成交量的 5 倍以上。

一波卖方把价格猛推下去，但足够的买方在同一小时内把它推了回来。我们看不到的是：在这一小时里，抛售最猛烈的时刻具体是什么时候。

这就是我们接下来要看的。下面这条查询找出 14:00 到 15:00 之间价格最低的那一分钟：

```sql
SELECT
    toStartOfMinute(ts)  AS minute, count() AS trades,
    round(min(price), 2) AS low, round(max(price), 2) AS high,
    round(sum(qty), 3)   AS volume
FROM trades
WHERE symbol = 'BTCUSDT'
  AND ts >= '2024-01-16 14:00:00'
  AND ts <  '2024-01-16 15:00:00'
GROUP BY minute
ORDER BY low ASC
LIMIT 10;
```

```shell
┌──────────────minute─┬─trades─┬─────low─┬────high─┬───volume─┐
│ 2024-01-16 14:44:00 │  17191 │   42050 │   42167 │  2494.94 │
│ 2024-01-16 14:45:00 │  16390 │ 42090.2 │ 42212.8 │ 2053.689 │
│ 2024-01-16 14:43:00 │  15723 │   42115 │ 42244.4 │ 1914.875 │
│ 2024-01-16 14:46:00 │  16682 │ 42143.2 │ 42275.2 │ 2163.598 │
│ 2024-01-16 14:42:00 │  18611 │   42152 │ 42273.4 │ 2241.841 │
│ 2024-01-16 14:47:00 │   9863 │   42175 │ 42278.6 │ 1106.466 │
│ 2024-01-16 14:48:00 │   6575 │ 42187.3 │ 42265.3 │  793.072 │
│ 2024-01-16 14:41:00 │  10948 │ 42243.2 │ 42341.2 │ 1268.806 │
│ 2024-01-16 14:40:00 │  15944 │ 42247.5 │ 42389.5 │ 1858.954 │
│ 2024-01-16 14:49:00 │   9880 │ 42256.9 │ 42321.9 │ 1225.524 │
└─────────────────────┴────────┴─────────┴─────────┴──────────┘

10 rows in set. Elapsed: 0.017 sec. Processed 524.29 thousand rows, 12.69 MB (30.45 million rows/s., 736.98 MB/s.)
Peak memory usage: 62.55 KiB.
```

抛售并非发生在某一瞬间——14:42 到 14:46 这五分钟都显示出沉重的交易活动和剧烈的价格波动，抛压在加剧之后逐渐缓和。但 14:44 看起来是最糟的时刻。价格触及整小时的最低点（42,050 美元），60 秒内有 2,494 枚 BTC 易手。

但只知道"什么时候"并不能让我们走得更远。小时级别的视角无法告诉我们"怎么发生的"：价格下跌是因为周围几乎没有买盘、每一笔卖出都把价格进一步压低？还是买卖双方都确实活跃，即便在压力下也把价格稳住了？

要回答这个问题，我们需要逐笔查看每笔成交，并把它与成交当时市场上的价格对齐。

#### 报价（Quotes） {#quotes}

`trades` 表记录的是实际发生了什么，而 `quotes` 表记录的是每一瞬间*可能*发生什么。每条记录捕获订单簿每一次变化时的最优买价（买方愿意支付的最高价）和最优卖价（卖方愿意接受的最低价）。

我们的表还会包含 `bid_qty`——有人想以最高价买入的数量，以及 `ask_qty`——有人想以最低价卖出的数量。`symbol` 和 `ts` 不言自明！`update_id` 是一个单调递增的整数。

每当最优买价或最优卖价发生变化（例如下单、撤单或成交），Binance 就会向 `quotes` 表添加一条新记录。

`quotes` 表的 schema 如下：

```sql
CREATE TABLE quotes
(
    symbol     LowCardinality(String),
    ts         DateTime64(3) CODEC(DoubleDelta, ZSTD(1)),
    bid_price  Decimal(12, 4)   CODEC(ZSTD(1)),
    bid_qty    Decimal(16, 3)   CODEC(ZSTD(1)),
    ask_price  Decimal(12, 4)   CODEC(ZSTD(1)),
    ask_qty    Decimal(16, 3)   CODEC(ZSTD(1)),
    update_id  UInt64 CODEC(DoubleDelta, ZSTD(1))
)
ENGINE = MergeTree
ORDER BY (symbol, ts);
```

我们可以用下面这条查询摄入数据：

```sql
INSERT INTO quotes SELECT
    splitByChar('-', _file)[1] AS symbol,
    fromUnixTimestamp64Milli(transaction_time),
    best_bid_price, best_bid_qty, best_ask_price, best_ask_qty, update_id
FROM file('data/*-bookTicker-*.zip :: *.csv', CSVWithNames);
```

摄入接近 20 亿条记录大约需要 8 分钟：

```shell
1997061823 rows in set. Elapsed: 509.946 sec. Processed 2.00 billion rows, 185.91 GB (3.92 million rows/s., 364.57 MB/s.)
Peak memory usage: 273.32 MiB.
```

现在报价已经加载好了，我们可以回到 2024 年 1 月 16 日 14:44 的成交活动上继续调查。

为了分析这段活动，我们用一个 `ASOF JOIN`——它把每笔成交匹配到"该笔成交发生那一刻可用的最近一条报价"。这告诉我们的不只是成交在什么价格发生，还包括在那个精确瞬间市场上挂的是什么价格。

这条查询把那一分钟窗口切成逐秒快照，显示每秒：成交笔数、价格区间、总成交量，以及平均滑点。

滑点衡量实际成交价偏离挂单价格多远——当一大波卖出淹没了可用买方，成交就开始以越来越差的价格执行，滑点随之飙升。一旦抛售缓和、买方回归，它又会降回去。

```sql
SELECT
    toStartOfSecond(t.ts) AS second, count() AS trades,
    round(min(t.price), 2) AS low, round(max(t.price), 2) AS high,
    round(sum(t.qty), 3) AS volume,
    round(avg(abs(t.price - (q.bid_price + q.ask_price) / 2)), 4) AS avg_slippage
FROM (
    SELECT ts, price, qty, symbol
    FROM trades
    WHERE symbol = 'BTCUSDT'
    AND ts >= '2024-01-16 14:44:00' AND ts < '2024-01-16 14:45:00'
) AS t
ASOF JOIN (
    SELECT ts, bid_price, ask_price, symbol
    FROM quotes
    WHERE symbol = 'BTCUSDT'
    AND ts >= '2024-01-16 14:44:00' AND ts < '2024-01-16 14:45:00'
) AS q
ON t.symbol = q.symbol AND t.ts >= q.ts
GROUP BY second
ORDER BY second;
```

```shell
┌──────────────────second─┬─trades─┬─────low─┬────high─┬──volume─┬─avg_slippage─┐
│ 2024-01-16 14:44:00.000 │    172 │ 42163.5 │   42167 │  94.074 │       0.1831 │
│ 2024-01-16 14:44:01.000 │    131 │ 42157.6 │ 42166.9 │  16.363 │       0.1912 │
│ 2024-01-16 14:44:02.000 │    557 │ 42138.3 │ 42157.7 │  44.769 │       0.2707 │
│ 2024-01-16 14:44:03.000 │    296 │   42135 │ 42147.2 │  37.372 │         0.81 │
│ 2024-01-16 14:44:04.000 │    190 │ 42135.5 │ 42149.7 │  18.159 │       0.3334 │
│ 2024-01-16 14:44:05.000 │    221 │ 42139.5 │ 42166.8 │  25.645 │       0.6104 │
│ 2024-01-16 14:44:06.000 │    136 │ 42155.5 │ 42166.8 │  10.639 │       0.1783 │
│ 2024-01-16 14:44:07.000 │     90 │   42147 │ 42155.5 │   5.536 │       0.2694 │
│ 2024-01-16 14:44:08.000 │    259 │   42136 │ 42150.4 │  20.764 │        0.873 │
│ 2024-01-16 14:44:09.000 │     83 │ 42146.6 │ 42152.1 │  10.873 │       0.2054 │
│ 2024-01-16 14:44:10.000 │    221 │   42135 │ 42146.7 │  32.567 │       0.6351 │
│ 2024-01-16 14:44:11.000 │    212 │ 42123.3 │ 42135.1 │  15.032 │       0.3255 │
│ 2024-01-16 14:44:12.000 │   1162 │   42106 │ 42138.8 │ 319.489 │        3.973 │
│ 2024-01-16 14:44:13.000 │   2529 │ 42055.2 │ 42116.2 │ 324.301 │       1.8386 │
│ 2024-01-16 14:44:14.000 │   1231 │ 42055.3 │ 42091.9 │ 170.522 │       1.9567 │
│ 2024-01-16 14:44:15.000 │   1990 │   42050 │ 42116.5 │ 304.494 │      13.0489 │
│ 2024-01-16 14:44:16.000 │    511 │   42071 │ 42092.1 │  57.994 │       1.3883 │
│ 2024-01-16 14:44:17.000 │    370 │ 42070.5 │ 42101.1 │  69.605 │       3.0209 │
│ 2024-01-16 14:44:18.000 │    240 │ 42094.2 │   42108 │  24.206 │         1.13 │
│ 2024-01-16 14:44:19.000 │    176 │ 42081.6 │   42095 │  19.469 │       1.3463 │
│ 2024-01-16 14:44:20.000 │    209 │ 42081.6 │   42100 │  19.652 │       0.8911 │
│ 2024-01-16 14:44:21.000 │    231 │ 42087.3 │ 42104.4 │  26.879 │        1.082 │
│ 2024-01-16 14:44:22.000 │     90 │ 42087.3 │ 42088.8 │   5.938 │       0.0767 │
│ 2024-01-16 14:44:23.000 │    235 │ 42089.5 │ 42100.1 │  26.002 │       1.7451 │
....
│ 2024-01-16 14:44:57.000 │    453 │   42095 │ 42114.4 │  56.588 │       2.7029 │
│ 2024-01-16 14:44:58.000 │    169 │ 42100.4 │   42110 │  13.492 │       0.6219 │
│ 2024-01-16 14:44:59.000 │    151 │ 42101.8 │ 42107.4 │   6.062 │       1.2255 │
└──────────────────second─┴─trades─┴─────low─┴────high─┴──volume─┴─avg_slippage─┘

60 rows in set. Elapsed: 0.053 sec. Processed 155.65 thousand rows, 2.36 MB (2.93 million rows/s., 44.38 MB/s.)
Peak memory usage: 1.92 MiB.
```

结果显示出这一分钟内的三个不同阶段，在可视化图上更容易看出来（[原图](https://clickhouse.com/uploads/slippage_chart_83d85cba2b.html)）：

**蓄势（00–11）。** 价格从这一分钟开盘的 42,167 美元一路跌到第 11 秒的 42,123 美元，但市场仍在正常运转。成交笔数不多（每秒 83–557 笔），成交量低，平均滑点在 0.18–0.87 美元。卖方掌控局面，但流动性还在。

**崩塌（12–15）。** 四秒之内，一切都变了。成交笔数爆炸——每秒 1,162、2,529、1,231、1,990 笔。成交量飙升到每秒 300 枚 BTC 以上。价格从 42,138 美元崩到 42,050 美元。而在第 15 秒，平均滑点冲到 13.05 美元——是半个 tick 基准的 260 倍。订单簿被扫干净了；买方不惜代价也要成交。

**恢复（16 之后）。** 市场崩得多快，稳得就有多快。到第 22 秒，滑点回到 0.08 美元。到第 30 秒，成交笔数恢复正常。价格稳定在 42,095–42,105 美元，并在这一分钟余下的时间里保持在那里。整个事件持续了 15 秒。

我们接下来可能会想深入查看其他分钟是否发生了类似的事情，但这个就留给读者当作练习了！

#### 占用的空间 {#amount-of-space-taken}

不过在你去探索之前，值得先知道这些数据究竟占多少空间。

一个月的原始 ZIP 文件占 21 GiB，解压之后总共是 191 GiB。我们可以跑下面这条查询，算出我们的每张表在 ClickHouse 里占多少空间：

```sql
SELECT table,
         formatReadableSize(sum(bytes_on_disk)) AS on_disk
FROM system.parts
WHERE active AND database = currentDatabase() AND table IN ('trades', 'quotes')
GROUP BY table;
```

```shell
┌─table──┬─on_disk───┐
│ quotes │ 7.85 GiB │
│ trades │ 2.06 GiB  │
└────────┴───────────┘
```

五个最活跃期货交易对一个月的成交与报价数据，压缩后在磁盘上占 10 GiB，而原始 CSV 文件是 191 GiB，约 19 倍压缩。

报价比成交压缩得更好，因为买卖价移动缓慢且可预测，编解码器能很好地利用这一点。

我们可以跑下面这条查询，算出 `trades` 表的逐列明细：

```sql
SELECT name,
       formatReadableSize(sum(data_compressed_bytes)) AS on_disk,
       round(sum(data_uncompressed_bytes)
           / sum(data_compressed_bytes), 1) AS ratio
FROM system.columns
WHERE database = currentDatabase()
  AND table = 'trades'
GROUP BY name
ORDER BY sum(data_compressed_bytes) DESC;
```

```shell
┌─name───────────┬─on_disk────┬─ratio─┐
│ quote_qty      │ 1.11 GiB   │     5 │
│ qty            │ 628.66 MiB │   4.5 │
│ ts             │ 175.32 MiB │  16.2 │
│ price          │ 115.87 MiB │  24.6 │
│ is_buyer_maker │ 32.06 MiB  │  11.1 │
│ trade_id       │ 9.75 MiB   │ 292.1 │
│ symbol         │ 1.70 MiB   │ 209.9 │
└────────────────┴────────────┴───────┘
```

ClickHouse 的各种 codec 把数据压缩得相当好。

`symbol` 只有五个唯一值，`LowCardinality` 很容易压缩它——它只存这五个值的字典，并把每行的字符串替换为一个整数引用。

时间戳有序且等间隔，`trade_id` 是单调递增的计数器，两者都适合 `DoubleDelta` 压缩。

压缩最差的两列是 `qty` 和 `quote_qty`，它们本质上是随机的，codec 帮不上什么忙。`quote_qty` 可以由 `qty` 和 `price` 算出来，所以如果想进一步压缩空间，我们可以考虑从这两列推导该列。

### 在 ClickHouse Cloud 上跑将近一年数据 {#almost-one-year-of-data-on-clickhouse-cloud}

现在把它扩到（差不多）一整年的数据，并且不再用我的笔记本，而是一个 1 副本、64 GiB 内存、16 vCPU 的 ClickHouse Cloud 服务。

我们加载 2023 年 5 月到 2024 年 3 月的数据。本想做满一整年，但 quotes 数据在 2024 年 3 月之后就不再发布了。

10 个月的 ZIP 文件占 162 GiB，按我们在本地文件解压时看到的 9 倍系数推算，未压缩约 1.46 TB。

我们有一个脚本用 Python 客户端逐日、逐 symbol 加载数据。加载 trades 用了 886 秒，加载 quotes 用了 1,972 秒，并行跑 16 条 insert 语句。

数据加载完之后，我们可以跑下面这条查询，看看有多少数据、占多少空间：

```sql
SELECT table, sum(rows) AS rows,
       formatReadableSize(sum(bytes_on_disk)) AS on_disk
FROM system.parts
WHERE active AND table IN ('trades', 'quotes')
GROUP BY table;
```

```shell
┌─table──┬────────rows─┬─on_disk───┐
│ quotes │ 13062612165 │ 58.20 GiB │
│ trades │  3131315443 │ 18.61 GiB │
└────────┴─────────────┴───────────┘
```

五个最活跃加密期货交易对 10 个月的 tick 数据总共 162 亿行，压缩后占 76 GiB 空间。同样约为原始 CSV 文件空间的 19 倍压缩。

ClickHouse Cloud 的存储[按](https://clickhouse.com/pricing) 1 TB/月 25.30 美元计价，所以我们这 10 个月的 tick 数据每月成本 3.29 美元。

> 25.30 美元 × (133 / 1024) = 25.30 美元 × 0.07421875 = 1.88 美元/月

> 💡 **译注**：原文这里前后给了两个不同的月成本数字（正文 3.29 美元、算式 1.88 美元），按 76 GiB ≈ 0.0742 TB 计算，1.88 美元才是与压缩后体积自洽的那个。真正值得记住的不是小数点后的差别，而是"把 162 亿行 tick 数据放在对象存储上，月成本是个位数的美元"这个量级——历史行情库的成本瓶颈从来不在存储，而在查询延迟和运维复杂度。

我们本地跑的那些查询，在数据集大得多的情况下耗时大致相同，因为它们能用主键索引把无关数据过滤掉。

看第一条 `JOIN ASOF` 查询的执行计划，就能理解这一点：

```shell
┌─explain─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ Expression ((Project names + (Before ORDER BY + Projection) [lifted up part]))                                                              │
│   Sorting (Sorting for ORDER BY)                                                                                                            │
│     Expression ((Before ORDER BY + Projection))                                                                                             │
│       Aggregating                                                                                                                           │
│         Expression (Before GROUP BY)                                                                                                        │
│           Expression (Post Join Actions)                                                                                                    │
│             Join (JOIN FillRightFirst)                                                                                                      │
│               Expression (Left Pre Join Actions)                                                                                            │
│                 Expression ((Change column names to column identifiers + (Project names + Projection)))                                     │
│                   Expression ((WHERE + Change column names to column identifiers))                                                          │
│                     ReadFromMergeTree (default.trades)                                                                                      │
│                     Indexes:                                                                                                                │
│                       PrimaryKey                                                                                                            │
│                         Keys:                                                                                                               │
│                           symbol                                                                                                            │
│                           ts                                                                                                                │
│                         Condition: and((ts in (-Inf, '1705416300')), and((ts in ['1705416240', +Inf)), (symbol in ['BTCUSDT', 'BTCUSDT']))) │
│                         Parts: 2/3                                                                                                          │
│                         Granules: 4/383083                                                                                                  │
│                         Search Algorithm: binary search                                                                                     │
│                       Ranges: 2                                                                                                             │
│               Expression (Right Pre Join Actions)                                                                                           │
│                 Expression ((Change column names to column identifiers + (Project names + Projection)))                                     │
│                   Expression ((WHERE + Change column names to column identifiers))                                                          │
│                     ReadFromMergeTree (default.quotes)                                                                                      │
│                     Indexes:                                                                                                                │
│                       PrimaryKey                                                                                                            │
│                         Keys:                                                                                                               │
│                           symbol                                                                                                            │
│                           ts                                                                                                                │
│                         Condition: and((ts in (-Inf, '1705416300')), and((ts in ['1705416240', +Inf)), (symbol in ['BTCUSDT', 'BTCUSDT']))) │
│                         Parts: 9/9                                                                                                          │
│                         Granules: 13/1597699                                                                                                │
│                         Search Algorithm: binary search                                                                                     │
│                       Ranges: 9                                                                                                             │
└─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

第 20 行和第 34 行是要看的地方。第 20 行，查询引擎只读了 `trades` 的 383,083 个 granule 中的 4 个；第 34 行，只读了 1,597,699 个 `quotes` granule 中的 13 个。

每个 granule 有 8,192 行，所以我们只需要读取 `trades` 表约 33,000 行（0.001%）、`quotes` 表约 106,000 行（0.0008%）。

上面几行的条件说明了它怎么知道该读哪些 granule：

> `Condition: and((ts in (-Inf, '1705416300')), and((ts in ['1705416240', +Inf)), (symbol in ['BTCUSDT', 'BTCUSDT'])))`

主键 `(symbol, ts)` 在磁盘上是有序的。ClickHouse 在稀疏索引上做二分查找，精确定位哪些 granule 包含 `symbol = BTCUSDT` 且 ts 落在 60 秒窗口内的数据，跳过其他所有内容。

## 小结 {#in-summary}

希望你现在同意：ClickHouse 处理历史 tick 数据相当称手！

五个最活跃期货交易对 10 个月的成交与报价，即 162 亿行，压缩后在磁盘上占 76 GiB，在 ClickHouse Cloud 上每月成本 1.88 美元。让这一切成为可能的 codec，是照着 tick 数据的结构调过的：有序的时间戳、缓慢漂移的价格、低基数的 symbol。

而分析就是 SQL。交易台每天跑的那些操作（VWAP、OHLC 蜡烛、as-of join）全都是标准查询，任何分析师都能读、能写、能扩展。

处理 162 亿行的数据集并不改变这些查询的延迟。因为每条查询都按 symbol 和时间过滤，主键在读取第一行之前就跳过了绝大部分数据。

不按这两个维度过滤的查询会扫描更多数据，但对典型的 tick 数据负载——"这个 symbol，在这个时间范围内"——索引做的事正好是你想要的。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1325-get-started-today-sign-up&utm_blogctaid=1325)

---

## 总结

- **压缩靠的是数据结构，不是黑魔法**：`symbol` 用 `LowCardinality`（压缩比 209.9）、`ts` 与 `trade_id` 用 `DoubleDelta`（16.2 与 292.1）、`price` 用 ZSTD（24.6）；真正压不动的是 `qty`、`quote_qty` 这种近似随机的列，这类列更应该考虑"算出来"而不是"存下来"。
- **主键选择决定一切**：`ORDER BY (symbol, ts)` 让"某 symbol + 某时间窗"的查询直接二分定位到 granule，16 亿行规模下仍只读 0.001% 的数据；反过来，不带 symbol 和时间条件的查询就得全表扫描。
- **ASOF JOIN 是行情分析的杀手级操作**：它把每笔成交绑到"成交瞬间最近的一条盘口快照"，从而算出滑点，进而区分"流动性枯竭型下跌"与"买卖双方博弈型下跌"——这是 OHLC 蜡烛永远看不到的维度。
- **适用范围**：历史层是换库的最佳起点（不碰实盘、不需微秒延迟、负载可复现），但实时层仍然需要另一套系统；本文的例子刻意不涉及撮合或实盘风控。
- **成本量级参考**：162 亿行 / 76 GiB / 约 1.88 美元每月，这个数字足以说服交易台把历史行情从专用 HDB 迁到通用分析库上。
- 一句话：tick 数据是"天生适合列存"的教科书案例——有序、低基数、缓慢漂移，剩下的只是把主键选对。
