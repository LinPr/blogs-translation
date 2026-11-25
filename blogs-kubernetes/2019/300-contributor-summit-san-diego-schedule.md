# Contributor Summit 圣迭戈日程公布！

> 原文标题：Contributor Summit San Diego Schedule Announced!
> 原文链接：https://kubernetes.io/blog/2019/10/10/contributor-summit-san-diego-schedule/
> 发布日期：2019-10-10

---

## 核心要点

- 2019 年北美 Contributor Summit 的日程已定：除新贡献者工作坊外，**五个房间**同时铺开现有贡献者内容，绝大多数场次是讨论或动手实验，而不是纯演讲。
- Unconference 场次回归，议题在**周一上午**由现场参与者投票产生，专门用来承接当年最热的话题——往年这类场次讨论过 flaky tests、集群生命周期、KEP、导师制与安全。
- 官方点名的七场重点包括 SIG Architecture 的未来愿景、Kubernetes 安全现状、Prow 上手环境、Git 实用技巧、代码评审与 API 评审、终端用户 Q&A、以及 SIG Docs 的三小时文档贡献工作坊。
- 周一会为 2019 年表现突出的贡献者颁奖，并在当天结束时安排大型 Meet & Greet，让新贡献者找到自己的 SIG、老贡献者当面追 PR。

## 导读

这是一篇活动公告，但它意外地把 Kubernetes 社区的运作方式讲得很清楚：为什么一个上游峰会的日程里「演讲」反而是少数，为什么会有议题在当天早上才确定的 Unconference 场次，以及为什么压轴的是 Meet & Greet 而不是主题演讲。文章列出了七场重点场次与报名入口。读完之后你能判断如果自己去参加，应该把时间花在哪几个房间；也能理解这类峰会面向的是「已经在写代码 / 写文档的人」，而不是来听产品发布的人。

---

Contributor Summit 已经安排了许多精彩场次：除了新贡献者工作坊之外，现有贡献者内容铺满**五个房间**。由于这是上游贡献者峰会，而这支团队分布在全球、平时并不常聚，所以大多数场次是讨论或动手实验，而不只是演讲。我们希望人们能学到东西，也能在见到开源队友时玩得开心。

Unconference 场次从去年起回归，具体议题将在**周一上午**确定。这类场次最适合承接最新热点和贡献者真正想聊的具体话题。过去几年里，我们讨论过 flaky tests、集群生命周期、KEP（Kubernetes Enhancement Proposal）、导师制、安全等等。

> 💡 **译注**：Unconference 之所以要「现场定议题」，是因为上游贡献者的痛点是**滞后**——正式 CFP 提前数月征集，等议程定下来，讨论的话题往往已经不再是大家卡住的地方。把议题决定权留到会议当天早上，等于让议程跟着社区当下的真实争议走；代价是没有讲稿、没有排练，全靠到场的人愿意开口。这也是为什么这类峰会要求你先是一个贡献者，而不是一个听众。

虽然每个时段都让人难以取舍，我们还是挑了几场，让你先感受一下在峰会上会听到、看到、参与到什么：

- **[Vision](https://sched.co/VvMc)**：SIG Architecture 将分享他们对未来一年及更长时间里 Kubernetes 开发方向的设想。
- **[Security](https://sched.co/VvMj)**：Tim Allclair 与 CJ Cullen 将介绍 Kubernetes 安全的现状。在另一场安全主题分享中，Vallery Lancey 将主持一场关于「让我们的平台默认安全」的讨论。
- **[Prow](https://sched.co/Vv6Z)**：想用 Prow 参与 Test-Infra 的工作，但不知道从哪下手？Rob Keilty 会帮你把 Prow 测试环境跑在自己的笔记本上。
- **[Git](https://sched.co/VvNa)**：GitHub 的员工将与 Christoph Blecker 合作，分享面向 Kubernetes 贡献者的实用 Git 技巧。
- **[Reviewing](https://sched.co/VutA)**：Tim Hockin 将分享成为优秀代码评审者的诀窍，Jordan Liggitt 会做一次现场 API 评审，让你学会怎么评审，至少学会怎么通过评审。
- **[End Users](https://sched.co/VvNJ)**：由 Cheryl Hung 邀请的几位来自 CNCF 合作伙伴生态的终端用户，将与贡献者进行 Q&A，以强化反馈闭环。
- **[Docs](https://sched.co/Vux2)**：一如既往，SIG Docs 将举办一场三小时的文档贡献工作坊。

> 💡 **译注**：日程里「Reviewing」被拆成两半并非偶然——一半讲**怎么评审别人的代码**，一半讲**怎么让自己的 API 通过评审**。Kubernetes 的 API 一旦发布就几乎不能改，所以 API 评审是社区里门槛最高、也最容易让新贡献者受挫的环节；把它做成现场演示，比写十页规范更有效。

我们还会为 2019 年表现突出的贡献者颁奖；周一当天结束时，会有一场大型 Meet & Greet，让新贡献者找到自己的 SIG（也让老贡献者当面追问自己 PR 的进展）。

期待在现场见到大家，[记得报名！](https://events19.linuxfoundation.org/events/kubernetes-contributor-summit-north-america-2019/register/)

[San Diego 团队](http://git.k8s.io/community/events/events-team)

## 总结

- **这是一场工作型会议，不是发布会**：五个房间并行、以讨论和动手实验为主，参会价值取决于你带着什么问题去。
- **议程有一半是现场生成的**：Unconference 议题周一早上才定，想讨论的话题要自己提、自己到场拉人。
- **七场重点覆盖了贡献者最常卡住的地方**：方向（Vision）、安全、测试基础设施（Prow）、Git 工作流、评审、用户反馈、文档。
- **社交环节是刻意安排的**：颁奖与 Meet & Greet 放在周一压轴，目的就是让新人在第一天结束前就锁定自己的 SIG。
- **报名是硬门槛**：这类峰会需要提前注册，现场不接待临时到访。
