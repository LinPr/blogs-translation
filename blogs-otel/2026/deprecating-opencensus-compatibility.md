# 弃用 OpenCensus 兼容性要求

> 原文标题：Deprecating OpenCensus compatibility requirements
> 原文链接：<https://opentelemetry.io/blog/2026/deprecating-opencensus-compatibility/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry 规范项目于 2026 年 6 月 12 日合并 PR 5138，正式弃用规范中的 OpenCensus 兼容性要求
- 这是规范层面的弃用，不是立即移除兼容性材料，现有 Shim 工件可在弃用期内继续维护
- OpenCensus 是 Google 于 2017 年开源的观测框架，提供 Trace 和 Metric 采集能力
- 本次变更属于规范弃用，最早移除时间为 2027 年 6 月（弃用后至少 1 年）
- 支持渐进式迁移（依赖库可先迁移，应用代码稍后跟进）
- 现有实现可继续维护一段时间

## 导读

2026 年 6 月 12 日，OpenTelemetry Specification 项目合并了 [PR #5138](https://github.com/open-telemetry/opentelemetry-specification/pull/5138)，在规范中弃用了 OpenCensus 兼容性要求。（全文分 5 个小节展开。）

---

这次变更让规范与生态现状对齐：[OpenCensus 自 2023 年 7 月 31 日起已归档](https://opentelemetry.io/blog/2023/sunsetting-opencensus/)，OpenTelemetry 的 OpenCensus shim 已提供稳定的迁移桥梁超过三年。

这是对规范要求的弃用，并非立即移除兼容性内容，也不要求立即移除既有的 shim 产物。

## 变更内容

- 规范中的 OpenCensus 兼容性要求被弃用。
- 新的 SDK 或实现不再需要实现新的 OpenCensus 兼容性。
- 既有的 OpenCensus shim 在弃用期内 _可以_ 继续为向后兼容提供支持。
- 新工作应面向原生 OpenTelemetry API、SDK 和基于 OTLP 的工作流，而不是引入新的 OpenCensus 依赖。

> 💡 **译注**：OTLP（OpenTelemetry Protocol）是 OTel 标准数据传输协议；shim 是为兼容旧 API 而提供的薄适配层，让基于 OpenCensus/OpenTracing API 写的代码平滑迁移到 OpenTelemetry。

## 为什么是现在？

OpenCensus 于 2023 年 7 月归档，生态采用已收敛到原生 OpenTelemetry API 与基于 OTLP 的工作流。项目此前已有多轮分阶段弃用的先例，包括 [2023 年 OpenCensus 仓库的 sunset](https://opentelemetry.io/blog/2023/sunsetting-opencensus/)、[Zipkin exporter 弃用](https://opentelemetry.io/blog/2025/deprecating-zipkin-exporters/)（[spec PR #4715](https://github.com/open-telemetry/opentelemetry-specification/pull/4715)）以及 [OpenTracing 兼容性弃用](https://opentelemetry.io/blog/2026/deprecating-opentracing-compatibility/)（[spec PR #4938](https://github.com/open-telemetry/opentelemetry-specification/pull/4938)）。

## 时间线与策略

- **规范弃用**：自 **2026 年 6 月** 起生效。
- **规范最早移除**：不早于 **2027 年 6 月**，按合并后的规范文本执行。
- **Shim 支持**：既有的 OpenCensus shim 将遵循 [OpenTelemetry SDK 稳定性保证](https://opentelemetry.io/docs/specs/otel/versioning-and-stability/#sdk-support)，继续维护至少一年。

## 用户应做什么？

如果你仍在依赖 OpenCensus shim，现在正是规划迁移到原生 OpenTelemetry API 和 SDK 的时机。

可先查阅：

- 2023 年 sunset 公告中的[如何迁移到 OpenTelemetry](https://opentelemetry.io/blog/2023/sunsetting-opencensus/#how-to-migrate-to-opentelemetry)。
- [OpenCensus 兼容性规范——迁移路径](https://opentelemetry.io/docs/specs/otel/compatibility/opencensus/#migration-path)。
- 各语言的 shim：[Go](https://github.com/open-telemetry/opentelemetry-go/tree/928d4f3726bf08e5be046752ebae169ad9f9376a/bridge/opencensus)、[Java](https://github.com/open-telemetry/opentelemetry-java/tree/a5cd87f127cd8d4e5845bc1e29360f815a6f01c8/opencensus-shim)、[JavaScript](https://github.com/open-telemetry/opentelemetry-js/tree/13a035bc695996cf4aec885fef7b9866f48bc555/experimental/packages/shim-opencensus) 和 [Python](https://github.com/open-telemetry/opentelemetry-python/tree/51c1d1888c4045b8296e088fa307738685321bf3/shim/opentelemetry-opencensus-shim)。

## 结语

这里的弃用并不意味着立即移除 OpenCensus 兼容性内容。它要明确的是：新的 SDK 和插桩应面向原生 OpenTelemetry API 与 OTLP，并让规范与生态现状对齐。

请在 [spec PR #5138](https://github.com/open-telemetry/opentelemetry-specification/pull/5138) 或 [原始 issue #5109](https://github.com/open-telemetry/opentelemetry-specification/issues/5109) 上分享反馈或迁移阻碍。

---

## 总结

**关键结论**

- OpenTelemetry 规范项目于 2026 年 6 月 12 日合并 PR 5138，正式弃用规范中的 OpenCensus 兼容性要求
- 这是规范层面的弃用，不是立即移除兼容性材料，现有 Shim 工件可在弃用期内继续维护
- OpenCensus 是 Google 于 2017 年开源的观测框架，提供 Trace 和 Metric 采集能力

**行文脉络**

- 变更内容
- 为什么是现在？
- 时间线与策略
- 用户应做什么？
- 结语

*（本段由正文结构与核心要点自动整理。）*
