# 用 Grafana Cloud 做日志管理：四位可观测性专家讲述他们从 OSS 到 Grafana Cloud Logs 的迁移

> 原文标题：Log management with Grafana Cloud: 4 observability experts share their move from OSS to Grafana Cloud Logs
> 原文链接：https://grafana.com/blog/2023/12/05/log-management-with-grafana-cloud-4-observability-experts-share-their-move-from-oss-to-grafana-cloud-logs/
> 发布日期：2023-12-05

---


## 核心要点

- 当 Blinkit 遇到 Grafana Loki 后，情况变了 —— Loki 每月为 Blinkit 存储最多 60TB 日志数据
- 「它很容易、能扩展，而且 Grafana Labs 团队在引导我们上手、确保我们顺利落地方面给了极大支持
- 四位可观测性专家分享他们为什么在日志管理上从 OSS 转向 Grafana Cloud —— 以及迁移带来的正面结果
- 于是他们迅速迁移到托管的 Grafana Cloud Logs 服务，这现在让 Blinkit 能把指标与日志无缝整合到一处，并以新的、有影响力的方式使用这些完整数据
- 问题出现时，支持团队分享他们的 Grafana Cloud 链接，工程师顺着链接用另一种日志视图继续排查

## 导读

我们把 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 打造成一个成本高效、易于运维的开源日志聚合系统，但说实话：有时候你根本没有时间或精力去折腾自管理与自托管。（全文分 4 个小节展开。）

---

好在还有用于日志管理的[全托管 Grafana Cloud 可观测性栈](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)。「Grafana Cloud 是一个不做虚的平台。我们自己托管的工程成本会高得多，」Paradigm 的软件架构师 Jameel Al-Aziz 说。「它很容易、能扩展，而且 Grafana Labs 团队在引导我们上手、确保我们顺利落地方面给了极大支持。」

本文中，四位可观测性专家分享他们为什么在日志管理上从 OSS 转向 Grafana Cloud —— 以及迁移带来的正面结果。

## 1. 更多时间做创新，更少时间管日志

Blinkit（原名 Grofers）是印度一家即时杂货配送公司，服务数百万客户。但当他们把服务扩展到全国更广的区域时，「我们有一半时间花在确保 ELK Stack 一切正常运行、不断调优日志以免崩掉上，」Blinkit 工程经理 Vaibhav Krishna 说。

当 Blinkit 遇到 Grafana Loki 后，情况变了 —— Loki 每月为 Blinkit 存储最多 60TB 日志数据。团队很快意识到，他们不想重复过去的错误，把资源花在维护一个产品上而不是创新。于是他们迅速迁移到[托管的 Grafana Cloud Logs 服务](https://grafana.com/products/cloud/logs/?pg=blog&plcmt=body-txt)，这现在让 Blinkit 能把指标与日志无缝整合到一处，并以新的、有影响力的方式使用这些完整数据。

「在 Loki 与 Grafana 之间，你可以在一处拿到日志以及从日志中得到的指标，」Krishna 说。「在某些用例里，Loki 是关键监控工具，我们已经开始像依赖 Prometheus 那样，把 Loki 当作主要指标源之一来依赖。」

> **Blinkit**
> 看看 Grafana Cloud 如何达成 Blinkit 的可观测性目标。[→](https://grafana.com/success/blinkit/)

## 2. 团队太小，无法维护日志

Paradigm 是加密货币领域最大的流动性网络，在软件架构师 Jameel Al-Aziz 加入团队并把 Grafana Cloud Logs 引入生态之前，他们一直在用一家 IaaS 供应商做日志。

「我们本可以在内部托管 Loki，这正是 Grafana 开源工具的美妙之处。但我们选择 Grafana Cloud，是因为我们是小公司、小团队，不想自己管，」Al-Aziz 说。

现在在 Paradigm，你几乎随处都能看到 Grafana Cloud 在运转。问题出现时，支持团队分享他们的 Grafana Cloud 链接，工程师顺着链接用另一种日志视图继续排查。主力解决方案工程师甚至把 Grafana Cloud 归功于让自己的工作轻松了无数倍。

「用我们以前的平台，每个人都害怕登录进去找信息，」Al-Aziz 说。「现在我们有三四个人在看日志，用不同方式切片分析，并且感到有能力找到信息和根因。这完全是另一个级别的游戏。」

> **Paradigm**
> 进一步了解 Paradigm 如何用 Grafana Cloud 承载全球近 40% 的加密货币期权流量。[→](https://grafana.com/blog/2023/05/22/why-paradigm-switched-to-grafana-cloud-inside-their-observability-stack/)

## 3. 把日志与其他遥测关联起来

在家装巨头 Houzz 开始使用 Grafana Cloud Logs 之前，团队觉得搜日志是个挑战。把日志与指标一起送进 Grafana Cloud 改变了一切。

「Grafana 的一站式体验让我们能把数据与应用负载、基础设施指标交叉印证，这节省了我们的时间，也让查找相关日志容易得多，」Houzz 的 DevOps 负责人 Yoram Kruvi 说。

Kruvi 补充道：「借助 Prometheus、Tempo 与 Loki 数据的关联，我们能准确指出系统中的真实问题，端到端追踪它们、修复它们，并立即看到恢复与改进。」

> **Span to metric**
> 进一步了解 Houzz 用 Grafana Cloud 完成的可观测性改造。[→](https://grafana.com/success/houzz/)

## 4. 把可观测性集中到一个云原生工具

Exabeam 有多个网络安全产品，需要从数百家不同厂商与产品采集 PB 级日志与事件，涉及 DNS、防火墙、云基础设施与应用。为了管理所有这些数据，Exabeam 希望转向云优先策略。他们的目标是把可观测性工作整合到一个云原生工具中，而这个工具要有足够的能力与灵活性，来应对不断增长的客户、指标与日志。

他们选定的解决方案是：Grafana Cloud —— 它提供了一整套服务来满足需求并延展其可观测性战略。他们全托管的 Grafana Cloud 栈现在使用 Grafana Cloud Metrics 与 Grafana Cloud Logs，以及八个不同的数据源与四个 Grafana Cloud 解决方案，包括 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/)与 [AWS CloudWatch](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-cloudwatch/)。

这套丰富的 Grafana Cloud 特性让 Exabeam 团队面对问题时更自信、更主动。「我们要确保有实时告警、调试与调查能力，以应对服务宕机或性能未达预期 SLO 的情况，」Exabeam 技术架构师 Dinesh Maheshwari 说。「我们需要在这些方面得到告警，并且需要把这一切都度量起来。」

Exabeam 也把这份信心带到了与 Grafana Labs 的合作中。Maheshwari 说：「Grafana 能支撑我们需要构建的东西，并将继续支撑下去。」

> **Exabeam**
> 查看 Exabeam 与 Grafana Cloud 的完整可观测性历程。[→](https://grafana.com/success/exabeam/)

下图对比这四家公司的起点与迁移后的收益：

```
  ┌──────────┬────────────────────────┬──────────────────────────┐
  │ 公司      │ 迁移前的日志方案        │ 迁移后的关键收益          │
  ├──────────┼────────────────────────┼──────────────────────────┤
  │ Blinkit  │ ELK Stack（自运维）     │ 每月 60TB 日志，           │
  │          │ 一半时间在保稳定        │ Loki 兼作指标源            │
  ├──────────┼────────────────────────┼──────────────────────────┤
  │ Paradigm │ IaaS 供应商的日志服务   │ 小团队免运维，             │
  │          │ 没人愿意登进去查        │ 3-4 人主动切片分析         │
  ├──────────┼────────────────────────┼──────────────────────────┤
  │ Houzz    │ 日志搜索困难            │ Prometheus/Tempo/Loki     │
  │          │                        │ 三者关联，端到端追踪        │
  ├──────────┼────────────────────────┼──────────────────────────┤
  │ Exabeam  │ 希望云优先、收敛工具    │ 1 个栈 + 8 数据源          │
  │          │                        │ + 4 个 Cloud 解决方案      │
  └──────────┴────────────────────────┴──────────────────────────┘
```

四家的起点各不相同（自运维 ELK、IaaS 日志、搜索困难、工具分散），但收敛到同一个结论：托管的 Loki 兼容服务让他们把精力从「维持系统可用」转移到「从数据里拿到答案」。

> 💡 **译注**：注意 Blinkit 说「把 Loki 当作主要指标源之一」这一点 —— Loki 可以用 LogQL 的 metric query（如 `rate(...)`、`count_over_time(...)`）从日志直接算出时间序列，相当于「日志即指标」，省去了为每个业务维度单独埋点。这也是 Grafana Cloud Logs 与纯文本日志检索系统的关键差异：后者通常只负责「查到那几行」，不产出可绘图的序列。

Grafana Cloud 是上手指标、日志、trace 与 dashboard 最省事的方式。我们提供慷慨的永久免费套餐与适配各种场景的方案。现在就免费注册！

标签：Grafana Cloud、Logging、Loki

---

## 总结

**关键结论**

- 当 Blinkit 遇到 Grafana Loki 后，情况变了 —— Loki 每月为 Blinkit 存储最多 60TB 日志数据
- 「它很容易、能扩展，而且 Grafana Labs 团队在引导我们上手、确保我们顺利落地方面给了极大支持
- 四位可观测性专家分享他们为什么在日志管理上从 OSS 转向 Grafana Cloud —— 以及迁移带来的正面结果

**行文脉络**

- 1. 更多时间做创新，更少时间管日志
- 2. 团队太小，无法维护日志
- 3. 把日志与其他遥测关联起来
- 4. 把可观测性集中到一个云原生工具

*（本段由正文结构与核心要点自动整理。）*
