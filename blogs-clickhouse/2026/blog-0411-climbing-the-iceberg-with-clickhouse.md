# 跟随 ClickHouse 一起攀登 Iceberg

> 原文标题：Climbing the Iceberg with ClickHouse
> 原文链接：https://clickhouse.com/blog/climbing-the-iceberg-with-clickhouse
> 发布日期：2026-04-17
> 原文作者：Melvyn Peignon

---

## 核心要点

- ClickHouse 与数据湖有三种接法：**搬进来**（`s3cluster` / `s3queue` / ClickPipes）、**原地联邦查询**（`icebergCluster` / `deltaLakeCluster`）、**字典关联外部库**，按访问频率选路。
- 从 24.12 起支持 **Iceberg REST catalog**（已用 Snowflake 托管的 Polaris 验证），可以 `SHOW TABLES` 直接列出 catalog 里的命名空间与表，不再需要手工提供表路径。
- 从 **24.11** 起 `icebergS3Cluster` 支持集群级并行读取：同一份 2.53 TB、959.7 亿行的 Iceberg 表，单机跑 2595 秒，3 节点集群 907 秒，**接近线性加速**。
- Iceberg v2 的三项关键能力已落地：**分区裁剪**、**schema 演进**、**time travel**；v2 补齐后转向 v3。
- 2025 路线图三件事：把 Parquet 读得更细（任务分发从文件级下沉到 Parquet row group 级）、**补齐 Iceberg/Delta 写入与 compaction**、在 ClickPipes 里做 **Iceberg CDC Connector**。
- 当前最大的短板是「原生格式更快」与「数据发现」——这两点正是 2025 年工程投入的重点。

## 导读

2024 年整个数据圈都在谈 Iceberg 和 lakehouse：Databricks 收购 Tabular、AWS 推出 S3 Tables、GCP 和 Snowflake 各自加码。这篇文章回答两个具体问题——ClickHouse 现在怎么和你的数据湖配合，以及 2025 年在这块要做什么。作者把现场见到的用法归纳成三类（灌入、联邦查询、高频查询），为每一类给了对应的表函数和架构图，然后深入到实现细节：catalog 集成到什么程度、集群函数带来了多少加速、Iceberg v2 的哪些特性已经支持。最后是路线图，落点很明确——读取效率、写入能力、以及把湖表的 CDC 接进 ClickPipes。

如果你正在评估「湖里放冷数据、ClickHouse 放热数据」这套分层是否可行，这篇文章给的是官方视角的现状与边界。

---

## 引言

回顾 2024 年，有一项技术格外突出：Apache Iceberg，以及更广意义上的 lakehouse 范式。这个趋势从多个行业动向中都能看出来——先是 [Databricks 收购 Tabular](https://www.databricks.com/company/newsroom/press-releases/databricks-agrees-acquire-tabular-company-founded-original-creators)（该公司由 Iceberg 的原创者创立），接着是 AWS 在 Re:Invent 上[发布 Amazon S3 Tables](https://aws.amazon.com/s3/features/tables/)，GCP [投入资源](https://cloud.google.com/bigquery/docs/iceberg-tables)改善 Iceberg 与 BigQuery/BigLake 的集成，Snowflake 也在 Iceberg 上投入，并通过[开发 Polaris](https://www.snowflake.com/en/blog/introducing-polaris-catalog/) 来支持它。

这些消息让人不禁要问：

- **你的数据湖和 lakehouse 该怎么和 ClickHouse 集成？**
- **2025 年 ClickHouse 在这方面有什么计划？**

这篇博客会回答这两个问题，并引用我们在与用户合作时在真实环境中见到的架构。我们还会带你过一遍工程团队的一些实现细节，最后介绍 2025 年的路线图！

如果你对数据湖、[data lakehouse](https://clickhouse.com/resources/engineering/data-lakehouse) 和 ClickHouse 感兴趣，想成为设计伙伴、提前体验下文提到的部分功能，或者想进一步了解我们即将开展的工作，请填写[这份表单](https://clickhouse.com/cloud/data-lakehouse-waitlist)，我们会尽快联系你。

## 如何把 ClickHouse 用在数据湖和 lakehouse 上

如果你去看 ClickHouse 仓库里最早的那些 pull request，会发现一个很明显的重心：与外部系统集成。随着时间推移，ClickHouse 已经演化成数据湖与数据仓库之间一座强力的桥，支持队列、数据库和对象存储，兼容 60 多种输入输出格式。这种多面性让用户既能享受数据湖的灵活性，又能保有实时查询性能。

今天，大多数 ClickHouse 用户都在采用这种做法，其中 S3 是最广泛使用的数据源之一，既用来加载数据，也用来做即席查询。[s3Cluster](https://clickhouse.com/docs/en/sql-reference/table-functions/s3Cluster) 以及新近引入的 [S3Queue](https://clickhouse.com/docs/en/engines/table-engines/integrations/s3queue)（GCS 和 Azure 也有对应实现）让这种集成变得顺滑，使 ClickHouse 既能就地查询数据做探索性分析，也能高效地把数据灌入以获得高性能分析。

随着许多公司和团队重新审视自己的数据湖与数据仓库策略，有些已经采用了 ClickHouse，有些则刚开始探索它如何契合自己的 lakehouse 目标。

ClickHouse 在 lakehouse 与数据湖语境下的用法有几种场景，大致可以分成三类：

* 从数据湖 / lakehouse 加载数据到 ClickHouse
* 对数据湖 / lakehouse 做即席查询与联邦查询
* 对数据湖 / lakehouse 做高频查询

{{< figure src="/images/posts/clickhouse/blog-0411-climbing-the-iceberg-with-clickhouse/01-flow.svg" caption="ClickHouse 与数据湖的三种接法：同一份湖上数据，按访问频率决定是搬进来（s3queue 增量灌入）、原地查（icebergCluster 下推谓词与分区），还是只做字典关联（MongoDB 键值补全）。" >}}

### 从数据湖加载数据到 ClickHouse

如前所述，ClickHouse 里最受欢迎的集成之一就是 `s3cluster` 和 `s3queue` 表函数，以及它们在 Google Cloud 和 Azure Blob Storage 上的对应版本。人们通常用这些函数把数据加载进 ClickHouse：要么一次性加载（用 `s3cluster`），要么用 `s3queue` 增量加载。ClickPipes 构建在前者之上，从对象存储提供批量和增量加载能力，并具备 exactly-once 语义。

![s3_lakehouse.png](https://clickhouse.com/uploads/s3_lakehouse_021a6ce87d.png)

上图展示了最常见的架构模式之一，在应用需要增量追加数据的场景里用得很多，比如日志和 Web 分析。

在这个场景里，ClickHouse 持续从数据湖加载数据，存进 ClickHouse 表以获得快速分析。ClickHouse 会频繁轮询 S3 检查是否有新数据。一旦发现新文件，ClickHouse 会自动读取、加载并把所有数据聚合到指定的表里。

这个概念可以很自然地扩展到 Iceberg、Delta 甚至 Hudi 这类开放表格式。

也可以采用双写的方式，把数据湖中的一部分数据加载进 ClickHouse。我们看到这种用法出现在负责数据平台的团队里：他们的主要目标是存放公司的大部分数据，同时确保各个团队（各自有不同的需求和工具）都能顺畅访问和使用。Iceberg 在这个场景里特别有用。数据流经一个 Kafka topic，多个消费者同时把它写进 ClickHouse 表和 Iceberg 表。这种方式非常适合不可变数据、只追加（append-only）的场景，也就是记录写入后不再变化。

![kafka_iceberg.png](https://clickhouse.com/uploads/kafka_iceberg_2f0bbeaff0.png)

### 用 ClickHouse 对数据湖和 lakehouse 做即席查询与联邦查询

我们在现场经常见到的另一种模式是：客户已经在用 ClickHouse，但偶尔需要对一张 Iceberg 或 Delta 表、甚至 S3 上的一组文件跑一次查询。假设这份数据并不常被查询，把它加载进 ClickHouse 未必能带来足够价值。这种情况下，ClickHouse 也可以就地查询这份数据，实际上是替代 Athena 这类技术。可以用 [s3cluster](https://clickhouse.com/docs/en/sql-reference/table-functions/s3Cluster)、[icebergCluster](https://clickhouse.com/docs/en/sql-reference/table-functions/icebergCluster) 和 [deltaLakeCluster](https://clickhouse.com/docs/en/sql-reference/table-functions/deltalakeCluster) 这几个函数实现。虽然这些场景下的性能与 ClickHouse 原生表不在一个层级（后者通常是毫秒级响应），但由于访问不频繁，秒级的响应时间通常可以接受。

> 接着前面的例子，很容易设想这样一种场景：出于合规要求，需要能查某个特定产品或某个用户在 X 个月内的活动记录。

![adhoc_query.png](https://clickhouse.com/uploads/adhoc_query_90a566c0a9.png)

这些场景显然也可以扩展到 Iceberg、Delta Lake 甚至 Hudi 表。

进一步说，可以把 ClickHouse 看作热层、Iceberg 看作冷层。绝大多数查询在 ClickHouse 上执行，只有少量查询需要完全跑在数据湖上，或者与数据湖做联邦（当信息分散在这两种存储里时）。

考虑到 ClickHouse 的多面性和各种集成，查询联邦正在成为一个越来越常见的用法，和 Athena 被使用的方式类似。

此外，除了支持文件和开放表格式，ClickHouse 还让你能查询多个数据源并把结果关联起来。查询联邦的典型数据源包括：

* PostgreSQL
* MySQL
* 数据湖（S3、GCS、Azure）
* ClickHouse 表
* MongoDB

这带来了很大的灵活性，尤其是在探索和处理那些查询频率不足以证明该放进 ClickHouse 这种列式数据库的数据集时。

我们也看到有用户必须把 ClickHouse 里的行与存放在 MongoDB 和 PostgreSQL 里的数据做关联和补全。这类场景里，MongoDB 和 PostgreSQL 可以作为[字典源](https://clickhouse.com/docs/en/sql-reference/dictionaries#dictionary-sources)使用。

![dictionary_lakehouse.png](https://clickhouse.com/uploads/dictionary_lakehouse_c57d0e0c8e.png)

### 对数据湖 / lakehouse 做高频查询

为了更好地说明最后一种场景，可以想象一家金融服务或加密货币公司，它需要访问许多不同的数据集来做研究。这些数据集虽然可以通过 API 或类似方式获取，但随着数据量增长、存储成本上升，一种典型做法是用 Iceberg 或其他开放表格式来共享数据集。

在 [Allium 的集成页面](https://docs.allium.so/datashares/overview)上可以看到一个例子。

[icebergCluster](https://clickhouse.com/docs/en/sql-reference/table-functions/icebergCluster) 或 [deltaLakeCluster](https://clickhouse.com/docs/en/sql-reference/table-functions/deltalakeCluster) 这类表函数让 ClickHouse 能轻松查询这类系统。不过目前这还有几个限制。

#### 原生格式（目前）更快

首先，这种方式没有利用 ClickHouse 优化过的内部格式，因此在数据湖上查询比查询 ClickHouse 原生存储的数据要慢。这个[差距在支持开放表格式的数据库中是普遍现象](https://www.linkedin.com/pulse/tpch-test-databricks-vs-fabric-snowflake-pawel-potasinski-oxfsf/)——内部存储与查询引擎是紧耦合优化的。此外，同时承担写入和查询的数据库，面临的问题比纯查询引擎更广。2025 年，我们的目标是缩小 ClickHouse 原生格式与开放标准之间的性能差距。

#### 改善数据发现

第二个限制是数据发现。这个概念[已经存在一段时间](https://en.wikipedia.org/wiki/Apache_Hive)，但最近随着新一代 catalog 的兴起又被重新激活——这些 catalog 既帮助发现和表集成，也管理访问权限和用户许可。过去 ClickHouse 无法自动发现 catalog 所管理的所有表，需要用户显式提供想查询的 Delta 或 Iceberg 表的 URL。这个限制是我们的用户经常碰到的难题。承认这一限制之后，我们[最近加上了对 Iceberg REST catalog 集成的初步支持](https://github.com/ClickHouse/ClickHouse/pull/71542)。

在上面列出的三个场景里，这大概是最需要改善用户体验的一个。因此我们投入了工程时间扩展集成以支持 catalog。但这只是第一步，未来几个月我们预计会发布更多功能和更多支持。

## 近期工作

下面看看我们最近做了什么，以及未来几个月会在这个方向上重点投入什么。

### Catalog 集成

尽管 ClickHouse 已经通过专门的表引擎支持 Iceberg、DeltaLake 和 Hudi，但仍然需要一条直达表的路径才能查询。如上所述，改善这一状况的最好办法就是集成数据 catalog。我们设想的系统里，ClickHouse 同时与数据 catalog 和存储交互，从而读到正确的元数据：找到表的路径、自动适配任何访问控制、只读取所需的数据。

![catalog_integration.png](https://clickhouse.com/uploads/catalog_integration_415967caa9.png)

虽然这块还处于开发早期，我们已经可以用 [Polaris](https://www.snowflake.com/en/blog/introducing-polaris-catalog/) catalog 演示这个概念跑起来：

![catalogue_lakehouse.png](https://clickhouse.com/uploads/snowflake_catalog_e92ff3d0c2.gif)

上面的例子里，部分表位于 Snowflake 的 Iceberg 表中，而 Snowflake 提供 Polaris 的托管服务。从 24.12 版本开始，ClickHouse 引入了对这些 Iceberg catalog 的支持，使用户能集成一个 catalog 并直接在 ClickHouse 里查询它。现在你可以通过 catalog 用 ClickHouse 查询 Snowflake 里由 Iceberg 管理的表了！

用一个例子来说明。在上面的截图里可以看到 catalog 及其各个命名空间。先在 ClickHouse 里创建到该 catalog 的连接：

```sql
CREATE DATABASE catalog
ENGINE = Iceberg('https://********************/polaris/api/catalog/v1')
SETTINGS catalog_type = 'rest', catalog_credential = '*********************', warehouse= 'polarisch'
```

```
Elapsed: 0.001 sec.
```

现在可以开始探索了：

```sql
SHOW TABLES
```

```text
   ┌─────────────────────────────────────────┐
   │ name                                    │
   ├─────────────────────────────────────────┤
1. │ benchmark.notpartitionedwikistats       │
2. │  core.alerts                            │
3. │  core.logs                              │
4. │  hits.dailypartitionned                 │
5. │  hits.notpartitioned                    │
6. │  product.roadmap                        │
7. │  website.logs                           │
   └─────────────────────────────────────────┘

7 rows in set. Elapsed: 2.449 sec.
```

查看表的 schema：

```sql
SHOW CREATE TABLE catalog.`product.roadmap`

CREATE TABLE catalog.`product.roadmap`
(
 `feature` Nullable(String),
 `team` Nullable(String),
 `owner` Nullable(String),
 `engineering_lead` Nullable(String)
)
ENGINE = Iceberg('s3://paths/', 'user', '[HIDDEN]')
```

```
1 row in set. Elapsed: 0.219 sec.
```

而且最重要的是，你可以用 ClickHouse 查询这些数据：

```sql
SELECT *
FROM `product.roadmap`
WHERE feature ILIKE '%Lakehouse%'
```

```
┌────────────┬──────────┬────────┬──────────────────┐
│ feature	 │ team 	│ owner  │ engineering_lead │
├────────────┼──────────┼────────┼──────────────────┤
│ Lakehouse  │ Samurai  │ Melvyn │ Sasha S.     	│
└────────────┴──────────┴────────┴──────────────────┘

1 row in set. Elapsed: 0.477 sec.
```

我们的初版实现支持 REST catalog，但这只是开始。我们计划很快加上对 Glue catalog 的支持，以及对 Delta 表的 Unity catalog 支持。

> 💡 **译注**：为什么「catalog 集成」比再多写一个表函数更重要？因为 Iceberg 表的路径不是稳定标识——一次 compaction 或 manifest 重写就会改变文件布局，用硬编码 URL 的方式查询等于把元数据的实现细节写进 SQL，随时会失效。Catalog 才是这张表的权威登记处：它知道当前 snapshot 指向哪些 manifest、有哪些分区、谁能读。ClickHouse 通过 REST 协议问 catalog 要元数据，既解决了「表在哪里」，也顺带解决了「权限在哪判」，这也是为什么这一步是后面 Unity、Glue 支持以及写入能力的共同前提。

### lakehouse 的集群函数

已有的 `s3Cluster` 函数本来就可以用来查询数据湖，它让一个集群把查询处理分发到多个节点。直到最近，我们还没有为 Iceberg、Hudi 或 Delta Lake 支持这个能力。这[已在 24.11 版本中解决](https://github.com/ClickHouse/ClickHouse/pull/72045)。如果你还没时间测试，下面这些结果展示了在 3 节点集群上的性能提升。

```sql
SELECT count(*) FROM icebergS3Cluster('my_cluster', 's3://path/', '****************', '****************') WHERE (project = 'en') AND (subproject = 'turing')
```

```
┌──────────┐
│ count(*) │
├──────────┤
│     146  │
└──────────┘

1 row in set. Elapsed: 907.256 sec. Processed 95.97 billion rows, 2.53 TB (105.78 million rows/s., 2.79 GB/s.)
Peak memory usage: 2.69 GiB.
```

在一张未优化、未 compact 的表上，加速比随集群节点数线性增长。

```sql
SELECT count(*) FROM iceberg('s3://path/', '****************', '****************') WHERE (project = 'en') AND (subproject = 'turing')
```

```
┌─────────┐
│ count(*)│
├─────────┤
│     146 │
└─────────┘

1 row in set. Elapsed: 2595.390 sec. Processed 95.97 billion rows, 2.53 TB (36.98 million rows/s., 974.86 MB/s.)
Peak memory usage: 2.78 GiB.
```

## 开放表格式的在研工作

除了投入 catalog 支持，我们也在积极改进对开放表格式的支持。

### Iceberg

Iceberg 生态很丰富，但遗憾的是 C++ 领域还没有成熟的库。虽然这[可能很快会改变](https://github.com/apache/iceberg-cpp)，但目前这让支持 Iceberg 规范中的一些最新特性变得困难，例如对删除行的支持。

过去一年，ClickHouse 在扩展 Iceberg 支持上取得了实质性进展，部分特性已经实现，还有一些正在进行中，包括：

* 支持[分区裁剪](https://github.com/ClickHouse/ClickHouse/pull/72044)
* 支持[schema 演进](https://github.com/ClickHouse/ClickHouse/pull/69445)
* 支持[time travel](https://github.com/ClickHouse/ClickHouse/pull/71072)

在完成对 Iceberg v2 特性的支持后，我们计划着手支持 v3。

### Delta Lake

我们的一项重点优先事项——已经在进行中——是改进 ClickHouse 对 Delta Lake 的支持。[Delta Kernel](https://docs.delta.io/latest/delta-kernel.html) 最初在 2023 年作为实验性功能发布，预计很快会 GA。它有两个变体：Java Kernel 和 Rust Kernel。对 ClickHouse 而言，我们正在集成 Rust Kernel，以加速未来 Delta Lake 的开发。一旦 Kernel 支持向 Delta 表写入，ClickHouse 也就能提供写入支持了。

除此之外，我们还可以借助在 Iceberg 上的工作来增强 Delta 支持。这样一来，许多 Iceberg 特性很快也会在 Delta 上可用。与 Iceberg catalog 类似，我们的目标是支持 Delta catalog（主要是 Unity）。利用已有的 Iceberg catalog 实现，把支持扩展到 Delta 应该相对直接。

## 2025 年 lakehouse 路线图

每年我们都会发布 [ClickHouse 内核的新路线图](https://github.com/ClickHouse/ClickHouse/issues/74046)，2025 年也不例外。计划中的功能很多，概括起来我们的重心落在三个关键领域：

**1. 改善用户在数据湖 / lakehouse 上做即席查询和高频查询的体验**

  * 扩展 Iceberg 和 Delta 的 catalog 集成
  * 完整支持 Iceberg 与 Delta 的专有特性，包括 variant 类型这类复杂数据类型
  * 引入元数据缓存层以提升查询性能
  * 增强 Parquet reader 以提升效率

这项工作对于让用户能轻松发现数据湖里的数据、并让这些数据在 ClickHouse 中可访问、可查询至关重要。除上述功能外，我们还计划改进读取 Parquet 格式时的分布式查询执行。目前任务分发的最小单位是文件。由于文件大小常常差异很大，这会导致工作分配不够理想。因此我们打算利用 Parquet 格式自身的特性，把分发单位做得更细。

**2. 增强 ClickHouse 处理数据湖 / lakehouse 的能力**

  * 让 Iceberg 和 Delta 支持写入
  * Compaction 与 liquid clustering
  * 引入外部物化视图以提升查询效率

目前 ClickHouse 还不能作为 Iceberg 的写入方，这带来了一些限制。ClickHouse 被广泛用于数据预处理，尤其是通过它对物化视图的丰富支持。有了写入能力之后，我们就能借助在 MergeTree 表引擎上积累的经验，为 Iceberg 和 Delta 表实现高效的 compaction。

**3. ClickPipes 里的 Iceberg CDC Connector：把 Iceberg 表无缝复制到 ClickHouse 原生表，实现面向客户的实时分析。**

目标是在你的数据湖表上解锁毫秒级查询延迟，这项工作包括：

  * 完整支持初始加载与只追加表上的变更数据捕获（CDC）。
  * 后续迭代扩展到支持复制 UPDATE 和 DELETE 操作。
  * 在 ClickHouse Cloud 上提供全托管体验，内置指标与监控。

此外，我们还会推出一系列云端专属功能，用来简化数据接入、改善数据访问、优化云资源使用。

在开发这些新能力、打磨对开放表格式和 lakehouse 架构的支持过程中，我们与社区紧密合作，收集反馈、改进体验。

如果你有兴趣成为设计伙伴、提前体验这些功能，或者进一步了解我们即将开展的工作，请填写[这份表单](https://clickhouse.com/cloud/data-lakehouse-waitlist)，我们会尽快联系你！！

## 结论

希望这篇文章已经讲清了 ClickHouse 与数据湖、lakehouse 配合使用的多种方式，同时也让你看到了我们对这个演进中领域的判断。随着这项技术不断成熟，我们预计 ClickHouse 在不久的将来会成为你数据湖工具链的核心。如果你既是 ClickHouse 用户又是数据湖 / lakehouse 爱好者，那 2025 年预计发布的新功能应该会让你和我们一样兴奋。如果你有功能需求，或者想为 ClickHouse 做贡献，请发出你的声音，参与 [GitHub](https://github.com/ClickHouse/ClickHouse) 或 [Slack](https://clickhouse.com/slack) 上的讨论！

## 总结

- **选路逻辑是访问频率，不是技术偏好**：高频聚合搬进 MergeTree（`s3queue` / ClickPipes 增量灌入），低频排查用 `icebergCluster` 原地查，维表补全用 MongoDB/PostgreSQL 字典——三种接法可以同时存在于一套架构里。
- **Catalog 是这套集成的枢纽**：表路径会随 compaction 失效，所以必须让 ClickHouse 通过 REST 协议向 catalog 要 snapshot 元数据。24.12 起支持 Iceberg REST（Polaris 已验证），Glue 与 Unity 在路上。
- **集群函数带来的加速接近线性**：959.7 亿行 / 2.53 TB 的 Iceberg 表，单机 2595 秒、3 节点 907 秒。前提是表未做 compaction——compaction 之后单机本身就会快很多，集群加速的边际收益会下降。
- **当前的硬边界**：原生格式仍快于开放表格式；ClickHouse 还不能写 Iceberg（写入要等 Delta Kernel / Iceberg 写支持）；Parquet 的任务分发粒度还是文件级，文件大小不均会拖累并行度。
- **Iceberg 的 C++ 库缺位是根本约束**：没有成熟的 C++ 实现，就只能逐步补齐 v2 特性（分区裁剪、schema 演进、time travel 已支持，删除行待补），v3 得等 v2 收尾。
- **2025 年的投入方向决定适用边界**：如果 Parquet 分发粒度下沉、写入与 compaction 到位、Iceberg CDC 接进 ClickPipes，那么「湖里冷、ClickHouse 热」的分层才会从「能查」变成「能实时服务」。
