# 理解 Kubernetes Gateway API：一种现代化的流量管理方式

> 原文标题：Understanding Kubernetes Gateway API: A Modern Approach to Traffic Management
> 原文链接：https://www.cncf.io/blog/2025/05/02/understanding-kubernetes-gateway-api-a-modern-approach-to-traffic-management/
> 发布日期：2025-05-02

---

## 核心要点

- Gateway API 由 SIG-NETWORK 制定，用 **GatewayClass / Gateway / HTTPRoute** 三类资源替代 Ingress 的「单资源 + 注解」模型，把配置按角色（基础设施方、集群运维、应用开发者）切开。
- Ingress 的三个硬伤：只覆盖 HTTP/HTTPS（L7）、高级能力靠各控制器私有的 annotation、TLS 与证书管理不自带——Gateway API 逐条对应。
- 协议面从 HTTP/HTTPS 扩到 gRPC、HTTP/2、WebSocket 乃至 TCP/UDP，权重切分（流量分割）进入标准资源而非注解。
- Kubernetes 本身**不带**默认实现：必须自行安装 CRD，并从 Istio、Envoy Gateway、Kong 等实现中部署一个 Gateway Controller。
- 三层资源的引用链是 `GatewayClass ← Gateway(gatewayClassName) ← HTTPRoute(parentRefs) → backendRefs`，一次 Gateway 可被多个应用的 Route 共享。

## 导读

Ingress 能用，但用久了会发现它把责任推给了控制器：限流、权重、超时、TLS，全靠各家自己的 annotation，换个控制器就得重写一遍。Gateway API 的思路是把这些语义收进标准 CRD，并且让「谁负责哪一层」在资源模型里显式表达出来。这篇文章从 Kubernetes 的网络基础（Service、LoadBalancer、Ingress）讲到 Gateway API 的三层结构，再给出一套可跟着敲的七步实验。读完之后你应该能判断两件事：自己的集群该不该现在迁到 Gateway API，以及迁过去之后 CRD 从哪来、控制器选哪个。

---

在 Kubernetes 中做流量管理可能相当复杂，尤其当现代应用由前端、API、后端等多个服务组成，并分散在混合云与多云环境中时。随着这类环境不断扩大，确保服务之间的通信安全、高效且可靠，变得越来越困难。

传统做法往往是把若干工具拼起来：用 Ingress 做路由、用 NGINX 做负载均衡、用 NetworkPolicy 做安全。这套组合虽然有效，但这种碎片化的搭建方式会带来运维上的挑战——需要管理多套配置、保证工具之间的一致性、在动态环境中扩缩容，还要维持统一的安全策略。这些复杂性会拖慢部署，也让团队更难适应快节奏微服务环境对可扩展性与可靠性的要求。

Kubernetes Gateway API 通过引入一套标准化的、Kubernetes 原生的流量管理框架来应对这些挑战。它的设计目标是扩展并改进 Ingress，支持高级路由、健壮的负载均衡、更强的安全性与多租户能力，并且全部基于 Kubernetes 的声明式配置。这种统一的方式简化了流量管理，让团队能够轻松扩展应用，同时保持运维效率与安全性。

## Kubernetes 中的网络

当你在 Kubernetes 中部署应用时，它们运行在一个由多个节点组成的集群里。这些节点可以是虚拟机，也可以是裸金属服务器，Kubernetes 通过 Pod 把你的应用分布到这些节点上。Pod 是 Kubernetes 中最小的可部署单元，它会根据扩缩容、副本数与资源可用性等因素在节点之间迁移。

为了把用户连接到你的应用，Kubernetes 依赖 Service。Service 充当应用 Pod 与网络之间的桥梁。针对不同的使用场景，有不同类型的 Service：

- **ClusterIP**：默认类型，提供一个内部 IP，使应用只能在集群内部访问。
- **NodePort**：在每个节点的 IP 上以静态端口暴露 Service，允许有限的外部访问。
- **LoadBalancer**：分配一个外部 IP 地址，使 Service 可以从集群外部访问。

对于需要外部访问的应用，LoadBalancer 类型的 Service 是常见选择。然而，为每个应用单独配一个负载均衡器并不具备良好的扩展性：随着服务数量增长，它会变得昂贵、浪费且难以管理。

为了解决这个问题，Kubernetes 引入了 Ingress 的概念。Ingress 充当集中的入口点，根据 URL 路径或主机名等规则把入站流量路由到正确的 Service。例如，发往 `my-site.com/bills` 的流量可以被路由到计费服务。这就消除了为每个服务都配一个负载均衡器的需要，是更高效的方案。

不过，Ingress 只是一组规则，它需要一个 Ingress Controller（例如 NGINX 或 Traefik）来处理流量并执行这些规则。虽然 Ingress 简化了 Kubernetes 中的网络，它自身也带来了一系列限制。

## Kubernetes Ingress 的局限

既然你已经理解了流量如何通过 LoadBalancer 与 Ingress 进入 Kubernetes 应用，接下来我们深入看看 Ingress 的局限。

尽管 Ingress 简化了 Kubernetes 中的应用网络，它确实存在一些限制，使其在现代复杂场景中效果打折：

1. **协议限制**：标准 Ingress 只为 HTTP/HTTPS 流量（第 7 层）设计。如果你的应用使用 TCP 或 UDP（第 4 层）等其他协议，单靠 Ingress 无法处理，你需要额外的工具，或者把它们与 Kubernetes Service 结合起来才能启用 TCP/UDP 协议。
2. **缺乏标准化**：负载均衡、流量路由这类高级能力并不属于标准 Ingress 规范，而是取决于你用的具体 Ingress Controller，比如 NGINX 或 Traefik。每个控制器都有自己的配置方式，往往需要 annotation 或自定义设置。这种缺乏标准化的状况很令人头疼，尤其是在管理多个集群或想更换控制器的时候。
3. **可扩展性有限**：SSL/TLS 终止、证书管理，或与 Cert-Manager 之类的工具集成，这些能力并非由 Ingress 本身原生处理，而是依赖 Ingress Controller，支持程度参差不齐。这使得在跨集群或多云场景中保证一致性变得困难。若需要更高级的功能——比如无需额外配置或工具就原生处理 SSL/TLS——可以引入 Istio 这类服务网格。服务网格通过内置支持 SSL 终止、流量加密等能力，扩展了 Kubernetes 的功能。

这些限制使标准 Ingress 不太适合复杂或大规模应用，尤其在需要应对多种协议或高级流量控制需求时。Kubernetes 社区意识到这些问题，于是开发了 Gateway API——一个更灵活、更可扩展的解决方案，用来填补 Ingress 模型的空缺。

## 什么是 Gateway API

Kubernetes Gateway API 是一份规范，它标准化了 Kubernetes 集群内流量路由的管理方式。它由 Kubernetes 的 [SIG-NETWORK 小组](https://github.com/kubernetes/community/tree/master/sig-network)创建，作为 Ingress API 诸多局限的一个更灵活、更强大的替代方案。Gateway API 让入口、负载均衡、服务发现与流量路由这些事情更容易处理，并且能与 Service、Endpoints 等 Kubernetes 原生资源良好集成。虽然 Kubernetes 本身没有提供默认实现，但已有多个流行的[开源与商业实现](https://gateway-api.sigs.k8s.io/implementations/)支持 Gateway API，例如 Istio 与 Envoy Gateway。

**Gateway API** 由三个主要组件构成：

1. **GatewayClass**：可以把它理解为搭建 Gateway 的模板或蓝图。它定义了一组共享同一配置的 Gateway，并由遵循该类规范的控制器来管理。
2. **Gateway**：流量处理实际发生的地方。Gateway 就像集群的入口点——比如一个云负载均衡器——它根据你的配置把入站流量导向合适的目的地。
3. **HTTPRoute**：在这里设置 HTTP 流量的路由规则。它根据 URL 路径、header 或 host 等条件，把流量从 Gateway 映射到你的后端服务，例如运行在 Kubernetes Pod 中的那些服务。

这些组件结合起来，为 Kubernetes 环境中的流量流转与路由提供了结构化且灵活的管理方式。

下图是一次外部请求穿过这三类资源的完整路径：

{{< figure src="/images/posts/cncf/1202-understanding-kubernetes-gateway-api-a-modern-approach-to-traffic-management/01-request-path.svg"
    caption="客户端连到 Gateway 的 listener，HTTPRoute 用 host/path 匹配把请求指向后端 Service，再由 Service 通过 selector 落到具体 Pod。Gateway 与 HTTPRoute 之间是引用关系（parentRefs），可以把它们当作「入口」与「入口上的规则」两件事。" >}}

## Gateway API 如何工作

到目前为止，我们讲了 Kubernetes Gateway API 是什么、为什么需要它，以及它的关键组件。现在深入看它如何工作，让你对其功能有更清晰的理解。

以下是对每个组件及其工作方式的逻辑拆解：

### Gateway Controller

与 Ingress Controller 类似，Gateway Controller 是管理所有 Gateway 资源的中心组件。它负责确保 Gateway 资源中定义的配置被正确实现。Gateway Controller 监听 Gateway、GatewayClass 与 Route 对象的变化，然后相应地更新网络配置，按定义处理入站流量。这使得 Kubernetes 集群能够对路由配置的变化做出反应，并高效地管理流量。

### GatewayClass

GatewayClass 定义了你集群中 Gateway 的行为与配置。把它看作 Gateway 资源的模板或蓝图。它指明了由哪个控制器来管理 Gateway（可以是 Istio 这样的开源方案，也可以是自定义实现）。GatewayClass 还包含 IP 池、资源限制之类的配置。基础设施提供方负责定义与管理 GatewayClass。

下面是一个 GatewayClass 的示例代码：

```
apiVersion: gateway.networking.k8s.io/v1
kind: GatewayClass
metadata:
  name: example-gatewayclass
spec:
  controller: example.com/gateway-controller
```

这定义了一个名为 `example-gatewayclass` 的 GatewayClass，并指定了负责管理这个 Gateway 的控制器（`example.com/gateway-controller`）。

### Gateway

GatewayClass 定义好之后，你就可以基于它创建 Gateway 对象了。Gateway 对象是基于某个具体 GatewayClass 创建的。它定义了流量如何进入集群，以及哪些 listener 会处理流量（例如 HTTP、HTTPS）。单个 Gateway 可以处理多个应用的流量，这些应用可以共享同一个 Gateway，同时各自保留自己的路由规则。

下面是一个 Gateway 的示例代码：

```
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: example-gateway
spec:
  gatewayClassName: example-gatewayclass
  listeners:
    - name: http
      port: 80
      protocol: HTTP
```

这定义了一个名为 `example-gateway` 的 Gateway，它使用此前创建的 `example-gatewayclass`，在 80 端口上以 HTTP 协议监听并处理入站流量。

### HTTPRoute

设置好 Gateway 之后，你定义 HTTPRoute（或其他路由类型，如 TCPRoute）来指明流量应如何转发到集群中的服务。HTTPRoute 对象定义 HTTP 流量的路由规则，例如匹配路径、header 或其他 HTTP 属性。HTTPRoute 对象本质上是一组指令，告诉 Gateway 应如何把入站流量导向 Kubernetes 集群中特定的应用或服务。

下面是一个 HTTPRoute 的配置示例：

```
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: example-httproute
spec:
  hosts:
    - "example.com"
  rules:
    - matches:
        - path:
            type: Prefix
            value: /app
      forwardTo:
        - serviceName: app-service
          port: 80
```

这定义了一个名为 `example-httproute` 的 HTTPRoute，它监听发往 `example.com` 的请求，并把路径为 `/app` 的请求转发到 80 端口上的 `app-service`。

> 💡 **译注**：上面这段 YAML 是原文的写法，在当前的 Gateway API 规范里并不成立——HTTPRoute 的 `rules` 下使用 `backendRefs` 而非 `forwardTo`，后端引用也是按 `name` / `port` 描述，而不是 `serviceName`。之所以要留意这点：Gateway API 的 CRD 会做严格的 schema 校验，字段名打错会被 API Server 直接拒绝，而不是像某些控制器的 annotation 那样被静默忽略。所以抄示例时要对一下 `kubectl explain httproute.spec.rules`。本文后半段的实战步骤用的就是正确的 `backendRefs`。

这些组件协同工作，让 Kubernetes 中的流量路由管理变得更简单。它们让团队对网络流量的走向与安全的处理方式拥有更多控制权。系统的设计使得基础设施提供方、集群运维、应用开发者等不同团队可以顺畅协作，而不会互相干扰彼此的工作。

下图把三层资源与三类角色的对应关系画出来：

{{< figure src="/images/posts/cncf/1202-understanding-kubernetes-gateway-api-a-modern-approach-to-traffic-management/02-roles.svg"
    caption="GatewayClass 由基础设施提供方定义（集群级、长期复用），Gateway 由集群运维创建（真实入口），HTTPRoute 由应用开发者编写（路由规则）。这正是 Ingress 时代被 annotation 混在一起的三件事。" >}}

## 安装与使用 Gateway API

到这里，Gateway API 的必要性应该很清楚了。接下来我们看看如何在自己的集群中安装 Gateway API，并有效地用它管理流量。

### 前置条件

要跟着本教程操作，你需要一个至少有两个节点的 Kubernetes 集群。你可以用 [minikube](https://minikube.sigs.k8s.io/docs/start/?arch=%2Flinux%2Fx86-64%2Fstable%2Fbinary+download) 创建一个，也可以使用下面这些 Kubernetes playground：

- [Killercoda](https://killercoda.com/)
- [Play with Kubernetes](https://labs.play-with-k8s.com/)

在本教程中，我们会安装 Kubernetes Gateway API，并用它在电商应用的前端与后端之间做流量路由。读完之后，你将理解如何为高效的流量管理配置 GatewayClass、Gateway 与 HTTPRoute。

### 步骤 1：安装 Gateway API CRD

首先，在集群中安装 Gateway API 的自定义资源定义（CRD）：

```
kubectl apply -f https://github.com/kubernetes-sigs/gateway-api/releases/latest/download/standard-install.yaml
```

验证安装：

```
kubectl get crds | grep gateway
```

### 步骤 2：部署 Gateway Controller

Gateway API 并不自带控制器。你可以使用已有的实现，例如 Istio、Kong 或 Envoy Gateway。例如，安装 Istio Gateway Controller 可以运行：

```
istioctl install --set profile=default
kubectl apply -f https://github.com/istio/istio/releases/latest/download/gateway.yaml
```

### 步骤 3：定义 GatewayClass

GatewayClass 定义网关应如何表现，类似于 IngressClass。

```
apiVersion: gateway.networking.k8s.io/v1
kind: GatewayClass
metadata:
  name: my-gateway-class
spec:
  controllerName: istio.io/gateway-controller
```

应用它：

```
kubectl apply -f gatewayclass.yaml
```

### 步骤 4：创建 Gateway

Gateway 是处理流量时实际的网络入口点。

```
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: ecommerce-gateway
spec:
  gatewayClassName: my-gateway-class
  listeners:
  - name: http
    protocol: HTTP
    port: 80
```

应用它：

```
kubectl apply -f gateway.yaml
```

### 步骤 5：定义 HTTP 路由

Route 定义了入站请求如何被转发到后端服务。

```
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: frontend-to-backend
spec:
  parentRefs:
  - name: ecommerce-gateway
  rules:
  - matches:
    - path:
        type: Prefix
        value: "/api"
    backendRefs:
    - name: backend-service
      port: 8080
```

应用它：

```
kubectl apply -f httproute.yaml
```

### 步骤 6：部署前端与后端服务

为简单起见，部署一个基础的前端与后端。

前端 Service：

```
apiVersion: v1
kind: Service
metadata:
  name: frontend-service
spec:
  selector:
    app: frontend
  ports:
    - protocol: TCP
      port: 80
      targetPort: 3000
```

后端 Service：

```
apiVersion: v1
kind: Service
metadata:
  name: backend-service
spec:
  selector:
    app: backend
  ports:
    - protocol: TCP
      port: 8080
      targetPort: 8080
```

应用这两个文件：

```
kubectl apply -f frontend-service.yaml
kubectl apply -f backend-service.yaml
```

### 步骤 7：测试这套配置

获取 Gateway 的外部 IP：

```
kubectl get gateway ecommerce-gateway
```

发送请求：

```
curl http://<GATEWAY-IP>/api
```

如果一切配置正确，请求应该会被路由到后端服务。

## Gateway API 与 Kubernetes Ingress 对比

现在我们已经清楚 Gateway API 如何工作，接下来看看 Gateway API 与 Kubernetes Ingress 之间的关键差异——两者都用于 Kubernetes 中的流量管理。

| 特性 | Gateway API | Ingress |
| --- | --- | --- |
| **协议支持** | 支持 gRPC、HTTP/2、WebSocket 等更多协议，可实现复杂的流量管理。 | 主要支持 HTTP 与 HTTPS 流量。 |
| **路由复杂度** | 允许复杂路由，包括按权重切分流量，以及针对不同服务与协议的高级规则。 | 支持针对 HTTP/HTTPS 流量的基础路由规则。 |
| **管理便利性** | 集群运维可以轻松创建与管理多个 Gateway Class、部署新网关，并在投产前测试配置。 | Ingress 更简单，但缺少管理多个网关或复杂配置的高级能力。 |
| **可扩展性** | 更易扩展，可以定义新协议与路由规则，适合复杂网络场景。 | 扩展性有限，主要聚焦于基于 HTTP 的用例。 |
| **适用场景** | 适合管理复杂网络场景与需求多样的多个服务。 | 最适合只需基础 HTTP/HTTPS 路由的简单应用。 |

## 结语

总结一下，与传统的 Ingress 相比，Gateway API 提供了一种更灵活、更可扩展的 Kubernetes 流量管理方式。借助 GatewayClass、Gateway、HTTPRoute 这些新资源，它让团队对路由、安全与基础设施拥有更强的控制力。其面向角色的设计使不同团队之间的协作成为可能，在定义网络策略与处理复杂流量场景时提供更大的灵活性。此外，凭借对多种协议的支持以及按权重路由等高级能力，Gateway API 是应对现代 Kubernetes 环境中流量管理的有力工具。

---

## 总结

- **本质是一次「语义收进标准」**：Ingress 把高级能力交给控制器的 annotation，Gateway API 把它们变成有 schema 约束的 CRD——可校验、可移植，换实现时不用重写路由。
- **角色分离是最大收益**：GatewayClass（基础设施方）、Gateway（集群运维）、HTTPRoute（应用开发者）三层各归其主，RBAC 也能按层收窄，避免「谁能改网关谁就能劫持全集群流量」。
- **必须自带控制器**：装完 CRD 只是拿到 API 类型，真正干活的是 Istio、Envoy Gateway、Kong 之类的实现；不同实现覆盖的 Route 类型并不一致，选型前要查实现列表里的扩展支持。
- **典型迁移路径**：先把边缘入口从 Ingress 迁到 Gateway + HTTPRoute，验证 L7 行为一致；再逐步把权重切分、header 匹配这类原先散落在 annotation 里的逻辑搬进标准资源。
- **容易踩的坑**：`forwardTo` / `serviceName` 是不存在的字段；`parentRefs` 写错名字则 Route 静默不生效（要用 `kubectl get httproute -o yaml` 查 status）；listener 端口与云负载均衡的安全组要一起核对。
- **何时不必急**：只有一两个 HTTP 服务的简单场景，Ingress 仍在维护且生态成熟，引入 Gateway API 只会多一层需要照看的组件。
