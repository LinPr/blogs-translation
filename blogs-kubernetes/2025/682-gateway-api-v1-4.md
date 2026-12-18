# Gateway API 1.4：新特性一览

> 原文标题：Gateway API 1.4: New Features
> 原文链接：https://kubernetes.io/blog/2025/11/06/gateway-api-v1-4/
> 发布日期：2025-11-06

---

## 核心要点

- Gateway API v1.4.0 于 2025 年 10 月 6 日发布，在 Standard channel（GA 通道）新增三个特性：`BackendTLSPolicy`、`GatewayClass.status.supportedFeatures`、Route 的命名规则（named rules）。
- `BackendTLSPolicy` 补上了此前空缺的一段：Gateway 到后端的这一跳原先没有任何 API 能指定加密，现在可以声明 hostname、CA 证书引用（最多 8 份 PEM）或 `wellKnownCACertificates: "System"`，以及可选的 `subjectAltNames`。
- `supportedFeatures` 让 GatewayClass 在 `.status` 中声明实现支持哪些特性，conformance 测试套件据此自动选择用例，不再需要 `--supported-features` 这类手工 flag；Route 新增的可选 `name` 字段则让状态、可观测性、策略的 `sectionName` 引用与 `gwctl`/`jq` 等工具都能精确定位到某一条规则。
- 实验通道新增三个特性：HTTPRoute 的 `externalAuth` 过滤器（基于 Envoy ext_authz，支持 gRPC 与 HTTP）、`XMesh` 资源（mesh 级配置与特性发现）、Default Gateways（路由可自动绑定默认网关）。
- 一处安全修复值得注意：连接复用（connection coalescing）会让客户端用同一个 TLS 连接接入不同 listener，从而绕过第二个 listener 的 mTLS 要求；v1.4 改用 `.spec.tls` 的全局默认 + 按端口覆盖来解决，而不是靠 SNI 区分。
- 不兼容变更两项：GRPCRoute 的 `.spec` 字段变为必填（技术性破坏性变更）；实验性 CORS 的 `allowCredentials` 收紧为严格布尔值。

## 导读

Gateway API 1.4.0 的核心信号是「补齐」而非「扩张」：Standard 通道新增的三个特性分别补上了后端 TLS 的空白、实现能力声明的空白、路由规则可寻址性的空白。实验通道的三个特性则指向前瞻方向——外部鉴权、mesh 级配置、默认网关。此外这次发布还包含一个真正意义上的安全修复（连接复用绕过 mTLS）和两处破坏性变更，升级前必须核对。只要你跑 Kubernetes 1.26 或更高版本，就不需要升级集群即可用上这个版本的 Gateway API。

---

准备给 Kubernetes 网络来点狠活了？Kubernetes SIG Network 社区带来了 Gateway API 的正式可用（GA）版本 v1.4.0！该版本于 2025 年 10 月 6 日发布，进一步夯实了 Kubernetes 中现代、表达力强且可扩展的服务网络之路。

Gateway API v1.4.0 为 *Standard channel*（Gateway API 的 GA 发布通道）带来三个新特性：

- **BackendTLSPolicy：网关与后端之间的 TLS**
- **GatewayClass 状态中的 `supportedFeatures`**
- **Route 的命名规则（named rules）**

并引入三个新的实验性特性：

- **Mesh 资源：service mesh 配置**
- **Default Gateways：减轻配置负担**
- **HTTPRoute 的 `externalAuth` 过滤器**

## 晋升到 Standard Channel

### 后端 TLS 策略

负责人：[Candace Holman](https://github.com/candita)、[Norwin Schnyder](https://github.com/snorwin)、[Katarzyna Łach](https://github.com/kl52752)

GEP-1897：[BackendTLSPolicy](https://github.com/kubernetes-sigs/gateway-api/issues/1897)

[BackendTLSPolicy](https://gateway-api.sigs.k8s.io/api-types/backendtlspolicy) 是 Gateway API 的新类型，用于指定从 Gateway 到后端 Pod 这条连接的 TLS 配置。在 BackendTLSPolicy 出现之前，没有任何 API 规范能允许 Gateway 到后端这一跳使用加密流量。

`BackendTLSPolicy` 的 `validation` 配置要求一个 hostname。这个 `hostname` 有两个作用：它被用作连接后端时的 SNI 头；同时用于认证——后端出示的证书必须匹配这个 hostname，*除非*显式指定了 `subjectAltNames`。

如果指定了 `subjectAltNames`（SAN），`hostname` 就只用于 SNI，认证改为针对 SAN 进行。在这种情况下，如果你仍然需要针对 hostname 的值做认证，则**必须**把它加入 `subjectAltNames` 列表。

BackendTLSPolicy 的 `validation` 配置还要求提供 `caCertificateRefs` 或 `wellKnownCACertificates` 之一。`caCertificateRefs` 指向一份或多份（最多 8 份）PEM 编码的 TLS 证书包。如果没有特定的证书要用，那么视你的实现而定，可以使用 `wellKnownCACertificates`，把它设为 `"System"` 表示让 Gateway 使用该实现特定的受信 CA 证书集合。

下图是这一跳的位置与 `validation` 的构成：

![客户端到 Gateway 的 TLS 一直存在，BackendTLSPolicy 补的是 Gateway 到后端 Pod 这一段：hostname 决定 SNI 与默认校验目标，CA 来源二选一，SAN 一旦指定就接管认证。](/images/posts/kubernetes/682-gateway-api-v1-4/01-backend-tls.svg)

在下面这个示例中，BackendTLSPolicy 被配置为使用 `auth-cert` ConfigMap 中定义的证书，与一个 TLS 加密的上游连接通信，其中支撑 auth Service 的 Pod 需要为 `auth.example.com` 提供有效证书。它使用了 Hostname 类型的 `subjectAltNames`，但你也可以使用 URI 类型。

```
apiVersion: gateway.networking.k8s.io/v1
kind: BackendTLSPolicy
metadata:
  name: tls-upstream-auth
spec:
  targetRefs:
  - kind: Service
    name: auth
    group: ""
    sectionName: "https"
  validation:
    caCertificateRefs:
    - group: "" # core API group
      kind: ConfigMap
      name: auth-cert
    subjectAltNames: 
    - type: "Hostname"
      hostname: "auth.example.com"
```

在这个示例中，BackendTLSPolicy 被配置为使用系统证书与一个 TLS 加密的后端连接通信，其中支撑 dev Service 的 Pod 需要为 `dev.example.com` 提供有效证书。

```
apiVersion: gateway.networking.k8s.io/v1
kind: BackendTLSPolicy
metadata:
  name: tls-upstream-dev
spec:
  targetRefs:
  - kind: Service
    name: dev
    group: ""
    sectionName: "btls"
  validation:
    wellKnownCACertificates: "System"
    hostname: dev.example.com
```

关于 Gateway API 中 TLS 配置的更多信息，见 [Gateway API - TLS Configuration](https://gateway-api.sigs.k8s.io/guides/tls/)。

> 💡 **译注**：为什么 `hostname` 与 `subjectAltNames` 的关系容易配错？因为这是两种不同的信任模型被塞进了同一个字段组。默认模型是「我要连的那个名字就是我要校验的名字」，所以 hostname 一物二用（SNI + 校验目标）；而一旦你写了 SAN，语义就切换成「我知道后端证书上挂的是哪些名字，按这张清单校验」，此时 hostname 退化为纯粹的 SNI 提示。最容易踩的坑是：配了 SAN 却忘了把 hostname 也写进去，结果连接建立成功但校验失败——报错信息通常只说证书不匹配，不会提示你「SAN 列表里少了一项」。

### 关于实现所支持特性的状态信息

负责人：[Lior Lieberman](https://github.com/liorlieberman)、[Beka Modebadze](https://github.com/bexxmodd)

GEP-2162：[GatewayClass Status 中的 supported features](https://github.com/kubernetes-sigs/gateway-api/blob/main/geps/gep-2162/index.md)

GatewayClass 状态新增了一个字段 `supportedFeatures`。这一改动让实现可以声明自己支持哪些特性集，从而为用户和工具提供一条清晰途径，了解某个 GatewayClass 具备什么能力。

该特性在 conformance 测试（以及 GatewayClass 状态上报）中的名字是 **SupportedFeatures**。实现**必须**在 GatewayClass 被接受**之前**（或与之同一个操作中）填充 GatewayClass `.status` 里的 `supportedFeatures` 字段。

下面是一个发布在 GatewayClass `.status` 中的 `supportedFeatures` 示例：

```
apiVersion: gateway.networking.k8s.io/v1
kind: GatewayClass
...
status:
  conditions:
  - lastTransitionTime: "2022-11-16T10:33:06Z"
    message: Handled by Foo controller
    observedGeneration: 1
    reason: Accepted
    status: "True"
    type: Accepted
  supportedFeatures:
    - HTTPRoute
    - HTTPRouteHostRewrite
    - HTTPRoutePortRedirect
    - HTTPRouteQueryParamMatching
```

SupportedFeatures 晋升到 Standard，帮助改进了 Gateway API 的 conformance 测试流程。conformance 测试套件现在会根据 GatewayClass 状态中填充的特性，自动运行对应的测试。这在实现所声明的能力与测试结果之间建立了强且可验证的关联，让实现者更容易跑对 conformance 测试，也让用户更信任 conformance 报告。

这意味着，当 GatewayClass 状态中填充了 SupportedFeatures 字段后，就不再需要 `--supported-features`、`--exempt` 或 `--all-features` 这类额外的 conformance 测试 flag。需要注意的是，Mesh 相关特性是个例外，它们仍需通过 *Conformance Profiles*，或手工提供特性相关 flag 的任意组合来进行 conformance 测试，直到对应的专用资源从实验通道毕业。

### Route 的命名规则

GEP-995：[为所有 xRouteRule 类型（HTTPRouteRule、GRPCRouteRule 等）新增 name 字段](https://gateway-api.sigs.k8s.io/geps/gep-995)

负责人：[Guilherme Cassolato](https://github.com/guicassolato)

这一增强让路由规则可以在整个 Gateway API 生态中被显式标识与引用。主要用例包括：

- **状态**：允许状态条件直接按名字引用某条规则。
- **可观测性**：让日志、trace、指标中标识单条规则变得更容易。
- **策略**：让策略（[GEP-713](https://gateway-api.sigs.k8s.io/geps/gep-713)）能通过 `targetRef[s]` 中的 `sectionName` 字段定位到具体的路由规则。
- **工具**：简化 `gwctl`、`kubectl`，以及 `jq`、`yq` 这类通用工具中对路由规则的过滤与引用。
- **内部配置映射**：便于在 gateway 与 mesh 实现内部生成按名字引用路由规则的配置。

这遵循的是一套早已成熟的模式，Gateway listener、Service port、Pod（及其容器）等众多 Kubernetes 资源都已经采用。

新 name 字段是**可选**的（因此已有资源依然有效），但**强烈建议**使用。实现不需要为其赋默认值，但可以施加约束，例如不可变性。

最后要记住，[name 的格式](https://gateway-api.sigs.k8s.io/geps/gep-995/?h=995#format)是有校验的，其他字段（例如 [`sectionName`](https://gateway-api.sigs.k8s.io/reference/spec/?h=sectionname#sectionname)）也可能施加额外的间接约束。

## 实验通道的变更

### 为 HTTPRoute 启用外部鉴权（external Auth）

长期以来，一直有人希望 Gateway API 能在 Gateway 或 HTTPRoute 层面执行鉴权、甚至鉴权加授权。这是呼声很高的特性。（背景见 [GEP-1494 issue](https://github.com/kubernetes-sigs/gateway-api/issues/1494)。）

本次 Gateway API 发布为 HTTPRoute 增加了一个实验性过滤器，告诉 Gateway API 实现去调用一个外部服务，对请求做认证（以及可选的授权）。

该过滤器基于 [Envoy ext\_authz API](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/ext_authz_filter#config-http-filters-ext-authz)，允许与使用 gRPC 或 HTTP 协议的外部 Auth 服务通信。

两种方式都允许配置要转发给 Auth 服务的请求头，其中 HTTP 协议还能携带前缀路径之类的额外信息。

一个 HTTP 示例如下（注意：该示例需要安装实验通道，并且需要支持 External Auth 的实现才能真正理解这份配置）：

```
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: require-auth
  namespace: default
spec:
  parentRefs:
    - name: your-gateway-here
  rules:
    - matches:
      - path:
          type: Prefix
          value: /admin
      filters:
        - type: ExternalAuth
          externalAuth:
            protocol: HTTP
            backendRef:
              name: auth-service
            http:
              # These headers are always sent for the HTTP protocol,
              # but are included here for illustrative purposes
              allowedHeaders:
                - Host
                - Method
                - Path
                - Content-Length
                - Authorization
      backendRefs:
        - name: admin-backend
          port: 8080
```

这让后端 Auth 服务能利用传入的请求头，对请求的认证做出判断。

当请求被允许时，外部 Auth 服务会返回 HTTP 200，并可附带一些额外请求头，这些头会被加入转发给后端的请求中。当请求被拒绝时，Auth 服务返回 HTTP 403。

由于 Authorization 头被用于许多认证方法，这一机制可以支撑 Basic、OAuth、JWT 以及其他常见的认证与授权方式。

### Mesh 资源

负责人：[Flynn](https://github.com/kflynn)

GEP-3949：[Mesh 级配置与支持的特性](https://github.com/kubernetes-sigs/gateway-api/issues/3949)

Gateway API v1.4.0 引入了一个新的实验性 Mesh 资源，它提供了配置 mesh 级设置、以及发现某个 mesh 实现支持哪些特性的途径。该资源与 Gateway 资源类似，初期主要用于 conformance 测试，未来计划把用途扩展到集群外的 Gateway。

Mesh 资源是集群级的，作为实验性特性，它被命名为 `XMesh`，位于 `gateway.networking.x-k8s.io` API 组。一个关键字段是 `controllerName`，用于指定负责该资源的 mesh 实现。资源的 `status` 部分表示 mesh 实现是否已接受它，并列出该 mesh 支持的特性。

这个 GEP 的目标之一是避免让用户采用 mesh 变得更困难。为了简化采用过程，mesh 实现应当在启动时创建一份默认 Mesh 资源——如果尚不存在 `controllerName` 匹配的资源的话。这样用户不必手工创建该资源就能开始使用 mesh。

新的 XMesh API kind 位于 `gateway.networking.x-k8s.io/v1alpha1` API 组，为 mesh 配置与特性发现提供了统一入口。

一个最小的 XMesh 对象只需指定 `controllerName`：

```
apiVersion: gateway.networking.x-k8s.io/v1alpha1
kind: XMesh
metadata:
  name: one-mesh-to-mesh-them-all
spec:
  controllerName: one-mesh.example.com/one-mesh
```

mesh 实现会填充 status 字段，以确认已接受该资源并列出其支持的特性：

```
status:
  conditions:
    - type: Accepted
      status: "True"
      reason: Accepted
  supportedFeatures:
    - name: MeshHTTPRoute
    - name: OffClusterGateway
```

### 引入 Default Gateways

负责人：[Flynn](https://github.com/kflynn)

GEP-3793：[允许 Gateway 默认接管一部分路由](https://github.com/kubernetes-sigs/gateway-api/issues/3793)。

对应用开发者而言，一条常见的反馈是：每一条南北向 Route 都必须显式指定父 Gateway。这种显式性避免了歧义，但也增加了摩擦，尤其是对那些只想把应用暴露到外部、不关心底层基础设施命名方案的开发者。为解决这个问题，我们引入了 **Default Gateways** 的概念。

#### 对应用开发者：直接用「默认的」

作为应用开发者，你常常并不在乎流量从哪个特定 Gateway 出去，你只想让它跑通。有了这一增强，你现在可以创建一条 Route，直接要求它使用默认 Gateway。

做法是在 Route 的 `spec` 中设置新的 `useDefaultGateways` 字段。

下面是一个使用默认 Gateway 的简单 `HTTPRoute`：

```
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: my-route
spec:
  useDefaultGateways: All
  rules:
  - backendRefs:
    - name: my-service
      port: 80
```

就这样！不用再为你的环境四处寻找正确的 Gateway 名字。你的 Route 现在是一条「defaulted Route」。

#### 对集群运维者：控制权仍在你手上

这个特性并没有把控制权从集群运维者（Gateway API 文档里的角色 "Chihiro"）手中拿走。事实上，他们明确掌控着哪些 Gateway 可以充当默认网关。一个 Gateway 只有在被配置为默认时，才会接受这些 *defaulted Routes*。

你也可以使用 ValidatingAdmissionPolicy 来要求、甚至禁止 Route 依赖默认 Gateway。

作为集群运维者，你可以通过设置（新的）`.spec.defaultScope` 字段，把某个 Gateway 指定为默认：

```
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: my-default-gateway
  namespace: default
spec:
  defaultScope: All
  # ... other gateway configuration
```

运维者可以选择没有默认 Gateway，也可以选择有多个。

#### 工作机制与关键细节

- 为保持干净、对 GitOps 友好的工作流，默认 Gateway **不会**修改你 Route 的 `spec.parentRefs`。绑定关系体现在 Route 的 `status` 字段中。你随时可以查看 Route 的 `status.parents` 部分，确认究竟哪个或哪些 Gateway 接受了它。这保留了你的原始意图，也避免与 CD 工具产生冲突。
- 该设计明确支持在一个集群内将多个 Gateway 指定为默认。出现这种情况时，一条 defaulted Route 会绑定到**所有**这些 Gateway。这让集群运维者能够对新的默认 Gateway 做零停机迁移与测试。
- 你可以创建一条同时处理南北向流量（通过默认 Gateway 进出集群的流量）与东西向/mesh 流量（集群内服务之间的流量）的 Route，只需在 `parentRefs` 中显式引用一个 Service。

Default Gateways 是让 Gateway API 在日常用例中更简单、更直观的重要一步，它在运维者所需的灵活性与开发者期望的简洁之间架起了桥梁。

> 💡 **译注**：为什么默认绑定的结果要写在 `status` 而不是 `spec`？这是 GitOps 场景下的关键取舍。如果控制器把 `spec.parentRefs` 补全，那么 Git 里存的声明与实际运行状态就出现偏差，Argo CD / Flux 会不断尝试把字段改回去，形成「控制器改、CD 改回来」的无限拉锯。把绑定结果放进 `status`，等于承认「声明是意图，绑定是结果」，两类信息各归其位——这也是 Kubernetes 里 `spec` 与 `status` 分治原则的典型应用。

### 配置客户端证书校验

负责人：[Arko Dasgupta](https://github.com/arkodg)、[Katarzyna Łach](https://github.com/kl52752)

GEP-91：[解决连接合并（connection coalescing）的安全问题](https://github.com/kubernetes-sigs/gateway-api/pull/3942)

本次发布带来了配置客户端证书校验的更新，修复了一个与连接复用相关的严重安全漏洞。HTTP 连接合并（connection coalescing）是一项 Web 性能优化，允许客户端对发往不同域名的请求复用同一条已有的 TLS 连接。虽然这减少了建立新连接的开销，但在 API 网关的语境下引入了安全风险。跨多个 Listener 复用同一条 TLS 连接的能力，使得必须引入共享的客户端证书配置，以避免非授权访问。

下图对比了两种访问顺序下的行为差异：

![先连严格 listener 再连通配 listener 一切正常；反过来先连通配 listener、再复用同一条连接访问严格 listener，客户端证书不会被重新校验，严格 listener 的 mTLS 要求就被绕过了。](/images/posts/kubernetes/682-gateway-api-v1-4/02-connection-reuse.svg)

#### 为什么基于 SNI 的 mTLS 不是答案

有人可能会想：用 Server Name Indication（SNI）区分 Listener 不就能解决这个问题吗？然而在连接合并的场景下，TLS SNI 并不是执行安全策略的可靠机制。客户端可以为多个对端连接使用同一条 TLS 连接，只要这些对端都被同一张证书覆盖。这意味着客户端可以用一个对端身份（通过 SNI）建立连接，然后复用该连接去访问监听在同一 IP 与端口上的另一个虚拟主机。这种复用由客户端侧的启发式规则控制，可能绕过第二个 listener 配置所特有的 mTLS 策略。

下面是一个帮助理解它的示例：

```
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: wildcard-tls-gateway
spec:
  gatewayClassName: example
  listeners:
  - name: foo-https
    protocol: HTTPS
    port: 443
    hostname: foo.example.com
    tls:
      certificateRefs:
      - group: "" # core API group
        kind: Secret
        name: foo-example-com-cert  # SAN: foo.example.com
  - name: wildcard-https
    protocol: HTTPS
    port: 443
    hostname: "*.example.com"
    tls:
      certificateRefs:
      - group: "" # core API group
        kind: Secret
        name: wildcard-example-com-cert # SAN: *.example.com
```

我配置了一个带两个 listener 的 Gateway，两者的 hostname 有重叠。我的意图是：`foo-https` listener 只允许出示了 `foo-example-com-cert` 证书的客户端访问；而 `wildcard-https` listener 应当允许更广泛的访问者，使用任何对 `*.example.com` 域名有效的证书。

考虑这样一个场景：客户端最初连接 `foo.example.com`。服务器请求并成功校验了 `foo-example-com-cert` 证书，连接建立。随后，同一个客户端想访问该域名下的其他站点，例如 `bar.example.com`，由 `wildcard-https` listener 处理。由于连接复用，客户端可以在已有连接上访问 `wildcard-https` 的后端，而无需再做一次 TLS 握手。这个过程符合预期。

然而，当访问顺序反过来时，就会出现严重的安全漏洞。如果客户端先连接 `bar.example.com` 并出示一张有效的 `bar.example.com` 证书，连接成功建立。如果该客户端接着尝试访问 `foo.example.com`，已有连接的客户端证书**不会**被重新校验。这就让客户端绕过了 `foo` 后端的特定证书要求，构成严重的安全破坏。

#### 解法：按端口配置 TLS

更新后的 Gateway API 在 Gateway 的 `.spec` 中新增了 `tls` 字段，允许你为所有 Listener 定义默认的客户端证书校验配置，然后在需要时按端口覆盖。这提供了一种灵活而强大的方式来管理 TLS 策略。

以下是更新后的 API 定义（以 Go 源码形式展示）：

```
// GatewaySpec defines the desired state of Gateway.
type GatewaySpec struct {
    ...
    // GatewayTLSConfig specifies frontend tls configuration for gateway.
    TLS *GatewayTLSConfig `json:"tls,omitempty"`
}

// GatewayTLSConfig specifies frontend tls configuration for gateway.
type GatewayTLSConfig struct {
    // Default specifies the default client certificate validation configuration
    Default TLSConfig `json:"default"`

    // PerPort specifies tls configuration assigned per port.
    PerPort []TLSPortConfig `json:"perPort,omitempty"`
}

// TLSPortConfig describes a TLS configuration for a specific port.
type TLSPortConfig struct {
    // The Port indicates the Port Number to which the TLS configuration will be applied.
    Port PortNumber `json:"port"`

    // TLS store the configuration that will be applied to all Listeners handling
    // HTTPS traffic and matching given port.
    TLS TLSConfig `json:"tls"`
}
```

> 💡 **译注**：为什么「按端口覆盖」能修掉连接复用的问题，而 SNI 不行？关键在于连接复用的粒度。客户端复用连接时，匹配的是**同 IP + 同端口 + 证书覆盖域名**这三个条件，端口是连接的物理标识，SNI 只是连接内的一个字段。网关可以在建立连接时按端口选定一套证书校验策略，这个决策发生在握手阶段，无法被后续的 SNI 重写掉；而按 SNI 分策略，本质上是在连接建立之后再去区分「你打算访问哪个虚拟主机」，此时证书早已校验完毕。换句话说，端口是连接的属性，SNI 是请求的属性——用请求的属性去守护连接的属性，方向就错了。

## 破坏性变更

### Standard GRPCRoute：`.spec` 字段变为必填（技术性变更）

GRPCRoute 晋升到 Standard 带来一个轻微但技术上属于破坏性的变更，涉及顶层 `.spec` 字段是否必须存在。作为达到 Standard 状态的一部分，Gateway API 收紧了 GRPCRoute CustomResourceDefinition（CRD）中的 OpenAPI schema 校验，明确要求所有 GRPCRoute 资源的 spec 字段必填。这一改动强化了对 Kubernetes 对象标准的严格一致性，并提升了资源的稳定性与可预测性。

虽然用户极不可能尝试定义一个完全没有任何 spec 的 GRPCRoute，但任何依赖宽松解释、允许 `spec` 字段完全缺失的既有自动化或清单，现在都会校验失败，**必须**更新为包含 `.spec` 字段，即使它是空的。

### HTTPRoute 中的实验性 CORS 支持：`allowCredentials` 字段的破坏性变更

Gateway API 子项目对 HTTPRoute 中的实验性 CORS 支持引入了一处破坏性变更，涉及 CORS 策略里的 `allowCredentials` 字段。该字段的定义已被严格对齐到上游 CORS 规范，规范要求对应的 `Access-Control-Allow-Credentials` 头必须表示一个布尔值。此前实现可能过于宽松，由于 schema 校验较松，可能接受非标准或字符串形式的表示，例如 `true`。配置过 CORS 规则的用户现在必须检查其清单，确保 `allowCredentials` 的值严格符合新的、更严格的 schema。任何不满足这一更严格校验的既有 HTTPRoute 定义，现在都会被 API server 拒绝，需要更新配置才能维持功能。

## 改善开发与使用体验

作为本次发布的一部分，我们改进了一些开发者体验相关的工作流：

- 在 CI/CD 流水线中加入了 [Kube API Linter](https://github.com/kubernetes-sigs/kube-api-linter)，减轻了 API 评审者的负担，也减少了常见错误的发生。
- 通过使用 [`envtest`](https://pkg.go.dev/sigs.k8s.io/controller-runtime/pkg/envtest) 改善了 CRD 测试的执行时间。

此外，作为改善 Gateway API 使用体验的一部分，我们还在文档网站上做了一些消除歧义、清理技术债的工作：

- API 参考现在会在字段是 `experimental` 时明确标注。
- GEP（GatewayAPI Enhancement Proposal）导航栏现在自动生成，反映增强提案的真实状态。

## 上手试试

与其他 Kubernetes API 不同，你不需要升级到最新版本的 Kubernetes 就能获得最新版本的 Gateway API。只要你运行的是 Kubernetes 1.26 或更高版本，就能用上这个版本的 Gateway API 并跑起来。

想试用该 API，请遵循 [Getting Started Guide](https://gateway-api.sigs.k8s.io/guides/)。

截至本文写作时，已有七个实现符合 Gateway API v1.4.0 的 conformance 要求。按字母顺序排列：

- [Agent Gateway (with kgateway)](https://github.com/kgateway-dev/kgateway/releases/tag/v2.2.0-alpha.1)
- [Airlock Microgateway](https://github.com/airlock/microgateway/releases/tag/4.8.0-alpha1)
- [Envoy Gateway](https://github.com/envoyproxy/gateway/releases/tag/v1.6.0-rc.1)
- [GKE Gateway](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/gateway-api)
- [Istio](https://github.com/istio/istio/releases/tag/1.28.0-rc.1)
- [kgateway](https://github.com/kgateway-dev/kgateway/releases/tag/v2.1.0)
- [Traefik Proxy](https://github.com/traefik/traefik/releases/tag/v3.6.0-rc1)

## 参与进来

想知道某个特性什么时候会加入？有很多机会可以参与进来，一起定义 Kubernetes 路由 API 在 ingress 与 service mesh 两个方向的未来。

- 查阅[用户指南](https://gateway-api.sigs.k8s.io/guides)，了解可以覆盖哪些用例。
- 试用[现有的 Gateway 控制器](https://gateway-api.sigs.k8s.io/implementations/)之一。
- 或者[加入社区](https://gateway-api.sigs.k8s.io/contributing/)，与我们一起构建 Gateway API 的未来！

维护者想感谢**每一位**为 Gateway API 做出贡献的人，无论形式是提交代码、参与讨论、提出想法，还是一般性的支持。没有这个专注而活跃的社区的支持，我们不可能取得这样的进展。

## 相关 Kubernetes 博客文章

- [Gateway API v1.3.0：请求镜像、CORS、Gateway 合并与重试预算的进展](https://kubernetes.io/blog/2025/06/02/gateway-api-v1-3/)（2025 年 6 月）
- [Gateway API v1.2：WebSocket、超时、重试及更多](https://kubernetes.io/blog/2024/11/21/gateway-api-v1-2/)（2024 年 11 月）
- [Gateway API v1.1：Service mesh、GRPCRoute 以及一大堆其他内容](https://kubernetes.io/blog/2024/05/09/gateway-api-v1-1/)（2024 年 5 月）
- [Gateway API v1.0 中的新实验性特性](https://kubernetes.io/blog/2023/11/28/gateway-api-ga/)（2023 年 11 月）
- [Gateway API v1.0：GA 发布](https://kubernetes.io/blog/2023/10/31/gateway-api-ga/)（2023 年 10 月）

---

## 总结

- **1.4 的主线是「补齐空白」**：后端 TLS、实现能力声明、规则可寻址性，三件事都不是新概念，而是把长期缺失的规范化接口补上。判断一个 Gateway API 版本是否值得升级，主要看它补的是不是你现在正在用 hack 绕过去的那块。
- **`BackendTLSPolicy` 是最有落地价值的一项**：它让「Gateway 到后端也走 TLS」从各实现的私有配置变成可移植的 API。上手时先想清楚 `hostname` / `SAN` / CA 来源三者的关系，能省掉大部分调试时间。
- **`supportedFeatures` 改变的是测试方式**：过去跑 conformance 要人肉挑 flag，现在实现自己在状态里声明能力，测试套件据此选择用例。对实现者来说，这意味着「声明即承诺」——填错字段会直接反映在 conformance 结果上。
- **连接复用那个漏洞值得单独记住**：它是「性能优化意外削弱安全边界」的典型案例。如果你的网关在前面做了按 hostname 的 mTLS 分级，且背后是多域名共享证书、共享 IP 端口，务必确认实现已支持 v1.4 的 `.spec.tls` 按端口配置。
- **升级前必查两处破坏性变更**：GRPCRoute 的 `.spec` 即使为空也必须显式存在；实验性 CORS 的 `allowCredentials` 必须是严格布尔值，字符串 `"true"` 会被 API server 拒绝。
- **实验特性先别急着上生产**：`externalAuth`、`XMesh`、Default Gateways 都还在实验通道，语义可能变。可以先用 `XMesh` 做 conformance 验证，用 Default Gateways 简化开发者体验，但要有随时调整的预期。
