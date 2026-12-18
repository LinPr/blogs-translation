# 在 Collector 中迁移 away from Jaeger exporter

> 原文标题：Migrating away from the Jaeger exporter in the Collector
> 原文链接：https://opentelemetry.io/blog/2023/jaeger-exporter-collector-migration/
> 发布日期：2023-09

---

## 核心要点

- OpenTelemetry Collector v0.85.0 及更高版本的官方二进制发行版不再包含原生 Jaeger 格式的导出器
- 这一变更的原因是 Jaeger 已原生支持 OTLP 协议
- 这一变更体现了 OpenTelemetry 生态系统的标准化趋势——OTLP 作为通用协议正在成为事实标准

## 导读

OpenTelemetry Collector 的[最新二进制版本](https://github.com/open-telemetry/opentelemetry-collector-releases/releases/tag/v0.85.0)不再包含原生 Jaeger 格式的 exporter。此变更的原因是 Jaeger 已开箱即用支持 OTLP。如果你目前在使用 Jaeger 或 Jaeger Thrift exporter，升级到最新 Collector 时有几种方案可供选择。（全文分 2 个小节展开。）

---

## 切换到 OTLP exporter

推荐方案是切换到 OpenTelemetry Protocol exporter。该 exporter 包含在社区支持的所有官方发行版中。切换时需更新 collector 配置。找到以下 Jaeger exporter 配置：

```yaml
exporters:
  jaeger:
    endpoint: https://jaeger.example.com:14250

service:
  pipelines:
    exporters: [jaeger]
```

替换为 OTLP 配置：

```yaml
exporters:
  otlp/jaeger: # Jaeger supports OTLP directly. The default port for OTLP/gRPC is 4317
    endpoint: https://jaeger.example.com:4317

service:
  pipelines:
    exporters: [otlp/jaeger]
```

对于 v1.46.0 及更早版本的 Jaeger，需要设置以下环境变量 `COLLECTOR_OTLP_ENABLED=true`。

> 💡 **译注**：OTLP（OpenTelemetry Protocol）是 OTel 的标准遥测数据传输协议，基于 gRPC/HTTP。Jaeger 原生支持 OTLP 意味着你可以直接用 OTLP exporter 向 Jaeger 发送数据，无需专门的 Jaeger exporter。

## 构建自定义 Collector

如果切换到 OTLP exporter 不可行，替代方案是构建包含 Jaeger exporter 的自定义 Collector。参见[构建自定义 collector](https://opentelemetry.io/docs/collector/extend/ocb/)。你的 manifest 文件需包含以下行以添加 Jaeger exporter：

```yaml
exporters:
  - gomod: go.opentelemetry.io/collector/exporter/jaegerexporter v0.85.0
  - gomod:
      go.opentelemetry.io/collector/exporter/jaegerthrifthttpexporter v0.85.0
```

更多现有 Collector 发行版的 manifest 文件示例可在 [opentelemetry-collector-releases](https://github.com/open-telemetry/opentelemetry-collector-releases/blob/b590e8bc74a5aacca1236f02b10bafeb4959dd96/distributions/otelcol?from_branch=main) 仓库中找到。

如果以上方案均不适用于你的场景，请通过 [CNCF Slack](https://slack.cncf.io) 在 [#otel-collector](https://cloud-native.slack.com/archives/C01N6P7KR6W) 频道联系社区，或在[仓库](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/new/choose)中提 issue。

---

## 总结

**关键结论**

- OpenTelemetry Collector v0.85.0 及更高版本的官方二进制发行版不再包含原生 Jaeger 格式的导出器
- 这一变更的原因是 Jaeger 已原生支持 OTLP 协议
- 这一变更体现了 OpenTelemetry 生态系统的标准化趋势——OTLP 作为通用协议正在成为事实标准

**行文脉络**

- 切换到 OTLP exporter
- 构建自定义 Collector

*（本段由正文结构与核心要点自动整理。）*
