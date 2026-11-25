# Gateway API v1.0 中的新实验特性

> 原文标题：New Experimental Features in Gateway API v1.0
> 原文链接：https://kubernetes.io/blog/2023/11/28/gateway-api-ga/
> 发布日期：2023-11-28
> 原文作者：Candace Holman (Red Hat), Dave Protasowski (VMware), Gaurav K Ghildiyal (Google), John Howard (Google), Simone Rodigari (IBM)

---

## 核心要点

- v1.0 GA 在稳定核心功能之外还加入了多项**实验性**特性：`BackendTLSPolicy`、HTTPRoute `timeouts`、Gateway `infrastructure` 字段、后端协议选择与 `gwctl`。
- `BackendTLSPolicy` 是 Direct PolicyAttachment，只允许 `targetRef` 指向 Service，且必须与目标 Service 同 namespace；`caCertRefs` 与 `wellKnownCACerts` 二选一。
- HTTPRoute 新增 `request`（覆盖整个请求-响应事务）与 `backendRequest`（只覆盖网关到后端的一次调用）两级超时，前者包含后者，因此 `backendRequest` 不得超过 `request`；`0s` 表示禁用超时。
- Gateway 新增 `infrastructure.labels` / `infrastructure.annotations`，把标签与注解传递给实现方生成的底层资源（负载均衡器、Pod、Service 等）。
- 协议选择通过 Service 的 `appProtocol` 表达，目前对 `kubernetes.io/h2c`（HTTP/2 Prior Knowledge）与 `kubernetes.io/ws`（WebSocket over HTTP）做了一致性测试。
- `gwctl` 随 v1.0 一起发布，解决「哪个策略最终作用于这个资源」的可见性问题，仍处于早期阶段。

## 导读

Gateway API 在 2023 年 10 月宣布 v1.0 GA，但这篇讲的是同一版本里那些还没稳定的部分。五项实验特性各有明确的缺口要补：`BackendTLSPolicy` 补上「网关到后端这一段 TLS 由谁描述」，HTTPRoute `timeouts` 补上此前只能靠实现方 annotation 表达的请求超时，`infrastructure` 补上跨实现通用的基础设施定制点，`appProtocol` 让后端协议选择标准化，`gwctl` 则解决策略叠加后的「生效值是什么」。每项都给了 YAML 示例，可以直接改字段试用；需要注意它们都是 experimental，字段名在后续版本中仍可能变动。

---

最近，[Gateway API](https://gateway-api.sigs.k8s.io/) [宣布了 v1.0 GA 版本](/blog/2023/10/31/gateway-api-ga/)，这标志着该项目的一个重要里程碑。

在稳定 API 中部分核心功能的同时，一批令人兴奋的新*实验性*特性也被加入进来。

## 后端 TLS 策略

`BackendTLSPolicy` 是一种新的 Gateway API 类型，用于指定从 Gateway 经 Service API 对象到后端 Pod 这条连接的 TLS 配置。它被定义为一种[直接策略挂载](https://gateway-api.sigs.k8s.io/geps/gep-713/#direct-policy-attachment)（Direct PolicyAttachment），不带默认值与覆盖值，作用于承载后端的 Service，且 BackendTLSPolicy 必须与它作用的 Service 位于同一个 namespace。所有指向被引用 Service 的 Gateway API Route 都应遵守所配置的 `BackendTLSPolicy`。

虽然此前已有用于[配置边缘终止与透传终止的 TLS](https://gateway-api.sigs.k8s.io/guides/tls/#tls-configuration) 的方式，但这个新的 API 对象专门处理「如何让 Gateway 数据平面到后端之间走 HTTPS」的配置。这被称为「后端 TLS 终止」，它让 Gateway 知道如何连接一个持有自己证书的后端 Pod。

下图标出了这段连接在整条链路中的位置：

{{< figure src="/images/posts/kubernetes/554-gateway-api-ga/01-backend-tls.svg"
    caption="客户端到 Gateway 仍由既有的 edge / passthrough 终止配置决定；BackendTLSPolicy 描述的是 Gateway 经 Service 到后端 Pod 的这一跳，targetRef 只允许指向 Service。" >}}

一个 `BackendTLSPolicy` 的规格由以下部分组成：

- `targetRef` —— 定义策略所指向的 API 对象。只允许 Service。
- `tls` —— 定义 TLS 相关配置，包括 `hostname`、`caCertRefs` 与 `wellKnownCACerts`。`caCertRefs` 与 `wellKnownCACerts` 可以指定其一，但不能同时指定。
- `hostname` —— 定义 Gateway 连接后端时使用的 Server Name Indication（SNI）。后端提供的证书必须与该 SNI 匹配。
- `caCertRefs` —— 定义一个或多个对象的引用，这些对象包含 PEM 编码的 TLS 证书，用于在 Gateway 与后端之间建立 TLS 握手。
- `wellKnownCACerts` —— 指定是否可以在 Gateway 与后端之间的 TLS 握手中使用系统 CA 证书。

### 示例

#### 使用系统证书

在这个示例中，`BackendTLSPolicy` 被配置为使用系统证书建立一条加密的上游连接，其中承载 `dev` Service 的 Pod 应提供 `dev.example.com` 的有效证书。

```
apiVersion: gateway.networking.k8s.io/v1alpha2
kind: BackendTLSPolicy
metadata:
  name: tls-upstream-dev
spec:
  targetRef:
    kind: Service
    name: dev-service
    group: ""
  tls:
    wellKnownCACerts: "System"
    hostname: dev.example.com
```

#### 使用显式 CA 证书

在这个示例中，`BackendTLSPolicy` 被配置为使用 `auth-cert` 这个配置映射中定义的证书建立一条加密的上游连接，其中承载 `auth` Service 的 Pod 应提供 `auth.example.com` 的有效证书。

```
apiVersion: gateway.networking.k8s.io/v1alpha2
kind: BackendTLSPolicy
metadata:
  name: tls-upstream-auth
spec:
  targetRef:
    kind: Service
    name: auth-service
    group: ""
  tls:
    caCertRefs:
      - kind: ConfigMapReference
        name: auth-cert
        group: ""
    hostname: auth.example.com
```

关于更多信息，请参考 [TLS 相关文档](https://gateway-api.sigs.k8s.io/guides/tls)。

## HTTPRoute 超时

Gateway API 最新版本（v1.0）中的一项关键增强，是在 HTTPRoute 的 Rules 中引入了 `timeouts` 字段。这个特性提供了一种动态管理入站 HTTP 请求超时的方式，为你的网关配置增加了精确性与可靠性。

借助 Timeouts，开发者可以从两个基本维度精细调整 Gateway API 的行为：

1. **Request Timeout**：

   request 超时是指 Gateway API 实现必须对客户端的 HTTP 请求发出响应的时长。它允许灵活地指定该超时从何时开始计时——是在整个客户端请求流接收完成之前还是之后，具体由实现决定。这个超时有效地覆盖了整个请求-响应事务，提升了服务的响应性。
2. **Backend Request Timeout**：

   backendRequest 超时对于需要与后端打交道的人是个改变游戏规则的功能。它为从 Gateway 发往后端服务的单次请求设置超时。该超时从请求发起开始，一直到从后端收到完整响应为止。在 Gateway 需要重试与后端连接的各种场景下，这个特性尤其有用，能确保通信顺畅。

下图展示了两者的嵌套关系：

{{< figure src="/images/posts/kubernetes/554-gateway-api-ga/02-timeouts.svg"
    caption="request 覆盖从收到客户端请求到响应返回的整段窗口，backendRequest 只覆盖其中「网关发往后端并收完响应」的那一跳；示例取 request = 10s、backendRequest = 2s。" >}}

值得注意的是，`request` 超时包含了 `backendRequest` 超时。因此，`backendRequest` 的值永远不应超过 `request` 超时的值。

配置这些超时的能力为你的 Kubernetes 服务增加了一层新的可靠性。无论是确保客户端请求在指定时间范围内被处理，还是管理后端服务通信，Gateway API 的 Timeouts 都提供了你需要的控制力与可预测性。

要开始使用，你可以在 HTTPRoute 的 Rules 中通过 Timeouts 字段定义超时，并把类型指定为 Duration。值为零的超时（`0s`）会关闭该超时，而一个有效的非零超时值至少应为 1ms。

以下是一个在 HTTPRoute 中设置 request 与 backendRequest 超时的示例：

```
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: timeout-example
spec:
  parentRefs:
  - name: example-gateway
  rules:
  - matches:
    - path:
        type: PathPrefix
        value: /timeout
    timeouts:
      request: 10s
      backendRequest: 2s
    backendRefs:
    - name: timeout-svc
      port: 8080
```

在这个示例中，定义了一个 10 秒的 `request` 超时，确保客户端请求在该时间范围内被处理。此外，还为 Gateway 发往名为 `timeout-svc` 的后端服务的单次请求设置了 2 秒的 `backendRequest` 超时。

这些新的 HTTPRoute Timeouts 为 Kubernetes 用户管理网络通信提供了更多控制力与灵活性，有助于为客户端与后端双方带来更顺畅、更可预测的体验。更多细节与示例，请参考[官方的 timeouts API 文档](https://gateway-api.sigs.k8s.io/api-types/httproute/#timeouts-optional)。

> 💡 **译注**：为什么需要两级超时而不是一个？因为「客户端等多久」和「后端还有没有机会」是两个不同的问题。如果只有一个总超时，那么网关在重试下一个后端时，剩余预算会被上一次失败的尝试吃掉，最后一次重试可能只剩几百毫秒——看起来像后端慢，其实是预算分配问题。把 `backendRequest` 单独拿出来，等于让实现方能以「单次尝试」为单位分配预算，同时用 `request` 守住对客户端的承诺。这也是 `backendRequest` 必须 ≤ `request` 的原因：它是内层预算，不能超过外层总账。

## Gateway 基础设施标签

Gateway API 为不同实现提供了统一的 API，但每个实现在底层创建的资源各不相同，以体现用户的意图。这可能是配置云负载均衡器、创建集群内的 Pod 与 Service，或更多其他资源。

虽然 API 一直提供扩展点——`GatewayClass` 中的 `parametersRef`——来定制实现相关的细节，但此前并没有一个通用的核心方式来表达通用的基础设施定制。

Gateway API v1.0 通过 Gateway 对象上新增的 `infrastructure` 字段为此铺路，允许定制底层基础设施。目前它从小处起步，只有两个关键字段：labels 与 annotations。当这些字段被设置后，任何生成的底层基础设施都会带上所提供的标签与注解。

例如，我可能想把自己某个应用的所有资源归到一组：

```
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: hello-world
spec:
  infrastructure:
    labels:
      app.kubernetes.io/name: hello-world
```

未来我们会研究更多通用的基础设施配置，例如资源规格。关于这个特性的更多信息，请参考[文档](https://gateway-api.sigs.k8s.io/reference/spec/#gateway.networking.k8s.io/v1.GatewayInfrastructure)。

## 支持 WebSocket、HTTP/2 等

并非所有 Gateway API 实现都支持自动的协议选择。在某些情况下，协议需要显式开启，否则会被禁用。

当 Route 的后端引用一个 Kubernetes Service 时，应用开发者可以使用 `ServicePort` 的 [`appProtocol`](https://kubernetes.io/docs/concepts/services-networking/service/#application-protocol) 字段来指定协议。

例如，下面这个 `store` Kubernetes Service 表示端口 `8080` 支持 HTTP/2 Prior Knowledge。

```
apiVersion: v1
kind: Service
metadata:
  name: store
spec:
  selector:
    app: store
  ports:
  - protocol: TCP
    appProtocol: kubernetes.io/h2c
    port: 8080
    targetPort: 8080
```

目前，Gateway API 对以下协议做了一致性测试：

- `kubernetes.io/h2c` —— HTTP/2 Prior Knowledge
- `kubernetes.io/ws` —— WebSocket over HTTP

关于更多信息，请参考[后端协议选择](https://gateway-api.sigs.k8s.io/guides/backend-protocol)的文档。

## `gwctl`：新的 Gateway API 命令行工具

`gwctl` 是一个命令行工具，目标是成为查看 Gateway API 资源时 `kubectl` 的替代品。

随 Gateway v1.0 发布一起捆绑的 `gwctl` 初始版本，包含了一些用于管理 Gateway API 策略的实用功能。Gateway API 策略是修改 Gateway 资源行为的有力扩展机制。使用策略的一个挑战是，很难弄清哪些策略正在影响哪些 Gateway 资源。`gwctl` 通过回答以下问题来弥合这一差距：

- 集群中有哪些策略可用？
- 哪些策略附着在某个特定的 Gateway、HTTPRoute 等资源上？
- 如果策略被应用在 Gateway 资源层级的多个资源上，那么对某个特定资源生效的策略是什么？（例如，如果一个 HTTP 请求超时策略同时应用在某个 HTTPRoute 及其父 Gateway 上，那么该 HTTPRoute 的生效超时是多少？）

`gwctl` 仍处于非常早期的开发阶段，因此可能还有点粗糙。请按照[仓库中](https://github.com/kubernetes-sigs/gateway-api/tree/main/gwctl#try-it-out)的说明安装并试用 `gwctl`。

### 示例

以下是一些 `gwctl` 的用法示例：

```
# List all policies in the cluster. This will also give the resource they bind
# to.
gwctl get policies -A
# List all available policy types.
gwctl get policycrds
# Describe all HTTPRoutes in namespace ns2. (Output includes effective policies)
gwctl describe httproutes -n ns2
# Describe a single HTTPRoute in the default namespace. (Output includes
# effective policies)
gwctl describe httproutes my-httproute-1
# Describe all Gateways across all namespaces. (Output includes effective
# policies)
gwctl describe gateways -A
# Describe a single GatewayClass. (Output includes effective policies)
gwctl describe gatewayclasses foo-com-external-gateway-class
```

## 参与进来

这些项目，以及更多其他项目，都在 Gateway API 中持续改进。这里有很多参与的机会，可以一起为 Ingress 与 Mesh 定义 Kubernetes 路由 API 的未来。

如果你感兴趣，请[加入社区](https://gateway-api.sigs.k8s.io/contributing/)，和我们一起构建 Gateway API 的未来！

## 总结

- **实验特性补的是「核心 API 不敢定」的部分**：后端 TLS、超时、底层基础设施定制都涉及实现差异，先在 `v1alpha2` / 实验阶段收集反馈，比直接塞进稳定 API 更稳妥。
- **用之前先确认实现支持**：一致性问题在 `appProtocol` 上最明显——不是所有实现都默认开启协议自动选择，需显式写 `appProtocol` 才行。
- **超时是预算嵌套，不是两个独立开关**：`backendRequest` ≤ `request` 是硬约束，配反了会让重试没有预算可用。
- **`BackendTLSPolicy` 的作用域很窄**：只能指向 Service、必须同 namespace、`caCertRefs` 与 `wellKnownCACerts` 互斥。这是刻意的限制，避免策略语义在跨 namespace 时变得不可推理。
- **`infrastructure` 目前只做透传**：把 labels/annotations 传给实现方生成的资源，用来做成本归集或按标签选择；资源规格等更强定制还在设计中。
- 一句话：v1.0 稳定了「怎么写路由」，这批实验特性解决的是「路由落到底层资源后长什么样」。
