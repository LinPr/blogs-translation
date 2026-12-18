# 基于 OpenTelemetry 的 LLM 应用可观测性入门

> 原文标题：An Introduction to Observability for LLM-based applications using OpenTelemetry
> 原文链接：<https://opentelemetry.io/blog/2024/llm-observability/>
> 发布日期：文中未注明

---

## 核心要点

- 随着 LLM 在生产环境的广泛应用（从简单聊天机器人到 Copilot 代码助手），监控这些模型的行为变得至关重要
- 自动插桩库：OpenLIT（OTel 原生的 LLM 监控库）
- Metrics 后端：Prometheus
- Traces 后端：Jaeger

## 导读

大型语言模型（LLM）当前非常热门，应用范围从简单的聊天机器人到帮助软件工程师写代码的 Copilot 机器人。随着 LLM 在生产环境中的使用日益增长，用户需要学习如何理解和监控这些模型的行为。（全文分 3 个小节展开。）

---

在以下示例中，我们将使用 [Prometheus](https://prometheus.io/) 和 [Jaeger](https://www.jaegertracing.io/) 作为自动插桩 LLM 监控库 [OpenLIT](https://github.com/openlit/openlit) 生成的 metrics 和 traces 的目标后端，并用 [Grafana](https://grafana.com/oss/grafana/) 可视化 LLM 监控数据。你可以选择任何你偏好的后端存储 OTel metrics 和 traces。

> 💡 **译注**：GenAI/LLM 可观测性是 OpenTelemetry 语义约定（Semantic Conventions，SemConv）的新兴领域，通过约定 LLM 调用的 span 属性（如 model name、token 数、temperature 等），使不同 LLM 提供商的遥测数据可被统一查询和关联。

## 为什么 LLM 应用的可观测性很重要

监控 LLM 应用至关重要，原因有以下几点：

1. 跟踪 LLM 被使用的频率对于用量和成本追踪至关重要。
2. 延迟值得追踪，因为模型的响应时间会根据传入 LLM 的输入而变化。
3. 限流是常见挑战，尤其是对于外部 LLM——应用越来越依赖这些外部 API 调用。当触及限流时，会阻碍应用执行使用这些 LLM 的核心功能。

密切关注这些方面，你不仅可以节省成本，还能避免触及请求限值，确保 LLM 应用性能最优。

## 你应该关注哪些信号？

在应用中使用 LLM 与传统机器学习（ML）模型不同。LLM 主要通过外部 API 调用访问，而非本地或内部运行。捕获事件序列（使用 traces）至关重要，尤其是在基于 RAG 的应用中，LLM 调用前后都可能有事件。同时，分析聚合数据（通过 metrics）可提供请求、token 和成本的快速概览，对优化性能和管理成本很重要。以下是需监控的关键信号：

### Traces

- **请求元数据**：在 LLM 语境下非常重要，因为有多种参数（如 `temperature` 和 `top_p`）会极大影响响应质量和成本。需监控的具体方面：
  - **Temperature**：表示模型输出的创意性或随机性程度。调整此参数会显著影响生成内容的特性。
  - **top_p**：决定模型从最可能词汇的某个百分比中选择的选择性。高 `top_p` 值意味着模型考虑更广泛的词汇，使文本更多样。
  - **模型名称或版本**：对于随时间追踪至关重要，因为 LLM 更新可能影响性能或响应特性。
  - **Prompt 详情**：发送给 LLM 的确切输入。与内部 ML 模型不同，这些输入可能差异巨大，影响输出复杂度和成本。

- **响应元数据**：鉴于与 LLM 的基于 API 的交互，追踪响应细节对成本管理和质量评估至关重要：
  - **Tokens**：直接影响成本，也是响应长度和复杂度的衡量。
  - **成本**：对预算至关重要，因为基于 API 的成本随请求数量和每请求复杂度增长。
  - **响应详情**：从响应角度提供对模型输出特性和潜在低效或意外成本的洞察。

> [!NOTE]
>
> LLM 工作组建议将这些细节捕获在事件（event）上而非 span 属性上，因为许多后端系统难以处理那些通常庞大的载荷。

> 💡 **译注**：Span（跨度）是 trace 中的一个操作单元，Span 属性（attributes）以键值对形式描述该操作。Event（事件）是 span 内部的时间点日志，适合记录 LLM 的 prompt/response 等大载荷，避免 span 属性被过大载荷淹没。

### Metrics

- **请求量**：向 LLM 服务发出的请求总数。帮助理解需求模式并识别使用异常，如突增或骤降。
- **请求时长**：请求被处理并从 LLM 收到响应所需的时间。包括网络延迟和 LLM 生成响应的时间，提供对 LLM 服务性能和可靠性的洞察。
- **成本与 Token 计数器**：跟踪随时间累计的总成本和消耗的 token 数，对预算和成本优化策略至关重要。监控这些指标可在出现意外增长时告警——可能表明 LLM 使用低效或需要优化。

## 示例设置

### 前置条件

开始前，请确保环境中已运行以下组件：

- Prometheus
- Jaeger
- Grafana

### 安装 OpenTelemetry Collector

首先[安装 OpenTelemetry Collector](https://opentelemetry.io/docs/collector/install/)。

### 配置 Collector

接下来需要告诉 Collector 把数据发往哪里。以下是向 **Prometheus** 发送 metrics、向 **Jaeger** 发送 traces 的简单配置：

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

processors:
  batch:
  memory_limiter:
    # 80% 的最大内存上限 2G
    limit_mib: 1500
    # 限值的 25% 上限 2G
    spike_limit_mib: 512
    check_interval: 5s

exporters:
  prometheusremotewrite:
    endpoint: 'YOUR_PROMETHEUS_REMOTE_WRITE_URL'
    add_metric_suffixes: false
  otlp:
    endpoint: 'YOUR_JAEGER_URL'

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [memory_limiter, batch]
      exporters: [otlp]
    metrics:
      receivers: [otlp]
      processors: [memory_limiter, batch]
      exporters: [prometheusremotewrite]
```

> 💡 **译注**：Processor 是 OTel Collector pipeline 中对数据进行处理的组件。`memory_limiter` processor 在数据进入 pipeline 前按内存阈值限制并发处理的数据量，防止 OOM；`batch` processor 将数据按批次合并后再导出，提升下游写入效率。

### 使用 OpenLIT 插桩你的 LLM 应用

OpenLIT 是一个基于 OpenTelemetry 的库，旨在通过为多种大型语言模型和向量数据库提供自动插桩来简化 LLM 应用的监控。

它遵循 OpenTelemetry 社区建立的 GenAI 语义约定，并通过不依赖厂商特定的 span/event 属性或 OTLP 端点环境变量来实现顺畅集成，提供标准方案。

#### 安装库

安装 OpenLIT Python 库：

```shell
pip install openlit
```

然后在你的 LLM 应用中添加以下代码：

```python
import openlit

openlit.init(
  otlp_endpoint="YOUR_OTELCOL_URL:4318",
)
```

也可以通过 `OTEL_EXPORTER_OTLP_ENDPOINT` 环境变量传入 OpenTelemetry Collector URL：

```python
import openlit

openlit.init()
```

```shell
export OTEL_EXPORTER_OTLP_ENDPOINT = "YOUR_OTELCOL_URL:4318"
```

### 可视化 metrics 和 traces

当你的 OpenTelemetry Collector 开始向 Prometheus 发送 metrics、向 Jaeger 发送 traces 后，按以下步骤在 Grafana 中可视化。你可以使用任何你偏好的工具可视化这些数据：

#### 添加 Prometheus 为数据源

1. 在 Grafana 中进入 **Connections** > **Data Sources**。
2. 点击 **Add data source** 并选择 **Prometheus**。
3. 在设置中输入你的 Prometheus URL，例如 `http://<your_prometheus_host>`，以及其他必要信息。
4. 点击 **Save & Test**。

#### 添加 Jaeger 为数据源

1. 在 Grafana 中进入 **Connections** > **Data Sources**。
2. 点击 **Add data source** 并选择 **Jaeger**。
3. 在设置中输入你的 Jaeger URL，例如 `http://<your_jaeger_host>`，以及其他必要信息。
4. 点击 **Save & Test**。

#### 添加仪表盘

为简化操作，你可以使用 [OpenLIT 的仪表盘](https://docs.openlit.io/latest/sdk/destinations/prometheus-jaeger#prometheus-jaeger)。

本指南向你展示了如何使用 OpenTelemetry、Prometheus、Jaeger 和 Grafana 监控你的 LLM 应用。

如有问题，可在 GitHub [@ishanjainn](https://github.com/ishanjainn) 或 Twitter [@ishan_jainn](https://twitter.com/ishan_jainn) 上联系我。

---

## 总结

**关键结论**

- 随着 LLM 在生产环境的广泛应用（从简单聊天机器人到 Copilot 代码助手），监控这些模型的行为变得至关重要
- 自动插桩库：OpenLIT（OTel 原生的 LLM 监控库）
- Metrics 后端：Prometheus

**行文脉络**

- 为什么 LLM 应用的可观测性很重要
- 你应该关注哪些信号？
- 示例设置

*（本段由正文结构与核心要点自动整理。）*
