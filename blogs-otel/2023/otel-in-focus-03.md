# OpenTelemetry 焦点：2023 年 3 月

> 原文标题：OpenTelemetry in Focus, March 2023
> 原文链接：https://opentelemetry.io/blog/2023/otel-in-focus-03/
> 发布日期：2023-03-22

---

## 核心要点

- 这个月社区非常活跃，有多个重要公告和新版本发布
- Collector v0.74：Connectors 默认启用，spanmetricsprocessor 弃用
- Go v1.15-rc.2：Metrics v1 支持即将稳定
- Python v1.17：支持指数直方图
- Java v1.24：指标 SDK 优化，新增 Apache Pulsar 和 Jodd-Http 自动仪器化

## 导读

欢迎来到本月的 **OpenTelemetry in Focus**！OpenTelemetry 社区又是一个繁忙的月份，有一些重大公告和核心仓库的新版本发布。我还整理了一份关于[博客、网站和项目亮点的概览](https://arc.net/e/18897C6F-3A57-4769-A929-902A18AB1B04)，欢迎一看，告诉我你的想法。（全文分 3 个小节展开。）

---

你是 maintainer，有想在这里被推荐的内容吗？请通过[邮件联系 Austin Parker](mailto:austin@lightstep.com)，或在 [CNCF Slack 的 #otel-comms](https://cloud-native.slack.com/archives/C02UN96HZH6) 频道留言。

## 版本发布与更新

下面是一些核心仓库的最新更新。

<!-- markdownlint-disable heading-increment -->

##### [规范（Specification）](https://opentelemetry.io/docs/specs/otel/)

[1.19 版本](https://github.com/open-telemetry/opentelemetry-specification/releases/tag/v1.19.0)已发布，包含若干重要更新。

- OTLP/JSON 已被宣布为 stable。
- 为澄清其用途，Logs API 已更名为 Logs Bridge API。
- 语义约定更新。

##### [Collector](https://opentelemetry.io/docs/collector/) 与 contrib

Collector 已发布 [0.74/v1.0-rc8 版本](https://github.com/open-telemetry/opentelemetry-collector-releases/releases/tag/v0.74.0)，并带来新版 [operator](https://github.com/open-telemetry/opentelemetry-operator/releases/tag/v0.74.0)。亮点包括：

- Connector 默认启用。
- `spanmetricsprocessor` 已被弃用，改用 `spanmetricsconnector`。该组件行为还有其他改动。
- 新增了 CloudFlare logs 的 receiver。
- 大量 bug 修复与增强。

> 💡 **译注**：Connector 是 Collector 中的一种组件，既能作为 exporter 接收某条 pipeline 的数据，又能作为 receiver 把数据重新注入另一条 pipeline，可用于 spanmetrics（把 spans 转换为 metrics）等场景。

##### [Go](https://opentelemetry.io/docs/languages/go/)

[v1.15.0-rc.2 版本](https://github.com/open-telemetry/opentelemetry-go/releases/tag/v1.15.0-rc.2)已发布。1.15 版本将随 Metrics v1 支持及相应的稳定性保证一同发布。该发布候选版本的其他亮点包括：

- 支持全局 meter provider。
- metric 数据新增 exemplar 支持。
- 若干优化、bug 修复以及移除/弃用。

##### [Java](https://opentelemetry.io/docs/languages/java/)

Java SDK [1.24.0 版本](https://github.com/open-telemetry/opentelemetry-java/releases/tag/v1.24.0)已发布，包含对 metrics SDK 的若干优化和 bug 修复。

此外，[Java Instrumentation](https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases/tag/v1.24.0) 包也更新至 1.24，包含若干新插桩和修复：

- Apache Pulsar 和 Jodd-Http 现在可通过 agent 自动插桩。
- Ktor 和 Spring Webflux 库可通过库插桩。
- 对 RxJava2、Cassandra、Spring Boot 等插桩包的改进。

##### [Python](https://opentelemetry.io/docs/languages/python/)

[1.17 版本](https://github.com/open-telemetry/opentelemetry-python/releases/tag/v1.17.0)已发布，包含若干修复与改进，最值得注意的是支持指数直方图（exponential histograms）！

## 项目更新

关于把 [Elastic Common Schema (ECS) 合并到 OpenTelemetry](https://github.com/open-telemetry/oteps/pull/222) 的提案已获通过！这是减少相互竞争的标准、把开源可观测性生态围绕统一数据模型对齐的重要一步。

一项[把 OpenTelemetry Instrumentation for Android 捐赠给社区](https://github.com/open-telemetry/community/issues/1400)的提案已提出。你可以在链接的 issue 中跟进讨论——很高兴看到 OpenTelemetry 中客户端可观测性有更多选择！

我们正在致力于减少 Stack Overflow 上未回答的 OpenTelemetry 问题数量。请务必查看[月度亮点中的 Stack Overflow Watch](https://arc.net/e/18897C6F-3A57-4769-A929-902A18AB1B04)，了解你可以如何帮忙，还能顺便拿到一些酷炫的纪念品。

[Logs Bridge 规范](https://github.com/open-telemetry/opentelemetry-specification/issues/2911)已进入合并前的最后阶段。如果你想帮忙校对或有任何意见，现在是参与的好时机！

## 新闻与即将到来的活动

[KubeCon EU 的议程](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/)已上线，OpenTelemetry 相关内容非常多！我们也会出现在 [Observability Day EU](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/observability-day/)——届时会直播，包含项目更新和有若干 OpenTelemetry 维护者参与的座谈。你会到现场吗？找我（戴帽子的那位）打个招呼吧——我很想见你（我还有一些贴纸要送）。我们也会有项目展台，欢迎过来——此外请关注另一篇详细介绍我们在 KubeCon EU 全部参与的博客。

---

## 总结

**关键结论**

- 这个月社区非常活跃，有多个重要公告和新版本发布
- Collector v0.74：Connectors 默认启用，spanmetricsprocessor 弃用
- Go v1.15-rc.2：Metrics v1 支持即将稳定

**行文脉络**

- 版本发布与更新
- 项目更新
- 新闻与即将到来的活动

*（本段由正文结构与核心要点自动整理。）*
