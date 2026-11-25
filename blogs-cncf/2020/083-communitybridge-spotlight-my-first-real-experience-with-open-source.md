# CommunityBridge Spotlight：我第一次真正参与开源

> 原文标题：CommunityBridge Spotlight: My first real experience with Open Source
> 原文链接：https://www.cncf.io/blog/2020/09/09/communitybridge-spotlight-my-first-real-experience-with-open-source/
> 发布日期：2020-09-09
> 原文作者：Arthur Silva Sens

---

## 核心要点

- 作者此前一直以为开源项目「太复杂、自己不够格」，实际上几乎每个 CNCF 项目都备好了入门标签：Prometheus 的 `low hanging fruit`、Kubernetes 与 Thanos 的 `good first issue`、Linkerd 的 `help wanted`，他的第一个 PR（[prometheus#7231](https://github.com/prometheus/prometheus/pull/7231)）只改了文档。
- 他入选的是 KubeVirt 的「改进可观测性」课题，导师来自德国与以色列、同伴学员来自印度、他自己在巴西——跨四个时区，异步沟通（Slack、邮件列表）是唯一的协作方式。
- 最耗时的不是写代码而是表达：因为写不清楚问题和 PR 意图，他直到项目开始一个月后才真正开始编码。
- 他的 PR 被阻塞了两到三周（[kubevirt#3636](https://github.com/kubevirt/kubevirt/pull/3636)），原因是 KubeVirt 社区活跃但评审者不足；这段时间他转去学 KubeVirt、Kubernetes 与 Prometheus，并写了每周博客。
- 他建议「遇到阻塞时不要过度贪心接活」：他自己曾志愿去接 Linkerd 的 issue，等自己的阻塞解除后已无时间履约，只能尴尬地告知社区。
- 他最终为实习辞去全职工作，理由是 Linux Foundation 提供的津贴对巴西这类货币弱势国家相当可观，而且能与 Red Hat、Grafana Labs、SUSE、Apple 的工程师协作。

## 导读

这是一位巴西工程师对三个月 CNCF 导师计划的坦率复盘，重点不在技术产出，而在「新人到底会卡在哪里」。他给出的答案是三类非技术障碍：用非母语把问题说清楚、被社区评审队列阻塞、以及冒名顶替综合征带来的自我怀疑。文章还给出了可操作的对策：用写博客练表达、在阻塞期补领域知识但不要过度承诺、以及主动把问题带到社区会议上。读完你能判断自己是否适合这类项目，也能看清「入门标签 → 第一个 PR → 完整课题」这条实际路径长什么样。

---

*本文是 CommunityBridge 实习生 [Arthur Silva Sens](https://www.linkedin.com/in/arthursilvasens/) 的客座文章。*

我刚从 Linux Foundation 的 [Community Bridge](https://communitybridge.org/) 实习项目结业，想分享一下自己的经历，并说明为什么你若刚接触开源或云原生世界，也应该考虑申请。

我此前已经有一些云原生项目的经验，在工作中使用云原生工具已有几年。正是靠它们，我拿到了第一份全职工作——先做基础设施分析师，后来做云架构师。如果你正在读这篇博客，我猜你至少知道 CNCF 在做什么，也认识它的一些项目，比如 Kubernetes 和 Prometheus。

尽管我一直想为开源项目做贡献，但我总是过分谨慎，并且有一种错误的感觉：这些项目超级复杂，我不够格去帮忙。你后面会读到，这完全不成立——你总能以某种方式做出贡献！

## 我是怎么知道 Community Bridge 计划的？

我喜欢 Twitter（笑），我承认我的账号不是你能找到的最技术的那一类，但我确实关注了一些 CNCF 项目的 Twitter 账号。于是某一天，我偶然看到了[这条推文](https://twitter.com/PrometheusIO/status/1258807895124303872)：

读到它之后，我立刻去搜了更多信息，找到了一份非常庞大的、需要帮助的项目清单。我几乎把清单上的每个 issue 和项目都看了一遍，找到它们的贡献指南，并注意到几乎每个项目都有标注为简单、对初学者友好的 issue，比如 [Prometheus 的「low hanging fruit」](https://github.com/prometheus/prometheus/issues?q=is%3Aissue+is%3Aopen+label%3A%22low+hanging+fruit%22)、[Kubernetes](https://github.com/kubernetes/kubernetes/issues?q=is%3Aopen+is%3Aissue+label%3A%22good+first+issue%22) 和 [Thanos](https://github.com/thanos-io/thanos/issues?q=is%3Aopen+is%3Aissue+label%3A%22good+first+issue%22) 的「good first issue」，以及 [Linkerd 的「help wanted」](https://github.com/linkerd/linkerd2/issues?q=is%3Aopen+is%3Aissue+label%3A%22help+wanted%22)。对于那些从未给项目贡献过、想要开始贡献的人（比如三个月前的我）来说，这些是完美的 issue。一个例子是我为 Prometheus 提交的[那个 PR](https://github.com/prometheus/prometheus/pull/7231)（那是我给 CNCF 项目提交的第一个 PR），它只要求改一些文档。

幸运的是，几天之后[我被选中了](https://github.com/cncf/mentoring/blob/master/communitybridge/2020/q2/selected_projects.md#improve-observability)，去帮助 [KubeVirt](https://github.com/kubevirt/kubevirt) 社区改进它的可观测性。

闲话少说，让我讲讲实习结束后得到的几条关键收获与思考——那些帮我成为更好软件工程师的东西。

> 💡 **译注**：为什么「改文档」的 PR 值得当成第一件事做？因为它的价值不在代码，而在把整条流水线走通一遍：fork、分支、提交、CI、DCO/CLA 签署、review 意见、合入。这些环节与改一行核心逻辑所需的流程完全相同，但风险为零。对维护者来说，一个文档 PR 也足以判断你是否读得懂贡献指南、写得清 commit message。

## 清楚说明你的预期与能力

我和导师的第一次会议进行得相当顺利。我的同伴学员 Hritvi 和我都很明确地表示，我们此前从未接触过 KubeVirt。我还告诉他们，我做容器和 Prometheus 相关工作已有几年，而对虚拟化的了解几乎为零。

那次对话之后，他们就知道能从我和不能从我这里期待什么。如果完成我的任务需要某项我当时并不具备的知识，导师会很乐意指导我，或者提供文档。

第一次会议里我们还聊了另一个话题：「到实习结束时我希望达成什么」。我最初的愿望是学会如何为开源项目做贡献，并提升任何为开源职业生涯所需的技能。结果我发现，我最需要的技能恰好是我多年来一直忽略的技能 😣 它们常被称作[「软技能」](https://en.wikipedia.org/wiki/Soft_skills)，本文后面我会多聊一些。

## 提升你公开写作与演讲的英语能力

尽管我认为自己的英语总体还不错，沟通却是我在实习中遇到的第一个真正的问题。一切从写作开始。

与 KubeVirt 社区最常见的沟通形式是异步的，比如 Slack 消息和邮件列表（我很确定这对其他所有开源社区同样成立）。我住在巴西，我的同伴学员来自印度，我们的导师来自德国和以色列。我们生活在世界上非常不同的地方，时区差异是真实的问题。一开始我在写作上挣扎很多，常犯低级的语法错误，或者没能把想法和遇到的问题说清楚。如果导师和社区成员看不懂发生了什么，他们就没法帮我，对吧？这导致了一些延迟，结果我在项目开始一个月后才真正开始编码。更糟的是，我最初的几个 PR 也没把自己想做什么说清楚，评审者很难理解、也很难给出必要的建议。

那么，提升写作的唯一办法……就是写！这不是废话嘛。试着写关于你正在做的事的博客，哪怕你觉得没人会看，先让自己习惯它。当然，有些工具在这个过程中帮了我很多。[Grammarly](https://www.grammarly.com/) 是**必须**的，Google Translate 也每天开着一个标签页。如果你想为 CNCF 的项目做贡献，我还建议加入 Slack 频道和邮件列表，养成读对话的习惯，学习人们如何相互交流，你很可能还会发现一些自己也能贡献的东西 🙂。

那公开演讲呢？这对我来说是个难题 😣。我非常内向，和一大群人说话时容易紧张，这导致我在会议上讲话时不如自己希望的那样清晰。我经常重复自己、会结巴，整体体验对我并不好。

我们每周都有导师与学员的会议。我的导师都是很好的人，非常友好，我现在在他们面前已经相当放松。**但**还有社区会议。那些是对公众开放的会议，世界各地的用户和贡献者都会来讨论任何与 KubeVirt 相关的话题。我的项目是通过实现新的指标来改进 KubeVirt 的可观测性。监控方案高度依赖具体用例，而我此前从未用过 KubeVirt，所以我不确定哪些用例需要新指标、哪些不需要。我别无选择，只能把这个话题带到社区会议上。老实说，如果那一刻我开着摄像头，人们会把我认成一颗熟透的番茄 😂！但我很高兴自己做了——有人建议我在 KubeVirt 的邮件列表上发起讨论，确实有人参与互动，还帮我写出了项目提案。

我很清楚自己的这个弱点，也真心希望在公开场合或大群体中讲话能变好。自从被选入 Community Bridge 以来，我参加了每一场 KubeVirt 社区会议。但这还不够，我也在尝试参加其他会议，比如 SIG-Observability 和 Prometheus 的会议。远谈不上完美，但当我感觉自己能对讨论有贡献时，我在尽最大努力鼓起勇气开口。如果谁有改善这个问题的建议，请一定联系我！

## 我是新人

在与 KubeVirt 协作的过程中，我接触了一群很有才华的人，而且每天都能看到精彩的贡献。我不可避免地会把自己的工作与他们比较，而且我很确定很多其他贡献者能用不到我一半的时间完成我的项目。一开始我为此感觉很差，常常为自己贡献得太慢而道歉。

我和导师聊了这种感受，他们明确表示对我的进展毫不失望。事实上，他们一直在给我正面反馈。我是带着对 KubeVirt 和虚拟化零知识的状态开始这个项目的，但每一周都在进步。这就是典型的[冒名顶替综合征](https://dictionary.cambridge.org/pt/dicionario/ingles/impostor-syndrome)！他们从来没期待我能做出和 Red Hat 的资深软件工程师同等的贡献——毕竟我是新人。如果我以为自己只有几个月经验就能和做了多年 KubeVirt 的工程师处于同一水平，那既傻又自私。

正如第一次导师/学员会议上所说，我的目标是学会如何做贡献，而这对我们这些新人来说并不是一个简单的过程。有很多我必须学的东西与改进 KubeVirt 可观测性无关，却是我做出贡献的必要前提。

如果想写出可持续的代码，单元测试和 e2e 测试是绝对必需的，尽管我当开发者已有多年，此前从未有过测试经验。

git-flow 也是我起初挣扎的地方。我整个职业生涯都在用 git，也知道使用分支和 Pull Request 的最佳实践，然而我工作过的几乎每家公司都不遵循这些实践，我只用过 `clone`、`add`、`commit` 和 `push` 这类最基础的 git 命令。我花了一些时间才真正理解稍微复杂一点的命令，比如 `rebase` 和 `cherry-pick`，乃至如何 `drop` 和 `squash` commit。我搞砸过很多 PR，比如[这个](https://github.com/kubevirt/kubevirt/pull/3500)，当时我在尝试解决合并冲突，结果我第一个较大的贡献带着一堆忘记 squash 或 drop 的无用 commit 被合入了。（这 100% 是我的错 😅）

## 预期会遇到阻塞

做软件开发时，途中遇到阻塞非常常见。

每一次「导师/学员」会议开始时都会问同一个问题：「你有任何阻塞吗？」导师的责任是确保我们这些学员能完成项目，而我们总有可能被某些自己没有知识或能力解决的问题卡住。这事确实发生在我身上。

在[我的一个 PR](https://github.com/kubevirt/kubevirt/pull/3636) 里，我对暴露 KubeVirt 工作负载指标的包做了一次较大的重构，当时我以为后续所有 PR 都需要这个 PR 先合入，否则会有太多合并冲突。

事实是 KubeVirt 社区相当活跃，每天都有若干 PR 和 issue 被创建，而我认为评审者数量不足以处理所有贡献。我关注了几个 CNCF 项目，只要我一天不开电脑，KubeVirt 和其他任何项目给我的通知量差异简直离谱。

评审者常常超负荷工作，而且我当时描述 PR 的清晰度也不是最好的，所以这个阻塞花了相当长时间才解决（大约 2~3 周）。那段时间我停掉了关于项目进展的[每周博客系列](https://medium.com/@arthursens2005/week-00-becoming-a-mentee-on-a-cncf-project-b0d07a8ae3f)，因为我没什么可写的。

与此同时，我把精力放在更深入地学习 KubeVirt 本身、Kubernetes 和 Prometheus 上。我试着寻找其他需要帮助的社区，并去与它们互动。本文下一节我会多讲一点。

不过嘿，遇到阻塞时去找更多活干，也别太贪心！永远记住这些阻塞终有一天会解除，而你此前积压的所有工作又会回来敲你的门！我犯过一个错误：志愿去解决其他项目的 issue，等我的阻塞解除后，我已经没时间帮他们了。这有点尴尬，但我不得不告知 Linkerd 社区我帮不上忙，尽管[当初是我自己志愿的](https://github.com/linkerd/linkerd2/issues/4660#issuecomment-649113017)。

## 与其他社区互动

在开始 Community Bridge 计划之前，我不知道的一件事是：所有 CNCF 项目都对公众如此开放，人们彼此之间如此友好。它们都有开放的社区会议，任何人都能参加并往讨论里加话题，你可以在[这里](https://www.cncf.io/community/calendar/)找到这些会议。它们都有公开的 Slack 频道，任何人都能加入并聊共同关心的话题（主要用 [CNCF 的 Slack](https://slack.cncf.io/) 或 [Kubernetes 的 Slack](https://slack.k8s.io/)）。

与维护者建立联系超级容易，如果你对某个项目有疑问，可以在对应的频道提问，某个你并不认识、完全没有义务帮你的人……会来帮你。

正如本文前面提到的，在被阻塞期间我去找了其他需要帮助的项目，也在努力更深入地学习 Prometheus 以及如何更好地改进 KubeVirt 的可观测性。我对 labels 的用法有很多疑问，无论怎么查都找不到能解答我疑问的指南。于是我去向 [SIG-Observability](https://github.com/cncf/sig-observability) 求助。

[Bartek Plotka](https://twitter.com/bwplotka) 是 Thanos 的共同作者、也是 Prometheus 的维护者，他很快建议我针对自己的具体问题[新建一个 issue](https://github.com/cncf/sig-observability/issues/18)。那个 issue 篇幅较长，我就不放截图了，但我对得到的跟进非常满意。

Bartek 回答了我所有问题，把这个话题带到了 SIG-Observability 社区会议上，关于「构建一个社区驱动的、覆盖可观测性方方面面的学习页面」的讨论也在邮件列表上继续了下去。啊，还有，如果你像我一样刚入门可观测性，我强烈推荐 Grafana Labs 的 [Richard Hartmann](https://twitter.com/TwitchiH) 的这个演讲：[Observability 101](https://archive.fosdem.org/2019/schedule/event/on_observability_2019/)。

多亏这些互动，我得以发现自己项目里很多做错的地方，[最初的提案](https://docs.google.com/document/d/1bEwrnZZkVsCtz0PSyzlxOdhupL6GTurkUYcz7TXFM1g/edit)和[当时被阻塞的那个 PR](https://github.com/kubevirt/kubevirt/pull/3636#issuecomment-657708341) 都做了大量修改。同时也收获了一些来自 KubeVirt 维护者的感谢，这总是让人开心 😁。

## 全身心投入实习

2020 年 1 月，我加入了巴西一家创新型公司 [Neoway](https://www.neoway.com.br/)。他们提供大数据分析和人工智能解决方案，帮助大大小小的公司做决策。

随着 COVID-19 疫情爆发，他们在帮助许多巴西州政府和市政当局做出正确决策方面发挥了重要作用，帮助民众度过我国当前面临的金融危机。

我在那里遇到的人都很不错，我也参与了一个很酷的项目。当时我用的技术栈相当酷：Ansible、Terraform、Kubernetes、Prometheus、Docker、Gitlab-CI，运行在混合云环境中——我们用 Google 的 GKE 跑容器化应用，用 IBM Cloud 在虚拟机（VM）上跑遗留应用（要是当时我就懂 KubeVirt 的能力就好了 🙃）。

话说回来，我在 5 月 22 日被 Community Bridge 计划选中，6 月 17 日从 Neoway 辞职。那是个非常艰难的决定——我为了一个实习辞掉了全职工作 🤔。

我梦想做开源这件事真的已有很多年，所以我真的很想投入大量精力，而同时做另一份全职工作相当困难。我每天 5:30 起床，做 KubeVirt 到 9 点，然后为 Neoway 工作到 18 点。之后我大约有 3 小时做体能训练（比如跑酷或街头健身）、做晚饭、洗澡，然后睡觉。周末我也在为实习工作，因为我实在很难适应要学那么多新东西。好吧，可以肯定地说我很快就精疲力尽了 🥵！

我对实习和全职工作两边的生产力都不满意，所以必须做决定。尽管 Neoway 很好，做这个决定倒不算太难。做开源确实是我的梦想，在 KubeVirt 我有机会与云原生世界里真正有影响力的公司——Red Hat、Grafana Labs、SUSE 和 Apple——的一流工程师共事并向他们学习；而且值得一提的是，Linux Foundation 还为我们学员提供了一笔丰厚的津贴！尤其是当你生活在一个货币相对美元弱势的国家，比如我 🤑。

在我全职投入实习之后，项目进展快了很多，我的生活质量变好了，整体也更开心。没有任何一天我会后悔这个决定。我遇到的人、他们分享给我的知识，都是无价的！

我想对我正式和非正式的导师表达感谢：[Daniel Belenky](https://github.com/danielBelenky)、[Daniel Hiller](https://twitter.com/dhill3r)、[Fabian Deutsch](https://twitter.com/dummdida)、[Roman Mohr](https://twitter.com/rfenkhuber) 和 [Luboslav Pivarc](https://github.com/xpivarc)，他们让这三个月成为真正愉快、改变职业生涯的经历。更不用提每一位在 Slack 频道回答问题、或通过 issue 与 PR 与我互动的社区成员。我希望有一天能当面见到你们所有人！

## 接下来做什么？

毫无疑问，我想作为志愿者继续为 KubeVirt 做贡献。我提出的东西还没能全部实现，所以还有很多工作要做。这也是一个继续向专家学习、成为更好软件工程师的绝佳机会。

分布式系统的可观测性一直是我很大的兴趣所在，所以我会持续关注每一个可能需要指标的新功能。我在以前的工作中用 ELK、Loki 和 Jaeger，但对可观测性的其他领域还不太熟悉，所以我希望未来也能参与到 KubeVirt 周边与日志和追踪相关的 issue 中。

KubeVirt 的主要功能是在 Kubernetes 之上做虚拟化，所以这绝对是我想要变得更强的领域。另外，我希望未来能够评审其他贡献者的 PR，而这要求我对 KubeVirt 有深入得多的理解。

关于职业，我在考虑去读并行与分布式计算方向的硕士……我想我对一个架构已有相当不错的想法：在 Kubernetes 上为有状态容器实现并行的[状态机复制](https://en.wikipedia.org/wiki/State_machine_replication)（PSMR），受 Prometheus 的 WAL 启发，以获得更快的恢复速度。当然，我也在找那些主要职责之一就是参与并贡献云原生项目的工作，尤其是 KubeVirt、Prometheus 和 Kubernetes。

如果你想聊聊，可以在 Twitter 上找到我 [@ArthurSilvaSens](https://twitter.com/ArthurSilvaSens)，这也是我在 CNCF 和 Kubernetes Slack 上的用户名，以及我的 [LinkedIn 主页](https://www.linkedin.com/in/arthursilvasens/)🙂

回见。

## 总结

- 开源的准入门槛比新人想象的低得多：带 `good first issue`、`low hanging fruit`、`help wanted` 标签的 issue 就是官方指定的入口，第一个 PR 完全可以是文档修改。
- 新人真正的时间黑洞是表达而非编码：作者因为写不清问题和 PR 意图，晚了整整一个月才开始写代码，这个成本远超任何技术难点。
- 跨时区协作里异步沟通是唯一可行方式，因此「写清楚」本身就是核心工程能力，练法是把日常进展写成公开博客。
- 阻塞期要区分「补知识」和「接新活」：前者是投资，后者是负债——作者的教训是志愿接了 Linkerd 的 issue 却无力履约。
- 冒名顶替综合征需要用外部基准校准：导师从未期待新人达到资深工程师的产出，拿自己与他人横向比较是错误基线。
- 这条路径有前提：它适用于有导师、有津贴、有明确课题的结构化项目（如 CommunityBridge/LFX）；纯自发贡献没有这种节奏保障，节奏要自己设计。
