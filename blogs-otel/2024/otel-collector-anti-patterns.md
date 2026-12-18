# OpenTelemetry Collector 反模式

> 原文标题：OpenTelemetry Collector Antipatterns
> 原文链接：https://opentelemetry.io/blog/2024/otel-collector-anti-patterns/
> 发布日期：文中未注明

---

## 核心要点

- 在 gateway 模式 下，遥测数据被发送到负载均衡器，负载均衡器再决定如何在一个 Collector 池中分配负载
- 通过 OpenTelemetry Collector 发送
- Collector 允许你接收各种格式的数据并转换为所需导出格式。 这在从其他遥测解决方案过渡到 OTel 时非常方便
- OpenTelemetry Collector 是我最喜欢的 OpenTelemetry（OTel）组件之一
- 它是一个灵活而强大的数据管道，允许你从一个或多个来源接收 OTel 数据，对其进行转换（包括批处理、过滤和脱敏），并导出到一个或多个可观测性后端进行分析

## 导读

在 gateway 模式 下，遥测数据被发送到负载均衡器，负载均衡器再决定如何在一个 Collector 池中分配负载；通过 OpenTelemetry Collector 发送；Collector 允许你接收各种格式的数据并转换为所需导出格式。 这在从其他遥测解决方案过渡到 OTel 时非常方便。全文分 2 个小节展开。

---

![建在海滨山背景中的高脚屋](https://opentelemetry.io/blog/2024/otel-collector-anti-patterns/house-on-stilts.jpg)

[OpenTelemetry Collector](https://opentelemetry.io/docs/collector) 是我最喜欢的 OpenTelemetry（OTel）组件之一。它是一个灵活而强大的数据管道，允许你从一个或多个来源接收 OTel 数据，对其进行转换（包括批处理、过滤和脱敏），并导出到一个或多个可观测性后端进行分析。它是厂商中立的。它是可扩展的，意味着你可以为它创建自己的自定义组件。有什么理由不喜欢呢？

不幸的是，就像许多工具一样，也很容易陷入一些坏习惯。今天，我将深入探讨五个 OpenTelemetry Collector 反模式，以及如何避免它们。让我们开始吧！

## 反模式

### 1- 不当使用 Collector 部署模式

仅仅使用 Collector 是不够的。还要看 Collector 在组织内是*如何*部署的。没错——Collector，复数。因为一个通常不够。

Collector 有两种部署模式：agent 模式和 gateway 模式，两者都需要。

在 [agent 模式](https://opentelemetry.io/docs/collector/deploy/agent/) 下，Collector 位于应用旁边或与应用同一主机上。

![OTel Collector Agent 模式](https://opentelemetry.io/blog/2024/otel-collector-anti-patterns/otel-collector-agent.png)

在 [gateway 模式](https://opentelemetry.io/docs/collector/deploy/gateway/) 下，遥测数据被发送到负载均衡器，负载均衡器再决定如何在一个 Collector 池中分配负载。由于你有一个 Collector 池，如果池中一个 Collector 故障，池中的其他 Collector 可以接管。这保证数据无中断地流向你的目的地。Gateway 模式通常按集群、数据中心或区域部署。

![OTel Collector Gateway 模式](https://opentelemetry.io/blog/2024/otel-collector-anti-patterns/otel-collector-gateway.png)

那么该用哪种？agent 和 gateway 都用。

如果你在为应用采集遥测数据，在应用旁边放置一个 Collector agent。如果你在为基础设施采集数据，在基础设施旁边放置一个 Collector agent。无论做什么，都不要用单个 Collector 采集所有基础设施和应用的遥测数据。这样，如果一个 Collector 故障，其余的遥测采集不受影响。

然后，Collector agent 的遥测数据可以发送到 Collector gateway。由于 gateway 位于负载均衡器之后，你导出遥测数据时就没有单点故障，通常导出到你的可观测性后端。

下图示意 agent + gateway 的典型两层部署：

```
        应用/主机                  Collector Agent 层                Collector Gateway 层             后端
        ┌──────────┐   OTLP    ┌──────────────┐   OTLP    ┌────────────────────┐   OTLP    ┌────────┐
        │ 应用 A    │──────────▶│ agent (agent)│──────────▶│  gateway (LB 后的  │──────────▶│ Jaeger/│
        │ 应用 B    │──────────▶│ agent         │──────────▶│  池：gw1 gw2 gw3)  │           │Tempo/  │
        │ 主机 metrics│─────────▶│ agent         │──────────▶│                    │           │Prom... │
        └──────────┘            └──────────────┘           └────────────────────┘           └────────┘
                                  单点故障隔离                  负载均衡 + 高可用
```

_结论：_ 拥有正确的 Collector 部署配置，将数据发送到可观测性后端，可确保遥测采集基础设施具有更高的可用性。

### 2- 不监控你的 Collector

部署多个 Collector agent 和一个 Collector gateway 很好，但还不够。如果能知道某个 Collector 何时出故障或数据何时被丢弃，岂不更好？这样你就能在事态升级之前采取行动。这就是监控 Collector 的价值所在。

但如何监控 Collector 呢？OTel Collector 已经会发出
[用于自身监控的 metrics](https://opentelemetry.io/docs/collector/internal-telemetry/#use-internal-telemetry-to-monitor-the-collector)。这些 metrics 可以发送到你的可观测性后端进行监控。

### 3- 不使用合适的 Collector 发行版（或不自建发行版）

OpenTelemetry Collector 有两个官方发行版：
[Core](https://github.com/open-telemetry/opentelemetry-collector) 和
[Contrib](https://github.com/open-telemetry/opentelemetry-collector-contrib)。

Core 发行版是一个精简的 Collector 发行版，供 OTel 开发者开发和测试。它包含一组基础的
[extensions](https://opentelemetry.io/docs/collector/configuration/#service-extensions)、
[connectors](https://opentelemetry.io/docs/collector/configuration/#connectors)、
[receivers](https://opentelemetry.io/docs/collector/configuration/#receivers)、
[processors](https://opentelemetry.io/docs/collector/configuration/#processors) 和
[exporters](https://opentelemetry.io/docs/collector/configuration/#exporters)。

Contrib 发行版面向非 OTel 开发者进行实验和学习。它扩展了 Core 发行版，并包含由第三方（包括厂商和个人社区成员）创建的、对广大 OpenTelemetry 社区有用的组件。

Core 和 Contrib 单独都不适合用于你的生产工作负载。仅使用 Core 太精简，无法满足组织需求。（尽管它的组件是绝对需要的！）虽然许多 OpenTelemetry 实践者在各自组织内部部署 Contrib，但它包含许多组件，你可能不需要每一个 exporter、receiver、processor、connector 和 extension。那样会过度臃肿，你的 Collector 实例会变得不必要地臃肿，可能增加攻击面。

但如何挑选你需要的组件呢？答案是构建你自己的发行版，你可以使用一个叫
[OpenTelemetry Collector Builder](https://opentelemetry.io/docs/collector/extend/ocb/)（OCB）的工具来完成。此外，在某些时候，你可能需要创建自己的自定义 Collector 组件，例如 processor 或 exporter。OCB 允许你集成你的自定义组件，并挑选你需要的 Contrib 组件。

> 💡 **译注**：OCB（OpenTelemetry Collector Builder）是官方工具，用于从 Core + Contrib 组件中按需组装出自定义的 Collector 二进制发行版。

还值得一提的是，一些厂商构建了自己的
[Collector 发行版](https://opentelemetry.io/ecosystem/distributions/)。这些是 OTel Collector 发行版，其 Collector 组件由该厂商专门策划。它们可能是自定义、厂商开发组件与精选 Collector Contrib 组件的组合。使用厂商特定发行版可确保你只使用所需的 Collector 组件，再次减少整体臃肿。

_结论：_ 使用合适的发行版可减少臃肿，让你只包含所需的 Collector 组件。

### 4- 不更新你的 Collector

这一条简短而甜美。保持软件最新很重要，Collector 也不例外！通过定期更新 Collector，你可以保持最新版本，从而利用新功能、bug 修复、性能改进和安全修复。

### 5- 不在合适的地方使用 OpenTelemetry Collector

OpenTelemetry 允许你以两种方式之一将遥测信号从应用发送到可观测性后端：

- [直接从应用发送](https://opentelemetry.io/docs/collector/deploy/other/no-collector/)
- [通过 OpenTelemetry Collector 发送](https://opentelemetry.io/docs/collector/)

对于非生产系统，"直接从应用发送"遥测数据在你开始使用 OpenTelemetry 时完全没问题，但对于生产系统，这种方式既不适合也不推荐。相反，
[OpenTelemetry 文档建议使用 OpenTelemetry Collector](https://opentelemetry.io/docs/collector/#when-to-use-a-collector)。为什么呢？

[根据 OTel 文档](https://opentelemetry.io/docs/collector/#when-to-use-a-collector)，Collector
"允许你的服务快速卸载数据，Collector 可以负责额外处理，如重试、批处理、加密，甚至敏感数据过滤。"

查看一些额外的 Collector 好处：

- **Collector 可以增强应用发出的遥测质量，同时降低成本。** 例如：对 span 进行采样以降低成本、用额外元数据丰富遥测，以及生成新遥测（如从 span 派生的 metrics）。
- **使用 Collector 接收遥测数据，便于更换新后端或以不同格式导出数据。** 如果我们想改变遥测处理或导出方式，该更改发生在一个地方（即 Collector！），而不是为组织中的多个应用进行相同更改。
- **Collector 允许你接收各种格式的数据并转换为所需导出格式。** 这在从其他遥测解决方案过渡到 OTel 时非常方便。
- **Collector 允许你接收非应用遥测。** 这包括来自 Azure、Prometheus 和 Cloudwatch 等基础设施的日志和非应用 metrics。

话虽如此，也有一些用例下人们不想或不能使用 Collector。例如，在边缘从 IoT 设备采集数据时，考虑到该边缘资源可能有限，直接把数据发送到可观测性后端可能更好，而不是使用本地 Collector。

_结论：_ 作为一般规则，使用 OpenTelemetry Collector 可为你管理遥测数据提供额外的灵活性。

## 最终思考

OpenTelemetry Collector 是一个强大而灵活的工具，用于接收、处理和导出 OpenTelemetry 数据。通过充分利用它并避免这五个陷阱，你的组织可以在实现可观测性卓越的道路上迈出坚实一步。

---

## 总结

**关键结论**

- 在 gateway 模式 下，遥测数据被发送到负载均衡器，负载均衡器再决定如何在一个 Collector 池中分配负载
- 通过 OpenTelemetry Collector 发送
- Collector 允许你接收各种格式的数据并转换为所需导出格式。 这在从其他遥测解决方案过渡到 OTel 时非常方便

**行文脉络**

- 反模式
- 最终思考

*（本段由正文结构与核心要点自动整理。）*
