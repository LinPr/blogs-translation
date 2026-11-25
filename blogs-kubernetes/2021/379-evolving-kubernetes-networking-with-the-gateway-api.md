# 用 Gateway API 演进 Kubernetes 网络

> 原文标题：Evolving Kubernetes networking with the Gateway API
> 原文链接：https://kubernetes.io/blog/2021/04/22/evolving-kubernetes-networking-with-the-gateway-api/
> 发布日期：2021-04-22
> 原文作者：Mark Church（Google）、Harry Bagdi（Kong）、Daneyon Hanson（Red Hat）、Nick Young（VMware）、Manuel Zapf（Traefik Labs）

---

## 核心要点

- Ingress 诞生五年后出现了明显的碎片化：各家 controller 各自推出高度相似却又互不兼容的 CRD，以及层层叠加的注解，可移植性反过来限制了 Ingress 的演进空间。
- Gateway API 起于 KubeCon 2019 San Diego 的一次讨论，其前提是「路由匹配、流量管理、服务暴露这些 API 语义已经商品化」，不该由每个实现各自定义。
- 四条设计取向：表达力（HTTP header 改写、权重与镜像、TCP/UDP 路由）、角色导向、可扩展、灵活一致性（core 强制、extended 支持则可移植、custom 不做保证）。
- 资源模型分三层：cluster 级的 GatewayClass 作模板，Gateway 是数据面的逻辑实例，Route 按协议拆成 HTTPRoute / TCPRoute / UDPRoute / TLSRoute。
- 发布时 Gateway API 仍处于 Alpha，但已有多份 Gateway controller 实现；同一份 YAML 换个实现应当表现一致。
- 用 `weight: 90/10` 做蓝绿与金丝雀、用 header `env: canary` 做定向引流，都不再需要自定义注解。

## 导读

Ingress 是 Kubernetes 少见的「一个资源养出一个生态」的案例，但标准化带来的普及，也把它锁死在 HTTP host/path 这一层表达能力上。这篇文章交代 Gateway API 的来路：它不是为了多加几个字段，而是把「基础设施提供方」和「应用团队」的职责在 API 层面切开，让平台团队控制 listener、TLS 与信任边界，让业务团队在自己的 Namespace 里写路由规则。文中用三个团队的真实场景串起 GatewayClass、Gateway、HTTPRoute 的绑定关系，并说明为什么这套 API 在 Alpha 阶段就值得试。读完你能判断自己的多租户集群是否应该从 Ingress 迁移，以及迁移时哪些能力不再依赖注解。

---

Ingress 资源是 Kubernetes 众多成功故事之一。它催生了一个[多样化的 Ingress controller 生态](/docs/concepts/services-networking/ingress-controllers/)，这些 controller 以标准化且一致的方式运行在数十万个集群中。这种标准化帮助用户接纳了 Kubernetes。然而，在 Ingress 诞生五年之后，已经出现了碎片化的迹象：形态各异却又[惊人地相似的 CRD](https://dave.cheney.net/paste/ingress-is-dead-long-live-ingressroute.pdf)，以及[被过度堆叠的注解](https://kubernetes.github.io/ingress-nginx/user-guide/nginx-configuration/annotations/)。让 Ingress 无处不在的那种可移植性，同时也限制了它的未来。

2019 年 KubeCon San Diego 上，一群热情的贡献者聚在一起讨论 [Ingress 的演进方向](https://static.sched.com/hosted_files/kccncna19/a5/Kubecon%20San%20Diego%202019%20-%20Evolving%20the%20Kubernetes%20Ingress%20APIs%20to%20GA%20and%20Beyond%20%5BPUBLIC%5D.pdf)。讨论溢出到了街对面酒店的大堂，而它结出的果实后来被称为 [Gateway API](https://gateway-api.sigs.k8s.io)。这场讨论建立在几个关键假设之上：

1. 路由匹配、流量管理、服务暴露背后的 API 标准已经商品化，把它们做成自定义 API，对实现方和用户都没有多少价值
2. 用一组通用的核心 API 资源来表达 L4/L7 路由与流量管理是可行的
3. 可以在不牺牲核心 API 使用体验的前提下，为更复杂的能力提供扩展机制

## 介绍 Gateway API

由此形成的设计原则，让 Gateway API 得以在 Ingress 之上改进：

- **表达力（Expressiveness）**——除了 HTTP host/path 匹配和 TLS，Gateway API 还能表达 HTTP header 改写、流量加权与镜像、TCP/UDP 路由等能力，而这些在 Ingress 里只能借助自定义注解实现。
- **角色导向设计（Role-oriented design）**——API 资源模型反映了路由与 Kubernetes 服务网络中常见的职责划分。
- **可扩展性（Extensibility）**——这些资源允许在 API 的各个层次上挂载任意配置，从而能在最合适的位置做细粒度定制。
- **灵活一致性（Flexible conformance）**——Gateway API 定义了不同的一致性级别：core（必须支持）、extended（支持则可移植）、custom（不保证可移植），三者合称[灵活一致性](https://gateway-api.sigs.k8s.io/concepts/guidelines/#conformance)。这让核心 API 像 Ingress 一样高度可移植，同时又给 Gateway controller 实现方留出灵活性。

下图是这三层职责的分工：集群管理员掌握信任边界，业务团队只在自己的命名空间里写路由。

{{< figure src="/images/posts/kubernetes/379-evolving-kubernetes-networking-with-the-gateway-api/01-role-layers.svg"
    caption="GatewayClass 定义「用谁来干」，Gateway 定义「在哪里、用什么证书监听」，Route 定义「流量怎么分」；前三者由平台团队持有，Route 属于业务团队。" >}}

### Gateway API 长什么样？

Gateway API 引入了几个新的资源类型：

- **[GatewayClass](https://gateway-api.sigs.k8s.io/concepts/api-overview/#gatewayclass)** 是 cluster 级资源，充当模板，为派生自它的 Gateway 显式定义行为。这个概念与 StorageClass 类似，只不过面向的是网络数据面。
- **[Gateway](https://gateway-api.sigs.k8s.io/concepts/api-overview/#gateway)** 是 GatewayClass 的部署实例，是执行路由的数据面的逻辑表示——这个数据面可以是一个集群内代理，也可以是硬件 LB 或云厂商 LB。
- **Route** 不是单一资源，而是按协议拆分的多个 Route 资源。[HTTPRoute](https://gateway-api.sigs.k8s.io/concepts/api-overview/#httproute) 携带匹配、过滤与路由规则，被应用到能处理 HTTP 和 HTTPS 流量的 Gateway 上。类似地，还有 [TCPRoute](https://gateway-api.sigs.k8s.io/concepts/api-overview/#tcproute-and-udproute)、[UDPRoute](https://gateway-api.sigs.k8s.io/concepts/api-overview/#tcproute-and-udproute) 和 [TLSRoute](https://gateway-api.sigs.k8s.io/concepts/api-overview/#gateway)，它们各自带有与协议相关的语义。这个模型也让 Gateway API 能在未来逐步扩展协议支持。

### Gateway controller 实现

好消息是，尽管 Gateway 还处于 [Alpha](https://github.com/kubernetes-sigs/gateway-api/releases) 阶段，已经有好几个可以运行的 [Gateway controller 实现](https://gateway-api.sigs.k8s.io/implementations/)。由于它是一份标准化规范，下面这个例子放到其中任何一个实现上运行，行为都应当完全一致。想了解如何安装并使用其中一个 Gateway controller，可以看[入门指南](https://gateway-api.sigs.k8s.io/v1alpha1/guides/getting-started/)。

## 动手试 Gateway API

在下面的例子里，我们会演示这些 API 资源之间的关系，并带你走一遍一个常见用例：

- foo 团队的应用部署在 foo 命名空间里，他们需要控制应用各个页面的路由逻辑。
- bar 团队运行在 bar 命名空间里，他们希望能够对应用做蓝绿发布以降低风险。
- 平台团队负责管理整个 Kubernetes 集群中所有应用的负载均衡与网络安全。

下面这个 foo-route 会对 foo 命名空间里的各个 Service 做路径匹配，并有一条指向 404 服务器的默认路由。它分别通过 `foo.example.com/login` 和 `foo.example.com/home` 暴露 foo-auth 和 foo-home 两个 Service：

```
kind: HTTPRoute
apiVersion: networking.x-k8s.io/v1alpha1
metadata:
  name: foo-route
  namespace: foo
  labels:
    gateway: external-https-prod
spec:
  hostnames:
  - "foo.example.com"
  rules:
  - matches:
    - path:
        type: Prefix
        value: /login
    forwardTo:
    - serviceName: foo-auth
      port: 8080
  - matches:
    - path:
        type: Prefix
        value: /home
    forwardTo:
    - serviceName: foo-home
      port: 8080
  - matches:
    - path:
        type: Prefix
        value: /
    forwardTo:
    - serviceName: foo-404
      port: 8080
```

bar 团队在同一个 Kubernetes 集群的 bar 命名空间里运作，他们同样希望把应用暴露到互联网，但还想自己控制金丝雀发布和蓝绿发布。下面这个 HTTPRoute 配置了如下行为：

- 对于发往 `bar.example.com` 的流量：

  - 90% 的流量发给 bar-v1
  - 10% 的流量发给 bar-v2
- 对于发往 `bar.example.com` 且带 HTTP header `env: canary` 的流量：

  - 全部流量发给 bar-v2

```
kind: HTTPRoute
apiVersion: networking.x-k8s.io/v1alpha1
metadata:
  name: bar-route
  namespace: bar
  labels:
    gateway: external-https-prod
spec:
  hostnames:
  - "bar.example.com"
  rules:
  - forwardTo:
    - serviceName: bar-v1
      port: 8080
      weight: 90
    - serviceName: bar-v2
      port: 8080
      weight: 10
  - matches:
    - headers:
        values:
          env: canary
    forwardTo:
    - serviceName: bar-v2
      port: 8080
```

### Route 与 Gateway 的绑定

现在我们已经有两个 HTTPRoute，分别做匹配并把流量路由到不同的 Service。你可能会问：这些 Service 到底从哪访问？通过哪个网络、哪个 IP 暴露出去？

Route 如何暴露给客户端，由 [Route 绑定（Route binding）](https://gateway-api.sigs.k8s.io/concepts/api-overview/#route-resources)决定，它描述了 Route 与 Gateway 之间如何建立双向关系。当 Route 绑定到某个 Gateway 时，意味着这些 Route 集合起来的路由规则会被配置到底层的负载均衡器或代理上，并且这些 Route 可以通过该 Gateway 访问。因此，Gateway 就是一个网络数据面的逻辑表示，可以通过 Route 来配置它。

> 💡 **译注**：为什么要把绑定做成双向的？因为单向绑定无法表达「我允许谁挂上来」。Route 只声明自己「想」挂到哪类 Gateway，最终是否真的挂上由 Gateway 侧的 selector 与命名空间范围决定——这样平台团队可以随时收回某个命名空间的引流权限，而不必去改业务团队的 YAML。这也是它和 Ingress 最大的结构性差异：Ingress 的注解一旦写上，控制权就交出去了。

### 管理权委派

Gateway 与 Route 的拆分，让集群管理员可以把一部分路由配置下放给各个团队，同时保留集中控制。下面这个 Gateway 资源在 443 端口上暴露 HTTPS，并用一张由集群管理员掌控的证书终结该端口上的所有流量。

```
kind: Gateway
apiVersion: networking.x-k8s.io/v1alpha1
metadata:
  name: prod-web
spec:
  gatewayClassName: acme-lb
  listeners:  
  - protocol: HTTPS
    port: 443
    routes:
      kind: HTTPRoute
      selector:
        matchLabels:
          gateway: external-https-prod
      namespaces:
        from: All
    tls:
      certificateRef:
        name: admin-controlled-cert
```

下面这个 HTTPRoute 展示了 Route 如何通过自己的 `kind`（HTTPRoute）和资源标签（`gateway=external-https-prod`）确保自己匹配上 Gateway 的 selector。

```
# Matches the required kind selector on the Gateway
kind: HTTPRoute
apiVersion: networking.x-k8s.io/v1alpha1
metadata:
  name: foo-route
  namespace: foo-ns
  labels:

    # Matches the required label selector on the Gateway
    gateway: external-https-prod
...
```

下图对比了 Ingress 与 Gateway API 在表达能力上的差异：

{{< figure src="/images/posts/kubernetes/379-evolving-kubernetes-networking-with-the-gateway-api/02-ingress-vs-gateway.svg"
    caption="Ingress 把所有能力压进注解，可移植性靠「大家都实现同一批注解」的默契；Gateway API 把能力提升为一等字段，并给出一致性级别来约束实现方。" >}}

### 角色导向设计

当你把上述部分拼在一起，就得到了一套可以被多个团队安全共享的负载均衡基础设施。Gateway API 不仅是一个表达力更强的高级路由 API，也是一个面向多租户基础设施设计的角色导向 API。它的可扩展性确保它能面向未来的用例继续演进，同时保住可移植性。最终，这些特性会让 Gateway API 在未来很长一段时间里适应不同的组织模型与实现。

### 试一试，参与进来

想了解更多，有很多资源可以查阅。

- 看看[用户指南](https://gateway-api.sigs.k8s.io/v1alpha1/guides/getting-started/)，了解能覆盖哪些用例。
- 试用一个[现有的 Gateway controller](https://gateway-api.sigs.k8s.io/implementations/)
- 或者[参与进来](https://gateway-api.sigs.k8s.io/contributing/community/)，帮助设计并影响 Kubernetes 服务网络的未来！

---

## 总结

- **Ingress 的问题不是功能少，而是扩展点错了位置。** 注解是字符串，没有 schema、没有校验、没有跨实现约定，能力一旦超出 host/path 就只能各写各的，于是「标准化」在五年后走向碎片化。
- **Gateway API 的核心创新是切分职责，而不是增加字段。** GatewayClass / Gateway 属于平台侧，掌握 listener、TLS 与 `namespaces.from` 这类信任边界；Route 属于业务侧，只在本命名空间内表达匹配与分流。
- **绑定是双向的，权限收敛在 Gateway 一侧。** Route 声明 `kind` 与 label，Gateway 用 selector 与命名空间范围决定接纳谁；没有 Gateway 的许可，Route 写出来也不会生效。
- **一致性级别是给实现方的合同。** core 必须支持，extended 支持才可移植，custom 不作承诺——这比 Ingress 那种「看 controller 心情」的注解生态更容易做长期规划。
- **Alpha 不等于不能用，但要有回退方案。** 文中 API 版本是 `networking.x-k8s.io/v1alpha1`，字段名（如 `forwardTo`）在后续版本中已发生变化，照抄本文 YAML 到新版本集群上大概率报错，落地前请对照所用 controller 支持的版本。
