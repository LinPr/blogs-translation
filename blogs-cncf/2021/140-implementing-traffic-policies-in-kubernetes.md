# 在 Kubernetes 中落地流量策略

> 原文标题：Implementing traffic policies in Kubernetes
> 原文链接：https://www.cncf.io/blog/2021/07/29/implementing-traffic-policies-in-kubernetes/
> 发布日期：2021-07-29
> 原文作者：Cody De Arkland

---

## 核心要点

- Kubernetes 默认允许集群内所有 Pod 互相通信，所以「谁能访问谁」必须显式收紧；Kuma 的 `TrafficPermission` 就是干这件事的，声明式一条 YAML 搞定。
- 部署 Kuma 只有三步：`curl -L https://kuma.io/installer.sh | sh -`、进 `kuma-1.1.2/bin`、`./kumactl install control-plane | kubectl apply -f -`。
- `TrafficPermission` 的语义是白名单：只有 `sources` 里列出的服务能访问 `destinations`，其余来源一律拒绝。
- Kuma 与 CNI 标准兼容，可以替换 Calico 等实现的 NetworkPolicy；区别在于 Kuma 还把 service mesh、可观测性、网络策略三者合到一个控制面。
- Kuma 原生接 Prometheus 采集、Grafana 出图，装完就能看到负载均衡与客户端路由的实际行为。
- 生产环境别忘 TLS：文中的 `usePlaintext()` 只是为了示例跑通。

## 导读

这篇回答一个刚接触 Kubernetes 的人最常踩的坑：集群起来之后，怎么安全地把服务暴露给外部，同时又不让内部服务被随意访问。作者的路径是用 Kuma 这个基于 Envoy 的分布式控制面来定义流量策略，把「谁能调谁」写成 YAML，而不是靠记忆去手工维护一堆 NetworkPolicy。读完你会拿到一条可复现的动手流水线——装 Kuma、开端口转发看 GUI、写 TrafficPermission 和 HealthCheck、再对照 CNI 兼容性判断该不该替换现有方案。

---

第一次配置 Kubernetes 时，你可能会遇到一个网络难题：怎样安全地把集群开放给外部客户端。默认情况下，集群内的 Pod 可以与所有其它 Pod 和 Service 通信。凡是不在这个组里的访问，都应该被限制掉。

本文会仔细看看如何用 [Kuma](https://kuma.io/) 引入一套监控与观测 Kubernetes 流量的流程。Kuma 是一个现代的分布式控制面，内置了 Envoy Proxy 集成。

## 搭建 Kuma 服务网格

以独立容器形式运行的应用栈需要彼此通信，也需要和外部客户端通信。要把支撑这类平台的所有需求——包括安全、路由、负载均衡——协调起来，**服务网格（service mesh）** 这个概念就出现了。服务网格的目标是为网络上的任何服务提供统一管理。因此，虽然 Ingress Controller 处理的是入站流量的行为，服务网格负责的是网络的*全部*方面，比如网络的监控与配置。

Kuma 就是服务网格的一个例子。它是一个开源项目，可跨多种环境运行，包括 Kubernetes 和虚拟机，并支持多 zone 部署。Kuma 背后的团队也打造了 [Kong](https://github.com/Kong/kong)——一个流行的、用于简化网络通信的 API 网关。

除了提供细粒度的流量控制能力，Kuma 还提供快速的指标与可观测性分析。把网络访问保护起来只是解决方案的一部分。由于 Kuma 集成了 [Prometheus](https://prometheus.io/) 做原生数据采集、[Grafana](https://grafana.com/) 做图表与数据查看，你能精确看到自己的负载均衡和客户端路由在怎么表现。

安装 Kuma 非常简单。首先下载并运行安装脚本：

```
 curl -L https://kuma.io/installer.sh | sh -
```

然后切到安装目录：

```
cd kuma-1.1.2/bin
```

从这里开始，你可以用多 zone 模式运行 Kuma；如果 Kuma 只在一个 Kubernetes 集群里，也可以用单机模式。下面的命令会以单 zone 配置部署 Kuma，这也是默认配置：

```
./kumactl install control-plane | kubectl apply -f -
```

其它环境请查阅部署文档。

与 Kuma 交互有几种方式。

- 只读：通过它的 GUI
- 写/编辑：用 `kubectl`
- API（注意在 Kubernetes 部署中 API 也是只读的，通过 `kubectl` 交互才是正确做法。）

要访问 GUI，首先需要把 API Service 的端口转发出来：

```
$ kubectl port-forward svc/kuma-control-plane -n kuma-system 5681:5681
```

之后就可以访问 http://127.0.0.1:5681/gui 。

## CNI 兼容性

继续之前，有个配置上的小点必须先说清楚，它影响很大。

Kubernetes 使用 [容器网络接口（CNI）标准](https://github.com/containernetworking/cni) 来配置容器的网络。这意味着无论你怎么设计一个兼容 CNI 的工具，它都应该能依赖同一套协议。Kubernetes 提供了 API，Ingress Controller 可以用它来设置和管理网络策略。出于企业级安全和易用性的需求，一批基于 CNI 的项目涌现出来，[Calico](https://www.projectcalico.org/) 就是其中之一。

取决于你的需求，选择一个更可定制的服务网格（比如 Kuma）有助于达成特定目标。举例来说，Calico 虽然遵循 Kubernetes 提供的 [Network Policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/)，但它设置流量规则的格式比 Kuma 更晦涩。Kuma 提供了一套配置[网络](https://kuma.io/policies/)策略的方式，与 Kubernetes 提供的一等 API 并行工作。Kuma 同时兼容 CNI 也就不奇怪了——这意味着你可以轻松地把 Calico（或任何使用基于 CNI 协议的项目）定义的网络策略换成 Kuma 的流量规则。这类项目之间的主要差异归根到底是功能。比如 Kuma 可以同时充当服务网格、可观测性平台*和*网络策略管理器。其它项目可能有不同的优先级，而保证它们能正确互通是开发者的责任。

> 💡 **译注**：NetworkPolicy 只是 Kubernetes 的一个 API 对象，真正执行规则的是 CNI 插件（Calico、Cilium 等）。Kuma 的 `TrafficPermission` 走的是另一条路——它把规则下发给 Envoy sidecar，由 sidecar 在 L7/L4 上拦截。两者并不冲突，但生效层次不同：CNI 在主机网络层丢包，sidecar 在应用连接上拒绝，所以排障时看到的现象（TCP 超时 vs. 连接被 reset）是不一样的。

## 用 Kuma 在 Kubernetes 中设计流量策略

Kuma 在 Kubernetes 上跑起来之后，我们来看看如何建立流量规则来管理入站访问。

设想这样一个场景：一个电商平台依赖两个互相通信的微服务来满足业务需求，我们称它们为 backend1 和 backend2。第三个微服务充当公共 API，任何进入这个服务的请求都会在内部去查询另外两个。我们希望把这个 API 暴露给公众，但让另外两个微服务与外部网络隔离。

纯 Ingress 的做法是配一个 [Network Policy](https://kubernetes.io/docs/concepts/services-networking/network-policies/)。但 Kuma 用一个易读的 YAML DSL 大幅简化了这个过程。你可以定义 Traffic Permission 策略，明确指定哪些来源可以访问哪些特定的目标服务。

```
cat <<EOF | kumactl apply -f - 
type: TrafficPermission
name: api-to-backends
mesh: default
sources:
  - match:
      service: 'publicAPI'
destinations:
  - match:
      service: 'backend1'
  - match:
      service: 'backend2'
EOF
```

在这个 manifest 里，Traffic Permission 策略给了前端向后台发送流量的权限。任何其它来源都会被该策略拒绝。

下图是这条策略生效后的放行路径：

{{< figure src="/images/posts/cncf/140-implementing-traffic-policies-in-kubernetes/01-traffic-permission.svg" caption="TrafficPermission 是一条白名单：external → publicAPI 由 Ingress 放行，publicAPI → backend1/backend2 由 mesh 内的策略放行，其余来源被 Envoy sidecar 拒绝。" >}}

Traffic Permission 只是 Kuma 提供的策略之一。除此之外，你还可以设置 Health Check 策略来跟踪每个数据面代理的健康状态。它同样使用熟悉的 source / destination 匹配：

```
cat <<EOF | kumactl apply -f -
apiVersion: kuma.io/v1alpha1
kind: HealthCheck
mesh: default
metadata:
  name: web-to-backend-check
spec:
  sources:
  - match:
      service: 'publicAPI'
  destinations:
  - match:
      service: 'backend1'
  - match:
      service: 'backend2'
  conf:
    interval: 10s
    timeout: 2s
    unhealthyThreshold: 3
    healthyThreshold: 1
    tcp:
      send: Zm9v
      receive:
      - YmFy
      - YmF6
EOF
```

## 一个控制面搞定安全、可观测性与路由

任何服务网格的目标都是提供一个单一位置，用来配置整个集群中网络的行为。服务网格可以简化跨异构服务的大量通信。通常更严格（而非对任何连接都开放）的网络安全是更好的选择。用 Kuma 实施零信任（zero-trust）安全策略是一等特性，而不是事后补丁。

如果你想了解更多关于正确配置访问权限的内容，可以看看 [Kubernetes 关于访问控制的文档](https://kubernetes.io/docs/concepts/security/controlling-access/) 或 [Pod 安全最佳实践](https://kubernetes.io/docs/concepts/security/pod-security-standards/)。Kuma 的安全访问模式也提供了一些关于如何定义常见网络策略的指引。

希望这些关于 Kubernetes 流量策略的内容对你有帮助。可以通过 [Kuma 社区](https://kuma.io/community/) 联系我们，或用下面这些资源进一步了解如何用 Kuma 满足你的连通性需求：

- [Getting Started With Kuma Service Mesh](https://konghq.com/blog/getting-started-kuma-service-mesh/)
- [Authorizing Microservice APIs With OPA and Kuma](https://konghq.com/blog/authorize-api-opa-kuma)
- [Automate Service Mesh Observability With Kuma](https://konghq.com/blog/service-mesh-observability)

---

## 总结

- **先想清楚「暴露面」再动手**：Kubernetes 默认全通，Ingress 只管入站，东西向流量得靠 NetworkPolicy、CNI 或 service mesh 策略单独收紧。
- **Kuma 的价值是收敛入口**：`TrafficPermission`（谁能调谁）、`HealthCheck`（数据面健康）、Traffic Metrics / Trace（可观测性）都在同一个控制面、同一套 `kumactl apply` 里，比散落的 NetworkPolicy 好审计。
- **策略是白名单语义**：`sources` 没列到的一律拒绝，别指望「只列要禁的」——那样一旦漏写就等于放行。
- **CNI 与 mesh 不是二选一**：Kuma 兼容 CNI，可以逐步替换 Calico 的规则；但要意识到两者拦截层次不同，排障现象也不同。
- **TLS 别照抄示例**：文中 `usePlaintext()` 是为了让示例能跑，生产环境必须在 channel 里配置 TLS，同时确保 mesh 的 `mtls` 已启用，否则策略的身份校验基础不成立。
- 一句话：把「谁能访问谁」从口头约定变成可 review 的 YAML，这才是流量策略真正的收益。
