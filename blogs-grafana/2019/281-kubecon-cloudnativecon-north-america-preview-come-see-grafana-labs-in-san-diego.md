# KubeCon + CloudNativeCon 北美站前瞻：来圣地亚哥见 Grafana Labs

> 原文标题：KubeCon + CloudNativeCon North America Preview: Come See Grafana Labs in San Diego!
> 原文链接：https://grafana.com/blog/kubecon-cloudnativecon-north-america-preview-come-see-grafana-labs-in-san-diego/
> 发布日期：2019-10-23

---

## 核心要点

- 2019 年 11 月 19–20 日，Grafana Labs 团队将在圣地亚哥会议中心参加 KubeCon + CloudNativeCon 北美站，带来 6 场演讲。
- Tom Wilkie 讲《Blazin' Fast PromQL》：Cortex 为加速 PromQL 查询采用的一系列技术，同样可以用于 Thanos 和 Prometheus。
- 两场架构与运维主题：Cortex 的 Day 2 运维（容量规划、查询性能调试、健康监控），以及「单体还是微服务」——Thanos / Loki / Cortex 采用同一个二进制既是单体又能当微服务横向扩展。
- Björn Rabenstein 讲如何把《The Site Reliability Workbook》的原则用到基于延迟的 Prometheus SLO 告警上。
- 展区位置：Grafana Labs 展台 SE22；Prometheus 展台也有 Grafana Labs 工程师值班。

## 导读

这是一篇会议前瞻公告，价值主要在议程本身——它把 2019 年底 Grafana Labs 工程团队正在攻的几个方向摊开了：PromQL 查询加速、Cortex 的运维成熟度、单一二进制同时支持单体与微服务部署、延迟类 SLO 告警。这几个主题并不是随机选的，它们恰好对应 Grafana 那几年在规模化指标存储上的主线。读完你能知道该去听哪场，以及每场背后对应的是哪个具体工程问题。

---

KubeCon + CloudNativeCon 下个月将回到北美，Grafana Labs 的团队成员会和成千上万名云原生爱好者一起出现在圣地亚哥会议中心。现在加入我们还不算晚，你仍然可以[注册](https://events19.linuxfoundation.org/events/kubecon-cloudnativecon-north-america-2019/register/)。

以下是你在会议期间能找到 Grafana Labs 团队成员的地方：

## 演讲

**11 月 19 日（周二）10:55** [Blazin' Fast PromQL](https://kccncna19.sched.com/event/UaWT/blazin-fast-promql-tom-wilkie-grafana-labs)：PromQL 是 [Prometheus](https://grafana.com/oss/prometheus/?pg=kubecon-cloudnativecon-north-america-preview-come-see-grafana-labs-in-san-diego&plcmt=in-text) 的查询语言，简洁、强大，而且越来越流行，用于查询时间序列数据。但当一条 PromQL 查询不得不考虑超过 10 万个 series 和好几个月的数据时，它可能会跑很久。Grafana Labs 的 Tom Wilkie 会介绍 Cortex 为加速 PromQL 查询所采用的一系列技术，并展示如何把这套技术用到 Thanos 和 Prometheus 上取得同样的提升。

> 💡 **译注**：PromQL 慢的根因通常不在「表达式写得不好」，而在执行模型——一条聚合查询要把时间范围内每个 series 的原始样本都读出来再算，series 数量（也就是 cardinality）直接乘进 IO 与内存开销。Cortex 的加速思路是把计算下推到存储层（查询时按 series 分片并行、按块裁剪），所以这些优化对 Thanos 这类同样把数据放在对象存储上的系统也适用。

**11 月 20 日（周三）10:55** [Performance Tuning and Day 2 Operations for Cortex](https://kccncna19.sched.com/event/UagC/performance-tuning-and-day-2-operations-goutham-veeramachaneni-grafana-labs)：Cortex 贡献者 Goutham Veeramachaneni 会讲这个分布式版 Prometheus 的 Day 2 运维：容量规划、查询性能调试和整体健康监控。

**11 月 20 日（周三）14:25** [Cloud Native Architecture: Monoliths or Microservices?](https://kccncna19.sched.com/event/UaX6/cloud-native-architecture-monoliths-or-microservices-goutham-veeramachaneni-edward-welch-grafana-labs)：Goutham 和同为 Grafanista 的 Ed Welch 会讨论微服务的一个常见问题——配置与部署复杂，并给出一个已经在 Thanos、Loki 和 Cortex 中使用的解法：一个单一二进制应用，既能以单体方式运行，也能按微服务方式扩展。

**11 月 20 日（周三）15:20** [How to Include Latency in SLO-Based Alerting](https://kccncna19.sched.com/event/UaZQ/how-to-include-latency-in-slo-based-alerting-bjorn-rabenstein-grafana-labs)：Grafana Labs 团队成员、Prometheus 维护者 Björn "Beorn" Rabenstein 会拆解如何把《The Site Reliability Workbook》里的原则应用到 Prometheus 中基于延迟的 SLO 上。

**11 月 20 日（周三）16:25** [Intro: Prometheus](https://kccncna19.sched.com/event/Uajs/intro-prometheus-matt-layher-fastly-ganesh-vernekar-grafana-labs)：Grafana Labs 的 Ganesh Vernekar 和 Fastly 的 Matt Layher 做 Prometheus 入门：多维数据模型、强大的查询语言、与系统和服务监控诸多方面的集成，以及相对传统监控系统的优势。

**11 月 20 日（周三）16:25** [Debugging Live Applications the Kubernetes Way](https://kccncna19.sched.com/event/UaXU/debugging-live-applications-the-kubernetes-way-from-a-sidecar-joe-elliott-grafana-labs)：Grafana Labs 的 Joe Elliott 会现场演示一种直接、Kubernetes 原生的方式，从 sidecar 开始调试应用——它能以低侵入的方式对应用做 profiling，不需要安装软件包，也不需要对你的节点做麻烦的改动。

## 赞助商展区

**Grafana Labs 展台**位于赞助商展区的 SE22。过来和我们工程团队的 Tom、Goutham、Ed、Björn、Joe、Ganesh、David Kaltschmidt 和 Cyril Tovena 打个招呼。

**Prometheus 展台**也在赞助商展区。Grafana Labs 的 Goutham、Ganesh、Björn、Tom 和 Callum Styan 会在场聊 Prometheus 项目的新进展。

**预约会谈**：想进一步了解我们的产品 Grafana Enterprise 和 Grafana Cloud，可以[在这里登记](https://grafana.com/contact?pg=kubecon-cloudnativecon-north-america-preview-come-see-grafana-labs-in-san-diego&plcmt=in-text)与销售团队预约。

[预约 KubeCon 期间会谈](https://grafana.com/contact)

希望能在圣地亚哥见到你！

## 总结

- 六场演讲对应四条技术主线：PromQL 查询加速（Wilkie）、Cortex 运维成熟度（Goutham）、部署形态之争（Goutham + Ed）、SLO 与延迟告警（Björn）。
- 「单一二进制既是单体又能当微服务」这种设计是当时 Grafana 系项目的统一答案：同一份代码用不同启动参数跑成 target 组合，避免运维在「开发期图省事、生产期要扩展」之间二选一。
- 延迟类 SLO 的难点在于延迟是分布而非单值——必须选分位数、定窗口、明确慢请求算不算「不达标」，这也是那场演讲要拆解的核心。
- 值得留意的信号：Grafana Labs 工程师同时出现在 Grafana Labs 和 Prometheus 两个展台，说明当时它在 Prometheus 生态里的投入是上游级别的，不只是消费者。
