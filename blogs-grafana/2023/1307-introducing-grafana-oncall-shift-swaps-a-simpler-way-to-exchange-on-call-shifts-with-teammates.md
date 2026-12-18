# 认识 Grafana OnCall 换班功能：更简单地和队友交换值班

> 原文标题：Introducing Grafana OnCall shift swaps: A simpler way to exchange on-call shifts with teammates
> 原文链接：https://grafana.com/blog/introducing-grafana-oncall-shift-swaps-a-simpler-way-to-exchange-on-call-shifts-with-teammates/
> 发布日期：2023-09-29

---


## 核心要点

- 班次开始前 12 小时还有最后一次提醒
- %3Aquality(90)%2F&w=3840&q=75)
- 看看其他近期 OnCall 更新，例如基于 Web 的排班与邮件支持，以及一系列帮助企业用户大规模采用 Grafana OnCall 的新特性
- 这类日历允许工程师安排值班，从而覆盖主 OnCall 日历
- 家里人的生日、你等了一整年的演唱会、临时起意的朋友周末出游 —— 软件工程师想换值班的理由有很多

## 导读

家里人的生日、你等了一整年的演唱会、临时起意的朋友周末出游 —— 软件工程师想换值班的理由有很多。（全文分 3 个小节展开。）

---

与其慌乱地给队友发 Slack 消息，不如把过程自动化、快速找到替班，不是很好吗？

这就是[换班（shift swaps）](https://grafana.com/docs/oncall/latest/on-call-schedules/shift-swaps/?pg=blog&plcmt=body-txt)背后的想法。它是 [Grafana OnCall](https://grafana.com/docs/oncall/latest/?pg=blog&plcmt=body-txt) 的新功能，让你能比以往更轻松地与团队成员协调换班。无论你是最后一刻匆忙处理还是提前规划，换班都能让你快速方便地找到覆盖并自动更新值班表。

该功能现已在 Grafana OnCall 中可用 —— 包括 [OSS 版本](https://grafana.com/oss/oncall/?pg=blog&plcmt=body-txt)、[Grafana Cloud 中的托管版本](https://grafana.com/products/cloud/oncall/?pg=blog&plcmt=body-txt)，以及 [Grafana OnCall 移动应用](https://grafana.com/docs/oncall/latest/mobile-app/?pg=blog&plcmt=body-txt)。

下面简要介绍新的换班功能，让你和团队今天就能开始使用。

## 换班功能速览

*（说明：本节步骤针对 Grafana OnCall Web UI。虽然移动 App 中的整体体验非常相似，但用户在 App 中发起和接受换班请求的方式略有差异。更多信息请查阅[技术文档](https://grafana.com/docs/oncall/latest/on-call-schedules/shift-swaps/?pg=blog&plcmt=body-txt)。）*

再说一次，换班的目标是尽可能方便工程师交换值班，以避开计划内（或计划外）的冲突。

要在 Grafana OnCall Web UI 中发起换班请求，请进入 **Schedule details** 页面，定位到某个排班表的 **Rotations** 栏，点击 **Request shift swap** 按钮。

%3Aquality(90)%2F&w=3840&q=75)

另一种方式是，直接把鼠标悬停在你需要找人覆盖的值班上，弹出对话框出现后点击 **Request shift swap**。

接下来填写请求详情，包括想换的那班岗的日期与时间，以及一段简短说明（例如即将休假）。然后点击 **Create** 发起换班。

%3Aquality(90)%2F&w=3840&q=75)

提交请求后，会在与你想要修改的 Grafana OnCall 排班表关联的 Slack 频道中触发一条通知。通知包含你创建请求时填写的所有细节，例如想换班次的日期与时间。如果你没有 Slack，这些细节在 Web UI 中也可查看。

之后，任何非请求发起者的人都可以在通知窗口中点击 **Take** 按钮查看并接受你的换班请求。

%3Aquality(90)%2F&w=3840&q=75)

一旦队友接受请求，你的 Grafana OnCall 排班表会自动更新以反映换班变化。

若请求一直无人接管，换班功能会通过 Slack 通知向工程团队发送提醒，说明该请求仍然有效。这些提醒从目标班次日期前四周开始（前提是换班请求提交得那么早），随后以每周、再以每日的频率持续发送，直到班次开始时间。班次开始前 12 小时还有最后一次提醒。

如果在班次开始前无人接受换班请求，请求会被关闭。此时，原工程师要么继续按值班表值班，要么可以尝试用别的方式联系团队成员。

## Grafana OnCall 换班 vs. 覆盖日历

换班与 Grafana OnCall 的另一项功能[覆盖日历（override calendars）](https://grafana.com/docs/oncall/latest/on-call-schedules/ical-schedules/?pg=blog&plcmt=body-txt/#create-an-override-calendar-optional)类似。这类日历允许工程师安排值班，从而覆盖主 OnCall 日历。覆盖日历虽也是修改现有 OnCall 排班表的一种方式，但换班功能面向的是需要做多次班次变更、且希望轻松自动通知队友的场景（覆盖日历不会触发通知）。

下图对比两者的通知行为：

```
   ┌─────────────────────────────┬─────────────────────────────┐
   │  override calendars         │  shift swaps                │
   ├─────────────────────────────┼─────────────────────────────┤
   │ 由排班负责人直接改日历      │ 工程师发起「求换班」请求    │
   │ 静默生效，不发任何通知      │ Slack 通知 + 逐级提醒       │
   │ 适合计划内、长期调整        │ 适合临时、需要人接手的调整  │
   │ 需手动确认对方是否已知情    │ 接受后自动更新排班表        │
   └─────────────────────────────┴─────────────────────────────┘
```

简单说：覆盖日历解决「怎么改」，换班解决「怎么找到人并让他知道」。

## Grafana OnCall 其他值得关注的近期更新

Grafana OnCall 团队一直很忙，换班只是近期让这款值班管理工具更易用的若干更新之一。

看看其他近期 OnCall 更新，例如[基于 Web 的排班与邮件支持](https://grafana.com/blog/2023/08/31/a-better-grafana-oncall-web-based-scheduling-mobile-app-email-support/?pg=blog&plcmt=body-txt)，以及一系列[帮助企业用户大规模采用 Grafana OnCall 的新特性](https://grafana.com/blog/2023/09/18/a-better-grafana-oncall-delivering-on-features-for-users-at-scale/?pg=introducing-grafana-oncall-shift-swaps-a-simpler-way-to-exchange-on-call-shifts-with-teammates&plcmt=in-text)。

Grafana OnCall 也是我们在 Grafana Cloud 中更广泛的 [Grafana IRM](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt) 事件响应与管理工具套件的一部分。想了解更多关于 Grafana OnCall 与 IRM 的信息，请看这场[点播网络研讨会](https://grafana.com/go/webinar/getting-started-with-grafana-incident-response-and-management-irm-and-slo/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：Grafana OnCall 的开源版本（OSS）与 Grafana Cloud 托管版本在功能上并非完全一致：本文提到的换班在两者中都已可用，但部分企业级能力（如更细的权限、审计、规模化支持）只在 Cloud 版提供。做选型时需要按版本核对官方文档矩阵。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 Grafana OnCall 与 Grafana IRM 最省事的方式。今天就来注册[我们慷慨的永久免费套餐](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 班次开始前 12 小时还有最后一次提醒
- %3Aquality(90)%2F&w=3840&q=75)
- 看看其他近期 OnCall 更新，例如基于 Web 的排班与邮件支持，以及一系列帮助企业用户大规模采用 Grafana OnCall 的新特性

**行文脉络**

- 换班功能速览
- Grafana OnCall 换班 vs. 覆盖日历
- Grafana OnCall 其他值得关注的近期更新

*（本段由正文结构与核心要点自动整理。）*
