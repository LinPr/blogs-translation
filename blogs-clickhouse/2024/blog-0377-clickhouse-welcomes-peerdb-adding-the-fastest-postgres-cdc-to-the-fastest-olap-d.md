# ClickHouse 欢迎 PeerDB：把最快的 Postgres CDC 接上最快的 OLAP 数据库

> 原文标题：ClickHouse welcomes PeerDB: Adding the fastest Postgres CDC to the fastest OLAP database
> 原文链接：https://clickhouse.com/blog/clickhouse-welcomes-peerdb-adding-the-fastest-postgres-cdc-to-the-fastest-olap-database
> 发布日期：2024-07-30
> 原文作者：Ryadh Dahimene and Aaron Katz

---

## 核心要点

- ClickHouse 宣布与专注 Postgres 的变更数据捕获（CDC）厂商 **PeerDB** 合并，PeerDB 团队与社区加入 ClickHouse。
- PeerDB 项目保持 **ELv2** 许可并继续接受贡献；同时把原本商业化的 **PeerDB Enterprise**（含生产级 Helm chart）以同样免费的 ELv2 许可开源。
- Postgres CDC 将作为 **ClickPipes** 的新连接器落地 ClickHouse Cloud；ClickPipes 此前已可靠搬运超过 **1 万亿行**数据，覆盖 Kafka、Amazon S3、Google Cloud Storage。
- 针对使用非 ClickHouse Cloud 连接器的 PeerDB Cloud 付费客户，EOL 定在 **2025 年 7 月 30 日**（即一年后），期间支持与 SLA 不变。
- 不必等待新连接器：PeerDB Cloud 目前仍可注册使用，并提供**一个月免费试用**。
- 客户佐证：Vueling Airlines 用 PeerDB 把 Postgres 到 ClickHouse 的快照时间从 **10 小时以上压缩到 15 分钟**。

## 导读

Postgres 是事务侧的事实标准，ClickHouse 是分析侧的常用选择，把两者之间连起来的那条管道长期是自建工程的重灾区——快照慢、增量漏、对源库侵入大。这篇是 ClickHouse 收购 PeerDB 的公告，重点不在公关辞令而在三个具体决定：PeerDB 与 PeerDB Enterprise 双双开源到 ELv2、Postgres CDC 会以 ClickPipes 连接器的形式并入 ClickHouse Cloud、以及给存量 PeerDB Cloud 客户留了一年的迁移窗口。如果你现在正维护自建的 Postgres→ClickHouse 同步链路，这篇能帮你判断该继续自建还是切到托管方案。

---

我们非常高兴地宣布，ClickHouse 今日与 PeerDB 携手——PeerDB 是一家专注 Postgres 的变更数据捕获（CDC）提供商，我们也很高兴欢迎 PeerDB 团队与社区加入 ClickHouse 大家庭。

我们相信，通过合力，我们能够在两个领先的开源数据库之间提供无缝且高效的集成：Postgres 与 ClickHouse。这将弥合事务型与分析型负载之间的鸿沟，为用户和开发者释放更多价值。此外，与 PeerDB 团队见面后我们更加兴奋，因为两家公司的文化契合度非常明显，工程文化（都以性能为导向！）也高度一致。

> 原文此处嵌入了配套视频：[在 YouTube 观看](https://www.youtube.com/embed/nzJdywZ69CA)

## 一枚数据硬币的两面

关于 Postgres 与 ClickHouse 这对组合，可以说的事情很多。一方面，Postgres 缓慢但确定地攀升到了今天的位置——几乎是 Web 事务后端的既成事实。它以可靠性、开源根基、完整的功能集以及对事务型负载的强力支持著称，因此在 [2024 年 StackOverflow 调查](https://survey.stackoverflow.co/2024/technology#most-popular-technologies-database-prof)中连续第二年把 Postgres 列为第一数据库，一点也不令人意外。

另一方面，在分析领域，过去十年里 ClickHouse 经历了类似的发展。作为一个开源、高性能的列式数据库，它为实时分析而优化，能在不牺牲速度和效率的前提下处理海量数据；ClickHouse 的广泛采用印证了现代软件中对实时分析日益增长的需求。

![一枚数据硬币的两面](https://clickhouse.com/uploads/2_sides_of_a_coin_943a517da9.png)

通过一条高性能且健壮的 CDC 集成，把 Postgres 稳健的事务能力与 ClickHouse 的分析能力连起来，组织就能构建一个混合环境：运营数据无缝流入分析流程。这可以在不牺牲数据一致性和事务完整性的前提下，支撑面向用户的实时洞察与决策，并且已经被众多组织规模化采用，包括 [GitLab](https://about.gitlab.com/blog/2022/04/29/two-sizes-fit-most-postgresql-and-clickhouse/)、[Instacart](https://tech.instacart.com/real-time-fraud-detection-with-yoda-and-clickhouse-bd08e9dbe3f4)、[LangChain](https://clickhouse.com/blog/langchain-why-we-choose-clickhouse-to-power-langchain)、[Cloudflare](https://blog.cloudflare.com/http-analytics-for-6m-requests-per-second-using-clickhouse) 以及[许多其他公司](https://clickhouse.com/comparison/postgresql)。

> 💡 **译注**：为什么 CDC 在 Postgres 上特别难做好？因为 Postgres 的逻辑复制槽（replication slot）是有限且带状态的资源：一旦消费者跟不上，WAL 就会在源库上堆积，最终撑爆磁盘——把分析侧的问题变成事务侧的故障。所以一个合格的 Postgres CDC 工具，核心考验不是「能不能同步」，而是「源库被拖慢或写满的可能性有多低」。这也是下文强调 PeerDB「对源库非侵入」的原因。

## 把变更数据捕获做对

要在 ClickHouse 运行的量级上提供快速可靠的变更数据捕获体验，不是一个容易解决的问题。当我们开始研究为 ClickPipes 提供 Postgres CDC 连接器时，评估了一系列选项，从自研（从零开始或基于开源基础）到授权特定技术。而最初几轮测试的结果很明显：PeerDB 提供了独特的价值主张，与 ClickHouse 的核心原则高度契合。

PeerDB 把全部注意力放在 Postgres 作为数据源上，它解决 CDC 问题的方式不在速度上妥协——快照极快，同时保持可靠与正确。它还格外注意让 CDC 过程对源 Postgres 系统保持非侵入，因为后者往往是关键的业务系统。其他特性包括目标端查询成本控制、重新同步能力、对复制槽增长的监控与告警、schema 演进、丰富的数据类型映射，以及对 ClickHouse `ReplacingMergeTree` 的使用。

Vueling Airlines 的云架构经理 Javier Erro Garcia 表达了对这次集成的期待：

> "作为 ClickHouse Cloud 和 PeerDB 的双重用户，我对这次收购感到非常兴奋。我们已经用 PeerDB 把 Postgres 到 ClickHouse 的快照时间从 10 小时以上降到 15 分钟。把 ClickHouse 强大的分析能力与 PeerDB 的实时数据捕获能力原生结合起来，将极大简化我们的数据处理流程。这次集成会让我们更快地构建分析应用，在市场上获得竞争优势。"

## 这对 PeerDB 项目意味着什么？

[PeerDB](https://github.com/PeerDB-io/peerdb) 项目继续保持 ELv2 许可，并继续开放贡献。此外，我们很高兴地宣布，我们同时把 [PeerDB Enterprise](https://github.com/PeerDB-io/peerdb-enterprise) 也以同样自由开放的 ELv2 许可发布——它目前是一个商业专有产品，包含生产级 Helm chart。这让任何 PeerDB 用户今后都能轻松运行自管理的生产级 CDC 负载。

## 这对 PeerDB Cloud 产品意味着什么？

ClickHouse Cloud 已经自带专用的数据摄入平台，即 ClickPipes。ClickPipes 是一个集成引擎，简化了从多种来源摄入数据的过程，包括 Apache Kafka、Amazon S3 和 Google Cloud Storage。截至今天，ClickPipes 已被用于可靠且高效地把超过 1 万亿行数据搬进 ClickHouse Cloud。

通过与 PeerDB 携手，我们会为 ClickPipes 增加一个新的连接器来支持 Postgres CDC 场景，由 PeerDB 提供动力。它会完全集成进 ClickHouse Cloud 的体验，并在可扩展性、监控和基础设施方面共享同样的底座。

我们理解数据工程层面的变更需要时间落地。因此，我们决定把使用非 ClickHouse Cloud 连接器的 PeerDB Cloud 存量付费客户的终止服务（EOL）时间定在一年之后，即 2025 年 7 月 30 日。这是为了确保那些早早押注 PeerDB 技术并帮助它成功的组织，有足够时间规划有序迁移。客户将获得与其合同承诺一致的支持和 SLA，我们也会在需要时协助制定个性化的迁移方案。

## 我想搭 Postgres 到 ClickHouse Cloud 的 CDC，需要等 ClickPipes 的 Postgres CDC 上线吗？

不需要，你今天就可以注册 PeerDB Cloud 产品，把你的 Postgres 数据库连到 ClickHouse Cloud。对想立刻开始的用户，我们计划按现有条款继续提供这项服务，其中包括一个月的免费试用。

![PeerDB 演示](https://clickhouse.com/uploads/peerdb_demo_b642a3ae51.gif)

一旦 ClickPipes 的等价 Postgres CDC 连接器正式可用，我们会留出一段时间，让 PeerDB Cloud 用户停掉旧的管道，并在 ClickPipes 里重新把 Postgres CDC 管道声明出来——在那里他们可以利用完整的连接器生态和 ClickHouse Cloud 特性。

## 接下来做什么？

虽然我们对把 Postgres CDC 能力带给 ClickHouse Cloud 非常兴奋，但事情不止于此，PeerDB 的基础是扎实且可扩展的。在整合 Postgres CDC 能力之后，我们计划把源端 CDC 连接器目录扩展到其他类型的数据库。这将主要由需求驱动，我们很希望[听到你的反馈](https://clickhouse.com/company/contact)，告诉我们下一步应该增加哪种 CDC 源连接器。

## 联系我们！

一如既往，ClickHouse 团队很荣幸有机会与你合作。无论你已经在使用 PeerDB，还是对高效的 Postgres CDC 能力感兴趣，都请[联系我们！](https://clickhouse.com/company/contact)

---

## 总结

1. **这次合并解决的是「管道」而不是「数据库」问题**：Postgres 与 ClickHouse 各自的位置早已稳固，真正的摩擦在两者之间那条需要自建的同步链路。把 PeerDB 并入 ClickPipes，等于把这条链路的运维责任从用户转移到平台。
2. **双重开源是这次公告里最实在的部分**：不只是 PeerDB 项目保持 ELv2，连原本商业化的 PeerDB Enterprise（含生产级 Helm chart）也一并开源。这意味着不想上托管版的团队依然可以自管理，不必被锁在 ClickHouse Cloud 上。
3. **存量客户的迁移窗口是一年**：PeerDB Cloud 对使用非 ClickHouse Cloud 连接器的付费客户 EOL 为 2025-07-30，期间 SLA 不变。如果你的管道跑在 PeerDB Cloud 上，现在就该规划「停旧管道、在 ClickPipes 重新声明」的动作。
4. **不必等待**：新连接器还没 GA，但 PeerDB Cloud 现在就能连 ClickHouse Cloud，且有一个月免费试用——可以先验证数据模型和类型映射，等 GA 后再迁。
5. **评估 CDC 工具时该看什么**：快照速度只是入场券，更关键的是对源库的侵入程度（复制槽堆积会反噬事务库）、数据类型映射的完整度、schema 演进支持，以及目标端查询成本控制。这也是文中列出的 PeerDB 特性清单的实际意义。
