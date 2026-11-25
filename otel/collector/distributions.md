# Collector 发行版

> 原文: https://opentelemetry.io/docs/collector/distributions/

OpenTelemetry 项目提供了多个预构建的 Collector 发行版，每个发行版都由一个 `manifest.yaml` 文件定义。

---

## 官方发行版

官方发行版由 [`opentelemetry-collector-releases`](https://github.com/open-telemetry/opentelemetry-collector-releases) 仓库提供和维护。

| 发行版名称 | 仓库路径 | 说明 |
|---|---|---|
| `otelcol-contrib` | `distributions/otelcol-contrib` | 包含社区贡献组件的完整发行版 |
| `otelcol`（Core） | `distributions/otelcol` | 仅包含核心组件的精简发行版 |
| `otelcol-ebpf-profiler` | `distributions/otelcol-ebpf-profiler` | 支持 eBPF 性能分析的发行版 |
| `otelcol-k8s` | `distributions/otelcol-k8s` | 专为 Kubernetes 环境优化的发行版 |
| `otelcol-otlp` | `distributions/otelcol-otlp` | 仅包含 OTLP 协议支持的轻量发行版 |

每个发行版在其对应的分发目录下均有 `README.md` 文件，提供详细的使用说明。所有官方发行版均以 Collector 作为核心组件。

---

## 自定义发行版

当现有发行版无法满足需求时，可以使用 **OpenTelemetry Collector Builder（`ocb`）** 工具来构建自定义发行版。

自定义发行版的常见使用场景包括：

- 需要更小的二进制文件体积（只打包实际需要的组件）
- 需要集成自定义组件，例如：
  - 自定义认证器（Authenticators）
  - 自定义接收器（Receivers）
  - 自定义处理器（Processors）
  - 自定义导出器（Exporters）
  - 自定义连接器（Connectors）

关于如何使用 `ocb` 构建自定义发行版，请参阅官方的 [Collector Builder 文档](https://opentelemetry.io/docs/collector/custom-collector/)。

---

## 第三方发行版

> **注意：** OpenTelemetry 项目**不对第三方发行版进行验证或背书**。以下列表仅作为社区便利资源提供，供用户参考。

以下第三方发行版按字母顺序排列。大多数发行版以 Collector 组件为核心；Dash0 还额外支持 .NET、Java、Node.js 和 Python 等运行时组件。

| 发行版名称 | 提供方 | 涵盖组件 | 文档链接 |
|---|---|---|---|
| AWS ADOT | Amazon Web Services | Collector | [aws-otel.github.io/docs/getting-started/collector](https://aws-otel.github.io/docs/getting-started/collector) |
| Bindplane（observIQ） | observIQ | Collector | [github.com/observIQ/bindplane-otel-collector/tree/main/docs](https://github.com/observIQ/bindplane-otel-collector/tree/main/docs) |
| Dash0 Operator | Dash0 | Collector、.NET、Java、Node.js、Python | [www.dash0.com/hub/integrations](https://www.dash0.com/hub/integrations/int_dash0_operator/overview) |
| Datadog DDOT | Datadog | Collector | [docs.datadoghq.com/opentelemetry/setup/ddot_collector](https://docs.datadoghq.com/opentelemetry/setup/ddot_collector) |
| Dynatrace | Dynatrace | Collector | [docs.dynatrace.com/docs/shortlink/opentelemetry-collector](https://docs.dynatrace.com/docs/shortlink/opentelemetry-collector) |
| Elastic EDOT | Elastic | Collector | [ela.st/edot-collector](https://ela.st/edot-collector) |
| Grafana Alloy | Grafana Labs | Collector | [grafana.com/docs/alloy/latest/](https://grafana.com/docs/alloy/latest/) |
| Honeycomb | Honeycomb.io | Collector | [github.com/honeycombio/honeycomb-collector-distro](https://github.com/honeycombio/honeycomb-collector-distro/blob/main/README.md) |
| IBM Instana IDOT | IBM | Collector | [IBM Instana 文档](https://www.ibm.com/docs/en/instana-observability/current) |
| Liatrio | Liatrio | Collector | [github.com/liatrio/liatrio-otel-collector](https://github.com/liatrio/liatrio-otel-collector) |
| New Relic NRDOT | New Relic | Collector | [docs.newrelic.com/docs/opentelemetry/nrdot/nrdot-collector/](https://docs.newrelic.com/docs/opentelemetry/nrdot/nrdot-collector/) |
| RedHat RHOSDT | Red Hat | Collector | [github.com/os-observability/redhat-opentelemetry-collector](https://github.com/os-observability/redhat-opentelemetry-collector) |
| Splunk | Splunk | Collector | [docs.splunk.com/observability/en/gdi/opentelemetry/opentelemetry.html](https://docs.splunk.com/observability/en/gdi/opentelemetry/opentelemetry.html) |
| Sumo Logic | Sumo Logic | Collector | [help.sumologic.com/docs/send-data/opentelemetry-collector/](https://help.sumologic.com/docs/send-data/opentelemetry-collector/) |

---

## 将您的发行版添加到列表

如果您维护了一个 OpenTelemetry Collector 发行版，并希望将其添加到官方列表中，请按照以下步骤操作：

1. 向 [`opentelemetry.io`](https://github.com/open-telemetry/opentelemetry.io) 仓库提交一个 Pull Request（PR）。
2. 在 PR 中，向 `data/ecosystem/distributions.yaml` 文件中添加一条记录，包含以下信息：
   - **主页链接**：发行版的主页 URL
   - **文档链接**：发行版的文档 URL
   - **联系方式**：GitHub 用户名（handle）或电子邮件地址

示例 `distributions.yaml` 条目格式如下：

```yaml
- name: Your Distribution Name
  url: https://your-distribution-main-page.example.com
  docs: https://your-distribution-docs.example.com
  contact: your-github-handle
  components:
    - Collector
```

---

## 相关资源

- [OpenTelemetry Collector 官方文档](https://opentelemetry.io/docs/collector/)
- [opentelemetry-collector-releases 仓库](https://github.com/open-telemetry/opentelemetry-collector-releases)
- [OpenTelemetry Collector Builder（ocb）文档](https://opentelemetry.io/docs/collector/custom-collector/)
- [distributions.yaml 数据文件](https://github.com/open-telemetry/opentelemetry.io/tree/main/data/ecosystem/distributions.yaml)
