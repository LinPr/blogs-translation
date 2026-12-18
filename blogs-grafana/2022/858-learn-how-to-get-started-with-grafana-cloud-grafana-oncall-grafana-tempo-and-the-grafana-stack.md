# 从 Grafana Cloud、Grafana OnCall、Grafana Tempo 到整套 Grafana Stack，这些入门课别错过

> 原文标题：Learn how to get started with Grafana Cloud, Grafana OnCall, Grafana Tempo, and the Grafana Stack
> 原文链接：https://grafana.com/blog/learn-how-to-get-started-with-grafana-cloud-grafana-oncall-grafana-tempo-and-the-grafana-stack/
> 发布日期：2022-02-15

---

## 核心要点

- 2022 年 2 月共四场免费网络研讨会，主题分别是 Grafana Cloud 全景、Grafana Tempo 分布式追踪（EMEA 时区场）、Grafana OnCall 与 Grafana Stack 的信号关联。
- Grafana Cloud 场在 2 月 17 日 17:30 UTC，由 James Williams 演示如何把数据送进 Cloud，并讲 synthetic monitoring 与 Datadog/Dynatrace 等外部数据源接入。
- Tempo 场在 2 月 23 日 09:00 UTC（CET 10:00），由 Willie Engelbrecht 讲如何用 logs 与 Prometheus exemplars 从指标/日志跳到具体 trace。
- OnCall 场同一天 17:30 UTC，由 Matvey Kukuy 讲告警源接入（Alertmanager、Zabbix、New Relic、Datadog）与告警分组、渲染调优；OnCall 此时已 GA，所有 Grafana Cloud 免费与付费套餐都包含。
- 最后一场 2 月 24 日 17:30 UTC，Blake Fernandez 讲如何在 Grafana 里把 metrics、logs、traces 关联起来以缩短 MTTR。

## 导读

这是一则 2 月系列研讨会的预告：四场直播分别覆盖 Grafana Cloud、Tempo、OnCall 与整套 Stack，节奏是「先看托管平台能替你省掉什么，再看追踪怎么定位问题，然后是 on-call 流程，最后把三种信号关联起来」。它透露的信息比一般活动预告多一点：OnCall 已经正式 GA 并进入所有免费套餐，Tempo 主打「不依赖 Elasticsearch/Cassandra 也能撑住海量 trace」，而 exemplar 正是把指标与 trace 连起来的那根线。想快速判断该从哪场听起，看本文的场次与主讲人即可。

---

你的 metrics、logs 和 traces 在你现在的观测方案里是不是有点「欲擒故纵」？是不是觉得值班消息总是已读不回？看板上各数据源之间的那张热力图，是不是正在熄灭？

作为献给社区的情人节礼物，Grafana Labs 在整个二月举办免费网络研讨会，帮你爱上可观测性、值班管理与分布式追踪——无论你和现有栈已经是老夫老妻，还是刚把脚趾探进数据可视化这池水。

我们的工程师和专家会带你过一遍基础与最佳实践，覆盖 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)（全托管的观测栈）、[Grafana OnCall](https://grafana.com/products/oncall/?pg=blog&plcmt=body-txt)（易用、开发者优先的值班管理工具）、做 traces 的 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)，以及由 Grafana、Prometheus、[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 和 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 组成的 [Grafana Stack](https://grafana.com/products/enterprise/?pg=blog&plcmt=body-txt)。

到最后，你和所有监控工具之间的关系会升一个段位，你对可观测性策略的投入也会比以往更坚定。

![Grafana Labs 二月系列网络研讨会](https://a-us.storyblok.com/f/1022730/f02ce4a487/grafana-webinars1.png)

## [Grafana Cloud：深入讲解与演示](https://grafana.com/go/webinar/getting-started-with-metrics-logs-traces-in-grafana-cloud/?pg=blog&plcmt=body-txt)

**2 月 17 日，星期四，太平洋时间 9:30、东部时间 12:30、UTC 17:30**

想减少自行安装、维护、扩缩观测栈带来的开销？那就看看 Grafana Cloud——一个全托管、可组合的观测平台，让你用上最好的开源观测软件（包括 Grafana、Prometheus、Grafana Loki 与 Grafana Tempo），而不必承担这些麻烦。

在「[Getting started with your metrics, logs, and traces in Grafana Cloud](https://grafana.com/go/webinar/getting-started-with-metrics-logs-traces-in-grafana-cloud/?pg=blog&plcmt=body-txt)」这场里，Grafana Labs 的技术专家 James Williams 会现场演示如何从你喜欢的数据源发送数据，并在 Grafana Cloud 里立刻可视化。你还会进一步了解 synthetic monitoring，以及如何把 Datadog、Dynatrace 这类外部来源的数据汇到一起。

[立即注册](https://grafana.com/go/webinar/getting-started-with-metrics-logs-traces-in-grafana-cloud/?pg=blog&plcmt=body-txt)！

## [Grafana Tempo：分布式追踪入门（EMEA 时区）](https://grafana.com/go/webinar/getting-started-with-tracing-and-grafana-tempo-emea/?pg=blog&plcmt=body-txt)

**2 月 23 日，星期三，CET 10:00、UTC 09:00**

[Grafana Tempo](https://grafana.com/blog/2022/01/25/grafana-tempo-1.3-released-backend-datastore-search-auto-forget-compactors-and-more/?pg=learn-how-to-get-started-with-grafana-cloud-grafana-oncall-grafana-tempo-and-the-grafana-stack&plcmt=in-text) 是一个高吞吐的分布式追踪后端，能在不需要一套难伺候的 Elasticsearch 或 Cassandra 集群的前提下提供惊人的规模。在「[Getting started with tracing and Grafana Tempo](https://grafana.com/go/webinar/getting-started-with-tracing-and-grafana-tempo-emea/?pg=blog&plcmt=body-txt)」这场研讨会里，Grafana Labs 的技术专家 Willie Engelbrecht 会带你把 Tempo 运维的基础过一遍，并解释 Tempo 为什么能以极低成本撑起海量规模。

随后我们会用一个已插桩的应用，演示如何用日志与 Prometheus exemplars 在 Grafana Tempo 里高效找到 trace。你还能抢先了解 Grafana 与 Prometheus 在 exemplar 支持上的后续计划。

[立即注册](https://grafana.com/go/webinar/getting-started-with-tracing-and-grafana-tempo-emea/?pg=blog&plcmt=body-txt)！

## [Grafana OnCall 介绍：改进值班管理与故障处置](https://grafana.com/go/webinar/getting-started-with-grafana-oncall/?pg=blog&plcmt=body-txt)

**2 月 23 日，星期三，太平洋时间 9:30、东部时间 12:30、UTC 17:30**

Grafana OnCall——它现在已经[正式 GA](https://grafana.com/blog/2022/02/02/grafana-oncall-is-now-generally-available-on-grafana-cloud-with-a-generous-free-tier/?pg=learn-how-to-get-started-with-grafana-cloud-grafana-oncall-grafana-tempo-and-the-grafana-stack&plcmt=in-text)，所有 Grafana Cloud 免费与付费套餐都包含——就是为了帮 DevOps 与 SRE 团队改善值班管理流程、更快处置故障而建的。用 Grafana OnCall，用户可以在 Grafana Cloud UI 里直接创建和管理值班表、自动化升级路径，并从统一视图监控故障响应。

在我们这场实操向的「[Getting started with Grafana OnCall](https://grafana.com/go/webinar/getting-started-with-grafana-oncall/?pg=blog&plcmt=body-txt)」里，Grafana Labs 高级工程经理 Matvey Kukuy 会带你把初始配置走一遍，并演示如何把 Grafana OnCall 与 Alertmanager、Zabbix、New Relic、Datadog 等告警源接起来。他还会讨论如何建立高效的值班管理流程，并深入讲怎么调优工具内的告警分组与渲染，以避免告警风暴。

[立即注册](https://grafana.com/go/webinar/getting-started-with-grafana-oncall/?pg=blog&plcmt=body-txt)！

## [Grafana Stack：如何关联 metrics、logs 与 traces](https://grafana.com/go/webinar/correlate-your-metrics-logs-and-traces-with-the-grafana-stack/?pg=blog&plcmt=body-txt)

**2 月 24 日，星期四，太平洋时间 9:30、东部时间 12:30、UTC 17:30**

在 Grafana Labs，我们相信用户应当有自由去使用自己熟悉并喜欢的工具。在「[Correlate your metrics, logs, and traces with the Grafana Stack](https://grafana.com/go/webinar/correlate-your-metrics-logs-and-traces-with-the-grafana-stack/?pg=blog&plcmt=body-txt)」这场里，Grafana Labs 解决方案工程师 Blake Fernandez 会讲如何从不同数据源采集 metrics、logs 与 traces，并在 Grafana 里把它们放在一起可视化——从而缩短 MTTR，把时间和精力集中在对业务影响最大的项目上。

[立即注册](https://grafana.com/go/webinar/correlate-your-metrics-logs-and-traces-with-the-grafana-stack/?pg=blog&plcmt=body-txt)！

> 💡 **译注**：为什么 Tempo 能「不要 Elasticsearch 或 Cassandra」还撑住海量 trace？关键在于它把索引这件事基本去掉了：Tempo 只按 trace ID 建索引，原始 trace 数据编组成 block 后直接落到对象存储（S3、GCS、Azure Blob 都行），查一次 trace 是「按 ID 找到 block、解出那一条」，成本是常量级的。代价是**按标签搜索很贵**——这正是 Tempo 1.3 要加后端数据存储搜索、以及本文要讲「用 logs 与 exemplars 反查 trace」的原因：你先在指标或日志里看到一个 ID，再拿它去 Tempo 取整条链路，而不是在 Tempo 里大海捞针。

*想看我们所有的[网络研讨会与可点播的大会视频](https://grafana.com/videos/?pg=blog&plcmt=body-txt)，这里有深度演示、深入讨论、实用问答等等！*

## 总结

- **场次不冲突，但要看清时区**：2 月 23 日有两场——Tempo 场按 EMEA 时区（UTC 09:00）开，OnCall 场按美西时区（UTC 17:30）开，同一物理日里相隔八小时。
- **四场是递进关系而非并列**：Cloud 讲「不用自己运维」，Tempo 讲「追踪怎么查」，OnCall 讲「出问题怎么叫醒人」，Stack 场才把它们串成一条工作流。
- **值得注意的版本事实**：OnCall 在 2022 年 2 月已 GA 且免费套餐可用；Tempo 的卖点是不用维护搜索集群，靠对象存储扩容。
- **exemplar 是这一系列里最实用的细节**：它让指标图上直接带出样例 trace ID，把「看到毛刺」和「定位到那条请求」之间的手动步骤省掉。
- 一句话：如果只能听一场，想解决「跨信号排查」就听 2 月 24 日的 Stack 场；想解决「值班被淹没」就听 OnCall 场。
