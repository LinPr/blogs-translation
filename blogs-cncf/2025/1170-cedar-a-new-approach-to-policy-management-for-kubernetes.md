# Cedar：Kubernetes 策略管理的一种新思路

> 原文标题：Cedar: A new approach to policy management for Kubernetes
> 原文链接：https://www.cncf.io/blog/2025/03/28/cedar-a-new-approach-to-policy-management-for-kubernetes/
> 发布日期：2025-03-28
> 原文作者：Micah Hausler（AWS 首席工程师）

---

## 核心要点

- Cedar 是一个开源策略语言与求值引擎，同时覆盖**授权（authorization）与准入（admission）**两类控制，替代过去要分别维护的多套策略体系。
- 统一的核心收益是消除认知开销：策略作者不用在 RBAC、准入 webhook、其他安全工具之间来回切换语言与框架，从而减少策略缝隙带来的安全盲区。
- Cedar 补上了 Kubernetes RBAC 的三处硬限制：只允许不拒绝、不支持属性与条件、不支持 glob 匹配选择。
- 落地形态是**可插拔的授权 + 准入校验 webhook**，策略本身以 CRD 形式存在集群里，因此策略也能像 Kubernetes 资源一样被版本化管理。
- 提供 RBAC 转换器，组织可以渐进式迁移，不必一次性推翻现有安全姿态。
- 两类 RBAC 做不到的典型场景：把「标签必须存在」和「创建 pod 的权限」写在同一份策略里；允许安全/可观测性 pod 只操作**同节点**上的其他 pod。

## 导读

Kubernetes 的策略控制长期是分裂的：授权看 RBAC，准入看 webhook，额外的安全要求又是另一套工具，每种都有自己的语言和心智模型。这篇文章介绍 AWS 开源的 Cedar 如何把这几层收进同一门策略语言——Cedar 既描述「谁能做什么」，也描述「什么东西能被创建」，两者写在同一种可读又可静态分析的语法里。文章先给出 Cedar 的语言特性与它在 Kubernetes 里的接入方式（授权 + 准入 webhook），再列出六项关键能力（标签与属性规则、CRD 存储策略、RBAC 转换器、impersonation 支持、自动 schema 生成、统一管理），最后用两个具体场景说明 RBAC 为什么做不到、Cedar 为什么能。适合正在被多套策略体系拖累的平台团队阅读。

---

组织在云原生环境里管理访问控制与授权时面临的挑战正变得越来越复杂。例如，正在扩张 Kubernetes 部署的组织，需要在安全要求、运维灵活性与策略可管理性之间取得平衡。[Cedar](https://docs.aws.amazon.com/prescriptive-guidance/latest/saas-multitenant-api-access-authorization/cedar.html) 是一个开源策略语言与求值引擎，为应对这些挑战提供了一个新视角。

**Cedar 是什么？**

Cedar 是一门为现代授权需求设计的策略语言。尽管传统的[基于角色的访问控制](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)（RBAC）是许多组织与应用的基础，Cedar 超越了简单的角色分配，提供更细致、更强大的策略控制。

Cedar 既可被人阅读，也可被机器分析。它的策略结构支持快速检索、有界延迟的实时求值，并适合大规模部署。自动化推理工具可以用 Cedar 来分析和优化策略，帮助管理员证明其安全模型的行为符合预期。

**面向 Kubernetes 的 Cedar：弥合缝隙**

传统上，Kubernetes 管理员不得不为不同类型的控制维护不同的策略框架与工具——一套用于授权，另一套用于准入控制，可能还有别的用于额外的安全需求。还有许多其他挑战源自 Kubernetes RBAC 自身的限制：RBAC 只允许（allow-only），不支持拒绝；不支持基于属性的访问或条件；也不支持任何形式的 glob 匹配来做选择。

Cedar 与 Kubernetes 的集成克服了这些挑战。管理员可以使用同一门语言、同一个框架同时编写授权策略与准入策略。这显著降低了认知开销，也降低了因管理多套策略系统而出现安全缝隙的风险。此外，Cedar 支持丰富的条件运算符，允许对特定资源做细粒度授权。

面向 Kubernetes 的 Cedar 通过组合**可插拔的授权 webhook 与准入校验 webhook**，在集群内强制执行访问控制。

如下图所示，Cedar 可以校验 Kubernetes API 的多个扩展点；而在传统做法里，授权与准入校验各自使用不同的策略格式来实现 Kubernetes 中的访问控制。

{{< figure src="/images/posts/cncf/1170-cedar-a-new-approach-to-policy-management-for-kubernetes/01-cedar-vs-rbac.svg"
    caption="左：传统做法里 RBAC 管授权、webhook 管准入，两套格式两处求值；右：Cedar 让授权与准入两个 webhook 复用同一引擎，策略本身以 CRD 存在集群内。" >}}

> 💡 **译注**：理解 Cedar 价值的关键是看清 Kubernetes 里「策略」其实是两个不同时刻的判断。授权发生在请求被 API server 受理之前，回答「这个身份能不能做这件事」；准入发生在对象即将落盘之前，回答「这个对象长这个样子行不行」。过去两者的表达力天然不同（RBAC 只有角色绑定，准入 webhook 却能读完整对象），于是同一个业务规则被拆成两处、两种语言、两个团队维护——安全缝隙就是这么产生的。Cedar 的做法是把两者都归约成「对请求/对象的属性判断」，于是「能创建 pod」和「pod 必须有 owner 标签」可以写进同一份策略。代价是求值必须快：Cedar 强调有界延迟的实时求值，因为它在请求路径上同步执行。

**Cedar for Kubernetes 的关键特性与收益**

Cedar for Kubernetes 提供以下关键特性与收益：

- 基于标签的访问控制与基于属性的规则，让策略作者能够构造出在 Kubernetes 集群中强制新边界的策略。
- 自定义资源定义（CRD），用于把 Cedar 策略直接存放在 Kubernetes 集群中。用户可以用 CRD 把权限定义为集群里的 Kubernetes 资源。
- 通过转换器与现有 RBAC 配置兼容。用户可以轻松迁移并定制既有策略，无需手工操作。
- 支持 Kubernetes impersonation 授权，使用户能够轻松编写正确的 impersonation 策略。
- 为 Kubernetes 内置类型与 CRD 自动生成 schema，从而可以校验用户编写的策略是否正确。
- 授权与准入控制的统一策略管理，降低策略作者的认知负担。

Cedar for Kubernetes 的突出之处在于，它能在提供精细策略控制的同时保持与现有 RBAC 配置的兼容。这意味着组织可以渐进式采用 Cedar，而不破坏当前的安全姿态。

**真实场景**

考虑一个常见场景：确保 Kubernetes 集群中所有 pod 都设置了 billing 与 owner 标签。用传统策略框架，这可能需要用不同的工具和语言分别实现。用 Cedar，管理员可以在同一份策略文件里同时表达「列出与创建 pod 的权限」和「对标签的要求」，从而更容易审查与维护安全控制。

另一个常见的授权需求是：让一个安全或可观测性 pod 具备列出或修改**与它自己处于同一节点**的其他 pod 的能力。今天的 Kubernetes RBAC 做不到这一点，运维人员往往只能给应用授予超出所需的权限，其中包括能影响其他节点上 pod 的权限。Cedar 让表达这类基于属性的访问变得简单而简洁，使管理员能够强制实施严格受限的最小权限。

**展望**

云原生生态持续演进，安全与策略管理的方法也必须随之调整。Cedar 代表了这一演进中的一步，提供了一种新的策略管理方法，它与云原生所强调的可扩展性与自动化原则高度契合。

有兴趣在 Kubernetes 中探索 Cedar 的组织，可以先在开发环境中使用 [kind](https://kind.sigs.k8s.io/) 之类的工具起步。[Cedar for Kubernetes 项目](https://github.com/awslabs/cedar-access-control-for-k8s)是开源的，欢迎社区参与。这意味着你可以免费试用 Cedar，且不依赖任何云服务。

**结论**

随着 Kubernetes 部署复杂度上升，对更精细却又更可管理的策略控制的需求日益重要。Cedar 的策略管理方法——把人类可读的策略与可被机器分析的能力结合起来——为云原生安全的未来指出了一个有前景的方向。

Cedar for Kubernetes 的集成把授权与准入控制统一到一门策略语言之下，回应了 Kubernetes 安全管理中的一项需求。尽管这一集成仍在成熟过程中，Cedar 关于统一、可分析、可扩展的核心原则，与现代云原生部署所面临的挑战高度契合。

对于希望演进其 Kubernetes 安全策略的组织，Cedar 提供了一条通往精细、可维护、可验证的策略管理的路径。随着 Cedar for Kubernetes 项目继续发展并收集社区反馈，它有可能显著改善我们在云原生环境中处理授权与策略管理的方式。

想进一步了解 Cedar for Kubernetes、在本地试用或参与贡献，请见 [Cedar for Kubernetes GitHub 仓库](https://github.com/awslabs/cedar-access-control-for-k8s)。

如果你要参加 [KubeCon + CloudNativeCon Europe 2025](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/register/)，欢迎到 AWS 展台 **S300** 与我们见面，观看 AWS 开源项目的演示。

## 总结

- **统一是核心卖点**：授权与准入共用一门语言、一份策略文件，把「两套体系各自漏一点」的缝隙收敛到一处。
- **补的是 RBAC 的表达力缺口**：allow-only、无属性条件、无 glob 这三项限制决定了 RBAC 无法表达最小权限，Cedar 用条件运算符与属性规则补上。
- **渐进式落地路径明确**：RBAC 转换器 + CRD 存策略 + 自动 schema 校验，意味着可以从现有配置生成起点，再逐步替换。
- **架构上是 webhook，不是替代 API server**：可插拔的授权与准入 webhook 决定了它继承了 webhook 的可用性要求——策略求值必须低延迟且有界。
- **两个场景最能说明差异**：标签与权限同文件表达、按「同节点」这类属性限定权限范围，都是 RBAC 结构性做不到的事。
- **仍在成熟期**：原文自己承认集成尚需完善，适合先在 kind 环境里验证再上生产。
