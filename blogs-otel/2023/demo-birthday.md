# OpenTelemetry Demo 一周年（1.4）

> 原文标题：The OpenTelemetry Demo Turns 1(.4)
> 原文链接：https://opentelemetry.io/blog/2023/demo-birthday/
> 发布日期：2023-04-12

---

## 核心要点

- OpenTelemetry Demo 项目迎来一周年纪念（v1.4.0 版本发布），距离 1.0.0 GA 版本已过去 6 个月
- 该项目是一个完整的微服务电商演示应用，展示 OpenTelemetry 在真实场景中的使用
- 20 个官方供应商分支意味着广泛的生态系统支持
- 多种语言：Java、Go、Python、JavaScript、C、PHP、Rust、Kotlin 等
- 真实场景：购物车、结账、推荐、广告、支付、邮件通知等
- 完整可观测性：Traces、Metrics、Logs 全覆盖

## 导读

![OTel Demo 一周年 1.4](demo-birthday-3.png 'The OTel Demo turns 1.4')（全文分 3 个小节展开。）

---

在准备 1.4.0 发布之际，我们难以置信 [OpenTelemetry demo](https://opentelemetry.io/docs/demo/) 已经一岁了，距离我们 [1.0.0 发布](https://opentelemetry.io/blog/2022/announcing-opentelemetry-demo-release/)宣布 GA 也已半年。

## 项目里程碑

demo 在第一年取得了令人瞩目的里程碑：超过 **70 名贡献者、20 个官方厂商 fork、780 个 GitHub star 和 18 万次 Docker 拉取**。项目团队一直在努力添加新能力并改进现有能力——_合并了 460 多个 PR、用新语言重写了 5 个服务，并新增了 7 个全新组件/服务_。

稳定语义约定的时间总是飞快。那么 1.0.0 和 1.4.0 之间到底变了什么？其实变化相当大。

## 亮点

- **构建时间提升 2 倍，尽管新增了更多服务**
- _新增对 arm64 架构（M1 和 M2 Mac）的支持_
- **使用 Kafka 的新异步支持，以及新的 Fraud Detection（Kotlin）/ Accounting（Go）服务**
- _新增 Kubernetes manifest，无需 Helm 即可部署到 Kubernetes_
- **更多开箱即用的仪表板，例如我们的 [Collector 数据流仪表板](https://opentelemetry.io/docs/demo/collector-data-flow-dashboard/)**
- **大量前端 bug 修复**
- _Collector 中的首个 [Connector](https://github.com/open-telemetry/opentelemetry-collector/blob/9fd84668bb02d15e0b055516b7eaefc988e0b33a/connector/README.md?from_branch=main)，用于演示遥测管道如何被串联_
- **新的 OTel SDK，例如 Java logging SDK 和 JavaScript/Go Metric SDK**
- _Ad、Currency、Product Catalog 服务中新增的手动 metric instrument_
- **PHP 无需改动的自动插桩（auto-instrumentation）**
- _browser 和 compute resource detector，用基础设施信息丰富我们的数据_
- **更多[特性开关场景](https://opentelemetry.io/docs/demo/feature-flags/)，例如每展示 10 次 Ad 就生成一次失败**
- _通用稳定性改进，修复服务重启_

> 💡 **译注**：Connector 是 OpenTelemetry Collector 中一种特殊组件，既可以作为 exporter 接收数据，也可以作为 receiver 把数据重新发给另一条 pipeline，从而把多条遥测管道串联起来。

详细变更请查看我们的[发布说明](https://github.com/open-telemetry/opentelemetry-demo/releases)或 [changelog](https://github.com/open-telemetry/opentelemetry-demo/blob/06d55710725a6d3a3adcbc0f336c472c7ac4a69d/CHANGELOG.md?from_branch=main)。

## 参与其中

我们的贡献者是这一切的核心，项目团队对他们感激不尽。随着我们不断添加新能力、社区工具持续演进，新开发工作一直在进行。如果你想帮忙，请查看我们的[贡献指南](https://github.com/open-telemetry/opentelemetry-demo/blob/59c9b2ca32be41e464fedc1eed6dcf4ad1503c3d/CONTRIBUTING.md?from_branch=main)或加入我们的 [Slack 频道](https://cloud-native.slack.com/archives/C03B4CWV4DA)。

---

## 总结

**关键结论**

- OpenTelemetry Demo 项目迎来一周年纪念（v1.4.0 版本发布），距离 1.0.0 GA 版本已过去 6 个月
- 该项目是一个完整的微服务电商演示应用，展示 OpenTelemetry 在真实场景中的使用
- 20 个官方供应商分支意味着广泛的生态系统支持

**行文脉络**

- 项目里程碑
- 亮点
- 参与其中

*（本段由正文结构与核心要点自动整理。）*
