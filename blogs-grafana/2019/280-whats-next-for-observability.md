# 可观测性的下一步是什么

> 原文标题：What’s Next for Observability
> 原文链接：https://grafana.com/blog/whats-next-for-observability/
> 发布日期：2019-10-22

---

## 核心要点

- 「Metrics + Logs + Tracing 三支柱 = 可观测性」只是一个帮助新人上手的思维模型，不是终点：Tom Wilkie 与 Frederic Branczyk 在 KubeCon EU 的主题演讲中给出三个预测。
- 预测一：支柱之间会打通——Loki 借 Prometheus 服务发现复用标签实现指标与日志无缝切换，Exemplar 把直方图每个 bucket 关联到具体 trace ID。
- 预测二：会出现新信号与新分析方式，持续 profiling 有望成为「第四支柱」——按 10~15 秒采样内存 profile 形成时间序列，能定位 OOM 到底是哪段代码在漏。
- 预测三：无索引日志聚合会复兴——Splunk / Elasticsearch 强大但复杂且昂贵，OK Log、`kubectl logs`、Loki 代表「拿磁盘换索引」的路线。
- Loki 不做业务分析，只服务开发者排障场景；Branczyk 在演讲中说开源领域此前没有持续 profiling 方案，于是自己起了一个 Con Prof。

## 导读

2019 年 5 月的 KubeCon + CloudNativeCon EU 上，Grafana Labs 产品副总裁 Tom Wilkie 与 Red Hat 工程师 Frederic Branczyk 做了一场关于「可观测性之后是什么」的主题演讲。这篇是演讲回顾，核心论点是：三支柱模型只解决了「该采哪几类数据」，没解决「数据之间怎么串起来、还缺什么信号」。文章逐个展开三个预测——支柱互联、新信号（持续 profiling）、无索引日志聚合复兴——并给出各自的现成项目与工作流。读完你能理解 2019 年前后可观测性工具链的分岔口在哪里，以及为什么「无索引」和「持续 profiling」后来都成了主流方向。

---

在业界，关于可观测性长期以来的理论是：一套成功的栈由三个关键部分组成——[指标（metrics）](https://grafana.com/blog/2019/09/19/how-to-get-blazin-fast-promql/?pg=whats-next-for-observability&plcmt=in-text)、[日志（logging）](https://grafana.com/blog/2019/08/12/lokis-path-to-ga-version-0.2.0/?pg=whats-next-for-observability&plcmt=in-text)和[追踪（tracing）](https://grafana.com/blog/2019/09/11/the-future-of-grafanas-ui/?pg=whats-next-for-observability&plcmt=in-text)。

「这是给刚接触可观测性的人用的思维模型，帮他们搞清楚要做好这件事需要落地哪些东西，」Grafana Labs 产品副总裁 [Tom Wilkie](https://grafana.com/author/tom/?pg=whats-next-for-observability&plcmt=in-text) 说。他 5 月在 [KubeCon + CloudNativeCon EU](https://grafana.com/blog/2019/05/31/grafana-labs-at-kubecon-all-the-highlights/?pg=whats-next-for-observability&plcmt=in-text) 上与 Red Hat 软件工程师 [Frederic Branczyk](https://twitter.com/fredbrancz?ref_src=twsrc%5Egoogle%7Ctwcamp%5Eserp%7Ctwgr%5Eauthor) 一起做了一场主题演讲。

「我们手上已经有所有这些数据，我们告诉人们：只要你有指标、有日志、有追踪，可观测性就被你解决了，」Branczyk 补充道。「但我们不这么认为。可观测性还有很多东西要发生。」

下面是那场 [KubeCon 主题演讲](https://youtu.be/MkSdvPdS1oA)的回顾，以及 Wilkie 和 Branczyk 对可观测性在（非常近的）未来会如何演进的判断。

## 三大支柱

先快速过一遍每一根支柱。

*（幻灯片：三大支柱）*

**1. 指标（Metrics）** 通常指时间序列数据，用于观察内存占用、延迟这类趋势。

「[CNCF](https://www.cncf.io/) 在这个领域有一些很不错的项目，」Wilkie 说。「[OpenMetrics](https://openmetrics.io/) 是一种把指标从应用里暴露出来的 exposition 格式，而 [Prometheus](https://prometheus.io/docs/visualization/grafana/) 现在大概已经是 [Kubernetes](https://grafana.com/grafana/plugins/grafana-kubernetes-app?pg=whats-next-for-observability&plcmt=in-text) 及其上应用的既成监控系统。」

> 💡 **译注**：这里说的「exposition 格式」指的是应用通过 HTTP `/metrics` 端点把指标「摆出来」让 Prometheus 抓取的那套文本约定（`# HELP`、`# TYPE`、`metric{label="v"} 1.0`），OpenMetrics 就是把这套约定标准化。之所以强调「暴露」而不是「推送」，是因为 Prometheus 的拉取模型决定了：应用只要能被访问到，Prometheus 就能采到，不需要应用知道监控系统在哪——这也是它后来成为 Kubernetes 事实标准的架构原因。

**2. 日志（Logs）** 日志，或者说事件，是 Kubernetes 里容器输出的东西。CNCF 在这个方向有 [Fluentd](https://grafana.com/grafana/dashboards/3522?pg=whats-next-for-observability&plcmt=in-text)，另外还有基于 SQL 的日志传送方案。

**3. 追踪（Traces）**「这大概是最难用一句话概括的一个，」Wilkie 说。「我把分布式追踪理解为：一个请求在你的应用穿越众多服务的过程中，把它记录下来并可视化的方式。」

这个领域里有 OpenTelemetry，也有 [Jaeger](https://grafana.com/blog/2019/09/09/how-grafana-labs-is-running-jaeger-at-scale-with-prometheus-and-envoy/?pg=whats-next-for-observability&plcmt=in-text)——一个 CNCF 项目，Wilkie 说 Grafana Labs「自己也在用」。

## 预测一：支柱之间的关联会更多

「第一个预测是，不同支柱之间的关联会更多，」Wilkie 说。「我们认为今年就是开始拆墙的一年，我们开始看到联通的（joined-up）工作流。」

三支柱之所以能关联，前提是它们共享同一套元数据：Prometheus 的服务发现产出 `job`、`pod`、`namespace` 这类标签，Loki 直接复用这套标签来标注日志流，Exemplar 则从指标一侧反向指回一条具体的 trace。下图示意这三条关联路径：

![三支柱共用同一套标签作为关联锚点：指标与日志靠 label 对齐，trace 靠 exemplar 从直方图 bucket 跳进来。](/images/posts/grafana/280-whats-next-for-observability/01-correlation.svg)

以下是三个今天就能做到的、提供自动关联的示例工作流与项目：

*（幻灯片：关联）*

**1. Grafana Loki**「第一个系统其实是我自己参与的项目，叫 [Loki](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/?pg=whats-next-for-observability&plcmt=in-text)，」Wilkie 说。他另外还做了一场[单独的 KubeCon 演讲](https://grafana.com/blog/2019/05/23/grafana-labs-at-kubecon-lokis-march-toward-ga/?pg=whats-next-for-observability&plcmt=in-text)，讲这个 Grafana Labs 六个月前开源的日志聚合系统。此后「我们收到了非常好的反响，很多人给了我们很有价值的反馈」。

[Loki](https://grafana.com/oss/loki?pg=whats-next-for-observability&plcmt=in-text) 使用 Prometheus 的服务发现来自动找到集群里的各个 job。然后它把这份服务发现、以及服务发现给出的标签，关联到日志流上，从而保留上下文并[帮你省钱](https://grafana.com/blog/2019/05/06/how-loki-correlates-metrics-and-logs--and-saves-you-money/?pg=whats-next-for-observability&plcmt=in-text)。

「正是这种系统化、一致的元数据，在你的日志和指标之间保持一致，才让两者之间的无缝切换成为可能，」Wilkie 说。

**2. Elasticsearch 与 Zipkin**「[Elasticsearch](https://grafana.com/docs/features/datasources/elasticsearch/?pg=whats-next-for-observability&plcmt=in-text) 大概是目前最流行的日志聚合系统，这一点连我也承认，」Wilkie 说。「而 [Zipkin](https://grafana.com/grafana/dashboards/1598?pg=whats-next-for-observability&plcmt=in-text) 是最早的开源分布式追踪系统。」

在 Kibana——也就是 Elasticsearch 的 UI——里，有个叫 field formatters 的功能，可以让人在追踪和日志之间建超链接。

「Twitter 上有位老兄把自家 Kibana 配好了，用 field formatter 插入一个链接，这样他就能一键跳到自己的 Zipkin trace，」Wilkie 说。「我觉得这真的很酷，我非常期待把这类功能加进 Grafana。」

**3. OpenTelemetry** 不久前，Google 的 OpenCensus 和 CNCF 的 OpenTracing 合并成一个开源项目 [OpenTelemetry](https://thenewstack.io/opentracing-opencensus-merge-into-a-single-new-project-opentelemetry/)，现在由 CNCF 运营。

在 OpenTracing 里，exemplar 的用法是关联的另一个例子。「[Exemplar](https://grafana.com/blog/2019/09/11/the-future-of-grafanas-ui/?pg=whats-next-for-observability&plcmt=in-text) 是关联到直方图每一个 bucket 上的示例 trace ID，」Wilkie 说。「这样你就能看到是什么造成了高延迟，并直接跳到那条 trace。」

「我喜欢 OpenTelemetry 是开源的这一点，」Wilkie 补充道。「不过我确实还不知道有哪个服务端的开源系统真正实现了这个工作流。如果我错了，来找我。」（他的 Twitter 是 [@tom\_wilkie](https://twitter.com/tom_wilkie)！）

> 💡 **译注**：Exemplar（范例）解决的是「聚合指标丢掉了个体信息」这个老问题：直方图的 bucket 只告诉你「有 300 个请求落在 200–300ms 这一档」，但不告诉你具体是哪几个请求。把 trace ID 作为 exemplar 挂在 bucket 上，就等于给聚合数据留了一个指向原始请求的门把手，点进去就能看完整调用链。代价是每个 bucket 要额外存少量样本，所以通常只对延迟这类关键指标开启。

## 预测二：新信号与新分析

你的可观测性工具箱不必只有三根支柱。

「作为人类，我们喜欢数字三。这也许就是为什么我们最终接受了可观测性三支柱的说法。但我们相信还有多得多的数据能帮我们洞察运行中的系统，」Branczyk 说。

问题在于：怎么让这些数据变得有用？答案在元数据里。

「元数据才是让我们既能做所有这些关联、又能构建出单独使用时也有用的系统的关键。而作为一个整体，它能在各种信号之间完成这些出色的关联，」Branczyk 说。

这点很重要，因为「真正推动我们向前的是信号与分析，」Branczyk 说。他分享了一个具体例子，展示可观测性的第四根支柱可能是什么。

*（幻灯片：信号 1）*

上面是一张用 Prometheus 画出来的内存曲线图。它显示内存占用随时间的变化，中间内存有一个突然的下跌，然后出现了一条颜色不同的新线。在 Prometheus 里，这意味着这是一个不同的时间序列，但实际上这里跑的是同一个工作负载。

「我们在这张图里看到的是所谓的 OOM kill——我们的应用分配了太多内存，以至于内核说：『到此为止，我要杀掉这个进程继续往前走』，」Branczyk 解释道。「我们现有的系统能展示这期间所有的数据用量，我们的日志能告诉我们发生了 OOM。」

但对应用开发者来说，他们需要更多信息才知道该怎么修。「我们想要的是：在内存用量达到最高那一刻的一份内存 profile，这样我们就知道该去修代码的哪一部分，」Branczyk 说。

设想有一个类似 Prometheus 的系统，定期对应用做内存 profile，本质上就是生成一条「profile 的时间序列」。「那么如果我们每 10 秒或每 15 秒对那个正在 OOM 的应用采一次内存 profile，也许我们真能搞清楚这次故障到底是什么引起的，」Branczyk 说。

Google 发表过多篇关于这件事的白皮书，也有一些商业软件在做这件事，但开源领域一直没有解决方案——直到现在。Branczyk 在 GitHub 上开了一个新项目 [Con Prof](https://github.com/conprof/conprof)。（「它代表 continuous profiling，因为我这人想象力不太行，」他开玩笑说。）

但时间序列化的 profiling 为什么会比只看一份普通的内存 profile 更有用？

*（幻灯片：信号 2）*

上面是一份 Pprof profile，也就是 Go runtime 提供给开发者分析运行中系统的那个东西。

「结果就在我准备这些幻灯片的时候，我在 Con Prof 里发现了一个内存泄漏，」Branczyk 承认。「但如果 Con Prof 能告诉我 Con Prof 的哪一部分真的在泄漏呢？所以，如果我们把所有这些随时间变化的数据建模成时间序列，然后连续对比两份内存 profile，Con Prof 就能识别出哪些系统随时间分配了更多内存却没有释放。那有可能就是我们要修的地方。」

「我认为我们会看到更多信号和更多分析，」Branczyk 总结道。「我只给你看了一个例子，但我相信外面还有非常多值得探索的东西。」

> 💡 **译注**：持续 profiling（continuous profiling）的采样思路和 Prometheus 的抓取是同构的：不是等人的请求，而是固定间隔自动采一份 CPU/内存快照，并给快照打上时间戳和标签。这样「内存泄漏」就从一次性的快照对比，变成了一条可以查、可以对着指标一起看的曲线。Grafana 后来收购 Pyroscope 做的正是这件事。

## 预测三：无索引日志聚合的兴起

过去半年到一年里，大家对日志聚合的感受是一致的。「很多人一直在说：给我日志文件加 grep 就行了，」Wilkie 说。

「Splunk 和 Elasticsearch 这类系统给了我们极强的日志搜索与分析能力，但所有这些能力都伴随着大量的……我不说『责任』吧，」Wilkie 开玩笑说。「它伴随着大量的复杂性和开销。」

在 Splunk 和 Elasticsearch 之前，日志就是磁盘上的文件，可能放在一台中心服务器上，直接 grep 很容易。「我觉得我们正开始看到对更简单的、无索引日志聚合系统的需求，」Wilkie 说。「实际上是老办法又变成了新办法。」

这里 Wilkie 举了三个例子说明这件事怎么做：

*（幻灯片：日志）*

**1. OK Log** Peter Bourgon 在一年多前启动了这个项目，但「不幸的是它已经停止维护了，」Wilkie 说。「但它关于『把 grep 分布到一群机器上、基本上就是硬扫你的日志』的想法非常棒。它让运维容易得多，运行成本也低得多。」

**2. kubectl logs**「我觉得眯着眼看，我们可以把它当成一个日志聚合系统，」Wilkie 说。`kubectl logs` 里有一个查询日志的中心位置，而它又以分布式的方式存储日志。

「对我来说，kube logs 真正缺的是能拿到那些已经消失的 pod 的日志——也就是在滚动升级过程中消失的、OOM 的或者启动失败的 pod 的日志，」Wilkie 说。

**3. Grafana Loki** 上面这个问题正是 Wilkie 开发 Loki 的原因。Loki 是 Grafana Labs 设计的无索引日志聚合系统，目标是[既好运行又好扩展](https://grafana.com/blog/2019/04/15/how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths/?pg=whats-next-for-observability&plcmt=in-text)。

「它不具备 Elasticsearch 那种能力，」Wilkie 说。「你不会拿 Loki 做业务分析。Loki 真正面向的是开发者排障这个场景。」

「我非常希望看到这类无索引、面向开发者的日志聚合系统兴起，」Wilkie 总结道。「我也希望这意味着，作为一名开发者，我再也不会被告知『别记那么多日志了』。」

## 你能怎么参与

「以上这一切的总主题是：不要把它留给 Tom 和我，不要把它留给现有的从业者，」Branczyk 说。「这是一个社区项目。可观测性不是几个人创造出来的，它是那些在排障时缺少工具的人创造出来的。」

所以下次你在排障的时候，想想「你在看什么数据、你在用什么办法解决你的问题、我们能不能系统地做这件事？」Branczyk 说。「希望结果是我们的系统更可靠。」

Wilkie 说，在整个社区的帮助下，「如果我们运气好，一两年后再看这场演讲，也许三个预测里能中一个。」

## 总结

- 三支柱是入门模型而非终点：它回答「采哪几类数据」，但没回答「数据之间怎么互相指向」，所以第一个预测是关联而非新增数据源。
- 关联的技术前提是共享元数据：Loki 复用 Prometheus 的服务发现与标签，因此日志和指标能用同一套 label 对齐；Exemplar 则是把 trace ID 挂到指标 bucket 上，方向相反但目的一致。
- 持续 profiling 之所以有资格当「第四支柱」，是因为它能回答指标和日志都回答不了的问题——「内存是被哪段代码吃掉的」；采样间隔（10~15 秒）决定了它能定位多短时间窗口内的故障。
- 无索引日志聚合是明确的取舍：放弃全文索引换来低存储成本与低运维复杂度，代价是查询靠暴力扫描，不适合业务分析这类高选择性查询。
- 容易踩的坑：把「三支柱齐了」当成可观测性达标的验收标准——数据齐了但彼此不可跳转，排障时仍然要人肉在三个界面之间拼时间线。
