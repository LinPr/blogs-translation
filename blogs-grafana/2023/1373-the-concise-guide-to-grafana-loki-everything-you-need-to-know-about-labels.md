# Loki 简明指南：关于标签，你需要知道的一切

> 原文标题：The concise guide to Grafana Loki: Everything you need to know about labels
> 原文链接：https://grafana.com/blog/the-concise-guide-to-grafana-loki-everything-you-need-to-know-about-labels/
> 发布日期：2023-12-21

---


## 核心要点

- 过去几天我花了大约 100 小时学习怎么做动画，因为这件事上我确实认为「一图胜千言」（尽管这些话最后还是我写的）
- Bloom filter 目前正在构建与测试中，将随即将发布的 Loki 3.0 一起提供
- Loki 2.0 引入了能在查询时把任意内容抽取为标签的查询语言，而 Loki 2.4 允许接收乱序日志
- 幸运的是，Loki 现在对这个场景有了更好的方案：structured metadata（在 2.9 中是 Experimental，3.0 将 GA）
- 这样的查询可能长这样：{env=”prod”} |= “603e0dcf-9b24-4c37-8f0d-6d8ebe5c5c8a”

## 导读

欢迎来到《Loki 简明指南》第二部分。这是一个多篇系列，我将围绕我们最爱的日志数据库 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 的一些最重要话题展开。在回顾 Loki 五周年之际，我觉得这是个好机会，来总结它如何工作、如何构建、如何运维等等重要内容。正如系列名字所说，我会尽量简明地讲。（全文分 3 个小节展开。）

---

在[上周的文章](https://grafana.com/blog/2023/12/11/open-source-log-monitoring-the-concise-guide-to-grafana-loki/?pg=blog&plcmt=body-txt)中 —— 那篇是日志聚合工具的简明指南 —— 我简要地把 Loki 的索引描述为「Prometheus 风格的标签，用来定义我们所谓的 log stream」。但这到底是什么意思？本周的文章我们深入 Loki 的标签：它们如何工作、这些年有什么变化，以及你需要注意什么才能最大化发挥 Loki 索引的效果。

## 标签在 Grafana Loki 中如何工作

[标签](https://grafana.com/docs/loki/latest/get-started/labels/?pg=blog&plcmt=body-txt)既是 Loki 对传入数据做分片的键空间，也是查询时用来找到你日志的索引。正确使用标签对用好这个应用至关重要，所以在这个系列里专门写一篇讲它们如何工作以及相关最佳实践，是很自然的选择。

从概念上说，标签很简单：它们就是你在摄取时赋给日志的一组任意键值对。但在实践中，标签会给新用户制造一些问题。人们可能基于对其他数据库的经验，对「Loki 的索引应该怎样工作」有先入为主的看法；或者他们会试图在 Loki 标签里用上与 Prometheus 指标相同的基数。

那么一个不错的起点，是举例演示标签在 Loki 里如何工作。想象你的日志数据源 —— 一个产生日志的应用或系统。很多年前它可能是一台机器，名字也许叫「Rook」，是一台运行 Solaris 的 SPARC 硬件 Unix 系统。事实上，它可能至今还在你的梦里出现。

我们把这台服务器的日志发送到 Loki。为此，我们赋一个非常基础的单标签：

`{host=”rook”}`

Loki 会接收这些数据，并开始为这个 stream 构建 chunk。

但这里有个问题。Rook 跑着一堆应用，而我们运行的每个查询都必须把全部应用都查一遍。结果就是用户很沮丧 —— 搞不清哪些日志来自哪个系统，查询还慢。

我们用标签来改善这种情况。


```
{host=”rook”, app=”webserver”}
{host=”rook”, app=”ftp”}
{host=”rook”, app=”middleware”}
```

好，很棒。现在每个人都能查询了，而且只需要拉取自己那个应用的日志。但何必停在这里？我以前玩过这个游戏：往索引里塞得越多越好，对吧？我们的系统处理大量订单，那为什么不把 order ID 也索引起来？

嗯，我好像把它搞坏了。

那出什么问题了？把 order ID 引入为标签后，我们把来自 Rook 的所有日志碎片化成了成千上万个短命的 stream。由于每个 stream 随后会写入各自独立的文件，Loki 就会创建成千上万个很小的文件，每一个都需要在索引里占一条记录（因而占空间）。

Loki 从来不是为支持高基数标签值而设计或构建的。事实上，它恰恰是为相反的目标而构建的：为非常长命的 stream 和非常低基数的标签。在 Loki 中，**你用的标签越少越好**。

好的标签具备以下几个特点：

- **它们描述基础设施。** 可以包括 region、cluster、server、application、namespace 或 environment。
- **它们长命。** 标签值应当持续产生日志，或者至少持续若干小时。
- **它们对查询来说是直观的。**

最后一条相当重要。标签是唯一控制查询多少数据的东西，所以使用那些容易学习、在查询时用起来直观的标签很重要。

## 有什么变化？

从根本上说，Loki 使用标签的方式和五年前一样，使用建议也基本没变。不过，在用户遇到摩擦的几个方面我们做了改进，我们来看看。

### 单个 stream 承载了太多数据

定义 stream 的那组键值对，同时定义了 Loki 内部数据分区（也就是分片）的键空间。这组键值对会被哈希成一个数字，这个数字决定哈希环上的一个位置，而该位置决定哪个 ingester 接收这个 stream 的数据。过去几天我花了大约 100 小时学习怎么做动画，因为这件事上我确实认为「一图胜千言」（尽管这些话最后还是我写的）：

这使 Loki 能够通过不断插入更多机器来持续接收越来越多的数据，因为每个 ingester 只负责全部 stream 的一个子集。但这里有个问题：如果某个 stream 变得非常大呢？

这种场景最常见于从 Pub/Sub、Kafka 或其他能聚合大量日志的系统拉取日志的时候。因为 Loki 键空间里的键是 stream，如果某个 stream 的数据量无界增长，拥有它的那个 ingester 就必须纵向扩容、用更多 CPU/RAM 来应对。

从运维角度看这并不理想，所以大约一年前我们引入了[自动 stream 分片](https://grafana.com/docs/loki/latest/operations/automatic-stream-sharding/?pg=the-concise-guide-to-grafana-loki-everything-you-need-to-know-about-labels&plcmt=in-text)。这段代码会识别出超过期望最大 stream 速率的 stream，并自动引入一个额外标签 `__stream_shard__`，把这个 stream 拆成多个。

随着 stream 数据量增长，`__stream_shard__` 标签会被自动赋予越来越多的值，从而把高流量 stream 均匀分布到更多 stream 上，避免压垮单个 ingester。

### 那 pod 标签怎么办？

*[Pod](https://kubernetes.io/docs/concepts/workloads/pods/)* 是 Kubernetes 里的概念，定义为「最小的可部署计算单元」。对某些 Kubernetes 工作负载来说，pod 会得到临时性的名字。这给 Loki 造成一个有趣的困境：查询时可能需要 pod 标签来做重要区分。然而，由于自动扩缩或工作调度，pod 可能很短命，从而导致很高的基数，接着就是 Loki 不高兴。

历史上我们用两种方式之一来解决。如果总体基数能控制在比如每小时 10 万个 stream 以内，我们就把 pod 标签索引起来；如果超过这个量，我们就用 [Promtail](https://grafana.com/docs/loki/latest/send-data/promtail/?pg=blog&plcmt=body-txt) 里的 `pack` stage 把基数嵌进日志行。这两种方案都不算好。

幸运的是，Loki 现在对这个场景有了更好的方案：[structured metadata](https://grafana.com/docs/loki/latest/get-started/labels/structured-metadata/?pg=blog&plcmt=body-txt)（在 2.9 中是 Experimental，3.0 将 GA）。Structured metadata 是一个可以存放键值对的地方，这些键值对伴随日志行存在，而不进索引。这样我们就能保持「长命 stream + 低基数标签」，同时还有一个地方存高基数数据 —— 而查询时的过滤与分组恰恰需要这些数据。

### 我想在全部日志里搜一个唯一 ID

我们在 Loki 用户身上观察到一个一致的行为：他们跑很多「大海捞针」式的查询。具体来说，他们在很大的时间范围、用非常宽泛的标签匹配器去找类似 order ID 或 UID 的东西。这样的查询可能长这样：`{env=”prod”} |= “603e0dcf-9b24-4c37-8f0d-6d8ebe5c5c8a”`

当 `{env=”prod”}` 匹配到 TB 级甚至几十 TB 级数据时，这类查询对 Loki 来说负担很重。[Loki 的并行能力](https://grafana.com/docs/loki/latest/configure/query-frontend/?pg=blog&plcmt=body-txt#parallelization)让它能以相当惊人的速度处理这些查询，大约每秒半个 TB！但我知道，数据量可能太大、时间范围可能太长，以至于连这个速度都不够快。

意识到这个用例足够普遍之后，团队决定扩展 Loki 来优化这类搜索。有人可能会想把这些 ID 放进标签、也就是放进 Loki 的索引，对吧？这当然能让你更快地找到包含某个 UID 的日志。但正如上面演示的，这有糟糕的副作用，其中之一就是造出一个大得多的索引。事实上，它本质上把 Loki 的索引变成了[倒排索引](https://en.wikipedia.org/wiki/Inverted_index) —— 后者有许多已知的扩展性挑战，而且与 Loki 的设计背道而驰。

于是我们最终确定了一个使用 [Bloom filter](https://en.wikipedia.org/wiki/Bloom_filter) 的设计。Bloom filter 是空间高效的、概率型数据结构，非常适合这个应用。Bloom filter 不去构建一个告诉 Loki **必须**去哪里查的倒排索引，而是告诉 Loki **不需要**去哪里查 —— 并且是以空间高效得多、可扩展得多的方式。我猜将来会有专门的文章讲 Bloom filter，或者你也可以看看 Grafana Labs 软件工程师 Vlad Diachenko 在 [ObservabilityCON](https://grafana.com/about/events/observabilitycon/2023/?pg=blog&plcmt=body-txt) 上做的精彩入门分享：

Bloom filter 目前正在构建与测试中，将随即将发布的 Loki 3.0 一起提供。

## 关于标签你需要知道的（TL;DR）

我知道我用「简明」来形容这些文章……

%3Aquality(90)%2F&w=3840&q=75)

哈哈，我在努力。但既然我们讲了它们如何工作、如何变化，接下来我想回答关于在 Loki 中使用标签的常见问题。类似于我在本系列[之前一篇文章](https://grafana.com/blog/2020/08/27/the-concise-guide-to-labels-in-loki/?pg=the-concise-guide-to-grafana-loki-everything-you-need-to-know-about-labels&plcmt=in-text)中所做的，下面我用例子总结一些最佳实践。

> 我怎样用某个 trace ID 查询我的全部日志？

永远不要把高基数字段作为标签值。Loki 不是为此构建的，它会恨你。把这类数据留在日志行里，在搜索时用过滤表达式。用标签匹配器尽可能缩小搜索空间。不过在 Loki 3.0 中，借助 Bloom filter，这类搜索将被大幅改进。


```
{cluster="ops-cluster-1",namespace="loki-dev"} |= “traceID=2612c3ff044b7d02”
```

> 但如果标签是低基数的呢？比如你把日志级别抽取成标签，而我们的日志级别只有五个值？

这些年来 `level` 一直是个有点争议的标签，因为它会导致小 stream 被切得更小。不过 `level` 标签在查询时的实用性相当高，而且它还有助于在 [Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt) 的日志量直方图中提供更好的体验。

所以就用它吧：你可以把日志行里的 `level` 抽取出来作为标签。

唯一其他应该从日志行抽取数据的情形是：

- 它是低基数的，大概几十个值
- 这些值长命（例如 HTTP 路径的第一段：/load、/save、/update）
- 你的用户会在查询中使用这些标签来改善查询性能

**如果这几条里哪怕有一条不成立，那就别做！** 把那个数据留在日志行里，用过滤表达式去搜。

> 但如果我想写一个指标查询、还想加上 sum by (path)，而 path 又不是标签，该怎么办？
>
> 还有，为什么我从 Lambda 或函数发送日志时，如果不带 request ID 或 invocation ID 就会得到「out of order」错误？

这两个问题取自上一篇指南，我把它们合在一起，因为在两种情况下 Loki 都已改进到让这些问题变得过时。

Loki 2.0 引入了能在查询时把任意内容抽取为标签的查询语言，而 Loki 2.4 允许接收乱序日志。

## 总结

如果这篇博客你只带走一句话，那就是：**使用尽可能** ***少*** **的标签。** 虽然 Loki 与 Prometheus 共享标签这一概念，但应用方式相当不同。如果你在 Loki 中正确使用标签，就不该遇到任何基数问题。

所以再强调一次，好的标签具备这些特点：

- 描述基础设施：region、cluster、server、application、namespace、environment
- 值长命。标签值应当持续产生日志，或至少持续若干小时
- 对查询直观

只有当你有能从少量额外标签键值对直接受益的查询模式，且这些标签满足以下条件时，才从日志行中抽取内容：

- 低基数，大概几十到几百个值

  - 一般规则是尽量让 Loki 中单个租户的活跃 stream 少于 10 万，24 小时内少于 100 万。这些数字是针对**超大**租户的 —— 每天发送超过 10 TB 的那种。如果你的租户小 10 倍，那标签数量大概也该至少少 10 倍。
- 值长命（例如 HTTP 路径的第一段：/load、/save、/update）

  - 不要把 trace ID、order ID 之类的临时值抽取成标签，值应当是静态的而不是动态的。
- 你的用户会在查询中使用这些标签来改善查询性能。

  - 如果根本没人用这些标签，就别去扩大索引、把日志 stream 切碎。如果没人用，你就是把事情弄得更糟了。

感谢你陪我走完这段多篇博客的旅程，希望这个系列能在你自己的 Loki 之旅中帮上忙。下周回来，是调优 Loki 查询性能的简明指南。

下图对比「高基数标签」与「structured metadata / Bloom filter」两条路的走向：

```
   数据：order_id = 603e0dcf-...
                     │
        ┌────────────┴─────────────┐
        ▼                          ▼
  ┌─ 放进标签（错误）─────────┐  ┌─ 放进日志行 + 过滤器 ──────┐
  │ {app="x",order_id="603e"} │  │ {cluster="ops-1",          │
  │            │              │  │  namespace="loki-dev"}     │
  │            ▼              │  │  |= "603e0dcf-..."         │
  │  每个 ID 一个 stream      │  │            │                │
  │  → 百万级短命 stream      │  │            ▼                │
  │  → 百万级小 chunk 文件    │  │  低基数 stream 保持不变     │
  │  → 索引条目暴涨           │  │  查询时靠 Bloom filter      │
  │  → 等效倒排索引           │  │  跳过不相关的 chunk         │
  │  → ingester 压力失控      │  │  → 索引体积几乎不变         │
  └───────────────────────────┘  └────────────────────────────┘
```

两条路的差别不在「能不能查到」，而在「查得起的代价有多大」：左路把成本压到索引上，右路把成本留在查询期，再用 Bloom filter 把这部分成本压下去。

> 💡 **译注**：**log stream** 是 Loki 的核心数据模型 —— 一个标签集合（例如 `{host="rook",app="ftp"}`）对应的全部日志序列，共享同一套标签，日志行本身是追加写入的。Loki 以 stream 为键做哈希分片，所以 stream 数量直接决定了索引体积与 ingester 的负载分布。这就是为什么把订单号做成标签会「炸」：标签一变，stream 就变，百万个订单号意味着百万条互不相干的 stream，每条都要单独建索引条目、单独写 chunk 文件。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace、dashboard 等等最省事的方式。我们提供慷慨的永久免费套餐与适配各种场景的方案。[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*
