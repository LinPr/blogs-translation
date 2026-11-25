# 聚焦 SIG Cloud Provider：把云厂商集成移出 Kubernetes 主仓库

> 原文标题：Spotlight on SIG Cloud Provider
> 原文链接：https://kubernetes.io/blog/2024/03/01/sig-cloud-provider-spotlight-2024/
> 发布日期：2024-03-01
> 原文作者：Arujjwal Negi

---

## 核心要点

- SIG Cloud Provider 的定位是让 Kubernetes 对所有基础设施提供方保持**中立**的集成点，不偏向任何一家云。
- 该 SIG 迄今为止最大的任务是**把 in-tree 云控制器抽取、迁移为 out-of-tree 组件**，对应的 KEP 已从 alpha 走到 beta。
- 两个最重要的子项目是 **cloud provider framework**（编写云控制器的公共库）与 **extraction/migration**（抽取迁移，前者正是为后者服务）；此外还协调 Konnectivity 代理项目。
- 边界很明确：**节点生命周期不归这个 SIG 管**，那属于 SIG Cluster Lifecycle 与 Cluster API。
- 参与门槛偏高：需要 Go 语言基础、至少熟悉一个云厂商 API（AWS / Azure / GCP），入门者可从 controller manager 的 open issue 切入。
- 下一步重点是**跨云通用的测试框架**，需要 Ginkgo 与 Kubetest 经验的人来设计实现。

## 导读

这是一篇 SIG Spotlight 系列访谈：Arujjwal Negi 对话 SIG Cloud Provider 联席主席 Michael McCune（Red Hat，社区里叫 *elmiko*）。访谈回答的是「Kubernetes 跑在云上时，那些跟云基础设施打交道的代码到底归谁、在哪、怎么演进」——答案是：从最初塞在 Kubernetes 主源码树里，逐步搬成每个云厂商自己维护的 out-of-tree 组件。文中交代了这么做的动机（主仓库不该出现厂商专属代码）、两个核心子项目各自的分工、当前迁移进度，以及新手想参与时需要具备什么。读者能从中了解云控制器演进的历史包袱、SIG 的职责边界，以及几条具体的上手路径。

---

开发者使用 Kubernetes 相关服务最流行的一种方式就是通过云厂商，但你有没有想过云厂商是怎么做到的？Kubernetes 与各云厂商之间这一整套集成流程又是如何发生的？为回答这个问题，我们这次把聚光灯打在 [SIG Cloud Provider](https://github.com/kubernetes/community/blob/master/sig-cloud-provider/README.md) 上。

SIG Cloud Provider 致力于在 Kubernetes 与各家云厂商之间建立无缝的集成。他们的使命是什么？让 Kubernetes 生态对所有参与者保持公平与开放。通过制定清晰的标准与要求，他们确保每一家云厂商都能与 Kubernetes 良好配合。配置集群组件以使能云厂商集成，正是他们的职责。

在本篇 SIG Spotlight 系列博客中，[Arujjwal Negi](https://twitter.com/arujjval) 采访了 [Michael McCune](https://github.com/elmiko)（Red Hat）——社区里也称他 *elmiko*，SIG Cloud Provider 联席主席——请他来谈谈这个小组的运作方式。

## 个人背景

**Arujjwal**：先从认识你开始吧。能否简单介绍一下自己，以及你是怎么进入 Kubernetes 领域的？

**Michael**：你好，我是 Michael McCune，社区里大多数人用我的 handle *elmiko* 称呼我。我做软件开发已经很久了（我入行那会儿 Windows 3.1 还很流行！），职业生涯的大部分时间都在和开源软件打交道。我最初接触 Kubernetes 是作为机器学习和数据科学应用的开发者；当时我所在的团队在写教程和示例，演示如何在 Kubernetes 上使用 Apache Spark 这类技术。话说回来，我对分布式系统已经感兴趣很多年了，所以当有直接参与 Kubernetes 开发的机会出现时，我立刻就抓住了。

## 职能与运作方式

**Arujjwal**：能否介绍一下 SIG Cloud Provider 做什么、以及它是如何运作的？

**Michael**：SIG Cloud Provider 成立的目标，是帮助确保 Kubernetes 为所有基础设施提供方提供一个中立的集成点。我们迄今为止最大的一项任务，是把 in-tree 的云控制器抽取并迁移为 out-of-tree 组件。SIG 定期开会讨论进展与接下来的任务，同时也答疑和处理冒出来的 bug。此外，我们还承担云厂商相关子项目的协调职责，比如 cloud provider framework、各家具体的云控制器实现，以及 [Konnectivity 代理项目](https://kubernetes.io/docs/tasks/extend-kubernetes/setup-konnectivity/)。

> 💡 **译注**：in-tree / out-of-tree 的区分之所以重要，是因为它决定了「谁的代码、谁的发布节奏、谁的测试矩阵」。云厂商代码编译进 Kubernetes 主仓库时，任何一家的改动都要走 Kubernetes 的发布流程，主仓库的 CI 也得为所有云背一遍测试；抽成独立组件后，厂商可以按自己的节奏发版，主仓库只保留中立的集成接口——这正是 SIG Cloud Provider 存在的意义。

两者的差别可以用一张表说清：

{{< figure src="/images/posts/kubernetes/567-sig-cloud-provider-spotlight-2024/01-in-tree-vs-out.svg"
    caption="in-tree 时代云控制器逻辑跑在 kube-controller-manager 里，与 Kubernetes 同生共死；out-of-tree 之后它成为独立的 cloud-controller-manager，由厂商基于 cloud provider framework 自行构建与发布。" >}}

**Arujjwal**：在读过项目的
[README](https://github.com/kubernetes/community/blob/master/sig-cloud-provider/README.md) 之后，我了解到 SIG Cloud Provider 负责 Kubernetes 与云厂商的集成。这套流程具体是怎么走的？

**Michael**：运行 Kubernetes 最常见的方式之一，就是把它部署到云环境里（AWS、Azure、GCP 等）。而云基础设施往往具备一些能提升 Kubernetes 性能的特性，例如为 Service 对象提供弹性负载均衡。为了确保云上特有的服务能被 Kubernetes 以一致的方式消费，Kubernetes 社区创造了云控制器来处理这些集成点。云厂商既可以基于 SIG 维护的框架来编写自己的控制器，也可以遵循 Kubernetes 代码与文档中定义的 API 指南来实现。有一点我想特别指出：SIG Cloud Provider 不处理 Kubernetes 集群中节点的生命周期；这类话题更适合放到 SIG Cluster Lifecycle 和 Cluster API 项目去讨论。

## 重要子项目

**Arujjwal**：这个 SIG 下面有很多子项目。能否重点介绍几个最重要的，以及它们各自负责什么？

**Michael**：我认为今天最重要的两个子项目是 [cloud provider framework](https://github.com/kubernetes/community/blob/master/sig-cloud-provider/README.md#kubernetes-cloud-provider) 和 [抽取/迁移项目](https://github.com/kubernetes/community/blob/master/sig-cloud-provider/README.md#cloud-provider-extraction-migration)。cloud provider framework 是一个公共库，帮助基础设施集成方为自己的基础设施编写云控制器。新人来到这个 SIG，最常从参与这个项目开始。抽取与迁移是另一个大子项目，而它在很大程度上正是框架存在的原因。讲一点历史背景会有助于理解：很长时间里，Kubernetes 需要与底层基础设施有一些集成，这种集成不一定是为增加功能，而是为了感知云上的事件，比如实例被终止。这些云厂商集成最初是直接写在 Kubernetes 源码树里的，「in-tree」这个词就这么来的（想了解更多可看[这篇文章](https://kaslin.rocks/out-of-tree/)）。而在 Kubernetes 主源码树里维护厂商专属代码，被社区认为并不可取。社区的这一决定促成了抽取与迁移项目的诞生：把「in-tree」的云控制器挪出去，改用「out-of-tree」组件。

**Arujjwal**：为什么说 cloud provider framework 是一个好的起点？它有持续稳定的新手任务吗？是哪种类型的？

**Michael**：我觉得 cloud provider framework 是个不错的起点，因为它把社区偏好的云控制器管理器实践固化了下来，因此能让新人深入理解这些管理器做什么、以及怎么做。不过很遗憾，这个组件上并没有持续稳定的新手任务流；部分原因是这个框架本身、以及各家厂商的实现都已经比较成熟。对于想更深入参与的人，有一些 [Go 语言](https://go.dev/)基础是好的，同时了解至少一个云 API（例如 AWS、Azure、GCP）如何工作也会很有帮助。就我个人看法，新人进入 SIG Cloud Provider 是比较有挑战的，因为这个项目周围的代码大多直接涉及特定云厂商的交互。我对想在云厂商方向做更多事情的人最好的建议是：先培养对一两个云 API 的熟悉度，然后到那些云的 controller manager 仓库里找 open issue，并且尽可能多地与其他贡献者沟通。

## 成果

**Arujjwal**：能否分享一项你为之自豪的 SIG 成果？

**Michael**：我加入这个 SIG 一年多以来，我们在推进抽取与迁移子项目上取得了很大进展。定义这项工作的
[KEP](https://github.com/kubernetes/enhancements/blob/master/keps/README.md) 已经从 alpha 状态走到 beta 状态，我们也离把旧的厂商代码从 Kubernetes 源码树里移除越来越近。看到社区成员积极投入、看到我们在抽取上取得的进展，我真的很自豪。我感觉在未来几个版本内，我们就会看到 in-tree 云控制器被最终移除，这个子项目也随之完成。

## 给新贡献者的建议

**Arujjwal**：对于想在 SIG Cloud Provider 起步的新贡献者，你有什么建议吗？

**Michael**：在我看来这个问题不太好回答。SIG Cloud Provider 关注的是 Kubernetes 与底层基础设施之间那部分集成代码。这个 SIG 的成员很常见（但并非必须）是以云厂商官方身份来参与的。我的建议是：任何对 Kubernetes 这一部分感兴趣的人，都应该来参加一次 SIG 会议，看看我们如何运作，同时研读 cloud provider framework 项目。我们对未来的工作有一些有意思的想法，比如一个通用的测试框架，它将横跨所有云厂商，对任何想扩大自己 Kubernetes 参与度的人来说都是很好的机会。

**Arujjwal**：有没有一些你们特别需要、值得强调的技能？举个我们自己 [SIG ContribEx](
<https://github.com/kubernetes/community/blob/master/sig-contributor-experience/README.md)> 的例子：如果你是 [Hugo](https://gohugo.io/) 专家，k8s.dev 站点永远需要帮手。

**Michael**：这个 SIG 目前正走完抽取与迁移流程的最后阶段，但我们也在面向未来，开始规划接下来做什么。SIG 讨论过的一个大话题是测试。目前我们还没有一套通用的、每个云厂商都能跑的测试集，用来确认各自 controller manager 的行为。如果你是 Ginkgo 和 Kubetest 框架方面的专家，我们大概正需要你来帮助设计和实现这些新测试。

---

对话到这里就结束了。希望这能让你对 SIG Cloud Provider 的目标与运作方式有所了解。这只是冰山一角。想了解更多并参与到 SIG Cloud Provider 中，可以试着参加他们的会议，会议信息见[这里](https://github.com/kubernetes/community/blob/master/sig-cloud-provider/README.md#meetings)。

---

## 总结

- **SIG Cloud Provider 管的是「Kubernetes 与基础设施之间的那一层」**：负载均衡、实例事件感知、云 API 调用等集成点，而不是节点生命周期——后者归 SIG Cluster Lifecycle 和 Cluster API。
- **抽取迁移是这个 SIG 的主线任务**：把云厂商代码从主源码树搬成 out-of-tree 组件，KEP 已从 alpha 升到 beta，访谈中预计未来几个版本内完成收尾。
- **两个子项目是配套关系**：extraction/migration 是目的，cloud provider framework 是手段——后者把「怎么写一个合规的云控制器」固化成公共库。
- **入门的现实路径**：Go + 至少一个云 API，再从目标云的 controller manager 仓库里挑 open issue 切入；指望「稳定的新手任务流」不现实，因为框架和厂商实现都已成熟。
- **下一个可参与的方向是测试**：SIG 目前缺少跨云通用测试集，Ginkgo / Kubetest 能力在这里最值钱。
- 一句话：这篇访谈解释的是「云上 Kubernetes 的厂商代码为什么不在主仓库里」，以及这套中立集成模型是如何靠一个框架加一次大迁移落地的。
