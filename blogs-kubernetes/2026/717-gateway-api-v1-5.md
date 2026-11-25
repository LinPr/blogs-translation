# Gateway API v1.5：把特性推向 Stable

> 原文标题：Gateway API v1.5: Moving features to Stable
> 原文链接：https://kubernetes.io/blog/2026/04/21/gateway-api-v1-5/
> 发布日期：2026-04-21

---

## 核心要点

- Gateway API v1.5 于 2026 年 2 月 27 日发布，是该项目的**最大一次 release**，主线是把既有 Experimental 特性提升到 Standard（Stable）通道；v1.5.1 补丁版已可用。
- 六个被提升到 Standard 通道的特性：ListenerSet、TLSRoute、HTTPRoute CORS Filter、Client Certificate Validation、Gateway TLS 发起方向的证书选择、ReferenceGrant。
- 从 v1.5 起项目改用 **release train 模型**：feature freeze 当天所有就绪的特性一起发布，文档没写完的特性就不算就绪。
- ListenerSet 解开了「所有 listener 必须写在 Gateway 上」的限制，可跨 namespace 分权，并支持单个 Gateway 挂载 **超过 64 个 listener**。
- **升级陷阱**：从 v1.4 或更早的 Experimental 直接装 v1.5 Standard，已有 TLSRoute 会不可用——它们存在 `v1alpha2`/`v1alpha3` 里，而 v1.5 Standard YAML 不含这两个版本。
- 不需要升级 Kubernetes 就能用 v1.5，只要集群是 **1.30 或更高**；撰写时已有 7 个实现完全符合 v1.5。

## 导读

Gateway API v1.5 是一次「清理欠账」式的发布：没有大量新增 API，而是把已经在 Experimental 通道里跑了很久的六个特性正式推上 Standard 通道，让它们进入 GA API 契约的保护范围。与此同时，项目把发布节奏改成了类似 Kubernetes 的 release train 模型，并新增 Release Manager 与 Release Shadow 角色。这篇文章对每个新 Standard 特性都给了「为什么需要它」和可直接套用的 YAML 示例，也明确标注了从旧版本 Experimental 升级时的坑。如果你想在 1.5 上做迁移规划，重点看两处：ListenerSet 的权限模型，以及 TLSRoute 跨版本升级的注意事项。

---

Kubernetes SIG Network 社区带来 Gateway API (v1.5) 的发布！

v1.5 于 2026 年 2 月 27 日发布，是我们迄今为止最大的一次 release，重点是把已有的 Experimental 特性迁移到 Standard（Stable）。

补丁版本 [v1.5.1](https://github.com/kubernetes-sigs/gateway-api/releases/tag/v1.5.1) 已经发布。

Gateway API v1.5 把六个被广泛要求的特性提升到 Standard 通道（即 Gateway API 的 GA 发布通道）：

- ListenerSet
- TLSRoute
- HTTPRoute CORS Filter
- Client Certificate Validation
- Certificate Selection for Gateway TLS Origination
- ReferenceGrant

特别感谢 [Gateway API Contributors](https://github.com/kubernetes-sigs/gateway-api/blob/a811d174a406553006bbb9a3594b49380cb9069e/CHANGELOG/1.5-TEAM.md) 为这次发布付出的努力。

## 新的发布流程

从 Gateway API v1.5 起，项目转向 release train 模型：在 feature freeze 日期，所有已就绪的特性都会随这次 release 一起发出。

这一规则同时适用于 Experimental 与 Standard，也适用于文档——如果文档没准备好发布，这个特性就不算准备好发布。

我们的目标是借此获得更可靠的发布节奏（因为我们这套做法正是基于 SIG Release 在 Kubernetes 本身上所做的出色工作）。作为这次变化的一部分，我们还在发布团队中引入了 Release Manager 与 Release Shadow 角色。非常感谢 Flynn (Buoyant) 和 Beka Modebadze (Google) 在协调发布流程、把粗糙边缘磨平上做出的杰出工作。他们两位也会在下一个 release 中继续担任这个角色。

## 新的 Standard 特性

### ListenerSet

负责人：[Dave Protasowski](https://github.com/dprotaso)、[David Jumani](https://github.com/davidjumani)

[GEP-1713](https://gateway-api.sigs.k8s.io/geps/gep-1713/)

#### 为什么需要 ListenerSet？

在 ListenerSet 之前，所有 listener 都必须直接写在 Gateway 对象上。这对简单场景工作得很好，但对更复杂或多租户的环境就产生了挑战：

- 平台团队和应用团队经常需要协调对同一个 Gateway 的改动
- 安全地把单个 listener 的所有权委派出去很困难
- 扩展已有的 Gateway 必须直接修改原始资源

[ListenerSet](https://gateway-api.sigs.k8s.io/guides/listener-set/) 通过允许独立定义 listener、再把它合并到目标 Gateway 上，解决了这些限制。

ListenerSet 还让单个共享 Gateway 能够挂载超过 64 个 listener。这对大规模部署，以及「一个 listener 承载多个 hostname」的场景至关重要。

> 尽管 ListenerSet 显著提升了可扩展性，Gateway 中的 **listener** 字段**仍然是必需项**，Gateway 必须至少有一个有效的 listener。

#### 工作原理

一个 ListenerSet 挂载到一个 Gateway 上，并贡献一个或多个 listener。Gateway 控制器负责把 Gateway 资源自身的 listener 与所有挂载的 ListenerSet 的 listener 合并起来。

在下面这个例子里，一个中央基础设施团队定义了一个带默认 HTTP listener 的 Gateway，而两个不同的应用团队在各自的 namespace 中定义了自己的 ListenerSet。两个 ListenerSet 都挂载到同一个 Gateway 上，各自贡献额外的 HTTPS listener。

{{< figure src="/images/posts/kubernetes/717-gateway-api-v1-5/01-listenerset.svg" caption="ListenerSet 的合并模型：Gateway 通过 allowedListeners 授权哪些 namespace 可以挂载，控制器再把各方贡献的 listener 汇总到同一个 Gateway 上。" >}}

```
---
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: example-gateway
  namespace: infra
spec:
  gatewayClassName: example-gateway-class
  allowedListeners:
    namespaces:
      from: All # A selector lets you fine tune this
  listeners:
  - name: http
    protocol: HTTP
    port: 80
---
apiVersion: gateway.networking.k8s.io/v1
kind: ListenerSet
metadata:
  name: team-a-listeners
  namespace: team-a
spec:
  parentRef:
    name: example-gateway
    namespace: infra
  listeners:
  - name: https-a
    protocol: HTTPS
    port: 443
    hostname: a.example.com
    tls:
      certificateRefs:
      - name: a-cert
---
apiVersion: gateway.networking.k8s.io/v1
kind: ListenerSet
metadata:
  name: team-b-listeners
  namespace: team-b
spec:
  parentRef:
    name: example-gateway
    namespace: infra
  listeners:
  - name: https-b
    protocol: HTTPS
    port: 443
    hostname: b.example.com
    tls:
      certificateRefs:
      - name: b-cert
```

### TLSRoute

负责人：[Rostislav Bobrovsky](https://github.com/rostislavbobo)、[Ricardo Pchevuzinske Katz](https://github.com/rikatz)

[GEP-2643](https://gateway-api.sigs.k8s.io/geps/gep-2643/)

[TLSRoute 资源](https://gateway-api.sigs.k8s.io/api-types/tlsroute/)允许你按客户端在 TLS 握手中呈现的 Server Name Indication（SNI）进行匹配来路由请求，把字节流导向合适的 Kubernetes 后端。

使用 TLSRoute 时，Gateway 的 TLS listener 可以配置为两种模式之一：`Passthrough` 或 `Terminate`。

**如果你在 v1.4 或更早的 Experimental 之上安装 Gateway API v1.5 Standard，已有的 Experimental TLSRoute 将不可用**。这是因为它们存储在 `v1alpha2` 或 `v1alpha3` 版本中，而这两个版本***不***包含在 v1.5 的 Standard YAML 里。如果你属于这种情况，要么继续使用 Experimental 的 v1.5.1 及后续版本，要么把 TLSRoute 下载并迁移到 `v1`——这个版本*是*包含在 Standard YAML 中的。

#### Passthrough 模式

Passthrough 模式是为严格的安全要求设计的。它适用于这些场景：流量必须端到端加密直到抵达目标后端；外部客户端与后端需要直接相互认证；或者你不能把证书存放在 Gateway 上。当你需要的是加密的 TCP 流而非标准 HTTP 流量时，这种配置同样适用。

在这个模式下，加密的字节流被直接代理到目标后端。Gateway 对私钥和明文数据没有任何访问能力。

下面的 TLSRoute 挂载在一个配置为 `Passthrough` 模式的 listener 上。它只匹配 SNI hostname 为 `foo.example.com` 的 TLS 握手，并应用自己的路由规则把加密的 TCP 流送到配置的后端：

```
---
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: example-gateway
spec:
  gatewayClassName: example-gateway-class
  listeners:
  - name: tls-passthrough
    protocol: TLS
    port: 8443
    tls:
      mode: Passthrough
---
apiVersion: gateway.networking.k8s.io/v1
kind: TLSRoute
metadata:
  name: foo-route
spec:
  parentRefs:
  - name: example-gateway
    sectionName: tls-passthrough
  hostnames:
  - "foo.example.com"
  rules:
  - backendRefs:
    - name: foo-svc
      port: 8443
```

#### Terminate 模式

Terminate 模式提供了直接在 Gateway 上集中管理 TLS 证书的便利。

在这个模式下，TLS 会话在 Gateway 上被完全终结，随后 Gateway 把解密后的负载作为纯文本 TCP 流转发到目标后端。

下面的 TLSRoute 挂载在一个配置为 Terminate 模式的 listener 上。它只匹配 SNI hostname 为 `bar.example.com` 的 TLS 握手，并应用自己的路由规则把解密后的 TCP 流送到配置的后端：

```
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: example-gateway
spec:
  gatewayClassName: example-gateway-class
  listeners:
  - name: tls-terminate
    protocol: TLS
    port: 443
    tls:
      mode: Terminate
      certificateRefs:
      - name: tls-terminate-certificate
---
apiVersion: gateway.networking.k8s.io/v1
kind: TLSRoute
metadata:
  name: bar-route
spec:
  parentRefs:
  - name: example-gateway
    sectionName: tls-terminate
  hostnames:
  - "bar.example.com"
  rules:
  - backendRefs:
    - name: bar-svc
      port: 8080
```

{{< figure src="/images/posts/kubernetes/717-gateway-api-v1-5/02-tls-mode.svg" caption="同一个 TLSRoute 资源，行为完全取决于所挂载 listener 的 tls.mode：Passthrough 只按 SNI 分流加密字节流，Terminate 在 Gateway 上解密后再转发。" >}}

> 💡 **译注**：为什么 TLSRoute 的两种模式要放在 listener 上而不是 route 上？因为「是否解密」是**数据面能力**的声明，不是单条路由的匹配条件。一个 listener 只在一种模式下工作，意味着它的端口后面只有一个确定的处理链路；如果允许逐条 route 选择，同一个端口就可能同时存在「透传」和「终结」两种路径，实现者在连接复用、证书查找、SNI 冲突处理上会掉进无解的组合爆炸。把它固定在 listener 上，代价是一个端口只能有一种语义，收益是实现可验证——这也是 v1.5 把 TLSRoute 推上 Standard 的前提。

### HTTPRoute CORS filter

负责人：[Damian Sawicki](https://github.com/DamianSawicki)、[Ricardo Pchevuzinske Katz](https://github.com/rikatz)、[Norwin Schnyder](https://github.com/snorwin)、[Huabing (Robin) Zhao](https://github.com/zhaohuabing)、[LiangLliu](https://github.com/LiangLliu)

[GEP-1767](https://gateway-api.sigs.k8s.io/geps/gep-1767/)

跨源资源共享（CORS）是一种基于 HTTP 头的安全机制，用于允许（或拒绝）网页访问来自与提供该网页的域名不同源上的服务器资源。更多信息见我们的[文档页](https://gateway-api.sigs.k8s.io/guides/http-cors/)。[HTTPRoute 资源](https://gateway-api.sigs.k8s.io/api-types/httproute/)可用于配置跨源资源共享（CORS）。下面这条 HTTPRoute 允许来自 <https://app.example> 的请求：

```
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: cors
spec:
  parentRefs:
  - name: same-namespace
  rules:
  - matches:
    - path:
       type: PathPrefix
       value: /cors-behavior-creds-false
    backendRefs:
    - name: infra-backend-v1
       port: 8080
    filters:
    - cors:
      allowOrigins:
        - https://app.example
      type: CORS
```

除了列出具体的源，你也可以指定单个通配符（"\*"）来允许任意源。列表中也允许使用半指定的源，即通配符出现在 scheme 之后、hostname 的开头，例如 https://\*.bar.com：

```
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: cors
spec:
  parentRefs:
  - name: same-namespace
  rules:
  - matches:
    - path:
      type: PathPrefix
      value: /cors-behavior-creds-false
    backendRefs:
    - name: infra-backend-v1
      port: 8080
    filters:
    - cors:
      allowOrigins:
        - https://www.baz.com
        - https://*.bar.com
        - https://*.foo.com
      type: CORS
```

HTTPRoute filter 允许配置 CORS 设置。支持的选项如下：

`allowCredentials`
:   指定是否允许浏览器在 CORS 请求中携带凭证（例如 cookie 和 HTTP 认证信息）。

`allowMethods`
:   允许用于 CORS 请求的 HTTP 方法。

`allowHeaders`
:   允许用于 CORS 请求的 HTTP 头。

`exposeHeaders`
:   暴露给客户端的 HTTP 头。

`maxAge`
:   浏览器缓存预检响应的最长时间，单位为秒。

一个完整的例子：

```
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: cors-allow-credentials
spec:
  parentRefs:
  - name: same-namespace
  rules:
  - matches:
    - path:
        type: PathPrefix
        value: /cors-behavior-creds-true
    backendRefs:
    - name: infra-backend-v1
      port: 8080
    filters:
    - cors:
        allowOrigins:
        - "https://www.foo.example.com"
        - "https://*.bar.example.com"
        allowMethods:
        - GET
        - OPTIONS
        allowHeaders:
        - "*"
        exposeHeaders:
        - "x-header-3"
        - "x-header-4"
        allowCredentials: true
        maxAge: 3600
      type: CORS
```

### Gateway 客户端证书校验

负责人：[Arko Dasgupta](https://github.com/arkodg)、[Katarzyna Łach](https://github.com/kl52752)、[Norwin Schnyder](https://github.com/snorwin)

[GEP-91](https://gateway-api.sigs.k8s.io/geps/gep-91/)

客户端证书校验，也叫双向 TLS（mTLS），是一种安全机制：客户端向服务器提供证书以证明自己的身份。这与标准 TLS 相反——标准 TLS 中只有服务器向客户端出示证书。在 Gateway API 的语境下，前端 mTLS 意味着 Gateway 会先校验客户端证书，通过后才允许连接继续前往后端服务。校验方式是用 Gateway 上配置的一组受信证书颁发机构（CA）来检查客户端证书。API 之所以这样设计，是为了解决与连接复用相关的关键安全漏洞，同时仍提供一定程度的灵活性。

#### 配置概览

客户端校验通过 frontendValidation 结构定义，它指定 Gateway 应如何验证客户端身份。

- **caCertificateRefs**：一组对 Kubernetes 对象（通常是 ConfigMap）的引用，其中包含 PEM 编码的 CA 证书包，用作校验客户端证书的信任锚。
- **mode**：定义校验行为。
  - **AllowValidOnly**（默认）：只有当客户端出示的证书能通过指定 CA 证书包的校验时，Gateway 才接受连接。
  - **AllowInsecureFallback**：即使客户端证书缺失或校验失败，Gateway 也接受连接。这个模式通常把授权工作交给后端，应谨慎使用。

校验可以全局应用到 Gateway 上，也可以针对特定端口覆盖：

1. **默认配置**：该配置应用到 Gateway 上所有 HTTPS listener，除非定义了按端口的覆盖。
2. **按端口配置**：允许细粒度控制，覆盖所有在特定端口上处理流量的 listener 的默认配置。

示例：

```
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: client-validation-basic
spec:
  gatewayClassName: acme-lb
  tls:
    frontend:
      default:
        validation:
          caCertificateRefs:
          - kind: ConfigMap
            group: ""
            name: foo-example-com-ca-cert
      perPort:
      - port: 8443
        tls:
          validation:
            caCertificateRefs:
            - kind: ConfigMap
              group: ""
              name: foo-example-com-ca-cert
            mode: "AllowInsecureFallback"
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
  - name: bar-https
    protocol: HTTPS
    port: 8443
    hostname: bar.example.com
    tls:
      certificateRefs:
      - kind: Secret
        group: ""
        name: bar-example-com-cert
```

### Gateway TLS 发起方向的证书选择

负责人：[Marcin Kosieradzki](https://github.com/mkosieradzki)、[Rob Scott](https://github.com/robscott)、[Norwin Schnyder](https://github.com/snorwin)、[Lior Lieberman](https://github.com/LiorLieberman)、[Katarzyna Lach](https://github.com/kl52752)

[GEP-3155](https://gateway-api.sigs.k8s.io/geps/gep-3155/)

上游连接的双向 TLS（mTLS）要求 Gateway 除校验后端证书之外，还要向后端出示客户端证书。这确保后端只接受来自被授权 Gateway 的连接。

#### Gateway 的客户端证书配置

要配置 Gateway 连接后端时使用的客户端证书，请使用 Gateway 资源中的 **tls.backend.clientCertificateRef** 字段。该配置对该 Gateway 管理的**所有**上游连接生效，即 Gateway 作为客户端的身份。

```
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: backend-tls
spec:
  gatewayClassName: acme-lb
  tls:
    backend:
      clientCertificateRef:
        kind: Secret
        group: "" # empty string means core API group
        name: foo-example-cert
  listeners:
  - name: foo-http
    protocol: HTTP
    port: 80
    hostname: foo.example.com
```

### ReferenceGrant 提升到 v1

ReferenceGrant 资源已一年多没有变化，我们也不预期它还会有进一步改动，因此它的版本号被提升到 v1，现在正式进入 Standard 通道，并遵循 GA API 契约（即不再有破坏性变更）。

## 试一试

与其他 Kubernetes API 不同，你不需要把 Kubernetes 升级到最新版本才能获得最新版本的 Gateway API。只要你在跑 Kubernetes 1.30 或更高，就能用上这个版本的 Gateway API。

想试用这套 API，请按[入门指南](https://gateway-api.sigs.k8s.io/guides/)操作。

撰写本文时，已有七个实现完全符合 Gateway API v1.5。按字母顺序：

- [Agentgateway](https://github.com/agentgateway/agentgateway/releases/tag/v1.0.0)
- [Airlock Microgateway](https://github.com/airlock/microgateway/releases/tag/5.0.0)
- [GKE Gateway](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/gateway-api)
- [HAProxy Ingress](https://github.com/jcmoraisjr/haproxy-ingress/releases/tag/v0.17.0-alpha.1)
- [kgateway](https://github.com/kgateway-dev/kgateway/releases/tag/v2.3.0-beta.3)
- [NGINX Gateway Fabric](https://github.com/nginx/nginx-gateway-fabric/releases/tag/v2.5.0)
- [Traefik Proxy](https://github.com/traefik/traefik/releases/tag/v3.7.0-rc.1)

## 参与进来

想知道某个特性什么时候会加进来？有很多机会可以参与，帮助定义 Kubernetes 在 ingress 和 service mesh 两个方向上的路由 API 未来。

- 查看[用户指南](https://gateway-api.sigs.k8s.io/guides)，了解可以覆盖哪些用例。
- 试用一个[已有的 Gateway 控制器](https://gateway-api.sigs.k8s.io/implementations/)。
- 或者[加入我们的社区](https://gateway-api.sigs.k8s.io/contributing/)，一起构建 Gateway API 的未来！

维护者想感谢**每一位**为 Gateway API 做出贡献的人——无论是向仓库提交代码、参与讨论、提出想法，还是一般的支持。没有这个专注而活跃的社区，我们不可能取得这样的进展。

*本文于 2026 年 4 月编辑，以更正 Gateway API 1.5.0 的发布日期。*

---

## 总结

- **v1.5 的定位是「收敛」而非「扩张」**。六个特性从 Experimental 升到 Standard，意味着它们进入 GA API 契约、不能再有破坏性变更；这也是升级前必须清点的地方。
- **ListenerSet 解决的是权限问题，不是功能问题**。它让 listener 的归属可以按 namespace 拆分，平台团队保留 Gateway 和 `allowedListeners` 授权，应用团队自己管证书和 hostname——这才是多租户网关真正卡住的地方。
- **升级路径上有一个真实的坑**：从旧 Experimental 直接跳到 v1.5 Standard，`v1alpha2`/`v1alpha3` 的 TLSRoute 不会被 CRD 识别。要么留在 Experimental 通道，要么先把对象迁移到 `v1`。
- **TLSRoute 的 Passthrough / Terminate 是 listener 级选择**，不是 route 级选择。选 Passthrough 意味着放弃 Gateway 侧的 L7 能力换取端到端加密；选 Terminate 意味着集中管理证书但明文出现在 Gateway 之后。
- **release train 模型改变了「等特性」的心态**。以前是特性做完就发，现在是到点发就绪的、没就绪就等下一班——这要求文档和实现同步完成，否则特性不算 ready。
- **版本门槛很低**：Kubernetes 1.30+ 即可，不需要为了 Gateway API v1.5 升级集群。真正的门槛在实现侧——挑控制器时先看它是否在完全符合 v1.5 的那七个之列。
