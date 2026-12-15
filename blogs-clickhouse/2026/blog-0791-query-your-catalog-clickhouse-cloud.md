# 只要在 catalog 里，就能查：ClickHouse Cloud 的 DataLakeCatalog 引擎

> 原文标题：If it’s in your catalog, you can query it: The DataLakeCatalog engine in ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/query-your-catalog-clickhouse-cloud
> 发布日期：2026-04-17

---

## 核心要点

- 新增的 **DataLakeCatalog** 数据库引擎把数据湖 catalog 直接映射成 ClickHouse database：连上 **AWS Glue Catalog** 或 **Databricks Unity Catalog** 之后，catalog 里的 Iceberg / Delta Lake 表立刻可查。
- 表引擎是**自动选的**：catalog 元数据里写的是 Iceberg，ClickHouse 就用 `Iceberg` 引擎；写的是 Delta Lake，就用 `DeltaLake` 引擎，用户不需要手写 S3 路径。
- 在 ClickHouse Cloud 上，Glue 与 Unity Catalog 的集成随 **25.8** 版本进入 **beta**；引擎本身是开源的。
- 底层三件事让「外部表」和「原生表」性能对齐：新的 ClickHouse 原生 Parquet reader 在 ClickBench 上平均提速 **1.8×**；并行执行按 Parquet 文件而非 granule 切分；分布式缓存把热数据的尾延迟从**数百毫秒降到微秒**。
- 三个 demo 的数字：Glue 上查 Iceberg，**0.347 秒**扫 3.39 亿行 / 6.35 GB（约 9.8 亿行/秒）；Unity 上查 Delta Lake，6.989 秒处理 36.79 GB；跨 catalog 的 federated join 7.430 秒搞定 398.86 百万行 / 43.15 GB。
- 后续路线图是 Iceberg V3（deletion vector、VARIANT 类型）、湖仓表的写入（INSERT/UPDATE/DELETE）和小文件自动合并。

## 导读

湖仓的问题已经不在「用什么格式存」，而在「元数据在哪、谁来发现表」。ClickHouse 之前就能读 Parquet、读 Iceberg 和 Delta Lake 文件，但每次都得手写 S3 路径 —— 表的分区、schema 演进、版本全得自己知道。这篇文章讲的是补上最后一块：接上 catalog，让「catalog 里有什么表」变成「ClickHouse 里能查什么表」。文章用 Glue + Iceberg、Unity + Delta Lake、以及跨两个 catalog 的联合查询三个 demo，把这条链路走了一遍，并顺带说明了 Cloud 侧并行执行、分布式缓存、无状态计算这几层是怎么对外部表生效的。读完后你应该能判断：这套东西适合什么场景，以及 25.8 的 beta 边界在哪。

---

> **TL;DR**
>
> ClickHouse 现在可以通过 **DataLakeCatalog** 引擎直接查询 Iceberg 和 Delta Lake 表。
>
> 它能连接 **AWS Glue Catalog**、**Databricks Unity Catalog** 这类 catalog，自动识别表格式，让你立刻开查，甚至能在一条查询里跨多个 catalog。
>
> **只要你的湖仓表在 catalog 里，ClickHouse 就能查。**

## ClickHouse 已经不止能查自己的表

ClickHouse 已经演进成一个**高性能湖仓查询引擎**，可以直接查询 **Iceberg** 和 **Delta Lake** 这类开放格式。

连上你的 catalog，就能开查。

在之前的一篇文章里，我们探索过湖仓的**数据层**：[ClickHouse 如何直接读取和处理 **Parquet 文件**](https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics)，用的是驱动它最快的本地磁盘查询的那套并行执行引擎。

这篇文章往上走到**catalog 层** —— 元数据在那里定义哪些 Parquet 文件属于哪张表、如何分区、如何随时间演进。

![Blog-Catalogs.001.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Catalogs_001_c19cb4dd15.png)

**AWS Glue Catalog**、**Databricks Unity Catalog**、**Apache Polaris** 和 **REST catalogs** 这类 catalog 构成了现代数据湖的元数据骨架。

它们管理 schema、分区和表的版本，而不复制数据，从而让 Iceberg 和 Delta Lake 这类格式表现得像完全结构化、可查询的系统。

通过直连这些 catalog，ClickHouse 现在能**自动发现湖仓表**、**理解它们的结构**，并**以完整速度查询它们**。

> 只要它在你的 catalog 里，ClickHouse 就能立刻查到。

虽然 **DataLakeCatalog** 引擎本身是开源的，这篇文章聚焦 **ClickHouse Cloud** —— 在那里，与 **Glue** 和 **Unity Catalog** 的集成随 ClickHouse **25.8** 版本进入 [beta](https://clickhouse.com/docs/beta-and-experimental-features#beta-features)。

我们会走一遍 ClickHouse Cloud 如何把每一层拼起来 —— 从快速读 Parquet 到完整的 catalog 集成 —— 并在 Glue 和 Unity Catalog 上用几个快速 demo 现场演示。然后我们再往前一步，探索跨 catalog 的联合查询，并瞥一眼 ClickHouse Cloud 湖仓能力的下一步。

## ClickHouse Cloud 已完全就绪

ClickHouse Cloud 把[现代分析栈](https://clickhouse.com/blog/climbing-the-iceberg-with-clickhouse)的每一层都拼到一起，交付完整的**湖仓就绪度**。

在最近几个版本里，我们重建了核心层 —— Parquet 文件读取器、缓存和元数据 —— 所以无论你的数据在 **MergeTree**、**Iceberg** 还是 **Delta Lake** 里，ClickHouse 都通过同一条高性能执行路径来查它。

### 高度并行、ClickHouse 原生的 Parquet reader

[新的原生 Parquet reader](https://clickhouse.com/blog/clickhouse-release-25-08#parquet-reader-v3)取代了早前基于 Arrow 的实现，改为 ClickHouse 原生实现，直接把 Parquet 数据读进引擎的内存格式。

![Blog-Catalogs.002.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Catalogs_002_a28c2f834c.png)

它在 row group 内部并行读取各列，增加了页级过滤和 [PREWHERE](https://clickhouse.com/docs/optimize/prewhere) 支持，并在 ClickBench 上把 Parquet 查询速度[平均提升](https://clickhouse.com/blog/clickhouse-release-25-08#parquet-reader-performance)了 **1.8×**。

### Iceberg、Delta Lake 与原生 ClickHouse 表的并行查询扩展

[分析查询现在能高效地扩展到所有 CPU 核和计算节点](https://clickhouse.com/blog/clickhouse-parallel-replicas)，即使在**数百亿行**量级的数据集上也能给出亚秒级结果（无需任何预聚合）。

![Parallel_Replicas_animation_05_37a80e1eca.gif](https://cms.clickhouse-dev.com:1337/uploads/Parallel_Replicas_animation_05_37a80e1eca_4269a25968.gif)

> [对外部 Iceberg 和 Delta Lake 表，我们使用与原生表相同的部分聚合状态执行模型](https://clickhouse.com/blog/clickhouse-parallel-replicas#group-by-at-cloud-scale)，只是工作按 *Parquet 文件* 而不是 *granule* 分发，从而在所有数据源上交付一致的性能。

我们会在未来的文章里现场展示这套并行查询扩展在大规模 Iceberg 和 Delta Lake 表上的效果，敬请期待。

### 面向 Iceberg、Delta Lake 与原生 ClickHouse 表的分布式缓存层

[分布式缓存](https://clickhouse.com/blog/building-a-distributed-cache-for-s3)是 ClickHouse Cloud 独有的能力，为所有计算节点提供对热数据的共享、低延迟访问。

![animation_04_3e2f8be0e5.gif](https://cms.clickhouse-dev.com:1337/uploads/animation_04_3e2f8be0e5_188c55ed87.gif)

它消除了重复的 S3 读取，[把尾延迟从数百毫秒降到微秒](https://clickhouse.com/blog/building-a-distributed-cache-for-s3#benchmarking-hot-data-caching-in-clickhouse)，并让**真正无状态、弹性的计算**成为可能 —— 能瞬间扩缩而不丢缓存数据。

> 正如下一节所示，分布式缓存同样延伸到外部的 **Iceberg 和 Delta Lake 表**，缓存其底层的 Parquet 文件，让后续访问更快。

### 面向 Iceberg、Delta Lake 与原生 ClickHouse 表的无状态计算

有了 **Shared Catalog**，[ClickHouse Cloud 的计算节点不再需要本地磁盘](https://clickhouse.com/blog/clickhouse-cloud-stateless-compute)。

元数据被集中管理、带版本，并按需拉取，从而实现即时启动、弹性扩缩，以及在原生格式和开放表格式之间无缝查询。

![Blog-Catalogs.003.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Catalogs_003_5f3c15c03a.png)

这些层一起构成了 ClickHouse Cloud 的统一底座：

**① Shared Catalog** —— 即时、一致的元数据访问

**② Distributed Cache** —— 对冷数据的快速共享访问

**③ Userspace Page Cache** —— 细粒度的[内存缓存](https://clickhouse.com/blog/building-a-distributed-cache-for-s3#ram-caching-with-the-userspace-page-cache)

**④ Parallel Execution** —— 大规模分布式[查询并行](https://clickhouse.com/blog/clickhouse-parallel-replicas#group-by-at-cloud-scale)

> 与原生表一样，同样的性能层也适用于 Iceberg 和 Delta Lake 表。

### 完整的 Iceberg 与 Delta Lake 兼容性

ClickHouse 现在完整支持两种主流开放表格式：**Apache Iceberg** 和 **Delta Lake**。

对 **Iceberg**，ClickHouse 支持**完整的 v2 特性集**：schema 演进、time travel、基于统计的裁剪，以及 catalog 集成（Unity、REST、Polaris 等）。

对 **Delta Lake**，ClickHouse 支持完整的 Unity Catalog 集成、Delta Kernel 支持、分区裁剪和 schema 演进。

这些合在一起解锁了 **DML 兼容性**和深度的**元数据自省**，为后续版本的**写入支持**和 **Iceberg v3** 铺路。

### DataLakeCatalog 数据库引擎

**[DataLakeCatalog 数据库引擎](https://clickhouse.com/docs/engines/database-engines/datalakecatalog)**是 ClickHouse 与你的湖仓 catalog 之间的桥。

它把 catalog 元数据变成可查询的表，让你像查原生数据一样查询 Iceberg 和 Delta Lake 数据。

> **ClickHouse 里的数据库引擎与表引擎**
>
> 在 ClickHouse 里，**表引擎**负责数据如何存储和查询，**数据库引擎**负责表如何组织和被发现。
>
> 这种分离让 ClickHouse 能同时专精于数据存储与元数据管理，并且 —— 正如下文所示 —— 让 **DataLakeCatalog** 数据库引擎能够从 catalog 元数据里自动挑出正确的**表引擎**（Iceberg 或 DeltaLake）。

随着 **AWS Glue** 和 **Databricks Unity Catalog** 的集成随 ClickHouse Cloud 的 25.8 版本进入 beta，我们来看几个快速 demo。

{{< figure src="/images/posts/clickhouse/blog-0791-query-your-catalog-clickhouse-cloud/01-flow.svg" caption="catalog 层与数据层的分工：DataLakeCatalog 从 catalog 读元数据、按表格式自动选定表引擎，表引擎再去 S3 读 Parquet。" >}}

## Demo 1：查询 AWS Glue Catalog

第一个例子展示 ClickHouse Cloud 如何连接 AWS Glue Catalog 并查询存储在 S3 里的 Apache Iceberg 表。只需几步，我们就能连上、探索 catalog、跑出第一条查询。

### 什么是 AWS Glue Catalog？

[AWS Glue Catalog](https://aws.amazon.com/glue/)是一个全托管的元数据 catalog 与 ETL 服务，存放表的元数据，让 Amazon S3 里的数据可以被各类分析工具查询。

下面的截图展示了 AWS Glue 管理的表 `player_match_history_iceberg_p` —— 一张按分区组织的 **Apache Iceberg** 表，在 S3 里存放 Valve 开发的游戏 *Deadlock* 的比赛数据：

![Blog-Catalogs.004.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Catalogs_004_a51bbd0446.png)

*（数据来源：[Deadlock API](https://deadlock-api.com)）*

> **Note**
>
> 下面所有查询都是从一台 EC2 实例上用 clickhouse-client 执行的，连的是部署在 AWS us-east-2、运行 ClickHouse 25.8 的 [ClickHouse Cloud](https://clickhouse.com/cloud) 服务。

### 把 ClickHouse Cloud 连到 AWS Glue Catalog

在 ClickHouse Cloud 的 **25.8** 版本里，你可以用 **DataLakeCatalog** 引擎创建一个 database，从而连上前面例子里的 AWS Glue Catalog 实例：

```sql
CREATE DATABASE glue
ENGINE = DataLakeCatalog
SETTINGS
    catalog_type = 'glue',
    region = 'us-east-2',
    aws_access_key_id = '...',
    aws_secret_access_key = '...',
    allow_database_glue_catalog = 1; -- Cloud 中的 beta 特性
```

> 我们在 ClickHouse Cloud 里创建的 `glue` database 充当**远端 AWS Glue Catalog 的本地代理**。

![Blog-Catalogs.005.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Catalogs_005_2ed78443d2.png)

它的行为就像一个普通的 ClickHouse database，支持你在原生 database 上用的同样的元数据查找与查询。

### 探索元数据

现在 AWS Glue Catalog 已经连上，我们可以执行任何 ClickHouse database 都支持的常规元数据查询，例如列出所有表：

```sql
SHOW tables FROM glue;
```

```text
   ┌─name──────────────────────────────────────────────────┐
│ agenthouse.player_match_history                       │
│ clickhouse_datalake_demo.player_match_history_delta   │
│ clickhouse_datalake_demo.player_match_history_iceberg │
│ clickhouse_datalake_demo.pypi_delta_flat              │
│ clickhouse_datalake_demo.pypi_delta_part              │
│ clickhouse_datalake_demo.pypi_iceberg_flat            │
│ clickhouse_datalake_demo.pypi_iceberg_part            │
│ clickhouse_datalake_demo.pypi_parquet                 │
│ clickhouse_datalake_demo.pypi_test_iceberg_flat       │
│ clickhouse_datalake_demo.pypi_test_iceberg_part       │
│ openhouse.player_match_history_iceberg_p              │
└───────────────────────────────────────────────────────┘
```

我们可以直接从已连接的 Glue Catalog 上查看示例表的 DDL：

```sql
SHOW CREATE TABLE glue.`openhouse.player_match_history_iceberg_p`;
```

```text
┌─statement──────────────────────────────────────────────────────┐
│ CREATE TABLE glue.`openhouse.player_match_history_iceberg_p`  ↴│
│↳(                                                             ↴│
│↳    `account_id` Nullable(Int64),                             ↴│
│↳    `match_id` Nullable(Int64),                               ↴│
│↳    `hero_id` Nullable(Int64),                                ↴│
│↳    `hero_level` Nullable(Int64),                             ↴│
│↳    `start_time` Nullable(Int64),                             ↴│
│↳    `game_mode` Nullable(Int32),                              ↴│
│↳    `match_mode` Nullable(Int32),                             ↴│
│↳    `player_team` Nullable(Int32),                            ↴│
│↳    `player_kills` Nullable(Int64),                           ↴│
│↳    `player_deaths` Nullable(Int64),                          ↴│
│↳    `player_assists` Nullable(Int64),                         ↴│
│↳    `denies` Nullable(Int64),                                 ↴│
│↳    `net_worth` Nullable(Int64),                              ↴│
│↳    `last_hits` Nullable(Int64),                              ↴│
│↳    `team_abandoned` Nullable(Bool),                          ↴│
│↳    `abandoned_time_s` Nullable(Int64),                       ↴│
│↳    `match_duration_s` Nullable(Int64),                       ↴│
│↳    `match_result` Nullable(Int64),                           ↴│
│↳    `objectives_mask_team0` Nullable(Int64),                  ↴│
│↳    `objectives_mask_team1` Nullable(Int64),                  ↴│
│↳    `created_at` Nullable(DateTime64(6)),                     ↴│
│↳    `event_day` Nullable(String),                             ↴│
│↳    `event_month` Nullable(String)                            ↴│
│↳)                                                             ↴│
│↳ENGINE = Iceberg('s3://clickhouse-datalake-demo/              ↴│
│↳                  data/openhouse_managed/                     ↴│
│                   player_match_history_iceberg_p')             │
└────────────────────────────────────────────────────────────────┘
```

注意这张表的**引擎是 [Iceberg](https://clickhouse.com/docs/engines/table-engines/integrations/iceberg)** —— ClickHouse 内置的、用于读取 Apache Iceberg 数据的[表引擎](https://clickhouse.com/docs/academic_overview#5-integration-layer)。数据本身远在 **Amazon S3** 上。

> 我们当然可以手工指定 S3 路径、直接用 Iceberg 引擎，但 **DataLakeCatalog** [数据库引擎](https://clickhouse.com/docs/academic_overview#5-integration-layer)通过从 AWS Glue Catalog 读取元数据自动完成了这件事。

由于 catalog 条目把 `player_match_history_iceberg_p` 标识为 **Iceberg** 表，ClickHouse 会透明地把查询路由到它的 **Iceberg 引擎**，从而用上所有标准的 Iceberg 优化（这是另一篇文章的话题）。

下图总结了端到端的过程：

![Blog-Catalogs.006.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Catalogs_006_e8a5d41241.png)

### 查询 Iceberg 数据

现在我们对这张表跑一条查询，返回 **2024 年 3 月**每天 *Deadlock* 的对局活跃度：

```sql
SELECT
    toDate(toDateTime(start_time)) AS day,
    count() AS matches,
    round(avg(match_duration_s) / 60, 1) AS avg_match_min
FROM glue.`openhouse.player_match_history_iceberg_p`
WHERE toDate(toDateTime(start_time)) BETWEEN toDate('2024-03-01') AND toDate('2024-03-31')
GROUP BY day
ORDER BY day;
```

```text
┌────────day─┬─matches─┬─avg_match_min─┐
│ 2024-03-01 │      19 │          27.8 │
│ 2024-03-04 │      16 │          31.4 │
│ 2024-03-06 │      39 │          54.6 │
│ 2024-03-08 │      18 │          42.5 │
│ 2024-03-11 │      36 │          26.8 │
│ 2024-03-13 │      60 │          36.5 │
│ 2024-03-15 │      38 │          37.9 │
│ 2024-03-18 │      19 │          18.8 │
│ 2024-03-20 │      58 │          33.2 │
│ 2024-03-22 │      39 │          34.2 │
│ 2024-03-25 │      16 │          40.2 │
│ 2024-03-27 │      39 │          35.6 │
│ 2024-03-29 │      20 │          22.7 │
└────────────┴─────────┴───────────────┘

13 rows in set. Elapsed: 0.347 sec. Processed 339.04 million rows, 6.35 GB (977.46 million rows/s., 18.32 GB/s.)
Peak memory usage: 507.28 MiB.
```

### 结果：一分钟内从零到 Iceberg

> **一分钟内从零到 Iceberg。**

达到这一步只需要：

* 用 DataLakeCatalog 引擎把 ClickHouse Cloud 连到 AWS Glue Catalog
* 探索 catalog
* 像查原生表一样查 Iceberg 数据

## Demo 2：查询 Unity Catalog

接下来，我们连到 Unity Catalog —— 它管理 Delta Lake 表（以及 [Iceberg](https://www.databricks.com/blog/announcing-full-apache-iceberg-support-databricks)）。配置同样简单：创建 catalog 连接、检查元数据，然后直接查询 Delta Lake 数据。

### 什么是 Unity Catalog？

**[Unity Catalog](https://www.databricks.com/product/unity-catalog)** 是一个统一的治理与元数据层，跨工作区和存储系统管理表，包括 **Delta Lake** 表。

下面的截图展示了 Unity 管理的表 **stackoverflow.posts_full** —— 一张存放 [Stack Overflow 数据](https://clickhouse.com/docs/getting-started/example-datasets/stackoverflow)的 **Delta Lake** 表，注册在 Databricks 里，可以直接从 ClickHouse Cloud 通过 **DataLakeCatalog** 引擎查询：

![Blog-Catalogs.007.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Catalogs_007_594cd6108f.png)

### 把 ClickHouse Cloud 连到 Unity Catalog

首先，与 AWS Glue Catalog 的例子类似，我们同样用 **DataLakeCatalog** 引擎创建一个 database，连上那个外部的 Unity Catalog：

```sql
CREATE DATABASE unity
ENGINE = DataLakeCatalog('https://dbc-37858cc0-7910.cloud.databricks.com/api/2.1/unity-catalog')
SETTINGS
    catalog_type = 'unity'
    warehouse = 'workspace',
    catalog_credential = '...',
    allow_database_unity_catalog = 1; -- Cloud 中的 beta 特性
```

`unity` database 充当**远端 Unity Catalog 的本地代理**：

![Blog-Catalogs.008.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Catalogs_008_cda819fad2.png)

### 探索元数据

创建出来的 database 在 ClickHouse 里表现得就像一张「普通」database，我们可以列出所有表：

```sql
SHOW tables FROM unity;
```

```text
┌─name─────────────────────┐
│ stackoverflow.badges     │
│ stackoverflow.post_types │
│ stackoverflow.posts_full │
│ stackoverflow.users      │
│ stackoverflow.vote_types │
│ stackoverflow.votes      │
└──────────────────────────┘
```

我们来看 `stackoverflow.posts_full` 表的 DDL：

```sql
SHOW CREATE TABLE unity.`stackoverflow.posts_full`;
```

```text
┌─statement──────────────────────────────────────────────────────────────────┐
│ CREATE TABLE unity.`stackoverflow.posts_full`                             ↴│
│↳(                                                                         ↴│
│↳    `id` Nullable(Int32),                                                 ↴│
│↳    `post_type_id` Nullable(Int32),                                       ↴│
│↳    `accepted_answer_id` Nullable(Int32),                                 ↴│
│↳    `creation_date` Nullable(Int64),                                      ↴│
│↳    `score` Nullable(Int32),                                              ↴│
│↳    `view_count` Nullable(Int32),                                         ↴│
│↳    `body` Nullable(String),                                              ↴│
│↳    `owner_user_id` Nullable(Int32),                                      ↴│
│↳    `owner_display_name` Nullable(String),                                ↴│
│↳    `last_editor_user_id` Nullable(Int32),                                ↴│
│↳    `last_editor_display_name` Nullable(String),                          ↴│
│↳    `last_edit_date` Nullable(Int64),                                     ↴│
│↳    `last_activity_date` Nullable(Int64),                                 ↴│
│↳    `title` Nullable(String),                                             ↴│
│↳    `tags` Nullable(String),                                              ↴│
│↳    `answer_count` Nullable(Int32),                                       ↴│
│↳    `comment_count` Nullable(Int32),                                      ↴│
│↳    `favorite_count` Nullable(Int32),                                     ↴│
│↳    `content_license` Nullable(String),                                   ↴│
│↳    `parent_id` Nullable(Int32),                                          ↴│
│↳    `community_owned_date` Nullable(Int64),                               ↴│
│↳    `closed_date` Nullable(Int64)                                         ↴│
│↳)                                                                         ↴│
│↳ENGINE = DeltaLake('s3://unitycatalogdemobucket/stackoverflow/posts_full') │
└────────────────────────────────────────────────────────────────────────────┘
```

注意这次表的引擎是 [DeltaLake](https://clickhouse.com/docs/engines/table-engines/integrations/deltalake)，ClickHouse 内置的、用于读取 Delta Lake 表数据的[表引擎](https://clickhouse.com/docs/academic_overview#5-integration-layer)。数据远在 Amazon S3 上。

ClickHouse 在 catalog 元数据里检测到 `stackoverflow.posts_full` 是 Delta Lake 表之后，自动选择了 DeltaLake 引擎：

![Blog-Catalogs.009.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Catalogs_009_0486dfbaf1.png)

### 查询 Delta Lake 数据

最后，我们对这张表跑一条查询，返回 **2024 年 3 月**每天提到 *“Deadlock”* 的 Stack Overflow 帖子：

```sql
SELECT
    toDate(toDateTime(creation_date)) AS day,
    uniq(id) AS posts,
    sum(view_count) AS views
FROM unity.`stackoverflow.posts_full`
WHERE post_type_id = 1
  AND toDate(toDateTime(creation_date)) BETWEEN toDate('2024-03-01') AND toDate('2024-03-31')
  AND (
         positionCaseInsensitive(coalesce(title, ''), 'Deadlock') > 0
      OR positionCaseInsensitive(coalesce(body,  ''), 'Deadlock') > 0
  )
GROUP BY day
ORDER BY day;
```

```text
┌────────day─┬─posts─┬─views─┐
│ 2024-03-01 │     2 │  1533 │
│ 2024-03-02 │     1 │    43 │
│ 2024-03-03 │     1 │   130 │
│ 2024-03-04 │     2 │    81 │
│ 2024-03-05 │     3 │   213 │
│ 2024-03-06 │     3 │   237 │
│ 2024-03-08 │     2 │    80 │
│ 2024-03-09 │     2 │    72 │
│ 2024-03-11 │     2 │    76 │
│ 2024-03-12 │     2 │    61 │
│ 2024-03-13 │     2 │    49 │
│ 2024-03-14 │     1 │    15 │
│ 2024-03-16 │     2 │    83 │
│ 2024-03-18 │     1 │    36 │
│ 2024-03-19 │     5 │   226 │
│ 2024-03-20 │     3 │    65 │
│ 2024-03-21 │     2 │   134 │
│ 2024-03-22 │     3 │   143 │
│ 2024-03-24 │     2 │   100 │
│ 2024-03-25 │     4 │   117 │
│ 2024-03-26 │     5 │   291 │
│ 2024-03-27 │     3 │    97 │
│ 2024-03-28 │     3 │   107 │
│ 2024-03-30 │     2 │    76 │
│ 2024-03-31 │     1 │    45 │
└────────────┴───────┴───────┘

25 rows in set. Elapsed: 6.989 sec. Processed 59.82 million rows, 36.79 GB (8.56 million rows/s., 5.26 GB/s.)
Peak memory usage: 16.56 GiB.
```

正如我们在两种 catalog 类型、两种开放表格式上演示的那样：

> **只要在你的 catalog 里，ClickHouse Cloud 就能查。**

但这只是开始。因为 ClickHouse 能查来自*任何地方*的数据 —— 原生的还是外部的 —— 这些连接就成了**[联合查询](https://en.wikipedia.org/wiki/Federated_search)**的基础。

## Demo 3：跨 catalog 的联合查询

到目前为止，我们通过 AWS Glue Catalog 查了 Iceberg 数据，通过 Unity Catalog 查了 Delta Lake 数据。

现在把它们合到一起，展示 ClickHouse 如何在一条查询里直接 join 它们。

![Blog-Catalogs.010.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Catalogs_010_473fe4c10a.png)

这才是真正的[数据湖仓](https://clickhouse.com/resources/engineering/data-lakehouse)威力。

下面的例子把 AWS Glue Catalog（Iceberg）里的 **Deadlock 对局历史**与 Unity Catalog（Delta Lake）里**提到 Deadlock 的 Stack Overflow 帖子**按天 join 起来，分析游戏玩法与社区讨论如何一起演化 —— 全部在 ClickHouse Cloud 内完成：

```sql
WITH
  so AS (
    SELECT
      toDate(toDateTime(creation_date)) AS day,
      uniq(id) AS posts,
      sum(view_count) AS views
    FROM unity.`stackoverflow.posts_full`
      WHERE post_type_id = 1
        AND toDate(toDateTime(creation_date)) BETWEEN toDate('2024-03-01') AND toDate('2024-03-31')
        AND (
             positionCaseInsensitive(coalesce(title,''), 'Deadlock') > 0
          OR positionCaseInsensitive(coalesce(body,''),  'Deadlock') > 0
        )
      GROUP BY day
  ),
  mh AS (
    SELECT
      toDate(toDateTime(start_time)) AS day,
      count() AS matches,
      round(avg(match_duration_s)/60, 1) AS avg_match_min
    FROM glue.`openhouse.player_match_history_iceberg_p`
    WHERE toDate(toDateTime(start_time)) BETWEEN toDate('2024-03-01') AND toDate('2024-03-31')
    GROUP BY day
  )
SELECT
  mh.day,
  mh.matches,
  mh.avg_match_min,
  so.posts,
  so.views,
  round(1000 * so.posts / nullIf(mh.matches, 0), 3) AS posts_per_1000_matches
FROM mh
JOIN so USING (day)
ORDER BY mh.day;
```

```text
┌────────day─┬─matches─┬─avg_match_min─┬─posts─┬─views─┬─posts_per_1000_matches─┐
│ 2024-03-01 │      19 │          27.8 │     2 │  1533 │                105.263 │
│ 2024-03-04 │      16 │          31.4 │     2 │    81 │                    125 │
│ 2024-03-06 │      39 │          54.6 │     3 │   237 │                 76.923 │
│ 2024-03-08 │      18 │          42.5 │     2 │    80 │                111.111 │
│ 2024-03-11 │      36 │          26.8 │     2 │    76 │                 55.556 │
│ 2024-03-13 │      60 │          36.5 │     2 │    49 │                 33.333 │
│ 2024-03-18 │      19 │          18.8 │     1 │    36 │                 52.632 │
│ 2024-03-20 │      58 │          33.2 │     3 │    65 │                 51.724 │
│ 2024-03-22 │      39 │          34.2 │     3 │   143 │                 76.923 │
│ 2024-03-25 │      16 │          40.2 │     4 │   117 │                    250 │
│ 2024-03-27 │      39 │          35.6 │     3 │    97 │                 76.923 │
└────────────┴─────────┴───────────────┴───────┴───────┴────────────────────────┘

11 rows in set. Elapsed: 7.430 sec. Processed 398.86 million rows, 43.15 GB (53.68 million rows/s., 5.81 GB/s.)
Peak memory usage: 16.73 GiB.
```

三个 demo。两个 catalog。两种开放表格式。一个查询引擎。

从 AWS Glue Catalog，到 Unity Catalog，再到原生 ClickHouse 表，一切现在都属于同一张分析网络。

> 💡 **译注**：为什么 DataLakeCatalog 要做成「数据库引擎」而不是又一个表引擎？因为 catalog 的本质是「发现」而不是「存储」：它回答的是「有哪些表、每张表的格式和位置是什么」。ClickHouse 的数据库引擎负责表清单，表引擎负责数据读写，把二者分开之后，一个 database 里可以同时挂 Iceberg 表和 Delta Lake 表（甚至同一个 catalog 里混着两种格式），而每条查询自动落到对应的表引擎上。如果硬做成表引擎，你就得为每种格式各建一张表、各自手填 S3 路径，catalog 的自动发现能力也就浪费了。

## 下一步

ClickHouse Cloud 的湖仓之旅还在继续。

我们正在做：

* **Iceberg V3 支持** —— 完整符合[下一代规范](https://www.databricks.com/blog/apache-icebergtm-v3-moving-ecosystem-towards-unification)，引入 deletion vector、VARIANT 数据类型和更先进的 schema 演进

* **写入支持** —— 为湖仓表支持 INSERT、UPDATE 和 DELETE

* **优化支持** —— 自动把小文件合并成更大、更高效的文件

* 还有些更大的东西在酝酿，不过现在先给你看这段动画……
![blog_animation02b_8c7add88fc-2.gif](https://cms.clickhouse-dev.com:1337/uploads/blog_animation02b_8c7add88fc_2_700c9f963d.gif)

## 自己试一试

**DataLakeCatalog** 引擎现在就能在 ClickHouse Cloud 里用。

把它连到 **AWS Glue Catalog** 或 **Unity Catalog**，你的 Iceberg 和 Delta Lake 表立刻可查，体验与 ClickHouse 一致 —— 只是范围覆盖了整个湖仓。

**只要你的湖仓表在 catalog 里，ClickHouse 就能查。**

*如果不在，ClickHouse 多半也还是能查（借助 [90+ 集成](https://sql.clickhouse.com/?query=V0lUSCBib3RoIEFTICgKICAgICAgICBTRUxFQ1QgbmFtZSwgJ1RhYmxlIGZ1bmN0aW9uJyBhcyBjYXRlZ29yeQogICAgICAgIEZST00gc3lzdGVtLnRhYmxlX2Z1bmN0aW9ucyAKICAgIFVOSU9OIEFMTAogICAgICAgIFNFTEVDVCBuYW1lLCAnVGFibGUgZW5naW5lJyBhcyBjYXRlZ29yeQogICAgICAgIEZST00gc3lzdGVtLnRhYmxlX2VuZ2luZXMKKQpTRUxFQ1QgKiAKRlJPTSBib3RoCldIRVJFIAogICAgTk9UIG5hbWUgaWxpa2UgJyVtZXJnZVRyZWUlJyBBTkQKICAgIE5PVCBuYW1lIGlsaWtlICcldmlldyUnIEFORAogICAgTk9UIG5hbWUgaWxpa2UgJyV2YWx1ZXMlJyBBTkQKICAgIE5PVCBuYW1lIGlsaWtlICclemVyb3MlJyBBTkQKICAgIE5PVCBuYW1lIGlsaWtlICclY29zbiUnIEFORAogICAgTk9UIG5hbWUgaWxpa2UgJyVjb3NuJScgQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJWJ1ZmZlciUnIEFORAogICAgTk9UIG5hbWUgaWxpa2UgJyVyZXBsaWNhJScgQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJWRpc3RyaWJ1dGVkJScgQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJWpzb24lJyBBTkQKICAgIE5PVCBuYW1lIGlsaWtlICclcmFuZG9tJScgQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJW1lcmdlJSdBTkQKICAgIE5PVCBuYW1lIGlsaWtlICclbnVsbCUnQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJW51bWJlcnMlJ0FORAogICAgTk9UIG5hbWUgaWxpa2UgJyVvc3MlJ0FORAogICAgTk9UIG5hbWUgSU4gWydjbHVzdGVyJywgJ2Zvcm1hdCcsICdpbnB1dCcsICdKb2luJywgJ0tlZXBlck1hcCcsICdMb2cnLCAnTWVtb3J5JywgJ1NldCcsICdTdHJpcGVMb2cnLCAnVGlueUxvZyddICAgIApPUkRFUiBCWSBsb3dlcihuYW1lKQ&chart=eyJ0eXBlIjoibGluZSIsImNvbmZpZyI6eyJ4YXhpcyI6InllYXIiLCJ5YXhpcyI6Ijk5dGhfYXZnX3RlbXAiLCJzZXJpZXMiOiJjb3VudHJ5IiwidGl0bGUiOiJUZW1wZXJhdHVyZSBieSBjb3VudHJ5IGFuZCB5ZWFyIn19&run_query=true&tab=results)之一）。*

## 总结

- **能力边界变了**：从前是「ClickHouse 能读某些开放格式的文件」，现在是「catalog 里注册了什么表，ClickHouse 就能查什么表」—— 分区、schema 演进、版本都由 catalog 负责，用户不再手写 S3 路径。
- **表引擎自动选**：`SHOW CREATE TABLE` 里看到的是 `ENGINE = Iceberg(...)` 或 `ENGINE = DeltaLake(...)`，这是 DataLakeCatalog 读 catalog 元数据后自动填的，也意味着查询走的是各自标准的优化路径（分区裁剪、统计裁剪）。
- **性能靠 Cloud 的那几层**：外部表并不「慢一档」—— 原生 Parquet reader（ClickBench 平均 1.8×）、按 Parquet 文件切分的并行执行、分布式缓存、无状态计算，对原生表和湖仓表是同一条执行路径。
- **beta 的边界**：Glue 与 Unity Catalog 集成在 Cloud 的 25.8 是 beta，需要显式打开 `allow_database_glue_catalog = 1` / `allow_database_unity_catalog = 1`；引擎本身开源，可以自托管试。
- **现在只能读**：写入（INSERT/UPDATE/DELETE）、小文件合并、Iceberg V3 都还在路线图上。需要回写湖仓的场景目前还得走别的工具。
- **跨 catalog join 是真需求**：第三个 demo 把 Iceberg 对局数据和 Delta Lake 的帖子数据按天 join，说明「一个引擎查多个 catalog」不是演示噱头 —— 当同一件事的证据分散在不同团队、不同格式的湖仓表里时，能一条 SQL 关联起来才是价值所在。
