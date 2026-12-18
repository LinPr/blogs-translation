# 使用 RBAC：Kubernetes v1.8 中正式可用

> 原文标题：Using RBAC, Generally Available in Kubernetes v1.8
> 原文链接：https://kubernetes.io/blog/2017/10/using-rbac-generally-available-18/
> 发布日期：2017-10-28
> 原文作者：Eric Chiang（CoreOS）

---

## 核心要点

- RBAC authorizer 在 Kubernetes 1.8 升为 GA，从 1.6 引入 beta 起，大量集群与部署方案已经默认启用它。
- 授权模型是「主体 + 绑定 + 角色」：用户/组/ServiceAccount 通过 ClusterRoleBinding 或 RoleBinding 绑定到 ClusterRole 或 Role，权限纯增量、默认全拒。
- 内置四个 ClusterRole：`view`（看非敏感资源）、`edit`（部署 Pod 等基本操作）、`admin`（管理单个 namespace）、`cluster-admin`（管理整个集群）。
- RoleBinding 只能把权限授予**本 namespace 内**，且能引用 ClusterRole——这样一套 ClusterRole 可以在全集群复用，新增资源时权限自动跟上。
- 自定义 Role 的规则是纯加法的「HTTP 动词 × 资源 × API 组」三元组：例如 `create` 对 `ingresses` 在 `extensions` 组上。
- 应用应自带上 Role，并用独立的 ServiceAccount（而非 `default`）运行 Pod，避免 RoleBinding 意外把权限授给别的应用。

## 导读

Kubernetes 1.8 把 RBAC 推到了 GA，这篇文章是「五天」系列里讲授权的那一篇。它没有停留在「RBAC 是什么」，而是直接给出了三类实操心智模型：给人授权（ClusterRoleBinding + `edit`）、给组授权（RoleBinding 限定 namespace）、给应用授权（Role + 独立 ServiceAccount）。其中 RoleBinding 可以引用 ClusterRole 这个细节最容易被忽略——它同时解决了「权限复用」与「作用域收敛」两个看似冲突的需求。文中还埋了一个很实用的映射关系：`verbs` 就是 HTTP 动词，`resources` 是 kind 的复数，`apiGroups` 是 `apiVersion` 去掉版本号。读完你能照着自己写出一个最小权限的 Role。

---

*编者按：本文是关于 Kubernetes 1.8 新特性的[深度系列文章](https://kubernetes.io/blog/2017/10/five-days-of-kubernetes-18)之一。*

对[基于角色的访问控制（RBAC）authorizer](https://kubernetes.io/docs/reference/access-authn-authz/rbac/) 来说，Kubernetes 1.8 是一个重要的里程碑——它在这个版本被提升为 GA。RBAC 是控制 Kubernetes API 访问的一套机制，自[1.6 的 beta](https://kubernetes.io/blog/2017/04/rbac-support-in-kubernetes) 以来，许多 Kubernetes 集群和部署方案已经默认启用它。

往后看，我们预期 RBAC 会成为保障 Kubernetes 集群安全的基础构件。本文探讨如何用 RBAC 管理用户与应用对 Kubernetes API 的访问。

下图是 RBAC 的授权模型：主体（用户 / 组 / ServiceAccount）经绑定拿到角色的规则，集群级与 namespace 级是两条作用域不同的路径：

![RBAC 的四个对象如何连接：ClusterRoleBinding 在全集群生效，RoleBinding 只在本 namespace 生效且可以引用 ClusterRole 实现权限复用。](/images/posts/kubernetes/177-using-rbac-generally-available-18/01-rbac-model.svg)

## 给用户授权

RBAC 用标准的 Kubernetes 资源来配置。用户可以通过绑定（ClusterRoleBinding 和 RoleBinding）被绑定到一组角色（ClusterRole 和 Role）。用户初始没有任何权限，必须由管理员显式授予访问权。

所有 Kubernetes 集群都会安装一组默认的 ClusterRole，代表用户可以被归入的常见权限档次。“edit”角色允许用户执行部署 Pod 之类的基本操作；“view”让用户观察非敏感资源；“admin”允许用户管理一个 namespace；“cluster-admin”则授予管理整个集群的访问权。

```console
$ kubectl get clusterroles
NAME            AGE
admin           40m
cluster-admin   40m
edit            40m
# ...
view            40m
```

ClusterRoleBinding 把一个用户、组或 service account 与某个 ClusterRole 绑定，使其获得该角色在**整个集群**范围内的能力。用 kubectl，我们可以把示例用户“jane”绑定到“edit”这个 ClusterRole，让她在所有 namespace 里执行基本操作：

```console
$ kubectl create clusterrolebinding jane --clusterrole=edit --user=jane

$ kubectl get namespaces --as=jane
NAME          STATUS    AGE
default       Active    43m
kube-public   Active    43m
kube-system   Active    43m

$ kubectl auth can-i create deployments --namespace=dev --as=jane
yes
```

RoleBinding 则把 ClusterRole 的能力限制在**某个 namespace 内**，让管理员可以维护一份集中管理的 ClusterRole 清单，在整个集群中复用。举例来说，当 Kubernetes 新增资源时，默认的 ClusterRole 会随之更新，从而自动为该 namespace 内 RoleBinding 的主体授予正确的权限。

接下来，我们让“infra”组可以修改“dev”namespace 里的资源：

```console
$ kubectl create rolebinding infra --clusterrole=edit --group=infra --namespace=dev
rolebinding "infra" created
```

因为我们用的是 RoleBinding，这些权限只在 RoleBinding 所在的 namespace 内生效。在我们的例子里，“infra”组的用户能看到“dev”namespace 里的资源，但看不到“prod”里的：

```console
$ kubectl get deployments --as=dave --as-group=infra --namespace dev
No resources found.

$ kubectl get deployments --as=dave --as-group=infra --namespace prod
Error from server (Forbidden): deployments.extensions is forbidden: User "dave" cannot list deployments.extensions in the namespace "prod".
```

> 💡 **译注**：这里「RoleBinding 引用 ClusterRole」的组合是本篇最值得记住的一点。它把职责拆成了两层：ClusterRole 描述「这一档权限包含哪些规则」，RoleBinding 描述「这一档权限在哪个 namespace、授给谁」。如果改成在每个 namespace 各写一份 Role，那么 Kubernetes 每新增一类资源（比如后来加入的 `apps/v1` Deployment），你就得去手工更新所有 namespace 的副本；引用同一份 ClusterRole 则天然继承更新。第一条命令打印出 `No resources found.` 而不是报错，也说明授权是生效的——能 list 但列表为空。

## 创建自定义角色

当默认的 ClusterRole 不够用时，可以创建新角色来定义自定义的权限集合。由于 ClusterRole 只是普通的 API 资源，它们可以用 YAML 或 JSON manifest 表达，并用 kubectl 应用。

每个 ClusterRole 持有一个权限列表，其中每一项称为一条“rule”。规则是纯加法的，允许在一组资源上执行特定的 HTTP 动词。例如，下面这个 ClusterRole 拥有对 “deployments”、“configmaps” 或 “secrets” 执行任意操作的权限，以及对任意 “pod” 的查看权限：

```yaml
kind: ClusterRole
apiVersion: rbac.authorization.k8s.io/v1
metadata:
  name: deployer
rules:
- apiGroups: ["apps"]
  resources: ["deployments"]
  verbs: ["get", "list", "watch", "create", "delete", "update", "patch"]
- apiGroups: [""] # "" indicates the core API group
  resources: ["configmaps", "secrets"]
  verbs: ["get", "list", "watch", "create", "delete", "update", "patch"]
- apiGroups: [""] # "" indicates the core API group
  resources: ["pods"]
  verbs: ["get", "list", "watch"]
```

`verbs` 对应请求的 HTTP 动词，而 `resources` 与 API 组指的则是被引用的资源。看下面这个 Ingress 资源：

```yaml
apiVersion: extensions/v1beta1
kind: Ingress
metadata:
  name: test-ingress
spec:
  backend:
    serviceName: testsvc
    servicePort: 80
```

要 POST 这个资源，用户需要如下权限：

```yaml
rules:
- apiGroups: ["extensions"] # "apiVersion" without version
  resources: ["ingresses"]  # Plural of "kind"
  verbs: ["create"]         # "POST" maps to "create"
```

> 💡 **译注**：这三行注释值得当成一张对照表背下来——`apiVersion: extensions/v1beta1` 里的 `extensions` 是 API 组（版本号去掉），`kind: Ingress` 的复数是 `ingresses`（小写），HTTP 方法 `POST` 映射到动词 `create`。核心组的 `apiVersion` 是裸的 `v1`，对应 `apiGroups: [""]`，写成 `["v1"]` 是无效的。这也是自建 Role 时最常见的三个错处。

## 给应用使用角色

部署需要访问 Kubernetes API 的容器时，随应用 manifest 一起提供 RBAC Role 是个好做法。除了确保应用在启用了 RBAC 的集群上能正常工作，这还能帮助用户审计你的应用会在集群上执行哪些操作，并思考这些操作的安全影响。

对应用来说，namespace 级的 Role 通常更合适：应用传统上运行在单个 namespace 内，而该 namespace 的资源本应与应用的生命周期绑定。不过 Role 无法授予对非 namespace 资源（例如 nodes）的访问权，也无法跨 namespace 授权，所以有些应用仍然需要 ClusterRole。

下面这个 Role 允许一个 Prometheus 实例监控并发现“dev”namespace 中的 services、endpoints 和 pods：

```yaml
kind: Role
metadata:
  name: prometheus-role
  namespace: dev
rules:
- apiGroups: [""] # "" refers to the core API group
  Resources: ["services", "endpoints", "pods"]
  verbs: ["get", "list", "watch"]
```

> 💡 **译注**：上面这段 Role 里 `Resources` 的首字母是大写的——原文如此，但 Kubernetes 的字段名是小写 `resources`。按 YAML 的语义，大写写法会被当成一个未知字段而忽略掉，规则里就只剩 `apiGroups` 与 `verbs`，这条 Role 实际上什么资源都授不了。照抄示例时记得改成小写。

运行在 Kubernetes 集群里的容器会获得 service account 凭据，用来与 Kubernetes API 通信，而 service account 可以被 RoleBinding 作为目标。Pod 通常用“default”这个 service account 运行，但更好的做法是让每个应用使用各自独立的 service account，这样 RoleBinding 就不会意外把权限授予其他应用。

要用自定义 service account 运行 Pod，请在同一 namespace 中创建一个 ServiceAccount 资源，并在 manifest 里指定 `serviceAccountName` 字段。

```yaml
apiVersion: apps/v1beta2 # Abbreviated, not a full manifest
kind: Deployment
metadata:
  name: prometheus-deployment
  namespace: dev
spec:
  replicas: 1
  template:
    spec:
      containers:
      - name: prometheus
        image: prom/prometheus:v1.8.0
        command: ["prometheus", "-config.file=/etc/prom/config.yml"]
    # Run this pod using the "prometheus-sa" service account.
    serviceAccountName: prometheus-sa
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: prometheus-sa
  namespace: dev
```

> 💡 **译注**：为什么「每个应用一个 ServiceAccount」是硬要求而不是风格偏好？因为 RoleBinding 的授权粒度是 ServiceAccount，而多数 Pod 默认共用 `default` 这个 SA。一旦你为某个应用把 `default` 绑到一个宽权限角色，同 namespace 内**所有**没显式指定 SA 的 Pod 都跟着拿到了这份权限——包括你不希望有 API 访问权的第三方 chart。上面的 YAML 里 `serviceAccountName` 缩进在 `template.spec` 下（而非 `containers`），这一点照抄时别弄错层级。

## 参与进来

RBAC 的开发是社区共同努力的结果，由 [Auth Special Interest Group](https://github.com/kubernetes/community/blob/master/sig-auth/README.md) 组织——它是[众多负责维护 Kubernetes 的 SIG](https://github.com/kubernetes/community/blob/master/sig-list.md) 之一。参与 Kubernetes 社区的一个好方式，就是加入与你兴趣相符的 SIG，提供反馈，并帮助推进路线图。

## 关于作者

Eric Chiang 是 [CoreOS](https://coreos.com/?utm_source=k8sblog&utm_medium=social&utm_campaign=organic) 的软件工程师，也是该公司 Kubernetes 开发的技术负责人；CoreOS 是企业级 Kubernetes 平台 Tectonic 的创造者。Eric 共同主持 Kubernetes SIG Auth，并代表 CoreOS 维护若干开源项目与库。

---

## 总结

1. **默认全拒，权限靠绑定加上去**。RBAC 没有「减权限」的写法，规则纯加法；要收窄能力就只能换一个更小的角色，而不是在现有角色上删规则。
2. **ClusterRole 是「权限模板」，绑定才决定作用域**。同一份 `edit` 既能通过 ClusterRoleBinding 覆盖全集群，也能通过 RoleBinding 只落在一个 namespace——这是设计里最省事的一处。
3. **四个内置角色够用就别自造**。`view` / `edit` / `admin` / `cluster-admin` 覆盖了绝大多数场景，而且会随 Kubernetes 新增资源自动更新；自造 Role 意味着这份维护责任转移到你身上。
4. **动词就是 HTTP 方法，资源是 kind 的复数**。`create`↔POST、`list`↔GET（集合）、`watch`↔带 watch 参数的 GET；`apiGroups` 取 `apiVersion` 去掉版本号，核心组写 `""`。
5. **应用侧的最小权限起手式**：独立 ServiceAccount + namespace 级 Role + RoleBinding，只有在确实需要访问 nodes 这类集群级资源时才升级到 ClusterRole。
