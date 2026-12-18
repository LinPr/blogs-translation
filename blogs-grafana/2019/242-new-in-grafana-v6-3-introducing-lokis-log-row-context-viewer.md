# Grafana v6.3 新特性：Loki 日志行上下文查看器

> 原文标题：New in Grafana v6.3: Introducing Loki’s Log Row Context Viewer
> 原文链接：https://grafana.com/blog/new-in-grafana-v6-3-introducing-lokis-log-row-context-viewer/
> 发布日期：2019-08-15

---

## 核心要点

- Grafana v6.3 在 Explore 里给 Loki 日志加了「Show Context」按钮，鼠标悬停在某行日志上即可出现，点一下就能看到该行前后的日志。
- 它解决的问题是：用过滤表达式搜出来的结果只剩命中行，恰好丢掉了错误发生前后最关键的上下文。
- 上下文查看器只在带搜索词（filter expression）的查询结果上可用，纯 selector 查询不会出现该按钮。
- 派生出的上下文查询沿用原查询的**同一组标签**，因此想看更多主机的日志，必须先把 host 标签从 selector 里去掉。
- 对 on-call 场景价值最大：隐藏的相邻日志行往往包含告警根因的更多信息。

## 导读

这篇是 Grafana v6.3 的配套说明，只讲一个小功能：Loki 日志行的上下文查看器。它回答的是「为什么日志搜索需要前后文」这个很实际的问题——过滤表达式把你带到错误那一行，却把原因留在视野之外。读完你会知道这个按钮什么时候出现、它背后的查询是怎么构造的，以及为什么「沿用同一组标签」这条限制会让人看不到想要的结果。

---

随着 Grafana [v6.3](https://grafana.com/blog/2019/08/06/grafana-v6.3-released/) 的发布，我们为 Grafana [Explore](https://grafana.com/docs/features/explore/) 中的 [Loki](https://github.com/grafana/loki) 日志探索流程带来了一项重要改进。

Loki 于去年 12 月在 KubeCon 北美站发布，它是一个[受 Prometheus 启发的服务](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/)，针对存储、搜索与聚合做优化，同时让日志能在 Grafana 里被原生地轻松探索。Loki 被设计成[既可作为微服务、也可作为单体运行](https://grafana.com/blog/2019/04/15/how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths/)，并且[能把日志与指标关联起来](https://grafana.com/blog/2019/05/06/how-loki-correlates-metrics-and-logs--and-saves-you-money/)，从而帮用户省钱。

不到一年，Loki 在 GitHub 上已有近 6,500 颗星，如今正[快速逼近 GA](https://grafana.com/blog/2019/05/23/grafana-labs-at-kubecon-lokis-march-toward-ga/)。

Loki 与 Grafana [Explore](https://grafana.com/docs/features/explore/) 紧密集成，让你可以把指标和日志并排查看，从而获得更顺畅的调试流程。

设想你在针对应用中发生的某个特定错误来排查日志。通常你会用 Loki 的[过滤表达式](https://grafana.com/docs/loki/latest/logql#filter-expression)，把结果收窄到只有匹配该搜索表达式的日志行，例如：

`{filename="var/log/grafana/grafana.log"} Alert Rule Result Error`

但这样一来，你就丢失了错误发生前后那些日志的重要信息。在很多情况下，这些上下文对于理解错误发生的环境至关重要，尤其是在你[值班（on call）](https://grafana.com/blog/2019/05/29/grafana-labs-at-kubecon-foolproof-kubernetes-dashboards-for-sleep-deprived-on-calls/)的时候——因为那些被隐藏的日志行可能包含关于告警深层原因的更多信息。

有了 Grafana Explore 里新的日志行上下文功能，查看被过滤掉的日志行变得和点击新引入的 "Show Context" 按钮一样简单。当你在 Explore 中把鼠标悬停在某行日志上时，这个按钮就会出现。

点击它之后，会显示一个日志行上下文查看器，展示你正在排查的那行日志周围的日志。

下图示意上下文查询的构造方式：

![上下文查询沿用原查询的标签 selector，只把关键词过滤去掉，再围绕命中行的时间戳取前后相邻的日志。](/images/posts/grafana/242-new-in-grafana-v6-3-introducing-lokis-log-row-context-viewer/01-flow.svg)

> 💡 **译注**：「沿用同一组标签」是理解这个功能限制的关键。Loki 的日志按 stream（标签集）组织，上下文查询本质上不是「在全文里再搜一次」，而是「拿同样的标签去取时间上相邻的行」；一旦原查询的 selector 里带了 `host`、`instance` 这类标签，上下文就被锁在同一条 stream 里，看到的是同一台机器上的相邻日志。所以「想看更多主机的上下文」只能靠改 selector，而不是靠上下文查看器的某个开关。

注意，上下文功能只在带搜索词（过滤表达式）的查询所返回的日志结果上可用。同时请记住，用于取上下文的查询基于与原始查询相同的标签集。例如，如果你想查看来自更多主机的日志，需要把任何 host 标签从查询的 selector 部分移除。

我们希望这能改善使用 Grafana Explore 的人的调试流程，也欢迎关于这个新特性的任何反馈。

## 总结

- 这个功能的定位是「补回过滤掉的信息」，不是增强搜索能力；它只对带 filter expression 的结果生效。
- 上下文查询继承原查询的标签 selector，只去掉关键词匹配，所以结果的范围由 selector 决定，改 selector 才能改范围。
- 想跨主机看上下文，必须去掉 `host`/`instance` 一类标签；否则会误以为功能失效。
- 对 on-call 场景，排查告警时应优先看命中行前后，而不是继续加关键词收窄——根因常在相邻行里。
- 这是 Grafana v6.3 的界面侧改进，不改变 Loki 的存储或索引行为，因此没有升级成本，也没有数据格式兼容问题。
