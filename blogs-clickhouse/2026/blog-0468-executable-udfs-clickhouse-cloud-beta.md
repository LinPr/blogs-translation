# Executable UDF 在 ClickHouse Cloud 进入公开 beta

> 原文标题：Executable UDFs are now in public beta on ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/executable-udfs-clickhouse-cloud-beta
> 发布日期：2026-07-30
> 原文作者：San Tran, Jia Xu, Zach Naimon, Ilya Andreev, Hanzi Jiang and Kevin Zhang

---

## 核心要点

- **Executable UDF 在 ClickHouse Cloud 进入公开 beta**：用 Python 写函数、打成 zip 上传到集群，就能像内置函数一样在 SQL 里调用；ClickHouse 维护一池长生命周期的沙箱进程，按查询速度把行喂进去。
- 函数可以出现在任何 SQL 能出现的地方——临时查询、join，甚至每次插入都会触发的物化视图。
- 官方 demo 用约 **27 万参数**的 PyTorch autoencoder 对约 **60 亿**条股票逐笔成交做实时异常打分，写入与推理内联，模型只跑一次，下游查询全是普通聚合。
- 回填 60 亿行历史数据时，在 3 副本集群上稳定跑到约 **3.5 万行/秒**，持续数小时，无需手动扩缩容。
- 「异常」的定义按**每个 symbol 自己的历史 p95** 来算，而不是用全局阈值——否则 BRK.A、LLY 这类高价股会 100% 被判为异常。
- 网络访问型 UDF（可对外发 HTTPS 请求，用于抓新闻/SEC 文件、调 Claude 做归因分类）处于 **private beta**，需联系 ClickHouse Cloud 支持开通。

## 导读

把训练好的模型和 ClickHouse 里的数据流凑到一起，传统上只有三条路：单独起一个打分服务、把模型硬翻译成 SQL、或者离线批量打分再 join 回来——三条都要付不同程度的集成税。这篇是 ClickHouse 官方对 executable UDF 公开 beta 的介绍，用一个完整的股票异常检测项目贯穿始终：模型怎么训、zip 怎么打包、物化视图怎么写、基线表怎么刷新、前端怎么查。它真正想说明的不是「你能在 SQL 里调 Python」，而是「你能把这个调用放在哪里」——放在写入路径上的物化视图里，就把推理成本固定在每行一次，而让所有下游查询退化成整数聚合。

今天，我们很高兴宣布 **executable UDF 现已在 ClickHouse Cloud 上以公开 beta 提供**。你可以用 Python 写一个函数，把它打成 zip 上传到集群，然后像调用任何内置函数一样从 SQL 里调用它。ClickHouse 管理着一池长生命周期的沙箱进程，并以查询速度把行路由进去。这个函数在任何 SQL 能用的地方都可调用：临时查询、join，甚至每次插入都会触发的物化视图。

这不是一个全新的点子。我们在自托管的 ClickHouse 里已经交付 executable UDF 有一段时间了。[2023 年那篇关于从 SQL 调用 OpenAI 的文章](https://clickhouse.com/blog/clickhouse-open-ai-user-defined-functions-udfs)讲的就是同一套机制。今天新的地方在于，你不需要自己跑一台服务器就能用它。模型代码住在数据所在的同一处，跑在一个托管沙箱里，而部署面只是 Cloud 控制台里的一个上传页面。

为了展示这解锁了什么，我们做了一个 demo。一个小的 PyTorch autoencoder 对约 **60 亿**条股票逐笔成交在写入时内联地打出异常分。一个 Next.js 前端消费这些 embedding。notebook、UDF 打包、SQL 与 webapp 的完整源码都在[这个仓库](https://github.com/ClickHouse/stock-anomaly-udf)里。

![Anomaly dashboard with packedbubble chart and S&P 500 leaderboard](https://clickhouse.com/uploads/hero_dashboard_5c8d3ce323.png)

## 它解决的问题

你有一个训练好的模型。你在 ClickHouse 里有一路数据流。把两者放进同一个房间，过去只有三种选择。

1. **单独搭一个打分服务。** 于是你要维护一台模型服务器、一条把行路由给它的写入管道、以及一套把分数写回 ClickHouse 的方式。模型在任何有意义的意义上都不再靠近数据了。

2. **把模型翻译成纯 SQL。** 对一些树模型可行。对任何带 embedding 的东西都很痛苦。每次重训都意味着手工重新生成几千行 SQL。

3. **离线批量打分，之后再 join。** 失去新鲜度。刚成交的那笔交易上的「异常」只有在你现在就能作出反应时才有用。

Executable UDF 把这三条路径合成了一条。把推理代码写成一个普通的 Python 文件。让 ClickHouse 指向它。从 SQL 调用它。函数与任何需要它的查询内联执行，包括在物化视图内部——这正是我们在这里做的事。

## 我们做了什么

去年我们写了[《Building StockHouse》](https://clickhouse.com/blog/building-stockhouse)，展示 ClickHouse 如何实时处理持续的股票逐笔成交数据洪流。那篇文章停在写入与查询层。自然的下一步问题是：如果你想对每一笔落地的交易都施加一个学到的模型呢？

我们选了一个无监督异常检测的设置，因为它能干净地展示问题的形状。

- 一个小的 autoencoder（约 **27 万**参数）在 **5000 万**条历史逐笔成交上训练。它的输入是：一个哈希过的 ticker、7 个数值特征（价格、数量、交易所等），以及 6 个循环编码的时间特征。
- 对每笔交易，模型产出一个 **32 维 embedding** 和一个**重建误差**。误差高意味着模型没在这类交易模式上训练过。相对于该 symbol 历史上的正常形态，这笔交易在**形状上是异常的**。
- 包装这个模型的 UDF 叫 `embed_trade`。它是系统里唯一 ML 相关的部分。其他一切都是普通 SQL：分数聚合、按 symbol 的基线、视图。

数据流如下：

```
            ┌───────────────────────────┐
            │  default.trades           │     ← upstream feed (e.g. Polygon)
            └──────────────┬────────────┘
                           │ INSERT
                           ▼
            ┌───────────────────────────┐
            │  trades_embeddings_mv     │     ← fires on every INSERT
            │  (calls embed_trade UDF)  │
            └──────────────┬────────────┘
                           │
                           ▼
            ┌───────────────────────────┐
            │  default.trades_embeddings│     ← same trade + 32-dim
            │                           │       embedding + recon_score
            └──────────────┬────────────┘
              ▲            │
              │            │ refresh hourly
              │            ▼
              │  ┌──────────────────────┐
              │  │ trades_baselines     │     ← per-symbol score
              │  │ trades_dim_baselines │       distribution stats
              │  └──────────────────────┘
              │
              └──── consumed by webapp queries
                    (anomalies are defined relative
                     to each symbol's own baselines)
```

每一条 `INSERT INTO trades` 都流经物化视图、被打分，然后落到 `trades_embeddings`。webapp 从不重新运行模型，它只读 `trades_embeddings` 和两张很便宜的基线表。昂贵的推理对每笔交易恰好发生一次，与写入内联，而所有下游查询都是普通聚合。

> 💡 **译注**：这个设计的关键在于「把成本放对位置」。如果在查询时调模型，同一个 symbol 的同一笔交易会被反复打分，成本随看板刷新次数线性增长；放进物化视图的写入路径，成本就变成每行常数，且与查询量无关。代价是模型版本不能随便换——换模型意味着新写入的行用新权重、历史行仍是旧权重，得靠回填或双列并存来处理一致性。

## 训练 autoencoder

模型本身很小，就 ML 而言没什么特别，但训练管道值得快速看一眼，因为它必须产出 UDF 在运行时能加载的产物。完整走查在 [`notebook/train_and_deploy_udf.ipynb`](https://github.com/ClickHouse/stock-anomaly-udf/blob/main/notebook/train_and_deploy_udf.ipynb) 里。下面是个摘要：

1. **把训练数据流式写进 Parquet 分块。** 一个针对 `default.trades` 的 SELECT 在服务端派生出 14 个输入特征（价格、数量、交易所、condition code 计数、哈希过的 ticker，以及小时和星期几的循环编码）。notebook 通过 `query_arrow_stream` 拉取结果，把 500 万行一块的 Parquet 写到本地磁盘。全程不驻留内存。

2. **增量拟合 `StandardScaler`。** 通过 `partial_fit` 使用 Welford 算法，能得到与在全量数据上做一次 `scaler.fit()` 相同的均值与方差，而内存占用有界。我们只在 7 个基础数值特征上拟合。哈希过的 ticker 是一个整数键，循环特征本身已经处在合理的尺度上。

3. **训练 autoencoder。** `TradeAutoencoderV2` 是一个 4 层编码器进入 32 维隐空间，再接一个对称的解码器回到数值特征空间。sym embedding 查表发生在输入层，`sym_idx = xxHash32(sym) % NUM_HASH_BUCKETS`。损失是重建数值特征上的 MSE。训练通过 `IterableDataset` 从 Parquet 分块里流式读行，并在 200 批的滑动平均损失连续 5 个窗口没有改善时停止。

4. **保存两份产物。** `scaler_params.pt` 用 Float32 tensor 保存 `mean_` 与 `scale_`。`trade_autoencoder_v2.pt` 保存模型 `state_dict` 以及一个带构造参数 kwarg 的 `config` 字典。UDF 的 `main.py` 在启动时读取这些文件并重建模型。

5. **打包 bundle。** notebook 最后一个单元格把 `main.py`、`requirements.txt` 和两个 `.pt` 文件压成 `embed_trade.zip`，可以直接上传。

## 在 Cloud 上部署这个 UDF

部署面就是 Cloud 控制台里的一个上传页面。你给它一个名字、一个包含代码与模型文件的 zip，以及几个运行时参数。

![ClickHouse Cloud UDF deployment page with argument list and runtime settings](https://clickhouse.com/uploads/cloud_udf_deployment_95cd9b3a7d.png)

对 `embed_trade` 我们使用的配置是：

- **Type：** `executable_pool`。长生命周期进程，模型常驻内存。
- **Pool size：** 每个副本 `10`。每个进程在启动时加载 2MB 模型（约 1.5 秒），之后每次调用都复用它。
- **Runtime：** `python3.11`。依赖（`torch==2.4.1`、`numpy==1.26.4`）来自 zip 里的 `requirements.txt`。
- **Format：** `TabSeparated`。UDF 从 stdin 每读一行 TSV 对应一行输入，向 stdout 打印 `(embedding, recon_score)`。
- **14 个参数**，每个都带明确的 ClickHouse 类型。签名与 autoencoder 的训练 schema 完全一致。完整表格见 [`udf/cloud-deployment.md`](https://github.com/ClickHouse/stock-anomaly-udf/blob/main/udf/cloud-deployment.md)。

之后这个函数就能像任何内置函数一样从 SQL 调用：

```sql
WITH
    fromUnixTimestamp64Milli(t, 'America/New_York') AS ts,
    embed_trade(
        xxHash32(sym), p, s, x, z, toUInt64(length(c)), trfi, trft,
        toUInt8(toHour(ts)), toUInt8(toDayOfWeek(ts, 1)),
        sin((toHour(ts) * 2 * pi()) / 24),
        cos((toHour(ts) * 2 * pi()) / 24),
        sin((toDayOfWeek(ts, 1) * 2 * pi()) / 7),
        cos((toDayOfWeek(ts, 1) * 2 * pi()) / 7)
    ) AS result
SELECT
    sym, i, x, p, s, c, t, q, z, trfi, trft, inserted_at,
    result.2 AS recon_score,
    result.1 AS embedding
FROM stockhouse.trades limit 10;
```

有意思的地方不是你能这么做，而是你能把这个调用放在哪里。

## 每笔交易都打分，与写入内联

我们把 `embed_trade` 接进了一个物化视图：

```sql
CREATE MATERIALIZED VIEW trades_embeddings_mv
TO trades_embeddings
AS
WITH
    fromUnixTimestamp64Milli(t, 'America/New_York') AS ts,
    embed_trade(
        xxHash32(sym), p, s, x, z, toUInt64(length(c)), trfi, trft,
        toUInt8(toHour(ts)), toUInt8(toDayOfWeek(ts, 1)),
        sin((toHour(ts) * 2 * pi()) / 24),
        cos((toHour(ts) * 2 * pi()) / 24),
        sin((toDayOfWeek(ts, 1) * 2 * pi()) / 7),
        cos((toDayOfWeek(ts, 1) * 2 * pi()) / 7)
    ) AS result
SELECT
    sym, i, x, p, s, c, t, q, z, trfi, trft, inserted_at,
    result.2 AS recon_score,
    result.1 AS embedding
FROM trades;
```

每一次 `INSERT INTO trades` 都触发这个 MV。Python 进程池给这批数据打分，并把结果落到 `trades_embeddings`。没有别的搬运器、没有别的服务、没有单独的调度器。只有 SQL。

这正是 executable UDF 进入 Cloud 之前做不到的部分。等价的服务架构会是一个 Kafka consumer 从 `trades` 读、成批攒行、发给模型服务器、再把结果写回来。最终状态一样，但活动部件多好几个。这里只有一条 DDL。

性能形态不出人意料。每行的成本是模型前向（在热进程池上是几毫秒）加上 TSV 序列化。ClickHouse 把行成批送进 UDF，进程池并行跑若干个在途调用。我们在一个 3 副本集群上以约 **3.5 万行/秒**的速度、持续数小时回填了约 **60 亿**历史行，全程没有手动扩缩容。同一个 UDF、同一个 MV、同一份 SQL。

## 让「异常」真的有意义

autoencoder 给每笔交易一个原始的 `recon_score`。在整个数据集上，这是一个大致落在 0.00002 到 1,000,000+ 之间的数字。一个朴素的「分数高于 0.062 就算异常」的过滤（用模型训练分布里的全局 99 分位）听起来挺合理——直到你真的去看数据。

少数几个 symbol，比如 BRK.A 和 LLY，它们每一笔交易的分数都高于这个阈值，因为它们的股价异常地高。它们整个分布都落在全局分布的右尾里。对这些 symbol 来说，「100% 异常」这个统计在技术上正确，在实用上毫无意义。

所以我们把「异常」重新定义为相对于每个 symbol 自己的历史。对每个 symbol，我们维护它 **`recon_score` 的终生 p95**。一笔交易如果超过该 symbol 自己的 p95，那它**对该 symbol 而言**就是异常。按构造，一个典型窗口里大约 **5%** 的交易会符合条件。当这个比例明显高于 5% 时，说明该 symbol 正经历一个真正不寻常的窗口。

按 symbol 的基线存在另一张 ClickHouse 表里：

```sql
CREATE TABLE trades_baselines (
    sym         LowCardinality(String),
    p50         Float32,
    p95         Float32,
    p99         Float32,
    -- ...
    computed_at DateTime
)
ENGINE = MergeTree
ORDER BY sym;
```

一个**可刷新物化视图**每小时重新填充它：

```sql
CREATE MATERIALIZED VIEW trades_baselines_mv
REFRESH EVERY 1 HOUR
TO trades_baselines
AS
SELECT
    sym,
    quantiles(0.5, 0.95, 0.99)(recon_score) AS qs,
    qs[1] AS p50, qs[2] AS p95, qs[3] AS p99,
    -- ...
FROM trades_embeddings
WHERE NOT has(c, 15) AND NOT has(c, 12)   -- exclude auction prints
GROUP BY sym;
```

可刷新 MV 在每次刷新时原子地 truncate 并替换目标表。`MergeTree` 是正确的引擎：不需要 `FINAL`，不需要去重逻辑，也没有读时开销。

之后排行榜查询**把实时交易与基线表 join**，按各自基线来统计每个 symbol 的异常数：

```sql
SELECT
    e.sym,
    countIf(e.recon_score > b.p95) AS anomaly_count,
    round(sumIf(e.s, e.recon_score > b.p95) * 100.0 / sum(e.s), 2) AS pct_of_volume
FROM stockhouse.trades_embeddings AS e
INNER JOIN stockhouse.trades_baselines AS b ON e.sym = b.sym
WHERE e.t >= now() - INTERVAL 1 HOUR
GROUP BY e.sym
ORDER BY pct_of_volume DESC
LIMIT 50;
```

这个查询从约 **1.7 秒**（把基线作为 CTE 内联重算）降到约 **0.27 秒**（join 预先算好的表）。答案相同，快了大约 **6 倍**。昂贵的部分每小时只被物化一次，而不是每次页面加载都算一遍。

## webapp

webapp 是一个 Next.js + Click UI + Highcharts 的 demo，消费 `trades_embeddings` 和基线表。

**异常看板**按「超过自身基线的成交量占比」给 S&P 500 的 symbol 排名。

![Dashboard with bubble chart and detailed table](https://clickhouse.com/uploads/hero_dashboard_5c8d3ce323.png)

packed-bubble 图用 `pct_of_volume` 决定每个 symbol 的气泡大小和颜色，也就是该窗口内总成交量中来自「高于该 symbol 终生 p95」的那些交易的份额。气泡越红越大，说明这个 symbol 刚经历的窗口异常密度越高。左侧表格用同样的排序，并排显示 OHLC、最高分数和该 symbol 的基线。

**symbol 下钻**放大单个 ticker。

![Symbol drilldown showing candlesticks with volume bars and a table of anomalous trades](https://clickhouse.com/uploads/symbol_drilldown_2844f51814.png)

上方是 K 线与成交量窗格。两条轴共用一个绘图区，价格轴向下拉伸，把 K 线压进上方 65%、成交量柱压进下方 30%。把鼠标悬停在异常交易表的任意一行上，对应 K 线的成交量柱会填成黄色，高度按该交易在所在桶总成交量中的份额决定。十字准星吸附到 K 线中心。

**相似度检索**在你点击一笔交易时，以模态框形式覆盖在下钻视图上。

![Similarity modal with radar chart and similar-trades table](https://clickhouse.com/uploads/similarity_modal_80d0258023.gif)

雷达图绘制每笔交易的 13 个输入维度，按该 symbol 每个维度的终生最小值、最大值和均值做归一化。因为均值总是映射到 `0.5`，基准序列在图上呈现为一个完美的 13 边形，位于图表中点——从这里很容易看出偏离。把鼠标悬停在相似交易行上可以把它叠加上去。最相似的 50 笔交易来自同一 symbol 的 embedding 列上的 `cosineDistance(embedding, target_embedding)`。

**模型漂移监控**追踪分数随时间的变化。

![Model drift weekly p50/p95/p99/max chart and per-symbol drift lines](https://clickhouse.com/uploads/drift_monitor_f552fa5951.png)

按周统计 `recon_score` 的 p50、p95、p99 和最大值，并画出模型最初校准时所用静态阈值的水平参考线。如果 p99 那条线一周比一周高，说明市场已经偏离模型的训练分布，该重训了。

**集合竞价监控**是极端尾部值的归宿。开盘（`c=12`）与收盘（`c=15`）的集合竞价成交因为份额巨大，分数会到几千到几百万。

![Auction print monitor with top auctions table and daily counts chart](https://clickhouse.com/uploads/auction_monitor_39b129720c.png)

如果不在别处把它们过滤掉，它们会主导每一个视图。所以这里给它们单独一页。

## 还有一件事：网络访问型 UDF（private beta）

到目前为止你看到的一切都跑在确定性路径上。`embed_trade` 在写入时给行打分，基线每小时刷新，webapp 读预先算好的表。读路径上没有任何外部调用。这正是承重部件该有的形状：便宜、可预测、没有可能突然消失的上游。

但一旦某笔交易被标记为异常，下一个明显的问题是**为什么**。答案住在 ClickHouse 外面——在新闻 API、SEC 文件、停牌公告、社交信号里。要把它们拉进来，我们需要 UDF 具备网络访问能力。

**具备网络访问能力的 executable UDF 正在 ClickHouse Cloud 上 private beta。** 一旦启用，UDF 运行时就能向任意允许的主机发起出站 HTTPS 调用。我们在这个仓库里加了两个 UDF 来用它：

### `nearby_events`

给定 `(sym, t, window_min)`，调用两个外部来源，返回该交易时间附近事件的 JSON 数组：

1. **Massive News API**（Polygon 最近更名为 **Massive**；`api.polygon.io` 的端点仍然照旧响应）。
2. **SEC EDGAR**（免费、公开、无需 API key）。

```sql
SELECT
    sym,
    JSONLength(nearby_events(sym, t, 120)) AS n_events
FROM stockhouse.trades_embeddings
WHERE recon_score > 1.0
LIMIT 5;
```

用 `url()` 你**几乎**可以做到这件事。让它必须写成 UDF 的差别在于：

- **进程内组合。** Polygon 的结果和 EDGAR 的文件在一次 Python 调用里被去重、排序、截断。在 SQL 里串两次 `url()` 会迫使同样的逻辑塞进 `UNION ALL` 加下游的 `arrayJoin`/`groupArray` 管道——能干活，但丑得多。
- **认证放在环境里。** Polygon 的 API key 在池进程启动时从 `POLYGON_API_KEY` 读取，从不出现在 SQL 里。
- **每进程 LRU 缓存。** 每个池工作进程按 `(sym, minute, window)` 缓存近期结果。UI 里同一笔交易被悬停两次，只花一次 API 调用。
- **连接复用。** 每进程一个长生命周期的 `requests.Session()` 让 HTTP 连接在该工作进程存活期间（数小时）保持活着。

### `classify_trade`

给定 `(sym, t)`，通过 `nearby_events` 的内部逻辑抓取上下文，然后请 **Anthropic Claude** 对这笔异常交易最可能的成因做分类。返回一个带类型的 tuple：

```sql
WITH classify_trade('LLY', 1778777944818) AS c
SELECT c.1 AS cause, c.2 AS confidence, c.3 AS summary;
```

成因被限制在一个固定的分类法内：`earnings`、`m_and_a`、`halt`、`rumor`、`sector_move`、`block_trade`、`no_news_found`。我们通过 Anthropic 的 **tool-use** 机制来强制这一点。模型被要求调用一个工具，其 `input_schema` 在 `cause` 字段上带 `enum`，因此响应保证可解析，成因也保证是已知取值之一。不需要对自由文本做正则解析，也不需要「模型返回了某种接近 'earnings' 但多了几个词」这类后续补救逻辑。

还记得 webapp 里的相似度模态框吗？`classify_trade` 和 `nearby_events` 驱动了固定在该模态框顶部的 **「Why anomalous?」** 面板。当你打开一笔交易，面板并行命中两个 UDF 并展示：

- 一个带分类成因和置信度数字的徽标
- 一段由模型撰写的 1–2 句摘要
- 一份驱动该判断的新闻标题与文件清单

![Similarity modal showing the Why-anomalous panel with cause badge, summary, and event list](https://clickhouse.com/uploads/why_anomalous_ef01e5439a.png)

### 这件事为什么重要

`url()` 在 ClickHouse 里已经存在多年，很适合临时抓取。网络访问型 UDF 补上的是其余那部分拼图：有状态的客户端、认证的生命周期、多步管道、结构化的 LLM 输出、以及进程级缓存。「需要运行的代码」和「需要被查询的数据」之间的边界变得更薄了。

你可以把一个 200 行、带三次 API 调用和一段 LLM prompt 的 Python 函数放进一个 `SELECT`。不需要别人知道它的存在。

**想在自己的集群上试试？** 网络访问型 UDF 处于 private beta——联系 ClickHouse Cloud 支持来开通！

## 这件事有意思在哪里

大多数「流式数据上的 ML」架构都要交一笔集成税。模型住在一处，数据住在另一处，中间的胶水是它自己的一个系统。这个仓库里的设置把这一切压平了。只有一个 ClickHouse Cloud 集群、一个 2MB 的 Python 文件、以及一条把它们绑在一起的 DDL。

webapp 里每一块 UI 逻辑都是一个 SQL 查询。异常检测是系统里唯一的 ML，而它甚至不是「webapp 里的 ML」，它是一张表里的一列。「这个 symbol 最近一小时的异常程度如何」的计算、「用余弦距离找相似交易」的查询、按 symbol 的 p95 基线、以及让这一切保持新鲜的那些物化视图：全都是标准 SQL 特性，跑在标准 ClickHouse 表上。

Cloud 上的 executable UDF 并没有在 ClickHouse 之上再加抽象。它给了你一个让 Python 成为 SQL 一部分的办法。

## 复现它

完整项目在 <https://github.com/clickhouse/stock-anomaly-udf>。

```
stock-anomaly-udf/
├── notebook/   # Train the autoencoder, export weights, package the UDF zip
├── udf/        # The deployable bundle: main.py, model weights, deployment notes
├── sql/        # Source schema, the auto-embed MV, two refreshable baseline MVs
└── web/        # Next.js demo app
```

### 快速开始

1. **把 UDF 弄到你的集群上。**
   - 打包 `udf/embed_trade/` 的内容：
     ```bash
     cd udf/embed_trade && zip embed_trade.zip main.py requirements.txt *.pt
     ```
   - 通过 Cloud 的 UDF 部署 UI 上传。按 [`udf/cloud-deployment.md`](https://github.com/ClickHouse/stock-anomaly-udf/blob/main/udf/cloud-deployment.md) 配置。

2. **按顺序运行 SQL 文件：**
   ```sql
   :run sql/01_source_schema.sql
   :run sql/02_embeddings_mv.sql
   :run sql/03_score_baselines.sql
   :run sql/04_dim_baselines.sql
   ```

3. **回填历史数据**（可选）。用与 MV 相同的 SELECT 模式批量 INSERT 进 `trades_embeddings`，时间范围随意。第 2 步的 MV 会自动捕获之后每一次对 `default.trades` 的 INSERT。

4. **启动 webapp：**
   ```bash
   cd web
   cp .env.example .env.local   # fill in CH_HOST/PORT/USER/PASS/DB
   npm install
   npm run dev
   ```
   打开 <http://localhost:3000>。

`notebook/` 里的 notebook 端到端走一遍训练你自己的 autoencoder 的过程：把训练数据从 `default.trades` 流式写成 Parquet 分块、增量拟合 `StandardScaler`、带早停训练、并把产物压成可部署的 bundle。

## 试用 executable UDF

公开 beta 今天就在 ClickHouse Cloud 上线。如果你用它拼出了什么有意思的东西，告诉我们！

---

## 立即开始

有兴趣看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1447-get-started-today-sign-up&utm_blogctaid=1447)

## 总结

- **Executable UDF 把「模型在哪」这个问题消掉了。** 代码和模型文件随 zip 上传，长生命周期进程池把模型常驻内存，调用点就在 SQL 里；不再需要模型服务器、路由管道和回写逻辑这三件套。
- **真正的价值在于调用点的位置。** 放进物化视图，推理就变成「每行一次」的固定成本，与看板刷新次数无关；60 亿行回填稳定 3.5 万行/秒、无需手动扩缩容。
- **`executable_pool` 与 `TabSeparated` 是这套 demo 的选型，但不是唯一解。** pool 让模型常驻，TSV 简单直观；如果数据里满是 tab、换行和反斜杠，后来 GA 版本会推荐 `RowBinary`。
- **全局阈值在大基数数据上会失效。** 按 symbol 各自的终生 p95 定义异常，才能让「5% 左右」这个比例成为有意义的信号；基线表加可刷新的物化视图，把每小时一次的重算从页面加载路径上移走。
- **「异常」被标记出来之后，解释它需要外部信息。** 这就是网络访问型 UDF 的场景：在进程内组合多个 API、把凭据放在环境变量里、用 LRU 缓存和连接复用摊薄调用成本。
- 容易踩的坑：模型版本与历史数据的打分一致性、集合竞价这类极端值必须显式过滤、以及 LLM 输出必须靠 tool-use 的 `enum` 约束而不是正则解析。
