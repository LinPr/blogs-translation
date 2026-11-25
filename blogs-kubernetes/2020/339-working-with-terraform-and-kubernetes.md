# 用 Terraform 管理 Kubernetes 资源

> 原文标题：Working with Terraform and Kubernetes
> 原文链接：https://kubernetes.io/blog/2020/06/working-with-terraform-and-kubernetes/
> 发布日期：2020-06-29
> 原文作者：Philipp Strube (Kubestack)

---

## 核心要点

- Terraform 在 Kubernetes 场景下只解决「如何创建 API 资源」这一层，不负责创建集群本身；这一区分是全文的前提。
- 官方 `kubernetes` provider 最成熟，但它需要为每种资源手工翻译一份 Terraform schema，因此长期只覆盖有限的资源，且**无法支持 Custom Resource**。
- schema 翻译带来了边缘行为：`metadata` 在 Terraform 里是 list of map，取名字要写成 `kubernetes_secret.example.metadata.0.name`。
- 新推出的 `kubernetes-alpha` provider 改用动态资源类型加 server-side apply，理论上能覆盖全部 Kubernetes 资源，代价是官方明确只建议用于测试。
- `kustomize` provider 把每个资源当成一段 JSON 字符串处理，能承接 Kustomize build 的任意产物，但代价是这些资源难以和其他 Terraform 资源互相引用。
- 对已经投入 Terraform 的团队，plan/apply 生命周期最大的价值不是「声明式」，而是能**先审阅 diff 再落地**，并且可靠地清理从集群中消失的资源。

## 导读

Terraform 和 Kubernetes 的关系常被含糊地当成「基础设施即代码」，实际用起来，问题会落在很具体的一处：谁来为 Kubernetes 的每一种资源定义 Terraform 的 schema。这篇文章从 Kubestack 维护者的实践出发，把当时可选的三个 provider——官方、alpha、kustomize——放在同一张桌面上比较：它们各自怎么建模资源、能覆盖到什么范围、在什么场景下会卡住。作者并不推销某个方案，而是给出了一条清晰的判断线：要跨资源引用和完整生命周期就选官方，要覆盖任意资源就等 alpha 转正，已经用 Kustomize 的团队则可以用它替掉自动化脚本里的 `kubectl`。

---

维护 [Kubestack](https://www.kubestack.com/lp/terraform-gitops-framework) 这个面向 Kubernetes 的开源 [Terraform GitOps Framework](https://www.kubestack.com/lp/terraform-gitops-framework) 的过程中，我毫不意外地花了大量时间在 Terraform 和 Kubernetes 上。Kubestack 用 Terraform 来 provision AKS、EKS、GKE 这类托管 Kubernetes 服务，同时也把来自 Kustomize base 的集群服务纳入 GitOps 工作流。这里的「集群服务」指的是在部署应用负载之前，你的 Kubernetes 集群上所需要的一切。

Hashicorp 最近[宣布了 Terraform 与 Kubernetes 之间更好的集成](https://www.hashicorp.com/blog/deploy-any-resource-with-the-new-kubernetes-provider-for-hashicorp-terraform/)。我借这个机会概述一下：今天可以把 Terraform 用在 Kubernetes 的哪些地方，以及有哪些地方需要留心。

不过这篇文章只讨论用 Terraform 来 provision Kubernetes 的 **API 资源**，不涉及 provision Kubernetes 集群。

[Terraform](https://www.terraform.io/intro/index.html) 是一个流行的基础设施即代码方案，这里只做极简介绍。简而言之，Terraform 允许你用代码声明资源的期望状态，然后它会计算出并执行一个 plan，把基础设施从当前状态推进到期望状态。

为了支持不同的资源，Terraform 需要 provider 来对接相应的 API。所以，要创建 Kubernetes 资源，我们需要一个 Kubernetes provider。当时的选项有以下三个。

## Terraform `kubernetes` provider（官方）

首先是[官方 Kubernetes provider](https://github.com/hashicorp/terraform-provider-kubernetes)。这个 provider 无疑是三者中最成熟的。但它有一个很大的前提，很可能也正是「用 Terraform 维护 Kubernetes 资源」一直不流行的主要原因。

Terraform 要求每种资源都有一份 schema，这意味着维护者必须把每一种 Kubernetes 资源的 schema 翻译成 Terraform 的 schema。这是很大的工作量，也是长期以来受支持的资源相当有限的原因。虽然情况随时间有所改善，但依然没有做到全覆盖。特别是 [custom resource](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/) 根本无法用这种方式支持。

这种 schema 翻译还会导致一些需要留意的边缘行为。例如，Terraform schema 里的 `metadata` 是一个 list of map，所以你在 Terraform 里引用某个 Kubernetes 资源的 `metadata.name` 时必须写成：`kubernetes_secret.example.metadata.0.name`。

好处则在于，有了 Terraform schema，就意味着 Kubernetes 与其他 Terraform 资源之间可以完全集成。比如[这个例子](https://github.com/kbst/terraform-kubestack/blob/e5caa6d20926d546a045144ebe79c7cc8c0b4c8a/aws/_modules/eks/ingress.tf#L37)：用 Terraform 创建一个 `LoadBalancer` 类型的 Kubernetes Service，再把返回的 ELB hostname 写进 Route53 记录来配置 DNS。

用 Terraform 维护 Kubernetes 资源的最大收益，是把它接进 Terraform 的 plan/apply 生命周期。这样你可以在 apply 之前审阅将要发生的变化。另外，如果只用 `kubectl`，要把集群中已经不存在的资源清理掉并不简单，除非人工介入；而 Terraform 能可靠地完成这件事。

> 💡 **译注**：这里说的「清理」指的是 Terraform 的 state 与真实集群之间的对账。`kubectl apply` 只会把清单里存在的东西推到集群，却不知道「上一版清单里有、这一版已删掉」的对象需要删掉；Terraform 因为持有 state，可以在 plan 阶段就把「将销毁 N 个资源」显式列出来给你确认。这也是为什么很多团队即便觉得 HCL 别扭，仍然愿意用它管理集群级资源。

## Terraform `kubernetes-alpha` provider

其次是新的 [alpha 版 Kubernetes provider](https://github.com/hashicorp/terraform-provider-kubernetes-alpha)。作为对当前 Kubernetes provider 局限性的回应，Hashicorp 团队最近发布了新 provider 的 alpha 版本。

这个 provider 使用动态资源类型（dynamic resource types）和 server-side apply 来支持所有 Kubernetes 资源。我个人认为它有可能改变游戏规则——即便[在 HCL 里管理 Kubernetes 资源](https://github.com/hashicorp/terraform-provider-kubernetes-alpha#moving-from-yaml-to-hcl)依然不是所有人都愿意接受的方式。也许下面要讲的 Kustomize provider 能帮上忙。

唯一的缺点其实也很明确：官方明确不建议把它用于测试之外的任何用途。但测试的人越多，它就能越早达到可上生产的成熟度。所以我鼓励大家都试一试。

下图对比了三种 provider 的分工：

{{< figure src="/images/posts/kubernetes/339-working-with-terraform-and-kubernetes/01-providers.svg"
    caption="三个 provider 共用 Terraform 的 plan/apply 生命周期，但对 Kubernetes 资源的建模方式不同：静态 schema、动态类型 + server-side apply、把 build 结果当 JSON 串。" >}}

## Terraform `kustomize` provider

最后是 [`kustomize` provider](https://github.com/kbst/terraform-provider-kustomize)。Kustomize 提供的是一种用继承而非模板来做 Kubernetes 资源定制的办法。它被设计成把结果输出到 `stdout`，你再从那里用 `kubectl` 应用变更。这种做法意味着 `kubectl` 的那些边缘情况——不清理多余资源、不能修改不可变字段——仍然让全自动化很难做。

Kustomize 是处理定制化的一种流行方式，但我在寻找一种更可靠的自动化方式来应用变更。既然这恰好是 Terraform 擅长的事，Kustomize provider 就诞生了。

这里不展开细节，但从 Terraform 的视角看，这个 provider 把每一个 Kubernetes 资源都当成一段 JSON 字符串。这样它就能处理 Kustomize build 产生的任意 Kubernetes 资源。但它有一个很大的劣势：这些 Kubernetes 资源无法方便地与其他 Terraform 资源集成。回想一下上面那个 load balancer 的例子。

在底层，与新的 Kubernetes alpha provider 类似，Kustomize provider 也使用动态 Kubernetes client 和 server-side apply。往后我计划废弃 Kustomize provider 中与新的 Kubernetes provider 重叠的那部分，只保留 Kustomize 集成。

## 结论

对于已经投入 Terraform 的团队，或者正在寻找自动化方案来替代 `kubectl` 的团队，Terraform 的 plan/apply 生命周期一直是自动化变更 Kubernetes 资源的一个有前景的选项。然而，官方 Kubernetes provider 的局限性导致它没有得到显著采用。

新的 alpha provider 消除了这些限制，有可能让 Terraform 成为自动化变更 Kubernetes 资源的主要选项。

已经采用 Kustomize 的团队，用 Kustomize provider 把 Kustomize 与 Terraform 集成起来，可能比继续用 `kubectl` 更划算，因为它避开了常见的边缘情况。即便在这种搭配下，Terraform 也只能比较容易地用于 plan 和 apply 变更，而不能用来适配 Kubernetes 资源。未来把 Kustomize provider 与新的 Kubernetes provider 结合起来，或许能解决这个问题。

如果你对这三个选项有任何疑问，欢迎在 Kubernetes Slack 的 [#kubestack](https://app.slack.com/client/T09NY5SBT/CMBCT7XRQ) 或 [#kustomize](https://app.slack.com/client/T09NY5SBT/C9A5ALABG) 频道找我。如果你试用了其中某个 provider 并遇到问题，请提一个 GitHub issue，帮维护者修掉它。

---

## 总结

- **分层要清楚**：Terraform 管的是 Kubernetes API 资源，不是集群。AKS/EKS/GKE 这类托管控制面由各自的云 provider 负责，两者不要混在一个模块里想。
- **schema 是官方 provider 的根因**：静态翻译带来的不只是「支持不全」，还有 `metadata.0.name` 这种反直觉写法，以及 CRD 永远无法覆盖的结构性缺陷。
- **alpha provider 的关键变化是 server-side apply**：资源不再需要预先翻译 schema，Kubernetes 自己就是 schema 的权威；副作用是 plan 能提供的 diff 精细度下降，且当时只允许测试用途。
- **kustomize provider 是过渡方案**：它把 `kubectl apply` 的可靠性问题（清理、不可变字段）挪到 Terraform 里解决，但不解决跨资源引用；作者的路线图是把它收缩为纯粹的 Kustomize 集成层。
- **选择依据是「你到底要自动化什么」**：要审阅 diff、要可靠销毁、要引用云资源属性，选官方；要覆盖任意 CRD，等 alpha；已经在用 Kustomize 且只想替掉脚本里的 `kubectl`，选 kustomize provider。
- **一句话**：Terraform 与 Kubernetes 的集成质量，取决于「谁来定义资源 schema」这个看似枯燥的问题。
