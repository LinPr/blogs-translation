# Agentic Data Stack：把 AI agent 直接接到你的数据上

> 原文标题：The Agentic Data Stack
> 原文链接：https://clickhouse.com/blog/the-agentic-data-stack
> 发布日期：2026-02-26
> 原文作者：Dustin Healy

---

## 核心要点

- **Agentic Data Stack** 是开源的、可组合的 agentic 分析参考架构，用 Docker 在笔记本上跑起来，**一分钟内**就能开始查询自己的数据。
- 三个支柱各自独立可用：**LibreChat**（聊天前端）、**ClickHouse + clickhouse-mcp**（数据与 MCP 中间层）、**Langfuse**（LLM 可观测性）。
- 数据主权是设计原则，不是卖点：数据、对话、trace、模型选择、MCP server 全部留在你自己的基础设施里。
- 一次问答的链路是「自然语言 → LLM 决定调 `run_select_query` → ClickHouse 亚秒级返回 → LLM 组织答案（可带 artifact 图表）」，用户一行 SQL 都不用写。
- 文中给出的采用案例含具体规模：Shopify 内部近乎全员使用、**30+ 内部 MCP server**；Daimler Truck 员工自建 **3,000+ 个 agent**；Khan Academy 覆盖 **150M+** 注册学习者；ClickHouse 自用 agent DWAINE 承担约 **70%** 数仓查询、每天 **3,300 万** token。
- Langfuse 于 **2026 年 1 月**被 ClickHouse 收购，本身就跑在 ClickHouse 上，因此这套栈的「观测层」与「数据层」共用同一个引擎。

## 导读

企业里传统的取数流程是串行的：业务提问、开 ticket、分析师做看板、一周后拿到答案。这篇文章提出的替代方案是把 LLM 直接接到数据上——不是做一个聊天框套壳，而是一套开源参考架构，把前端、数据访问协议和 LLM 观测三件事拆成可替换的三层。它回答的核心问题是：为什么是这三块、为什么是现在、以及当 agent 真的成为取数入口时，你需要先解决哪些非技术问题（数据主权、可观测性、非确定性）。读完能拿到一份可以在本地跑起来的最小栈，以及一组真实组织的采用规模作为参照。

---

[**Agentic Data Stack**](https://github.com/ClickHouse/agentic-data-stack) 是一套开源的、可组合的 [agentic analytics](https://clickhouse.com/blog/agent-facing-analytics) 架构：把 AI agent 直接连到你的数据上，无论数据存在哪里。

你可以用 Docker 在笔记本上跑起这套栈，一分钟内开始查询数据：

```shell
git clone https://github.com/ClickHouse/agentic-data-stack && cd agentic-data-stack && ./scripts/prepare-demo.sh && docker compose up -d
```

[更多细节见下文的入门章节。](https://clickhouse.com/blog/the-agentic-data-stack#getting-started)

## 为什么要 Agentic Data Stack？

企业里传统的分析流程要经过多道工序和多次交接：业务用户提出问题，开一张工单，分析师做出看板，问题在一周之后才被回答。AI 让用户可以跳过这套流程，立刻得到答案。

这就是 **Agentic Data Stack** 的承诺——一套开源的、可组合的架构，把 AI agent 直接连到你的数据上。没有看板，没有工单排队，不用等。就是和你的数据对话，答案基于实时事实，并且每一次交互都可完整观测。

这套开源 Agentic Data Stack 的一个关键设计原则是**数据主权**。所有东西都是你的：

- **数据留在本地**：ClickHouse 跑在你的基础设施上，不是第三方服务
- **对话是私有的**：LibreChat 把所有内容存进你自己的 MongoDB 实例
- **trace 属于你**：Langfuse 写进你的 ClickHouse 实例，而不是外部 SaaS
- **模型自己选**：前沿模型可从众多受支持的 provider、gateway 和自定义端点获得，也可以通过 [Ollama](https://www.librechat.ai/blog/2024-03-02_ollama) 或 [vLLM](https://www.librechat.ai/docs/configuration/librechat_yaml/ai_endpoints/vllm) 这类工具使用本地托管模型
- **MCP server 也是你的**：可以连任何 MCP server，不限于 ClickHouse。LibreChat 支持通过 `librechat.yaml` 添加自定义 MCP server，也能在界面里即时添加

## Agentic Data Stack 的架构

[Agentic Data Stack](https://clickhouse.ai) 是一套开源参考架构，建立在三个支柱之上：

| 层 | 组件 | 职责 |
| :---- | :---- | :---- |
| **Chat** | [LibreChat](https://librechat.ai) | 现代的、与 provider 无关的 agentic 聊天界面 |
| **Data** | [ClickHouse](https://clickhouse.com) + [MCP](https://github.com/ClickHouse/mcp-clickhouse) | 世界上最快的分析型数据库，通过开源的 clickhouse-mcp server 暴露给 agent |
| **Observability** | [Langfuse](https://langfuse.com) | 完整的 LLM trace、评估与 prompt 管理，确保 agent 在其角色上确实有效、并且可以量化地持续改进 |

每一层都是同类最佳、完全开源、且可以独立使用的。合在一起，它们形成的东西大于部分之和：一个端到端平台，AI agent 能在几秒钟内查询数十亿行数据，按你的要求自动生成并定制交互式可视化，给出有用的、可分享的洞察，并且输出质量被持续监控——全程用户不用写一行 SQL。

![01-architecture.webp](https://clickhouse.com/uploads/01_architecture_2e43ef2a62.webp)

### LibreChat

LibreChat 是前门。它提供一个熟悉的、ChatGPT 风格的 UI，同时支持多个 LLM provider。用户可以在对话中途切换 provider 和模型，为不同数据集或用例创建专门的 agent，使用 web search 和多模态上传这类现代 agentic 工具，调整 provider 专属的模型参数（比如 verbosity 和 effort），并把对话与 artifacts 分享给团队。

但 LibreChat 不只是一个聊天窗口。它支持：

- **MCP server 连接**：agent 可以在运行时发现并使用工具
- **Artifacts**：内联生成的图表、表格与可视化
- **RAG**：由 pgvector 支撑的检索增强生成，让答案有文档依据
- **Agent 能力**：代码执行、web search、文件搜索、OCR 和链式调用

在这套栈里，LibreChat 已预配置为连接 ClickHouse MCP server，所以你打开对话的那一刻，agent 就已经能访问你的数据。

### ClickHouse MCP

[ClickHouse MCP server](https://github.com/ClickHouse/mcp-clickhouse) 是让 agentic analytics 成为可能的关键中间件。在这套部署里，它通过 HTTP 实现 Model Context Protocol，把 ClickHouse 的能力暴露成任何 LLM 都能调用的工具。

当一个 agent 需要回答数据问题时，流程是这样的：

1. **用户在 LibreChat 里提问**：*「上季度按收入排前 10 的客户是哪些？」*
2. **LLM 推理**这个问题，判断需要查询数据库
3. **LLM 调用 MCP server 的 `run_select_query` 工具**，该工具把请求翻译成一条 ClickHouse SQL
4. **ClickHouse 执行这条查询**，在数十亿行上以亚秒级速度返回
5. **结果通过 MCP 回到 LLM**，LLM 把它整理成人类可读的答案——如果这次对话启用了 Artifacts，还会附上一张渲染好的图表或表格

{{< figure src="/images/posts/clickhouse/blog-0867-the-agentic-data-stack/01-flow.svg" caption="一次取数的完整链路：自然语言从 LibreChat 进入，LLM 只负责「决定调用哪个工具 + 组织答案」，真正的 SQL 由 MCP server 生成、由 ClickHouse 执行，因此数据不出域，LLM 也不需要直连数据库。" >}}

MCP server 以轻量 HTTP 服务形式运行，用 bearer token 认证，并通过原生 HTTP 接口连接 ClickHouse。在 Docker Compose 配置里，它被接到 Langfuse 默认使用的同一个 ClickHouse 实例上，但你可以把它指向任何 ClickHouse 部署，包括 ClickHouse Cloud——通过 `librechat.yaml` 配置文件或 MCP Settings UI 都行。

### Langfuse

LibreChat 发出的每一次 LLM 调用都会在 Langfuse 里留下 trace。这给你：

- **完整的 trace 可视化**：看到任意对话里 prompt、工具调用和响应的整条链
- **成本与延迟监控**：跨 provider 和模型追踪开销
- **质量评估**：用自定义指标给输出打分、检测幻觉、运行自动化评估
- **Prompt 管理**：在把 prompt 部署到生产之前做版本管理和测试

![3.png](https://clickhouse.com/uploads/3_ced87ed6ae.png)
![4.png](https://clickhouse.com/uploads/4_8d396949a5.png)

在这套栈里 Langfuse 已预配置并自动生成项目密钥，所以一开机 trace 就能工作。打开 localhost:3000 上的 Langfuse，你会看到每一次交互实时流过。

## 为什么是现在？

### 1. LLM 已经足够会写 SQL

现代基座模型可以可靠地把自然语言翻译成复杂的分析查询。它们理解 join、窗口函数、CTE 和时间序列聚合。当配有 schema 元数据、表注释和一份强 system prompt 时，它们能达到的输出质量远高于普通的非技术业务用户。

### 2. Model Context Protocol 的普及

[Model Context Protocol](https://clickhouse.com/docs/use-cases/AI/MCP)（MCP）给了 LLM 一种与外部系统交互的标准化方式。不必为每个数据库、API 和工具单独写集成，MCP 提供一个专为 agentic 交互设计的统一接口。ClickHouse MCP server 让任何 MCP 兼容客户端——LibreChat、Claude Desktop、Cursor 或你自己的应用——通过由自然语言派生出的工具调用来查询 ClickHouse。

这是一次根本性的转变。MCP 把你的数据库从一个被动的数据存储，变成一种[**面向 agent**](https://clickhouse.com/blog/agent-facing-analytics)的资源：AI agent 可以发现它、探索它、自主地查询它。

### 3. LLM 可观测性工具的成熟

由 LLM 驱动的应用是非确定性的。同一个 prompt 可能产生不同的响应。在生产环境里，用户对 agent 或模型效果的口头反馈，远不足以支撑真正的业务决策。你需要 trace 每一条 prompt、每一次工具调用和每一个响应；你需要给输出打分、监控成本和延迟，并在用户之前发现回归。ClickHouse [收购 Langfuse](https://clickhouse.com/blog/clickhouse-acquires-langfuse-open-source-llm-observability)（2026 年 1 月）把领先的开源 LLM 可观测性平台带进了这套栈。Langfuse 本身就跑在 ClickHouse 之上，处理 AI 可观测性所需的高吞吐写入与快速分析查询。

> 💡 **译注**：为什么「非确定性」必须用 trace 而不是日志来对付？传统应用的日志是「一条请求一行」，而一次 agent 回答是一次**树状**过程：一条用户消息派生 N 次 LLM 调用，每次调用又派生工具调用，工具调用还可能嵌套。你事后要回答的问题是「这 0.4 美元的账单花在哪、这个错答案是哪一步引入的、上周改动 prompt 之后准确率掉没掉」，这些都需要把树按 token 数、延迟、父子关系聚合出来。ClickHouse 擅长的高基数、宽表、按时间窗聚合，正好是这种「trace 数据」的形状——这也是为什么 LLM 可观测性平台几乎都建在列式数据库上。

## 谁在用？

已经有一些组织在用 Agentic Data Stack 改变他们与数据打交道的方式：

**Shopify** 在内部运行 LibreChat，[近乎全员使用，有数千个自定义 agent 连到 30 多个内部 MCP server](https://clickhouse.com/blog/librechat-open-source-agentic-data-stack#shopify)。正如 CEO Tobi Lutke [公开所说](https://twitter.com/tobi/status/1932846291794510241)：*「Shopify 运行的是 LibreChat 的内部 fork，大部分改动我们都合回上游。我强烈推荐其他公司为内部 LLM 系统看看这个项目。」*

**Canva** 用 Langfuse 做可观测性、prompt 管理和评估，构建了[多 agent 的客户支持体验](https://langfuse.com/customers/canva)，让工程师和非技术团队成员都能围绕多种评估指标迭代 AI 质量。

**cBioPortal** 这个癌症基因组学研究平台在这套栈上构建了 [cBioAgent](https://chat.cbioportal.org/)，让研究者可以用自然语言提出关于癌症基因组学和治疗轨迹的全新问题。

**Khan Academy** 用 Langfuse 构建并运营 [Khanmigo](https://langfuse.com/customers/khan-academy)——面向超过 1.5 亿注册学习者的 AI 辅导老师。作为 Langfuse 最早的企业客户之一，采用范围扩展到 11 个团队的 100 多名用户，高层管理者、工程师和支持团队都依靠 trace 做决策、调试和故障调查。

**Daimler Truck** 使用内部部署的 LibreChat，自公司范围上线以来，员工已经在上面创建了[超过 3,000 个自定义 AI agent](https://www.daimlertruck.com/en/newsroom/pressrelease/daimler-truck-launches-librechat-as-company-wide-ai-platform-53368047)，任务从制造支持到专门的数据检索都有。

**Fetch** 在 ClickHouse 上构建了他们的 FAST 产品，把 agentic analytics 放在核心位置，称其为*[「数据交互的未来」](https://clickhouse.com/blog/clickhouse-acquires-librechat)*。

**SumUp** 这家服务 400 多万商户的全球金融科技公司，部署了 [AI 驱动的一线商户支持](https://langfuse.com/customers/sumup)，由 Langfuse 在其复杂的多市场、多语言 LLM 交互中提供端到端 tracing 和 prompt 管理。

**我们在 ClickHouse 内部也在用这套栈**，通过 [DWAINE（Data Warehouse AI Natural Expert）](https://clickhouse.com/blog/agenthouse-demo-clickhouse-llm-mcp)这个 agent——它现在承担 200 多名内部用户约 70% 的数仓查询，每天处理 3,300 万个 LLM token。

## 入门

体验 Agentic Data Stack 最快的方式是在本地用 Docker 跑起来：

```shell
git clone https://github.com/ClickHouse/agentic-data-stack && cd agentic-data-stack && ./scripts/prepare-demo.sh && docker compose up -d
```

就这样。打开 http://localhost:3080 是 LibreChat，http://localhost:3000 是 Langfuse，然后开始问你的数据问题。

[prepare-demo.sh](https://github.com/ClickHouse/agentic-data-stack/blob/main/scripts/prepare-demo.sh) 脚本处理了那些繁琐的部分：接收 LLM provider 的 API key、生成随机密码、JWT secret、加密密钥、MCP 认证 token，并把所有服务接起来。你可以在首次生成 `.env` 文件时通过环境变量自定义初始用户凭据，也可以在文件生成之后手动编辑：

```shell
USER_EMAIL="analyst@company.com" USER_PASSWORD="secure-password" USER_NAME="Data Team" ./scripts/prepare-demo.sh
```

或者试试 [AgentHouse](https://llm.clickhouse.com/) 上的托管演示，与跑在 ClickHouse playground 上的公开数据集对话，感受一下 Agentic Data Stack 能为你做什么。

---

## 总结

- **这套栈的价值是「可组合」而不是「开箱即用」。** Chat / Data / Observability 三层都刻意选了可独立替换的开源组件，你可以只拿 MCP server 那一块接到现有的 ClickHouse 和现有前端里，不必整套照搬。
- **MCP 是这里的真正抽象点。** 它把「查询数据库」变成 LLM 可发现的工具列表，于是换模型、换前端、换数据源都不需要重写集成；`run_select_query` 这类工具名就是 agent 与数据之间的契约。
- **数据主权的四项默认值值得照抄：** 数据本地、对话在自建 MongoDB、trace 写自建 ClickHouse、模型可换可本地。任何一项交给外部 SaaS，agent 的取数链路就多出一个你无法审计的环节。
- **上生产前必须先解决非确定性问题。** 文章把「LLM 可观测性工具成熟」列为「为什么是现在」的第三点，顺序不是随意的：没有 trace、评分和成本监控，你无法回答「这个 agent 到底变好了没有」。
- **门槛比想象中低，但演示数据与生产数据是两件事。** 一分钟跑起来的是 demo 数据集；真接上生产库之后，schema 元数据、表注释和强 system prompt 才是决定 SQL 正确率的东西——这一点原文只点到，需要自己补。
