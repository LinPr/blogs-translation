# AI 驱动的可观测性：更快解决故障、减少告警疲劳、扩大可及性

> 原文标题：AI-powered observability: Resolve incidents faster, reduce alert fatigue, and expand access
> 原文链接：https://grafana.com/blog/grafana-assistant-ga-assistant-investigations-preview/
> 发布日期：2025-10-08

---


## 核心要点

- 自从我们首次在 GrafanaCON 2025 上发布 Assistant 以来，我们看到了大量热情和参与，早期用户已经获得了可衡量的收益
- 想了解 ObservabilityCON 2025 的全部新闻，请看我们 recap 所有重大发布的那篇博客！
- 产品内引导：我们加了教程和内置的提示词指南，帮你快速拿到价值、扩大采用面。通过给非可观测性团队提供自助访问能力，你还能减轻对本来就紧绷的 SRE 的依赖
- 它会并行收集证据、生成发现与假设，然后给出可执行的缓解与修复建议
- 这种不确定性——以及必须迅速找到答案的压力——历来是 on-call 工程师最让人神经紧绷的部分之一，但现在已经不必如此了

## 导读

当一场故障砸到你头上时，你往往会带着一大堆问题开始：*为什么延迟这么高？这次中断是什么引起的？此刻我们正在损失多少钱？*（全文分 3 个小节展开。）

---

这种不确定性——以及必须迅速找到答案的压力——历来是 on-call 工程师最让人神经紧绷的部分之一，但现在已经不必如此了。与其手忙脚乱地试图一次搞懂所有可观测性数据，不如深吸一口气，打开 Grafana Cloud，问 [Grafana Assistant](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/?pg=blog&plcmt=body-txt)：「我的服务现在怎么了，这会影响收入吗？」

**Grafana Assistant** 是专为 Grafana 打造的上下文感知 AI agent，它会接下这个请求，启动一次为你这套技术栈量身定制的调查，然后替你去探索数据——也陪你一起探索。每当调查浮现出新线索，assistant 会分享相关上下文，并把你指到技术栈中正确的位置，好让你尽快把服务恢复正常。

这是 Grafana Cloud 中与数据交互方式的一次令人兴奋的改变。在 [ObservabilityCON 2025](https://grafana.com/events/observabilitycon/?pg=blog&plcmt=body-txt) 上，我们很高兴揭晓这一演进旅程的下一步：宣布 **Grafana Assistant 正式 GA**，以及 **Grafana Assistant Investigations** 进入 public preview——这是一个[由 AI 驱动的功能](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/introduction/investigations/?pg=blog&plcmt=body-txt)，它扩展了 Grafana Assistant，用来加速**多步骤的故障调查**。

把这些工具合起来看，它们会帮你加快根因分析、减少告警疲劳，并让任何技能水平的用户都能用上可观测性。

## 借助最新改进，从 Assistant 获得更多

你可以把 Assistant 理解成面向**所有用户**的 AI 副驾。它直接嵌在 Grafana Cloud UI 里（点击右上角的闪光图标即可打开聊天窗口），帮你：

- 更快地编写和调试查询
- 构建并优化 dashboard
- 调查问题与异常
- 理解遥测趋势与模式
- 用自然语言更直观地操作 Grafana

自从我们首次在 [GrafanaCON 2025](https://grafana.com/blog/2025/05/07/llm-grafana-assistant/?pg=grafana-assistant-ga-assistant-investigations-preview&plcmt=in-text) 上发布 Assistant 以来，我们看到了大量热情和参与，早期用户已经获得了可衡量的收益。

> 「对我们来说最大的用例之一是降低工程师的认知负担」LexisNexis Risk Solutions 软件工程总监 Neil Wilson 说，「Grafana Assistant 帮我们更快找到根因——而且不需要对我们复杂系统的每个部分都有深厚专业知识。这缩短了培训时间，也降低了某位专家离职带来的风险。」

随着 GA 版本的发布，我们很高兴分享一些额外增强：

- **Profiles 支持**：Assistant 现在支持你所有的遥测信号，因此你可以分析 profiles，并基于自然语言提示自动生成和优化 PromQL、LogQL、TraceQL 查询——不需要任何语法知识。
- **产品内引导**：我们加了教程和内置的提示词指南，帮你快速拿到价值、扩大采用面。通过给非可观测性团队提供自助访问能力，你还能减轻对本来就紧绷的 SRE 的依赖。
- **MCP server 支持**：连接你选择的任意远程 MCP，把组织知识与工具体系引进来。随后 assistant 就能从这个 server 取信息，并把这些知识同你的可观测性数据关联起来。
- **企业级访问控制**：在 Grafana Cloud 已有的 RBAC 之上，Grafana Assistant 现在提供 [Assistant 专属的角色与权限](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/privacy-and-security/?pg=blog&plcmt=body-txt)。管理员可以细粒度地配置对规则、Assistant Investigations、MCP server 管理等功能的访问，确保团队能把可观测性工作流同企业安全与合规要求对齐。

> 💡 **译注**：**MCP（Model Context Protocol）是 Anthropic 提出的开放协议，用于把「外部系统/数据源」以标准化方式暴露给 LLM 应用**。**在可观测性场景里，它解决的是一个非常具体的问题**：**通用大模型不知道你公司的"部署流程"、"服务负责人是谁"、"这个告警对应的 runbook 在哪"**——**这些知识散落在 Confluence、Jira、PagerDuty、内部 wiki 里**。**MCP server 就是把这些系统统一封装成一个模型可调用的接口层**：**模型按需"查询"而不是被"塞进 prompt"**。**这比"把所有文档喂给模型"高明的地方在于**：**（1）信息是最新的**（每次查实时数据源，不是训练时的快照）；**（2）有权限边界**（模型只能看到你给这个 server 暴露的那部分）；**（3）可审计**（每一次查询都留痕）。**顺带说明**：**这也是让 AI 排障从"猜"变成"查"的关键**——**没有 MCP，模型只能从你的日志文本里推断"这可能是数据库问题"；有了 MCP，它可以直接问「这个服务的 on-call 是谁、最近有没有发版、上次同类告警是怎么处理的」**。

我们还很高兴地分享 Assistant 的 Slack 集成私有预览（[在此报名](https://forms.gle/BNGFj8nf8ELoviSF9)获取访问）。现在你可以把 Assistant 带到任何地方。此外，你可以在 Slack 里直接完成大部分 Assistant 任务——**不需要切换上下文**！更多细节敬请期待。

## 自主的多步骤故障调查：Assistant Investigations 登场

如果 Assistant 是你在 Grafana Cloud 里找答案的 AI 副驾，那么你可以把 **Assistant Investigations** 理解为你在故障期间帮你缩小上下文的**支援团队**。

故障可能因各种原因发生。而如果你是那个 on-call 的人，你最重要的任务之一就是搞清楚**什么不是**问题的原因。把所有这些线索追一遍、把所有死胡同都划掉，非常耗时——而这正是 Assistant Investigations 的用武之地：它可以**同时**考察多种可能性。

它协调多个专门的 agent 去分析你的可观测性栈，深入到你的 metrics、logs、traces 和 profiles 中去找异常，并拼出你系统的全貌。它会**并行收集证据**、生成发现与假设，然后给出可执行的缓解与修复建议。而且由于它直接嵌在 Assistant 里，你得到的是一条无缝、有引导的复杂故障解决工作流。

你可以随时要求 Grafana Assistant 引入 Assistant Investigations 的上下文，反之亦然。发现了什么应该被纳入考虑的东西？直接告诉 assistant 去更新你的调查即可。

该功能会自动推送给所有可访问 Grafana Assistant 的 Grafana Cloud 客户。

### 如何开始使用 Assistant Investigations

下次收到告警时，你可以从聊天窗口启动一次调查，我们的 agent 就会开始探索你的技术栈，去揭示根因、找出关联，并在你处置故障的过程中给你指引。

上手很简单：在 Assistant 里点击 **Deep Investigation** 按钮，然后提一个问题。例如：「为什么我的支付服务延迟很高？」Assistant Investigations 随后会制定一个调查计划；你随时可以查看进度。

## Grafana Labs 在 AI 工具上的不同做法

我们清楚这是一个充斥着炒作、也确有理由保持谨慎的领域。正因如此，我们很在意做出**感觉无缝、且能很好地融入用户在 Grafana 中的实际工作**的功能。归根结底：我们要让你的可观测性之旅更简单。

我们的做法是把 AI 直接嵌进可观测性工作流的核心，重新定义团队与数据的交互方式。我们也本着「**human in the loop**」（人在环中）的理念来设计这些系统。Assistant 和 Assistant Investigations 会适应你的输入、从你的提示中学习，让每一步都更高效、更贴合你的工作方式。

而且我们不只是**开发**这项技术——我们也在**内部使用**它。我们理解工程师面对的困境，因为我们自己也在面对。比如，我们明白灵活性的重要，这就是为什么我们认为 Slack 和 MCP server 集成能帮你更快完成工作，无论什么时间、无论你用什么工具。我们也会继续构建和改进 AI 能力，让它们能被裁剪成贴合你需求的样子。

想更多了解我们关于把 AI 引入可观测性的理念，请看我们最近[关于这个主题的博客](https://grafana.com/blog/2025/08/14/ai-in-observability-at-grafana-labs-making-observability-easy-and-accessible-for-everyone/?pg=grafana-assistant-ga-assistant-investigations-preview&plcmt=in-text)。想了解更多关于 Assistant 和 Assistant Investigations 的信息，请看[对应的文档](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/?pg=grafana-assistant-ga-assistant-investigations-preview&plcmt=in-text)。

想了解 ObservabilityCON 2025 的全部新闻，请看我们[ recap 所有重大发布的那篇博客](https://grafana.com/blog/2025/10/08/observabilitycon-2025-announcements/?pg=grafana-assistant-ga-assistant-investigations-preview&plcmt=in-text)！

想了解更多关于 Grafana Cloud AI 的信息（包括 Assistant 和我们的其他 AI 能力的常见问题），请看我们的 [AI observability](https://grafana.com/products/cloud/ai-observability?pg=the-year-in-ai-at-grafana-labs&plcmt=in-text) 页面。

---

下图把「Assistant（单轮问答）」与「Assistant Investigations（多步骤并行调查）」的分工画出来：

```
   on-call 工程师
        │  「支付服务为什么延迟高？」
        ▼
   ┌──────────────────────────────────────────────────────┐
   │  Grafana Assistant（GA）— AI 副驾                     │
   │  · 写/调试查询（PromQL / LogQL / TraceQL）            │
   │  · 建/优 dashboard                                    │
   │  · 解释遥测趋势                                       │
   │  · 自然语言导航 Grafana                                │
   │  嵌入位置：Grafana Cloud UI 右上角闪光图标             │
   └────────────────────┬─────────────────────────────────┘
                        │ 点击 **Deep Investigation**
                        ▼
   ┌──────────────────────────────────────────────────────┐
   │  Assistant Investigations（public preview）           │
   │  协调多个专用 agent，**并行**取证：                    │
   │                                                      │
   │   agent A ──▶ metrics   ┐                            │
   │   agent B ──▶ logs      ├─▶ 汇总：发现 + 假设          │
   │   agent C ──▶ traces    │   「什么**不是**原因」也重要 │
   │   agent D ──▶ profiles  ┘                            │
   │                                                      │
   │   产出：可执行的缓解 / 修复建议                        │
   └────────────────────┬─────────────────────────────────┘
                        │  上下文双向流动
                        ▼
   ┌──────────────────────────────────────────────────────┐
   │  外部知识与工具体系                                    │
   │  · MCP server（组织知识、内部文档、runbook）           │
   │  · Slack（在对话里直接完成大部分 Assistant 任务）      │
   └──────────────────────────────────────────────────────┘
                        │
                        ▼
   回到调查：人补充线索 → 告诉 assistant 更新调查 → 继续
```

**关键点**：Assistant 解决的是「一次问答」，Investigations 解决的是「需要并行试错的多线索排查」——**后者最有价值的产出往往不是「找到了原因」，而是「排除了一批原因」**，因为 on-call 最耗时的正是这条排除路径。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

**Tags**：[AI](https://grafana.com/tags/ai-ml?pg=grafana-assistant-ga-assistant-investigations-preview)、[Assistant Investigations](https://grafana.com/tags/assistant-investigations?pg=grafana-assistant-ga-assistant-investigations-preview)、[Grafana Assistant](https://grafana.com/tags/grafana-assistant?pg=grafana-assistant-ga-assistant-investigations-preview)

> 💡 **译注**：**「找出**什么不是**问题的原因」这句话看着像文字游戏，但它其实精确描述了 on-call 工作的真实结构，也是多 agent 并行调查的技术合理性所在**。**一个典型的中等故障，可能同时有 8 个候选原因**：**最近发版？数据库连接池？某个依赖服务降级？流量突增？GC 变长？DNS 解析变慢？证书将过期？某台机器磁盘满了？**——**人排查时必须串行：先看发版记录（5 分钟），不像；再看数据库指标（5 分钟），不像；再看依赖服务（5 分钟）……**——**如果真正的答案是第 8 个，你已经花了 35 分钟在排除上**。**而如果这 8 个方向能**并行**被查，且每一个都能在 1 分钟内被确认/排除，那么总耗时就是 1 分钟**。**这就是 multi-agent 架构在故障调查里最实在的价值**：**不是"AI 比人聪明"，而是"AI 可以同时开 8 个窗口并且不觉得无聊"**。**这也解释了为什么产品的产出描述里，'生成发现与假设'和'给出建议'是并列的**——**假设（hypotheses）的意义就在于它们是可以被下一步验证或否定的**。**顺带一个实践提醒**：**因为排除过程需要"我确认过这条路径没问题"的确定性，人工复核仍然必要**——**AI 说"我查了发版记录，最近 24 小时没有发布"，你需要确认它查的是对的环境、对的仓库**。**这也是为什么文章反复强调"human in the loop"和"引导式工作流"**——**在排障这种高代价场景里，AI 的定位必须能被随时打断和纠正**。

> 💡 **译注**：**「Assistant 支持全部遥测信号，包括 profiles」这条更新，比它乍看之下重要得多，值得说说为什么**。**PromQL / LogQL / TraceQL 这三种查询语言，虽然语法各异，但它们的**心智模型是相似的**：**都是"选一个指标/日志流/服务，加过滤条件，做聚合"**——**模型学起来有大量可迁移的模式**。**而 profiles 的查询模型完全不同**：**它的核心不是"选数据然后聚合"，而是"看一棵调用树的形状"**——**火焰图的本质是一个树结构，你要问的是"这棵树的哪个分支最宽"、"这个分支是从哪里长出来的"、"和上个小时相比多出了哪一段"**。**它没有 `SELECT ... WHERE ... GROUP BY` 这种线性结构**。**所以"支持 profiles"意味着模型必须理解一种**非表格的数据形态**——**这也是为什么这条能力被放在 GA 的增强列表里、而不是当作小事**。**从用户角度看，这条最有价值的场景是**：**"为什么这个服务 CPU 高"这个问题的答案往往不在 metrics 里，而在火焰图里**——**metrics 只能告诉你"CPU 是 80%"，profiles 才能告诉你"其中 40% 花在一个正则匹配上，而那个正则每处理一条日志都要跑一次"**。**一旦 AI 能读 profiles，它就第一次有能力回答"该改哪行代码"这个层级的问题**。**顺便说，这也解释了本文开头那个例子为什么问"会影响收入吗"**——**能直接答收入影响的，往往需要把 profiles 的"哪个函数慢"和 traces 的"哪个请求路径慢"和 metrics 的"多少请求受影响"三层串起来**，**而这正是单一信号回答不了的问题**。

> 💡 **译注**：**「Assistant 专属的角色与权限」这条企业级特性，是 AI 功能能不能真正进大公司的分水岭，值得解释清楚它为什么比功能本身更难做**。**一个 AI 助手在 demo 里表现得很好，和它能在受监管企业里上线，中间隔着的是**权限模型**这道墙**。**核心矛盾在于**：**LLM 的工作方式是"读一大片上下文然后推理"，而企业的安全模型是"每个数据点都有归属和访问规则"**——**这两者天然冲突**。**举个具体的**：**一个初级工程师问 Assistant「为什么支付服务慢」，AI 在调查中调用了数据库的连接数指标**——**但这个工程师本来没有权限看数据库层的指标**（**因为他不在 DBA 组**）。**那么 AI 该怎么办**？**如果它照实回答，就等于 AI 成了一个绕过 RBAC 的后门**；**如果它完全不提，那这次调查的结论就是不完整的、可能误导人**。**所以真正的解法必须是"AI 的每一次取数都带着提问者的身份去鉴权"**——**这意味着 AI 不能用一个超级账号去查所有数据，它必须 impersonate 调用者**。**这解释了两件事**：**（1）为什么文章把这条放在"GA 增强"里而不是小功能**——**它是"能不能卖给大企业"的开关**；**（2）为什么它说的是"Assistant 专属的角色与权限"，而不是"复用现有 RBAC"**——**因为 AI 场景需要新的权限粒度**：**"能不能用 Investigations"、"能不能管理 MCP server"这些是**新出现的、原来不存在的权限位**（**原来的 RBAC 里没有"允许这个 AI 替你并行调查"这种概念**）。**实践建议**：**上线 AI 助手前，先把"哪些数据能被 AI 读"这件事想清楚**——**尤其是那些"技术上可读、但业务上敏感"的**（**用户 PII 会不会被写进日志、进而被 AI 读出来、再被复述到 Slack 里**）。**这是很多团队踩过的坑**：**AI 本身不泄密，它只是忠实地转述了你早就记录在日志里、但从没人看过的东西**。

> 💡 **译注**：**「我们也在内部使用它」这句话在厂商博客里很常见，容易当客套话跳过，但在这个产品上它有实质含义**。**Grafana Labs 自己就是一个重度可观测性用户**——**他们的 Cloud 平台本身跑着大量服务，有真实的 on-call 轮值、真实的故障、真实的 PagerDuty 告警**。**这意味着这个产品有一个其他 AI 功能少有的优势：**有真实的第一手用户**。**具体体现在哪**？**（1）评估标准不是"回答得像不像专家"，而是"凌晨三点它有没有真的帮上忙"**——**这两者差别巨大，因为 demo 里最讨喜的回答往往是"面面俱到但没用"的那种**；**（2）能发现"AI 说得对但工程上做不到"的问题**——**比如 AI 建议"把这个查询的基数降下来"，但如果降基数会丢掉一个关键 label，这个建议在实操中就得被否掉**。**内部使用的团队能立刻发现这类问题**；**（3）能校准"该多主动"**——**AI 副驾最难调的不是能力，而是**分寸**：**太被动了没用（你得自己知道问什么），太主动了烦人（你正在看 dashboard，它跳出来说"我发现了一个异常"）。**而这种分寸只能靠真实日常使用来打磨**。**顺带说一个可以对照的观察**：**文章提到"human in the loop"、"adapt to your input"、"learning from your cues"——这三个词都在描述同一件事：把控制权留在人手上。**这既是产品理念，也是厂商在监管与信任上的必要姿态**——**因为一旦 AI 自主做了变更（比如自动重启、自动扩容），责任归属就变得模糊了**。**目前这个产品的边界很清楚**：**它只"调查"和"建议"，不动手**。

---

## 总结

**关键结论**

- 自从我们首次在 GrafanaCON 2025 上发布 Assistant 以来，我们看到了大量热情和参与，早期用户已经获得了可衡量的收益
- 想了解 ObservabilityCON 2025 的全部新闻，请看我们 recap 所有重大发布的那篇博客！
- 产品内引导：我们加了教程和内置的提示词指南，帮你快速拿到价值、扩大采用面。通过给非可观测性团队提供自助访问能力，你还能减轻对本来就紧绷的 SRE 的依赖

**行文脉络**

- 借助最新改进，从 Assistant 获得更多
- 自主的多步骤故障调查：Assistant Investigations 登场
- Grafana Labs 在 AI 工具上的不同做法

*（本段由正文结构与核心要点自动整理。）*
