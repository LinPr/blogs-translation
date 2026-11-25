# LitmusChaos 日记：KubeCon + CloudNativeCon North America 2022

> 原文标题：The LitmusChaos Diary from KubeCon + CloudNativeCon North America 2022
> 原文链接：https://www.cncf.io/blog/2022/11/23/the-litmuschaos-diary-from-kubecon-cloudnativecon-north-america-2022/
> 发布日期：2022-11-23

---

## 核心要点

- 大会首日（10 月 24 日）的 Litmus 项目会议上宣布 Litmus 3.0 Beta 发布，目标是让项目更轻（leaner）、更稳（robust）、对开发者更友好。
- 10 月 25 日举办首届 Chaos Day：这是 KubeCon 上第一个专门面向混沌工程的 CNCF 同场活动，由 Harness 赞助，Uma Mukkara 的主题演讲围绕混沌成熟度模型展开。
- 三家用户分享了落地细节：HCL Software 扩展 Litmus 测试云端节点池级故障、Dow Jones 用 Litmus API 基于标签自动注入混沌、Vulk Coop 用 Litmus 强化 CNF Resilience 测试套件。
- 10 月 26 日 FIS 的案例分享说明金融机构如何用 Litmus 保障关键业务韧性；10 月 27 日 Litmus 与 Testkube、Iter8 的集成被提及。
- 10 月 28 日维护者 track 的分享聚焦「混合目标」场景，即同一套混沌实验同时覆盖传统环境与云原生环境。
- 项目同时以 CNCF Chaos Engineering WG 成员身份在 TAG App Delivery 会议上推进云原生混沌工程白皮书的编写。

## 导读

这是一篇按天记录的参会日记，作者是 LitmusChaos 维护者 Karthik Satchitanand。五天里发生了四类事：3.0 Beta 发布、首届 Chaos Day 同场活动、用户案例（HCL、Dow Jones、Vulk Coop、FIS）、以及与其他开源项目（Testkube、Iter8）的集成推进。它的价值不在技术细节，而在于把「一个 CNCF 项目在大会周里到底做了什么」摊开给你看——发布节奏、社区运营、跨项目协作三件事是同时进行的。

---

## 引言

与往届没什么不同，2022 年在底特律举办的 KubeCon NA 对 LitmusChaos 项目来说是相当热闹的一届。围绕这个项目以及混沌工程本身的关注度持续增长，这一点最直接地体现在相关演讲的数量与多样性上！

考虑到会议周里每一天都有重要的事情发生，团队干脆决定把更新写成日记的形式！那么，下面就开始了……

{{< figure src="/images/posts/cncf/275-the-litmuschaos-diary-from-kubecon-cloudnativecon-north-america-2022/01-week-timeline.svg" caption="LitmusChaos 在 KubeCon NA 2022 的一周：从 3.0 Beta 发布、首届 Chaos Day，到用户案例、跨项目集成与维护者分享。" >}}

## 10 月 24 日，周一

现在再说「CNCF 项目的周期是按 KubeCon 来计算的」已经不算玩笑了！遵循传统，我们在参与人数众多的项目会议上宣布了 3.0 Beta 的发布。为这个下一个大版本设定的目标——让 Litmus 更**轻**、更**稳**、对开发者更**友好**——在社区里引起了很好的共鸣。Litmus 3.0 将在接下来几个月里保持 Beta 状态，以便我们吸收社区反馈。

前往[讨论板](https://github.com/litmuschaos/litmus/discussions/3801)告诉我们，你对这个新大版本正在做的事情有什么想法！

## 10 月 25 日，周二

Litmus 的维护者与用户社区的成员参加了 KubeCon 上首个专门面向混沌工程的 CNCF 同场活动，名字很贴切——***Chaos Day***，由 Harness 赞助。自 2018 年哥本哈根 KubeCon 上公布以来，这个项目确实走了很远，如今已经能带动一整天、会前举办的云原生混沌庆典。[Umasankar Mukkara](https://twitter.com/Uma_Mukkara) 以一场[富有洞见的主题演讲](https://docs.google.com/presentation/d/1mzaNKL7AogcLiD3xck4jlenE1c0EKoiXJAlw5eOodGU/edit#slide=id.g166ca854cf2_0_5)开场，内容充满混沌迷思的破除、预测，以及为组织构建混沌成熟度模型的有价值建议。

图 1：Uma 主题演讲中的混沌成熟度模型

接着是一些精彩的用户故事。[Bianca Jiang](https://twitter.com/BiancaJiang) 讲了 **HCL Software** 如何[扩展 Litmus 来测试云端的节点池级故障](https://docs.google.com/presentation/d/1nfRHLelP3bZHOl5CQ1r3-0vzH_g9a7ofapys5S3Yn0s/edit#slide=id.g1717449eece_2_103)，[Crystal Lam](https://twitter.com/crystalight16) 详细说明了 **Dow Jones** 如何利用 Litmus API 的能力，按他们的分类标签[对应用自动化注入混沌](https://drive.google.com/file/d/1JJRrpnp2y99K6zU2dYwNJ5RsGzz8dv19/view?usp=sharing)，来自 **Vulk Coop** 的 [Drew Bently](https://twitter.com/cnfcert) 则讨论了如何用 Litmus 混沌实验来强化 [CNF Resilience 套件](https://drive.google.com/file/d/100wHbW99cg7vTqILfvSyxVBls1_RDpFH/view?usp=sharing)。

图 2：Dow Jones 围绕混沌结果做的创新仪表盘

Chaos Day 上还有更多关于最佳实践的演讲、关于混沌实践挑战的讨论，甚至还有一些趣味问答，为一届成功的活动收尾。

敬请期待一篇总结这些收获的详细文章！

行程上另一件重要的事是 TAG App Delivery 项目会议。作为 CNCF 混沌工程工作组（Chaos Engineering WG）的成员，我们汇报了工作组计划的进展，并讨论了加快云原生混沌工程白皮书编写的安排。这个工作组是一个很好的机会，让大家携手为刚开始接触云原生混沌工程、或正在寻找相关资料的人打造高质量内容。背景与章程可以看[这里](https://github.com/cncf/chaosengineering-wg)！

## 10 月 26 日，周三

大会开幕，我们的展台人气还不错（随着时间推移越来越热！），不断有人要求看 demo（以及要功能 :-P）。KubeCon 的好处之一，就是它是团结社区、见到项目朋友的好平台。

这一天还有来自 Fidelity Information Services（FIS）的案例研究，主题是[混沌工程在金融科技领域的应用](https://www.youtube.com/watch?v=hcJ3QOA6ftI)，由 [Raj Vadheraju](https://twitter.com/vadheraju) 和 [Neelanjan Manna](https://twitter.com/NeelanjanManna) 主讲。演讲详细讲了 Raj 和他的团队如何制定混沌工程方法，并成功借助 Litmus 保障其关键业务服务的韧性。

[Chaos Engineering Applied To the FinTech Domain – Rajeshwar Vadheraju, FIS & Neelanjan Manna](https://youtu.be/hcJ3QOA6ftI)

图 3：在 KubeCon 上遇到 CNCF 里默默无闻的 Litmus 英雄们

## 10 月 27 日，周四

更多提问、更多对混沌工程的倡导，以及关于与其他开源项目潜在集成的讨论！

作为项目成员，我们一直认为，能够从更广泛、更多样的测试套件触发混沌实验，并以统一方式可视化结果，具有很大价值。[Testkube](https://testkube.io/) 项目的成员也表达了同样的看法，他们构建了一个很酷的 Kubernetes 原生测试管理与执行框架。集成工作正在进行中，应该能帮助 Kubernetes 社区把所有类型的测试纳入同一个体系。

说到集成，Sri Parthasarathy（IBM）和 Shubham Chaudhary（Harness）介绍了如何把 [Iter8](https://iter8.tools/0.11/) 与 LitmusChaos 一起用来[验证 SLO](https://www.youtube.com/watch?v=aeTCYm1x-co)。这场演讲讨论了一种统一的 SLO 验证方法：无论应用是集群内还是对外暴露、实现的是 HTTP 还是 gRPC 端点、使用内置还是自定义的 Kubernetes 资源、采用何种类型的水平或垂直自动扩缩容，以及通过任何 CD/GitOps 流程部署。

[Unified Chaos Injection And SLO Validation… – Srinivasan Parthasarathy & Shubham Chaudhary](https://youtu.be/aeTCYm1x-co)

> 💡 **译注**：为什么「统一 SLO 验证」这件事要专门拿出来讲？混沌实验本身只能证明「我制造了故障」，却回答不了「这次故障是否让用户感知到变差」。Iter8 负责在故障注入期间持续测量延迟、错误率等指标并与 SLO 阈值比对，Litmus 负责在合适时机注入故障——两者拼起来，混沌实验才从「折腾集群」变成「有判据的韧性验证」。这也是把混沌工程接进 CI/CD 时缺的那一环。

## 10 月 28 日，周五

最后一天午餐后的场次，主题是[面向混合目标的 LitmusChaos 混沌工程](https://www.youtube.com/watch?v=BZL-ngvbpbU)，由 Uma Mukkara 和本文作者（[Karthik Satchitanand](https://twitter.com/ksatchit)）主讲，上座率超出预期！作为维护者 track 的演讲，我们把传统混沌实验流程的各环节拼在一起，说明 Litmus 如何支撑这套流程，并强调它在混合基础设施环境中的价值。最后以路线图的预告和对社区的致谢结束了我们的大会。

[Chaos Engineering For Hybrid Targets With LitmusChaos – Uma Mukkara, Karthik S & Prithvi Raj](https://youtu.be/BZL-ngvbpbU)

## 结语

KubeCon 总是让我们惊叹，每一届都充满值得学习的东西。希望这篇博文能提升你对混沌工程的兴趣，加入我们不断壮大的社区！

加入 [Kubernetes Slack](https://kubernetes.slack.com/messages/CNXNB0ZTN) 里的 #litmus 频道。为 LitmusChaos 做贡献，并在 [GitHub](https://github.com/litmuschaos/litmus) 上分享你的反馈。如果你喜欢 LitmusChaos，欢迎成为众多点星者之一（[这里](https://github.com/litmuschaos/litmus/stargazers)）。

---

## 总结

- **发布节奏跟着大会走**：3.0 Beta 选在 KubeCon 的项目会议上宣布，这是 CNCF 项目获取最大注意力的惯常做法，也解释了为什么 Beta 期要「几个月」——下一届大会前需要把反馈收完。
- **Chaos Day 是一个信号**：混沌工程从「一个项目的实验功能」发展成有独立同场活动的领域，说明它在 CNCF 生态里已经具备足够的用户基数与厂商投入。
- **用户案例的三种切入方式值得参考**：HCL 在基础设施层（节点池故障）、Dow Jones 在应用层（按标签批量注入）、Vulk Coop 在合规测试套件层（CNF Resilience），对应三种不同的落地动机。
- **集成是这类项目的主要增长方式**：Testkube 补测试编排、Iter8 补 SLO 判据，Litmus 自己不必什么都做——这是 CNCF 生态里工具型项目的典型协作模式。
- **「混合目标」是差异化点**：把混沌实验同时覆盖传统基础设施与云原生环境，是 Litmus 相对只做 Kubernetes 的方案更宽的适用面。
