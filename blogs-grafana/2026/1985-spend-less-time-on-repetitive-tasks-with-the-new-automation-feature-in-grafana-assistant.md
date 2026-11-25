# 用 Grafana Assistant 新的 automation 功能减少重复性工作

> 原文标题：Spend less time on repetitive tasks with the new automation feature in Grafana Assistant
> 原文链接：https://grafana.com/blog/spend-less-time-on-repetitive-tasks-with-the-new-automation-feature-in-grafana-assistant/
> 发布日期：2026-05-27

---


## 核心要点

- 有了 automations（目前处于公开预览），你可以不再手工问那些问题
- 标准化重复性调查。 每个人都从相同的输入与相同的流程出发
- 把聊天当作运营资产。 一个反复出现的问题可以变成 skill，而 skill 可以变成定时工作流
- 系统随时间持续改进。 如果一个 automation 反复发现同一个问题，就用这个信号去创建新告警、改进 dashboard，或更新底层的 skill
- 像 cron job 这样定时执行常规任务的能力已经存在几十年了

## 导读

有了 automations（目前处于公开预览），你可以不再手工问那些问题；标准化重复性调查。 每个人都从相同的输入与相同的流程出发；把聊天当作运营资产。 一个反复出现的问题可以变成 skill，而 skill 可以变成定时工作流。全文分 2 个小节展开。

---

> ***更新：*** *Automations 已于 2026 年 7 月 29 日（周三）正式可用（Generally Available）。*

像 cron job 这样定时执行常规任务的能力已经存在几十年了。那我们为什么还在每天手工跑同样的 AI prompt？

当你使用 [Grafana Assistant](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/get-started/?pg=spend-less-time-on-repetitive-tasks-with-the-new-automation-feature-in-grafana-assistant&plcmt=in-text)——我们这个 AI 驱动的可观测性 agent——来掌握系统状态时，你很可能会发现自己总在问同样的问题。也许你想知道夜间发生了什么变化，或者昨天的部署是否伤害了延迟，或者哪些 dashboard 或 [skill](https://grafana.com/blog/add-skills-to-agents-use-assistant-skills-for-faster-answers-investigations/?pg=spend-less-time-on-repetitive-tasks-with-the-new-automation-feature-in-grafana-assistant&plcmt=in-text) 正在漂移过时。这些都是重要的 prompt，但它们同时也是那种悄悄偷走你早晨的类型。

有了 [automations](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/guides/automations/?pg=spend-less-time-on-repetitive-tasks-with-the-new-automation-feature-in-grafana-assistant&plcmt=in-text)（目前处于公开预览），你可以不再手工问那些问题。只要把一个已经跑通的 prompt 或 skill 拿来、安排时间表，然后让 Assistant 在后台运行它，答案就会在需要时准备好。本文中你会学到：你的团队如何从一次已经执行了你所信任流程的 Assistant 对话上下文开始，开启每个 standup、交接会或双周回顾。

## 从一个好答案到一种运营习惯

当你提出一个问题时，一次有用的 Assistant 会话往往捕捉到了要检查哪些 dashboard、哪些 metrics 重要、要关注哪些 logs，以及你的团队长期积累的判断力。Automations 让这些知识与步骤集合有了一个安放之处。

除了简单的定时 prompt 之外，这个过程还带来一些不那么显然的好处：

- **标准化重复性调查。** 每个人都从相同的输入与相同的流程出发。
- **把聊天当作运营资产。** 一个反复出现的问题可以变成 skill，而 skill 可以变成定时工作流。
- **系统随时间持续改进。** 如果一个 automation 反复发现同一个问题，就用这个信号去创建新告警、改进 dashboard，或更新底层的 skill。

## 一次 automation 执行的结构

下图示意"prompt → skill → automation"的升格路径：

```
   ┌──────────────────────────────────────────────────────────────┐
   │ ① 一次性提问                                                 │
   │    "昨晚有什么变更？""昨天发布伤了延迟吗？"                  │
   │    一次好答案里包含了：查哪些 dash / 看哪些 metric /          │
   │    关注哪些 logs / 团队积累的判断力                          │
   └──────────────────────────┬───────────────────────────────────┘
                              ▼ 固化
   ┌──────────────────────────────────────────────────────────────┐
   │ ② Skill（可复用的步骤集合 + 判据）                           │
   └──────────────────────────┬───────────────────────────────────┘
                              ▼ 挂时间表
   ┌──────────────────────────────────────────────────────────────┐
   │ ③ Automation（后台按周期执行）                               │
   │    产物：standup / 交接会 / 双周回顾的现成上下文             │
   └──────────────────────────┬───────────────────────────────────┘
                              ▼ 反馈
   ┌──────────────────────────────────────────────────────────────┐
   │ ④ 系统改进：反复出现的发现 → 新告警 / 改 dashboard / 改 skill│
   └──────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这篇文章提的是一个很小但很对的观点：**"cron 已经存在几十年了，为什么我们还在手工跑 AI prompt？"** 这句话点出了 2026 年 AI 工具使用中的一个普遍浪费——大家每天花十几分钟重复问同样的问题，而这些问题的答案形态是固定的。文中给出的三级升格路径值得记住：**一次性提问 → skill（可复用步骤）→ automation（定时执行）**，关键在于中间那一层：如果直接跳到"定时跑一段 prompt"，每次的输出形态都会飘；只有先把流程固化成 skill（明确查哪些 dashboard、看哪些 metric、判据是什么），定时执行才能产出可比对的结果。第四条好处尤其值得注意：**反复出现的发现本身就是信号**——如果某个 automation 每天都说"这个 dashboard 又过时了"，那真正该做的不是继续读报告，而是去修那个 dashboard 或加一条告警。这说明 automation 的正确定位不是"代替你看报告"，而是"把系统性问题暴露出来让你修掉"。不过也要留个心眼：定时跑 AI 任务会产生持续的 token 成本，时间表要按"这个答案多久会失效"来定，而不是能多频就多频。

---

## 总结

**关键结论**

- 有了 automations（目前处于公开预览），你可以不再手工问那些问题
- 标准化重复性调查。 每个人都从相同的输入与相同的流程出发
- 把聊天当作运营资产。 一个反复出现的问题可以变成 skill，而 skill 可以变成定时工作流

**行文脉络**

- 从一个好答案到一种运营习惯
- 一次 automation 执行的结构

*（本段由正文结构与核心要点自动整理。）*
