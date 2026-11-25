# CNCF 首届 Open Observability Summit 亮点回顾

> 原文标题：Highlights from CNCF’s first Open Observability Summit
> 原文链接：https://www.cncf.io/blog/2025/10/23/highlights-from-cncfs-first-open-observability-summit/
> 发布日期：2025-10-23
> 原文作者：Dotan Horovits

---

## 核心要点

- CNCF 首次举办 Open Observability Summit，与 Open Source Summit North America 衔接，填补了 Monitorama 暂停后「没有厂商中立聚会」的空缺，议题横跨 OTel、Fluent Bit、Jaeger、Prometheus。
- Fluent Bit 与 OTel Collector 的基准对比中，Fluent Bit 在部分 CPU / 内存指标上占优，OTel Collector 的可扩展性无可替代，结论落在「看场景」而非谁赢。
- Broadcom 以 OpenTelemetry 为统一层把可观测性从移动端铺到大型机（含 COBOL 遗留系统），规模达每秒 300 万 metrics 与每秒 50 万 spans，靠 Apache Kafka 做背压摄取。
- Spotify 花两年把自研 TSDB 迁到 VictoriaMetrics + Prometheus，查询速度提升 10 倍并显著降低成本。
- 生态两侧同时有新东西：Rust 重写的 Rotel 想用更小内存占用换同等可扩展性，OpenTelemetry 的 Kotlin SDK 面向 Android 且正在捐赠给 OTel。
- AI 是双向议题：一边用 AI 辅助排障与日志关联，一边要监控 GenAI 应用本身（LF AI & Data 沙箱项目 Monocle）。

## 导读

开放可观测性一直缺一场属于自己的、全行业且厂商中立的会议，CNCF 在今年把这个空位补上了。作者 Dotan Horovits 是峰会主题演讲者，他拉上内容委员会成员 Alok Bhide 与 Dynatrace 的 Henrik Rexed，在播客里逐场复盘最值得看的分享。文中出现的数字都很具体：Broadcom 每秒 300 万 metrics、Spotify 查询快 10 倍、Rotel 用 Rust 换取更可预测的内存曲线。读完你会拿到一份「这半年开源可观测性圈在关心什么」的地图，以及每条技术路线背后的取舍。

---

*本文为 Ambassador 投稿，原发于 [Medium](https://horovits.medium.com/highlights-from-cncfs-first-open-observability-summit-d42c8826d6a5)，作者 Dotan Horovits。*

开放可观测性早该有一场属于自己的、覆盖全行业且厂商中立的会议了。今年，云原生计算基金会（CNCF）终于把它办成了：首届 [Open Observability Summit](https://events.linuxfoundation.org/open-observability-summit-otel-community-day/) 把贡献者、实践者与最终用户聚在一起，整整一天的交流与协作排得满满当当。

我有幸在这场重要的活动上做了主题演讲，我的播客 [OpenObservability Talks](https://www.youtube.com/@openobservabilityTalks) 也是活动的合作伙伴。我把最新一期节目专门用来盘点这场峰会的亮点，并请来两位可观测性领域的老兵、同时也是峰会的演讲嘉宾——[Alok Bhide](https://www.linkedin.com/in/albhide/)（峰会内容委员会成员、Chronosphere 产品创新负责人）与 [Henrik Rexed](https://www.linkedin.com/in/hrexed/)（Dynatrace 开发者布道师、CNCF Ambassador、[Is It Observable](https://www.youtube.com/@isitobservable) 播客主播）。我们一起拆解了峰会的亮点。下面是回顾，完整录音可在各播客平台收听，链接见文末。

## 第一场由基金会主导的开放可观测性会议

社区要讨论开源可观测性，该在哪里碰头？市面上可观测性会议不少，但大多由这个领域的厂商主办。而 Monitorama（原文拼作 Monitorma）目前处于暂停状态，这就让我们彻底失去了一个能好好聚在一起的地方。

CNCF 在把大家聚起来这件事上做得很好，还与 Open Source Summit North America 前后衔接。Alok 是议程委员会成员，参与了 CFP 的评审与选题，他谈到议题的平衡与项目的覆盖广度：「既有奠基性的演讲，也有崭新亮眼的东西……而且横跨不同项目：OTel、Fluent Bit、Jaeger、Prometheus，全都有。」

结果是一批相当精彩的演讲，已经可以在 [CNCF 的 YouTube 频道](https://www.youtube.com/playlist?list=PLj6h78yzYM2NFT2PGItX2idBf7v8fHcy7)上看到。下面挑几个最吸引我们注意的亮点。

## Fluent Bit vs. OpenTelemetry Collector：一场基准测试的正面交锋

Henrik 在会上做了一份很有意思的基准分析，比较 Fluent Bit 与 OpenTelemetry Collector。可观测性管道里的性能讨论从来不只是学术问题——在高吞吐数据处理场景下，一点点效率差异会被规模迅速放大。

「人们常问『我该用哪个 collector』，现在我们有了一些数据来帮助回答这个问题。」Henrik 说。这份分析给出了细致的结论，甚至其中一条在他讲完之后就被他自己推翻了。尽管 Fluent Bit 在部分 CPU 与内存指标上更胜一筹，OTel Collector 提供的可扩展性却无可匹敌——所以答案一如既往：「看情况」。

这场演讲之所以突出，不只因为结果，更因为它示范了开放基准测试该怎么做：方法透明、结果可复现、对取舍有清晰呈现。完整演讲见[这里](https://www.youtube.com/watch?v=tZho5W9L_Z8)。

> 💡 **译注**：「看情况」不是敷衍，而是由两者数据模型的差异决定的。Fluent Bit 是 C 写的嵌入式事件管道，围绕「一条记录」做过滤与路由，资源开销低但抽象层薄；OTel Collector 是信号无关的 pipeline 抽象（receiver → processor → exporter，traces / metrics / logs 共用一套编排），代价是 Go runtime 与更重的对象模型，回报是自研 processor、connector、尾部采样这类扩展能力。所以那组 CPU / 内存数字只覆盖了「同一台机器处理同一份日志」这个很窄的切片；一旦场景换成 traces、metrics，或者需要自定义处理逻辑，结论很可能反转。

## 真实世界的规模：eBay 的可观测性

企业级可观测性往往意味着处理数量惊人的遥测数据，eBay 的分享难得地展示了他们如何应对。「他们处理的规模很少有公司能对标，而且他们是用开源做到的。」Henrik 说。

从创新的管道设计到数据削减策略，eBay 的 Vijay Samuel 与 Xin Wei Tang 分享的不只是架构图，还有在生产环境扩展开放可观测性的一手教训。我此前在 OpenObservability Talks 的一期节目里就请过 Vijay，他更详细地讲了 [eBay 的行星级可观测性](https://www.youtube.com/watch?v=-UsU3nRglhA&list=PLd57eY2edRXz4djMETYTm-2p8WGTdoX3D)。

我也觉得 eBay 的案例是超大规模企业使用开源可观测性的绝佳范例：当开源不完全贴合需求时，他们不是放弃，而是动手修改，并参与社区把开源做得更好。完整演讲见[这里](https://www.youtube.com/watch?v=-UsU3nRglhA)。

## 用 Kotlin SDK 把 OpenTelemetry 带到 Android

移动端可观测性一直是个公认的欠发达领域，对 Android 开发者尤其如此。正因如此，Hanson Ho 介绍 OpenTelemetry Kotlin SDK 的演讲引起了我们的注意。

「它不只是一个封装——它是完整的 SDK 实现。」Henrik 指出。这场分享讨论了移动环境的独特约束——电量、网络、存储——以及 OTel 该如何相应适配。需要说明的是，会议召开时 Kotlin SDK 还在 Embrace 的 GitHub 组织下，目前正处于捐赠给 OpenTelemetry 的过程中。完整演讲见[这里](https://www.youtube.com/watch?v=di5nhYvUh6w)。

今年早些时候我请 Hanson 上过 OpenObservability Talks，我们更宽泛地聊了[移动端可观测性以及如何用 OpenTelemetry 实现它](https://medium.com/p/2eb847c41941)。

## 深入调优 OpenTelemetry Collector

如果你在生产环境跑 OpenTelemetry Collector 却还没做过调优，那很可能白白丢掉了一部分性能。

峰会上有两场技术演讲正是讲这个：如何把 Collector 调到能扛住高吞吐管道而不出现瓶颈。队列大小、batch processor、内存管理——Yuri Oliveira 与 Alex Boten 的演讲，以及 Denton Krietz 的演讲，分别探讨了各个组件如何影响稳定性与效率。

「最棒的是，这些不是抽象的技巧——它们来自在生产环境里把东西搞坏又修好的人。」我在节目里说。正是这类演讲，帮助大家跨过从「*把*开放可观测性工具*部署起来*」到「*在规模下把它跑好*」之间的那道沟。完整演讲见[这里](https://www.youtube.com/watch?v=0d1g5ZWAc1Y)和[这里](https://www.youtube.com/watch?v=zgnY8szpKUw&list=PLj6h78yzYM2NFT2PGItX2idBf7v8fHcy7&index=15)。

## Broadcom 的端到端可观测性：从移动端到大型机

另一个亮点是 Broadcom 的用例，覆盖了从移动端到大型机的可观测性。没错——不只是 Kubernetes 和微服务，还包括 COBOL 和遗留系统。

Broadcom 的 Vashistha Kumar Singh 与 Martin Tali 展示了他们如何构建一套贯穿数十年技术栈的统一可观测性策略：以 OpenTelemetry 作为统一层，并且跑出了相当惊人的规模——他们把 OpenTelemetry 撑到每秒 300 万 metrics 与每秒 50 万 spans。这一规模是靠一条用 Apache Kafka 做背压处理的摄取管道实现的。

对拥有混合环境的组织来说——说实话，大多数企业都是——这是一个很有说服力的案例。

## Spotify 的指标迁移：从自研 TSDB 到 VictoriaMetrics 与 Prometheus

Spotify 带来了当天最引人注目的迁移故事之一：把内部时序数据库迁到 VictoriaMetrics 与 Prometheus。

Spotify 的 Lauren Roshore 详细讲了迁移的原因，以及他们用两年时间把自研时序数据库（TSDB）替换为 VictoriaMetrics 与 Prometheus 的历程。她分享了新系统的架构，以及如何做到切换平滑、干扰最小。她还展示了查询速度提升 10 倍、成本显著节省的结果。

这是一个很好的例子，说明开放标准与云原生工具可以替换老化的自研系统，哪怕是在全球最大的流媒体平台之一。完整演讲见[这里](https://www.youtube.com/watch?v=87koDlpKDR4)。

## Rotel 登场：OpenTelemetry Collector 的 Rust 替代实现

最近出现的新项目之一是 [Rotel](https://github.com/streamfold/rotel)，它是用 Rust 重写的 OpenTelemetry Collector，由 Streamfold 的维护者 Mike Heffner 与 Ray Jenkins 介绍。

「这是社区一直在要的东西——更轻量、性能更好，并且带有现代的安全保证。」Henrik 说。

Rotel 的目标是提供与 Go 版 Collector 相同的可扩展性，但内存占用更小、性能特征更可预测——这得益于 Rust 严格的内存模型。项目还很早期，但在峰会上引起了很大兴趣，在资源紧张的生产环境里可能成为一个可行的替代方案。完整演讲见[这里](https://www.youtube.com/watch?v=xeQnP8Ct7qY)。

## AI 是可观测性的热门话题

不出意外，人工智能（AI）是这次会议的焦点（前一场 Open Source Summit NA 也是如此）。Alok 举了一些很好的实际例子，说明他认为 AI 在哪些地方能帮到工程师的日常可观测性工作，例如用自然语言做日志摘要、日志关联，以及把各种工具的数据流汇到一起问跨领域的问题：「人们手里有 Cursor 之类的东西……我想把 Sentry 流进来，把 Slack 流进来……我想把这一切都汇到一起然后提问……给我一个『现在到底发生了什么』的感觉。」

除了 AI 帮我们做可观测性，AI 时代还有另一个挑战：如何监控 AI/ML 应用本身。在 GenAI 格局不断演进的背景下，这件事尤其困难。这正是 [Monocle 项目](https://github.com/monocle2ai/monocle)要解决的问题。该项目由 LF AI & Data 基金会治理，属于沙箱项目，帮助 GenAI 开发者追踪自己的应用。Monocle 支持追踪各类 GenAI 技术组件、应用框架与 LLM 托管服务。Prasad Mujumdar 在会上做了一场不错的 Monocle 入门演讲。演讲见[这里](https://www.youtube.com/watch?v=MwSAQW85FSw&list=PLj6h78yzYM2NFT2PGItX2idBf7v8fHcy7&index=21)。

想了解更多？去看 OpenObservability Talks 这一期：[Highlights from CNCF's First Open Observability Summit](https://podcasters.spotify.com/pod/show/openobservability/episodes/Highlights-from-CNCFs-First-Open-Observability-Summit---OpenObservability-Talks-S6E02-e3527k0)。

---

## 总结

- **这场峰会的意义在于「谁主办」。** 之前可观测性会议基本由厂商主办，Monitorama 又处于暂停状态，社区没有中立场地。CNCF 接手后，议程能同时容纳 OTel、Fluent Bit、Jaeger、Prometheus 的维护者，这本身就改变了讨论的基调。
- **选型争论正在从「哪个更快」转向「哪个更能扩展」。** Fluent Bit 在资源占用上确实有优势，但一旦需要自定义 processor、信号统一编排，OTel Collector 的抽象层就变成刚需；基准数字只对特定负载成立。
- **规模案例的价值在于「开源不够用怎么办」。** eBay 与 Broadcom 讲的都不是「我们用了开源」，而是「我们改了开源、把它推回社区」，这比任何宣传材料都更能说明生产可用性。
- **迁移自研 TSDB 是可行的。** Spotify 两年、10 倍查询速度、成本下降，说明 VictoriaMetrics + Prometheus 的组合已经能承接超大规模流媒体平台的指标负载。
- **AI 的两种角色容易被混淆。** 一类是「用 AI 做可观测性」（日志摘要、跨工具关联），另一类是「对 AI 做可观测性」（追踪 GenAI 应用，如 Monocle），后者的成熟度明显更低，也更缺标准。
