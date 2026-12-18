# OpenTelemetry Collector 调查洞察

> 原文标题：Insights from the OpenTelemetry Collector Survey
> 原文链接：https://opentelemetry.io/blog/2024/otel-collector-survey/
> 发布日期：文中未注明

---

## 核心要点

- \5 个 Collector：125/186
- \10 个 Collector：100/186
- Kubernetes 是 Collector 部署的主要平台（80.6%），其次是虚拟机（33.3%）和裸金属（10.8%）
- OTel Collector 主要作为网关使用（64.5%），这体现了它在聚合来自各种来源的遥测数据方面的关键作用
- Daemonset（51.6%）和 sidecar（23.7%）也是流行的部署模型，展示了 OTel Collector 在不同运维场景下的灵活性

## 导读

[OpenTelemetry（OTel）Collector](https://opentelemetry.io/docs/collector/) 已经成为观测和监控现代软件应用的基石工具。近期，End User SIG（终端用户特别兴趣小组）开展了一项调查，收集用户使用 OTel Collector 的反馈。虽然我们收到的 186 份反馈在统计意义上可能并不显著，但这是一个很好的开端，并提供了有价值的洞察。这些反馈包括用户的部署实践和实施挑战，对推动 OTel Collector 的未来方向很有帮助。（全文分 3 个小节展开。）

---

## 关键结论

- 公司通常拥有中到大规模的 Collector 部署：
  - \>5 个 Collector：125/186
  - \>10 个 Collector：100/186
- 自建 Collector 自定义二进制/发行版比预期更普遍（61/186），其中大多数人使用
  [OTel Collector Builder](https://github.com/open-telemetry/opentelemetry-collector-builder)
  来完成（49/61）
- 绝大多数将 Collector 部署在 Kubernetes 上（150/186）
- 相比于新增组件（14），用户更期望稳定性（59）、自我可观测性（53）和配置管理（59）

> 💡 **译注**：Collector 是 OTel 中负责接收、处理、导出遥测数据的核心组件；End User SIG 是 OTel 社区中代表终端用户利益的特别兴趣小组（Special Interest Group）。

## 详细洞察

### 部署规模与环境

我们的发现表明 OTel Collector 在大规模场景下被广泛使用，53.8%（100/186）的受访者部署了 10 个以上的 Collector，13.4%（25/186）运行 5 到 10 个 Collector，22%（41/186）运行 2 到 5 个 Collector。

![展示组织内运行 OTel Collector 数量的图表](https://opentelemetry.io/blog/2024/otel-collector-survey/deployment-scale.png)

Kubernetes 是 Collector 部署的主要平台（80.6%），其次是虚拟机（33.3%）和裸金属（10.8%）。

![展示 OTel Collector 部署位置的图表](https://opentelemetry.io/blog/2024/otel-collector-survey/deployment-environment.png)

### 使用场景

OTel Collector 主要作为网关使用（64.5%），这体现了它在聚合来自各种来源的遥测数据方面的关键作用。Daemonset（51.6%）和 sidecar（23.7%）也是流行的部署模型，展示了 OTel Collector 在不同运维场景下的灵活性。

![展示 OTel Collector 使用场景的图表](https://opentelemetry.io/blog/2024/otel-collector-survey/usage-scenarios.png)

### 定制化与配置

令人意外的是，有相当数量的人构建了自己的 Collector 发行版（61/186），这表明提供可组合的 Collector 对社区很重要。构建自定义发行版的人中，大多数使用
[OTel Collector Builder（OCB）](https://github.com/open-telemetry/opentelemetry-collector-builder)
（49/61）。在 49 位使用 OCB 的受访者中，大多数都能摸索出用法，只有 2 位表示它太难使用。

![展示 OTel Collector Builder 使用难易程度的图表](https://opentelemetry.io/blog/2024/otel-collector-survey/ocb-usage.png)

### 监控与可观测性

在监控 Collector 方面，绝大多数受访者依赖 Collector 的指标和日志（81.7%），只有少数完全不监控他们的 Collector（16.6%）。深入查看数据后我们发现，在 125 位拥有 5 个以上 Collector 的受访者中，只有 15 位不进行监控；在 100 位拥有 10 个以上 Collector 的受访者中，只有 9 位不进行监控。这似乎表明用户在 Collector 部署达到一定成熟度后，会认真对待 Collector 的监控工作。

![展示用户如何监控 OTel Collector 的图表](https://opentelemetry.io/blog/2024/otel-collector-survey/monitoring.png)

### OTel 组件使用情况

OTel Collector 的灵活性生动体现在各环境中使用的各种 exporter、receiver、processor、connector 和 extension 上。这凸显了 Collector 与大量工具和系统集成的能力。

根据调查结果，使用最多的组件如下：

### Exporter

1. [otlpexporter](https://github.com/open-telemetry/opentelemetry-collector/tree/f306288b57856f7668e541a49d9945c3c707b7a3/exporter/otlpexporter?from_branch=main)
2. [prometheusremotewriteexporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.117.0/exporter/prometheusremotewriteexporter/README.md)
3. [prometheusexporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.117.0/exporter/prometheusexporter/README.md)
4. [lokiexporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.117.0/exporter/lokiexporter/README.md)
5. [debugexporter](https://github.com/open-telemetry/opentelemetry-collector/tree/d25efc7e2f31a3ba5347d0725a22d7bed1b4015d/exporter/debugexporter?from_branch=main)

### Receiver

1. [otlpreceiver](https://github.com/open-telemetry/opentelemetry-collector/tree/f306288b57856f7668e541a49d9945c3c707b7a3/receiver/otlpreceiver?from_branch=main)
2. [prometheusreceiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.117.0/receiver/prometheusreceiver/README.md)
3. [filelogreceiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/72087f655403778da46f4168dca2433fa0775098/receiver/filelogreceiver?from_branch=main)
4. [hostmetricsreceiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.117.0/receiver/hostmetricsreceiver/README.md)
5. [k8sclusterreceiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.117.0/receiver/k8sclusterreceiver/README.md)

### Processor

1. [batchprocessor](https://github.com/open-telemetry/opentelemetry-collector/tree/811b5147d3ae2da9610f85265305dd46c79de179/processor/batchprocessor?from_branch=main)
2. [attributesprocessor](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.117.0/processor/attributesprocessor/README.md)
3. [filterprocessor](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.117.0/processor/filterprocessor/README.md)
4. [memorylimiterprocessor](https://github.com/open-telemetry/opentelemetry-collector/tree/811b5147d3ae2da9610f85265305dd46c79de179/processor/memorylimiterprocessor?from_branch=main)
5. [k8sattributesprocessor](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.117.0/processor/k8sattributesprocessor/README.md)

### Connector

1. [spanmetricsconnector](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.117.0/connector/spanmetricsconnector/README.md)
2. [servicegraphconnector](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.117.0/connector/servicegraphconnector/README.md)
3. [routingconnector](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.117.0/processor/routingprocessor/README.md)
4. [countconnector](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.117.0/connector/countconnector/README.md)
5. [datadogconnector](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.117.0/exporter/datadogexporter/README.md)

### Extension

1. [healthcheckextension](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.117.0/extension/healthcheckextension/README.md)
2. [basicauthextension](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.117.0/extension/basicauthextension/README.md)
3. [pprofextension](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.117.0/extension/pprofextension/README.md)
4. [bearertokenauthextension](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.117.0/extension/bearertokenauthextension/README.md)
5. [oauth2clientauthextension](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.117.0/extension/oauth2clientauthextension/README.md)

<br/>

若想更详细地了解正在使用的具体 exporter、receiver、processor、connector 和 extension，可以查看
[原始结果](https://github.com/open-telemetry/sig-end-user/blob/684fca78b4f13c8ac5009d7a99638f78b336b8d7/end-user-surveys/otel-collector/otel-collector-survey.csv?from_branch=main)。这些数据清晰展现了社区中的流行选择，以及体现 OTel Collector 可定制性的小众配置。

### 改进方向

受访者明确表达了对以下方面的增强期望：稳定性（30.6%）、配置管理与解析（30.1%）、自我可观测性（28%），而对新组件的需求不到 8%。

![展示 OTel Collector 改进方向兴趣的图表](https://opentelemetry.io/blog/2024/otel-collector-survey/areas-of-improvement.png)

[OTel Collector 调查结果](https://github.com/open-telemetry/sig-end-user/blob/684fca78b4f13c8ac5009d7a99638f78b336b8d7/end-user-surveys/otel-collector/otel-collector-survey.csv?from_branch=main)
提供了 Collector 部署和使用现状的快照。显然，虽然 OTel Collector 被广泛采用且高度可定制，但仍有空间让它变得更加用户友好和健壮。

## 保持联系

感谢所有参与调查的人！我们依靠你们的反馈来帮助指导 OpenTelemetry 的未来发展，确保它持续满足你们不断变化的需求。

我们将在以下渠道发布后续调查：
[#otel-sig-end-user Slack 频道](https://cloud-native.slack.com/archives/C01RT3MSWGZ)
——你也可以在这里联系我们！
[终端用户资源页面](https://opentelemetry.io/community/end-user/)

---

## 总结

**关键结论**

- \5 个 Collector：125/186
- \10 个 Collector：100/186
- Kubernetes 是 Collector 部署的主要平台（80.6%），其次是虚拟机（33.3%）和裸金属（10.8%）

**行文脉络**

- 关键结论
- 详细洞察
- 保持联系

*（本段由正文结构与核心要点自动整理。）*
