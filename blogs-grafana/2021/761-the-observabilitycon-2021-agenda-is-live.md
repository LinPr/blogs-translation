# ObservabilityCON 2021 议程正式公布！

> 原文标题：The ObservabilityCON 2021 agenda is live!
> 原文链接：https://grafana.com/blog/the-observabilitycon-2021-agenda-is-live/
> 发布日期：2021-10-07

---

## 核心要点

- ObservabilityCON 2021 于 **11 月 8 日至 10 日**线上举行，三天共 **20 场**演讲，讲者来自全球各地。
- 议题覆盖可观测性驱动开发（observability-driven development）、把 Prometheus 与遗留监控体系打通、IoT SecOps，以及 Grafana 与 Prometheus、Loki、Tempo 的最新特性。
- Grafana Labs 这边有三场重点：回顾过去一年的主题演讲、把 Prometheus 风格告警与 Alertmanager 整合进 Grafana 的端到端工作流，以及 Prometheus / Loki 的动手工作坊。
- 社区案例包括 JPMorgan Chase 用 k6 + Gremlin + Loki/Tempo 做可观测性驱动开发，Vonage 用 k6 + GitHub Actions 把性能测试塞进每次提交。
- 另外两场：用 Telegraf + InfluxDB + Grafana（TIG）栈给智能家居设备做安全指标，以及 Civo 在 Kubernetes 上把 Loki 用到规模化日志。
- 活动免费，需提前注册；工作坊名额有限，报满即止。

## 导读

这是一份会议议程公告，但它顺带给出了 2021 年可观测性实践的一份缩影：哪些公司在用什么组合解决什么问题。三个方向的信号特别清晰——把性能测试左移进 CI（Vonage 的 k6 + GitHub Actions）、把实验性故障注入与链路数据串成反馈回路（JPMorgan Chase 的 k6 + Gremlin + Loki/Tempo）、以及在资源受限的边缘设备上补安全可观测性（TIG 栈做 IoT）。如果你只想知道该不该报名，答案是需要注册且免费；如果你想知道 2021 年下半年的技术风向，这份议程本身就是答案。

---

距离 ObservabilityCON 2021 开幕只剩一个多月，我们很高兴公布这场为期三天的线上活动的[初步议程](https://grafana.com/about/events/observabilitycon/2021/?pg=the-observabilitycon-2021-agenda-is-live&plcmt=in-text#agenda?pg=blog)。今年的会议将在 11 月 8 日至 10 日举行，包含 20 场演讲，讲者来自世界各地。

关于可观测性驱动开发、把 Prometheus 与遗留监控体系桥接、IoT SecOps，以及 Grafana、[Prometheus](https://grafana.com/oss/prometheus/?pg=the-observabilitycon-2021-agenda-is-live&plcmt=in-text)、[Loki](https://grafana.com/oss/loki/?pg=the-observabilitycon-2021-agenda-is-live&plcmt=in-text)、[Tempo](https://grafana.com/oss/tempo/?pg=the-observabilitycon-2021-agenda-is-live&plcmt=in-text) 最新特性与动态的演讲，都不容错过。

我们希望你和我们一样期待！话不多说，下面是你可以期待的内容预览。

## 来自 Grafana Labs 团队

### [主题演讲：可观测性是一段旅程](https://grafana.com/go/observabilitycon/2021/keynote/?pg=blog&plcmt=body-txt)

在 ObservabilityCON 2021 的官方开场中，我们会回顾过去一年，分享来自社区的可观测性成功案例，并带来一些令人兴奋的发布。

### [在 Grafana 的第一块玻璃面板之下统一你的端到端可观测性工作流](https://grafana.com/go/observabilitycon/2021/grafana-observability/?pg=blog&plcmt=body-txt)

在这场演讲中，我们会讨论近期把 Prometheus 风格告警与 Alertmanager 集成进 Grafana 的进展，并分享如何管理这些信号、告警与事件，从而构建高效的故障管理（incident management）工作流。

### [工作坊与培训](https://grafana.com/about/events/observabilitycon/2021/workshops/?pg=blog&plcmt=body-txt)

今年的 ObservabilityCON，我们提供 Prometheus 中级动手培训，以及针对 Prometheus 与 Loki 的工作坊。这些名额很快会被抢完，请务必尽早报名！

## 来自社区

### [JPMorgan Chase 的可观测性驱动开发](https://grafana.com/go/observabilitycon/2021/observability-driven-development-jpmc/?pg=blog&plcmt=body-txt)

开发者是创作者，不是流水线工人。在这场演讲中，JPMorgan Chase 平台工程执行总监 Vinodh Ravi 将演示：如何在一个用 OpenTelemetry 插桩的分布式系统上做实验——用 k6 模拟负载、用 Gremlin 制造混沌场景，然后借助 Loki 与 Tempo 原生的数据关联能力，自动从实验中收集洞察。这些观测结果会被送回团队做进一步分析，从而形成一个反馈回路，有效地把韧性测试左移。结果如何？把数据、反馈与协作结合起来，缩短了发现问题的耗时。

### [用 k6 与 Grafana 把性能测试构建进 CI 流水线](https://grafana.com/go/observabilitycon/2021/performance-testing-vonage/?pg=blog&plcmt=body-txt)

性能测试是构建快速、可靠 Web 服务不可或缺的一环。Vonage 的 QA 架构师 Matthew Churcher 将讨论如何用负载测试工具 k6、Grafana 与 GitHub Actions，在每次提交上跑性能测试。这场演讲说明：把测试加进软件构建流水线可以又快又省，既不用大笔投入，也不必占用所有工程师的时间。

### [IoT 间谍：用 Telegraf、InfluxDB 与 Grafana 做智能设备的安全指标](https://grafana.com/go/observabilitycon/2021/security-metrics-smart-devices/?pg=blog&plcmt=body-txt)

物联网（IoT）设备无处不在，家里、办公室、公共场所都有。然而由于上市节奏快、安全测试资源不足，这些设备往往缺少安全特性。网络自动化工程师 Xenia Mountrouidou 将展示一组基于 IoT 通用特征的新型安全指标，这些特征与安全能力相关；同时展示一套架构，用 Telegraf、InfluxDB、Grafana（TIG）栈来采集、可视化、关联这些指标并对其告警。这套架构的目标是让 IoT 安全变得透明、可度量。该项目以家庭助理设备、网络摄像头、智能灯与智能插座、手机为测试床，让我们得以观察 IoT 设备在「我们不用它们的时候」都在做些什么。

### [学习 Grafana Loki 的技巧：在 Kubernetes 环境中做规模化分布式日志](https://grafana.com/go/observabilitycon/2021/loki-logging-at-scale-civo/?pg=blog&plcmt=body-txt)

采集并理解日志是一件复杂的事。

日志用得好能提供极其丰富的信息，用得不好就会变成一根消防水龙带，得花上几个小时才能从里面捞到东西。支撑 Civo 的 Kubernetes 平台的团队需要一个既简单又有性能的方案，而且要能被以「帮到自己而不是妨碍自己」的方式查询。

在这场演讲中，Civo 的 SRE Anaïs Urlichs 与首席工程师 Alex Jones 将说明他们为什么选了 Loki、以及如何把它引入组织来为工程师赋能。Loki 与 Prometheus 及 Grafana 看板集成之后，工程师得以过滤出精确的信息，从而更快地调试。这套工具分布式的特性让团队能按需扩缩组件，并针对 Civo 特定的集群拓扑做配置。

> 💡 **译注**：为什么一篇议程公告值得留意 Civo 这场？因为它回答的是「Loki 什么时候不该用」这个常被跳过的问题。Loki 只索引标签、不索引日志正文，代价是查询时必须靠标签先收窄范围再扫描；在 Civo 这种多租户 Kubernetes 平台上，标签设计直接决定了查询是秒级还是分钟级。他们强调的「能按需扩缩组件」也不是随口一提——Loki 的 distributor、ingester、querier 各自的状态与瓶颈不同，单机 all-in-one 部署在日志量上来之后最先撑不住的是 ingester 的内存，而分布式部署又把「哪个组件该扩」变成一个需要先看懂拓扑才能回答的问题。

## ObservabilityCON 见！

查看完整的 [ObservabilityCON 2021 日程](https://grafana.com/about/events/observabilitycon/2021/?pg=the-observabilitycon-2021-agenda-is-live&plcmt=in-text#agenda?pg=blog&plcmt=body-txt)！如果还没注册，[现在就免费报名](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=body-txt)。

## 总结

- **看议程先看组合，而不是看单场题目。** JPMorgan Chase 那场（k6 造负载 + Gremlin 造故障 + Loki/Tempo 自动关联）实际上给了一条可复制的实验闭环：把韧性验证从「上线后靠运气」变成「流水线里可重复」。
- **性能测试左移的最低成本路径就是 k6 + CI。** Vonage 的案例里没有引入新平台，只是把已有的 k6 脚本挂到 GitHub Actions 上，这是投入产出比最高的一个改动。
- **IoT 安全可观测性的难点在「没有现成指标」。** TIG 栈本身不新，真正的工作量在于定义一组基于设备通用特征的安全指标——先有度量，才谈得上告警。
- **规模化日志的核心矛盾是查询成本。** Loki 靠标签收窄再扫描正文，所以标签设计（租户、集群、命名空间、应用）决定了它是「秒级」还是「放弃」。
- 这类线上会议的实际收益往往不在听讲，而在拿到别人踩坑后的架构选择；议程里藏着的是选型逻辑，不是产品介绍。
