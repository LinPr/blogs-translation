# exemplar 入门：它如何撑起 Grafana Tempo 的超大规模分布式追踪

> 原文标题：Intro to exemplars, which enable Grafana Tempo’s distributed tracing at massive scale
> 原文链接：https://grafana.com/blog/intro-to-exemplars-which-enable-grafana-tempos-distributed-tracing-at-massive-scale/
> 发布日期：2021-04-01

---

## 核心要点

- exemplar 的本质是一个「从指标或日志跳到 trace」的 ID 指针：在样本值后加 `# {trace_id="..."}`，就把它和一条具体 trace 绑在一起。
- 它把 trace 后端的设计从「搜索」改成「按 ID 取」：trace 只按 ID 建索引，上下文直接复用 metrics、logs 已有的标签，省掉一份最贵的索引。
- 作者援引 2017 年 OpenMetrics 与 OpenCensus 的会面：Google 的人当时明确说「搜索 trace 不扩展」，这句话成了 Tempo 的设计前提。
- 判断「哪条 trace 值得看」这件事不需要 trace 后端来做——metrics 的直方图桶和日志里的错误状态已经告诉了你答案，你带着「为什么」跳进去。
- Grafana 从 7.4 起支持 exemplar，Tempo 在 Grafana Cloud 上提供免费 open beta。

## 导读

这篇文章回答的是一个成本问题：既然 trace 那么贵，能不能不采样？作者认为可以，前提是别再指望「搜索全部 trace」，而是让 metrics 和 logs 承担发现问题的职责，exemplar 只负责在已知某条 trace 有意思时把 ID 递给你。全文一半是 2012 年以来可观测性三段成本革命的历史（Prometheus、Loki、Tempo），一半是 exemplar 的三条设计原则。读完你会理解为什么 Tempo 敢只按 ID 索引、exemplar 那行 `# {trace_id=...}` 语法是从哪来的，以及「先知道为什么看，再去看」为什么比「捞出来再找」快得多。

---

exemplar 最近在可观测性领域是个热门话题，而且理由很充分。

[Prometheus](https://grafana.com/oss/prometheus/?pg=intro-to-exemplars-which-enable-grafana-tempos-distributed-tracing-at-massive-scale&plcmt=in-text) 从 2012 年开始、并从 2015 年起真正地颠覆了大规模存储 metrics 的成本结构，[Grafana Loki](https://grafana.com/oss/loki/?pg=intro-to-exemplars-which-enable-grafana-tempos-distributed-tracing-at-massive-scale&plcmt=in-text) 在 2018 年颠覆了大规模存储 logs 的成本结构，exemplar 现在正在对 traces 做同样的事。要理解为什么，我们得同时看看云原生生态里可观测性的历史，以及 exemplar 到底带来了什么样的优化。

本质上，exemplar 是一种通过 ID 从有意义的 metrics 和 logs 跳到 traces 的方法。[Grafana Tempo](https://grafana.com/oss/tempo/?pg=intro-to-exemplars-which-enable-grafana-tempos-distributed-tracing-at-massive-scale&plcmt=in-text) 是 Grafana Labs 的[开源、高规模分布式追踪后端](https://grafana.com/blog/2020/10/27/announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system/?pg=intro-to-exemplars-which-enable-grafana-tempos-distributed-tracing-at-massive-scale&plcmt=in-text)，就围绕着这个理念构建——因为 exemplar 让分布式追踪的成本和性能特征变得**好太多**了。理想情况下，你永远不需要对 trace 采样，而 Tempo 让这件事变得现实可行。

下图是 exemplar 的跳转链路：

![exemplar 的跳转链路：指标或日志上的一个 ID，直接把 Grafana 指向 Tempo 里那唯一一条 trace，中间不需要任何检索。](/images/posts/grafana/629-intro-to-exemplars-which-enable-grafana-tempos-distributed-tracing-at-massive-scale/01-exemplar-jump.svg)

## 历史

### Prometheus

先暂时忽略 Prometheus 出色的可扩展性、压缩和性能，把焦点放在 label set 上：它们是关于你时间序列的元数据。哪个集群、哪个服务、哪个客户、哪个部署层级，这些全都可以编码成非层级化的键值对。读到这里的人，我大概不需要再费力说服你这次变革对产业有多么颠覆、多么深刻、多么持久；我只是想提醒你一下，因为这和后面的内容相关。

这在短短几年前还是革命性的：

```
acme_http_router_request_seconds_sum{path="/api/v1",method="GET"} 9036.32
acme_http_router_request_seconds_count{path="/api/v1",method="GET"} 807283.0
acme_http_router_request_seconds_sum{path="/api/v2",method="POST"} 479.3
acme_http_router_request_seconds_count{path="/api/v2",method="POST"} 34.0
```

### OpenMetrics

早在 2015–2016 年，我的意图就是把同一套 label set 也应用到 logs 和 traces 上。这就是为什么 [OpenMetrics](https://openmetrics.io/) 从 2017 年起就住在一个叫 [OpenObservability](https://github.com/OpenObservability) 的 GitHub 组织里，而不是「仅仅」叫 OpenMetrics 的组织。

### Grafana Loki

在 Loki 上，这个梦想 2018 年成真了：你可以在 metrics 和 logs 之间无缝切换，毫无障碍。它的那句标语「像 Prometheus，但面向 logs」（Like Prometheus but for logs）就是这么来的。

那么剩下的，就是把 label set 应用到 traces 上了，对吧？

### OpenMetrics 与 OpenCensus

2017 年，OpenMetrics 和 OpenCensus 见了一面，想看看这两个项目能不能合并。由于设计目标、运维模型和数据模型上的不兼容，这件事最终没成，但这次会面依然改变了 OpenMetrics 和 Prometheus 的命运，并且是后来催生 Grafana Tempo 的核。

我提出了一个想法：把 Prometheus 放在 metrics 上的同一套 label set 也放到 traces 上。在场的几位 Google 员工否掉了这个方案，他们说：搜索是扩展不了的。

让我强调一下这一点：**Google 的人**告诉我，**搜索 trace 是扩展不了的**。

如果**Google** 告诉你搜索某个东西不可扩展，你最好听进去，并把它变成你的「happy path」。

遗憾的是，[会议记录](https://github.com/OpenObservability/OpenMetrics/blob/main/legacy/meetings/2017-10-10--face-to-face.md)并没有写明是谁提出的这一点，所以我没法给他署名，甚至关于 exemplar 几乎没写什么——但当时这件事重要到值得记下来，哪怕只记了一个词。

有趣的事实：在那份记录里，你能看到 OpenMetrics 那时还住在一个个人仓库里：<https://github.com/RichiH/OpenMetrics>。

第二个有趣的事实：最初 <https://github.com/OpenObservability/OpenMetrics> 是从 <https://github.com/RichiH/OpenMetrics> fork 出来的。GitHub 当时不得不在数据库里手工改这个关系，因为那时候还没有支持这种操作的流程。

## 今天；或者说 exemplar 101

本质上，exemplar 讲的是三个想法：

1. 把 traces 与其他可观测性数据紧密耦合。
2. 只按 ID 跳进 traces。
3. 只有当你确定这条 trace 有意思、并且知道为什么有意思时才跳进去。避免大海捞针。

### 紧密耦合

通过 exemplar 把 trace ID 挂到 metrics 上是极其简单的。在指标值（以及可能的时间戳）后面放一个 `#`，表示这里有一个 exemplar，然后加上你的数据。

借用 [OpenMetrics 规范](https://github.com/OpenObservability/OpenMetrics/blob/main/specification/OpenMetrics.md#exemplars-1)里的例子：

```
# TYPE foo histogram
foo_bucket{le="0.01"} 0
foo_bucket{le="0.1"} 8 # {} 0.054
foo_bucket{le="1"} 11 # {trace_id="KOO5S4vxi0o"} 0.67
foo_bucket{le="10"} 17 # {trace_id="oHg5SJYRHA0"} 9.8 1520879607.789
foo_bucket{le="+Inf"} 17
foo_count 17
foo_sum 324789.3
foo_created  1520430000.123
```

如果 `trace_id` 这个 label 名和值让你想起 [W3C 分布式追踪工作组](https://www.w3.org/2018/distributed-tracing/)提出的规范，那不是巧合。我们有意吸收了 W3C 规范，但并没有强制要求它。这样我们既能建立在已有的规范工作之上，又不会在分布式追踪领域尘埃落定之前就把 OpenMetrics 绑死。

来看里面实际的 exemplar：

那个展示小于 1 秒延迟的直方图桶，关联着一条运行时间 0.67 秒、ID 为 KOO5S4vxi0o 的 trace。

那个展示 10 秒以下延迟的直方图桶，关联着一条在 1520879607.789 这个时刻运行了 9.8 秒、ID 为 oHg5SJYRHA0 的 trace。

就这样。完了。

> 💡 **译注**：为什么 exemplar 能做到「零成本」？因为它只是一个附加在单个样本上的标签，而不是一条独立的时序。Prometheus 抓取时，exemplar 存在各自 block 里的单独结构中，不参与倒排索引、也不进入常规的 series 计算，所以它的存储开销是 O(样本数) 而不是 O(标签组合数)。这也解释了为什么 exemplar 天然是稀疏的（每个时间序列每次抓取通常只留一个）——它的定位是「例子」，不是「记录」。理解这一点，才能理解后面的第 2 条原则：既然 exemplar 只是稀疏的指针，那 trace 后端就没必要为了被「搜索」而建全量索引。

### 只按 ID

索引很贵。把完整的上下文和元数据放到 trace 上，就意味着你得能按它们来搜索 trace，而这又意味着要对它们建索引。但你希望 metrics、logs 和 traces（以及[持续 profiling](https://github.com/conprof/conprof)、crashdump 等等）上都有同一套 label。既然你已经把这些元数据放在其他数据上了，为什么不复用同一套索引来省成本、省时间呢？

把 trace 挂到特定时间点上的特定时间序列或日志行上，你就能做到这一点。至于 trace 本身，你只需要按 ID 建索引，就这么简单。

![两种定位 trace 的方式：左侧是常见的「把上下文全放进索引再去搜」，右侧是 exemplar 的路径——上下文从 metrics/logs 借，trace 本体只按 ID 寻址。](/images/posts/grafana/629-intro-to-exemplars-which-enable-grafana-tempos-distributed-tracing-at-massive-scale/02-id-only-index.svg)

### 只看有意思的 traces

自动化 trace 分析是一个很宽的领域；大量顶尖工程力量都花在让这堆干草变得可搜索上。

如果存在一种更便宜、更高效的方式呢？

logs 已经能告诉你错误状态之类的东西了。你不需要分析 trace 才能发现那个错误。

metrics 里的 counter、histogram 等，本身就是高度压缩和优化过的数据形态，已经被蒸馏成了这个语境下重要的东西。你不需要分析所有 trace 才找到那条高延迟的 trace。

你的 logs 和 metrics 已经告诉了你一条 trace **为什么**有意思。你的 labels 给了你这条 trace 是在哪里、以何种方式产生的上下文。在跳进 trace 的那一刻，你已经知道自己要找什么、以及为什么找。这大大加快了发现的速度。

## 小结：一切都是取舍

作者的结论可以是这样一句话：工程永远是关于为适配设计目标和约束而做出的取舍。

Prometheus 把整个行业推向了另一套新的取舍，奠定了云原生可观测性的基座。Grafana Loki 正在对日志做同样的事。Grafana Tempo 则通过 exemplar 的力量，为分布式追踪做这件事。

Tempo 的工作是存储海量 trace、把它们放到对象存储里、并按 ID 取回。由于这一切遵循一致的设计，在 metrics、logs 和 traces 之间无缝切换，在真正的云原生规模上成为了可能。

Grafana 自 [7.4 起](https://grafana.com/blog/2021/02/04/grafana-7.4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more/?pg=intro-to-exemplars-which-enable-grafana-tempos-distributed-tracing-at-massive-scale&plcmt=in-text)支持 exemplar。你可以通过 [Grafana Cloud 免费获得 Tempo 的 open beta 访问权](https://go2.grafana.com/tempo-on-grafana-cloud.html?pg=blog&plcmt=in-text)。

最后，一如既往地打个广告：如你所见，今天很多新东西都是多年愿景和准备的结果。我很幸运处在可以选择在哪里工作的位置，而我选择了 Grafana Labs，因为它和我的愿景一致。如果你觉得自己的愿景也相似，或者你只是想看看、支持我们共同的愿景如何从内部被推进，我们正在[尽可能快地招人](https://grafana.com/about/careers/?pg=intro-to-exemplars-which-enable-grafana-tempos-distributed-tracing-at-massive-scale&plcmt=in-text)。

## 总结

- **exemplar 的价值不在「存了什么」，而在「省了什么」**：它用一条挂在样本上的指针，替代了 trace 后端最昂贵的那份索引，这是 Tempo 能全量留存 trace 的前提。
- **「搜索不扩展」是设计前提，不是妥协**：Google 在 2017 年给出的判断被作者直接采纳成架构约束——既然搜索做不到，那就设计一条不需要搜索的路径。
- **发现问题的职责在 metrics 和 logs，不在 trace 后端**：直方图桶已经告诉你延迟落在哪一档、日志已经告诉你哪里报错，带着这个「为什么」再按 ID 取 trace，天然避开了大海捞针。
- **W3C trace context 的 `trace_id` 是这套机制互通的接口**：OpenMetrics 吸收了它但不强制，这既保证了和现有规范兼容，也保留了演进空间。
- 一句话：exemplar 把 trace 从「待搜索的数据」变成了「可寻址的证据」。
