# SIG etcd 聚焦：数据存储为何需要一个独立的 SIG

> 原文标题：Spotlight on SIG etcd
> 原文链接：https://kubernetes.io/blog/2025/03/04/sig-etcd-spotlight/
> 发布日期：2025-03-04
> 原文作者：Frederico Muñoz (SAS Institute)

---

## 核心要点

- SIG etcd 成立的核心动因是 etcd 曾同时遭遇维护者更替与可靠性问题，而它又是 Kubernetes 唯一的数据存储。
- 成为 SIG 之后 etcd 引入了 KEP（Kubernetes Enhancement Proposal）与 PRR（Production Readiness Review）流程，功能开发与发布节奏都变得可预期。
- 最实在的收益是把 Kubernetes 的测试基础设施搬了过来：Prow 与 TestGrid 让 etcd 的 CI 与 GitHub 默认工具不可同日而语，也让 K8s 贡献者更容易顺手帮 etcd。
- 社区活跃度在回升：独立 PR 作者数近期创下历史新高，全仓库整体贡献趋势同步向好。
- 优先级排序明确：可靠性第一，其次是好用与易运维，长期目标是让 etcd 成为**独立于 Kubernetes** 的基础设施管理方案。
- 与 SIG API Machinery、SIG Cluster Lifecycle、SIG Scalability、SIG Testing 协作最紧密，etcd Operator 工作组是与 Cluster Lifecycle 共同孵化的产物。

## 导读

这是一篇访谈，四位 SIG etcd 的负责人（James Blair、Marek Siarkowicz、Wenjia Zhang、Benjamin Wang）回答了三个问题：这个 SIG 为什么会被创建、办成 SIG 之后到底改变了什么、以及接下来要往哪走。回答里最有价值的部分不是「我们要做更多功能」，而是流程层面的迁移——KEP、PRR、Prow、TestGrid 这些 Kubernetes 已经磨了多年的机制被搬到 etcd 上，直接改变了后者的贡献曲线。此外，文中对「etcd 不只属于 Kubernetes」的表述值得注意：这是 etcd 项目定位的一次明确转向。

在这次 SIG etcd 聚焦中，我们与 [James Blair](https://github.com/jmhbnz)、
[Marek Siarkowicz](https://github.com/serathius)、[Wenjia Zhang](https://github.com/wenjiaswe)
和 [Benjamin Wang](https://github.com/ahrtr) 聊了聊，想更多了解这个 Kubernetes 特别兴趣小组。

## 介绍 SIG etcd

**Frederico：你们好，感谢拨冗。我们先从自我介绍开始吧，能否谈谈你们自己、你们的角色，以及是怎么参与进 Kubernetes 的？**

**Benjamin：** 大家好，我是 Benjamin。我是 SIG etcd 的技术负责人（Tech Lead），也是 etcd 的
maintainer 之一。我在 VMware 工作，它属于 Broadcom 集团。我参与 Kubernetes、etcd 和 CSI
（[Container Storage Interface](https://github.com/container-storage-interface/spec/blob/master/spec.md)）
既是出于工作，也是出于对开源的极大热情。我从 2020 年起就在做 Kubernetes、etcd（以及 CSI）
相关的工作。

**James：** 大家好，我是 James，SIG etcd 的 co-chair，也是 etcd maintainer。我在 Red Hat
担任 Specialist Architect，帮助人们采纳云原生技术。我在 2019 年进入 Kubernetes 生态。
大概在 2022 年底，我注意到 etcd 社区和这个项目需要帮助，于是尽可能多地开始贡献。我们社区
里有句话叫「你为技术而来，为人们而留」：对我来说这完全是真的，到目前为止这是一段美妙的
旅程，我很期待继续支持我们的社区向前走。

**Marek：** 大家好，我是 Marek，SIG etcd 的 lead。在 Google，我负责 GKE 的 etcd 团队，
确保所有 GKE 用户获得稳定可靠的体验。我的 Kubernetes 之旅始于
[SIG Instrumentation](https://github.com/kubernetes/community/tree/master/sig-instrumentation)，
在那里我创建并领导了
[Kubernetes 结构化日志工作](https://kubernetes.io/blog/2020/09/04/kubernetes-1-19-introducing-structured-logs/)。
我目前仍是 [Kubernetes Metrics Server](https://kubernetes-sigs.github.io/metrics-server/)
的主要项目负责人，它为 Kubernetes 中的自动伸缩提供关键信号。我在 3 年前开始做 etcd，
大约就在 3.5 版本发布前后。我们遇到过一些挑战，但我很高兴看到 etcd 现在处于前所未有的
可扩展与可靠水平，贡献数量也是项目历史最高。我热衷于分布式系统、极限编程和测试。

**Wenjia：** 大家好，我叫 Wenjia，是 SIG etcd 的 co-chair，也是 etcd 的 maintainer 之一。
我在 Google 担任工程经理，负责 GKE（Google Kubernetes Engine）和 GDC（Google Distributed
Cloud）。我从 Kubernetes v1.10 和 etcd v3.1 发布时期就开始做开源 Kubernetes 与 etcd 相关
工作。我参与 Kubernetes 是因为工作，但让我留在这个领域的是容器编排技术的魅力，更重要的
是那些了不起的开源社区。

## 成为一个 Kubernetes 特别兴趣小组（SIG）

**Frederico：很好，谢谢。我想从 SIG 本身的起源说起：SIG etcd 是一个非常年轻的 SIG，能否简要回顾一下它成立的历史和原因？**

**Marek：** 当然！SIG etcd 之所以成立，是因为 etcd 是 Kubernetes 的关键组件，充当它的数据
存储。然而 etcd 当时面临着维护者更替和可靠性问题等挑战。
[创建一个专门的 SIG](https://etcd.io/blog/2023/introducing-sig-etcd/) 让我们能专注于解决
这些问题、改进开发与维护流程，并确保 etcd 与云原生生态同步演进。

**Frederico：那么成为 SIG 之后，事情是否符合预期？更进一步说，你刚才提到的那些动机是否得到了回应，回应到什么程度？**

**Marek：** 总体上是积极的改变。成为 SIG 给 etcd 的开发带来了更多结构与透明度。我们采纳了
Kubernetes 的流程，比如 KEP（[Kubernetes Enhancement Proposals](https://github.com/kubernetes/enhancements/blob/master/keps/README.md)）
和 PRR（[Production Readiness Reviews](https://github.com/kubernetes/community/blob/master/sig-architecture/production-readiness.md)），
这改善了我们的功能开发和发布周期。

> 💡 **译注**：这里说的不只是「多写文档」。KEP 强制把「做什么、为什么、如何回滚」在编码前
> 写清并公开评审，PRR 则要求功能在毕业前回答可扩展性、可观测性、升级与回滚路径等问题。
> 对 etcd 这类「坏一台就坏一个集群」的组件来说，这套流程的价值在于把隐性风险显性化，
> 而不是加快交付——这也是为什么下一条里 Marek 最看重的是测试基础设施而不是功能数量。

**Frederico：除此之外，你认为成为 SIG 带来的最大收益是什么？**

**Marek：** 对我来说最大的收益是采纳了 Kubernetes 的测试基础设施，比如
[Prow](https://docs.prow.k8s.io/) 和 [TestGrid](https://testgrid.k8s.io/) 这类工具。对于 etcd
这样的大型项目，GitHub 的默认工具根本没法比。拥有已知的、易用的、清晰的工具对 etcd 是
巨大的提升，因为它让 Kubernetes 的贡献者更容易顺手帮助 etcd。

**Wenjia：** 完全同意，虽然挑战依然存在，但 SIG 的结构为解决这些问题提供了坚实的基础，
并确保 etcd 作为 Kubernetes 生态关键组件能够继续成功。

SIG etcd 成功的另一个关键方面是它对社区的积极影响，这一点我想特别强调。Kubernetes 的 SIG
结构为 etcd 贡献者创造了一个友好的环境，带来了来自更广泛 Kubernetes 社区参与度的提升。
我们与
[SIG API Machinery](https://github.com/kubernetes/community/blob/master/sig-api-machinery/README.md)、
[SIG Scalability](https://github.com/kubernetes/community/tree/master/sig-scalability)、
[SIG Testing](https://github.com/kubernetes/community/tree/master/sig-scalability)、
[SIG Cluster Lifecycle](https://github.com/kubernetes/community/tree/master/sig-cluster-lifecycle)
等其他 SIG 有了更多协作。

这种协作有助于确保 etcd 的开发与更广泛的 Kubernetes 生态需求保持一致。在 SIG etcd 与
SIG Cluster Lifecycle 的共同努力下成立的
[etcd Operator 工作组](https://github.com/kubernetes/community/blob/master/wg-etcd-operator/README.md)
就是这种成功协作的典范，体现了双方改善 etcd 在 Kubernetes 内运维体验的共同承诺。

**Frederico：既然你提到协作，最近几个月你们在贡献者和社区参与方面有没有看到变化？**

**James：** 有的——正如我们的
[独立 PR 作者数据](https://etcd.devstats.cncf.io/d/23/prs-authors-repository-groups?orgId=1&var-period=m&var-repogroup_name=All&from=1422748800000&to=1738454399000)
所示，我们最近在 3 月创下历史新高，并且趋势向好：

此外，看我们的
[所有 etcd 项目仓库的整体贡献](https://etcd.devstats.cncf.io/d/74/contributions-chart?orgId=1&from=1422748800000&to=1738454399000&var-period=m&var-metric=contributions&var-repogroup_name=All&var-country_name=All&var-company_name=All&var-company=all)
也能观察到积极的趋势，显示 etcd 项目活跃度正在回升：

## 前路

**Frederico：这很能说明问题，谢谢。就近期的未来而言，SIG etcd 当前的优先级是什么？**

**Marek：** 可靠性始终是第一位的——我们必须确保 etcd 稳如磐石。我们也在努力让 etcd 对运维
人员更易使用、更易管理。此外，我们的目标是让 etcd 成为基础设施管理的一个可行的独立方案，
而不只是服务于 Kubernetes。当然还有扩展性——我们要确保 etcd 能应对云原生世界不断增长的
需求。

**Benjamin：** 我同意可靠性应当始终是我们最重要的指导原则。我们不仅要保证正确性，还要保证
兼容性。此外，我们应当持续努力提升 etcd 的可理解性与可维护性。我们的重心应当放在解决社区
最关心的痛点上。

**Frederico：有没有哪些具体的 SIG 是你们紧密合作的？**

**Marek：** 肯定是 SIG API Machinery——他们掌管 etcd 所存数据的结构，所以我们一直在协作。
还有 SIG Cluster Lifecycle——etcd 是 Kubernetes 集群的关键部分，所以我们在新成立的 etcd
operator 工作组上协作。

**Wenjia：** 除了 Marek 提到的 SIG API Machinery 和 SIG Cluster Lifecycle，SIG Scalability
和 SIG Testing 也是我们紧密合作的另一个组。

**Frederico：从更宏观的角度看，在不断演进的云原生格局中，你会如何列出 SIG etcd 的关键挑战？**

**Marek：** 处理关键数据时，可靠性永远是一个挑战。云原生世界演进得太快，为满足这些需求而
做的扩展是一项持续的工作。

## 参与进来

**Frederico：我们的对话快结束了，对于对 etcd 感兴趣的人，他们可以如何参与？**

**Marek：** 我们非常欢迎他们！最好的入手方式是参加我们的
[SIG etcd 会议](https://github.com/kubernetes/community/blob/master/sig-etcd/README.md#meetings)、
关注 [etcd-dev 邮件列表](https://groups.google.com/g/etcd-dev)上的讨论，以及查看我们的
[GitHub issues](https://github.com/etcd-io/etcd/issues)。我们一直在寻找愿意评审提案、测试
代码、贡献文档的人。

**Wenjia：** 我很喜欢这个问题 😀 。对 SIG etcd 感兴趣的人有很多种参与方式，都能带来改变。
以下是几个你可以帮忙的关键领域：

**代码贡献**：

- *修 bug*：处理 etcd 代码库中已有的 issue。可以从标有「good first issue」或「help wanted」
  的 issue 入手，找到适合新人的任务。
- *功能开发*：参与新功能和增强的开发。看看 etcd 的 roadmap 与讨论，了解正在规划什么、
  你的技能适合在哪里。
- *测试与代码评审*：通过编写测试、评审代码变更和提供反馈，帮助保证 etcd 的质量。
- *文档*：通过补充新内容、澄清已有信息或修正错误来改进
  [etcd 的文档](https://etcd.io/docs/)。清晰完整的文档对用户和贡献者都至关重要。
- *社区支持*：在论坛、邮件列表或 [Slack 频道](https://kubernetes.slack.com/archives/C3HD8ARJ5)
  上回答问题。帮助他人理解和使用 etcd 是很有价值的贡献。

**入门**：

- *加入社区*：先从加入 Slack 上的 etcd 社区、参加 SIG 会议、关注邮件列表开始。这有助于你
  熟悉这个项目、它的流程以及参与其中的人。
- *找一位导师*：如果你是开源或 etcd 的新手，可以考虑找一位能指导你、给你支持的导师。
  请保持关注！我们第一期导师计划非常成功，接下来还会有新一轮导师计划。
- *从小处着手*：不要害怕从小贡献开始。即便只是修一个文档里的错别字，或提交一个简单的
  bug 修复，都是很好的参与方式。

通过为 etcd 做贡献，你不仅在帮助改进云原生生态中的关键一环，也会收获宝贵的经验与技能。
所以，动手参与进来吧！

**Frederico：太好了，谢谢。最后，你们想给其他新成立的 SIG 一句什么建议？**

**Marek：** 当然！我的建议是拥抱更大社区已经确立的流程，优先与其他 SIG 协作，并专注于
建设一个强大的社区。

**Wenjia：** 以下是我在自己的开源旅程中觉得很有帮助的几个小建议：

- *有耐心*：开源开发需要时间。如果你的贡献没有被立即接受，或者遇到困难，不要气馁。
- *保持尊重*：etcd 社区重视协作与尊重。留意他人的意见，一起努力达成共同目标。
- *享受乐趣*：为开源做贡献应该是愉快的。找到你感兴趣的方向，以你感到充实的方式贡献。

**Frederico：用这种方式结束这次聚焦再好不过了，谢谢大家！**

---

想了解更多信息与资源，请查看：

1. etcd 网站：<https://etcd.io/>
2. etcd GitHub 仓库：<https://github.com/etcd-io/etcd>
3. etcd 社区：<https://etcd.io/community/>

本文是[原文](https://www.kubernetes.dev/blog/2025/02/19/sig-etcd-spotlight)的镜像。

## 总结

- **SIG 化解决的是「项目治理」而不是「技术债」**：etcd 面对的是维护者流失与可靠性下滑，Kubernetes 的 SIG 结构给它的第一份礼物不是代码，而是 KEP、PRR、Prow、TestGrid 这套可复用的制度。
- **测试基础设施的杠杆最大**：把 CI 从 GitHub 默认工具换到 Prow/TestGrid，让 etcd 的验证流程与 Kubernetes 同构，K8s 贡献者能零成本顺手改 etcd——这是贡献曲线回升的重要背景。
- **定位在往「通用基础设施」挪**：Marek 明确说目标是让 etcd 成为基础设施管理的**独立**方案，而不只是 Kubernetes 的数据存储，这会影响未来的 API 与运维形态。
- **可靠性优先于功能**：四位负责人给出的优先级高度一致——可靠性、兼容性、可理解/可维护，然后才谈扩展性与新特性。
- **参与门槛被刻意压低**：会议、etcd-dev 邮件列表、Slack、`good first issue`、导师计划，这些都是「从零到第一个 PR」的现成路径，文档与测试同样被算作有效贡献。
