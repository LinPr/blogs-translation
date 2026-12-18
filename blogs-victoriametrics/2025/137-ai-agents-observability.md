# 用 OpenTelemetry 与 VictoriaMetrics Stack 观测 AI Agent

> 原文标题：AI Agents Observability with OpenTelemetry and the VictoriaMetrics Stack
> 原文链接：https://victoriametrics.com/blog/ai-agents-observability/
> 发布日期：2025-11-07

---


## 核心要点

- 这是一个简单的 Python 脚本，每 10 秒用 OpenAI API 生成一个随机笑话
- 3. 把以下参数保存到 otel-collector-values.yaml 文件
- 5. 把以下参数保存到 grafana-values.yaml 文件
- OpenLLMetry 的 Python 实现通过 traceloop-sdk 包提供
- OpenLIT 的 Python 实现通过 openlit 包提供

## 导读

这是一个简单的 Python 脚本，每 10 秒用 OpenAI API 生成一个随机笑话；3. 把以下参数保存到 otel-collector-values.yaml 文件；5. 把以下参数保存到 grafana-values.yaml 文件。全文分 7 个小节展开。

---

## 引言

---

如今，AI agent 越来越流行，常常作为生产系统的一部分被部署。
然而，这种快速普及带来了独特的可观测性挑战，需要灵活的解决方案。

一方面，AI agent 从根本上说就像其他任何软件服务一样，会产生我们熟悉的经典可观测性信号：metrics、logs 与 traces。
另一方面，它们引入了一些重要的差异，使得 AI agent 的可观测性既充满挑战又非常有趣：

- **开发者体验的鸿沟**

  AI 热潮吸引了来自数据科学、研究与产品开发背景的人才。
  这些聪明人中有许多可能并没有丰富的软件工程经验，更不用说理解分布式系统可观测性的细微之处。很多 AI agent 甚至可以用 no-code 或 vibe coding 工具直接生成。
- **以交互为中心的架构**

  AI agent 的逻辑常常构成复杂的工作流：编排（orchestration）、思维链（chain of thought）、工具调用、记忆与向量数据库查询，以及与其他系统或模型的交互。
  大量交互、加上对速度与成本的强调，使得分布式追踪成为理解 agent「思考过程」的首要可观测性信号，而不是传统的 metrics 与 logs。
- **快速演进**

  AI agent 生态以前所未有的速度演进，新的模型、工具与框架每周甚至在每天出现。
  拥有能够快速适应这种变化速度的可观测性方案至关重要。
- **框架多样性**

  用于构建 AI agent 的框架与库在生态中爆炸式增长。
  但幸运的是，尽管工具繁多，它们操作的实体是相似的，并且在 agent 如何被编排、如何与 LLM、向量数据库和外部工具交互方面，遵循着惊人一致的模式与方法。

这正是标准化方案的完美场景——既强大又易于实施。这些因素的综合，使得 [**OpenTelemetry**](https://opentelemetry.io/) 自动插桩（auto-instrumentation）成为 AI agent 的理想方案。
它让开发者只需最少的代码改动，就能为 AI agent 快速添加全面的可观测性，而无需操心底层细节。

当它与 **VictoriaMetrics Stack**（**[VictoriaMetrics](https://docs.victoriametrics.com/victoriametrics/)** + **[VictoriaLogs](https://docs.victoriametrics.com/victorialogs/)** + **[VictoriaTraces](https://docs.victoriametrics.com/victoriatraces/)**）配合时，你就得到了一个完整的可观测性平台，擅长收集、存储和分析来自 AI agent 的所有信号——包括最近新增的 trace 支持。
它提供高性能、高成本效益的可观测性平台，与 OpenTelemetry 原生集成，并从中小项目一路扩展到超大规模部署。

结果是一个强大的组合：

- OpenTelemetry 把库中的实现细节抽象掉，只需几行配置代码；
- 而 VictoriaMetrics Stack 为可观测性提供出色的性能。

这种方式不仅能收集与分析信号，还能与其他工具与平台无缝集成，让你的可观测性基础设施更强大、更灵活。

下面我们来看看，如何在流行的框架与库中，用 OpenTelemetry 与 VictoriaMetrics Stack 快速开始收集 AI agent 的所有信号。

## 环境搭建

先看看整体是如何拼在一起的。

我们的可观测性架构很直接：

- **AI agents**

  我们那群已有的 AI agent，用各种技术构建。本文将介绍如何为它们启用自动插桩——只用几行代码就自动捕获可观测性信号。
  这种方式适用于任何服务，但本文只聚焦于 AI agent。
- **OpenTelemetry Collector**

  中心组件，接收来自所有 agent 的信号，做规范化与处理，然后转发到 VictoriaMetrics Stack。
- **VictoriaMetrics Stack**

  我们的一体化可观测性后端，负责存储与分析所有信号。它由以下部分组成：

  - **VictoriaMetrics**：存储与查询时间序列 metrics
  - **VictoriaLogs**：高效的日志存储与分析
  - **VictoriaTraces**：存储与探索分布式 traces
- **Grafana**

  在统一仪表盘中可视化所有可观测性信号。

[](https://victoriametrics.com/blog/ai-agents-observability/architecture.svg)

AI Agents 可观测性架构

下面是完整的数据通路示意：

```
   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
   │ AI agent A  │  │ AI agent B  │  │ AI agent C  │
   │ (OpenLLMetry│  │ (OpenInfer- │  │  (OpenLIT)  │
   │  / OpenLIT) │  │  ence)      │  │             │
   └──────┬──────┘  └──────┬──────┘  └──────┬──────┘
          │   OTLP/HTTP    │                │
          └────────────────┼────────────────┘
                           ▼
              ┌────────────────────────────┐
              │ OpenTelemetry Collector    │
              │  receiver: otlp (4318)     │
              │  pipelines:                │
              │    traces  → otlphttp      │
              │    metrics → otlphttp      │
              │    logs    → otlphttp      │
              └───┬──────────┬─────────┬───┘
                  │          │         │
        traces    │ metrics  │  logs   │
                  ▼          ▼         ▼
        ┌──────────────┐ ┌─────────┐ ┌──────────────┐
        │VictoriaTraces│ │Victoria-│ │ VictoriaLogs │
        │   :10428     │ │Metrics  │ │    :9428     │
        │              │ │ :8428   │ │              │
        └──────┬───────┘ └────┬────┘ └──────┬───────┘
               │              │             │
               └──────────────┼─────────────┘
                              ▼
                    ┌────────────────────┐
                    │     Grafana        │
                    │  :3000（统一视图） │
                    └────────────────────┘
```

现在来把它搭起来。

我们会介绍两种方式：

- [Docker Compose](#installation-with-docker-compose)
- [Helm Charts](#installation-with-helm)

用 Docker Compose 或 Helm，你都能在几分钟内把这整套 stack 跑起来。

本文只包含最小化的演示配置。真实生产环境还需要为 VictoriaMetrics Stack 各组件与 otel-collector 做额外配置。

### 用 Docker Compose 安装

把这段保存为 `docker-compose.yml`：

```
# docker-compose.yml

services:

  otel-collector:
    image: ghcr.io/open-telemetry/opentelemetry-collector-releases/opentelemetry-collector-contrib:0.133.0
    command: [ "--config=/etc/otel-collector-config.yml" ]
    ports: [ "4317:4317", "4318:4318" ]
    configs: [ { source: "otel-collector-config", target: "/etc/otel-collector-config.yml", mode: 0444 } ]

  victoriametrics:
    image: victoriametrics/victoria-metrics:v1.128.0
    ports: [ "8428:8428" ]
    command: [ "--storageDataPath=/storage", "--opentelemetry.usePrometheusNaming=true" ]
    volumes: [ "vmdata:/storage" ]

  victorialogs:
    image: victoriametrics/victoria-logs:v1.36.1
    ports: [ "9428:9428" ]
    command: [ "--storageDataPath=/vlogs" ]
    volumes: [ "vldata:/vlogs" ]

  victoriatraces:
    image: victoriametrics/victoria-traces:v0.4.0
    ports: [ "10428:10428" ]
    command: [ "--storageDataPath=/vtraces", "--servicegraph.enableTask=true" ]
    volumes: [ "vtdata:/vtraces" ]

  grafana:
    image: grafana/grafana:12.2.0
    ports: [ "3000:3000" ]
    volumes: [ "grdata:/var/lib/grafana" ]
    environment:
      - "GF_INSTALL_PLUGINS=victoriametrics-metrics-datasource,victoriametrics-logs-datasource"
    configs:
      - { source: "victoriametrics-datasource", target: "/etc/grafana/provisioning/datasources/victoriametrics.yml", mode: 0444 }
      - { source: "victoriatraces-datasource", target: "/etc/grafana/provisioning/datasources/victoriatraces.yml", mode: 0444 }
      - { source: "victorialogs-datasource", target: "/etc/grafana/provisioning/datasources/victorialogs.yml", mode: 0444 }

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
          endpoint: "http://victoriametrics:8428/opentelemetry"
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
  victoriametrics-datasource:
    content: |
      apiVersion: 1
      datasources:
        - name: VictoriaMetrics
          type: victoriametrics-metrics-datasource
          access: proxy
          url: http://victoriametrics:8428
          isDefault: true
  victorialogs-datasource:
    content: |
      apiVersion: 1
      datasources:
        - name: VictoriaLogs
          type: victoriametrics-logs-datasource
          access: proxy
          url: http://victorialogs:9428
  victoriatraces-datasource:
    content: |
      apiVersion: 1
      datasources:
        - name: VictoriaTraces
          type: jaeger
          access: proxy
          url: http://victoriatraces:10428/select/jaeger

volumes:
  vmdata: {}
  vldata: {}
  vtdata: {}
  grdata: {}
```

然后运行：

```
docker-compose -f docker-compose.yml up
```

### 用 Helm 安装

1. 添加 Helm 仓库：

```
helm repo add vm https://victoriametrics.github.io/helm-charts/
helm repo add open-telemetry https://open-telemetry.github.io/opentelemetry-helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
```

2. 安装 VictoriaMetrics Stack：

```
helm install vms vm/victoria-metrics-single \
  --create-namespace --namespace=monitoring-demo \
  --set "server.extraArgs.opentelemetry\.usePrometheusNaming=true"
helm install vts vm/victoria-traces-single \
  --create-namespace --namespace=monitoring-demo \
  --set "server.extraArgs.servicegraph\.enableTask=true"
helm install vls vm/victoria-logs-single \
  --create-namespace --namespace=monitoring-demo
```

3. 把以下参数保存到 `otel-collector-values.yaml` 文件：

```
# otel-collector-values.yaml

mode: "statefulset"
image:
  repository: "ghcr.io/open-telemetry/opentelemetry-collector-releases/opentelemetry-collector-k8s"
command:
  name: "otelcol-k8s"
config:
  extensions:
    health_check:
      endpoint: ${env:MY_POD_IP}:13133
  receivers:
    otlp:
      protocols:
        http:
          endpoint: ${env:MY_POD_IP}:4318
  exporters:
    otlphttp/victoriametrics:
      endpoint: "http://vms-victoria-metrics-single-server:8428/opentelemetry"
      tls:
        insecure: true
    otlphttp/victorialogs:
      logs_endpoint: "http://vls-victoria-logs-single-server:9428/insert/opentelemetry/v1/logs"
      tls:
        insecure: true
    otlphttp/victoriatraces:
      traces_endpoint: "http://vts-vt-single-server:10428/insert/opentelemetry/v1/traces"
      tls:
        insecure: true
  service:
    extensions:
      - health_check
    pipelines:
      traces: { receivers: [ otlp ], exporters: [ otlphttp/victoriatraces ] }
      metrics: { receivers: [ otlp ], exporters: [ otlphttp/victoriametrics ] }
      logs: { receivers: [ otlp ], exporters: [ otlphttp/victorialogs ] }
```

4. 安装 OpenTelemetry Collector 的 helm chart：

```
helm install otel-collector open-telemetry/opentelemetry-collector \
  --create-namespace --namespace=monitoring-demo \
  -f otel-collector-values.yaml
```

5. 把以下参数保存到 `grafana-values.yaml` 文件：

```
# grafana-values.yaml

plugins:
  - victoriametrics-metrics-datasource
  - victoriametrics-logs-datasource

datasources:
  datasources.yaml:
    apiVersion: 1
    datasources:
      - name: VictoriaMetrics
        type: victoriametrics-metrics-datasource
        access: proxy
        url: http://vms-victoria-metrics-single-server:8428
        isDefault: true
      - name: VictoriaLogs
        type: victoriametrics-logs-datasource
        access: proxy
        url: http://vls-victoria-logs-single-server:9428
      - name: VictoriaTraces
        type: jaeger
        access: proxy
        url: http://vts-vt-single-server:10428/select/jaeger
```

6. 安装 Grafana 的 helm chart：

```
helm install grafana grafana/grafana \
  --create-namespace --namespace=monitoring-demo \
  -f grafana-values.yaml
```

## AI Agent 库与框架概览

在深入插桩之前，先来看一下 AI agent 开发常用的框架与库。

我们把它们分为：

- [库与框架](#libraries-and-frameworks)
- [向量数据库](#vector-databases)
- [协议与标准](#protocols-and-standards)

### 库与框架

本文只聚焦 Python 生态。

- [OpenAI](https://github.com/openai/openai-python)
- [Anthropic SDK](https://github.com/anthropics/anthropic-sdk-python)
- [Google Vertex AI](https://github.com/googleapis/python-aiplatform)
- [LangChain](https://github.com/langchain-ai/langchain)
- [LangGraph](https://github.com/langchain-ai/langgraph)
- [CrewAI](https://github.com/crewAIInc/crewAI)
- [Ollama](https://github.com/ollama/ollama-python)
- [AutoGen](https://github.com/microsoft/autogen)
- [Pydantic AI](https://github.com/pydantic/pydantic-ai)
- [OpenAI Agents](https://github.com/openai/openai-agents-python)
- [HuggingFace Transformers](https://github.com/huggingface/transformers)
- [LlamaIndex](https://github.com/run-llama/llama_index)
- [Google GenAI SDK](https://github.com/googleapis/python-genai)
- [Haystack](https://github.com/deepset-ai/haystack)
- [AWS Bedrock](https://github.com/boto/boto3)
- [HuggingFace Smolagents](https://github.com/huggingface/smolagents)
- [Cohere](https://github.com/cohere-ai/cohere-python)
- [Google ADK](https://github.com/google/adk-python)
- [LiteLLM](https://github.com/BerriAI/litellm)
- [LangFlow](https://github.com/langflow-ai/langflow)
- [Groq SDK](https://github.com/groq/groq-python)
- [Replicate](https://github.com/replicate/replicate-python)
- [Agno](https://github.com/agno-agi/agno)
- [DSPy](https://github.com/stanfordnlp/dspy)
- [Mistral AI](https://github.com/mistralai/client-python)
- [Instructor](https://github.com/567-labs/instructor)
- [Together AI](https://github.com/togethercomputer/together-python)
- [BeeAI](https://github.com/i-am-bee/beeai-framework/tree/main/python)
- [AG2](https://github.com/ag2ai/ag2)
- [Dynamiq](https://github.com/dynamiq-ai/dynamiq)
- [Mem0](https://github.com/mem0ai/mem0)
- [Letta](https://github.com/letta-ai/letta)
- [Portkey AI](https://github.com/Portkey-AI/portkey-python-sdk)
- [Guardrails AI](https://github.com/guardrails-ai/guardrails)
- [A21](https://github.com/AI21Labs/ai21-python)
- [AssemblyAI](https://github.com/AssemblyAI/assemblyai-python-sdk)
- [Browser Use](https://github.com/browser-use/browser-use)
- [Crawl4AI](https://github.com/unclecode/crawl4ai)
- [ElevenLabs](https://github.com/elevenlabs/elevenlabs-python)
- [FireCrawl](https://github.com/firecrawl/firecrawl/tree/main/apps/python-sdk)
- [GPT4All](https://github.com/nomic-ai/gpt4all/tree/main/gpt4all-bindings/python)
- [Julep](https://github.com/julep-ai/julep)
- [vLLM](https://github.com/vllm-project/vllm)
- [SwarmZero](https://github.com/swarmzero/swarmzero)

### 向量数据库

AI agent 常常需要与向量数据库集成，用于语义搜索与 RAG（Retrieval-Augmented Generation）：

- [Chroma](https://www.trychroma.com/)
- [Pinecone](https://www.pinecone.io/)
- [Qdrant](https://qdrant.tech/)
- [Weaviate](https://weaviate.io/)
- [Milvus](https://milvus.io/)
- [Marqo](https://marqo.ai/)
- [LanceDB](https://lancedb.com/)
- [AstraDB](https://docs.datastax.com/en/astra-db-serverless/index.html)

### 协议与标准

为避免这份清单继续变长，我只提最重要的两项：

- [OpenTelemetry semantic conventions](https://opentelemetry.io/docs/specs/semconv/) —— 一组通用的（语义）属性，在收集、产生与消费可观测性数据时为其赋予含义。
- [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) —— 一个有前景的 AI agent 互操作标准。你可以在我们的视频中了解 MCP 在可观测性场景下的用法：[How to Use an AI Assistant with Your Monitoring System – VictoriaMetrics MCP Server](https://www.youtube.com/watch?v=1k7xgbRi1k0)。

> 💡 **译注**：Semantic Conventions（SemConv）在这里是关键。所谓「自动插桩能跨框架一致」，本质上靠的是各库都遵循同一套 GenAI SemConv 属性名（例如 `gen_ai.system`、`gen_ai.request.model`、`gen_ai.usage.input_tokens`）。属性名统一后，仪表盘与查询才能在不同 LLM 提供方之间复用。

## OpenTelemetry 自动插桩

这份清单相当可观——需要被插桩的库、框架与交互非常多。
逐一覆盖会让本文变得极为冗长。

幸运的是，有一种方式只用几行代码就能覆盖所有这类库与框架——存在能一次性覆盖其中大部分的自动插桩项目。

几个优秀的开源项目为流行的 AI 库与框架提供了基于 OpenTelemetry 的自动插桩：

1. **[OpenLLMetry](https://github.com/traceloop/openllmetry)**
2. **[OpenInference](https://github.com/Arize-ai/openinference)**
3. **[OpenLIT](https://github.com/openlit/openlit)**

这些项目遵循 [OpenTelemetry Semantic Conventions](https://opentelemetry.io/docs/specs/semconv/)，特别是 [Semantic Conventions for Generative AI Systems](https://opentelemetry.io/docs/specs/semconv/gen-ai/)。
这种标准化保证了不同库之间的数据格式一致，从而简化分析、可视化与仪表盘复用。

这些库与 OpenTelemetry 集成，按 AI 语义约定发出 traces/logs/metrics，并能在 LangChain、OpenAI、Anthropic、Vertex AI 等框架上工作。

下面看看这些库在生态覆盖面上的对比。

### 特性支持对比

虽然这些库都很优秀，但它们对庞大 AI 生态的覆盖各有不同。以下是撰写时的对比分析。

**免责声明：这个生态变化极快！请始终查阅官方文档获取最新的支持情况。**

以下是三个主要插桩工具的特性支持对比。

#### 库

| Library | OpenLLMetry | OpenInference | OpenLIT |
| --- | --- | --- | --- |
| OpenAI | ✅ | ✅ | ✅ |
| Anthropic SDK | ✅ | ✅ | ✅ |
| Google Vertex AI | ✅ | ✅ | ✅ |
| Ollama | ✅ | ❌ | ✅ |
| AutoGen | ❌ | ✅ | ❌ |
| Pydantic AI | ❌ | ✅ | ✅ |
| HuggingFace Transformers | ✅ | ❌ | ✅ |
| Google GenAI SDK | ✅ | ✅ | ❌ |
| AWS Bedrock | ✅ | ✅ | ✅ |
| HuggingFace Smolagents | ❌ | ✅ | ❌ |
| Cohere | ✅ | ❌ | ✅ |
| Google ADK | ❌ | ✅ | ❌ |
| Groq SDK | ✅ | ✅ | ✅ |
| Replicate | ✅ | ❌ | ❌ |
| Agno | ❌ | ✅ | ✅ |
| Mistral AI | ✅ | ✅ | ✅ |
| Instructor | ❌ | ✅ | ❌ |
| Together AI | ✅ | ❌ | ✅ |
| BeeAI | ❌ | ✅ | ❌ |
| Portkey AI | ❌ | ✅ | ❌ |
| A21 | ❌ | ❌ | ✅ |
| AssemblyAI | ❌ | ❌ | ✅ |
| Browser Use | ❌ | ❌ | ✅ |
| ElevenLabs | ❌ | ❌ | ✅ |
| GPT4All | ❌ | ❌ | ✅ |
| vLLM | ❌ | ❌ | ✅ |

#### 框架

| Framework | OpenLLMetry | OpenInference | OpenLIT |
| --- | --- | --- | --- |
| LangChain | ✅ | ✅ | ✅ |
| LangGraph | ✅ | ❌ | ❌ |
| LlamaIndex | ✅ | ✅ | ✅ |
| Haystack | ✅ | ✅ | ✅ |
| LiteLLM | ✅ | ✅ | ✅ |
| CrewAI | ✅ | ✅ | ✅ |
| OpenAI Agents | ✅ | ✅ | ✅ |
| LangFlow | ✅ | ❌ | ❌ |
| Guardrails AI | ❌ | ✅ | ✅ |
| DSPy | ❌ | ✅ | ✅ |
| AG2 | ❌ | ❌ | ✅ |
| Dynamiq | ❌ | ❌ | ✅ |
| Mem0 | ❌ | ❌ | ✅ |
| Julep | ❌ | ❌ | ✅ |
| Crawl4AI | ❌ | ❌ | ✅ |
| FireCrawl | ❌ | ❌ | ✅ |
| Letta | ❌ | ❌ | ✅ |
| SwarmZero | ❌ | ❌ | ✅ |

#### 向量数据库

| Database | OpenLLMetry | OpenInference | OpenLIT |
| --- | --- | --- | --- |
| Chroma | ✅ | ❌ | ✅ |
| Pinecone | ✅ | ❌ | ✅ |
| Qdrant | ✅ | ❌ | ✅ |
| Weaviate | ✅ | ❌ | ❌ |
| Milvus | ✅ | ❌ | ✅ |
| Marqo | ✅ | ❌ | ❌ |
| LanceDB | ✅ | ❌ | ❌ |
| AstraDB | ❌ | ❌ | ✅ |

#### 协议与标准

| Protocol/Standard | OpenLLMetry | OpenInference | OpenLIT |
| --- | --- | --- | --- |
| Model Context Protocol (MCP) | ✅ | ✅ | ✅ |
| OpenTelemetry Semantic Conventions | ✅ | ✅ | ✅ |

#### 语言

| Language | OpenLLMetry | OpenInference | OpenLIT |
| --- | --- | --- | --- |
| Python | ✅ | ✅ | ✅ |
| JS | ✅ | ✅ | ✅ |
| Go | ✅ | ❌ | ❌ |
| Ruby | ✅ | ❌ | ❌ |
| Java | ❌ | ✅ | ❌ |

#### 信号

| Language | OpenLLMetry | OpenInference | OpenLIT |
| --- | --- | --- | --- |
| Traces | ✅ | ✅ | ✅ |
| Metrics | ✅ | ❌ | ✅ |
| Logs | ✅ | ❌ | ❌ |

## 为 AI Agent 插桩

下面看看如何用这三个主流自动插桩库为 AI agent 插桩。

它们都聚焦于捕获对 agent 有意义的语义信息：prompt/response 内容、token 计数、模型元数据、成本属性，以及相关的 tool span——无需团队手工实现。

接下来的小节中，我们会用一个基于 OpenAI 的简单 Python LLM 应用来演示一切：

```
import logging
import os
from time import sleep

from openai import OpenAI

client = OpenAI(
    api_key=os.environ.get("OPENAI_API_KEY"),
    base_url=os.environ.get("OPENAI_BASE_URL"),
)

def get_random_joke():
    completion = client.chat.completions.create(
        model=os.environ.get("OPENAI_MODEL"),
        messages=[
            { "role": "system", "content": "You are a stand up comedian" },
            { "role": "user", "content": "Tell me a random joke" },
        ],
    )
    return completion.choices[0].message.content

if __name__ == "__main__":
    while True:
        joke = get_random_joke()
        logging.info(f'\n---\n{joke}\n---\n')
        sleep(10)
```

这是一个简单的 Python 脚本，每 10 秒用 OpenAI API 生成一个随机笑话。

### 使用 OpenLLMetry

从 [OpenLLMetry](https://github.com/traceloop/openllmetry) 开始。

[OpenLLMetry](https://github.com/traceloop/openllmetry) 是一个开源库，帮你轻松开始监控与调试 AI 应用。
由于构建在 OpenTelemetry 之上，插桩以非侵入（non-intrusive）的方式工作。

它支持收集全部三种基础可观测性信号：traces、metrics 与 logs（默认关闭，但只需一个参数即可开启），并封装了大量面向 LLM 提供方、向量数据库、编排器与 agent 框架的 OpenTelemetry instrumentation。

OpenLLMetry 的 Python 实现通过 `traceloop-sdk` 包提供。

可以用 pip 安装：

```
pip install traceloop-sdk
```

在应用中，按下面的方式初始化 Traceloop（OpenLLMetry）tracer
（相比原始代码只新增了高亮的两行）：

```
import logging
import os
from time import sleep

from openai import OpenAI

from traceloop.sdk import Traceloop
Traceloop.init(app_name="random_joke_generator")

# ... the rest of the code is the same ...
```

该库还允许你在自动插桩创建的 span 之外，用自己的 span 丰富代码。
可以用[专用装饰器](https://traceloop.com/docs/openllmetry/tracing/annotations)（`workflow`、`task`、`agent`、`tool`）实现，例如：

```
import logging
import os
from time import sleep

from openai import OpenAI

from traceloop.sdk import Traceloop
from traceloop.sdk.decorators import workflow

Traceloop.init(app_name="random_joke_generator")

client = OpenAI(
    api_key=os.environ.get("OPENAI_API_KEY"),
    base_url=os.environ.get("OPENAI_BASE_URL"),
)

@workflow("generate_joke")
def print_random_joke():
# ... the rest of the code is the same ...
```

为代码添加自动插桩之后，要把数据发送到 OpenTelemetry Collector，需要在启动应用时设置以下环境变量：

```
# Enable sending of logs to the OpenTelemetry collector:
export TRACELOOP_LOGGING_ENABLED=true

# URL to the OpenTelemetry collector:
export TRACELOOP_BASE_URL="http://otel-collector-opentelemetry-collector.monitoring-demo.svc.cluster.local:4318"

# OpenLLMetry collects anonymous usage information by default, you can opt out of telemetry by setting: 
export TRACELOOP_TELEMETRY=false
```

配置完成后，你的应用现在会发送 traces、metrics 与 logs，你可以[在 Grafana 中查看](#visualization)。

除了 [Python](https://github.com/traceloop/openllmetry) 与 [JavaScript](https://github.com/traceloop/openllmetry-js) 版本，该库还支持 [Go](https://github.com/traceloop/go-openllmetry) 与 [Ruby](https://github.com/traceloop/openllmetry-ruby)（beta）。

### 使用 OpenInference

来试试下一个库：[OpenInference](https://github.com/Arize-ai/openinference)。

它是一组约定与插件，作为 OpenTelemetry 的补充，用于为 AI 应用启用追踪。

它旨在提供对「LLM 是如何被调用」的可见性，并捕获更广泛的应用上下文——包括从向量存储取数据，或使用搜索引擎与 API 这类外部工具的行为。
该库与传输方式、文件格式无关，设计上与其他规范（如 JSON、ProtoBuf、DataFrames）配合使用。

**目前该库只支持收集 traces（没有 metrics 与 logs）。**

与 [OpenLLMetry](#using-openllmetry) 不同，这里你需要根据所用技术自己选择要安装的包，例如：

```
# instrumentation for openai
pip install openinference-instrumentation-openai
# opentelemetry libraries 
pip install opentelemetry-sdk opentelemetry-exporter-otlp
```

其他库对应的包名见[文档](https://arize-ai.github.io/openinference/)。

要使用自动插桩，需要添加类似这样的代码：

```
import logging
import os
from time import sleep

from openai import OpenAI

from openinference.instrumentation.openai import OpenAIInstrumentor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk import trace as trace_sdk
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace.export import SimpleSpanProcessor

endpoint = "http://otel-collector-opentelemetry-collector.monitoring-demo.svc.cluster.local:4318/v1/traces"
service_name = "random_joke_generator"
tracer_provider = trace_sdk.TracerProvider(resource=Resource(attributes={"service.name": service_name}))
tracer_provider.add_span_processor(SimpleSpanProcessor(OTLPSpanExporter(endpoint)))
OpenAIInstrumentor().instrument(tracer_provider=tracer_provider)

# ... the rest of the code is the same ...
```

当然，你需要把 endpoint 与 service_name 替换成自己的值。

启动应用后，你就能在 Grafana 中看到 traces。

除了 [Python](https://github.com/Arize-ai/openinference/blob/main/python/README.md) 与 [JavaScript](https://github.com/Arize-ai/openinference/blob/main/js/README.md) 版本，该库还支持 [Java](https://github.com/Arize-ai/openinference/blob/main/java/README.md)。

### 使用 OpenLIT

今天要看的最后一个库是 [OpenLIT](https://github.com/openlit/openlit/blob/main/sdk/python/README.md)。

OpenLIT SDK 是构建在 OpenTelemetry 之上的监控框架，为你的 AI stack 提供完整可观测性，从 LLM 到向量数据库再到 GPU，只需一行代码即可启用 tracing 与 metrics。
它还允许你把生成的 traces 与 metrics 发送到现有监控工具，例如 VictoriaMetrics Stack。

**该库只支持收集 traces 与 metrics。**

OpenLIT 的 Python 实现通过 `openlit` 包提供。

可以用 pip 安装：

```
pip install openlit
```

安装包之后，可以这样使用：

```
import logging
import os
from time import sleep

from openai import OpenAI

import openlit
openlit.init(application_name="random_joke_generator")

# ... the rest of the code is the same ...
```

为代码添加自动插桩之后，要把数据发送到 OpenTelemetry Collector，需要在启动应用时设置以下环境变量：

```
# URL to the OpenTelemetry collector:
export OTEL_EXPORTER_OTLP_ENDPOINT="http://otel-collector-opentelemetry-collector.monitoring-demo.svc.cluster.local:4318"
```

就这样！现在你就在收集 traces 与 metrics，并且可以[在 Grafana 中查看](#visualization)。

除了 [Python](https://github.com/openlit/openlit/blob/main/sdk/python/README.md) 版本，该库还支持 [TypeScript](https://github.com/openlit/openlit/blob/main/sdk/typescript/README.md)。

## 可视化

现在你已完成配置，并通过自动插桩接好了信号采集，可以用 Grafana 处理遥测数据并做可视化。

你可以在 Grafana 中使用这些数据源：

- VictoriaTraces 数据源，以 trace 形式可视化 LLM 调用链，包含大量有用的 span 字段：

  - prompt 内容、角色、工具调用规格、模型及其他参数：

    
  - 输入与输出 token 计数以及响应时间：

    
  - 使用 Grafana 的 Jaeger 插件「Dependency graph」面板展示的 agent 工作流图
- VictoriaMetrics 数据源，可视化时间序列数据：

  
- VictoriaLogs 数据源，可视化日志（带 service name、severity，并通过 trace_id、span_id 关联）：

  

一旦你的 agent 完成插桩并向 VictoriaMetrics Stack 发送数据，你就可以基于这些数据创建综合仪表盘。

## 结论

AI agent 的高质量可观测性不再是「登月项目」。
OpenTelemetry 已经为我们提供了描述模型调用、工具跳转与检索步骤的通用语言，而 VictoriaMetrics Stack 以经济的方式存储每一种信号，为分析 metrics、logs 与 traces 提供高成本效益的后端。
在此基础上，借助自动插桩库，你可以沿用已有的可观测性方法。

结果如何？来回顾一下收益：

- 我们不必为每个应用写自定义逻辑——插桩库开箱即提供丰富上下文：只用几行代码，我们就把 AI 应用插桩，自动捕获每一次 prompt、响应、延迟与 token 计数。
- 我们配置了一个 endpoint，现在端到端 trace 就流入了我们的可观测性 stack。
- 各种背景的开发者都能快速获得所需洞见，更好地理解自己的 AI agent、更快调试、持续提升性能并降低成本。
  而且得益于语义约定，无论你用 OpenAI、Anthropic、Ollama、LangChain 还是其他框架，仪表盘与 trace 看起来都一样。
- 我们可以为 AI 应用建立仪表盘与告警，甚至可以用 VictoriaMetrics Stack 的 MCP server
  （[mcp-victoriametrics](https://github.com/VictoriaMetrics-Community/mcp-victoriametrics)、
  [mcp-victorialogs](https://github.com/VictoriaMetrics-Community/mcp-victorialogs)、
  [mcp-victoriatraces](https://github.com/VictoriaMetrics-Community/mcp-victoriatraces)）
  借助 AI 来获取关于它们的洞见。

祝观测愉快！

---

## 总结

**关键结论**

- 这是一个简单的 Python 脚本，每 10 秒用 OpenAI API 生成一个随机笑话
- 3. 把以下参数保存到 otel-collector-values.yaml 文件
- 5. 把以下参数保存到 grafana-values.yaml 文件

**行文脉络**

- 引言
- 环境搭建
- AI Agent 库与框架概览
- OpenTelemetry 自动插桩
- 为 AI Agent 插桩
- 可视化
- 结论

*（本段由正文结构与核心要点自动整理。）*
