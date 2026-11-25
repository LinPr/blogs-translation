# Gateway API v1.6：TCPRoute 与 UDPRoute 转为 Standard

> 原文标题：Gateway API v1.6: TCPRoute and UDPRoute Graduate to Standard
> 原文链接：https://kubernetes.io/blog/2026/08/03/gateway-api-v1-6-release/
> 发布日期：2026-08-03
> 原文作者：Beka Modebadze（Google）、Ricardo Katz（Red Hat）

---

## 核心要点

- Gateway API v1.6.0 于 2026 年 6 月 30 日发布：`TCPRoute` 与 `UDPRoute` 从 Experimental 转入 Standard，API 版本升到 `v1`，`v1alpha2` 从本版起弃用。
- 裸 L4 流量（数据库、DNS、VoIP、游戏、IoT 遥测）终于有了可移植的接入方式，不必再退化成带实现方特定 CRD 的 Service。
- 路由只看协议和端口，不做任何 L7 解析：Gateway 侧的 listener 决定端口，`TCPRoute`/`UDPRoute` 用 `parentRefs` 挂上去，把流量转到后端 Service 的端口。
- 实验性资源迁到独立 API 组 `gateway.networking.x-k8s.io`，类型名加 `X` 前缀（如 `XBackend`、`XMesh`），转正时改名并去掉前缀。
- 新的 `XBackend` 是 Service 的通用装饰器，首版支持 `ExternalHostname` 目的地，主要服务于 egress 场景；它是实验性 API，不要用于生产。
- 发布当天通过 v1.6 一致性测试的实现有 6 个：Agentgateway、Airlock Microgateway、GKE Gateway、kgateway、NGINX Gateway Fabric、Traefik Proxy。

## 导读

Gateway API 过去只解决了 HTTP 与 TLS 这类七层流量的标准化，跑在原始 TCP/UDP 上的工作负载（数据库、DNS、VoIP、游戏、IoT 遥测）没有可移植的接入方式，只能退回 Service 或某个实现方私有的 CRD。v1.6 补上了这块拼图：`TCPRoute` 与 `UDPRoute` 转 Standard。同时这一版做了一件影响更长远的事——把实验性资源从标准 API 组里彻底搬出去，用 API 组名而不是版本号来区分「实验」和「稳定」。读完你能判断要不要把 L4 入口交给 Gateway API，以及如何在 API 组这一层识别实验性资源。

---

Kubernetes SIG Network 社区很高兴地宣布 **Gateway API v1.6.0** 发布，它已于今年 6 月 30 日推出！

Gateway API 已成为 Kubernetes 中现代、面向角色且表达力强的服务网络的标准。在之前的版本中，Gateway API 为 HTTP 和 TLS 这类七层流量打下了生产级的基础。到了 1.6.0，Gateway API 迈出了重要一步：扩展了标准的四层协议路由，并为实验性创新划出了更清晰的 API 边界。

以下是 Gateway API v1.6.0 新内容的快速摘要：

- **TCPRoute 与 UDPRoute 转为 Standard**：原始 L4 TCP 与 UDP 流量路由在 `v1` API 版本中达到 GA 稳定性。
- **实验性 API 组分离**：实验性资源迁移到独立的 API 组（`gateway.networking.x-k8s.io`）并带 `X` 前缀，让「实验」与「标准」的边界一目了然。

下面进入细节。

## TCPRoute 与 UDPRoute 转为 Standard

负责人：[Nick Young](https://github.com/youngnick)、[Ricardo Katz](https://github.com/rikatz)、[Zac Nixon](https://github.com/zac-nixon)

- [GEP-2644 - TCPRoute](https://gateway-api.sigs.k8s.io/geps/gep-2644/)
- [GEP-2645 - UDPRoute](https://gateway-api.sigs.k8s.io/geps/gep-2645/)

在此之前，Gateway API 只为 HTTP 与 TLS 流量提供了稳定的路由模型。那些在 TCP 或 UDP 之上使用原始协议的工作负载——数据库、DNS、VoIP、游戏、IoT 遥测——没有可移植的方式接入 Gateway。用户要么退回到普通的 Kubernetes Service，要么使用某个实现方私有的 CRD，而这种 CRD 无法在不同 Gateway controller 之间迁移。

[TCPRoute](https://gateway-api.sigs.k8s.io/guides/user-guides/tcp/) 与 [UDPRoute](https://gateway-api.sigs.k8s.io/guides/user-guides/udp/) 补上了这个缺口：它们仅依据协议和端口把流量路由到后端，不需要任何 L7 感知。本次发布中，两者都从 Experimental channel 毕业进入 Standard，并迁移到 `v1` API 版本。它们的 `v1alpha2` 版本自 v1.6 起弃用，并将在未来版本中移除。

### 工作原理

Gateway 需要一个允许挂载 TCPRoute 的 listener：

```
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: example-gateway
spec:
  gatewayClassName: example-gateway-class
  listeners:
    - name: foo
      protocol: TCP
      port: 12345
      allowedRoutes:
        kinds:
          - kind: TCPRoute
```

然后一个 TCPRoute 挂到该 listener 上，把流量转发到后端：

```
apiVersion: gateway.networking.k8s.io/v1
kind: TCPRoute
metadata:
  name: tcp-app
spec:
  parentRefs:
    - name: example-gateway
      sectionName: foo
  rules:
    - backendRefs:
        - name: my-foo-service
          port: 6000
```

到达 Gateway `12345` 端口的流量会被代理到 `my-foo-service` 端口 `6000` 的 endpoint 上。如果在 `parentRefs` 中省略 `sectionName` 和 `port`，该路由会挂到 Gateway 上所有的 TCP listener，而不是某一个。

UDPRoute 遵循同样的模式，只是把 listener 的协议和路由的 kind 换掉：

```
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: example-gateway
spec:
  gatewayClassName: example-gateway-class
  listeners:
    - name: foo
      protocol: UDP
      port: 12345
      allowedRoutes:
        kinds:
          - kind: UDPRoute
---
apiVersion: gateway.networking.k8s.io/v1
kind: UDPRoute
metadata:
  name: udp-app
spec:
  parentRefs:
    - name: example-gateway
      sectionName: foo
  rules:
    - backendRefs:
        - name: my-foo-service
          port: 6000
```

下图是这两份清单背后的挂载关系：

{{< figure src="/images/posts/kubernetes/752-gateway-api-v1-6-release/01-l4-routing.svg"
    caption="L4 路由模型：listener 用 protocol + port 声明入口，allowedRoutes 放行对应 kind，路由通过 parentRefs 的 sectionName 精确挂到某个 listener，再由 backendRefs 指向后端 Service。" >}}

> 💡 **译注**：为什么 L4 路由「不做 L7 解析」反而是关键设计？HTTPRoute 能按 path、header、query 匹配，是因为它必须看懂 HTTP 报文；而 TCPRoute/UDPRoute 只看 `parentRefs`（挂哪）和 `backendRefs`（转给谁），意味着转发可以做到零拷贝、零协议解析，也就能承载任意自定义协议——包括加密流量和二进制协议。代价是**没有路径级语义**：一个 listener 上一个端口只能对应一组后端，想在 L4 上做「按域名分流」是做不到的，那属于 HTTPRoute 或 TLSRoute 的职责。

## XBackend 进入 Experimental

负责人：[Keith Mattix II](https://github.com/keithmattix)

- [GEP-4894 - Backend Resource](https://github.com/kubernetes-sigs/gateway-api/issues/4894)

Gateway API v1.6 引入了新的 `XBackend` 资源，它是 Gateway API 中面向 Service（以及其他后端类型）的通用装饰器。

Service 资源出色、稳定且灵活，但这份灵活性也有代价：它产生了很多 Gateway API 必须处理的边界情况，而它的稳定性又使得无法往 Service 里添加新概念。

`XBackend` 资源基于上游 [`EndpointSelector` KEP](https://github.com/kubernetes/enhancements/issues/6116) 中的想法，新增了一个 Gateway API 原生的对象：它仍然指向后端应用，同时允许社区扩展它，去处理那些用 Service 处理起来困难或危险的场景。

XBackend 的第一个版本支持 `ExternalHostname` 目的地。这类目的地出于「混淆代理（confused deputy）」攻击的可能性，被 Gateway API 排除在 Service 支持范围之外。

对 XBackend 来说，这项支持属于 Extended/Optional 特性，实现方和用户可以在理解安全取舍之后自行选择加入。

这项支持对 egress 场景非常有用（这类场景最常用于集群内托管的 agentic 工作负载），社区也正在 GEP 中推进把「用于 Egress 的 Gateway」正式化（仍在进行中，敬请期待！）

**XBackend API 是实验性的，其行为可能变化，不要假定它已可用于生产。**

下面是一个带 ExternalName 后端的 Gateway 示例，可用于向云端 AI API 做 egress：

```
# Gateway-level TLS remains authoritative for incoming connections
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
spec:
  listeners:
  - name: https
    protocol: HTTPS
    tls:
      certificateRefs:
      - name: gateway-cert
---
# Backend resource for external destination
apiVersion: gateway.networking.x-k8s.io/v1alpha1
kind: XBackend
metadata:
  name: ai-provider-api
  namespace: ai-apps
spec:
  type: ExternalHostname
  externalHostname:
    hostname: api.ai-provider.com

---
# HTTPRoute referencing XBackend
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
spec:
  rules:
  - backendRefs:
    - name: ai-provider-api
      kind: XBackend
      group: gateway.networking.x-k8s.io
```

社区也在推进把 Session Persistence 配置从 `XBackendTrafficPolicy` 移到 `XBackend` 中，同时还有其他用例，例如重试、TLS 发起（TLS origination）这类更适合按应用而非按 Route 配置的能力。

> 💡 **译注**：为什么 `ExternalHostname` 在 Service 里是被禁止的，却要在 XBackend 里放开？Gateway API 的设计者担心的是**混淆代理**：如果任何人都能把后端指向一个任意外部主机名，那么一个只有「创建 HTTPRoute」权限的低权限用户，就能借 Gateway 的共享出口和它的凭据把集群变成开放的代理跳板。所以这项能力被明确标为 Extended/Optional——集群管理员必须显式开启，并且清楚自己授予了什么权限。这也是为什么 egress 场景要先有 GEP 去规范它，而不是直接在 Service 上加字段。

## 实验性资源迁出标准 API 组

以前，实验性资源与标准资源共用同一个 API 组——`gateway.networking.k8s.io`——只靠 `v1alpha2` 这类版本号来区分。TCPRoute 与 UDPRoute 是最后一批在这个方案下毕业的资源。

今后，新的实验性资源定义在独立的组 `gateway.networking.x-k8s.io` 中，其 API 类型名带 `X` 前缀——例如 XBackend 与 XMesh。当其中之一转为 Standard 时，它会被重命名进 `gateway.networking.k8s.io` 组并去掉 `X` 前缀，就像 XMesh 预期会变成 Mesh 那样。

这种分离让「实验 / 标准」的边界在 API 组这一层就变得明确，而不是只依赖版本号字符串。

## 接下来与如何参与

TCPRoute 与 UDPRoute 转为 Standard，是把 Gateway API 做成一套完整、通用的 ingress 与 mesh 网络 API（覆盖 Kubernetes 工作负载的四层与七层协议）过程中的一个重要里程碑。

### 试用

你现在就可以用你常用的 Gateway controller 实现来使用 Gateway API v1.6.0：

- 查阅 [Gateway API Documentation](https://gateway-api.sigs.k8s.io/)，其中有详细的指南与 API 参考。
- 查看 [v1.6.0 Release Notes](https://github.com/kubernetes-sigs/gateway-api/releases/tag/v1.6.0)，了解 CRD 安装与变更的完整细节。

Gateway API 依赖一套广泛的一致性测试来确保所有实现之间行为一致、可移植。以下是截至本文发布当天与 v1.6 一致的实现：

- [Agentgateway](https://github.com/kubernetes-sigs/gateway-api/tree/main/conformance/reports/v1.6/agentgateway-agentgateway)
- [Airlock Microgateway](https://github.com/kubernetes-sigs/gateway-api/tree/main/conformance/reports/v1.6/airlock-microgateway)
- [GKE Gateway](https://github.com/kubernetes-sigs/gateway-api/tree/main/conformance/reports/v1.6/gke-gateway)
- [kgateway](https://github.com/kubernetes-sigs/gateway-api/tree/main/conformance/reports/v1.6/kgateway)
- [NGINX Gateway Fabric](https://github.com/kubernetes-sigs/gateway-api/tree/main/conformance/reports/v1.6/nginx-nginx-gateway-fabric)
- [Traefik Proxy](https://github.com/kubernetes-sigs/gateway-api/tree/main/conformance/reports/v1.6/traefik-traefik)

### 参与进来

Gateway API 是一个开放的、由社区驱动的项目，构建于 Kubernetes SIG Network 之下。我们欢迎所有人的贡献、反馈与参与！

- **加入 Slack 频道**：加入 [Kubernetes Slack](https://slack.k8s.io/) 上的 `#sig-network-gateway-api`。
- **参加社区会议**：我们每周举行社区会议。会议时间与议程见 [SIG Network Calendar](https://www.kubernetes.dev/community/community-groups/sigs/network/)。
- **在 GitHub 上贡献**：提交 issue、提议增强（GEP）或提交 PR，地址是 [kubernetes-sigs/gateway-api](https://github.com/kubernetes-sigs/gateway-api)。

### 致谢

衷心感谢所有贡献者、评审者、维护者以及实现方作者，是你们的辛勤工作让 Gateway API v1.6.0 成为可能！

---

## 总结

- **L4 入口的缺口补上了**：`TCPRoute`/`UDPRoute` 在 `v1` 中稳定，路由只看协议 + 端口，不解析应用层；新清单请直接用 `gateway.networking.k8s.io/v1`，别再写 `v1alpha2`。
- **挂载关系是理解 L4 路由的关键**：listener 声明 `protocol` + `port`，`allowedRoutes.kinds` 放行路由类型，路由用 `parentRefs.sectionName` 精确挂到某个 listener；省略 `sectionName` 和 `port` 就挂到该协议的所有 listener——这一点在多 listener Gateway 上容易踩坑。
- **API 组现在是「稳定 vs 实验」的第一判据**：`gateway.networking.k8s.io` 是标准，`gateway.networking.x-k8s.io` 加 `X` 前缀是实验；今后版本号字符串不再是唯一线索。
- **`XBackend` 不要用于生产**：它首版只有 `ExternalHostname`，且该能力是 Extended/Optional，需要实现方与管理员显式开启；它的价值在于给 egress 与 per-app 配置找到了一个不被 Service 稳定性绑死的落点。
- **选实现要看一致性报告**：迁移前先在 v1.6 的 conformance reports 里确认你的 Gateway controller 在列，否则 Standard 资源可能只是「API 稳定」而非「行为可用」。
