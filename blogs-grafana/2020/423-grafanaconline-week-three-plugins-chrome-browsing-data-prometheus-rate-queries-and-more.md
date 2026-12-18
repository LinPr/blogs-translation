# GrafanaCONline 第三周：插件、Chrome 浏览数据、Prometheus rate 查询，以及更多

> 原文标题：GrafanaCONline week three: Plugins, Chrome browsing data, Prometheus rate queries, and more
> 原文链接：https://grafana.com/blog/grafanaconline-week-three-plugins-chrome-browsing-data-prometheus-rate-queries-and-more/
> 发布日期：2020-05-27

---

## 核心要点

- GrafanaCONline 进入第三周，也是最后一周，从 2020-05-27 开始。
- 当天两场：Dominik Prokop 的 Grafana plugins（PT 9:30）、Matti Paksula 的 Chrome browsing data to Grafana（PT 10:30）。
- 两场相隔一小时：16:30 UTC 与 17:30 UTC，对应北京时间次日 00:30 与 01:30。
- 本周稍后还有 Prometheus rate queries、Grafana Cloud 的 Graphite 与 Metrictank、社区与文档等场次。
- 所有场次的点播视频都汇总在 GrafanaCONline 2020 的日程页，Slack 的 `#grafanaconline` 频道负责现场问答。

## 导读

这是一篇纯议程公告，回答的是「最后一周还有什么值得看」。它没有技术内容，价值在于给出了 2020 年 GrafanaCONline 的收尾结构：插件体系、把浏览器行为数据灌进 Grafana 的演示、Prometheus `rate()` 的用法讲解，以及 Cloud 侧 Graphite/Metrictank 的现状更新。读完你会知道这一周的时间安排，以及哪几场和 Grafana 7.0 的新插件架构直接相关——这正是当时刚发布、最需要解释的那部分。

---

GrafanaCONline 的第三周、也是最后一周今天开始！希望你能赶上我们全部的精彩[线上场次](https://grafana.com/about/events/grafanacon/2020/?isource=blog&pg=grafanaconline-week-three-plugins-chrome-browsing-data-prometheus-rate-queries-and-more&plcmt=in-text#schedule)。

如果你错过了任何场次（或者想再看一遍），视频可以在[这里](https://grafana.com/about/events/grafanacon/2020/?isource=blog&pg=grafanaconline-week-three-plugins-chrome-browsing-data-prometheus-rate-queries-and-more&plcmt=in-text#schedule)点播。

今天接下来有这些内容：

- [Grafana plugins](https://grafana.com/go/grafanaconline/grafana-plugins/?isource=blog&pg=grafanaconline-week-three-plugins-chrome-browsing-data-prometheus-rate-queries-and-more&plcmt=in-text)，演讲者是 Grafana Labs 软件工程师 **Dominik Prokop**，时间 9:30am PT / 12:30pm ET / 16:30 UTC
- [Chrome browsing data to Grafana – as you browse](https://grafana.com/go/grafanaconline/chrome-browsing-data-to-grafana-as-you-browse/?isource=blog&pg=grafanaconline-week-three-plugins-chrome-browsing-data-prometheus-rate-queries-and-more&plcmt=in-text)，演讲者是 [supervisor.com](http://supervisor.com) CTO **Matti Paksula**，时间 10:30am PT / 1:30pm ET / 17:30 UTC

本周稍后还会有这些演讲：[Prometheus rate 查询](https://grafana.com/go/grafanaconline/prometheus-rate-queries-in-grafana/?isource=blog&pg=grafanaconline-week-three-plugins-chrome-browsing-data-prometheus-rate-queries-and-more&plcmt=in-text)、[Grafana Cloud 的 Graphite 与 Metrictank](https://grafana.com/go/grafanaconline/whats-new-with-graphite-and-metrictank/?isource=blog&pg=grafanaconline-week-three-plugins-chrome-browsing-data-prometheus-rate-queries-and-more&plcmt=in-text)、[社区与文档](https://grafana.com/go/grafanaconline/community-and-documentation/?isource=blog&pg=grafanaconline-week-three-plugins-chrome-browsing-data-prometheus-rate-queries-and-more&plcmt=in-text)，以及更多。

> 💡 **译注**：把「插件」和「社区与文档」两场放在同一周不是巧合。Grafana 7.0 的最大结构变化就是重写了插件架构（新插件要经后端签名的 Angular 替代方案、面板插件的新 API），这意味着所有存量第三方插件都面临迁移。官方在这个时间点安排插件专场，实质是在给生态打预防针：新架构的收益是性能与安全，成本是插件作者必须改代码。同期的文档场次也是同一件事的另一面——架构变了，文档得跟着重写。

别忘了，活动期间你可以在 Slack 上与 Grafana 社区交流、获取 Grafana Labs 团队的最新消息，并参加演讲后的现场问答。在[这里](https://slack.grafana.com/?pg=grafanaconline-week-three-plugins-chrome-browsing-data-prometheus-rate-queries-and-more&plcmt=in-text)注册并加入 `#grafanaconline` 频道。

---

## 总结

- **这是一篇议程公告，不含技术内容**：唯一的硬信息是时间和场次，适合用来确认「还剩哪几场没看」。
- **第三周的主题集中在生态与用法**：插件讲架构迁移，rate 查询讲 PromQL 的正确姿势，Graphite/Metrictank 讲 Cloud 侧存量用户的技术路线。
- **时区换算容易出错**：原文只给了 PT/ET/UTC 三种，16:30 UTC 对应北京时间次日 00:30，跨时区参会要按 UTC 换算。
- **点播与问答分在两个地方**：视频在日程页，现场问答在 Slack 的 `#grafanaconline`，事后无法回放问答环节。
- 一句话：最后一周没有发布，只有讲解——把 Grafana 7.0 已经发生的变化逐条解释给用户。

