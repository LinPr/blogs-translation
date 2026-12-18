# 加固 Collector 第一集：新的默认绑定地址

> 原文标题：Hardening the Collector Episode 1: A new default bind address
> 原文链接：<https://opentelemetry.io/blog/2024/hardening-the-collector-one/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry Collector 经过 CNCF 资助、OSTIF 协调、7ASecurity 执行的安全审计后，正在采纳审计建议进行安全加固
- v0.104.0 (2024-06)：feature gate 默认启用（安全审计和 CVE-2024-36129 促成）
- v0.63.0 (2022-09)：添加警告，改进文档

## 导读

OpenTelemetry Collector 近期接受了一次由 [CNCF](https://www.cncf.io/) 赞助、[OSTIF](https://ostif.org/) 协调、[7ASecurity](https://7asecurity.com/) 执行的安全审计。作为审计过程的一部分，我们发布了一份与 [DoS 漏洞](https://opentelemetry.io/blog/2024/cve-2024-36129/)相关的安全公告，该漏洞已在 [v0.102.1 中完全修复](https://github.com/open-telemetry/opentelemetry-collector/releases/tag/v0.102.1)。（全文分 4 个小节展开。）

---

安全审计也促使我们思考如何加固官方 Collector 构建并采用更安全的默认配置。我们正在采纳审计中推荐的[若干](https://github.com/open-telemetry/opentelemetry-collector-releases/issues/586)[最佳](https://github.com/open-telemetry/opentelemetry-collector/issues/10469)[实践](https://github.com/open-telemetry/opentelemetry-collector/issues/10470)来实现这一目标，并将发布一系列博客文章以让社区了解进展。虽然审计报告尚未完全公开，但我们已可以说对审计结果非常满意——审计证实 Collector 非常安全，突显了我们已具备的安全编码实践和流程。

我们正在推进的变更之一是更改 Collector server（如接收传入连接的 receiver 或 extension 暴露的那些）的默认绑定地址。在 v0.103.0 之前，默认行为是使用[未指定地址 `0.0.0.0`](https://en.wikipedia.org/wiki/0.0.0.0) 监听所有网络接口。虽然这对测试用例和开发环境来说是一个方便的默认值，但[在生产环境中并不推荐](https://cwe.mitre.org/data/definitions/1327.html)，因为它会将 Collector server 暴露在不必要的风险下。从 v0.104.0 起，所有 Collector server 的默认绑定地址变为 `localhost`。

> 💡 **译注**：Collector pipeline 中的 Receiver 负责接收外部传入的遥测数据，Extension 则提供辅助能力（如健康检查、代理等）。这些组件如果监听 `0.0.0.0`，意味着在所有网络接口上均可被访问，生产环境中存在被未授权访问或 DoS 攻击的风险；改为 `localhost` 后仅本机可访问，需要外部访问时再显式配置。

走到这一步经历了漫长的过程。我们最早在 [v0.63.0（2022 年 9 月）](https://github.com/open-telemetry/opentelemetry-collector/issues/6151)因 [CVE-2022-27664](https://github.com/advisories/GHSA-69cg-p879-7622) 开始讨论，当时添加了警告并改进了文档。在 [v0.94.0（2023 年 9 月）](https://github.com/open-telemetry/opentelemetry-collector/issues/8510)，我们决定添加一个 feature gate `component.UseLocalHostAsDefaultHost` 让用户可以试用新行为。最终，受安全审计和 [CVE-2024-36129](https://opentelemetry.io/blog/2024/cve-2024-36129/) 推动，该 feature gate 在 [v0.104.0（2024 年 6 月）](https://github.com/open-telemetry/opentelemetry-collector/pull/10352)中默认启用。

## 我们改了什么？

从 v0.104.0 起，Collector 暴露的所有 server 的默认绑定地址为 `localhost` 而非 `0.0.0.0`。例如，OTLP receiver 的 OTLP/gRPC 和 OTLP/HTTP 默认端点现在分别为 `localhost:4317` 和 `localhost:4318`。受此变更影响的完整组件列表：

- [`otlp` receiver](https://github.com/open-telemetry/opentelemetry-collector/tree/f306288b57856f7668e541a49d9945c3c707b7a3/receiver/otlpreceiver?from_branch=main#otlp-receiver)
- [`awsfirehose` receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/receiver/awsfirehosereceiver?from_branch=main#aws-kinesis-data-firehose-receiver)
- [`awsxray` receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/f8bb0009b577560cf5453f12755fc3ca03bbf0b3/receiver/awsxrayreceiver?from_branch=main#aws-x-ray-receiver)
- [`influxdb` receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/receiver/influxdbreceiver?from_branch=main#influxdb-receiver)
- [`jaeger` receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/receiver/jaegerreceiver?from_branch=main#jaeger-receiver)
- [`loki` receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/eecc5bb1d3a518a8b1000a0d43dc72926b1b7179/receiver/lokireceiver?from_branch=main#loki-receiver)
- [`opencensus` receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/e228ef6c18aa2f05b2173f20be0578f714d0128b/receiver/opencensusreceiver#opencensus-receiver)
- [`sapm` receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/6a2bd15cc941859767c7043a0597b8b0f6dd9f64/receiver/sapmreceiver#sapm-receiver)
- [`signalfx` receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/receiver/signalfxreceiver?from_branch=main#signalfx-receiver)
- [`skywalking` receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/receiver/skywalkingreceiver?from_branch=main#skywalking-receiver)
- [`splunk_hec` receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/receiver/splunkhecreceiver?from_branch=main#splunk-hec-receiver)
- [`zipkin` receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/receiver/zipkinreceiver?from_branch=main#zipkin-receiver)
- [`zookeeper` receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/receiver/zookeeperreceiver?from_branch=main#zookeeper-receiver)
- [`awsproxy` extension](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/extension/awsproxy?from_branch=main#aws-proxy)
- [`health_check` extension](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/extension/healthcheckextension?from_branch=main#health-check)
- [`jaegerremotesampling` extension](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/extension/jaegerremotesampling?from_branch=main#jaegers-remote-sampling-extension)
- [`remotetap` processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/processor/remotetapprocessor?from_branch=main#remote-tap-processor)

如有疑问，请查阅各组件文档以查看新的默认值。

从 [OpenTelemetry Collector Helm Chart][helm-chart] v0.47.1 和 OpenTelemetry Collector 官方 Docker 镜像 v0.87.0 起，我们更新了所有组件的默认配置，显式地将端点设为一个明确值。

## 这对我意味着什么？

如果你依赖默认配置，你可能需要开始在 Collector 组件上显式设置端点。例如，如果你使用如下 OTLP receiver 配置：

```yaml
receivers:
  otlp:
    protocols:
      grpc:
```

你现在可能需要显式设置 `otlp::protocols::grpc::endpoint` [配置项](https://github.com/open-telemetry/opentelemetry-collector/blob/v0.103.0/receiver/otlpreceiver/config.md)：

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: ${env:HOST_IP}:4317
```

其中 `HOST_IP` 环境变量设为你想使用的绑定地址（例如 Kubernetes 中的 `status.podIP`）。

由于 Collector Helm Chart 和 Collector Docker 镜像中的变更，如果你使用二者之一的默认配置则不受影响。

## 如何为此变更做准备？

自 v0.63.0 起，当你的端点使用 `0.0.0.0` 地址时，Collector 会记录一条相关警告。升级前，你可以检查此警告并加以处理。从 v0.94.0 到 v0.103.0，你还可以通过[启用](https://github.com/open-telemetry/opentelemetry-collector/tree/v0.103.0/featuregate#controlling-gates) `component.UseLocalHostAsDefaultHost` feature gate 来预览此变更的影响。

处理此变更应当比较直接，但由于受影响的组件数量众多，从 v0.104.0 起你可以通过禁用 `component.UseLocalHostAsDefaultHost` feature gate 来临时退出此变更，以便按自己的节奏处理。该 feature gate 将在未来的 Collector 版本中被标记为 stable，因此建议尽快处理。

## 下一步？

在我们推进采纳安全审计所推荐的最佳实践的过程中，将发布更多博客文章以让社区了解进展。这将包括加固 macOS 上的 Collector 二进制文件以及进一步优化 Collector server 的默认行为。敬请关注！

[helm-chart]: https://github.com/open-telemetry/opentelemetry-helm-charts?tab=readme-ov-file#opentelemetry-collector

---

## 总结

**关键结论**

- OpenTelemetry Collector 经过 CNCF 资助、OSTIF 协调、7ASecurity 执行的安全审计后，正在采纳审计建议进行安全加固
- v0.104.0 (2024-06)：feature gate 默认启用（安全审计和 CVE-2024-36129 促成）
- v0.63.0 (2022-09)：添加警告，改进文档

**行文脉络**

- 我们改了什么？
- 这对我意味着什么？
- 如何为此变更做准备？
- 下一步？

*（本段由正文结构与核心要点自动整理。）*
