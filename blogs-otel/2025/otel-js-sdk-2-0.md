# 宣布 OpenTelemetry JavaScript SDK 2.0

> 原文标题：Announcing the OpenTelemetry JavaScript SDK 2.0
> 原文链接：<https://opentelemetry.io/blog/2025/otel-js-sdk-2-0/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry JavaScript SDK 2.0 正式发布，这是一次重要的版本升级，包含多项破坏性变更
- 此版本提升了最低运行时要求（Node.js 18.19.0+、TypeScript 5.0.4+），编译目标从 ES2017 升级到 ES2022，并对公共 API 进行了多项优化
- 官方提供了详细的迁移指南，帮助用户从 1.x 平滑升级

## 导读

好消息：[OpenTelemetry JavaScript](https://opentelemetry.io/docs/languages/js/) 已发布 [SDK 2.0][v2.0.0]！（全文分 4 个小节展开。）

---

[v2.0.0]: https://github.com/open-telemetry/opentelemetry-js/releases/tag/v2.0.0

> [!NOTE] 迁移指南
>
> 有关破坏性变更的详细描述，请参阅**迁移指南**：
> [升级到 OpenTelemetry JS SDK 2.x][migration guide]。

[migration guide]:
  https://github.com/open-telemetry/opentelemetry-js/blob/4636de6a16d338a418ee901ee6b685b887585c4f/doc/upgrade-to-2.x.md?from_branch=main

## JS SDK 2.x 是什么？

JS SDK 2.x 包含从
[`opentelemetry-js` 仓库](https://github.com/open-telemetry/opentelemetry-js)
发布的 `@opentelemetry/*` JavaScript 包的新版本，但 API 和 semantic-conventions 包除外。这个新大版本的包版本为：稳定包 `>=2.0.0`，不稳定包 `>=0.200.0`。完整包列表详见
[迁移指南][]。

## 变更了什么？

摘要：

- **最低支持的 Node.js 版本提升至 `^18.19.0 || >=20.6.0`**。这意味着不再支持 Node.js 14 和 16。
- **最低支持的 TypeScript 版本提升至 5.0.4**。
- **转译 TypeScript 的编译目标提升至 ES2022**（从 ES2017）。
- **公共接口已变更**。
  - 有关迁移到 2.x / 0.200.x 的说明，请参阅
    [升级指南](https://github.com/open-telemetry/opentelemetry-js/tree/4636de6a16d338a418ee901ee6b685b887585c4f/doc/upgrade-to-2.x.md?from_branch=main)。

详情：

- [Node.js 支持版本](https://github.com/open-telemetry/opentelemetry-js/blob/4636de6a16d338a418ee901ee6b685b887585c4f/doc/upgrade-to-2.x.md?from_branch=main#-nodejs-supported-versions)
- [TypeScript 支持版本](https://github.com/open-telemetry/opentelemetry-js/blob/4636de6a16d338a418ee901ee6b685b887585c4f/doc/upgrade-to-2.x.md?from_branch=main#-typescript-supported-versions)
- [ES2022 编译目标](https://github.com/open-telemetry/opentelemetry-js/blob/4636de6a16d338a418ee901ee6b685b887585c4f/doc/upgrade-to-2.x.md?from_branch=main#-es2022-compilation-target)
- [放弃浏览器中的 `window.OTEL_*` 支持](https://github.com/open-telemetry/opentelemetry-js/blob/4636de6a16d338a418ee901ee6b685b887585c4f/doc/upgrade-to-2.x.md?from_branch=main#-drop-windowotel_-support-in-browsers)
- [`@opentelemetry/resources` API 变更](https://github.com/open-telemetry/opentelemetry-js/blob/4636de6a16d338a418ee901ee6b685b887585c4f/doc/upgrade-to-2.x.md?from_branch=main#-opentelemetryresources-api-changes)
- [`@opentelemetry/core` API 变更](https://github.com/open-telemetry/opentelemetry-js/blob/4636de6a16d338a418ee901ee6b685b887585c4f/doc/upgrade-to-2.x.md?from_branch=main#-opentelemetrycore-api-changes)
- [Tracing SDK API 变更](https://github.com/open-telemetry/opentelemetry-js/blob/4636de6a16d338a418ee901ee6b685b887585c4f/doc/upgrade-to-2.x.md?from_branch=main#-tracing-sdk-api-changes)
- [`@opentelemetry/sdk-metrics` API 变更](https://github.com/open-telemetry/opentelemetry-js/blob/4636de6a16d338a418ee901ee6b685b887585c4f/doc/upgrade-to-2.x.md?from_branch=main#-opentelemetrysdk-metrics-api-changes)
- [面向 Resource Detector _实现者_ 的 `@opentelemetry/resources` 变更](https://github.com/open-telemetry/opentelemetry-js/blob/4636de6a16d338a418ee901ee6b685b887585c4f/doc/upgrade-to-2.x.md?from_branch=main#-opentelemetryresources-changes-for-implementors-of-resource-detectors)
- [其他变更](https://github.com/open-telemetry/opentelemetry-js/blob/4636de6a16d338a418ee901ee6b685b887585c4f/doc/upgrade-to-2.x.md?from_branch=main#-other-changes)

## 为什么要这样做？

我们知道，通过允许破坏性变更来改进以下方面将获得最大的收益：

- 优化：移除类和命名空间以实现更好的压缩和 tree-shaking。
- 更好的工具和支持：放弃旧运行时和工具版本以利用增强的 ESM 支持并简化文档。
- 速度：降低代码复杂性和移除弃用字段以加快功能和维护工作。

这也开始了我们每年发布新 SDK 大版本的目标。

有关为何推出 2.0 的更详细说明，请参见 Issue [#4083][]。

[#4083]: https://github.com/open-telemetry/opentelemetry-js/issues/4083

> 💡 **译注**：Tree-shaking 是一种通过静态分析消除未使用代码的优化技术。移除类和命名空间可以让打包工具更有效地进行 tree-shaking，减少最终打包体积。ESM（ES Modules）的静态结构使 tree-shaking 成为可能。

## 如何参与？

[v0.200.0]:
  https://github.com/open-telemetry/opentelemetry-js/releases/tag/experimental%2Fv0.200.0

- 试用 [v2.0.0][] 和 [v0.200.0][] 版本并提供反馈。
- 查看我们的
  [贡献指南](https://github.com/open-telemetry/opentelemetry-js/blob/2d3716cb858aa79be36bca778b0b2301b3d50748/CONTRIBUTING.md?from_branch=main)
  了解贡献详情。
- 参加我们的
  [SIG 会议](https://groups.google.com/a/opentelemetry.io/g/calendar-js)。
- 在 [Slack](https://cloud-native.slack.com/archives/C01NL1GRPQR) 上协作。

---

## 总结

**关键结论**

- OpenTelemetry JavaScript SDK 2.0 正式发布，这是一次重要的版本升级，包含多项破坏性变更
- 此版本提升了最低运行时要求（Node.js 18.19.0+、TypeScript 5.0.4+），编译目标从 ES2017 升级到 ES2022，并对公共 API 进行了多项优化
- 官方提供了详细的迁移指南，帮助用户从 1.x 平滑升级

**行文脉络**

- JS SDK 2.x 是什么？
- 变更了什么？
- 为什么要这样做？
- 如何参与？

*（本段由正文结构与核心要点自动整理。）*
