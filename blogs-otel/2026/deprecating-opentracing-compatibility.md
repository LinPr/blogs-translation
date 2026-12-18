# 废弃 OpenTracing 兼容性要求

> 原文标题：Deprecating OpenTracing compatibility requirements
> 原文链接：<https://opentelemetry.io/blog/2026/deprecating-opentracing-compatibility/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry 规范项目于 2026 年 3 月 19 日合并 PR 4938，正式弃用规范中的 OpenTracing 兼容性要求
- 此变更使规范与生态现状对齐：OpenTracing 已归档多年，新集成应使用原生 OpenTelemetry API 和 SDK，而非基于 OpenTracing Shim
- 这是规范层面的弃用，不是立即移除兼容性材料，现有 Shim 工件可在弃用期内继续支持

## 导读

2026 年 3 月 19 日，OpenTelemetry Specification 项目合并了 [PR #4938](https://github.com/open-telemetry/opentelemetry-specification/pull/4938)， 在规范中废弃了 OpenTracing 兼容性要求。（全文分 4 个小节展开。）

---

2026 年 3 月 19 日，OpenTelemetry Specification 项目合并了
[PR #4938](https://github.com/open-telemetry/opentelemetry-specification/pull/4938)，
在规范中废弃了 OpenTracing 兼容性要求。

这一变更使规范与生态系统的现状保持一致：OpenTracing 已被归档多年，新的集成应使用原生
OpenTelemetry API 和 SDK，而不是基于 OpenTracing shim 要求构建。

这是对规范要求的废弃，并非立即移除兼容性材料，也不是要求立即移除既有的 shim 产物。

## 变更内容

- 规范中的 OpenTracing 兼容性要求已被废弃。
- 对于新的 SDK 或实现，不再要求实现新的 OpenTracing 兼容性。
- 既有的 OpenTracing shim 可在废弃期内继续支持，以保持向后兼容。
- 新的工作应面向原生 OpenTelemetry API、SDK 和基于 OTLP 的工作流，而非引入新的
  OpenTracing 依赖。

> 💡 **译注**：OTLP（OpenTelemetry Protocol）是 OTel 的标准遥测传输协议；OpenTracing 是
> OTel 的前身项目之一（另一个是 OpenCensus），已被归档。shim 指的是让基于旧 API 编写的代码
> 能在 OTel SDK 上运行的兼容层。

## 为什么是现在

OpenTracing 本身已被归档多年，生态采纳已向原生 OpenTelemetry API 和基于 OTLP 的工作流
收敛。项目此前也有此类分阶段废弃工作的先例，例如在
[PR #4715](https://github.com/open-telemetry/opentelemetry-specification/pull/4715) 中废弃
Zipkin exporter。

## 时间线与策略

- **规范废弃**：自 **2026 年 3 月** 起生效。
- **最早规范移除时间**：**不早于 2027 年 3 月**，如合并后的规范文本所述。

## 用户应做什么

如果你仍依赖 OpenTracing shim，现在是规划迁移到原生 OpenTelemetry API 和 SDK 的合适时机。

可先阅读：

- [从 OpenTracing 迁移](https://opentelemetry.io/docs/compatibility/migration/opentracing/)
- [OpenTracing 兼容性规范页面](https://opentelemetry.io/docs/specs/otel/compatibility/opentracing/)

---

## 总结

**关键结论**

- OpenTelemetry 规范项目于 2026 年 3 月 19 日合并 PR 4938，正式弃用规范中的 OpenTracing 兼容性要求
- 此变更使规范与生态现状对齐：OpenTracing 已归档多年，新集成应使用原生 OpenTelemetry API 和 SDK，而非基于 OpenTracing Shim
- 这是规范层面的弃用，不是立即移除兼容性材料，现有 Shim 工件可在弃用期内继续支持

**行文脉络**

- 变更内容
- 为什么是现在
- 时间线与策略
- 用户应做什么

*（本段由正文结构与核心要点自动整理。）*
