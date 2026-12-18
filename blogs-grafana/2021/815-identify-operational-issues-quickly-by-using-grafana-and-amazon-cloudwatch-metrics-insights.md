# 用 Grafana 与 Amazon CloudWatch Metrics Insights 快速定位运维问题

> 原文标题：Identify operational issues quickly by using Grafana and Amazon CloudWatch Metrics Insights
> 原文链接：https://grafana.com/blog/identify-operational-issues-quickly-by-using-grafana-and-amazon-cloudwatch-metrics-insights/
> 发布日期：2021-12-16
> 原文作者：Erik Sundell（Grafana Labs 软件工程师）、Omur Kirikci（Amazon CloudWatch 高级产品经理）

---

## 核心要点

- CloudWatch Metrics Insights 于 2021 年 11 月进入 Preview，是一套基于 SQL 的查询引擎，可在数百万条运维指标上实时做聚合与趋势分析。
- 集成随 Grafana 8.3 发布（Grafana 8.3 于 2021-12-01 发布），开源版 Grafana 已可用，Amazon Managed Grafana 随后跟进。
- 查询走 CloudWatch 的 `GetMetricData` API，因此已经配好 CloudWatch 数据源的 Grafana 无需任何额外配置。
- 相比沿用两年的 SEARCH 表达式，Metrics Insights 把 `GROUP BY`、`ORDER BY ... DESC`、`LIMIT` 下推到服务端，可直接写「TOP N」这类查询。
- 查询有 Builder 可视化模式与 Code 手写 SQL 模式两条路径，两种模式都支持 Grafana 模板变量，也都能驱动 Grafana Alerting（8.0 引入的统一告警）。

## 导读

这是 Grafana 与 AWS 合作完成的一次数据源能力升级：CloudWatch 的用户不再只能用 SEARCH 表达式列出指标名，而是可以直接写一段带聚合、排序、限流的 SQL。文章先交代 Metrics Insights 是什么、能解决什么（以「在上千台 EC2 里找出 CPU 最高的五台」为例），再落到 Grafana 里的具体操作——如何选 Metric Query、Builder 与 Code 两种模式各自怎么用、模板变量怎么套进去。读完你能判断自己现有的 CloudWatch 面板与告警是否值得迁到这套查询上，以及迁移的成本在哪里。

---

Amazon CloudWatch 最近[发布](https://aws.amazon.com/about-aws/whats-new/2021/11/amazon-cloudwatch-metrics-insights-preview/)了 Metrics Insights（Preview）——一个快速、灵活、基于 SQL 的查询引擎，让你能实时在数百万条运维指标中发现趋势与模式。借助 Metrics Insights，你可以轻松查询并分析指标，从而更清楚地了解基础设施与大规模应用的运行状况和性能。这项能力现在也已能在[开源版 Grafana](https://grafana.com/oss/?pg=identify-operational-issues-quickly-by-using-grafana-and-amazon-cloudwatch-metrics-insights&plcmt=in-text) 中使用，并很快会登陆 [Amazon Managed Grafana](https://aws.amazon.com/grafana/)。

过去两年，Grafana 用户一直用 SEARCH 表达式分析 [CloudWatch](https://grafana.com/docs/grafana/latest/datasources/aws-cloudwatch/?pg=identify-operational-issues-quickly-by-using-grafana-and-amazon-cloudwatch-metrics-insights&plcmt=in-text) 指标。现在，随 [Grafana 8.3](https://grafana.com/blog/2021/12/01/grafana-8.3-released-recorded-queries-panel-suggestions-new-panels-added-security-and-more/?pg=identify-operational-issues-quickly-by-using-grafana-and-amazon-cloudwatch-metrics-insights&plcmt=in-text) 一同发布的、由 AWS 与 [Grafana Labs](https://grafana.com/?pg=identify-operational-issues-quickly-by-using-grafana-and-amazon-cloudwatch-metrics-insights&plcmt=in-text) 合作完成的 Metrics Insights 集成，用灵活的查询与即席指标聚合扩展了 Grafana 的指标分析能力，让你能更及时地响应运维问题。Metrics Insights 同样可以与 [Grafana Alerting](https://grafana.com/blog/2021/06/14/the-new-unified-alerting-system-for-grafana-everything-you-need-to-know/?pg=identify-operational-issues-quickly-by-using-grafana-and-amazon-cloudwatch-metrics-insights&plcmt=in-text)（[Grafana 8.0](https://grafana.com/blog/2021/06/08/grafana-8.0-unified-grafana-and-prometheus-alerts-live-streaming-new-visualizations-and-more/?pg=identify-operational-issues-quickly-by-using-grafana-and-amazon-cloudwatch-metrics-insights&plcmt=in-text) 引入）配合使用，让用户可以创建由 CloudWatch Metrics Insights 驱动的告警，在问题发生时就快速锁定基础设施中的故障点。

有了 Metrics Insights，你可以按维度对运维指标做任意切分，深挖到最细的粒度去定位问题。例如，你可以按 CPU 利用率分析数千个 Amazon EC2 实例，排查某个表现不佳的应用；也可以按 `InstanceId` 对指标分组，缩小分析范围、快速找出有问题的实例。一旦把实例隔离出来，重启它就能让应用恢复。更进一步，你可以用这些查询构建强力的可视化面板，它们会随资源的部署或关停自动跟进，帮你主动监控、快速发现问题。

Metrics Insights 提供标准 SQL 查询语言，让你能按自己的使用场景实时对指标分组。你可以用 `WHERE` 子句缩小分析范围，或用 `ORDER BY` 对结果排序——比如 `DESC` 以（降序）返回时序，让数据点最高的那个排在最前面。同样，`LIMIT` 子句可以限制返回结果数量，方便你跑「TOP N」这类查询。

## 用 Amazon CloudWatch 插件查询 CloudWatch Metrics Insights

CloudWatch Metrics Insights 通过 [GetMetricData API](https://docs.aws.amazon.com/AmazonCloudWatch/latest/APIReference/API_GetMetricData.html) 提供，这意味着如果你已经在 Grafana 里配好了 [CloudWatch 数据源插件](https://grafana.com/grafana/plugins/cloudwatch/?pg=blog&plcmt=in-text)，就不需要再做任何额外配置。

要在 Grafana 的 Amazon CloudWatch 插件里使用 Metrics Insights，你必须选择 *Metric Query* 类型。Metric Query 类型有两种模式——*Builder* 模式与 *Code* 编辑器模式。

![CloudWatch 数据源中的 Metric Query 类型：Builder 与 Code 两种模式](https://a-us.storyblok.com/f/1022730/4d9a8e2e81/grafana-metrics-insights-metric-query.png)

CloudWatch Metrics Insights 使用的是一种 SQL 方言，语法如下：

```
SELECT FUNCTION(MetricName)
    FROM Namespace | SCHEMA(...)
    [ WHERE labelKey OPERATOR labelValue [AND|...]]
    [ GROUP BY labelKey [, ...]]
    [ ORDER BY FUNCTION() [DESC | ASC] ]
    [ LIMIT number]
```

Metrics Insights 很容易上手。即使你不懂 SQL，也可以借助可视化查询构建器浏览已有的指标与维度：选中关心的指标、资源名和过滤器，缩小分析范围，然后控制台会根据你的选择自动拼出对应的 SQL 查询。

你随时可以在 CloudWatch 插件的 Code 模式里用代码编辑器直接写原始 SQL，深挖到最细的粒度去定位问题。代码编辑器内置自动补全，为关键字、函数、命名空间、指标、维度键和维度值提供建议。

![Builder 模式：通过下拉选择指标、资源与过滤器，自动生成 SQL](https://a-us.storyblok.com/f/1022730/a575408098/grafana-metrics-insights-builder-masked.gif)

下面的例子演示如何查看平均 CPU 利用率最高的五个实例，按最大值排序并以降序呈现。在整个查询的编写过程中，自动补全器都会给出智能建议。

![Code 模式：手写 SQL 时编辑器给出关键字、函数与维度值的自动补全](https://a-us.storyblok.com/f/1022730/98c4c2f704/grafana-metrics-insights-code-editor-autocomplete-masked.gif)

Grafana 的模板变量可以帮你做出更具交互性、更动态的 dashboard。与其把 namespace、指标名、聚合函数这类值硬编码进查询，不如用变量占位。变量会在 dashboard 顶部显示为下拉列表，切换下拉项就能改变 dashboard 展示的数据。在 CloudWatch 插件里使用 *Metric Query* 类型时，*Builder* 和 *Code* 两种模式都可以用模板变量。

![模板变量下拉列表：切换 namespace、指标与聚合函数，两种模式同时生效](https://a-us.storyblok.com/f/1022730/e397370159/grafana-metrics-insights-dropdowns.png)

> 💡 **译注**：为什么这套引擎值得单独做一次集成，而不是继续用 SEARCH？区别在于聚合发生在哪一侧。SEARCH 表达式本质上是「按条件列出指标名/资源 id」，返回的是一批时序，分组、排序、取前 N 全部要由 Grafana 在客户端完成；当你面对成千上万个 EC2 实例时，网络传输和面板渲染的成本都落在浏览器这一端。Metrics Insights 把 `GROUP BY`、`ORDER BY ... DESC`、`LIMIT` 下推到 CloudWatch 服务端，返回的只是聚合后的少数几条时序，因此「TOP 5 最忙实例」这类问题第一次可以被写成一次查询。代价是语法与能力受这套 SQL 方言约束（预览期尤其如此），复杂的多指标联算仍然要在 Grafana 侧用 transformation 补。

想进一步了解 CloudWatch Metrics Insights 或直接上手，请看 [CloudWatch Metrics Insights 文档](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/query_with_cloudwatch-metrics-insights.html)和 [Grafana 文档](https://grafana.com/docs/grafana/latest/datasources/aws-cloudwatch/?pg=identify-operational-issues-quickly-by-using-grafana-and-amazon-cloudwatch-metrics-insights&plcmt=in-text#using-the-metric-query-option?pg=blog)。

下图示意一次 Metrics Insights 查询在 Grafana 中的流转路径：

![查询路径：面板把 Metric Query 交给 CloudWatch 插件，插件经 GetMetricData API 转到 Metrics Insights 引擎求值，聚合后只回传少量时序。](/images/posts/grafana/815-identify-operational-issues-quickly-by-using-grafana-and-amazon-cloudwatch-metrics-insights/01-query-path.svg)

与 SEARCH 的关键差别在于：聚合发生在 Metrics Insights 引擎内部，Grafana 拿到的已经是收敛后的结果集，因此面板和告警都不必再处理上万条原始时序。

## 总结

- **能力边界**：Metrics Insights 解决的是「大量同构指标的分组聚合与 TOP N」，典型场景是 EC2 机群、按维度切片排查；它不替代 CloudWatch 的其他 API，也不改变指标本身的采集方式。
- **接入成本几乎为零**：查询走既有的 `GetMetricData` API，已配好 CloudWatch 数据源的环境直接切换 Metric Query 类型即可，不需要新装插件或改 IAM 之外的配置。
- **两种模式各有位置**：Builder 面向不熟 SQL 的人，靠选择自动生成语句；Code 面向需要精调的人，靠自动补全降低记忆成本。二者不是替代关系。
- **注意预览状态**：文章发布时 Metrics Insights 仍是 Preview，Amazon Managed Grafana 的支持是「随后跟进」，在受管环境中落地前要确认所在区域与版本是否已开放。
- **容易踩的坑**：`ORDER BY` 的 `DESC` 决定的是时序的返回顺序而非图表方向，配 `LIMIT` 才能得到「TOP N」；把模板变量写进 Code 模式时，变量替换发生在查询下发之前，语法错误不会被编辑器拦下。
