# 2021 年 Grafana 最受欢迎的 18 个数据源插件

> 原文标题：The 18 most popular data source plugins for Grafana in 2021
> 原文链接：https://grafana.com/blog/the-18-most-popular-data-source-plugins-for-grafana-in-2021/
> 发布日期：2021-11-09

---

## 核心要点

- Grafana 2021 年有超过 **80 万个**活跃安装，`grafana.com` 的插件页在当年收到接近 **250 万**次独立浏览（已排除 bot）。
- Grafana 通过插件可与 **100 多个**数据源互通，用户不必把数据先抽出来、加载或转换就能直接建 dashboard。
- 榜单顶部是传统监控类应用（Zabbix、Prometheus、Splunk、Datadog、New Relic）与关系型/时序数据库（MySQL、InfluxDB、Oracle、MongoDB、Snowflake）。
- 榜单的「意外项」更能说明趋势：Google Sheets、JSON、GitHub、Jira 这类非传统 IT 数据源进入前十，说明工程师在自建可观测性方案而不是接受「一刀切」产品。
- 结论指向一个判断：需求正在从「通用监控数据源」扩散到业务与研发过程数据，可观测性策略越来越多地建立在 metrics、logs、traces 三支柱的多种变体之上。

## 导读

这是一篇借着 ObservabilityCON 2021 开幕发布的数据观察文章，不是产品公告，也没有性能数字或架构细节。它做的事情很朴素：翻出 grafana.com 插件页一年的 Google Analytics，按页面浏览量排出最受欢迎的 18 个数据源插件，然后解释这份榜单透露了什么。有意思的不是 Zabbix 和 Prometheus 出现在榜上，而是 Google Sheets 和 Jira 也出现在榜上——那说明 Grafana 的用户群已经从「运维看机器指标」扩展到「研发看业务流程」。读完你会知道这个插件生态的广度和它背后的产品哲学，也能判断「大帐篷」策略对自己团队意味着什么。

---

作为一个可组合的解决方案，Grafana 让你把数据原生地搬进 dashboard，而不必经历抽取、加载、转换。我们相信「大帐篷」（big tent）哲学——让你选择最适合自己可观测性策略的工具；借助插件，[Grafana](https://grafana.com/oss/?pg=blog&plcmt=in-text) 可以与[100 多个数据源](https://grafana.com/grafana/plugins/?pg=blog&plcmt=in-text)互通。我们在用户可观测性旅程的当前位置与他们相遇，帮助放大他们已有的 IT 投资，同时提供一套完全可定制、易于消费和消化的可观测性体验。

今天 [ObservabilityCON](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 开幕，我们很高兴用这场为期三天的线上活动欢迎可观测性社区，一起交流想法、最佳实践以及生态内的最新进展。

除了举办[20 多场 session](https://grafana.com/blog/2021/10/06/the-observabilitycon-2021-agenda-is-live/?pg=blog&plcmt=in-text)、邀请世界各地讲者分享，以及[发布新特性](https://grafana.com/go/observabilitycon/2021/keynote/?pg=blog&plcmt=in-text)，我们还想分享一些关于 Grafana 最受欢迎数据源的观察——以及它揭示了可观测性当前的什么状态。

## 众多数据源，众多洞察

Grafana 有超过 80 万个活跃安装和一个非常活跃的社区，[grafana.com](https://grafana.com/?pg=the-18-most-popular-data-source-plugins-for-grafana-in-2021&plcmt=in-text) 的[插件页](https://grafana.com/grafana/plugins/?pg=blog&plcmt=in-text)在 2021 年到目前为止获得了接近 250 万次独立页面浏览（不含 bot）。我们翻查了 Google Analytics 数据，整理出下面这份按页面浏览量排序的插件与数据源类型清单。排名不分先后：

- 监控类应用：Zabbix、Prometheus、[Splunk](https://grafana.com/blog/2021/02/08/the-splunk-plugin-for-grafana-now-supports-data-links-for-jumping-directly-from-logs-to-traces/?pg=the-18-most-popular-data-source-plugins-for-grafana-in-2021&plcmt=in-text)、[Datadog](https://grafana.com/solutions/datadog/visualize/?pg=the-18-most-popular-data-source-plugins-for-grafana-in-2021&plcmt=in-text)、[New Relic](https://grafana.com/blog/2020/07/22/introducing-the-new-and-improved-new-relic-plugin-for-grafana/?pg=the-18-most-popular-data-source-plugins-for-grafana-in-2021&plcmt=in-text)
- Google Sheets（是的，真的：可以用 Google Sheets 建 dashboard！）
- JSON，最常用的数据格式
- Kubernetes，微服务事实上的标准编排平台
- [Azure Monitor](https://grafana.com/docs/grafana/latest/datasources/azuremonitor/?pg=blog&plcmt=in-text)，用于监控 Azure 云中应用与服务的可用性和性能
- [AWS X-Ray](https://grafana.com/blog/2020/10/05/introducing-the-aws-x-ray-integration-with-grafana/?pg=the-18-most-popular-data-source-plugins-for-grafana-in-2021&plcmt=in-text)，一个分布式追踪服务
- [Redis](https://grafana.com/blog/2021/05/24/new-plugins-connect-almost-all-of-redis-for-monitoring-and-visualization-in-grafana/?pg=the-18-most-popular-data-source-plugins-for-grafana-in-2021&plcmt=in-text)，开源内存数据存储
- 数据库：[MongoDB](https://grafana.com/blog/2020/11/02/introducing-the-mongodb-enterprise-plugin-for-grafana/?pg=the-18-most-popular-data-source-plugins-for-grafana-in-2021&plcmt=in-text)、InfluxDB、[Oracle](https://grafana.com/blog/2020/03/24/how-to-pull-oracle-data-and-stats-directly-into-grafana-dashboards-with-the-oracle-enterprise-plugin/?pg=the-18-most-popular-data-source-plugins-for-grafana-in-2021&plcmt=in-text)、MySQL
- [GitHub](https://grafana.com/blog/2020/09/21/how-we-use-the-grafana-github-plugin-to-track-outstanding-pull-requests/?pg=the-18-most-popular-data-source-plugins-for-grafana-in-2021&plcmt=in-text)，获取软件开发相关的数据
- [Snowflake](https://grafana.com/blog/2020/10/23/introducing-the-snowflake-enterprise-plugin-for-grafana/?pg=the-18-most-popular-data-source-plugins-for-grafana-in-2021&plcmt=in-text)，基于云的数据存储与分析平台
- [Jira](https://grafana.com/blog/2021/03/30/want-to-visualize-software-development-insights-with-grafana-with-our-new-jira-enterprise-plugin-you-can/?pg=the-18-most-popular-data-source-plugins-for-grafana-in-2021&plcmt=in-text)，用于项目管理与洞察开发流程

那些「老面孔」都得到了充分体现：流行的监控应用和传统数据库。但榜单的其余部分展示了用户正在部署的数据源有多广。它也反映出在云服务灵活性的推动下，分布式系统和[微服务](https://grafana.com/blog/2019/12/03/kubecon-recap-cloud-native-architecture-monoliths-or-microservices/?pg=the-18-most-popular-data-source-plugins-for-grafana-in-2021&plcmt=in-text)的增长趋势（说的就是你，Kubernetes）。今天，组织在同时使用几十个应用和工具，开源的与商业的都有。他们在云平台上打地基，同时把这些平台部署在自建机房、托管机房（co-lo）、区域分布式数据中心，以及越来越多地部署在边缘。

> 💡 **译注**：这里所谓的「大帐篷」（big tent）是 Grafana 的一个产品立场，而不是技术架构。它意味着 Grafana 不要求用户把数据搬进自家存储，而是提供统一的查询与可视化层，用插件去适配每一种数据源。这样做的代价是查询性能受下游系统限制、跨源关联要靠 dashboard 拼接；收益是用户不必为了一块大屏而放弃已有的监控投资。榜单里 Google Sheets 与 Jira 的出现，正是这个策略的直接证据——它们都不是运维工具，却都进了前十。

这一切清楚地表明，工程师强烈希望打造更定制的可观测性方案，而不是将就于通用的「一版适配多数人」产品。社区对插件的需求正在超出 JSON、CSV 这类传统 IT 数据源，可观测性策略建立在 [三大支柱](https://grafana.com/blog/2019/10/21/whats-next-for-observability/?pg=the-18-most-popular-data-source-plugins-for-grafana-in-2021&plcmt=in-text)——metrics、logs、traces——的许多不同变体之上。

但当格局不断变化与扩张时，有一件事始终不变：凭借我们庞大（且持续增长）的插件清单，Grafana 提供了一套简单而有弹性的方案，支持任何组织在监控、观测和管理其应用与工具时的各种不同需求。

---

## 总结

- **榜单头部的构成符合预期**：Zabbix、Prometheus、Splunk、Datadog、New Relic 与 MySQL、InfluxDB、Oracle、MongoDB 代表「传统监控 + 数据库」这条主线，说明存量的监控投资并没有被抛弃。
- **真正有信息量的是尾部**：Google Sheets、JSON、GitHub、Jira 进入榜单，意味着 Grafana 已经在承载研发过程与业务数据，而不只是机器指标。
- **「大帐篷」是策略选择而非技术选择**：Grafana 不做数据搬运，只做查询与可视化的统一层，因此能把异构数据源并到一个 dashboard 上，代价是查询能力受下游制约。
- **Kubernetes 上榜与微服务趋势互为因果**：容器化带来大量短生命周期的对象与标签维度，这正是「用 dashboard 拼视图」这种模式最适合的场景。
- 一句话：这份榜单与其说是插件排行，不如说是一张「2021 年可观测性数据源真实分布图」——通用监控仍是主流，但边界正在向业务与研发过程扩张。
