# 贡献、容器与板球：Kubernetes 1.22 发布访谈

> 原文标题：Contribution, containers and cricket: the Kubernetes 1.22 release interview
> 原文链接：https://kubernetes.io/blog/2021/12/01/contribution-containers-and-cricket-the-kubernetes-1.22-release-interview/
> 发布日期：2021-12-01
> 原文作者：Craig Box（Google）

---

## 核心要点

- 1.22 是当时**规模最大的一次发布**：56 个增强，其中多个特性转 stable、3 个被废弃；它也是发布节奏 KEP 正式获批后的第一个完整 4 个月周期。
- 流程上的关键改进是把「enhancements freeze 到 code freeze」拉长到约 **6 周**，并在每个周五傍晚固定发布 exception request 处理进度，让团队周末真正休息。
- 发布负责人 Savitha Raghunathan 的上游之路始于一次 [kubernetes.io 的 404 修复](https://github.com/kubernetes/website/pull/15588)，此前她"潜水"了 6–8 个月才提第一个 PR。
- 她最看重的 1.22 特性几乎全与安全相关：默认 seccomp、rootless kubelet、PodSecurity admission（PSP 的替代品，支持 warn 模式）；非安全的重点则是节点 swap 支持与 Windows 特权容器。
- 接任者 Rey Lejano（1.23 负责人）收到的交接建议是：先保住团队的心理健康、排期上避免 burnout；成员离世后 Jesse Butler 首次做 shadow 就接管了 comms。
- 发布团队共 **39 人**；她连做 5 个版本的发布团队后选择暂别，理由是疫情与倦怠叠加。

## 导读

这是 Kubernetes Podcast 的一期文字稿，采访对象是 1.22 的发布负责人 Savitha Raghunathan。前半段谈人：从金奈的板球、到 SSN 工学院与亚利桑那州立、再到 MathWorks 的平台工程，以及她如何因为一个 404 链接走进社区、又被 Dims 在 Slack 上一步步教会修 Git 历史。后半段谈发布本身：1.22 的「Reaching New Peaks」主题从何而来、56 个增强与 3 个废弃意味着什么、把周末还给团队的具体做法，以及她对继任者的交接建议。想理解 Kubernetes 发布团队这套「志愿者流程」怎么运转的人，可以把它当作口述史来读。

---

Kubernetes 的发布列车继续向前，下周我们就要迎来 1.23 的发布。按[惯例](https://www.google.com/search?q=%22release+interview%22+site%3Akubernetes.io%2Fblog)，我很高兴带你回顾一下把上一个版本带到我们面前的过程。

1.22 的发布团队由 [Savitha Raghunathan](https://twitter.com/coffeeartgirl) 领导，她当时是 MathWorks 的高级平台工程师。我在 [Kubernetes Podcast from Google](https://kubernetespodcast.com/) 上[与 Savitha 聊了聊](https://kubernetespodcast.com/episode/157-kubernetes-1.22/)——这是一档每周\*播出、覆盖 Kubernetes 与云原生生态的节目。

我们的发布对谈意在把打造每一次 Kubernetes 发布的那支团队照亮。请务必[订阅](https://kubernetespodcast.com/subscribe/)（在你收听播客的任何地方），这样才不会错过 1.23 的故事。

另外，如果你好奇这档节目过去几周为什么停更，下一期会揭晓一切！

*本文字稿经过轻度编辑与压缩，以保证清晰。*

---

**CRAIG BOX：欢迎来到节目，Savitha。**

SAVITHA RAGHUNATHAN：嘿，Craig。谢谢你请我来。你今天过得怎么样？

**CRAIG BOX：我很好，谢谢。我在节目里采访过很多人，你其实是第一个反过来问我这句话的人。**

SAVITHA RAGHUNATHAN：我很高兴。这是我总会做的事。我只是想确认对方状态好、心情好。

**CRAIG BOX：你太客气了，谢谢你用这么美好的方式开场。首先我想问——你在金奈长大。我对金奈的联想是[超级国王队（Chennai Super Kings）板球队](https://en.wikipedia.org/wiki/Chennai_Super_Kings)。板球是你成长的一部分吗？**

SAVITHA RAGHUNATHAN：是的，实际上占比很大。我妈妈特别爱看板球。我有个弟弟，我们小时候常在露台上打板球。我身边所有人，我最好的朋友——甚至现在我的伴侣——也都爱看板球。板球是我生活的一部分。

我前一阵子不看球了，但我依然享受一场精彩的比赛。

**CRAIG BOX：在美国可能有点难，时区全不一样。我发现，如果我支持的球队在世界另一边，那么他们在我附近比赛时反而轻松得多；而想跟上他们在凌晨三点比赛时的表现就难了。**

SAVITHA RAGHUNATHAN：这其实就是让我和板球失去联系的原因之一。我要告诉你一件有意思的事：我从来都不支持 Chennai Super Kings，我一直支持[班加罗尔皇家挑战者队（Royal Challengers Bangalore）](https://en.wikipedia.org/wiki/Royal_Challengers_Bangalore)。

有一次我去球场，是 Chennai Super Kings 和 RCB 的比赛。每次 RCB 打出六分、或者得分时，我是唯一一个在欢呼的人。我感受到成千上万人的目光盯着我。我心里想：「你们在看什么？」我朋友说：「你要把我们害死了！别喊了！」

**CRAIG BOX：我懂。作为一个在英国的新西兰人，我去过很多国际板球比赛，是少数穿着全套米色队服的人之一。但我得问，为什么会归属另一支球队？**

SAVITHA RAGHUNATHAN：我也不确定。IPL 刚出来的时候，我特别喜欢 Virat Kohli。他那时在 RCB 打球，大概就是这样。

**CRAIG BOX：据我所知，Chennai Super Kings 的教练是新西兰最优秀的击球手、也曾是[空调销售员](https://www.youtube.com/watch?v=vSZAaUCAclw)的 [Stephen Fleming](https://en.wikipedia.org/wiki/Stephen_Fleming)。**

SAVITHA RAGHUNATHAN：哦，真的吗？

**CRAIG BOX：是啊，他和当年演[黄衣 Wiggles](https://s1.reutersmedia.net/resources/r/?m=02&d=20061130&t=2&i=153531&w=&fh=545px&fw=&ll=&pl=&sq=&r=153531) 的那位长得一模一样。**

SAVITHA RAGHUNATHAN：哦，有意思。我记得这个名字，但没法把脸和名字对上。我搬到美国之后就不看板球了。那时我的注意力全在学业和课外活动上。我一直是个内向的人。校园对我来说是全新的事物，那里有国际文化节。

每周他们都会搞些新花样，所以我会去看看。我不参与，但我会出去看看。那对我来说在当时是件大事，因为很多人——甚至现在也是——会让我有点害怕。我不知道怎么和每个人开启对话。

我就走过去说：「嗨，你好吗？好，我很好，我继续往前走了。」然后就去找下一个人。两个小时后，我就离开那个地方了。

**CRAIG BOX：这或许是过去 12 个月一个令人愉快的副作用——人群聚集少了很多。**

SAVITHA RAGHUNATHAN：也许吧。但我对 KubeCon 特别兴奋。可当我一想到「哦天哪，会有好多人。我要怎么办？我要在那儿见所有的朋友」，有时候我就会社交焦虑，会想会发生什么？

**CRAIG BOX：会发生的是：你一开始问他们过得怎么样，他们立刻就放松下来了。**

SAVITHA RAGHUNATHAN：*笑*希望如此。

**CRAIG BOX：那我们聊聊你从印度到美国的转变。你的计算机科学本科是在 SSN 工学院读的。你后来怎么去了亚利桑那州立？**

SAVITHA RAGHUNATHAN：我在印度时一直想继续深造，但当时没有立刻的机会。我从学校毕业后，先去工作了几年。我的目标一直是从那里出来、到这里读研究生。

最终我还想读博士。我对自己想做什么有想法。我一直想一直学下去。如果有那么一个选项，让我可以只是继续学习、不做工作之类的，我一定会选那个——我就一直学下去。

可惜，在这个世界上生存需要钱和其他东西。所以我想，好吧，先暂停学业，去工作一段时间。

**CRAIG BOX：通向成功的路上堆满了读博的梦想。我有很多朋友以为那就是他们要走的道路，他们后来有了很棒的职业，大概也不会回去读书了。你在求学期间用过 [Matlab](https://en.wikipedia.org/wiki/MATLAB) 软件吗？**

SAVITHA RAGHUNATHAN：没有，很遗憾。这是每个人都会问的问题。我没用过 Matlab，到现在也没用过。我工作里也不用。我的学业也没有这个必要。我和 Matlab 没有任何交集。我从没用 Matlab 做过分析或数据处理之类的。所以很遗憾，没有。

大家都问我：你在 [MathWorks](https://en.wikipedia.org/wiki/MathWorks) 工作，你用过 Matlab 吗？我说，没有。

**CRAIG BOX：可以理解，我也没用过。但它从 1970 年代末就存在了，我想很多人总会在某个时刻遇上它。你周围有很多一直在做这个产品的人吗？**

SAVITHA RAGHUNATHAN：算是吧。不是一直，但我能遇到一些做这个产品本身的人。我大部分的互动是和 MathWorks 的基础设施团队、平台工程团队。还有一件有意思的事：我入职时发现 MathWorks 有一套很完整的内部课程体系用于培训和学习，我很喜欢。他们有一门「Intro to Matlab」的课，就在我的待办清单上。

那大概是 500 年前的事了。我把它加进去了，但一直没去做。我想，好吧，也许至少今年我要去把它学掉，学点新东西。我的伴侣大量使用 Matlab。他现在在雇主那里很怀念它。他说：「你有全套许可证！你能访问整套工具，你居然没用过？」我说：「没有！」

**CRAIG BOX：那我要对你读博的想法说个坏消息了，抱歉。**

SAVITHA RAGHUNATHAN：还有一件事：我家人都不了解 MathWorks 和 Matlab 这家公司。唯一知道的是我弟弟。他特别自豪，他说：「哦天哪。」

他 12 岁开始接触机器人这些东西，就是这样认识 Matlab 的。他对周边礼品（swag）简直疯狂。所以所有 T 恤、所有连帽衫——我从 MathWorks 拿到的任何周边，不用说，全归他。

这五六年里我拿到的东西——只有一件卫衣我留给了自己。其他全给他了。他很珍惜。他是我家里唯一知道 Matlab 和 MathWorks 的人。

现在所有人都知道了，因为我在那儿工作。他们最初会说：我连这家公司的名字都没听过，它像 Amazon 吗？我说，不，我们做的软件能把人送上月球，也做能做精妙机器人手术、甚至让汽车自动驾驶的软件。这是我非常自豪的事。

我知道我不直接做产品，但我在为创造产品的人提供支持。我对此真的非常自豪。

**CRAIG BOX：我觉得 Jeff Bezos 至少在你提到的这三件事里做了两件，所以它确实有点像 Amazon。我一直觉得 Matlab 有意思的一点是：因为它叫 Matlab，它顺便解决了[美国人说 math、世界其他地方说 maths](https://www.grammar.com/math_vs._maths) 这个麻烦。为什么美国人认为只有一个 math？**

SAVITHA RAGHUNATHAN：确实。我在印度长大，学的始终是英式英语，搬到这里后遇到了很多麻烦。太多东西都变了。

其中一个是 maths。我一直习惯写 maths、physics 这些。

**CRAIG BOX：美国人不把 physics 叫「physic」吧？**

SAVITHA RAGHUNATHAN：不，不，他们不这么叫。幸好如此，它还是 physics。但 math——我确实有麻烦。应该是 maths。就算你写全称 mathematics，你还是叫它 math，我就，嗯。

**CRAIG BOX：他们可以学计算机科学那套缩写，叫它 math-7-S 或者不管几个字母。**

SAVITHA RAGHUNATHAN：就像 Kubernetes 叫 K-8-s 一样。

**CRAIG BOX：你走向 Kubernetes 的路径是通过 MathWorks。这家公司起家时做的是物理分发的软件——如果你愿意这么说，是盒装拷贝。我了解到现在有云版本。我可以假设这就是两个世界交汇的地方吗？**

SAVITHA RAGHUNATHAN：算是吧。我和在云上支持 Matlab 的团队有互动，但不是每天一起工作。他们用 Docker 容器，也在用 Kubernetes 构建平台。所以，有一点关系。

**CRAIG BOX：那你每天在工程的平台到底是什么？**

SAVITHA RAGHUNATHAN：当然是提供 Kubernetes 作为平台——这不用说——给一些内部开发团队。未来我们可能会扩展到公司里更多团队。这是当前的关注点，所以我们就在做这个。在这个过程中，我们甚至可能和在云上部署 Matlab 的人合作，这很令人兴奋。

**CRAIG BOX：你之前说过，你为 Kubernetes 做贡献的路径是通过[修复 kubernetes.io 网站上的一个 404 错误](https://github.com/kubernetes/website/pull/15588)。你记得那是哪个页面吗？**

SAVITHA RAGHUNATHAN：我记得。我当时在为公司的事查资料，遇到了一个 changelog。Kubernetes 里有个很好的页面——你进入 release 页面后，会看到一长串 changelog。

我修的一件事是：做过那个特性的人的 GitHub handle 改了，但这个页面上没有反映。那是我的第一次贡献。我很好奇，点了那些链接。其中一个链接就是这个 handle，点进去是 404。我就想：「好，我来修掉它。他们做了所有辛苦的工作，应该拿到应得的认可。」

那很简单。对我来说，把它当成第一个 issue 并不算难以承受。在那之前，我在 Kubernetes 上潜水了大概六到八个月，什么也没做，因为信息量太大了。

**CRAIG BOX：你提到初次贡献的另一件事是你得学会用 Git。作为一个非常强大的工具，我觉得 Git 对哪怕是贡献代码的入门门槛都很高。当你要贡献一篇博客、文档，或者像你之前那样修一个链接，我几乎无法想象一个新用户会怎么下手。你的过程是怎样的？你觉得我们能做些什么来降低新贡献者的门槛？**

SAVITHA RAGHUNATHAN：当然。现在有越来越多的教程。有一个新贡献者工作坊，他们实际上有一个 [GitHub 工作流章节](https://www.kubernetes.dev/docs/guide/github-workflow/)、[如何提交 pull request](https://www.kubernetes.dev/docs/guide/pull-requests/) 等等。我知道 SIG Docs 的几位朋友正在研究你需要哪些 Git 命令，或者如何写点小东西并提交。但更多教程、更多 Git 入门链接肯定会有帮助。

另外，像文档作者这样的人，其实并不想知道 Git 的全部。老实说，它是一片汪洋。我也不知道怎么全都搞懂。大多数时候，即使我每天都用 Git，我还是会求助。社区里已经有很多文章和大量帮助。也许我们可以在 [kubernetes.dev](https://kubernetes.dev/) 上再加几条。对想写代码、想写文档的新老贡献者来说，那是个很棒的站点。

我们可以在那儿加一个教程，比如「嘿，不懂 Git？刚接触 Git？你只需要知道这几个主要的东西」。

**CRAIG BOX：说实话，我觉得让人非得用 Git 来做这件事有点可惜。相比之下，Wikipedia 就不一样：你过来，即使它是用 Markdown 或类似格式写的，门槛看起来也低得多。和你类似，凡是超出我日常用的那五六条 Git 命令的东西，我总得去查。哪怕做很简单的事，我基本上就是照着网上找来的配方一步步做。**

SAVITHA RAGHUNATHAN：这就是我认识 Kubernetes 里一位了不起的导师的经过。大家都用他的 handle 称呼他：Dims。那是我给 Kubernetes 网站提的第二个 PR，我犯了个错。我把 Git 历史搞坏了。我没法推送我的评审意见和评论——我处理完了，却推不上去。

我第一个念头是删掉它、重新建一个、再提一个 pull request。但接着我想：「那已经花力气评审的人怎么办？」我求助了，Dims 就在那儿。

我得说我只是运气好，他正好在。他说：「好，我带你走一遍。」我们通过 Slack 消息做排查。我把所有报错复制粘贴过去。他说的每一条命令，我都复制粘贴执行。然后他说：「好，跑这个。试试这个。再做这个。」

最后我把它修好了。你知道我做了什么吗？我把命令历史存到了本地某个地方，下次遇到同样问题好用。幸运的是，我还没再遇到。但我发现贡献者们太乐于助人了。他们很忙，有很多事要做，但他们愿意停下来几分钟，去帮一个新人。

这也是我留下来的另一个原因——我想贡献更多。主要就是这个社区，Kubernetes 社区。我知道你问的是 Git，我却把话题带到了 Kubernetes 社区。我的大脑就是这么运作的。

**CRAIG BOX：社区里很多人都这样，而且显然觉得这很棒，像 Dims 这样的人就一直在 Slack 上飘着，似乎有无限的时间。我不知道他们是怎么做到的。**

SAVITHA RAGHUNATHAN：我真的很想知道无限时间的秘密。如果我一天有 48 小时，我会睡 16 小时，剩下的时间用来做我想做的事。

**CRAIG BOX：如果我一天能睡满 48 小时，我想那会远超 16 小时。**

**现在，你在 Kubernetes 里贡献的领域之一是发布团队。在 1.18，你是 docs 角色的 shadow；在 1.19，你领导了这个角色。然后在 1.20 和 1.21 你是 release lead shadow，最后领导了这次发布 1.22，我们很快就会聊到。**

> 💡 **译注**：这里的 shadow（影子）是 Kubernetes 发布团队的核心机制，不是「助理」的意思。每个角色都配一名 shadow，跟着现任角色跑完整个周期：看排期怎么排、异常请求怎么裁决、跨时区怎么同步。一个版本结束后，shadow 通常就是下一个版本该角色的正选——所以它同时解决了三件事：知识交接不靠文档、角色永远有备份、新人不至于一上手就独自承担整版发布。Savitha 从 docs shadow 到 docs lead 再到 release lead shadow 的路径，正是这套机制的标准轨迹。

**你是怎么参与进来的？在这个过程里，你又是怎么决定承担哪些角色的？**

SAVITHA RAGHUNATHAN：这是我特别喜欢聊的话题。这在我开始学习 Kubernetes、在工作里使用 Kubernetes 时还是很新鲜的经历。我从社区得到了太多帮助，于是对回馈产生了兴趣。

2018 年我在西雅图参加第一次 KubeCon，他们有一个 speed mentoring 环节，现在叫「pod mentoring」。我去了那个环节，说：「嘿，我想贡献，但我不知道从哪儿开始。」我得到了很多关于如何起步的信息。

其中一个去处就是 SIG Release 和发布团队。我回来之后，老老实实参加了四到六个月的所有 SIG Release 会议。其间我申请了 Kubernetes 发布团队——1.14 和 1.15，都没通过。所以我休息了一阵，专注于做一些文档工作。然后我申请了 1.18。

因为我已经在做一些——不算完整意义上的「文档」——我到现在也还在写。我最终想写出像其他厉害的人那样真正漂亮、完整的文档。

**CRAIG BOX：那你一天得有远超 48 小时才行。**

SAVITHA RAGHUNATHAN：*笑*我就是这样申请 docs 角色的，因为我对网站了解一点。我提过几个 pull request 和 commit。就这样开始了。我申请了那一个角色，被选进了 1.18 团队。我的旅程就这样起飞了。

下一个版本，我在领导文档团队。众所周知，疫情来了。那是最长的发布之一。我可以依靠社区。我就等着发布团队的会议。

那是我对抗疫情的方式。它让我分心。它其实不只是一个发布团队，他们首先是人。我们互相照顾。所以感觉很好。

然后我成了 1.20 和 1.21 的 release lead shadow，因为我想知道更多，想学更多。我当时没准备好。我现在也不觉得自己准备好了，但我已经领导了 1.22。所以如果我能做到，任何人都能做到。

**CRAIG BOX：这些工作有多少是占用本职时间的？**

SAVITHA RAGHUNATHAN：我很幸运，有一个很棒的团队。我大部分工作是在下班后做的，但有时候我必须在工作时间开会、处理紧急事务。在 exception request 之类的时期，我会从工作里抽一点时间。

我的团队一直很好：他们尽一切可能支持我，管理层也是。除了开会，我在本职时间里不做太多这类工作。它会占用我太多注意力和精力，最终我得在电脑前坐很久，而我不喜欢那样。

疫情之前我的工作生活平衡很好。我 7 点、7 点半去上班，4 点就回来了。之后再也没碰过笔记本电脑。回家就把工作全抛在身后。所以现在，我还在学着怎么熬过去。

我尽量限制在工作时间做开源工作的量。release lead shadow 和 release lead 这份工作——需要大量时间和精力。所以平均下来，我会在下班后花两三个小时在发布相关活动上。

**CRAIG BOX：疫情之前，大家都担心如果让人在家工作，他们会干得不够。我觉得实际发生的恰恰相反：现在我们担心如果让人在家工作，他们早上就会打开电脑，到午夜你得把电脑从他们手里撬出来。**

SAVITHA RAGHUNATHAN：是啊，我觉得一旦开始在家工作，每个人的生产率至少翻了一倍。

**CRAIG BOX：但代价是工作与生活的平衡。因为就像你说的，当你坐在同一把椅子上、对着可能是同一台电脑，先做 MathWorks 的工作，再做开源工作，它们可能会混成一体？**

SAVITHA RAGHUNATHAN：那是个挑战。我每天都面对它。但很多其他人也在面对。我实施了一些小技巧来帮自己。以前从公司回家，我做的第一件事就是摘下手表。那是一个信号：好，我今天结束了。

这件事我到现在还做。我就是摘下手表，放在工作台所在的地方。然后把门关上，这样我就不会回头看。即使经过那个房间，我也不会瞥见我的工作办公室。我开始用这种细小的做法来避免倦怠。

我觉得我还在经历一点倦怠。我不知道自己是否完全恢复了。我总觉得自己需要休假。如果能休一两个月就好了。如果可能，我就这么干。

**CRAIG BOX：我真希望旅行对所有人都重新开放，因为我知道对很多人来说，他们不只是在家工作，而是住在工作里。而在封锁状态下，「休假」实际意味着你被困在同一个地方，很难说得过去。等世界各地情况好转，我们能更关注心理健康、也许能离开那个我有时称为「万能房间」的地方，那会是件好事。**

SAVITHA RAGHUNATHAN：我完全期待那一天的到来。我希望旅行开放，我能回家见到兄弟姐妹、姑姑和父母。

**CRAIG BOX：再去看场板球？**

SAVITHA RAGHUNATHAN：是啊，大概会。如果有人陪，而且那时候正好有有意思的比赛。我不介意回 Chepauk 球场看一两场。

**CRAIG BOX：那我们现在聊聊刚发布的 [Kubernetes 1.22](https://kubernetes.io/blog/2021/08/04/kubernetes-1-22-release-announcement/)。恭喜发布。**

SAVITHA RAGHUNATHAN：谢谢。

**CRAIG BOX：每次发布都会有一个主题，以及一个吉祥物或 logo。这次发布的主题是什么？**

SAVITHA RAGHUNATHAN：这次发布的主题是「reaching new peaks」（攀上新高）。我对太空旅行、追逐星辰、银河这类事情很着迷。做这件事最好的地方就是山顶之上。所以发布 logo 基本就是这个：一座山——Mount Rainier（雷尼尔山）。山顶上有一面 Kubernetes 旗帜，俯瞰着银河。

它也有象征意义：每一次发布，我们都在达成新的、更大的、更好的东西，我们在让发布变得精彩。所以我想把这一点带进团队，说我们每一次发布都在达成新事物。这就是「reaching new peaks」主题。

**CRAIG BOX：最近几次发布的规模都在递增——这也许是因为现在一年只有三次发布而不是四次。流程也有变化：工作更多由各 SIG 主导，而不再是发布团队去问各 SIG 在做什么。关于 1.22 的规模与范围，你能说些什么？**

SAVITHA RAGHUNATHAN：1.22 是迄今为止规模最大的一次发布。如果我没记错，我们有 56 个增强，还有相当多的特性转成了 stable。你现在可以说 Kubernetes 作为一个项目更成熟了，因为你能看到新特性进来，同时也能看到没被使用的特性被废弃——这次发布里我们大概有 3 个废弃项。

除此之外，我们还有一支庞大的团队在支撑这个最长的发布之一。这是 cadence KEP 获批后的第一个正式发布周期。官方说法是四个月，尽管 1.19 是六个月、1.21 大概是三个半月，我想这是官方 KEP 批准后的第一次。

**CRAIG BOX：知道多了一个月，你对流程做了哪些改动？**

SAVITHA RAGHUNATHAN：社区提出的要求之一是给开发更多时间。我们试着把它纳入发布排期。我们在 enhancements freeze 与 code freeze 之间留了大约六周。这是其一。

这一点可能不是所有人都能看到，但我想确保的一件事是团队的健康——因为这是一个很长很长的发布，我们有时间做规划，不让大家在周末、晚上或休假时间工作。这实际上帮所有人保持了清醒，也帮助我们在发布末期取得良好进展、交付好结果。这是我要点出的流程改进之一。

我们还在 exception request 流程中通过发帖做得更好。大家在世界各地工作。英国的人比美国东海岸的人开始得早一点。西海岸比东海岸晚三个小时。我们过去每个周五傍晚都会发一条消息，说「嘿，我们这周收到了这么多请求，已经处理了这些，还有几个在等。所有发布团队成员今天都收工了。周一见。周末愉快。」大概是这样。

我们也对社区设定了预期。我们理解事情很重要、很紧急，但我们今天结束了。这让每个人都拿回了自己的时间。他们不必在周末担心：嘿，发生什么了？发布里在发生什么？他们可以陪家人，或者做自己想做的任何事，比如去徒步，或者干脆坐着看电视。

有些周末我就这么过。我就追一部剧。我就是这么做的。

**CRAIG BOX：有什么推荐吗？**

SAVITHA RAGHUNATHAN：我是漫威的大粉丝，所以我看了新的 [Loki](https://en.wikipedia.org/wiki/Loki_(TV_series))，我很喜欢。Loki 是我在漫威最喜欢的角色之一。我也喜欢 [WandaVision](https://en.wikipedia.org/wiki/WandaVision)，那也很好。

**CRAIG BOX：我还没看 Loki，但我听人形容它是近几年最好的一部《神秘博士》。**

SAVITHA RAGHUNATHAN：真的吗？

**CRAIG BOX：如果大家这么形容，那里面肯定有时间旅行的元素。**

SAVITHA RAGHUNATHAN：你真该有空去看看。真的很棒。我可能会再看一遍，因为我可能漏掉了一些细节。漫威电影和剧集总是这样，你需要看几遍才能抓住「哦，原来是这样联系起来的」。

**CRAIG BOX：是的，好作品的标志就是你看完想立刻回看一遍。**

**那我们现在看看 Kubernetes 1.22 的一些新特性。有几项转成了 GA——server-side apply、外部凭据提供者，还有几个新的安全特性——Pod Security Policy 的替代方案已经宣布，seccomp 现在默认可用。**

**在 1.22 里你有什么特别喜欢、想聊的特性吗？**

SAVITHA RAGHUNATHAN：我有很多。我最喜欢的特性全都和安全有关。好吧，其中一个不是安全，但我最喜欢的 KEP 里有一个主要主题是安全。我先从[默认 seccomp](https://github.com/kubernetes/enhancements/issues/2413) 说起。我认为它有助于让集群默认就是安全的，也可能帮助预防更多漏洞，这意味着集群管理员少掉些头发。

这个特性对我有特别的意义，因为 MathWorks 平台的基础就是供给 Kubernetes 集群。知道它们默认安全，肯定能让我睡得更好。而且我大多数时候对安全很偏执。我特别有兴趣让一切变安全，尽管这可能会惹恼平台用户，因为那样它就不好用了。

我的下一个是 [rootless kubelet](https://github.com/kubernetes/enhancements/issues/2033)。这个特性让集群管理员、平台开发者可以把 Kubernetes 组件部署到用户命名空间里运行。我觉得这也是个很棒的补充。

就像你提到的，最受期待的 PSP 替代品来了，就是 [pod admission control](https://github.com/kubernetes/enhancements/issues/2579)。它让集群管理员可以应用 Pod 安全标准（Pod Security Standards）。我觉得它不只和集群管理员有关，我可能得回去再确认一下。大概任何人都能用——开发者和管理员都一样。

它还支持多种模式，这非常受欢迎。有时候你不想直接把用户砍掉，因为他们只是想做某件在安全上不完全正确的事。你只想警告他们：嘿，你在做这个，这以后可能导致安全问题，你可能想改一下。但你并不想直接把他们从平台上切断，或者阻止他们尝试部署工作负载、完成日常工作。我特别喜欢它支持一种警告机制这一点。

另一个不涉及安全的是[节点 swap 支持](https://github.com/kubernetes/enhancements/issues/2400)。Kubernetes 之前不支持 swap，但现在把它纳入了考虑。这是一个 alpha 特性。有了它，你可以利用 Linux 虚拟机上配置的 swap。

有些工作负载在部署时启动阶段可能需要大量 swap——例如 Node 和 Java 应用，这两个例子我是直接从它们的 KEP 用户故事里拿出来的。如果有人感兴趣，可以去 KEP 里看。那很有用。它还提升了节点稳定性之类的。所以我认为对很多人来说都会有益。

我们都知道 Java 和容器是怎么共处的。我觉得情况变好了，但五年前，要让一个 Java 应用塞进小容器里非常难。它启动和运行总需要大量内存、swap 等等。我认为这会帮助用户、帮助管理员，并让成本保持低位，还会和很多其他事情联动。我对这个特性很兴奋。

另一个我想点出的特性——我不太用 Windows，但我就是想向那些把 Kubernetes 特性也带到 Windows 上、提供无缝体验的人致敬。

其中之一是 [Windows 特权容器](https://github.com/kubernetes/enhancements/issues/1981)。我想它在这个版本进入了 alpha。如果你问我，这是个很棒的补充。它可以利用 Linux 侧正在发生的一切，他们也能把它移植过来，看看「好，我现在可以用特权模式运行 Windows 容器了」。

所以无论他们想达成什么，都能做到。这是值得一提的。我也要向在 Windows 生态里工作、把事情做成的人致敬。

**CRAIG BOX：发布流程很棒的一点是各组、各团队之间的连续性。总会有一位 emeritus advisor，是上一个版本的负责人。我做这些访谈时总会问的一个问题是：你给下一位的建议是什么？[我们采访 1.21 的 Nabarun 时](https://kubernetespodcast.com/episode/146-kubernetes-1.21/)，他说他给你的建议是「do, delegate, and defer」——弄清楚你能做什么、能请别人做什么、以及什么不需要做。你采纳了这条建议吗？**

SAVITHA RAGHUNATHAN：是的，你不会相信的。[它就贴在我的显示器上。](https://twitter.com/KubernetesPod/status/1423188323347177474/photo/3)

**CRAIG BOX：就在你的 Git 小抄旁边？**

SAVITHA RAGHUNATHAN：*笑*完全正确。我就把它贴在那儿。我刚才还看了一眼。

**CRAIG BOX：有一个人你能够委派和推迟，就是来自 Rancher Labs 与 SUSE 的 Rey Lejano，他将成为 1.23 的发布负责人。**

SAVITHA RAGHUNATHAN：我想告诉 Rey，要留意团队的心理健康。排期时要避免倦怠。定期关心，确保每个人都好。如果他们需要某种帮助，创造一个安全的空间，让他们真的能开口求助、能退后一步、能请人代班。

我认为这是最重要的。发布之所以成功，靠的是成千上万的贡献者。但就发布团队而言，你需要一支健康的团队——人们觉得自己处在好的状态，只想做出好的贡献，这意味着他们想被听见。这是我想告诉 Rey 的一件事。

另外就是协作和互相学习。我一直在学。团队加上我有 39 个人。每天我都能学到点什么，甚至从如何互动开始。

有时候我从我的 release lead shadow 身上学到更多领导技巧。他们很棒、很成熟。我不断向他们学习，也非常钦佩他们。

团队里有优秀、坚强的个人能在需要时站出来帮忙也很重要。例如，不幸的是，在发布周期开始后我们失去了一位队友。那很悲惨。他叫 [Peeyush Gupta](https://github.com/cncf/memorials/blob/main/peeyush-gupta.md)。他是个了不起、美好的人——非常温暖。

我没能有更多机会和他互动。我们交换过几条 Slack 消息，但我感受到了他温暖的个性。我想花几秒钟纪念他。他很了不起。

我们失去他之后，团队里有一位坚强的人站出来领导沟通工作，而他之前完全没参与过发布团队。那是他第一次做 shadow。他叫 Jesse Butler。他站了出来，把这件事接了过去。他主持了 1.22 的沟通工作。

这就是社区的意义。你照顾团队成员，团队也会照顾你。这是另一件我想让 Rey 知道的事，也许对任何人都适用——我认为它是普遍适用的。

**CRAIG BOX：节目笔记里有一个[为 Peeyush Gupta 家人设立的教育基金](https://milaap.org/fundraisers/support-peeyush-gupta-family-education)的链接。**

**你已经连续五个版本是发布团队成员了。1.23 你会歇一歇吗？**

SAVITHA RAGHUNATHAN：我要休息一段时间。未来我想继续贡献，即使不在发布团队，也会在 SIG Release 和发布管理的工作上。但现在，我已经连做了五个版本。我觉得，好吧，我需要一点新鲜空气。

而且疫情和倦怠也追上来了，所以我会从某些贡献里退出。未来你会看到我。我会在，但可能不会积极参与发布团队的活动。我会在社区里。任何人都可以联系我。大家都知道我的 Slack，可以通过 Slack 或 Twitter 找到我。

**CRAIG BOX：是的，你的 Twitter handle 是 CoffeeArtGirl。这是否意味着你会花些时间做拿铁拉花？**

SAVITHA RAGHUNATHAN：我做拿铁特别差。咖啡艺术指的是我以前[用咖啡作画](https://twitter.com/KubernetesPod/status/1423188323347177474/photo/1)。你拿速溶咖啡粉，加水调开，就得到颜色，非常漂亮的棕色。我以前用它作画。

而且我爱咖啡。所以我就把这些词组合在一起。当时我只有大约一小时来想这个名字，因为我要参加一个「meet our contributors」的座谈。Paris 问我：「你有 Twitter handle 吗？」我本来计划创建一个，但没时间。

我想，好吧，让我快速想一个。于是我就想出了这个。这就是我 Twitter handle 背后的故事。大家都对它感兴趣。你不是第一个问我或提到它的人。很多人问，为什么是咖啡艺术？

**CRAIG BOX：你也会用其他材料做艺术？**

SAVITHA RAGHUNATHAN：是的。我的兴趣一直在变。我以前做鹅卵石艺术，就是走到哪儿捡石子，然后在上面画画。我用过水彩，但我想有一天回到水彩。

我最近的兴趣是彩色铅笔，它回来了。我很小的时候画过很多彩铅，后来转向水彩和油画。所以我就这样绕圈。

疫情期间我培养的爱好之一是钩针编织。母亲节我给妈妈织了一条围巾。去年我爸妈在这儿。他们因为疫情被困住，回不了家，所以和我一起住了 10 个月。这是我中了头奖——搬到美国之后还能和父母待这么久。

**CRAIG BOX：而他们得到的回报是一条围巾。**

SAVITHA RAGHUNATHAN：是的。

**CRAIG BOX：一条两人共用。**

SAVITHA RAGHUNATHAN：我开始给我爸织一条毯子。它变得太重了，我可能得换细一点的线。我还分不清不同种类毛线的区别，但我在进步。

我起头是因为想做小玩偶。在钩针圈子里它们叫 [amigurumi](https://en.wikipedia.org/wiki/Amigurumi)。我想做那些，所以才开始。我在尝试。我做了[一只小猫](https://twitter.com/KubernetesPod/status/1423188323347177474/photo/2)，看着不像猫，但它就是猫。我得告诉所有人它是猫，免得他们后来嘲笑我。

**CRAIG BOX：那是对猫的艺术化诠释。**

SAVITHA RAGHUNATHAN：绝对是！

---

*[Savitha Raghunathan](https://twitter.com/coffeeartgirl) 现在是 Red Hat 的高级软件工程师，曾担任 Kubernetes 1.22 发布团队负责人。*

*你可以在 Twitter 上以 [@KubernetesPod](https://twitter.com/KubernetesPod) 找到 [Kubernetes Podcast from Google](http://www.kubernetespodcast.com/)，也可以[订阅](https://kubernetespodcast.com/subscribe/)，这样就不会错过任何一期。*

---

## 总结

- **发布规模的瓶颈是流程，不是人数**：1.22 拿到 56 个增强，靠的是把 enhancements freeze 到 code freeze 拉长到约六周、让 SIG 主导内容，再由发布团队只做协调与把关。
- **「把周末还给人」是可复用的管理手法**：周五傍晚固定播报 exception request 的处理进度并明确宣布「今天到此为止」，同时管理社区的预期——这比任何鼓励都更能防倦怠。
- **新贡献者的门槛主要在 Git，不在领域知识**：作者的经历（改一个 404 却卡在 Git 历史）说明，一篇「你只需要知道这几条命令」的教程对文档类贡献者的价值远高于完整 Git 手册。
- **安全是 1.22 的暗线**：默认 seccomp、rootless kubelet、PodSecurity admission 三项都在收紧默认值；其中 PodSecurity 的 warn 模式是关键设计——不砍用户，先提示，给他们改正的余地。
- **非安全侧的长期痛点是启动内存**：节点 swap 支持（alpha）直指 Java、Node 这类启动期吃内存的应用，把「必须禁用 swap」这条老规矩变成了可选项。
- **交接的核心是人和可持续性**：从 Do/Delegate/Defer 到「先保住团队心理健康」，这套经验对任何带志愿者的开源项目都成立；39 人团队里首次做 shadow 的成员能顶上来，正是这种文化的结果。
