# 拆解 Kubernetes 中的 RBAC

> 原文标题：Demystifying RBAC in Kubernetes
> 原文链接：https://www.cncf.io/blog/2018/08/01/demystifying-rbac-in-kubernetes/
> 发布日期：2018-08-01
> 原文作者：Javier Salmeron（Bitnami 工程师）

---

## 核心要点

- RBAC 的三个要素是 Subjects（用户/进程）、Resources（API 对象）、Verbs（操作），Policy 就是三者之间的连线；Role 连「资源 + 动词」，RoleBinding 再连「角色 + 主体」。
- Role 绑定单个命名空间（不能用一个 Role 通配多个命名空间，只能在每个命名空间各部署一份）；集群范围对应 ClusterRole / ClusterRoleBinding。
- 最关键也最容易踩的差异：User 在 Kubernetes 中**没有对应的 API 对象**，`kubectl create user` 这个命令不存在；身份必须在集群外部管理（TLS 证书、token、OAuth2），再通过 `kubectl config` 生成 context 才能用。
- ServiceAccount 则是有 API 对象的、带命名空间的身份，专供 Pod 内进程使用；只能属于 `system:serviceaccounts` 这一个 group。
- 为每个 deployment 配一个独立 ServiceAccount，并只授予最小权限——用一个「特权 ServiceAccount」图省事的做法会在出问题时放大成安全事故（作者举了 Tiller 的例子）。
- 只有 RBAC 管不住「能创建 Pod 的主体能创建多少 Pod」这类问题，需要 ResourceQuota 与 LimitRange 补位。

## 导读

这篇回答的是「RBAC 到底由哪几个对象组成、为什么 1.6 升级到 beta 之后一堆人装不上 Helm」。作者从 2018 年那波「`helm init` 突然不工作」的集体困惑切入，把 RBAC 拆成 Subjects / Resources / Verbs 三要素，再解释 Role 与 RoleBinding 分别把其中两条边连起来。文章最有价值的部分是 User 与 ServiceAccount 的不对称：前者没有 API 对象、只能在集群外建身份，后者有对象、有命名空间、专给 Pod 里的进程用。最后用一个 RabbitMQ 的 peer discovery 插件做完整用例，展示一个真实应用到底需要哪个 Role、哪个动词。读完你能自己写出一个最小权限的 ServiceAccount + Role + RoleBinding，并知道什么时候该去动 ResourceQuota。

---

不少有经验的 Kubernetes 用户可能还记得 1.6 版本：那次发布把基于角色的访问控制（Role-Based Access Control，RBAC）授权器提升到了 beta。这为当时已经存在、但难管又难懂的属性基访问控制（Attribute-Based Access Control，ABAC）授权器提供了一个替代方案。虽然所有人都兴奋地欢迎这个特性，它也造就了无数受挫的用户。当时 StackOverflow 和 GitHub 上满是与 RBAC 限制相关的问题，因为当时的文档或示例大多没有考虑 RBAC（现在则会考虑）。一个典型例子就是 Helm：那时简单地执行「helm init + helm install」已经不管用了。突然间，我们要在部署一个 WordPress 或 Redis chart 之前，先加上 ServiceAccount、RoleBinding 这类「奇怪」的东西。

抛开这些「不愉快的初次接触」不谈，没有人能否认 RBAC 对「把 Kubernetes 看作一个生产就绪平台」意味着多大的一步。因为我们大多数人都是在完全的管理员权限下玩 Kubernetes 的，所以都明白真实环境里需要做到：

- 有多个属性不同的用户，并建立一套恰当的认证机制。
- 完全掌控每个用户或用户组可以执行哪些操作。
- 完全掌控 Pod 内每个进程可以执行哪些操作。
- 限制对某些命名空间资源的可见性。

从这个意义上说，RBAC 是提供上述这些关键能力的核心要素。本文会快速过一遍基础（更多细节见文末视频），然后深入几个最容易混淆的话题。

## 理解 Kubernetes 中 RBAC 的关键

要完整把握 RBAC 的思想，必须理解它涉及三个要素：

- Subjects（主体）：想访问 Kubernetes API 的用户与进程的集合。
- Resources（资源）：集群中可用的 Kubernetes API 对象集合，例如 Pod、Deployment、Service、Node、PersistentVolume 等。
- Verbs（动词）：可以对上述资源执行的操作集合。动词有很多种（例如 get、watch、create、delete 等），但归根到底都是增删改查（Create、Read、Update、Delete，CRUD）操作。

把这三个要素放在心里，RBAC 的核心思想就是：

我们要把主体、API 资源与操作连接起来。换句话说，给定一个**用户**，我们要规定他能对一组**资源**执行哪些**操作**。

## 理解 RBAC 的 API 对象

所以，既然想的是「连接这三类实体」，就能理解 Kubernetes 中这些不同的 RBAC API 对象了。

- Role：连接 API 资源与动词。同一个 Role 可以被不同主体复用。它绑定在一个命名空间上（不能用通配符表示多个命名空间，但可以在不同命名空间里各部署一份相同的 Role 对象）。如果希望角色在整个集群范围生效，对应的对象叫 ClusterRole。
- RoleBinding：连接剩下那条边——主体。给定一个已经把 API 对象与动词绑好的角色，我们用它来确定哪些主体可以使用这个角色。集群级别、不带命名空间的对应对象是 ClusterRoleBinding。

| 提示：想看更详细的讲解，请观看[视频](https://youtu.be/CnHTCTP8d48)。

在下面的例子里，我们授予用户 *jsalmeron* 在 test 命名空间内读取、列举和创建 Pod 的能力。这意味着 *jsalmeron* 可以执行这些命令：

但不能执行这些：

示例 *yaml* 文件：

另一个有意思的问题是：既然用户能创建 Pod，那能不能限制他创建多少个？这件事要靠与 RBAC 规范没有直接关系的另外一些对象来配置资源数量：[ResourceQuota](https://kubernetes.io/docs/concepts/policy/resource-quotas/#object-count-quota) 和 [LimitRange](https://kubernetes.io/docs/concepts/policy/resource-quotas/#requests-vs-limits)。要配置集群这个至关重要的方面，很值得一看。

## 主体：User 与……ServiceAccount？

很多 Kubernetes 用户纠结的话题是主体（subjects）这个概念，更具体地说，是普通用户与 ServiceAccount 的区别。理论上看起来很简单：

- User：全局的，面向人，或面向生活在集群外部的进程。
- ServiceAccount：带命名空间的，面向跑在 Pod 内部、属于集群内部的进程。

两者的共同点在于：它们都想通过 API 完成认证，从而对一组资源执行一组操作（回忆上一节），而且两者的领域看起来划分得很清楚。它们也都可以属于所谓的 group，因此一个 RoleBinding 可以绑定多个主体（但 ServiceAccount 只能属于「system:serviceaccounts」这一个 group）。然而，那个关键差异正是若干头疼问题的根源：用户没有关联的 Kubernetes API 对象。这意味着，虽然这个操作存在：

但这个操作不存在：

这带来一个至关重要的后果：如果集群不存储任何关于用户的信息，那么管理员就必须在集群外部管理身份。做法有多种：TLS 证书、token、OAuth2 等。

此外，我们还需要创建 *kubectl* 的 context，才能用这些新凭据访问集群。为了创建凭据文件，我们可以使用 *kubectl config* 命令（这些命令不需要访问 Kubernetes API，所以任何用户都能执行）。想看用 TLS 证书创建用户的完整示例，请观看上文的视频。

> 💡 **译注**：这里的「没有 API 对象」是整套设计里最容易被忽略的一根支柱。Kubernetes 明确把「集群内的身份」和「集群外的身份」切开：ServiceAccount 是 etcd 里真实存在的对象，所以它可以用 RBAC 授权、可以在 Pod 里挂 token；而 User 只是一个**字符串**，它从哪来完全取决于你配置的认证插件（x509 客户端证书里的 CN/O、OpenID Connect 的 claim、webhook 的返回值、甚至静态 token 文件）。这也解释了两件常让人困惑的事：其一，`kubectl create user` 不存在，而且永远不会存在；其二，`kubectl delete` 一个用户没有意义，要让某个用户失效必须去轮换证书、改 OIDC 组映射或改 token 文件——**撤销身份是认证层的事，不是 RBAC 的事**。反过来，删除 ServiceAccount 对象会立刻让所有拿旧 token 的 Pod 失去权限，这也是为什么 ServiceAccount 更适合做机器身份。

## RBAC 在 Deployment 中的用例

我们已经看过一个例子，规定给定用户在集群内能做什么。但是，那些需要访问 Kubernetes API 的 deployment 呢？我们来看一个用例，以便更好地理解。

拿一个常见的基础设施应用来说：RabbitMQ。我们会用 [Bitnami RabbitMQ Helm chart](https://github.com/kubernetes/charts/tree/master/stable/rabbitmq)（位于官方 helm/charts 仓库），它使用 [bitnami/rabbitmq](https://bitnami.com/stack/rabbitmq/containers) 容器。这个容器内置了一个 [Kubernetes 插件](https://github.com/rabbitmq/rabbitmq-peer-discovery-k8s)，负责发现 RabbitMQ 集群的其他成员。因此，容器内的进程需要访问 Kubernetes API，我们也就需要为它配置一个具备恰当 RBAC 权限的 ServiceAccount。

涉及 ServiceAccount 时，请遵循这条重要的最佳实践：

为**每个 deployment 配一个 ServiceAccount**，并且只授予它能正常工作所需的**最小权限集合**。

对于需要访问 Kubernetes API 的应用，你可能会想搞一个几乎能在集群里做任何事的「特权 ServiceAccount」。这看起来更省事，但往后可能成为安全隐患，因为可能发生意料之外的操作。想看 Tiller 的例子，以及 ServiceAccount 权限过大带来的后果，请观看上文视频。

此外，不同 deployment 对 API 访问的需求不同，所以为每个 deployment 使用不同的 ServiceAccount 是合理的。

基于这个思路，我们来看看 RabbitMQ deployment 应有的 RBAC 配置。

从插件文档页和它的[源码](https://github.com/rabbitmq/rabbitmq-peer-discovery-k8s/blob/2abd4ac578c98d6085c46cd3f3c4297e417cb641/src/rabbit_peer_discovery_k8s.erl#L152)可以看到，它向 Kubernetes API 查询 Endpoints 列表。这是用来发现 RabbitMQ 集群其余同伴的。因此，Bitnami RabbitMQ chart 会创建：

一个给 RabbitMQ Pod 用的 [ServiceAccount](https://github.com/kubernetes/charts/blob/master/stable/rabbitmq/templates/serviceaccount.yaml)。

一个 [Role](https://github.com/kubernetes/charts/blob/master/stable/rabbitmq/templates/role.yaml)（我们假设整个 RabbitMQ 集群都部署在单个命名空间里），允许对 Endpoints 资源执行「get」动词。

一个 [RoleBinding](https://github.com/kubernetes/charts/blob/master/stable/rabbitmq/templates/rolebinding.yaml)，把 ServiceAccount 和这个 Role 连接起来。

下图示意这条授权链在 RabbitMQ 场景中是怎么落地的（原文此处为示意图，此处按正文描述重绘）：

{{< figure src="/images/posts/cncf/028-demystifying-rbac-in-kubernetes/01-flow.svg" caption="Role 只连「资源 + 动词」这一条边（此处是 Endpoints 的 get），RoleBinding 再把 ServiceAccount 接到 Role 上；Pod 内的进程用这个 ServiceAccount 的 token 访问 API 时，授权器只需沿着这条链走一遍，任何一环缺失都会得到 403。" >}}

上图展示了我们如何让跑在 RabbitMQ Pod 里的进程能够对 Endpoints 对象执行「get」操作。这是它能工作所需的最小操作集合。与此同时，我们也确保了部署的 chart 是安全的，不会在 Kubernetes 集群内执行意料之外的动作。

## 结语

要在生产环境使用 Kubernetes，RBAC 策略不是可选项。它们不能被看作只是管理员必须掌握的一组 Kubernetes API 对象。事实上，应用开发者同样需要它们，才能部署安全的应用，并充分挖掘 Kubernetes API 为云原生应用提供的潜力。想进一步了解 RBAC，请看以下链接：

- [Bitnami 文档：在你的 Kubernetes 集群中配置 RBAC](https://docs.bitnami.com/kubernetes/how-to/configure-rbac-in-your-kubernetes-cluster/)
- [Kubernetes 文档：使用 RBAC 授权](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)

## 总结

- 记住「两条边」：Role 连资源与动词，RoleBinding 连角色与主体。授权失败时先问是哪条边断了——`kubectl auth can-i --as=system:serviceaccount:ns:sa get endpoints -n ns` 是最快的验证手段。
- User 不是对象，所以「新建/删除用户」这件事在 RBAC 层根本不存在；真正的操作对象是证书、OIDC claim 与 token 文件。把身份生命周期设计在集群外，是这套模型的隐含前提。
- 最小权限的落地单位是「一个 deployment 一个 ServiceAccount」，而不是「一个团队一个」。共用 SA 会让审计日志里所有动作都指向同一个身份，出事后无法区分是哪个应用干的。
- 只有 get 权限也可能过头：RBAC 的动词没有字段级或标签级粒度，`get`/`list`/`watch` Endpoints 意味着能读到该命名空间里所有 Service 的后端地址。需要更强隔离时，靠的是按命名空间切分甚至按集群切分。
- RBAC 管不了配额。能创建 Pod 的人可以创建无限多个 Pod 把节点压垮，必须用 ResourceQuota 限制对象数量、用 LimitRange 约束单容器的 request/limit。
- ABAC 时代的遗留配置要注意清理：同时启用多种授权器时，任一授权器说「允许」就通过，留下一条宽松的 ABAC 规则会让 RBAC 的收紧全部失效。
