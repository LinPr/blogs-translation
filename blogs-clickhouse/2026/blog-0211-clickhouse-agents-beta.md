# ClickHouse Agents：由 Claude 驱动的 agentic 分析，进入公开 beta

> 原文标题：ClickHouse Agents: Claude-powered agentic analytics, now in public beta
> 原文链接：https://clickhouse.com/blog/clickhouse-agents-beta
> 发布日期：2026-06-09

---

## 核心要点

- ClickHouse Agents 进入公开 beta：这是 ClickHouse Cloud 内的全托管 agentic 分析服务，由 Claude 驱动，构建在开源 AI 平台 LibreChat 之上。
- 核心是无代码 agent builder——分析师、PM、数据工程师、高管都能定义、配置并上线一个基于自己 ClickHouse 数据的 agent，无需写 SQL、无需搭环境。
- 自带能力包括：托管聊天界面、沙箱代码执行器（Bash/Python/JavaScript）、可分享 artifacts、skills、memories 与多 agent 工作流；每个 Cloud 客户默认就配好了 Claude Sonnet 与 Haiku。
- 内部验证数据：约 80% 的 ClickHouse 员工每天用 LibreChat，平台承担约 70% 的内部数仓查询、每天处理超过 4500 万 token。
- 立场是「开放栈」：数据层 ClickHouse + Managed Postgres、连接层托管 MCP server、agent 层 Assistant/Agents、可观测层 ClickStack 与 Langfuse，不把用户锁进单一生态。
- Agent 是新的用户画像：它们发起的查询量是人工分析师的 10–100 倍且呈突发，这让亚秒级延迟、高并发与成本效率成为硬指标。

## 导读

ClickHouse 把内部跑了一年多的 agentic 分析产品化了，名字叫 ClickHouse Agents，现在公开 beta。这篇公告回答三个问题：它具体是什么、为什么选 LibreChat 与 Claude、以及 ClickHouse 为什么认定实时数仓是 agent 的天然上下文提供者。读完你能判断它适合谁用、和「自己拿 Claude Code 或 Cursor 接 MCP」这条路的区别在哪，以及它对底层数据库提出了什么要求。

---

在 ClickHouse 内部把 agentic 分析跑在生产环境一年多之后，我们在旧金山 [Open House 2026](https://clickhouse.com/blog/open-house-2026-day-1) 上宣布 [ClickHouse Agents](https://clickhouse.com/docs/cloud/features/ai-ml/agents) 进入公开 beta。这是 ClickHouse Cloud 里一个完全托管的 agentic 分析服务，由 Claude 驱动。

ClickHouse Agents 是 ClickHouse Cloud 内的原生 AI 体验。有了它，你可以不写一行代码就搭出 agent，让用户把自己的 agent 建立在实时的 ClickHouse 数据上，既不需要写 SQL，也不需要做配置。这些 agent 通过一个完全托管的聊天体验投入使用，就在 Cloud 控制台里，不用部署，也不用另起一套环境来托管。

## ClickHouse Agents 是什么 {#what-clickhouse-agents-is}

ClickHouse Agents 构建在 [LibreChat](https://github.com/danny-avila/LibreChat) —— 久经验证的开源 AI 平台 —— 之上，在 ClickHouse Cloud 内全托管运行。它的核心是无代码 agent builder，让任何人（无论是分析师、PM、数据工程师还是高管）都能定义、配置并上线一个建立在自己 ClickHouse 数据之上的 agent。ClickHouse Agents 还内置了开箱即用的聊天界面、沙箱化的代码执行器、可分享的 artifacts、skills、memories 以及多 agent 工作流。Agent 能原生连接 ClickHouse，也能连任何兼容 MCP 的系统，从上下文本来所在的地方把它取过来。

<video autoplay="1" muted="1" loop="1" controls="0">
  <source src="https://clickhouse.com/uploads/Ryadh_Keynote_Web_407d0cb26c.mp4" type="video/mp4" />
</video>

包含以下内容：

* **无代码 Agent Builder**：用自定义指令、skills、上下文文件和 MCP 工具访问来定义 agent，并受你的 Cloud RBAC 治理。
* **聊天界面**：完全托管、多租户的聊天体验。用自然语言提问，生成 SQL 和可视化，构建 artifacts，并围绕你的数据做多轮对话。
* **沙箱化代码执行器**：在任意对话内安全地[执行](https://clickhouse.com/docs/cloud/features/ai-ml/agents/builder/code-interpreter) Bash、Python 和 JavaScript，直接作用于实时查询结果，不必离开聊天。
* **预配置的 Claude**：每个 Cloud 客户都会拿到预先接好的 Claude 模型（Sonnet 与 Haiku）作为默认模型。
* **Skills、memories 与 artifacts**：把可重复的工作流与上下文打包成 skills，用 memories 持久化上下文，把图表与仪表盘作为 artifacts 分享。
* **多 agent 工作流**：在端到端分析任务上编排子 agent。
* **企业级安全**：SSO、消息加密存储与受治理的数据访问，都构建在托管运行时里。

## 面向 AI 的 ClickHouse 平台 {#the-clickhouse-platform-for-ai}

ClickHouse Agents 只是我们称为「面向 AI 的 ClickHouse 平台」的一部分。

当每一家主流云数据平台都在抢着把 AI 做成原生能力时，大多数走的是同一条路：一个围墙花园，数据与 AI 捆绑销售，专有、昂贵，并锁死在单一生态的数据结构、模型、agent 和工具里。考虑到这个领域变化之快，我们认为那是错误的方向，开放与互操作才是关键。面向 AI 的 ClickHouse 平台是一个开放栈，从数据层往上分层，服务于应用、agent、用户和 API：

* **数据层**：ClickHouse，这个开源列式引擎已经被 [Shopify](https://clickhouse.com/videos/shopify-open-source-network-monitoring)、[Uber](https://www.uber.com/us/en/blog/logging/)、[Ramp](https://clickhouse.com/videos/ramp)、[Anthropic](https://clickhouse.com/blog/how-anthropic-is-using-clickhouse-to-scale-observability-for-ai-era)、[Tesla](https://clickhouse.com/blog/how-tesla-built-quadrillion-scale-observability-platform-on-clickhouse) 和 [Deutsche Bank](https://clickhouse.com/videos/big-sensitive-data-warehouse-deutsche-bank-clickhouse) 用于大规模实时分析；事务型数据则由 Managed Postgres 承接。托管摄取把数据从开放表格式、数据湖和其他来源接进来，另有一层上下文管理（也就是 skills）让 agent 扎根在你自己的定义上。
* **连接层**：托管 ClickHouse MCP server，加上各种客户端、CLI 与插件。客户保有完全的灵活性，可自行决定接入任何兼容 MCP 的应用或 agent。我们已经看到客户接入 Claude Code、Cursor、Amazon Bedrock agents 以及自研 agent。
* **Agent 层**：SQL Console 里用于快速提问的 ClickHouse Assistant，以及用于完整 agentic 工作流、带沙箱代码执行器的 ClickHouse Agents。
* **端到端的可观测与评估**：ClickHouse 还包含用于可观测性的 ClickStack，以及用于 LLM 可观测与评估的 Langfuse，这样你能看到 agent 在做什么，并让它们在生产里保持可靠。

![](https://clickhouse.com/uploads/clickhouse_agents_jun2026_image3_8315470075.png)

目标是让客户用上最好的实时分析平台所带来的 AI 能力，同时这个平台是可移植、可扩展、没有锁定风险的。客户可以开箱即用我们的托管 agent，也可以用无代码 builder 自建，或者带上你自己的框架，让 ClickHouse 做底下那层开放数据层。

这种做法不同之处在于：ClickHouse 不逼客户在「一方 AI」和「三方 AI」之间做二选一。你可以把自己的 agent、模型和工具带到 ClickHouse，通过我们的连接层运行；也可以直接用 ClickHouse Agents 这样的一方能力。两条路都站在同一个开放数据底座上，都是就着你现有的位置来接，而不是让你选边站。

![](https://clickhouse.com/uploads/clickhouse_agents_jun2026_image4_33e7a643e2.png)

*ClickHouse Cloud 内的 MCP 采用情况（上图展示随时间使用我们远程 MCP 功能的独立服务数量）*

为了说明这一点，我们与 Amazon Web Services 紧密合作，在 ClickHouse Agents 里原生集成了 AgentCore Registry。这让用户可以通过 MCP 把在 AgentCore 中托管的 agent、工具和 skills 带进来，在 ClickHouse agents 里使用。

![](https://clickhouse.com/uploads/clickhouse_agents_jun2026_image5_9d4230b8e1.png)

我们把 ClickHouse 建成一个面向 AI 的开放数据平台。ClickHouse Agents、LibreChat、MCP，以及我们与 AWS Agent Registry 这类系统的合作，都反映了同一个信念：开放、可组合、可互操作，才是让企业以 AI 所要求的速度前进的东西。没有哪一家厂商能把完整的 AI 栈整合得足够快、足够全，而试图这么做的厂商只会把用户锁进围墙花园。ClickHouse 开放、由社区驱动的基因，才是让它成为所有客户 agentic 时代基座的原因。

## 我们怎么走到这一步：把自己的经验产品化 {#how-we-got-here}

2025 年 3 月，我们把自己的数仓改造成 AI-first，并在其上构建了内部的分析 agent。整个过程记录在[我们如何把内部数仓做成 AI-first](https://clickhouse.com/blog/ai-first-data-warehouse) 里，简短版本是：它起飞得很快。今天约 80% 的 ClickHouse 员工每天使用 LibreChat，仅我们这个平台就承担了大约 70% 的内部数仓查询，每天处理超过 4500 万 token。它远远是我们内部使用最多的工具。

选聊天层是一次真正的「自建还是采购」决策，而我们的要求没有商量余地：能配合任何 LLM 供应商、有扎实的 MCP 支持、具备 SSO 与审计日志这类企业特性、能渲染 artifacts、绝不把我们锁在单一厂商上。[LibreChat](https://github.com/danny-avila/LibreChat) 满足了每一条。如果有人还不了解它：LibreChat 是一个领先的开源 AI 聊天平台，用一个可自托管的界面挡在几乎所有 LLM 供应商前面，内置企业级 SSO、RBAC、MCP 支持、agents、artifacts 和沙箱代码执行器。

让我们确信 LibreChat 是对的平台的原因，还包括已经在生产中使用它的那串公司名单。Shopify CEO Tobi Lütke [说得很直白](https://x.com/tobi/status/1932846291794510241)：

> 「Shopify 跑的是 LibreChat 的一个内部 fork，我们把绝大多数改动都合回上游。我强烈建议其他公司也为自己的内部 LLM 系统看看这个项目。它对我们非常有效。」

[Daimler Truck](https://www.daimlertruck.com/en/newsroom/stories/daimler-truck-makes-artificial-intelligence-accessible-to-all-employees-worldwide-with-librechat) 在 LibreChat 上跑着一个覆盖全公司的 AI 平台，有数千名员工和 3000 多个生产中的 agent。在医疗领域，cBioPortal 把 [cBioAgent](https://chat.cbioportal.org/) 发布在 ClickHouse、MCP 和 LibreChat 这套栈上，让癌症研究者用自然语言查询基因组数据集。负责那边生物信息学软件工程的 Ino de Bruijn 说，它「把发现放到了癌症研究者的指尖上」。2025 年 11 月[我们收购了 LibreChat](https://clickhouse.com/blog/clickhouse-acquires-librechat)，欢迎 Danny Avila 和团队加入 ClickHouse。ClickHouse Agents 继承了 LibreChat 的生产就绪度。

跑内部用例还产生了一大批真实的 agentic 分析负载——真实的问题打真实的 schema，并带有可对照的 SQL 与工具调用轨迹。这让我们能就任务本身评估几乎所有可用模型，而不是只看通用 benchmark。Claude 系列在 SQL 生成、schema 推理和工具使用上始终排在最前。它是代码领域的领先模型，而 SQL 与 schema 工作正是这一长处的自然延伸，这也是 Claude 成为 ClickHouse Agents 默认模型的原因。

![](https://clickhouse.com/uploads/clickhouse_agents_jun2026_image6_0be9866d16.png)

## 面向 agent 的实时 OLAP {#real-time-olap-for-agents}

一年多以前，我们写过[面向 agent 的分析](https://clickhouse.com/blog/agent-facing-analytics)：AI agent 是实时数据库的一类新用户画像。它们从不睡觉、从不休息，生成 SQL 的速度仿佛没有明天。当时的论点是：实时分析数据库是这类 agent 天然的上下文提供者，因为它能对新数据提供快速、并发、探索式的查询，而这正是 agent 依赖的访问模式。经过一年生产运行并与早期采用者紧密合作，我们的假设得到了验证。

![](https://clickhouse.com/uploads/clickhouse_agents_jun2026_image7_e65251f928.png)

Agent 发起的查询量是人工分析师的 10 到 100 倍，而且是突发式的；每一次重试和超时都在烧 token、加压负载。数十亿行上的亚秒级延迟、PB 级存储、数千并发查询，以及让 agent 流量随增长仍可负担的成本效率，是 ClickHouse 这类平台的关键特征。近期的引擎工作让这一切更好，包括过去一年[连接性能最高提升 6 倍](https://clickhouse.com/blog/join-me-if-you-can-clickhouse-vs-databricks-snowflake-join-performance)、[多阶段分布式查询执行](https://clickhouse.com/blog/multi-stage-distributed-query-execution-clickhouse-cloud)，以及[全文检索 GA](https://clickhouse.com/blog/full-text-search-ga-release)。

一个技术细节值得点明，因为它决定了这套东西能不能真的跑在生产里：

> 💡 **译注**：为什么 agent 特别需要「沙箱代码执行器」而不是只给 SQL？因为 LLM 擅长生成 SQL，却不擅长在一段自然语言里精确描述「把两个结果集按用户对齐再算分位」。给它一个能执行 Bash/Python 的隔离沙箱，等于把「读取查询结果 → 自己算 → 画图」这三步从 prompt 工程变成普通代码执行，既少了几轮试错 token，也让过程可审计：每一段执行都能被平台记录和回放。代价是必须保证沙箱本身不能碰真实数据的写权限。

它缩短的是「从问题到洞察」的时间。传统路径要经过多次交接：数据工程师写查询、分析师做仪表盘、业务用户解读结果，每一步都以小时或天计。用 ClickHouse Agents，一个 PM 可以问「上周流失率飙升是什么造成的？」，几秒内就拿到答案、背后的查询、一张图，以及接下来可以探索的问题。

## 下一步 {#whats-next}

除了这些令人兴奋的新发布，我们正在与客户一起推进：

* 更深的 Cloud 集成，包括聊天内更丰富的可视化，以及与 SQL Console 更紧密的耦合。
* 一个 Agent API，用于以编程方式访问在 ClickHouse Agents 里构建的 agent。
* 信任反馈闭环：让用户能借助我们与 Langfuse 的原生集成来跑评估、影响上下文，Langfuse 已于 [2026 年 1 月加入 ClickHouse](https://clickhouse.com/blog/clickhouse-acquires-langfuse-open-source-llm-observability)。

## 今天就开始 {#get-started-today}

ClickHouse Agents 以公开 beta 的形式向所有 ClickHouse Cloud 客户开放。如果你有 ClickHouse 账号，现在就可以通过 SQL console 访问 ClickHouse Agents，或者直接开始使用 [https://ai.clickhouse.cloud/](https://ai.clickhouse.cloud/)。和任何 beta 一样，你的反馈是它变好的唯一途径。可以通过表单或我们的[社区 Slack](https://clickhouse.com/slack) 找到我们。

如果你正在 ClickHouse 上构建 agentic 分析，并希望成为设计伙伴，[联系我们](https://clickhouse.com/company/contact)。

*非常感谢 AI/ML 团队、Danny Avila 和 LibreChat 社区、在主题演讲舞台上与我们同台的 Anthropic 与 AWS 的朋友们，以及每一位在 agentic 分析上与我们合作的客户。我们才刚刚开始。*

## 总结

- **产品形态**：ClickHouse Agents 是 Cloud 控制台里的全托管 agent 体验，无代码 builder + 聊天界面 + 沙箱代码执行器 + skills/memories/artifacts 是四个核心面。
- **技术选型可验证**：选 LibreChat 是因为它同时满足「任意 LLM 供应商、MCP、SSO/审计、artifacts、不锁定」这五条；选 Claude 是因为用内部真实负载评估时它在 SQL 生成与 schema 推理上持续领先，而不是靠通用 benchmark。
- **与自建路径的关系**：这是「一方能力」而非唯一入口——同一底座也接受 Claude Code、Cursor、Bedrock agents 或自研 agent 通过 MCP 接入，区别只在于是否要托管运行时与沙箱。
- **能力边界**：公开 beta，下一步才补 Agent API 与基于 Langfuse 的 eval 反馈闭环；现阶段更适合探索、提问与轻量工作流，复杂治理仍需依赖 Cloud RBAC。
- **对数据库的要求**：agent 流量是突发、10–100 倍量级且会重试，所以亚秒延迟、高并发与单位成本比「功能多」更关键——这也是整篇文章反复回到实时 OLAP 的原因。
