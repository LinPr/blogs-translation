# 用 OpenTelemetry Collector 与 Grafana Alloy 把 Datadog 指标翻译成 OTLP

> 原文标题：Translate Datadog metrics into OTLP with the OpenTelemetry Collector and Grafana Alloy
> 原文链接：https://grafana.com/blog/translate-datadog-metrics-into-otlp-with-the-opentelemetry-collector-and-grafana-alloy/
> 发布日期：2024-06-18

---


## 核心要点

- 同时，我们希望让你今天就能试用，因此把 receiver 与 processor 一起包含在 Grafana Alloy v1.2.0 中
- receiver 编写的代码最初来自一个支持大客户迁移的项目
- 不过我们建议使用默认的 OTLP exporter，让你的 pipeline 尽可能 OTel 原生
- 今天，我们很高兴地宣布以开源方式发布 OpenTelemetry Datadog receiver 的新代码
- 等我们的代码合并进 OpenTelemetry 上游主干分支后，我们也会在 Grafana Alloy 中更新并将其作为稳定特性发布

## 导读

*编者注：[Grafana Alloy v1.2.0](https://grafana.com/docs/alloy/v1.2/?pg=translate-datadog-metrics-into-otlp-with-the-opentelemetry-collector-and-grafana-alloy&plcmt=in-text) 已于 2024 年 6 月 26 日发布。本文已更新以反映该变更。*（全文分 4 个小节展开。）

---

今天，我们很高兴地宣布以开源方式发布 [OpenTelemetry Datadog receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver/datadogreceiver) 的新代码。这段代码让用户能把 Datadog 指标格式翻译成原生 OTLP 格式。这些指标随后可以发送到任何兼容 OpenTelemetry 的指标系统，无论是 Prometheus、[Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 还是其他后端数据库。

Grafana Labs 的核心价值观之一是拥抱[「大帐篷」哲学](https://grafana.com/blog/2022/11/01/watch-grafana-labs-ceo-co-founder-raj-dutt-discuss-why-companies-need-observability/?pg=translate-datadog-metrics-into-otlp-with-the-opentelemetry-collector-and-grafana-alloy&plcmt=in-text)。过去我们担任 OTel 社区提出的 [Datadog trace receiver 的 reviewer 与代码共同所有者](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/1852#issuecomment-1403663819)，以及构建 [Loki receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/18635)，都是这一哲学的体现。我们相信应该赋能用户在可观测性战略上做出自己的选择。我们优先考虑互操作性、减少厂商锁定，并且坚信开源的价值。

我们为 OpenTelemetry Datadog receiver 编写的代码最初来自一个支持大客户迁移的项目。本着尽快让可用代码被更多人使用的精神，从今天起你可以在 [Grafana Alloy](https://github.com/grafana/alloy) 中使用它——这是我们的 OpenTelemetry Collector 发行版，独有地为 [OpenTelemetry](https://grafana.com/opentelemetry-report/?pg=translate-datadog-metrics-into-otlp-with-the-opentelemetry-collector-and-grafana-alloy&plcmt=in-text) 与 Prometheus 两种格式提供原生 pipeline。基于这一代码库，我们已[向 OpenTelemetry 提交了第一个 PR](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/33631)，并将通过正常渠道把我们的所有工作合并进去。由于我们预期这段代码会随社区评审与反馈而变化，该特性在 Grafana Alloy 中标记为实验性。等我们的代码合并进 OpenTelemetry 上游主干分支后，我们也会在 Grafana Alloy 中更新并将其作为稳定特性发布。

## 把 Datadog 指标翻译为 OTLP：工作原理

*编者注：Datadog、Prometheus 与 OpenTelemetry 对指标类型使用不同术语。本文除特别说明外，均使用 OpenTelemetry 术语。*

Datadog 的[官方文档](https://docs.datadoghq.com/metrics/types/?tab=count)提供了关于其指标类型的详尽信息：Count、Gauge、Rate、Histogram 与 Distribution。

Count、Gauge 与 Rate 三种指标类型的翻译过程相对直接，因为它们都能比较直接地映射到 [OpenTelemetry 指标格式](https://opentelemetry.io/docs/specs/otel/metrics/data-model/#point-kinds)。Datadog 的 Gauge 指标可以映射为 OpenTelemetry Gauge 指标，Count 与 Rate 指标可以映射为 OpenTelemetry Sum 指标（对 Rate 指标需要按时间间隔调整取值）。

Datadog 的 Distribution 指标类型最接近 OpenTelemetry 的 Exponential Histogram 指标类型。这次翻译更有挑战性，因为两套系统对桶边界（bucket boundaries）的定义方式不同。我们实现了一个尽力而为的翻译，以尽量减少结果 Exponential Histogram 的精度损失。

技术实现的更多细节将在未来的博客文章中介绍。

下图示意翻译链路：

```
  ┌──────────────────────────┐
  │ Datadog Agent 插桩的应用 │
  │  Count / Gauge / Rate /  │
  │  Histogram / Distribution│
  └────────────┬─────────────┘
               │ Datadog 指标协议
               ▼
  ┌──────────────────────────────────────────┐
  │ Alloy / Collector                        │
  │                                          │
  │  otelcol.receiver.datadog                │
  │    Count/Rate ─▶ Sum                     │
  │    Gauge      ─▶ Gauge                   │
  │    Distribution ─▶ Exponential Histogram │
  │              │                           │
  │              ▼                           │
  │  otelcol.processor.deltatocumulative     │
  │    delta ──▶ cumulative（供 Prometheus） │
  │              │                           │
  │              ▼                           │
  │  otelcol.processor.batch                 │
  │              │                           │
  │              ▼                           │
  │  otelcol.exporter.otlp                   │
  └──────────────┬───────────────────────────┘
                 │ OTLP/HTTP
                 ▼
  ┌──────────────────────────────────────────┐
  │ Prometheus / Grafana Mimir / Grafana Cloud│
  └──────────────────────────────────────────┘
```

## 从 Datadog 指标到 Prometheus 指标

启用 Datadog receiver 后，collector 实际上就是在处理来自你那些用 Datadog 插桩的应用的 OpenTelemetry 指标。你可以从众多 collector exporter 中选择，把这些指标写入特定后端。不过我们建议使用[默认的 OTLP exporter](https://opentelemetry.io/docs/languages/sdk-configuration/otlp-exporter/)，让你的 pipeline 尽可能 OTel 原生。

需要特别注意的是，OpenTelemetry 规范定义了[两种不同的 temporality（时间性）](https://opentelemetry.io/docs/specs/otel/metrics/data-model/#temporality)。如果你打算写入 Prometheus、Mimir OSS 或 Grafana Cloud，需要用一个 processor 在两种 temporality 之间转换。

针对这类用例，我们构建并贡献了一个开源 processor，名为 [deltatocumulative processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/deltatocumulativeprocessor)。一旦 OTLP 指标从 Datadog receiver 出来并经过这个 processor，就可以通过 OTLP HTTP exporter 导出到 Prometheus 的原生 OTLP 端点，或其他系统（例如 Grafana Cloud）。

我们计划未来发布关于 deltatocumulative processor 的技术深度文章。

## 如何开始把 Datadog 指标翻译成 OTLP

我们预计上游评审流程会花几周时间，因为这需要与 OpenTelemetry 社区协调。同时，我们希望让你今天就能试用，因此把 receiver 与 processor 一起包含在 [Grafana Alloy v1.2.0](https://grafana.com/docs/alloy/v1.2/?pg=translate-datadog-metrics-into-otlp-with-the-opentelemetry-collector-and-grafana-alloy&plcmt=in-text) 中。

下面是一个 Alloy 配置示例：

```hcl
otelcol.processor.deltatocumulative "example" {
  max_stale = "5m"
  max_streams = 10000
  output {
    metrics = [otelcol.processor.batch.example.input]
  }
}

otelcol.processor.batch "example" {
  output {
    metrics = [otelcol.exporter.otlp.default.input]
  }
}

otelcol.receiver.datadog "example" {
  endpoint = "localhost:4444"
  output {
    metrics = [otelcol.processor.deltatocumulative.example.input]
  }
}
```

### 如何配置 Datadog Agent 向 Alloy 发送数据

你可以配置 Datadog Agent，把 Datadog 指标同时转发到 Alloy 与 Datadog。对于想试用的现有 Datadog 用户，我们推荐这种方式。

在你安装 datadog-agent 的地方添加以下环境变量，其中 port 是之前为 Datadog receiver 配置的端口。

```bash
DD_ADDITIONAL_ENDPOINTS='{"http://<alloy_endpoint>:": ["grafana-labs"]}'
```

你也可以通过更新配置 yaml 中的 Datadog URL，把 Datadog Agent 配置为把所有指标都转发到 Alloy：

```yaml
dd_url: http://<alloy_endpoint>:
```

或者通过环境变量：

```bash
DD_DD_URL=http://<alloy_endpoint>:
```

分步指南请查看我们的 [Alloy 文档](https://grafana.com/docs/alloy/v1.2/tasks/configure-alloy-to-use-datadog-receiver/?pg=translate-datadog-metrics-into-otlp-with-the-opentelemetry-collector-and-grafana-alloy&plcmt=in-text)。

## 告诉我们你的想法！

一如既往，欢迎并感谢社区反馈！如果你发现 receiver 的任何问题，请在 GitHub 的上游 [opentelemetry-collector-contrib 仓库](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/)提交 issue。

除了这个 Datadog 指标接入的新方案，Grafana Labs 还可以帮助客户把仪表盘、告警与 SLO 从 Datadog 自动迁移到 Grafana Cloud。这些迁移由我们专职的 Professional Services 团队主导，能大幅缩短一个在 Datadog 上投入很大的组织迁移到 Grafana Cloud 所需的时间。想了解更多，请联系[客户支持](https://grafana.com/contact?about=grafana-plugins&topic=enterprise-plugin&pg=blog&plcmt=body-txt&value=Datadog)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：这里最关键的概念是 **temporality**。OTLP 的 Sum 有 delta（增量）与 cumulative（累计）两种表示：Datadog 的 Count/Rate 天然是 delta 语义，而 Prometheus 的 counter 是 cumulative 语义。如果直接把 delta 写进 Mimir，会被当成新的计数器序列反复重置，导致 `rate()` 结果完全错误——这就是为什么必须插入 `deltatocumulative`。另外 `DD_ADDITIONAL_ENDPOINTS` 是「双写」模式：原生 Datadog 继续收数据，同时影子发一份给 Alloy，适合先验证再切换。

---

## 总结

**关键结论**

- 同时，我们希望让你今天就能试用，因此把 receiver 与 processor 一起包含在 Grafana Alloy v1.2.0 中
- receiver 编写的代码最初来自一个支持大客户迁移的项目
- 不过我们建议使用默认的 OTLP exporter，让你的 pipeline 尽可能 OTel 原生

**行文脉络**

- 把 Datadog 指标翻译为 OTLP：工作原理
- 从 Datadog 指标到 Prometheus 指标
- 如何开始把 Datadog 指标翻译成 OTLP
- 告诉我们你的想法！

*（本段由正文结构与核心要点自动整理。）*
