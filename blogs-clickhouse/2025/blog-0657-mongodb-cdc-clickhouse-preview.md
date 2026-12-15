# 支持原生 JSON 的 MongoDB CDC 连接器进入 ClickHouse 私有预览

> 原文标题：MongoDB CDC to ClickHouse with Native JSON Support, now in Private Preview
> 原文链接：https://clickhouse.com/blog/mongodb-cdc-clickhouse-preview
> 发布日期：2025-08-11
> 原文作者：Joy Gao

---

## 核心要点

- ClickPipes 新增 **MongoDB Change Data Capture（CDC）连接器**，进入私有预览（Private Preview）：几次点击就能把 MongoDB collection 复制到 ClickHouse Cloud，支持 **MongoDB Atlas 与自建实例**，也同时支持**持续复制**与**一次性加载**。
- 连接器把 MongoDB 的嵌套文档、数组与内嵌对象自动映射到 ClickHouse 的[原生 JSON 数据类型](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)——该类型近期已 GA，映射后仍保留查询性能与分析灵活性。
- 基于 [PeerDB](https://github.com/PeerDB-io/peerdb) 构建，除 UI 之外所有组件都直接扩展自这个开源项目，**没有 vendor lock-in**。
- 回填性能：可以并行多线程把**TB 级**历史数据在**数小时**内复制完；团队还计划支持表内并行，用多线程搬单张大表。
- 增量复制走 MongoDB 原生 [Change Streams](https://www.mongodb.com/docs/manual/changestreams/)，延迟可低至**数秒**。
- 内置监控与告警：文档吞吐、复制延迟、失败操作、Change Stream 状态等指标都集成进 ClickHouse Cloud 的监控看板。

## 导读

这是一则产品公告：ClickPipes 的 MongoDB CDC 连接器开放私有预览。文章回答的是「MongoDB 上的文档数据怎么实时进 ClickHouse，又不牺牲 JSON 结构」——结论是走 Change Streams 做增量、走原生 JSON 类型保结构、走 PeerDB 保开源。对已经用 MongoDB 跑业务、又想在 ClickHouse 上做分析查询的团队，这篇给出了一份能力清单（回填速度、延迟量级、监控指标、许可姿态）和一条注册路径。需要留意的是它仍是私有预览，能力边界与后续排期以官方为准。

---

今天，我们很高兴宣布 ClickPipes 里的 [MongoDB Change Data Capture（CDC）连接器](https://clickhouse.com/cloud/clickpipes/mongodb-cdc-connector)进入私有预览！这让客户只需几次点击就能把 MongoDB collection 复制到 ClickHouse Cloud，并借助 ClickHouse 对基于文档的数据做极快的分析。无论 MongoDB 跑在 MongoDB Atlas 上还是自建实例上，你都可以用这个连接器做持续复制或一次性加载。

整个体验通过 [ClickPipes](https://clickhouse.com/cloud/clickpipes)——ClickHouse Cloud 内置的摄取服务——原生集成在 ClickHouse Cloud 中。这省掉了外部 ETL 工具，而那些工具的配置与管理通常既贵又耗时。这个连接器由 [PeerDB](https://github.com/PeerDB-io/peerdb) 驱动，延续了我们对开源的承诺，没有 vendor lock-in。

> 你可以通过[这个链接](https://clickhouse.com/cloud/clickpipes/mongodb-cdc-connector)注册私有预览。

继 [Postgres](https://clickhouse.com/cloud/clickpipes/postgres-cdc-connector) 和 [MySQL](https://clickhouse.com/cloud/clickpipes/mysql-cdc-connector) CDC 连接器推出之后，我们收到了客户对 MongoDB CDC 的大量需求。现代应用越来越多地建立在 MongoDB 灵活的文档模型之上，而这类应用又需要对富含 JSON 的数据做实时分析，这两个趋势叠加，让它在 ClickPipes 路线图上成了一个自然的下一个。

<iframe width="768" height="432" src="https://www.youtube.com/embed/ZWM6xsaF23M?si=pZzvpGE0yCJmFQMe" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

## 为 MongoDB 文档模型与 ClickHouse 分析能力专门设计

MongoDB 面向文档的架构会产生丰富的嵌套 JSON 数据，传统 ETL 工具处理起来往往吃力。我们的 MongoDB CDC 连接器专门用来弥合 MongoDB 灵活 schema 与 ClickHouse 强力的列式分析引擎之间的落差。

这个连接器擅长处理 MongoDB 的原生 JSON 能力：它把复杂的嵌套文档、数组和内嵌对象自动映射到 ClickHouse 的[原生 JSON 数据类型](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)（该类型近期已 GA），同时保住查询性能与分析灵活性。

## 主要特性

MongoDB CDC 连接器提供企业级性能，其特性针对基于文档的数据复制这一独特需求量身打造：

**无与伦比的查询性能**：MongoDB 擅长高吞吐、低延迟的运营与事务型负载，ClickHouse 擅长任意规模的分析型负载，两者结合可带来实时的、极快的查询性能。

**先进的 JSON 数据类型支持**：借助 ClickHouse 强力的原生 JSON 数据类型，无缝复制 MongoDB 丰富的文档结构，让运营系统与分析系统保持低延迟、高精度的同步。连接器保留文档结构，支持对半结构化数据做高性能分析查询，同时优化压缩、降低存储成本。

**极快的初次加载（回填）**：在数小时内把多个 MongoDB collection 的 TB 级现有数据复制到 ClickHouse。你可以配置并行线程数，同时迁移多张表。我们很快还计划支持表内并行，也就是用多个线程复制单张大表。

**低延迟复制的实时 Change Streams**：利用 MongoDB 原生的 [Change Streams](https://www.mongodb.com/docs/manual/changestreams/) 捕获所有文档变更，延迟可低至数秒，确保分析侧数据与运营侧的 MongoDB 数据库保持近实时同步。

**内置监控与告警**：对复制健康度提供完整可观测性，指标涵盖文档吞吐、复制延迟、失败操作和 Change Stream 状态，全部集成进 ClickHouse Cloud 的监控看板。

**没有 Vendor Lock-in**：MongoDB CDC 连接器由 PeerDB 驱动，而 PeerDB 完全[开源](https://github.com/PeerDB-io/peerdb/)。除了 UI 之外，所有组件都直接扩展自 PeerDB 开源项目，确保客户不被厂商绑死。

> 💡 **译注**：这里的「原生 JSON 类型」不是把 JSON 存成一整块字符串，而是让 ClickHouse 把 JSON 的每个路径当成独立的子列来存储（类型由数据推断），压缩与扫描都按子列进行。这解释了为什么文档结构能被保留、分析查询还能快：查询只读命中的那几条路径，不必反序列化整个文档；代价是路径基数过高时列数会膨胀，schema 推断也有额外开销，所以「自动映射」并不等于「不需要设计」。

## MongoDB + ClickHouse：文档数据栈

MongoDB 与 ClickHouse 的组合，为既需要运营灵活性又需要分析性能的现代应用提供了一套强力架构。MongoDB 适合现代 Web 与 AI 应用所需的事务型负载，而 ClickHouse 为同样的应用提供无可匹敌的分析性能，数据以原生的、基于文档的 JSON 模型存储与查询。

![mongo-cdc-diagram-2.png](https://clickhouse.com/uploads/mongo_cdc_diagram_2_f6e8d30ba1.png)

这套集成带来几项关键优势：

**运营负载与分析负载分离**：让 MongoDB 集群专注服务关键业务运营负载，包括高吞吐 CRUD 与高效的文档查找；复杂分析查询、报表和 BI 负载交给 ClickHouse，不影响运营性能。

**原生 JSON 分析**：用 ClickHouse 的 JSON 函数与运算符查询嵌套 JSON 文档，从而对半结构化数据做复杂、高性能的分析。

## 如何注册私有预览？

你可以填写[本页面的表单](https://clickhouse.com/cloud/clickpipes/mongodb-cdc-connector)来注册私有预览。我们的团队会在几天内联系你，并与你紧密配合提供早期访问。考虑到预期需求，可能会有小幅延迟，但我们会确保尽快与你取得联系。

私有预览不产生任何费用，完全免费。这是一个亲身体验 ClickHouse Cloud 原生 MongoDB 集成、并直接影响路线图的好机会。期待你的加入！

---

## 总结

- **这次发布补的是 MongoDB 这一格**：在 Postgres 与 MySQL CDC 之后，ClickPipes 的 CDC 家族覆盖到文档型数据库，让「运营在 MongoDB、分析在 ClickHouse」成为一条原生链路而不用外部 ETL。
- **两个能力决定适用性**：增量侧靠 Change Streams，延迟可到数秒；全量侧靠并行多线程回填，TB 级数据数小时内完成。前者决定新鲜度，后者决定首次上线的等待时间。
- **原生 JSON 类型是这套方案的技术核心**：嵌套文档、数组、内嵌对象都保留结构映射过去，查询按路径下推，不必把文档当黑盒字符串解析；代价是路径基数与 schema 推断需要控制。
- **许可姿态明确**：除 UI 外全部扩展自开源的 PeerDB，对在意 vendor lock-in 的团队是可审计、可自建的前提。
- **注意当前边界**：这是**私有预览**、需要申请、可能有排队延迟；表内并行回填、更多监控细化都还在计划中，生产选型前应确认官方最新状态。
