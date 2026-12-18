# 如何用 Grafana Loki 对高基数数据告警

> 原文标题：How to alert on high cardinality data with Grafana Loki
> 原文链接：https://grafana.com/blog/how-to-alert-on-high-cardinality-data-with-grafana-loki/
> 发布日期：2021-05-29
> 原文作者：Amnon，ScyllaDB 软件工程师

---

## 核心要点

- 100 节点 × 128 核的 Scylla 集群，每条按 shard 计的指标会膨胀成 12,800 条时间序列；若要监控每张表、每个 key，轻易越过百万级，Prometheus 直接装不下。
- Loki 2.0 的告警能力把这类「每个 key 一个值」的高基数问题绕开了：告警规则由日志行驱动，用 `keyspace` / `table` / `key` 这些字段做匹配，而不是给每个 key 建一条序列。
- 落地链路是 rsyslog（须用 `RSYSLOG_SyslogProtocol23Format`）→ Promtail → Loki，Loki 同时充当三个角色：给 Alertmanager 发告警、给 Prometheus 供指标、给 Grafana Explore 当日志源。
- 推荐组合不是二选一：给罕见的高基数事件补一条低基数计数器指标用于定位时间点，再跳去 Loki 看细节——一个指标覆盖所有节点和 shard，对 Prometheus 的负载可以忽略。
- 边界要清楚：Prometheus 擅长存储与查询跨年的时间序列但有基数上限，Loki 放开基数上限但时间范围查询能力有限。

## 导读

这篇文章回答的是「当指标的数量级已经超出 Prometheus 的承受范围时，Monitoring Stack 该怎么补」。作者是 ScyllaDB 的工程师，Scylla 的 shard-per-core 架构让指标天然按核膨胀，所以这个问题在他们那里非常具体：某张表出现一个巨大的 cell，你想知道是哪个 keyspace、哪张表、哪个 key——而这三样东西的高基数值恰好是 Prometheus 最不擅长存的。

结论是分而治之：高基数细节留在日志里，用 Loki 2.0 的告警规则直接对日志行求值；Prometheus 只保留一条「发生过几次」的低基数计数器，负责告诉你什么时候去查。读完你会拿到完整的落地路径（rsyslog 格式怎么选、Promtail 摆在哪、三个消费端各自负责什么），以及什么情况下该用哪一端。

---

## 引言

很多上报内部指标的产品，都卡在「报得太少」和「报得太多」之间的缝隙里。这是一场永不停歇的双人舞：既要让信息足够定位问题，又不能把指标采集服务器压垮。

可要是「太多」还不够用，你该怎么办？

这篇文章我用自己最熟悉的例子——Scylla Monitoring Stack，它用 Prometheus 做指标采集。但同样的思路适用于任何现在建在 Prometheus 之上、并开始考虑 Loki 的系统。

本文会覆盖以下内容：

- 基数问题本身，以及它在 Scylla 上为什么更难
- 用上 Loki 2.0 之后我们如何绕过了它
- 把日志和指标组合起来

数据库语境下的基数，尤其是指标采集语境下的基数，指的就是不同取值的个数——说得直白一点，就是一共有多少条不同的指标？

需要强调：对 Prometheus 这类指标采集服务器来说，标签实际上是指标定义的一部分。所以同一个指标名、配两组不同的标签值，就是两条指标。

高基数有什么问题？（这个词只是「我们的指标很多」的体面说法。）

指标采集服务器针对时间序列的存储做了高度优化。举例来说，如果一条时间序列反复上报同一个值，它几乎不占磁盘空间。

所以，一条有上百万个取值的时间序列，比一百万条各自只有一个取值的时间序列，便宜好几个数量级。

## Scylla 与基数问题

Scylla 是一个采用 shard-per-core 架构的分布式数据库。每颗 CPU 核都作为独立的执行单元被使用和监控。

如果你有一个 100 节点、每节点 128 核的集群，那么 Scylla 内部定义的每一条指标，都会变成 12,800 条指标打到你的 Prometheus 服务器上。

对全局指标来说这样没问题。但 Scylla 是个数据库，如果我们想监控所有表呢？想要一条带相关 key 的 Prometheus 告警呢？

那很容易就跨过百万指标这条线，在 Prometheus 上根本跑不通。

后文我会一直用 large-cell 这个例子。为了最佳性能，出现单个巨大的 cell（在数百万个之中）属于数据建模问题，我们希望把这件事告知用户。

只用 Prometheus 和 Grafana，我们能做到最好的是：加一条「发现了这样的 cell」的指标，在这个计数器增长时产生告警，然后让用户自己去翻找。

## Loki 2.0

去年十月发布的 Loki 2.0 给出了这个问题的另一条解法。[Grafana Loki](https://grafana.com/oss/loki?pg=how-to-alert-on-high-cardinality-data-with-grafana-loki&plcmt=in-text) 是一个受 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-to-alert-on-high-cardinality-data-with-grafana-loki&plcmt=in-text) 启发的日志聚合系统。它最初可以被当作 Prometheus 的指标生成器来用。这本身就不错——能基于日志消息造出临时指标，这一点你应该熟悉。

2.0 版本的众多新特性之中，有一项是[能够生成告警](https://grafana.com/blog/2020/10/28/loki-2.0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki/?pg=how-to-alert-on-high-cardinality-data-with-grafana-loki&plcmt=in-text#generate-alerts-from-any-query)。

这意义很大。在特定条件下，它等价于无限基数。

还记得 large-cell 告警吗？Scylla 可以往日志里打一条警告，那行日志会带上 keyspace、表名和 key，而所有这些信息都会出现在用户 dashboard 里。

对比一下：只靠 Prometheus 达到同样效果，你得为每个 key 建一条指标、把它存成标签，当然，这是无界的。

在深入 Scylla 上的技术细节之前，注意 Loki 文档中关于基数的[最佳实践](https://grafana.com/docs/loki/latest/best-practices/?pg=how-to-alert-on-high-cardinality-data-with-grafana-loki&plcmt=in-text)。

总体上，基数要压低；Loki 会在查询时为你即时生成标签！用 Loki 时你使用它类似 Prometheus PromQL 的查询语言。找特定日志行时你会用标签，但与其事先把它们建出来，不如只保留少量标签做粗筛，让 Loki 快速扫描所有匹配项。

## Loki 与 Scylla 的集成

我在这篇[博客](https://www.scylladb.com/2020/11/11/using-grafana-loki-2-0-as-an-alert-source/)里已经讲过 Scylla 与 Loki 的集成。

整体上：

- 日志由 rsyslog 生成并发送。要注意 rsyslog 有几种协议，你应该选 `RSYSLOG_SyslogProtocol23Format` 格式。
- 日志发给 Promtail，它和 Loki 一起运行，把日志行喂给 Loki。
- Loki 身兼三个数据源：
  - 它把告警发给 alertmanager。
  - 它生成供 Prometheus 使用的指标。
  - 它本身是 Grafana 数据源，配合 Grafana Explore 使用。
- Loki 的告警会作为 alert table 的一部分显示在 Grafana dashboard 里。

![Loki 在 Scylla 监控栈里的三重角色：同一批日志行，一路被 Loki 的告警规则求值送进 Alertmanager，一路被聚合成低基数指标供 Prometheus 抓取，还有一路留给 Grafana Explore 按需查原始日志。](/images/posts/grafana/668-how-to-alert-on-high-cardinality-data-with-grafana-loki/01-loki-three-roles.svg)

> 💡 **译注**：这里的关键是「一条日志，三种消费方式」——它不是重复建设，而是在不增加索引基数的前提下把同一份数据卖给三类用途。Loki 只给少量标签建索引，`keyspace` / `table` / `key` 这些高基数字段始终躺在日志正文里等查询时被解析，所以无论集群里有多少张表、多少个 key，索引体积都不变；代价是查询要对候选日志行做扫描，因此它适合「出问题了，去查细节」，而不适合「长期、任意时间点地聚合」。

*（原文此处配有一张告警截图）这就是告警长什么样。可以看到用户能在描述里找到所有相关信息。*

## 结合日志与指标

如我所说，Loki 既能生成告警（送到 Alertmanager），也能生成指标（被 Prometheus 读取）。两者并不互相替代：Loki 擅长解析大量数据，Prometheus 擅长存储指标。

但你必须记住基数问题。

回到 large-cell 这个例子，我们会加一条指标，在每次识别到这样的日志行时加一。注意我们为所有节点及其 shard 只用了这一条指标，几乎不带任何具体信息。把这样一条指标加进 Prometheus，带来的负载可以忽略不计。现在你可以先看一个大时间范围，找出这类情况发生在什么时候，然后切到 Loki 去看细节。

小结：当你监控的是非常具体（高基数）、又很罕见的事件时，给它配一条低基数的指标，用来帮你定位事件发生的那个时间点。

## 本文小结

我们聊了很多关于基数的话题，也看了两个产品：一边是 Prometheus，这个指标采集服务器擅长存储和查询跨多年的时间序列，但有基数上限。另一边是 Loki（v2.0 及以上），它支撑高基数用例，代价是时间范围查询能力有限。

把这些工具组合起来——让 Loki 同时生成指标和告警——是一种很强的能力，任何使用 Prometheus + Grafana 监控栈的人都应该把它放进工具箱。

*想进一步了解 Loki 2.0 及后续版本？别错过 6 月 17 日的 GrafanaCONline 场次「**[Get more and spend less with Grafana Loki for logs](https://grafana.com/go/grafanaconline/2021/loki/?pg=how-to-alert-on-high-cardinality-data-with-grafana-loki&plcmt=in-text)**」，[现在免费注册](https://grafana.com/about/events/grafanacon/2021/?pg=how-to-alert-on-high-cardinality-data-with-grafana-loki&plcmt=in-text)！*

---

## 总结

- **基数问题的本质是指标条数，不是数据量**：一条百万取值的时间序列比一百万条单值序列便宜好几个数量级，所以「把 key 塞进标签」这个直觉在 Prometheus 上必然撞墙。
- **Scylla 让每条指标天然乘以核数**：shard-per-core 架构下，100 × 128 的集群里任何按 shard 计的指标都是 12,800 条序列起步，按表、按 key 再切一层就顶到 Prometheus 的上限。
- **Loki 2.0 的告警是「绕过」而不是「解决」基数**：它不对每个 key 建索引，而是把高基数细节留在日志正文里，用规则对日志行求值；换来的是查询需要扫描、时间范围能力有限。
- **正确姿势是两条腿走路**：低基数计数器负责「什么时候发生过」，Loki 负责「具体是哪个 keyspace / table / key」；只保留其中一条，都会在排障时缺一半信息。
- 一句话：能进标签的进 Prometheus，进不去的留在日志里，然后用 Loki 的告警把两者接起来。
