# SIG Apps 聚焦：谁在为「应用」这一层负责

> 原文标题：Spotlight on SIG Apps
> 原文链接：https://kubernetes.io/blog/2025/03/12/sig-apps-spotlight-2025/
> 发布日期：2025-03-12
> 原文作者：Sandipan Panda (DevZero)

---

## 核心要点

- SIG Apps 覆盖的是「在 Kubernetes 上开发、部署、运维应用」的全过程，而非某个具体组件；双周例会向所有人开放。
- 当前推动其控制器演进的主要动力来自各类 AI 负载，SIG Apps 旗下赞助了 Batch Working Group（HPC/AI-ML/数据分析）与 Serving Working Group（硬件加速推理）两个工作组。
- 工作中最大的挑战不是技术，而是**拒绝功能**——需要大量纪律与耐心来解释拒绝的理由。
- 对贡献者来说不存在「推荐 first issue」：正确路径是挑一个控制器读代码、跑单测与集成测试、故意改坏验证测试，再去找 issue 提建议或修复。
- 核心维护者认定的最大价值来自 CRD 与自定义控制器：Kubernetes 无法高效解决的长尾场景，交给用户自己扩展，而不是塞进 core controller。
- 面试式的「好习惯」清单被明确列出：健康检查与 readiness probe、按资源/自定义指标自动扩缩、按负载类型选 Deployment / StatefulSet / Job / CronJob / DaemonSet、用 Operator + CRD 封装复杂应用。

## 导读

SIG Apps 是个不太容易被一句话说清的 SIG：它不管节点，也不管网络，管的是「应用怎么被描述成 API 对象、又怎么被控制器驱动到期望状态」。这篇访谈里，两位负责人 Maciej Szulik 与 Janet Kuo 给出的信息量集中在三处：AI 负载正在实质性地重塑 workload API 的路线图；这个 SIG 日常做的最多的事是拒绝而不是接受；以及他们如何看待 CRD 这条「外扩」路径。想参与的人可以从中拿到一条相当具体、也相当不轻松的入门路径。

在我们的 SIG 聚焦系列中，我们通过与该领域各个特别兴趣小组（SIG）的负责人对话，深入
Kubernetes 项目的核心。这一次我们把焦点放在
**[SIG Apps](https://github.com/kubernetes/community/tree/master/sig-apps#apps-special-interest-group)** 上，
这个小组负责在 Kubernetes 上开发、部署和运维应用的一切相关事务。
[Sandipan Panda](https://www.linkedin.com/in/sandipanpanda)
（[DevZero](https://www.devzero.io/)）有机会采访了 [Maciej Szulik](https://github.com/soltysh)
（[Defense Unicorns](https://defenseunicorns.com/)）和 [Janet Kuo](https://github.com/janetkuo)
（[Google](https://about.google/)），他们是 SIG Apps 的主席与技术负责人。他们分享了自己的
经验、挑战，以及对 Kubernetes 生态内应用管理未来的设想。

## 自我介绍

**Sandipan：你们好，能否先谈谈你们自己、你们的角色，以及在 Kubernetes 社区的历程是怎样把你们带到 SIG Apps 当前职位上的？**

**Maciej**：你好，我叫 Maciej，是 SIG Apps 的负责人之一。除了这个角色，你也能看到我在帮忙
[SIG CLI](https://github.com/kubernetes/community/tree/master/sig-cli#readme)，同时还是指导
委员会（Steering Committee）的成员之一。我从 2014 年底开始为 Kubernetes 做贡献，涉及多个
领域，包括 controller、apiserver 和 kubectl。

**Janet**：当然！我是 Janet，Google 的一名 Staff Software Engineer，从 Kubernetes 项目早期
——甚至在 2015 年 1.0 发布之前——就深度参与了。这是一段了不起的旅程！

我在 Kubernetes 社区当前的职位是 SIG Apps 的主席与技术负责人之一。我与 SIG Apps 的缘分
是自然发生的。我从构建 Deployment API、增加滚动更新功能开始，很自然地就被 SIG Apps 吸引，
参与得越来越多。随着时间推移，我承担了更多职责，最终走到了现在的领导岗位。

## 关于 SIG Apps

*以下所有回答均由 Maciej 与 Janet 共同提供。*

**Sandipan：对不熟悉的人来说，能否概述一下 SIG Apps 的使命与目标？它旨在解决 Kubernetes 生态中的哪些关键问题？**

正如我们的
[charter](https://github.com/kubernetes/community/blob/master/sig-apps/charter.md#scope) 所述，
我们覆盖的是一个很宽的范围：在 Kubernetes 上开发、部署和运维应用。简而言之，这意味着我们
欢迎每一个人出现在双周例会上，讨论在 Kubernetes 上编写和部署各类应用的酸甜苦辣。

**Sandipan：SIG Apps 目前正在进行的最重要的项目或计划有哪些？**

在当前这个时间点，推动我们控制器发展的主要因素来自运行各类 AI 相关负载所带来的挑战。
这里值得感谢我们过去几年赞助的两个工作组：

1. [The Batch Working Group](https://github.com/kubernetes/community/tree/master/wg-batch)，
   关注在 Kubernetes 之上运行 HPC、AI/ML 和数据分析作业。
2. [The Serving Working Group](https://github.com/kubernetes/community/tree/master/wg-serving)，
   聚焦硬件加速的 AI/ML 推理。

## 最佳实践与挑战

**Sandipan：SIG Apps 在为 Kubernetes 制定应用管理最佳实践方面扮演着关键角色。能否分享其中一些最佳实践，以及它们如何帮助改善应用生命周期管理？**

1. 实现
   [健康检查与 readiness probe](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/)
   可以确保应用健康、准备好承接流量，从而提升可靠性与可用性。上述措施再配合完整的日志、
   监控与追踪方案，能让你看清应用的行为，从而快速定位并解决问题。
2. 基于资源利用率或自定义指标
   [自动伸缩你的应用](https://kubernetes.io/docs/concepts/workloads/autoscaling/)，
   优化资源使用，并确保应用能应对不同的负载。
3. 无状态应用用 Deployment，有状态应用用 StatefulSet，批处理负载用 Job 和 CronJob，
   需要在每个节点上运行守护进程则用 DaemonSet。用 Operator 和 CRD 扩展 Kubernetes API，
   以自动化复杂应用的部署、管理与生命周期，让它们更易运维，减少人工干预。

**Sandipan：SIG Apps 面临的一些常见挑战是什么，你们如何应对？**

我们一直面临的最大挑战是必须拒绝大量的功能、想法与改进请求。这需要很强的纪律与耐心，
才能把决策背后的理由解释清楚。

**Sandipan：Kubernetes 的演进如何影响了 SIG Apps 的工作？近期有没有哪些变化或即将到来的特性，你认为对 SIG Apps 特别相关或有益？**

对我们以及 SIG Apps 周边的整个社区来说，最大的好处是可以用
[Custom Resource Definitions](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/)
扩展 Kubernetes，以及用户可以基于内置控制器构建自己的自定义控制器，去实现各种复杂用例
——而那些用例我们作为核心维护者未曾考虑过，或者无法在 Kubernetes 内部高效解决。

> 💡 **译注**：这句话其实是对「为什么 Kubernetes 核心不什么都做」的官方解释。核心控制器
> 的维护成本随组合爆炸上升（每个新字段都要和滚动更新、缩容、驱逐、拓扑分布等交叉考虑），
> 而 CRD + 自定义控制器把长尾场景的演进权下放，代价是生态碎片化。这也解释了上面那条挑战：
> 拒绝功能不是保守，而是把复杂度锁在核心之外的手段。

## 为 SIG Apps 做贡献

**Sandipan：对于想参与 SIG Apps 的新贡献者有哪些机会，你会给他们什么建议？**

我们经常被问到：「你推荐我们从哪个 good first issue 开始？」:-) 但遗憾的是，这没有简单的
答案。我们总是告诉大家，开始为核心控制器做贡献的最佳选择，是找一个你愿意花时间在它上面的
控制器。通读代码，然后针对那个控制器跑单元测试和集成测试。一旦你掌握了大致思路，试着把
它改坏，再跑测试来验证你的破坏。等你开始有信心理解了这个特定控制器，你也许可以去翻一翻
影响该控制器的 open issue，或者提供建议、描述用户遇到的问题，或者尝试你的第一次修复。

就像我们说的，这条路上没有捷径；你需要花时间泡在代码库里，理解我们为了走到今天这个
状态而慢慢积累起来的所有边界情况。等你在一个控制器上成功了，你需要对其他控制器重来一遍
同样的过程。

**Sandipan：SIG Apps 如何从社区收集反馈，这些反馈又如何融入你们的工作？**

我们始终鼓励大家在双周
[例会](https://github.com/kubernetes/community/tree/master/sig-apps#meetings)上出现，讲出
他们的问题与解决方案。只要你在 Kubernetes 之上解决的是一个有意思的问题，并且能对任一核心
控制器提供有价值的反馈，我们总是乐于听取每个人的意见。

## 展望

**Sandipan：展望未来，SIG Apps 对 Kubernetes 内应用管理的哪些重点领域或趋势感到兴奋？这个 SIG 如何适应这些趋势？**

毫无疑问，当下的 AI 热潮是主要驱动力；如上所述，我们有两个工作组，各自覆盖其中的一个
不同方面。

**Sandipan：你最喜欢这个 SIG 的哪些方面？**

毫无疑问，是那些参加我们例会、活跃在
[Slack](https://kubernetes.slack.com/messages/sig-apps) 上的人。他们不知疲倦地帮忙分诊
issue、评审 pull request，投入大量时间（非常频繁地是他们的私人时间）让 Kubernetes 变得
更好！

---

SIG Apps 是 Kubernetes 社区不可或缺的一部分，帮助塑造应用在大规模场景下如何被部署与管理。
从改进 Kubernetes 的 workload API，到推动 AI/ML 应用管理的创新，SIG Apps 持续调整自己，
以满足现代应用开发者与运维者的需求。无论你是新贡献者还是经验丰富的开发者，总有机会参与
进来并产生影响。

如果你想了解更多或为 SIG Apps 做贡献，请务必看看他们的
[SIG README](https://github.com/kubernetes/community/tree/master/sig-apps)，并参加他们的
双周[例会](https://github.com/kubernetes/community/tree/master/sig-apps#meetings)。

- [SIG Apps 邮件列表](https://groups.google.com/a/kubernetes.io/g/sig-apps)
- [Slack 上的 SIG Apps](https://kubernetes.slack.com/messages/sig-apps)

本文是[原文](https://www.kubernetes.dev/blog/2025/03/12/sig-apps-spotlight-2025)的镜像。

## 总结

- **SIG Apps 的边界是 API 对象与控制器，不是运行时**：它关心 Deployment/StatefulSet/Job 这类 workload API 的语义与实现，网络、存储、调度分别属于别的 SIG，理解这一点才看得懂它的取舍。
- **AI 负载已经进入核心路线图**：不是「未来趋势」，而是当前推动控制器演进的第一动力，Batch 与 Serving 两个工作组分别对应训练/批处理与推理两个断面。
- **「拒绝」是这个角色的主要工作**：核心控制器每增加一个字段，都要与滚动更新、缩容、驱逐等既有语义做交叉验证，因此维护者宁可让 CRD 承担长尾需求。
- **入门路径是读代码而不是找 issue**：选定一个控制器 → 读代码 → 跑单测/集成测试 → 故意改坏验证测试 → 再提 issue 或首个修复；这条路径没有捷径，且要在每个控制器上重来。
- **最佳实践清单可以直接照抄**：健康检查与 readiness probe、按资源或自定义指标自动扩缩、按负载形态选 workload 类型、用 Operator + CRD 封装复杂应用。
