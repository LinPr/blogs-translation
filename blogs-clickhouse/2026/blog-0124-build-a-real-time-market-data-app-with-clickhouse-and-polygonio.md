# 用 ClickHouse 与 Massive 构建一个实时行情数据应用

> 原文标题：Build a real-time market data app with ClickHouse and Massive
> 原文链接：https://clickhouse.com/blog/build-a-real-time-market-data-app-with-clickhouse-and-polygonio
> 发布日期：2026-09-07

---

## 核心要点

- Massive（原 Polygon.io）通过 WebSocket 提供 `T.`（成交）与 `Q.`（报价）两类频道，订阅前必须确认套餐真的包含 trades 与 quotes；只有 REST key 或只含聚合数据的套餐不够用。
- 两张表都用 `MergeTree`，排序键 `(sym, t - (t % 60000))`：先把同一只股票的事件聚到一起，再按 1 分钟分桶，正好匹配「按 symbol 聚合出图」的访问模式。
- 只有一个客户端推数据时，同步批量插入更合适：每 1000 行或每 2 秒 flush 一次，`async_insert` 设为 0，插入返回即代表 ClickHouse 已确认落盘。
- 最新价与涨跌幅用 `argMax(p, tuple(t, q))`、`argMin(p, tuple(t, q))` 以「时间戳 + 序号」定序，消掉同毫秒时间戳的歧义；但涨跌幅的基数是当日首笔入库成交价，不是官方开盘价或昨收。
- 需要固定窗口的 OHLCV 时，用 `AggregatingMergeTree` 目标表加物化视图在写入时预聚合，查询端用 `argMinMerge`、`sumMerge` 等组合函数，不必等后台合并完成。
- 用 `inserted_at - t` 监控「事件到入库」延迟，它包含了行情推送、客户端攒批、网络与入库的总耗时，并不等于数据库自身的延迟。

## 导读

实时 tick 数据是实时分析的典型场景：高频事件流、需要低延迟写入与查询，而且行情场景对延迟的容忍度远低于网页埋点或 IoT 指标——几秒钟的延迟就足以把一笔盈利交易变成亏损。这篇是 ClickHouse 官方的动手教程，用 Massive 的 WebSocket 拿美股逐笔成交与报价，用 ClickHouse 存与查，后端 Node.js、前端 React。文章从「tick 到底是什么」讲起，依次给出建表 DDL、批处理类、两条核心 SQL（实时行情表与 K 线图）、以及生产环境下的扩容、延迟监控与物化视图预聚合。读完你能拿到一套可直接跑的骨架，也能看清哪些地方是为了教程简化、上生产前必须补的。

---

实时 tick 数据应用是实时分析的经典例子。它和跟踪 Web 应用里的用户行为、监控 IoT 设备的指标一样，都涉及需要以低延迟写入、存储和查询的高频事件流。

在金融市场里，区别在于紧迫性。哪怕只延迟几秒钟，也可能把一笔盈利的交易变成亏损。每一笔成交和每一次报价更新都会产生一个新的 [tick](https://en.wikipedia.org/wiki/Tick_size)，而在多个标的上，每秒产生的 tick 数量可以达到数千个。

ClickHouse 非常适合这类负载。它能处理高频插入、基于时间的查询和低延迟查询。内置压缩有助于降低存储开销，即使每个标的上有数十亿行数据也是如此。物化视图可以在数据写入时完成预聚合或重新组织，从而在不额外增加处理层的前提下优化查询性能。

本文会带你走一遍如何用 [Massive](https://massive.com/)（原 Polygon.io）获取行情数据、用 ClickHouse 实时存储和查询 tick，来构建一个实时 tick 数据应用。后端用 Node.js，实时可视化用 React。开始吧。

## 什么是 tick？

![物化视图把 1 分钟 OHLCV 预先算好：写入时就聚合，查询只做状态合并](/images/posts/clickhouse/blog-0124-build-a-real-time-market-data-app-with-clickhouse-and-polygonio/02-mv.svg)


动手之前，先弄清 quote（报价）和 trade（成交）各是什么会有帮助。quote 表示市场参与者当前愿意买入或卖出某只证券的价格，具体包括最优买价（best bid，有人愿意出的最高价）和最优卖价（best ask，有人愿意接受的最低价）。随着新订单进入或退出市场，这两个价格会被持续更新。

| sym | bx  | bp     | bs | ax  | ap     | as | c | i      | t           | q        | z     | inserted_at   |
|-----|-----|--------|----|-----|--------|----|---|--------|-------------|----------|-------|----------------|
| SPY | 12  | 602.73 | 2  | 11  | 602.74 | 6  | 1 | [1,93] | 1749583478206 | 63152225 | NYSE  | 1749583479396 |

而 trade 是买方与卖方之间实际发生的交易。当有人接受当前的卖价或买价、订单被撮合并执行时，就产生了 trade。成交会记录执行价格、成交量和时间戳。

| sym | i              | x  | p      | s | c       | t            | q     | z    | trfi | trft | inserted_at     |
|-----|----------------|----|--------|---|---------|--------------|-------|------|------|------|------------------|
| SPY | 52983525034825 | 11 | 607.26 | 1 | [12,37] | 1750842255972 | 22126 | NYSE | 0    | 0    | 1750842257842    |

tick 数据通常来自两条流：一条是报价更新，另一条是成交执行。两者对理解市场行为都必不可少，但在分析与策略开发中承担的角色不同。

## 获取实时行情数据

现在我们知道要写入的是什么类型的数据了，接下来看看怎么拿到它。首先要找到并订阅一个股票行情 API。可选的有很多，我们为这个 demo 选的是 [Massive](https://massive.com/)。要挑一个明确包含股票 [trades](https://massive.com/docs/websocket/stocks/trades) 与 [quotes](https://massive.com/docs/websocket/stocks/quotes) 两类 WebSocket 频道的套餐。只有 REST API key、或者只含聚合数据的套餐是不够的。订阅之前先确认当前的频道权限（channel entitlements）。

[WebSockets](https://en.wikipedia.org/wiki/WebSocket) 对流式行情数据至关重要，因为它省掉了轮询 REST API 带来的延迟与开销。轮询意味着每次取数都要新建连接，而且两次调用之间可能漏掉 tick；WebSocket 则维持一条长连接，数据一产生就推送过来——这对毫秒必争的高频行情数据是关键。

用 [Massive](https://massive.com/) API 开始写入数据相当直接：连上 `/stocks` 端点，用 Massive API key 认证，然后开始处理消息即可。

下面这个独立的 Node.js 诊断脚本会先认证，认证成功后再订阅，并打印收到的事件。安装依赖、配置好 `.env` 之后，在示例目录里运行它。启动完整应用之前要先把它停掉；账户的连接数限制可能导致多个客户端无法共用同一条数据流。

```javascript
require("dotenv").config();
const WebSocket = require("ws");

if (!process.env.MASSIVE_API_KEY) throw new Error("Set MASSIVE_API_KEY in .env");
const symbols = (process.env.MASSIVE_SYMBOLS || "AAPL,MSFT,NVDA")
  .split(",").map((symbol) => symbol.trim()).filter(Boolean);
const ws = new WebSocket("wss://socket.massive.com/stocks");

ws.on("open", () => {
  ws.send(JSON.stringify({ action: "auth", params: process.env.MASSIVE_API_KEY }));
});
ws.on("message", (data) => {
  const payload = JSON.parse(data.toString());
  for (const row of payload) {
    if (row.ev === "status") {
      console.log(row.status, row.message);
      if (row.status === "auth_success") {
        ws.send(JSON.stringify({
          action: "subscribe",
          params: symbols.flatMap((symbol) => [`T.${symbol}`, `Q.${symbol}`]).join(","),
        }));
      } else if (row.status === "auth_failed") {
        ws.close();
      }
    } else if (row.ev === "T" || row.ev === "Q") {
      console.log(row);
    }
  }
});
ws.on("error", (error) => console.error(error.message));
process.on("SIGINT", () => ws.close());
```

## 把数据写入 ClickHouse

### 在 ClickHouse 中为 tick 数据建模

tick 数据建模起来相对简单，因为它只有两类事件：[trade](https://massive.com/docs/websocket/stocks/trades) 一种、[quote](https://massive.com/docs/websocket/stocks/quotes) 一种，各自带一小组以数值为主的字段。下面是创建两张表的 DDL。`t` 是以毫秒为单位的 SIP 时间戳，`q` 是每个标的各自的序号。condition 与 indicator 数组用 `UInt32`，因为取值可能超过 255。trade 的 schema 还保留了可选的 `ds`（以文本表示的小数成交量）与 `pt`（参与者时间戳）字段，缺失的可选字段走默认值。当前报价（quote size）以股为单位表示。示例里价格用 `Float64`，成交笔数 `s` 按整数求和；如果你的应用有需要，请改用合适的定点小数类型并处理小数成交量。

```sql
CREATE TABLE IF NOT EXISTS quotes
(
    `sym` LowCardinality(String),
    `bx` UInt8,
    `bp` Float64,
    `bs` UInt64,
    `ax` UInt8,
    `ap` Float64,
    `as` UInt64,
    `c` UInt8,
    `i` Array(UInt32),
    `t` UInt64,
    `q` UInt64,
    `z` Enum8('NYSE' = 1, 'AMEX' = 2, 'Nasdaq' = 3),
    `inserted_at` UInt64 DEFAULT toUnixTimestamp64Milli(now64())
)
ENGINE = MergeTree
ORDER BY (sym, t - (t % 60000));

CREATE TABLE IF NOT EXISTS trades
(
    `sym` LowCardinality(String),
    `i` String,
    `x` UInt8,
    `p` Float64,
    `s` UInt64,
    `ds` String DEFAULT '',
    `pt` UInt64 DEFAULT 0,
    `c` Array(UInt32),
    `t` UInt64,
    `q` UInt64,
    `z` Enum8('NYSE' = 1, 'AMEX' = 2, 'Nasdaq' = 3),
    `trfi` UInt64,
    `trft` UInt64,
    `inserted_at` UInt64 DEFAULT toUnixTimestamp64Milli(now64())
)
ENGINE = MergeTree
ORDER BY (sym, t - (t % 60000));
```

数据量会长得很快。

开发阶段先订阅一小串标的，测过吞吐之后再订阅全市场。选一个[有效的排序键](https://clickhouse.com/docs/best-practices/choosing-a-primary-key)对性能至关重要。在这个例子里，行先按 `sym`（股票代码）排序，把同一标的的所有事件归到一组；在每个标的组内部，再按 `t - (t % 60000)` 排序，形成 1 分钟的时间桶。这个方案在我们的场景里表现不错，因为我们是按 symbol 聚合数据来生成可视化的。分钟桶把时间相近的事件聚在一起，而查询仍然用原始时间戳与序号来确定事件顺序。排序键与过滤条件要针对你自己的负载做基准测试；单靠一个时间桶并不能保证每个查询都能高效裁剪。

> 💡 **译注**：为什么要把 `t - (t % 60000)` 写进排序键，而不是直接排 `t`？ClickHouse 的主键是稀疏索引，查询只有落在排序键前缀上才能跳过数据块。这里的第一前缀是 `sym`，所以「查某只股票 + 某段时间」能快速定位；而把时间量化成 1 分钟桶，会让同一分钟内、同一标的的行按写入顺序连续落盘，压缩率和按分钟聚合的扫描局部性都更好。原文也提醒了这种取整的代价：桶内顺序不等于事件顺序，真正的先后仍要回到 `(t, q)`。

### 写入策略

为这类应用设计写入管道有几种做法，比如引入 [Kafka](https://kafka.apache.org/) 这样的消息队列。但在可能的情况下，直接把握手用 WebSocket 连接收到的数据推进 ClickHouse、把系统做简单，往往更有利于压低延迟。

方案定了之后，下一步是选[合适的写入方式](https://clickhouse.com/docs/best-practices/selecting-an-insert-strategy)。ClickHouse 同时支持同步插入与异步插入。

同步写入时，数据先在客户端攒批再发送。[批大小](https://clickhouse.com/docs/optimize/bulk-inserts)要在内存占用、延迟和系统开销之间取平衡。批越大，插入请求越少、吞吐越高，但内存占用上升，单条记录的可见时间被推迟。批越小，内存压力越小，但会产生太多小的数据 part，给 ClickHouse 增加负担。

异步写入时，数据持续发给 ClickHouse，攒批在内部完成。收到的记录先写进内存缓冲区，再按可配置的阈值刷到存储。当客户端攒批不现实时——比如数据来自大量小客户端——这种方式就很有用。

在我们的场景里，同步写入更合适。因为只有一个客户端从 WebSocket API 推数据，攒批完全可以在客户端做，从而更好地控制性能与资源使用。

下面这个精简的批处理类展示了写入路径。创建一个 `TickBatcher`，把收到的 WebSocket 帧连同上面的认证处理一起交给它的 `handleMessage` 方法。在 `await close()` 之前要先停止接收消息。完整的示例还加上了有界并发插入、重连处理、关闭超时和指标。两者都用同步插入，因此成功就意味着 ClickHouse 已确认写入。

![行情数据链路：Massive 的 WebSocket 推送 T./Q. 帧，Node.js 侧攒批后以 JSONEachRow 同步写入 ClickHouse，再由浏览器查询接口取聚合结果绘图。](/images/posts/clickhouse/blog-0124-build-a-real-time-market-data-app-with-clickhouse-and-polygonio/01-flow.svg)

```javascript
const { createClient } = require("@clickhouse/client");

class TickBatcher {
  constructor() {
    this.client = createClient({
      url: process.env.CLICKHOUSE_URL || "http://localhost:8123",
      username: process.env.CLICKHOUSE_USERNAME || "default",
      password: process.env.CLICKHOUSE_PASSWORD || "",
      database: process.env.CLICKHOUSE_DATABASE || "default",
      compression: { request: true, response: true },
      clickhouse_settings: { async_insert: 0 },
    });
    this.batches = { trades: [], quotes: [] };
    this.flushing = { trades: false, quotes: false };
    this.failedRecords = 0;
    this.droppedRecords = 0;
    this.timer = setInterval(() => {
      void this.flushBatch("trades");
      void this.flushBatch("quotes");
    }, 2000);
  }

  handleMessage(data) {
    const payload = JSON.parse(data.toString());
    for (const { ev, ...fields } of payload) {
      const table = ev === "T" ? "trades" : ev === "Q" ? "quotes" : null;
      if (!table) continue;
      if (this.batches[table].length >= 10000) {
        this.droppedRecords++;
        continue;
      }
      this.batches[table].push(fields);
      if (this.batches[table].length >= 1000) void this.flushBatch(table);
    }
  }

  async flushBatch(table) {
    if (this.flushing[table]) return;
    this.flushing[table] = true;
    try {
      while (this.batches[table].length) {
        const values = this.batches[table].splice(0, 1000);
        try {
          await this.client.insert({ table, values, format: "JSONEachRow" });
        } catch (error) {
          this.failedRecords += values.length;
          console.error(`Insert failed for ${table}:`, error.message);
        }
      }
    } finally {
      this.flushing[table] = false;
    }
  }

  async close() {
    clearInterval(this.timer);
    while (Object.values(this.flushing).some(Boolean)) {
      await new Promise((resolve) => setTimeout(resolve, 10));
    }
    await Promise.all([this.flushBatch("trades"), this.flushBatch("quotes")]);
    await this.client.close();
  }
}
```

这个精简版把每张表的待写缓冲上限定为 10,000 条，并统计被丢弃和失败的记录数；它不会重试失败的写入。想要一条不丢的管道，得加上持久化缓冲、重放和去重。完整 demo 的规则是「满 1,000 行或每两秒」刷一次，最多并发四个插入。

### 可视化实时行情数据

数据存进 ClickHouse 之后，可视化层就好做了。真正的难点在于写对 SQL。下面看看怎么做。

我们聚焦两个关键可视化所需的查询。

第一个是一张实时刷新的表格，展示某只股票最新的交易数据。

![tick-table.png](https://clickhouse.com/uploads/tick_table_f21d502995.png)

做这张表，一个查询就够了：数据可以用 ClickHouse 强大的 SQL 查询语言和自定义函数直接格式化好。

```sql
with
{syms: Array(String)} as symbols,
toDate(now('America/New_York')) as curr_day,
trades_info as (
    select
        sym,
        argMax(p, tuple(t, q)) as last_price,
        round(((last_price - (argMin(p, tuple(t, q)))) / nullIf(argMin(p, tuple(t, q)), 0)) * 100, 2) as change_pct,
        sum(s) as total_volume,
        max(t) as latest_t
    from
        trades
    where
        toDate(fromUnixTimestamp64Milli(toInt64(t), 'America/New_York')) = curr_day
        and sym in symbols
    group by
        sym
    order by
        sym asc
),
quotes_info as (
    select
        sym,
        argMax(bp, tuple(t, q)) as bid,
        argMax(ap, tuple(t, q)) as ask,
        max(t) as latest_t
    from
        quotes
    where
        toDate(fromUnixTimestamp64Milli(toInt64(t), 'America/New_York')) = curr_day
        and sym in symbols
    group by
        sym
    order by
        sym asc
)
select
    t.sym as ticker,
    t.last_price as last,
    q.bid as bid,
    q.ask as ask,
    t.change_pct as change,
    t.total_volume as volume,
    toUnixTimestamp64Milli(now64()) - toInt64(greatest(t.latest_t, q.latest_t)) as latency
from
    trades_info as t
    left join quotes_info as q on t.sym = q.sym;
```

拆开看这个查询做了什么。

首先定义两个变量：`symbols` 存要分析的股票代码列表，`curr_day` 取纽约时区下的当天日期。

然后取成交数据，包括：

-   `last_price`：最近一笔成交价，用 `argMax(p, tuple(t, q))` 在毫秒时间戳相同时再用序号决出先后
-   `change_pct`：相对纽约日历日内首笔入库成交价的百分比变化，带除零保护。这不是官方开盘价，也不是昨收价。
-   `total_volume`：该日历日内入库的整数股成交量总和

接着取报价数据：

-   `bid`：最近的最优买价，用 `argMax(bp, tuple(t, q))`
-   `ask`：最近的最优卖价，用 `argMax(ap, tuple(t, q))`

最后把成交与报价结果 join 起来。额外的 `latency` 列报告的是最新收到事件距今多少毫秒，而不是只测数据库插入耗时。下表是示意性的历史数值。这个 demo 没有过滤成交条件（trade conditions）、没有处理撤单与更正、也没有重建交易所官方的 OHLCV 序列。

| ticker |   last   |  bid  |  ask   | change |  volume  |
|--------|----------|-------|--------|--------|----------|
| NVDA   | 151.2099 | 151.2 | 151.21 |  2.17  | 65269276 |

第二个要分析的可视化是 K 线图，展示某只股票的价格走势与成交量。

![tick-candlestick.png](https://clickhouse.com/uploads/tick_candlestick_d9e922fa60.png)

看看驱动这张图的 SQL。

```sql
select
toUnixTimestamp64Milli(toDateTime64(toStartOfInterval(fromUnixTimestamp64Milli(toInt64(t)), interval 2 minute), 3)) as x,
argMin(p, tuple(t, q)) as o,
max(p) as h,
min(p) as l,
argMax(p, tuple(t, q)) as c,
sum(s) as v
from trades
where x > toUnixTimestamp64Milli(now64() - interval 1 hour)
and sym = {sym: String}
group by x order by x asc;
```

这个查询把最近一小时按两分钟分桶，计算开盘、最高、最低、收盘与成交量。开盘与收盘用 `(t, q)` 解决时间戳相同的成交之间的先后。桶过滤条件会排除窗口起点处只覆盖了一部分的那个桶。

浏览器调用的是一个 Express 的命名查询端点；服务端只接受预先定义、带参数的 SQL。ClickHouse 凭据留在服务端，绝不放进 `NEXT_PUBLIC_` 变量。可视化我们用 [click-ui](https://github.com/ClickHouse/click-ui) 组件渲染表格，用 [Chart.js](https://www.chartjs.org/) 画 K 线。

## 扩容与实战建议

生产环境处理高频行情数据，光有一个快的数据库还不够。下面这些建议能帮你在数据量增长时保持系统的性能与可靠性。

### 扩容写入

面对多标的的 tick 级数据，持续吞吐很容易超过每秒数万条记录。

要应对这种情况，可以从几个方向入手：

-   使用[客户端攒批](https://clickhouse.com/docs/best-practices/selecting-an-insert-strategy#batch-inserts-if-synchronous)，插入批大小按系统的内存与延迟约束来调优。
-   使用[压缩](https://clickhouse.com/docs/best-practices/selecting-an-insert-strategy#use-compression)：压缩插入数据能减小网络传输的载荷，降低带宽占用并加快传输。
-   监控 ClickHouse 中产生的 part 数量，避免过多合并。这篇[博客](https://clickhouse.com/blog/monitoring-asynchronous-data-inserts-in-clickhouse#part-creations)讲的是异步插入，但其中关于 part 产生的部分对同步写入同样适用。你也可以用[高级监控面板](https://clickhouse.com/docs/operations/monitoring)来[监控](https://clickhouse.com/blog/common-issues-you-can-solve-using-advanced-monitoring-dashboards#unbatched-inserts)数据 part 的数量。
-   [Massive](https://massive.com/) 也给出了消费高吞吐数据的[性能建议](https://massive.com/docs/websocket/quickstart#performance-&-latency-considerations)。

### 监控写入延迟

前面说过，对金融应用而言数据越新越好，所以监控延迟是值得做的。

你可以很容易地算出并跟踪事件时间戳（tick 发生的时刻）与写入时间戳（落库的时刻）之间的差值。这个「事件到插入」的延迟包含了行情推送、客户端攒批、网络传输和数据库写入，它不是纯粹的数据库延迟。下面的查询统计最近一小时内每个标的的最新一笔成交的这个差值。用有符号运算可以避免时间戳意外倒序时发生无符号下溢。

```sql
SELECT
    sym,
    count() AS trade_count,
    argMax(toInt64(inserted_at) - toInt64(t), tuple(t, q)) AS ingest_latency_ms
FROM trades
WHERE t >= toUnixTimestamp64Milli(now64() - INTERVAL 1 HOUR)
GROUP BY sym
ORDER BY trade_count DESC
LIMIT 100;
```

把这个指标画到仪表盘上，能帮你尽早发现变慢。

### 用好物化视图

当你希望数据一到就预聚合时，[物化视图](https://clickhouse.com/docs/materialized-views)很有用。它能优化那些依赖按时间汇总的特定查询模式。典型例子是按固定间隔（比如 1 分钟窗口）计算金融数据的 [OHLCV](https://en.wikipedia.org/wiki/Open-high-low-close_chart)（开盘、最高、最低、收盘、成交量）指标。在写入时就生成这些聚合结果，查询时就能快速返回，而不必每次重算。

先建一张目标表存 1 分钟 OHLCV 聚合。用 `AggregatingMergeTree` 来合并聚合状态。排序键里要包含所有分组维度：这里是 symbol、tape 和分钟。开盘与收盘状态沿用和原始查询一致的 `(t, q)` 定序。

```sql
CREATE TABLE trades_1min_ohlcv
(
    `sym` LowCardinality(String),
    `z` Enum8('NYSE' = 1, 'AMEX' = 2, 'Nasdaq' = 3),
    `minute_bucket_ms` UInt64,
    `open_price_state` AggregateFunction(argMin, Float64, Tuple(UInt64, UInt64)),
    `high_price_state` AggregateFunction(max, Float64),
    `low_price_state` AggregateFunction(min, Float64),
    `close_price_state` AggregateFunction(argMax, Float64, Tuple(UInt64, UInt64)),
    `volume_state` AggregateFunction(sum, UInt64),
    `trade_count_state` AggregateFunction(count)
)
ENGINE = AggregatingMergeTree
ORDER BY (sym, z, minute_bucket_ms);
```

下一步是创建物化视图。

```sql
CREATE MATERIALIZED VIEW trades_1min_ohlcv_mv TO trades_1min_ohlcv
AS SELECT
    sym,
    z,
    intDiv(t, 60000) * 60000 AS minute_bucket_ms,
    argMinState(p, tuple(t, q)) AS open_price_state,
    maxState(p) AS high_price_state,
    minState(p) AS low_price_state,
    argMaxState(p, tuple(t, q)) AS close_price_state,
    sumState(s) AS volume_state,
    countState() AS trade_count_state
FROM trades
GROUP BY sym, z, minute_bucket_ms;
```

目标表和视图要在开始写入之前建好。视图只处理新插入的数据块，不会自动回填已有行。如果需要回填，请用协调好的 `INSERT ... SELECT`，并注意别把仍在写入的实时数据重复计一次。查询用 `-Merge` 系列函数来合并状态，即使后台合并还没跑完也能得到正确结果。

要查看数据，执行下面这个查询。

```sql
-- Query the table
SELECT
    sym,
    z,
    minute_bucket_ms,
    fromUnixTimestamp64Milli(toInt64(minute_bucket_ms)) as minute_timestamp,
    argMinMerge(open_price_state) AS open_price,
    maxMerge(high_price_state) AS high_price,
    minMerge(low_price_state) AS low_price,
    argMaxMerge(close_price_state) AS close_price,
    sumMerge(volume_state) AS volume,
    countMerge(trade_count_state) AS trade_count
FROM trades_1min_ohlcv
GROUP BY sym, z, minute_bucket_ms
ORDER BY sym, z, minute_bucket_ms;
```

## 跑起完整示例

[示例源码](https://github.com/ClickHouse/examples/tree/main/blog-examples/stock-data-demo)现在位于 `blog-examples/stock-data-demo` 下。需要 Node.js 22 或更新版本，以及一个已有的本地或 Cloud ClickHouse 数据库。

```bash
git clone https://github.com/ClickHouse/examples.git
cd examples/blog-examples/stock-data-demo
npm ci
cp env.example .env
# Set CLICKHOUSE_URL, CLICKHOUSE_USERNAME, CLICKHOUSE_PASSWORD,
# CLICKHOUSE_DATABASE, and MASSIVE_API_KEY in .env.
npm run setup
npm run build
npm start
```

打开 `http://localhost:34567/stocks/` 看图，或打开 `http://localhost:34567/admin` 控制写入。默认订阅 AAPL、MSFT 和 NVDA。改 `MASSIVE_SYMBOLS` 可以换标的；仪表盘上的自选列表不会改变上游订阅。服务端绑定在回环地址上，且 API 没有认证，公开暴露之前一定要加上访问控制。

如果你的 key 缺少所需频道，admin 页面会报告认证失败。另外，周末和节假日市场可能很清淡或直接休市。想在没有行情权限的情况下试仪表盘，就换一个独立的 ClickHouse 数据库、把 API key 留空，并在 `npm start` 之前跑一次 `npm run seed`。它会插入一批明确标注为合成的价格，时间戳落在最近三分钟内，不会去抓真实行情。等这些时间戳滑出图表窗口后，重跑一次 seed 即可。

[README](https://github.com/ClickHouse/examples/blob/main/blog-examples/stock-data-demo/README.md) 里覆盖了本地 ClickHouse 的搭建、开发模式、配置和验证。

## 结语

本文走了一遍如何用 Massive 取行情、用 ClickHouse 做快速写入与查询，来构建一个实时 tick 数据应用。我们讲了怎么流式接收并组织 tick 数据、怎么管理写入性能，以及怎么写出高效的查询与可视化。

在这个 GitHub [仓库](https://github.com/ClickHouse/examples/tree/main/blog-examples/stock-data-demo)里，你能找到一个用 React 做可视化的可运行示例。用它来摸索写入与查询的模式，然后针对生产应用补上可靠投递、重放、认证，以及按自身负载做的调优。

## 总结

- **建模先定排序键**。`ORDER BY (sym, t - (t % 60000))` 是围绕「按标的 + 时间聚合出图」这个访问模式设计的，不是通用最优解；换查询模式就要重新基准测试。
- **写入路径能简则简**。单客户端场景下，WebSocket 直接攒批推 ClickHouse 就够，Kafka 带来的额外复杂度在这个规模上不划算；但精简版批处理类会丢数据、不重试，上生产要补持久化缓冲与去重。
- **定序要靠 `(t, q)` 元组**。金融数据的毫秒时间戳不唯一，`argMax` / `argMin` 配合序号才能稳定取出「最新」与「最早」。
- **指标口径要标清**。示例里的涨跌幅基数是当日首笔入库成交价，`latency` 是事件到入库的端到端延迟，二者都不是交易所口径的官方指标。
- **预聚合用 `AggregatingMergeTree` + 物化视图**，查询端用 `-Merge` 组合函数即可在后台合并未完成时拿到正确结果；但视图只处理新插入的块，历史数据要单独回填。
- **延迟、part 数量、并发插入数**是这类系统的三个日常观测点，出问题通常先在这三处显形。
