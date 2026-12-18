# Gateway API v1.2：WebSocket、超时、重试，还有更多

> 原文标题：Gateway API v1.2: WebSockets, Timeouts, Retries, and More
> 原文链接：https://kubernetes.io/blog/2024/11/21/gateway-api-v1-2/
> 发布日期：2024-11-21
> 原文作者：Gateway API Contributors

---

## 核心要点

- Gateway API v1.2 于 2024 年 10 月 3 日发布，原文称有四组特性升入 **Standard 通道（GA）**，正文详列的是 HTTPRoute `timeouts`、Gateway `infrastructure` 标签/注解、后端 `appProtocol` 协议协商三项。
- 两个破坏性变更必须先处理：**GRPCRoute 与 ReferenceGrant 的 `v1alpha2` 版本被彻底移除**，Experimental 的 `.status.supportedFeatures` 从字符串列表改成对象列表。
- Experimental 通道新增：`rules` 规则命名、HTTPRoute 计数重试（`retry` 的 `codes`/`attempts`/`backoff`）、按百分比或分数镜像流量（`percent: 42` 或 `fraction`）。
- 后端 TLS 补了三块：Gateway 新增 `backendTLS` 指定客户端证书、BackendTLSPolicy 新增 `subjectAltNames`（对 SPIFFE 这类 URI SAN 尤其关键）与 `options`。
- 项目首次跑通四阶段新发布流程（Scoping → GEP 评审 → API 精修 → RC），v1.3 已完成立项、预计 2025 年 1 月底发布。
- 不需要升级 Kubernetes：集群为 **1.26 或更高**即可；发布时已有 5 个实现（Cilium、Envoy Gateway、Istio、Kong、Traefik）通过 v1.2 一致性测试。

## 导读

Gateway API 的版本节奏在 2024 年开始加快，v1.2 是 2023 年 10 月 GA 之后的第二个标准通道版本。这篇文章要回答的是：这一版给生产环境补上了哪些「本来就该有」的能力，以及升级时会在哪里被卡住。结论是超时、基础设施标签透传、后端协议协商三项进入 Standard，重试与流量镜像仍留在 Experimental，同时两个破坏性变更要求你先确认控制器实现已经支持 v1 资源。读完你能判断这次升级该先改什么、哪些字段现在可以放心写进 manifest。

---

Kubernetes SIG Network 很高兴宣布 [Gateway API](https://gateway-api.sigs.k8s.io/) v1.2 正式可用！这一版 API 于 10 月 3 日发布，我们也很高兴地报告：目前已经有多个符合该版本的实现可供你试用。

Gateway API v1.2 为 *Standard 通道*（Gateway API 的 GA 发布通道）带来了若干新特性，引入了一些新的实验性特性，并开启了全新的发布流程——但它同时带来了两个破坏性变更，需要你格外小心。

## 破坏性变更

### 移除 GRPCRoute 与 ReferenceGrant 的 `v1alpha2`

既然 GRPCRoute 和 ReferenceGrant 的 `v1` 版本已经毕业进入 Standard，旧的 `v1alpha2` 版本就从 Standard 与 Experimental 两个通道中一并移除了，目的是减轻长期并存旧版本给 Gateway API 社区带来的维护负担。

在升级到 Gateway API v1.2 之前，你需要确认所有 Gateway API 实现都已经升级为支持这些资源的 v1 API 版本，而不是 v1alpha2。注意：即使你在 YAML manifest 里一直写的是 v1，某个控制器仍可能还在用 v1alpha2，这会让它在本次升级中失败。此外，Kubernetes 本身也会花不少力气阻止你删除它认为你正在使用的 CRD 版本：关于如何安全升级的更多信息，请查看[发布说明](https://github.com/kubernetes-sigs/gateway-api/releases/tag/v1.2.0)。

> 💡 **译注**：这里的坑不在 manifest，而在**控制器二进制**。CRD 的 `v1alpha2` 被移除后，API server 不再接受该版本的读写；如果一个旧版控制器（比如没跟着升级的 Envoy Gateway）仍硬编码用 `v1alpha2` 的 client 去 watch/match GRPCRoute，它不会「自动回退到 v1」，而是直接报错、对应资源的路由从此失效。所以升级顺序应该是先升控制器、确认它用的是 v1，再升 CRD。

### `.status.supportedFeatures` 的变更（experimental）

还有一个规模小得多的破坏性变更：Gateway 里的 `.status.supportedFeatures` 现在是对象列表，而不再是字符串列表。这些对象只有一个 `name` 字段，所以从字符串迁移过来很直接，但改成对象为将来留出了大得多的灵活性。该字段目前尚未出现在 Standard 通道中。

## 毕业进入 Standard 通道

Gateway API 1.2.0 把四组特性毕业进入 Standard 通道，这意味着它们现在可以被视为普遍可用。被纳入 Standard 发布通道代表项目对这批 API 表面有很高的信心，并给出向后兼容的保证。当然，与任何其他 Kubernetes API 一样，Standard 通道的特性可以随时间以向后兼容的方式继续演进，我们也确实期待未来对这些新特性做进一步打磨。关于这一切如何运作的更多信息，请参阅 [Gateway API 版本策略](https://gateway-api.sigs.k8s.io/concepts/versioning/)。

### HTTPRoute 超时

[GEP-1742](https://gateway-api.sigs.k8s.io/geps/gep-1742/) 把 `timeouts` 段落引入 HTTPRoute，允许为 HTTP 流量配置基础超时。这是一个简单但对 HTTP 韧性至关重要的特性，现在已经进入 Standard。

例如，下面这个 HTTPRoute 配置为发往 `/face` 路径的流量设置了 300ms 超时：

```
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: face-with-timeouts
  namespace: faces
spec:
  parentRefs:
    - name: my-gateway
      kind: Gateway
  rules:
  - matches:
    - path:
        type: PathPrefix
        value: /face
    backendRefs:
    - name: face
      port: 80
    timeouts:
      request: 300ms
```

更多信息请参阅 [HTTP 路由](https://gateway-api.sigs.k8s.io/guides/http-routing/)文档。（注意：这只适用于 HTTPRoute 超时；GRPCRoute 超时目前还不属于 Gateway API。）

### Gateway 基础设施的标签与注解

Gateway API 的各项实现负责创建让每个 Gateway 真正工作所需的后端基础设施。例如，跑在 Kubernetes 集群里的实现通常会创建 Service 和 Deployment，而基于云的实现可能会创建云负载均衡器资源。在很多场景下，能把这些标签或注解透传到这些生成出来的资源上会很有帮助。

在 v1.2.0 中，Gateway 的 `infrastructure` 段落移入 Standard 通道，允许你为 Gateway API 控制器创建的基础设施指定标签与注解。例如，如果你的 Gateway 基础设施运行在集群内，可以用下面这段 Gateway 配置同时开启 Linkerd 和 Istio 的注入，让这些基础设施更容易被纳入你已经安装的服务网格：

```
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: meshed-gateway
  namespace: incoming
spec:
  gatewayClassName: meshed-gateway-class
  listeners:
  - name: http-listener
    protocol: HTTP
    port: 80
  infrastructure:
    labels:
      istio-injection: enabled
    annotations:
      linkerd.io/inject: enabled
```

更多信息请参阅 [`infrastructure` API 参考](https://gateway-api.sigs.k8s.io/reference/spec/#gateway.networking.k8s.io/v1.GatewayInfrastructure)。

### 后端协议支持

自 Kubernetes v1.20 起，Service 和 EndpointSlice 资源就支持一个稳定的 `appProtocol` 字段，允许用户声明 Service 所支持的第 7 层协议。随着 [KEP 3726](https://github.com/kubernetes/enhancements/tree/master/keps/sig-network/3726-standard-application-protocols) 的采纳，Kubernetes 现在支持三个新的 `appProtocol` 取值：

- `kubernetes.io/h2c`：明文 HTTP/2，如 [RFC7540](https://www.rfc-editor.org/rfc/rfc7540) 所述
- `kubernetes.io/ws`：明文 WebSocket，如 [RFC6445](https://www.rfc-editor.org/rfc/rfc6445) 所述
- `kubernetes.io/wss`：基于 TLS 的 WebSocket，如 [RFC6445](https://www.rfc-editor.org/rfc/rfc6445) 所述

在 Gateway API 1.2.0 中，对 `appProtocol` 的支持也进入了 Standard。举个例子，给定下面这个 Service：

```
apiVersion: v1
kind: Service
metadata:
  name: websocket-service
  namespace: my-namespace
spec:
  selector:
    app.kubernetes.io/name: websocket-app
  ports:
    - name: http
      port: 80
      targetPort: 9376
      protocol: TCP
      appProtocol: kubernetes.io/ws
```

那么一个把该 Service 作为 `backendRef` 的 HTTPRoute 就会自动把连接升级为 WebSocket，而不是假定这条连接是纯 HTTP。

> 💡 **译注**：为什么需要一个协议字段？因为 Gateway 拿到一个 Service 时只知道「80 端口、TCP」，它无从判断该用 HTTP/1.1 还是 HTTP/2 明文还是 WebSocket 去连后端。少了这条声明，网关只能靠猜或按 HTTP/1.1 发请求，WebSocket 的 `Upgrade` 握手就会失败。`appProtocol` 把这份信息放到 Service 上，让网关与 Service 的协议契约显式化——这也是它值得进 Standard 的原因：它不影响单个网关，而是让所有实现按同一套取值协商。

更多信息请参阅 [GEP-1911](https://gateway-api.sigs.k8s.io/geps/gep-1911/)。

## Experimental 通道的新增内容

### `*Route` 资源的规则命名

HTTPRoute 和 GRPCRoute 资源里的 `rules` 字段现在可以命名，以便更容易引用某条具体规则，例如：

```
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: multi-color-route
  namespace: faces
spec:
  parentRefs:
    - name: my-gateway
      kind: Gateway
      port: 80
  rules:
  - name: center-rule
    matches:
    - path:
        type: PathPrefix
        value: /color/center
    backendRefs:
    - name: color-center
      port: 80
  - name: edge-rule
    matches:
    - path:
        type: PathPrefix
        value: /color/edge
    backendRefs:
    - name: color-edge
      port: 80
```

日志或状态信息现在可以把这两条规则称为 `center-rule` 或 `edge-rule`，而不必被迫按索引引用它们。更多信息请参阅 [GEP-995](https://gateway-api.sigs.k8s.io/geps/gep-995/)。

### HTTPRoute 重试支持

Gateway API 1.2.0 为 HTTPRoute 引入了计数重试的实验性支持。例如，下面这个 HTTPRoute 配置会把发往 `/face` 路径的请求最多重试 3 次，两次重试之间间隔 500ms：

```
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: face-with-retries
  namespace: faces
spec:
  parentRefs:
    - name: my-gateway
      kind: Gateway
      port: 80
  rules:
  - matches:
    - path:
        type: PathPrefix
        value: /face
    backendRefs:
    - name: face
      port: 80
    retry:
      codes: [ 500, 502, 503, 504 ]
      attempts: 3
      backoff: 500ms
```

更多信息请参阅 [GEP-1731](https://gateway-api.sigs.k8s.io/geps/gep-1731)。

### HTTPRoute 基于百分比的镜像

Gateway API 长期以来一直支持[请求镜像](https://gateway-api.sigs.k8s.io/guides/http-request-mirroring/)（Request Mirroring）特性，它允许把同一个请求发送到多个后端。在 Gateway API 1.2.0 中，我们引入了基于百分比的镜像，允许你指定把某个百分比的请求镜像到另一个后端。例如，下面这个 HTTPRoute 配置会把 42% 的请求镜像到 `color-mirror` 后端：

```
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: color-mirror-route
  namespace: faces
spec:
  parentRefs:
  - name: mirror-gateway
  hostnames:
  - mirror.example
  rules:
  - backendRefs:
    - name: color
      port: 80
    filters:
    - type: RequestMirror
      requestMirror:
        backendRef:
          name: color-mirror
          port: 80
        percent: 42   # This value must be an integer.
```

还有一个 `fraction` 段落可以替代 `percent`，用于更精确地控制到底有多少流量被镜像，例如：

```
    ...
    filters:
    - type: RequestMirror
      requestMirror:
        backendRef:
          name: color-mirror
          port: 80
        fraction:
          numerator: 1
          denominator: 10000
```

这个配置会把万分之一（1 in 10,000）的请求镜像到 `color-mirror` 后端，在请求速率非常高时可能更合适。更多细节请参阅 [GEP-3171](https://gateway-api.sigs.k8s.io/geps/gep-3171)。

### 额外的后端 TLS 配置

本次发布包含三项与 Gateway 和工作负载（*后端*）之间通信的 TLS 配置相关的补充：

1. **Gateway 上新增 `backendTLS` 字段**
   这个新字段允许你指定 Gateway 连接后端时应该使用的客户端证书。
2. **BackendTLSPolicy 上新增 `subjectAltNames` 字段**
   以前 `hostname` 字段同时承担两件事：配置 Gateway 发给后端的 SNI，*以及*规定证书应该提供什么身份。当新的 `subjectAltNames` 字段被指定时，只要证书匹配其中任意一个 SAN 就被视为有效。这对 SPIFFE 尤其关键，因为基于 URI 的 SAN 未必是合法的 SNI。
3. **BackendTLSPolicy 上新增 `options` 字段**
   类似 Gateway Listener 上的 TLS options 字段，我们认为同一套概念对后端 TLS 的 TLS 专属配置也会普遍有用。

更多信息请参阅 [GEP-3155](https://gateway-api.sigs.k8s.io/geps/gep-3155)。

## 更多变更

本次发布包含的完整变更列表，请参阅 [v1.2.0 发布说明](https://github.com/kubernetes-sigs/gateway-api/releases/tag/v1.2.0)。

## 项目进展

除了技术层面，v1.2 这次发布也标志着 Gateway API 项目自身生命周期里的几个里程碑。

### 发布流程改进

Gateway API 从来就不是一个静态 API，随着越来越多项目把它当作构建基础，把 Gateway API 的发布变得更有可预测性已经变得刻不容缓。为此，我们很高兴——也有点紧张！——地宣布我们正式确立了一套新的发布流程：

- **范围确定（Scoping，4–6 周）**：维护者与社区共同确定本次发布要包含哪些特性。这里特别强调把特性*移出* Experimental 通道——理想情况是移入 Standard，但也可能是直接删除。
- **GEP 迭代与评审（5–7 周）**：贡献者为被纳入本次发布的特性撰写或更新 Gateway Enhancement Proposal（GEP），重点是在特性的设计与毕业标准上取得共识。
- **API 精修与文档（3–5 周）**：贡献者在 Gateway API 控制器中实现这些特性，并撰写必要的文档。
- **SIG Network 评审与候选版本（2–4 周）**：维护者拿到上游所需的评审、构建候选版本，并发布新版本。

Gateway API 1.2.0 是第一个采用新流程的版本，尽管任何新事物都难免有粗糙之处，我们认为它运行得不错。我们已经完成了 Gateway API 1.3 的 Scoping 阶段，预计在 2025 年 1 月底前后发布。

### `gwctl` 迁出

`gwctl` 这个 CLI 工具已经搬到它自己的仓库：<https://github.com/kubernetes-sigs/gwctl>。`gwctl` 已被证明是 Gateway API 社区的有价值工具；我们认为把它移到独立仓库会让维护和开发都更容易。一如既往，我们欢迎贡献——虽然仍处于实验阶段，`gwctl` 已经让使用 Gateway API 稍微轻松了一些，尤其对项目新人而言！

### 维护者变动

为项目自身的变更收个尾：我们很高兴宣布 [Mattia Lavacca](https://github.com/mlavacca) 加入了 Gateway API 维护者行列！同时我们也遗憾地宣布 [Keith Mattix](https://github.com/keithmattix) 卸任 GAMMA lead——令人高兴的是，[Mike Morris](https://github.com/mikemorris) 回到了这个岗位。我们感谢 Keith 所做的一切，也很兴奋 Mattia 和 Mike 的加入。

## 试一试

与其他 Kubernetes API 不同，你不需要升级到最新版本的 Kubernetes 才能用上最新版本的 Gateway API。只要你的集群是 Kubernetes 1.26 或更高，就能把这一版 Gateway API 跑起来。

想试用这套 API，请跟随我们的[入门指南](https://gateway-api.sigs.k8s.io/guides/)。截至本文写作时，已有五个实现符合 Gateway API v1.2。按字母序：

- [Cilium v1.17.0-pre.1](https://github.com/cilium/cilium)，Experimental 通道
- [Envoy Gateway v1.2.0-rc.1](https://github.com/envoyproxy/gateway)，Experimental 通道
- [Istio v1.24.0-alpha.0](https://istio.io)，Experimental 通道
- [Kong v3.2.0-244-gea4944bb0](https://github.com/kong/kubernetes-ingress-controller)，Experimental 通道
- [Traefik v3.2](https://traefik.io)，Experimental 通道

## 参与进来

有很多机会参与进来，帮助定义 Kubernetes 面向入口与服务网格的路由 API 的未来。

- 看看[用户指南](https://gateway-api.sigs.k8s.io/guides)，了解能覆盖哪些用例。
- 试用一个[现有的 Gateway 控制器](https://gateway-api.sigs.k8s.io/implementations/)。
- 或者[加入社区](https://gateway-api.sigs.k8s.io/contributing/)，和我们一起构建 Gateway API 的未来！

维护者想感谢*每一位*为 Gateway API 做出贡献的人，无论是提交代码、参与讨论、提出想法，还是一般的支持。没有这个专注而活跃的社区，我们不可能走到今天。

## 相关 Kubernetes 博客文章

- [Gateway API v1.1：服务网格、GRPCRoute，还有更多](https://kubernetes.io/blog/2024/05/09/gateway-api-v1-1/)
- [Gateway API v1.0 中的新实验性特性](https://kubernetes.io/blog/2023/11/28/gateway-api-ga/) 11/2023
- [Gateway API v1.0：GA 发布](https://kubernetes.io/blog/2023/10/31/gateway-api-ga/) 10/2023
- [推出 ingress2gateway：简化向 Gateway API 的升级](https://kubernetes.io/blog/2023/10/25/introducing-ingress2gateway/) 10/2023
- [Gateway API v0.8.0：引入服务网格支持](https://kubernetes.io/blog/2023/08/29/gateway-api-v0-8/) 08/2023

---

## 总结

- **先升控制器，再升 CRD**：`v1alpha2` 的 GRPCRoute / ReferenceGrant 是这次唯一的硬性阻断项，manifest 不用改，但控制器必须已经用 v1 客户端；升级顺序错了会表现为路由静默失效。
- **超时进 Standard 意味着可以依赖**：`timeouts.request` 有了向后兼容承诺，但它只管 HTTPRoute；GRPCRoute 的超时还不存在，别在 gRPC 场景照抄。
- **重试和流量镜像仍是 Experimental**：`retry.codes/attempts/backoff` 与 `percent`/`fraction` 很好用，但字段名和语义还可能调整，生产使用前先确认所用实现对版本的支持口径。
- **`appProtocol` 是网关与 Service 之间的协议契约**：它解决的是「网关如何知道该用 h2c 还是 WebSocket 连后端」，只覆盖三个标准取值，自定义协议仍需实现方约定。
- **后端 TLS 的三块补丁指向同一个方向**：`backendTLS` 管客户端证书、`subjectAltNames` 解耦 SNI 与身份、`options` 留给实现方扩展——SPIFFE 这类 URI SAN 场景从「配不了」变成「配得了」。
- **发布节奏开始可预测**：新流程把一次发布拆成 4–6 周立项、5–7 周 GEP、3–5 周实现、2–4 周 RC；1.3 已完成立项，节奏约为每年两个版本。
