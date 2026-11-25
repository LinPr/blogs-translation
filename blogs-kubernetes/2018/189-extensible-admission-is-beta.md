# 可扩展的准入控制进入 Beta

> 原文标题：Extensible Admission is Beta
> 原文链接：https://kubernetes.io/blog/2018/01/extensible-admission-is-beta/
> 发布日期：2018-01-11

---

## 核心要点

- Kubernetes 1.9 把 admission webhook 提升到 beta，可以在不重新编译 `kube-apiserver` 的前提下往准入链里插入自定义的 mutation 与 validation 逻辑。
- 准入（admission）发生在**鉴权之后、持久化之前**，因此能同时看到请求的发起者信息与完整请求体。
- 准入链分两个阶段：mutation 可以改 body 也可以拒绝请求，validation 只能只读校验；同一个插件可以两阶段都出现，但所有 mutation 必须先于 validation。
- webhook 在 `admissionregistration.k8s.io/v1beta1` 中注册，需声明连接方式、CA 校验材料、URL path、作用的资源与 verb，以及 `failurePolicy`（`Ignore` 为 fail open，`Fail` 为 fail closed）。
- 推荐拓扑是把 webhook server 同时实现成 extension API server，通过 API 聚合挂到 `kubernetes.default.svc` 之下，自动复用集群内认证/授权与 RBAC，零额外配置。
- 基于 1.9 的 `generic-admission-apiserver` 等库，200 行以内就能写出一个带认证授权的 webhook server。

## 导读

这篇 2018 年初的文章回答一个具体问题：如何让集群管理员在**不改 Kubernetes 源码**的情况下，对「对象能不能被创建」这件事加上自己的判断。答案是把准入阶段的两个钩子（mutation 与 validation）暴露成 webhook。文章的讲解顺序很有代表性：先讲清 admission 在请求处理链路中的确切位置，再讲 webhook 能声明哪些东西（连哪儿、信谁、管哪些资源、出错怎么办），最后落到一个容易被忽略但决定成败的问题——**这个 webhook 自己怎么被认证和授权**。如果你只记得「webhook 能改 Pod」，那基本等于没用上它；真正难的是把它接得安全且可移植。

---

本文回顾 Kubernetes API server 中的一项能力：它让你能实现任意的控制决策，并且在 Kubernetes 1.9 中成熟了许多。

API server 处理流程中的准入阶段，是通过限制「哪些对象可以被创建」来保护集群的最有力工具之一，但它一直局限于编译进二进制的代码。在 1.9 中，我们把用于准入的 webhook 提升到 beta，让你可以从 API server 进程之外施加准入控制。

## 什么是准入（Admission）？

[准入](/docs/reference/access-authn-authz/admission-controllers/#what-are-they)是[处理 API server 请求](https://blog.openshift.com/kubernetes-deep-dive-api-server-part-1/)的一个阶段，发生在资源被持久化之前、鉴权之后。准入能拿到与鉴权相同的信息（用户、URL 等），以及一次 API 请求的完整 body（对大多数请求而言）。

{{< figure src="/images/posts/kubernetes/189-extensible-admission-is-beta/01-admission-chain.svg"
    caption="一次写请求穿过 admission 链：鉴权之后先跑完所有 mutation 插件，再跑 validation 插件，最后才写入 etcd。" >}}

准入阶段由一个个插件组成，每个插件职责都很窄，并且对自己检查的对象有语义层面的理解。例子包括：PodNodeSelector（影响调度决策）、PodSecurityPolicy（阻止容器提权）和 ResourceQuota（按命名空间限制资源分配）。

准入分为两个阶段：

1. Mutation，允许修改 body 内容本身，也允许拒绝一次 API 请求。
2. Validation，允许做内省式查询，也允许拒绝一次 API 请求。

一个准入插件可以同时处于两个阶段，但所有 mutation 都发生在 validation 之前。

### Mutation

准入的 mutation 阶段允许在资源被持久化之前修改其内容。因为同一个字段在准入链中可能被修改多次，所以 mutation 阶段里各个准入插件的**顺序**很重要。

一个 mutating 准入插件的例子是 `PodNodeSelector` 插件：它读取命名空间上的注解 `namespace.annotations["scheduler.alpha.kubernetes.io/node-selector"]` 得到一个标签选择器，并把它加到 `pod.spec.nodeselector` 字段上。这正向地限制了某个命名空间里的 Pod 能落在哪些节点上；相比之下，taint 提供的是负向限制（同样也借助一个准入插件）。

### Validation

准入的 validation 阶段允许对特定 API 资源施加不变量（invariant）检查。validation 阶段在所有 mutator 完成之后运行，以确保资源不会再发生变化。

一个 validating 准入插件的例子同样是 `PodNodeSelector` 插件：它确保所有 Pod 的 `spec.nodeSelector` 字段都受命名空间上节点选择器限制的约束。即使某个 mutating 准入插件在 mutating 链中于 PodNodeSelector 之后试图修改 `spec.nodeSelector`，validating 链中的 PodNodeSelector 也会因为校验失败而阻止这个 API 资源被创建。

> 💡 **译注**：为什么同一个插件要写两遍——一遍改、一遍查？因为 mutation 是「尽力而为」的：任何在它之后运行的 mutator 都可能推翻它的结果，插件之间没有相互隔离。validation 阶段则天然是终局检查，此时所有 mutator 都已跑完，再校验一次才能保证不变量真的成立。这就是「同一逻辑、两处实现」的由来，也是写 webhook 时最容易偷懒漏掉的地方。

## 什么是准入 webhook？

准入 webhook 让 Kubernetes 安装程序或集群管理员把 mutating 与 validating 准入插件加入 `kube-apiserver` 的准入链，也能加入任何基于 k8s.io/apiserver 1.9 的扩展 apiserver——比如 [metrics](https://github.com/kubernetes/metrics)、[service-catalog](https://github.com/kubernetes-incubator/service-catalog) 或 [kube-projects](https://github.com/openshift/kube-projects)——而无需重新编译它们。两类准入 webhook 都运行在各自链条的末尾，拥有的权力与限制和编译型准入插件相同。

### 它们擅长什么？

Webhook 准入插件允许在任意 API server 上对任意资源做 mutation 和 validation，因此可能的应用场景非常广。一些常见用例包括：

1. 修改 Pod 这类资源。Istio 谈过用它向 Pod 注入 sidecar 容器。你也可以写一个插件，强制把镜像 tag 解析成镜像 SHA。
2. 名称限制。在多租户系统中，预留命名空间已经成为一种用例。
3. 复杂的 CustomResource 校验。因为整个对象可见，聪明的准入插件可以对相互依赖的字段（A 需要 B）甚至外部资源做复杂校验（与 LimitRanges 比较）。
4. 安全响应。如果你已经强制把镜像 tag 转成镜像 SHA，就可以写一个准入插件阻止某些 SHA 运行。

### 注册

两类 webhook 准入插件都在 API 中注册，并且所有 API server（kube-apiserver 以及所有扩展 API server）共享同一份配置。注册过程中，一个 webhook 准入插件要描述：

1. 如何连接到该 webhook 准入服务器
2. 如何验证该 webhook 准入服务器（它真的是我期待的那个服务器吗？）
3. 把数据发到该服务器的哪个位置（哪个 URL path）
4. 它处理哪些资源和哪些 HTTP verb
5. 连接失败时 API server 应该怎么做（例如 webhook 准入服务器宕掉了）

```yaml
apiVersion: admissionregistration.k8s.io/v1beta1
kind: ValidatingWebhookConfiguration
metadata:
  name: namespacereservations.admission.online.openshift.io
webhooks:
- name: namespacereservations.admission.online.openshift.io
  clientConfig:
    service:
      namespace: default
      name: kubernetes
    path: /apis/admission.online.openshift.io/v1alpha1/namespacereservations
    caBundle: KUBE_CA_HERE
  rules:
  - operations:
    - CREATE
    apiGroups:
    - ""
    apiVersions:
    - "*"
    resources:
    - namespaces
  failurePolicy: Fail
```

- `name`：webhook 自身的名字。对于 mutating webhook，这些名字会被排序以提供执行顺序。
- `clientConfig`：提供如何连接、如何信任、如何向 webhook 准入服务器发送数据的信息。
- `rules`：描述 API server 何时应调用这个准入插件。本例中只对创建命名空间时调用。这里可以指定任意资源，所以指定 `serviceinstances.servicecatalog.k8s.io` 的创建也是合法的。
- `failurePolicy`：说明当 webhook 准入服务器不可用时该怎么做。可选 `Ignore`（fail open）或 `Fail`（fail closed）。Fail open 会让所有客户端的行为变得不可预测。

### 认证与信任

因为 webhook 准入插件权力很大（记住，它们能看到发给它们的任意请求的 API 资源内容，而且对 mutating 插件来说还可能修改这些内容），所以必须考虑：

- 各个 API server 如何验证自己到 webhook 准入服务器的连接
- webhook 准入服务器如何精确认证是哪个 API server 在联系它
- 那个特定的 API server 是否有权发起该请求

连接分为三大类：

1. 从 kube-apiserver 或 extension apiserver 到集群外托管的准入 webhook
2. 从 kube-apiserver 到自托管的准入 webhook
3. 从 extension apiserver 到自托管的准入 webhook

为支持这些类别，webhook 准入插件接受一个 kubeconfig 文件，其中描述如何连接到各个服务器。对于与集群外托管的准入 webhook 交互，除了手工配置该文件确实没有别的选择，因为认证/授权与访问路径都由你要接入的那个服务器掌控。

对于自托管这一类，一个设计巧妙的 webhook 准入服务器加上合适的拓扑，可以利用准入插件内置的安全默认值，得到一个安全、可移植、零配置的拓扑，且能从任何 API server 使用。

### 简单、安全、可移植的零配置拓扑

如果你把 webhook 准入服务器**同时**实现成 extension API server，就有可能把它作为一个普通 API server 聚合进来。这带来若干好处：

- 你的 webhook 会像默认 `kube-apiserver` 服务 `kubernetes.default.svc` 下的其他 API 一样可用（例如 <https://kubernetes.default.svc/apis/admission.example.com/v1/mymutatingadmissionreviews>）。好处之一是你可以用 `kubectl` 测试它。
- 你的 webhook 会自动（无需任何配置）使用 kube-apiserver 提供的集群内认证与授权。你可以用普通的 RBAC 规则限制对这个 webhook 的访问。
- 你的 extension API server 与 kube-apiserver 会自动（无需任何配置）使用它们的集群内凭据与 webhook 通信。
- Extension API server 不会把自己的 service account token 泄漏给你的 webhook，因为它们都经过 kube-apiserver，而后者是一个安全的前置代理。

{{< figure src="/images/posts/kubernetes/189-extensible-admission-is-beta/02-zero-config-topology.svg"
    caption="零配置拓扑：webhook server 同时是 extension API server，请求经 kube-apiserver 聚合层转发，身份与鉴权全部复用现成机制。" >}}

简而言之：一个安全的拓扑会利用 API server 聚合的所有安全机制，并且额外不需要任何配置。

其他拓扑也是可能的，但需要额外的手工配置，以及大量精力才能构建出安全的环境，尤其是当 service catalog 这类 extension API server 参与其中时。上面这个拓扑是零配置的，并且可移植到每个 Kubernetes 集群。

### 我怎么写一个 webhook 准入服务器？

写一个完整的、带认证与授权的服务器可能会让人望而生畏。为简化这件事，有一些基于 Kubernetes 1.9 的项目提供了在 200 行以内构建 webhook 准入服务器的库。看看 [generic-admission-apiserver](https://github.com/openshift/generic-admission-server) 和 [kubernetes-namespace-reservation](https://github.com/openshift/kubernetes-namespace-reservation) 这两个项目，前者是库，后者是如何构建你自己的、安全且可移植的 webhook 准入服务器的示例。

借助 1.9 引入的准入 webhook，我们让 Kubernetes 更加适配你的需求。我们希望这项工作（由 Red Hat 与 Google 共同推动）能让更多工作负载和生态组件得到支持（Istio 就是一例）。现在是试用它的好时机！

如果你有兴趣反馈或为这个领域做贡献，请加入 [SIG API machinery](https://github.com/kubernetes/community/tree/master/sig-api-machinery)。

---

## 总结

- **准入的位置决定了它的能力边界。** 它在鉴权之后、持久化之前，所以「谁能做」已经确定，问题只剩「这个已经获准的请求，其内容是否合规」。这也是为什么准入适合做策略，而不适合做认证。
- **mutation 与 validation 必须成对设计。** mutation 的结果可能被后续 mutator 推翻，validation 才是终局。文章里 PodNodeSelector 两阶段各出现一次，正是这个模式的范例。
- **`failurePolicy` 是安全与可用性的开关。** `Ignore`（fail open）意味着 webhook 挂掉时策略静默失效，对安全控制来说等于没有；`Fail`（fail closed）会挡住请求，但一旦 webhook 自身出问题就会影响整个集群的写入路径。选哪个取决于你更怕「策略失效」还是更怕「集群不可用」。
- **把 webhook 做成 extension API server 是当时的最优解。** 它把「如何认证调用方」「调用方是否有权」「凭据从哪来」这三个问题一次性交给了现成的 API 聚合与 RBAC，代价几乎为零。
- **手写 server 已经不必从零开始。** `generic-admission-apiserver` 这类库把认证、授权、TLS 都封好了，剩下的业务逻辑可以控制在 200 行以内。

一句话概括：1.9 的准入 webhook 把「策略判断」从 API server 二进制里搬到了你自己的工作负载里，而让它真正可用的关键，不是钩子本身，而是接入方式是否复用了集群既有的身份体系。
