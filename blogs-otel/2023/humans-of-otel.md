# OpenTelemetry 背后的人们

> 原文标题：The Humans of OpenTelemetry
> 原文链接：<https://opentelemetry.io/blog/2023/humans-of-otel/>
> 发布日期：2023 年底

---

## 核心要点

- 访谈涵盖了三个核心问题：（1）可观测性对你意味着什么？
- （2）你何时开始参与 OTel？
- 以及一个轻松话题：你最喜欢的遥测信号是什么？
- 几乎所有受访者都选择了 Traces（追踪），认为它是最优雅、最有用的信号

## 导读

对 OpenTelemetry 来说，这是怎样的一年啊！[OTel Demo 一岁了](https://opentelemetry.io/blog/2023/demo-birthday/)、[OpenTelemetry 项目宣布 OpenTelemetry 规范正式 GA](https://youtu.be/OEGgmTNfYsU?si=ZdjNwLbGTrWIVs1D&t=288)、[基于 Trace 的测试被加入 OTel Demo](https://opentelemetry.io/blog/2023/testing-otel-demo/)、我们看到了一些[令人兴奋的](https://opentelemetry.io/blog/2023/tyk-api-gateway/)[OTel](https://opentelemetry.io/blog/2023/cloud-foundry/)[集成](https://opentelemetry.io/blog/2023/otterize-otel/)，别忘了 2023 年我们不仅有不止一场，而是**两场** Observability Days——一场在[阿姆斯特丹的 KubeCon Europe](https://shorturl.at/osHRX)，另一场在[芝加哥的 KubeCon North America](https://shorturl.at/kAEQX)。这些只是其中的部分亮点！更多内容见过往的 [OpenTelemetry in Focus](https://opentelemetry.io/blog/2023/otel-in-focus-break/)。（全文分 2 个小节展开。）

---

没有 OpenTelemetry 背后这些出色的人，这一切都不可能实现。无论你是维护者、贡献者还是实践者，我们都想让你们知道：你们所做的很重要！

因此，作为 2023 年的收官，我采访了一些参与过 OTel 的人，包括过去和现在的：

- [Tyler Yahn](https://github.com/MrAlias/)
- [Amy Tobey](https://github.com/tobert)
- [Ted Young](https://github.com/tedsuo)
- [Carter Socha](https://github.com/cartersocha)
- [Bogdan Drutu](https://github.com/bogdandrutu)
- [Constance Caramanolis](https://github.com/ccaraman)
- [Juraci Paixāo Kröhling](https://github.com/jpkrohling)
- [Jacob Aronoff](https://github.com/jaronoff97)
- [Alex Boten](https://github.com/codeboten)
- [Purvi Kanal](https://github.com/pkanal)

特别感谢 [Reese Lee](https://github.com/reese-lee) 负责摄像！

完整录像可以在这里观看：

<div style="position: relative; padding-bottom: 56.25%; height: 0; overflow: hidden;">
			<iframe allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share; fullscreen" loading="eager" referrerpolicy="strict-origin-when-cross-origin" src="https://www.youtube.com/embed/coPrhP_7lVU?autoplay=0&amp;controls=1&amp;end=0&amp;loop=0&amp;mute=0&amp;start=0" style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; border:0;" title="YouTube video"></iframe>
		</div>


<br/>感谢迄今为止每一位为 OpenTelemetry 做出贡献的人，我们期待你在 2024 年的贡献！

## 文字记录

如果你更喜欢阅读，可以查看我们对话的文字记录。

### 1- 认识 OTel 背后的人们

**TYLER YAHN**：我是 Tyler Yahn，[OpenTelemetry Go SIG](https://github.com/open-telemetry/opentelemetry-go) 的维护者。我们在那边做些[自动插桩](https://github.com/open-telemetry/opentelemetry-go-instrumentation/)和[规范](https://github.com/open-telemetry/opentelemetry-specification/)的工作。

**AMY TOBEY**：我是 Amy Tobey，Equinix 数字互联的高级首席工程师。我维护一个叫 [OTel CLI](https://github.com/equinix-labs/otel-cli) 的工具。

**ADRIANA VILLELA**：哦，你维护 OTel CLI！

**AMY TOBEY**：对，那是我的项目。它目前主要只有 Traces。我一直想实现 Logs 和 Metrics，Logs 好像最近 GA 了，所以是时候做了。但 Traces 已经非常有效，人们很喜欢它，所以我也没收到太多需求。

**ADRIANA VILLELA**：OTel CLI 属于 OpenTelemetry 吗？

**AMY TOBEY**：还不算。我在我们 Equinix Labs 的 GitHub 账户上维护它，流程不多，基本就是我加几个偶尔提 PR 的朋友，比如 Alex 等。但我考虑过把它交回社区。不过我得先回到更符合标准的状态，因为命令行里很多标准并不太适用，我在几个地方偏离了标准。这可能是合理的，我也跟 Austin 聊过。

**ADRIANA VILLELA**：嘿，我身边是 Ted Young！你好！

**TED YOUNG**：你好！

**CARTER SOCHA**：我是 Carter Socha，负责好几个事情。我是为数不多的产品经理之一，我协助启动了 [OpenTelemetry Demo](https://opentelemetry.io/docs/demo/)，也是它的维护者。我还在 [SIG security](https://github.com/open-telemetry/sig-security) 工作，帮助项目改进安全响应流程。

**BOGDAN DRUTU**：我叫 Bogdan。我刚休完陪产假回来，所以正在重新上手。之前在做什么？我做过很多事，包括 [TC](https://github.com/open-telemetry/community/blob/a1cf837e5516294ce1b5023095467b24a7ff6f44/tech-committee-charter.md?from_branch=main) 成员、[GC](https://github.com/open-telemetry/community/blob/614ece1538e6697842bc25d436d8d70ab6175808/governance-charter.md?from_branch=main) 成员、[Collector](https://github.com/open-telemetry/opentelemetry-collector) 维护者。我曾是 [Java](https://github.com/open-telemetry/opentelemetry-java) 的维护者，做了很多。

**CONSTANCE CARAMANOLIS**：嗨，我是 Constance Caramanolis。

**ADRIANA VILLELA**：我知道你参与过 OpenTelemetry，是最早的贡献者之一。讲讲你的参与经历吧。

**CONSTANCE CARAMANOLIS**：好的，我在 OpenTelemetry Collector 上工作过，贡献了代码，做了很多配置相关的事情。我也在 OpenTelemetry 治理委员会。我做了很多起步的工作，孵化流程、整体召集流程、POC、把流程建立起来、推动采用。还有不少演讲，KubeCon 演讲……

**JURACI PAIXĀO KRÖHLING**：我叫 Juraci。我是软件工程师，从事 OpenTelemetry 系统或可观测性已有多年。我来自 Tracing 背景，曾是 [Jaeger](https://www.jaegertracing.io/) 的维护者，当年是 OpenTracing 的一员，我还帮助选定了现在项目的名字。目前我是 Collector 开发者，协助 OpenTelemetry Collector 的一些组件。我也是 OpenTelemetry 治理委员会成员。

**ADRIANA VILLELA**：而且刚连任，对吧？

**JURACI PAIXĀO KRÖHLING**：我刚连任，是的。

**JACOB ARONOFF**：我叫 Jacob Aronoff，[OpenTelemetry Operator](https://github.com/open-telemetry/opentelemetry-operator) 项目的维护者。

**ALEX BOTEN**：嗨，我是 Alex，OpenTelemetry 的贡献者和维护者。我写了一本关于 OpenTelemetry 的书。其他的嘛，我做 OTel 相关的事。我是 OpenTelemetry Collector 和 [OpenTelemetry Collector Contrib](https://github.com/open-telemetry/opentelemetry-collector-contrib) 仓库的贡献者和维护者，在[配置](https://github.com/open-telemetry/opentelemetry-configuration)和安全等多个 SIG 和专项工作组花了很多时间。之前也花了不少时间维护和贡献 [Python](https://github.com/open-telemetry/opentelemetry-python)。

**PURVI KANAL**：嗨，我叫 Purvi，高级软件工程师。我职业生涯中大量与浏览器和 JavaScript 打交道。

### 2- 可观测性对你意味着什么？

**TYLER YAHN**：这是个好问题。对我个人而言，可观测性意味着：当你凌晨两点爬起来修问题时，你能把它修好。理想情况下，第二天你能再审视那段代码，找到一种让这个问题再也不发生的方法。这就是它对我的真正含义。

**AMY TOBEY**：它意味着能看东西从盒子里出来，并判断里面在发生什么。非常方便。

**TED YOUNG**：首先，它是监控……但可观测性其实是个模糊的词，它确实代表了我们在监控系统方式上的一次转变。过去的做法是：你有不同的信号，需要日志就建一个日志系统，需要指标就建一个指标系统，需要追踪但又不知道那是什么，所以就没做。过去几年我们一直在做的，尤其是在 OpenTelemetry 项目里，就是试图说明这三样东西分开是非常糟糕的，或者四样，如果你算上 profiling。

当你用这些工具时，你会把它们一起用，在它们之间来回切换。比如你根据一个指标设了告警，当告警因为错误或某种东西飙升而触发时，你下一步就想看引发告警的交易的日志。你想看某笔交易的日志。你真的希望所有日志上都钉着一个 trace ID，这样你才能查到它们。我们其实希望把这些工具一起用。

要把它们一起用，就必须让进来的数据、遥测数据是整合的，不能有三条独立的遥测流，然后在后端说“我想交叉引用”。所有遥测必须被组织成一个真正的图，你需要一个图数据结构，每个信号都是其中一部分。对我来说，这就是现代可观测性的全部意义。

它在于把所有这些数据连成图，让我们能利用机器擅长的能力，减少我们调查问题的时间。而不是“我猜这是问题，所以我去把所有日志抓过来 grep 一遍，筛到点什么”。我会自己看所有配置文件，试图弄清楚怎么回事。而你可以很快得到许多问题的答案，然后进入下一个假设。

现代可观测性为你节省的时间，我认为改变了我们实际工作的方式，这是正在进行的趋势。随着 OpenTelemetry 今年的正式 GA，tracing、metrics 和 logs 都稳定了，没错，终于，只晚了大约两年。但既然我们现在有了它，既然遥测数据内置了所有这些关联，你会开始看到新一波分析工具——既有现存的，也有新构建的——利用这种数据可用性和标准化的数据格式。你可以依赖它。

所以你可以在这种数据上构建你庞大的平台，或者构建某种只做一件事但做得极好的精品分析工具。这就是我看到的方向。这就是可观测性对我的意义。

> 💡 **译注**：Signal（信号）是 OpenTelemetry 对遥测数据类型的统称，目前包括 traces、metrics、logs、profiles 四种。

**CARTER SOCHA**：可观测性对我来说意味着……应用负责人能看到自己环境里在发生什么，并回答关于业务以及如何改进服务的相关问题。

**BOGDAN DRUTU**：可观测性如今是个被过度使用的词，但它的含义是监控并判断生产环境中何时出错的能力。

**CONSTANCE CARAMANOLIS**：可观测性意味着……它对我意味着什么？我把它当作一种工具，用来确认事情按你希望的方式运行。它让你洞察黑盒甚至白盒。我更多把它看作：你看到了一些东西，但你从中产生更多问题，然后用可观测性去弄清楚到底怎么回事。所以我喜欢把它叫做谋杀悬疑。

**JURACI PAIXĀO KRÖHLING**：这是个好问题。我不想拘泥于定义，我认为它真正的含义是：当系统出问题时，我们应该能回答或判断哪里出了错、发生了什么。无论答案来自日志、指标还是 tracing，只要我们能讲明白、能理解正在发生什么，我认为这时我们就可以说我们有了可观测性。它不是非黑即白，而是一个光谱。我不指望从第一天起就有完美的可观测性，但我期望有某种能帮我理解正在发生什么的遥测。所以遥测是一条路径，通向一个也许乌托邦式、让我们对系统了如指掌的境地。

**JACOB ARONOFF**：可观测性对我意味着……我认为可观测性是理解应用内部在发生什么。也许是你在意的代码里在发生什么。

**ALEX BOTEN**：天哪，它意味着一切。可观测性就是生活。我认为可观测性意味着，当出问题时，我能对我的系统提问，并了解正在发生什么，而不必预先知道该期待什么。我可以直接深挖数据，而我的服务插桩足够好——不是完美，但足够好——让我能弄清楚发生了什么。以及我能否把生产环境里发生的某件事在我的环境里复现出来，这样我就能改进代码，下次更好地应对。

**ADRIANA VILLELA**：我喜欢你说的“不是完美插桩”。根本不存在完美插桩这种东西，那是个谎言。就像不存在所谓“写完的代码”一样，对吧？

**ALEX BOTEN**：那也是谎言。还有“网络永远不会断”，也是谎言。

**PURVI KANAL**：哦，这是个好问题。对我来说，可观测性真正在于能与你的数据产生好奇心，并对生产系统有更多信心。能在问题出现之前就把它消灭掉。在生产环境测试是测试系统的最佳方式，因为无论别人怎么说，生产环境永远自成一体。如果你有很好的可观测性，你就能在生产环境测试。这对用户和开发者都是更好的体验。

### 3- 你何时开始参与 OTel？

**TYLER YAHN**：我是 2019 年参与的，我想。

**ADRIANA VILLELA**：哦，那算很早？

**TYLER YAHN**：很早，对，我没在最初始的会议上，但确实很早就加入了。我很喜欢写 Go，所以从那里开始。但我很快就进入了规范领域并开始在那工作，我想这源于我过去运行系统的痛点，以及作为那个凌晨两点被叫醒的人。我想要一个更好的软件解决方案，我觉得我看到了它的价值，于是跳了进来。

**ADRIANA VILLELA**：我们在痛苦和创伤中工作，对吧？

**TYLER YAHN**：对，没错。

**AMY TOBEY**：我被招进 Equinix 时，他们让我为 Equinix Metal 产品给整个栈做插桩。那是我第一年的工作。大概是三年前，那时那些花哨的自动插桩还没完成，我们要给所有系统加插桩。

**ADRIANA VILLELA**：那你是 OpenTelemetry 的早期用户。

**AMY TOBEY**：算一点吧。

**CARTER SOCHA**：我在微软的团队，至少我所在的部门，已经在 OpenTelemetry 领域做了很多事，那里似乎就是所有酷事情发生的地方。这引起了我的兴趣。然后我转到一个专注于 OpenTelemetry 的开发团队，既为外部也为内部，因为微软内部大量使用 OpenTelemetry。这就是我入行的契机。当我开始四处找能上手的地方时，我发现并没有一个真正好的、关于在真实场景中如何使用 OpenTelemetry 的范例。我觉得这是个每个厂商可能都会遇到的问题，也是我们作为社区可以一起解决的——我们确实解决了。

**ADRIANA VILLELA**：你做 OpenTelemetry 多久了？

**BOGDAN DRUTU**：从最开始。

**ADRIANA VILLELA**：比如 2019 年还是更早？

**BOGDAN DRUTU**：更早。

**ADRIANA VILLELA**：你是和 Ted 一起在……早期开始？

**BOGDAN DRUTU**：不是。其实，最初有两个相互竞争的项目合并成了 OpenTelemetry。

**ADRIANA VILLELA**：对。

**BOGDAN DRUTU**：我在另一个项目上。

**ADRIANA VILLELA**：哪个，OpenCensus？

**BOGDAN DRUTU**：对。

**PURVI KANAL**：我是在 Honeycomb 工作时开始接触 OpenTelemetry 的。我对 [OpenTelemetry JavaScript](https://github.com/open-telemetry/opentelemetry-js) 有特别的兴趣，尤其是 OpenTelemetry JavaScript 的浏览器侧。能参与其中真的很棒。

### 4- OTel 对你意味着什么？

**TYLER YAHN**：我认为 OpenTelemetry 是一个标准，是整个可观测性领域的协作。我认为它是所有插桩的前进方向。没有厂商锁定的理念，一份代码库就能始终拥有某种洞察系统的方式——我认为这是我们长期让软件变得更好的未来方向。

**AMY TOBEY**：OpenTelemetry 让我的生活更轻松，因为我可以把它和我使用的开源组件或专有组件集成。最终，所有 OpenTelemetry 数据都流向我的可观测性厂商，我可以在一个空间里看到我所有产品的 trace。

**BOGDAN DRUTU**：它是我的……灵魂项目。

**CONSTANCE CARAMANOLIS**：我对 OpenTelemetry 确实有偏爱，但我觉得它是很多不同视角最终汇到一起的良好组合，让以前困难的推进变得更容易，比如收集数据。难的部分其实是让数据有意义。它们终于走到一起了。在 metrics、traces、logs 的协作方面，结果相当不错。

**JURACI PAIXĀO KRÖHLING**：哦，这是个深刻的问题……在技术层面，OpenTelemetry 对我来说是一套工具，帮我把典型应用的遥测数据拿出来，有时也包括基础设施。OpenTelemetry 真的是我能以厂商中立方式从应用中取出数据的工具，让我能走向那个乌托邦。如果我有完美插桩，我就能到达那个乌托邦。但 OpenTelemetry 提供我逐步走向那里的工具。不过它在某个特定地方停下来，那就是数据一旦发出去，OpenTelemetry 就到此为止。之后是厂商或开源工具提供数据库、可视化工具等。在更深的层面，OpenTelemetry 是我同事所在的地方，是我多年来每天一起工作的人。这就是 OpenTelemetry 对我的意义。

**JACOB ARONOFF**：OpenTelemetry 是由大家共同支持的可观测性。它不是单个厂商，它让你做与数据发往何处无关的事情。就像你不必每次换一辆车就重新学开车，也不必根据你买的车是哪个厂商就去重新学骑车。你应该能给代码插桩，无论数据发往哪里。这就是我推销它的方式，也是我思考它的方式。

**JACOB ARONOFF**：另一个好处是，作为维护者——我们很多维护者和 approver 都在这里——我们可以协作，一起搞清楚未来几个月真正需要什么。我把它形容成夏令营。有些人你几个月没见了，嗨最近怎么样，就是这样叙旧。

**ALEX BOTEN**：嗯，OTel 太棒了。项目本身非常出色。它是第一个把一堆标准压缩成更少标准的项目之一。我们拿了 OpenCensus、OpenTracing，把 [Prometheus](https://prometheus.io/) 带上桌，[Elastic Cache 格式](https://opentelemetry.io/blog/2023/ecs-otel-semconv-convergence/)也在那里。OpenTelemetry 就是一个很棒的社区，仅此而已。通过跨越厂商边界来改善可观测性领域，这是我以前从未做过的事。我从没在一个有这么多厂商参与、这么多终端用户社区参与的开源项目里工作过，这非常棒。

**ADRIANA VILLELA**：对，这也是我个人喜欢 OpenTelemetry 的地方，每个人都很好相处，我觉得这是一种很明确的“不，我们不会偏袒某个厂商”。如果某个厂商想出风头，基本会被叫停，我觉得这很好。

**ALEX BOTEN**：我们在项目的各个层级都有很多非常好的人在推动大家朝正确方向走，我非常感激。我要向 Ted Young 致敬，尤其是他总是那样的人之一，他就在那边某处，我能看到他四处张望。他完全不知道我们在聊他。

**PURVI KANAL**：OpenTelemetry 对我来说就是社区。社区能掌握自己遥测数据的所有权，因为厂商不应该决定发送到你系统的遥测数据类型。关于你系统的可观测性，是非常贴近你系统本身的。当你被厂商锁定，或者通过厂商的插桩被锁定，就会非常受限。

### 5- 你最喜欢的遥测信号是什么？

**TYLER YAHN**：好问题。我希望我有个精妙的答案。嗯，metrics 我认识最久。但我觉得 traces 可能更亲近一些，因为你能更深入地了解操作行为。所以，我想我会选 traces。它对你来说也更自动一些。metrics 你真的得理解那些指标是什么并把它构建成某种东西。而 tracing 能仅凭它自带的结构就告诉你很多。所以我选 traces。

**AMY TOBEY**：哦，当然是 traces。

**TED YOUNG**：我最喜欢的信号……大概是 [Bat-Signal](https://en.wikipedia.org/wiki/Bat-Signal)。如果每次系统宕机那玩意儿都能亮，我就满足了。

**CARTER SOCHA**：我好像听过这个说法……而且我真心相信。traces 就是更酷的 logs，就像戴了小胡子的 logs，也许还戴了礼帽。因为本质上 span 就是一条 log，一条与 trace 关联的 log。所以我可能会说 traces，但我的备选答案是 log。

**BOGDAN DRUTU**：信号？我觉得最……我喜欢 metrics。我们确实试图改变过去 metrics 的做法，也许我们还不是最成功的，但我们在前进。但这是一次必要的改变，我觉得它改变了一些做事方式。至于 tracing，我们相对其他论文或东西没改太多，但 metrics，我觉得我们做了改变。

**CONSTANCE CARAMANOLIS**：我喜欢 traces，特别是因为你能……我最喜欢的例子是我以前在 Lyft 时……半夜被呼叫……某个服务，四层深……到处都在响。你能真正判断出，好吧，就是它引起的。而不必想太多。这就是我喜欢它的原因。它和过去我们习惯谈论的范式非常不同。

**JURACI PAIXĀO KRÖHLING**：Trace。拜托。它们太美了。不，真的，traces。

**JACOB ARONOFF**：Traces，第一。它们最容易用。上手非常简单，而且比别的有用得多。所以一路选 traces。

**ALEX BOTEN**：Traces，因为它是明显优雅的 log，而且你还能从中得出 metrics。它几乎包含了你需要的所有东西。它是有上下文关联的 metrics 和 log 的集合。太美了。它们是魔法。

**PURVI KANAL**：哦，这很简单。tracing。

## 加入我们！

如果你有关于在组织中使用 OpenTelemetry 的故事想分享，我们很想听到！分享方式：

- 在 [CNCF Community Slack](https://communityinviter.com/apps/cloud-native/cncf) 上加入 [#otel-endusers 频道](https://opentelemetry.io/community/end-user/slack-channel/)
- 加入我们每月的[终端用户讨论组电话](https://opentelemetry.io/community/end-user/discussion-group/)
- 加入我们的 [OTel in Practice](https://opentelemetry.io/community/end-user/otel-in-practice/) 会议
- 在 [OpenTelemetry 博客](https://github.com/open-telemetry/opentelemetry.io/blob/954103a7444d691db3967121f0f1cb194af1dccb/README.md#submitting-a-blog-post)上分享你的故事
- 在 [CNCF Community Slack](https://communityinvitter.com/apps/cloud-native/cncf) 上联系我们，告诉我们你想看到的其他类型的会议！

请务必在 [Mastodon](https://fosstodon.org/@opentelemetry) 和 [LinkedIn](https://www.linkedin.com/company/opentelemetry/) 上关注 OpenTelemetry，并使用 **#OpenTelemetry** 话题标签分享你的故事！

别忘了订阅我们的 [YouTube 频道](https://youtube.com/@otel-official)，获取更多精彩的 OpenTelemetry 内容！

---

## 总结

**关键结论**

- 访谈涵盖了三个核心问题：（1）可观测性对你意味着什么？
- （2）你何时开始参与 OTel？
- 以及一个轻松话题：你最喜欢的遥测信号是什么？

**行文脉络**

- 文字记录
- 加入我们！

*（本段由正文结构与核心要点自动整理。）*
