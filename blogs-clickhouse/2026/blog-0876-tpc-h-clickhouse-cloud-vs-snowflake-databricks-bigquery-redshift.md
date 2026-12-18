# 一美分都不到的 TPC-H：ClickHouse Cloud 对比 Snowflake、Databricks、BigQuery 与 Redshift

> 原文标题：TPC-H for less than a cent: ClickHouse Cloud vs. Snowflake, Databricks, BigQuery, and Redshift
> 原文链接：https://clickhouse.com/blog/tpc-h-clickhouse-cloud-vs-snowflake-databricks-bigquery-redshift
> 发布日期：2026-06-03
> 原文作者：Tom Schreiber, Mark Needham, Alexander Gololobov, Andriy Yakovlev and Robert Schulze

---

## 核心要点

- 在 **TPC-H SF100**（100 GB、8.66 亿行、22 条 join 密集型查询）上，单个 **59 核**的 ClickHouse Cloud 节点热跑总耗时 **19.8 秒**，与 Snowflake Large（15.9s）、Databricks（26.4s）、BigQuery 2000 slots（26.2s）、Redshift Serverless 128 RPU（30.7s）处在同一量级。
- 同样 19.8 秒的计算成本只有 **$0.063**；Snowflake Large 更快但贵 2.3 倍（$0.143），Snowflake 4X-Large 快 1.3 倍却贵 **33 倍**（$2.121）。
- 按 `性价比得分 = 计算成本 × 运行时间` 计算，ClickHouse Cloud 排名第一；最接近的两个配置（Snowflake Large、Snowflake Medium）得分约为它的 **2 倍**，Redshift Serverless 差 11 倍，BigQuery On-demand 差 **67 倍**。
- 缩到 **SF10**（8600 万行）时，同一套配置 **2.9 秒**跑完全部 22 条查询，计算成本 **$0.009**——不到一美分。
- 上述结果来自两年 join 工程投入：同样的 SF100 join 负载相对 22.4 版本已快 **26 倍**，其中最近一年在默认设置下又贡献了 **6 倍**。

## 导读

这篇文章回答一个很具体的问题：把 TPC-H 的 22 条 join 查询扔给主流云数据仓库，同样的钱能买到多少性能。ClickHouse 团队用单个 59 核节点去对撞 Snowflake、Databricks、BigQuery 和 Redshift Serverless，既比热跑耗时，也按各家公开计费模型算出成本，最后折算成一个 `成本 × 时间` 的性价比得分。结论是 ClickHouse Cloud 在两个规模因子上都排第一，且 SF10 上全量跑完不到一美分。文中还老实交代了硬件不对等、serverless 会自动扩展、冷启动无法标准化这些方法学细节，读的时候需要带着这些前提看数字。

---

> **TL;DR**：在 TPC-H SF100 上，单个 59 核的 ClickHouse Cloud 节点在原始运行时间上足以与 Snowflake、Databricks、BigQuery 和 Redshift 一较高下，而在性价比上排名第一。在 SF10 上，它跑完全部 22 条查询的成本不到一美分。

## ClickHouse Cloud 加入 TPC-H 对比

我们在 ClickHouse Cloud、Snowflake、Databricks、BigQuery 和 Redshift 上跑完了完整的 [TPC-H](https://clickhouse.com/docs/getting-started/example-datasets/tpch) 工作负载。

在 SF100 下，这是 100 GB 数据、8.66 亿行，以及 22 条 join 密集型分析查询。

结果是：ClickHouse Cloud 在原始运行时间上具备竞争力，并在性价比上排名第一。

在 SF10 下，整个工作负载跑了 2.9 秒，计算成本 $0.009。

不到一美分。

本文展示基准测试结果。配套文章（[链接](https://clickhouse.com/blog/clickhouse-fast-joins)）解释了这些数字背后两年的 join 工程。

## 基准测试设置

所有基准测试脚本、查询和结果文件都在一个公开的 GitHub [仓库](https://github.com/ClickHouse/tpc-h-openhouse)里，结果可以复现和检查。

### 数据集与运行时间测量

主要对比使用 TPC-H SF100：22 条查询、8.66 亿行。

测量运行时间时，我们区分冷跑与热跑：

**冷跑**：我们没有系统地对比冷启动性能。各云数仓的缓存行为不同，且多数不允许用户可靠地重置操作系统层面的 page cache 或按需重启计算资源。由于冷启动条件无法标准化，冷跑结果既不公平也不可复现。

**热跑**：每条查询跑三次，关闭结果缓存，图表取三次中最快的一次。结果缓存关闭，因此基准测量的是查询执行本身，而不是返回之前缓存的结果。

### 参与对比的系统

对于 **ClickHouse Cloud**，我们只用一种固定配置：单个 59 核的 AWS 计算节点。其他系统则选取实用的数据仓库或 serverless 容量配置，硬件最接近的对比我们放在后文讨论。

* **Snowflake**：Small、Medium、Large 和 4X-Large Gen2 [warehouse](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you#snowflake)
* **Databricks (SQL Serverless)**：Small、Medium、Large 和 4X-Large [warehouse](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you#databricks-sql-serverless)
* **BigQuery**：2,000 个 [slot](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you#bigquery)
* **Redshift Serverless**：128 个 [RPU](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you#redshift-serverless)

### 成本计算

成本计算沿用我们此前关于云数仓[计费](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you)和[性价比](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison)的文章中给出的方法。我们把各厂商的公开计费模型套用到实测的查询运行时间上，[对所有系统都假设完美的按秒计费](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison#a-note-on-metering-granularity)，并使用可比的美东区域企业级定价：支持的系统用 AWS `us-east`，BigQuery 用 GCP `us-east`。

在这个设置下，我们先看原始热跑时间。

## TPC-H SF100：原始热跑时间

[TPC-H SF100](https://clickhouse.com/docs/getting-started/example-datasets/tpch) 由 **100 GB 数据**、**8.66 亿行**和 **22 条 join 密集型分析查询**组成。

下图中的每根柱子是 22 条 TPC-H 查询各自三次运行中最快一次的总和。越低越好。

![Blog-JOINS-results.001.png](https://clickhouse.com/uploads/Blog_JOINS_results_001_43c308f4a0.png)

**ClickHouse Cloud** 用 [19.8s](https://github.com/ClickHouse/tpc-h-openhouse/blob/main/clickhouse-cloud/results_sf100/aws.1.236_run_01_sf100.json) 跑完工作负载。

**Snowflake** 在 Small warehouse 上用了 [32.7s](https://github.com/ClickHouse/tpc-h-openhouse/blob/main/snowflake/results_sf100/snowflake_sf100_small_gen2.json)，Medium 上 [22.9s](https://github.com/ClickHouse/tpc-h-openhouse/blob/main/snowflake/results_sf100/snowflake_sf100_medium_gen2.json)，Large 上 [15.9s](https://github.com/ClickHouse/tpc-h-openhouse/blob/main/snowflake/results_sf100/snowflake_sf100_large_gen2.json)，4X-Large 上 [14.7s](https://github.com/ClickHouse/tpc-h-openhouse/blob/main/snowflake/results_sf100/snowflake_sf100_4xl_gen2.json)。

**Databricks** 在 Small warehouse 上用了 [37.3s](https://github.com/ClickHouse/tpc-h-openhouse/blob/main/databricks/results_sf100/databricks_sf100_Small.json)，Medium 上 [40.0s](https://github.com/ClickHouse/tpc-h-openhouse/blob/main/databricks/results_sf100/databricks_sf100_medium.json)，Large 上 [28.9s](https://github.com/ClickHouse/tpc-h-openhouse/blob/main/databricks/results_sf100/databricks_sf100_large.json)，4X-Large 上 [26.4s](https://github.com/ClickHouse/tpc-h-openhouse/blob/main/databricks/results_sf100/databricks_sf100_4xlarge.json)。

**BigQuery** 用 2,000 个 slot 跑出 [26.2s](https://github.com/ClickHouse/tpc-h-openhouse/blob/main/bigquery/results_sf100/results.json)。

**Redshift Serverless** 用 128 个 RPU 跑出 [30.7s](https://github.com/ClickHouse/tpc-h-openhouse/blob/main/redshift/results_sf100/results.json)。

需要注意的是，这些数字背后的计算资源在各系统间并不一致。ClickHouse Cloud 用的是一台 Graviton3 计算节点，59 核、236 GiB 内存。

对 Snowflake 和 Databricks，我们测试了多个 warehouse 规格，以展示运行时间随计算扩展如何变化。与 ClickHouse Cloud 59 核节点最接近的硬件参照是 Snowflake Large Gen2——一般认为它[使用](https://select.dev/posts/snowflake-warehouse-sizing) 64 个 AWS Graviton3 核和 128 GB 内存——以及 Databricks Large，它在文档给出的经典计算平面规格中[对应](https://docs.databricks.com/aws/en/compute/sql-warehouse/warehouse-behavior#sizing-and-cluster-provisioning) 64 个 Intel Xeon E5-2686 v4 核和 488 GiB 内存。我们基准测试用的是 Databricks SQL [Serverless](https://docs.databricks.com/aws/en/getting-started/high-level-architecture#serverless-workspace-architecture)，但官方公布的 warehouse 规格仍是一个有用的参照。

还要注意，采用 serverless 容量模型的系统会自动把查询工作分散到大型预置计算池上：本次基准中 BigQuery 最多用到 2,000 个 [slot](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you#bigquery)，Redshift Serverless 用到 128 个 [RPU](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you#redshift-serverless)。

> 仅用一个 59 核计算节点，**ClickHouse Cloud 在 TPC-H SF100 的原始运行时间上已具备竞争力**，对手包括硬件相当的 64 核 Snowflake 与 Databricks 配置，以及会自动扩展到远超 59 核的大型预置计算池的 serverless 引擎。

## 运行时间只是故事的一半

如上所述，很难直接比较各系统跑 TPC-H SF100 时用掉的算力。

但我们可以直接比较运行这个工作负载的[成本](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison)。

下图保留同样的运行时间柱，并叠加按各厂商公开[计费模型](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you)算出的热跑计算成本。

![Blog-JOINS-results.002.png](https://clickhouse.com/uploads/Blog_JOINS_results_002_b4220f44f7.png)

**ClickHouse Cloud** 用 19.8s 跑完，计算成本 [$0.063](https://github.com/ClickHouse/tpc-h-openhouse/blob/main/clickhouse-cloud/results_enriched_sf100/aws.1.236_run_01_sf100.json)。

**Snowflake** Large 更快，15.9s，但成本 [$0.143](https://github.com/ClickHouse/tpc-h-openhouse/blob/main/snowflake/results_enriched_sf100/snowflake_sf100_large_gen2_enriched.json)。Snowflake 4X-Large 还要更快，14.7s，但成本 [$2.121](https://github.com/ClickHouse/tpc-h-openhouse/blob/main/snowflake/results_enriched_sf100/snowflake_sf100_4xl_gen2_enriched.json)。**Databricks** 从 [$0.087](https://github.com/ClickHouse/tpc-h-openhouse/blob/main/databricks/results_enriched_sf100/databricks_sf100_Small_enriched.json) 到 [$2.714](https://github.com/ClickHouse/tpc-h-openhouse/blob/main/databricks/results_enriched_sf100/databricks_sf100_4xlarge_enriched.json) 不等。**BigQuery** 用 26.2s、[$0.163](https://github.com/ClickHouse/tpc-h-openhouse/blob/main/bigquery/results_enriched_sf100/results_enriched.json) 跑完，**Redshift Serverless** 则是 30.7s、[$0.436](https://github.com/ClickHouse/tpc-h-openhouse/blob/main/redshift/results_enriched_sf100/enriched_results.json)。

下一节把运行时间和成本折叠成单一的性价比得分。

## TPC-H SF100：性价比排名

上一张图把运行时间和成本并排展示。现在我们再把两者合成一个简单的[性价比得分](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison#how-we-measure-overall-cost-performance-ranking)：

`cost-performance score = compute cost × runtime`

越低越好。

这样我们才能回答云基准测试里真正关键的问题：

> 谁能在每一美元上给出最多的 join 性能？

快的系统得分更好，便宜的系统得分更好，慢或贵的系统很快就被甩开。而当某个系统既慢又贵时，两个效应会叠加放大。

> 💡 **译注**：为什么用乘积而不是大多云数仓宣传的「每美元查询数」之类的比值？因为性价比的本质是「跑完这批工作要烧掉多少钱 × 要等多久」，两者都是用户在意的成本：时间成本体现在报表刷新和交互延迟上，而钱是账单。乘积把两件事压成一个有物理意义的量——你可以把它读成「这段时间里这台机器烧掉的美元数」，它对又快又便宜最友好，对既慢又贵惩罚最重。用除法（如 QPS/美元）会让极端便宜但极慢的配置刷出漂亮数字，从而掩盖真实体验。

![Blog-JOINS-results.003.png](https://clickhouse.com/uploads/Blog_JOINS_results_003_cf3d793dd4.png)

![性价比得分是计算成本与运行时间的乘积，越低越好；ClickHouse Cloud 的得分最低，最接近的对比配置约为它的 2 倍。](/images/posts/clickhouse/blog-0876-tpc-h-clickhouse-cloud-vs-snowflake-databricks-bigquery-redshift/01-compare.svg)

**ClickHouse Cloud** 排名第一。

紧随其后的是 **Snowflake** Large 和 Snowflake Medium，两者都差了约 2 倍。**Databricks** Small 和 2,000 slot 的 **BigQuery** 差 3 倍。**Databricks** Large 和 Medium 分别差 5 倍和 6 倍。

在高位端，**Redshift Serverless** 差 11 倍，Snowflake 4X-Large 差 25 倍，Databricks 4X-Large 差 57 倍，BigQuery [On-demand](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you#compute-pricing-3) 差 67 倍。

> ClickHouse Cloud 在 TPC-H SF100 上给出了最好的性价比：总体得分最低，最接近的受测配置也差了约 2 倍。

## TPC-H SF100：逐查询运行时间拆分

为完整起见，这里给出逐查询的运行时间拆分。每根柱子代表 22 条 TPC-H 查询之一，取三次运行中最快的一次。

![Blog-JOINS-results.004.png](https://clickhouse.com/uploads/Blog_JOINS_results_004_71f35d37c4.png)

聚合结果并非由某个异常值拉动。ClickHouse Cloud 在整个查询集合上表现一致地有竞争力。

## 向下扩展：不到一美分的 TPC-H

SF100 是本文的主基准。但往下缩到 SF10，才迎来了标题里的那个瞬间。

在 SF10 下，工作负载包含 **8,600 万行**，同样是 **22 条 join 密集型 TPC-H 查询**。

在同一套 ClickHouse Cloud 配置（单个 59 核计算节点）上，完整的热跑工作负载用了 [2.9s](https://github.com/ClickHouse/tpc-h-openhouse/blob/main/clickhouse-cloud/results_sf10/aws.1.236_run_01_sf10.json)，计算成本 [$0.009](https://github.com/ClickHouse/tpc-h-openhouse/blob/main/clickhouse-cloud/results_enriched_sf10/aws.1.236_run_01_sf10.json)。

![Blog-JOINS-results.005.png](https://clickhouse.com/uploads/Blog_JOINS_results_005_f2a4c0e257.png)

下图把运行时间和成本折叠成单一的性价比得分，用来回答「谁能在每一美元上给出最多的 join 性能？」这个问题。

![Blog-JOINS-results.006.png](https://clickhouse.com/uploads/Blog_JOINS_results_006_84c9e91fa5.png)

在这个规模上，**ClickHouse Cloud** 在两个维度上都赢：它既是最快的受测配置，也是运行成本最低的。**Snowflake** 在性价比上排第二，但仍然差了 **8 倍**。**BigQuery** 差 **12 倍**，**Redshift** Serverless 差 **27 倍**，更大的 Snowflake 和 **Databricks** 配置则落后得多。

> 在 SF10 下，ClickHouse Cloud 用 2.9 秒跑完全部 22 条 TPC-H 查询，成本不到一美分，并以明显优势给出最好的性价比。

## 向上扩展：SF1000 及更高

SF100 的结果体现了 ClickHouse 目前的水平：单个 59 核计算节点，ClickHouse Cloud 在运行时间和性价比上都能与主流云数据仓库抗衡，包括那些使用更大或更弹性算力配置的系统。

但 SF100 不是故事的终点。

在更大的规模因子下，例如 **TPC-H SF1000 及更高**，join 执行需要跨多节点正确扩展。这正是工程团队接下来聚焦的方向，即 ClickHouse Cloud 中针对大型分布式 join 的[多阶段分布式查询执行](https://clickhouse.com/blog/multi-stage-distributed-query-execution-clickhouse-cloud)。

那是下一章。而这一章之所以成立，靠的是过去两年的 join 工程。

## 我们是怎么走到这里的

上面这些结果，是 ClickHouse 两年专注 join 工程的产物。

![Blog-JOINS-results.007.png](https://clickhouse.com/uploads/Blog_JOINS_results_007_7f6820e069.png)

投入一年后，同样的 TPC-H SF100 join 密集型负载已经比 22.4 版本**快 4.4 倍**。一年之后，总体快了 **26 倍**，其中仅最近一年就在默认设置下又贡献了 **6 倍**的提升。

这些进展来自整个技术栈的改进：更快的 hash join、更好的执行计划、相关子查询支持、延迟列复制、runtime filter，以及基于统计信息的 join 重排序。

配套文章（[链接](https://clickhouse.com/blog/clickhouse-fast-joins)）讲述了这些数字背后的工程故事：ClickHouse 如何从「快，但不擅长 join」变成默认就具备竞争力的 join 性能。

> 两年专注的 join 工程让 ClickHouse 在 TPC-H SF100 join 密集型负载上快了 26 倍，正是这一点让这些基准结果得以成立。

---

## 总结

- **性价比得分是本文的核心口径**：`成本 × 时间`，越低越好；它同时惩罚又慢又贵的系统，比单看耗时或单价更接近「每一美元买到多少 join 性能」这个实际问题。
- **ClickHouse 用半量算力进了同一量级**：单个 59 核 Graviton3 节点 19.8s，对位的是 64 核的 Snowflake Large（15.9s）与 Databricks Large（28.9s），以及会自动扩展到 2000 slot / 128 RPU 的 serverless 引擎。
- **便宜不等于快，快也不等于划算**：Snowflake 4X-Large 比 ClickHouse 快 1.3 倍，但成本贵 33 倍，性价比得分差 25 倍；这是「加钱换时间」在性价比口径下反噬的典型。
- **方法学要带着看**：冷跑未做系统对比（云上无法可靠重置 page cache 或按需重启），且各家硬件不对等；结论只对「热跑 + 企业级美东定价 + 按秒计费假设」成立。
- **规模上限仍在推进**：SF100 单节点已经站住，SF1000 及以上需要多阶段分布式查询执行，这是团队下一步的方向。
