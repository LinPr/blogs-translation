# CNCF GitOps 微调研：主流化之后，大家边干边学

> 原文标题：CNCF GitOps microsurvey: learning on the job as GitOps goes mainstream
> 原文链接：https://www.cncf.io/blog/2023/11/07/cncf-gitops-microsurvey-learning-on-the-job-as-gitops-goes-mainstream/
> 发布日期：2023-11-07

---

## 核心要点

- 31% 的受访者在过去 12 个月内才开始在云与 Kubernetes 环境中使用 GitOps，另有 60% 已使用一年以上；尚未采用的人里还有 67% 计划在未来一年内起步。
- 采用率最高的动因是更快的软件交付（71%），其次是配置管理改善与部署一致性（各 66%），第四、第五是更易回滚（53%）与简化 Kubernetes 管理（51%）。
- 安全收益的排位很集中：用自动化替代易出错的人工流程（69%）第一，不让人员直接接触 Kubernetes 与生产环境（62%）第二，快速修复与回滚（60%）第三。
- 推行阻力主要来自文化与技能：46% 提到 DevOps 成员不愿交出控制权、不愿「信任机器」，46% 提到缺少培训与经验。
- 近 70% 的受访者既未完成任何 GitOps 培训或认证，也没有参加相关课程的计划——「边干边学」是常态。
- 选型最看重成熟度与功能广度（65%）和易用性（64%）；采用最广的 CNCF GitOps 项目是 **ArgoCD 与 Flux**。调研于 **2023 年 7 月至 9 月**进行，共 **220** 份回复。

## 导读

这是 CNCF 关于 GitOps 的一份微调研解读，样本 220 份，由 CNCF 联合 Continuous Delivery Foundation、Codefresh 与 Weaveworks 设计。它不讨论 GitOps 该怎么实现，而是回答「谁在用、为什么用、卡在哪里」。结论有点反直觉：技术障碍让位于文化与技能障碍，而绝大多数人又没打算系统补课——直接在生产里学。想为自己的 GitOps 推广找论据，或者想知道选型时同行的关注点，看核心要点与后半段的两组数字即可。

---

第一套模式发布六年之后，GitOps 已经跨越鸿沟、越过了采用门槛——这既是好事也是麻烦事：意味着现在有大量的人正在「边干边学」！

CNCF 最新的 GitOps 微调研发现，31% 的受访者在过去 12 个月内才开始在云与 Kubernetes 环境中使用 GitOps。他们加入了已经用了一年以上的 60% 的队伍。

而在那些仍未采用的人当中，另有 67% 认为他们会在接下来一年里开启通往 GitOps 工具与实践的旅程。

这一趋势的背景是：多云与混合云作为数字业务的基础持续上升并趋于整合（分别有 47% 与 35% 的受访者使用），而多数受访者——75%——运行的环境规模最多为 50 个 Kubernetes 集群。此外，超过半数（54%）的受访者在超过 26% 的云原生部署中使用 GitOps。

这影响了人们构建与管理那些庞大、复杂且快速变化的技术设施的方式。Kelsey Hightower 曾[说过](https://twitter.com/kelseyhightower/status/953638870888849408?lang=en)，我们应该「stop scripting and start shipping」，而我们的数据揭示了有多少人把 GitOps 视为实现这一点的最佳途径。

更快的软件交付被列为拥抱 GitOps 的第一动因（71%），配置管理改善与更高的部署一致性并列第二、第三（各 66%）。同样进入 GitOps 吸引力前五名的还有更简单的回滚（53%）与简化的 Kubernetes 管理（51%）。

在本次调研中拿到最高一批认同度的，是关于安全性的预期改进。GitOps 自带的自动化被视为替代易出错人工流程的手段，从而消除长期被攻击者利用的错配（misconfiguration）风险。把人工换成自动化被评为第一安全收益（69%）。同样存在一种强烈意愿：让 Kubernetes 与在线生产环境免受直接访问——这一点以 62% 排在第二。而与前面某个问题结论相呼应的是，60% 的人表示快速修复与回滚是他们在改善安全之路上要达成的关键目标。

有意思的是，自动化与人们在 GitOps 推行过程中已经遇到或预期会遇到的文化障碍之间存在交叉。46% 的受访者把「DevOps 团队成员不愿放弃控制权、不肯单纯『信任』机器或把信心寄托在声明式配置这类特性上」列为最大（实际或感知中的）问题。缺少培训与经验排在第二，同样是 46%。

> 💡 **译注**：为什么「不愿信任机器」会成为最大阻力，而不是工具不好用？因为 GitOps 改变的是**授权方式**而非仅仅是部署方式：过去「谁能改生产」由人的权限回答，现在变成「谁能合并到 Git 仓库的某个路径」。这意味着团队必须先把安全边界画在 Git 权限、PR 审阅与分支保护上，再让自动化去执行。文化阻力本质上是「授权模型迁移」带来的不适，而不是对声明式语法的怀疑。

尽管存在这些对技能的担忧，看起来很少有人着手解决。近 70% 的人不仅尚未完成任何 GitOps 培训或认证，而且也没有参加任何课程的计划。

考虑到这一点，并且在 GitOps 采用率在云与 Kubernetes 上高歌猛进的背景下，用户在工具与实践中寻找两项关键属性。第一是成熟度与功能广度（65%），紧随其后的是易用性（64%）。在人们考量中得票同样很高的其他因素还有：与其他厂商 GitOps 工具的集成、与既有工具和环境协同工作的能力，以及同行采用的程度。

最后，谈到采用情况，**ArgoCD 与 Flux 是使用最广的 CNCF GitOps 项目。**

我们的 GitOps 微调研于 **2023 年 7 月至 9 月**之间进行，共收到 **220** 份回复，各问题的回复率有所不同。来自 [Continuous Delivery Foundation](https://cd.foundation/)、**Codefresh** 与 **Weaveworks** 的社区成员协助设计了本次调研。

想进一步了解 GitOps，可以参与 [**CNCF GitOps 工作组（WG）**](https://github.com/cncf/tag-app-delivery/tree/main/gitops-wg)。GitOps WG 隶属于 CNCF 应用交付技术咨询组（TAG），其重点是清晰地定义一套厂商中立、以原则为导向的 GitOps 含义，并为工具之间的互操作性、一致性与认证建立基础。长期性的 GitOps 项目、文档与代码将落在 **CNCF** 的 [**OpenGitOps**](https://opengitops.dev) **项目**中，该项目位于 CNCF Sandbox，由工作组指导。

[Certified GitOps Associate（CGOA）](https://training.linuxfoundation.org/certification/certified-gitops-associate-cgoa/)考试将让考生展示其对 GitOps 原则、术语、以及搭建 GitOps 管理的软件系统的最佳实践的理解，并覆盖 Configuration as Code、Infrastructure as Code、DevOps & DevSecOps、CI & CD 等相关实践以及如何把它们映射到 GitOps。该考试即将由 CNCF 与 Linux Foundation Training & Certification 推出。[申请](https://docs.google.com/forms/d/e/1FAIpQLSexkp9f-IiCIMvI1V0KIxKg_cy2Pp3xDrOFrPXm-V5-vEeG0Q/viewform)成为 beta 测试者。

你也可以参加即将举办的线上活动 [**GitOpsCon Europe 2023**](https://events.linuxfoundation.org/gitopscon-europe/)。活动将于 **12 月 5 日至 6 日线上举行**，面向从 GitOps 新手到已在组织内使用 GitOps 的所有层级。演讲主题将包括 GitOps 入门、GitOps 的规模化与管理、生产部署的经验教训、技术专场以及思想领导力内容。

完整调研数据可在 GitHub 上找到。你可以[在此](https://www.cncf.io/reports/gitops-microsurvey/)下载完整报告。

---

## 总结

- **GitOps 已过采用临界点，问题从「要不要用」变成「怎么补课」**：31% 在近一年内起步、另有 67% 的观望者计划一年内起步，增量用户是当前主群体。
- **驱动力很务实**：交付速度（71%）、配置管理与部署一致性（各 66%）排在前列，说明 GitOps 被当作交付效率工具而非纯粹的架构洁癖。
- **安全叙事的关键不是「加密」而是「去人工」**：69% 把自动化替代人工流程列为第一安全收益，62% 关注把人和生产环境隔开——这解释了为什么 GitOps 的价值主张常与合规、审计一起讲。
- **最大障碍是授权模型迁移带来的文化摩擦**（46%），与技能缺口（46%）并列；而近 70% 又不打算参加培训，意味着推进 GitOps 的组织需要自己建内部规范与评审路径，不能指望外部认证兜底。
- **选型看成熟度与易用性，落地看 ArgoCD 与 Flux**：两项得分接近（65% / 64%），说明企业级需求（广度）与团队上手成本（易用）必须同时满足，生态里没有单选题。
- **样本量 220、时间窗 2023 年 7–9 月**，属于微调研，适合看趋势与排序，不宜当作精确的采用率统计引用。
