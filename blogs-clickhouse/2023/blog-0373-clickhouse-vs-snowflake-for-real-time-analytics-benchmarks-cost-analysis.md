# ClickHouse 与 Snowflake 的实时分析对比：基准测试与成本分析

> 原文标题：ClickHouse vs Snowflake for Real-Time Analytics - Benchmarks and Cost Analysis
> 原文链接：https://clickhouse.com/blog/clickhouse-vs-snowflake-for-real-time-analytics-benchmarks-cost-analysis
> 发布日期：2023-08-30

---

## 核心要点

- 用一个 6000 亿行级的 PyPI 下载数据集（本次取近三个月子集，**8.74TiB / 70,608 个 Parquet 文件**）对比，ClickHouse Cloud 在生产场景下比 Snowflake **成本效益高 3–5 倍**，查询速度**快 2 倍以上**，压缩率**好 38%**（0.902TiB 对 1.33TiB）。
- 导入数据成本差距最大：Snowflake 批量导入至少比 ClickHouse Cloud **贵 5 倍**；如果把为了让查询有竞争力的聚类也算进导入，Snowflake **贵 27 倍**（$1,103 对 $41）。
- Snowflake 的聚类是「隐性成本」：`(to_date(timestamp), project)` 键聚类耗 **540 分钟、450 credit、$900**；ClickHouse 的 `ORDER BY` 免费，只付增量计算与存储。
- 查询层面：ClickHouse 在「能利用排序键」的热查询上快 **2–3 倍**（尽管 vCPU 更少，177 对 256）；冷查询快 **1.5–2 倍**；但在无法利用排序键的 `GROUP BY` 和全表扫描 `LIKE` 上，Snowflake 平均快约 **30%**。
- Bloom filter 索引让 ClickHouse 在 `LIKE` 类查询上均值快近 **10 倍**、高分位至少 2 倍，而只增加 **81.75MiB** 存储；Snowflake 的等价能力（Search Optimization Service）需要 Enterprise 版且单独计费。
- 生产估算：常态运行的 2X-LARGE Snowflake 每月 **$46,108**（Standard）/ **$69,148**（Enterprise），ClickHouse 708GB 每月 **$14,672**；按同等算力能处理的工作量算，ClickHouse 是 Snowflake 的 **5.5 倍**。

## 导读

这是一篇 2023 年的双系统实测对比，方法论至今仍然值得读：它没有只报倍率，而是把「导入 + 聚类 + 存储 + 查询」四段成本逐项算清，并明确列出了对 Snowflake 不利与本篇未覆盖的部分（多集群仓库、持久化缓存、查询加速服务）。文章先定义应用与数据集，再用 7 组查询覆盖「折线图 / 多序列 / 饼图 / 子项目 / LIKE 模糊匹配 / 缓存」几种真实形态，每一组都给冷热两种结果。最后把基准成本折算成生产账单，并给出「同样的钱能跑多少工作」这个更公平的口径。读完你拿到的不只是「3–5 倍」这个数字，还有它成立与不成立的条件。

---

## 概述

这个 ClickHouse 与 Snowflake 的对比系列由两部分组成，可以独立阅读。两部分是：

* **基准测试与成本分析** —— 本文用一组会支撑一个假想应用的实时分析查询做基准，在两套系统里用多种优化手段执行这些查询，并直接比较成本。
* [**比较与迁移**](blog/clickhouse-vs-snowflake-for-real-time-analytics-comparison-migration-guide) —— 那篇着重梳理 ClickHouse 与 Snowflake 在架构上的异同，并回顾 ClickHouse Cloud 里特别适合实时分析场景的特性。对希望把负载从 Snowflake 迁到 ClickHouse 的用户，我们探讨数据集差异以及迁移数据的手段。

**目录**

- [引言](#introduction)
- [基准测试](#benchmarks)
  - [应用与数据集](#application--dataset)
    - [PyPI 数据集](#pypi-dataset)
    - [拟议的应用](#proposed-application)
  - [假设与限制](#assumptions--limitations)
  - [Schema](#schemas)
    - [ClickHouse](#clickhouse)
    - [Snowflake](#snowflake)
  - [结果](#results)
    - [小结](#summary-1)
    - [数据加载](#data-loading)
    - [存储效率与压缩](#storage-efficiency--compression)
    - [Snowflake 的聚类时间与成本](#clustering-time--costs-in-snowflake)
    - [查询](#querying)
      - [查询 1：每日下载量](#query-1-downloads-per-day)
      - [查询 2：按 Python 版本统计的每日下载量](#query-2-downloads-per-day-by-python-version)
      - [查询 3：按系统统计的每日下载量](#query-3-downloads-per-day-by-system)
      - [查询 4：每个项目的顶层文件类型](#query-4-top-file-type-per-project)
      - [查询 5：按发行版统计的顶层项目](#query-5-top-projects-by-distro)
      - [查询 6：顶层子项目](#query-6-top-sub-projects)
      - [查询 7：每日下载量（带缓存）](#query-7-downloads-per-day-with-cache)
- [成本分析](#cost-analysis)
  - [基础成本](#base-costs)
  - [基准测试成本](#benchmarking-cost)
    - [小结](#summary-2)
    - [假设](#assumptions)
    - [批量数据导入](#bulk-data-load)
    - [聚类成本](#clustering-costs)
    - [存储](#storage)
    - [查询](#queries)
  - [估算生产成本](#estimating-production-costs)
- [结论](#conclusion)

## 引言

本文给出一个实时分析应用的示例，它能够分析 Python 包随时间变化的下载情况。这个应用由 PyPI 数据集驱动，该数据集包含近 6000 亿行。

我们挑出能支撑一个实时应用的典型查询，用这套负载对 ClickHouse 和 Snowflake 做性能基准，并做成本分析——既包括跑基准本身的成本，也包括在生产中持续运行该应用的预估成本。

基于这项分析，我们认为对实时分析场景，ClickHouse 能提供显著优于 Snowflake 的性能与成本表现。我们的结果显示：

* **在生产中，ClickHouse Cloud 的成本效益比 Snowflake 高 3–5 倍。**
* **ClickHouse Cloud 的查询速度比 Snowflake 快 2 倍以上。**
* **ClickHouse Cloud 的数据压缩率比 Snowflake 好 38%。**

复现这项基准分析所需的信息与方法论也公开在 [https://github.com/ClickHouse/clickhouse_vs_snowflake](https://github.com/ClickHouse/clickhouse_vs_snowflake)。

{{< figure src="/images/posts/clickhouse/blog-0373-clickhouse-vs-snowflake-for-real-time-analytics-benchmarks-cost-analysis/01-flow.svg" caption="对比流程：导入、聚类、查询、折算成本四段中，Snowflake 的聚类是 ClickHouse 完全没有的一项开销——540 分钟、450 credit、$900。" >}}

## 基准测试

下面这一节，我们针对拟议应用的查询，比较 ClickHouse 与 Snowflake 的插入与查询性能，以及达到的压缩率。所有测试都使用 us-central-1 的 GCE 实例，因为下面的测试数据集最容易导出到 GCS。

示例中使用的是 ClickHouse Cloud 服务的生产实例，总共 177、240 和 256 个 vCPU。Snowflake 侧我们主要使用 2X-LARGE 或 4X-LARGE 仓库，我们认为它们分别拥有 256 和 512 个 vCPU（业界[普遍理解](https://select.dev/posts/snowflake-warehouse-sizing)是每个节点 8 vCPU、16GiB、200GB 本地存储）——前者是与我们 ClickHouse 集群最接近的配置。虽然某些 Snowflake 配置相对上述 ClickHouse 集群有显而易见的算力优势，但 ClickHouse Cloud 的 `cpu:memory` 比更高（ClickHouse 1:4，Snowflake 1:2），抵消了一部分优势；不过在这项基准里这种抵消并不显著，因为查询不是内存密集型的。

对想复现结果的用户，我们提醒：这些配置在 Snowflake 里测试起来可能很贵——例如把数据集加载进 Snowflake 花了我们约 $1100（已做聚类优化），而在 ClickHouse Cloud 里约 $40。用户可以选择只加载子集来降低成本，和/或只跑有限次数的基准。在 ClickHouse 这边，如果实在无法使用 ClickHouse Cloud，这些示例应该能在同等规模的自管理 ClickHouse 集群上复现。

### 应用与数据集

#### PyPI 数据集

PyPI 数据集目前以 [BigQuery 中的公开表](https://packaging.python.org/en/latest/guides/analyzing-pypi-package-downloads/#id10)形式提供。这个数据集的每一行代表某个用户（通过 pip 或类似方式）对某个 Python 包的一次下载。我们已把这份数据导出为 Parquet 文件，放在公开的 GCS 桶 `gcs://clickhouse_public_datasets/pypi/file_downloads` 里。步骤见[这里](https://pastila.nl/?001e53a9/e2bebfba9b6badf525a355868fdc3463)。该数据集的原始 schema 如下。由于存在嵌套结构，我们选择 Parquet 作为 Snowflake 与 ClickHouse 都支持的最佳导出格式。

![pypi 在 BigQuery 中的结构](https://clickhouse.com/uploads/pypi_big_query_8f8ee544fa.png)

默认情况下，导出文件的大小由 BigQuery 中的分区决定。上述 GCS 目录里 5600 亿行的完整导出是 19TiB Parquet，分成 150 万个文件。这些文件导入 ClickHouse 很容易，但导入 Snowflake 就很麻烦（见下文）。

为了给测试提供一个成本更可行的子集，我们只导出了截至 2023 年 6 月 23 日的最近三个月数据。为了在加载 Parquet 文件时[符合 Snowflake 的最佳实践](https://www.snowflake.com/blog/best-practices-for-data-ingestion/)，我们把目标文件大小定在 100MiB 到 150MiB 之间。为此 BigQuery 要求先复制表并重新分区再导出。按[这里的步骤](https://pastila.nl/?001e53a9/e2bebfba9b6badf525a355868fdc3463)，我们把 8.74TiB 数据导出成 70,608 个文件，平均大小 129MiB。

#### 拟议的应用

为了这次基准分析，我们比较的查询可以用来构建一个简单的分析服务：用户输入包名，就能拿到关于这个包的一组有意思的趋势，最好渲染成图表。这包括但不限于：

1. 随时间的下载量，渲染成折线图。
2. 按 Python 版本统计的随时间下载量，渲染成多序列折线图。
3. 按系统（如 Linux）统计的随时间下载量，渲染成多序列柱状图。
4. 项目的顶层发行版/文件类型，例如 [sdist 或 bdist](https://dev.to/icncsx/python-packaging-sdist-vs-bdist-5ekb)，渲染成饼图或柱状图。

此外，应用可能还允许用户识别：

1. 某项技术的相关子项目的总下载量（如果存在），例如 ClickHouse 的 [`clickhouse-connect`](https://github.com/ClickHouse/clickhouse-connect)。
2. 某个发行版（如 Ubuntu）的顶层项目。

大致效果可能如下：

![pypi 应用示例](https://clickhouse.com/uploads/pypi_app_4f60051974.png)

上面是一个直白的实时应用，有很多可增强的空间。虽然很多实时分析应用比这更复杂，但上面这个已经能让我们相当容易地对查询负载建模。假设我们还允许用户按时间段下钻、图表随之更新，我们就可以评估 Snowflake 和 ClickHouse 在这个应用上的查询性能。

在基准中，我们以最简形式对该负载建模。我们为每张图设计一条 SQL 查询，代表用户把项目名输入搜索框时的初始渲染。随后再用随机生成的时间范围过滤图表，模拟应用的交互使用。为保证公平，两套系统的查询使用相同的日期和项目、按相同顺序执行。我们用单线程依次执行这些查询（关注绝对延迟）。它不测试有并发请求的负载，也不测试系统容量。虽然我们预期 ClickHouse 在高并发负载下表现良好，但要公平地执行这类测试并解读结果会复杂得多。

### 假设与限制

为了让这项基准容易在大量配置上复现、结果也易于解读，我们做了一些假设来限定范围。完整的假设与限制清单见[这里](https://github.com/ClickHouse/clickhouse_vs_snowflake#limitations)，其中最值得注意的是：

* 我们没有评估 [Snowflake 的多集群仓库](https://docs.snowflake.com/en/user-guide/warehouses-multicluster#benefits-of-multi-cluster-warehouses)特性。虽然它不适用于我们的测试负载，但对生产应用扩展吞吐会非常有价值。这种做法有其优点，也与 ClickHouse Cloud 通过增加节点来扩展服务形成对照。
* Snowflake 的持久化缓存带来显著价值。除了对仓库重启鲁棒，这个缓存是完全分布式且独立于仓库的，这保证了很高的缓存命中率。ClickHouse Cloud 虽然有比 Snowflake 更快的查询缓存，但它目前是每节点一份（分布式缓存已在规划中）。
* 我们没有评估 Snowflake 的[查询加速服务](https://docs.snowflake.com/en/user-guide/query-acceleration-service)。这项服务会把特定查询的处理工作卸载到共享计算资源上，代价是显著的[额外成本](https://docs.snowflake.com/en/user-guide/query-acceleration-service#query-acceleration-service-cost)。不过 Snowflake 表示查询加速服务依赖服务器可用性，性能提升可能随时间波动，因此不太适合可复现的基准。

### Schema

#### ClickHouse

我们的 ClickHouse schema 如下：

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
ORDER BY (project, date, timestamp)
```

我们在这里做了若干类型优化，并往 schema 里加了一个物化列 `date`。它不属于原始数据，纯粹是为了在主键和过滤查询里使用。我们把嵌套结构 `file`、`installer`、`implementation` 和 `distro` 表示为具名 tuple。这些是[层次化数据结构](https://docs.snowflake.com/en/user-guide/semistructured-intro#what-is-hierarchical-data)（而不是完全半结构化），因此有可预测的子列。这让我们能对子列施加与根列相同的优化。

所用优化的完整细节见[这里](https://github.com/ClickHouse/clickhouse_vs_snowflake/tree/main/compression)。

#### Snowflake

我们的 Snowflake schema：

```sql
CREATE TRANSIENT TABLE PYPI (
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

Snowflake 不要求 VARCHAR 列指定长度限制，也没有性能或存储上的惩罚，这让声明显著简化。我们通过把表声明为 [TRANSIENT](https://docs.snowflake.com/en/user-guide/tables-temp-transient#transient-tables) 并关闭 time travel（`DATA_RETENTION_TIME_IN_DAYS = 0`）来优化 schema。前者关掉了 Snowflake 的 [fail-safe 特性](https://docs.snowflake.com/en/user-guide/data-failsafe)，该特性为紧急恢复保留数据副本七天，我们的场景不需要，关掉可以降低成本。ClickHouse Cloud 支持备份，提供类似 fail-safe 的功能——这部分已计入存储成本。time travel 特性虽然强大，允许查询历史数据，但对我们的实时分析并不需要。

> 眼尖的读者会注意到上面两个 schema 与原始 BigQuery schema 并不完全一致——后者多一层嵌套，有些列在 `details` 列之下。我们在[导出时去掉了这一层](https://pastila.nl/?001e53a9/e2bebfba9b6badf525a355868fdc3463)，以简化 ClickHouse 和 Snowflake 两侧的 schema。这也让后续查询更简单。

起初我们没有指定聚类键，但在后续实验里、数据加载完成之后我们会设置它。

### 结果

除特别说明，这些测试在 ClickHouse 23.6 上执行；Snowflake 侧在 6 月的头两周执行。

#### 小结

基于基准结果，对这个场景下 Snowflake 与 ClickHouse 的性能对比，我们可以得出以下结论：

* 相比 Snowflake 开启聚类后的最佳压缩，ClickHouse 的压缩率最多好 **38%**。
* 在我们的测试里，Snowflake 的聚类把压缩率最多改善 **45%**。这个特性看起来是查询性能能与 ClickHouse 勉强竞争的必要条件，尤其是在按排序键过滤时。但它的代价显著，因为要由后台进程负责给数据排序。
* 即使 vCPU 数量相当、并且忽略 Snowflake 给数据聚类所需的时间，ClickHouse 的加载速度也**快达 2 倍**。这还假设文件大小对 Snowflake 是最优的——在更小的文件上 Snowflake 似乎表现明显更差。
* 在实时分析里最常见的负载是查询能利用聚类/排序键的那种。在这个场景中，对热查询 ClickHouse 比一个 vCPU 更多（177 对 256）、且配置了等价优化聚类键的 Snowflake 仓库**快 2–3 倍**。这个性能差距在所有测试里都保持，即使按那些 ClickHouse 和 Snowflake 表并未排序/聚类的列做聚合时也是如此。
* 冷查询的差距没那么戏剧化，但 ClickHouse 仍比 Snowflake**快 1.5 到 2 倍**。此外，聚类会带来显著的额外成本。更多细节也见[成本分析](#cost-analysis)。
* Snowflake 的物化视图与 ClickHouse 的 projection 大体可比（限制更多），对查询有明显性能收益。在我们有限的负载里，它们带来的改善比 projection 更大，但即便如此，平均性能仍比 ClickHouse 慢 1.5 倍。
* 对无法有效利用排序/聚类键、被迫扫描更多数据的 `GROUP BY` 查询，Snowflake 比 ClickHouse **快约 30%**。这部分可以归因于更高的 vCPU 数量，也归因于它跨节点分发工作的能力。ClickHouse 里的等价特性 parallel replicas 目前还是实验性的，还有待进一步改进。
* 对需要全表扫描的查询，比如 `LIKE`，Snowflake 的查询性能更一致，95/99 分位更低，但平均性能更高。
* 在 `LIKE` 查询上，ClickHouse 的二级索引性能与 Snowflake 的 Search Optimization Service 相当，热性能更好，冷性能略慢。而这个特性在 ClickHouse 里只增加极小的成本（存储略增），在 Snowflake 里却带来显著开销——见[成本分析](#cost-analysis)。

完整结果详解如下。

#### 数据加载

为了评估 ClickHouse 和 Snowflake 的加载性能，我们用 CPU 与内存资源相当的几种服务和仓库规格做了测试。

数据加载的完整细节和所用命令见[这里](https://github.com/ClickHouse/clickhouse_vs_snowflake/blob/main/README.md#schemas-and-data-loading)。我们对 ClickHouse 和 Snowflake 的插入性能都做了优化。对前者，我们使用了一批聚焦于分发插入、并确保数据以大批次写入的设置。对 Snowflake，我们遵循[官方最佳实践](https://docs.snowflake.com/en/user-guide/data-load-considerations-prepare)，确保 Parquet 文件约 150MiB。

> 为提升 ClickHouse 插入性能，我们按[这里](https://github.com/ClickHouse/clickhouse_vs_snowflake/blob/main/README.md#clickhouse)的说明调整了线程数。这会形成大量 part，必须在后台合并。part 数量过高会负面影响 SELECT 性能，所以我们报告的是把 part 数降到 3000 以下（默认建议总数）所需合并的总时间——相关查询见[这里](https://github.com/ClickHouse/clickhouse_vs_snowflake/tree/main/insert_performance#misc)。这个值才是与 Snowflake 总加载时间相比的量。

| Database | Specification | Number of nodes | Memory per node (GiB) | vCPUs per node | Total vCPUs | Total memory (GiB) | Insert threads | Total time (s) |
|---|---|---|---|---|---|---|---|---|
| Snowflake | 2X-LARGE | 32 | 16 | 8 | 256 | 512 | NA | 11410 |
| Snowflake | 4X-LARGE | 128 | 16 | 8 | 1024 | 2048 | NA | 2901 |
| ClickHouse | 708GB | 3 | 236 | 59 | 177 | 708 | 4 | 15370 |
| ClickHouse | 708GB | 3 | 236 | 59 | 177 | 708 | 8 | 10400 |
| ClickHouse | 708GB | 3 | 236 | 59 | 177 | 708 | 16 | 11400 |
| ClickHouse | 1024GB | 16 | 64 | 16 | 256 | 1024 | 1* | 9459 |
| ClickHouse | 1024GB | 16 | 64 | 16 | 256 | 1024 | 2 | 5730 |
| ClickHouse | 960GB | 8 | 120 | 30 | 240 | 960 | 4 | 6110 |
| ClickHouse | 960GB | 8 | 120 | 30 | 240 | 960 | 8 | 5391 |
| ClickHouse | 960GB | 8 | 120 | 30 | 240 | 960 | 16 | 6133 |

如果比较 2X-LARGE（256 vCPU）与 960GB（240 vCPU）这两个资源相近配置的最佳结果，**在相同 vCPU 数量下，ClickHouse 的插入性能是 Snowflake 的 2 倍以上**。

这项测试的其它观察：

* 在节点更少但每节点 vCPU 更多的集群上（例如 708GB 配置），ClickHouse 完成初始插入操作更快。但随后要花时间把 part 合并到可接受的阈值以下。虽然一个节点上可以同时发生多次 merge，但每节点的总次数是有限的。把资源分散到更多节点（960GB 是 8 个 30 核节点）能允许更多并发 merge，从而更快完成（这类更高规格的配置可以联系支持在 ClickHouse Cloud 中申请）。
* 要达到最大加载性能，Snowflake 需要的文件数要和 vCPU 数一样多。我们推测这是因为 Parquet 文件内部的读取没有并行化，[不像 ClickHouse](https://clickhouse.com/blog/apache-parquet-clickhouse-local-querying-writing-internals-row-groups#parallelized-reads)。这在我们这个数据集上不是问题，但在其它场景下会让插入的扩展变得棘手。
* Snowflake 建议确保 Parquet 文件约 150MiB。完整的 PyPI 数据集包含 150 万个以上的文件和 19TiB，平均文件小得多，只有 13MiB。由于我们并不认为 ClickHouse 会明显受文件大小影响，我们遵循了 Snowflake 推荐的 150MiB。

    _为了测试在小 Parquet 文件上的行为差异，我们把 PyPI 数据集的一个 690 亿行样本导入 ClickHouse 和 Snowflake。这个样本正好是三个月的数据，位于桶 `gs://clickhouse_public_datasets/pypi/file_downloads/2023_may_aug/`，包含 1.06TiB Parquet，分成 109,448 个文件，平均大小 10MiB。虽然 Snowflake 的总加载时间似乎没有明显受这些小文件影响，ClickHouse 反而从中受益，并以约 35% 的优势超过 Snowflake。这项测试是在稍晚的 ClickHouse 23.8 上做的，后续测试确实表明 ClickHouse 在 10MiB 文件上比 150MiB 更快。我们没有测试其它文件大小。完整结果见[这里](https://github.com/ClickHouse/clickhouse_vs_snowflake/tree/main/insert_performance/small_files)。_

* Snowflake 的加载时间随 vCPU 数量呈线性改善。这意味着用户承担的总成本保持不变：4X-LARGE 仓库是 2X-LARGE 成本的两倍，但加载时间是它的一半。用户因此可以在完成后让仓库空闲，承担的总费用相同。ClickHouse Cloud 的新特性 [SharedMergeTree](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates)也确保插入性能随资源线性扩展。虽然上面的基准结果由于执行时间的关系使用的是 ClickHouse 标准 MergeTree，展示 SharedMergeTree 在该数据集上线性扩展的示例结果可见[这里](https://github.com/ClickHouse/clickhouse_vs_snowflake/tree/main/insert_performance/shared_merge_tree)。
* 上面的结果不含 Snowflake 的任何聚类时间。如下文所示，聚类是查询性能能与 ClickHouse 竞争的必要条件。但如果把聚类时间也计入比较，Snowflake 的插入时间会明显高于 ClickHouse——这很难精确测量，因为聚类是异步的，调度也不确定。

这项测试的进一步观察见[这里](https://github.com/ClickHouse/clickhouse_vs_snowflake/tree/main/insert_performance)。

#### 存储效率与压缩

我们前面那个 ClickHouse schema 主要是为最大压缩优化的。如下所示，对 `date` 和 `timestamp` 列施加 delta codec 还能进一步改善，尽管这被证明会在冷查询性能上产生副作用。

默认情况下 Snowflake 的 schema 不含聚类。聚类通过设置聚类键来配置，而聚类键的选择严重影响数据压缩。为了彻底评估 Snowflake 的压缩率，我们测试了多种聚类键，并记录了各自最终的压缩数据总大小，如下所示。

压缩结果以及测量方式的完整细节见[这里](https://github.com/ClickHouse/clickhouse_vs_snowflake/tree/main/compression)。

| Database | ORDER BY/CLUSTER BY | Total size (TiB) | Compression ratio on Parquet |
|---|---|---|---|
| Snowflake | - | 1.99 | 4.39 |
| Snowflake | (to_date(timestamp), project) | 1.33 | 6.57 |
| Snowflake | (project) | 1.52 | 5.75 |
| Snowflake | (project, to_date(timestamp)) | 1.77 | 4.94 |
| Snowflake | (project, timestamp)* | 1.05 | 8.32 |
| ClickHouse | (project, date, timestamp) | 0.902 | 9.67 |
| ClickHouse | (project, date, timestamp) + delta codec | 0.87 | 10.05 |

> 注意我们无法得到 Snowflake 的未压缩大小，因此无法给出与 ClickHouse 类似的压缩率。我们改为计算对 Parquet 的压缩率。

在我们的用例里，Snowflake 的聚类对良好压缩和查询性能都必不可少。为 Snowflake schema 选出的最佳聚类键把数据量减少了 40%。尽管多包含了一个 `date` 列，**ClickHouse 的最佳压缩仍比最优化配置的 Snowflake 好近 20%（0.87TiB 对 1.05TiB）。**

话虽如此，对 Snowflake 而言压缩表现最好的聚类键，并没有带来最好的查询性能。因此 Snowflake 用户面临一个取舍：为压缩（进而为存储成本）优化，还是让查询更快。

我们的基准分析目标是支撑实时分析负载，快速查询至关重要。因此后续基准使用的聚类键是那个更利于查询速度而非压缩的键，同时也遵循 Snowflake 已发布的最佳实践（建议把低基数列放在前面）。这就是 `(to_date(timestamp), project)` 聚类键。

**基于为查询速度优化的配置与 schema，我们的结果显示 ClickHouse Cloud 的压缩比 Snowflake 好 38%（0.902TiB 对 1.33TiB）。**

#### Snowflake 的聚类时间与成本

正如 [Snowflake 文档](https://docs.snowflake.com/en/user-guide/tables-auto-reclustering#credit-usage-and-warehouses-for-automatic-clustering)所述，聚类是有取舍的。它在改善查询性能的同时，会让用户因这个异步服务而被收取 credit。我们尝试记录了上面每种聚类键所需的总 credit（与成本），以及聚类稳定所需的时间。这里的时间是估计值，因为 Snowflake 的 [AUTOMATIC_CLUSTERING_HISTORY 视图](https://docs.snowflake.com/en/user-guide/tables-auto-reclustering#viewing-automatic-clustering-cost)只提供小时级粒度。计算聚类成本的查询见这里。

| CLUSTER BY | Time taken (mins) | Rows clustered | Bytes clustered | Credits used | Total cost (assuming standard) |
|---|---|---|---|---|---|
| (to_date(timestamp), project) | 540 | 53818118911 | 1893068905149 | 450 | $990 |
| (project) | 360 | 41243645440 | 1652448880719 | 283 | $566 |
| (project, to_date(timestamp)) | 180 | 56579552438 | 1315724687124 | 243 | $486 |
| (project, timestamp) | 120 | 50957022860 | 1169499869415 | 149 | $298 |

上表中的时间可以视为插入性能测试之外的额外成本。有效的聚类——即大量字节被实际聚类——在 Snowflake 里似乎会带来可观的 credit 与时间成本。

ClickHouse 里的等价特性（使用 `ORDER BY`）不产生额外费用，而且所有表默认都需要它。ClickHouse 表还能通过 projection 增加额外排序。这种情况下用户只为额外的存储付费。projection 与排序只在插入时排序数据和执行后台 merge 时带来增量计算与内存开销。后台进程使用的 CPU 和内存优先级低于查询，通常利用现有服务上的空闲资源。这些后台操作是否完成不影响查询运行并看到更新后的数据，但会改善后续查询的性能。

#### 查询

我们为每个拟议的可视化模拟一次加载，以评估查询性能。下面总结结果，并给想要复现基准的人附上完整分析的链接。我们假设：

* Snowflake 上聚类已完成，ClickHouse 里 part 数低于 3000。
* 所有查询执行 3 次以获得冷热执行时间。我们把最快的时间视为热结果，最慢的视为冷结果。
* 在 ClickHouse 上执行之前，我们清空任何文件系统缓存，即 `SYSTEM **DROP** FILESYSTEM **CACHE** ON CLUSTER 'default'`。Snowflake 上似乎无法做到这一点，所以我们暂停并恢复仓库。
* 除特别说明，Snowflake 和 ClickHouse 的查询缓存都已禁用。ClickHouse Cloud 的查询缓存默认关闭。Snowflake 的缓存默认开启，必须禁用，即 `ALTER USER <user> SET USE_CACHED_RESULT = false;`。
* 所有查询在计算最近 90 天时都使用一个绝对日期作为数据上界。这让测试可以在任何时间运行，并（在启用时）利用查询缓存。

#### 查询 1：每日下载量

这条查询的结果用于展示选定项目最近 90 天内逐日的下载量。对前 100 个项目，会发出查询计算这个聚合。随后再施加更窄的时间过滤到随机时间段（两个数据库使用相同的随机值），按能产生约 100 个桶的间隔分组（这样图上的点渲染才合理），从而模拟用户下钻。总共 200 条查询。

```sql
SELECT
    toStartOfDay(date),
    count() AS count
FROM pypi
WHERE (project = 'typing-extensions') AND (date >= (CAST('2023-06-23', 'Date') - toIntervalDay(90)))
GROUP BY date
ORDER BY date ASC
```

完整结果、查询与观察见[这里](https://github.com/ClickHouse/clickhouse_vs_snowflake/tree/main/downloads_per_day)。

*仅热查询*

![每日下载量](https://clickhouse.com/uploads/download_per_day_a717039d01.png)

结果小结：

* 聚类对 Snowflake 在实时分析中的性能至关重要，不聚类时平均响应时间超过 7 秒。
* 对资源可比的集群，ClickHouse 在均值上至少比 Snowflake 快 3 倍，在 95 和 99 分位上快 2 倍。
* 只有 177 个 vCPU 的 ClickHouse 甚至超过了 1024 vCPU 的 4X-LARGE Snowflake 仓库。这表明我们这个特定负载无法从进一步并行化中获益，正如 Snowflake 所描述的那样。

#### 查询 2：按 Python 版本统计的每日下载量

这条查询旨在测试多序列折线图（按聚类/主键）的渲染与过滤，图表展示某个项目随时间的下载量。查询按天聚合最近 90 天的下载量，按 Python 次版本（如 `3.6`）分组，并按项目过滤。随后再把更窄的时间过滤施加到随机时间段（两个数据库相同的随机值）以模拟用户下钻。默认使用最流行的 100 个项目，总计 200 条查询。注意这里我们仍然按排序/聚类键中的列过滤，但按一个任意低基数列聚合。

```sql
SELECT
    date AS day,
    concat(splitByChar('.', python)[1], '.', splitByChar('.', python)[2]) AS major,
    count() AS count
FROM pypi
WHERE (python != '') AND (project = 'boto3') AND (date >= (CAST('2023-06-23', 'Date') - toIntervalDay(90)))
GROUP BY
    day,
    major
ORDER BY
    day ASC,
    major ASC
```

完整结果、查询与观察见[这里](https://github.com/ClickHouse/clickhouse_vs_snowflake/tree/main/downloads_per_day_by_python_version)。

这些测试中，我们对 Snowflake 使用聚类键 `to_date(timestamp), project`。综合考虑压缩、冷热性能和初始与下钻查询的响应时间，它表现良好。

![按 Python 版本统计的每日下载量](https://clickhouse.com/uploads/downloads_per_day_by_python_version_da5fc0edf5.png)

**对热查询和冷查询，ClickHouse 都至少比 Snowflake 快 2 倍。**

#### 查询 3：按系统统计的每日下载量

这条查询测试多序列折线图的渲染与过滤，图表展示某个项目随时间在各系统上的情况。这里我们虽然按排序与聚类配置中的列过滤，但按另一个列聚合。这个列与前一个测试类似，但 `system` 列的基数要高得多。测试先聚合最近 90 天逐日下载量，按系统分组并按项目过滤。`system` 列的高基数要求我们按每个项目的前 10 个值过滤，以避免结果过多。这通过一个子查询实现，取得该项目的前 10 个系统，这是在为高基数列渲染多序列折线图时很现实的做法。随后再把更窄的时间过滤施加到随机时间段（两个数据库相同的随机值）。

```sql
SELECT
    date AS day,
    system.name AS system,
    count() AS count
FROM pypi
WHERE (project = 'boto3') AND (date >= (CAST('2023-06-23', 'Date') - toIntervalDay(90))) AND (system IN (
    -- sub query reading top 10 systems for the project
    SELECT system.name AS system
    FROM pypi
    WHERE (system != '') AND (project = 'boto3')
    GROUP BY system
    ORDER BY count() DESC
    LIMIT 10
))
GROUP BY
    day,
    system
ORDER BY
    day ASC,
    count DESC
```

这里的子查询让我们可以比较 projection 与 Snowflake 的等价特性：物化视图。

完整结果、查询与观察见[这里](https://github.com/ClickHouse/clickhouse_vs_snowflake/tree/main/downloads_per_day_by_system)。

*仅热查询*

![按系统统计的下载量](https://clickhouse.com/uploads/donwloads_by_system_8af8723f9e.png)

**这条查询上，ClickHouse 在所有指标上都至少快 2 倍。**

ClickHouse 在冷查询上也以均值至少 1.5 倍的优势超过 Snowflake。

> ClickHouse 在冷查询上除最大耗时外也全面超过 Snowflake，均值快 1.7 倍。结果见[这里](https://github.com/ClickHouse/clickhouse_vs_snowflake/tree/main/downloads_per_day_by_system#results)。

如上所述，识别项目顶层系统的子查询，非常适合在 ClickHouse 里用 projection、在 Snowflake 里用（带聚类的）物化视图来优化。

![带物化视图的按系统下载量](https://clickhouse.com/uploads/downloads_by_system_with_mv_50405c0820.png)

对 ClickHouse，这个优化只把均值改善 10%，但显著影响 95 和 99 分位，分别降低 15% 和 20%。Snowflake 虽然在各指标上获得约 50% 的改善，ClickHouse 仍然快约 1.5 倍。

**在 Snowflake 中部署物化视图的用户应当意识到，它们会带来[显著的额外成本](https://docs.snowflake.com/en/user-guide/views-materialized#materialized-views-cost)。除了需要 Enterprise 计划（把每 credit 成本提高到 $3），它们还需要一个后台服务来维护。这些成本[无法预测](https://docs.snowflake.com/en/user-guide/views-materialized#estimating-and-controlling-costs)，需要实验。ClickHouse Cloud 不为 projection 或物化视图单独收费，不过用户应当测试它们对插入性能的影响，这取决于所用的查询。**

#### 查询 4：每个项目的顶层文件类型

这条查询模拟饼图的渲染与过滤，图表展示某个项目的文件类型。先聚合特定项目最近 90 天按文件类型的下载量，随后再施加更窄的时间过滤到随机时间段。与前几条查询不同，这次时间过滤取整到天粒度，这样我们就能为父查询利用 ClickHouse 和 Snowflake 的物化视图，即按天而不是按秒分组（这等价于主表）。

```sql
SELECT
    file.type,
    count() AS c
FROM pypi
WHERE (project = 'boto3') AND (date >= (CAST('2023-06-23', 'Date') - toIntervalDay(90)))
GROUP BY file.type
ORDER BY c DESC
LIMIT 10
```

完整结果、查询与观察见[这里](https://github.com/ClickHouse/clickhouse_vs_snowflake/tree/main/top_file_type_per_project)。

![每个项目的顶层文件类型](https://clickhouse.com/uploads/top_file_type_per_project_6bfbc55e4e.png)

**对热查询和冷查询，ClickHouse 都至少快 2 倍。** ClickHouse 和 Snowflake 各自的热查询也比冷查询快约两倍。两套系统都受益于时间过滤取整到最近的天，均值性能比之前的测试更快。

由于我们的下钻查询取整到最近的天，这些查询可以容易地转成两种技术里的物化视图。虽然它们不是 Snowflake 与 ClickHouse 中完全等价的特性，但都可以用来存储数据的汇总版本，并在插入时更新。应用这项优化的完整细节见[这里](https://github.com/ClickHouse/clickhouse_vs_snowflake/tree/main/top_file_type_per_project#optimizations)。

物化视图对这条查询的性能有相当影响：

![带物化视图的每个项目顶层文件类型](https://clickhouse.com/uploads/top_file_type_per_project_mv_982fd6fdb2.png)

在 ClickHouse 里，物化视图把冷查询性能改善 2 倍，把热查询改善 4 倍以上——甚至高分位也能跑到个位数毫秒。相反，Snowflake 对冷热查询的改善幅度相近——2 倍对 2 倍。**这使得 ClickHouse 与 Snowflake 之间的查询性能差距更大，前者至少快 3 倍。**

#### 查询 5：按发行版统计的顶层项目

这条查询模拟构建一个饼图，其中过滤使用非主键列（`distro.name`）。它按项目聚合，统计最近 90 天的下载量，并对 `distro.name` 施加过滤。这里我们用前 25 个发行版。对每个发行版，我们再发出后续查询，施加随机时间范围过滤（两个数据库相同）。

这里的重点是按未聚类或未排序的列过滤时的性能。这不是完整的线性扫描，因为我们仍然按 date/timestamp 过滤，但我们预期性能会慢得多。因此这些查询会受益于把计算分发到集群所有节点。在 Snowflake 里这默认就会发生。在 ClickHouse Cloud 里，可以用 parallel replicas 达到同样效果。这个特性让聚合查询的工作可以分散到集群所有节点，从同一个分片读取。该特性虽然还是实验性的，但已在 ClickHouse Cloud 的部分负载中使用，预计很快会正式可用。

```sql
SELECT
    project,
    count() AS c
FROM pypi
WHERE (distro.name = 'Ubuntu') AND (date >= (CAST('2023-06-23', 'Date') - toIntervalDay(90)))
GROUP BY project
ORDER BY c DESC
LIMIT 10
```

完整结果、查询与观察见[这里](https://github.com/ClickHouse/clickhouse_vs_snowflake/tree/main/top_projects_by_distro)。

下面展示在原始 708GB 服务、排序键为 `project, date, timestamp` 的情况下为 ClickHouse 启用 parallel replicas 带来的性能收益。该服务共 177 个 vCPU，分布在 3 个节点上。

![按发行版统计的顶层项目](https://clickhouse.com/uploads/top_project_by_distro_2d84e484c4.png)

**在热和冷两种情况下，启用 parallel replicas 后 ClickHouse Cloud 的查询时间都快约 3 倍。** 这符合预期，因为三个节点都参与了聚合。这展示了 parallel replicas 对需要扫描更多数据的查询有多强大。

在我们之前的查询里，date 和 timestamp 列分别在 ClickHouse 排序键的第 2 和第 3 位（project 第 1 位）——与 Snowflake 不同，那里让 date 在首位更有利。在这个负载里我们没有项目过滤。因此我们用 `date, timestamp` 排序键来优化这个负载，使其与 Snowflake 对齐。

ClickHouse 和 Snowflake 的结果：

![按发行版统计的顶层项目](https://clickhouse.com/uploads/top_projects_by_distro_1963939ec4.png)

对 ClickHouse，最佳性能是用最大的 1024GB 服务、256 个 vCPU 取得的（vCPU 数量与 Snowflake 2X-LARGE 仓库大致相同）。

对这些查询，Snowflake 快约 30%。这可以归因于 parallel replicas 特性的实验性质，它正在积极开发以提升性能。但就本文写作时而言，Snowflake 在那些能分发到多个节点、且需要扫描大量数据的查询上表现良好。

#### 查询 6：顶层子项目

这条查询测试饼图的渲染与过滤，图表展示随时间变化的子项目。子项目是与核心技术相关的项目，例如 `mysql`。它们通过 `project ILIKE %<term>%` 来识别，其中 `<term>` 从一份列表里选取。这份列表通过取名字中带 `-` 的前 20 个前缀得到。例如：

```sql
SELECT splitByChar('-', project)[1] as base
from pypi
GROUP BY base
ORDER BY count() DESC
LIMIT 20
```

这个测试聚合最近 90 天的子项目，按下载量排序并过滤到某个项目关键词。随后再施加更窄的时间过滤到随机时间段，模拟用户查看某个关键词在一段时间内的顶层子项目，然后下钻到特定时间段。

这条查询虽然按 project 列过滤，但由于使用了 `LIKE` 操作符，无法充分利用主键，例如 `project LIKE '%clickhouse%'`。一个 ClickHouse 查询示例：

```sql
SELECT
    project,
    count() AS c
FROM pypi
WHERE (project LIKE '%google%') AND (date >= (CAST('2023-06-23', 'Date') - toIntervalDay(90)))
GROUP BY project
ORDER BY c DESC
LIMIT 10
```

这提供了一个机会来使用 Snowflake 的 [Search Optimization Service](https://docs.snowflake.com/en/user-guide/search-optimization-service#substrings-and-regular-expressions)，它可以用来改善 `LIKE` 查询。我们把它与 ClickHouse 各种[二级索引](https://clickhouse.com/docs/en/optimize/skipping-indexes)做对照，后者可以用来加速这类查询。它们作为跳数索引（skip index）工作，在不读取实际列的情况下过滤数据。更具体地说，为了在这样的场景中展示这项能力，我们对 project 列使用 n-gram bloom filter 索引。

完整结果、查询与观察见[这里](https://github.com/ClickHouse/clickhouse_vs_snowflake/tree/main/top_sub_projects)。

![顶层子项目](https://clickhouse.com/uploads/top_sub_projects_2f9715f79e.png)

我们的测试表明，bloom filter 只为 ClickHouse 的总存储（压缩后）增加了 81.75MiB。即使未压缩，开销也只有 7.61GiB，非常小。

没有 bloom filter 时，Snowflake 和 ClickHouse 在 `LIKE` 查询上表现相近——Snowflake 甚至在 95 和 99 分位上以最多 30% 的优势超过 ClickHouse。

**ClickHouse 的 bloom filter 把均值性能改善近 10 倍，把高分位改善至少 2 倍，热冷查询皆然。**

**加上 bloom filter 后，ClickHouse 在所有指标上都轻松超过 Snowflake，最低 1.5 倍、平均情况 9 倍。** bloom filter 除了极小的存储增长之外不产生额外费用。

Search Optimization Service 显著改善了 Snowflake 的性能。虽然在使用 bloom filter 时，它在热查询平均上仍慢于 ClickHouse，但它在冷查询和 99 分位上更快。不过，正如我们的[成本分析](#cost-analysis)所指出的，这要付出相当大的代价，几乎使其不可行。

#### 查询 7：每日下载量（带缓存）

在之前的测试中，Snowflake 和 ClickHouse 的查询缓存都是关闭的。这对实时分析用例中的查询性能给出了更真实的指示——这些场景里要么查询高度多变（因而造成缓存未命中），要么底层数据在变化（因而让缓存失效）。尽管如此，我们还是评估了各自查询缓存对我们最初那条「每日下载量」查询的性能影响。

```sql
SELECT
    toStartOfDay(date),
    count() AS count
FROM pypi
WHERE (project = 'typing-extensions') AND (date >= (CAST('2023-06-23', 'Date') - toIntervalDay(90)))
GROUP BY date
ORDER BY date ASC
```

完整结果、查询与观察见[这里](https://github.com/ClickHouse/clickhouse_vs_snowflake/tree/main/downloads_per_day#caching-performance)。

![带缓存的每日下载量](https://clickhouse.com/uploads/downloads_by_day_with_cache_d2a7bec563.png)

结果小结：

* 虽然 ClickHouse 的查询缓存带来更快的平均响应时间，但 Snowflake 的值分布更好，95 和 99 分位更低。我们把这归因于 ClickHouse 的缓存是每节点本地的，以及查询的负载均衡。Snowflake 在这里可能受益于服务层有一个独立于节点的分布式缓存。这可能带来略高的平均响应时间，但性能更一致。**在生产场景中，数据变化会在大多数实时分析用例里让这些缓存收益失效。**
* 对冷查询，ClickHouse 受益于更高的 CPU 与内存比，视指标不同比 Snowflake 快 1.5 到 2 倍。

## 成本分析

本节比较 ClickHouse Cloud 与 Snowflake 的成本。为此，我们计算运行基准的成本，考虑数据加载、存储和完成所有查询。这项分析也凸显出：要让 Snowflake 成为对实时分析可行的方案、并在性能上与 ClickHouse Cloud 竞争，需要额外付出多少成本。最后，我们用测试中两个可比的规格为生产服务给出一个简单的成本模型。

**我们的结果表明，ClickHouse Cloud 在每一个维度上都比 Snowflake 更具成本效益。具体来说：**

<u>运行我们的基准</u>：

* <u>数据加载</u>：**Snowflake 加载数据的成本至少比 ClickHouse Cloud 贵 5 倍**。
* <u>查询</u>：**Snowflake 的查询成本至少贵 7 倍**，Snowflake 查询要跑几十秒，而 ClickHouse Cloud 查询在几秒或更短时间内返回。若要达到**相当的查询性能，Snowflake 比 ClickHouse Cloud 贵 15 倍**。

对一个<u>生产系统</u>：

用我们的基准查询来投产生负载的成本，Snowflake 至少比 ClickHouse Cloud 贵 3 倍。若要让 Snowflake 在这些生产负载上达到**与 ClickHouse Cloud 相当的性能，Snowflake 贵 5 倍**。

### 基础成本

ClickHouse 和 Snowflake 服务/仓库的每小时成本如下：

* Snowflake：2X-LARGE——每小时 32 credit。credit 单价取决于版本。除特别说明，我们假设为标准版（每 credit $2），即每小时 $64。
* ClickHouse：708GB、177 核 ClickHouse 服务——每 6 CPU 每小时 $0.6888，即每小时 $20.3196。
* ClickHouse：960GB、240 核 ClickHouse 服务——每 6 CPU 每小时 $0.6888，即每小时 $27.552。

### 基准测试成本

#### 小结

| Database | Bulk Data Loading Cost ($) | Clustering Cost ($) | Storage Cost per month ($) | Cost of Query Benchmark* ($) |
|---|---|---|---|---|
| Snowflake Standard | 203 | 900 | 28.73 | 185.9 |
| Snowflake Enterprise | 304 | 1350 | 28.73 | 378.98 |
| ClickHouse | 41 | 0 | 42.48 | 25.79 |

_* 含聚类_

**对我们的基准而言，ClickHouse Cloud 比 Snowflake 更具成本效益：**

* <u>数据加载</u>：**Snowflake 加载数据的成本至少比 ClickHouse Cloud 贵 5 倍**。如果要用聚类来确保查询性能与 ClickHouse 竞争，额外的成本意味着 Snowflake 的数据加载贵 25 倍。
* <u>查询</u>：**Snowflake 的查询成本至少贵 7 倍**，Snowflake 查询要跑几十秒，而 ClickHouse Cloud 查询在几秒或更短时间内返回。若要达到**相当的查询性能，Snowflake 比 ClickHouse Cloud 贵 15 倍**。

#### 假设

* 我们为 Snowflake 和 ClickHouse 分别选择 2X-LARGE 与 708GB 的仓库/服务规格。它们总核数相当，并在整个基准里沿用。
* 对我们的实时分析用例——提供全球可访问的 Python 包分析——我们假设查询频繁。这意味着任何仓库/服务都不会空闲。
* 为了让性能与 ClickHouse Cloud 可比，测试对 Snowflake 使用 Enterprise 版特性（[物化视图](https://docs.snowflake.com/en/user-guide/views-materialized)或 [Search Optimization Service](https://docs.snowflake.com/en/user-guide/search-optimization-service)），这会提高 Snowflake 的单位成本。这类情况下我们给出 Snowflake 的两种成本——Standard 和 Enterprise。Snowflake 的 Enterprise 版也会影响加载成本，因为单位成本上升。
* 计算查询基准成本时，我们使用表现最好的配置（考虑版本）的结果，计算运行所有查询的总时间，取整到分钟。
* 计算查询成本时，我们用总运行时间乘以该服务的每分钟成本。注意 Snowflake 按秒计费，每次仓库启动有 60 秒最低计费。ClickHouse Cloud 按分钟计量。因此我们不考虑仓库/服务启动与停止所需的时间。
* 对 ClickHouse Cloud 的数据加载，我们使用加载时间最快的服务——960GB 服务，并假设用户在加载完成后会缩容。
* 我们假设 Snowflake 不产生 [Cloud Services Compute 费用](https://docs.snowflake.com/en/user-guide/cost-understanding-overall)。当 Snowflake 使用了[改变定价版本](https://www.snowflake.com/pricing/pricing-guide/)的更高级特性时，我们相应调整每 credit 价格。
* 计算查询成本时，我们使用启用聚类的结果。正如 [`查询 1：每日下载量`](https://clickhouse.com/blog/clickhouse-vs-snowflake-for-real-time-analytics-part-2#query-1-downloads-per-day)的结果所示，不聚类时 Snowflake 的响应时间无法与 ClickHouse 竞争，也不足以支撑实时分析应用。这个负载在未施加聚类键时的[平均响应](https://github.com/ClickHouse/clickhouse_vs_snowflake/tree/main/downloads_per_day#hot-queries)时间**超过 7.7 秒**（2X-LARGE）。作为对照，施加最优聚类键后，ClickHouse（708GB）和 Snowflake 分别是 [0.28 秒和 0.75 秒](https://github.com/ClickHouse/clickhouse_vs_snowflake/tree/main/downloads_per_day#hot-queries)。基于这一对比，后续所有基准都对 Snowflake 施加了聚类。

#### 批量数据导入

我们假设 Snowflake 仓库和 ClickHouse 服务只在数据加载期间活跃，数据插入完成后立即暂停。对 ClickHouse，我们留出时间让 merge 把 part 降到建议上限 3000 以下。

| Database | Specification | Number of vCPUs | Cost per hour ($) | Time for data load (seconds) | Bulk Data load cost ($) |
|---|---|---|---|---|---|
| Snowflake (standard) | 2X-LARGE | 256 | 64 | 11410 | 202 |
| Snowflake (enterprise) | 2X-LARGE | 256 | 96 | 11410 | 304 |
| ClickHouse | 708GB | 177 | 20.3196 | 10400 (174 mins) | 59 |
| ClickHouse | 960GB | 240 | 27.552 | 5391 (90 mins) | 41 |

**在我们的用例里，Snowflake 的数据加载成本比 ClickHouse Cloud 贵 5 倍。**

我们的数据加载使用外部 stage，这不会产生费用。使用 Snowflake 内部 stage 存放文件的用户会产生此处未计入的额外费用。

#### 聚类成本

如上所述，不启用聚类时 Snowflake 的查询性能超过 7 秒——这对实时应用来说太慢了。因此我们的测试和基准都启用聚类，以确保更有竞争力的查询性能。

在 `to_date(timestamp), project` 键上聚类消耗了 450 credit。使用 Standard 版是 $900，使用 Enterprise 特性则是 $1350。在 ClickHouse Cloud 里指定排序键（ClickHouse 的对应特性）不产生额外成本。

**如果我们把 Standard 版的聚类算作数据加载成本的一部分，Snowflake 比 ClickHouse Cloud 贵 27 倍（$900 + $203 = $1103）。这还没考虑 Snowflake 聚类的持续费用——数据在插入后更新时会再次产生。**

> 💡 **译注**：为什么 Snowflake 的聚类必须单独收费，而 ClickHouse 的 `ORDER BY` 可以免费？关键在于两者对「数据在磁盘上是否有序」的处理方式。ClickHouse 是**写入即有序**：每个 part 在落盘的那一刻就按键排好，后台 merge 只是把已排好序的 part 再归并，成本摊在正常的写入路径里。Snowflake 的 micro-partition 是**写入即固化**的，天然无序，聚类只能由一个独立的异步服务在事后重写这些分区——它要读旧数据、重排、写新副本，所以既花时间又花 credit。这也解释了两边的行为差异：Snowflake 聚类完成前查询就已经能跑，只是慢；ClickHouse 的新数据一落盘就是最优布局。

#### 存储

在基准所在的 GCP us-central-1，Snowflake 和 ClickHouse Cloud 的存储收费如下。其它区域可能不同，但我们不认为这在任一侧会占显著比例。Snowflake 和 ClickHouse 都按数据的压缩大小计算。

* ClickHouse —— 每压缩 TB 每月 $47.10
* Snowflake —— 每压缩 TB 每月 $46

注意上面的 ClickHouse 存储成本包含两天备份（每 24 小时一次）。为了与 Snowflake 的保留期可比，我们假设生产中 Snowflake 使用永久表并保留 1 天 time travel。这也默认提供七天 fail-safe 支持。由于我们的数据是不可变、只追加的，我们预期[表内 churn 很低](https://docs.snowflake.com/en/user-guide/tables-storage-considerations#managing-costs-for-large-high-churn-tables)，只需为初始副本之外的 time travel 新数据付增量成本——我们估计这大约是[每 7 天 8%](https://pastila.nl/?03082e70/693c60893b8cf9cb9856b37311dff028)。因此我们为 Snowflake 估算了 1.08 的乘数。

我们假设大多数基准使用了聚类/排序键。用这些费率我们计算出一个月的总成本。

| Database | ORDER BY/CLUSTER BY | Total size (TB) | Cost per TB ($) | Backup multiplier | Cost per month ($) |
|---|---|---|---|---|---|
| Snowflake | (to_date(timestamp), project) | 1.33 | 46* | 1.08 (for time travel) | $66.07 |
| ClickHouse | (project, date, timestamp) | 0.902 | 47.10 | 1 | $42.48 |

_*按需定价_

上述成本表明 Snowflake 的存储贵 1.5 倍。但这假设 Snowflake 使用按需存储定价。如果预先购买存储，每 TB 价格会降到 $20。假设用户能利用这一点，存储总成本估计为 $28.73。

#### 查询

估算 Snowflake 的成本很复杂。Snowflake 一些最快的查询性能依赖非标准特性，比如物化视图和 Search Optimization Service，它们只在 Enterprise 版提供。这把每 credit 成本提高到 $3。这些服务还会产生额外费用，例如物化视图[会产生后台维护成本](https://docs.snowflake.com/en/user-guide/views-materialized#materialized-views-cost)。Snowflake 提供了计算这些成本的手段，例如针对[物化视图](https://docs.snowflake.com/en/user-guide/views-materialized#viewing-costs)。

为估算查询成本，我们使用为每类查询识别出的最佳配置，并假设 Snowflake 2X-LARGE 仓库与 708GB ClickHouse 服务。

因此对 Snowflake 我们计算两种定价——Enterprise 和 Standard。所有计算中，我们使用给定版本下最快配置的总执行时间，并乐观地假设测试完成后仓库立即暂停。对 ClickHouse 的计时，我们向上取整到分钟。

我们不计入主表的初始 Snowflake 聚类费用，假设它已作为数据加载的一部分。但我们确实考虑物化视图的聚类费用。

> 我们忽略启用查询缓存的结果。我们假设生产实例会受变化和更新影响而使缓存失效。在生产中，我们仍然建议为两个数据库启用缓存。由于缓存结果可比，我们不认为这会对成本比例产生有意义的影响。

**ClickHouse**

| Test | Ordering columns | Features used | Cost per hour ($) | Total run time (secs) | Total Cost ($) |
|---|---|---|---|---|---|
| Query1: Downloads per day | project, date, timestamp | - | 20.3196 | 302 | $2.032 |
| Query 2: Downloads per day by Python version | project, date, timestamp | - | 20.3196 | 685 | $4.064 |
| Query 3: Downloads per day by system | project, date, timestamp | Materialized views | 20.3196 | 600 | $3.387 |
| Query 4: Top file type per project | project, date, timestamp | Materialized views | 20.3196 | 56 | $0.339 |
| Query 5: Top projects by distro | project, date, timestamp | - | 20.3196 | 1990 | $11.232 |
| Query 6: Top sub projects | project, date, timestamp | Bloom filters | 20.3196 | 819 | $4.741 |
| Total | | | | 4452 | $25.79 |

**Snowflake Standard**

| Test | Clustering columns | Cost per credit ($) | Cost per hour ($) | Total run time (secs) | Total cost ($) |
|---|---|---|---|---|---|
| Query1: Downloads per day | date, project | 2 | 64 | 635 | $11.28 |
| Query 2: Downloads per day by Python version | date, project | 2 | 64 | 1435 | $25.51 |
| Query 3: Downloads per day by system | date, project | 2 | 64 | 1624 | $28.87 |
| Query 4: Top file type per project | date, project | 2 | 64 | 587 | $10.44 |
| Query 5: Top projects by distro | date, project | 2 | 64 | 1306 | $23.22 |
| Query 6: Top sub projects | date, project | 2 | 64 | 4870 | $86.58 |
| Total | | | | 10457 | $185.9 |

**Snowflake Enterprise**

| Test | Clustering columns | Enterprise Features used | Cost per credit ($) | Cost per hour ($) | Total run time (secs) | Warehouse Cost ($) | Additional charges | Total cost ($) |
|---|---|---|---|---|---|---|---|---|
| Query1: Downloads per day | date, project | - | 2 | 64 | 635 | $11.289 | - | $11.29 |
| Query 2: Downloads per day by Python version | date, project | - | 2 | 64 | 1435 | $25.5111 | - | $25.51 |
| Query 3: Downloads per day by system | date, project | Clustering + Materialized views | 3 | 96 | 901 | $24.027 | 61.5 credits for materialized view = $184.5；5.18 credits for clustering = $15.54 | $224.07 |
| Query 4: Top file type per project | date, project | Clustering + Materialized views | 3 | 96 | 307 | $8.187 | 0.022 credits for clustering = $0.066；无物化视图费用 | $8.25 |
| Query 5: Top projects by distro | date, project | - | 2 | 64 | 1306 | $23.218 | - | $23.22 |
| Query 6: Top sub projects | date, project | Clustering + Search Optimization Service | 3 | 96 | 684 | $18.24 | Search optimization 费用 —— 22.8 credits = $68.4 | $86.64 |
| Total | | | | | 5268 | | | $378.98 |

**对本文的基准测试，Snowflake 的查询成本至少比 ClickHouse Cloud 贵 7 倍。若要让 Snowflake 的查询性能与 ClickHouse Cloud 可比，需要 Enterprise 版特性，这会把 Snowflake 的成本推到比 ClickHouse Cloud 贵 15 倍。**

从上面可以看出，如果使用 Enterprise 特性，Snowflake 的查询成本会迅速滚雪球。虽然它们几乎总能明显改善性能，但运行时间的节省未必总能抵消单位成本的上升。用户因此只能设法找出执行每条查询最划算的方式。相比之下，ClickHouse 的定价很简单——为加速查询的特性没有任何额外收费。

在上述场景中，我们还假设在不需要 Enterprise 特性的测试里仍可使用 Snowflake 的标准定价。这让上面 Snowflake 的结果成本略有降低，但在生产中并不现实——只要使用一个 Enterprise 特性来加速某条查询，就会立刻让 Snowflake 里所有其它查询的成本上升 1.5 倍。要处理这个问题需要复杂配置，可能还要复制数据。

### 估算生产成本

上面的基准成本虽然有助于说明 Snowflake 的成本如何迅速累积，但很难外推到生产场景。

因此，为了一个简单的定价模型，我们做如下假设：

* 我们的仓库和服务会一直运行，没有空闲时间，因为它在持续摄入数据并提供实时查询。
* 虽然完整数据集几乎是 10 倍大小，我们假设 3 个月数据对我们的应用已经足够。
* 2X-LARGE 与 708GB 的仓库/服务在延迟方面提供了足够性能。
* 2X-LARGE 与 708GB 的仓库/服务能够处理生产应用所需的查询并发。
* 2X-LARGE 与 708GB 的仓库/服务不会因新数据写入而受到明显影响。
* 对 Snowflake，我们假设初始加载之后聚类成本不显著（这对 Snowflake 是非常乐观的假设）。
* 这里可以忽略初始数据加载成本，因为仓库/服务会一直运行。

在这些假设下，我们的生产成本就变成存储成本加上运行各仓库与服务的时间。我们为这个场景给出 Snowflake 的两种成本：Standard 和 Enterprise。后者提供的响应时间与 ClickHouse Cloud 更有竞争力，但 Snowflake 的成本要乘 1.5。

对 ClickHouse，我们假设尽可能使用物化视图和 projection——它们不带来可测量的额外成本。

最后，我们也给出 4X-LARGE Snowflake 服务的定价。用户可能忍不住用这个配置而不做聚类。虽然查询会更慢，但 Snowflake 展示了线性扩展——因此查询应该比不聚类的 2X-LARGE 快 4 倍。这个性能也许可以接受，例如 `每日下载量` 测试在 2X-LARGE 上均值 7.7 秒，在 4X-LARGE 上应该不到 2 秒。

| Database | Specification | Compute Cost per hour ($) | Compute Cost per month ($) | Data Storage Cost per month ($) | Total Cost per month ($) |
|---|---|---|---|---|---|
| Snowflake (standard) | 2X-LARGE | 64 | $46,080 | $28.73 | $46,108 |
| Snowflake (Enterprise) | 2X-LARGE | 96 | $69,120 | $28.73 | $69,148 |
| Snowflake (standard) | 4X-LARGE | 256 | $184,320 | $28.73 | $184,348 |
| ClickHouse | 708GB | 20.3196 | $14,630 | $42.48 | $14,672 |

**上面表明，运行一个生产应用，Snowflake 比 ClickHouse Cloud 贵 3 倍以上。若要让两套系统性能可比（通过 Enterprise 版特性），用户用 Snowflake 要比 ClickHouse Cloud 多付 4.7 倍。**

现实中我们预期这个差距要大得多，因为上面的数字忽略了 Snowflake 的额外费用，包括：

* 新数据加入时的聚类费用。为简化定价我们在 Snowflake 侧忽略了这些费用，但我们的基准成本显示它们很显著。用 4X-LARGE 而不做聚类不可行，也不太可能有竞争力，如前所示。
* 如果使用物化视图，Snowflake 维护它们的费用。尤其与聚类叠加时可能相当可观，如我们的基准成本所示。
* 数据传输费用。这些在 Snowflake 里[可能产生](https://docs.snowflake.com/en/user-guide/cost-understanding-data-transfer#snowflake-features-that-incur-transfer-costs)，取决于[涉及的区域](https://docs.snowflake.com/en/user-guide/cost-exploring-data-transfer)。ClickHouse Cloud 不收数据传输费。
* 我们的测试没有产生数据暂存成本，因为我们使用外部 stage，直接从 GCS 桶导入数据。Snowflake 的内部 stage 会[产生费用](https://docs.snowflake.com/en/user-guide/tables-storage-considerations#staged-file-storage-for-data-loading)，某些情况下可能必须使用。ClickHouse Cloud 没有 stage 的概念。

真实场景还有额外限制。在基准了不同系统规格之后，应当决定实际的规模。给定负载的参数对容量规划有直接影响。这些可能是某个时间段内处理某负载的硬性限制，也可能是以低延迟处理若干并行查询的容量。无论如何，都需要在一段时间内完成一定量的工作。

下面是一个例子：如果我们 100% 利用集群时间、一次跑一个基准，每天能完成的工作量差异如何。

| Database | Specification | Total benchmark time (s) | Benchmark runs per day | Compute cost per day | Benchmark runs per $1k |
|---|---|---|---|---|---|
| Snowflake (standard) | 2X-LARGE | 10457 | 8.26 | 1536 | 5.37 |
| Snowflake (Enterprise) | 2X-LARGE | 5268 | 16.40 | 2304 | 7.11 |
| ClickHouse | 708GB | 4452 | 19.40 | 488 | 39.76 |

**上面表明，在相同的计算成本下，ClickHouse 能处理的工作量是 Snowflake 的 5.5 倍。注意如前所述，一旦使用物化视图、聚类这类查询加速特性，Snowflake 的成本会急剧上升。**

## 结论

本文对 Snowflake 与 ClickHouse Cloud 在实时分析上做了全面对比，表明对一个真实的应用，ClickHouse Cloud 在我们的基准里在成本与性能两方面都优于 Snowflake：

* 在生产中，ClickHouse Cloud 的成本效益比 Snowflake 高 3–5 倍。
* ClickHouse Cloud 的查询速度比 Snowflake 快 2 倍以上。
* ClickHouse Cloud 的数据压缩率比 Snowflake 好 38%。

[联系我们](https://clickhouse.com/company/contact?loc=snowflake-blog-benchmark-cost-analysis&utm_source=clickhouse&utm_medium=blog&utm_campaign=snowflake)了解 ClickHouse Cloud 在实时分析上的更多能力。或者[开始使用](https://clickhouse.cloud/signUp?loc=snowflake-blog-benchmark-cost-analysis-footer&utm_source=clickhouse&utm_medium=blog&utm_campaign=snowflake) ClickHouse Cloud，获得 $300 credit。

## 总结

- **成本要按四段算，不能只比查询**：导入、聚类、存储、查询。ClickHouse 与 Snowflake 的差距主要不在查询单价（$20.32/小时 对 $64/小时），而在 Snowflake 必须为「让查询能用」额外付聚类钱（$900）和后台维护钱。
- **聚类是 Snowflake 的结构性税负**：不聚类时查询均值 7.7 秒，不满足实时；聚类后压缩与查询都变好，但 540 分钟、450 credit，而且每次数据更新还会再收一次。ClickHouse 的 `ORDER BY` 是表定义的一部分，不额外收费。
- **Snowflake 并非全面落后**：无法利用排序键的 `GROUP BY`（约快 30%）、全表扫描类 `LIKE`（分位数更稳）这些场景里它表现更好，原因包括跨节点分发工作更成熟——ClickHouse 的 parallel replicas 当时还是实验特性。
- **二级索引是「便宜 10 倍」的那种优化**：n-gram bloom filter 只加 81.75MiB 就让 `LIKE` 均值快近 10 倍；对应的 Snowflake Search Optimization Service 效果也不错，但要求 Enterprise 版且单独计费，几乎抵消收益。
- **引用这类基准要看口径**：单线程顺序执行、不测并发与容量、Snowflake 侧未评估多集群仓库与分布式缓存、ClickHouse 侧按分钟向上取整。这些假设都被作者自己写明了，跨场景套用前应先对照。
- **「每美元能做多少工作」比「每小时多少钱」更有信息量**：同样的计算成本下 ClickHouse 的工作量是 Snowflake 的 5.5 倍，这个指标同时容纳了性能与价格，比单纯比较每小时单价更接近真实决策依据。
