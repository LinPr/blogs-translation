# OpenTelemetry in Focus，2023 年 1 月

> 原文标题：OpenTelemetry in Focus, January 2023
> 原文链接：<https://opentelemetry.io/blog/2023/otel-in-focus-01/>
> 发布日期：2023-01（文中未明确完整日期）

---

## 核心要点

- 这是 "OpenTelemetry In Focus" 系列的首期博客，旨在提供重要发布、路线图更新和社区新闻的概览
- 该系列聚焦核心组件，包括规范、数据格式、工具以及最流行的 API/SDK
- 本期内容涵盖 2023 年 1 月的主要版本发布、项目更新和即将举行的活动

## 导读

欢迎来到《OpenTelemetry In Focus》第一期！本博客旨在提供重要发布、路线图更新和社区新闻的概览。本系列会聚焦我们的核心组件，例如规范（specification）、数据格式、工具，以及最流行的 API/SDK。（全文分 3 个小节展开。）

---

你是 maintainer，想在这里被报道吗？请通过 [邮件联系 Austin Parker](mailto:austin@lightstep.com)，或在 [CNCF Slack 的 #otel-comms](https://cloud-native.slack.com/archives/C02UN96HZH6) 频道留言。

## 发布与更新

新年新代码！以下仓库本月发布了新版本。每个版本的详细内容请查看完整 release notes。

- [Specification v1.17.0](https://github.com/open-telemetry/opentelemetry-specification/releases/tag/v1.17.0) 已发布！其中包括 Jaeger exporter 的弃用通知、直方图数据模型稳定化、语义约定的变更，以及若干其他改动。
- [Go v1.12.0/v0.35.0](https://github.com/open-telemetry/opentelemetry-go/releases/tag/v1.12.0) 是一个重要版本，更新了语义约定和度量指标（metric instruments），并修复了一批 bug。
- [JavaScript](https://github.com/open-telemetry/opentelemetry-js/releases) 发布了 API v1.4.0、core v1.9.0 以及 experimental 包 v0.35.0！这些版本包含 tracing 中围绕时钟漂移（clock drift）的重要 bug 修复，以及其他弃用和增强。
- [Java v1.22.0](https://github.com/open-telemetry/opentelemetry-java/releases/tag/v1.22.0) 包含若干 exporter 的修复和增强，以及易用性和正确性方面的问题。此外，[Java agent v1.22.1](https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases/tag/v1.22.1) 已发布，与核心 API/SDK 对齐，并为 Spring Web MVC、JMS 3.0（Jakarta）和 Spring JMS 6.0 新增了插桩。
- [Operator v0.68.0](https://github.com/open-telemetry/opentelemetry-operator/releases/tag/v0.68.0) 带来了新的 OpAMP Bridge 服务，以及允许部署到 OpenShift 集群的修复，外加其他 bug 修复。
- [Collector v1.0.0 (RC4)](https://github.com/open-telemetry/opentelemetry-collector/releases/tag/v0.70.0) 与 [Collector Contrib v0.70.0](https://github.com/open-telemetry/opentelemetry-collector-contrib/releases/tag/v0.70.0) 已发布，包含大量改动，其中之一是 Collector Builder 支持 connectors。
- [Demo v1.3.0](https://github.com/open-telemetry/opentelemetry-demo/releases/tag/1.3.0) 已发布，支持 metric exemplars（指标 exemplar）、增强的 resource 检测，并更新了 OpenTelemetry API 和 SDK。

> 💡 **译注**：
> - **Specification（规范）**：定义 OTel 各语言实现必须遵循的语义和行为约定，是跨语言一致性的基石。
> - **Semantic Conventions（语义约定 / SemConv）**：为 HTTP、数据库等场景统一约定的属性名称与取值，使跨语言、跨后端的数据可比较、可关联。
> - **Exemplars**：附在 metric 数据点上的示例引用（如一条 trace），用于把指标与链路关联起来。

## 项目更新

过去几个月，通过线上和线下的社区讨论，我们制定并发布了新的公开 [路线图](https://opentelemetry.io/community/roadmap/)！这份路线图并非一成不变的优先级清单，更像是关于我们关注点和优先次序的指南。

对 AWS Lambda 或其他 Functions-as-a-Service 工作负载感兴趣，想知道如何从中发出 OpenTelemetry 数据？我们的 [FaaS 工作组](https://github.com/open-telemetry/community#implementation-sigs) 已重新启动来解决这个问题。欢迎参加会议，或 [查看他们的会议纪要](https://docs.google.com/document/d/187XYoQcXQ9JxS_5v2wvZ0NEysaJ02xoOYNXj08pT0zc/) 了解更多。

[终端用户工作组](https://opentelemetry.io/blog/2023/end-user-discussions-01) 已发布本月讨论的小结。如果你是 OpenTelemetry 用户，这些会议是与同行交流、讨论如何使用项目的好机会。

## 新闻与即将举办的活动

作为 KubeCon EU 2023 的一部分，我们很荣幸支持 [Observability Day Europe](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/cncf-hosted-co-located-events/observability-day/)。如果你打算去阿姆斯特丹参加 KubeCon，记得提前一天到，与 OpenTelemetry 的贡献者和维护者碰面！

---

## 总结

**关键结论**

- 这是 "OpenTelemetry In Focus" 系列的首期博客，旨在提供重要发布、路线图更新和社区新闻的概览
- 该系列聚焦核心组件，包括规范、数据格式、工具以及最流行的 API/SDK
- 本期内容涵盖 2023 年 1 月的主要版本发布、项目更新和即将举行的活动

**行文脉络**

- 发布与更新
- 项目更新
- 新闻与即将举办的活动

*（本段由正文结构与核心要点自动整理。）*
