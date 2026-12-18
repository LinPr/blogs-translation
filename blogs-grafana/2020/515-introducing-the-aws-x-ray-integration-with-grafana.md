# Grafana 的 AWS X-Ray 数据源集成来了

> 原文标题：Introducing the AWS X-Ray integration with Grafana
> 原文链接：https://grafana.com/blog/introducing-the-aws-x-ray-integration-with-grafana/
> 发布日期：2020-10-06

---

## 核心要点

- Grafana Labs 与 AWS 团队合作推出 **X-Ray 数据源插件**，与已有的 CloudWatch、Timestream 集成配合，在一个 Grafana 控制台里完成监控与排障。
- 这是 Grafana 的第三个链路追踪集成，前两个是自 Grafana 7.0 起原生支持的 Jaeger 与 Zipkin。
- 插件兼容 Grafana 7.2+（OSS 或 Enterprise），可从插件页下载，也可直接装在 Grafana Cloud 实例上。
- 查询编辑器提供四种查询类型：**Trace list**、**Trace statistics**、**Insights**、**Trace analytics**，分别对应 AWS X-Ray 控制台的一部分能力。
- Trace statistics 把链路聚合成时间序列（错误数、限流、平均响应时间），因此可以画图、可以告警——这是与 Trace list 的本质区别。
- 聚合分辨率支持 60s、300s 和 Auto；Insights 基于 AWS 的机器学习异常检测，在 Grafana 里会带上跳转回 X-Ray 控制台的深链。

## 导读

这篇是 AWS X-Ray 数据源插件的发布公告，回答的是「在 AWS 上看链路，为什么还要多装一个插件而不是打开 X-Ray 控制台」。答案是三件事：把链路和 CloudWatch 指标、日志放进同一张面板；把 X-Ray 的聚合能力变成可告警的时间序列；保留原控制台的能力边界而不去重新发明。读完你能分清四种查询类型各自能做什么、为什么只有 statistics 能告警，以及这套集成在 2020 年的能力上限在哪。

---

我们与 AWS 团队合作，刚刚上线了又一个 AWS 集成：X-Ray 数据源。结合 CloudWatch 与 Timestream 两个集成，AWS X-Ray 数据源让你在一个 Grafana 控制台里完成监控与排障。

加入 AWS X-Ray 数据源，体现了 Grafana 想成为完整可观测性平台的承诺——既支持分布式链路追踪，也支持 metrics 与 logs。这是我们的第三个链路追踪集成，此前是 Jaeger 与 Zipkin，[它们自 Grafana 7.0 起获得原生支持](https://grafana.com/blog/2020/05/22/new-in-grafana-7.0-trace-viewer-and-integrations-with-jaeger-and-zipkin/?pg=introducing-the-aws-x-ray-integration-with-grafana&plcmt=in-text)。

如果你还不了解 AWS X-Ray：它是一项帮助你分析与调试分布式应用的服务，例如那些用微服务架构构建的应用。AWS X-Ray 可用于定位性能问题与错误的成因、调试与排障分布式应用，以及更好地理解你的应用与服务如何工作。

关于 AWS X-Ray 的更多信息、以及如何把它用在你自己的场景里，请见[发布博客](https://aws.amazon.com/blogs/developer/new-analyze-and-debug-distributed-applications-interactively-using-aws-x-ray-analytics/)或[官方文档](https://docs.aws.amazon.com/xray/latest/devguide/aws-xray.html)。关于[与 Grafana Labs 的合作可以看这里](https://aws.amazon.com/blogs/mt/analyze-debug-applications-aws-x-trace-data-grafana)。

## 如何上手

X-Ray 数据源兼容 Grafana 7.2+ 的开源版或 Enterprise 版。

你可以访问[插件页](https://grafana.com/grafana/plugins?pg=introducing-the-aws-x-ray-integration-with-grafana&plcmt=in-text)下载 X-Ray 数据源插件，或在你的 Grafana Cloud 实例上直接安装。

## 功能

要理解 X-Ray 插件如何工作，有一点很重要：AWS X-Ray 服务并不只是一个存 trace 的简单存储，它还能在你的 trace 之上做搜索、执行更复杂的分析型查询。在 X-Ray 数据源插件里，我们试图把这些能力都用上，既发挥最大价值，又让 Grafana 用户用起来觉得眼熟。

用 X-Ray 查询编辑器，你可以选择要跑哪种查询。每种查询类型提供不同的能力与输出，并对应 AWS X-Ray 控制台 UI 的某个子集，因此你可以在 Grafana 里访问全部 AWS X-Ray 数据，用于探索、做面板和告警。

![X-Ray 数据源的四种查询类型：Trace list 与 Trace analytics 返回链路明细或分组聚合，Trace statistics 额外把结果转成时间序列（因此可画图、可告警），Insights 返回 AWS 异常检测的结论。](/images/posts/grafana/515-introducing-the-aws-x-ray-integration-with-grafana/01-query-paths.svg)

### Trace list

这种查询类型是从 AWS X-Ray 访问 trace 的主要方式，它会根据查询条件与所选 group 返回一个 trace 列表。这个列表与我们[在 Grafana 7.0 引入的 Trace View](https://grafana.com/blog/2020/05/22/new-in-grafana-7.0-trace-viewer-and-integrations-with-jaeger-and-zipkin/?pg=introducing-the-aws-x-ray-integration-with-grafana&plcmt=in-text) 打通，导航因此直观得多。同时，如果你手上已经有一个 trace ID，可以直接把它填进 Query 字段里搜。这一查询类型对应 AWS X-Ray 控制台里的 Traces 与 Trace detail 视图。关于如何用它的查询语言精确拿到你想要的 trace，请见 AWS [X-Ray 文档](https://docs.aws.amazon.com/xray/latest/devguide/xray-console-filters.html?icmpid=docs_xray_console)。

### Trace statistics

这里开始进入 AWS X-Ray 更高级的能力。除了搜索和列出 trace，我们还能把 trace 的时间序列数据展示出来，进而用于图表和告警。这样你可以可视化诸如某段时间内 trace 的错误数、限流次数、平均响应时间这类指标。这是一个强大的特性，与 Grafana 配合得很好，让用户能把特定的链路指标画出来、并针对应用性能做告警。

除了用 Query 与 Group 过滤哪些 trace 参与聚合，你还可以在 60s、300s 与 Auto Resolution 之间选择，自定义聚合方式以及返回哪些列。

> 💡 **译注**：Trace statistics 是四种查询类型里唯一能接告警的，原因在于返回值的形状——Grafana 的告警引擎只能对「带时间戳的数值序列」求值，而 Trace list 返回的是一串链路 ID，Trace analytics 返回的是分组统计表，两者都不是时间序列。所以「把链路变成指标」这一步不是 UI 上的便利，而是让 trace 真正进入告警链路的前提。代价是聚合会丢掉单条链路的细节：想知道是哪个 span 慢，还得从聚合曲线点进 Trace list。

### Insights

Insights 是 [AWS X-Ray 的新功能](https://aws.amazon.com/about-aws/whats-new/2020/09/aws-xray-launches-anomaly-detection-based-actionable-insights-preview/)，它利用机器学习帮你更快发现问题、解决故障。你可以搜索 X-Ray insights，并把它们显示在面板里以便快速查看。Grafana 里的每条 insight 还会提供一个指向 AWS X-Ray 控制台的深链，方便你直接跳到细节。

> 💡 **译注**：Insights 这类「平台替你下结论」的功能有个天然的取舍：结论可以省掉你自己设阈值、调窗口的功夫，但异常检测的输入是 X-Ray 自己的历史基线，你无法在 Grafana 侧改它的模型或阈值。所以深链不是顺手加的，而是承认了边界——判断逻辑留在 AWS，Grafana 只负责把结果摆到你能看见的地方、并和指标日志放在一起。

### Trace analytics

这种查询类型对应 X-Ray 的 analytics 视图，给你关于 trace 的额外聚合信息。它被切成多个区块，每块都给出关于服务当前状况的高层信息，例如按用户影响、URL、状态码统计的 trace 数量，以及关于错误、fault 和响应时间升高的根本原因的各种视图。

## 告诉我们你的想法

我们很期待你试试 Grafana 的 AWS X-Ray 插件。用这个插件，你现在可以在与 CloudWatch 指标、日志以及其他可观测性数据相同的面板里，可视化、分析并对 AWS X-Ray 的链路数据做告警，从而简化 Grafana 控制台里的监控与故障排查。请告诉我们你的想法！

## 总结

- **这次集成的核心价值是「同屏」而不是「新能力」**：X-Ray 的分析能力本来就在 AWS 侧，Grafana 做的是把它和 CloudWatch 指标、日志放进同一张面板，免掉控制台之间来回跳。
- **只有 Trace statistics 能告警**：因为只有它把链路聚合成时间序列；Trace list 给你明细，Trace analytics 给你分组表，两者都无法直接接 Grafana 告警引擎。
- **四种查询类型是 X-Ray 控制台的子集映射**：Trace list ↔ Traces/Trace detail，Trace analytics ↔ analytics 视图，理解这个对应关系就不会困惑为什么某些操作在 Grafana 里找不到。
- **聚合粒度要按面板用途选**：60s 适合短窗口排障，300s 适合长周期趋势；窗口越细，点越密、查询越重。
- **Insights 的判断逻辑留在 AWS**：Grafana 只呈现结论并提供深链，异常检测的模型与阈值都不在 Grafana 侧可调，别指望在这里调参。
