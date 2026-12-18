# 如何让 PromQL 跑得飞快

> 原文标题：How to Get Blazin’ Fast PromQL
> 原文链接：https://grafana.com/blog/how-to-get-blazin-fast-promql/
> 发布日期：2019-09-20

---

## 核心要点

- Cortex 与 Prometheus 共用同一份 PromQL 引擎和 chunk 格式，只是用分布式组件和一致性哈希把它重新粘成水平可扩展的形态。
- 慢查询的根因不是并发高：一个 30 天的大查询只会打到单个 querier 的单个 goroutine 上，窗口越长越慢，加 querier 副本没用。
- 查询前端的做法是先把起止时间对齐到 step（保证缓存键稳定），再按天拆分并行执行，从而用上多核并提升命中率。
- 实测：某个公开 Prometheus 上的 7 天查询约 4s，加前端（空缓存、仅并行化）降到约 1s，命中结果缓存后约 100ms。
- 结果按用户入队、调度器随机选队列，实现一个很基础的用户间 QoS——刷 100 QPS 的用户会把自己饿死。
- 这套前端是通用的 PromQL 缓存库，可套在 Thanos、Prometheus 或任何实现 PromQL API 的后端前面。

## 导读

这篇文章回答一个很具体的问题：当所有指标都汇聚进一个多租户集群后，为什么「10 万条序列」的经验法则失效了，以及一个慢查询到底慢在哪。结论是瓶颈不在并发度而在单查询的串行度——30 天窗口落在单个 goroutine 上，加机器治不了。作者的解法是一条查询前端流水线：时间对齐、按天拆分、结果缓存、按用户排队调度。读完你能拿到这条流水线的每个环节及其动机，一组 4s → 1s → 100ms 的实测数字，以及 Cortex 下一步要做的按 series 二次分片。

---

一切都从 [Cortex](https://grafana.com/blog/2019/08/08/cncf-project-cortex-v0-1-released/?pg=how-to-get-blazin-fast-promql&plcmt=in-text) 开始——它是 [Prometheus](https://prometheus.io/docs/visualization/grafana/) 的水平可扩展集群版，三年前创建，现在是 CNCF Sandbox 项目。

Cortex 使用和 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-to-get-blazin-fast-promql&plcmt=in-text) 相同的 PromQL 引擎、相同的 chunk 格式——字面上就是同一份代码库。"我们真正做的事情，是用另一种方式把它们粘在一起，用一堆分布式系统算法和一致性哈希让它变得[水平可扩展](https://grafana.com/blog/2019/05/21/grafana-labs-at-kubecon-the-latest-on-cortex/?pg=how-to-get-blazin-fast-promql&plcmt=in-text)，"Grafana Labs 产品副总裁 [Tom Wilkie](https://grafana.com/author/tom/?pg=how-to-get-blazin-fast-promql&plcmt=in-text) 在[最近的一次演讲](https://youtu.be/eyBbImSDOrI)中解释道。"它要解决的问题和 Thanos 非常相似，但我们的解法完全不同。"

"对于[你所有的 Prometheus 服务器]，Cortex 给你一个全局视图，"Wilkie 说。Cortex 保证你的图表里没有空洞，同时提供多租户的长期存储。

在 Prometheus 的世界里，一条经验法则是单次查询的 cardinality 不能太大。在单个 Prometheus 服务器、单次查询里，即使做大范围聚合，涉及的不同时间序列也不应超过约 10 万条。

Cortex 允许把多个 Prometheus 服务器上的所有指标都送进一个 Cortex 集群，这就让「10 万条时间序列」这条规则一下子难守得多。"在 Grafana Labs，我们在全世界大约有 15 个 [Kubernetes](https://kubernetes.io/) 集群，所以至少也有 15 个 Prometheus 服务器，"Wilkie 说。在这个规模下，"很容易写出一次就触及 100 万条序列、几百 GB 数据的查询——而你还指望它快速返回。"

在演讲中，Wilkie 展示了 Grafana Labs 团队如何解决这个问题，以及现在如何帮助执行极快的 PromQL 查询。

## 引入 Cortex Querier

Cortex 使用与 Prometheus 相同的 PromQL 引擎，它从 "querier" 起步。这是一个无状态的查询微服务，意味着"你想跑多少个就跑多少个"，Wilkie 说。

**Cortex：一年前**

大约一年前，团队在开发 Cortex 时，用户的使用模式很直接：有人发现查询变慢，直觉就是多跑一些查询。但多跑其实没有帮助。

"查询慢的时候，很少会看到高并发的查询负载。大多数人只是打开一个仪表盘，如果你是真正的猛人，它的图每五秒刷新一次，你看到的也就四五个面板，"Wilkie 说。"那个仪表盘大概只有 1 QPS。这不叫高查询负载。我不需要多个并行 querier 来让它变快。加更多查询不会让它变快。"

还要面对更大的查询。"当你发出一个回看 30 天数据的大查询时，它只会打到单个 querier 上。更糟的是，它实际上只会落到 querier 里的单个 goroutine 上。这个 goroutine 就坐在那里，把数据全加载进来，然后把结果发给你，"Wilkie 说。"于是就变成：查询窗口越长，越慢。"

团队考虑的另一层因素是，用户会被所跑硬件的速度限制住。"芯片在变慢，不是变快，"Wilkie 指出。"它们的核变多了，所以我们可以并行跑更多东西，但这没有帮助，因为我的并发负载并不高。我的并发负载很低，但人们在给我发 30 天甚至更长时间的更大查询。"

**Cortex：缓存**

Grafana Labs 团队做的第一件事是加缓存，具体是 memcache。它由 Grafana Labs 的 Prometheus maintainer [Goutham Veeramachneni](https://grafana.com/blog/2019/09/13/meet-the-grafana-labs-team-goutham-veeramachaneni/?pg=how-to-get-blazin-fast-promql&plcmt=in-text) 实现，目标是既让索引缓存尽可能有效，又不要过度缓存、偶尔返回过期结果。"那真的很难，"Wilkie 说。

幸运的是 chunk 缓存是不可变的。"一旦写下去，我们就可以永远缓存它们，它们永远不会变，"Wilkie 说。"更好的是，它们实际上是内容寻址的（content addressed），所以如果有完全相同的 chunk，它们会自己去重。"

但这一切并没有真正解决问题，Wilkie 说。于是团队着手构建一个查询前端，灵感来自 Comcast 写的一段代码 [Trickster](https://labs.comcast.com/announcing-trickster-an-open-source-dashboard-accelerator-for-prometheus)。

"我们决定自己写一个，因为我们想在一些细节上做得不太一样，"Wilkie 解释。"我们最初其实考虑过直接把 [Trickster](https://github.com/Comcast/trickster) 嵌进 Cortex。我发现 Trickster 最大的问题之一——这不是贬低——是它相当难嵌入，而他们现在正试图解决这点。"

**Cortex：更多缓存**

"我们不喜欢进程内缓存，因为我们喜欢非常频繁地升级软件。我们也不喜欢磁盘上的持久缓存，因为磁盘很慢，SSD 也一样，"Wilkie 说。"我们对 memcache 上瘾，因为它快，而且和我们的进程分离。我们的 memcache 能撑几天、几周、几个月才需要升级一次。所以我们到处都加了缓存。"

## 缓存如何影响 Cortex

下面深入看 Cortex 的查询前端如何与缓存配合。

![查询前端把一条 PromQL 拆成按天的子查询：起止时间先对齐到 step 让缓存键稳定，命中结果缓存就直接返回，未命中才按用户入队、交给多个 querier 并行执行。](/images/posts/grafana/263-how-to-get-blazin-fast-promql/01-flow.svg)

上面我们查的是一个 shipping job，以及发往该 job 的请求速率。

发生的第一件事是 step 对齐。Grafana Labs 现在默认把起止时间对齐到 step 上。"我们这么做的原因是：如果你要求 querier 按 15 秒对齐，实际发生的是 Prometheus 从此刻往回退 15 秒、执行一次 instant query，再往回退 15 秒、再执行一次 instant query，如此反复，"Wilkie 说。"如果你在四五秒之后再发同一个查询，它往回退 15 秒，你能看到两者并不对齐。于是你会得到一个微妙而略有差异的结果。"

对齐很重要，因为它提升了结果的可缓存性。"没有这一点，我们根本无法以任何精度缓存结果，"Wilkie 说。"这也是为什么在 Grafana 早期版本里，如果你猛点刷新，曲线会跳来跳去。"

查询前端的下一步是按天拆分查询。"关键是这些查询现在独立执行，所以它们跑在多个核或多个不同的 Go routine 上，"Wilkie 说。"现在我们就能随多核处理器扩展了。所以如果你要一个 30 天的查询，我就去发出 30 个一天的查询，并行执行它们。"

接着用户可以更仔细地看结果缓存。"你会发现这一天你之前问过，于是不必再向 Prometheus 请求。缓存里没见过的某一天，可能是被淘汰了，或者缓存把它忘了。单独一天还可能被拆成多个子查询，"Wilkie 说。

"这里必须非常小心。你得考虑闭区间和开区间边界，"Wilkie 补充道。"Cortex 是多租户系统，所以我们实际上是跑一个很大的集群，一个集群上有几百个用户，或者数据被分区隔离。"

为此，"我们非常想避免的一件事，就是某个用户带着一个巨大的查询过来，把其他所有用户都搞死。所以这些结果实际上会进队列，"Wilkie 说。"然后有个调度器，非常简单，它随机挑一个队列，至少我们在用户之间有了一个很基础的服务质量。如果某个用户过来猛点刷新、在查询上打出 100 QPS，所有人会均匀地一起变慢，而这个打 100 QPS 的用户会把自己饿死。"

但要注意，上面提到的功能没有一个是 Cortex 特有的。"这只是一个 PromQL 缓存库：前端实现 PromQL API，后端和实现 PromQL API 的东西对话。所以我们可以让这套东西[对一切都生效](https://github.com/cortexproject/cortex/pull/1441)，"Wilkie 指出。"我们可以让它支持 Thanos，支持 Prometheus，支持任何实现了 PromQL API 的东西。这也是我喜欢 Prometheus 项目的原因之一：越来越多的东西实现了我们的 API 和查询语言，太酷了。"

> 💡 **译注**：为什么"对齐到 step"这么关键？Prometheus 的 instant query 是相对 `now` 求值的——`now` 每变一次，15 秒一个采样点就要整体平移一次，于是同一条 PromQL 在不同时刻会算出略微不同的采样时刻、得到不同的点。对缓存来说这是致命的：缓存键（查询区间、step、表达式）看起来一样，实际语义却每次都在漂。把起止时间钳到 step 的整数倍，等于把"相对 now"变成"绝对时间轴"，缓存才能复用，同一张图刷新时曲线也不会抖动。

## 效果

那么这套东西效果如何？

- 对一个公开可用的 Prometheus 服务器跑一个较小的 7 天查询，最多大约要 4s。
- 在它前面放上 Cortex 查询前端、缓存为空（因此只是把查询并行化），降到约 1s。
- 再跑一次让查询命中缓存结果，可以降到约 100ms。

想自己试，可以看 Wilkie 录的[这个 demo](https://youtu.be/eyBbImSDOrI?t=788)，了解这些组件如何组合起来大幅改善你的 PromQL 查询：

## Cortex 的下一步

基于 Cortex 最初的[设计文档](https://docs.google.com/document/d/1Phv74bMp7MjNhlmIoxDp2kSqykOzT4YmJvng4EeBk0M/edit)，以下是项目未来的一些大想法。

"按时间并行化查询非常酷，也让它更快了，但我真正想做的是同时按 series 并行化，"Wilkie 解释。"你可以把其中一个维度想成时间，另一个维度是序列。我想把每一天再切成 100 个不同的 shard，每个 shard 只处理 1/100 的序列。"

Cortex 团队的另一位 Grafana Labs 开发者 [Ganesh Vernekar](https://grafana.com/author/ganesh/?pg=how-to-get-blazin-fast-promql&plcmt=in-text) 还让 Cortex 能够自动识别表达式里的子查询，并自动替换为相关的 reporting rules。这个特性还没合并，但很快会来。

另外，Wilkie 说，"随着我们开发 Cortex 并把它弄坏，有时候我们不得不回头问我们的 Prometheus 开发者，为什么我们把 Cortex 弄坏了。所以如果这个库能处理 HA 对之间的空洞（gaps）会非常有用。"

最后，团队想知道：你想看到什么？这有用吗？好部署吗？它让你的东西更快了吗？它可靠吗？你发现 bug 了吗？去 [GitHub 上了解 Cortex 项目](https://github.com/cortexproject/cortex)的更多信息。

## 总结

- 慢的根因是"单查询串行"而非"并发过高"：30 天窗口落在单个 goroutine 上，横向加 querier 副本只会浪费资源，必须先把查询拆开。
- 拆分的前提是时间对齐，否则缓存键不稳定，命中率上不去，刷新还会抖线——这是很多"加了缓存却没效果"的隐藏原因。
- 按天拆分既换来了多核并行，也换来了可缓存性：已过去的整天几乎不变，天然适合缓存；跨天边界要小心闭/开区间。
- 多租户场景必须有隔离机制，这里的实现很朴素（按用户队列 + 随机调度），目的是防止单个大查询饿死其他租户，而不是追求公平。
- 这套逻辑与 Cortex 解耦，任何实现 PromQL API 的后端都能套用；下一步的按 series 分片才是把单查询延迟继续压下去的关键。

