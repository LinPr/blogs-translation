# 用 Bindplane 更快地把 OpenTelemetry 迁移到 ClickStack

> 原文标题：Faster OpenTelemetry migrations to ClickStack with Bindplane
> 原文链接：https://clickhouse.com/blog/bindplane-faster-otel-migrations-to-clickstack
> 发布日期：2026-02-26

---

## 核心要点

- 迁移不必「一夜替换」：Bindplane 支持一份 configuration 配多个目的地，可以先**双写**——同一份遥测同时进老后端和 ClickStack，验证完再逐步切流。
- 第二步用**两种路由模式**控制分流：`Filter by Condition` processor 在老平台一侧做排除（按 `service.name` 逐个迁服务），或 `Routing connector` 做条件分流（例如 `WARN`/`ERROR`/`FATAL` 留老平台，其余走 ClickStack）。
- 渐进发布是关键安全网：Bindplane 的 [progressive rollouts](https://docs.bindplane.com/feature-guides/progressive-rollouts) 允许先推给一部分 Collector，确认数据到达 ClickStack 后再全量。
- 迁移前把数据在 Bindplane 侧结构化（blueprint 做归一化、提取、富化、丢字段），可把压缩率提升到最高 **170 倍**，同时降低存储成本、加快查询。
- 大多数团队能在**数周**而非数月内完成整体迁移；Bindplane 集中处理发布，全程不需要手工编辑 Collector 配置。

## 导读

很多团队想收敛可观测性后端，避免日志、指标、trace 各存一套，但又不敢在评估期间「盲飞」。这篇文章是 Bindplane + ClickStack 系列的第二篇，接着上一篇的集成介绍往下走，落到具体操作：如何在保留现有平台的前提下，把 ClickStack 作为额外目的地接入现有 pipeline，如何用路由逻辑决定哪些数据去哪里，以及如何在数据到达 ClickStack 之前用 processor 完成格式化和富化。读完之后你会拿到一套可以照着做的渐进迁移路径——先并行双写验证，再按服务逐个切换，最后下线老目的地。

---

许多团队正打算收敛自己的可观测性后端，避免日志、指标和 trace 分散在多个独立存储里。但迁移并不轻松，也没人愿意在评估和迁移到新平台的过程中盲飞。借助 OpenTelemetry 和 Bindplane，你可以轻松切换到 ClickStack，而不影响现有技术栈。

在[上一篇文章](https://clickhouse.com/blog/bindplane-clickstack-operating-opentelemetry-collectors-at-scale)里，我们介绍了 Bindplane + ClickStack 集成，以及它如何解决规模化运行 OpenTelemetry Collector 的运维难题。那篇讲了 Bindplane 和 ClickStack 分别是什么、为什么两者配合得好。本文接着上一篇往下讲。

这里我们要谈实操。如果你已经有遥测流水线在跑——把日志发往 Elasticsearch、指标发往 Datadog、trace 发往 Splunk——本文将带你走一遍：如何用 Bindplane 把 ClickStack 作为并列的额外目的地加进现有链路。无需拆旧换新。你今天就可以开始把数据路由到 ClickStack，拿它和你正在用的方案做对比，然后按自己的节奏迁移。

我们会讲三件事：把 ClickStack 加为现有流水线的额外目的地、用路由逻辑控制哪些数据去往何处、以及在数据到达 ClickStack 之前用 Bindplane 的 processor 能力做格式化与富化。

## 为什么迁移到 ClickStack？ {#why-migrate-to-clickstack}

大多数团队并不是只跑一个可观测性后端。他们在时间里积累了一堆工具：一个平台管日志，另一个管指标，可能还有第三个管 trace。每个都带着自己的 agent、自己的数据格式、自己的一张账单。结果就是：管理多套 Collector 舰队带来的运维开销上升，成本随数据量不可预测地增长。

ClickStack 把日志、指标和 trace 收敛到由 ClickHouse 驱动的单一后端。它是 OpenTelemetry 原生的，这意味着它能直接处理你已经在产生的遥测数据，无需重新埋点。而且由于 ClickHouse 的列式架构能高效压缩可观测性数据，与基于倒排索引或专有存储引擎的平台相比，团队通常能看到存储成本显著下降。

但关键在于：没人愿意一夜之间拆掉整套可观测性栈。你需要让 ClickStack 与现有系统并行运行，先证明价值，再逐步过渡。这正是 Bindplane 所提供的能力。

## 前置条件 {#prerequisites}

开始之前，你需要：

* 一个运行中的 Bindplane 实例（云端或自托管），并至少安装了一个正在上报数据的 Collector。如果你是 Bindplane 新手，可以先看我们的[入门指南](https://docs.bindplane.com/)。
* 一个 ClickStack 实例（云端或自托管）。可以在[这里](https://clickhouse.com/docs/use-cases/observability/clickstack)进一步了解 ClickStack。
* Bindplane 中已有一条正在向当前可观测性后端发送数据的遥测流水线。你就是要在这条流水线上并列加上 ClickStack。

## 第一步：把 ClickStack 加为额外目的地 {#step-1-add-clickstack-as-an-additional-destination}

开始评估 ClickStack 最简单的办法，是把你已经在采集的遥测数据复制一份发过去。Bindplane 支持一份 configuration 配置多个目的地，所以你可以把 ClickStack 加在当前后端旁边，先确认数据正常流动，再开始转移工作负载。

在 Bindplane 中打开你想修改的 configuration，点击「(+) Destination」。在目的地列表里选择 **ClickStack**。Bindplane 内置了 ClickStack 这一目的地类型，因此不需要手工配置通用的 OTLP exporter。

![](https://clickhouse.com/uploads/bindplane_feb2026_image11_330e20ba7d.png)

![](https://clickhouse.com/uploads/bindplane_feb2026_image1_9488c49935.png)

*Bindplane 的目的地选择界面，列出可用的目的地，其中 ClickStack 被高亮*

用你实例的 hostname、端口和 API ingestion key 配置 ClickStack 目的地。API ingestion key 可以在 ClickStack 的 Team Settings → API Keys 中找到。选择你想发送的遥测类型——日志、指标、trace，或任意组合。

![](https://clickhouse.com/uploads/bindplane_feb2026_image9_539ca9dfc5.png)

*Bindplane 中 ClickStack 目的地的配置表单，包含 endpoint URL、认证字段和遥测类型选择*

保存目的地之后，你会发现它出现在了拓扑视图里，但还没有接收数据。新目的地会显示为与流水线未连接，如下方截图所示。

![](https://clickhouse.com/uploads/bindplane_feb2026_image4_99fd38a1d2.png)

*Bindplane 拓扑视图：source 流水线连在原有目的地上（例如 Splunk HEC，显示着活跃吞吐），而 ClickStack 目的地悬在下方未连接，显示 0 B/m 和 100% 降量。这是刚添加完目的地时的状态。*

要开始向 ClickStack 发送数据，你需要把它接到流水线上。把鼠标悬停在流水线 source 一侧的 processor 节点上，点击浮现的 **+** 按钮，然后点击 ClickStack 目的地对应的 processor 节点。这会在两者之间画出一条连线，把遥测数据路由到该目的地。

![](https://clickhouse.com/uploads/bindplane_feb2026_image8_d29fd983b8.png)

*Bindplane configuration 的拓扑视图：左侧是 source，中间是 processor，右侧是两个目的地——原有目的地和新加的 ClickStack 目的地*

把更新后的 configuration 发布到你的 Collector。一旦 rollout 完成，遥测数据就会同时流向两个目的地。你可以打开 ClickStack UI（HyperDX），搜索最近的日志或 trace，验证数据是否到达。

![](https://clickhouse.com/uploads/bindplane_feb2026_image3_7a7623bc1e.png)

*ClickStack UI 中展示进来的遥测数据，例如日志浏览器或 trace 视图，显示来自 Bindplane 流水线的近期数据*

这是个不错的时机，可以在发布前加上一批为 ClickStack 塑形数据的 processor。下面 blueprint 一节会详细讲，但即便在这个阶段，你也可以在 ClickStack 这条路径上添加目的地级别的 processor，独立地对数据进行过滤、富化或转换，而不影响发往其他目的地的数据。

![](https://clickhouse.com/uploads/bindplane_feb2026_image2_a888073968.png)

*Bindplane 中流经流水线的日志快照。*

点击 **Start Rollout**，把更新后的配置部署到 Collector 舰队。Bindplane 会安全地在整个舰队上完成发布。你可以使用[渐进式发布](https://docs.bindplane.com/feature-guides/progressive-rollouts)，先推给一部分 Collector，确认数据到达 ClickStack 之后再推给所有人。rollout 完成后，打开 ClickStack UI 确认遥测数据已经到达。你应该能看到日志、指标或 trace（取决于你的 source 采集什么）实时涌入。

到这一步，你运行的是一个双写配置。Collector 产生的每一条日志、指标和 trace 都会被同时发往现有后端和 ClickStack。这是一种安全的验证方式，可以在不影响生产可观测性工作流的前提下，检验 ClickStack 的性能、查询速度和压缩效果。

## 第二步：把特定数据路由到 ClickStack {#step-2-route-specific-data-to-clickstack}

把所有数据并行跑一份是很好的起点，但大多数团队并不想无限期地把 100% 的数据发往每一个目的地。任何迁移的下一步，都是开始把特定的工作负载转移到 ClickStack，同时让现有平台继续承载其余部分。

Bindplane 通过[路由 connector](https://docs.bindplane.com/integrations/connectors) 和[目的地级 processor](https://docs.bindplane.com/how-to-guides/routing-telemetry)，让你能细粒度地控制数据去向。下面是大多数迁移中都会出现的两种模式。

{{< figure src="/images/posts/clickhouse/blog-0115-bindplane-faster-otel-migrations-to-clickstack/01-flow.svg" caption="迁移期的分流结构：一份 Bindplane configuration 同时连多个目的地，每条目的路径各自决定接收哪些数据——ClickStack 走 catch-all，老后端只留高严重度日志，其他系统按属性过滤。" >}}

### 示例：一次迁移一个服务 {#example-migrate-services-one-at-a-time}

在并行验证 ClickStack 足够放心之后，下一步就是开始把工作负载从旧目的地上摘下来。业界通行的做法是逐个服务、逐个团队地迁，而不是一次全上。挑一个服务，在 ClickStack 里验证它的看板和告警，然后停止把该服务的数据发往旧平台。如此往复。

假设你有一个网关，从多个服务采集遥测数据，全部发往 Splunk。你想先把应用服务的日志迁到 ClickStack，因为它是你数据量最大的来源，而且那个团队也准备好切换了。

在你的 Splunk 目的地上添加一个 **Filter by Condition** processor，配置为**排除** `service.name` 属性（或用其他能标识该服务的资源属性）匹配待迁移服务的日志。这样这些日志就不再发往 Splunk，但仍会继续流向 ClickStack。

![](https://clickhouse.com/uploads/bindplane_feb2026_image12_82693ace9a.png)

*Filter by Condition processor 的配置，展示 OTTL 条件 "severity_number < 13"，action 设为 "Exclude"，遥测类型设为 "Logs"。*

等负责该服务的团队确认他们的日志正确落到 ClickStack、看板在 ClickStack UI 里正常工作、告警也按预期触发之后，你就可以对下一个服务重复这个过程。每次都在 Splunk 一侧再加一条排除规则。当所有服务都迁完之后，把 Splunk 目的地整个断开。先迁移风险较低或非生产的服务，能让团队在迁移业务关键负载之前先建立起信心。

### 示例：一边迁移一边压住旧平台的摄入成本 {#example-cut-legacy-ingest-costs-while-you-migrate}

按服务逐个迁移需要时间，而在过渡期间，你可能要为两个平台付费。路由 connector 可以通过限制旧平台的摄入量来降低并行运行的成本，剩下的交给 ClickStack 接收。

一个常见模式是把 `WARN`、`ERROR`、`FATAL` 日志路由到现有目的地，再用一条 catch-all 路由把所有其余日志发给 ClickStack。你的旧平台保留高严重度日志，继续喂给告警规则和 on-call 流程；ClickStack 拿到其余部分，让团队在不承受成本压力的情况下获得对 debug 和 info 日志的完整可见性。

![](https://clickhouse.com/uploads/bindplane_feb2026_image10_3d1bad2a40.png)

![](https://clickhouse.com/uploads/bindplane_feb2026_image5_58953549e8.png)

![](https://clickhouse.com/uploads/bindplane_feb2026_image7_9e012479f6.png)

*Routing connector 的配置，展示两条路由："High-severity" 使用 OTTL 表达式 attributes["severity_number"] >= 13，"Everything-else" 不带条件。遥测类型设为 Logs。*

随着你在 ClickStack UI 中重建告警和看板、并对每个已迁移的服务越来越有信心，你可以更新路由 connector，把高严重度日志也切到 ClickStack，最终彻底移除旧目的地。

随着迁移推进，这两种模式覆盖了你大部分需求。过滤器让你逐步把数据源从旧目的地上剥离，同时 ClickStack 接收全部数据；路由 connector 让你在希望每条日志只去一处时做出干净切分。两种做法都能让现有栈在整个过程中保持可用。

## 第三步：为 ClickStack 富化并格式化数据 {#step-3-enrich-and-format-data-for-clickstack}

Bindplane 的 [blueprint](https://docs.bindplane.com/feature-guides/blueprints) 自带一系列预置配置，可以自动归一化日志格式、提取结构、用资源属性富化记录，并丢弃那些只增加存储成本、不增加分析价值的字段。

> 在非结构化日志到达 ClickHouse 之前就把它们转成结构化数据，你才能拿到列式存储的全部好处。结构化列压缩效率高得多，查询时也能被更有选择性地扫描。正如基准测试所展示的，这种做法可以把[压缩率提升到最高 170 倍](https://clickhouse.com/blog/log-compression-170x)，既降低存储成本，也加快查询。

Blueprint 与上面的路由方式是并行的，因此流经流水线的每条目的地路径都可以独立应用各自的格式化。

关于 ClickStack 专用的 blueprint，我们会在后续文章中详细展开。

## 把一切串起来 {#putting-it-all-together}

整体路径很直白：从并行摄入开始，随着团队在 ClickStack 中逐个验证服务，一个服务一个服务地迁移，最终下线旧目的地。大多数团队能在**数周**而非数月内完成整体迁移，而且 Bindplane 集中处理发布，你全程都不需要手工编辑 Collector 配置。

## 下一步 {#whats-next}

Bindplane 开箱支持 130 多个 source 和 destination，ClickStack 是其中的一等集成。无论你从什么平台迁出，Bindplane 都有原生集成。

可观测性领域正在向开放标准和统一后端转变。ClickStack 与 Bindplane 的组合让你能够加入这场转变，而不打扰团队今天依赖的系统。从一条流水线开始，先发一点数据，看看 ClickStack 能做什么。

* **上手 ClickStack：** [clickhouse.com/clickstack](https://clickhouse.com/clickstack)
* **上手 Bindplane：** [app.bindplane.com](https://app.bindplane.com)
* **Bindplane + ClickStack 文档：** [ClickStack 集成指南](https://clickhouse.com/docs/use-cases/observability/clickstack/integration-partners/bindplane)
* **本系列第一篇：** [Bindplane + ClickStack：规模化运维 OpenTelemetry Collector](https://clickhouse.com/blog/bindplane-clickstack-operating-opentelemetry-collectors-at-scale)

> 💡 **译注**：为什么这篇反复强调「先并行、再切流」而不是给一个一键迁移方案？因为可观测性迁移的风险集中在**可观测性本身失效**这件事上——迁移过程中如果新后端少了数据、字段丢了、时间戳错位，你恰恰失去了用来发现这些问题的仪表。双写把「新平台是否可信」和「旧平台是否还在」解耦：即使 ClickStack 侧配置有问题，老平台仍然完整，你有时间从容修正；反过来一旦确认无误，收窄老平台的摄入量只是改一条路由规则。这也是为什么文中建议先迁低风险服务，以及为什么 `Filter by Condition` 要比直接删目的地更安全。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-85-get-started-today-sign-up&utm_blogctaid=85)

---

## 总结

- **迁移的默认形态是「加一条目的地」而不是「换一个后端」。** Bindplane 一份 configuration 支持多个 destination，ClickStack 又是原生目的地类型，所以初始动作只是复制一份流量——这一步没有不可逆的风险，也不需要重新埋点。
- **切换点应该选在「验证完成」而不是「计划到期」。** 文中给出的顺序是：确认日志、看板、告警三项都在 ClickStack 里工作正常，再把该服务从老平台摘掉。顺序反了，就等于在没有仪表的情况下改仪表。
- **两种路由方式对应两种成本结构。** `Filter by Condition` 是「ClickStack 拿全量、老平台逐步变少」，适合按服务推进；`Routing connector` 是「每条日志只落一处」，适合过渡期同时控住两边的摄入成本。选哪个取决于你是想先保证数据完整，还是先保证账单不翻倍。
- **目的地级 processor 是这套架构里容易被忽略的杠杆。** 因为 processor 可以只挂在 ClickStack 那条路径上，你完全可以在不影响老平台的前提下，为 ClickStack 单独做过滤、脱敏和富化——这也是后续 blueprint 能按目的地独立生效的基础。
- **结构化发生在 Bindplane 侧，收益落在 ClickHouse 侧。** 把非结构化日志先归一化成结构化列，压缩率最高可提升 170 倍，这既是成本优化也是查询优化；但要注意这件事必须在写入之前完成，事后补救的代价高得多。
- 一句话概括：**好的迁移方案不是「更快的复制」，而是「让每一步都可以停下来」**——双写、渐进发布、按服务切换，共同保证了任何时候都能刹车。
