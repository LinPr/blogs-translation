# Grafana 7.0 新功能：Trace viewer，以及与 Jaeger、Zipkin 的集成

> 原文标题：New in Grafana 7.0: Trace viewer and integrations with Jaeger and Zipkin
> 原文链接：https://grafana.com/blog/new-in-grafana-7-0-trace-viewer-and-integrations-with-jaeger-and-zipkin/
> 发布日期：2020-05-23

---

## 核心要点

- Grafana 7.0 首次内置 trace viewer，并同时提供 Jaeger 与 Zipkin 两个分布式追踪数据源。
- trace viewer 的 UI 组件直接来自 Jaeger 开源实现，Grafana 没有另造一套，因此用过 Jaeger 的人会觉得熟悉。
- 两个数据源都只带基础查询：按 trace ID 直接查，或按 service name + operation name + trace duration 从选择器里挑一条。
- 与 Loki 的 derived fields 打通后，日志里的 `traceID=(\w+)` 可以变成内部链接，点击即在 Explore 里用 Jaeger 数据源打开该 trace。
- 这是 Grafana「多数据源互通」的第一步；官方明确后续要做 metric→trace、trace→log，以及主流云厂商的集成。

## 导读

Grafana 7.0 把 traces 接进了自家 UI，这篇文章回答的是「接进来了，然后呢」。结论是：trace viewer 本身并不稀奇，因为它就是 Jaeger 的组件；真正新增的能力是「从日志跳进 trace」这条内链。有了它，排查路径从「先怀疑是哪个服务，再去找它的 trace」变成「在日志里看到 traceID，直接点开」。读完你会知道 7.0 的 tracing 能力边界在哪——它只是查看器和查询入口，不负责采集，也不负责存储，Jaeger 和 Zipkin 该跑还得自己跑。

---

转向可扩展的分布式微服务架构，对任何组织都是巨大挑战。理解系统、定位错误源头变得更困难。日志变得更乱，把一个具体请求的完整图景拼出来可能非常耗时，甚至根本不可能。

分布式追踪能解决以上所有问题。与火焰图类似，分布式追踪帮你理解应用里正在发生什么，无论它是单体应用，还是拥有数百个微服务的分布式应用。

把 traces 支持加进 Grafana，是我们打造完整可观测性平台这一长期目标的一部分。我们去年起步，推出了 [Explore](https://grafana.com/docs/grafana/latest/features/explore/?pg=new-in-grafana-7-0-trace-viewer-and-integrations-with-jaeger-and-zipkin&plcmt=in-text) 和[第一批日志集成](https://grafana.com/blog/2019/01/02/closer-look-at-grafanas-user-interface-for-loki//?pg=new-in-grafana-7-0-trace-viewer-and-integrations-with-jaeger-and-zipkin&plcmt=in-text)。今年，随着 [Grafana 7.0 刚刚发布](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/?pg=new-in-grafana-7-0-trace-viewer-and-integrations-with-jaeger-and-zipkin&plcmt=in-text)，我们更进一步，加上了 trace viewer，以及面向两个流行分布式追踪系统 [Jaeger](https://www.jaegertracing.io/) 和 [Zipkin](https://zipkin.io/) 的数据源。

开始做追踪集成时，有一个问题是：trace view 这个可视化组件该怎么实现。我们不想重新发明轮子，想把精力集中在功能与可用性上。Jaeger 团队做了一件非常出色的工作，用我们已经在用的同一套技术提供了极好的 UI 和功能完备的 trace view 组件。既然他们愿意把这套 UI 嵌进 Grafana，这比任何其他方案都更合理。所以要向他们致谢——做出这么好的工具并开源，让其他人也能受益。

这意味着大量用户会觉得 Grafana 的追踪 UI 很眼熟。

来看一眼：

此外，我们还受益于大量的性能优化，以及一个信息密度很高的 UI。trace viewer 允许你用便捷的缩略图（minimap）放大到 trace 的某个特定区域，以便看清更短的 span。每个 span 都可以展开，查看与这个 trace 相关的各种 span 详情，比如 tags 或 logs。

> 💡 **译注**：这里说的「缩略图定位」不是装饰性交互。一条深链路动辄上百个 span，时间轴上短 span 只有几毫秒宽，在整条 trace 的尺度上根本点不中；minimap 提供的是「先框选一段时间窗，再在窗内看细节」的两级缩放，本质是把「时间分辨率」做成用户可调的，而不是把整个 trace 一次性铺满屏幕。同样的取舍在火焰图里也能看到——这是 trace 可视化的通用难题，不是 Jaeger 特有的设计。

Jaeger 和 Zipkin 数据源都只带基础查询功能：你可以按 trace ID 搜索，也可以基于 service name、operation name 和 trace duration 从选择器里挑出一条 trace。

在 Grafana 里直接看 trace，只是可观测性体验的一小部分。真正的挑战是搞清楚你该去看什么。作为走向完整体验的第一步，我们还引入了与 [Loki derived fields](https://grafana.com/docs/grafana/latest/features/datasources/loki/?pg=new-in-grafana-7-0-trace-viewer-and-integrations-with-jaeger-and-zipkin&plcmt=in-text#derived-fields) 的内部链接。

derived fields 允许你通过解析日志内容动态创建新字段。除此之外，它还允许你用字段值添加链接。在 Grafana 7.0 之前，你已经可以用这个功能创建字段并添加任意外部链接。现在你还可以配置指向 Grafana 内受支持数据源的链接，并把字段值作为目标数据源查询的一部分。例如，你可以用 `traceID=(\w+)` 这样的正则表达式从日志里捕获 trace ID，然后把它作为 Jaeger 查询的值。这个链接随后会打开 Explore，Jaeger 数据源已选中、trace ID 已填好。

![日志到链路的跳转链路：derived field 用正则从日志行抽出 traceID 生成内部链接，点击后在 Explore 里以 Jaeger 数据源打开该 trace，再由 trace viewer 渲染。](/images/posts/grafana/422-new-in-grafana-7-0-trace-viewer-and-integrations-with-jaeger-and-zipkin/01-derived-field-link.svg)

这是你利用多个数据源、在它们之间关联数据的最早方式之一。接下来，我们会支持更多数据源和更多集成。从指标里找到 trace、从 trace 跳到它的日志，以及与最常见的云厂商集成，都只是正在推进的事情中的几件。

最终，我们的目标是在可观测性的各个侧面提供完整体验，让你看到应用的行为、更快更容易地解决问题。同时我们想保持大帐篷（big tent）理念，允许你自由混搭任何你选择的数据源。

> 💡 **译注**：「大帐篷」在 Grafana 语境里不是市场口号，而是架构约束：Grafana 自身不做存储，所有数据都留在用户自己的 Prometheus、Loki、Jaeger 或云厂商那里，Grafana 只负责查询与呈现。这解释了为什么 7.0 的 tracing 只提供 viewer 和数据源、却没有采集端——采集属于 OpenTelemetry 或各追踪系统自己的职责。代价是「完整体验」永远依赖数据源之间的 ID 对齐，这也正是 derived fields 这种看起来很不起眼的机制成了关键一环的原因。

## 升级到 Grafana 7.0

想试用 trace view 以及 Jaeger、Zipkin 集成，在[这里](https://grafana.com/get/?isource=blog&pg=new-in-grafana-7-0-trace-viewer-and-integrations-with-jaeger-and-zipkin&plcmt=in-text)获取 7.0。

[获取 Grafana 7.0](https://grafana.com/get/?isource=blog)

再看看 Grafana 7.0 的其他新特性：

- [auto grid layout](https://grafana.com/blog/2020/04/23/grafana-v7.0-is-coming-soon-check-out-this-sneak-peek-of-the-auto-grid-layout/?pg=new-in-grafana-7-0-trace-viewer-and-integrations-with-jaeger-and-zipkin&plcmt=in-text)
- [新版 table panel](https://grafana.com/blog/2020/04/28/grafana-7.0-sneak-peek-new-table-panel-for-dashboards/?pg=new-in-grafana-7-0-trace-viewer-and-integrations-with-jaeger-and-zipkin&plcmt=in-text)
- [Explore 中的查询历史](https://grafana.com/blog/2020/04/30/grafana-7.0-sneak-peek-query-history-in-explore/?pg=new-in-grafana-7-0-trace-viewer-and-integrations-with-jaeger-and-zipkin&plcmt=in-text)
- [panel inspector](https://grafana.com/blog/2020/05/11/grafana-7.0-sneak-peek-panel-inspector-lets-you-get-raw-data-and-download-as-csv/?pg=new-in-grafana-7-0-trace-viewer-and-integrations-with-jaeger-and-zipkin&plcmt=in-text)

---

## 总结

- **7.0 的 tracing 是「查看器 + 查询入口」，不是追踪系统**：采集与存储仍由 Jaeger、Zipkin 承担，Grafana 只是多了一个前端。
- **复用 Jaeger 的 UI 是对的取舍**：省下重写组件的成本，换来与其他 tracing 工具一致的操作习惯，代价是 Grafana 对 trace view 的定制空间受上游实现约束。
- **两个数据源的查询能力都很基础**：只有 trace ID 直查和 service/operation/duration 选择器，没有服务依赖图、没有基于属性的复杂过滤，复杂查询要去 Jaeger 自己的 UI 里做。
- **derived fields 是这套集成的关键机制**：它把「日志里的一个字符串」变成「一个能跳转的入口」，这也是 Grafana 后续在 metrics、logs、traces 之间做关联的通用手法。
- **容易踩的坑**：内链跳转会打开 Explore 并带上数据源与 trace ID，如果日志里的 trace ID 格式和后端不一致（比如 32 位十六进制被截断），链接能点但查不到结果。
- 一句话：Grafana 7.0 让 trace 有了自己的面板，但让你能找到那条 trace 的，仍然是日志里的 traceID。

