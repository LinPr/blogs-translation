# Grafana 的 Splunk 插件开始支持 data link，可从日志直接跳到 trace

> 原文标题：The Splunk plugin for Grafana now supports data links for jumping directly from logs to traces
> 原文链接：https://grafana.com/blog/the-splunk-plugin-for-grafana-now-supports-data-links-for-jumping-directly-from-logs-to-traces/
> 发布日期：2021-02-09

---

## 核心要点

- Splunk 数据源插件 v2.1.0 新增 data link 支持：在数据源配置里写一条正则，从日志的 `message` 字段里抠出 trace ID，渲染成可点击的 `Parsed Fields` 标签。
- 点击标签后 Explore 面板一分为二，右侧直接加载 Tempo / Jaeger / Zipkin 里对应的那条 trace，全程不离开 Grafana，Splunk 侧配置一行都不用改。
- 前提三条：Grafana Enterprise 且插件 >= 2.1.0（或直接用 Grafana Cloud）、已配好一个 trace 后端数据源、应用已把 trace ID 打进日志。
- 三个后端可以共用几乎相同的正则，例如 `tempo_trace_id[^0-9a-z]*([0-9a-z]+)`，一次配置加三条链接即可。
- Tempo 不建 trace 索引、只按 ID 取数据，因此能以远低于「建大索引」方案的成本存下 100% 的 trace，代价是必须知道确切 ID——data link 正好补上这一环。

## 导读

Splunk 用户在 Grafana 里看日志，过去想追一条 trace 只能自己切到 Jaeger/Tempo/Zipkin 界面、再凭记忆把 ID 贴过去，上下文全丢。v2.1.0 把「日志字段 → 一条可点击的链接」变成数据源配置里的正则，于是点一下 Explore 里的蓝色标签，右侧就出现对应 trace。读完你能拿到完整的配置步骤（装什么版本、写什么正则、怎么验证），也会明白为什么这件事对选了 Tempo 的人特别重要：Tempo 省掉了索引成本，却把「你得知道 ID」这个负担留给用户，data link 正是那个把负担接走的东西。

---

> 编辑更新：本文已更新，以反映 Splunk 数据源插件对 Grafana Cloud 用户可用性方面的变化。

大家好！我是 Solutions Engineering 团队的 Éamon Ryan。进入 2021 年，[Splunk 数据源插件](https://grafana.com/blog/2020/02/18/everything-you-need-to-know-about-the-splunk-plugin-for-grafana/?pg=blog&plcmt=body-txt)发布了新版本 v2.1.0——拥有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 许可的用户都可以用它。这个版本修掉了一些边缘场景的 bug，不过我认为最大的变化是新增了对 data link 的支持！

## 什么是 data link？

[Data link](https://grafana.com/docs/grafana/latest/linking/data-links/?pg=blog&plcmt=body-txt) 其实出现在 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 内部的多个位置。它让你从某个数据点链接到另一个地方，目标可以在 Grafana 内部，也可以在 Grafana 之外，比如新开一个浏览器标签页。最近的一个例子是 exemplar 支持——它在 [Grafana 7.4](https://grafana.com/blog/2021/02/04/grafana-7.4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more/?pg=blog&plcmt=body-txt) 中引入，并且[已经加到 Grafana Cloud](https://grafana.com/blog/2022/02/23/introducing-exemplar-support-in-grafana-cloud-tightly-coupling-traces-to-your-metrics/?pg=blog&plcmt=body-txt) 里。

它们可以配合 [time series panel](https://grafana.com/docs/grafana/latest/visualizations/time-series/?pg=blog&plcmt=body-txt)、[stat panel](https://grafana.com/docs/grafana/latest/visualizations/stat-panel/?pg=blog&plcmt=body-txt)、[gauge panel](https://grafana.com/docs/grafana/latest/visualizations/gauge-panel/?pg=blog&plcmt=body-txt) 或 [bar gauge panel](https://grafana.com/docs/grafana/latest/visualizations/bar-gauge-panel/?pg=blog&plcmt=body-txt) 使用。反过来，一些数据源本身就支持 data link，例如 [Elasticsearch](https://grafana.com/docs/grafana/latest/datasources/elasticsearch/?pg=the-splunk-plugin-for-grafana-now-supports-data-links-for-jumping-directly-from-logs-to-traces&plcmt=in-text#data-links?pg=blog&plcmt=body-txt) 和 [Grafana Loki](https://grafana.com/docs/grafana/latest/datasources/loki/?pg=blog&plcmt=body-txt) 数据源插件。（Loki 把它叫作「[derived fields](https://grafana.com/docs/grafana/latest/datasources/loki/?pg=the-splunk-plugin-for-grafana-now-supports-data-links-for-jumping-directly-from-logs-to-traces&plcmt=in-text#derived-fields?pg=blog&plcmt=body-txt)」，因为中间要先做一层解析。）

## 我会拿 data link 做什么？

比方说你想点一下某条曲线或某个柱子，或者想把某个日志字段送到另一个工具里去。这正是 data link 的用武之地。

这个特性最强大的用法之一，是在 Grafana 内部从日志跳到 trace，而且不丢失任何上下文。你可能已经知道，从 Grafana 7.0 起就可以把 Zipkin 或 Jaeger 这些 trace 后端加成数据源；Grafana 7.3 又加上了 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 这个 trace 后端数据源。于是你有三种可选的 trace 方案，都能在 Grafana 里跳转并可视化。

## 如何上手

那么，如果我已经有这些 trace 系统之一，怎么从我的 Splunk 日志跳到 trace 呢？

假设你已经具备：

- 配置了 Splunk 插件 v2.1.0 及以上的 Grafana Enterprise（如果暂时没有 Grafana Enterprise 许可，也可以通过 Grafana Cloud 使用 Splunk 插件。[立即注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt&cta=splunk)！）
- 已配置好一个 trace 后端数据源：Tempo、Jaeger 或 Zipkin
- 应用代码已经插桩，会把 trace ID 打进日志

那么，只要对 Splunk 数据源配置做一点小小的改动，就能把它跑起来。

第一步，确认 trace ID 确实出现在日志里。这里我只在 Explore 里做一次简单查询。在完整的日志行里可以看到，我的应用把三种后端对应的 trace ID 都打了出来，分别是 `tempo_trace_id`、`jaeger_trace_id` 和 `zipkin_trace_id`，对应 Grafana Tempo、Jaeger 和 Zipkin。

展开日志行就能看到所有字段，trace ID 就放在 `message` 字段里。

好，trace ID 有了，接下来让它们真正发挥作用。

Splunk 数据源的配置项里，底部多了一个新区域。点 `Add` 之后会显示需要填写的字段。

我准备加三条链接，把三种 trace 后端都演示一遍。它们基本上用同一个正则，例如 `tempo_trace_id[^0-9a-z]*([0-9a-z]+)`。

点一下 `Save & Test`，确认自己没有犯什么明显的错误，然后就可以回到 Explore 页面查看结果了。

差别在哪？注意顶部现在多了三个新的 `Parsed Fields`，每一个对应我配置的一条 data link。这本身已经够好了，因为我完全没有改动 Splunk 侧的配置就把它们取了出来。

不过真正的魔法是那些蓝色标签：点其中任意一个，Explore 面板会一分为二，直接在右边显示对应的那条 trace。

**Tempo：** 点开后在 Explore 右侧看到 Tempo 加载的那条 trace。

**Jaeger：** 同样操作，右侧换成 Jaeger 加载的 trace。

**Zipkin：** Zipkin 后端同理。

![同一个 Splunk 日志行里带三种 trace ID，data link 用正则把它们分别解析成标签，点击后按各自后端的方式加载同一条 trace。](/images/posts/grafana/592-the-splunk-plugin-for-grafana-now-supports-data-links-for-jumping-directly-from-logs-to-traces/01-log-to-trace.svg)

## 这有什么帮助？

其实这是两部分答案。

第一，它体现了 Grafana 的一个核心目标和优势：让数据民主化，让所有东西更容易在一个地方看到。你不再需要单独跳到 trace 后端、再重新建立上下文才能缩小到相关 trace，因此可以更快地排查、观测并解决问题。

第二，如果你选择用 Grafana Tempo，帮助会更大。关于 Tempo 是什么，已经有一篇[非常棒的博文](https://grafana.com/blog/2020/10/27/announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system/?pg=the-splunk-plugin-for-grafana-now-supports-data-links-for-jumping-directly-from-logs-to-traces&plcmt=in-text)，也有[可点播的网络研讨会](https://grafana.com/go/webinar/getting-started-with-tracing-and-grafana-tempo/?pg=blog&plcmt=body-txt)。这里只结合本文给出几条要点：

- 现有的 trace 方案必须为 trace 建大索引（借助 Cassandra 或 Elasticsearch 之类的工具），才能让它们可被搜索。
- 大索引很贵，所以把所有 trace 样本都存下来，成本可能高到不可行。
- Tempo 不给 trace 建索引；它本质上就是一台「按 ID 取 trace」的存储机。
- 因此，Tempo 能以其他 trace 后端零头的成本运行，同时还能存下 100% 的 trace。

所以，用 Tempo 作后端，你就能以很划算的方式存下 100% 的 trace，同时保持 Jaeger/Zipkin/OpenTelemetry 的应用插桩不变，只改 trace 发送的目的地。唯一的代价是：你必须知道 trace 的确切 ID 才能找到它。data link 就是补上这块拼图、把这个代价顺畅消化掉的东西，而且全部在 Grafana 内部完成。

> 💡 **译注**：为什么这件事值得专门发一篇公告？因为「日志 → trace」的跳转在 2021 年并不是一个按钮，而是一份手工劳动：运维得从日志里肉眼找出 trace ID，复制，切到另一个界面，粘进查询框。data link 把这套动作固化进数据源配置：插件按正则把 ID 取出来，Grafana 再把它拼进 trace 后端的查询 URL，点击就是一次普通的跳转。所以 Splunk 侧不需要任何改动，也不需要额外权限。换句话说，它卖的不是新功能，而是把「上下文重建」这部分人肉成本降到了零。

这件事在 Grafana Loki 和 Elasticsearch 上早就可行，而现在有了 Splunk 插件的 2.1.0 版，这项能力也扩展到了 Splunk！如果你以前属于「Tempo 看着很棒，但我没法从 Splunk 直接跳到 trace，所以用不了」的那类人，现在不用再纠结了。

## 了解更多

Splunk 插件的这些改进是对 trace 故事的一次很好的补充。如果你还没听说，在「指标 → trace」这一侧最近也有新进展，即 [Grafana 7.4](https://grafana.com/blog/2021/02/04/grafana-7.4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more/?pg=the-splunk-plugin-for-grafana-now-supports-data-links-for-jumping-directly-from-logs-to-traces&plcmt=in-text#prometheus-exemplar-support?pg=blog&plcmt=body-txt) 和 [Grafana Cloud](https://grafana.com/blog/2022/02/23/introducing-exemplar-support-in-grafana-cloud-tightly-coupling-traces-to-your-metrics/?pg=blog&plcmt=body-txt) 中对 Prometheus exemplar 的支持。

要了解更多或开始使用 Splunk 数据源插件，可以阅读 [Splunk 解决方案页](https://grafana.com/solutions/splunk/visualize/?pg=blog&plcmt=body-txt)上的内容，或者[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=Splunk&pg=blog&plcmt=body-txt)。

*如果你还没在用 Grafana Cloud——开始做可观测性最省事的方式——* *[现在注册即可获得 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt&cta=splunk)* *，不限指标、日志、trace 和用户数量，支持长期保留，并可使用一个 Enterprise 插件。*

---

## 总结

- **真正的增量是「少切换一次界面」**：v2.1.0 的功能增量只有 data link，但对排查者的价值是把日志上下文和 trace 视图并排放在同一个 Explore 页面里。
- **配置成本极低，前提却不低**：正则只写一条、链接只加三条，但必须先有 Enterprise 许可（或 Cloud 账号）、先配好 trace 后端、应用先打出 trace ID，三者缺一不可。
- **正则要按字段名锚定**：三个后端共用同一套解析逻辑，靠的是 `tempo_trace_id` / `jaeger_trace_id` / `zipkin_trace_id` 这样的字段前缀；字段名改了，链接就断。
- **Tempo 与 data link 是互补而非替代**：Tempo 省掉索引成本，把「按 ID 查」变成唯一入口；没有 data link 这类东西，低成本存储反而会变成使用门槛。
- 一句话：这是把「日志到 trace」从手工复制粘贴，变成数据源里一条正则的事。
