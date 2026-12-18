# Kubernetes 社区：2017 年开源榜单上的头名

> 原文标题：Kubernetes Community - Top of the Open Source Charts in 2017
> 原文链接：https://kubernetes.io/blog/2018/04/25/open-source-charts-2017/
> 发布日期：2018-04-25

---

## 核心要点

- GitHub 2017 年 Octoverse 报告显示，`kubernetes/kubernetes` 是**全站收到 issue 评论最多**的仓库；第二名是 OpenShift，一个 CNCF 认证的 Kubernetes 发行版——榜单前两名都基于 Kubernetes。
- Kubernetes 同时是 GitHub 上**被 review 第二多**的项目。
- 这两项排名的成因被归到同一套机制：Special Interest Group（SIG）结构把社区参与切分成标准化单元，让评审能来自更懂行的成员，而不是靠少数人硬扛。
- 文章的核心主张是「组织方式才是扩展瓶颈」：讨论量高不代表代码库有争议，而代表处理 issue 与社区互动的能力被撑大了。
- SIG 会议把用户、维护者与各领域专家聚在一起，使架构讨论与规划的优先级高于提交速度（commit velocity）。
- GitHub.com 本身（托管 Kubernetes 上游源码的地方）也已经跑在 Kubernetes 上。

## 导读

这是一篇社区视角的年度总结：借 GitHub Octoverse 的两个榜单（评论最多、review 第二多）说明 Kubernetes 在 2017 年的社区规模，然后把功劳归给 SIG 治理结构。它不涉及任何 API 或功能变更，真正想回答的问题是「一个开源项目在快速膨胀时，靠什么维持沟通质量」。如果你关心的是开源项目的规模化治理，而非 Kubernetes 的技术细节，这篇值得一读。

---

2017 年对 Kubernetes 来说是巨大的一年，GitHub 最新的 [Octoverse 报告](https://octoverse.github.com)展示了这个项目获得的关注度有多高。

Kubernetes 是一个[用于运行应用容器的开源平台](https://kubernetes.io/docs/concepts/overview/what-is-kubernetes/)，它提供一致的接口，让开发者和运维团队能够在几乎任何基础设施上自动化地部署、管理和扩缩各种应用。

像 Kubernetes 这样，借助广泛的社区专业知识和产业经验来解决这些共同挑战，能帮助工程师专注于在技术栈上层构建自己的产品，而不是去重复那些如今已成为「云原生」工具箱标准组成部分的工作。

然而，通过临时性的集体组织来获得这些收益，本身就是一个独特的挑战——它让开源、社区驱动的努力在快速增长期越来越难以维系。

继续往下读，看看 Kubernetes 社区是如何应对这些扩展挑战，从而登上 GitHub 2017 年 Octoverse 报告榜首的。

## GitHub 上被讨论最多

2017 年被讨论最多的两个仓库都基于 Kubernetes：

在 GitHub 的所有开源仓库中，没有任何一个收到的 issue 评论比 [kubernetes/kubernetes](https://github.com/kubernetes/kubernetes) 更多。[OpenShift](http://openshift.com/)，一个 [CNCF 认证的 Kubernetes 发行版](https://www.cncf.io/announcement/2017/11/13/cloud-native-computing-foundation-launches-certified-kubernetes-program-32-conformant-distributions-platforms/)，位列第二。

与社区进行充分讨论、留出足够时间收集反馈和评审，有助于构建共享基础设施、为云计算确立新标准。

## GitHub 上被评审最多

成功扩展一个开源项目的沟通机制，往往会带来更好的协调和更高质量的特性交付。Kubernetes 项目的 [Special Interest Group（SIG）](https://github.com/kubernetes/community/blob/master/sig-list.md)结构，帮助它成为 GitHub 上被评审第二多的项目：

用 SIG 来切分并标准化社区参与的机制，有助于让评审更频繁地来自更合格的社区成员。

> 💡 **译注**：为什么「被评审第二多」比「提交最多」更能说明一个项目的健康度？因为提交量只反映产出，评审量反映的是**决策经过了谁的检查**。一个几千人贡献的项目，如果评审集中在少数维护者身上，就会迅速变成瓶颈：PR 排队、质量靠最后一道关卡兜底、新人无从上手。SIG 的作用是把评审权按领域分发出去——存储的 PR 由 sig-storage 的人看，网络的由 sig-network 看——于是评审带宽可以随社区规模一起增长，而不是被核心团队的人数卡死。

在管理得当时，活跃的社区讨论所说明的，远不止是「代码库争议很大」或者「项目有一长串未满足的需求」。

扩展项目处理 issue 与社区互动的能力，有助于把对话范围撑大。同时，大社区也带来更多样的用例和更多需要处理的支持问题。Kubernetes 的 [SIG 组织结构](https://github.com/kubernetes/community#sigs)帮助应对大规模下复杂沟通的挑战。

SIG 会议为用户、维护者和来自不同学科的专家提供了聚焦的协作机会，共同支持这项社区事业。这些在组织上的投入，营造出一种环境：在这里，架构讨论与规划比提交速度更容易被优先考虑，从而使项目能够维持这种规模的运转。

## 加入这场聚会！

你可能已经在使用那些在 Kubernetes 上成功管理和扩展的解决方案。例如，托管 Kubernetes 上游源码的 GitHub.com，[如今也运行在 Kubernetes 上](https://githubengineering.com/kubernetes-at-github/)了！

想了解如何开始成为贡献者，请查看 [Kubernetes 贡献者指南](https://github.com/kubernetes/community/blob/master/contributors/guide/README.md)。

你也可以参加[每周的 Kubernetes 社区会议](https://github.com/kubernetes/community/tree/master/communication#weekly-meeting)，并考虑[加入一两个 SIG](https://github.com/kubernetes/community/blob/master/sig-list.md#master-sig-list)。

---

## 总结

- 榜单本身只是结果：评论最多与被评审第二多，指向的是同一件事——这个项目在 2017 年已经大到必须靠结构而不是靠人盯人才能运转。
- SIG 是这篇文章真正的主角。它把「谁能评审什么」写成了组织规则，让评审带宽可以横向扩展；没有这层切分，社区规模增长会直接转化为维护者过载。
- 「讨论多」需要正确解读。作者特意澄清：高讨论量不等于代码库有争议，而是说明对话容量被撑大了；这个区分对判断任何热门开源项目的健康度都适用。
- 组织投入的收益是隐性的：它换来的是架构讨论能压过提交速度。这类收益在指标上体现不出来，却决定了项目能否长期维持规模。
- 文章最后落到参与路径上：贡献者指南、每周社区会议、加入 SIG——对一个靠社区驱动的项目来说，这三件事比读文档更接近「怎么真正参与」。
