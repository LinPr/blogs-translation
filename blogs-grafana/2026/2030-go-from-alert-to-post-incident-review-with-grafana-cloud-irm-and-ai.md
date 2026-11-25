# 用 Grafana Cloud IRM 与 AI 从告警走到事后复盘

> 原文标题：Go from alert to post-incident review with Grafana Cloud IRM and AI
> 原文链接：https://grafana.com/blog/go-from-alert-to-post-incident-review-with-grafana-cloud-irm-and-ai/
> 发布日期：2026-10-14

---


## 核心要点

- 事故责任人发布状态更新，这些更新会在 Slack 中共享，并推送到移动应用，让相关方能够跟进
- 大量有用信息出现在 Slack 里时，还没有人知道它是否重要
- 一位同事想起早些时候的一次部署，并提出这或许能解释那些前端错误
- 另一个人对某个依赖有假设
- 还有人注意到某个 dashboard 上有奇怪的现象

## 导读

事故责任人发布状态更新，这些更新会在 Slack 中共享，并推送到移动应用，让相关方能够跟进；大量有用信息出现在 Slack 里时，还没有人知道它是否重要；一位同事想起早些时候的一次部署，并提出这或许能解释那些前端错误。全文分 2 个小节展开。

---

## **保留那些杂乱的东西**

大量有用信息出现在 Slack 里时，还没有人知道它是否重要。

一位同事想起早些时候的一次部署，并提出这或许能解释那些前端错误。另一个人对某个依赖有假设。还有人注意到某个 dashboard 上有奇怪的现象。

通常其中一部分被写入了事故记录，剩下的则死在 Slack 历史里。

在 IRM 中，队友可以给一条 Slack 消息打上机器人 emoji 反应，把它丢到事故时间线上。原始消息、作者与时间戳会一并带过去。

它不必是一个被证实的理论。关键在于，在大家仍在摸清情况时把可能有用的上下文留存下来。

## **从 Slack 里管理事故**

响应一旦展开，incident commander 就要同时应付角色、任务、沟通、其它团队以及实际的调查。

这一切可以在事故频道里完成，不必离开 Slack。你可以[分配角色](https://grafana.com/docs/grafana-cloud/observe-and-act/respond-to-incidents/integrations/chat-and-collaboration/slack/?pg=go-from-alert-to-post-incident-review-with-grafana-cloud-irm-and-ai&plcmt=in-text#buttons-in-incident-channels)、用快捷操作[创建任务](https://grafana.com/docs/grafana-cloud/observe-and-act/respond-to-incidents/manage-incidents/collaborate/manage-tasks/?pg=go-from-alert-to-post-incident-review-with-grafana-cloud-irm-and-ai&plcmt=in-text)，并把那些任务同步到 [Jira 或 GitHub](https://grafana.com/docs/grafana-cloud/observe-and-act/respond-to-incidents/manage-incidents/collaborate/manage-tasks/?pg=go-from-alert-to-post-incident-review-with-grafana-cloud-irm-and-ai&plcmt=in-text#integrate-with-external-systems)，让它们在事故关闭之后依然存在。

如果另一个团队需要介入，你可以从同一个地方呼叫他们，而不必去翻他们的 on-call 排班表。更进一步，直接输入 "@Grafana assistant - who is on call?"

事故责任人发布状态更新，这些更新会在 Slack 中共享，并推送到移动应用，让相关方能够跟进。

下图示意告警到复盘的完整链路，以及各环节落在哪个界面里：

```
   告警触发
      │
      ▼
   ┌────────────────────────────────────────────────────────────┐
   │ Slack 事故频道（主战场，不必切界面）                       │
   │                                                            │
   │  · 分配角色（incident commander / comms / ops）            │
   │  · 快捷操作创建任务 ──▶ 同步到 Jira / GitHub               │
   │  · 呼叫其它团队 on-call，或问 @Grafana assistant           │
   │    "who is on call?"                                       │
   │  · 状态更新 ──▶ Slack 共享 ＋ 推送移动 App ──▶ 相关方      │
   │                                                            │
   │  零散线索（未证实也可）                                    │
   │    某条 Slack 消息 ──🤖 emoji 反应──▶ 事故时间线           │
   │    带入：原始消息 + 作者 + 时间戳                          │
   └───────────────────────────┬────────────────────────────────┘
                               ▼
   ┌────────────────────────────────────────────────────────────┐
   │ 事故时间线（完整上下文，含未成形的假设）                   │
   └───────────────────────────┬────────────────────────────────┘
                               ▼
   ┌────────────────────────────────────────────────────────────┐
   │ 事后复盘（post-incident review）                           │
   │   保留：已证实结论 ＋ 当时被保留的"可疑但未定"线索         │
   │   避免：有用信息死在 Slack 历史里                          │
   └────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这篇文章讲的是 IRM（Incident Response & Management，事故响应与管理）的一个常被忽视的环节：**"事件发生时的碎片信息如何不丢失"**。几个值得展开的点：① 开篇那句"**A lot of the useful information shows up in Slack before anyone knows if it matters**"精准命中了复盘最大的痛点。事故调查中真正有价值的往往是**时间点错位的线索**——某人回忆起两小时前的一次部署，这在当时看起来无关，事后却是根因。但 Slack 的线性滚动 + 频道噪声会让这类信息在几小时后基本不可检索。② 用**emoji 反应（机器人 emoji）当作"收录到时间线"的触发器**，是一个相当聪明的交互设计。它把"记录"这个动作的成本降到了几乎为零——不需要写一条"我要记录这个"的消息打断讨论，也不需要切到另一个系统填表单。事故现场每一秒注意力都很宝贵，任何需要切换上下文的记录方式都会失败。③ 文中明确强调"**It doesn't have to be a proven theory**"，这句是设计哲学的核心：事故早期大多数假设是错的，但如果系统只接受"已证实的信息"，那么最有价值的推理链条（包括那些被证伪的路径）就全丢了。事后复盘时"我们当初为什么会怀疑是 X"往往和"真正原因是 Y"一样重要，因为它暴露了系统的可观测性盲区。④ 最后那个 `"@Grafana assistant - who is on call?"` 的细节体现了一个趋势：把 AI assistant 嵌进**自然语言即查询**的位置，而不是让用户去某个专门页面查。在事故压力下，能少开一个标签页就是胜利。⑤ 另外注意"任务同步到 Jira/GitHub 让它们在事故关闭之后依然存在"这个设计——事故的**后续整改项**是最容易掉地的部分，事故一关，Slack 频道归档，待办随之蒸发。把它们写到外部 tracker，才有了追踪闭环的可能。

---

## 总结

**关键结论**

- 事故责任人发布状态更新，这些更新会在 Slack 中共享，并推送到移动应用，让相关方能够跟进
- 大量有用信息出现在 Slack 里时，还没有人知道它是否重要
- 一位同事想起早些时候的一次部署，并提出这或许能解释那些前端错误

**行文脉络**

- **保留那些杂乱的东西**
- **从 Slack 里管理事故**

*（本段由正文结构与核心要点自动整理。）*
