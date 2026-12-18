# The Humans of OpenTelemetry - KubeCon NA 2024

> 原文标题：The Humans of OpenTelemetry - KubeCon NA 2024
> 原文链接：<https://opentelemetry.io/blog/2024/humans-of-otel-na-2024/>
> 发布日期：2024（文中未明确完整日期）

---

## 核心要点

- <br/感谢迄今为止所有为 OpenTelemetry 做出贡献的人，我们期待你在 2025 年及以后继续贡献！
- Henrik Rexed 提供音视频录制设备，并对原始素材做了初步剪辑
- Hazel Weakly（The Nivenly Foundation）
- Eromosele Akhigbe（Sematext）
- Budha Bhattacharya（Tyk）

## 导读

我们带着 [Humans of OpenTelemetry](https://opentelemetry.io/blog/2024/humans-of-otel-eu-2024/) 的第三期回来了，这次来自美国犹他州盐湖城的 KubeCon NA。[Reese Lee](https://github.com/reese-lee) 和我再次采访了 OpenTelemetry 的贡献者和终端用户（还有我们彼此！），听他们讲述自己是如何与 OTel 结缘的：（全文分 3 个小节展开。）

---

- [Hazel Weakly（The Nivenly Foundation）](https://github.com/hazelweakly)
- [Eromosele Akhigbe（Sematext）](https://github.com/AkhigbeEromo)
- [Budha Bhattacharya（Tyk）](https://github.com/hellobudha)
- [Miguel Luna（Elastic）](https://github.com/mlunadia)
- [Adriana Villela（Dynatrace）](https://github.com/avillela)
- [David Gohberg（Monday）](https://github.com/dattto)
- [Endre Sara（Causely）](https://github.com/esara)
- [Braydon Kains（Google）](https://github.com/braydonk)
- [Christos Markou（Elastic）](https://github.com/ChrsMark)
- [Reese Lee（New Relic）](https://github.com/reese-lee)

此外，特别感谢：

- [Reese Lee](https://github.com/reese-lee)，我的联合采访人
- [Henrik Rexed](https://github.com/henrikrexed) 提供音视频录制设备，并对原始素材做了初步剪辑

## 视频

你可以在这里观看完整录像：

<div style="position: relative; padding-bottom: 56.25%; height: 0; overflow: hidden;">
			<iframe allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share; fullscreen" loading="eager" referrerpolicy="strict-origin-when-cross-origin" src="https://www.youtube.com/embed/TIMgKXCeiyQ?autoplay=0&amp;controls=1&amp;end=0&amp;loop=0&amp;mute=0&amp;start=0" style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; border:0;" title="YouTube video"></iframe>
		</div>


<br/>感谢迄今为止所有为 OpenTelemetry 做出贡献的人，我们期待你在 2025 年及以后继续贡献！🎉

## 访谈文字稿

如果你更爱读文字，我们的访谈文字稿如下。

### 1- 认识 OTel 的人类

**Hazel Weakly：** 大家好。我叫 Hazel Weakly，我有许多想法，非常多。他们从不停下思考。他们从不停下思考。

**Eromosele Akhigbe：** 我叫 Eromosele Akhigbe，目前是 Sematext 的软件工程师。大家好。

**Budha Bhattacharya：** 我是 Budha，Tyk 的开发者布道师（developer advocate）。除此之外，我与开放标准渊源颇深——我是 OpenAPI Initiative 的董事会主席，也是 GraphQL Foundation 的董事会成员。

**Miguel Luna：** 我叫 Miguel Luna，是 Elastic 的产品经理，负责公司内 OpenTelemetry 工作以及我们对社区贡献的产品负责人。

**Adriana Villela：** 我叫 Adriana Villela，Dynatrace 的首席开发者布道师。

**David Gohberg：** 我叫 David，在 Monday.com 工作。我是软件工程师，负责 CRM 产品。

**Endre Sara：** 我叫 Endre Sara，是一家名为 Causely 的公司的联合创始人。两年前我创办了 Causely。

**Braydon Kains：** 我叫 Braydon Kains，是 Google 云部门的软件开发者。我在 Cloud Observability 服务团队工作，主要负责客户安装在自身环境中、用来采集遥测信号并发送到 Google Cloud 的 agents。

**Christos Markou：** 我叫 Christos，是 Elastic 的软件工程师。过去五年我主要做可观测性方向，从去年起主要向 OpenTelemetry 生态贡献。

**Reese Lee：** 你好，我叫 Reese Lee，是 New Relic 的高级开发者关系工程师。

### 2- 你是如何与 OpenTelemetry 结缘的？

**Hazel Weakly：** OpenTelemetry。我几乎可以说是偶然撞进这个项目的——不过到今天为止，我对什么都是这么回答的。所谓偶然，是说当时我在寻找自己一些问题的答案，更重要的是：如何教别人更好地寻找答案，以及如何持续提升我所带团队、所在组织的能力。在思考如何让人更善于提问、获取答案并从中学习的过程中，我最终偶然遇到了 OpenTelemetry。

**Eromosele Akhigbe：** 3 月时，我参加了一个叫 Outreachy 的实习项目。在 Outreachy 中我有幸参与 OpenTelemetry，用 Golang 构建一个 logging bridge，到实习结束时我成功用 OTel zerolog 构建了一个 logging bridge。

**Budha Bhattacharya：** 我是怎么和 OpenTelemetry 结缘的？这是个多段式的问题/答案，因为有几方面原因吸引了我的注意。首先是我们新来的产品经理的布道——她刚加入时就是可观测性和 OpenTelemetry 的坚定支持者。我之前摆弄过一阵 OpenTracing 和 OpenCensus，但没认真看过 OpenTelemetry。她一到任我就成了它的拥趸，这引起了我的注意。这是触发点之一。触发点之二是它是一个开放标准。对我来说，凡是开放标准都是不二之选，我非常愿意在任何能让生活更简单的开放标准上投入。从灵活性角度看，这是正确的方向。第三个触发点是我们真正开始使用 OpenTelemetry 的时候。Tyk 是一个 API 管理平台，OpenTelemetry 在我们内部和外部都在用。内部我们很快就能看到它在排查问题、直击问题根因方面的速度和效率提升。不仅限于 REST API，连 GraphQL API 也适用——你原本未必会想到这是个可行用例。我们能借此解决一些此前困扰我们的问题。这是第三个触发点。这一切加在一起让我们觉得：OpenTelemetry 值得被重视。

**Miguel Luna：** 一开始我是以产品经理的身份起步的。这个角色很有意思，因为它更多是协调，而不是直接贡献。但最近我参与了文档的本地化，也就是把文档翻译——具体到我的情况就是面向西语用户：la traducción de la telemetría abierta——即把 OpenTelemetry 文档翻译成西班牙语。

**Adriana Villela：** 在我之前的工作中，当时的上司鼓励我加入 OpenTelemetry 社区。那是我第一次给开源做贡献，我从没贡献过。我在科技行业干了 20 多年，上司基本上就说：去参加几个会吧。我参加的第一个会就是 OTel comms，那算是我的 OpenTelemetry 入口。

**David Gohberg：** 我的职业生涯从嵌入式应用起步，当时就在做 eBPF tracing，在那成为热门之前。后来我去了 Dropbox，那里所有遥测都是自建的，在 OpenTelemetry 成为主流之前。如今在 Monday 我继续做基于 trace 的测试。

**Endre Sara：** 我开始了解 OpenTelemetry 后意识到，这是整个行业把插桩商品化、标准化的一次大好机会——大家可以用通用的语义约定（semantic conventions），从而真正理解系统在发生什么。我立刻就被点燃了，开始投入工作。一开始只是几个测试应用，然后我边玩边给人演示如何做插桩。但当我们创办现在的公司时，从第一天起我就说：我们必须把自己的软件好好插桩，这样随着客户增多我们才能真正运营起来——在日志、指标和可观测性测试方面，它帮了我们大忙。

> 💡 **译注**：语义约定（Semantic Conventions）约束的是「属性叫什么」，而不是「怎么采集」。一旦 `http.request.method` 这类名字在全行业统一，来自不同语言 SDK、不同厂商后端的遥测才能在同一张 Dashboard、同一条查询里对齐；名字一旦分裂，采集得再多也只是互不相认的数据孤岛。

**Braydon Kains：** 我之所以参与 OpenTelemetry，是因为我们团队用 OpenTelemetry（具体是 OpenTelemetry Collector）来支持客户从自身环境采集数据。过去当我们在 OpenTelemetry 上遇到 bug 和问题时，团队会有一点参与，但大体上我们是开个 issue 然后等着被解决。我很想改变这种局面，而团队里不是我一个人想改。于是我们开始更认真地努力，开 issue 时带上 PR。这把整个团队推向了更深入地参与 OTel。我自己最终也更深地卷入 OTel，现在我是 Host Metrics Receiver 的 code owner——这对我们很重要，我能投入更多时间确保它对所有人都好用，而不仅仅是修我们自己的问题。

**Christos Markou：** 我最早是被邀请参与 OpenTelemetry 的，帮 Elastic Common Schema 捐赠给 OpenTelemetry，具体是规范和语义约定部分。从那以后我越来越多地参与其他项目，比如 Collector。现在我主要聚焦于语义约定和 OpenTelemetry Collector，特别是 Collector contrib 项目。

**Reese Lee：** 我是在 New Relic 与 OpenTelemetry 结缘的。最早接触是通过一些支持工单，来自我们一些采用了 OpenTelemetry 的客户。之后我有幸加入公司专门的 OpenTelemetry 团队，担任开发者关系工程师。那是在 2021 年 11 月。此后不久我就融入了 OpenTelemetry 社区。其实我之前的主管 Sharr Creeden，是她牵头建立了当时的 End User Working Group，现在它已成长为 End User SIG。

### 3- OpenTelemetry 如何帮助了你？

**Hazel Weakly：** OpenTelemetry 在我工作过的组织里非常有用，因为它让你可以把不同厂商、不同工具、各种中间环节串联起来。对我来说最大的好处是：我能把公司里这些不同的知识碎片——不一定是信号，而是各种上下文片段——整合起来，把答案展示给人们看，无论他们是否在工程部门。这是一种全新的能力，因为过去工程部门多少是个孤岛，而如今它越来越没法继续这样。OpenTelemetry 对我意义非凡，在于它让我们的知识走出工程部门，也把工程之外的知识带进来。

**Budha Bhattacharya：** 内部效率提升了很多。我和 SRE、DevOps 团队聊时，他们在与平台各部分打交道时开心多了，管理起来也轻松。说到终端用户，他们能真正讲出它的价值。就我个人而言，布道这件事本身让我受益匪浅——在社区以不同方式参与。今年早些时候我有幸筹办了一场叫 LEAP 的小型大会——API 可观测性大会，社区里很多人得以发言，讲 OpenTelemetry 的方方面面，不仅限于工程侧，也包括决策者如何看待在自己的组织里采用 OpenTelemetry 的价值。

**Miguel Luna：** 一切始于 Elastic 决定捐赠 Elastic Common Schema，这与 OpenTelemetry 的目标天然契合——标准化可观测性，推动把遥测数据汇聚到单一标准下的效率提升。

**David Gohberg：** 我刚入行时还没有 OpenTelemetry，我得自己摸索怎么做 trace、怎么和 metric 关联、怎么做日志。如今这些工作都已被社区标准化了，新加入 OpenTelemetry 的工程师比我当年轻松多了。

**Endre Sara：** 总的来说，从应用中采集信号、用于运营环境、理解系统行为，用 OpenTelemetry 比过去那些专有插桩方案要容易得多。我觉得更有意思的是：你拿这些数据做什么？大部分信息被放进仪表盘里漂亮地、基于语义约定地呈献给人们。但我觉得最大的优势是能用软件来对数据做合理推理。

**Braydon Kains：** OpenTelemetry 对我个人帮助最大的，其实是学会了如何与一个庞大的社区打交道。我之前有过一些开源社区经验，那里普遍有一种文化：你做了贡献，就有发言权。这在开源世界很常见。但 OpenTelemetry 在推动变更方面有一套非常成熟的结构。

**Christos Markou：** 我很喜欢在 OpenTelemetry 生态里工作，因为和来自其他公司、其他团队的人一起做事，对我作为工程师帮助很大——我能看到别人是怎么做可观测性的。我一直在学，这是我非常喜欢的一点。我相信这对我的团队、对我的工作也很有帮助。我的意思是，这太棒了，我真爱开源，真爱参与开源项目。个人层面这确实很有帮助。

**Reese Lee：** OpenTelemetry 对我个人的帮助可以说非常大。在 OpenTelemetry 的开发者关系工作中，我认识了许许多多了不起的人，就是我前面提到的那些。作为我职责的一部分，我可以向不同活动投稿话题，这让我自己也能学到各种话题，并能和那些在生产中使用或亲自试用的人交流，这段体验非常美好。

### 4- 可观测性对你意味着什么？

**Hazel Weakly：** 我对可观测性的定义是：一种过程，通过它，一个人培养出提出有意义问题、获得有用答案、并根据所学有效行动的能力。我的意思是，光能算出答案还不够——你需要一遍又一遍地去做，在个人、组织、团队乃至更广的行业层面培养这种技能。随着你不断提出越来越有意义的问题、获得越来越有用的答案，你会开始形成一种跨越我们所划边界的群体学习过程，让这些边界从限制变成赋能。

**Eromosele Akhigbe：** 可观测性工程师就像是系统的医生。如果系统哪里出了问题，你需要我们能精准定位——哪里、出了什么问题，以及如何解决。这就是可观测性对我的意义。

**Budha Bhattacharya：** 可观测性对我意味着什么？有技术层面的答案，比如监控、日志、排障那一套。对我来说，它关乎理解——理解你所构建平台的“脉搏”。我常和 API 打交道，底层都是 API 平台。理解你的 API 平台的脉搏、各组件如何协同、什么在正常运转什么不在、好的坏的一起来看，这就是可观测性对我的意义。由此你才能知道什么工作、什么不工作，从而更有效地决策。

**Miguel Luna：** 监控（monitoring）意味着你知道你已知需要问的问题的答案；可观测性（observability）意味着你知道你没想到要问的问题的答案。

**Adriana Villela：** 对我来说，可观测性意味着获得对系统的洞察。这对我而言是颠覆性的，因为我人生中有很多次在调试代码——无论是作为开发者调自己的代码，还是在生产环境排查问题，却只对着日志看不明白：这和全局有什么关系？我有太多这种排障记忆——系统慢，你问管应用服务器的人能不能看下日志，答“不归我管”；问 DBA，答“不归我管”；一路问下去都没人负责，可延迟就是存在。我觉得可观测性就像揭开了那层幕布，让真正的根因暴露出来。这就是可观测性的魔力与力量。

**David Gohberg：** 当今软件工程最重要的事情是用户体验。我们的软件越来越复杂，回答“用户是如何体验我的产品”这个问题越来越难。OpenTelemetry 让我们能回答这些难题，为我们的软件提供可见性。

**Endre Sara：** 最显而易见的答案也许是采集信号。但我觉得可观测性的真正意义在于理解和推理系统的行为。光采集数据其实做不成什么。可观测性让数据变得有意义、有价值，人们能据此驱动行动与决策：我该在哪儿提升可靠性？在哪儿提升性能？在哪儿做架构调整？我觉得可观测性正是为此服务的。否则它只是一片数据湖。

**Braydon Kains：** 可观测性对我来说意味着你能知道正在发生什么。计算机是理解 0 和 1 在干什么的黑盒。作为一个人类，在计算机以极高速运转的任何时刻，你怎么才能搞明白那些 0 和 1 在做什么？所以可观测性对我而言，就是“人类版”地理解计算机在干什么。

**Christos Markou：** 对我来说，可观测性是我从大学起就一直在做的领域。它非常重要，因为运行系统时真正关键的就是你能否观察系统、知道它们是否健康。我来自基础设施背景，对基础设施而言，可观测性在成本削减方面极其重要，是不可或缺的一环。

**Reese Lee：** 可观测性对我意味着：作为各种应用和软件的终端用户，我能获得更好的体验，因为构建这些产品的公司——假设它们在用可观测性、能及时发现代码中的问题——让我作为终端用户得到了更好的体验。

### 5- OpenTelemetry 对你意味着什么？

**Hazel Weakly：** OpenTelemetry 对我来说是一种很有意思的路径：它把一些相当“资本主义”的观念——公司要盈利、想创新、人们想竞争、想开发不同解决方案——包裹到一个足够灵活的项目里，让竞争、想法、创新得以继续，而不限制可能、不让行业背上中间细节的包袱。

**Eromosele Akhigbe：** 我相信 OpenTelemetry 是可观测性的未来。3 月我开始研究 OpenTelemetry 时发现了它的潜力，决定全力以赴。我相信它是可观测性的未来，每个人都应该用它。

**Budha Bhattacharya：** OpenTelemetry 对我意味着什么？那是理解的延伸。某种意义上，技术层面的答案是：它是驱动分布式追踪的开放标准。这些都对。对我来说，它是理解的延伸——创造一种通用语言或框架，让你平台栈的不同组件协同反映整个平台的健康。这可以从工程一直延伸到业务。两者都有影响。这就是 OpenTelemetry 作为技术从业务和技术两方面带来的东西。但它也关乎社区——是整个行业走到一起、就标准达成共识，让 SRE、DevOps 组织、工具厂商、终端用户的生活都更轻松。因为有了开放标准，你的平台更灵活，有更多演进和成熟的空间，也更面向未来。这就是 OpenTelemetry 承诺的灵活与自由。

**Miguel Luna：** 对我而言它意味着一种通用语言——一个让我们都能理解：我们要采集的一切都会以相似方式、相似机制被采集。还有我们怎么命名——语义约定，我们就“叫什么”达成共同标准。这样遥测数据就是一致的、可复用的。这就是 OpenTelemetry 对我的意义。

**Adriana Villela：** OpenTelemetry 对我意味着什么？说实话它像家一样——过去两年半它就是我的家。它对我的人生是颠覆性的，因为如前所述，它是我进入开源、进入 CNCF 社区的入口。所以它对我有很个人化的色彩，远超“用于代码插桩的开放标准”这个通常的定义。它是一个可爱的社区，我们和各厂商一起工作，大家不是敌人而是朋友，因为我们朝着同一个目标努力。

**David Gohberg：** OpenTelemetry 基本上是把所有想就软件问难题的工程师的所有努力标准化的一种方式。

**Endre Sara：** OpenTelemetry 让多家厂商能协同工作、共同协作，把插桩视为一种不参与竞争的给定基础，真正把精力放在如何把这些信息转化为可执行的洞察。我认为这才是大家——厂商、终端用户——期待创新的所在。所以 OpenTelemetry 基本上是让厂商聚焦真正价值所在的赋能者。

**Braydon Kains：** OpenTelemetry 对我意味着整个行业走到一起、意识到：我们究竟在争什么？作为不同公司，我们在市场里的定位究竟在哪？我觉得我们集体意识到，信号本身并不值得拿来差异化——在这上面不达成一致对所有人都是净负面。如果我们在信号层面达成一致，所有公司就都有更多时间在数据真正有形的方面去差异化。

**Christos Markou：** 过去一年参与 OpenTelemetry，我觉得它是一个学习知识、结识同样热爱可观测性的人的好地方。这里的人真心热爱自己做的事，也确实很在行。所以它是工程师汇聚、协作、共同推动可观测性领域演进的好地方。

**Reese Lee：** OpenTelemetry 对我意味着很多——超出项目本身，以及它帮助不同组织在其技术栈中采用开源的方式。它还是一个庞大而美好的社区。我真的很享受认识维护者和终端用户。我和 OpenTelemetry 社区的很多人关系很好，这就是它对我的意义。

### 6- 你最喜爱的 OpenTelemetry 信号是什么？

**Hazel Weakly：** 我最喜爱的 OpenTelemetry 信号。我要稍微作弊一下——我的答案是：那个能给人带来最有用答案、回应他们最有意义问题的信号。

**Eromosele Akhigbe：** Traces。Traces 是我最喜爱的信号，因为它能给你一幅系统正在发生之事的完整图景，而且很容易发现错误。

**Budha Bhattacharya：** 最喜爱的 OpenTelemetry 信号——这题挺难的。我想现阶段 traces 暂时胜出，因为我一直在想各部分如何连接。我也非常关注 profiling。我觉得下次对话里它有可能逆袭，因为性能对很多组织都是大问题，尤其作为 API 网关，和各组件打交道时，我们要知道是否存在潜在瓶颈：我们自己是不是瓶颈？还有没有别的瓶颈？怎么提升性能？怎么把钱花在数字能证明的地方？这正是 profiling 在某种程度上承诺的东西。

**Miguel Luna：** 因为 Elastic 的背景，我得说是 logs。当然，logs 带来深度上下文洞察，但说到底你三样都需要：metrics 告诉你“有问题”，tracing 帮你定位“问题在哪”，logs 帮你理解“是什么问题”。

**Adriana Villela：** 我最喜爱的信号是 traces，因为我正是因 traces 而爱上可观测性和 OpenTelemetry。

**David Gohberg：** 我得说过去我从 tracing 获益最多。但最近我开始把 traces 和 metrics 关联起来，我觉得那才是黄金流。

**Endre Sara：** 我一直是分布式追踪的铁粉。它让你理解庞大的服务之间如何交互。但我越来越喜欢 profiling。它让人能更深地理解系统在不同负载、不同条件下如何表现，并据此调整、改进架构和系统规模，以应对未来负载。

**Braydon Kains：** 我现在最喜爱的信号是 logs。虽然我现在已完全浸在 OpenTelemetry 里、清楚三种信号各自的含义，但我是从 logs 入门的，因为它简单。这非常合情合理。我理解人们从“第二波可观测性”过来，觉得一切都该是 trace 或宽事件（wide events）。我看重那种价值，但我觉得 logs 不会消失。

**Christos Markou：** 我来自基础设施和系统背景，所以最喜爱 metrics。这也是我接下来几个月的个人目标：帮助稳定 system metrics 和 Kubernetes metrics 的语义约定，让 Collector 给用户更多信心——语义稳定了，大家就安心。

**Reese Lee：** 我最喜爱的信号……我想说是 traces，因为那是我进入可观测性世界时最早学到的东西，我的脑子最先理解的就是它。我真的很喜欢 trace 的瀑布图，所以就选它吧。

## 加入我们！

如果你有关于所在组织如何使用 OpenTelemetry 的故事，我们很想听！分享方式：

- 在 [CNCF Community Slack](https://communityinviter.com/apps/cloud-native/cncf) 上加入 [#otel-sig-end-user 频道](https://cloud-native.slack.com/archives/C01RT3MSWGZ)
- 参加我们的 [OTel in Practice](https://opentelemetry.io/community/end-user/otel-in-practice/) 活动
- 在 [OpenTelemetry 博客](https://opentelemetry.io/docs/contributing/blog/) 上分享你的故事
- 在 [CNCF Community Slack](https://communityinviter.com/apps/cloud-native/cncf) 上联系我们，告诉我们你还想看到什么类型的活动！

请关注 OpenTelemetry 的 [Bluesky](https://bsky.app/profile/opentelemetry.io)、[Mastodon](https://fosstodon.org/@opentelemetry) 和 [LinkedIn](https://www.linkedin.com/company/opentelemetry/)，并用 **#OpenTelemetry** 标签分享你的故事！

别忘了订阅我们的 [YouTube 频道](https://youtube.com/@otel-official) 获取更多优质 OpenTelemetry 内容！

---

## 总结

**关键结论**

- <br/感谢迄今为止所有为 OpenTelemetry 做出贡献的人，我们期待你在 2025 年及以后继续贡献！
- Henrik Rexed 提供音视频录制设备，并对原始素材做了初步剪辑
- Hazel Weakly（The Nivenly Foundation）

**行文脉络**

- 视频
- 访谈文字稿
- 加入我们！

*（本段由正文结构与核心要点自动整理。）*
