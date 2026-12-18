# TraceQL：Tempo 2.0 里专为 trace 而生的查询语言，让 trace 分析快起来

> 原文标题：TraceQL: a first-of-its-kind query language to accelerate trace analysis in Tempo 2.0
> 原文链接：https://grafana.com/blog/traceql-a-first-of-its-kind-query-language-to-accelerate-trace-analysis-in-tempo-2-0/
> 发布日期：2022-12-01

---

## 核心要点

- Tempo 2.0 将引入 TraceQL，这是第一门专为 trace 结构设计的查询语言，语法借鉴 PromQL 与 LogQL，可用 `{ .db.statement =~ "INSERT.*"} | avg(duration) > 1s` 这类表达式同时表达「按 span 属性筛选」和「在 trace 内聚合后再过滤」。
- TraceQL 是数据类型感知（data-type aware）的：文本、整数等类型各有对应的比较与匹配操作；而 Tempo 1.x 的搜索只支持精确或部分文本匹配。
- 与 TraceQL 配套的是 Tempo 2.0 的新存储格式——基于开源列式项目 Apache Parquet，trace 数据将以 Parquet 落盘。
- Tempo 2.0 正式版定在「未来几周」，新的搜索体验可以先在 Grafana 9.3.1 中预览。
- 后续路线包括：按 trace 结构做检索与分析、更高级的处理流水线（processing pipeline）、以及与聚合相关的能力。

## 导读

Tempo 存了很多 trace，但「找一条特定的 trace」一直是个窄口：旧搜索只做文本匹配，遇到「找出所有往数据库写入、且写入平均耗时超过 1 秒的 trace」这类问题就无能为力。TraceQL 是 Grafana Labs 给出的答案——一门从 trace 的树形结构出发设计的查询语言，写法上让人想起 PromQL 和 LogQL。这篇文章讲了它为什么必须存在、一个查询示例能表达什么、以及 2.0 的发布时间与后续计划（其中存储层换成了 Parquet）。读完你能判断它值不值得在 2.0 上线时第一时间切过去。

---

Grafana Tempo 2.0 的发布备受期待——我们已经在 [ObservabilityCON 2022 上做过预览](https://grafana.com/go/observabilitycon/2022/lgtm-scale-observability-with-mimir-loki-and-tempo/?pg=blog&plcmt=body-txt)——它将是这个分布式追踪后端向前迈出的一大步。其中最受关注的亮点是 TraceQL，一门前所未有的查询语言，让你比以往任何时候都更容易找到真正想找的那条 trace。

[Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 是一个[开源](https://github.com/grafana/tempo)、易用且高度可扩展的追踪数据存储与查询方案，能以极具成本效益的方式完成工作。它与 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt)、[Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 和 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 深度集成，并支持任何开源追踪协议，包括 Jaeger、Zipkin、OpenCensus 和 [OpenTelemetry](https://grafana.com/oss/opentelemetry/?pg=blog&plcmt=body-txt)。

事实证明，Tempo 是现代架构下分布式追踪的一件高效工具，我们对它的走向感到兴奋。正如技术副总裁 Tom Wilkie 在大会上所说，这个版本让人联想到[当年 Grafana Loki 2.0 的发布](https://grafana.com/blog/2020/10/28/loki-2.0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki/?pg=blog&plcmt=body-txt)——那次发布带来了 LogQL 这门查询语言。[LogQL 让日志检索更聪明](https://grafana.com/blog/2020/12/08/how-to-create-fast-queries-with-lokis-logql-to-filter-terabytes-of-logs-in-seconds/?pg=blog&plcmt=body-txt)，你可以更好地提炼指标，并通过看板操作和分析数据。正是那次补充，把 Loki 变成了今天的样子——我们仅次于 Grafana 的第二大热门开源项目。

所以我们也很兴奋能在即将发布的 Tempo 2.0 中引入 TraceQL。借助这门新的 trace 查询语言，你可以交互式地提取和检索 trace，从而更快地诊断问题、响应根因。

## TraceQL：Grafana Labs 为什么要给 trace 造一门查询语言

分布式 trace 中蕴含着海量信息，可以帮你定位 bug、找出根因、分析性能，等等。虽然自动插桩（auto-instrumentation）之类的工具让采集数据变得容易，但从这些数据里提炼出价值却难得多。目前 Tempo 的 [metrics-generator](https://grafana.com/docs/tempo/latest/metrics-generator/?pg=blog&plcmt=body-txt) 可以把 trace 聚合成服务图（service graph）和 span metrics，你也可以借助 exemplar 从 API 延迟的一个尖峰跳转到造成该尖峰的那条 trace——但 trace 能做的远不止这些。

trace 是事件在你的各个组件之间流动的轨迹。它是一棵树：有根、有分支、有叶子；任意位置都可以挂任意键值数据；当然还有时间戳。在包括 Tempo 1.0 在内的既有追踪方案里，如果你不知道确切的那条 trace，或者需要一条事件链路更宏观的上下文，找起来会非常困难。更进一步想：如果我们想利用这种树形结构，不只是定位单个事件，而是要找出完整的事件序列呢？

遗憾的是，现有的查询语言都很难表达这类复杂问题，所以我们从头设计了一门能与 trace 良好配合的新查询语言。TraceQL 从 [PromQL](https://grafana.com/blog/2020/02/04/introduction-to-promql-the-prometheus-query-language/?pg=blog&plcmt=body-txt) 和 [LogQL](https://grafana.com/blog/2022/05/12/10-things-you-didnt-know-about-logql/?pg=blog&plcmt=body-txt) 汲取灵感——它们的语法既直观又灵活——因此能完美嵌入 Grafana LGTM 技术栈。例如下面这条在 ObservabilityCON 上展示的查询：

```
{ .db.statement =~ "INSERT.*"} | avg(duration) > 1s
```

这条查询会找出那些向数据库执行过 insert 的 trace，并且这些 insert 的平均耗时超过 1 秒。这类查询在其他系统里要困难得多，甚至根本做不到。

> 💡 **译注**：这条查询的关键在于 `|` 把语义切成了两段。`|` 之前是一组 span 选择器，作用域是**单个 span**——凡是 `db.statement` 匹配 `INSERT.*` 的 span 都算命中；`|` 之后是流式的第二段，作用域上升为**整条 trace**，于是 `avg(duration)` 指的是这条 trace 内所有命中 span 的时长平均值，再用 `> 1s` 过滤。这种「先按属性选，再在 trace 内聚合」的两段式，正是 PromQL/LogQL 用户已经熟悉的心智模型，也是它比「先全量导出再用脚本筛」更高效的原因——过滤和聚合都下推到了存储层。

在当前的 Tempo 搜索里，只有查找精确匹配或部分文本匹配的基础功能。而 TraceQL 是数据类型感知的，因此处理文本、整数以及其他数据类型时，都能提供灵活而强大的操作。

此外，Tempo 2.0 还将引入一种新的存储格式，它基于开源的列式项目 [Apache Parquet](https://parquet.apache.org/)。Tempo 会用 Parquet 写 trace 数据，而 Parquet 被大量数据库、数据管道和分析工具所支持。把这一点与 TraceQL 结合起来，能帮你更好地释放数据价值，构建对组织真正重要的工具与分析能力。

## Grafana Tempo 2.0 的发布时间与后续计划

Grafana Tempo 2.0 将在未来几周内发布，不过你可以先在 Grafana 9.3.1 中预览新的搜索体验。我们很期待看到用户用 TraceQL 做出什么，以及它如何改善大家的追踪之旅。我们会持续迭代，包括支持按 trace 结构进行检索与分析、更高级的处理流水线，以及聚合能力。但眼下，请在未来几周里试一下 Grafana Tempo 2.0，并把你的想法告诉我们！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces 与看板最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **TraceQL 补的是「表达能力」这一块短板**：Tempo 早就能存、能按 traceID 取、能靠 metrics-generator 出聚合指标，唯独缺一门能描述「什么样的 trace 我感兴趣」的语言。这是它被称为「first-of-its-kind」的真正含义。
- **两段式查询是设计核心**：`选择 span` + `在 trace 内聚合/过滤`，写法贴近 PromQL/LogQL，学习成本主要来自理解 `|` 前后的作用域切换，而不是语法本身。
- **数据类型感知是相对旧搜索的质变**：精确/部分文本匹配只能回答「有没有这个字符串」，类型感知才能回答「耗时是否大于 1 秒」这类数值问题。
- **存储与查询是一起换的**：没有 Parquet 列式存储，按列下推的过滤与聚合就无从谈起，所以 2.0 的存储格式变更不是附带项，而是 TraceQL 的前置条件。
- **落地节奏要看清**：2.0 还在「未来几周」，Grafana 9.3.1 里能预览搜索体验；按结构与聚合的分析能力属于后续迭代，别按最终形态去规划。

一句话概括：TraceQL 把「找 trace」从字符串猜测变成了可组合的查询，而它的兑现依赖 Tempo 2.0 的 Parquet 存储一起到位。
