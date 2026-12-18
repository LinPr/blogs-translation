# 宣布 OpenTelemetry JavaScript SDK 3.0

> 原文标题：Announcing the OpenTelemetry JavaScript SDK 3.0
> 原文链接：<https://opentelemetry.io/blog/2026/otel-js-sdk-3-0/>
> 发布日期：2026-11-05

---

## 核心要点

- OpenTelemetry JavaScript SDK 发布 3.0
- 2.x 将在 3.0.0 发布后继续支持一年
- 3.0 的主要变化可以概括为六点
- 这是一次有明确清理目标的大版本
- 所有 opentelemetry-js-contrib 的包都已同步更新到对应版本

## 导读

[OpenTelemetry JavaScript](https://opentelemetry.io/docs/languages/js/) 已发布 SDK 3.0（[稳定版 v3.0.0 包][sdk-v3.0.0] 与[实验性 v0.300.0 包][sdk-v0.300.0]）以及 API [1.10.0][api-v1.10.0]。（全文分 5 个小节展开。）

---

[sdk-v3.0.0]:
  https://github.com/open-telemetry/opentelemetry-js/releases/tag/v3.0.0
[sdk-v0.300.0]:
  https://github.com/open-telemetry/opentelemetry-js/releases/tag/experimental%2Fv0.300.0
[api-v1.10.0]:
  https://github.com/open-telemetry/opentelemetry-js/releases/tag/api%2Fv1.10.0

> [!NOTE] 迁移指南
>
> 关于破坏性变更的详细说明，请参阅 [OpenTelemetry JS SDK 3.x 迁移指南][migration guide]。

[migration guide]:
  https://github.com/open-telemetry/opentelemetry-js/blob/44be44c2ed8a1e0fb0fd06a2142fca49c0ebbec3/doc/3.x/migration-guide.md

## JS SDK 3.x 是什么？

JS SDK 3.x 涵盖从 [`opentelemetry-js` 仓库](https://github.com/open-telemetry/opentelemetry-js) 发布的 `@opentelemetry/*` JavaScript 包的新版本，API 与 semantic-conventions 包除外。这个新的大版本中，稳定包的版本号为 `>=3.0.0`，不稳定包的版本号为 `>=0.300.0`。完整的包列表见[迁移指南][migration guide]。

此外，[`opentelemetry-js-contrib` 仓库中的所有包](https://github.com/open-telemetry/opentelemetry-js-contrib/tree/3c07d44fc3d9d890fc659e653acde418ee081c51/packages)都已升级到 JS SDK 3.x 并发布。

根据 [OpenTelemetry 指南](https://opentelemetry.io/docs/specs/otel/versioning-and-stability/#sdk-support)，稳定 SDK 包的 2.x 版本将在 3.0.0 发布后继续支持一年。

> 💡 **译注**：JS 生态的包版本号一直容易让人困惑。OTel JS 把包分成两类：**稳定包**（SDK 主体，如 `@opentelemetry/sdk-trace`）走 `3.0.0` 这种主版本号，**实验性包**（尚未承诺稳定 API 的插件、exporter 等）走 `0.300.0` 这种 `0.x` 版本号。两者同属「SDK 3.x」这一代。另外 `@opentelemetry/api` 的版本是独立的 `1.10.0`——API 是横跨几乎所有语言的稳定契约，升级 SDK 通常不需要动 API 的 import。

## 有哪些变化？

- **支持的最低 Node.js 版本提升到 `>=22.15.0`**。这意味着对 Node.js 18 和 20 的支持已经终止。
- 现在所有包都提供[**规范的 ES Module（ESM）与 CommonJS 导出**](https://github.com/open-telemetry/opentelemetry-js/blob/44be44c2ed8a1e0fb0fd06a2142fca49c0ebbec3/doc/3.x/migration-guide.md#-dual-cjsesm-exports)。这对 ESM 用户和打包工具用户应该会友好得多。
- 按照 OTEP 4485，API 的部分位置（例如 span attributes、log record attributes）新增了**复杂属性（complex attributes）**支持。API 的另一部分只支持简单属性（例如 resource attributes、metric attributes）。参见[迁移指南中的说明](https://github.com/open-telemetry/opentelemetry-js/blob/44be44c2ed8a1e0fb0fd06a2142fca49c0ebbec3/doc/3.x/migration-guide.md#-support-for-complex-attribute-values)。
- `@opentelemetry/api-logs` 包已并入 `@opentelemetry/api`，因为**Logs 信号已经稳定！** 随着 Logs 稳定，OpenTelemetry 的三大信号（Traces、Metrics 和 Logs）在 JavaScript 中全部达到稳定。关于这次稳定化会有另一篇博客专门介绍。
- [多个 Tracing SDK 包已合并](https://github.com/open-telemetry/opentelemetry-js/blob/44be44c2ed8a1e0fb0fd06a2142fca49c0ebbec3/doc/3.x/migration-guide.md#-opentelemetrysdk-trace-base-package-removed)进 `@opentelemetry/sdk-trace` 包，消除了一些容易混淆的 API，并与其他信号的 SDK 保持一致。
- 许多已废弃的包被移除，包括 `@opentelemetry/propagator-jaeger`、`@opentelemetry/exporter-jaeger`、`@opentelemetry/shim-opentracing` 和 `@opentelemetry/shim-opencensus`。完整列表见迁移指南。
- **公共接口发生了变化**。若干公共类型与类名被重命名或移动。

_API_ 包（`@opentelemetry/api`）没有破坏性变更。同样，按[零代码插桩](https://opentelemetry.io/docs/zero-code/js/)所述使用 `@opentelemetry/auto-instrumentations-node` 包的用户也无需改动。

关于迁移到 3.x / 0.300.x 的更多细节与说明，请参阅[迁移指南][migration guide]。

## 为什么要做这次变更？

从 2025 年 3 月的 [SDK 2.0 发布](https://opentelemetry.io/blog/2025/otel-js-sdk-2-0/)开始，OTel JS SIG 就设定了大约每年发布一个新 SDK 大版本的目标。这个节奏让我们能够跟上[新的 Node.js 大版本](https://github.com/nodejs/release#release-schedule)，以及更近期的 JavaScript 生态与工具链改进。

具体到 3.0：

- Node.js 20 已于 2026 年 4 月到达生命周期终点（EOL）。
- 要提供规范的 ESM 导出，必须改动包的入口点。
- 移除已废弃与无人维护的包，可以让 SIG 专注于当前特性。
- Logs 稳定化与复杂属性支持需要改动 API 和 SDK。

下图示意这次大版本升级中包层的重组关系：

```
  升级前                                  升级后 (SDK 3.x)
  ┌───────────────────────────┐           ┌───────────────────────────┐
  │ @opentelemetry/api 1.x    │           │ @opentelemetry/api 1.10.0 │
  │ @opentelemetry/api-logs   │──────────▶│   └─ Logs API 已并入     │
  └───────────────────────────┘  合并     └───────────────────────────┘
  ┌───────────────────────────┐           ┌───────────────────────────┐
  │ sdk-trace-base            │           │ @opentelemetry/sdk-trace  │
  │ sdk-trace-node            │──────────▶│   （多个包合并为一）      │
  │ sdk-trace-web             │  合并     └───────────────────────────┘
  └───────────────────────────┘
  ┌───────────────────────────┐           ┌───────────────────────────┐
  │ propagator-jaeger         │           │        已移除             │
  │ exporter-jaeger           │──────────▶│  （提 Issue 前先看迁移     │
  │ shim-opentracing          │  删除     │    指南中的替代方案）      │
  │ shim-opencensus           │           └───────────────────────────┘
  └───────────────────────────┘
      包入口点 CJS only               →       CJS + ESM 双导出
      Node.js 18 / 20 支持            →       Node.js >= 22.15.0
```

## 我可以如何参与？

有几种方式可以参与塑造 SDK 3.x 及以后的版本：

- 试用 [v3.0.0][sdk-v3.0.0] 与 [v0.300.0][sdk-v0.300.0] 版本并提供反馈。
- 阅读我们的[贡献指南](https://github.com/open-telemetry/opentelemetry-js/blob/44be44c2ed8a1e0fb0fd06a2142fca49c0ebbec3/CONTRIBUTING.md)，了解如何贡献。
- 参加我们的 [SIG 会议](https://github.com/open-telemetry/community/blob/2c7afdc7fef121bcded259c1234489b834a770e8/sigs.md#javascript-sdk)。
- 在 [Slack](https://cloud-native.slack.com/archives/C01NL1GRPQR) 上协作。

## 致谢

发布一个大版本需要大量协同工作，没有许多人的投入，SDK 3.0 不会存在。感谢 OpenTelemetry JavaScript SIG 的设计讨论、迁移 PR、漫长的评审，以及关于「哪些该破坏、哪些该保留」的许多审慎决策。也感谢更广泛的 OpenTelemetry 社区，以及每一位为这次发布做出贡献的人。

---

## 总结

**关键结论**

- OpenTelemetry JavaScript SDK 发布 3.0
- 2.x 将在 3.0.0 发布后继续支持一年
- 3.0 的主要变化可以概括为六点

**行文脉络**

- JS SDK 3.x 是什么？
- 有哪些变化？
- 为什么要做这次变更？
- 我可以如何参与？
- 致谢

*（本段由正文结构与核心要点自动整理。）*
