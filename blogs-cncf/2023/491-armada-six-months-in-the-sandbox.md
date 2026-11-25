# Armada：进入沙箱的六个月

> 原文标题：Armada: Six months in the sandbox
> 原文链接：https://www.cncf.io/blog/2023/08/18/armada-six-months-in-the-sandbox/
> 发布日期：2023-08-18
> 原文作者：Jay Faulkner（G-Research）

---

## 核心要点

- Armada 于 2023 年 1 月被 CNCF 接纳进入 sandbox；这篇是 G-Research 团队半年后的复盘，结论是「进展不错，但远没到终点」。
- 加入基金会不只是挂个名：代码仓库要从 G-Research 的 GitHub 组织迁到只放 CNCF 相关仓库的组织，光是更新自动化、GitHub Actions、网站并对齐内部使用方就花了约一周。
- 招人策略有两条线：面向学生的 GSoC 项目（为 Armada 实现 kubectl 插件）——每 5 个申请 CNCF 相关 GSoC 项目的人里就有 1 个投了它；以及 Linux Foundation mentorship 项目（让 Armada 支持不同数据库引擎）。
- 找生产用户的地方是 KubeCon：阿姆斯特丹那场关于 Armada 与 Apache Airflow 集成的 lightning talk 有 300–400 人到场，会后多家公司主动来问怎么在自己的环境里用。
- 下一步的入口仍是社区：文档、贡献指南、以及 KubeCon North America 的 CNCF Projects 展区 booth。

## 导读

这是一篇项目毕业/晋级叙事之外的「中间态」记录：一个刚进 sandbox 的项目，半年里到底在忙什么。答案不是写代码，而是三件事——把仓库和流程迁进基金会、招到能长期投入的人、找到真正在生产里跑 Kubernetes 的组织。文章给出了几个可以对照的硬信息：迁移花了一周、GSoC 项目的录取比例是 1/5、lightning talk 到场 300–400 人。如果你在评估「一个 sandbox 项目是否活跃」，这篇能告诉你该看哪些动作。

---

Armada 于 2023 年 1 月被[云原生计算基金会（CNCF）](https://www.cncf.io/)接纳进入 sandbox；走到这一步的过程，以及此后我们取得的进展，都不是轻松的事。

好消息是，Armada 正朝着「成为大规模互操作性的行业标准」这一目标稳步前进。但要让一个跨多个 Kubernetes 集群的批处理调度器真正跑起来，并走到今天这个位置，需要大量工作：

- 首先，这不是一个单纯的软件项目。它需要来自多个组织、各有自身诉求的众多利益相关方协作与协调。
- 其次，项目分布式的特性，加上它本身的规模与体量，使这件事成为一项巨大的工程。

我们 [G-Research](https://opensource.gresearch.com/) 想分享一部分已经完成、并且仍在继续的工作，借此让更多人对 Armada 产生兴趣——它正在持续融入更大的 CNCF 社区。

### 与 CNCF 集成

与 CNCF 集成的第一步，在我们被接纳进入 sandbox 之前就开始了。有些步骤比较琐碎，比如在公开的 CNCF Slack 里创建 `#armada` 频道，以及确保开发者文档完全是最新的。

更让人头疼的是，Armada 必须从它最初的家——[GitHub 上的 G-Research 组织](https://github.com/g-research)——迁移到一个只包含 CNCF 相关仓库的 GitHub 组织。有很多东西集成到了代码的特定位置、甚至硬编码了该位置；找出并更新这些地方，就是所需工作的一例。我们花了大约一周时间更新自动化、GitHub Actions 和网站，并与 [G-Research 内部的 Armada 使用方](https://www.gresearch.com/blog/article/armada-how-to-run-millions-of-batch-jobs-over-thousands-of-compute-nodes-using-kubernetes/)协调，之后才得以执行这次迁移。

被列入 [CNCF Landscape](https://landscape.cncf.io/card-mode?selected=armada) 只是名义上让我们成了社区的一部分。真正的活儿从那时才开始——围绕 Armada 组建一支开源团队。

[⇒ 进一步了解 G-Research 开源团队](https://opensource.gresearch.com/)

### 把团队搭起来

为组建这支团队，我们主要瞄准了两类人：一类是想通过参与开源贡献获得学习机会的学生，另一类是可能有意在大规模场景下运行 Armada 并为其贡献代码的潜在合作伙伴。

吸引有兴趣通过 Armada 了解开源贡献的初级开发者，是我们最初的重点。开源项目可以用来吸引开发者的资助与实习项目非常多。

我们申请并成功入选了 [Google Summer of Code](https://summerofcode.withgoogle.com/)（GSoC）项目。这个项目——[为 Armada 实现一个 kubectl 插件](https://github.com/cncf/mentoring/blob/main/programs/summerofcode/2023.md#add-kubectl-plugin-for-armada)——极受欢迎：每 5 个申请 CNCF 相关 GSoC 项目的人里，就有 1 个申请了 Armada 项目。

我们的团队希望 [Linux Foundation mentorship 项目](https://mentorship.lfx.linuxfoundation.org/project/73d90321-62b3-498e-bf37-d899ec99df9e)（目标是让 Armada 支持不同的数据库引擎）能带来类似的成果。

围绕 Armada 建立开发者社区只是挑战的一半。如果没有真实组织在生产环境里运行 Kubernetes 并从我们用 Armada 构建的东西中获益，我们就无法真正了解它工作得如何、在前进过程中需要调整、改进或变得更易用的是什么。

正因如此，我们的另一个重点是有意大规模运行 Armada 的合作伙伴。找那些在生产环境里跑 Kubernetes 的公司，有一个绝佳去处：KubeCon。

在[阿姆斯特丹的 Kubecon Europe](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 上，我们有很多机会向感兴趣的人分享关于 Armada 的知识。一场关于 [Armada 与 Apache Airflow 集成](https://www.youtube.com/watch?v=eAoC1ordaXQ)的 lightning talk 有 300 到 400 人到场，让人们有机会了解 Armada。演讲之后，许多公司联系我们，希望进一步了解如何在自己的环境中使用 Armada。我们希望随着时间推移，这些潜在伙伴会变成 Armada 项目上的合作者。

Armada 不只是在建立一个社区，它同时也在加入一个社区。Armada 的开发者越来越多地参与到 Armada 之外的 CNCF 事务中。

### 下一步是什么？

只要有人愿意投入精力让 Armada 及其周边生态变得更好，产品就会持续改进。开源项目依赖他人长期、持续、始终以协作方式投入的努力。Armada 也不例外。

你可以观看 [Armada – 在 OpenStack 与 Kubernetes 之上构建研究平台](https://www.youtube.com/watch?v=ZQx-9gYfzzA)的录像，了解更多关于 Armada 的内容：

也欢迎你[加入 Armada 社区](https://armadaproject.io/contribute)——我们很乐意帮你上手。

> 「如果你对 Armada 感兴趣、想聊聊你的用例，或者只是想要 Armada 的贴纸或袜子，来 [Kubecon + CloudNativeCon North America](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/) 找我们。Armada 的 booth 会在 CNCF Projects 区域。」

> 💡 **译注**：为什么文章把「迁仓库」写得像一件大事？因为对一个已经有内部使用者的项目来说，仓库地址会渗透进 CI 配置、制品路径、容器镜像名、文档链接甚至下游的 `go.mod` 里。迁移的成本不在 `git push`，而在于把这些隐式耦合一个个找出来改掉、并让使用方同步切换——这也是判断一个项目「是否真的准备好进入基金会」的实操指标：它愿不愿意为这种不产出新功能的工程付出一周时间。

---

## 总结

- **进 sandbox 是起点，不是奖励**：列入 CNCF Landscape 只是「名义上」进了社区，真正的投入从迁仓库、建 Slack 频道、拉团队这些琐事开始。
- **迁移成本被低估**：约一周的工作量主要花在自动化、GitHub Actions、网站与下游使用方的协调上，这类「无功能产出」的工程是项目成熟度的试金石。
- **招人要分两条线**：GSoC / mentorship 解决「有人愿意学」，潜在合作伙伴解决「有人真的在生产跑」。1/5 的 GSoC 申请比例说明项目对有经验的贡献者有吸引力，但只有生产用户能告诉你要改什么。
- **KubeCon 是找用户的最短路径**：300–400 人的 lightning talk 带来的是具体的公司咨询，这比任何推广都直接。
- **半年复盘的结论很克制**：没有宣布毕业、没有宣布重大版本，只说「只要有人持续投入，产品就会变好」——这符合一个 sandbox 项目的真实节奏。
