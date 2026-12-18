# OpenTelemetry in Focus：2023 年 7 月

> 原文标题：OpenTelemetry in Focus, July 2023
> 原文链接：https://opentelemetry.io/blog/2023/otel-in-focus-07/
> 发布日期：2023-07

---

## 核心要点

- 2023 年 7 月的 OpenTelemetry 月度总结
- 最重要的是 Semantic Conventions v1.21 首次独立发布，与规范分离
- 各语言 SDK 也有相应更新

## 导读

欢迎回到 2023 年 7 月的 **OpenTelemetry in Focus**！希望大家夏天愉快（如果你在南半球，那就是冬天愉快！）。让我们进入过去一个月的更新和发布。（全文分 2 个小节展开。）

---

你是维护者，并且希望在这里展示些什么？请通过 [邮件联系 Austin Parker](mailto:austin+otel@ap2.io)，或在 [CNCF Slack #otel-comms](https://cloud-native.slack.com/archives/C02UN96HZH6) 频道联系我们。

## 发布与更新

以下是部分核心仓库的最新动态。

<!-- markdownlint-disable heading-increment -->

##### [规范](https://opentelemetry.io/docs/specs/otel/)

[版本 1.23](https://github.com/open-telemetry/opentelemetry-specification/releases/tag/v1.23.0) 不包含重大变更，但对 `TracerProvider` 和 `MeterProvider` 的配置做了一些改进。

##### [语义约定](https://opentelemetry.io/docs/specs/semconv/)

[版本 1.21](https://github.com/open-telemetry/semantic-conventions/releases/tag/v1.21.0) 是语义约定的首个独立发布版本，与规范分开发布。这是一个重大版本，对 `messaging`、`http` 和 `net` 命名空间进行了若干重要的**破坏性变更**。更多详情请见发布说明。

> 💡 **译注**：语义约定（Semantic Conventions，SemConv）规定了属性名称与取值的统一标准。此前 SemConv 作为规范的一部分发布，从 v1.21 起独立发布，便于更快速地演进。`messaging`、`http`、`net` 等命名空间定义了不同领域（消息队列、HTTP 通信、网络）的标准化属性名。

##### [Collector](https://opentelemetry.io/docs/collector/)

[版本 0.82.0](https://github.com/open-telemetry/opentelemetry-collector/releases/tag/v0.82.0) 已发布，同时还有 0.81。

0.82 的主要新增功能是能够通过 OTLP 导出 collector 自身的遥测数据。请注意这是一项实验性功能。0.81 移除了 connectors 的 feature gate，因为 connectors 不再是实验性的。两个版本还包含各种增强和 bug 修复。更多详情请见发布说明。

[collector-contrib](https://github.com/open-telemetry/opentelemetry-collector-contrib/releases/tag/v0.82.0) 也有许多更新、增强和 bug 修复。值得注意的是，许多 receiver 现在使用 opaque string 进行配置。这可能需要你修改 collector 配置。还新增了 connectors 和 exporters，例如 `exceptionsconnector` 和 `opensearchexporter`。

##### [Java](https://opentelemetry.io/docs/languages/java/)

[版本 1.28](https://github.com/open-telemetry/opentelemetry-java/releases/tag/v1.28.0) 包含各种更新和 bug 修复。

[Java Instrumentation](https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases/tag/v1.28.0) 也已发布，由于语义约定更新，需要进行一些迁移。

#### [Python](https://opentelemetry.io/docs/languages/python/)

[版本 1.19](https://github.com/open-telemetry/opentelemetry-python/releases/tag/v1.19.0) 包含 OTLP 和日志支持的更新。

#### [JavaScript](https://opentelemetry.io/docs/languages/js/)

[版本 1.15.1](https://github.com/open-telemetry/opentelemetry-js/releases/tag/v1.15.1) 包含 histograms 和 exponential histograms 的 metric bug 修复。此外，OTLP 支持也已更新。

#### [.NET](https://opentelemetry.io/docs/languages/dotnet/)

[版本 1.6.0-alpha.1](https://github.com/open-telemetry/opentelemetry-dotnet/releases/tag/core-1.6.0-alpha.1) 已发布。1.6 重新引入了对 exemplars 的支持，并实现了 logs bridge API。还包含其他更新和 bug 修复。

## 新闻与即将到来的活动

Observability Day 即将来到芝加哥的 KubeCon North America！CFP 开放至 8 月 6 日。[立即提交你的演讲！](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/cfp-colocated-events/)

---

## 总结

**关键结论**

- 2023 年 7 月的 OpenTelemetry 月度总结
- 最重要的是 Semantic Conventions v1.21 首次独立发布，与规范分离
- 各语言 SDK 也有相应更新

**行文脉络**

- 发布与更新
- 新闻与即将到来的活动

*（本段由正文结构与核心要点自动整理。）*
