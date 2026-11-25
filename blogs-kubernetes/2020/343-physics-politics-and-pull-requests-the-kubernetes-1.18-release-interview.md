# 物理、政治与 Pull Request：Kubernetes 1.18 发布团队负责人访谈

> 原文标题：Physics, politics and Pull Requests: the Kubernetes 1.18 release interview
> 原文链接：https://kubernetes.io/blog/2020/08/03/physics-politics-and-pull-requests-the-kubernetes-1.18-release-interview/
> 发布日期：2020-08-03
> 原文作者：Craig Box（Google），访谈对象 Jorge Alarcón

---

## 核心要点

- Kubernetes 1.18 于 2020 年 3 月 25 日发布，仅因 `kubernetes/utils` 的一个小 bug 推迟了一天，COVID-19 疫情本身没有让发布延期。
- 1.18 的主题是「fit and finish」（打磨细节）：alpha、beta、stable 三个阶段的新特性数量大致均等，既有稳定性收敛，也有新东西可试。
- 做 release lead 的投入是「大多数日子至少 4 小时」，且这 4 小时里绝大部分时间花在和人沟通，而不是写代码。
- Sidecar containers 增强（KEP-753）因为 KEP 作者与 SIG Node approver 之间缺乏协作，被连续多个版本推迟，最终移出 1.18、进入 1.19 讨论。
- 这一事件直接指向社区的结构性问题：需要标准化的 mentoring 计划，把新贡献者培养成 reviewer，再培养成 approver，才能分摊负载。
- 给下一任 release lead Taylor Dolezal 的建议只有一条——**过度沟通**：发布工作中 50% 是让发布发生，另外 50% 是带人。

## 导读

这是一篇播客转录稿，采访对象是 Kubernetes 1.18 的 release lead Jorge Alarcón，采访者是 Kubernetes Podcast 的主持人之一 Craig Box。访谈前半段讲他如何从计算生物学与高能物理转向软件工程，又如何在完全不懂 Kubernetes 的情况下靠 Slack 社区摸到门路；后半段进入正题，讲 1.18 的发布节奏、sidecar 增强被推迟的来龙去脉、疫情期间是否要延期的决策，以及 release lead 这个角色的真实工作量与传承机制。读完之后你会对 Kubernetes 发布流程里「人」的那一面有具体感受——为什么一个特性能不能进版本，往往不是技术问题而是协作问题。

---

COVID-19 疫情的爆发没能推迟 Kubernetes 1.18 的发布，但遗憾的是，[一个小 bug](https://github.com/kubernetes/utils/issues/141) 做到了——所幸只推迟了一天。这是 1.18 release lead [Jorge Alarcón](https://twitter.com/alejandrox135) 在 [3 月 25 日正式发布](https://kubernetes.io/blog/2020/03/25/kubernetes-1-18-release-announcement/)之前需要赶的最后一件事。

共同主持每周播出的 [Kubernetes Podcast from Google](https://kubernetespodcast.com/) 最棒的部分之一，就是能和那些把 Kubernetes 各个版本攒起来的人聊天。[Jorge 在 3 月做客第 96 期](https://kubernetespodcast.com/episode/096-kubernetes-1.18/)，[和上周一样](https://kubernetes.io/blog/2020/07/27/music-and-math-the-kubernetes-1.17-release-interview/)，我们很高兴把这次访谈的转录稿带给你。

如果你更想听「有声书版本」，包括本月晚些时候 1.19 发布时的另一场访谈，可以在你常用的播客平台[订阅节目](https://kubernetespodcast.com/subscribe/)。

过去几周里，我们和多位长期 Kubernetes 贡献者与 SIG lead 聊过：[David Oppenheimer](https://kubernetespodcast.com/episode/114-scheduling/)、[David Ashpole](https://kubernetespodcast.com/episode/113-instrumentation-and-cadvisor/) 和 [Wojciech Tyczynski](https://kubernetespodcast.com/episode/111-scalability/)。这些节目都值得你遛狗时多走两圈听完！

---

**ADAM GLICK：你以前是物理学家。我必须问一句，你做的是哪个方向的物理？**

JORGE ALARCÓN：在我还在学数学的那些日子里，我做过[计算生物学](https://en.wikipedia.org/wiki/Computational_biology)，也碰过一点高能物理。计算生物学占据了我大部分时间。它本质上是在探索一个大问题：我们已经有蛋白质的结构，知道它们由什么构成；现在想基于这个结构，预测[它们会如何折叠](https://en.wikipedia.org/wiki/Protein_folding)、会如何表现——这实际上就通向药物设计、疫苗设计，以及任何你能想到的、与生命体有关的东西。

**ADAM GLICK：这看起来能很自然地过渡到生物信息学之类的地方。你有往那个方向走过，还是直接去了别处？**

JORGE ALARCÓN：两者确实相关，我也和一些专门做生物信息学的人有过一点合作，但我从未真正拐进那条路。说实话，我在计算生物学上的核心兴趣甚至不在生物学本身。生物学通常是这个领域的卖点，也是人们真正感兴趣的地方，因为蛋白质工程能做出各种很酷很了不起的事。

这当然很好，我不想贬低它。但我真正在意的是：生物学是一门如此「真实」的学问，复杂得惊人。而你必须设计的那些数学和模型——用来研究这些系统、用来预测别人真的能实验和测量的东西——深深吸引了我。那种复杂度、那种美感、那些机制，以及你穿过数学去看事物时看到的所有结构，就是打动我的东西。

**ADAM GLICK：你是怎么从那个世界进入 Kubernetes 世界的？**

JORGE ALARCÓN：这既是个很无聊的故事，也是个很有意思的故事。

[笑声]

我在物理上做了自己该做的事，挺好的，也很有意思。但到了某个时候，我想——在学术界工作——至少我的感受是，你周围的人通常都是学者，无非是另一群物理学家、另一群数学家。

但你很少真正有机会把自己在做的东西交给别人去用。哪怕是数学家和物理学家，我们做的东西也极其专门化，你可能只找得到三个、四个、五个人能真正理解你说的全部内容。很多人能get到大意，但理解细节的人相当少。

我绝对热爱技术、软件工程、写代码这些东西的一点，就是一切都如此开放和透明。你可以用 Python 写一个库、发布出去，然后突然全世界真的会用它、消费它。因为我看到的是，这里有一条很宽的通道：你可以在非常复杂的东西上工作，可以把它讲清楚，而人们真的能拿去，往他们自己的方向跑。事情大概就是这样发生的。

某个时候，纯属偶然和运气，我在网上遇到了一群人，他们正在筹建一个新的非营利组织，叫 [Data for Democracy](https://datafordemocracy.org/)。整个想法就是：互联网，尤其是 Twitter——我们就是在 Twitter、在互联网上聚集起来的。我们有大量数据科学家、软件工程师之类的人。如果我们聚到一起，去解决一些真正影响普通人日常生活的问题会怎样？项目非常多：帮 ACLU 为他们在做的某件有意思的事收集数据；为地方政府收集和分析数据——哪里的路面有坑，用水量是多少。

试着把我们懂的科学的全部，和我们能写的代码结合起来，给出一个良好、易消化的想法，让人们说：好，这说得通，我们来采取行动——政策也好、行动也好，随便什么。我开始和 Data for Democracy 这个群体合作，那是一群很棒的人。而我觉得可以「怪罪」为 Data for Democracy 负责的人——想出这个点子并把它运转起来的人——叫 Jonathan Morgan。最终我们开始一起工作。他创办了一家创业公司，我过去和他一起干。正是这件事把我从物理带走，带进了软件工程的世界——毫无疑问，是 Data for Democracy。

**ADAM GLICK：你在那里工作时用 Kubernetes 吗？**

JORGE ALARCÓN：不用，简单得不能再简单了。你只是想办法拿到一些数据，建几个 [IPython notebook](https://ipython.org/)，搭几个非常简单的 MySQL 数据库，就这样。

**ADAM GLICK：你从哪里开始用 Kubernetes？是在你开始给它做贡献、参与社区之前，还是你直接就跳进去了？**

JORGE ALARCÓN：我第一次用 Kubernetes，也是在我的第一份工作里。所以在我真正成为软件工程师之前，并没有受过多少软件工程方面的专门训练。我就是从物理学家变成了工程师。在我搞物理的日子里，至少在计算机这一侧，我受的是彻头彻尾的老派系统管理员训练：你手上有 10 台、20 台电脑，你知道它们物理上在哪里，你还得亲手接线。

**ADAM GLICK：全是宠物——永远都是宠物。**

JORGE ALARCÓN：[笑声] 你得维护那些巨大的 Python、bash 脚本，三、五个主版本并存，全因为做一次升级会弄坏某个非常重要的东西，而你根本不知道该怎么修。那就是我的训练，那就是我学做事的方式，那些就是我会做的事。

到了这家公司——创业公司——我们基本上是从零开始。我们在做几个应用，边做边测，部署到几台托管实例上。但和所有事情一样，有大量重复劳动是我们想自动化的。整个问题是：好，经过好几天的工作，我们终于把这个版本的应用在这些机器上跑起来了。

它对互联网开放，人们可以来测试。但结果发现，它现在比这个仓库所有 master 分支上的最新代码落后两周，于是我们想更新。我们就得再走一遍流程：把它拉起来，创建新机器，把整套事再做一遍。说实话，我当时完全不知道 Kubernetes 是什么。我当时的老板跟我提到：嘿，我们应该用 Kubernetes，因为看起来 Kubernetes 也许能在这里帮上我们。我们做了一些——我想称之为研发。

其实就是在玩——再说一次，创业公司、小公司、小团队，所以实际上就是我自己在折腾 Kubernetes，试着让它跑起来、让它工作。我完全迷失了。我不知道自己在干什么——懂得不够多，对 Kubernetes 该怎么帮我也毫无概念。那时我做了力所能及的最好的 Google 搜索，没找到多少例子，也没找到多少博客文章。那还是很早的时候。

**ADAM GLICK：那大概是什么时间？**

JORGE ALARCÓN：三四年前，所以肯定不是 1.13。这是我现在能给出的最好估计。但我找不到任何好例子、任何教程。我唯一能拿到手的书是 Joe Beda、Kelsey Hightower 和另一位作者写的（我忘了是谁了）。那本叫《[Kubernetes—— Up and Running](http://shop.oreilly.com/product/0636920223788.do)》？

总的来说，我现在把它当参考书用——它真的很不错。但作为初学者，我依然迷失。他们给了各种了不起的例子，提供了应用，但我完全不明白为什么有人会需要一个 Pod，为什么需要 Deployment。所以我最后的办法是找一个真正懂 Kubernetes 的人。

偶然地，在我永无止境的 Google 搜索中，我找到了 [Kubernetes Slack](http://slack.kubernetes.io/) 的链接。我跳进 Kubernetes Slack，希望有人能帮我一把。那就是我进入 Kubernetes 社区的入口。我不断在 Slack 里探索，看人们在聊什么、在问什么，试着理解它的意义，就这样不停迭代。到了某个时候，我想我算是上手了。

**ADAM GLICK：是什么让你决定去做 release lead？**

JORGE ALARCÓN：这个问题的答案，也就是我为什么一直在给 Kubernetes 做贡献的答案。我真的只是想能帮上社区。Kubernetes 是我绝对热爱的东西。

把 Kubernetes 和老派系统管理相比：几年前，我花一整周才能为一个应用创建一个可以运行的节点。我花了好几个月才做出某个勉强像 Ingress 资源的东西——只是配好 Nginx，让别人真的能用上我的应用。而我能用五分钟做完所有这些事，这一点真的迷住了我。再加上得怪物理：搞物理的那些想法让我很喜欢模式，而我很喜欢 Kubernetes 的设计。

等我真正上手之后，我爱上了它一切设计的方式，只想更多地了解它。我想帮助贡献者，想帮助真正把它建起来的人，想帮助维护它，想为新贡献者和新用户提供信息。与其让他们花几个月才跑起来，不如我们聊聊你的问题，然后在一个小时左右把它修掉。

**ADAM GLICK：你现在在一家隐形创业公司工作。可以合理假设他们在用 Kubernetes 吗？**

JORGE ALARCÓN：是的——

[笑声]

——所有东西都用。

**ADAM GLICK：你能说说 [Searchable](https://www.searchable.ai/) 是做什么的吗？**

JORGE ALARCÓN：我们想做的东西，有点像给文档用的搜索引擎。通常人们有问题就上 Google，大多数情况下你能拿到好答案。你可以问很随机的东西，比如「大象有多重？」

想想其实挺随机的，但 Google 会给你答案。我们要做的是类似的事情，但对象是文件。本质上，是给你的文件用的搜索引擎。大多数人的本地机器里都塞满了——至少我的是，我有几十 GB 的各种文件。

我有 Google Drive，有很多文档存在邮箱之类的地方。所以想法是构建一个能把所有这些碎片连起来的搜索引擎。除了做简单的词搜索——比如「Kubernetes interview」，把包含我们刚才那些问题的文档找出来——我还可以问：我上周测 Prometheus 时发现的那个 issue 是什么？它能读我的文件，通过自然语言处理理解内容，然后给出答案。

**ADAM GLICK：本质上是一个针对你个人、非公开信息的 Google？**

JORGE ALARCÓN：希望如此。

**ADAM GLICK：你做 release lead 的这份工作——它是你日常工作的一部分，还是你在晚上和周末另做的？**

JORGE ALARCÓN：都是。严格来说，我的日常工作就是继续做应用、构建它需要的东西、维护基础设施等等。我进这家公司时——顺便说，把我招进公司的人也是我在 Data for Democracy 时期认识的——我们开始聊工作。

我提到我在 Kubernetes 社区做很多事，问他我能不能继续做。让我意外的是，答案不只是「可以」，而是：你可以在日常工作中做。至少目前，我就是平衡——尽量把事情组织好。

有些日子我专注 Kubernetes，有些早上做 Kubernetes，然后下午做 Searchable，或者反过来，来回切换，尽量平衡工作量。但做 release lead，肯定量很大，所以晚上和周末也得搭进去。

**ADAM GLICK：做 release lead 要花多少时间？**

JORGE ALARCÓN：视情况而定，但如果非要估一个数，至少大多数日子你得能投入四个小时。

**ADAM GLICK：一天四小时？**

JORGE ALARCÓN：对，大多数日子。波动很大。比如发布周期刚开始时，你不需要投入那么多，因为本质上你只是在等、在帮人们做好准备：人们在写 [Kubernetes Enhancement Proposal](https://github.com/kubernetes/enhancements/tree/master/keps)、在实现它们，你回答一些问题。那相对轻松。但大部分时候，这四个小时都花在和人们交谈上，只是确认：嘿，人们真的在写他们的增强提案吗，我们想要的增强提案都齐了吗。这四个小时里的大部分，是到处走、和人聊天、确认事情在被推进；如果有谁需要帮助，就把他们指到能拿到答案的正确位置。

**ADAM GLICK：Searchable 从你做这件事里得到什么？**

JORGE ALARCÓN：物质上，什么也没有。我们追求的是回馈社区。我的经理/老板/homeslice——我跟他说过我要叫他 homeslice——我们俩都有开源工作经验。某个时期他也在做一个我大概会念错名字的项目，Apache 的 Mahout。

他也有这样的经历。我们俩都有这个共同的想法，努力为 Searchable 构建对人们有用的东西，同时也构建知识、构建指南、构建对社区有用的应用。至少我现在能做的一件事，就是担任 Kubernetes 团队的 lead，这是回馈社区的一种方式。我们在用 Kubernetes 跑自己的东西，那就试着让事情平衡。

**ADAM GLICK：Lachlan Evenson 是 1.16 的 release lead，也[做客过第 72 期](https://kubernetespodcast.com/episode/072-kubernetes-1.16/)，这次发布他回来担任[荣休顾问（emeritus advisor）](https://github.com/kubernetes/sig-release/tree/master/release-team/role-handbooks/emeritus-adviser)。你从他身上学到了什么？**

JORGE ALARCÓN：哦，一切。而且这一切其实从 1.16 就开始了。就像你说的，他是个了不起的人。能和他共事真的是个机会。1.16 期间我是 CI Signal lead，而 Lachie 非常亲力亲为。

他不是那种给你一张清单然后说「去做」的人。他真的会来找你、和你聊，更多是和你一起干。1.16 我们一起工作时，我在 CI Signal 上学到了很多。尤其是因为为了确保 1.16 能就绪，我们什么都聊，我也顺带学到了 release lead 必须知道、必须能做到、必须去推动才能让一个发布出门的那些东西。

现在这次发布里，有大量信息非常有用，很多建议和通用的智慧都派得上场。对大多数影响面大的事，我们一直在沟通：我在做这个，你在做那个，给点建议。本质上我们做的每一件事都像代码评审：你做完，然后等别人给意见。这一直是我们合作关系中很有力的部分。

**ADAM GLICK：你会说这次发布的主题是什么？**

JORGE ALARCÓN：我觉得主题之一是「fit and finish」（打磨细节）。有很多特性从 alpha 升到 beta、从 beta 升到 stable。我们要确保用户有好的体验。运维人员和开发者都只想尽可能去掉更多 bug、改进流程。

但另一件很酷的事是，我们的 alpha、beta、stable 分布大致均衡。我们同时也在引入很多新特性。所以除了让 Kubernetes 对现有用户更稳定，我们也在做新东西，让人能在下个版本里试一试，看看未来的效果。

**ADAM GLICK：你们有发布团队的吉祥物吗？**

JORGE ALARCÓN：算是吧。

**ADAM GLICK：是什么/谁？**

JORGE ALARCÓN：[笑声] 我说「算是」，是因为我把这个吉祥物用在了 [logo](https://twitter.com/KubernetesPod/status/1242953121380392963) 里，而那个 logo 的灵感来自大型强子对撞机（LHC）。

**ADAM GLICK：哦，太棒了。**

JORGE ALARCÓN：作为 release lead，我真的必须抓住这个机会，把 LHC 用作吉祥物。

**ADAM GLICK：我们请过[一些 LHC 的人上节目](https://kubernetespodcast.com/episode/062-cern/)，我知道他们会听，他们会为此兴奋的。**

JORGE ALARCÓN：[笑声] 希望他们喜欢这个 logo。

**ADAM GLICK：如果你看这个版本，这个版本里哪个部分、哪个新增的东西是你个人最兴奋的？**

JORGE ALARCÓN：就像父母没法挑哪个孩子是自己最喜欢的，你真的没法挑出某个具体的东西。

**ADAM GLICK：我们在网上和 issue 里一直关注一个叫 [sidecar containers](https://github.com/kubernetes/enhancements/issues/753) 的增强提案。你能标记一个 Pod 里容器的启动顺序。Tim Hockin 代表多位 SIG Node 贡献者[发了一条长评论](https://github.com/kubernetes/enhancements/issues/753#issuecomment-597372056)，提出了关于这件事的社会、流程和技术层面的担忧——特别是它被移出 1.18、现在转向 1.19。你对此有什么想法？**

JORGE ALARCÓN：sidecar 这个增强提案确实很有意思。首先，非常感谢 KEP 的作者 Joseph Irving；也非常感谢 Tim Hockin，他表达了 SIG Node 的 approver 和维护者的观点。在继续之前，我想补充一点背景：在 Kubernetes 社区里，我们有贡献者（contributor）、评审者（reviewer）和批准者（approver）。

贡献者是写 PR、提 issue、排查 issue 的人。评审者是专注项目内一个或多个特定领域的贡献者。批准者是项目内一个或多个特定领域的维护者。所以你可以把 approver 理解为在某个仓库、或仓库内某个位置拥有写权限的人。

sidecar 增强提案的问题在于，它已经被推迟了多个版本，原因在于 KEP 作者和项目特定部分的 approver 之间缺乏充分协作。值得一提——这在最初讨论中也提到过——这显然会让贡献者和 approver 双方都感到沮丧。从贡献者这边看，你在做一件事，你在尽最大努力确保它能工作。

想做出会被人们使用的东西——从 approver 这一侧，而且我认为对 Kubernetes 社区里几乎每个人来说，我们都真的很兴奋看到这个项目成长。我们想帮忙改进它，我们喜欢新人进来做新的增强、修 bug 等等。

但限制之一是，一天只有那么多小时，我们一次只能做那么多事。所以人们以各自最合适的方式排优先级，有些事就落后了。很多时候，落后并不是因为人们不想让它继续推进，而只是资源和人都有限。

我认为围绕 sidecar 增强提案的这场讨论非常有用，它指向了我们需要更标准化的导师（mentoring）计划。这是多个 SIG 正在做的事，比如 SIG Contribex、SIG Cluster Lifecycle、SIG Release。想法是把某种导师体验标准化，以便更好地培养新贡献者成为 reviewer，最终成为 approver。

因为归根到底，如果我们有更多了解 Kubernetes、或了解 Kubernetes 某个具体领域的人，我们就能更好地分摊负载，也能对任何新出现的事情更好地协作。我认为 sidecar 增强提案让我们看到，导师制是值得做的事，而且我们需要多得多的导师制。因为无论我们做多少工作，项目里都会持续冒出新东西。而越多的人能自在地在这些非常复杂的 Kubernetes 领域里工作，我们的处境就越好。

**ADAM GLICK：考虑到当前的全球健康状况，有人谈过推迟 1.18 吗？**

JORGE ALARCÓN：我们想过，计划是先等等，看大家的感受。我们努力确认人们能自在地继续工作，所有人都在交付新的增强、修测试，发布团队的成员在确认事情有在推进。我们想看到人们是自在的、能继续做他们的工作。有一刻我其实想过干脆直接推迟——我们多给点时间，希望到某个时候事情能好转。

但人们只是继续做他们了不起的工作。没有延期，整个过程中没有任何阻碍。所以到某个时候，我就想，我们按现有时间线走，看看会怎样。而现在，事情或多或少已经定了。

**ADAM GLICK：分布式团队的惊人力量。**

JORGE ALARCÓN：对，确实。

[笑声]

**ADAM GLICK：[Taylor Dolezal 被宣布为 1.19 的 release lead](https://twitter.com/alejandrox135/status/1239629281766096898)。你知道这个选择是怎么做出来的、由谁做的吗？**

JORGE ALARCÓN：其实是我来选 lead 的。惯例是当前发布团队的 lead 去看人，首先看谁有兴趣，然后在有兴趣的人里，看谁能干这活、谁对发布团队和整个 Kubernetes 社区足够熟悉、谁真的能在接下来（希望是）三个月里投入这些小时数。

首先，我认为 Taylor 一直是我团队的一部分。所以有发布团队，发布团队下面有多个子组。其中一个子组其实就是为我和我的 shadow 设的。这次发布里，是我的 mrbobbytables 和 Taylor。Taylor 自愿接手 1.19，我相信他会做得很棒。

**ADAM GLICK：我也这么认为。你会给 Taylor 什么建议？**

JORGE ALARCÓN：尽可能过度沟通。通常，如果你已经到了做一个发布的 lead、哪怕是 shadow 的位置，你或多或少熟悉很多工作——CI Signal、增强提案、文档等等。很多人如果知道怎么做自己的工作，可能会告诉自己：是啊，我能做——不用担心，我就去签这个 PR、调这个测试，随便什么。

但有意思的一点是，每当我们真的在做一次发布时，50% 的工作必须投入到让发布真的发生，另外 50% 的工作必须投入到带人上：确保新人、新成员能学到做你的工作所需的一切——当你是一个子组或整个团队的 lead 时。每当你看到有事情需要发生，就过度沟通。

试着把机会留给别人去做这件事，并尽可能多地和他们过度沟通，确保他们在学到需要学的东西。如果你和对方都不知道发生了什么，那我可以过度沟通，这样希望有人会看到你的消息来救场。这种情况经常发生。有很多非常好心的人会出来告诉你某件事怎么运作、帮你修好。

**ADAM GLICK：如果要总结你运行这次发布的体验，会是什么？**

JORGE ALARCÓN：说实话，超级有趣，也有点压力。做 release lead 绝对是很棒的体验。你有点像是坐在 Kubernetes 的中心。

你不仅看到在做事情的人——看到什么是坏的、看到用户提 issue 说哪里坏了等等。你还有机会和很多做非代码相关工作的人合作。文档是最明显的之一。还有很多工作投入到沟通、贡献者体验、公共关系上。

能和这些人保持联系、几乎隔天就聊一次，真的很有趣。就成为一个更好的社区贡献者而言，这是很好的经历；同时你也能把一些知识带回家，用到别处。如果你是软件工程师、项目经理，随便什么，你能学到的东西多得惊人。

**ADAM GLICK：我知道社区喜欢轮换 release lead。但如果给你机会做未来某个 Kubernetes 版本的 release lead，你还会再做一次吗？**

JORGE ALARCÓN：会，这是个有趣的工作。说实话，它也可能真的很有压力。尤其是像我说的，某个阶段大部分工作就是和人交谈，而交谈有时比坐下来想事情需要更多的思考和精力。其中一些确实很有压力。

但这份工作本身，绝对是有趣的。在将来某个遥远的时间点，如果出于某种原因有可能，我会考虑。但正如你说的，我们努力做的一件事就是轮换，因为我可以从中获得乐趣，这都很好。希望我能帮助另一个发布出门。但给别人学习的机会，我认为比自己做 lead 本身重要得多。

---

*[Jorge Alarcón](https://twitter.com/alejandrox135) 是 Searchable AI 的站点可靠性工程师，曾担任 Kubernetes 1.18 发布团队 lead。*

*你可以在 Twitter 上通过 [@KubernetesPod](https://twitter.com/KubernetesPod) 找到 [Kubernetes Podcast from Google](http://www.kubernetespodcast.com/)，也可以[订阅](https://kubernetespodcast.com/subscribe/)，这样就不会错过任何一期。*

> 💡 **译注**：为什么这篇访谈值得读？它罕见地展示了 Kubernetes 发布流程里「非技术瓶颈」的样子。sidecar containers 从 1.17 一路推迟到 1.19，原因不是设计不出来，而是 KEP 作者与 SIG Node approver 之间缺少协作节奏——KEP 流程要求 approver 用写权限为设计背书，而 approver 的时间是全项目最稀缺的资源。这也解释了为什么 Kubernetes 后来把「mentoring 到 reviewer/approver」当成治理议题：approver 数量决定了整个项目的吞吐上限，release lead 只能协调、不能替代。

## 总结

- **1.18 的时间线**：2020 年 3 月 25 日发布，只因 `kubernetes/utils` 的一个 bug 延后一天；疫情没有造成延期，团队选择「先观察大家的感受」而不是直接推迟。
- **release lead 是一份沟通工作**：大多数日子至少 4 小时，其中绝大部分用于确认增强提案的进度、给卡住的人指路，而不是写代码；这也是为什么给继任者的核心建议是「过度沟通」。
- **50/50 法则**：发布工作的一半是让发布发生，另一半是培养接替你的人。release lead 轮换制的意义正在于此——把学习机会看得比职位本身更重要。
- **sidecar 增强的教训**：连续多个版本推迟暴露的是 KEP 作者与 approver 之间的协作缺口，而非技术障碍；社区的对策是标准化 mentoring，扩大 reviewer/approver 池。
- **从物理到 SRE 的路径**：计算生物学训练给的是「为复杂系统建模」的能力，而 Kubernetes 吸引他的地方是「五分钟就能让别人用上你的东西」——这种开放性是学术界给不了的。
