# 来自 OpenAI 的可观测性经验

> 原文标题：Observability Lessons From OpenAI
> 原文链接：https://victoriametrics.com/blog/observability-lessons-from-openai/
> 发布日期：2026-03-23

---


## 核心要点

- Metrics：curl -sG 'http://localhost:8428/api/v1/query?query=app_latency_ms_sum'
- Logs：curl -sG 'http://localhost:9428/select/logsql/query?query='
- Traces：curl -sG 'http://localhost:10428/select/jaeger/api/traces?service=otel-example'
- OpenAI 就是一个例子：他们内部开发已经做到「手写代码 0 行」
- 1. 启动可观测性栈： - docker compose up 2. 跑你的测试，或者启动你的应用

## 导读

写代码这件事，正在从熟悉的 IDE 迁往自主 AI agent 的领地。OpenAI 就是一个例子：他们内部开发已经做到「手写代码 0 行」。你可以在他们的工程博客里读到这套工作流：[Harness engineering: leveraging Codex in an agent-first world](https://openai.com/index/harness-engineering/)。（全文分 4 个小节展开。）

---

对我来说，OpenAI 这篇文章最核心的启示是：AI 把约束条件重新改写了。像 Codex 这样的 AI agent [可以在无人监督下连续运行数小时](https://metr.org/time-horizons/)，产码速度快到没有任何开发者或 QA 能跟上。人眼审查，如今成了瓶颈。

## 可观测性 harness

如果人类来不及审代码，那就得尽可能把测试与 QA 自动化。而这正是一套设计良好的 *harness* 要做的事。

> 💡 **译注**：harness 原意是「马具、挽具」，在软件工程里指包在某个核心组件外面、让它跑起来并跑得稳的那层「脚手架」——负责启动、传参、捕获输出、失败重试等。LLM 本身只会生成 token，agent 要能持续执行多步动作，全靠外面这层 harness 兜住。下文说的「给 harness 加上可观测性」，就是让这层脚手架在测试时顺带把 metrics、logs、traces 记下来，供 agent 自己查询。

在 AI agent 的语境下，harness 就是包裹在 LLM 外面、让它可用、可持久、能自主完成多步动作的所有「脚手架」。OpenAI 做的事，是在他们的 harness 上再叠加 VictoriaMetrics 可观测性栈，让 agent 能访问 metrics、logs 和 traces。

> OpenAI 面向内部开发的可观测性栈。
>
> Logs、metrics 和 traces 通过一个本地可观测性栈暴露给 Codex，该栈对每个 worktree 都是临时的。[…] agent 可以用 LogsQL 查询日志、用 PromQL 查询指标。有了这些上下文，像「确保服务启动在 800ms 内完成」或「这四条关键用户旅程中没有任何 span 超过两秒」这样的提示词才变得可执行。
> 来源：<https://openai.com/index/harness-engineering/>

也就是说，只要我们把可观测性基础设施提供出来，就能在测试期间记录 metrics、logs 和 traces，让 AI agent 自己跑基准测试、自己迭代改进。

## 用 VictoriaMetrics 做可观测性

我们不知道 OpenAI 具体是怎么给 Codex agent 实现可观测性的——文章里没有涉及那部分。不过，我们可以用 Docker 把本地开发的这套环境复现出来。

你需要的东西只有一个 Docker Compose 文件。可以拿 Alexander 在文章 [「AI Agents Observability with OpenTelemetry and the VictoriaMetrics Stack」](https://victoriametrics.com/blog/ai-agents-observability/index.html) 里用过的 `docker-compose.yml` 作为起点。

我这里只是把 volumes 删掉了，因为不需要持久化存储；容器一停，遥测数据就没了。

```
# docker-compose.yml

services:

  otel-collector:
    image: ghcr.io/open-telemetry/opentelemetry-collector-releases/opentelemetry-collector-contrib:0.133.0
    command: [ "--config=/etc/otel-collector-config.yml" ]
    ports: [ "4317:4317", "4318:4318" ]
    configs: [ { source: "otel-collector-config", target: "/etc/otel-collector-config.yml", mode: 0444 } ]

  victoriametrics:
    image: victoriametrics/victoria-metrics:v1.130.0
    ports: [ "8428:8428" ]
    command: [ "--storageDataPath=/storage", "--opentelemetry.usePrometheusNaming=true" ]

  victorialogs:
    image: victoriametrics/victoria-logs:v1.47.0
    ports: [ "9428:9428" ]
    command: [ "--storageDataPath=/vlogs" ]

  victoriatraces:
    image: victoriametrics/victoria-traces:v0.7.1
    ports: [ "10428:10428" ]
    command: [ "--storageDataPath=/vtraces", "--servicegraph.enableTask=true" ]

configs:
  otel-collector-config:
    content: |
      receivers:
        otlp:
          protocols:
            http:
              endpoint: "otel-collector:4318"
              cors:
                allowed_origins: [ "http://*", "https://*" ]
      exporters:
        otlphttp/victoriametrics:
          metrics_endpoint: "http://victoriametrics:8428/opentelemetry/v1/metrics"
          tls:
            insecure: true
        otlphttp/victorialogs:
          logs_endpoint: "http://victorialogs:9428/insert/opentelemetry/v1/logs"
          tls:
            insecure: true
        otlphttp/victoriatraces:
          traces_endpoint: "http://victoriatraces:10428/insert/opentelemetry/v1/traces"
          tls:
            insecure: true
      service:
        pipelines:
          traces: { receivers: [ otlp ], exporters: [ otlphttp/victoriatraces ] }
          metrics: { receivers: [ otlp ], exporters: [ otlphttp/victoriametrics ] }
          logs: { receivers: [ otlp ], exporters: [ otlphttp/victorialogs ] }
```

这里我们用了四个组件来做可观测性。首先，VictoriaMetrics、VictoriaLogs 和 VictoriaTraces 分别接收 metrics、logs 和 traces。然后用 OpenTelemetry 把每种 signal 路由到对应的目的地。

下图示意这四个组件如何串成一套本地可观测性栈：

```
    ┌────────────────────────────────────────────┐
    │ Codex agent（harness 层）                  │
    │ 写代码 → 跑测试 → 查遥测 → 决定下一步      │
    └────────────────────────────────────────────┘
                           │ OTLP
                           ▼
    ┌────────────────────────────────────────────┐
    │ otel-collector                             │
    │ gRPC :4317 / HTTP :4318                    │
    └────────────────────────────────────────────┘
                           │ 按 signal 分流
                           ▼
    ┌────────────────────────────────────────────┐
    │ VictoriaMetrics   :8428   ← metrics        │
    ├────────────────────────────────────────────┤
    │ VictoriaLogs      :9428   ← logs           │
    ├────────────────────────────────────────────┤
    │ VictoriaTraces    :10428  ← traces         │
    └────────────────────────────────────────────┘
```

## 由可观测性驱动的循环

VictoriaMetrics 可观测性栈就位之后，开发循环就变成了：

1. 启动可观测性栈：
   - `docker compose up`
2. 跑你的测试，或者启动你的应用。这里什么都能跑：单元测试、端到端测试、非功能测试、性能基准测试。任何你想量化的东西。
3. 跑完之后，从 API 把遥测数据取回来。例如：
   - Metrics：`curl -sG 'http://localhost:8428/api/v1/query?query=app_latency_ms_sum'`
   - Logs：`curl -sG 'http://localhost:9428/select/logsql/query?query=*'`
   - Traces：`curl -sG 'http://localhost:10428/select/jaeger/api/traces?service=otel-example'`
4. 停掉 VictoriaMetrics，同时抹掉已记录的数据：
   - `docker compose down -v`
5. 反复来：agent 用收集到的全部数据决定下一步做什么。

整套搭建你可以全权交给 AI agent 去做。对我来说，Codex 把一切都倒进了一个 JSON 文件，并把它当作下一轮迭代的上下文。它甚至会生成截图供人工审阅。

## 接下来

这套方案最妙的地方在于：应用上线时，你不需要把代码里的可观测性拆掉。你可以让所有 instrumentation 原样保留，只把 endpoint 改成生产可观测性栈的地址，于是你就有了已部署应用的可观测性。

把遥测数据加入 AI 上下文，会打开一些新的可能性，随便举几个：

- AI agent 可以把基准测试结果附到自己的 pull request 里
- 你可以在 CI 里跑测试、性能下降就失败，以此实现质量门禁
- 或者在测试结束后让 VictoriaMetrics 可观测性栈继续跑着，自己手动探索一番
- 又或者接入 [VictoriaMetrics MCP Server](https://github.com/VictoriaMetrics/mcp-victoriametrics)，走更 AI 原生的访问方式

如果你对可观测性和 AI 都感兴趣，这几篇文章值得一看：

- [AI Agents Observability with OpenTelemetry and the VictoriaMetrics Stack](https://victoriametrics.com/blog/ai-agents-observability/index.html)
- [Vibe coding tools observability with VictoriaMetrics Stack and OpenTelemetry](https://new.victoriametrics.com/blog/vibe-coding-observability/)
- 看看 VictoriaMetrics 的 [AI Tools](https://docs.victoriametrics.com/ai-tools/)

---

## 总结

**关键结论**

- Metrics：curl -sG 'http://localhost:8428/api/v1/query?query=app_latency_ms_sum'
- Logs：curl -sG 'http://localhost:9428/select/logsql/query?query='
- Traces：curl -sG 'http://localhost:10428/select/jaeger/api/traces?service=otel-example'

**行文脉络**

- 可观测性 harness
- 用 VictoriaMetrics 做可观测性
- 由可观测性驱动的循环
- 接下来

*（本段由正文结构与核心要点自动整理。）*
