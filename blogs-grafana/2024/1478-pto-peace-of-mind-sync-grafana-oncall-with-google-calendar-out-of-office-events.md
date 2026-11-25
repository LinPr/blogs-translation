# 休假安心：把 Grafana OnCall 与 Google Calendar 的 out-of-office 事件同步

> 原文标题：PTO peace of mind: Sync Grafana OnCall with Google Calendar out-of-office events
> 原文链接：https://grafana.com/blog/pto-peace-of-mind-sync-grafana-oncall-with-google-calendar-out-of-office-events/
> 发布日期：2024-04-30

---


## 核心要点

- 去年，我们为 Grafana OnCall 增加了换班（shift swap）功能，为值班工程师提供了一个便捷途径：在自己没法值班时找到队友交换班次
- 默认情况下，Grafana OnCall 会检查某个用户参与的所有值班排班，一旦与 out-of-office 事件重叠，就在这些排班上创建换班
- 一个好用的工具，先后加入了基于 Web 的排班、原生移动 App 与邮件支持等功能
- 有时，小细节能带来大不同
- 这样一来，团队能确保值班始终保持有人覆盖，而工程师也可以放心：当他们在海滩度假、坐在诊室里，或者在做任何他们专门从工作日历里划出个人时间去做的事情时，手机上不会突然弹出告警

## 导读

去年，我们为 Grafana OnCall 增加了换班（shift swap）功能，为值班工程师提供了一个便捷途径：在自己没法值班时找到队友交换班次；默认情况下，Grafana OnCall 会检查某个用户参与的所有值班排班，一旦与 out-of-office 事件重叠，就在这些排班上创建换班；一个好用的工具，先后加入了基于 Web 的排班、原生移动 App 与邮件支持等功能。全文分 2 个小节展开。

---

有时，小细节能带来大不同。

我们在 [Grafana Incident & Response Management](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt)（IRM）中新增了一项功能，让你可以把 Google Calendar 的 out-of-office 事件与 [Grafana OnCall](https://grafana.com/products/cloud/oncall/?pg=blog&plcmt=body-txt) 同步。这样一来，团队能确保值班始终保持有人覆盖，而工程师也可以放心：当他们在海滩度假、坐在诊室里，或者在做任何他们专门从工作日历里划出个人时间去做的事情时，手机上不会突然弹出告警。

我们最近在内部（Grafana Labs 所有工程师都要轮值 on-call）上线了这项功能，收到了大量好评。所以，尽管它并非我们对 Grafana OnCall 做的最大的工作流改造——[最近我们改了不少](https://grafana.com/blog/2024/03/29/a-better-grafana-oncall-seamless-workflows-with-the-rest-of-grafana-cloud/?pg=pto-peace-of-mind-sync-grafana-oncall-with-google-calendar-out-of-office-events&plcmt=in-text)——但它应该能让你和你的团队更安心，无论你是在管理排班还是真的在休假。我们来看看它如何工作。

## 简化值班排班

去年，我们为 Grafana OnCall [增加了换班（shift swap）功能](https://grafana.com/blog/2023/09/28/introducing-grafana-oncall-shift-swaps-a-simpler-way-to-exchange-on-call-shifts-with-teammates/?pg=pto-peace-of-mind-sync-grafana-oncall-with-google-calendar-out-of-office-events&plcmt=in-text)，为值班工程师提供了一个便捷途径：在自己没法值班时找到队友交换班次。[Google Calendar 集成](https://grafana.com/docs/oncall/latest/manage/on-call-schedules/shift-swaps/?pg=blog&plcmt=body-txt#google-calendar-integration)在此基础上更进一步：当你事先知道自己会不可用时，整个过程可以自动化。

该集成会把你的 Grafana OnCall 用户与你的 Google Calendar 用户连接起来，并授予 Grafana OnCall 对你 Google Calendar 事件的只读访问——具体来说，是 out-of-office 事件。随后 Grafana OnCall 会定期检查你日历中的 out-of-office 事件，如果其中一个与某次值班重叠，就会自动生成一个换班请求。

### 如何连接 Google Calendar

要设置集成，请在 Grafana OnCall 的「Users」页面点击 **View my profile**，然后按 **Google Calendar** 标签页下给出的步骤操作。

连接完成后，你还有一些额外的配置选项。默认情况下，Grafana OnCall 会检查某个用户参与的所有值班排班，一旦与 out-of-office 事件重叠，就在这些排班上创建换班。

另一种做法是，你可以挑选哪些值班排班应参与换班。如果你同时属于多个值班日历、又不想被自动从其中一个或多个里移出，这个选项就派上用场了。在这种情况下，你仍然可以手动请求换班。

你也可以在 Google Calendar 的事件标题里加上 `#grafana-oncall-ignore`，让 Grafana OnCall 忽略特定事件。

下图示意同步与换班的判定流程：

```
  Google Calendar                Grafana OnCall
  ┌──────────────┐             ┌───────────────────────────┐
  │ OOO 事件     │  只读拉取   │ 定期轮询日历               │
  │ 4/10 - 4/14  │────────────▶│                           │
  └──────────────┘             │  与 on-call shift 求交集   │
                               │        │                  │
  ┌──────────────┐             │        ├── 无重叠 ──▶ 什么都不做
  │ on-call 排班 │────────────▶│        │                  │
  │ 4/12 值班    │             │        └── 有重叠 ──▶ 生成   │
  └──────────────┘             │             shift swap     │
                               │             request       │
                               └───────────────────────────┘
```

判定完全是「日历事件 × 排班」的交集运算，命中才创建换班请求，因此不会误动没有冲突的班次。

> **注意：** 该集成在 Grafana Cloud 中自动可用。如果你用的是 Grafana OnCall OSS，请按[这里的步骤](https://grafana.com/docs/oncall/latest/manage/on-call-schedules/shift-swaps/?pg=blog&plcmt=body-txt#configuring-for-open-source)配置连接。

## Grafana OnCall 带来更好的用户体验

值班可能压力很大，所以当事情出岔子时，你最不需要的就是一个再给你添堵的工具。正如我们此前提到的，Grafana Labs 的每个人都要值 on-call 班，所以这个话题对我们来说格外切身。

我们一直在努力让 Grafana OnCall 成为一个[好用的工具](https://grafana.com/blog/2023/08/31/a-better-grafana-oncall-web-based-scheduling-mobile-app-email-support/?pg=pto-peace-of-mind-sync-grafana-oncall-with-google-calendar-out-of-office-events&plcmt=in-text)，先后加入了基于 Web 的排班、原生移动 App 与邮件支持等功能。我们对未来几个月计划的更多创新也很兴奋，敬请期待！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、Dashboard 等能力最便捷的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：out-of-office（OOO）事件是 Google Calendar 的一种事件类型（`eventType: "outOfOffice"`），会显示在日历上并自动拒绝会议邀请。Grafana OnCall 只读这一类型事件，正是为了避免把「普通忙碌时段」也误判为休假；而 `#grafana-oncall-ignore` 则提供了反向白名单，用于「我休假但仍愿意值班」这类例外。

---

## 总结

**关键结论**

- 去年，我们为 Grafana OnCall 增加了换班（shift swap）功能，为值班工程师提供了一个便捷途径：在自己没法值班时找到队友交换班次
- 默认情况下，Grafana OnCall 会检查某个用户参与的所有值班排班，一旦与 out-of-office 事件重叠，就在这些排班上创建换班
- 一个好用的工具，先后加入了基于 Web 的排班、原生移动 App 与邮件支持等功能

**行文脉络**

- 简化值班排班
- Grafana OnCall 带来更好的用户体验

*（本段由正文结构与核心要点自动整理。）*
