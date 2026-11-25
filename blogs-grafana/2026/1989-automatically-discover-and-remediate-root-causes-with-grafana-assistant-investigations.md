# 用 Grafana Assistant Investigations 自动发现并修复根因

> 原文标题：Automatically discover and remediate root causes with Grafana Assistant Investigations
> 原文链接：https://grafana.com/blog/automatically-discover-and-remediate-root-causes-with-grafana-assistant-investigations/
> 发布日期：2026-06-09

---


## 核心要点

- 1. 打开 Assistant，从对话菜单中选择 Open in Workspace
- 2. 询问你选择的某个服务
- 3. 让 Assistant 探索你的服务并为它写一个 skill
- 和 Grafana Assistant 一样，Assistant Investigations 也提供完整定制能力
- 他们可以取回该调查、引导它、问后续问题，或提供有价值的上下文

## 导读

1. 打开 Assistant，从对话菜单中选择 Open in Workspace；2. 询问你选择的某个服务；3. 让 Assistant 探索你的服务并为它写一个 skill。全文分 3 个小节展开。

---

> ***更新：*** *Grafana Assistant Investigations 已于 2026 年 7 月 29 日（周三）正式可用（Generally Available）。*

你可以用 [Grafana Assistant Investigations](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/guides/investigation/?pg=automatically-discover-and-remediate-root-causes-with-grafana-assistant-investigations&plcmt=in-text) 自动发现事故并帮助找到根因——而这个 AI 驱动的 Grafana Cloud 特性最近获得了一次重大升级，让你对它的发现结果更有信心。

你可以在我们新的工程博客 *[Unprompted](https://medium.com/grafana-labs/inside-the-harness-how-grafana-assistant-investigates-incidents-9a982b8ff01d)* 中读到更多幕后工作，我们在那里讨论了 harness 工程、上下文压缩、基准测试，以及如何让 agent 在长会话中存活并保持良好工作。本文则聚焦于：你如何把这个产品迭代与我们其它特性结合，从而获得最大收益。

继续阅读，了解 Assistant Investigations（目前处于公开预览）帮助你改进事件响应的所有方式，从而让你能在 Grafana Cloud 中规模化运行自己的"human on the loop"（人在环上）自动修复工作流。

## 用 Assistant Investigations 调查任何东西

本质上，Assistant Investigations 是一个高灵敏度、经过调优的后台 agent，能够在可观测性领域或开发者生命周期的任何环节开展调查。它是你的问题发现者与验证者。

- **发现你配置中的埋点缺口**：让 Assistant Investigations 去查看你的 metrics、logs、traces、profiles、服务与 label，并与你的代码相关联，找出你的配置中可以改进的地方。
- **定义降级判据并据此评估**：用 Grafana Assistant 构建一个 skill，捕获你希望满足的某些判据。在它们之上安排 AI 辅助调查，如果你仍在运营参数范围内，就每天收到一份报告。
- **用 profiles 提 PR 让你的软件更快**：启动一次 AI 辅助调查，目的是查看 profiles 并改进你登录与注册服务的延迟。基于遥测数据的关联分析，你会得到以 issue、PR、PR draft 或 branch 形式发布到 GitHub 的改进。
- **分析跨服务的用户流失率**：只要数据可用，Assistant Investigations 也能为你看业务 metrics。这样你就可以把高延迟与结账流程的流失关联，或把支付提供商的超时与拒付（chargebacks）关联。你把业务影响、价值捕获与遥测之间的点连起来。

### 按你的具体需求定制 Assistant Investigations

和 [Grafana Assistant](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/get-started/?pg=automatically-discover-and-remediate-root-causes-with-grafana-assistant-investigations&plcmt=in-text) 一样，Assistant Investigations 也提供完整定制能力。它遵循我们的"big tent"（大帐篷）理念，所以你可以用自己喜欢的工具与 agent。例如，你可以：

- 使用[内置了自动批准工具的 skill](https://grafana.com/blog/add-skills-to-agents-use-assistant-skills-for-faster-answers-investigations/?pg=automatically-discover-and-remediate-root-causes-with-grafana-assistant-investigations&plcmt=in-text)，它会自动发现并使用它们
- 使用 [MCP server 集成](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/configure/mcp-servers/?pg=automatically-discover-and-remediate-root-causes-with-grafana-assistant-investigations&plcmt=in-text)把你的整套 stack 接入 Grafana Cloud，并给 Assistant Investigations 访问所有必要系统的权限
- 通过 GitHub 与 GitLab 连接代码；从 Snowflake 或 Salesforce 引入业务数据；查看 LaunchDarkly 里的 feature flag；或用 Jenkins 管理 CI/CD。

## Assistant Investigations 的常见用例

接下来看看让 Assistant Investigations 对你的可观测性实践如此有价值的一些用例。

### 多人协作解决问题

有了 Assistant Investigations，你不必独自面对问题。当你的值班同事为某个问题启动调查并呼叫另一个团队时，另一个团队可以轻松加入对话。他们可以取回该调查、引导它、问后续问题，或提供有价值的上下文。

借助 Assistant [workspace](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/workspace/?pg=automatically-discover-and-remediate-root-causes-with-grafana-assistant-investigations&plcmt=in-text) 及其 canvas，多个用户可以放下相关信息，让在事故期间或之后审查该调查的人都能看清发生了什么。

### 通过连接告警与事故来启动响应

事故不会按你的时间表发生，而当你需要让系统重新上线时每一分钟都宝贵。借助 Assistant Investigations，你可以轻松与 Grafana Alerting 和 Grafana Cloud IRM 集成，在告警触发或事故被声明时启动调查。

如果你配置了 GitHub、GitLab 或 Cursor，你还可以闭环并自动提 PR。你甚至可以配置 Assistant 向群组频道发 Slack 消息，提醒同事审查自动修复。

借助 Alerting 的 outgoing webhook，你可以更进一步定制：向我们[托管的 MCP server](https://grafana.com/docs/grafana/latest/developer-resources/mcp/?pg=automatically-discover-and-remediate-root-causes-with-grafana-assistant-investigations&plcmt=in-text) 或 [gcx](https://grafana.com/blog/get-observability-in-the-terminal-for-you-and-your-agents-with-the-gcx-cli-tool/?pg=automatically-discover-and-remediate-root-causes-with-grafana-assistant-investigations&plcmt=in-text) 背后那个能访问 Grafana Cloud 的另一个 agent 发送 POST 请求。这让你能启动任何 agentic 工作流，按你需要的方式对告警采取行动。

而下一次告警触发、调查结果是误报时，直接让 Assistant 改进你的告警就好。

### 补上夜间发生了什么

多亏 agentic 编程，软件比以前动得更快——我们也在这里和你一起快。借助 Assistant 的 [automation 能力](https://grafana.com/blog/spend-less-time-on-repetitive-tasks-with-the-new-automation-feature-in-grafana-assistant?pg=automatically-discover-and-remediate-root-causes-with-grafana-assistant-investigations&plcmt=in-text)，你可以按时间表启动结构化调查，并把报告发回 Slack，发给你个人或发到某个频道。

别让你的用户成为第一个告诉你哪里坏了的人。即使你没有设好正确的告警，下一次你的结账服务出现延迟上升与流失时，你也会更快发现它。而如果你配置了 GitHub 或 GitLab 集成，你可以直接在 Slack 里创建修复它的 PR。

## 更大 Assistant 生态中的一块

现在看一个实际例子，展示 Assistant 生态有多么灵活，以及 Assistant Investigations 在其中的位置。如果你还没用 Assistant，可以跟着读，感受一下它能做什么。或者，如果你已经在用 Assistant，可以在自己的环境里照着这些步骤做。

为此，我们将使用 workspace 特性，它让你能从一个专门页面管理多个 Assistant 对话。

1. 打开 Assistant，从对话菜单中选择 **Open in Workspace**。
2. 询问你选择的某个服务。就本例而言，我选了一个演示用支付服务，但你可以在任何已启用的服务上运行，只要它支持 Assistant 与 Assistant Investigations。
3. 让 Assistant 探索你的服务并为它写一个 skill。

恭喜，你已经用第一个 skill 定制了 Assistant！下次你谈到支付服务时，该 skill 的上下文会自动被引入。

下图示意 Investigations 在 Assistant 生态中的位置与触发路径：

```
   触发源                          Assistant Investigations
   ┌────────────────────┐          ┌──────────────────────────────┐
   │ Grafana Alerting   │─────────▶│ 后台 agent（高灵敏度/已调优）│
   │ Grafana Cloud IRM  │─────────▶│                              │
   │ Automation（定时） │─────────▶│  · 可调查可观测性全域        │
   │ Outgoing webhook   │─────────▶│  · 读 metrics/logs/traces/   │
   │  （POST → 另一     │          │    profiles + 代码           │
   │   agent / gcx）    │          │  · 使用 skill 与 MCP 工具    │
   └────────────────────┘          └───────────┬──────────────────┘
                                               ▼
   可用的上下文与出口              ┌──────────────────────────────┐
   ┌────────────────────┐          │ 产出                         │
   │ Skills（自动批准） │─────────▶│  · 调查报告（Slack/频道）    │
   │ MCP servers        │─────────▶│  · GitHub/GitLab issue、PR、 │
   │ GitHub / GitLab    │          │    PR draft、branch          │
   │ Snowflake/Salesforce│         │  · Workspace canvas 协作编辑 │
   │ LaunchDarkly/Jenkins│         └──────────────────────────────┘
   └────────────────────┘
```

> 💡 **译注**：这里有个措辞值得咬住：**"human on the loop"（人在环上）而不是 "human in the loop"（人在环内）**。差别在于"环内"意味着每一步都要人批准，而"环上"意味着人只监督和兜底，流程本身自动跑。这个区别决定了自动修复能不能规模化——如果是 in the loop，那每次修一个 PR 都要人点一次，规模化的收益就被抵消了。也正因如此，文中配套给了三道护栏：调查结果要能被人**接续**（多人加入同一调查、workspace canvas 共同标注）、修复要落在**可审查的出口**（PR / PR draft / branch，而不是直接改生产）、以及误报要能**回流改进告警**（"下一次调查结果是误报时，直接让 Assistant 改进你的告警"）——最后这条是最容易被忽略的闭环，因为 AI 调查的误报率如果不被反馈修正，会迅速侵蚀团队对它的信任。另外注意它的定位描述："problem finder and validator"——发现与验证是两件事，前者是主动扫（找埋点缺口、找没告警的劣化），后者是核对（这个告警是真的吗）。文中"别让用户第一个告诉你哪里坏了"这句，说的就是主动扫的价值：即使你没有配正确的告警，结账服务的延迟上升 + 流失也能被抓到。

---

## 总结

**关键结论**

- 1. 打开 Assistant，从对话菜单中选择 Open in Workspace
- 2. 询问你选择的某个服务
- 3. 让 Assistant 探索你的服务并为它写一个 skill

**行文脉络**

- 用 Assistant Investigations 调查任何东西
- Assistant Investigations 的常见用例
- 更大 Assistant 生态中的一块

*（本段由正文结构与核心要点自动整理。）*
