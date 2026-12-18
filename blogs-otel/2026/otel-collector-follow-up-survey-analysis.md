# OpenTelemetry Collector 后续调研

> 原文标题：OpenTelemetry Collector Follow-up Survey
> 原文链接：https://opentelemetry.io/blog/2026/otel-collector-follow-up-survey-analysis/
> 发布日期：文中未注明

---

## 核心要点

- End User SIG 在 2024 年首次 Collector 调查后，于 2025 年进行了后续调查，了解部署实践、使用模式和实施挑战的演变
- 小型部署（<100 Collectors）：25% 同时使用 K8s 和 VM
- 大型部署（100 Collectors）：50% 同时使用 K8s 和 VM
- 其中 86% 使用 ocb（2024: 80%）
- 25% 认为 ocb 难用（2024: 仅 2 人）

## 导读

2024 年，End User SIG 进行了一次 [Collector 调研](https://opentelemetry.io/blog/2024/otel-collector-survey/)，收集关于 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 实际使用情况和用户体验的反馈。该调研的见解为社区内的若干开发和优先级决策提供了依据。（全文分 4 个小节展开。）

---

作为后续，我们在 2025 年又进行了一次调研，以了解部署实践、使用模式和实现挑战自那时以来的演变。本文分析了调研结果，并突出了与上一年相比的显著变化。

## 关键发现

- Collector 部署持续增长（65% 运行超过 10 个 Collector），Kubernetes 仍占主导（81%），同时虚拟机（VM）使用率从 33% 大幅增长至 51%。
- 部署规模较小的用户中约有四分之一，部署规模较大的用户中约有一半，同时使用 Kubernetes 和 VM。
- 又有 13% 的人现在自行构建 Collector，而 61% 的 OTel 用户无法认同 [OpenTelemetry Collector Builder](https://opentelemetry.io/docs/collector/extend/ocb/) 易于使用。
- 大型组织（>100 个 Collector）采集更多 metrics 和 logs。另一方面，较小组织（<100 个 Collector）采集更多 traces。
- otlphttpexporter、datadogexporter、filelogreceiver、k8sclusterreceiver、filereceiver、attributesprocessor、transformprocessor、routingconnector、datadogconnector、storage、zpages 和 filestorage 的使用量增加，而 memorylimiterprocessor 减少。
- 配置管理与解析、稳定性以及 Collector 可观测性是最主要的改进诉求。

> 💡 **译注**：OpenTelemetry Collector 的核心组件分为 receivers（接收器，接入数据）、processors（处理器，处理数据）、exporters（导出器，发送数据）、connectors（连接器，连接管道）、extensions（扩展，提供辅助功能）。文中的 otlphttpexporter、datadogexporter 等均为具体组件名称。

## 详细洞察

### 部署规模与环境

去年，关于用户生产环境中 Collector 数量的问题分类方式与今年不同。这是因为很多人在 2024 年调研中报告拥有超过 10 个 Collector，这促使我们在 2025 年调研中将分类细化为更多层级。为便于比较，我们将 2025 年分类缩小后发现有 65%（+10%）拥有超过 10 个 Collector，15%（-7%）有 2 到 5 个 Collector，而拥有 1 个 Collector 和 6-10 个 Collector 的用户数量没有变化。

在部署位置方面，OTel 用户仍严重偏好 Kubernetes（81%，与上一年持平），51%（+18%）报告使用 VM，18%（+7%）使用裸金属。在 2025 年调研中，没有受访者选择 HashiCorp Nomad 作为首选部署位置。

VM 使用率 18% 的增长引发了一些问题：有多少 VM 用户同时也使用 Kubernetes？他们的部署规模如何？我们发现，部署规模较小（<100 个 Collector）的用户中约有四分之一，部署规模较大（>100 个 Collector）的用户中约有一半，同时使用 Kubernetes 和 VM。

![image1](https://opentelemetry.io/blog/2026/otel-collector-follow-up-survey-analysis/collectors-in-production-2024-2025.png)

![image2](https://opentelemetry.io/blog/2026/otel-collector-follow-up-survey-analysis/collectors-in-prod-2025.png)
![image3](https://opentelemetry.io/blog/2026/otel-collector-follow-up-survey-analysis/collector-deployment-location.png)

带 * 的部署位置表示在 90% 置信水平下显著

![image4](https://opentelemetry.io/blog/2026/otel-collector-follow-up-survey-analysis/k8s-vm-deployment-2025.png)

### 使用与部署场景

Kubernetes 使用场景呈现与去年调研类似的趋势：58%（-7%）gateway，50%（-2%）daemonset，23%（-1%）sidecar，14%（+1%）statefulset。这些百分比差异可以忽略不计。

![image5](https://opentelemetry.io/blog/2026/otel-collector-follow-up-survey-analysis/K8s-scenarios.png)

### 定制与配置

自行构建 Collector 的 OTel 用户比例增长至 46%（+13%）。在这 55 位自行构建 Collector 的用户中，47 位（86%）使用 OpenTelemetry Collector Builder（相比之下去年为 80%），21 位（约 25%）用户报告 Collector Builder 难以使用，而去年仅有 2 位。

同样值得注意的是，仅 39% 的受访者确信认同 Collector Builder 易于使用，其余 61% 表示中立或难以使用（表明有很大改进空间）。

![image6](https://opentelemetry.io/blog/2026/otel-collector-follow-up-survey-analysis/build-own-collector.png) ![image7](https://opentelemetry.io/blog/2026/otel-collector-follow-up-survey-analysis/otel-use-collector-builder-n55.png)
![image8](https://opentelemetry.io/blog/2026/otel-collector-follow-up-survey-analysis/use-otel-collector-builder.png)

### 监控与可观测性

关于 Collector 的监控，约 23%（比去年减少 6%）报告不监控 Collector。然而，2024 年调研中 82% 报告采集内部 metrics 和 logs，而 2025 年调研显示 83% 采集 metrics，61% 采集 logs，25% 采集 traces。这表明 metrics 是最常采集的内部遥测。此外，我们检查了 Collector 数量是否影响所监控的遥测类型。我们发现运行 100+ 个 Collector 的人确实采集 metrics 但很少采集 traces。

![image9](https://opentelemetry.io/blog/2026/otel-collector-follow-up-survey-analysis/monitor-collector-using-internals.png)
![image10](https://opentelemetry.io/blog/2026/otel-collector-follow-up-survey-analysis/collector-telemetry-types.png)
![image11](https://opentelemetry.io/blog/2026/otel-collector-follow-up-survey-analysis/collectors-vs-telemetry-types.png)

### OTel 组件使用情况

在我们尝试比较 2025 年与上一年组件采用变化时，我们计算了前 10 大组件（使用 2025 年调研）的百分比差异，以下组件使用量在 90% 置信水平下发生了显著变化：

- **Receivers**：filelogreceiver、k8sclusterreceiver 和 filereceiver 增加
- **Processors**：attributesprocessor 和 transformprocessor 增加，而 memorylimiterprocessor 减少
- **Exporters**：otlphttpexporter 和 datadogexporter 增加，而 lokiexporter 减少
- **Connectors**：routingconnector 和 datadogconnector 增加
- **Extensions**：storage、zpages 和 filestorage 增加

![image13](https://opentelemetry.io/blog/2026/otel-collector-follow-up-survey-analysis/receivers.png) ![image14](https://opentelemetry.io/blog/2026/otel-collector-follow-up-survey-analysis/processors.png) ![image12](https://opentelemetry.io/blog/2026/otel-collector-follow-up-survey-analysis/exporters.png)
![image15](https://opentelemetry.io/blog/2026/otel-collector-follow-up-survey-analysis/connectors.png) ![image16](https://opentelemetry.io/blog/2026/otel-collector-follow-up-survey-analysis/extensions.png)

## 改进领域

OTel 用户在多选回答中表达了希望改进的领域：约 63% 表示配置管理与解析，52% 表示稳定性，43% 希望改进 Collector 可观测性，29% 希望支持更多 receivers 或 exporters。

> [!NOTE]
>
> 我们无法将 2024 年结果与 2025 年结果直接比较，因为提问方式不同。

![image17](https://opentelemetry.io/blog/2026/otel-collector-follow-up-survey-analysis/collector-improvment-request.png)

更详细地，用户用文字表达了他们关于应改进之处的建议：

### 配置、重配置与运维灵活性

用户一致强调在动态生产环境中运维 Collector 的困难，尤其是配置变更需要完全重启时。用户强烈希望拥有更细粒度的重配置能力，允许单独修改或重启管道，从而实现更安全、更灵活的大规模运维。

> _"单管道重配置和重启，无需断开其他连接和管道——如果一个管道需要更改，不应该重启整个 Collector。"_

### 性能、可扩展性与资源效率

随着 Collector 部署规模增长，性能和资源使用正成为更明显的瓶颈。受访者指出启动延迟和某些组件的高资源消耗是直接影响其在大型或资源受限环境中高效运行 Collector 能力的问题。

> _"spanmetrics connector 需要大量资源，更快的启动时间将显著改善大规模运维 Collector。"_

### 文档质量、可访问性与信号一致性

文档是一个反复出现的挑战，尤其在高级配置、跨信号一致性和实用使用指导方面。用户还强调需要跨不同信号更清晰的文档，以及为非英语社区提供更好的可访问性。

> _"文档需要改进，需要更一致的信号支持和更好的指导——包括英语以外的语言资源。"_

### 开发者体验与可扩展性

构建自定义组件功能强大但困难，用户描述了陡峭的学习曲线和缺乏清晰、最新的指导。许多人报告依赖 GitHub issue 而非官方文档来了解最佳实践，使可扩展性比必要的更难。

> _"学习编写自定义 exporter 的最佳和最新模式非常痛苦——我们主要依赖 GitHub issue 来了解社区的发展方向。"_

### 生态缺口与组件覆盖

受访者强调缺失或维护不足的组件是更广泛采用的障碍，尤其在特定平台、exporters 和 receivers 方面。在某些情况下，用户诉诸运行独立组件或构建自定义 exporter 来填补这些缺口。

> _"我们使用独立的 CloudWatch exporter，因为 awscloudwatchmetricsreceiver 没有维护者。"_

### 可靠性、健康与向后兼容性

在生产中可靠运行 Collector 仍是关键关切，用户呼吁更强的健康检查、更安全的升级和更清晰的向后兼容性保证，以降低运维风险。

> _"更健壮的 health extension 和更强的向后兼容性保证对于在生产中安全运维 Collector 至关重要。"_

## 结论

2025 年后续调研强化了 OpenTelemetry 用户在实践中已体验到的情况：OpenTelemetry Collector 已牢固确立为生产基础设施，但大规模运维仍具挑战。部署规模更大且更加混合化，定制化程度增加，组件使用持续演变，但配置管理、稳定性、可观测性和文档仍对用户构成实质性摩擦。这些结果突显了持续社区投入最能产生影响的地方——不仅是添加新功能，更在于让 Collector 在真实环境中更易运维、扩展和演进。这些见解将帮助指导项目中的持续讨论和优先级排序，因为 Collector 将继续与用户共同成长。

---

## 总结

**关键结论**

- End User SIG 在 2024 年首次 Collector 调查后，于 2025 年进行了后续调查，了解部署实践、使用模式和实施挑战的演变
- 小型部署（<100 Collectors）：25% 同时使用 K8s 和 VM
- 大型部署（100 Collectors）：50% 同时使用 K8s 和 VM

**行文脉络**

- 关键发现
- 详细洞察
- 改进领域
- 结论

*（本段由正文结构与核心要点自动整理。）*
