# Grafana Labs 网络研讨会：缩短 MTTR、做出漂亮的 Grafana dashboard，以及更多

> 原文标题：Grafana Labs webinars: Reduce MTTR, build beautiful Grafana dashboards, and more
> 原文链接：https://grafana.com/blog/grafana-labs-webinars-reduce-mttr-build-beautiful-grafana-dashboards-and-more/
> 发布日期：2023-03-03

---

## 核心要点

- 2023 年 2 月的四场点播内容围绕 Grafana LGTM Stack（Loki 日志、Grafana 可视化、Tempo trace、Mimir 指标）展开，分别覆盖 dashboard 设计、Azure 数据可视化、插件统一数据源、以及降低 MTTI/MTTR。
- 「缩短 MTTR」那场由高级解决方案工程师 Lionel Marks 用 LGTM Stack 加 Grafana OnCall 做实时演示，把「发现问题」与「响应处置」连成一条链路。
- 插件那场由 Willie Engelbrecht 讲解如何用企业插件在 Grafana 内关联 Datadog、Splunk、MongoDB 等异构数据源。
- dashboard 设计那场由 Brandy Smith 讲受众定位、视觉层级、对齐、尺寸、配色与可访问性，并以一次 GeoMap dashboard 现场改造收尾。
- 后续排期从 3 月 7 日延续到 4 月 25 日，主题涵盖 Google Cloud 可视化、LGTM 上手与扩展、Prometheus 指标扩展、指标入门等七场；这场 MTTR 研讨会与 1 月那场「降低可观测性 TCO」是配套内容。

## 导读

这是一份月度网络研讨会清单，本质上是内容日历：前半部分是 2 月已上线、可随时点播的四场，后半部分是 3 月到 4 月待开播的七场。四场点播内容之间其实有一条隐含的学习路径——先学会把数据接进来并统一（插件），再学会把它画对（dashboard 设计），最后把它用在排障流程里（MTTR）。如果你在评估 Grafana LGTM Stack 从哪入手，这份清单可以直接当成一条按顺序看的课程表。

---

借助 Grafana Labs 的直播与点播网络研讨会，你可以随时随地在想学 Grafana 的时候学。

今年 2 月，我们把重点放在 Grafana LGTM Stack（Loki 管日志、Grafana 管可视化、Tempo 管 trace、Mimir 管指标）的核心构件上，包括如何着手 [dashboard 设计](https://grafana.com/go/webinar/getting-started-with-grafana-dashboard-design-amer/?pg=blog&plcmt=body-txt)、[可视化](https://grafana.com/go/webinar/visualize-microsoft-azure-with-grafana/?pg=blog&plcmt=body-txt) 与 [用插件统一数据](https://grafana.com/go/webinar/unify-your-data-with-grafana-plugins-datadog-splunk-mongodb-emea/?pg=blog&plcmt=body-txt)，以及如何[缩短发现问题与解决问题所需的平均时间（MTTI/MTTR）](https://grafana.com/go/webinar/reducing-mttr-with-the-grafana-stack-and-on-call-management/?pg=grafana-labs-webinars-reduce-mttr-build-beautiful-grafana-dashboards-and-more&plcmt=in-text)。

下面来看看 2 月你可能错过的点播场次——以及你现在就能报名的后续研讨会。

## 用 Grafana LGTM Stack 与 on-call 管理缩短 MTTR

我们这场关于[如何用 Grafana LGTM Stack 与 on-call 管理缩短解决时间（MTTR）](https://grafana.com/go/webinar/reducing-mttr-with-the-grafana-stack-and-on-call-management/?pg=blog&plcmt=body-txt)的研讨会，正好能与我们 1 月那场关于[如何降低可观测性 TCO（总拥有成本）](https://grafana.com/go/webinar/tco-of-observability-apac/?pg=blog&plcmt=body-txt)的成本优化研讨会配套看。

在这场 MTTR 研讨会里，Grafana Labs 高级解决方案工程师 Lionel Marks 用 Grafana LGTM Stack（含 Grafana OnCall）做了几个实时演示。他展示了如何用 Grafana 更快地发现问题，以及如何把告警、事件响应与管理串进来，从而更快地解决这些问题。他还讲了企业插件的用法——这些插件让你可以直接在 Grafana 里关联彼此分离的数据源。

## 用 Grafana 插件统一数据：Datadog、Splunk、MongoDB 等等

如果你对我们提到的「用插件连接异构数据源」产生了兴趣，那我们还有一场研讨会适合你！Grafana Labs 高级解决方案工程师 Willie Engelbrecht 讲解了[如何用 Grafana 插件统一数据，包括 Datadog、Splunk、MongoDB 等等](https://grafana.com/go/webinar/unify-your-data-with-grafana-plugins-datadog-splunk-mongodb-emea/?pg=blog&plcmt=body-txt)。这场研讨会深入介绍了 Grafana 强大的[插件生态](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)，包含实时演示，并现场回答了观众关于连接各类数据源最佳实践的问题。

## 用 Grafana 可视化 Microsoft Azure

我们借这场[如何在 Grafana 中可视化 Microsoft Azure 工作负载](https://grafana.com/go/webinar/visualize-microsoft-azure-with-grafana/?pg=blog&plcmt=body-txt)的研讨会，把插件讲得更深了一层。软件工程师 Andreas Christou 与 Adam Simpson 演示了如何用开源的 Azure Monitor 插件，通过 Grafana dashboard 可视化 Azure 数据。

## Grafana dashboard 设计入门

虽然搞清如何连接异构数据源、从而关联数据并缩短 MTTI/MTTR 很有帮助，但 dashboard 才是这一切汇总呈现的地方。Grafana Labs 高级解决方案工程师 Brandy Smith 讲解了[如何上手 Grafana dashboard 设计](https://grafana.com/go/webinar/getting-started-with-grafana-dashboard-design-amer/?pg=blog&plcmt=body-txt)，包括若干考量（例如目标受众、视觉层级与可访问性），以及对齐、尺寸、颜色、形状等等。这场研讨会以一次实时的 GeoMap dashboard 改造收尾。

> 💡 **译注**：MTTI（mean time to identify）与 MTTR（mean time to resolve）要分开看，这是这场研讨会方法论的骨架。传统上大家只盯 MTTR，但一个「两小时修好、其中一小时半在找问题」的链路，优化修复动作的收益远小于优化发现动作。把指标拆成两段之后，工具也对应分工：前半段靠关联查询（多数据源在同一屏上对齐时间轴）、靠告警与 SLO 燃烧率把噪声压下去；后半段才轮到 OnCall 的升级策略与值班表。这也是为什么插件那场和 dashboard 设计那场会被排在 MTTR 那场旁边——它们是同一个流程的上游。

## Grafana 研讨会：即将上线……

接下来几个月，我们准备了多场研讨会，主题包括 Grafana LGTM Stack 的入门与扩展、指标入门、又一期 dashboard 设计基础，当然还有更多插件内容！以下是最新排期：

- [用 Grafana 可视化 Google Cloud](https://grafana.com/go/webinar/google-cloud-visualization-with-grafana/?pg=blog&plcmt=body-txt) 3 月 7 日 | 09:30 PST、18:30 CET、17:30 UTC 来看看开源的 Google Cloud Monitoring（原 Stackdriver）插件，学习如何用 Grafana dashboard 可视化你的 Google Cloud 数据。
- [Grafana LGTM Stack 入门](https://grafana.com/go/webinar/getting-started-with-grafana-lgtm-stack/?pg=blog&plcmt=body-txt) 3 月 22 日 | 09:30 PDT、12:30 EDT、16:30 UTC 了解我们开放、可组合的 Grafana LGTM Stack 如何以「单一窗格」的方式充当你的集中式可观测性平台。
- [在 Grafana 中扩展并保护你的 Prometheus 指标](https://grafana.com/go/webinar/scaling-and-securing-prometheus-metrics-with-grafana-amer/?pg=blog&plcmt=body-txt) 3 月 30 日 | 11:00 PDT、14:00 EDT、18:00 UTC 我们会讲 Grafana Enterprise Metrics（GEM）如何成为为 Prometheus 指标提供统一视图的好方案，兼顾实时分析与历史分析。
- [用 Grafana LGTM Stack 扩展你的可观测性](https://grafana.com/go/webinar/scaling-your-observability-with-grafana-lgtm-stack/?pg=blog&plcmt=body-txt) 4 月 5 日 | 09:30 PDT、12:30 EDT、16:30 UTC 在这场 30 分钟的演示里，我们会展示如何用 Grafana Enterprise Stack 在几分钟内从零走到可观测性。
- [Grafana 指标入门：Prometheus、Grafana Mimir、Graphite 及更多](https://grafana.com/go/webinar/intro-to-metrics-with-grafana-prometheus-mimir-graphite-and-beyond/?pg=blog&plcmt=body-txt) 4 月 11 日 | 10:00 PDT、13:00 EDT、17:00 UTC 了解扩展指标系统时会遇到的挑战，重点关注 Prometheus、Grafana Mimir 与 Graphite。
- [Grafana dashboard 设计入门](https://grafana.com/go/webinar/getting-started-with-grafana-dashboard-design-emea/?pg=blog&plcmt=body-txt) 4 月 13 日 | 10:00 CEST、13:30 IST、08:00 UTC 进一步了解如何更好地确定受众与场景，从而做出有目的的 dashboard。
- [用 Grafana 插件统一数据：Datadog、Splunk、MongoDB 等等](https://grafana.com/go/webinar/unify-your-data-with-grafana-plugins-datadog-splunk-mongodb-amer/?pg=blog&plcmt=body-txt) 4 月 25 日 | 09:30 PDT、12:30 EDT、16:30 UTC 学习如何利用我们强大的插件生态，对异构数据源做可视化与分析。

完整的点播列表与即将开播的直播研讨会，请见我们的 [Webinars 页面](https://grafana.com/videos/?pg=blog&plcmt=body-txt)。

---

## 总结

- **LGTM 是这套内容的坐标系**：Loki 管日志、Grafana 管可视化、Tempo 管 trace、Mimir 管指标，四场点播基本都挂在这个组合的某个角上。
- **插件是「统一数据源」的实际手段**：Datadog、Splunk、MongoDB、Azure Monitor 这些内容不是各自孤立的集成，而是让分散的存储在同一屏上被关联查询。
- **MTTR 要拆成 MTTI + 修复两段**：研讨会把「更快发现」和「更快解决」分开讲，对应的是关联查询/告警与 OnCall 值班两套不同工具。
- **dashboard 设计是有方法论的**：受众、视觉层级、对齐、颜色、可访问性都可枚举，且以 GeoMap 现场改造作为可复用的示范流程。
- **排期看时间与版本**：3 月 22 日的 LGTM 入门、3 月 30 日的 GEM 指标扩展、4 月 11 日的指标入门是这条线的主干；时区以 PST/PDT、CET/CEST、UTC 标注，报名时注意折算。
