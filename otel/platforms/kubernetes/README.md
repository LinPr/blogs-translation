# Kubernetes 上的 OTel

> 原文: https://opentelemetry.io/docs/platforms/kubernetes/

Kubernetes 是一个用于自动化部署、扩展和管理容器化应用程序的开源系统。其在业界的广泛采用推动了对可观测性工具的强烈需求。

OpenTelemetry 针对 Kubernetes 提供了多种专属资源，涵盖入门指南、Collector 集成、Helm Charts 以及 Kubernetes Operator。

---

## 目录

1. [快速入门：使用 OpenTelemetry 监控 Kubernetes](#快速入门)
2. [Collector 与 Kubernetes](#collector-与-kubernetes)
   - [Kubernetes 关键组件](#kubernetes-关键组件)
3. [Helm Charts](#helm-charts)
   - [OpenTelemetry Collector Helm Chart](#opentelemetry-collector-helm-chart)
   - [OpenTelemetry Operator Helm Chart](#opentelemetry-operator-helm-chart)
4. [Kubernetes Operator](#kubernetes-operator)
   - [自动注入 Instrumentation](#自动注入-instrumentation)
   - [Target Allocator](#target-allocator)

---

## 快速入门：使用 OpenTelemetry 监控 Kubernetes

本指南介绍如何通过 OpenTelemetry Collector（使用 Helm 部署）建立集群监控，收集节点、Pod 和容器级别的指标、日志和事件。

### 需要两类 Collector 部署

**DaemonSet Collector（每节点运行）**

在每个节点上运行，采集节点级遥测数据：

| 组件 | 功能 |
|------|------|
| OTLP Receiver | 从应用程序接收 traces、metrics 和 logs |
| Kubernetes Attributes Processor | 以 Pod/节点元数据丰富遥测数据，实现跨信号关联 |
| Kubeletstats Receiver | 从 kubelet API 拉取节点、Pod 和容器指标 |
| Filelog Receiver | 尾随读取 `/var/log/pods/*/*/*.log` 中的日志 |

**Deployment Collector（单副本运行）**

单副本部署以避免数据重复，处理集群范围的遥测数据：

| 组件 | 功能 |
|------|------|
| Kubernetes Cluster Receiver | 集群级指标（Pod 阶段、Deployment 状态、节点状况） |
| Kubernetes Objects Receiver | 将 Kubernetes 对象（最常见为事件）捕获为日志 |

### 安装步骤

**1. 创建集群并添加 Helm 仓库**

```sh
kind create cluster
helm repo add open-telemetry https://open-telemetry.github.io/opentelemetry-helm-charts
```

**2. 部署 DaemonSet Collector**

创建 `daemonset-values.yaml`，关键配置如下：

```yaml
mode: daemonset
presets:
  kubernetesAttributes:
    enabled: true
  kubeletMetrics:
    enabled: true
  logsCollection:
    enabled: true
```

然后部署：

```sh
helm install otel-collector open-telemetry/opentelemetry-collector --values daemonset-values.yaml
```

**3. 部署 Deployment Collector**

创建 `deployment-values.yaml`，关键配置如下：

```yaml
mode: deployment
replicaCount: 1
presets:
  clusterMetrics:
    enabled: true
  kubernetesEvents:
    enabled: true
```

然后部署：

```sh
helm install otel-collector-cluster open-telemetry/opentelemetry-collector --values deployment-values.yaml
```

### 重要注意事项

Helm Chart 默认仅附带 `debug` exporter（输出到 stdout）。要将数据转发到后端，必须在 `config.exporters` 下手动配置 OTLP exporter，并将其接入 traces、metrics 和 logs 的 service pipeline。

---

## Collector 与 Kubernetes

OpenTelemetry Collector 是以厂商中立方式接收、处理和导出遥测数据的组件。本节专注于 Kubernetes 监控场景，通用配置和故障排查请参考主 Collector 文档。

### Kubernetes 关键组件

#### Kubernetes Attributes Processor

在 Kubernetes 中运行 Collector 时最重要的组件之一。它自动发现 Pod，提取元数据，并将其作为资源属性附加到 spans、metrics 和 logs 上。

**工作原理：** 通过 Kubernetes API 运行，需要 Pods、Namespaces 和 ReplicaSets 的 RBAC 权限。

**默认添加的属性：**

- `k8s.namespace.name`
- `k8s.pod.uid`
- `k8s.node.name`

还可以从 Pod 的 Labels 和 Annotations 中提取自定义属性。

> 注意：该处理器不可作为 sidecar 使用。

---

#### Kubeletstats Receiver

连接到每个节点的 kubelet API，拉取节点、Pod 和容器指标。

**推荐部署方式：** DaemonSet

**主要特性：**
- 可配置采集间隔
- 可配置指标分组（node、pod、container、volume）
- 需要 `nodes/stats` 的 RBAC 访问权限

---

#### Filelog Receiver

通过尾随读取日志文件实现 Kubernetes 日志采集，是标准的 Kubernetes 日志采集方法（尽管它本身并非 Kubernetes 专属组件）。

**主要特性：**
- 使用链式 operator pipeline 进行日志解析
- 需要将 `hostPath` 卷（`/var/log/pods`、`/var/lib/docker/containers`）挂载到 Collector 容器中
- 推荐以 DaemonSet 方式运行

---

#### Kubernetes Cluster Receiver

通过 Kubernetes API Server 采集集群范围的指标和实体事件，包括 Pod 阶段、节点状况、资源配额等。

**重要限制：** 为避免数据重复，集群中只应运行一个实例。

**RBAC 要求：** 需要广泛的权限（Deployments、DaemonSets、Jobs、HPA 等）。

---

#### Kubernetes Objects Receiver

通过轮询或 Watch Kubernetes API Server 来收集任意 Kubernetes 对象，主要用途是 Watch 事件。

**重要限制：** 与 Cluster Receiver 类似，只需一个实例。

**RBAC 配置：** 必须显式列出要采集的每种资源类型。

---

#### Prometheus Receiver

支持 Prometheus 完整 `scrape_config` 选项的直接替代方案。

**局限性：**
- 有状态——多个副本会冗余地抓取目标，除非手动分片
- 不支持 alertmanager 配置、remote read/write 或规则文件

> 提示：可使用 OTel Operator 的 Target Allocator 管理多副本间的端点分发。

---

#### Host Metrics Receiver

使用可插拔的 scrapers 采集主机级别的指标（CPU、磁盘、内存、网络、文件系统等）。

**配置要点：**
- 需要将主机文件系统挂载到 `/hostfs`，并设置 `mountPropagation: HostToContainer`
- 与 Kubeletstats Receiver 存在部分指标重叠，建议考虑去重
- 推荐以 DaemonSet 方式部署

---

## Helm Charts

Helm 是一个用于管理 Kubernetes 应用程序的 CLI 解决方案。OpenTelemetry Helm Charts 涵盖三个主要组件：

- OpenTelemetry Collector
- OpenTelemetry Operator
- OpenTelemetry Demo

**添加 Helm 仓库：**

```sh
helm repo add open-telemetry https://open-telemetry.github.io/opentelemetry-helm-charts
```

Chart 源码托管于 `github.com/open-telemetry/opentelemetry-helm-charts`。

---

### OpenTelemetry Collector Helm Chart

支持以 Deployment、DaemonSet 或 StatefulSet 方式在 Kubernetes 中部署 Collector，`mode` 为必填项。

**安装命令：**

```sh
helm repo add open-telemetry https://open-telemetry.github.io/opentelemetry-helm-charts
helm install my-opentelemetry-collector open-telemetry/opentelemetry-collector \
  --set image.repository="otel/opentelemetry-collector-k8s" \
  --set mode=<daemonset|deployment|statefulset>
```

**默认配置包括：**

- Exporters: `debug`、`batch`
- Processors: `memory_limiter`
- Extensions: `health_check`
- Receivers: `otlp`、`jaeger`、`zipkin`、`prometheus`

可在 `values.yaml` 中将默认组件设为 null 来移除它们。修改 pipeline 时，必须显式列出所有组件。

#### Presets（预设配置）

Presets 是常见 Kubernetes 监控场景的快速起点。对于高级需求，建议手动配置组件。

| Preset | 推荐模式 | 核心组件 | 功能说明 |
|--------|----------|----------|----------|
| `logsCollection` | daemonset | filelog receiver | 读取 `/var/log/pods/*/*/*.log` |
| `kubernetesAttributes` | 任意 | k8sattributes processor | 添加 Pod/命名空间/节点元数据；需要 RBAC |
| `kubeletMetrics` | daemonset | kubeletstats receiver | 从 kubelet API 获取节点/Pod/容器指标 |
| `clusterMetrics` | deployment（1 副本） | k8scluster receiver | 集群级指标（类似 Kube State Metrics） |
| `kubernetesEvents` | deployment（1 副本） | k8sobjects receiver | Kubernetes 事件 → logs pipeline |
| `hostMetrics` | daemonset | hostmetrics receiver | CPU、负载、内存、磁盘、文件系统、网络（每 10 秒采集） |

> 重要：所有 Presets 都需要使用 **Contrib 发行版**的 Collector 镜像，标准 `k8s` 镜像不包含这些 receivers/processors。

**日志循环警告：** 默认的 `debug` exporter 输出到 stdout，filelog receiver 会将其重新采集。默认行为会排除 Collector 自身的日志，或将 `debug` 替换为 `otlp_http` 等将数据发送到节点外的 exporter。

完整配置选项参见 Chart 的 [`values.yaml`](https://github.com/open-telemetry/opentelemetry-helm-charts/blob/main/charts/opentelemetry-collector/values.yaml)。

---

### OpenTelemetry Operator Helm Chart

OpenTelemetry Operator 是管理 OTel Collector 和工作负载自动 instrumentation 的 Kubernetes Operator，可通过 Helm 安装。

**安装命令：**

```shell
helm repo add open-telemetry https://open-telemetry.github.io/opentelemetry-helm-charts
```

```shell
helm install my-opentelemetry-operator open-telemetry/opentelemetry-operator \
  --set "manager.collectorImage.repository=otel/opentelemetry-collector-k8s" \
  --set admissionWebhooks.certManager.enabled=false \
  --set admissionWebhooks.autoGenerateCert.enabled=true
```

此命令会生成一个使用自签名证书和 Secret 的 Operator。

#### TLS / Webhook 证书选项

API Server 需要可信的 TLS 证书才能与 webhook 通信，支持以下五种方式：

| 方式 | 说明 |
|------|------|
| **cert-manager（默认）** | 安装 cert-manager 并设置 `admissionWebhooks.certManager.enabled=true`，cert-manager 自动生成自签名证书 |
| **自定义 Issuer** | 配置 `admissionWebhooks.certManager.issuerRef`（仍需 cert-manager） |
| **自动生成自签名证书** | 禁用 cert-manager，启用 `admissionWebhooks.autoGenerateCert.enabled=true`，由 Helm 生成 |
| **自带自签名证书** | 禁用 cert-manager 和 autoGenerateCert，通过 `admissionWebhooks.cert_file`、`key_file`、`ca_file` 指定路径 |
| **Side-load webhook/cert** | 禁用 `.Values.admissionWebhooks.create` 和 cert-manager，通过 `admissionWebhooks.secretName` 指向 Secret |
| **完全禁用 webhook** | 禁用 `.Values.admissionWebhooks.create`，在 `.Values.manager.env` 中设置 `ENABLE_WEBHOOKS=false` |

完整配置选项参见 GitHub 上的 Chart `values.yaml`。

---

## Kubernetes Operator

OpenTelemetry Operator 是一个 Kubernetes Operator 实现，负责两项核心工作：

1. 运行 OpenTelemetry Collectors
2. 向工作负载注入自动 instrumentation

### 安装 Operator

需要先安装 `cert-manager`，然后通过一条 `kubectl apply` 命令应用最新版本的 Manifest：

```sh
kubectl apply -f https://github.com/open-telemetry/opentelemetry-operator/releases/latest/download/opentelemetry-operator.yaml
```

### 创建 Collector

使用 `OpenTelemetryCollector` CRD（v1beta1）。一个最小实例定义了 receivers（OTLP over gRPC/HTTP）、processors（如 `memory_limiter`）、exporters 以及连接它们的 service pipeline：

```yaml
apiVersion: opentelemetry.io/v1beta1
kind: OpenTelemetryCollector
metadata:
  name: otel
spec:
  config:
    receivers:
      otlp:
        protocols:
          grpc:
            endpoint: 0.0.0.0:4317
          http:
            endpoint: 0.0.0.0:4318
    processors:
      memory_limiter:
        check_interval: 1s
        limit_percentage: 75
        spike_limit_percentage: 15
      batch:
        send_batch_size: 10000
        timeout: 10s
    exporters:
      debug: {}
    service:
      pipelines:
        traces:
          receivers: [otlp]
          processors: [memory_limiter, batch]
          exporters: [debug]
        metrics:
          receivers: [otlp]
          processors: [memory_limiter, batch]
          exporters: [debug]
        logs:
          receivers: [otlp]
          processors: [memory_limiter, batch]
          exporters: [debug]
```

**默认镜像说明：**

| 安装方式 | 默认镜像 |
|----------|----------|
| 直接安装 | `opentelemetry-collector`（基础版） |
| Helm 安装 | `opentelemetry-collector-k8s`（K8s 变体） |

如需自定义组件，需要构建自己的 Collector 二进制文件。

---

### 自动注入 Instrumentation

OpenTelemetry Operator 可向 Kubernetes 中运行的 .NET、Java、Node.js、Python、Go 和 Deno 服务注入自动 instrumentation 库。

#### 配置流程

**第一步：安装 Operator**

通过 release manifest、Helm chart 或 OperatorHub 安装。大多数场景还需要 cert-manager。

**第二步：部署 Collector（可选但推荐）**

创建 `OpenTelemetryCollector` CR，Operator 会生成名为 `<resource-name>-collector` 的 Service。

**第三步：创建 `Instrumentation` CR**

定义 exporter 端点、propagators、sampler 以及各语言的环境变量：

```yaml
apiVersion: opentelemetry.io/v1alpha1
kind: Instrumentation
metadata:
  name: my-instrumentation
spec:
  exporter:
    endpoint: http://otel-collector:4317
  propagators:
    - tracecontext
    - baggage
    - b3
  sampler:
    type: parentbased_traceidratio
    argument: "0.25"
```

**第四步：为 Deployment 添加注解**

按语言选择对应的注解，选择加入（opt-in）：

```yaml
# Java
instrumentation.opentelemetry.io/inject-java: "true"

# Python
instrumentation.opentelemetry.io/inject-python: "true"

# Node.js
instrumentation.opentelemetry.io/inject-nodejs: "true"

# .NET
instrumentation.opentelemetry.io/inject-dotnet: "true"

# Go
instrumentation.opentelemetry.io/inject-go: "true"

# Deno / 仅 SDK
instrumentation.opentelemetry.io/inject-sdk: "true"
```

#### 各语言默认协议

| 语言 | 协议 | 默认端口 |
|------|------|----------|
| Java | http/protobuf | 4318 |
| Python | http/protobuf | 4318 |
| .NET | http/protobuf | 4318 |
| Go | http/protobuf | 4318 |
| Node.js | gRPC | 4317 |

#### 禁用特定 Instrumentation 库

各语言有不同的环境变量模式：

| 语言 | 环境变量 |
|------|----------|
| Java | `OTEL_INSTRUMENTATION_[NAME]_ENABLED=false` |
| .NET | `OTEL_DOTNET_AUTO_[SIGNAL]_[NAME]_INSTRUMENTATION_ENABLED=false` |
| Python | `OTEL_PYTHON_DISABLED_INSTRUMENTATIONS=<逗号分隔列表>` |
| Node.js | `OTEL_NODE_DISABLED_INSTRUMENTATIONS=<逗号分隔列表>` |

#### 各语言特殊说明

**Go**

- 使用 eBPF sidecar 实现
- 需要设置 `OTEL_GO_AUTO_TARGET_EXE` 指向容器内的二进制文件
- 需要 `privileged: true` / `runAsUser: 0` 的安全上下文
- 默认禁用，必须通过 feature gate 开启
- **不支持**多容器 instrumentation

**Python**

- 默认使用 glibc；基于 musl 的容器需要添加注解：
  ```
  instrumentation.opentelemetry.io/otel-python-platform: "musl"
  ```
- 日志 instrumentation 需要显式开启：
  ```
  OTEL_PYTHON_LOGGING_AUTO_INSTRUMENTATION_ENABLED=true
  ```

**Deno**

- 需要设置 `OTEL_DENO=true` 以及 `--unstable-otel` 标志（集成尚未稳定）

#### 多容器 Pod

- 使用 `instrumentation.opentelemetry.io/container-names` 以单一语言针对特定容器
- 混合语言 Pod 需启用 `enable-multi-instrumentation` feature flag，并使用语言专属注解，例如：
  ```
  instrumentation.opentelemetry.io/java-container-names
  ```
- Go 不支持多容器 instrumentation

#### 资源属性优先级

（先匹配者优先）

1. `OTEL_RESOURCE_ATTRIBUTES` / `OTEL_SERVICE_NAME` 环境变量
2. `resource.opentelemetry.io/<attr>` Pod 注解
3. Kubernetes labels（需在 CR 中设置 `useLabelsForResourceAttributes: true`）
4. 从 Pod 元数据派生的属性
5. Instrumentation CR 中 `spec.resource.resourceAttributes` 定义的属性

#### 故障排查清单

- 验证 CR 是否已安装：
  ```sh
  kubectl describe otelinst -n <namespace>
  ```
- 检查 Operator 日志：
  ```sh
  kubectl logs -l app.kubernetes.io/name=opentelemetry-operator ...
  ```
- `Instrumentation` CR **必须在应用 Pod 部署之前**就已存在——注入通过 init container 在 Pod 创建时发生
- 注解必须位于 `spec.template.metadata.annotations`，而非 `spec.metadata.annotations`
- 默认 exporter 端点为 `http://localhost:4317`（若省略）——在真实集群中几乎肯定是错误的

---

### Target Allocator

Target Allocator（TA）是 OpenTelemetry Operator 的可选组件，将 Prometheus 服务发现与指标采集分离，使两者可以独立扩展。

#### 两大核心功能

1. 在 Collector 实例池中均匀分配 Prometheus 抓取目标
2. 发现 Prometheus 自定义资源（Custom Resources）

#### 工作原理

在 `OpenTelemetryCollector` CR 上启用 TA（需要 `mode: statefulset`）后，Operator 会：

1. 为 TA 部署新的 Deployment 和 Service
2. 自动重写 Collector 的 Prometheus receiver 配置——移除静态/文件 SD 配置，替换为指向 TA 各 Collector 端点的 `http_sd_configs`：

```
http://<ta-service>/jobs/<job_name>/targets?collector_id=$POD_NAME
```

#### 最小配置示例

```yaml
spec:
  mode: statefulset
  targetAllocator:
    enabled: true
```

Operator 负责处理其余工作——原始的 `scrape_configs` job 定义（包括 `metric_relabel_configs`）会被保留，但发现机制会被透明地替换。用户继续编写 Prometheus 风格的配置，TA 负责将这些目标分发到正在运行的所有 Collector Pod 上。
