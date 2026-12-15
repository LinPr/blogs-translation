# 推出 ClickHouse Managed Postgres

> 原文标题：Introducing ClickHouse Managed Postgres
> 原文链接：https://clickhouse.com/blog/postgres-managed-by-clickhouse
> 发布日期：2026-10-29
> 原文作者：Sai Srirampur and Kaushik Iska

---

## 核心要点

- ClickHouse 发布 **ClickHouse Managed Postgres**（原名 Postgres managed by ClickHouse），一个与 ClickHouse 原生集成的全托管 Postgres 服务，把它和 ClickHouse 打包成「统一数据栈」（Unified Data Stack）。
- 底层用**与计算同机的本地 NVMe** 存储，而不是 EBS 这类需要网络往返的卷，磁盘访问延迟从毫秒级降到微秒级；对受 IOPS 与磁盘延迟限制的负载，官方预期同等成本与硬件规格下提速可达 **10 倍**。
- 内置 **ClickPipes 的 Postgres CDC 连接器**做首次全量加载 + 持续增量同步，把 Postgres 数据实时变成分析就绪形态，官方基准称分析侧提速可达 **100 倍**。
- 每个实例自带 **`pg_clickhouse`** 扩展，让 Postgres 充当统一查询层：22 条 TPC-H 查询中已有 **14 条**完全下推，官方称相比标准 Postgres 有 **60 倍以上**的性能提升。
- 企业级能力从第一天就有：主实例最多带 **2 个跨可用区 standby**（基于 quorum 复制）、WAL-G 驱动的自动备份与 PITR/fork、独立读副本；SAML/SSO、IP 允许列表、静态与传输加密、PrivateLink 一并具备。
- 私有预览阶段完全免费，AWS **10 个公有 region**、**50 多种**配置，从 2 vCPU / 8 GB / 118 GB 磁盘到 96 vCPU / 768 GB / 60 TB 存储。

## 导读

这篇文章要回答的是：ClickHouse 为什么要在自己的列式分析库旁边，再做一个托管 Postgres。答案不是「多一个产品」，而是承认绝大多数实时与 AI 应用的真实形态是「事务 + 分析」两套负载并存——Postgres 管 OLTP，ClickHouse 管 OLAP，而两者的缝合历来靠外部管道和自定义应用逻辑，代价高且易碎。文章给出的方案是把缝合做进产品：NVMe 本地盘解决 Postgres 的磁盘瓶颈，CDC 解决数据搬运，`pg_clickhouse` 解决查询面的分裂。读完你能判断这套「统一数据栈」是否适合自己当前的架构，以及它的边界在哪里。

---

今天，我们发布 ClickHouse Managed Postgres（原名 Postgres managed by ClickHouse）：一个快速、可扩展、企业级的托管 Postgres 服务，与 ClickHouse 原生集成，[为实时与 AI 驱动的应用而构建](https://clickhouse.com/resources/engineering/managed-postgres-for-ai-and-real-time-apps)。我们提供的是一套**统一数据栈**，把事务型与分析型负载放在一起，而不引入传统意义上的复杂度。用 Postgres 处理事务、用 ClickHouse 处理分析，团队就能在开源基础上拿到一流的性能与可扩展性，同时显著降低运维开销。

> 本文发布时使用的是旧产品名。当前名称是 ClickHouse Managed Postgres。文中描述的服务与能力没有变化。

开发者拿到的是一个高性能、可扩展的 Postgres 服务，底层是本地 NVMe 存储，对主要受磁盘限制的高速增长负载可带来最高 10 倍的性能提升。借助原生 CDC 能力，只需点击几下就能把 Postgres 里的事务数据同步到 ClickHouse，使其成为分析就绪状态，从而释放最高 [100 倍的分析速度](https://benchmark.clickhouse.com/#system=+lik%7CgQ&type=-&machine=-ca2l%7C6t%7Cg4e%7C6ax%7Cae-l%7C6ale%7Cg-l%7C3al&cluster_size=-&opensource=-&hardware=-&tuned=+n&metric=combined&queries=-)。再配合由 [pg_clickhouse](https://github.com/ClickHouse/pg_clickhouse) 这个 Postgres 扩展驱动的统一查询层，开发者可以构建同时跨越事务与分析的应用程序，而不用维护两套系统。

---

## 开始使用 ClickHouse Managed Postgres

想试用 ClickHouse 原生的 Postgres 服务，请通过此链接注册 Private Preview。

[注册](https://clickhouse.com/cloud/postgres?loc=blog-cta-2812-start-with-clickhouse-managed-postgres-sign-up&utm_blogctaid=2812)

---

以下演示展示了各个部分如何组合成由 Postgres 与 ClickHouse 驱动的统一数据栈。

<iframe width="768" height="432" src="https://www.youtube.com/embed/rpBA13nQxAk?si=Xu1e9FERMcnXgKWh" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

为了做到这一点，我们与 [Ubicloud](https://www.ubicloud.com/) 合作。这是一家开源云公司，提供市面上最快的 Postgres 服务之一，其[创始团队](https://www.ubicloud.com/about-ubicloud)在 Citus Data、Heroku 和 Microsoft 有交付世界级 Postgres 的履历。

> ClickHouse 的大客户、[Beehiiv](https://www.beehiiv.com/) 的 CTO Noah Pryor 表达了对这次发布的期待：「我们很高兴看到 ClickHouse 进入 Postgres 生态。在 Beehiiv，我们的关键业务、面向客户的应用重度依赖 Postgres 与 ClickHouse 两者。我们投入了大量精力去集成这两项技术，因此它们之间更紧密、更原生的集成会实质性简化我们的架构。」

## 为什么需要 ClickHouse Managed Postgres

### 为性能与规模而生的 Postgres

在成千上万家使用 Postgres 的高速增长 AI 公司里，性能与可扩展性总是首先浮现的难题。常见症状包括：写入（主要是更新）变慢、vacuum 变慢、读写的尾延迟上升、长事务造成锁竞争以及 WAL 突然飙升等等。多数情况下，这些问题的根源是磁盘 IOPS 有限、磁盘延迟不理想。如果 IOPS 不受限，Postgres 的运行效率会比今天大多数托管 Postgres 服务更高。

ClickHouse Managed Postgres 是一个企业级托管 Postgres 服务，底层是 NVMe 存储。NVMe 存储与计算物理同机，因此相比 EBS 这类访问磁盘要走一次网络往返的卷，它有数量级更低的磁盘延迟和更高的 IOPS。结果是磁盘访问延迟可以到微秒量级，而不是毫秒。对于主要被磁盘 IOPS 和延迟卡住的高速增长 Postgres 负载，我们预期在同等成本与硬件规格下，相比其他 Postgres 供应商最高有 10 倍提速。

> *「ClickHouse 提供一个原生 Postgres 服务来补足其核心 OLAP 数据库，我们对此很兴奋。NVMe 支撑的 Postgres 性能，加上与 CDC、pg_clickhouse 的无缝集成带来的快速分析能力，对我们构建高速增长的应用非常有吸引力。」* —— Aditya Maru，[Blacksmith.sh](http://blacksmith.sh) 联合创始人

下图展示了磁盘受限负载从传统 Postgres 迁移到 NVMe 支撑的 Postgres 后 P99 延迟的下降。

![postgres-launch-1.png](https://clickhouse.com/uploads/postgres_launch_1_5e02d22e1a.png)

#### Ubicloud 的 NVMe 支撑 Postgres 脱颖而出

为了选出最佳架构，我们评估了许多 Postgres 供应商作为潜在合作方。Ubicloud 之所以脱颖而出，是因为它提供一个可靠的、由 NVMe 存储支撑的 Postgres 服务，正好解决了我们观察到的同一批客户难题，并在真实基准中比其他供应商高出数个数量级。我们计划之后单独写一篇博客，详述评估过程。

我们也评估了其他架构，包括存储与计算分离，结论是对象存储支撑的 Postgres 并不适合 OLTP 负载——这类负载要求稳定可预期的延迟与吞吐。对象存储适合分析，但它较高的延迟和粗粒度的 I/O 让事务型访问模式很难被支撑好。我们会在后续博客里更深入地讨论这个取舍。

### 与 ClickHouse 深度集成

开发者可以把 Postgres 与 ClickHouse 原生集成，从而获得 100 倍更快的分析。这项集成由两个关键能力支撑，它们是统一数据栈的核心：用 Postgres 管事务、用 ClickHouse 管分析，且不带来额外开销。

下图描绘了统一数据栈：Postgres 负责 OLTP，ClickHouse 负责 OLAP，两者之间持续复制，再通过 `pg_clickhouse` 扩展提供统一查询层。

![postgres-launch-2.png](https://clickhouse.com/uploads/postgres_launch_2_5b8721a622.png)

{{< figure src="/images/posts/clickhouse/blog-0762-postgres-managed-by-clickhouse/01-flow.svg"
    caption="统一数据栈的数据路径：事务写进 Postgres，WAL 经 ClickPipes 的 CDC 持续复制到 ClickHouse，分析查询由 pg_clickhouse 在 SQL 层下推，应用始终只面对一条 Postgres 连接。" >}}

### Postgres 到 ClickHouse 的复制

把 Postgres 数据实时、无缝地复制到 ClickHouse，使其分析就绪。我们既支持把既有数据迁移过去的首次全量加载，也支持增量同步的 CDC。该能力由 [ClickPipes](https://clickhouse.com/docs/integrations/clickpipes/postgres) 里的 Postgres CDC 连接器驱动，已经过数百家企业客户的生产检验，每月搬运数百 TB 数据。

我们计划提供更原生的 CDC 能力，包括亚秒级复制延迟、用 logical replication v2 复制进行中的事务以实现可靠的 slot 刷写等，这些都将是我们原生 Postgres 服务的专属能力。

### pg_clickhouse：面向 OLTP 与 OLAP 的统一查询层

每个 Postgres 服务都自带 [pg_clickhouse](https://clickhouse.com/blog/introducing-pg_clickhouse) 这个 Postgres 扩展，让用户可以直接从 Postgres 查询 ClickHouse。它使 Postgres 能充当统一查询层：不仅处理事务，还借助内部的 ClickHouse 完成分析，让开发者构建应用更容易。

`pg_clickhouse` 提供对 ClickHouse 的全面查询下推，以实现高效执行，包括支持 FILTER、JOIN、SEMI-JOIN、聚合、函数等。目前 22 条 TPC-H 查询中有 14 条可完全下推，相比标准 Postgres 带来 60 倍以上的性能提升。

我们会继续把下推能力扩展到更复杂的查询，包括 CTE、窗口函数等等，目标都是让用户直接在 Postgres 层构建快速分析，同时仍然利用 ClickHouse 的能力。

用户可以无缝地在 Postgres 里创建指向底层 ClickHouse 表的外部表（foreign table），并基于这些外部表做分析。随着 `pg_clickhouse` 演进，我们会把这个体验做得尽可能友好，包括为已复制的数据自动创建外部表、把事务与分析查询自动路由到合适的引擎（Postgres 或 ClickHouse）等。

### 企业级 Postgres

#### 不打折扣的可靠性

我们的原生 Postgres 服务从第一天就提供企业级可靠性。我们提供强高可用（HA）：一个主实例最多可带两个分布在不同可用区（AZ）的 standby 实例，采用基于 quorum 的复制。这些 standby 专用于 HA 与自动故障转移，不作为读副本暴露出去，因为那样会影响 HA 保证。读扩展由独立的读副本承担（细节见[此处](https://clickhouse.com/docs/cloud/managed-postgres/read-replicas)）。

在灾难恢复方面，每个服务都带自动备份，支持 fork 与时间点恢复（PITR）。备份运行在 [WAL-G](https://github.com/wal-g/wal-g) 上——这是一个知名的开源 Postgres 工具，负责全量备份以及把 WAL 持续归档到 S3 这类对象存储。WAL-G 最初由 Ubicloud 联合创始人 Daniel Farina 在 Citus Data 期间[创建](https://www.citusdata.com/blog/2017/08/18/introducing-wal-g-faster-restores-for-postgres/)，这也是我们合作团队水准的又一佐证。

#### 建立在 ClickHouse Cloud 的信任之上

它被构建成满足与 ClickHouse Cloud 同等的安全、隐私与合规高标准。作为一项独特合作的一部分，Ubicloud 完全运行在 ClickHouse Cloud 拥有的 AWS 账户内，并遵循平台范围内同样的安全、隐私与治理控制。它已经包含 SAML/SSO、IP 允许列表、静态与传输中的数据加密、PrivateLink（通过支持工单申请）等核心能力，并计划随时间推移进一步对齐并统一到 ClickHouse Cloud 提供的高级能力上。

### 开源优先

这个托管 Postgres 服务建立在开源优先的理念之上。[Postgres](https://github.com/postgres/postgres) 与 [ClickHouse](https://github.com/ClickHouse/ClickHouse) 都是拥有庞大活跃社区的开源数据库。所有把 Postgres 与 ClickHouse 集成起来的组件都是开源的，从提供统一查询层的 [pg_clickhouse](https://github.com/ClickHouse/pg_clickhouse) 扩展，到驱动实时 CDC 与复制的 [PeerDB](https://github.com/PeerDB-io/peerdb)。

我们的战略合作伙伴 [Ubicloud](https://github.com/ubicloud/ubicloud) 同样是一家开源公司，与这一理念深度一致，这也是我们选择合适伙伴的主要因素。我们正在共同为开源生态做贡献，把世界级的 Postgres 交付给社区，这项协作已经在进行中。ClickHouse 团队向 Ubicloud 开源仓库提交的一些关键贡献见[此处](https://github.com/ubicloud/ubicloud/pulls?q=is%3Apr+author%3Aserprex)。

这个开源基础确保没有厂商锁定，让开发者对自己的数据栈拥有完整的控制权、透明度与长期灵活性。

## 试用 ClickHouse Managed Postgres

---

## 开始使用 ClickHouse Managed Postgres

想试用 ClickHouse 原生的 Postgres 服务，请通过此链接注册 Private Preview。

[注册](https://clickhouse.com/cloud/postgres?loc=blog-cta-2813-start-with-clickhouse-managed-postgres-sign-up&utm_blogctaid=2813)

---

我们的团队会在一日内联系你，并与你紧密协作提供早期访问。**私有预览完全免费，不产生任何费用。**

它目前已在 AWS 的 10 个公有 region 可用，提供 50 多种 NVMe 支撑的配置，从 2 vCPU / 8 GB 内存 / 118 GB 磁盘到 96 vCPU / 768 GB 内存 / 60 TB 存储。我们计划在不久的将来扩展到更多 region 以及其他云厂商，包括 GCP 和 Azure。该服务包含所有标准托管服务能力，包括高可用、fork、读副本、PgBouncer、升级等等，以及与 ClickHouse 的深度集成。

> 💡 **译注**：为什么这里反复强调「NVMe 与计算同机」而不是「用了 SSD」？差别在访问路径而不在介质。EBS 这类网络卷的每一次 I/O 都要经过一次网络往返，即使底层是 SSD，延迟也是毫秒量级，而且 IOPS 由卷规格与网络带宽共同封顶。本地 NVMe 走的是 PCIe 直连，延迟降到微秒级，IOPS 随实例规格放大——这正是 Postgres 那几类典型症状（更新慢、vacuum 慢、WAL 峰值时尾延迟飙升）的根因所在。反过来说，本地盘也意味着单机绑定：实例挂了盘就没了，所以高可用必须靠跨 AZ 的 standby 复制来兜，而不是靠存储层的冗余。这两件事是一体的。

## 总结

- **定位是「统一数据栈」而不是又一个托管 Postgres**：卖点在于 Postgres（OLTP）+ ClickHouse（OLAP）+ CDC + `pg_clickhouse` 四件套打包，省掉自建外部管道和双连接的应用逻辑。
- **性能论据押在存储介质上**：本地 NVMe 与计算同机，磁盘延迟从毫秒降到微秒，官方预期同等成本硬件下最高 10 倍提速；分析侧靠 ClickHouse 列式引擎，可达 100 倍。
- **`pg_clickhouse` 是粘合剂，但下推覆盖仍不完整**：22 条 TPC-H 中 14 条可完全下推、提速 60 倍以上；CTE 与窗口函数还在路线图上，复杂查询仍可能落到 Postgres 侧执行。
- **HA 与读扩展是两件事**：最多两个跨 AZ standby 只服务高可用与自动故障转移，不暴露为读副本；读扩展必须另开读副本，混用会破坏 HA 保证。
- **预览期免费，但能力仍在补齐**：AWS 10 个 region、50 多种规格，GCP/Azure 与更原生的 CDC（亚秒延迟、logical replication v2）都还是计划项。
- **开源是全链路承诺**：Postgres、ClickHouse、`pg_clickhouse`、PeerDB、Ubicloud 全部开源，这是「无厂商锁定」说法的实际依据，也是评估长期可迁移性时值得核对的点。
