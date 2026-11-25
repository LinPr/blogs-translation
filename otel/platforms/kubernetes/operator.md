# OTel Kubernetes Operator

> 原文: https://opentelemetry.io/docs/platforms/kubernetes/operator/

OpenTelemetry Operator 是一个 Kubernetes Operator 的实现，主要管理两项核心资源：

- **OpenTelemetry Collector** — 在集群中管理 Collector 实例
- **自动插桩注入** — 通过 OpenTelemetry 库对工作负载进行自动插桩

相关资源：
- [GitHub 仓库](https://github.com/open-telemetry/opentelemetry-operator)
- [Kubernetes Operator 概念](https://kubernetes.io/docs/concepts/extend-kubernetes/operator/)

---

## 快速入门

### 前提条件

部署 OpenTelemetry Operator 之前，需先安装 `cert-manager`：

参考：https://cert-manager.io/docs/installation/

### 安装 Operator

```bash
kubectl apply -f https://github.com/open-telemetry/opentelemetry-operator/releases/latest/download/opentelemetry-operator.yaml
```

也可通过 Helm chart 或 OperatorHub 安装。使用 Helm 安装时，Operator 默认使用 `opentelemetry-collector-k8s` 镜像；而通过 manifest 直接安装时，默认使用 `opentelemetry-collector` 镜像。

> **注意：** 如果需要默认发行版中不包含的组件，可能需要构建自定义 Collector。详情参考 [OpenTelemetry Collector Builder (OCB)](https://opentelemetry.io/docs/collector/extend/ocb/)。

### 创建 OpenTelemetryCollector 资源

Operator 就绪后，创建 `OpenTelemetryCollector` 自定义资源（API 版本 `opentelemetry.io/v1beta1`）。配置块遵循标准 Collector 结构：receivers（接收器）、processors（处理器）、exporters（导出器）和 service pipelines（服务管道）。

最小示例配置：

```yaml
apiVersion: opentelemetry.io/v1beta1
kind: OpenTelemetryCollector
metadata:
  name: simplest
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
    exporters:
      debug: {}
    service:
      pipelines:
        traces:
          receivers: [otlp]
          processors: [memory_limiter]
          exporters: [debug]
```

> **注意：** `debug` 导出器自 v0.86.0 起替代了 `logging` 导出器。如使用 v0.86.0 之前的版本，请使用 `logging`。

---

## 自动插桩注入

> 原文: https://opentelemetry.io/docs/platforms/kubernetes/operator/automatic/

OpenTelemetry Operator 支持对以下语言的 Kubernetes 服务进行自动插桩：

- .NET
- Java
- Node.js
- Python
- Go
- Deno

### 安装步骤

1. 安装 OpenTelemetry Operator（通过 manifest、Helm chart 或 OperatorHub），通常需要 cert-manager。
2. 可选：使用 Operator 的 CRD 部署 OpenTelemetry Collector，Deployment 模式下 Operator 会自动创建一个名为 `<resource-name>-collector` 的 Service。
3. 创建 `Instrumentation` CR，指定导出端点、传播器（propagators）和采样器（sampler）。
4. 在 `spec.template.metadata.annotations`（**注意：不是** `spec.metadata.annotations`）中添加注解，将 Pod 加入自动插桩。

### 各语言协议默认值

| 语言 | 协议 | 端口 |
|------|------|------|
| Java | `http/protobuf` | 4318 |
| .NET | `http/protobuf` | 4318 |
| Go | `http/protobuf` | 4318 |
| Python | `http/protobuf` | 4318 |
| Node.js | `grpc` | 4317 |
| Deno | `http/proto` | 4318 |

### 创建 Instrumentation CR

```yaml
apiVersion: opentelemetry.io/v1alpha1
kind: Instrumentation
metadata:
  name: my-instrumentation
spec:
  exporter:
    endpoint: http://<collector-service>:4318
  propagators:
    - tracecontext
    - baggage
  sampler:
    type: parentbased_traceidratio
    argument: "1"
```

> **重要：** `spec.exporter.endpoint` 默认值为 `http://localhost:4317`，这在大多数情况下不会发送任何遥测数据。必须将其配置为可达的 Collector 地址。

各语言可在 CR 中通过 `image` 字段指定自定义插桩镜像：

```yaml
spec:
  java:
    image: my-custom-java-instrumentation:latest
  python:
    image: my-custom-python-instrumentation:latest
```

### Pod 注解（Opt-in）

自动插桩是**按 Pod 或按命名空间的选择性接入**。在 `spec.template.metadata.annotations` 中添加对应注解：

| 语言 | 注解 |
|------|------|
| Java | `instrumentation.opentelemetry.io/inject-java: "true"` |
| Python | `instrumentation.opentelemetry.io/inject-python: "true"` |
| Node.js | `instrumentation.opentelemetry.io/inject-nodejs: "true"` |
| .NET | `instrumentation.opentelemetry.io/inject-dotnet: "true"` |
| Go | `instrumentation.opentelemetry.io/inject-go: "true"` |

**Go 语言的额外要求：**
- 需要 eBPF 支持及提升的权限
- 必须设置 `OTEL_GO_AUTO_TARGET_EXE` 环境变量，指向二进制文件路径
- 需通过 `otel-go-auto-target-exe` 注解指定目标可执行文件路径
- Go 插桩默认禁用，需启用 `enable-go-instrumentation` 特性门控（feature gate）

示例：

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app
spec:
  template:
    metadata:
      annotations:
        instrumentation.opentelemetry.io/inject-java: "true"
    spec:
      containers:
        - name: my-app
          image: my-app:latest
```

### 多容器 / 多语言插桩

多容器或多语言插桩需要启用 `enable-multi-instrumentation` 特性标志。

### 关键注意事项

- **部署顺序至关重要**：`Instrumentation` CR 必须在应用 Pod 启动之前创建，否则 init container 无法被注入。
- 注解必须放在 `spec.template.metadata.annotations`，而**不是** `spec.metadata.annotations`。
- 自动插桩通过 init container（`opentelemetry-auto-instrumentation`）实现注入。

### 资源属性优先级

资源属性按以下优先级顺序应用（优先级由高到低）：

1. `OTEL_RESOURCE_ATTRIBUTES` / `OTEL_SERVICE_NAME` 环境变量
2. `resource.opentelemetry.io/` 前缀的 Pod 注解
3. Kubernetes 标签（通过 `useLabelsForResourceAttributes: true` 启用）
4. Pod 元数据（Deployment 名称、Pod 名称等）
5. `Instrumentation` CR 中的 `spec.resource.resourceAttributes`

### 故障排查

验证 `Instrumentation` CR 是否安装正确：

```bash
kubectl describe otelinst -n <namespace>
```

查看 Operator 日志：

```bash
kubectl logs -l app.kubernetes.io/name=opentelemetry-operator --container manager -n <operator-namespace>
```

确认 init container 事件是否出现：

```bash
kubectl get events -n <namespace>
```

查找 `opentelemetry-auto-instrumentation` init container 相关事件。

---

## 水平 Pod 自动扩缩容（HPA）

> 原文: https://opentelemetry.io/docs/platforms/kubernetes/operator/horizontal-pod-autoscaling/

OpenTelemetry Operator 内置 HPA 支持，无需手动创建独立的 `HorizontalPodAutoscaler` 资源。

### 前提条件

- 仅支持 `deployment` 或 `statefulset` 模式
- 集群中需要 Metrics Server
  - GKE 和 AKS 默认包含 Metrics Server
  - EKS 和自管理集群通常需要手动安装

### 配置示例

在 `OpenTelemetryCollector` 的 spec 中配置两个部分：

**1. 资源请求与限制：**

```yaml
resources:
  limits:
    cpu: 100m
    memory: 128Mi
  requests:
    cpu: 100m
    memory: 64Mi
```

**2. 自动扩缩容阈值：**

```yaml
autoscaler:
  minReplicas: 1
  maxReplicas: 2
  targetCPUUtilization: 50
  targetMemoryUtilization: 60
```

完整示例：

```yaml
apiVersion: opentelemetry.io/v1beta1
kind: OpenTelemetryCollector
metadata:
  name: my-collector
spec:
  mode: deployment
  resources:
    limits:
      cpu: 100m
      memory: 128Mi
    requests:
      cpu: 100m
      memory: 64Mi
  autoscaler:
    minReplicas: 1
    maxReplicas: 2
    targetCPUUtilization: 50
    targetMemoryUtilization: 60
  config:
    # ... collector config
```

### 验证 HPA

部署后，Operator 会自动创建底层 HPA 资源。通过以下命令验证：

```bash
kubectl get hpa -n <your_namespace>
kubectl describe hpa <collector_name> -n <your_namespace>
```

`describe` 输出包含：
- 当前与目标利用率对比
- 副本数量
- 扩缩容条件
- 事件历史（用于诊断扩缩容是否触发）

---

## Target Allocator（目标分配器）

> 原文: https://opentelemetry.io/docs/platforms/kubernetes/operator/target-allocator/

Target Allocator（TA）是 OpenTelemetry Operator 的可选组件，将服务发现与指标采集解耦，允许二者独立扩展。

### 主要用途

1. **均匀分配 Prometheus 抓取目标** — 将抓取目标均匀分配到一组 Collector 实例
2. **发现 Prometheus 自定义资源** — 支持 `ServiceMonitor` 和 `PodMonitor` 等 Prometheus CR

### 工作原理

启用 Target Allocator 后（`OpenTelemetryCollector` CR 必须运行在 `statefulset` 模式），Operator 自动：

1. 为 TA 创建专用的 Deployment 和 Service
2. 重写 Prometheus 接收器配置，将所有静态或基于文件的服务发现配置（`static_configs`、`file_sd_configs` 等）替换为指向 TA 的 `http_sd_configs`

替换后的配置示例：

```yaml
http_sd_configs:
  - url: http://<name>-targetallocator:80/jobs/<job>/targets?collector_id=$POD_NAME
```

每个 Collector Pod 只抓取由 TA 分配给它的目标，无需手动管理这些重写操作，Operator 在协调过程中自动处理。

### 启用配置

在 `OpenTelemetryCollector` CR 的 spec 中设置：

```yaml
apiVersion: opentelemetry.io/v1beta1
kind: OpenTelemetryCollector
metadata:
  name: collector-with-ta
spec:
  mode: statefulset
  targetAllocator:
    enabled: true
    prometheusCR:
      enabled: true
    serviceMonitorSelector: 
    podMonitorSelector: {}
  config:
    receivers:
      prometheus:
        config:
          scrape_configs:
            - job_name: 'my-service'
              static_configs:
                - targets: ['my-service:8080']
    # ... other config
```

> **重要：** `targetAllocator.enabled` 和 `targetAllocator.prometheusCR.enabled` 必须都显式设置为 `true`，仅包含 `targetAllocator` 块是不够的。

---

## 故障排查

> 原文: https://opentelemetry.io/docs/platforms/kubernetes/operator/troubleshooting/

### 自动插桩故障排查

参考[自动插桩](#自动插桩注入)章节的故障排查小节。

### Target Allocator 故障排查

#### 1. 验证资源已部署

确认集群中所有相关 Kubernetes 资源存在后再继续排查。

#### 2. 检查抓取目标是否被发现

端口转发到 Target Allocator Service，并查询其 jobs 端点：

```bash
kubectl port-forward svc/otelcol-targetallocator -n opentelemetry 8080:80
curl localhost:8080/jobs | jq
```

Jobs 以 `serviceMonitor/<namespace>/<name>/<index>` 格式出现。通过 `_link` 字段深入查看某个 job，可以看到已分配的目标和 Collector ID。

#### 3. 确认两个标志均已显式启用

仅包含 `targetAllocator` 块是**不够**的，必须同时设置：

```yaml
spec:
  targetAllocator:
    enabled: true
    prometheusCR:
      enabled: true
```

#### 4. 检查选择器配置

如果配置了 `serviceMonitorSelector`，只有具有匹配 `metadata.labels` 的 `ServiceMonitor` 才会被发现。选择器不匹配会导致静默失败（无错误提示）。

#### 5. v1beta1 中不要省略选择器

在 `v1beta1` 版本中，省略 `serviceMonitorSelector` 或 `podMonitorSelector` 会导致发现失败。即使想匹配所有资源，也需要包含空选择器：

```yaml
spec:
  targetAllocator:
    podMonitorSelector: {}
    serviceMonitorSelector: {}
```

#### 6. 验证标签、命名空间和端口名称匹配

`ServiceMonitor` 通过标签、命名空间和命名端口匹配 Service。例如，名为 `bleh` 的端口不会被寻找 `prom`、`py-client-port` 或 `py-server-port` 的 Monitor 捕获。`PodMonitor` 与 Pod 的匹配逻辑相同。

---

## 相关主题汇总

| 主题 | 描述 | 文档链接 |
|------|------|----------|
| 自动插桩 | 自动向工作负载注入 OTel 库 | `/docs/platforms/kubernetes/operator/automatic/` |
| 水平 Pod 自动扩缩容 | 扩缩 Collector Deployment | `/docs/platforms/kubernetes/operator/horizontal-pod-autoscaling/` |
| Target Allocator | 在 Collector 实例间分配 Prometheus 抓取目标 | `/docs/platforms/kubernetes/operator/target-allocator/` |
| 故障排查 | 诊断各类问题 | `/docs/platforms/kubernetes/operator/troubleshooting/` |

---

## 镜像说明

| 安装方式 | 默认镜像 |
|----------|----------|
| manifest (`kubectl apply`) | `opentelemetry-collector` |
| Helm chart | `opentelemetry-collector-k8s` |

- `opentelemetry-collector` 镜像：https://github.com/open-telemetry/opentelemetry-collector-releases/pkgs/container/opentelemetry-collector-releases%2Fopentelemetry-collector
- `opentelemetry-collector-k8s` 镜像：https://github.com/open-telemetry/opentelemetry-collector-releases/pkgs/container/opentelemetry-collector-releases%2Fopentelemetry-collector-k8s

如需默认发行版中不包含的组件，需要构建自定义 Collector，参考 [OpenTelemetry Collector Builder (OCB)](https://opentelemetry.io/docs/collector/extend/ocb/)。
