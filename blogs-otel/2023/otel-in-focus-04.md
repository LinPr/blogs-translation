# OpenTelemetry 焦点：2023 年 4 月

> 原文标题：OpenTelemetry in Focus, April 2023
> 原文链接：https://opentelemetry.io/blog/2023/otel-in-focus-04/
> 发布日期：2023-04-21

---

## 核心要点

- 这是 OpenTelemetry 项目 2023 年 4 月的月度汇总，本月有多个重大公告
- 最重要的是 Specification v1.20 中 OTLP（OpenTelemetry Protocol）被宣布为稳定状态，标志着协议已生产就绪
- Go SDK 的 Metrics API 正式发布 v1 版本，Java 增加了多个新的埋点支持

## 导读

欢迎来到本月的 **OpenTelemetry in Focus**！OpenTelemetry 社区又是一个繁忙的月份，有一些重大公告和核心仓库的新版本发布。我还会分享一些 OpenTelemetry 在 KubeCon EU 上的亮点，那真是一段美好时光。期待今年秋天在芝加哥相见！（全文分 3 个小节展开。）

---

你是 maintainer，有想在这里被推荐的内容吗？请通过[邮件联系 Austin Parker](mailto:austin@lightstep.com)，或在 [CNCF Slack 的 #otel-comms](https://cloud-native.slack.com/archives/C02UN96HZH6) 频道留言。

## 版本发布与更新

下面是一些核心仓库的最新更新。

<!-- markdownlint-disable heading-increment -->

##### [规范（Specification）](https://opentelemetry.io/docs/specs/otel/)

[1.20 版本](https://github.com/open-telemetry/opentelemetry-specification/releases/tag/v1.20.0)已发布，这是一个大版本！

首先，**OpenTelemetry Protocol** 已被宣布为 stable！其次，我们启动了将 [Elastic Common Schema 与 OpenTelemetry 语义约定（Semantic Conventions）对齐](https://opentelemetry.io/blog/2023/ecs-otel-semconv-convergence/)的流程。这意味着什么？高层来看，随着我们推进标准对齐，你会看到语义约定将从规范中分离出来。请留意更多信息。

> 💡 **译注**：Semantic Conventions（语义约定 / SemConv）是一组预定义的属性命名规范，用于在不同语言和信号间保持一致的遥测数据语义。

其他变更包括：

- 对 span 和 metric SDK 细节的改动。
- 清理 Log Bridge API。
- 现有语义约定的关键稳定性工作。
- 对 `http.server.active_requests` 指标的破坏性变更；不再包含 `http.status_code` 属性。

##### [Collector](https://opentelemetry.io/docs/collector/) 与 contrib

Collector 已发布 [0.76.1/v1.0-rcv0011 版本](https://github.com/open-telemetry/opentelemetry-collector-releases/releases/tag/v0.76.1)。[operator](https://github.com/open-telemetry/opentelemetry-operator/releases/tag/v0.75.0) 已更新至 v0.75.0，新增了对 operator 中特性门控（feature gates）的支持。

此版本包括对 connector 的若干 bug 修复与改进，以及对 `confmap` 组件的一项破坏性变更。

##### [Go](https://opentelemetry.io/docs/languages/go/)

[v1.15.0 版本](https://github.com/open-telemetry/opentelemetry-go/releases/tag/v1.15.0)已发布！这标志着 Go 中 OpenTelemetry Metrics v1 的正式发布。请查看完整发布说明，其中有若干重要的改动和重命名，尤其是使用 metrics 的用户需要注意。

##### [Java](https://opentelemetry.io/docs/languages/java/)

Java SDK [1.25.0 版本](https://github.com/open-telemetry/opentelemetry-java/releases/tag/v1.25.0)已发布，包含若干 bug 修复与改进。请注意，其中包括对指数桶直方图的一项变更，如果你依赖直方图的自动配置，请参见发布说明了解详情。

此外，[Java Instrumentation](https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases/tag/v1.25.1) 包也已更新至 1.25.1。亮点包括：

- 新增对 R2DBC、JFR 流式指标和 ZIO 2.0 的插桩
- 使用 JDBC 插桩时不再从 db.user 中输出密码
- Apache HTTP Client 库现在也会发出 client 指标
- 与语义约定对齐

还有更多内容——务必查看发布说明！

## 项目更新

KubeCon EU 汇聚了超过一万名云原生开发者齐聚阿姆斯特丹，你们中很多人在 OpenTelemetry 展位停下来说了声嗨！希望你们中有人拿到了我们限量版的 KubeCon 贴纸……如果没有，没关系，未来还会有更多限量贴纸，只不过不是给 KubeCon 的了，因为 KubeCon 已经过去了。

我们在 KubeCon 上收到了大量很好的反馈，作为项目我们很期待在接下来几个月里着手处理，包括：

- 改进 Collector 组件的可发现性。
- 提高 PR 和 issue 的响应速度。
- 完成 Logging Bridge API 并让 logs 走向 stability。

Observability 社区在 KubeCon 上也有很多精彩的演讲，包括 [Observability Day Europe](https://www.youtube.com/watch?v=2VuAIhL3xG4&list=PLj6h78yzYM2ORxwcjTn4RLAOQOYjvQ2A3)。有时间的话去看看，里面有一些非常有趣的真实案例，展示人们如何使用 OpenTelemetry！

## 新闻与即将到来的活动

[OpenCensus 将于 2023 年 7 月退场](https://opentelemetry.io/blog/2023/sunsetting-opencensus/)。届时，OpenTelemetry 作为 OpenTracing 和 OpenCensus 单一替代品的最初目标即将实现！

---

## 总结

**关键结论**

- 这是 OpenTelemetry 项目 2023 年 4 月的月度汇总，本月有多个重大公告
- 最重要的是 Specification v1.20 中 OTLP（OpenTelemetry Protocol）被宣布为稳定状态，标志着协议已生产就绪
- Go SDK 的 Metrics API 正式发布 v1 版本，Java 增加了多个新的埋点支持

**行文脉络**

- 版本发布与更新
- 项目更新
- 新闻与即将到来的活动

*（本段由正文结构与核心要点自动整理。）*
