# 任意 agent、任意位置：如何用 Claude、Cursor 及其他任何 AI agent 使用 Grafana Cloud

> 原文标题：Any agent anywhere: How to use Grafana Cloud with Claude, Cursor, and any other AI agent
> 原文链接：https://grafana.com/blog/any-agent-anywhere-how-to-use-grafana-cloud-with-claude-cursor-and-any-other-ai-agent/
> 发布日期：2026-11-06

---

## 核心要点

- Grafana Cloud 提供三条接入路径：内置的 Grafana Assistant、Grafana Cloud MCP server（面向 Claude / ChatGPT / Codex 等兼容客户端）、以及 CLI 工具 gcx（面向 Cursor、Claude Code 与脚本）
- Grafana Cloud MCP server 把告警、dashboard 与遥测暴露给外部 agent，配合 MCP Apps 还能在对话里直接渲染交互式视图，而不只是回一段文字
- gcx 是命令行工具，因为 coding agent 都能执行 shell 命令，所以它天然兼容任何能跑终端的 agent，且不绑定 Cursor
- 在 Grafana Cloud 的 panel 上可以一键「把 panel 发送给 Cursor」，自动带上查询、过滤条件与时间范围，省掉手工复述上下文
- 开源 agent Hermes 同时接 gcx 与 MCP server，即可在 Slack 线程里完成调查并把结论、Grafana Cloud 链接与下一步建议回帖
- 整套方案的定位是「agent、模型、厂商、工作位置都由你选」，Grafana Cloud 只负责提供上下文与工具

## 导读

AI agent 已经进入日常工程流程，但要真正在生产环境里有用地排障，它需要的不只是代码，还需要可观测性数据与上下文。Grafana Labs 的立场是：这份上下文应该出现在你已经在工作的地方——可以是 Grafana Cloud 内置的 Assistant，可以是你 IDE 里的 coding agent，也可以是你自己搭的工具。文章用三个连贯的场景演示了这一点：在咖啡店排队时用手机上的 Claude 查告警、回到笔记本后在 Cursor 里接着查、最后在 Slack 里让开源 agent 完成整轮调查。读完你能清楚三条路径各自的边界，以及 MCP server 与 gcx 分别在什么位置发挥作用。

---

AI agent 正在成为日常工程流程的一部分，帮团队写代码、排查问题、自动化任务。但要在生产环境里真正有用，这些 agent 需要的不只是代码，它们还需要可观测性数据与上下文，才能理解你的各个系统里正在发生什么、调查问题、并帮你采取行动。

在 Grafana Labs，我们相信上下文应该出现在你工作的任何地方。这也是「Grafana Cloud 作为开放的 agentic 可观测性平台」这一核心理念的一部分：你可以用自己喜欢的 AI agent 来操作可观测性数据——不管是 [Grafana Assistant](https://grafana.com/products/cloud/ai-assistant/?pg=any-agent-anywhere-how-to-use-grafana-cloud-with-claude-cursor-and-any-other-ai-agent&plcmt=in-text)、IDE 里的 coding agent，还是你自己搭的工具——从而不必为了调查和排障而切换工具。

本文会用 [Grafana Cloud MCP server](https://grafana.com/docs/grafana-cloud/ai-tools/mcp-servers/cloud-mcp/?pg=any-agent-anywhere-how-to-use-grafana-cloud-with-claude-cursor-and-any-other-ai-agent&plcmt=in-text) 和 [gcx](https://github.com/grafana/gcx) 这类工具，配合实际例子，讲清如何把 Grafana Cloud 接进你的 agentic 工作流。你也可以看我们在 [ObservabilityCON 2026 的那场演讲](https://grafana.com/events/observabilitycon/2026/agenda/any-agent-anywhere-open-agentic-observability-platform/?pg=any-agent-anywhere-how-to-use-grafana-cloud-with-claude-cursor-and-any-other-ai-agent&plcmt=in-text)了解更多。

## 三种用 AI agent 操作 Grafana Cloud 的方式

把 Grafana Cloud 的可观测性数据与上下文带进 AI 工作流有多种方式，取决于你想在哪、以什么方式工作：

- **直接在 Grafana Cloud 里工作：** 用 Grafana Assistant——内置于 Grafana Cloud 的 AI 助手——来调查问题、与可观测性数据交互。
- **接入你偏好的 AI agent：** 用 Grafana Cloud MCP server 把 Grafana Cloud 的数据带进 Claude、ChatGPT、Codex 这类兼容工具。
- **配合 coding agent 与脚本工作：** 用命令行工具 gcx，让 coding agent 直接在自己的工作环境里访问可观测性数据。

下图示意这三种方式共用同一份数据源，区别只在「谁来提问、在哪里提问」：

{{< figure src="/images/posts/grafana/2050-any-agent-anywhere-how-to-use-grafana-cloud-with-claude-cursor-and-any-other-ai-agent/01-three-ways.svg"
    caption="三种接入方式：Grafana Assistant 在平台内，MCP server 面向兼容的外部客户端，gcx 面向终端与脚本；三者读的是同一套 Grafana Cloud 遥测。" >}}

无论你是在 Grafana Cloud 里直接用 Grafana Assistant，还是用自己的 AI agent，都可以选最适合自己的方式。接下来看看 Grafana Cloud MCP server 和 gcx 是如何让这一切在 Grafana Cloud 之外也成为可能的。

## 用 Claude 和 Grafana Cloud MCP server 在手机上调查告警

设想你在咖啡店排队，Slack 上弹出一条来自工程总监的消息：前端出问题了，需要你帮忙。

你的笔记本还在背包里，但开始调查并不一定需要它。把 Claude 连上 Grafana Cloud MCP server 之后，你可以掏出手机问一个简单的问题：「前端为什么慢？有告警在触发吗？」

Claude 可以用 Grafana Cloud 的数据在对话里直接回答。在这个例子里，它确认有告警正在触发、展示了相关信号的图表，并指出了哪些页面受影响。

接着你可以追问：这对前端的健康度有什么影响，问题是什么引起的？Claude 同样能在对话里直接返回一个可视化的 Grafana Cloud 视图，让你对前端应用的状况有更多上下文，判断下一步该查哪里。

这一切都不需要离开对话，也不需要打开笔记本。等你拿到咖啡时，问题已经确认，影响面也开始摸清了。

### 它是怎么工作的：Grafana Cloud MCP server 与 MCP Apps

这个体验由两项能力支撑：Grafana Cloud MCP server 和 MCP Apps。

[Model Context Protocol（MCP）](https://modelcontextprotocol.io/)是一个开放标准，让 AI agent 能连上外部工具与数据源。Grafana Cloud MCP server 把你的 Grafana Cloud 可观测性数据开放给兼容的 agent，使它们可以查询告警、dashboard 与遥测，从而回答问题、调查故障。

这意味着你可以用已经在用的 AI 工具去操作 Grafana Cloud 数据，而不必只依赖可观测性平台内置的助手。

> 💡 **译注**：为什么这两件事要分开讲？因为它们是两个不同层次的开放。MCP server 解决的是「**数据与工具的可达性**」——把 Grafana Cloud 的查询能力包装成一组 agent 可调用的工具，任何实现了 MCP 客户端的工具都能用，这样就不必为每个 AI 产品单独写一套集成。MCP Apps 解决的是「**结果如何呈现**」——如果只回 JSON 或一段文字，用户在手机上看「前端 TTFB 曲线」这种信息是很吃力的，而 MCP Apps 允许服务端把一段可交互的视图直接嵌进客户端渲染。前者决定「能不能查到」，后者决定「查到了看不看得懂」。对可观测性这种极度依赖图表的领域，后者往往才是体验的分水岭。

[MCP Apps](https://modelcontextprotocol.io/extensions/apps/overview) 更进一步，把可交互的 Grafana Cloud 视图直接带进你的 AI 对话。agent 不再只是返回一段问题的文字描述，而是可以在对话旁边展示相关可视化，比如正在触发的告警和前端健康度。

这些视图由 Grafana Cloud MCP server 提供，可以出现在支持它们的 MCP 客户端里。

想了解更多，见 [Grafana Cloud MCP server 文档](https://grafana.com/docs/grafana-cloud/ai-tools/mcp-servers/cloud-mcp/?pg=any-agent-anywhere-how-to-use-grafana-cloud-with-claude-cursor-and-any-other-ai-agent&plcmt=in-text)。

## 在 Cursor 里用 Grafana Cloud 上下文和 gcx 继续调查

现在设想你拿到了咖啡、打开了笔记本，想更仔细地看这个前端性能问题，并让你的 coding agent 帮忙。

你打开 [Grafana Cloud Frontend Observability](https://grafana.com/docs/grafana-cloud/observe-and-act/monitor-applications/frontend-observability/?pg=any-agent-anywhere-how-to-use-grafana-cloud-with-claude-cursor-and-any-other-ai-agent&plcmt=in-text)，dashboard 显示 TTFB（time to first byte）升高——这是这次变慢的症状之一。

你当然可以手工把相关查询、过滤条件与时间范围复制给 coding agent，再解释一遍你在看什么。但 Grafana Cloud 提供了更省事的上下文交接方式。

在 dashboard 的某个 panel 上，你可以点一个按钮，它会自动收集相关信息——包括查询、过滤条件与时间范围。然后你选择目标 agent（这个例子里是 Cursor），把上下文直接发过去。

现在 Cursor 拿到了和你在 Grafana Cloud 里一样的起始上下文。不必从零解释问题，你可以直接让它把受影响的 Pod 与健康的 Pod 做对比。Cursor 会用 gcx 查询 Grafana Cloud，开始排查两者的差异。

这样你就能在自己已经在用的环境里继续调查，而相关的可观测性上下文已经从 Grafana Cloud 带了过来。

### 它是怎么工作的：用 gcx 把 Grafana Cloud 交给 coding agent

[gcx](https://github.com/grafana/gcx) 是 Grafana Cloud 的命令行工具。它让开发者和 coding agent 可以直接从终端与 Grafana Cloud 交互。因为 coding agent 能执行 shell 命令，它们也就能在调查过程中调用 gcx 访问可观测性数据。

gcx 内置了一批精心整理的 agent skills，帮助 coding agent 理解如何用 Grafana Cloud 数据完成常见任务，而不需要一步步指导。agent 也可以自行发现可用命令，用它们探索系统的不同部分，包括服务、数据库与前端的会话。

例如，gcx 提供这些命令：

- **探索应用服务：** 查看服务及其操作，理解应用行为。
- **调查数据库：** 在性能调查中列出并查看数据库实例。
- **检查前端活动：** 获取前端应用信息与会话，理解终端用户体验。

下面是可用命令的示例（省略了参数）：

```
gcx
├─ appo11y
│  ├─ services get
│  └─ services list-operations
├─ dbo11y
│  ├─ instances list
│  └─ instances get
└─ frontend
   ├─ apps list
   └─ sessions get
```

在我们的例子里，gcx 让 Cursor 能越过最初那条告警，查询更多可观测性数据来引导调查。而因为 gcx 是在命令行上工作的，这种方式并不限于 Cursor——其他能执行 shell 命令的 coding agent 同样可以用，从而把 Grafana Cloud 数据纳入既有的开发与自动化流程。

想了解更多、快速上手，请访问 [GitHub 上的 gcx 仓库](https://github.com/grafana/gcx)。

## 串起来：用开源 agent 在 Slack 里调查问题

如果你更希望不离开 Slack 就完成调查呢？你可以把 [Hermes](https://github.com/NousResearch/hermes-agent) 这样的开源 agent 通过 gcx 与 Grafana Cloud MCP server 同时接到 Grafana Cloud 上。

下图示意这条链路：提问在 Slack 里发生，实际的数据访问由 Hermes 通过 gcx 命令或 MCP 工具完成：

{{< figure src="/images/posts/grafana/2050-any-agent-anywhere-how-to-use-grafana-cloud-with-claude-cursor-and-any-other-ai-agent/02-slack-hermes.svg"
    caption="Hermes 把 Slack 对话与 Grafana Cloud 连起来：它既能执行 shell 命令调 gcx，也能调用 MCP server 暴露的工具，两条路读的是同一份遥测。" >}}

举个例子，设想你的团队报告转账成功率下降，但流量看起来正常。你可以直接在 Slack 里让 Hermes 调查，提供受影响的应用、时间窗口与相关上下文。

Hermes 随后可以用 gcx 命令与 MCP 工具去查底层请求、检查用户会话，并把结果与更早的时间窗口做对比。之后它可以把发现回帖到 Slack 线程里，附上 Grafana Cloud 链接、可能的原因与建议的下一步。

## 收尾

用 Grafana Cloud，agent、模型、厂商以及你在哪里工作都由你来选。Grafana Cloud 则负责给你的 agent 提供调查问题、定位根因、采取行动所需的可观测性上下文与工具。

想自己试？这里有三条入门路径：

1. **从 [Grafana Assistant](https://grafana.com/docs/grafana-cloud/platform/grafana-assistant/?pg=any-agent-anywhere-how-to-use-grafana-cloud-with-claude-cursor-and-any-other-ai-agent&plcmt=in-text) 开始**，直接在 Grafana Cloud 里调查与排障。
2. **通过 [Grafana Cloud MCP server](https://grafana.com/docs/grafana-cloud/ai-tools/mcp-servers/cloud-mcp/?pg=any-agent-anywhere-how-to-use-grafana-cloud-with-claude-cursor-and-any-other-ai-agent&plcmt=in-text) 接入你偏好的 agent**，把可观测性数据带进兼容的 AI 工具。
3. **探索 [gcx](https://github.com/grafana/gcx)**，把 Grafana Cloud 接进你的 coding agent、脚本与终端工作流。

---

## 总结

- **三条路径不是竞争关系，而是覆盖不同的工作位置。** Assistant 适合已经在 Grafana Cloud 里做调查；MCP server 适合你想留在 Claude、ChatGPT 这类对话界面；gcx 适合你的工作在终端或 IDE 里。选哪条取决于「你此刻在哪」，而不是能力高下。
- **MCP server 与 gcx 的分工值得记住。** 前者是协议级集成，提供结构化的工具与可渲染视图；后者是进程级集成，靠 shell 命令赋能任何能跑终端的 agent。想接一个自己写的 agent，gcx 几乎零成本；想接一个支持 MCP 的现成产品，MCP server 更顺。
- **上下文交接是这套方案里最实用的细节。** 从 panel 一键发送给 Cursor，自动带上查询、过滤条件与时间范围，避免了「解释我在看什么」这一步——这是把可观测性工具和 coding agent 真正接上的关键摩擦点。
- **MCP Apps 是移动端体验的前提。** 在手机上用纯文本描述「前端 TTFB 抬升」几乎没法判断，而直接在对话里渲染出曲线与告警状态才能支撑「排队时完成初判」这个场景。
- **这套方案的边界在于上下文，不在于 agent。** Grafana Cloud 提供的是遥测与查询工具，agent 提供的是推理；文中 Hermes 能给出「可能原因与下一步建议」，但结论仍需要人验证——它替代的是反复手工查 dashboard 的动作，不是工程师的判断。
