# ClickHouse 与 Snowflake 之比较：实时分析场景的架构差异与数据迁移

> 原文标题：ClickHouse vs Snowflake for Real-Time Analytics - Comparing and Migrating
> 原文链接：https://clickhouse.com/blog/clickhouse-vs-snowflake-for-real-time-analytics-comparison-migration-guide
> 发布日期：2023-08-29
> 原文作者：ClickHouse

---

## 核心要点

- 两者都自带 SQL 引擎、都基于对象存储的共享存储架构（ClickHouse Cloud 尤甚），真正的分歧在**「让数据可查」的成本结构**而不是存储层。
- Snowflake 的 warehouse 是独立于数据的计算单元，闲置自动挂起；ClickHouse Cloud 的 service 与数据绑定，1:4 的 CPU 内存比（Snowflake 是 1:2）、单节点可并发 1000 条查询（Snowflake 默认 8 条）。
- 排序键是实时分析的胜负手：ClickHouse 在写入时按 `ORDER BY` 排好并构建稀疏索引，**零额外成本**；Snowflake 的 Automatic Clustering 是异步后台任务，持续消耗 credit、触发时机不确定，官方不建议用在快变表上。
- 物化视图和 clustering 在 Snowflake 需要**更高档位**（单价 ×1.5）加不可预测的后台费用；ClickHouse 里这两项除插入时的 CPU/内存外不额外计费。
- 迁移的中转站是 S3/GCS：Snowflake 侧用 External Stage + `COPY INTO` 导出 Parquet，ClickHouse 侧用 `s3()` 表函数 + `INSERT INTO SELECT` 读回，嵌套类型靠 `JSONExtract` 还原。
- 基准测试结论：ClickHouse Cloud 在同等负载下成本效益 **3–5 倍**、查询速度 **2 倍以上**、压缩率好 **38%**。

## 导读

Snowflake 是为「把本地数据仓库搬上云」而生的，长跑批报表是它的主场；但当同一批数据要拿去支撑面向用户的实时应用时，延迟和成本结构就都不对了。这篇是该系列的第一部分，先逐项对齐两家的架构——共享存储 vs shared-nothing、warehouse vs service、`CLUSTER BY` vs `ORDER BY`——再落到一个很具体的问题：数据怎么从 Snowflake 搬到 ClickHouse。文中给的 `COPY INTO` / `s3()` 代码可以直接照抄，附录里的类型映射表是迁移时最常被翻的一页。

---

## 摘要

这个 ClickHouse 与 Snowflake 的博客系列由两部分组成，两部分可以独立阅读。

* **比较与迁移**——本文聚焦于梳理 ClickHouse 与 Snowflake 在架构上的相似与差异，并重点介绍 ClickHouse Cloud 中特别契合实时分析场景的那些特性。对于想把负载从 Snowflake 迁到 ClickHouse 的用户，我们会讨论数据集层面的差异以及一种迁移数据的手段。
* [**基准与成本分析**](https://clickhouse.com/blog/clickhouse-vs-snowflake-for-real-time-analytics-benchmarks-cost-analysis)——系列的另一篇对一个拟议应用的实时分析查询集做了基准测试。这些查询在两种系统上都用上了范围很广的优化手段来评估，并直接对比成本。结果显示，在我们的基准里 ClickHouse Cloud 在成本和性能上都优于 Snowflake：

    * 在生产环境中，ClickHouse Cloud 的成本效益是 Snowflake 的 3–5 倍。
    * ClickHouse Cloud 的查询速度是 Snowflake 的 2 倍以上。
    * ClickHouse Cloud 的数据压缩率比 Snowflake 好 38%。

## 目录

- [引言](#introduction)
- [ClickHouse vs Snowflake](#clickhouse-vs-snowflake)
  - [相似之处](#similarities)
  - [差异之处](#differences)
  - [实时分析](#real-time-analytics)
  - [Clustering 与 Ordering](#clustering-vs-ordering)
  - [迁移数据](#migrating-data)
    - [从 Snowflake 卸载](#unloading-from-snowflake)
    - [导入 ClickHouse](#importing-to-clickhouse)
- [结论](#conclusion)
- [附录](#appendix)
  - [数据类型](#data-types)
    - [数值类型](#numerics)
    - [字符串](#strings)
    - [半结构化](#semi-structured)

## 引言 {#introduction}

Snowflake 是一个云数据仓库，主要致力于把遗留的本地数据仓库负载迁到云上，它针对大规模执行长耗时报表做了很好的优化。随着数据集迁移到云上，数据所有者开始思考还能怎样从这些数据里挖掘价值，其中就包括用这些数据集支撑对内和对外使用的实时应用。到了这一步，他们会发现自己需要一个像 ClickHouse 这样为实时分析而优化的数据库。

在整个评估过程中，我们力求公正，也认可 Snowflake 提供的一些优秀特性，尤其是在数据仓库场景下。虽然我们自认是 ClickHouse 专家，但并不是 Snowflake 专家，我们欢迎经验更丰富的 Snowflake 用户贡献与指正。我们承认 Snowflake 还能用于许多其他场景，只是那些超出了本文的范围。

## ClickHouse vs Snowflake {#clickhouse-vs-snowflake}

### 相似之处 {#similarities}

Snowflake 是一个基于云的数据仓库平台，为存储、处理和分析海量数据提供了可扩展且高效的方案。和 ClickHouse 一样，Snowflake 并非构建在既有技术之上，而是依赖自家的 SQL 查询引擎和定制架构。

Snowflake 的架构被描述为 [shared-disk](https://en.wikipedia.org/wiki/Shared-disk_architecture)（我们更愿意称之为 shared-storage）与 [shared-nothing](https://en.wikipedia.org/wiki/Shared-nothing_architecture) 的混合体：前者让数据可以通过 S3 之类的对象存储被所有计算节点访问，后者让每个计算节点在本地存一份数据子集来响应查询。理论上这[兼得两者之长](https://www.geeksforgeeks.org/difference-between-shared-nothing-architecture-and-shared-disk-architecture/)：既有 shared-disk 的简单，又有 shared-nothing 的可扩展性。

这一设计从根本上依赖对象存储作为主存储介质，它在并发访问下几乎可以无限扩展，同时提供高韧性和可扩展的吞吐保证。

![snowflake 架构](https://clickhouse.com/uploads/snowflake_architecture_e3c612c8e9.png)
_图片来源：https://docs.snowflake.com/en/user-guide/intro-key-concepts_

反过来，作为一个开源且可云托管的产品，ClickHouse 既能以 shared-disk 部署，也能以 shared-nothing 部署，后者是自管理部署的典型形态。shared-nothing 让 CPU 和内存可以轻松扩展，但也引入了经典的数据管理难题和复制开销，在成员变更时尤为明显。

正因如此，ClickHouse Cloud 采用了概念上与 Snowflake 类似的共享存储架构。数据只存一份在对象存储（如 S3 或 GCS）里，提供近乎无限的存储和强冗余保证。每个节点都能访问这份唯一的数据副本，同时拥有本地 SSD 作为缓存。节点可以按需扩展以提供额外的 CPU 和内存资源。和 Snowflake 一样，S3 的可扩展性解决了 shared-disk 架构的经典瓶颈（磁盘 I/O 与网络），它保证集群中新增节点不会影响现有节点可用的 I/O 吞吐。

![ClickHouse 架构](https://clickhouse.com/uploads/clickhouse_architecture_53f247b7b1.png)

> 💡 **译注**：shared-disk 与 shared-nothing 的关键区别在于「数据归谁管」。shared-nothing 里每个节点拥有自己那份数据，扩缩容就要搬数据、重建副本，成员变更期间集群很脆弱；shared-disk 把唯一副本放在对象存储，节点只是无状态的计算+缓存层，加减节点不涉及数据迁移，这也是 ClickHouse Cloud 敢做秒级弹性伸缩的前提。

### 差异之处 {#differences}

除了底层存储格式和查询引擎，两套架构在几个细微之处也不同：

* Snowflake 的计算资源以 [warehouse](https://docs.snowflake.com/en/user-guide/warehouses) 的概念提供，由若干固定规格的节点组成。虽然 Snowflake 没有公开 warehouse 的具体架构，但[业界普遍认为](https://select.dev/posts/snowflake-warehouse-sizing)每个节点是 8 vCPU、16 GiB 内存、200 GB 本地存储（用于缓存）。节点数量取决于 t 恤尺码，比如 x-small 一个节点、small 两个、medium 四个、large 八个，以此类推。warehouse 独立于数据，可以查询任何躺在对象存储上的数据库。空闲且没有查询负载时 warehouse 会暂停，收到查询再恢复。存储成本始终计费，而 warehouse 只在活跃时计费。
* ClickHouse Cloud 也采用节点加本地缓存存储的类似原则。但它不搞 t 恤尺码，用户部署的是一个具有总计算量和可用 RAM 的 service。这个 service 会随查询负载透明地自动扩缩（在限定范围内）——纵向调整单节点资源，或横向增减节点总数。ClickHouse Cloud 的节点目前是 1:4 的 CPU 内存比，而 Snowflake 是 1:2。虽然理论上可以松耦合，但目前 service 还是与数据绑定的，这点与 Snowflake 的 warehouse 不同。节点同样会在空闲时暂停、有查询时恢复。用户也可以按需手动调整 service 规格。
* ClickHouse Cloud 的查询缓存目前是节点级的，而 Snowflake 的查询缓存在独立于 warehouse 的 service 层提供。不过从我们的基准来看，上述节点级缓存的性能仍优于 Snowflake。
* 在通过扩缩容提升查询并发上，两家思路不同。Snowflake 靠 [multi-cluster warehouses](https://docs.snowflake.com/en/user-guide/warehouses-multicluster#benefits-of-multi-cluster-warehouses) 实现：用户给 warehouse 增加 cluster。这不会改善查询延迟，但提供了额外的并行度、允许更高的查询并发。ClickHouse 则通过纵向或横向扩容给 service 增加内存和 CPU 来达成。本文不探讨这些服务在更高并发下的表现，而是聚焦延迟；但我们承认完整的对比应该覆盖这一点。不过我们预期 ClickHouse 在任何并发测试中都会表现不错，毕竟 Snowflake [默认把单个 warehouse 的并发查询数限制在 8](https://docs.snowflake.com/en/sql-reference/parameters#max-concurrency-level)，而 ClickHouse Cloud 每个节点允许执行最多 1000 条查询。
* Snowflake 能在同一份数据上切换计算规格，加上 warehouse 快速的恢复时间，让即席查询体验极佳。对数据仓库和数据湖场景来说，这是相对其他系统的优势。

下面我们还会提供一份关于特性和数据类型异同的补充清单。

### 实时分析 {#real-time-analytics}

基于我们的基准分析，在实时分析应用上 ClickHouse 在以下方面优于 Snowflake：

* **查询延迟**：即便对表施加 clustering 来优化性能，Snowflake 的查询延迟依然更高。在我们的测试中，当过滤条件落在 Snowflake 的 clustering key 或 ClickHouse 的主键上时，Snowflake 需要两倍以上的算力才能达到与 ClickHouse 相当的性能。虽然 Snowflake 的[持久化查询缓存](https://docs.snowflake.com/en/user-guide/querying-persisted-results)能抵消一部分延迟问题，但在过滤条件更多样的情况下就失效了。这个查询缓存的效力还会被底层数据变化削弱——表一变，缓存条目就失效。虽然我们应用的基准里没有这种情况，但真实部署会持续写入更新的数据。需要注意 ClickHouse 的查询缓存是节点级的、[不具备事务一致性](https://clickhouse.com/blog/introduction-to-the-clickhouse-query-cache-and-design)，这让它[更适合](https://clickhouse.com/blog/introduction-to-the-clickhouse-query-cache-and-design)实时分析。用户对它的使用还有细粒度控制：可以[按查询](https://clickhouse.com/docs/en/operations/settings/settings#use-query-cache)开关、设定[精确大小](https://clickhouse.com/docs/en/operations/settings/settings#query-cache-max-size-in-bytes)、决定[是否写入缓存](https://clickhouse.com/docs/en/operations/settings/settings#enable-writes-to-query-cache)（按时长或最少执行次数限制），以及是否[只被动读取](https://clickhouse.com/blog/introduction-to-the-clickhouse-query-cache-and-design#using-logs-and-settings)。
* **更低成本**：Snowflake 的 warehouse 可以配置为在查询空闲一段时间后挂起，挂起后不再计费。但实践中这个空闲阈值[最低只能调到 60 秒](https://docs.snowflake.com/en/sql-reference/sql/alter-warehouse)。收到查询后 warehouse 会在数秒内自动恢复。由于 Snowflake 只在 warehouse 被使用时计费，这种行为很适合经常闲置的负载，比如即席查询。

    然而，许多实时分析负载需要持续的数据摄入和频繁查询，从中得不到闲置的好处（比如面向客户的仪表盘）。这意味着 warehouse 往往必须全程活跃并持续产生费用，这既抵消了闲置带来的成本收益，也抵消了 Snowflake 能比其他方案更快恢复到可响应状态可能带来的性能优势。这种必须保持活跃的要求，叠加 ClickHouse Cloud 更低的每秒活跃状态单价，使得 ClickHouse Cloud 在这类负载下的总成本显著更低。
* **特性定价可预测**：要达到实时分析的最高性能，物化视图和 clustering（相当于 ClickHouse 的 `ORDER BY`）是必需特性。这些特性在 Snowflake 里会产生额外费用：不仅需要更高档位（每 credit 成本上升 1.5 倍），还有不可预测的后台成本。例如物化视图会有后台维护成本，clustering 也一样，且在使用前很难预估。相比之下，这些特性在 ClickHouse Cloud 中不产生额外成本，只在插入时多用一些 CPU 和内存，除高写入负载场景外通常可以忽略。我们在基准中观察到，这些差异加上更低的查询延迟和更高的压缩率，让 ClickHouse 的成本显著更低。

ClickHouse 用户也对其广泛的实时分析能力表示认可，例如：

* 大量专用分析函数缩短并简化了查询语法，比如[聚合组合器](https://clickhouse.com/blog/aggregate-functions-combinators-in-clickhouse-for-arrays-maps-and-states)和[数组函数](https://clickhouse.com/docs/en/sql-reference/functions/array-functions/)，提升了复杂查询的性能与可读性。
* SQL 语法专为让分析查询更轻松而设计，比如 ClickHouse 不像 Snowflake 那样强制 `SELECT` 里的别名。
* 更具体的数据类型，例如支持 enum，以及带显式精度的数值类型。后者能让用户省下未压缩内存。Snowflake 把低精度数值视为等价全精度类型的别名。
* [文件和格式](https://clickhouse.com/blog/data-formats-clickhouse-csv-tsv-parquet-native)支持更优，相比之下 [Snowflake 的选择更有限](https://docs.snowflake.com/en/sql-reference/sql/create-file-format)，这让分析数据的导入导出更简单。
* 联邦查询能力，能对包括 S3、MySQL、PostgreSQL、MongoDB、Delta Lake 等在内的多种数据湖和数据存储做即席查询。
* 能为列指定[自定义 schema 或 codec](https://clickhouse.com/blog/optimize-clickhouse-codecs-compression-schema) 以获得更高压缩率。这个特性让我们在基准里优化了压缩率。
* 二级索引与 projection。ClickHouse 支持[二级索引](https://clickhouse.com/docs/en/optimize/skipping-indexes)（含用于文本匹配的[倒排索引](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/invertedindexes#usage)）以及 [projection](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#projections)，让用户能针对特定查询做优化。projection 概念上类似 Snowflake 的物化视图，但不受[同样的限制](https://docs.snowflake.com/en/user-guide/views-materialized#limitations-on-creating-materialized-views)，所有聚合函数都支持。使用 projection 也不影响定价（在 Snowflake 里这会导致档位变更、费用乘以 1.5），只带来存储增加的相关开销。我们在基准分析中展示了这些特性的效果。
* 支持物化视图。它们与 Snowflake 的物化视图（更接近 ClickHouse 的 projection）不同，只对插入的数据执行触发器。ClickHouse 的[物化视图](https://clickhouse.com/docs/en/guides/developer/cascading-materialized-views)相对 projection 有明显优势：
    * 物化视图的结果可以存到另一张表。这可以是插入数据的子集或聚合，规模小得多。与 projection（或 Snowflake 的物化视图）不同，原始插入数据不必保留，可能大幅节省存储空间。如果用户只需要保存汇总数据，物化视图能带来显著的存储和性能收益。
    * 支持 join 和 `WHERE` 过滤，而 projection 不支持。
    * 物化视图可以级联，即数据插入时多个视图可依次执行，各自生成自己的汇总数据形态。

> 💡 **译注**：这里容易被忽略的一点是「触发器语义 vs 物化语义」。ClickHouse 的物化视图是插入时对增量数据跑一次查询，然后写进目标表，所以它不知道历史数据的存在，也无法在源表被删除时回头修正——这就是为什么补历史数据必须显式回灌。projection 则更像「同一张表的另一种排序/预聚合副本」，随表一起维护。两者都能加速查询，但适用边界完全不同。

### Clustering 与 Ordering {#clustering-vs-ordering}

ClickHouse 和 Snowflake 都是列式数据库。相比事务型（OLTP）系统中常见的行式存储，列式更利于 CPU cache 和 SIMD 指令的使用，是为分析负载设计的[在线分析处理（OLAP）系统](https://clickhouse.com/resources/engineering/oltp-vs-olap)的关键特征。此外，由于常见压缩算法能利用重复值，列式还能让有序的列压缩得更高效。虽然各自的存储方式不同，但两个系统都需要排序和索引来获得最佳读取性能。这就产生了一些可类比的概念，用户在对比和迁移数据时可以借用，即便实现方式不同。

ClickHouse 的核心是稀疏索引加有序数据。建表时用户指定包含列元组的 `ORDER BY` 子句，显式控制数据的排序方式。通常[这些列应根据高频查询来选取，并按基数递增的顺序排列](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)。除了决定磁盘上的数据顺序，`ORDER BY` 默认还会配置对应的稀疏主索引，这可以被 `PRIMARY KEY` 子句覆盖。注意 `ORDER BY` 必须把 `PRIMARY KEY` 作为前缀，因为后者假定数据是有序的（两者可能不同的例子见[这里](https://clickhouse.com/blog/clickhouse-postgresql-change-data-capture-cdc-part-1#choosing-a-primary-key)）。稀疏索引依赖磁盘上数据有序，它允许高效扫描、在不匹配谓词时跳过数据，是 ClickHouse 快速查询的关键。

Snowflake 的磁盘[存储结构](https://docs.snowflake.com/en/user-guide/tables-clustering-micropartitions)是 micro-partition，与此不同，但它通过 [clustering](https://docs.snowflake.com/en/user-guide/tables-clustering-keys) 提供了类似概念。这个子句让用户指定一组控制数据如何分配到 micro-partition 的列，目标是让这些列取值相同的数据聚在一起。由于同样有效地控制了磁盘上的数据顺序，clustering 在性能和压缩上带来的收益与 ClickHouse 的 `ORDER BY` 类似。

尽管概念相似，两者的实现有几点差异会影响后续使用：

* ClickHouse 在插入时按 `ORDER BY` 对数据排序，写盘的同时构建稀疏索引。没有额外成本、写入开销可忽略，因此即便是快速变化的表也能做恰当的优化。
* Snowflake 异步执行 clustering，在后台消耗 credit 来把数据分配到正确的 partition，这个过程叫 [Automatic Clustering](https://docs.snowflake.com/en/user-guide/tables-auto-reclustering)。期间消耗的 credit 很难预估。虽然对动辄数 TiB、查询频繁的表是合适的，但 Snowflake [不建议](https://docs.snowflake.com/en/user-guide/tables-clustering-keys#benefits-of-defining-clustering-keys-for-very-large-tables)对快变表使用 clustering。所用列的基数会显著影响 clustering 的开销和消耗的 credit——Snowflake 建议用表达式（如 `to_date`）来缓解。对用户最关键的是：clustering 何时发生并不确定，所以施加到表上后收益不会立刻显现。这个过程是增量的，clustering 会随时间改善，直到稳定（假定不再有新数据写入）。
* Snowflake 允许以[潜在的高成本](https://docs.snowflake.com/en/user-guide/tables-clustering-keys#credit-and-storage-impact-of-reclustering)重新聚类数据。这在 Snowflake 上可行是因为 micro-partition 方案，而在 ClickHouse 里则需要完整重写数据。

抛开上述差异，这些特性对分析负载都至关重要——分析负载需要在特定列上做选择、过滤和排序，配合 `GROUP BY` 来支撑可下钻的图表。两种情况下，把子句里用到的列与负载对齐都很重要。应该有很高比例的查询能从 clustering / ordering key 中受益，也就是大多数查询都命中这些列。

在为 `ORDER BY` 和 `CLUSTER BY` 子句选列时，ClickHouse 和 Snowflake 给出了相似的建议：

* 使用在选择性过滤中被频繁使用的列。`GROUP BY` 中用到的列也有助于降低内存。
* 尽量使用基数足够高的列，以保证有效的表裁剪，例如一个只有抛硬币结果的列通常只能裁掉不到 50% 的表。
* 定义多列时，用户应尽量让列按基数从低到高排列。这在两种情况下通常都会让后续列的过滤更高效。虽然 Snowflake 的细节未公开，我们预期原因与[ClickHouse 这一点为何重要](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-cardinality/)类似。

_注：虽然上述建议一致，但 Snowflake [确实建议在 clustering key 中避免高基数列](https://docs.snowflake.com/en/user-guide/tables-clustering-keys#strategies-for-selecting-clustering-keys)。不过这对 ClickHouse 没有影响，像 `timestamp` 这样的列完全可以作为 `ORDER BY` 的选择。_

我们已在后续的基准测试中考虑了这些建议。

### 迁移数据 {#migrating-data}

想在 Snowflake 与 ClickHouse 之间迁移数据的用户，可以用 S3 之类的对象存储作为传输的中间存储。这个过程依赖 Snowflake 的 `COPY INTO` 和 ClickHouse 的 `INSERT INTO SELECT` 命令，流程如下。

![迁移三段式：Snowflake 用 External Stage + COPY INTO 把 Parquet 落到对象存储，ClickHouse 再用 s3() 表函数把文件读回并写入 MergeTree。](/images/posts/clickhouse/blog-0374-clickhouse-vs-snowflake-for-real-time-analytics-comparison-migration-guide/01-migration.svg)

#### 从 Snowflake 卸载 {#unloading-from-snowflake}

如上图所示，Snowflake 导出需要使用 [External Stage](https://docs.snowflake.com/en/sql-reference/sql/create-stage)。这在概念上类似 [ClickHouse 的 S3 表引擎](https://clickhouse.com/docs/en/engines/table-engines/integrations/s3)：把一组外部托管文件逻辑封装起来，让它们能在 SQL 语句中被一致地引用。

我们推荐用 Parquet 作为系统间传输的中间格式，主要是因为它能让类型信息随数据传递、[保留精度](https://docs.snowflake.com/en/user-guide/data-unload-considerations#floating-point-numbers-truncated)、压缩效果好，且原生支持分析中常见的嵌套结构。用户也可以卸载成 [`ndjson` 格式的 JSON](https://docs.snowflake.com/en/sql-reference/sql/create-file-format#required-parameters)——ClickHouse 通过 JSONEachRow 支持这种格式，但它通常冗长得多，解压后体积也更大。

> 下面的示例中，我们卸载了 PyPi 数据集的 650 亿行。这个 schema 和数据集来自一张[公开的 BigQuery 表](https://console.cloud.google.com/bigquery?p=bigquery-public-data&d=pypi&page=dataset)，在[我们的基准](https://clickhouse.com/blog/clickhouse-vs-snowflake-for-real-time-analytics-benchmarks-cost-analysis)中有更详细的描述。[这个数据集](https://packaging.python.org/en/latest/guides/analyzing-pypi-package-downloads/)为每一个通过 PiP 等工具下载的 Python 包记录一行。选择它是因为规模（全量超过 5500 亿行）以及 schema 和结构都接近实时分析场景中常见的样子。

在下面的示例中，我们在 Snowflake 里创建一个[命名文件格式](https://docs.snowflake.com/en/sql-reference/sql/create-file-format)来表示 Parquet 和所需的文件选项，然后在声明 external stage 时使用它，`COPY INTO` 命令会配合这个 stage 使用。这相当于为 S3 bucket 提供了一个抽象，可以据此授予权限。

注意 Snowflake [提供了多种方式](https://docs.snowflake.com/en/user-guide/data-load-s3-config)来共享 S3 bucket 的写权限凭证。虽然为了让下面的示例更简单，我们用了直接在声明 stage 时使用 key 和 secret 的第 3 种方式，但在生产环境中推荐使用 [Snowflake Storage Integration](https://docs.snowflake.com/en/user-guide/data-load-s3-config-aws-iam-user) 方案以避免共享凭证。

```sql
CREATE FILE FORMAT my_parquet_format TYPE = parquet;

CREATE OR REPLACE STAGE my_ext_unload_stage
URL='s3://datasets-documentation/pypi/sample/'
CREDENTIALS=(AWS_KEY_ID='<key>' AWS_SECRET_KEY='<secret>')
FILE_FORMAT = my_parquet_format;

-- apply pypi prefix to all files and specify a max size of 150mb
COPY INTO @my_ext_unload_stage/pypi from pypi max_file_size=157286400 header=true;
```

Snowflake 的 schema：

```sql
CREATE TABLE PYPI (
   timestamp TIMESTAMP,
   country_code varchar,
   url varchar,
   project varchar,
   file OBJECT,
   installer OBJECT,
   python varchar,
   implementation OBJECT,
   distro VARIANT,
   system OBJECT,
   cpu varchar,
   openssl_version varchar,
   setuptools_version varchar,
   rustc_version varchar,
   tls_protocol varchar,
   tls_cipher varchar
) DATA_RETENTION_TIME_IN_DAYS = 0;
```

导出为 Parquet 后产生 5.5 TiB 数据，单文件最大 150 MiB。位于同一 AWS us-east-1 区域的 2X-LARGE warehouse 大约需要 30 分钟完成。这里的 `header=true` 参数是取得列名所必需的。`VARIANT` 和 `OBJECT` 列[默认](https://docs.snowflake.com/en/sql-reference/sql/copy-into-location#usage-notes)也会输出为 JSON 字符串，这迫使我们在插入 ClickHouse 时对它们做类型转换。

#### 导入 ClickHouse {#importing-to-clickhouse}

数据落到中间对象存储后，就可以用 ClickHouse 的 [s3 表函数](https://clickhouse.com/docs/en/sql-reference/table-functions/s3)之类的功能把数据插入表中，如下所示。

假设目标表 schema 如下：

```sql
CREATE TABLE default.pypi
(
	`timestamp` DateTime64(6),
	`date` Date MATERIALIZED timestamp,
	`country_code` LowCardinality(String),
	`url` String,
	`project` String,
	`file` Tuple(filename String, project String, version String, type Enum8('bdist_wheel' = 0, 'sdist' = 1, 'bdist_egg' = 2, 'bdist_wininst' = 3, 'bdist_dumb' = 4, 'bdist_msi' = 5, 'bdist_rpm' = 6, 'bdist_dmg' = 7)),
	`installer` Tuple(name LowCardinality(String), version LowCardinality(String)),
	`python` LowCardinality(String),
	`implementation` Tuple(name LowCardinality(String), version LowCardinality(String)),
	`distro` Tuple(name LowCardinality(String), version LowCardinality(String), id LowCardinality(String), libc Tuple(lib Enum8('' = 0, 'glibc' = 1, 'libc' = 2), version LowCardinality(String))),
	`system` Tuple(name LowCardinality(String), release String),
	`cpu` LowCardinality(String),
	`openssl_version` LowCardinality(String),
	`setuptools_version` LowCardinality(String),
	`rustc_version` LowCardinality(String),
	`tls_protocol` Enum8('TLSv1.2' = 0, 'TLSv1.3' = 1),
	`tls_cipher` Enum8('ECDHE-RSA-AES128-GCM-SHA256' = 0, 'ECDHE-RSA-CHACHA20-POLY1305' = 1, 'ECDHE-RSA-AES128-SHA256' = 2, 'TLS_AES_256_GCM_SHA384' = 3, 'AES128-GCM-SHA256' = 4, 'TLS_AES_128_GCM_SHA256' = 5, 'ECDHE-RSA-AES256-GCM-SHA384' = 6, 'AES128-SHA' = 7, 'ECDHE-RSA-AES128-SHA' = 8)
)
ENGINE = MergeTree
ORDER BY (date, timestamp)
```

由于 `file` 这类嵌套结构被 Snowflake 转成了 JSON 字符串，导入这些数据就需要在插入时把它们转换成合适的 Tuple，这里用到 [`JSONExtract` 函数](https://clickhouse.com/docs/en/sql-reference/functions/json-functions#jsonextractjson-indices_or_keys-return_type)，如下所示。

```sql
INSERT INTO pypi
SELECT
	TIMESTAMP,
	COUNTRY_CODE,
	URL,
	PROJECT,
	JSONExtract(ifNull(FILE, '{}'), 'Tuple(filename String, project String, version String, type Enum8(\'bdist_wheel\' = 0, \'sdist\' = 1, \'bdist_egg\' = 2, \'bdist_wininst\' = 3, \'bdist_dumb\' = 4, \'bdist_msi\' = 5, \'bdist_rpm\' = 6, \'bdist_dmg\' = 7))') AS file,
	JSONExtract(ifNull(INSTALLER, '{}'), 'Tuple(name LowCardinality(String), version LowCardinality(String))') AS installer,
	PYTHON,
	JSONExtract(ifNull(IMPLEMENTATION, '{}'), 'Tuple(name LowCardinality(String), version LowCardinality(String))') AS implementation,
	JSONExtract(ifNull(DISTRO, '{}'), 'Tuple(name LowCardinality(String), version LowCardinality(String), id LowCardinality(String), libc Tuple(lib Enum8(\'\' = 0, \'glibc\' = 1, \'libc\' = 2), version LowCardinality(String)))') AS distro,
	JSONExtract(ifNull(SYSTEM, '{}'), 'Tuple(name LowCardinality(String), release String)') AS system,
	CPU,
	OPENSSL_VERSION,
	SETUPTOOLS_VERSION,
	RUSTC_VERSION,
	TLS_PROTOCOL,
	TLS_CIPHER
FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/pypi/2023/pypi*.parquet')
SETTINGS input_format_null_as_default = 1, input_format_parquet_case_insensitive_column_matching = 1
```

我们在这里依赖设置 [`input_format_null_as_default=1`](https://clickhouse.com/docs/en/operations/settings/formats#input_format_null_as_default) 和 [`input_format_parquet_case_insensitive_column_matching=1`](https://clickhouse.com/docs/en/operations/settings/formats#input_format_parquet_case_insensitive_column_matching)，前者保证列为 null 时插入默认值，后者保证源数据与目标表之间的列匹配不区分大小写。

如果使用 [Azure](https://docs.snowflake.com/en/user-guide/data-unload-azure) 或 [Google Cloud](https://docs.snowflake.com/en/user-guide/data-unload-gcs)，可以构造类似的流程。注意 ClickHouse 里有专用函数[[1][2]](https://clickhouse.com/docs/en/sql-reference/table-functions/azureBlobStorage)用于从这些对象存储导入数据。

> 💡 **译注**：Parquet 中转之所以优于 JSON，不只是「压缩好」。Parquet 在文件里带 schema，`Enum8`、`DateTime64(6)` 这些类型信息能随文件传过去；换成 ndjson，所有类型都得靠枚举里手工声明或者在 SQL 里强转，容易悄悄丢精度。真正无法自动对齐的只有 `VARIANT`/`OBJECT`——Snowflake 会强制把它们序列化成 JSON 字符串，所以那几列必须用 `JSONExtract` 显式还原，这也是这段 INSERT 看起来啰嗦的原因。

## 结论 {#conclusion}

本文针对实时分析场景对比了 Snowflake 和 ClickHouse，考察了两者的相似与差异。我们识别出了对该场景有益的 ClickHouse 特性，并探讨了用户如何从 Snowflake 迁移负载。在[本系列的下一篇](https://clickhouse.com/blog/clickhouse-vs-snowflake-for-real-time-analytics-benchmarks-cost-analysis)中，我们会介绍一个示例实时分析应用，指出压缩和插入性能上的差异，并对代表性查询做基准测试，最后以一份成本分析收尾，展示用 ClickHouse Cloud 可能节省多少。

---

## 附录 {#appendix}

想把实时分析负载从 Snowflake 迁到 ClickHouse 的用户可能需要理解几个关键概念。下面我们补充数据类型以及核心 clustering 与 ordering 中对应关系的信息，作为前文「传输数据的高层思路」的补充。

### 数据类型 {#data-types}

#### 数值类型 {#numerics}

在 ClickHouse 与 Snowflake 之间搬数据的用户会立刻注意到，ClickHouse 在声明数值时提供了更细的精度。例如 Snowflake 为数值提供 `Number` 类型，要求用户指定精度（总位数）和小数位数，上限合计 38 位。整数声明与 `Number` 同义，只是定义固定的精度和小数位为 0，取值范围相同。这种便利之所以可行，是因为修改精度（整数的 scale 为 0）不影响 Snowflake 磁盘上的数据大小——在 micro-partition 层面写入时会按数值范围使用最少必要的字节。不过 scale 会影响存储空间，只是通过压缩来抵消。`Float64` 类型提供更大的取值范围，代价是损失精度。

相比之下，ClickHouse 为浮点和整数提供多种有符号和无符号精度。有了这些，ClickHouse 用户可以明确指定整数所需的精度，从而优化存储和内存开销。`Decimal` 类型等价于 Snowflake 的 `Number`，精度和小数位都是它的两倍，达到 76 位。除了类似的 `Float64`，ClickHouse 还提供 `Float32`，用于精度不那么关键、压缩更重要的场合。

#### 字符串 {#strings}

ClickHouse 和 Snowflake 在字符串数据的存储上思路相反。Snowflake 的 `VARCHAR` 以 UTF-8 保存 Unicode 字符，允许用户指定最大长度。这个长度不影响存储或性能，字符串始终按最少字节存放，它只是给下游工具提供约束。其他类型如 `Text` 和 `NChar` 都只是它的别名。ClickHouse 则把所有[字符串数据按原始字节](https://clickhouse.com/docs/en/sql-reference/data-types/string)用 `String` 类型存储（无需指定长度），把编码交给用户，并提供[查询时函数](https://clickhouse.com/docs/en/sql-reference/functions/string-functions#lengthutf8)处理不同编码（动机见[这里](https://utf8everywhere.org/#cookie)）。因此 ClickHouse 的 `String` 在实现上更接近 Snowflake 的 `Binary` 类型。[Snowflake](https://docs.snowflake.com/en/sql-reference/collation) 和 [ClickHouse](https://clickhouse.com/docs/en/sql-reference/statements/select/order-by#collation-support) 都支持 "collation"，允许用户覆盖字符串的排序和比较方式。

#### 半结构化 {#semi-structured}

Snowflake 与 ClickHouse 在半结构化数据的类型支持上旗鼓相当，分别通过 [VARIANT（实际上的超类型）](https://docs.snowflake.com/en/sql-reference/data-types-semistructured)和 [JSON 类型](https://clickhouse.com/docs/en/sql-reference/data-types/json)提供支持。这些类型允许「先写后定 schema」，底层数据类型在插入时由数据库识别。Snowflake 还支持 `ARRAY` 和 `OBJECT` 类型，但它们只是 `VARIANT` 的限制形式。

ClickHouse 还通过 `Nested` 类型支持命名 Tuple 和 Tuple 数组，让用户能显式映射嵌套结构。这使得 codec 和类型优化可以应用到整个层级，而 Snowflake 需要对外层对象使用 [OBJECT、VARIANT 和 ARRAY](https://docs.snowflake.com/en/sql-reference/data-types-semistructured)，且不允许[显式的内部类型声明](https://docs.snowflake.com/en/sql-reference/data-types-semistructured#characteristics-of-an-object)。这种内部类型化也简化了 ClickHouse 中对嵌套数值的查询——无需转换，还能用在索引定义里。

在 ClickHouse 中，codec 和优化类型同样可以应用到子结构上。这带来一个额外好处：带嵌套结构的数据压缩效果依然出色，与扁平化数据相当。相比之下，由于无法给子结构指定具体类型，Snowflake 建议[把数据扁平化以获得最优压缩](https://docs.snowflake.com/en/user-guide/semistructured-considerations#storing-semi-structured-data-in-a-variant-column-vs-flattening-the-nested-structure)。Snowflake 对这些数据类型还[施加了大小限制](https://docs.snowflake.com/en/user-guide/semistructured-considerations#data-size-limitations)。

下面我们为要从 Snowflake 迁到 ClickHouse 的用户列出等价类型映射：

| Snowflake | ClickHouse | 说明 |
|---|---|---|
| [NUMBER](https://docs.snowflake.com/en/sql-reference/data-types-numeric) | [Decimal](https://clickhouse.com/docs/en/sql-reference/data-types/decimal) | ClickHouse 支持的精度和小数位是 Snowflake 的两倍——76 位对 38 位。 |
| [FLOAT, FLOAT4, FLOAT8](https://docs.snowflake.com/en/sql-reference/data-types-numeric#data-types-for-floating-point-numbers) | [Float32, Float64](https://clickhouse.com/docs/en/sql-reference/data-types/float) | Snowflake 中所有浮点数都是 64 位。 |
| [VARCHAR](https://docs.snowflake.com/en/sql-reference/data-types-text#varchar) | [String](https://clickhouse.com/docs/en/sql-reference/data-types/string) | |
| [BINARY](https://docs.snowflake.com/en/sql-reference/data-types-text#binary) | [String](https://clickhouse.com/docs/en/sql-reference/data-types/string) | |
| [BOOLEAN](https://docs.snowflake.com/en/sql-reference/data-types-logical) | [Bool](https://clickhouse.com/docs/en/sql-reference/data-types/boolean) | |
| [DATE](https://docs.snowflake.com/en/sql-reference/data-types-datetime#date) | [Date](https://clickhouse.com/docs/en/sql-reference/data-types/date), [Date32](https://clickhouse.com/docs/en/sql-reference/data-types/date32) | Snowflake 的 DATE 日期范围比 ClickHouse 更宽，例如 Date32 的最小值是 `1900-01-01`，Date 是 `1970-01-01`。ClickHouse 的 Date 存储更省（两字节）。 |
| [TIME(N)](https://docs.snowflake.com/en/sql-reference/data-types-datetime#time) | 没有直接等价类型，可用 [DateTime](https://clickhouse.com/docs/en/sql-reference/data-types/datetime) 和 [DateTime64(N)](https://clickhouse.com/docs/en/sql-reference/data-types/datetime64) 表示。 | DateTime64 的精度概念相同。 |
| [TIMESTAMP](https://docs.snowflake.com/en/sql-reference/data-types-datetime#timestamp) - [TIMESTAMP_LTZ](https://docs.snowflake.com/en/sql-reference/data-types-datetime#timestamp-ltz-timestamp-ntz-timestamp-tz), [TIMESTAMP_NTZ](https://docs.snowflake.com/en/sql-reference/data-types-datetime#timestamp-ltz-timestamp-ntz-timestamp-tz), [TIMESTAMP_TZ](https://docs.snowflake.com/en/sql-reference/data-types-datetime#timestamp-ltz-timestamp-ntz-timestamp-tz) | [DateTime](https://clickhouse.com/docs/en/sql-reference/data-types/datetime) 和 [DateTime64](https://clickhouse.com/docs/en/sql-reference/data-types/datetime64) | DateTime 和 DateTime64 可以为列可选地定义 TZ 参数；没有定义时使用服务器时区。客户端还有 `--use_client_time_zone` 参数可用。 |
| [VARIANT](https://docs.snowflake.com/en/sql-reference/data-types-semistructured#variant) | [JSON、Tuple、Nested](https://clickhouse.com/docs/en/integrations/data-formats/json) | JSON 类型在 ClickHouse 中是实验性的，它在插入时推断列类型。也可以用 Tuple、Nested 和 Array 显式构造带类型的结构作为替代。 |
| [OBJECT](https://docs.snowflake.com/en/sql-reference/data-types-semistructured#object) | [Tuple、Map、JSON](https://clickhouse.com/docs/en/integrations/data-formats/json) | OBJECT 和 Map 都类似 ClickHouse 中键为 String 的 JSON 类型。ClickHouse 要求值类型一致且强类型，而 Snowflake 使用 VARIANT，意味着不同键的值可以是不同类型。如果 ClickHouse 里需要这种灵活性，可用 Tuple 显式定义层级，或依赖 JSON 类型。 |
| [ARRAY](https://docs.snowflake.com/en/sql-reference/data-types-semistructured#array) | [Array](https://clickhouse.com/docs/en/sql-reference/data-types/array), [Nested](https://clickhouse.com/docs/en/sql-reference/data-types/nested-data-structures/nested) | Snowflake 的 ARRAY 元素使用 VARIANT——一个超类型；而在 ClickHouse 里元素是强类型的。 |
| [GEOGRAPHY](https://docs.snowflake.com/en/sql-reference/data-types-geospatial#geography-data-type) | [Point、Ring、Polygon、MultiPolygon](https://clickhouse.com/docs/en/sql-reference/data-types/geo) | Snowflake 强制指定坐标系（WGS 84），ClickHouse 则在查询时施加。 |
| [GEOMETRY](https://docs.snowflake.com/en/sql-reference/data-types-geospatial#geometry-data-type) | [Point、Ring、Polygon、MultiPolygon](https://clickhouse.com/docs/en/sql-reference/data-types/geo) | |

除此之外，ClickHouse 还提供：

* IP 专用类型 [ipv4](https://clickhouse.com/docs/en/sql-reference/data-types/ipv4) 和 [ipv6](https://clickhouse.com/docs/en/sql-reference/data-types/ipv6)，可能比 Snowflake 的存储更高效。
* [FixedString](https://clickhouse.com/docs/en/sql-reference/data-types/fixedstring)——允许使用固定的字节长度，对哈希很有用。
* [LowCardinality](https://clickhouse.com/docs/en/sql-reference/data-types/lowcardinality)——允许对任意类型做字典编码。适用于基数预期低于 100k 的场景。
* [Enum](https://clickhouse.com/docs/en/sql-reference/data-types/enum)——在 8 位或 16 位范围内高效编码具名值。
* [UUID](https://clickhouse.com/docs/en/sql-reference/data-types/uuid)，用于高效存储 uuid。
* [向量可以表示为 Float32 的 Array](https://clickhouse.com/blog/vector-search-clickhouse-p2)，并配有支持的距离函数。

最后，ClickHouse 有一项独特能力：存储聚合函数的中间[状态](https://clickhouse.com/docs/en/sql-reference/data-types/aggregatefunction)。这个状态是特定于实现的，但它允许把聚合结果存下来供后续查询（配合相应的[合并函数](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators#-state)）。这个特性通常通过物化视图使用，如下所示，它能以极小的存储代价快速加速特定查询——只需存下插入数据上查询的增量结果（更多细节见[这里](https://clickhouse.com/blog/aggregate-functions-combinators-in-clickhouse-for-arrays-maps-and-states#working-with-aggregation-states)）。

想了解 ClickHouse Cloud 的实时分析 [联系我们](https://clickhouse.com/company/contact?loc=snowflake-blog-comparing-and-migrating&utm_source=clickhouse&utm_medium=blog&utm_campaign=snowflake)，或[直接开始使用](https://clickhouse.cloud/signUp?loc=snowflake-blog-comparing-and-migrating-footer&utm_source=clickhouse&utm_medium=blog&utm_campaign=snowflake) ClickHouse Cloud 并获得 300 美元额度。

---

## 总结

1. **架构同源，成本模型不同**：两家都是列式 + 对象存储共享存储，Snowflake 的计费单元是 warehouse（可独立于数据挂起/恢复），ClickHouse Cloud 的单元是与数据绑定的 service（可透明自动扩缩）。前者适合闲置型即席查询，后者适合 7×24 高频摄入的实时负载。
2. **排序键是实时分析的真实分水岭**：ClickHouse 在写入路径上完成排序和稀疏索引构建，成本为零；Snowflake 的 Automatic Clustering 是异步后台任务，消耗 credit 且生效时机不确定，官方明确不建议用于快变表。实时表每天都在写，这个差异会被放大。
3. **估算成本时不要只看单价**：物化视图和 clustering 在 Snowflake 需要更高档位（单价 ×1.5）加不可预测的后台开销；在 ClickHouse 里只有插入时的 CPU/内存开销。做 TCO 对比时要把这部分算进去，否则容易得出相反结论。
4. **迁移路径是经过验证的**：Parquet + External Stage + `s3()` 表函数这条链路适用于 650 亿到 5500 亿行量级；关键的两个 setting 是 `input_format_null_as_default` 和 `input_format_parquet_case_insensitive_column_matching`。
5. **最容易踩的坑是嵌套类型**：Snowflake 会强制把 `VARIANT`/`OBJECT` 输出成 JSON 字符串，迁移时必须用 `JSONExtract` 显式还原为 Tuple，否则要么导入失败、要么丢掉内部类型和由此带来的压缩收益。
6. **适用边界**：如果负载是低频、长时间运行的报表，Snowflake 的 warehouse 挂起机制很划算；一旦数据要支撑面向用户的实时看板，活跃状态的持续计费会成为主要成本项。
