# Grafana Incident 发布：面向团队的智能事故管理

> 原文标题：Announcing Grafana Incident, smart incident management for your teams
> 原文链接：https://grafana.com/blog/announcing-grafana-incident-smart-incident-management-for-your-teams/
> 发布日期：2022-02-03

---

## 核心要点

- Grafana Labs 发布新工具 **Grafana Incident**，在 [Grafana Cloud](https://grafana.com/products/cloud/) 中以 preview 形式提供，主打事故处理中的协调与沟通。
- 它自动创建协作空间、分配角色、管理 TODO、被动构建事故时间轴，并在时间轴里嵌入 Grafana 图表与外部链接，方便事后做 postmortem。
- 内置 chatbot 提供命令行界面：不打开浏览器也能创建事故、分配角色、管理任务、加笔记；它还被动监听聊天中的 URL，把 GitHub issue / PR 自动挂到事故上。
- 机器人原型出自 Grafana Labs 首届 Hackathon，由高级软件工程师 Russ DuBrock 开发，绰号 **Cheesebot**。
- 下一步三个方向：与 Grafana Cloud 各应用的更深集成、第三方集成库扩展、事故过程中的智能辅助（例如自动推荐相关 dashboard）。

## 导读

事故处理最耗神的环节往往不是修 bug，而是协调：谁在做什么、试过哪些查询、干系人是否知情、严重程度怎么定。Grafana Incident 想解决的就是这部分「沟通税」——把建群、分角色、记待办、攒时间轴这些动作自动化，甚至用 chatbot 让你在聊天窗口里就把事故开起来。这篇文章是它的发布公告，交代了功能清单、chatbot 的来历（一次内部 Hackathon 的产物），以及 GA 之前的三条路线图。对已经在用 Grafana Cloud 的团队，值得关注的是它如何把「事故」变成 Grafana 里的一等公民对象，而不是散落在多个工具里的临时状态。

---

> 更新：Grafana Incident 现已正式可用（GA），对 Grafana Cloud 的所有用户不额外收费。想了解这个事故管理工具的新增与增强特性，请访问 [Grafana Incident 产品页](https://grafana.com/products/incident/?pg=announcing-grafana-incident-smart-incident-management-for-your-teams&plcmt=in-text)、阅读 [Incident 文档](https://grafana.com/docs/grafana-cloud/incident/?pg=announcing-grafana-incident-smart-incident-management-for-your-teams&plcmt=in-text)，以及我们[最新的一篇博客](https://grafana.com/blog/2022/09/13/grafana-incident-for-incident-management-is-now-generally-available-in-grafana-cloud/?pg=announcing-grafana-incident-smart-incident-management-for-your-teams&plcmt=in-text)。

处理事故时一个巨大的挑战，是把问题修好所需要的协调与沟通。到目前为止发生了什么？谁试过哪个查询？我们有没有记得让干系人知情？事故的严重程度是多少？这会影响客户吗？

随着新成员加入事故处理，搞清楚这些需要大量来回沟通。即使事故已经解决，围绕「记录关键事件时间轴、行动项、撰写 postmortem」仍有一堆额外的机械劳动。

这就是我们兴奋地宣布 [Grafana Incident](https://go2.grafana.com/incident-beta-interest.html?pg=blog&plcmt=body-txt) 的原因——这是 Grafana Labs 推出的新工具，现已在[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中以 preview 形式提供。Grafana Cloud 是我们全托管的可观测性产品。

借助 Grafana Incident，你可以：

- 自动创建用于协作的在线会议空间
- 分配重要角色，让每个人都知道自己在做什么
- 管理 TODO 项，不让任何事情被漏掉
- 被动地积累事件时间轴，非常适合 postmortem 与流程改进会议
- 嵌入 Grafana 图表和其他有用资源，把事故的全貌呈现得更完整
- 以及更多——还有令人期待的新特性在路上

Grafana Labs 自己的事故管理流程经过多年迭代与演进。我向 Grafana Labs 工程高级总监 Dee Kitchen 请教了这个流程是怎么来的。

「我们实施的事故管理流程，来自工程师们在 Google、Cloudflare、SoundCloud 以及业界其他组织积累的最佳实践，」Dee 说。「我们建立的这套流程，值班工程师会很熟悉；如果你是第一次接触，它也很直观、容易上手。有了 Grafana Incident，我们能以更短的时间完成工程师入职，更有信心地更早宣告事故，反应更快，也更容易记录发生了什么。」

> 💡 **译注**：这段话里最值得留意的是「更有信心地更早宣告事故（confidently declare incidents sooner）」。在很多团队里，宣告事故被视为一种「承认出事」的负面信号，于是大家倾向于先私下排查、拖到证据确凿才开事故——而这恰恰让干系人知情更晚、并行排查的人更少。把「宣告」这件事的成本降到点几下按钮，实际上是在改变组织行为，而不只是提供一个工具。

## Grafana Incident 的功能

让我们深入看看这个工具的功能。

*上图：Grafana AI/ML 团队一次真实事故的截图（深色模式）。*

所有必要的空间与资源都会自动建好，你可以立刻开始协作。

你可以分配重要角色，让每个人都清楚谁在做什么。轻点或单击就能给他们发私信，快速获得可能极有价值的输入。

chatbot 提供了用于管理事故的命令行界面。这个 chatbot 还会留意聊天中分享的有用上下文。

Web 链接会被识别（并在聊天中自动发现），让你能把关键元数据挂到事故上。无论是 GitHub issue 和 pull request、Grafana dashboard 还是外部链接，你都能被动地拼出「正在发生什么」的图景。

Grafana Incident 甚至会根据它被动收集的上下文，推荐相关的 dashboard。

最后，你可以跟踪重要任务与 TODO 项，不让任何事情被漏掉。

随着事故展开，工具会自动维护一条事件时间轴。

嵌入的查询与图表让事故「活」起来，让你能以熟悉的方式讨论问题。

### 关于那个 chatbot

在[去年 Grafana Labs 的首届 Hackathon](https://grafana.com/blog/2021/10/01/highlights-from-grafana-labs-first-company-wide-hackathon/?pg=blog&plcmt=body-txt) 上，高级软件工程师 Russ DuBrock 做出了一个帮助管理事故的 chatbot 原型。我们拿 Russ 的机器人（他称之为 Cheesebot，因为他说「我喜欢奶酪」），加上 Grafana OnCall 团队的知识，把它做进了 Grafana Incident。

借助这个 chatbot，工程师甚至不用打开浏览器就能与 Grafana Incident 交互。熟悉的命令行界面让你可以创建事故、分配角色、管理任务、添加笔记等等。

此外，机器人还会被动观察对话，寻找之后可能重要的线索。URL 会被处理并挂到事故上。例如，加入的 GitHub issue 和 pull request 让你能把代码变更与事故关联起来。这丰富了事故周边的元数据，也支持围绕系统风险更高的区域展开更深入的讨论。

## Grafana Incident 的下一步

团队正在努力让 Grafana Incident 达到正式可用状态。我们对这个工具的未来非常兴奋。

我们还有三个主要的关注方向：

- **Grafana Cloud 集成：** 你现在已经可以在事故时间轴里嵌入图表，我们希望能更深地集成到其他 Grafana 应用与服务中。
- **第三方集成：** 我们计划扩充集成库，让你能把今天已经在用的更多工具自动化起来。
- **辅助与智能：** 我们对「工具能在事故中如何帮忙」很感兴趣（例如推荐可能相关的 dashboard）。

## 现在就试用

Grafana Incident 以 preview 形式向 Grafana Cloud 的免费与付费计划用户开放。我们已准备好开始接纳那些希望改进事故管理流程的团队。

- 这是你第一次听说事故管理吗？
- 出问题时你倾向于临时应对，并觉得自己能从未正式的事故管理规范中获益吗？
- 你一直遵循的事故管理流程，让你觉得并不奏效吗？

如果你对任何一个问题的回答是「是」，请考虑注册。你可以[在这里申请 Grafana Incident preview 的访问权限](https://go2.grafana.com/incident-beta-interest.html?pg=blog&plcmt=body-txt)。

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——[立即注册，免费试用 Grafana Cloud Pro 14 天](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**，享受不限量的 metrics、logs、traces 与用户数、长期保留，以及高级团队协作特性。*

## 总结

- **定位**：Grafana Incident 是事故管理的「协作层」，不负责检测告警（那是 Grafana Alerting / OnCall 的事），而是负责事故声明之后的信息同步与留痕。
- **最实用的能力**：被动时间轴。它把聊天里发生的事自动整理成时间线，postmortem 时不必再翻聊天记录拼时间顺序——这是最容易量化收益的一点。
- **chatbot 的意义**：不打开浏览器就能操作，意味着值班工程师在手机上也能宣告事故、改角色、记账；这与 OnCall 的移动端告警形成闭环。
- **版本状态要看清**：本文发布时是 preview，文首的更新说明它已于 2022 年 9 月 GA 且对 Grafana Cloud 用户不额外收费；文中「GA 之前的三条路线图」属于当时语境。
- 一句话：把事故从「一群人临时拉个群」变成一个有状态、有时间线、可检索的对象。
