# 用 ClickHouse、MCP 和 PydanticAI 在 Slack 里做 Agentic 分析

> 原文标题：Agentic analytics in Slack with ClickHouse, MCP, and PydanticAI
> 原文链接：https://clickhouse.com/blog/agentic-analytics-slack-clickhouse-mcp
> 发布日期：2026-07-28
> 原文作者：Al Brown

---

## 核心要点

- 全文用约 200 行 Python 搭出一个 Slack 机器人：用户 @ 它或用私聊提问，它通过 **MCP（Model Context Protocol）** 调用 `mcp-clickhouse`，把自然语言变成 SQL 打到 ClickHouse，再用自然语言回帖。
- 技术栈只有四块：**Slack Bolt（Socket Mode）+ PydanticAI `Agent` + `MCPServerStdio` 拉起 `mcp-clickhouse` + ClickHouse**，模型用的是 `anthropic:claude-sonnet-4-0`。
- MCP server 是**按需拉起**的 stdio 子进程，而不是常驻进程：省心但每次请求多几十到几百毫秒冷启动；官方提到未来 ClickHouse Cloud 会提供可直连的**远程 MCP server**，届时这一步可以省掉。
- 无需自建环境即可试跑：指向公共 playground `sql.clickhouse.com:8443`，账号 `demo`、空密码，那里有 **35 个以上数据集**（实际日志里列出了 37 个 database）。
- 关键在于 system prompt 里那句「**必须用工具回答，并说明你用了哪些数据、怎么查的**」——它同时约束了答案的可核查性和工具调用的必然性。
- 原始方案的一条隐含边界：把整条 Slack 线程的历史拼进 prompt，线程越长、上下文越贵，示例本身没有做截断。

## 导读

传统 BI 的流程是先由人想问题、再由分析师翻译成图表，一轮轮来回往往耗在「澄清需求」和「找对表和字段」上。这篇文章反着来：把提问的入口直接放在 Slack，让 LLM 通过 MCP 工具自己去探索 ClickHouse 的库表结构、自己写 SQL、自己解释结果。读完你能拿到一套可以直接跑起来的最小实现——Slack App 的权限配置、环境变量、PydanticAI 的 agent 定义、消息处理函数，以及一段真实的 MCP 调用日志，能清楚看到 LLM 是怎样一步步列出数据库、列出表、最后发出 SELECT 的。

---

我们经常被问：「ClickHouse 能做 BI 吗？」答案是「能！」，不过到了 2025 年，也许我们该换一种眼光看 BI 了。

过去我们依赖 BI 工具，让分析师做图表、摆到看板上。这通常是一个多步骤流程：

1. A 想到一个问题
2. A 请分析师 B 回答这个问题
3. B 花一段时间搞清楚 A **到底**想问什么
4. B 花时间找到正确的表和列
5. B 把图表给 A 看
6. A 意识到这不是自己想要的，回到第 3 步
7. C 想到一个问题……

而且这还是在假定我们没有被一条比「世界上最大的混凝土花园侏儒」门口还长的工单队列堵住的前提下（那玩意儿是真的，谢谢爱荷华州）。

所以，我们换个做法：建一个自助分析 agent，可以直接在 Slack 里跟它对话，让它透明地去查我们的 ClickHouse 数据仓库。

## 我们要建什么

我们要建一个 Slack 机器人，可以加进频道，也可以私聊。这个机器人通过 [ClickHouse MCP server](https://github.com/ClickHouse/mcp-clickhouse) 连到一个 ClickHouse 数据仓库。

我们用 [PydanticAI](https://ai.pydantic.dev/) 把 Slack 机器人和 Anthropic API 接起来，处理自然语言、调用 MCP 工具、生成 SQL 查询。

通过 MCP，机器人把 SQL 查询发给 ClickHouse，再由 LLM 解释结果。最后我们把一段自然语言的回答发回 Slack 里最初那个问题下。

下图是这个流程的高层视图，但要注意：机器人和 LLM、ClickHouse 之间可能会有多轮往返。

你可以在 [GitHub 上找到这个示例的完整代码](https://dub.sh/EsZMXl7)。

![466107429-3fbca03a-7659-4e81-933b-5b709e79357a.png](https://clickhouse.com/uploads/466107429_3fbca03a_7659_4e81_933b_5b709e79357a_d9c40c688f.png)

{{< figure src="/images/posts/clickhouse/blog-0057-agentic-analytics-slack-clickhouse-mcp/01-flow.svg" caption="一次提问的四个角色：Slack 只负责收发消息，PydanticAI 的 Agent 决定调哪个工具，mcp-clickhouse 决定怎么连库，ClickHouse 负责执行 SQL。" >}}

> 💡 **译注**：这里用的是 **MCP** 而不是「给 LLM 一个 HTTP API」。差别在于工具的描述（有哪些表、怎么查、参数是什么）由 MCP server 在运行时声明，模型是「发现」能力而不是被硬编码进 prompt。所以换一个数据库、加一个数据源，只要换一个 MCP server，agent 代码不用动——这也是后文强调「MCP 是胶水层」的原因。

## 1. 配置你的 Slack 机器人

我们在本地跑这个机器人，用 Slack 的「Socket Mode」接收事件，因为这样上手容易得多——如果你要真的部署给生产使用，大概应该切到「HTTP mode」。

**a. 创建一个 Slack App**

打开 [https://api.slack.com/apps](https://api.slack.com/apps)，点「**Create New App**」，选「**From scratch**」，给 app 起个名字。系统会让你选一个 Slack workspace。

**b. 把 app 装到你的 workspace**

**c. 配置 Slack App 设置**

进 **App Home**，在「Show Tabs」→「Messages Tab」下面打开 **Allow users to send Slash commands and messages from the messages tab**。

然后进 **Socket Mode**，启用 **Socket Mode**。记下 **Socket Mode Handler**，它对应环境变量 `SLACK_APP_TOKEN`。

进 **OAuth & Permissions**，添加以下 **Bot Token Scopes**：

* `app_mentions:read`
* `assistant:write`
* `chat:write`
* `im:history`
* `im:read`
* `im:write`
* `channels:history`

现在把 app 装到你的 workspace，记下 **Bot User OAuth Token**，它对应环境变量 `SLACK_BOT_TOKEN`。

最后进 **Event Subscriptions**，启用 **Events**。然后在 **Subscribe to bot events** 下面添加：

* `app_mention`
* `assistant_thread_started`
* `message:im`

**d. 把机器人加到你 workspace 里的某个频道。**

## 2. 配置并加载环境变量

我们需要配置一些在代码里用到的变量。在一个 `.env` 文件里写入下面的模板。

把 `SLACK_BOT_TOKEN` 和 `SLACK_APP_TOKEN` 换成创建 Slack 机器人时记下的值。把 `ANTHROPIC_API_KEY` 换成你自己的 Anthropic API key。

ClickHouse 的设置可以改成你自己的实例，也可以保持原样——它会连到公共的 [sql.clickhouse.com](https://sql.clickhouse.com) playground，那里有 35 个以上现成的数据集。欢迎你拿它做测试！

```
SLACK_BOT_TOKEN=
SLACK_APP_TOKEN=
ANTHROPIC_API_KEY=
CLICKHOUSE_HOST="sql-clickhouse.clickhouse.com"
CLICKHOUSE_PORT="8443"
CLICKHOUSE_USER="demo"
CLICKHOUSE_PASSWORD=""
CLICKHOUSE_SECURE="true"
```

在 Python 脚本里，我们要把这些配置好的变量加载进来：

```py
load_dotenv()

# --- CONFIGURATION ---
SLACK_BOT_TOKEN = os.environ.get("SLACK_BOT_TOKEN", "xoxb-your-token")
SLACK_APP_TOKEN = os.environ.get("SLACK_APP_TOKEN", "xapp-your-app-token")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "sk-ant-xxx")

# ClickHouse MCP env
CLICKHOUSE_ENV = {
    "CLICKHOUSE_HOST": os.environ.get("CLICKHOUSE_HOST", "sql-clickhouse.clickhouse.com"),
    "CLICKHOUSE_PORT": os.environ.get("CLICKHOUSE_PORT", "8443"),
    "CLICKHOUSE_USER": os.environ.get("CLICKHOUSE_USER", "demo"),
    "CLICKHOUSE_PASSWORD": os.environ.get("CLICKHOUSE_PASSWORD", ""),
    "CLICKHOUSE_SECURE": os.environ.get("CLICKHOUSE_SECURE", "true"),
}
```

## 3. 配置 PydanticAI 使用 mcp-clickhouse

我们用 PydanticAI 的 `MCPServerStdio` 类来配置 ClickHouse MCP server。这样 MCP server 是按需响应请求时才启动的，而不是一直挂着一个进程。这会带来一点延迟，但更好管理。未来 [ClickHouse Cloud 会提供远程 MCP server](https://clickhouse.com/ai)，不需要这一步就能直接连上。

然后我们配置 `Agent`，它决定用哪个模型、挂上 MCP server、并允许我们注入 system prompt。system prompt 可以按你的需要定制 agent 的行为，下面这段是个不错的起点。

```py
mcp_server = MCPServerStdio(
    'uv',
    args=[
        'run',
        '--with', 'mcp-clickhouse',
        '--python', '3.13',
        'mcp-clickhouse'
    ],
    env=CLICKHOUSE_ENV
)

agent = Agent(
    "anthropic:claude-sonnet-4-0",
    mcp_servers=[mcp_server],
    system_prompt="You are a data assistant. You have access to a ClickHouse database from which you can answer the user's questions. You have tools available to you that let you explore the database, e.g. to list available databases, tables, etc., and to execute SQL queries against them. Use these tools to answer the user's questions. You must always answer the user's questions by using the available tools. If the database cannot help you, say so. You must include a summary of how you came to your answer: e.g. which data you used and how you queried it."
)
```

> 💡 **译注**：`'uv', 'run', '--with', 'mcp-clickhouse'` 这种写法把依赖隔离交给了 uv 而不是 requirements.txt——每次启动子进程，uv 都会确保 `mcp-clickhouse` 这个包可用。代价是冷启动更慢，好处是 host 进程的 Python 环境不需要装任何 ClickHouse 相关依赖，agent 代码的依赖面能压到最小。

## 4. 配置消息处理

接下来我们要初始化 Slack 机器人，并创建处理新到消息的 handler。

我们监听 `message`（私聊消息）和 `app_mention`（在频道里 @ 机器人）事件。两种情况都把消息推给同一个函数，那里放着 agentic 流程的主要逻辑。

```py
app = AsyncApp(token=SLACK_BOT_TOKEN)

@app.event("app_mention")
async def handle_app_mention(event, say):
    await handle_slack_query(event, say)

@app.event("message")
async def handle_dm(event, say):
    if event.get("channel_type") == "im":
        await handle_slack_query(event, say)

async def main():
    handler = AsyncSocketModeHandler(app, SLACK_APP_TOKEN)
    await handler.start_async()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
```

## 5. 处理消息

最后，让 agent 起飞。我们先立刻回一句，让用户知道有东西正在发生。然后，如果需要，我们收集当前对话线程里的消息作为上下文（这样 LLM 就知道之前聊了什么）。

新问题（连同上下文）作为 prompt 发出，我们配置好的 PydanticAI `Agent` 负责和 LLM 之间的所有往返通信。如果 LLM 想和 ClickHouse 交互，它会使用我们配置的 mcp-clickhouse server 提供的 MCP 工具。

```py
async def handle_slack_query(event, say):
    user = event["user"]
    text = event.get("text", "")
    thread_ts = event.get("thread_ts") or event["ts"]
    channel = event["channel"]

    await say(text=f"<@{user}>: Let me think...", thread_ts=thread_ts)

    async def do_agent():
        # Build context from thread if present
        context = ""
        if thread_ts and thread_ts != event["ts"]:
            client = AsyncWebClient(token=SLACK_BOT_TOKEN)
            replies = await client.conversations_replies(channel=channel, ts=thread_ts)
            # Exclude the current message, and bot messages
            messages = [m for m in replies["messages"] if m["ts"] != event["ts"]]
            # Format as "user: message"
            context_lines = []
            for m in messages:
                uname = m.get("user", "bot")
                msg = m.get("text", "")
                context_lines.append(f"{uname}: {msg}")
            context = "\n".join(context_lines)

        # Compose prompt for the agent
        if context:
            prompt = f"Thread context so far:\n{context}\n\nNew question: {text}"
        else:
            prompt = text

        async with agent.run_mcp_servers():
            result = await agent.run(prompt)
            await say(text=f"{result.output}", thread_ts=thread_ts)

    asyncio.create_task(do_agent())
```

注意 `agent.run_mcp_servers()` 这个异步上下文管理器——MCP server 子进程的生命周期被绑在一次请求上，请求处理完就退出。这正是「按需拉起」在代码里的落点。

## 6. 运行与测试

我们可以用 `uv` 在本地运行这个示例：

````
uv run main.py

INFO:slack_bolt.AsyncApp:A new session (s_xxxx) has been established
INFO:slack_bolt.AsyncApp:⚡️ Bolt app is running!
````

现在在 Slack 里就可以向机器人提问了：

![mcp_slack_bot.gif](https://cms.clickhouse-dev.com:1337/uploads/mcp_slack_bot_81aa68071a.gif)

在你的终端里，应该能看到类似下面的输出。如果你读完这段输出，就能理解 LLM 是怎么和 MCP、ClickHouse 交互的。可以看到 LLM 先列出可用的工具，然后用这些工具与 ClickHouse 交互——列出数据库、列出表，最后发出一条 SQL 查询。

```
[07/09/25 13:24:46] INFO     Starting MCP server 'mcp-clickhouse' with transport 'stdio'                                                                                                    server.py:1352
2025-07-09 13:24:46,428 - mcp.server.lowlevel.server - INFO - Processing request of type ListToolsRequest
INFO:httpx:HTTP Request: POST https://api.anthropic.com/v1/messages?beta=true "HTTP/1.1 200 OK"
2025-07-09 13:24:48,683 - mcp.server.lowlevel.server - INFO - Processing request of type ListToolsRequest
2025-07-09 13:24:48,684 - mcp.server.lowlevel.server - INFO - Processing request of type CallToolRequest
2025-07-09 13:24:48,686 - mcp-clickhouse - INFO - Listing all databases
2025-07-09 13:24:48,686 - mcp-clickhouse - INFO - Creating ClickHouse client connection to sql-clickhouse.clickhouse.com:8443 as demo (secure=True, verify=True, connect_timeout=30s, send_receive_timeout=300s)
2025-07-09 13:24:49,282 - mcp-clickhouse - INFO - Successfully connected to ClickHouse server version 25.6.2.5432
2025-07-09 13:24:49,434 - mcp-clickhouse - INFO - Found 37 databases
2025-07-09 13:24:49,435 - mcp.server.lowlevel.server - INFO - Processing request of type ListToolsRequest
INFO:httpx:HTTP Request: POST https://api.anthropic.com/v1/messages?beta=true "HTTP/1.1 200 OK"
2025-07-09 13:24:51,587 - mcp.server.lowlevel.server - INFO - Processing request of type ListToolsRequest
2025-07-09 13:24:51,588 - mcp.server.lowlevel.server - INFO - Processing request of type CallToolRequest
2025-07-09 13:24:51,589 - mcp-clickhouse - INFO - Listing tables in database 'github'
2025-07-09 13:24:51,589 - mcp-clickhouse - INFO - Creating ClickHouse client connection to sql-clickhouse.clickhouse.com:8443 as demo (secure=True, verify=True, connect_timeout=30s, send_receive_timeout=300s)
2025-07-09 13:24:51,965 - mcp-clickhouse - INFO - Successfully connected to ClickHouse server version 25.6.2.5432
2025-07-09 13:24:54,143 - mcp-clickhouse - INFO - Found 19 tables
2025-07-09 13:24:54,145 - mcp.server.lowlevel.server - INFO - Processing request of type ListToolsRequest
INFO:httpx:HTTP Request: POST https://api.anthropic.com/v1/messages?beta=true "HTTP/1.1 200 OK"
2025-07-09 13:25:00,234 - mcp.server.lowlevel.server - INFO - Processing request of type ListToolsRequest
2025-07-09 13:25:00,235 - mcp.server.lowlevel.server - INFO - Processing request of type CallToolRequest
2025-07-09 13:25:00,236 - mcp-clickhouse - INFO - Executing SELECT query: SELECT repo_name, COUNT(*) as contributor_count
FROM github.actors_per_repo
WHERE repo_name LIKE '%ClickHouse%' OR repo_name LIKE '%clickhouse%'
GROUP BY repo_name
ORDER BY contributor_count DESC
LIMIT 10
```

这段日志值得逐行读一遍：先是 `ListToolsRequest`（模型问「你有什么工具」），然后是 `CallToolRequest` 去列出全部 database，再一次 `CallToolRequest` 去列出 `github` 库里的表，最后才发出一条 `SELECT`。也就是说一次问答里，模型至少跑了三轮工具调用，而每一轮都是一次到 Anthropic API 的往返——这就是这类 agent 延迟的主要来源。

## 结论

建一个能处理自然语言问题、并把它们变成 ClickHouse 数据仓库查询的 Slack 机器人，简单得让人意外。本文覆盖的是一个基础示例，改进和扩展空间巨大：机器人可以扩展成能根据查询结果出图、能把分析成果保存或分享到外部系统，而 Slack 也正在它的界面里加入新的方式来支持 agent，从而改善体验。

---

## 总结

- **拆开来看只有四件事**：Slack 负责收发（Bolt + Socket Mode）、PydanticAI 负责 agent 循环、`mcp-clickhouse` 负责把 ClickHouse 能力暴露成工具、ClickHouse 负责执行。任何一环都可以替换而不影响其他环节。
- **system prompt 是产品逻辑，不是客套话**。「必须用工具回答」把幻觉关在门外，「必须说明用了哪些数据、怎么查的」把可追溯性变成硬约束——这两句决定了这个机器人是玩具还是工具。
- **延迟不来自 ClickHouse**。日志里每次 `SELECT` 之前的 `Creating ClickHouse client connection` 和 `Found N databases` 都是亚秒级，真正的耗时是「模型决定下一步」的 API 往返，一次问答通常要三轮。
- **按需拉起的 MCP 子进程是权衡**。它让 host 环境干净、依赖隔离，代价是冷启动与进程管理；生产环境可以考虑远程 MCP server 或常驻连接池。
- **线程上下文没有截断机制**，这是示例代码最明显的短板：Slack 线程一长，prompt 体积和成本就线性上升，真实落地需要加窗口裁剪或摘要。
- 一句话概括：把「问数据」的入口从 BI 工具的看板挪到对话里，实现的复杂度比想象的低，难点转移到了 prompt 约束和上下文管理上。
