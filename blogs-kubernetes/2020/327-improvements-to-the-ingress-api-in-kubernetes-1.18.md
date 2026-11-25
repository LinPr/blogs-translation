# Kubernetes 1.18 中 Ingress API 的改进

> 原文标题：Improvements to the Ingress API in Kubernetes 1.18
> 原文链接：https://kubernetes.io/blog/2020/04/02/improvements-to-the-ingress-api-in-kubernetes-1.18/
> 发布日期：2020-04-02
> 原文作者：Rob Scott (Google), Christopher M Luciano (IBM)

---

## 核心要点

- Kubernetes 1.18 为 Ingress API 带来三项实质新增：`pathType` 字段、`IngressClass` 资源、主机名通配符。
- `pathType` 提供 `ImplementationSpecific`（默认）、`Exact`、`Prefix` 三种取值，终于把「路径怎么算匹配」从各家 Controller 的实现细节提升为 API 契约。
- `IngressClass` 资源用 `controller` 字段声明由哪个控制器实现，并可通过 `parameters` 引用自定义 CRD 传参；旧的 `kubernetes.io/ingress.class` annotation 就此正式废弃。
- 在 `IngressClass` 上打 `ingressclass.kubernetes.io/is-default-class=true`，即可让未指定 `ingressClassName` 的新 Ingress 自动归属该类。
- 通配符只覆盖单个 DNS label：`*.foo.com` 匹配 `bar.foo.com`，但不匹配 `baz.bar.foo.com`，也不匹配 `foo.com`。
- Ingress 计划在 1.19 从 beta 毕业为 stable；更具可配置性的后继者是当时称为 Service APIs（即后来的 Gateway API）的新 API 组。

## 导读

Ingress API 让大量控制器能够用简单的方式管理进入 Kubernetes 工作负载的入站流量，但长期以来「路径怎么匹配」「谁来处理这个 Ingress」两件事都停留在约定俗成的层面。Kubernetes 1.18 用三项改动把它们收归 API：`pathType` 把匹配语义显式化，`IngressClass` 把控制器归属资源化，主机名通配符则补上了 `*.foo.com` 这类早已被广泛支持的写法的规范定义。这篇文章逐项说明了三者的取值、语义与迁移方式，并给出了合并使用的完整清单示例。读完你能判断存量 Ingress 清单需要改哪些字段，以及为什么「单层通配」是个有意的限制。

---

Kubernetes 中的 Ingress API 让大量控制器得以用简单而强大的方式，管理访问 Kubernetes 工作负载的入站网络流量。在 Kubernetes 1.18 中，我们为这个 API 做了三项重要新增：

- 一个新的 `pathType` 字段，用于指定 Ingress 路径应当如何匹配。
- 一个新的 `IngressClass` 资源，用于指定 Ingress 应由哪些控制器实现。
- 支持主机名中的通配符。

## 用路径类型实现更好的路径匹配

路径类型（path type）这个新概念让你可以指定一条路径应当如何匹配。目前支持三种类型：

- **ImplementationSpecific（默认）：** 在这种路径类型下，匹配方式由实现该 `IngressClass` 的控制器自行决定。各实现既可以把它当作独立的 `pathType` 处理，也可以让它与 `Prefix` 或 `Exact` 完全一致。
- **Exact：** 精确匹配 URL 路径，且区分大小写。
- **Prefix：** 基于以 `/` 分隔的 URL 路径前缀进行匹配。匹配区分大小写，并按路径元素逐个比较。

同一个 `path: /example`，两种类型的命中结果并不相同：`Exact` 只认全等，`Prefix` 则把 `/example` 之后的所有子路径都算进来。

{{< figure src="/images/posts/kubernetes/327-improvements-to-the-ingress-api-in-kubernetes-1.18/01-pathtype.svg"
    caption="Exact 与 Prefix 的匹配差异：Exact 要求整条路径全等，Prefix 按 / 分段后逐段比较，因此 /example/sub 在 Prefix 下命中、在 Exact 下不命中。" >}}

> 💡 **译注**：`pathType` 之所以是「必填项」而不是「可选优化」，是因为此前 Ingress 的路径语义完全由各 Controller 自己解释——同一个 `path: /example`，Nginx Ingress 默认按前缀处理，某些实现却按全等处理。这意味着把清单从一个集群搬到另一个集群，路由行为可能悄悄改变。`ImplementationSpecific` 保留了旧行为的兼容空间，而 `Exact`/`Prefix` 提供了跨实现一致的可移植语义；从 1.18 起，凡是关心可移植性的清单都应当显式写出 `pathType`。

## 用 Ingress Class 扩展配置能力

Ingress 资源在设计上以简洁为先，只提供一小批在所有场景下都适用的字段。随着使用场景不断演化，各实现开始依赖一长串自定义 annotation 来做进一步配置。新的 `IngressClass` 资源提供了一种替代部分 annotation 的方式。

每个 `IngressClass` 都会指明应由哪个控制器来实现该 class 的 Ingress，并且可以引用一个自定义资源来传递额外参数。

```
apiVersion: "networking.k8s.io/v1beta1"
kind: "IngressClass"
metadata:
  name: "external-lb"
spec:
  controller: "example.com/ingress-controller"
  parameters:
    apiGroup: "k8s.example.com/v1alpha"
    kind: "IngressParameters"
    name: "external-lb"
```

从「Ingress 声明自己要哪个 class」，到「Controller 按 class 认领」，这条链路在 1.18 中第一次成为可以显式表达的 API 关系：

{{< figure src="/images/posts/kubernetes/327-improvements-to-the-ingress-api-in-kubernetes-1.18/02-ingressclass.svg"
    caption="Ingress 通过 ingressClassName 指向 IngressClass，IngressClass 用 controller 字段声明实现方，parameters 则可引用自定义 CRD 传递实现相关的配置。" >}}

### 指定 Ingress 的 Class

Ingress 的 spec 中新增了 `ingressClassName` 字段，用于引用应当实现该 Ingress 的 `IngressClass`。

### 废弃 Ingress Class Annotation

在 Kubernetes 1.18 引入 `IngressClass` 资源之前，Ingress class 这个类似的概念通常通过在 Ingress 上打 `kubernetes.io/ingress.class` annotation 来指定。这个 annotation 从未被正式定义，但被 Ingress 控制器广泛支持，现在应当被视为正式废弃。

### 设置默认 IngressClass

可以把集群中某个特定的 `IngressClass` 标记为默认。在 IngressClass 资源上把 `ingressclass.kubernetes.io/is-default-class` annotation 设为 true，即可确保未指定 `ingressClassName` 的新 Ingress 会被赋予这个默认 `IngressClass`。

## 支持主机名通配符

许多 Ingress 提供方早已支持 `*.foo.com` 匹配 `app1.foo.com` 这样的通配符主机名匹配，但在此之前，规范假定 host 是精确的 FQDN 匹配。现在 host 既可以是精确匹配（例如 "`foo.bar.com`"），也可以是通配符（例如 "`*.foo.com`"）。精确匹配要求 HTTP host header 与 Host 设置一致；通配符匹配则要求 HTTP host header 等于该通配符规则的后缀。

| Host | Host header | 是否匹配？ |
| --- | --- | --- |
| `*.foo.com` | `bar.foo.com` | 匹配，基于共享后缀 |
| `*.foo.com` | `baz.bar.foo.com` | 不匹配，通配符只覆盖单个 DNS label |
| `*.foo.com` | `foo.com` | 不匹配，通配符只覆盖单个 DNS label |

> 💡 **译注**：只允许单层通配是有意的保守设计。如果 `*.foo.com` 能匹配 `baz.bar.foo.com`，那么一条规则就等价于「foo.com 下的整个子树」，这让 TLS 证书的匹配边界、以及不同团队共享同一父域时的规则隔离都变得难以推理。限制在单个 label，使一条通配规则的作用域恰好等于一张单层通配证书（`*.foo.com`）能覆盖的范围。

### 组合起来用

这些新的 Ingress 特性带来了远为丰富的可配置性。下面是一个同时使用 pathType、`ingressClassName` 和主机名通配符的 Ingress 示例：

```
apiVersion: "networking.k8s.io/v1beta1"
kind: "Ingress"
metadata:
  name: "example-ingress"
spec:
  ingressClassName: "external-lb"
  rules:
  - host: "*.example.com"
    http:
      paths:
      - path: "/example"
        pathType: "Prefix"
        backend:
          serviceName: "example-service"
          servicePort: 80
```

### Ingress Controller 的支持情况

由于这些特性是 Kubernetes 1.18 新增的，每个 Ingress 控制器实现都需要一些时间来开发对它们的支持。请查阅你所使用的 Ingress 控制器的文档，了解它们将在何时支持这些新功能。

## Ingress 的未来

Ingress API 预计将在 Kubernetes 1.19 中从 beta 毕业为 stable API。它将继续为 Kubernetes 工作负载提供一种简单的入站网络流量管理方式。这个 API 有意保持简单轻量，但对于更高级的使用场景，社区一直有更强的可配置性诉求。

目前社区正在开发一套高度可配置的新 API，未来将作为 Ingress 的替代选择。这套 API 被称为新的 "Service APIs"。它们并不打算替换任何现有 API，而是为复杂场景提供一个可配置性更强的替代方案。更多信息请查看 [GitHub 上的 Service APIs 仓库](http://github.com/kubernetes-sigs/service-apis)。

## 总结

- **三件事各解决一个痛点**：`pathType` 解决「匹配语义不可移植」，`IngressClass` 解决「控制器归属靠约定」，通配符解决「规范落后于实现」。
- **迁移优先级**：先把存量 Ingress 的 `pathType` 显式补上（默认值 `ImplementationSpecific` 只是兼容，不是承诺），再把 `kubernetes.io/ingress.class` annotation 换成 `ingressClassName` + `IngressClass` 资源。
- **默认 class 是集群级开关**：给某个 IngressClass 打默认标记后，所有未写 `ingressClassName` 的 Ingress 都会归它管；升级前先确认这个「隐式默认」不会把原本无人认领的 Ingress 突然接走。
- **通配符的作用域边界**：单层通配意味着 `*.foo.com` 覆盖的是一层子域，跨层和裸域都需要单独写规则，规划证书与路由时要一并考虑。
- **1.18 只是过渡站**：这些字段在 `networking.k8s.io/v1beta1` 中落地，1.19 才随 Ingress 一起转正；真正复杂的东西（流量切分、header 匹配、跨命名空间路由）留给了 Service APIs，也就是后来的 Gateway API。
- **一句话**：1.18 的 Ingress 改动不新增能力，而是把「各家实现各行其是」的部分写成了规范——升级后最该做的是显式化，而不是加功能。
