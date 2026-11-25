# 让可观测性更顺滑：查询语言标准化的征途

> 原文标题：Streamlining observability: the journey towards query language standardization
> 原文链接：https://www.cncf.io/blog/2023/08/03/streamlining-observability-the-journey-towards-query-language-standardization/
> 发布日期：2023-08-03

---

## 核心要点

- CNCF 可观测性 TAG 下新成立了「可观测性查询标准工作组」（Observability Query Standard Working Group），由 eBay 的 Vijay Samuel 与 Netflix 的 Chris Larsen 牵头，目前处于早期阶段、公开征集参与者。
- 痛点在于每种信号各有一套 DSL：日志用 Lucene / LogQL，指标用 PromQL / InfluxQL，链路用 Jaeger / TraceQL，约定与 API 各不相同。
- eBay 内部有数千个 dashboard；一旦把自己绑到某个项目的公开接口上，而该项目失去贡献者，迁移成本和全部 dashboard 的重写就落在自己头上。
- 工作组不做强制规范，先调研语言作者与终端用户、建立「痛点数据库」，再给出类似 SQL 之于数据库那样的推荐。
- 数据摄入侧已经有标准，缺的是查询侧；标准化同时要解决跨厂商查询的互操作。
- 参与方式：Zoom 例会加 CNCF Slack 的 `#obs-query-standard-wg` 频道，仓库在 `cncf/tag-observability`。

## 导读

这篇是 OpenObservability Talks 一期播客的整理稿，主持人 Dotan Horovits 与 eBay 可观测性架构师 Vijay Samuel 聊了「可观测性查询语言该不该统一、怎么统一」。起点是一个很具体的工程账：eBay 有数千个 dashboard，每绑一种查询语言就是一次单向投入，项目没人维护时迁移代价由用户承担。文章交代了工作组为什么设在 CNCF 可观测性 TAG 下、为什么先做调研而不是先写规范，以及普通人怎么参与。它不是技术方案，而是一份「标准化倡议的现状快照」。

---

在阿姆斯特丹的 KubeCon Europe 2023 上，我参加过的最吸引人的一场讨论，主题是可观测性查询语言的标准化。这个查询语言标准的目标，是为日志、指标、链路以及其他相关信号提供一种统一的查询方式。

这场对话点明了一个迫切的需求：现有的查询语言实在太多，必须有一种标准化的做法来应对它带来的麻烦。几个月前我在阿姆斯特丹[从 KubeCon 现场](https://www.linkedin.com/feed/update/urn:li:activity:7058390559974916096?updateEntityUrn=urn%253Ali%253Afs_feedUpdate%253A%2528V2%252Curn%253Ali%253Aactivity%253A7058390559974916096%2529)分享过其中一部分内容。但随着这项倡议发展成一个独立的工作组，我想和它背后的人再深入聊聊这个话题。

在最新一期的 OpenObservability Talks 里，我请到了 eBay 的可观测性架构师 Vijay Samuel。对话涉及很多话题，我们聊了可观测性在 eBay 是如何演进的，但重点深入了这项新的查询语言标准化工作背后的动机，以及它在云原生计算基金会（CNCF）下新成立的工作组——由 Vijay 与来自 Netflix 的 Chris Larsen 共同牵头。

## 查询语言多样性给可观测性带来的困扰

可观测性领域使用的查询语言五花八门，这给 DevOps 从业者造成了一个显著的痛点。在 Lucene 和 LogQL（日志）、PromQL 和 InfluxQL（指标）、Jaeger 和 TraceQL（链路）以及其他语言与遥测信号之间来回切换，既笨重又拖累生产力。这些语言在约定上也差异巨大，各自使用不同的 DSL（领域特定语言）和 API，进一步放大了分歧。

在 eBay 这样的大型组织里，有数千个 dashboard 在跑，语言之间的迁移任务就更让人望而生畏。缺少一种标准语言，让保持一致性和适应技术变化都变得困难。

「每次你把自己嫁给某个项目的公开接口，一旦这个项目因为某种原因没有贡献者了，你基本上就卡住了，得想办法迁到另一个项目，还得把那边所有 dashboard 一起迁过去，」Vijay 说。

通过引入统一的查询语言标准，组织可以在日志、指标和链路之间获得一致的体验，缓解语言多样性带来的挑战。

## 实现与厂商无关的互操作与查询标准化

推动统一查询语言的另一个关键因素，是不同可观测性提供商之间需要互操作。

组织常常根据各家所长，在不同场景下使用多家提供商。但这些提供商之间缺少一种通用的查询语言，成了无缝集成的障碍。

标准化的查询语言能让从各家提供商取数变得顺畅，保证互操作性，也让跨系统的协作更可行。更进一步，一种被广泛采用的查询语言会成为整个可观测性社区的标准，促成一致的做法，并简化工具与框架的开发。

我也相信，这样一项倡议要想成功、成为被广泛采用的标准，它应该从终端用户和他们的实际需求中生长出来。很高兴看到这项新倡议由 eBay 和 Netflix 两家重量级终端用户超大规模厂商推动，也希望更多终端用户加入进来，与在自家工具里实现查询语言的可观测性厂商一起推进。

## 可观测性查询标准工作组

为应对这些挑战，可观测性查询标准工作组（Observability Query Standard Working Group）在 CNCF 的可观测性技术咨询组（TAG）下成立。这个新成立的工作组致力于协作开发一种统一的可观测性查询语言。

查询语言标准化工作组的首要目标，是深入理解可观测性领域的现状，特别是从查询的角度。数据摄入侧已经有一些标准，但查询侧因为可选语言太多而缺乏一致性。当不同系统依赖不同的查询语言时，兼容性就成了主要挑战。

> 💡 **译注**：摄入侧能标准化、查询侧不能，原因在数据模型而不在工程能力。OTLP 只需要约定「一条 span/metric 长什么样」，把复杂性推给接收端；查询语言却必须直接暴露各信号的语义差异——日志是无 schema 的行、指标是带标签的时序点、链路是跨服务的图。想让一条语句同时查三种信号，就得先定义它们在同一个语义空间里如何对齐，而这恰恰是各家产品差异化的地方，也是标准化最难的部分。

为克服这一点，工作组希望汇集开源社区的反馈。

「思路是调研那些语言作者和终端用户，看看痛点在哪里、某些语言里哪些做法有效、哪些无效，」Vijay 说。「我们想把这些信息汇总成一个数据库，它有可能被用来形成一份推荐。」

通过建立这样一个全面的信息库，工作组希望给出类似 SQL 之于数据库那样的推荐，让可观测性的做法更顺畅。

由于工作组仍处于早期阶段，有兴趣的人有充分的机会参与贡献。工作组通过 Zoom 定期开会，并在 [CNCF Slack](https://slack.cncf.io/) 上维护 `#obs-query-standard-wg` 频道。加入这项协作，你就能参与塑造可观测性查询标准的未来。更多信息可以在工作组的 GitHub [页面](https://github.com/cncf/tag-observability/blob/main/working-groups/query-standardization.md)和章程里找到。

如果你对这个话题有热情，考虑加入可观测性查询标准工作组。

「我强烈建议你、也欢迎你加入工作组，这样我们才能以有意义的方式解决这个问题，把整个可观测性社区带到下一个层次，」Vijay 说。

想了解更多？看看 OpenObservability Talks 的最新一期：eBay 用开源走向星球级可观测性的历程，见 [Spotify](https://open.spotify.com/episode/2mc2TfLirCAVp1cJuiE8KX)、[Apple Podcast](https://podcasts.apple.com/gb/podcast/ebays-journey-to-planet-scale-observability-with-open/id1521240652?i=1000618713336)，或其他[播客应用](https://podcasters.spotify.com/pod/show/openobservability/episodes/eBays-Journey-to-Planet-Scale-Observability-with-Open-Source---OpenObservability-Talks-S4E01-e25ijg3)。

---

## 总结

1. **驱动力是迁移成本，不是审美**：数千个 dashboard 一旦绑死某种查询语言，换项目的代价就是全部重写。这条经济账比「统一语法更优雅」有说服力得多，也是终端用户愿意投入的原因。
2. **先调研、后推荐，是这个工作组的现实选择**：直接写规范大概率没人实现；先产出「哪些语言里哪些做法有效」的数据库，再给推荐，路径更接近 SQL 的历史形成方式。
3. **要注意它和数据摄入标准的区别**：摄入侧（OTLP）有强制性的格式约束，查询侧的产出最多是推荐，落地取决于厂商是否愿意实现——这是一个治理属性的差异，不是技术难度的差异。
4. **终端用户牵头是关键变量**：eBay、Netflix 这类超大规模用户的采购体量足以让厂商跟进，这比厂商联盟自己推标准更容易形成事实标准。
5. **短期该看什么信号**：GitHub 上 `query-standardization.md` 的章程与范围界定、跨信号查询是否出现原型、以及主流后端是否开始在文档里对齐同一套语义。目前它还只是一个刚开始的工作组，不宜按「即将发布的规范」来预期。
