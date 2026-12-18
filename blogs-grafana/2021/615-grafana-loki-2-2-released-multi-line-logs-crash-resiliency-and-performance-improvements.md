# Grafana Loki 2.2 发布：多行日志、崩溃恢复能力与性能提升

> 原文标题：Grafana Loki 2.2 released: Multi-line logs, crash resiliency, and performance improvements
> 原文链接：https://grafana.com/blog/grafana-loki-2-2-released-multi-line-logs-crash-resiliency-and-performance-improvements/
> 发布日期：2021-03-12

---

## 核心要点

- Loki 2.2 补上了**呼声最高的一个功能：多行日志**——严格说这是 Promtail 侧的能力，现在可以把多行合并成单条日志条目再推送。
- ingester 引入了 **write ahead log（WAL）**，Loki 进程意外崩溃不再必然丢日志；Grafana Labs 内部所有集群已经启用 WAL 跑了数月。
- 查询侧优化（JSON 解析、label hints 等）在官方集群上**省下约 30 个 CPU 核**；写入侧优化把 **distributor 内存消耗降低 8 倍**。
- 2.1 到 2.2 之间合入**超过 200 个 PR**，全部整理在 Changelog 里，升级前必须先读 Upgrade guide。
- 其它值得一提的改动：Promtail 的 JSON 解析器可以选特定元素并访问数组内元素、Docker driver 在 Loki 不可用时不再阻塞退出、新增 Google Pub/Sub 目标、支持 Windows 事件日志。

## 导读

这篇是 Loki 2.2 的发布说明，回答的是「这一个版本到底值不值得升级」以及「值在哪」。三条主线很清楚：补上被要求最多的多行日志能力、用 WAL 把「进程崩溃等于丢日志」这个隐患堵上、以及一批把 CPU 和内存实际省下来的性能优化。读完你会知道多行日志其实发生在 Promtail 而不是服务端、WAL 为什么能在崩溃后救回日志、以及升级前该先看哪两个文档。

---

我猜大家早就对 Loki 2.1 这份年末/节日礼物感到厌倦了，所以今天我带来一个真正令人兴奋的消息：**Loki 2.2 发布了！！！**

刚接触 Loki？想复习一下？可以看看我们的[Grafana Loki 日志入门](https://grafana.com/go/webinar/getting-started-with-logging-and-grafana-loki/)，它能很好地概述 2021 年 Loki 能做什么。

## 新特性

这个版本带来了大量新特性，但特别值得庆祝的是：**Loki 被要求最多的那个功能终于加上了！**

严格来说这是 [Promtail](https://grafana.com/docs/loki/latest/clients/promtail/) 侧的功能，但没错，现在可以把单行合并成多行了。感谢 [Karsten](https://github.com/jeschkies) 让它成为现实。

> 💡 **译注**：为什么多行日志拖了这么久，而且实现落在 Promtail 而不是 Loki 服务端？因为 Loki 的存储与索引模型是「按标签索引日志流，正文整体压缩存放」，服务端看到的永远是已经切好的一条条 entry，它没有、也不该有「这两行属于同一个异常堆栈」的语义。而「哪些行属于同一条日志」只能由采集端判断——它知道这是 Java 堆栈的续行、还是 Python traceback 的续行。这也解释了为什么 Promtail 的 `multiline` 配置本质上是给每条 entry 一个时间戳与读取位置的判定规则：一旦判断错了，服务端没有任何补救余地，切坏的行会永久留在 chunk 里。

Loki 在 2.2 里还达成了一个重要里程碑：

Owen 的工作非常出色，把 write ahead log 带进了 Loki 的 ingester！这意味着 Loki 进程的突然崩溃不应该再导致任何日志丢失。我们已经在我们所有集群上启用 WAL 跑了好几个月。我们对 Loki 的使用和折腾也挖出了几个有意思的 bug：

我们一直以复制（replication）方式运行集群，但有了 WAL 进一步保护所有人的日志，感觉还是很棒。

## 性能改进与修复

2.2 还包含一份相当亮眼的性能改进与修复清单。我们已经在新的 2.0 特性上运行集群四个月以上，从中找到了不少让系统更快、更高效的办法。

举例来说：

围绕 JSON 解析、label hints 以及其它查询路径的优化，让我们的查询**省下了大约 30 个 CPU 核**！不是每个人都会看到这么大的提升，但我很确定每个人都会看到一些。

[Cyril Tovena](https://grafana.com/author/cyril/) 还把他那套神乎其技的 pprof 功夫用在了 Loki 的写入路径上，找出了许多改进点，例如把 **distributor 的内存消耗降低了 8 倍**。

![WAL 在写入路径上的位置：promtail 推送到 distributor，分发到 ingester 后先落 WAL、再进内存 chunk，最后刷成 chunk 写进对象存储。崩溃重启时 ingester 从 WAL 重放，未刷盘的日志因此不会丢。](/images/posts/grafana/615-grafana-loki-2-2-released-multi-line-logs-crash-resiliency-and-performance-improvements/01-write-path-wal.svg)

## 还有更多

2.1 到 2.2 之间合入了 200 多个 PR，它们都被仔细分类整理在 [Changelog](https://github.com/grafana/loki/blob/v2.2.0/CHANGELOG.md#220-20210310) 里。我建议每个人都去看一眼，更重要的是，永远先读一遍 [Upgrade guide](https://grafana.com/docs/loki/latest/upgrading/)，确保升级过程顺利。

不过我个人总喜欢列几个最喜欢的改动，前几个来自 Loki 团队最新的成员 [Danny Kopping](https://github.com/dannykopping) 和 [Kaviraj Kanagaraj](https://github.com/kavirajk)！

感谢 Danny 的 [3280](https://github.com/grafana/loki/pull/3280)，它扩展了 JSON 解析器，使其既能选择特定的 JSON 元素，也能访问数组内部的元素。另外 Danny 为 Loki 提交的第一个 PR [3126](https://github.com/grafana/loki/pull/3126)，虽然不如 3280 那么亮眼，却是我最喜欢的一个，因为正是这个 PR 启动了让 Danny 最终加入 Loki 团队的一系列事件。恭喜 Danny！

Kavi 着手解决了 Docker driver 用户最大的痛点之一：[2898](https://github.com/grafana/loki/pull/2898) 修复了 Loki 无法接收日志时 Docker driver 退出阻塞的问题。不过对我来说更激动的是 [3083](https://github.com/grafana/loki/pull/3083)，它新增了一个可以监听 Google Pub/Sub topic 的 Promtail target，让我们能够为 Google Cloud 日志建立日志同步并摄入 Loki。

最后但同样重要：Cyril 大方地拿出了一部分他通常用来在 Windows 里打游戏的时间，在 PR [3246](https://github.com/grafana/loki/pull/3246) 里给 Promtail 加上了 Windows 事件日志支持。你牺牲的游戏时间，我们真心感谢。

希望 2.2 里这些显著的性能提升与新特性对得起这段等待。我们对 2021 年接下来的东西无比期待！

*上手 Loki 最简单的方式是 Grafana Cloud，我们[最近新增了包含 50GB 日志的免费套餐，并升级了付费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/)。如果你还没在用 Grafana Cloud，[今天就免费注册](https://grafana.com/auth/sign-up/create-user)，看看哪个套餐适合你的场景。*

---

## 总结

- **多行日志是采集端能力，不是存储端能力。** 合并发生在 Promtail 推送到 Loki 之前，所以它只影响新写入的数据；已经切坏的历史日志不会因此被修复。
- **WAL 保护的是「未刷盘」的那段窗口。** ingester 先写 WAL 再进内存 chunk，崩溃重启后重放；但它不能替代复制——作者仍然强调集群一直开着 replication，两者是叠加而非互斥的防护。
- **性能数字要看语境。** 「省下 30 核」是 Grafana Labs 自己集群上查询路径优化的总量，「distributor 内存降 8 倍」是写入路径的单项收益；官方明确说了不是所有人都能看到同样幅度。
- **升级前先读 Upgrade guide。** 200 多个 PR 里包含行为变更，Changelog 适合逐条过一遍，Upgrade guide 才是决定升级能否顺利的那份文档。
- **生态补齐比单点功能更重要。** Google Pub/Sub target、Windows 事件日志、Docker driver 修复，这三件把 Loki 的采集面从「Linux 上的文件」扩展到了云服务与 Windows 主机。
- 一句话：2.2 是 Loki 补短板的一个版本——补上了要求最多的功能，也堵上了最让人不安的丢日志窗口。
