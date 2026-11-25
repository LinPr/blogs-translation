# SSO 与 RBAC：为你的 Kubernetes 构建一套安全的访问策略

> 原文标题：SSO and RBAC: a secure access strategy for your Kubernetes
> 原文链接：https://www.cncf.io/blog/2024/08/16/sso-and-rbac-a-secure-access-strategy-for-your-kubernetes/
> 发布日期：2024-08-16
> 原文作者：Bhushan Nemade（Devtron）

---

## 核心要点

- 多集群场景下，用 Kubeconfig 文件分发权限是最大的风险面：一份文件放错位置或泄漏，就等于整个集群被交付出去。
- SSO 解决**认证**（你是谁），RBAC 解决**授权**（你能做什么），两者串联才是完整策略，单独做任何一个都有缺口。
- 手工配置 RBAC 在规模上会崩：新成员、新集群、新命名空间都要重复配置，且极易出现「给多了」的权限——比如误把生产数据库的读写权限发出去。
- Devtron 把两者做成单一面板：支持 Google、GitHub、GitLab、Microsoft、LDAP、OIDC、OpenShift 七种 SSO 集成，并可按 Active Directory 映射角色。
- 用户访问可设 `Active` / `Inactive` / `Keep active until`（TTL）三种状态，临时权限到期自动收回，这对支持工程师这类角色尤其关键。
- 对 `kubectl` 访问也能走 Devtron 代理，配合 API token 把权限限制在最小范围，用户无需登录 Dashboard。

## 导读

这篇文章要回答的是一个运维里很实际的问题：当你有几十个 Kubernetes 集群、几十个团队时，怎么把「谁能访问哪个集群的哪些资源」管住。作者的答案不复杂——认证交给 SSO，授权交给 RBAC，两者合起来才成立。文章的前半段在讲手工分发 Kubeconfig 方式的三个坑（文件泄漏、分发困难、RBAC 配置复杂且容易给多），后半段则用 Devtron 的产品能力做示范。作为一篇厂商投稿，它的技术论证偏向于「问题的描述」而非「方案的实现细节」：你会读到 SSO 的价值、RBAC 的三个常见失误，以及一个可作为参照的实现形态，但不会读到具体的 YAML 或架构。读它的正确方式是取其问题清单，把产品名替换成你自己的工具链。

---

在云原生计算不断演进的今天，Kubernetes 已经成为容器编排的标准解法。然而，在多个 Kubernetes 集群之间管理访问控制很快就会变成一件复杂的事——在拥有大量团队和成员的大型组织中尤其如此。这正是单点登录（Single Sign-On，SSO）与基于角色的访问控制（Role-Based Access Control，RBAC）发挥威力的地方：它们为访问管理提供了一套安全且高效的方案。

## 认证 / 授权

在数字世界里，保护任何东西的第一步都是设置认证与授权。认证可以交给 SSO，授权则可以借助 RBAC 在 Kubernetes 环境中完成。

## 手工访问控制的挑战

设想你是一位经验丰富的 DevOps 工程师，身处一家节奏极快的云原生组织，负责管理 50 个 Kubernetes 集群的访问控制。多个团队在这些集群上以极快的速度协作、部署。手工为所有团队成员、所有集群管理访问权限，很快就会变成一场噩梦。

传统做法是把 Kubeconfig 文件分发给团队成员，授予他们访问特定集群的权限。但这种方式存在潜在的安全风险：配置失误或文件放错位置，都可能让集群暴露在数据泄露和未授权访问之下。此外，为每个集群手工配置 RBAC 既耗时又容易出错，还缺乏细粒度控制。于是，当你用传统方法管理大量 Kubernetes 集群的访问控制时，最终可能得到下面这些结果：

- **脆弱的集群**：团队成员需要为每个集群准备一份 kubeconfig 文件才能访问。这些文件里的任何配置错误，都可能让集群暴露在数据泄露与安全威胁之下。
- **Kubeconfig 的分发**：与团队成员共享 Kubeconfig 文件本身就是个难题。一次意外泄漏或未授权访问，就足以让整个集群沦陷。
- **复杂的 RBAC**：在 Kubernetes 集群里，你需要手工配置 RBAC。这个过程既耗时又容易出错，而且你可能得不到恰当、细粒度的集群访问控制。

以上是选择手工管理多集群时可能遇到的一些主要挑战。而你显然不希望把时间花在这些复杂性上，而不是放在真正重要的事情——高效的部署与创新——上。

## 用 SSO 做认证

SSO 借助联邦身份（federated identity）的概念，让认证过程变得轻松。用户可以用身份提供方（IdP）中已有的凭据完成认证。基于 SSO 的认证可用于访问所有 Kubernetes 集群。SSO 免去了为访问 Kubernetes 集群而分发和管理多份 kubeconfig 文件的需要，同时降低了集群被未授权访问的风险。

{{< figure src="/images/posts/cncf/897-sso-and-rbac-a-secure-access-strategy-for-your-kubernetes/01-sso-rbac.svg"
    caption="认证与授权是两个串联环节：SSO 把用户身份统一到 IdP，RBAC 再把身份映射为具体资源上的动作许可；跳过任一环，要么谁都能进，要么谁都什么都不能做。" >}}

我们 Devtron 是一个用于管理 Kubernetes 环境的平台，提供 SSO 方案，且专门针对 Kubernetes 工作流做了裁剪。配合 SSO，Devtron 让你一键访问所有已授权的集群：你用单一一组凭据（例如 Google、GitHub、GitLab 等）登录 Devtron，就能在 Devtron 面板上访问全部 Kubernetes 集群。于是不必再与复杂的 Kubeconfig 文件和静态 token 周旋。Devtron 还多走了一步——它明白每个组织的偏好与需求都可能是独特的，因此提供七种 SSO 集成，让组织与用户能挑选最贴合自身现有基础设施和安全实践的 SSO。Devtron 支持市面上大多数可用于认证的 SSO 提供方，下面是其中一部分：

> 配置 SSO：[Google](https://docs.devtron.ai/global-configurations/authorization/sso-login/google?ref=devtron.ai)、[GitHub](https://docs.devtron.ai/global-configurations/authorization/sso-login/github?ref=devtron.ai)、[GitLab](https://docs.devtron.ai/global-configurations/authorization/sso-login/gitlab?ref=devtron.ai)、[Microsoft](https://docs.devtron.ai/global-configurations/authorization/sso-login/microsoft?ref=devtron.ai)、[LDAP](https://docs.devtron.ai/global-configurations/authorization/sso-login/ldap?ref=devtron.ai)、[OIDC](https://docs.devtron.ai/global-configurations/authorization/sso-login/oidc?ref=devtron.ai) 与 [OpenShift](https://docs.devtron.ai/global-configurations/authorization/sso-login/openshift?ref=devtron.ai)。你也可以集成 Okta、Keycloak 等其他身份与访问管理工具来管理用户权限。

（Devtron 的 SSO 登录服务）

> 💡 **译注**：为什么 SSO 不能只当成「少输一次密码」的便利功能？因为它改变了信任的**源头**。手工分发 Kubeconfig 时，信任的载体是一份文件——文件可以被复制、被提交进 Git、被留在 CI 的临时目录里，而且它不会过期，你无法知道有多少副本在流通。改用 SSO 后，信任的载体变成了 IdP 里的身份与短期 token：吊销一个人只需在 IdP 侧禁用账号，所有集群同时生效；离职、转岗、临时支持这类生命周期事件才真正可控。这也是为什么「集中认证」几乎是所有合规框架的必选项——审计要能回答「谁在什么时候、以什么身份、做了什么」，而散落各处的 kubeconfig 天然答不上第一个问题。

## 用 RBAC 做细粒度访问控制 —— 授权

SSO 解决了认证问题，RBAC 则处理授权这一面：它允许你定义细粒度权限，并限制用户对集群资源的访问。在 Kubernetes 中，你可以定义 role、cluster role、role binding 和 cluster role binding，从而在命名空间和集群两个层级上控制访问。而在手工配置时，你可能会遇到这些问题：

- **易错与复杂**：在 Kubernetes 中配置大量角色和权限，很难保证每一条都准确，容易出现配置不一致的问题。
- **可扩展性**：要让一位新成员访问集群，你得重新配置 RBAC。想象一下每位新成员、每个新集群都要来一遍。手工配置 RBAC 会导致效率低下。
- **安全隐患**：手工配置 RBAC 时，很可能会授予超出所需的访问权限。这会使用户能够访问敏感资源，比如生产数据库。再想想：你误把数据库权限给了用户，而用户在上面执行了一条 delete 语句。

（Devtron 的用户权限界面）

Devtron 通过提供图形界面（GUI）来管理 RBAC，简化了这一过程。Devtron 中的 RBAC 专门针对 Kubernetes 的工作流设计，允许管理员管理对 Kubernetes 集群、环境以及集群内所有资源的访问，通过定义角色、限制其他用户的访问来确保最小权限、构建安全环境。Devtron 支持细粒度到 Kubernetes 集群资源级别的访问控制，你可以为集群中的特定资源授予用户精确权限。Devtron 的 User Access Management 功能允许你添加支持工程师等其他用户，并在 Devtron 面板上管理他们的访问。你可以把用户状态标记为 `Active`、`Inactive` 或 `Keep active until`（TTL）。这个功能让你能控制其他有权限的用户如何访问 Devtron 面板。

（Devtron 的基于时间的访问控制）

## SSO 与 RBAC 结合的力量

把 SSO 和 RBAC 结合起来，组织就能为 Kubernetes 环境获得一套健壮而安全的访问控制策略。这种组合带来几方面好处：

### 更强的安全性

- Kubernetes 环境下的 SSO 让你可以把认证过程集中化，用已有凭据访问所有已授权的集群。SSO 消除了因配置失误或 kubeconfig 文件放错位置而导致集群被攻陷的可能。
- RBAC 让超级管理员可以为用户访问集群和资源定义细粒度权限。RBAC 是 Kubernetes 环境的授权层，它阻止未授权用户访问不被允许的资源，在 SSO 之后又加了一层安全。
- 手工为 Kubernetes 环境同时设置 RBAC 和 SSO 会带来复杂性。要简化 SSO 与 RBAC 的设置过程，可以考虑 Devtron 这类工具——在 Devtron 中，你可以在单个面板里完成 SSO 和 RBAC 的配置，无需面对额外复杂性。

### 更好的可管理性

- 借助 SSO，跨多个环境管理多个集群变得更简单。管理员可以集中管理集群访问，而不必逐个集群单独配置。
- 借助 RBAC，管理员还能优化 Kubernetes 环境的成本——通过 RBAC 限制用户的资源访问与使用量。

### 可扩展性与灵活性

- SSO 与 RBAC 能跟得上 Kubernetes 环境的规模。它们提供了一个健壮的框架来管理用户与集群的规模增长。随着用户数量增加，管理员可以用 Active Directory 对他们做认证，再用 RBAC 分配权限、定义角色。
- Devtron 允许管理员把现有的 Active Directory 映射到 Devtron SSO。这样他们就能完成认证，并让团队成员一键访问所有已授权的微服务。同时还能给他们套用预定义的角色与权限。所有这些都能在单个面板上完成。

## 结论

在动态变化的云原生计算世界里，保护 Kubernetes 集群的访问安全至关重要。借助 SSO 和 RBAC 的能力，组织可以精简访问管理、增强安全性，并确保团队之间高效协作。Devtron 提供了一套完整的方案，简化 SSO 与 RBAC 的实施，同时提供一个集中式面板来做访问控制管理。在你的 Kubernetes 环境里拥抱 SSO 与 RBAC 的简洁与安全，让你的团队有信心去创新。

Devtron 的 RBAC 还可以扩展，用于更安全、更可控的 kubectl 访问。用户不必登录面板，就能使用 kubectl 命令——这些命令会经由 Devtron 代理，访问范围受限，并使用为相应用户签发的 API token。想了解更多，请看[这篇关于可控且安全的 kubectl 访问的文章](https://devtron.ai/blog/control-and-secure-kubectl-access/)。

如果你有任何疑问，欢迎[与我们联系](https://rebrand.ly/devtron-demo?ref=blog)。加入我们活跃成长的 [Discord 社区](https://rebrand.ly/Devtron-Discord?ref=devtron.ai)，参与热烈的讨论与知识分享。

## 总结

- **先分清认证与授权，再谈工具。** SSO 只回答「你是谁」，RBAC 只回答「你能做什么」；只做 SSO 的公司里，任何能登录的人往往都能读 Secret，这是最常见的真实缺口。
- **Kubeconfig 分发是根本问题，不是操作细节。** 它不可吊销、不可审计、可以被无限复制。把「谁能拿到文件」换成「IdP 里谁是某个组」，是这套策略里唯一的结构性改进。
- **RBAC 的失败模式是「给多了」，而不是「配错了」。** 文章列的三个坑里，安全隐患最值得警惕：手工配置时很难看出某条 binding 实际等价于什么权限，而聚合后的效果常常超出预期。上线前用 `kubectl auth can-i --list --as=<user>` 实测一遍，比读 YAML 可靠。
- **TTL 是被低估的功能。** 临时支持、故障排查、外包人员这三类场景天然只需几小时权限，用 `Keep active until` 代替「记得事后删除」，能把权限清理从人的责任心变成系统的默认行为。
- **厂商文章要看它回避了什么。** 全文没有给出任何 RBAC 的 YAML 示例，也没有讨论 SSO token 与 Kubernetes 认证链（OIDC issuer、`--oidc-*` 参数、group claim 映射）的具体对接方式——这些才是落地时的真正工作量所在。
- **一句话概括：** 认证集中化 + 授权最小化 + 权限到期自动回收，这三件事组合起来才叫访问策略，缺一件都只是「看起来管住了」。
