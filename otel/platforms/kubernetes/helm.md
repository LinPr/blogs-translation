# OTel Helm Charts

> 原文: https://opentelemetry.io/docs/platforms/kubernetes/helm/

Helm 是一个用于管理 Kubernetes 应用程序的 CLI 解决方案。OpenTelemetry 提供了一套 Helm Charts，托管在 GitHub 仓库 `open-telemetry/opentelemetry-helm-charts` 中，支持在 Kubernetes 上管理以下三个组件的安装：

- OpenTelemetry Collector（采集器）
- OpenTelemetry Operator（操作器）
- OpenTelemetry Demo（演示应用）

## 快速开始

首先，将 OpenTelemetry Helm 仓库添加到本地 Helm 中：

```sh
helm repo add open-telemetry https://open-telemetry.github.io/opentelemetry-helm-charts
```

添加完成后，可以分别安装 Collector、Operator 或 Demo chart。

---

## Collector Chart

### 概述

OpenTelemetry Collector Helm Chart 支持将采集器以以下三种模式之一部署到 Kubernetes：

- **Deployment**（部署）
- **DaemonSet**（守护进程集）
- **StatefulSet**（有状态集）

`mode` 字段是必填项。

### 安装

```sh
helm repo add open-telemetry https://open-telemetry.github.io/opentelemetry-helm-charts
helm install my-opentelemetry-collector open-telemetry/opentelemetry-collector \
  --set image.repository="otel/opentelemetry-collector-k8s" \
  --set mode=daemonset
```

### 默认配置与 Pipeline

Chart 的默认配置会自动构建如下 pipeline：

- **接收器（Receivers）**：otlp、jaeger、zipkin、prometheus
- **导出器（Exporters）**：debug（输出到标准输出）
- **Pipeline 类型**：traces、metrics、logs

如需修改 pipeline，必须在 `values.yaml` 中显式列出所有组件（包括希望保留的默认组件）。若要移除某个配置项，将其在 `values.yaml` 中设为 null 即可。

### 预设（Presets）

预设（Presets）用于简化常见的 Kubernetes 场景配置，所有预设默认**禁用**，且均需要使用 **Contrib 版本**的采集器镜像（`otel/opentelemetry-collector-contrib`）。

| 预设名称 | 推荐部署模式 | 添加的核心组件 |
|---|---|---|
| `logsCollection` | daemonset | filelogreceiver，读取 `/var/log/pods/*/*/*.log` |
| `kubernetesAttributes` | 任意模式 | k8sattributesprocessor + 对应 RBAC 权限 |
| `kubeletMetrics` | daemonset | kubeletstatsreceiver + 对应 RBAC 权限 |
| `clusterMetrics` | deployment（1 副本） | k8sclusterreceiver + 对应 RBAC 权限 |
| `kubernetesEvents` | deployment（1 副本） | k8sobjectsreceiver + 对应 RBAC 权限 |
| `hostMetrics` | daemonset | hostmetricsreceiver（CPU、内存、磁盘、网络等） |

### 日志采集的注意事项（日志循环问题）

启用 `logsCollection` 预设时，默认的 `debug` 导出器会将日志写入标准输出（stdout），而 filelogreceiver 会读取 `/var/log/pods` 下的所有日志，包括采集器自身的标准输出日志，从而形成**日志循环（log loop）**。

Chart 默认通过排除采集器自身的日志来避免此问题。若启用了 `includeCollectorLogs`，则必须将 `debug` 导出器替换为**不将日志发送到采集器标准输出**的导出器（例如 `otlphttp`）。

### 预设的适用范围

预设适合作为起点使用。对于高级配置需求，建议直接手动配置各组件，而不是在预设基础上扩展。

---

## Operator Chart

### 概述

OpenTelemetry Operator Helm Chart 安装一个 Kubernetes Operator，用于管理：

- OTel Collector 实例（通过 CRD）
- 工作负载的**自动插桩（Auto-Instrumentation）**

### 安装

以下示例使用自动生成的自签名证书（无需 cert-manager）进行快速安装：

```shell
helm repo add open-telemetry https://open-telemetry.github.io/opentelemetry-helm-charts
helm install my-opentelemetry-operator open-telemetry/opentelemetry-operator \
  --set "manager.collectorImage.repository=otel/opentelemetry-collector-k8s" \
  --set admissionWebhooks.certManager.enabled=false \
  --set admissionWebhooks.autoGenerateCert.enabled=true
```

### Admission Webhook 的 TLS 证书配置

Kubernetes API Server 需要通过受信任的 TLS 证书与 Webhook 通信。Operator Chart 支持多种证书配置方式：

| 配置方式 | 关键参数 | 说明 |
|---|---|---|
| cert-manager（默认） | `admissionWebhooks.certManager.enabled=true` | 需要集群中已安装 cert-manager，自动签发自签名证书 |
| 自定义 Issuer/ClusterIssuer | `admissionWebhooks.certManager.issuerRef`（指定 `kind` 和 `name`） | 仍需 cert-manager |
| 自动生成自签名证书 | `certManager.enabled=false`，`autoGenerateCert.enabled=true` | Helm 自动创建自签名证书和对应 Secret |
| 自带证书（BYO） | 禁用 certManager 和 autoGenerateCert，提供 `cert_file`、`key_file`、`ca_file` | 使用用户自定义证书文件 |
| 旁路加载（Side-load） | 禁用 `admissionWebhooks.create`，设置 `admissionWebhooks.secretName` | 外部管理 webhook 和证书 |
| 完全禁用 Webhook | 禁用 `admissionWebhooks.create`，在 manager env 中设置 `ENABLE_WEBHOOKS=false` | 不部署任何 webhook |

> 注意：Chart 默认的 `values.yaml` 假设集群中已存在 cert-manager。如需查看完整配置选项，请参阅 GitHub 上的 [values.yaml](https://github.com/open-telemetry/opentelemetry-helm-charts/blob/main/charts/opentelemetry-operator/values.yaml)。

---

## Demo Chart

### 概述

OpenTelemetry Demo Helm Chart 用于在 Kubernetes 上部署一个基于微服务的分布式系统示例，以在接近真实的环境中演示 OpenTelemetry 的功能。

默认的 `values.yaml` 即可开箱使用，内存限制针对约 **4 GB** 的总集群内存使用量进行了调优。

### 安装

```sh
helm repo add open-telemetry https://open-telemetry.github.io/opentelemetry-helm-charts
helm install my-otel-demo open-telemetry/opentelemetry-demo
```

### 访问 Demo 服务

安装完成后，通过 `kubectl port-forward` 暴露前端代理：

```sh
kubectl port-forward svc/my-otel-demo-frontendproxy 8080:8080
```

通过单一代理入口，可访问以下所有服务（均在 `localhost:8080` 的不同路径下）：

| 服务 | 访问路径 |
|---|---|
| 网上商店（Web Store） | `localhost:8080` |
| Grafana | `localhost:8080/grafana` |
| Feature Flags UI | `localhost:8080/feature` |
| 负载生成器 UI（Load Generator UI） | `localhost:8080/loadgen` |
| Jaeger UI | `localhost:8080/jaeger/ui` |

### 浏览器端 Span（Browser-side Spans）

若需采集浏览器端的 Span，需要为 OTLP/HTTP 接收器单独做端口转发：

```sh
kubectl port-forward svc/my-otel-demo-otelcol 4318:4318
```

> 完整的配置选项请参阅 GitHub 上 chart 的 `values.yaml` 和 README 文件。

---

## 参考链接

- GitHub 仓库：[open-telemetry/opentelemetry-helm-charts](https://github.com/open-telemetry/opentelemetry-helm-charts)
- Collector Chart 文档：https://opentelemetry.io/docs/platforms/kubernetes/helm/collector/
- Operator Chart 文档：https://opentelemetry.io/docs/platforms/kubernetes/helm/operator/
- Demo Chart 文档：https://opentelemetry.io/docs/platforms/kubernetes/helm/demo/
- Operator values.yaml：https://github.com/open-telemetry/opentelemetry-helm-charts/blob/main/charts/opentelemetry-operator/values.yaml
