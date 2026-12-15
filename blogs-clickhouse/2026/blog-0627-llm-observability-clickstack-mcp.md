# 用 ClickStack、OpenTelemetry 和 MCP 做 LLM 可观测性

> 原文标题：LLM observability with ClickStack, OpenTelemetry, and MCP
> 原文链接：https://clickhouse.com/blog/llm-observability-clickstack-mcp
> 发布日期：2026-07-28

---

## 核心要点

- 用 OpenTelemetry 给 LibreChat（Node.js）和 ClickHouse MCP Server（Python）埋点，**几乎不改业务代码**：一个用 `opentelemetry-instrument` 启动，一个用 `opentelemetry-bootstrap` 装自动埋点。
- 三种信号走两条路：应用 trace 直接 OTLP 上报到 ClickStack；日志写本地文件后再由独立的 `filelog` collector 采集，指标用 Prometheus receiver 从 8000 端口抓。
- 每次用户提问都会生成独立的 `TraceId`，每次新建对话生成独立的 `conversationId`，日志里带上 `completionTokens`/`promptTokens`/`tokenCount`，于是「这次对话花了多少 token」变成一条 SQL。
- 口径校验很关键：用 ClickStack 算出的 218 输出 token + 790 输入 token，与 OpenAI 用量面板的 1008 总量完全对上，证明这条路采到的数字可信。
- 12 个 token 的简单 prompt 只触发 1 次 MCP 调用；「USD 与 GBP 什么关系」这类问题会触发多轮 SQL，此时 `has(LogAttributes, 'completionTokens')` 这类过滤是唯一实用的排查入口。

## 导读

LLM 应用的账单是按 token 计的，但多数团队对「哪次对话花了多少、哪个工具调用最贵」没有可见性。这篇文章给出一套可复现的最小方案：用 ClickStack 作为 OTLP 后端，用 HyperDX 做查询界面，给一个真实的 LLM 聊天前端 LibreChat 加埋点，再把 MCP server 的调用也纳入同一条链路。读完之后你能拿到完整的 Docker Compose 配置、知道每个 token 指标字段是怎么来的、以及为什么必须用 OpenAI 的用量面板对一次账。

---

[LLM 可观测性](https://clickhouse.com/engineering-resources/llm-observability)在过去两年里热度暴涨，围绕它的工具生态也在长成，帮开发者理解和优化 AI 驱动的应用。从 LangChain 内置的 ClickHouse 集成，到主流 AI 工具包对 OpenTelemetry 的原生支持，对模型行为、用量和成本的透明度的需求从未这么高过。

考虑到 ClickHouse 在[高性能 LLM 分析](https://clickhouse.com/blog/langchain-why-we-choose-clickhouse-to-power-langchain)上的口碑，以及[ClickStack 的发布](https://clickhouse.com/blog/clickstack-a-high-performance-oss-observability-stack-on-clickhouse)——一个建在 ClickHouse 之上的开源可观测性栈——我们想看看用 ClickStack 做 LLM 可观测性有多容易。

本文里，我们会走一遍给 LibreChat（一个还集成了 MCP server 的 LLM 聊天界面）加 OpenTelemetry 埋点的过程。目标：用最少的代码改动捕获有意义的 trace 和指标，并评估用 ClickStack 能把 LLM 应用的可观测性推到多远。

为什么这重要？在生产环境里，LLM 常常因 token 消耗带来可观成本。没有合适的可见性，团队就是在盲飞——无法评估用量模式、性能瓶颈或成本效益。可观测性不是「有更好」，而是管理成本、改善 UX、证明 ROI 的必需品。我们开始吧。

## 什么是 LibreChat？

![hello-librechat.gif](https://clickhouse.com/uploads/hello_librechat_c8da98b8f3.gif)

LibreChat 是一个 AI 聊天平台，把 OpenAI、Anthropic、Google 等厂商的模型汇聚进一个统一界面。它被设计成 ChatGPT 或 Claude Desktop 的强力开源替代，支持大量定制、插件集成和多语言访问。凭借熟悉的 UI 和模块化架构，LibreChat 让自托管、扩展和定制你的 AI 聊天体验变得容易。

## 什么是 MCP？

（原文此处嵌入了一段 YouTube 视频，链接为 <https://www.youtube.com/embed/y9biAm_Fkqw>。）

[MCP（Model Context Protocol）](https://clickhouse.com/docs/use-cases/AI/MCP)是一个正在成形的标准，用于把数据库、API 和工具这类第三方服务连接到语言模型。实现一个 MCP server，你就定义了自己的服务可以被 LLM 驱动的客户端如何使用。在另一侧，MCP 客户端——例如 Claude Desktop、ChatGPT 和 LibreChat——让这些模型能以结构化的方式与你的服务交互。

这个协议正快速成为 LLM 集成的默认选择，为服务访问提供了轻量、语言无关的接口。今年早些时候，我们推出了 mcp-clickhouse server，让任何 MCP 客户端都能无缝使用 ClickHouse。

MCP 的价值在于它解锁了什么。它让 LLM 不只是被动的应答者，而成为实时系统的主动接口。这意味着查询数据库、触发动作、以自然对话的流畅度把洞察呈现出来。在这些 agentic 工作流里，速度与交互性至关重要。ClickHouse 在这方面出类拔萃。它的低延迟分析引擎非常适合这样的场景：用户期待快速响应——不是几小时后，而是对话的下几秒。MCP 让这个连接成为可能。

在这个示例里，我们会把 ClickHouse MCP server 连到 LibreChat，但下面的埋点方式可以复现到任何 FastMCP 实现上（ClickHouse MCP 所基于的那个流行框架）。我们的 MCP server 则连接到 demo 环境 [sql.clickhouse.com](https://sql.clickhouse.com)，它有 35 个以上数据集可用来回答用户问题。

## 部署 LibreChat

LibreChat 提供了一个 [docker compose 文件](https://github.com/danny-avila/LibreChat/blob/main/docker-compose.yml)，方便把所有组件拉起来。这一节我们看如何扩展这个 docker compose 文件，给 LibreChat 和 ClickHouse MCP Server 加埋点。完整可运行的示例在这个 [Github 仓库](https://github.com/ClickHouse/examples/tree/main/clickstack/librechat-llm-observability)里。

## 用 ClickHouse MCP 配置 LibreChat

LibreChat 开箱支持 MCP，这份[文档](https://www.librechat.ai/docs/features/mcp#basic-configuration)用不同示例说明了如何集成 MCP server。本例里，我们把 ClickHouse MCP Server 作为一个独立服务部署，LibreChat 会用 [SSE 协议](https://en.wikipedia.org/wiki/Server-sent_events)连接它。

ClickHouse MCP Server 提供了[官方 Docker 镜像](https://hub.docker.com/r/mcp/clickhouse)，在部署里单独跑很方便。

下面这段展示了把 ClickHouse MCP server 作为独立服务部署所用的 Docker Compose 配置。它可以加到[开箱的 compose 文件](https://github.com/danny-avila/LibreChat/blob/main/docker-compose.yml)里。

```yaml
mcp-clickhouse:
    image: mcp/clickhouse
    container_name: mcp-clickhouse
    ports:
      - 8001:8000
    extra_hosts:
      - "host.docker.internal:host-gateway"
    environment:
      - CLICKHOUSE_HOST=sql-clickhouse.clickhouse.com
      - CLICKHOUSE_USER=demo
      - CLICKHOUSE_PASSWORD=
      - CLICKHOUSE_MCP_SERVER_TRANSPORT=sse
      - CLICKHOUSE_MCP_BIND_HOST=0.0.0.0
```

在 LibreChat 的配置文件 `librechat.yml` 里，MCP 客户端被设置为通过 SSE 连接 MCP server。

```yaml
 mcpServers:
  clickhouse-playground:
    type: sse
    url: http://host.docker.internal:8001/sse
```

## 部署 ClickStack

我们 LLM 可观测性方案的核心是 [ClickStack](https://clickhouse.com/docs/use-cases/observability/clickstack/overview)，也就是 ClickHouse 的可观测性栈。它由三个组件[组成](https://clickhouse.com/docs/use-cases/observability/clickstack/overview#components)：HyperDX UI、OpenTelemetry collector 和 ClickHouse（后者可以[单独部署和配置](https://clickhouse.com/docs/use-cases/observability/clickstack/deployment)）。本例中我们用了上手 ClickStack 最简单的方式——用 docker compose 做[一体化部署](https://clickhouse.com/docs/use-cases/observability/clickstack/deployment/all-in-one)。

跑下面这条命令就能在本地把 ClickStack 起来。

```bash
docker run -p 8080:8080 -p 4317:4317 -p 4318:4318 -p 9000:9000 docker.hyperdx.io/hyperdx/hyperdx-all-in-one
```

启动之后，你可以通过 <http://localhost:8080> 访问 HyperDX UI。首次访问需要[注册](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started#navigate-to-hyperdx-ui)。

作为 ClickStack 一部分部署的 OpenTelemetry collector 默认暴露 OTLP 端口，它需要一个安全摄入 API key。该 key 在启动时生成，可以从 HyperDX UI 的 Team Settings 菜单里[获取](https://clickhouse.com/docs/use-cases/observability/clickstack/production#secure-ingestion)。下文中我们把这个 API key 称为 `CLICKSTACK_API_KEY`。

![ingestion-api-key.gif](https://clickhouse.com/uploads/ingestion_api_key_8be85910d7.gif)

## 给 LibreChat 加埋点（Node.js）

LibreChat 是一个 Node.js 应用，前端用 React。ClickStack 提供了[简单的方法](https://clickhouse.com/docs/use-cases/observability/clickstack/sdks/nodejs)给 [Node.js](http://node.js) 应用加埋点，代码改动极小。

要引入额外的 [Node.js](http://node.js) 依赖，我们可以扩展 LibreChat 的 Docker 镜像。

```
# Use the existing image as base
FROM ghcr.io/danny-avila/librechat-dev:latest

# Optional: switch to root if needed to install globally
USER root

RUN apk add --no-cache git build-base python3-dev

# Install OpenTelemetry CLI
RUN npm install @hyperdx/node-opentelemetry

# Switch back to the node user if needed
USER node
EXPOSE 3080

# Replace CMD with OpenTelemetry-instrumented version
# Redirect stdout and stderr to a file
CMD sh -c "NODE_ENV=production \
  HDX_NODE_ADVANCED_NETWORK_CAPTURE=true \
  OTEL_EXPORTER_OTLP_ENDPOINT=$OTEL_EXPORTER_OTLP_ENDPOINT \
  HYPERDX_API_KEY=$CLICKSTACK_API_KEY \
  OTEL_SERVICE_NAME=librechat-api \
  npx opentelemetry-instrument api/server/index.js \
  >> /app/api/logs/console.log 2>&1"
```

用 `opentelemetry-instrument` 启动进程，就给 [Node.js](http://node.js) 进程启用了埋点，并把应用 trace 送到 ClickStack。注意我们把 `CLICKSTACK_API_KEY` 作为环境变量传入，用于向 ClickStack 部署的 OpenTelemetry collector 认证。

应用日志写到本地文件 `console.log`，由一个 OTel collector 采集，见「采集日志」一节。

> 注意我们把日志重定向到 `console.log`。虽然 LibreChat 提供了[内置日志](https://www.librechat.ai/docs/configuration/logging)，但它不支持结构化 JSON 输出，而结构化输出能简化 OTel collector 的处理。为解决这一点，我们把日志重定向到 console.log，并通过环境变量 [`CONSOLE_JSON=true` 和 `DEBUG_CONSOLE=true`](https://github.com/ClickHouse/examples/blob/96b55c02cf6c673b6700b5516717e4a2f09414e8/clickstack/librechat-llm-observability/docker-compose.yaml#L28) 把日志级别设为 debug 并使用结构化日志。

## 给 MCP 加埋点（Python）

ClickHouse MCP Server 是用 Python 构建的，所以我们可以用 [OpenTelemetry 的 Python 自动埋点](https://opentelemetry.io/docs/zero-code/python/)方式快速上手。

下面是 Docker 镜像文件如何扩展官方 ClickHouse MCP Docker 镜像。

```dockerfile
FROM mcp/clickhouse

RUN python3 -m pip install --no-cache-dir --break-system-packages \
   opentelemetry-distro
RUN python3 -m pip install --no-cache-dir --break-system-packages \
   opentelemetry-exporter-otlp

RUN opentelemetry-bootstrap -a install
# Fix issue with urllib3 and OpenTelemetry
RUN python3 -m pip uninstall -y pip_system_certs

RUN mkdir -p /app/logs

# Redirect stdout and stderr to a file
CMD sh -c "OTEL_EXPORTER_OTLP_HEADERS='authorization=$HYPERDX_API_KEY' opentelemetry-instrument python3 -m mcp_clickhouse.main >> /app/logs/mcp.log 2>&1"
```

写这篇博客时，ClickStack 提供的 [Python 埋点](https://clickhouse.com/docs/use-cases/observability/clickstack/sdks/python)有个问题。不过集成仍然可以用标准的 OpenTelemetry 埋点完成。关键要求是确保认证 API key 通过 `OTEL_EXPORTER_OTLP_HEADERS='authorization=$CLICKSTACK_API_KEY'` 包含在请求头里。

与 LibreChat 类似，应用日志写到本地文件，再用 OTel collector 采集，见「采集日志」一节。

## 采集日志与指标

现在应用已经在往本地文件写日志，我们另外部署一个独立的 OTel collector，放在自己的 Docker 容器里。一个共享卷同时挂到应用容器和这个 collector 容器上，让 collector 能用 [filelog receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver/filelogreceiver) 读日志文件。

这个 collector 与 ClickStack 自带的那个是分开的。我们用 OTLP 连接把它接到 ClickStack 的 collector 上。

LibreChat 还会在 8000 端口暴露指标。用 [Prometheus receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver/prometheusreceiver)，我们采集这些指标并转发到 ClickStack。

以下是我们的 OTel collector 完整配置：

```yaml
receivers:
  filelog:
    include:
      - /var/log/librechat/console.log
      - /var/log/librechat/mcp-clickhouse/mcp.log
    start_at: beginning
    operators:
      - type: json_parser
        id: parse_json_log
        on_error: send_quiet
        timestamp:
          parse_from: attributes.timestamp
          layout_type: gotime
          layout: '2006-01-02T15:04:05.000Z'
        severity:
          parse_from: attributes.level

      - type: trace_parser
        trace_id:
          parse_from: attributes.trace_id
        span_id:
          parse_from: attributes.span_id

      - type: move
        id: promote_message
        from: attributes.message
        to: body
        if: 'attributes.message != nil'
      - type: regex_parser
        id: extract_conversation_id
        # look in the body line for conversationId
        parse_from: body
        regex: "conversationId: (?P<conversationId>[0-9a-fA-F-]+)"
        on_error: send_quiet

  prometheus:
    config:
      scrape_configs:
        - job_name: 'librechat_metrics'
          scrape_interval: 15s
          static_configs:
            - targets: ['host.docker.internal:8000']

processors:
  transform:
    error_mode: ignore
    log_statements:
    - set(resource.attributes["service.name"], "librechat-api") where log.attributes["log.file.name"] == "console.log"
    - set(resource.attributes["service.name"], "mcp-clickhouse") where log.attributes["log.file.name"] == "mcp.log"
  resource:
    attributes:
      - key: service.name
        value: librechat-api
        action: upsert

exporters:
  otlp:
    endpoint: http://host.docker.internal:4317
    headers:
      authorization: ${CLICKSTACK_API_KEY}
    tls:
      insecure: true

service:
  pipelines:
    logs:
      receivers: [filelog]
      processors: [resource, transform]
      exporters: [otlp]
    metrics:
      receivers: [prometheus]
      processors: [resource]
      exporters: [otlp]
```

## 拼到一起

现在我们已经定制了 LibreChat 和 ClickHouse MCP Server 的 Docker 镜像，并且有一套用独立 OTel collector 服务采集日志的方案。最终采集架构如下：

![llm-blog-architecture.png](https://clickhouse.com/uploads/llm_blog_architecture_f46effffed.png)

我们可以通过扩展现有 LibreChat docker compose 文件把一切拼起来。带埋点的完整 docker compose 文件在[这里](https://github.com/ClickHouse/examples/blob/96b55c02cf6c673b6700b5516717e4a2f09414e8/clickstack/librechat-llm-observability/docker-compose.yaml)。

启动应用，只需跑 `docker compose up`。

LibreChat 跑起来后，可以通过 <http://localhost:3080> 访问。第一次打开需要创建账号。要确认一切按预期工作，选择与你提供的 API key 关联的 LLM 模型，然后在聊天栏下方的选项里选 ClickHouse MCP Server。

下面是 LibreChat 正确配置、可处理使用 MCP server 的 prompt 的截图。注意输入框下方列出的是我们的 MCP server。

![landing-page-librechat.png](https://clickhouse.com/uploads/landing_page_librechat_ee811e972f.png)

## 探索数据

应用跑起来并完成埋点之后，我们就可以开始检查可观测性数据，更好地理解 LibreChat、LLM 和 MCP Server 之间的交互。一个重点是想弄清 LLM 模型与 MCP server 通信的频率，以及这些交互用了多少 token。

> 有些 LLM 交互统计，例如对话数或已用 token，已经在 LibreChat 默认栈里的 [MongoDB 实例](https://www.librechat.ai/docs/user_guides/mongodb)中采集并存储了（其实我们可以用 [MongoDB 表函数](https://clickhouse.com/docs/sql-reference/table-functions/mongodb)从 ClickHouse 里读这份数据）。虽然这对监控 LibreChat 可能够用，但用 ClickStack 观察 LLM 应用的方式更灵活，并能支持大规模分析。它可以应用到任何 LLM 应用，无论是否集成了 MCP 工具。

### 简单 prompt

为确认 MCP server 正常工作、LLM 能与之交互，我们可以从一个简单 prompt 开始。

用下面这个 prompt 了解 ClickHouse playground 里有哪些数据库：

**「你有权访问哪些数据库？」**

![simple-prompt.gif](https://clickhouse.com/uploads/simple_prompt_2336c609c2.gif)

在 LibreChat 界面里，我们可以看到 MCP 工具只发了一次请求来获取数据库列表。

接下来进入 HyperDX UI 探索所捕获的数据。默认情况下，Logs 数据源会显示来自 LibreChat（`librechat-api`）和 ClickHouse MCP Server（`mcp-clickhouse`）的日志：

![landing-hyperdx.png](https://clickhouse.com/uploads/landing_hyperdx_c2ccdb6705.png)

为了找到交互的起点，我们用 prompt 文本做过滤。prompt 文本会自动作为名为 text 的日志属性记录在日志里。

我们可以用 SQL 语法加过滤：`LogAttributes['text'] LIKE '%What databases do you have access to%'`

我们还在结果表里加两列：`LogAttribute['text']` 用来显示 prompt，`TraceId` 用来隔离出完整的交互。注意每次与 LLM 的交互（即用户输入一个 prompt）都会生成一个 trace，并被分配唯一的 `TraceId` 值。

![filter-hyperdx.png](https://clickhouse.com/uploads/filter_hyperdx_bba887537d.png)

接着，我们按 `TraceId` 过滤。点一条日志，然后在 TraceId 字段旁选择 Add to Filter。

![simple-prompt-filter.gif](https://clickhouse.com/uploads/simple_prompt_filter_a0357864c8.gif)

在采集 LibreChat 日志的同时，我们还捕获了额外的元数据。把它们加到结果表里看看。

```
Timestamp,ServiceName,LogAttributes['conversationId'] AS cId, TraceId AS tId,LogAttributes['completionTokens'] as ct, LogAttributes['tokenCount'] as tc, LogAttributes['promptTokens']  as pt,LogAttributes['text'] as prompt, Body
```

有几个属性对我们的用例特别相关。下面是每个属性的简要说明。注意 token 相关的属性基于推断，因为我们没能找到每个属性的可靠文档。

  - **conversationId**：LibreChat 对话的 id。每次在 LibreChat 里发起新对话，都会为它生成一个新 id。
  - **TraceId**：每次用户在一个对话内发起新交互，都会生成一个新 trace。
  - **completionTokens**：LLM 作为响应产生的 token 数
  - **promptTokens**：LLM 作为 prompt 输入接收的 token 数
  - **tokenCount**：在这个上下文里，是作为用户 prompt 发送的 token 数
  - **text**：用户发送的实际 prompt 文本。

![hyperdx-trace-filter.png](https://clickhouse.com/uploads/hyperdx_trace_filter_62010e57cd.png)

用 TraceId 过滤日志之后，我们现在看到了完整交互。不过只有少数条目与 LLM 有关——即那些存在 `completionTokens` 或 `promptTokens` 的条目。

### 校验数据

为检查 token 计数是否准确，我们先跑一条 SQL 汇总这个对话的 `completionTokens` 和 `promptTokens`。然后把这个总数与 OpenAI 仪表盘显示的 token 用量对比。我们专门为这次对比创建了一个新的 API key。

下面是 OpenAI 用量仪表盘的截图。对那个特定 API Key，我们用了 1008 个 token，其中 790 个输入、218 个输出。

![openai-dashboard-usage.png](https://clickhouse.com/uploads/openai_dashboard_usage_3ed6185000.png)

现在把它和 ClickStack 里的计数对比。ClickHouse 完整的 SQL 支持能带来比典型可观测性工具深得多的分析。你可以直接在 ClickHouse 后端跑 SQL 计算精确计数、做丰富的分析——这就是[把所有东西都存成宽事件](https://clickhouse.com/blog/clickstack-a-high-performance-oss-observability-stack-on-clickhouse)的好处！

由于我们从 ClickStack Docker 镜像暴露了 9000 端口，我们应该能用 [clickhouse-client](https://clickhouse.com/docs/interfaces/cli) 直接连到这个 ClickHouse 实例。
我们来跑 SQL，汇总 id 为 `9a94bc9a-6e22-46d5-bffc-024cfc01223d` 的这次对话的 completion 与 prompt token 数：

```sql
SELECT
    LogAttributes['conversationId'] AS conversationId,
    LogAttributes['trace_id'] AS trace_id,
    sum(toUInt32OrZero(LogAttributes['completionTokens'])) AS completionTokens,
    sum(toUInt32OrZero(LogAttributes['tokenCount'])) AS tokenCount,
    sum(toUInt32OrZero(LogAttributes['promptTokens'])) AS promptTokens,
    anyIf(LogAttributes['text'], (LogAttributes['text']) != '') AS prompt
FROM otel_logs
WHERE conversationId = '9a94bc9a-6e22-46d5-bffc-024cfc01223d'
GROUP BY
    conversationId,
    trace_id
```

这条 SQL 返回：

| conversationId                        | trace_id                        | completionTokens | tokenCount | promptTokens | prompt                          |
|--------------------------------------|----------------------------------|------------------|------------|--------------|----------------------------------|
| 9a94bc9a-6e22-46d5-bffc-024cfc01223d | 1d036d310853b759470c42a4af61fbc0 | 218              | 12         | 790          | 你有权访问哪些数据库？ |

completionTokens 总数是 218，与 OpenAI 报告的输出 token 数一致。promptTokens 总数是 790，与报告的输入 token 数相符。

这给了我们一个合理的信心水平：通过 ClickStack 跟踪的 token 计数是准确的。

> 💡 **译注**：这一步「对账」比它看起来重要得多。LLM 的成本核算完全依赖 token 口径，而这个口径有三处常见偏差：一是 `tokenCount`（用户输入的原始 token）与 `promptTokens`（加上 system prompt、历史对话、工具定义之后实际送给模型的 token）**不是一回事**，两者混用会让成本算错；二是流式响应下 token 是分片累加的，重复写入会翻倍；三是多家 provider 对同一段文本的计数本就不同。所以文中用 OpenAI 官方用量面板作为基准来对齐，是唯一的可靠办法。另外注意 `toUInt32OrZero(...)` 的用法——日志属性是字符串，遇到缺失或脏值直接 `toUInt32` 会让整条查询报错，转成 0 才能做稳妥的 `sum`。

{{< figure src="/images/posts/clickhouse/blog-0627-llm-observability-clickstack-mcp/01-flow.svg" caption="采集拓扑：LibreChat 与 MCP server 各自通过 OTLP 或独立 filelog collector 上报；日志经共享卷读取、用 transform 处理器按文件名回填 service.name，最终统一落在 ClickStack 的 ClickHouse 表中。" >}}

### 跟踪一个更复杂的 prompt

我们用简单 prompt 验证了这套方法，现在换一个更接近真实用户提问的。

下一个实验，我们问这个 prompt：**「USD 与 GBP 之间是什么关系？」**

这一次，模型需要与 MCP server 大量往返——先探索数据看能否回答这个问题，然后跑多条 SQL 收集写出扎实回答所需的细节。

下面是 LibreChat 里该问题完整回复的截图，可以看到 MCP 工具被调用了多少次去查 ClickHouse 的数据。

![complex-prompt.png](https://clickhouse.com/uploads/complex_prompt_2f8067700d.png)

回到 HyperDX UI，看看这个问题产生的日志。日志条数可能有点多，我们过滤到只保留产生了 token 的日志——即要求日志属性中存在 `completionTokens` 或 `tokenCount` 字段。

```
has(LogAttributes, 'completionTokens') OR has(LogAttributes, 'tokenCount')
```

现在我们可以只跟踪 LLM 交互，以及作为输入传入的 token 数和返回的 token 数。

![hyperdx-trace-token-filter.png](https://clickhouse.com/uploads/hyperdx_trace_token_filter_bd1463c84d.png)

我们也可以探索 trace 来理解各组件之间的交互。点其中一条日志，切到 Trace 标签，向下滚到 `mcp-clickhouse` trace，就能看到对 ClickHouse 的调用。

![hyperdx-trace.png](https://clickhouse.com/uploads/hyperdx_trace_74f3ba7aa3.png)

最后，看看暴露给 ClickStack 的指标。这些由 [Prometheus exporter](https://github.com/virtUOS/librechat_exporter/) 提供，由我们的 [OTel collector](https://github.com/ClickHouse/examples/blob/96b55c02cf6c673b6700b5516717e4a2f09414e8/clickstack/librechat-llm-observability/otel-file-collector.yaml#L36) 采集。可用指标范围很广，完整列表见[这里](https://github.com/virtUOS/librechat_exporter/?tab=readme-ov-file#metrics)。

例如 `librechat_messages_total` 这个指标跟踪 LibreChat 上交换的消息总数，你可以把它显示在图表上。

![hyperdx-metric.png](https://clickhouse.com/uploads/hyperdx_metric_40a5f1bd58.png)

## 结语

LLM 可观测性在生产环境里至关重要，尤其是 agentic 应用和那些使用 MCP 工具的应用——它们与 LLM 的交互密度远高于典型聊天界面。监控性能、用量和成本，有助于在规模上保证可靠性与效率。ClickStack 让你定义阈值，并对高用量或异常尖峰[自动告警](https://clickhouse.com/docs/use-cases/observability/clickstack/alerts)，让团队在成本或延迟变成问题之前及时响应。

本文中，我们展示了如何用最少的配置用 ClickStack 达成这一点。这套设置易于复现，在真实环境中也能良好工作。由于它建在 ClickHouse 之上，可以扩展到处理海量日志、trace 和指标而不出现性能问题。

除了监控，团队还可以用这些数据和 HyperDX 对关键属性做告警——例如标记异常昂贵的交互、请求量激增，或预付费 token 额度即将超限。

为帮团队上手，我们在 GitHub 上分享了完整可运行的示例。它为给复杂的 LLM 工作流加上可观测性提供了一个扎实的起点，而不引入不必要的复杂度。

## 总结

- **两条采集路径要分清**：trace 由 SDK 直接 OTLP 上报；日志落在容器本地文件，靠独立 collector 的 `filelog` receiver 用共享卷读取。混在一起处理会让「日志延迟 5 秒」和「trace 实时」这两件事互相干扰。
- **`service.name` 得手工回填**：`filelog` 从两个文件读日志，OTel 无从知道哪条属于谁，示例用 `transform` processor 按 `log.file.name` 分别设置为 `librechat-api` 和 `mcp-clickhouse`——少了这一步，两种日志会在 UI 里糊成一团。
- **token 字段来自应用日志，不是 SDK 自动产生**：`completionTokens`、`promptTokens`、`tokenCount` 是 LibreChat 自己打的结构化字段，靠 `json_parser` 提升成属性。原文也坦承这三个字段的语义是基于推断，需要用自己的数据核对。
- **必须对一次账**：用 OpenAI 用量面板的 1008 总 token 与 ClickStack 算出的 790 + 218 对比，是确认口径正确的唯一办法；不对账就不知道自己在监控什么。
- **查询入口按字段有无来切**：复杂交互里日志量会爆炸，`has(LogAttributes, 'completionTokens')` 这种过滤把「LLM 真正工作的那些行」单独挑出来，是这套方案里最实用的一招。
- **别丢掉 SQL**：HyperDX 提供的是 UI，但底层是 ClickHouse 表，`sum(toUInt32OrZero(...))` 这类精确聚合仍然可以直接写，这是相比封闭式可观测性产品的关键差异。
