# 弃用 Zipkin Exporter

> 原文标题：Deprecating Zipkin Exporter
> 原文链接：https://opentelemetry.io/blog/2025/deprecating-zipkin-exporters/
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry 项目宣布弃用 Zipkin exporter 规范，转而推荐使用 Zipkin 的 OTLP 接收支持
- 这一决策基于对各语言生态系统使用模式的分析：社区强烈倾向于使用 OTLP，Zipkin exporter 采用率有限（在某些语言中甚至低于已弃用的 Jaeger exporter）
- 成为 OTLP 的"消费者"而非"生产者"
- 参考：SDK Stability Guarantees

## 导读

OpenTelemetry 项目正在弃用 Zipkin exporter 规范，转而采用 [Zipkin 的 OTLP 接收支持](https://github.com/openzipkin-contrib/zipkin-otel)。（全文分 3 个小节展开。）

---

OpenTelemetry 项目正在弃用 Zipkin exporter 规范，转而采用
[Zipkin 的 OTLP 接收支持](https://github.com/openzipkin-contrib/zipkin-otel)。

感谢所有 Zipkin 贡献者帮助 OpenTelemetry 达到这一里程碑！

在分析各语言生态系统中的使用模式后，我们观察到社区已强烈倾向于 OTLP，而 Zipkin exporter 的采用有限——在几种语言中，甚至比已弃用的 Jaeger exporter 还要少。再加上相关 issue 上极少的用户参与以及替代方案的可用性，我们认为现在是时候在 OTel SDK 中淘汰 Zipkin exporter 了。

## 时间线和迁移路径

- **规范弃用**：自 2025 年 12 月起生效。
- **SDK 支持**：现有的 stable Zipkin exporter 将继续接收安全补丁和关键 bug 修复，至少到 **2026 年 12 月**，遵循
  [SDK 稳定性保证](https://opentelemetry.io/docs/specs/otel/versioning-and-stability/#sdk-support)。
- **新 SDK**：新的语言 SDK 无需实现 Zipkin exporter。

## 用户应该怎么做？

如果你当前正在使用 Zipkin exporter，你有两条迁移路径：

- **切换到 OTLP**（推荐）：配置你的应用使用 OTLP 发送 trace，并启用
  [Zipkin 的 OTLP 接收支持](https://github.com/openzipkin-contrib/zipkin-otel)。
- **使用 Collector**：通过 OpenTelemetry Collector 路由你的 OTLP 数据，使用其
  [Zipkin exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/exporter/zipkinexporter?from_branch=main)。

> 💡 **译注**：OTLP（OpenTelemetry Protocol）是 OTel 的标准数据传输协议；Zipkin exporter 是过去 SDK 内置的、用于直接把 trace 发往 Zipkin 后端的导出器组件。

## 有疑问？

请在 CNCF Slack 的
[#otel-specification](https://cloud-native.slack.com/archives/C01N7PP1THC)
频道联系我们，或在
[opentelemetry-specification](https://github.com/open-telemetry/opentelemetry-specification)
仓库创建 issue。

---

## 总结

**关键结论**

- OpenTelemetry 项目宣布弃用 Zipkin exporter 规范，转而推荐使用 Zipkin 的 OTLP 接收支持
- 这一决策基于对各语言生态系统使用模式的分析：社区强烈倾向于使用 OTLP，Zipkin exporter 采用率有限（在某些语言中甚至低于已弃用的 Jaeger exporter）
- 成为 OTLP 的"消费者"而非"生产者"

**行文脉络**

- 时间线和迁移路径
- 用户应该怎么做？
- 有疑问？

*（本段由正文结构与核心要点自动整理。）*
