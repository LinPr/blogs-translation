# ClickStack：半年度回顾

> 原文标题：ClickStack: A (half) year in review
> 原文链接：https://clickhouse.com/blog/clickstack-a-year-in-review-2025
> 发布日期：2026-01-06
> 原文作者：The ClickStack Team

---

## 核心要点

- ClickStack 2025 年 5 月底才发布，7 个月内补齐了原生 JSON 支持、看板导入导出、告警系统、Service Maps、物化视图等能力，节奏接近「一整年的产品演进」。
- **7 月**引入 ClickHouse 原生 JSON 类型（替代基于 Map 的属性存储），部分负载的 I/O 大幅下降；**8 月**进入 ClickHouse Cloud，无需自建基础设施与独立鉴权。
- **9 月**支持看板导入导出与自定义 OpenTelemetry collector 配置，并引入查询侧的**时间窗口分块**（先取近处数据、够用即停），成为后续图表与直方图提速的基础。
- **10 月**上线基于阈值的告警（支持 PagerDuty、Incident.io 与通用 webhook），并把 Event Deltas 从「只看 span 耗时」扩展为任意数值字段可配。
- **12 月**把增量物化视图接入查询层：查询时用 `EXPLAIN ESTIMATE` 挑扫描 granule 最少的候选视图，让搜索、看板、直方图、图表全部自动加速。
- 2026 年路线图包括 RBAC、审计日志、AI 笔记本、异常检测、CSP 集成（如 CloudWatch），以及最终形态——**完全托管的 ClickStack**。

## 导读

这篇是 ClickStack 上线 7 个月的逐月复盘，回答的是「一个开源可观测性栈在半年里到底该长出哪些东西」。作者按月份列出最有代表性的能力，并且没有停留在功能清单上：每一节都说明了这项能力解决了什么问题、留下了什么伏笔——比如 JSON 引入了但仍在摸索适用边界，时间窗口分块后来变成了整个性能故事的地基，物化视图先从「单图投影」走向「查询层自动选视图」。文末给出 2026 年的投入方向，其中「完全托管的 ClickStack」是最值得关注的一条。

---

## 引言

很难相信 ClickStack [去年 5 月底才发布](https://clickhouse.com/blog/clickstack-a-high-performance-oss-observability-stack-on-clickhouse)。从那以后的节奏，感觉更像是经历了一整年的产品演进，而不是 7 个月。ClickStack 陆续获得了[原生 JSON 支持](#july-json)、[看板导入/导出](#september)、[物化视图支持](#december)、贯穿每一层的性能提升、[一套完整的告警系统](#october)，以及 [Service Maps 这类新能力](#november)的到来。

除了每月发版，我们还将 [ClickStack 带进了 ClickHouse Cloud](https://clickhouse.com/blog/announcing-clickstack-in-clickhouse-cloud)，这是迈向「可观测性与分析并存于同一环境」的第一步。而我们远未结束。2026 年会再次抬高上限：更深的 Cloud 集成、完全托管的 ClickStack 体验、AI 驱动的 notebook、异常检测、开箱即用的集成，以及更有主见的默认配置——让团队几乎不用投入运维精力就能采纳可观测性。

![ClickStack 年度回顾](https://clickhouse.com/uploads/image2_5a6614eac7.png)

这篇文章回顾我们从 5 月到 12 月的旅程：**关键特性**如何逐月出现，让这套栈变得远比最初发布时强大。这份清单绝非穷尽，只挑了我们最引以为傲的那些。最后我们会展望接下来的投入方向，以及用户可以从 2026 年的 ClickStack 期待什么。

## 5 月：ClickStack 发布 {#may}

ClickStack 源于我们多年来观察到的一个清晰模式。像 [Netflix](https://clickhouse.com/blog/netflix-petabyte-scale-logging) 和 [Anthropic](https://clickhouse.com/blog/how-anthropic-is-using-clickhouse-to-scale-observability-for-ai-era) 这样的规模化团队，早就在用 ClickHouse 作为可观测性系统的基础，利用它存储与查询高基数、深上下文宽事件的能力。他们缺的是一个有主见的端到端体验。HyperDX 改变了这条轨迹。这个项目在 2024 年底将其下一代 UI 开源时，给我们带来了一层现代化的工作流——它专门围绕 ClickHouse 的强项构建：快速检索、快速聚合，以及一个懂如何构造高效查询、同时不掩藏 SQL 能力的 UI。把 HyperDX 与 ClickHouse 合到一起，创造了填补生态空白的机会：一套完整的开源可观测性栈，拥抱 OpenTelemetry，并在同一个地方交付 logs、metrics、traces 与 session replay。

![ClickStack 发布](https://clickhouse.com/uploads/image6_29c07a439b.png)

这个愿景在 5 月随着 [ClickStack 的发布](https://clickhouse.com/blog/clickstack-a-high-performance-oss-observability-stack-on-clickhouse)成为现实。第一个版本捆绑了一个有主见的 OpenTelemetry collector，以及通过 HyperDX 提供的 ClickHouse 原生 UI。它为写入、检索、看板和排查交付了一条开箱即用的工作流，同时仍让高级用户完整访问 SQL、按需定制 schema。最初只是把几个成熟构件集成起来，很快就变成了一个连贯的产品——围绕「可观测性是个数据问题，最好由列式存储加一套为它定制的体验来解决」这个理念构建。

最重要的是，ClickStack 让此前只有大型工程团队才能享受的优势变得普惠。在此之前，ClickHouse 用于可观测性的全部潜力，只属于那些养得起自建写入链路、schema 与 UI 层的组织。开源的 ClickStack 拆掉了这道门槛。它交付了一种统一体验：UI、schema 与引擎在设计上就协同工作，提供了一条终于能充分发挥 ClickHouse 性能、同时保持开放、易得、上手无痛的可观测性工作流。

## 7 月：JSON 支持到来 {#july-json}

发布仅几周后，7 月带来了[原生 JSON 类型支持](https://clickhouse.com/blog/whats-new-clickstack-july-2025#clickstack-supports-the-json-type-for-faster-queries)。JSON 在 ClickHouse 内部已经演进了好几个发布周期，逐步成熟为一种高性能、感知列的格式：既保留结构与类型，又支持子列裁剪。到 7 月，这个特性已为生产负载就绪，ClickStack 成为最早大规模采用它的一批用例。从基于 Map 的属性存储迁移到原生 JSON，**在某些负载上**能带来显著改善，包括 I/O 大幅减少，以及无需拍平或手工预处理就能处理深度嵌套的可观测性数据。

![JSON 支持](https://clickhouse.com/uploads/image8_3716078ef5.png)

在 ClickStack 生命周期的早期引入 JSON，意味着更快的查询、更有表达力的 schema，以及更贴合现代 OpenTelemetry 数据的写入模型。但工作并未结束。我们**仍在研究 JSON 何时才是正确选择**、如何把它与索引策略配合，以及它在高吞吐可观测性负载下的表现。**未来几个月会有更多指引和基准测试**——我们会持续打磨最佳实践，并探索 JSON 在规模化实时高基数遥测上还能推到多远。

> 💡 **译注**：为什么 JSON 类型在可观测性里只算「有时更好」而不是无条件升级？因为原生 JSON 的收益来自「按子列裁剪 + 按子列压缩」，这需要查询端确实只读少数几个路径。如果你习惯把整条属性当 blob 取出来在应用层展开，或者属性路径的基数与分布极不均匀，那么动态子列带来的元数据与合并开销可能吃掉收益。所以官方措辞是「some workloads」，并且同期还在研究它与索引策略的搭配——这正是把新特性当实验而非承诺的态度。

## 8 月：ClickStack 遇见 ClickHouse Cloud {#august-cloud}

8 月是 ClickStack 的一大里程碑：[HyperDX 驱动的 UI 直接出现在 ClickHouse Cloud 里](https://clickhouse.com/blog/announcing-clickstack-in-clickhouse-cloud)。这不仅仅是便利性问题。它标志着 ClickStack 从自托管的开源体验，变成了 Cloud 里的一等公民产品。用户第一次可以零基础设施、零独立鉴权、零运维面地启动 ClickStack，把可观测性工作流与他们早已用于分析的同一个实时数仓直接配对。这为三类关键用户打开了门：已经在 Cloud 上跑 ClickStack 的用户少了一个要管的组件；正从商业可观测性厂商迁移大负载、需要一个不牺牲性能的低成本替代方案的公司；以及已经用 ClickHouse Cloud 做分析的应用程序团队——现在点一下就能加上可观测性。

这次 Cloud 集成也让我们更大的愿景变得可触：把可观测性与分析统一进同一套系统。Cloud 里的 ClickStack 不再把遥测当作独立的孤岛，而是让团队把 traces、logs、metrics 直接与应用数据、产品事件和运营 KPI 关联起来。它把可观测性从「事后诊断」转变为完全关联的分析工作流：业务影响、性能回归与客户行为都可以通过同一个引擎来理解。这个信念的核心，是我们整年反复陈述的原则：

**我们相信可观测性不过是另一个数据问题。** 它应该与你的关键业务分析在同一个数据库里。有了 ClickHouse Cloud，你得到实时数仓的性能、对象存储的规模与灵活性，现在再加上现代可观测性 UI 的可见性——全在一套栈里。

![ClickStack in Cloud](https://clickhouse.com/uploads/image9_3cb6c255b8.png)

自 Cloud 版发布以来，我们持续稳定地接入客户，并从今天一些最大的 ClickHouse 可观测性用户那里收集反馈。其中包括 [Anthropic](https://clickhouse.com/blog/how-anthropic-is-using-clickhouse-to-scale-observability-for-ai-era) 和 [character.AI](http://character.AI) 这样深度规模化的团队，他们的意见塑造了 UI 在高吞吐、高基数负载下的行为。他们的用例把产品推得更远，从性能优化到工作流简化都受到影响。8 月不只是一次功能发布，而是一个新篇章的开始：ClickStack 成为 ClickHouse Cloud 的原生组成部分，也成为我们 2026 年继续构建统一可观测性体验的基础。

与此同时，我们为规模化补上了进一步的[性能改进](https://clickhouse.com/blog/whats-new-in-clickstack-august#improved-query-efficiency-for-time-based-primary-keys)，并[初步支持](https://clickhouse.com/blog/whats-new-in-clickstack-august#inverted-indices-support) ClickHouse [新的倒排索引](https://clickhouse.com/blog/clickhouse-full-text-search)——这项工作的目标是改善对日志正文的全文检索。它仍处于实验阶段，也是我们正在积极评估的领域，进入 2026 年 1 月后仍会是重点。

## 9 月：看板导入导出、自定义 collector 配置与更聪明的查询 {#september}

9 月带来了 ClickStack 初期最有意义的体验改进之一：[看板导入与导出](https://clickhouse.com/blog/whats-new-in-clickstack-september-2025#importexport-dashboards)。这个功能让团队更快获得价值：可以在内部共享看板、把它们与代码一起版本化，在接入新服务或新团队时快速拉起已知可用的视图。更重要的是，它为社区驱动的共享看板生态打下了基础。这一年里我们一直在[扩充文档，为常见集成提供开箱即用的看板](https://clickhouse.com/docs/use-cases/observability/clickstack/integration-guides)与快速上手场景，我们期望导入/导出能让用户更容易把自己的模式回馈给更广的 ClickStack 社区。我们的期望很简单：看板应该像它背后的 SQL 一样可移植、可组合。

![看板导出](https://clickhouse.com/uploads/export_dashboard_e066be3f13.gif)

9 月还引入了扩展写入工作流的强力能力：[自定义 OpenTelemetry collector 配置](https://clickhouse.com/blog/whats-new-in-clickstack-september-2025#custom-collector-configuration)。用户现在可以在 ClickStack 默认发行版之上叠加自己的 pipeline 与 receiver——当你要从 Kafka 消费日志、tail 宿主机文件，或者加入自定义 processor 时，这是必需的。这项改动不仅让更复杂的生产部署成为可能，也[支撑了我们持续发布的更丰富的集成指南](https://clickhouse.com/docs/use-cases/observability/clickstack/integration-guides)，让 ClickStack 在各式环境中都更容易采纳。

与写入改进同行的，是查询性能的一大步。我们实现了[检索的时间窗口分块](https://clickhouse.com/blog/whats-new-in-clickstack-september-2025#chunking-time-windows)，让 ClickStack 可以先取最近的数据，一旦凑够结果就提前停止。这项优化此后成了其他性能收益的基础，包括更快的图表渲染与更灵敏的直方图查询。它清楚展示了 9 月的增量改进如何最终塑造了整套栈的性能叙事。

![9 月更新](https://clickhouse.com/uploads/5_clickstack_september2025_a95d9a36de.gif)

最后，9 月还在 UI 里加入了对[自定义聚合](https://clickhouse.com/blog/whats-new-in-clickstack-september-2025#custom-aggregations)的支持，让用户直接触及 ClickHouse 聚合引擎的全部能力。

## 10 月：告警、可配置的 Event Deltas 与看板过滤器 {#october}

10 月是另一个重要里程碑，引入了 [ClickHouse Cloud 里基于阈值的告警](https://clickhouse.com/blog/whats-new-in-clickstack-october-2025#alerting-for-clickhouse-cloud)。用户现在可以直接从检索或图表创建告警，用来监控延迟、错误率、吞吐，或任何由 SQL 推导出的指标。首个版本还内置了 PagerDuty 与 Incident.io 集成，以及用于自定义管道的通用 webhook。更重要的是，这为真正规模化的告警打下了架构基础。告警负载可以跑在 [ClickHouse Cloud 读写分离的专用计算](https://clickhouse.com/docs/cloud/reference/warehouses)与计算池模型上，确保写入与分析查询不受影响。它打开了「数千条告警可靠且独立运行」的大门，后续更新还计划扩展到异常检测逻辑与新的开箱即用投递目标。

![告警](https://clickhouse.com/uploads/image3_d2a83c9abb.png)

10 月的另一个亮点是 Event Deltas 的演进。Event Deltas 已成为 ClickStack 最具辨识度的功能之一。本质上，它让用户选出一批慢 span，把它们与基线群体对比，并自动呈现与这次回归最相关的属性与取值。这[在查询时提供了一种轻量级的异常检测](https://clickhouse.com/blog/%20faster-root-cause-for-slow-traces-with-clickstack-event-deltas)，依据的是真实分布而不是启发式规则。10 月我们让 [Event Deltas 完全可配置](https://clickhouse.com/blog/whats-new-in-clickstack-october-2025#configurable-event-deltas)。用户不再局限于 span 耗时，可以基于任意数值字段构建 delta，比如数据库延迟或队列等待时间。这让该功能灵活得多，也解锁了全新的排查工作流。

![Event Deltas](https://clickhouse.com/uploads/image11_67dbecacf2.png)

我们还引入了[看板过滤器](https://clickhouse.com/blog/whats-new-in-clickstack-october-2025#dashboard-filtering)，这项可用性改进立刻得到了用户认可——在此之前，用户得手动输入过滤条件。有些可观测性工具需要预定义变量才能让过滤器工作，增加了摩擦与搭建开销。在 ClickStack 里，看板过滤简单到只需选一个列。UI 会自动判断正确的过滤类型并就地渲染。随后过滤器会应用到看板上所有共享同一数据源的可视化上。这让用户可以自然地切片和收窄看板，不需要配置工作或模板工程。10 月在很多方面体现了 ClickStack 的路数：功能强大、工作流简单、体验越来越快也越来越直观。

[观看演示视频](https://clickhouse.com/uploads/clickstack_oct_2025_dashboard_filtering_1_a08e629783.mp4)


## 11 月：新功能——Service Maps 与属性高亮 {#november}

11 月推出了 ClickStack 最受期待的功能之一：[Service Maps，现已进入 beta](https://clickhouse.com/blog/whats-new-in-clickstack-november-2025#service-maps)。Service Maps 把 trace 数据转成服务之间如何交互的可视化表示，让团队一眼看懂流量走向、依赖关系与故障模式。关键在于，ClickStack 不只在专门视图里暴露它，也在上下文里暴露它。当用户查看单条 trace 时，一张聚焦的服务图会出现在瀑布图旁边，展示这次请求在系统中实际走过的路径。当前 beta 已能提供有价值的洞察，我们计划在 2026 年初加速性能与可扩展性。这包括探索 ClickHouse 的内部能力，例如可刷新物化视图（refreshable materialized view），来支撑高吞吐、实时的图构建。

![Service Maps](https://clickhouse.com/uploads/image7_c629312677.png)

我们还引入了可配置的[属性高亮](https://clickhouse.com/blog/whats-new-in-clickstack-november-2025#attribute-highlighting)，这是对 logs 与 traces 都适用的一项轻量但有力的功能。用户现在可以定义特定字段，在查看 span 或日志条目时自动呈现。这些字段会立刻出现在侧边面板或 trace 头部，让重要标识符、标签或元数据无需翻遍完整属性负载就能看到。被高亮的属性可以定义自定义检索表达式，也可以包含自动识别出的可点击链接。这帮助团队构建有主见的、领域专用的排查工作流，反映自己遥测数据的独特结构。

![属性高亮](https://clickhouse.com/uploads/image6_c99e85f911.png)

最后，我们[加入了折线图对比](https://clickhouse.com/blog/whats-new-in-clickstack-november-2025#line-chart-comparisons)，这个小功能很快成为社区最爱。只要一个开关，用户就能把上一周期叠加到任意时间序列图上，让回归或改善立刻可见，不必另建看板或手工计算偏移。这是一个简单的补充，却极大改善了探索式分析，也印证了我们专注的方向：交付快速、直观的工具，缩短从数据到理解的路径。

---

## 开始使用 ClickStack

几秒钟就能拉起全球最快、最易扩展的开源可观测性栈。

[开始使用](https://clickhouse.com/o11y?loc=blog-cta-32-get-started-with-clickstack-get-started&utm_blogctaid=32)

---

[观看演示视频](https://clickhouse.com/uploads/line_chart_comparisons_adff6aa790.mp4)

## 12 月：物化视图解锁新的可扩展性上限 {#december}

12 月以迄今最大的一次性能跃进收官：[完全集成的物化视图进入 ClickStack](https://clickhouse.com/blog/whats-new-in-clickstack-december-2025)。ClickStack 此前允许用户对单个图表做物化，但这条路有局限。任何过滤条件或分组方式的改动都会把查询推回基表，性能收益不稳定。新设计改变了一切。用户现在可以直接在 ClickHouse 里创建增量物化视图（Incremental Materialized View），把它注册到一个数据源上，然后让 ClickStack 的查询层为每个查询自动选择最高效的视图。系统了解每个视图的时间粒度、可用维度和可暴露的指标。在查询时，它用 ClickHouse 的 `EXPLAIN ESTIMATE` 判断哪个候选视图扫描的 granule 最少。这**让 HyperDX 里的任何查询——检索、看板、直方图视图和图表——都能被加速**，规模化生效，且用户无需额外操作。

[观看演示视频](https://clickhouse.com/uploads/hyperdx_mv_b1d0b0ccac.mp4)

这不只是性能增强，它代表着 ClickStack 的一个新的可扩展性档位。增量物化视图只计算数据到达时的变化量，把少量工作推到写入侧，同时大幅削减下游工作流的查询深度。结果是，即使数据量极大，部署也能保持近实时响应。该功能仍处于 beta，我们计划在 2026 年初继续打磨，包括更聪明的视图选择，以及未来支持根据用户访问模式自动生成视图。以物化视图收官，为整套栈的一类全新性能优化打下了基础，也最清楚地证明了 ClickStack 如何借助 ClickHouse 引擎的全部能力持续演进。

> 💡 **译注**：`EXPLAIN ESTIMATE` 在这里起的作用值得单独说清楚。物化视图一旦有多个候选，选择就成了编译期优化问题：选错视图不但没有收益，还可能因为粒度不匹配而多扫数据。`EXPLAIN ESTIMATE` 不执行查询，只返回「按当前谓词会命中多少 granule」的估算——正好是判断「哪个视图最省扫描」所需的那个量。它把「人工选视图」变成「引擎自证哪个视图最便宜」，这才让自动选择在大规模下可靠。

## 展望 2026 {#looking-ahead}

展望 2026，我们的目标是让 ClickStack 成为规模化运行 OpenTelemetry 的团队默认选择的开源栈。今年的许多基础——从 JSON 支持到物化视图——会继续在整套栈上解锁新的性能与工作流改进。2026 年初，我们计划直接在这些能力之上，为高吞吐环境交付更快的看板、检索与直方图。

客户呼声最高的两个功能，**RBAC 与审计日志**，也在路上。RBAC 将允许管理员直接在 ClickStack 内创建和管理角色，把企业级访问控制带到整个可观测性工作流。审计日志将带来更好的用量可见性与变更追踪，这是受监管环境和规模化组织的关键需求。

我们也在大量投入新的分析体验。一套 **AI 驱动的 notebook** 体验可能会先以私有大范围预览的形式向部分用户发布，它提供一种精简的方式来探索数据、生成查询，并在同一个工作区里把可观测性与分析结合起来。告警侧的**异常检测**仍是重要优先项，目标是用基于统计的模型补充阈值告警，降低噪音，帮助团队更早发现回归。

集成工作会继续加速。你可以期待不断增多的预置看板目录、更紧凑的快速上手指南，以及针对常见环境更简化的写入路径。我们特别关注 **CSP 集成**，例如 CloudWatch，以及让从 Kafka 拉数据变得更简单、配置更少。更长期看，我们计划改善对 **Prometheus 风格指标**的支持，包括即将到来的「**ClickHouse 内的 PromQL**」。

但地平线上最重要的里程碑，是向 **ClickHouse Cloud 里完全托管的 ClickStack** 演进。团队只需发遥测数据，就能得到一套完整、持续优化、由 ClickStack 驱动的可观测性体验。这是雄心勃勃的一步，但它是平台的自然演进，也是我们从 5 月开始的愿景的归结——快速、可扩展、开放、上手无痛的可观测性。

最后，祝所有读者新年快乐，期待 2026 年在线上线下活动中与大家相见。

---

## 总结

- **7 个月补齐了「从能用到好用」的全链路**：JSON 解决属性扩展，看板导入导出解决复用，自定义 collector 解决接入，告警与 Service Maps 解决闭环，物化视图解决规模——每一步都指向同一个目标：让 ClickStack 能承载真实生产负载。
- **9 月的时间窗口分块是隐藏的关键**：先取近处数据、够用即停，这个改变看似只影响检索，实际成为了图表与直方图提速的基础，说明性能优化常常来自「少读」而不是「读得快」。
- **12 月的自动选视图最值得关注**：用 `EXPLAIN ESTIMATE` 比较候选视图的 granule 扫描量，把「人工选物化视图」变成引擎决策，这是把 ClickHouse 能力封装进产品的典型手法，且用户完全无感。
- **边界的诚实值得注意**：JSON 只说「部分负载」受益、倒排索引仍标实验、Event Deltas 强调基于真实分布而非启发式——这些措辞说明哪些是承诺、哪些还在摸索。
- **2026 的终点是托管化**：RBAC、审计日志、AI notebook、异常检测都是为「完全托管」做的铺垫，拼的是让团队只发遥测、不碰运维。
