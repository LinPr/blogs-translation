# 在 GCP 上使用 Collector Builder 与示例配置

> 原文标题：Using the Collector Builder with Sample Configs on GCP
> 原文链接：<https://opentelemetry.io/blog/2022/collector-builder-sample/>
> 发布日期：文中未注明

---

## 核心要点

- 相比公开发行版（默认捆绑大量组件），自定义 Collector 更小、更快、更安全
- Google Cloud 发布了示例 GitHub 仓库，展示如何在 GCP 上构建和部署自定义 Collector
- 减小体积：公开镜像可达 40MB，自定义镜像可减少到数 MB
- 提高安全性：仅包含需要的组件，减少攻击面
- 性能优化：移除不必要的依赖，提高启动和运行效率
- 简化维护：通过 CI/CD 自动化构建，保持 Collector 更新

## 导读

[OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 是一个用于处理与导出遥测数据的通用工具。得益于其模块化设计，它支持从多种来源摄入，并路由到同样多的可观测性后端。这种基于独立 receiver、processor 和 exporter 的设计，使得第三方可以开发新的后端支持，也允许用户配置为其用例定制的遥测 pipeline。（全文分 4 个小节展开。）

---

> 💡 **译注**：OpenTelemetry Collector 的核心是 **pipeline（管道）** 概念：数据从 receiver 接入，经过若干 processor 处理，最终由 exporter 导出。三类组件可任意组合，形成 `receiver → processor(s) → exporter` 的数据处理链。

```
   数据源 (应用/基础设施)                  OpenTelemetry Collector
   ┌──────────┐   OTLP/Prometheus/...   ┌──────────────────────────┐
   │ SDK/Agent│─────────────────────────▶│ receiver (otlp/prom/...) │
   └──────────┘                          │   ↓                      │
                                          │ processor (batch/attr/...)│
                                          │   ↓                      │
                                          │ exporter (otlp/jaeger/...)│──▶ 后端
                                          └──────────────────────────┘
```

[collector-builder 工具](https://github.com/open-telemetry/opentelemetry-collector/tree/d25efc7e2f31a3ba5347d0725a22d7bed1b4015d/cmd/builder?from_branch=main) 将这种可定制性更进一步，提供一种简便方式，编译出只包含特定摄入与导出组件的 Collector 二进制。与公开发布的二进制（默认打包若干组件）相比，自定义 Collector 可精简到只包含你真正关心的组件。这意味着编译出的 Collector 比公共发布版本更小、更快、更安全。

Google Cloud 近期发布了一个[示例 GitHub 仓库](https://github.com/GoogleCloudPlatform/opentelemetry-collector-builder-sample)，用于在 GCP 上构建和部署你自己的自定义 OpenTelemetry Collector。它免除了在 GCP 上运行 collector 的猜测，同时允许你自由扩展以满足用例。

此仓库将帮助你：

- **用 [collector-builder](https://github.com/open-telemetry/opentelemetry-collector/tree/d25efc7e2f31a3ba5347d0725a22d7bed1b4015d/cmd/builder?from_branch=main) 编译为 GCP 设计的自定义 Collector。** 上游 collector-builder 工具支持低开销的 Collector 构建，因此我们提供了为 GCP 服务着想的构建轻量级 collector 的设置文件。这是 Google Cloud 推荐的在 GCP 上运行或与 GCP 服务配合使用时的基础组件集。OpenTelemetry 可能复杂且令人生畏，我们提供了一套经过精选与测试的配置作为起点。
- **将现有的 OpenTelemetry Collector 教程适配到 GCP 用例。** 通过提炼使用 Collector 的海量信息，并将设置抽象为几个简单命令，此仓库将设置自定义 collector 的过程简化为几条简单的 Make 命令。
- **保持 Collector 部署最新。** 通过将自定义 Collector 纳入 CI/CD 流水线，你可自动化构建以确保 Collector 与最新特性和修复保持同步。在此仓库中，我们将展示用 Cloud Build 实现的一种方式。

这些各自代表了 OpenTelemetry Collector "入门" 过程的一部分，通过识别并整合这些步骤，我们希望将体验加速并简化到几次点击。

## 构建适合你需求的 OpenTelemetry Collector

虽然有 OpenTelemetry 社区发布的[公共 Docker 镜像](https://hub.docker.com/r/otel/opentelemetry-collector-contrib/tags)，这些镜像可能达 40MB。这是因为默认打包到镜像中的所有 [receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/944d4a82c408d58f9d8ba1a1d4783094301af0de/receiver?from_branch=main)、[processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/7c7beffbf95ce2d3ea7159cc4c48ecde8a73c82a/processor?from_branch=main) 和 [exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/8d0362c4a63f6b4e6f106f007977b6d75e4bd272/exporter?from_branch=main)。有这么多默认组件，也可能引发安全问题，这也是 [Collector 维护者建议只启用必要组件](https://github.com/open-telemetry/opentelemetry-collector/blob/5ab00fcf51bd74acbc3ac95946e38adb8cfa25e5/docs/security.md)的原因之一。

[collector-builder 工具](https://github.com/open-telemetry/opentelemetry-collector/tree/d25efc7e2f31a3ba5347d0725a22d7bed1b4015d/cmd/builder?from_branch=main)通过一个简单的 YAML 配置文件，加速编译精简版 Collector 镜像。该文件声明在构建中包含哪些组件，collector-builder 只包含这些组件（不包含其他）。这与默认 Collector 构建形成对比——默认构建会在编译二进制中包含多得多的组件（即便它们未在 Collector 的运行时配置中启用）。这一差异就是你能在包含大量多余组件的公共镜像上取得改进的方式：多余依赖增加了体积和安全负担。现在，那些多余组件无法占用空间，因为它们在自定义构建中根本不存在。

为展示其工作方式，我们从此仓库中一个示例配置文件开始，该文件已预填了一些与 GCP 最相关的 OpenTelemetry 组件。但我们鼓励你修改该示例文件以适配你的用例。

例如，以下构建文件只包含 OTLP receiver 和 exporter，以及一个 logging exporter：

```yaml
receivers:
  - import: go.opentelemetry.io/collector/receiver/otlpreceiver
    gomod: go.opentelemetry.io/collector v0.57.2

exporters:
  - import: go.opentelemetry.io/collector/exporter/otlpexporter
    gomod: go.opentelemetry.io/collector v0.57.2
  - import: go.opentelemetry.io/collector/exporter/loggingexporter
    gomod: go.opentelemetry.io/collector v0.57.2
```

编辑仓库中的[此文件](https://github.com/GoogleCloudPlatform/opentelemetry-collector-builder-sample/blob/3bd48267a6d0e4a84da913a0b15434bc59f95426/build/local/builder-config.yaml?from_branch=main)，运行 `make build` 自动生成本地二进制，或运行 `make docker-build` 编译容器镜像。

## 在 GKE 上快速启动

为方便起见，此仓库包含用于在 GKE 集群中部署 Collector 的最小 Kubernetes manifest，以及与默认由 collector-builder 构建的示例组件兼容的[运行时配置](https://github.com/GoogleCloudPlatform/opentelemetry-collector-builder-sample/blob/3bd48267a6d0e4a84da913a0b15434bc59f95426/deploy/gke/simple/otel-config.yaml?from_branch=main)。配合使用时，用于构建并推送镜像到 Artifact Registry 的 Make 命令会自动更新仓库中的 manifest 以使用新创建的镜像，提供端到端的构建与部署参考。

### 在 GKE 中部署 Collector

如前所述，collector 为 logs、metrics 和 tracing 遥测数据提供厂商中立的路由与处理。例如，你可能在 GKE 上已使用某种采集 agent（如用于 metrics 和 logs），而 collector 可为导出 trace 提供路径。这些 trace 可发送到你选择的可观测性后端。它还开启了将其他遥测信号处理并导出到任意后端的灵活性。

用[提供的 Kubernetes manifest](https://github.com/GoogleCloudPlatform/opentelemetry-collector-builder-sample/blob/11493d29e986695710ac265d08f4d6b59f503494/deploy/gke/simple/manifest.yaml?from_branch=main)，你只需一条 `kubectl` 命令即可部署 Collector：

```shell
kubectl apply -f k8s/manifest.yaml -n otel-collector
```

使用前面展示的构建文件生成的 Collector，匹配的 [OpenTelemetry Collector 配置](https://opentelemetry.io/docs/collector/configuration/) 应类似如下：

```yaml
receivers:
  otlp:
    protocols:
      grpc:
      http:
exporters:
  otlp:
service:
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [otlp]
```

GKE 中的 Collector 通过一个由 Collector Pod 挂载的 Kubernetes ConfigMap 消费此配置文件。该 ConfigMap 用一条基础 `kubectl` 命令创建：

```shell
kubectl create configmap otel-config --from-file=./otel-config.yaml -n otel-collector
```

### 修改 Collector 配置

OpenTelemetry 配置文件格式允许热替换 Collector 配置，以最小中断重新路由遥测数据。例如，临时启用 `logging` exporter 可能很有用，它提供对 Collector 的调试洞察。这通过编辑上面的本地配置文件添加两行实现：

```yaml
receivers:
  otlp:
    protocols:
      grpc:
      http:
exporters:
  otlp:
  logging:
service:
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [otlp, logging]
```

随后用 `kubectl apply` 重新应用运行时配置：

```shell
kubectl create configmap otel-config --from-file=./otel-config.yaml --dry-run=client -n otel-collector -o yaml | kubectl apply -f -
```

重启 Collector pod 后（例如用 `kubectl delete` 或应用新 manifest，如下所示），新配置变更将生效。此工作流可用于启用或禁用任何 OpenTelemetry exporter，可用的 exporter 支持[众多流行可观测性后端](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/8d0362c4a63f6b4e6f106f007977b6d75e4bd272/exporter?from_branch=main)。

### 添加 receiver 和 processor

你可以添加更多组件，并按上述相同流程构建和部署新的 Collector 镜像。例如，你可以通过编辑前面的 builder 配置，启用 [Zipkin exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/exporter/zipkinexporter?from_branch=main)（用于向 [Zipkin](https://zipkin.io/) 后端服务发送 trace）和 [batch processor](https://github.com/open-telemetry/opentelemetry-collector/tree/811b5147d3ae2da9610f85265305dd46c79de179/processor/batchprocessor?from_branch=main)：

```yaml
receivers:
  - import: go.opentelemetry.io/collector/receiver/otlpreceiver
    gomod: go.opentelemetry.io/collector v0.57.2

processors:
  - import: go.opentelemetry.io/collector/processor/batchprocessor
    gomod: go.opentelemetry.io/collector v0.57.2

exporters:
  - import: go.opentelemetry.io/collector/exporter/otlpexporter
    gomod: go.opentelemetry.io/collector v0.57.2
  - import: go.opentelemetry.io/collector/exporter/loggingexporter
    gomod: go.opentelemetry.io/collector v0.57.2
  - import: github.com/open-telemetry/opentelemetry-collector-contrib/exporter/zipkinexporter
    gomod:
      github.com/open-telemetry/opentelemetry-collector-contrib/exporter/zipkinexporter
      v0.57.2
```

运行 `make docker-build` 编译新版本的 Collector 镜像。如果你已设置 Artifact Registry 用于托管 Collector 镜像，也可在设置环境变量后运行 `make docker-push` 使镜像在你的 GKE 集群可用（设置步骤记录在 [README](https://github.com/GoogleCloudPlatform/opentelemetry-collector-builder-sample/tree/3bd48267a6d0e4a84da913a0b15434bc59f95426/build/cloudbuild?from_branch=main#building-with-cloud-build) 中）。

启用新 receiver 和 processor 也遵循上述相同步骤，首先编辑本地 Collector 配置：

```yaml
receivers:
  otlp:
    protocols:
      grpc:
      http:
processors:
  batch:
    send_batch_max_size: 200
    send_batch_size: 200
exporters:
  otlp:
  logging:
  zipkin:
    endpoint: http://my-zipkin-service:9411/api/v2/spans
service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [batch]
      exporters: [otlp, logging, zipkin]
```

通过运行前面相同的 `kubectl apply` 命令更新集群中的配置：

```shell
kubectl create configmap otel-config --from-file=./otel-config.yaml --dry-run=client -n otel-collector -o yaml | kubectl apply -f -
```

现在，当 Collector pod 用新镜像重启时，它将开始使用新的 exporter 和 processor。当你运行 `make docker-build` 时，该命令会自动更新仓库中提供的 Kubernetes 部署 manifest，使其指向你的新 Collector 镜像。因此，用新镜像更新一个正在运行的 Collector 只需再次运行 `kubectl apply`：

```shell
kubectl apply -f manifest.yaml -n otel-collector
```

这将触发 Collector 部署的新一轮 rollout，拾取配置变更和新镜像中编译的新组件。

> 💡 **译注**：**batch processor** 是 Collector 中常用的 processor，它把即将导出的数据按时间或数量批量聚合后再发出，减少网络请求次数、提高吞吐。`send_batch_size`/`send_batch_max_size` 分别控制触发发送的批大小下限与上限。

## 自动化构建以获得安全、最新的镜像

构建自己的 Collector 让你能掌控 Collector 镜像的更新与 rollout。在此仓库中，我们有一些示例，展示如何在 GCP 上掌控你的 Collector 构建。

使用 [Cloud Build](https://cloud.google.com/build) 配置支持 Collector 的无服务器自动化构建。借此你可在最短时间内享受 Collector 组件的新发布、新特性和 bug 修复。配合 [Artifact Registry](https://cloud.google.com/artifact-registry)，这些构建可作为 Docker 镜像推送到你的 GCP 项目。这提供了镜像的可移植性与可访问性，并能在 Artifact Registry 中启用容器漏洞扫描，以确保 Collector 部署的供应链安全。

无服务器构建和漏洞扫描是可靠 CI/CD 流水线的宝贵组成部分。在此，我们希望通过此仓库附带的示例配置，抽象掉这些过程的一些复杂度。虽然我们提供了一些在 GCP 上设置这些的示例步骤，但类似方法也可在许多其他厂商处实现。

## 结语

OpenTelemetry Collector 使摄入与导出遥测数据变得简单。这得益于 OpenTelemetry 厂商中立的数据模型，也得益于积极支持为不同后端开发自定义组件的贡献者社区。这些组件为 OpenTelemetry 支持各种用例提供了灵活性。

我们希望这个示例以及我们在此讨论的一些示例用例，能帮助消除一些人在入门 OpenTelemetry 时遇到的摩擦。如想提供反馈，欢迎在[GitHub 上提 issue](https://github.com/GoogleCloudPlatform/opentelemetry-collector-builder-sample/issues) 报告功能请求或问题。

---

## 总结

**关键结论**

- 相比公开发行版（默认捆绑大量组件），自定义 Collector 更小、更快、更安全
- Google Cloud 发布了示例 GitHub 仓库，展示如何在 GCP 上构建和部署自定义 Collector
- 减小体积：公开镜像可达 40MB，自定义镜像可减少到数 MB

**行文脉络**

- 构建适合你需求的 OpenTelemetry Collector
- 在 GKE 上快速启动
- 自动化构建以获得安全、最新的镜像
- 结语

*（本段由正文结构与核心要点自动整理。）*
