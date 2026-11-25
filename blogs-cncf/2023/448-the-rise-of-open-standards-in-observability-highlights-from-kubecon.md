# 可观测性领域开放标准的崛起：KubeCon 亮点回顾

> 原文标题：The rise of open standards in observability: highlights from KubeCon
> 原文链接：https://www.cncf.io/blog/2023/07/10/the-rise-of-open-standards-in-observability-highlights-from-kubecon/
> 发布日期：2023-07-10
> 原文作者：Dotan Horovits

---

## 核心要点

- 面向可观测性的查询语言标准（QLS）工作组于 2023-05-30 召开首次会议，由 eBay 的 Vijay Samuel 与 Netflix 的 Chris Larsen 牵头，挂在 CNCF TAG Observability 之下，目标是给出**与厂商无关**的统一查询语言，避免统一语言变成新的厂商锁定。
- Prometheus Remote-Write 协议完成 v1.0 规范并按 IETF RFC2119 正式化，官方文档已发布；这一步是为指标与时序数据跨厂商互通铺路。
- OpenCensus、OpenTracing 正式退役：OTel 已在 C++、.NET、Go、Java、JavaScript、PHP、Python 上与 OpenCensus 达到功能对等，OpenCensus 的 GitHub 仓库于 2023-07-31 归档。
- Elastic Common Schema（ECS）并入 OpenTelemetry Semantic Conventions，日志领域少了一套彼此竞争的字段标准。
- Logs 信号持续稳定化：Logs Data Model 与 Logs OTLP 于 2022-06 宣布稳定，Logs Bridge 规范在 KubeCon 前后合并，Logs API/SDK 正在推进稳定。
- OTLP 到达 **1.0.0**，同一个协议规定 traces、metrics、logs 三种信号的编码、传输与投递机制。

## 导读

今天的 IT 系统越来越碎片化：多语言并存、工具链繁杂，指标在 PromQL 里、日志在 Lucene 里、追踪在各自的私有格式里，彼此几乎不通。这篇 KubeCon 现场观察把 2023 年中围绕可观测性发生的几条标准进展串成了一条线——查询语言、指标上报、追踪 SDK、日志语义、传输协议，五处同时在向开放规范收敛。作者的判断是：真正的推动力不是厂商，而是终端用户在主导标准的方向。读完你可以知道每一项进展解决的是哪个具体的互通痛点，以及现在该不该动手迁移。

下图把这篇文章里的几项标准按「上层依赖下层」摆在一起，方便看清它们各自管的是哪一层：

{{< figure src="/images/posts/cncf/448-the-rise-of-open-standards-in-observability-highlights-from-kubecon/01-standards-layers.svg"
    caption="可观测性标准的四层版图：查询语言、语义约定、信号模型、传输协议各自在收敛，其中 OTLP 1.0 是唯一横跨 traces/metrics/logs 三种信号的底座。" >}}

---

## TL;DR 关键更新

- [面向可观测性的查询语言标准：由 eBay、Netflix 牵头的新 CNCF 工作组](#Query_Language_Standard_for_Observability)
- [标准化 Prometheus Remote-Write 协议](#Standardizing-the-Prometheus-Remote-Write-Protocol)
- [退役 OpenCensus，转向 OpenTelemetry](#Sunsetting-OpenCensus-in-Favor-of-OpenTelemetry)
- [Elastic Common Schema 并入 OpenTelemetry 日志规范](#Elastic-Common-Schema-Merge-into-OpenTelemetry)
- [OpenTelemetry Logs Bridge 规范合并，Logs API/SDK 向稳定推进](#OpenTelemetry-Logs-Bridge-Specification-merged)
- [OpenTelemetry Protocol（OTLP）到达 1.0.0 版本](#OpenTelemetry-Protocol-(OTLP)-reaches-version-1.0.0)

今天的 IT 系统比以往任何时候都更碎片化。多语言系统是常态，基础设施积木则来自一大堆工具与云服务——数据存储、Web 代理，或者别的什么功能。

在这个动态的云原生领域里，开放标准与开放规范已经成为兼容性、协作与收敛的整合驱动力——如果你愿意，可以称之为开放标准的「三个 C」（compatibility、collaboration、convergence）。这些原则让开发者和组织可以在既有方案之上继续构建，培育出活跃的生态，同时不被厂商锁定。

> 「开放标准与开放规范已成为兼容性、协作与收敛的整合驱动力——开放标准的三个 C」

在 [KubeCon](https://logz.io/blog/live-from-kubecon-insider-insights-cncf-head-of-ecosystem/) 现场，我亲眼看到开放标准与规范在 *Cloud Native Computing Foundation*（*CNCF*）的范围内如何走上舞台中央、推动可观测性前进。本文会挑出 KubeCon 期间及前后发布的几项重要更新，让更多社区成员了解并参与进来。

## 面向可观测性的查询语言标准

如今从业者被可观测性数据系统的一堆查询语言折腾得够呛，它们之间几乎没有一致性或互操作性。人们可能一会儿用 Lucene 查日志，一会儿用 PromQL 查指标，或者用类 SQL 的 InfluxQL 查指标，还有别的选择。有些厂商尝试做过统一查询语言，但代价是引入厂商锁定。

现在该有一个开放、与厂商无关的开放规范了。在 KubeCon 上，我与 Netflix 的 Chris Larsen 聊了这个话题。Chris 与 eBay 的 Vijay Samuel 一起，成立了一个新的 *Observability Query Language Standard（QLS）* 工作组来推进这件事。该工作组最近在 CNCF 的可观测性技术咨询组（CNCF 内部简称 TAG Observability）下成立，你可以读一读[章程文档](https://docs.google.com/document/d/1JRQ4hoLtvWl6NqBu_RN8T7tFaFY5jkzdzsB9H-V370A/edit#)。

新工作组的首次会议于 2023 年 5 月 30 日举行，形态正在逐步成形。我很高兴看到这个倡议是由终端用户而不是厂商推动的，我认为这会让它更有可能成功；我也期待看到更多终端用户和厂商加入进来。关于这个倡议的最新进展，可以看我在 OpenObservability Talks 上与 eBay 的 Vijay Samuel 的[炉边谈话](https://logz.io/blog/streamlining-observability-journey-towards-query-language-standardization/)：

> 💡 **译注**：查询语言标准化这件事的难点不在语法，而在**数据模型**——PromQL 假设的是时序样本，Lucene 假设的是倒排索引文档，两者能表达的问题类型根本不同。QLS 工作组由终端用户牵头，意味着目标是先把「用户真正要问的问题」建模清楚，而不是让某一家的查询引擎去兼容别家的语法。

## 标准化 Prometheus Remote-Write 协议

[Prometheus 监控项目](https://logz.io/learn/prometheus-metrics-guide/)极受欢迎，尤其在 Kubernetes 监控场景，而 Prometheus 与 Kubernetes 这两个项目都托管在 CNCF 之下。Prometheus 高度依赖 Remote-Write 协议来传输指标数据。看到它在云原生领域被广泛采用，把它标准化以促成指标与时序数据更广泛的互操作性，是顺理成章的一步。

意识到需要一种结构化的做法，Prometheus 社区最近着手把该协议正式化为 IETF 开放标准 [RFC2119](https://tools.ietf.org/html/rfc2119)。这一步意义重大，它促成了一致性、兼容性，以及与厂商方案和其他 Prometheus 实例之间更顺畅的集成。Remote-Write v1.0 官方规范现已公开，文档见[这里](https://prometheus.io/docs/concepts/remote_write_spec/)。

> 💡 **译注**：Remote-Write 的「标准化」值得单独拎出来说，因为它原本是 Prometheus 生态内部的实现细节。一旦写成带 RFC2119 措辞（MUST/SHOULD/MAY）的公开规范，任何存储后端——不只是 Prometheus 自己——都可以声称「兼容 Remote-Write」，而不用去追一份 Go 代码的行为。这正是从「事实标准」升级为「书面标准」的价值。

## 逐步退役 OpenCensus，转向 OpenTelemetry

回看 2019 年，OpenCensus 与 OpenTracing 这两个采集分布式追踪与指标的知名开放规范[合并成了 OpenTelemetry](https://logz.io/learn/opentelemetry-guide/#overview)——CNCF 下一个统一的、开源的观测框架。

现在是向 OpenCensus 道别的时候了。OpenTelemetry 已在多种编程语言上与 OpenCensus 达成功能对等，包括 C++、.NET、Go、Java、JavaScript、PHP 和 Python。随着 Tracing 与 Metrics SDK 双双稳定发布，社区鼓励用户从 OpenCensus 迁移到 OpenTelemetry，因为 OpenCensus 和 OpenTracing 都已被视为[弃用](https://github.com/opentracing/specification/issues/163)。

这次迁移不只带来更完整的功能，还带来更丰富的插桩库与 exporter 生态，以及一个活跃的开源社区。OpenCensus 的 GitHub 仓库将于 2023 年 7 月 31 日归档。迁移意味着什么、具体怎么迁，详见这篇[文章](https://opentelemetry.io/blog/2023/sunsetting-opencensus/)。

## Elastic Common Schema 并入 OpenTelemetry

众所周知，那种用非结构化文本平铺文件的旧日志做法，在今天的可观测性领域里不可持续。OpenTelemetry 的长期目标一直是确立一种结构化、强类型、机器可读的日志格式。

为了减少彼此竞争的标准、让开源可观测性生态内部趋于一致，*Elastic Common Schema（ECS）*已并入 OpenTelemetry Semantic Conventions。Elastic 基于广受欢迎的 [ELK Stack](https://logz.io/learn/complete-guide-elk-stack/) 用户社区所积累的日志分析经验，为 OpenTelemetry 带来了重要的经验与思考。这次协作是确立日志通用语义约定过程中的一个关键里程碑。

通过统一这两套框架，开发者可以简化工作流、无缝集成日志数据，并提升与其他可观测性组件的兼容性。Elastic 的这份慷慨贡献放大了社区内协作与标准化的精神。关于这次合并可以读[这里](https://opentelemetry.io/blog/2023/ecs-otel-semconv-convergence/)，你也可以通过 Semantic Conventions [工作组](https://docs.google.com/document/d/10xG7DNKWRhxNmFGt3yYd3980a9uwS8lMl2LvQL3VNK8/edit#)参与进来。

## 推进 OpenTelemetry Logs 稳定化

ECS 并入 OpenTelemetry 并不是日志方向上唯一的进展。日志稳定化上的第一个重要里程碑发生在一年前：2022 年 6 月，Logs [OTLP](https://logz.io/learn/opentelemetry-guide/#otlp)（OpenTelemetry Protocol）与 Logs Data Model [宣布稳定](https://github.com/open-telemetry/opentelemetry.io/issues/1373)。

为确保 OpenTelemetry 中日志能力的稳定性与成熟度，项目现在正积极推进 Logs API 与 SDK 的稳定。Logs Bridge 规范的合并正是在 KubeCon 前后宣布的，它将促进日志数据在系统与工具之间顺畅流动。更多内容见[这里](https://github.com/open-telemetry/opentelemetry-specification/issues/2911)。

与此同时，把规范（specification）与语义约定（semantic conventions）拆开的工作也在推进，这样在 ECS 合并继续演进的同时，规范本身可以先走向稳定。这些努力旨在提升清晰度、可扩展性与长期兼容性，进一步丰富可观测性的版图。

## OpenTelemetry Protocol（OTLP）到达 1.0.0 版本

这件事与 OpenTelemetry 规范整体的成熟度同步：OTLP 刚刚发布了 1.0 版本。OTLP 规范定义了遥测数据的编码、传输与投递机制，覆盖 traces、metrics 与 logs 三种信号。

> 📢[#OpenTelemetry](https://twitter.com/hashtag/OpenTelemetry?src=hash&ref_src=twsrc%5Etfw) Protocol（OTLP）1.0 版本发布了！🎉<https://t.co/mBEu6JeOwK>
>
> 我最近刚写了一篇开放标准在[#observability](https://twitter.com/hashtag/observability?src=hash&ref_src=twsrc%5Etfw) 领域重大更新的综述，其中就包括这一项，很高兴看到它落地了！<https://t.co/jXw8ad2NEP>
>
> 致敬 [@opentelemetry](https://twitter.com/opentelemetry?ref_src=twsrc%5Etfw) 的维护者们👏 [pic.twitter.com/oMvnMAxpFw](https://t.co/oMvnMAxpFw)
>
> —— 𝙳𝚘𝚝𝚊𝚗 𝙷𝚘𝚛𝚘𝚟𝚒𝚝𝚜 #CNCFAmbassador 🇮🇱🎗 (@horovits) [2023 年 7 月 3 日](https://twitter.com/horovits/status/1675946183032729622?ref_src=twsrc%5Etfw)

> 💡 **译注**：一个协议号从 0.x 走到 1.0，真正的意义不是功能变多，而是**线格式冻结的承诺**——此后 SDK、Collector、后端可以用各自独立的发布节奏实现同一个协议，而不必担心对端悄悄改了字段。这也是为什么 OTLP 1.0 被当作整篇文章的压轴：没有稳定的传输层，上面那些信号模型和语义约定都无法真正互通。

## 从协作到标准化：开源的真正力量在开放规范

KubeCon 上展示的这些近期更新，说明开放标准与开放规范在可观测性领域的重要性正在上升。拥抱基于开源的规范，不仅能促进互操作性，也通过协作与共同愿景推动创新。

更进一步，那些部分重叠的规范的成功合并——例如 OpenCensus 与 OpenTracing、ECS 与 OpenTelemetry——以及 OpenTelemetry 与 Prometheus 这样成功的跨项目协作，让开发者可以无缝集成各种组件、更高效地排障，并从复杂的分布式系统中获得有价值的洞察。它也让社区里最优秀的头脑聚到同一个屋檐下。

随着可观测性生态持续演进，开放标准与开放规范将在构建一个繁荣、包容的社区中扮演关键角色。

---

## 总结

- **五条战线同时在收敛**：查询语言（QLS）、指标上报（Remote-Write 1.0）、追踪 SDK（OpenCensus/OpenTracing 退役）、日志语义（ECS 并入 SemConv）、传输协议（OTLP 1.0），彼此不是孤立事件，而是同一轮标准化的不同切面。
- **最值得关注的组织变化是主导权**：QLS 由 eBay、Netflix 这类终端用户推动，而不是厂商，这决定了它的产出更可能是中立的规范而不是某一家的方言。
- **迁移的截止日期是硬的**：OpenCensus 仓库 2023-07-31 归档，OpenTracing 已弃用；还在用 OpenCensus 的语言（C++、.NET、Go、Java、JavaScript、PHP、Python 均已功能对等）应当现在排期迁移。
- **日志是最后一块硬骨头**：Logs Data Model 与 Logs OTLP 虽已稳定，但 Logs API/SDK 仍在稳定过程中，规范与语义约定也在拆分解耦，落地时要预留兼容余量。
- 一句话概括：云原生可观测性正在从「各家的方言」走向「共同的书同文」，而 1.0 版本号就是这套书的出版日期。
