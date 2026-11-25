# 聚焦 SIG CLI

> 原文标题：Spotlight on SIG CLI
> 原文链接：https://kubernetes.io/blog/2023/07/20/sig-cli-spotlight-2023/
> 发布日期：2023-07-20
> 原文作者：Arpit Agrawal

---

## 核心要点

- SIG CLI 负责 `kubectl` 及相关 CLI 工具的全部演进，最活跃的四个子项目是 `kubectl`、Kustomize、KUI 与 `krew`。
- 该 SIG 还维护 CLI 互操作规范：KRM Functions Specification 已 **GA**，新的 ApplySet Specification 仍是 **alpha**。
- 1.27 引入两项 alpha：`kubectl apply` 的新裁剪模式（ApplySet pruning）与 `kubectl create` 插件。
- 最大的长期挑战是**向后兼容**：即使是修 bug 也可能构成对部分用户的破坏性变更，有时只能走冗长的弃用流程，甚至永远改不了。
- 正在讨论的两项提案针对「用户可自定义」：`kubectl delete` 的交互模式（KEP 3895）与 `kuberc` 用户偏好文件（KEP 3104），后者可让用户覆盖无法改动的默认值。
- 参与门槛很低：不需要 Go 也能贡献（例如 Kustomize 文档整合项目），只需要一点空闲时间和学习意愿。

## 导读

这是一篇对话式的 SIG 访谈，但信息密度不低：它把 `kubectl` 那些「为什么不这样改」的疑问，归结到一个工程约束上——CLI 是与人手指绑定的接口，任何改动都在和几百万份脚本、CI 流水线、肌肉记忆博弈。两位 Tech Lead 讲了子项目布局、规范（KRM Functions GA / ApplySet alpha）、1.27 的新 alpha 特性，以及为什么修个 bug 都要走弃用流程。文中给出的解法不是「更快地改」，而是「把选择权交给用户」：`kuberc` 让个人覆盖默认值，插件与别名让团队自建子命令。读完你会知道这个 SIG 在权衡什么，以及可以从哪里开始参与。

---

在 Kubernetes 的世界里，规模化地管理容器化应用需要强大而高效的工具。命令行界面（CLI）是任何开发者或运维者工具箱中不可或缺的一部分，它提供了一种便捷而灵活的方式来与 Kubernetes 集群交互。

SIG CLI 通过专注于 `kubectl`——Kubernetes 的主要命令行工具——的开发与改进，在改善 [Kubernetes CLI](https://github.com/kubernetes/community/tree/master/sig-cli) 体验方面扮演着关键角色。

在本期 SIG CLI 聚焦中，SIG ContribEx-Comms 团队成员 Arpit Agrawal 与 [Katrina Verey](https://github.com/KnVerey)（SIG CLI 技术负责人兼主席）以及 [Maciej Szulik](https://github.com/soltysh)（SIG CLI Batch 负责人）聊了 SIG CLI、当前项目、挑战，以及任何人都可以如何参与。

所以，无论你是资深 Kubernetes 爱好者还是刚刚起步，理解 SIG CLI 的重要性都会无疑改善你的 Kubernetes 之旅。

## 自我介绍

**Arpit**：能否介绍一下你自己、你的角色，以及你是如何参与 SIG CLI 的？

**Maciej**：我是 SIG-CLI 的技术负责人之一。我从 2014 年起就在多个领域参与 Kubernetes 的工作，2018 年被任命为负责人。

**Katrina**：我从 2016 年起就作为终端用户使用 Kubernetes，但直到 2019 年末才发现 SIG CLI 与我在内部项目中积累的经验高度契合。我开始定期参加会议，提了一些小 PR，到 2021 年则更深入地与 [Kustomize](https://github.com/kubernetes-sigs/kustomize) 团队合作。那一年晚些时候，我被任命为现在的角色：Kustomize 与 KRM Functions 的子项目负责人，以及 SIG CLI 技术负责人兼主席。

## 关于 SIG CLI

**Arpit**：谢谢！能否分享一下 SIG CLI 的定位与目标？

**Maciej**：我们的[章程](https://github.com/kubernetes/community/tree/master/sig-cli/)有最详细的描述，但简单来说，我们负责所有帮助你管理 Kubernetes manifest、并与 Kubernetes 集群交互的 CLI 工具。

**Arpit**：明白了。那么 SIG CLI 如何推动云原生生态中 CLI 开发与使用的最佳实践？

**Maciej**：在 `kubectl` 内部，我们有若干持续进行的工作，试图鼓励新贡献者把现有命令对齐到新标准。我们发布了一些库，希望能让编写与 Kubernetes API 交互的 CLI 更容易，例如 cli-runtime 和 [kyaml](https://github.com/kubernetes-sigs/kustomize/tree/master/kyaml)。

**Katrina**：我们还维护一些 CLI 工具的互操作规范，例如 [KRM Functions 规范](https://github.com/kubernetes-sigs/kustomize/blob/master/cmd/config/docs/api-conventions/functions-spec.md)（GA）以及新的 ApplySet 规范（alpha）。

## 当前项目与挑战

**Arpit**：浏览 README 可以清楚看到 SIG CLI 有多个子项目，能否重点介绍几个重要的？

**Maciej**：在我看来，四个最活跃、值得你投入时间的子项目是：

- [`kubectl`](https://github.com/kubernetes/kubectl)：Kubernetes 的经典 CLI。
- [Kustomize](https://github.com/kubernetes-sigs/kustomize)：面向 Kubernetes YAML manifest 文件的无模板定制工具。
- [KUI](https://kui.tools)：Kubernetes 的图形界面，可以理解为「加强版 `kubectl`」。
- [`krew`](https://github.com/kubernetes-sigs/krew)：`kubectl` 的插件管理器。

**Arpit**：SIG CLI 是否有正在推进的新举措或新开发？

**Maciej**：在任何时间点，我们都有若干正在推进的举措。了解当前有哪些，最好的方式是参加[我们的一次会议](https://github.com/kubernetes/community/tree/master/sig-cli/#meetings)。

**Katrina**：对于重大特性，你可以查看[我们开放的 KEP](https://www.kubernetes.dev/resources/keps/)。举例来说，在 1.27 中我们为 [`kubectl apply` 的新裁剪模式](https://kubernetes.io/blog/2023/05/09/introducing-kubectl-applyset-pruning/)以及 `kubectl create` 插件引入了 alpha。当前正在讨论的有趣想法包括 `kubectl delete` 的交互模式（[KEP 3895](https://kubernetes.io/blog/2023/05/09/introducing-kubectl-applyset-pruning)）以及 `kuberc` 用户偏好文件（[KEP 3104](https://kubernetes.io/blog/2023/05/09/introducing-kubectl-applyset-pruning)）。

> 💡 **译注**：为什么一个「用户偏好文件」能成为 SIG 级别的提案？因为 `kubectl` 的默认值一旦发布就被写进了无数脚本，改动它就是改动别人的生产系统，所以官方无法「改默认」；而 `kuberc` 把覆盖默认值的能力下放给个人，等于在不破坏任何既有契约的前提下解决了个性化需求。同理，交互式 `delete` 与插件机制都是在「不改核心行为」的约束下扩展能力——这是成熟 CLI 项目唯一可行的演进方式。

**Arpit**：能否谈谈 SIG CLI 在改进云原生技术 CLI 时面临的挑战？未来有哪些应对举措？

**Katrina**：我们做每个决定时面临的最大挑战都是向后兼容，以及确保不破坏现有用户。经常出现的情况是：表面上修一个问题看起来很简单，但即便是修一个 bug，也可能对某些用户构成破坏性变更，这意味着我们必须走一段冗长的弃用流程才能改，某些情况下甚至完全不能改。另一个挑战是要在我们工具暴露的 flag 集合中平衡可定制性与可用性。例如，我们收到许多新 flag 的提案，它们对某些用户确实有用，但这个用户子集不够大，不足以证明把它们加进工具、让所有人承担额外复杂度是值得的。`kuberc` 提案可能有助于缓解其中一部分问题：它让单个用户能够设置或覆盖我们无法改动的默认值，甚至可以通过别名创建自定义子命令。

**Arpit**：随着 Kubernetes 每个新版本发布，保持一致性与完整性无疑很有挑战：SIG CLI 团队如何应对？

**Maciej**：这基本与上一个问题提到的主题类似：每一处新改动，尤其是对现有命令的改动，都要经过大量审视，以确保不破坏现有用户。在任何时间点，我们都必须在增加特性与不破坏用户之间维持合理平衡。

## 未来计划与参与方式

**Arpit**：你认为 CLI 工具在云原生生态中的角色未来会如何演进？

**Maciej**：我认为 CLI 工具过去是、将来也始终是生态中重要的一环。无论是被那些没有图形界面的远程机器上的管理员使用，还是在每条 CI/CD 流水线里使用，它们都不可替代。

**Arpit**：Kubernetes 是一个社区驱动的项目。对于想参与 SIG CLI 工作的人有什么建议？该从哪里开始？有前置条件吗？

**Maciej**：除了手上有一点点空闲时间和愿意学点新东西的意愿之外，没有任何前置条件 :-)

**Katrina**：具备 [Go](https://go.dev/) 的实用知识通常会有帮助，但我们也有一些需要非代码贡献的领域，例如 [Kustomize 文档整合项目](https://github.com/kubernetes-sigs/kustomize/issues/4338)。

本文是[原文](https://www.kubernetes.dev/blog/2023/07/20/sig-cli-spotlight-2023/)的镜像。

---

## 总结

- **职责范围**：SIG CLI 覆盖 `kubectl` 及其周边工具链（`kubectl`、Kustomize、KUI、`krew`），并维护 CLI 之间的互操作规范（KRM Functions GA、ApplySet alpha）。
- **演进节奏被兼容性锁死**：CLI 是脚本与肌肉记忆的公开接口，因此「修 bug 也可能破坏用户」，改动只能走弃用流程，甚至不改。
- **解法是把选择权下放**：`kuberc`（KEP 3104）让用户覆盖默认值，别名允许自定义子命令，插件机制扩展能力——三者共同绕开「改核心行为」这条死路。
- **新特性的观察窗口是 KEP**：1.27 的 ApplySet 裁剪模式与 `kubectl create` 插件是 alpha，交互式 `kubectl delete`（KEP 3895）尚在讨论。
- **参与门槛极低**：Go 不是必需，文档整合等非代码贡献同样被需要；最有效的起点是列席会议并看开放 KEP。
