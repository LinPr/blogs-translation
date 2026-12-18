# Loki 迈向 GA 之路：实时 tailing

> 原文标题：Loki’s Path to GA: Live Tailing
> 原文链接：https://grafana.com/blog/lokis-path-to-ga-live-tailing/
> 发布日期：2019-08-14

---

## 核心要点

- 实时 tailing 是 Loki 呼声最高的功能之一，它让日志一进入系统就能被看到，适用于任何层级的聚合系统。
- 实现路径是两段 WebSocket：浏览器到 Grafana 服务器、Grafana 服务器到 Loki；querier 再用 gRPC 流（HTTP/2 多路复用）从所有 ingester 取数据。
- 设计上假设 ingester 会失败，因此 tailing 是 fail-safe 的：某个 ingester 挂掉后会重新恢复，并始终保证覆盖全部 ingester。
- tailing 复用 LogQL 的全部过滤表达式，与普通查询的区别是它会一直推送，直到客户端主动断开。
- 默认按到达顺序输出，跨 stream 可能乱序；`delay-for` CLI 参数可以累积最多 5 秒来按时间重排。
- 默认刷新下拉框选「Live」即可；如果前面有反向代理，两段 WebSocket 都要单独配置。

## 导读

这篇是 Loki 「Path to GA」系列中的一篇，专门讲实时 tailing 这个功能。它回答的是「为什么 Loki 要以流的方式把日志推给用户，以及这件事在微服务架构下难在哪里」：难点不在读日志，而在于 ingester 是分布式的、会随时失败，还要保证不丢 stream。读完你会了解 tailing 的链路为什么是两段 WebSocket、gRPC stream 在这里承担什么角色、乱序问题该怎么用 `delay-for` 缓解，以及部署时反向代理这个常见坑。

---

Loki 于去年 12 月在 KubeCon 北美站发布，它是一个[受 Prometheus 启发的服务](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/)，针对存储、搜索与聚合做优化，同时让日志能在 Grafana 里被原生地轻松探索。Loki 被设计成[既可作为微服务、也可作为单体运行](https://grafana.com/blog/2019/04/15/how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths/)，并且[能把日志与指标关联起来](https://grafana.com/blog/2019/05/06/how-loki-correlates-metrics-and-logs--and-saves-you-money/)，从而帮用户省钱。

不到一年，Loki 在 GitHub 上已有近 6,500 颗星，如今正[快速逼近 GA](https://grafana.com/blog/2019/05/23/grafana-labs-at-kubecon-lokis-march-toward-ga/)。在 Grafana Labs，我们一直在努力开发让这一切成为可能的关键特性。接下来几周，我们会陆续介绍其中一些。本文聚焦于 Loki 的实时 tailing 功能。

## 它是怎么工作的

实时 tailing 是 Loki 最被期待的功能之一。它让你在日志进入系统的同时就能看到它们，因此对各个层级的聚合系统都有价值。一个常见用法是：把多个服务的日志在推往 Loki 的过程中聚合并回放，这样你能获得这些服务的实时状态，并在 bug 出现的瞬间抓住它。

下图示意一次 tail 请求经过的组件：

![两段 WebSocket 加一段 gRPC 流：浏览器与 Grafana 之间、Grafana 与 Loki 之间各一条 WebSocket，querier 到各 ingester 则是 HTTP/2 上的 gRPC stream。](/images/posts/grafana/241-lokis-path-to-ga-live-tailing/01-flow.svg)

Loki 中的 ingester 接收推送来的日志，把它们存进存储并建立索引。实时 tailing 会与某个 querier 建立 WebSocket，由这个 querier 从所有 ingester tail 日志。在基于微服务的系统里，你必须假设某些微服务会失败——在这里可能是 ingester。实时 tailing 是 fail-safe 的：它能从失败的 ingester 中恢复，并确保始终 tail 着所有 ingester。

我们用 gRPC 流从所有 ingester tail 实时日志。gRPC 流使用 [HTTP/2 流](https://www.cncf.io/blog/2018/08/31/grpc-on-http-2-engineering-a-robust-high-performance-protocol/)，它很轻量，并且在单条 HTTP 连接上多路复用。这让 querier 与 ingester 之间的通信变得高效。

Loki [支持普通查询的所有过滤与表达式](https://grafana.com/docs/loki/latest/logql#logql-log-query-language)，可以只看你感兴趣的日志——例如同一 namespace 的全部日志，或者任何标了 "error" 的日志。但与查询不同的是，它会一直推送日志，直到你主动断开请求。

Loki 还允许你在开始 tail 当前日志的同时，看到一些历史日志以获得更多上下文。比如你可以先查询当前时间之前一小时的日志，然后在同一个 tailing 请求里接上所有正在进来的日志。

> 💡 **译注**：为什么必须是「两段」WebSocket？因为浏览器不能直连 Loki 的 querier——Loki 的查询接口由 Grafana 作为数据源代理访问，认证、多租户租户头、以及 Loki 本身不提供面向浏览器的长连接端点，这些都决定了 Grafana 服务器必须做一次中继。代价是长连接在两处都要保活，任何一段的反向代理设了较短的读超时，tailing 就会周期性地静默断开。

## Log CLI

另外还有 [Log CLI](https://grafana.com/docs/loki/latest/getting-started/logcli)，一个命令行工具，可用来查询和 tail 日志。你可以用它做不少事，比如以 json 格式取日志、通过管道交给另一个命令或写入文件。

默认情况下，实时 tailing 按日志到达的顺序给出结果，因此不同 stream 之间可能出现乱序。举例来说，如果你有两个服务向 Loki 发送日志，其中一个推送较慢，你就可能看到这些 stream 之间的日志顺序错乱。我们允许通过 `delay-for` CLI 参数把日志累积最多 5 秒，也就是在给定时长内积累日志，帮助把来自所有 stream 的日志重新排序，让它们能按时间顺序呈现。该能力很可能会被加到 [Grafana Explore](https://grafana.com/docs/features/explore/) 里。

## 上手使用

要在日志写入的同时实时查看，从刷新下拉框中选择 "Live"，你应该就能看到日志实时显示出来。

注意实时 tailing 依赖两条 WebSocket 连接：一条在浏览器与 Grafana 服务器之间，另一条在 Grafana 服务器与 Loki 服务器之间。如果你跑着任何反向代理，请相应地配置它们。

## 更多关于 Loki

在其他博客文章中，我们聚焦于 Loki 的关键特性，包括 [loki-canary 对丢失日志的早期检测](https://grafana.com/blog/2019/07/18/lokis-path-to-ga-loki-canary-early-detection-for-missing-logs/)、[Docker 日志驱动插件与 systemd 支持](https://grafana.com/blog/2019/07/15/lokis-path-to-ga-docker-logging-driver-plugin-support-for-systemd/)、用 [pipeline stage](https://grafana.com/blog/2019/07/25/lokis-path-to-ga-adding-structure-to-unstructured-logs/) 给非结构化日志增加结构，以及查询优化。记得回来看更多关于 Loki 的内容。

## 总结

- tailing 的链路是「浏览器 → Grafana → Loki querier → 各 ingester」，前两段是 WebSocket，最后一段是 gRPC 流；任何一段断了整体就断。
- 微服务假设下 ingester 必然会有失败，所以实现的重点是失败后重新覆盖全部 ingester，而不是追求永不失败。
- tailing 复用 LogQL 过滤条件，但语义是「持续推送」而非「一次性返回」，这也是它不能简单实现成一个慢查询的原因。
- 跨 stream 乱序是推送模型的固有现象，`delay-for`（最多 5 秒）是用延迟换顺序的折中，不是严格的时间序保证。
- 部署时容易踩的坑在反向代理：两段 WebSocket 都要允许升级并放宽读超时，否则会表现为 tailing 一段时间后自动停止。
