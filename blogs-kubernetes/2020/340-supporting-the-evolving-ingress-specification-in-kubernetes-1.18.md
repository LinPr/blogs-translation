# 在 Kubernetes 1.18 中支持不断演进的 Ingress 规范

> 原文标题：Supporting the Evolving Ingress Specification in Kubernetes 1.18
> 原文链接：https://kubernetes.io/blog/2020/06/05/supporting-the-evolving-ingress-specification-in-kubernetes-1.18/
> 发布日期：2020-06-05
> 原文作者：Alex Gervais (Datawire.io)

---

## 核心要点

- Kubernetes 1.18 为 Ingress API 带来三项实质新增：`pathType` 字段、`IngressClass` 资源、主机名通配符。
- `pathType` 取值为 `ImplementationSpecific`（默认）、`exact`、`prefix`，把「路径怎么算匹配」从各家实现的自由裁量变成 API 契约，直接提升跨控制器的可移植性。
- `IngressClass` 把长期约定俗成的 `kubernetes.io/ingress.class` annotation 正式资源化，并通过 `spec.controller` 声明由哪个控制器实现、`spec.parameters` 为未来扩展留口子。
- Ambassador 选定控制器名 `getambassador.io/ingress-controller`，该值必须与 IngressClass 的 `spec.controller` 一致，才能把 Ingress 与某个 Ambassador 部署绑定起来。
- 因为默认值仍是 `ImplementationSpecific`，Ambassador 沿用自家 Mappings 的 prefix 匹配规则，存量 Ingress **无需改动**即可继续工作。
- 该团队把规范变化先翻译成一套开放的 [一致性测试套件](https://github.com/kubernetes-sigs/ingress-controller-conformance)，再接入 CI，用 KIND 集群做端到端验证，避免依赖云上环境产生费用。

## 导读

Ingress 是 Kubernetes 里最典型的「API 很小、实现很大」的资源：规范只描述路由规则，真正匹配路径、加载证书、转发流量的都是某个具体的 ingress controller。Kubernetes 1.18 补上了三块长期缺失的拼图，把模糊地带收紧成契约。这篇文章出自 Ambassador（一个基于 Envoy 的开源 ingress controller）团队之手，讲的是**实现方**如何接住这次演进：先把新规范翻译成可执行的一致性测试，再改代码，最后用 KIND 把每次 CI 都跑成端到端验证。读完你能判断自己集群里的 Ingress 清单需要改什么，以及为什么 `ImplementationSpecific` 这个默认值对平滑升级如此关键。

---

今年早些时候，Kubernetes 团队发布了 [Kubernetes 1.18](https://kubernetes.io/blog/2020/03/25/kubernetes-1-18-release-announcement/)，其中扩展了 Ingress。这篇博客将带你走一遍新的 Ingress 规范里有什么、它对应用意味着什么，以及如何升级到支持新规范的 ingress controller。

### 什么是 Kubernetes Ingress

在 Kubernetes 中部署应用时，许多人遇到的第一个挑战就是：如何把流量引入集群。[Kubernetes ingress](https://kubernetes.io/docs/concepts/services-networking/ingress/) 是一组路由规则，规定了外部用户如何访问运行在 Kubernetes 集群中的服务。暴露应用有[三种常见做法](https://blog.getambassador.io/kubernetes-ingress-nodeport-load-balancers-and-ingress-controllers-6e29f1c44f2d)：

- 用 `NodePort` 在每台节点上的某个端口暴露应用
- 用 `LoadBalancer` 类型的 Service 创建一个外部负载均衡器，指向集群内的某个 Kubernetes Service
- 使用 Kubernetes Ingress 资源

### Kubernetes 1.18 Ingress 有什么新东西

Kubernetes 1.18 对 Ingress API 有三项重要新增：

- 新的 `pathType` 字段
- 新的 `IngressClass` 资源
- 支持主机名中的通配符

新的 `pathType` 字段让你可以指定 Ingress 路径应当如何匹配。该字段支持三种类型：`ImplementationSpecific`（默认）、`exact` 和 `prefix`。显式定义路径匹配的预期行为，能让每个 ingress controller 都满足用户需求，并提升不同 ingress controller 实现之间的可移植性。

`IngressClass` 资源规定了 Ingress 应当由控制器如何实现。它的加入是为了把广泛使用但从未标准化的 `kubernetes.io/ingress.class` annotation 正式化，同时为各实现特有的扩展与配置留出空间。

关于这些变化以及主机名通配符的支持，可以在[之前的一篇博客](https://kubernetes.io/blog/2020/04/02/improvements-to-the-ingress-api-in-kubernetes-1.18/)里读到更详细的说明。

> 💡 **译注**：这三项改动的共同点是「把隐式约定变成显式声明」。在此之前，`kubernetes.io/ingress.class` 只是一个普通 annotation，没有任何 schema 校验；不同 controller 对同一条 `path: /foo` 的理解可能是前缀匹配也可能是精确匹配，清单换个 controller 就跑出不同结果。`IngressClass` 和 `pathType` 把这两处不确定性搬进了 API server 的校验范围，代价是存量清单要补字段（靠默认值兜住），收益是「换 controller 不用改清单」这件事第一次变得可预期。

## 支持 Kubernetes ingress

[Ambassador](https://www.getambassador.io) 是一个基于 Envoy 的开源 ingress controller。我们坚信应当支持 Kubernetes ingress 这样的通用标准——我们在 2019 年就采纳并[公布了初步支持](https://blog.getambassador.io/ambassador-ingress-controller-better-config-reporting-updated-envoy-proxy-99dc9139e28f)。

每个 Ambassador 版本都会经过严格测试。因此我们也贡献了一套[开放的一致性测试套件](https://github.com/kubernetes-sigs/ingress-controller-conformance)来支持 Kubernetes ingress。最初的测试代码由我们编写，随着 Ingress 规范向稳定的 v1 GA 版本演进，我们会持续迭代新特性和不同版本的覆盖。文档与用法示例是我们的首要任务之一。我们清楚用起来会有多复杂，尤其是在从旧版本 API 迁移的时候。

按照测试驱动开发的路子，我们支持 Ambassador 中 Ingress 改进的第一步，就是把修订后的规范——无论是 API 层面还是行为层面——翻译成一套可理解的测试套件。这套测试虽然仍在密集开发、反复迭代，但很快就接进了 Ambassador 的 CI 基础设施与验收标准。这意味着往后对 Ambassador 代码库的每一次改动，都会遵守 Ingress API，并在一个轻量的 [KIND 集群](https://kind.sigs.k8s.io/)里做端到端测试。用 KIND 让我们能快速迭代，同时把云厂商的账单压住，还能用预发布版本试跑尚未发布的 Kubernetes 特性。

下图示意了从 Ingress 资源到数据面配置的落地路径：

{{< figure src="/images/posts/kubernetes/340-supporting-the-evolving-ingress-specification-in-kubernetes-1.18/01-ingress-flow.svg"
    caption="Ingress 通过 ingressClassName 归属到某个 IngressClass，后者用 spec.controller 指定实现；Ambassador 据此 watch 这些资源并翻译成 Envoy 配置。" >}}

### 采纳一份新规范

在整体理解了 Kubernetes 1.18 引入的 Ingress 新增内容、并且手上有一套测试套件之后，我们着手调整 Ambassador 的代码，让它能够把高层的 Ingress API 资源翻译成 Envoy 的配置与构造。幸运的是 Ambassador 早就支持旧版本的 ingress 功能，所以开发工作是增量的。

我们最终确定的控制器名是 `getambassador.io/ingress-controller`。这个值与 Ambassador 的域名和 CRD 版本保持一致，必须用它把 IngressClass 的 `spec.controller` 与某个 Ambassador 部署关联起来。新的 IngressClass 资源通过设置 `spec.parameters` 字段来支持可扩展性。目前 Ambassador 没有使用这个字段，它的用途保留给未来的开发。

路径现在可以通过 `pathType` 字段定义不同的匹配行为。该字段默认取 `ImplementationSpecific`，出于向后兼容的考虑，它使用与 [Ambassador Mappings](https://www.getambassador.io/docs/latest/topics/using/mappings/) 的 prefix 字段以及旧版 Ingress 规范相同的匹配规则。

### Kubernetes Ingress Controller

Kubernetes 文档里有一份完整的 [Kubernetes ingress controller 列表](https://kubernetes.io/docs/concepts/services-networking/ingress-controllers/)。目前，Ambassador 是唯一支持这些 Ingress 规范新增内容的 ingress controller。Ambassador 由 [Envoy Proxy](https://www.envoyproxy.io) 驱动，是今天体验新 ingress 规范最快的方式。

看看这些资源：

- GitHub 上的 Ambassador：[https://www.github.com/datawire/ambassador](https://www.github.com/datawire/ambassador)
- Ambassador [文档](https://www.getambassador.io/docs)
- [Ingress API 的改进](https://kubernetes.io/blog/2020/04/02/improvements-to-the-ingress-api-in-kubernetes-1.18/)

或者来 [Slack](http://d6e.co/slack) 加入社区！

---

## 总结

- **先有测试再改代码**：把规范（API 与行为两层）翻译成可执行断言，是把「我们支持 1.18」从口头承诺变成 CI 门禁的唯一办法；一致性套件对外开放后，收益会扩散到整个 controller 生态。
- **默认值决定了迁移成本**：`pathType` 默认 `ImplementationSpecific`、并要求 controller 保持旧行为，意味着存量清单不改也能跑，升级是渐进的而非断崖式的。
- **`spec.controller` 是绑定的唯一凭据**：IngressClass 与具体控制器实例之间的关联不是靠名字猜的，写错这个字符串，Ingress 会静默地不被任何控制器接管。
- **KIND 是被低估的测试基础设施**：它让「在真实 Kubernetes 上验证控制面逻辑」的成本降到接近单元测试，同时避免了云上集群的开销与配额限制。
- **容易踩的坑**：把 `pathType` 显式写成 `exact` 后，`/api` 不再匹配 `/api/v1`，而旧清单可能一直依赖这种前缀行为；升级前建议先用一致性套件或 dry-run 对照一遍。
- **一句话**：Ingress 的演进不是加字段，而是把「各实现各自解释」的部分逐步收归 API 契约。
