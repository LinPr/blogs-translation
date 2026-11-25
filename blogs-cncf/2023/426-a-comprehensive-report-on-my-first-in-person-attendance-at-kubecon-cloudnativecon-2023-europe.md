# 我第一次线下参加 KubeCon + CloudNativeCon 2023 Europe 的完整记录

> 原文标题：A comprehensive report on my first in-person attendance at KubeCon + CloudNativeCon 2023 Europe
> 原文链接：https://www.cncf.io/blog/2023/06/09/a-comprehensive-report-on-my-first-in-person-attendance-at-kubecon-cloudnativecon-2023-europe/
> 发布日期：2023-06-09
> 原文作者：Maryam Tavakkoli

---

## 核心要点

- 作者通过 KubeCon + CloudNativeCon 的 **Diversity Scholarship**（多元奖学金）第一次线下参会，奖学金共四种：Diversity、Need-base、Maintainer、Student。
- 大会热度最高的三个方向是 **Service Mesh、Security、Platform Engineering**；可持续性是新兴话题。
- Service Mesh 的技术分野已经清晰：Linkerd 是 sidecar 模型，Cilium 走 eBPF、无 sidecar，Istio 推出 Ambient 模式也不再注入 sidecar。
- 现场容量是硬约束：**10000+** 参会者的规模下，keynote 和热门场次需要提前半小时到门口排队。
- 作者给的首要建议是别把时间全花在听演讲上——录像事后都能看，只有现场交流不可复现。

## 导读

这是一篇第一人称的参会复盘，回答的是「第一次去 KubeCon，该看什么、怎么安排、能带走什么」。作者从伊朗到芬兰求学、转行云原生的经历讲起，把申请多元奖学金的动机、对 equality 与 equity（平等 vs 公平）的思考、以及现场的技术观察串成一条线。技术部分按 Service Mesh、Security、Sustainability、Platform Engineering 四个热点整理，每段都附了可回看的演讲链接；最后给出五条实操建议和一份「业余时间补课清单」。它的价值不在结论有多新，而在于把一场万人大会压缩成了一个第一次参会者真正用得上的行动指南。

## 背景：我与 Kubernetes 的旅程

我来自伊朗。2017 年我搬到芬兰，攻读一个叫 [EIT Digital Master School](https://summerschool.eitdigital.eu/?utm_term=&utm_campaign=SSL_General&utm_source=Google_adwords&utm_medium=ppc&hsa_acc=3354969448&hsa_cam=16460934696&hsa_grp=132071695381&hsa_ad=591023386989&hsa_src=g&hsa_tgt=dsa-1649275419061&hsa_kw=&hsa_mt=&hsa_net=adwords&hsa_ver=3&gad=1&gclid=Cj0KCQjwmN2iBhCrARIsAG_G2i4IzxoV9Ls3DCBPukgHtYO6MkdC8OiH41bkrWlhKt6tta_xsyk6rRUaAq8bEALw_wcB) 的硕士项目，方向是 Cloud Computing。在不同课程里修完学分、做完各种课程项目之后，我对自己未来职业道路的主要兴趣和潜在方向仍然很迷茫。但迷茫也可以是学习的好挑战！所以 2019 年初，我开始寻找与兴趣方向匹配的论文职位。我很幸运地在 [Nokia Bell Labs](https://www.bell-labs.com/#gref) 找到了一个很棒的研究团队，他们给了我一个问题去解决，但解决方案的路径由我自己选。有了这种自由度，我四处看了看，最终遇到了容器化、Docker，并最终把 Kubernetes 当作当时的热门话题。这些技术足够吸引人，让我接下来的十个月一直沉浸在里，直到我以论文《**Analyzing the Applicability of Kubernetes for the Deployment of an IoT Publish/Subscribe System**》完成答辩毕业（论文链接在我毕业的两所大学的文档库里都能找到：[Aalto](https://aaltodoc.aalto.fi/bitstream/handle/123456789/41621/master_Tavakkoli_Maryam_2019.pdf?sequence=1&isAllowed=y) 和 [TU Delft](https://repository.tudelft.nl/islandora/object/uuid%3Ac76a0aa3-dad1-48eb-b317-33d51cc16664)）。

这就是我与 Kubernetes 旅程的起点！而这趟旅程一直延续到今天。我在现在的公司 [Relex Solutions](https://www.relexsolutions.com/) 找到了第一份行业工作，职位是 Site Reliability Engineer。目前我是 Relex 的 Senior Cloud Engineer，日常工作中会用到 Kubernetes、Helm、Terraform、Azure 和 Git 这些技术。

## 故事开始：我申请并获得了 Dan Kohn 多元奖学金

作为一名在科技行业学习和工作的女性，我很快就注意到周围在多元与包容上的失衡。在教室或职场里那种孤立感一直很强烈、也很不舒服，这让「多元与包容」这个议题在我的职业生涯中始终格外显眼。

我想这就是为什么我一直留意并尊重那些以各种可能的方式支持多元与包容文化成长的企业、职场和机构。不过，我觉得过去的我并不够勇敢去谈论这个话题或为之行动。也许我甚至对此有些害羞；现在回想，那种感觉主要还是因为我担心「提到多元」会被理解成「想当然地获得某些好处」。

随着职业生涯推进、在这个领域积累起专业能力，我对自己的能力更有信心了。于是我有了勇气跳出框框，从不同角度重新审视我过去对多元的那个旧看法。

一个建立在差异之上的社会会带来很多好处；而如果我们要把一种非包容、非多元的文化转变成包容、多元的文化，这需要时间和努力。人的差异应当被庆祝，企业、机构和职场有很多方式可以做到这一点。社会支持多元固然重要，但对处于少数群体中的人——比如作为科技行业中一名有色人种女性的我——来说，站出来、更多地出现在已有的机会里同样重要。

带着这个新视角，我准备好去欢迎任何对差异的支持与庆祝了！于是我注意到 KubeCon + CloudNativeCon 提供的一个机会，并抓住了它。我申请了多元奖学金。

在动机与参会理由那部分，我说明了自己作为一名使用云原生开源工具的人的兴趣、经历与成就，也说明了我作为科技行业有色人种女性的孤立感。我还提到，自己来自中东的一个发展中国家，考虑到当时能获得的资源有限，我为自己至今取得的成就感到非常自豪。但我仍然想学更多、体验更多，找到志同道合的人，扩展职业网络——而 KubeCon 正是为此而设的绝佳机会。

作为这一节的最后一句，我想强调：KubeCon + CloudNativeCon 通常有四类奖学金：Diversity（我上面讲的那种）、Need-base（面向活跃的社区成员）、Maintainer（面向 CNCF 项目维护者）以及面向学生的。记得常去官网看看，如果你需要，就把这个机会抓住！

> 💡 **译注**：KubeCon 的奖学金不只是「免门票」，通常还包含差旅与住宿补助——这才是让发展中国家的参与者真正能到场的部分。作者强调「申请时要写清动机与经历」，是因为评审看的是「这笔钱能带来什么改变」，而不是简历有多漂亮；把「我是谁、我卡在哪里、去现场能解决什么」讲清楚，比罗列技术栈有效得多。

## 平等 vs 公平：为什么这个话题重要

关于 equality（平等）与 equity（公平）的区别，引用文章《Equality versus Equity: What's the difference as we [#EmbraceEquity](https://www.linkedin.com/feed/hashtag/embraceequity) [for IWD 2023 and beyond?](https://www.internationalwomensday.com/Missions/18707/Equality-versus-Equity-What-s-the-difference-as-we-EmbraceEquity-for-IWD-2023-and-beyond#:~:text=Defining%20equality%20and%20equity&text=Equality%20means%20each%20individual%20or,to%20reach%20an%20equal%20outcome.)》里的定义：

> *平等意味着每个个体或群体获得相同的资源或机会。公平则承认每个人的处境不同，并分配恰好能达成相同结果所需的资源与机会。*

为了继续并结束我对多元与包容的思考，我想引用 VMware 开源社区策略总监 Dawn Foster 的一场精彩 keynote，标题是 [Building a Sustainable CNCF Project Contributor Base](https://www.youtube.com/watch?v=rOsrfxjhev0)。那场演讲中 Dawn 解释 equality 与 equity 概念的那一段抓住了我。

Dawn 强调，要支持多元与包容，重要的是我们不要在职场（或项目）里停留在 equality 这一层，而要提供 equity，让被边缘化的人也能感到安全、感到自己是社区的一部分。这会带来不同群体更多的参与，最终为社会带来更多创新。

## 热潮：KubeCon 2023 EU 上的热门话题

### Service Mesh

从 day 0（分配给同址活动的那一天）就能看出，Service Mesh 是个大话题。有 Linkerd Day（演讲见 [Youtube](https://www.youtube.com/playlist?list=PLj6h78yzYM2NGZjtnLFdAHUpDkPZMxaoS)）、Istio Day（演讲见 [Youtube](https://www.youtube.com/watch?v=GQccKyVe0R8&list=PLj6h78yzYM2P0zj7PldX_QOmTM59iN2Yh)）和 CiliumCon（演讲见 [Youtube](https://www.youtube.com/watch?v=R8vEXdN96qo&list=PLj6h78yzYM2Meb36FX-bKd-3fpNvtlzpE)），全都同时进行、都由 CNCF 主办。

除了这些一日活动，主会里也有大量其他与 Service Mesh 相关的演讲。Linkerd service mesh 采用 sidecar 模型，而 Cilium 使用 [eBPF](https://ebpf.io/)，这项技术让无 sidecar 的 service mesh 成为可能。Istio 也推出了 Istio Ambient mesh，这是 Istio service mesh 的一种不含 sidecar 的新模式。还有一场小组讨论 [Future of Service Mesh- Sidecar or Sidecarless or Proxyless? — Levine Kohavi, Mattix, Norman, Howard](https://www.youtube.com/watch?v=jO3FBHE309Y)，对 sidecar 与 sidecarless 这两种思路提出了挑战，如果你对这个话题感兴趣可以去看。

虽然关于 service mesh 的演讲很多，但我更喜欢下面这几场，因为它们对前面提到的每个 service mesh 都给出了很好的总结与现状梳理：

- [Overview and State of Linkerd — Matei David, Buoyant, Inc.](https://www.youtube.com/watch?v=YaJD-cvbD8o)
- [Future of Istio — Sidecar, Sidecarless or Both? — Neeraj Poddar, Solo.io](https://www.youtube.com/watch?v=OSD3sftzSO0)
- [Cilium Updates, News, Roadmap, and in the Wild — Liz Rice, Andy Allred, Richard Hartmann](https://www.youtube.com/watch?v=RdAO_Kxe6tE)

下图对比了这两种数据面形态的关键差异：

{{< figure src="/images/posts/cncf/426-a-comprehensive-report-on-my-first-in-person-attendance-at-kubecon-cloudnativecon-2023-europe/01-mesh-models.svg"
    caption="服务网格的两种数据面形态：sidecar 把代理塞进每个 Pod，成本随 Pod 数线性增长；sidecarless 把 L4 处理下沉到节点级 eBPF 或 ztunnel，开销变成按节点计。" >}}

> 💡 **译注**：sidecarless 之所以不是「简单地把代理删掉」，是因为它把原来由每个 sidecar 独立维护的能力拆到了不同层：L4 连接与转发下沉到节点上的 eBPF 或 ztunnel，L7 策略（鉴权、重试、路由）只在真正需要时由 waypoint/ingress 这类按命名空间或服务共享的代理承接。代价是排障路径变长——一次请求可能经过 eBPF、ztunnel、waypoint 三处，出问题时要知道去哪儿看日志。

### Security

和以往一样，安全在云原生技术、尤其是 Kubernetes 范畴内仍是热门话题。在我参加的两场安全演讲中，有一张幻灯片讲的是 [OWASP Kubernetes Top Ten](https://owasp.org/www-project-kubernetes-top-ten/)。所以我想，对任何使用 Kubernetes 的人来说，都该看看这份清单，熟悉 Kubernetes 生态里优先级最高的十类安全风险。以下是我参加并喜欢的演讲：

- [The Hacker's Guide to Kubernetes — Patrycja Wegrzynowicz, Form3](https://www.youtube.com/watch?v=Hf5qRgxjPLQ)
- [RBAC to the Future: Untangling Authorization in Kubernetes — Jimmy Mesta, KSOC](https://www.youtube.com/watch?v=3bE7o0-1CHY)

### Sustainability

我觉得我们正处在一个可持续性在生活的方方面面都重要、也应该重要的时代，Kubernetes 生态也不例外。

在众多相关演讲中，我很喜欢 [Sponsored Keynote: Building a Sustainable, Carbon-Aware Cloud: Scale Workloads and Re… Jorge Palma](https://www.youtube.com/watch?v=s7K7QkhWnFU)，以及其中介绍的 [Carbon Aware KEDA Operator](https://github.com/Azure/carbon-aware-keda-operator) 项目。这个项目提供了一个 Kubernetes operator，通过帮助 [KEDA](https://keda.sh/) 依据碳强度对 Kubernetes 工作负载做扩缩容来减少碳排放。

还有其他关于可持续性的演讲，只是我没能去现场。以下是我列的补看清单：

- [Be the Change Our Planet Seeks: How YOU Can Contribute to Running Environment… — Kristina Devochko](https://www.youtube.com/watch?v=ppe0ptZEcvw)
- [The State of Green Software + Cloud Native — Leonard Vincent Simon Pahlke, Liquid Reply & Cara Delia](https://www.youtube.com/watch?v=VCIdFHhp4No)
- [Scale Down Your Environmental Impact — Mary Karroqe & Zinnia Gibson, D2iQ](https://www.youtube.com/watch?v=6tmc-2BqV50)

### Platform Engineering

DevOps 或 SRE 这类词在几年前成为热潮，而 Platform Engineering 听起来是在它们之上成长起来的概念，正在成为新的热门话题。

考虑到当下正成为行业标准的技术清单越来越长——基础设施即代码（IaC）、Kubernetes、Docker、云、GitOps——这个新名字至少在我看来很有道理。平台工程讲的是为开发者构建一个所谓的内部平台，让他们可以直接用它做开发任务，不必过多操心项目的其他运维层面和所需的分层。

关于这个话题有几场演讲（我在下面列了两场），但除此之外，这个思路在展台上的许多公司和项目身上也能看出来。

- [Keynote: Is Kubernetes Delivering on its Promise? A Platform Engineering Persp… Aparna Subramanian](https://www.youtube.com/watch?v=a0R5OL_4Vu8)
- [Let's Go Backstage: IDP Security for Platform Engineers — Rotem Refael & Suzanne Daniels](https://www.youtube.com/watch?v=uSX3XTj2wLU)

## 社区正在绽放：开始你的贡献之旅，或分享你的使用体验

现在，我们来聊聊 KubeCon 的另一面！

是的，KubeCon 是去听技术演讲、学习新云原生话题的地方，但它也是关于社区的！看到这么多工具来自开源项目当然很棒，但同样重要的是承认：这一切不是一夜之间发生的，也不是靠某一个人的努力。

这也是一个听用户说话的绝佳机会——别人用某个具体工具是什么体验、遇到过什么挑战、怎么克服的，或者为什么最终判定它不适合自己的项目。

所以，项目的本质是它背后的社区。这对我来说是近距离观察人们如何连接、如何在旅途中互相帮助的最大机会！我只是和几个人聊了聊就获得了大量信息，而我相信如果自己去网上搜，要花很长时间（甚至可能根本找不到）！——最酷的部分是，有时我甚至没有开口问，人们非常友善，也很愿意分享他们的知识。

所以，KubeCon 是一个非常好的知识共享场所，无论是技术知识，还是你想更多地了解如何在项目上协作。尽管去问，社区一定在那里等你！

以下是几场关于社区与协作的相关演讲：

- [Lightning Talk: FAQs for CFPs: A Beginners Guide to Conference Speaking — Paula Kennedy, Syntasso](https://www.youtube.com/watch?v=jCz9QPrJ6Eo)
- [How SIG Release Makes Kubernetes Releases, Even More, Stable & Secure- Veronica Lopez & Marko Mudrinić](https://www.youtube.com/watch?v=AP9G5Jtn9y4)

## KubeCon 建议：如何让体验最大化

有几条建议，如果我在参会前就知道，可能会帮我更好地利用这次经历。另外，也有一些来自我自己经验的建议，也许能帮到处境相似的人。

keynote 场次很快就变得非常拥挤，由于容量有限，活动组织者不得不拒绝后来的人。所以如果你打算去听，务必提前一点到场，至少也要准时。

许多演讲场次也是同样情况。今年约有 10000+ 名参会者，一些有意思的演讲很快就坐满了（有些情况下你得提前半小时到）。这并不理想，我希望以后不会这样，但以防万一，请务必提前进入会场。

KubeCon 是三天活动，再加上开头一天的同址活动。听起来很多，但相信我，时间过得飞快！所有演讲之后都能在 Youtube 上看到，但和人交谈的机会只在现场才有！所以，以我的经验，最好不要把所有时间都花在听演讲上。花点时间去 solution showcase 转转，那里有不同项目和公司的展台。和那些在云原生与 Kubernetes 上构建不同工具的人交流，可能会非常有意思、也非常有信息量。

今年的 KubeCon 有两场多元聚会，一场是早餐，一场是午餐。我错过了第一场，但很幸运参加了午餐那场。这类活动的名额有限，所以要准时。多元（+ 公平 + 包容）午餐活动给了我一个很好的机会，和另外几个人坐在同一张桌子旁，我们有一个可爱的、安全的空间去聊不同的话题。和小群体待在一起，你会更容易走出舒适区、与人建立连接，尤其当你像我一样内向的时候。所以我强烈推荐！

作为最后一条建议，我想说：别错过乐趣！这一周里有很多派对可以参加，或者如果你晚上超级累（像我一样！）一场派对都去不了，那至少花点时间探索你为 KubeCon 而来到的这座城市！我有半天时间逛阿姆斯特丹，结果成了超级棒的体验，也是这一周的美好收尾。

### 最后的话：业余时间可以看的一些资源

以下是与讨论话题相关的一些资源，可以在业余时间跟进。

### 课程

- [Introduction to Service Mesh with Linkerd (LFS143x)](https://training.linuxfoundation.org/training/introduction-to-service-mesh-with-linkerd-lfs143/)
- [Introduction to Cilium (LFS146x)](https://training.linuxfoundation.org/training/introduction-to-cilium-lfs146x/)

### 影片

- [Inside Envoy: The Proxy for the Future](https://www.youtube.com/watch?v=uaksVVHDhYU)
- [Kubernetes: The Documentary](https://www.youtube.com/watch?v=sVP8xb9BrhM)

### 播客

- [DevOps Sauna: Key takeaways from KubeCon 2023](https://m.soundcloud.com/eficode/field-day-kubecon-2023-takeaways?si=23b78bb9406442f383b4b17c9c8c260a&utm_campaign=DevOps&utm_content=247604866&utm_medium=social&utm_source=linkedin&hss_channel=lcp-741299)
- [DevOps and Docker Talk: Contribute to Kubernetes](https://podcast.bretfisher.com/episodes/contribute-to-kubernetes)
- [Screaming in the Cloud: Learning eBPF with Liz Rice](https://www.lastweekinaws.com/podcast/screaming-in-the-cloud/learning-ebpf-with-liz-rice/)

---

## 总结

- **奖学金的真正门槛是「把动机讲清楚」。** 四类奖学金（Diversity / Need-base / Maintainer / Student）各自面向不同人群，申请材料要回答的是「这笔资助能带来什么改变」，而不是简历有多漂亮。
- **equality 与 equity 的区别是理解多元政策的钥匙。** 给每个人同样的资源是 equality；按处境分配不同的资源、以达成相同结果才是 equity——这也是作者引用 Dawn Foster keynote 的原因。
- **Service Mesh 的路线之争在这一年基本定型。** Linkerd 坚守 sidecar，Cilium 用 eBPF 做无 sidecar，Istio 用 Ambient 补齐同一方向；争论焦点已经从「要不要 sidecar」转向「sidecarless 的运维与排障成本」。
- **现场容量是必须提前规划的现实约束。** 万人规模下 keynote 与热门场次需要提前到场，这不是组织问题，而是 KubeCon 这个体量的固有属性。
- **录像可以补，交流不能补。** 这是全文最实用的一条：演讲事后都能在 YouTube 上看，solution showcase 与走廊里的对话才是现场独有的部分。
- **别忘了留时间给城市和派对。** 三天的信息密度极高，作者把「逛半天阿姆斯特丹」也当成会议体验的一部分——这不是闲笔，而是避免三天下来只剩疲惫的实际建议。

一句话概括：第一次去 KubeCon，真正该优化的是「在场时间怎么分配」，而不是「能听多少场演讲」。
