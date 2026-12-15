# 用时序基础模型在 ClickHouse 里做预测与异常检测

> 原文标题：ClickHouse forecasting and anomaly detection with time series foundation models
> 原文链接：https://clickhouse.com/blog/clickhouse-time-series-foundation-models
> 发布日期：2026-11-17

---

## 核心要点

- 通过**可执行 UDF** 把 [TimesFM 3.0](https://huggingface.co/google/timesfm-3.0-pytorch) 接到 ClickHouse：三个函数 `aiForecast`、`aiForecastMultivariate`、`aiDetectAnomalies` 只收 `Array(Float64)`（可以是 CTE、子查询、JOIN 或聚合结果，不必是表列），推理跑在进程之外的 Python 服务里，SQL 只负责聚合、按时间分桶与排序。
- 预测返回未来每一步的 `(expected, lower_bound, upper_bound, quantiles)` 命名元组：中位数是 `expected`，`q10`–`q90` 构成名义 80% 区间，九个分位数全部来自**同一次**模型调用。
- 异常分数 = 预测误差绝对值 ÷ 中位数到同侧区间边界的距离，并带数值下限；`threshold=3` 过滤的是分数，**不是置信水平**，异常分数永远以 `q10`/`q90` 为参照，换分位数不会改变它。
- 预测 `CA_1` 逐日销量的例子用 730 天历史外推 28 天，每个 store 一次模型请求；`max_threads = 1` 是因为 demo 的模型服务同时只接受一个推理请求。
- 提供已知未来事件（`future_covariates` 里的 `is_event_day`）后，圣诞节当天十个 store 里九个的异常分数落到阈值 3 以下：例如 `TX_2` 中位数从 3520 降到 1384、分数从 8.65 降到 2.71。
- 附带的 TimesFM 3.0 权重有**非商业、非生产**限制；这些函数属于 demo，还不是 ClickHouse 内置的 AI functions。

## 导读

时序数据落在 ClickHouse 里是常态，但「给每条序列训一个 ARIMA」这种经典做法在序列数上万之后就无法维护。时序基础模型（TSFM）提供的是另一条路：在海量序列上预训练一次，面对新序列时零样本直接出预测，同一个预测还能反过来给历史观测打异常分。这篇文章给出的是工程接口而非模型原理——怎么用可执行 UDF 把 TimesFM 3.0 包进 SQL、数据网格（时间粒度与顺序）由谁负责、预测与异常分数分别怎么读、以及已知未来事件如何作为协变量参与推理。读完你能判断这套方案在你的场景里能不能落地，以及哪些边界必须先想清楚。

---

ClickHouse 是时序数据的常见归宿，从日志和基础设施指标，到销售数据和客户活跃度都是如此。我们自己的内部日志平台 [LogHouse](https://clickhouse.com/blog/a-quadrillion-rows-across-the-three-cloud-scaling-loghouse) 存着超过一千万亿行时序数据。预测未来取值、发现异常观测，是这类数据的常见任务；但随着序列数量增长，为每个服务、每个客户、每个产品分别训练并维护一个独立的经典时序模型（比如 ARIMA）会变得很困难。

时序基础模型（TSFM）有望消掉这种「逐序列训练」的要求：它们在海量序列上预训练，能仅凭新序列的历史做零样本预测，而这些预测同样可以用来标记偏离预期的观测。这让它们天然契合 ClickHouse 的实时分析和数据仓库负载——构建每条序列所需的聚合、时间分桶和过滤，SQL 本来就已经在做。

本文通过可执行用户定义函数（executable UDF）把 [TimesFM 3.0](https://huggingface.co/google/timesfm-3.0-pytorch) 接到 ClickHouse 上。作为示例，我们用 [M5 数据集](https://www.kaggle.com/competitions/m5-forecasting-accuracy/data)中的零售销量记录来预测每日需求，并识别出历史上不寻常的观测。

## 环境准备 {#setup}

配套的 [`clickhouse-timeseries-ai`](https://github.com/clickhouse/clickhouse-timeseries-ai) 仓库包含一个 TimesFM 模型服务、ClickHouse 可执行 UDF 的定义，以及一份 Docker Compose 配置。你需要 Git、带 Compose v2 的 Docker，以及首次构建和下载模型时的网络访问。起步阶段请预留约 8 GB 可用内存和数 GB 磁盘空间；这不是实测出的最低值。不需要 GPU。

克隆仓库并启动 demo：

```bash
git clone https://github.com/ClickHouse/clickhouse-timeseries-ai.git
cd clickhouse-timeseries-ai
docker compose up --build -d --wait --wait-timeout 1200
```

这会启动 ClickHouse 和模型服务、下载一个固定版本的 checkpoint，并注册这些函数。默认配置使用 CPU 推理，并把权重缓存下来供后续启动复用。

TimesFM 推理在 ClickHouse 进程之外运行。一个可执行的 Python UDF 接收数值数组，通过 HTTP 发给模型服务，再把响应转成 ClickHouse 的数组与元组。该服务暴露两个端点：

```
/v1/timeseries/forecast
/v1/timeseries/anomalies
```

预测功能本质上是对 `timesfm3.TimesFM3Evaluator.predict_batch` 的包装。下文的例子都不做训练或微调。

{{< figure src="/images/posts/clickhouse/blog-0364-clickhouse-time-series-foundation-models/01-flow.svg" caption="调用链路：SQL 负责把事件聚合成按时间排好序的数值数组，可执行 UDF 原样转交给外部的模型服务，TimesFM 返回的元组数组再回到 SQL，继续参与 JOIN、过滤与入库。" >}}

下载到的 TimesFM 3.0 权重带有[非商业、非生产用途限制](https://huggingface.co/google/timesfm-3.0-pytorch/blob/43046b85ec22d584a13f8098c2ed39c889e129c2/LICENSE)。在把这套方案用于本地评估之外的场景前，请先核对适用的模型条款。这些函数属于 demo，还不是 ClickHouse 内置的 [AI functions](https://clickhouse.com/docs/reference/functions/regular-functions/ai-functions)（目前还不是！）。

### SQL 接口

这些函数以**完整序列**为操作对象：

```
aiForecast(values, horizon)
aiForecastMultivariate(targets, horizon, past_covariates, future_covariates)
aiDetectAnomalies(values, options_json)
```

`values` 的类型是 `Array(Float64)`。输入不必是字面量数组或存储的数组列：它可以是由 CTE、子查询、JOIN 或聚合查询结果构造出来的 SQL 表达式。举例来说，一条查询可以先过滤并把事件聚合成每日总量，把这些总量收集成按时间排序的数组，然后直接传给 `aiForecast`。函数拿到的是最终数组，而不是表名或查询字符串。

预测返回一个命名元组数组 `(expected, lower_bound, upper_bound, quantiles)`，未来每一步对应一个元素。`expected` 是中位数；上下界分别是 `q10` 和 `q90`，构成名义 80% 的预测区间。`quantiles` 以 `(level, value)` 对的形式包含 TimesFM 原生的全部九个分位数，即 `q10` 到 `q90`。所有取值都来自同一次模型调用。

SQL 辅助函数 `aiForecastQuantile(prediction, 0.8)` 可以从某个预测步里取出 `q80`，比如在库存计划中采用更激进的需求估计。`aiForecastInterval(prediction, 0.6)` 返回名义 60% 区间对应的 `q20`–`q80` 边界。这些辅助函数只是从返回的元组里挑值，不会再次调用模型。不支持的分位数或区间——包括从这个 checkpoint 索要 95% 区间——会直接报错，而不会在其输出范围之外做外推。

多变量输入是 `Array(Array(Float64))`，每条目标序列或每个额外输入特征对应一个内层数组。目标序列是要预测的取值序列，比如每日销量；输入特征提供上下文，比如促销排期或活动日标记。历史通道按时间对齐。已知未来协变量还必须覆盖整个预测区间。结果里每条目标各有一个预测数组。这样就能表达「一组相关的需求序列 + 一份促销日历」。

`aiDetectAnomalies` 在 `options_json` 里接受可选的 `past_covariates` 和 `future_covariates` 数组，每个特征一个内层数组。所有输入覆盖相同的已观测日期；服务会把每个已知未来通道补齐到每个被打分窗口的末尾，但目标值只提供到该窗口的预测起点。输出仍是单个对齐的数组。这段描述相当密——完整的例子见下文逐日销量预测一节，其中 `future_covariates` 形如 `[0,0,0…1,0…]`，表示已知的未来事件，此处即圣诞节假期。

模型拿到的是**有序的数值**，不是时间戳或表名。聚合方式、采样间隔、缺失周期处理和每条序列的排序，都由 SQL 决定。因此 horizon 为 28 时，对日粒度输入意味着 28 天，对小时粒度输入就意味着 28 小时。无论是 UDF 还是模型，都不会从源表推断时间网格。

> 💡 **译注**：为什么要把「时间网格」的责任硬性推给 SQL？因为基础模型看到的是等间隔浮点数序列，它并不知道第 3 个点和第 4 个点之间隔了多久，也不知道中间漏了几天。如果让模型去猜网格，一旦源表里的日期有空洞（比如某个门店某天闭店没有记录），模型就会把「隔了三天」当成「隔了一天」来学趋势，预测结果会静默地错位。让 SQL 用 `arraySort` 显式排序、用 `horizon` 显式声明步数，等于把「时间语义」留在数据库侧、把「数值建模」交给模型，两边的契约只有一条：你给我按时间排好的数，我还你按同样步长排好的预测。

## 预测逐日销量 {#forecasting_daily_sales}

M5 包含十家 Walmart 门店在 5 年间（2011-01-29 到 2016-04-24）所售商品的逐日单位销量。M5 有可能被包含在模型的训练数据里，但我们此处的目标是演示如何用时序模型，而不是证明它的有效性。本例中，`m5.store_daily` 保存数据集中所代表商品的逐日总量，列为 `store_id`、`day` 和 `units`：

|  | `store_id` | `date` | `units` |
| ----: | :---- | :---- | ----: |
| `1` | `WI_1` | `2016-04-24` | `4874` |
| `2` | `CA_1` | `2016-04-24` | `6113` |
| `3` | `CA_2` | `2016-04-24` | `6082` |
| `7` | `TX_1` | `2016-04-24` | `4033` |

下面这条查询用截至 2016 年 3 月 27 日的 730 天观测，为每家门店预测随后 28 天：

```sql
SELECT
    store_id,
    aiForecast(
        arrayMap(p -> p.2, arraySort(p -> p.1, groupArray((day, units)))),
        toUInt32(28)
    ) AS forecast
FROM m5.store_daily
WHERE day >= toDate('2014-03-29') AND day < toDate('2016-03-28')
GROUP BY store_id
ORDER BY store_id
SETTINGS max_threads = 1;
```

`groupArray` 把每家门店的观测收集起来。对 `(day, units)` 元组排序，让它们的顺序在 `arrayMap` 提取数值之前就是显式的。每家门店产生一次模型请求，并拿回 28 个预测元组，对应 3 月 28 日到 4 月 24 日。`max_threads = 1` 是为了配合本 demo 的模型服务——它同时只接受一个活跃的推理请求。

![](https://clickhouse.com/uploads/timeseries_ai_nov2026_image1_891e044697.png)

图中展示了 `CA_1` 输入历史的最后 42 天以及随后的 28 个预测日。白线包含留出期内的实际销量；这些观测并没有提供给模型。阴影带是原生的 `q10`–`q90` 区间，名义覆盖率为 80%。

返回的数组可以用 `ARRAY JOIN` 展开，并关联到未来的日期上。从这一步起，预测就是普通的查询结果：它们可以和商品或门店维度做 JOIN，可以和随后观测到的销量做对比，也可以写入一张表供下游查询。同样的查询结构也适用于从交易或事件数据聚合出来的序列，而不仅是预先准备好的日粒度表。

对于已经存下来的预测数组，`arrayMap(p -> aiForecastQuantile(p, 0.8), forecast)` 会取出每个未来步的 `q80`。换一个分位数不需要重新预测，也不会改变中位数或其他分位数。

## 异常检测 {#anomaly_detection}

预测同样能提供一个期望值，用来和已经到达的观测做比较。`aiDetectAnomalies` 就是把这种做法用到历史数据上：它用更早的观测预测一个留出窗口，把预测与实际值比较，然后推进到下一个窗口。观测值只在它所在的窗口被打分之后，才成为上下文的一部分。

下面这条查询对每家门店输入数据的最后 180 天按 7 天窗口打分。`score_last_n` 决定有多少个尾部观测会得到分数，它不限制模型可用的历史长度。结果与原始序列对齐，因此可以用 `arrayZip` 把它和日期、实际销量重新拼起来：

```sql
SELECT
    store_id,
    point.1 AS day,
    point.2 AS observed,
    point.3.expected AS expected,
    point.3.anomaly_score AS anomaly_score
FROM
(
    SELECT
        store_id,
        arrayJoin(arrayZip(
            arrayMap(p -> p.1, points),
            arrayMap(p -> p.2, points),
            aiDetectAnomalies(
                arrayMap(p -> p.2, points),
                '{"score_last_n":180,"horizon":7,"threshold":3}'
            )
        )) AS point
    FROM
    (
        SELECT
            store_id,
            arraySort(p -> p.1, groupArray((day, units))) AS points
        FROM m5.store_daily
        WHERE day >= toDate('2013-10-28')
        GROUP BY store_id
    )
)
WHERE point.3.is_anomaly = 1
ORDER BY anomaly_score DESC
LIMIT 10
SETTINGS max_threads = 1;
```

该函数为每个输入观测返回 `(expected, lower_bound, upper_bound, anomaly_score, is_anomaly)`。未被打分的上下文位置，其预测和分数都是 null。分数是预测误差绝对值，除以中位数到同侧区间边界的距离，并带一个数值下限。它不是一个概率：`threshold=3` 过滤的是大于 3 的分数，而不是指定置信水平。异常分数始终以 `q10` 和 `q90` 作为参照边界。为其他查询选择不同的预测分位数或区间，不会改变这个参照、分数或异常阈值。

以下是从 M5 返回的部分行（分数越高表示数据越异常）：

| 门店 | 日期 | 实际销量 | 预测中位数 | 异常分数 |
| :---: | :---: | :---: | :---: | :---: |
| TX_2 | 2015-12-25 | 0 | 3,520 | 8.65 |
| WI_3 | 2015-12-25 | 1 | 3,074 | 8.37 |
| CA_2 | 2016-03-19 | 2,779 | 6,021 | 7.82 |
| CA_2 | 2016-03-20 | 2,300 | 5,827 | 7.79 |

![](https://clickhouse.com/uploads/timeseries_ai_nov2026_image2_0138c30cee.png)

上方子图把观测与前序历史给出的预测放在一起比较。下方子图展示对应的归一化误差和阈值 3。被高亮的观测是来自 M5 的真实值，不是注入的事件。

圣诞节当天各门店记录到的销量都非常低。仅用历史做预测时，模型并没有拿到节假日排期。`CA_2` 在 3 月的观测同样远低于预测，但日历并没有标明那些日期上有事件。SQL 可以把这些被标记的行与其他可能解释变化的记录做 JOIN。单看模型分数并不能确认那是缺货、闭店还是数据问题。M5 没有异常的真值标签，所以这些行演示的是打分流程，而不是检测准确率。

### 提供已知的未来事件

已知未来特征可以描述预期事件，比如节假日、计划闭店、促销或维护窗口。一个 `is_event_day` 标记会在历史与预测窗口中同时标出所选事件的日期。模型收到的是对齐后的数值，不是事件名称；UDF 里没有任何特殊的节假日逻辑。当不同事件类型的影响不同时，应当使用彼此独立的特征通道，而不是把所有节假日或事件合并成一个标记。

作为一个实测例子，我们对全部十家门店重复 2015 年 12 月 23–29 日这 7 天的打分窗口，分别在带圣诞节事件标记和不带的情况下各跑一次。两次运行使用相同的 786 天前序观测、模型 checkpoint、`q10`–`q90` 分数参照和阈值 3。唯一新增的输入就是事件日标记。

复现脚本从 M5 的 `calendar.csv` 加载 `m5.event_calendar`，每个日期一行。本实验中，只要任一事件名字段等于 `Christmas` 则 `is_event_day=1`，否则为 0。把日历 JOIN 到销量上，可以让所选事件与每个观测保持对齐：

```sql
WITH ordered_store_history AS (
    SELECT
        s.store_id AS store_id,
        arraySort(p -> p.1,
            groupArray((s.day, s.units, c.is_event_day))
        ) AS points
    FROM m5.store_daily AS s
    INNER JOIN m5.event_calendar AS c ON s.day = c.day
    WHERE s.day >= toDate('2013-10-28')
      AND s.day < toDate('2015-12-30')
    GROUP BY s.store_id
),
store_series AS (
    SELECT
        store_id,
        arrayMap(p -> p.1, points) AS days,
        arrayMap(p -> p.2, points) AS observed_units,
        arrayMap(p -> toFloat64(p.3), points) AS event_flags
    FROM ordered_store_history
),
scoring_requests AS (
    SELECT
        store_id,
        days,
        observed_units,
        arrayJoin([0, 1]) AS with_calendar,
        toJSONString(CAST(
            (7, 7, 3, if(with_calendar = 1,
                [event_flags], CAST([], 'Array(Array(Float64))'))),
            'Tuple(score_last_n UInt32, horizon UInt32, threshold Float64, future_covariates Array(Array(Float64)))'
        )) AS options_json
    FROM store_series
),
scored_history AS (
    SELECT
        store_id,
        with_calendar,
        days,
        observed_units,
        aiDetectAnomalies(observed_units, options_json) AS scores
    FROM scoring_requests
)
SELECT
    store_id,
    any(observed) AS observed_units,
    round(maxIf(score.expected, with_calendar = 0), 0) AS history_only_median,
    round(maxIf(score.expected, with_calendar = 1), 0) AS with_calendar_median,
    round(maxIf(score.anomaly_score, with_calendar = 0), 2) AS history_only_score,
    round(maxIf(score.anomaly_score, with_calendar = 1), 2) AS with_calendar_score
FROM scored_history AS h
ARRAY JOIN
    h.days AS day,
    h.observed_units AS observed,
    h.scores AS score
WHERE day = toDate('2015-12-25')
GROUP BY store_id
ORDER BY store_id
SETTINGS max_threads = 1;
```

`toJSONString` 把命名元组序列化进 options 对象。它的 `future_covariates` 字段只含一个特征数组：`is_event_day`。这里没有仅历史特征，所以 `past_covariates` 被省略。打分服务能看到 12 月 23–29 日的事件排期，但看不到那几天的销量。说到底，这就是「把已知的未来事件提供给模型、让它在预测时考虑」的做法。

圣诞节当天的分数在十家门店里有九家降到未变的阈值以下。而在仅用历史的运行中，十家全部被标记。两个圣诞节的例子如下：

| 门店 | 实际销量 | 仅历史的中位数 | 带日历的中位数 | 仅历史的分数 | 带日历的分数 |
| :---: | :---: | :---: | :---: | :---: | :---: |
| TX_2 | 0 | 3,520 | 1,384 | 8.65 | 2.71 |
| WI_3 | 1 | 3,074 | 749 | 8.37 | 1.45 |

![](https://clickhouse.com/uploads/timeseries_ai_nov2026_image3_f05e7624a8.png)

日历帮助模型预判了这次下滑，但没能完全预测出接近零的销量。`TX_2` 的零销量仍然低于考虑日历后的 `q10` 边界 874 件；只是它的归一化误差不再超过 3。`CA_2` 仍被标记，分数为 3.50。这是一次独立的、考虑日历的比较，并不改变上面仅用历史的结果，也不足以证明通用的异常检测准确率。

## 在分析工作流里使用这些结果 {#using_the_results_in_an_analytics_workflow}

这个接口契合实时分析系统或数据仓库中已经在做的工作。交易和事件数据可以在 ClickHouse 里聚合成规则序列，并可选地用物化视图在数据到达时维护这些聚合。一条查询选出历史并触发推理，而返回的预测仍然可以被 SQL 用于过滤、JOIN 和进一步聚合。

对于周期性工作流，预测结果可以和它的预测起点、模型版本一起存下来，然后在有新数据到达时与实际值比较。近期观测可以放在有界的滑动窗口里做打分，同时保留更早的历史作为上下文。这样就避免了每次运行都对整张表重新打分。这个 demo 不会调度这些查询，也不会自动维护预测表；这些是应用侧需要单独做的选择。

模型服务依然是查询路径上的外部依赖。上下文长度、序列数量、推理容量和请求超时都需要有上界。本文的 SQL 例子使用的是历史数据，并不能说明流式场景的延迟或生产吞吐。区间覆盖率和打分阈值也需要针对你的实际用途做核对。

## 结论 {#conclusion}

我们把 ClickHouse 接到了时序基础模型上，并用 SQL 完成需求预测、异常检测和已知未来事件的提供，从而帮助解释预期的变化。ClickHouse 负责准备并排序数据，模型负责在不做逐序列训练的前提下给出预测。预测以普通查询结果的形式返回，随时可以在数据库里做 JOIN、过滤和进一步的时序分析。

同一套「SQL 到模型」的做法，也可以把 ClickHouse 接到表格基础模型上，对结构化行做预测。在后续文章里，我们会探讨如何在 ClickHouse 中准备表格输入、调用表格基础模型，并在 SQL 里使用它的预测。

---

## 立即开始

想看看 ClickHouse 在你自己的数据上表现如何？几分钟内即可上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-3054-get-started-today-sign-up&utm_blogctaid=3054)

---

## 总结

- **接口的契约是数组，不是表。** UDF 收 `Array(Float64)`、还 `Array(Tuple)`，所以聚合方式、采样间隔、缺失周期和排序全部留在 SQL 里；horizon 的单位由输入粒度决定，UDF 与模型都不会去推断时间网格。
- **零样本意味着不训练，但不等于免费。** 每次预测或打分都是一次真实的模型调用，`max_threads = 1` 之类的限制来自模型服务的并发上限，而不是 ClickHouse 的瓶颈；序列多、调用密时服务容量必须单独规划。
- **预测与异常分数读的不是同一个东西。** 预测的区间是 `q10`–`q90`（名义 80%），可以用 `aiForecastQuantile` / `aiForecastInterval` 从同一份结果里取其他分位数；异常分数则固定以 `q10`/`q90` 为参照、以 3 这类阈值过滤，且它不是概率。混用这两个概念会得到错误的结论。
- **已知未来事件是提升精度最便宜的手段。** 加上 `is_event_day` 后，十个门店里九个的圣诞异常分数降到阈值以下，`TX_2` 的中位数从 3520 修正到 1384；但日历只帮模型「预判下滑」，并不会让接近零的销量变得不异常。
- **模型只能指出「偏离」，不能给出「原因」。** 被标记的行需要回 SQL 与其他记录 JOIN，才能区分缺货、闭店还是数据问题；M5 没有异常真值标签，所以文中展示的是打分工作流，不是检测准确率。
- **生产化的边界要先划清。** 模型服务在查询路径上是外部依赖，上下文长度、序列数、推理容量、超时都要设上限；demo 不负责调度查询或维护预测表，且 TimesFM 3.0 权重是非商业、非生产许可。

一句话概括：让 SQL 管好时间网格，让基础模型只管数值——这是把零样本时序预测塞进数据仓库的最小接口。
