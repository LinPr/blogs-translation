# 聚焦 SIG Docs：文档小组在做什么、新人怎么加入

> 原文标题：Spotlight on SIG Docs
> 原文链接：https://kubernetes.io/blog/2022/08/02/sig-docs-spotlight-2022/
> 发布日期：2022-08-02
> 原文作者：Purneswar Prasad

---

## 核心要点

- SIG Docs 不只写文档：它还维护 `kubernetes.io` 站点基础设施与分析、负责 docs 发布、本地化、官方博客的推送与评审。
- 两个子项目各管一摊：blogs 负责发布与评审新特性、社区报告、SIG 动态；localization 负责多语言版本，印地语和孟加拉语是当前的重点方向。
- dockershim 移除的文档工作被作者称为「mammoth task」：SIG Docs 联合 Docs/Comms、Release Team 与 CNCF，用周会和 GitHub project board 推进，并在 1.24 发布后还继续开了一个月的周会收尾。
- 加入没有硬性门槛，`kubernetes/website` 仓库里带 `good-first-issue` 标签的 issue 是起步入口。
- 每月第一个周二有 New Contributor Meet and Greet，由首任 New Contributor Ambassador Arsh Sharma 主持。
- 下一步重点：把 localization 正式化为子项目（KEP 已在起草）、建立 reviewership 培养机制。

## 导读

这是一篇访谈性质的 SIG 聚焦，受访者是 SIG Docs 的三位 co-chair。它的价值不在于技术细节，而在于把一个「看起来只是写文档」的小组拆开给你看：它同时是发布流程的一环、是站点基础设施的维护者、也是多语言社区的组织者。dockershim 移除那段是全文最有信息量的案例——一次破坏性变更如何靠跨团队协作和固定的沟通节奏把用户预期管理住。如果你想往 Kubernetes 上游做第一次贡献，这里连入口和例会时间都给了。

---

## 引言

官方文档是任何开源项目的首选信息来源。对 Kubernetes 来说，这背后的特别兴趣小组（SIG）一直在持续演进——总有人在努力把项目的细节整理得更容易被新贡献者和用户消化。SIG Docs 在 [kubernetes.io](https://kubernetes.io) 上发布官方文档，内容涵盖核心 API 文档、核心架构细节、随 Kubernetes 发布一起交付的 CLI 工具等（但不限于此）。

为了解 SIG Docs 的工作以及它在塑造社区方面的未来，我整理了与三位 co-chair 的对话：[Divya Mohan](https://twitter.com/Divya_Mohan02)（DM）、[Rey Lejano](https://twitter.com/reylejano)（RL）和 Natali Vlatko（NV）。他们介绍了 SIG 的目标，以及其他贡献者可以怎么帮忙。

## 对话摘要

### 能否简单介绍一下 SIG Docs 做什么？

SIG Docs 是 Kubernetes 项目在 kubernetes.io 上负责文档的特别兴趣小组，产出 Kubernetes API、kubeadm 和 kubectl 的参考指南，同时维护官方网站的基础设施与统计分析。他们的职责范围还延伸到 docs 版本发布、文档翻译、改进并给现有文档补充新特性、为 Kubernetes 官方博客推送和评审内容，以及在每个发布周期与 Release Team 协作，确保 docs 和博客都经过评审。

### Docs 下面有两个子项目：blogs 和 localization。社区从中获得了什么？有没有想特别提到的有趣贡献？

**Blogs**：该子项目聚焦新的或已毕业的 Kubernetes 增强特性、社区报告、SIG 动态，以及任何与 Kubernetes 社区相关的新闻，例如思想领导力内容、教程和项目更新——比如 Dockershim 的移除，以及即将在 1.25 版本中进行的 PodSecurityPolicy 移除。SIG Docs 的技术负责人之一 Tim Bannister 做了非常出色的工作，是推动内容进入 docs 和博客的主要力量。

**Localization**：借助这个子项目，Kubernetes 社区在用户和贡献者两端都实现了更强的包容性与多样性。这也帮助项目获得了更多贡献者，尤其是学生，这从几年前就开始了。目前最值得关注、正在快速成长的是印地语（Hindi）和孟加拉语（Bengali）本地化。印地语本地化工作目前由印度的学生牵头推进。

除此之外还有两个子项目：[reference-docs](https://github.com/kubernetes-sigs/reference-docs) 和[网站](https://github.com/kubernetes/website)——网站用 Hugo 构建，是一个重要的归属领域。

### 最近，无论 Kubernetes 生态还是整个行业，都在热议 1.24 版本移除 dockershim。SIG Docs 是如何帮助项目确保终端用户平稳过渡的？

为 dockershim 移除写文档是一项浩大的工程，需要翻新既有文档，并就弃用工作向各方利益相关者沟通。这需要社区共同努力，所以在 1.24 发布之前，SIG Docs 联合 Docs 与 Comms 两个垂直团队、Release Team 的 Release Lead，还有 CNCF，一起把消息传递出去。他们建立了周会和 GitHub project board 来跟踪进度、评审 issue、批准 PR，并保持 Kubernetes 网站持续更新。这同时也让新贡献者了解了这次弃用，一旦出现合适的 good-first-issue，他们就能参与进来。团队用一个专门的 Slack 频道同步会议更新、征集反馈、或者就悬而未决的 issue 和 PR 请求帮助。周会在 1.24 发布之后还延续了一个月，用于评审相关问题并修复。特别感谢 [Celeste Horgan](https://twitter.com/celeste_horgan)，在整个弃用过程中，是她让这场对话持续滚动下去。

> 💡 **译注**：为什么一次文档工作值得在访谈里占这么大篇幅？因为移除 dockershim 不是普通的 API 弃用——它是把一个大量用户仍在隐式依赖的组件从 kubelet 里拿掉，而 Kubernetes 承诺过 API 的弃用周期。真正决定用户会不会在升级当天炸掉的，往往不是代码里的兼容层，而是「有没有人提前、反复、在正确的渠道告诉过我」。周会 + project board + 专属 Slack 频道这套组合的意义在于：它把「沟通」变成了有进度可追踪的交付物，而不是散落在若干篇博客里的善意提醒。

### 新老贡献者为什么应该考虑加入这个 SIG？

Kubernetes 是个庞大的项目，对很多人来说，一开始很难找到切入点，容易让人望而生畏。任何开源项目的品质都由文档水平来定义，而 SIG Docs 希望成为新贡献者上手的友好、有帮助的地方。你既能获得参与项目文档工作的好处，也能在阅读文档的过程中学习。你还可以带来自己的新视角去创造和改进文档。长期坚持留在 SIG Docs，还能一步步晋升为 maintainer。这会帮助像 Kubernetes 这样的大项目变得更易读、更好导航。

### 你们如何帮助新贡献者起步？加入有什么前置条件吗？

参与 Docs 贡献没有这类前置条件。但确实有一份非常出色的 Contribution to Docs 指南，它始终尽可能保持更新和实用，新贡献者被鼓励读一遍并随手备查。此外，社区 Slack 频道 [#sig-docs](https://kubernetes.slack.com/archives/C1J0BPD2M) 里有很多有用的置顶和书签。kubernetes/website 仓库里带 good-first-issue 标签的 GitHub issue，是提交第一个 PR 的好地方。现在，SIG Docs 每月第一个周二举办 New Contributor Meet and Greet，由 New Contributor Ambassador 这一角色的首任担任者 [Arsh Sharma](https://twitter.com/RinkiyaKeDad) 主持。这让新贡献者在 SIG 内部有了一个更容易接触的联系点。

### 有没有让你们特别自豪的 SIG 成果？

**DM 与 RL**：过去几个月里 localization 子项目的正式化是 SIG Docs 的一大胜利，这归功于来自不同国家的贡献者付出的出色工作。早期本地化工作没有任何成体系的流程，重点在于提供结构——过去几个月里起草了一份 KEP，让 localization 正式成为子项目，计划在第三季度末推动落地。

**DM**：另一个取得很大成功的领域是 New Contributor Ambassador 角色，它让新贡献者加入项目时有了更容易接触的联系点。

**NV**：每个发布周期，SIG Docs 都要在很短的窗口内评审发布文档和突出发布更新的特性博客。这对 docs 和博客的评审者来说始终是一项巨大的工作。

### 关于 SIG Docs 的未来，有没有什么令人兴奋的消息想让社区知道？

SIG Docs 现在正着眼于建立一份路线图，形成稳定的人才管道，让更多人能推动文档改进，并让社区更顺畅地参与 issue 分诊和 PR 评审。为了建立这样一支贡献者与评审者队伍，正在筹备一个导师计划，帮助现有贡献者成长为 reviewer。这绝对是一个值得持续关注的领域！

## 结语

SIG Docs 在 KubeCon + CloudNativeCon North America 2021 期间做过一场[深度分享](https://www.youtube.com/watch?v=GDfcBF5et3Q)，介绍了这个了不起的 SIG。他们非常欢迎新人，对许多想为项目做贡献的人来说，这里一直是进入 Kubernetes 的起点。加入 [SIG 的会议](https://github.com/kubernetes/community/blob/master/sig-docs/README.md)，了解最新的研究成果、他们来年的计划，以及如何作为贡献者参与上游 Docs 团队！

本文是[原文](https://kubernetes.dev/blog/2022/08/02/sig-docs-spotlight-2022/)的镜像。

---

## 总结

- **职责比名字宽**：SIG Docs 覆盖文档、站点基础设施、发布流程、博客评审和本地化，是发布链路上的一环而非末端。
- **两个子项目的分工**：blogs 管内容出口与节奏，localization 管语言覆盖与社区多样性，两者都在扩张。
- **dockershim 案例的方法论**：跨团队联合 + 固定周会 + 可追踪的 board + 专属沟通渠道，让「沟通」变成可交付、可收尾的工作。
- **入门路径明确**：没有前置条件，从 `good-first-issue` 起步，配合指南、Slack 置顶和每月一次的见面会。
- **组织层面的待办**：localization 正式化（KEP）与 reviewer 培养机制，是接下来两个季度最值得关注的动作。
- **对贡献者的启示**：文档工作的复利在于「读文档即学习」，长期投入有明确的晋升通道。
