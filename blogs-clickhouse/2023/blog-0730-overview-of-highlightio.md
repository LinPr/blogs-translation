# 基于 ClickHouse 的可观测性方案：Highlight.io 概览

> 原文标题：A ClickHouse-powered Observability Solution: Overview of Highlight.io
> 原文链接：https://clickhouse.com/blog/overview-of-highlightio
> 发布日期：2023-04-21

---

## 核心要点

- Highlight.io 是一个开源可观测性平台，用 ClickHouse 承担数据存储与检索；它从会话回放与前端 Web 功能起步，现已扩展为覆盖前端交互、后端错误与基础设施日志的全栈可观测性方案。
- 平台在既有栈上新增了日志（logging）能力，CTO Vadim Korolik 称客户可以在 **1 秒内**检索数月跨度的浏览器端与服务端日志数据。
- 技术栈为 React + TypeScript 前端、Go 后端，日志写入 ClickHouse 后再与其他数据源的信息关联，实现单面板（single-pane）排查。
- 摄取侧使用云端托管的 OpenTelemetry agent 对外暴露，SDK 内部封装 OpenTelemetry SDK；数据落在**单张表**中，`project ID` 作为主键的一部分承担多租户与横向扩展。
- 借助 conditional TTL 与 map indexes，同一张表既能按租户控制保留期，又能对结构化与非结构化数据做高效检索。
- 选型上 Highlight.io 用 ClickHouse 取代了 Elasticsearch 等方案：自托管用开源版，生产云服务用 ClickHouse Cloud，并通过 AWS PrivateLink 直连。

## 导读

这篇是 ClickHouse 官方对 Highlight.io 的案例式介绍，重点不在跑分，而在解释一个会话回放产品为什么要变成全栈可观测性平台，以及 ClickHouse 在这个转变里具体承担了哪一段。文章给出的关键线索是「单表 + project ID 主键」这一数据模型：它同时解决了多租户隔离、保留期控制和结构化/非结构化字段的检索三件事。读者还能看到一个典型取舍——把复杂度留给数据库的 schema 设计，而不是留给自己的查询服务层。

---

可观测性已经成为理解系统性能、定位问题、保障用户体验流畅的关键一环。[Highlight.io](https://www.highlight.io/) 是一个开源可观测性平台，使用 ClickHouse 做数据存储与检索。它最初聚焦于会话回放（session replay）与前端 Web 开发功能，如今已扩展到全栈可观测性领域：开发者可以在 Web 应用中追踪用户的实际体验、定位后端错误，并分析贯穿整个基础设施的相关日志，最终帮助工程师查清问题的根因。

只需几行代码，开发者就能把 Highlight.io 集成到自己的前端与后端系统中，从而拿到从前端按钮点击到其对下游基础设施与服务所产生影响的完整洞察。这些信息全部呈现在同一个单面板视图里，让排查流程变得顺畅。

## 为 Highlight.io 增加后端日志监控

随着 Highlight.io 持续演进、不断扩展产品以提供更完整的可观测性方案，平台[最近为自家技术栈新增了日志能力](https://www.highlight.io/blog/how-we-built-logging-with-clickhouse)，由 ClickHouse 驱动。这一新增能力的目标是让开发者通过采集与分析服务端日志获得对应用更深的洞察。他们计划在不久的将来进一步探索 traces，Highlight.io 正在朝着为开发者提供更强大、更整体的监控与优化方案前进。

![Highlightio_image1.png](https://clickhouse.com/uploads/Highlightio_image1_488ce7093f.png)

Highlight.io 的 CTO Vadim Korolik 解释了公司转向后端监控的考虑：「既然我们已经决定做这个转型，我们就有兴趣把 traces、logs 以及更多服务端信息的上下文都记录下来。第一步，我们探索并构建了新的日志产品。现在，凭借 ClickHouse 背后的技术，我们的客户可以在 1 秒内检索数月跨度的浏览器端与服务端日志数据。」

![Highlightio_image2.png](https://clickhouse.com/uploads/Highlightio_image2_1dd59a7b92.png)

Highlight.io 对 ClickHouse 的使用始于日志可视化产品，原因是 OLAP 数据库与时间序列数据天然契合。现在，由于在性能与数据存储成本上看到了明显收益，他们打算把 ClickHouse 推广到查询引擎的其他部分，覆盖前端用户会话、应用错误与指标。

## 用 ClickHouse 支撑高数据摄取速率

与 ClickHouse 的集成让 Highlight.io 能够承受很高的数据摄取速率，保证开发者实时拿到最新信息。平台架构中，前端用 React 与 TypeScript 构建，后端用 Go 构建，日志数据存在 ClickHouse 里，再与其他数据存储中的信息关联。这种集成让开发者能够快速访问并分析用户会话、日志与错误信息，以一致的方式更有效地定位并解决问题。

![Highlightio_image3.png](https://clickhouse.com/uploads/Highlightio_image3_3d76db2cbb.png)

客户安装 Highlight.io 只需引入对应的 Highlight.io SDK、加上几行代码。在背后，Highlight.io 使用一个云端托管、对外公开的 OpenTelemetry agent，供客户的 SDK 连接；为了简化接入，这些 SDK 封装了 OpenTelemetry SDK。数据摄取后统一存入单张表，`project ID` 作为主键的一部分，用于处理多租户与横向扩展。借助 conditional TTL 与 map indexes 等 ClickHouse 特性，他们得到了一个既可维护又高性能的数据 schema：前者按租户控制数据保留期，后者让结构化与非结构化数据都能被高效检索。

ClickHouse 提供了 SQL 的扩展版本，具备编写最优分析查询的能力。它不仅性能出色，而且对工程师来说足够熟悉，这意味着团队的时间可以花在打磨产品上，而不是学习新工具。

> 💡 **译注**：把 `project ID` 放在主键最前面，是这套方案能同时兼顾隔离与性能的关键。ClickHouse 的主键就是稀疏索引，数据按主键顺序物理存放，因此同一个租户的记录在磁盘上是连续段；查询带上 `project_id` 条件时，可以直接按主键区间裁掉绝大多数 part 与 granule，而不是全表扫描。代价是租户数据量极不均衡时，大租户的 part 会成为扫描热点，需要靠分区或分片再切一刀。

## 走向后端监控的历程

Highlight.io 在 ClickHouse 与 Elasticsearch 等方案之间选择了前者，原因是其出色的性能、实时分析能力以及灵活的部署方式。自托管实现可以用开源版 ClickHouse，生产环境的云服务则用扩展性极强的 ClickHouse Cloud，两者正好覆盖了他们的需求。在云服务中，Highlight 通过 AWS PrivateLink 无缝连接 ClickHouse Cloud。

Highlight.io 对开源开发有很强的承诺，他们也在持续探索增强产品、改进与 ClickHouse 集成的方式。事实上，Highlight.io 团队正在改进查询语法，让开发者更容易按具体条件搜索和过滤日志。

随着开发者越来越需要更有效的手段来监控应用，像 Highlight.io 这样的平台正在补上提供必要洞察的那一环，以保证应用性能处于最佳状态。借助 ClickHouse 的高性能能力，Highlight.io 交付了一套健壮、可扩展的可观测性方案，帮助开发者让应用平稳高效地运行。随着日志产品的发布，Highlight.io 与 ClickHouse 将为开发者提供一套连贯的方案，用于诊断并揭示应用中的问题。

访问 [highlight.io](https://www.highlight.io/)，并阅读他们[最近关于 OpenTelemetry 的博客](https://www.highlight.io/blog/opentelemetry)。

## 总结

- **定位**：Highlight.io 是开源可观测性平台，用 ClickHouse 做存储与检索，能力范围从会话回放、前端交互扩展到后端错误与基础设施日志。
- **数据模型是核心**：单表存储、`project ID` 进主键做多租户，配上 conditional TTL 控制保留期、map indexes 加速结构化与非结构化字段检索，才撑住了「1 秒内检索数月日志」这个体验目标。
- **摄取路径**：客户 SDK 封装 OpenTelemetry SDK，连接对外暴露的云端托管 OTel agent，再写入 ClickHouse，避免让客户自建采集链路。
- **选型边界**：文章强调 ClickHouse 相对 Elasticsearch 的优势在性能、实时分析与部署灵活性，但对具体压测数字与成本对比没有给出细节，属于方向性描述。
- **适用前提**：这类方案的前提是查询以「租户 + 时间范围 + 少量过滤」为主，聚合友好；如果需要大量按行更新或多表 join 的事务性操作，单表 + 主键裁剪的设计并不合适。
- **后续方向**：团队正在改进查询语法以降低日志搜索门槛，并计划把 traces 纳入同一套体系。
