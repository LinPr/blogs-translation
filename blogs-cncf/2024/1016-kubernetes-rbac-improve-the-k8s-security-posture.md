# Kubernetes RBAC：提升 K8s 安全态势

> 原文标题：Kubernetes RBAC: improve the K8s security posture
> 原文链接：https://www.cncf.io/blog/2024/11/08/kubernetes-rbac-improve-the-k8s-security-posture/
> 发布日期：2024-11-08
> 原文作者：Siddhant Khisty

---

## 核心要点

- RBAC 的真正价值不是「设限制」，而是**把爆炸半径收窄到命名空间级**：集群里只应保留一到两个不受限的超级管理员，其余人（开发者）只拿到自己那一块资源。
- 认证（authN）与授权（authZ）是两件独立的事：先用 CSR 加 `kubernetes.io/kube-apiserver-client` 把用户接进集群，再用 Role/RoleBinding 或 ClusterRole/ClusterRoleBinding 授予权限。
- 原生对象只有两种作用域：Role/RoleBinding 局限于声明它的命名空间，ClusterRole/ClusterRoleBinding 对集群内**每一个**命名空间生效。
- 非人类身份走 ServiceAccount：它按命名空间隔离、允许重名，与「全局唯一、没有 API 对象」的 User 账号形成对照。
- 纯原生 RBAC 的落地痛点是可见性差、靠手工分配、没有时效、规模化难维护，加上 CSR + 人工审批让新用户接入流程冗长。
- 权限不要靠人肉推断，`kubectl auth can-i --as=` 能直接回答「这个主体能否对这个资源做这个动作」，是验证 RBAC 配置的最短路径。

## 导读

这篇文章把 Kubernetes 的访问控制拆成两段来讲：先讲怎么让一个「人」或「应用」通过认证进入集群，再讲怎么用四个 RBAC 对象把权限精确地卡在命名空间或集群这一层。它的价值在于把 CSR 这个很多人跳过的手工环节讲透了——因为 Kubernetes 根本没有 User 对象，所谓「添加用户」本质上就是让一个外部身份通过集群的签名密钥获得认证。读完之后你会得到一套可照着敲的流程：CSR → 批准 → Role/RoleBinding → `kubectl auth can-i` 验证，也能理解原生 RBAC 在规模化之后为什么需要额外的管控层。

---

*TL;DR：用基于角色的访问控制（RBAC）为集群定义细粒度权限，从而保护 Kubernetes 集群。本指南讲解如何在 Kubernetes 中实现 RBAC，并介绍 Devtron —— 一个简化 RBAC 管理的控制台。*

使用 Kubernetes 时，集群内部有大量细小的组件协同工作，共同部署和管理你的业务应用。Kubernetes 本身就是一个分布式系统，由大量不同组件协作，才提供了我们如今都熟悉的那套体验。想了解这些组件，可以看我们关于 [Kubernetes 架构](https://devtron.ai/blog/kubernetes-architecture-the-ultimate-guide/) 和 [Kubernetes 工作负载](https://devtron.ai/blog/what-are-kubernetes-workloads/) 的博客。

在传统单体应用里，你主要关心的是应用代码是否写得安全、部署环境是否安全、防火墙与安全权限是否配置到位。而谈 Kubernetes 的安全时，这个故事要分散得多：众多组件共同创建和运维一个集群，你需要保证每一个组件本身是安全的，还要在所有组件之间配置好 mTLS。

部署业务应用时，你同样要确认它符合你的安全标准。你还需要保证只有被授权的用户才能访问 Kubernetes 集群，并且他们的访问级别是恰当的。好在 Kubernetes 提供了对用户进行认证、并按需限制其访问级别的机制。

在这篇博客里，你会学到如何对 Kubernetes 集群的用户进行认证，以及如何用基于角色的访问控制（RBAC）限制他们对集群的访问。

## 什么是基于角色的访问控制（RBAC）？

只要用户能访问某个系统——这里指 Kubernetes——你就不希望每个用户都拥有超级管理员级别的权限，这会带来安全风险。想象一下，把生产集群的超级管理员权限交给一个并不了解 Kubernetes 集群方方面面的人：他有可能在不知情的情况下做出某个操作，把整个集群搞下线。

为了避免这种场景，你只希望有一到两个超级管理员拥有对集群的不受限访问。其他用户（比如开发者）应当只有访问其所需资源的有限权限。举例来说，如果开发团队正在开发一个叫 `backend-beta` 的新微服务，他们应当只能访问与 `backend-beta` 应用相关的特定命名空间和资源，以免误伤集群里运行的其他工作负载。

使用 RBAC 还有一个额外好处：缩小凭据意外泄露的影响面。万一某个开发者的凭据真的泄露了（虽然概率不高），攻击者能接触到的集群内信息也非常有限。另一个可以减小影响的手段是引入基于时间的访问：一段时间后权限过期，发给该开发者的 token 也就失效了。

在 Kubernetes 系统里实现基于角色的访问控制（RBAC）有多方面好处，例如：

- **更好的安全性**：限制用户对集群的访问，只开放真正需要的资源
- **缩小凭据泄露的影响**：因为恶意方对集群的访问极其有限，泄露的集群凭据造成的破坏被压到最低
- **合规**：让组织能够遵循既定的安全合规标准，从而改善集群整体的安全态势
- **细粒度控制**：可以精细地控制用户对集群的访问，只授予他们确实需要的那部分权限

## Kubernetes 中 RBAC 的权限层级

每当你要让某个用户访问 Kubernetes 集群时，都不应该直接给他超级管理员权限，否则可能导致误删资源或误改配置。你要保证用户只能访问集群里少数特定资源。如果对方是开发者，他应该只能访问自己所在命名空间里、自己正在开发的那些应用。

反过来，如果你有节点管理员或存储管理员，他们需要访问集群内所有命名空间下的每一个节点或每一个存储资源。再想一种情况：你往集群里部署了一个应用，它需要某些权限去查看某个集群资源，那么这个应用同样需要被赋予正确级别的权限。

Kubernetes 默认提供了几个对象来覆盖上述所有场景，它们包括：

- **Role**：定义一组被允许的权限。它是命名空间级资源，例如「创建和删除 Pod」
- **RoleBinding**：把 Role 中定义的权限授予某个特定用户或应用
- **ClusterRole**：与 Role 类似，关键区别在于它是集群范围的资源
- **ClusterRoleBinding**：与 RoleBinding 相同，区别在于权限会作用于集群内的每一个命名空间
- **ServiceAccount**：当需要给应用授予权限时，用的就是 ServiceAccount；实际的权限集合被赋予 ServiceAccount 对象

本文后面会详细看上面这些对象。先看如何把一个用户加到集群里。

## 将用户添加到集群

在分配权限之前，你首先需要让用户通过 Kubernetes 集群的认证（authN）。要把用户加入集群，你必须创建一个 Certificate Signing Request（CSR）。集群的签名密钥会用用户的公钥完成对集群的认证。

假设我们要把一个叫 John 的新开发者接入集群。他已经把公钥提供给了我们。下面创建一个 Certificate Signing Request（CSR），把 John 加进集群。

要创建一个 Certificate Signing Request，你需要把 John 的公钥粘贴到下面 manifest 的 `spec.request` 下。

```
apiVersion: certificates.k8s.io/v1
kind: CertificateSigningRequest
metadata:
 name: john
spec:
 request: <request>
 signerName: kubernetes.io/kube-apiserver-client
 expirationSeconds: 86400  # one day
 usages:
 - client auth
```

创建好上面这个 manifest 文件之后，用下面的命令应用它

```
kubectl apply -f csr.yaml
```

应用这个 manifest 时会创建一个 CSR 对象。你可以用下面的命令查看提交到集群的所有 CSR

```
kubectl get csr
```

你应该能看到 John 的 CSR 已经创建，并处于待审批（pending approval）状态。既然我们已经确认 John 是我们的开发者用户，我们想批准这个请求。为此执行下面的命令

```
kubectl csr approve john
```

现在，用户 John 已经通过集群认证，可以访问集群了。但授权权限（authZ）还需要另行配置。

如果你想更轻松地把用户加入集群、不想手写 CSR，可以用 SSO，让用户通过 GitHub、Google 或 Microsoft 账号完成认证。[更多关于 SSO 的内容请看这篇博客](https://devtron.ai/blog/sso-and-rbac-a-secure-access-strategy-for-your-kubernetes/)。

> 💡 **译注**：为什么「添加用户」要先做 CSR？因为 Kubernetes 里**根本没有 User 这个 API 对象**——`kubectl get users` 不存在。所谓用户只是认证层解析出来的一个字符串，来源可以是 X.509 证书的 Common Name、OIDC 的 email，或者 `system:serviceaccount:<ns>:<name>` 这样的 ServiceAccount 身份。CSR 流程就是把「外部身份」换成「集群 API Server 签发并认可的身份」的那道门：`signerName: kubernetes.io/kube-apiserver-client` 明确要求由集群自己的 CA 来签，签过之后该证书才能作为客户端凭据访问 API Server。理解了这一点，也就明白为什么删除一个用户同样没有 `kubectl delete user`——你要做的是吊销证书或收回绑定。

下面这张图把上面这段流程串起来：CSR 解决「你是谁」，绑定解决「你能做什么」，`auth can-i` 负责事后验证。

{{< figure src="/images/posts/cncf/1016-kubernetes-rbac-improve-the-k8s-security-posture/01-authn-authz-flow.svg"
    caption="认证与授权是两段独立的流程：CSR 批准后身份成立（authN），再由 RoleBinding/ClusterRoleBinding 授予权限（authZ），最后用 kubectl auth can-i 验证实际效果。" >}}

## 设置用户权限

现在用户已经加入集群，该为他设置恰当的权限级别了。如前面讨论的，你可以在两个层级设置权限

- 命名空间级权限：使用 Role 与 RoleBinding
- 集群级权限：使用 ClusterRole 与 ClusterRoleBinding

我们来看看这两种权限分别怎么创建。

{{< figure src="/images/posts/cncf/1016-kubernetes-rbac-improve-the-k8s-security-posture/02-scope-compare.svg"
    caption="四类 RBAC 对象只有两种作用域：Role/RoleBinding 只在声明它的命名空间内生效，ClusterRole/ClusterRoleBinding 覆盖集群内所有命名空间。" >}}

### Role 与 RoleBinding

用户加入集群之后，我们现在就可以给他分配某些权限了。为此 Kubernetes 提供了两个对象：`Role` 和 `RoleBinding`。

如前面所讨论的，Role 定义权限集合，而 `role-binding` 把 Role 分配给某个特定用户。

假设你有一位新开发者 John，他加入组织是为了参与一个叫 Project Gamma 的敏感项目。在你现有的设置里，这个项目的所有资源都放在一个叫 `project-gamma` 的独立命名空间中。你希望 John 只能在 `project-gamma` 命名空间里创建 Deployment 和 Pod。

要落实这些规则，你必须创建正确的 Role 和 RoleBinding 资源。下面看看如何创建这两个对象，并把正确的权限授予 John。

**Step 1：** 创建一个叫 `gamma-developer-role` 的 Role，并给它分配正确的权限集合。

这可以用 `kubectl` 以命令式方式完成，也可以声明式地用一个 YAML 文件完成。我们这里看声明式的做法。

下面的 YAML 文件可以用来创建带所需权限的 Role。

```
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  namespace: project-gamma
  name: gamma-developer-role
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["create", "get", "list", "delete"]
- apiGroups: [""]
  resources: ["deployment"]
  verbs: ["create", "get", "list"]
```

我们来理解上面 manifest 中几个重要的配置字段

- **Name**：Role 的名字
- **Namespace**：Role 将在这个命名空间中创建，其权限也限制在该命名空间内
- **Rules**：真正定义的权限。可以按需定义多条权限
- **API groups**：用于定位特定资源的 API 组。当集群里存在多个自定义资源时，这个字段很有用
- **Resources**：你希望在其上分配权限的具体资源类型
- **Verbs**：你希望为上述资源允许的具体操作。可选值包括：get、create、delete、list、patch、update、watch

**Step 2：** 创建一个叫 `gamma-developer-binding` 的 RoleBinding，把它配置为引用正确的 Role，并指向正确的用户

Role 创建好之后，还需要把它分配给某个用户。与 Role 类似，RoleBinding 也可以用 `kubectl create rolebinding` 命令以命令式方式创建。我们这里看如何用 YAML 文件以声明式方式完成。

下面的 YAML 文件会创建 RoleBinding，并把权限授予 John。

```
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: gamma-developer-binding
  namespace: project-gamma
subjects:
- kind: User
  name: John
roleRef:
  kind: Role 
  name: gamma-developer-role
```

在上面这个 manifest 中，几个重要的配置字段如下：

- **Name**：RoleBinding 的名字
- **Namespace**：RoleBinding 将被创建在哪个 Namespace，权限会限制在该命名空间内
- **Subjects**：Role 应该作用于哪些主体
- **roleRef**：应当应用到 Subject 上的那个 Role 的权限

注意：Role 和 RoleBinding 都是命名空间级资源。它们只会在创建它们的那一个命名空间内生效。

**Step 3：** 验证权限

创建 Role 并用 RoleBinding 把它分配给正确的用户之后，就该确认权限是否真的按预期工作了。

你可以用 `kubectl auth can-i` 命令确认权限是否正确生效。

这条命令会告诉你，你尝试执行的动作会不会成功。例如，John 应当能获取 `project-gamma` 命名空间里的 Pod，但不应当能获取 default 命名空间里的 Pod。运行下面两条命令即可验证。

```
kubectl auth can-i get pods -nproject-gamma --as=John

kubectl auth can-i get pods --as=John
```

如上面输出所示，John 可以获取 `project-gamma` 命名空间里的 Pod，但不能获取 default 命名空间里的 Pod。这正是我们想要创建的权限。

### ClusterRole 与 ClusterRoleBinding

与 Role 和 RoleBinding 类似，ClusterRole 和 ClusterRoleBinding 也能为用户授予某些权限。关键区别在于，ClusterRole 和 ClusterRoleBinding 会作用于整个集群，也就是在集群的每一个命名空间里都生效；而 Role 和 RoleBinding 则被限制在它们各自所在的命名空间内。

下面用一个例子看看如何创建并分配 ClusterRole 与 ClusterRoleBinding。假设你有一个叫 `DeploymentManager` 的应用，负责管理集群里所有的 Deployment。这个应用要完成自己的职能，就需要对集群内所有 Deployment 拥有管理员权限。

下面看给这个应用分配正确权限级别的分步过程

**Step 1：** 创建一个 ServiceAccount

当我们要给一个用户分配权限时，可以直接分配给这个用户。但当权限需要给到一个应用时，它不能被直接应用到该应用的 Pod 或 Deployment 上。Kubernetes 有一个叫 ServiceAccount 的资源，它是一个拥有独立身份的非人类账号。当应用需要在集群内获得某些权限时，就是通过 ServiceAccount 授予的。

我们来创建一个叫 `deploy-manager-sa` 的 ServiceAccount。你可以用下面的命令以命令式方式创建这个 ServiceAccount。

```
kubectl create serviceaccount deploy-manager-sa
```

你还需要确保这个应用使用的是新建的 ServiceAccount。编辑该应用的 manifest，更新 `serviceAccount` 字段，让它使用刚创建的这个新 ServiceAccount。

**Step 2：** 创建 ClusterRole

由于这个应用负责管理集群里每一个 Deployment，它需要拥有对 Deployment 执行所有动作的权限。

与我们讨论 Role 时类似，ClusterRole 既可以用命令式创建，也可以用声明式创建。我们已经看过如何以声明式方式创建 Role，这里用命令式方式创建名为 `deploy-manager-cr` 的 ClusterRole。你可以用下面的命令创建带正确权限的 ClusterRole。

```
kubectl create clusterrole deploy-manager-cr --verb=’*’ --resource=deployments
```

上面的命令会让这个 ServiceAccount 能够对 Deployment 对象执行任意操作，但对任何其他类型的资源都无法执行操作。

如果你希望用声明式命令达到同样效果，可以使用下面的 YAML manifest：

```
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: deploy-manager-cr
rules:
- apiGroups: [""]
  resources: ["deployment"]
  verbs: ["*"]
```

**Step 3：** 创建 ClusterRoleBinding

最后，我们要创建一个 ClusterRoleBinding，把 ClusterRole 分配给之前创建的 ServiceAccount。我们把这个 ClusterRoleBinding 叫作 `deploy-manager-crb`。

我们用 `kubectl` 命令以命令式方式创建这个 ClusterRoleBinding。下面的命令会创建一个 ClusterRoleBinding，让它使用 `deploy-manager-cr` 中定义的权限，并把它分配给 `deploy-manager-sa` 这个 ServiceAccount

```
kubectl create clusterrolebinding deploy-manager-crb --clusterrole=deploy-manager-cr --serviceaccount=default:deploy-manager-sa
```

上面这条命令创建的 ClusterRoleBinding 也可以用声明式方式创建。你可以用下面的 YAML manifest，以声明式方式创建同一个绑定。

```
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: deploy-manager-crb
subjects:
- kind: ServiceAccount
  name: default:deploy-manager-sa
roleRef:
  kind: ClusterRole 
  name: deploy-manager-cr
```

**Step 4：** 验证权限

与验证 Role 和 ClusterRole 权限的方式类似，我们也要用 `kubectl auth can-i` 命令验证 ClusterRole 和 ClusterRoleBinding 的权限是否生效。

我们看看这个 ServiceAccount 是否能获取 Deployment，以及它是否能获取单个 Pod。你可以用下面的命令试一试

```
kubectl auth can-i get deployments --as=system:serviceaccount:default:deploy-manager-sa

kubectl auth can-i get pods --as=system:serviceaccount:default:deploy-manager-sa
```

如你所见，这个 ServiceAccount 可以对 Deployment 执行操作，但对 Pod 等其他任何资源都无法执行操作。

## 用户账号与 ServiceAccount

在上面创建 Role 和 RoleBinding 的例子里，你可能已经注意到：当我们把权限分配给一个用户时，是直接分配给这个用户的；而当我们要给一个应用授予权限时，必须通过 ServiceAccount 来完成。

- **User 账号**：User 账号是给人用的账号。它被设计为全局资源，也就是它的名字在集群的所有命名空间中必须唯一。User 账号归属于某个集群操作者，比如 DevOps 工程师或开发者。
- **ServiceAccount**：ServiceAccount 是给非人类使用的账号，也就是被应用使用。它是命名空间级资源，也就是说同一个名字的 ServiceAccount 可以存在于不同命名空间。ServiceAccount 用于给运行在 Pod 内的应用分配一组权限。

> 💡 **译注**：为什么 ClusterRole 不等于「集群级的权限」？ClusterRole 只是一个**可复用的权限模板**，它最终的作用域由绑定它的对象决定：用 ClusterRoleBinding 绑定，权限覆盖整个集群；用 RoleBinding 绑定，权限只落在那一个命名空间里。这也是内置 ClusterRole（如 `view`、`edit`、`admin`）能按命名空间授予的原因——照搬「ClusterRole 就是全局」的理解，很容易在评审时误判权限范围。

在这篇博客里，你已经看到了把一个用户加入 Kubernetes 集群、并用 Role、RoleBinding、ClusterRole 和 ClusterRoleBinding 为其分配细粒度权限的完整过程。Kubernetes 提供了一种健壮且灵活的方式，为不同用户和应用定义权限。不过，仅靠 Kubernetes 资源来创建权限时，确实会出现一些限制和挑战。

在 Kubernetes 中实现 RBAC 的一些挑战如下：

- **缺乏可见性**：要给任何用户分配权限，你都需要创建多个资源，比如 Role 和 RoleBinding。要弄清楚哪个 Role 映射到哪个 RoleBinding 变得非常困难，这又让权限管理难以做好。
- **手工分配角色**：每当有新用户接入 Kubernetes 集群，都必须手动创建角色并分配给该用户。你无法把同一组权限一次性授予某一类用户（比如所有开发者用户）。
- **没有基于时间的访问**：如果你只想在有限时间内开放集群访问，就必须手动分配权限，再在一段时间后手动移除。权限不会自动过期，集群管理员需要手工收回。
- **规模化后难以管理**：随着组织成长，拥有集群访问权的用户数量增加，Role、RoleBinding、ClusterRole 和 ClusterRoleBinding 的数量也随之增加。当这类资源有几百个时，规模化维护就变得非常困难。
- **用户接入困难**：想把新用户接入集群时，你需要拿到对方的公钥并创建 Certificate Signing Request（CSR）。这个 CSR 还要由集群管理员批准，整个流程因此变得冗长。而且集群管理员还必须确认批准的是正确的 CSR，不会有恶意方借此获得集群访问权。

Devtron 是一个健壮的 Kubernetes 控制台，它通过 SSO 服务让把用户加入 Kubernetes 集群变得容易得多。它也能帮你把授予用户的访问级别做到细粒度。Devtron 的权限组可以帮你把同一组权限分配给不同用户，比如所有开发者用户或运维用户。它还提供了为集群访问设置时效的选项，确保用户只在有限时间内拥有访问权。

关于 Devtron 如何帮助处理 Kubernetes RBAC 的延伸阅读：

- [在 Kubernetes 中用 SSO 实现 RBAC](https://devtron.ai/blog/sso-and-rbac-a-secure-access-strategy-for-your-kubernetes/)
- [保护对集群的访问](https://devtron.ai/blog/control-and-secure-kubectl-access/)
- [用 Devtron 让 Kubernetes 访问管理变简单](https://devtron.ai/blog/kubernetes-access-management-made-easy/)

## 结论

Kubernetes 安全包含多个方面，其中最重要的一面之一就是正确配置基于角色的访问控制。Kubernetes RBAC 可用于限制用户在 Kubernetes 集群中能执行的动作。用户首先通过创建 CSR 请求被加入集群，这个请求用 Kubernetes 集群完成对该用户的认证（authN）。

认证完成之后，还需要为用户分配恰当的授权（authZ）权限，确保他们只能访问自己需要的资源。为了在集群中设置授权权限，Kubernetes 提供了 Role、RoleBinding、ClusterRole 和 ClusterRoleBinding，用于在命名空间级或集群级设置授权权限。

Devtron 是一个 Kubernetes 控制台，它把 Kubernetes 安全又往前推了一步：让创建权限、给不同用户分配权限都更容易。它还提供权限组，可以把同一组权限分配给一组用户，比如开发者。它也能为集群中特定资源提供有时效的访问，并在设定时间到期后收回访问权。

如果你有任何疑问，欢迎[联系我们](https://rebrand.ly/devtron-demo?ref=blog)。也欢迎加入我们活跃成长的 [Discord 社区](https://rebrand.ly/Devtron-Discord?ref=devtron.ai)，参与讨论、共享知识。

---

## 总结

- **先认证，再授权**：CSR + `kubernetes.io/kube-apiserver-client` 决定「你是谁」，Role/RoleBinding 决定「你能做什么」。两段都配完，权限才真正生效；只做了 CSR 只是把门打开了。
- **作用域由绑定决定，不由 Role 决定**：同一种权限模型（Role 与 ClusterRole）可以落在命名空间或整个集群上，评审 RBAC 时先看绑定对象的类型，再看 `roleRef`。
- **人类用 User，程序用 ServiceAccount**：User 名字全局唯一且没有 API 对象；ServiceAccount 按命名空间隔离、可以重名，`system:serviceaccount:<ns>:<name>` 就是它在 `--as=` 里的身份写法。
- **用 `kubectl auth can-i` 收尾**：任何一次 RBAC 变更都应配一条正向（应该能）和一条反向（应该不能）的验证命令，避免「绑了个寂寞」或权限外溢。
- **原生 RBAC 的天花板在运维侧**：可见性差、无权限组、无时效、CSR 人工审批，这些是规模化之后必然出现的成本；到了那一步再引入带 SSO、权限组和时效访问的管控层，比一开始就上更划算。
- 一句话概括：RBAC 不是给系统加锁，而是把「谁能碰哪块资源」写成声明式配置，让它可评审、可审计。
