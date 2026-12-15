# ClickHouse 收购 PeerDB，以 Postgres CDC 集成增强实时分析

> 原文标题：ClickHouse acquires PeerDB to boost real-time analytics with Postgres CDC integration
> 原文链接：https://clickhouse.com/blog/clickhouse-acquires-peerdb-to-boost-real-time-analytics-with-postgres-cdc-integration
> 发布日期：2024-07-30

---

## 核心要点

- ClickHouse 于 2024 年 7 月 30 日宣布收购 PeerDB——一家领先的 Postgres 变更数据捕获（CDC）方案提供商。
- 目标是把 Postgres 这类事务库到 ClickHouse 这类分析库的接入时间大幅压缩：用户只需在现有 Postgres 与 ClickHouse 之间配置一条 mirror。
- PeerDB CDC 技术将集成进 ClickHouse Cloud，提供从 Postgres 到 ClickHouse 的无缝实时复制。
- 早期客户 Vueling Airlines 已用 PeerDB 把 Postgres 到 ClickHouse 的快照时间从 **10 多小时**降到 **15 分钟**。
- 后续路线包括 PeerDB Cloud 与 ClickHouse Cloud 的更深集成，以及对更多 CDC 数据源的支持。
- PeerDB 由 Kaushik Iska 与 Sai Srirampur 于 2023 年中创立，已成长为市场上领先的 Postgres 数据复制公司。

## 导读

这是一篇收购公告，回答的问题是：数据明明在 Postgres 里，为什么分析要等一天。ClickHouse 给出的答案是买下 PeerDB，把 CDC 这一层能力收进 ClickHouse Cloud。文章交代了这次收购要解决的问题、双方 CEO 的判断、一位真实用户的前后对比数字，以及接下来会补齐的方向。读完可以了解 Postgres 到 ClickHouse 的同步为什么一直是短板，以及「配置一条 mirror」这个体验目标背后要做什么。

---

**2024 年 7 月 30 日 - [加州旧金山]** – ClickHouse, Inc.（全球最快、最流行的实时分析数据库背后的公司）非常高兴地宣布收购 PeerDB，一家领先的 Postgres 数据库变更数据捕获（CDC）方案提供商。这次战略性收购彰显了 ClickHouse 为客户交付无与伦比的实时分析与数据集成能力的承诺。

PeerDB 的技术显著缩短了把 Postgres 这类事务数据库中的数据、连通到 ClickHouse 这类分析数据库所需的时间，从而提升开发者在构建实时数据驱动应用时的生产力与价值兑现速度。随着 PeerDB 的 CDC 技术集成进 ClickHouse Cloud，用户将受益于从 Postgres 数据库到 ClickHouse 的无缝实时数据复制。

ClickHouse, Inc. CEO Aaron Katz 表示：「我们很高兴欢迎 PeerDB 加入 ClickHouse。这次收购与我们的使命一致——用最先进、最高效的数据分析方案赋能客户。通过集成 PeerDB 的 CDC 技术，我们将让 Postgres 开发者在构建实时数据驱动应用时走得更快。现在他们只需要在现有 Postgres 数据库与 ClickHouse 之间配置一条 mirror，数据就可供极速分析查询使用。」

PeerDB CEO Sai Krishna Srirampur 对未来的可能性表达了热情，他说：「我们非常兴奋能与 ClickHouse 联手。对 PeerDB 来说，这次收购是自然而然的演进，因为我们已经与 ClickHouse 共享许多热情的用户。Postgres 正在成为事实上的运营数据库，而 ClickHouse 是这个星球上最快的分析数据库。两者都源自同一种开源精神。这次收购弥合了 Postgres 与 ClickHouse 之间的鸿沟，让企业能够把运营数据无缝搬过来做实时分析。」

Vueling Airlines 云架构经理 Javier Erro Garcia 对即将到来的集成表达了期待：「作为 ClickHouse Cloud 和 PeerDB 的双重用户，我对这次收购非常兴奋。用 PeerDB，我们已经把 Postgres 到 ClickHouse 的快照时间从 **10 多个小时**降到 **15 分钟**。把 ClickHouse 强大的分析能力与 PeerDB 的实时数据捕获能力原生结合起来，将极大地简化我们的数据处理工作流。这次集成会让我们更快地构建分析应用，从而在市场上取得竞争优势。」

ClickHouse 与 PeerDB 合计的专业能力，将为开发新功能与能力铺平道路，以满足数据驱动企业不断演进的需求。客户可以期待 PeerDB Cloud 与 ClickHouse Cloud 之间更深的集成，以及对更多 CDC 数据源的支持。介绍此次收购的 ClickHouse [技术博客文章](https://clickhouse.com/blog/clickhouse-welcomes-peerdb-adding-the-fastest-postgres-cdc-to-the-fastest-olap-database)提供了更多细节。

**关于 ClickHouse**

ClickHouse 是一个快速、开源的列式 OLAP 数据库管理系统。它允许用户通过 SQL 查询实时生成分析。ClickHouse 为分析海量数据而设计，凭借无可匹敌的性能、可扩展性与可靠性，被全球各地的行业领军者使用。

**关于 PeerDB**

PeerDB 是一家领先的 Postgres 数据库变更数据捕获（CDC）方案提供商。其技术实现实时数据复制与同步，帮助企业保持数据最新、可访问，以支撑分析与决策流程。

PeerDB 由 Kaushik Iska 与 Sai Srirampur 于 2023 年中创立，此后已成长为市场上领先的 Postgres 数据复制公司。

> 💡 **译注**：为什么 CDC 比「定时全量导出」重要得多？全量快照的做法每次都把整张表搬一遍，10 小时这个量级意味着数据永远落后半天，且导出期间的锁与 IO 会反噬线上事务库。CDC 换了个思路：先做一次初始快照，之后只读 Postgres 的逻辑复制流（WAL 解码），把 INSERT/UPDATE/DELETE 持续重放到 ClickHouse。同步延迟因此从「小时」掉到「秒」，对源库的压力也从「周期性全表扫描」变成「持续增量读取」。文中「配置一条 mirror」听起来轻，但背后要处理 schema 变更、主键与排序键映射、以及 exactly-once 语义——这正是 PeerDB 这类产品存在的价值。

---

## 总结

- 收购解决的是数据接入的最后一公里：ClickHouse 擅长查，但把 Postgres 里持续变化的数据实时搬进来一直要靠外部工具。
- 真实收益有具体数字：Vueling Airlines 的快照时间从 10 多小时降到 15 分钟，这是 CDC 相对全量导出最直观的差别。
- 「风险自担点」在源库侧：CDC 读的是 Postgres 的逻辑复制槽，需要关注 WAL 保留、复制槽堆积对源库磁盘的影响，这些不是 ClickHouse 单方面能解决的。
- 双方的契合点既是技术也是文化：ClickHouse 与 PeerDB 都以开源为根基，也都已经有一批重叠用户，收购更像是把既有的社区协作正式化。
- 路线图明确指向两端——PeerDB Cloud 与 ClickHouse Cloud 的更深集成，以及更多 CDC 数据源，意味着 Postgres 只是起点而非终点。
