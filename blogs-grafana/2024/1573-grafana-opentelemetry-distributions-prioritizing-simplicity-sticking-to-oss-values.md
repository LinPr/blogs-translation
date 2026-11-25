# Grafana OpenTelemetry distribution：优先简洁，坚守 OSS 价值观

> 原文标题：Grafana OpenTelemetry distributions: prioritizing simplicity, sticking to OSS values
> 原文链接：https://grafana.com/blog/grafana-opentelemetry-distributions-prioritizing-simplicity-sticking-to-oss-values/
> 发布日期：2024-09-20

---


## 核心要点

- 快速修复 bug：我们希望能快速修 bug，而这只在你掌控发布周期时才可能做到
- OpenTelemetry（OTel）项目提供了大量组件与 instrumentation，支持不同语言与不同遥测信号
- 为此，我们把 micrometer bridge 改为 上游默认关闭（之前是默认开启，但很多用户并不知道这个设置），这使典型应用的指标量减少了一半以上
- 成本效率：通过让用户丢弃无用的指标，我们希望提供更具成本效益的方案
- 下图示意 distribution 与上游 OTel 的关系——distribution 不替换上游，只在其上做「预置默认值」

## 导读

[OpenTelemetry](https://grafana.com/opentelemetry-report/?pg=grafana-opentelemetry-distributions-prioritizing-simplicity-sticking-to-oss-values&plcmt=in-text)（OTel）项目提供了大量组件与 instrumentation，支持不同语言与不同遥测信号。（全文分 3 个小节展开。）

---

然而，这种灵活性也可能让人不知所措，新用户常常难以选出正确的组件，也难以针对自己的具体用例正确配置它们。为解决这个问题，OpenTelemetry 定义了 [distribution](https://opentelemetry.io/docs/concepts/distributions/) 的概念——即经过裁剪和定制的 OpenTelemetry 组件版本。

在 Grafana Labs，我们致力于 OpenTelemetry，也致力于让可观测性更易获得。因此我们很高兴地宣布，Grafana OpenTelemetry distribution 面向 [Java](https://github.com/grafana/grafana-opentelemetry-java) 和 [.NET](https://github.com/grafana/grafana-opentelemetry-dotnet) 的版本正式可用（general availability）。

如果你只想快速上手，可以在 [Grafana Cloud Application Observability 快速开始](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/setup/quickstart/?pg=grafana-opentelemetry-distributions-prioritizing-simplicity-sticking-to-oss-values&plcmt=in-text)中找到说明。

本文分享 Grafana distribution 背后的故事，让你一窥其中的思考过程与技术决策。我们希望这种透明度能帮你理解我们 distribution 的价值，也展示我们作为 OpenTelemetry 项目积极参与者的承诺。

> 💡 **译注**：OpenTelemetry 的 distribution 指「基于上游 OTel 组件，加上厂商自己的默认配置、额外 instrumentation、打包脚本」的定制发行版。它不同于 fork：上游代码不变，只是预置了更合理的默认值（例如自动填 `service.instance.id`、简化认证）。

## Grafana distribution 背后的动机

我们决定打造 Grafana OTel distribution，主要出于几个关键因素：

- **快速修复 bug**：我们希望能快速修 bug，而这只在你掌控发布周期时才可能做到。
- **易用性**：我们意识到，要把上游的 instrumentation 方案配置成能与 Grafana Cloud Application Observability 无缝协作是很困难的。例如 `service.instance.id` 在区分来自各个实例的遥测数据时很重要，但上游并没有这个字段。
- **成本效率**：通过让用户丢弃无用的指标，我们希望提供更具成本效益的方案。

下图示意 distribution 与上游 OTel 的关系——distribution 不替换上游，只在其上做「预置默认值」：

```
                    ┌──────────────────────────────┐
                    │  OpenTelemetry upstream      │
                    │  API + SDK + instrumentation │
                    └───────────────┬──────────────┘
                                    │ 原样依赖
                                    ▼
                    ┌──────────────────────────────┐
                    │  Grafana distribution        │
                    │  · 默认 resource attributes  │
                    │  · 认证 header 预置          │
                    │  · metric 裁剪默认值         │
                    │  · 更快的 bug fix 节奏       │
                    └───────────────┬──────────────┘
                                    │ OTLP
                                    ▼
                    ┌──────────────────────────────┐
                    │  Grafana Cloud               │
                    │  Application Observability   │
                    └──────────────────────────────┘
```

## 我们如何克服各种开发挑战

在构建这些 distribution 时，我们遇到了一个意想不到的悖论：把它们简化、做得更易用，反而让用户更难切换回上游版本。这实际上把用户锁在了我们的 distribution 里，违背了我们的开源原则——我们的核心价值观之一就是「[OSS 在我们的 DNA 里](https://grafana.com/oss/?pg=grafana-opentelemetry-distributions-prioritizing-simplicity-sticking-to-oss-values&plcmt=in-text)」。

因此，我们做了若干决策，确保用户不会被锁定。其中一项关键改动发生在 OpenTelemetry [规范](https://github.com/open-telemetry/semantic-conventions/pull/312)本身。我们发现在生成 **service instance ID** 这件事上规范存在空白——这个 ID 用于在横向扩展的服务中区分各个实例。通过向规范贡献改动（这场讨论持续了数月），并在 [Java](https://github.com/open-telemetry/opentelemetry-java/pull/6226) 中实现一个自动填充该值的生成器，我们不仅提升了自家 distribution 的易用性，也让整个 OpenTelemetry 社区受益。如果上游没有这项改动，用户就必须手动填充 service instance ID，才能识别来自各个实例的遥测数据。

我们重点关注的另一个领域是**认证**。我们把认证流程简化为由我们的 UI 生成上游标准 header，而不是要求使用 Grafana 专有的环境变量（例如 `GRAFANA_CLOUD_INSTANCE_ID`）。这项改动让用户更容易在我们的 distribution 与上游版本之间切换，因为他们不再需要处理 Grafana 专有配置。我们甚至还发现了 [OTel 规范中的一处空白](https://github.com/open-telemetry/opentelemetry-specification/issues/3832)——`OTEL_EXPORTER_OTLP_HEADERS` 的值是否需要 URL 编码这一点是模糊的。这一发现促成了多个 PR，用来对齐 .NET、Java、PHP、Rust 与 C++ 各 OTel SDK 的行为。

最后，我们处理了**指标过载**问题。采集过多指标会给用户带来不必要的成本与复杂度。为此，我们把 micrometer bridge 改为 [上游默认关闭](https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/main/CHANGELOG.md#%EF%B8%8F%EF%B8%8F-breaking-changes-%EF%B8%8F%EF%B8%8F)（之前是默认开启，但很多用户并不知道这个设置），这使典型应用的指标量减少了一半以上。这项改动让用户对自己的可观测性数据拥有更多控制权，也有助于确保只采集必要的指标。

通过这些努力，我们在易用性与灵活性之间取得了更好的平衡。得益于内部的努力与对上游的贡献，我们相信用户可以在我们的 distribution 与上游 OpenTelemetry SDK 之间轻松切换。

## 一段关于创新、学习与社区的旅程

通过优先考虑简洁与开源价值观，我们致力于打造能惠及更广泛可观测性社区的方案。

为 OTel 创建 Grafana distribution 是一段关于创新、学习与社区协作的旅程。通过解决关键挑战并聚焦用户需求，我们在简化可观测性实践方面迈出了重要一步。我们也感到，由于对发布周期有了更强的掌控，我们能更好地为用户修 bug。展望未来，我们将继续改进我们的方案，始终把开源社区与用户的最大利益放在心上。

今天就开始使用 [Java](https://github.com/grafana/grafana-opentelemetry-java) 与 [.NET](https://github.com/grafana/grafana-opentelemetry-dotnet) distribution，帮助你更好地理解应用的表现吧。我们迫不及待想看到 Grafana 社区如何把它们用起来。

---

## 总结

**关键结论**

- 快速修复 bug：我们希望能快速修 bug，而这只在你掌控发布周期时才可能做到
- OpenTelemetry（OTel）项目提供了大量组件与 instrumentation，支持不同语言与不同遥测信号
- 为此，我们把 micrometer bridge 改为 上游默认关闭（之前是默认开启，但很多用户并不知道这个设置），这使典型应用的指标量减少了一半以上

**行文脉络**

- Grafana distribution 背后的动机
- 我们如何克服各种开发挑战
- 一段关于创新、学习与社区的旅程

*（本段由正文结构与核心要点自动整理。）*
