# Loki 标签简明指南

> 原文标题：The concise guide to labels in Loki
> 原文链接：https://grafana.com/blog/the-concise-guide-to-labels-in-loki/
> 发布日期：2020-08-28

---

## 核心要点

- 使用 Loki 的核心原则只有一条：**用尽可能少的 label 存日志**，因为 label 越少索引越小，查询越快。
- Loki 与「要快就建索引」的数据库直觉相反：它靠极小的索引 + 廉价硬件 + 并行化把运行成本压下来。
- label 对索引和存储有**乘数效应**：一加 `level`（5 个值）就把 1 条 stream 变成 5 条，再加别的 label 很快失控。
- 想按日志内容检索，应该用 filter expression（`|= "traceID=..."`）而不是把内容抽成 label。
- 在 Grafana Labs 自己的 Loki 集群上，7 天写入 14TB 日志，对应索引只有约 500MB——小到能塞进树莓派的 RAM。

## 导读

这篇是一份「Loki 标签速查表」，把作者几个月前那篇长文压缩成可执行的规则。它回答的是一个容易反直觉的问题：为什么在 Loki 里「少建索引」反而更快、更便宜？答案在于 Loki 把索引压到只描述环境的程度，把找具体内容的活儿留给查询期的并行暴力扫描。读完你会知道哪些信息该进 label、哪些必须留在日志正文里，以及那条「label 有乘数效应」的账该怎么算。

---

几个月前，我写过一篇深入的文章，讲[Loki 里标签是怎么工作的](https://grafana.com/blog/2020/04/21/how-labels-in-loki-can-make-log-queries-faster-and-easier/?pg=the-concise-guide-to-labels-in-loki&plcmt=in-text)。这次我把那些信息整理成一份更好消化的「速查表」。

[Loki](https://grafana.com/oss/loki/?pg=the-concise-guide-to-labels-in-loki&plcmt=in-text) 的工作方式和其他日志系统有一些很大的差别，因此需要用不同的思路去理解。下面是我对这些差别的解释，以及它们背后我们的思考过程。

**作为 Loki 的用户或运维者，你的目标应该是用尽可能少的 label 来存储日志。**

label 越少意味着索引越小，而索引越小性能越好。

我觉得这一点值得再说一遍：**label 越少 = 性能越好。**

这听起来大概很反直觉。就我的数据库经验而言，想让它快，你就得建索引。Loki 的构建和优化方式恰恰相反。Loki 的设计目标是保持运行成本和复杂度都低，而实现方式是维持一个非常小的索引，并利用廉价硬件和并行化。

所以，作为 Loki 的用户或运维者，添加 label 之前永远要三思。

## 示例

```
ts=2020-08-25T16:55:42.986960888Z caller=spanlogger.go:53 org_id=29 traceID=2612c3ff044b7d02 method=Store.lookupIdsByMetricNameMatcher level=debug matcher="pod=\"loki-canary-25f2k\"" queries=16
```

> 我该怎么查出某个 traceID 对应的所有日志？

你可能会想，「我应该把 traceID 抽成一个 label」，然后就可以这样查询：

```
{cluster="ops-cluster-1",namespace="loki-dev", traceID=”2612c3ff044b7d02”}
```

千万别这么干！不要从日志里把内容抽出来做 label。如果你想在日志里找高基数（high cardinality）的数据，请用 [filter expression](https://grafana.com/docs/loki/latest/logql/?pg=the-concise-guide-to-labels-in-loki&plcmt=in-text#filter-expression)：

```
{cluster="ops-cluster-1",namespace="loki-dev"} |= “traceID=2612c3ff044b7d02”
```

> 但如果这个 label 是低基数的呢？比如你把日志级别抽成 label，而我们的日志级别一共只有 5 个取值？

```
{cluster="ops-cluster-1",namespace="loki-dev", level=”debug”}
```

这里要小心！记住 label 对索引和存储有**乘数效应**。原本的 1 条 log stream 现在变成了最多 5 条 stream。然后再想想，如果你再加一个 label——哪怕它只有几个取值——事情也会迅速失控。

改用 filter expression：

```
{cluster="ops-cluster-1",namespace="loki-dev"} |= “level=debug” |= “status=200” |= “path=/api/v1/query”
```

> 但如果我想写一个指标查询、想加 `sum by (path)`，而 `path` 不是 label，这该怎么办？

啊，这下被你问住了！**目前**你只能在 label 上做聚合；**不过**，这种情况不会持续太久！在 Loki 查询语言 LogQL 的第 2 版里，我们将支持在查询时把日志内容抽取成 query time label，这些 label 可以用于聚合！可以先看[这里](https://youtu.be/jRb20Nw4HLA)的预览。

> 那到底有没有什么时候可以把日志内容抽成 label？

有，但请务必在动手之前非常仔细地想清楚。label 是**描述**你的日志的，它们帮你缩小搜索范围。它们不是为了承载日志内容本身，也永远不是用来定位某一条具体日志的。换个说法：label 描述的是你的环境，或者你的应用与服务器的拓扑（也就是「日志是从哪儿来的」）。

> 但我从 Lambda 或函数发送日志时，如果不带 request ID 或 invocation ID 就会收到「out of order」错误？

这目前对 Loki 来说是个棘手的场景。我们正在努力去掉对有序条目的限制，但这个问题很难。眼下，这类环境需要限制函数的并行度。另一种绕法是用 fan-in 的方式，把函数日志先发到一个中间的 Promtail 实例，由它来做写入时间戳（ingestion timestamping）。

这是 Loki 需要改进的地方，我们正在积极处理。

下图示意为什么「少标签」反而快——索引只负责粗定位，真正的精确匹配发生在查询期的并行扫描：

![Loki 的查询路径：label 只把范围从全集群收敛到一批 chunk，真正的行级匹配靠查询期并行解压扫描完成。](/images/posts/grafana/487-the-concise-guide-to-labels-in-loki/01-query-path.svg)

## 小结

Loki 依靠横向扩展和查询期的暴力扫描来找到你的数据。它跟全索引方案一样快吗？不，大概不会！但它**好运行太多了**（而且依然相当快）！

来看 Grafana Labs 某个 Loki 集群的真实数据。过去七天里，它写入了 14TB 数据。同一时间段对应的索引占用大约是 500MB；14TB 日志的索引，能塞进一台树莓派的内存里。

> 💡 **译注**：这个 500MB : 14TB 的比例（约 1:28000）不是压缩技巧带来的，而是设计取舍的直接结果：Loki 只把 label 组合（也就是 stream 的身份）写进索引，日志正文压成 chunk 后直接进对象存储，索引里根本不存在「哪个词在第几行」这种 posting list。代价就是查一条具体日志时必然要读并解压它所在的 chunk——这也是为什么 Loki 的查询延迟对「时间范围」远比对「关键词」敏感，以及为什么 `|=` 放在花括号后面（先缩小 chunk 集，再扫内容）比反过来重要得多。

这就是我们专注于保持 label 集合尽量小的原因。也许你的 label 只能把搜索范围缩小到 100GB 的日志——没关系！跑 20 个 querier、以 30GB/s 的速度并行搜索这 100GB，比维护一个 14TB、能告诉你确切位置的索引要便宜得多，尤其是考虑到用完之后你可以把它们关掉。

所以再说一次，带着感情地：**label 越少 = 性能越好。**

---

## 总结

- **label 描述环境和拓扑，不描述内容**：`cluster`、`namespace`、`app`、`pod` 这类「日志从哪儿来」的信息适合做 label；`traceID`、`userID`、`path`、`level` 这类日志正文里的东西必须留在正文里，用 `|=` 过滤。
- **算乘数效应，不要算取值个数**：「只有 5 个值」听起来无害，但它把 stream 数乘 5，索引和存储跟着乘 5；多个这样的 label 叠加就是指数级。
- **查询顺序有讲究**：先用 `{label="..."}` 把 chunk 集压到最小，再串 `|=` 过滤表达式；反过来写等于让每个 chunk 都被解压一遍。
- **聚合的边界**：2020 年 8 月这个时间点，聚合只能在 label 上做，所以「想 `sum by (path)` 就得把 path 做成 label」是个真实的两难；LogQL v2 的 query time label 就是为填这个坑而设计的。
- **已知硬伤**：无序写入（Lambda/函数场景）目前需要靠限制并行度或中间 Promtail 做 fan-in 来规避，这是 Loki 当时的限制，不是配置错误。
- 一句话：Loki 用「索引小到可以忽略」换「查询时多花 CPU」，所以省 label 就是省一切。
