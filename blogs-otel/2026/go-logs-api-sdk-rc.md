# OpenTelemetry Go Logs API 和 SDK 达到 release candidate 状态

> 原文标题：OpenTelemetry Go Logs API and SDK reach release candidate status
> 原文链接：<https://opentelemetry.io/blog/2026/go-logs-api-sdk-rc/>
> 发布日期：2026-07-15

---

## 核心要点

- OpenTelemetry Go v1.47.0-rc.1 发布，将 Logs API 和 SDK 提升到候选版本（RC）状态，这是在提供稳定 v1 兼容性保证之前的最后阶段
- 团队认为设计已经就绪，现在需要社区在真实应用和集成中测试，然后才能生效这些保证
- 反馈期至少 14 天，如果重大发现需要另一个 RC，将在新 RC 发布时重新启动 14 天反馈期
- 这个反馈窗口很重要，因为一旦稳定，versioning 策略将承诺整个 v1 版本线的兼容性

## 导读

OpenTelemetry Go v1.47.0-rc.1 发布，将 Logs API 和 SDK 提升到候选版本（RC）状态，这是在提供稳定 v1 兼容性保证之前的最后阶段；团队认为设计已经就绪，现在需要社区在真实应用和集成中测试，然后才能生效这些保证；反馈期至少 14 天，如果重大发现需要另一个 RC，将在新 RC 发布时重新启动 14 天反馈期。全文分 5 个小节展开。

---

LLMS 索引：[llms.txt](https://opentelemetry.io/llms.txt)

---

OpenTelemetry Go `v1.47.0-rc.1` 已发布。此版本将 Logs API 和 SDK 提升为 release candidate（RC），这是我们在提供稳定 v1 兼容保证之前的最后阶段。我们相信设计已就绪，现在需要社区在真实应用和集成中进行测试，然后这些保证才会生效。

## Release candidate 包含什么？

RC 覆盖这两个模块：

- `go.opentelemetry.io/otel/log`
- `go.opentelemetry.io/otel/sdk/log`

这些模块从 `v0.22.0`（beta 稳定性）升级到 `v1.47.0-rc.1`。该版本号使它们与其他稳定的 OpenTelemetry Go 模块对齐，后者共享一个协调的版本号。log exporter 和 `logtest` 模块仍为实验性，不在本 RC 的稳定性范围内。

> 💡 **译注**：从 `v0.22.0` 跳到 `v1.47.0-rc.1` 不是「跳过 47 个大版本」，而是 Go 多模块仓库的版本对齐约定：根模块 `go.opentelemetry.io/otel` 已到 v1.47，同仓库的 `log`、`sdk/log` 必须使用同一个 tag 号，才能被一份 `go.mod` 一起升级。`-rc.1` 后缀另有实际作用——SemVer 预发布版本不会被 `go get -u` 自动选中，只有显式指定才拉取，现有用户不会被无声升级。

此版本还在根 `go.opentelemetry.io/otel` 包中添加了 `Logger`、`GetLoggerProvider` 和 `SetLoggerProvider`。`go.opentelemetry.io/otel/log/global` 中的等价 API 现已弃用。这使全局 logger 访问与 tracer 和 meter 已使用的模式保持一致。

完整发布说明请见 [release candidate 发布][rc-release]。

## 通向 release candidate 的旅程

当前设计的工作始于 2023 年末的一项 [Logs API 和桥接原型][api-prototype]。该原型包含基准测试和早期桥接，让我们在承诺之前就能测试 API 的形态和开销。

[首个 Logs API alpha][api-alpha] 于 2024 年 2 月发布，[首个 Logs SDK alpha][sdk-alpha] 于 4 月发布。2024 年 5 月，我们发布了 [API 和 SDK 的首个 beta 版本][beta-release]。此后，我们继续跟随不断演进的 OpenTelemetry Logs 规范，将 API 从最初聚焦桥接的用例拓宽到直接使用，并完善了记录表示、处理、限制、生命周期行为和性能。近期变更包括跨信号采用通用的 [`attribute.Value` 和 `attribute.KeyValue` 类型][shared-attributes]，以及为在 exporter 背压下更安全的行为而[重新设计 `BatchProcessor`][batch-redesign]。

漫长的 beta 期是有意为之。日志通常处于应用的最热路径上，而 API 在稳定后纠正起来会困难得多。我们希望有足够时间从实现和集成中学习，而不是仓促做出兼容性承诺。

## 什么指导了设计？

我们的目标是让 API 和 SDK 符合规范、健壮且尽可能高效，同时对使用过 OpenTelemetry Go trace 或 metrics API 的人来说保持熟悉。

- **规范合规：** 公共抽象和行为旨在实现 OpenTelemetry Logs API 和 SDK 规范，包括并发、上下文关联、记录限制，以及 processor 和 exporter 生命周期要求。
- **健壮性：** `BatchProcessor` 使用有界队列，避免日志发射等待 exporter I/O。SDK 还定义了显式的 flush 和 shutdown 语义。
- **性能：** 记录和热路径操作旨在减少堆分配和 GC 压力。SDK 针对 OTLP exporter 配合 batch processor 的常见配置进行了优化。
- **熟悉度：** provider、插桩 scope、选项、processor、exporter 和全局访问遵循 Trace 和 Metrics API 已建立的模式，因此 Logs API 应该像是同一 Go SDK 的另一部分，而非一个独立的日志框架。

决策和权衡记录在 [Logs API 设计文档][api-design]和 [Logs SDK 设计文档][sdk-design]中。这些文档还记录了我们考虑过的替代方案，并解释了记录表示、属性处理、可扩展性和批处理模型等选择。

## 试用 RC

将以下模块更新到 release candidate：

```sh
go get go.opentelemetry.io/otel@v1.47.0-rc.1
go get go.opentelemetry.io/otel/log@v1.47.0-rc.1
go get go.opentelemetry.io/otel/sdk/log@v1.47.0-rc.1
```

然后在你环境中重要的路径上进行验证：直接 API 使用、日志桥接、自定义 processor 或 exporter、高吞吐工作负载、属性限制以及应用关闭。

## 请现在报告问题

如果遇到任何问题，请在 OpenTelemetry Go 仓库[开新 issue][new-issue]。包含 RC 版本、你的 Go 版本、尽可能小的复现示例，以及你期望发生的情况。

**反馈期：** 我们将在此文章发布后至少等待 14 天，才会稳定 Logs API 和 SDK。如果重大发现需要另一个 RC，我们会在该 RC 发布时重新启动 14 天反馈期。这给社区留出时间在稳定化前验证任何实质性变更。

这个反馈窗口很重要。一旦我们稳定 Logs API 和 SDK，我们的[版本策略][versioning]就承诺在整个 v1 线保持兼容。除其文档化的例外之外，我们将无法再通过在 v1 内做破坏性 API 变更来修复问题；不兼容的修正只能等待新的主版本。如果某个 API 形态、行为、扩展点或性能特性不适合你的用例，现在就是告诉我们的时候。

评估反馈后，我们将做必要的 RC 更新，然后将 Logs API 和 SDK 移至 stable。感谢一路以来贡献设计、实现、评审、基准测试、集成和反馈的所有人。

[api-design]:
  https://github.com/open-telemetry/opentelemetry-go/blob/73b17d449376ccd8420f84fc8d5d4435ad44e0d6/log/DESIGN.md
[api-alpha]:
  https://github.com/open-telemetry/opentelemetry-go/releases/tag/v1.24.0
[api-prototype]: https://github.com/open-telemetry/opentelemetry-go/pull/4725
[batch-redesign]: https://github.com/open-telemetry/opentelemetry-go/pull/8620
[beta-release]:
  https://github.com/open-telemetry/opentelemetry-go/releases/tag/v1.27.0
[new-issue]:
  https://github.com/open-telemetry/opentelemetry-go/issues/new/choose
[rc-release]:
  https://github.com/open-telemetry/opentelemetry-go/releases/tag/v1.47.0-rc.1
[sdk-design]:
  https://github.com/open-telemetry/opentelemetry-go/blob/73b17d449376ccd8420f84fc8d5d4435ad44e0d6/sdk/log/DESIGN.md
[sdk-alpha]: https://github.com/open-telemetry/opentelemetry-go/pull/5260
[shared-attributes]:
  https://github.com/open-telemetry/opentelemetry-go/pull/8490
[versioning]:
  https://github.com/open-telemetry/opentelemetry-go/blob/73b17d449376ccd8420f84fc8d5d4435ad44e0d6/VERSIONING.md

---

## 总结

**关键结论**

- OpenTelemetry Go v1.47.0-rc.1 发布，将 Logs API 和 SDK 提升到候选版本（RC）状态，这是在提供稳定 v1 兼容性保证之前的最后阶段
- 团队认为设计已经就绪，现在需要社区在真实应用和集成中测试，然后才能生效这些保证
- 反馈期至少 14 天，如果重大发现需要另一个 RC，将在新 RC 发布时重新启动 14 天反馈期

**行文脉络**

- Release candidate 包含什么？
- 通向 release candidate 的旅程
- 什么指导了设计？
- 试用 RC
- 请现在报告问题

*（本段由正文结构与核心要点自动整理。）*
