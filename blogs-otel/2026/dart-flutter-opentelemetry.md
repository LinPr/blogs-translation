# 招募贡献者：面向 Dart 与 Flutter 的 OpenTelemetry

> 原文标题：Call for Contributors: OpenTelemetry for Dart and Flutter
> 原文链接：<https://opentelemetry.io/blog/2026/dart-flutter-opentelemetry/>
> 发布日期：文中未注明

---

## 核心要点

- 现有社区实现 dartastic_opentelemetry 已支持 Trace/Metric/Log 和 OTLP 导出，正在捐赠给 OpenTelemetry 项目
- 为推动官方支持，社区正筹建 Dart & Flutter SIG，目前已有 6 位来自 4 家组织的维护者承诺参与
- 市场占有率：超过 20% 的 App Store 新提交应用使用 Flutter
- 每个 SIG 负责： - 对应语言/领域的规范实现 - 代码仓库的维护和发布 - 社区支持和文档编写 - 定期会议和决策
- null-safe 和 type-safe：编译期类型检查，减少运行时错误
- 高性能编译：AOT（Ahead-of-Time）编译为原生机器码，JIT（Just-in-Time）支持热重载

## 导读

现有社区实现 dartastic_opentelemetry 已支持 Trace/Metric/Log 和 OTLP 导出，正在捐赠给 OpenTelemetry 项目；为推动官方支持，社区正筹建 Dart & Flutter SIG，目前已有 6 位来自 4 家组织的维护者承诺参与；市场占有率：超过 20% 的 App Store 新提交应用使用 Flutter。全文分 3 个小节展开。

---

## 为什么需要面向 Dart 与 Flutter 的 OpenTelemetry？

[Dart](https://dart.dev/) 是一门全栈语言，也是 [Flutter](https://flutter.dev/) 的语言——后者是构建跨平台应用最流行的框架之一。数据显示，当前应用商店里超过 20% 的提交是 Flutter 应用。Dart 是 null-safe 且类型安全的，能编译成快速二进制，也越来越多地用于后端服务。然而 Dart 仍是前 15 大编程语言中唯一没有官方维护的 OpenTelemetry SDK 的语言。此前的社区实现已无人维护，Dart 与 Flutter 开发者在捕获服务器与应用遥测方面没有受支持的路径。

一套为 Dart 实现的 OpenTelemetry 规范已经存在，并正在捐赠给 OpenTelemetry 项目：[dartastic_opentelemetry](https://github.com/MindfulSoftwareLLC/dartastic_opentelemetry) 及其独立 API 包 [dartastic_opentelemetry_api](https://github.com/MindfulSoftwareLLC/dartastic_opentelemetry_api)，以 Apache 2.0 协议发布在 [pub.dev](https://pub.dev/packages/dartastic_opentelemetry)。它支持 traces、metrics 和 logs，并通过 OTLP/gRPC 与 OTLP/HTTP exporter 覆盖服务端、桌面、移动和 Web 目标。

> 💡 **译注**：OTLP（OpenTelemetry Protocol）是 OTel 的标准数据传输协议；traces/metrics/logs 是 OTel 的三大核心信号（Signal）。

## Dart 与 Flutter SIG

让这一切成为 OpenTelemetry 官方一部分的第一步，是成立一个 Dart 与 Flutter Special Interest Group（SIG）。一份用于启动 SIG 的[项目提案](https://github.com/open-telemetry/community/pull/3517)正在评审中，关于 Dart API 和 SDK 的[捐赠提案](https://github.com/open-telemetry/community/issues/2718)也已开放。来自四家赞助组织的六位维护者已经承诺参与——而官方 Dart SDK 的长期成功，仍取决于把这一社区继续做大。

## 招募贡献者

如果你有兴趣在 Dart 或 Flutter 中使用 OpenTelemetry，我们需要你的帮助！我们在寻找愿意维护代码库、参加定期 SIG 会议、并整体上推动 SDK 向前发展的贡献者。

如果你有兴趣成为贡献者，或认识可能合适的人，请在[捐赠提案](https://github.com/open-telemetry/community/issues/2718)下留言。

如果你不想成为贡献者，但 _想要_ 提供反馈或试用 SDK，请查看[仓库](https://github.com/MindfulSoftwareLLC/dartastic_opentelemetry)并提交 issue 分享你的想法。现阶段所有反馈都对项目有帮助。

---

## 总结

**关键结论**

- 现有社区实现 dartastic_opentelemetry 已支持 Trace/Metric/Log 和 OTLP 导出，正在捐赠给 OpenTelemetry 项目
- 为推动官方支持，社区正筹建 Dart & Flutter SIG，目前已有 6 位来自 4 家组织的维护者承诺参与
- 市场占有率：超过 20% 的 App Store 新提交应用使用 Flutter

**行文脉络**

- 为什么需要面向 Dart 与 Flutter 的 OpenTelemetry？
- Dart 与 Flutter SIG
- 招募贡献者

*（本段由正文结构与核心要点自动整理。）*
