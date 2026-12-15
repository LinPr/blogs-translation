# 用 ClickHouse、Apache Arrow 和 Perspective 构建流式实时可视化

> 原文标题：Streaming Real-Time Visualizations with ClickHouse, Apache Arrow and Perspective
> 原文链接：https://clickhouse.com/blog/streaming-real-time-visualizations-clickhouse-apache-arrow-perpsective
> 发布日期：2024-10-02

---

## 核心要点

- 整个演示应用**一百多行代码**：ClickHouse 用 `FORMAT Arrow` / `ArrowStream` 输出，浏览器端用 FINOS 的 [Perspective](https://perspective.finos.org/)（Rust + C++ 编译成 WebAssembly）渲染，中间不需要任何后端服务。
- 数据源是 forex tick 数据集：**115 亿行、66 个货币对、压缩前约 600 GB**（2000–2022），单行是一次报价变动，`datetime` 作为主键首列，因此按时间过滤能走稀疏主索引。
- 实时模式靠**轮询**：每 30–50ms 发一次 `LIMIT` 查询，SQL 执行 <10 ms，同区域 HTTP 往返 20–30 ms，实测平均取数约 **30 ms**；20 个并发客户端约 **200 QPS**，ClickHouse 占用不到 2 个核。
- Perspective 的 `table` 用 `{ limit: 20000 }` 只保留最新 2 万行，浏览器内存恒定；代价是必须丢掉窗口之前的行，所以查询会**多取一小段**历史来算 `chg`（相比上一笔的变化）。
- 全量压测走 `ArrowStream`：浏览器边收边喂给 Perspective，实测吞吐 **≥25 MiB/s、每秒数千个数据点**；但当前 ClickHouse 没有 websocket 或变更行推送，轮询在最终一致性下可能漏行，官方正在做[流式查询 PR](https://github.com/ClickHouse/ClickHouse/pull/63312)。

## 导读

这是一篇「用极小代码量做出很酷东西」的工程演示：把 ClickHouse 里不断写入的 forex 报价，用 Apache Arrow 格式直接推到浏览器，交给 Perspective 这个 WebAssembly 可视化库渲染，全程一百多行 JavaScript。文章先解释 Perspective 为什么值得关注（列式、WASM、只保留最新 N 行、浏览器内做 pivot/聚合），再讲 ClickHouse 为何虽不是流处理引擎但足以支撑这种场景，然后给出完整的建表语句、滑动窗口查询、轮询循环和 ArrowStream 批量流式代码。作者也坦白了两处不足：轮询在最终一致性下可能漏行，以及 Arrow Stream 场景下 Perspective 目前的 API 限制导致代码不够优雅。读完你可以照着搭一个自己的实时看板，也能判断什么时候该等官方的流式查询能力。

---

作为一家从开源中诞生的公司，我们乐于推广那些让我们印象深刻的其它 OSS 项目——要么技术上看得出功力，要么与我们性能执念同频，要么我们真心认为它会对用户有帮助。发现这个 UI 库 [Perspective](https://perspective.finos.org/) 时，我们意识到它三条全占：它让用户可以基于 ClickHouse 的数据构建真正的[实时可视化](https://clickhouse.com/engineering-resources/real-time-data-visualization)！我们很想知道这个库能否轻松与 ClickHouse 集成，于是做了一个简单的演示应用：用 Apache Arrow 把 forex 数据直接流到浏览器，提供丰富的可视化能力，全部代码只比 100 行多一点点！

![forex_demo.png](https://cms.clickhouse-dev.com:1337/uploads/forex_demo_f7a306db18.png)

这个例子应该很容易改造，让用户可以可视化任何流入 ClickHouse 的数据集。欢迎告诉我们你的想法，也向 Perspective 致敬——他们做出了这么酷的库！

如果你想跑这个 [Perspective 示例应用](https://github.com/ClickHouse/perspective-forex)，我们已经为你准备了一个可用的 ClickHouse 实例。或者直接玩[托管版本](https://perspective-clickhouse.vercel.app/)。最后，我们还会探讨数据能推多快、当前方案为什么不够理想，以及未来哪些 ClickHouse 特性可以弥补这些短板。

## Perspective 是什么？

**[Perspective Library](https://perspective.finos.org/)** 是一个高性能的数据分析与可视化工具，为实时和流式数据集而设计。它提供可交互、可定制的可视化形式，例如热力图、折线图和树图。和 ClickHouse 一样，Perspective 在设计上以性能为先：它的内核用 Rust 和 C++ 编写并编译成 WebAssembly，因此能在浏览器里处理数百万个数据点，并响应持续的数据流。

除了简单的渲染，Perspective 还提供在浏览器端或服务端对数据集做 pivot、过滤、聚合的快速操作，并支持[用 ExprTK](https://www.partow.net/programming/exprtk/index.html) 执行表达式。虽然它并非为 ClickHouse 那种 PB 级规模设计，但它能在交付给客户端的行上做**第二层**数据变换——如果所需数据已经在本地、只差一次简单变换就能得到想要的图形，就不必再去发查询。

这让它非常适合由 ClickHouse 驱动的应用，尤其是在实时洞察和流畅交互至关重要的场景。它同时支持 Python 和 JavaScript，因此既能接入后端分析流水线，也能嵌进 Web 界面。

Perspective 在标准可视化需求上已经与 ClickHouse 完美互补，而我们特别感兴趣的是它处理流式数据的能力：只保留最新 N 行，从而维持恒定的内存开销。我们很好奇，tail 一个持续更新的数据集有多容易——只把新增的增量加载进浏览器，而浏览器里只保留最新的那部分数据点并做汇总。

> **Note**
>
> 本文聚焦 Perspective 的 JavaScript 集成，但用户同样可以在 Python 里使用 Perspective，配合 JupyterLab widget 和客户端库在 notebook 中做交互式数据分析。

## ClickHouse 能做流式数据吗？

ClickHouse 不是流处理引擎，而是 OLAP 数据库，但它的一些特性提供了类似能力，例如[增量物化视图](https://clickhouse.com/docs/en/materialized-view)（Incremental Materialized Views），能实现不少在 Apache Flink 这类技术里见到的功能。这些视图本质上是触发器：数据块插入时执行一条查询（可以包含聚合），把结果存到另一张表里备用。

![mv_simple.png](https://cms.clickhouse-dev.com:1337/uploads/mv_simple_31f168288b.png)

虽然许多简单的流处理能力已经足以复刻人们在 Flink 之类引擎里做的简单变换和聚合、从而简化架构，但我们承认这些技术是协同工作的——后者为高级场景提供额外能力。而在用于流处理时，ClickHouse 还有一个额外好处：它会高效地存储你的全部数据，因此历史数据仍然可查。

在我们的例子里，我们想尝试把 ClickHouse 中最新的行流式送到 Perspective 渲染。示例中我们会粗略地模拟一个需求：把到达 ClickHouse 的 forex 交易实时可视化。这对交易员大概最有用，同时这些行会被持久化，以备将来做历史分析。

## 数据集——Forex

示例使用一个 forex 数据集。外汇交易是不同国家货币之间的相互交易：交易员可以用报价货币从经纪商那里买入基础货币（按 `ask price`），或者卖出基础货币、换回报价货币（按 `bid` 价格）。该数据集跟踪每个货币对的价格随时间的变化——关键在于，它们变**得很快**！

如果不熟悉外汇交易，建议读一读[早前这篇文章中的一小节](https://clickhouse.com/blog/getting-data-into-clickhouse-part-3-s3#a-little-bit-about-forex)，我们在那里总结了相关概念。

完整数据集放在一个[公开 S3 bucket](https://github.com/ClickHouse/perspective-forex?tab=readme-ov-file#dataset) 里，下载自 [www.histdata.com](www.histdata.com)，覆盖 2000 到 2022 年。它有 **115 亿行、66 个货币对**（解压后约 600GB）。

虽然简单，但这个数据集的 schema 非常适合我们的示例。每一行代表一个 tick，时间戳精确到毫秒，列给出基础货币、报价货币以及 ask / bid 报价。

```sql
CREATE TABLE forex
(
   `datetime` DateTime64(3),
   `bid` Decimal(11, 5),
   `ask` Decimal(11, 5),
   `base` LowCardinality(String),
   `quote` LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY (datetime, base, quote)
```

> **Note**
>
> tick 记录的是股票或商品价格变动了一个预定量或比例变动——也就是说，当价格上涨或下跌了某个具体幅度（或比例）时就产生一个 tick。在 Forex 中，bid 或 quote 价格发生变化时就会产生一个 tick。

由于拿不到 forex 的流式行情源，我们用另一种方式模拟：从 parquet 格式加载一年的数据，再把它平移到当前时间。如果你想在本地实例上试试这个应用，可以照[这里](https://github.com/ClickHouse/perspective-forex?tab=readme-ov-file#dataset)的说明复现这份数据集。

> **Note**
>
> 注意 tick 数据并不代表真实的交易/成交。每秒的成交笔数要高得多！它也不记录成交价格或换手的货币数量（在源数据里逻辑上是 0，因此被忽略）。它只标记价格变动了一个单位——即所谓的 [pip](https://clickhouse.com/blog/getting-data-into-clickhouse-part-3-s3#pips-and-ticks)。

## 用 Arrow 把 Perspective 接到 ClickHouse

### 一些样板代码

搭建和配置 Perspective 需要[引入若干包](https://github.com/ClickHouse/perspective-forex/blob/main/index.html#L6-L8)，外加一点样板代码。[官方示例](https://perspective.finos.org/examples/)非常出色，简单说就是：我们创建一个 worker 和一个 table。worker 是一个 web worker 进程，把更新之类的重活从浏览器主渲染线程上卸走——这样即使在大规模流式实时数据集下，界面也能保持响应。table 则代表主要数据结构，可以用新数据动态更新。

```js
import perspective from "https://cdn.jsdelivr.net/npm/@finos/perspective@3.0.0/dist/cdn/perspective.js";
const forex_worker = await perspective.worker();
// fetch some rows... 
const forex_table = await market_worker.table(rows, { limit: 20000 })
```

> **Note**
>
> 我们让示例尽可能简单：通过 CDN 引入这个包，除 perspective 之外不引入任何依赖。如果你要把 Perspective 集成进现有应用或构建生产应用，建议去研究针对[常见 JS 框架和构建工具](https://perspective.finos.org/docs/js/#installation)的示例。

Perspective 提供多种[部署模型](https://perspective.finos.org/docs/server/)，它们决定数据如何加载与绑定，各有优劣。示例中我们采用 [client-only](https://perspective.finos.org/docs/server/#client-only) 方式：数据流到浏览器，几行 JavaScript 通过 HTTP 从 ClickHouse 取数，所有计算和 UI 交互都由 WebAssembly 库完成。

### 流式获取最新成交

建表时如下所示，我们限制了保留的行数，以约束内存开销。

```js
const forex_table = await market_worker.table(rows, { limit: 20000 });
```

示例中我们会随着新成交出现不断往这张表里追加行，只依赖 Perspective 保留最新的 2 万行。

在写作本文时，ClickHouse 尚不支持 websocket，也没有把变更行推送给客户端的手段。因此我们采用轮询方式，通过 HTTP 拉取最新的行。Perspective 偏好 Apache Arrow 格式的数据，我们就利用 ClickHouse 以该格式返回数据的能力，顺带还能最小化传输量。

forex 的 tick 来得很快，成交量最高的货币对每秒可达 35 个。我们希望尽快取到它们——理想情况每 30–50ms 一次，以确保所有值都被可视化。因此我们的查询必须执行得很快，而每个连接的客户端每秒就要发几十次查询。所有客户端加起来，我们预计每秒会有几百次查询——与某些误解相反，这正是 ClickHouse 擅长的负载。

我们的查询只按事件时间戳过滤，而时间戳是主键的第一项，[因而过滤是经过优化的](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)。由于所有客户端请求的都是大致相同的时间段，即「现在」，并且是单调递增的，我们的查询应该对缓存友好。测试表明，即使在完整的 115 亿行数据集上，查询执行也不到 10ms，而到 ClickHouse 实例的 HTTP 往返在乐观情况下（同区域）是 20–30ms。所以我们只是用一个从当前时间到上次取数时间的简单滑动窗口，持续执行，只要 ClickHouse 能服务就不断取数。

![sliding_window.png](https://cms.clickhouse-dev.com:1337/uploads/sliding_window_a19e99b1cf.png)

上面这张简化示意图假设每次查询执行恰好耗时 50ms。我们的查询取出所有列，同时计算 [spread](https://www.babypips.com/learn/forex/what-is-a-spread-in-forex-trading)（`ask` 与 `bid` 之差）。理想情况下我们还想显示当前 bid 的变化——这在交易中很有用。为了让每个货币对的第一个值也有正确的变化值，我们需要确保拿到当前窗口之外、每个货币对的最后一次价格。为此，我们查询的数据比返回的略多一点，如上图以及下面最终的查询所示。

```sql
SELECT *
FROM
(
   SELECT
       concat(base, '.', quote) AS base_quote,
       datetime AS last_update,
       bid,
       ask,
       ask - bid AS spread,
       ask - any(ask) OVER (PARTITION BY base_quote ORDER BY base_quote ASC, datetime ASC ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS chg
   FROM forex
   WHERE datetime > {prev_lower_bound:DateTime64(3)} AND datetime <= {upper_bound:DateTime64(3)}
   ORDER BY
       base_quote ASC,
       datetime ASC
)
WHERE datetime > {lower_bound:DateTime64(3)} AND datetime <= {upper_bound:DateTime64(3)}
ORDER BY last_update ASC
```

```text
┌─base_quote─┬─────────────last_update─┬─────bid─┬────────ask─┬──spread─┬──────chg─┐
│ AUD.CAD    │ 2024-09-19 13:25:30.840 │ 0.97922 │    0.97972 │  0.0005 │ -0.00002 │
│ XAG.USD    │ 2024-09-19 13:25:30.840 │  17.858 │   17.90299 │ 0.04499 │  0.00499 │
│ AUD.JPY    │ 2024-09-19 13:25:30.840 │   97.28 │      97.31 │    0.03 │   -0.001 │
│ AUD.NZD    │ 2024-09-19 13:25:30.840 │ 1.09886 │    1.09946 │  0.0006 │  0.00004 │
...
│ EUR.AUD    │ 2024-09-19 13:25:30.840 │ 1.43734 │    1.43774 │  0.0004 │ -0.00002 │
└────────────┴─────────────────────────┴─────────┴────────────┴─────────┴──────────┘

25 rows in set. Elapsed: 0.012 sec. Processed 24.57 thousand rows, 638.82 KB (2.11 million rows/s., 54.98 MB/s.)
Peak memory usage: 5.10 MiB.
```

> **Note**
>
> 注意我们给 argMax 加了一个时间范围过滤，这样就不必对所有 `time < lower bound` 的行做一次完整扫描（而是只扫 `lower_bound - 5 mins < time < lower_bound`）。

我们用来取下一批行的最终函数在[这里](https://github.com/ClickHouse/perspective-forex/blob/ffc48caf4b7395f6d02b12f9920b8754f8035d86/index.js#L47-L51)。它使用上面的查询、以 Arrow 格式请求数据，并把响应读进 Perspective 所需的 `ArrayBuffer`。

> **Note**
>
> 我们没有使用 [ClickHouse JS 库](https://clickhouse.com/docs/en/integrations/javascript)，主要是为了尽量减少依赖，同时也是因为我们的代码足够简单。复杂的应用我们建议使用它。

> 💡 **译注**：这里的 `ROWS BETWEEN 1 PRECEDING AND CURRENT ROW` 加 `any(ask)` 是本篇最容易被忽略的细节。窗口函数正常情况下要对整个分区排序，代价高且无法流水线输出；而这里的分区键就是 `base_quote`、排序键也以 `base_quote` 开头，ClickHouse 只需在相邻两行之间保留状态就能算出 `chg`。更关键的是那句「多取一段数据」：窗口的第一行没有「前一行」，如果不额外往前多取 5 分钟的边界数据，每个货币对在每次轮询开头的 `chg` 都会是错的（相对于自身而非相对于上一笔）。所以查询里出现了两个下界——`prev_lower_bound` 用来算变化量，`lower_bound` 才是真正要返回给浏览器的范围。实时看板里这种「为正确性多取、为体积再裁掉」的双层过滤非常常见。

## 初版应用

我们的应用如下图所示，在一个[持续循环](https://github.com/ClickHouse/perspective-forex/blob/ffc48caf4b7395f6d02b12f9920b8754f8035d86/index.js#L72)里调用上面的函数来取行：

![simple_forex.gif](https://cms.clickhouse-dev.com:1337/uploads/simple_forex_5b63c6b76d.gif)

我们的[循环还会计算平均取数耗时](https://github.com/ClickHouse/perspective-forex/blob/ffc48caf4b7395f6d02b12f9920b8754f8035d86/index.js#L83-L85)（取最近 10 次请求的平均值）。这里的性能取决于你离 ClickHouse 集群有多近，延迟主要由 HTTP 取数时间决定。在与 ClickHouse 服务距离合理的情况下，我们能把这一时间降到约 30ms。

虽然我们展示的是开箱即用的数据网格可视化，用户可以很方便地更换可视化类型并施加变换。下面的例子里，我们切换到散点图，来画 `EUR-GBP` 货币对的 bid 和 ask 价格。

![forex_simple_line.gif](https://cms.clickhouse-dev.com:1337/uploads/forex_simple_line_78fbb99645.gif)

出于好奇，我们想测一下 CPU 负载，于是启动了 20 个并发客户端，产生接近每秒 200 次查询。即使在这样的负载下，ClickHouse 使用的 CPU 也不到 2 个核。

![cpu.png](https://cms.clickhouse-dev.com:1337/uploads/cpu_df004dba1c.png)

### 但这还不算真正的流式

现实中，上面这套做法在真实场景里可能会漏行——因为追踪的是当前时间，而 ClickHouse 是最终一致性模型。虽然可以通过[谨慎的配置](https://clickhouse.com/docs/en/operations/settings/settings#settings-select_sequential_consistency)缓解，但这并不理想。行数据还会经历一定的插入延迟，所以我们更应该让查询从当前时间往后退一段偏移，而不是直接用 `now()`。

我们承认这些不足，并且已经开始[探索流式查询这个概念](https://github.com/ClickHouse/ClickHouse/pull/63312)——它可以可靠地只在匹配指定查询的新行出现时返回它们。这样就不需要轮询，客户端只需带着查询打开一个 HTTP 连接，然后随着行的到达接收它们。

## 速度测试——用 Arrow Stream

实时跟踪 tick 大概是最有用的用法，但我们很好奇 Perspective 究竟能多快地处理数据。为此我们想把整个数据集按日期升序流进 Perspective，同样只保留最后 N 个数据点。这种情况下查询变成：

```sql
SELECT concat(base, '.', quote) AS base_quote,
	datetime AS last_update,
	CAST(bid, 'Float32') AS bid,
	CAST(ask, 'Float32') AS ask,
	ask - bid AS spread
FROM forex
ORDER BY datetime ASC
FORMAT ArrowStream
SETTINGS output_format_arrow_compression_method='none'
```

> **Note**
>
> 注意我们去掉了每个货币对变化量的计算。那需要一个窗口函数，而窗口函数无法利用 [optimize_read_in_order](https://clickhouse.com/docs/en/operations/settings/settings#optimize_read_in_order)，会妨碍结果立即以流的方式输出。

这里你会注意到，我们用的不只是 Arrow 格式。那种方式要求我们把整个数据集下载下来（[在 ClickHouse 里压缩后 >60GB](https://sql.clickhouse.com?query_id=6B6MXXER1XG8J2QVTY3NMA)）再转成 Perspective 的 table。即使采用 Arrow 格式，对浏览器来说这也太大了点！

所以我们利用 ClickHouse 对 Arrow Stream 格式的支持，分块读取数据并交给 Perspective。之前我们不需要任何依赖就能完成全部工作，但这次需要 [Arrow js 库](https://arrow.apache.org/docs/js/)。虽然它让消费 Arrow 文件变得很简单，要支持流式还需要一点额外的 JS。下面这个最终函数把整个数据集一批一批地流进来。

```js
async function get_all_rows(table, lower_bound) {
   const view = await table.view({ // Create a view with aggregation to get the maximum datetime value
       columns: ["last_update"], // Column you're interested in
       aggregates: { last_update: "max" } // Aggregate by the maximum of datetime
   });
   const response = await fetch(clickhouse_url, {
       method: 'POST',
       body: `SELECT concat(base, '.', quote) AS base_quote, datetime AS last_update, bid::Float32 as bid,  ask::Float32 as ask, ask - bid AS spread
               FROM forex WHERE datetime > ${lower_bound}::DateTime64(3) ORDER BY datetime ASC FORMAT ArrowStream SETTINGS output_format_arrow_compression_method='none'`,
       headers: { 'Authorization': `Basic ${credentials}` }
   });
   const reader = await RecordBatchReader.from(response);
   await reader.open();
   for await (const recordBatch of reader) {  // Continuously read from the stream
       if (real_time) { // set to false if we want to stop the stream
           await view.delete();
           return;
       }
       const batchTable = new Table(recordBatch); // currently required, see https://github.com/finos/perspective/issues/1157
       const ipcStream = tableToIPC(batchTable, 'stream');
       const bytes = new Uint8Array(ipcStream);
       table.update(bytes);
       const result = await view.to_columns();
       const maxDateTime = result["last_update"][0];
       document.getElementById("last_updated").textContent = `Last updated: ${new Date(maxDateTime).toISOString()}`;
       total_size += (bytes.length);
       document.getElementById("total_download").textContent = `Total Downloaded: ${prettyPrintSize(total_size,2)}`;
   }
}
```

这段代码本可以更高效——主要是因为 Perspective 目前在更新调用里[需要一个字节数组](https://github.com/finos/perspective/issues/1157)。这迫使我们先把批次转成 table，再以流的方式写进一个数组。我们还用了一个 Perspective view，概念上类似于 ClickHouse 里的物化视图——在数据加载时对表数据执行聚合。这里我们用这个 view 简单地计算已流过的最大日期，并在最终 UI 里展示。

再加上一点代码在前面那种「实时」轮询模式和这个「流式」模式之间切换，就有了最终的应用。切换到流式模式后就能看出 Perspective 的性能：

![super_fast_forex.gif](https://cms.clickhouse-dev.com:1337/uploads/super_fast_forex_ab5036cd9d.gif)

在一个货币对的折线图上可以看到，我们每秒能渲染数千个数据点，同时以至少 25MiB/s 的速率把数据流到浏览器。

你可以[在这里](https://perspective-clickhouse.vercel.app/)试玩最终的应用。

{{< figure src="/images/posts/clickhouse/blog-0848-streaming-real-time-visualizations-clickhouse-apache-arrow-perpsective/01-flow.svg" caption="两条取数路径：实时模式每 30–50ms 轮询一次、以 Arrow 格式取一个滑动窗口，只保留最新 2 万行；速度测试模式用 ArrowStream 边收边喂，浏览器端按批次更新 Perspective table 与 view。">}}

## 结论

我们用这篇博客探索了一个流行的开源可视化库 Perspective，它对 ClickHouse 有实用价值，既在性能上互补，也能处理快速到达的大批量数据！感谢 Apache Arrow，我们只用几行 JavaScript 就把 ClickHouse 与 Perspective 集成起来了。在这个过程中，我们也发现了 ClickHouse 处理流式数据能力上的一些局限，并介绍了我们希望能解决这些问题的工作。

---

## 总结

- **分层很清楚：** ClickHouse 负责存储与聚合，Arrow 负责零拷贝的列式传输，Perspective 负责浏览器内的渲染与二次变换。三者之间没有中间服务，这是代码能压到一百多行的前提。
- **轮询模式够用但有天花板。** 同区域 HTTP 往返 20–30ms 是硬成本，30–50ms 的轮询间隔已经接近这个下限；再快就要换传输方式。
- **`{ limit: 20000 }` 是内存恒定的关键**，同时也带来正确性代价：必须多取一段窗口外的历史，`chg` 才不会在每次轮询时从 0 重新开始。
- **Arrow 与 ArrowStream 是两种用法：** 小窗口用 `FORMAT Arrow` 一次性拿完最省事；全量或大结果集必须用 `ArrowStream` + `RecordBatchReader` 边收边处理，否则浏览器内存会直接被打爆。
- **已知短板：** 没有 websocket 与变更行推送，最终一致性下轮询可能漏行，还需给 `now()` 加偏移来吸收插入延迟；官方在做的[流式查询](https://github.com/ClickHouse/ClickHouse/pull/63312)正是要替代这套轮询。
- **性能上并不用担心 ClickHouse 侧：** 20 个并发客户端、约 200 QPS，CPU 占用不到 2 个核，瓶颈始终在浏览器渲染和网络往返，而不在数据库。
