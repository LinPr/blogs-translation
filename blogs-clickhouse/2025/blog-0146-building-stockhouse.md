# 构建 StockHouse：用 ClickHouse 做实时行情分析

> 原文标题：Building StockHouse: Real-time market analytics with ClickHouse
> 原文链接：https://clickhouse.com/blog/building-stockhouse
> 发布日期：2025-11-13
> 原文作者：Lionel Palacin

---

## 核心要点

- StockHouse 是一个完整可跑的演示应用，用 [ClickHouse](https://clickhouse.com) + [Massive](https://massive.com) 的 WebSocket 行情流 + [Perspective](https://perspective.finos.org) 前端，打通「接入—存储—预聚合—可视化」全链路，线上版在 stockhouse.clickhouse.com。
- 写入侧用 Go 写 ingester，走 ClickHouse 的 **Native 接口**（二进制列式格式），官方 input format 基准测试与 Netflix 的 PB 级日志管线都选了它，可稳定压入每秒数百万行。
- 查询结果以 **Arrow 格式**直接从 ClickHouse 流到浏览器，与 Perspective 原生的 Apache Arrow 支持对接，省掉 JSON 解析；Perspective 引擎由 C++ 编译成 WebAssembly，聚合与透视在主线程之外算。
- 用 `agg_crypto_trades_daily` 这类目标表 + 物化视图在**写入时**做预聚合，聚合状态存 `AggregateFunction(argMin/argMax/sum/max)`，查询侧用 `argMaxMerge`/`sumMerge` 合并，把每日行情查询压到几毫秒。
- 前端与 ClickHouse 之间加一层 Node.js 后端维持**连接池**，避免每条查询都新建会话——实时看板里几条查询的毫秒级开销会累积成可见延迟。

## 导读

金融行情是实时分析的极端测试场景：报价每秒刷新上千次、单笔成交以毫秒计，传统系统在每秒数百万条小更新面前很容易落后。这篇文章逐层拆解 StockHouse 这个演示应用的技术选型——为什么写入用 Go + Native 接口、为什么可视化选 Perspective、Arrow 零拷贝在这里省掉了什么、以及物化视图预聚合如何把看板的查询时间压到毫秒级。读完你会得到一份可直接照着搭的实时分析参考架构，以及每个环节「为什么这么选」的理由。

---

金融数据从不停歇。价格上下跳动，成交在毫秒内完成，报价每秒更新数千次。把这股数据流接住并实时变成可用的东西，是个很硬的工程问题——但工具选对了，它就变得可行。

StockHouse 是一个完整的演示，展示如何用 [ClickHouse](https://clickhouse.com)、[Massive](https://massive.com) 和 [Perspective](https://perspective.finos.org) 搭一个流式行情分析应用。

你可以在 [stockhouse.clickhouse.com](https://stockhouse.clickhouse.com) 体验线上版本。

![stockhouse-landing.png](https://clickhouse.com/uploads/stockhouse_landing_3195032938.png)

StockHouse 从 Massive 的 WebSocket API 接入实时行情，把数据高效地存进 ClickHouse，再在一个毫秒级刷新的 Web 看板里可视化。目标是演示如何端到端地处理高频、高吞吐的数据：接入、存储、聚合、实时可视化。

## 为什么要做它

行情数据是实时分析的完美测试用例。它快、连续、永远在变。传统系统被要求每秒处理数百万条微小更新时，往往会跟不上。

ClickHouse 就是为这类负载设计的：写入快、查询延迟低、对时序数据的压缩效率高。

StockHouse 把这些能力演示出来：

-   从 Massive 的实时股票与加密货币行情流做**流式接入**
-   **高效的时序 schema**，针对插入与查询双向优化
-   用 ClickHouse 物化视图做**低延迟分析**
-   **交互式可视化**，更新速度跟得上数据到达速度

这套系统简单到能在本地跑起来，又强大到能撑住每秒数百万事件。对任何要做交易看板、分析工具或可观测性系统的人来说，它是个扎实的起点。

## 架构总览

StockHouse 由五个组件构成，串成一条直白的流式管线：

1.  **数据源** —— Massive 的 WebSocket API 推送实时股票与加密行情。
2.  **Ingester** —— 一个 Go 服务，消费数据流并写入 ClickHouse。
3.  **数据库** —— 针对实时分析优化的 ClickHouse 表与物化视图。
4.  **后端** —— 一个 Node.js API，高效地把前端接到 ClickHouse。
5. **前端** —— 由 Perspective 驱动、负责高性能图表的 Vue.js 看板。

![stockhouse-diagram.jpg](https://clickhouse.com/uploads/stockhouse_diagram_e38424f51f.jpg)

下面看这套设计背后的几个关键技术决策。

{{< figure src="/images/posts/clickhouse/blog-0146-building-stockhouse/01-flow.svg" caption="StockHouse 的五段式管线：Massive 推 WebSocket 行情，Go ingester 以 Native 二进制格式批量写入，ClickHouse 用物化视图在写入时预聚合并以 Arrow 返回结果，Node.js 连接池承接查询，Perspective 在 WebAssembly 里渲染。" >}}

## 用 Go 写 ingester

接入层用 Go 写，为的是在高事件率下把 CPU 与内存占用压住。Go 的并发模型（goroutine 与 channel）让 ingester 可以并行处理多条 WebSocket 流而不互相阻塞。

它走的是 ClickHouse 的 Native 接口，按数据库的二进制列式格式发送数据。这减少了反序列化开销，写入吞吐最高——[ClickHouse 输入格式横评](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#support-matrix)已经确认了这一点。Netflix 在搭自己的接入管线时也[得出了同样的结论](https://clickhouse.com/blog/netflix-petabyte-scale-logging#optimization-2-hub---serialization)。

实践中，这让 ingester 能把每秒数百万行推入 ClickHouse，同时保持低延迟与可预测的资源占用。

每条记录（成交、报价或加密 tick）在插入前都会被攒批，在吞吐与新鲜度之间取平衡。结果是一条能持续接住稳定数据洪流而不落后的流式管线。

> 💡 **译注**：为什么 Native 接口能比 JSON/CSV 快出一个量级？因为 ClickHouse 的列式存储文件本身就是按列切分、按块（block）组织的二进制结构，Native 格式几乎把内存里的 block 原样搬进存储，服务端不需要逐字段解析文本、推断类型、再重新组装列向量。反序列化是整个写入链路上最容易被忽略的成本——JSONEachRow 在高吞吐下的 CPU 大头往往就在 parse 上，而不是磁盘 IO。代价是 Native 格式不通用、不可读，只适合自己掌控两端的内部管线；对第三方投递日志的场景，还是得用 JSON 或 RowBinary 之类的折中。

## 用 Perspective 做实时可视化

前端侧，StockHouse 用 [Perspective](https://perspective.finos.org)——一个最初由 J.P. Morgan 开发、后来经 FINOS 社区开源的 visualization 库。它是为金融 tick 这类规模大、持续更新的数据集设计的。这不是我们[第一次](https://clickhouse.com/blog/streaming-real-time-visualizations-clickhouse-apache-arrow-perpsective)介绍 Perspective，我们会看中为性能而生的工具并不意外。

Perspective 的核心引擎用 C++ 写、编译成 WebAssembly，所以大部分计算（聚合、透视、过滤）发生在主线程之外。哪怕每秒涌进数千条更新，UI 依然保持响应。

一个关键优势是它原生支持 [Apache Arrow](https://perspective-dev.github.io/guide/explanation/table/loading_data.html?highlight=arrow#apache-arrow)——一种用于内存数据交换的高性能列式格式。

ClickHouse 同样支持[把 Arrow 作为输出格式](https://clickhouse.com/docs/interfaces/formats/Arrow)，这意味着查询结果可以以二进制、零拷贝的形式从 ClickHouse 直接流到浏览器。这省掉了 JSON 解析开销，让数据库与可视化层之间的数据传输极其高效。

实践中，StockHouse 看板可以从 ClickHouse 拉到实时数据、直接喂给 Perspective、立刻渲染出更新，同时把延迟与 CPU 负载都压得很低。结果是一个流畅的交互式看板，始终与实时行情同步。

## 用 Node.js 做连接池

前端与 ClickHouse 之间坐着一层轻量的 Node.js 后端。这一层很小，但对性能至关重要。

通过维护一个到 ClickHouse 的持久连接池，后端避免了每条查询都新开数据库会话的开销。它可以复用已准备好的上下文，以最小延迟执行请求。

在查询频繁且持续的实时看板里，这些节省会累积起来——甚至每条查询几毫秒的差别，就足以决定是流畅刷新还是卡顿。

## 用物化视图做预聚合

ClickHouse 能很快地聚合原始数据，但对实时看板来说，每一毫秒都要算数。

为了压缩查询时间，StockHouse 用物化视图在数据接入时就做好预聚合。

![blog-stockhouse.gif](https://clickhouse.com/uploads/blog_stockhouse_fbbce14048.gif)

举例来说，crypto 实时表会通过查询 ClickHouse 里每一对加密资产的最新日价格信息来持续更新自己的内容。

为了优化查询性能，一个好办法是在插入时就把数据预聚合，从而降低查询操作的复杂度。下面是插入时完成聚合的物化视图 SQL：

```sql
-- Create table to store daily crypto price information
CREATE TABLE agg_crypto_trades_daily
(
    `event_date` Date,
    `pair` LowCardinality(String),
    `open_price_state` AggregateFunction(argMin, Float64, UInt64),
    `last_price_state` AggregateFunction(argMax, Float64, UInt64),
    `volume_state` AggregateFunction(sum, Float64),
    `latest_t_state` AggregateFunction(max, UInt64)
)
PARTITION BY toYYYYMM(event_date)
ORDER BY (event_date, pair);

-- MV to keep daily price information up to date
CREATE MATERIALIZED VIEW mv_crypto_trades_daily TO agg_crypto_trades_daily
(
    `event_date` Date,
    `pair` String,
    `open_price_state` AggregateFunction(argMin, Float64, UInt64),
    `last_price_state` AggregateFunction(argMax, Float64, UInt64),
    `volume_state` AggregateFunction(sum, Float64),
    `latest_t_state` AggregateFunction(max, UInt64)
)
AS SELECT
    toDate(fromUnixTimestamp64Milli(t, 'UTC')) AS event_date,
    pair,
    argMinState(p, t) AS open_price_state,
    argMaxState(p, t) AS last_price_state,
    sumState(s) AS volume_state,
    maxState(t) AS latest_t_state
FROM crypto_trades
GROUP BY
    event_date,
    pair;
```

之后查询数据的 SQL 就很简单了，几毫秒内就能执行完。

```sql
WITH toDate(now('UTC')) AS curr_day
    SELECT
        t.pair AS pair,
        argMaxMerge(t.last_price_state) AS last,
        argMinMerge(t.open_price_state) AS open,
        argMaxMerge(q.bid_state)        AS bid,
        argMaxMerge(q.ask_state)        AS ask,
        round(((last - open) / open) * 100, 2) AS change,
        sumMerge(t.volume_state)                AS volume,
        toUnixTimestamp64Milli(now64()) -
        greatest(maxMerge(t.latest_t_state), maxMerge(q.latest_t_state)) AS last_update
    FROM stockhouse.agg_crypto_trades_daily AS t
    LEFT JOIN stockhouse.agg_crypto_quotes_daily AS q
        USING (event_date, pair)
    WHERE event_date = curr_day
    AND pair in ('BTC-USD','ETH-USD','XRP-USD','ZEC-USD','ALEO-USD','SOL-USD','DASH-USD','SUI-USD','ICP-USD','NEAR-USD','TAO-USD','DOGE-USD','HBAR-USD','LINK-USD','ZK-USD','LTC-USD','XLM-USD','ADA-USD','ZEN-USD','ALCX-USD','APT-USD','USDT-USD','SEI-USD','SYRUP-USD','ONDO-USD','AERO-USD','DOT-USD','USDC-USD','XTZ-USD','MINA-USD','FIL-USD','AAVE-USD')
    GROUP BY pair
    ORDER BY pair ASC
```

「原始数据 → 预聚合 → 可视化」这个模式，是在 ClickHouse 里平衡灵活性与速度的常规做法。原始数据仍然保留，供历史查询或分析型查询使用；预聚合表则让实时 UI 保持快。

> 💡 **译注**：这里为什么存聚合「中间态」而不是直接存 `open`/`last` 的最终值？因为物化视图是逐 block 触发的——每批插入只会看到自己那一小段数据，算不出全天真正的最低价和最新价。`argMinState(p, t)` 保存的是「到目前为止哪个价格对应最小时间戳」这个可再合并的状态，`argMaxState` 类似；最终值要等查询时 `argMinMerge`/`argMaxMerge` 把所有 block 的状态合并才确定。同理 `sumState` 让 `sumMerge` 可以先分块求和再相加。这正是 ClickHouse 聚合函数 `-State`/`-Merge` 两段式的意义：把「不可并行的全局运算」翻译成「可任意分片再合并的结合律运算」。

## 串起来看

数据是这样流动的：

1.  Massive 通过 WebSocket 推送实时行情。
2.  Go ingester 解析事件，经 Native 接口插入 ClickHouse。
3.  物化视图实时聚合数据。\
    Node.js 后端通过连接池提供快速查询。
4.  Vue + Perspective 前端在毫秒内把更新渲染出来。

结果是一个能跟实时行情保持同步的响应式看板。

## 自己动手试

你可以在 [stockhouse.clickhouse.com](https://stockhouse.clickhouse.com) 体验跑着的演示，或者按 [GitHub 仓库](https://github.com/ClickHouse/stockhouse)里的说明在本地部署。

你只需要 Node.js、Docker 和一个 Massive API key，就能开始把实时数据流进自己的 ClickHouse 实例。Massive 有面向基础用途的免费额度，付费方案则包含不限次数的 API 调用与完整实时数据访问。

如果你只想用 SQL 探索，StockHouse 的原始数据也在我们的 [SQL playground](https://sql.clickhouse.com/?query_id=VTSFBTGQ8C51F15Z1HCZBK) 上。

## 最后几点

StockHouse 不只是一个演示；它是给所有要做实时分析系统的人的一份参考架构。

把一个流式数据源（Massive）、一个快速的分析数据库（ClickHouse）和一个高性能可视化层（Perspective）组合起来，你就能处理海量事件流并即时交付洞察。

无论你是在跟踪金融市场、监控基础设施指标，还是分析传感器数据，原理都一样：**接得快、存得省、查得更快**。

---

## 总结

- **写入格式是吞吐的第一道闸门。** Go ingester 走 Native 二进制列式接口，省掉服务端逐字段解析；这笔收益在高频行情下远比磁盘 IO 更关键，代价是格式不通用、只适合内部管线。
- **预聚合要存「可合并的中间态」。** 物化视图逐 block 触发，看不到全天数据，所以必须用 `argMinState`/`argMaxState`/`sumState` 这类聚合状态，查询时再 `-Merge` 合并，才能得到正确的 `open`/`last`/`volume`。
- **端到端的零拷贝比单点优化更值钱。** ClickHouse 的 Arrow 输出对上 Perspective 原生的 Arrow 输入，中间不做 JSON 序列化；再叠加 Perspective 把计算搬进 WebAssembly 主线程之外，才能在每秒数千次更新下保持 UI 流畅。
- **连接池这种「小优化」在实时看板里不小。** 查询越频繁，建会话的固定开销占比越高；Node.js 后端维持持久连接池，省下的是每个请求都在付的税。
- **原始数据别扔。** 预聚合表只服务实时 UI，历史与临时分析仍需要明细表——这个双存储模式是在灵活性与速度之间取平衡的标准答案。
