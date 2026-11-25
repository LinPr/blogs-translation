# KubeCon + CloudNativeCon Europe 2023 上的环境可持续性

> 原文标题：Environmental sustainability at KubeCon + CloudNativeCon Europe 2023
> 原文链接：https://www.cncf.io/blog/2023/06/08/environmental-sustainability-at-kubecon-cloudnativecon-europe-2023/
> 发布日期：2023-06-08
> 原文作者：Leonard Pahlke、Kristina Devochko、Niki Manoledaki

---

## 核心要点

- KubeCon + CloudNativeCon Europe 2023 是当时欧洲规模最大的开源会议：**10000+ 现场、5000+ 线上**参会者，演讲分布在 20 个 track。
- 环境可持续性第一次成规模地进入主舞台——多场 keynote 与 breakout 演讲直接讨论能耗、碳排放，以及云应用与基础设施的整体环境影响。
- CNCF 环境可持续性技术咨询组（TAG ENV）按四类归档了大会相关演讲：调度/扩缩容与资源调优、可持续性入门、企业用例、可观测性，每场都附 sched 页面与 YouTube 录像。
- 技术主线有三条：基于 eBPF 的 **Kepler** 做能耗计量、**KEDA** 做碳感知扩缩容、**TuneD + Kubernetes Power Manager** 做节点级功耗调优。
- TAG ENV 的公开会议每月两次、对所有人开放，新贡献者可从 GitHub 仓库与 Slack `#tag-env-sustainability` 频道加入。

## 导读

这是一篇由 TAG ENV 三位成员合写的会后综述，回答的是「一场以 Kubernetes 为中心的大会，到底把可持续性讲到了什么程度」。文章不做技术论证，而是把 KubeCon EU 2023 上与可持续性相关的演讲按主题归档、把录像链接整理成可补课的清单，再让社区成员用第一人称讲各自在场内场外的见闻。对读者的价值在于：它既是那份「该补哪几场演讲」的索引，也是一份判断这个领域成熟度的现场样本——话题已经从「要不要关心」推进到「怎么计量、怎么调度、怎么核算」。

KubeCon + CloudNativeCon Europe 2023 是当时欧洲规模最大的开源会议，现场参会者超过 10000 人、线上参会者超过 5000 人，众多公司参与，演讲主题横跨 20 个不同的 track。软件可持续性在这次大会上得到了格外突出的关注。看到它在多场 keynote 和 breakout 演讲中被搬上大舞台，令人印象深刻。能源消耗、碳排放，以及云应用与云基础设施的整体环境影响这些重要议题，都被放到了技术可持续性的语境下讨论。云原生社区对环境可持续性相关问题的认知正在加深。CNCF 环境可持续性技术咨询组（TAG ENV）的职责，就是与云原生社区一起支持、引导并推动这一进程。

TAG ENV 由一批志愿的开源贡献者组成，他们倡导云原生的环境可持续性。想进一步了解 TAG ENV，可以访问我们的网站 [tag-env-sustainability.cncf.io](http://tag-env-sustainability.cncf.io/) 和 GitHub 仓库 [github.com/cncf/tag-env-sustainability](http://github.com/cncf/tag-env-sustainability)。TAG 里的一切工作都对所有人开放，我们也欢迎新的贡献者。如果你对这个话题感兴趣，欢迎参加我们的公开会议——每月两次，日程可以在[这个日历](https://tockify.com/cncf.public.events/monthly?search=TAG%20Environmental%20Sustainability)里找到。另外，也请加入我们的 [CNCF Slack](https://slack.cncf.io/) 频道 [#tag-env-sustainability](https://cloud-native.slack.com/archives/C03F270PDU6)！

下面，我们回顾大会中关于环境可持续性的演讲，并收集 TAG ENV 社区对这次活动的看法。

> 💡 **译注**：TAG（Technical Advisory Group）是 CNCF 治理结构里的「技术咨询组」，与负责项目毕业投票的 TOC 不同——TAG 不决定项目去留，而是产出领域白皮书、成熟度模型、最佳实践这类「公共基础设施」，供项目和维护者参考。TAG ENV 之所以重要，是因为可持续性在很长一段时间里属于「每个团队都觉得该做、但没人负责」的横切关注点，需要一个中立组织把分散的度量口径和工具链收拢起来。

## KubeCon / CloudNativeCon EU 2023 上与环境可持续性相关的演讲

### Kubernetes 调度、扩缩容与资源调优

- **Power-Aware Scheduling in Kubernetes**（[sched](https://sched.co/1HyWC)，[录像](https://youtu.be/Wn0S6CTXGS4)）：这场演讲讨论了原生 Kubernetes scheduler 缺少功耗考量的问题——在数据中心里这会带来潜在的供电风险。演讲介绍了一个名为 power-aware scheduling 的新调度器特性，它通过施加功耗上限、优化 Pod 放置位置，来提升工作负载稳定性并保护大型 Kubernetes 集群的供电基础设施。这套增强的调度策略以插件形式实现，可以改善资源利用率与工作负载可靠性，并让服务器硬件与数据中心基础设施在 Kubernetes 集群里实现安全的扩容。
- **GreenCourier: Towards Sustainable Serverless Computing**（[sched](https://sched.co/1HyXM)，[录像](https://youtu.be/E02sFT5wqEw)）：这场演讲深入介绍了 GreenCourier——一个面向 Serverless Computing（Function-as-a-Service）的降碳方案，它为 Kubernetes 实现了一套智能调度策略，会考虑地理上互联的各集群的碳效率。演讲还讨论了 GreenCourier 如何与 Knative、Liqo 集成，以构建地理分布的 Kubernetes 多集群拓扑。
- **Building a Sustainable, Carbon-Aware Cloud: Scale Workloads and Reduce Emissions**（[sched](https://sched.co/1HyPo)，[录像](https://youtu.be/s7K7QkhWnFU)）：这场演讲探讨了在构建可持续云原生应用时「碳感知」这一概念，重点是借助 KEDA 项目实现主动扩缩容、降低 Kubernetes 工作负载的碳排放，而且不需要改动代码或工作负载。此外，演讲还讨论了这一方向的创新对业务场景与能源成本管理带来的收益。
- **Evolution of on-Node Adaptive Power Tuning**（[sched](https://sched.co/1Hycj)，[录像](https://youtu.be/_SqebJmYteQ)）：这场演讲强调了需要更自适应的节点内系统来优化资源使用、降低功耗与散热成本，并给出了一个愿景：把 TuneD 与 Kubernetes Power manager 结合起来，形成自适应的功耗调优模型，从而构建更智能、更高效的系统。

### 环境可持续性入门

- **Accelerate Sustainable Computing with Community Collaboration**（[sched](https://sched.co/1HyPf)，[录像](https://youtu.be/qRnhAex9aZI)）：这场演讲强调了开源协作在应对气候危机方面的潜力，探讨了遵循云原生思路的可持续计算如何推动高能效的技术进步，并强调上游社区在加速这些努力中的作用。
- **The State of Green Software + Cloud Native**（[sched](https://sched.co/1Hzd3)，[录像](https://youtu.be/VCIdFHhp4No)）：这场演讲带来了 CNCF 环境可持续性 TAG 的最新进展，讨论了云原生可持续性全景（landscape）、协作组织、云原生可持续性成熟度模型，剖析了其中的挑战并给出指引，同时介绍了可用于构建更可持续技术栈的云原生项目。
- **Be the Change Our Planet Seeks: How YOU Can Contribute to Running Environment-Friendly Workloads on Kubernetes**（[sched](https://sched.co/1HyW9)，[录像](https://youtu.be/ppe0ptZEcvw)）：这场演讲强调了可持续软件工程的重要性，展示了开发者和平台工程师可以如何以环境友好的方式使用 Kubernetes，并给出了把可持续原则应用到 Kubernetes 工作负载上的洞察、可执行步骤与实用建议。

### 企业用例

- **Minimizing Energy Consumption in Bare Metal K8s Clusters**（[sched](https://sched.co/1HybW)，[录像](https://youtu.be/jsBSNCuSI74)）：这场演讲聚焦于降低 Kubernetes 这类基础设施的能耗，尤其是在本地裸金属上运行的场景，讨论了影响功耗的各个方面、降低 Kubernetes 集群整体能耗的步骤，并从硬件到软件栈探索了可行空间，分享了经验、案例与落地时的考量。
- **Scale Down Your Environmental Impact**（[sched](https://sched.co/1Hybr)，[录像](https://youtu.be/6tmc-2BqV50)）：这场演讲讨论了技术行业有责任响应欧洲气候法设定的温室气体减排目标。它质疑了 Kubernetes 效率与环境收益的可扩展性——尤其对规模较小的公司和个人而言，并考察了 Kubernetes 相对于其他替代方案的可持续性表现。最后，演讲讨论了 Kubernetes 的「环境账单」与降低影响的策略，并通过可视化 Kubernetes 能耗随不同贡献者与企业扩展的曲线，探讨在什么阶段 Kubernetes 的采用之旅才真正在环境上产生正收益。

### 可观测性

- **Sustainability Through Accountability in a CNCF Ecosystem**（[sched](https://sched.co/1HyYK)，[录像](https://youtu.be/QvSCbdOaUn0)）：这场演讲探讨了在多租户云原生服务中核算碳足迹与能耗的挑战，并演示了如何把 CNCF 项目（如 Rook、OpenTelemetry 与 Jaeger）组合起来，估算存储系统中按用户划分的能耗。这场演讲展示了在 CNCF 生态内构建可持续计算未来的潜力，也为更多创新提供了启发。

> 💡 **译注**：为什么「可观测性」会被放进可持续性话题？因为碳核算的前提是「可归因」——你无法优化一个没有度量、也无法分摊到具体租户或工作负载的能耗。这也解释了为什么这个领域的工具大多是采集层的：Kepler 从 cgroup 与 eBPF 里取能耗信号，OpenTelemetry 负责把这些信号变成标准的 metric/log 并送到后端，Jaeger 则用于把请求链路与资源消耗对上。三者拼起来，才有「每个用户花了多少电」这个问题的答案。

## 我们很期待这个领域接下来的走向

阿姆斯特丹的 KubeCon + CloudNativeCon EU 2023 是云原生环境可持续性这一新兴议题的转折点。演讲覆盖的范围很广：从基于 eBPF 的 Kepler 项目做能耗监控、KEDA 做碳感知调度的 keynote，到环境可持续性如何与 Serverless 计算相互作用、如何为 ENV TAG 社区做贡献、如何缩减工作负载规模以降低运营碳排放的专题场次。我们邀请你观看这些演讲的录像，并继续在 TAG ENV 里与我们对话！

来自云原生生态不同角落的开源贡献者，正在构建减少云计算对气候变化影响的技术方案。通过各种举措，TAG ENV 希望支持并放大这些项目，以及那些致力于为地球带来正向影响的贡献者社区。在 KubeCon + CloudNativeCon 上，TAG ENV 的成员组织了一场项目会议，并做了一场介绍 TAG 活动的演讲，目的是让更多人意识到：壮大这批志同道合者的社区很重要——大家可以一起为云原生领域的环境可持续性建立通用模式与最佳实践。在我们的会议里，我们讨论各种提升认知的方式（博客文章、活动、最佳实践文档）、制定云原生环境可持续性的成熟度模型、演示工具等等。归根到底，我们努力让环境可持续性成为设计和部署云原生软件时的核心考量。在接下来的几节里，社区成员分享了他们对这次大会的印象。

## 一次令人兴奋的体验

> [eduardoriveror](http://github.com/eduardoriveror)：关于能耗的云指标，以及如何把它们可视化出来。

> [guidemetothemoon](http://github.com/guidemetothemoon)：能参加 TAG 环境可持续性的项目会议，见到其他志同道合的社区成员，并参与「如何在云原生领域进一步传播这个话题」的精彩讨论，我非常兴奋。看到可持续性在 keynote 里被提及，以及观看那些关于降低服务器能耗的场次，我也很高兴。基本上，凡是与可持续性相关的场次我都感到兴奋 :)

> [nikimanoledaki](http://github.com/nikimanoledaki)：感谢阿姆斯特丹的 KubeCon + CloudNativeCon EU 2023，云原生环境可持续性这个话题的势头猛然上了一个台阶——而它恰好发生在「地球周」期间。围绕这个重要议题有多场 keynote、演讲和特性发布。同样令人兴奋的是，CNCF 环境可持续性 TAG 本身作为一个社区也在成长：我们开了第一次正式的项目会议，TAG 演讲的会议室坐满了人，而且在 KubeCon 之后的第一场 TAG 会议上我们迎来了许多新面孔！现在录像已经上传，我强烈建议大家去翻一遍 ENV TAG 网站上列出的 KCCN EU 2023 演讲清单。

> [david-m-m](http://github.com/david-m-m)：很明显，可持续性正在成为一个热门话题，并且在未来几年还会获得更大的关注度。很高兴看到许多团队正从不同角度推进可持续性。

> [AntonioDiTuri](http://github.com/AntonioDiTuri)：这是我第一次参加 KubeCon，本来期望就很高，但真的身在阿姆斯特丹是完全不同的体验。当 keynote 里展示碳感知的 KEDA Operator 时，我非常激动。在我的硕士论文里，我和教授正在尝试为 k8s 设计一个「绿色层」。那时我几乎不知道 k8s 是什么，我的云原生职业才刚要开始。2019 年我们有一些不错的直觉，四年后我看到这些直觉在一个由 Azure 维护的项目里变成了现实。我记得当时非常沮丧，因为我不得不自学大量材料，感觉自己在这条路上是孤身一人。要是我的老师当时能和社区连上，我的努力本可以对其他成员、对地球更有帮助。那些年里我一直在想，如何在自己的专业领域采取一些可持续的行动。后来听说这个 TAG 时，我心里燃起了火，我想：「不再找借口了，现在就是开始的时候」。

## 走廊轨道

走廊轨道（hallway track）是 KubeCon 上的一个非正式 track，指的是演讲前后、通常在走廊里去往或离开另一场演讲途中发生的对话与讨论。

> [eduardoriveror](http://github.com/eduardoriveror)：Kepler 与 KEDA，更好地利用云资源与功耗。

> [guidemetothemoon](http://github.com/guidemetothemoon)：关于我讲的那场「Kubernetes 中的可持续性」，我进行了一些很棒的讨论——讨论对象是那些完全没在云原生、尤其是 Kubernetes 语境下考虑过这个话题的人。我也很享受 TAG 项目会议里关于「功率与能耗」「如何度量 PUE」的一些讨论——看到那些热烈的争论真的很棒，因为显然所有参与者都非常投入。

> [nikimanoledaki](http://github.com/nikimanoledaki)：云用户越来越希望能用云原生的工具来报告、监控并降低能耗与碳排放。可用的工具和手段处于各个不同阶段。大量关于云原生环境可持续性的演讲都聚焦这些用例，以及今天已有的挑战与解法。举例来说，人们对 KEDA 的碳感知调度器、用碳仪表盘报告 Scope 1/2/3 排放、Green Software Foundation 的 Carbon Software Intensity（SCI）指标、Kepler 与 Scaphandre 这类能耗监控工具、通过绿色云模式（GreenOps！）做优化、WebAssembly 这类新技术，以及借用 FinOps 手法，都表现出很大兴趣——这还只是其中几例。

> [david-m-m](http://github.com/david-m-m)：最有意思的是围绕「度量与改善能耗／碳足迹」的话题。重点肯定落在真实实现上。

> [AntonioDiTuri](http://github.com/AntonioDiTuri)：不幸的是，我在 KubeCon 期间太晚才知道可持续性这个区域。我只是在 keynote 里记下了名字，才在最后一天和可持续性 TAG 的一位成员说上话。我现在正在努力补课。

## 即将开展的合作

> [eduardoriveror](http://github.com/eduardoriveror)：我想通过 meetup、演讲来帮助传播 TAG 的理念，也想准备一些技术 demo，演示如何更好地使用 Kubernetes 中的资源，并在 Grafana 仪表盘上把这些可视化出来。

> [guidemetothemoon](http://github.com/guidemetothemoon)：我期待以博客文章和演讲的形式产出这个主题的内容。我也很想作为 TAG 的一部分参与内容创作。我还会去研究的另一个方向是：试用面向可持续性的云原生工具，并写出如何采用、集成和使用这些工具的指南与建议，让别人更容易理解这些工具的价值（用具体例子说明）以及如何上手。

> [nikimanoledaki](http://github.com/nikimanoledaki)：我很期待 GitOps WG 里的环境可持续性章节——我们一直在用基于 eBPF 的 Kepler 对 Flux、ArgoCD 这类工具做能耗基准测试！把这类技术方案用于 GreenOps，并交流经验教训，这里的兴趣很浓。环境可持续性 TAG 是一个很棒的开源社区，也是这些对话的论坛。

> [david-m-m](http://github.com/david-m-m)：搞清楚可持续性方面「聪明的指标」，并把它们与优化策略关联起来。

> [AntonioDiTuri](http://github.com/AntonioDiTuri)：我想加入一个追求卓越的强大技术社区。我想帮助构建一个能帮到别人、并提升可持续性领域认知的良好代码库。我很想做些实际的事情，并在长期内取得显著成果——在我们日常工作中真正减少碳排放。

## 加入 TAG ENV

如果你有兴趣加入 CNCF 环境可持续性 TAG，看看我们的[仓库](https://github.com/cncf/tag-env-sustainability)（也翻一翻[issue 列表](https://github.com/cncf/tag-env-sustainability/issues)！），并加入 [CNCF 服务器](https://slack.cncf.io/)上的 [#tag-env-sustainability](https://cloud-native.slack.com/archives/C03F270PDU6) Slack 频道。也请参加我们的会议——这些会议对所有人开放、每月两次，日程见[这个日历](https://tockify.com/cncf.public.events/monthly?search=TAG%20Environmental%20Sustainability)。

---

## 总结

- **可持续性在这次大会上完成了「从边缘话题到主舞台」的跃迁。** 有 keynote、有 breakout、有企业用例，还有专门的一日同址活动，说明它已经不再是社区自嗨的边缘议题。
- **当前的技术栈可以按「度量—调度—核算」三层理解。** Kepler 负责度量能耗，KEDA 与 power-aware scheduler 负责根据碳强度或功耗上限做调度，Rook + OpenTelemetry + Jaeger 负责把资源消耗归因到具体租户与请求。
- **归档方式本身就是一种可用性设计。** 文章按「调度/扩缩容、入门、企业用例、可观测性」四类整理演讲，每场都带 sched 页和录像链接——这是一份可以按需补课的索引，而不是一次性的会议总结。
- **容易踩的坑是把「效率」当成「可持续」。** *Scale Down Your Environmental Impact* 那场演讲特意质疑了 Kubernetes 的能效收益对小公司和个人是否可扩展，提醒读者区分「单机效率更高」与「整体碳排更少」。
- **参与门槛很低。** TAG ENV 的会议每月两次、对所有人开放，所有产出都在公开仓库里，从写博客、做工具评测到贡献成熟度模型都有入口。

一句话概括：KubeCon EU 2023 标志着云原生可持续性从「倡议」走向「工程」，而 TAG ENV 正在把散落的度量口径与工具链拼成一套公共基础设施。
