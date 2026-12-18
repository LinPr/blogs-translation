# GrafanaCONline 今日开幕，Grafana 活跃安装量突破 55 万

> 原文标题：GrafanaCONline kicks off today as active Grafana installations pass 550K
> 原文链接：https://grafana.com/blog/grafanaconline-kicks-off-today-as-active-grafana-installations-pass-550k/
> 发布日期：2020-05-14

---

## 核心要点

- GrafanaCONline 于 2020 年 5 月 14 日 12:30 ET / 16:30 UTC 开场，主题演讲由 Torkel Ödegaard、Raj Dutt、Tom Wilkie 三人共同完成。
- 官方公布的三个规模数字：55 万活跃 Grafana 安装量、Grafana Cloud Prometheus 每月 60 万亿个样本、Grafana Cloud Loki 每月 500 TB 日志。
- 主题演讲会预告即将发布的 Grafana 7.0，这是 2020 年 4 月 23 日 auto grid layout sneak peek 之后的又一次预热。
- 观看入口只需用邮箱登录一次，之后所有 GrafanaCONline 场次通用，无需逐场注册。
- 错过直播可以在日程页找到点播回放链接；活动期间 Slack 的 `#grafanaconline` 频道是官方答疑与更新渠道。

## 导读

这是一则会议开幕通知，同时夹带了一次规模数据披露：GrafanaCONline 当天开场，官方顺手公布了 55 万活跃安装量、每月 60 万亿样本、每月 500 TB 日志这三个数字。信息价值不在会议流程本身，而在于这三个数字给出了 2020 年 Grafana 生态的量级参照——自托管安装的广度、Grafana Cloud 指标侧的写入压力、日志侧的存储吞吐。读完你会知道这场会议怎么看、看什么，以及这三个数字背后各自对应的是哪条产品线。

---

GrafanaCONline 今天开幕！

会议于 12:30 ET / 16:30 UTC 开始，主题演讲由 Grafana 创造者 Torkel Ödegaard、Grafana Labs CEO Raj Dutt 以及产品副总裁（也是 Cortex 联合创造者）Tom Wilkie 带来。

三人会聊 Grafana 项目和 Grafana Labs 的过去、现在与未来。剧透一下：我们达成了一些颇为自豪的数字。

- 55 万活跃 Grafana 安装量
- Grafana Cloud Prometheus 每月 60 万亿个样本
- Grafana Cloud Loki 每月 500 TB

Torkel 还会就[即将发布的 Grafana 7.0](https://grafana.com/blog/2020/04/23/grafana-v7.0-is-coming-soon-check-out-this-sneak-peek-of-the-auto-grid-layout/?pg=grafanaconline-kicks-off-today-as-active-grafana-installations-pass-550k&plcmt=in-text) 透露一些令人期待的线索。

主题演讲的直播可以在[这里](https://grafana.com/go/grafanaconline/opening-keynote-yesterday-today-and-tomorrow/?isource=blog&pg=grafanaconline-kicks-off-today-as-active-grafana-installations-pass-550k&plcmt=in-text)观看。用邮箱登录一次之后，你就能访问 GrafanaCONline 的全部演讲。

别忘了，活动期间你可以在 Slack 上和 Grafana 社区交流、获取 Grafana Labs 团队的最新消息。在[这里](https://slack.grafana.com/?pg=grafanaconline-kicks-off-today-as-active-grafana-installations-pass-550k&plcmt=in-text)注册并加入 `#grafanaconline` 频道。

希望你能赶上我们接下来几周安排的精彩场次！如果无法看完全部直播，点播录像会通过[日程页](https://grafana.com/about/events/grafanacon/2020/?pg=grafanaconline-kicks-off-today-as-active-grafana-installations-pass-550k&plcmt=in-text#schedule)上的链接提供。

> 💡 **译注**：这三个数字之所以要分开念，是因为它们的统计口径完全不同。「55 万活跃安装」是自托管侧的装机量，靠的是匿名 usage stats 上报（Grafana 实例默认会向 Grafana Labs 发送版本、插件、数据源类型等聚合信息），不包含 Cloud 托管实例，也不代表人头数——一个安装可能服务上百人。「每月 60 万亿样本」是写入量而非存储量，按 30 天折算约合每秒 2300 万个样本，这个量级决定了 Grafana Cloud 的指标后端必须是水平分片的 Cortex/Mimir 架构，单机 Prometheus 无法承载。「每月 500 TB」是日志的原始写入体积，Loki 只索引标签、不索引日志正文，所以这个数字能压到可接受的成本区间，换成全文索引的方案存储开销会高一个数量级。三个数字合起来看，才是 Grafana 当时「自托管广度 + 托管写入强度」的完整画像。

---

## 总结

- **这是一场免费线上会议的开场通知**：核心可执行信息是时间（12:30 ET / 16:30 UTC）、登录方式（邮箱注册一次，全场通用）和回放位置（日程页）。
- **规模数字要按口径读**：55 万是自托管活跃安装数，不等于用户数；60 万亿样本/月是写入速率，折算约 2300 万样本/秒；500 TB/月是日志原始体积。
- **三个数字对应三条产品线**：Grafana（可视化前端）、Grafana Cloud Prometheus（指标后端）、Grafana Cloud Loki（日志后端），这也是理解后续 Mimir/Tempo 演进路线的时间基点。
- **7.0 是这场会议的主线**：开幕演讲只是预热，真正的功能清单在 5 月 19 日的 7.0 发布公告里。
- 一句话：这条公告的信息密度全在那三个数字上，会议流程只负责告诉你去哪看。
