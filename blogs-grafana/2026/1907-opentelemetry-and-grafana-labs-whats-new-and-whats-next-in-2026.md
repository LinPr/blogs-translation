# OpenTelemetry 与 Grafana Labs：2026 年的新进展与下一步

> 原文标题：OpenTelemetry and Grafana Labs: What's new and what's next in 2026
> 原文链接：https://grafana.com/blog/opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2026/
> 发布日期：2026-01-14

---


## 核心要点

- 过去 12 个月，社区尤其聚焦于让应用插桩更容易，以及产出可落地的遥测数据
- .NET SDK 增加了对 .NET 10 和 NLog 插桩的支持，并正朝着 SQL Server 数据库稳定性努力
- 这个开源时间序列数据库现在还支持 OTLP 写入的部分成功响应（HTTP 200），确保数据流不会因为轻微的校验错误而中断
- 对许多团队来说，2024 年是问"OpenTelemetry 能做这个吗？
- 2025 年，社区用一个响亮的"能"作答，走出实验阶段，聚焦于实践中最重要的东西：稳定性、易用性和跨项目兼容性

## 导读

对许多团队来说，2024 年是问"OpenTelemetry 能做*这个*吗？"的一年。2025 年，社区用一个响亮的"能"作答，走出实验阶段，聚焦于实践中最重要的东西：稳定性、易用性和跨项目兼容性。（全文分 2 个小节展开。）

---

这股势头如今为 [OpenTelemetry](https://opentelemetry.io/) 在 2026 年的发展铺好了舞台。

Grafana Labs 完全致力于开源 OpenTelemetry 项目，有多位 Grafanista（包括我自己）在积极维护和贡献。从某些 Semantic Conventions 的稳定化，到推出 OpenTelemetry eBPF Instrumentation，下面回顾 2025 年 OpenTelemetry 项目的一些关键里程碑，并展望接下来的方向。

## 2025 年 OpenTelemetry 的技术里程碑

通过新能力和既有能力的成熟，OpenTelemetry 持续获得势头并成长。过去 12 个月，社区尤其聚焦于让应用插桩更容易，以及产出可落地的遥测数据。

### OpenTelemetry eBPF Instrumentation

2025 年，Grafana Labs [捐赠了 Beyla](https://grafana.com/blog/opentelemetry-ebpf-instrumentation-beyla-donation/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2026&plcmt=in-text)——那个基于 eBPF 的开源零代码插桩工具——给 OpenTelemetry，新项目名为 [OpenTelemetry eBPF Instrumentation](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation)（通常简称 OBI）。这标志着开源社区中零代码 eBPF 插桩演进的一个重要里程碑；自捐赠以来，eBPF 插桩的开发[明显提速](https://opentelemetry.io/blog/2025/obi-announcing-first-release/)，新协议不断加入、质量持续改进等等。

### Semantic Conventions 稳定化

OpenTelemetry 的一个重要部分是标准化如何描述不同种类的操作、组件和数据。这主要通过 OpenTelemetry [Semantic Conventions](https://opentelemetry.io/docs/concepts/semantic-conventions/) 实现。

2025 年，社区把 Database Semantic Conventions [标记为 stable](https://github.com/open-telemetry/semantic-conventions/pull/2199)，这意味着无论你用的是 PostgreSQL、MySQL 还是其他数据库，你的遥测在不同插桩之间看起来、行为起来都一致。

Declarative Configuration（声明式配置）方面也有[大量进展](https://opentelemetry.io/blog/2025/declarative-config/)，它正接近稳定，让我们更接近这样一个世界：OTel SDK 可以通过简单的 YAML 文件配置，而不是复杂代码。目前可以在几个 SDK 中找到该功能的不同实现程度：[Java、Go、PHP、JavaScript 和 C++](https://github.com/open-telemetry/opentelemetry-specification/blob/main/spec-compliance-matrix.md#declarative-configuration)。

### 其他值得注意的更新

OpenTelemetry 项目在 2025 年有超过 4000 名贡献者，一篇博客实在很难覆盖每一处更新。不过，以下是过去一年中另外一些值得注意的增强：

- 创建了 [Instrumentation Explorer](https://github.com/open-telemetry/community/blob/main/projects/ecosystem-explorer.md)，帮助你检查插桩、查看产生的遥测，并比较不同版本和配置下的行为。Java 已完成概念验证，其他语言将逐步加入。
- [.NET SDK](https://github.com/open-telemetry/opentelemetry-dotnet) 增加了对 .NET 10 和 NLog 插桩的支持，并正朝着 SQL Server 数据库稳定性努力。
- [JavaScript SDK](https://github.com/open-telemetry/opentelemetry-js) 现在完全兼容稳定的 HTTP 和 Database Semantic Conventions。
- [Rust SDK Tower 包](https://github.com/open-telemetry/opentelemetry-rust-contrib/tree/main/opentelemetry-instrumentation-tower) 已具备 HTTP Server Metrics Semantic Convention 的稳定实现。
- 增加了对复杂属性规范（complex attributes）的支持，并持续推进文档本地化。
- 你现在可以在 [Prometheus OTLP endpoint](https://grafana.com/blog/2025/05/20/opentelemetry-with-prometheus-better-integration-through-resource-attribute-promotion?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2026&plcmt=in-text) 中，把一组预定义的 OpenTelemetry resource attributes 提升为 metric labels。

## Grafana Labs 中的 OpenTelemetry

在 Grafana Labs 持续直接贡献 OpenTelemetry 项目的同时，我们也优先在产品与开源项目中构建并扩展 OTel 兼容性。从原生 OTLP 摄入到高级 fleet 管理，以下是我们在 2025 年的一些实践。

### 数据库增强

[Loki](https://grafana.com/oss/loki/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2026&plcmt=in-text) 已被重构为[使用 OpenTelemetry tracing 库](https://github.com/grafana/loki/pull/17859)，不再使用 OpenTracing 库。

[Mimir](https://grafana.com/oss/mimir/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2026&plcmt=in-text) 显著提升了 OTLP 摄入性能，包括[多可用区 OTLP 摄入](https://grafana.com/docs/opentelemetry/ingest/multi-zone/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2026&plcmt=in-text)，并增加了对未翻译 metric 与 label 名称的支持。这个开源时间序列数据库现在还支持 OTLP 写入的部分成功响应（HTTP 200），确保数据流不会因为轻微的校验错误而中断。

### Fleet Management

管理几个 collector 很容易，管理几千个则不然。[Grafana Fleet Management](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2026&plcmt=in-text) 是 Grafana Cloud 的一项功能，让你可以大规模管理 collector 部署，帮助解决这一可伸缩性挑战。

最近，我们在 Fleet Management 中开放了 OpAMP（Open Agent Management Protocol）支持的私有预览，让你可以管理更多种 OpenTelemetry Collector 发行版。

### 性能与 UX 改进

得益于让 Prometheus "schema-aware"（模式感知）的设计工作，Mimir 中的 PromQL 查询现在可以容忍 schema 演进，确保当你的 OTel 数据结构变化时仪表盘不会挂。

我们也为 [OpenTelemetry Demo](https://github.com/open-telemetry/opentelemetry-demo) 贡献了改进，更新了 OpenTelemetry 配置、Grafana 仪表盘和 Prometheus 告警。这些增强支持基础设施与应用监控，也支持对 OpenTelemetry Collector 自身的监控。

下面是 OpenTelemetry Demo 新增的轻量 APM 仪表盘示例：

下图概览 2025 年 OTel 生态与 Grafana 产品之间的双向流动：

```
        OpenTelemetry 项目                    Grafana 侧
  ┌───────────────────────────┐      ┌───────────────────────────────┐
  │ OBI（前身 Beyla）         │◀─────│ Grafana Labs 捐赠 Beyla       │
  │ Declarative Config        │─────▶│ SDK 用 YAML 配置              │
  │ Database SemConv = stable │─────▶│ 跨插桩一致的 DB 遥测          │
  │ Instrumentation Explorer  │      │                               │
  └───────────────────────────┘      │ Loki：改用 OTel tracing 库    │
                                     │ Mimir：多 AZ OTLP、schema 感知│
                                     │ Fleet Mgmt：OpAMP（私有预览） │
                                     └───────────────────────────────┘
```

> 💡 **译注**：这里有两处容易混淆的概念。其一是 **Semantic Conventions 稳定化**：它稳定的是"属性命名约定"，而不是某个 SDK 的实现——只有约定稳定，不同语言、不同插桩产出的遥测才能被同一套查询和仪表盘消费。其二是 **Declarative Configuration**：它把 SDK 初始化从"写代码 new 一堆 provider"改成"读一个 YAML"，这对需要在多个服务里统一配置采样式、导出端点的大型组织意义更大。

---

## 总结

**关键结论**

- 过去 12 个月，社区尤其聚焦于让应用插桩更容易，以及产出可落地的遥测数据
- .NET SDK 增加了对 .NET 10 和 NLog 插桩的支持，并正朝着 SQL Server 数据库稳定性努力
- 这个开源时间序列数据库现在还支持 OTLP 写入的部分成功响应（HTTP 200），确保数据流不会因为轻微的校验错误而中断

**行文脉络**

- 2025 年 OpenTelemetry 的技术里程碑
- Grafana Labs 中的 OpenTelemetry

*（本段由正文结构与核心要点自动整理。）*
