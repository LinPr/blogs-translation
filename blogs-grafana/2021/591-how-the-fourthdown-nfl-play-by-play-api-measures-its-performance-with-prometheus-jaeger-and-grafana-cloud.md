# FourthDown 的 NFL 逐球 API 如何用 Prometheus、Jaeger 与 Grafana Cloud 度量自身表现

> 原文标题：How the FourthDown NFL play-by-play API measures its performance with Prometheus, Jaeger, and Grafana Cloud
> 原文链接：https://grafana.com/blog/how-the-fourthdown-nfl-play-by-play-api-measures-its-performance-with-prometheus-jaeger-and-grafana-cloud/
> 发布日期：2021-02-06
> 原文作者：Pratik Thanki

---

## 核心要点

- FourthDown 是一个基于 HTTP REST 的 NFL 逐球数据 API，架构为 ASP.NET Core + Repository Pattern，用 OpenAPI 描述，返回 JSON，使用标准 HTTP 状态码与动词。
- 可观测性按三分法设计：logs 记录「发生了什么」，traces 记录「端到端请求长什么样」，metrics 记录「系统当前表现如何」，三者各有不可替代的用途。
- Jaeger 一上来就暴露了真正的瓶颈：多个下游 HTTP 请求是串行发出的，把多个请求改为并发之后，响应时间改善了约 5 倍。
- metrics 相比 logs/traces 有一个关键性质：数据量不随系统负载增长，因此适合定义 KPI 并据此做阈值告警、实现主动发现。
- 下一步是把 Grafana Cloud 的 Prometheus 告警用起来，并接入 Loki 做应用日志，从「事后看」转向「事中告警」。

## 导读

这是一篇实战复盘：一个单人维护的 NFL 数据 API，怎么用 Prometheus + Jaeger + Grafana Cloud 把自己的性能问题揪出来。作者先给出可观测性的三分法（logs / traces / metrics）以及各自负责回答的问题，再展示上线监控后 Jaeger 里那条「一串串行 HTTP 请求」的 trace 如何直接指向瓶颈，改并发后拿到约 5 倍改善。读完你能拿到一套小团队可以直接照搬的最小可观测性组合，以及一个判断：为什么「先上 tracing 找瓶颈」往往比「先堆指标」更快见效。

---

## 关于 FourthDown

FourthDown 是一个 API，让数据成瘾的 NFL 球迷能拿到各种信息，从赛程、球队详情到逐球比赛数据和球员体测成绩。

开发这个 API 的动机是做一个语言无关的逐球数据访问工具，因为现有的工具/库主要面向 Python/R 用户。（这个 API 的数据来自开源 R 包 [nflfastr](https://www.nflfastr.com/)。）FourthDown API 围绕 HTTP REST 协议组织，具有可预测的、面向资源的 URL，返回 JSON 编码的响应，并使用标准的 HTTP 响应码和动词。

大多数 endpoint 共用同一组基础查询参数：GameId、Season、Team 和 Week。这个 API 用 OpenAPI 格式描述，并由若干 vendor extension 支持。

在[今年早些时候宣布新的免费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=how-the-fourthdown-nfl-play-by-play-api-measures-its-performance-with-prometheus-jaeger-and-grafana-cloud&plcmt=in-text)之后，我很兴奋地用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=hp&plcmt=hero-btn1) 来监控 FourthDown。

> 太兴奋了，终于能监控我的 NFL 逐球 API 了！🏈 <https://t.co/Y1jDBHs5WZ>
>
> — Pratik Thanki (@pratik_thanki) 2021 年 1 月 16 日

这个 API 在设计时就考虑了可观测性，并利用了 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-the-fourthdown-nfl-play-by-play-api-measures-its-performance-with-prometheus-jaeger-and-grafana-cloud&plcmt=in-text) 和 [Jaeger](https://www.jaegertracing.io/) 的强大能力。我以前用过这些工具，这让我能更快地把它们集成进来收集监控数据。

从技术角度看，这个 API 基于 [ASP.NET Core](https://docs.microsoft.com/en-us/aspnet/core/introduction-to-aspnet-core?view=aspnetcore-5.0) 设计与构建，并采用 Repository Pattern。API 的整体架构如下所述。

## 可观测性原则

应用可观测性的设计围绕三个关键组件展开：

**Logging**：关于系统中发生的事件的信息，可能从抛出内存不足异常，到应用启动时配置未反映预期值，各种情况都有。它适合用来完整理解系统里到底发生过什么。

**Tracing**：关于系统收到的端到端请求的信息。一条 trace 类似一个跨越多个应用的堆栈跟踪。trace 是定位应用性能潜在瓶颈的好起点，比如异步 Web 请求、序列化或数据处理。

**Metrics**：关于系统当前表现如何的实时信息。可以定义 KPI 来构建告警，从而在性能下降时采取主动措施。相比 logs 和 traces，随着系统负载增加，用 metrics 收集的数据量保持恒定。当指标超过某个阈值时，通过告警让应用问题被察觉。例子包括 CPU 使用率高于以往、5xx 请求增加或平均响应时间上升。

> 💡 **译注**：三者成本结构不同，这决定了该先上哪个。logs 与 traces 的成本与请求量成正比——流量翻倍，存储和索引开销也翻倍；metrics 则是「按时间序列算子」的固定成本，一小时一个序列就是一个数据点，与请求量无关。所以常见做法是 metrics 常开、告警挂在 metrics 上，而 traces 用采样控制成本、只在排查时按需深入。本文的取舍正好反过来用：先用 traces 找到「哪个请求慢」，再把结论固化成 metrics + 告警。

![FourthDown 的可观测性数据流：API 同时暴露 metrics 供 Prometheus 抓取、上报 span 给 Jaeger，两者最终都在 Grafana Cloud 里被查询和展示。](/images/posts/grafana/591-how-the-fourthdown-nfl-play-by-play-api-measures-its-performance-with-prometheus-jaeger-and-grafana-cloud/01-observability.svg)

## 发现

启用监控能力并上线之后，API 的性能明显不够理想。用 Jaeger 很容易看出这一点：下面是同步 HTTP Web 请求的一个 trace 示例。（原文此处为 Jaeger 截图，抓取时丢失。）

能这么快找到这个直接影响终端用户体验的瓶颈，是一次很大的胜利。在这个案例里，改进多个 HTTP Web 请求的发送方式之后，响应时间改善了约 5 倍。做出这个改动之后，得到的 trace 变成下面这样。（原文此处为 Jaeger 截图，抓取时丢失。）

这是 Grafana 与 Jaeger 的集成视图。（原文此处为截图，抓取时丢失。）

这是监控 API 状态的仪表盘。（原文此处为截图，抓取时丢失。）

![瓶颈修复前后的对比：串行等待多个下游调用时，端到端时延是各请求耗时之和；改为并发后时延趋近最慢的那个请求，整体响应时间改善约 5 倍。](/images/posts/grafana/591-how-the-fourthdown-nfl-play-by-play-api-measures-its-performance-with-prometheus-jaeger-and-grafana-cloud/02-before-after.svg)

## 结论

上手 Grafana Cloud 启发我去进一步研究监控的其他方面，现在我很欣赏这个开源可观测性生态——Prometheus、Jaeger 和 Grafana，更不用说那些我在此项目里没用到的框架和库。

接下来，我想扩展 Grafana Cloud 的使用，用基于 Prometheus 的告警走向主动监控，并接入 [Loki](https://grafana.com/oss/loki/?pg=how-the-fourthdown-nfl-play-by-play-api-measures-its-performance-with-prometheus-jaeger-and-grafana-cloud&plcmt=in-text) 来做应用日志。

如果你有兴趣使用 FourthDown API，用任何语言上手都极其简单。可以看这篇带代码片段的文章 [FourthDown API Samples](https://pratikthanki.github.io/fourth-down-api-samples)，或者 [FourthDown API 文档](https://fourthdown.azurewebsites.net/)。

---

## 总结

- **先 traces 后 metrics 是有效的上手路径**：traces 自带调用链上下文，能直接指出「哪个下游调用在拖时间」；metrics 更适合把这个结论固化成可告警的 KPI。
- **串行变并发是最常见的性能红利**：当多个下游请求之间没有依赖，串行等待就是在累加时延；改并发后时延由最慢的那一个决定，本文拿到的改善是约 5 倍。
- **metrics 的数据量与负载无关**：这是它适合做长期趋势与告警的根本原因，也是它不适合回答「单次请求为什么慢」的原因——那正是 traces 的活。
- **小团队也能做完整可观测性**：ASP.NET Core 自身 + Prometheus + Jaeger + Grafana Cloud 免费/付费套餐，就覆盖了三个信号，不需要自建一整套后端。
- 一句话：先让 trace 告诉你去哪，再让 metric 告诉你什么时候该回去。
