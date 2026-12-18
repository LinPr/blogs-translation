# Prometheus 兼容性调查洞察

> 原文标题：Insights from the Prometheus Compatibility Survey
> 原文链接：<https://opentelemetry.io/blog/2024/prometheus-compatibility-survey/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry Prometheus SIG 联合 End User SIG 进行了 Prometheus 兼容性调研，收到 86 份有效回复（5 份垃圾回复）
- 60% 用户偏好保留点号（而非转换为下划线）
- 54% 用户偏好在指标名中包含单位，但仅 37% 认为应该强制要求
- 偏好相关性：偏好单位后缀的用户也倾向于转换点号为下划线

## 导读

[Prometheus](https://prometheus.io/) 和 OpenTelemetry 是 [CNCF 可观测性版图](https://landscape.cncf.io/guide#observability-and-analysis--observability)中最活跃、最受欢迎的两个项目。自 OpenTelemetry 早期起，两个社区就一直在合作以改善两个项目之间的兼容性。OpenTelemetry Prometheus SIG 一直主导这项工作，并有来自 OpenTelemetry 和 Prometheus 双方维护者的积极参与。（全文分 8 个小节展开。）

---

目前已有一份[详细的、实验性规范](https://opentelemetry.io/docs/specs/otel/compatibility/prometheus_and_openmetrics/)描述如何在 [OpenTelemetry 指标数据模型](https://opentelemetry.io/docs/specs/otel/metrics/data-model/#opentelemetry-protocol-data-model)与 [Prometheus 指标格式](https://github.com/prometheus/docs/blob/aafad80cf0520b646ccfcb39bbe5c4946d0e7922/docs/instrumenting/exposition_formats.md?from_branch=main)之间进行转换。它已被用于实现 OpenTelemetry SDK 的 Prometheus [(pull) exporter](https://pkg.go.dev/go.opentelemetry.io/otel/exporters/prometheus)、Prometheus 库的 [OTLP 导出](https://prometheus.github.io/client_java/otel/otlp/)、Prometheus server 的 [OTLP 接收](https://prometheus.io/docs/prometheus/2.55/feature_flags/#otlp-receiver)，以及 OpenTelemetry Collector 的 [Prometheus Receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/dbdb56d285d860849323346d58c83b14c1ed6c62/receiver/prometheusreceiver?from_branch=main)、[Prometheus Remote Write exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/b7fedfd4c04c78503c0cac618298a044e04d4b07/exporter/prometheusremotewriteexporter?from_branch=main) 和 [Prometheus (pull) exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/exporter/prometheusexporter?from_branch=main)。

> 💡 **译注**：Receiver 与 Exporter 是 OTel Collector pipeline 中的两类组件——Receiver 负责从外部来源接收遥测数据（如 Prometheus Receiver 拉取 Prometheus 格式指标），Exporter 负责将数据导出到后端（如 Prometheus Remote Write exporter 将指标推送到 Prometheus 兼容后端）。

最难以调和的领域之一是 OpenTelemetry 指标名在导出到 Prometheus 时会发生改变。例如，OpenTelemetry 的 `http.server.request.duration` 指标（单位为 `s`）在 Prometheus 中会被翻译为 `http_server_request_duration_seconds`。部分用户熟悉 Prometheus 命名约定，欣赏这种翻译与 Prometheus 生态中现有指标的一致性；另一些用户则在用原始 OpenTelemetry 名称查询无果时感到困惑。

Prometheus 正在其 [2024 路线图](https://prometheus.io/blog/2024/03/14/commitment-to-opentelemetry/#support-utf-8-metric-and-label-names)中推进对指标名中 UTF-8 字符的支持，这有可能允许在指标名中保留点号。为了更好地了解用户希望 Prometheus 查询体验是什么样的，[OTel x Prometheus 工作组](https://cloud-native.slack.com/archives/C01LSCJBXDZ)在 [OpenTelemetry End User SIG](https://opentelemetry.io/community/end-user/) 的帮助下[开展了一项调查](https://github.com/open-telemetry/sig-end-user/tree/e834e9da4494b626d1e4a4936fba31563b37b607/end-user-surveys/otel-prom-interoperability?from_branch=main)。确定默认翻译方案是稳定兼容性规范所剩的最后障碍之一。

该[调查收到 86 份回复（以及 5 份垃圾回复）](https://github.com/open-telemetry/sig-end-user/blob/b5cb097ca529cea62809d5078ef8e30a54ad86b9/end-user-surveys/otel-prom-interoperability/otel-prom-interoperability-survey.csv?from_branch=main)，包含许多有价值的反馈。感谢每一位参与者！

## 总体要点

- 多数（60%）倾向于在指标名中保留点号，而非翻译为下划线。
- 略过半数（54%）倾向于在名称中包含单位，但只有 37% 认为应当强制要求。
- 倾向于在指标名中包含单位的受访者，往往也倾向于将点号翻译为下划线。
- "单位和下划线"偏好群体的最佳预测因子是 Prometheus server 专家身份和 SRE 角色。
- "无单位和保留点号"偏好群体的最佳预测因子是 OpenTelemetry 库专家身份和开发者角色。

## 受访者画像

调查受访者大多来自大型（>1000 人）公司（52%）和科技行业（71%）。受访者更倾向于认为自己在 Prometheus 相关话题上是专家，而非 OpenTelemetry 相关话题；角色分布较为均匀。几乎所有受访者（>90%）都将指标存储在 Prometheus server 或其他开源 Prometheus 后端，并且几乎所有受访者都使用 PromQL 查询指标。

## 对当前状态的态度

总体而言，受访者对"OpenTelemetry 是否易于与 Prometheus 配合使用"这一问题持中立态度，并认为当前 OpenTelemetry 与 Prometheus 之间的翻译有些令人困惑。无论他们对单位或分隔符的看法如何，这一点是一致的。

## 点号与下划线

OpenTelemetry [规定](https://opentelemetry.io/docs/specs/semconv/general/naming/)约定应使用点号作为命名空间分隔符，使用下划线作为"多词点分隔组件"之间的分隔符（例如 `http.response.status_code`）。而 Prometheus [使用下划线](https://prometheus.io/docs/concepts/data_model/#metric-names-and-labels)作为分隔符。

目前，从 OpenTelemetry SDK 以 Prometheus 格式导出时，所有点号都会被改为下划线以符合 Prometheus 要求。我们希望了解使用这些 exporter 的 OpenTelemetry 用户是倾向于在原始指标名中保留点号，还是喜欢翻译为下划线以与现有 Prometheus 指标保持一致。

在表示使用 OpenTelemetry 产出指标、并以 PromQL 作为查询语言的用户中，60% 倾向于保留包含点号的原始 OpenTelemetry 指标名，40% 希望指标名只含下划线以匹配 Prometheus 约定。

![点号 vs 下划线饼图](<https://opentelemetry.io/blog/2024/prometheus-compatibility-survey/dots-vs-underscores.png)

当我们询问具体的 PromQL 查询或告警示例时，结果与上述大致吻合。约 42% 的用户只选择了含点号的查询，约 39% 只选择了含下划线的查询。其余 19% 选择了混合查询（含点号或下划线），表明他们对两种方式都可以接受。

## 指标名中的单位

OpenTelemetry [规定](https://opentelemetry.io/docs/specs/semconv/general/metrics/#units)单位通常不应包含在指标名中。Prometheus 约定[建议](https://prometheus.io/docs/practices/naming/#metric-names)将单位作为指标名的后缀。OpenMetrics 更进一步，[要求](https://github.com/prometheus/OpenMetrics/blob/v1.0.0/specification/OpenMetrics.md#unit)这一单位后缀。目前，从 OpenTelemetry SDK 以 Prometheus 格式导出时，单位会作为后缀添加到指标名。

在表示使用 OpenTelemetry 产出指标、并以 PromQL 作为查询语言的用户中，37% 认为单位应作为指标名的必需后缀，46% 认为不应在指标名中添加单位。其余 17% 倾向于在指标名中包含单位，但认为不应强制要求。

![指标名中的单位饼图](<https://opentelemetry.io/blog/2024/prometheus-compatibility-survey/units-in-metric-name.png)

当我们询问具体的 PromQL 查询或告警示例时，结果相比上述问题更偏向于在指标名中包含单位。约 45% 的用户只选择了包含单位的查询，约 28% 只选择了不包含单位的查询。其余 27% 选择了混合查询（包含或不包含单位），表明他们对两种方式都可以接受。

## 趋势

### 单位偏好与分隔符偏好的关联

偏好大致分为两组：希望保留包含点号的原始 OpenTelemetry 指标名且不含单位后缀的一组，以及倾向于按 Prometheus 约定更改名称的一组。在希望强制要求指标名中包含单位的受访者中，57% 也希望将点号改为下划线。在不希望指标名中包含单位的受访者中，77% 倾向于在指标名中保留点号。

### 群体差异

偏好"强制要求单位并将点号改为下划线"的最佳预测因子是 SRE 角色和 Prometheus server 配置专家身份。例如，88% 的 SRE 受访者倾向于将点号翻译为下划线。

偏好"保留含点号的 OpenTelemetry 名称且不含单位"的最佳预测因子是开发者角色和 OpenTelemetry 库专家身份。例如，88% 的开发者倾向于不将点号翻译为下划线。

## 其他反馈

对所有受访者而言，最常见的挑战是 OpenTelemetry 插桩的不稳定性以及对转换逻辑的困惑。偏好 OpenTelemetry 约定的受访者将 Prometheus 当前对 OpenTelemetry 概念（resource、scope、delta 时间性、单位元数据）的缺乏支持列为最重大的挑战。偏好 Prometheus 约定的受访者则认为 OpenTelemetry 的新概念令人困惑，并对 OpenTelemetry 偏离 Prometheus 既有约定感到不满。

在很大程度上，这些反馈与 OpenTelemetry 和 Prometheus 社区的未来计划一致。OpenTelemetry 语义约定 SIG 正致力于稳定各类插桩的约定。OpenTelemetry Prometheus 互操作 SIG 正致力于将本次调查的结果纳入兼容性规范。Prometheus 社区有[雄心勃勃的计划](https://prometheus.io/blog/2024/03/14/commitment-to-opentelemetry/)来增加对 OpenTelemetry 概念的支持。

## 保持联系

再次感谢每一位参与调查的人！我们依靠你的反馈来帮助指导 OpenTelemetry 的未来发展并确保它持续满足你不断演变的需求。我们将在以下渠道发布后续调查：

- [#otel-sig-end-user Slack 频道](https://cloud-native.slack.com/archives/C01RT3MSWGZ)——你也可以在这里联系我们！
- [最终用户资源页面](https://opentelemetry.io/community/end-user/)

你可以在 [#otel-prometheus-wg Slack 频道](https://cloud-native.slack.com/archives/C01LSCJBXDZ)提供进一步反馈或参与 OpenTelemetry 与 Prometheus 互操作性的讨论。

---

## 总结

**关键结论**

- OpenTelemetry Prometheus SIG 联合 End User SIG 进行了 Prometheus 兼容性调研，收到 86 份有效回复（5 份垃圾回复）
- 60% 用户偏好保留点号（而非转换为下划线）
- 54% 用户偏好在指标名中包含单位，但仅 37% 认为应该强制要求

**行文脉络**

- 总体要点
- 受访者画像
- 对当前状态的态度
- 点号与下划线
- 指标名中的单位
- 趋势
- 其他反馈
- 保持联系

*（本段由正文结构与核心要点自动整理。）*
