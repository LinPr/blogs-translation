# 认识层级命名空间（Hierarchical Namespaces）

> 原文标题：Introducing Hierarchical Namespaces
> 原文链接：https://kubernetes.io/blog/2020/08/14/introducing-hierarchical-namespaces/
> 发布日期：2020-08-14
> 原文作者：Adrian Ludwin（Google）

---

## 核心要点

- 单集群安全托管大量用户的难点在于没有一种租户模型能通用；Kubernetes 提供 RBAC、NetworkPolicy、ResourceQuota 等积木，其中最关键的 namespace 有两个特性：可**表达所有权**（几乎所有对象必须属于某个 namespace），以及**创建与使用都受授权**（只有高权限用户能建）。
- namespace 的短板是「跨 namespace 无共同所有者」：一个团队拥有多个 namespace 时，Kubernetes 里没有它们属于同一团队的任何记录，策略也无法统一施加。
- Hierarchical Namespaces（HNC）用一个「指向可选父命名空间」的 CR 描述跨命名空间的所有权，带来**策略继承**与**委派创建**（subnamespaces）两种能力，团队不必为每个新 namespace 向管理员提工单。
- HNC 由两部分组成：跑在集群里的 **manager**（管理子命名空间、传播策略、校验层级合法性、管理扩展点）和 `kubectl-hns` 插件。
- HNC 会给命名空间打上 `hnc.x-k8s.io/inheritedFrom` 与 `<root>.tree.hnc.x-k8s.io/depth` 标签，后者只能由 HNC 写入，可用于 NetworkPolicy 的 `namespaceSelector`。
- 文章发布时 HNC 版本为 **v0.5.1**，仍建议谨慎用于生产，目标是走向 1.0。

## 导读

在单个 Kubernetes 集群上安全地托管大量用户一直是难题：不同组织的用法不同，没有一种租户模型能通吃。namespace 是最重要的积木，但它只能表达「一个命名空间内的所有权」，没法表达「这几个命名空间属于同一个团队」。这篇文章介绍的 Hierarchical Namespaces 就是补这个缺口：给 namespace 加一个可选的父指针，于是策略能沿层级向下复制，创建权限能委派下去，团队不必为一个新 namespace 反复给集群管理员提工单。文中给出了 `kubectl hns` 的实际操作、策略继承的标签证据，以及如何用 HNC 打的 tree 标签写出跨子树的 NetworkPolicy。

---

在单个 Kubernetes 集群上安全地托管大量用户，一直是件麻烦事。一个关键原因是，不同组织使用 Kubernetes 的方式不同，因此没有哪一种租户模型可能适合所有人。Kubernetes 的做法是给你一组积木，让你自己搭出租户方案，比如基于角色的访问控制（RBAC）和 NetworkPolicy；这些积木越好用，安全地构建多租户集群就越容易。

## 用 namespace 做多租户

这些积木里最重要的无疑是 namespace，它构成了几乎所有 Kubernetes 控制平面安全与共享策略的骨架。例如 RBAC、NetworkPolicy 和 ResourceQuota 默认都尊重 namespace 的边界，而 Secret、ServiceAccount、Ingress 这类对象可以在某一个 namespace *之内*自由使用，但与*其他* namespace 完全隔离。

namespace 有两个关键特性，使它非常适合用来做策略执行。第一，它可以用来**表达所有权**。大多数 Kubernetes 对象*必须*属于某个 namespace，所以如果你用 namespace 表达所有权，就总能指望存在一个所有者。

第二，namespace 的**创建与使用都受授权**。只有高权限用户才能创建 namespace，其他用户需要显式授权才能使用这些 namespace——也就是在这些 namespace 里创建、查看或修改对象。这样就能在非特权用户创建 Pod、Service 这类「普通」对象之前，先带着合适的策略把它们仔细建好。

## namespace 的局限

然而在实践中，namespace 的灵活性不足以覆盖一些常见场景。举个例子：某个团队拥有多个微服务，各自有不同的 Secret 和配额。理想情况下他们应该把这些服务放进不同的 namespace 以便相互隔离，但这带来两个问题。

首先，这些 namespace 之间没有共同的所有权概念，尽管它们都属于同一个团队。这意味着如果这个团队控制了多个 namespace，Kubernetes 不仅没有任何关于它们共同所有者的记录，而且按 namespace 作用域生效的策略也无法在这些 namespace 上统一施加。

其次，团队通常在能自主运作时效率最高，但由于 namespace 创建是高权限操作，开发团队里不太可能有任何成员被允许创建 namespace。这意味着每当团队想要一个新 namespace，都得给集群管理员提一个工单。这对小组织大概还可以接受，但随着组织成长，它会产生不必要的重复劳动。

## 认识层级命名空间

[层级命名空间](https://github.com/kubernetes-sigs/hierarchical-namespaces/blob/master/docs/user-guide/concepts.md#basic-concepts)是 [Kubernetes 多租户工作组（wg-multitenancy）](https://github.com/kubernetes-sigs/multi-tenancy)为解决这些问题而提出的新概念。最简单的形式是：一个层级命名空间就是一个普通的 Kubernetes namespace，里面包含一个小小的自定义资源，用来标识一个唯一的、可选的父命名空间。这就建立了*跨*命名空间的所有权概念，而不仅是命名空间*之内*的所有权。

这个所有权概念带来了两类额外行为：

- **策略继承（Policy inheritance）**：如果一个命名空间是另一个的子级，那么 RBAC RoleBinding 之类的策略对象会[从父级复制到子级](https://github.com/kubernetes-sigs/hierarchical-namespaces/blob/master/docs/user-guide/concepts.md#policy-inheritance-and-object-propagation)。
- **委派创建（Delegated creation）**：创建 namespace 通常需要集群级权限，但层级命名空间提供了另一种方式——[*subnamespace*（子命名空间）](https://github.com/kubernetes-sigs/hierarchical-namespaces/blob/master/docs/user-guide/concepts.md#subnamespaces-and-full-namespaces)，它只需要父命名空间里的有限权限就能操作。

这就解决了我们那个开发团队的两个问题。集群管理员可以为团队创建一个「根」命名空间，并把所有必要的策略挂上去，然后把这个团队成员的「创建子命名空间」权限委派下去。团队成员随后就能为自己的用途创建子命名空间，同时不会违反集群管理员施加的策略。

{{< figure src="/images/posts/kubernetes/344-introducing-hierarchical-namespaces/01-hierarchy.svg"
    caption="层级命名空间：所有权沿父指针向下延伸。管理员只建一个根命名空间并挂上策略，团队成员在它下面自建子命名空间，策略自动向下复制。" >}}

## 上手层级命名空间

层级命名空间由一个名为 [**Hierarchical Namespace Controller**](https://github.com/kubernetes-sigs/hierarchical-namespaces#the-hierarchical-namespace-controller-hnc)（**HNC**）的 Kubernetes 扩展提供。HNC 由两部分组成：

- **manager** 运行在你的集群上，管理子命名空间、传播策略对象、确保你的层级是合法的，并管理扩展点。
- **kubectl 插件**，名为 `kubectl-hns`，让用户可以方便地与 manager 交互。

两者都可以从[我们仓库的 releases 页面](https://github.com/kubernetes-sigs/hierarchical-namespaces/releases)方便地安装。

来看看 HNC 的实际效果。假设我没有创建命名空间的权限，但我可以查看命名空间 `team-a`，并在其中创建子命名空间[1]。用这个插件，我现在可以执行：

```
$ kubectl hns create svc1-team-a -n team-a
```

这会创建一个名为 `svc1-team-a` 的子命名空间。注意，由于子命名空间就是普通的 Kubernetes namespace，所有子命名空间的名称仍然必须唯一。

要查看这些命名空间的结构，可以请求树状视图：

```
$ kubectl hns tree team-a
# Output:
team-a
└── svc1-team-a
```

如果父命名空间里原本有任何策略，现在它们也会出现在子命名空间里[2]。例如，假设 `team-a` 里有一个名为 `sres` 的 RBAC RoleBinding，这个 rolebinding 也会出现在子命名空间中：

```
$ kubectl describe rolebinding sres -n svc1-team-a
# Output:
Name:         sres
Labels:       hnc.x-k8s.io/inheritedFrom=team-a  # inserted by HNC
Annotations:  <none>
Role:
  Kind:  ClusterRole
  Name:  admin
Subjects: ...
```

最后，HNC 会为这些命名空间加上带有层级信息的实用标签，你可以用这些标签施加其他策略。例如，你可以创建下面这个 NetworkPolicy：

```
kind: NetworkPolicy
apiVersion: networking.k8s.io/v1
metadata:
  name: allow-team-a
  namespace: team-a
spec:
  ingress:
  - from:
    - namespaceSelector:
        matchExpressions:
          - key: 'team-a.tree.hnc.x-k8s.io/depth' # Label created by HNC
            operator: Exists
```

这条策略既会被传播到 `team-a` 的所有后代，*同时*也会允许所有这些命名空间之间的入向流量。「tree」标签只能由 HNC 写入，并且保证反映最新的层级关系。

你可以从[用户指南](https://github.com/kubernetes-sigs/hierarchical-namespaces/tree/master/docs/user-guide)了解 HNC 的全部功能。

{{< figure src="/images/posts/kubernetes/344-introducing-hierarchical-namespaces/02-anchor-flow.svg"
    caption="创建子命名空间的实际链路：用户只在父命名空间里写一个 subnamespace anchor 对象，HNC manager watch 到它之后才真正创建 Namespace 并复制策略，因此用户不需要集群级创建权限。" >}}

> 💡 **译注**：为什么 HNC 要用「anchor 对象 + 控制器」而不是让用户直接创建 namespace？因为 Kubernetes 的授权模型是「谁有权限创建什么对象」，如果让开发者直接 `kubectl create namespace`，就必须给他们集群级的 Namespace 写权限——那是多租户环境里最不该给出去的权限之一。改成在父命名空间里写一个 anchor，权限边界就落在父命名空间内部：用户能改的只有自己那一小块，而「这个 namespace 属于谁」这件事由控制器统一登记。同样的思路在 Kubernetes 里反复出现（Lease、Subresource、各种 controller 托管的对象），本质是**把特权动作包装成低权限的声明**。

## 下一步与参与方式

如果你认为层级命名空间适合你的组织，[HNC v0.5.1 已在 GitHub 上可用](https://github.com/kubernetes-sigs/multi-tenancy/releases/tag/hnc-v0.5.1)。我们很想听听你的看法、你用它解决什么问题，以及你最希望看到哪些新特性。和所有早期软件一样，在生产环境中使用 HNC 应当谨慎，但我们收到的反馈越多，就能越早推进到 HNC 1.0。

我们也欢迎更多贡献者加入，无论是修 bug、报 bug，还是帮忙做原型验证新特性，比如 exception、改进的监控、层级资源配额或细粒度配置。

请通过我们的[仓库](https://github.com/kubernetes-sigs/hierarchical-namespaces)、[邮件列表](https://groups.google.com/g/kubernetes-wg-multitenancy)或 [Slack](https://kubernetes.slack.com/messages/wg-multitenancy)与我们联系——期待听到你的声音！

---

*[Adrian Ludwin](https://twitter.com/aludwin) 是一名软件工程师，也是 Hierarchical Namespace Controller 的技术负责人。*

*注 1：严格来说，你是在父命名空间里创建了一个名为「subnamespace anchor」的小对象，然后 HNC 替你创建子命名空间。*

*注 2：默认只传播 RBAC Role 和 RoleBinding，但你可以配置 HNC 传播任意 namespaced Kubernetes 对象。*

## 总结

- **namespace 是好积木，但不表达「团队」**：它能表达「这个对象归谁」，表达不了「这几个命名空间归同一个团队」，于是跨命名空间的统一策略无从施加。
- **HNC 的解法是加一条父指针**：一个普通的 namespace 加上一个指向可选父级的 CR，就把所有权从「之内」扩展到「跨」。
- **两个直接收益**：策略继承（RoleBinding 从父级复制，带 `hnc.x-k8s.io/inheritedFrom` 标签）与委派创建（subnamespace 只需父命名空间内的权限）。
- **标签是给其他策略用的钩子**：`<root>.tree.hnc.x-k8s.io/depth` 只能由 HNC 写入，因此可以安全地在 NetworkPolicy 的 `namespaceSelector` 里使用。
- **适用边界**：v0.5.1 属于早期软件，生产使用需谨慎；它解决的是「组织内层级化授权」，不是网络或存储的强隔离——真正的隔离仍要依赖 NetworkPolicy、ResourceQuota 与节点级划分。
