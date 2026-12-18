# OTel Go 指标 SDK 首个稳定版发布

> 原文标题：First stable release of OTel Go metric SDK
> 原文链接：https://opentelemetry.io/blog/2023/otel-go-metrics-sdk-stable/
> 发布日期：2023-09

---

## 核心要点

- OpenTelemetry Go v1.19.0 让 Go 的 metrics SDK 进入稳定状态。
- 稳定性保证从此覆盖 `go.opentelemetry.io/otel/sdk/metric` 模块。
- 上手与手动埋点文档分别在 getting started 与 instrumentation#metrics。

## 导读

这是一条精确的里程碑：不是「Go SDK 稳定了」，而是「Go SDK 里的 metrics 模块稳定了」。OpenTelemetry 的稳定性承诺按信号与模块分别给出，这条公告的价值就在于指出范围到底覆盖到哪个 import 路径。

---

Go 的 metrics SDK 终于通过 OpenTelemetry Go 的 [v1.19.0 版本](https://github.com/open-telemetry/opentelemetry-go/releases/tag/v1.19.0)达到了稳定状态。项目的稳定性保证现在适用于 [`go.opentelemetry.io/otel/sdk/metric`](https://pkg.go.dev/go.opentelemetry.io/otel/sdk/metric) 模块。

要了解更多，请查阅[快速上手](https://opentelemetry.io/docs/languages/go/getting-started)与[手动埋点指标](https://opentelemetry.io/docs/languages/go/instrumentation#metrics)文档。

> 💡 **译注**：「稳定性保证适用于某个模块」这句是 OTel 版本管理的核心机制：Go 的多模块（multi-module）布局让 trace、metric、log 各自的 SDK 可以有独立的版本号与兼容性承诺。所以你会在 go.mod 里看到不同模块不同版本——这不是版本混乱，而是刻意的，为的是让某一个信号的破坏性变更不牵连其他已稳定的信号。

---

## 总结

**关键结论**

- OpenTelemetry Go v1.19.0 让 Go 的 metrics SDK 进入稳定状态。
- 稳定性保证从此覆盖 `go.opentelemetry.io/otel/sdk/metric` 模块。
- 上手与手动埋点文档分别在 getting started 与 instrumentation#metrics。

*（本段由正文结构与核心要点整理。）*
