# LLM 应用与 Agent 的可观测性：OpenLIT SDK + VictoriaMetrics observability stack

> 原文标题：Observability for LLM Apps and Agents: OpenLIT SDK + VictoriaMetrics observability stack
> 原文链接：https://victoriametrics.com/blog/victoriametrics-openlit-agents-observability/
> 发布日期：2026-07-03

---


## 核心要点

- 对典型的 agent 工作负载，这会把 trace 量降低 80-95%，同时保留每一条有价值的 trace
- 2% 的 tool 错误率在 10 次 tool 调用上复合，会变成大得多的 workflow 失败率
- Anthropic 与 OpenAI 的 prompt caching 可以把成本削减 50-90%
- 每天 100 万次对话，每一个都会变成一条新的 time series
- tail sampling 策略保留 100% 昂贵的运行、100% 慢速运行（10s）、100% 出错的运行，以及 5% 廉价的 chat completion

## 导读

**摘要**：本文介绍如何用 OpenLIT、OpenTelemetry 与 VictoriaMetrics observability stack 构建自托管、厂商中立的 LLM 可观测性 pipeline。我们还会解释 OpenLIT SDK 如何用一行代码为 LLM 应用与 agent 插桩，然后通过 OTLP 把 metrics、logs 与 traces 送入 VictoriaMetrics、VictoriaLogs 与 VictoriaTraces。文中涵盖 LLM 可观测性工具的实用场景，包括 LLM tracing、token 用量跟踪、LLM 成本监控、AI prompt 监控、向量数据库可见性、tool-call 分析、告警规则，以及生产级 GenAI 可观测性的 high cardinality 控制。（全文分 11 个小节展开。）

---

本文由 [OpenLIT](http://openlit.io) 与 VictoriaMetrics 团队合作完成。OpenLIT 为 LLM 与 agent 带来
[OTel 原生插桩](http://github.com/openlit/openlit)，VictoriaMetrics 则为产生的 metrics、traces 与 logs 提供
存储与查询层。我们一起撰写本文，展示这两个项目如何组合成一条自托管可观测性 pipeline，并分享在这个过程中
对我们行之有效的模式与查询。

许多「用 OpenTelemetry 做 LLM 可观测性」的教程止步于单个 `chat.completions` span。这对 demo 够用，但一旦
一个 agent 展开成 30 次 tool call、两次 vector-DB 查询、三次 handoff，以及一段你需要归因的 90 秒尾延迟，
它就会留下空白。本文把 **OpenLIT SDK**（50+ 插桩、OTel GenAI 语义约定、一行代码）接入完整的
**VictoriaMetrics observability stack**，并给出能把 agent 遥测变成决策的查询示例。整条 pipeline 都是自托管、
厂商中立的：从「用户输入了一个问题」到「GPU SM utilization」，一条 trace 贯穿往返。

如果你喜欢边做边学，可以看 [VictoriaMetrics/ai-observability](https://github.com/VictoriaMetrics/ai-observability)
演示项目，其中包含用于监控 LLM 应用的 docker-compose manifest、告警规则与 Grafana dashboard。

本文是 [GPU 可观测性](https://victoriametrics.com/blog/victoriametrics-openlit-gpu-observability/) 的姊妹篇，后者讲的是
用 VictoriaMetrics observability stack 与 OpenLIT exporter 监控 GPU。

> 💡 **译注**：`OTel GenAI semantic conventions`（`gen_ai.*`）是 OpenTelemetry 为生成式 AI 场景定义的属性命名规范。它的作用不是「收集数据」，而是**统一 schema**——让 OpenAI、Anthropic、vLLM、LangGraph 这些完全不同的调用栈，产出的 span 具有相同的属性名（`gen_ai.operation.name`、`gen_ai.usage.input_tokens` 等）。没有它，你无法写出跨 provider 的通用查询；有了它，`sum by (gen_ai_request_model)` 这类聚合才有意义。

## 问题：多数 LLM 可观测性文章只讲一次 chat 调用

搜索「LLM observability OpenTelemetry」，你会得到一组似曾相识的文章：

- [OTel 博客：An Introduction to Observability for LLM-based applications](https://opentelemetry.io/blog/2024/llm-observability/)——
  一次 OpenAI 调用到 Jaeger。
- [Grafana Labs：A complete guide to LLM observability with OTel and Grafana Cloud](https://grafana.com/blog/a-complete-guide-to-llm-observability-with-opentelemetry-and-grafana-cloud/)——
  OpenLIT + Grafana Cloud，单次调用形态。
- [SigNoz：LangChain Observability with OpenTelemetry](https://signoz.io/blog/langchain-observability-with-opentelemetry/)——
  一个 trip-planner demo，单个 agent，没有告警。

与我们将要构建的方案最接近的，是 VictoriaMetrics 团队自己的文章——
[用 OpenTelemetry 与 VictoriaMetrics Stack 做 AI Agents 可观测性](https://victoriametrics.com/blog/ai-agents-observability/)。
它展示了如何用 OpenLIT、OpenLLMetry 与 OpenInference 为应用插桩，并涵盖一个基于 OpenAI 的示例应用。

而多数文章都没有涉及：

- **真实的 agent trace**，含 fan-out、tool call、handoff 与递归——而不是单个 `chat.completions` span。
- 把 **OTel GenAI 语义约定**解释成可以运行的查询——真正把 `invoke_workflow`、`invoke_agent`、
  `execute_tool` 映射到告警。
- **一条 trace** 横跨应用代码 → LLM provider → vector DB → GPU 主机上的 vLLM。很多方案把这四段当作
  四个独立的 dashboard，并排着看。
- 针对生产中真正会出问题之处的**告警规则**：成本失控、递归、限流风暴、agent 死循环、eval 分数回归。
- **完全自托管、OSS、厂商中立的 pipeline**，把数据面留在你自己掌控的基础设施上。像 Langfuse、Helicone、
  Arize、Datadog、LangSmith 这类托管方案，都会把一部分遥测路由经过它们自己的服务。

我们来填补这些空白。

## 技术栈

下图示意 VictoriaMetrics observability stack 中三类信号的写入与查询路径：

```
   应用 / Agent              Collector                 存储                    查询
┌──────────────────┐   ┌──────────────────┐   ┌─────────────────────┐   ┌──────────┐
│ OpenLIT SDK      │   │ OTel Collector   │   │ VictoriaMetrics     │◀──│ Grafana  │
│ （一行 init）    │──▶│                  │──▶│ /opentelemetry/v1/  │   │ VMUI     │
│ gen_ai.* 语义    │   │ attributes/metrics│   │   metrics           │   │ vmalert  │
│ 约定             │   │ tail_sampling    │   ├─────────────────────┤   └──────────┘
│                  │   │ batch            │   │ VictoriaTraces      │
│ metrics/logs/    │   │                  │──▶│ /opentelemetry/v1/  │
│ traces           │   │  3 条 pipeline   │   │   traces            │
└──────────────────┘   └──────────────────┘   ├─────────────────────┤
                                              │ VictoriaLogs        │
                                              │ /opentelemetry/v1/  │
                                              │   logs              │
                                              └─────────────────────┘
```

在代码之前，有三件事需要点明：

1. 三个存储层都是 OTLP 原生的。
   [VictoriaMetrics](https://docs.victoriametrics.com/victoriametrics/integrations/opentelemetry/)、
   [VictoriaTraces](https://docs.victoriametrics.com/victoriatraces/data-ingestion/opentelemetry/) 与
   [VictoriaLogs](https://docs.victoriametrics.com/victorialogs/data-ingestion/opentelemetry/) 都在
   `/opentelemetry/v1/{metrics,traces,logs}` 接受 OTLP/HTTP。一条 Collector pipeline、三个 exporter、零翻译层。
2. OpenLIT 是 OTel 原生的，不是一层包装。它输出官方的 `gen_ai.*` 语义约定，外加少量厂商扩展，用于规范尚未
   标准化的东西（例如以 USD 计的成本）。
3. 整个栈自托管运行，不依赖云账号、外部代理或 SaaS 数据面。

你可以在 [VictoriaMetrics/ai-observability](https://github.com/VictoriaMetrics/ai-observability) 找到整套栈的
可直接运行示例，以及一个可视化核心信号的 Grafana dashboard。按照
[Quick Start](https://github.com/VictoriaMetrics/ai-observability#quickstart) 即可上手。

## 一行代码为应用插桩

OpenLIT 的 SDK [自动插桩](https://github.com/openlit/openlit/tree/main/sdk/python/src/openlit/instrumentation)
50 多个库——LLM provider（OpenAI、Anthropic、Bedrock、Vertex AI、Mistral、Cohere、Groq、Together、vLLM、Ollama）、
agent 框架（LangGraph、CrewAI、AG2、Agno、Pydantic AI、OpenAI Agents SDK、Claude Agent SDK、Strands、Smolagents、
Google ADK、Letta、经 AG2 的 AutoGen）、vector DB（Pinecone、Chroma、Qdrant、Milvus、Astra）、浏览器/MCP 工具
（browser\_use、Crawl4AI、Firecrawl、MCP），以及 GPU/推理（vLLM、Transformers）。

Python：

```
import openlit

openlit.init(
    otlp_endpoint="http://otelcol:4318",
    application_name="openlit_demo",
    environment="prod",
    capture_message_content=True,
)
```

TypeScript：

```
import Openlit from "openlit";

Openlit.init({
    otlpEndpoint: "http://otelcol:4318",
    applicationName: "demo",
    environment: "prod",
});
```

现在，你原有的 CrewAI / LangGraph / OpenAI Agents 代码无需改动即可运行。每一次 LLM 调用、tool 调用、
vector 查询与 agent handoff 都会带着 OTel GenAI 属性进入 pipeline。

见[一个 Python 应用示例](https://github.com/VictoriaMetrics/ai-observability/blob/main/openlit-demo.py)，
它用 OpenLIT SDK 做了插桩。

## 「一行代码」究竟给了你什么

一次由 OpenLIT 插桩的 agent 运行，会产生形如下图的 trace 树（operation 名称与
[OTel GenAI agent semconv](https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-agent-spans/) 一致）：

```
invoke_workflow      crew_kickoff                                  18.4s   $0.42
├── invoke_agent     researcher_agent.execute_task                  9.1s   $0.21
│   ├── chat          openai gpt-4o                                 2.3s   $0.04
│   ├── execute_tool  pinecone.query  (k=10)                        0.18s
│   ├── execute_tool  firecrawl.scrape                              1.4s
│   ├── chat          openai gpt-4o                                 4.8s   $0.16
│   └── execute_tool  python_repl                                   0.3s
├── invoke_agent     critic_agent.execute_task                      4.2s   $0.13
│   └── chat          anthropic claude-3-5-sonnet                   4.1s   $0.13
└── invoke_agent     writer_agent.execute_task                      5.1s   $0.08
    └── chat          openai gpt-4o-mini                            4.9s   $0.08
```

每个 span 都携带：

- `gen_ai.operation.name`：`{invoke_workflow, invoke_agent, execute_tool, chat, embeddings, vectordb, retrieval, create_agent}`
- `gen_ai.provider.name`、`gen_ai.request.model`、`gen_ai.response.model`
- `gen_ai.usage.input_tokens`、`gen_ai.usage.output_tokens`、`gen_ai.usage.cache_read.input_tokens`
- `gen_ai.tool.name`、`gen_ai.tool.call.id`
- `gen_ai.agent.name`、`gen_ai.workflow.name`、`gen_ai.conversation.id`
- `gen_ai.usage.cost`（OpenLIT 扩展，以 USD 计）——由 SDK 在 init 时拉取的价格表换算而来
- 失败时的 `error.type`：`{rate_limited, timeout, authentication, server_error, ...}`

## 五个值得搭建的用例

请注意，建议把 metric 名称转换为 Prometheus 兼容的名称，这样查询会简单得多。在本例中，只需在 VictoriaMetrics
侧设置 `-opentelemetry.usePrometheusNaming`，它就会自动把 `gen_ai.usage.cost` 转换成
`gen_ai_usage_cost_USD_sum`。

### 1. 现在是谁在烧我的 OpenAI 预算？

OpenLIT 输出一个累积的成本计数器 `gen_ai_usage_cost_USD_sum`，按 provider、model 以及附加的 resource 属性
（`team`、`service.name`）切分。把它换算成每小时美元：

```
# Live $/hr per team
sum by (team) (
  increase(gen_ai_usage_cost_USD_sum[1h])
)

# Same number, sliced by provider and model
sum by (gen_ai_provider_name, gen_ai_request_model) (
  increase(gen_ai_usage_cost_USD_sum[1h])
)
```

在进程启动时设置 `OTEL_RESOURCE_ATTRIBUTES="team=<team_name>"`，即可把 `team` label 附加到发出的遥测上。

### 2. 我的 agent 是不是陷入死循环了？

agent 系统最常见的生产故障模式之一是递归——planner 因为 tool 的响应让它困惑而不断调用同一个 tool。
用每分钟执行的操作数来跟踪它：

```
# Tool calls per minute - anything > 100 is suspicious
increase(
  gen_ai_client_operation_duration_seconds_count[1m]
)
```

### 3. 哪个 tool 一直在失败，并把我的 p99 一起拖垮？

tool 的可靠性是 agent 延迟中的「暗物质」。2% 的 tool 错误率在 10 次 tool 调用上复合，会变成大得多的
workflow 失败率。

OpenLIT 把 tool 执行捕获为 `execute_tool` span，带有 `gen_ai.tool.name`、时长与错误状态等属性。
在 VictoriaTraces 中，你可以对这些 span 分组与过滤，从而识别出：

- 错误率最高的 tool
- 贡献延迟最多的 tool
- 反复在同一 tool 上失败的 workflow

Traces 可以通过 [VictoriaTraces 与 vmalert 的集成](https://docs.victoriametrics.com/victoriatraces/vmalert/)
转换成 metrics 或触发告警。例如，下面的 vmalert recording rule 会生成 tool 调用 p50 与 p99 延迟的 metric：

```
- record: tool:call_duration_seconds:record
  expr: '`span_attr:gen_ai.tool.name`: != "" | stats by(`span_attr:gen_ai.tool.name`) quantile(0.5, duration) p50, quantile(0.99, duration) p99'
```

### 4. 我的 prompt cache 真的在工作吗？

Anthropic 与 OpenAI 的 prompt caching 可以把成本削减 50-90%。许多团队开启一次之后就再没检查过它是否命中。
OpenLIT 会从 provider 的响应中传递 `gen_ai.usage.cache_read.input_tokens`：

```
# Cache hit rate as a fraction of input tokens
sum(rate(gen_ai_client_token_usage_sum{gen_ai_token_type="cache_read"}[5m]))
/
sum(rate(gen_ai_client_token_usage_sum{gen_ai_token_type="input"}[5m]))
```

如果这个比值一夜之间从 0.8 掉到 0.2，通常意味着有人改了 system prompt，破坏了 cache 前缀。这是一个真实的
生产告警。

### 5. 我们的模型回归真的上线了吗？

OpenLIT 的 evals 模块通过 OpenLIT 平台在服务端做幻觉、毒性与偏见的评分。设置 `collect_metrics=True` 后，
被插桩的应用还能把这些分数导出为 OpenTelemetry metrics。

```
# 7-day average hallucination score, per model
avg_over_time(
  gen_ai_evaluation_score{evaluator="hallucination"}[7d]
)
```

当 `claude-3-5-sonnet` 的平均值在一天内翻倍，要么上游模型变了，要么你的 retrieval 开始返回垃圾。无论如何，
你都希望在支持工单到来**之前**知道。Grafana Cloud 托管的
[AI Observability](https://grafana.com/docs/grafana-cloud/machine-learning/ai-observability/guides/evaluation/)
是目前少数把 eval 分数当作一等 metric 处理的工具之一，而它是 SaaS 产品。OpenLIT + VictoriaMetrics 的组合
给了你一个自托管的等价方案。

## 值得保留的告警规则

「延迟 > 1s 就告警」这类通用规则不太适合 LLM 工作负载，因为延迟随 prompt 长度变化极大。下面的规则对应的是
你真正可以采取的行动。

告警规则示例见 [rules/llm.yml](https://github.com/VictoriaMetrics/ai-observability/blob/main/rules/llm.yml)：

```
groups:
  - name: ai-health
    interval: 30s
    rules:
      - record: team:ai_usage_cost:1h
        expr: sum by (team) (increase(gen_ai_usage_cost_USD_sum[1h]))

      - alert: LLMCostRunaway
        expr: team:ai_usage_cost:1h > 100   # $100/hr, set per-team
        labels: { severity: critical, category: cost }
        annotations:
          summary: "Team {{ $labels.team }} burning ${{ $value | printf \"%.0f\" }}/hr"

      - alert: ProviderErrorSpike
        expr: |
          sum by (gen_ai_provider_name) (
            rate(gen_ai_client_operation_duration_seconds_count{error_type!=""}[5m])
          )
          /
          sum by (gen_ai_provider_name) (
            rate(gen_ai_client_operation_duration_seconds_count[5m])
          ) > 0.05
        for: 5m
        labels: { severity: warning, category: provider }

      - alert: RateLimitStorm
        expr: |
          sum by (gen_ai_provider_name) (
            rate(gen_ai_client_operation_duration_seconds_count{error_type="rate_limited"}[1m])
          ) > 10
        for: 2m

      - alert: TTFTRegression
        expr: |
          histogram_quantile(0.95, sum by (le, gen_ai_provider_name) (
            rate(gen_ai_server_time_to_first_token_seconds_bucket[10m])))
          /
          histogram_quantile(0.95, sum by (le, gen_ai_provider_name) (
            rate(gen_ai_server_time_to_first_token_seconds_bucket[10m] offset 1w)))
          > 1.5
        for: 30m
        annotations:
          summary: "{{ $labels.gen_ai_provider_name }} p95 TTFT 50%+ slower than last week"

  - name: agents
    rules:
      - alert: AgentInfiniteLoop
        expr: |
          sum by (gen_ai_workflow_name) (
            rate(gen_ai_client_operation_duration_seconds_count[5m])
          ) > 100
        for: 5m
        labels: { severity: warning, category: agent }
        annotations:
          summary: "Workflow {{ $labels.gen_ai_workflow_name }} >100 tool calls/sec - likely recursion"

      - alert: CacheHitRateDropped
        expr: |
          (sum(rate(gen_ai_client_token_usage_sum{gen_ai_token_type="cache_read"}[15m]))
           / sum(rate(gen_ai_client_token_usage_sum{gen_ai_token_type="input"}[15m])))
          < 0.3
        for: 30m
        labels: { severity: info, category: cost }

      - alert: HallucinationRateClimbing
        expr: |
          avg_over_time(gen_ai_evaluation_score{evaluator="hallucination"}[1h])
          >
          avg_over_time(gen_ai_evaluation_score{evaluator="hallucination"}[7d] offset 1d) * 1.5
        for: 1h
```

其中若干告警在托管的 LLM 可观测性工具上很难复现，因为它们往往不暴露底层 metric API，或单独计价。

## Cardinality：conversation-ID 陷阱

LLM 可观测性搭建中最大的单个错误，就是把 `gen_ai.conversation.id`、`gen_ai.response.id`、`user.id` 或
`gen_ai.tool.call.id` 放到 **metrics label** 上。每天 100 万次对话，每一个都会变成一条新的 time series。

规则：

- **Metrics label**：只用有界词表——`provider`、`model`、`operation`、`agent_name`、`workflow_name`、
  `tool_name`、`team`、`service`、`error_type`。它们的取值集合小且固定。
- **Span 属性/日志字段**：所有 high cardinality 的内容都放这里。你在 VictoriaTraces 里按 `conversation.id`
  查 trace，而不是去扫 metric series。

在 collector 层从 metrics pipeline 中抹掉 high cardinality key。
OpenTelemetry Collector 配置示例见
[otelcol.yaml](https://github.com/VictoriaMetrics/ai-observability/blob/main/otelcol.yaml)：

```
processors:
  attributes/metrics:
    actions:
      - { key: gen_ai.conversation.id, action: delete }
      - { key: gen_ai.response.id,     action: delete }
      - { key: gen_ai.tool.call.id,    action: delete }
      - { key: user.id,                action: delete }

  tail_sampling:
    decision_wait: 30s
    policies:
      - { name: errors,        type: status_code,        status_code: { status_codes: [ ERROR ] } }
      - { name: expensive,     type: numeric_attribute,  numeric_attribute: { key: gen_ai.usage.cost, min_value: 0.1, max_value: 1000000 } }
      - { name: slow-runs,     type: latency,            latency: { threshold_ms: 10000 } }
      - { name: cheap-sample,  type: probabilistic,      probabilistic: { sampling_percentage: 5 } }

  batch:
    send_batch_size: 10000
    timeout: 10s

exporters:
  otlp_http/vm-metrics: { metrics_endpoint: http://victoriametrics:8428/opentelemetry/v1/metrics }
  otlp_http/vm-logs: { logs_endpoint: http://victorialogs:9428/insert/opentelemetry/v1/logs }
  otlp_http/vm-traces: { traces_endpoint: http://victoriatraces:10428/insert/opentelemetry/v1/traces }

service:
  pipelines:
    metrics: { receivers: [ otlp ], processors: [ attributes/metrics, batch ], exporters: [ otlp_http/vm-metrics ] }
    logs: { receivers: [ otlp ], processors: [ batch ],                     exporters: [ otlp_http/vm-logs ] }
    traces: { receivers: [ otlp ], processors: [ tail_sampling, batch ],      exporters: [ otlp_http/vm-traces ] }
```

注意 metrics pipeline 中 `attributes/metrics` 会删除高基数属性，而 traces pipeline **不删**——这正是本节
规则在配置层的体现。

下图示意同一份遥测在 metrics 与 traces 两条路径上对高基数属性的不同处理：

```
                        ┌─────────────────────────────────────┐
   OpenLIT SDK          │  原始 span 属性                      │
   gen_ai.conversation.id│  conversation.id / response.id /    │
   gen_ai.tool.call.id  │  tool.call.id / user.id             │
   user.id              └──────────────┬──────────────────────┘
                                       │
                    ┌──────────────────┴───────────────────┐
                    ▼                                      ▼
        ┌───────────────────────┐              ┌───────────────────────┐
        │ metrics pipeline      │              │ traces pipeline       │
        │ attributes/metrics    │              │ （属性原样保留）      │
        │   → delete 高基数属性 │              │                       │
        └───────────┬───────────┘              └───────────┬───────────┘
                    ▼                                      ▼
        ┌───────────────────────┐              ┌───────────────────────┐
        │ VictoriaMetrics       │              │ VictoriaTraces        │
        │ label 有界 → series   │              │ 按 conversation.id    │
        │ 数量可控              │              │ 可精确检索            │
        └───────────────────────┘              └───────────────────────┘
             查询/告警用                           调查/归因用
```

tail sampling 策略保留 100% 昂贵的运行、100% 慢速运行（>10s）、100% 出错的运行，以及 5% 廉价的
chat completion。对典型的 agent 工作负载，这会把 trace 量降低 80-95%，同时保留每一条有价值的 trace。

## 一条命令运行整套栈

整套可观测性栈可以用单个 docker compose 文件轻松运行：

```
services:
  otelcol:
    image: otel/opentelemetry-collector-contrib:latest
    command: [ "--config=/etc/otelcol/config.yaml" ]
    volumes: [ "./otelcol.yaml:/etc/otelcol/config.yaml" ]
    ports: [ "4318:4318" ]

  victoriametrics:
    image: victoriametrics/victoria-metrics:latest
    command: [ "-opentelemetry.usePrometheusNaming", "-vmalert.proxyURL=http://vmalert:8880" ]
    ports: [ "8428:8428" ]
    volumes: [ "vm-data:/victoria-metrics-data" ]

  victoriatraces:
    image: victoriametrics/victoria-traces:latest
    ports: [ "10428:10428" ]
    volumes: [ "vt-data:/victoria-traces-data" ]

  victorialogs:
    image: victoriametrics/victoria-logs:latest
    ports: [ "9428:9428" ]
    volumes: [ "vl-data:/victoria-logs-data" ]

  grafana:
    image: grafana/grafana:latest
    ports: [ "3000:3000" ]
    environment:
      - GF_INSTALL_PLUGINS=victoriametrics-logs-datasource
    volumes:
      - grafanadata:/var/lib/grafana

volumes: { vm-data: { }, vt-data: { }, vl-data: { }, grafanadata: { } }
```

启动后，这套栈就准备好通过 `otelcol` 接收 metrics、logs 与 traces，并在 Grafana 中可视化（admin:admin）。

[VictoriaMetrics/ai-observability](https://github.com/VictoriaMetrics/ai-observability) 包含完整示例，
以及全部配置文件、Grafana dashboard、告警规则，和一个通过 OpenLIT SDK 产生遥测的 Python 应用。
见[如何运行](https://github.com/VictoriaMetrics/ai-observability#quickstart)。

下图示意 Grafana dashboard 同时展示 metrics、logs 与 traces 的示例：

```
   ┌───────────────────────────────────────────────────────────────┐
   │  Grafana — LLM Observability                                  │
   ├───────────────────────────────────────────────────────────────┤
   │  $/hr by team          │  tool call p99 by tool               │
   │  ▁▂▃▅▇▆▅▃ (line)       │  ▁▁▂▂▃▅▂▁ (bar)                      │
   ├────────────────────────┴──────────────────────────────────────┤
   │  cache hit rate        │  hallucination score (7d)            │
   │  ▇▇▇▆▆▅▅ (gauge)       │  ▂▂▂▂▃▃▇ (line)                      │
   ├───────────────────────────────────────────────────────────────┤
   │  Logs（VictoriaLogs datasource）：按 trace_id 关联的 prompt  │
   │  Traces（VictoriaTraces）：invoke_workflow → invoke_agent ... │
   └───────────────────────────────────────────────────────────────┘
```

## OpenLIT + VictoriaMetrics 与托管工具的对比

|  | Langfuse | Helicone | Arize Phoenix | Datadog LLM Obs | **OpenLIT + VictoriaMetrics** |
| --- | --- | --- | --- | --- | --- |
| OTel 原生写入 | ✅（兼容） | ❌（proxy） | ✅（OpenInference） | ❌（专有 SDK） | ✅（GenAI semconv） |
| 可自托管 | ✅ open-core | ❌ 仅 SaaS | ✅ | ❌ | ✅ 完全 OSS |
| Agent 框架覆盖 | 偏重 LangChain | 有限 | OpenInference 集合 | 增长中 | **50+，含 CrewAI、LangGraph、OpenAI Agents、Pydantic AI、Claude Agent SDK、Strands、Agno、Letta、MCP** |
| 一套栈内的 Traces + Metrics + Logs | UI 分离 | ❌ | ❌ | ✅（$$$） | ✅（VictoriaMetrics + VictoriaTraces + VictoriaLogs） |
| 查询语言 MetricsQL/PromQL | ❌（自有 DSL） | ❌ | ❌ | Datadog DSL | ✅ |
| 成本模型 | $0-$249/月 + 按量 | $0-$79/月 + 按量 | OSS + 付费 AX | $$$ 企业版 | OSS，你的基础设施 |
| 数据离开你的网络 | 可选 | 总是 | 可选 | 总是 | 从不 |

OpenLIT 之所以这样构建，是因为我们交流过的每个团队都已经在运行 OTel collector 与 Prometheus 兼容的 TSDB。
既然一行代码就能让 LLM 数据落到你已经在运维的系统里，为什么要再装一套并行的 agent 和并行的 UI？
对于只需要一个托管 dashboard 的三人创业团队，OTel 原生、自带后端的做法是合适的取舍吗？大概不是，
Langfuse Cloud 的免费额度在那里很合适。但对于无法把 prompt 发给第三方 SaaS 的受监管企业，
或者在共享基础设施上运行 200+ 服务的平台团队呢？我们认为是的。那么，你希望从 agent 可观测性中得到
哪些目前托管工具还没有暴露出来的东西？

## 什么时候该用这套方案

- **你已经在运行 OTel collector。** 加一行 `openlit.init()` 基本是零成本；而引入一个 SaaS proxy 要走采购流程。
- **你运维多 agent 或多框架应用。** 对 CrewAI + LangGraph + Pydantic AI + MCP tool 的组合，OTel GenAI
  semconv 是把它们统一起来的 schema，而 OpenLIT 原生就会说这门语言。
- **你在意成本归因。** 按团队、按 tenant、按 agent、按 tool、按模型的美元记账，需要一个你自己掌控的 TSDB。
  多数托管 LLM 工具在 UI 里给你看成本；能让你基于它告警的更少。
- **你要把 LLM 与基础设施关联起来。** 把它与
  [OpenLIT GPU collector](https://github.com/openlit/openlit/tree/main/opentelemetry-gpu-collector) 搭配，
  一条 trace 就能横跨你的应用、你的 vLLM 端点与 H100 的 SM utilization。
- **你想把 eval 信号变成告警。** 把 OpenLIT evals 模块的幻觉、毒性、偏见分数送入 vmalert，闭合离线测试集
  与生产现实之间的回路。
- **你在意成本效率与可扩展性。** 与 VictoriaMetrics observability stack 一起，每类信号都能以最简单的方式
  独立扩展，让长期维护轻松且可预测。

如果你只是在做单个 chatbot 的原型，只想要一个托管 dashboard，Langfuse Cloud 或 Helicone 能替你省掉
docker-compose。而一旦真实产品撞上真实故障模式，这套栈正是为「精致的托管 UI」与「因为 agent 卡在递归循环里
每小时烧 80 美元而把你叫醒的那条告警」之间的空白而构建的。

## 常见问题

**为什么不直接用 Langfuse / Helicone / LangSmith？** 哪个合适就用哪个——它们都是好产品。OpenLIT + VictoriaMetrics
的方案面向这样的团队：（a）已经在运行 OTel collector；（b）因合规需要自托管；或（c）希望 LLM 遥测与基础设施
metrics 在同一个后端，这样一条 MetricsQL 查询就能把「vLLM TTFT 尖峰」与「节点内存压力上升」关联起来。

**OpenLIT 与 OpenLLMetry / Traceloop 相比如何？** 两者都是 OTel 原生，都输出 GenAI 语义约定。OpenLIT 覆盖
更多 agent 框架（Claude Agent SDK、Strands、Agno、browser\_use、MCP、OpenAI Agents SDK、Pydantic AI、Letta），
并在同一 SDK 内自带 evals 与 guardrails。OpenLLMetry 更精简，SDK 与平台的分离更干净。两者与 VictoriaMetrics
栈的配合方式完全相同——按覆盖率与使用体验来选择。

**我需要 VictoriaTraces 与 VictoriaLogs 吗，还是可以用 Tempo / Loki？** Tempo 与 Loki 也能用。VictoriaMetrics
栈提供同一套运维模型——相同的配置模式、相同的查询语言家族、相同的升级路径。对已经在跑 Tempo/Loki 的团队，
唯一要换的就是 collector 配置里的 OTLP exporter 端点。

**这在 Kubernetes 里能用吗？** 可以。把 OTel collector 部署成 DaemonSet（每节点），再加一个 gateway Deployment
（用于 tail sampling）。OpenLIT SDK 会通过 OTel 的 `k8sattributes` processor 自动获取 `k8s.namespace.name`、
`k8s.pod.name` 与 `k8s.container.name`。vmagent、vmsingle、vmalert、VictoriaTraces 与 VictoriaLogs 都有官方
Helm chart。

**prompt/response 的取证捕获怎么办？** 在 `openlit.init()` 中设置 `capture_message_content=True`，prompt 与
completion 就会与 span 一起流入 VictoriaLogs。用 LogsQL 按 `trace_id` 查询，就能调出你在 dashboard 里找到的
任何 trace 背后的确切文本。在记录 prompt 内容属于合规违规的环境中请关闭它；如果你需要「捕获但脱敏」，
OpenLIT 也提供 PII 脱敏守卫。

---

## 总结

**关键结论**

- 对典型的 agent 工作负载，这会把 trace 量降低 80-95%，同时保留每一条有价值的 trace
- 2% 的 tool 错误率在 10 次 tool 调用上复合，会变成大得多的 workflow 失败率
- Anthropic 与 OpenAI 的 prompt caching 可以把成本削减 50-90%

**行文脉络**

- 问题：多数 LLM 可观测性文章只讲一次 chat 调用
- 技术栈
- 一行代码为应用插桩
- 「一行代码」究竟给了你什么
- 五个值得搭建的用例
- 值得保留的告警规则
- Cardinality：conversation-ID 陷阱
- 一条命令运行整套栈

*（本段由正文结构与核心要点自动整理。）*
