# GrafanaCON 2023：出发前你需要了解的事

> 原文标题：GrafanaCON 2023: What to know before you go
> 原文链接：https://grafana.com/blog/grafanacon-2023-what-to-know-before-you-go/
> 发布日期：2023-06-10

---


## 核心要点

- 这些 90 分钟的工作坊将按欧洲与中东、美洲、亚太三个时区分别举办
- GrafanaCON 2023 近在眼前，社区成员是时候正式为这场大会做准备了
- 要参与全部活动，请务必注册 GrafanaCON 2023（还不算晚！
- 报名参加我们免费的 Extreme Dashboard Makeover 工作坊（6 月 12 日与 13 日举办），正好能做这件事
- 要规划你每天的安排，请参考 GrafanaCON 2023 在线议程

## 导读

[GrafanaCON 2023](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt) 近在眼前，社区成员是时候正式为这场大会做准备了。尤其是今年的 GrafanaCON，会格外忙碌。（全文分 3 个小节展开。）

---

大会将于 6 月 12 日至 6 月 14 日线上举行，包含 30 多场直播议程，涵盖从[家庭实验室项目](https://grafana.com/blog/2023/05/15/from-home-automation-to-personal-fitness-check-out-these-grafana-homelab-projects/?pg=grafanacon-2023-what-to-know-before-you-go&plcmt=in-text)、[IoT 监控](https://grafana.com/blog/2023/04/24/learn-how-to-monitor-iot-devices-with-grafana/?pg=grafanacon-2023-what-to-know-before-you-go&plcmt=in-text)，到当然还有我们最新大版本 [Grafana 10](https://grafana.com/about/events/grafanacon/2023/session/grafana-10-deep-dive/?pg=blog&plcmt=body-txt) 的新一代特性。除 Grafana 10 之外，大会还将展示完整 Grafana LGTM Stack 的近期更新（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 处理日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 处理 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 处理指标），并探讨其他[开源项目](https://grafana.com/blog/2023/05/30/grafana-labs-oss-projects-discover-the-latest-and-greatest-features-and-updates/?pg=grafanacon-2023-what-to-know-before-you-go&plcmt=in-text)相关的最佳实践，例如用于性能测试的 Grafana k6 与用于持续剖析的 Grafana Pyroscope。

> 💡 **译注**：**LGTM Stack** 是 Grafana Labs 那套开源可观测性组合的缩写，取四个项目首字母：**L**oki（日志）、**G**rafana（可视化/查询前端）、**T**empo（trace）、**M**imir（指标）。它与 OpenTelemetry 的关系是互补的：OTel 负责**采集与传输的标准化**（SDK + OTLP 协议），LGTM 负责**存储与查询**。理解这个分层，就明白了为什么 Grafana 生态会同时大力投入 OTel 兼容。

下图示意 LGTM 各组件与信号类型的对应关系：

```
                 三类信号                    存储 / 查询后端
   ┌───────────────────────────┐
   │ Metrics  ─────────────────┼──▶ Mimir   （PromQL / 长期存储）
   ├───────────────────────────┤
   │ Logs     ─────────────────┼──▶ Loki    （LogQL / 索引仅标签）
   ├───────────────────────────┤
   │ Traces   ─────────────────┼──▶ Tempo   （TraceQL / 按 traceID）
   └─────────────┬─────────────┘
                 │
                 ▼
        ┌──────────────────┐        ┌────────────────────────┐
        │ Grafana（前端）  │◀───────│ Pyroscope（Profiles）  │
        │ 统一查询 / 关联  │        │ k6（性能测试，非信号） │
        └──────────────────┘        └────────────────────────┘
```

Grafana 是唯一的统一入口，后面四个是各自的专用后端——这就是「一个前端 + 多个专用存储」的架构。

今年的大会也是一场庆祝：Grafana Labs 的创始人将回顾 Grafana 开源项目的十年历程。

要参与全部活动，请务必[注册 GrafanaCON 2023](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)（还不算晚！）。然后按照以下提示，把这场大会的价值榨干。

[注册 GrafanaCON](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=button)

## 用免费工作坊提升你的 Grafana 仪表盘

想把 Grafana 仪表盘再提升一个档次？报名参加我们免费的 [Extreme Dashboard Makeover 工作坊](https://grafana.com/about/events/grafanacon/2023/workshops/?pg=blog&plcmt=body-txt)（6 月 12 日与 13 日举办），正好能做这件事。

Grafana Labs 的方案工程师将分享最佳实践，教你针对特定用例做出既漂亮又高效的仪表盘。参会者将学习如何选择最有影响力的仪表盘类型、使用视觉层级的策略、可访问性最佳实践等。你还可以参加与 Grafana 仪表盘专家的实时问答。

这些 90 分钟的工作坊将按[欧洲与中东](https://grafana.com/go/webinar/gcon-2023-extreme-grafana-dashboard-makeover-workshop-emea/?pg=blog&plcmt=body-txt)、[美洲](https://grafana.com/go/webinar/gcon-2023-extreme-grafana-dashboard-makeover-workshop-amer/?pg=blog&plcmt=body-txt)、[亚太](https://grafana.com/go/webinar/gcon-2023-extreme-grafana-dashboard-makeover-workshop-apac/?pg=blog&plcmt=body-txt)三个时区分别举办。会议将在 Zoom 上进行，需[预先注册](https://grafana.com/about/events/grafanacon/2023/workshops/?pg=grafanacon-2023-what-to-know-before-you-go&plcmt=in-text#register/?pg=blog&plcmt=body-txt)才能参加。

## 查看 GrafanaCON 2023 议程

要规划你每天的安排，请参考 [GrafanaCON 2023 在线议程](https://grafana.com/about/events/grafanacon/2023/?pg=grafanacon-2023-what-to-know-before-you-go&plcmt=in-text#agenda/?pg=blog&plcmt=body-txt)。

大会将以 6 月 13 日 7:00 PDT / 16:00 CEST / 14:00 UTC 的[开幕主题演讲](https://grafana.com/about/events/grafanacon/2023/session/keynote-grafana-10/?pg=blog&plcmt=body-txt)正式启动。除了揭晓 Grafana 10，Grafana Labs 高管还将为我们的首届 [Golden Grot Awards](https://grafana.com/about/events/grafanacon/2023/golden-grot-awards/?pg=blog&plcmt=body-txt) 获奖者颁奖，表彰社区中在个人使用与专业使用两个类别里表现突出的 Grafana 仪表盘。

随后，议程将在 6 月 13 日（周二）与 6 月 14 日（周三）全天从 [GrafanaCON 2023 活动页面](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)每日直播。对于带实时问答的议程，参会者可以通过聊天功能提交问题，演讲者将通过直播视频回答问题。

每天结束时，会议内容将提供按需回看。

## 与其他 Grafana 社区成员建立联系

想与 GrafanaCON 2023 的其他参会者在线上交流，请加入 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=blog&plcmt=body-txt) 工作区，进入 #grafanacon 频道。点击我们每天在 #grafanacon 发布的链接，你就能抢到我们每天赠送的限量 Grafana Labs 周边礼包。

也想在线下建立一些联系？报名参加我们的 [GrafanaCON 2023 本地聚会](https://grafana.com/about/events/grafanacon/2023/local/?pg=blog&plcmt=body-txt)，六月期间将在全球 20 多个城市举办。

在此期间，我们非常期待在线上活动中见到你！

---

## 总结

**关键结论**

- 这些 90 分钟的工作坊将按欧洲与中东、美洲、亚太三个时区分别举办
- GrafanaCON 2023 近在眼前，社区成员是时候正式为这场大会做准备了
- 要参与全部活动，请务必注册 GrafanaCON 2023（还不算晚！

**行文脉络**

- 用免费工作坊提升你的 Grafana 仪表盘
- 查看 GrafanaCON 2023 议程
- 与其他 Grafana 社区成员建立联系

*（本段由正文结构与核心要点自动整理。）*
