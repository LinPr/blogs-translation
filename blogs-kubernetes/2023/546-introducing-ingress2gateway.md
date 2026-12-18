# 介绍 ingress2gateway：简化向 Gateway API 的升级

> 原文标题：Introducing ingress2gateway; Simplifying Upgrades to Gateway API
> 原文链接：https://kubernetes.io/blog/2023/10/25/introducing-ingress2gateway/
> 发布日期：2023-10-25
> 原文作者：Lior Lieberman (Google), Kobi Levi (independent)

---

## 核心要点

- [ingress2gateway](https://github.com/kubernetes-sigs/ingress2gateway) 正式发布，用于把现有 Ingress 资源转换成 Gateway API 资源，当前版本 `v0.1.0`。
- 工具目前只能生成 **Gateway 与 HTTPRoute** 两类资源，且只识别当前 namespace 内的 Ingress 与 provider 专有资源。
- 转换出的清单必须先人工复核再 apply，因为 provider 特有的 annotation 未必有对应的 Gateway API 表达能力。
- Ingress 的三大结构性限制：只能覆盖 HTTP 路由的公共子集、权限模型把基础设施与应用配置塞进同一个对象、原生不支持 TCP/UDP/gRPC。
- Gateway API 按角色拆分：基础设施工程师管 GatewayClass、集群运维管 Gateway、应用开发者管 HTTPRoute；支持 5 个最新 Kubernetes 小版本（当时即 1.24+）。
- 迁移是渐进的：先 apply 新资源、验证、切 DNS，确认 Ingress 上不再有流量后再删除。

## 导读

Gateway API 即将 GA，摆在存量用户面前的问题是「几十上百个 Ingress 对象怎么办」。这篇文章介绍官方的迁移工具 ingress2gateway：它读取集群里当前的 Ingress 与 provider 专有资源，转成 Gateway 与 HTTPRoute 的 YAML 输出，而不是直接改你的集群。文中先解释 Ingress 为什么必须被替代（三个结构性限制），再按角色讲清 Gateway API 的分工，最后给出一条七步迁移路径。需要提前知道的是：这个工具在 v0.1.0 阶段覆盖面有限，转换结果必须人工核对，尤其是那些藏在 annotation 里的 provider 特性。

---

> ***更新**：[Ingress2Gateway v1.0](https://kubernetes.io/blog/2026/03/20/ingress2gateway-1-0-release/) 现已发布！*

今天我们发布 [ingress2gateway](https://github.com/kubernetes-sigs/ingress2gateway)，一个能帮你从 [Ingress](https://kubernetes.io/docs/concepts/services-networking/ingress/) 迁移到 [Gateway API](https://gateway-api.sigs.k8s.io) 的工具。Gateway API 距离晋级 GA 只有几周时间了，如果你还没升级，现在是考虑这件事的时候了！

## 背景

在不断演进的 Kubernetes 世界里，网络至关重要。随着越来越多应用被部署到 Kubernetes 集群，如何有效地把这些服务暴露给客户端就成了关键问题。如果你用过 Kubernetes，那你多半熟悉 [Ingress API](https://kubernetes.io/docs/concepts/services-networking/ingress/)，它一直是管理服务外部访问的首选方案。

Ingress API 提供了把外部流量路由到集群内应用的方式，对许多 Kubernetes 用户来说是不可或缺的工具。但 Ingress 有其局限；随着应用变得越来越复杂、对集群的要求越来越高，这些局限会成为瓶颈。

其中一些局限是：

- **公共子集不足** —— 为了在各种 HTTP 代理之间建立共同的最小集合，Ingress 只能容纳基础的 HTTP 路由，把流量切分、header 匹配等现代代理的更多特性挤进了 provider 专有、不可移植的 annotation。
- **权限模型不充分** —— Ingress 的 spec 在同一个对象里同时配置基础设施与应用配置。使用 Ingress 时，集群运维与应用开发者操作同一个 Ingress 对象，却并不了解彼此的角色。这导致基于角色的访问控制不充分，且极易出现配置错误。
- **协议种类缺乏** —— Ingress 主要聚焦于 HTTP(S) 路由，对其他协议（如 TCP、UDP 和 gRPC）没有原生支持。这个限制让它不太适合处理非 HTTP 的工作负载。

下图对比了两者在「谁配什么」上的差别：

![Ingress 把所有配置压进一个对象，运维与开发者只能共管；Gateway API 沿 GatewayClass → Gateway → HTTPRoute 三层切分职责，每一层可以有不同的 owner 与 RBAC。](/images/posts/kubernetes/546-introducing-ingress2gateway/01-roles.svg)

## Gateway API

为了克服这些限制，Gateway API 被设计为一种更灵活、更可扩展、也更强大的服务流量管理方式。

Gateway API 距离 GA（General Availability）发布只有几周时间。它提供了一套用于入口流量控制的标准 Kubernetes API，具备更强的功能、更好的定制性和更大的灵活性。通过聚焦模块化且富有表达力的 API 资源，Gateway API 让描述更丰富的路由配置与模型成为可能。

在 Kubernetes 中从 Ingress API 转向 Gateway API，动力来自 Gateway API 所提供的优势与先进功能，它的基础建立在四条核心原则之上：角色导向、可移植性、表达力和可扩展性。

### 角色导向的方式

Gateway API 采用角色导向的方式，与组织中参与配置 Kubernetes 服务网络的常规角色相对应。这种方式让基础设施工程师、集群运维和应用开发者能够共同处理 Gateway API 的不同方面。

例如，基础设施工程师在部署 GatewayClass 时扮演关键角色。GatewayClass 是集群级资源，充当模板，为派生自它的 Gateway 明确地定义行为，从而为健壮的服务网络奠定基础。

接下来，集群运维使用这些 GatewayClass 来部署 Gateway。Kubernetes Gateway API 中的 Gateway 定义了外部流量如何被引导到集群内的 Service，本质上是把非 Kubernetes 来源桥接到 Kubernetes 感知的目的地。它代表一个「按 GatewayClass 规范配置负载均衡器」的请求。Gateway 的 spec 可能并不完整，因为部分细节可以由 GatewayClass 控制器提供，从而保证可移植性。此外，一个 Gateway 可以关联多个 Route 引用，把特定的流量子集导向指定的服务。

最后，应用开发者配置路由资源（例如 HTTPRoute），以管理配置（如超时、请求匹配/过滤）和服务组合（如到后端的路径路由）。Route 资源定义协议特定的规则，把来自 Gateway 的请求映射到 Kubernetes Service。HTTPRoute 用于多路复用 HTTP 或已终止的 HTTPS 连接。它适用的场景是：你想检查 HTTP 流，并利用 HTTP 请求数据做路由或修改——比如用 HTTP header 做路由，或在传输过程中修改它们。

### 可移植性

凭借 20 多个 [API 实现](https://gateway-api.sigs.k8s.io/implementations/#implementations)，Gateway API 在设计上更易于跨不同实现、集群和环境移植。它有助于减少 Ingress 对不可移植、provider 专有 annotation 的依赖，让你的配置在多个集群之间更一致、更易管理。

Gateway API 承诺支持最新的 5 个 Kubernetes 小版本。这意味着 Gateway API 目前支持 Kubernetes 1.24+。

### 表达力

Gateway API 为广泛的功能提供了标准的、由 Kubernetes 支撑的支持，例如基于 header 的匹配、流量切分、基于权重的路由、请求镜像等。使用 Ingress 时，这些功能需要 provider 专有的自定义 annotation。

> 💡 **译注**：为什么「表达力」要强调"Kubernetes-backed"？Ingress 的 annotation 本质上是字符串，控制器想怎么解析就怎么解析，写错了既没有 schema 校验，也不会在 apply 时报错，只会在流量出问题时才暴露。Gateway API 把这些能力做成带 OpenAPI schema 的字段，`kubectl apply` 阶段就能挡住拼写错误和非法取值——这是可移植性之外另一层更实际的收益。

### 可扩展性

Gateway API 在设计上把可扩展性当作核心特性。它不强制推行一套「通用即唯一」的模型，而是允许在 API 框架的多个层次上关联自定义资源。这种分层的定制方式确保用户能够按自己的具体需求裁剪配置，而不会撑爆主体结构。通过这种方式，Gateway API 促成了更细粒度、更贴合上下文的调整，让标准化与适应性之间达成精细的平衡。在复杂的云原生环境中，这一点尤为宝贵——那里的特定用例需要细致的配置。一个关键区别是：Gateway API 拥有远为广泛的基础特性集，以及一套标准的扩展模式，可以比 Ingress 上的 annotation 更有表达力。

## 升级到 Gateway

从 Ingress 迁移到 Gateway API 看起来令人生畏，但幸运的是 Kubernetes 刚发布了一个简化这一过程的工具。[ingress2gateway](https://github.com/kubernetes-sigs/ingress2gateway) 通过把现有 Ingress 资源转换成 Gateway API 资源来协助迁移。下面是你如何开始使用 Gateway API 与 ingress2gateway：

1. [安装 Gateway 控制器](https://gateway-api.sigs.k8s.io/guides/#installing-a-gateway-controller)，或者[手动安装 Gateway API CRD](https://gateway-api.sigs.k8s.io/guides/#installing-gateway-api)。
2. 安装 [ingress2gateway](https://github.com/kubernetes-sigs/ingress2gateway)。

   如果你本地有 Go 开发环境，可以用下面的命令安装 `ingress2gateway`：

   ```
   go install github.com/kubernetes-sigs/ingress2gateway@v0.1.0
   ```

   这会把 `ingress2gateway` 安装到 `$(go env GOPATH)/bin/ingress2gateway`。

   或者，按[这里](https://github.com/kubernetes-sigs/ingress2gateway#installation)的安装指南操作。
3. 工具安装好之后，就可以用它把集群里的 ingress 资源转换成 Gateway API 资源。

   ```
   ingress2gateway print
   ```

   上面的命令会：

   1. 加载你当前的 Kubernetes 客户端配置，包括活跃的 context、namespace 和认证信息。
   2. 在该 namespace 中查找 ingress 以及 provider 专有的资源。
   3. 把它们转换成 Gateway API 资源（目前只有 Gateways 和 HTTPRoutes）。其他选项可以运行 `-h`，或参考 <https://github.com/kubernetes-sigs/ingress2gateway#options>。
4. 审查转换出的 Gateway API 资源，验证之后再把它们 apply 到集群。
5. 向你的 Gateway 发送测试请求，确认它能工作。你可以用 `kubectl get gateway <gateway-name> -n <namespace> -o jsonpath='{.status.addresses}{"\n"}'` 获取 gateway 地址。
6. 更新 DNS，指向新的 Gateway。
7. 一旦确认不再有流量经过你的 Ingress 配置，就可以安全地删除它了。

整个迁移是「新旧并存、切流验证、再下线」的渐进过程，下图把它画成一条时间轴：

![七步迁移的两个关键安全点：第 4 步必须人工复核转换结果再 apply，第 7 步必须确认 Ingress 上已无流量再删除。DNS 切换发生在验证之后、删除之前。](/images/posts/kubernetes/546-introducing-ingress2gateway/02-migration.svg)

## 小结

实现可靠、可扩展、可伸缩的网络一直是个有挑战的目标。Gateway API 被设计用来改进 Ingress 等现有 Kubernetes 网络标准，减少对具体实现专有 annotation 与 CRD 的依赖。

它是一个 Kubernetes 标准 API，在不同平台和实现之间保持一致，而且最重要的是，它是面向未来的。Gateway API 是 Ingress API 的下一代，但它的范围更大，还扩展到了服务网格和 L4 路由。Gateway API 和 ingress2gateway 由 SIG Network 下的一个专门团队支持，该团队积极投入并管理着这个生态。它也很可能会得到更多更新与社区支持。

### 前路

ingress2gateway 才刚刚起步。我们计划接入更多 provider、引入对更多类型 Gateway API Route 的支持，并确保一切都与 Gateway API 的持续开发顺畅同步。

令人兴奋的是，Gateway API 也在取得重大进展。虽然 v1.0 即将发布，前面仍有大量工作。这个版本纳入了许多新的实验性特性，还有更多功能正处于规划和开发的早期阶段。

如果你有兴趣参与贡献，我们非常欢迎！请查看[社区页面](https://gateway-api.sigs.k8s.io/contributing/community/)，里面有 Slack 频道和社区会议的链接。期待见到你！！

### 有用的链接

- 在 [GitHub](https://github.com/kubernetes-sigs/ingress2gateway) 上参与 Ingress2Gateway 项目
- 提交新 issue —— [ingress2gateway](https://github.com/kubernetes-sigs/ingress2gateway/issues/new/choose)、[Gateway API](https://github.com/kubernetes-sigs/gateway-api/issues/new/choose)。
- 加入我们的[讨论](https://github.com/kubernetes-sigs/gateway-api/discussions)。
- [Gateway API 入门](https://gateway-api.sigs.k8s.io/guides/)
- [Gateway API 实现](https://gateway-api.sigs.k8s.io/implementations/#gateways)

---

## 总结

- **这个工具只做翻译，不改集群**：`ingress2gateway print` 把 YAML 打到标准输出，apply 与否由你决定；这也是它敢在 v0.1.0 就发布的原因——出错代价可控。
- **先看清它不认识什么**：只处理当前 namespace、只产出 Gateway 与 HTTPRoute、只识别内置的那几种 provider。Ingress 里靠 annotation 实现的限流、鉴权、重写等功能大概率转不出来，必须逐条比对。
- **三个限制里权限模型最容易被忽视**：公共子集和协议支持是功能问题，一眼能看出；而「运维和开发者共管同一个 Ingress 对象」是 RBAC 问题，迁移到 Gateway API 后应当顺手把 owner 分层，否则只是换了 API 名字。
- **迁移顺序不能颠倒**：apply 新资源 → 测试请求 → 切 DNS → 观察 Ingress 上是否还有流量 → 最后删除。跳过第 7 步之前的确认，等于在没有回滚路径的情况下丢掉旧配置。
- **Gateway API 的适用范围比 Ingress 大**：除了入口 HTTP 路由，它还覆盖服务网格与 L4，这也是它被称作「下一代」而不只是「v2 版 Ingress」的原因。
