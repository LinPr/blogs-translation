# Grafana 9.1 新特性：Trace to metrics，从 trace span 直接跳到所选数据源

> 原文标题：New in Grafana 9.1: Trace to metrics allows users to navigate from a trace span to a selected data source
> 原文链接：https://grafana.com/blog/new-in-grafana-9-1-trace-to-metrics-allows-users-to-navigate-from-a-trace-span-to-a-selected-data-source/
> 发布日期：2022-08-19

---

## 核心要点

- Grafana 9.1 新增 **trace to metrics**（beta）：在 Explore 里点选任意 span，就能在拆分面板里跑一条与之关联的指标查询。
- 关联机制靠**标签映射 + `$__tags` 插值**：把 span attribute 名映射成指标 label 名，查询里的 `$__tags` 在跳转时被替换成实际的 label 选择器。
- 启用方式是在 Grafana 配置文件里打开 `traceToMetrics` feature toggle；配置入口在 tracing 数据源（如 Tempo）的配置页。
- 与 **Tempo 1.4 的 metrics generator** 天然配套：后者生成的指标与 trace 高度相关，正好是 trace to metrics 的查询目标。
- 一个典型例子：把 `k8s.pod` 属性映射成 `pod` 标签后，`requests_total{$__tags}` 会被实例化成 `requests_total{pod="nginx-554b9", cluster="us-east-1"}`。
- 当前只支持链到 Prometheus 数据源，官方表示后续会支持更多指标数据源并改善查询配置的灵活度。

## 导读

信号之间的关联一直是 Grafana 的主题：exemplar 让指标指向 trace，trace to logs 让 span 指向日志，而这篇补上最后一环——从 trace 指回指标。它解决的是一个很具体的日常问题：你在 trace 里看到一个慢 span，想知道这个服务的错误率或延迟趋势，以前得手动抄下 pod 名再切到另一个面板拼查询。trace to metrics 把这一步变成一次点击，代价是你在数据源配置里预先声明「span 的哪些属性对应指标的哪些标签」。理解它的关键不是 UI，而是 `$__tags` 这个占位符如何被 span 的属性值填满。

---

Trace、log 和 metric 提供的是本质上不同的系统视角，这正是它们之间需要相互关联的原因。借助 [exemplar 支持](https://grafana.com/blog/2022/02/23/introducing-exemplar-support-in-grafana-cloud-tightly-coupling-traces-to-your-metrics/?pg=blog&plcmt=body-txt)、[trace to logs](https://grafana.com/blog/2022/05/09/new-in-grafana-8.5-how-to-jump-from-traces-to-splunk-logs/?pg=blog&plcmt=body-txt) 和 [span reference](https://grafana.com/blog/2021/09/23/intro-to-distributed-tracing-with-tempo-opentelemetry-and-grafana-cloud/?pg=blog&plcmt=body-txt) 这类特性，你可以在 Grafana 里于大多数遥测信号之间快速跳转。

随着 [Grafana 9.1 的发布](https://grafana.com/blog/2022/08/16/grafana-9.1-release/?pg=blog&plcmt=body-txt)，我们新增了 trace 与 metric 之间的链接能力，进一步强化 Grafana 关联不同信号的能力。trace to metrics 特性目前处于 beta 阶段，它能让你快速查看与每个 span 相关的趋势或聚合数据。你可以在 Grafana 配置文件里打开 `traceToMetrics` feature toggle 来试用它，更多信息见 [trace to metrics 文档](https://grafana.com/docs/grafana/latest/datasources/tempo/?pg=blog&plcmt=body-txt#trace-to-metrics)。

## Grafana 里 trace to metrics 是怎么工作的

下图概括了从点选 span 到真正执行指标查询的链路：

![trace to metrics 的链路：span 属性先按配置映射成指标标签名，再由 `$__tags` 把属性值插入查询，最终在你选定的 Prometheus 数据源执行。](/images/posts/grafana/992-new-in-grafana-9-1-trace-to-metrics-allows-users-to-navigate-from-a-trace-span-to-a-selected-data-source/01-trace-to-metrics.svg)

### 配置 tracing 数据源

要设置 trace to metrics，请编辑你的 tracing 数据源配置。先选择你想链接到的 Prometheus 数据源。

接着配置你想放进链接查询里的标签。对每个标签来说，key 是 span attribute 的名字。如果该属性名会导致指标查询非法，或者与期望的 label 名不完全一致，你可以在第二个值里填 label 名。例如，你可以把属性 `k8s.pod` 映射到标签 `pod`。

（原文此处为 tracing 数据源配置页里标签映射的截图。）

最后，添加你的链接查询。每个链接查询由一个可选的链接标签和一个查询组成。这个查询会在你从 trace 跳转到所链接的指标数据源时执行。

你可以用 `$__tags` 关键字把已配置的标签插值进去。例如，当你把查询配成 `requests_total{$__tags}`，并配置了 `k8s.pod=pod` 与 `cluster` 两个标签，它就会变成 `requests_total{pod="nginx-554b9", cluster="us-east-1"}`。标签值会根据 span 属性的值动态插入。

你可以链到任何指标，不过按 service 或 span 过滤的 span 耗时、计数和错误类指标是很好的起点。Tempo 1.4 引入的 metrics generator 与 trace to metrics 配合得极好，因为它生成的指标与你的 trace 高度相关。详见 [metrics generator](https://grafana.com/blog/2022/05/02/new-in-grafana-tempo-1.4-introducing-the-metrics-generator/?pg=blog&plcmt=body-txt)。

（原文此处为已添加的 linked queries 列表截图。）

> 💡 **译注**：为什么要分成「属性名」和「标签名」两段配置，而不是直接用属性名？因为 trace 侧的语义约定（`k8s.pod`、`service.name` 这类带点的名字）与 Prometheus 的 label 命名规则（`[a-zA-Z_][a-zA-Z0-9_]*`，且点号通常被替换成下划线）并不一致。两段式映射让同一份 span 数据能对上多种指标命名习惯，也让 `$__tags` 的展开有了确定的目标；不配第二段时默认用属性名当标签名，所以只有在命名确实不一致时才需要显式指定。

### 在 Explore 里查看链接

进入 [Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt) 并查询一条 trace。现在每个 span 都会有指向你所配查询的链接。点击链接会在拆分面板里运行该查询。如果配置了标签，Grafana 会把 span 属性的值动态插入查询。查询的时间范围就是 Explore 中当前选择的范围。

（原文此处为 Explore 里 span 详情中出现指标链接的截图。）

## 接下来

我们需要你帮忙探索 Grafana 里 trace to metrics 的更多用例和工作流。我们计划支持更多指标数据源，并让查询配置更简单、更灵活。打开 `traceToMetrics` feature flag 试一试，然后告诉我们你的想法！

如果你有反馈、问题或建议，欢迎加入 Grafana Labs 社区 Slack 的 #tempo 频道，或在[我们的社区论坛](https://community.grafana.com/c/grafana-tempo/40?pg=new-in-grafana-9-1-trace-to-metrics-allows-users-to-navigate-from-a-trace-span-to-a-selected-data-source&plcmt=in-text)发帖。

祝探索愉快！

---

## 总结

- **它补的是信号关联的最后一环**：此前 exemplar 让 metric 指向 trace、trace to logs 让 span 指向日志，现在 trace 也能指回 metric，三个信号形成闭环。
- **配置成本在前，使用成本在后**：标签映射和链接查询都是数据源级别的预配置；配好之后每次跳转只是点一下，查询在拆分面板里按当前时间范围即时执行。
- **`$__tags` 是理解它的钥匙**：它是标签选择器的占位符，展开成 `label="value"` 形式的逗号分隔列表，值来自被点选 span 的属性；不配映射时默认用属性名当标签名。
- **和 metrics generator 是天作之合**：Tempo 1.4 的 metrics generator 从 trace 直接派生 span 维度的指标，等于替你把「能查什么」准备好了，因此是 trace to metrics 最省事的起点。
- **边界要清楚**：beta 阶段只支持 Prometheus，且链接查询的形态在配置时固定，所以它更适合「常用几种诊断查询」的场景，而不是任意探索。
