# 聚焦 SIG Usability

> 原文标题：Spotlight on SIG Usability
> 原文链接：https://kubernetes.io/blog/2021/07/15/sig-usability-spotlight-2021/
> 发布日期：2021-07-15
> 原文作者：Kunal Kushwaha (Civo)

---

## 核心要点

- SIG Usability 的成立原因很直接：Kubernetes 当时没有专门的用户体验团队，而项目的「易用性」需要有人负责，主要活动是为社区做用户研究。
- 工作范围不止「好不好用」，还包括可访问性（accessibility）：文档国际化、色盲友好的配色、屏幕阅读器兼容、核心组件的界面设计。
- 新人的低门槛入口是「影子参与」：旁听一次用户访谈、读访谈记录并做分析、参与设计问卷。
- 贡献不设硬性前置条件，但用户研究、定性研究、访谈经验是加分项；问卷设计与筛选这类定量研究则是贡献者会学到的技能。
- 2021 年的重点收尾项目是那场 KubeCon 演讲所介绍的用户研究，目标是弄清谁在用 Kubernetes、想达成什么、哪里还需要改进。

## 导读

这是 SIG Spotlight 系列中的一篇访谈。受访者是 SIG Usability 的 co-lead Gaby Moreno，她同时是 IBM 的产品设计师。文章按问答展开：这个 SIG 做什么、新人为什么该来、怎么上手、问卷里问什么、招什么样的人、最近的反馈与下一步。对想参与 Kubernetes 社区但不想写代码的读者，这篇给出了具体的切入点。需要注意文首的告示：该 SIG 自 2023 年 8 月起已不活跃。

---

> **注**：本篇 Spotlight 博客所介绍的 SIG Usability 已被弃用，不再活跃。因此本文中提供的链接与信息可能已失效或不再相关。如果未来重新出现兴趣并增加了参与度，该 SIG 可能会被恢复。不过，截至 2023 年 8 月，按照 Kubernetes 社区政策，该 SIG 处于不活跃状态。Kubernetes 项目鼓励你探索其他 [SIG](https://github.com/kubernetes/community/blob/master/sig-list.md#special-interest-groups) 以及 Kubernetes 网站上可用的资源，以跟进 Kubernetes 的最新动态与增强。

## 引言

你想了解 [SIG Usability](https://github.com/kubernetes/community/tree/master/sig-usability) 在做什么、以及你可以如何参与吗？那你来对地方了。SIG Usability 的核心目标是让 Kubernetes 对新人更易上手，其主要活动是为社区开展用户研究。本文总结了我们与 [Gaby Moreno](https://twitter.com/morengab) 的对话，她带我们了解了参与该 SIG 的方方面面，并分享了一些关于其他人如何参与的见解。

Gaby 是 SIG Usability 的 co-lead。她在 IBM 担任产品设计师，喜欢研究 Kubernetes、OpenShift、Terraform、Cloud Foundry 这类开放的混合云技术的用户体验。

## 对话摘要

### 问：能否简单介绍一下 SIG Usability 做什么？

答：从高层看，SIG Usability 之所以成立，是因为 Kubernetes 当时没有专门的用户体验团队。SIG Usability 的范围聚焦于 Kubernetes 项目面向最终客户端的易用性。主要活动是为社区做用户研究，其中就包括与 Kubernetes 用户交流。

这涵盖用户体验与可访问性等方面。该 SIG 的目标是保证 Kubernetes 项目对能力与背景各异的广泛人群都尽可能可用，例如纳入国际化、确保文档的开放性等。

### 问：新贡献者和已有贡献者为什么应该考虑加入 SIG Usability？

答：新贡献者可以入手的方向很多。例如：

- 用户研究项目：参与者可以帮助理解终端用户体验的易用性，包括错误信息、端到端任务等。
- Kubernetes 社区产物的可访问性指南，例如：文档国际化、为色盲人群考虑配色、确保与屏幕阅读器技术兼容、为带界面的核心组件做界面设计，等等。

### 问：你们如何帮助新贡献者起步？

答：新贡献者可以从旁听一次用户访谈开始，接着通读用户访谈记录、做分析、设计问卷。

SIG Usability 同样欢迎新的项目想法。如果你有想法，我们会尽力支持。SIG 有定期会议，人们可以在会上现场提问。这些会议也会录制，方便无法到场的人。和往常一样，你也可以在 Slack 上联系我们。

### 问：问卷包含哪些内容？

答：简单说，问卷收集的是人们如何使用 Kubernetes 的信息，比如学习部署新系统的趋势、他们收到的错误信息，以及工作流。

我们的目标之一是相应地把回答标准化。最终目标是分析问卷回答，找出那些需求未被满足的重要用户故事。

> 💡 **译注**：为什么用户研究要先「标准化回答」再分析？因为开放式访谈得到的是零散叙事，直接汇总容易变成「谁声音大听谁的」；把回答映射到统一维度（任务类型、卡点环节、错误信息类别）之后，才能判断某个问题是普遍存在于多数人，还是只属于个别极端场景——这也是用户故事能否进入上游优先级的前提。

### 问：有没有你们特别想招募的技能？SIG Usability 的贡献者可能学到什么技能？

答：虽然参与 SIG Usability 并没有硬性前置条件，但有用户研究、定性研究经验，或此前有过如何主持访谈的经验，会是非常大的加分项。定量研究，比如问卷设计与筛选（screening），同样有帮助，也是我们期望贡献者学到的内容。

### 问：你们收到了哪些正面反馈？SIG Usability 接下来要做什么？

答：我们有新成员不断加入、定期参加月度会议，并表现出成为贡献者、帮助社区的意愿。也有很多人通过 Slack 联系我们，表达对该 SIG 的兴趣。

目前我们专注于完成[演讲](https://www.youtube.com/watch?v=Byn0N_ZstE0)中提到的那项研究，它也是我们今年的项目。我们随时欢迎新贡献者加入。

### 问：有没有想分享的结语或资源？

答：我们很喜欢认识新贡献者，并帮助他们了解 Kubernetes 项目的不同领域。我们会与其他 SIG 合作、组成团队，以便更便利地接触终端用户、开展研究，并帮助他们把可访问性设计实践融入各自的开发实践。

以下是一些供你入门的资源：

- [GitHub](https://github.com/kubernetes/community/tree/master/sig-usability)
- [邮件列表](https://groups.google.com/g/kubernetes-sig-usability)
- [开放的社区 Issue/PR](https://github.com/kubernetes/community/labels/sig%2Fusability)
- [Slack](https://slack.k8s.io/)
- [Slack 频道 #sig-usability](https://kubernetes.slack.com/archives/CLC5EF63T)

## 结语

SIG Usability 举办了一场关于研究 Kubernetes 用户体验的 [KubeCon 演讲](https://www.youtube.com/watch?v=Byn0N_ZstE0)。该演讲聚焦用户研究项目的进展：谁在使用 Kubernetes、他们想达成什么、项目如何满足他们的需求，以及我们还需要在项目本身和客户端体验上改进什么。来看看该 SIG 的最新研究结果、来年的计划，以及作为贡献者如何加入上游易用性团队吧！

---

## 总结

- **定位**：SIG Usability 填补的是「Kubernetes 没有专门用户体验团队」这个空缺，输出物是用户研究与可访问性指南，而不是代码特性。
- **范围比「易用」更宽**：错误信息、端到端任务、文档国际化、色盲配色、屏幕阅读器兼容、核心组件界面设计都算在内。
- **上手成本低但不廉价**：旁听访谈 → 读记录 → 做分析 → 设计问卷，是一条能真实产出结论的路径，需要定性研究的基本功。
- **方法论要点**：问卷先标准化回答维度，再找「需求未被满足的用户故事」，避免结论被个别声音主导。
- **现实提醒**：该 SIG 已于 2023 年 8 月起不活跃，文中的链接与项目状态可能失效；想参与的用户体验类工作，需要转向其他 SIG 或社区渠道。
