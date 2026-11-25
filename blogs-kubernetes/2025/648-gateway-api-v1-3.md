# Gateway API v1.3.0：请求镜像、CORS、Gateway 合并与重试预算的新进展

> 原文标题：Gateway API v1.3.0: Advancements in Request Mirroring, CORS, Gateway Merging, and Retry Budgets
> 原文链接：https://kubernetes.io/blog/2025/06/02/gateway-api-v1-3/
> 发布日期：2025-06-02
> 原文作者：Candace Holman（Red Hat）

---

## 核心要点

- Gateway API v1.3.0 于 2025 年 4 月 24 日发布，GA 通道（Standard channel）新增**按百分比/分数请求镜像**，由 GEP-3171 推动。
- 三个新的实验特性：**CORS 过滤器**（GEP-1767）、**XListenerSet 标准化 listener/Gateway 合并**（GEP-1713）、**重试预算**（GEP-3388）。
- 新的实验性 API kind 统一加 `X` 前缀并迁移到 `gateway.networking.x-k8s.io` 组，与 Standard 通道彻底分开。
- `XListenerSet` 通过 Gateway 的 `allowedListeners` 字段（`Same`/`All`/`None`/`Selector`）授权，突破原来单 Gateway **64 个 listener** 的上限，并支持把 TLS 配置下放给其他 namespace 的应用团队。
- 重试预算按「窗口内活跃请求的百分比」限制重试，示例为 **10 秒窗口内最多 20%** 请求是重试、且保底 **1 秒内 3 次**。
- 不需要升级 Kubernetes，**1.26 及以上**即可运行 v1.3.0；发布时已有 4 个实现通过一致性测试。

## 导读

Gateway API 的版本号已经到 1.3.0，但这一版的重点不在「加更多字段」，而在补齐三块长期靠实现自行发挥的空白：镜像流量怎么按比例取样、跨 namespace 的 listener 怎么合法共享、以及重试怎么避免雪崩。文章按 Standard 与 Experimental 两个通道分别介绍，每节都给出可直接套用的 YAML。对已经上 Gateway API 的团队来说，最该关注的是 XListenerSet 带来的「Gateway 合并语义终于被写进规范」这件事。

---

和 Kubernetes SIG Network 社区一起庆祝 [Gateway API](https://gateway-api.sigs.k8s.io/) v1.3.0 正式发布吧！我们也很高兴地宣布：由于刻意推迟了这篇博客的发布时间，现在已经有一批通过一致性测试的实现可以试用。API 的 1.3.0 版本实际上在大约一个月前，也就是 2025 年 4 月 24 日就已经发布。

Gateway API v1.3.0 为 **Standard** 通道（Gateway API 的 GA 发布通道）带来了一个新特性：*基于百分比的请求镜像*；同时引入三个新的实验特性：跨源资源共享（CORS）过滤器、listener 与 gateway 合并的标准化机制，以及重试预算。

另外也请查看完整的[发布说明](https://github.com/kubernetes-sigs/gateway-api/blob/54df0a899c1c5c845dd3a80f05dcfdf65576f03c/CHANGELOG/1.3-CHANGELOG.md)，并在下次见到 [v1.3.0 发布团队](https://github.com/kubernetes-sigs/gateway-api/blob/54df0a899c1c5c845dd3a80f05dcfdf65576f03c/CHANGELOG/1.3-TEAM.md)时向他们致意。

## 晋升到 Standard 通道

晋升到 Standard 通道对 Gateway API 特性来说是一项重要成就，因为进入 Standard 发布通道意味着对 API 接口面有高度信心，并提供向后兼容的保证。当然，与任何其他 Kubernetes API 一样，Standard 通道的特性也会随时间以向后兼容的方式继续演进，我们（SIG Network）当然也预期未来还会有进一步的打磨和改进。想了解这套机制如何运作，请参考 [Gateway API 版本策略](https://gateway-api.sigs.k8s.io/concepts/versioning/)。

### 基于百分比的请求镜像

负责人：[Lior Lieberman](https://github.com/LiorLieberman)、[Jake Bennert](https://github.com/jakebennert)

GEP-3171：[Percentage-Based Request Mirroring](https://github.com/kubernetes-sigs/gateway-api/blob/main/geps/gep-3171/index.md)

*基于百分比的请求镜像*是对现有 [HTTP 请求镜像](https://gateway-api.sigs.k8s.io/guides/http-request-mirroring/)支持的增强：后者允许通过 RequestMirror 过滤器类型把 HTTP 请求复制到另一个后端。请求镜像在蓝绿部署中格外有用——它可以在不影响返回给客户端的响应的前提下，评估请求量增长对应用性能的影响。

此前的镜像能力会作用于发往某个 `backendRef` 的**全部**请求。基于百分比的请求镜像允许用户指定想要镜像的请求子集，可以用百分比或分数表示。当服务承受大量请求时，这一点尤其有用：不必镜像全部请求，可以只镜像其中一小部分。

下面这个例子把发往 "foo-v1" 的请求中的 42% 镜像到 "foo-v2"：

```
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: http-filter-mirror
  labels:
    gateway: mirror-gateway
spec:
  parentRefs:
  - name: mirror-gateway
  hostnames:
  - mirror.example
  rules:
  - backendRefs:
    - name: foo-v1
      port: 8080
    filters:
    - type: RequestMirror
      requestMirror:
        backendRef:
          name: foo-v2
          port: 8080
        percent: 42 # This value must be an integer.
```

你也可以用分数来配置部分镜像。下面这个例子把发往 "foo-v1" 的每 1000 个请求中的 5 个镜像到 "foo-v2"。

```
  rules:
  - backendRefs:
    - name: foo-v1
      port: 8080
    filters:
    - type: RequestMirror
      requestMirror:
        backendRef:
          name: foo-v2
          port: 8080
        fraction:
          numerator: 5
          denominator: 1000
```

下图是镜像路径与主路径的关系——客户端只等主后端的响应，镜像得到的响应会被丢弃：

{{< figure src="/images/posts/kubernetes/648-gateway-api-v1-3/01-request-mirroring.svg"
    caption="RequestMirror 是「旁路复制」而不是「分流」：主请求照常发往 foo-v1 并由它决定响应，percent/fraction 只控制复制多少份到 foo-v2，镜像那边的响应不会回给客户端。" >}}

> 💡 **译注**：为什么镜像要做成「百分比」而不是简单的开关？因为请求镜像的典型用途是**影子验证**——把生产流量复制一份给新版本，观察它的行为和性能，但绝不影响真实用户。全量复制在低流量时没问题，可一旦 QPS 上千，影子后端会被压垮，而影子后端本来就是拿来试错的，压垮它反而让观测数据失真。按比例抽样既能把影子后端的负载控制在可承受范围，又能保证统计上足够代表性。注意这里有一个容易被忽略的陷阱：**主路径和镜像路径的响应时间并不对称**，镜像慢了不会拖慢客户端，但如果实现是同步等待镜像完成，那就退化成串行写入了。

## Experimental 通道的新增内容

Experimental 通道是 Gateway API 用来试验新特性、积累信心、最终再让它们晋升到 Standard 的通道。请注意：Experimental 通道可能包含日后会被修改或移除的特性。

从 v1.3.0 起，为了区分 Experimental 通道资源与 Standard 通道资源，所有新的实验性 API kind 都带有 "**X**" 前缀。出于同样的原因，实验性资源现在被加入 API 组 `gateway.networking.x-k8s.io`，而不再是 `gateway.networking.k8s.io`。请记住，使用新的 Experimental 通道资源意味着它们可以与 Standard 通道资源共存，但要把这些资源迁移到 Standard 通道，必须用 Standard 通道的名字和 API 组（两者都不含 "x-k8s" 标记或 "X" 前缀）重新创建它们。

v1.3 版本引入了两个新的实验性 API kind：XBackendTrafficPolicy 和 XListenerSet。要使用实验性 API kind，你需要从下面列出的位置安装 Experimental 通道的 Gateway API YAML。

### CORS 过滤

负责人：[Liang Li](https://github.com/liangli)、[Eyal Pazz](https://github.com/EyalPazz)、[Rob Scott](https://github.com/robscott)

GEP-1767：[CORS Filter](https://github.com/kubernetes-sigs/gateway-api/blob/main/geps/gep-1767/index.md)

跨源资源共享（CORS）是一种基于 HTTP 头的机制，允许网页访问来自与提供该网页的域不同的源（域、协议或端口）上的受限资源。该特性为 HTTPRoute 新增了一个名为 "CORS" 的 `filter` 类型，用于在响应返回客户端之前配置跨源请求的处理方式。

要使用实验性的 CORS 过滤，你需要安装
[Experimental 通道的 Gateway API HTTPRoute yaml](https://github.com/kubernetes-sigs/gateway-api/blob/main/config/crd/experimental/gateway.networking.k8s.io_httproutes.yaml)。

下面是一个简单的跨源配置示例：

```
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: http-route-cors
spec:
  parentRefs:
  - name: http-gateway
  rules:
  - matches:
    - path:
        type: PathPrefix
        value: /resource/foo
    filters:
    - cors:
      - type: CORS
        allowOrigins:
        - *
        allowMethods: 
        - GET
        - HEAD
        - POST
        allowHeaders: 
        - Accept
        - Accept-Language
        - Content-Language
        - Content-Type
        - Range
    backendRefs:
    - kind: Service
      name: http-route-cors
      port: 80
```

在这个例子中，Gateway 返回的*源头部*为 "\*"，表示所请求的资源可以被任何源引用；*方法头部*（`Access-Control-Allow-Methods`）允许 `GET`、`HEAD` 和 `POST` 方法；*头部字段头部*允许 `Accept`、`Accept-Language`、`Content-Language`、`Content-Type` 和 `Range`。

```
HTTP/1.1 200 OK
Access-Control-Allow-Origin: *
Access-Control-Allow-Methods: GET, HEAD, POST
Access-Control-Allow-Headers: Accept,Accept-Language,Content-Language,Content-Type,Range
```

新 CORS 过滤器支持的完整字段列表：

- `allowOrigins`
- `allowMethods`
- `allowHeaders`
- `allowCredentials`
- `exposeHeaders`
- `maxAge`

细节请参考 [CORS 协议](https://fetch.spec.whatwg.org/#http-cors-protocol)。

### XListenerSets（listener 与 Gateway 合并的标准化机制）

负责人：[Dave Protasowski](https://github.com/dprotaso)

GEP-1713：[ListenerSets - Standard Mechanism to Merge Multiple Gateways](https://github.com/kubernetes-sigs/gateway-api/pull/3213)

本版本新增了一个实验性 API kind —— XListenerSet，它允许把一份共享的 *listener* 列表挂到一到多个父 Gateway 上。此外，它也扩展了原有的一条建议性描述：Gateway API 实现**可以**合并来自多个 Gateway 对象的配置。它还包括：

- 为 Gateway 的 `.spec` 新增 `allowedListeners` 字段。该字段定义可以从哪些 Namespace 中选择允许挂到该 Gateway 的 XListenerSet：`Same`、`All`、`None` 或基于 `Selector`。
- 伴随 XListenerSet 的引入，把此前 listener 数量的上限（64）提高。
- 允许把 listener 配置（例如 TLS）委托给其他 namespace 中的应用。

要使用实验性的 XListenerSet，你需要安装
[Experimental 通道的 Gateway API XListenerSet yaml](https://github.com/kubernetes-sigs/gateway-api/blob/main/config/crd/experimental/gateway.networking.x-k8s.io_xlistenersets.yaml)。

下面的例子展示了一个带 HTTP listener 的 Gateway，以及两个子 HTTPS XListenerSet（各自带独立 hostname 和证书）。挂到该 Gateway 上的 listener 合集，包含了 XListenerSet 中额外挂上来的两个 HTTPS listener。这个例子演示了把 listener 的 TLS 配置委托给不同 namespace（"store" 和 "app"）中的应用所有者。该 HTTPRoute 同时把名为 "foo" 的 Gateway listener 和名为 "second" 的 XListenerSet listener 作为 `parentRefs`。

```
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: prod-external
  namespace: infra
spec:
  gatewayClassName: example
  allowedListeners:
  - from: All
  listeners:
  - name: foo
    hostname: foo.com
    protocol: HTTP
    port: 80
---
apiVersion: gateway.networking.x-k8s.io/v1alpha1
kind: XListenerSet
metadata:
  name: store
  namespace: store
spec:
  parentRef:
    name: prod-external
  listeners:
  - name: first
    hostname: first.foo.com
    protocol: HTTPS
    port: 443
    tls:
      mode: Terminate
      certificateRefs:
      - kind: Secret
        group: ""
        name: first-workload-cert
---
apiVersion: gateway.networking.x-k8s.io/v1alpha1
kind: XListenerSet
metadata:
  name: app
  namespace: app
spec:
  parentRef:
    name: prod-external
  listeners:
  - name: second
    hostname: second.foo.com
    protocol: HTTPS
    port: 443
    tls:
      mode: Terminate
      certificateRefs:
      - kind: Secret
        group: ""
        name: second-workload-cert
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: httproute-example
spec:
  parentRefs:
  - name: app
    kind: XListenerSet
    sectionName: second
  - name: parent-gateway
    kind: Gateway
    sectionName: foo
    ...
```

下图展示合并后的结果：三个来源的 listener 汇成一份列表，再按固定优先级排序：

{{< figure src="/images/posts/kubernetes/648-gateway-api-v1-3/02-xlistenerset-merge.svg"
    caption="Gateway 自身的 listener、两个 namespace 里的 XListenerSet 共同构成合并后的 listener 列表；是否接受某个 XListenerSet 由 Gateway 的 allowedListeners 决定，排序规则决定冲突时谁生效。" >}}

Gateway 中的每个 listener 都必须具有唯一 `port`、`protocol`（以及 `hostname`，如果协议支持的话）组合，这样才能保证所有 listener 彼此**兼容**，不会为「谁该接收这份流量」而起冲突。

此外，如果跨多个 Gateway 的所有 listener 都相互兼容，实现**可以**把这些独立的 Gateway 合并成一组 listener 地址。在 v1.3.0 之前的版本中，合并 listener 的管理方式缺乏规范。

有了这个新特性，有关合并的规范得到了扩展。实现必须把父 Gateway 视为持有「自身 + 所挂 XListenerSet」的全部 listener 合并列表，而对这个 listener 列表的校验必须与该列表属于单个 Gateway 时表现一致。在单个 Gateway 内，listener 按以下优先级排序：

1. 单条 listener（不属于任何 XListenerSet）排在最前，
2. 其余 listener 按以下顺序排列：
   - 对象创建时间（最早的在前）；如果两条 listener 定义在时间戳相同的对象中，则
   - 按 "{namespace}/{listener 名}" 的字母序排列

> 💡 **译注**：为什么排序规则需要被写进规范？因为 listener 冲突（同端口、同协议、hostname 重叠）必须有一个确定性的裁决结果，否则不同实现会给出不同的获胜者，同一个 HTTPRoute 在 Envoy Gateway 和 Istio 上就挂到不同的 listener 上。把「单条 listener 优先、再按对象创建时间、最后按字母序」写成规范，本质上是给冲突提供了一个**不依赖实现内部状态的确定性函数**——它甚至可以由控制器在离线时推导出来。这也是为什么 GEP-1713 之前的状态被称为 under-specified：语义存在，但裁决不可移植。

### 重试预算（XBackendTrafficPolicy）

负责人：[Eric Bishop](https://github.com/ericdbishop)、[Mike Morris](https://github.com/mikemorris)

GEP-3388：[Retry Budgets](https://gateway-api.sigs.k8s.io/geps/gep-3388)

该特性允许你为一个目标 Service 的所有 endpoint 配置*重试预算*。它用于在达到配置的阈值后限制客户端侧的额外重试。配置预算时，可以指定允许占活跃请求的最大重试百分比，以及计算重试阈值时所考察请求的时间窗口。该规范的开发过程把原有的实验性 API kind BackendLBPolicy 改成了新的实验性 API kind XBackendTrafficPolicy，目的是减少那些具有共性的策略资源不断增殖。

要使用实验性的重试预算，你需要安装
[Experimental 通道的 Gateway API XBackendTrafficPolicy yaml](https://github.com/kubernetes-sigs/gateway-api/blob/main/config/crd/experimental/gateway.networking.x-k8s.io_xbackendtrafficpolicies.yaml)。

下面的例子展示了一个 XBackendTrafficPolicy，它应用了一个 `retryConstraint`，表示一个把重试限制在**请求量的最多 20%、时间窗口 10 秒**，同时保证**每秒至少 3 次重试**的预算。

```
apiVersion: gateway.networking.x-k8s.io/v1alpha1
kind: XBackendTrafficPolicy
metadata:
  name: traffic-policy-example
spec:
  retryConstraint:
    budget: 
        percent: 20
        interval: 10s
    minRetryRate:
      count: 3
      interval: 1s
    ...
```

下图解释了为什么「上限」之外还需要「下限」：

{{< figure src="/images/posts/kubernetes/648-gateway-api-v1-3/03-retry-budget.svg"
    caption="percent 是天花板，防止重试把后端压垮；minRetryRate 是地板，避免低流量时一两次正常抖动就把预算吃光、连该重试的错误也不重试了。" >}}

> 💡 **译注**：重试预算要解决的是「重试风暴」这个经典正反馈：后端变慢 → 客户端超时重试 → 请求量翻倍 → 后端更慢。按比例限流可以把它变成负反馈，但纯比例方案在低流量时很脆——比如每秒只有 5 个请求，20% 就是 1 次，任何一次瞬时抖动都会耗尽预算。所以规范里同时给了 `minRetryRate` 这个绝对下限，两者取较大值。这和 Envoy 的 `retry_budget`、gRPC 的 retry throttling 是同一套思路。

## 试用

与其他 Kubernetes API 不同，你不需要升级到最新版本的 Kubernetes 才能用上最新版本的 Gateway API。只要你的 Kubernetes 是 1.26 或更高版本，就能跑起这个版本的 Gateway API。

要试用该 API，请参考[入门指南](https://gateway-api.sigs.k8s.io/guides/)。截至本文撰写时，已有四个实现通过了 Gateway API v1.3 实验通道特性的一致性测试。按字母序排列：

- [Airlock Microgateway 4.6](https://github.com/airlock/microgateway/releases/tag/4.6.0)
- [Cilium main](https://github.com/cilium/cilium)
- [Envoy Gateway v1.4.0](https://github.com/envoyproxy/gateway/releases/tag/v1.4.0)
- [Istio 1.27-dev](https://istio.io)

## 参与进来

想知道某个特性什么时候会被加入？有很多机会可以参与进来，共同定义 Kubernetes 路由 API（覆盖 ingress 与 service mesh）的未来。

- 查看[用户指南](https://gateway-api.sigs.k8s.io/guides)了解可以解决哪些用例。
- 试用一个[已有的 Gateway 控制器](https://gateway-api.sigs.k8s.io/implementations/)。
- 或者[加入社区](https://gateway-api.sigs.k8s.io/contributing/)，和我们一起构建 Gateway API 的未来！

维护者们想感谢*每一位*为 Gateway API 做出贡献的人，无论是提交代码、参与讨论、提出想法，还是一般的支持。没有这个专注而活跃的社区的支持，我们不可能取得这样的进展。

## 相关 Kubernetes 博客文章

- [Gateway API v1.2：WebSockets、超时、重试等](/blog/2024/11/21/gateway-api-v1-2/)（2024 年 11 月）
- [Gateway API v1.1：Service mesh、GRPCRoute 以及更多内容](/blog/2024/05/09/gateway-api-v1-1/)（2024 年 5 月）
- [Gateway API v1.0 中的新实验特性](/blog/2023/11/28/gateway-api-ga/)（2023 年 11 月）
- [Gateway API v1.0：GA 发布](/blog/2023/10/31/gateway-api-ga/)（2023 年 10 月）

---

## 总结

- **只有一项进了 GA 通道：** 按百分比/分数的请求镜像。它改的是「复制多少」，不是「发给谁」，主路径的响应永远是客户端看到的那个。
- **三项留在实验通道：** CORS 过滤器、XListenerSet、重试预算。它们都在 `gateway.networking.x-k8s.io` 组下，kind 带 `X` 前缀，将来迁移到 Standard 需要删除重建，不能原地升级。
- **XListenerSet 的真正价值是权限边界：** `allowedListeners` 决定谁能在别的 namespace 里给你的 Gateway 加 listener，配合 TLS 证书委托，把「监听什么域名」从平台团队下放给应用团队。
- **合并语义终于确定：** 单条 listener 优先 → 对象创建时间 → `{namespace}/{listener}` 字母序，这条链条可离线推导、跨实现一致。
- **重试预算要两个数一起看：** `percent` + `interval` 管上限，`minRetryRate` 管下限，只配前者会在低流量时过于激进。
- **升级成本很低：** K8s 1.26+ 即可，不需要动集群；真正要动的是 CRD —— 装 Experimental 通道 YAML 才能用 X 系列资源。
