# 现代 Kubernetes 网络策略指南

> 原文标题：A guide to modern Kubernetes network policies
> 原文链接：https://www.cncf.io/blog/2024/08/28/__trashed-5/
> 发布日期：2024-08-28
> 原文作者：Scott Rigby

---

## 核心要点

- Kubernetes 网络策略分两大类：**L4 策略**（原生 `NetworkPolicy`，按 Pod 标签与端口授权）与 **L7 策略**（由 service mesh 如 Linkerd 实现，按 HTTP/gRPC 语义与服务身份授权）。
- L4 策略的致命短板有三条：**无法记录安全事件日志**、存在 Pod 与 IP 映射不一致的 **split brain** 风险、**IP 与端口可被伪造**，因此属于「必要但不充分」的控制项。
- L7 策略基于 mTLS 建立的服务身份而非 IP 授权，天然免疫 split brain，并且可以精确到「允许 Service A 调用 Service B 的 `/foo/bar` 端点」。
- Linkerd 的策略分 **Default**（安装/升级时设定，决定是否放行 mesh 内、同集群流量）与 **Dynamic**（由 CRD 定义，可热更新、细粒度控制），两者配合使用。
- Linkerd 用三个 CRD 拆分授权：`Server`（流量目标）、`MeshTLSAuthentication` / `NetworkAuthentication`（认证规则）、`AuthorizationPolicy`（把前两者绑定）。
- L4 与 L7 可以**同时生效**，构成纵深防御；Linkerd 2.16 起支持 IPv6，但其策略至今不支持 UDP 或非 TCP 流量。

## 导读

「给集群配个 NetworkPolicy」几乎是所有 Kubernetes 安全清单的第一项，但很少有人讲清它为什么不够。这篇来自 Buoyant（Linkerd 背后的公司）的指南把网络策略按 OSI 模型切成 L4 与 L7 两类，逐条对比它们的原理、写法、优缺点和适用边界。读完之后你能明确两件事：什么时候原生 `NetworkPolicy` 就够、什么时候必须引入 service mesh；以及为什么「两者叠加」不是冗余，而是纵深防御。文章后半段用同一份「只允许 service-a 访问 service-b 的 8080」需求，给出了 L4 单资源与 Linkerd 三 CRD 两种写法，是理解 L7 策略抽象层次的最佳对照。

---

在 Kubernetes 的世界里，网络策略（network policy）对控制集群内流量至关重要。但它们究竟是什么？又该在什么时候、为什么、以什么方式实施？

无论你是想更深入理解网络的现有 Kubernetes 用户，还是试图把自己网络知识映射到 Kubernetes 上的传统网络工程师，来对地方了。

这篇指南面向所有想了解如何对 Kubernetes 网络流量做基于策略的控制的人。你会学到：不同类型的策略、它们为什么重要、各自的利弊、如何定义它们，以及何时组合使用。

## 什么是网络策略？

网络策略用于定义在 Kubernetes 集群中，哪些流量允许进入（ingress）、离开（egress），以及在 Pod 之间流转。

和其他 Kubernetes 资源一样，网络策略是声明式配置，集群内的组件会用它来强制实施哪些流量在什么情况下被允许或拒绝。

但当你决定了要实施哪些策略，真正落到 Kubernetes 资源清单里去定义它们时，会发现有好几套选择。有 Kubernetes 原生的 `NetworkPolicy` 资源，也有生态里其他工具定义的自定义资源，例如 Cilium、Calico、Istio，以及——本文的重点——Linkerd。与其逐个比较这些工具和选项，我们不如退后一步，讲清这些不同的策略定义方式所归属的两个大类。

宽泛地说，网络策略可以分为 **Layer 4（L4）** 与 **Layer 7（L7）** 两类。这是什么意思？我知道你在想什么——七层卷饼（7-layer burrito）！很接近，但不是。这里说的是 Open Systems Interconnection（OSI）模型的七个层。

（趣闻：七层卷饼的灵感来自 7 层蘸酱，后者在 1980 年代风靡一时，但它的登场时间比 1980 年发布的 OSI 模型晚了不到一年。是巧合吗？我把互联网史料留给读者自己判断，包括[当年怒斥 OSI 是骗局的那篇檄文](https://web.archive.org/web/19990826193318/http://www.europa.com/~dogman/osi/)、一份[作为网络 RFC 提案的 IETF 草稿](https://datatracker.ietf.org/doc/html/draft-lohsen-ip-burrito-00)，以及 [xkcd 里藏的那个致敬](https://xkcd.com/1417/)。）

把网络 OSI 模型画成七层卷饼（[来源](https://images.app.goo.gl/dJLKcVTALii589f28)）

OSI 模型把网络通信拆成 7 层。虽然这个模型可能有点过时——很多人反复说过，互联网其实并不是这样运作的——但第 4 层和第 7 层对我们的目的来说仍然是有效的参照。

「L4」指 OSI 模型的第四层——传输层，涵盖 TCP 这类协议。「L7」对应（你猜对了！）OSI 的第七层——应用层通信，包括 HTTP、gRPC 以及其他应用层专有协议。就 Kubernetes 网络策略而言，L4 策略工作在集群层面，L7 策略工作在应用层面。和 OSI 各层本身一样，L4 与 L7 网络策略本就是要配合使用的。

这篇指南会同时探讨这两类策略，涵盖它们如何定义、各自的优势与局限，以及它们在实现零信任安全模型中的作用。

## L4 网络策略

> 💡 **译注**：原文此处的小节正文误写成了 L7 的描述（"Layer 7 network policies operate at the application layer…"），与 L4 标题不符，属于上下游编辑时串行。按上下文，本节应讲的是 L4 按 IP/端口做粗粒度控制，L7 的详细描述见下一节「L7 网络策略」。这里保留原文以存真，读者按标题理解即可。

Layer 7 网络策略工作在应用层，能理解 HTTP 和 gRPC 这类协议。与 L4 策略不同，L7 策略允许更细粒度的控制，比如允许「Service A 调用 Service B 的 `/foo/bar` 端点」，或者「Service B 只与经过 mTLS 的 Service 通信」。

### L4 网络策略如何工作

L4 策略由 CNI 插件实现，通过配置内核的包过滤（例如使用 Netfilter/iptables 或 eBPF），针对不同服务中 Pod 对应的 IP 地址与端口号生效。举例来说，如果你想实施一条「Service A 不能访问 Service B 的 8080 端口」的策略，系统会在服务及其对应 Pod 变化时动态维护这些规则。实现方式是通过 `podSelector`，按标签选中命名空间或 Pod。

下面是一个简单的 L4 网络策略示例，它规定只有来自 service-a 的 TCP 流量才被允许访问 service-b 的 Pod 上的 8080 端口。一旦创建了一个 `policyTypes` 中含 "Ingress"、且选中 service-b 中 Pod 的 `NetworkPolicy`，那些 Pod 就被视为「对 Ingress 已隔离」。这意味着只有匹配所有 ingress 列表组合的入站流量才被允许。对那些被允许的连接的回复流量是隐式放行的。Kubernetes 文档的 [Network Policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/) 概念页里还有更多选项，包括显式的 egress 规则，但解释 L4 策略在 Kubernetes 中的整体作用，我们只需要这个简单例子：

```
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: service-a-to-b
  namespace: default
spec:
  podSelector:
    matchLabels:
      app: service-b
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: service-a
    ports:
    - protocol: TCP
      port: 8080
```

### L4 网络策略的优缺点

优点：

- 内置于大多数 CNI 插件，随时可用。

缺点：

- 只能用 Pod 标签和端口来表达策略，对具体路由或服务名缺乏粒度。
- 能表达的规则类型有限——例如无法要求所有流量必须经过统一网关。
- 无法记录安全事件。
- 易受「split brain」场景影响：Pod 与 IP 地址的映射可能不一致，从而可能放行未授权访问。
- IP 地址与端口可以被伪造，可能导致安全突破。现代安全范式早已超越了这些简单构造。

### 什么时候该用 L4 网络策略？

L4 网络策略的优点是易于理解，且在 Kubernetes 中广泛可用。但考虑到它在安全上的（虽小却不容忽视的）弱点、表达能力的不足，以及无法记录安全事件，L4 策略属于「必要但不充分」的控制项；随着安全水位提升，最终应当与其他控制手段（例如 L7 网络策略）组合使用。

## L7 网络策略

Layer 7 网络策略工作在应用层，能理解 HTTP 和 gRPC 这类协议。与 L4 策略不同，L7 策略可以直接使用服务名，并支持诸如「允许 Service A 与 Service B 通信」或「Service B 只与经过 mTLS 的 Service 通信」这样的策略。这些策略还允许更细粒度的控制，比如允许「Service A 调用 Service B 的 `/foo/bar` 端点」。

### 用 Linkerd 实现 L7 策略

在 Kubernetes 中，L7 策略通常通过 Linkerd 这类 service mesh 实现，并表示为 [Custom Resource](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/)，例如 ***Server.policy.linkerd.io***。Linkerd 代理 HTTP 与 gRPC 调用、理解这些协议，并据此实施策略。更多细节见 [Linkerd 的 server policy 文档](https://linkerd.io/2.15/features/server-policy/)。

### L7 策略如何工作

Linkerd 在服务端实施策略，也就是说，Service A 的代理保护的是对 A 自身（即 Service A 服务端）的访问，与调用方是谁无关。这些策略基于双向 TLS（mTLS）建立的服务身份，从而忽略 IP 地址，转而依赖连接的密码学属性。这种方法是为在分布式系统中顺畅工作而设计的，类似开放互联网——在那种环境里，系统之间的协调是不可靠的。

需要注意，Linkerd 有两类策略：Default 和 Dynamic。

Default 策略在安装或升级 Linkerd 时设定。这类策略让你根据客户端是否位于你的 service mesh 之内、或是否位于同一集群（后一项检查在跨多集群的 mesh 场景里很有用）来放行或拒绝流量。此外还有一条拒绝所有流量的策略。除非明确指定了其中某一条，否则所有流量都被允许（这样安装 Linkerd 时世界才不至于崩塌！）你也可以按命名空间、按工作负载覆盖这条策略。关于 Default 策略可以看[这里](https://linkerd.io/2.15/reference/authorization-policy/#default-policies)，但本文只需知道它们存在并与 Dynamic 策略配合工作。

Dynamic 策略与 Default 策略不同，它允许你通过更新控制策略的自定义资源，在运行中即时改变策略行为。Dynamic 策略也叫「细粒度」策略，因为它们可以针对特定的服务、端口、路由等等控制流量。与单一的 L4 ***NetworkPolicy.networking.k8s.io*** 资源相比，Linkerd 的 Dynamic 策略由多个 CRD 表示，以便支持更细的规则，并通过在多个相关策略之间复用来减少重复。

下面用一张图展示这三类 CRD 的关系：一条 `AuthorizationPolicy` 把「保护哪个目标」和「谁被允许访问」绑定在一起。

{{< figure src="/images/posts/cncf/911-__trashed-5/02-linkerd-authz-crds.svg"
    caption="Linkerd 的授权模型：Server 描述受保护的流量目标，MeshTLSAuthentication 描述客户端身份，AuthorizationPolicy 通过 targetRef 与 requiredAuthenticationRefs 将两者连接。" >}}

一组 CRD 让你指定要针对的流量目标（要么是一个 ***Server***，要么是它流量中的一个子集 ***HTTPRoute***）。另一组 CRD 表示认证规则（要么是基于 mesh 身份的 ***MeshTLSAuthentication***，要么是要求客户端必须属于某些 IP 子网的 ***NetworkAuthentication***），这些规则必须作为策略的一部分被满足。最后还有一个表示 ***AuthorizationPolicy*** 本身的 CRD，它把第一组 CRD 中的某个自定义资源（要保护的流量目标）映射到第二组 CRD 中的某一个（在允许访问该目标之前所需的认证）。

下面是把上面那个单一 L4 示例资源改写成 Linkerd L7 等价物的自定义资源示例——一个 ***Server***、一个 ***MeshTLSAuthentication***，以及引用它们的 ***AuthorizationPolicy***：

流量目标：

```
apiVersion: policy.linkerd.io/v1beta1
kind: Server
metadata:
  name: service-b
  namespace: default
spec:
  podSelector:
    matchLabels:
      app: service-a
  port: 8080
  proxyProtocol: "HTTP/2"
```

认证（authN）规则：

```
apiVersion: policy.linkerd.io/v1alpha1
kind: MeshTLSAuthentication
metadata:
  name: service-a
  namespace: default
spec:
  identityRefs:
    - kind: ServiceAccount
      name: service-a
```

授权（authZ）策略：

```
apiVersion: policy.linkerd.io/v1alpha1
kind: AuthorizationPolicy
metadata:
  name: service-a-to-b
  namespace: default
spec:
  targetRef:
    group: policy.linkerd.io
    kind: Server
    name: service-b
  requiredAuthenticationRefs:
    - name: service-a
      kind: MeshTLSAuthentication
      group: policy.linkerd.io
```

更多选项可以看 [Linkerd 的 Authorization Policy](https://linkerd.io/2.15/reference/authorization-policy/) 文档页，但这些已经足以让你感受到：与前面那个 L4 `NetworkPolicy` 示例相比，Linkerd 的 L7 策略等价物在细粒度、灵活性和可复用性上是什么水平。

### L7 网络策略的优缺点

优点：

- 支持细粒度策略，例如「只允许 mTLS 加密连接」和「只允许 Foo 调用 `/bar`」。
- 不受 split brain 场景影响。
- 与双向 TLS 结合，同时提供认证与加密。
- 可以记录安全事件，例如（试图）违反策略的行为。

缺点：

- 需要运行 service mesh，因为它并非 Kubernetes 原生内置。
- 策略不会作用于发往未接入 mesh 的工作负载的流量（即使源工作负载已接入 mesh）。
- 策略不会作用于 UDP 或其他非 TCP 流量。

## 组合 L7 与 L4 策略

有些用例用 L4 策略解决最合适，另一些则最适合 L7 策略。幸运的是，你不必二选一！完全可以在集群中同时实施这两类策略。上面的优缺点能帮你判断何时用哪一类。

如上所述——当你需要对发往任何未接入 mesh 的资源的通信实施策略时，就该选 L4 策略。同样，如果你需要实施与单个工作负载是否接入 mesh 无关的集群级策略，也用 L4。

你还可能遇到已安装版本的 service mesh 不支持的需求。Linkerd 在 2.16 版本引入了 IPv6 支持，更早的版本不支持 IPv6 相关的策略。有些需求可能在你所用 mesh 的任何版本中都还不支持。例如，Linkerd 的策略至今完全不支持 UDP 或非 TCP 流量，因为这类流量的明确用例[尚未确立](https://github.com/linkerd/linkerd2/issues/4723#issuecomment-1984092126)。如果你想参与定义这个用例，请告诉我们。你也可以关注那个 issue 看更新。在此之前，L4 策略在这里是个不错的选择。

另一方面，L7 策略支持更复杂的场景，需要更细粒度控制时它更合适，能打开的用例也更多。你可以为特定客户端、为访问单个工作负载端点创建放行或拒绝规则，检查是否存在加密的 mTLS 连接，做特定的网络认证，判断客户端是否接入 mesh 或是否在同一集群内接入 mesh，以及许多其他选项。

最后，还有一个用例是把功能上有重叠的 L7 与 L4 策略组合起来，构建更健壮的安全框架。这种「腰带加背带」的做法能同时利用两层的优势来强化安全。用上面的例子来说，你可以同时定义 Linkerd 的 ***Server*** 授权策略和 Kubernetes 的 ***NetworkPolicy***，把与同一个服务（***service-b***）的所有网络通信都限制为只允许你指定的客户端服务（***service-a***）。像这样跨多层组合网络策略，是[纵深防御](https://csrc.nist.gov/glossary/term/defense_in_depth)（defense in depth）安全策略的一个例子——该策略建议在某一道控制失效时仍有冗余。

下图对比了这两类策略在授权依据、粒度与可观测性上的差异：

{{< figure src="/images/posts/cncf/911-__trashed-5/01-l4-vs-l7.svg"
    caption="L4 策略依赖 Pod 标签与端口，L7 策略依赖 mTLS 服务身份；前者开箱可用但无法记录安全事件，后者粒度更细但需要运行 service mesh。" >}}

## 结论

网络策略是保障 Kubernetes 集群安全的基础环节。L4 策略基于 IP 地址与端口提供基础流量控制，而 L7 策略基于强密码学身份，对应用层流量提供细粒度控制。通过组合这两类策略，并借助 Linkerd 这样的 service mesh，你可以实现一套健壮的零信任安全模型，应对现代安全挑战。

想试试 Linkerd？你可以在几分钟内下载并运行生产可用的 [Buoyant Enterprise for Linkerd](https://docs.buoyant.io/buoyant-enterprise-linkerd/latest/overview/)。今天就开始吧！

---

## 总结

- **L4 是地基但不是全部**：原生 `NetworkPolicy` 在 CNI 层就把规则落到内核，零额外组件、零额外延迟，但它只能表达「谁能从哪到哪的哪个端口」，且不产生审计日志。
- **L7 换来的是「身份」而非「地址」**：Linkerd 在服务端用 mTLS 身份做授权，因此 Pod 重建、IP 漂移都不影响策略正确性，split brain 这类问题自然消失。
- **CRD 拆分是为了复用**：`Server` / `MeshTLSAuthentication` / `AuthorizationPolicy` 三件套看似啰嗦，但一个认证规则可以被多条授权策略引用，策略多起来时可维护性反而更好。
- **必须知道 L7 的边界**：未接入 mesh 的工作负载不受策略约束，UDP 与非 TCP 流量也不在其管辖范围——这两条是最容易导致「以为已经封住、其实没有」的场景。
- **两者叠加是纵深防御**：原文建议对同一对服务同时写 `AuthorizationPolicy` 与 `NetworkPolicy`，任一层失效时另一层仍能兜住。
- 一句话：先用 L4 把所有东西默认拒掉，再用 L7 在关键链路上做最小权限授权。
