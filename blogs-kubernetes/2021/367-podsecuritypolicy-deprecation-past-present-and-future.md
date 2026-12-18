# PodSecurityPolicy 弃用：过去、现在与未来

> 原文标题：PodSecurityPolicy Deprecation: Past, Present, and Future
> 原文链接：https://kubernetes.io/blog/2021/04/06/podsecuritypolicy-deprecation-past-present-and-future/
> 发布日期：2021-04-06
> 原文作者：Tabitha Sable（Kubernetes SIG Security）

---

## 核心要点

- Kubernetes 1.21 把 PodSecurityPolicy（PSP）标记为弃用，但它在这之后仍会完整可用若干个版本；官方计划在 **1.25** 才真正移除。
- 从弃用到移除至少留出一年，而 PSP 彻底退出所有受支持的 Kubernetes 版本接近两年——弃用只是倒计时的开始。
- PSP 是**内置准入控制器**，约束的是 Pod `securityContext` 里「允许填什么值」；它和 Pod 的 `securityContext` 字段本身是两件事，弃用 PSP 不影响后者。
- 根因在 RBAC：RBAC 只判断「这个身份能否对这个资源做这个动作」，完全不看资源里写了什么，于是「能创建 Pod」默认就等于「能拿到节点 root」。
- 放弃 PSP 的真实原因是可用性设计缺陷：绑定关系难以审计、容易意外放权、没有 dry-run / 审计模式，所以它永远不可能默认开启。
- 替代品 PSP Replacement Policy（KEP 2579）目标是 1.22 Alpha；官方建议用 Pod Security Standards 的 Restricted / Baseline / Privileged 三档来近似它的能力。原文后续更新确认 v1.25 已移除 PSP。

## 导读

PSP 是 Kubernetes 里被误解最深的一块：很多人以为它会像 Pod 的 `securityContext` 那样直接设置安全参数，实际上它只是一道「允许你填什么」的闸门。这篇文章从弃用政策讲起，先解释「弃用」在 Kubernetes 里的确切含义，再拆开 RBAC 与准入控制的分工，说明 PSP 当初为什么必需；然后坦白它在易用性上的硬伤，最后给出替代方案的设计取向与按现状分类的迁移建议。如果你手上还有 PSP，读完能判断自己属于「可以平滑迁移」还是「该去看 Kyverno / OPA Gatekeeper」。

---

**更新：** *Kubernetes v1.25 发布后，PodSecurityPolicy 已被移除。关于 PSP 移除的更多信息，请参阅 [Kubernetes 1.25 发行说明](https://kubernetes.io/blog/2022/08/23/kubernetes-v1-25-release/#pod-security-changes)。*

本周晚些时候发布的 Kubernetes 1.21 将弃用 PodSecurityPolicy（PSP）。这标志着走向移除的倒计时开始，但其他一切都没有改变。在彻底移除之前，PodSecurityPolicy 还会在若干个版本里保持完整功能。与此同时，我们正在开发 PSP 的替代品，它要能更轻松、更可持续地覆盖关键用例。

什么是 Pod Security Policy？我们当初为什么需要它？它为什么要退场，之后又会是什么？这会影响你吗？在准备告别 PSP 的时候，这些问题都会浮上来，让我们一条条走一遍。先从 Kubernetes 里「移除一个功能」这件事本身讲起。

## 在 Kubernetes 里，「弃用」意味着什么？

每当 Kubernetes 的某个功能要退场，我们的[弃用政策](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)就是行动指南。功能先被标记为弃用，等过了足够长的时间，才能最终被移除。

Kubernetes 1.21 启动了 PodSecurityPolicy 的弃用流程。与所有功能弃用一样，PodSecurityPolicy 在接下来的若干个版本里依然完整可用。目前的计划是在 1.25 版本中把 PSP 从 Kubernetes 移除。

在那之前，PSP 仍然是 PSP。至少有整整一年，最新的 Kubernetes 版本还支持 PSP；而距离 PSP 完全退出所有受支持的 Kubernetes 版本，则接近两年。

下图是这个倒计时的几个关键节点：

![从 1.3 引入到 1.21 标记弃用，再到计划中的 1.25 移除：弃用只改变「它还能待多久」，不改变「它现在能不能用」。](/images/posts/kubernetes/367-podsecuritypolicy-deprecation-past-present-and-future/02-timeline.svg)

> 💡 **译注**：为什么「弃用」和「移除」要隔这么久？因为 Kubernetes 的兼容性承诺是按版本算的：被弃用的 API 或功能必须在一段足够长的窗口内继续工作，让所有人有机会完成升级与迁移。这也解释了为什么 PSP 在 1.21 上一切照旧——真正会出问题的时间点是 1.25，而不是 1.21。

## 什么是 PodSecurityPolicy？

[PodSecurityPolicy](https://kubernetes.io/docs/concepts/security/pod-security-policy/)是一个内置的[准入控制器](https://kubernetes.io/blog/2019/03/21/a-guide-to-kubernetes-admission-controllers/)，允许集群管理员控制 Pod 规范中与安全相关的方面。

首先在集群中创建一个或多个 PodSecurityPolicy 资源，用来定义 Pod 必须满足的要求。然后创建 RBAC 规则，控制某个 Pod 适用哪一个 PodSecurityPolicy。如果 Pod 满足其 PSP 的要求，就会像平常一样被准入到集群中。在某些情况下，PSP 还可以修改 Pod 字段，实际上为这些字段创造了新的默认值。如果 Pod 不满足 PSP 的要求，它就会被拒绝，无法运行。

关于 PodSecurityPolicy 还有一件重要的事需要知道：它和 [PodSecurityContext](https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/pod-v1/#security-context)不是一回事。

PodSecurityContext 是 Pod 规范的一部分（每个容器还有对应的 `SecurityContext`），它是为 Pod 指定大量安全相关设置的一组字段。security context 告诉 kubelet 和容器运行时这个 Pod 实际应该怎么跑。相比之下，PodSecurityPolicy 只约束 security context 上允许设置的值，或者为这些值提供默认值。

PSP 的弃用不会以任何方式影响 PodSecurityContext。

## 我们当初为什么需要 PodSecurityPolicy？

在 Kubernetes 中，我们定义 Deployment、StatefulSet、Service 这类资源，它们代表着软件应用的构件。集群内部的各种控制器对这些资源做出反应，进一步创建 Kubernetes 资源，或配置某些软件、硬件来达成我们的目标。

在大多数 Kubernetes 集群里，RBAC（基于角色的访问控制）[规则](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#role-and-clusterrole)控制着对这些资源的访问。`list`、`get`、`create`、`edit`、`delete` 是 RBAC 关心的那类 API 操作，但 *RBAC 并不考虑被放入这些受控资源里的设置是什么*。举例来说，一个 Pod 可以是几乎任何东西：从简单的 Web 服务器，到提供底层节点全部访问权限和全部数据的特权命令行。对 RBAC 来说这些都一样：Pod 就是 Pod，就是 Pod。

要控制集群里定义的资源中允许出现哪些设置，你需要在 RBAC 之外再加上准入控制（Admission Control）。自 Kubernetes 1.3 起，PodSecurityPolicy 一直是针对安全相关 Pod 字段做这件事的内置方式。使用 PodSecurityPolicy，你无需部署额外的外部准入控制器，就能避免「创建 Pod」被自动解释成「拿到每个集群节点的 root」。

下图对比这两道闸门各自看什么：

![RBAC 决定「谁能对哪类资源做什么动作」，准入控制决定「这个对象的字段允许填成什么」；PSP 补的正是后者。](/images/posts/kubernetes/367-podsecuritypolicy-deprecation-past-present-and-future/01-rbac-vs-admission.svg)

## 为什么 PodSecurityPolicy 要退场？

在 PodSecurityPolicy 首次引入之后的这些年里，我们意识到 PSP 存在一些严重的可用性问题，而这些问题不做出破坏性变更就无法解决。

PSP 作用于 Pod 的方式，对几乎所有尝试使用它的人来说都令人困惑。很容易不小心授予超出预期的权限，也很难查清在某个具体场景下到底哪一个（或哪些）PSP 生效。「修改 Pod 默认值」这个特性很方便，但它只支持部分 Pod 设置，而且它何时生效、何时不生效，对你来说并不明显。没有「dry run」或审计模式，把 PSP 安全地改造到既有集群上并不现实，PSP 也永远不可能被默认启用。

关于这些以及其他 PSP 的困难，可以看 SIG Auth 在 KubeCon NA 2019 Maintainer Track 的分享视频：

今天，你的选择已经不止是部署 PSP 或者自己写一个自定义准入控制器。市面上有若干外部准入控制器，它们吸收了 PSP 的经验教训，提供了更好的用户体验。[K-Rail](https://github.com/cruise-automation/k-rail)、[Kyverno](https://github.com/kyverno/kyverno/) 和 [OPA/Gatekeeper](https://github.com/open-policy-agent/gatekeeper/) 都很有名，且各有拥趸。

尽管现在已有其他不错的选项，我们仍然相信「提供一个内置准入控制器作为选择」是有价值的。带着这个想法，我们转向构建下一代的方案，灵感正是来自 PSP 的经验教训。

## 接下来是什么？

Kubernetes SIG Security、SIG Auth 以及社区里来自不同背景的成员已经合作了数月，确保接下来的东西足够出色。我们提出的 Kubernetes 增强提案（[KEP 2579](https://github.com/kubernetes/enhancements/issues/2579)）和一个新功能的原型，目前暂定名为「PSP Replacement Policy」。我们的目标是在 Kubernetes 1.22 中发布 Alpha 版本。

PSP Replacement Policy 的出发点是：既然外部准入控制器生态已经很成熟，PSP 的替代品就不必满足所有人的所有需求。相比外部 webhook，内置准入控制器的关键优势在于部署与采纳的简单性，所以我们的重点是如何把这一优势用好用足。

PSP Replacement Policy 被设计成在实际可行的范围内尽量简单，同时保留足够的灵活性，使其在大规模生产环境中真正有用。它具备渐进上线的能力，以便改造既有集群；它的可配置程度足以让它最终能默认开启。它可以被部分或整体停用，从而与外部准入控制器共存，满足进阶场景。

## 这对你意味着什么？

这一切对你意味着什么，取决于你当前的 PSP 状况。如果你已经在用 PSP，还有充足的时间规划下一步。请阅读 PSP Replacement Policy 的 KEP，思考它对你们的用例适配得如何。

如果你大量利用了 PSP 的灵活性，有众多 PSP 和复杂的绑定规则，你大概会觉得 PSP Replacement Policy 的简洁性过于受限。用接下来的一年评估生态里其他的准入控制器选项吧。有一些资源可以帮你减轻迁移负担，例如 [Gatekeeper Policy Library](https://github.com/open-policy-agent/gatekeeper-library)。

如果你对 PSP 的使用相对简单，只有少数几条策略、直接绑定到各个命名空间里的 service account，你大概会发现 PSP Replacement Policy 与你的需求相当契合。把你的 PSP 与 Kubernetes 的 [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/)对照评估一下，感受一下哪些地方你能用上 Restricted、Baseline 和 Privileged 这几档策略。请关注或参与该 KEP 及其后续开发，并在 PSP Replacement Policy 的 Alpha 版本可用时试一试。

如果你才刚刚踏上 PSP 之旅，保持简单能省下大量时间与精力。今天你就可以用 Pod Security Standards 里的 PSP 来近似实现 PSP Replacement Policy 的功能。如果把 Baseline 或 Restricted 策略绑定到 `system:serviceaccounts` 组来设定集群默认值，然后按需在某些命名空间里[通过 ServiceAccount 绑定](https://kubernetes.io/docs/concepts/policy/pod-security-policy/#run-another-pod)提供更宽松的策略，你就能避开许多 PSP 的坑，并且能轻松迁移到 PSP Replacement Policy。如果你的需求远比这复杂，你的精力大概更适合投入到上面提到的那些功能更完整的外部准入控制器上。

我们致力于把 Kubernetes 做成我们能做的最好的容器编排工具，而有时这意味着必须移除历史悠久的特性，为更好的东西腾出空间。当这种情况发生时，Kubernetes 的弃用政策保证你有充足的时间规划下一步。就 PodSecurityPolicy 而言，已经有多条路径可满足不同层次的需求与用例。现在就开始为 PSP 的最终移除做规划吧，也请考虑为它的替代方案贡献力量！祝安全愉快！

**致谢：** 出色的软件离不开出色的团队。感谢每一位为 PSP 替代方案付出过努力的人，特别感谢（按字母序）Tim Allclair、Ian Coldwater 和 Jordan Liggitt。与你们共事非常愉快。

---

## 总结

- **弃用不是开关。** 1.21 只是把 PSP 标成 deprecated，功能和行为完全不变；真正的破坏点是 1.25 的移除，中间隔了 4 个次要版本，这就是留给你的迁移窗口。
- **别把 PSP 和 PodSecurityContext 搞混。** `securityContext` 是「Pod 实际怎么跑」的字段集合；PSP 是「这些字段允许填什么」的准入规则。后者被移除不影响前者。
- **PSP 的失败是产品设计而非机制错误。** 准入控制这一层是对的，错在 PSP 的绑定模型（PSP 与 Pod 的匹配靠 RBAC 隐式推导）、缺少 dry-run / audit、默认值修改只覆盖部分字段——这三点叠加，使它无法作为默认开启的安全基线。
- **替代方案换的是取舍方向。** PSP Replacement Policy 明确不追求覆盖一切，只求简单、可渐进上线、可默认开启、可与外部 webhook 共存；复杂策略留给 Kyverno、Gatekeeper、K-Rail 这类项目。
- **按复杂度分流。** 简单绑定到命名空间 service account 的用法可以平滑迁移到新机制；深度依赖多条 PSP 与复杂绑定的用法，应尽早评估外部准入控制器，并用 Gatekeeper Policy Library 这类现成资产降低迁移成本。
- 一句话概括：PSP 被放弃的理由不是它挡不住危险配置，而是没人能可靠地讲清楚它到底挡了什么。

