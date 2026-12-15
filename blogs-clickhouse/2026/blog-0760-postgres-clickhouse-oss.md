# PostgreSQL + ClickHouse：开源统一数据栈

> 原文标题：PostgreSQL + ClickHouse as the Open Source unified data stack
> 原文链接：https://clickhouse.com/blog/postgres-clickhouse-oss
> 发布日期：2026-01-23
> 原文作者：Lionel Palacin

---

## 核心要点

- 开源统一数据栈由**四个组件**组成：Postgres（记录系统）、ClickHouse（分析）、PeerDB（CDC 复制）、pg_clickhouse（把分析查询从 Postgres 转给 ClickHouse），代码在 [ClickHouse/postgres-clickhouse-stack](https://github.com/ClickHouse/postgres-clickhouse-stack)。
- 落地有两种模式：**CDC** 适合运营型实时分析（所有写入进 Postgres，PeerDB 把变更流到 ClickHouse），**split-writes** 适合可观测性/事件类数据（分析数据直接写 ClickHouse，不必进 Postgres）。
- Postgres 与 ClickHouse 并存的架构并不新——GitLab 早在 **2022 年**就公开描述过。
- 从「只用 Postgres」切到这套栈只需四步：建库、PeerDB 复制、配 pg_clickhouse 外部数据包装器、把查询指向新表；应用侧改动只是**一个连接字符串**。
- pg_clickhouse 让分析查询对应用透明地卸载到 ClickHouse，无需重写 SQL；也可以让应用直连 ClickHouse。
- 托管版把同样的架构收进一个 ClickHouse Cloud 账号：用 **ClickPipes** 替代 PeerDB，pg_clickhouse 预装并配置好。

## 导读

这篇讲的是「为什么要用两个数据库、以及怎样不为此付出重构代价」。核心论点很直接：PostgreSQL 与 ClickHouse 不是竞争关系，而是分别对应事务与分析的两块拼图，而 CDC 加查询卸载这两件工具已经成熟到可以让它们在同一个应用背后共存。文章给出了两种落地模式、四步迁移路径，以及一组判断「什么时候该一开始就上这套栈」的条件。读完你能拿到一张可执行的自托管路线图，也能判断自己是否真的需要它。

---

我们[最近发布了一项托管服务，把 PostgreSQL 与 ClickHouse](https://clickhouse.com/blog/postgres-managed-by-clickhouse) 组合成单一的统一数据栈。目标很简单：让团队并行跑事务与分析负载，而不必把多个系统缝起来、或维护复杂的管道。这次发布反映的是我们在生产环境中反复看到的一个模式：PostgreSQL 继续充当记录系统，ClickHouse 负责规模化分析。

> 从 PostgreSQL 起步，用 ClickHouse 扩展。

本文从托管服务退一步，聚焦它的开源基础。我们展示如何用开源组件搭出同一套统一数据栈、这套集成实际怎么工作，以及如何在不重写应用、不重建管道的前提下把分析负载卸载到 ClickHouse。

[观看该数据栈的演示视频](https://www.youtube.com/watch?v=4hM1nKtXn04)

## 介绍一套开源数据栈

开源统一数据栈[发布在 GitHub 上](https://github.com/ClickHouse/postgres-clickhouse-stack)，结构简单，建立在四个开源组件之上：

-   [Postgres](https://github.com/postgres/postgres) 是这套数据栈的主数据库，充当记录系统并处理全部事务负载。

-   [ClickHouse](https://github.com/ClickHouse/ClickHouse) 是这套栈里专门打造的开源分析数据库。随着数据量增长，它是处理分析负载的首选。

-   [PeerDB](https://github.com/PeerDB-io/peerdb) 是一个开源工具，把数据从 PostgreSQL 流式传输到数据仓库，包括 ClickHouse。它使用变更数据捕获（CDC）把 insert、update、delete 近实时地复制到 ClickHouse。

-   [pg_clickhouse](https://github.com/ClickHouse/pg_clickhouse) 是一个开源 Postgres 扩展，让你直接在 PostgreSQL 里对 ClickHouse 跑分析查询，无需重写任何 SQL。

这四个组件合在一起构成开源统一数据栈。下图是这套栈的概览。

![开源统一数据栈的整体结构](https://clickhouse.com/uploads/postgres_oss_diagram_1_e72845a9a9.jpg)

### 实现这套栈

把 PostgreSQL 与 ClickHouse 并排运行是一个相当成熟的模式。许多团队在生产中使用这种架构，GitLab [早在 2022 年就公开描述过](https://about.gitlab.com/blog/two-sizes-fit-most-postgresql-and-clickhouse/)。具体实现取决于负载形态，主要分两种模式：变更数据捕获（CDC）与 split-writes。

#### 变更数据捕获（CDC）

**组件**：Postgres、ClickHouse、PeerDB 以及 pg_clickhouse（可选）。

这种方式非常适合运营型、实时分析负载——分析直接跑在应用数据上。常见用例包括零售平台、金融系统，以及 CSM 或 CRM 类应用。

PostgreSQL 保持记录系统的地位。所有写入都进 PostgreSQL，PeerDB 通过 CDC 把 insert、update、delete 流进 ClickHouse。ClickHouse 维护一份近实时的数据副本，让分析查询能跑在最新状态上，同时不给事务数据库增加额外负载。

借助 pg_clickhouse，应用可以继续把事务查询与分析查询都发给 PostgreSQL，由它透明地把分析查询卸载到 ClickHouse。这样应用侧改动极小。需要时，应用也可以直接查询 ClickHouse。

**客户示例**：[Seemplicity](https://clickhouse.com/blog/seemplicity-scaled-real-time-security-analytics-with-postgres-cdc-and-clickhouse)、[Sewer AI](https://clickhouse.com/blog/sewerai-sewer-management-at-scale)

![CDC 模式：写入全部进 Postgres，PeerDB 把变更流到 ClickHouse](https://clickhouse.com/uploads/postgres_oss_diagram_2_9a4ab8724a.jpg)

{{< figure src="/images/posts/clickhouse/blog-0760-postgres-clickhouse-oss/01-flow.svg" caption="CDC 模式的数据流：应用只连 PostgreSQL，PeerDB 从 WAL 取变更流进 ClickHouse，pg_clickhouse 再把分析查询反向卸载回 ClickHouse——两端都不需要应用改代码。" >}}

### Split-writes

**组件**：PostgreSQL、ClickHouse 以及 pg_clickhouse（可选）。

这种模式通常用于可观测性或基于事件的负载——分析数据由日志、指标或事件构成。这类数据集不需要事务支持，写入量很大。

这种情况下，分析数据可以直接写入 ClickHouse；如果希望应用改动最小，也可以经 pg_clickhouse 走 PostgreSQL 路由。PostgreSQL 不是这类数据的记录系统，也不需要保存完整的分析数据集。

查询遵循与 CDC 方式相同的模型。分析查询在 ClickHouse 上运行，要么经 pg_clickhouse 从 PostgreSQL 透明卸载，要么直接发给 ClickHouse。

**客户示例**：[Langfuse](https://clickhouse.com/blog/langfuse-and-clickhouse-a-new-data-stack-for-modern-llm-applications)、[Langchain](https://clickhouse.com/blog/langchain-why-we-choose-clickhouse-to-power-langchain)

![Split-writes 模式：分析数据直接写 ClickHouse](https://clickhouse.com/uploads/postgre_oss_diagram_3_4452977ed6.jpg)

## 在本地开始

无论你是在实现一个新应用，还是扩展一个已有的 PostgreSQL 应用，本地开始都很直接。[快速开始指南](https://github.com/ClickHouse/postgres-clickhouse-stack?tab=readme-ov-file#getting-started)说明了如何在本地运行这套栈。本地跑起来之后，你只要把应用连到[暴露出来的 PostgreSQL 数据库实例](https://github.com/ClickHouse/postgres-clickhouse-stack?tab=readme-ov-file#connect-to-postgresql)。

到这一步，它跟你自己跑一个 PostgreSQL 实例没有区别。你的应用只用 PostgreSQL 跑得挺好，可以先停在这里。等到需要改善分析负载性能时，做起来非常简单：

1.  [在 ClickHouse 中建一个数据库](https://github.com/ClickHouse/postgres-clickhouse-stack?tab=readme-ov-file#create-the-clickhouse-database)用于存放被复制的表。
2.  用 PeerDB [从 PostgreSQL 复制数据](https://github.com/ClickHouse/postgres-clickhouse-stack?tab=readme-ov-file#replicate-data-from-postgresql-to-clickhouse)。
3.  [配置](https://github.com/ClickHouse/postgres-clickhouse-stack?tab=readme-ov-file#configure-clickhouse-foreign-data-wrapper) pg_clickhouse 扩展。
4.  通过你的 [PostgreSQL 连接字符串](https://github.com/ClickHouse/postgres-clickhouse-stack?tab=readme-ov-file#configure-application-to-use-clickhouse-for-analytical-queries)把查询指向 pg_clickhouse 的表。

应用仍然依赖 PostgreSQL 作为主数据库，需要改的应用代码极少——只是多了一个连接选项。注意，如果对你更合适，你也可以让应用[直接连 ClickHouse](https://github.com/ClickHouse/postgres-clickhouse-stack?tab=readme-ov-file#connect-directly-to-clickhouse)。

项目提供了一个[端到端示例](https://github.com/ClickHouse/postgres-clickhouse-stack?tab=readme-ov-file#sample-application)：一个示例应用最初把全部负载跑在 PostgreSQL 上，然后用脚本只需几步就把分析负载迁走。

## 什么时候该一开始就上这套栈

在以下情况下，一开始就这么搭是合理的：

-   PostgreSQL 是你的主数据库
-   分析查询是产品的一部分，而不只是离线报表
-   你预期数据量或查询复杂度会增长

随着增长周期变短，等到「把 PostgreSQL 用爆」再动手往往意味着在压力下被动应对。一开始就让 PostgreSQL 与 ClickHouse 并存，可以避免一次破坏性的迁移。但即便你晚些才采用这套栈，PostgreSQL 仍是主要接口，改动依然可控。

## 从开源到生产就绪

开源数据栈提供了扎实的基础，但许多生产环境需要带明确运维边界和可预期行为的托管服务。运行与升级数据库、运营复制管道、处理故障，往往成为限制因素，而不是架构本身。

我们最近[发布了统一数据栈的托管版](https://clickhouse.com/blog/postgres-managed-by-clickhouse)，把同样的架构作为单一集成体验交付，归在同一个 ClickHouse Cloud 账号之下。

部署、扩缩容、升级与可靠性都由平台处理，你不再需要手工运维集群或数据管道。PostgreSQL by ClickHouse 通过 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 直连 ClickHouse——那是 PeerDB 的托管替代方案。托管 PostgreSQL 还预装并配置好了 pg_clickhouse 扩展，让分析查询可以在不重写应用的情况下卸载到 ClickHouse。



---

## 开始使用我们的原生 Postgres 服务

想试用 ClickHouse 的原生 Postgres 服务，请用这个链接注册 Private Preview。



[注册](https://clickhouse.com/cloud/postgres?loc=blog-cta-44-get-started-with-our-native-postgres-service-sign-up&utm_blogctaid=44)

---

## 一条新的基线

PostgreSQL 与 ClickHouse 不是互相竞争的数据库。它们是为不同负载设计的互补系统。

有了成熟的 CDC 与查询卸载工具，从一开始就一起使用这两个系统不再需要复杂管道或重复的应用逻辑。PostgreSQL 继续作为事务的记录系统，而 ClickHouse 随着数据量与查询复杂度的增长高效承担分析查询。

**默认的开源数据栈不再是一个数据库。它是 PostgreSQL 管事务、ClickHouse 管分析，以及两者之间一条干净、定义清晰的桥。**

> 💡 **译注**：为什么这里的重点是「桥」而不是「换库」？因为把应用从 Postgres 整体迁到 ClickHouse 要改的东西太多——事务、外键、唯一约束、点更新都不在 ClickHouse 的舒适区。这套栈的取舍是反过来：让 Postgres 继续承担它擅长的事务语义，只把分析这一块通过 CDC 复制加查询卸载切出去。pg_clickhouse 之所以关键，就在于它把「切出去」这件事做成对应用透明——SQL 还是发往 Postgres，只是 planner 把该走远程的部分改写成 ClickHouse 语句。这也是 split-writes 模式在可观测性场景更省事的原因：那类数据本来就不需要事务，直接写 ClickHouse 就行，连「桥」都不用过。

## 总结

- **两个模式的选择标准是「这份数据需不需要事务」**：需要，就用 CDC（写入只进 Postgres）；不需要（日志、指标、事件），就用 split-writes 直接写 ClickHouse。
- **pg_clickhouse 决定迁移成本**：它让分析查询通过 PostgreSQL 连接串透明走到 ClickHouse，应用侧只换一个连接选项；不用它也能跑，但要改查询路由。
- **四步路径可以先做前两步**：建库、复制数据完成之后不动应用，等分析真的变慢再配扩展和改连接串——这是文章推荐的渐进节奏。
- **「等用爆 Postgres 再迁」在变贵**：增长周期缩短之后，被动迁移要同时承受停机风险与工期压力，一开始就并存反而更便宜。
- **开源栈与托管版是同一架构的两个包装**：托管版把 PeerDB 换成 ClickPipes、把 pg_clickhouse 预装好，并在一个 Cloud 账号下管起部署、升级与可靠性——差别在运维，不在架构。
- **这套栈不适用于纯分析场景**：如果本来就没有事务需求，直接上 ClickHouse 即可，Postgres 这一层是多余成本。
