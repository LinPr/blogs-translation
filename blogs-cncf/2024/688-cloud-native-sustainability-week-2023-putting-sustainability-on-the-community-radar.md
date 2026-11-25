# Cloud Native Sustainability Week 2023：让可持续性进入社区视野

> 原文标题：Cloud Native Sustainability Week 2023: putting sustainability on the community radar
> 原文链接：https://www.cncf.io/blog/2024/01/29/cloud-native-sustainability-week-2023-putting-sustainability-on-the-community-radar/
> 发布日期：2024-01-29

---

## 核心要点

- 2023 年 10 月 9–15 日，CNCF TAG Environmental Sustainability 办了首届 Cloud Native Sustainability Week，最终覆盖 **17** 个国家、**4** 大洲。
- 一周内产出 **5** 场直播、**1** 场全球虚拟 mini conference、**5** 篇博客；线下 meetup 原计划 **12** 场，会后追加 **10** 场，合计 **22** 场。
- 86 份参会者问卷显示：多数人认为内容有效、且很可能把学到的方法用回自己的项目；最受欢迎的形态是「信息传递 + 动手实操」的互动场次。
- 落地障碍很具体：IT 战略与知识缺口各 **17** 票，时间与预算约束分别 **14** 和 **11** 票——说明多数组织已有更紧迫的优先级。
- 被点名关注的工具是 Kepler、eBPF、Leafcloud、Scaphandre；同时受访者要求云厂商在能耗与碳足迹数据上更透明。
- 活动转为年度例行：Cloud Native Sustainability Week 2024 已在 GitHub issue #290 上公开筹备。

## 导读

这是一篇社区活动复盘，回答的是「一场围绕云原生可持续性的全球活动，实际办成了什么样、参与者到底怎么看」。作者用一组硬数字给出规模（22 场 meetup、17 个国家、86 份问卷），再用问卷把社区的真实关切摊开：大家认同开发者也该为碳足迹负责，但卡在数据拿不到、战略优先级不够、预算和时间不够。文章后半段把 2023 的成功转成 2024 的招募——活动改为年度举办，组织过程全部走公开 issue。读完能拿到一份「可持续性在云原生社区里处于什么阶段」的现场切片。

---

*本文为 CNCF TAG Environmental Sustainability 投稿，作者 Michel Murabito、Marta Paciorkowska、Kristina Devochko 和 Leonard Pahlke。*

2023 年 10 月 9 日至 15 日这一周，[CNCF TAG Environmental Sustainability](https://tag-env-sustainability.cncf.io/) 首次组织了一场全球社区活动，目标是提升人们对云原生可持续性这一话题的认知并分享相关知识——[Cloud Native Sustainability Week](https://tag-env-sustainability.cncf.io/events/cloud-native-sustainability-week/)。开始策划时，我们并没有料到社区会有这么高的兴趣和参与组织活动的意愿，但大家的投入和参与程度完全超出了预期，我们对此深表感谢！

整周下来，我们做了 **5** 场直播、**1** 场全球虚拟 mini conference、**5** 篇博客和 **12** 场本地 meetup。但参与并没有在那一周之后就停下来：全球技术社区传播了数不清的社交媒体帖子和内容引用，此外在主活动周结束后不久又组织了 **10** 场本地 meetup。活动最终落地在 **4** 大洲的 **17** 个国家——如果这都不算一次惊人的成功，那什么才算？😃

> Cloud Native Sustainability Week 期间分享的各类内容链接，都能在我们早先的[这篇博客](https://tag-env-sustainability.cncf.io/events/cloud-native-sustainability-week/#events)里找到。直播和 meetup 录像可在[我们 YouTube 频道的专门播放列表](https://youtube.com/playlist?list=PL_3_oSSuNpD4cdUFtW68Ejl5FpD7fEFdg&si=LVS0PR7aFcUpVTL6)中观看。

*Cloud Native Sustainability Week 2023 期间各地组织的 meetup 在[互动地图](https://www.google.com/maps/d/embed?mid=1cYKhhpzyOaLNEs-TIxqQTxYV98NBFJ8&ehbc=2E312F)上的截图*

Cloud Native Sustainability Week 成了一个论坛：社区成员在这里分享知识与思考、参与有共鸣的讨论，并探讨改善云原生与开源领域可持续性状况的可能行动与路径。这场活动把背景各异、但共享同一份热情的同类聚在一起，那份热情就是可持续性。

我们相信，借助 Cloud Native Sustainability Week 提供的协作方式，参会者会被赋能、被激励，去为云原生可持续性领域以及 TAG ENV 自身的未来发展做贡献。我们可以共同塑造云原生与开源世界中各项目的可持续性状况，这将与其他全球性行动叠加，为我们的地球和子孙后代带来更好的结果。

## 参会者调查带来的洞察

22 场 meetup、上千名线下参会者和数千名线上参与者，让我们有机会了解社区对可持续性的看法、认知水平，以及哪些想法和行动正在获得支持。我们通过参会者问卷收集数据，共回收 86 份。

如实描绘社区的关切很重要。少数声音表达了对「IT 大厂是否会认真对待可持续性」的怀疑。这种情绪在受访者中并不主流，但它凸显了透明度与数据的极端重要性——否则就有掉进「洗绿」（greenwashing）陷阱的风险。

> 💡 **译注**：这里强调透明度，是因为可持续性指标目前缺少统一、可审计的第三方口径。一旦厂商只是笼统宣称「绿色」，既无法验证也无法比较，反而会消耗社区信任；所以 TAG ENV 把「可测量的数据」放在倡导的第一位——先能量化，才谈得上改进。

多数参会者认为我们的场次内容能有效帮助他们理解什么是云原生可持续性。参会者认可为提升云原生领域可持续实践认知所投入的工作。鉴于多数人同时表示很可能把场次里学到的知识应用到自己的项目中，我们可以比较有把握地说：「信息传递 + 动手实操」的组合是未来活动的好配方，尤其是当场次具备互动性时——我们的参会者非常乐于讨论想法和具体用例。

我们问大家：*在你迄今参加过的活动中，哪一个洞察最能加深你对云原生可持续性的理解？* 回答可以归成几类。多数答案围绕数据采集、提升可持续实践的认知，以及采用具体工具来运行更可持续的云端 IT 运营。

参会者清楚，采集能耗数据和应用真实碳足迹至关重要，他们也表示需要云厂商在这方面提供透明度（引用一位受访者的话：*难以从能源/IT 供应商处获得准确的碳足迹信息*）。

参会者同样认识到*开发者在降低云技术碳足迹方面的作用*。因此，可持续实践的责任不只落在云厂商身上，也落在它们的客户身上——在规划和开发新产品时，客户应当*把「绿色」当作一个重要优先级*。他们提到 [Kepler](https://github.com/sustainable-computing-io/kepler)、[eBPF](https://ebpf.io/)、[Leafcloud](https://www.leaf.cloud) 和 [Scaphandre](https://github.com/hubblo-org/scaphandre) 等技术是自己关注的领域。

采用工具来采集碳强度数据并据此行动，共同的障碍一方面是 IT 战略与知识缺口（各 17 份回答），另一方面是时间与预算约束（分别为 14 份和 11 份回答）。这说明围绕可持续性的沟通必须高效——多数组织已经有更紧迫的优先级；同时又必须警惕过度简化带来的风险。

## 拥抱全球社区

Cloud Native Sustainability Week 2023 是一次示范：一个全球社区如何围绕共同目标聚拢起来。活动在 17 个国家举办了 meetup，并有一场触达世界各个角落的线上聚会，展示了它的国际覆盖面和各方对云端可持续性的共同承诺。这份集体努力体现了团结且向前看的社区所具有的力量。

线下与线上会议结合，营造出强烈的全球社区感，把大家凝聚在同一个目标之下：推动云计算行业的可持续性。

为了体现这些聚会的规模与能量，我们汇编了一组照片拼贴，展示世界各地部分 meetup 的现场画面。这些照片不只呈现了亮点和有意义的互动，也呈现了参与者的多样性与热情。每一张都是我们社区对可持续性的活力与承诺的证明 💚。

Cloud Native Sustainability Week 展现了我们的全球社区有多么强大和投入。每一场 meetup、每一场线上会议、每一张分享出来的照片，都是这幅由个人与团体共同为更可持续未来而努力的大型拼图中的一块。这一周的活动清楚地说明：当大家被共同目标团结起来时，我们能够跨越地理与文化障碍，真正做出改变。

展望未来，Cloud Native Sustainability Week 2023 的成功是进一步行动的激动人心的起点。我们会继续建设这个全球社区，从今年的成功中汲取灵感，并扩大我们让云原生世界越来越可持续的承诺。

## 衷心感谢，并展望 Cloud Native Sustainability Week 2024

总结一下，我们要感谢每一位支持并帮助我们让 Cloud Native Sustainability Week 2023 如此成功的人！所有参会者、本地 meetup 与全球虚拟 mini conference 的组织者、演讲者、直播嘉宾与主持、博客作者与审阅者、社交媒体参与者、支持的组织与个人——没有**你们**，Cloud Native Sustainability Week 就不可能实现！💚

鉴于我们收到的惊人参与度、活跃度和正面反馈，我们决定把它变成每年固定的活动。我们很高兴地宣布：Cloud Native Sustainability Week 2024 将会举办！🎉 目前它还在非常早期的策划阶段，但重要的是它对社区里的每个人都开放，欢迎贡献、参与和分享想法。我们已经开了一个 [GitHub issue](https://github.com/cncf/tag-env-sustainability/issues/290) 来以开放透明的方式跟踪活动组织——如果你有兴趣以任何形式支持这场活动，欢迎留言。谢谢！

让 Cloud Native Sustainability Week 2024 超越上一届，有很多参与方式。组织一场本地 meetup、写一篇博客、做一场直播、帮忙处理常规组织事务（比如做视觉素材、演示幻灯片、问卷、社交媒体推广）、提出想法或行动建议等等——只要与云原生可持续性话题相关、且与活动使命一致，任何贡献无论大小都算数，也都非常受欢迎！我们还建议你看看最近的[「如何成为 TAG Environmental Sustainability 贡献者」博客](https://tag-env-sustainability.cncf.io/blog/2023-getting-started-as-tag-env-contributor)，里面关于如何加入 TAG ENV 社区并开始贡献有更多启发。

期待你加入 Cloud Native Sustainability Week 2024！与此同时，欢迎查看[Cloud Native Sustainability Week 2023 的直播与 meetup 录像](https://youtube.com/playlist?list=PL_3_oSSuNpD4cdUFtW68Ejl5FpD7fEFdg&si=LVS0PR7aFcUpVTL6)和[博客文章](https://tag-env-sustainability.cncf.io/blog)，并来 [GitHub](https://github.com/cncf/tag-env-sustainability/issues/290) 与我们一起策划 Cloud Native Sustainability 2024！🤗

另外！我们与 CNCF 合作设计了一份微型问卷，用来了解你正面临的可持续性挑战，并进一步了解各类组织如何处理这些问题。在[这里](http://surveymonkey.com/r/YW5QK6D)填写这份简短的问卷吧！

*鼓励大家支持并参与 CNCF TAG Environmental Sustainability 的 Cloud Native Sustainability Week 2024，请在专门的 GitHub issue 中参与讨论：* <https://github.com/cncf/tag-env-sustainability/issues/290>

## 总结

- **规模已经验证**：首届活动一周内触达 17 个国家、22 场线下 meetup（含会后追加的 10 场），另有 5 场直播、1 场虚拟 mini conference、5 篇博客，且首年就形成了可持续的内容资产（YouTube 播放列表 + 博客）。
- **内容形态的结论**：互动性强、既有信息传递又能动手的场次最受认可；参会者自称很可能把知识用回项目，这比单纯的认知提升更有价值。
- **真实卡点不是意愿而是条件**：IT 战略与知识缺口（各 17 票）、时间与预算（14 / 11 票）排在前面，说明可持续性要和别的优先级竞争预算，沟通必须短、必须能落到具体指标。
- **技术方向已经收敛**：Kepler、eBPF、Scaphandre 负责「测量」，Leafcloud 这类绿色云负责「选更低碳的供给」；测量与供给两端都在被社区试用。
- **警惕洗绿**：少数受访者的怀疑提醒所有厂商，碳足迹数据不可审计时，宣称越多、信任损耗越大。
- 一句话：2023 年证明了可持续性议题能动员全球社区，2024 年的任务是把这份热情转成可测量的实践。
