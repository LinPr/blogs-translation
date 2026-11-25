# 音乐与数学：Kubernetes 1.17 发布访谈

> 原文标题：Music and math: the Kubernetes 1.17 release interview
> 原文链接：https://kubernetes.io/blog/2020/07/27/music-and-math-the-kubernetes-1.17-release-interview/
> 发布日期：2020-07-27
> 原文作者：Adam Glick (Google)

---

## 核心要点

- 1.17 最受关注的变化是 IPv4/IPv6 双栈支持进入 alpha，从提出到落地约花了一年半；它让 Pod 与 Node 都能同时持有双栈地址。
- 双栈的设计动机不是「新协议更好」，而是避免用户在早期架构选型上做出很快过时的决定，让基础设施的地址规划更有弹性。
- 这个版本起点有 42 项增强提案，最终只落地了大约一半；主因是 reviewer 带宽不足，而非技术不可行。
- 第四季度发布天然更短（要赶在年末假期前收尾），且与 KubeCon 撞期，看代码的人可能在会场——这也是侧车容器（sidecar containers）再次错过的原因。
- Q4 版本正在被有意变成「稳定性版本」：1.17 有 4 项增强进入 beta、其余多数进入 stable，几乎没有新的 alpha 特性。
- Kubernetes SIG Release 的 shadow 计划是新人的正规入口：跟完一个发布周期即可获得担任该角色 lead 的资格。

## 导读

这是 Kubernetes 博客与 Kubernetes Podcast 合作的传统栏目：每个版本发布后，采访该版本的 release lead。这一次的主角是 Guinevere Saenger，她的第一份职业是合作钢琴家（collaborative pianist），后来转行写代码，再一路成为 1.17 的 release team lead。访谈从她的转行经历讲起，进入 GitHub 的 Kubernetes 迁移、一次误删 namespace 的实战、双栈为什么拖了一年半、为什么这个版本只交付了一半的提案，最后落在「一个外部贡献者该怎么开始」这个具体问题上。读完你会理解 release lead 这个角色真正在管什么，以及一个 Kubernetes 版本为什么总是会「做得比计划的少」。

---

每当 Kubernetes 的发布列车停靠一站，我们都喜欢请该版本的 release lead 花点时间回顾一下自己的经历。形式就是在我与 [Craig Box](https://twitter.com/craigbox) 共同主持的每周节目 [Kubernetes Podcast from Google](https://kubernetespodcast.com/) 上做一次访谈。如果你不熟悉这个节目：我们每周会梳理云原生生态的新动态，并与来自更广泛 Kubernetes 社区的一位有趣嘉宾进行深入对谈。

在 1.17 于 12 月发布时，我们[采访了 release team lead Guinevere Saenger](https://kubernetespodcast.com/episode/083-kubernetes-1.17/)。此前我们已经在 Kubernetes 博客上[分享](https://kubernetes.io/blog/2018/07/16/how-the-sausage-is-made-the-kubernetes-1.11-release-interview-from-the-kubernetes-podcast/)过[往期](https://kubernetes.io/blog/2019/05/13/cat-shirts-and-groundhog-day-the-kubernetes-1.14-release-interview/)访谈的[文字稿](https://kubernetes.io/blog/2019/12/06/when-youre-in-the-release-team-youre-family-the-kubernetes-1.16-release-interview/)，今天很高兴再分享一篇。

下周我们会带来 Kubernetes 1.18 的故事，为下个月 1.19 的发布做准备。在你常用的播客客户端里[订阅我们的节目](https://kubernetespodcast.com/subscribe/)，就不会错过那次对谈！

---

**ADAM GLICK：对一个做软件工程师的人来说，你的背景不太传统。能讲讲这个背景吗？**

GUINEVERE SAENGER：我的第一份职业是[合作钢琴家](https://en.wikipedia.org/wiki/Collaborative_piano)，这是「钢琴伴奏」的学术说法。我是受过古典训练的钢琴演奏者，大部分时间在台上为别人伴奏，让他们听起来很棒。

**ADAM GLICK：那算是钢琴版的结对编程吗？**

GUINEVERE SAENGER：以前没人这样对我说过，但我脑子里现在有一堆东西开始对上了。我觉得这个说法真的很妙。

**ADAM GLICK：这个背景很有意思，我自己也有音乐背景。是什么让你决定进入软件开发？**

GUINEVERE SAENGER：我当时的处境需要一份更稳定的收入，而教音乐、接各种演出机会已经完全撑不住了。我发现自己干得极其辛苦，却拿不出什么成果。我有很多做软件工程师的朋友。我住在西雅图——住在西雅图，这种事多少会发生在你身上，你总会以某种方式认识一堆软件工程师。

我遇到的那些人都非常好，他们说，嘿，我很乐意教你怎么用 Python 编程。于是我做了一段时间，然后听说了 [Ada Developers Academy](https://adadevelopersacademy.org/) 这个项目。那是一门为期一年的编程学校，面向希望在科技行业开启第二职业的女性和非二元性别者。于是我申请了。

**CRAIG BOX：能讲讲这个项目吗？**

GUINEVERE SAENGER：首先，它的选拔极其严格。它在西雅图非常热门，口碑也相当好。我申请了三次才进得去。他们一年招两个班，所以我等了一段时间才收到那封「恭喜你，我们很高兴欢迎你加入第 6 期」的回信。我觉得 Ada Developers Academy 与其他培训班式编程项目不同的地方有三点。最重要的一个是：如果你被录取，你不付学费——整个项目由企业赞助方出资。

**CRAIG BOX：明白了。**

GUINEVERE SAENGER：另一件真正说服我的事是：11 个月的项目里有 5 个月是行业实习，这意味着你既能拿到实践经验、获得指导，项目结束时还可能有工作机会。

**CRAIG BOX：那很像滑铁卢大学学位的浓缩版，他们就是带 co-op 学期的。**

GUINEVERE SAENGER：有意思，我之前不知道。

**CRAIG BOX：我在滑铁卢住过一阵，认识很多读那种项目的人。那你觉得，经历这种浓缩的计算机科学教育过程，优势是什么？**

GUINEVERE SAENGER：我不确定「浓缩」本身算是优势。我觉得它是一种必需。人们必须辞掉工作来做这个项目，它不是那种上夜校的东西。

**CRAIG BOX：对。**

GUINEVERE SAENGER：而且实习的时候，那基本就是一份全职工作。Ada 真正做得非常好的一点，是给我们与职场直接相关的实践经验。我们学了怎么用 Git，学了怎么用 [Rails](https://rubyonrails.org/) 设计网站，也学了怎么协作、怎么结对编程。我们每周做一次回顾（retrospective），算是温和地接触了真实职场的工作流程。再加上实习，整体体验更偏向「实际工作场景」，更少学术味。

等你读完，你不需要重新学习怎么在职场关系里做一个成年人。你带着一整套既有技能过来。Ada 的毕业生里有做过竞选律师的、有兽医、有保姆、有厨师，各种各样的人。结果这些技能往往能迁移，而且确实重要。

**ADAM GLICK：以你的音乐背景，你觉得它能给软件开发带来什么，而标准的软件工程训练里可能缺什么？**

GUINEVERE SAENGER：当我告诉别人我以前是音乐家时，人们往往立刻就把点连起来了。当然，我仍然认为自己是音乐家，因为人其实永远不会不再是音乐家。但他们会说，「哦对，音乐和数学」，那是同一类大脑。这话很有道理，我觉得其中确实有些真东西。当你学一首曲子时，你必须开始极快地、几乎是靠直觉地识别模式。

我认为这正是能迁移到编程的核心技能——识别模式，找到行得通的东西，找到行不通的东西。而对我来说，尤其是作为合作钢琴家，还有与人沟通：弄清人们真正想要什么、事情要往哪走、在我们写下第一行代码之前如何判断我们想去的总体方向。

**CRAIG BOX：以你在 Ada 或其他地方的经验，你有没有在别的背景的人身上识别出某些模式，让你会建议说「你音乐很强，所以也许可以考虑上一门计算机科学的课」？**

GUINEVERE SAENGER：总的来说，我认为写代码终究只是给计算机一组指令。而我们在日常生活里一直在做这件事：我们给孩子指令，给学生指令；我们做数学、写教材；当你作为律师上法庭时，你是在给一屋子人下指令。

其实 Ada Developers Academy 的入学考试以前会放 [LSAT](https://en.wikipedia.org/wiki/Law_School_Admission_Test) 的题目，看你是不是够格加入项目。我申请的时候他们已经改了，但我觉得曾经有过这么一段。所以总的来说，我认为软件工程比我们愿意承认的要多样得多，你有非常多的方式可以把所谓「别的技能」用上，并纳入软件工程这把伞下。

**CRAIG BOX：我确实觉得编程本质上一半是艺术、一半是科学。创造性是有用武之地的。解决问题最高效的办法或许只有一个，但你可以选择用许多不同的方式来表达你是怎么把它编译到那一步的。**

GUINEVERE SAENGER：是啊，这肯定是对的。我想有一个办法可以证明：如果你在工作中写代码，和别人一起做某个项目，你大概能看出哪个同事写了哪个包——仅凭它的写法、它的文档、它的风格，或其中任何一项。我真的认为人的性格会透出来。

**ADAM GLICK：是什么让你对 Kubernetes 和开源产生兴趣的？**

GUINEVERE SAENGER：诚实的答案是：什么都谈不上。回到我的编程学校——记得我培训期间必须做五个月实习——实习的安排方式是，项目的赞助公司根据它们对某一期学生的赞助额度分到实习生。

所以当时三星和 SDS 提出接收两名实习生、为期五个月，加入他们的 [Cloud Native Computing 团队](https://samsung-cnct.github.io/)，以此作为实习经历。于是我从一个 Ruby on Rails 全栈 Web 开发训练营出来，到了实习岗位，他们说：「欢迎来到 Kubernetes，试着起一个集群吧。」我说：「Kuber 什么？」

**CRAIG BOX：我们偶尔都会这么说。**

**ADAM GLICK：火线试炼，哇。**

GUINEVERE SAENGER：我得说，那整个团队都非常棒、合作起来很愉快、帮了我非常多。我会永远感激在那个环境里得到的帮助和支持。那是一个很好的学习场所。

**CRAIG BOX：你现在在 GitHub 做 Kubernetes 基础设施。显然 GitHub 早于 Kubernetes 存在，所以中间发生过一次迁移。能讲讲 GitHub 迁移到 Kubernetes 的过程吗？**

GUINEVERE SAENGER：先声明一下——迁移到 Kubernetes 的时候我并不在 GitHub。不过据我所知，当时做出了迁移到 Kubernetes 的决定，大家决定：对，我们要试 Kubernetes，我们要用 Kubernetes。剩下的决定基本只有一个：我们应该把哪个应用先搬到 Kubernetes？

**CRAIG BOX：我以为 GitHub 是用 Rails 写的，那就只有一个应用。**

GUINEVERE SAENGER：[笑] 我们地表之下还有一大堆配套系统。

**CRAIG BOX：我相信。**

GUINEVERE SAENGER：但没错，GitHub 是用 Rails 写的，现在仍然是用 Rails 写的。而大部分配套系统目前跑在 Kubernetes 上。我们也还有不少东西目前不在 Kubernetes 上跑，主要是 GitHub Enterprise 相关的东西。这方面我了解得少一些，因为我所在的平台团队是帮别人使用 Kubernetes 基础设施的。回到你的问题：当时的领导层决定，把 Rails 写的 GitHub 网站作为第一个迁到 Kubernetes 的项目是个好主意。

**ADAM GLICK：赌注很高！**

GUINEVERE SAENGER：原因是他们判断，如果不从大的开始，那这事儿永远都不会迁过去，真的不会发生。所以他们决定全力投入，而且成功了——我想这里的教训大概是：尽早投入，大举投入。

**CRAIG BOX：从公司这次迁移里，你还学到了别的、可能适用于其他正打算把公司从传统基础设施迁到 Kubernetes 的团队的经验吗？**

GUINEVERE SAENGER：我不确定这算不算一条「经验」，不过我最近在值班（on support），结果因为一些无法预见的情况加上人为失误的叠加，我们某个 Kubernetes 集群上的一批 namespace 被删掉了。

**ADAM GLICK：天哪。**

GUINEVERE SAENGER：这里我要说明，它本不该影响任何客户。但总而言之，我们几个人花了几个小时，几乎完全从这个事件中恢复了过来。我觉得如果没有 Kubernetes，这是不可能的。

**CRAIG BOX：一般来说，删掉那样的东西是相当灾难性的。我们见过不少厂商因为别人干了类似的事而遭遇大规模故障，这也是 Twitter 上总会出现 [#hugops](https://twitter.com/hashtag/hugops) 的原因。**

GUINEVERE SAENGER：确实有人给我发了 #hugops，这真的发生了。但总的来说，这样一件事是一次有意思的压力测试，它某种程度上证明了它远没有最坏情况那么灾难性。

**CRAIG BOX：GitHub [运行自己的数据中心](https://githubengineering.com/githubs-metal-cloud/)。Kubernetes 主要是为跑在云上而构建的，但很多人确实选择在自己的裸金属上跑。你怎么管理集群和所运行机器的供应？**

GUINEVERE SAENGER：我刚入职时，onboarding 项目就是下线一个旧集群，确保所有流量都转移到能继续运行的地方，然后供给一个新集群，再把网站流量搬到新集群上。那是个非常刺激的入职项目。当时我们用 Puppet 供给裸金属机器。我们现在某种程度上还在这么做，但我相信现在管理计算资源的团队实际上在裸金属和 Kubernetes 节点之间插入了一层虚拟机。

再说一次，我并不是那个决策的内在参与者，但我的理解是，它让整体上的可靠性和可复现性更高。我们遇到过一些有意思的硬件依赖问题，而虚拟机基本上避开了它们。

**CRAIG BOX：你跟 Kubernetes 打交道已经几年了。你是怎么进入发布流程的？**

GUINEVERE SAENGER：我最初进入这个项目时，是从[贡献者体验特别兴趣小组](https://github.com/kubernetes/community/tree/master/sig-contributor-experience#readme)开始的，主要因为我当时的一位同事 Aaron Crickenberger 是 Kubernetes 社区的重要人物。现在仍然是。

**CRAIG BOX：我们[请过他上节目](https://kubernetespodcast.com/episode/046-kubernetes-1.14/)，就是做这类发布访谈！**

GUINEVERE SAENGER：确实如此！所以 Aaron 和我的交情其实可以追溯到三星 SDS 时期。总之，Aaron 建议我应该为 Kubernetes 项目写点贡献，我说，我？他说，当然了，你要[在 KubeCon 演讲](https://www.youtube.com/watch?v=TkCDUFR6xqw)，那你大概应该先从一个 PR 之类的东西开始。于是我试了，结果真的非常非常难。我在[一个公开的 GitHub issue](https://github.com/kubernetes/community/issues/141) 里抱怨了这件事，然后大家说：是啊，我们知道这很难，你愿意帮忙改进吗？

于是我开始深度参与[新贡献者的入门流程](https://github.com/kubernetes/community/tree/master/contributors/guide)，并取得了一些成果，算是能在一个像 Kubernetes 这样庞大而多样的项目里站住脚。从那以后，我开始和人交谈、结识人。Kubernetes 社区最棒的地方是，可用的指导（mentorship）多到分不完。

**ADAM GLICK：对。**

GUINEVERE SAENGER：有非常多友善的人愿意帮忙。当我和别人聊起这件事时，场面挺有意思。他们问，你说的「同事」是什么意思？我说，嗯，他其实是一位同行，他真的在另一家公司工作。

**CRAIG BOX：他算是官方意义上的竞争对手。**

GUINEVERE SAENGER：是的。

**CRAIG BOX：但我们是朋友。**

GUINEVERE SAENGER：但在我不知道怎么给自己的坏掉的 PR 打 git patch 的时候，他完全帮了我。所以事情就是这样。最终，有人建议我开始跟进发布流程，并 shadow 某个人在其 release team 角色上的工作。当时那个人是 Tim Pepper，他是 bug triage lead，我就 shadow 了他的角色。

**CRAIG BOX：又一位上过访谈专列的[播客嘉宾](https://kubernetespodcast.com/episode/010-kubernetes-1.11/)。**

GUINEVERE SAENGER：这个模式在我解释完 release team 的 shadow 流程之后，大概会更容易理解。

**ADAM GLICK：好，那我们转到 Kubernetes 发布和发布流程。首先，1.17 这个版本有什么新东西？**

GUINEVERE SAENGER：新东西非常少。我最兴奋的一个是我们把 [IPv4 与 IPv6 双栈](https://github.com/kubernetes/enhancements/issues/563)支持推进到了 alpha。那是最重大的变化，我想它已经酝酿了一年半。所以这是该特性的第一个版本，我对此超级兴奋。

**CRAIG BOX：对那些被承诺了很多年 IPv6、却始终没真正见到的人来说，这意味着什么？**

**ADAM GLICK：最重要的是，我们为什么跳过了 IPv5 支持？**

GUINEVERE SAENGER：我不知道！

**CRAIG BOX：技术解释请见[这期播客的附录](https://softwareengineering.stackexchange.com/questions/185380/ipv4-to-ipv6-where-is-ipv5)。**

GUINEVERE SAENGER：拥有双栈配置显然能让人拥有灵活得多的基础设施，不必太担心做出很快会过时或过于复杂的选择。这基本上意味着 Pod 可以拥有双栈地址，Node 也可以拥有双栈地址。而这基本上让通信容易了很多。

> 💡 **译注**：为什么双栈要花一年半？因为它不是「多分配一个地址」这么简单：kubelet 要把两个地址都报给 API server，CNI 插件要能同时分配两族地址，Service 的 ClusterIP 要支持双栈并保证 `spec.ipFamilies` 的顺序语义，kube-proxy 要同时编程两套转发规则，DNS 要按族返回不同的 A/AAAA 记录。任何一环没对齐，就会出现「Pod 有 IPv6 但连不上」这类最难排查的问题——所以它先以 alpha 落地，而不是一上来就默认开启。

**CRAIG BOX：那些没能进入这个版本的特性呢？我们在 [1.16 访谈](https://kubernetespodcast.com/episode/072-kubernetes-1.16/)里和 Lachie 聊过，他提到了[侧车容器（sidecar containers）](https://github.com/kubernetes/enhancements/blob/master/keps/sig-apps/sidecarcontainers.md)。很遗憾它们没能进那个版本。而我看它们这次也没进。**

GUINEVERE SAENGER：确实没进，而且我们目前正在做一件努力：追踪那些跨越多个版本反复未能落地的特性。

作为社区，我们需要每个人的帮助。人们想要很多特性，同时也有很多清理工作需要完成。我们在之前的 KubeCon 上反复谈过维护者倦怠、reviewer 倦怠的问题，也谈过很难为自己的贡献找到 review——尤其当你不是社区里的资深成员时。已经非常清楚的是，这是整个社区都需要改进的地方。

所以不幸的现实是，生活总会发生，人们会忙。这是一个开源项目，不是有公司强制 OKR 的东西。特别是在北美——其实世界各地也是如此——一年的第四季度有很多假期。那是年末，KubeCon 北美也在此期间举办。这让及时找到一位 reviewer、或者为你的增强提案争取到足够支持，往往变得很难。不幸的是，发布延期相当常见，而且到了这个阶段已经是可以预期的。我们一开始有 42 项增强，[最终落地的大约只有一半](https://docs.google.com/spreadsheets/d/1ebKGsYB1TmMnkx86bR2ZDOibm5KWWCs_UjV3Ys71WIs/edit#gid=0)。

**CRAIG BOX：我本来想问，第四季度全球大片地区都有假期，导致排期被压缩。你觉得 Q4 的发布整体上是不是比其他季度更小，即便不考虑它短了那么几周？**

GUINEVERE SAENGER：Q4 的发布必然更短，因为我们要赶在年末假期之前完成一年里的最后一个版本。发布常常处于 KubeCon 的压力之下——如果你参会，找 reviewer 甚至找时间干活都很难；即便你不参会，你的 reviewer 也可能在参会。

去年有人提出，把最后一个发布做成更偏向稳定性的版本，也就是不引入新的 alpha 特性。就这个版本而言，实践上其实相当接近这个说法。我们有 4 项特性晋级到 beta，大多数特性晋级到 stable。我希望以此为先例，改变我们的流程，从此让年度最后一个发布成为稳定性发布。时间线是合适的，过去的经验也符合这个模型。

**ADAM GLICK：在所有这些发布工作之外，还办了 KubeCon。你也参与了[贡献者峰会](https://github.com/kubernetes/community/tree/master/events/2019/11-contributor-summit)。峰会怎么样？**

GUINEVERE SAENGER：这是第一次有组织化的活动团队、有活动负责人、有手册和流程的贡献者峰会。我从多个人那里听说——这只是口口相传——那是他们最喜欢的贡献者峰会。

**CRAIG BOX：有人专门负责做帽子吗？[所有人都戴着水手帽](https://flickr.com/photos/143247548@N03/49093218951/)。**

GUINEVERE SAENGER：是的，整个活动团队都戴着印有自己 GitHub handle 的水手帽，相当棒。你也许能在贡献者峰会的一些照片里看到我戴着。那真的是峰会当天早上从箱子里翻出来的东西，谁都不知道。一开始我还有点怀疑，但我戴上、照了照镜子，然后想：对，没错，就是这个，我们都该戴。

**ADAM GLICK：把大家聚到贡献者峰会，对发布流程有帮助吗？**

GUINEVERE SAENGER：没有。恰恰相反，说真的。呃，这话说得太重了。

**ADAM GLICK：只是因为占用了时间吗？**

GUINEVERE SAENGER：那是完全不同的关注点。老实说，它有助于和我此前只在视频里打过交道的人当面结识。但我们确实不得不取消贡献者峰会当天的 release team 会议，因为开那个会没什么意义。我记得我们把它挪到了周二。

**CRAIG BOX：release team lead 这个角色被描述为「仆人式领导」（servant leadership）。你认为这个位置是主动的还是被动的？**

GUINEVERE SAENGER：老实说，我觉得那取决于谁是 release team lead，对吧？有些人非常警觉、会看趋势，试图在问题发生前就发现它。我倾向于属于那一派，但我也知道有时候事情是无法预测的。有时会有最后一刻的 bug，有时没有。如果真有最后一刻的 bug，你必须准备好扑上去。所以对我来说，我的做法是确保自己的优先级排好，同时也准备好后备人手，以防我无法到场。

**ADAM GLICK：对你来说，发布流程中最有意思的部分是什么？**

GUINEVERE SAENGER：一个人必须先在其他 release team 角色上服务过，才能成为 release team lead。对我来说，很有意思的是看到其他角色负责什么，那些我之前没有从内部看过的，比如 docs、CI signal。我曾经帮过一阵 CI signal，但我要特别感谢 CI signal lead Alena Varkockova，她能够有效而友善地与每个遇到测试损坏、测试失败的人沟通。她在让我们的测试全部跑起来这件事上非常高效。

所以看到这些真的很酷。而且，能看到团队更多的运作方式，对我来说很兴奋。另一个同样令人兴奋的事，当然是看到所有正在合入的变更和所有正在付出的努力。

**CRAIG BOX：1.18 的 release lead 刚刚公布，是 [Jorge Alarcon](https://twitter.com/alejandrox135)。你会在那个所谓的信封里给他留什么建议？**

GUINEVERE SAENGER：我希望 Jorge 真正盯紧一件事：确保每一个提交变更、为 1.18 带来增强提案的特别兴趣小组都跟得上时间线，并且响应及时。沟通往往是个问题。我前面也暗示过，有些增强仅仅因为 reviewer 带宽不足而滑掉了。

更充分地沟通时间线、给大家更多时间和空间来提交变更——或者至少通过提前预警看起来给了他们更多时间——会有帮助。当然，他的发布周期也会比我略长一些。这可能与 Q4 特有的挑战有关。总的来说，我会鼓励他多休息、更多地依赖他的 release shadows，并把工作切分得让每个人都有轮次、也都有休息。

**ADAM GLICK：如果有人听了你的经历后受到鼓舞，想参与 Kubernetes 的发布或贡献流程，你会给什么建议？**

GUINEVERE SAENGER：这是两个不同的问题。我先回答 Kubernetes 发布那个。在我看来，Kubernetes [SIG Release](https://github.com/kubernetes/sig-release/#readme) 有一套非常出色的新成员入门项目。我们有所谓的[Release Team Shadow Program](https://github.com/kubernetes/sig-release/blob/master/release-team/shadows.md)，还有 Release Engineering Shadow Program 或 Release Management Shadow Program。这些是 SIG Release 下的两个独立子项目，每个子项目都有一组角色，每个角色可以有两到四名 shadow——他们基本上是该角色团队的一部分，在做事的同时学习这个角色。

举个例子，如果我是 release team 的 bug triage lead，我可能有两三或四个人和我紧密协作处理 bug triage 任务。这些人就是我的 shadow。一旦他们作为 shadow 服务完一个发布周期，就有资格担任该角色的 lead。这个流程有申请表，大概会在一月上线。通常在所有 release lead 组建完成后、发布周期的第一周进行。

**CRAIG BOX：你觉得成为 release team 的一员，对 Kubernetes 项目整体而言是一个好的「首次贡献」吗？**

GUINEVERE SAENGER：这取决于你的目标，对吧？我认为是的。我相信对我个人来说，它极其有帮助，让我得以窥见这个项目里我完全不了解的角落，比如 API machinery、存储。审视那些我平时从不触碰的代码领域，真的很令人兴奋。

这取决于你想从中获得什么。总的来说，我认为做一名 release team shadow 是进入社区非常非常好的入口，因为它有一条铺好的贡献路径。你要做的只是出席会议，向你的 lead 提问——而 lead 有义务回答这些问题。

而且你也做真实的工作。你真的在帮忙，真的在贡献。如果你翻一翻仓库里的 issue 和 pull request，你会看到：「嗨，我叫某某，我正在为当前版本 shadow CI signal lead，你能帮我一下吗？」那是有价值的贡献，它把人介绍给其他人。然后人们会记住你的名字。他们看到你提的 pull request 时会想：哦对，我认识这个人，他靠谱。

---

*[Guinevere Saenger](https://twitter.com/guincodes) 是 GitHub 的软件工程师，曾担任 Kubernetes 1.17 release team lead。*

你可以在 Twitter 上通过 [@KubernetesPod](https://twitter.com/KubernetesPod) 找到 [Kubernetes Podcast from Google](http://www.kubernetespodcast.com/)，也可以[订阅](https://kubernetespodcast.com/subscribe/)，这样就不会错过任何一期。

---

## 总结

- **交付率是流程的体检指标**：42 项提案最终落地约一半，说明瓶颈不在「想法不够」，而在 reviewer 的时间。任何想推动特性的人，都该先问「谁会来 review 这份 KEP」。
- **双栈为什么难**：它同时牵动 kubelet、CNI、Service、kube-proxy 与 DNS 五处，任何一处不同步都会退化成难以诊断的连通性问题，所以必须先 alpha、后默认。
- **Q4 发布的问题有结构性原因**：年末假期叠加 KubeCon，看代码的人不在工位上；把它固化成「稳定性版本」是把这个约束从劣势转成规则。
- **shadow 机制解决的是知识留存**：每个角色可带二到四名 shadow，服务满一个周期即有资格接任 lead，这比「文档写得好」更能抵抗人员流动。
- **值班故事暴露了 Kubernetes 的真实价值**：误删一批 namespace 后几小时内近乎完全恢复，靠的不是某个组件，而是声明式模型让「期望状态」始终可以被重建。
- **一句话**：release lead 的工作不是写代码，而是让一群分布在世界各地、各自有本职工作的人，在同一张时间表上不掉队。
