# Kubernetes Gateway API 晋升 Beta

> 原文标题：Kubernetes Gateway API Graduates to Beta
> 原文链接：https://kubernetes.io/blog/2022/07/13/gateway-api-graduates-to-beta/
> 发布日期：2022-07-13
> 原文作者：Shane Utt (Kong), Rob Scott (Google), Nick Young (VMware), Jeff Apple (HashiCorp)

---

## 核心要点

- Gateway API v0.5.0 是首个带 beta 资源的版本：`GatewayClass`、`Gateway`、`HTTPRoute` 三个核心资源晋升到 `v1beta1`。
- 同时引入 `standard` 与 `experimental` 两个发布通道，把「稳定承诺」和「试验田」拆成两套 CRD 分发。
- mesh 方向成立 GAMMA 倡议（Gateway API for Mesh Management and Administration），Cilium Service Mesh、Consul、Istio、Kuma、Linkerd、NGINX Service Mesh、Open Service Mesh 等共同参与。
- 发布时已有超过十几个 Gateway API 实现，覆盖主流 API 网关与服务网格。
- 实验室特性新增两项：Route 可按端口号挂载到 Gateway、URL 重写与路径重定向。
- 下一阶段重点：`GRPCRoute`、Route delegation、L4 的 `TCPRoute`/`UDPRoute`/`TLSRoute` 毕业到 beta。

## 导读

Ingress 的表达能力一直是 Kubernetes 网络层的痛点，Gateway API 就是为此而生的继任者。v0.5.0 是这个项目第一次真正「定型」：三个最重要的资源进入 `v1beta1`，意味着实现方可以据此承诺兼容性。这次发布还做了两件更长远的事——用发布通道把实验性能力隔离出来，以及把 Gateway API 的语义从南北向扩展到东西向（GAMMA）。如果你正在评估要不要从 Ingress 迁移，或者想知道服务网格的配置模型会往哪走，这篇公告把路线图交代得相当完整。

---

我们很高兴宣布 Gateway API v0.5.0 发布。这是第一次，我们最重要的几个 Gateway API 资源晋升到 beta。此外，我们还启动了一项新计划，探索如何把 Gateway API 用于服务网格，并引入了 URL 重写等新的实验性概念。下面我们逐一介绍。

## 什么是 Gateway API？

Gateway API 是一组围绕 [Gateway](https://gateway-api.sigs.k8s.io/api-types/gateway/) 资源（代表底层网络网关/代理服务器）构建的资源集合，通过富有表现力、可扩展、面向角色的接口，为 Kubernetes 提供健壮的服务网络能力。这些接口由众多厂商实现，具有广泛的行业支持。

Gateway API 最初是作为知名 [Ingress](https://kubernetes.io/docs/reference/kubernetes-api/service-resources/ingress-v1/) API 的继任者提出的，其优势包括（但不限于）显式支持多种常用网络协议（如 `HTTP`、`TLS`、`TCP`、`UDP`），以及与传输层安全（TLS）的紧密集成。尤其是 `Gateway` 资源，它让实现方能够把网络网关的生命周期当作 Kubernetes API 来管理。

如果你是一名终端用户，想了解 Gateway API 能带来什么，欢迎直接挑一个适合你的实现上手。本次发布时，主流 API 网关与服务网格已有超过十几个[实现](https://gateway-api.sigs.k8s.io/implementations/)，也有现成的指南可以快速开始探索。

### 快速上手

Gateway API 和 [Ingress](/docs/concepts/services-networking/ingress/) 一样，是 Kubernetes 官方 API。Gateway API 在功能上是 Ingress 的超集，因此能表达更高级的概念。与 Ingress 类似，Kubernetes 内置并不包含 Gateway API 的默认实现；相反，可供选择的[实现](https://gateway-api.sigs.k8s.io/implementations/)很多，这既在底层技术上给了你充分的选择空间，又提供了统一、可移植的使用体验。

先看看 [API 概念文档](https://gateway-api.sigs.k8s.io/concepts/api-overview/)，再看一些[指南](https://gateway-api.sigs.k8s.io/guides/getting-started/)，开始熟悉这些 API 以及它们的工作方式。等你准备动手实践时，打开[实现列表](https://gateway-api.sigs.k8s.io/implementations/)页面，选择一个属于你已熟悉的技术栈、或者你的集群提供商默认使用的实现（如果适用）。Gateway API 是基于[自定义资源定义（CRD）](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/)的 API，所以你需要先把 [CRD 安装](https://gateway-api.sigs.k8s.io/guides/getting-started/#install-the-crds)到集群上才能使用。

如果你特别想为 Gateway API 做贡献，我们非常欢迎！请随时在仓库里[提一个新 issue](https://github.com/kubernetes-sigs/gateway-api/issues/new/choose)，或者加入[讨论](https://github.com/kubernetes-sigs/gateway-api/discussions)。也可以看看[社区页面](https://gateway-api.sigs.k8s.io/contributing/community/)，那里有 Slack 频道和社区会议的链接。

## 发布亮点

### 晋升 Beta

`v0.5.0` 这批发布特别具有历史意义，因为它标志着一些关键 API 在成熟度上成长到了 beta API 版本（`v1beta1`）：

- [GatewayClass](https://gateway-api.sigs.k8s.io/api-types/gatewayclass/)
- [Gateway](https://gateway-api.sigs.k8s.io/api-types/gateway/)
- [HTTPRoute](https://gateway-api.sigs.k8s.io/api-types/httproute/)

这一成果的达成，意味着以下几项毕业标准已经满足：

- API 已被[广泛实现](https://gateway-api.sigs.k8s.io/implementations/)。
- 一致性测试（conformance tests）覆盖了所有资源的基础场景，且已有多个实现通过测试。
- API 表面的大部分内容都在被实际使用。
- Kubernetes SIG Network 的 API 评审者认可晋升到 beta。

这三个资源之所以一起毕业，是因为它们本来就是一套按角色拆分的模型：声明实现、定义侦听、匹配路由，由不同角色分别持有。

{{< figure src="/images/posts/kubernetes/441-gateway-api-graduates-to-beta/01-role-model.svg"
    caption="GatewayClass 由基础设施团队声明实现，Gateway 由集群运维持有，HTTPRoute 由应用团队自管——三层各自独立授权，这是它相对 Ingress 单资源的根本差别。" >}}

关于 Gateway API 的版本管理，请参阅[官方文档](https://gateway-api.sigs.k8s.io/concepts/versioning/)。想知道后续版本有哪些计划，请查看下文「后续步骤」一节。

### 发布通道

本次发布引入了 `experimental` 与 `standard` 两个[发布通道](https://gateway-api.sigs.k8s.io/concepts/versioning/#release-channels-eg-experimental-standard)，它们让项目能更好地平衡「维持稳定」与「支持实验和迭代开发」这两件事。

`standard` 通道包含：

- 已晋升到 beta 的资源
- 已晋升到 standard 的字段（不再被视为实验性）

`experimental` 通道包含 `standard` 通道的全部内容，外加：

- `alpha` 级 API 资源
- 被视为实验性、尚未晋升到 `standard` 通道的字段

发布通道在项目内部用于支撑快速周转的迭代开发，对外则用来向实现方和终端用户标示特性的稳定程度。

本次发布新增了以下实验性特性：

- [Route 可通过指定端口号挂载到 Gateway](https://gateway-api.sigs.k8s.io/geps/gep-957/)
- [URL 重写与路径重定向](https://gateway-api.sigs.k8s.io/geps/gep-726/)

两个通道的关系如下图所示：

{{< figure src="/images/posts/kubernetes/441-gateway-api-graduates-to-beta/02-channels.svg"
    caption="experimental 通道是 standard 通道的超集：同一套 API，先在小范围试新字段，成熟后再毕业进稳定面。" >}}

> 💡 **译注**：为什么要把「发布通道」当成一次正式发布的核心特性？因为 Gateway API 是 CRD 而非编译进 kube-apiserver 的内置 API，它的「版本」完全取决于你安装了哪一套 CRD YAML。两个通道本质上就是两份不同的 CRD 清单：装 `standard` 意味着集群里根本不存在实验性字段，`kubectl apply` 会直接拒绝；装 `experimental` 则能试新功能，但升级时字段语义可能变。这比在单个 CRD 里堆 `alpha` 字段更干净——它把「我承诺什么」变成了一个安装期的显式选择，而不是文档里的脚注。

### 其他改进

`v0.5.0` 发布的完整变更清单，请参阅 [v0.5.0 release notes](https://github.com/kubernetes-sigs/gateway-api/releases/tag/v0.5.0)。

## 面向服务网格的 Gateway API：GAMMA 倡议

一些服务网格项目[已经实现了对 Gateway API 的支持](https://gateway-api.sigs.k8s.io/implementations/)。Service Mesh Interface（SMI）API 与 Gateway API 之间存在显著重叠，这[在 SMI 社区引发了讨论](https://github.com/servicemeshinterface/smi-spec/issues/249)，探索两者整合的可能。

我们很高兴宣布，服务网格社区——包括来自 Cilium Service Mesh、Consul、Istio、Kuma、Linkerd、NGINX Service Mesh 和 Open Service Mesh 的代表——正共同组建 [GAMMA 倡议](https://gateway-api.sigs.k8s.io/contributing/gamma/)。这是 Gateway API 子项目下专门负责「面向网格的管理与运维（Gateway API for Mesh Management and Administration）」的工作流。

该小组将产出[增强提案](https://gateway-api.sigs.k8s.io/geps/overview/)，内容包括面向网格及网格周边用例的资源、补充与规范修改。

这项工作已经起步，从[探索用 Gateway API 承载服务间流量](https://docs.google.com/document/d/1T_DtMQoq2tccLAtJTpo3c0ohjm25vRS35MsestSL9QU/edit#heading=h.jt37re3yi6k5)开始，后续将继续在认证、授权策略等方向推进增强。

## 后续步骤

随着我们继续把 API 打磨到可用于生产场景，以下是后续几个 Gateway API 版本的重点工作：

- [GRPCRoute](https://github.com/kubernetes-sigs/gateway-api/blob/main/geps/gep-1016.md)，用于 [gRPC](https://grpc.io/) 流量路由
- [Route delegation](https://github.com/kubernetes-sigs/gateway-api/pull/1085)（路由委派）
- L4 API 成熟化：把 [TCPRoute](https://github.com/kubernetes-sigs/gateway-api/blob/main/apis/v1alpha2/tcproute_types.go)、[UDPRoute](https://github.com/kubernetes-sigs/gateway-api/blob/main/apis/v1alpha2/udproute_types.go) 和 [TLSRoute](https://github.com/kubernetes-sigs/gateway-api/blob/main/apis/v1alpha2/tlsroute_types.go) 晋升到 beta
- [GAMMA 倡议](https://gateway-api.sigs.k8s.io/contributing/gamma/)——面向服务网格的 Gateway API

如果这份清单上有你想参与的项，或者有不在清单上、但你认为应该进入路线图的内容，请到 Kubernetes Slack 的 #sig-network-gateway-api 频道，或参加我们每周的[社区会议](https://gateway-api.sigs.k8s.io/contributing/community/#meetings)。

本文是[原文](https://gateway-api.sigs.k8s.io/blog/2022/graduating-to-beta/)的镜像。

---

## 总结

- **版本信号**：`v1beta1` 是 Gateway API 第一次给出可依赖的兼容性承诺，`GatewayClass`/`Gateway`/`HTTPRoute` 三个资源是这次的主角。
- **通道机制**：`standard` 与 `experimental` 是两套 CRD 清单，选哪个在安装时就决定了你的集群里能出现哪些字段，而不是靠文档约定。
- **角色模型**：三层资源对应三种角色（基础设施、集群运维、应用团队），这是它相比 Ingress「一个资源谁都能改」的实质进步。
- **南北向到东西向**：GAMMA 意味着 Gateway API 的目标不再只是入口流量，而是与服务网格的配置模型收敛。
- **迁移建议**：已有 Ingress 不必急着搬，先把 `HTTPRoute` 的匹配语义和角色边界摸清；有网格需求的团队可以关注 GAMMA 的进展再定方案。
- **容易误读的点**：装上 CRD 不等于有了网关能力，Kubernetes 仍然不带默认实现，必须另选一个控制器。
