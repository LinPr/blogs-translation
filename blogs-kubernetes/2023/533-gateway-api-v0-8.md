# Gateway API v0.8.0：引入服务网格支持

> 原文标题：Gateway API v0.8.0: Introducing Service Mesh Support
> 原文链接：https://kubernetes.io/blog/2023/08/29/gateway-api-v0-8/
> 发布日期：2023-08-29
> 原文作者：Flynn (Buoyant), John Howard (Google), Keith Mattix (Microsoft), Michael Beaumont (Kong), Mike Morris (independent), Rob Scott (Google)

---

## 核心要点

- Gateway API v0.8.0 让服务网格支持达到 Experimental 状态，Kuma 2.3+、Linkerd 2.14+、Istio 1.16+ 已完整通过一致性实现。
- 网格路由的关键改动是 `HTTPRoute` 的 `parentRef` 可以指向 `Service` 而不只是 `Gateway`（GEP-1426），因此 A/B 测试可以发生在调用图的任意一跳。
- 一致性校验改为以「conformance profile」划分：新增 `Mesh` profile（GEP-1686），只校验 GAMMA 定义的网格功能，网格实现不必再额外交付 ingress controller。
- 校验方式从 webhook 迁移到 CRD 内置的 CEL：Kubernetes 1.25+ 全量支持，建议关掉 validating webhook；1.23/1.24 仍需保留 webhook。
- Kubernetes 1.22 及更早不再受支持，含 CEL 校验的 CRD 会被直接拒绝，v0.8.0 无法安装。
- v0.8.0 是为 v1.0 铺路：`Gateway`、`GatewayClass`、`HTTPRoute` 将从 `v1beta1` 晋级 `v1`，同时继续从 `v1alpha2` 收缩。

## 导读

Gateway API 一开始只面向南北向的 ingress 流量，但从设计之初就有人主张：路由这件事在东西向的网格流量上同样成立。2022 年成立的 GAMMA 子项目就是负责这件事的厂商中立工作组。这篇文章宣布 GAMMA 的成果随 v0.8.0 落地：一个 `parentRef` 指向 `Service` 的改动，就让 `HTTPRoute` 能直接表达网格内的路由规则；一个名为 `Mesh` 的一致性 profile，让网格实现不必为了通过测试而额外交付 ingress controller。文章同时交代了两件与 v1.0 相关的准备工作：校验从 webhook 转向 CEL，以及 API 版本的进一步收敛。

---

我们非常高兴地宣布 Gateway API v0.8.0 发布！在这个版本中，Gateway API 对服务网格的支持已达到 [Experimental 状态](https://gateway-api.sigs.k8s.io/geps/overview/#status)。我们期待你的反馈！

我们尤其高兴地宣布，Kuma 2.3+、Linkerd 2.14+ 和 Istio 1.16+ 都是 Gateway API 服务网格支持的完全一致性（fully-conformant）实现。

## Gateway API 中的服务网格支持

虽然 Gateway API 最初的关注点一直是 ingress（南北向）流量，但几乎从一开始就很清楚：同一套基本的路由概念也应当适用于服务网格（东西向）流量。2022 年，Gateway API 子项目启动了 [GAMMA 计划](https://gateway-api.sigs.k8s.io/concepts/gamma/)，这是一个专门的厂商中立工作流，目的就是研究如何尽可能地把服务网格支持融入 Gateway API 资源的框架中，同时不要求 Gateway API 的用户重新学习他们已掌握的 API 知识。

在过去一年里，GAMMA 深入研究了用 Gateway API 支持服务网格的挑战与可能方案。最终成果是少量[增强提案](https://gateway-api.sigs.k8s.io/contributing/enhancement-requests/)，它们凝聚了大量思考与讨论，提供了一条让 Gateway API 可用于服务网格的最小可行路径。

### 使用 Gateway API 时，网格路由如何工作？

全部细节见 [Gateway API 网格路由文档](https://gateway-api.sigs.k8s.io/concepts/gamma/#how-the-gateway-api-works-for-service-mesh)与 [GEP-1426](https://gateway-api.sigs.k8s.io/geps/gep-1426/)。对 Gateway API v0.8.0 来说，简短版本是：`HTTPRoute` 的 `parentRef` 现在可以是一个 Service，而不再只能是 Gateway。我们预计随着对服务网格用例的经验积累，这一领域还会出现新的 GEP——绑定到 Service 已经让 Gateway API 可以用于服务网格，但仍有若干有意思的用例难以覆盖。

举例来说，你可以在网格里用 `HTTPRoute` 做 A/B 测试，如下所示：

```
apiVersion: gateway.networking.k8s.io/v1beta1
kind: HTTPRoute
metadata:
  name: bar-route
spec:
  parentRefs:
  - group: ""
    kind: Service
    name: demo-app
    port: 5000
  rules:
  - matches:
    - headers:
      - type: Exact
        name: env
        value: v1
    backendRefs:
    - name: demo-app-v1
      port: 5000
  - backendRefs:
    - name: demo-app-v2
      port: 5000
```

任何发往 `demo-app` Service 5000 端口、且带有 `env: v1` 头的请求都会被路由到 `demo-app-v1`，而不带该头的请求会被路由到 `demo-app-v2`——由于这是由服务网格而非 ingress controller 处理的，这个 A/B 测试可以发生在应用调用图的任意位置。

下图对比了同一份 `HTTPRoute` 在两种 `parentRef` 下的生效范围：

{{< figure src="/images/posts/kubernetes/533-gateway-api-v0-8/01-parentref-scope.svg"
    caption="parentRef 决定路由规则的挂载点：指向 Gateway 时规则只作用于进入集群的南北向流量；指向 Service 时规则被下发到网格，调用图上的任意一跳东西向流量都会命中。" >}}

### 我怎么知道它真的可移植？

Gateway API 在其支持的所有特性上投入了大量一致性测试，网格也不例外。GAMMA 计划遇到的挑战之一是：许多测试都紧绑「某个实现会提供 ingress controller」这一前提。很多服务网格并不提供，要求一个符合 GAMMA 的网格也去实现 ingress controller 至少可以说是不切实际的。这促成了 Gateway API *一致性 profile（conformance profiles）* 工作的重启，详见 [GEP-1709](https://gateway-api.sigs.k8s.io/geps/gep-1709/)。

一致性 profile 的基本思路是：我们可以定义 Gateway API 的子集，并允许各实现选择（并记录）自己符合哪些子集。GAMMA 新增了一个名为 `Mesh` 的 profile，定义于 [GEP-1686](https://gateway-api.sigs.k8s.io/geps/gep-1686/)，它只检查 GAMMA 所定义的网格功能。目前 Kuma 2.3+、Linkerd 2.14+ 和 Istio 1.16+ 都符合 `Mesh` profile。

## Gateway API v0.8.0 里还有什么？

这个版本的核心是让 Gateway API 为即将到来的 v1.0 做好准备——在 v1.0 中 `HTTPRoute`、`Gateway` 和 `GatewayClass` 将晋级 GA。与此相关的有两项主要变化：CEL 校验和 API 版本变更。

### CEL 校验

第一项主要变化是，Gateway API v0.8.0 开始了从 webhook 校验向使用 CRD 内置信息的 [CEL 校验](/docs/reference/using-api/cel/)的迁移。这对你意味着什么，取决于你使用的 Kubernetes 版本：

#### Kubernetes 1.25+

CEL 校验被完整支持，几乎所有校验都在 CEL 中实现。（唯一的例外是 header 修饰过滤器中的 header 名只能做大小写不敏感的校验。更多信息见 [issue 2277](https://github.com/kubernetes-sigs/gateway-api/issues/2277)。）

在这些 Kubernetes 版本上，我们建议*不要*使用 validating webhook。

#### Kubernetes 1.23 与 1.24

CEL 校验不被支持，但 Gateway API v0.8.0 的 CRD 仍然可以安装。当你升级到 Kubernetes 1.25+ 时，这些 CRD 中内置的校验会自动生效。

在这些 Kubernetes 版本上，我们建议继续使用 validating webhook。

#### Kubernetes 1.22 及更早

Gateway API 只承诺支持[最近 5 个 Kubernetes 版本](https://gateway-api.sigs.k8s.io/concepts/versioning/#supported-versions)。因此这些版本已不再被 Gateway API 支持；遗憾的是 Gateway API v0.8.0 也无法安装在这些版本上，因为含 CEL 校验的 CRD 会被拒绝。

> 💡 **译注**：CEL 校验搬进 CRD 的意义不只是「少装一个 webhook」。webhook 是外部服务，安装 CRD 后到 webhook 就绪之间存在一段时间窗：此时资源能写进 etcd，非法配置却通不过校验，也可能因 webhook 不可用而被整体拒绝。把校验规则编进 CRD 的 OpenAPI schema 后，校验由 apiserver 本地执行，不再有可用性依赖，集群升级时也不会出现「CRD 已升级、webhook 还在旧版本」的偏差。代价是与 Kubernetes 版本绑定，这正是 1.22 及更早直接装不上的原因。

### API 版本变更

在为 v1.0 做准备——该版本会把 `Gateway`、`GatewayClass` 和 `HTTPRoute` 从 `v1beta1` 晋级到 `v1`——我们继续推进让已晋级到 `v1beta1` 的资源从 `v1alpha2` 迁出的进程。关于这项变更以及本次发布的其他内容，请参阅 [v0.8.0 发布说明](https://github.com/kubernetes-sigs/gateway-api/releases/tag/v0.8.0)。

## 我如何开始使用 Gateway API？

Gateway API 代表着 Kubernetes 中负载均衡、路由和服务网格 API 的未来。目前已有 20 多个[实现](https://gateway-api.sigs.k8s.io/implementations/)可用（包括 ingress controller 和服务网格），并且这个列表还在增长。

如果你有兴趣开始使用 Gateway API，可以看看 [API 概念文档](https://gateway-api.sigs.k8s.io/concepts/api-overview/)，并尝试一些[指南](https://gateway-api.sigs.k8s.io/guides/getting-started/)。由于这是基于 CRD 的 API，你可以在任何 Kubernetes 1.23+ 集群上安装最新版本。

如果你特别有兴趣参与 Gateway API 的贡献，我们非常欢迎！请随时在仓库中[提交新 issue](https://github.com/kubernetes-sigs/gateway-api/issues/new/choose)，或加入[讨论](https://github.com/kubernetes-sigs/gateway-api/discussions)。也请看看[社区页面](https://gateway-api.sigs.k8s.io/contributing/community/)，其中包含 Slack 频道和社区会议的链接。期待见到你！！

## 延伸阅读

- [GEP-1324](https://gateway-api.sigs.k8s.io/geps/gep-1324/) 概述 GAMMA 的目标与一些重要定义。这个 GEP 对问题空间的讨论很值得一读。
- [GEP-1426](https://gateway-api.sigs.k8s.io/geps/gep-1426/) 定义如何使用 Gateway API 的路由资源（如 `HTTPRoute`）管理服务网格内的流量。
- [GEP-1686](https://gateway-api.sigs.k8s.io/geps/gep-1686/) 在 [GEP-1709](https://gateway-api.sigs.k8s.io/geps/gep-1709/) 的基础上，定义了服务网格声明自己符合 Gateway API 的*一致性 profile*。

尽管这些是 [Experimental](https://gateway-api.sigs.k8s.io/geps/overview/#status) 模式，但请注意它们位于 [`standard` 发布通道](https://gateway-api.sigs.k8s.io/concepts/versioning/#release-channels-eg-experimental-standard)中，因为 GAMMA 计划至今还不需要引入新的资源或字段。

---

## 总结

- **一个字段的改变打开了整个东西向场景**。`parentRef` 从只能指 Gateway 扩展到也能指 Service，`HTTPRoute` 就从「入口规则」变成了「网格内的路由规则」，用户无需学习第二套 API。
- **一致性 profile 解决了「网格不该被迫做 ingress」的问题**。`Mesh` profile 只校验 GAMMA 定义的网格能力，这是 Kuma、Linkerd、Istio 三家能同时宣称 conformant 的前提。
- **升级路径要按 Kubernetes 版本分档**：1.25+ 关掉 validating webhook，1.23/1.24 保留 webhook 等升到 1.25，1.22 及更早无法安装。
- **v0.8.0 是 v1.0 前的准备版本**：`Gateway`/`GatewayClass`/`HTTPRoute` 即将从 `v1beta1` 进 `v1`，现在写 manifest 时应尽量只用这些将 GA 的资源，避开 `v1alpha2`。
- 注意 Experimental 状态指的是 GEP 的成熟度，而 GAMMA 相关能力已经在 `standard` 通道发布，可以在生产评估中使用。
