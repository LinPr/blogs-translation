# Supabase 合作：原生 Postgres 复制到 ClickHouse、clickhouse_fdw 及其他

> 原文标题：Supabase Partnership: Native Postgres Replication to ClickHouse, clickhouse_fdw and more
> 原文链接：https://clickhouse.com/blog/supabase-partnership-native-postgres-replication-clickhouse-fdw
> 发布日期：2024-10-29

---

## 核心要点

- ClickHouse 与 Postgres 正在成为「默认数据栈」：前者做分析，后者做事务，两者都坚持开源路线。
- 合作的第一项功能是 **PeerDB 中 Supabase 原生 OAuth 集成**，一键把 Supabase Postgres 加成数据源（Peer），即可开始向 ClickHouse 实时复制。
- PeerDB Cloud 新增 **IPv6 支持**，Supabase 用户不再需要为 IPv4 额外开启 add-on。
- Supabase 的 **`clickhouse_fdw`** 扩展支持从 Postgres 内直接查 ClickHouse，并对 `LIMIT`、`WHERE`、`ORDER BY` 下推；聚合与 JOIN 不下推，但可用参数化视图实现 JOIN 下推。
- PeerDB 正在并入 **ClickPipes**，届时会驱动 ClickPipes 的 Postgres CDC 连接器，预计「未来几个月」可用。
- 复杂 SQL（数十行、含子查询 / `GROUP BY` / JOIN）仍建议直连 ClickHouse，而不是绕道 FDW。

## 导读

事务数据放在 Postgres、分析数据放在 ClickHouse，这个组合已经成为很多团队的默认选择，但把两者接起来的那一段一直是手工活：抓 CDC 工具、填主机名和账号、调 Postgres 的复制参数。这篇公告讲的是 ClickHouse 与 Supabase 合作后，这条链路被缩短到「一键」。文章交代了三件事：PeerDB 里的 Supabase 原生 OAuth 与 IPv6 支持、用 `clickhouse_fdw` 从 Postgres 反向查 ClickHouse 的用法与边界、以及 PeerDB 并入 ClickPipes 的路线图。读完后你能判断这套组合适合什么场景、FDW 在哪里会拖后腿。

---

## Postgres 与 ClickHouse——「默认数据栈」

过去几年里，一种常见的参考架构正在成形：客户把 Postgres 和 ClickHouse 放在一起用，解决他们的大部分数据挑战。

一方面是最流行的开源事务型数据库 Postgres，它非常适合存储和查询应用数据，支撑关键任务的事务型与 Web 应用场景。另一方面是最流行的开源分析型数据库 ClickHouse，它非常适合支撑所有分析与报表场景，为面向客户的应用和内部应用提供动力。两者共享同一种开源精神。这些原因让 Postgres 与 ClickHouse 成为极具吸引力的一对组合，能够解决客户广泛的数据挑战，从而成为「默认数据栈」。

在 [ClickHouse](https://clickhouse.com/)，我们一直致力于让客户能轻松实现这种架构——把 Postgres 和 ClickHouse 一起用。我们朝这个方向迈出的近期一步，是[收购 PeerDB](https://techcrunch.com/2024/07/30/real-time-database-startup-clickhouse-acquires-peerdb-to-expand-its-postgres-support/)——一家领先的 Postgres [CDC](https://en.wikipedia.org/wiki/Change_data_capture) 提供商。这让事务数据能够从 Postgres 无缝复制到 ClickHouse，支撑实时分析与数据仓库场景。

## 宣布与 Supabase 的合作——Supabase 与 ClickHouse，合则更强

作为这个方向上的下一步，我们很高兴宣布与 [Supabase](https://supabase.io/) 合作——一家领先的 Postgres 托管服务提供商。Supabase 的愿景是为应用开发者提供无缝体验，让他们用 Postgres 构建 AI 应用和 Web 应用，并自带开箱即用的身份认证、实时能力、edge functions 等特性。我们对 [ClickHouse Cloud](https://clickhouse.cloud/) 抱有相似的愿景，希望为构建分析应用的开发者和数据工程师提供无缝体验，具备 serverless、自动扩缩容和 ClickPipes 等特性。

我们都致力于服务两个开源社区：Postgres 与 ClickHouse。我们也拥有一个快速增长的共同客户群。这项合作的愿景，是让客户能够无缝集成 Supabase 与 ClickHouse，帮助他们搭起自己的数据栈，并大幅缩短各类应用的上线时间。

> "Supabase 团队很高兴能与 ClickHouse 团队一起打造出色的开发者体验。ClickHouse 和 Postgres 正在迅速成为 Supabase 最大客户的默认数据栈。我们许多增长最快的 AI 客户在扩展过程中都在组合使用这两个开源工具。" —— **Paul Copplestone，Supabase CEO**

> "ClickHouse 非常高兴能与 Supabase 合作，让客户轻松地把两种技术一起使用。通过这项合作，我们希望让 Postgres 开发者更简单地结合使用 ClickHouse，规模化构建实时、数据驱动的应用。" —— **Aaron Katz，ClickHouse Inc. CEO**

下面是一位共同客户 [Adora](https://www.adora.so/) 的证言，他们同时使用 Supabase 和 ClickHouse：

> PostgreSQL 为我们提供了所需的 ACID 保证，ClickHouse 则让我们能够执行在 PostgreSQL 上会超时的复杂分析查询。有了 Supabase 和 ClickHouse Cloud，我们大量的运维复杂度都消失了。有了 PeerDB，我们不必牺牲查询性能或 ACID 保证——数据可以存储在两边的世界里，并且都能查询。我们很期待这项合作后续会带来什么，让 Supabase 和 ClickHouse 的一起使用变得更加无缝。—— **Oliver Tan，Adora.so 创始工程师**

## PeerDB 中的原生 Supabase OAuth：从 Postgres CDC 到 ClickHouse

作为这项合作中宣布的第一项功能，是 [PeerDB](https://peerdb.io/) 里对 Supabase 的原生 OAuth 集成，让 Postgres 到 ClickHouse 的复制变得无缝。有了这项功能，客户只需一次点击就能把自己的 Supabase Postgres 数据库添加为数据源（也就是 Peer），并开始把数据从 Supabase 复制到 ClickHouse，从而支撑实时分析。他们不需要显式输入主机名、数据库名等数据库凭据。PeerDB 还会执行必要的检查，确保 Postgres 已正确配置、可以复制到 ClickHouse。你可以在[这份文档](https://docs.peerdb.io/mirror/cdc-supabase-clickhouse)里找到这个集成的详细步骤，了解如何用 PeerDB 完成从 Supabase 到 ClickHouse 的简单 Postgres 复制。下面是这个流程的快速演示：

[观看演示视频](https://www.youtube.com/watch?v=Mms_N2AA5_k)

我们正在积极把 PeerDB 集成进 [ClickPipes](https://clickhouse.com/cloud/clickpipes)——ClickHouse 的原生摄入服务。这项集成将驱动 ClickPipes 中的 Postgres CDC 连接器。我们预计这项集成将在未来几个月内向客户提供。用于无缝添加 Supabase 作为数据源的原生 OAuth 功能，也会扩展到 ClickPipes。

特别感谢 Supabase 添加了[关键特性](https://supabase.com/blog/supabase-clickhouse-partnership)，比如改进的磁盘管理，以及开放对重要 Postgres 复制相关配置的修改。这些特性对于确保从 Supabase 到 ClickHouse 的 Postgres CDC 顺利集成是必不可少的。

## PeerDB Cloud 中的 IPv6 支持

我们最近在 [PeerDB Cloud](https://peerdb.cloud/) 中加入了 IPv6 支持，让 Supabase 可以成为原生源 Peer。此前，Supabase 客户必须启用一个 add-on 来支持 IPv4，才能把 Supabase 用作复制到 ClickHouse 的源 Peer。这项功能让 Supabase 集成更加顺畅，因为他们不再需要启用 IPv4 add-on；PeerDB 会用 Supabase 默认提供的 IPv6 地址来复制数据。我们计划在 PeerDB 完全集成进 ClickPipes 之后，把 IPv6 支持扩展到 ClickPipes 的 Postgres CDC 连接器。

## clickhouse_fdw：从 Supabase 查询 ClickHouse

![Supabase ClickHouse Reference Archiecture.png](https://cms.clickhouse-dev.com:1337/uploads/Supabase_Click_House_Reference_Archiecture_0213636772.png)

一旦 Supabase 中的应用数据被持续复制到 ClickHouse，用户就可以使用 Supabase 提供的 `clickhouse_fdw` 扩展，从 Postgres 内部开始查询 ClickHouse 中的数据。这带来多种用例：a) 收敛到单一查询接口，同时支撑事务型（OLTP）和分析型（OLAP）应用；b) 提供一种简单方式，把 Postgres 中存储的事务数据与日志、遥测、事件等分析数据做关联。下面这个端到端演示展示了 Postgres CDC 到 ClickHouse 与 `clickhouse_fdw` 的实际效果：

[观看端到端演示视频](https://www.youtube.com/watch?v=SIW-lWawvNc)

{{< figure src="/images/posts/clickhouse/blog-0852-supabase-partnership-native-postgres-replication-clickhouse-fdw/01-flow.svg" caption="双向链路：写入路径上 PeerDB（经 Supabase 原生 OAuth）把 Postgres 的 CDC 复制进 ClickHouse；查询路径上 clickhouse_fdw 让 Supabase 里的 Postgres 反向读 ClickHouse，从而在同一处 JOIN 事务数据与分析数据。" >}}

请注意，`clickhouse_fdw` 支持 `LIMIT`、`WHERE`、`ORDER BY` 等子句下推，但不支持聚合或 JOIN 的下推。若要下推 JOIN，可以使用 FDW 对[参数化视图](https://fdw.dev/catalog/clickhouse/#foreign-table-options)的支持——这是 Supabase 最近新增的一个令人兴奋的特性。演示里展示了它的实际效果。如果你的用例需要更高级的 SQL 查询，比如数十行、包含子查询、`GROUP BY`、JOIN 等，建议直接查询 ClickHouse。

> 💡 **译注**：为什么 FDW 该「只做轻查询」？因为 `clickhouse_fdw` 是 PostgreSQL 的 Foreign Data Wrapper，它在 Postgres 的执行器里工作：能下推的谓词就在 ClickHouse 侧过滤（省传输、省扫描），不能下推的部分（聚合、JOIN）只能把符合条件的行整批拉回 Postgres 再算。这一拉，列式存储和向量化执行的收益就没了，还会把 ClickHouse 的大结果集塞进 Postgres 的内存和网络。所以边界很清楚：过滤、排序、取前 N 行交给 FDW；一旦要聚合或大表 JOIN，要么用参数化视图把 JOIN 也下推，要么直连 ClickHouse。

## 未来还有什么？

我们正在探索一些想法，让 Supabase 与 ClickHouse 的集成对客户更容易。如果你已经在用（或计划使用）Supabase 和 ClickHouse，我们很想聊聊，了解你的用例，并听取你对「怎样让集成更顺畅」的反馈。

请[联系我们](https://clickhouse.com/company/contact)，分享你的 Supabase + ClickHouse 故事，并为更顺畅的集成提供反馈。我们很希望你能参与这段旅程，直接影响我们的路线图！

## 开始集成 Supabase、ClickHouse 与 PeerDB

希望你喜欢这篇博客！如果你想开始使用 Supabase Postgres、ClickHouse，以及用 PeerDB 在两者之间做复制，可以点下面的链接。

* Supabase：[database.new](https://database.new)

* ClickHouse：[clickhouse.com](https://clickhouse.com/)

* 用 PeerDB 做 Postgres CDC：[peerdb.io](https://www.peerdb.io/)

参考 Supabase 团队的博客：https://supabase.com/blog/supabase-clickhouse-partnership

---

## 总结

- **合作落点是「少填几个字段」**：PeerDB 的原生 Supabase OAuth 让你一键把 Supabase Postgres 加为 Peer，不必手填主机名与凭据，PeerDB 还会校验复制所需配置。
- **IPv6 是隐形的体验门槛**：此前 Supabase 用户需要为 IPv4 开 add-on 才能做源 Peer；PeerDB Cloud 支持 IPv6 后这一步被彻底去掉。
- **`clickhouse_fdw` 解决的是查询入口，不是查询能力**：它把 OLTP 与 OLAP 收敛到一个 SQL 接口，但只下推 `LIMIT` / `WHERE` / `ORDER BY`，聚合与 JOIN 会退回 Postgres 执行。
- **JOIN 下推有正规解法**：通过 FDW 的参数化视图把 JOIN 也推到 ClickHouse，这是 Supabase 近期新增的能力。
- **复杂查询请直连**：数十行、含子查询与 `GROUP BY` 的 SQL 走 FDW 会得不偿失，文章明确建议直接查 ClickHouse。
- 一句话：这套组合的分工是「Postgres 定事务与入口、ClickHouse 定分析」，FDW 只是让入口能顺手读到分析结果，别指望它替你跑重查询。
