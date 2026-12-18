# ClickHouse Grafana 插件 4.0——把 SQL 可观测性提升一个档次

> 原文标题：ClickHouse Grafana plugin 4.0 - Leveling up SQL Observability
> 原文链接：https://clickhouse.com/blog/clickhouse-grafana-plugin-4-0
> 发布日期：2024-02-05
> 原文作者：ClickHouse

---

## 核心要点

- 4.0 的核心设计转向：**logs 和 traces 成为一等公民**，用专门的查询构建器取代"先选 Show As 再写 SQL"，目标是让 SRE 不必亲手写 SQL 也能查可观测性数据。
- 数据源配置新增日志和链路（traces）两套映射；只要数据符合 **OTel schema**（可指定版本），列名会自动填好，偏离标准 schema 需自建 view。
- 新增 **Query Type** 选择器统一控制构建器布局：Logs、Traces、TimeSeries、Table，另有经典 SQL Editor 作为兜底。
- Traces 构建器可自动生成"找出超 SLA 时长的顶层 trace"的查询，支持点进瀑布图、跳到关联日志、按 trace id 检索。
- Logs 构建器主要面向 Explore：选 `Logs`、调时间、点 `Run Query` 即可，自动生成按 level 分组的直方图查询。
- 4.0 仍处 **Beta**；Metrics 这一支柱暂不提供构建器——原因是 ClickHouse 缺少 Prometheus 摄入接口与 PromQL 支持。

## 导读

这篇文章解释 ClickHouse 官方 Grafana 插件 4.0 为什么把界面推倒重来。作者先回顾 3.x 的混乱：为了让用户少写 SQL 而设计的 "Show As"（Table / Aggregate / Time Series）既控制构建器选项又控制渲染方式，结果反而把人赶回 SQL 编辑器。4.0 把这两件事拆开，用 Query Type 只管布局，并为 logs、traces 各做一套专用构建器，底层以 OpenTelemetry 语义约定为默认约定。读完你能理解这次改版的取舍在哪里、什么情况下仍然要写 SQL，以及为什么 Metrics 被留在了门外。

---

<iframe width="768" height="432" src="https://www.youtube.com/embed/lHH-eEMMjEU?si=OnkE7Gn02wI1V5b8" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>

自 2022 年 5 月 ClickHouse Grafana 插件首次发布以来，这两项技术都成熟了很多。在[最近的一篇博客](https://clickhouse.com/blog/the-state-of-sql-based-observability)里，我们描述了实时 OLAP 存储的成熟如何与开源标准化结合，使 SQL 得以应用于可观测性场景。这一愿景的基础是 Grafana 及其"开放帐篷"哲学，它让用户能通过 ClickHouse 探索并可视化可观测性数据。我们清楚把 SQL 用于可观测性的挑战之一是学习和接受 SQL，因此一直在持续投入 ClickHouse 插件来辅助这件事。

**第 4 版的发布带来了关于用户交互的新哲学：在新的查询构建器体验中，logs 和 traces 成为一等公民。我们相信这会最大限度减少 SRE 编写 SQL 查询的需要，简化基于 SQL 的可观测性，推动这一新兴范式向前。**

在这篇博客里，我们探讨 4.0 中用户体验如何演进，以及设计决策背后的思考。其中一部分是把 OpenTelemetry（OTel）放到插件的核心位置——我们相信它将是未来几年基于 SQL 的可观测性的基础，也是数据被采集的方式。

## OpenTelemetry 成为一等公民

早期版本的 ClickHouse Grafana 插件试图提供与数据类型无关的体验，允许用户在任何数据类型之上构建可视化。这项能力在版本 4 中保留了下来，但用户会发现体验变得更"有主见"，聚焦于为可观测性数据集——Grafana 的主要用例——交付顺畅体验。

这一变化在插件刚安装、要求用户配置数据源时就会立刻显现。除了能配置默认数据库（现在还加上默认表），用户还能为日志和链路数据指定配置。最简单的形式下，这意味着只需为日志和/或 traces 数据指定默认数据库和表。不过，你也可以声明数据符合 OTel 规范（以及你使用的具体版本）。如果你改动过默认的 OTel schema，或者偏好用自己的格式，列名可以被覆盖。

![logs_config.png](https://clickhouse.com/uploads/logs_config_94ddef3f4a.png)

这里的 Logs 配置相当简单——要让日志被渲染得好看（稍后你会看到），需要一个时间列、一个日志级别列和一个 message 列。

Traces 配置稍微复杂一些。这里要求的列，是为了把后续"构建完整 trace 画像"的查询抽象掉。这些查询假定数据结构与 OTel 类似，所以偏离标准 schema 较远的用户需要通过 view 来享受这个特性。

## 更简单的体验

早期版本的插件旨在帮助用户构建 SQL 查询，而不关心被查询数据的类型。这要求用户先声明自己想要的是选出行的查询、做聚合的查询，还是做时间序列分析的查询。这个选择通过命名糟糕的 "Show As" 选项完成：Table、Aggregate、Time Series。它既控制查询构建器的选项（目的是帮用户避免为特定查询类型手写 SQL），在最初几个版本里又令人困惑地顺带控制数据渲染方式。后来的迭代用 "Format" 选项把两件事分开了。虽然这让用户可以构建一种查询类型、再按需要渲染（比如把时间序列渲染成表格），但终究还是让人困惑，结果用户又退回到 SQL 编辑器手动输入查询。

![version3_grafana_plugin.png](https://clickhouse.com/uploads/version3_grafana_plugin_7a4282e198.png)
_版本 3_

我们想在版本 4 中优先解决这种困惑。另外，为了提供更聚焦可观测性的体验，我们为 Logs 和 Traces 引入了专用查询构建器。它们通过新的 "Query Type" 选择器提供，这个选择器只控制构建器的布局。考虑到用户仍然需要构建通用时间序列查询和聚合，选项里也包含 Table 和 Time Series。最后，对于有进阶查询需求的用户，我们通过经典的 SQL Editor 保留了自行编写查询的能力。

![version4_grafana_plugin.png](https://clickhouse.com/uploads/version4_grafana_plugin_3f438d44ef.png)
_版本 4_

![4.0 的查询生成路径：数据源里配好 OTel 列映射，Query Type 只决定构建器布局，构建器据此生成 SQL，渲染则完全交给 Grafana 面板。](/images/posts/clickhouse/blog-0276-clickhouse-grafana-plugin-4-0/01-flow.svg)

## 查询 traces

Grafana 提供了丰富的链路查询与渲染能力。这要求目标存储能根据 trace id 重建完整链路及其组成 span。在 ClickHouse SQL 里，这必然导致一个复杂查询，用户过去通常用参数化 view 把它抽象掉。然而整体体验仍不理想，因为用户还得通过 SQL 编辑器去查那个 view。

在 4.0 中，用户可以直接用过滤器搜索链路，例如把结果限制在耗时超过 SLA 的那些。识别顶层 trace 所需的查询会自动为用户生成，结果以表格形式返回，如下所示。这要求用户指定映射到必要概念的列，例如 TraceId。幸运的是，使用 OTel schema 的用户这些映射会自动填好。

![trace_view.png](https://clickhouse.com/uploads/trace_view_09977cc3df.png)

注意上面还包含钻取单个链路、以及取回其关联日志的能力。后者是提供统一可观测性体验的基础——用户可以毫不费力地在不同数据类型之间穿梭。

![traces_to_logs.gif](https://clickhouse.com/uploads/traces_to_logs_f56012eeed.gif)

"View trace" 链接会以 Grafana 所需格式取回一个链路的各个 span，从而能在分栏视图右侧渲染成瀑布图。

![traces_to_trace.gif](https://clickhouse.com/uploads/traces_to_trace_1e2969dccc.gif)

如果用户想检查某个特定链路及其 span，现在也支持按 id 搜索。同样无需 SQL，输入 id 搜索即可。这个具体流程是给那些从其他可观测性来源（例如日志）中发现目标链路的用户准备的。

![trace_id_search.png](https://clickhouse.com/uploads/trace_id_search_7f32364799.png)

这些无需写查询就能搜索并渲染链路的简单手段，让非 SQL 从业者也有机会享受 ClickHouse 的高压缩率和极快的取数时间。

## 查询 logs

Logs 查询构建器主要面向 Grafana 的 Explore 视图，用户可以在那里列出日志事件并做钻取。假设你在用 OTel，那么查询日志数据现在只需要把 `Query Type` 选成 `Logs`，调整时间范围，点 `Run Query`。

![logs_view.png](https://clickhouse.com/uploads/logs_view_8e80b5809c.png)

如你所见，我们还会得到一个按时间展示各级别日志数量的直方图。由于现在有了 schema 中 level 字段和时间字段的必要信息，我们能够自动发出支撑这个可视化所需的 GROUP BY 查询。

用户还可以选择给这些结果加过滤器、修改排序或限制结果条数，全都无需写 SQL。想深入的用户，SQL 查询会通过经典编辑器呈现出来可供编辑。

![filtered_logs.png](https://clickhouse.com/uploads/filtered_logs_54aeb30c28.png)

和链路类似，调试问题时日志也不是孤立消费的——用户会关心产生某条日志的请求所对应的链路。现在这项能力已支持：从日志中提取出的任何 trace 都会以可点击链接暴露。点击后会触发前面演示过的分栏视图（搜索链路并点击 traceid 时出现的那个）。

![logs_to_traces.gif](https://clickhouse.com/uploads/logs_to_traces_857e10ec4c.gif)

或者，用户可以用 "View trace logs" 按钮，只过滤出与某个特定链路相关的其他日志行。

![logs_to_logs.gif](https://clickhouse.com/uploads/logs_to_logs_e363ab5f75.gif)

## 其他数据类型

上面这些大幅简化了 logs 和 traces 的查询，但用户仍然需要查询时间序列数据、构建仪表盘！如前所述，通过给 `Query Type` 选择 TimeSeries 或 Table 即可，会呈现相应的构建器。

TimeSeries 构建器提供一个用于按时间聚合数据的简洁构建器。用户既可以选 "Simple" 模式——按时间顺序直接取行用于渲染，也可以做按时间聚合，用 ClickHouse 的任意分析函数计算指标。两种情况下都必须指定时间字段，默认为第一个检测到的时间字段。任一模式下都可以指定一个 series 列，从而自动渲染成多行。下面展示 2020 到 2023 年北伦敦的英国房价均值。

![mult_series.png](https://clickhouse.com/uploads/mult_series_245c94a587.png)

如果你查的不是时间序列、日志或链路，Table 构建器可以看作第一个"逃生舱口"。通常这意味着你要画柱状图、表格或单个指标。下面我们再次用房价数据，以 bar gauge 展示全英排名前 10 的邮编。

![column_bar.png](https://clickhouse.com/uploads/column_bar_303ec94a4a.png)

记住，上面这些都不适用时你永远还有经典 SQL……或者，像我们一样，你就是爱 SQL！最后，所有这些新特性都可以组装成 Grafana 仪表盘里的 panel。

![grafana_v4_dashboard.png](https://clickhouse.com/uploads/grafana_v4_dashboard_1338edc6e8.png)

## 展望

可观测性用户会注意到，上面遗漏了这个用例的一个重要组件：Metrics。正如我们博客里讨论的，Metrics 是基于 SQL 的可观测性三大支柱中成熟度最低的一个。主要原因是 ClickHouse 缺少 Prometheus 摄入接口，也缺少用 PromQL 查询的手段，比如 `rate` 这类函数……目前为止 :) 在这个支柱上做任何构建器，都会像是个治标不治本的方案。敬请期待更新！

我们看到未来几个月还有不少增强插件的机会。日志的实时 tail（live tailing）是很多用户诊断实时问题时需要的功能。此外，我们对把 AI 服务集成进插件很兴奋。基于我们在 [Cloud 控制台里的 AI 驱动 SQL 查询辅助](https://clickhouse.com/blog/announcing-genai-powered-query-suggestions-clickhouse-cloud)上取得的成功，我们正在探索把同样的能力引入插件，目标是让用户用自然语言查询自己的日志和链路。

需要强调，当前插件处于 Beta。这主要是因为改动幅度很大，我们想收集反馈。作为用户和社区成员，你的声音很重要，我们很想听听这些改动是否合理，以及你还希望看到什么。

> 💡 **译注**：为什么这次要把 Query Type 和 Format 彻底拆开、并且宁可按数据类型做三套构建器？因为"查询怎么写"和"结果怎么画"在被同一个选项控制时，用户无法表达合法的组合（比如时间序列渲染成表格），只能退回手写 SQL；而按数据类型分构建器，则让插件预置该类型的语义知识——日志级别列、trace id 列、span 的父子关系——从而在用户不写 SQL 的前提下生成正确查询。代价是插件必须对 schema 做假设，所以 OTel 映射和列名覆盖成了必配项，同时 Table/TimeSeries/SQL Editor 保留了逃生通道。

## 结论

本篇我们探讨了新版 ClickHouse Grafana 插件如何把可观测性放到新设计哲学的正中央，如何大幅简化日志和链路的查询，同时保留查询时间序列等其他数据类型的灵活性。

---

## 总结

- **4.0 是一次交互哲学的重写**：从"通用 SQL 构建器 + 渲染选项"转为"按数据类型分构建器 + Query Type 只控制布局"，把日志与链路做成一等公民。
- **OTel schema 是默认约定，不是强制**：符合标准时列名自动映射；自定义 schema 需要通过 view 或列名覆盖来对齐，否则 Traces 构建器生成的查询会取不到数据。
- **不用写 SQL 也能拿到复杂查询**：顶层 trace 识别、SLA 时长过滤、按 level 分组的日志直方图都由插件生成，SQL 始终可在经典编辑器里查看和改写。
- **跨信号跳转是这套设计的真正价值**：trace ↔ logs 的双向钻取（瀑布图、View trace logs）把三种信号粘成一个调查流程，而不是三份割裂的仪表盘。
- **Metrics 缺席是刻意为之**：ClickHouse 缺 Prometheus 摄入接口和 PromQL 支持，勉强做构建器只会是治标方案，官方选择等基础设施补齐。
- **4.0 仍标注 Beta**：接口和默认行为可能继续调整，生产环境引入前应评估版本固定策略。
