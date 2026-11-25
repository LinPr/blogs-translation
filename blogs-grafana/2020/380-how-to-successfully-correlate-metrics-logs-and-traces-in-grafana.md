# 如何在 Grafana 中成功关联 metrics、logs 与 traces

> 原文标题：How to successfully correlate metrics, logs, and traces in Grafana
> 原文链接：https://grafana.com/blog/how-to-successfully-correlate-metrics-logs-and-traces-in-grafana/
> 发布日期：2020-04-01

---

## 核心要点

- Grafana Labs 的目标是把 Grafana 从「好看的 dashboard 工具」变成完整的可观测性平台，关键不在展示三种信号，而在能在三者之间来回跳转。
- metrics → logs 的前提是**两边标签一致**：Prometheus 与 Loki 用同一套 label，就能把 Prometheus 查询里的标签值直接塞进 LogQL 查询。
- 标签一致要靠 `kubernetes_sd_configs` 自动发现同一套 label，但自动发现的标签带 `__` 前缀且默认被丢弃，必须做 relabel 才能对齐。
- logs → traces 更简单也更通用：日志里带上 `traceId`，再把 Loki 数据源配置成能链接到 Jaeger 的 trace UI，就能从日志行一键跳到 trace。
- 拿到 `traceId` 比预想的麻烦：OpenTracing API 本身不暴露 traceId，要先把 OpenTracing context 强转成 Jaeger 专属 context 才能取到。
- 当时还缺两块：metrics 到具体 trace（要靠 exemplars，Prometheus 团队在做）、trace 到它产生的日志（需要把 trace viewer 做进 Grafana）；长期方案是名为 Experience 的数据源分组概念。

## 导读

这篇整理自 Grafana Labs 全栈工程师 Andrej Ocenas 在 FOSDEM 2020 的演讲，回答的是一个很具体的问题：在 Grafana 里看到指标飙高之后，怎么三步之内落到那条出问题的日志、再到那个慢 trace。答案不是某个新功能，而是一套「约定」——Prometheus 和 Loki 共享标签、应用日志里打进 traceId、Loki 数据源配好到 Jaeger 的跳转。读完你会知道每一跳需要改什么配置、为什么 2020 年还做不到「从延迟图直接点进慢 trace」，以及 Grafana 打算用什么办法把数据源之间的关系变成一等公民。

---

众所周知，Grafana 项目最初的目的是让每个人的 dashboard 体验更好，能轻松做出像下面这样漂亮又实用的 dashboard：

*（原文此处是一张 Grafana dashboard 截图。）*

但正如 Grafana Labs 的全栈开发者 Andrej Ocenas 在最近的 FOSDEM 2020 演讲中所说，公司对 Grafana 的野心不止于做一个漂亮的 dashboard 应用。

Grafana Labs 现在真正想做的，是把 Grafana 变成完整的可观测性平台。他说，这意味着不只是把 metrics、logs 和 traces 展示给用户看，还要让用户「能够在它们之间做关联，并用好这三大支柱来快速解决问题」。

在演讲中，Ocenas 讲了 Grafana 当时整合 metrics、logs 和 traces 的能力，演示了如何配置 Grafana 和应用代码来启用这些能力，并讨论了未来如何把这一切做得更简单。

Grafana 会成为理想可观测性平台的一个原因是：它既是开源的，也是开放的平台，所以你可以任意选择数据源——或者数据源的组合。

「这也意味着任何数据源插件都可以实现我们的 API，从而参与到可观测性图景里来，」他说。它同样能提供他接下来在演讲中重点介绍的这些功能。

## 从 metrics 到 logs

首先是：如何在 Grafana 中关联 metrics 和 logs。

「想象你有一个服务，你看到错误响应的尖峰，想快速跳到日志去弄明白发生了什么、为什么会报错，」Ocenas 说。「这通常很费时间，尤其是当日志存在另一个系统里的时候。」

Grafana 想让这件事变容易，但需要几个前提：

- **应用插桩。** 具体来说你需要 [Prometheus](/oss/prometheus/?pg=how-to-successfully-correlate-metrics-logs-and-traces-in-grafana&plcmt=in-text) 和 Loki，它们是第一批实现了正确 API 的数据源插件。
- **两个系统使用匹配的标签。** Prometheus 和 Loki 都用 label 给数据打标记，也用 label 做查询。两边使用同样的 label，你就能从 Prometheus 查询里取出关键部分，放进 Loki 查询。
- **配置好数据源的 Grafana。** 像配置其他任何数据源那样配置它们。

{{< figure src="/images/posts/grafana/380-how-to-successfully-correlate-metrics-logs-and-traces-in-grafana/01-correlate.svg" caption="三类信号的关联链路：Prometheus 与 Loki 共享 label 完成 metrics→logs，日志里的 traceId 完成 logs→traces；反向的 metrics→trace 依赖 exemplars，trace→logs 依赖 Grafana 内置 trace viewer。" >}}

> 💡 **译注**：为什么「标签一致」是整件事的地基，而不是可选的优化？因为 Grafana 的关联能力不是自己去理解两种查询语言，而是把 A 查询里的**变量值**填进 B 查询的模板位置。Prometheus 和 Loki 恰好共享同一套 label 模型，所以 `container_name`、`namespace`、`pod` 这类键值可以直接搬过去；一旦两边的 label 名不同（比如一边叫 `app` 一边叫 `job`），关联就退化成人工复制粘贴。反过来讲，只要标签对齐，你甚至可以不用 Grafana 的联动功能，在自己写的 Explore 查询里手工完成同样的跳转。

### 插桩与标签：Prometheus

下面这段 Go 片段展示了如何在 Prometheus 里为应用做插桩。

*（原文此处是一段 Go 代码片段。原文正文中没有给出代码文本，仅有截图。）*

「Prometheus 的工作方式是你需要在一个 endpoint 上暴露指标，然后 Prometheus 按固定间隔抓取这个 endpoint 获取指标，」Ocenas 解释。「有很多客户端库或者 exporter 可以帮你做这件事。」

在这个例子里，暴露的是请求耗时的 histogram。

你必须在 Prometheus 的服务端配置 label，也就是定义 Prometheus 应该抓取哪些 target。

「在 Grafana 我们大量使用 Kubernetes，而 Prometheus 与 Kubernetes 的集成非常好，它可以从 Kubernetes API 自动发现你所有的服务和标签，」他说。「所以创建 label 很容易。」

这是通过 `kubernetes_sd_configs` 这个键来配置的。

有一点需要注意：它给你的标签会带双下划线前缀。Prometheus 默认会丢弃这些标签。所以当你用这些自动发现的标签来创建 Prometheus 里真正的标签时，仍然需要做 relabel 配置。

「通常你不会想手工做这件事，」他指出。为了让配置更简单，理想情况下会使用像预定义 Helm chart 或者（如果你用 Tanka 的话）Jsonnet 库这样的东西。

如果你不想用 Kubernetes 或自动发现功能，那就需要静态配置标签，如下所示：

*（原文此处是一段静态标签配置的截图。）*

### 插桩与标签：Loki

「对 Loki 来说，你不需要任何特殊的日志客户端库，」Ocenas 说。「你大概可以直接用现在已经在用的东西。」

下面是一段 gokit 的日志代码片段，它被用在多个 Grafana 应用里：

*（原文此处是一段 gokit 日志代码的截图。）*

要记住，这并不会把日志送到 Loki。

为此你会用到 fluentd、fluentbit 或者 Docker logging driver 之类的东西。你也可以用 promtail agent，Ocenas 在他的例子里用的就是它。「这样一来，它就是跑在你应用旁边的一个东西，工作方式是抓取你的日志文件，然后把日志发给 Loki，」他解释。

「promtail agent 的一个好处是，」他说，「它使用和 Prometheus 相同的自动发现特性和机制。」

它也会给你同样的标签——不过同样地，这些标签会带双下划线前缀，所以你需要重新打标签，确保它们与 Prometheus 的标签一致。

有一件重要的事需要注意：使用自动发现特性时，你需要为 Promtail 创建一个特殊标签来告诉它要抓取什么：`__path__`（见上图最后一行）。

和 Prometheus 的例子一样，Ocenas 建议使用预定义的配置模板，确保 Prometheus 和 Loki 里最终的标签是一致的。

### 查询

拥有相同的标签，你就能跑相似的查询，并得到跨应用关联的数据。

下图中示例的顶部是一个 Prometheus 查询。你可以从那里取出标签，构造一个 Loki 查询，返回与这个指标相关联的数据。

*（原文此处是一张 Prometheus 查询与 Loki 查询对照的截图。）*

这很容易集成，因为 Prometheus 和 Loki 有相似的查询语言和标签体系。但 Ocenas 说，任何数据源都可以实现一套 API，让它能把其他数据源的查询翻译成自己的查询语言。

随后他做了一次现场演示，从演讲的 8:36 开始（[视频](https://ftp.heanet.ie/mirrors/fosdem-video/2020/UD2.120/tracing_grafana.mp4)）。

## 从 logs 到 traces

谈到加入 traces 时，「这个集成稍微简单一些，也更通用，」Ocenas 说。

前提是：

- **为 traces 做应用插桩。** 它能配任何 tracing 后端工作，但 Ocenas 这里用的是 Jaeger。
- **在日志里记录 traceId。** 你需要确保应用把 traceId 写进日志。
- **配置好 Loki 数据源。** 它需要能链接到 Jaeger 的 trace UI。

> 💡 **译注**：为什么 logs → traces 比 metrics → logs 更「通用」？因为这一跳的载体是一个**字符串**：日志行里出现的 `traceId` 是自描述的，Grafana 只需要一条正则把它抠出来，剩下的交给链接模板，完全不关心 trace 后端是 Jaeger、Tempo 还是别的什么。而 metrics → logs 依赖两个系统在 label schema 上达成一致，这是结构性耦合。这也解释了后来 Grafana 的演进：derived fields 这类「正则 + 链接」的机制成了最稳定的集成方式，因为它对后端零假设。

### 插桩

下面是一个例子：创建一个 Jaeger tracer，然后用 OpenTracing API 把这个 tracer 设为应用的全局 tracer。

*（原文此处是一段 Go 插桩代码的截图。）*

然后，你在别处为某个操作创建一个 span，如下例所示。Ocenas 说，你可以手工做，「但理想情况下你会希望 Web 框架替你处理——尤其是在请求上创建 trace，然后把 trace 跨服务边界传播。」

这个例子同样使用了包装 Jaeger tracer 的 OpenTracing API。

你还需要让 traceId 出现在日志里。

「这比你预想的要复杂一点，」他指出，「主要是因为 OpenTracing API 实际上并不知道 traceId 这件事。它有点像是 tracer 的内部实现。」（Ocenas 说他觉得这一点很快会改变。）

「但这里我们必须先拿到 OpenTracing context，把它转换成 Jaeger 专用的 context，然后从那里取出 traceId。」

随后 Ocenas 又做了一次现场演示，从演讲的 13:45 开始（[视频](https://ftp.osuosl.org/pub/fosdem/2020/UD2.120/tracing_grafana.mp4)）。

## 还缺什么——以及正在做什么

演示所展示的是：从延迟图直接跳到慢 trace 会好得多。尤其因为当时并没有简单的方法去筛选出耗时最长的 trace，从而找出问题所在。

「所以这件事需要后端的支持，需要数据源自身的支持，」Ocenas 说。「Prometheus 团队正在做这个。」他们的计划是用 exemplars，也就是把某个样本的 traceId 关联到给定的指标和 histogram bucket 上。

「你会有 99 分位的 bucket，那里已经有某个 traceId，我们就能在 Grafana 里用它，把你从图上直接链接到正确的 trace——让到达那里变得更容易，」他解释。

这很快会在 Grafana 中实现。

他说另一件会很好的事是从 traces 跳到别处——比如某个特定 trace 所产生的日志。

为了让这件事成为可能，有一个团队正在把 trace viewer 直接集成进 Grafana。

## Grafana「Experiences」

总体而言，Ocenas 说 Grafana Labs 想让数据源之间的这种连接尽可能简单。所以公司正在引入一个叫 Experience 的东西（这是暂定名）。

那它是什么？

「通常你的数据源会按某种逻辑分组，」他说。「你有监控某个应用的 metrics、tracing 和 logging 数据源。然后你可能有另一组数据源在监控另一个应用或者集群。目前 Grafana 里没有办法表达这种关系，因为我们只有一个平铺的数据源列表，彼此之间没有任何连接。」

他说，想法是在 Grafana 里引入一个概念，让用户能够在多个数据源和视图之间拥有完全连通的体验，而不用手工配置每一条连接。

这也意味着，如果 Grafana 新增了一个视图或者跳转，用户不需要额外配置，因为它已经知道哪些数据源是相互关联的。

「我们希望这会推动 Grafana 做出更好的界面，」他说，「也会让 Grafana 的关联故事对用户来说好得多。」

## 总结

- **关联的三种实现方式成本不同**：共享 label（结构性耦合，要求两边 schema 对齐）、日志里带 traceId（字符串 + 正则，对后端零假设）、exemplars（需要数据源原生支持）。越靠前的越难统一，越靠后的越通用。
- **标签对齐是 metrics→logs 的硬门槛**：`kubernetes_sd_configs` 自动发现的标签带 `__` 前缀，不 relabel 就等于没对齐；这一步用 Helm chart / Jsonnet 模板固化，比每套服务手写可靠得多。
- **`traceId` 的获取在 2020 年是坑**：OpenTracing API 不暴露它，必须强转成 Jaeger 专用 context；这也是当时提倡换用能原生暴露 traceId 的 SDK 的原因。
- **拿不到「从图跳到慢 trace」不要以为是配置问题**：那是 exemplars 还没落地，属于后端能力缺口，不是 Grafana 的问题。
- **Experience 解决的是组织问题而不是查询问题**：它要把平铺的数据源列表变成有拓扑关系的分组，从而省掉「每新增一个视图就配一遍数据源关联」的重复劳动。
- 一句话：Grafana 的关联能力建立在几个很小的约定上——同名标签、日志里的 traceId、数据源之间的链接模板——约定越小，越能跨越不同后端。
