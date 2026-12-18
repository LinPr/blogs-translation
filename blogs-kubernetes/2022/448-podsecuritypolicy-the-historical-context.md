# PodSecurityPolicy：历史背景

> 原文标题：PodSecurityPolicy: The Historical Context
> 原文链接：https://kubernetes.io/blog/2022/08/23/podsecuritypolicy-the-historical-context/
> 发布日期：2022-08-23
> 原文作者：Mahé Tardy (Quarkslab)

---

## 核心要点

- PodSecurityPolicy（PSP）自 Kubernetes v1.25 起被移除，它在 v1.21 就已被宣布弃用；替代者是同版本转为 Stable 的 Pod Security Admission。
- PSP 并非原创设计，而是 OpenShift `SecurityContextConstraints`（SCC）的裁剪版，2016 年 2 月才以 `PodSecurityPolicy` 之名进入上游，比 Kubernetes 1.0 晚了半年多。
- 它始终没能进入 Stable，原因是四个结构性缺陷：授权模型有漏洞、fail-closed 难以渐进落地、API 无边界且组合性差、有效使用仍需 Linux 安全知识。
- PSP 生态经验表明，多数用户其实只需要两三档策略，于是有了 Pod Security Standards 的三档定义：Privileged、Baseline、Restricted。
- 新方案把策略粒度从「PSP 对象 + `use` 动词」搬到「命名空间标签」，v1.25 起在树内提供，不再需要额外安装准入插件。

## 导读

一个被用了六年、却从未 GA 的特性，为什么最终是被删除而不是被修好？这篇文章由参与 PSP 相关工作的作者写成，它不复述弃用公告，而是回到 2015–2017 年那些 pull request 里，把 PSP 的出生过程、设计妥协和失败原因一层层摊开。读完之后你会明白：PSP 的问题不在于某个字段写错了，而在于它的授权模型、失败模式和 API 形态从一开始就互相牵制，以至于任何"修好它"的方案都会变成破坏性变更。对正在做 PSP → PSA 迁移的人来说，这是一份理解"为什么必须换接口"的背景材料。

---

PodSecurityPolicy（PSP）准入控制器已于 Kubernetes v1.25 移除。它的弃用在此前为 v1.21 发布而写的博客文章 [PodSecurityPolicy 弃用：过去、现在与未来](https://kubernetes.io/blog/2021/04/06/podsecuritypolicy-deprecation-past-present-and-future/)中已经宣布并详述。

本文旨在提供 PSP 诞生与演进的历史背景，解释这个特性为何从未走到 stable，并说明它为何被移除、由 Pod Security 准入控制取而代之。

与其他专用准入控制插件一样，PodSecurityPolicy 以内置策略 API 的形式，针对 Pod 安全设置相关的特定字段提供细粒度权限。它承认了这样一件事：集群管理员与集群用户通常不是同一批人，而以 Pod 或任何会创建 Pod 的资源的形式创建工作负载，不应该等于"在集群上拥有 root"。它还可以通过变异（mutation）配置更安全的默认值，并把底层 Linux 安全决策与部署流程解耦，从而鼓励最佳实践。

## PodSecurityPolicy 的诞生

PodSecurityPolicy 源自 OpenShift 的 SecurityContextConstraints（SCC），后者在 Red Hat OpenShift Container Platform 的第一个版本中就已存在，甚至早于 Kubernetes 1.0。PSP 是 SCC 的裁剪版。

追溯 PodSecurityPolicy 创建的确切源头并不容易，尤其因为它的主要部分是在 Kubernetes 增强提案（KEP）流程之前加入的——那时候设计提案还是主流做法。事实上，最终那份[设计提案](https://github.com/kubernetes/design-proposals-archive/blob/main/auth/pod-security-policy.md)的归档至今仍然可以访问。不过，[KEP issue 编号五](https://github.com/kubernetes/enhancements/issues/5)是在最初几个 pull request 合并之后才创建的。

在加入创建 PSP 的第一段代码之前，有两个主要的 pull request 先被合入 Kubernetes：一个是 [`SecurityContext` 子资源](https://github.com/kubernetes/kubernetes/pull/7343)，它在 Pod 的容器上定义了新的字段；另一个是 [ServiceAccount](https://github.com/kubernetes/kubernetes/pull/7101) API 的第一版。

Kubernetes 1.0 于 2015 年 7 月 10 日发布，当时除了一个 alpha 质量的 SecurityContextDeny 准入插件（那时叫 `scdeny`）之外，没有任何机制可以限制工作负载的安全上下文与敏感选项。[SecurityContextDeny 插件](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/#securitycontextdeny)至今仍在 Kubernetes 中（作为 alpha 特性），它创建的准入控制器会阻止使用安全上下文中的某些字段。

PodSecurityPolicy 的根基随着[第一个关于安全策略的 pull request](https://github.com/kubernetes/kubernetes/pull/7893) 一起加入：该 PR 引入了包含新 PSP 对象的设计提案，其基础是 SCC（Security Context Constraints）。围绕它展开了长达九个月的讨论，其间不断与 OpenShift 的 SCC 来回对齐、多次 rebase，并最终改名为 PodSecurityPolicy，于 2016 年 2 月进入上游 Kubernetes。PSP 对象既已创建，下一步就是加入能够强制执行这些策略的准入控制器。第一步是先把准入逻辑加上，[暂不区分用户或用户组](https://github.com/kubernetes/kubernetes/pull/7893#issuecomment-180410539)。随后单独开了一个 [issue，用来把 PodSecurityPolicy 推进到可用状态](https://github.com/kubernetes/kubernetes/issues/23217)以跟踪进度，第一版准入控制器于 2016 年 5 月在[名为 PSP admission 的 pull request](https://github.com/kubernetes/kubernetes/pull/24600) 中合入。大约两个月后，Kubernetes 1.3 发布。

下面的时间线回顾了 PodSecurityPolicy 及其准入控制器诞生过程中的主要 pull request，并以 1.0 与 1.3 两次发布作为参照点。

![PSP 从 SecurityContext 子资源、ServiceAccount API 起步，2016 年 2 月合入对象、5 月合入准入控制器，2022 年 8 月随 v1.25 退场。](/images/posts/kubernetes/448-podsecuritypolicy-the-historical-context/01-history.svg)

在那之后，PSP 准入控制器把最初被搁置的部分补齐了。2016 年 11 月初合入的[授权机制](https://github.com/kubernetes/kubernetes/pull/33080)允许管理员在一个集群里使用多条策略，为不同类型的用户授予不同级别的访问权限。后来，2017 年 10 月合入的一个 [pull request](https://github.com/kubernetes/kubernetes/pull/52849) 修复了 [PodSecurityPolicy 在变异顺序与字典序之间排序的设计问题](https://github.com/kubernetes/kubernetes/issues/36184)，并继续把 PSP 准入塑造成我们今天熟知的样子。此后又跟进了一系列改进与修复，逐步构建出近期 Kubernetes 版本中的 PodSecurityPolicy 特性。

## Pod Security Admission 的兴起

尽管要解决的是一个关键问题，PodSecurityPolicy 还是暴露出了一些重大缺陷：

- **授权模型有缺陷**——如果用户对允许该 Pod 的 PSP 拥有 **use** 动词，或者该 Pod 的 service account 对这条放行的 PSP 拥有 **use** 权限，用户就能创建这个 Pod。
- **难以铺开**——PSP 是 fail-closed 的。也就是说，在缺少策略的情况下，所有 Pod 都会被拒绝。这基本意味着它无法默认启用，用户必须在启用该特性之前为所有工作负载补上 PSP，因而没有审计模式可以用来发现哪些 Pod 不会被新策略允许。这种 opt-in 模型还导致测试覆盖不足，以及因跨特性不兼容而频繁出问题。而且与 RBAC 不同，社区并没有随项目一起交付 PSP 清单的强文化。
- **API 无边界且不一致**——由于大量针对细分场景的请求（例如标签、调度、细粒度卷控制等），这个 API 膨胀出许多不一致之处。它的可组合性差，优先级模型也很弱，导致变异优先级出人意料。这让 PSP 与其他第三方准入控制器几乎无法组合。
- **需要安全知识**——要用好它，仍然需要理解 Linux 安全原语，例如 MustRunAsNonRoot 与 AllowPrivilegeEscalation 的组合。

> 💡 **译注**：这里的第一条是 PSP 最致命的坑，也是最容易被误读的一条：**"能用某条策略"这个权限本身是独立授出去的**，它和"这个用户是谁、这个工作负载属于谁"没有必然关系。于是常见的情形是：管理员为了让某个团队能部署，给它绑了 `use` 一条较宽松的 PSP，结果该团队里任何人创建的 Pod 都自动获得那档宽松权限——Pod 里的 `securityContext` 写什么，就像是对着"我能用的最宽松策略"做一次取最大值。审计时你也很难回答"这个 Pod 为什么被放行"，因为答案分散在 RoleBinding、ServiceAccount 与 PSP 三层对象里。

PodSecurityPolicy 的实践经验得出的结论是：大多数用户只关心两三条策略。这直接催生了 [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/)，它定义了三条策略：

- **Privileged**——不受限制的策略。
- **Baseline**——最小限制策略，允许默认的 Pod 配置。
- **Restricted**——安全最佳实践策略。

PSP 的替代者、新的 [Pod Security Admission](https://kubernetes.io/docs/concepts/security/pod-security-admission/) 是一个树内的、在 Kubernetes v1.25 中已稳定的准入插件，用于在命名空间级别强制执行上述标准。它让不具备深厚安全知识的人也能较容易地落实基础的 Pod 安全。对于更复杂的场景，你可能需要一个能与 Pod Security Admission 轻松组合的第三方方案。

![取舍的核心：PSP 用可定制的策略对象换取灵活性，PSA 用命名空间级的三档标准换取可落地性。](/images/posts/kubernetes/448-podsecuritypolicy-the-historical-context/02-psp-vs-psa.svg)

## 下一步

关于 SIG Auth 在 PodSecurityPolicy 移除与 Pod Security 准入创建上的流程细节，[KubeCon NA 2019 的 SIG Auth 进展分享](https://www.youtube.com/watch?v=SFtHRmPuhEw)与 KubeCon NA 2021 的 [PodSecurityPolicy Replacement: Past, Present, and Future](https://www.youtube.com/watch?v=HsRRmlTJpls) 演讲录像都可以访问。

特别是关于 PSP 移除的部分，[PodSecurityPolicy 弃用：过去、现在与未来](https://kubernetes.io/blog/2021/04/06/podsecuritypolicy-deprecation-past-present-and-future/)这篇博客文章仍然准确有效。

至于新的 Pod Security 准入，[相关文档已经可用](https://kubernetes.io/docs/concepts/security/pod-security-admission/)。此外，博客文章 [Kubernetes 1.23：Pod Security 进入 Beta](https://kubernetes.io/blog/2021/12/09/pod-security-admission-beta/) 以及 KubeCon EU 2022 的演讲 [The Hitchhiker's Guide to Pod Security](https://www.youtube.com/watch?v=gcz5VsvOYmI) 提供了很好的上手教程。

---

## 总结

- **PSP 是"外来设计"的移植**：它照搬自 OpenShift 的 SCC，进入上游时已是裁剪版，因此带着一套为 OpenShift 场景形成的假设，和 Kubernetes 自身的 RBAC 模型并没有真正磨合好。
- **它失败在"授权"而不是"检查"**：单个 Pod 字段的校验逻辑本身并不复杂，复杂度来自"谁能用哪条策略"这一层——`use` 动词把策略对象和身份解耦，导致放行原因难以追溯，也让最小权限变得难以表达。
- **fail-closed 是落地失败的加速器**：没有策略就全拒，等于强制一次性把所有工作负载的策略补齐，中间没有任何"先观察再收紧"的空间；这是它无法默认启用、测试覆盖不足、跨特性兼容性差的共同根源。
- **PSA 换了抽象层级**：不是继续修补单个策略对象，而是把"安全档位"标准化为三档、把绑定粒度上移到命名空间，用 `enforce` / `audit` / `warn` 三种模式解决了 PSP 没有审计期的问题。
- **代价是灵活性**：PSP 那种逐字段定制在 PSA 里没有了，复杂场景（例如按用户区别对待、字段级白名单）需要叠加第三方准入控制器。
- 一句话：PSP 的故事说明，一个安全机制能不能被用起来，取决于它是否允许"渐进收紧"——这比它能表达多少条规则更重要。
