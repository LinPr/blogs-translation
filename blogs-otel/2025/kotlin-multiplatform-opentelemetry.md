# 号召贡献者：OpenTelemetry for Kotlin

> 原文标题：Call for Contributors: OpenTelemetry for Kotlin
> 原文链接：https://opentelemetry.io/blog/2025/kotlin-multiplatform-opentelemetry/
> 发布日期：2025

---

## 核心要点

- 该实现允许 KMP 和 Kotlin 项目使用统一的 API 在多个平台（浏览器、服务器、桌面、移动端）上捕获遥测数据
- 新的 Kotlin 实现设计为尽可能平台无关，并为 Android/iOS 用例优化
- KMP 出现后，用 Kotlin 在不同平台间共享代码的开发者稳步增长

## 导读

该实现允许 KMP 和 Kotlin 项目使用统一的 API 在多个平台（浏览器、服务器、桌面、移动端）上捕获遥测数据；新的 Kotlin 实现设计为尽可能平台无关，并为 Android/iOS 用例优化；KMP 出现后，用 Kotlin 在不同平台间共享代码的开发者稳步增长。全文分 2 个小节展开。

---

## 为什么推出 OpenTelemetry for Kotlin？

[Kotlin Multiplatform](https://www.jetbrains.com/kotlin-multiplatform/)（KMP）允许在许多不同平台上运行 Kotlin 代码，例如浏览器、服务器和桌面环境。传统上 Kotlin 在 Android 和 JVM 上最受欢迎，但随着 KMP 的出现，使用它在不同平台间共享代码的人数稳步增长。

[Embrace](https://embrace.io/) 已[提交提案](https://github.com/open-telemetry/community/issues/2975)，捐赠一个可在 KMP 项目中使用的 OpenTelemetry 规范的 Kotlin 实现。这将允许 KMP 和 Kotlin 项目使用一套 API 为多个不同平台捕获遥测。该 API 在设计上尽可能保持平台无关，并尽量对重要的 Android/iOS 用例做到对移动端友好。

虽然 [opentelemetry-java](https://github.com/open-telemetry/opentelemetry-java) 确实支持运行在 JVM 上的 Kotlin 应用，但这依赖 Java 互操作，并不能“感觉”像地道的 Kotlin 版 OpenTelemetry API。此外，opentelemetry-java 只能在 JVM 上运行，而 Kotlin 可部署到非 JVM 目标。

## 号召贡献者

如果你有兴趣在 Kotlin Multiplatform 上使用 OpenTelemetry，我们需要你的帮助！我们正在寻找愿意维护代码库、参与定期特别兴趣小组（SIG）会议，并总体上帮助推动 SDK 前进的贡献者。

如果你有兴趣成为贡献者，或认识可能有兴趣的人，请在[捐赠提案](https://github.com/open-telemetry/community/issues/2975)下评论。

如果你不想成为贡献者，但 _想_ 对项目目前进展提供反馈或试用，请查看[这里的仓库](https://github.com/embrace-io/opentelemetry-kotlin)并提交 issue 分享你的想法。

> 💡 **译注**：Kotlin Multiplatform（KMP）允许用一套 Kotlin 代码库面向多个平台（JVM、JS、Native 等）编译，从而在不同平台间复用业务逻辑。OpenTelemetry for Kotlin 的目标是让同一套插桩代码在多平台上产出遥测，这对需要跨平台一致可观测性的移动和后端团队尤为有价值。

---

## 总结

**关键结论**

- 该实现允许 KMP 和 Kotlin 项目使用统一的 API 在多个平台（浏览器、服务器、桌面、移动端）上捕获遥测数据
- 新的 Kotlin 实现设计为尽可能平台无关，并为 Android/iOS 用例优化
- KMP 出现后，用 Kotlin 在不同平台间共享代码的开发者稳步增长

**行文脉络**

- 为什么推出 OpenTelemetry for Kotlin？
- 号召贡献者

*（本段由正文结构与核心要点自动整理。）*
