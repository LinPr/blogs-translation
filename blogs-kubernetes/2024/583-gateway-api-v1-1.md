# Gateway API v1.1：服务网格、GRPCRoute，还有更多

> 原文标题：Gateway API v1.1: Service mesh, GRPCRoute, and a whole lot more
> 原文链接：https://kubernetes.io/blog/2024/05/09/gateway-api-v1-1/
> 发布日期：2024-05-09
> 原文作者：Richard Belleville (Google), Frank Budinsky (IBM), Arko Dasgupta (Tetrate), Flynn (Buoyant), Candace Holman (Red Hat), John Howard (Solo.io), Christine Kim (Isovalent), Mattia Lavacca (Kong), Keith Mattix (Microsoft), Mike Morris (Microsoft), Rob Scott (Google), Grant Spence (Red Hat), Shane Utt (Kong), Gina Yeh (Google)

---

## 核心要点

- Gateway API v1.1 有四组特性从 Experimental 毕业到 **Standard 通道（GA）**：服务网格支持、GRPCRoute、ParentReference 的 `port` 字段、Conformance Profiles 与 Reports。
- 服务网格支持的核心是 **路由的 `parentRef` 可以指向 Service**，同一个 `HTTPRoute` 既能管入口流量也能管 mesh 内部流量，跨 mesh 迁移时配置可移植。
- 新增两个 Experimental 特性：**Gateway 客户端证书校验**（`tls.frontendValidation`）与**会话保持**（`BackendLBPolicy` / 路由级字段）。
- `BackendTLSPolicy` 因 TLS 术语统一产生**破坏性变更**，API 版本从 `v1alpha2` 升到 `v1alpha3`，`tls` 改为 `validation`、`caCertRefs` 改为 `caCertificateRefs`。
- 不必升级 Kubernetes 就能用：**只要集群是 1.26 或更高**，就能装上这一版 Gateway API。
- 项目累计已有 **200 多名贡献者**，被称为 Kubernetes 历史上协作最广泛的 API。

## 导读

Gateway API 在 2023 年 10 月 GA 之后，v1.1 是它的第一个标准通道小版本。这篇文章要回答的是：这次到底有哪些东西从「可以试」变成「可以依赖」，以及服务网格用户为什么也该关注它。结论是服务网格支持和 GRPCRoute 双双进入 Standard 通道，`parentRef` 可以指向 Service 让同一套路由/策略接口贯穿南北向与东西向流量；同时实验通道新增客户端证书校验和会话保持，`BackendTLSPolicy` 则因为术语统一付出了破坏性变更的代价。读完你能判断哪些特性现在可以上生产、哪些还要等控制器跟进。

---

在 Gateway API 去年十月 GA 发布之后，Kubernetes SIG Network 很高兴宣布 [Gateway API](https://gateway-api.sigs.k8s.io/) 的 v1.1 版本。在这个版本中，若干特性毕业进入 *Standard Channel*（GA），其中最值得注意的是对服务网格和 GRPCRoute 的支持。我们还引入了一些新的实验性特性，包括会话保持（session persistence）和客户端证书校验（client certificate verification）。

## 新增内容

### 毕业进入 Standard 通道

这个版本包含四个备受期待的特性毕业进入 Standard 通道。这意味着它们不再是实验性概念；被纳入 Standard 发布通道代表项目对这批 API 表面有很高的信心，并给出向后兼容的保证。当然，与任何其他 Kubernetes API 一样，Standard 通道的特性可以随着时间推移以向后兼容的方式继续演进，我们也确实期待未来对这些新特性做进一步的打磨与改进。关于这一切如何运作的更多信息，请参阅 [Gateway API 版本策略](https://gateway-api.sigs.k8s.io/concepts/versioning/)。

#### [服务网格支持](https://gateway-api.sigs.k8s.io/mesh/)

Gateway API 中的服务网格支持让服务网格用户能用同一套 API 管理入口流量和网格流量，复用相同的策略与路由接口。在 Gateway API v1.1 中，路由（例如 HTTPRoute）现在可以把 Service 作为 `parentRef`，以此控制发往特定 Service 的流量行为。更多信息请阅读 [Gateway API 服务网格文档](https://gateway-api.sigs.k8s.io/mesh/)，或查看 [Gateway API 实现列表](https://gateway-api.sigs.k8s.io/implementations/#service-mesh-implementation-status)。

举个例子，你可以用下面这样一个 HTTPRoute，对应用调用链深处的某个工作负载做金丝雀发布：

```
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: color-canary
  namespace: faces
spec:
  parentRefs:
    - name: color
      kind: Service
      group: ""
      port: 80
  rules:
  - backendRefs:
    - name: color
      port: 80
      weight: 50
    - name: color2
      port: 80
      weight: 50
```

这会把发往 `faces` 命名空间中 `color` Service 的流量，按 50/50 在原 `color` Service 和 `color2` Service 之间切分，而且用的是一份可移植、容易从一个 mesh 搬到另一个 mesh 的配置。

> 💡 **译注**：这里「可移植」的分量比字面上更重。此前要在 mesh 内部做细粒度路由，每一家实现都有自己的 CRD（比如 Istio 的 `VirtualService`），换个 mesh 就得重写一遍配置；`parentRef` 指向 Service 之后，路由规则变成了 Kubernetes 层面的通用对象，控制器只负责实现语义，用户不必再绑定某家厂商。这也是 Gateway API 被称为「下一代 Ingress」真正落地的地方——它管的不只是南北向入口。

下图对比同一个 HTTPRoute 的两种 `parentRef` 指向，这正是 v1.1 把入口与 mesh 统一到一套 API 的关键：

![parentRef 指向 Gateway 时控制南北向入口流量（v1.0 起支持），指向 Service 时控制 mesh 内部的东西向流量（v1.1 起进入 Standard 通道），两者共用同一套路由与策略接口。](/images/posts/kubernetes/583-gateway-api-v1-1/01-parentref.svg)

#### [GRPCRoute](https://gateway-api.sigs.k8s.io/guides/grpc-routing/)

如果你已经在使用实验版本的 GRPCRoute，我们建议先不要急着升级到 GRPCRoute 的 Standard 通道版本，等你正在使用的控制器更新到支持 GRPCRoute v1 之后再升。在那之前，升级到 v1.1 中实验通道版本的 GRPCRoute 是安全的，它同时包含 v1alpha2 和 v1 两个 API 版本。

#### [ParentReference 的 port 字段](https://gateway-api.sigs.k8s.io/reference/spec/#gateway.networking.k8s.io%2fv1.ParentReference)

`port` 字段被加进了 ParentReference，让你可以把资源挂到 Gateway 的 Listener、Service 或其他父资源上（取决于具体实现）。绑定到端口还让你能一次挂到多个 Listener 上。

例如，你可以按 Listener 的 `port`（而不是 Listener 的 `name` 字段）把一个 HTTPRoute 挂到 Gateway 的一个或多个特定 Listener 上。

更多信息请参阅[挂载到 Gateway](https://gateway-api.sigs.k8s.io/api-types/httproute/#attaching-to-gateways)。

#### [Conformance Profiles 与 Reports](https://gateway-api.sigs.k8s.io/concepts/conformance/#conformance-profiles)

一致性报告 API 得到了扩展：新增 `mode` 字段（用于说明实现的工作模式），并补充了 `gatewayAPIChannel`（standard 或 experimental）。`gatewayAPIVersion` 和 `gatewayAPIChannel` 现在由测试套件自动填充，同时还会填入一段对测试结果的简短描述。报告被重新组织成更结构化的形式，各实现现在可以补充测试是如何运行的，并提供复现步骤。

### 实验通道的新增内容

#### [Gateway 客户端证书校验](https://gateway-api.sigs.k8s.io/geps/gep-91/)

Gateway 现在可以为每个 Gateway Listener 配置客户端证书校验：在 `tls` 中引入一个新的 `frontendValidation` 字段。该字段支持配置一组 CA 证书，作为信任锚来校验客户端出示的证书。

下面的例子展示了如何使用存放在 `foo-example-com-ca-cert` ConfigMap 中的 CA 证书，来校验连接到 `foo-https` Gateway Listener 的客户端所出示的证书。

```
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: client-validation-basic
spec:
  gatewayClassName: acme-lb
  listeners:
  - name: foo-https
    protocol: HTTPS
    port: 443
    hostname: foo.example.com
    tls:
      certificateRefs:
      - kind: Secret
        group: ""
        name: foo-example-com-cert
      frontendValidation:
        caCertificateRefs:
        - kind: ConfigMap
          group: ""
          name: foo-example-com-ca-cert
```

#### [会话保持与 BackendLBPolicy](https://gateway-api.sigs.k8s.io/geps/gep-1619/)

[会话保持](https://gateway-api.sigs.k8s.io/reference/spec/#gateway.networking.k8s.io%2fv1.SessionPersistence)通过两种形式被引入 Gateway API：一是用于 Service 级配置的新策略（[BackendLBPolicy](https://gateway-api.sigs.k8s.io/reference/spec/#gateway.networking.k8s.io/v1alpha2.BackendLBPolicy)），二是 HTTPRoute 和 GRPCRoute 中用于路由级配置的字段。BackendLBPolicy 与路由级 API 提供完全相同的会话保持配置，包括会话超时、会话名、会话类型与 cookie 生命周期类型。

下面是一个 `BackendLBPolicy` 的配置示例，它为 `foo` 服务启用基于 cookie 的会话保持：会话名设为 `foo-session`，定义了绝对超时与空闲超时，并把 cookie 配置成会话 cookie。

```
apiVersion: gateway.networking.k8s.io/v1alpha2
kind: BackendLBPolicy
metadata:
  name: lb-policy
  namespace: foo-ns
spec:
  targetRefs:
  - group: core
    kind: service
    name: foo
  sessionPersistence:
    sessionName: foo-session
    absoluteTimeout: 1h
    idleTimeout: 30m
    type: Cookie
    cookieConfig:
      lifetimeType: Session
```

### 其他变化

#### [TLS 术语澄清](https://gateway-api.sigs.k8s.io/geps/gep-2907/)

作为让整个 API 中 TLS 术语更一致这一更大目标的一部分，我们对 BackendTLSPolicy 引入了一些破坏性变更。这产生了一个新的 API 版本（v1alpha3），并要求该策略的现有实现正确处理这次版本升级，例如先备份数据、卸载 v1alpha2 版本，再安装这个更新的版本。

所有对 v1alpha2 BackendTLSPolicy 字段的引用都需要更新到 v1alpha3。具体的字段变化包括：

- `targetRef` 改为 `targetRefs`，让一个 BackendTLSPolicy 可以挂到多个目标上
- `tls` 改为 `validation`
- `tls.caCertRefs` 改为 `validation.caCertificateRefs`
- `tls.wellKnownCACerts` 改为 `validation.wellKnownCACertificates`

关于此版本包含的完整变更列表，请参阅 [v1.1.0 发布说明](https://github.com/kubernetes-sigs/gateway-api/releases/tag/v1.1.0)。

## Gateway API 背景

Gateway API 的想法最早是在 2019 年 KubeCon 圣迭戈站上[提出](https://youtu.be/Ne9UJL6irXY?si=wgtC9w8PMB5ZHil2)的，定位是下一代 Ingress API。从那时起，一个了不起的社区成形并推动它发展，如今它很可能是 [Kubernetes 历史上协作最广泛的 API](https://www.youtube.com/watch?v=V3Vu_FWb4l4)。到目前为止已有 200 多人为这个 API 做出贡献，而且这个数字还在增长。

维护者们想感谢*每一位*为 Gateway API 做出贡献的人，无论是提交代码、参与讨论、提出想法，还是一般的支持。说真的，没有这个专注而活跃的社区，我们根本走不到今天。

## 试一试

与其他 Kubernetes API 不同，你不需要升级到最新版本的 Kubernetes 才能用上最新版本的 Gateway API。只要你在运行 Kubernetes 1.26 或更高版本，就能把这一版 Gateway API 跑起来。

想试这个 API，请按照我们的[入门指南](https://gateway-api.sigs.k8s.io/guides/)操作。

## 参与进来

有很多机会参与进来，帮助定义 Kubernetes 面向入口与服务网格的路由 API 的未来。

- 看看[用户指南](https://gateway-api.sigs.k8s.io/guides)，了解能覆盖哪些用例。
- 试用一个[现有的 Gateway 控制器](https://gateway-api.sigs.k8s.io/implementations/)。
- 或者[加入社区](https://gateway-api.sigs.k8s.io/contributing/)，和我们一起构建 Gateway API 的未来！

## 相关 Kubernetes 博客文章

- [Gateway API v1.0 中的新实验性特性](https://kubernetes.io/blog/2023/11/28/gateway-api-ga/) 11/2023
- [Gateway API v1.0：GA 发布](https://kubernetes.io/blog/2023/10/31/gateway-api-ga/) 10/2023
- [推出 ingress2gateway：简化向 Gateway API 的升级](https://kubernetes.io/blog/2023/10/25/introducing-ingress2gateway/) 10/2023
- [Gateway API v0.8.0：引入服务网格支持](https://kubernetes.io/blog/2023/08/29/gateway-api-v0-8/) 08/2023

---

## 总结

- **Standard 通道是信心的信号，不是功能冻结**：四组特性毕业后仍会以向后兼容的方式演进，`BackendTLSPolicy` 从 v1alpha2 到 v1alpha3 的破坏性变更恰好说明实验通道的字段随时可能改名。
- **服务网格支持改变了 Gateway API 的定位**：`parentRef` 指向 Service 之后，它不再只是 Ingress 的替代品，而是南北向与东西向共用的路由与策略层，跨 mesh 的配置可移植性才真正成立。
- **GRPCRoute 升级要看控制器**：控制器还没支持 v1 时，先停留在 v1.1 的实验通道版本（同时提供 v1alpha2 与 v1），别急着切到 Standard 通道。
- **`port` 字段解决的是「一次挂多个 Listener」**：按端口而不是按 Listener 名字挂载，多端口网关上的路由配置会简洁很多。
- **客户端证书校验与会话保持仍是实验特性**：mTLS 的信任锚与会话粘性都可以用声明式字段表达，但 API 表面还可能变，生产使用前先确认所用实现的支持程度。
- **升级成本很低**：集群只要 1.26+ 就够，Gateway API 的版本独立于 Kubernetes 版本，这让它比大多数内置 API 更容易先行落地。
