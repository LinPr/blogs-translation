# Grafana Labs 在 KubeCon：可观测性的未来是什么？

> 原文标题：Grafana Labs at KubeCon: What is the Future of Observability?
> 原文链接：https://grafana.com/blog/grafana-labs-at-kubecon-what-is-the-future-of-observability/
> 发布日期：2019-05-28

---

## 核心要点

- 「监控、日志、追踪」三支柱只是给刚入门者的框架，凑齐三者并不等于系统可观测。
- 预测一：三支柱之间的关联会加强，出现打通的工作流；Loki 用 Prometheus 服务发现产出的 label、Elasticsearch 的 field formatter 跳转 Zipkin、exemplar 把 trace ID 挂在 histogram 的每个 bucket 上，是当时已有的三个例子。
- 预测二：会出现新的信号与新的分析方式；Branczyk 用「内存持续 profiling」举例——OOM 之后你需要的不是曲线，而是「峰值那一刻的内存分布」。
- 预测三：无索引日志聚合会兴起，OK Log、`kubectl logs`、Grafana Loki 是三个代表；代价是放弃 Splunk/Elasticsearch 那种检索能力，换来更低成本与更易运维。
- 新项目 Conprof（continuous profiling）试图把 profile 变成时间序列，从而定位「哪段代码在持续漏内存」。

## 导读

这是 Tom Wilkie 与 Red Hat 的 Frederic Branczyk 在 KubeCon + CloudNativeCon EU 上主题演讲的回顾，回答的问题是：可观测性在「三支柱」之后往哪走。他们给了三个预测——支柱之间要打通、需要新的信号类型、日志聚合要回归无索引。演讲的价值不在于预测准不准，而在于每个预测背后都有一个当时已经能跑的具体例子，以及一个很朴素的判断标准：现有工具在排障时是否还需要人工在系统之间翻译上下文。读完你能看到 2019 年这波讨论如何直接催生了后来持续剖析与日志-追踪关联的产品形态。

---

可观测性的三支柱——监控、日志、追踪——实在太 2018 了。

上周在 KubeCon + CloudNativeCon EU 上，Grafana Labs 产品 VP Tom Wilkie 和 Red Hat 软件工程师 Frederic Branczyk 做了一场主题演讲，谈可观测性的未来，以及这个「三位一体」在 2019 年及之后会怎么演化。

「三支柱其实只是给那些刚开始走上可观测性之路的人一个框架。2018 年围绕这个说法有过讨论，也有过一些批评，」Branczyk 说。

「我们手握所有这些数据，然后我们告诉人们：如果你有指标、有日志、也有追踪，你就解决了可观测性。你就有了一个可观测的系统！」Branczyk 解释道。「但我们不这么认为。可观测性还有太多东西在后面。」

「做预测总是有点风险，」Wilkie 说。「但我们还是试一把。」

以下是他们[这场 KubeCon 主题演讲](https://youtu.be/MkSdvPdS1oA)的回顾。

## 三支柱

先快速过一遍每一根支柱。

*（图：三支柱幻灯片）*

**1. Metrics（指标）** 通常是指时间序列数据，用来观察内存使用与延迟的趋势。

「CNCF 在这个领域有一些很好的项目，」Wilkie 说。「OpenMetrics 是一种从应用导出指标的暴露格式，而 [Prometheus](https://grafana.com/oss/prometheus/?pg=grafana-labs-at-kubecon-what-is-the-future-of-observability&plcmt=in-text) 现在大概已经是 Kubernetes 以及跑在 Kubernetes 上的应用事实上的监控系统。」

**2. Logs（日志）** 日志，或者说事件，是 Kubernetes 里容器从「标准输出」吐出来的东西。想想错误消息、异常和请求日志。CNCF 有 Fluentd 项目，一个日志转发 agent。

**3. Traces（追踪）**「这可能是最难用一句话概括的，」Wilkie 说。「我把分布式追踪理解为一种方式：记录并可视化一个请求如何穿过你应用里的众多服务。」

在这个领域里有 OpenTelemetry，也有 Jaeger——Wilkie 说 Grafana Labs 用到了这个 CNCF 项目。

## 预测一：支柱之间会有更多关联

「第一个预测是不同支柱之间会有更多关联，」Wilkie 说。「我们认为今年会是开始拆墙的一年，我们会开始看到打通的工作流。」

以下是三个「今天就能做到」的、提供自动关联的工作流与项目示例：

*（图：关联幻灯片）*

**1. Grafana Loki**「第一个系统其实是我自己参与的一个项目，叫 [Loki](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/?pg=grafana-labs-at-kubecon-what-is-the-future-of-observability&plcmt=in-text)，」Wilkie 说，他另外还做了[一场单独的 KubeCon 演讲](https://grafana.com/blog/2019/05/23/grafana-labs-at-kubecon-lokis-march-toward-ga/?pg=grafana-labs-at-kubecon-what-is-the-future-of-observability&plcmt=in-text)，讲这个 Grafana Labs 六个月前发布的开源日志聚合系统。此后「我们收到了非常好的反响。大量的人给了我们非常好的反馈。」

Loki 使用 Prometheus 的服务发现来自动找到集群里的 job，然后把它从服务发现得到的 label 与日志流关联起来，保住上下文并[帮你省钱](https://grafana.com/blog/2019/05/06/how-loki-correlates-metrics-and-logs--and-saves-you-money/?pg=grafana-labs-at-kubecon-what-is-the-future-of-observability&plcmt=in-text)。

「正是这种系统化、一致的元数据，在你的日志与指标之间保持一致，才让两者之间可以无缝切换，」Wilkie 说。

**2. Elasticsearch 与 Zipkin**「Elasticsearch 大概是最流行的日志聚合系统，这一点连我也承认，」Wilkie 说。「而 Zipkin 是最早的开源分布式追踪系统。」

在 Kibana——Elasticsearch 的 UI——里有个叫 field formatters 的功能，可以让人在追踪与日志之间做超链接。

「Twitter 上有位老兄把自己的 Kibana 配成用 field formatter 插入一个链接，这样他就能一键跳到自己的 Zipkin 追踪，」Wilkie 说。「我觉得这非常酷，我非常期待把这类特性加到 Grafana 里。」

**3. OpenTelemetry** 最近 Google 的 OpenCensus 与 CNCF 的 OpenTracing 合并成了一个开源项目，叫 [OpenTelemetry](https://thenewstack.io/opentracing-opencensus-merge-into-a-single-new-project-opentelemetry/)，现在由 CNCF 运营。

在 OpenCensus 里，exemplar 的用法是关联的另一个例子。「exemplar 就是与 histogram 里每个 bucket 关联的 trace ID，」Wilkie 说。「于是你能看到是什么导致了高延迟，并直接跳到那条追踪。」

「我喜欢 OpenTelemetry 是开源的，」Wilkie 补充道。「我其实不知道有哪个服务端的开源系统实现了这个工作流。如果我错了，来找我。」（他的 Twitter 是 [@tom_wilkie](https://twitter.com/tom_wilkie)！）

> 💡 **译注**：exemplar 之所以被称为「支柱之间的桥」，是因为它让一个**聚合**指标（比如 `http_request_duration_seconds_bucket` 里 `le="1.0"` 那个桶）带上一两个具体的**样本**标识——通常是 trace ID。指标告诉你「这个桶里有 3000 个请求」，exemplar 告诉你「其中这一个请求的完整链路在 Tempo/Jaeger 里长什么样」。没有它，你在指标上看到一个尖峰只能凭时间戳去追踪系统里碰运气找对应请求；有了它，从「哪一段时间慢」到「具体哪个请求慢、慢在哪一跳」是一次点击。这也是 OpenTelemetry 把 exemplar 写进指标数据模型、Prometheus 后来在原生直方图上支持 exemplar 的原因。

## 预测二：新信号与新分析

你的可观测性工具箱不一定只有三根支柱。

Branczyk 分享了一个「第四支柱」可能长什么样的例子，因为「真正推动我们前进的是信号与分析」。

*（图：信号幻灯片 1）*

上图是用 Prometheus 画出的一张内存曲线。它显示了内存使用随时间的变化，中间内存有一次突然下跌。然后出现一条颜色不同的新线。在 Prometheus 里这意味着它是一个不同的时间序列，但我们其实在看同一个 workload。

「我们在这张图上看到的其实是我们所说的 OOM kill——应用分配了太多内存，于是当前这套机制说『到此为止，我要杀掉这个进程继续走』，」Branczyk 解释道。「我们现有的系统能展示这些随时间变化的数据用量，我们的日志也能告诉我们 OOM 发生了。」

但对应用开发者来说，他们需要更多信息才知道怎么修。「我们想要的是内存使用达到最高那一刻的内存 profile，这样我们就知道该修代码里的哪一部分，」Branczyk 说。

想象有这样一个类似 Prometheus 的系统，定期对应用采集内存 profile，本质上是在造一条 profile 的时间序列。「那么如果我们每 10 秒或每 15 秒对正在 OOM 的应用采一次内存 profile，也许我们真能搞清楚是什么导致了这次具体的事故，」Branczyk 说。

Google 在这个题目上发过一些白皮书，也有一些商业系统在做这件事，但开源世界里一直没有方案——直到现在。Branczyk 在 GitHub 上开了一个新项目叫 [Conprof](https://github.com/conprof/conprof)。（「它代表 continuous profiling，因为我不是个很有想象力的人，」他开玩笑说。）

但时间序列化的 profiling 为什么会比只看普通的内存 profile 更有用？

*（图：信号幻灯片 2）*

上图是一份 Pprof profile，也就是 Go runtime 提供给开发者用来分析运行中系统的东西。

「结果我在准备这些幻灯片的时候，在 Conprof 里发现了一处内存泄漏，」Branczyk 承认。「但如果 Conprof 能告诉我 Conprof 里到底是哪一部分在漏内存呢？所以如果我们把所有这些随时间变化的数据建模成时间序列，并且连续地看两份内存 profile，Conprof 就能找出哪些部分随时间分配了更多内存却没有释放。那很可能就是我们要修的东西。」

「我认为我们会看到多得多的信号与分析，」Branczyk 总结道。「我只给你们看了一个例子，但我认为外面还有非常多东西可探索。」

## 预测三：无索引日志聚合的兴起

在过去半年到一年里，围绕日志聚合的情绪是有共鸣的。「很多人一直在说类似这样的话：『就给我日志文件，让我 grep 就行』，」Wilkie 说。

「Splunk 和 Elasticsearch 这类系统给了我们极强的能力去搜索和分析日志，但所有这些能力都伴随着大量的……我不说责任。它伴随着大量的复杂性与开销，」Wilkie 说。

在 Splunk 和 Elasticsearch 之前，日志就是磁盘上的文件，可能放在一台中心服务器上，直接 grep 就行。「我认为我们开始看到人们对更简单的无索引日志聚合系统的需求，」Wilkie 说。「实际上就是一切旧的又变新了。」

在这里 Wilkie 给了三个例子（「再说一次，三是个非常有美感的数字，」他开玩笑说）说明这件事怎么做：

*（图：日志幻灯片）*

**1. OK Log** Peter Bourgon 在一年多前启动了 [OK Log](https://github.com/oklog/oklog)，但「不幸的是它已经停止维护了，」Wilkie 说。「不过它在把 grep 分布到一组机器上、让你基本上能靠暴力扫过自己的日志这方面，有一些非常好的想法。它让运维容易得多、运行也便宜得多。」

**2. kubectl logs**「我觉得如果我们眯起眼看，可以把它当作一个日志聚合系统，」Wilkie 说。在 `kubectl logs` 里，有一个查询日志的中心位置，而它用分布式的方式存储日志。

「对我来说，kube logs 真正缺的是能拿到那些已经不存在的 pod 的日志——也就是消失了的、OOM 了的、或者失败的 pod，尤其是在滚动升级期间，」Wilkie 说。

**3. Grafana Loki** 正是上面这个问题促使 Wilkie 开发了 Loki，这个无索引日志聚合系统被 Grafana Labs 设计成[易于运行、易于扩展](https://grafana.com/blog/2019/04/15/how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths/?pg=grafana-labs-at-kubecon-what-is-the-future-of-observability&plcmt=in-text)。

「它不带 Elasticsearch 那种能力，」Wilkie 说。「你不会用 Loki 做业务分析。但 Loki 真正的位置是你的开发者排障场景。」

「我非常希望在 2019 和 2020 年，我们能看到这类无索引、面向开发者的日志聚合系统兴起，」Wilkie 总结道。「而且我希望这意味着，作为开发者，我不会再被告知别再打那么多日志了。」

## 你可以怎么参与

「所有这些的总主题是：不要把它留给 Tom 和我。不要把它留给现有的实践者，」Branczyk 说。「这是一个社区项目。可观测性不是几个人创造的。它是那些在排障时缺少工具的人创造的。」

所以下次你在排障时，想一想「你在看什么数据、你在做什么来定位问题、我们能不能用系统化的方式来做这件事？」Branczyk 说。「希望结果是，我们会有更多可靠的系统。」

Wilkie 说，在整个社区的帮助下，「如果运气好，一两年后我们回头看这场演讲，也许三个预测能中一个。」

## 总结

- 三支柱是入门框架而不是终点：判断标准应该落在「排障时是否还需要人工在系统之间翻译上下文」，而不是「三种数据我是否都有」。
- 关联的技术前提是**共享元数据**：Loki 复用 Prometheus 服务发现的 label、exemplar 把 trace ID 挂到指标桶上，做的都是同一件事——让两个系统对「这是什么对象」有共识。
- 新信号的典型来源是「现有信号答不出的问题」：指标能证明 OOM 发生过，却答不出「该改哪行代码」，于是需要带时间维度的 profile。
- 无索引日志聚合的边界很明确：面向开发者排障，不做业务分析；换来的是成本与可运维性，失去的是复杂检索。
- 容易踩的坑：把「把数据都收集起来」等同于「可观测」，结果三套系统各自为政，事故时仍然靠人肉对齐时间戳与主机名。
- 演讲结尾的判断很克制——三个预测能中一个就算不错；但「拆墙」和「新信号」两条在随后几年确实成了产品主线。
