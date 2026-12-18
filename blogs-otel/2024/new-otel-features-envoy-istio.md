# 边缘可观测性：Envoy 与 Istio 中的 OpenTelemetry 新特性

> 原文标题：Observability at the Edge: New OTel features in Envoy and Istio
> 原文链接：<https://opentelemetry.io/blog/2024/new-otel-features-envoy-istio/>
> 发布日期：文中未注明

---

## 核心要点

- 这些增强使得在服务网格边缘获得更完善的可观测性，包括 OTLP HTTP 导出器、资源检测器和自定义采样器
- 内置的 Always On Sampler 可作为参考实现
- 服务网格的"通用数据平面"
- 即使应用本身未插桩，也能追踪整个服务网格
- 高性能代理，设计用于： - 单个应用/服务 - 服务网格的"通用数据平面" - 通信总线

## 导读

在云原生和分布式应用的动态世界中，有效管理微服务至关重要。[Kubernetes](https://kubernetes.io/) 已成为容器编排的事实标准，使容器化应用的部署、扩缩和管理变得无缝。（全文分 4 个小节展开。）

---

然而，这类系统的分布式特性为集群内通信的网络层增加了复杂性。Envoy 和 Istio 这两个知名项目已成为管理和运维这类复杂环境的基础。

这些技术共同赋能组织构建可扩展、弹性且安全的分布式系统。

[Istio](https://istio.io/) 是一个服务网格（service mesh），编排微服务之间的通信，提供流量管理、安全以及可观测性等特性。Istio 使用 Envoy 代理作为其数据平面。[Envoy](https://www.envoyproxy.io/) 是一个高性能代理，既可用于单个应用/服务，也可作为服务网格的通信总线和"通用数据平面"。

[Envoy](https://www.cncf.io/projects/envoy/) 和 [Istio](https://www.cncf.io/projects/istio/) 项目都是开源的，隶属于[云原生计算基金会](https://www.cncf.io/)。

## Envoy 与 Istio 中的可观测性

Istio 服务网格部署的 Envoy 代理是确保传入和传出请求被正确追踪的理想候选者。这种方式提供整个服务网格的分布式追踪，给出服务间通信的概览——即使应用本身未做插桩。

> 注意：应用至少需要配置传播 `traceparent` 头部。

Envoy 提供多种 [HTTP tracer](https://www.envoyproxy.io/docs/envoy/v1.29.4/api-v3/config/trace/trace) 用于追踪请求，包括 [OpenTelemetry tracer](https://www.envoyproxy.io/docs/envoy/v1.29.4/api-v3/config/trace/v3/opentelemetry.proto)。[Tracer](https://opentelemetry.io/docs/concepts/signals/traces/#tracer) 可以直接在 Envoy 中配置（当作为独立组件使用时），也可以通过 Istio 为所有 Envoy 实例统一配置。

下图示例展示了 Istio 和 Envoy 如何协同追踪请求：

![Istio 和 Envoy 的分布式追踪](<https://opentelemetry.io/blog/2024/new-otel-features-envoy-istio/envoy-tracing.png)

> 💡 **译注**：Context Propagation（上下文传播）是分布式追踪的基础——请求在服务间传递时，需通过 `traceparent` 等头部携带 trace context（含 trace ID、span ID 等），使各跳产生的 span 能被组装成完整调用链。即使应用未做业务插桩，只要透传了 trace 头部，Envoy 代理即可在网格层生成完整的分布式 trace。

## Envoy 与 Istio 中的 OTel 追踪新特性

虽然 Envoy 已支持通过 gRPC 导出 OpenTelemetry traces，但此前缺乏通过 HTTP 导出的支持。OpenTelemetry 将两种协议都视为一等公民。此外，在提供 resource 属性和可配置采样决策等方面，也落后于 OpenTelemetry 规范的 stable 部分。

从 Envoy [1.29](https://www.envoyproxy.io/docs/envoy/latest/version_history/v1.29/v1.29) 和 Istio [1.22](https://istio.io/latest/news/releases/1.22.x/announcing-1.22/change-notes) 起，用户可使用以下描述的新特性。

### OTLP HTTP exporter

Envoy 中的 [OpenTelemetry tracer](https://www.envoyproxy.io/docs/envoy/v1.29.4/api-v3/config/trace/v3/opentelemetry.proto) 现可配置为通过 HTTP 导出 OTLP traces。这允许直接从 Envoy 代理通过 OTLP/HTTP 将遥测数据发送到可观测性后端。

### Resource detector

Envoy 现内置 [Environment Resource Detector](https://www.envoyproxy.io/docs/envoy/v1.29.4/api-v3/extensions/tracers/opentelemetry/resource_detectors/v3/environment_resource_detector.proto)。该 resource detector 遵循 [OTel 规范](https://opentelemetry.io/docs/specs/otel/resource/sdk/#specifying-resource-information-via-an-environment-variable)，允许用户进一步丰富 Envoy 代理产生的 span。

[resource detector 特性](https://github.com/envoyproxy/envoy/pull/29547)不仅添加了环境变量检测器，还使其他 resource detector 能通过 Envoy 内置的扩展机制轻松添加。

> 💡 **译注**：Resource（资源）在 OpenTelemetry 中描述遥测数据的来源实体，以属性键值对表示（如 `service.name`、`host.name`）。Resource Detector 是一种自动检测运行环境（如环境变量、Kubernetes Downward API 等）并填充 resource 属性的机制。

### 自定义 sampler

Envoy 新增的另一个令人兴奋的特性是可以实现和配置自定义 sampler。Envoy 遵循 [OTel Sampler 接口](https://opentelemetry.io/docs/specs/otel/trace/sdk/#sampler)，使任何人都能贡献自己的 sampler。

Envoy 内置 [Always On Sampler](https://www.envoyproxy.io/docs/envoy/v1.29.4/api-v3/extensions/tracers/opentelemetry/samplers/v3/always_on_sampler.proto)，简单转发所有 span。这个基础实现可用作更智能 sampler 的参考实现。

> 💡 **译注**：Sampler（采样器）决定一条 trace 是否被记录及导出，是控制遥测数据量和成本的关键机制。Tail Sampling（尾部采样）可在请求完整结束后基于整体特征做采样决策，比头部采样更灵活。

## 演示

现在来看看新特性的实际效果！为此我们使用 [Istio Bookinfo 应用](https://istio.io/latest/docs/examples/bookinfo/)，展示如何：

- 在 Kubernetes 中以 Istio 为服务网格部署
- 通过 HTTP 将 traces 导出到 [Jaeger](https://www.jaegertracing.io/)

### 安装 Jaeger

首先安装 [Jaeger operator](https://www.jaegertracing.io/docs/1.57/operator/)：

```shell
kubectl create namespace observability
kubectl create -f https://github.com/jaegertracing/jaeger-operator/releases/download/v1.57.0/jaeger-operator.yaml -n observability
```

然后部署 Jaeger `all-in-one`：

```shell
kubectl apply -f - <<EOF
apiVersion: jaegertracing.io/v1
kind: Jaeger
metadata:
  name: simplest
EOF
```

### 安装并配置 Istio

接下来使用 [`istioctl`](https://istio.io/latest/docs/setup/install/istioctl/) 安装 Istio：

```shell
cat <<EOF | istioctl install -y -f -
apiVersion: install.istio.io/v1alpha1
kind: IstioOperator
spec:
  meshConfig:
    enableTracing: true
    extensionProviders:
    - name: otel-tracing
      opentelemetry:
        port: 4318
        service: simplest-collector.default.svc.cluster.local
        http:
          path: "/v1/traces"
          timeout: 5s
        resource_detectors:
          environment: {}
EOF
```

这会安装 Istio 并配置 OpenTelemetry 追踪 provider 使用 OTLP/HTTP 的 `http` exporter，以 Jaeger collector 为端点。此配置还在 `resource_detectors` 中启用了环境变量 resource detector。

接下来，通过 Istio 的 [Telemetry API](https://istio.io/latest/docs/tasks/observability/telemetry/) 启用 tracer：

```shell
kubectl apply -f - <<EOF
apiVersion: telemetry.istio.io/v1alpha1
kind: Telemetry
metadata:
  name: otel-demo
spec:
  tracing:
  - providers:
    - name: otel-tracing
    randomSamplingPercentage: 100
EOF
```

最后，为 Envoy 代理配置 `OTEL_RESOURCE_ATTRIBUTES` 环境变量：

```shell
cat <<EOF | kubectl apply -f -
apiVersion: networking.istio.io/v1beta1
kind: ProxyConfig
metadata:
  name: my-proxyconfig
  namespace: istio-system
spec:
  concurrency: 0
  environmentVariables:
    OTEL_RESOURCE_ATTRIBUTES: "host.name=abc-123"
EOF
```

### 部署应用

最后一步是部署 bookinfo 应用（[bookinfo.yaml](https://raw.githubusercontent.com/istio/istio/release-1.22/samples/bookinfo/platform/kube/bookinfo.yaml)）：

```shell
kubectl label namespace default istio-injection=enabled
kubectl apply -f bookinfo.yaml
```

### 测试

测试你的设置，向其中一个服务发请求，例如：

```shell
kubectl exec "$(kubectl get pod -l app=ratings -o jsonpath='{.items[0].metadata.name}')" -c ratings -- curl -sS productpage:9080/productpage | grep -o "<title>.*</title>"
```

然后可以在 Jaeger UI 上查看——你应该能看到一些 traces！

![在 Jaeger 中查看分布式 trace](<https://opentelemetry.io/blog/2024/new-otel-features-envoy-istio/jaeger.png)

从 Envoy 产生的 span 中你可以看到（按顺序）：

1. 从 `ratings` 服务到 `productpage` 服务的传出（egress）调用。
2. `productpage` 服务的传入（ingress）调用。
3. 我们通过 `OTEL_RESOURCE_ATTRIBUTES` 设置的 `host-name` resource 属性。该属性被环境变量 resource detector 捕获并添加到 Envoy 创建的所有 span 上。

你还可以看到所有其他下游调用，因为所有服务都有 Istio 注入的 Envoy sidecar。只需在 Envoy 中启用 OTel tracer，你就拥有了服务间调用的完整可观测性！

## 后续与展望

通过本文描述的新特性，用户在导出 traces 方面获得了更大的灵活性。他们可以用 resource 属性丰富数据，并为未来更智能的采样技术奠定基础。

新特性还为可观测性领域的其他参与方（包括云提供商和可观测性厂商）解锁了有趣的用例。随着 resource detector 和 sampler API 在 Envoy 中可用，任何人都可以为自定义 sampler 和 detector 构建支持，增强 Envoy 生成的遥测数据的实用性。

Envoy 和 OpenTelemetry 的另一个令人期待的下一步是采用现已 stable 的 [HTTP 语义约定](https://github.com/envoyproxy/envoy/issues/30821)。这将使 Envoy 与所有同样遵循 stable HTTP 语义约定生成 span 的 OTel SDK 保持一致。

与 Envoy 和 Istio 社区合作，为这些项目带来更多 OTel 特性是一次很好的体验。对采纳的渴望以及 OpenTelemetry 与相关 CNCF 项目（如 Istio 和 Envoy）之间的紧密合作，有助于巩固 OpenTelemetry 作为可观测性事实标准的地位。

---

## 总结

**关键结论**

- 这些增强使得在服务网格边缘获得更完善的可观测性，包括 OTLP HTTP 导出器、资源检测器和自定义采样器
- 内置的 Always On Sampler 可作为参考实现
- 服务网格的"通用数据平面"

**行文脉络**

- Envoy 与 Istio 中的可观测性
- Envoy 与 Istio 中的 OTel 追踪新特性
- 演示
- 后续与展望

*（本段由正文结构与核心要点自动整理。）*
