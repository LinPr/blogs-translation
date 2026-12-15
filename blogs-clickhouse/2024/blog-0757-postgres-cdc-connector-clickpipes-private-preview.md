# ClickPipes 的 Postgres CDC 连接器进入私有预览

> 原文标题：Postgres CDC connector for ClickPipes is now in Private Preview
> 原文链接：https://clickhouse.com/blog/postgres-cdc-connector-clickpipes-private-preview
> 发布日期：2024-11-25
> 原文作者：Sai Srirampur

---

## 核心要点

- ClickPipes 的 Postgres Change Data Capture（CDC）连接器进入私有预览，几次点击即可把 Postgres 复制到 ClickHouse Cloud，同时覆盖持续复制与一次性迁移两种场景。
- 这是 PeerDB 并入 ClickHouse 后原生集成的**第一个版本**：PeerDB 此前已在企业级负载上把 PB 级数据从 Postgres 复制到 ClickHouse。
- 两个客户实测数字：SpotOn 每天数百万笔订单同步延迟在**几秒**级；Vueling 把 Postgres 到 ClickHouse 的快照时间从 **10 小时以上压到 15 分钟**。
- 架构收益有两条：**完整的工作负载隔离**（分析不再影响事务），以及两侧都无需在功能上妥协。
- 能力面包括并行快照（初始加载快 10 倍）、schema 变更复制、分区表、JSONB 与 ARRAY 等复杂类型、复制槽大小监控告警、ClickHouse 侧的引擎/排序键/可空列配置。
- 安全上支持 SSH 隧道与 Private Link、传输全程 SSL；且除 UI 外所有组件都直接扩展自开源 PeerDB（Apache 2.0 系开源仓库），强调无供应商锁定。

## 导读

这是 Postgres CDC 连接器的第一次公开亮相，比 GA 早了半年，所以它讲的是「为什么做这件事」而不是「能力清单有多长」。文章的两个支点值得注意：一是把 Postgres + ClickHouse 定位成「各司其职、互不妥协」的架构，而不是把其中一个引擎硬塞进另一个；二是明确承诺无锁定——除 UI 外全部来自开源 PeerDB。对当时正在用 Debezium 自建管道、或在评估托管 CDC 的团队来说，这篇是判断 ClickHouse 这条路线的起点，也能看出半年后 GA 时那些数字（10 倍加载、秒级延迟）在这时已经成型。

---

![postgres-cdc-connector-clickpipes-private-preview.png](https://cms.clickhouse-dev.com:1337/uploads/postgres_cdc_connector_clickpipes_private_preview_f06bd33c0b.png)

今天，我们很高兴地宣布 ClickPipes 中的 Postgres Change Data Capture（CDC）连接器进入私有预览！它让客户只需几次点击就能把 Postgres 数据库复制到 ClickHouse Cloud，并利用 ClickHouse 获得极快的分析能力。这个连接器同时适用于从 Postgres 做持续复制和一次性迁移这两类场景。

这套体验通过 ClickPipes 原生集成进 ClickHouse Cloud——ClickPipes 是那个为「简化海量数据搬进 ClickHouse」而设计的集成引擎。它省掉了对外部 ETL 工具的依赖，那些工具往往昂贵、缓慢，而且对 Postgres 不具备扩展性。

**[你可以通过这个链接报名私有预览](https://clickhouse.com/cloud/clickpipes/postgres-cdc-connector)**。

提醒一下，几个月前 ClickHouse [携手](https://clickhouse.com/blog/clickhouse-welcomes-peerdb-adding-the-fastest-postgres-cdc-to-the-fastest-olap-database)了 PeerDB——一家领先的 Postgres Change Data Capture（CDC）提供商。PeerDB 已经支撑多种企业级负载，并帮助把 PB 级数据从 Postgres 复制到 ClickHouse。过去几个月，团队努力把 PeerDB 原生集成进 ClickHouse Cloud。这次发布标志着该集成的第一个版本，让用户能够无缝地把数据从 Postgres 搬到 ClickHouse。

Postgres CDC 连接器是与多家已经在跑生产级负载的客户和设计伙伴紧密合作构建的。以下是几句客户评价：

>「PeerDB 对我们来说是颠覆性的，它毫不费力地把几十 TB 数据从我们的 Postgres 数仓迁到 ClickHouse，并让每天数百万笔订单以几秒延迟保持同步。我们对 PeerDB 通过 ClickPipes 原生集成进 ClickHouse Cloud 感到非常兴奋，也期待它为我们打开的所有可能。」—— **[SpotOn](https://www.spoton.com/)**

>「用 PeerDB，我们已经把 Postgres 到 ClickHouse 的快照时间从 10 小时以上压到了 15 分钟。把 ClickHouse 强大的分析能力与 PeerDB 的实时数据捕获能力原生结合，将极大简化我们的数据处理流程。这个集成让我们能更快构建分析应用，在市场中获得竞争优势。」—— **[Vueling](https://www.vueling.com/)**

话不多说，下面是 ClickPipes 中 Postgres CDC 连接器的演示：

（原文此处嵌入一段 YouTube 视频：<https://www.youtube.com/embed/fHuFSmafYUo>）

## Postgres + ClickHouse，一套强大的数据栈

通过无缝的 CDC 集成把 ClickHouse 与 PostgreSQL 一起使用，能组合出强大的数据栈：PostgreSQL 稳健的事务能力加上 ClickHouse 高性能的分析能力。CDC 保证实时同步，让 ClickHouse 能在海量数据集上处理快速查询，而不给 PostgreSQL 增加负担。这个集成交付实时洞察与可扩展的分析，是现代数据驱动工作流的理想方案。以下是这种架构的几个主要优势：

1. **完整的工作负载隔离：** 你可以继续在 Postgres 上构建 OLTP 应用、在 ClickHouse 上构建 OLAP 应用，做到完全的工作负载隔离——分析不会影响你的事务负载。

2. **功能上不做妥协：** 它还允许你用 Postgres 和 ClickHouse 各自的完整能力与特性（例如 SQL 覆盖度、性能等）来构建应用，每个都针对特定负载优化。

我们相信，客户在解决真实数据问题时获得最大价值的做法，是按 Postgres 和 ClickHouse 被设计的方式去使用这些专用数据库，并保留完全的灵活性；而不是依赖那些把一个数据库引擎改造进另一个引擎的方案，从而牺牲掉各自的完整特性集。我们在真实客户中观察到一个明确的[趋势](https://x.com/kiwicopple/status/1851638636590035054)，正走向 Postgres + ClickHouse 架构。

> 💡 **译注**：为什么不建议「用一个引擎兼容另一种负载」？因为事务型与分析型引擎的物理设计是互相拉扯的：Postgres 的行存 + MVCC + B-tree 索引为点查和一致性写入优化，每行开销大、扫描带宽低；ClickHouse 的列存 + 稀疏主键索引 + 向量化执行为大范围扫描与聚合优化，但单行更新代价高。把其中一个改造去承担另一种负载，等于让它在自己不擅长的维度上工作——要么加一堆兼容层牺牲性能，要么放弃某些语义（比如跨行事务）。CDC 的思路相反：不改造引擎，只搬运数据，让每个引擎在自己擅长的负载上保持原样。代价是你要接受「分析数据有一小段延迟」这个前提。

## Postgres CDC 连接器的核心收益

ClickPipes 里的 Postgres CDC 连接器专为 Postgres 与 ClickHouse 打造，确保快速、简单且高性价比的复制体验。以下是客户能获得的主要收益：

### 极快的性能

借助并行快照等特性，你可以实现 10 倍更快的初始加载，在几小时内而非几天内搬完 TB 级数据，并在持续复制（CDC）时获得低至几秒的复制延迟。

### 极简

你只需几次点击、几分钟，就能开始把 Postgres 数据库复制到 ClickHouse。把 Postgres 数据库加为源，选中你想复制的特定表/列，就可以开始了。

### Postgres 与 ClickHouse 的原生特性

这个连接器支持 Postgres 的原生特性，例如 schema 变更复制、分区表、针对复制槽大小的内置监控与告警，以及对 JSONB 和 ARRAY 等复杂类型的支持。

在 ClickHouse 一侧，它支持在复制过程中选择专用表引擎、配置自定义排序键、选择可空列等等。

### 企业级安全

在 ClickHouse，安全是最高优先级，甚至优先于性能与功能。我们把同等水平的安全延伸到了 ClickPipes 的 Postgres CDC 连接器上。它包括 SSH 隧道与 Private Link 等特性，用于安全地连接你的 Postgres 数据库。传输中的数据全程用 SSL 加密。

### 无供应商锁定

Postgres CDC 连接器由 PeerDB 驱动，而 PeerDB 是完全开源的 <https://github.com/PeerDB-io/peerdb/>。除 UI 之外，我们确保所有组件都直接扩展自 PeerDB 开源项目。这体现了我们对开源的承诺，也确保客户不会被供应商锁定。

## 如何报名私有预览？

[![postgres-cdc-clickpipes-private-preview-signup.png](https://cms.clickhouse-dev.com:1337/uploads/postgres_cdc_clickpipes_private_preview_signup_12c9afced9.png)](https://clickhouse.com/cloud/clickpipes/postgres-cdc-connector)

你可以通过填写[这个页面](https://clickhouse.com/cloud/clickpipes/postgres-cdc-connector)上的表单报名私有预览。我们的团队会在一天内联系你，并与你紧密协作提供早期访问。私有预览不产生任何费用，完全免费。这是你亲手体验 ClickHouse Cloud 中原生 Postgres 集成、并直接影响路线图的绝佳机会。期待你的加入！

## 总结

- **这篇是路线起点，不是能力终点。** 私有预览阶段的承诺（10 倍初始加载、秒级延迟、schema 变更自动复制）在半年后的 GA 里被原样兑现，并被数百个生产负载验证——如果你在评估这类产品，把「私有预览阶段的承诺 vs GA 时的实测」对照着读，是判断靠谱与否的好方法。
- **两个客户数字分别对应两类场景。** SpotOn 的「几秒延迟、每天数百万订单」是持续复制；Vueling 的「10 小时压到 15 分钟」是一次性迁移与 resync。同一个连接器两条路径，评估时要拿与自己场景匹配的那个数字。
- **「无锁定」有明确边界：除 UI 外都来自开源 PeerDB。** 这句话意味着核心复制引擎可以自建、可以审计，但托管体验那层（配置、监控、告警的编排）是 ClickHouse 私有的。真要迁移，省下的是内核迁移成本，不是运维编排成本。
- **ClickHouse 侧的可配置项决定数据模型质量。** 表引擎、排序键、可空列在复制时就要定下来，事后再改往往意味着重建表；上线前应当按查询模式先设计好，而不是接受默认值。
- **复杂类型支持不等于零成本。** JSONB 与 ARRAY 能复制过来，但列存引擎对它们的查询模式与 Postgres 完全不同（需要展开、需要合适的类型或 `JSON` 类型选择），迁移后要重新验证查询性能，别假设「搬过来就一样快」。
