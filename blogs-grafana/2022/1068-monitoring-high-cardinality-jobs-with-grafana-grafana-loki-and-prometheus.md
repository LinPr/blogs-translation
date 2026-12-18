# 用 Grafana、Grafana Loki 和 Prometheus 监控高基数作业

> 原文标题：Monitoring high cardinality jobs with Grafana, Grafana Loki, and Prometheus
> 原文链接：https://grafana.com/blog/monitoring-high-cardinality-jobs-with-grafana-grafana-loki-and-prometheus/
> 发布日期：2022-12-03

---

## 核心要点

- 作业运行（job run）天生高基数：短命、每次一个新的 job id，直接写进 Prometheus 会把时间序列打爆，而「这次跑成没成、灌了哪些表」的信息只存在于日志里。
- 把 Loki 接进已有的 Prometheus + Grafana 之后，流式装载的数据新鲜度 SLA 稳定在 15 分钟一轮，装载周期从 20 分钟压到 6 分钟以内，云的支撑成本降了 40%。
- 关键机制是「同一套 label、两份数据」：低基数指标进 Prometheus，高基数 payload（job id、表名）以 JSON 形式进 Loki，再用 Loki recording rules 把聚合结果回灌 Prometheus。
- 自研的 `job_exporter` 是一个 Go 二进制，由 Source / Store / Exporter / Logger 四个 YAML 可配置部件组成，已支持 Databricks、原生 Spark、Azure Data Factory、SpringXD、Informatica PowerCenter。
- 静态集群分配造成的资源浪费，用一个预测资源需求的 ML 模型来缓解；试点阶段已预估再省 30%。

## 导读

这是一篇来自一线的实施记录：作者为一家财富 100 强的生命科学公司做了十几年可观测性，用 Grafana + Prometheus 管着一个 3000 多节点的数据湖。真正让他受益的不是某个新面板，而是一个判断——Loki 和 Prometheus 不该当成两套独立系统，而是一对互相补位的组合。文章给了两个用例（作业性能监控、云成本优化），一条可复用的架构（四条信息流 + 一个带 label 关联的 exporter），以及若干个真实数字。读完你可以照着这套结构，给自己的短命任务补上「看得见内部」的能力。

---

*Ricardo Liberato 是一位顾问，用 Grafana 生态为客户构建方案，把问题从数据中心一路带到业务领域。可以通过* *<http://liberato.pt>* *联系他。*

从 2006 年起，我就在为一家财富 100 强的生命科学公司做咨询，构建越来越强的可观测性方案。我们最初是自研，在 Grafana 3 时代迁到了 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 和 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)。这家公司的数据湖有 3000 多个节点，承载它的数据与负载基础设施，而我们用 Grafana 监控它已经愉快地用了六年。

在这篇文章里，我想分享我用 Grafana、Prometheus、[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 以及自研 exporter 的经验，讲讲我们如何利用 Loki 与 Prometheus 之间深层的协同效应来监控高基数作业。

但先让我从「我们怎么走到这里」说起。

2018 年 [Grafana Loki 项目公布](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/?pg=monitoring-high-cardinality-jobs-with-grafana-grafana-loki-and-prometheus&plcmt=in-text) 时，我们看到可以用它越过基础设施监控、开始往作业内部看，去提取作业执行的性能信息。这件事光靠指标是做不到的，原因有两个：作业运行是短命的，会造成时间序列数量的爆炸（高基数会随着时间毁掉 Prometheus 的性能）；而「这次作业执行完成了什么」这类信息只存在于日志里。

把 [Grafana Loki](https://grafana.com/docs/loki/latest/?pg=blog&plcmt=body-txt) 加进我们已有的 Grafana + Prometheus 监控之后，我们就能监控作业的真实性能，从而知道哪些表被装载了、流式装载的装载周期完成了多少次。这让我们把装载的周期时间从 20 分钟降到了 6 分钟以内。把指标和日志信息结合起来，我们得以深入理解计算和内存在哪里被高效利用、又在哪里被浪费。这释放出了支撑这些流式作业的云基础设施成本的 **40%** 节省。

下面我会深入讲这两个用例，也会重点介绍我们构建的 `job_exporter`——它利用 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 与 Loki 之间的共生关系，打破了高基数这道墙。

## 数据装载的技术栈

作为背景：我们的数据湖由 200 多个企业资源计划（ERP）系统和许多自研数据库供给。数据湖由近实时的流式作业和每夜的批处理共同更新，具体用哪种取决于数据的关键程度。涉及的技术包括 Informatica、Kafka、SpringXD、Databricks、Azure Data Factory、Spark 和 Pivotal Gemfire。

这套基础设施上跑着三类装载：

1. 增量装载，每四小时调度一次，承载的是不需要实时更新的参考数据
2. 流式装载，持续运行，装载运营信息，其 SLA 是数据在 ERP 中产生后 15 分钟内必须到达数据湖
3. 机器学习作业，同样在 Databricks 上，为数据湖里的信息补充洞察

## 用例一：作业性能监控

监控作业是业务关键，因为这是几百个 ERP 的数据既能供分析、又能供构建在数据湖之上的现代应用使用的唯一途径。

要有效监控作业，我们需要知道：

- 现在和历史上都在跑什么？
- 它们在云基础设施上占用了多少资源？
- 装载进来的信息有多新鲜？
- 这些信息来自哪个 ERP？
- 哪些表正在被装载，各装载了多少行？

我们把主 Grafana 看板配置成能在一屏内看到几十个作业的全部这些信息。

主看板分成四块：黄色高亮的面板展示集群与作业状态；橙色面板是作业性能数据；蓝色是 ERP 分布；紫色描边的面板则用来观察这个环境里有多少节点在活动（原文此处为看板截图，抓取时未保留，下面按这四块分别说明）。

### 集群性能

在 Clusters 面板（黄色描边）里，我们对比来自 Job Controller（Databricks API）的响应与 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt) 从作业侧采集到的信息。我们比对 **Expected** 与 **Found** 两列，集群不健康时据此告警。右下角的面板用堆叠图展示同样的信息，它与我们任意时刻在计算上花多少钱有直接相关性。

### 作业性能

在橙色高亮区域，我们监控装载作业自身的性能——具体来说是超过三分钟的 merge。你能看到原始日志行，它们通过 Loki recording rules 被聚合成 Prometheus 指标，同时仍然可以在 Loki 里查看原文。

我们发现 Grafana 有一项独特能力：把原始数据与聚合结果在 metrics 和 logs 之间做关联，这极其强大，我们在方案的多个部分都用上了它。

处理节点每分钟会写出几十 MB 的日志，其中有一些行会告诉我们某个流式作业完成了一轮循环。我们对每条流有 15 分钟一轮的强 SLA，而在这个看板里我们既能看当前与历史表现，也能生成告警。

我们用 Loki 的 recording rules 把这些信息捕获进 Prometheus，既用于快速展示，也用于趋势分析。我们发现这些规则极其有用：它让「在日志信息上做时间序列计算」成为可能，而这是纯日志方案做不到的（或者至少慢得离谱）。

为了监控表与 ERP 分布，我们另做了下钻看板，先聚合信息，同时允许我们过滤到只看到一个项目、甚至一张特定的表。

有了这两个看板，我们不仅能掌控运行，还能把洞察反馈给开发团队，让他们依据真实的生产表现去调优装载。六个月内我们把周期时间缩短了三倍以上，提升了用于决策的数据新鲜度。同时，我们还能针对任何数据源的变慢或连接问题告警。

## 用例二：为云上作业降本

当你跑着几百个节点时，云计算资源很快就堆起来了。要避免成本失控，你得找出两类机会之一：调优装载以更好地利用分配给它的资源，或者削减不必要的资源分配。

下面你能看到一个流式作业的心跳，它把来自 Prometheus 的 CPU 与内存信息，连同从 Loki 采集的 merge 时间戳，全部画在同一张图上。在这个面板里，我们还监控整体的 CPU 使用趋势。

借助 Grafana 富可视化提供的洞察，我们帮助开发团队聚焦优化方向，在达成 SLA 的同时把成本降低了 40%。

我们还发现，静态的集群分配会造成资源浪费。于是我们训练了一个机器学习模型来预测所需资源，据此扩缩我们使用的集群。这项目前在试点，已预估能再带来 30% 的节省。

## 方案概览

我们的作业监控之旅，始于为 Databricks 和 Azure Data Factory 各做一套一次性方案。从这两次实现中学到的东西——以及需要扩展到更多平台这件事——推动我们构建了一个通用的 `job_exporter`，它易于扩展，支持：

- Databricks
- 原生 Spark
- Azure Data Factory
- SpringXD
- Informatica PowerCenter

这套抽象基于下面这条数据流，把 Job Control Engine 换成上面任意一种即可。

我们有四条信息流，通过 Grafana 里的 label 与 Prometheus 和 Loki 无缝整合。

![四条信息流的结构：低基数的执行状态与资源指标进 Prometheus，高基数的状态变更与执行日志进 Loki，两侧共用同一套 label，才能在同一个面板里对齐同一次作业执行。](/images/posts/grafana/1068-monitoring-high-cardinality-jobs-with-grafana-grafana-loki-and-prometheus/01-four-flows.svg)

在 Prometheus 里，我们存两条流：

- 当前作业执行状态信息，存在 Prometheus 指标里（刻意避开 job id、表名这类高基数项）
- 由 Grafana Agent 和 jmx exporter 采集的指标

在 Loki 里，我们把信息拆成两条主要日志流：

- 状态日志流（包含高基数指标，以及关于该次作业执行的所有信息的 JSON payload）
- 作业执行日志流（用 Grafana Agent 内置的 Promtail 给关键执行行打标）

四条流全部通过标识「来自哪次作业执行」的 label 无缝整合。

## job_exporter 内部

job exporter 是一个高度调优过的 Go 二进制，可以在运行时通过 YAML 配置它以支持上面任意一种系统。它也能很容易地扩展到支持更多作业控制引擎。

`job_exporter` 从 API 或数据库读取作业的当前状态，把低基数数据写入 Prometheus。同时，它还会检测状态变更，用同一套 label 把变更写入 Loki 的日志。伴随状态变更，我们把完整的 payload 信息写进日志、由 Loki 采集。这些数据如果写进 Prometheus 会造成基数爆炸，但在 Loki 里却依然轻松可查。

这个 exporter 由以下几个可动态配置的 actor 组成，启动时通过 YAML 文件配置：

- **Exporter：** 一个 Prometheus exporter，实现 probe 与 metrics 端点
- **Store：** 一个内存缓存，让我们在将要超出 API 配额时避免调用数据源
- **Logger：** 把变更写成 JSON 日志，包含发现的完整 payload
- **Source：** 具名数据源，实现各作业引擎特定的数据采集，并映射到通用框架

下图展示了这些 actor 之间的交互：

![job_exporter 的四个可配置部件：Source 适配各作业引擎并映射到通用模型，Store 挡住超配额的重复调用，Exporter 暴露 probe 与 metrics 端点，Logger 把每次状态变更的完整 payload 旁路写进 Loki。](/images/posts/grafana/1068-monitoring-high-cardinality-jobs-with-grafana-grafana-loki-and-prometheus/02-exporter-actors.svg)

> 💡 **译注**：这里说的 actor 不是 Akka 那种并发模型，而是「可独立配置的组件角色」。真正值得注意的设计是 **Store 与 Logger 的分工**：Store 把「最近一次读到的状态」留在内存里，既省 API 调用，又让 Exporter 每次被抓取时不必回源；Logger 则只记录**变化**（mutation），把完整 payload 旁路到 Loki。于是 Prometheus 侧看到的永远是一组稳定、低基数的时间序列，而 Loki 侧保留的是完整历史——这正是「同一份状态、两种存储」得以成立的原因。

## 结论

实现我描述的两个用例让我们认识到：Grafana Loki 和 Prometheus 如果不当作彼此独立的组件，而是当作一对互相加强的搭档，威力要大得多。把它们一起用，让我们构建出的方案远远超出了单用任何一个所能达到的程度。

我希望这能启发你去寻找：打破高基数这道墙之后，你还能做成什么。

*想和社区分享你的 Grafana 故事和看板？给我们写封邮件：* *[stories@grafana.com](mailto:stories@grafana.com)**。*

---

## 总结

- **高基数不是「要躲的敌人」，而是「该换存储的信号」。** 同一个字段（job id、表名）在 Prometheus 里是毒药，在 Loki 里只是日志的一部分；判断标准应该看它是否需要被聚合、被长期趋势化，而不是看它「是不是一个数值」。
- **Loki recording rules 是这套方案的枢纽。** 它让日志里的文本事件变成可做时间序列计算的数据，从而在「原始日志可查」和「聚合指标可告警」之间不用二选一。
- **label 是唯一的连接件。** 四条流能合成一个看板，靠的不是统一存储，而是两侧使用同一组标识作业执行的 label。设计这套 label 的稳定性，比设计面板更重要。
- **数字背后是流程改变。** 周期时间从 20 分钟到 6 分钟以内、成本降 40%，这些成果来自把生产表现反馈给开发团队去调优，而不只是多装了几个 Grafana 面板。
- **代价与边界**：这套方案要求自研并维护一个 exporter，还要为每个作业引擎写 Source 适配；如果作业量不大、或者引擎本身已提供足够的原生指标，投入产出比未必划算。另外 ML 扩缩容仍处于试点，30% 是预估值而非既成事实。

一句话概括：把指标留给 Prometheus、把 payload 留给 Loki、用 label 把两边缝起来，短命高基数作业的内部就变得可见了。
