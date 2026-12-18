# OpenTelemetry 焦点：2023 年 2 月

> 原文标题：OpenTelemetry in Focus, February 2023
> 原文链接：https://opentelemetry.io/blog/2023/otel-in-focus-02/
> 发布日期：2023-02-16

---

## 核心要点

- v1.18 规范更新了多项语义约定，各语言 SDK 也在同步更新以符合最新约定
- 例如 Java v1.23 中的 HTTP span 名称变更就是为了反映更新的语义约定
- 从 traces pipeline 提取 metrics（span metrics）
- 从 logs pipeline 生成 traces

## 导读

欢迎来到本月的 OpenTelemetry in Focus！北半球大部分地区可能还在天寒地冻，但这并没有冻结我们的进展。下面是关于新版本发布、公告和其他重要更新的概览。（全文分 3 个小节展开。）

---

你是 maintainer，有想在这里被推荐的内容吗？请通过[邮件联系 Austin Parker](mailto:austin@lightstep.com)，或在 [CNCF Slack 的 #otel-comms](https://cloud-native.slack.com/archives/C02UN96HZH6) 频道留言。

## 版本发布与更新

下面是一些核心仓库的最新更新。

<!-- markdownlint-disable heading-increment -->

##### [规范（Specification）](https://opentelemetry.io/docs/specs/otel/)

[v1.18 版本](https://github.com/open-telemetry/opentelemetry-specification/releases/tag/v1.18.0)已发布，包含一批语义约定更新，以及关于 Prometheus 与 OpenTelemetry Metrics 之间映射与转换的澄清。

##### [Collector](https://opentelemetry.io/docs/collector/) 与 contrib

[v0.72 版本](https://github.com/open-telemetry/opentelemetry-collector-contrib/releases)已发布，有几个需要留意的主要变化：

- 最低支持的 Golang 版本提升至 1.19。
- host metrics receiver 已移除关于进程内存的弃用指标。
- promtail receiver 已从 collector-contrib 中移除。
- Jaeger exporter 已被弃用，将在未来版本中移除。
- [Connector](https://github.com/open-telemetry/opentelemetry-collector/blob/9fd84668bb02d15e0b055516b7eaefc988e0b33a/connector/README.md?from_branch=main) 已加入！这类组件既可作为 exporter 也可作为 receiver，让你能在 pipeline 之间路由数据。详情请参阅组件文档。
- 大量 bug 修复与增强。

> 💡 **译注**：Connector 是 Collector 中的一类特殊组件，可同时作为 exporter 接收一条 pipeline 的数据、又作为 receiver 把数据重新注入另一条 pipeline，从而把多条遥测管道串联起来，常用于 spanmetrics 等场景。

##### [Go](https://opentelemetry.io/docs/languages/go/)

[v1.14 版本](https://github.com/open-telemetry/opentelemetry-go/releases/tag/v1.14.0)已发布。这是最后一个支持 Go 1.18 的版本；未来将要求 Go 1.19。语义约定已更新，导致常量和函数名称有所变化。此外还有若干 bug 修复和其他小改动。

##### [Java](https://opentelemetry.io/docs/languages/java/)

[v1.23 版本](https://github.com/open-telemetry/opentelemetry-java/releases/tag/v1.23.0)已发布，带来稳定的 base2 指数直方图（exponential histogram）聚合，以及 metrics 的重大重构。本版本还包括语义约定更新、SDK 关闭流程改进，以及若干 SDK 扩展增强。

[Java Instrumentation](https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases/tag/v1.23.0) 也已更新，最值得注意的是 HTTP span 名称已调整以反映更新后的语义约定。

##### [PHP](https://opentelemetry.io/docs/languages/php/)

[v1 beta](https://github.com/open-telemetry/opentelemetry-php/releases/tag/1.0.0beta1) 已于 1 月底[发布公告](https://opentelemetry.io/blog/2023/php-beta-release/)。PHP SIG 期待你的反馈。此外，Communications SIG 计划近期发布新的 PHP 文档。

##### [Python](https://opentelemetry.io/docs/languages/python/)

[v1.16 版本](https://github.com/open-telemetry/opentelemetry-python/releases/tag/v1.16.0)已发布，包含对 Jaeger exporter 的弃用、若干性能改进和 bug 修复，以及 Prometheus 导出的变更。

##### [.NET](https://opentelemetry.io/docs/languages/dotnet/)

[v1.4 版本](https://github.com/open-telemetry/opentelemetry-dotnet/releases/core-1.4.0)移除了若干已弃用的扩展方法。

一如既往，以上只是核心项目重要变更与改进的一个快照。升级 OpenTelemetry 依赖时，请务必仔细阅读发布说明。

## 项目更新

[Outreachy](https://opentelemetry.io/blog/2023/outreachy-may-cohort/) 项目正在招募参与者。该项目是一个年度计划，把新的开源贡献者与他们可以独立完成的小型项目连接起来。同时也有机会志愿担任这些贡献者的导师。欢迎阅读该博客了解更多信息！

[Collector SIG 将启动新的 APAC 友好会议](https://opentelemetry.io/blog/2023/new-apac-meetings/)，以支持全球的贡献者和维护者。

终端用户工作组撰写了一篇[关于在 GraphQL 中使用 OpenTelemetry 的问答](https://opentelemetry.io/blog/2023/end-user-q-and-a-01/)。

## 新闻与即将到来的活动

OpenTelemetry 维护者和贡献者将参加 2023 年 4 月 18 日作为 KubeCon/CloudNativeCon Europe 2023 一部分的 [Observability Day Europe](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/observability-day/)。

---

## 总结

**关键结论**

- v1.18 规范更新了多项语义约定，各语言 SDK 也在同步更新以符合最新约定
- 例如 Java v1.23 中的 HTTP span 名称变更就是为了反映更新的语义约定
- 从 traces pipeline 提取 metrics（span metrics）

**行文脉络**

- 版本发布与更新
- 项目更新
- 新闻与即将到来的活动

*（本段由正文结构与核心要点自动整理。）*
