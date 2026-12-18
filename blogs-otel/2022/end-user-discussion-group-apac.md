# 终端用户讨论组：新增 APAC 场次公告！

> 原文标题：End User Discussion Group: New APAC Sessions Announcement!
> 原文链接：<https://opentelemetry.io/blog/2022/end-user-discussion-group-apac/>
> 发布日期：文中未注明

---

## 核心要点

- 此前讨论组仅覆盖 EMEA（欧洲、中东、非洲）和 AMER（美洲）时区，从 2023 年 1 月开始，亚太地区用户也可以在适合自己的时间参加讨论
- 讨论组是供应商中立的月度会议，终端用户可以分享 OpenTelemetry 实施经验、讨论遇到的挑战、互相学习最佳实践
- 讨论主题包括但不限于：尾部采样、Collector 扩展、OpAMP 等
- 会议遵循 Chatham House Rule（查塔姆规则），可公开讨论内容但不透露发言者身份和所属组织

## 导读

自 7 月以来，终端用户一直在一个厂商中立的空间——[月度讨论组](https://opentelemetry.io/community/end-user/discussion-group/)（也称终端用户讨论组）——聚会，讨论他们的 OpenTelemetry 采纳与落地实践。（全文分 3 个小节展开。）

---

此前，这些讨论组仅在 EMEA 和 AMER 地区提供；终端用户工作组很高兴地宣布：**自 2023 年 1 月起，将新增 APAC 场次！**

## 是什么

如上所述，这些讨论组是终端用户的月度会议，用于讨论在 OTel 落地中遇到的挑战、相互学习，并谈论项目本身——哪些有效、哪些无效、希望看到什么。

我们鼓励你参加并提问，了解其他组织如何实现 OpenTelemetry、解决常见问题等。已讨论过的示例话题包括 tail sampling（尾部采样）、collector 扩展、OpAMP；话题其实没有边界！我们只要求你保持尊重并遵守 [Chatham House Rule（查塔姆屋守则）](https://www.chathamhouse.org/about-us/chatham-house-rule)。

> 💡 **译注**：
> - **Tail Sampling（尾部采样）**：在 trace 完整结束后、再根据其整体特征（如是否出错、延迟高低）决定是否采集，相比在入口处决定的 Head Sampling，能更精准地保留有价值的 trace，但需要 Collector 汇聚完整链路。
> - **OpAMP**：Open Agent Management Protocol，用于远程管理大量 OTel Collector/agent 的配置与升级。
> - **Chatham House Rule**：一种会议规则——可公开讨论会上内容，但不得透露发言者身份或其所属机构，以鼓励坦诚交流。

## 为什么

这个小组源于社区终端用户的直接反馈！过往参与者告诉我们，这些会议在他们将可观测性插桩迁移到 OpenTelemetry 的过程中十分有帮助、很有价值。

此外，终端用户工作组也在改进流程，将收集到的用户反馈\*分享给相应的项目维护者，以帮助改善用户体验、提升采纳率。

\*小组中分享的信息可以公开讨论，但**不得**透露发言者身份或其所属机构。

## 何时

如果你是首次听说这些会议，欢迎参加任何适合你日程的即将到来的场次。可在社区公开的[日历](https://github.com/open-telemetry/community#calendar)中筛选查找会议，并将其复制到你自己的日历。CNCF Slack 的 `#opentelemetry` 通用频道也会有定期提醒。

即将到来的场次：

- **[EMEA](https://us06web.zoom.us/j/85691064809?pwd=c0VCejh)**：每月第三个周二，CET（GMT +1）上午 11:00
  - 2022 年 12 月 20 日
  - 2023 年 1 月 17 日
- **[APAC](https://us06web.zoom.us/j/82702918447?pwd=WllKc0hmdTNuelhFdlhMM1Q3TktSQT09)**：每月第三个周三，IST（GMT +5.5）上午 11:00
  - 2023 年 3 月 15 日（[在此注册](https://lu.ma/1w129wgu)）
  - 2023 年 4 月 19 日
- **[AMER](https://us06web.zoom.us/j/87037874951?pwd=WGo3eUZpeWFZTlhJQXhJeXZhQmwvUT09)**：每月第三个周四，PST（GMT -8）上午 9:00
  - 2022 年 12 月 15 日
  - 2023 年 1 月 19 日

期待很快见到大家！

---

## 总结

**关键结论**

- 此前讨论组仅覆盖 EMEA（欧洲、中东、非洲）和 AMER（美洲）时区，从 2023 年 1 月开始，亚太地区用户也可以在适合自己的时间参加讨论
- 讨论组是供应商中立的月度会议，终端用户可以分享 OpenTelemetry 实施经验、讨论遇到的挑战、互相学习最佳实践
- 讨论主题包括但不限于：尾部采样、Collector 扩展、OpAMP 等

**行文脉络**

- 是什么
- 为什么
- 何时

*（本段由正文结构与核心要点自动整理。）*
