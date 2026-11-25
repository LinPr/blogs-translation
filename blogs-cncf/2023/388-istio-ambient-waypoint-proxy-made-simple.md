# Istio Ambient 的 waypoint proxy 其实很简单

> 原文标题：Istio Ambient waypoint proxy made simple
> 原文链接：https://www.cncf.io/blog/2023/04/26/istio-ambient-waypoint-proxy-made-simple/
> 发布日期：2023-04-26
> 原文作者：Lin Sun（Solo.io）、John Howard（Google）

---

## 核心要点

- Ambient 把 Istio 拆成安全覆盖层（ztunnel）与 L7 处理层（waypoint proxy）两层，waypoint 是**可选**的 Envoy 组件，默认按 namespace 部署，也可按 service account 部署。
- 配置方向发生了根本变化：Ambient 里所有策略都由**目的端** waypoint 执行，每个 waypoint 只持有本 namespace 的配置，不再需要手工配置 `exportTo` 或 `Sidecar` 资源。
- 配置分发量差异巨大：2 个 namespace × 2 个 deployment 的简单例子，sidecar 需要分发 16 份配置，waypoint 只需 4 份（25%）。
- 规模放大到每个 namespace 25 个 deployment（每个 10 个 Pod）、每个 waypoint 2 个副本做高可用时，sidecar 需要 12500 份配置，waypoint 只需 100 份——前者占用后者 0.8% 的配置量。
- waypoint 在 `15008` 端口终止 HBONE 连接，把请求交给 Envoy 的 `main_internal` 内部 listener，在那里执行 `AuthorizationPolicy` 等策略；`istioctl proxy-config ... --waypoint` 可以直接看到这条内部链路。

## 导读

Istio 在 2022 年发布 ambient 模式时，最大的争议点之一就是「L7 处理放到哪里」。这篇由 Istio 维护者亲自写的文章给出了答案：放到目的端的 waypoint proxy 里。文章用一组非常具体的数字说明这么改的收益——配置分发量从 16 份降到 4 份，在放大场景下只相当于原方案的 0.8%。动手部分则完整走了一遍 `istioctl` 的排查流程，从 listener、cluster、route 到 endpoint，读者可以照着命令验证「waypoint 确实只知道本 namespace 的事」这件事。

---

为简化与扩展性而生，介绍全新的、面向目的端的 waypoint proxy。

Ambient 把 Istio 的功能拆成两个层次：一个安全覆盖层，一个 L7 处理层。waypoint proxy 是这一架构中可选（optional）的组件，基于 Envoy，负责为它所管理的工作负载做 L7 处理。自从 2022 年 [ambient 首次发布](https://istio.io/latest/blog/2022/introducing-ambient-mesh/)以来，我们对 waypoint 做了大量改动，让它的配置、可调试性和可扩展性都明显简化。

## waypoint proxy 的架构

和 sidecar 类似，waypoint proxy 同样基于 Envoy，由 Istio 动态下发配置，为你的应用提供配置支撑。waypoint 的独特之处在于，它按 namespace 运行（默认），也可以按 service account 运行。因为运行在应用 Pod 之外，waypoint 的安装、升级和扩缩容都可以与应用解耦，同时还能降低运维成本。

{{< figure src="/images/posts/cncf/388-istio-ambient-waypoint-proxy-made-simple/01-waypoint-path.svg"
    caption="Ambient 下的请求路径：源 Pod 的 ztunnel 用 HBONE 把流量送到目的端 waypoint，waypoint 在 15008 端口终止连接，再交给 main_internal 内部 listener 执行策略并转发给 reviews 的各版本。" >}}

waypoint proxy 通过 Kubernetes Gateway 资源声明式部署，也可以用方便的 `istioctl` 命令生成：

```
$ istioctl experimental waypoint generate
apiVersion: gateway.networking.k8s.io/v1beta1
kind: Gateway
metadata:
  name: namespace
spec:
  gatewayClassName: istio-waypoint
  listeners:
  - name: mesh
    port: 15008
    protocol: HBONE
```

Istiod 会监听这些资源，自动为用户部署并管理对应的 waypoint 部署。

## 把源端代理的配置挪到目的端代理

在现有的 sidecar 架构里，大部分流量治理策略（例如[请求路由](https://istio.io/latest/docs/tasks/traffic-management/request-routing/)、[流量切分](https://istio.io/latest/docs/tasks/traffic-management/traffic-shifting/)、[故障注入](https://istio.io/latest/docs/tasks/traffic-management/fault-injection/)）都由源端（客户端）代理实现，而大部分安全策略由目的端（服务端）代理实现。这带来几个问题：

- **扩展性**：每个源端 sidecar 都需要知道 mesh 里所有其他目的端的信息，这是一个多项式级的扩展问题。更糟的是，只要任意一个目的端的配置发生变化，就得一次性通知所有 sidecar。
- **调试**：策略执行被拆在客户端和服务端两个 sidecar 上，排障时很难理解系统的实际行为。
- **混合环境**：如果系统里并非所有客户端都在 mesh 内，行为会不一致。例如一个不在 mesh 内的客户端不会遵守金丝雀发布策略，导致流量分布出乎意料。
- **归属与责任**：理想情况下，写在某个 namespace 里的策略只应影响该 namespace 内代理的行为。但在 sidecar 模型下，策略被分发到每个 sidecar 并由它们各自执行。Istio 虽然在设计上绕过了这个限制、保证了安全性，但依然不是最优解。

在 ambient 里，所有策略都由目的端 waypoint 执行。从很多角度看，waypoint 就是进入某个 namespace（默认作用域）或 service account 的网关。Istio 会强制所有进入该 namespace 的流量都经过 waypoint，由 waypoint 执行该 namespace 的全部策略。因此，每个 waypoint 只需要知道自己 namespace 的配置。

对于运行大集群的用户来说，扩展性问题尤其恼人。如果把它可视化出来，就能直观看到新架构的改进幅度有多大。

设想一个简单的部署：2 个 namespace，每个 namespace 里有 2 个（用颜色区分）deployment。下发给各 sidecar 的 Envoy（XDS）配置用圆圈表示。

在 sidecar 模型里，我们有 4 个工作负载，每个工作负载持有 4 份配置。其中任意一份配置变化，全部 4 个工作负载都要更新。总共分发了 16 份配置。

而在 waypoint 架构里，配置被大幅简化：每个 waypoint 只持有自己 namespace 的配置。

{{< figure src="/images/posts/cncf/388-istio-ambient-waypoint-proxy-made-simple/02-config-scale.svg"
    caption="两种架构的配置分发对比：源端代理要为每个源端准备全网配置，目的端 waypoint 只需要本 namespace 的配置。" >}}

这里的情况完全不同了。我们只有 2 个 waypoint proxy，因为每个 waypoint 就能服务整个 namespace，而每个 waypoint 只需要自己 namespace 的配置。即使在这样简单的例子里，配置分发量也只有原来的 25%。

如果把每个 namespace 放大到 25 个 deployment、每个 deployment 10 个 Pod，每个 waypoint 部署 2 个副本做高可用，数字会更惊人——waypoint 的配置分发量只有 sidecar 的 **0.8%**，如下表所示：

| 配置分发量 | Namespace 1 | Namespace 2 | 总计 |
| --- | --- | --- | --- |
| Sidecars | 25 份配置 \* 250 个 sidecar | 25 份配置 \* 250 个 sidecar | 12500 |
| Waypoints | 25 份配置 \* 2 个 waypoint | 25 份配置 \* 2 个 waypoint | 100 |
| Waypoints / Sidecars | 0.8% | 0.8% | 0.8% |

虽然上面用 namespace 作用域的 waypoint proxy 来说明简化效果，但把它换成 service account 作用域的 waypoint，简化程度是类似的。

配置变少，意味着控制面和数据面在 CPU、内存和网络带宽上的开销都更低。今天用户也可以通过在 Istio 网络资源里谨慎使用 `exportTo`、或者使用 [Sidecar](https://istio.io/latest/docs/reference/config/networking/sidecar/) API 来获得类似效果，但在 ambient 模式下这些都不再需要，扩展变得轻而易举。

## 如果我的目的端没有 waypoint proxy 呢？

ambient 模式的设计围绕一个假设：大多数配置最好由服务提供方（producer）来实现，而不是由服务消费方（consumer）来实现。但情况并不总是如此——有时我们确实需要为不受自己控制的目的端配置流量管理。一个常见例子是连接外部服务时增加韧性，以应对偶发的连接问题（比如给发往 `example.com` 的调用加一个超时）。

这是社区正在积极开发的方向，我们正在设计如何把流量路由到 egress gateway，以及如何为 egress gateway 配置你期望的策略。请关注这个方向后续的博客。

## 深入 waypoint 配置

假设你已经按 [ambient 入门指南](http://preliminary.istio.io/latest/docs/ops/ambient/getting-started/) 走到并包含了[控制流量](http://preliminary.istio.io/latest/docs/ops/ambient/getting-started/#control)那一节，你为 `bookinfo-reviews` service account 部署了一个 waypoint proxy，把 90% 的流量导向 reviews v1、10% 的流量导向 reviews v2。

用 `istioctl` 查看 `reviews` waypoint proxy 的 listener：

```
$ istioctl proxy-config listener deploy/bookinfo-reviews-istio-waypoint --waypoint
LISTENER              CHAIN                                                 MATCH                                         DESTINATION
envoy://connect_originate                                                       ALL                                           Cluster: connect_originate
envoy://main_internal inbound-vip|9080||reviews.default.svc.cluster.local-http  ip=10.96.104.108 -> port=9080                 Inline Route: /*
envoy://main_internal direct-tcp                                            ip=10.244.2.14 -> ANY                         Cluster: encap
envoy://main_internal direct-tcp                                            ip=10.244.1.6 -> ANY                          Cluster: encap
envoy://main_internal direct-tcp                                            ip=10.244.2.11 -> ANY                         Cluster: encap
envoy://main_internal direct-http                                           ip=10.244.2.11 -> application-protocol='h2c'  Cluster: encap
envoy://main_internal direct-http                                           ip=10.244.2.11 -> application-protocol='http/1.1' Cluster: encap
envoy://main_internal direct-http                                           ip=10.244.2.14 -> application-protocol='http/1.1'  Cluster: encap
envoy://main_internal direct-http                                           ip=10.244.2.14 -> application-protocol='h2c'  Cluster: encap
envoy://main_internal direct-http                                           ip=10.244.1.6 -> application-protocol='h2c'   Cluster: encap
envoy://main_internal direct-http                                           ip=10.244.1.6 -> application-protocol='http/1.1'  Cluster: encap
envoy://connect_terminate default                                               ALL
```

对于到达 `15008` 端口的请求——这默认就是 Istio 的入向 HBONE 端口——waypoint proxy 会终止 HBONE 连接，并把请求转发到 `main_internal` listener，在那里执行 `AuthorizationPolicy` 之类的工作负载策略。如果你不熟悉[内部 listener](https://www.envoyproxy.io/docs/envoy/latest/configuration/other_features/internal_listener)，它是 Envoy 的一种 listener，可以在不使用系统网络 API 的情况下接受用户态连接。上面 `istioctl proxy-config` 命令里额外加的 `--waypoint` 标志，就是让它展示 `main_internal` listener 的细节：它的 filter chain、chain match 和目标。

注意 `10.96.104.108` 是 reviews 的 service VIP，`10.244.x.x` 是 reviews 的 v1/v2/v3 Pod IP，你可以用 `kubectl get svc,pod -o wide` 查看自己集群里的这些值。对于明文或已终止 HBONE 的入向流量，匹配依据是 reviews 的 service VIP 加 9080 端口，或者 Pod IP 加应用协议（`ANY`、`h2c`、`http/1.1` 三者之一）。

查看 `reviews` waypoint proxy 的 cluster，你会看到 `main_internal` cluster 和几个入向 cluster。除基础设施相关的 cluster 外，这里创建的 Envoy cluster 只对应该 service account 内运行的服务和 Pod，其他位置运行的服务或 Pod 不会创建 cluster。

```
$ istioctl proxy-config clusters deploy/bookinfo-reviews-istio-waypoint
SERVICE FQDN                         PORT SUBSET  DIRECTION   TYPE         DESTINATION RULE
agent                                -    -       -           STATIC
connect_originate                    -    -       -           ORIGINAL_DST
encap                                -    -       -           STATIC
kubernetes.default.svc.cluster.local 443  tcp     inbound-vip EDS
main_internal                        -    -       -           STATIC
prometheus_stats                     -    -       -           STATIC
reviews.default.svc.cluster.local    9080 http    inbound-vip EDS
reviews.default.svc.cluster.local    9080 http/v1 inbound-vip EDS
reviews.default.svc.cluster.local    9080 http/v2 inbound-vip EDS
reviews.default.svc.cluster.local    9080 http/v3 inbound-vip EDS
sds-grpc                             -    -       -           STATIC
xds-grpc                             -    -       -           STATIC
zipkin                               -    -       -           STRICT_DNS
```

注意列表里没有 `outbound` cluster，你可以用 `istioctl proxy-config cluster deploy/bookinfo-reviews-istio-waypoint --direction outbound` 确认这一点。好处在于，你不需要为任何其他 bookinfo 服务（例如 `productpage` 或 `ratings`）配置 `exportTo`。换句话说，`reviews` waypoint 不会感知到任何不必要的 cluster，而你不需要额外做任何手工配置。

查看 `reviews` waypoint proxy 的路由列表：

```
$ istioctl proxy-config routes deploy/bookinfo-reviews-istio-waypoint
NAME                                                    DOMAINS MATCH              VIRTUAL SERVICE
encap                                                   *       /*
inbound-vip|9080|http|reviews.default.svc.cluster.local *       /*                 reviews.default
default
```

回想一下，你并没有在 Istio 网络资源上配置任何 Sidecar 资源或 `exportTo` 配置。但你确实部署了 `bookinfo-productpage` 路由，用来配置 ingress gateway 路由到 `productpage`——而 `reviews` waypoint 并没有被这些不相关的路由影响。

查看 `inbound-vip|9080|http|reviews.default.svc.cluster.local` 路由的详细信息，你会看到基于权重的路由配置：90% 流量到 `reviews` v1，10% 流量到 `reviews` v2，以及 Istio 一些默认的重试与超时配置。这印证了前面说的：流量与韧性策略已经从源端转移到了面向目的端的 waypoint。

```
$ istioctl proxy-config routes deploy/bookinfo-reviews-istio-waypoint --name "inbound-vip|9080|http|reviews.default.svc.cluster.local" -o yaml
- name: inbound-vip|9080|http|reviews.default.svc.cluster.local
 validateClusters: false
 virtualHosts:
 - domains:
   - '*'
   name: inbound|http|9080
   routes:
   - decorator:
       operation: reviews:9080/*
     match:
       prefix: /
     metadata:
       filterMetadata:
         istio:
           config: /apis/networking.istio.io/v1alpha3/namespaces/default/virtual-service/reviews
     route:
       maxGrpcTimeout: 0s
       retryPolicy:
         hostSelectionRetryMaxAttempts: "5"
         numRetries: 2
         retriableStatusCodes:
         - 503
         retryHostPredicate:
         - name: envoy.retry_host_predicates.previous_hosts
           typedConfig:
             '@type': type.googleapis.com/envoy.extensions.retry.host.previous_hosts.v3.PreviousHostsPredicate
         retryOn: connect-failure,refused-stream,unavailable,cancelled,retriable-status-codes
       timeout: 0s
       weightedClusters:
         clusters:
         - name: inbound-vip|9080|http/v1|reviews.default.svc.cluster.local
           weight: 90
         - name: inbound-vip|9080|http/v2|reviews.default.svc.cluster.local
           weight: 10
```

查看 `reviews` waypoint proxy 的 endpoint：

```
$ istioctl proxy-config endpoints deploy/bookinfo-reviews-istio-waypoint
ENDPOINT                                            STATUS  OUTLIER CHECK CLUSTER
127.0.0.1:15000                                     HEALTHY OK            prometheus_stats
127.0.0.1:15020                                     HEALTHY OK            agent
envoy://connect_originate/                          HEALTHY OK            encap
envoy://connect_originate/10.244.1.6:9080           HEALTHY OK            inbound-vip|9080|http/v2|reviews.default.svc.cluster.local
envoy://connect_originate/10.244.1.6:9080           HEALTHY OK            inbound-vip|9080|http|reviews.default.svc.cluster.local
envoy://connect_originate/10.244.2.11:9080          HEALTHY OK            inbound-vip|9080|http/v1|reviews.default.svc.cluster.local
envoy://connect_originate/10.244.2.11:9080          HEALTHY OK            inbound-vip|9080|http|reviews.default.svc.cluster.local
envoy://connect_originate/10.244.2.14:9080          HEALTHY OK            inbound-vip|9080|http/v3|reviews.default.svc.cluster.local
envoy://connect_originate/10.244.2.14:9080          HEALTHY OK            inbound-vip|9080|http|reviews.default.svc.cluster.local
envoy://main_internal/                              HEALTHY OK            main_internal
unix://./etc/istio/proxy/XDS                        HEALTHY OK            xds-grpc
unix://./var/run/secrets/workload-spiffe-uds/socket HEALTHY OK            sds-grpc
```

注意除了 reviews 之外，你不会看到任何其他服务的 endpoint，哪怕 `default` 和 `istio-system` namespace 里还有好几个别的服务。

> 💡 **译注**：为什么「把策略放到目的端」能省下这么多配置？本质是配置的作用域从**平方级**变成了**线性级**。sidecar 模型里每个源端都要为「源端 × 目的端」这个笛卡尔积准备配置；waypoint 模型里每个目的端只为自己准备一份，源端不需要知道任何路由细节，只要把请求交给目的端所在的 waypoint 即可。配置总量从 O(N²) 降到 O(N)，这才是 0.8% 这个数字的来源。

## 小结

我们对 waypoint 的这次简化——尤其是转向面向目的端的 waypoint proxy——感到非常兴奋。这是 Istio 在易用性、可扩展性和可调试性上迈出的又一大步，而这三点正是 Istio 路线图上的最高优先级。按[入门指南](http://preliminary.istio.io/latest/docs/ops/ambient/getting-started/) 试试 ambient alpha 版本，体验一下简化后的 waypoint proxy 吧。

---

## 总结

- **配置方向是关键区别**：sidecar 把流量治理放在源端、安全策略放在目的端；ambient 把所有策略统一放到目的端 waypoint，副作用是每个 waypoint 只需要本 namespace 的配置。
- **数字最能说明问题**：小例子 16 → 4 份配置（25%），放大场景 12500 → 100 份（0.8%），且不需要手工写 `exportTo` 或 `Sidecar` 资源。
- **waypoint 的部署方式**是 `Gateway` + `gatewayClassName: istio-waypoint`，`istioctl experimental waypoint generate` 可以直接生成样板；istiod 负责后续的部署与生命周期管理。
- **验证手段**：`istioctl proxy-config {listener,clusters,routes,endpoints} --waypoint` 是排查 waypoint 行为的主要工具，`main_internal` listener 是理解入向策略执行位置的关键。
- **当前局限**：目的端没有 waypoint 时（例如外部的 `example.com`），流量治理策略无处落脚，egress gateway 方向还在开发中，ambient 当时仍是 alpha。
