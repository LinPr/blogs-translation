# 为最终用户带来协作与影响：CNCF 最终用户技术顾问委员会（TAB）的使命与工作方向

> 原文标题：Achieving collaboration and impact for end users: introducing the CNCF’s End User Technical Advisory Board (TAB), its mission and initiatives
> 原文链接：https://www.cncf.io/blog/2024/09/20/achieving-collaboration-and-impact-for-end-users-introducing-the-cncfs-end-user-technical-advisory-board-tab-its-mission-and-initiatives/
> 发布日期：2024-09-20
> 原文作者：Alolita Sharma

---

## 核心要点

- CNCF 最终用户技术顾问委员会（End User TAB）于 2023 年在芝加哥举办的 KubeCon + CloudNativeCon 北美站上正式宣布成立，是 CNCF 三大治理支柱之一。
- TAB 的使命是代表最终用户的利益与视角，并在最终用户、治理委员会（GB）与技术监督委员会（TOC）之间充当桥梁。
- 2024 年首个完整年度选出 Alolita Sharma 任主席、Henrik Blixt 任副主席，并确定了四个重点方向：参考架构、项目反馈、提升最终用户采用可见度、识别生态缺口。
- 前三个方向各由一个工作组承接，分别由 Garry Cairns / Sergiu Peteau、Chad Beaudin / Joe Sandoval、Mario Constanti / Ricardo Rocha 带领。
- 参与渠道公开：GitHub 仓库 `cncf/tab`、CNCF Slack 的 `#tab` 频道，以及 2024 年 11 月 12–16 日盐湖城 KubeCon 现场。

## 导读

CNCF 的治理结构长期由 Governing Board 与 TOC 两根支柱组成，最终用户的声音缺少一个制度化的出口。2023 年芝加哥 KubeCon 上宣布成立的 End User TAB 补上了这一块。这篇由首任主席 Alolita Sharma 撰写的介绍，交代了 TAB 的定位、2024 年的组织方式（三个工作组加各自负责人）以及四个重点方向。对在大型组织里落地云原生的人来说，值得关注的是「参考架构评审」和「项目反馈」这两个实际能影响项目走向的抓手，以及可以直接加入的公开渠道。

---

**CNCF** [**最终用户技术顾问组**](https://www.cncf.io/people/end-user-technical-advisory-board/)（TAB）于去年在芝加哥举办的 KubeCon + CloudNativeCon 北美 2023 上正式对外宣布。TAB 是云原生计算基金会（CNCF）三大核心治理支柱之一。

## TAB 的使命

TAB 的使命包括：在云原生生态中代表最终用户的利益与视角，并确保这个生态持续朝着符合用户需求与期望的方向演进。TAB 同时也在最终用户与 CNCF 的其他治理支柱之间架桥——即治理委员会（Governing Board，GB）与技术监督委员会（Technical Oversight Committee，TOC）。

> 💡 **译注**：为什么需要一个「最终用户」专属的治理席位？因为 CNCF 的项目由 maintainer 驱动、供应商在其中的投入往往更大，而真正承担采用风险的是把系统跑在生产上的企业。TAB 的价值不在于投票权，而在于把「这个项目在我们规模下好不好用、文档够不够、升级会不会炸」这类只有用户才掌握的信息，变成能进入 TOC 项目评审与 GB 战略讨论的正式输入。参考架构评审是它最硬的抓手：架构文档一旦要经 TAB 审，就等于把「用户能不能照着搭起来」写进了发布门槛。

## 2024 年 TAB 工作方向

2024 年，最终用户 TAB 进入第一个完整年度，选举 [Alolita Sharma](https://www.cncf.io/people/end-user-technical-advisory-board/?p=alolita-sharma) 为 TAB 主席、[Henrik Blixt](https://www.cncf.io/people/end-user-technical-advisory-board/?p=henrik-blixt) 为副主席。在最初几次会议中，TAB 确定了若干重点领域，包括：

- **参考架构——评审与批准参考架构：** 确保公开发布的参考架构符合最终用户社区的需求与最佳实践。
- **项目反馈——向 CNCF 项目提供反馈：** 从最终用户视角，就 CNCF 项目的易用性、可靠性与性能给出意见。
- **提升最终用户采用情况的可见度：** 推动 CNCF 项目的采用，并提升最终用户对其价值的认知。
- **识别生态中的缺口与优先级：** 从最终用户视角对生态现状提供输入，指出需要进一步发展或关注的方向。

TAB 选定前三个重点领域，由 TAB 下属工作组牵头推进。

**TAB 参考架构工作组**是 TAB 内部的协作项目，目标是给出构建云原生应用与基础设施的实用指引和示例。这个组在推广最佳实践、促进互操作性、加速云原生技术采用方面起着关键作用。该组由 Garry Cairns 和 Sergiu Peteau 带领。

**TAB 最终用户反馈工作组**专注于从最终用户处收集对 CNCF 项目各方面的反馈，包括易用性、可靠性、性能与文档，把最终用户的建设性意见传递给项目维护者，并跟踪反馈的处理结果。TAB 希望借此加强最终用户与项目之间的协作，让更多用户反馈进入项目，并提升最终用户满意度。该组由 Chad Beaudin 和 Joe Sandoval 带领。

**TAB 项目健康度可见性工作组**专注于改善 CNCF 项目的可见度与透明度。这个组在帮助最终用户理解 CNCF 项目的健康状况与所处阶段、从而做出知情的采用决策方面起着关键作用，同时也有助于 CNCF 生态的整体成功。该工作组的目标是形成更强、更均衡的项目治理，改善最终用户的技术决策，并增强社区在各项目中的参与。该组由 Mario Constanti 和 Ricardo Rocha 带领。

## 最终用户的参与方式

我们欢迎有兴趣参与这些工作的最终用户加入其中一个工作组。请随时联系我或 TAB 的任何一位成员。你可以在 CNCF Slack 的 [#tab](https://cloud-native.slack.com/archives/C05T9P1HXR6) 频道找到我们，也可以在 2024 年 11 月 12–16 日盐湖城即将举办的 KubeCon NA 现场与我们当面交流。

参考链接：

1. GitHub 上的最终用户 TAB：[GitHub](https://github.com/cncf/tab)
2. 最终用户 Slack 频道：[#tab](https://cloud-native.slack.com/archives/C05T9P1HXR6)
3. [参考架构工作组](https://architecture.cncf.io/)

---

## 总结

- **定位**：TAB 不是执行机构，而是把最终用户的经验与诉求制度化地送进 GB 与 TOC 决策流程的通道。
- **三个工作组是主要抓手**：参考架构（审文档）、最终用户反馈（评项目）、项目健康度（看治理），分别对应「怎么用」「好不好用」「能不能长期依赖」。
- **对企业的实际价值**：如果你所在的组织正在把某个 CNCF 项目推上生产却卡在可用性问题上，最终用户反馈工作组是目前唯一公开、可追踪的反馈渠道。
- **门槛很低**：不需要是 CNCF 会员，加入 Slack 的 `#tab` 频道或到 KubeCon 现场找人聊即可。
- 一句话概括：TAB 让「用户觉得不好用」这件事第一次有了正式的、能影响项目的表达路径。
