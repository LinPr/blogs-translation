# 猫咪 T 恤与《土拨鼠之日》：Kubernetes 1.14 发布访谈

> 原文标题：Cat shirts and Groundhog Day: the Kubernetes 1.14 release interview
> 原文链接：https://kubernetes.io/blog/2019/05/13/cat-shirts-and-groundhog-day-the-kubernetes-1.14-release-interview/
> 发布日期：2019-05-13
> 原文作者：Craig Box (Google)

---

## 核心要点

- Kubernetes 1.14 是当时稳定（stable）增强数量最多的一版，其中 Windows Server 容器转 GA 是从 2017 年就开始的「加固内核」工作的直接结果，SIG Windows 成立到落地约 3 年。
- 1.14 首次强制要求所有提议的增强都必须有对应的 KEP（Kubernetes Enhancement Proposal），把设计讨论从以往的七处散落位置收敛到一个文档。
- 1.14 取消了 code slush：这个「代码冻结前的减速期」已经退化成对 label 和 milestone 的机械检查，没人再关心它真正想防的是什么。
- release lead 的职责被定义为「Don't Panic」：听所有人的建议、帮团队做决定、只在没有共识时拍板，其余时间保持沉默。
- 继任机制靠 shadow 培养：Aaron Crickenberger 在 1.13 做 shadow 后接任 1.14，而 1.15 由 1.14 的 enhancements lead Claire Lawrence 接任，因为两位 shadow 都无法上任。
- 同版本另外两个值得关注的 stable 特性是 Pod readiness gates 与 Pod priority/preemption；beta 侧存储 SIG 通过 CSI 推进 topology、block storage 和 durable local volumes。

## 导读

这是一篇发布负责人访谈，回答的是「1.14 这个版本为什么被称为稳定版，以及 Kubernetes 的发布流程本身在怎么演化」。对话从 Aaron Crickenberger 的职业路径切入，依次谈到 Testing SIG 的创立、release lead 的真实职责、KEP 与 code slush 两项流程变更、1.14 的具体特性，最后落到「Kubernetes 会不会变得像 Linux 发行版一样无感」。读完之后你能理解一个 Kubernetes 版本背后是谁在拍板、流程规则为什么这样定，以及为什么 1.14 的 stable 数量本身就是社区成熟度的指标。

---

上周我们庆祝了 [Kubernetes Podcast from Google](https://kubernetespodcast.com/) 开播一周年。在这档周更节目里，我和搭档主持 Adam Glick 关注 Kubernetes 与云原生世界里正在发生的一切好事。从每周新闻到社区人物访谈，我们帮你跟上 Kubernetes 的所有进展。

每隔几个发布周期，我们会回顾一次 Kubernetes 自身的发布流程。去年我们[采访了 Kubernetes 1.11 的发布负责人](https://kubernetespodcast.com/episode/010-kubernetes-1.11/)，并把文字稿分享在 Kubernetes 博客上。反馈非常好，所以这次我们想把与 Aaron Crickenberger（Kubernetes 1.14 发布负责人）的对话文字稿也分享出来。

和往常一样，想听「标准版本」可以去听[播客版](https://kubernetespodcast.com/episode/046-kubernetes-1.14/)。如果你喜欢，[欢迎订阅](https://kubernetespodcast.com/subscribe/)！

---

**CRAIG BOX：我们习惯先请嘉宾聊聊自己的背景。Kubernetes 由来自许多不同公司的贡献者共同构建。你在加入 Google 之前，在 Samsung SDS 做 Kubernetes。换公司之后，你在社区里的位置和所做的工作有变化吗？**

AARON CRICKENBERGER：大体上没有。我觉得现在这家公司的伙食好一点！但总的来说，我基本上还是和同一批人做同一类事。在加入 Google 之前，我就是先在意社区、其次才是 Google，现在大体上还是这样运作，因为我相信 Google 的成功取决于社区的成功，所有依赖 Kubernetes 的人也一样。上游健康，下游才健康。

所以 Samsung 当初让我做 Kubernetes，很大程度上就是因为我们认为这项技术是靠谱的。但我们需要确保社区和整个项目同样靠谱。这也是为什么在我参与 Kubernetes 的整个任期内，你看到我一直在倡导透明和社区赋权。

**ADAM GLICK：你是 [Testing SIG](https://github.com/kubernetes/community/tree/master/sig-testing) 的联合创始人。你当时是怎么判断这件事有必要的，又是在流程的哪个阶段得出这个结论的？**

AARON CRICKENBERGER：那是 Kubernetes 项目很早的时候。具体时间我其实有点记不清了。但当时我的老板 Bob Wise 和 Google 内部的一些人一起联合创立了 Scalability SIG。

如果你还记得 Kubernetes 刚起步时的样子，那时候大家担心的是 Kubernetes 性能够不够。我记得官方支持的量级大概是 100 个节点。有人觉得这太扯了——拜托，Google 能做的事远不止这些。而且哪个脑子正常的人会用只支持 100 个节点的容器编排器？

当然，实际情况是我们当时极其保守。我们在尝试小步迭代、尽早发布、频繁发布。所以我们帮忙推动边界，确保 Kubernetes 在还不是官方支持规模的时候，就已经能证明它跑得到 1000 个节点，意思是：看，它已经能做到这个程度了，我们只是想把所有螺丝再拧紧一点。

好，于是我们决定，第一件要做的事就是创建一个叫 SIG 的东西来讨论这些事，确保我们走在正确的方向上。然后我把注意力转向了测试，我认为那是下一个需要 SIG 的领域。所以我相信 Testing 是 Kubernetes 有史以来创建的第二个 SIG。最早是和 [Ike McCreary](https://github.com/ihmccreery) 一起联合创立，他当时应该是 Google 的 SRE，后来这个 SIG 被移交给 Google 工程生产力（engineering productivity）部门的一些人，我觉得那和测试的关注点非常契合。

它的定位就像「我不知道你们这些人用 Kubernetes 想写出什么，但我想帮你们写得更快、更好、更强」。所以我想确保，作为社区、作为一个项目，我们让大家更容易写测试、更容易跑测试，最重要的是更容易根据测试结果采取行动。

最后落到一点：确保 Kubernetes 不只在 Google Cloud 上被测过。这对一个不在 Google Cloud、而在其他云上运维的人来说非常重要。我觉得这确实帮助讲通了故事，也建立了对 Kubernetes「能在多个云上有效工作」的信心。我还觉得，看到 Testing SIG 在社区中的倡导推动我们走到今天这一步——大家能用测试网格（test grid）看到同一套测试结果，理解是什么在阻止 Kubernetes 出门——这非常有帮助。

整个过程基本上就是：咱们干吧。过程就是找到有动力的人，提议定期开会，试着围绕一组共同的工作凝聚起来。那时距离 SIG 治理成为正式制度还很早。大约一年之后，我们逐渐固定下来大多数 SIG 遵循的模式：确保有会议议程、有 Slack 频道、有邮件列表，所有事情公开讨论，尽量用一套一致的里程碑往前推。

**CRAIG BOX：我还想问几件你在 Kubernetes 之前的事。为什么会有[装在集装箱里的黑鹰直升机飞行模拟器](https://www.rockwellcollins.com/Products-and-Services/Defense/Simulation-and-Training/Training-Systems/Transportable-Black-Hawk-Operations-Simulator.aspx)？**

AARON CRICKENBERGER：你可以想象，黑鹰直升机在世界上很多地方飞，不一定总是停在旁边刚好有个停车场的大楼边上。所以为了让飞行员保持状态，你可能希望确保他们有足够的训练时数和飞行小时，而又不必烧燃料去真飞一架直升机。

我参与的是帮助做出所谓的作战模拟器，用与黑鹰直升机上部署的完全相同的硬件来训练飞行员的一堆操作流程，配有能晃动模拟运动的动感座椅和全保真视觉系统。这些全都打包在两个集装箱里，这样模拟器可以被部署到任何需要的地方。

我确实有过一段非常有意思的经历：在一场会议之前，我在某个空军基地的现场参与这台模拟器的工作，还赶上看了 F-16 的起飞演练，太震撼了。它们离开跑道，然后把加力燃烧室推到最大，直接垂直爬升。我还参与了图形仿真的 bug 处理。真的很酷。

**CRAIG BOX：对很多人来说，点开他们在 GitHub 链接里列出的网页，看到的是简历，或者他们参与的开源项目列表。而在你这里，是一个 [SoundCloud 页面](https://soundcloud.com/spiffxp)。人们在那上面能看到什么？**

AARON CRICKENBERGER：他们能看到我整个人的生活。我觉得音乐是我生命中非常重要的一部分。它是我随着时间发展出来的一种非语言的表达。我需要一个地方来托管它。最后在 SoundCloud 和 Bandcamp 之间选，SoundCloud 在托管我的录音方面要方便得多。

所以你能听到我大约五年前拿起吉他随手弹弄的结果，能听到我折腾 Ableton Live 学到的东西，能听到我做过的一些环境音乐混音。最近有段时间没往上发东西了，因为我在琢磨把鼓的录音弄到满意的程度。

如果你去[我的 YouTube 频道](https://www.youtube.com/channel/UCfnUO-9Q_gMraUXjbk4p50g)，大部分内容是我参加过的各种 SIG 会议的录像。但再往前翻一点，你会看到我确实会打鼓。我正试着把这些融进下一批歌里。

**CRAIG BOX：你知道 [Hugh Padgham](https://en.wikipedia.org/wiki/Hugh_Padgham#The_%22gated_drum%22_sound) 是谁吗？**

AARON CRICKENBERGER：不知道。

**CRAIG BOX：Hugh Padgham 是录音工程师，做出了那种门限混响（gated reverb）的鼓声，基本上定义了 1980 年代的 Phil Collins。如果你在鼓声上遇到问题，我觉得你应该给他打个电话。**

AARON CRICKENBERGER：太棒了。

**ADAM GLICK：你提到还能找到你做 SIG 工作的视频。你是怎么成为 1.14 发布负责人的？**

AARON CRICKENBERGER：我参与 Kubernetes 发布流程要回溯到 1.4 时代。一开始我是想帮忙搞清楚：这个东西的发布说明该怎么写？怎么把这一团乱麻用理性、对终端用户和开发者都讲得通的方式描述出来？随着时间推移，我逐渐参与到发布的其它方面。

我帮忙做过 CI Signal，帮忙做过 issue 分诊。做 CI Signal 的时候，我写了[第一份 playbook](https://github.com/kubernetes/sig-release/blob/master/release-team/role-handbooks/ci-signal/README.md)，描述我在这件事上到底做什么。后来整个发布团队都沿用了这个模式：每个角色都用一份 playbook 描述自己做什么，不只是为了自己，也用来培训别人。

正式成为 release lead 的路径是：我在 1.13 担任 release shadow。当 release lead 要找下一任负责人时，他们会回头看自己的 shadow，因为那正是他们一直在带、在培养的人。

**CRAIG BOX：如果他们没有 shadow，是不是就得再等三个月，再发一次版本？**

AARON CRICKENBERGER：不用。运作方式是：release lead 先看自己的 shadow，再看发布团队其它 lead 里有没有足够经验的人。如果也没有，就去咨询 SIG release 的 chairs。

举个例子，到了 Kubernetes v1.15，我碰上了一个不太走运的情况：我的两位 shadow 都没空出来接手 1.15 的 lead。我和 [Claire Lawrence](https://github.com/claurence) 商量，她是我在 1.14 的 enhancements lead，已经在发布团队待了两个季度，按这个路径满足了成为 release lead 的要求。所以 v1.15 的 release lead 会是她。

**CRAIG BOX：这个回答对一个随口开的[《土拨鼠之日》](https://en.wikipedia.org/wiki/Groundhog_Day)玩笑来说，实在太到位了。非常感谢。**

AARON CRICKENBERGER：［笑］

**ADAM GLICK：你可以再问一遍，看看答案是什么，然后再问一遍，看它随时间怎么演化。**

AARON CRICKENBERGER：我的《土拨鼠之日》梗快用完了，回头再聊。

**ADAM GLICK：作为 release lead，你的职责是什么？**

AARON CRICKENBERGER：不要慌。本质上，release lead 的工作是做最终决定，然后通过做最终决定把这条线守住。所以作为 release lead，你不该做的是：冲进去把所有东西都修好、把所有事都做了，或者对别人的工作反复猜疑。你在那里的首要职责是听所有人的建议，帮他们做出最好的决定。只有在没有明确共识的情况下，你才下场自己拍板。

我觉得这个发布周期里，我在这件事上被一支非常能干的团队帮了很多。所以特别有帮助。但作为一个背上背着所谓「成就猴子」的人，要忍住不冲进去帮忙是很难的，因为我以前就在一线，我有实战经验。

release lead 的工作不是待在一线，而是帮助确保每一个待在一线的人确实在做他们该做的事，并且在做这些事时没有被阻塞。这项工作还包括唱歌跳舞、做搞笑的图。所以我更愿意把它看成一件事：有效沟通。而大量的唱歌跳舞、搞笑图片和梗图，就是我做到这一点的一种方式。

比如，我想到一个办法能让大家注意我每周在 Kubernetes 社区会议上做的发布更新：每周穿一件不同的猫咪 T 恤。在我第一件猫咪 T 恤上我写了「我现在真的需要咖啡（meow）」，有人打趣问我这咖啡是不是从「purr-colator」里接的，于是之后我决定加码。

我听说人们会等着看那些猫咪 T 恤，想知道最新一件是什么。我甚至专门做了一件特殊的猫咪 T 恤，用来表示代码冻结要来了。

我们还决定，与其强行推那套涉及大量里程碑、label 之类东西的疯狂流程，让整套机器带来一堆额外摩擦，不如我干脆在 Twitter 上发一堆关于代码冻结要来的梗图。这看起来效果很好。所以总的来说，release lead 的工作就是沟通、解阻塞，然后尽可能什么都不做。

这其实挺难、挺可怕的，因为你总有种感觉：你可能漏了什么，或者你就是没看到外面正在发生的事。所以我现在坐在这个位置上，一个极其稳定的版本刚发出来，我花了很多时间在想：好，我漏了什么？这看起来太好了，太安静了。通常总会有东西炸掉。来吧，是什么，是什么，是什么？而这是一项练习：把这一切都憋在心里，在版本发布结束之前不跟大家说。

**ADAM GLICK：[他今天也穿着猫咪 T 恤](https://twitter.com/KubernetesPod/status/1110611630180597760/photo/1)。**

当一位新的美国总统就职时，按惯例卸任总统会给他留一张写有建议的便条。除了 shadow 团队，Kubernetes 的发布管理里有没有类似的东西？

AARON CRICKENBERGER：有，我会说存在一种非常特殊的——我不知道该用哪个词——纽带、关系，或者类似的东西，让做过 release lead 的人对继任者非常有共情、非常支持。

你知道，我前面说 release lead 有大量不确定性、大量自我怀疑，而对外你又必须装作一切正常。有那些在过这个位置上待过、经历过这一切的人支持你，帮助极大。

所以我能联系到一位前任 release lead。不是为了玩那个——是什么来着，两个信封？第一个信封，你怪罪前任总统；第二个信封，你写两封信。不是那么回事。

对于我们对发布流程做的那些不太顺利的改动，我完全乐意背锅；但我同样乐意支持我的继任者。我觉得作为 release lead，我的工作第一是确保版本出门，第二是确保我为继任者铺好路。

所以我已经在和 Claire 会面，告诉她如果是我会怎样做开场的几步。我也计划在整个发布过程中继续和她沟通，确保事情顺利。

**CRAIG BOX：如果你想听一些前任 release lead 的视角，可以听[第 10 集](http://kubernetespodcast.com/episode/010-kubernetes-1.11/)，我们采访了 Josh Berkus 和 Tim Pepper。**

**ADAM GLICK：你打算在给 Claire 的那份便条里写什么？**

AARON CRICKENBERGER：这问题很好。我会告诉 Claire：先信任你的团队，其次信任你的直觉。就像我说的，我认为和团队建立信任极其重要，因为一次发布是一项超人般的努力，涉及消化、调度、引导数百名贡献者的工作。

而你的团队至少由 13 个人组成。如果把这些人正在带的人也全算上，可能多达 40 甚至 50 人。工作量太大了，超过任何一个人可能处理的上限。

老实说，这也是我会对 Kubernetes 新贡献者说的话：你不可能理解它的全部。你不会理解 Kubernetes 的形状。你永远不会成为那个字面意义上什么都知道的专家，而这是没问题的。重要的是确保你有一批人，当你不知道答案时，你知道该去问谁。如果你的团队就是这批人，那会非常有帮助。

**CRAIG BOX：你一直在做的这个具体版本、刚刚发布的这个版本是 Kubernetes 1.14。这个版本里有哪些新东西？**

AARON CRICKENBERGER：这个 Kubernetes 版本包含的稳定增强比以往任何一个 Kubernetes 版本都多。我为这一点挺自豪的。我知道过去你可能听其他 release lead 说过类似「这是稳定版」「这次我们真的让东西更成熟了一点」。但这一次我说这话时信心很足。

比如，我记得 2017 年的一次领导人峰会上，我站在一个房间里说：看，我们真的要努力让 Kubernetes 更稳定，我们要专注加固 Kubernetes 的内核、定义什么是 Kubernetes 的内核，我们不会再接受一堆新特性了。然后我们后来还是接受了一堆新特性。那是很久以前的事了，现在我们走到这里。

但我认为我们终于开始看到当年启动的那些工作的结果。[Windows Server 容器支持](https://github.com/kubernetes/enhancements/blob/master/keps/sig-windows/20190103-windows-node-support.md)大概是最大的一项。你可以听 Michael Michael 讲 SIG Windows 大概三年前是怎么成立的。而今天，他们终于可以宣布 Windows Server 容器 GA 了。这是巨大的成就。

我相信这项工作的很多重活是在最后完成的。它始于 Kubernetes 1.13 的一次讨论，并在本版本真正收尾，期间我们定义清楚：Windows Server 容器到底是什么？它们和 Docker 容器或运行在 Linux 上的其它容器运行时有什么不同？

因为今天人们对 Kubernetes 所提供功能的许多假设，同时也内嵌了基于 Linux 的容器才有的能力。所以我们想让人既能用上他们已经爱上的、Kubernetes 强大的编排能力，又能用它编排一些只在 Windows 上可用的应用或能力。

于是我们整理出了所谓的 [Kubernetes Enhancement Proposal](https://github.com/kubernetes/enhancements/tree/master/keps) 流程，简称 KEP。我们说要用 KEP 来精确描述一个东西被称作 alpha、beta 或 stable 的具体标准。所以 Windows 这个特性让我们有机会用上 KEP——或者说，把 Windows 引进来时，我们用 KEP 描述了 Windows Server 容器什么能做、什么不能做。这非常重大。我认为它确实帮我们在这个语境下更好地理解或定义了 Kubernetes 是什么。

不过，好吧，我回答你这个问题时，绝大部分时间都在讲一个 stable 特性。

**CRAIG BOX：那我们稍微深挖一下 KEP 流程。这是第一个有新规则的版本：本版本所有提议的增强都必须有对应的 KEP。也就是说，一份描述它的一页纸的 Kubernetes Enhancement Proposal。这个过程是怎样的：A，让工程师接受并使用它；B，基于这些文档去构建东西？**

AARON CRICKENBERGER：这是一个持续改进的过程。所以它远未完成，老实说它需要大量的沟通，需要把同一件事反复对同一批人或不同的人讲，这在涉及沟通和流程变更的事情上很常见。但总的来说，大家大体上都接受。

不过有一点困惑：门槛会设多高，我们会多严格、多死板地执行这些标准。我觉得这正是我们有空间去迭代和改进的地方。但我们已经集体达成一致：是的，我们确实喜欢把一个增强的全部信息放在同一个地方，对吧？

以前世界的运作方式是：我们到处丢 Google Docs，那些是设计提案，然后我们在上面评论一堆；最终它们被转成 markdown 文件，进到 community 仓库里。

然后我们还有一堆关联的 issue 在讨论它。然后可能有人再开一个 issue，叫做 umbrella issue。然后一堆评论又往那儿放。然后 PR 里还有大量讨论。我刚才一口气数了七个不同的地方。

所以 KEP 的核心，是把关于某个增强的设计、实现和理由的所有讨论聚焦到一个地方。我认为在这一点上我们完全达成了共识。我们有改进空间吗？绝对有。人参与其中，过程就是乱的。我们肯定能找到把它自动化得更好、结构组织得更好的地方。我期待看到这些改进发生。

你知道，我觉得另一件大事是：很多 KEP 混杂在三个不同的 SIG 之间。一个是 SIG architecture，他们对这些有技术愿景。一个是 SIG PM——你随便挑一个 P：product、project、process、program——那些更擅长把事情推着往前走的人。然后是 SIG release，他们只想搞清楚：这次发布里要落什么、为什么、怎么落、为什么重要？把这三个 SIG 的职责收拢到正确的地方，也就是 SIG PM，我认为真的会帮我们在未来正确迭代。

**CRAIG BOX：这个版本的另一项变化是没有 code slush 了。[什么是 code slush，为什么我们现在不再有了？](https://github.com/kubernetes/sig-release/issues/269)**

AARON CRICKENBERGER：这问题很好。过去几个月、几个季度、几年里，有十来个人问过我这个。随你挑。所以我最后决定：如果没人知道 code slush 是什么，我们为什么还要有它？

**CRAIG BOX：它像是一次解冻了的冻结，但可能加了糖？**

AARON CRICKENBERGER：［笑］code slush 是关于——我们想在代码冻结之前放慢变更速度。就把代码冻结当作一个大截止线，冻结之后什么都不会发生。

虽然我很想假设并向往一个开发者效率超高、早早开始改动、做完就完事的世界，但今天，我恰好生活在一个开发者被截止日期驱动的世界。他们会分心，还有别的事在发生。然后突然，他们意识到前面有代码冻结。

那个他们过去两个月一直在想着要实现的美妙特性，现在得在两周内做完。于是突然之间，各种各样的代码飞快地涌进来。好，这很棒，我喜欢赋予人们生产力。

但我们不想看到的是：有人决定落一个巨大的特性或增强，把所有东西都改掉；或者他们决定重构整个世界。如果他们真这么干，就会因为合并冲突和 rebase 让别人日子很难过。又或者，我们已经习惯了的那些测试信号完全变了样。

所以 code slush 是为了提醒人们：嘿，别当混蛋，稍微负点责，请不要在最后一刻落什么超级大的东西。但我们执行它的方式是：确保你的 PR 有 milestone，确保它有 priority critical/urgent。更早的时候是：确保有一个叫 status approved for milestone 的 label。

我们当时想，这些东西到底是什么意思？人们变得痴迷于各种 label、milestone 和流程，却从来没真正去关注为什么我们要请大家注意代码冻结即将到来。

**ADAM GLICK：为了流程而流程，这些东西会层层堆叠起来。你提到这个版本里还有其它一些东西。要不要聊聊其中的一些？**

AARON CRICKENBERGER：当然。我认为另外两个别人会觉得兴奋的稳定特性是 [readiness gates](https://github.com/kubernetes/enhancements/blob/master/keps/sig-network/0007-pod-ready%2B%2B.md) 和 [Pod priority and preemption](https://github.com/kubernetes/enhancements/blob/master/keps/sig-scheduling/20190131-pod-priority-preemption.md)。今天 Pod 有存活（liveness）和就绪（readiness）的概念。一个活的 Pod 里面有应用在跑，但它可能还没准备好做任何事。所以当 Pod 处于就绪状态，意味着它准备好接收流量了。

所以如果你在考虑一个到处横向扩容的大应用，你会希望确保 Pod 只在确实准备好时才处理流量。但在 1.14 之前，你能验证这一点的方式只有 TCP probe、HTTP probe 或 exec probe：要么确认容器里的端口是开着的，要么在容器里跑个命令看它说什么。

然后你当然可以在那里做相当多的定制，但那要求你把所有这些信息都放进 Pod 里。而对某些集群运维者来说，在 Pod 可以就绪之前表达一些更上层的关切，可能非常有用。比如——我不知道——确保这个 Pod 已经在某个其它系统里注册过，确认它被授权提供流量，或者类似的事情。Pod readiness gates 让这类能力成为可能：透明地扩展你用来判断 Pod 是否可接收流量的条件。我们相信这会让正在管理应用和服务的人能做出更精细的编排和部署机制。

我觉得 Pod priority and preemption 会让那些喜欢超卖（oversubscribe）Kubernetes 集群的用户感兴趣。不再假设所有东西大小一样、优先级一样、先到的 Pod 赢，你现在可以说某些 Pod 比其它 Pod 更重要。它们会先于其它 Pod 被调度，甚至可能把其它 Pod 踢出去，为真正重要的 Pod 腾地方。

你可以这样理解：如果你有一些必须跑在集群上的极重要的 agent 或 daemon，它们应该永远在。现在你可以把它们描述成高优先级，确保它们始终在场，并且始终先于其它任何东西被调度。

**ADAM GLICK：还有其它处于 alpha 或 beta、你一直关注的新特性吗？**

AARON CRICKENBERGER：有。我觉得在 beta 这一侧，我感兴趣的很多东西——如果回到我关于成熟度、稳定性和定义 Kubernetes 内核的主题——我认为存储 SIG 一直做得非常出色。他们一个季度接一个季度地持续交付存储方面新的、渐进的增强，如今主要通过 CSI（Container Storage Interface）项目，这很棒。它让你能插入任意存储功能。

这次他们有不少相关的东西进了 beta，比如拓扑（topology）支持。这样你就能更准确地表达你的 CSI 卷需要相对于应用存在于何处、如何存在。块存储（block storage）支持是我听到不少人要的，还有定义[持久化本地卷](https://github.com/kubernetes/enhancements/blob/master/keps/sig-storage/20190124-local-persistent-volumes.md)的能力。

假设你在一个节点上跑一个 Pod，你想确保它直接写节点的本地卷。这样性能可能非常高。行，给它一个 emptydir，也没问题。

但如果你销毁这个 Pod，Pod 写下的所有数据就丢了。所以我又回到那个例子：也许它是一个 agent，往磁盘写一堆有用的有状态信息。你会希望这个 agent 能消失、有别的东西替代它，而它还能从磁盘上取回所有那些信息。本地持久卷让你做到这一点，而且是你已经习惯的方式——就像指定云厂商给你的持久卷那样。

因为我确实联合创立了 Testing SIG，我想我必须提一个我喜欢的测试相关特性。它很小很傻，但一直让我不爽：你想下载测试时，下载的是超过 1GB 的东西。早年 Kubernetes 的 client 和 server 相关产物也是这么干的。后来我们把它拆开了——你只需要下载对你自己平台有意义的二进制。

比如说我在 MacBook 上开发 Kubernetes，我多半不需要下载 Linux 测试二进制、Windows 测试二进制、ARM64 测试二进制，或者 s390x 测试二进制。我提过 Kubernetes 支持很多不同架构吧？

**CRAIG BOX：我到今天才注意到 s390 是被支持的平台。**

AARON CRICKENBERGER：我们确实会为它构建二进制。我不确定我们是否真的见过一个跑在 s390 上、通过认证的一致性 Kubernetes，但它肯定是 Kubernetes 构建目标之一。

不必为了跑几个测试就下载 1GB 以上的二进制，这太好了。我喜欢生活在一个不必从零构建测试的世界里。能不能让我直接跑一个包含所有测试的程序？也许我可以用它来对我的集群做浸泡测试或健全性测试，确认一切正常。只下载我需要的东西，特别好。

**CRAIG BOX：你在说 Kubernetes 有一个内核、以及版本发布与稳定性的想法。如果你回想也许十年前甚至更早的 Linux 发行版，我们不再那么在意内核的版本号发布，但在意的是一次 Red Hat 发布里有没有新特性。你觉得 Kubernetes 现在正走向那个状态吗？**

AARON CRICKENBERGER：我认为那是很多人非常希望看到 Kubernetes 走向的一种模式。我不确定那是不是我们会采用的模式，但我认为这是一个持续进行的讨论。你知道，我们成立了一个叫 [WG LTS](https://github.com/kubernetes/community/tree/master/wg-lts) 的工作组。我喜欢用它的长名字：WG「to LTS, or not to LTS」（要不要 LTS）。LTS 到底是什么意思？我们想发布和支持的是什么？

因为我认为，当人们想到发行版时，他们确实会自然地被某些发布节奏更快的发行版吸引，而另一些节奏更慢。对于那些想待在一个永远不变的软件上的人来说，这很好。但我们这些大规模运行软件的人发现，你其实无法阻止变化发生。你的基础设施、你的环境、你的软件中总有一些部分不在你控制之下。

所以我们能做的一切，去实现我喜欢称之为「动态稳定性」的东西，可能对所有人都有好处。把变更成本尽可能压低，把变更和升级的痛苦尽可能压低，并接受一切永远都在变。

所以，是的。也许那就是 Linux 所在的位置：内核永远在变，你可以选择在意或不在意；你可以选一个紧跟 Linux 内核的发行版，也可以选升级节奏稍长的。但我认为关键在于让这两种选项都成立。因为如果我们试图生活在一个只有发行版、没有其它东西的世界里，长期看实际上会伤害所有人，也许会让我们背离所有这些云原生的理念——把变化当作常量来接受。

**ADAM GLICK：我们不能不聊胡子就放你走。什么是 SIG Beard，它对你成为 1.14 发布负责人有多关键？**

AARON CRICKENBERGER：我觉得现在所有 release lead 都必须成为 SIG Beard 成员了。SIG Beard 的出现是因为有一天我意识到自己变懒了，然后我就有了这把巨大而壮观的胡子。在 KubeCon 西雅图，Brendan Burns 在台上、在几千名观众面前夸我的胡子，那真的很让人受宠若惊。我没法告诉你那是什么感觉。

但严肃地说，好吧：我是个男的，我留胡子。科技行业有很多男的，很多男的留胡子。这绝不是一种排他、或者标榜什么的方式。只是我注意到，当我在镜头前时，有时胡子比脸还多。那是怎么回事？

而且公司里有人开始管我叫「The Beard」。原来他们读过 Neal Stephenson 的《[Cryptonomicon](https://en.wikipedia.org/wiki/Cryptonomicon)》，不知道你熟不熟悉那本书。

**ADAM GLICK：那是本好书。**

AARON CRICKENBERGER：是的。书里讲到你有 the beard，也有 the suit。suit 是负责把所有话讲完的人，beard 是负责把所有路走完的人。我猜我因为走了很多路、出现在很多地方而有了点名声。所以我想，那就拥抱它吧。

我到 Google 第一天上班，想找写着哪个工位是我的名牌，结果我的名牌是 SIG Beard。我不知道是谁干的，但我想：行，就这么玩。从那以后我就自称「Aaron of SIG Beard」。

所以对我来说，胡子与其说是脸上的胡子，不如说是心里的胡子——欢迎他人、有趣、拥抱这个社区所有了不起的地方，并鼓励别人也这么做。从这个角度看，我希望更多人成为 SIG Beard 的成员。我正在想办法让这件事发生。是的，这很棒。

---

*[Aaron Crickenberger](http://twitter.com/spiffxp) 是 [Google Cloud](https://cloud.google.com/) 的资深测试工程师。他联合创立了 Kubernetes Testing SIG，参与了自 1.4 版本以来的每一次 Kubernetes 发布，自 2017 年 [Kubernetes steering committee](https://github.com/kubernetes/steering) 成立起就在其中任职，最近担任 Kubernetes 1.14 的 release lead。*

你可以在 Twitter 上通过 [@kubernetespod](https://twitter.com/KubernetesPod) 找到 [Kubernetes Podcast from Google](http://www.kubernetespodcast.com/)，也可以[订阅](https://kubernetespodcast.com/subscribe/)，这样就不会错过任何一集。欢迎在 KubeCon EU 来找我们打招呼！

> 💡 **译注**：KEP（Kubernetes Enhancement Proposal）之所以在 1.14 变成硬性要求，真正的原因不是「流程更规范」，而是**决策的可追溯性**。在 KEP 之前，一个增强的设计动机分散在 Google Docs、community 仓库的 markdown、umbrella issue 和 PR 评论里，而这些地方大多不可检索、会随链接腐烂。把设计理由固化成一个随代码一起版本化的文档，才让「三年后的人想知道这个字段为什么长这样」有地方可查——这也是 Windows 容器支持这种横跨多年的工作能收敛的前提。

## 总结

- **稳定性是长期工程的结果，不是一次发布的口号。** 1.14 的 stable 数量之所以创纪录，是因为 2017 年就定下的「加固内核」方向终于开始产出，Windows 容器 GA 就是最典型的一例。
- **流程的价值在沟通，不在检查项本身。** KEP 解决的是「讨论散落七处」，code slush 的失败则是把「提醒冻结临近」退化成了 label 校验——同一个流程目标，两种执行方式的结局完全相反。
- **release lead 是一个「少做事」的岗位。** 职责边界是听建议、促成共识、在没有共识时拍板，以及持续沟通；亲自下场修东西反而会破坏团队判断。
- **适用边界：** 文中的继任机制依赖 shadow 培养和组织记忆，团队规模在 13–50 人之间；小项目照搬「设一位 release lead 什么都不做」通常行不通。
- **容易踩的坑：** 把 readiness gates 当成就绪探针的替代品——它是扩展就绪条件的机制，探针仍然要写；把 preemption 当成容量规划手段——被抢占的 Pod 是真的会被杀掉重建。
- **一句话：** 1.14 的意义在于 Kubernetes 开始像基础设施那样演进——变的是流程与成熟度，不是又一个 headline 特性。
