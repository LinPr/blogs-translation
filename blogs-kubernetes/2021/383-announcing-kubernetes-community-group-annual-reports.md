# 正式发布 Kubernetes 社区组年度报告

> 原文标题：Announcing Kubernetes Community Group Annual Reports
> 原文链接：https://kubernetes.io/blog/2021/06/28/announcing-kubernetes-community-group-annual-reports/
> 发布日期：2021-06-28
> 原文作者：Divya Mohan

---

## 核心要点

- Kubernetes 项目首次为 Special Interest Group（SIG）与 Working Group（WG）发布年度报告，旗舰版 [2020 Summary report](https://www.cncf.io/reports/kubernetes-community-annual-report-2020/) 面向上游社区的 37 个贡献者组。
- 背景是规模失衡：仅 k/kubernetes 主仓库就有超过 10 万次提交，项目内另有数百个代码仓库、数千名贡献者，5 万+ 贡献者规模下旧机制已无法反映真实健康度。
- 机制借鉴 Apache Software Foundation 的 [open guide to PMC Reporting](https://www.apache.org/foundation/board/reporting) 与 [CNCF 项目年度报告](https://www.cncf.io/cncf-annual-report-2020/)。
- 每个组和委员会都被指派一名 Steering Committee 联络人（liaison），把原来只看 devstats 与 GitHub 数据的单向观测，改成可双向反馈的沟通渠道。
- 报告中的行动项会进入每月 Steering Committee 会议跟踪，确保这不是一次性活动；次年报告要回看进展。

## 导读

这是一篇流程与治理类的公告，不是技术特性介绍。它要回答的问题是：当一个开源项目大到「用指标已经看不清人的状态」时，用什么机制来衡量各小组的健康度。答案是借助外部成熟实践（ASF 的 PMC 报告、CNCF 的年度报告）建立 SIG/WG 年度报告制度，并配上联络人机制形成双向闭环。读者可以从中看到大型开源项目治理的典型演化路径，以及「指标之外还要看什么」这一判断。

---

为 Special Interest Group（SIG）和 Working Group（WG）打造的 Kubernetes 社区组年度报告正式亮相。

鉴于 Kubernetes 项目的增长与规模，原有的报告机制已被证明既不充分也颇具挑战。Kubernetes 是一个大型开源项目。仅 k/kubernetes 主仓库就已有超过 100000 次提交；项目内还有数百个其他代码仓库、数千名贡献者，活动量极大。事实上，在撰写本文时项目共有 37 个贡献者组。我们同样重视各种形式的贡献，而不只是代码变更。

在这样的背景下，如何把所有这些活动报告出来，就成了探索更好方案的动因。因此，受 Apache Software Foundation 的 [open guide to PMC Reporting](https://www.apache.org/foundation/board/reporting) 以及 [CNCF project Annual Reporting](https://www.cncf.io/cncf-annual-report-2020/) 的启发，Kubernetes 项目隆重宣布推出 **面向 Special Interest Group（SIG）与 Working Group（WG）的 Kubernetes 社区组年度报告**。在旗舰版中，[2020 Summary report](https://www.cncf.io/reports/kubernetes-community-annual-report-2020/) 着眼于评估并促进上游社区内各小组的健康度，以此改善 Kubernetes 生态。

在此之前，Kubernetes 项目整体用来报告各小组及其活动、衡量某个 UG/WG/SIG/委员会健康度的机制是 [devstats](https://k8s.devstats.cncf.io/)、GitHub 数据和 issue。作为一个横跨多个多元社区的项目，必须有某种东西能够捕捉到「人的侧面」。在 5 万+ 贡献者的规模下，人们很容易假设项目已经获得了足够的帮助，而这份报告能揭示出比 `/help-wanted` 和 `/good-first-issue` 更多的信息。这正是我们维持项目的方式。借用 Steering Committee 成员 [Paris Pittman](https://github.com/parispittman) 的话：「这里需要更紧密的反馈闭环——一种不只依赖 GitHub 数据和 issue 的闭环。鉴于 Kubernetes 作为一个项目这些年在规模与贡献者数量上的增长，我们已经超出了原有报告机制的能力范围。」

Steering Committee 成员与各小组、委员会负责人之间现有的沟通渠道，也需要尽可能开放、尽可能双向。为达成这一目的，每个小组和委员会都从 Steering Committee 成员中指派了一名联络人（liaison），负责启动阶段以及整个过程中所需的帮助或指导。据 [Davanum Srinivas（又名 dims）](https://github.com/dims) 说：「……这正是这份报告背后的主要动机之一。人们（领导各小组/委员会的人）知道他们可以联系到我们，并且有一个渠道可以联系到我们……这是我们为他们建立双向反馈的方式。」这些行动项的进展会在每月的 Steering Committee 会议上更新和跟踪，以确保这不是一次性活动。引用 Steering Committee 成员 [Nikhita Raghunath](https://github.com/nikhita) 的话：「……一旦有了基线，联络人就会与这些小组一起工作，确保问题得到解决。等到明年我们再做报告时，我们会看看取得的进展，以及还能怎么做得更好。但可以肯定的是，我们不会止步于报告本身。」

> 💡 **译注**：为什么在已经有 devstats 的情况下还要做「年度报告」？因为 devstats 这类指标度量的是**活动量**（提交数、issue 流转、评论频次），而报告要度量的是**组的状态**：这个组有没有清晰的负责人、新人进得来吗、决策是不是只在两三个人之间发生、文档与会议是否可参与。活动量高的组也可能处于「少数人过劳、新人无法进入」的状态，而这类问题只有靠人写下来的叙述加上双向沟通才能暴露出来——这就是指派联络人、并把行动项放到月度会议跟踪的原因。

借助这份报告，我们希望让终端用户社区掌握可用的信息，从中找出自己可以支持项目的方式，同时也能一窥即将到来的特性路线图。作为一个社区，我们靠反馈成长，非常希望听到你对这份报告的看法。你可以通过 [Slack](https://kubernetes.slack.com/messages/steering-committee) 或[邮件列表](steering@kubernetes.io)联系 [Steering Committee](https://github.com/kubernetes/steering#contact)。

---

## 总结

- **问题**：Kubernetes 已有 37 个贡献者组、主仓库 10 万+ 提交、5 万+ 贡献者，devstats / GitHub / issue 这类纯数据渠道度量不出「组是否健康、人是否进得来」。
- **做法**：借鉴 ASF 的 PMC 报告指南与 CNCF 年度报告，为 SIG 与 WG 建立年度报告制度，旗舰版是面向 2020 年的 Summary report。
- **关键设计是联络人**：每个组与委员会配一名 Steering Committee 联络人，把「项目看小组」变成「双向可对话」，避免报告沦为交作业。
- **闭环在月度会议**：行动项进入每月 Steering Committee 议程跟踪，次年报告回看进展，形成逐年迭代而不是一次性活动。
- **对读者的意义**：终端用户可以从报告中找到参与项目的切入点和特性路线图线索，也可以直接向 Steering Committee 反馈。
