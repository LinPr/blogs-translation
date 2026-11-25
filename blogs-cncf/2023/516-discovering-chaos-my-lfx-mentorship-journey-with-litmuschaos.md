# 发现混沌：我在 LitmusChaos 的 LFX 导师计划之旅

> 原文标题：Discovering chaos: my LFX mentorship journey with LitmusChaos
> 原文链接：https://www.cncf.io/blog/2023/09/08/discovering-chaos-my-lfx-mentorship-journey-with-litmuschaos/
> 发布日期：2023-09-08
> 原文作者：Nagesh Bansal

---

## 核心要点

- LFX Mentorship 是 Linux 基金会面向开源社区的 **12 周**定向导师计划，申请只需「简历 + 求职信」，但作者强调求职信里写清技术方案（他把方案做成 GitHub gist）是拿到名额的关键差异点。
- 作者选中的项目是 LitmusChaos 的「Enhance Chaos-Operator and Chaos-Exporter」，最终实际动到 **3 个组件**：`chaos-exporter`、`chaos-operator`、`litmusctl`。
- 第一个任务是给 `chaos-exporter` 补 Go 单元测试，从中学会 mock 函数等工程手法；第二个任务是升级 `litmusctl` 以适配 LitmusChaos 3.0.0-beta9 及以上的重构版，成果随 `litmusctl` **0.23.0** 发布。
- 整个导师期共提交 **5 个 PR，2 个已合并、3 个仍在评审**，另有 1 篇 `litmusctl` 使用教程发布在 Litmus 博客。
- 作者的经验归纳成三件事：选与兴趣对齐的项目、认真准备申请材料、保持与导师和社区的每周同步；导师制结束不等于贡献结束。

## 导读

很多人想给 CNCF 项目贡献代码，却卡在「从哪开始、选哪个项目、怎么让社区回你话」这三个问题上。这篇文章是 LitmusChaos 贡献者 Nagesh Bansal 的一手复盘：从注册 LFX Mentee 账号、写申请，到每周和导师对目标、交 PR、把改动推进到正式发版。它没有讲混沌工程的理论，而是把「一个人如何进入开源项目并留下可合并的代码」这件事拆成了可复制的步骤。读完你会知道 LFX 的申请节奏、导师同步会该谈什么，以及一个新手 PR 从提交到进 release 大概要经历什么。

---

以新人身份扎进 Kubernetes，很容易被淹没。你有没有想过给 CNCF 项目做贡献？如果有，那你大概攒了一堆问题：从哪里开始？哪个项目最适合你？又该怎么和社区打交道，才能真的拿到答案？

这些顾虑我完全能共情，因为我自己就经历过。CNCF 的舞台上项目众多，每个项目都在自己的领域里出类拔萃，也各有各的前置要求。

在这样一片复杂地形里摸索时，我发现了一个很有价值的资源——「LFX Mentorships for CNCF projects」。那感觉像是找到了一件强力工具，把我变成了一个 Kubernetes 超级英雄，就像 Thor 那样。

所以我想在这里分享自己的经历，讲讲我是怎么走进混沌工程这个世界、特别是 LitmusChaos 的。

## 什么是 LFX Mentorship 计划，以及怎么申请？

LFX Mentorship 是一个有明确目标的 **12 周**计划，专门用来把新晋贡献者和开源领域里的资深导师连接起来。它的首要目标是通过给学员提供宝贵指导、稳定支持和有价值的洞见，促进个人与职业两方面的成长。

想了解这个计划，可以去看完整的 [LFX Mentorship 文档](https://docs.linuxfoundation.org/lfx/mentorship/mentees/apply-to-a-project)。

申请流程并不复杂。第一步是创建一个 LFX Mentee 账号，然后在平台上挑选项目。作为申请的一部分，你需要提交简历和求职信。需要强调的是，这并不是最后一步——而很多学生恰恰在这里出错。

申请项目时，我在求职信里写了我可能采用的技术方案。我先读了项目描述，然后为这个方案建了一个 GitHub gist。所以，申请之前先弄清楚项目在做什么，是个好主意。

## 选定命运：挑项目与被确认

决定性的时刻来了——导师之旅到了做选择的时候，我必须挑一个项目。建好 LFX Mentee 账号、浏览了可选项目之后，我手上有一份清单。每个项目看上去都各有各的意思。

> 💡 **译注**：LitmusChaos 用 Operator 模式做混沌工程，`chaos-operator` 监听 ChaosEngine 这类自定义资源（CR），据此创建临时 Pod 去注入故障；`chaos-exporter` 则把每次实验的结果暴露成 Prometheus 指标。之所以拆成两个组件，是因为「注入故障」和「观测实验结果」的生命周期完全不同——前者按需起停，后者需要长期被 Prometheus 抓取。

但有一个项目格外突出：LitmusChaos 的「[Enhance Chaos-Operator and Chaos-Exporter](https://mentorship.lfx.linuxfoundation.org/project/bd6e875a-a64c-4405-af1c-677d8c45014b)」。我决定就它了，因为从 LFX 导师计划的第一期起我就想和 LitmusChaos 一起工作，而这个项目正好同时对上我对 Operator 和 Prometheus 的兴趣。

![GitHub 上 [LFX-Q2]：增强/升级 chaos operator 与 chaos exporter 模块的项目页面截图](https://www.cncf.io/wp-content/uploads/2023/09/miyq2kosd0j72bzo9y4y.png)

我点了一下「Apply」，把数字骰子扔进场里，提交了申请。接下来能做的只有等确认邮件。

邮件来了，标题就把一切说清了：「Congratulations! You're In!」读到这封邮件时我的兴奋无法形容——我知道自己已经在 LitmusChaos 的 LFX 导师计划里占到了一个位置。

选择已定、确认在手，我准备好进入导师之旅的下一章：在 LitmusChaos 里探索混沌工程的世界。冒险就要开始，我迫不及待想跳进去。

## 上手干活：我承担的工作

项目选定、名额到手，接下来就是撸起袖子钻进细节。这一节我会带你走一遍我在项目里遇到的任务、挑战和发现。我们直入正题。

我的项目要动 LitmusChaos 的好几个组件，也就是 `chaos-exporter`、`chaos-operator`、`litmusctl`。

[Shubham Chaudhary](https://github.com/ispeakc0de)、[Vansh Bhatia](https://github.com/vanshBhatia-A4k9) 是我在这段导师期的导师。后来 [Saranya Jena](https://github.com/Saranya-jena)、[Sarthak Jain](https://github.com/SarthakJain26) 也加入了。我和他们每周开同步会：会上回顾上次会议定下的目标、讨论进展、评审我提交的 PR，并确认接下来想推进的新目标。我们的会议记录都写在 Docs 里，如下图所示。

一开始，我先读 [LitmusChaos 文档](https://docs.litmuschaos.io/)、搭好本地环境、用上 litmus，并在本地集群里跑 litmus。这让我对 litmus 的工作方式有了大致概念；Shubham bhaiya（印地语中对兄长的称呼）还给我讲了 litmus 的各个组件和它的架构。

接着就该进项目了：我以给 [Chaos-Exporter](https://github.com/litmuschaos/chaos-exporter) 添加单元测试作为起点，配合每周同步会和讨论，提了第一个 PR。从这个任务里，我学到了 Go 的单元测试、如何 mock 函数，以及很多别的东西。

然后是第二个任务。这时 Sarthak 和 Saranya 加入了，我被分配去改 [litmusctl](https://github.com/litmuschaos/litmusctl)——这是 LitmusChaos 社区开发的命令行工具，提供一整套命令来管理、配置和控制混沌工程实验的各个方面。我们同样在文档里跟踪任务。

做这个任务时我碰到了不少挑战，不过都在每周同步会上理清了。这个任务花了我很长时间，最终把 PR 提了上去。接下来是测试改动、评审 PR，然后在一遍又一遍解决失败的检查（以及 force push）之后，我们拿到了这样的结果：

而最棒的是，这些改动成了 [litmusctl](https://github.com/litmuschaos/litmusctl/releases/tag/0.23.0) 新版本的一部分。

从导师计划开始我就一直在贡献，从修小 bug 到引入新改动。这些贡献让整个导师期更有意思。要是我把每一件都展开讲，这篇博客大概永远写不完。（夸张一下。）

## 好，你做了这些那些

这段导师期很棒：和出色的导师一起在多个项目上工作，这对我的开源之路会起到关键作用。

整个导师期我一共提了 **5 个 pull request**。其中 **2 个**成功合并进项目，另外 **3 个**当时仍在评审中。

我还写了一篇博客「[Exploring litmusctl: A Comprehensive Guide](https://dev.to/nageshbansal/exploring-litmusctl-a-comprehensive-guide-170k)」发到 [Litmus 博客](https://dev.to/t/litmuschaos)。这篇博客讲解如何使用 litmusctl 的新版本。

LitmusChaos 每月都会举办社区与贡献者会议，我有机会在会上展示自己的工作并做现场演示。

然后，我从 LFX 导师计划毕业了……但探索混沌并不会就此结束。

## 结语：从混沌到清晰

总的来说，我在 LitmusChaos 的 LFX 导师计划之旅既充满挑战，也收获颇丰。以新人身份穿行于庞大的 CNCF 项目版图确实容易不知所措，但有了对的资源和指导，它会变成一场令人兴奋的冒险。

LFX 导师计划把我连接到有经验的导师身边，他们在整个旅程中提供了关键支持。关键收获包括：选一个与你的兴趣对齐的项目、认真准备申请材料、主动与导师和社区互动。

导师期内我对 LitmusChaos 做出了有意义的贡献。这些贡献不只提升了我的技能，也丰富了 LitmusChaos 的生态，并帮到了别人。

从计划毕业之际，我期待继续探索混沌工程与开源。对正在考虑走类似路径的人，我鼓励你抓住这个机会，在开源世界里学习、成长。你的冒险在等你。

在收尾之前，要大声致谢并衷心感谢这些了不起的人——Litmus 团队！你们为打造 litmusctl 这样优秀的工具所付出的心血，不会被忽视。

想更多了解 LitmusChaos，可以在 [GitHub](https://github.com/litmuschaos/litmus) 和 [Slack](https://kubernetes.slack.com/?redir=%2Farchives%2FCNXNB0ZTN) 上加入我们的社区。

是时候让混沌开始了！🚀🔥

Nagesh Bansal
LitmusChaos Contributor
[Linkedin](https://www.linkedin.com/in/nagesh-bansal/) | [Github](https://github.com/Nageshbansal)

---

## 总结

- **LFX 的筛选关口在申请材料**。作者把「我会怎么做」写成 gist 放进求职信，等于提前证明了动手能力；反过来，只交简历和套话的学生最容易被刷掉。
- **新手的第一站该是测试**。`chaos-exporter` 的单元测试任务难度可控、能被快速评审，同时也是熟悉 Go 工程惯例（mock、断言）的低风险入口。
- **PR 不等于合并**。5 个 PR 只有 2 个合并、3 个还在评审——这在开源项目里是常态而非失败，能否推进取决于每周同步会上是否把阻塞点讲清楚。
- **改工具要跟着上游的破坏性变更走**。`litmusctl` 需要适配 LitmusChaos 3.0.0-beta9 起的新架构与重建的 chaos-center，这类「升级适配」工作最终以 **0.23.0** 发版落地，比新增特性更容易被接受。
- **导师期的产出可以复用**。作者把 `litmusctl` 的用法写成教程发到 Litmus 博客，再在社区月度会议上做 demo，贡献因此从代码扩展到文档与传播。
