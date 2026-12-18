# GrafanaCONline 第一天回顾：Grafana Labs 管理层的开幕主题演讲

> 原文标题：GrafanaCONline Day 1 recap: Opening keynote with Grafana Labs leadership
> 原文链接：https://grafana.com/blog/grafanaconline-day-1-recap-opening-keynote-with-grafana-labs-leadership/
> 发布日期：2020-05-15

---

## 核心要点

- 开幕主题演讲由三人分工：Raj Dutt 讲 Grafana Labs 与 GrafanaCon 的历史、Tom Wilkie 讲 Grafana Cloud 平台组件、Torkel Ödegaard 讲 Grafana 项目本身的演进。
- Tom Wilkie 覆盖的 Cloud 组件包括 Loki、Cortex、Metrictank、Grafana Agent 和 worldPing，这基本是 2020 年 Grafana Cloud 的全部后端拼图。
- Torkel 的叙事起点是 2014 年 1 月 1 日他关于 Grafana 的第一条推文，终点是即将发布的 7.0。
- 官方在这场演讲中正式确认活跃 Grafana 安装量突破 55 万。
- 第二天（5 月 15 日）的两场是 worldPing（Anthony Woods）与工业 4.0 场景的 Grafana 开源实现（René de Theije）。

## 导读

这是 GrafanaCONline 第一天的回顾，本质是开幕主题演讲的摘要。三个人各讲一段：公司史、Cloud 后端、项目史，因此这篇的价值不在于技术细节，而在于它给出了 Grafana Labs 在 2020 年 5 月时自我叙述的产品全景——哪些组件被算作「Cloud 平台」，哪些被当作历史资产来讲。读完你会知道那场演讲的骨架，以及为什么 Metrictank、Cortex、Loki 会被放进同一页 PPT。

---

GrafanaCONline 正在直播！希望你能赶上我们接下来几周安排的精彩场次。

会议昨天以[一场主题演讲](https://grafana.com/go/grafanaconline/opening-keynote-yesterday-today-and-tomorrow/?isource=blog&pg=grafanaconline-day-1-recap-opening-keynote-with-grafana-labs-leadership&plcmt=in-text)开场，演讲者是 Grafana 创造者 Torkel Ödegaard、Grafana Labs CEO Raj Dutt 以及产品副总裁（也是 Cortex 联合创造者）Tom Wilkie。

Raj 带大家走了一趟回忆之旅，讲述 Grafana Labs（以及 GrafanaCon）至今的历史，并展示了社区里一些很酷的 dashboard。Tom 讲了 [Grafana Cloud 指标与日志 SaaS 平台](https://grafana.com/products/cloud/?pg=grafanaconline-day-1-recap-opening-keynote-with-grafana-labs-leadership&plcmt=in-text)的进展，涉及 Loki、Cortex、Metrictank、Grafana Agent 和 worldPing。Torkel 则讲述 Grafana 项目的故事——从 2014 年 1 月 1 日他关于它的第一条推文，到对即将发布的 7.0 的一些预告。

另外还有一条大新闻：活跃 Grafana 安装量已突破 55 万。

如果你错过了主题演讲，可以在[这里](https://grafana.com/go/grafanaconline/opening-keynote-yesterday-today-and-tomorrow/?isource=blog&pg=grafanaconline-day-1-recap-opening-keynote-with-grafana-labs-leadership&plcmt=in-text)看点播。用邮箱登录一次之后，你就能访问 GrafanaCONline 的全部演讲。

敬请关注今天的场次：

- [worldPing](https://grafana.com/go/grafanaconline/worldping/?isource=blog&pg=grafanaconline-day-1-recap-opening-keynote-with-grafana-labs-leadership&plcmt=in-text)，演讲者是 Grafana Labs 联合创始人兼 CTO Anthony Woods
- [Fillet your herrings using Grafana: an open source implementation for Industry 4.0](https://grafana.com/go/grafanaconline/fillet-your-herrings-using-grafana-an-open-source-implementation-for-industry-40/?isource=blog&pg=grafanaconline-day-1-recap-opening-keynote-with-grafana-labs-leadership&plcmt=in-text)，演讲者是 René de Theije

完整日程见[这里](https://grafana.com/about/events/grafanacon/2020/?pg=grafanaconline-day-1-recap-opening-keynote-with-grafana-labs-leadership&plcmt=in-text#schedule)。

别忘了，活动期间你可以在 Slack 上和 Grafana 社区交流、获取 Grafana Labs 团队的最新消息。在[这里](https://slack.grafana.com/?pg=grafanaconline-day-1-recap-opening-keynote-with-grafana-labs-leadership&plcmt=in-text)注册并加入 `#grafanaconline` 频道。

> 💡 **译注**：Tom Wilkie 把 Loki、Cortex、Metrictank、Grafana Agent、worldPing 放在同一段里讲，不是随手罗列——这五个组件恰好覆盖了一条采集与存储链路的不同断面。Agent 负责从被监控目标抓取并转发，Cortex 负责指标的长期存储与多租户查询，Loki 负责日志（只索引标签，不索引正文），Metrictank 负责 Graphite 生态的兼容入口，worldPing 负责从全球探针做黑盒可用性探测。之所以在 2020 年必须是「多后端」而不是一个统一引擎，是因为指标的访问模式（按 series 范围扫描、需要降采样）、日志的访问模式（按标签定位后暴力扫正文）、探测的访问模式（低基数、高时效）差异太大，强行合并会牺牲其中一方的成本结构。这个格局的后续演化也很有意思：Metrictank 最终归档，指标侧收敛到 Cortex 血统的 Mimir，日志侧 Loki 独立成线，Tempo 补上 trace——「多后端」没变，变的是每个后端背后的实现。

---

## 总结

- **这是一篇会议回顾，不是技术文章**：可执行信息只有「去哪看点播」和「接下来两天听什么」，技术内容都在演讲录像里。
- **演讲的三人分工本身就是产品叙事**：CEO 讲历史与社区、产品 VP 讲 Cloud 后端、创造者讲项目版本演进，三者拼起来才是完整的对外定位。
- **55 万活跃安装是这场演讲唯一的硬数字**：它由前一天的开场通知同步披露，两篇公告互为印证。
- **Metrictank 出现在这个名单里值得记一笔**：它是 Grafana Labs 自研的 Graphite 兼容时序库，2020 年仍被列为 Cloud 平台的组成部分，后来被归档，指标侧统一到 Mimir。
- 一句话：这场开幕演讲是 Grafana Labs 在 2020 年 5 月的一次自我盘点，而不是功能发布。
