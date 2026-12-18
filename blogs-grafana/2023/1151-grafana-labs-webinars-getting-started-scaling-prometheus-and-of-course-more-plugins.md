# Grafana Labs 网络研讨会：快速上手、扩展 Prometheus，当然还有更多插件！

> 原文标题：Grafana Labs webinars: Getting started, scaling Prometheus, and of course, more plugins!
> 原文链接：https://grafana.com/blog/grafana-labs-webinars-getting-started-scaling-prometheus-and-of-course-more-plugins/
> 发布日期：2023-04-01

---

## 核心要点

- 3 月的研讨会延续 2 月主题，聚焦 Grafana LGTM Stack 的核心构件：Loki 管日志、Grafana 管可视化、Tempo 管链路、Mimir 管指标。
- 三场已上线点播：Grafana LGTM Stack 入门、用 Grafana Enterprise Metrics（GEM）扩展并保护 Prometheus 指标、用 Google Cloud Monitoring 插件可视化 GCP 数据。
- 4–5 月排期转向为 GrafanaCON 2023 做铺垫，共 10 场直播，覆盖指标、仪表盘设计、TraceQL、Loki 查询与 Tempo 扩展。
- TraceQL 被定位为 Grafana Tempo 2.0 中为分布式追踪专门设计的新查询语言，对应 45 分钟专场。
- 所有点播与直播集中在 Webinars 页面，可按需回看。

## 导读

这是一篇研讨会排期公告，不是技术长文：先回顾 3 月三场已经上线点播的场次，再列出 4 月至 5 月的直播计划。对读者的价值在于「查漏补缺」——如果你正打算在 GrafanaCON 2023 之前补齐 LGTM Stack 的基础认知，这几场是按主题串好的路线图。文中出现的产品名与场次时间均可直接当作选课清单使用。读完本文你应能判断自己该看哪一场，以及哪些功能属于 OSS、哪些属于企业版。

---

今年 3 月，我们延续了 2 月的主题，继续聚焦 Grafana LGTM Stack 的核心构件（Loki 负责日志、Grafana 负责可视化、Tempo 负责链路追踪、Mimir 负责指标）。这包括三场研讨会：[如何开始使用 Grafana](https://grafana.com/go/webinar/getting-started-with-grafana-lgtm-stack/?pg=blog&plcmt=body-txt)、如何再接入一个[插件（Google Cloud Monitoring）](https://grafana.com/go/webinar/google-cloud-visualization-with-grafana/?pg=blog&plcmt=body-txt)，以及[如何扩展 Prometheus 指标](https://grafana.com/go/webinar/scaling-and-securing-prometheus-metrics-with-grafana-amer/?pg=blog&plcmt=body-txt)。

下面回顾你在 3 月可能错过的点播场次，以及现在就能报名参加的后续研讨会。

## [Grafana LGTM Stack 入门](https://grafana.com/go/webinar/getting-started-with-grafana-lgtm-stack/?pg=blog&plcmt=body-txt)

如果你看过我们 1 月和 2 月关于降低[平均解决时间（MTTR）](https://grafana.com/go/webinar/reducing-mttr-with-the-grafana-stack-and-on-call-management/?pg=blog&plcmt=body-txt)与[可观测性总体拥有成本（TCO）](https://grafana.com/go/webinar/tco-of-observability-apac/?pg=blog&plcmt=body-txt)的研讨会，那么这个 3 月，终于轮到深入 Grafana LGTM Stack 本身了。

在这场研讨会中，Grafana Labs 解决方案工程师 Eli Bonadies 带大家过了一遍 Grafana LGTM Stack，并做了几个演示来突出它的诸多特性，包括如何添加面板、如何用不同的数据源跑查询，从而把所有东西都可视化到同一个仪表盘上，得到真正的「单一块玻璃」视图。

## [在 Grafana 中扩展并保护你的 Prometheus 指标](https://grafana.com/go/webinar/scaling-and-securing-prometheus-metrics-with-grafana-amer/?pg=blog&plcmt=body-txt)

对很多用户来说，在 Grafana 入门之后，下一个自然动作就是扩展手里的数据。在这场研讨会中，高级解决方案工程师 Colin Wood 讲解了如何用 Grafana Enterprise Metrics（[GEM](https://grafana.com/products/enterprise/metrics/?pg=blog&plcmt=body-txt)）扩展 Prometheus 指标。他重点讲了安全与基于角色的访问控制（RBAC），演示了如何创建 tenant、team、access policy 与 token 来管理多租户。

> 💡 **译注**：GEM 的 tenant / team / access policy / token 是四层逐步收窄的权限模型——tenant 隔离数据，team 把用户编组，access policy 定义「能对哪些 tenant 做什么」，token 才是最终发出去的凭证。之所以要拆这么细，是因为指标系统往往跨部门共享，只靠一套 admin 凭证既无法审计也无法最小授权。

## [用 Grafana 可视化 Google Cloud](https://grafana.com/go/webinar/google-cloud-visualization-with-grafana/?pg=blog&plcmt=body-txt)

在 Grafana 中使用插件，是把外部数据源接进来、进一步抬高「单一块玻璃」视图的好办法。这个月我们又一次深入了 Google Cloud Monitoring（原名 Stackdriver）的 OSS 插件。软件工程师 Adam Simpson 直接进入实时演示，展示如何添加 Google Cloud Monitoring 插件（[Grafana Cloud](https://grafana.com/auth/sign-up/create-user?pg=webinar-visualize-google-cloud-with-grafana-resources-list-2&plcmt=stackdriver?pg=blog&plcmt=body-txt) 已内置），让你可以立刻开始可视化 Google Cloud 数据。

## Grafana 研讨会：即将开始……

今年 4 月和 5 月，我们聚焦于那些能帮你在 [GrafanaCON 2023](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt) 之前做好准备、或补上所需复习内容的研讨会。如果你或你认识的人想从零开始，或者想重温 LGTM Stack 的基础，现在正是好时机。继最近这场[入门研讨会](https://grafana.com/go/webinar/getting-started-with-grafana-lgtm-stack/?pg=blog&plcmt=body-txt)（现已可点播）之后，未来两个月我们准备了这些内容：

- **[用 Grafana LGTM Stack 扩展你的可观测性](https://grafana.com/go/webinar/scaling-your-observability-with-grafana-lgtm-stack/?pg=blog&plcmt=body-txt)** **4 月 5 日** | 09:30 PDT、12:30 EDT、16:30 UTC *以及* **5 月 11 日** | 10:00 CEST、13:30 IST、08:00 UTC

  在这场 30 分钟的演示中，我们会展示如何开始使用 Grafana Enterprise Stack。
- **[Grafana 指标入门：Prometheus、Grafana Mimir、Graphite 及更多](https://grafana.com/go/webinar/intro-to-metrics-with-grafana-prometheus-mimir-graphite-and-beyond/?pg=blog&plcmt=body-txt)** **4 月 11 日** | 10:00 PDT、13:00 EDT、17:00 UTC

  了解扩展指标系统会带来哪些挑战，重点在 Prometheus、Grafana Mimir 与 Graphite。
- **[Grafana 仪表盘设计入门](https://grafana.com/go/webinar/getting-started-with-grafana-dashboard-design-emea/?pg=blog&plcmt=body-txt)** **4 月 13 日** | 10:00 CEST、13:30 IST、08:00 UTC

  进一步了解如何最好地确定受众与上下文，从而做出有明确目的的仪表盘。
- **[TraceQL 入门](https://grafana.com/go/webinar/grafana-tempo-traceql-for-distributed-tracing/?pg=blog&plcmt=body-txt)** **4 月 18 日** | 09:30 PDT、12:30 EDT、16:30 UTC

  在这场 45 分钟的研讨会中，我们会介绍 TraceQL——我们为分布式追踪专门设计的新查询语言，诞生于 Grafana Tempo 2.0。
- **[用 Grafana 插件统一你的数据：Datadog、Splunk、MongoDB 及更多](https://grafana.com/go/webinar/unify-your-data-with-grafana-plugins-datadog-splunk-mongodb-amer/?pg=blog&plcmt=body-txt)** **4 月 25 日** | 09:30 PDT、12:30 EDT、16:30 UTC

  了解如何利用我们丰富的插件生态，对分散的数据源做可视化与分析。
- **[Grafana Loki 进阶查询](https://grafana.com/go/webinar/advanced-querying-with-grafana-loki-emea/?pg=blog&plcmt=body-txt)** **4 月 27 日** | 10:00 CEST、13:30 IST、08:00 UTC

  学习使用那些较少人知的 LogQL 特性来改进查询的技巧。
- **[日志与 Grafana Loki 入门](https://grafana.com/go/webinar/getting-started-with-logging-and-grafana-loki/?pg=blog&plcmt=body-txt)** **5 月 4 日** | 10:00 PDT、13:00 EDT、17:00 UTC

  了解 Grafana Loki 是什么、能做什么，并观看 [Loki 2.7](https://grafana.com/blog/2022/12/01/grafana-loki-2.7-release/?pg=blog&plcmt=body-txt) 新特性与更新特性的演示。
- **[链路追踪与 Grafana Tempo 入门](https://grafana.com/go/webinar/getting-started-with-tracing-and-grafana-tempo-amer/?pg=blog&plcmt=body-txt)** **5 月 10 日** | 11:00 PDT、14:00 EDT、18:00 UTC *以及* **5 月 25 日** | 10:00 CEST、13:30 IST、08:00 UTC

  了解 Grafana Tempo 是什么、能做什么，并观看 [Tempo 2.0](https://grafana.com/blog/2023/02/01/new-in-grafana-tempo-2.0-apache-parquet-as-the-default-storage-format-support-for-traceql/?pg=blog&plcmt=body-txt) 新特性与更新特性的演示。
- **[用 Grafana Loki 扩展并保护你的日志](https://grafana.com/go/webinar/scaling-and-securing-your-logs-with-grafana-loki/?pg=blog&plcmt=body-txt)** **5 月 17 日** | 11:00 PDT、14:00 EDT、18:00 UTC

  先回顾 Grafana Loki，再了解组织规模扩大、日志量爆炸时会遇到的挑战，并弄清 Grafana Cloud Logs 与 Grafana Enterprise Logs（GEL）如何帮上忙。
- **[用 Grafana Tempo 扩展你的分布式追踪](https://grafana.com/go/webinar/grafana-tempo-for-distributed-tracing-amer/?pg=blog&plcmt=body-txt)** **5 月 24 日** | 11:00 PDT、14:00 EDT、18:00 UTC 先回顾 Grafana Tempo，再了解 Grafana Enterprise Traces（GET）及其特性，例如访问控制、责任保障、支持承诺等。

*完整点播列表与即将开始的直播请见我们的* *[Webinars 页面](https://grafana.com/videos/?pg=blog&plcmt=body-txt)*。

---

## 总结

- **主题线索清晰**：1–2 月讲 MTTR 与 TCO 这类「为什么值得投入」的问题，3 月转向 LGTM Stack 各组件「怎么用」，4–5 月再上升到「怎么扩展、怎么治理」。
- **OSS 与企业版成对出现**：Prometheus 对应 GEM，Loki 对应 GEL，Tempo 对应 GET；同主题的两场研讨会往往一场讲开源、一场讲企业能力（多租户、RBAC、支持保障）。
- **按需选课**：想补基础看「LGTM Stack 入门」与「Scaling your observability」；想学查询看 TraceQL 入门与「Advanced querying with Grafana Loki」；想做仪表盘看「Getting started with Grafana dashboard design」。
- **时间要按本地时区换算**：文中每场都给了 PDT / EDT / UTC 或 CEST / IST / UTC 三套时间，报名时注意别把 CEST 当成 PDT。
