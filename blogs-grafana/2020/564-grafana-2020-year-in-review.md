# Grafana 2020 年度回顾

> 原文标题：Grafana 2020 year in review
> 原文链接：https://grafana.com/blog/grafana-2020-year-in-review/
> 发布日期：2020-12-22

---

## 核心要点

- Grafana 全球活跃安装量超过 60 万；2020 年共收到 362 位贡献者的 18,000 次 commit 与 3,699 个 pull request。
- v7.0（5 月）把追踪变成与指标、日志并列的一等公民，v7.3（10 月）接上自研追踪后端 Grafana Tempo。
- Tempo 的定位是「按 trace ID 查找」的存储，唯一依赖是对象存储（GCS/S3），因此运维成本和规模上限都由对象存储决定。
- v7.2 引入 Prometheus 专用变量 `$__rate_interval`，把 rate 查询窗口该取多大的判断从用户脑子里挪进了变量本身。
- v7.0 的新插件平台一年内长出 Splunk、Oracle、New Relic、Dynatrace、ServiceNow、Snowflake、MongoDB、Wavefront、GitHub 等数据源插件。
- Grafana Enterprise 与 Grafana Cloud 的落地案例覆盖零售数据分析（84.51°）、医学研究（DIFFERENCE Foundation）与葡萄酒灌装产线（Accolade Wines）。

## 导读

这篇是 Grafana 项目的年度复盘，回答的是「2020 年 Grafana 到底变了什么」。主线很清楚：v7.0 用新插件平台和原生追踪把 Grafana 从「指标看板」推向「指标 + 日志 + 追踪的统一前端」，v7.3 则用 Tempo 把追踪这条链路的后端也补齐。读完你会知道 2020 年四个版本各自补了哪块能力、`$__rate_interval` 为什么值得单独记住，以及 Grafana Labs 这一年的生态动作（企业版、云版、插件、CNCF 之外的自研存储）是怎么串起来的。

---

在充满挑战与变化的一年里，Grafana 在 2020 年迈出了很大一步。

[Grafana](https://grafana.com/grafana/?pg=grafana-2020-year-in-review&plcmt=in-text) 目前拥有超过 60 万个活跃安装，全球范围内有数百万个 dashboard 在运行。今年，在 362 位贡献者提交的 18,000 次 commit 和 3,699 个 pull request 之后，我们揭开了可观测性故事的新篇章。

5 月，我们推出了 [Grafana v7.0](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v7-0/?pg=grafana-2020-year-in-review&plcmt=in-text)，它在 Grafana 平台之上做了扩展：对现有用户更简单、更一致，对不熟悉 Grafana 的人也直观易用。Grafana 的创造者 Torkel Ödegaard 在首届 [GrafanaCONline](https://grafana.com/about/events/grafanacon/2020/?pg=grafana-2020-year-in-review&plcmt=in-text) 上完整演示了 Grafana v7.0。（该场次可[按需观看](https://grafana.com/go/grafanaconline/grafana-7.0-release/?isource=blog&pg=grafana-2020-year-in-review&plcmt=in-text)。）

此后五个月里，我们又发布了三个版本，一路带来新功能。

最近一次 [Grafana v7.3 发布](https://grafana.com/blog/2020/10/29/grafana-7.3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more/?pg=grafana-2020-year-in-review&plcmt=in-text) 的重头戏是对 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=grafana-2020-year-in-review&plcmt=in-text) 的支持——这是我们全新的开源分布式追踪系统。这项工作其实始于 Grafana v7.0：那时我们[把追踪变成了 Grafana 里的一等公民](https://grafana.com/blog/2020/05/22/new-in-grafana-7.0-trace-viewer-and-integrations-with-jaeger-and-zipkin/?pg=grafana-2020-year-in-review&plcmt=in-text)，与指标、日志并列，从而补齐了整个可观测性故事。那个版本包含了与 [Jaeger 和 Zipkin](https://grafana.com/blog/2020/05/22/new-in-grafana-7.0-trace-viewer-and-integrations-with-jaeger-and-zipkin/?pg=grafana-2020-year-in-review&plcmt=in-text) 的集成；到 10 月，我们又宣布了[与 AWS X-Ray 的集成](https://grafana.com/blog/2020/10/05/introducing-the-aws-x-ray-integration-with-grafana/?pg=grafana-2020-year-in-review&plcmt=in-text)。

今年秋天，在首届 ObservabilityCON 上，我们自豪地发布了 [Grafana Tempo](https://grafana.com/blog/2020/10/27/announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system/?pg=grafana-2020-year-in-review&plcmt=in-text)：一个易运维、高规模、低成本的分布式追踪系统，定位是健壮的 trace id 查找存储，唯一的依赖是对象存储（GCS/S3）。想了解 Grafana Tempo 如何[使用 exemplars](https://grafana.com/blog/2020/11/09/trace-discovery-in-grafana-tempo-using-prometheus-exemplars-loki-2.0-queries-and-more/?pg=grafana-2020-year-in-review&plcmt=in-text)，以及从 trace 跳到日志的工作流，可以按需观看我们在 ObservabilityCON 的场次 [“Tracing made simple with Grafana”](https://grafana.com/go/observabilitycon/2020/tracing-made-simple-with-grafana/?pg=blog&plcmt=body-txt)。

这一年下来，Grafana 前端的形状基本定型：同一个 dashboard 与 Explore 之下，挂着五类数据源。

![2020 年底 Grafana 的数据源版图：Prometheus 与 Loki 是既有的 metrics / logs 入口，Tempo 是自研 trace 存储，Jaeger、Zipkin、AWS X-Ray 通过 v7.0 起的原生集成接入。](/images/posts/grafana/564-grafana-2020-year-in-review/01-datasources.svg)

> 💡 **译注**：把 trace 做成「一等公民」的技术含义，不是加一个 trace 面板，而是让 trace 与 metrics、logs 共用同一套数据源抽象（datasource plugin）、同一套变量与同一套时间范围控件。这解释了两件事：一是为什么 v7.0 必须先有新插件平台——trace 后端（Jaeger、Zipkin、X-Ray、Tempo）的查询接口各不相同，只有把「数据源」变成可插拔的，接一个后端才不需要改 Grafana 主体；二是为什么 Tempo 敢于不做索引：查 trace 的入口来自别处（先看指标、从 exemplar 或日志里的 trace ID 跳过来），它只需要「按 ID 取」这一种能力。

[Grafana v7.2](https://grafana.com/blog/2020/09/23/grafana-v7.2-released-with-custom-date-formats-new-transforms-and-overrides/?pg=grafana-2020-year-in-review&plcmt=in-text) 引入的其他功能包括[自定义日期格式和新的转换（transformation）](https://grafana.com/blog/2020/09/23/grafana-v7.2-released-with-custom-date-formats-new-transforms-and-overrides/?pg=grafana-2020-year-in-review&plcmt=in-text)，例如 “Group By”——它允许按多个字段分组，并为其他字段添加任意数量的聚合。在 v7.1 中，团队推出了对 InfluxDB 查询的原生支持，以及[一个面向 Prometheus 的新特性](https://grafana.com/blog/2020/09/28/new-in-grafana-7.2-__rate_interval-for-prometheus-rate-queries-that-just-work/?pg=grafana-2020-year-in-review&plcmt=in-text)：它改进了过去那种朴素的 `$__interval` 变量，用老办法你得自己在查询里写逻辑（而且并不总是写得出来）。这个新的 Prometheus 专用变量叫 `$__rate_interval`，它内建了逻辑，总是能做对的事，连 Prometheus 新手都能在不知情的情况下受益。

> 💡 **译注**：`rate()` 的窗口必须覆盖至少两个采样点，否则区间内取不到数据、曲线会断成一段段空白。老办法是让用户拿 `$__interval` 再乘一个自己拍的数字（比如 `*4` 或 `*1.1`），乘少了丢点、乘多了把瞬时尖刺抹平。`$__rate_interval` 的做法是把「查询步长 + scrape interval + 余量」封装进变量，让窗口随 zoom 自动伸缩。这件事为什么重要：它把一个长期靠文档和经验传播的隐性知识，变成了 Grafana 替你做的默认行为——PromQL 里最容易写错的地方被产品层吸收掉了。

Grafana 团队今年推出的另一个改变游戏规则的功能，是 v7.0 里的[新插件平台](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/?pg=grafana-2020-year-in-review&plcmt=in-text#plugins-platform)，它让开发者能以指数级的速度构建高质量的自定义插件。（可观看我们的 webinar [“All about the plugins platform”](https://grafana.com/go/grafanaconline/grafana-plugins/?isource=blog&pg=grafana-2020-year-in-review&plcmt=in-text)。）自那以后，大量插件被加入 Grafana 和 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=grafana-2020-year-in-review&plcmt=in-text)，用新的数据源构建丰富的上下文。

- [Splunk 插件](https://grafana.com/blog/2020/02/18/everything-you-need-to-know-about-the-splunk-plugin-for-grafana/?pg=grafana-2020-year-in-review&plcmt=in-text)：对衡量系统健康度的底层指标提供灵活的[单窗格视图（single-pane view）](https://grafana.com/blog/2019/06/17/how-grafana-labs-is-democratizing-metrics-now/?pg=grafana-2020-year-in-review&plcmt=in-text)，让你能快速关联和排查，从而降低 [MTTR](https://grafana.com/blog/2019/07/02/pro-tips-how-to-decrease-mttr-and-increase-uptime-with-grafana-and-victorops/?pg=grafana-2020-year-in-review&plcmt=in-text)。
- [Oracle 企业插件](https://grafana.com/blog/2020/03/24/how-to-pull-oracle-data-and-stats-directly-into-grafana-dashboards-with-the-oracle-enterprise-plugin/?pg=grafana-2020-year-in-review&plcmt=in-text)：借助 GoLang 的 oci8 库，Oracle 插件可以把 Oracle 数据和统计直接拉进 Grafana dashboard。易用性、可扩展性，以及实时跨数据库混合查询的能力，使它成为分析与可视化工具箱里一件极强大的工具。
- [New Relic 插件](https://grafana.com/blog/2020/07/22/introducing-the-new-and-improved-new-relic-plugin-for-grafana/?pg=grafana-2020-year-in-review&plcmt=in-text)：New Relic 插件 2.0 最令人兴奋的变化，是可以用 [New Relic 查询语言](https://docs.newrelic.com/docs/query-data/nrql-new-relic-query-language/getting-started/introduction-nrql)（NRQL）创建[模板变量](https://grafana.com/docs/grafana/latest/variables/templates-and-variables/?pg=grafana-2020-year-in-review&plcmt=in-text)。
- [Dynatrace 企业插件](https://grafana.com/blog/2020/09/03/take-a-peek-inside-the-latest-version-of-the-dynatrace-enterprise-plugin-for-grafana/?pg=grafana-2020-year-in-review&plcmt=in-text)：把 Dynatrace 与 Grafana 集成后，你可以轻松用 [Metrics API v2](https://www.dynatrace.com/support/help/dynatrace-api/environment-api/metric-v2/) 数据和自定义指标做出对用户友好、可直接给管理层看的 dashboard。
- [ServiceNow 企业插件](https://grafana.com/blog/2020/10/01/new-features-in-the-servicenow-plugin-for-grafana-table-query-annotations-and-more/?pg=grafana-2020-year-in-review&plcmt=in-text)：一次更新让用户可以查询任意表，把事件（incident）、变更（change）或其他任何表的数据作为 annotation 可视化到面板上，还能把 ServiceNow 当作告警通知渠道。
- [Snowflake 企业插件](https://grafana.com/blog/2020/10/23/introducing-the-snowflake-enterprise-plugin-for-grafana/?pg=grafana-2020-year-in-review&plcmt=in-text)：一个由 Monaco 驱动、带类型提示的查询编辑器，支持 annotation 和告警，因此你可以把 Snowflake 里的事件叠在其他图之上，或者在 Snowflake 数据超出阈值时收到告警。
- [MongoDB 企业插件](https://grafana.com/blog/2020/11/02/introducing-the-mongodb-enterprise-plugin-for-grafana/?pg=grafana-2020-year-in-review&plcmt=in-text)：这个插件把 MongoDB 里存的所有数据（包括监控 MongoDB 自身的诊断指标）解锁给 Grafana 做可视化、探索和告警。
- [小时热图插件](https://grafana.com/blog/2020/06/16/plugin-showcase-the-hourly-heatmap-panel-built-on-grafanas-new-plugin-platform/?pg=grafana-2020-year-in-review&plcmt=in-text)：如果用户的系统全天都有活动，这个面板会很有用——它把一天中的小时数画在 Y 轴上，而 Grafana 内置的 heatmap 面板目前做不到这一点。
- [GitHub 插件](https://grafana.com/blog/2020/09/21/how-we-use-the-grafana-github-plugin-to-track-outstanding-pull-requests/?pg=grafana-2020-year-in-review&plcmt=in-text)：这个新插件让 Grafana 团队可以在内部跟踪自己待处理的 pull request。
- [Wavefront 企业插件](https://grafana.com/blog/2020/10/05/the-new-wavefront-enterprise-plugin-brings-the-high-scale-high-speed-saas-to-your-grafana-dashboards/?pg=grafana-2020-year-in-review&plcmt=in-text)：这个高规模、高查询速度的指标可观测性 SaaS 拥有一流的 histogram 支持、一流的查询语言，以及消费 Spring Boot 应用分布式追踪数据的易用特性。

今年我们还看到 Grafana 以各种新方式被不同行业使用。Grafana Enterprise 为 [84.51°](https://grafana.com/blog/2020/01/28/how-grafana-enterprise-helped-84.51-centralize-its-metrics-and-tell-a-holistic-story/?pg=grafana-2020-year-in-review&plcmt=in-text) 提供了更顺畅、更整体的指标方案——84.51° 是 Kroger 公司旗下的数据分析企业。[Grafana Cloud](https://grafana.com/products/cloud/?pg=grafana-2020-year-in-review&plcmt=in-text) 帮助 [DIFFERENCE Foundation](https://grafana.com/blog/2020/12/14/how-grafana-is-helping-the-difference-foundation-visualize-medical-data-in-their-fight-against-a-global-pandemic/?pg=grafana-2020-year-in-review&plcmt=in-text) 可视化来自移动血液实验室的医学数据，以监测可能导致肥胖、糖尿病和许多其他疾病的代谢功能障碍。（想免费试用 Grafana Cloud 30 天，点[这里](https://grafana.com/auth/sign-up/create-user?cta=prod-cloud-hero-btn-1&pg=grafana-2020-year-in-review&plcmt=in-text)。）最后，Grafana dashboard 还帮 [Accolade Wines](https://grafana.com/blog/2020/04/20/how-ml6-used-grafana-to-deliver-a-200-roi-for-accolade-wines/?pg=grafana-2020-year-in-review&plcmt=in-text) 找出了全球各灌装厂可以在哪些环节减少生产浪费。

无论你是用 Grafana 在隔离期间监控酸种酵母（对，[真有人这么干](https://grafana.com/blog/2020/06/17/how-to-monitor-a-sourdough-starter-with-grafana/?pg=grafana-2020-year-in-review&plcmt=in-text)），还是把一家财富 500 强企业零散的数据源集中到一块易用的 dashboard 上，我们都要感谢活跃的社区，Grafana Labs CEO Raj Dutt 称其为「我们的超能力（our superpower）」。我们期待在 2021 年及以后与更多贡献者协作！

#### Grafana 资源

**演讲与网络研讨会**

[GrafanaCONline 2020: Grafana 7.0](https://grafana.com/go/grafanaconline/grafana-7.0-release/?isource=blog&pg=grafana-2020-year-in-review&plcmt=in-text)

[GrafanaCONline 2020: Grafana 插件](https://grafana.com/go/grafanaconline/grafana-plugins/?isource=blog&pg=grafana-2020-year-in-review&plcmt=in-text)

[GrafanaCONline 2020: Grafana 里强大的图形表达能力](https://grafana.com/go/observabilitycon/2020/tracing-made-simple-with-grafana/?isource=blog&pg=grafana-2020-year-in-review&plcmt=in-text)

[GrafanaCONline 2020: Grafana 插件](https://grafana.com/go/grafanaconline/grafana-plugins/?isource=blog&pg=grafana-2020-year-in-review&plcmt=in-text)

[ObservabilityCON 2020: Grafana——开放且可组合的可观测性平台](https://grafana.com/go/observabilitycon/2020/grafana-the-open-and-composable-observability-platform/?isource=blog&pg=grafana-2020-year-in-review&plcmt=in-text)

[ObservabilityCON 2020: 用日志做可观测性与 Grafana](https://grafana.com/go/observabilitycon/2020/observability-with-logs-grafana/?isource=blog&pg=grafana-2020-year-in-review&plcmt=in-text)

[ObservabilityCON 2020: 用 Grafana 让追踪变简单](https://grafana.com/go/observabilitycon/2020/tracing-made-simple-with-grafana/?isource=blog&pg=grafana-2020-year-in-review&plcmt=in-text)

**博客文章**

[Grafana 7.3 发布：支持 Grafana Tempo 追踪系统、新配色、dashboard 查看者实时更新等](https://grafana.com/blog/2020/10/29/grafana-7.3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more/?pg=grafana-2020-year-in-review&plcmt=in-text)

[Grafana 7.2 新增：$\_\_rate\_interval，让 Prometheus rate 查询直接可用](https://grafana.com/blog/2020/09/28/new-in-grafana-7.2-__rate_interval-for-prometheus-rate-queries-that-just-work/?pg=grafana-2020-year-in-review&plcmt=in-text)

[Grafana v7.2 发布：自定义日期格式、新的转换与覆盖](https://grafana.com/blog/2020/09/23/grafana-v7.2-released-with-custom-date-formats-new-transforms-and-overrides/?pg=grafana-2020-year-in-review&plcmt=in-text)

[Grafana 7.1 新增：用 InfluxDB 与 Flux 查询支持获得新洞察](https://grafana.com/blog/2020/08/11/new-in-grafana-7.1-gain-new-data-insights-with-influxdb-and-flux-query-support/?pg=grafana-2020-year-in-review&plcmt=in-text)

[Grafana v7.1 发布：InfluxDB 与 Elasticsearch 数据源新特性、table panel 转换等](https://grafana.com/blog/2020/07/17/grafana-v7.1-released-new-features-for-influxdb-and-elasticsearch-data-sources-table-panel-transformations-and-more/?pg=grafana-2020-year-in-review&plcmt=in-text)

[Grafana 7.0 的企业版新特性：使用洞察与用户在场指示器](https://grafana.com/blog/2020/07/07/new-enterprise-features-in-grafana-7.0-usage-insights-and-user-presence-indicator/?pg=grafana-2020-year-in-review&plcmt=in-text)

[Grafana 7.0 新增：面向所有支持查询的可视化的数据转换](https://grafana.com/blog/2020/06/11/new-in-grafana-7.0-data-transformations-for-all-visualizations-that-support-queries/?pg=grafana-2020-year-in-review&plcmt=in-text)

[Grafana 7.0 新增：trace viewer 与 Jaeger、Zipkin 集成](https://grafana.com/blog/2020/05/22/new-in-grafana-7.0-trace-viewer-and-integrations-with-jaeger-and-zipkin/?pg=grafana-2020-year-in-review&plcmt=in-text)

[Grafana v7.0 发布：新插件架构、可视化、转换、原生追踪支持等](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/?pg=grafana-2020-year-in-review&plcmt=in-text)

[为 Grafana 引入 Snowflake 企业插件](https://grafana.com/blog/2020/10/23/introducing-the-snowflake-enterprise-plugin-for-grafana/?pg=grafana-2020-year-in-review&plcmt=in-text)

[新的 Wavefront 企业插件把这个高规模、高速度的 SaaS 带进你的 Grafana dashboard](https://grafana.com/blog/2020/10/05/the-new-wavefront-enterprise-plugin-brings-the-high-scale-high-speed-saas-to-your-grafana-dashboards/?pg=grafana-2020-year-in-review&plcmt=in-text)

[Grafana 的 ServiceNow 插件新特性：表查询、annotation 等](https://grafana.com/blog/2020/10/01/new-features-in-the-servicenow-plugin-for-grafana-table-query-annotations-and-more/?pg=grafana-2020-year-in-review&plcmt=in-text)

[为 Grafana 引入全新改进的 New Relic 插件](https://grafana.com/blog/2020/07/22/introducing-the-new-and-improved-new-relic-plugin-for-grafana/?pg=grafana-2020-year-in-review&plcmt=in-text)

[插件展示：构建在 Grafana 新插件平台之上的小时热图面板](https://grafana.com/blog/2020/06/16/plugin-showcase-the-hourly-heatmap-panel-built-on-grafanas-new-plugin-platform/?pg=grafana-2020-year-in-review&plcmt=in-text)

[如何用 Oracle 企业插件把 Oracle 数据和统计直接拉进 Grafana dashboard](https://grafana.com/blog/2020/03/24/how-to-pull-oracle-data-and-stats-directly-into-grafana-dashboards-with-the-oracle-enterprise-plugin/?pg=grafana-2020-year-in-review&plcmt=in-text)

[关于 Grafana 的 Splunk 插件你需要知道的一切](https://grafana.com/blog/2020/02/18/everything-you-need-to-know-about-the-splunk-plugin-for-grafana/?pg=grafana-2020-year-in-review&plcmt=in-text)

[Grafana 如何帮助 DIFFERENCE Foundation 在抗击全球疫情中可视化医学数据](https://grafana.com/blog/2020/12/14/how-grafana-is-helping-the-difference-foundation-visualize-medical-data-in-their-fight-against-a-global-pandemic/?pg=grafana-2020-year-in-review&plcmt=in-text)

[Hiya 如何迁移到 Grafana Cloud 以降低成本并重新掌控指标](https://grafana.com/blog/2020/06/04/how-hiya-migrated-to-grafana-cloud-to-cut-costs-and-gain-control-over-its-metrics/?pg=grafana-2020-year-in-review&plcmt=in-text)

[ML6 如何用 Grafana 为 Accolade Wines 交付 200% 的 ROI](https://grafana.com/blog/2020/04/20/how-ml6-used-grafana-to-deliver-a-200-roi-for-accolade-wines/?pg=grafana-2020-year-in-review&plcmt=in-text)

[SkySilk Cloud Services 如何使用 Grafana dashboard](https://grafana.com/blog/2020/02/27/how-skysilk-cloud-services-uses-grafana-dashboards/?pg=grafana-2020-year-in-review&plcmt=in-text)

[Grafana Enterprise 如何帮助 84.51° 集中管理指标并讲出一个整体的故事](https://grafana.com/blog/2020/01/28/how-grafana-enterprise-helped-84.51-centralize-its-metrics-and-tell-a-holistic-story/?pg=grafana-2020-year-in-review&plcmt=in-text)

---

## 总结

- **2020 年的主线是「补齐第三种信号」**：v7.0 让 trace 能与指标、日志并排查看，v7.3 接上 Tempo 之后，追踪从「能看」变成「有自研后端可存」。这一步决定了 Grafana 之后两年的产品形状。
- **Tempo 的设计取舍值得记住**：不做全文索引、不解析 span，只靠 trace ID 直查对象存储。代价是只能按 ID（或通过 exemplars 从指标跳过来）找 trace，换到的是几乎线性的成本扩展能力。
- **`$__rate_interval` 是「把经验固化成默认值」的样本**：rate 窗口该乘几倍长期靠口头传授，现在由变量算；升级到 7.2 后应主动把老 dashboard 里的 `$__interval * 1.1` 之流替换掉。
- **插件平台是这一年的复利来源**：平台在 v7.0 落地，随后一年内十来个企业级数据源插件密集出现，扩展成本从「改 Grafana 源码」降到「写一个后端插件」。
- **生态动作与版本节奏是配套的**：企业版补治理与权限、云版补托管运维、OSS 补能力，三者共用同一批插件与同一套查询语言——这也是案例能横跨零售、医学、制造业的原因。
- 一句话：2020 年 Grafana 从「最好的指标可视化前端」变成了「三种信号都能进、都能关联的开放平台」。
