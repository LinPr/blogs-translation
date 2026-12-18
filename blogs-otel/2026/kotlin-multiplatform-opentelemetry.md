# 全新的 OpenTelemetry Kotlin SDK

> 原文标题：New OpenTelemetry Kotlin SDK
> 原文链接：https://opentelemetry.io/blog/2026/kotlin-multiplatform-opentelemetry/
> 发布日期：文中未注明

---

## 核心要点

- 该项目源于 Embrace 的捐赠，目前处于活跃开发阶段，正在寻求社区贡献者和早期采用者
- 已实现：Logging API、Tracing API
- 平台支持：Android、JVM（生产级）；iOS、JS（实验性）
- 移动端：Android、iOS
- 服务端：JVM、Native

## 导读

在 Embrace [捐赠](https://github.com/open-telemetry/community/issues/2975) 并发出[贡献者招募](https://opentelemetry.io/blog/2025/kotlin-multiplatform-opentelemetry.md)之后，OpenTelemetry 现已拥有一个处于活跃开发中的 [Kotlin SDK](https://github.com/open-telemetry/opentelemetry-kotlin)。（全文分 4 个小节展开。）

---

该项目正在寻找贡献者，以及对在自家应用中使用该库感兴趣的人。

## 为什么要推出 OpenTelemetry for Kotlin？

[Kotlin Multiplatform](https://www.jetbrains.com/kotlin-multiplatform/)（KMP）允许 Kotlin 代码在多种平台上运行，例如浏览器、服务器和桌面环境。传统上 Kotlin 最流行于 Android 和 JVM，但随着 KMP 的出现，使用它在不同平台之间共享代码的人数正在稳步增长。

拥有一个 OpenTelemetry 的 Kotlin Multiplatform 实现，使得 KMP 和 Kotlin 项目可以用一套 API 在多种平台上采集遥测数据。该 API 在设计上尽可能保持平台无关，同时针对常见的 Android/iOS 用例保持移动友好。

## 项目当前状态

Kotlin 特别兴趣小组（SIG）每周一 [PST 上午 9 点](https://github.com/open-telemetry/community#calendar)开会。如果你有兴趣讨论项目或想同步交流一些问题，欢迎加入会议！

Kotlin SDK 目前支持 Android、JVM、iOS 和 JS 目标平台。其中 Android/JVM 目前经过最充分的实战检验。

Logging 与 Tracing API 已有初步实现。这些 API 尚不被视为稳定，主要原因是希望从真实用户那里进一步获得关于 API 语义与可用性的反馈。

## 项目将走向何方？

该项目有几个长期目标。首先，我们计划在收到足够的可用性反馈后稳定 Logging 与 Tracing API。其中一部分工作将包括检查项目是否[符合 OpenTelemetry 规范](https://github.com/open-telemetry/opentelemetry-specification/blob/v1.54.0/spec-compliance-matrix.md)，同时提供一个符合 Kotlin 习惯的流畅 API。

> 💡 **译注**：OpenTelemetry 规范（specification）定义了 API 与 SDK 的行为契约，各语言实现需遵循该规范以保证跨语言的一致性。spec-compliance-matrix 是用于跟踪各语言实现规范合规情况的矩阵。

其次，一个关键目标是吸引移动开发领域的新人加入 OpenTelemetry 生态。我们希望通过移动友好的 API，以及修复一些当前影响客户端/移动端的粗糙之处（例如进程终止的处理方式）来实现这一目标。

最后，我们希望吸引一个由 Kotlin 开发者组成的健康社区，他们积极贡献并给项目提供反馈。

## 贡献者招募

如果你有兴趣在 Kotlin Multiplatform 上使用 OpenTelemetry，我们需要你的帮助！我们正在寻找愿意维护代码库、定期参加特别兴趣小组（SIG）会议，并总体上帮助推动 SDK 前进的贡献者。

如果你有兴趣贡献，请查看[仓库指南](https://github.com/open-telemetry/opentelemetry-kotlin?tab=readme-ov-file#contributing)了解如何帮忙，并加入 [CNCF Slack](https://slack.cncf.io/) 的 [#otel-kotlin](https://cloud-native.slack.com/archives/C08NRCD4R4G) 频道。

如果你在应用中使用该项目或有任何反馈，请在仓库中[提一个 issue](https://github.com/open-telemetry/opentelemetry-kotlin/issues) 分享你的想法。在这么早期的阶段，**所有**反馈都极其宝贵，对维护者了解大家如何使用项目来说不可或缺。

---

## 总结

**关键结论**

- 该项目源于 Embrace 的捐赠，目前处于活跃开发阶段，正在寻求社区贡献者和早期采用者
- 已实现：Logging API、Tracing API
- 平台支持：Android、JVM（生产级）；iOS、JS（实验性）

**行文脉络**

- 为什么要推出 OpenTelemetry for Kotlin？
- 项目当前状态
- 项目将走向何方？
- 贡献者招募

*（本段由正文结构与核心要点自动整理。）*
