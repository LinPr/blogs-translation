# 用 OTLP 和 Prometheus 双导出 .NET 指标

> 原文标题：Dual-exporting .NET metrics with OTLP and Prometheus
> 原文链接：<https://opentelemetry.io/blog/2026/dual-dotnet-metrics-export-with-otlp-and-prometheus/>
> 发布日期：2026-01-13

---

## 核心要点

- 然而一刀切的迁移风险较高，更好的方式是增量迁移——在一段时间内同时导出到两个系统
- .NET 的原生指标 API（从 .NET 6 开始）
- 生态成熟：Alertmanager、Grafana 等工具支持
- Pull 模型：Prometheus 服务器定期抓取（scrape）应用的 metrics endpoint
- 文本格式：metrics 以特定的文本格式暴露

## 导读

然而一刀切的迁移风险较高，更好的方式是增量迁移——在一段时间内同时导出到两个系统；.NET 的原生指标 API（从 .NET 6 开始）；生态成熟：Alertmanager、Grafana 等工具支持。全文分 2 个小节展开。

---

LLMS 索引：[llms.txt](https://opentelemetry.io/llms.txt)

---

许多应用将指标直接导出到 [Prometheus](https://prometheus.io/)。如果你对 Prometheus 不熟悉，简而言之它是一个用于存储指标（如计数器和直方图）的时序数据库。把指标存储在 Prometheus 中的应用通常使用一个流行的 Prometheus 客户端作为集成的一部分。

如今 OpenTelemetry 已是 [CNCF 毕业项目](https://opentelemetry.io/blog/2026/otel-graduates/)，越来越多的公司开始转向 OpenTelemetry，以在其可观测性架构中加入指标以外的更多信号。日志和 traces 是获取应用行为更深入洞察的常见补充。Profiles 也开始成为流行的第四种遥测信号，用于更深入的理解。

这会造成迁移障碍——如何在不发生一次性切换的情况下，将应用从一套指标系统迁移到另一套？为降低迁移风险，更倾向于增量方式：在一段时间内同时向两套系统导出指标，以便比较和检查"之前"与"之后"的状态，确保任一系统在观察指标或驱动告警方面都不会丧失生产可见性。

## 使用 OpenTelemetry .NET Prometheus exporter

OpenTelemetry .NET Prometheus exporter 的[最新发布](https://github.com/open-telemetry/opentelemetry-dotnet/releases/tag/coreunstable-1.18.0-beta.1)允许你对生产指标采取这种做法。你可以在应用和框架代码中使用 [.NET Meter 类](https://learn.microsoft.com/dotnet/core/diagnostics/metrics-instrumentation)采集指标，并将它们同时导出到 Prometheus 和另一个 exporter，例如由 [`OpenTelemetry.Exporter.OpenTelemetryProtocol`](https://www.nuget.org/packages/OpenTelemetry.Exporter.OpenTelemetryProtocol) NuGet 包提供的 [OTLP exporter](https://opentelemetry.io/docs/specs/otel/protocol/exporter/)。

Prometheus exporter 实际上是一个构建在 OpenTelemetry SDK 之上的 [Prometheus 客户端库](https://prometheus.io/docs/instrumenting/clientlibs/)，在你的应用中暴露一个 HTTP scrape 端点，允许 Prometheus 服务器定期从你的应用采集指标。该 exporter 实现了 OpenTelemetry [Prometheus 规范](https://github.com/open-telemetry/opentelemetry-specification/blob/27b10516ad3a27c12a0ab5c63456ddc95766bc68/specification/metrics/sdk_exporters/prometheus.md)（[矩阵](https://github.com/open-telemetry/opentelemetry-specification/blob/27b10516ad3a27c12a0ab5c63456ddc95766bc68/spec-compliance-matrix.md)），并实现了所有[已文档化的文本暴露格式](https://prometheus.io/docs/instrumenting/exposition_formats/)（除仍处于实验阶段的 [OpenMetrics 2.0](https://prometheus.io/docs/specs/om/open_metrics_spec_2_0/) 外），以实现[与 OpenMetrics 的兼容](https://github.com/open-telemetry/opentelemetry-specification/blob/27b10516ad3a27c12a0ab5c63456ddc95766bc68/specification/compatibility/prometheus_and_openmetrics.md)。

```
┌─────────────────────────── 应用 ───────────────────────────┐
│  应用代码                                                  │
│     │ 生成指标                                              │
│     ▼                                                      │
│  OpenTelemetry SDK ──────▶ OTLP exporter (客户端)          │
│     │                          │                            │
│     │ 供给指标                  │ OTLP 导出请求              │
│     ▼                          ▼                            │
│  Prometheus exporter       OpenTelemetry 后端 (服务端)       │
│     │                          ◀──── OTLP 响应/确认          │
│     │ 以 text/plain 提供指标                                 │
│     ▼                                                      │
│  GET /metrics HTTP 端点 (服务端)                            │
│     ▲                                                      │
└─────┼──────────────────────────────────────────────────────┘
      │ HTTP GET /metrics (scrape 请求)
      │
   Prometheus (客户端) ──────指标响应 (文本格式)────────────────▶
```

> 💡 **译注**：Prometheus 默认采用 pull 模式——Prometheus 服务器主动向应用的 `/metrics` 端点发起 HTTP GET 请求拉取指标；而 OTLP 是 push 模式——应用 SDK 主动把指标推送到后端。本方案让同一份 SDK 数据同时走两种路径，实现迁移期的双写。

通过在 .NET 应用代码中仅使用 `Meter` 类以及 `Counter<T>`、`Gauge<T>` 和 `Histogram<T>` 仪器，即可采集指标，无需同时使用 .NET OpenTelemetry SDK 和专用 Prometheus 客户端。

```csharp
public class BlogPostComments
{
    private readonly Meter _meter;
    private readonly Counter<long> _likes;

    public BlogPostComments(IMeterFactory meterFactory)
    {
        _meter = meterFactory.Create("OpenTelemetry.Blog");
        _likes = _meter.CreateCounter<long>("blog_post_likes");
    }

    public void BlogPostLiked(long id) =>
        _likes.Add(1, new KeyValuePair<string, object?>("post_id", id));
}
```

然后只需少量代码即可配置 OpenTelemetry SDK，通过添加 [`OpenTelemetry.Exporter.Prometheus.AspNetCore`](https://www.nuget.org/packages/OpenTelemetry.Exporter.Prometheus.AspNetCore) NuGet 包将指标同时导出到 Prometheus 和通过 OTLP 发送到支持 OpenTelemetry 的后端。

```csharp
using OpenTelemetry;
using OpenTelemetry.Exporter;
using OpenTelemetry.Metrics;

using var meterProvider = Sdk.CreateMeterProviderBuilder()
    .SetResourceBuilder(CreateResourceBuilder())
    .AddMeter("OpenTelemetry.Blog")
    .AddOtlpExporter()
    .AddPrometheusExporter()
    .Build();
```

你的应用还需暴露 Prometheus 用于采集指标的 HTTP scrape 端点。这可以通过在 `Startup` 类的 `Configure` 方法中向 `IApplicationBuilder` 添加 `UseOpenTelemetryPrometheusScrapingEndpoint` 扩展方法来完成。

例如：

```csharp
var builder = WebApplication.CreateBuilder(args);

// 在此配置服务

var app = builder.Build();

// 在此配置其他中间件

app.MapPrometheusScrapingEndpoint();

app.Run();
```

使用 `Meter` API 导出指标让你的应用代码更具可移植性，与 Prometheus 特定 API 解耦。这让你可以移除应用代码中的任何 Prometheus 客户端库依赖。除了让代码准备好使用 OpenTelemetry 生态外，还让你能够使用其他 .NET 生态工具，如 [`dotnet-counters`](https://learn.microsoft.com/dotnet/core/diagnostics/dotnet-counters) 工具查看指标。

如果你的应用目前仅使用原生 Prometheus 客户端（如 [prometheus-net](https://github.com/prometheus-net/prometheus-net)），则需要先逐步迁移到使用 `Meter` API。这个迁移需要多长时间取决于你现有 Prometheus 插桩的复杂度和可用于做相应改动的资源。

迁移过程中可能遇到的一些挑战包括以下 Prometheus 特性，它们在 `Meter` API 中没有直接等价物，因此不受支持：

- Prometheus summary 数据类型；
- native histograms。

## 使用 OTLP 推送指标到 Prometheus

另一种情况，如果你只有 Prometheus 服务器而没有 OTLP 兼容后端，且只想导出指标，Prometheus 本身就有通过 OTLP 接收推送指标的实验性支持。

首先确保启动 Prometheus 时带上 `--web.enable-otlp-receiver` 命令行标志。

然后类似上面的代码片段配置 OTLP exporter，但此时你不需要同时使用 Prometheus exporter。还需注意 OTLP exporter 指定 metrics OTLP 端点的基路径，并使用 HTTP/protobuf 作为 OTLP exporter 的协议。

```csharp
using OpenTelemetry;
using OpenTelemetry.Exporter;
using OpenTelemetry.Metrics;

using var meterProvider = Sdk.CreateMeterProviderBuilder()
    .SetResourceBuilder(CreateResourceBuilder())
    .AddMeter("OpenTelemetry.Blog")
    .AddOtlpExporter((options, _) =>
    {
        options.Endpoint = new Uri("http://prometheus:9090/api/v1/otlp/v1/metrics");
        options.Protocol = OtlpExportProtocol.HttpProtobuf;
    })
    .Build();
```

这种方式允许你通过 OpenTelemetry .NET SDK 以 OTLP 向 Prometheus 推送指标，而无需在应用代码中依赖 Prometheus 客户端库。

你可以在 OpenTelemetry .NET 仓库的 [Getting Started with Prometheus and Grafana](https://github.com/open-telemetry/opentelemetry-dotnet/blob/fcd9fb6db19baf1d24373e517f6810126dd7d26a/docs/metrics/getting-started-prometheus-grafana/README.md) 示例中找到这种方式的完整示例。

## 总结

以最小的运行时开销，应用既可以推送 OTLP 指标，又可以让 Prometheus 拉取指标，从而允许两套系统并行使用，直到你决定全面转向与 OpenTelemetry 兼容的指标后端。
