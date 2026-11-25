# 关于 AI Week 的思考，以及用可观测性与 AI 解决问题的未来

> 原文标题：Reflections on AI Week, and the future of solving problems with observability and AI
> 原文链接：https://grafana.com/blog/ai-week-recap/
> 发布日期：2026-07-31

---


## 核心要点

- 从 2024 年开始，我们看到太多 AI 特性被硬塞进它们并不属于的地方
- gcx 与 Cloud MCP server：为你和你的 AI agent 提供结构化的 Grafana 访问
- Agent Observability：不再有黑盒 agent。看它们做什么、评估它们的输出、提早发现问题
- Workspace：Assistant 的 agent 原生全页面主页
- Assistant Investigations：把它指向一个告警或事故，它替你调查

## 导读

感谢你与我们一起度过 AI Week。我们为收到的反响感到欣喜，也很享受回复你的问题。谢谢你的参与。（全文分 4 个小节展开。）

---

我在 [LinkedIn 与](https://www.linkedin.com/posts/evgeni-john-biriukov-04276a82_grafana-observability-aiagents-share-7487734574739935232-6_vv/?utm_source=share&utm_medium=member_desktop&rcm=ACoAAA6Y2WwBc350hfJDWnvlYkSoJv2pg2Qa5-w) [Reddit](https://www.reddit.com/r/grafana/comments/1v928us/comment/p0c9wnl/) 上最喜欢的几条留言包括：

*"Grafana 最新的这些公告不只是'AI 特性'。它们标志着可观测性平台正在变成什么的一种转变。"*

*"我让 Claude 迁移、更新并验证了几十个手写 dashboard……效果惊人地好……用 MCP 加 Claude，30 分钟就完成 95%。"*

## **好氛围**

虽然 AI Week 即将结束，但故事并不止于此。和你一样，我们正处在 AI 与可观测性如何协同快速解决问题的一次重大转变之中。

没有你我们做不到。所以请在你自己的团队里试用我们的工具，告诉我们哪里做对了，也告诉我们哪里还需要继续迭代。我们知道很多人都已经对变化的速度感到被落下，所以我们的使命是把你追上、过滤掉所有噪声，并把 agentic 运营中最棒的东西带给你。

这就是为什么我想用这一周的最后这篇文章，回顾我们是怎么走到这里的，并展望接下来还有什么——对 Grafana Labs 的 AI 工具、对软件开发与管理行业，而最重要的是，对像你这样的用户。

## **我们的故事**

在 Grafana Labs，我们一直试图在可观测性的最前沿创新，以解决内部与外部用户带给我们的真实问题。但在 LLM 这件事上，我们入场有点晚。坦白说，[我们当时是怀疑的](https://grafana.com/blog/ai-in-observability-at-grafana-labs-making-observability-easy-and-accessible-for-everyone/?pg=ai-week-recap&plcmt=in-text)。从 2024 年开始，我们看到太多 AI 特性被硬塞进它们并不属于的地方。而即使用例说得通，这些工具似乎也无力真正执行那项任务。

当我们开始看到 LLM 自己在循环里跑起来时——也就是 agent 诞生时——我们意识到事情已经变了。

毫无疑问，agent 已经改变了我们构建软件的方式。你不必费力就能找到被 Claude、Codex 或 Copilot 大幅加速的人——即使他们并没有在 *loop-maxing*、*mob-vibing*，或者在 *adversarial arena* 里让 agent 互相对抗。

多亏了 agent，我们构建得更多、交付得更多。不仅如此，我们还在以全新的方式工作。当你的 agent 在*思考*时，你在做什么？有些工程师同时在推进多个项目。我是字面意思：一个 agent 在烹煮时，他们在给另一个 agent 下 prompt。

变化的速度已经大幅提高，而众所周知，变化正是麻烦开始的地方。现在每位工程师产生的运营需求都比以往任何时候更多，而且这没有放缓的迹象。自然地，在 Grafana Labs，我们觉得自己有责任帮助你和你的团队在这个新世界里适应并繁荣。

Grafana Labs 的 AI 团队在过去一年显著成长，但我们依然致力于那种已经在帮助数千名用户的实验与创新。我们会继续以最高标准要求自己：我们永远不会发布 AI 垃圾工具，也不会为了 AI 而 AI。要正确做到这一点，我们需要你的帮助。你的反馈——无论好坏——帮助确保我们在解决真实问题，也帮助我们持续检验自己的假设。

## **AI Week 回顾**

下面重温一下这一周的进展。

**现已正式发布（GA）：**

- **[Workspace](https://grafana.com/docs/grafana-cloud/platform/grafana-assistant/platform/workspace/?pg=ai-week-recap&plcmt=in-text)**：Assistant 的 agent 原生全页面主页
- **[gcx](https://grafana.com/docs/grafana/latest/as-code/observability-as-code/grafana-cli/gcx/?pg=ai-week-recap&plcmt=in-text)** **与** **[Cloud MCP server](https://grafana.com/docs/grafana-cloud/ai-tools/mcp-servers/cloud-mcp/?pg=ai-week-recap&plcmt=in-text)**：为你和你的 AI agent 提供结构化的 Grafana 访问
- **[Assistant Investigations](https://grafana.com/docs/grafana-cloud/platform/grafana-assistant/platform/investigation/?pg=ai-week-recap&plcmt=in-text)**：把它指向一个告警或事故，它替你调查
- **[Automations](https://grafana.com/docs/grafana-cloud/platform/grafana-assistant/platform/automations/?pg=ai-week-recap&plcmt=in-text)**：按计划自动化你的工作
- **[Agent Observability](https://grafana.com/docs/grafana-cloud/observe-and-act/agent-observability/?pg=ai-week-recap&plcmt=in-text)**：不再有黑盒 agent。看它们做什么、评估它们的输出、提早发现问题
- **[AI SDK](https://github.com/grafana/ai-sdk)** **（开源）**：在 Grafana 之上构建你自己的 AI agent 与应用

**预览中、可以上手玩：**

- **[Assistant Watchers](https://grafana.com/docs/grafana-cloud/platform/grafana-assistant/platform/watchers/?pg=ai-week-recap&plcmt=in-text)**：面向你系统的 agentic 告警
- **[Assistant Search](https://grafana.com/docs/grafana-cloud/platform/grafana-assistant/platform/assistant-search/?pg=ai-week-recap&plcmt=in-text)**：用自然语言搜索任何东西
- **[移动端 Assistant](https://grafana.com/docs/grafana-cloud/platform/mobile-app/?pg=ai-week-recap&plcmt=in-text)**：把 Assistant 带在身边，任何地方
- **[桌面端 Assistant](https://forms.gle/HPkPgqUAHm61jPS78)** **（Private Preview）**：可访问你本地文件、代码与工具的 Assistant
- **[Microsoft Teams 中的 Assistant](https://forms.gle/KtP1WGkFE7PHWA7b7)** **（Private Preview）**：团队工作的地方就能用 Assistant
- **[由 OpenAI 驱动的 Assistant](https://forms.gle/rDyKqNLjmLitx5uy9)** **（Private Preview）**：在 OpenAI 模型上运行 Assistant
- **[Agentic Testing](https://grafana.com/docs/grafana-cloud/testing/agentic-testing/?pg=ai-week-recap&plcmt=in-text)** **（实验性）**：让 agent 替你的网站做测试

除了这些重大揭晓，团队也写了背后思考。既有[从最开始就把可观测性烘进去](https://grafana.com/blog/smarter-onboarding-and-planning-with-grafana-assistant-how-to-ensure-observability-is-baked-in-from-the-start?pg=ai-week-recap&plcmt=in-text)的理由，也有[如何让你的 coding agent 访问遥测、从而对你交付的东西保持信心](https://grafana.com/blog/telemetry-driven-development-how-to-gain-confidence-in-your-coding-agents-behavior-with-gcx-and-grafana-mcp?pg=ai-week-recap&plcmt=in-text)。还有如何[把运营的苦活自动化](https://grafana.com/blog/automate-all-the-things-how-to-use-grafana-cloud-s-ai-to-relieve-the-operational-burden?pg=ai-week-recap&plcmt=in-text)，以及源自扩展 Grafana Assistant 本身这一挑战的、关于[如何在你的 agent 中建立信任](https://grafana.com/blog/how-to-build-a-trust-platform-for-your-agent-with-grafana-agent-observability?pg=ai-week-recap&plcmt=in-text)的指导。你可以在 [Grafana 博客](https://grafana.com/blog/?pg=ai-week-recap&plcmt=in-text)上找到它们全部。

我们也揭开了一些东西实际上是怎么建的面纱。有关于 [gcx（我们为人和 agent 打造的命令行工具）](https://medium.com/grafana-labs/clis-in-the-age-of-agents-how-we-designed-gcx-cdfca8954b30)与 [Assistant Search](https://medium.com/grafana-labs/search-but-deeper-how-grafana-assistant-finds-the-right-context-c3a1e27beea5) 的幕后故事，以及一瞥[我们在 Grafana Labs 是如何构建的](https://medium.com/grafana-labs/how-we-build-ai-at-grafana-labs-small-steps-that-add-up-to-actually-useful-ai-2dcd7b2b3184)。这些都可以在我们的工程博客 [Unprompted](https://medium.com/grafana-labs) 上找到。

我们的首个 AI Week 到此收官。告诉我们你觉得怎么样、你希望看到更多什么、以及如果我们再办一次可以在哪里改进。

就个人而言，我希望你看到团队正倾注到我们新工具中的专注与创造精神。在这个令人兴奋的领域里构建，我们玩得很开心，也迫不及待想在你亲手上手试过之后听到你的反馈。

## **接下来是什么？**

那么，我们从这里往哪走？外面的事情正以令人兴奋又令人却步的速度持续变化。我们开始在更有意义的任务上信任 AI，也看到它能在我们的工作流中可靠运行的场景。已经有人为 Assistant 与 Assistant Investigations 搭起的 skill 与 MCP 组合令我们印象深刻，他们把它更深入地集成进了自己的系统与团队中。

在 Grafana Labs，我们正在塑造一个 AI 消除日常运营苦活的未来，让工程师能专注于下一步。随着遥测洞察在组织内部变得人人可及，我们预期会转向更多数据驱动的请求与更深入、更有启发的讨论，最终让我们做出更好的决策。

自动改进回路可以基于你的遥测（可以是基础设施 metrics，也可以是业务数据）优化代码、跑 A/B 测试，并推出胜出的组合。用户提交的 bug 报告在人类看到之前就已经被预先调查过，从而丰富支持体验并加快解决速度。自动化 agent 可以执行清洁维护工作，并生成智能报告，在正确的时间落到正确的地方。

需要适应的东西很多，但我们打算陪你走每一步。再次感谢你在 AI Week 期间与我们相伴，也请今年十月来旧金山的 [ObservabilityCON 2026](https://grafana.com/events/observabilitycon/?pg=ai-week-recap&plcmt=in-text) 与我们相聚，了解 Grafana Labs 在 AI 各方面的最新进展。

下图示意 AI Week 的发布矩阵与文章脉络：

```
   GA（已正式发布）
   ┌──────────────────────────────────────────────────────────┐
   │ Workspace           agent 原生全页面工作空间            │
   │ gcx + Cloud MCP     给人也给 agent 的结构化访问         │
   │ Investigations      指向告警/事故 → 自动调查            │
   │ Automations         按计划自动化工作                    │
   │ Agent Observability 观察/评估 agent，非黑盒             │
   │ AI SDK（开源）      在 Grafana 上自建 agent/应用        │
   └──────────────────────────────────────────────────────────┘

   Preview / 实验
   ┌──────────────────────────────────────────────────────────┐
   │ Watchers（预览）    agentic 告警                        │
   │ Search（预览）      自然语言搜索                        │
   │ 移动端 / 桌面端     随身 / 可访问本地文件与工具         │
   │ Microsoft Teams     在团队工作处使用                    │
   │ OpenAI 驱动         换模型运行                          │
   │ Agentic Testing     让 agent 测你的网站（实验性）       │
   └──────────────────────────────────────────────────────────┘

   配套博文（一周四篇，各对应一个阶段）
   ┌──────────────────────────────────────────────────────────┐
   │ 规划    → 从上手到把可观测性内建（baked in from start） │
   │ 开发    → 遥测驱动开发（gcx + Grafana MCP）             │
   │ 运营    → 自动化重复检查（Automations/Watchers）        │
   │ 信任    → 为自己的 agent 建信任平台（Agent Observability）│
   └──────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这篇是 AI Week 的收官文，除了清单以外，最有信息量的是它对**入场时机**的坦白："我们在 LLM 上入场有点晚，坦白说当时是怀疑的"，理由是 2024 年看到太多"AI 特性被硬塞进不属于它的地方"。转折点是"看到 LLM 自己在循环里跑起来"——即从"一问一答"变成"自行迭代"，这个观察值得记住：区分"AI 特性"和"agent"的界线不在模型能力，而在**是否形成自主循环**。另外文中有几个社区造词直接保留没译：*loop-maxing*（把 agent 循环压到极致）、*mob-vibing*（一群人一起 vibe coding）、*adversarial arena*（让 agent 互相对抗的竞技场），这些是口语化术语，翻译反而会失真。"当你的 agent 在思考时你在做什么？一个 agent 在烹煮，他们在给另一个 agent 下 prompt"这一句精准描述了当前工程实践的真实形态——**并行编排多个 agent**，也正是文章后面说"每位工程师产生的运营需求比以往更多"的根源：产出变快，但变更量、需要判断的事项也随之膨胀。清单上值得注意的分层：GA 的六项基本覆盖了"访问层"（Workspace/gcx/MCP）、"自动化层"（Investigations/Automations）、"观测层"（Agent Observability）与"构建层"（AI SDK），而 Preview 里的桌面端 Assistant（可访问本地文件与代码）和 Agentic Testing 是两个方向性更强的实验。

---

## 总结

**关键结论**

- 从 2024 年开始，我们看到太多 AI 特性被硬塞进它们并不属于的地方
- gcx 与 Cloud MCP server：为你和你的 AI agent 提供结构化的 Grafana 访问
- Agent Observability：不再有黑盒 agent。看它们做什么、评估它们的输出、提早发现问题

**行文脉络**

- **好氛围**
- **我们的故事**
- **AI Week 回顾**
- **接下来是什么？**

*（本段由正文结构与核心要点自动整理。）*
