# 聚焦 SIG Scheduling

> 原文标题：Spotlight on SIG Scheduling
> 原文链接：https://kubernetes.io/blog/2024/09/24/sig-scheduling-spotlight-2024/
> 发布日期：2024-09-24
> 原文作者：Arvind Parekh

---

## 核心要点

- SIG Scheduling 的核心职责是维护 `kube-scheduler`——决定每个 Pod 落到哪个 Node 上；方向的支点永远是**可扩展性**与**调度吞吐**。
- 近年最关键的内部优化是 **QueueingHint**（KEP-4247）：从「压缩单次调度周期延迟」转向「优化何时重试调度」，减少无效调度，由 Kensei Nakada 主导，目标是在默认开启前解决可扩展性问题。
- **kube-scheduler-wasm-extension** 用 WebAssembly 替代 webhook extender 与 Go SDK 插件，让扩展调度器不必重编译、重替换调度器本身。
- SIG 下属 8 个子项目，Kensei 重点介绍了三个：**Kueue**（批处理作业排队与准入）、**KWOK**（秒级造出上千节点的模拟集群）、**descheduler**（驱逐违反调度约束的 Pod 让它们重新调度）。
- 整个集群通常只有**一个** kube-scheduler，它的吞吐直接决定集群规模上限；这也是 SIG 把吞吐监控当作长期目标的原因。

## 导读

这是一次对 SIG Scheduling approver Kensei Nakada 的访谈，谈的不是某个版本的新特性，而是这个 SIG 在解决什么问题、卡在哪里。读完你会知道为什么调度器的扩展性要靠插件化（以及为什么 Wasm 是个有意思的新答案）、为什么「吞吐」比「单次延迟」更难守，以及一个新手该从 `pkg/scheduler` 的哪个函数开始读代码。文中还顺带说明了 Kueue、KWOK、descheduler 各自的定位，这几个项目名字经常被混为一谈。

---

在这次 SIG Scheduling 聚焦访谈中，我们与 SIG Scheduling 的 approver [Kensei Nakada](https://github.com/sanposhiho/) 进行了对话。

## 自我介绍

**Arvind：你好，谢谢你给我这个机会来了解更多关于 SIG Scheduling 的信息！能否先介绍一下你自己，讲讲你的角色，以及你是如何参与 Kubernetes 的？**

**Kensei**：你好，谢谢你的邀请！我是 Kensei Nakada（[@sanposhiho](https://github.com/sanposhiho)），[Tetrate.io](https://tetrate.io/) 的一名软件工程师。我在业余时间参与 Kubernetes 已经超过 3 年，现在是 Kubernetes SIG Scheduling 的 approver。同时，我也是两个 SIG 子项目的创始人和 owner：[kube-scheduler-simulator](https://github.com/kubernetes-sigs/kube-scheduler-simulator) 和 [kube-scheduler-wasm-extension](https://github.com/kubernetes-sigs/kube-scheduler-wasm-extension)。

## 关于 SIG Scheduling

**AP：太棒了！你参与这个项目已经很久了。能否简要介绍一下 SIG Scheduling，并说明它在 Kubernetes 生态中的角色？**

**KN**：顾名思义，我们的职责是增强 Kubernetes 中的调度能力。具体来说，我们开发的是那些决定「哪个 Node 是每个 Pod 的最佳去处」的组件。在 Kubernetes 里，我们的主要焦点是维护 [kube-scheduler](https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/)，以及其他调度相关组件（它们作为我们 SIG 的子项目存在）。

**AP：明白了！那让我很好奇——SIG Scheduling 最近给 Kubernetes 调度带来了哪些创新或进展？**

**KN**：从特性角度看，`PodTopologySpread` 最近有几项[增强](https://kubernetes.io/blog/2023/04/17/fine-grained-pod-topology-spread-features-beta/)。`PodTopologySpread` 是调度器里相对较新的特性，我们还在收集反馈并持续改进。

最近，我们一直专注于一项名为 [QueueingHint](https://github.com/kubernetes/enhancements/blob/master/keps/sig-scheduling/4247-queueinghint/README.md) 的新内部增强，目标是提升调度吞吐。吞吐是我们调度领域的关键指标之一。传统上，我们主要在优化每个调度周期的延迟。QueueingHint 走了另一条路：优化**何时重试调度**，从而降低浪费调度周期的概率。

> 💡 **译注**：为什么「何时重试」比「每次调度快一点」更划算？调度器里有一个待调度队列，Pod 因为资源不足、亲和性不满足等原因被判定 Unschedulable 后，会被放回队列等某个事件（节点扩容、其他 Pod 被删除、污点变化）再重试。在 QueueingHint 之前，集群里任何一个事件都可能把**所有**等待中的 Pod 全部唤醒重试一遍——节点数上去了，这类无效重排的开销会指数级放大。QueueingHint 让各个插件声明「哪类集群事件可能让我这个 Pod 变得可调度」，于是只有真正相关的 Pod 才被重新入队。也就是说，它省的不是单次周期的时间，而是**周期总数**。

**A：听起来很有意思！在 SIG Scheduling 里，你目前还在做其他有趣的主题或项目吗？**

**KN**：我正主导刚才提到的 `QueueingHint` 的开发。考虑到这对我们是个很大的新挑战，我们遇到了不少意料之外的问题，尤其是在可扩展性方面，我们正在逐个解决，最终目标是让它默认开启。

另外，我认为自己去年发起的 [kube-scheduler-wasm-extension](https://github.com/kubernetes-sigs/kube-scheduler-wasm-extension)（一个 SIG 子项目）会让很多人感兴趣。Kubernetes 的许多组件都有各种扩展方式。传统上，扩展是通过 webhook（调度器里的 [extender](https://github.com/kubernetes/design-proposals-archive/blob/main/scheduling/scheduler_extender.md)）或 Go SDK（调度器里的 [Scheduling Framework](https://kubernetes.io/docs/concepts/scheduling-eviction/scheduling-framework/)）提供的。但这些方式都有缺点：webhook 有性能问题；用 Go SDK 则必须重新编译并替换调度器本身，这对那些想扩展调度器但又不熟悉它的人来说很困难。这个项目试图为这一普遍挑战引入新解法——基于 [WebAssembly](https://webassembly.org/) 的扩展。Wasm 让用户可以轻松构建插件，不必担心重新编译或替换调度器，也绕开了性能顾虑。

通过这个项目，SIG Scheduling 在 WebAssembly 与大型 Kubernetes 对象交互方面学到了很多有价值的经验。我相信我们获得的这些经验，在整个社区范围内（而不只是 SIG Scheduling）都会有用。

**A：当然！现在 SIG Scheduling 内部有 8 个子项目。能谈谈它们吗？这些团队里有没有你想特别强调的有趣贡献？**

**KN**：我挑三个子项目来说：Kueue、KWOK 和 descheduler。

[Kueue](https://github.com/kubernetes-sigs/kueue)
:   最近，很多人尝试用 Kubernetes 管理批处理负载。2022 年，Kubernetes 社区成立了 [WG-Batch](https://github.com/kubernetes/community/blob/master/wg-batch/README.md)，以便更好地支持这类批处理负载。[Kueue](https://github.com/kubernetes-sigs/kueue) 是在其中扮演关键角色的项目。它是一个作业排队控制器，决定一个作业何时应当等待、何时应当被准入开始、何时应当被抢占。Kueue 的目标是能安装在原生的 Kubernetes 集群上，同时与已有的成熟控制器（scheduler、cluster-autoscaler、kube-controller-manager 等）协作。

[KWOK](https://github.com/kubernetes-sigs/kwok)
:   KWOK 是一个能在几秒内创建出包含数千个 Node 的集群的组件。它主要作为轻量级集群用于模拟/测试，实际上另一个 SIG 子项目 [kube-scheduler-simulator](https://github.com/kubernetes-sigs/kube-scheduler-simulator) 在后台就用了 KWOK。

[descheduler](https://github.com/kubernetes-sigs/descheduler)
:   Descheduler 是一个重建「跑在不理想 Node 上的 Pod」的组件。在 Kubernetes 中，调度约束（`PodAffinity`、`NodeAffinity`、`PodTopologySpread` 等）只在 Pod 被调度时被满足，但并不保证之后一直保持满足。Descheduler 会驱逐那些违反了调度约束（或其他不理想条件）的 Pod，使它们被重建并重新调度。

[Descheduling Framework](https://github.com/kubernetes-sigs/descheduler/blob/master/keps/753-descheduling-framework/README.md)
:   一个非常有趣的进行中项目，类似调度器里的 [Scheduling Framework](https://kubernetes.io/docs/concepts/scheduling-eviction/scheduling-framework/)，目标是让反调度逻辑可扩展，让维护者专注于构建 descheduler 的核心引擎。

**AP：谢谢你告诉我们这些！我不得不问，你最喜欢这个 SIG 的哪些方面？**

**KN**：我特别喜欢这个 SIG 的一点是每个人都积极参与。我们来自不同的公司和行业，带来了多元的视角。这些差异并没有造成分裂，反而产生了丰富的意见。每种观点都受到尊重，这让我们的讨论既丰富又高效。

我非常欣赏这种协作氛围，我相信这是多年来我们组件能持续改进的关键。

## 为 SIG Scheduling 做贡献

**AP：Kubernetes 是一个社区驱动的项目。对那些想参与并为 SIG Scheduling 做贡献的新贡献者或初学者，你有什么建议？他们应该从哪里开始？**

**KN**：我先给一个对任何 SIG 都适用的通用建议：常见做法是去找 [good-first-issue](https://github.com/kubernetes/kubernetes/issues?q=is%3Aopen+is%3Aissue+label%3A%22good+first+issue%22)。但你很快就会意识到，全世界有很多人都在尝试给 Kubernetes 仓库做贡献。

我建议从研究一个你感兴趣的组件的实现开始。如果有疑问，就在对应的 Slack 频道里问（比如调度器是 #sig-scheduling，kubelet 是 #sig-node，等等）。一旦对实现有了大致理解，就去看 SIG 内部的 issue（例如 [sig-scheduling](https://github.com/kubernetes/kubernetes/issues?q=is%3Aopen+is%3Aissue+label%3Asig%2Fscheduling)），你会发现那里的未分配 issue 比 good-first-issue 更多。你也可以筛选带 [kind/cleanup](https://github.com/kubernetes/kubernetes/issues?q=is%3Aopen+is%3Aissue++label%3Akind%2Fcleanup+) 标签的 issue，这类通常意味着优先级较低的任务，可以作为起点。

具体到 SIG Scheduling，你首先应该理解 [Scheduling Framework](https://kubernetes.io/docs/concepts/scheduling-eviction/scheduling-framework/)，它是 kube-scheduler 的基础架构。大部分实现都在 [pkg/scheduler](https://github.com/kubernetes/kubernetes/tree/master/pkg/scheduler) 里。我建议先看 [ScheduleOne](https://github.com/kubernetes/kubernetes/blob/0590bb1ac495ae8af2a573f879408e48800da2c5/pkg/scheduler/schedule_one.go#L66) 函数，然后从这里往深处探索。

另外，除了主要的 kubernetes/kubernetes 仓库，也可以考虑看子项目。子项目的维护者通常更少，有更多机会做出重大影响。虽然它们被称为「子」项目，但很多都有大量用户，对社区影响可观。

最后但同样重要的是，记住为社区做贡献不只是写代码。虽然我上面讲了很多实现层面的贡献，但贡献的方式有很多种，每一种都有价值。一条 issue 评论、一条对现有特性的反馈、一条 PR review 意见、一处文档澄清——每一个小小的贡献都在推动 Kubernetes 生态向前。

**AP：这些建议很有用！如果可以问的话，你如何帮助新贡献者入门？贡献者参与 SIG Scheduling 大概能学到哪些技能？**

**KN**：我们的维护者会在 #sig-scheduling Slack 频道里回答你的问题。通过参与，你会对 Kubernetes 调度有更深的理解，也有机会与来自不同背景的维护者协作、建立联系。你学到的不仅是如何写代码，还有如何维护一个大型项目、如何设计与讨论新特性、如何处理 bug，等等。

## 未来方向

**AP：就调度而言，Kubernetes 特有的挑战有哪些？有没有特别突出的痛点？**

**KN**：Kubernetes 的调度会相当有挑战，因为不同组织有不同的业务需求，而这些需求非常多样。要在 kube-scheduler 里支持所有可能的用例是不可能的。因此，可扩展性是我们的关键焦点。几年前，我们用 [Scheduling Framework](https://kubernetes.io/docs/concepts/scheduling-eviction/scheduling-framework/) 重构了 kube-scheduler，它提供了灵活的扩展能力，让用户通过插件实现各种调度需求。这让维护者可以专注于核心调度特性和框架运行时。

另一个重要问题是维持足够的调度吞吐。通常，一个 Kubernetes 集群只有一个 kube-scheduler，所以它的吞吐会直接影响整体调度可扩展性，进而影响集群的可扩展性。虽然我们有内部的性能测试（[scheduler\_perf](https://github.com/kubernetes/kubernetes/tree/master/test/integration/scheduler_perf)），但遗憾的是，有些不太常见的场景下的性能退化会被我们忽略。这很难，因为即便是看起来与性能无关的小改动，也可能导致退化。

**AP：SIG Scheduling 有哪些即将到来的目标或计划？你如何设想这个 SIG 未来的演进？**

**KN**：我们的首要目标始终是构建并维护**可扩展**且**稳定**的调度运行时，我敢说这个目标永远不会变。

如前所述，可扩展性是解决调度需求多样性这一挑战的关键。我们不会试图在 kube-scheduler 里直接支持每一种用例，而会继续专注于增强可扩展性，让它能容纳各种用例。我提到的 [kube-scheduler-wasm-extension](https://github.com/kubernetes-sigs/kube-scheduler-wasm-extension) 也是这一方向的一部分。

关于稳定性，引入像 QueueingHint 这样的新优化是我们的策略之一。此外，维持吞吐也是面向未来的关键目标。我们计划增强吞吐监控（[ref](https://github.com/kubernetes/kubernetes/issues/124774)），以便在发布前尽可能自己发现问题。但现实中，我们无法覆盖所有可能的场景。我们非常感谢社区对调度吞吐的关注，也欢迎针对性能问题的反馈和告警！

## 结语

**AP：最后，对那些想进一步了解 SIG Scheduling 的人，你有什么想说的？**

**KN**：调度是 Kubernetes 中最复杂的领域之一，你一开始可能会觉得很难。但正如我前面分享的，你能找到很多贡献机会，也有很多维护者愿意帮你理解这些东西。我们知道，正是你们独特的视角和技能让我们的开源如此强大 😊

欢迎在 Slack（[#sig-scheduling](https://kubernetes.slack.com/archives/C09TP78DV)）或[例会](https://github.com/kubernetes/community/blob/master/sig-scheduling/README.md#meetings)上联系我们。希望这篇文章能引起大家的兴趣，期待看到新的贡献者！

**AP：非常感谢你抽出时间接受这次访谈！相信很多人会发现这些信息对理解 SIG Scheduling 和参与贡献非常有价值。**

本文是[原文](https://www.kubernetes.dev/blog/2024/09/24/sig-scheduling-spotlight-2024)的镜像。

---

## 总结

- **这个 SIG 在做什么**：维护 `kube-scheduler` 及调度相关子项目，决定 Pod 与 Node 的匹配，同时保证调度运行时的可扩展与稳定。
- **两个支点**：可扩展性（Scheduling Framework 插件、Wasm 扩展）与吞吐（QueueingHint、`scheduler_perf`、吞吐监控）。
- **三个子项目各有分工**：Kueue 管批处理作业的排队/准入/抢占，KWOK 提供秒级大规模模拟集群，descheduler 在调度完成后纠偏。
- **新手的正确入口**：先读 Scheduling Framework，再从 `pkg/scheduler` 的 `ScheduleOne` 往下走；找 `kind/cleanup` 这类低优先级 issue 起步，比抢 good-first-issue 现实。
- **容易混的一点**：调度器只保证「调度那一刻」约束被满足，运行期间的漂移由 descheduler 负责，两者不是替代关系。
