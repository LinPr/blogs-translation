# Kubernetes 发布节奏变更：你需要知道的事

> 原文标题：Kubernetes Release Cadence Change: Here’s What You Need To Know
> 原文链接：https://kubernetes.io/blog/2021/07/20/new-kubernetes-release-cadence/
> 发布日期：2021-07-20
> 原文作者：Celeste Horgan、Adolfo García Veytia、James Laverack、Jeremy Rickard

---

## 核心要点

- 2021 年 4 月 23 日，Release Team 合并了一份 Kubernetes Enhancement Proposal（KEP），把发布周期从每年 **4 次**（每季度一次）改为每年 **3 次**。
- 新政策自 [Kubernetes 1.22](https://github.com/kubernetes/sig-release/tree/master/releases/release-1.22) 起生效：单周期约 **15 周**，年度首个发布从 1 月的第二或第三周开始，年度最后一个发布在 12 月中旬前收尾。
- 周期之间强制至少 **2 周的 SIG Release 休整**；KubeCon + CloudNativeCon 那一周不算 SIG Release 的「工作周」，不排会议、不做决策。
- 对用户的直接后果：特性从 alpha 到 stable 的时间从约 **9 个月**拉长到约 **12 个月**，单次发布携带的增强更多，但每年需要做的升级次数更少、每个 minor 版本的支持期更长。
- 对贡献者的后果：更多时间做增强的成熟与生产就绪、测试与规划，也为 KubeCon 和下游集成留出空间。
- 变更动因包括 1.19 因 COVID-19 而延长周期、1.20 成为 2020 年第三个也是最后一个发布，以及项目成熟后单周期增强数量持续增长带来的负担。

## 导读

这篇公告解释了一次看起来很小、实际影响整条下游链路的节奏调整：从一年四个版本改为三个版本。文章先讲政策的具体条款（起止时间、周期长度、休整期、KubeCon 周不算工作周），再给出 2021 下半年与 2022 年的提议日程表。然后分两头说明影响——终端用户会看到升级更少但每版更大、支持期更长；贡献者会获得更多成熟与测试的时间。最后交代决策背景与参与讨论的方式。读者读完应能判断自己的升级窗口和特性等待时间会怎么变。

---

2021 年 4 月 23 日，Release Team 合并了一份 Kubernetes Enhancement Proposal（KEP），把 Kubernetes 的发布周期从每年四次（每季度一次）改为每年三次。

本文从较高层面概述这对 Kubernetes 社区的贡献者与维护者意味着什么。

## 变化内容与生效时间

从 [Kubernetes 1.22 发布](https://github.com/kubernetes/sig-release/tree/master/releases/release-1.22)开始，一份轻量政策将驱动每个发布日程的生成。该政策规定：

- 每个日历年里的第一个 Kubernetes 发布应安排在 1 月的第二或第三周开始，以便让从年末假期返回的贡献者有更多时间。
- 每个日历年里的最后一个 Kubernetes 发布应在 12 月中旬前完成。
- 一个 Kubernetes 发布周期的长度约为 15 周。
- KubeCon + CloudNativeCon 所在的那一周不被视为 SIG Release 的「工作周」。Release Team 在该期间不会召开会议或做决策。
- 每个周期之间将强制执行至少两周的显式 SIG Release 休整。

因此，Kubernetes 将遵循每年三次发布的节奏。Kubernetes 1.23 将是 2021 日历年的最后一个发布。这项新政策带来了非常可预测的发布日程，使我们能够预测即将到来的发布日期：

*2021 年余下时间的 Kubernetes 发布日程提议*

| 年内周数 | 发布编号 | 发布周 | 备注 |
| --- | --- | --- | --- |
| 35 | 1.23 | 1（8 月 23 日） |  |
| 50 | 1.23 | 16（12 月 07 日） | KubeCon + CloudNativeCon NA 休整（10 月 11-15 日） |

*2022 年的 Kubernetes 发布日程提议*

| 年内周数 | 发布编号 | 发布周 | 备注 |
| --- | --- | --- | --- |
| 1 | 1.24 | 1（1 月 03 日） |  |
| 15 | 1.24 | 15（4 月 12 日） |  |
| 17 | 1.25 | 1（4 月 26 日） | KubeCon + CloudNativeCon EU 可能举行 |
| 32 | 1.25 | 15（8 月 09 日） |  |
| 34 | 1.26 | 1（8 月 22 日） | KubeCon + CloudNativeCon NA 可能举行 |
| 49 | 1.26 | 14（12 月 06 日） |  |

这些提议日期只反映了开始与结束日期，并且可能变化。Release Team 会在每个发布开始时选定增强冻结、代码冻结以及其他里程碑的日期。关于这些里程碑的更多信息，请参阅[发布阶段](https://www.k8s.dev/resources/release/#phases)文档。以往发布的反馈也会输入到这一流程中。

下图对比了新旧两种节奏在关键维度上的差别：

{{< figure src="/images/posts/kubernetes/386-new-kubernetes-release-cadence/01-cadence-compare.svg"
    caption="每年 4 次改为 3 次：单周期拉长到约 15 周、周期之间插入至少 2 周休整，代价是特性从 alpha 到 stable 的时间从约 9 个月变成约 12 个月。" >}}

## 这对终端用户意味着什么

终端用户会感受到的主要变化是发布节奏变慢、增强晋级的速率变慢。Kubernetes 的发布产物、发布说明，以及任何一次发布的其余各方面都保持不变。

在此变更之前，一项增强可以在 9 个月内从 alpha 晋级到 stable。随着节奏变化，这将拉长到 12 个月。此外，过去几个发布中的特性晋级，在某种程度上是由发布团队的活动所驱动的。

发布次数变少，用户可以预期特性晋级的速率放缓。用户也可以预期一次发布中包含更多需要他们在升级时关注的增强。不过，由于每年需要消化的发布更少，其意图是让终端用户组织在升级上花更少时间、在支撑其 Kubernetes 集群上获得更多时间。这也意味着 Kubernetes 发布的支持期略微变长，因此修复与安全补丁在发布上可用的时间也会更长。

## 这对 Kubernetes 贡献者意味着什么

发布节奏降低后，贡献者有了更多时间用于项目增强、特性开发、规划与测试。更慢的发布节奏也为维护心理健康、为 KubeCon + CloudNativeCon 这类活动做准备、或投入下游集成工作留出了更多空间。

## 我们为什么决定改变发布节奏

Kubernetes 1.19 周期比通常长得多。由于 COVID-19 疫情，SIG Release 延长了该周期，以减轻 Kubernetes 贡献者和终端用户的负担。在这次延长的发布之后，Kubernetes 1.20 发布成为 2020 年的第三个、也是最后一个发布。

随着 Kubernetes 项目成熟，每个周期的增强数量在增长，贡献者与 Release Engineering 团队的负担也随之增长。下游消费者与集成方也面临越来越大的挑战：要跟上[特性愈发密集的发布](https://kubernetes.io/blog/2021/04/08/kubernetes-1-21-release-announcement/)。项目被更广泛地采用，意味着支撑一个快速演进平台的复杂度会影响到更长的下游消费链。

把发布节奏从每年四次改为三次，平衡了多方利益相关者的多种因素：虽然这严格来说并不是 LTS 政策，但随着发布周期拉长，[前三个发布被支持](https://kubernetes.io/blog/2020/08/31/kubernetes-1-19-feature-one-year-support/)的时间更长，消费者与集成方因此能获得每个 minor 版本更长的支持期。贡献者则有更多时间[让增强成熟](https://www.cncf.io/blog/2021/04/12/enhancing-the-kubernetes-enhancements-process/)、[使其达到生产就绪](https://github.com/kubernetes/community/blob/master/sig-architecture/production-readiness.md)。

> 💡 **译注**：为什么「少发版本」反而让支持期变长？因为 Kubernetes 的支持承诺是按**最近三个 minor 版本**计算的，而不是按固定日历时间。每个周期从 13 周拉长到约 15 周，三个版本覆盖的时间跨度就自然变长——所以这不是引入了 LTS，而是同一套「支持最近三个版本」的规则在新节奏下产生了更长的实际支持窗口。这也解释了为什么升级次数减少、但每次升级需要关注的变更更多。

最后，SIG Release 与 Release Engineering 团队的管理开销减少，使团队能把更多时间投入到提升软件发布质量以及驱动发布的工具上。

## 你可以如何帮忙

加入关于未来发布日期沟通方式的[讨论](https://github.com/kubernetes/sig-release/discussions/1566)，并留意发布后问卷。

## 在哪里可以了解更多

- 阅读 KEP [原文](https://github.com/kubernetes/enhancements/tree/master/keps/sig-release/2572-release-cadence)
- 加入 [kubernetes-dev](https://groups.google.com/g/kubernetes-dev) 邮件列表
- 加入 [Kubernetes Slack](https://slack.k8s.io) 并关注 #announcements 频道

---

## 总结

- **一句话**：从 1.22 起，Kubernetes 由每年 4 个版本改为 3 个，单周期约 15 周，周期之间至少休整 2 周。
- **日程可预测性是主要收益**：年度首版在 1 月第二/三周开跑、末版在 12 月中旬收尾，KubeCon 周不计为工作周，因此上下游都能提前排期。
- **用户的账**：升级次数减少、每个 minor 支持期变长，但单次发布携带的增强更多、特性从 alpha 到 stable 的等待从约 9 个月变为约 12 个月。
- **贡献者的账**：更多成熟、测试与规划时间，也为活动与下游集成留出余量，管理开销下降。
- **不是 LTS**：支持期变长是「支持最近三个版本」这条既有规则在更长周期下的自然结果，不要把它当成引入长期支持分支。
- **容易忽略的点**：提议表中的日期只是起止日期，增强冻结、代码冻结等里程碑在每个发布开始时才确定，不能直接拿它做交付承诺。
