# Grafana 7.4 发布：新一代 graph panel 带来 30 fps 实时流、Prometheus exemplar 支持、trace to logs 等

> 原文标题：Grafana 7.4 released: Next-generation graph panel with 30 fps live streaming, Prometheus exemplar support, trace to logs, and more
> 原文链接：https://grafana.com/blog/grafana-7-4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more/
> 发布日期：2021-02-05

---

## 核心要点

- Grafana 7.4 的头号变化是代号 time series 的新一代 graph panel（beta），它基于 [uPlot](https://github.com/leeoniya/uPlot) 重写，走 7.0 引入的新面板架构，已能渲染 30 fps 的实时流。
- 新 panel 覆盖了旧 graph panel 的大部分功能，官方目标是到 2021 年晚些时候的 8.0 达到接近完整覆盖；新增能力包括 smooth / step before / step after 插值、soft min & max、两个以上 Y 轴、虚线细粒度控制与填充配色模式。
- Grafana 图表开始支持 Prometheus exemplar，以菱形画在图上，直接跳进 Tempo 的 trace；需要 Prometheus 2.26+。
- trace to logs 打通了反方向：从 trace 视图里的某个 span 直接跳到该 span 相关的日志，支持 Tempo、Jaeger、Zipkin 三个数据源。
- 其余更新：variable inspector（看变量依赖）、node graph panel（beta，force layout 画有向图，AWS X-Ray 数据源已用它画 service map）、Sort by / Filter data by value 两个 transformation、server-side expressions（实验性）、告警通知里支持变量、Elasticsearch 插件后端增强、Enterprise 版 usage insights 可导出到 Loki。

## 导读

这是 Grafana 7.4 的发布公告，回答「这一版该不该升、升了能得到什么」。功能主线只有一条：把 graph panel 从老架构搬到 7.0 的新面板体系上，用 uPlot 重写以支撑 30 fps 的实时刷新，其余新特性都围绕「能跳到别的信号」展开——exemplar 让图表跳到 trace，trace to logs 让 trace 跳到日志。读完你能判断新 panel 是否已经够用（beta，8.0 才接近完全覆盖）、Prometheus 需要升到哪个版本、以及哪些能力只对 Grafana Enterprise 开放。

---

Grafana v7.4 已发布！

[获取 7.4](https://grafana.com/get/?utm_source=blog&utm_campaign=v74)

Grafana 7.4 的大新闻是代号 time series 的新一代 graph panel，目前处于 beta。它是一种基于 [uPlot 库](https://github.com/leeoniya/uPlot)的高性能可视化，使用 Grafana 7.0 引入的新面板架构，并与 field options、overrides 和 transformations 集成。新 time series panel 已经包含当前 graph panel 可用的大部分功能，我们的计划是在今年晚些时候发布 Grafana 8.0 时做到接近完整的功能覆盖。[在下面了解更多关于新 panel 的信息](#新一代-graph-panel)。

这个版本还有其他很棒的功能。以下是亮点：

- [**Prometheus exemplar 支持**](#prometheus-exemplar-支持)
- [**Variable inspector**](#variable-inspector)
- [**新的 node graph panel**](#新的-node-graph-panel)
- [**新的 transformations**](#新的-transformations)
- [**Trace to logs**](#trace-to-logs)
- [**Server-side expressions**](#server-side-expressions)
- [**告警通知中的变量支持**](#告警通知中的变量支持)
- [**Elasticsearch 插件更新**](#elasticsearch-插件更新)
- [**将 Enterprise usage insights 导出到 Loki**](#将-enterprise-usage-insights-导出到-loki)

## 新一代 graph panel

下面看看新 time series graph panel 的部分功能。

新的插值模式让你可以在 smooth、step before（等同于当前 graph panel 的 staircase 选项）和 step after 之间选择。

有了新的 soft min / max 选项，你可以控制默认的轴范围，让数据中不频繁的尖峰不会被裁掉。

新 graph panel 支持超过当前面板允许的两个 Y 轴。

此外，还有让图表更出彩的新显示选项：对虚线的细粒度控制与填充配色模式结合起来，能做出非常漂亮的图！

最后但同样重要：新 graph panel 能以 30 fps 渲染，用于实时流场景。

想看到这些功能的实际效果，可以看这个[展示新 graph panel 的 demo dashboard](https://play.grafana.org/d/nP8rcffGk/1-new-features-in-v7-4?orgId=1)。

## Prometheus exemplar 支持

[Grafana Tempo](https://grafana.com/oss/tempo/?pg=grafana-7-4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more&plcmt=in-text) 是我们[去年发布](https://grafana.com/blog/2020/10/27/announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system/?pg=grafana-7-4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more&plcmt=in-text)的分布式追踪后端，它依赖与其他数据源的集成来发现 trace。和日志一样，[Prometheus](https://grafana.com/oss/prometheus/?pg=grafana-7-4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more&plcmt=in-text) 的 exemplar 让你能比以前更快、更强地从图表直接跳到 trace。我们很高兴地宣布，从 v7.4 起 Grafana 图表支持 [Prometheus exemplar](https://grafana.com/blog/2020/11/09/trace-discovery-in-grafana-tempo-using-prometheus-exemplars-loki-2.0-queries-and-more/?pg=grafana-7-4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more&plcmt=in-text)。它们在图里显示为菱形（原文此处为截图，抓取时丢失）。

Prometheus 对 exemplar 的支持将在 2.26+ 版本中提供。

> 💡 **译注**：exemplar 是 Prometheus 时间序列上的「样本外挂」：某个直方图桶或计数器值旁边，额外记一个 `trace_id` 标签和它发生的时间戳。它的意义在于把聚合指标和单次请求连起来——latency 的 p99 尖刺在图上只是一个点，exemplar 让你从这个点直接落到造成尖刺的那条 trace。所以它必须和 Tempo 这类「只存 key-value、靠外部线索发现 trace」的后端搭配才有价值；这也解释了为什么 Grafana 要在同一版里同时做 exemplar 和 trace to logs：一个连 metrics→trace，一个连 trace→logs。

## Variable inspector

如果你曾在仪表盘里研究变量用法研究到迷路，这个新功能就是为你设计的。variable inspector 提供更多关于「哪些变量被用到、存在什么依赖关系」的信息，帮助查看者识别那些不那么显然的行为。

## 新的 node graph panel

v7.4 中可用（beta），这种新 panel 类型能在仪表盘和 Explore 里可视化有向图或网络。节点用有向力布局（directed force layout）定位，因此你可以更有效地展示复杂的基础设施图、层级结构或执行图。

[AWS X-Ray 数据源](https://grafana.com/grafana/plugins/grafana-x-ray-datasource?pg=grafana-7-4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more&plcmt=in-text)就在用这个 panel 展示 service map 数据。

如果你有兴趣在自己的 Grafana 仪表盘或自己开发的插件里用 node graph，可以看[node graph 文档](https://grafana.com/docs/grafana/latest/panels/visualizations/node-graph/?pg=grafana-7-4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more&plcmt=in-text)。

## 新的 transformations

**Sort by** transformation 让你在把数据交给可视化之前先排序。

**Filter data by value** transformation 让你在 Grafana 里过滤数据、从查询结果中移除数据点。如果你的数据源本身不支持按值过滤，这个 transformation 会非常有用。在使用共享查询时，你也可以用它来缩小要显示的值范围。

## Trace to logs

如上所述，你可以用 [Loki](https://grafana.com/oss/loki/?pg=grafana-7-4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more&plcmt=in-text) 2.0 查询配合 Tempo 做 trace 发现，直接从日志跳到 trace。这个功能把反方向也补齐了：它让你能从 trace 视图里的某个 span 直接导航到与该 span 相关的日志。目前该功能适用于 Tempo、Jaeger 和 Zipkin 数据源。

## Server-side expressions

这个实验性功能让你用数学和其他运算来处理后端数据源查询返回的数据。主要的预期用例是配合即将到来的下一代告警，处理[多维](https://grafana.com/docs/grafana/latest/getting-started/timeseries-dimensions/?pg=grafana-7-4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more&plcmt=in-text#time-series-dimensions)数据源，但它也可以用于后端数据源和可视化。

## 告警通知中的变量支持

这个功能通过 label，让你把告警查询数据注入到告警通知的规则名和消息字段里，从而给接收者更详细的信息，帮他们更快进入状态并排障。

## Elasticsearch 插件更新

一些重要的后端增强不会改变插件的外观和手感，但会改善你在告警与聚合方面的体验。

## 将 Enterprise usage insights 导出到 Loki

[Usage insights](https://grafana.com/blog/2020/07/07/new-enterprise-features-in-grafana-7.0-usage-insights-and-user-presence-indicator/?pg=grafana-7-4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more&plcmt=in-text) 在 Grafana 7.0 中引入，用于帮你管理仪表盘泛滥、识别容易出错的数据源，并理解用户在 Grafana 里把时间花在哪里。自发布以来，客户一直希望获得更多使用细节和定制选项。如果你是 Grafana Enterprise 客户，现在可以把 usage insights 事件作为日志导出到 Loki，并利用这些数据做出细致的仪表盘，展示用户是如何在 Grafana 中工作的。日志包含每次仪表盘访问和数据源查询的细节，因此你可以更快地排障并帮助单个用户，也能按需组织和展示数据。详见[文档](https://grafana.com/docs/grafana/latest/enterprise/usage-insights/export-logs/?pg=grafana-7-4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more&plcmt=in-text)。

## Changelog

完整的特性、变更与 bug 修复列表见 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

## 升级 Grafana

[立刻下载或在云端试用 Grafana 7.4](https://grafana.com/get/?utm_source=blog&utm_campaign=v74&pg=grafana-7-4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more&plcmt=in-text)。

上手 Grafana、[Prometheus](https://grafana.com/oss/prometheus?pg=grafana-7-4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more&plcmt=in-text)、[用于日志的 Loki](https://grafana.com/oss/loki/?pg=grafana-7-4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more&plcmt=in-text) 和[用于追踪的 Tempo](https://grafana.com/oss/tempo/?pg=grafana-7-4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more&plcmt=in-text) 最省事的方式是 Grafana Cloud，而且[我们最近新增了免费套餐并升级了付费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=grafana-7-4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more&plcmt=in-text)。如果你还没在用 Grafana Cloud，[现在就免费注册](https://grafana.com/auth/sign-up/create-usercloud/connect-account?pg=blog&plcmt=in-text)，看看哪个套餐适合你的用例。

升级 Grafana 安装的更多信息请参考[升级文档](https://grafana.com/docs/grafana/latest/installation/upgrading/?pg=grafana-7-4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more&plcmt=in-text)。

想开始用 Grafana？[看这个网络研讨会](https://grafana.com/go/getting-started-with-grafana/?pg=blog&plcmt=body-txt)，里面有界面和配置的演示。

## 致谢

感谢所有通过提交 PR、bug 报告和反馈做出贡献的 Grafana 用户！

---

## 总结

- **这一版的主线是面板架构迁移**：time series 面板是 7.0 新架构的第一次大规模落地，功能上仍处 beta，官方承诺 8.0 才接近完全覆盖；想稳妥用旧 graph panel 的团队可以等 8.0 再切。
- **30 fps 的意义是实时看板**：uPlot 重写换来的是高频刷新的流畅度，这是 IoT、赛车、交易这类场景的硬需求，普通业务监控并感受不到差别。
- **信号之间的跳转开始闭环**：exemplar 打通 metrics→trace，trace to logs 打通 trace→logs，两者都需要 Prometheus 2.26+ 与 Tempo/Jaeger/Zipkin 配合，缺一个环节链路就断。
- **注意功能边界**：usage insights 导出到 Loki 仅限 Enterprise；server-side expressions 仍是实验特性，不要放进关键告警链路。
- 一句话：7.4 是 Grafana 从「画图工具」走向「信号枢纽」的一版，重点不在图好不好看，而在于能不能从一张图跳到那条具体的 trace 和日志。
