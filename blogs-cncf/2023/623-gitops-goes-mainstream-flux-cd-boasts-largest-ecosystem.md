# GitOps 走向主流：Flux CD 拥有最大的生态

> 原文标题：GitOps goes mainstream – Flux CD boasts largest ecosystem
> 原文链接：https://www.cncf.io/blog/2023/12/01/gitops-goes-mainstream-flux-cd-boasts-largest-ecosystem/
> 发布日期：2023-12-01
> 原文作者：Alexis Richardson

---

## 核心要点

- **100% 的 CNCF GitOps 微调查受访者计划在 6 个月到 2 年内采用 GitOps**，其中三分之二计划在一年内完成——这是 2023 年最强的一份采用率信号。
- **已有 60% 的受访者把 GitOps 认真用了超过一年**，31% 是在过去 12 个月内才用它来运维云原生应用与 Kubernetes 环境。
- **Flux CD 的生态不只是 Flux 本身**：它由三部分相加而成——Flux CD、把 Flux 嵌进自身的工具（GitLab、AKS/Azure Arc、Tanzu、EKS Anywhere），以及周边扩展（Helm Operator、Terraform-Flux 等）。
- **把嵌入式用户与生态 operator 计入后，榜单会发生「戏剧性变化」**：单看微调查自报数据，前三名是 Argo CD、Terraform、Flux CD。
- **Backstage 插件是 Flux 生态扩张的新方向**：Flux CD plugin for Backstage 是 Backstage Marketplace 的首发合作方之一。
- **Weaveworks 在 KubeCon 上获得 CNCF「Small but Mighty」社区奖**，表彰其在社区中的影响力。

## 导读

CNCF 的 GitOps 微调查在 2023 年底放出了一个罕见的数字：100% 的受访者都表示要在 6 个月到 2 年内转向 GitOps，其中三分之二在一年之内。这篇文章出自 Weaveworks 的 Alexis Richardson 之手，除了转述调查结论，更重要的动作是提出一种统计口径——把「嵌入了 Flux 的工具」与「围绕 Flux 的生态 operator」都算进 Flux 的版图，于是 Flux 就成了 GitOps 领域最大的生态。读的时候值得留意：这个结论成立与否，取决于你认可哪种计数方式；但它确实揭示了 GitOps 的一个结构性事实，即许多人在用 Flux 而并不自知。

---

哇！CNCF 的 GitOps [微调查](https://www.cncf.io/blog/2023/11/07/cncf-gitops-microsurvey-learning-on-the-job-as-gitops-goes-mainstream/)结果发布了，高达 100% 的受访者表示他们将在未来 6 个月到 2 年内采纳这套方法论——其中三分之二会在一年内完成。自从我们提出 GitOps 这个词（[完整故事](https://www.weave.works/blog/the-history-of-gitops)）以来，这是巨大的进展，也标志着云原生应用范式的深刻转变。一种新的开发者平台文化正在形成：每一位开发者都会被 AI 与 GitOps 赋能，交付自动化运维与合规。不再有易出错的流水线和手工操作。对大多数愿意做出改变的组织来说，这个未来并不遥远。

多年来，[Flux CD](https://www.weave.works/technologies/what-is-flux-cd/) 与 ArgoCD 一直是 GitOps 的引领者，毫无疑问是今天最流行的两个工具。二者有一个重要差别，那就是围绕 Flux CD 生长出来的生态——按集成数量衡量，它是当今 GitOps 最大的生态。下面展示了其中一部分。

## Flux CD 生态 = Flux CD + 嵌入式用户 + 扩展

Flux CD 另一个很有意思的地方是，人们可能在不知情的情况下就在用它，因为它被嵌在其他工具里。GitLab 已经把 Flux 集成为[标准内置的 GitOps 工具](https://about.gitlab.com/blog/2023/02/08/why-did-we-choose-to-integrate-fluxcd-with-gitlab/)，[AKS 与 Azure Arc](https://learn.microsoft.com/en-us/azure/azure-arc/kubernetes/conceptual-gitops-flux2)、Tanzu 和 [EKS Anywhere](https://anywhere.eks.amazonaws.com/docs/clustermgmt/cluster-flux/) 同样如此。

而这只是开始。Flux CD 还提供对 Terraform、OCI、cosign、Helm、Kubernetes CAPI（weave）、OPA、Kyverno、OCM、Pulumi、Crossplane 的集成，当然也集成 Argo CD（如果你不知道，可以看看我们的 [Flamingo 项目](https://www.weave.works/blog/flamingo-expand-argo-cd-with-flux)）！

举一个例子：我们最新的集成 [Flux CD plugin for Backstage](https://www.weave.works/blog/weaveworks-gitops-automation-backstage-marketplace)，它是新发布的 Backstage Marketplace 的首发合作方之一。它通过 GitOps 自动化提升开发者体验：理解与查看 Flux CD 资源、增强部署可见性、为应用团队和平台团队简化 DevOps 体验，都是它带来的收益。我们预计 Backstage 社区会在接下来几个月里快速采纳它。

> 💡 **译注**：「嵌入」这个说法的分量在于它改变了统计单位。直接使用是按「装了 Flux 的集群」计数，嵌入则是按「装了 GitLab / AKS / EKS Anywhere 的集群」计数——后者的安装量远大于前者，但用户在做技术选型时并不知道自己在用 Flux。所以这个口径既真实（代码确实是 Flux 在跑）又容易误导（它不等于用户主动选择了 Flux）。

下面把数据拆开看：

在 CNCF 微调查的受访者中，浮现出三个热门选择：Argo CD、Terraform 和 Flux CD。

但是，第一，如果我们把嵌入了 Flux CD 的工具也计入 Flux 的数据；第二，如果我们再把 Helm Operator、Terraform-Flux 这类 Flux 生态 operator（图中红色部分）汇总进来，就会看到一个戏剧性的变化：

这张图的关键在于「什么算进 Flux」，把它摊开就更清楚了：

{{< figure src="/images/posts/cncf/623-gitops-goes-mainstream-flux-cd-boasts-largest-ecosystem/01-flux-ecosystem.svg"
    caption="Flux 生态的三种计入方式：自报直接使用、被其他平台嵌入（用户并不自知）、以及生态 operator 与扩展。口径不同，排名会变；这也是「最大生态」这一说法需要附加说明的原因。" >}}

要说清楚：这只是一个样本。更大的图景是——GitOps 已经成为主流！

## Weaveworks 的社区贡献获得新的 CNCF 奖项

本周在 KubeCon 上，Weaveworks 在 CNCF 中的领导力得到了「[Small but Mighty](https://www.cncf.io/announcements/2023/11/08/cloud-native-computing-foundation-announces-2023-community-awards-winners/)」奖的认可。这个奖项表彰社区中影响力最大的组织。CNCF 由数十万个人与组织构成，每一个都在提供有价值的贡献，而这个奖颁发给那个「以小博大一鸣惊人」的组织。

## 结论——GitOps 就是 2023 年的主流标准

CNCF 的微调查确认了：

- 100% 的受访者将在 6 个月到 2 年内采纳 GitOps
- 60% 的人已经认真使用 GitOps 超过一年
- 31% 的人是在过去 12 个月内开始用 GitOps 运维云原生应用与 Kubernetes 环境

作为 GitOps 的引领者，Weaveworks 提供完整的一套工具，从支撑小规模应用一直到车队规模（fleet scale）的平台交付。[Weave GitOps Assured](https://www.weave.works/product/gitops/) 通过一份全面的订阅为你保障 Kubernetes workload，其中包含 Flux CD、[Flagger](https://www.weave.works/technologies/flagger/)、Terraform controllers、策略 agent，以及各种插件。它是开源与社区驱动的创新，同企业级支持与 SLA 之间的完美平衡。

我们的[企业版订阅](https://www.weave.works/product/gitops-enterprise/)以全[自动化交付流水线](https://www.weave.works/blog/weave-gitops-pipelines)、自助式工作流模板和安全优先的设计，加速应用团队与平台团队。当然，我们支持多云、混合云和边缘——这也正是今天组织采纳 GitOps 的主要理由。

如果你有兴趣使用 Flux CD、了解我们的商业产品，或者你已经是 Flux CD 用户、希望得到一个深度参与其开发的团队的支持，[今天就联系我们](http://www.weave.works/contact)。

---

## 总结

- **采用率数字要先看清分母**。「100% 将采纳 GitOps」是微调查受访者的自报结果，样本本身已经偏向 GitOps 关注者，它证明的是趋势方向，而不是全市场渗透率。
- **「最大生态」取决于计数口径**。直接使用 Flux、通过 GitLab/AKS/Tanzu/EKS Anywhere 间接使用、以及使用 Helm Operator 这类生态组件，是三类不同的事实；把它们相加才能得出作者想要的排名。
- **被嵌入是一种更强的分发方式**。用户不需要知道 Flux 是什么就能用上它，这让 Flux 的装机量能随着平台方的增长而增长，但这种优势也更难被直接度量。
- **GitOps 的主流化有可验证的结构性指标**：60% 用满一年、31% 是近 12 个月新增，说明它已经从早期尝鲜进入稳定扩展阶段。
- **注意文章的商业立场**。作者来自 Weaveworks（Flux 的原始开发方），文末即为产品推广；引用其结论时应同时查看 CNCF 原始调查报告，避免把厂商叙事当成中立统计。
