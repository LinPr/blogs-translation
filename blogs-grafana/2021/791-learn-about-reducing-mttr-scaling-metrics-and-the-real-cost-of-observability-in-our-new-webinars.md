# 学会缩短 MTTR、扩展指标规模，并算清可观测性的真实成本：新一期网络研讨会

> 原文标题：Learn about reducing MTTR, scaling metrics, and the real cost of observability in our new webinars
> 原文链接：https://grafana.com/blog/learn-about-reducing-mttr-scaling-metrics-and-the-real-cost-of-observability-in-our-new-webinars/
> 发布日期：2021-11-13

---

## 核心要点

- ObservabilityCON 2021 之后，Grafana Labs 又排了三场免费网络研讨会：11 月 16 日讲用 Prometheus + Loki + Tempo 缩短 MTTR，11 月 17 日（EMEA 场）讲指标系统规模化，12 月 14 日讲可观测性的真实 TCO。
- MTTR 专场的核心手法是同屏联查：在 Grafana 里先用指标发现异常，无需手工操作即可跳到日志，再进一步下钻到链路，把定位路径压到最短。
- EMEA 专场针对指标规模化的典型难题，介绍 Grafana Cloud Metrics 与 Grafana Enterprise Metrics 如何承担存储、查询和管理。
- TCO 专场用价值工程（value engineering, VE）方法，把可观测性栈的真实成本与节省量做成可量化、可对业务方汇报的指标。

## 导读

ObservabilityCON 2021 的三天议程结束后，Grafana Labs 接着用三场网络研讨会把「怎么落地」讲透：第一场演示 Prometheus、Loki、Tempo 三件套如何串起指标、日志、链路以缩短 MTTR；第二场面向 EMEA 时区，讨论指标系统规模化时会撞上的坑；第三场把视角从技术拉到财务，教你怎么算可观测性的总拥有成本。读完本篇你能拿到三场的时间、主讲人和各自要解决的问题，按需挑选报名。文末还给了全部研讨会与大会回放视频的入口。

---

在 ObservabilityCON 2021 上，我们连续三天发布了[一堆新功能](https://grafana.com/blog/2021/11/09/observabilitycon-announcements/?pg=learn-about-reducing-mttr-scaling-metrics-and-the-real-cost-of-observability-in-our-new-webinars&plcmt=in-text)，议程也[排得满满当当](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text)。如果你还觉得意犹未尽，现在就报名我们[接下来的网络研讨会](https://grafana.com/videos/?pg=blog&plcmt=in-text)吧——由 Grafana Labs 的技术专家主讲。

## [用 Grafana 可观测性栈缩短 MTTR：Prometheus、Loki 和 Tempo](https://grafana.com/go/webinar/opinionated-observability-stack-prometheus-loki-tempo/?pg=blog&plcmt=in-text)

**11 月 16 日（周二）PST 9:30 / EST 12:30 / UTC 17:30**

Grafana Labs 首席解决方案工程师 Patrick Brennan 将演示如何用 Grafana 这套「有主见的」技术栈——指标用 [Prometheus](https://grafana.com/docs/grafana/latest/getting-started/getting-started-prometheus/?pg=blog&plcmt=in-text)、日志用 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text)、链路用 [Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text)——不只是把 MTTR 降下来。你还会更清楚地掌握环境的整体状态，并学会处理那些持续制造麻烦的深层问题。

这场研讨会还会演示：在 Grafana 里，你可以先看指标发现问题，再切到日志，全程不需要手工操作；随后还能无缝转到链路，进一步锁定根因。

> 💡 **译注**：这里说的「有主见的栈」（opinionated stack）不是营销词，而是指三件套在设计上就共享同一套标签（label）语义和服务标识——指标、日志、链路都带 `job`、`instance`、`service_name` 这类共同维度，Grafana 才能靠这些维度自动把指标面板上的异常关联到对应日志流和 trace。如果三者标签对不上，所谓「点一下就跳过去」就不成立；这也是为什么先用哪种信号、后跳哪种信号能被固化成一套流程。

## [Grafana 指标入门：Prometheus、Graphite 及更多（EMEA 场）](https://grafana.com/go/webinar/intro-to-metrics-with-grafana-prometheus-graphite-and-beyond-emea/?pg=blog&plcmt=in-text)

**11 月 17 日（周三）CET 10:00 / UTC 09:00**

在这场研讨会中，Grafana Labs 软件工程经理 Dan Mihai Dinu 和高级软件工程师 Christian Simon 会剖析用户扩展指标系统时遇到的几类难题，以及 Grafana Labs 如何帮组织解决这些问题。

借助 [Grafana Cloud Metrics](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 和 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=blog&plcmt=in-text) 这类产品，你可以轻松存储、查询和管理指标。用 Grafana Cloud，你可以直接拿现有的指标上手。而在这场线上分享里，你会看到指标在任何可观测性策略中扮演的关键角色。

## [可观测性的真实 TCO（总拥有成本）](https://grafana.com/go/webinar/tco-of-observability/?pg=blog&plcmt=in-text)

**12 月 14 日（周二）PST 9:30 / EST 12:30 / UTC 17:30**

如今企业可以从大量开源和商业技术中做选择，这本身就说明工程师们强烈希望能搭出更[贴合自身需求的可观测性方案](https://grafana.com/blog/2021/11/08/the-18-most-popular-data-source-plugins-for-grafana-in-2021/?pg=learn-about-reducing-mttr-scaling-metrics-and-the-real-cost-of-observability-in-our-new-webinars&plcmt=in-text)。这些技术确实带来正向的业务结果：降低宕机影响、改善客户体验、提升运营卓越度。但可观测性的实践者往往缺少工具，无法把讨论从项目的技术细节拉到解决方案在组织内的价值上。

Grafana Labs 首席解决方案工程师 Abdelkrim Hadjidj 会讲解价值工程（value engineering, VE）如何把一套可观测性栈的真实成本——以及真实的节省——讲清楚。你会学到如何搭建并定制一个总拥有成本（TCO）工具，产出整体、可量化、可执行的指标给业务相关方，不论你是要为新的可观测性项目争取预算，还是想找数据支撑一次晋升申请。

*想看在深度演示、深入讨论和答疑回放，请浏览我们的[全部网络研讨会与大会点播视频](https://grafana.com/videos/?pg=blog&plcmt=in-text)。*

---

## 总结

- **三场研讨会的分工是「诊断 → 规模 → 算账」**：11/16 用三件套缩短 MTTR，11/17（EMEA）解决指标规模化，12/14 把成本换算成业务语言。按你当前卡住的环节挑一场即可。
- **MTTR 专场的真正卖点是信号联查，而不是单点工具**：指标到日志再到链路的跳转依赖统一标签，落地前先确认你的三套数据在 `job`、`service_name` 这类维度上对得上。
- **指标规模化的边界要提前想清楚**：Grafana Cloud Metrics 与 Grafana Enterprise Metrics 解决的是存储、查询和管理，但标签基数、保留期这些设计决策仍在你手里。
- **TCO 那一场适合「有技术结论但推不动预算」的人**：它给的是把成本与节省做成可量化指标的方法，而不是一个现成的价格表。
- 唯一容易踩的坑是把这三场当成产品发布会的替代品——功能细节还是去看 ObservabilityCON 的回放。
