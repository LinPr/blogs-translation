# 一次一个 KEP，持续改进 Kubernetes

> 原文标题：Enhancing Kubernetes one KEP at a Time
> 原文链接：https://kubernetes.io/blog/2022/08/11/enhancing-kubernetes-one-kep-at-a-time/
> 发布日期：2022-08-11
> 原文作者：Ryler Hockenbury (Mastercard)

---

## 核心要点

- Kubernetes v1.24 包含 46 个增强特性（enhancement），全部在 4 个月的发布周期内完成协调与交付。
- 发布团队约 30 人，分为 Bug Triage、CI Signal、Enhancements、Release Notes、Communications、Docs 六个子团队。
- 每个新特性都需要一份 KEP（Kubernetes Enhancement Proposal），在 `k/enhancements` 仓库通过 PR 流程提交与评审，按 alpha → beta → stable 逐级毕业。
- 一个发布周期开始时通常有 60–90 个 opt-in 的增强特性，最终只有约 60%–70% 能进入正式版本。
- 增强特性子团队卡两个里程碑：enhancements freeze（KEP 完整性，需含 PRR 与测试计划）与 code freeze（所有 PR 合并进 k/k）。
- 加入方式是申请 release team shadow，每次发布约 25 个名额，申请通知在 4 月中、7 月中、12 月中前后发到 Kubernetes Dev Mailing List。

## 导读

特性是怎么进到 Kubernetes 里的？答案不是「有人提了个 PR」，而是一条从 KEP 撰写、社区评审、增强特性子团队跟踪、两道冻结关卡，到代码合并与文档交付的流水线。本文由 1.24 发布团队的 enhancements 负责人撰写，把这个过程拆得相当具体：opt-in 有多少、多少会掉队、什么时候判「at risk」、冻结那天到底在检查什么。读完你会知道为什么一个特性「代码写完了」还进不了发布，也会知道怎么以 shadow 身份参与下一次发布。

---

你知道 Kubernetes v1.24 里有 [46 个增强特性](https://kubernetes.io/blog/2022/05/03/kubernetes-1-24-release-announcement/)吗？在 4 个月的发布周期里塞进这么多新功能，是件大事。Kubernetes 发布团队负责协调发布的所有后勤——从修复不稳定的测试（test flakes）到发布更新后的文档。工作量巨大，但他们每次都能交付。

发布团队大约 30 人，分属六个子团队：Bug Triage、CI Signal、Enhancements、Release Notes、Communications 和 Docs。每个子团队负责发布的一个组成部分。本文聚焦增强特性（enhancements）子团队的角色，以及你可以如何参与。

## 增强特性子团队是什么？

好问题。我们马上讲到，但先说说 Kubernetes 里的特性是怎么被管理的。

每个新特性都需要一份 [Kubernetes Enhancement Proposal](https://github.com/kubernetes/enhancements/blob/master/keps/README.md)——简称 KEP。KEP 是一份小而结构化的设计文档，提供了提出和协调新特性的方式。KEP 作者要描述动机、设计（以及备选方案）、风险和测试，然后由社区成员提供反馈以建立共识。

KEP 通过 [k/enhancements 仓库](https://github.com/kubernetes/enhancements)上的 pull request（PR）流程提交和更新。特性从 alpha 起步，随着成熟度提高，经过毕业流程走向 beta 和 stable。举例来说，这里有一份关于 [Windows Server 上的特权容器支持](https://github.com/kubernetes/enhancements/blob/master/keps/sig-windows/1981-windows-privileged-container-support/kep.yaml)的 KEP，很不错。它在 Kubernetes v1.22 以 alpha 引入，在 v1.23 毕业到 beta。

现在回到刚才的问题——增强特性子团队负责协调每个发布周期中 KEP 的生命周期跟踪。每份 KEP 都必须满足一组要求，才能获准进入某个发布。增强特性子团队逐项核验每份 KEP 的每条要求，并跟踪其状态。

在一个发布周期开始时，[Kubernetes 各特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）会提交他们的增强特性以 opt-in 到该发布。一个典型的发布在开始时可能有 60 到 90 个增强特性。发布过程中，许多会掉队——有些没能完全满足 KEP 的要求，有些没在代码里完成实现。大约 60%–70% 的 opt-in KEP 会进入最终版本。

## 增强特性子团队做什么？

又一个好问题，继续问！增强特性团队在每个发布周期中介入两个关键里程碑：enhancements freeze（增强特性冻结）和 code freeze（代码冻结）。

### Enhancements Freeze（增强特性冻结）

增强特性冻结是一份 KEP 必须完成的截止时间，完成才能让对应特性进入某个发布。它是一道质量关卡，用来强制大家在维护和更新 KEP 上保持一致。最受关注的要求有两条：(1) [生产就绪评审](https://github.com/kubernetes/community/blob/master/sig-architecture/production-readiness.md)（PRR），以及 (2) 一份[符合模板的 KEP 文件](https://github.com/kubernetes/enhancements/tree/master/keps/NNNN-kep-template)，其中包含完整的测试计划和毕业标准。

增强特性子团队通过 GitHub 上 KEP issue 的评论与每位 KEP 作者沟通。第一步是核验状态、检查是否满足要求。满足要求后 KEP 会被标记为 tracked；否则被视为 at risk。如果增强特性冻结生效时某份 KEP 仍处于 at risk，它就会被从该发布中移除。

这个阶段通常是增强特性子团队最忙的时候：要梳理的 KEP 数量很大，而且每份 KEP 可能要反复查看多次，才能确认是否满足要求。

{{< figure src="/images/posts/kubernetes/444-enhancing-kubernetes-one-kep-at-a-time/01-release-gates.svg"
    caption="一个增强特性从 opt-in 到进入正式版本要过的关卡：enhancements freeze 卡 KEP 完整性，code freeze 卡 PR 是否全部合并，任一关卡没过就被移出该次发布。" >}}

### Code Freeze（代码冻结）

代码冻结是所有增强特性的实现截止时间。到这个时间点，如果该特性需要代码改动或更新，代码必须已经实现、评审并合并完成。发布周期的后三分之一专注于稳定代码库——修复不稳定的测试、解决各类回归、准备文档——而所有这些步骤都必须以代码就位为前提。

增强特性子团队会核验某个增强特性的所有 PR 是否都已合并进 [Kubernetes 代码库](https://github.com/kubernetes/kubernetes)（k/k）。在此期间，子团队会联系 KEP 作者，弄清哪些 PR 属于这份 KEP，核验这些 PR 已合并，然后更新 KEP 的状态。如果代码未能在代码冻结截止前全部合并，该增强特性会被从发布中移除。

> 💡 **译注**：为什么要有两道冻结，而不是一道？因为它们是两种性质完全不同的失败模式。enhancements freeze 检查的是「设计是否说清楚了」——PRR、测试计划、毕业标准，本质上是让评审在代码开写之前就发现问题，避免几十人写到最后才发现方向错了。code freeze 检查的是「实现是否真的落进去了」——它防的是那种 KEP 写得漂亮、PR 却散在多个仓库里没合完的情况。分成两道关卡，等于把「设计债」和「实现债」分别逼到两个明确的时间点上偿还。

## 我怎样才能加入发布团队？

很高兴你问。最直接的方式是申请成为 [release team shadow](https://github.com/kubernetes/sig-release/blob/master/release-team/shadows.md)。Shadow 是一种上手实操的学徒角色，目的是把个人培养成发布团队的领导者。许多 shadow 岗位是非技术性的，不要求你此前对 Kubernetes 代码库有过贡献。

Kubernetes 每年发布 3 个版本，每次约 25 个 shadow 名额，发布团队始终需要愿意贡献的人。每个发布周期开始前，发布团队会开放 shadow 项目的申请。申请上线后会发布在 [Kubernetes Dev Mailing List](https://groups.google.com/a/kubernetes.io/g/dev) 上。你可以订阅该列表的通知（或者定期去看一眼！）来关注申请何时开放。通告通常在 4 月中、7 月中和 12 月中发出——大致是每次发布开始前一个月。

## 我怎样才能了解更多？

如果你对 Kubernetes 发布各子团队的具体情况好奇，请看[角色手册](https://github.com/kubernetes/sig-release/tree/master/release-team/role-handbooks)。这些手册记录了每个子团队的后勤工作，包括按周拆解的子团队活动。想更深入地了解每个团队，这是极好的参考资料。

你也可以看看发布相关的 Kubernetes Slack 频道——尤其是 #release、#sig-release 和 #sig-arch。这些频道里有围绕发布诸多方面的讨论和更新。

本文是[原文](https://www.k8s.dev/blog/2022/08/11/enhancing-kubernetes-one-kep-at-a-time/)的镜像。

---

## 总结

- **46 个特性背后是一条固定流水线**：KEP 提案 → SIG opt-in → 增强特性跟踪 → 两道冻结 → 代码合并 → 文档与发布说明。数量看起来惊人，但每个特性走的都是同一条路。
- **60%–70% 的存活率是设计出来的**：opt-in 阶段宽松（60–90 个），冻结阶段严格，掉队是常态而非事故。理解这一点，才不会把「我的 KEP 被移出发布」当成针对个人。
- **两道冻结各管一件事**：enhancements freeze 管设计与测试计划是否完备（PRR + KEP 文件），code freeze 管 PR 是否全部合并。错过前者是设计债，错过后者是实现债。
- **「at risk」是一个可执行的信号**：它意味着还有明确的待办没做完，而不是模糊的「可能有问题」；冻结日仍为 at risk 就会被直接移出。
- **入门门槛比想象中低**：shadow 岗位很多不要求代码贡献，每年 3 次机会、每次约 25 个名额，申请窗口在发布前约一个月。
