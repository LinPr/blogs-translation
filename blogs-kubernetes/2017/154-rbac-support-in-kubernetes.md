# Kubernetes 中的 RBAC 支持

> 原文标题：RBAC Support in Kubernetes
> 原文链接：https://kubernetes.io/blog/2017/04/rbac-support-in-kubernetes/
> 发布日期：2017-04-06
> 原文作者：Jacob Simpson、Greg Castle、CJ Cullen（Google）

---

## 核心要点

- Kubernetes 1.6 的最大亮点之一，是 RBAC 授权器特性进入 **beta**：它是围绕 Kubernetes 资源的权限管理机制，策略更新不需要重启集群。
- 与 ABAC 的关键差异在运维路径：ABAC 改策略要 ssh 到 master、改文件、重启 API server；RBAC 用 kubectl 或 API 直接改，还能把「改授权的权限」本身委派出去。
- RBAC 由两个对象构成关系：Role（一组权限）与 RoleBinding（把 Role 绑定到用户/组，限定在某个 namespace）；换成 ClusterRole / ClusterRoleBinding 则作用于整个集群。
- 系统角色以 `system:` 前缀命名，1.6 已扩充到「仅靠 RBAC 就能跑起一个集群」所需的权限集。
- 从 ABAC 迁到 RBAC 时权限被有意收窄，最可能影响业务的是 ServiceAccount：Pod 里用挂载 token 调 API 的请求，ABAC 下能成功，纯 RBAC 下会报错。
- 过渡期可以同时启用 ABAC 和 RBAC 两个授权器，但此时「任一放行即通过」，等于按最宽松的那个执行，RBAC 的细粒度控制会失效。

## 导读

这篇文章要回答的是「为什么 1.6 之后应该用 RBAC 而不是 ABAC」，但它真正有价值的部分在于讲清迁移的代价。作者先交代授权器在 Kubernetes 里的位置——决定谁可以通过 API 做什么，影响 kubectl、系统组件，以及在集群里跑着调 API 的应用（如带 Kubernetes 插件的 Jenkins、集群内的 Helm）。然后对比 ABAC 与 RBAC 的运维路径差异：前者要 ssh 上 master 改文件并重启 API server，后者用 kubectl 就能改，还能把授权能力本身委派出去。接着解释 Role / RoleBinding / ClusterRole / ClusterRoleBinding 四个对象如何表达授权，并给出系统角色清单。最关键的一段是权限收窄的影响：ABAC 下 Pod 用挂载的 token 就能 list 任意 namespace 的 Pod，RBAC 下不行——文中用一段 curl 命令演示了这个差异。最后给出过渡方案与它的局限。

---

**编者按**：本文是介绍 Kubernetes 1.6 新特性的[系列深度文章](https://kubernetes.io/blog/2017/03/five-days-of-kubernetes-1-6)之一。

[Kubernetes 1.6](https://kubernetes.io/blog/2017/03/kubernetes-1-6-multi-user-multi-workloads-at-scale) 发布的亮点之一，是 RBAC 授权器特性进入 *beta*。RBAC（Role-based access control，基于角色的访问控制）是一种围绕 Kubernetes 资源管理权限的授权机制。RBAC 允许配置灵活的授权策略，并且策略更新不需要重启集群。

本文的重点是介绍一些有意思的新能力和最佳实践。

**RBAC vs ABAC**

目前 Kubernetes 可以使用多种[授权机制](https://kubernetes.io/docs/reference/access-authn-authz/authorization/)。授权器（authorizer）是决定谁被允许通过 Kubernetes API 对集群做哪些变更的机制。它影响的东西包括 kubectl、系统组件，以及某些运行在集群内、会操纵集群状态的应用——比如带 Kubernetes 插件的 Jenkins，或者在集群内运行、通过 Kubernetes API 安装应用的 [Helm](https://github.com/kubernetes/helm)。在现有的授权机制中，ABAC 和 RBAC 是 Kubernetes 集群本地的、允许配置权限策略的两种机制。

ABAC（Attribute Based Access Control，基于属性的访问控制）是个强大的概念。但就 Kubernetes 中的实现而言，ABAC 难以管理和理解：它要求你 ssh 到集群 master 虚拟机并拥有其根文件系统访问权限，才能修改授权策略；而且权限变更要生效，必须重启集群的 API server。

RBAC 的权限策略可以直接用 kubectl 或 Kubernetes API 配置。用户可以借助 RBAC 本身被授权去修改授权策略，这就使得委派资源管理成为可能，而不必把集群 master 的 ssh 访问权交出去。RBAC 的策略也很容易映射到 Kubernetes API 中使用的资源与操作上。

从 Kubernetes 社区投入开发精力的方向看，今后应该优先选择 RBAC 而不是 ABAC。

**基本概念**

理解 RBAC 需要先掌握几个基础概念。RBAC 的核心，是给用户授予对 [Kubernetes API 资源](https://kubernetes.io/docs/api-reference/v1.6/)的细粒度访问权。

RBAC 用两个对象来定义用户与资源之间的联系。

**Role**  
Role 是一组权限的集合。例如，一个 Role 可以定义为包含对 Pod 的 read 权限和 list 权限。ClusterRole 与 Role 类似，但可以在集群中的任何地方使用。

**RoleBinding**  
RoleBinding 把 Role 映射到某个用户或一组用户，把该 Role 的权限授予这些用户，作用范围是该 namespace 内的资源。ClusterRoleBinding 则允许在整个集群范围内向用户授予 ClusterRole 的授权。

此外还有 cluster roles 和 cluster role bindings 需要考虑。ClusterRole 和 ClusterRoleBinding 的功能与 Role 和 RoleBinding 类似，只是作用域更广。它们与 Role / RoleBinding 之间的确切差异及交互方式，见 [Kubernetes 文档](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#rolebinding-and-clusterrolebinding)。

下图把四个对象之间的关系摊开：Subject 通过 Binding 拿到 Role 里定义的权限，Binding 是「谁」与「能做什么」之间的那一环。

![RBAC 的四个对象：Role 描述权限，Binding 把权限授予 Subject；限定 namespace 时用 Role + RoleBinding，跨集群时用 ClusterRole + ClusterRoleBinding。](/images/posts/kubernetes/154-rbac-support-in-kubernetes/01-rbac-model.svg)

> 💡 **译注**：为什么 RBAC 要把「权限集合」和「授予动作」拆成两个对象？因为这两者的生命周期和变更频率不同。Role 描述的是「这个岗位能做什么」，通常由平台团队维护、相对稳定；RoleBinding 描述的是「谁在哪个岗位」，随人员和团队变动频繁。拆开之后，加一个人只需要新建一个 Binding 指向已有 Role，不必复制一份权限清单——这也是后面「委派授权」能成立的前提：你可以只授予别人创建 Binding 的权限，而不给他改 Role 的权限。

**Kubernetes 中的 RBAC**

RBAC 现在已经深度集成进 Kubernetes，系统组件也用它来获得自身运行所需的权限。[系统角色](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#default-roles-and-role-bindings)通常以 `system:` 为前缀，便于识别。

```
➜  kubectl get clusterroles --namespace=kube-system
NAME                                                  KIND
admin                                                 ClusterRole.v1beta1.rbac.authorization.k8s.io
cluster-admin                                         ClusterRole.v1beta1.rbac.authorization.k8s.io
edit                                                  ClusterRole.v1beta1.rbac.authorization.k8s.io
kubelet-api-admin                                     ClusterRole.v1beta1.rbac.authorization.k8s.io
system:auth-delegator                                 ClusterRole.v1beta1.rbac.authorization.k8s.io
system:basic-user                                     ClusterRole.v1beta1.rbac.authorization.k8s.io
system:controller:attachdetach-controller             ClusterRole.v1beta1.rbac.authorization.k8s.io
system:controller:certificate-controller              ClusterRole.v1beta1.rbac.authorization.k8s.io
...
```

RBAC 的系统角色已经扩充，覆盖了仅靠 RBAC 运行一个 Kubernetes 集群所需的所有权限。

在把权限从 ABAC 翻译到 RBAC 的过程中，有些在许多 ABAC 授权集群里默认开启的权限被认定为过宽，于是在 RBAC 中被[收窄了范围](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#upgrading-from-1-5)。最可能影响集群上工作负载的，是 ServiceAccount 可用的权限。在宽松的 ABAC 配置下，Pod 用挂载的 token 认证到 API server 后，请求会获得很宽的授权。举一个具体的例子：下面这一串命令里最后那条 curl，在开启 ABAC 时会返回 JSON 格式的结果，而在仅开启 RBAC 时会返回错误。

```
➜  kubectl run nginx --image=nginx:latest
➜  kubectl exec -it $(kubectl get pods -o jsonpath='{.items[0].metadata.name}') bash
➜  apt-get update && apt-get install -y curl
➜  curl -ik \
     -H "Authorization: Bearer $(cat /var/run/secrets/kubernetes.io/serviceaccount/token)" \
     https://kubernetes/api/v1/namespaces/default/pods
```

你在 Kubernetes 集群里运行的、会与 Kubernetes API 交互的任何应用，在从 ABAC 迁到 RBAC 时都可能受到权限变更的影响。

为了让从 ABAC 到 RBAC 的过渡更平滑，你可以创建同时启用 [ABAC 和 RBAC 授权器](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#parallel-authorizers)的 Kubernetes 1.6 集群。当 ABAC 和 RBAC 同时启用时，只要任一授权策略允许访问，该资源的授权就通过。不过在这种配置下，实际生效的是最宽松的那个授权器，也就无法用 RBAC 完全控制权限。

至此，RBAC 已经足够完整，ABAC 支持应该被视为已弃用。ABAC 在可预见的未来仍会保留在 Kubernetes 中，但开发精力集中在 RBAC 上。

Google Cloud Next 大会上有两场演讲涉及 Kubernetes 1.6 中与 RBAC 相关的变更，可直接跳到相关部分：[这里](https://www.youtube.com/watch?v=Cd4JU7qzYbE#t=8m01s)和[这里](https://www.youtube.com/watch?v=18P7cFc6nTU#t=41m06s)。关于在 Kubernetes 1.6 中使用 RBAC 的更多细节，请阅读完整的 [RBAC 文档](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)。

**参与进来**

如果你想贡献，或者只是想提供反馈、推动路线图，请[加入我们的社区](https://github.com/kubernetes/community#kubernetes-community)。特别是有兴趣参与安全和 RBAC 相关讨论的话，可通过以下渠道之一参与：

- 在 Kubernetes Slack 的 [sig-auth 频道](https://kubernetes.slack.com/messages/sig-auth/)与我们交流
- 参加每两周一次的 [SIG-Auth 会议](https://github.com/kubernetes/community/blob/master/sig-auth/README.md)，时间为太平洋时间每周三 11:00

感谢大家的支持与贡献。关于 Kubernetes 1.6 新特性的更多深度文章见[这里](https://kubernetes.io/blog/2017/03/five-days-of-kubernetes-1-6)。

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 加入面向布道者的社区门户 [K8sPort](http://k8sport.org/)
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- [下载](http://get.k8s.io/) Kubernetes

---

## 总结

- **RBAC 相对 ABAC 的实质优势在运维路径，不在表达力。** 两者都能表达「谁能做什么」，差别是改策略要不要 ssh 上 master、要不要重启 API server。RBAC 把策略变成集群内的 API 对象，于是「改授权」本身可以被授权出去、可以被审计、可以版本化。

- **Role 与 RoleBinding 的分离是整套设计的支点。** 权限集合（岗位描述）与授予关系（谁在岗）分开维护，加人只需新增 Binding；这也是权限委派能安全落地的基础。

- **Role/RoleBinding 与 ClusterRole/ClusterRoleBinding 的差别是作用域。** 前者限定在某个 namespace，后者覆盖整个集群。注意 ClusterRole 也可以被 RoleBinding 引用，从而把「集群级权限」授予到「单个 namespace 内」——这是常被忽略的组合。

- **迁移的真实风险在 ServiceAccount。** ABAC 下 Pod 用挂载 token 就能 list 任意 namespace 的 Pod，RBAC 下会 403。任何在集群内调 API 的应用（CI、控制器、带 Kubernetes 插件的 Jenkins、集群内 Helm）上线前都要逐一验证。

- **「同时启用两个授权器」只是过渡手段，不是长期方案。** 因为它是「任一放行即通过」，等于按最宽松的执行，RBAC 的收窄全部失效。真正想用 RBAC 控制权限，最终必须只留 RBAC。

一句话：RBAC 的价值在于把授权从「master 上的一个文件」变成「集群里的一组对象」，代价是你得同时接受它带来的权限收窄。
