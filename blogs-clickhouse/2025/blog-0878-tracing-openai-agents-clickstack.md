# 用 ClickStack 追踪 OpenAI agents

> 原文标题：Tracing OpenAI agents with ClickStack
> 原文链接：https://clickhouse.com/blog/tracing-openai-agents-clickstack
> 发布日期：2025-10-27
> 原文作者：Mark Needham

---

## 核心要点

- OpenAI agents SDK 自带 tracing，但默认把 trace 推给 OpenAI 自家产品；换成自定义 `TracingExporter` 即可把 span 全部写进 ClickHouse。
- 一个 6 行的 exporter 就能把 `export()` 收到的 span 打到终端；再用 `clickhouse_connect` 的 `insert()` 写入 `agent_spans_raw` 表，整条链路不到 50 行 Python。
- 原始 exporter **丢掉了模型名**——`model` 在 `span_data.response.model` 上，SDK 不会自动带出来，必须手动取值补进 `span_data`。
- 用物化视图把 `agent_spans_raw` 摊平成 HyperDX 默认的 OTel 列名（`Timestamp`/`TraceId`/`SpanId`/`Duration`…），原始表还可以改成 `Null` 引擎，只当写入管道用。
- 一次回答要花 **3.11 秒**（`Duration` = 3111783 微秒）的 LLM 生成 span 与毫秒级的 MCP 工具 span 在同一个 TraceId 下，HyperDX 里一眼就能看出 agent 在哪一步卡住。
- 追踪暴露的真实问题是 agent 反复生成非法 SQL：`max(stars) AS stars` 嵌在别的聚合函数里，ClickHouse 报 `Code: 184 ILLEGAL_AGGREGATION`，但它最后还是靠重试拿到了正确答案。

## 导读

这是一篇实操记录：作者在对比 12 个 AI agent 框架时发现，同样的模糊指令下不同 LLM 的表现差异巨大，于是想搞清楚「agent 到底在内部做了哪些决策」。他选了 OpenAI agents 库做实验对象——不是因为它最好，而是因为它的 tracing 设施最完整。文章从建一个能查 ClickHouse SQL Playground 的 agent 开始，逐步把 SDK 的 trace/span 结构导出成 ClickHouse 表，再用物化视图适配 HyperDX 的 schema，最后在界面上逐层展开一次失败的 MCP 工具调用。读完之后你手里会有一套可直接复用的代码骨架：agent 侧不需要改业务逻辑，只需要挂一个 exporter。

---

我最近花了一周时间做示例，演示如何把 ClickHouse MCP Server 和 12 个主流 AI agent 框架配合使用。这部分工作写在了博客《[如何用 MCP 构建 AI agents：12 个框架对比（2025）](https://clickhouse.com/blog/how-to-build-ai-agents-mcp-12-frameworks)》里。

在这个过程中我发现了一件有意思的事：给出略有些模糊的指令时，不同大语言模型的表现差异相当大。有些模型能用最少的工具调用高效地弄清需求，另一些则会陷在循环里，最终超时。

这个观察勾起了我的好奇心，我想通过追踪问答会话期间产生的各种事件来进一步探索。这次实验我特意选了 OpenAI agents 库，因为它的 tracing 支持非常出色，可以让我详细分析决策过程。

读完本文，你将学会如何把 tracing 数据加载进 ClickHouse，并用 HyperDX 把它可视化，效果如下面的截图所示：

![A series of calls to the agent](https://clickhouse.com/uploads/image5_9a3cc81066.png)

## 创建一个 OpenAI agent

不过先得创建一个 OpenAI agent。我们的 agent 会通过 [ClickHouse MCP Server](https://github.com/ClickHouse/mcp-clickhouse) 访问 ClickHouse 的 [SQL Playground](https://sql.clickhouse.com/)，因此它能回答关于数据集的问题，比如英国房产或 GitHub 提交记录。

下面这段 Python 代码配置了一个 agent，然后要求它找出 2025 年每个最受欢迎的 GitHub 项目。要完成这个任务，agent 必须先定位到 GitHub 数据库，再判断出它需要按项目统计收到的 WatchEvent 数量并按月分组。

```python
env = {
    "CLICKHOUSE_HOST": "sql-clickhouse.clickhouse.com",
    "CLICKHOUSE_PORT": "8443",
    "CLICKHOUSE_USER": "demo",
    "CLICKHOUSE_PASSWORD": "",
    "CLICKHOUSE_SECURE": "true"
}

from agents.mcp import MCPServerStdio
from agents import Agent, Runner, trace, RunConfig
import asyncio
from utils import simple_render_chunk


async def main():
    async with MCPServerStdio(
            name="ClickHouse SQL Playground",
            params={
                "command": "uv",
                "args": [
                    "run",
                    "--with", "mcp-clickhouse",
                    "--python", "3.13",
                    "mcp-clickhouse",
                ],
                "env": env,
            },
            client_session_timeout_seconds=60,
            cache_tools_list=True,
        ) as server:
            agent = Agent(
                name="Assistant",
                instructions="Use the tools to query ClickHouse and answer questions based on those files.",
                mcp_servers=[server],
                model="gpt-5-mini-2025-08-07",
            )

            message = "What's the most popular GitHub project for each month in 2025?"
            print(f"\n\nRunning: {message}")

            result = Runner.run_streamed(
                starting_agent=agent,
                input=message,
                max_turns=20,
                run_config=RunConfig(
                    trace_include_sensitive_data=True,
                ),
            )
            async for chunk in result.stream_events():
                simple_render_chunk(chunk)

asyncio.run(main())
```

运行代码之前需要先 `pip install openai-agents`。跑起来之后，你会看到类似下面的输出：

```text
2025-10-27 12:09:26,457 - mcp.server.lowlevel.server - INFO - Processing request of type ListToolsRequest
Tool: list_databases({})
✅ Result: ["amazon", "bluesky", "country", "covid", "default", "dns", "environmental", "forex", "geo", "git", ...
Tool: list_tables({"database":"github"})

Tool: run_select_query({"query":"SELECT\n    month,\n    argMax(repo_name, stars) AS top_repo,\n    argMax(stars, stars) AS stars\nFROM (\n    SELECT toStartOfMonth(created_at) AS month, repo_name, sum(count) AS stars\n    FROM github.repo_events_per_day\n    WHERE event_type = 'WatchEvent'\n      AND created_at >= '2025-01-01'\n      AND created_at < '2026-01-01'\n    GROUP BY month, repo_name\n)\nGROUP BY month\nORDER BY month\n"})
2025-10-27 12:10:09,752 - mcp.server.lowlevel.server - INFO - Processing request of type CallToolRequest
2025-10-27 12:10:09,752 - mcp-clickhouse - INFO - Executing SELECT query: SELECT
    month,
    argMax(repo_name, stars) AS top_repo,
    argMax(stars, stars) AS stars
FROM (
    SELECT toStartOfMonth(created_at) AS month, repo_name, sum(count) AS stars
    FROM github.repo_events_per_day
    WHERE event_type = 'WatchEvent'
      AND created_at >= '2025-01-01'
      AND created_at < '2026-01-01'
    GROUP BY month, repo_name
)
GROUP BY month
ORDER BY month

✅ Result: {"columns":["month","repo_name","stars"],"rows":[["2025-01-01","deepseek-ai/DeepSeek-V3",51693]]}...
✅ Result: {"columns":["month","repo_name","stars"],"rows":[["2025-02-01","deepseek-ai/DeepSeek-R1",29337]]}...
...

I measured "most popular" by the number of WatchEvent (stars) in the GitHub events dataset (github.repo_events_per_day). Results for 2025:

- 2025-01: deepseek-ai/DeepSeek-V3 — 51,693 stars
- 2025-02: deepseek-ai/DeepSeek-R1 — 29,337 stars
- 2025-03: mannaandpoem/OpenManus — 37,967 stars
- 2025-04: x1xhlol/system-prompts-and-models-of-ai-tools — 28,265 stars
- 2025-05: TapXWorld/ChinaTextbook — 27,315 stars
- 2025-06: google-gemini/gemini-cli — 27,073 stars
- 2025-07: OpenCut-app/OpenCut — 13,798 stars
- 2025-08: DigitalPlatDev/FreeDomain — 11,567 stars
- 2025-09: github/spec-kit — 15,696 stars
- 2025-10: karpathy/nanochat — 7,783 stars
```

初始示例的完整代码可以在 ClickHouse examples 仓库的 [agent_no_tracing.py](https://github.com/ClickHouse/examples/blob/main/ai/mcp/openai-agents/agent_no_tracing.py) 里找到。

## 追踪一个 OpenAI agents 应用

这段代码已经能很好地输出 agent 走过的步骤和最终结果，但我们怎么追踪底层到底发生了什么？

幸运的是，OpenAI agents 自带[内建的 tracing 能力](https://openai.github.io/openai-agents-python/tracing/)。默认情况下它会把 trace 发布到 OpenAI 自己的 tracing 产品，但我们也可以挂上自定义 exporter，把数据抓下来自己分析。

OpenAI agents 的 tracing SDK 把 trace 和 span 当作两类独立实体。它们的定义如下：

Trace 代表一个「工作流」的端到端单次操作。它由 Span 组成。Trace 具有以下属性：

* `workflow_name`：逻辑上的工作流或应用。例如 “Code generation” 或 “Customer service”。
* `trace_id`：trace 的唯一 ID。如果不传就自动生成，格式必须是 `trace_<32_alphanumeric>`。
* `group_id`：可选的组 ID，用来关联同一段会话中的多个 trace。例如你可以用聊天线程 ID。
* `disabled`：如果为 True，则这条 trace 不会被记录。
* `metadata`：trace 的可选元数据。


Span 代表具有开始与结束时间的操作。Span 有：

* `started_at` 与 `ended_at` 时间戳。
* `trace_id`，表示它所属的 trace。
* `parent_id`，指向这个 Span 的父 Span（如果有）。
* `span_data`，Span 的相关信息。例如 AgentSpanData 包含 Agent 的信息，GenerationSpanData 包含 LLM 生成的信息，等等。

我们来写一个基础 exporter，把 span 和 trace 打印到终端：

```python
from agents.tracing.processors import TracingExporter

class ClickHouseExporter(TracingExporter):
    def export(self, items: list) -> None:
        for item in items:
            print(item.export())
```

接着在 `main` 函数顶部加上这段代码，把 `ClickHouseExporter` 挂成一个 `BatchTraceProcessor` 的 exporter：

```python
from agents.tracing.processors import BatchTraceProcessor

exporter = ClickHouseExporter()
add_trace_processor(BatchTraceProcessor(exporter=exporter, max_batch_size=200))
```

现在重新跑一遍脚本。下面是打印出来的输出示例：

```text
{'object': 'trace', 'id': 'trace_c6a4645e18a94ba5bd0913f86ca54962', 'workflow_name': 'Agent workflow', 'group_id': None, 'metadata': None}

{'object': 'trace.span', 'id': 'span_40b255d4b9f645b2ad8f5628', 'trace_id': 'trace_c6a4645e18a94ba5bd0913f86ca54962', 'parent_id': None, 'started_at': '2025-10-24T13:27:57.602767+00:00', 'ended_at': '2025-10-24T13:27:57.603974+00:00', 'span_data': {'type': 'mcp_tools', 'server': 'ClickHouse SQL Playground', 'result': ['list_databases', 'list_tables', 'run_select_query']}, 'error': None}

{'object': 'trace.span', 'id': 'span_27c715e28a5141ceb7abf8b3', 'trace_id': 'trace_c6a4645e18a94ba5bd0913f86ca54962', 'parent_id': 'span_f3f9621318ed44188b44bf88', 'started_at': '2025-10-24T13:28:30.797297+00:00', 'ended_at': '2025-10-24T13:28:31.707780+00:00', 'span_data': {'type': 'function', 'name': 'run_select_query', 'input': '{"query":"SELECT month, argMax(repo_name, stars) AS top_repo, max(stars) AS stars\\nFROM (\\n  SELECT toStartOfMonth(created_at) AS month, repo_name, sum(count) AS stars\\n  FROM github.repo_events_per_day\\n  WHERE event_type = \'WatchEvent\'\\n    AND created_at >= \'2025-01-01\' AND created_at < \'2026-01-01\'\\n  GROUP BY month, repo_name\\n)\\nGROUP BY month\\nORDER BY month ASC"}', 'output': '{"type":"text","text":"Query execution failed: Received ClickHouse exception, code: 184, server response: Code: 184. DB::Exception: Aggregate function max(stars) AS stars is found inside another aggregate function in query. (ILLEGAL_AGGREGATION) (version 25.8.1.8513 (official build)) (for url https://sql-clickhouse.clickhouse.com:8443)","annotations":null,"meta":null}', 'mcp_data': {'server': 'ClickHouse SQL Playground'}}, 'error': None}

{'object': 'trace.span', 'id': 'span_cc38716cf5f4427783e27e37', 'trace_id': 'trace_c6a4645e18a94ba5bd0913f86ca54962', 'parent_id': 'span_f3f9621318ed44188b44bf88', 'started_at': '2025-10-24T13:28:49.436986+00:00', 'ended_at': '2025-10-24T13:29:05.725308+00:00', 'span_data': {'type': 'response', 'response_id': 'resp_03d650071a423c650068fb7f11a7348198a3ffd41e1c4a0ac1'}, 'error': None}
```

到目前为止一切顺利。我们一开始拿到一条 trace，随后是一串 span。这些 span 分别是：

1. 列出所有 MCP 工具
2. 调用 `run_select_query` 函数
3. LLM 返回的一次响应。

目前我们没在 response span 里抓到模型名，而这是一条很重要的信息。这个数据其实存在于 `span_data` 对象上，只是没有被导出。我们来改造 exporter，把模型名抓出来：

```python
class ClickHouseExporter(TracingExporter):
    def export(self, items: list) -> None:
        for item in items:
            if "Span" in type(item).__name__:
                span_data = {}
                if hasattr(item, "span_data") and item.span_data:
                    if hasattr(item.span_data, "export"):
                        span_data = item.span_data.export()

                    if hasattr(item.span_data, "response") and item.span_data.response:
                        if hasattr(item.span_data.response, "model"):
                            span_data["model"] = str(item.span_data.response.model)

                span_export = {**item.export(), "span_data": span_data}
                print(span_export)
            else:
                print(item.export())
```

再跑一次 agent，这次可以看到 response span 的 `span_data` 里带上了模型名：

```text
{'object': 'trace.span', 'id': 'span_ebd0502f02da4c099c7aff51', 'trace_id': 'trace_7b50bba9027f41c1b948fd24d7b7f3fe', 'parent_id': 'span_8a896ba19e1e422a8cf7200d', 'started_at': '2025-10-24T14:16:51.219051+00:00', 'ended_at': '2025-10-24T14:16:58.164456+00:00', 'span_data': {'type': 'response', 'response_id': 'resp_05fec3bb8d3e90250068fb8a5361148198b8fcf8d35f3ec646', 'model': 'gpt-5-mini-2025-08-07'}, 'error': None}
```

初始 exporter 的代码可以在 [agent_tracing_base.py](https://github.com/ClickHouse/examples/blob/main/ai/mcp/openai-agents/agent_tracing_base.py) 里找到。

## 把 OpenAI agents 的 tracing 数据导出到 ClickHouse

接下来我们需要把数据导入 ClickHouse。首先建一张使用与 OpenAI agents 框架相同字段的 ClickHouse 表：

```sql
CREATE TABLE agent_spans_raw
(
    `trace_id` String,
    `id` String,
    `parent_id` String,
    `started_at` String,
    `ended_at` String,
    `span_data` JSON,
    `error` String
)
ORDER BY (id, trace_id);
```

然后改造 exporter，初始化一个 ClickHouse 客户端并把数据插进去：

```python
import clickhouse_connect

class ClickHouseExporter(TracingExporter):
    def __init__(self):
        self.span_tbl = "agent_spans_raw"
        self.client = clickhouse_connect.get_client(
            host='localhost', port=8123,
            username="default", password=""
        )

    def export(self, items: list) -> None:
        spans = []
        for item in items:
            if "Span" in type(item).__name__:
                span_data = {}
                if hasattr(item, "span_data") and item.span_data:
                    if hasattr(item.span_data, "export"):
                        span_data = item.span_data.export()

                    if hasattr(item.span_data, "response") and item.span_data.response:
                        if hasattr(item.span_data.response, "model"):
                            span_data["model"] = str(item.span_data.response.model)

                span_export = {**item.export(), "span_data": span_data}

                # Only include columns that exist in agent_spans_raw table
                table_columns = {"trace_id", "id", "parent_id", "started_at", "ended_at", "span_data", "error"}
                filtered_span = {k: (v if v is not None else "") for k, v in span_export.items() if k in table_columns}

                spans.append(filtered_span)

       try:
            if spans:
                column_names = list(spans[0].keys())
                data = [[row[col] for col in column_names] for row in spans]
                self.client.insert(table=self.span_tbl, data=data, column_names=column_names)
        except Exception as e:
            print(f"[ClickHouseExporter] Error: {e}")
            import traceback
            traceback.print_exc()
```

完整代码可以在 ClickHouse examples 仓库的 [agent_tracing.py](https://github.com/ClickHouse/examples/blob/main/ai/mcp/openai-agents/agent_tracing.py) 里找到。
我们已经把 ClickHouse exporter 抽成了独立模块，可以在 [clickhouse_processor.py](https://github.com/ClickHouse/examples/blob/main/ai/mcp/openai-agents/clickhouse_processor.py) 看到。

再跑一次脚本，就能看到 ClickHouse 表被写入了数据：

```sql
SELECT *
FROM agent_spans_raw
LIMIT 3;
```

```text
Row 1:
──────
trace_id:   trace_b89379b2c3a64eb8a08f5f84ccc47ac3
id:         span_308bb0c0ae92404499142d23
parent_id:  span_7332b7e5c8984b6e9c4151b1
started_at: 2025-10-27T12:54:16.997495+00:00
ended_at:   2025-10-27T12:54:31.942834+00:00
span_data:  {"model":"gpt-5-mini-2025-08-07","response_id":"resp_0857b013cad9136f0068ff6b7b5178819993fc61e17d70d424","type":"response"}
error:

Row 2:
──────
trace_id:   trace_b89379b2c3a64eb8a08f5f84ccc47ac3
id:         span_34f7ffe500dd452595123b14
parent_id:  span_7332b7e5c8984b6e9c4151b1
started_at: 2025-10-27T12:54:34.868942+00:00
ended_at:   2025-10-27T12:54:34.868966+00:00
span_data:  {"result":["list_databases","list_tables","run_select_query"],"server":"ClickHouse SQL Playground","type":"mcp_tools"}
error:

Row 3:
──────
trace_id:   trace_b89379b2c3a64eb8a08f5f84ccc47ac3
id:         span_52a47cd0b8374f92b1c26437
parent_id:  span_7332b7e5c8984b6e9c4151b1
started_at: 2025-10-27T12:53:58.116785+00:00
ended_at:   2025-10-27T12:53:58.984619+00:00
span_data:  {"input":"{}","mcp_data":{"server":"ClickHouse SQL Playground"},"name":"list_databases","output":"{\"type\":\"text\",\"text\":\"[\\\"amazon\\\", \\\"bluesky\\\", \\\"country\\\", \\\"covid\\\", \\\"default\\\", \\\"dns\\\", \\\"environmental\\\", \\\"forex\\\", \\\"geo\\\", \\\"git\\\", \\\"github\\\", \\\"hackernews\\\", \\\"imdb\\\", \\\"logs\\\", \\\"metrica\\\", \\\"mgbench\\\", \\\"mta\\\", \\\"noaa\\\", \\\"nyc_taxi\\\", \\\"nypd\\\", \\\"ontime\\\", \\\"otel\\\", \\\"otel_clickpy\\\", \\\"otel_json\\\", \\\"otel_v2\\\", \\\"pypi\\\", \\\"random\\\", \\\"rubygems\\\", \\\"stackoverflow\\\", \\\"star_schema\\\", \\\"stock\\\", \\\"system\\\", \\\"tw_weather\\\", \\\"twitter\\\", \\\"uk\\\", \\\"wiki\\\", \\\"words\\\", \\\"youtube\\\"]\",\"annotations\":null,\"meta\":null}","type":"function"}
error:
```

每个 span 的类型可以从 `span_data.type` 读到。所以这三行分别是：一次 response、一次 MCP 工具列表、一次函数调用。对于函数调用，还能在 `span_data` 里看到这次调用的输入与输出。

## 在 HyperDX 中可视化 OpenAI agents 的 trace

我们当然可以继续用 SQL 探索数据，但还有一个叫 HyperDX 的可视化工具能让探索轻松很多。HyperDX 是专为探索与可视化可观测性数据打造的前端，和 OpenTelemetry、ClickHouse 一起构成了 [ClickStack](https://clickhouse.com/docs/use-cases/observability/clickstack/overview)。

HyperDX 可以配置成从任意字段名读取 trace 数据，但为了简单起见，我们直接建一张使用它默认字段名的表。HyperDX 期望的 trace [schema](https://clickhouse.com/docs/use-cases/observability/clickstack/ingesting-data/schemas) 如下：

```sql
CREATE TABLE otel_traces
(
   `Timestamp` DateTime64(9) CODEC(Delta(8), ZSTD(1)),
   `TraceId` String CODEC(ZSTD(1)),
   `SpanId` String CODEC(ZSTD(1)),
   `ParentSpanId` String CODEC(ZSTD(1)),
   `TraceState` String CODEC(ZSTD(1)),
   `SpanName` LowCardinality(String) CODEC(ZSTD(1)),
   `SpanKind` LowCardinality(String) CODEC(ZSTD(1)),
   `ServiceName` LowCardinality(String) CODEC(ZSTD(1)),
   `ResourceAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
   `ScopeName` String CODEC(ZSTD(1)),
   `ScopeVersion` String CODEC(ZSTD(1)),
   `SpanAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
   `Duration` UInt64 CODEC(ZSTD(1)),
   `StatusCode` LowCardinality(String) CODEC(ZSTD(1)),
   `StatusMessage` String CODEC(ZSTD(1)),
   `Events.Timestamp` Array(DateTime64(9)) CODEC(ZSTD(1)),
   `Events.Name` Array(LowCardinality(String)) CODEC(ZSTD(1)),
   `Events.Attributes` Array(Map(LowCardinality(String), String)) CODEC(ZSTD(1)),
   `Links.TraceId` Array(String) CODEC(ZSTD(1)),
   `Links.SpanId` Array(String) CODEC(ZSTD(1)),
   `Links.TraceState` Array(String) CODEC(ZSTD(1)),
   `Links.Attributes` Array(Map(LowCardinality(String), String)) CODEC(ZSTD(1)),
   INDEX idx_trace_id TraceId TYPE bloom_filter(0.001) GRANULARITY 1,
   INDEX idx_res_attr_key mapKeys(ResourceAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
   INDEX idx_res_attr_value mapValues(ResourceAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
   INDEX idx_span_attr_key mapKeys(SpanAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
   INDEX idx_span_attr_value mapValues(SpanAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
   INDEX idx_duration Duration TYPE minmax GRANULARITY 1
)
ENGINE = SharedMergeTree('/clickhouse/tables/{uuid}/{shard}', '{replica}')
PARTITION BY toDate(Timestamp)
ORDER BY (ServiceName, SpanName, toDateTime(Timestamp))
```

我们不会有那么多字段，所以只建一张包含以下 schema 的表：

```sql
CREATE TABLE agent_spans
(
    `Timestamp` DateTime64(9) CODEC(Delta(8), ZSTD(1)),
    `TraceId` String CODEC(ZSTD(1)),
    `SpanId` String CODEC(ZSTD(1)),
    `ParentSpanId` String CODEC(ZSTD(1)),
    `SpanName` LowCardinality(String) CODEC(ZSTD(1)),
    `SpanKind` LowCardinality(String) CODEC(ZSTD(1)),
    `ServiceName` LowCardinality(String) CODEC(ZSTD(1)),
    `SpanAttributes` JSON,
    `Duration` UInt64 CODEC(ZSTD(1)),
    `StatusCode` LowCardinality(String) CODEC(ZSTD(1)),
    INDEX idx_trace_id TraceId TYPE bloom_filter(0.001) GRANULARITY 1,
    INDEX idx_duration Duration TYPE minmax GRANULARITY 1
)
ENGINE = MergeTree
ORDER BY (ServiceName, SpanName, toDateTime(Timestamp));
```

接着我们建一个物化视图，每当有新行插入 `agent_spans_raw` 时，它就去读取并写入 `agent_spans` 表：

```sql
CREATE MATERIALIZED VIEW agent_spans_mv TO agent_spans AS
WITH clean_spans AS (
    select trace_id AS TraceId,
        id AS SpanId, parent_id AS ParentSpanId,
        span_data.type AS SpanName, 'agent' AS SpanKind,
        parseDateTime64BestEffort(started_at, 6) AS start,
        parseDateTime64BestEffort(ended_at, 6) AS end,
        (end-start)*1_000_000 AS Duration,
        started_at, 'ok' AS StatusCode,
        span_data AS SpanAttributes
    FROM agent_spans_raw
)
SELECT
  start AS `Timestamp`, TraceId, SpanId, ParentSpanId, SpanName,
  SpanKind, 'agent' AS ServiceName,
  SpanAttributes, Duration, StatusCode
FROM clean_spans;
```

确认这套能正常工作之后，我们甚至可以把 `agent_spans_raw` 换成 [Null 表引擎](https://clickhouse.com/docs/engines/table-engines/special/null)。用这个引擎时数据不会被持久化，但物化视图仍然会收到插入的行，并执行自己的 SQL 把行写进其他表。

```sql
CREATE TABLE agent_spans_raw
(
    `trace_id` String,
    `id` String,
    `parent_id` String,
    `started_at` String,
    `ended_at` String,
    `span_data` JSON,
    `error` String,
)
ENGINE = Null;
```

{{< figure src="/images/posts/clickhouse/blog-0878-tracing-openai-agents-clickstack/01-flow.svg" caption="整条链路：SDK 产生 span，自定义 exporter 攒批后写进 agent_spans_raw，物化视图在插入时把它摊平成 HyperDX 认识的 OTel 列，HyperDX 只读摊平后的 agent_spans。" >}}

> 💡 **译注**：为什么这里要多加一张 `agent_spans` 表加物化视图，而不是让 exporter 直接按 OTel 字段写？因为两边的「关注点」不一样。exporter 只应该负责「把 SDK 给的东西原样搬走」，它的字段结构由 OpenAI agents 的版本决定，随时可能变；而 HyperDX 的列名是一份稳定契约。中间隔一层物化视图，SDK 升级时只需要改视图里的映射 SQL（甚至只改 `span_data.type` 到 `SpanName` 这一行的取值逻辑），原始数据一行都不用重写，历史数据也不会因为字段改名而失效。把 `agent_spans_raw` 换成 `Null` 引擎正是这个思路的极致：原始表退化成纯粹的写入管道，不再占存储。

我们可以再跑一次脚本，然后查询 `agent_spans` 表：

```sql
SELECT *
FROM agent_spans
LIMIT 3;
```

```
Row 1:
──────
Timestamp:      2025-10-27 14:54:38.944627000
TraceId:        trace_193c3e161a8449859d4daf824d349f0f
SpanId:         span_ba4757335154405bb7484126
ParentSpanId:
SpanName:       mcp_tools
SpanKind:       agent
ServiceName:    agent
SpanAttributes: {"result":["list_databases","list_tables","run_select_query"],"server":"ClickHouse SQL Playground","type":"mcp_tools"}
Duration:       1095
StatusCode:     ok

Row 2:
──────
Timestamp:      2025-10-27 14:54:38.958115000
TraceId:        trace_193c3e161a8449859d4daf824d349f0f
SpanId:         span_1de3219725254881ad98578e
ParentSpanId:   span_93a5211e80a14d98ae944c90
SpanName:       response
SpanKind:       agent
ServiceName:    agent
SpanAttributes: {"model":"gpt-5-mini-2025-08-07","response_id":"resp_0b2f2bf21108efe60068ff799f47e8819580968609bb10ebea","type":"response"}
Duration:       3111783 -- 3.11 million
StatusCode:     ok

Row 3:
──────
Timestamp:      2025-10-27 14:54:42.070196000
TraceId:        trace_193c3e161a8449859d4daf824d349f0f
SpanId:         span_2991dc72622045ef8fd55988
ParentSpanId:   span_93a5211e80a14d98ae944c90
SpanName:       function
SpanKind:       agent
ServiceName:    agent
SpanAttributes: {"input":"{}","mcp_data":{"server":"ClickHouse SQL Playground"},"name":"list_databases","output":"{\"type\":\"text\",\"text\":\"[\\\"amazon\\\", \\\"bluesky\\\", \\\"country\\\", \\\"covid\\\", \\\"default\\\", \\\"dns\\\", \\\"environmental\\\", \\\"forex\\\", \\\"geo\\\", \\\"git\\\", \\\"github\\\", \\\"hackernews\\\", \\\"imdb\\\", \\\"logs\\\", \\\"metrica\\\", \\\"mgbench\\\", \\\"mta\\\", \\\"noaa\\\", \\\"nyc_taxi\\\", \\\"nypd\\\", \\\"ontime\\\", \\\"otel\\\", \\\"otel_clickpy\\\", \\\"otel_json\\\", \\\"otel_v2\\\", \\\"pypi\\\", \\\"random\\\", \\\"rubygems\\\", \\\"stackoverflow\\\", \\\"star_schema\\\", \\\"stock\\\", \\\"system\\\", \\\"tw_weather\\\", \\\"twitter\\\", \\\"uk\\\", \\\"wiki\\\", \\\"words\\\", \\\"youtube\\\"]\",\"annotations\":null,\"meta\":null}","type":"function"}
Duration:       910501
StatusCode:     ok
```

很好，全部跑通了。现在该在 HyperDX 里探索数据了。

HyperDX 有一个托管版本 [play.hyperdx.io](https://play.hyperdx.io/)，可以连到我们本地运行的 ClickHouse Server。

在浏览器里打开这个地址，会看到这个界面：

![Setting up a connection in HyperDX](https://clickhouse.com/uploads/2025_10_27_13_56_36_f5902ba6d9.png)

我本地用的是默认设置，所以不需要改动。你可以按需调整 host、username 和 password。

设置好之后，它会要求我们创建一个新的 source。我们把数据类型选为 `Trace`，然后填上必填字段：

![Setting up a data source in HyperDX](https://clickhouse.com/uploads/image7_49bd12b5c8.png)

![Setting up a data source in HyperDX](https://clickhouse.com/uploads/image3_91abe73f3a.png)

![Setting up a data source in HyperDX](https://clickhouse.com/uploads/image2_3f5d118e10.png)

完成这些之后，就可以开始探索数据了。下面的截图里能看到事件正被写入：

![A list of spans](https://clickhouse.com/uploads/image1_e28cf4bce4.png)

点开其中一条 trace，就能看到一连串不同的函数调用。

![A chain of spans](https://clickhouse.com/uploads/image4_a2fecc7662.png)

这里有大量函数调用，说明可能出了错——这个问题其实只需少数几条查询就能回答。我们点开其中一个函数看看：

![An individual span](https://clickhouse.com/uploads/image6_c515810594.png)


在「Span Attributes」下面，我们可以看到生成的查询没能执行成功。粗看一眼，最后一行那个 `ORDER BY` 似乎需要挪到 `LIMIT` 之前，查询才合法。agent 最终还是给出了一个有效查询，并正确回答了我们的问题。

我们也可以按返回的任意字段过滤要显示的 span。例如只显示 `SpanName = 'agent'` 的 span，跑几次 agent 之后会看到类似这样的结果：

![A series of calls to the agent](https://clickhouse.com/uploads/image5_9a3cc81066.png)

这个例子还能继续做很多事，但对这篇博客来说差不多够了！

## 结论

追踪 AI agent 的行为，为我们观察它如何推理、规划和行动提供了一扇有力的窗口，尤其是在指令模糊的时候。

在这次演练中，我们从构建一个查询 ClickHouse 的简单 OpenAI agent 出发，到给它的决策过程打点并导出详细 trace，最后在 HyperDX 里把这些 trace 可视化出来。
这条管线为 AI agent 提供了完整的可观测性栈——从 ClickHouse 里的原始执行数据，到 HyperDX 里丰富的交互式可视化。

这些洞察对调试、给模型做基准测试、以及理解不同框架与模型家族之间的推理行为差异都极有价值。
随着 AI 系统愈发复杂，可观测性对 AI agent 会变得像对微服务一样重要——而借助 ClickHouse，我们在这类分析上同时拿到了速度与可扩展性。

---

## 总结

- **给 agent 加可观测性，不需要动业务代码。** OpenAI agents SDK 的 trace/span 已经覆盖了 MCP 工具列表、函数调用、LLM 生成三类事件，挂一个自定义 `TracingExporter` 就能把它们全部导走，agent 本身一行不用改。
- **SDK 导出的字段不一定够用，要自己补。** response span 里没有模型名，得手动从 `span_data.response.model` 取值；不做这一步，后面就无法按模型维度对比不同 LLM 的表现。
- **原始表 + 物化视图是低成本的适配层。** 中间多一层视图，换来的是「SDK 字段漂移不影响下游」和「历史数据不用重写」；把原始表设成 `Null` 引擎后，它连存储都不占。
- **span 的时长分布本身就是线索。** 3.11 秒的 LLM 生成 span 与 1 毫秒量级的工具调用 span 放在同一棵调用树里，卡在哪一步一目了然。
- **这条链路的价值在于解释「为什么慢」，而不只是「慢了多少」。** 追踪数据显示 agent 生成了 `max(stars) AS stars` 这类非法聚合（`Code: 184 ILLEGAL_AGGREGATION`），靠反复重试才拿到正确答案——这正是模糊指令下模型行为差异的可观测证据。
