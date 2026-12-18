# 我们如何为一种新用户构建数据平台：Agent

> 原文标题：How we’re building a data platform for a new user: agents
> 原文链接：https://clickhouse.com/blog/building-a-data-platform-for-agents
> 发布日期：2026-07-30

---

## 核心要点

- AI agent 正在成为数据库的一类新用户：它自己检查可用工具、理解 schema、生成 SQL、执行、观察结果并在几秒内迭代，传统「业务方提问 → 分析师写 SQL → 出看板」的回路被彻底压缩。
- ClickHouse 的能力底座（实时摄取、快速聚合、半结构化事件、低延迟并发、超大规模下的成本）恰好对上了 AI 工作负载的形状，但 agent 的交互方式要求新的东西：可发现性、面向探索的查询模式、LLM 友好的文档、更强的服务端状态与记忆、以及围绕短生命周期、任务级权限设计的访问控制。
- Agentic Data Stack 分三层：LibreChat 作对话界面、ClickHouse + MCP 作数据层、Langfuse（本身就跑在 ClickHouse 上）作 LLM 可观测层。
- 内部自建的 DWAINE 已有 **250+** 用户、每天 **200+** 条消息，承接约 **70%** 的数据仓库问题，分析师工作量估计下降 **50%–70%**。
- 已落地的组件包括：一键 Docker 部署的 Agentic Data Stack、开源与 Cloud 远程两个 MCP server、chDB 4 的 Pandas 风格 DataStore API、Cloud SQL Console 内的 ClickHouse Assistant、ClickHouse Agent Skills，以及 Cursor / Kiro 的 IDE 集成。
- 客户侧的参照数据：OpenAI 每天摄取 PB 级日志、月环比增长超 **20%**，峰值一夜涨 **50%** 仍被吸收，部署横跨 **90** 个分片、每分片 **2** 副本；Anthropic 用 3 人团队在气隙环境里运维整套可观测栈；Character.AI 每月处理 **450 PB** 原始日志，迁到 ClickHouse 后存的数据多 **10 倍**、成本降 **50%**。

## 导读

这是一篇路线图式的阶段性总结：ClickHouse 认为数据库的「用户」正在从人变成 agent，而 agent 的工作方式——秒级试错、自己写 SQL、自己看结果——对数据平台提出了不同的要求。文章先给出三层参考架构（对话层 / 数据层 / 可观测层），再用内部 DWAINE 和公开的 AgentHouse 证明它跑得通，然后逐项列出已经发布的工具，最后用 OpenAI、Anthropic、Character.AI 等的用量数据说明「AI 负载本质上是硬核数据负载」。读完你能拿到一张相当完整的落地清单，也能看清哪些能力已经可用、哪些还在路上。

---

当下软件领域最重要的转变之一，是 [AI agent 正在成为一种新的数据库用户](https://clickhouse.com/blog/agent-facing-analytics)。传统分析工作流是围绕人构建的：业务用户提出问题，分析师写 SQL，做出一个看板，答案姗姗来迟。Agent 改变了这个回路——它们检查可用的工具，在 schema 上推理，生成 SQL，执行查询，观察结果，并在几秒内迭代。

![ai_march2026_3_69dc9fcbf2.jpg](https://clickhouse.com/uploads/ai_march2026_3_69dc9fcbf2_31969e1512.jpg)

这种新用户需要一个跟得上的数据平台：实时摄取、快速聚合、灵活处理半结构化事件、低延迟并发，以及在超大规模下依然成立的性价比。ClickHouse 已经有这个底座。这不是因为我们转向了 AI，而是因为 ClickHouse 一直擅长的事情，恰好与现代 AI 工作负载的形状惊人地吻合。

变化的是这个新用户**如何**与数据库交互。Agent 需要更好的可发现性、为探索型 AI 工作流调优的查询模式、LLM 友好的文档、更强的服务端状态与记忆模式，以及围绕短生命周期、任务级权限设计的访问控制。前面还有大量的迭代，但方向是清楚的。

## Agentic Data Stack

![Agentic Data Stack 的三层结构：对话、数据访问与可观测性各司其职，可自托管组合部署](/images/posts/clickhouse/blog-0125-building-a-data-platform-for-agents/01-layers.svg)


为这个新用户构建产品，意味着重新思考工作流。旧的模式——有人提问、分析师写 SQL、做出看板——当消费者是一个能在几秒内推理并迭代的 agent 时，实在太慢了。Agentic Data Stack 是我们对替代方案的理解。

它分三层：**LibreChat** 作为对话界面，**ClickHouse + MCP** 作为数据层，**Langfuse** 负责 LLM 可观测性。LibreChat 给团队一个与模型供应商无关、通过 MCP 连接的对话式分析界面；ClickHouse 加上 MCP 让数据库成为 agent 推理回路里可以被查询的一环；Langfuse 本身就跑在 ClickHouse 上，补上追踪、prompt 管理以及成本与延迟监控。三者合起来，构成一份可落地的 [agentic analytics](https://clickhouse.com/blog/agent-facing-analytics) 参考架构。

![Agent 一次分析调用的链路：对话层把自然语言问题交给 MCP server，MCP 负责列库表、看 schema、执行 SQL，ClickHouse 秒级返回结果供 agent 观察后继续迭代；Langfuse 在旁路记录追踪、成本与延迟。](/images/posts/clickhouse/blog-0125-building-a-data-platform-for-agents/01-flow.svg)

![AI_is_Redrawing_the_Database_Market_1409_eac7cc339d.jpg](https://clickhouse.com/uploads/AI_is_Redrawing_the_Database_Market_1409_eac7cc339d_90321404d6.jpg)

我们在这个架构上写过更详细的文章：[The Agentic Data Stack](https://clickhouse.com/blog/the-agentic-data-stack) 与 [Langfuse 收购公告](https://clickhouse.com/blog/clickhouse-acquires-langfuse-open-source-llm-observability)。

### 我们自己在用这套栈

在内部，我们基于这个架构构建了 DWAINE（Data Warehouse AI Natural Expert）。它通过 MCP 把 LibreChat 连到我们的 ClickHouse 数据仓库，并配了一份完整的业务术语表，给模型提供数据模型与业务逻辑的上下文。它现在服务 **250+** 用户、每天处理 **200+** 条消息、承接约 **70%** 的数据仓库问题，并把分析师的工作量估计降低了 **50% 到 70%**。完整构建过程写在 [我们如何让内部数据仓库 AI 优先](https://clickhouse.com/blog/ai-first-data-warehouse) 里。

我们同时把这份体验通过 [AgentHouse](https://clickhouse.com/blog/agenthouse-demo-clickhouse-llm-mcp) 公开到了 [`llm.clickhouse.com`](https://llm.clickhouse.com)：任何人都可以用自然语言查询几十个公开数据集，亲眼看到 ClickHouse 加 MCP 是怎么跑的。

## 面向 agent 与 agent 开发者的发布

除了架构层面的构想，我们已经交付了一批具体的工具，供 agent 以及用 ClickHouse 构建应用的团队使用。

### [Agentic Data Stack 快速上手](https://clickhouse.com/blog/the-agentic-data-stack)

我们把 Agentic Data Stack 发布成一条命令、可组合的 Docker 部署。它把 LibreChat、ClickHouse 和 Langfuse 打成一个团队可以在自己基础设施上运行的套件。各组件已经预接好线，LibreChat 一开始就能通过 MCP 和 ClickHouse 对话，Langfuse 一开始就能追踪交互。

这种本地优先、开放的架构很重要。团队可以把数据留在自己的 ClickHouse 部署里，自由选择模型供应商，不必为了「开始试用」而从零拼一套栈。

### [ClickHouse MCP server](https://clickhouse.com/blog/clickhouse-cloud-joins-aws-ai-agents-and-tools-mcp)

我们同时提供开源的 ClickHouse MCP server 和面向 ClickHouse Cloud 的远程 MCP server。

开源版本让 agent 可以通过标准 MCP 接口列出数据库、检查表结构、执行查询。它默认只读，设计上与 Claude Desktop、Cursor、Windsurf 以及自定义 agent 这类 MCP 兼容客户端配合使用。它还支持 chDB，可以在没有完整 ETL 流程的情况下查询本地文件和 URL。

远程 MCP server 把这套模型延伸到 ClickHouse Cloud，让团队无需自己部署和管理 MCP server 就能把分析数据暴露给 AI 工具。

### [chDB 4](https://clickhouse.com/blog/chdb.4-0-pandas-hex)

我们还用 chDB 4 把 ClickHouse 推向更嵌入式、对开发者更友好的形态。

chDB 是嵌入式的 ClickHouse 引擎，第 4 版引入了类似 Pandas 的 DataStore API。这对 AI 很重要，因为 LLM 本来就很擅长生成 Pandas 风格的代码。chDB 4 让开发者保留那层用起来顺手的接口，执行却落在 ClickHouse 引擎上，底层还带着惰性求值、谓词下推和列裁剪这类优化。

换句话说，它缩小了「语言模型自然产出什么」和「高性能分析系统想执行什么」之间的差距。

### ClickHouse Assistant

我们也把 agent 体验直接做进了产品。ClickHouse Assistant 是 ClickHouse Cloud SQL Console 里的一个副驾，面向即席的 agentic 分析。它内置了 ClickHouse Agent Skills，所以开箱即遵循 ClickHouse 的最佳实践。它支持用 `@` 语法的上下文选择器，让用户把对话限定在特定数据库、表或已保存的查询上。它也支持 `AGENTS.md` 文件，团队可以借此定义领域专属指令，assistant 会自动采用。

在幕后，我们还在构建原生 RAG API 和自定义领域 skill，两者都还在推进中，但目标一致：让 assistant 的上下文足够充分，真正能用于实际分析工作，而不只是生成 SQL。

### [ClickHouse Agent Skills](https://clickhouse.com/blog/introducing-clickhouse-agent-skills)

通用模型能写 SQL，但面对不同数据库时，常常抓不住最佳实践。它们会在 schema 设计、分区、排序键、join、物化视图和摄取模式上犯一些可预测的错误。

为了补上这个差距，我们发布了 ClickHouse Agent Skills：一个开源的最佳实践包，按优先级组织，可以安装到你的 agent 环境里。这些 skill 显著提升了 agent 用好 ClickHouse 的能力，也让我们可以在情况变化时持续更新知识。

### IDE 集成

我们还把这件事推进到了开发者本来就在工作的地方。

[ClickHouse Cursor 插件](https://github.com/ClickHouse/clickhouse-cursor-plugin)把 ClickHouse 的 agent 指引和 MCP 配置直接打包进 Cursor 工作流。[ClickHouse Kiro Power](https://github.com/ClickHouse/clickhouse-kiro-power) 在 Kiro 里做了同样的事，把 ClickHouse 工具和最佳实践指引暴露在 IDE 内。数据库交互正在成为编码 agent 回路的一部分，而不是一项独立活动。

### 让内容可被 LLM 消费

我们也开始让写下来的内容能被 agent 直接消费。clickhouse.com 上的每一篇博客和指南都提供干净的 Markdown 版本，我们还发布 `llms.txt` 文件，让 agent 与爬虫能以程序方式发现和浏览我们的内容。我们也在研究如何自动向已知的 LLM user-agent 直接返回 Markdown，这样当 agent 抓取 ClickHouse 页面时，拿到的是结构化文本而不是整份 HTML。

既然 agent 正在成为技术内容的主要消费者，内容本身就该按服务好它们的形状来做。

### 对 agent 友好的文档

我们对文档也用了同样的思路。ClickHouse 文档已经提供 `llms.txt`，Ask AI 功能背后则是一个 docs MCP server。

不久之后我们会加上：从文档页一键建立 MCP server 连接、`llms-full.txt`、当 agent 访问站点时通过内容协商返回 Markdown 而不是 HTML、在任意 URL 后追加 `.md` 查看原始 Markdown、把语义搜索作为一次工具调用暴露给 agent（让它按意图而不是关键词找信息），以及按页的上下文菜单——让用户带着预填好的页面上下文在主流 AI 聊天界面里打开对话。

### [clickhouse.build](https://clickhouse.com/blog/clickhouse-build-agentic-cli-accelerate-postgres-clickhouse-apps)

我们发布过一个实验性的 agent——clickhouse.build，一个 agentic CLI，用多个 agent 去检查一个以 Postgres 为后端的应用、找出适合做分析的候选负载、配置实时同步，并改造应用代码。

它上线的时点，正好在 Anthropic 把 Agent Skills 引入为「编码可复用 agent 工作流」的一种范式之前。它让我们学到很多关于「交付自定义 agent 的边界在哪里」的东西——也许这类迁移与评估流程，现在更适合表达成可组合的 skill。来自 clickhouse.build 的经验，正在直接影响我们接下来如何为 agent 打包 ClickHouse 指引。

## AI 跑在数据上，数据跑在 ClickHouse 上

世界上一些要求最苛刻的 AI 公司，已经在 ClickHouse 上跑核心负载。

[OpenAI 用 ClickHouse 做 PB 级可观测性](https://clickhouse.com/blog/why-openai-uses-clickhouse-for-petabyte-scale-observability)。他们的系统每天摄取 PB 级日志数据，月环比增长超过 **20%**。GPT-4o 的图像生成上线时，日志量一夜之间涨了 **50%**，ClickHouse 吸收了这次尖峰。他们的部署横跨 **90** 个分片、每个分片 **2** 个副本，即便是一些底层优化，在这个量级上也能回本。

[Anthropic 曾表示 ClickHouse 在帮助他们开发和交付 Claude 4 的过程中「起到了关键作用」](https://clickhouse.com/blog/how-anthropic-is-using-clickhouse-to-scale-observability-for-ai-era)。他们在定制的气隙（air-gapped）环境中运行 ClickHouse 以满足严格的安全要求，而仅 **3 个人**的团队就在高速增长期管理了整套可观测栈。有意思的是，Claude 自己在评估方案时就推荐了 ClickHouse。

[Character.AI 每月跨数千块 GPU 处理超过 **450 PB** 的原始日志](http://Character.AI)。迁移到 ClickHouse 之后，他们能存下 **10 倍**多的数据，同时把成本削减了 **50%**。

[Lovable](https://clickhouse.com/blog/lovable-ai-powered-observability) 以惊人的速度搭起分析管道，现在在其 AI 原生产品里使用 ClickHouse。[Poolside](https://clickhouse.com/blog/poolside-using-clickhouse-to-build-next-gen-ai-for-software-development) 用 ClickHouse 处理数十亿文档和代码产物，服务于下一代代码模型。[Sierra](https://clickhouse.com/blog/sierra-observability-analytics) 用 ClickHouse 把面向客户 AI agent 的可观测性与分析统一起来。[Memorial Sloan Kettering Cancer Center](https://clickhouse.com/blog/how-memorial-sloan-kettering-cancer-center-is-using-clickhouse-to-accelerate-cancer-research) 用 ClickHouse 在数十亿数据点上加速基因组研究。

这些公司选择 ClickHouse，不是因为它身上贴了「AI」标签，而是因为 AI 负载在本质上就是硬核的数据负载。

## 指南与延伸阅读

我们发布了详细指南，覆盖本文提到的思路与工具。

[**The Agentic Data Stack**](https://clickhouse.com/blog/the-agentic-data-stack) 讲清完整架构：为什么对话式分析需要对话层、数据层和可观测层，以及 LibreChat、ClickHouse、Langfuse 之间如何咬合。

[**Introducing AgentHouse**](https://clickhouse.com/blog/agenthouse-demo-clickhouse-llm-mcp) 是 `llm.clickhouse.com` 背后的故事——一个公开演示，任何人都可以用自然语言、借助 ClickHouse 与 MCP 查询几十个真实数据集。

[**Integrating with ClickHouse MCP**](https://clickhouse.com/blog/integrating-clickhouse-mcp) 走一遍把 ClickHouse MCP server 连到 Claude Desktop、Cursor 和自定义 agent 的过程，附带实操配置与用法示例。

[**How we made our internal data warehouse AI-first**](https://clickhouse.com/blog/ai-first-data-warehouse) 覆盖 DWAINE 的完整构建：架构决策、安全模型、哪些做成了，以及传统 BI 在哪些地方仍然胜出。

[**How to set up ClickHouse for agentic analytics**](https://clickhouse.com/blog/how-to-set-up-clickhouse-for-agentic-analytics) 是运维向的指南，讲精心治理的 mart、资源护栏、面向 agent 的角色，以及当用户是 LLM 时数据仓库设计上哪些改动真正重要。

[**AI-generated ClickHouse schemas: mistakes and advice**](https://clickhouse.com/blog/ai-generated-clickhouse-schemas-mistakes-and-advice) 记录了 LLM 在分区、排序键、压缩编解码器和引擎选择上会犯的典型错误，以及如何在它们进入生产前抓住。

## 接下来往哪走

我们的愿景是：ClickHouse 应当成为 AI agent 能像今天的人类分析师那样自然交互的数据引擎。Agentic Data Stack 是这个愿景的一个具体实现——一个开放的、可组合的架构，让对话、数据访问与可观测性协同工作。

但 AI 对数据库的影响远不止对话式分析。正如我们在 [AI 正在重画数据库市场](https://clickhouse.com/blog/ai-redrawing-database-market) 中所写，AI 正在改变每一个主要用例对负载的预期。在实时分析里，AI 驱动的应用功能正在把事务写入与分析读取之间的反馈回路拧得更紧。在数据仓库里，面向 agent 的分析把过去偶发的批量查询，变成成 burst 的高并发、低延迟请求，打破了传统平台赖以建立的假设。在可观测性里，AI 驱动的排查需要全保真数据，粒度细到预聚合和采样根本无法支撑。

三者合起来，需求是收敛的：高并发、实时查询性能、以及规模化下的全保真数据。这些正是 ClickHouse 从一开始就围绕构建的性质。

这是一个变化很快的领域。我们做的很多事情是实验、倾听市场与用户，并弄清 AI 在哪里真的加值、在哪里没有。这就是为什么 OpenAI、Anthropic、Character.AI、Lovable、Sierra 这些公司选择在 ClickHouse 上构建。不是因为我们给它贴了个 AI 标签，而是因为底座本来就是对的。

> 💡 **译注**：为什么「面向 agent」会牵动数据库的权限模型？因为 agent 的一次任务往往只持续几秒到几分钟，它会临时读几张表、跑几条查询，然后把结果丢掉。若沿用「按人建长期账号、按部门给库级权限」的老模型，你要么给 agent 一个权限过大的固定账号（爆炸半径不可控），要么每来一个任务就手工开账号（不可运维）。所以文中把「围绕短生命周期、任务级权限的访问控制」单独列出——这不是功能清单里的一条，而是 agent 作为用户这种形态倒逼出来的结构变化。同理，`llms.txt`、`.md` 后缀、内容协商这些看似琐碎的改动，本质是把「文档」从给人读的页面，变成给 agent 调用的接口。

## 总结

- 转变的实质不是「数据库加上 AI 功能」，而是用户换了：agent 会自己写 SQL、自己看结果、在秒级内重试，这压缩掉了分析师与看板这两层中间环节。
- 底座与交互要分开看：ClickHouse 的摄取、聚合、半结构化与并发能力是既有优势，真正需要新增的是可发现性、LLM 友好的文档、服务端状态/记忆和任务级权限。
- 三层参考架构值得照抄：对话层（LibreChat）+ 数据层（ClickHouse + MCP）+ 可观测层（Langfuse），每层职责清晰，且都能自托管。
- 内部数据最能说明问题：DWAINE 覆盖 250+ 用户、约 70% 的仓库问题，分析师工作量下降 50%–70%，这是「AI 优先仓库」少见的量化证据。
- 生态接口正在变成一等公民：MCP server、Agent Skills、`llms.txt`、`.md` 端点、IDE 插件，都是在把「ClickHouse 的用法」编码成 agent 可直接消费的形式。
- 需要保留的判断：文中多处产品仍在推进中（原生 RAG API、自定义领域 skill、docs 侧的 MCP 一键连接），属于路线图而非现成能力，评估时应按状态区分。
