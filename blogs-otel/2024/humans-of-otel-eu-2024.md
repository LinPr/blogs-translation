# OpenTelemetry 的创造者 —— KubeCon EU 2024

> 原文标题：The Humans OpenTelemetry - KubeCon EU 2024
> 原文链接：<https://opentelemetry.io/blog/2024/humans-of-otel-eu-2024/>
> 发布日期：文中未注明

---

## 核心要点

- 在 2018 年末 2019 年初，我们最终决定把它们合并为如今的 OpenTelemetry
- 感谢迄今为止所有为 OpenTelemetry 做出贡献的人，我们期待你在 2024 年及以后持续贡献！
- 我不是一个优秀的开发者，所以试图以其他方式帮助项目——增加开放标准的采用，确保它处处被采用，这样我们才能推进更令人兴奋的实现
- Henrik Rexed，提供音视频录制设备并完成原始素材的初步剪辑
- Iris Dyrmishi (Miro)

## 导读

我们带着[Humans of OpenTelemetry](https://opentelemetry.io/blog/2023/humans-of-otel/)的第二期回来了，这次来自巴黎的 KubeCon EU。[Reese Lee](https://github.com/reese-lee) 和我再次采访了 OpenTelemetry 的贡献者和最终用户，了解他们如何与 OTel 结缘：（全文分 2 个小节展开。）

---

- [Iris Dyrmishi (Miro)](https://www.linkedin.com/in/iris-dyrmishi-b15a9a164/)
- [Severin Neumann (Cisco)](https://github.com/svrnm)
- [Kayla Reopelle (New Relic)](https://github.com/kaylareopelle)
- [Morgan McLean (Splunk)](https://github.com/mtwo)
- [Henrik Rexed (Dynatrace)](https://github.com/henrikrexed)
- [Vijay Samuel (eBay)](https://github.com/ccaraman)
- [Daniel Gomez Blanco (Skyscanner)](https://github.com/danielgblanco)
- [Doug Odegaard (ServiceNow)](https://github.com/dodegaard)
- [Adnan Rahić (Tracetest)](https://github.com/adnanrahic)
- [Rynn Mancuso (Honeycomb)](https://github.com/musingvirtual)

另特别感谢：

- [Reese Lee](https://github.com/reese-lee)，我的联合采访者
- [Henrik Rexed](https://github.com/henrikrexed)，提供音视频录制设备并完成原始素材的初步剪辑
- [Zhu Jiekun](https://github.com/jiekun)，协助使用自己的相机拍摄

你可以在这里观看完整录像：

<div style="position: relative; padding-bottom: 56.25%; height: 0; overflow: hidden;">
			<iframe allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share; fullscreen" loading="eager" referrerpolicy="strict-origin-when-cross-origin" src="https://www.youtube.com/embed/bsfMECwmsm0?autoplay=0&amp;controls=1&amp;end=0&amp;loop=0&amp;mute=0&amp;start=0" style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; border:0;" title="YouTube video"></iframe>
		</div>

感谢迄今为止所有为 OpenTelemetry 做出贡献的人，我们期待你在 2024 年及以后持续贡献！

## 访谈实录

如果你更喜欢阅读，请查看下方我们的对话实录。

### 1 - 走近 OTel 的创造者们

**IRIS DYRMISHI：** 我是 Iris Dyrmishi，Miro 的高级可观测性工程师。我的职业生活全都围绕可观测性。我搭建了一个可观测性平台，为 Miro 的工程团队提供工具来监控、观察并充分发挥他们应用的价值。

**SEVERIN NEUMANN：** 我是 Severin Neumann，在 Cisco 的开源项目办公室工作，我是 OpenTelemetry 治理委员会成员，也是 OpenTelemetry 文档的 co-maintainer 之一。

**KAYLA REOPELLE：** 我是 Kayla Reopelle，在 New Relic 工作，为 OpenTelemetry Ruby 项目做贡献。

**MORGAN MCLEAN：** 我是 Morgan McLean，Splunk 的产品管理总监。我从 OpenTelemetry 第一天起就在这里，是项目的 co-founder 之一，也是治理委员会成员。我在 OTel 里做什么？方方面面。早期真的是什么都做，我和 Ted 以及其他人身兼数职。最近我参与了 traces、metrics 1.0 和去年 logs 1.0 的发布。现在我在做 profiling 以及 OpenTelemetry 向主机计算领域的扩展。

> 💡 **译注**：Profiling（性能分析）是 OpenTelemetry 继 traces、metrics、logs 之后新增的第四类 Signal（信号），通过持续采样程序调用栈来刻画 CPU/内存资源消耗分布。OpenTelemetry 的目标是让所有四类信号都成为一等公民。

**HENRIK REXED：** 我是 Henrik Rexed，Dynatrace 的云原生倡导者。我热衷于可观测性和性能，致力于通过提供入门内容来帮助社区。

**VIJAY SAMUEL：** 我是 Vijay Samuel，在 eBay 负责可观测性平台的架构工作。

**DANIEL GOMEZ BLANCO：** 我是 Daniel Gomez Blanco，Skyscanner 的首席工程师，也是 OpenTelemetry 治理委员会成员。

**DOUG ODEGAARD：** 我是 Doug Odegaard，ServiceNow Cloud Observability 的高级解决方案架构师，也就是之前的 Lightstep。在此之前我作为客户使用 OpenTelemetry 已有好几年。

**ADNAN RAHIĆ：** 嘿，我是 Adnan。我在 Tracetest 担任开发者倡导者，关于 OpenTelemetry 什么都做一点。我是文档、博客和 demo 的贡献者之一。

**RYNN MANCUSO：** 我是 Rynn Mancuso，在 Honeycomb.io 工作，是 End User SIG 的 maintainer 之一。

### 2 - 可观测性对你意味着什么？

**IRIS DYRMISHI：** 可观测性对我意味着什么？可观测性是我人生中最大的热情所在，也是我的职业方向。当你刚入行时你对它并不感兴趣，因为你一无所知。学校里不教，技术社区也不怎么推广。但当你发现它时会说："哇，这太棒了！"我们确实在做出改变，帮助团队充分发挥产品的价值。

**SEVERIN NEUMANN：** 我认为可观测性是一个巨大的变革，尤其是相对于过去几年我们在 APM 领域所做的。我在 AppDynamics 工作过很长时间，向客户销售 APM agent，提供了很多如今可观测性所承诺的东西。但我看到的可观测性的最大变化是它走向了每个人——把我们过去做的事变得人人可用。我们正在从"在你的应用里加个编译后 agent"转向"让原生可观测性成为开发者和运维团队在所有组织中都能使用的东西"。

**KAYLA REOPELLE：** 对我来说可观测性意味着安心——拥有可以依赖的东西来看发生了什么、出了什么错。我觉得可观测性也是一种让你与客户和用户建立技术联系的方式，你能看到他们与软件交互的方式，而不只是你自己交互的方式。

**MORGAN MCLEAN：** 对我来说可观测性超越了计算机行业本身。它是洞察某事物、理解它如何运作、正在做什么的能力，从而在它出问题时能更快修复。当然当我们谈论这个行业中的遥测时，可观测性经典意义上指对后端基础设施和应用的可见性。令人兴奋的是，我认为它正在扩展。通过 OpenTelemetry 我们正推进到客户端应用、主机系统。所以它实际上是对任何影响你业务的系统、任何技术系统的可见性。

**HENRIK REXED：** 人们提到可观测性时常说它是旧名称"监控"的替代品。但对我而言它不仅仅是监控——监控只是看某个东西，而可观测性是拥有足够的信息来理解某个情况。如果只看指标，你只是猜测可能出了什么问题，但你并不理解。拥有日志、事件、异常、traces、profiling 等更多信息维度，最后把它们全部组合在一起，你才能说"我明白了，这是我的问题，我可以解决它"。

**VIJAY SAMUEL：** 我属于 eBay 内部所谓的站点工程组织，我们的目标是确保能观察站点上发生的一切并确保高可用性。所以基本上，可观测性意味着知道站点是否正常运行，因为这就是我在那里的原因。

**DANIEL GOMEZ BLANCO：** 对我来说可观测性是一种理解我们系统内部正在发生什么的方式。我们运行着相当复杂的系统，需要了解它们内部的运转情况才能最终为最终用户提供良好的体验。

**DOUG ODEGAARD：** 我做了多年全栈开发者，后来加入了一个事件响应团队做事件追踪和问题排查。这让我意识到我们多么需要可观测性——在那么多不同的屏幕之间查找问题有多么困难。

**ADNAN RAHIĆ：** 可观测性对我来说是真正看到系统中正在发生什么的方式。它让你不必整晚熬夜试图搞清楚出了什么错。随着 OpenTelemetry 和近几年 tracing 的兴起，我们目前拥有的可能性达到了历史最高点。我真的很高兴能成为这个项目的一部分，也很高兴看到它正以这样的速度增长。

**RYNN MANCUSO：** 对我来说，可观测性意味着能够向我们的系统提出更深层次的问题——不只是对已见的紧急情况发出告警，而是能够走进未知领域，理解复杂系统是如何运作的。

### 3 - OpenTelemetry 对你意味着什么？

**IRIS DYRMISHI：** OpenTelemetry 是让可观测性再次伟大的工具。随着 OpenTelemetry 越来越受欢迎，它允许遥测信号的中心化、语义约定，总体上帮助可观测性团队和工程团队更加关注可观测性并把它做得更好。

**SEVERIN NEUMANN：** OpenTelemetry 是实现可观测性的载体。我几年前加入 OpenTelemetry 社区是因为我对"把可观测性带给每个人"这个理念感到好奇。我认为我们做得非常好。现在它对我还意味着一个令人惊叹的社区——在 KubeCon 这里我遇到了很多只在对话中认识的人，现在可以面对面交流了。

**KAYLA REOPELLE：** OpenTelemetry 对我来说像是一个社区努力，把已有的插桩最佳实践汇集到一个群体中让所有人受益。我们作为不同的 agent 工程师学到了很多，但从产品用户那里也有很多可学。OpenTelemetry 很好地把可观测性专家和语言专家聚在一起，做出对每个人都有意义的东西。

**MORGAN MCLEAN：** OpenTelemetry 是我的宝贝，我为创建这个项目投入了大量心血。无聊的答案是：它从你的基础设施、服务、客户端中提取 metrics、traces、logs、profiles 等信号，使它们可观测、可在后端处理。但对于我们这些长期在社区里的人来说，OTel 也是一个非常美好的开源社区，是我乐于参与的东西。

**HENRIK REXED：** OpenTelemetry 对我意味着未来。因为拥有一个开放标准，我们就有幸拥有一个通用格式，适用于市场上的所有解决方案。这种通用格式将为各行各业、各厂商和各种解决方案打开用例。很多人在谈论 AI 无处不在、机器学习之类，但我觉得这和 Tesla 一样——当你驾驶 Tesla 时，它基于传感器测量的数据做决策。如果没有那些传感器和测量，你就无法做出正确的决策。我认为可观测性数据也是未来现代应用实现的赋能者。

**VIJAY SAMUEL：** OpenTelemetry 是面向未来的可观测性标准，非常重要。在过去几年的可观测性旅程中，我们一直在寻找像 Prometheus 等开放标准。现在至少在数据采集和收集方面，有了所有人都可以采用的统一标准。我认为这对长远来说非常强大。

**DANIEL GOMEZ BLANCO：** OpenTelemetry 把人们聚集在一起，用一种语言、一种思考遥测的方式把大家凝聚起来。人类语言已经够难理解彼此了，而 OpenTelemetry 在技术层面把大家统一到一种思考遥测、思考如何观察系统的方式上。

**DOUG ODEGAARD：** 对我来说，OpenTelemetry 让产品团队和基础设施团队的工作更轻松，改善客户体验，让整体工作体验更好。

**ADNAN RAHIĆ：** OpenTelemetry 是可观测性的未来。我们看到很多公司和厂商转向 OpenTelemetry 优先的心态——你可以用一套库、一个工具收集所有遥测信号。这正是它本该有的样子。你不再被锁定在一个工具、一个厂商、一个云提供商上。

**RYNN MANCUSO：** OpenTelemetry 是一个插桩协议，帮助我们提出关于可观测性的更详细问题，因为它从多种灵活类型的系统收集多种信号。人们监控从 Kubernetes 控制平面到本地物理系统的一切。它是一门非常灵活的语言，还拥有一个在疫情期间走到一起、构建出真正特别之物的美丽人类社区。

### 4 - 你是如何与 OpenTelemetry 结缘的？

**IRIS DYRMISHI：** 我在一个节奏非常快的可观测性团队工作，维护着很多工具，但没有约定、没有中心化、在后端和厂商中立方面也不够灵活。我们发现了 OpenTelemetry 这个工具，试了一下效果非常好。一年多以后的今天，我正在推动第二个项目向 OpenTelemetry 迁移。

**SEVERIN NEUMANN：** 几年前我在 AppDynamics 做领域架构师，是 Node.js、Python 等语言的专家。当时总有关于 OpenTelemetry 的讨论——我们是否应该把它集成到产品中。我想了解更多，而了解开源技术的好方法就是参与其中。我先参与了 JavaScript，后来意识到做文档是深入了解 OpenTelemetry 的好途径，于是成了文档 maintainer。

**KAYLA REOPELLE：** 去年春天 New Relic 让我看看 OpenTelemetry Ruby 项目的现状。我也在 New Relic Ruby agent 团队做工程师，这给了我参与项目的机会。我发现 Ruby 的很多信号还不稳定，所以我的很多工作集中在让 Ruby 的 logs 和 metrics 达到稳定。

**MORGAN MCLEAN：** 我在 Google 做可观测性产品——tracing、profiling、debugging 等。我们在 tracing 中遇到的一个挑战是从用户应用中获取数据。这非常非常难，需要集成成千上万的软件。没有哪个团队、哪个公司能独自维护这些。所以我们想做开源的东西。当时有另一个差不多同期启动的项目叫 OpenTracing，我们启动了 OpenCensus。

这些项目之间存在一些分歧，限制了各自的成功。我领导 OpenCensus，Ted 和 Dan 等人领导 OpenTracing。在 2018 年末 2019 年初，我们最终决定把它们合并为如今的 OpenTelemetry。从那以后我就一直参与其中，现在在 Splunk 工作，不同公司但做类似的事。

**HENRIK REXED：** 我加入 Dynatrace 时看到了他们的厂商 agent OneAgent，也看到了 OpenTelemetry 的运动。从性能背景出发，我觉得一个开放标准令人兴奋——之前我为一个客户做日志收集、处理和机器学习的项目时就在想：如果有一个通用标准该多好。于是我决定加入这个项目，开始制作内容帮助社区入门。

我不是一个优秀的开发者，所以试图以其他方式帮助项目——增加开放标准的采用，确保它处处被采用，这样我们才能推进更令人兴奋的实现。

**VIJAY SAMUEL：** 几年前我开始参与有两个原因。一是我们想在公司内引入 tracing，当时 OpenTracing 和 OpenCensus 正在融合为 OpenTelemetry，我们开始评估。既然要迁移到 OpenTelemetry 做 tracing，我也一并把 metrics 收集迁移了过来。

**DANIEL GOMEZ BLANCO：** 我通过在 Skyscanner 作为最终用户的工作参与其中。疫情期间我们需要简化基础设施以及遥测数据的采集、处理和导出方式。作为可观测性负责人，我更多参与了社区方面，与所有最终用户互动，结识想要解决同样问题、寻找通用方案的人。

**DOUG ODEGAARD：** 在之前的职位上我受雇开发可观测性软件，自己写告警管理等各种东西。工作量太大了，我觉得一定有更简单的方式。当我发现 OpenTelemetry 时简直如获至宝——公司可以借此向前发展，也不必太担心数据存储。我最初是作为客户参与的，大约三四年前，那时 OpenTelemetry 还在初期。我参加 SIG 电话会议，有 Google、Microsoft 的人，还有我这个来自美国小型金融科技公司的人。他们很高兴有最终用户参与。后来我转到厂商这边工作，现在为像我当年那样的客户实施这些系统——算是回馈。

**ADNAN RAHIĆ：** 我们从给博客贡献开始，也给文档做了一些贡献。团队每天都会抽几分钟看看 OpenTelemetry 项目，找方式贡献。

**RYNN MANCUSO：** 我之前在一家可观测性公司做市场，但他们不让我参与开源。我真心相信开源——在 Mozilla 和 Wikimedia 工作过，从战略角度相信这是前进方向。所以一旦我转到一家允许我参与的公司，我就立刻投入了。现在我在 Honeycomb。很高兴在头三个月我就成了 project member，开始和 End User Working Group 一起工作，并和其他人一起把它发展成 SIG 及其现有的所有项目。

### 5 - 你最喜欢的遥测信号是什么？

**IRIS DYRMISHI：** Tracing 是我最喜欢的信号。

**SEVERIN NEUMANN：** 我现在最喜欢的信号是 profiling，因为我认为它真正弥合了可观测性中的一个巨大空白。我来自 APM 领域，现在当我和使用 APM 产品的人交流时他们会问："OpenTelemetry 有代码级可见性吗？我的商业 agent 能给我出错的那行代码。"而这正是 profiling 能提供的。所以我非常非常兴奋。

**KAYLA REOPELLE：** 选一个最喜欢的信号对我来说有点难。我非常喜欢 traces 的力量——traces 能以非常有意义的方式讲故事。但另一方面我沉浸于 logs，试图让 logs 与 spans 和 traces 有更多关联，所以我对 logs 也有偏爱。

**MORGAN MCLEAN：** 我偏向分布式 traces，因为这是项目起步的地方，早期很多价值也在这里。没有人真正在做标准化的分布式 trace 收集。我也偏爱 logs——去年发布的——因为我在 OTel 的很多领域都有参与，而 logs 是我早期深入参与核心规范制定的领域之一。看到它发布非常令人激动。还有 profiles，因为这是我目前在做的。多年前我在 Google 启动了世界上第一个分布式持续 profiling 产品——Google Cloud Profiling/Stackdriver Profiling。Profiling 一直是个小众领域，但我认为通过 OTel，今年晚些我们推出 profiles 的完整支持后，情况将改变。

> 💡 **译注**：Continuous Profiling（持续性能分析）通过定期采样程序调用栈来刻画各函数的 CPU/内存消耗分布，帮助快速定位热点代码。它弥补了 traces、metrics、logs 无法精确到代码行级别的空白。

**HENRIK REXED：** 当人们问我你最喜欢的孩子是谁时，我通常说我没有最喜欢的孩子——我的孩子都很棒。我喜欢 traces 因为有时它帮你理解哪里变慢了；我喜欢 metrics 因为作为性能工程师我经常用；我喜欢 logs 因为 logs 没有采样。我不认为我有最喜欢的信号——根据需要选择最合适的那个。不过从瓦伦西亚以来我一直期待的是 continuous profiling——如果某处有问题，profiling 会非常有帮助。

**VIJAY SAMUEL：** 我完全偏向 metrics。我认为 metrics 是最强大的信号。只要你在插桩上想清楚，确保发送到平台的粒度和基数合适，你就能在异常检测、机器学习等方面做到非常强大的事情。

> 💡 **译注**：Cardinality（基数）在 metrics 语境下指一个指标标签（label）的唯一值数量。高基数（如每个请求的 user_id 都作为一个标签值）会导致指标存储膨胀，是 metrics 可观测性中的经典陷阱。

**DANIEL GOMEZ BLANCO：** 我得说是 traces，因为它给你上下文。traces 为所有其他信号提供关联的骨干。但我也认为当前 metrics 的 API 设计如此强大，让我重新爱上了 metrics——我们把插桩和测量与指标聚合解耦的方式非常强大和丰富。

**DOUG ODEGAARD：** 我最喜欢的信号，我得说偏向 traces，因为做了这么久软件开发，traces 是第一个让我兴奋的东西——尤其是我知道调试是什么感觉。但在事件中需要快速聚焦时 traces 也非常有用。我也喜欢把 trace ID 和 span ID 发到 logs 里，这逐渐成了我第二喜欢的。

**ADNAN RAHIĆ：** 我最喜欢的信号是 traces。我说是 traces。我最喜欢的歌手是 Ed Sheeran。

**RYNN MANCUSO：** 我最喜欢的信号？我在 Honeycomb 工作，所以从组织上我有义务说 traces 是我最喜欢的信号。

## 加入我们！

如果你有关于在组织中如何使用 OpenTelemetry 的故事想分享，我们很乐意聆听！分享方式：

- 加入 [CNCF 社区 Slack](https://communityinviter.com/apps/cloud-native/cncf) 的 [#otel-sig-end-user 频道](https://cloud-native.slack.com/archives/C01RT3MSWGZ)
- 参与我们的 [OTel in Practice](https://opentelemetry.io/community/end-user/otel-in-practice/) 线上分享
- 在 [OpenTelemetry 博客](https://opentelemetry.io/docs/contributing/blog/)上分享你的故事
- 在 [CNCF 社区 Slack](https://communityinviter.com/apps/cloud-native/cncf) 上联系我们，告诉我们你还想看到什么类型的活动！

请务必在 [Mastodon](https://fosstodon.org/@opentelemetry) 和 [LinkedIn](https://www.linkedin.com/company/opentelemetry/) 上关注 OpenTelemetry，并使用 **#OpenTelemetry** 标签分享你的故事！

别忘了订阅我们的 [YouTube 频道](https://youtube.com/@otel-official) 获取更多精彩的 OpenTelemetry 内容！

---

## 总结

**关键结论**

- 在 2018 年末 2019 年初，我们最终决定把它们合并为如今的 OpenTelemetry
- 感谢迄今为止所有为 OpenTelemetry 做出贡献的人，我们期待你在 2024 年及以后持续贡献！
- 我不是一个优秀的开发者，所以试图以其他方式帮助项目——增加开放标准的采用，确保它处处被采用，这样我们才能推进更令人兴奋的实现

**行文脉络**

- 访谈实录
- 加入我们！

*（本段由正文结构与核心要点自动整理。）*
