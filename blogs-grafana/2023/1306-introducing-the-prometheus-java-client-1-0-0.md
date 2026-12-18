# Prometheus Java client 1.0.0 正式发布

> 原文标题：Introducing the Prometheus Java client 1.0.0
> 原文链接：https://grafana.com/blog/introducing-the-prometheus-java-client-1-0-0/
> 发布日期：2023-09-28

---


## 核心要点

- 这个小技巧能让 counter 更新性能提升 100% 以上
- 如果你想了解更多关于该 client 的现状、迁移路径与未来计划，欢迎参加我 9 月 29 日（周五）当地时间 10:15（UTC 8:15）的 PromCon 演讲
- 现在我很期待在 PromCon 2023 展示成果并发布 1.0.0
- t 1.0.0 版本及其最重要的特性
- %3Aquality(90)%2F&w=3840&q=75)

## 导读

一年一度的 Prometheus 社区大会 [PromCon](https://promcon.io/2023-berlin/) 即将召开，今年我将[分享](https://promcon.io/2023-berlin/talks/prometheus-java-client/)来自 Prometheus Java 社区的好消息：备受期待的 [Prometheus Java client library](https://github.com/prometheus/client_java) 1.0.0 版本已经发布！（全文分 1 个小节展开。）

---

在 Grafana Labs，我们是 [Prometheus 的坚定支持者](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)。作为 Prometheus Java client library 的维护者，我非常感谢这份支持，因为它帮助我们在 Prometheus 社区推动创新。特别是在这个版本中，我们用 Java 实现了速度极快的 Prometheus native histogram，并保持该库与 [OpenTelemetry](https://grafana.com/oss/opentelemetry/?pg=blog&plcmt=body-txt) 等新兴开放标准的互操作性。

本文概述 Prometheus Java client 1.0.0 版本及其最重要的特性。如果你想了解更多关于该 client 的现状、迁移路径与未来计划，欢迎参加我 9 月 29 日（周五）当地时间 10:15（UTC 8:15）的 PromCon 演讲。如果无法到场，也可以在 [promcon.io](https://promcon.io) 观看直播。

%3Aquality(90)%2F&w=3840&q=75)

# Prometheus Java client 简史

Prometheus Java client 是由 Prometheus 团队维护的[指标库](https://prometheus.io/docs/instrumenting/clientlibs/)，用于给 Java 应用做 Prometheus 指标插桩。它已存在十多年了，而这次 1.0 发布实际上反映了 Prometheus server 的演进状态 —— [native histogram](https://github.com/prometheus/prometheus/releases/tag/v2.40.0) 作为新指标类型被加入，Protobuf 作为一种新的暴露格式被加入，同时与 OpenTelemetry 无缝集成的需求也在增长。

因此，在去年的 PromCon 上我做了一个闪电演讲，宣布对核心 Java 指标库做一次重大重写。这次重写让它适配新的指标类型、对新的暴露格式开放，并清理了各种技术债。

现在我很期待在 PromCon 2023 展示成果并发布 1.0.0。这不是一次简单的更新，而是数据模型与 API 的完全重写，并附带新的 Maven 模块。它不向后兼容，但我们提供了迁移模块，用于把现有指标从 simpleclient collector registry 桥接到新的 Prometheus registry。

# Native histogram 支持

Native histogram 是一种新指标类型，目前在 Prometheus server 中属于 beta 特性。它们不需要任何配置，因为会自动适配所观测的数据。想深入了解 native histogram，[Prometheus YouTube 频道](https://www.youtube.com/c/PrometheusIo)上有大量往届 PromCon 相关演讲。

Prometheus Java client 1.0.0 内置 native histogram 支持，且默认开启。


```java
Histogram histogram = Histogram.builder()
    .name("request_latency_seconds")
    .help("service time of my Web UI")
    .unit(Unit.SECONDS)
    .labelNames("path", "status")
    .register();
```

上面的 histogram 在内部会同时维护 classic histogram 表示与 native histogram 表示。使用哪一种取决于 Prometheus server 如何配置。

默认情况下，Prometheus server 会以 OpenMetrics 格式抓取指标，得到 classic 表示。若 Prometheus server 启用了 native-histogram 特性开关，则会以 Protobuf 格式抓取，得到 native 表示。在 Prometheus server 侧，操作 native histogram 需要与 classic histogram 不同的 PromQL 函数。详见 Prometheus 文档中的 [histogram_count() 与 histogram_sum()](https://prometheus.io/docs/prometheus/latest/querying/functions/#histogram_count-and-histogram_sum)。

# 运行时配置

上一节的代码示例展示了一个完全没有配置的默认 histogram。当然，API 允许你配置 histogram 的行为，例如让它只保留 classic 表示、或者修改 bucket 布局。

不过，写代码时你往往并不知道最佳配置是什么 —— 只有在生产运行时才能知道。

Prometheus Java client 1.0.0 提供了丰富的运行时配置选项。几乎所有能通过 `builder()` 模式在代码里配置的东西，也能在运行时配置。运行时配置可以通过 properties 文件、环境变量或系统属性提供。

可用配置项列表见[文档中的 config 章节](https://prometheus.github.io/client_java/config/config/)。

# 完善的文档与示例

文档一直是 Prometheus Java client 的薄弱环节，过去除了一个 README 文件几乎什么都没有。1.0.0 版本将大幅改善这一点。

- 完善的文档现已发布在 [Github pages](https://prometheus.github.io/client_java/) 上，提供参考文档与指南。
- Prometheus Java client 有一个 [examples/](https://github.com/prometheus/client_java/tree/main/examples) 目录，包含各项特性的端到端示例，如 native histogram、OpenTelemetry 支持等。这些示例不仅包含 Java 代码，还包含 docker-compose 文件，可用于搭建带 Prometheus server 与 Grafana 看板的完整端到端环境。

# OpenTelemetry 指标支持

Prometheus Java client 1.0.0 自带一个 OpenTelemetry exporter，允许你以 OTLP 格式把指标推送到 OpenTelemetry 端点。

%3Aquality(90)%2F&w=3840&q=75)

该 OpenTelemetry exporter 有丰富的配置选项，例如选择协议、设置请求头等。详见[配置文档](https://prometheus.github.io/client_java/config/config/)。

不过 OpenTelemetry 并不只关乎线上协议（line protocol）。OpenTelemetry 标准还定义了标准的指标名与属性名，即「语义约定（semantic conventions）」。例如标准规定：如果你用 OpenTelemetry 监控一个 HTTP 服务，必须始终有一个名为 `http.server.duration` 的 histogram。问题在于这些标准 OpenTelemetry 名称含点号，而 Prometheus 不允许指标名中出现点号（[暂时还不行](https://promcon.io/2023-berlin/talks/towards-making-prometheus-opentelemetry-native/)）。

Prometheus Java client 1.0.0 允许标签名中出现点号，因此你可以用 `http.server.duration` 这类标准 OpenTelemetry 指标名来插桩。若你以 Prometheus 格式暴露指标，点号会自动替换为下划线；而若切换到 OpenTelemetry 格式，你得到的则是 OpenTelemetry 标准中定义的带点号的名称。

# 与 OpenTelemetry tracing 无缝集成

[OpenTelemetry 的愿景声明](https://github.com/open-telemetry/community/blob/main/mission-vision-values.md)指出[遥测应当是松耦合的](https://github.com/open-telemetry/community/blob/main/mission-vision-values.md#telemetry-should-be-loosely-coupled)，让最终用户能从中挑选所需组件，而无需引入整个项目。本着这一精神，你可以选择用 Prometheus Java client library 为 Java 应用做指标插桩，同时挂上 [OpenTelemetry Java agent](https://github.com/open-telemetry/opentelemetry-java-instrumentation/) 获得分布式追踪。

Prometheus Java client 在内部实现了若干特性，使与 OpenTelemetry tracing 的集成变得无缝：

- **一致的 [service.name](http://service.name) 与 [service.instance.id](http://service.instance.id)。**OpenTelemetry 使用 `service.name` 与 `service.instance.id` 这两个属性来唯一标识遥测数据来自哪个服务。Prometheus Java client 会自动检测是否挂载了 OpenTelemetry Java agent，并使用与 OpenTelemetry agent 相同的 `service.name` 与 `service.instance.id`。这样，Prometheus Java client 产生的指标与 OpenTelemetry agent 产生的 trace 将共享同一批标识符，你的监控后端就能看出这些信号来自同一个服务。
- **自动的 exemplar 支持。**Exemplar 是 Prometheus 数据模型的一项特性，允许你把示例 trace 的链接附加到指标数据上。[在 Grafana 中](https://grafana.com/docs/grafana/latest/fundamentals/exemplars/?pg=introducing-the-prometheus-java-client-1-0-0&plcmt=in-text)，exemplar 常被可视化为绿色小点。点击 exemplar 即可跳转到相应 trace。Prometheus Java client 会自动检测是否存在 OpenTelemetry tracing，并在有 trace context 时自动创建 exemplar。
- **支持 trace 采样。**此前的 Prometheus Java client 版本已支持 exemplar。但有个问题：许多用户并不保留所有 trace 数据，而是施加采样策略以减少 trace 量。结果 exemplar 常常指向已不存在的 trace。新的 Prometheus Java client 1.0.0 修复了这一点：它为用作 exemplar 的 span 标注属性 `exemplar="true"`。OpenTelemetry collector 中的采样策略可以配置为对所有带该属性的 trace 采样。这样就不会再出现指向已失效 trace 的坏链。端到端示例见 [example-exemplars-tail-sampling](https://github.com/prometheus/client_java/tree/1.0.x/examples/example-exemplars-tail-sampling)。

# 为高性能应用优化

Prometheus Java client 的设计目标是为高性能应用做插桩。一个简单例子是对带两个标签 `path` 与 `status` 的 counter 做自增：


```java
requestsTotal.labelValues("/api/v1", "200").inc();
```

请注意，查找标签值和自增 counter 是两个独立操作。如果这个 counter 位于高性能应用的关键路径上，你可以只查找一次标签值，然后直接对数据点自增：


```java
// look up the data point only once
CounterDataPoint successfulCalls = requestsTotal.labelValues("/api/v1", "200");

// use the data point directly in the hot path of your api
successfulCalls.inc();
```

这个小技巧能让 counter 更新性能提升 100% 以上。文档中的[性能章节](http://prometheus.github.io/client_java/getting-started/performance/)有更多关于在高性能敏感应用中使用该 API 的信息。

在底层，所有指标类型的实现都针对高并发应用的性能做了激进优化。所有指标类型（包括 classic 与 native histogram）都允许并发更新与抓取。如果你的 Web 服务设计为并行利用所有处理器核心以取得最大性能，你肯定不希望指标库引入同步、让线程互相等待。

Java client 项目的 [benchmarks/](https://github.com/prometheus/client_java/tree/main/benchmarks) 目录收录了一系列基准测试，用多线程并行更新共享指标（比如延迟 histogram）。Javadoc 保持着近期基准运行的更新结果。

在 1.0.0 版本中，优化重点是热路径，即在并发应用中更新指标。未来版本中我们还会优化冷路径，即抓取。这不太重要，因为抓取大约每分钟才发生一次，但我们的目标是逐步优化所有代码路径。

# 未来路线图

此前的 Prometheus Java client 版本包含多种插桩库模块。1.0.0 只包含了其中一部分。一些缺失模块用户很多 —— 例如 pushgateway 模块，或用于自动生成 HTTP 延迟指标的 Servlet filter。

因此 Prometheus 维护者路线图的下一步，是把更多现有模块移植到新的 1.0.0 版本。

除此之外，我们会更新 `jmx_exporter` 以使用新的 Java client library。这将自动为 jmx_exporter 增加 OpenTelemetry 支持，届时你就能把 jmx_exporter 指标推送到 OpenTelemetry 端点。

此外，我们会实现对 OpenTelemetry 语义约定的支持，例如 [JVM 运行时指标](https://opentelemetry.io/docs/specs/otel/metrics/semantic_conventions/runtime-environment-metrics/#jvm-metrics)或 [HTTP server 指标](https://opentelemetry.io/docs/specs/otel/metrics/semantic_conventions/http-metrics/)。

## Prometheus + Grafana

在 Grafana Labs，我们持续支持 Prometheus，提供基于语义约定构建的、不断扩充的看板集合，例如 [JVM overview 社区看板](https://grafana.com/grafana/dashboards/18812-jvm-overview-opentelemetry/?pg=blog&plcmt=body-txt)。如果指标符合 OpenTelemetry 语义约定，这些看板开箱即用，显著减少用 Grafana 搭建监控的工作量。此外，Grafana Cloud 推出了目前处于公开预览的 [Application Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/?pg=blog&plcmt=body-txt) 方案，为 JVM 运行时指标等语义约定提供集成支持。

下图示意 1.0.0 的三种指标出口：

```
   ┌──────────────────────────────────────────────────────────┐
   │  Java 应用                                               │
   │  Prometheus Java client 1.0.0                            │
   │  ┌────────────────────────────────────────────────────┐  │
   │  │ 指标内部同时维护 classic + native 两种表示         │  │
   │  └───────┬──────────────────┬───────────────┬─────────┘  │
   └──────────┼──────────────────┼───────────────┼────────────┘
              │ OpenMetrics      │ Protobuf      │ OTLP
              ▼                  ▼               ▼
       ┌────────────┐    ┌──────────────┐  ┌──────────────┐
       │ Prometheus │    │ Prometheus   │  │ OTel         │
       │ (classic)  │    │ (native HB)  │  │ Collector    │
       └────────────┘    └──────────────┘  └──────────────┘
```

同一份插桩代码无需改动，出口格式与是否启用 native histogram 都由服务端配置决定。

> 💡 **译注**：native histogram（原生直方图）与 classic histogram 的核心差别在于分桶方式：classic 用有限个 `le` 桶加 `+Inf`，桶边界写死；native 用**指数级自动分桶**，在抓取时按数据分布动态调整，桶数量随精度可伸缩。这带来两点变化：一是无需事先猜 bucket 该设多少，二是 PromQL 里原有的 `histogram_quantile()` 不再适用，需改用 `histogram_quantile()` 的 native 版本或 `histogram_count()`／`histogram_sum()` 等函数。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 与看板最省事的方式。我们提供慷慨的永久免费套餐以及针对各种场景的方案。[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 这个小技巧能让 counter 更新性能提升 100% 以上
- 如果你想了解更多关于该 client 的现状、迁移路径与未来计划，欢迎参加我 9 月 29 日（周五）当地时间 10:15（UTC 8:15）的 PromCon 演讲
- 现在我很期待在 PromCon 2023 展示成果并发布 1.0.0

**行文脉络**

- Prometheus + Grafana

*（本段由正文结构与核心要点自动整理。）*
