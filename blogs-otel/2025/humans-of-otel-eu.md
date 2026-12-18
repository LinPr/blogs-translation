# OpenTelemetry 中的人——KubeCon EU 2025

> 原文标题：The Humans of OpenTelemetry - KubeCon EU 2025
> 原文链接：<https://opentelemetry.io/blog/2025/humans-of-otel-eu/>
> 发布日期：文中未注明

---

## 核心要点

- 这是"Humans of OpenTelemetry"系列的第四期，在伦敦 KubeCon EU 2025 期间录制
- Reese Lee 和作者采访了 8 位 OpenTelemetry 贡献者和最终用户，了解他们如何参与 OTel、可观测性对他们的意义、以及最喜欢的遥测信号
- 他们分享了从发现 OTel 到成为维护者的旅程，以及对可观测性和 OpenTelemetry 的独特视角

## 导读

我们又回来了，这是 [Humans of OpenTelemetry](https://opentelemetry.io/blog/2024/humans-of-otel-na-2024/) 的第四期，这次来自英国伦敦的 KubeCon EU。[Reese Lee](https://github.com/reese-lee) 和我采访了 OpenTelemetry 的贡献者和终端用户，了解他们是如何与 OTel 结缘的：（全文分 2 个小节展开。）

---

我们又回来了，这是
[Humans of OpenTelemetry](https://opentelemetry.io/blog/2024/humans-of-otel-na-2024/)
的第四期，这次来自英国伦敦的 KubeCon EU。[Reese Lee](https://github.com/reese-lee) 和我采访了 OpenTelemetry 的贡献者和终端用户，了解他们是如何与 OTel 结缘的：

- [Marylia Gutierrez](https://github.com/maryliag)（Grafana Labs）
- [Adriel Perkins](https://github.com/adrielp)（Liatrio）
- [Hanson Ho](https://github.com/bidetofevil)（Embrace）
- [Jamie Danielson](https://github.com/JamieDanielson)（Honeycomb.io）
- [Mikko Viitanen](https://github.com/mviitane)（Dynatrace）
- [Damien Mathieu](https://github.com/dmathieu)（Elastic）
- [Jacob Aronoff](https://github.com/jaronoff97)（Omlet）
- [Alolita Sharma](https://github.com/alolita)（Apple）

同时特别感谢：

- [Reese Lee](https://github.com/reese-lee)，我的联合采访者
- [Henrik Rexed](https://github.com/henrikrexed)，提供录音录像设备并完成原始素材的初步剪辑

你可以在此观看完整录像：

<div style="position: relative; padding-bottom: 56.25%; height: 0; overflow: hidden;">
			<iframe allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share; fullscreen" loading="eager" referrerpolicy="strict-origin-when-cross-origin" src="https://www.youtube.com/embed/eZ3OrhxUAmU?autoplay=0&amp;controls=1&amp;end=0&amp;loop=0&amp;mute=0&amp;start=0" style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; border:0;" title="YouTube video"></iframe>
		</div>


<br/>感谢迄今为止所有为 OpenTelemetry 做出贡献的人。期待你们在 2025 年及以后继续贡献！

## 文字记录

如果你更喜欢阅读，以下是采访对话的文字记录。

### 1- 认识 OTel 的人

**MARYLIA GUTIERREZ：** 我是 Marylia Gutierrez，Grafana Labs 的 staff 软件工程师。我也在 OpenTelemetry 的几个不同工作组中工作。

**ADRIEL PERKINS：** 我是 Adriel Perkins，美国一家名为 Liatrio 的咨询公司的 principal engineer。我们既是终端用户，我也是 OpenTelemetry 项目的贡献者。我与 CNCF Ambassador Dotan Horvitz 共同担任 CI/CD SIG 的联合负责人。我们在 Collector 和规范仓库中工作。

**HANSON HO：** 我是 Hanson Ho，在 Embrace 做 Android 相关的工作，具体来说是 Android 可观测性方面的工作。

**JAMIE DANIELSON：** 我是 Jamie Danielson，Honeycomb 的工程师，从事插桩库和 OpenTelemetry 相关工作。

**MIKKO VIITANEN：** 我是 Mikko Viitanen，在 Dynatrace 担任产品经理。同时也是 OTel Demo App 的维护者。

**DAMIEN MATHIEU：** 我是 Damien Mathieu，在 OpenTelemetry 做很多事情。我是 OpenTelemetry Go 的维护者，也是 Collector 上所有 profiling 相关内容的 code owner，还是 eBPF profiler 的 approver。

**JACOB ARONOFF：** 我是 Jacob Aronoff，Omlet 的 CTO。我们是一家新创公司，专注于可观测性、遥测管道，以及广义上的 OpenTelemetry。

**ALOLITA SHARMA：** 大家好，我是 Alolita Sharma，我在 Apple 领导 AIML 的可观测性工程和可观测性基础设施。

### 2- 你是如何参与 OpenTelemetry 的？

**MARYLIA GUTIERREZ：** 我进入 OpenTelemetry 时其实已经在可观测性领域工作了一段时间，最终你会了解到 OpenTelemetry，然后发现这是一种非常棒的工作方式，且不依赖特定厂商。

**ADRIEL PERKINS：** 我第一次接触 OpenTelemetry 其实是被要求调研一个企业级可观测性方案，那时我发现了 OpenTelemetry，特别是 Collector。发现它是因为我们有来自不同地方的大量数据源，想要集中化处理以获得整体视图。这就是我初次接触 OpenTelemetry 及其 Collector 时的经历。我说，这东西真的非常非常非常酷。

**HANSON HO：** Embrace 在寻找如何更好地服务社区的方式。OpenTelemetry 作为一个开放框架，大家贡献到共同标准中，是显而易见的关注对象。当我看到它时，我觉得这太好了，这正是我们需要的。我们之前有专有 SDK 收集专有信号并发送到自己的服务器。有了 OpenTelemetry，我们能够扩展数据发送的目标到开源的开放 Collector，而不需要在 SDK 底层做大量改动。当我开始研究它时，我说，看看移动端。移动端很棒。那时除了少数例外，没有太多人关注 OpenTelemetry 的移动端领域。我觉得从我开始参与以来大约一年间，情况发展了很多，关注度也高了很多。我很高兴能参与其中。

**JAMIE DANIELSON：** 2021 年我加入 Honeycomb 时，我所在的团队开始更多地投入 OpenTelemetry，从事可观测性和插桩库方面的工作。我先是参与了 Collector 和一点 Java，然后逐渐专注于 OpenTelemetry JavaScript。过去三年我一直在那里，成为了 approver，最近又成为了项目的 maintainer。

**MIKKO VIITANEN：** 我大约三年前开始接触 OpenTelemetry，开始时给 OTel Demo App 做一些小的贡献。我发现那是学习插桩基础和一些 Collector 配置的好地方，而且 Demo App 实际上涵盖了代码和动手实践的各个方面。我觉得它非常棒。

**DAMIEN MATHIEU：** 我之前在另一家公司的可观测性团队工作，当时颇为沮丧，因为我很难说服大家。我已经确信我们不应只使用日志，还应做 tracing，因此要用 OpenTelemetry。但当时很难说服工程团队的一些人。作为 2022 年的新年决心，我决定开始关注 OpenTelemetry Go 仓库并开始贡献。然后一步一步地，一年后我找到了一份全职从事 OpenTelemetry 的工作。

**JACOB ARONOFF：** 我在之前的公司 Lightstep 开始了 OTel 之旅。我从遥测管道团队开始，与 OTel 生态系统中一些出色的贡献者合作。我从 Kubernetes 方面的 OpenTelemetry Operator 开始，负责升级 target allocator——它为 Prometheus Collector 做 scrape target 的水平分片——非常技术性，但也是生态系统中非常重要的部分。

> 💡 **译注**：target allocator 解决的是 Kubernetes 上 Prometheus 抓取的「重复劳动」问题：若每个 Collector 副本都按同一份配置抓全部 target，同一批指标会被采集 N 次；allocator 作为独立组件持有完整 target 列表，用一致性哈希把每个 target 只分给一个副本，扩缩容时只重新分配受影响的 target，避免整批抖动。它是 Operator 里最容易被忽略、却直接决定采集成本的部分。

**ALOLITA SHARMA：** 我大约六年多前开始接触 OpenTelemetry。当时我在 AWS，从最早期的 Linux 开始，我一直非常积极地参与开源项目。在云原生世界的旅程中，当我在 AWS 构建平台服务时，我们决定构建新一代的 Kubernetes 原生服务。非常令人兴奋的是，我们以团队身份参与了所有新的开源可观测性项目。当然，OpenTelemetry 处于前沿。这恰好在 OpenTracing 和 OpenCensus 合并组成 OpenTelemetry 之后，看到这个全新项目带来两个项目的贡献者合在一起，并吸引像我这样的新贡献者加入，是一个非常激动人心的变化。

### 3- 可观测性对你意味着什么？

**MARYLIA GUTIERREZ：** 可观测性对我来说意味着你能够发现那些你甚至不知道自己想知道的事情，因为你拥有大量信息。但只有信息并不代表什么，如果你不知道如何解读。正如他们所说，这个词其实来自机械工程——试图理解系统，你可以把这个概念外推到一切事物上。找到一种从系统中理解一切的方式，甚至可以把可观测性带入你的生活，理解正在发生什么。

**ADRIEL PERKINS：** 可观测性对我来说意味着什么？它让我能够发现我不知道的事情并加以改进。我一直是一个热爱持续学习和持续改进的人，可观测性正是帮助我做到这一点的工具，因为有很多我不知道的事情。我觉得我发现的越多，越意识到还有更多我不知道的。可观测性确实帮助我去发现，无论是各种应用和服务的技术层面，还是社会技术层面。我在软件开发生命周期中发现和探索的遥测数据让我成为了一名更好的工程师。它就是帮助我进行探索。

**HANSON HO：** 可观测性——简而言之，就是提出问题并获取答案，特别是那些你最初并不觉得需要问的问题，然后对这些答案采取行动。能够基于数据行动并从中学习。它不仅仅是遥测，而是通过数据理解你的系统。

**JAMIE DANIELSON：** 可观测性意味着对系统的洞察。它关乎理解你的应用如何运作、系统如何运作，对那些在问题出现之前你甚至不一定知道是否重要的东西拥有可见性。能够找到服务中的未知未知，并理解那些可能原本没有意义的事情。

**MIKKO VIITANEN：** 我好多年前就有联想……当时我在电信网络工作，可观测性真的很关键。想想你从这里打个电话到美国，电话要经过多个节点甚至多个运营商。没有可观测性，你无法定位问题。客户打电话来说，为什么我的电话断了？所以你必须有非常强大的可观测性才能发现问题所在并定位问题。

**DAMIEN MATHIEU：** 在从事可观测性工作之前，我做了很多年的 SRE 或类似角色。我也做过事件管理，当过事件指挥官。我经历过很多次试图找出根因的事件。在周日早上很难找出根因。我不希望再经历那种事了。从事可观测性工作可以确保如果我回到 SRE 或运维角色，情况会好一些。对其他人来说也会更好。

**JACOB ARONOFF：** 对我个人而言，可观测性是理解系统在任何给定时刻正在发生什么。我通常把可观测性理解为知道运行中服务器的健康状况。我用的比喻是：开车时，你面前有仪表盘，有各种仪表和测量值告诉你是否在有效操作这辆车。可观测性也是一样，只不过是为服务器，而且规模远比一辆车大得多。

**ALOLITA SHARMA：** 可观测性意义重大，因为我认为可观测性作为一门学科，尤其对云原生基础设施和应用而言，是确保应用和基础设施可观测、正常运作的关键部分。作为一名软件工程师，特别是分布式系统工程师，如果你在构建应用并使用云原生基础设施——不管是公有云还是本地 Kubernetes 基础设施——你不可避免地要处理和应对大量复杂的微服务。从第一天起就内置可观测性是绝对必要的。就目前而言，可观测性不仅仅是遥测数据的收集——我们现在有数以万亿计的 PB 级数据不仅来自应用，现在也来自模型和基础设施——还需要关注整个解决方案如何运作，包括存储、性能、分析和可视化。

### 4- OpenTelemetry 对你意味着什么？

**MARYLIA GUTIERREZ：** 对我来说，OpenTelemetry 意味着你不必依赖任何人，也关乎社区。这是一种让所有人一起工作的方式——你通常在竞争对手那里遇到的人，实际上你们在一起工作。你去开会或做结对编程，就是想看到这个社区成长。你想看到人们能够通过共同努力解决他们的问题。

**ADRIEL PERKINS：** OpenTelemetry 意味着什么？太多了，因为它做了太多事。能够接触到所有不同的部分赋予了我巨大的意义，但对我来说，它意味着在任何可观测性技术栈中的核心位置。有了 OpenTelemetry，我就能找出我需要做的确切事情，不管我用什么后端厂商。

**HANSON HO：** 我认为 OpenTelemetry 是一个让所有人一起工作的机会，大家目标可能略有不同，但在同一件事上为所有人共同实现目标。我相信拥有一个开放标准很重要，这样我们说同样的语言。我们需要一种可观测性的通用语。而不是使用那些并不增加太多价值的专有方案。说同样的语言，也许你用不同的方式组合，但让我们在词汇上达成一致，在字母上达成一致。我相信 OpenTelemetry 给了我们一个机会，让我们能够彼此理解，而不必真的站在同一平台墙后面。

**JAMIE DANIELSON：** OpenTelemetry 对我来说有点特别。我参与 OpenTelemetry 几年了，我热爱这个厂商中立标准的理念——人们可以使用它，每个人都因为标准的存在而受益，来自各地的贡献者：厂商、终端用户、社区中对它充满热情的人。就像和一群朋友在一起，大家工作努力、互相负责，尽力做好这个项目。我热爱这个理念——厂商在他们产品的功能和能力上竞争，而终端用户插桩他们的应用、获得系统可见性变得不那么困难了，如果他们想换厂商也不必处理不同的 agent。它非常开放，对人们来说更容易使用。

**MIKKO VIITANEN：** 就个人而言，我觉得 OpenTelemetry 是一个开源项目的绝佳范例。我们在一个竞争激烈的行业里，有这么多公司——超过 100 家公司——为 OTel 贡献，每天解决共同的问题并协作。这感觉真的非常了不起。我觉得它关乎社区和协作。

**DAMIEN MATHIEU：** 对我来说，我认为不仅仅是解决工程问题，全球社区真的非常友善和热情。我认为我们已经取得的成就非常了不起——对超过 15 种语言有着共同和共享的理解，而不同语言有非常不同的需求、问题和解决问题的方式。作为人类，我们能够解决这个问题，这是极其令人鼓舞的。我还想说，在当前环境下，看到多家公司——竞争对手——齐心协力构建一个共同的东西，以便大家能一起提供更好的价值，而不是固守各自的小角落，这非常罕见。这就是我认为 OpenTelemetry 的伟大之处。

**JACOB ARONOFF：** 对我来说，OpenTelemetry 是我们获取所有那些数据的方式。它是一个庞大的生态系统，大家同意应该有一种通用的方式来做这件事——全新的、面向领域的通用方式。回到开车的比喻——你不是学开日产或沃尔沃，你学的是开车。同样地，学工程时，有标准很重要，这样你不必每次去不同公司都重新学一切。对我而言，这就是 OpenTelemetry 的意义。

**ALOLITA SHARMA：** OpenTelemetry 目前在项目上有近 80 个仓库。大家可能知道，OpenTelemetry 是一个非常大的项目。它不仅是组件的集合，也是一个令人惊叹的社区，厂商和终端用户在解决技术挑战和构建最佳组件方面合作。对我来说，OpenTelemetry 不仅是为云原生应用构建采集架构的重要组成部分，也是一个令人惊叹的社区，你在其中真正看到了项目不同组件间的互操作性，以及如 OpenTelemetry 协议这样的开放标准端到端实现，这对行业来说是真正的变革者。OpenTelemetry 协议——我之所以特别提到它，是因为它真正让终端用户能够端到端构建可观测性解决方案，开箱即用，而不必考虑 metrics、logs、traces、profiles 用什么协议——我们收集的所有数据。作为一个项目和一个社区，我热爱 OpenTelemetry。我热爱我参与的所有不同部分。我专注于 Collector 贡献组件——添加集成、改进 OpenTelemetry Collector 的 operator、增加更多 metrics 和性能特性（如 operator 中的 target allocator 改进），以及致力于改进 tracing 和 logging。

### 5- 你最喜欢的 OpenTelemetry 信号是什么？

**MARYLIA GUTIERREZ：** 我最喜欢的遥测信号……我还是喜欢 metrics。我知道你们开始了解到一点 traces，但我觉得 metrics 仍然是信号的入门之道，因为它对人们来说非常简单——就是一个数字。在数字之上你可以添加属性，获得更多数据。这样人们一开始不会被巨大的 trace 或 span 吓到，而是至少能先被引入这个领域，然后再在此基础上成长。

**ADRIEL PERKINS：** 最喜欢的遥测信号。太难选了，因为它们可以组合得很好。我觉得一开始我最喜欢 metrics，因为它们是我接触 SDLC 时首先看的东西。但随着我对 traces 和 tracing 管道的深入，我意识到它们有多强大。我可以从那些 traces 中推导出任何信号，并直接嵌入其中。所以我现在不得不说，tracing 是我最喜欢的。

**HANSON HO：** Traces 确实是最强大的。所以我选它，因为你可以……对，就选 spans。用 spans。爱 spans。Span Man。

**JAMIE DANIELSON：** 我最喜欢的 OpenTelemetry 信号可能是 traces。我真的很喜欢 traces。我喜欢从应用的一个地方、一个服务开始，看一个请求端到端地从一个服务到另一个服务流动，并理解它是如何流转的——如果没有完整的关联 trace，你可能无法看到这些。所以，traces 是我最喜欢的信号。

**MIKKO VIITANEN：** 我最喜欢的遥测信号——它们都很重要，但我主要会选择分布式 traces。我觉得它特别，因为通过单一视图、单一瀑布视图，你可以轻松获得概览，定位问题。如果你的请求被拒绝，你通常可以从视图中看到是哪个服务导致了拒绝。如果你的请求返回很慢，或系统运行很慢，你可以从分布式 trace 中看到每个服务是如何叠加的。这是大量洞察。

**DAMIEN MATHIEU：** 我的同事会恨我这么说——但确实是 tracing。我这么说是因为我大量从事 profiling 工作，我的同事们确实以 profiling 为生。我认为两者都很重要。但 profiling 更像是——一切正常时你想改进——而 tracing 是——东西坏了，你需要找出原因。这大概就是我进入 OpenTelemetry 的方式，也是我的工作经验。所以 tracing 是我最喜欢的信号。

**JACOB ARONOFF：** 我最喜欢的遥测信号绝对是 tracing。在我看来，tracing 是所有世界中最好的。你可以从中推导出 metrics，推导出 logs，可以做很多非常重要的可视化，帮助你理解高层可观测目标以及可能需要做的低层调试。它是最重要的一个，我认为也是最被误解的一个。

**ALOLITA SHARMA：** 我最喜欢的遥测信号，今天我会把 metrics 和 traces 放在列表首位。之所以这么说，是因为当你实时查看可观测性时——尤其是 AI 应用等新一代应用——tracing 非常有价值，与 profiling 一起可以理解模型行为和软件应用行为。加上 metrics——通常是获取遥测和理解基础设施系统的标准方式——它提供了一种非常好的端到端可观测性视角。

## 加入我们！

如果你有关于组织如何使用 OpenTelemetry 的故事想分享，我们很乐意听到！分享方式：

- 加入
  [CNCF Community Slack](https://communityinviter.com/apps/cloud-native/cncf)
  的
  [#otel-sig-end-user 频道](https://cloud-native.slack.com/archives/C01RT3MSWGZ)
- 参加我们的 [OTel in Practice](https://opentelemetry.io/community/end-user/otel-in-practice/) 活动
- 在 [OpenTelemetry 博客](https://opentelemetry.io/docs/contributing/blog/)上分享你的故事
- 在
  [CNCF Community Slack](https://communityinviter.com/apps/cloud-native/cncf)
  联系我们，告诉我们你想看到的其他类型活动！

请务必在
[Mastodon](https://fosstodon.org/@opentelemetry)、
[Bluesky](https://bsky.app/profile/opentelemetry.io)
和
[LinkedIn](https://www.linkedin.com/company/opentelemetry/)
上关注 OpenTelemetry，并使用 **#OpenTelemetry** 话题标签分享你的故事！

别忘了订阅我们的
[YouTube 频道](https://youtube.com/@otel-official)
获取更多精彩 OpenTelemetry 内容！

---

## 总结

**关键结论**

- 这是"Humans of OpenTelemetry"系列的第四期，在伦敦 KubeCon EU 2025 期间录制
- Reese Lee 和作者采访了 8 位 OpenTelemetry 贡献者和最终用户，了解他们如何参与 OTel、可观测性对他们的意义、以及最喜欢的遥测信号
- 他们分享了从发现 OTel 到成为维护者的旅程，以及对可观测性和 OpenTelemetry 的独特视角

**行文脉络**

- 文字记录
- 加入我们！

*（本段由正文结构与核心要点自动整理。）*
