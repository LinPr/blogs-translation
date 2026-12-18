# 视频：如何配置并自定义 Grafana OnCall

> 原文标题：Video: How to configure and customize Grafana OnCall
> 原文链接：https://grafana.com/blog/video-how-to-configure-and-customize-grafana-oncall/
> 发布日期：2022-03-23

---

## 核心要点

- Grafana 8.0 引入的 unified alerting 把告警信息集中到一个可搜索的统一视图里，这是 OnCall 接手告警的前提。
- Grafana OnCall 已在 Grafana Cloud 正式可用（GA），并提供慷慨的免费额度。
- 一段 3 分钟教程覆盖四个动作：建用户、建值班日历（可直接从 Google Calendar 导入）、建第一条 escalation policy 与 route、让每个人自定义自己的通知偏好。
- 值班链路的价值在于「用对的方式、在对的时间、通知到对的人」，而不只是把告警发出去。

## 导读

这是一篇配套视频的短文，讲清楚了 Grafana OnCall 与 Grafana 既有告警体系的关系：unified alerting 负责把告警收进一个统一视图，OnCall 负责把告警变成「有人真的收到并被叫醒」的排班流程。文章没有展开技术细节，而是按视频里的顺序把配置步骤过了一遍——先有用户，再有值班日历，再有升级策略和路由，最后是个人通知偏好。读完你会知道这套工具有哪几个核心配置面，以及从哪里开始动手。

---

管理值班轮换这件事，刚刚变得没那么紧张了。

在 Grafana 8.0 中，我们引入了 [unified alerting](https://grafana.com/blog/2021/06/14/the-new-unified-alerting-system-for-grafana-everything-you-need-to-know/?pg=blog&plcmt=body-txt)，它把告警信息集中到一个可搜索的统一视图中。

随着 [Grafana OnCall](https://grafana.com/products/oncall/?pg=blog&plcmt=body-txt) 的推出——一个易用的值班管理工具，且[已在 Grafana Cloud 中提供](https://grafana.com/blog/2022/02/02/grafana-oncall-is-now-generally-available-on-grafana-cloud-with-a-generous-free-tier/?pg=blog&plcmt=body-txt)——你现在可以把 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 中的告警工作流继续延伸，确保正确的通知在对的时间、以对的方式送达对的人。

在这段 3 分钟的教程里，你会学到如何顺畅地完成设置并[配置 Grafana OnCall](https://grafana.com/docs/grafana-cloud/oncall/?pg=blog&plcmt=body-txt) 的基本操作。我们先从用户开始，把每个团队成员的详细信息填好；然后[建立一个值班日历排班](https://grafana.com/docs/grafana-cloud/oncall/calendar-schedules/?pg=blog&plcmt=body-txt)（可以直接从 Google Calendar 导入信息！），并添加我们的第一条 escalation policy（还有 route）。最后，我们会演示每个用户如何按个人偏好自定义通知——从希望以什么方式被首次告警，到希望以什么方式接收重要通知。

> 💡 **译注**：这里值得注意的顺序是「用户 → 日历 → 升级策略 → 路由 → 个人通知」，而不是反过来。原因是 OnCall 的所有配置都是围绕「谁」展开的：没有用户就没有日历上的值班人，没有值班人就无法构造 escalation policy 的层级，route 又决定了哪类告警走哪条策略。把依赖关系想清楚再动手，比对着界面乱点要快得多。另外，OnCall 与 unified alerting 的分工也要分清：前者不产生告警，它只消费告警并负责「叫醒谁」。

想进一步了解如何用 Grafana OnCall 让告警在指定时间送达指定的人，欢迎报名我们的免费网络研讨会「[Unified alerting and on-call management](https://grafana.com/go/webinar/unified-alerting-and-on-call-management/?pg=video-how-to-configure-and-customize-grafana-oncall&plcmt=in-text)」。

*如果你还没有在使用 Grafana Cloud——上手可观测性最省事的方式——* *[现在注册即可获得 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**，包含不限量的 metrics、logs、traces 与用户数，长期保留，以及一个 Enterprise 插件的使用权。*

---

## 总结

- **Grafana OnCall 是 unified alerting 的下游，不是替代品。** 告警的产生与聚合仍由 Grafana 8.0 起的 unified alerting 负责，OnCall 负责排班、升级与通知。
- **配置有明确的依赖顺序：** 用户 → 值班日历（支持 Google Calendar 导入）→ escalation policy → route → 个人通知偏好，按这个顺序走不会卡住。
- **个性化在这一层最容易被忽略却最影响体验：** 首次告警方式与重要通知渠道都交给用户自己配，避免「一刀切的告警渠道把人吵到关通知」。
- **入口成本很低：** 已在 Grafana Cloud 提供免费额度，叠加 14 天 Pro 试用，可以先把手上的告警接进来验证排班是否合理。
