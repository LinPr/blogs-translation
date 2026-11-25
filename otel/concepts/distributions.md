# 发行版（Distributions）

> 原文: https://opentelemetry.io/docs/concepts/distributions/

发行版（Distribution）是对上游 OpenTelemetry 组件的定制化封装，与 Fork 不同。发行版可以针对 Collector 二进制文件或特定语言的插桩库进行创建。

---

## 什么是发行版？

发行版是 OpenTelemetry 组件的定制化版本。它是在上游 OpenTelemetry 仓库基础上进行一些定制化处理后的封装。**发行版不应与 Fork 混淆。**

Fork 意味着对原始代码进行了独立分叉，并可能偏离上游项目的发展方向；而发行版则是在保持与上游兼容的前提下，对原始组件进行包装和扩展。

---

## 可以进行哪些定制？

发行版允许进行以下类型的定制：

- **特定后端或厂商的易用性脚本**：为特定的可观测性后端或厂商提供简化配置和使用的脚本工具
- **修改默认设置**：调整默认配置参数，使其更适合特定的使用场景
- **厂商或用户专属打包**：将组件以特定格式打包，满足厂商或最终用户的分发需求
- **扩展的测试、性能或安全覆盖**：在上游测试基础上增加额外的测试套件、性能基准或安全扫描
- **增加或削减功能**：根据需要添加上游尚未包含的组件，或移除不需要的组件以降低复杂性

---

## 三种发行版类型

### Pure（纯净型）

与上游版本功能完全相同，100% 兼容。定制工作主要集中在打包方式和易用性方面，不添加或删除任何功能性组件。

**适用场景：** 希望提供更便捷的安装包、预配置的默认值，或针对特定平台的分发格式，同时保持与官方上游版本的完整兼容性。

### Plus（增强型）

在上游版本基础上**添加功能**，例如包含尚未合并到上游的额外插桩库或厂商专属的 Exporter 组件。

**适用场景：** 厂商希望分发包含自己专属 Exporter 的 Collector，或用户需要使用尚未进入上游 Registry 的社区组件。

### Minus（精简型）

从上游版本中**移除功能**，例如删除某些插桩库、Receiver、Processor 或 Exporter，通常是出于安全性或可支持性的考量。

**适用场景：** 企业环境中需要严格控制依赖范围，减少攻击面，或为特定部署场景（如嵌入式或资源受限环境）提供最小化版本。

---

## 谁可以创建发行版？

**任何人都可以创建发行版。** 生态系统中已有多个厂商提供了自己的发行版。最终用户也可以创建发行版，以便集成尚未进入上游项目的 Registry 组件。

---

## 在构建之前，考虑贡献回上游

在决定构建自定义发行版之前，请先思考：**你的改动是否能惠及更广泛的社区，并属于参考实现的一部分？**

如果你的改动包括：

- 实用脚本
- 默认配置调整
- 打包改进
- 额外的测试用例
- 新增功能组件

那么这些改动可能更适合直接贡献到上游 OpenTelemetry 项目，让整个社区受益，而不是仅在你的发行版中维护。

---

## 如何构建发行版

### Collector 发行版

构建自定义 Collector 发行版的推荐起点：

1. **OCB（OpenTelemetry Collector Builder）工具**：官方提供的构建工具，支持通过 `manifest.yaml` 配置文件定义要包含的 Receiver、Processor、Exporter、Connector 和 Authenticator 扩展，然后自动生成定制化的 Collector 二进制文件。

2. **Medium 博客文章**：官方推荐阅读 "Building your own OpenTelemetry Collector distribution" 一文，作为入门参考。

**manifest.yaml 示例结构：**

```yaml
dist:
  name: otelcol-custom
  description: Custom OpenTelemetry Collector distribution
  output_path: ./dist

extensions:
  - gomod: go.opentelemetry.io/collector/extension/ballastextension v0.x.x

receivers:
  - gomod: go.opentelemetry.io/collector/receiver/otlpreceiver v0.x.x

processors:
  - gomod: go.opentelemetry.io/collector/processor/batchprocessor v0.x.x

exporters:
  - gomod: go.opentelemetry.io/collector/exporter/loggingexporter v0.x.x
```

### 语言插桩库发行版

不同语言有各自的扩展机制：

- **Java**：提供 **Agent Extensions** 机制，允许在不修改核心 Java Agent 的情况下添加自定义插桩、扩展或配置
- **其他语言**：各语言 SDK 有其独立的扩展路径，请参考对应语言的文档

---

## 官方预构建发行版

OpenTelemetry 项目目前提供以下官方预构建的 Collector 发行版：

| 发行版名称 | 组件类型 | 说明 | 参考链接 |
|-----------|---------|------|---------|
| OpenTelemetry Collector Contrib Distro (`otelcol-contrib`) | Collector | 包含大量社区贡献组件的综合发行版 | [GitHub](https://github.com/open-telemetry/opentelemetry-collector-releases/blob/main/distributions/otelcol-contrib/README.md) |
| OpenTelemetry Collector Core Distro (`otelcol`) | Collector | 仅包含核心稳定组件的精简发行版 | [GitHub](https://github.com/open-telemetry/opentelemetry-collector-releases/blob/main/distributions/otelcol/README.md) |
| OpenTelemetry Collector eBPF Profiling Distribution (`otelcol-ebpf-profiler`) | Collector | 专为 eBPF 性能剖析设计的发行版 | [GitHub](https://github.com/open-telemetry/opentelemetry-collector-releases/tree/main/distributions/otelcol-ebpf-profiler/README.md) |
| OpenTelemetry Collector Kubernetes Distro (`otelcol-k8s`) | Collector | 针对 Kubernetes 环境优化的发行版 | [GitHub](https://github.com/open-telemetry/opentelemetry-collector-releases/blob/main/distributions/otelcol-k8s/README.md) |
| OpenTelemetry Collector OTLP Distro (`otelcol-otlp`) | Collector | 仅包含 OTLP 相关组件的最小化发行版 | [GitHub](https://github.com/open-telemetry/opentelemetry-collector-releases/blob/main/distributions/otelcol-otlp/README.md) |

每个发行版包含的具体组件可在其对应的 `manifest.yaml` 文件中查看。

---

## 第三方发行版

除官方发行版外，社区中还有 14 个以上的第三方发行版，包括来自以下厂商的版本：

| 厂商 | 发行版名称 |
|-----|----------|
| AWS | ADOT（AWS Distro for OpenTelemetry） |
| Datadog | DDOT |
| Dynatrace | Dynatrace Distribution |
| Elastic | Elastic Distribution |
| Grafana | Alloy |
| New Relic | NRDOT |
| Splunk | Splunk OpenTelemetry Collector |

> **注意：** OpenTelemetry 项目**不对这些第三方发行版进行验证或背书**。这些发行版仅作为社区便利性参考而列出。

如需将自己的发行版添加到列表，可向 `opentelemetry.io` 仓库提交 Pull Request，包含发行版链接、文档地址和联系信息。

---

## 重要注意事项

### 支持责任

> "对发行版的任何支持均来自发行版作者，而非 OpenTelemetry 的维护者。"

使用第三方发行版时，请确认其支持渠道和维护状态，了解在遇到问题时应向谁寻求帮助。

### 认证状态

**OpenTelemetry 项目目前不对发行版进行认证。** 这意味着即使某个发行版声称与 OpenTelemetry 兼容，也没有官方机制来验证这一声明的准确性。

### 供应商锁定风险

在评估第三方发行版时，需**警惕潜在的供应商锁定风险**。一些发行版可能引入专有组件或配置格式，使得后续迁移到其他方案变得困难。评估时建议考量：

- 发行版是否使用了标准的 OTLP 协议
- 是否引入了专有的配置格式或 API
- 是否可以方便地切换到其他发行版或原始上游版本

### 品牌使用规范

在创建和宣传发行版时，如需使用 OpenTelemetry 的名称或徽标，必须遵守 **OpenTelemetry 营销指南（Marketing Guidelines）**。请在使用前仔细阅读相关规定，避免违规使用。

---

## 总结

| 方面 | 说明 |
|-----|------|
| 定义 | 对上游 OpenTelemetry 组件的定制化封装，非 Fork |
| 类型 | Pure（纯净）、Plus（增强）、Minus（精简） |
| 创建者 | 任何人，包括厂商和最终用户 |
| 构建工具 | OCB（Collector Builder）或语言专属扩展机制 |
| 官方认证 | 项目不提供认证 |
| 支持来源 | 发行版作者，非 OpenTelemetry 维护者 |
| 主要风险 | 供应商锁定，需谨慎评估 |
