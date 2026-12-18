# Loki 如何关联指标与日志——以及如何帮你省钱

> 原文标题：How Loki Correlates Metrics and Logs – And Saves You Money
> 原文链接：https://grafana.com/blog/how-loki-correlates-metrics-and-logs-and-saves-you-money/
> 发布日期：2019-05-07

---

## 核心要点

- 排障真正的痛点是「没有一个统一界面」：指标在一个系统、日志在另一个系统，而且不同团队往往各用一套工具（有人用 Splunk，有人用 ElasticSearch）。
- Loki 的开发围绕三个目标：比现有方案（SaaS 或其他）更便宜、运维简单、能把日志与其他可观测性数据关联起来。
- 便宜的关键是**不做日志正文的倒排索引**：Loki 只索引服务发现拿到的 label，内部有 PB 级日志时索引不到日志数据体积的 1%；而全文索引方案通常要让需要存储的数据翻倍。
- Loki 复刻 Prometheus 的模式：Prometheus 靠服务发现知道服务在哪并拉取指标，Promtail 靠同样的服务发现抓取日志流，因此自动带上 `job`、集群等元数据 label。
- 定位很明确：Loki 是**事故调查**工具，不打算取代 Splunk / ELK 做分析或 BI；也不建议用任何工具从日志查询里生成时序数据。
- 关联发生在 Grafana Explore 里：在指标侧锁定某个 `instance` label，切到 Loki 数据源就能看到同一个实例的日志，还能再叠加正则过滤。

## 导读

这篇是 Callum Styan 在 DevOpsdays Vancouver 演讲的整理稿，回答的是「日志系统为什么普遍又贵又难用，Loki 凭什么不一样」。答案有两条：一是不给日志正文建倒排索引，只索引 label，把成本压到对象存储上；二是沿用 Prometheus 的服务发现模型，让日志天然带上和指标一致的 label，从而能在同一个界面里互相跳转。文章后半段用一个 99 分位延迟告警的完整案例走了一遍关联流程。读完你能判断自己的场景适不适合 Loki——它是排障工具，不是分析平台。

---

这个场景太熟悉了：告警响了。你去看指标和 dashboard，试图找出原因以及事故究竟从什么时候开始（而不是告警什么时候触发）。然后你还得去另一个地方看日志，因为最终你需要更多数据。

“这里最主要的问题是，你没有单一的 UI，”Grafana Labs 软件工程师 Callum Styan 在[温哥华](https://www.devopsdays.org/events/2019-vancouver/welcome/)的 [Devopsdays](https://www.devopsdays.org/) 上解释。“你得满世界跳来跳去，才能找到你真正想要的数据。”

让这个本已复杂的过程更麻烦的是，管理数据的方式往往还分属好几个跨职能团队。“在多数组织里，同一件事大概都有多个工具。一个团队可能用 Splunk，另一个用 ElasticSearch，”Styan 说。

说到在临时性（ephemeral）环境里取日志，“我们当中有些人是基础设施工程师，但你们的应用工程师可能并不知道该怎么取，”Styan 说。“如果他们想 grep，却不知道该去哪里拿日志，那怎么办？”

用现有的日志聚合方案，“哪怕只是想找到我关心的那个服务的日志，都很痛苦，”Styan 说。“我真宁愿把日志或日志文件丢到标准输出，然后直接 grep。”

所以，在开发 [Loki](https://grafana.com/loki?pg=how-loki-correlates-metrics-and-logs-and-saves-you-money&plcmt=in-text) —— 一个[服务](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/?pg=how-loki-correlates-metrics-and-logs-and-saves-you-money&plcmt=in-text)，它原生在 Grafana 里优化日志的搜索、聚合与探索 —— 时，Grafana Labs 团队聚焦三个关键目标：

**1. 比现有方案更便宜。**

“我们想让它比其他方案便宜——不管是不是 SaaS，”Styan 说。

Loki 不像其他聚合系统那样为全部日志内容维护倒排索引，那些系统最终会让需要存储的数据量翻倍。“我们只索引从服务发现拿到的数据，”Styan 解释。“在 Loki 内部我们有 PB 级的数据，而索引不到日志数据体积的百分之一。”

**2. 运维简单。**

“我们是要把它当服务来跑的，所以我们在意运维，”Styan 说。团队决意同时吸收[微服务与单体两种形态](https://grafana.com/blog/2019/04/15/how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths/?pg=how-loki-correlates-metrics-and-logs-and-saves-you-money&plcmt=in-text)的长处，无论你是在裸金属上跑单进程，还是在超大规模下跑微服务。

“在内部，我们把基于 Cortex 的 Loki 作为一组微服务来跑，”Styan 说。“这些微服务让系统支持多租户和水平扩展。比如其中有负责分片与副本的服务，有负责写入的、负责查询的，等等。”

**3. 更容易找到想要的信息，并与其他可观测性数据关联。**

“我们希望日志数据能和其他可观测性数据轻松关联，”Styan 说。

Loki 的工作方式类似于 [Prometheus](https://grafana.com/docs/features/datasources/prometheus/?pg=how-loki-correlates-metrics-and-logs-and-saves-you-money&plcmt=in-text)，那是一个拉取式的指标与监控系统。Prometheus 通过服务发现知道你的服务跑在哪里，然后抓取指标。因为它用的是你的服务发现，所以它能附上元数据 label，比如 Kubernetes 的 job 名，或 consul/nomad 集群。

在 Loki 里，agent Promtail 跑在每个节点上，同样通过服务发现去抓取你想存的那些日志流。例如，它可以抓取节点上每个 Kubernetes pod 的标准输出流。然后你可以用 Grafana Explore 做临时查询，在同一处查看指标和日志。

但要提醒一句：Loki 被设计为事故调查工具。“如果你是要做分析或商业智能，我们并不打算取代 Splunk 或 ELK 这类东西，”Styan 说。虽然我们计划让 Loki 解析结构化日志以提取更多 label，但我们不建议用任何工具从日志查询中生成时序数据。

「不用倒排索引」到底省在哪，可以用下面这组对比看清楚：

![索引策略决定了成本结构：全文倒排把成本压到写入与存储上，Loki 只索引 label，把大部分字节以压缩块的形式放到廉价对象存储。](/images/posts/grafana/185-how-loki-correlates-metrics-and-logs-and-saves-you-money/01-compare.svg)

下面是一个 99 分位延迟告警的示例调查过程，可以看到 Loki 关联指标与日志有多容易：

这是一张按分位拆分的请求延迟图。长尾延迟相对较高。而且不管是什么造成了延迟尖峰，它大约在 20:20 前后就开始了。

这是一张应用访问数据库的查询图。橙色的尖峰是那些查询返回 500 状态码的数量。我们假设这些 500 会在收到告警的那个服务里引发重试。

这里我们进了 Grafana Explore 做临时查询，一路下钻到应用里数据库部分某个特定实例的错误率。我们要找的是数据库应用的一个特定实例。右上角有个红色箭头指向一个 split 按钮。

这就是你看到的视图——所有数据集中在一处，让日志与指标之间的关联变得容易。我们在指标里要找的那个 `instance` label 被带了过来，于是我们只要选中 Loki 数据源，就能看到与刚才查指标完全对应的日志。

在此基础上，我们还可以对日志数据做基本的正则。例如，当我们只筛出 error 级别的日志时，会看到一些 lock timeout 和 too many open connections，它们很可能就是我们在看的问题的成因。客户端太多，意味着更多客户端在等着拿锁。现在我们可以进代码里修这个问题了。

Promtail 在这条链路里的位置如下图所示——它既是「发现者」，也是「搬运者」：

![Promtail 先用 Kubernetes service discovery 问清有哪些 pod / service，再按发现结果抓取日志流并推给 Loki；Grafana 查询时用的正是同一套 label。](/images/posts/grafana/185-how-loki-correlates-metrics-and-logs-and-saves-you-money/02-fanout.svg)

这里有一张基本的部署示意图。中间那条蓝线是 Promtail 在和 Kubernetes 服务发现通信。红线是 Promtail 从日志流（这里是 pod）采集，绿线是 Promtail 把这些日志发给 Loki。

这里是一个运行着 app1 和 app2 的 Kubernetes 集群。中间那条蓝线是 Promtail 用 K8s SD 询问有哪些 pod 或 service 在跑。右边的红线是 Promtail 从它通过 K8s SD 发现的日志流里采集。绿线是 Promtail 把日志发给 Loki，蓝线是 Grafana 对 Loki 数据源发起查询。

> 💡 **译注**：为什么「只索引 label」能便宜一个数量级，而不是打个折？因为倒排索引的规模与**日志正文的词汇量**成正比，而日志正文是不断新增的：每来一条日志，就要为它出现的每个词维护 posting list，索引体积和日志体积同量级增长，于是「存 1 TB 日志」实际要买 2 TB。Loki 只索引 label（来源于服务发现，取值空间有限且几乎不增长），索引因此小到可以常驻内存，正文则以压缩块的形式落到对象存储——而对象存储的单价通常比块存储低一个数量级。代价是查询必须**先按 label 选出流、再在流内暴力扫描并过滤**，所以 Loki 擅长「我知道大概哪个服务、哪个时间段，去里面找关键字」，不擅长「在全部日志里搜一个罕见的词」。这也是 Styan 强调它是事故调查工具而非分析平台的技术原因。

在 [Github](https://github.com/grafana/loki) 上可以进一步了解 Loki，或看 KubeCon 2018 的这场 [Grafana Labs 演讲](https://www.youtube.com/watch?v=U7C5SpRtK74)。

你也可以在[这里](https://grafana.com/blog/2019/01/02/closer-look-at-grafanas-user-interface-for-loki/?pg=how-loki-correlates-metrics-and-logs-and-saves-you-money&plcmt=in-text)看看 Loki 的界面，并加入 [Slack](http://slack.raintank.io/) 上 #loki 频道的 Loki 社区。

## 总结

- Loki 的成本优势来自一个明确的取舍：不建全文倒排索引，只索引服务发现给出的 label，日志正文压缩后放对象存储；换来的是「搜索必须先缩小流范围」的查询模型。
- 与 Prometheus 共享服务发现模型，是「指标与日志能关联」的根本原因——不是靠事后拼接，而是两边从一开始就用同一套 label 描述同一个目标。
- 关联动作发生在 Grafana Explore：指标侧选中的 `instance` label 会被带到日志侧，因此从「哪个实例的延迟高」到「这个实例在报什么错」只差一次数据源切换。
- 边界要记清：Loki 面向事故调查，不做分析与 BI；官方也不建议从日志查询生成时序数据——那属于指标系统该做的事，反过来做会让成本模型重新失控。
- 实际排障时最有价值的往往是标签之外的过滤：先按 label 定位到流，再用正则挑出 error 级别与 `lock timeout`、`too many open connections` 这类具体报错，才能从「延迟高」走到「该改哪行代码」。
