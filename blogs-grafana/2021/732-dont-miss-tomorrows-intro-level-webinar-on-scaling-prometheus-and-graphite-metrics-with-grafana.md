# 别错过明天这场入门级 webinar：用 Grafana 扩展 Prometheus 与 Graphite 指标

> 原文标题：Don’t miss tomorrow’s intro-level webinar on scaling Prometheus and Graphite metrics with Grafana
> 原文链接：https://grafana.com/blog/dont-miss-tomorrows-intro-level-webinar-on-scaling-prometheus-and-graphite-metrics-with-grafana/
> 发布日期：2021-08-26

---

## 核心要点

- Grafana Labs 于 2021 年 8 月 26 日 8:30 PT / 12:30 ET / 16:30 UTC 举办入门级 webinar，主题是扩展 Prometheus 与 Graphite 指标时会遇到的常见挑战。
- 主讲人是 Jen Villa 与 Ali Gerrard，内容聚焦 metrics 扩展的好处与难点，特别是 Prometheus 和 Graphite 两条路径。
- 包含 demo：展示如何把跨多个系统的既有 metrics 统一起来，同时做实时与历史分析。
- 部署形态两种都覆盖：Grafana Cloud 托管，或在自有基础设施上自托管。

## 导读

这是一则 webinar 预告，回答的是「指标变多之后会带来哪些麻烦，以及能怎么应对」。它没有给出技术细节，只交代了时间、讲者、覆盖范围——扩展 metrics 的好处与挑战、以及一次跨系统统一查询的 demo。读完之后你能判断这场活动是否值得看回放，也能顺带拿到报名链接。

---

Metrics 是任何可观测性策略的关键部分，但指标越多是否意味着问题越多？明天（8 月 26 日，星期四）8:30 PT / 12:30 ET / 16:30 UTC 参加我们的线上 webinar，了解如何克服扩展 Prometheus 与 Graphite 指标时的常见挑战。

Grafana Labs 的 Jen Villa 和 Ali Gerrard 将讲解扩展 metrics 的好处与挑战，重点放在 Prometheus 和 Graphite 上。随后他们会做一次 demo，展示我们的可观测性技术栈如何让你把跨多个系统的既有 metrics 统一起来，同时进行实时分析与历史分析——无论是在 Grafana Cloud 中，还是在自有基础设施上自托管。

现在就报名「[Intro to metrics with Grafana: Prometheus, Graphite, and beyond](https://grafana.com/go/webinar/intro-to-metrics-with-grafana-prometheus-graphite-and-beyond/)」。

> 💡 **译注**：这里把 Prometheus 和 Graphite 并列，不只是「两个数据源」的并列。两者的存储模型差异很大：Prometheus 是拉取式、按 series 建索引的 TSDB；Graphite 是推模式、基于 carbon/whisper 的路径式命名空间。所谓「统一查询」要解决的核心矛盾是同一份业务指标在两套命名规则下如何对齐——这也是为什么 demo 强调「跨系统」而不是「多数据源」。

---

## 总结

- **这是一则活动公告，不含技术方案**，价值主要在时间、讲者和议题范围，不能当作 metrics 扩展的技术参考。
- **议题的实际边界**：讲的是「扩展 metrics 时的常见挑战」与统一查询的演示，属于入门级，不涉及容量模型或存储引擎细节。
- **适用边界**：活动时间为 2021 年 8 月 26 日，早已结束；文中的报名链接与 webinar 页面可能已失效或跳转。
- **可迁移的判断**：Prometheus 与 Graphite 的并存是很多存量环境的现实，混合存储下的统一查询与成本归属，比单一数据源的性能调优更常见。
