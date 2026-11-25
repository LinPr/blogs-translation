# Kuma 服务网格入门指南

> 原文标题：Beginner’s guide to Kuma service mesh
> 原文链接：https://www.cncf.io/blog/2023/08/28/beginners-guide-to-kuma-service-mesh/
> 发布日期：2023-08-28

---

## 核心要点

- Kuma 是 Kong 构建的开源服务网格，覆盖 Kubernetes、VM 与裸金属环境，原生支持多 zone、多集群、多云与多个独立 mesh。
- 架构只有两类角色：控制面 `kuma-cp`（不在请求执行路径上）与数据面 `kuma-dp`（每个服务副本一个 sidecar，内嵌 Envoy）。
- `kuma-cp` 通过 Envoy xDS API 向数据面下发配置；Kubernetes 模式用 API Server 做数据存储，Universal 模式用 PostgreSQL。
- 策略（Policy）是 Kuma 的主要能力载体：mTLS、限流、熔断、路由、故障注入都以 CRD 形式声明，不改应用代码即可生效。
- 内置可观测性栈可用 `kumactl install observability` 一条命令装好，拉起的组件包括 Prometheus、Grafana、Loki、Jaeger 与 Zipkin。
- 从 2.0 起 Kuma 为 `targetref` 策略提供 beta 支持，正在用 `targetref` 逐步替代 `sources`/`destinations`（S&D）风格的策略匹配。

## 导读

服务网格的入门门槛往往不在概念，而在「到底有几个组件、谁在链路上、策略怎么变成代理配置」。这篇文章用 Kuma 走了一遍完整路径：先解释数据面与控制面的分工，再在 minikube 上装控制面、给 sock-shop 注入 sidecar、配置 builtin 网关，然后逐个验证 mTLS、限流、熔断、路由与故障注入这五类策略，最后接上内置的 Prometheus/Grafana/Jaeger 观测栈。读完你能得到一个可以直接复现的最小实验，也能判断 Kuma 相对其它网格的取舍点在哪。

---

服务网格（service mesh）这一概念，是作为对云原生环境、微服务架构与 Kubernetes 日益普及的一种回应而出现的。它的根源可以追溯到应用架构的[三层模型](https://thenewstack.io/history-service-mesh/#:~:text=The%20origins%20of%20the%20service,is%20very%20specialized%20in%20nature.)。Kubernetes 解决了部署层面的挑战，但微服务之间的通信仍然是不可靠性的来源。在高负载下，如果流量路由、负载均衡等没有被优化，应用可能会崩掉。这催生了[服务网格的增长](https://www.solo.io/resources/report/2022-service-mesh-adoption-survey/)。由于既有服务网格[因活动部件太多而难以扩展](https://kuma.io/docs/latest/introduction/how-kuma-works/#kuma-vs-xyz)、难以配置与管理，Kong 构建了一款名为 [Kuma](https://kuma.io/) 的服务网格工具。

这篇博客将讨论[开源服务网格 Kuma](https://www.infracloud.io/blogs/service-mesh-101/#what-is-a-service-mesh)、它的架构，以及它那些易于实施的政策，比如流量控制、指标、熔断等。我们还会讨论 Kuma 如何提供服务层面的更好可观测性。

## 什么是 Kuma？

Kuma 是一款面向 Kubernetes、VM 与裸金属环境的开源[服务网格](https://www.infracloud.io/blogs/service-mesh-101/)。除了水平可扩展性支持，它还提供多 zone、多集群与多云支持。它具备企业级可用性，并如下文图片所示支持多个独立的 mesh，这有助于降低支撑整个组织的运营成本。

[(Kuma 概览)](https://kuma.io/docs/2.2.x/introduction/how-kuma-works/#kuma-vs-xyz)

### Kuma 架构

本节我们将讨论 Kuma 服务网格的高层视图与组件构成。这有助于我们理解如何把应用的服务接入网格。主要有以下两个组件。

- **数据面（data plane）**：为应对网络复杂性并隔离业务逻辑，每个服务都部署一个 sidecar 代理。该代理处理网格中的流量。Kuma 构建在 [Envoy proxy](https://www.envoyproxy.io/) 之上。服务的每个副本都会配置一个数据面代理，用来处理故障问题，同时也为代理、并相应地为其对应的服务分配一个身份。数据面代理（data plane proxy，DPP）主要由两个组件构成：
  - `Dataplane`：这是承载数据面配置的实体。它定义了 [inbounds](https://kuma.io/docs/latest/production/dp-config/dpp/#inbound) 与 [outbounds](https://kuma.io/docs/latest/production/dp-config/dpp/#outbounds)，以及其它 DPP 用来互相查找的 IP 地址。对于基于 Kubernetes 的基础设施，控制面会自动生成 `Dataplane`。在 Universal 部署中，则由[用户定义](https://kuma.io/docs/latest/production/dp-config/dpp-on-universal/) `Dataplane` 实体。
  - `kuma-dp`：这是一个二进制，它会拉起两个子进程：
    - `envoy`：该二进制调用 Envoy，并屏蔽掉代理中那些无需用户操心的复杂性。
    - `core-dns`：它负责解析 Kuma 专用的 DNS 条目。
- **控制面（control plane）**：在生产级部署中，会有大量数据面代理需要管理。你不会希望平台工程师被「在每个数据面代理上更新策略、启用监控与配置」这类手工任务压垮。这正是控制面出场的地方。它负责配置数据面代理并管理流经网格的流量。Kuma 就是控制面，以 `kuma-cp` 二进制形式随网格分发。为了让数据面代理能从控制面接收配置，`kuma-cp` 实现了 [Envoy xDS APIs](https://www.envoyproxy.io/docs/envoy/latest/api-docs/xds_protocol)。Kuma 提供了 CLI 工具 `kumactl` 来与控制面交互。Kuma 会根据基础设施模型维护一个数据存储。

[(Kuma 架构)](https://kuma.io/docs/2.2.x/introduction/architecture/)

{{< figure src="/images/posts/cncf/498-beginners-guide-to-kuma-service-mesh/01-control-vs-data-plane.svg"
    caption="Kuma 的两类角色：控制面 kuma-cp 只负责下发配置与策略、不承载业务流量；数据面 kuma-dp 以 sidecar 形式处在每个服务副本的请求执行路径上。" >}}

Kuma 同时支持 Universal 与 Kubernetes 原生两种基础设施。接下来我们分别理解这两种基础设施模式下的架构。

- [Kubernetes 模式](https://kuma.io/docs/latest/introduction/architecture/#kubernetes-mode)：Kuma 使用 Kubernetes API Server 作为数据存储来管理策略与配置。在 `kuma-cp` 中启用了 sidecar 注入，以便把服务纳入网格。
- [Universal 模式](https://kuma.io/docs/latest/introduction/architecture/#universal-mode)：Kuma 服务网格可以通过 Kuma API 启用。PostgreSQL 充当控制面的数据存储。

如果用的是 Kubernetes 之外的其他基础设施，请参考 [Kuma 官方文档](https://kuma.io/docs/latest/documentation/configuration/#postgres)。下面我们来理解 Kuma 在 Kubernetes 原生基础设施上如何工作。

## Kuma 服务网格是怎么工作的？

`kuma-dp` 带着 sidecar 代理随每个服务和其副本一起部署。它处在进出该服务的所有请求的执行路径上。相反，`kuma-cp` 只负责配置这些代理，但自己并不位于服务的执行路径上。

[(Kuma 的工作方式)](https://kuma.io/docs/latest/introduction/architecture/)

Kuma 控制面首先通过 [kumactl CLI 工具](https://kuma.io/docs/latest/production/#kumactl)完成搭建。Kuma 支持两种[部署拓扑](https://kuma.io/docs/latest/production/#deployment-topologies)：standalone 与 multizone，或两者的混合。因此，你可以根据自己采用的拓扑，用 `kumactl` 创建控制面。

控制面部署中运行着 `kuma-cp` 可执行文件。控制面启动并运行后，可以通过更新命名空间，在所有 Kubernetes 资源上启用 `kuma-injector`。一旦命名空间被更新、应用开始部署，Kuma 就会初始化 Pod。

在每个 Pod 初始化期间，`kuma-init` 会设定默认的[透明代理](https://kuma.io/docs/latest/production/dp-config/transparent-proxying/)，只允许流量经由预定义端口的代理通过。该 `kuma-init` 容器在成功执行后以 `Exit Code 0` 退出。

Kuma 还提供了一个名为 [Kuma CNI 插件](https://kuma.io/docs/latest/production/dp-config/cni/)的插件，可以手动配置以启用代理。本篇博客中我们使用默认的 `kuma-init` 完成设置。下面是一段展示 carts 服务的 `kuma-init` 容器成功执行的输出。你只需 describe 该 Pod 即可查看 init 容器的详情。

预 sidecar 初始化完成后，应用与 `kuma-sidecar` 容器就会起来。`kuma-dp` 可执行文件运行在每个服务的 sidecar 上。`kuma-dp` 初始化 `envoy` 二进制，由它把数据面与控制面连接起来。随后控制面把实时配置与策略提供给数据面。

[数据面代理](https://kuma.io/docs/latest/production/dp-config/dpp/)的任务，是在网络中的服务间通信上强制执行这些配置。由此，所有连接性、安全与路由活动都由代理轻松处理。为了安全地允许外部流量进入网格，Kuma 提供了为网络流量代理启用网关的能力。你可以参考 [Kuma Gateway](https://kuma.io/docs/latest/explore/gateway/) 的配置。

## 如何用 Kuma 实现服务网格？

我们来看看如何为运行在 Kubernetes 集群上的微服务应用启用服务网格，并理解其各项特性的收益。

### 前置条件

- Kubernetes 集群：我们使用 Minikube
- 基于微服务的应用：sock shop

为确保你的应用没有兼容性问题，可以参考 [Kuma 的要求](https://kuma.io/docs/latest/introduction/kuma-requirements/)。

### 如何搭建 Kuma？

为搭建控制面与数据面，Kuma 提供了一个[演示应用](https://kuma.io/docs/latest/quickstart/kubernetes/)供你使用。以下是部署步骤概览：

- 根据你的基础设施选择部署拓扑：standalone 或 multizone。我们使用 standalone 部署拓扑。
- [安装](https://kuma.io/docs/latest/production/install-kumactl/) kumactl。请注意我们写这篇博客时，Kuma 的最新版本是 2.2.x。
- 用 kumactl 安装控制面。当使用 kumactl 时没有传入拓扑模式，Kuma 会默认以 [standalone](https://kuma.io/docs/latest/production/cp-deployment/stand-alone/) 模式启动。对于 [multizone 部署](https://kuma.io/docs/latest/production/cp-deployment/multi-zone/)，设置 `--mode=global`。
- 通过给应用的 Pod 或命名空间加上标签 `kuma.io/sidecar-injection: enabled` 来[启用自动 sidecar 注入](https://kuma.io/docs/latest/production/dp-config/dpp-on-kubernetes/)，以[配置数据面代理](https://kuma.io/docs/latest/production/dp-config/dpp-on-kubernetes/)。先应用命名空间的变更，再应用该命名空间内的其它所有 manifest，以启动初始化。

至此，Kuma 服务网格就配置好了；此后在该集群命名空间中部署的任何新资源都会被自动注入 sidecar。让我们用 sock shop 应用来验证这一点。

### 部署 Sock Shop

使用以下命令克隆仓库：

```
git clone https://github.com/microservices-demo/microservices-demo
```

通过给命名空间 manifest 加标签来启用自动 sidecar 注入。

```
cat deploy/kubernetes/manifests/00-sock-shop-ns.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: sock-shop
  labels:
    kuma.io/sidecar-injection: enabled
```

使用 `kumactl` 为 standalone 部署拓扑创建控制面。

```
kumactl install control-plane | kubectl apply -f -
```

先创建命名空间，然后部署应用。

```
kubectl create -f deploy/kubernetes/manifests/00-sock-shop-ns.yaml -f deploy/kubernetes/manifests
```

验证部署

```
$ kubectl get pods -A
NAMESPACE     NAME                                  READY   STATUS    RESTARTS      AGE
kube-system   coredns-565d847f94-57xkh              1/1     Running   1 (42m ago)   24h
kube-system   etcd-minikube                         1/1     Running   1 (42m ago)   24h
kube-system   kube-apiserver-minikube               1/1     Running   1 (42m ago)   24h
kube-system   kube-controller-manager-minikube      1/1     Running   1 (42m ago)   24h
kube-system   kube-proxy-j4rhb                      1/1     Running   1 (42m ago)   24h
kube-system   kube-scheduler-minikube               1/1     Running   1 (42m ago)   24h
kube-system   storage-provisioner                   1/1     Running   2 (41m ago)   24h
kuma-system   kuma-control-plane-67dd5d9496-d8jxw   1/1     Running   0               19m
sock-shop     carts-78d7c69cb8-d6872                2/2     Running   0               9m40s
sock-shop     carts-db-66c4569f54-pk5k9             2/2     Running   0               9m40s
sock-shop     catalogue-7dc9464f59-tdgkj            2/2     Running   0               9m40s
sock-shop     catalogue-db-669d5dbf48-m966d         2/2     Running   0               9m40s
sock-shop     front-end-7d89d49d6b-8kpsp            2/2     Running   0               9m40s
sock-shop     orders-6697b9d66d-htfqq               2/2     Running   0               9m40s
sock-shop     orders-db-7fd77d9556-swl5b            2/2     Running   0               9m40s
sock-shop     payment-ff86cd6f8-zxgxc               2/2     Running   0               9m40s
sock-shop     queue-master-747c9f9cf9-mr7cp         2/2     Running   0               9m40s
sock-shop     rabbitmq-6c7dfd98f6-5ptmp             3/3     Running   0               9m40s
sock-shop     session-db-6747f74f56-pr5mm           2/2     Running   0               9m40s
sock-shop     shipping-74586cc59d-td7cp             2/2     Running   0               9m40s
sock-shop     user-5b695f9cbd-tl8s5                 2/2     Running   0               9m40s
sock-shop     user-db-bcc86b99d-wr5c6               2/2     Running   0               9m40s
```

漂亮！应用部署成功了。我们能看到两个新的命名空间。

kuma-system：Kuma 控制面 Pod 运行在这个命名空间中。

sock-shop：应用的 Pod 在这个命名空间中，每个有 2 或 3 个容器。启用自动 sidecar 注入后，Kuma 会在每个 Pod 中创建一个 sidecar 容器。

验证应用。为确认应用是否在运行，我们用提供的 IP 地址访问 front-end 服务。对 minikube，我们会用 minikube tunnel 来让应用可被访问。用以下命令获取 URL。

```
$ minikube service list | grep front-end
| sock-shop   | front-end          |           80 | http://192.168.58.2:30001 |
```

现在访问给出的 URL：http://192.168.58.2:30001

验证服务网格。Kuma 提供了一个 GUI，便于查看 Kuma 资源。要访问该 GUI，我们需要先对 API 服务做端口转发：

```
kubectl port-forward svc/kuma-control-plane -n kuma-system 5681:5681
```

然后访问 http://127.0.0.1:5681/gui

如果点击 Policies，我们会看到 Kuma 已经默认启用了 CircuitBreaker、TrafficPermissions、TrafficRoute、Timeout 与 Retry 等策略。我们可以查看每个服务的数据面代理、其状态以及已启用的策略。目前我们看到没有设置默认网关，所以 gateway 数量为 0。在接下来的小节里，我们将探索 Kuma 的一些特性，它们有助于让应用更健壮，并借助 Kuma Gateway 在网格入口处启用安全能力。

## Kuma Gateway

对于需要从外部网络接收流量的服务，Kuma Gateway 会把这些请求在网格内部路由，让服务通过代理接受它。为此，Kuma 一旦完成配置就会启动一个专用于网关的 Pod。Kuma 支持两种网关类型：

- delegated：允许用户使用任何已有的网关，例如 Kong。
- builtin：需要配置 DPP 暴露外部监听器，把流量引入网格内部。

你可以在文档中了解 [delegated 与 builtin 的对比](https://kuma.io/docs/latest/explore/gateway/)。

接下来我们将创建并配置 builtin 类型的网关，它监听来自网格外部的流量并转发到 sock-shop 的 front-end。我们需要设置以下三样东西：

`MeshGatewayInstance`：Kuma 内置了 `MeshGatewayInstance` 类型，用于管理并部署处理网关流量的代理。配置如下：

```
apiVersion: kuma.io/v1alpha1
kind: MeshGatewayInstance
metadata:
  name: sock-shop-gateway
  namespace: sock-shop
spec:
  replicas: 1
  serviceType: LoadBalancer
  tags:
    kuma.io/service: sock-shop_gateway
```

在这个配置中，我们定义了要创建指定类型的一个实例，1 个副本、负载均衡类型。实例配置好后，我们需要为网关启用监听器。

**`MeshGateway`**：它帮助我们配置监听器。配置如下：

```
apiVersion: kuma.io/v1alpha1
kind: MeshGateway
mesh: default
metadata:
  name: sock-shop
spec:
  conf:
    listeners:
    - port: 80
      protocol: HTTP
  selectors:
  - match:
      kuma.io/service: sock-shop_gateway
```

在这个配置中，我们定义了网关的端口与协议。现在需要定义路由。

**MeshGatewayRoute**：它用来定义目标路由，把来自监听器的入站流量路由到其它服务。

```
apiVersion: kuma.io/v1alpha1
kind: MeshGatewayRoute
mesh: default
metadata:
  name: sock-shop
spec:
  conf:
  http:
    rules:
    - matches:
      - path:
          match: PREFIX
          value: /
      backends:
      - destination:
          kuma.io/service: front-end_sock-shop_svc_80
        weight: 1
  selectors:
  - match:
      kuma.io/service: sock-shop_gateway
```

这里我们把后端目标定义为 front-end 服务，匹配 `/` 前缀。当一条转发规则指定了多个后端时，weight 是此后端将接收的请求比例。我们把它设为 1。同时监听器被设为 sock-shop_gateway，用于识别入站请求。

以上三个配置我们都放在同一个文件里。应用之后，Kuma 会启动并配置一个 builtin 类型的网关，把 `/` 上的入站请求路由到 front-end 服务。

我们继续应用网关配置。

```
$ kubectl apply -f gateway.yaml
meshgateway.kuma.io/sock-shop created
meshgatewayroute.kuma.io/sock-shop created
meshgatewayinstance.kuma.io/sock-shop-gateway created
```

验证 Pod 是否起来：

```
$ kubectl get pods -A | grep gateway
sock-shop     sock-shop-gateway-84f7fb5687-phsvl    1/1     Running   0
```

可以看到 Pod 正在运行。我们获取网关的 IP，以便把外部流量发送到服务：

```
$ minikube service list | grep gateway
| sock-shop   | sock-shop-gateway  | 80/80        | http://192.168.49.2:30526 |
```

最后在浏览器里验证：

应用已经可以经由网关访问。这就是用 Kuma 的内置网关为应用配置网关的简便方式。

{{< figure src="/images/posts/cncf/498-beginners-guide-to-kuma-service-mesh/03-gateway-route.svg"
    caption="builtin 网关的请求链路：MeshGatewayInstance 负责起 pod 并暴露 LoadBalancer，MeshGateway 定义监听端口与协议，MeshGatewayRoute 把前缀匹配的请求转到 front-end 服务的 DPP。" >}}

下一节我们将讨论可以在 Kuma 中启用的策略。Kuma Gateway 在 builtin 网关上[支持部分策略](https://kuma.io/docs/latest/explore/gateway/#policy-support)。

## Kuma 的策略特性

Kuma 提供[策略（policies）](https://kuma.io/docs/2.2.x/policies/introduction/)，它们会与数据面配置合并，生成最终的代理配置。

{{< figure src="/images/posts/cncf/498-beginners-guide-to-kuma-service-mesh/02-policy-to-proxy.svg"
    caption="策略不会直接作用在应用上：kuma-cp 把策略与 Dataplane 实体合并，经 Envoy xDS API 实时推送给 DPP，由代理在服务间通信上强制执行。" >}}

### Mutual TLS

在 Kuma 服务网格中，服务间的通信默认不加密。Mutual TLS 策略有助于为网格内所有服务的流量加密，并为每个数据面分配身份。Kuma 同时支持 [builtin](https://kuma.io/docs/latest/policies/mutual-tls/#usage-of-builtin-ca) 与 [provided](https://kuma.io/docs/latest/policies/mutual-tls/#usage-of-provided-ca) 两种 CA 后端。

启用之前，我们先从 catalogue 服务的代理服务器访问 front-end 服务，确认未加密的明文流量是被允许的，命令如下。

```
kubectl exec $(kubectl get pod -l name=catalogue -n sock-shop -o jsonpath={.items..metadata.name}) -c kuma-sidecar -n sock-shop -- wget --spider -S http://front-end/
Connecting to front-end (10.102.50.169:80)
  HTTP/1.1 200 OK
  X-Powered-By: Express
  Accept-Ranges: bytes
  Cache-Control: public, max-age=0
  Last-Modified: Tue, 21 Mar 2017 11:31:47 GMT
  ETag: W/"21f0-15af0a320b8"
  Content-Type: text/html; charset=UTF-8
  Content-Length: 8688
  Date: Thu, 22 Jun 2023 11:59:52 GMT
  Connection: close
  remote file exists
```

启用 mTLS 后，除非配置了 `TrafficPermission` 策略显式允许跨代理的加密流量，否则所有流量都会被拒绝。因此我们需要确认 `TrafficPermission` 策略已启用。在 Kuma 服务网格中，该策略默认启用。

```
$ kumactl get traffic-permissions
MESH      NAME                AGE
default   allow-all-default   2h
```

使用以下 yaml 以 builtin 后端启用 mTLS。

```
apiVersion: kuma.io/v1alpha1
kind: Mesh
metadata:
  name: default
spec:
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

Kuma 会为每个数据面代理签发证书。我们把数据面证书的过期时间设为 1 天，这样证书每天都会轮换。

应用该配置：

```
$ kubectl apply -f mtls.yaml
mesh.kuma.io/default configured
```

用启用 mTLS 之前执行的同一条命令验证：

```
kubectl exec $(kubectl get pod -l name=catalogue -n sock-shop -o jsonpath={.items..metadata.name}) -c kuma-sidecar -n sock-shop -- wget --spider -S http://front-end/
Connecting to front-end (10.102.50.169:80)
wget: error getting response: Resource temporarily unavailable
command terminated with exit code 1
```

这就是借助 Kuma 为所有数据面代理自动化实现[零信任安全](https://konghq.com/blog/engineering/zero-trust-service-mesh-security)、并保护网格内所有服务的方式。

### 限流

默认情况下，入站流量没有任何限制。使用该策略，可以限定服务在指定时间周期内允许多少请求，以及达到阈值时返回什么响应。

根据 Kuma 的[文档](https://kuma.io/docs/latest/policies/rate-limit/#rate-limit)，`所有基于 HTTP/HTTP2 的请求都被支持`。因此我们需要确保应用支持基于 HTTP 的请求。你可以为应用部署把 `appProtocol` 设为 `HTTP`，以允许 HTTP 请求。这可以在 Kuma 的仪表盘上验证。

使用以下 yaml 启用从所有服务到 `front-end` 服务的限流。

```
apiVersion: kuma.io/v1alpha1
kind: RateLimit
mesh: default
metadata:
  name: rate-limit-to-front-end
spec:
  sources:
    - match:
        kuma.io/service: '*'
  destinations:
    - match:
        kuma.io/service: 'front-end_sock-shop_svc_80'
  conf:
    http:
      requests: 1
      interval: 60s
      onRateLimit:
        status: 423
        headers:
          - key: "x-kuma-rate-limited"
            value: "true"
            append: true
```

我们为基于 HTTP 的请求添加了 conf，限定在 60s 的间隔内，从所有服务发往 front-end 服务的请求只允许 1 个被处理。一旦达到阈值，应用将返回所述 `423` 状态码与响应头。

在应用之前，我们先从任意服务容器在 60 秒内发起 2 个请求来验证。我们登录到 catalogue 服务容器，向 front-end 服务发送了一个 HTTP 请求。

```
$ kubectl -n sock-shop exec -it catalogue-7dc9464f59-tdgkj -- sh
/ $ wget http://front-end
Connecting to front-end (10.102.50.169:80)
wget: can't open 'index.html': Read-only file system
/ $ wget http://front-end
Connecting to front-end (10.102.50.169:80)
wget: can't open 'index.html': Read-only file system
```

应用配置：

```
$ kubectl apply -f rate-limit.yaml 
ratelimit.kuma.io/rate-limit-to-front-end created
```

用 kumactl 验证：

```
$ kumactl get rate-limits
MESH      NAME                      AGE
default   rate-limit-to-front-end   4m
```

限流生效：我们在 60 秒内再从 catalogue 容器发起 2 个请求。

如果仔细看上面的输出，可以看到第一次请求被成功处理，但第二次服务器返回了错误，状态码 423。这意味着限流按预期工作。这就是用 Kuma 启用限流的方式。

### 熔断

Kuma 不会产生额外的探测流量，而是检查数据面代理之间正在交换的实时服务流量，并基于[探测器（detectors）](https://kuma.io/docs/latest/policies/circuit-breaker/#detectors)标记不健康的代理。Kuma 使用探测器做偏差检测。探测器包含了一些条件，Kuma 据此决定何时打开或关闭熔断器。

在该策略中，有 5 类探测器，可以同时全部启用。一旦其中任意一个因偏差被触发，就不会再有额外流量能到达该服务，从而避免级联故障。持续时间由 [baseEjectionTime](https://kuma.io/docs/latest/policies/circuit-breaker/#baseejectiontime) 的值决定，默认是 30 秒。当你注入 sidecar 时，Kuma 会启用默认的熔断策略。

你可以用以下命令查看已有的熔断器：

```
$ kumactl get circuit-breakers -o json
```

对于生产部署，建议启用带探测器的熔断器。我们将启用 total error 探测器。[总错误数](https://kuma.io/docs/latest/policies/circuit-breaker/#total-errors)用于识别连续 5xx 与本地生成错误的计数。它的默认值为 5。

使用以下 yaml 文件，为 front-end 服务启用 total errors 与 gateway errors 探测器并使用默认值。

```
apiVersion: kuma.io/v1alpha1
kind: CircuitBreaker
mesh: default
metadata:
  name: circuit-breaker-example
spec:
  sources:
  - match:
      kuma.io/service: "*"
  destinations:
  - match:
      kuma.io/service: front-end_sock-shop_svc_80
  conf:
    interval: 5s
    baseEjectionTime: 30s
    maxEjectionPercent: 20
    splitExternalAndLocalErrors: false
    thresholds:
      maxConnections: 2
      maxPendingRequests: 2
      maxRequests: 2
      maxRetries: 2
    detectors:
      totalErrors:
        consecutive: 2
```

一旦启用探测器，任何偏差都会触发它们。我们把 `maxConnections` 设为 2，因此如果超过 2 个并行连接请求打到 frontend 服务，就会触发熔断。同时对于 total errors，我们把 `consecutive` 设为 2，因此任何连续 2 个 5xx 错误都会触发熔断。熔断器一旦触发，就会把 front-end 的 DPP 标记为不健康，并依据 `baseEjectionTime` 的值将其弹出 30 秒。**这样一来该服务就不可用了**。由于熔断策略不会发送额外流量去检查 DPP 健康状态，它会利用实时流量；在每 5s 的 `interval` 内它会再次检查策略。Kuma 就是这样避免级联故障的。CircuitBreaker 资源列表可以帮助你理解每个字段的细节。

应用配置：

```
$ kubectl apply -f circuit-breaker.y
circuitbreaker.kuma.io/circuit-breaker-example created
```

熔断策略已在 Kuma 中成功启用探测器。我们通过触发熔断来看看它的实际效果。这里我们通过同时向服务发送 10 个连接请求来触发熔断。由于 Kuma Gateway 对该策略提供完整支持，我们直接打网关 IP。

```
$ seq 1 10 | xargs -n1 -P10 curl -I "http://192.168.49.2:30526"
HTTP/1.1 200 OK
x-powered-by: Express
accept-ranges: bytes
cache-control: public, max-age=0
last-modified: Tue, 21 Mar 2017 11:31:47 GMT
etag: W/"21f0-15af0a320b8"
content-type: text/html; charset=UTF-8
content-length: 8688
date: Wed, 28 Jun 2023 11:02:07 GMT
x-envoy-upstream-service-time: 1
server: Kuma Gateway

HTTP/1.1 200 OK
x-powered-by: Express
accept-ranges: bytes
cache-control: public, max-age=0
last-modified: Tue, 21 Mar 2017 11:31:47 GMT
etag: W/"21f0-15af0a320b8"
content-type: text/html; charset=UTF-8
content-length: 8688
date: Wed, 28 Jun 2023 11:02:07 GMT
x-envoy-upstream-service-time: 1
server: Kuma Gateway

HTTP/1.1 503 Service Unavailable
x-envoy-overloaded: true
content-length: 81
content-type: text/plain
vary: Accept-Encoding
date: Wed, 28 Jun 2023 11:02:07 GMT
server: Kuma Gateway
```

如果看上面的输出，可以看到前两个请求被正常处理，随后我们收到了 503 service-unavailable 响应。这就是在 Kuma 中启用熔断、避免级联故障的方式。这些错误相关的取值可以根据你的应用需求调整。你可以参考所有探测器的[策略字段详情](https://kuma.io/docs/latest/generated/resources/policy_circuit-breaker/)、它们的默认值，并据此设置。

> 💡 **译注**：这里 `maxConnections: 2` 触发的是 Envoy 的**断路器（circuit breaker）阈值**，语义是「到该上游的并发连接数上限」，而不是「拒绝 2 个之后的连接」。它属于被动式过载保护：超出即快速失败，避免上游被打穿后引发调用方雪崩。注意它与「按错误率触发」的 totalErrors 探测器是两条独立的触发路径。

### 流量路由

借助流量路由策略，你可以用 Kuma 启用 L4 流量路由。这让蓝绿部署与金丝雀发布的实现更容易。该策略默认启用并带一个[负载均衡器](https://kuma.io/docs/latest/policies/traffic-route/#load-balancer-types)。策略会应用到网格中的所有数据面。你可以用以下命令查看策略 manifest。

```
$ kumactl get traffic-routes -o json
```

在默认的流量路由策略中，Kuma 使用赋给服务的标签，把路由应用到所有服务。路由按 `loadBalancer` 中所述的轮询方式进行。

如果要针对应用的两个版本做 [L4 流量拆分](https://kuma.io/docs/latest/policies/traffic-route/#l4-traffic-split)，你可以用 `weight` 和匹配 `source` 的 `destination` 来更新 `conf`。Kuma 还支持 [L7 流量拆分、权重调整与重路由](https://kuma.io/docs/latest/policies/traffic-route/#l7-traffic-split)。关于该用哪些字段，可以查看 TrafficRoute 资源列表。

### 故障注入

只设置护栏是不够的，除非我们针对微服务的韧性做测试。故障注入让我们可以在基础设施中模拟错误或故障。该策略仅对 L7 HTTP 流量可用，因此我们需要确保要注入故障的目标支持 http、http2 或 [grpc](https://www.infracloud.io/blogs/understanding-grpc-concepts-best-practices/) 协议。你可以参考限流一节来确保 HTTP 协议支持。

Kuma 提供 3 种可模拟的 HTTP 故障：

- Abort：注入 abort 后，它只以预先定义的状态码返回一定比例的请求。因此你需要设置两样东西。
  - `status code`：作为对目标任何请求的响应而发送的 HTTP 状态码。
  - `percentage`：将注入 abort 的请求百分比。允许的值是 0–100。
- ResponseBandwidth limit：注入该故障后，对一定比例的请求设置响应速度上限。以下是需要设置的两样东西：
  - `limit`：响应速度，单位可为 gbps、mbps、kbps 或 bps。
  - `percentage`：将注入 `responseBandwidth` 故障的请求百分比。允许的值是 0–100。
- Delay：注入延迟后，对一定比例的请求，响应会被延迟指定的时长。以下是需要设置的两样东西。
  - value：响应被延迟的时长
  - `percentage`：将注入延迟的请求百分比。允许的值是 0–100。

使用以下 yaml 启用带 abort 故障的故障注入策略：

```
apiVersion: kuma.io/v1alpha1
kind: FaultInjection
mesh: default
metadata:
  name: fi1
spec:
  sources:
    - match:
        kuma.io/service: '*'
        kuma.io/protocol: http
  destinations:
    - match:
        kuma.io/service: front-end_sock-shop_svc_80
        kuma.io/protocol: http
  conf:        
    abort:
      httpStatus: 500
      percentage: 100
```

这里我们对所有请求注入了 abort 故障——把 percentage 设为 100，只要请求经 HTTP 协议从任意源发往 front-end 服务即生效。响应状态码将是 500。

在启用故障注入策略之前，我们先向 front-end 服务发一个请求，看看会得到什么响应。

```
$ kubectl -n sock-shop exec front-end-7d89d49d6b-8kpsp  -it  -- sh
/usr/src/app $ wget http://front-end
Connecting to front-end (10.102.50.169:80)
wget: can't open 'index.html': Read-only file system
```

可见它能成功连接。

现在我们启用该策略。

```
$ kubectl apply -f fi.yaml 
faultinjection.kuma.io/fi1 created
```

用 kumactl 验证：

```
$ kumactl get fault-injections
MESH      NAME   AGE
default   fi1    3m
```

abort 故障注入生效：

```
$ kubectl -n sock-shop exec front-end-7d89d49d6b-8kpsp  -it  -- sh
/usr/src/app $ wget http://front-end
Connecting to front-end (10.102.50.169:80)
wget: server returned error: HTTP/1.1 500 Internal Server Error
```

从上面的输出可以看到响应是 500，与我们在配置中设置的一致。

这就是如何向微服务应用注入更多错误、并针对韧性做测试的方式。

这些只是我们从初学者视角启用并展示的少数几个策略。对于生产级设置，你可以用 Kuma 配置更多[策略](https://kuma.io/policies/)，比如故障注入、重试、超时等。从 2.0 版本起，Kuma 开始为 [targetref](https://kuma.io/docs/latest/policies/targetref/) 策略提供 beta 支持。对于每个[源-目标（source-destination）策略](https://kuma.io/docs/latest/policies/general-notes-about-kuma-policies/)，都存在一个[等价的 `targetref` 策略](https://kuma.io/docs/latest/policies/introduction/)。推动这一转变的主要原因是[既有的 S&D 匹配方式存在问题](https://github.com/kumahq/kuma/blob/master/docs/madr/decisions/005-policy-matching.md)，使得实现起来很复杂。

启用策略后，应用可以更健壮，而无需真正改动任何应用代码库。接下来让我们理解如何对 Kuma 服务网格进行监控。

## Kuma 的可观测性特性：监控服务网格

Kuma 提供内置的可观测性栈，帮助监控服务网格。它带有一个[包](https://kuma.io/docs/latest/explore/observability/)，可以用 kumactl 启用指标、日志与追踪等组件。使用以下命令。

```
$ kumactl install observability | kubectl apply -f -
```

成功执行后，Kuma 会创建一个命名空间 `mesh-observability`

```
$ kubectl -n sock-shop exec front-end-7d89d49d6b-8kpsp  -it  -- sh
/usr/src/app $ wget http://front-end
Connecting to front-end (10.102.50.169:80)
wget: server returned error: HTTP/1.1 500 Internal Server Error
```

该命名空间会拉起以下 Pod，可用于监控流量。

```
$ kubectl get svc -n mesh-observability
NAME                            TYPE        CLUSTER-IP       EXTERNAL-IP   PORT(S)                                          AGE
grafana                         ClusterIP   10.100.220.39    <none>        80/TCP                                           9m
jaeger-agent                    ClusterIP   None             <none>        5775/UDP,6831/UDP,6832/UDP,5778/TCP              9m
jaeger-collector                ClusterIP   10.104.6.217     <none>        14267/TCP,14268/TCP,9411/TCP,4317/TCP,4318/TCP   9m
jaeger-query                    ClusterIP   10.111.72.152    <none>        80/TCP                                           9m
loki                            ClusterIP   10.96.109.104    <none>        3100/TCP                                         9m
loki-headless                   ClusterIP   None             <none>        3100/TCP                                         9m
prometheus-kube-state-metrics   ClusterIP   None             <none>        80/TCP,81/TCP                                    9m
prometheus-server               ClusterIP   10.103.244.232   <none>        80/TCP                                           9m
zipkin                          ClusterIP   None             <none>        9411/TCP                                         9m
```

Kuma 提供与 [Prometheus](https://prometheus.io/)、[Grafana](https://grafana.com/oss/grafana/)、Loki 与 [Jaeger](https://www.jaegertracing.io/) 的集成。本篇博客中，我们将讨论[流量指标](https://kuma.io/docs/latest/policies/traffic-metrics/)与[流量追踪](https://kuma.io/docs/latest/policies/traffic-trace/)。你可以进一步了解 Kuma 支持的[流量日志](https://kuma.io/docs/latest/policies/traffic-log/)策略。

### 与 Prometheus 和 Grafana 的集成

Kuma 通过以 [Prometheus 格式](https://prometheus.io/docs/instrumenting/exposition_formats/#text-based-format)暴露指标来与 Prometheus 完整集成，并提供一个 API 来监控网格中的每个代理与应用。采集到的指标可以用 Grafana 查询与展示。Kuma 会通过我们安装的 `observability` 包对 Grafana 做基础安装与设置。要启用遥测，我们需要把指标暴露出来。

使用以下 yaml 从 DPP 暴露指标，以便采集我们所有服务网格流量的指标：

```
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
```

使用这份配置，我们在 `default` [Mesh](https://kuma.io/docs/2.2.x/production/mesh/) 上启用 `prometheus` 指标后端。应用该配置：

```
$ kubectl apply -f prom.yaml
mesh.kuma.io/default configured
```

用 `prometheus-server` 的 ClusterIP 验证 Prometheus 仪表盘。点击「Status」并选择「targets」查看端点。在 kuma-dataplanes 中，你可以看到每个数据面的状态。

用 `grafana` 的 ClusterIP 验证 Grafana 仪表盘。用户名输入 `admin`，密码输入 `admin`。把 Data Sources 配置为 Prometheus 类型。点击 Save and test。Grafana 会识别该数据源并拉取指标。Kuma 以 [Grafana 扩展](https://kuma.io/docs/latest/explore/observability/#grafana-extensions)的形式提供数据源与仪表盘。下面我们谈几个扩展：

[Kuma Dataplane](https://kuma.io/docs/latest/explore/observability/#kuma-dataplane)：用于调查网格中的单个数据面。在 Dashboards 里选择 Kuma Dataplane，在下拉框中选择你要查看的数据面。我们选择了 frontend 数据面。

- [Kuma CP](https://kuma.io/docs/latest/explore/observability/#kuma-cp)：用于查看控制面统计，比如服务网格的实际状态、服务网格的性能等。在 Dashboards 中选择 Kuma CP 查看。

在上图中，我们可以看到控制面与数据面通信的状态，体现为聚合的发现服务、健康发现服务等指标。类似地，你可以用 [Kuma Mesh](https://kuma.io/docs/latest/explore/observability/#kuma-mesh) 查看请求数、错误率等聚合统计，以及 [Kuma Service to Service](https://kuma.io/docs/latest/explore/observability/#kuma-service-to-service) 的聚合统计。

### 与 Jaeger 的集成

Kuma 也会随可观测性包安装并做 Jaeger 的基础设置。借助 Grafana，我们可以把来自 Jaeger 的追踪可视化。在 Grafana 中，添加 Jaeger 类型的数据源，然后就可以开始创建仪表盘了。

这里我们选择了 Jaeger 数据源，并绘制了一个图来可视化每个 `/api/service` 的响应时间追踪。

类似地，我们也可以[为应用启用指标采集](https://kuma.io/docs/latest/policies/traffic-metrics/#expose-metrics-from-applications)并监控应用流量。由此，Kuma 让启用可观测性与监控服务网格变得更简单。我们同意这套部署与设置并非生产就绪，但它有助于入门。基础设置可用之后，我们很容易在其上继续搭建。接下来我们再理解一些 Kuma 相对其它服务网格的其它优势。

## Kuma 的优势

在这篇博客中我们看到，借助易于理解的 [Kuma 文档](https://kuma.io/docs/latest/)，我们得以完成 Kuma 的搭建、部署应用、执行强化网络的策略并启用可观测性。服务网格不必是复杂的。由于可扩展性与运营成本成正比，活动部件太多意味着你无法清楚判断运营成本可能有多高。Kuma 通过策略交付了大多数特性，提供了内置的可观测性栈以及更多内容；由于它没有太多活动部件，实现这些特性就变得容易。

对于仍在从裸金属向 Kubernetes 迁移的组织，基础设施可能是两者的混合。有了 Kuma，仍然可以为完整的基础设施实现服务网格。此外，针对不同团队，可以用单个控制面配置多个独立的 mesh。并非所有这些基础设施组件都需要在地理上彼此靠近。借助 Kuma 的多 zone 支持，你可以在多个云与区域上配置服务网格。通过实施易于配置的策略，网络可以得到改进。[换成其它服务网格](https://kuma.io/docs/latest/introduction/how-kuma-works/#kuma-vs-xyz)，用单一方案实现这一切就没那么容易了。

## 结论

服务网格有助于在不改动应用的前提下强化基础设施。这也帮助组织在开发者和平台工程师的职责划分上塑造得更好。有了服务网格，资源占用确实会增加，这一点毋庸置疑；但也存在那些易于部署、优化与管理的服务网格。我们的[服务网格专家](https://www.infracloud.io/service-mesh-consulting/)可以帮助你理解并选择最适合你生产部署的方案。

Kuma 易于使用的安装器与 kumactl CLI 工具，帮助你在部署服务网格时应用熔断、限流等策略，避免运行时问题并防止停机。Kuma 提供服务网格流量与应用流量的可观测性，有助于缩短生产问题的解决时间。

在这篇博客中，我们看到了用一个电商应用上手 Kuma 有多么容易。在生产级部署中，监控流量并获得对应用的精细控制可能很有挑战性，而通过恰当实施 [Kuma 中的策略](https://kuma.io/policies/)，这件事可以变得简单。

希望这篇内容对你有帮助、也足够有趣。想看更多类似文章，欢迎订阅我们的 newsletter，每周获取云原生精选内容。我很想听听你对这篇博客的想法，欢迎在 [Twitter](https://twitter.com/sonali_sri1) 或 [LinkedIn](https://www.linkedin.com/in/sonali-srivastava-530782ab/) 上联系我，开始一场讨论。

## 参考资料

- [Getting Started With Kuma Service Mesh](https://konghq.com/blog/engineering/getting-started-kuma-service-mesh)
- [Kuma documentation](https://github.com/kumahq/kuma-demo/blob/master/kubernetes/README.md#minikube)
- [Implementing a Secure Service Mesh](https://thenewstack.io/implementing-a-secure-service-mesh/)
- [A Kubernetes Service Mesh Comparison](https://www.toptal.com/kubernetes/service-mesh-comparison)

---

## 总结

- **先分清两层**：`kuma-cp` 只下发配置、不在请求路径上；`kuma-dp` 是每个副本一个的 Envoy sidecar，所有流量都经过它。判断一次故障该查哪一层，看请求是否受影响即可。
- **策略不是配置项，是 CRD**：mTLS、限流、熔断、路由、故障注入都以 Kubernetes 资源声明，`kuma-cp` 把它们与 `Dataplane` 合并后经 xDS 推送，因此改策略不需要重启应用，也不需要改代码。
- **副作用要预期**：mTLS 开启后默认全拒，必须靠 `TrafficPermission` 放行；熔断触发后目标 DPP 会被弹出 `baseEjectionTime`（默认 30s），这段时间服务确实不可用——这与「限流」的快速失败语义不同。
- **网关有两种**：`delegated` 复用已有网关（如 Kong），`builtin` 由 Kuma 自己起 pod 并暴露 LoadBalancer；选 builtin 的好处是 Gateway 也受同一套策略体系约束。
- **观测栈可一条命令拉起**：`kumactl install observability` 部署 Prometheus、Grafana、Loki、Jaeger、Zipkin，但要先通过 `Mesh` 资源的 `metrics` 字段暴露 DPP 指标，否则 Grafana 里没有数据。
- **迁移信号**：如果你在写 `sources`/`destinations` 风格的策略，注意 Kuma 从 2.0 起已在推进 `targetref` 替代方案，新策略建议按 `targetref` 写。
