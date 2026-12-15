# 面向 Agent 的实时分析：AI Agent 成为数据库的新用户类型

> 原文标题：Agent-Facing Analytics
> 原文链接：https://clickhouse.com/blog/agent-facing-analytics
> 发布日期：2025-02-13

---

## 核心要点

- 2025 年被作者称为「agentic 革命」元年：AI Agent 已从「函数调用」升级为能理解上下文、自主决策、并在「感知—思考—行动」循环里工作的执行者。
- 实时分析数据库之所以成为 Agent 的天然搭档，是因为四点同时成立：近实时数据、复杂聚合与模式检测、交互式查询的低延迟高并发、以及作为统一「数据汇」提供领域数据的单一视图。
- ClickHouse 官方 MCP Server 只暴露 **3 个工具**（列数据库、列表、执行 SELECT），就足以让 Claude Sonnet 3.5 在一次调查中自主跑出 **10 条 SQL**，并给出结论、图表和描述性分析。
- 把 Agent 当作新的「用户画像」之后，作者列出 6 个需要重做或新建能力的方向：面向 Agent 的 SQL、数据可发现性、LLM 友好的文档（`LLMs.txt`）、为 AI 负载扩展、服务端 AI 记忆、短生命周期令牌式的访问控制。
- 作者对「现有实时分析库准备好了吗」的回答是**肯定的**，但幻觉仍是硬伤：要靠模板化查询保证数据完整性、设置合理的默认参数（如 `temperature`）、并对 AI 输出做校验。
- 本地部署（Ollama 上的 `llama3.2 3B` + `mcp-cli`）能跑通且不限流，但小模型推理能力有限，只适合「问题里已点明表和字段」的直接提问；写作时 DeepSeek R1 尚不支持工具调用。

## 导读

这是一篇产品负责人写给数据库从业者的「概念对齐」文章，回答的问题是：当一批永不休息、源源不断生成 SQL 的 AI Agent 出现时，实时分析数据库要不要为它们改变设计。作者先补上 LLM、工具、推理模型三段背景，再把 Agent 拆解成一种新的用户画像，逐条讨论 SQL 生成质量、数据可发现性、文档形态、扩展性、会话状态和访问控制这六处需要重新思考的地方。文章后半段用 ClickHouse 官方的 MCP Server 做了一次真实演示：一个含糊的问题如何被拆成 10 条查询、并在几秒内产出带可视化的结论。读完你能判断 Agent 这类负载和人类交互式用户到底差在哪，以及在什么环节上现有系统已经够用、哪些环节还得等新能力。

---

你运营着一个分析数据库，某天突然发现有一批用户似乎从不睡觉、从不休息，生成的 SQL 查询像是永远停不下来。你可能会问：我们是不是又被 DDoS 了？答案是否定的。事实是，公司刚刚部署了一支自主 AI Agent 舰队，任务是监控并优化某些业务指标。

如果你负责一个数据库，或者在做数据库系统的设计，这句话听起来大概既让人兴奋又让人恐惧。

AI Agent 正在快速演进，获得了推理能力，同时能连接实时数据库这类第三方系统。2025 年已经被贴上「agentic 革命」元年的标签，本文探讨 AI Agent 与实时分析的交叉点：Agent 如何与数据交互、它们的使用模式是什么、以及这对实时数据库设计意味着什么。我们会把 AI Agent 当作实时数据库的「新用户画像」来看，探讨系统该如何适应它们的负载——这只是一个初步的框架。最后，我们用 ClickHouse MCP Server 演示一个真实的实时分析 agentic 工作流。

![Google Trends 中「AI agents」在 2024 年的搜索热度](https://clickhouse.com/uploads/image_8_5d12fd1281.png)

下一节介绍 AI 近期发展的定义与背景，这些内容对理解后文有用；但如果你已经熟悉 AI 概念（并且成功跟上了这波热度），我建议直接跳到[面向 AI Agent 的实时分析](#面向-ai-agent-的实时分析)一节。

## AI 概念补课

### 用五分钟讲清：AI Agent，以及 LLM 如何开启 agentic 时代

_ELI5 是「Explain Like I'm Five」（像给五岁小孩解释）的缩写，灵感来自 subreddit [r/explainlikeimfive](https://www.reddit.com/r/explainlikeimfive/)_

可以把 AI Agent 想象成进化版的数字助理：它们早已超出简单任务执行（或者说函数调用）的范畴——能理解上下文、做决策，并朝着特定目标采取有意义的行动。它们运行在「感知—思考—行动」（sense-think-act）的循环里（参见 [ReAct agents](https://www.leewayhertz.com/react-agents-vs-function-calling-agents/)），处理文本、媒体、数据等各种输入，分析当前情况，然后据此做点有用的事。最重要的是，视应用领域而定，它们理论上能以不同级别的自主性运行，需要或不需要人类监督。

真正的转折点是大型语言模型（LLM）的出现。虽然 AI Agent 的概念[早就有之](https://www.cs.ox.ac.uk/people/michael.wooldridge/pubs/ker95.pdf)，但 [GPT 系列](https://www.youtube.com/watch?v=wjZofJX0v4M)这样的 LLM 让它们「理解」与沟通的能力获得了巨大升级。就好像它们突然更懂「人类语言」了：能抓住请求，并用模型训练中习得的上下文信息来回应。

### AI Agent 的超能力：「工具」

这些 Agent 可以通过访问「工具」获得超能力。工具赋予 Agent 执行任务的能力。它们不再只是对话界面，而是真能把事情办成——无论是算数字、查资料，还是管理客户沟通。可以把它类比成「会描述怎么解决问题的人」与「真能解决问题的人」之间的差别。

例如，ChatGPT 现在默认自带搜索工具。与搜索服务商的集成让模型能在对话过程中从网上拉取最新信息。这意味着它可以核对回答、获取近期事件与数据、提供最新信息，而不只是依赖训练数据。

![ChatGPT 的搜索工具界面](https://clickhouse.com/uploads/2_agent_analytics_e99802b546.png)

工具也可以用来简化检索增强生成（RAG）管道的实现。RAG 让模型在组织回答之前先拉取相关信息，而不是只依赖训练时学到的东西。举个例子：用 AI 助理做客户支持（如 Salesforce [AgentForce](https://www.salesforce.com/agentforce/)、[ServiceNow AI Agents](https://www.servicenow.com/products/ai-agents.html)）。没有 RAG 时，它只能用通用训练知识回答问题。有了 RAG，当客户问起最新的产品特性，系统会先检索最新的文档、发布说明和历史工单，再组织回答。这样答案就扎根于 AI 模型能拿到的最新信息。

### 先想再说：推理模型

先想再说听起来挺聪明，对吧？

AI 领域另一个进展——也许是最有意思的一个——是推理模型的出现。[OpenAI o1](https://openai.com/index/learning-to-reason-with-llms/)、[Anthropic Claude](https://www.anthropic.com/news/claude-3-family)、[DeepSeek-R1](https://github.com/deepseek-ai/DeepSeek-R1) 这类系统在回应提示之前引入了一个「思考」步骤，走更讲究方法的路子。推理模型不会直接给出答案，而是使用 [Chain-of-Thought（CoT）](https://openreview.net/pdf?id=_VjQlMeSB_J)这类提示技术，从多个角度分析问题、把问题拆成步骤，并在需要时调用手边的工具收集上下文信息。

这代表着一次转向：更强的系统通过推理与实际工具的结合来处理更复杂的任务。这一方向最新的例子之一是 OpenAI 的 [deep research](https://openai.com/index/introducing-deep-research/)，一个能在网上自主完成复杂多步研究任务的 Agent。它会处理并综合来自文本、图片、PDF 等多种来源的信息，在 5 到 30 分钟内生成完整报告——同样的事传统上要人类做好几个小时。

![一张简化版的 AI 时间线](https://clickhouse.com/uploads/image_7_da5378760d.png)

> 如果你还需要多花点时间在 AI 的定义上，推荐 IBM 这个讲 AI Agent 的[视频](https://www.youtube.com/watch?v=F8NKVhkZZWI)。

## 面向 AI Agent 的实时分析

好，现在是 2025 年，我们有了 LLM 驱动的 AI Agent，它们能以不同程度的自主性执行任务，并能访问外部工具来跑查询、收集信息、执行动作。

现在设想这样一个场景：一个 agentic AI 助理可以访问包含公司 CRM 数据的实时分析数据库。当用户问起最新的（精确到分钟）销售趋势时，AI 助理会查询所连接的数据源，迭代地分析数据以找出有意义的模式与趋势——比如环比增长、季节性波动、正在崛起的产品品类——然后生成一段自然语言回答解释关键发现，通常还配上可视化。当主界面像本例这样是对话式的时候，性能就很重要，因为这些迭代式探索会触发一连串查询，可能扫描大量数据来提取洞察。

有些特性让实时数据库特别适合这类负载。比如，实时分析数据库是为近实时数据设计的，能在新数据到达时几乎立刻处理并给出洞察。这对 AI Agent 至关重要，因为它们需要最新信息来做出（或帮助做出）及时且相关的决策。

核心分析能力同样重要。实时分析数据库擅长在大型数据集上做复杂聚合与模式检测。与主要关注原始数据存储或读取的业务数据库不同，这些系统针对海量信息的分析做了优化。这让它们特别适合需要发现趋势、检测异常、提炼可执行洞察的 AI Agent。

实时分析数据库还需要为交互式查询提供快速性能，这对对话式交互和高频探索性负载必不可少。它们要在大数据量与高查询并发下保持稳定性能，从而支撑顺滑的对话与更平滑的用户体验。

最后，实时分析数据库常常充当最终的「数据汇」（data sink），把有价值的领域数据有效汇聚到一处。通过把来自不同来源、不同格式的关键数据归到同一个屋檐下，这些数据库让 AI Agent 能获得领域信息的统一视图，并与业务系统解耦。

![面向 Agent 的分析：Agent 与数据库的关系](https://clickhouse.com/uploads/Agent_Facing_Analytics_Artboard_2_7cfbc8f1df.png)

![面向 Agent 的分析：数据来源与消费方](https://clickhouse.com/uploads/Agent_Facing_Analytics_Artboard_1_0a19dfc171.png)

> 💡 **译注**：为什么「数据汇」这一条对 Agent 特别关键？人类分析师遇到数据分散时，可以自己记住「CRM 在 A 系统、订单在 B 库、埋点在 C 表」，Agent 却只能靠上下文窗口里的描述来建立这种映射。把分散的数据源收敛到同一个数据库，等于把这种映射关系交给系统本身持有，Agent 每次提问时不需要重新探测一遍数据在哪——这直接决定了它能省下多少轮工具调用。

这些特性已经让实时数据库在规模化支撑 AI 数据检索场景中扮演关键角色（例如 [OpenAI 收购 Rockset](https://openai.com/index/openai-acquires-rockset)）。它们也能让 AI Agent 在把重计算卸载出去的同时，提供快速的数据驱动回答。

这让实时分析数据库成为 AI Agent 在洞察方面的首选「上下文提供者」，但还有一个问题悬着：现有形态的实时分析数据库，准备好交付这份价值了吗？

## AI Agent 作为一种新兴用户画像

关于 AI Agent 如何使用实时分析数据库，我找到的最好思路是把它们看作一类新的用户，或者用产品经理的话说：一个用户画像（user persona）。

![一张虚构的 agentic AI 助理用户画像卡片](https://clickhouse.com/uploads/Agent_Facing_Analytics_Feb_2025_Chat_6faacd34f5.png)

从数据库的角度想一下：我们可以预期 AI Agent 的数量可能没有上限，它们并发地代表用户、或自主地运行大量查询，去调查、反复研究并提炼洞察、执行任务。

多年来，实时数据库有时间去适配人类的交互式用户——无论是直连系统，还是经由中间件应用层。经典的画像包括数据库管理员、业务分析师、数据科学家，以及在数据库之上构建应用的软件开发者。行业逐步摸清了他们的使用模式与需求，并自然地提供了接口、运算符、UI、格式、客户端和性能来满足各类用例。

现在的问题变成：*我们准备好接纳 AI Agent 的负载了吗？针对这些使用模式，哪些具体能力需要重新思考或从零设计？*

现在回答这些问题还为时过早，但已经可以指出一些方向（注意：在这个阶段，这项练习提出的问题大概会比给出的答案更多）：

#### 为 Agent 交互优化 SQL

SQL 是广泛使用的语言，得益于训练数据的可得性，大多数 LLM 都能轻松生成。现代推理模型在编写 SQL 查询上越来越强，常常靠反复试错迭代推进。但问题来了：我们能否通过提供特定能力来提升 SQL 生成的质量？更重要的是，如何确保关键指标定义的正确性，尤其是在关键查询中（比如计算财务结果）？一种做法是把自由形式的 SQL 访问与模板化的[查询 API 端点](https://clickhouse.com/blog/automatic-query-endpoints)结合，用清晰的定义更好地控制工作流。另一种选择是引入专门的 SQL 语言扩展：为 LLM 的使用而设计的新运算符与格式。

#### 改善可发现性

一个有用的 SQL 扩展例子可以是数据可发现性。AI Agent 的任务往往从用 `DESCRIBE` 和 `SHOW` 查询描述可用数据集开始，接着通常选取数据样本和描述性聚合。这些查询通常帮助人类理解数据的结构与属性。但这个过程还有改进空间：可以创建面向 LLM 的类似运算符，让它们能为数据集描述附上数据属性的注解。可以把它想成专为 Agent 设计的服务端版 [`pandas.describe()`](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.describe.html)。

#### LLM 友好的文档

实时分析数据库的文档通常是给人类用户写的。为了改善 AI Agent 与这些文档的交互，我们可以增强它对 LLM 的可访问性。一条有前景、且在[不断增长](https://directory.llmstxt.cloud/)的做法是使用 [LLMs.txt](https://llmstxt.org/) 这样的标准化格式，以机器可读的形式呈现文档。这让 AI Agent 更容易理解和使用文档，从而与数据做更有效的交互。

#### 为 AI 负载扩展实时分析

与传统交互式用户一样，AI Agent 也需要并发任务的快速响应。不同之处在于，每个 AI 提示都可能在很短时间内触发多条探索性查询与聚合查询。随着组织快速部署 AI Agent，实时分析系统可能面临特定的扩展性挑战。这个场景下的解决方案并不特别：[高效](https://benchmark.clickhouse.com/)、能支撑高吞吐与探索性负载而又不牺牲性能的实时数据库。

#### 为 AI 记忆提供服务端状态

AI 系统可以随时间保留并回忆信息，这有助于它们做出更好的决策、个性化回答，或基于过往交互提升表现。这通常被称为「AI 记忆」。

在数据库里，我们可以设想服务端能力来为 Agent 维护状态，就像交互式用户能维护带有设置与偏好的会话一样。如果查询反复提交（尤其是数据发现类查询），这还可以扩展到多级缓存，并且需要可靠的方式识别 Agent 用户及其任务范围。

#### 定制化的访问控制模型与机制

数据库使用基于角色的访问控制（RBAC）模型，按分配给用户的角色管理权限，确保数据访问安全。类似地，API 领域已经演进到支持短生命周期 API 令牌：为特定资源提供临时访问，把未授权访问的风险降到最低。API 世界里有值得借鉴的经验可以用来增强 AI Agent 的安全访问，例如使用与 Agent 任务时长匹配的短生命周期令牌。

> 「我们的愿景很大胆：到 2025 年底，帮助客户扩展其劳动力，用十亿个 Agentforce Agent 增强员工的能力。」
>
> Salesforce CEO Marc Benioff，谈 [AgentForce，Salesforce 的 agentic 产品](https://www.salesforce.com/news/stories/agentforce-launch-zone-announcement/)

请注意上面这份清单不是路线图，也不打算穷尽。它只是一次头脑风暴练习。随着使用量增长和新用例出现，行业才刚刚开始探索更好地服务 AI Agent 用户画像的种种方式。

所以回到最初的问题：现有形态的实时分析数据库准备好为 AI Agent 交付价值了吗？**答案是肯定的**（我们会在下一节演示），但与任何新兴用例一样，迭代改进的空间很大。

## 真实应用：ClickHouse MCP Server

2024 年 11 月，Anthropic [发布](https://www.anthropic.com/news/model-context-protocol)了 Model Context Protocol（MCP），一个旨在促进 AI 应用与数据源之间连接的[开放标准](https://github.com/modelcontextprotocol)。架构很简单：开发者可以通过 MCP server 暴露自己的数据，或构建连接到这些 server 的 AI 应用（MCP client）。[示例 MCP server](https://modelcontextprotocol.io/examples)包括数据库、文件系统、开发工具、web 自动化 API 和生产力工具。

我们最近发布了官方的 [ClickHouse MCP server](https://github.com/ClickHouse/mcp-clickhouse/)，可在 AI 模型与 ClickHouse 实例之间搭桥。它只暴露 3 个简单的工具，让 LLM 能列出所连 ClickHouse 实例上的数据库、列出表，以及最重要的——执行 select 查询。

{{< figure src="/images/posts/clickhouse/blog-0051-agent-facing-analytics/01-flow.svg" caption="一次 Agent 查询的完整链路：含糊的自然语言问题经 LLM 拆成多轮 SQL，由 MCP Server 的 3 个工具转发给 ClickHouse，结果再回到模型组织成结论与可视化。" >}}

> 💡 **译注**：为什么 3 个工具就够了？关键在于 `run_query` 让 Agent 能拿到「任意 SQL 的结果」，而不是被限制在一组预定义指标上。表结构探测（`list_tables`）加自由查询这两件事，等价于把数据库的「探索能力」整体交出去；MCP 的作用不是增加能力，而是把这条通道标准化——换成任何兼容 MCP 的客户端和模型，接法都一样。

有了 MCP，我们就有了一种标准化的方式，把 LLM 与它们在特定任务中所需的上下文连接起来。下面的短视频展示了它针对 ClickHouse Cloud [公共 playground](https://sql.clickhouse.com/)服务的实况演示，使用 Anthropic 的 Claude Sonnet 3.5。

演示视频：[ClickHouse MCP Server 对接 ClickHouse Cloud playground](https://www.youtube.com/watch?v=y9biAm_Fkqw)

我们的第一个问题让模型去熟悉数据集。Claude 对两个数据库 Forex 和 Stock 运行 `list_tables` 工具，然后通过 select 查询请求数据样本（注意前一个提示问的是所有可用的数据集）。

![Claude 运行 list_tables 后请求数据样本](https://clickhouse.com/uploads/7_agent_analytics_329cb2753c.png)

后来，我们问的是在互联网泡沫中受创最严重的科技股。注意这个问题是故意含糊的，没有给具体日期或字段名，但模型仍然理解了查询范围，提出了相关的方法、指标和时间范围，并完成了所请求的分析。把这项任务的耗时与分析师得出类似结果所需的时间对比一下，会很有意思。

![Claude 对数据的迭代式探索](https://clickhouse.com/uploads/8_agent_analytics_6f4227459e.png)

我们为这次调查提交的提示最终向数据库发起了总共 10 条 SQL 查询。结果是在几秒内从原始数据中提取出的一组洞察，配有可视化和描述性分析。

![最终分析结果](https://clickhouse.com/uploads/9_agent_analytics_1d451ffde6.png)

![支持结论的图表](https://clickhouse.com/uploads/10_agent_analytics_fa7a7e685d.png)

即使很令人兴奋，这种方法也有已知局限，并不是银弹。虽然让回答扎根于实时数据有帮助，但 AI Agent 并非对幻觉免疫：模型会以很高的自信生成错误信息。确保数据完整性（例如用模板化查询）、设置有意义的默认参数（例如 [`temperature`](https://www.ibm.com/think/topics/llm-temperature)）、以及实现校验 AI 输出的保护措施，是把这种风险降到最低的关键步骤。

### 在你自己的笔记本上跑起来！

理解这个用例的最好方式就是自己试。你可以在我们的[文档](https://clickhouse.com/docs/en/getting-started/playground)里找到连接 ClickHouse 公共 playground 服务的细节。用 Claude desktop 配置 ClickHouse MCP Server 的方法也在其 [README](https://github.com/ClickHouse/mcp-clickhouse/blob/main/README.md) 文件里说明了。最后，你也可以搭配一个兼容工具的替代模型，搭一套本地离线版本。我们实验过由以下组件构成的本地环境：

* 模型：[llama3.2 3B](https://ollama.com/library/llama3.2)，跑在 Ollama 上
* 客户端：[mcp-cli](https://github.com/chrishayuk/mcp-cli)

虽然本地版通过本地处理优先保证隐私（而且不限流！），但较小的模型规模加上有限的推理能力，使它不太适合探索式分析。它对那些点明所需表和字段的直接问题效果更好，也更容易走进死胡同。但仍有希望：像 DeepSeek R1 这样的开源推理模型有望释放更多这类能力（写作时 [DeepSeek R1](https://github.com/deepseek-ai/DeepSeek-R1/issues/9) 还不支持工具调用）。

![用 ClickHouse MCP server 本地部署 llama3.2](https://clickhouse.com/uploads/11_agent_analytics_5e3734a62c.png)

## 结论

AI Agent 作为实时分析数据库的活跃用户出现，标志着我们思考数据系统方式的一次有意思的转变。虽然仍处于早期阶段，但基础已经在成形——通过 Model Context Protocol 这样的进展，以及不断壮大的 AI 驱动分析工具生态。

从简单的查询执行器和「函数调用者」，到能对数据做推理、维护上下文、驱动洞察的 Agent，这段旅程对实时数据库既是机会也是挑战。随着这些 Agent 变得更自主、部署更广泛，我们很可能会看到它们与数据系统交互的新模式，进而带来新的优化和功能。

虽然我们探讨了实时分析数据库可能如何演进以更好服务该用例的一些方向，但我们对完整影响的理解还只是开始；随着组织继续大规模部署 AI Agent、新用例不断涌现，Agent 与实时数据库之间的关系大概会以我们尚未预料到的方式继续演变。

## 总结

- **Agent 与人类用户的核心差别是节奏**：一个提示可能触发十几条探索性查询，天然是「高频、并发、无间歇」的负载形态，因此交互式查询的延迟与稳定性比单条大查询的峰值性能更重要。
- **实时分析库的四项特性刚好对得上**：近实时数据、复杂聚合、低延迟高并发、统一数据汇。前三条决定 Agent 能多快得到答案，第四条决定它需要多少轮上下文探测。
- **现有系统已经可用，但只在有护栏的前提下**：官方 MCP Server 只有 3 个工具（`list_tables`、`list_databases`、`run_query`），演示中 Claude Sonnet 3.5 用 10 条 SQL 完成了一次含糊问题的调查；但幻觉需要通过模板化查询、`temperature` 等默认参数和输出校验来兜底。
- **六个待补的方向都还没有标准答案**：面向 Agent 的 SQL 扩展、`pandas.describe()` 式的数据注解、`LLMs.txt` 文档、AI 负载的扩展性、服务端会话/AI 记忆、以及按任务时长发放的短生命周期令牌——这些是作者提出的讨论题，不是路线图。
- **小模型不是替代方案**：`llama3.2 3B` 跑本地 MCP 通路可行、隐私好、不限流，但只能应付点明表和字段的直接问题，遇到需要自行规划方法的探索型问题会更快走进死胡同。
