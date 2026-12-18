# 视频：Grafana Enterprise 中 New Relic 数据源插件的三大功能

> 原文标题：Video: Top 3 features of the New Relic data source plugin for Grafana Enterprise
> 原文链接：https://grafana.com/blog/video-top-3-features-of-the-new-relic-data-source-plugin-for-grafana-enterprise/
> 发布日期：2022-03-30

---

## 核心要点

- New Relic 数据源插件随 Grafana Cloud 账号或 Grafana Enterprise 授权提供，不需要额外采购。
- 插件同时支持 Data Explorer 的「点选式」建图和直接粘贴 NRQL 查询两种方式，New Relic 里现成的查询可以原样搬进 Grafana。
- 支持用 NRQL 生成模板变量，一次点击即可拉出 New Relic 中全部应用名，把仪表盘变成可切换的交互式视图。
- 最大价值在于「并排」：New Relic 数据可以和 Prometheus、ServiceNow、Jira、GitHub、Splunk、Datadog 出现在同一块仪表盘上。
- 任一数据源触发告警，都能把告警链接回同一块仪表盘，再从那里下钻到具体数据集。

## 导读

一篇三分钟的插件速览：Grafana Labs 与 New Relic 长期合作，这个数据源插件让已经同时使用两边产品的团队不必二选一。视频演示了三条路径——直接查数据、用模板变量做交互、以及与其它数据源并排关联，分别对应「能看到」「能切换」「能串起来」三个层次。适合已经在用 New Relic、又在用 Grafana 做统一视图的团队评估要不要装。

---

Grafana Labs 和 New Relic [合作历史悠久](https://grafana.com/blog/2020/08/10/a-conversation-about-grafana-labs-new-partnership-with-new-relic/?pg=blog&plcmt=body-txt)，双方一直在推动跨产品的能力打通，让同时使用 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 与 [New Relic](https://newrelic.com/) 的共同客户受益。

面向 Grafana 的 [New Relic 数据源插件](https://grafana.com/grafana/plugins/grafana-newrelic-datasource/?pg=video-top-3-features-of-the-new-relic-data-source-plugin-for-grafana-enterprise&plcmt=in-text)也不例外——拥有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 授权的用户即可使用。在这段简短的教程视频里，我们不仅演示了在 Grafana 中配置 New Relic 数据源插件有多简单，还展示了该插件三个最受欢迎的能力。

> 💡 **译注**：数据源插件在这里承担的角色是「查询翻译层」，而不是「数据搬运层」。Grafana 的查询编辑器把面板请求翻译成 NRQL 发回 New Relic 的 API，数据仍然留在 New Relic 侧，Grafana 只负责渲染。所以它带来的收益是「统一视图」而非「数据归集」——想长期留存或跨源关联原始数据，仍要靠 Grafana Cloud 之类的专用存储。

## 1. 轻松访问 New Relic 数据

你可以用 Data Explorer 的「点选式」方式创建图表，也可以直接写 NRQL——New Relic 的查询语言。举例来说，如果你在 New Relic UI 里已经有一条查询，直接复制粘贴到 Grafana 的查询编辑器里就能用。视频里可以看到，为了让数据图例的呈现更清楚，我们对那条 NRQL 查询做了一点小改动。

## 2. 用 NRQL 做模板变量

New Relic 数据源插件的第二个亮点是对模板变量的支持。一次点击选定 New Relic 数据源，Grafana 就会返回一条建议的 NRQL 查询，把 New Relic 的 Transaction 数据表中所有应用名都列出来。有了模板变量，你可以在 Grafana 里做出更动态的仪表盘，比如这个 [Grafana Enterprise 演示](https://se-demo.grafana.net/d/O0ooIionz/new-relic-template-variables?orgId=1&var-appName=Fulfillment%20Service&from=now-3h&to=now)。

## 3. 统一你的数据

New Relic 数据源插件让你可以把 New Relic 数据与组织内的其他数据源并排可视化，例如 Prometheus、[ServiceNow](https://grafana.com/grafana/plugins/grafana-servicenow-datasource/?pg=blog&plcmt=body-txt)、[Jira](https://grafana.com/grafana/plugins/grafana-jira-datasource/?pg=blog&plcmt=body-txt)、GitHub、[Splunk](https://grafana.com/grafana/plugins/grafana-splunk-datasource/?pg=blog&plcmt=body-txt) 和 [Datadog](https://grafana.com/grafana/plugins/grafana-datadog-datasource/?pg=blog&plcmt=body-txt)。把多个数据源放进同一个统一视图，你就能借助组织里已有的工具，更完整地理解某个服务或应用的实际表现。此外，这些数据源中任何一个触发告警，你都可以把告警链接回同一块仪表盘获得整体视图，再下钻到上面提到的任一数据集查看细节。

## 进一步了解 New Relic 插件

New Relic 数据源插件面向拥有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 授权的用户提供。更多信息与上手方式，请看 [New Relic 解决方案页面](https://grafana.com/solutions/new-relic/visualize/?pg=blog&plcmt=body-txt)，或者[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=NewRelic&pg=blog&plcmt=body-txt)。

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——* *[现在注册即可获得 Grafana Cloud Pro 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt&cta=Newrelic)**，包含不限量的 metrics、logs、traces 与用户数、长期留存，以及一个 Enterprise 插件的使用权。*

---

## 总结

- **插件是查询翻译层**：Grafana 把面板请求翻成 NRQL 发给 New Relic API，数据不搬家，换来的是一块统一的仪表盘。
- **迁移成本很低**：New Relic 里已有的 NRQL 可以复制粘贴直接跑，必要时只微调图例呈现。
- **模板变量让它从「看板」变成「控制台」**：用 NRQL 拉出应用名列表，一个变量就能切换整块仪表盘的视角。
- **并排能力才是差异化**：与 Prometheus、Jira、GitHub、Datadog 同屏，把「应用侧 APM」和「基础设施侧指标」对齐到同一个时间轴上比较。
- 适用边界：需要 Grafana Cloud 账号或 Grafana Enterprise 授权；如果目标是把数据长期留存在自建存储里，这个插件解决不了。
