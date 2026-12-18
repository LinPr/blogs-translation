# Grafana Incident 正式 GA：Grafana Cloud 里的事件管理开箱可用

> 原文标题：Grafana Incident for incident management is now generally available in Grafana Cloud
> 原文链接：https://grafana.com/blog/grafana-incident-for-incident-management-is-now-generally-available-in-grafana-cloud/
> 发布日期：2022-09-14

---

## 核心要点

- Grafana Incident 正式 GA，对所有 Grafana Cloud 用户开放，**包含永久免费套餐**，且不额外收费。
- 产品目标只有一个：通过自动化大量「行政类」操作来压低 **MTTR**（mean time to repair），让团队把注意力放回故障本身。
- 2 月以 preview 形式上线，经过半年用户反馈后转 GA，新增与增强的能力已经在客户组织中落地。
- GA 时具备的能力包括：declare incident（自动建 Slack 频道 + 专用会议室）、Investigator / Commander 角色分工、chatbot（命令行 + 自动抓取聊天中的上下文）、Suggestbot（用 NLP 按事件标题推荐相关仪表盘）、任务管理、活动时间线、复盘用的 Present 模式。
- 客户 Clearco 正在用 Grafana OnCall + Grafana Incident **替换 PagerDuty**，其工程师评价「Slack 集成、Google Docs 模板化、StatusPage 集成这些小组件叠加起来才是杀手级体验」。

## 导读

故障处理真正耗时间的地方往往不是修 bug，而是「对齐认知」：谁在查、查到哪一步、有没有同步给相关方、严重级别是什么。Grafana Incident 把这一整套协调动作产品化——声明事件时自动开频道和会议室，聊天里贴的链接自动挂到事件上，复盘材料自动生成。这篇文章是 GA 公告加功能全景：先讲它解决的是什么问题，再逐个过一遍 7 个核心能力，最后给出开启方式。读完你会清楚它和 Grafana OnCall 的分工边界，以及免费版是否够用。

---

我们非常高兴地宣布，Grafana Incident 现已正式（generally available）向所有 Grafana Cloud 用户开放，包括我们相当大方的免费套餐。（你现在就可以[注册一个免费的 Grafana Cloud 账号](https://grafana.com/get/?pg=blog&plcmt=body-txt)。）

[Grafana Incident](https://grafana.com/products/incident/?pg=blog&plcmt=body-txt) 的目标是让事件管理更轻松，它通过自动化那些行政性的杂事来降低 MTTR（mean time to repair，平均修复时间），从而让团队可以专注于真正把眼前的问题修好。今年 2 月，我们最初以 [preview 形式推出了 Grafana Incident](https://grafana.com/blog/2022/02/02/announcing-grafana-incident-smart-incident-management-for-your-teams/?pg=blog&plcmt=body-txt)。得益于 preview 用户给出的宝贵反馈，我们现在可以把 Grafana Incident 提供给 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 的所有用户了——Grafana Cloud 是我们完全托管的可观测性平台。Incident 随 Grafana Cloud 一起提供，不额外收费，并且带来了一批已经在组织内部产生实际影响的新功能与增强功能。

「对我们来说最大的收益是那些小细节，比如 Slack 集成、自动生成 Google Docs 模板、StatusPage 集成等等。所有这些小东西叠加起来，就是一个极其好用且连贯的事件响应工具。」[Clearco](https://clear.co) 的软件工程师 Bruno Da Silva 这样说道，他的团队正在用 [Grafana OnCall](https://grafana.com/products/oncall/?pg=blog&plcmt=body-txt) 和 Grafana Incident 替换 PagerDuty。「你们这波是真的打出了本垒打。我们对 Incident 的未来非常期待！」

本文会先看看 Grafana Incident 到底在解决什么问题，然后深入介绍你从今天起就能用上的全部 Incident 功能，帮团队在出问题时少踩坑。

上手之前，也建议先翻一下 [Grafana Incident 文档](https://grafana.com/docs/grafana-cloud/incident/?pg=blog&plcmt=body-txt)。

## Grafana Incident 是什么？

处理事件时一个巨大的挑战，是「把事情扳回正轨」所需的协调与沟通。到目前为止发生了什么？谁参与了？谁试过哪个查询？我们有没有记得同步相关方？事件的严重级别是什么？它对客户有什么影响？

要弄清这些，需要大量来回确认，尤其是当新成员不断加入事件处理时。即便事件已经解决，为了把关键时间线和行动项捞出来、把事后复盘（post-incident review）写出来，还会额外产生一堆琐碎的 labor。

这正是 Grafana Incident 介入的地方：它遵循业界成熟的事件管理最佳实践，所以团队会在使用过程中自然而然学到有用的行为模式，在真出问题时更容易打胜仗。事后，这个工具还会帮你管理善后工作，并积累关键洞察，避免同一个问题再犯。

> 💡 **译注**：这里的关键设计是「把协调动作变成工具里的显式对象」。事件一旦被声明出来，Slack 频道、会议室、任务清单、时间线就都有了唯一的归属，信息不再散落在个人私聊和记忆里——这正是「减少 MTTR」能落地成产品功能的原因，而不是靠喊口号。

## Grafana Incident 的事件管理功能

### 声明事件（Declare an incident）

声明一个事件很简单。你可以在 Web UI 里做，也可以直接在聊天里做。工具会自动把你需要的东西全部建好，从 Slack 频道到一间可以一起干活的专用会议室（比如 Zoom 或 Google Meet）。

![在 Grafana Incident 中声明一个事件](https://a-us.storyblok.com/f/1022730/1e778066ec/grafana-incident-declare-incident.gif)

![在聊天里完成事件声明](https://a-us.storyblok.com/f/1022730/fbb1b989c9/grafana-incident-decalre-incident-in-chat.png)

### 分配事件角色（Assign incident roles）

分配角色能让大家清楚谁在做什么。首先要指定一位 **Investigator**，这个人负责搞清楚到底发生了什么，或者负责找到那个能搞清楚的人。对于更复杂的事件，会再指定一位 **Commander** 来接管整个事件，保持所有人信息同步，并确保没有事情被遗忘。

![为事件分配角色](https://a-us.storyblok.com/f/1022730/7d07201184/grafana-incident-assign-roles.gif)

### Chatbot

Chatbot 提供了一个管理事件用的命令行界面。它同时还会留意聊天里分享出来的、有价值的上下文。

![Grafana Incident 的 chatbot 命令](https://a-us.storyblok.com/f/1022730/04fb222c39/grafana-incident-slackbot-command-help.png)

举例来说，如果你贴了一个 GitHub issue 的链接，这个 issue 就会被挂到事件上并显示在页面里。Grafana Incident 会同步它的状态，所以你能一眼看到哪些做完了、哪些还没做。

![贴进聊天的链接会自动成为事件的上下文](https://a-us.storyblok.com/f/1022730/ae3b676f7d/grafana-incident-attach-context.png)

不管是 GitHub issue 和 pull request、JIRA 工单、Grafana 仪表盘还是外部链接，你都可以被动地（不用刻意录入）把「正在发生什么」的图景拼起来。更多关于 [Grafana Incident 可用集成](https://grafana.com/docs/grafana-cloud/incident/integrations/?pg=blog&plcmt=body-txt)的信息，见我们的文档。

### Suggestbot

![Suggestbot 推荐相关仪表盘](https://a-us.storyblok.com/f/1022730/4014768c3c/grafana-incident-suggestbot.png)

Grafana Incident 甚至会主动推荐相关的仪表盘，这对第一次值 on-call 的人特别有用。Suggestbot 使用机器学习去找可能和当前状况相关的 Grafana 仪表盘：它以事件标题作为输入，基于对仪表盘标题的 NLP（Natural Language Processing，自然语言处理）理解，在你这边的仪表盘里搜索看起来相关的那些。这是 Grafana Labs 一个令人兴奋的方向上的第一步，我们已经等不及在未来把对事件的洞察继续扩展下去。

### 任务管理（Task manager）

用内置的任务管理来跟踪待办事项。添加任务、指派工作都很简单，这样就没有事情会从缝里漏掉。

![任务管理里的指派](https://a-us.storyblok.com/f/1022730/e0f7e5f559/grafana-incident-task-management.gif)

### 活动时间线（Activity timeline）

![事件的活动时间线](https://a-us.storyblok.com/f/1022730/8fb74fe4df/grafana-incident-activity-timeline.png)

工具会自动构建一条活动时间线，帮你获得有价值的洞察：究竟发生了什么、你们的响应流程是在正常运转还是没有。

### 复盘用的 Present 模式

Grafana Labs 内部做事件复盘时，会用一个叫 **Present** 的工具，它给出整个事件的概览，我们发现它在帮助团队达成透明度这件事上非常有效。我们把 Present 这个能力直接做进了 Incident，让用户有机会从「出问题」中学到东西——并防止它再次发生。

![Present 模式下的复盘视图](https://a-us.storyblok.com/f/1022730/217326df41/grafana-incident-present.gif)

## 开始使用 Grafana Incident

![Grafana 左侧导航栏里的 Grafana Incident 入口](https://a-us.storyblok.com/f/1022730/c75b6b8a77/grafana-incident-vertical-navigation.png)

如果你已经是 Grafana Cloud 用户，直接去左侧竖向侧边栏里找 Grafana Incident 的图标就行。需要一位 Grafana Cloud Admin 来启用这个应用。如果你用 Slack，建议立刻把它配上，这样 chatbot 可以带你走一遍这个工具的交互式导览。

还不是 Grafana Cloud 用户？你可以[注册一个免费账号](https://grafana.com/auth/sign-up/create-user?plcmt=grafana-incident-blog&pg=grafana-incident-for-incident-management-is-now-generally-available-in-grafana-cloud)，今天就能用上 Incident。除了永久免费套餐，Grafana Cloud 也提供[覆盖各种使用场景的付费方案](https://grafana.com/pricing/?pg=blog&plcmt=body-txt)。

我们非常希望听到你的反馈，所以请到 GitHub 上的 [Grafana Incident 社区仓库](https://github.com/grafana/incident-community)报告问题、参与讨论，或者加入 [Grafana Labs Community Slack](https://grafana.slack.com/archives/C03AB19M5FB) 的 #grafana-incident 频道。

---

## 总结

- **它是「协调工具」不是「告警工具」**：Grafana Incident 的战场是事件发生之后的沟通、上下文聚拢和复盘，告警与值班排班交给 Grafana OnCall，两者是一对搭档——Clearco 就是成对替换 PagerDuty 的。
- **价值在自动化的行政动作**：声明事件即建 Slack 频道与会议室、聊天里贴链接自动挂载、活动时间线自动生成，省下的都是「人肉同步」的时间，这部分才是 MTTR 里最容易被低估的开销。
- **角色分工是可执行的最佳实践**：Investigator 负责定位、Commander 负责掌控全局与同步，这种强制分工让小团队也能跑起大厂那套 incident command 流程。
- **Suggestbot 是辅助不是替代**：它靠事件标题与仪表盘标题的 NLP 相似度做推荐，适合新手 on-call 快速找到落点，但不要指望它替代你对系统的理解。
- **门槛足够低**：免费套餐即可用，Admin 在侧边栏启用即可；已有 Slack 的团队几乎没有额外接入成本。一句话概括：把「出事后怎么对齐」这件事从开会里搬到工具里。
