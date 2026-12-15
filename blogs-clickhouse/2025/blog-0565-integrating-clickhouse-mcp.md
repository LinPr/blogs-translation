# 集成 ClickHouse MCP

> 原文标题：Integrating with ClickHouse MCP
> 原文链接：https://clickhouse.com/blog/integrating-clickhouse-mcp
> 发布日期：2025-06-05

---

## 核心要点

- MCP（Model Context Protocol）是把第三方服务——数据库、API、工具——接到 LLM 上的协议；ClickHouse 年初已开源 [mcp-clickhouse](https://github.com/ClickHouse/mcp-clickhouse) 服务端。
- ClickHouse 适合 agentic AI 工作流的关键是交互速度：用户是在和 LLM 多轮对话，响应必须是秒级，不能等一份隔夜报表。
- 文章给出 5 个可直接跑的集成示例：Agno、DSPy、LangChain、LlamaIndex、PydanticAI，全部在 [ClickHouse/examples](https://github.com/ClickHouse/examples/tree/main/ai/mcp) 仓库里，默认连 [ClickHouse SQL Playground](https://sql.clickhouse.com/)。
- 五个例子的结构一致：先起本地 MCP server（`uv run --with mcp-clickhouse --python 3.13`），把工具列表取出来交给 agent，再让 agent 自主决定调哪个工具。
- 只有 PydanticAI 是「最简 API」：`Agent('anthropic:claude-sonnet-4-0', mcp_servers=[server])` 加一个 `async with` 就能提问。
- ClickHouse Cloud 即将提供远程 MCP server 作为默认接口，届时任何 MCP 客户端都能直连云实例、无需本地安装。

## 导读

这篇是 ClickHouse MCP 的入门与横向对比：同一件事——让 LLM 通过 MCP 查询 ClickHouse——在五个不同 Agent 框架里分别怎么写。文章不深挖协议细节，而是把「起服务端、取工具、构造 agent、提问」这四步在五种 API 风格下摊开，方便你按已有技术栈挑一个。它顺带回答了一个更根本的问题：为什么数据库要专门为 LLM 优化响应速度——因为自然语言界面的交互节奏是秒级追问，而不是提交作业等结果。

---

[MCP](https://www.anthropic.com/news/model-context-protocol) 是一种把第三方服务——数据库、API、工具等等——连接到 LLM 的协议。创建一个 MCP 服务端，就等于定义了客户端可以如何与你的服务交互。一个 MCP 客户端（比如 Claude Desktop、ChatGPT、Cursor、Windsurf 等等）连上服务端，LLM 就能与你的服务打交道。MCP 正在快速成为事实上的协议，我们也在今年早些时候发布了 ClickHouse MCP 服务端：[mcp-clickhouse](https://github.com/ClickHouse/mcp-clickhouse)。

> 💡 **译注**：MCP 把「集成」从 N×M 降到 N+M。没有它时，每个 LLM 客户端要接 ClickHouse，都得各自实现一套「怎么列库表、怎么执行查询、怎么回读结果」的适配层；有了协议，ClickHouse 只需维护一个服务端，所有客户端复用同一份工具描述。代价是能力被压到协议能表达的最小集合——服务端暴露哪些工具、参数 schema 怎么定义，直接决定了模型能问出什么样的问题。

自然语言界面在几乎所有领域都流行起来了，包括我们遇到 ClickHouse 用户的那些场景。软件工程师、数据工程师、分析工程师，随便你说哪一类。我们都在开始把自然语言和 agentic 界面用进日常工作的一部分。它让处理数据变得前所未有的容易，无论你是否熟悉 SQL。我们看到的是，LLM 正在帮助补齐和扩展人们的技能——软件工程师能在数据上做更多事，数据工程师能在软件上做更多事，等等。从来没有哪个时刻能让这么广的受众来处理数据。

在所有这些用户、领域和界面之间，有一个共同的期待：用户体验要快、要有交互性。用户不会在周五下午发一个查询、回家路上去买个美味的 Bánh mì、周一早上再来取报表。他们是在和 LLM 进行协作式的、交互式的对话，响应要在几秒内返回，而且真的有来有回。如果把第三方服务也放进来，我们不能破坏这种用户体验。用户想用这种方式查数据库，数据库就得撑得住这种响应性。

这正是 ClickHouse 成为 agentic AI 数据工作流理想数据库的原因。ClickHouse 生来就是要做世界上最快的分析型数据库，不浪费任何一个 bit、byte 或毫秒。甚至在 LLM 与 agentic 时代之前，ClickHouse 的目标就是支撑大规模交互式分析。我们并不是为了做 agentic AI 的最佳数据库才出发的——有时候，美好的意外就是会发生。

## 未来的用例

抛开热度不谈，现在仍是早期，工具、工作流和用例都在快速演进。我们看到很多人放弃传统 SQL 界面和 BI 工具，转而用 Claude Desktop 或 ChatGPT 这类对话界面和他们的数据交谈，完全跳过 SQL，直接生成洞察和可视化。我们也看到没有传统数据背景的开发者，在构建把数据暴露给最终用户的应用——他们依赖 LLM 不仅生成前端，还用来结构化数据、为极高并发优化查询。

随着 ClickHouse 也成为[可观测性 2.0 的最佳选择](https://clickhouse.com/blog/clickstack-a-high-performance-oss-observability-stack-on-clickhouse)，我们看到 SRE 和 DevOps 团队用 LLM 查询他们的 traces、metrics 和 logs，把全文搜索与分析混在一起用，不必记那些冷僻的查询语法。

我们也想象接下来会发生什么：也许 LLM 能用现有的可观测数据来辅助自己的思考，也许能基于它能访问到的数据，主动给出架构、性能改进或 bug 修复方面的建议，而不需要用户拿具体的错误或 trace 去打提示。

> 很快，ClickHouse Cloud 会提供远程 MCP server 作为默认接口。这意味着任何 MCP 客户端都能直接连到你的云实例，不需要额外的本地安装。
>
> 想提前体验？[到 clickhouse.ai 注册 AI 功能等待列表](http://clickhouse.ai)。

## ClickHouse MCP Agent 示例

为了让大家起步尽可能简单，我们整理了几个实用示例，展示如何把各种库与 ClickHouse MCP 服务端集成。

今天你就可以用开源的 [mcp-clickhouse 服务端](https://github.com/ClickHouse/mcp-clickhouse)做到这些。想了解它如何融入更大的图景，可以看[这个 AgentHouse 演示](https://clickhouse.com/blog/agenthouse-demo-clickhouse-llm-mcp)，以及我们对 [agent-facing analytics](https://clickhouse.com/blog/agent-facing-analytics) 的思考。

五个示例都能在 [ClickHouse/examples 仓库](https://github.com/ClickHouse/examples/tree/main/ai/mcp)里找到。它们都被配置为连接 [ClickHouse SQL Playground](https://sql.clickhouse.com/)，配置如下：

```python
env = {
    "CLICKHOUSE_HOST": "sql-clickhouse.clickhouse.com",
    "CLICKHOUSE_PORT": "8443",
    "CLICKHOUSE_USER": "demo",
    "CLICKHOUSE_PASSWORD": "",
    "CLICKHOUSE_SECURE": "true"
}
```

我们还使用了 Anthropic 的模型，并通过 `ANTHROPIC_API_KEY` 环境变量提供 API key。

{{< figure src="/images/posts/clickhouse/blog-0565-integrating-clickhouse-mcp/01-flow.svg" caption="MCP 的分工：客户端只负责把工具描述交给模型，mcp-clickhouse 服务端把「调工具」翻译成对 ClickHouse SQL Playground 的真实查询。" >}}

### 1. Agno

先从 [Agno](https://docs.agno.com/tools/mcp/mcp#multiple-mcp-servers)（原 PhiData）说起，这是一个轻量、高性能的 Agent 构建库。

```python
async with MCPTools(command="uv run --with mcp-clickhouse --python 3.13 mcp-clickhouse", env=env, timeout_seconds=60) as mcp_tools:
    agent = Agent(
        model=Claude(id="claude-3-5-sonnet-20240620"),
        markdown=True,
        tools = [mcp_tools]
    )
    await agent.aprint_response("What's the most starred project in 2025?", stream=True)
```

这个 API 很直白。我们用「启动本地 MCP Server 的命令」初始化 `MCPTools`，所有工具就通过 `mcp_tools` 变量变得可用。然后在最后一行调用 agent 之前，把这些工具传进去。

📄 [查看完整的 Agno 示例](https://clickhouse.com/docs/use-cases/AI/MCP/ai-agent-libraries/agno)
🧪 [试跑 Agno notebook](https://github.com/ClickHouse/examples/tree/main/ai/mcp/agno)

### 2. DSPy

[DSPy](https://dspy.ai/) 是斯坦福出品的、用于「编程语言模型」的框架。

```python
server_parameters = StdioServerParameters(
    command="uv",
    args=[
        'run',
        '--with', 'mcp-clickhouse',
        '--python', '3.13',
        'mcp-clickhouse'
    ],
    env=env
)

dspy.configure(lm=dspy.LM("anthropic/claude-sonnet-4-20250514"))

class DataAnalyst(dspy.Signature):
    """You are a data analyst. You'll be asked questions and you need to try to answer them using the tools you have access to. """

    user_request: str = dspy.InputField()
    process_result: str = dspy.OutputField(
        desc=(
            "Answer to the query"
        )
    )

async with stdio_client(server_params) as (read, write):
    async with ClientSession(read, write) as session:
        await session.initialize()
        tools = await session.list_tools()

        dspy_tools = []
        for tool in tools.tools:
            dspy_tools.append(dspy.Tool.from_mcp_tool(session, tool))

        print("Tools", dspy_tools)

        react = dspy.ReAct(DataAnalyst, tools=dspy_tools)
        result = await react.acall(user_request="What's the most popular Amazon product category")
        print(result)
```

这个要复杂一些。我们同样初始化 MCP server，但命令不能是一个整串，得把可执行文件和参数拆开。

DSPy 还要求我们为每次交互指定一个 `Signature` 类，在里面定义输入和输出字段。然后在初始化 agent 时把这个类传进去，通过 `ReAct` 类完成。

`ReAct` 代表「reasoning and acting」（推理并行动），它让 LLM 自己决定是调用工具还是收尾。如果需要工具，由 LLM 负责决定调哪个、并提供相应参数。

你会注意到，我们必须遍历 MCP 工具，把它们转换成 DSPy 的工具。

📄 [查看完整的 DSPy 示例](https://clickhouse.com/docs/use-cases/AI/MCP/ai-agent-libraries/DSPy)
🧪 [试跑 DSPy notebook](https://github.com/ClickHouse/examples/tree/main/ai/mcp/dspy)

### 3. LangChain

[LangChain](https://github.com/langchain-ai/langchain-mcp-adapters) 是构建 LLM 驱动应用的框架。

```python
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

        print("\n")
```

LangChain 初始化 MCP Server 的方式和 DSPy 相似。同样，我们需要调用一个 ReAct 函数来创建 agent，并传入 MCP 工具。我们（好吧，是 Claude！）写了一小段自定义代码（`UltraCleanStreamHandler`）把输出渲染得更友好。

📄 [查看完整的 LangChain 示例](https://clickhouse.com/docs/use-cases/AI/MCP/ai-agent-libraries/langchain)
🧪 [试跑 LangChain notebook](https://github.com/ClickHouse/examples/tree/main/ai/mcp/langchain)

### 4. LlamaIndex

[LlamaIndex](https://docs.llamaindex.ai/en/stable/api_reference/tools/mcp/) 是面向 LLM 应用的数据框架。

```python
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

agent_worker = FunctionCallingAgentWorker.from_tools(
    tools=tools,
    llm=llm, verbose=True, max_function_calls=10
)
agent = AgentRunner(agent_worker)

response = agent.query("What's the most popular repository?")
```

LlamaIndex 走的是熟悉的初始化 MCP server 的路子。然后我们用工具和 LLM 初始化一个 agent。我们发现 `max_function_calls` 的默认值 5 太低，不足以回答任何问题，所以把它提到了 10。

📄 [查看完整的 LlamaIndex 示例](https://clickhouse.com/docs/use-cases/AI/MCP/ai-agent-libraries/llamaindex)
🧪 [试跑 LlamaIndex notebook](https://github.com/ClickHouse/examples/tree/main/ai/mcp/llamaindex)

### 5. PydanticAI

[PydanticAI](https://ai.pydantic.dev/mcp/run-python/#installation) 是一个 Python agent 框架，目标是让构建生产级生成式 AI 应用不那么痛苦。

```python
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

Pydantic 的 API 最简单。同样地，我们初始化 MCP server 并把它传给 agent。然后它把 server 作为异步上下文管理器运行，我们在这个块里向 agent 提问。

📄 [查看完整的 PydanticAI 示例](https://clickhouse.com/docs/use-cases/AI/MCP/ai-agent-libraries/pydantic-ai)
🧪 [试跑 PydanticAI notebook](https://github.com/ClickHouse/examples/tree/main/ai/mcp/pydanticai)

## 试一试

我们在 MCP 与 ClickHouse 上才刚刚起步，很想听听你在构建什么、使用 mcp-clickhouse 的体验如何。

试试这些示例，做点酷东西，然后告诉我们你的想法。如果遇到问题或者有想法，开一个 GitHub issue，或者[到 Slack 上和我们聊](https://clickhouse.com/slack)。

---

## 总结

- **五个示例的骨架完全相同**：起一个 stdio MCP server → 列出工具 → 把工具注册进 agent → 用自然语言提问。差异只在各框架对「命令拆分」「工具适配」「停止条件」的 API 约束上。
- **MCP 的价值是把集成成本前置**。写一个服务端，所有支持 MCP 的客户端（Claude Desktop、Cursor、ChatGPT 等）都能复用，不必为每个客户端单独做插件。
- **`max_function_calls` 这类默认值是实际门槛**。LlamaIndex 默认 5 次调用不足以完成一次「先看表、再聚合、再排序」的问答，需要调高；同理，`timeout_seconds` 在 Agno 里也要显式给足。
- **为什么强调延迟**：自然语言界面是秒级追问，模型可能连续发起多次工具调用。单次查询慢一倍，多轮下来体感就是「卡住」，所以 ClickHouse 的扫描速度在这里是功能性的，不是锦上添花。
- **边界与风险**：把这些示例直接对公网开放前，至少要考虑 SQL 注入面（工具会执行模型生成的 SQL）、行级权限和超时熔断。文中 playground 用的是 `demo` 账号，属于公开只读场景，不要照搬到生产。
