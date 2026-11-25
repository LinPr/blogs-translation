# 欢迎 Bob Killen 出任 CNCF 新任高级技术项目经理

> 原文标题：Welcome Bob Killen, CNCF’s new Senior Technical Program Manager!
> 原文链接：https://www.cncf.io/blog/2024/07/23/welcome-bob-killen-cncfs-new-senior-technical-program-manager/
> 发布日期：2024-07-23

---

## 核心要点

- Bob Killen 于 2024 年 7 月加入 CNCF 任高级技术项目经理（Senior Technical Program Manager），重点是把经验带进**项目治理流程的改进**，以及想办法把终端用户和维护者拉到一起。
- 他的云原生履历从 2013 年密歇根大学医院自研 LXC 容器调度器开始，2016 年转入密歇根大学 ARC（Advanced Research Computing）后才真正大规模使用 Kubernetes。
- 2019 年底他接替 Paris Pittman 出任 SIG Contributor Experience 主席，紧接着遇上 COVID：全 K8s 组织的维护者活跃度下降 **15%**，主 Kubernetes 仓库下降 **24%**。
- 他自认最大的成就是「人的遗产」——带出来的 Kaslin 与 Nabarun 等人已成长为独当一面的负责人，其中 Nabarun 现在与他同列 Steering Committee。
- 他判断未来几年真正影响 K8s 通用使用模式的，是那些为 AI/ML 而做的工作：Kueue / Volcano 的调度扩展、DRA（Dynamic Resource Allocation），以及 Karmada 这类多集群调度能力。
- 他给新贡献者的四条建议可以浓缩为「有备而来」：先读贡献者指南、从你熟悉的领域切入、把 git 基础学会、提交 PR 后别立刻催 review。

## 导读

这是一篇 CNCF 官方的人物访谈，采访对象是 2024 年 7 月新加入 CNCF 的 Bob Killen——云原生社区里更常见的名字是「mrbobbytables」。访谈从他 2013 年在密歇根大学医院用 LXC 自研容器调度器讲起，一路经过 Mesos、Kubernetes、ARC 的研究自助平台、SIG Contributor Experience 主席、Kubernetes Steering，直到加入 Google OSPO 与 CNCF。中段他解释了为什么在这个时候选择 CNCF（核心词是「可持续」，以及他看到项目里大量未被兑现的价值），后段是对 AI/ML 负载、DRA、多集群调度的技术判断，末尾给新贡献者留了四条非常具体的建议。这个访谈的价值不在技术细节，而在它呈现了一个开源维护者如何理解「社区的健康」这件事。

---

我们想花一点时间欢迎并介绍（或者说重新介绍）Bob Killen——CNCF 新任高级技术项目经理！Bob 成为云原生社区的一员已有相当长时间，很多人大概通过他在 Kubernetes 和 SIG Contributor Experience 上的工作认识他。我们很高兴他把这些经验带到 CNCF，专注于改进项目治理流程，并找到更有吸引力的方式把终端用户和维护者聚到一起。

对于还不熟悉他的人，或者熟悉但想再听一遍的人，我们请 Bob 分享了他的故事，以及他对这个云原生社区新角色最期待什么。

### 能简单介绍一下你在 Kubernetes 以及更广阔领域的工作背景吗？

当然！不过呃……这故事有点长，哈哈。它始于 2013 年底，当时 Jeefy（Jeff Sica，也是现在的 CNCF 员工）和我用 LXC——某种意义上是 Docker 的前身——开发了我们自己的容器调度器，供密歇根大学医院自用。我们被它吸引的理由和今天大家一样：能轻松地把应用连同经过验证的技术栈一起打包发布，这对医疗和研究用途都**非常**合适。

Docker 出现了，我们很快转向它。然后没过多久，Mesos 和 Kubernetes 就开始起势。我们自建的那套容器编排系统跟这两者比起来相当原始，我们也准备好抛弃自研系统、换成其中之一了。

我们喜欢 Kubernetes，于是跳进 google-containers 的 IRC 频道开始试。**但**你能想象，早期的 Kubernetes 还不太适合生产使用。所以我们选了 Mesos，它对我们一直很好用，直到 2016 年我们俩都离开医院，去了 [ARC](https://arc.umich.edu/)——密歇根大学的高级研究计算部门。正是在那里，我们俩又**全力**扎回了 Kubernetes。

我们搭起并托管了好几个 K8s 集群，全部用于研究人员的自助服务。ARC 传统上是个大型 HPC 机构，但到了 2017 年，越来越多用户在要应用，或者要 Jupyter Notebook 之类的东西，而 K8s 非常适合这种需求。我们构建了一整套面向研究的自助平台，用户可以从目录里拉起各种研究应用。他们开心，我们也开心，我们还做了各种好玩的实验性东西——比如搭 science DMZ 用 eBPF 过滤 100 Gb 流量，或者在裸金属上跑 K8s 并把 InfiniBand 网卡直接挂到容器里，让它们能跑 MPI。我们也受到鼓励出去做演讲，更重要的是**教**别人这些东西。就是在这时我开始更多地参与 CNCF，我们说服 ARC 作为高等教育机构加入，同时也在努力让其他高校参与进来。

也是在这段时间，本地一个云原生 meetup 办了起来，第一次聚会上我们就知道找到了同类（*笑*）。Jorge Castro——又一位现在的 CNCF 员工——也在场，基本上是他把我们推过了那道坎：从消费 Kubernetes 的参与型用户，变成真正深度参与上游……然后事情就一路发展下去了。

我还记得参加 KubeCon North America 2017，Jorge 硬把我拉到 Kubernetes Contributor Summit。我当时觉得自己不该在那儿，因为我还不是 org member，但他几乎是把一件贡献者 T 恤直接塞给我，开始给我介绍人——Paris Pittman、Josh Berkus、Aaron Crickenberger、Tim Hockin、Paul Morie，还有一大串其他人。

没过多久我就开始在 SIG Contributor Experience 里定期贡献，越来越深入地参与 K8s 和更大的生态。因为 Jeff 和我都重压在研究一侧，我们最终和 CERN 的 Ricardo Rocha 聊上，还跑去那里讨论我们能做什么来推动这个领域，把 High Throughput Computing（HTC）和批处理带进云原生世界。大约同一时期，我帮忙发起了 [CNCF Research User Group](https://github.com/cncf/research-user-group) 来处理这些同样的议题。

快进到 2019 年底，在好几个版本发布和贡献者峰会之后，Paris 提名我接替她担任 ContribEx 的主席。我既紧张又受宠若惊，愉快地接受了……**但是**……没想到自己一上来就是困难模式，COVID 就在眼前。Jorge 站出来做联合主席帮忙，但天哪，那还是很难。我手上其实有一些那时的统计数据，在 [2021 年 KubeCon EU 的主题演讲](https://mrbobbytabl.es/talk/2021/05/keynote-shaping-kubernetes-community-culture/)里分享过：COVID 导致所有 K8s 组织的维护者活跃度下降 15%，主 Kubernetes 仓库下降 24%。

COVID 时期是一团模糊——感觉既极长又极短。我被选进 Kubernetes Steering，加入 Google 的 OSPO 做高级 OSS 项目经理，也从兼职的业余贡献者转成了真正靠做 OSS 拿工资。这算是梦想了吧？我得以在 K8s 之外的**很多**项目上工作，帮它们构建策略。那既很棒也很有压力。

在这一切过程中，我帮 K8s 处理了几个大挑战，比如 [dockershim](https://kubernetes.io/blog/2022/02/17/dockershim-faq/)、上线 [kubernetes.dev](https://www.kubernetes.dev/)，以及[镜像仓库重定向](https://kubernetes.io/blog/2023/03/10/image-registry-redirect/)。也推动了几项旨在让项目更可持续的治理变更。还有很多别的，但就「事件」而言这些大概是大头。**不过**，我最自豪的是我帮助指导过的人，他们如今已经成长为自己的领导者。

[Kaslin](https://github.com/kaslin) 和 [Nabarun](https://github.com/palnabarun) 都参加了我们的 ContribEx leads 导师小组——这个小组的目的本质上就是培养我们的接班人（Chairs 与 Tech Leads），我很自豪地说他们俩都成了出色的领导者。

现在到了这一步，他们俩都是成功的负责人，而我和 Nabarun 一起在 Steering 任职。我觉得那才是真正的遗产 🙂 人的遗产才是我引以为豪的东西。

所以……呃，抱歉这段比我想的长了很多——但这差不多就是我走到今天这一步的 TL;DR 版背景故事。

### 是什么让你想加入 CNCF，为什么是现在？

我从 2017 年起就以各种身份和 CNCF 密切合作，所以并不觉得是多大的转变。（*笑*）这正是开源的美妙之处——工作会变，但人还在。我想加入 CNCF，老实说是想帮我结交的朋友们以及更广大的社区变得更可持续。我认识太多人因为愿意为在意的事情投入超出应有的时间而燃尽了自己。

根源在于，这些项目里有**大量**未被兑现的价值。只是它没有被足够好地呈现或传达出来，因而没能得到厂商和终端用户应有的关注。这个话题我能絮叨很久，不过如果不介意我插个广告——我在 KubeCon Paris 的一个演讲里详细谈过：[为什么这这么难？！传达开源商业价值](https://mrbobbytabl.es/talk/2024/03/why-is-this-so-hard-conveying-the-business-value-of-open-source/)。

另外……能把团队重新聚起来也很棒——或者按 Jorge 亲切的叫法，「豆荚」（the "Pod"）。

### 你最期待和云原生社区一起实现什么？预见到哪些挑战？

造出方式，把项目里那些未被兑现的价值呈现出来。我有各种想法，可以帮助建立更好的参与激励，并且真正能追踪个人与公司工作的影响力。

我还是个痴迷流程优化的家伙，喜欢帮忙把事情简化和理顺。尤其是项目变更级别这块。一个很好的例子是 Karena Angel 正在主导的 DTR（Domain Technical Reviews）的全部工作。它**应该**能大幅减少那些卡在 TOC 或 TAG 成员身上的任务。

至于挑战……主要是时间。（*笑*）永远有更多事要做，而时间不够。抱歉，这答案有点敷衍。

### 你觉得未来几年云原生领域哪些趋势最值得期待？

AI！……开个玩笑……也不完全是。有一些不那么「激动人心」、也不那么显眼的东西正在被开发出来支撑 AI，而我认为它们的影响会远远超出 AI 负载本身。我们看到 [Kueue](https://kueue.sigs.k8s.io/) 和 [Volcano](https://volcano.sh/en/) 之类的项目带来了更多调度选项。还有更多工作投到底层 K8s 上，让它更具扩展性和性能，更不用说 [DRA（Dynamic Resource Allocation）](https://kubernetes.io/blog/2022/12/15/dynamic-resource-allocation/)，它给硬件打开了**大量**新的可能性。

我们也看到更多多集群管理与调度方面的发展，主要面向 AI/ML 类负载，让它们能突刺到有硬件的集群上，比如 [Karmada](https://karmada.io/)；但同样的能力也让用户管理跨集群的通用负载变得容易得多。

所以是的，我认为那些为了支撑更好的 AI/ML 负载而做的投入，长期来看反而会对 K8s 的通用使用模式产生更大影响。

> 💡 **译注**：这个判断值得留意——为 AI 负载引入的机制（DRA 把「设备」从 GPU 数量抽象成可声明的资源，Kueue 把「排队与配额」从命名空间级推进到 workload 级，Karmada 把调度边界从单集群推到多集群）本质上都是**抽象层的升级**。一旦抽象存在，通用负载没有理由不用它，这才是「溢出效应」的含义：AI 是需求方，通用负载是免费搭车的人。

### 还有什么想对社区说的吗？

要不讲讲我对入门贡献的最佳建议？我去年有一条[推文串](https://x.com/MrBobbyTables/status/1678823563527090185)聊过这个。

1. 如果你表现出先花时间看过项目，人们会**远**更愿意帮你；先显示你已经投入了**一些**东西……比如你有没有看贡献者指南和那些基础内容。维护者的时间本来就紧张，而「嘿，我想贡献」和「我读过了贡献者指南、环境也搭好了。我找到了一个 `<issue>`，但对 `<thing>` 的工作方式有几个问题，有人能帮忙吗？」之间差别巨大。这也就自然接到我的第二条建议。
2. 从你**熟悉**的东西、或者你有把握做好的事情开始。如果可以，挑一件你有热情的事。把你的经验用出来。有几十个人找过我，说要接手某个 issue，或者参与项目里最复杂、最困难的部分，却并不理解这个项目的基础。这只会让你和你接触的维护者双方都很挫败。
3. 花时间学 git 的基础。如果你熟悉基于 PR 的通用工作流、分支、squash 和 rebase，你的体验会**好得多**。你不必做到不查资料就能操作，但要知道它们是什么、什么时候该用。
4. 如果你开了 PR，给它一点时间再催 review。有些项目有每周的 triage 会议，会过一遍所有开放的 PR。**很多**项目是全球性的、横跨多个时区，更不用说还有相当一部分人不在或不方便在工作时间处理。当然，它也不该无限期挂着，但在开始 ping 人之前，先看看其他 PR、大致了解大家响应需要多久。维护者会感激这一点。

那条推文串里还有几条，但归根结底就是「有意识地投入」。如果你表现出你已投入、已承诺，并且在开始接触之前做了功课，你的体验会好得多。

相信我，维护者**希望**新人加入进来开始贡献，最重要的是成长为新维护者。对于那些表现出这种自觉与承诺的人，维护者会**非常**乐意帮忙或指导。

请和我们一起向 Bob 送上大大的感谢与欢迎！

如果你想和他打招呼、分享改进贡献者体验的想法，或者只是聊聊，可以通过以下方式找到他：

- X：@[MrBobbyTables](https://twitter.com/MrBobbyTables)
- 邮箱：[bkillen@linuxfoundation.org](mailto:bkillen@linuxfoundation.org)
- GitHub：[mrbobbytables](https://github.com/mrbobbytables)
- LinkedIn：[@mrbobbytables](https://www.linkedin.com/in/mrbobbytables/)
- 或者 [CNCF Slack](https://slack.cncf.io/?_gl=1*1iltrza*_gcl_au*MTYxMzUzODg3Mi4xNzE5MzM3ODUx*_ga*MTM1NjkxOTkzOS4xNjA2NzQ3OTQy*_ga_VWZ4V8CGRF*MTcyMTQwOTIwMC4xMy4xLjE3MjE0MDk2MDUuMC4wLjA.)

---

## 总结

- **这是一次人事公告，但信息量在履历本身**：从 2013 年自研 LXC 调度器，到 Mesos，到 ARC 的研究自助平台，再到 ContribEx 主席与 Steering——这条路径解释了他为什么把「治理流程」当作切入点，而不是从技术侧切入。
- **COVID 的两个数字值得记住**：全 K8s 组织维护者活跃度 −15%，主仓库 −24%。这是社区健康第一次被量化呈现的例子，也解释了「可持续」为什么成了他反复使用的词。
- **「人的遗产」是这篇访谈的主线**：他谈 dockershim、kubernetes.dev、registry redirect 时语气平淡，谈带出来的 Kaslin、Nabarun 时才说「这才是真正的遗产」。对维护者而言，这是一个关于成功指标的明确表态。
- **技术判断的落点是抽象层而非 AI 本身**：DRA、Kueue / Volcano、Karmada 都是为 AI 造的抽象，但通用负载会免费受益——这是他给出的「AI 会重塑 K8s 通用使用模式」的具体机制。
- **贡献建议可以压缩成一句话**：证明你先做了功课。维护者的时间是最稀缺资源，任何能降低沟通成本的准备动作都会显著提高得到帮助的概率。
