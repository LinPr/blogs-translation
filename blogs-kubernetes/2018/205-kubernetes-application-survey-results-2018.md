# Kubernetes 应用调查 2018 结果公布

> 原文标题：Kubernetes Application Survey 2018 Results
> 原文链接：https://kubernetes.io/blog/2018/04/24/kubernetes-application-survey-results-2018/
> 发布日期：2018-04-24

---

## 核心要点

- Application Definition Working Group 做了一次面向应用开发者、应用运维、生态工具开发者的调查，共 **380 人**参与，原始数据已公开。
- 相比 2016 年夏天的同类调查，**应答量增长 6.8 倍**（约 22 个月），反映出关注「在 Kubernetes 上跑应用」的人群规模在快速膨胀。
- **三分之二**的受访者所在组织在自建应用开发/运维工具；其中 **44%** 的人回答了「为什么要自建」这个追问，说明这部分自研不是偶发现象。
- 应用管理工具上只有 4 款被超过 10% 的人使用，其中 **Helm 被 64%** 的人使用；使用率超过 1% 的工具再加上受访者自行填写的，长尾里共有 **80 多款**工具。
- Minikube 用户集中在 macOS 与 Linux，而 2018 年 Stack Overflow 调查显示近一半开发者以 Windows 为主力系统——这个反差被作者视为需要深挖的信号。
- 完整分析放在一份持续更新的 Google Slides 里，KubeCon EU 2018 上有一场开放 session 讨论这批数据。

## 导读

这篇是调查结果速览，不是技术方案。它的价值在于给出 2018 年 Kubernetes 应用生态的基本盘：谁在用、用什么工具、为什么自己造轮子。文中只挑了四组数字——参与人数、应答量增速、自研工具比例、Helm 的份额——其余全部指向原始数据表，作者明确说过数据多到无法在一篇博客里总结完。读的时候要记住 Helm 的 64% 只是一个切面，长尾里还有 80 多款工具在同时被使用。

---

理解人们如何使用或希望如何使用 Kubernetes，能帮助我们塑造从「做什么」到「怎么做」的一切。为了弄清应用开发者、应用运维人员以及生态工具开发者是如何使用、以及希望如何使用 Kubernetes 的，Application Definition Working Group 最近做了一次调查。调查聚焦于这些用户角色，以及 Kubernetes 组织所拥有的特性和子项目，其中包括 kubectl、Dashboard、Minikube、Helm、Workloads API 等。

结果已经出来了，[原始数据现已向所有人公开](https://docs.google.com/spreadsheets/d/12ilRCly2eHKPuicv1P_BD6z__PXAqpiaR-tDYe2eudE/edit?usp=sharing)。

数据多到无法在一篇博客里总结完，我们希望人们能通过钻研数据找到有用的信息。以下是一些引起我们注意的要点。

## 参与情况

首先，我要感谢参与调查并提供反馈的 380 位朋友。感谢你们花时间分享如此多的细节。

## 应答量增长 6.8 倍

在 [2016 年夏天我们做过一次关于应用使用情况的调查](https://kubernetes.io/blog/2016/08/sig-apps-running-apps-in-kubernetes)。当时 Kubernetes 还很新，谈论「运行应用」的人也少得多。

在过去一年零十个月里，受访者数量以 6.8 倍的速度增长。

## 我们处在创新生命周期的哪个位置？

Minikube 主要由 macOS 和 Linux 用户使用。然而根据 2018 年 Stack Overflow 调查，[近一半开发者把 Windows 作为主力操作系统](https://insights.stackoverflow.com/survey/2018/#technology-developers-primary-operating-systems)。而 Windows 正是 Minikube 会运行的平台。

看到我们的数据与其他数据集存在差异，值得更深入地研究，以便更好地理解我们的受众、Kubernetes 所处的阶段，以及它正在走的这段旅程。

## 大量自研工具

三分之二的受访者所在组织在自行开发工具，以帮助应用的开发与运维。我们很好奇为什么会这样，于是追问了原因。*参与调查的人中有 44% 告诉了我们他们这么做的原因。*

> 💡 **译注**：为什么「三分之二的组织自研工具」这个数字值得单独拎出来？因为它是生态成熟度的一个反向指标：如果官方 API 与周边工具足够好用，团队没必要自己写。2018 年正处在 Workloads API 尚未定型、Helm 还未成为事实标准的阶段，应用定义（Deployment / StatefulSet / 配置 / 发布策略）缺乏统一抽象，各团队只能自己拼一套贴合自身发布流程的工具。这也是 Application Definition Working Group 存在的理由——先量化「大家在自研什么」，才有可能把共性收敛回上游。

## 应用管理工具

只有 4 款工具被超过 10% 的受访者使用，其中 **Helm 被 64%** 的人使用。还有更多工具被超过 1% 的人使用，既包括我们直接问到的那些，也包括留给受访者填写未提及工具的空间。调查中捕捉到的长尾包含 **80 多款**在用工具。

## 想看更多？

[Application Definition Working Group](https://github.com/kubernetes/community/tree/master/sig-apps) 正在梳理这批数据，我们把观察记录在一份 [Google Slides 文档](http://bit.ly/2qTkuhx)里。这是一份活文档，随着我们审视和讨论数据会持续增长。

[KubeCon 上有一场 session，Application Definition Working Group 将在那里碰面](https://kccnceu18.sched.com/event/DxV4)并讨论这次调查。这场 session 对所有到场者开放，欢迎参加。

在这个工作组做分析并分享的同时，我们也想鼓励其他人去看数据、分享可能得到的任何洞见。

*注：调查问卷由 application definition working group 在调查所涉各子项目相关人员的协助下设计。这也是某些子项目的问题比另一些更多、更丰富的原因。调查在收集信息的两周期间，通过社交媒体、邮件列表、博客文章、各类会议等渠道传播。*

---

## 总结

- 6.8 倍的应答增长说明「Kubernetes 上的应用层」已经从少数人的话题变成主流议题——2016 年那次调查时，讨论「运行应用」的人还少得多。
- 三分之二的组织自研工具、44% 的人能说清自研理由，这是应用定义层抽象不足的直接证据；把 Helm 的 64% 读成「生态已经很成熟」会误判当时的阶段。
- 工具格局是典型的「一个赢家 + 长尾」：4 款工具过 10%，长尾 80 多款；对工具作者来说，这意味着差异化空间在细分场景，而不是再造一个包管理器。
- Minikube 的 OS 分布与 Stack Overflow 的开发者 OS 分布对不上，是有价值的反例：本地开发体验在 Windows 上可能是被低估的缺口，而不是需求不存在。
- 这类调查的结论要配合原始数据读。问题由各子项目自己设计，覆盖深度不均，单看百分比容易过度解读；这也是作者把分析和原始表格一起公开的原因。
