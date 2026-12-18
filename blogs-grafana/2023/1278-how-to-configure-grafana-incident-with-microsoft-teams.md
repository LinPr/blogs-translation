# 如何用 Microsoft Teams 配置 Grafana Incident

> 原文标题：How to configure Grafana Incident with Microsoft Teams
> 原文链接：https://grafana.com/blog/how-to-configure-grafana-incident-with-microsoft-teams/
> 发布日期：2023-08-31

---


## 核心要点

- Grafana Incident 的关键特性之一是聊天机器人（chatbot）集成，此前只支持 Slack
- 现在我们很高兴宣布，聊天机器人可以支持 Microsoft Teams 了，该特性在 Grafana Cloud 的所有套餐中都可用，包括我们慷慨的永久免费套餐
- 此外，因为 Grafana OnCall 也支持 Microsoft Teams，事故与响应管理在 Grafana Cloud 内变得更加顺畅、更加容易
- 在事故调查过程中，我们希望帮助团队减少上下文切换、尽量少在多个平台之间来回跳
- 按 Microsoft 的提示操作，允许 Grafana IRM 访问你的 Microsoft Teams 账号

## 导读

Grafana Incident 是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-to-configure-grafana-incident-with-microsoft-teams&plcmt=in-text) 中 [Grafana IRM](https://grafana.com/products/cloud/irm/?pg=how-to-configure-grafana-incident-with-microsoft-teams&plcmt=in-text) 套件里那个[强大的事故响应工具](https://grafana.com/products/cloud/incident/?pg=how-to-configure-grafana-incident-with-microsoft-teams&plcmt=in-text)，它开箱就带一系列集成，包括 Zoom 与 Google Meet 会议室、GitHub 与 JIRA issue，甚至还有用于事后复盘文档的 Google Doc 模板。（全文分 3 个小节展开。）

---

Grafana Incident 的关键特性之一是聊天机器人（chatbot）集成，此前只支持 Slack。现在我们很高兴宣布，聊天机器人可以支持 Microsoft Teams 了，该特性在 Grafana Cloud 的所有套餐中都可用，包括我们慷慨的永久免费套餐。

加入 Microsoft Teams 是我们「在用户所在之处满足他们」这一持续努力的一部分，尤其是当他们正在救火的时候。此外，因为 Grafana OnCall 也支持 Microsoft Teams，事故与响应管理在 Grafana Cloud 内变得更加顺畅、更加容易。

## 用 Grafana IRM 聊天机器人 + Microsoft Teams 做事故管理

在事故调查过程中，我们希望帮助团队减少上下文切换、尽量少在多个平台之间来回跳。根据用户反馈，大多数工程师表示，当他们能把所有相关事故信息和相关人员在同一个地方讨论、调查、共同解决问题时，事故管理体验会更好。

为了促成这种体验，我们更新了 [Grafana IRM 聊天机器人](https://appsource.microsoft.com/en-us/product/Office365/WA200004307)，加上了 Microsoft Teams 集成。该聊天机器人包含 Grafana Incident 与 Grafana OnCall 的全部基本操作，所以当事故发生时，工程师可以把 Microsoft Teams 里的事故讨论串变成通知与调查的中心，从而更快迭代、缩短平均解决时间（MTTR）。所有事故更新都会反映到最初的事故公告频道里，所以即使有人在用 web UI，他们的工作也会被同步到 Microsoft Teams 中。

诸如在事故中评论、分配角色、更新事故严重级别、添加任务这些功能，都是工程师可以在 Microsoft Teams 中已宣告（declared）的事故讨论串里执行的操作，从而保持事故时间线一致。这也有助于在问题解决后简化事后复盘流程。（不想写那份报告？看看 [Grafana incident auto-summary](https://grafana.com/blog/2023/08/28/generative-ai-at-grafana-labs-whats-new-whats-next-and-our-vision-for-the-open-source-community/?pg=how-to-configure-grafana-incident-with-microsoft-teams&plcmt=in-text#streamline-incident-response-with-grafana-incident-auto-summary) 能帮上什么忙。）

## 如何在 Grafana Incident 中安装 Microsoft Teams

Microsoft Teams 现在已包含在 Grafana Incident 的第三方集成里。只需配置 MS Teams 集成，就能启用 Grafana IRM 聊天机器人的全部功能。

集成安装简单快速——你组织的管理员需要访问我们的集成页面，选择 **MS Teams** 集成。

然后你会看到安装该集成的选项，它会把你重定向到 Microsoft 登录页。在那里你可以填入凭据，然后审阅我们的聊天机器人应用运行所需的权限。

按 Microsoft 的提示操作，允许 Grafana IRM 访问你的 Microsoft Teams 账号。流程完成后，你会被重定向回 Grafana Cloud 集成页面，在那里你可以配置「事故被宣告时执行什么动作」。

我们有的第一个动作是在你的团队里创建一个会话讨论串。这让你可以指定事故讨论串从哪个 Microsoft Team 与哪个频道开始。

接下来你会看到更多关于「哪些事故要发到你的频道」的选项——全部、非演练（nondrill）或演练（drill）。你还可以选择：当用户来到 Grafana Incident UI 主动在事故中工作时，是否在讨论串里发布更新。比如，如果用户添加了备注、评论与任务，它们可以同步到 MS Teams 的事故讨论串里。

设置完成后，当你在 Grafana Incident 中宣告事故时，Grafana IRM 聊天机器人会立刻在 MS Teams 中创建一个会话，并附上类似下面的公告消息：

*重要提示：事故的上下文维护在每个会话讨论串内部。如果你同时有多个事故，你会有多条公告消息、各自独立的讨论串，这样每个事故都保持隔离。*

### Grafana IRM 命令

Grafana IRM 聊天机器人有一套完整的命令供用户执行。配置好机器人后，你随时可以输入 `@Grafana IRM incident help` 来获取一份 Grafana IRM 命令速查表，长这样：

```text
How to use the @Grafana IRM incident command:
@Grafana IRM incident  <args...>
@Grafana IRM incident help - this info
@Grafana IRM incident new something went wrong - create new incident with pending severity
@Grafana IRM incident new  "brief but meaningful title" - create new incident
(severity: pending, minor, major, critical)
@Grafana IRM incident list - list all active incidents

When inside an Incident conversation:
@Grafana IRM incident roles - find out who's involved
@Grafana IRM incident talk - find an online place to talk
@Grafana IRM incident status - get a live inline update
@Grafana IRM incident severity - set the incident severity
@Grafana IRM incident severity major - update the incident severity to major
@Grafana IRM incident tasks - create, assign and manage tasks
@Grafana IRM incident tasks help - more information about tasks
@Grafana IRM incident task add 'deploy new release' - add a new task
@Grafana IRM incident task add 'deploy new release' @bob - add a new task and assign to @bob
@Grafana IRM incident tasks list - view current tasks
@Grafana IRM incident notes - add and view incident notes
@Grafana IRM incident notes help - more information about notes
@Grafana IRM incident note add "customer is aware of the problem" - add a new note
@Grafana IRM incident notes list - view current notes
@Grafana IRM incident resolve - resolve the incident
@Grafana IRM incident resolve "incident summary to be added as resolution" - resolve incident with summary

Advanced:
@Grafana IRM incident stacks - list available Grafana stacks that can be used
@Grafana IRM incident stack  - set your default stack for new incidents
```

> 💡 **译注**：这类「把事故响应搬进 IM」的集成，真正的难点不在命令本身，而在**双向同步的权威源（source of truth）问题**。文中那句话值得单独拎出来：
>
> > *即使有人在用 web UI，他们的工作也会被同步到 Microsoft Teams 中。*
>
> 它说的是一件很容易做错的事。同一个事故现在有两个入口（Grafana Incident 的 web UI 和 Teams 讨论串），于是必然出现「两边同时改同一个字段」的冲突。要把这件事做对，必须先确定谁是权威源：
>
> ```
>   方案 A：IM 是权威源（❌ 常见但会出问题）
>
>   Teams 讨论串 ──写──▶ 事故状态
>   Web UI       ──写──▶ 事故状态
>                          ↑
>                两边都写 → 后到的覆盖先到的
>                → 时间线出现「严重级别跳回旧值」这类灵异现象
>
>
>   方案 B：平台是权威源，IM 只是视图 + 命令入口（本文的做法）
>
>   ┌─────────────────────────────┐
>   │  Grafana Incident（权威源）  │
>   │  ┌───────────────────────┐  │
>   │  │ 事故时间线（只追加）    │  │  ← 唯一的事实
>   │  │ - 09:01 宣告 critical  │  │
>   │  │ - 09:05 指派 @bob      │  │
>   │  │ - 09:12 添加备注       │  │
>   │  └───────────┬───────────┘  │
>   └──────────────┼──────────────┘
>                  │ 单向广播（事件 → 消息）
>        ┌─────────┴─────────┐
>        ▼                   ▼
>   Teams 讨论串         Web UI
>   （镜像 + 命令）      （直接读写）
>        │                   │
>        └──── 命令解析 ──────┘
>               ↓
>          转成对权威源的写操作
> ```
>
> 关键区别是：**IM 里发的命令不是「直接改状态」，而是「提交一个操作给平台」**。`@Grafana IRM incident severity major` 这条命令的语义是「请求把严重级别改成 major」，改完之后平台再把新状态广播回讨论串。这样即使 Teams 和 Web UI 同时操作，也只有一个地方在做最终裁决，时间线不会打架。
>
> 这也解释了为什么「事故的上下文维护在每个会话讨论串内部」这句话很重要——它不是个 UI 细节，而是**隔离边界**：
>
> | 如果所有事故共用一个频道 | 如果一个事故一个讨论串 |
> |-----------------------|---------------------|
> | 两个事故的命令会互相干扰 | 命令的作用域天然明确 |
> | 「resolve」到底解哪个？ | 讨论串上下文已确定 |
> | 时间线糊成一团 | 每条时间线各自完整，可直接作为复盘输入 |
>
> 最后说下命令设计里一个值得学的取舍：`new` 与 `new "标题"` 的区别。不给标题时，事故以 `pending` 严重级别创建。这是刻意的——**事故刚发生时，你往往还不知道它有多严重**，强制要求填级别只会让人延后宣告，而延后宣告正是 MTTR 变长的主要原因之一。先宣告、后定级，符合事故响应的真实节奏。
>
> 另一个细节是 `@Grafana IRM incident talk`（「找一个在线的说话的地方」）。它看起来只是省了一次复制粘贴，但在事故中，「从讨论文字切到语音」这一步的摩擦会直接影响协作质量——把它变成一条命令，等于把「该开个会了」这个判断也纳入了可执行的流程。

## 进一步了解 Grafana Incident

这只是对 Grafana IRM 聊天机器人之能力、以及它如何在事故响应中与工程师协作的一小瞥。想进一步了解如何把聊天机器人与 Microsoft Teams 配合使用，请查阅我们的 [Microsoft Teams 集成文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/incident/configure/integrations/configure-ms-teams/?pg=how-to-configure-grafana-incident-with-microsoft-teams&plcmt=in-text)。

---

## 总结

**关键结论**

- Grafana Incident 的关键特性之一是聊天机器人（chatbot）集成，此前只支持 Slack
- 现在我们很高兴宣布，聊天机器人可以支持 Microsoft Teams 了，该特性在 Grafana Cloud 的所有套餐中都可用，包括我们慷慨的永久免费套餐
- 此外，因为 Grafana OnCall 也支持 Microsoft Teams，事故与响应管理在 Grafana Cloud 内变得更加顺畅、更加容易

**行文脉络**

- 用 Grafana IRM 聊天机器人 + Microsoft Teams 做事故管理
- 如何在 Grafana Incident 中安装 Microsoft Teams
- 进一步了解 Grafana Incident

*（本段由正文结构与核心要点自动整理。）*
