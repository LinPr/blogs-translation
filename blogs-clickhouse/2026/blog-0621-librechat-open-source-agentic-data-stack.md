# ClickHouse 欢迎 LibreChat：开源 Agentic Data Stack 正式亮相

> 原文标题：ClickHouse welcomes LibreChat: Introducing the open-source Agentic Data Stack
> 原文链接：https://clickhouse.com/blog/librechat-open-source-agentic-data-stack
> 发布日期：2026-07-14
> 原文作者：Ryadh Dahimene and Danny Avila

---

## 核心要点

- ClickHouse 收购了开源 AI 聊天平台 **LibreChat**——一个统一接入多种 LLM、让用户和组织完全掌控数据、agent 与对话的前端，创始人 Danny Avila 及团队、社区一并加入。
- LibreChat 成为 ClickHouse **Agent-Facing Analytics**（面向 agent 的分析）愿景的核心组件，两者合起来被称作开源 **Agentic Data Stack**。
- ClickHouse 内部自研 agent **Dwaine** 上线一个月后，单日消耗即超过 **1500 万** LLM token，到 2025 年 10 月已升至**每天 3300 万**；LibreChat 现在承担内部约 **70%** 的数仓查询、服务 200+ 用户。
- 已有落地案例：Shopify（接入 30+ 内部 MCP server）、cBioPortal（cBioAgent）、Fetch（FAST 产品）、SecurityHQ、Daimler Truck。
- 承诺不变：LibreChat 继续以 **MIT 许可 100% 开源**，社区优先的开发方式与路线图保持透明。
- 变更项：LibreChat Code Interpreter API（付费的沙箱执行服务）将按现有形态**停用**，过渡期设为 **6 个月**（目标 2026 年 5 月 1 日）。

## 导读

这是一篇收购公告，但它给出了一个比「我们又买了一家公司」更具体的命题：agent 想做分析，卡点不在模型，而在**数据到模型之间的那层工程**。ClickHouse 的论证方式很直接——先摆五个已经在做这件事的用户案例（Shopify、cBioPortal、Fetch、SecurityHQ、Daimler Truck），再把自己的内部实践摊开（Dwaine 的 token 消耗曲线、LibreChat 承担 70% 数仓查询），最后才讲投资逻辑：传统分析链路在数据库两侧各有一段以小时或天计的人工交接，agent 把这个链路压到秒级。文章也诚实交代了局限——幻觉、上下文质量、评估体系——以及并购后对现有用户的承诺与唯一的破坏性变更。读者能从中拿到「Agentic Data Stack」这套组合的具体形状，以及判断自己该不该现在入场所需的边界条件。

---

我们很高兴宣布，ClickHouse 已收购 [LibreChat](https://www.librechat.ai/)——领先的开源 AI 聊天平台，它提供统一界面来对接各种大语言模型（LLM），让用户和组织对自己的数据、agent 与对话拥有完全控制权。我们无比激动地欢迎 Danny Avila（LibreChat 创始人）以及 LibreChat 团队和社区加入 ClickHouse 大家庭。

LibreChat 成为我们[面向 agent 的分析（Agent-Facing Analytics）](https://clickhouse.com/blog/agent-facing-analytics)愿景中的核心组件，共同构成一个真正开源的 **Agentic Data Stack**。把 LibreChat 强大的用户体验与 AI agent 框架，和 ClickHouse 在规模化下的分析能力结合起来，构建分析型 agent 从未如此简单——这些 agent 可以代替用户去操作、去暴露海量数据集。

> 💡 **译注**：为什么「把 LibreChat 收进来」比「再发一个 SDK」更重要？过去一年 agent 生态的开源项目几乎都集中在开发者工具层——SDK、框架、编排层。它们解决的是「怎么造 agent」，却不解决「造好之后普通业务人员怎么用、数据怎么被安全地暴露出去」。LibreChat 提供的正是缺的那一层：多模型接入、会话与身份管理、可定制的 agent 配置界面。对 ClickHouse 来说，这意味着它不必自己去写一个聊天前端，就能把「数仓」直接变成「可对话的数据源」。

## 已经有谁在做 agentic analytics？

通常在这类公告里，用户证言会被埋在文章深处。这次我们换个做法：先把未经修饰的用户反馈摆出来，然后紧接着讲我们的论点（你也可以直接[点这里](https://clickhouse.com/blog/librechat-open-source-agentic-data-stack#reducing-time-to-insight)跳到投资逻辑部分）。

### Shopify

全球电商领导者 Shopify 已经把 AI 嵌入到运营的各个环节，让员工通过一个统一的内部平台访问先进模型。基于[开源的 LibreChat 平台](https://www.firstround.com/ai/shopify)，Shopify 构建了诸如 RFP 助手这样的工具：它从公司数据中取数、给回答的置信度打分，并随时间不断改进。

> 「LibreChat 支撑着 Shopify 内部无处不在的 AI 使用。在近乎全员采用、数千个自定义 agent 的情况下，团队用它解决真实问题、提升生产力并守住质量底线。通过接入 30 多个内部 MCP server，它让关键信息在全公司范围内实现了民主化。」
>
> —— Matt Burnett，Shopify 高级工程师

（原文此处嵌入一条 tobi lutke 的推文：Shopify 运行着 LibreChat 的内部 fork，绝大部分改动都会合并回上游，并强烈推荐其他公司也看看这个项目用于自己的内部 LLM 系统。）

### cBioPortal

[cBioPortal for Cancer Genomics](https://www.cbioportal.org/) 提供大规模癌症基因组数据集的可视化、分析与下载。cBioPortal 团队最近上线了基于对话的 [cBioAgent](https://chat.cbioportal.org/)，让用户可以用自然语言与基因组数据集交互（[交互示例](https://chat.cbioportal.org/share/s2NZmrgtC7neWPM0L3Vl2)）。

> 「借助 ClickHouse、MCP 和 LibreChat 这套组合，我们很快给 cBioPortal 用户交付了一个原型，让他们能就癌症基因组学和治疗轨迹提出全新的问题、快速拿到答案，并以现有 UI 无法实现的方式探索数据。它把发现的入口直接放到了癌症研究者的指尖。」
>
> —— Ino de Bruijn，cBioPortal 生物信息学软件工程经理

### Fetch

[Fetch](https://fetch.com/) 是一款领先的移动端奖励应用，用户扫描购物小票攒积分、再兑换礼品卡。Fetch 最近推出了 [FAST](https://fast.fetch.com/)：一个把家庭购买行为转化为商业智能、洞察和媒体投放的 AI 工具。FAST 门户跑的是定制 UX，这个用例很好地展示了面向用户的 agentic analytics 长什么样。

> 「我们把新产品 FAST by Fetch 建在 ClickHouse 上，帮助用户即时发现洞察、高效完成投放。我们认为 agentic analytics 是数据交互的未来，能让信息的使用更直观、更动态、更有影响力。凭借无与伦比的速度与可扩展性，ClickHouse 有能力支撑这一代新的 agentic 体验，我们也很高兴能一起把合作做大。」
>
> —— Sam Corzine，Fetch 机器学习总监

### SecurityHQ

SecurityHQ 是一家全球托管安全服务提供商（MSSP），通过遍布全球的安全运营中心提供 7×24 的威胁检测、响应与风险管理。

> 「我们联系了 ClickHouse，介绍我们想用 ClickHouse MCP 加 LibreChat 构建 Agentic AI 的用例，思路与 [AgentHouse](https://clickhouse.com/blog/agenthouse-demo-clickhouse-llm-mcp) 提供的类似。在理解了 AgentHouse 的实现策略之后，我们成功做出了一个可用的健壮原型。ClickHouse Cloud 与 LibreChat 之间通过 MCP server 的集成毫无瑕疵，这是我见过最好的 text-to-SQL 实现之一，甚至可能就是最好的。如今 ClickHouse 和 LibreChat 联手，会为我们构建 Agentic Analytics 的用例带来更顺畅的交互。也期待未来能有一个面向 agentic analytics 的 LibreHouse 云方案。」
>
> —— Nidharshanen Selliah，SecurityHQ 数据副工程师

### Daimler Truck

Daimler Truck 是全球最大的商用车制造商之一，已经在内部部署 LibreChat，让所有员工都能安全地访问聊天工具和数据 agent。这套系统在全公司范围内实现了 AI 的民主化，同时保护数据、满足合规要求。他们发布了一篇[详细文章](https://www.daimlertruck.com/en/newsroom/stories/daimler-truck-makes-artificial-intelligence-accessible-to-all-employees-worldwide-with-librechat)讲述自己的 LibreChat 部署。

> 「借助 LibreChat，Daimler Truck 让现代 AI 的能力为所有员工所用。这使公司能把创新与进步带进日常工作——简单、透明、安全，并且充满新的机会。」
>
> —— 来源：[https://www.daimlertruck.com/en/newsroom/stories/daimler-truck-makes-artificial-intelligence-accessible-to-all-employees-worldwide-with-librechat](https://www.daimlertruck.com/en/newsroom/stories/daimler-truck-makes-artificial-intelligence-accessible-to-all-employees-worldwide-with-librechat)

### 还有……ClickHouse 自己

最后，我们在自己的 ClickHouse 数仓之上也在用 LibreChat。我们部署了若干 agent，覆盖从产品分析到账单数据、再到支持工单分析。下面这张截图里哪个是哪个，就留给你猜了。

![image1.png](https://clickhouse.com/uploads/image1_4a06083ea0.png)

> 「在内部，我们也用 LibreChat 做数据分析，它现在承担了 200 多位用户约 70% 的数仓查询。生产力提升非常显著。最让我印象深刻的是 LibreChat 充满活力的社区，它持续贡献、持续创新。ClickHouse Cloud 极快的查询性能与 LibreChat 灵活的多 LLM 架构之间的协同，正在释放新一代数据分析 agent——实时、安全、强大、易得。」
>
> —— Dmitry Pavlov，ClickHouse 工程总监

现在，让我们深入聊聊 Agentic Data Stack 背后的动机。

## 缩短从数据到洞察的时间 {#reducing-time-to-insight}

[在 ClickHouse，我们对世界级的速度和性能近乎偏执。](https://benchmark.clickhouse.com/) 然而，传统分析工作流往往要在多个角色之间来回交接：数据工程师写查询、分析师做仪表盘、业务用户解读结果。每一步都会在数据库的左侧和右侧引入延迟，而这些延迟常以小时或天计。

有了 agentic analytics，这条时间线会塌缩到秒或分钟。产品经理可以问「上周流失率飙升的原因是什么？」，然后立刻得到的不只是答案，还有底层查询、探索过程、可视化，以及值得继续追问的下一步问题。

这与我们在 ClickHouse 自己的体验高度一致。今年早些时候，我们推出了第一个 agent **Dwaine（Data Warehouse AI Natural Expert）**：一个内部 agent，让团队用自然语言查询业务数据。从那以后，「我们现在收入多少？」「这个客户是怎么用我们产品的？」「客户遇到了哪些问题？」「我们网站的流量和转化率如何？」这类问题，几乎都能即刻得到答案。

Dwaine 改变了内部团队获取洞察的方式，消除了手写 SQL 查询和数据请求这个瓶颈。上线仅一个月后，ClickHouse 内部用户单日就在 Dwaine 上生成了超过 1500 万 LLM token。到 2025 年 10 月，这个数字已升至每天 3300 万 token。

!['The first 3 months of DWAINE - Token Counts per Day'](https://clickhouse.com/uploads/image5_2176472bfd.png)

*DWAINE 的前 3 个月——每日 token 数*

如果你想亲身感受 agentic analytics 的威力，可以试试公开的 [AgentHouse](https://clickhouse.com/blog/agenthouse-demo-clickhouse-llm-mcp) demo，它通过 Agentic Data Stack 暴露了公开可用的数据集。

!['AgentHouse in use'](https://clickhouse.com/uploads/agent_house_v3_7e163b96ca.gif)

## 开源的优势

当下 agentic 开源生态的重心在开发者工具和 SDK 上，这完全合理——开发者通常是新兴技术最早的采用者。这个领域的主要开源项目，目标都是让构建者能用 SDK、框架、编排层和集成去创造、扩展和定制 agentic 系统。这种「开发者优先」的定位，有助于在面向更广泛消费者的应用起飞之前，先把基础生态和标准立起来。

我们把 Agentic Data Stack 视为「可组合软件栈」的早期提案之一：它关注更上层的集成叙事，让用户能立刻上手并交付价值。ClickHouse 和 LibreChat 共享同一套开源软件的基因，联手会强化我们对这一愿景的承诺：

* **LibreChat 继续保持 100% 开源**，沿用现有的 MIT 许可
* **社区优先的开发方式**继续，保持同样的透明与开放
* **扩展路线图**，带来更企业就绪的分析体验

这套打法我们此前已经用过：与 [PeerDB](https://clickhouse.com/blog/clickhouse-welcomes-peerdb-adding-the-fastest-postgres-cdc-to-the-fastest-olap-database) 联手，为 ClickPipes 提供了 CDC 能力；与 [HyperDX](https://clickhouse.com/blog/clickhouse-acquires-hyperdx-the-future-of-open-source-observability) 联手，它成了我们可观测性产品 ClickStack 的 UX。

我们相信，做开源的好管家不只是维护代码，而是要主动投入并培育依赖它的社区。

## 局限

大语言模型在生产环境里用起来很棘手。虽然把回答锚定在实时数据上通常有帮助，但 AI agent 并不能免于幻觉——也就是模型以极高的自信生成错误信息的情况。

我们在 ClickHouse 内部运行 agent 的亲身经验表明，最好的补救办法是尽可能给 LLM 提供最大量、最准确的上下文。这可以通过用 SQL 的 [COMMENT](https://clickhouse.com/docs/sql-reference/statements/alter/column#comment-column) 语法给表加注释来实现，也可以通过在线索、对话中或 LLM 会话的 system prompt 里补充更多上下文。

最后，健壮的评估体系对生产环境的 agentic analytics 至关重要，因为它把定性的 agent 行为转化为可量化的洞察，让团队能度量有效性、发现回退，并持续改进系统表现。

## LibreChat 与 ClickHouse 用户的下一步

对已有的 LibreChat 部署：什么都不变。LibreChat 会完全照今天的方式继续工作，我们承诺继续投入，确保社区繁荣。

对 ClickHouse 用户：在未来几个月里，我们会发布一系列定制集成能力，让 LibreChat 成为 ClickHouse 体验的原生组成部分，同时不牺牲它通用的集成能力。你可以把它理解为 LibreChat 里做 agentic analytics 的「happy path」。具体包括：

* 让 LibreChat 体验与你自己的 ClickHouse Cloud 实例无缝集成
* 扩展对 LibreChat 中数据可视化的渲染支持
* OAuth、端到端用户身份识别、安全与治理方案
* 定制化的上下文提供（也就是语义层）

还有更多。请通过加入我们的 [Slack](https://clickhouse.com/slack) 和 [Discord](https://discord.com/invite/librechat-1086345563026489514) 社区来获取后续更新。

最后，对使用 [LibreChat Code Interpreter API](https://code.librechat.ai/pricing) 的用户（这是 LibreChat 提供的一项付费服务，提供执行代码的沙箱环境）：我们计划演进这项产品，并按现有形态停用该 API。我们理解变更需要时间落地，因此把过渡期设为接下来 6 个月（目标 2026 年 5 月 1 日）。我们会直接联系所有 code interpreter 用户，协调过渡事宜。

## 开始使用

**LibreChat 用户**：像往常一样继续使用 LibreChat；如果还没加入，欢迎加入我们的 [Discord](https://discord.com/invite/librechat-1086345563026489514) 社区，与其他构建 agent 的用户交流。

**ClickHouse 用户**：你现在就可以按照公开[文档](https://clickhouse.com/docs/use-cases/AI/MCP/librechat)和[视频](https://www.youtube.com/watch?v=fuyu-AnfRDA)中的用户指南部署 Agentic Data Stack。

**其他所有人**：用 [AgentHouse](https://llm.clickhouse.com/) 体验开源 Agentic Data Stack 的威力，并告诉我们怎样才能帮你成功！

（原文此处嵌入了一段视频：[YouTube 视频播放器](https://www.youtube.com/embed/fuyu-AnfRDA?si=yMkEk9QtT0bLpLo6)）

一如既往，ClickHouse 团队很荣幸能陪你走上 agentic analytics 之旅。无论你已经在用 LibreChat，还是对构建分析型 agent 感兴趣，都欢迎[联系我们](https://clickhouse.com/company/contact)！

---

## 总结

- **公告的核心不是「收购」，而是补齐了 stack 的最后一块**：ClickHouse 提供分析与 MCP 数据接口，LibreChat 提供多 LLM 接入、会话管理、agent 配置和企业级身份治理，两者合起来才有「开箱可用的 agentic analytics」。
- **论证靠先摆用户、后讲逻辑**：Shopify（30+ 内部 MCP server、数千自定义 agent）、cBioPortal、Fetch、SecurityHQ、Daimler Truck 五个案例先出场，说明这不是待验证的方向，而是已经在生产里跑的东西。
- **内部数据是最硬的证据**：Dwaine 单日 token 从 1500 万涨到 3300 万，LibreChat 承担约 70% 数仓查询、覆盖 200+ 用户——这些是可核对的内部指标，比用户证言更能说明使用强度。
- **真正的收益是「去掉数据库两侧的交接」**：传统链路里数据工程师、分析师、业务用户之间的交接以小时/天计，agent 把它压到秒/分钟，并且顺带产出查询过程与下一步问题。
- **局限被明确写在正文里**：幻觉无法根除，只能靠 `COMMENT` 元数据、system prompt 的上下文和评估体系来缓解；想上生产就必须先建评估，否则无法度量回退。
- **唯一的破坏性变更是 Code Interpreter API**：按现有形态停用，过渡期 6 个月（目标 2026-05-01），会直接联系用户；除此之外 LibreChat 的 MIT 许可与既有部署行为都不变。
