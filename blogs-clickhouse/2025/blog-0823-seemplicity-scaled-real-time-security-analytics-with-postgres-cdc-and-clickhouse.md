# Seemplicity 如何用 Postgres CDC 加 ClickHouse 撑起实时安全分析

> 原文标题：How Seemplicity scaled real-time security analytics with Postgres CDC and ClickHouse
> 原文链接：https://clickhouse.com/blog/seemplicity-scaled-real-time-security-analytics-with-postgres-cdc-and-clickhouse
> 发布日期：2025-05-28

---

## 核心要点

- Seemplicity 的 RemOps 平台聚合 **150 多个安全工具**的发现项，原先 Postgres 同时承担事务与分析，随大客户（含大型 Fortune 500）入驻而触及瓶颈。
- 瓶颈成因很具体：频繁 upsert 导致表膨胀、每个租户约 **16 张关联表**按客户克隆、大量按 finding ID 做的多表 JOIN。
- 分析层迁到 **ClickHouse Cloud**，CDC 用 **PeerDB**（2024 年 7 月被 ClickHouse 收购，现属 **ClickPipes**），放弃了 Debezium 的多段式管道（source connector + Kafka + target connector）。
- 效果：原先在 Postgres 里要几分钟甚至超时的看板，现在**秒级到毫秒级**返回；ClickHouse 占用约 **10 TB**，而 Postgres 约为其 **5–6 倍**。
- 每月可在 ClickHouse 中流式写入**数百亿条更新**；多区域架构下数据先进共享 staging 库，再路由到按租户隔离的数据库。
- 用**物化视图**与 **AggregatingMergeTree** 把原先靠 JOIN 拼的查询改成反规范化表，查询时不再需要复杂 JOIN。

## 导读

安全团队的真实困境不是缺工具，而是工具太多：几十个扫描器与告警系统产生的发现项，光分诊就耗掉了大部分时间。Seemplicity 的做法是把所有发现项收进 Postgres，再用 CDC 复制到 ClickHouse 做分析。随着大客户进来，Postgres 的 upsert 膨胀和多表 JOIN 撑不住了，他们把分析负载整体搬到 ClickHouse Cloud + PeerDB。这篇案例讲清了瓶颈是怎么形成的、为什么放弃 Debezium、以及迁移后在看板速度、压缩率与运维信心上的实际收益。

---

今天的安全团队面临一个悖论：工具更多、数据更多，清晰度却更低。几十个扫描器、态势管理器和告警系统同时在跑，普通企业团队花在分诊发现项上的时间，比真正修复它们的时间还多。

[Seemplicity](https://seemplicity.io/) 的解法是充当修复工作的神经中枢。作为业界领先的 RemOps 平台，它把来自 **150 多个工具**的发现项汇总起来——涵盖应用安全、云安全、漏洞管理、渗透测试等等——再用内部业务上下文与威胁情报加以富化，帮助团队更快采取行动。

“与其从不同工具拿到告警和漏洞、再手工在表格或邮件里跟踪，Seemplicity 把所有安全发现项统一摄入一个中心化事务系统，然后借助 Postgres CDC 把数据无缝复制到 ClickHouse 做高性能分析，”首席架构师 Tal Shargal 说。“这让我们能快速对漏洞排优先级，并自动为对应的团队生成可执行任务。可以把它理解成一个由快速分析驱动的智能安全工作流平台。”

但扩展总会带来挑战。随着 Seemplicity 成长并接入更大的客户，其架构的局限变得清晰：Postgres 既跟不上入站数据量，也满足不了面向客户看板的性能要求。团队需要一个新的底座——够快、够可靠，而且是为大规模实时分析而生的。

我们与 Tal 聊了 Seemplicity 如何用 [ClickHouse Cloud](https://clickhouse.com/cloud) 和 PeerDB（现已并入 [ClickPipes](https://clickhouse.com/cloud/clickpipes)）重建后端，为什么可见性与速度同样重要，以及迁移到现代数据栈如何帮助团队在扩张中不失去掌控。

## 撞上 Postgres 瓶颈（以及为什么 CDC 是必需品）

最初，Seemplicity 完全跑在 Postgres 上。这个 OLTP 数据库承担了从数据摄入、富化到看板查询的一切，既是平台运营的支柱，也是分析能力的支柱。有一段时间它运转良好。但随着公司成熟、开始以更高数据量服务大客户，性能开始下滑。

“随着更多客户进驻，包括非常大的 Fortune 500 公司，我们需要显著扩容，”Tal 说。“我们开始思考如何让这条管道架构更现代，让它能扛住这些数据量。”

他们早就在把 Postgres 压到极限。“我们在 Postgres 里做了大量 upsert 和聚合，”Tal 解释道。“膨胀成了问题。它很快就变成了真正的瓶颈：频繁 upsert、表膨胀、越来越长的看板查询。”

平台的大量逻辑依赖跨多张表的 JOIN，这些表共享同一个 finding ID。每个租户约有 16 张关联表，并按客户克隆——这意味着当 Seemplicity 扩到几十个租户时，表数量与 JOIN 数量迅速翻倍。Postgres 在某种程度上能支撑这种模式，但随着发现项数量激增，它变得越来越脆弱，尤其是大租户会贡献数千万甚至上亿个实体。频繁更新和长事务只会让压力更大。

“每天我们都在摄入更多数据、更多更新、更多变更，”Tal 解释道。“到那个时候团队意识到，一条专用的 CDC 管道已经不是可选项——而是必选项。”

## 围绕 ClickHouse 与 ClickPipes 重建

> “我们想把 Postgres 保留为事务层，但我们需要一个专为分析而生的东西。”

为了缓解压力，团队开始重新设计架构，第一步就是解耦分析负载。“我们想把 Postgres 保留为事务层，但我们需要一个专为分析而生的东西，”Tal 说。

选择 ClickHouse 相对直接。团队需要跨数十亿行的亚秒级查询性能。在与多个其它方案对比测试后，他们确信以极快速度著称的列式 OLAP 数据库 ClickHouse 能够满足要求。

最难（也最关键）的问题，是把 Postgres 的每一次 insert、update、delete 都可靠地搬到 ClickHouse。起初团队试过 Debezium，但他们想避开运维负担和多段式管道（源端 connector、Kafka、目标端 connector）的复杂度——那意味着多个故障点。于是他们转向 PeerDB，这是一个开源的、Postgres 原生的 CDC 方案，于 [2024 年 7 月被 ClickHouse 收购](https://clickhouse.com/blog/clickhouse-acquires-peerdb-to-boost-real-time-analytics-with-postgres-cdc-integration)，现已成为 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 的一部分。它提供了他们所需的性能、可靠性与可观测性，又不必自己管理管道的麻烦。

“我是托管产品的拥趸，”Tal 说。“我知道一个由工程师打造、毕生目标就是把 Postgres 里的比特搬到 ClickHouse 的托管产品，会强过我们自己做出来的任何东西。我百分之百确定，如果我们尝试自己实现，风险会更高，要做对也得花多得多的时间。”

![diagram tenants schemas.png](https://cms.clickhouse-dev.com:1337/uploads/diagram_tenants_schemas_756138ffdf.png)

Seemplicity 目前的架构是多区域的：多个 Postgres 实例通过 PeerDB 把数据流式写入 ClickHouse。在每个区域内，数据先落到一个共享的 staging 数据库，再被路由到按租户划分的数据库，以实现隔离与一致性。每个客户都有专属 schema，这让前端可以像以前操作 Postgres 那样操作 ClickHouse。

为了简化分析，Seemplicity 使用了[物化视图](https://clickhouse.com/docs/materialized-views)和 [AggregatingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/aggregatingmergetree) 表。他们原有的许多 Postgres 表（通常靠共享的 finding ID 做 JOIN）已被合并成 ClickHouse 中的反规范化表，从而消除了查询时的复杂 JOIN。“这帮助很大，”Tal 说，“而且是我们在 Postgres 里做不到的另一件事。”

> “我知道一个由工程师打造、毕生目标就是把 Postgres 里的比特搬到 ClickHouse 的托管产品，会强过我们自己做出来的任何东西。我百分之百确定，如果我们尝试自己实现，风险会更高，要做对也得花多得多的时间。”

## 速度、规模，以及心里踏实

迁移到 ClickHouse 带来了大幅性能提升。那些在 Postgres 里要几分钟甚至直接超时的看板和组件，现在 Tal 说是“秒级或毫秒级”返回。这种响应能力意味着无论数据量多大，Seemplicity 都能在所有租户上提供一致的体验。

“更重要的是，”他补充道，“在 ClickHouse 里我很容易知道底层在发生什么。”ClickHouse 的透明度——展示扫描了多少行、数据如何被裁剪、正在读取哪些 part——让优化查询和投放工程精力变得更容易。“它反映了能量花在哪里，”Tal 说。“我们的北极星是让一切尽可能精简。”

压缩也是一个大赢面。Seemplicity 在 ClickHouse 上的占用约 **10 TB**，只是其 Postgres 实例的一小部分。“我猜 Postgres 要大 5 到 6 倍，”Tal 提到。这种空间效率，加上每月可流式处理数百亿条更新的能力，给了他们增长空间，不必担心膨胀或系统吃紧。

但也许最大的收益是心里踏实。ClickHouse 与 ClickPipes 的组合让团队相信分析栈不会在压力下崩溃，也不会需要持续照看。“我们可以信任它，”Tal 说。

> 💡 **译注**：为什么「知道底层在发生什么」在大规模场景里比峰值跑分更值钱？Postgres 的查询计划器一旦选错 JOIN 顺序，你只能看 `EXPLAIN` 猜，而执行过程本身是黑箱；ClickHouse 的 `system.query_log`、`system.parts`、`system.part_log` 把「读了多少行、跳过了哪些 part、为什么跳过」都暴露成可查的表。这意味着优化不再是调参数试错，而是可以直接归因——Tal 说的「能量花在哪里」，正是因为这部分成本能被逐项量化。

## 有把握地做工程

展望未来，Seemplicity 计划把更多数据处理迁进 ClickHouse。目前平台的大部分逻辑仍在 Postgres 里运行，但 Tal 看到了简化的机会。“如果我们能把更多功能迁移并实现在 ClickHouse 而不是 Postgres 上，就能省掉很多复杂度，也有助于我们解决 bug，”他说。

这种演进需要深入理解各部分如何拼在一起。这是 Tal 非常在意的事，也是他努力在团队里培养的东西。“我相信要真正理解自己正在打交道的架构，”他说。“我不喜欢把东西当成理所当然，然后闭上眼睛指望它能跑。我想搞清底层到底在发生什么。这是我的一条内部信条。”

最终目标是持续提升精确度与掌控力。“我们需要确信每一个比特都从 Postgres 传到了 ClickHouse，”Tal 说。有了更快、更可扩展的分析引擎，这个愿景比以往任何时候都更清晰。

> 想试用 ClickHouse、看看它如何提升你团队数据操作的速度与可扩展性，[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。

## 总结

- **先分清事务与分析再谈扩容**：Seemplicity 的问题不是 Postgres 不够强，而是让同一个库同时承担 OLTP 与面向客户的看板查询，两条负载互相争抢资源，一放大就互相拖垮。
- **CDC 是解耦的代价，也是解耦的前提**：把分析拆出去之后，每一次 insert/update/delete 都必须可靠复制——Tal 用的词是「mandatory」，不是「nice to have」。
- **少一跳就少一个故障点**：Debezium 路线是 source connector → Kafka → target connector，PeerDB 把这段压成一条托管管道，省掉的不只是组件数，还有「哪一段出问题了」这类定位成本。
- **反规范化换查询性能**：把原来按 finding ID 跨 16 张表 JOIN 的模型合并成宽表，用物化视图预聚合，代价是写入侧多做计算，换来查询侧不再 JOIN。
- **10 TB vs 5–6 倍**：压缩比是这类安全遥测数据的核心成本项，迁移前值得用真实样本先量一遍，别只看查询跑分。
- **适用边界**：这套方案成立的前提是 Postgres 仍是系统真相来源、分析只读；如果业务需要跨租户的强事务写入，事务层不能一起搬走。另外文中未给出具体表结构、分片策略与 PeerDB 的延迟指标，做容量规划时需要自己压测。
