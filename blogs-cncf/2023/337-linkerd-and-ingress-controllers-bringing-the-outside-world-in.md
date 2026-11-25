# Linkerd 与 ingress controller：把外部世界接进来

> 原文标题：Linkerd and ingress controllers: bringing the outside world in
> 原文链接：https://www.cncf.io/blog/2023/03/15/linkerd-and-ingress-controllers-bringing-the-outside-world-in/
> 发布日期：2023-03-15

---

## 核心要点

- 对 Linkerd 而言 ingress controller 就是网格里一个普通工作负载，注入后照常获得 mTLS 与指标；对 controller 而言 Linkerd 基本不可见——这是两者能自由组合的原因。
- 必须用 `config.linkerd.io/skip-incoming-ports` 跳过 **容器实际监听的端口**（如 `targetPort: 8080`），跳过 Service 的 `port: 80` 无效；否则所有入站连接的源 IP 都会变成本地 Linkerd 代理。
- ingress controller 必须把流量路由到 **Service IP**，而不是 Endpoints（Pod IP）；`ingress-nginx` 需要注解 `nginx.ingress.kubernetes.io/service-upstream: "true"` 才会这么做。
- 只能路由到 Endpoints 的 controller 得改用 `linkerd.io/inject: ingress` 注入，但优先方案仍是改配置让它走 Service。
- Emissary-ingress 默认路由到 Service，装上、注入、结束；Envoy Gateway（文中版本 0.3.0）的数据面 Deployment 是控制面临时创建的，最有效的做法是在 `envoy-gateway-system` namespace 上打注入注解。

## 导读

只要在云原生里干活，你就躲不开 **Ingress 问题**：怎么让集群外的用户用上集群内的服务？这一问题由一整类叫做 ingress controller 的软件来回答，它们贴着集群边缘、直接暴露在互联网上，同时负责 L4/L7 路由、TLS 终止，往往还兼职认证、限流、熔断。这篇文章不比较哪个 controller 更好，而是回答一个更实际的问题：Linkerd 怎么和它们一起工作。答案可以浓缩成两句话——对 Linkerd 来说 controller 只是普通工作负载，对 controller 来说 Linkerd 基本不存在。真正容易踩坑的细节只有两个：跳过哪个端口、路由到 Service 还是 Endpoints。弄明白这两点，Emissary-ingress、NGINX、Envoy Gateway 都能开箱配合。

---

*本文基于我最近在 Buoyant 的 [Service Mesh Academy](https://buoyant.io/service-mesh-academy) 上做的一场 workshop。如果觉得有意思，可以看[完整录像](https://buoyant.io/service-mesh-academy/linkerd-and-ingress-controllers)！*

不管你在云原生世界里做什么，你首先都要解决 *Ingress 问题*：怎么让集群外的用户用上集群内的（部分）服务？有一整类工具专门解决这个问题，统称为 *ingress controller*，我们下面快速看一下它们，以及 Linkerd 如何与它们配合。

## Ingress Controller

「ingress controller」是一个宽泛的叫法，指运行在 Kubernetes 中、负责把外部世界的访问引入集群的软件。ingress controller 有很多种，各有强弱，但它们都必须提供一些基本能力：

- 第一，它们都位于集群的最边缘，直接暴露在互联网上。这意味着它们*全都*必须对安全格外小心。
  - 这里常见的模型是：ingress controller 关联一个 `LoadBalancer` 类型的 Kubernetes Service，让集群可以把来自外部的流量直接路由到 ingress controller，同时仍然阻断对其他服务的访问。
- 第二，它们都提供控制外部请求如何路由的方式。通常它们在第 7 层提供精细控制，很多也支持一定的第 4 层路由。
  - 第 7 层的一个例子可能是「把所有 `path` 以 `/foo/` 开头的 HTTP 请求路由到我的 `foo` 服务」。
  - 第 4 层的一个例子可能是「把所有进入 1234 端口的 TCP 流量路由到我的 `bar` 服务」。

用户配置路由的方式在不同 ingress controller 之间差异可以非常大。

- 第三，ingress controller 通常还具备终止与发起 TLS 连接的能力。这让它们在桥接集群内外两个安全域时扮演重要角色。
- 最后，最流行的 ingress controller 还提供用户认证、限流、熔断等功能，这类 ingress controller 你可能会听到有人称之为 *API Gateway*。

## Ingress Controller 与 Linkerd

Linkerd 通常能与绝大多数 ingress controller 良好配合——你可以自由选择最适合自己的用户和应用的那一个。原因在于：对 Linkerd 来说，ingress controller 只是网格里另一个工作负载；而对 ingress controller 来说，Linkerd（通常）是不可见的。

{{< figure src="/images/posts/cncf/337-linkerd-and-ingress-controllers-bringing-the-outside-world-in/01-ingress-path.svg"
    caption="流量进入集群的路径：ingress controller 被注入到网格里，出方向由 Linkerd 代理接管，入方向则按需跳过端口以保留客户端 IP。" >}}

### ingress controller 只是网格里另一个工作负载

Linkerd 与其他一些网格的一个显著区别是：从 Linkerd 的视角看，ingress controller 几乎没有任何特殊之处，它只是网格里的一个工作负载。至于它能接收来自外部世界的流量，这一点几乎无关紧要：你依然要把它注入网格，它依然会自动获得 mTLS 和指标，Linkerd 的常规功能也依然全部可用。

它与其他工作负载*确实*可能不同的一点是：你多半需要告诉 Linkerd 跳过 ingress controller 的入站端口。如果不这么做，ingress controller 就看不到入站连接的 IP 地址：每条连接看起来都源自从 Linkerd 代理。

要跳过入站端口，使用 `config.linkerd.io/skip-incoming-ports` 注解。注意必须使用 ingress controller 真正监听的端口，而不是客户端看到的端口！例如，如果你的 ingress controller 位于这样一个 Service 之后：

```
apiVersion: v1
kind: Service
metadata:
  name: myservice
spec:
  type: LoadBalancer
  ports:
  - name: http
    port: 80
    protocol: TCP
    targetPort: 8080
```

那么你需要写 `config.linkerd.io/skip-incoming-ports: 8080`——试图跳过入站端口 80 不会有任何效果。

> 💡 **译注**：为什么跳 `80` 没用？Linkerd 的注入是靠 `iptables` 在 Pod 的网络命名空间里把入站流量重定向到本地代理，所以它能识别的只有**容器内实际监听的端口**（这里是 `targetPort: 8080`）。Service 的 `port: 80` 只是 kube-proxy 在节点上做的一次端口映射，等流量进入 Pod 时早就不存在了。这也是为什么这个注解一旦写错，症状不是报错，而是 controller 日志里所有来源 IP 都变成 `127.0.0.1`——按 IP 做限流或审计的规则会静默失效。

### Linkerd（基本）不可见

从 ingress controller 的视角看，Linkerd 基本不可见，只有一个非常重要的前提：ingress controller 应该路由到 *Service*，而不是 Service 的 *endpoints*。这里的 Kubernetes 术语容易让人混淆，请耐心听我说几句。

一个 Kubernetes Service 资源——略去很多细节——把集群 DNS 中的一个名字与一组 Pod 关联起来。每个 Pod 有自己的 IP，Service 本身也有自己的 IP，且与任何 Pod 的 IP 都不同。这些 Pod 的 IP 地址统称为该 Service 的 *endpoints*。

（更让人糊涂的是，Kubernetes 还有名为 Endpoints 和 EndpointSlice 的资源，但这里我们说的「endpoints」指的是那组 Pod IP。）

Linkerd 期望发往某个 Service 的连接先送到该 Service 的 IP 地址，而*不是*直接送到它的某个 endpoint。你的 ingress controller 可能需要专门配置才能做到这一点。有些 ingress controller *只能*路由到 endpoints：这些就得用 `linkerd.io/inject: ingress` 而不是 `linkerd.io/inject: enabled` 来注入——但若有可能，把 ingress controller 配置成路由到 Service 要好得多。

{{< figure src="/images/posts/cncf/337-linkerd-and-ingress-controllers-bringing-the-outside-world-in/02-service-vs-endpoints.svg"
    caption="两种路由目标的差别：路由到 Service 时 Linkerd 在客户端侧完成服务发现；路由到 Endpoints 则绕过 Service，需要降级为 ingress 注入模式。" >}}

> 💡 **译注**：为什么 Linkerd 一定要走 Service IP？因为它的服务发现（以及基于目标 Service 的策略、指标、mTLS 身份）都发生在「出站连接要发往哪个 Service」这一步。若 controller 自己把 Pod IP 解析出来，Linkerd 只看到「发往某个 IP:port 的连接」，Service 这一层的语义就丢了，只能退化成 `ingress` 模式——代价是入站流量也全量经过代理，客户端 IP 与端口跳过等配置随之失效。

## 一些具体例子

我们简单聊三个具体的 ingress controller 与 Linkerd 的配合：Emissary-ingress、NGINX 和 Envoy Gateway。

### Emissary-ingress

[Emissary-ingress](https://www.getambassador.io/products/api-gateway) 是一个开源的、Kubernetes 原生的自助式 API Gateway。它是 CNCF 孵化项目，用自己的 CRD（例如 [`Mapping`](https://www.getambassador.io/docs/emissary/latest/topics/using/intro-mappings) CRD）来配置，自 2017 年那点不起眼的起步以来已被广泛采用。

说实话，把 Emissary 与 Linkerd 搭配没什么可多讲的：它基本就是开箱可用。[安装 Emissary](https://www.getambassador.io/docs/emissary/latest/tutorials/getting-started)，把它注入网格，然后就……完事了。由于 Emissary 默认路由到 Service，那块也没有特别要做的。唯一值得考虑的是：如果你希望 Emissary 关注客户端 IP 地址，就必须记得跳过 Emissary 的入站端口。

### NGINX

[NGINX](https://nginx.org/) 是一个开源的 API Gateway 和 Web 服务器，实际上比 Kubernetes 还早，它也是最早的 Kubernetes ingress controller 之一 [`ingress-nginx`](https://docs.nginx.com/nginx-ingress-controller/) 的基础。`ingress-nginx` 用 Kubernetes Ingress 资源配置，至今在 Kubernetes 世界里仍被广泛使用。

把 `ingress-nginx` 与 Linkerd 一起部署时，最重要的一点是：它默认会路由到 *endpoints*，而这不是你想要的。要让 `ingress-nginx` 路由到 *Service*，需要在 Ingress 资源上加一个注解：

```
nginx.ingress.kubernetes.io/service-upstream: "true"
```

做完这一步，安装并把 `ingress-nginx` 纳入网格就应该很直接了。同样，你多半也还想跳过入站端口。

### Envoy Gateway

[Envoy Gateway](https://gateway.envoyproxy.io/) 是一个*极其*新的 ingress controller。它属于 [Envoy proxy](https://envoyproxy.io/) 这个 CNCF 项目，而 Envoy 正是两个不同的 CNCF API Gateway（Emissary 与 Contour）的内核。2021 年，来自 Emissary、Contour 和 Envoy 的人坐在一起，一致认为把所有相关方的力量汇聚到一个可扩展系统、作为后续构建的基础会更好：这个单一的可扩展系统就是 Envoy Gateway，它于 2022 年底首次发布。

更准确地说，Envoy Gateway *将会成为*那个单一的可扩展系统。在撰写本文时，Envoy Gateway 刚发布 0.3.0 版本，距离在功能上追平 Emissary 和 Contour 还有一段路要走。但它演进得很快，0.3.0 已经足够完整，可以看看它与 Linkerd 如何配合。

Envoy Gateway 用 [Gateway API](https://gateway-api.sigs.k8s.io/) 的 CRD 配置。关于 Gateway API 的 ingress controller，有一个有趣的实现细节：Gateway API 规范并不要求用户直接手工安装，而是把安装拆成两部分——用户安装的*控制面*，以及由控制面创建的*数据面*。

在 Envoy Gateway 的情况里，控制面会监听 Gateway 资源，并为每一个创建一套数据面 Deployment。每当某个 Gateway 资源发生变化，它对应的数据面 Deployment 就会重启。这些临时性的 Deployment 注入 Linkerd 网格会比较棘手：最有效的做法是在 `envoy-gateway-system` namespace 上打 `linker.io/inject` 注解（原文如此，应为 `linkerd.io/inject`），因为临时 Deployment 就是在那里创建的。（你也可以把 `config.linkerd.io/skip-incoming-ports` 注解放在那里。）

弄明白这一点之后，Envoy Gateway 与 Linkerd 配合得就很好。

## Linkerd 与 ingress controller

就像我开头说的，在云原生世界里你*一定*要解决 ingress 问题。Linkerd 对你究竟怎么解决它保持不可知，这让你可以自由选择适合自己情况和应用的 ingress controller，从而降低运维复杂度、减少应用上线所需的投入。

*如果你想深入了解这个话题，可以看 Service Mesh Academy 的 workshop [Linkerd and ingress controllers: Bringing the outside world in](https://buoyant.io/service-mesh-academy/kubernetes-mtls-with-linkerd)，动手实践我在这里讲的一切！另外，反馈永远欢迎——你可以在 [Linkerd Slack](https://slack.linkerd.io/) 上找到 `@flynn`。*

---

## 总结

- **心智模型只有一句**：ingress controller 只是网格里一个工作负载——注入它、照常享受 mTLS 和指标，不要为「它在集群边缘」发明特殊流程。
- **两个必查配置**：`config.linkerd.io/skip-incoming-ports` 要写**容器端口**（`targetPort`）而不是 Service 端口；路由目标必须是 Service 而不是 Endpoints。
- **不同 controller 的差异只体现在默认行为**：Emissary 默认走 Service，`ingress-nginx` 默认走 Endpoints（需一个注解纠正），Envoy Gateway 的难点在临时数据面 Deployment 的注入位置。
- **`linkerd.io/inject: ingress` 是兜底而非首选**：它让入站流量也全量过代理，客户端 IP、端口跳过等能力随之打折，只在 controller 无法改配置时使用。
- **这套组合的好处是解耦**：Linkerd 对 ingress 实现不可知，团队可以按业务需要换 controller，而不必跟着换网格。
