# 视频：提升 Grafana Loki 查询性能的 5 个技巧

> 原文标题：Watch: 5 tips for improving Grafana Loki query performance
> 原文链接：https://grafana.com/blog/watch-5-tips-for-improving-grafana-loki-query-performance/
> 发布日期：2023-01-11

---

## 核心要点

- Loki 不为日志内容建全文索引，只索引每条日志流的标签集合，因此查询优化的核心是**尽可能早、尽可能狠地削减要扫描的数据量**。
- 五个技巧按收益排序：标签/日志流选择器 → 行过滤器 → 时间范围 → Parser → Recording rule。
- 行过滤器走的是分布式 `grep`，比正则快得多；能用子串匹配就不要用正则，过滤器之间可以串联、顺序执行。
- Parser 有四种类型，按性能从快到慢依次为 pattern、logfmt、JSON、regex；**务必先过滤再解析**，反过来的开销大得多。
- 高频、重计算的指标应做成 recording rule，落在 Prometheus 兼容后端（如 Grafana Mimir），长区间查询更省也更便宜。

## 导读

Loki 上手容易、查起来容易困惑——这是它「只索引标签」的设计代价。这篇短文把性能优化归结成一句话：让 Loki 少读一点。作者按「收益从大到小」给出五个动作：先把流派生集合缩到最小，再用行过滤器把无关日志行丢掉，然后才是选时间范围、拆字段、预计算。读完你能立刻判断自己那条慢查询卡在哪一层，也会知道为什么「加个正则更精确」其实是在给自己挖坑。

---

Grafana Loki 的设计目标是成本可控、对 DevOps 与 SRE 团队易于运维，但对刚接触它的人来说，在 Loki 里跑查询可能会有点让人困惑。

[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 是一个受 Prometheus 启发、可水平扩展、高可用的多租户日志聚合系统。它**不索引日志内容**，而是为每条日志流索引一组标签。这就要求换一种方式来写查询，但别担心——想写出强大又高性能的查询其实非常容易。

本文介绍五个可以用来提升 Loki 查询性能的技巧。

## 提升 Loki 查询性能的 5 种方法

> *如果你想进一步了解 Loki 与全文索引方案的差别，可以看这个[讲解 Loki 查询基础的视频](https://www.youtube.com/watch?v=UiiZ463lcVA?pg=blog&plcmt=body-txt)。你也可以阅读 [LogQL 文档](https://grafana.com/docs/loki/latest/logql/?pg=blog&plcmt=body-txt)——这是 Loki 使用的查询语言。*

我们来看看一些能更快从日志数据里得出结论的简单办法。你会发现，这些技巧有一个贯穿始终的主题——**尽可能削减与精炼你的搜索范围**。

下图把这五个技巧串成一条逐层收窄的处理链：

![Loki 查询的收窄顺序：标签选择器先缩小流集合，行过滤器丢弃不匹配的行，Parser 把剩下的行拆成字段，高频查询再用 recording rule 预计算。](/images/posts/grafana/1095-watch-5-tips-for-improving-grafana-loki-query-performance/01-query-funnel.svg)

### 1. 标签选择器 / 日志流选择器

提升 Loki 查询性能第一个、也是最重要的方式是[标签选择器或日志流选择器](https://grafana.com/docs/loki/latest/logql/log_queries/?pg=watch-5-tips-for-improving-grafana-loki-query-performance&plcmt=in-text#log-stream-selector?pg=blog&plcmt=body-txt)。可以把标签理解为日志流的元数据：它是定义 Loki 中一条流的键值对，标签值一旦变化就会产生一条新的流。在 Prometheus 里这些东西叫 series，但 Loki 相比之下更简单，因为它没有额外的 metric name 这个维度。

所以，当你把标签选择器收窄，Loki 需要搜索的日志量就变小了，查询也就更快。举例来说，与其用通配的标签选择器，不如用精确的标签选择器。在下面的截图里，我们选中了 application、environment 和 component，这样搜索的数据集会比「查询该应用关联的每一条日志」窄得多。

![在 Grafana Loki 中使用标签选择器收窄查询范围](https://a-us.storyblok.com/f/1022730/2004466653/loki-query-performance-5.png)

> 💡 **译注**：为什么标签选择器的收益比后面几步都大？因为 Loki 的索引只存「哪些流、在哪个时间区间、落在哪个 chunk」，不含任何日志内容。标签选择器决定的是「要打开哪些 chunk」，而 chunk 是查询的最小 I/O 单位——一个 chunk 往往几十 KB 到 1 MB。选错标签，等于把整批 chunk 从对象存储读下来只为丢掉其中 99% 的行；选对标签，可能连 chunk 都碰不到。这也是为什么**高基数标签**（比如 `trace_id`、`user_id`）不该做成标签：它们会把流拆得极碎，让索引膨胀但检索收益为零。

### 2. 行过滤器

[行过滤器表达式（Line filter expression）](https://grafana.com/docs/loki/latest/logql/log_queries/?pg=watch-5-tips-for-improving-grafana-loki-query-performance&plcmt=in-text#line-filter-expression?pg=blog&plcmt=body-txt)是另一个加速查询的好办法，它通过削减被分析的数据量来提速。过滤器的工作方式是在匹配到的流的日志上做一次分布式 `grep`，把不匹配过滤表达式的行丢弃。这一步应该紧接在写完标签选择器之后立刻做，以尽快收敛到所选流中最相关的数据。

下面的例子里，在搜索 `prod` 环境中 `myapp` 应用的日志之后，我们先过滤出包含字符串 “/api/” 的行，再过滤出包含 “requests” 的行：

![在 Loki 中串联行过滤器：先匹配 /api/，再匹配 requests](https://a-us.storyblok.com/f/1022730/4139b8ddf8/loki-query-performance-6.png)

在过滤器里要尽可能避免使用正则。正则会给出更精确的结果，但对性能有负面影响，因为正则过滤比简单的子串匹配要慢一些。上面截图里我们用的是不那么贪婪、不用正则的过滤器（`|= "/api/" |= "requests"`），它返回结果会比另一种写法更快。

最后要注意，就像这个例子一样，过滤操作符可以串联，并按顺序依次生效。

### 3. 选择时间范围

如果你熟悉 Grafana，就明白用[时间选择器](https://grafana.com/docs/grafana/latest/dashboards/use-dashboards/?pg=watch-5-tips-for-improving-grafana-loki-query-performance&plcmt=in-text#set-dashboard-time-range?pg=blog&plcmt=body-txt)为可视化选对时间范围有多重要。同样的原则也适用于 Grafana Loki 查询。虽然你最终可能需要回溯好几天，但一开始范围小一点更好。举例来说，选一小时的时间范围，需要处理的数据量远小于选 24 小时。

![在 Grafana Loki 中选择时间范围](https://a-us.storyblok.com/f/1022730/998198baa5/loki-query-performance-1.png)

这些更小的时间区间让迭代与打磨查询变得容易。之后你可以再扩大时间窗，拿到所需的完整结果。此外，用得多之后你会发现，最近使用过的时间区间会自动填充到下拉菜单里，方便下次选择。

### 4. Parser

[LogQL Parser](https://grafana.com/docs/loki/latest/logql/log_queries/?pg=watch-5-tips-for-improving-grafana-loki-query-performance&plcmt=in-text#parser-expression?pg=blog&plcmt=body-txt)用于从非结构化的日志行中提取结构化字段。Loki 目前支持四种 Parser，按性能从快到慢依次是：pattern、logfmt、JSON、regex。

一定要先过滤结果，才能让解析发挥最大性能——因为过滤减少了需要查询的日志量。**先过滤再解析永远比反过来更快**。解析之后通常会有若干个相等比较操作符，视具体场景而定，这里同样可以再用过滤器来提升性能。

![在 Loki 中使用 LogQL Parser 从日志行提取字段](https://a-us.storyblok.com/f/1022730/8fa77165bc/loki-query-performance-3.png)

### 5. Recording rules

要提升 Grafana 中 Loki 查询的性能，我们建议对频繁使用的指标使用 recording rule，这包括仪表盘里的指标，以及那些要处理大量数据的指标。

![在 Loki 中选择数据源与 recording rules](https://a-us.storyblok.com/f/1022730/db9cc7267f/loki-query-performance-2.png)

这些规则会存放在 Prometheus 兼容的后端，例如 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 或其他你惯用的存储。这样做能省钱，因为长区间查询在那边效率更高。

> 💡 **译注**：recording rule 省钱的机制值得说清：Loki 的日志查询是「扫描型」的，耗时与数据量、时间跨度成正比，查 30 天的 `count_over_time` 意味着把 30 天的 chunk 全读一遍；而 recording rule 在写入侧就把结果算成了一个普通的时间序列，之后查 30 天只是查 30 天的序列点，数据量小几个数量级。代价是它只对「查询形态固定、可预先定义」的指标有效——临时探索式的排查仍然得走原始日志。所以判断标准是：这条查询你在仪表盘上看了一周以上，就该转成 recording rule。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、链路追踪与仪表盘最省事的方式。我们提供慷慨的永久免费额度，以及适配各种场景的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——[现在就注册 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)，包含不限量的指标、日志、链路追踪与用户，长期保留，并可访问一个 Enterprise 插件。*

---

## 总结

- **一句话原则**：Loki 的性能等于「少读数据」。任何能提前削减候选 chunk 或候选行的动作，收益都大于优化其后的计算。
- **顺序不能颠倒**：标签选择器 → 行过滤器 → Parser 是严格的前后关系；先解析再过滤，等于对全量日志做正则/JSON 解析，是最常见也最贵的错误。
- **正则要克制**：`|=` 子串匹配比 `|~` 正则快，能用固定子串定位就不要上正则；确需正则时，尽量让它前面已经有行过滤器把数据量压下来。
- **时间范围是最便宜的优化**：调小时间窗不改变查询语义，却能线性减少扫描量，适合作为排查慢查询的第一动作。
- **recording rule 是长区间查询的正解**：把高频、形态固定的指标预计算进 Mimir 之类的 Prometheus 兼容后端，长区间查询成本从「扫日志」降为「读序列」。
- 这五条其实是同一件事的五个层次：先决定读哪些流，再决定读哪些行，最后决定哪些计算不必每次重做。
