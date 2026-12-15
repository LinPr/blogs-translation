# 用 MCP 构建 AI Agent：12 个框架对比（2025）

> 原文标题：How to build AI agents with MCP: 12 framework comparison (2025)
> 原文链接：https://clickhouse.com/blog/how-to-build-ai-agents-mcp-12-frameworks
> 发布日期：2026-07-30
> 原文作者：Al Brown and Mark Needham

---

## 核心要点

- 支持 MCP 的主流 Agent SDK 已经至少 **12 个**：Claude Agent SDK、OpenAI Agents SDK、Microsoft Agent Framework、Google ADK、CrewAI、Upsonic、mcp-agent、Agno、DSPy、LangChain、LlamaIndex、PydanticAI。
- 各框架的定位差异明显：**Claude Agent SDK** 走「零信任」显式工具白名单，**OpenAI Agents SDK** 强在 agent 交接与委派，**CrewAI** 专注多 agent 工作流，**Agno** 只需约 **10 行**代码就能接 MCP。
- MCP 已成为 LLM 与外部系统集成的事实标准，OpenAI、Gemini、Vertex AI 均已支持；远程 MCP server 正在向 REST API 的运维形态收敛。
- ClickHouse MCP Server 提供 `run_select_query` 等工具，本篇文章用 ClickHouse SQL playground 对 12 个框架逐个给出可运行代码。
- MCP 协议层自身开销很小，通常 **10–50 ms**；真正耗时在工具执行与 LLM 推理两处。
- 是否默认暴露全部工具是各框架最大的安全分水岭：Claude Agent SDK 要求显式 `allowed_tools`，Upsonic 则默认全开。

## 导读

这是一篇横评，回答的是「手上要接 MCP，12 个 Agent SDK 到底该选哪个」这个具体问题。文章先解释 MCP 与 REST API 的关系、本地 server 到远程 server 的形态变化，再逐个给出各框架的定位、安装命令和连接 ClickHouse MCP Server 的完整代码。它的价值不在于给出唯一答案——文中明确说没有「最好的框架」——而在于把各家的抽象层次、语言支持、安全默认值摊开对比，让你按自己的场景挑。

---

> **TL;DR**
>
> 用 MCP 构建 AI Agent？现在至少已有 **12 个主流支持 MCP 的 Agent SDK**。
>
> 每个框架的长处不同：**Claude Agent SDK** 适合安全优先的生产部署，**OpenAI Agents SDK** 擅长委派模式，**CrewAI** 专注多 agent 工作流，**LangChain** 胜在生态广度，**Agno** 代码量最少，**DSPy** 擅长 prompt 优化，等等。
>
> **我们逐个考察了这些框架，并为每一个都附上了与 Model Context Protocol（MCP）Server 交互的代码。**

[Model Context Protocol](https://modelcontextprotocol.io/docs/getting-started/intro)（MCP）是一个开放协议，用以标准化应用与大型语言模型（LLM）之间的交互方式。MCP 于 2024 年末推出，如今已成为系统与应用对接 LLM 的事实标准，主流 AI 平台均提供支持，包括 [OpenAI](https://platform.openai.com/docs/guides/tools-connectors-mcp)、[Gemini](https://developers.googleblog.com/en/gemini-cli-fastmcp-simplifying-mcp-server-development/) 和[Google 的 Vertex AI](https://cloud.google.com/blog/products/ai-machine-learning/build-and-manage-multi-system-agents-with-vertex-ai)。

[GitHub](https://github.com/github/github-mcp-server)、[AWS](https://github.com/awslabs/mcp) 和 [ClickHouse](https://github.com/ClickHouse/mcp-clickhouse) 这类平台在构建 MCP server——它定义了一组工具和资源，供 LLM 交互。LLM 先列出可用的工具，再针对它想执行的动作挑选最合适的那一个。

举例来说，ClickHouse MCP server 提供了一个名为 `run_select_query` 的工具，可以对 ClickHouse 数据库执行 SQL SELECT 语句。当你使用这个工具时，MCP server 会把执行该动作所需的一切逻辑都实现掉（建立连接、身份认证等等）。

从概念上看，MCP server 与 REST API 非常相似；事实上在 MCP 发布之前，人们就是直接用 REST API 和 LLM 集成的。REST API 的效果相当不错，但 MCP 为开发者和 LLM 提供了更清晰的标准化。MCP server 并不取代 REST API，它们常常并存，为不同目的提供功能。

MCP server 最初以本地子进程的形式运行，通过 stdio 或 SSE（Server-Sent Events）通信。不过近来出现了一个转向：由平台托管远程 MCP server——就像 REST API 的部署方式那样。

在远程 MCP 模式下，用户不必自己运行 server，MCP 客户端直接连上一个已在运行的服务端点，地址通常是 `https://api.example.com/mcp` 这样的 URL。这个转变意味着 MCP server 现在必须处理以前由客户端环境负责的关切：认证、限流、多租户和授权。本质上，远程 MCP server 在运维要求上正在向 REST API 收敛，同时又保留了 MCP 那套面向 LLM 工具调用的标准化协议。

{{< figure src="/images/posts/clickhouse/blog-0541-how-to-build-ai-agents-mcp-12-frameworks/01-flow.svg" caption="一次 MCP 工具调用的分层：Agent SDK 只负责决策与拼 prompt，MCP client 用 JSON-RPC 走 stdio，MCP server 负责列工具、校验参数并真正连上 ClickHouse 执行 SQL。" >}}

> 💡 **译注**：为什么「远程 MCP server」会被说成一次形态收敛？因为本地 stdio 模式下，身份、限流、租户隔离都由**启动它的那个客户端进程**天然兜住——一个进程只服务一个用户。一旦 server 被搬到公网、多个客户端连同一个端点，这些原本不存在的运维问题就全部冒出来了，跟 REST API 上线时遇到的问题一模一样。所以选框架时一个实用的判断是：如果你的 server 最终会以远程形态部署，优先挑那些已经把鉴权与并发处理留在 server 侧的选型，而不要把安全边界寄托在客户端的白名单配置上。

## Agent SDK

Agent SDK 是开发者用来在应用中构建 agent 体验的构件，它通常提供了与 MCP server 集成所需的大量样板代码（以及更多东西）。各类 Agent SDK 提供的完整特性集差异极大：Microsoft Agent Framework 让接入 [Azure AI Foundry](https://ai.azure.com/) 变得容易，而 [Vercel AI SDK](https://ai-sdk.dev/docs/introduction) 开箱就带聊天 UI 组件。

选哪个 Agent SDK，取决于你的应用在意什么、你偏好多少抽象层、以及你打算用哪种语言。如果你是 TypeScript 开发者，正在用 React 构建带聊天界面的应用，那 Vercel AI SDK 会让你很自在；而如果你是 Java 开发者、要做无头 agent，那 [Google 的 Agent Development Kit Java SDK](https://github.com/google/adk-java) 更合适。

| 库 | 支持语言 | 最适合 |
| ----- | ----- | ----- |
| [Claude Agent SDK](https://docs.claude.com/en/api/agent-sdk/overview)（[↓](#claude-agent-sdk)） | Python<br/>TypeScript | 使用 Claude 模型的生产部署；对安全敏感、需要显式工具白名单的应用 |
| [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/)（[↓](#openai-agents-sdk)） | Python<br/>TypeScript | agent 交接与委派模式；需要流式展示工具调用的交互式 UI；轻量可组合的 agent |
| [Microsoft Agent Framework](https://azure.microsoft.com/en-us/blog/introducing-microsoft-agent-framework/)（[↓](#microsoft-agent-framework)） | Python<br/>.NET | Azure 生态集成；企业级特性；.NET 开发者 |
| [Google Agent Development Kit](https://google.github.io/adk-docs/)（[↓](#google-agent-development-kit)） | Python<br/>Java | Gemini 与 Google 生态；Java 开发者；带 Web UI/CLI/API 的生产部署 |
| [CrewAI](https://www.crewai.com/)（[↓](#crewai)） | Python | 多 agent 工作流；编排成群的自主 agent |
| [Upsonic](https://upsonic.ai/)（[↓](#upsonic)） | Python | 金融行业应用；安全与规模；抵御针对 LLM 的攻击 |
| [mcp-agent](https://github.com/lastmile-ai/mcp-agent)（[↓](#mcp-agent)） | Python | MCP 专属工作流；Anthropic 的 agent 模式（增强型 LLM、并行、路由等）；轻量级 MCP 优化开发 |
| [Agno](https://github.com/agno-agi/agno)（[↓](#agno)） | Python | 追求速度与最少样板（接 MCP 约 10 行）；启动成千上万个 agent；运行时性能优化 |
| [DSPy](https://dspy.ai/)（[↓](#dspy)） | Python | 自动 prompt 优化；把 prompt 当编程问题处理；系统性优化 agent 行为 |
| [LangChain](https://www.langchain.com/)（[↓](#langchain)） | Python<br/>JavaScript | 广大的集成生态；超出 MCP 范畴的复杂工作流；可组合性与灵活性 |
| [LlamaIndex](https://www.llamaindex.ai/)（[↓](#llama-index)） | Python<br/>TypeScript | 数据感知的 AI 应用；RAG（检索增强生成）；结合结构化与非结构化数据 |
| [PydanticAI](https://ai.pydantic.dev/)（[↓](#pydanticai)） | Python | 类型安全与数据校验；运行时类型检查；已用 Pydantic 的 Python 应用；测试工具 |

2025 年 6 月，我们演示了[如何把 ClickHouse MCP Server 接入最流行的 AI agent 库](https://clickhouse.com/blog/integrating-clickhouse-mcp)。仅仅四个月后，就出现了一大批新的 agent SDK、框架和库，而远程 MCP server 也越来越普遍。

![star-history-20251010.png](https://clickhouse.com/uploads/star_history_20251010_1ffeaad5fd.png)

*[本文讨论的各框架的 GitHub star 历史](https://www.star-history.com/#pydantic/pydantic-ai&run-llama/llama_index&langchain-ai/langchain&stanfordnlp/dspy&agno-agi/agno&Upsonic/Upsonic&lastmile-ai/mcp-agent&crewAIInc/crewAI&google/adk-python&microsoft/agent-framework&anthropics/claude-agent-sdk-python&openai/openai-agents-python)。数据来源：https://www.star-history.com*

我们将覆盖 12 个支持 MCP 的领先 Agent SDK：

1. [Claude Agent SDK](#claude-agent-sdk)
2. [OpenAI Agents SDK](#openai-agents-sdk)
3. [Microsoft Agent Framework](#microsoft-agent-framework)
4. [Google Agent Development Kit](#google-agent-development-kit)
5. [CrewAI](#crewai)
6. [Upsonic](#upsonic)
7. [mcp-agent](#mcp-agent)
8. [Agno](#agno)
9. [DSPy](#dspy)
10. [LangChain](#langchain)
11. [LlamaIndex](#llama-index)
12. [PydanticAI](#pydanticai)

## 示例 MCP server

这些库可以连上任何 MCP server，比如 [GitHub MCP](https://github.com/github/github-mcp-server)、[Google Analytics MCP](https://developers.google.com/analytics/devguides/MCP) 或 [Azure MCP](https://github.com/microsoft/mcp/tree/main/servers/Azure.Mcp.Server)。

为了让这些 agent 库真正跑起来，我们使用 [ClickHouse MCP Server](https://github.com/ClickHouse/mcp-clickhouse)。它把 ClickHouse 接到 AI 助手上，提供执行 SQL 查询、列出数据库和表、以及同时操作 ClickHouse 集群与 chDB 内嵌 OLAP 引擎的工具。

> 🎬 视频：ClickHouse MCP Server 演示，[点此观看](https://www.youtube.com/watch?v=y9biAm_Fkqw)。

ClickHouse 特别适合 AI agent 这类负载，因为它能以低延迟、高并发处理大体量数据。既然 AI agent 往往会发很多查询、而用户端整体延迟本来就已经很高，你不会希望数据库再拖慢响应。

我们将借助 [ClickHouse SQL playground](https://clickhouse.com/blog/announcing-the-new-sql-playground) 来学习如何把这些 agent 库与 ClickHouse MCP Server 配合使用。这个托管的 ClickHouse 服务包含多种数据集，从纽约出租车行程到英国房产价格都有。

```python
env = {
    "CLICKHOUSE_HOST": "sql-clickhouse.clickhouse.com",
    "CLICKHOUSE_PORT": "8443",
    "CLICKHOUSE_USER": "demo",
    "CLICKHOUSE_PASSWORD": "",
    "CLICKHOUSE_SECURE": "true",
    "CLICKHOUSE_VERIFY": "true",
    "CLICKHOUSE_CONNECT_TIMEOUT": "30",
    "CLICKHOUSE_SEND_RECEIVE_TIMEOUT": "30"
}
```

## Claude Agent SDK {#claude-agent-sdk}

Anthropic 的 [Claude Agent SDK](https://github.com/anthropics/claude-agent-sdk-python) 是一个用来构建自主 agent 的框架。它最初于 2025 年 7 月以 Claude Code SDK 之名发布，随后[在 2025 年 9 月改名](https://www.anthropic.com/engineering/building-agents-with-the-claude-agent-sdk)。

考虑到 Anthropic 正是 Model Context Protocol（MCP）的开发者，这个库对 MCP 提供一等公民支持也就不意外了。

[Anthropic 的 Claude 模型常被视为 MCP 工具调用表现最好的模型之一](https://gorilla.cs.berkeley.edu/leaderboard.html)：它们擅长判断何时该请求工具、正确地使用工具，并且更少产生幻觉。

Claude Agent SDK 提供 TypeScript 和 Python 两个版本。我们使用 Python 库，用 pip 安装：

```bash
pip install claude-agent-sdk
```

把 ClickHouse MCP server 接入 Claude Agent SDK 相当简单。来看代码：

```python
import asyncio
from claude_agent_sdk import query, ClaudeAgentOptions

options = ClaudeAgentOptions(
    allowed_tools=[
        "mcp__mcp-clickhouse__list_databases",
        "mcp__mcp-clickhouse__list_tables",
        "mcp__mcp-clickhouse__run_select_query",
        "mcp__mcp-clickhouse__run_chdb_select_query"
    ],
    mcp_servers={
        "mcp-clickhouse": {
            "command": "uv",
            "args": [
                "run",
                "--with", "mcp-clickhouse",
                "--python", "3.10",
                "mcp-clickhouse"
            ],
            "env": env
        }
    }
)


async def main():
    query = """
    Tell me something interesting about UK property sales
    """
    async for message in query(prompt=query, options=options):
        print(message)


asyncio.run(main())
```

配置是直白的，但有一处值得点出的有趣差异。大多数库默认会从 MCP server 上发现全部可用工具，而 Claude Agent SDK 要求通过 `allowed_tools` 属性显式声明它能用哪些工具。如果你遇到「为什么 Claude Agent SDK 找不到任何 MCP 工具」，很可能就是忘了设置 `allowed_tools`。

这其实是一个有用的安全特性——MCP server 可能提供大量工具，其中一些会暴露你并不想在 agent 里开放的能力。它们可能是破坏性操作，比如删掉一张数据库表或删除一个 git 仓库。Claude Agent SDK 采取「零信任」策略：除非显式允许，否则屏蔽所有工具。

> 📄 [查看完整的 Claude Agent SDK 示例](https://clickhouse.com/docs/use-cases/AI/MCP/ai-agent-libraries/claude-agent-sdk)
>
> 🧪 [试用 Claude Agent SDK notebook](https://github.com/ClickHouse/examples/blob/main/ai/mcp/claude-agent/claude-agent.ipynb)

## OpenAI Agents SDK {#openai-agents-sdk}

[OpenAI Agents SDK](https://github.com/openai/openai-agents-python) 是 OpenAI 官方的 AI agent 构建框架，于 2024 年 12 月发布。这个 SDK 体现了 OpenAI 对 agent 开发的取舍取向：吸收了他们实验性的 [Swarm 框架](https://github.com/openai/swarm) 上学到的经验，聚焦于**轻量、可组合的 agent 模式**，而不是重量级的抽象。

OpenAI Agents SDK 采取极简路线——它只提供刚好够用的结构以构建可靠的 agent，不强制你做复杂的架构决策。这一理念也延伸到它的 MCP 支持：MCP server 被当作原生工具，agent 可以直接发现并使用，无需额外的配置层。该 SDK 尤其针对 OpenAI 的模型做了优化，内置了对并行工具调用、结构化输出等模型专属特性的处理。

SDK 提供 Python 与 TypeScript 两个版本。Python 版本用 pip 安装：

```bash
pip install openai-agents
```

下面是把 ClickHouse MCP server 接进来的写法：

```python
from agents.mcp import MCPServer, MCPServerStdio
from agents import Agent, Runner, trace
import json

async with MCPServerStdio(
        name="ClickHouse SQL Playground",
        params={
            "command": "uv",
            "args": [
                'run',
                '--with', 'mcp-clickhouse',
                '--python', '3.13',
                'mcp-clickhouse'
            ],
            "env": env
        }, client_session_timeout_seconds = 60
) as server:
    agent = Agent(
        name="Assistant",
        instructions="Use the tools to query ClickHouse and answer questions based on those files.",
        mcp_servers=[server],
    )

    message = "What's the biggest GitHub project so far in 2025?"
    print(f"nnRunning: {message}")
    with trace("Biggest project workflow"):
        result = Runner.run_streamed(starting_agent=agent, input=message, max_turns=20)
        async for chunk in result.stream_events():
            simple_render_chunk(chunk)
```

我们出于篇幅省略了 `simple_render_chunk` 函数，但代码可以在我们的 [OpenAI agent 文档](https://clickhouse.com/docs/use-cases/AI/MCP/ai-agent-libraries/openai-agents) 里找到。你会注意到这个函数最终变得相当复杂，因为该库返回的是细粒度响应对象，里面包含工具调用信息、工具输出，以及模型一路上的「思考过程」。

OpenAI Agents SDK 的独特之处在于它**聚焦 agent 交接与委派模式**。它不鼓励构建试图包办一切的巨石 agent，而是鼓励创建各司其职的专门 agent，让它们彼此无缝交接任务。这与 MCP server 配合得特别好——你可以让一个 agent 专门用 ClickHouse MCP server 做数据分析，另一个负责可视化，然后通过 SDK 的交接机制协作。

该 SDK 还对**带工具调用的流式响应**提供一等公民支持，这使它非常适合构建响应式的用户界面：你既能实时展示 agent 的思考过程，也能展示正在被调用的 MCP 工具。

> 📄 [查看完整的 OpenAI Agents SDK 示例](https://clickhouse.com/docs/use-cases/AI/MCP/ai-agent-libraries/openai-agents)
>
> 🧪 [试用 OpenAI Agents SDK notebook](https://github.com/ClickHouse/examples/blob/main/ai/mcp/openai-agents/openai-agents.ipynb)

## Microsoft Agent Framework {#microsoft-agent-framework}

[Microsoft Agent Framework](https://github.com/microsoft/agent-framework) 截至 2025 年 10 月处于公开预览阶段。它把微软研究院的 AutoGen 项目与 Semantic Kernel 的企业级特性合并成一个面向开发者的框架。

Microsoft Agent Framework 同时提供 .NET 和 Python 版本。我们偏用 Python，所以用它。可以用 pip 安装，但由于截至 2025 年 10 月它还没有正式发布，需要加上 `--pre` 标志：

```bash
pip install agent-framework --pre
```

上代码：

```python
import asyncio
from agent_framework import ChatAgent, MCPStdioTool
from agent_framework.openai import OpenAIResponsesClient


async def run_with_mcp() -> None:
    clickhouse_mcp_server = MCPStdioTool(
        name="clickhouse",
        command="uv",
        args=[
            "run",
            "--with", "mcp-clickhouse",
            "--python", "3.10",
            "mcp-clickhouse"
        ],
        env=env
    )

    async with ChatAgent(
        chat_client=OpenAIResponsesClient(model_id="gpt-5-mini-2025-08-07"),
        name="AnalystAgent",
        instructions="You are a helpful assistant that can help query a ClickHouse database",
        tools=clickhouse_mcp_server,
    ) as agent:
        query = "Tell me about UK property prices over the last five years"
        print(f"User: {query}")
        async for chunk in agent.run_stream(query):
            print(chunk.text, end="", flush=True)
        print("nn")

asyncio.run(run_with_mcp())
```

虽然 Microsoft Agent Framework 显然是为了在 Azure 上构建 AI agent 而设计的，但你也可以直接在非 Azure 场景使用 OpenAI 和 Anthropic 的模型。要用 Anthropic 模型，初始化客户端时提供 `base_url="https://api.anthropic.com/v1/"` 参数即可。

Microsoft Agent Framework 默认把所有工具都设为可用，但你可以通过 [`allowed_tools`](https://github.com/microsoft/agent-framework/blob/8967269d3eba4bb84544a710e9d675fe216d220c/python/packages/core/agent_framework/_mcp.py#L727) 参数传入一个白名单。

> 📄 [查看完整的 Microsoft Agent Framework 示例](https://clickhouse.com/docs/use-cases/AI/MCP/ai-agent-libraries/microsoft-agent-framework)
>
> 🧪 [试用 Microsoft Agent Framework notebook](https://github.com/ClickHouse/examples/blob/main/ai/mcp/microsoft-agent-framework/microsoft-agent-framework.ipynb)

## Google Agent Development Kit {#google-agent-development-kit}

[Google Agent Development Kit](https://google.github.io/adk-docs/)（ADK）是一个用于开发和部署 AI agent 的框架。它虽然包含针对 Gemini 和 Google 生态的优化，但设计上是模型无关、部署无关的，并兼容其它框架。

按照其文档的说法，它「试图让 agent 开发更像传统软件开发，为开发者提供创建、部署和编排 agent 架构的工具，既覆盖简单任务也覆盖复杂工作流」。

Google Agent Development Kit 同时支持 Python 和 Java——它也是我们见过的少数几个支持 Java 的主流 SDK 之一。我们继续用 Python，通过 pip 安装：

```bash
pip install google-adk
```

接下来是代码：

```python
from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters


root_agent = LlmAgent(
  model='gemini-2.5-flash',
  name='database_agent',
  instruction='Help the user query a ClickHouse database.',
  tools=[
    MCPToolset(
      connection_params=StdioConnectionParams(
        server_params = StdioServerParameters(
          command='uv',
          args=[
              "run",
              "--with", "mcp-clickhouse",
              "--python", "3.10",
              "mcp-clickhouse"
          ],
          env=env
        ),
        timeout=60,
      ),
    )
  ],
)
```

这个稍微有点不一样：你只定义 agent，而没有一种简单方式（至少我们没找到）在代码里直接调用它。相反，你要在终端里执行不同命令来运行 agent。比如，可以用下面的命令启动一个 Web UI：

```bash
uv run --with google-adk adk web
```

走这条路，你会得到一个类似 ChatGPT 的界面，可以在里面提问并让模型作答，它会顺带展示沿途调用了哪些工具。

另一种方式是启动一个实验性的 CLI：

```bash
uv run --with google-adk adk run mcp_agent
```

这次你会看到这样的提示符：

```
[user]: Tell me about UK property prices in the early 2020s
```

你提出问题、回车，然后它就开跑了：

```
2025-10-09 16:40:15,882 - mcp-clickhouse - INFO - Listing all databases
2025-10-09 16:40:15,882 - mcp-clickhouse - INFO - Creating ClickHouse client connection to sql-clickhouse.clickhouse.com:8443 as demo (secure=True, verify=True, connect_timeout=30s, send_receive_timeout=30s)
2025-10-09 16:40:16,578 - mcp-clickhouse - INFO - Successfully connected to ClickHouse server version 25.8.1.8344
2025-10-09 16:40:16,756 - mcp-clickhouse - INFO - Found 38 databases
2025-10-09 16:40:16,765 - mcp.server.lowlevel.server - INFO - Processing request of type ListToolsRequest
2025-10-09 16:40:18,612 - mcp.server.lowlevel.server - INFO - Processing request of type CallToolRequest
2025-10-09 16:40:18,620 - mcp-clickhouse - INFO - Listing tables in database 'uk'
2025-10-09 16:40:18,621 - mcp-clickhouse - INFO - Creating ClickHouse client connection to sql-clickhouse.clickhouse.com:8443 as demo (secure=True, verify=True, connect_timeout=30s, send_receive_timeout=30s)
2025-10-09 16:40:19,298 - mcp-clickhouse - INFO - Successfully connected to ClickHouse server version 25.8.1.8344
2025-10-09 16:40:20,764 - mcp-clickhouse - INFO - Found 9 tables
2025-10-09 16:40:20,772 - mcp.server.lowlevel.server - INFO - Processing request of type ListToolsRequest
2025-10-09 16:40:26,109 - mcp.server.lowlevel.server - INFO - Processing request of type CallToolRequest
2025-10-09 16:40:26,112 - mcp-clickhouse - INFO - Executing SELECT query: SELECT toYear(date) AS year, avg(price) AS average_price FROM uk.uk_price_paid_with_projections_v2 WHERE date >= '2020-01-01' AND date <= '2022-12-31' GROUP BY year ORDER BY year
2025-10-09 16:40:26,113 - mcp-clickhouse - INFO - Creating ClickHouse client connection to sql-clickhouse.clickhouse.com:8443 as demo (secure=True, verify=True, connect_timeout=30s, send_receive_timeout=30s)
2025-10-09 16:40:26,703 - mcp-clickhouse - INFO - Successfully connected to ClickHouse server version 25.8.1.8344
2025-10-09 16:40:27,436 - mcp-clickhouse - INFO - Query returned 3 rows
2025-10-09 16:40:27,443 - mcp.server.lowlevel.server - INFO - Processing request of type ListToolsRequest
[database_agent]: The average UK property prices in the early 2020s were:

*   **2020:** £377,777.77
*   **2021:** £388,990.83
*   **2022:** £413,481.61
```

或者，你也可以通过 API 端点运行 agent，我们预计这才是首选的用法：

```python
uv run --with google-adk adk api_server
```

> 📄 [查看完整的 Google Agent Development Kit 示例](https://github.com/ClickHouse/examples/tree/main/ai/mcp/google-agent-development-kit)
>
> 🧪 [试用 Google Agent Development Kit 示例](https://github.com/ClickHouse/examples/blob/main/ai/mcp/google-agent-development-kit)

## CrewAI {#crewai}

[CrewAI](https://github.com/crewAIInc/crewAI) 是一个**特别强调构建多 agent 工作流**的 agent 框架。框架本身是开源的，其背后的公司则提供一个商业平台，用于编排和管理成群的自主 agent。

CrewAI 只有 Python 版本，用 pip 安装：

```bash
pip install "crewai-tools[mcp]"
```

下面是构建一个支持 ClickHouse MCP 的 CrewAI agent 的代码：

```python
from crewai import Agent
from crewai_tools import MCPServerAdapter
from mcp import StdioServerParameters

server_params=StdioServerParameters(
    command='uv',
    args=[
        "run",
        "--with", "mcp-clickhouse",
        "--python", "3.10",
        "mcp-clickhouse"
    ],
    env=env
)

with MCPServerAdapter(server_params, connect_timeout=60) as mcp_tools:
    print(f"Available tools: {[tool.name for tool in mcp_tools]}")

    my_agent = Agent(
        role="MCP Tool User",
        goal="Utilize tools from an MCP server.",
        backstory="I can connect to MCP servers and use their tools.",
        tools=mcp_tools,
        reasoning=True,
        verbose=True
    )
    my_agent.kickoff(messages=[
        {"role": "user", "content": "Tell me about property prices in London between 2024 and 2025"}
    ])
```

> 📄 [查看完整的 CrewAI 示例](https://clickhouse.com/docs/use-cases/AI/MCP/ai-agent-libraries/crewai)
>
> 🧪 [试用 CrewAI notebook](https://github.com/ClickHouse/examples/blob/main/ai/mcp/crewai/crewai.ipynb)

## mcp-agent {#mcp-agent}

[mcp-agent](https://github.com/lastmile-ai/mcp-agent) 是 [lastmileAI](https://lastmileai.dev/) 出品的框架，深受 [Anthropic 的《Building effective agents》](https://www.anthropic.com/engineering/building-effective-agents) 一文启发。那篇论文盘点了 Anthropic 在真实 agent 应用里观察到的、效果良好的各种模式与工作流，而 mcp-agent 提供了一个可组合的框架，让开发者能按 Anthropic 的建议来构建 agent。

mcp-agent 与 MCP 的集成方式，跟本文其它框架和 SDK 大体相似，而它并没有提供 Google ADK 那类丰富的附属功能。相反，正如名字暗示的那样，mcp-agent 是**专为 MCP 设计的**，为开发者提供一个简单、轻量、高度针对 Anthropic 建议模式优化过的库：

* [Augmented LLM](https://github.com/lastmile-ai/mcp-agent?tab=readme-ov-file#augmentedllm)
* [Parallel](https://github.com/lastmile-ai/mcp-agent?tab=readme-ov-file#parallel)
* [Router](https://github.com/lastmile-ai/mcp-agent?tab=readme-ov-file#router)
* [Intent-Classifier](https://github.com/lastmile-ai/mcp-agent?tab=readme-ov-file#intentclassifier)
* [Orchestrator-Workers](https://github.com/lastmile-ai/mcp-agent?tab=readme-ov-file#orchestrator-workers)
* [Evaluator-Optimizer](https://github.com/lastmile-ai/mcp-agent?tab=readme-ov-file#evaluator-optimizer)

mcp-agent 还支持实验性的 [OpenAI Swarm](https://github.com/lastmile-ai/mcp-agent?tab=readme-ov-file#swarm-1)，不过后者现在已被新的 [OpenAI Agents SDK](https://github.com/openai/openai-agents-python) 取代。

mcp-agent 是一个 Python 库，可用 pip 安装：

```bash
pip install mcp-agent openai
```

代码如下：

```python
from mcp_agent.app import MCPApp
from mcp_agent.agents.agent import Agent
from mcp_agent.workflows.llm.augmented_llm_openai import OpenAIAugmentedLLM
from mcp_agent.config import Settings, MCPSettings, MCPServerSettings, OpenAISettings

settings = Settings(
    execution_engine="asyncio",
    openai=OpenAISettings(
        default_model="gpt-5-mini-2025-08-07",
    ),
    mcp=MCPSettings(
        servers={
            "clickhouse": MCPServerSettings(
                command='uv',
                args=[
                    "run",
                    "--with", "mcp-clickhouse",
                    "--python", "3.10",
                    "mcp-clickhouse"
                ],
                env=env
            ),
        }
    ),
)

app = MCPApp(name="mcp_basic_agent", settings=settings)

async with app.run() as mcp_agent_app:
    logger = mcp_agent_app.logger
    data_agent = Agent(
        name="database-anayst",
        instruction="""You can answer questions with help from a ClickHouse database.""",
        server_names=["clickhouse"],
    )

    async with data_agent:
        llm = await data_agent.attach_llm(OpenAIAugmentedLLM)
        result = await llm.generate_str(
            message="Tell me about UK property prices in 2025. Use ClickHouse to work it out."
        )

        logger.info(result)
```

> 📄 [查看完整的 mcp-agent 示例](https://clickhouse.com/docs/use-cases/AI/MCP/ai-agent-libraries/mcp-agent)
>
> 🧪 [试用 mcp-agent notebook](https://github.com/ClickHouse/examples/blob/main/ai/mcp/mcp-agent/mcp-agent.ipynb)

## Upsonic {#upsonic}

[Upsonic](https://github.com/Upsonic/Upsonic) 是一个面向金融行业的 AI agent 框架。既然用在金融领域，它就特别强调自己处理规模的能力，以及抵御那些试图攻击 LLM 的常见手法的能力。

Upsonic 提供 Python 版本，用 pip 安装：

```bash
pip install "upsonic[loaders,tools]" openai
```

创建一个启用 MCP 的 agent 的代码如下，风格很眼熟：

```python
from upsonic import Agent, Task
from upsonic.models.openai import OpenAIResponsesModel

class DatabaseMCP:
    """
    MCP server for ClickHouse database operations.
    Provides tools for querying tables and databases
    """
    command="uv"
    args=[
        "run",
        "--with", "mcp-clickhouse",
        "--python", "3.10",
        "mcp-clickhouse"
    ]
    env=env


database_agent = Agent(
    name="Data Analyst",
    role="ClickHouse specialist.",
    goal="Query ClickHouse database and tables and answer questions",
    model=OpenAIResponsesModel(model_name="gpt-5-mini-2025-08-07")
)


task = Task(
    description="Tell me what happened in the UK property market in the 2020s. Use ClickHouse.",
    tools=[DatabaseMCP]
)

workflow_result = database_agent.do(task)
print("nMulti-MCP Workflow Result:")
print(workflow_result)
```

这次 MCP Server 需要被包装在一个类里，然后作为工具传入，而不是把工具逻辑直接交给 task。跟其它库相比这算不上大差别，但值得指出。

有意思的是，尽管 Upsonic 走的是「安全优先」路线，它看起来默认会**发现并启用全部 MCP 工具**——这与 Claude Agent SDK 的「零信任」策略正好相反，后者要求显式的工具白名单。

> 📄 [查看完整的 Upsonic 示例](https://clickhouse.com/docs/use-cases/AI/MCP/ai-agent-libraries/upsonic)
>
> 🧪 [试用 Upsonic notebook](https://github.com/ClickHouse/examples/blob/main/ai/mcp/upsonic/upsonic.ipynb)

## Agno {#agno}

[Agno](https://github.com/agno-agi/agno) 是一个优先考虑**速度——既包括开发速度也包括运行时性能**的框架。它追求最少的样板代码，接入 MCP 大约 **10 行**就能搞定，是我们考察过的所有库里最短的。这种对简洁的追求贯穿整个框架，其 API 很 Pythonic，避免不必要的抽象。

性能是 Agno 的关键差异点。他们专门针对「工作流会衍生出成千上万个 agent」的场景做了优化，因为他们意识到即便用户基数不大，agent 系统也可能撞上性能瓶颈。他们的 benchmark 显示 agent 实例化平均约 **3 μs**，每个 agent 的内存占用约 **6.5 KB**——当你大规模跑 agent 集群时，这些数字很关键。

Agno 只支持 Python，可通过 pip 安装：

```bash
pip install agno
```

构建一个由 ClickHouse 支撑的 agent 的代码如下：

```python
from agno.agent import Agent
from agno.tools.mcp import MCPTools
from agno.models.anthropic import Claude

async with MCPTools(command="uv run --with mcp-clickhouse --python 3.13 mcp-clickhouse", env=env, timeout_seconds=60) as mcp_tools:
   agent = Agent(
       model=Claude(id="claude-3-5-sonnet-20240620"),
       markdown=True,
       tools = [mcp_tools]
   )
await agent.aprint_response("What's the most starred project in 2025?", stream=True)
```

除了开源框架，Agno 还在打造 AgentOS——一个旨在弥合从开发到生产之间落差的开发平台。AgentOS 为用 Agno 框架构建的 agent 增加部署能力、可观测性和监控。该平台负责在生产环境运行 agent 的运维复杂度，同时保持核心框架那种简洁性。

> 📄 [查看完整的 Agno 示例](https://clickhouse.com/docs/use-cases/AI/MCP/ai-agent-libraries/agno)
>
> 🧪 [试用 Agno notebook](https://github.com/ClickHouse/examples/blob/main/ai/mcp/agno/agno.ipynb)

## DSPy {#dspy}

[DSPy](https://github.com/stanfordnlp/dspy) 在构建 AI agent 上走了一条根本不同的路。它不让你手写 prompt、手工把工具串起来，而是把 **prompt 工程当成一个可以被自动优化的编程问题**。本质上它是 AI 管线的编译器——你定义想达成什么，DSPy 去算出实现它的最佳 prompt 与配置。

DSPy 的 MCP 集成尤其有意思，因为它能自动学会如何有效地使用 MCP 工具。你不必手工雕琢解释「如何用你的 ClickHouse MCP server」的 prompt，DSPy 可以基于成功交互的样例来生成并优化这些 prompt。这让它特别适合需要接入多个 MCP server、并且希望系统自己学出最有效协同方式的场景。

DSPy 只支持 Python，用 pip 安装：

```bash
pip install dspy
```

来看代码：

```python
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import dspy

server_params = StdioServerParameters(
    command="uv",
    args=[
        'run',
        '--with', 'mcp-clickhouse',
        '--python', '3.13',
        'mcp-clickhouse'
    ],
    env=env
)

class DataAnalyst(dspy.Signature):
    """You are a data analyst. You'll be asked questions and you need to try to answer them using the tools you have access to. """

    user_request: str = dspy.InputField()
    process_result: str = dspy.OutputField(
        desc=(
            "Answer to the query"
        )
    )

from utils import print_dspy_result

async with stdio_client(server_params) as (read, write):
    async with ClientSession(read, write) as session:
        await session.initialize()
        tools = await session.list_tools()

        dspy_tools = []
        for tool in tools.tools:
            dspy_tools.append(dspy.Tool.from_mcp_tool(session, tool))

        react = dspy.ReAct(DataAnalyst, tools=dspy_tools)
        result = await react.acall(user_request="What's the most popular Amazon product category")
        print_dspy_result(result)
```

DSPy 的一个独特之处是，你必须为请求提供一个 signature 类。我们的 signature 相当简单——输入一个字符串，输出一个字符串。为了简洁我们省略了 [`print_dspy_result`](https://github.com/ClickHouse/examples/blob/main/ai/mcp/dspy/utils.py) 函数，但如果你去看看 [GitHub 上的代码](https://github.com/ClickHouse/examples/blob/main/ai/mcp/dspy/utils.py)，会发现 DSPy 返回的是一个非常细粒度的响应。

DSPy 的关键优势是它能**系统性地优化 agent 行为**。如果你发现自己为了从 MCP 工具拿到更好的结果而在不停微调 prompt，DSPy 可以把这个过程自动化。当它与评测数据集结合时尤其强大——你可以定义什么样的输出算「好」，然后让 DSPy 优化整条管线去最大化这个指标。

> 📄 [查看完整的 DSPy 示例](https://clickhouse.com/docs/guides/use-cases/ai-ml/MCP/ai-agent-libraries/dspy)
>
> 🧪 [试用 DSPy notebook](https://github.com/ClickHouse/examples/blob/main/ai/mcp/dspy/dspy.ipynb)

## LangChain {#langchain}

[LangChain](https://github.com/langchain-ai/langchain) 是 AI agent 生态里资历最深的框架之一，比 MCP 早出现了好几年。它以**广大的集成生态**著称——只要你能想到某个工具、数据库或 LLM，LangChain 大概率已经有对应的集成。它在 2025 年初加上了 MCP 支持，如今把庞大的生态与标准化的 MCP 协议连接了起来。

LangChain 的 MCP 实现独特之处在于，它把 MCP server 当成自家庞大工具箱里的又一种工具。这意味着你可以把 MCP server 与 LangChain 那几百个其它集成自由组合——用 MCP server 查 ClickHouse，再把结果喂给 LangChain 的文档加载器、向量库或任何其它组件。

LangChain 同时支持 Python 和 JavaScript/TypeScript：

```bash
pip install langchain langchain-mcp
```

代码如下：

```python
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

server_params = StdioServerParameters(
    command="uv",
    args=[
        "run",
        "--with", "mcp-clickhouse",
        "--python", "3.13",
        "mcp-clickhouse"
    ],
    env=env
)

async with stdio_client(server_params) as (read, write):
    async with ClientSession(read, write) as session:
        await session.initialize()
        tools = await load_mcp_tools(session)
        agent = create_react_agent("anthropic:claude-sonnet-4-0", tools)

        handler = UltraCleanStreamHandler()
        async for chunk in agent.astream_events(
            {"messages": [{"role": "user", "content": "Who's committed the most code to ClickHouse?"}]},
            version="v1"
        ):
            handler.handle_chunk(chunk)

        print("n")
```

为了简洁我们省略了 `UltraCleanStreamHandler`。之所以需要这个自定义的流处理器，是因为 LangChain 同样会返回细粒度输出，描述工具调用、工具输出，以及 agent 的思考旁白。

LangChain 的强项在于**可组合性与灵活性**。较新的框架可能在 MCP 这方面提供更干净的 API，但当你需要构建超出 MCP 工具范畴的复杂工作流时，LangChain 就显出优势了。它详尽的文档和庞大的社区也意味着，几乎任何集成难题你都能找到示例和解法。

> 📄 [查看完整的 LangChain 示例](https://clickhouse.com/docs/use-cases/AI/MCP/ai-agent-libraries/langchain)
>
> 🧪 [试用 LangChain notebook](https://github.com/ClickHouse/examples/blob/main/ai/mcp/langchain/langchain.ipynb)

## LlamaIndex {#llama-index}

[LlamaIndex](https://github.com/run-llama/llama_index/)（原名 GPT Index）专精于**数据感知的 AI 应用**，尤其是涉及检索增强生成（RAG）的那类。其它框架聚焦通用 agent 能力，而 LlamaIndex 针对的是 agent 需要处理大量结构化与非结构化数据的场景。

LlamaIndex 的 MCP 集成被设计成能与它的数据索引和检索能力无缝协作。这让它与 ClickHouse 这类分析型数据库结合时尤其强大——你可以用 MCP 工具查结构化数据，再把结果与 LlamaIndex 的文档检索、综合能力结合起来，给出全面的回答。

Python 和 TypeScript 都有：

```bash
pip install llama-index llama-index-mcp
```

代码：

```python
from llama_index.tools.mcp import BasicMCPClient, McpToolSpec

mcp_client = BasicMCPClient(
    "uv",
    args=[
        "run",
        "--with", "mcp-clickhouse",
        "--python", "3.13",
        "mcp-clickhouse"
    ],
    env=env
)

mcp_tool_spec = McpToolSpec(
    client=mcp_client,
)

tools = await mcp_tool_spec.to_tool_list_async()

from llama_index.core.agent import AgentRunner, FunctionCallingAgentWorker

agent_worker = FunctionCallingAgentWorker.from_tools(
    tools=tools,
    llm=llm, verbose=True, max_function_calls=10
)
agent = AgentRunner(agent_worker)

from llama_index.llms.anthropic import Anthropic
llm = Anthropic(model="claude-sonnet-4-0")

response = agent.query("What's the most popular repository?")
```

这个框架的**查询引擎抽象**是它与众不同的地方。你不必再逐个思考工具调用，LlamaIndex 让你定义复杂的查询模式，由它自动编排多个 MCP server、检索相关文档、综合出回答。这对需要结合多源数据回答复杂分析问题的 agent 特别有用。

> 📄 [查看完整的 LlamaIndex 示例](https://clickhouse.com/docs/use-cases/AI/MCP/ai-agent-libraries/llamaindex)
>
> 🧪 [试用 LlamaIndex notebook](https://github.com/ClickHouse/examples/blob/main/ai/mcp/llamaindex/llamaindex.ipynb)

## PydanticAI {#pydanticai}

[PydanticAI](https://github.com/pydantic/pydantic-ai) 由广受欢迎的 Pydantic 校验库背后的团队于 2024 年 12 月推出。它把 Pydantic 那套**类型安全与数据校验**的哲学带进了 AI agent 的世界。如果你曾为 agent 返回格式不一致的数据、或在调用工具时出现类型错误而头疼，PydanticAI 正是为解决这些问题而来。

PydanticAI 的 MCP 集成利用 Pydantic 强大的校验系统，确保来自 MCP server 的输入输出都符合预期的 schema。这意味着所有 MCP 工具调用都有运行时类型检查、响应会自动校验、出问题时错误信息清晰。当你构建的 agent 需要与那些已经在用 Pydantic 做数据校验的现有 Python 应用集成时，这一点尤其有价值。

只支持 Python，用 pip 安装：

```bash
pip install pydantic-ai
```

来看代码：

```python
from pydantic_ai import Agent
from pydantic_ai.mcp import MCPServerStdio

server = MCPServerStdio(
    'uv',
    args=[
        'run',
        '--with', 'mcp-clickhouse',
        '--python', '3.13',
        'mcp-clickhouse'
    ],
    env=env
)
agent = Agent('anthropic:claude-sonnet-4-0', mcp_servers=[server])

async with agent.run_mcp_servers():
    result = await agent.run("Who's done the most PRs for ClickHouse?")
    print(result.output)
```

PydanticAI 的吸引力在于它**聚焦正确性与开发者体验**。它把 agent 的响应当作可校验、可标注类型的结构化数据来处理，从而把静态类型的诸多好处带进 LLM 这个天然动态的世界。该框架还包含出色的测试工具，让你更容易为使用 MCP server 的 agent 写单元测试——这件事传统上一直很难做。

> 📄 [查看完整的 PydanticAI 示例](https://clickhouse.com/docs/guides/use-cases/ai-ml/MCP/ai-agent-libraries/pydantic-ai)
>
> 🧪 [试用 PydanticAI notebook](https://github.com/ClickHouse/examples/blob/main/ai/mcp/pydanticai/pydantic.ipynb)

## 常见问题 {#faq}

### 用 MCP 最好的 AI agent 框架是哪个？

没有单一的「最好」框架——取决于你的用例。用 Claude 模型做生产部署，Claude Agent SDK 提供最紧密的集成。如果你已经在 Azure 生态里，Microsoft Agent Framework 是显而易见的选择。

复杂多 agent 工作流选 CrewAI 最合适。生态广度上 LangChain 胜出，而如果你需要类型安全与校验，PydanticAI 最好。如果你想写最少的代码，别忘了看看 Agno。

### 一个 agent 能同时用多个 MCP server 吗？

可以，大多数框架都支持同时连接多个 MCP server。你的 agent 可以在同一个工作流里，用 ClickHouse MCP server 做数据分析、用 GitHub MCP server 做代码操作、用 Slack MCP server 发通知。agent 会根据它需要的工具自动选择合适的 server。

### MCP 比 OpenAI function calling 更好吗？

它们互补，而非竞争。OpenAI function calling 是模型专属的，而 MCP 是模型无关的。MCP 在不同 LLM 供应商之间提供标准化，并且包含资源管理、进度上报等超出简单函数调用的能力。许多框架在底层其实就是用 function calling 来实现 MCP。

### MCP 会增加多少延迟？

MCP 本身开销极小——协议层通常只有 **10–50 ms**。真正的延迟来自工具执行。对一次 ClickHouse 查询来说，你要算上数据库查询时间加 MCP 开销。实践中，相比直接调用 API 大约多出 **50–200 ms**，但相对 LLM 推理时间（2–5 秒）通常可以忽略。

### MCP server 能配本地 LLM 用吗？

可以，MCP 是模型无关的。通过 LangChain 或 LlamaIndex 这类框架，你可以让本地模型使用 MCP server。工具调用的质量取决于模型能力——Llama 3.3 70B 或 Qwen 2.5 72B 这类模型能较好地处理 MCP 工具，而更小的模型在复杂工具选择上可能吃力。

### 不用 agent 框架能直接用 MCP server 吗？

技术上可以，但不推荐。你得自己实现 MCP 客户端协议、处理工具发现、管理消息传递、还要处理错误。本文里的框架替你把这些复杂度都处理掉了。即便像 OpenAI Agents SDK 这样的轻量方案，也比自己造轮子省事。

### 怎么调试 MCP 连接问题？

先从看 MCP server 日志入手——大多 server 都提供详细日志。常见问题包括认证失败（检查环境变量）、网络连通性（确认主机可达）、超时错误（调大连接超时）。在本地运行 MCP server 时加上 `--verbose` 标志可以看到详细调试输出。

### 本地 MCP server 和远程 MCP server 有什么区别？

本地 MCP server 作为子进程运行在你的机器上，走 stdio 通信——它们由你的 agent 启动和停止。远程 MCP server 作为独立服务运行，通过 HTTP/WebSocket 访问，支持多个并发客户端。本地 server 搭建更简单但不具备扩展性。远程 server 需要更多基础设施，但能承载生产负载。

### MCP server 能改数据还是只能读？

MCP server 可以提供它想提供的任何工具，包括破坏性操作。ClickHouse MCP server 刻意只提供 `run_select_query`，以防误改数据，但其它 server 可能提供写操作。始终要审阅 MCP server 暴露了哪些工具，尤其是在生产环境。Claude Agent SDK 那种白名单做法在这里是好实践。

### MCP server 的认证怎么处理？

认证通过启动时传给 MCP server 的环境变量来处理。每个 server 定义自己的认证要求——ClickHouse 用标准数据库凭据，GitHub 用个人访问令牌，等等。安全地存储凭据（用环境变量，不要硬编码），并确保它们只有最小必要权限。

### MCP 工具调用失败会怎样？

错误处理因框架而异。大多数会把错误返回给 LLM，由它决定是重试、换一种方式，还是上报失败。Agno 这类框架还包含自动重试逻辑。在生产部署中，你应该实现超时处理，并考虑引入熔断器。

### 我能自己写 MCP server 吗？

可以，MCP 是开放协议。[你可以用 Python](https://modelcontextprotocol.io/docs/develop/build-server)、TypeScript，或任何能处理 stdio 或 HTTP 上 JSON-RPC 的语言来构建 MCP server。[MCP SDK](https://github.com/modelcontextprotocol/python-sdk) 提供了模板和工具。自定义 server 适合用来暴露内部 API 或构建领域专用工具。

### MCP server 如何处理并发请求？

这取决于 server 的实现。基于 stdio 的本地 server 通常一次处理一个请求。远程 MCP server 可以处理并发请求，但可能有速率限制。ClickHouse MCP server 为每个请求创建独立的数据库连接，因此并发查询数可以一直顶到数据库的连接上限。

### 哪些 LLM 与 MCP 工具配合最好？

Claude 3.5 Sonnet 和 Opus 在工具调用 benchmark 上长期居前。GPT-4 和 GPT-4 Turbo 表现也不错，但更容易在工具参数上产生幻觉。在我们的实践中，GPT-5 系列模型与 MCP server 的交互更有效。

Gemini 2.0 Flash 又快又能干，但我们发现 2.5 系列模型与 MCP 配合更好。Llama 3.3 70B、Qwen 2.5 72B 这类开源模型也能处理 MCP 工具，但需要更明确的指令。

### 用 MCP 要付费吗？

MCP 本身免费且开源。你需要为 LLM API 调用以及 MCP server 所连的资源（数据库、API 等）付费。agent 框架大多开源，不过一些提供了用于部署和监控的付费云平台。

### 怎么把 MCP agent 部署到生产？

简单部署可以把 agent 和 MCP server 一起容器化。要上规模，就把远程 MCP server 作为独立服务跑在负载均衡后面，并把 agent 作为无状态 worker 部署。可以考虑用 Modal、Railway 这类平台，或 CrewAI、LangChain 提供的商业方案来做托管部署。监控工具使用情况、实现限流、确保错误处理到位。

### MCP server 能访问本地文件吗？

技术上，MCP server 能访问该进程能触达的任何东西，但这由 server 的实现来控制。filesystem MCP server 会显式提供文件访问工具。始终以最小权限运行 MCP server，并在生产环境中考虑对它们做沙箱隔离。

### MCP 和 LangChain tools 有什么区别？

LangChain tools 是框架专属的，而 MCP 是通用协议。LangChain 现在把 MCP server 支持为一种工具类型，让你能同时享用两个生态。MCP 提供更好的标准化与可移植性，而 LangChain tools 可能提供更深的框架集成。

## 总结

- **没有最优框架，只有最优匹配**：Claude 模型 + 生产环境选 Claude Agent SDK，Azure 生态选 Microsoft Agent Framework，多 agent 协作选 CrewAI，需要 RAG 选 LlamaIndex，想要最少代码选 Agno（约 10 行）。
- **安全默认值是最该先看的一栏**：Claude Agent SDK 是「零信任 + 显式白名单」，Upsonic 虽自称安全优先却默认全开工具，Microsoft Agent Framework 默认全开但支持 `allowed_tools`。接入前先确认默认暴露了哪些能力，尤其是包含破坏性操作的 server。
- **抽象层次决定迁移成本**：DSPy 把 prompt 当可编译的产物，LangChain 把 MCP 当工具箱里的又一员，PydanticAI 把工具调用纳入类型系统。选抽象层次高的框架开发快，但调试时能看到的信息更少。
- **MCP 的延迟不是瓶颈**：协议层 10–50 ms、整体 50–200 ms，相对于 LLM 2–5 秒的推理时间可以忽略；优化精力应该放在工具实现与查询本身，比如把 ClickHouse 的查询写对。
- **远程 MCP server 会改变选型标准**：一旦 server 被托管为公共端点，认证、限流、多租户就得在 server 侧解决，这时「客户端白名单」不再是安全边界。
- 一句话概括：先用安全默认值和语言支持筛掉一半，再用抽象层次和生态深度定最终候选。
