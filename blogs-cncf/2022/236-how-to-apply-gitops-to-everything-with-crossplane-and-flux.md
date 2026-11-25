# 如何用 Crossplane 和 Flux 把 GitOps 应用到一切

> 原文标题：How to apply GitOps to everything with Crossplane and Flux
> 原文链接：https://www.cncf.io/blog/2022/07/26/how-to-apply-gitops-to-everything-with-crossplane-and-flux/
> 发布日期：2022-07-26

---

## 核心要点

- GitOps 的本质是「持续把 Git 里的期望状态对齐到实际状态」，但它长期被窄化成「只部署集群里的应用」，而 Kubernetes 的可扩展性让这套循环完全可以覆盖基础设施、数据库、甚至别的集群。
- Crossplane 是 CNCF 孵化项目，把基础设施表达成 YAML，通过 Kubernetes API 声明式地创建和持续调和，例如 GCP、AWS、Azure 上的资源。
- 复合资源定义（Composite Resource Definition，XRD）是关键抽象：一份 `ClusterClaim` 就能组合出 Kubernetes 集群、节点组、角色与角色绑定等一堆托管资源。
- 一次 git push 即可完整创建 EKS 集群（含 VPC、internet gateway、角色、角色策略绑定以及额外 manifest），无需任何手工步骤。
- 关键粘合点是 Crossplane 会把新集群的 kubeconfig 写成 Secret，Flux 的 Kustomization 通过 `spec.kubeconfig.secretRef` 引用它，从而在不直连目标集群的情况下把应用部署过去。
- 结论：管理集群（management cluster）自身可以只用 manifest 描述，成为一台「生产集群的集群」——Flux 负责同步，Crossplane 负责造资源。

## 导读

这篇是 GitOps Days 2022 一场演讲的整理稿，作者复述了 Upbound 的 Viktor Farcic 的演示：把 GitOps 的边界从「应用」推到「一切」。文章先重新定义 GitOps 的循环，再说明为什么 Kubernetes 的 CRD + Operator 机制足以充当「任意资源」的中间层，最后用 Crossplane + Flux 的组合把一家云上的 EKS 集群连同 VPC、网络、IAM 和应用一次 push 建成。读完你能拿到三样东西：一张「谁负责哪一段」的组件分工图、`ClusterClaim` 与 `kubeconfig` Secret 的衔接方式，以及判断自己的场景要不要上这套组合的依据。

---

在 [GitOps Days 2022](http://gitopsdays) 上，[Upbound](https://www.upbound.io/) 的 Developer Advocate [Viktor Farcic](http://twitter.com/vfarcic) 做了题为 [**Applying GitOps to Everything with Crossplane and Flux**](https://youtu.be/TKYSAp2T2Qg) 的分享。在这场演讲里，Viktor 展示了如何利用 [Crossplane](https://crossplane.io/) 和 [Flux](http://fluxcd.io) 的可扩展性，把 GitOps 不只用在 Kubernetes 里跑的应用上，而是用在一切东西上——基础设施、服务、跑在任何地方的应用等等。

## GitOps

在演讲的第一部分，Viktor 快速过了一遍 GitOps 是什么：持续把存放在 Git 里的期望状态（desired state）调和成实际状态（actual state）。他提出了一个重要问题：「为什么只限于应用？」GitOps 目前主要被用来管理、部署集群上的应用，但它能做的远不止这些。

Kubernetes 资源大多在描述你想要的某种状态。例如 Deployment 描述你想要的容器实例数量。Deployment 控制器接手被 apply 的资源，然后把它们创建出来。而实际状态是跑在容器里的应用。

但状态不必局限于集群内的应用。实际状态可以是 Kubernetes 之外的东西，此时 Kubernetes 只充当期望状态与实际状态之间的中介——它可以是服务、数据库、Kubernetes 集群等等。因为 Kubernetes 是可扩展的，你可以编写 Operator 和自定义资源，去创建 Kubernetes 之外的东西。你需要的只是 CRD，以及响应这些 CRD 并创建真实资源的 Operator。Flux 同步自定义资源，控制器接手并确保「定义的东西」和「创建出来的东西」一致。GitOps 真的可以应用到任何对象上。

## Crossplane

Crossplane 就在这里登场。Crossplane 是 CNCF 下的孵化（Incubating）项目，让你用 YAML 定义基础设施。它允许你通过 Kubernetes API 来供给和管理基础设施。你的基础设施是声明式管理的：你说出想要什么，Crossplane 把它创建出来。当然，它还自带 Kubernetes 持续调和循环的额外好处——你的资源不是只创建一次，控制器会持续检查它是否仍是你定义的样子。Crossplane 可以为不同 provider（如 GCP、AWS、Azure）打包控制器 + 自定义资源。它有一个叫复合资源定义（composite resource definition）的组件，可以成为 Crossplane 将为你创建的其他托管资源的抽象。在 Farcic 的演示里，他有一个 `ClusterClaim` 复合资源，由 Kubernetes 集群、节点组、角色和角色绑定等其他资源组合而成。你只需要定义 cluster claim，Crossplane 就会创建它下面所有的托管资源。此外，用 Crossplane 你还可以编写自己的 provider，在外部服务上创建资源。

> *"让我展示一下我怎么用 Flux 管理绝对的一切"*
>
> *Viktor Farcic*

## Flux + Crossplane

只需一次 git push，Farcic 就能创建一个 EKS 集群，完整包含 VPC、internet gateway、角色、角色策略绑定以及额外的 Kubernetes manifest。他创建一个 `ClusterClaim` 复合资源定义并推到 git。Flux 把 manifest 从 git 同步进集群，Crossplane 接手并创建所有需要的资源。它还会创建一个 Secret，里面装着新建 EKS 集群的 kubeconfig。通过在 Flux Kustomization 的 `spec.Kubeconfig.SecretRef` 字段里引用这个 Secret，他就能把应用部署进那个新集群，而完全不必连上去。他定义应用的 YAML 并推到 git，Flux 接手，在集群上把应用创建出来。

下图是整个链路的组件分工：

{{< figure src="/images/posts/cncf/236-how-to-apply-gitops-to-everything-with-crossplane-and-flux/01-gitops-chain.svg"
    caption="Flux 只负责「把 git 里的东西搬进集群」，Crossplane 的 provider 负责「把 YAML 变成真实云资源」，两者之间唯一的交接物是一份写进 Secret 的 kubeconfig。" >}}

Flux 只做两件事：把 git 里的 manifest 同步进管理集群，以及按 `secretRef` 把应用投递到目标集群；真正的资源创建完全由 Crossplane 的 provider 完成，两者通过 Kubernetes API 与 Secret 解耦。

把 Flux 的 GitOps 能力和 Crossplane 的基础设施供给能力组合起来，你就能造出理想的管理集群：它创建别的集群，并且只需往 git 推 manifest，就能把应用部署到那些集群上。他说「管理一切」并不是在吹牛。

如果你想完整看 Viktor 的演讲，可以在这里观看：

**下一步**

看看 Crossplane 的[官网](https://crossplane.io/)和文档，或者[在 GitHub 上开始](https://github.com/crossplane/crossplane)。如果有问题或需要帮助，[加入 Crossplane Slack 频道](https://slack.crossplane.io/)。想了解更多 Flux，访问 [fluxcd.io](https://fluxcd.io/)，看看 [Flux 文档](https://fluxcd.io/docs/get-started/)或 [GitHub](https://github.com/fluxcd/flux2)，也欢迎在 [CNCF Slack](http://cloud-native.slack.com) 的 [#flux](https://cloud-native.slack.com/archives/CLAJ40HV3) 频道提问（[在这里获取邀请](https://communityinviter.com/apps/cloud-native/cncf)）。

错过了 [GitOps Days](http://gitopsdays.com) 大会？没关系，所有场次都可以在 [GitOps Days 2022 播放列表](https://youtube.com/playlist?list=PL9lTuCFNLaD0NVkR17tno4X6BkxsbZZfr)点播。

> 💡 **译注**：这套方案之所以成立，不是因为 Crossplane 比 Terraform 更强，而是因为它把「基础设施」也变成了 Kubernetes API 里的对象。一旦基础设施是对象，Flux 那种「持续比对 Git 与集群」的循环就顺带覆盖了它；反之，如果基础设施只存在于 Terraform state 里，GitOps 的调和循环就够不到它，得再加一层 `terraform apply` 的触发器。代价是管理集群成了单点：它挂了，下游所有集群的期望状态就没人继续推进（但已创建的资源不会消失）。

## 总结

- **GitOps 的边界由「中间层能表示什么」决定**：Kubernetes 用 CRD + Operator 把外部资源纳进来，于是同一套调和循环可以管集群、数据库、云网络。
- **分工清晰**：Flux 管同步与投递，Crossplane 管资源创建与持续调和，两者通过 API 和 Secret 解耦，不互相依赖实现细节。
- **抽象层级用 XRD 控制**：终端用户只写 `ClusterClaim`，底层几十个托管资源由组合定义展开，这对平台团队减少认知负担很关键。
- **`kubeconfig` Secret 是跨集群投递的关键**：有了 `spec.kubeconfig.secretRef`，管理集群不需要持有目标集群的直连配置，也不需要人工搬运凭证。
- **适用边界**：适合「集群数量多、创建频率高、需要回收」的平台化场景；如果只是维护一两个手工搭起来的集群，引入 Crossplane 的复杂度大概率收不回来。
- **容易踩的坑**：把密钥类资源（kubeconfig、云凭证）也直接明文写进 Git；以及忘了 Crossplane 的调和是持续的，手工改动被创建出来的云资源会被改回去。
