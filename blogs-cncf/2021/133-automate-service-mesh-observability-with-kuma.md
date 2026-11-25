# 用 Kuma 自动化服务网格可观测性

> 原文标题：Automate service mesh observability with Kuma
> 原文链接：https://www.cncf.io/blog/2021/07/08/automate-service-mesh-observability-with-kuma/
> 发布日期：2021-07-08
> 原文作者：Marco Palladino

---

## 核心要点

- Kuma 原生集成 Prometheus 做自动服务发现与流量指标采集，一条 `kumactl install metrics | kubectl apply -f -` 就把 Prometheus + Grafana 装进 `kuma-metrics` 命名空间。
- 指标采集的前置条件是先开 `mutualTLS`：在 `Mesh` 里设 `metrics.enabledBackend: prometheus-1` 并启用 `ca-1` 内置 CA，之后 GUI 里立刻能看到流量指标。
- Grafana 开箱自带四块看板：Kuma Service to Service、Kuma CP、Kuma Mesh、Kuma Dataplane，多 zone 部署时还能看 global / remote 两套指标。
- 分布式追踪同样是策略：`TrafficTrace` 里 `kuma.io/service: '*'` 选中全部服务，`sampling: 100.0` 全采样，按 Zipkin v2 格式推到 `jaeger-collector`。
- 给命名空间打上 Kuma 的 sidecar 注入注解后，Kong Ingress Controller 也会被自动注入 sidecar，从而纳入网格；再用一条 `Ingress` 规则把路径代理到示例应用。
- 服务数量从几个到几千个，接入流程完全相同——这是把观测能力做成网格策略、而非逐服务改代码的价值所在。

## 导读

这篇教程回答一个很实际的问题：服务跨多个云和多个 Kubernetes 集群之后，怎么保证有一个统一的地方收指标和链路，而不必逐个服务改代码。作者的答案是 Kuma 的两条内置策略——Traffic Metrics 和 Traffic Trace——加上 Envoy sidecar，让 Prometheus 与 Jaeger 的接入变成网格层面的开关。读完你会拿到一条端到端的可复现路径（装指标栈、开 mTLS、看四块看板、接 Kong Ingress、开全量追踪），也能看清哪些是「必须按顺序做」的前置条件。

---

服务跨不同云和 [Kubernetes](https://konghq.com/learning-center/kubernetes/what-is-kubernetes) 集群铺开的规模越大，越难保证有一个统一的地方收集服务网格的可观测性指标。这也是我们创建 [Kuma](https://kuma.io/)——一个开源的服务网格控制面——的原因之一。本教程里，我会演示如何配置并使用 Kuma 开箱即用的 Traffic Metrics 与 Traffic Trace 策略。

如果你还没做，先[安装 Kuma](https://kuma.io/install/latest/) 并接入一个服务。

## 教程：服务网格可观测性指标

可观测性让你更好地理解服务的行为，从而提升开发团队的可靠性与效率。

### Traffic Metrics

> 💡 **译注**：注意 `enabledBackend: prometheus-1` 与下面 `backends` 列表的这层间接引用。Kuma 不让策略直接内联后端配置，而是「先在 `backends` 里登记一个有名字的后端，再由 `enabledBackend` 指向它」，原因是同一个 `Mesh` 资源要同时容纳 metrics、tracing、mTLS 等多种后端，将来换后端（比如从自建 Prometheus 换成托管服务）只改 `enabledBackend` 一行，数据面不用重新声明。这也是为什么作者强调先开 mTLS：两份配置写在同一个 `Mesh` 里，一次 `kubectl apply` 就该把它们一起下发，分两次改容易出现「指标开了、加密没开」的中间态。

Kuma 原生集成 [Prometheus](https://prometheus.io/) 做自动服务发现和流量指标采集。我们也集成了 [Grafana](https://grafana.com/) 看板做性能监控。你可以装自己的 Prometheus 和 Grafana，也可以直接跑 `kumactl install metrics | kubectl apply -f -` 快速起步。这条命令会在一个名为 `kuma-metrics` 的新命名空间里装好 Prometheus 和 Grafana。如果你想用 [Splunk](https://www.splunk.com/)、[Logstash](https://www.elastic.co/logstash) 或其他系统，Kuma 同样支持。

Prometheus 和 Grafana 基础设施跑起来之后，你应该更新默认的 service mesh 配置，通过暴露内置的 Prometheus 端点来开启自动指标采集。在此之前，必须确认 `mutualTLS` 已启用。

```yaml
apiVersion: kuma.io/v1alpha1
kind: Mesh
metadata:
  name: default
spec:
  metrics:
    enabledBackend: prometheus-1
    backends:
    - name: prometheus-1
      type: prometheus
  mtls:
    enabledBackend: ca-1
    backends:
      - name: ca-1
        type: builtin
        dpCert:
          rotation:
            expiration: 1d
        conf:
          caCert:
            RSAbits: 2048
            expiration: 10y
```

```bash
kubectl apply -f -
```

之后，你应该能在 GUI 里看到已启用的流量指标。

接下来把 Grafana 暴露出来，以便查看 Kuma 提供的默认看板。做法是在 Kuma metrics 命名空间里对 Grafana 做端口转发。

Grafana 里有四块开箱即用的看板：

1. Kuma Service to Service
2. Kuma CP
3. Kuma Mesh
4. Kuma Dataplane

你应该能看到正在运行的 mesh 概览，包括数据面和流向 [Envoy](https://www.envoyproxy.io/) 的字节数。

在我的例子里，我能看到示例应用发往 Redis 的全部网络流量，包括请求数。

{{< figure src="/images/posts/cncf/133-automate-service-mesh-observability-with-kuma/01-metrics.svg"
    caption="Traffic Metrics 链路：Mesh 打开 metrics 后端后，Prometheus 自动发现每个数据面的侧车并抓取 /metrics，Grafana 只负责查询展示。" >}}

我也可以查看控制面自身的指标，判断控制面的整体性能。随着服务网格规模扩大，这些信息会很有用：它能帮你判断控制面是否正处于瓶颈状态。

我的例子是单机部署。对于多 zone 部署，你还能看到 global 与 remote 两类指标。

### 接入 Ingress Gateway

我上面做的事其实有点反模式。我不该通过端口转发示例应用来访问它，而应该用 ingress，比如 [Kong Ingress Controller](https://konghq.com/solutions/kubernetes-ingress/)。Kuma 在数据面和控制面上都是通用的，这意味着你可以在 Kubernetes 里通过自动注入的方式自动部署 sidecar 代理。

由于 Kong Ingress Controller 是一个 [API 网关](https://konghq.com/learning-center/api-gateway/)，它提供各种功能和插件，包括[认证](https://konghq.com/learning-center/api-gateway/api-gateway-authentication/)、限流和 bug 检测。你可以用这些插件来增强网格内服务被消费的方式。

**安装 Kong Ingress Controller**

要在我的 Kubernetes 集群里安装 Kong Ingress Controller，我会新开一个终端。应该会出现一个新的 Kong 命名空间。

为了把它纳入服务网格，你需要给 Kong 命名空间打上 Kuma 的 sidecar 注入注解。当 Kuma 在某个命名空间上看到这个注解，它就知道必须把 sidecar 代理注入到这个命名空间里运行的任何服务。

最后，重新触发一次 Kong 的部署以注入 sidecar。你应该能在 API gateway 的数据面里看到这个 sidecar。

Kong Ingress Controller 跑起来之后，我会暴露 minikube 的地址。此时没有定义任何 ingress 规则，这意味着 Kong 不知道如何路由这个请求；没有 API，Kong 也就不知道该怎么处理它。

要让 Kong 处理这个请求，我必须创建一条 ingress 规则。我会写一条规则，把某个路径代理到我的示例应用。

```yaml
apiVersion: extensions/v1beta1
kind: Ingress
metadata:
  name: demo-ingress
  namespace: kuma-demo
  annotations:
    kubernetes.io/ingress.class: kong
    konghq.com/strip-path: 'true'
spec:
  rules:
  - http:
      paths:
      - path: /
        backend:
          serviceName: demo-app
          servicePort: 5000
```

```bash
kubectl apply -f -
```

刷新之后，我就看到示例应用通过 ingress 跑起来了。

### Traffic Trace

把分布式追踪注入到每个服务里，能让你监控和排查微服务行为，而不必给现有应用代码引入任何依赖。

要捕获 Kong 与你的应用之间的 trace，可以用 Kuma 的 Traffic Trace 策略。Kuma 原生集成 [Jaeger](https://www.jaegertracing.io/) 和 [Zipkin](https://zipkin.io/)，所以我可以运行 `kumactl install tracing | kubectl apply -f -`。这会提供一个辅助脚本，在一个名为 `kuma-tracing` 的新命名空间里自动创建 Zipkin 和 Jaeger。

跑起来之后，你就可以用新的分布式追踪属性更新 service mesh 定义。它让你决定用哪个后端、对多少请求采样、把数据推到哪里。如果你在云上以托管服务的方式运行，也可以在这里配置第三方追踪目的地。

```yaml
tracing:
  defaultBackend: jaeger-collector
  backends:
  - name: jaeger-collector
    type: zipkin
    sampling: 100.0
    conf:
      url: http://jaeger-collector.kuma-tracing:9411/api/v2/spans
```

在 GUI 里，你应该能看到分布式追踪已启用。

接下来添加 traffic trace 资源，决定要对哪些服务做追踪。在这个例子里，我想追踪全部服务，并把 trace 存进 Jaeger collector 后端。我来创建这个资源。

```yaml
apiVersion: kuma.io/v1alpha1
kind: TrafficTrace
mesh: default
metadata:
  name: trace-all-traffic
spec:
  selectors:
  - match:
      kuma.io/service: '*'
  conf:
    backend: jaeger-collector
```

```bash
kubectl apply -f -
```

等有流量经过网关之后，我会把追踪服务暴露出来看这些 trace。

如果我访问 3000 端口，应该能看到 Jaeger UI。我在制造一些流量：触发一个请求，把 Redis 的计数加一，然后刷新 Jaeger。现在 trace 已经自动出现在 Jaeger 里了。

现在你应该能可视化 span 和耗时。你也可以把数据推给任何提供 service map 的系统。下面这张截图展示了 Jaeger 提供的基础 service map。

{{< figure src="/images/posts/cncf/133-automate-service-mesh-observability-with-kuma/02-tracing.svg"
    caption="Traffic Trace 链路：TrafficTrace 按 kuma.io/service 选中数据面后，Envoy sidecar 以 Zipkin v2 格式把 span 推到 jaeger-collector，再由 Jaeger UI 查询展示。" >}}

## 用 Kuma 自动化服务网格可观测性

无论你有几个服务还是几千个服务，用 Kuma 自动化服务网格可观测性的流程都是一样的。

我们把 Kuma 设计在 Envoy 代理之上，面向架构师，用来支撑整个组织里的应用团队。Kuma 支持团队正在运行的各种系统，包括 Kubernetes 或虚拟机。

希望这个教程对你有帮助。可以通过 [Kuma 社区](https://kuma.io/community/)联系我们，或者用下面这些资料进一步了解 Kuma 在连通性上的其他用法：

- [Getting Started With Kuma Service Mesh](https://konghq.com/blog/getting-started-kuma-service-mesh/)
- [Authorizing Microservice APIs With OPA and Kuma](https://konghq.com/blog/authorize-api-opa-kuma)

---

## 总结

- **观测能力是网格策略，不是应用代码**：Traffic Metrics 与 Traffic Trace 都是 `Mesh` / `TrafficTrace` 资源，改一份 YAML 就覆盖网格内全部工作负载，服务数量从几个到几千个走的流程完全一样。
- **顺序不能颠倒**：先 `mutualTLS` 再开 metrics。作者的示范里 mTLS 用内置 CA（`ca-1`），数据面证书 `expiration: 1d`、CA 证书 `10y`、`RSAbits: 2048`，这些值直接决定了轮换频率和爆炸半径。
- **`sampling: 100.0` 只适合演示**：全量采样在生产环境会同时压垮 sidecar 和 collector，实际部署应改成个位数百分比并配合尾部采样。
- **多 zone 要看两套指标**：单机部署只看到本地数据面；多 zone 时 global 与 remote 指标分开，判断控制面瓶颈时要看 CP 那组。
- **容易踩的坑**：用端口转发直接访问应用（作者自己称其为反模式）；以及忘记给命名空间打 sidecar 注入注解，导致 Kong 根本没进网格、指标和链路都缺一段。
