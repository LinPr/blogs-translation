# Profiling 现状

> 原文标题：The State of Profiling
> 原文链接：<https://opentelemetry.io/blog/2024/state-profiling/>
> 发布日期：2024（文中未明确完整日期）

---

## 核心要点

- 在六个多月前，OpenTelemetry 宣布支持 profiling 信号
- 虽然该信号仍在开发中，尚不建议用于生产环境，但 Profiling SIG 在多个方面取得了实质性进展
- 降低成本（通过减少 CPU/内存使用）
- CPU 使用情况：哪些函数消耗了最多 CPU 时间
- 内存分配：哪里分配了内存，是否有内存泄漏
- 调用栈：函数调用关系和频率

## 导读

大约六个多月前，OpenTelemetry 宣布了[对 profiling 信号的支持](https://opentelemetry.io/blog/2024/profiling/)。虽然该信号仍处于开发阶段、尚不推荐用于生产，但 Profiling SIG 已在多个方面取得了实质性进展。（全文分 5 个小节展开。）

---

本文总结 Profiling SIG 在过去六个月取得的进展。

> 💡 **译注**：
> - **Profiling（性能剖析）**：持续采集程序运行时调用栈快照的技术，用于分析 CPU、内存等资源消耗在代码中的分布。它是继 traces、metrics、logs 之后 OpenTelemetry 正在加入的第四类信号（4th signal）。
> - **SIG（Special Interest Group，特别兴趣小组）**：OpenTelemetry 社区中围绕某一领域（如 Profiling、Collector 等）协作的子工作组。

## OTLP 改进

在 [v1.3.0](https://github.com/open-telemetry/opentelemetry-proto/releases/tag/v1.3.0) 中，Profiles 作为新的信号类型加入了 OTLP，不过由于仍在持续修改，该部分仍标记为不稳定。

我们最初打算与 [pprof](https://github.com/google/pprof) 保持线路兼容（wire compatibility），但该目标被证明不切实际，因此 Profiling SIG [决定](https://github.com/open-telemetry/opentelemetry-proto/issues/567#issuecomment-2286565449) 重构协议，不再追求与 pprof 的严格兼容，而是转向可转换性（convertibility）——与我们为其他信号所做的一样。这一转变仍在进行中，并对协议的 profiling 部分造成若干破坏性变更。注意，这不会影响占 OTLP 协议大部分的稳定部分，如 metrics、spans、logs、resources 等。

## eBPF agent 改进

今年六月，[Elastic 捐赠的 Continuous Profiling Agent](https://opentelemetry.io/blog/2024/elastic-contributes-continuous-profiling-agent/) 正式完成交接。此后，[opentelemetry-ebpf-profiler](https://github.com/open-telemetry/opentelemetry-ebpf-profiler) 仓库中改进不断。

> 💡 **译注**：**eBPF**（extended Berkeley Packet Filter）是 Linux 内核中的可编程虚拟机，允许在不修改内核源码、不加载内核模块的情况下运行沙箱程序。在可观测性领域常用于以极低开销采集系统级数据（网络、CPU profile 等）。

我们对 eBPF agent 的下一个目标是让它作为 Collector 的 receiver 运行。一旦完成，Collector 就能以 agent 方式运行在每个节点上，采集该主机的 profiles 并通过 OTLP 转发。这种架构让我们可以把 agent 中并非严格属于 profiling 的部分（如获取主机元数据和系统指标）抽取出来，移到 processor 中，使 agent 更轻量、更模块化。

> 💡 **译注**：**Receiver / Processor / Exporter** 是 Collector pipeline 的三类组件——receiver 负责接收数据，processor 负责处理/加工数据，exporter 负责把数据发送到后端。

## Collector 支持

自 [v0.112.0](https://github.com/open-telemetry/opentelemetry-collector/releases/tag/v0.112.0) 起，OpenTelemetry Collector 已能接收、处理和导出 profiling 数据，并支持通过 OTLP 摄取和导出 profiles。

你可以在 Collector 中启用 `service.profilesSupport` [feature gate](https://github.com/open-telemetry/opentelemetry-collector/blob/9b978f74f37af17e18896b297dd7d929b362674b/featuregate/README.md?from_branch=main#controlling-gates) 后，使用类似以下配置来通过 OTLP 摄取和导出数据：

```yaml
receivers:
  otlp:
    protocols:
      grpc:
exporters:
  otlp:
    endpoint: 'localhost:4317'
service:
  pipelines:
    profiles:
      receivers: [otlp]
      exporters: [otlp]
```

虽然该功能现在就可在 Collector 中使用，但我们尚不建议在生产中这样做：它仍在密集开发中，预计还会有破坏性变更（例如上文提到的 OTLP 相关变更）。

不过，Collector 中的这一支持意味着任何 Collector 的 receiver、processor 或 exporter 现在都可以开始添加 profiles 支持，我们强烈鼓励这样做——这既有助于未来更顺畅地集成，也能尽早发现潜在问题。如果你想报告 bug 或在此方向上贡献，可以在 [contrib 仓库中查看相关 issue](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22+label%3Adata%3Aprofiles)。

## Semantic Conventions 与规范

为提升互操作性，Profiling SIG 还推进了 [OpenTelemetry Profiling 的 Semantic Conventions](https://opentelemetry.io/docs/specs/semconv/registry/attributes/profile/)。此外还有正在进行的工作，旨在引入 [profiling 的 OpenTelemetry 规范](https://github.com/open-telemetry/opentelemetry-specification/pull/4197)。这项工作将持续推进，应能促成 profiling 在不同平台、工具及其他 OTel 信号间的广泛采用。

> 💡 **译注**：**Semantic Conventions（语义约定）** 为遥测属性定义标准名称与含义，保证跨实现的一致性。当某一约定达到"stable（稳定）"里程碑时，意味着它向后兼容、不会在未来以破坏性方式变更。

## 下一步？

OpenTelemetry 对 profiles 的支持推进非常快，虽然距离提供稳定信号仍有一段路，但我们很高兴地报告：大家可以开始动手试用，并将其集成到自己的模块中。

如果你有兴趣推动 profiling 前进，或在集成中遇到问题，Profiling SIG 始终乐于获取或提供帮助。

你可以在 CNCF Slack 的 [#otel-profiles](https://cloud-native.slack.com/archives/C03J794L0BV) 频道找到我们。

---

下面用一幅 ASCII 图概览当前 profiling 信号在 OTel 各组件中的位置：

```
       应用进程 (eBPF agent 采样调用栈)              OTel Collector                   后端
  ┌───────────────────────────────────┐   OTLP   ┌───────────────────────┐   OTLP  ┌──────────────┐
  │ opentelemetry-ebpf-profiler       │ ────────▶│ receiver (otlp)        │────────▶│ Pyroscope /  │
  │  - 持续采集 stack samples          │          │ → processor            │         │ Grafana /    │
  │  - 未来目标：作为 Collector        │          │ → exporter (otlp)       │         │ Parca /      │
  │    receiver 运行                   │          └───────────────────────┘         │ Tempo ...    │
  └───────────────────────────────────┘                                            └──────────────┘
          │ profiles pipeline (feature gate: service.profilesSupport) │
          └───────────────────────────────────────────────────────────┘
            （协议部分尚不稳定；metrics/spans/logs/resources 等稳定部分不受影响）
```

---

## 总结

**关键结论**

- 在六个多月前，OpenTelemetry 宣布支持 profiling 信号
- 虽然该信号仍在开发中，尚不建议用于生产环境，但 Profiling SIG 在多个方面取得了实质性进展
- 降低成本（通过减少 CPU/内存使用）

**行文脉络**

- OTLP 改进
- eBPF agent 改进
- Collector 支持
- Semantic Conventions 与规范
- 下一步？

*（本段由正文结构与核心要点自动整理。）*
