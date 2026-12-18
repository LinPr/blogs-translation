# 本周来圣地亚哥 KubeCon + CloudNativeCon 见 Grafana Labs

> 原文标题：Meet Grafana Labs at KubeCon + CloudNativeCon in San Diego This Week
> 原文链接：https://grafana.com/blog/meet-grafana-labs-at-kubecon-cloudnativecon-in-san-diego-this-week/
> 发布日期：2019-11-19

---

## 核心要点

- KubeCon + CloudNativeCon 北美站于 2019 年 11 月 19 日在圣地亚哥会议中心开幕，Grafana Labs 团队带来 6 场演讲，现场注册仍然开放。
- 6 场演讲集中在四条主线：PromQL 查询加速（Cortex 的技术可移植到 Thanos / Prometheus）、Cortex 的 Day 2 运维、单体与微服务的部署形态之争、基于延迟的 SLO 告警。
- Tom Wilkie 的《Blazin' Fast PromQL》针对的是「>10 万 series + 数月数据」这一量级下的查询延迟问题，而非表达式写法。
- Goutham 与 Ed Welch 给出的部署形态答案是「一个二进制既能当单体、也能按微服务扩展」，这套设计在 Thanos、Loki、Cortex 中复用。
- 展区位置固定：Grafana Labs 展台 SE22；Prometheus 展台同样有 Grafana Labs 工程师（Goutham、Ganesh、Björn、Tom）值班。

## 导读

这是一篇会期当天的现场指引，信息密度不高但足够具体：哪天几点、谁讲、讲什么、去哪里找人。真正值得读的是这 6 场演讲拼出来的技术地图——它们不是随机选题，而是 2019 年底 Grafana Labs 在规模化指标存储上正在攻的四个具体问题：查询为什么慢、分布式 Prometheus 怎么运维、一个项目该以单体还是微服务形态交付、以及延迟这种分布型指标怎么写进 SLO。读完你能判断哪几场与自己的工作相关，也能反推出当时 Cortex / Loki / Thanos 三个项目共享的设计取向。

---

从今天开始，云原生社区聚集在加州圣地亚哥会议中心，参加 CNCF 的旗舰会议 KubeCon + CloudNativeCon。现场注册仍然[开放](https://events19.linuxfoundation.org/events/kubecon-cloudnativecon-north-america-2019/register/)。

以下是会议期间你能找到 Grafana Labs 团队成员的地方：

## 演讲

**11 月 19 日（周二）10:55** [Blazin' Fast PromQL](https://kccncna19.sched.com/event/UaWT/blazin-fast-promql-tom-wilkie-grafana-labs)：PromQL 是 [Prometheus](https://grafana.com/oss/prometheus/?pg=meet-grafana-labs-at-kubecon-cloudnativecon-in-san-diego-this-week&plcmt=in-text) 的查询语言，简洁、强大，而且越来越流行，用于查询时间序列数据。但当一条 PromQL 查询需要考虑超过 10 万个 series 和数月的数据时，它可能会跑很久。Grafana Labs 的 Tom Wilkie 会介绍 Cortex 为加速 PromQL 查询所采用的一系列技术，并展示如何把这套技术用到 Thanos 和 Prometheus 上取得同样的提升。

> 💡 **译注**：PromQL 慢通常不是「表达式写得不对」，而是执行模型决定的——聚合查询需要把时间范围内每个匹配 series 的原始样本都读出来再计算，series 数量（cardinality）会直接乘进 IO 和内存开销。所以 Cortex 的加速手段都落在「少读」和「并行读」上：按 series 分片并行、按时间块裁剪、把重复查询缓存起来。这也是为什么同一套优化能平移到 Thanos——两者的数据都躺在对象存储里，瓶颈结构相似。

**11 月 20 日（周三）10:55** [Performance Tuning and Day 2 Operations for Cortex](https://kccncna19.sched.com/event/UagC/performance-tuning-and-day-2-operations-goutham-veeramachaneni-grafana-labs)：Cortex 贡献者 Goutham Veeramachaneni 会讲这个分布式版 Prometheus 的 Day 2 运维：容量规划、查询性能调试和整体健康监控。

**11 月 20 日（周三）14:25** [Cloud Native Architecture: Monoliths or Microservices?](https://kccncna19.sched.com/event/UaX6/cloud-native-architecture-monoliths-or-microservices-goutham-veeramachaneni-edward-welch-grafana-labs)：Goutham 和同为 Grafanista 的 Ed Welch 会讨论微服务的一个常见问题——配置与部署复杂，并给出一个已经在 Thanos、Loki 和 Cortex 中使用的解法：一个单一二进制应用，既能以单体方式运行，也能按微服务方式扩展。

> 💡 **译注**：所谓「单一二进制」指的是同一个可执行文件通过 `-target` 之类的启动参数决定自己扮演哪些角色（distributor / ingester / querier 等）。开发和小规模部署时全部角色跑在一个进程里，省掉服务发现与网络跳数；规模上来后把角色拆成独立 Deployment 分别扩容即可，代码和数据格式完全不变。这解决的是「开发期图省事、生产期要扩展」被迫二选一的问题。

**11 月 20 日（周三）15:20** [How to Include Latency in SLO-Based Alerting](https://kccncna19.sched.com/event/UaZQ/how-to-include-latency-in-slo-based-alerting-bjorn-rabenstein-grafana-labs)：Grafana Labs 团队成员、Prometheus 维护者 Björn "Beorn" Rabenstein 会拆解如何把《The Site Reliability Workbook》里的原则应用到 Prometheus 中基于延迟的 SLO 上。

**11 月 20 日（周三）16:25** [Intro: Prometheus](https://kccncna19.sched.com/event/Uajs/intro-prometheus-matt-layher-fastly-ganesh-vernekar-grafana-labs)：Grafana Labs 的 Ganesh Vernekar 和 Fastly 的 Matt Layher 做 Prometheus 入门：多维数据模型、强大的查询语言、与系统和服务监控诸多方面的集成，以及相对传统监控系统的优势。

**11 月 20 日（周三）16:25** [Debugging Live Applications the Kubernetes Way](https://kccncna19.sched.com/event/UaXU/debugging-live-applications-the-kubernetes-way-from-a-sidecar-joe-elliott-grafana-labs)：Grafana Labs 的 Joe Elliott 会现场演示一种直接、Kubernetes 原生的方式，从 sidecar 开始调试应用——它能以低侵入的方式对应用做 profiling，不需要安装软件包，也不需要对节点做麻烦的改动。

## 赞助商展区

**Grafana Labs 展台**位于赞助商展区的 SE22。过来和工程团队的 Tom、Goutham、Ed、Björn、Joe、Ganesh、David Kaltschmidt 和 Cyril Tovena 打个招呼。

**Prometheus 展台**同样在赞助商展区。Grafana Labs 的 Goutham、Ganesh、Björn 和 Tom 会在场，聊 Prometheus 项目的新进展。

**预约会谈**：想进一步了解我们的产品 Grafana Enterprise 和 Grafana Cloud，可以[在这里登记](https://grafana.com/contact?pg=meet-grafana-labs-at-kubecon-cloudnativecon-in-san-diego-this-week&plcmt=in-text)与销售团队预约。

[预约 KubeCon 期间会谈](https://grafana.com/contact)

希望本周能在圣地亚哥见到你！

## 总结

- 6 场演讲可按问题归类：查询慢（Wilkie）、集群难运维（Goutham）、交付形态难选（Goutham + Ed）、延迟类 SLO 难定义（Björn），外加两场入门与调试实践。
- 「一个二进制、多种角色」是当时 Grafana 系项目的统一交付答案，Thanos、Loki、Cortex 三个项目共享同一套思路，理解这一点比记住某场演讲的细节更有迁移价值。
- 延迟是分布不是单值，做延迟 SLO 必须先固定分位数口径与统计窗口，否则告警会随流量形态漂移——这是那场演讲的真正难点。
- 值得注意的组织信号：Grafana Labs 工程师同时出现在自家展台和 Prometheus 展台，说明它在 Prometheus 生态里的角色是上游维护者而非单纯消费者。
