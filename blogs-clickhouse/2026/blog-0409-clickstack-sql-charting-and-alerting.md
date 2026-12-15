# ClickStack 的 SQL 图表与 SQL 告警

> 原文标题：ClickStack SQL Charting and Alerting
> 原文链接：https://clickhouse.com/blog/clickstack-sql-charting-and-alerting
> 发布日期：2026-05-13
> 原文作者：Drew Davis and Dale McDiarmid

---

## 核心要点

- ClickStack 新增 **SQL 可视化**与 **SQL 告警**：用任意 ClickHouse SQL 查询直接构建图表和告警，不再受预置查询构建器的能力上限约束。
- 查询构建器擅长常见场景，但团队一旦要算滚动基线、做统计异常检测、关联事件、计算 SLO，就必然超出它的表达能力——这是新增 SQL 模式的根本动因。
- 图表若要保持交互，关键在**查询参数与宏**：`{startDateMilliseconds:Int64}`、`{intervalSeconds:Int64}` 这类 ClickHouse 参数语法暴露看板状态，`$__filters`、`$__sourceTable` 这类宏注入过滤条件与源表。
- 宏的命名有意对齐 [ClickHouse Grafana 插件](https://github.com/grafana/clickhouse-datasource)，多数现有 Grafana SQL 查询可以几乎不改地搬进 ClickStack。
- SQL 告警把**整个判定逻辑下沉进查询**：查询自己算滚动均值与标准差，直接返回 `1` / `0`，告警配置里只剩「返回 1 就触发」。
- 示例中「当前错误数 > 前 30 个区间的滚动均值 + 2 倍标准差」这类判定，查询构建器几乎无法表达，而 SQL 只用了两个窗口函数。

## 导读

这篇文章讲的是 ClickStack 从「查询构建器」走向「原生 SQL」的两步：先用 SQL 做可视化，再把 SQL 直接当告警条件。作者给出的理由很实在——查询构建器为了易用必然牺牲表达力，而成熟团队迟早要算滚动基线、做统计检测、写自定义业务逻辑。文章重点讲了两件容易被忽略的机制：一是参数与宏如何让 SQL 图表在看板里保持动态（换时间范围、加过滤条件都不用改 SQL），二是 SQL 告警如何解读查询结果来决定触发。最后还有一个明确的设计取向：把复杂度放进 SQL，而不是放进越来越复杂的阈值配置界面。

---

## 引言

今天，我们在 ClickStack 中推出基于 SQL 的可视化与基于 SQL 的告警。用户现在可以用任意 ClickHouse SQL 查询构建图表和告警，在 ClickStack UI 里直接解锁强大得多的分析能力。

基于 SQL 的可视化让用户走出预置查询构建器的限制，在看板与探索性分析中充分运用 ClickHouse SQL。基于 SQL 的告警进一步延伸这一点：任何能用 SQL 表达的东西都可以作为告警条件，从滚动均值、异常检测，到分组统计检查和自定义的运维逻辑。

本文会探讨我们为什么要做这些能力、它们如何改变可观测性工作流，并通过若干示例演示 SQL 驱动的分析与告警在哪些地方尤其强大。

## 第一步：SQL 驱动的图表

通往 SQL 图表与 SQL 告警的旅程，始于一个简单的观察：查询构建器对常见工作流非常出色，但进阶用户几乎总会超出它的边界。

随着可观测性用例走向成熟，团队想计算滚动基线、构建统计异常检测、关联事件、计算 SLO，以及表达那些无法干净映射到预置 UI 控件的逻辑。查询构建器适合起步，但它们不可避免地在灵活性上做了交换以换取简单。

![按服务展示的 p99 延迟](https://clickhouse.com/uploads/99th_by_service_2a37d86d3b.png)

*查询构建器天生受限，只能覆盖用户查询需求的一个子集*

因为 ClickStack 构建在 ClickHouse 之上，支持裸 SQL 感觉更像是平台的自然延伸，而不是外挂上去的功能。SQL 图表让用户用上那些让 ClickHouse 如此强大的分析表达能力，同时仍然直接集成到看板、过滤器和可视化里。

虽然基于 SQL 的可视化也能做简单图表，但它真正的价值在于帮助用户走出直白的聚合，在可观测性工作流里直接施加更丰富的分析逻辑。

---

## 今天就上手

想看看 ClickStack 如何处理你的可观测性数据？在 ClickHouse Cloud 中几分钟就能开始使用 ClickStack，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=o11y&loc=blog-cta-566-get-started-today-sign-up&utm_blogctaid=566)

---

### 示例：用滚动基线检测异常

进阶可观测性团队最常见的需求之一，是相对**近期系统行为**而不是静态阈值来可视化异常。举例来说，一个结账端点耗时 800ms 在流量高峰时可能完全正常，但对一个轻量的内部服务就是高度异常。

有了基于 SQL 的图表，用户可以用 ClickHouse 窗口函数把滚动均值与标准差基线直接写进查询里。图表不再只画原始延迟，而是能显示某个服务的延迟何时偏离了它在时间上的期望区间。

```sql
WITH buckets AS (
  SELECT
    toStartOfInterval(
      Timestamp,
      INTERVAL {intervalSeconds:Int64} second
    ) AS ts,
    ServiceName,
    quantile(0.95)(Duration) / 1000000 AS p95_latency_ms
  FROM $__sourceTable
  WHERE Timestamp >= fromUnixTimestamp64Milli({startDateMilliseconds:Int64})
    AND Timestamp < fromUnixTimestamp64Milli({endDateMilliseconds:Int64})
    AND SpanKind = 'Server'
    AND $__filters
  GROUP BY
    ts,
    ServiceName
),

baselines AS (
  SELECT
    ts,
    ServiceName,
    p95_latency_ms,
    avg(p95_latency_ms) OVER (
      PARTITION BY ServiceName
      ORDER BY ts
      ROWS BETWEEN 12 PRECEDING AND 1 PRECEDING
    ) AS rolling_avg_latency_ms,
    stddevPop(p95_latency_ms) OVER (
      PARTITION BY ServiceName
      ORDER BY ts
      ROWS BETWEEN 12 PRECEDING AND 1 PRECEDING
    ) AS rolling_stddev_latency_ms
  FROM buckets
)

SELECT
  ts,                                      -- 时间戳列
  ServiceName,                             -- 分组名列
  p95_latency_ms,                          -- 序列值列
  rolling_avg_latency_ms,                  -- 序列值列
  rolling_avg_latency_ms
    + 3 * rolling_stddev_latency_ms
      AS upper_bound_latency_ms            -- 序列值列
FROM baselines
WHERE rolling_avg_latency_ms IS NOT NULL
ORDER BY ts ASC
```

这会产出张时间序列图：`ts` 被用作时间戳列，`ServiceName` 被当作分组列，每个数值列各画成一条序列。图表展示每个服务当前的 p95 延迟、滚动均值，以及一条统计上界。

![用 SQL 图表展示 p95 延迟、滚动均值与统计上界](https://clickhouse.com/uploads/sql_chart_f45569e162.png)

这样团队就能看出延迟是否正在偏离近期基线，而不必依赖一个对某个负载过敏、对另一个负载又过宽的固定阈值。这类分析在传统查询构建器里极难表达，因为它需要窗口函数、历史基线、分位数计算、分组时间序列逻辑和多阶段查询组合。而用裸 SQL，这些工作流变得直截了当。

眼尖的读者可能已经注意到，上面这条 SQL 里包含了针对查询时间范围、看板过滤器和源表选择的宏。从 Grafana 过来的用户可能还会觉得这些宏非常眼熟……

### 让 SQL 图表保持动态

静态 SQL 查询虽然有用，但可观测性看板仍然需要保持动态与可交互。图表需要自动响应看板的时间范围、间隔和过滤器，而不必用户每次看板变化就手动重写查询。

这正是查询参数与宏变得关键的地方。

查询参数把看板状态直接暴露给 SQL 查询，包括看板开始时间、结束时间和间隔大小等值。它们使用 ClickHouse 的参数语法，例如 `{startDateMilliseconds:Int64}` 和 `{intervalSeconds:Int64}`，让查询动态适配当前看板上下文。

宏建立在参数之上，为常见可观测性工作流提供简写表达式。例如 `$__filters` 和 `$__sourceTable` 这类宏，会自动把看板过滤器和源表引用注入查询。时间过滤与分桶宏则进一步简化动态时间序列可视化的创建。

我们构建基于 SQL 的可视化时的目标之一，是让体验对现有 Grafana 与 ClickHouse 用户而言立刻感到熟悉。因此，许多受支持的宏有意沿用了 [ClickHouse Grafana 插件](https://github.com/grafana/clickhouse-datasource)的约定。在很多情况下，用户可以把 Grafana 里已有的 SQL 查询直接拿到 ClickStack，改动极小或完全不用改就能工作。

这种兼容性对我们来说是一项重要的设计理念。团队已经在运维查询、看板和告警逻辑上投入了大量时间，我们希望基于 SQL 的可视化能自然融入现有工作流，而不是迫使用户从头重写一切。

这些宏同样确保 SQL 图表在看板内保持完全可交互。当用户改变看板时间范围、应用过滤器或切换底层 source 时，SQL 查询会自动适配，反映新的上下文。

回到前面的可视化与查询：如果我们应用一个看板时间范围和服务级过滤器，宏会在保留可视化逻辑的同时，自动把对应的 SQL 条件注入查询执行中。

[观看演示视频：SQL 图表如何随看板时间范围与服务级过滤器自动适配](https://clickhouse.com/uploads/clickstack_sql_filtering_a84b8a14c2.mp4)

想了解受支持的宏与查询参数的完整清单，请参阅 SQL 可视化文档：[SQL-based visualizations documentation](https://clickhouse.com/docs/use-cases/observability/clickstack/dashboards/sql-visualizations)。

### 图表如何解读查询结果

基于 SQL 的可视化对查询逻辑提供了完全的灵活性，但 ClickStack 仍需理解返回的查询列应如何映射到可视化元素上。这个映射既取决于可视化类型，也取决于查询返回的数据类型。例如对折线图与堆叠柱状图来说，第一个 `Date` 或 `DateTime` 列被解释为时间戳轴，数值列被画成序列值，而 String、`Map` 和 `Array` 列被当作分组维度，从而允许按组渲染出不同的线或柱。

其他可视化类型，例如饼图、数字和表格，使用略有不同的映射规则。关于查询结果在各可视化类型下如何被解释的完整说明，请参阅文档中的[查询结果如何被绘制](https://clickhouse.com/docs/use-cases/observability/clickstack/dashboards/sql-visualizations#how-results-are-plotted)一节。

{{< figure src="/images/posts/clickhouse/blog-0409-clickstack-sql-charting-and-alerting/01-flow.svg" caption="SQL 告警的执行链路：查询参数与宏先被看板上下文填充，SQL 自行算完判定逻辑并返回 1/0，ClickStack 只负责按分组维度解读最后那个数值列并决定是否触发。" >}}

## 第二步：SQL 驱动的告警

基于 SQL 的图表大幅扩展了用户可以可视化的范围，而基于 SQL 的告警才是真正产生运维影响的地方。

去年，我们在 ClickStack 中引入了原生告警支持，并集成了 PagerDuty、Incident.io 等平台，让团队可以直接从搜索和图表构建告警。这让在 ClickStack 内针对日志、trace 和指标定义阈值型告警变得很容易。

但归根到底，告警的表达力永远受限于它底下查询能力的上限。

传统阈值告警对直白的条件很有效，但可观测性团队越来越希望对更高级的运维模式做告警：他们想检测相对滚动基线的异常、识别行为的突变、把多个信号关联起来，或者基于统计分析而不是固定值来构建告警。

历史上，这往往迫使团队维护一套独立的工具（例如 Grafana）专门做高级告警，尽管 ClickHouse 早已是他们的主要可观测性数据存储。

基于 SQL 的告警是 SQL 驱动图表的自然演进。一旦用户能在 SQL 可视化里表达任意分析逻辑，他们就能把同样的能力直接用于告警。

SQL 告警当然仍可用于更丰富的阈值型条件，例如对滚动均值或动态计算的基线做告警；但它真正的威力在于把复杂度搬进查询本身，而不是搬进阈值配置。

![在 ClickStack 中用 SQL 定义告警条件](https://clickhouse.com/uploads/sql_chart_alert_f3287f11d8.png)

SQL 查询可以封装整个告警判定，而不只是返回一个原始指标再拿去和静态阈值比较。查询可以回看此前的时间窗口、计算统计边界、对比历史行为，最终返回一个二元结果，例如 1 或 0，表示告警条件是否应该触发。

这从根本上改变了告警逻辑的表达方式。用户不必再配置越来越复杂的阈值规则，而是可以在查询内部直接运用 ClickHouse 的完整分析能力。

### 示例：用滞后均值做异常检测

举个例子，考虑检测错误量的突然尖峰（相对历史行为而言）。

与其在错误数超过固定阈值时告警，我们可以先在之前若干区间上计算滚动均值与标准差，再判断当前桶是否显著偏离其近期基线。

```sql
WITH buckets AS (
  SELECT
    toStartOfInterval(
      Timestamp,
      INTERVAL {intervalSeconds:Int64} second
    ) AS ts,
    countIf(StatusCode = 'Error') AS error_count
  FROM $__sourceTable
  WHERE Timestamp >= fromUnixTimestamp64Milli({startDateMilliseconds:Int64})
        - toIntervalSecond({intervalSeconds:Int64} * 30)
    AND Timestamp < fromUnixTimestamp64Milli({endDateMilliseconds:Int64})
    AND SpanKind = 'Server'
    AND $__filters
  GROUP BY ts
  ORDER BY ts
),

baselines AS (
  SELECT
    ts,
    error_count,
    avg(error_count) OVER (
      ORDER BY ts
      ROWS BETWEEN 30 PRECEDING AND 1 PRECEDING
    ) AS rolling_avg,
    stddevPop(error_count) OVER (
      ORDER BY ts
      ROWS BETWEEN 30 PRECEDING AND 1 PRECEDING
    ) AS rolling_stddev
  FROM buckets
)

SELECT
  ts,
  if(
    error_count > rolling_avg + (2 * rolling_stddev),
    1,
    0
  ) AS anomaly_detected
FROM baselines
WHERE rolling_avg IS NOT NULL
ORDER BY ts ASC
```

*这条查询先把失败请求按时间区间分桶，并计算每个区间的错误总数；然后用 ClickHouse 窗口函数在之前 30 个区间上算出滚动均值与标准差；最后把当前错误数与该滚动基线比较，当当前区间超出滚动均值两倍标准差以上时返回 1，否则返回 0。*

这里，SQL 查询本身就完整封装了告警逻辑。不必先可视化原始错误数再在外部配置固定阈值，查询自己判断当前区间相对近期历史是否构成统计上显著的异常。

告警配置本身于是变得极其简单：如果查询返回 1，告警就触发。

这种做法解锁了范围大得多的告警策略，因为复杂度活在 SQL 里，而不是活在能力受限的告警配置模型里。

![传统阈值告警需要在外部配置固定的比较值](https://clickhouse.com/uploads/threshold_alerting_9dffb1f964.png)

### 告警如何解读查询结果

SQL 告警的工作方式是检查 SQL 查询返回的结果，并判断哪些值应当被拿来与配置的阈值比较。对折线图、堆叠柱状图这类时间序列可视化，ClickStack 把返回的时间戳列识别为评估桶，并针对每个区间独立评估查询返回的**最后一个**数值列。任何非数值列都被当作分组维度，从而允许按服务、环境或其他分组键分别触发告警。关于告警何时会触发的完整规则，请参阅[我们的文档](https://clickhouse.com/docs/use-cases/observability/clickstack/alerts#sql-result-interpretation)。

与基于 SQL 的可视化一样，SQL [告警查询完全支持查询参数](https://clickhouse.com/docs/use-cases/observability/clickstack/alerts#query-params)与宏。这确保告警保持动态，并自动适配看板时间范围、评估间隔和过滤器。多数情况下，查询应当同时包含间隔宏与时间范围过滤，这样每次告警评估都限定在配置的执行窗口内，而不是每次都扫描整个数据集。

> 💡 **译注**：这里有个容易踩的坑——告警只取**最后一个数值列**。上面异常检测的示例把 `ts` 放第一、`anomaly_detected` 放最后正好合用；但如果你在中间插入了 `rolling_avg`、`error_count` 之类的诊断列并且没把它们挪到前面，告警就会去评估一个不是你想要的列，而且不会报错。

## 结论

基于 SQL 的告警是 SQL 驱动图表的自然演进。一旦用户能在可视化里表达任意分析逻辑，把同样的能力延伸到告警就成了显而易见的下一个环节。

---

## 总结

- **两步走的路径很清楚**：先让图表能跑裸 SQL（保留参数与宏以维持交互性），再把同一套 SQL 直接当作告警条件。两者共用查询构造与结果解读机制。
- **宏与参数的兼容性是迁移成本的关键**：`$__filters`、`$__sourceTable` 等命名与 ClickHouse Grafana 插件对齐，多数现有 Grafana 查询能几乎不改地搬过来，这是团队愿意迁移的现实前提。
- **把复杂度放进查询，而不是放进配置**：滚动均值 + 标准差 + `if(...)` 返回 1/0，让告警配置退化成「返回 1 就触发」，比堆叠阈值规则更可维护、也更可测试。
- **结果解读规则要记牢**：时间序列图上第一个时间戳列是评估桶，**最后一个数值列**是被评估的值，其余非数值列是分组维度。查询里列的顺序会直接影响告警行为。
- **别忘了时间范围**：告警查询应同时带上间隔宏与时间过滤，否则每次评估都会全量扫描，延迟和成本都会失控。
