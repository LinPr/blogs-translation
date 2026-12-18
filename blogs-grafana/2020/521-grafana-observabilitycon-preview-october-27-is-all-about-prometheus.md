# Grafana ObservabilityCON 预告：10 月 27 日整天聊 Prometheus

> 原文标题：Grafana ObservabilityCON preview: October 27 is all about Prometheus
> 原文链接：https://grafana.com/blog/grafana-observabilitycon-preview-october-27-is-all-about-prometheus/
> 发布日期：2020-10-14

---

## 核心要点

- ObservabilityCON 的第二天（10 月 27 日）被整体定为 **Prometheus day**，议题覆盖 Prometheus 本身以及围绕它的生态。
- 外部讲者三场：Grofers 的 Vaibhav Krishna 讲 Prometheus + Grafana + Loki 的组合，Red Hat 的 Bartek Plotka 与 Polar Signals 的 Frederic Branczyk 讲 **ConProf** 持续性能剖析，LogMeIn 的 Krisztian Fekete 讲 LastPass 基于 **Istio + Prometheus + Jaeger** 的可观测性基础设施。
- Grafana Labs 自家开场场次覆盖四项上游工作：Prometheus 数据回填（backfill）、Cortex **shuffle sharding**、Grafana Cloud 的 Alerting UI、以及 **Synthetic Monitoring**。
- Synthetic Monitoring 的定位是把 **Prometheus blackbox-exporter** 做成全球可用的托管能力。
- 整场由 CTO 兼联合创始人 Anthony Woods 主持，并会展示从 Grafana 自身使用统计里看出的 Prometheus 采用曲线。

## 导读

这是一篇会议预告，回答的是「10 月 27 日这天的议程值不值得花一天在线听」。答案取决于你对 Prometheus 生态的兴趣点在哪：想看别人怎么把 Prometheus 拼进完整可观测性栈，有三场外部案例；想看上游项目正在补哪些短板，有数据回填、Cortex 扩容、Alerting UI 和 Synthetic Monitoring 四段。读完你能快速判断哪些场次必须到场、哪些可以等录播，也能顺手了解 2020 年 Prometheus 社区最被期待的几个缺口。

---

10 月 27 日有什么特别？你大概已经知道，那是即将到来的 [ObservabilityCON](https://grafana.com/about/events/observabilitycon/2020/?pg=blog&plcmt=body-txt) 的第二天。但你猜怎么着：那天是 [Prometheus](https://grafana.com/oss/prometheus/?pg=grafana-observabilitycon-preview-october-27-is-all-about-prometheus&plcmt=in-text) day！整整一天的在线会议都献给我最喜欢的、基于 metrics 的监控系统，以及它周围蓬勃发展的生态。

[Grofers 的 Vaibhav Krishna](https://grafana.com/go/observabilitycon/2020/always-enabled-monitoring-with-loki-prometheus-and-grafana/?pg=blog&plcmt=body-txt) 不仅会讲他们如何使用 Prometheus 与 Grafana 这对梦之队，还会讲他们如何把 [Loki](https://grafana.com/oss/loki/?pg=grafana-observabilitycon-preview-october-27-is-all-about-prometheus&plcmt=in-text) 加进自己的可观测性方程。

「Loki 就像 Prometheus，只不过面向日志」——这句标语你可能听过。来自 RedHat 的 Bartek Plotka，以及 Bartek 的前同事、现为 Polar Signals 创始人兼 CEO 的 Frederic Branczyk，将[聊一个不同的项目](https://grafana.com/go/observabilitycon/2020/conprof-production-grade-prometheus-for-continuous-profiling/?pg=blog&plcmt=body-txt)：[ConProf](https://github.com/conprof/conprof)。我忍不住想给它配一句标语：「ConProf 就像 Prometheus，只不过面向 profiling。」

LogMeIn 的 Krisztian Fekete 为受邀讲者阵容收尾。他会[讲 LastPass 的可观测性基础设施](https://grafana.com/go/observabilitycon/2020/building-observability-infrastructure-on-istio-using-prometheus-and-jaeger-at-lastpass/?pg=blog&plcmt=body-txt)。我们将了解他们对 Istio service mesh 的使用，以及它如何不仅与 Prometheus 集成做 metrics，还与 [Jaeger](https://www.jaegertracing.io/) 集成做 traces。

在这一天的开场场次里，轮到我们 Grafanista 展示我们对 Prometheus 及相关开源项目的若干贡献，并演示我们如何在这些项目之上构建云与企业产品。我们的实习生 Atibhi Agrawal 将介绍备受期待的 Prometheus 数据回填（backfill）工作进展。Cortex 维护者 Marco Pracucci 会讲 shuffle sharding，让 [Cortex](https://cortexmetrics.io/) 更具可扩展性。接下来，我们会了解 Grafana Cloud 全新的 UI 功能：Jess Müller 将演示 Alerting UI，把 Prometheus 告警与 Prometheus Alertmanager 集成起来；Teddy Bartha 将介绍 [Synthetic Monitoring](https://grafana.com/blog/2020/10/05/intro-to-synthetic-monitoring-and-grafana-labs-new-iteration-on-worldping/?pg=grafana-observabilitycon-preview-october-27-is-all-about-prometheus&plcmt=in-text)，它让 Prometheus blackbox-exporter 的高级用法和全球化使用成为可能。最后，Alex Martin 会解释 Grafana Labs 如何通过 [Grafana Metrics Enterprise 产品](https://grafana.com/blog/2020/09/17/introducing-grafana-metrics-enterprise-a-prometheus-as-a-service-solution-for-enterprise-scale/?pg=grafana-observabilitycon-preview-october-27-is-all-about-prometheus&plcmt=in-text)帮助大型企业组织采用 Prometheus。整个场次由我们的 CTO 兼联合创始人 Anthony Woods 主持，他还会展示那些一直很受欢迎的 Prometheus 采用曲线——数据来自 Grafana 自身的使用统计。

我们希望你能参加 Grafana ObservabilityCON 的 Prometheus day。[现在就注册](https://grafana.com/about/events/observabilitycon/2020/?pg=blog&plcmt=body-txt)！

> 💡 **译注**：把 Prometheus day 的议程横向摊开看，四段自家议题恰好对上了 Prometheus 当时最被诟病的四件事：数据回填解决「历史数据补不进来」，Cortex shuffle sharding 解决「单租户把集群拖垮」，Alerting UI 解决「告警配置散落在 YAML 和 Alertmanager 里」，Synthetic Monitoring 则是把社区版 blackbox-exporter 的运维负担拿走。至于 ConProf，它把「抓取 + 存储 + 查询」的模式从 metrics 复刻到 profiling，这正是 2020 年持续剖析开始成形的信号——后来 Grafana 收购 Pyroscope 走的是同一条路。

---

## 总结

- **这一天的主线是「Prometheus 如何补齐短板」**：四段自家议题分别对应数据回填、多租户扩容、告警易用性和黑盒探测托管化，而不是介绍 Prometheus 本身怎么用。
- **外部案例的共同套路是「Prometheus 只做其中一环」**：Grofers 加了 Loki 补日志，LastPass 用 Istio 做服务网格、Jaeger 做 traces，metrics 只是三大信号之一。
- **ConProf 值得单独留意**：它把 Prometheus 的抓取—存储—查询模型搬到 profiling，是持续剖析从实验走向产品化的早期信号。
- **注意 Cloud 与 Enterprise 的区分**：Alerting UI 和 Synthetic Monitoring 是 Grafana Cloud 的功能，Grafana Metrics Enterprise 面向大规模自建场景，三者不是同一个东西。
- 一句话：如果只挑一场，看 Anthony Woods 主持的开场——它把上游项目进展和商业产品路线一次串了起来。
