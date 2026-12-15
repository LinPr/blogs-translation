# 🗽 Postgres Summit US 2026 回顾

> 原文标题：🗽 Postgres Summit US 2026 retrospective
> 原文链接：https://clickhouse.com/blog/postgres-summit-us-2026
> 发布日期：2026-10-07

---

## 核心要点

- ClickHouse 首次赞助 Postgres 会议：在纽约举办的 Postgres Summit US 2026 上，主讲《Postgres in da ClickHouse》一场，演示四件把 Postgres 与 ClickHouse 打通的技术。
- 四件技术分别是：`pg_stat_ch`（把每条查询的指标写进 ClickHouse 供排查）、`pg_clickhouse`（用原生 Postgres SQL 查 ClickHouse 表，**22 条 TPC-H 查询中已下推 16 条**）、`chdb_hook`（用 `COPY` 传 URL 直接读写数据湖文件）、`WalShadow`（从物理 WAL 做亚秒级复制）。
- 会上值得关注的新特性有三个：Robert Haas 的 `pg_plan_advice` 计划进 **Postgres 19**；Peter Geoghegan 的索引预取（index prefetching）目标 **Postgres 20**，走并行异步 I/O，`bitmap scan` 需读后排序而它不需要；Amit Kapala 对开源 CDC 插件生态的横向梳理。
- 一个有意思的区分：`pg_plan_advice` 让用户影响计划器而**不改写 SQL**，这与 Postgres 社区长期拒绝给 SQL 语法加 "hints" 的立场一致。
- 索引预取被形容为「无需努力就能拿到的特性」（no-effort feature）：升级到 Postgres 20 即可获得，无需改任何查询。
- ClickHouse 下一步继续赞助 11 月在瓦伦西亚举办的 PGConf.EU，并参与 Postgres Ecosystem Foundation 的半日议程。

## 导读

这是一篇会议回顾，而不是技术方案文。作者 David Wheeler 以 `pg_clickhouse` 维护者的身份，记录了 ClickHouse 首次赞助 Postgres 会议的经历：自家那场讲什么、展台上被问了什么，以及他在 hallway track 里听到的六七场印象深刻的分享。对读者的实际价值集中在两处——一是「Postgres 与 ClickHouse 如何打通」的四件技术各自解决什么问题，二是 Postgres 19／20 两个版本里即将落地的计划器与索引扫描改进。如果你只关心产品动态，看核心要点即可；想了解 Postgres 社区当前的关注焦点，第四节值得细读。

---

上周，若干位 HouseCats 在纽约参加了 [Postgres Summit US 2026](https://2026.postgressummit.us)，ClickHouse 是赞助方之一。我很享受这段通勤：每天坐 20 到 30 分钟地铁。我的同事 [Zoe](https://clickhouse.com/authors/zoe-steinkamp "Zoe Steinkamp")、[Amog](https://clickhouse.com/authors/amog-iska "Amog Iska") 和 [Josh](https://clickhouse.com/authors/josh-ventura "Josh Ventura") 飞过来守展台、见社区。我们在 [The Tyger](https://www.thetygernyc.com) 和 [Raku](https://www.rakunyc.com/pages/menu-east-village) 一起吃了两顿很棒的晚饭，由 [Zoe](https://clickhouse.com/authors/zoe-steinkamp "Zoe Steinkamp") 组织。笑了很多。

第一天是周三，我很快就融进了会议天然的社交氛围里。不少参会者来到我们展台，不全是为了我们的[黄色大象和杀手贴纸](https://lnkd.in/p/gTx3j83c)，也不全是为了有机会赢一只装在 [Totoro](https://en.wikipedia.org/wiki/My_Neighbor_Totoro "My Neighbor Totoro on Wikipedia") 背包里的 [皮卡丘](https://en.wikipedia.org/wiki/Pikachu "Pikachu on Wikipedia") 玩偶，而是想知道我们到底是怎么把 Postgres 和 ClickHouse 集成起来的。

## Postgres in da ClickHouse {#postgres-in-da-clickhouse}

幸运的是，我正好有一场早场分享就讲这个主题：[Postgres in da ClickHouse](https://postgresql.us/events/postgressummitus2026/schedule/session/2473-postgres-in-da-clickhouse/)。我们欢迎所有人来，结果到场人数相当不错。演讲从背景讲起：[ClickHouse](https://github.com/ClickHouse/ClickHouse "ClickHouse on GitHub") 这个开源分析型数据库、[ClickHouse Cloud](https://clickhouse.com/cloud "ClickHouse Cloud") 这个平台，以及我们最新的产品 [ClickHouse Managed Postgres](https://clickhouse.com/cloud/postgres) 如何嵌进我们「默认数据栈」的构想。剧透：用 Postgres 无缝承担 [OLTP](https://en.wikipedia.org/wiki/Online_transaction_processing "Wikipedia: Online transaction processing") 负载，用 ClickHouse 承担 [OLAP](https://en.wikipedia.org/wiki/Online_analytical_processing "Wikipedia: Online analytical processing - Wikipedia") 负载。

怎么个无缝法？我演示了四件让 Postgres 与 ClickHouse 集成更顺滑的技术：

*   [pg_stat_ch](https://clickhouse.com/blog/pg_stat_ch-postgres-extension-stats-to-clickhouse "pg_stat_ch: a PostgreSQL extension that exports every metric to ClickHouse") 把每条 Postgres 查询的指标记录进 ClickHouse 分析栈，用于[查询洞察](https://clickhouse.com/blog/postgres-query-insights-clickhouse-cloud "Introducing Postgres Query Insights in ClickHouse Cloud")。感谢 [Amog](https://clickhouse.com/authors/amog-iska "Amog Iska") 帮我补上知识空白，回答了一些相关问题。
*   [pg_clickhouse](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/introduction "ClickHouse Docs: pg_clickhouse")，我的孩子，让人能用原生 Postgres SQL 从 Postgres 查询 ClickHouse 表。它目前[把 22 条 TPC-H 查询中的 16 条下推](https://clickhouse.com/blog/pg_clickhouse-whats-new-july-2026 "What's new in pg_clickhouse v0.10.0: Subqueries, TPC-H Speedups, C Driver, and Aggregates")到 ClickHouse，覆盖几乎全部 Postgres 数据类型和聚合函数。
*   [chdb_hook](https://clickhouse.com/docs/products/managed-postgres/extensions/chdb/chdb_hook "ClickHouse Docs: chdb_hook") 模块把 URL 传给 Postgres 的 [COPY](https://www.postgresql.org/docs/current/sql-copy.html "PostgreSQL Docs: COPY") 命令，就能高效灵活地导入导出数据湖文件。它支持 ClickHouse 全部[数据格式](https://clickhouse.com/docs/reference/formats "ClickHouse Docs: Formats for input and output data")和云对象存储平台，并且[表现优于同类扩展](https://clickhouse.com/blog/introducing-chdb-postgres "Introducing chdb Postgres extension: High-performance imports from cloud storage")。
*   [WalShadow](https://clickhouse.com/blog/introducing-walshadow "Introducing WalShadow: Sub-second Postgres replication to ClickHouse from physical WAL") 提供从 Postgres 到 ClickHouse 的物理复制，让你的分析查询能拿到亚秒级的数据可见性。

演示功能、公布基准结果的过程让我格外满足——台下不少人在点头，有人心里记了笔记，有人当场就写了。他们也确实跟进来了。展台前关于产品和集成的提问源源不断，还有好几个人在走廊里拦住我细问。

> 💡 **译注**：为什么「免费的索引／计划改进」值得在会上专门讲？Postgres 的性能优化长期依赖用户改 SQL 或加索引，这类改动有风险、有回归、要评审。而 `pg_plan_advice` 和索引预取都走另一条路——把优化能力做成升级即得、无需改代码的形式。对运维团队来说，这意味着升级窗口的风险收益比变了：过去升级主要是拿安全补丁和新 SQL 语法，现在可能直接换来一个数量级的扫描性能。

## 分享亮点 {#session_highlights}

演讲的压力过去了，我放松下来，每天听几场，新老朋友都有。挑几个亮点。

### 计划建议

Postgres committer Robert Haas [介绍了 pg_plan_advice](https://postgresql.us/events/postgressummitus2026/schedule/session/2450-pg_plan_advice-plan-stability-and-user-planner-control-for-postgresql/ "pg_plan_advice: Plan Stability and User Planner Control for PostgreSQL?")，这是他加进即将发布的 Postgres 19 的特性，他也讲了实现过程中的一些技术难点和取舍。我很欣赏 Postgres committer 们坚持不给 SQL 语法加 "hints" 的立场；而这个特性看起来是个很好的工具，让用户在不改 SQL 的前提下也能影响计划器。

### 索引预取

Committer Peter Geoghegan 讲了[索引预取概览](https://postgresql.us/events/postgressummitus2026/schedule/session/2448-an-overview-of-index-prefetching/)，他希望赶上 Postgres 20 落地。它通过并行的[异步 I/O](https://en.wikipedia.org/wiki/Asynchronous_I/O "Wikipedia: Asynchronous I/O") 让普通索引扫描大幅改善，而不是退回到 `bitmap scan`——后者读完之后还必须对数据排序。它对未缓存数据的收益最大，那里并行读的性能已经能追上 bitmap 索引扫描。正如会议组织者 Chelsea Dole 向我指出的，Peter 经常交付「无需努力的特性」：落地之后，索引预取不需要你做任何事就能享受！任何升级到 Postgres 20 的人都直接获得更好的索引扫描性能。

### 开源 CDC

Committer Amit Kapala 梳理了开源 [CDC 插件](https://postgresql.us/events/postgressummitus2026/schedule/session/2338-comparative-study-of-postgresql-cdc-plugins-and-open-source-consumer-ecosystems/ "Comparative Study of PostgreSQL CDC Plugins and Open-Source Consumer Ecosystems")的范围。每一个都服务特定场景：in-core 逻辑复制用于物理备库，[Debeezium](https://debezium.io "Debeezium: Stream changes from your database") 用于事件流，而我们自己的 [PeerDB](https://www.peerdb.io "Fast, simple, and cost effective Postgres replication") 用于数据仓库。我很钦佩 Amit 持续改进逻辑复制的投入。不知道他怎么看待 [WalShadow](https://clickhouse.com/blog/introducing-walshadow "Introducing WalShadow: Sub-second Postgres replication to ClickHouse from physical WAL")？我当时该问的。

### 没有讣告

富士通的 Gary Evans 讲了[一场有趣的分享](https://postgresql.us/events/postgressummitus2026/schedule/session/2308-30-years-of-postgresql-and-zero-obituaries/ "30 Years of PostgreSQL and Zero Obituaries")，回顾那些号称要「杀死」SQL 和 PostgreSQL 的技术们的漫长历史。他展示了一片相当广阔的墓地，包括 NoSQL、横向扩展（「web scale」）和向量搜索——它们都曾以专门的数据库服务器出现，后来都被 Postgres 的新特性或扩展取代了（JSON/JSONB、Citus、pgVector）。

### 秘密解码环

微软的 Claire Giordano 做了一场关于 Postgres 复制基础的趣味演讲。她那个[秘密解码环](https://postgresql.us/events/postgressummitus2026/schedule/session/2431-a-secret-decoder-ring-for-postgres-replication-a-beginners-guide/ "A Secret Decoder Ring for Postgres Replication: A Beginner's Guide")让我这个复制领域的票友学到了很多。

### 非洲的 PostgreSQL 社区

社区倡导者 Benedict Kofi Amofah 给我们讲了快速演进的[非洲 Postgres 组织](https://postgresql.us/events/postgressummitus2026/schedule/session/2305-from-the-ground-up-building-and-growing-postgresql-communities-in-africa/ "From the Ground Up: Building and Growing PostgreSQL Communities in Africa")，从马达加斯加、肯尼亚、加纳、喀麦隆和多哥开始，还有更多在筹备中。也许并不意外，这种自发的用户组复刻了南美社区组织者更早的经历，再往前则是北美和欧洲。世界很快将全是 Postgres！

### CloudNative 扩展

EnterpriseDB 的 Gabriele Fedi [梳理](https://postgresql.us/events/postgressummitus2026/schedule/session/2316-cloudnativepg-rethinking-postgresql-extensions-in-kubernetes/ "CloudNativePG: Rethinking PostgreSQL Extensions in Kubernetes")了 [CloudNativePG](https://cloudnative-pg.io "Run PostgreSQL the Kubernetes way") 的扩展打包历史与现状。这场对我特别有趣，因为我帮忙把 [extension_control_path](https://www.postgresql.org/message-id/E1tumbY-003Dl3-2o%40gemulon.postgresql.org) 特性加进了 Postgres，它让 CloudNativePG 能从 Kubernetes 里的只读 OCI 镜像加载扩展文件。为了表示认可，我周末花了点时间[给 pg_clickhouse 加上了 CloudNativePG 扩展 OCI 镜像](https://github.com/ClickHouse/pg_clickhouse/pull/390 "ClickHouse/pg_clickhouse#390 Add CloudNativePG OCI images")。

### 分页理论

我特别想听苹果的 Stephen Brandon 那场 [The Pager is the Product: PostgreSQL in Cloud Environments](https://postgresql.us/events/postgressummitus2026/schedule/session/2452-the-pager-is-the-product-postgresql-in-cloud-environments/)。可惜听了十分钟我就得走——我被 page 了！🤣（别担心，一切正常。）

### 走廊里的交流

我在走廊里也遇到或重聚了一大票人。我和前同事、来自 [PGX](https://pgexperts.com "PostgreSQL Experts, because your data is your business") 的 Christoph Pettus 聊了一个正在进行中的项目：往 Postgres [build farm](https://buildfarm.postgresql.org) 里加 Mac Mini；和 [VillageSQL](https://villagesql.com/) 的 Dominic Preuss 聊了 Postgres 扩展生态；和 [AWS](https://aws.amazon.com "Amazon Web Services") 的 Dave Cramer 聊了跨厂商、跨供应商维护开源扩展和其他生态工具的难处。

我向 Dave 推销了 11 月 [PGConf.EU](https://2026.pgconf.eu "PostgreSQL Conference Europe 2026") 上的 [Postgres Ecosystem Foundation](https://2026.pgconf.eu/community-events/postgres_ecosystem_foundation/) 议程，我们会在那里商讨如何开始着手解决这些难题。这场半天的议程是我和 Percona、EDB、PgEdge 的同事一起组织的。Dave 那天来不了，但*你*应该来！

说到扩展，我还和苹果的 Soumava Ghosh 与 Corey Huinker、微软的 Divya Bhargov、pganalyze 的 Lukas Fittl 聊了不少问题，包括扩展升级、Postgres 大版本升级、调试扩展（以及 Postgres 核心！）的问题。Percona 的 Tarus Balog 则就[我那场演讲](#postgres-in-da-clickhouse)里提到的 Postgres ClickHouse 扩展和工具聊了许久。

### 这么多人

[Postgres Summit US 2026](https://2026.postgressummit.us) 是个规模适中但仍在成长的会议。尽管如此，我还是见了*特别多的人*！我很享受和这些人的叙旧：Joe Conway（AWS）、Robert Treat（AWS）、Stacey Haysler（PGX）、Chelsea Dole（Citadel）、Gabriele Bartolini（EDB）、Peter Geoghegan（AWS）、Corey Huinker（苹果）、Jelte Fennema-Nio（MotherDuck）、Claire Giordano（微软）、Bruce Momjian（EDB）、Jan Wiek（他本人）、Jonathan Katz（Databricks），以及来自 Supabase、Aiven、苹果、Pinecone 和至少八家我现在想不起名字的公司的工程师们。

然后我周末大部分时间都在睡觉。

## 还有更多 {#theres_more}

[PostgreSQL 活动日历](https://ics.postgresql.life)每年列出几十场全球性、区域性和本地的 Postgres 社区会议。也许上百场？我不知道，反正*很多*。这是 ClickHouse 第一次涉足 Postgres 会议赞助，但只是开始。在我看来是个很好的开始。下一步，我们赞助 11 月在瓦伦西亚举办的 [PGConf.EU](https://2026.pgconf.eu "PostgreSQL Conference Europe 2026")。我会到场讲前面提到的 [Postgres Ecosystem Foundation](https://2026.pgconf.eu/community-events/postgres_ecosystem_foundation/) 项目，另外还有[如何为 PostgreSQL 文档做贡献](https://www.postgresql.eu/events/pgconfeu2026/schedule/session/7973-how-to-contribute-to-the-postgresql-documentation/ "How to Contribute to the PostgreSQL Documentation")。瓦伦西亚见！

---

## 今天就开始使用 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-2544-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=2544)

---

## 总结

- **这是产品动态，不是技术方案**：四件集成技术（`pg_stat_ch`、`pg_clickhouse`、`chdb_hook`、`WalShadow`）在此只被点名，各自的机制要去对应文章看；本篇的价值是给出它们的定位与相互关系。
- **Postgres 19／20 两个升级值得提前规划**：`pg_plan_advice` 计划在 19，用外部建议影响计划器而不改 SQL；索引预取目标在 20，走并行异步 I/O，对未缓存数据收益最大且零改造。
- **「无需努力的特性」对运维最有价值**：索引预取不需要改查询、不需要改配置，升级即得。这类特性会显著改变升级窗口的优先级排序。
- **社区对 hints 的拒绝是有意为之**：`pg_plan_advice` 之所以做成独立机制而不是 SQL 语法，是为了不把执行计划钉死进应用代码。这一点在设计自己的 SQL 调优策略时也值得借鉴。
- **CDC 插件选型取决于场景**：in-core 逻辑复制面向物理备库，Debezium 面向事件流，PeerDB 面向数据仓库，WalShadow 走物理 WAL 求亚秒可见性——没有通用最优解。
- **后续动作**：11 月 PGConf.EU 上的 Postgres Ecosystem Foundation 半日议程，聚焦跨厂商维护扩展与生态工具的共同难题。
