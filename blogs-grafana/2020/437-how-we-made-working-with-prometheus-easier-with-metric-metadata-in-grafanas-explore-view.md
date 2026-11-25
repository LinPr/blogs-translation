# 我们如何借助 Grafana Explore 视图里的指标元数据，让 Prometheus 更好用

> 原文标题：How we made working with Prometheus easier with metric metadata in Grafana’s Explore view
> 原文链接：https://grafana.com/blog/how-we-made-working-with-prometheus-easier-with-metric-metadata-in-grafanas-explore-view/
> 发布日期：2020-06-16

---

## 核心要点

- Prometheus v2.15+ 与 Grafana v6.6+ 组合下，Explore 的自动补全面板会直接显示指标元数据：**Type**、**Help**、**Unit**。
- Cortex v1.1+ 同样支持这套能力，前提是配合当时新发布的 Grafana Agent 使用。
- 元数据来自 Prometheus client libraries 早就支持的 `HELP`、`TYPE`、`UNIT`，此前只是没被展示出来。
- 逐个 scrape target 查询元数据的 Metadata API 一直存在，但它按目标返回、冗余且难定位；而用户关心的是「元数据是什么」，不是「哪个 target 暴露了它」。
- 直接收益是不再需要翻代码：套不套 `rate()` 看 Type，指标含义看 Help，单位不用再靠 `_seconds` 后缀猜。

## 导读

这篇回答的是一个很具体的工作流痛点：在 Explore 里输入指标名时，怎么不离开页面就知道它是 Counter 还是 Gauge、单位是什么、写的什么意思。答案是把 Prometheus 一直采集却一直没露面的元数据（HELP / TYPE / UNIT）搬进 Grafana 的自动补全面板，版本要求是 Prometheus v2.15+ 加 Grafana v6.6+。文章也解释了为什么现成的 scrape target metadata API 不够用——它按抓取目标组织，同一个指标被多个 target 抓取时你会拿到多份重复信息。读完你能判断自己的环境是否满足版本，以及为什么这个改动省下的其实是「切到 IDE 翻代码」的那几分钟。

---

在 Grafana Labs，我们都是 [Prometheus](https://grafana.com/oss/prometheus/) 与 Grafana 组合的忠实粉丝。某种程度上，我们在博客里[反](https://grafana.com/blog/2020/04/14/how-histograms-changed-the-game-for-monitoring-time-series-with-prometheus/)[复](https://grafana.com/blog/2020/03/04/pro-tip-how-to-monitor-client-certificate-expirations-with-prometheus/)[写](https://grafana.com/blog/2020/04/29/how-cortex-uses-the-prometheus-write-ahead-log-wal-to-prevent-data-loss/)[它](https://grafana.com/blog/2019/10/09/how-to-do-effective-infrastructure-monitoring-for-linux-with-grafana/)。

我们坚信简单至上，也认为理解自己服务的指标不该需要额外功夫。然而我们都遇到过那种局面：很难完整把握一个服务的指标到底有哪些、各自是干什么的。虽然[命名规范](https://prometheus.io/docs/practices/naming/#metric-names)是存在的，但有时没人遵守、也没人强制。

让我来告诉大家这个好消息：我们让 Prometheus 更好用了。从 Prometheus v2.15+ 和 Grafana v6.6+ 开始，你可以在 Grafana 的 Explore 视图里直接看到指标元数据。另外，[Cortex v1.1+](https://grafana.com/blog/2020/05/21/cortex-v1.1-released-with-improved-reliability-and-performance/) 也支持，前提是配合我们当时新发布的 [Grafana Agent](https://grafana.com/blog/2020/03/18/introducing-grafana-cloud-agent-a-remote_write-focused-prometheus-agent-that-can-save-40-on-memory-usage/) 一起用。

不止一次，我见过增长趋势极其单调、几乎可以冒充 [Counter](https://prometheus.io/docs/concepts/metric_types/#counter) 的 [Gauge](https://prometheus.io/docs/concepts/metric_types/#gauge)，也问过自己「这些指标名为什么这么像？它们有什么区别？」每次我都得去看指标定义，通常是在代码里，才能回答这些问题。以我这糟糕的注意力持续时间，这种方式对工作流的打断实在太大了。这个特性就是为解掉这些日常痛点而做的。

当你在输入框里敲指标名时，AutoComplete 面板现在会显示指标元数据，包括：

- **Type**。不用再猜这个函数该不该套 `rate()`。
- **Help**。不用再猜这个指标到底做什么。
- **Unit**。不用再靠 `_seconds` 这种后缀来判断。

元数据在整条链路上的位置大致如下：

{{< figure src="/images/posts/grafana/437-how-we-made-working-with-prometheus-easier-with-metric-metadata-in-grafanas-explore-view/01-metadata-path.svg" caption="元数据的来源与消费路径：client library 埋点即声明 HELP/TYPE/UNIT，Prometheus v2.15+ 随抓取收下，Grafana v6.6+ 在 Explore 补全中按指标名展示。" >}}

值得说明的是，从 Prometheus 获取元数据的能力一直都有，走的是 [Scrape Targets Metadata API endpoint](https://prometheus.io/docs/prometheus/latest/querying/api/#querying-target-metadata)；但它通常返回比你需要的多得多的内容——因为它是按抓取目标组织的，信息反而更难找。事实是，多数情况下用户并不关心是哪个抓取目标暴露了元数据，他们关心的是元数据本身是什么。抓取目标的信息本来也会以 label 的形式暴露出来。

Prometheus 的 client libraries 支持写入元数据（`HELP`、`TYPE` 和 `UNIT`）已经有一段时间了，能把它派上用场，我们非常兴奋。

> 💡 **译注**：为什么按 target 查元数据反而更难用？同一个指标往往被十几个 target 抓取（每台机器一个 exporter），`/api/v1/targets/metadata` 会为每个 target 各返回一份内容几乎相同的记录，于是「CPU 使用率这个指标的单位是什么」被放大成「在 200 条记录里挑一条看」。Explore 的补全改成按**指标名**聚合，是因为 Type/Help/Unit 天然是「每个指标一份」的属性，跟 target 无关——谁说 `node_cpu_seconds_total` 的单位会因机器不同而不同？但这也埋了个前提：如果同一个指标名在不同 target 上的 HELP 文本不一致（自制 exporter 常见），补全里只会显示其中一个，排查时不要把它当成权威定义。

去试试，然后告诉我们你的想法！欢迎到 [Slack](https://cloud-native.slack.com/) 上的 #cortex 频道参与讨论。

## 想进一步了解 Prometheus？

可以看看最近 GrafanaCONline 场次的点播回放：[Prometheus: What the Future Holds](/go/grafanaconline/prometheus-what-the-future-holds/?isource=blog)，主讲人是 Prometheus maintainer Goutham Veeramachaneni。

---

## 总结

- **元数据一直都在，缺的是展示**：`HELP` / `TYPE` / `UNIT` 随抓取一并进入 Prometheus，这次改动只是把数据接到 UI 上，因此几乎没有额外开销。
- **版本是硬门槛**：Prometheus 需 v2.15+、Grafana 需 v6.6+；用 Cortex 的要 v1.1+ 并且经过 Grafana Agent，走其它 remote_write 路径不一定能拿到。
- **Help 文本的质量取决于埋点的人**：元数据只能反映 client library 里写了什么，写得不清楚或前后不一致，补全里也就看不明白。
- **别拿它当指标字典的替代品**：跨 target 冲突、指标名复用都会造成误导，真正需要解释语义时还是要回到代码或指标体系文档。
- 一句话：这个特性的价值不在「多了三个字段」，而在把「切窗口翻代码」这一步从日常排障里删掉了。
