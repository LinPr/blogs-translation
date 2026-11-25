# Roorkee 的机器人、发布与赛车：Kubernetes 1.21 发布负责人访谈

> 原文标题：Roorkee robots, releases and racing: the Kubernetes 1.21 release interview
> 原文链接：https://kubernetes.io/blog/2021/07/29/roorkee-robots-releases-and-racing-the-kubernetes-1.21-release-interview/
> 发布日期：2021-07-29
> 原文作者：Craig Box（Google）

---

## 核心要点

- Kubernetes 1.21 是当时**史上最大**的一次发布：51 个增强，其中 13 个转 stable、16 个进 beta、20 个以 alpha 进入、2 个被废弃。
- 最大的流程改动是不再由发布团队逐个去问增强提案作者，而是让各 SIG 主动提交本周期路线图，汇总到一张 Google 表格，把决定权交回社区。
- 1.21 的发布负责人 Nabarun Pal 是**第一位来自亚太地区**（美国与欧洲之外）的负责人；该周期发布团队成员分布在 UTC+8 到 UTC-8 共 **16 个小时**的跨度内。
- CronJob 借转正之机换掉了控制器：从轮询式改为队列架构（CronJob v2），复杂度从 O(N) 降到常数时间。
- PodSecurityPolicy 在 1.21 被废弃——它从未走出 beta，因此允许直接删除；替代方案 PodSecurity admission 随后在 1.22 以 alpha 出现。
- 交接给下一任负责人的建议是三个词：**Do、Delegate、Defer**，再加一条「过度沟通」。

## 导读

这是一篇播客文字稿，采访对象是 VMware 的 Nabarun Pal——Kubernetes 1.21 的发布负责人。访谈的前半段谈人：从材料工程专业、大学机器人队、PyCon 演讲，一路走到上游贡献与发布团队；后半段谈发布本身：1.21 为什么能成为史上最大的一次发布、增强提案流程改了什么、CronJob 与 PodSecurityPolicy 这两个老特性的不同结局。最后是跨时区协作的具体做法，以及他给继任者的交接建议。想理解 Kubernetes 发布流程这几年怎么演进的读者，可以把它当成一份口述史来读。

---

Kubernetes 1.22 下周就要发布，现在正是回顾 1.21 的好时机。该版本的发布团队由来自 VMware 的 [Nabarun Pal](https://twitter.com/theonlynabarun) 领导。

今年 4 月，我在每周播出的 [Kubernetes Podcast from Google](https://kubernetespodcast.com/) 上[采访了 Nabarun](https://kubernetespodcast.com/episode/146-kubernetes-1.21/)。这是「发布负责人对话」系列中的最新一期，该系列从 1.11 就开始，那时节目才开播不久（2018 年）。

在这些访谈里，我们既了解发布本身，也了解它背后的流程，以及被选中领导它的人的故事。认识一位社区成员是我每周节目里最喜欢的部分，所以我也鼓励你[在任何收听播客的地方订阅](https://kubernetespodcast.com/subscribe/)。下周就有新版本发布，你大概能猜到下一期的话题。

*本文字稿经过编辑与压缩，以保证清晰。*

---

**CRAIG BOX：你有一个冶金与材料工程的技术学士学位。我们在把铅变成金子这件事上进展如何？**

NABARUN PAL：呃，我上次查的时候，我们还没找到贤者之石！

**CRAIG BOX：这是流程里比较重要的部分之一吗？**

NABARUN PAL：在培养炼金术士这件事上我们做得不太好。核技术有些进展，可以把铅变成金，但我猜直接买金子效率高得多。

**CRAIG BOX：或者买比特币？取决于你想拿金子做什么。**

NABARUN PAL：是啊，看着比特币一路涨，你大概更愿意押它。不过别把这当建议。我不是注册投资顾问，我也不提供投资建议！

**CRAIG BOX：但你确实是一位受过训练的材料工程师。你是怎么走进这条教育路线的？**

NABARUN PAL：我们那套考试结构叫 graded and equated，你考一次，然后根据成绩去申请任何承认该成绩的大学。我去了 Indian Institute of Technology, Roorkee（印度理工学院鲁尔基分校）。

材料工程很吸引我。我从小就对计算机科学有热情，但也喜欢材料科学，所以想探索那个领域。大一、大二我围绕材料科学与冶金做了很多探索，但计算机是热情所在，它慢慢挤进了画面。

**CRAIG BOX：我们往这儿挖一挖。你小时候的「计算机」是什么样子？**

NABARUN PAL：那是一段很有意思的旅程。我七八岁就开始玩电脑了。我的第一门编程语言——如果你把它算作编程语言的话——是 LOGO。

屏幕上有一只海龟，你给它下命令：前进、旋转、抬笔、落笔。你基本上就是在画几何图形。我能直观地看到自己怎么画一个正方形、怎么画一个三角形。之后是一段有趣的旅程：我学了 BASIC，然后是一些 HTML、JavaScript。

**CRAIG BOX：这对我来说很有意思，因为 Logo 和 BASIC 大概也是我最早的两门编程语言，但我想 HTML 在这两者之后出现，中间应该隔了挺久！你对计算机的热爱是一直把你推向编程，还是小时候只是对用电脑玩游戏、用应用软件感兴趣？是什么具体把你引向编程的？**

NABARUN PAL：编程来得比较晚。不只是计算机，对生活里的东西我都好奇。我父母给我买第一台电脑时，我很好奇。我会想「这个操作系统是怎么工作的？」到底是什么在运行它？用电视和用电脑是两种不同的体验，但可用性其实差不多。电视的人机交互设备是遥控器，而电脑我有键盘和鼠标。我常拆机箱、重装系统。

那时候我们会订杂志，杂志会附赠 OpenSuse 或 Debian 的光盘，我就拿来装。十五年前 Linux 是什么样子，那是一段很有意思的体验。我一直是个爱折腾的人，最终这就把我引向了编程。

**CRAIG BOX：因为同时对技术的物理层面和「空灵」层面都感兴趣，你在大学期间参加了很多机器人比赛。老实说，听到一个有 Logo 背景的人做这些，我并不意外。有 Mindstorms，还有很多以机器人为基础的技术，很多玩 LOGO 的人都进去了。对你来说这是怎么发生的？**

NABARUN PAL：我进大学之后，除了学材料，学校非常鼓励的一件事是参与大量课外活动。让我感兴趣的是机器人。我加入了[学校的机器人队](https://github.com/marsiitr)，参加了很多比赛。

我们主要参加一个叫 [ABU Robocon](https://en.wikipedia.org/wiki/ABU_Robocon) 的比赛，它由亚洲太平洋广播联盟主办。他们每年会由一个参赛国出题。比如有一年，他们让我们造一个打羽毛球的机器人。他们让我们造打橄榄球的机器人，或者掷飞盘的机器人，题目里还有些有意思的约束：这个不能做，那个不能做；重量必须是这样；尺寸必须是那样。

我参与进去，大学里大部分时间都花在那儿。材料科学对我来说有点退居二线，我的爱好变成了全职的事。

**CRAIG BOX：而且你不仅是在项目和贡献层面参与，你还当了队里的秘书，实际做了大量组织工作——这条线索在我们聊 Kubernetes 时会再次出现。**

NABARUN PAL：随着时间推移，当我对团队如何运作了解得更多，很自然就沿梯子往上走，开始带学弟学妹。我成了学院机器人俱乐部的联合秘书。这更像一个广泛的、需要投入的角色：在大学里推广机器人，宣传赛事，帮学生看到学机器人的价值——你能从中获得什么机械或电子上的东西，或者如何通过给机器人编程来锻炼逻辑。

**CRAIG BOX：毕业后的第一份工作是在一家叫 Algoshelf 的公司，但你在校期间也在那儿实习过？**

NABARUN PAL：我以实习生身份加入时，Algoshelf 还叫 Rorodata。这对我也是一次有意思的机会，因为我一直想写别人会用的程序。我在那儿做的一件事是构建一个开源的 Function as a Service 框架（如果我可以这么叫它的话）——主要是把 Python 函数变成 Web 服务器，连代码都不用写。有意思的地方在于，它的目标用户是数据科学家，而不是程序员。我们得理解数据科学家的痛点：他们为了部署自己的机器学习模型，还得学一大堆编程，我们想解决这个问题。

实习结束后他们给了我一份工作，毕业后我就继续在那儿干。在那里我被引入 Kubernetes，我们转型成一种产品结构，让我刚说的那个东西——Functions as a Service——可以部署在 Kubernetes 上。我当时在探索把 Kubernetes 当作可扩展平台来用。我们不想再养「宠物」，而是想管「牲畜」，也就是说，我们想要一个高度分布式的架构。

> 💡 **译注**：这里的「宠物 vs 牲畜」（pets vs cattle）是云原生的一句行话：宠物是每台都有名字、坏了要手工救的服务器，牲畜是编号、坏了直接替换的实例。它解释了为什么很多团队一旦要把部署规模做上去，systemd + 手工运维就会撑不住，必须转向声明式、可替换的编排平台——这正是 Algoshelf 转向 Kubernetes 的动机。

**CRAIG BOX：不是真的牲畜。我去过印度，周围有很多牛。**

NABARUN PAL：对，不是真的牲畜。那有点难办。

**CRAIG BOX：Algoshelf 决定采用 Kubernetes 时，评估过程是什么样的？当时你们也在看别的工具吗？还是说时间已经过去足够久，Kubernetes 显然就是所有人都会用的平台了？**

NABARUN PAL：对 Algoshelf 来说这是自然的演进。在 Kubernetes 之前，我们把所有东西部署在一台很大的 AWS 服务器上，用 systemd 管理。一切都是 systemd 服务，部署都用 Fabric。Fabric 是一个 Python 包，本质上像 Ansible，但轻得多，因为它没有 Ansible 那些 shim 之类的东西。

然后我们问：「如果我们需要横向扩展到不同的机器呢？」当时 Kubernetes 正在风口上。我们就跳上这班车，看看 Kubernetes 对我们是否值得。我的旅程就是从这里开始的：探索生态、探索社区。本质上就是——我们怎么把社区做得更好？

**CRAIG BOX：你已经几次提到，随着角色成长，你成为了组织的一部分，也参与安排团队。你谈到用 Python 工作，还向 PyCon India 投过演讲。我了解到你现在是那个会议的 tech lead。印度的技术社区是什么样子，你怎么描述自己的参与？**

NABARUN PAL：我与社区的接触始于大学。我在 Algoshelf 实习时，被人介绍——我之前根本不知道 PyCon India，也不知道技术会议这回事。

和我一起工作的人就问我：嘿，你向 PyCon India 投演讲了吗？我们做的那个库很有用。于是我[投了一个演讲](https://www.nabarun.in/talk/2017/pyconindia/#1)到 2017 年的 PyCon India。最后演讲被选中了。那不是我第一次演讲，是第二次。我还在 PyData Delhi 讲过一个我实习时做过的类似项目。

从那以后就一路走来。我在新加坡的 FOSSASIA Summit 讲了同样的内容，并且真正深入到 Python 社区，因为那是我当时在做的事。

在会议上讲了这些之后，我又被介绍到一个很棒的群体 [dgplug](https://dgplug.org/)，它是 Durgapur Linux Users Group 的缩写。这个组织成立——我记不清确切年份了，大概是十二三年前——由一位叫 Kushal Das 的人发起，理念是[训练学生成为更好的开源贡献者](https://foss.training/)。

我喜欢这个想法，去年就参与了教学。它不限于学生，在职的人也能加入。它要做的是让任何人都更擅长向上游贡献，让事情可持续。我开始教大家用 Vim、教怎么用文本编辑器，这样他们更高效、更有产出。在日常生活里，文本编辑器真是很好的工具。

另一件事是 shell。你怎么在 Linux shell 和命令行里穿行？那是一段有趣的经历。

**CRAIG BOX：想这件事很有意思，因为我参与 Linux 用户组大概是在 2000 年前后。那时我们在教人怎么装东西——把 Linux 刻在 CD 上在当时还挺新。当时更多是「这个新东西是什么、我们怎么参与」。后来互联网在那段时间起飞，那些东西都搬到线上了——你不再需要去一个房间里和一群人聊 Linux。从那以后我就没怎么想过 LUG 这个概念，但很高兴看到它变成了关于「如何贡献」的东西，而不只是「如何让自己跑起来」。**

NABARUN PAL：正是。就像我刚才说的，我进入 Linux 的旅程是从杂志附赠的 DVD 装 SUSE 开始的。那时候装东西很痛苦，因为你拿不到任何说明。现在范式肯定变了。人们更愿意上网读说明、下载 ISO，然后直接安装。所以 LUG 其实不再需要做这些了。

我们更多地转向让人们能为自己使用的项目做贡献。比如你在用 Fedora，就为 Fedora 做贡献，把事情做得更好。就是用任何可能的方式回馈社区。

**CRAIG BOX：你也参与了 [Kubernetes Bangalore meetup 组织](https://www.meetup.com/Bangalore-Kubernetes-Meetup/)。那个群体有类似的心态吗？**

NABARUN PAL：Kubernetes Bangalore meetup 主要聚焦于传播 Kubernetes 以及生态中相关产品的知识，也就是 Cloud Native Landscape 里的各种东西，方式很多样。比如宣传如何在你的公司里使用它们，或者人们现在是怎么用的。

几个月前，也就是二月，我们做了一次类似 [Kubernetes contributor workshop](https://www.youtube.com/watch?v=FgsXbHBRYIc) 的活动。这在印度是头一回，如果我没记错的话是第一次。我们获得了不少关注，很多社区成员对给 Kubernetes 及其他项目做贡献产生了兴趣。这正在变成一件非常有价值的事。

我在这个组织的运营上参与不多，已经有很棒的人在组织它。我就是一直在场，参加 meetup，有人有问题就尽量回答。

**CRAIG BOX：参与 Kubernetes 生态的一种方式是通过发布流程。你[写过一篇博客](https://blog.naba.run/posts/release-enhancements-journey/)讲自己在这条路上的经历。它始于 Kubernetes 1.17，你在那个版本里担任 shadow。跟我讲讲第一次「跳进去」是什么感觉。**

NABARUN PAL：我得说，跳进去是很大的一步。本来不该是这样的。进入团队之后我发现，其实非常鼓励你直接申请——但要真实地写你自己：你想要什么，写下你充满热情的目标，为什么你想进这个团队。

所以现在下一版本的 shadow 申请也是开放的。我想在这里提一句：如果你想为 Kubernetes 发布团队做贡献，请务必申请。表格很简单，你只需要说明你为什么想为发布团队做贡献。

**CRAIG BOX：你当时对这个问题是怎么回答的？**

NABARUN PAL：有点难答。我有一个理念：为你日常使用的项目做贡献。我每天都用很多开源项目，我开始给 Kubernetes 做贡献，主要是因为我在用 Kubernetes Python client。那是我最早的贡献之一。

在给那个项目做贡献时，我探索了发布团队，觉得非常有意思，尤其是发布 Kubernetes 的机制如此有趣、如此多样。大多数软件项目是：你觉得特性上有了有意义的进展，就发一个版本。但 Kubernetes 不是这样，我们遵循固定的发布节奏。这些方面都很吸引我。其实我在 Kubernetes 1.16 就第一次申请了，但被拒了。

但我还是申请了 1.17，进了 enhancements 团队。那个团队当时由 [MrBobbyTables，也就是 Bob Killen](https://kubernetespodcast.com/episode/126-research-steering-honking/) 带领，[Jeremy Rickard](https://kubernetespodcast.com/episode/131-kubernetes-1.20/) 是我在团队里的 co-shadow 之一。我又 shadow 了一次 enhancements，然后在 1.19 领导 enhancements，接着在 1.20 shadow 负责人，最终领导 1.21 团队。我的旅程就是这样。

我给别人的建议是：不要怕失败。即使没被选上，也完全没关系，你仍然可以为发布团队做贡献。直接参加发布会议，举手，介绍自己。

**CRAIG BOX：在 1.20 和 1.21 之间，你转到了 VMware 的上游贡献团队。我注意到 VMware 最近招了很多出色的上游贡献者。这是不是 [Stephen Augustus](https://kubernetespodcast.com/episode/130-kubecon-na-2020/) 留下的手笔？水里是不是加了什么？**

NABARUN PAL：很多人都在这件事上留了指纹。我得说 Stephen 确实留了。我们扩充上游贡献者团队，主要是因为我们在做的产品基于 Kubernetes。这对我们推动上游流程、帮助整个社区都有很大好处，因为大家都会被赋能，并从我们对社区的贡献中受益。

**CRAIG BOX：我了解到 Tanzu 团队正在印度组建，不过我猜你还没能和他们线下见面？**

NABARUN PAL：既是也不是。加入 VMware 之后我还没见过他们，但在加入之前，我在各种 KubeCon 上见过很多队友。比如我在 KubeCon 见过 Nikhita、见过 Dims、见过 Stephen。我还没见到团队其他成员，很期待等一切解封、生活回到常态之后和他们聚一聚。

**CRAIG BOX：是啊，疫情期间换工作的每个人跟我说起来，都说这是很奇怪的体验，好像什么都没变。对于换了公司的开源工作者大概也一样：做着同样的事，只是雇主不同。**

NABARUN PAL：就像社区里说的，回头在另一个 Slack 见。

**CRAIG BOX：现在我们来聊最近的 Kubernetes 1.21 发布。首先恭喜你。**

NABARUN PAL：谢谢。

**CRAIG BOX：[发布公告](https://kubernetes.io/blog/2021/04/08/kubernetes-1-21-release-announcement/)说这次发布包含 51 个增强，13 个转 stable、16 个进 beta、20 个进入 alpha，还有两个特性被废弃。你会怎么总结这次发布？**

NABARUN PAL：这次发布的一个重点是，它是史上最大的一次发布。

**CRAIG BOX：真的吗？**

NABARUN PAL：对。1.20 在当时是最大的发布，但 1.21 拿到了更多增强，主要因为我们对流程做了很多改动。

在 1.21 周期里，我们做了一些不同于其他周期的事——比如在增强流程上。在 Kubernetes 语境里，enhancement 基本上就是特性提案。你会经常在社区里听到 [Kubernetes Enhancement Proposals](https://github.com/kubernetes/enhancements/blob/master/keps/README.md) 这个说法，也就是 KEP。一个 enhancement 是封装在某个具体文档里的宽泛概念。

**CRAIG BOX：我喜欢把它理解成「值得在发布说明里占一个标题的东西」。**

NABARUN PAL：确实。直到 1.20 周期，我们的做法是：发布团队有一个叫 enhancements 的纵向条线。enhancement 团队成员会挨个去 ping 每个 enhancement issue，问他们要不要参加这个发布周期。作者会决定，或者去和他们的 SIG 谈，然后回复说想不想加入这个周期。

在这次发布里，我们去掉了这个流程，改成主动要求各 SIG 自己讨论：这个周期你要提交什么？你想让哪些特性在这个版本转正？他们可能引入 alpha 的东西，把东西推进到 beta 或 stable，也可能废弃特性。

这样做促进了很多异步流程，同时把权力交回社区。社区自己决定发布里要有什么，然后集体反馈回来。这也大幅减轻了发布团队的压力——以前他们要不停问人们想提交什么。现在你有一个截止时间，你和你的 SIG 讨论你的路线图、以及在近期的样貌。也许是这个版本，还有接下来两个版本。然后你把所有答案填进一张 Google 表格。表格这东西现在还有用。

**CRAIG BOX：Kubernetes 生态完全跑在 Google 表格上。**

NABARUN PAL：是的，还有大量用来记会议纪要的 Google Docs！我们做了很多流程改进，这带来了更好的发布。这个周期我们有 13 个增强转 stable、16 个进入 beta、20 个作为生态里的全新特性以 alpha 进入。

与此并列的是被安排废弃的特性。其中之一是 PodSecurityPolicy。这在 Kubernetes 用户群里一直是个讨论点，我们也[发了一篇博客](https://kubernetes.io/blog/2021/04/06/podsecuritypolicy-deprecation-past-present-and-future/)。全部功劳归于 SIG Security，他们在这个发布周期结束之前就已经在跟进 PodSecurityPolicy 的替代方案，至少能给出接下来会发生什么的提案。

> 💡 **译注**：PodSecurityPolicy 能被「直接废弃」而不是先转正再废弃，是因为 Kubernetes 的废弃策略只对 GA 特性提供向后兼容保证；从未走出 beta 的特性允许被删除。这也正是 1.19 引入「防止永久 beta」（prevent perma-beta）流程的原因：beta 资源会被标记废弃时间表——三个版本用于废弃提示，再一个版本移除。PSP 是这套新规矩下最著名的一例，它的替代品 PodSecurity admission 在 1.22 以 alpha 出现，中间留下了明显的空窗期，很多集群因此被迫提前规划。

**CRAIG BOX：我们来聊一些旧东西和一些新东西。你提到了 PodSecurityPolicy，它是存在很久、正在被废弃的东西。还有两样存在很久、现在被提升为稳定的东西：CronJob 和 PodDisruptionBudget，它们都是在 2016 年发布的 Kubernetes 1.4 里引入的。你觉得为什么它们花了这么久才稳定？**

NABARUN PAL：这个问题我可能没有确定答案。我的感觉之一是，它们可能已经好用到没人意识到它们是 beta 特性，就一直在用。

在读 CronJob 从 beta 转 stable 的材料时，我注意到一件事：新的控制器。用户可能看不到，但 CronJob 控制器 v2 有剧烈变化。它本质上是把检查用户定义的 CronJob 的方式，从轮询式改成队列架构，也就是定义控制器的现代做法。这是 CronJob 上非常好的改进之一。控制器不再是 O(N) 时间工作，你现在有常数时间复杂度。

**CRAIG BOX：很多长期处于 beta 的特性，就像你说的，人们会默认它们已经完整了。PodSecurityPolicy 被废弃，这是允许的，因为它从未走出 beta。你觉得人们对它消失会怎么反应？这是否说明了流程需要确保特性不会永远沉在 beta 里——这一点最近才被引入？**

NABARUN PAL：确实。贡献者在考虑把 beta 特性转正时，驱动因素之一是[「防止永久 beta」的 KEP](https://github.com/kubernetes/enhancements/blob/master/keps/sig-architecture/1635-prevent-permabeta/README.md)。在 1.19 我们[引入了这个流程](https://kubernetes.io/blog/2020/08/21/moving-forward-from-beta/)，每个 beta 资源都会被标上在一定时间范围内废弃与移除——三个版本用于废弃，再一个版本用于移除。这也是促使社区重新思考 beta 资源对我们意味着什么的因素。我得说，它也很有效。

**CRAIG BOX：记得 Gmail 在 beta 里待了八年。**

NABARUN PAL：这我还真不知道！

**CRAIG BOX：Kubernetes 里还没有哪个东西那么老，但我们会走到那一步的。20 个新增强里，你有最喜欢的或者想特别提一下的吗？**

NABARUN PAL：1.21 里有两个我特别感兴趣的全新特性。一个是[持久卷健康监控](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/1432-volume-health-monitor)，它让用户能够真正看到支撑 Kubernetes 持久卷的后端卷是否被删除了。比如卷可能因为某次误操作被删掉，或者损坏了。这个信息会作为一个字段暴露出来，用户可以按自己的方式利用它。

另一个特性是[给 kubectl 请求加上带命令名的 header](https://github.com/kubernetes/enhancements/tree/master/keps/sig-cli/859-kubectl-headers) 的提案。我们做这类请求时一直会设置 user-agent 信息，但这个提案是加上用户输入的具体命令，从而支持更多遥测，让集群管理员能判断人们使用集群的模式。这类特性进入实用阶段让我很兴奋。

**CRAIG BOX：你是第一位来自亚太地区——更准确地说，来自美国和欧洲之外——的发布负责人。Kubernetes 生态里大多数会议传统上安排在美国和欧洲的重叠窗口，加州的早上、英国的傍晚。在社区此前运作的时区之外工作是什么体验？**

NABARUN PAL：我得说，这既有意思也有挑战。在我为 Kubernetes 做贡献的这两年多里，社区也从大量清早的太平洋时间电话会，转向更多异步流程。比如我们发布团队改造了流程：不再在电话会上做状态更新，而是提前索要更新，然后在会上只讨论团队内必须同步讨论的事。

我们现在更多把会议用于讨论。但我们也不在这些讨论里做决定，因为如果有任何相关方不在电话会上，那对他们不公平。我们在尝试更多在 Slack 上公开谈，或者在邮件列表上谈。大部分讨论应该发生在那里，也是为了达成惰性共识。

> 💡 **译注**：lazy consensus（惰性共识）是开源治理里的常见机制：提出一个方案并给出反馈期限，期限内无人实质反对即视为通过。它的价值不在于「省事」，而在于让不处在同一时区、同一场会议的人也有机会否决——这正是跨时区社区能持续决策的前提。

我的意思是先给出一个预备决定，同时向更广泛的社区征集反馈，看看大家对正在讨论的具体事情希望看到什么。这是我们作为一个社区正在大量转变的地方，但还有很大成长空间。

发布团队也开始有欧盟/亚太的 burndown 会议。除了有一场面向美国和欧洲时区的会议，我们还有一场更适合欧洲和亚太时区的会议。推动这些决策的因素之一是，发布团队看到来自各种时区的参与非常多。给你一个数字：这个周期我们的发布团队成员从 UTC+8 一直到 UTC-8，横跨 16 小时。把所有这些时区塞进一场会议真的很难。而且还不止这 16 小时——那另外 8 小时呢？

**CRAIG BOX：是啊，你漏掉了新西兰。那里还能再加 5 小时跨度。**

NABARUN PAL：正是。所以我们在会议里总会漏掉一些人，这就是为什么我们也要多创新、开不同形式的会。但未来这可能也不可持续。人们会参加重复的会议吗？两边都跟吗？增加会议是解决方案之一。

另一个解决方案是在某个媒介上做线程式讨论，不管是 Slack 还是邮件列表。这样人们可以在自己的工作时间随时加入，然后在一天结束时、在一个 24 小时的滚动周期里消化，再整理成会议纪要发出去。Contributor Experience Special Interest Group 就是这么做的——为他们的流程转变点个赞。我可能记错了，但我认为他们每两周在 Slack 上做一次异步更新。这真是很好的做法，能扩大人们可以贡献的地域范围。

**CRAIG BOX：当你把希望进入发布的所有东西拼在一起后，会构建一个 release candidate。你怎么激励人们去测试它？**

NABARUN PAL：这是个很有意思的问题。激励人们去试用这些候选版本对我们来说很难。主要是那些对 Kubernetes 有热情的人会去试用候选版本，自己看看有什么 bug。我记得 [Dims 发过一条推文](https://twitter.com/dims/status/1377272238420934656)号召：如果有人试用候选版本并找到一个好 bug 或注意事项，就有可能被在 KubeCon 主题演讲里点名。这是一个激励——如果你想在 KubeCon 主题演讲里被点名，请试用我们的候选版本。

**CRAIG BOX：或者得到一双新的 Kubernetes 袜子？**

NABARUN PAL：我们很乐意给试用候选版本并找到 bug 的人发小礼物。比如你想要全新的发布团队 logo 贴纸，找我。如果你在 1.22 候选版本里找到 bug，我很乐意给你一些商店的优惠码。这话别当作承诺引用，但确实可以来找我。

**CRAIG BOX：现在发布已经完成，是时候歇一歇了吗？你还有哪些事要做，你怎么看自己接下来的路？**

NABARUN PAL：我昨天还在和团队讨论这个。发布之后我们还闲聊了一会儿。我把 Zoom 链接贴给了所有发布团队成员，说：嘿，要不要聊聊？我意识到自己真正想念的一件事就是每天的 burndown。我会继续留在发布团队和 SIG Release 的会议里，帮助新的负责人过渡。即便现在我的工作也还没结束。我在和 Taylor——1.21 的名誉顾问——一起梳理下一个发布周期的一些机制。我也在把我们在流程和流程变更上做的所有事情记录成文档，确保下一个发布周期能跑起来。

**CRAIG BOX：我们已经做过很多次这样的发布负责人访谈，总喜欢问一个问题：你会在交接信封里写什么？Savitha Raghunathan 是 1.22 的发布负责人。你会把什么建议传给她？**

NABARUN PAL：三个词——**Do、Delegate、Defer**（做、委派、推迟）。把事情归到这三个桶里：哪些要立刻做，哪些要推迟，哪些可以委派给你的 shadow 或其他发布团队成员。这是带队时非常好用的一条心得，不只是发布团队，管理任何团队都是如此。

另一点是**过度沟通**。沟通永远不够。我意识到的是，社区总是愿意帮你。我能给的一个大例子是：发布前一天，我们看到大量测试失败，然后一位社区成员出了个主意——为什么不发一封邮件？我说：「听起来不错。我们可以发一封邮件，列出所有 flaky 测试，向更广泛的 Kubernetes 开发者社区求助。」结果邮件发出去之后，很多人来帮我们把测试去 flaky，找出这些测试为什么频繁失败的根因。非常感谢 Antonio 和所有来帮忙的 SIG Network 的朋友。

不管我提多少名字都不够。很多人即使在发布团队之外，也在这次发布中帮了我们很多。这就是发布主题的来源——**Power to the Community**（权力归于社区）。这个社区的行为方式、人们随时愿意帮你的态度，让我非常激动。重点不是他们被告知要做什么，而是他们自己也感兴趣、也有热情。

**CRAIG BOX：你热情的一件事是一级方程式。你觉得 Lewis Hamilton 今年会拿下冠军吗？**

NABARUN PAL：Lewis 今年再次夺冠的概率是合理的。

**CRAIG BOX：那将是他职业生涯的第八个总冠军。因此——[他目前与 Michael Schumacher 并列](https://www.nytimes.com/2020/11/15/sports/autoracing/lewis-hamilton-schumacher-formula-one-record.html)——会把他推到前面。**

NABARUN PAL：是的。我得说 Michael Schumacher 是我第一个最喜欢的 F1 车手。看到有人打破 Michael 的纪录，有点令人心碎。

**CRAIG BOX：你怎么看 [Michael Schumacher 的儿子加入比赛](https://www.formula1.com/en/latest/article.breaking-mick-schumacher-to-race-for-haas-in-2021-as-famous-surname-returns.66XTVfSt80GrZe91lvWVwJ.html)？**

NABARUN PAL：我感觉很好。Mick Schumacher 现在已经在赛场上了。我希望几年后能看到他在 Ferrari。Schumacher 家族回到 Ferrari 会非常棒。不过我最喜欢的车队一直是 McLaren，部分原因是过去两年我喜欢 Lando 和 Carlos 的化学反应。看到 Carlos 去 Ferrari 很令人心碎。但队里还有 Lando 和 Daniel Ricciardo，他们也是很有趣的人。

---

*[Nabarun Pal](https://twitter.com/theonlynabarun) 在 VMware 的 Tanzu 团队，担任 Kubernetes 1.21 发布团队负责人。*

*你可以在 Twitter 上以 [@KubernetesPod](https://twitter.com/KubernetesPod) 找到 [Kubernetes Podcast from Google](http://www.kubernetespodcast.com/)，也可以[订阅](https://kubernetespodcast.com/subscribe/)，这样就不会错过任何一期。*

---

## 总结

- **规模来自流程，不来自加班**：1.21 的 51 个增强并非凭空变多，关键是把「发布团队逐个追问作者」改成「SIG 主动提交路线图并写进共享表格」，同时用截止时间替代了反复催问。
- **转正与废弃是同一套时钟**：CronJob、PDB 这类长期 beta 的特性借由 prevent-perma-beta 流程完成转正；PodSecurityPolicy 因为从未 GA，得以按规则直接删除——两者都不是随机决定。
- **跨时区靠异步，不靠会议**：发布团队把状态更新移出会议、只在会上讨论必须同步的事，并明确「不在缺人的会上做决定」，配合惰性共识与双时区 burndown，覆盖 UTC+8 到 UTC-8。
- **交接是可复用的方法**：Do/Delegate/Defer 三分类加上「过度沟通」，是这位负责人给出的可操作建议，适用于任何带团队的场景；发一封公开邮件求助去 flaky 测试就是后者的实例。
- **发布主题即方法论**：Power to the Community 不只是口号，它对应把决定权、反馈渠道和求助通道都向社区敞开的具体做法。
