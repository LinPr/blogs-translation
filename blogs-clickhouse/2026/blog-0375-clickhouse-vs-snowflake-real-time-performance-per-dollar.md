# 为什么 Snowflake 在实时分析上追不上 ClickHouse Cloud

> 原文标题：Why Snowflake can't match ClickHouse Cloud for real-time analytics
> 原文链接：https://clickhouse.com/blog/clickhouse-vs-snowflake-real-time-performance-per-dollar
> 发布日期：2026-11-20
> 原文作者：Tom Schreiber and Lionel Palacin

---

## 核心要点

- 在持续摄入 **1132 亿行**行情数据、每秒目标 **100 万行**的 CostBench 测试中，ClickHouse Cloud 的端到端「每美元性能」是 Snowflake 的 **412 倍**。
- 三项分解：准备成本 **$28.69 vs $79.42**（2.8×）、归一化查询成本 **$0.05 vs $15.99**（298×）、累计查询运行时间 **1.03 分钟 vs 2.13 小时**（124×）。
- 差距的主因不是单条查询快多少，而是**预聚合的时效性**：ClickHouse 在插入时同步更新汇总，Snowflake 的 serverless 刷新异步进行，平均滞后约 **1.4 分钟**、峰值约 **2 分钟**，查询必须在读取时补齐这段数据。
- Snowflake 的 Interactive Warehouse 有 **5 秒查询超时**，超时后转发到 Gen2 Small 标准仓库，836 次聚合执行中有 **477 次（57%）** 被按回退费率计价。
- 双方的读侧算力都按约 **16 CPU** 对齐，且关闭了查询结果缓存；测试代码与结果全部开源在 [CostBench 仓库](https://github.com/ClickHouse/CostBench/tree/main/full-path-realtime/quotes)。
- 客户侧佐证：Appcues 迁移后 P95 查询延迟从 20 秒以上降到 **2 秒以内**，新数据可查时间从 10 分钟以上降到 **约 5 秒**，分析开销下降 **23%**。

## 导读

实时分析的成本大头往往不在「查询跑了多久」，而在「数据到达之后、能被查询之前，系统做了多少准备工作」。这篇是 CostBench 系列第二部分，用一条完整的全路径基准——从行情数据流式写入、到排序和预聚合、再到四类交互式聚合查询和两类下钻查询——把 ClickHouse Cloud 与 Snowflake 各自推荐的实时栈放在同一套客户端、同一份 schema、同样的摄入速率下跑了一遍。结论是 412 倍的每美元性能差距，但这个数字的拆解比数字本身更有价值：准备成本只差 2.8 倍，真正的分水岭在预聚合能不能跟上写入。读完你能判断自己的实时负载属于哪一类，以及为「让数据可查」这件事该预留多少预算。

---

## TL;DR

实时系统在「让到来的数据变得可查询」这件事上，成本和效率差异极大。
**在本系列中，我们沿着数据从到达、到成为当前答案的完整路径，展示它如何决定准备成本、查询成本与查询运行时间。**

本文中，我们让 **ClickHouse Cloud** 与 Snowflake 各自使用其推荐的实时栈，摄入 1132 亿条行情数据并执行查询。**ClickHouse Cloud 的端到端每美元性能好 412 倍。**

**这是 CostBench 系列的第二部分。**<br/>
其他部分：[方法论](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar) · [Databricks](https://clickhouse.com/blog/clickhouse-vs-databricks-real-time-performance-per-dollar) · [BigQuery](https://clickhouse.com/blog/clickhouse-vs-bigquery-real-time-performance-per-dollar) · [Redshift](https://clickhouse.com/blog/clickhouse-vs-redshift-serverless-real-time-performance-per-dollar) · [ClickHouse Cloud 为何胜出](https://clickhouse.com/blog/why-clickhouse-cloud-wins-at-real-time-analytics)

## 从新鲜数据到快速答案

[实时分析](https://clickhouse.com/blog/selecting-a-real-time-analytical-database)必须在新鲜数据不断涌入的同时保持响应速度。**[CostBench](https://clickhouse.com/blog/costbench-data-warehouse-cost-performance) 直接测试这一点：查询在持续摄入的过程中执行，其结果必须包含刚到达的数据。**高效的准备工作会降低让数据保持[可查询](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#what-makes-data-query-ready)的成本，同时把更少的工作留给查询，从而降低查询成本与运行时间。

列式存储让查询可以跳过未使用的字段；排序让下钻可以跳过无关的行情记录；实时的预聚合让交互式聚合只需求解已经准备好的摘要。下面的动画展示了这条[新鲜数据路径](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#real-time-systems-must-make-fresh-data-query-ready-as-it-arrives)如何随着准备工作跟上或落后，改变留给查询的扫描与聚合工作量。

*（原文此处嵌入交互式动画：[查看](https://clickhouse.com/uploads/costbench_p02_01_frame_fit_20261103_adf440c052.html)）*

CostBench 测量三件事：① 准备成本、② 查询成本、③ 运行时间，再把它们合成一个[端到端每美元性能分数](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#turning-runtime-and-cost-into-performance-per-dollar)。

本文沿着这三条线索走完 ClickHouse 与 Snowflake 的对比，从准备到来的数据一直到返回当前的答案。

## 负载与结果

> 在这个持续摄入负载中，ClickHouse Cloud 的端到端每美元性能比 Snowflake 好 412 倍。

两套系统都使用了各自推荐的实时栈和低延迟摄入路径。CostBench 以**每秒 100 万行**为目标流式写入 1132 亿条股票行情，使用**相互匹配的排序键或聚类键**，并按股票代码做每日**预聚合**。**在整个摄入过程中**，**四类交互式聚合查询**每十分钟执行一次；**两类基于原始行情的下钻查询**每小时执行一次。每次查询都覆盖截至目前已摄入的全部历史，包括刚到达的行情。**读侧算力对齐在约 16 CPU**，并关闭了查询结果缓存。

CostBench 用下图所示的公式计算其**端到端每美元性能分数**：**分数 = （① 准备成本 + ② 归一化查询成本）× ③ 累计查询运行时间。**

*（原文此处嵌入交互式图表：[查看](https://clickhouse.com/uploads/costbench_p02_02_frame_fit_20261103_6e680db5dd.html)）*

准备成本涵盖完整的新鲜数据路径。归一化查询成本按适用的读侧算力费率给实测查询运行时间定价。累计查询运行时间是各次查询耗时之和。**分数越低越好。**

> **我们如何测量 ① ② ③？（点击展开）**
>
> *（原文此处嵌入两张交互式图表：[查看 1](https://clickhouse.com/uploads/costbench_p02_03_frame_fit_20261103_5487e25799.html)、[查看 2](https://clickhouse.com/uploads/costbench_p02_04_frame_fit_20261103_5c05852b70.html)）*
>
> **共用的测试框架**
> 两套系统使用了相同的源文件、schema、行解码器、负载生成器、AWS EC2 m6i.8xlarge 客户端主机、速率控制器、调度器、计时和结果记录器。只有目标端特有的投递适配器不同。[第一部分描述了这套共用方法论](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#how-costbench-keeps-the-comparison-fair)。
>
> **数据集与准备工作**
> 完整的 [NBBO 数据集](https://github.com/ClickHouse/CostBench/tree/main/full-path-realtime/quotes#dataset)包含 1132 亿行窄表数据、12 列。原始表使用 `(sym, t)`，即股票代码与事件时间戳；每日汇总使用 `(sym, day)`，即股票代码与日期。汇总表维护聚合查询所需的计数、求和以及价格最小值和最大值。
>
> **持续负载**
> 客户端以每秒 100 万行的节奏推送新鲜行，同时四类交互式聚合查询每十分钟执行一次、两类下钻每小时执行一次。每次查询都覆盖截至目前已摄入的历史，包括最新的行情。这模拟了新鲜数据被持续生成、并在到达时逐步变得可查询的过程。它测量的是维持这一负载的成本与性能，而不是批量加载或回填既有数据集的速度。
>
> **推荐的栈与规格**
> 两套系统都使用了厂商推荐的低延迟组件，以及同一组准备需求的各自原生实现。ClickHouse Cloud 使用一个 16 CPU、64 GiB 的读节点；Snowflake 使用一个 Small Interactive Warehouse 和一个 Gen2 Small 作为回退，由于 Snowflake 不公开 CPU 数量，两者各按约 16 CPU 处理。这一规格参考了 [SELECT.dev](https://select.dev/posts/snowflake-warehouse-sizing) 和一份[独立的 Gen2 检查](https://medium.com/snowflake-engineering/deep-dive-inside-snowflakes-new-gen2-standard-warehouses-powered-by-aws-graviton3-6aacca73ae2d)。
>
> **① 准备成本**
> 完整的 1132 亿行摄入包含所有计量的摄入与准备工作。ClickHouse 的成本包含其最小可校准高可用摄入服务中的两个 2-CPU 节点。Snowflake 单独计费的 Snowpipe Streaming 和 serverless MV 刷新都计入。
>
> **② 查询成本与 ③ 运行时间**
> 查询成本按适用的读侧费率，给每条被接受的查询的完整客户端可见耗时定价。运行时间在同一持续摄入负载上对这些耗时求和，并按行数对齐。这些归一化查询成本与完整的仓库账单是两回事。下面的查询对比与定价说明给出了被接受的次数、费率和排除项。
>
> **目标速率与实际速率**
> 目标速率意味着 1000 亿行大约需要 28 小时。实测吞吐平均约每秒 86 万行（ClickHouse）和 90 万行（Snowflake）。它们分别在约 32 小时和 31 小时后达到 1000 亿行，在约 37 小时和 35 小时后完成 1132 亿行。客户端的节奏控制、并行流和批处理都瞄准一个精确速率，但无法保证一定能达到。
>
> **报告窗口**
> 单查询延迟图表到 1000 亿行为止。准备成本覆盖完整摄入；累计查询运行时间和成本使用按行数对齐的全部被接受的持续摄入观测。显示的总量做了四舍五入。

ClickHouse Cloud 在全部三个测量分项上都领先：

**① 准备成本：** $28.69 对 $79.42。<br/>
**② 归一化查询成本：** 约 $0.05 对 $15.99。<br/>
**③ 累计查询运行时间：** 1.03 分钟对 2.13 小时。

下面的图表追踪了这些差异在数据到达过程中如何累积。

*（原文此处嵌入交互式图表：[查看](https://clickhouse.com/uploads/costbench_p02_05_frame_fit_20261103_b200390155.html)）*

下面的分数拆解把各个分项合到一起：ClickHouse Cloud **低 3.32 倍的综合准备与归一化查询成本**和**低 124 倍的累计查询运行时间**相乘，得到它整体的每美元性能优势。

*（原文此处嵌入交互式图表：[查看](https://clickhouse.com/uploads/costbench_p02_06_frame_fit_20261103_84950b875a.html)）*

> **定价、公式与 412 倍分数（点击展开）**
>
> **定价基准**
> 测试使用的是 AWS us-east 的 Enterprise 定价：每个 Snowflake credit 3 美元，每个 ClickHouse Cloud compute unit（CU）每小时 0.3903 美元。Snowflake 的 serverless 费用依据其计量历史。下面显示的值做了四舍五入；[被接受的汇总结果](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/t2/charts/run14/full_path_cost_performance_clickhouse_vs_snowflake_wide_summary.json)使用全精度输入。
>
> **① 完整准备成本**
> 覆盖全部 1132 亿行的摄入与准备。
>
> **ClickHouse Cloud：** [2 CU](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/costs/out_t2/ingest.json) × 36.75 小时 × $0.3903/CU-小时 = $28.68705。这包含 HA 摄入服务的两个节点。
>
> **Snowflake 摄入：** [Snowpipe Streaming 处理了 4.6762 TiB](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/costs/out/t2/run14/snowpipe_streaming.json)，按[每未压缩 GB 0.0037 credits 的费率](https://www.snowflake.com/legal-files/CreditConsumptionTable.pdf)计量为 17.71783 credits。未取整的 credits 乘以 3 美元得 $53.15348。摄入时聚类已包含在内；没有使用摄入仓库。
>
> **Snowflake 刷新：** [8.75553 计量 credits](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/costs/out/t2/run14/mv_refresh.json) × $3/credit = $26.26659。准备成本合计：$53.15348 + $26.26659 = $79.42007。
>
> **② 归一化查询成本**
> 每条被接受的查询按其完整客户端可见耗时 × 适用的每秒读侧费率定价。
>
> **ClickHouse Cloud：** 8 CU × $0.3903/CU-小时 ×（[11.361 秒聚合查询](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/costs/out_t2/matched/snowflake_run14/dashboard.json) + [50.466 秒下钻查询](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/costs/out_t2/matched/snowflake_run14/drilldown.json)）÷ 3,600 = $0.05362。
>
> **Snowflake 按 Interactive 定价的部分：**（[946.509 秒聚合](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/costs/out/t2/run14/dashboard.json) + [74.815 秒下钻](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/costs/out/t2/run14/drilldown.json)）× 1.2 credits/小时 × $3/credit ÷ 3,600 = $1.02132。
>
> **Snowflake 按回退仓库定价的部分：** [6,653.660 秒聚合](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/costs/out/t2/run14/dashboard.json) × 2.7 credits/小时 × $3/credit ÷ 3,600 = $14.97074。归一化查询成本合计：$1.02132 + $14.97074 = $15.99207。
>
> **回退边界：** 按耗时作为代理的分配规则，把超过五秒的任务全程计入 Gen2 Small，其余计入 Interactive Small。它排除了常备回退容量、空闲容量、最低计费，以及针对回退计价任务额外收取的 Interactive 费用。这种分配是一种成本模型，而不是对每个任务实际由哪个仓库执行的还原。
>
> **③ 累计查询运行时间**
> **ClickHouse Cloud：** 11.361 秒聚合 + 50.466 秒下钻 = 61.827 秒。
>
> **Snowflake：** 7,600.169 秒聚合 + 74.815 秒下钻 = 7,674.984 秒。
>
> **对比边界**
> ① 覆盖完整摄入。② 和 ③ 使用按行数对齐的被接受持续摄入观测集合：每套系统 209 批 × 4 条聚合查询和 35 批 × 2 条下钻查询。之后摄入结束后的观测和数据库存储不计入。查询成本归一化到被接受的查询工作量，而不是完整的仓库账单。
>
> **最终分数**
> **ClickHouse Cloud：**（$28.68705 + $0.05362）× 61.827 = 1,776.9494。
>
> **Snowflake：**（$79.42007 + $15.99207）× 7,674.984 = 732,286.6479。
>
> **相对分数：** 使用全精度输入，732,286.6479 ÷ 1,776.9494 = 412.103 倍。

---

## 每美元实时性能好 412 倍

这就是 ClickHouse Cloud 在 CostBench 持续负载下相对 Snowflake 的表现。看看它能为你手上的数据做些什么——现在就注册。

[试用 ClickHouse Cloud](https://console.clickhouse.cloud/signUp?loc=blog-cta-3113-412-better-real-time-performance-per-dollar-try-clickhouse-cloud&utm_blogctaid=3113)

---

所有基准代码和结果都在 [CostBench 仓库](https://github.com/ClickHouse/CostBench/tree/main/full-path-realtime/quotes)中。行情数据集需要[单独的数据许可](https://github.com/ClickHouse/CostBench/tree/main/full-path-realtime/quotes#data-source-and-licensing)，因此数据本身不能再分发。

为了解释这个结果，我们将沿着与数据相同的路径走一遍：先准备工作，再是查询服务。

## ClickHouse Cloud 如何准备到来的数据

基准使用了一个专用的 ClickHouse Cloud 摄入服务，配备两个 2-CPU 节点以实现高可用——这是校准过程中能够持续达标的最小 HA 配置。共用的客户端通过每个节点内置的[异步插入](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse)发送行数据。

如下图所示，同样这两个节点在总共四个 CPU 核上完成了 ① 列式存储、② 原始数据排序、③ 有序预聚合，以及后台合并。

*（原文此处嵌入交互式图表：[查看](https://clickhouse.com/uploads/costbench_p02_07_frame_fit_20261103_bcb3654f6f.html)）*

**① 列式存储与 ② 数据排序：** 当摄入节点冲刷其异步插入缓冲区时，它按 [MergeTree](https://github.com/ClickHouse/CostBench/blob/6fb94fd628b100db69bc2bf9f8d6f149eec54601/full-path-realtime/quotes/clickhouse-cloud/create.sql#L7) 表的 `(sym, t)` 键——即股票代码与事件时间戳——对原始行情排序，并写入一个有序的 [data part](https://clickhouse.com/docs/concepts/core-concepts/parts)。

**③ 排序与预聚合：** 与此同时，同一节点在内存中对到来的数据块执行[增量物化视图](https://github.com/ClickHouse/CostBench/blob/6fb94fd628b100db69bc2bf9f8d6f149eec54601/full-path-realtime/quotes/clickhouse-cloud/create.sql#L53)的查询，计算出聚合状态，再按 [AggregatingMergeTree 表](https://github.com/ClickHouse/CostBench/blob/6fb94fd628b100db69bc2bf9f8d6f149eec54601/full-path-realtime/quotes/clickhouse-cloud/create.sql#L53)的 `(sym, day)` 键——即股票代码与日期——对结果排序，然后写入一个包含预聚合数据的有序 data part。

[后台合并](https://clickhouse.com/docs/concepts/core-concepts/merges)会合并两张表中的 part。

> 结果：原始数据与预聚合从同一次被冲刷的插入块[同步推进](https://clickhouse.com/docs/resources/support-center/knowledge-base/materialized-views/are-materialized-views-inserted-asynchronously)，不需要单独的刷新周期。

> **四核摄入服务承担了多少工作量？（点击展开）**
>
> [写入端利用率结果](https://github.com/ClickHouse/CostBench/tree/main/full-path-realtime/quotes/clickhouse-cloud/results_t2/utilization/writer)显示，这个双节点服务在维持摄入的同时还做着后台维护。CPU 使用率维持在可用 4 核中的约 3.1 核，跟踪的内存始终在容量范围内，[后台合并](https://clickhouse.com/docs/merges)每秒处理数百万行，每个分区的最多活跃 part 数维持在 100 左右。
>
> 两个节点都是为了高可用而保留的，因此准备成本包含完整的双节点部署。

接下来我们沿着同样的准备工作，看 Snowflake 是如何做的——在那里，摄入和物化视图刷新运行在相互分离的服务中。

## Snowflake 如何准备到来的数据

基准使用了 [Snowpipe Streaming 的高性能架构](https://docs.snowflake.com/en/user-guide/snowpipe-streaming/data-load-snowpipe-streaming-overview)，它在应用写入与 Interactive Table 之间放置了一个[托管的服务端摄入缓冲区](https://www.snowflake.com/en/blog/engineering/next-gen-snowpipe-streaming-architecture/)。

如下图所示，Snowpipe Streaming 负责 ① 列式存储和 ② 原始数据排序，而一个独立的 serverless 刷新服务负责 ③ 有序预聚合。

*（原文此处嵌入交互式图表：[查看](https://clickhouse.com/uploads/costbench_p02_08_frame_fit_20261103_e17ad14b65.html)）*

**① 列式存储与 ② 数据排序：** Snowpipe Streaming 把行[直接](https://www.snowflake.com/en/developers/guides/interactive-tables-snowpipe-streaming-arcade-lab/)写入一张 [Interactive Table](https://github.com/ClickHouse/CostBench/blob/254400222ce969083b67c61e51cab05a2d707df1/full-path-realtime/quotes/snowflake/t2/setup_streaming.sql#L27)。在 [CLUSTER_AT_INGEST_TIME=TRUE](https://docs.snowflake.com/en/user-guide/snowpipe-streaming/snowpipe-streaming-pipe-object#pre-clustering-data-during-ingestion) 下，它会在写入 [micro-partition](https://docs.snowflake.com/en/user-guide/tables-clustering-micropartitions#what-are-micro-partitions)（Snowflake 的列式存储单元）之前，按共用的 `(sym, t)` 键对到来的行做预聚类。

**③ 排序与预聚合：** 一个由 Snowflake 托管的独立 [serverless 服务](https://docs.snowflake.com/en/user-guide/views-materialized#materialized-views-cost)从该表异步刷新 [Interactive MV](https://github.com/ClickHouse/CostBench/blob/254400222ce969083b67c61e51cab05a2d707df1/full-path-realtime/quotes/snowflake/t2/setup_streaming.sql#L71)。我们把该视图配置了 `(sym, day)` 聚类键，以匹配 ClickHouse 预聚合表的排序键。Snowflake 控制刷新何时运行、使用多少算力；用户既不能配置刷新计划，也不能设定刷新算力的规模。

> 结果：独立的刷新周期会让 Snowflake 的预聚合落后于它的原始数据。

> **为什么选这两条摄入路径，它们各自如何缓冲？（点击展开）**
>
> **同一个摄入问题**
> 应用产生的是小而频繁的写入，这些写入必须被合并成高效的存储写入。本基准测量的是应用直接写表，两套系统都使用服务端缓冲：[Snowpipe Streaming](https://docs.snowflake.com/en/user-guide/snowpipe-streaming/data-load-snowpipe-streaming-overview) 与 [ClickHouse 异步插入](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse)。
>
> **Snowflake 的托管服务**
> 客户端针对 [PIPE 对象](https://docs.snowflake.com/en/user-guide/snowpipe-streaming/snowpipe-streaming-pipe-object)打开 channel。高性能摄入服务负责缓冲、校验、配置好的转换，以及提交行之前的可选预聚类。Snowflake 管理摄入算力，并按未压缩数据量单独计费。
>
> **ClickHouse 的原生路径**
> 启用了 [`async_insert`](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse) 的普通 INSERT 请求会在每个接收节点上缓冲。一个[自适应冲刷超时](https://clickhouse.com/blog/clickhouse-release-24-02#adaptive-asynchronous-inserts)会响应到来的流量。排序、预聚合以及[插入路径上的转换](https://github.com/ClickHouse/CostBench/tree/main/docs/clickhouse-native-ingestion)都在这些节点上执行；专用的 ClickHouse Cloud 摄入服务可以与读取[独立扩缩](https://clickhouse.com/docs/products/cloud/features/infrastructure/warehouses)，同时共享同一份存储数据。
>
> **共用的节奏控制**
> 两个目标端使用相同的 Parquet 源、行解码器、客户端算力、速率控制器和八 worker 并行度。目标端特有的批处理负责让投递适配各自的 API。
>
> **ClickHouse 的批次**
> 客户端通过异步插入发送[每批 3,000 行](https://github.com/ClickHouse/CostBench/blob/254400222ce969083b67c61e51cab05a2d707df1/full-path-realtime/quotes/clickhouse-cloud/_commands.txt#L60)。按该次的[默认缓冲设置](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse)，节点会在三个阈值中最先达到的那个上冲刷：缓冲达到 100 MiB、自适应超时落在 50 毫秒到 1 秒之间、或排队插入查询达到 450 条。
>
> **Snowflake 的批次**
> 每个 worker 通过自己的 channel 调用 `append_row`。针对该配置更早的[流预览证据](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/t2/stream_preview.log)显示，SDK 选择了[文件模式](https://www.snowflake.com/en/blog/engineering/next-gen-snowpipe-streaming-architecture/)，并把调用归组成平均约 61,500 行的 NDJSON 批次。在八个 channel 上，这大约产生每秒 14.6 次文件上传，此外还有服务端进一步的缓冲。
>
> **批次大小的边界**
> 3,000 行和约 61,500 行这两个数字描述的是客户端投递批次。两套系统都在服务端再次缓冲，因此这些数字并不代表最终的存储写入大小。
>
> **重试与恢复**
> Snowpipe Streaming 的 [offset token](https://docs.snowflake.com/en/user-guide/snowpipe-streaming/snowpipe-streaming-channels)记录 channel 已提交的进度。自定义应用取出最后一个 token，映射回自己的源，然后从下一条记录恢复；对于 Kafka 分区，Snowflake 的 Kafka connector 会处理这种映射。ClickHouse 支持针对重试的[插入去重](https://clickhouse.com/docs/concepts/features/operations/insert/deduplicating-inserts-on-retries)，包括[依赖的物化视图](https://clickhouse.com/blog/clickhouse-release-26-01#deduplication-of-asynchronous-inserts-with-materialized-views)。
>
> **[ClickPipes](https://clickhouse.com/docs/integrations/clickpipes/home) 的位置在哪里**
> 这里比较的是应用直接写入。对 Kafka 来说，对应的集成是 Snowflake 的 Kafka connector 和 Kafka ClickPipes；对对象存储文件来说，是[经典 Snowpipe](https://docs.snowflake.com/en/user-guide/snowpipe-streaming/data-load-snowpipe-streaming-overview#snowpipe-streaming-versus-snowpipe)和 Object Storage ClickPipes。那些路径包含一个外部源集成，超出了这里测量的直接写入边界。
>
> **存储背景**
> 在[更早的那套配置](https://clickhouse.com/blog/real-time-analytics-cost-performance-snowflake-vs-clickhouse)中，约 1130 亿行时 Snowflake 的原始 Interactive Table 占用 2.9 TiB，而其标准表占用 701 GiB、ClickHouse 的原始表占用 362 GiB，前者是后两者的约四倍和八倍。这些是更早研究中的占用数据，数据库存储成本不计入本次分数。

## 这对新鲜度与准备成本意味着什么

### 预聚合滞后

ClickHouse 在插入期间更新汇总；Snowflake 则异步刷新。下图展示了由此产生的「原始数据到汇总」滞后：在这套配置下 ClickHouse 为零；Snowflake 绘出的滞后平均约 1.4 分钟，峰值约 2 分钟。

*（原文此处嵌入交互式图表：[查看](https://clickhouse.com/uploads/costbench_p02_09_frame_fit_20261103_9d1e150df8.html)）*

这衡量的是汇总的新鲜度：Snowflake 仍然通过查询时纳入更新的行来返回当前答案。

> **预聚合滞后是如何测量的？（点击展开）**
>
> **Snowflake 序列**
> [MV 滞后序列](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/t2/charts/run14/mv_lag_clickhouse_vs_snowflake_wide_summary.json)使用 2,072 个活跃的一分钟 [`behind_by` 样本](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/t2/mv_latency_20260811T111856Z.jsonl)。轮询时间戳通过在 208 个活跃仪表盘观测之间做线性插值，对齐到原始行数。
>
> **平滑与读数**
> 报告的平均值和最大值来自一个中心化的 61 样本滚动均值：1.372 和 2.033 分钟，四舍五入为 1.4 和 2.0 分钟。显示的曲线在此基础上加了中心化的 11 样本滚动均值和平滑形插值。其交互式读数按选定行数跟随显示曲线。
>
> **ClickHouse 的基线**
> 零线是基准语义上的基线，而不是另外轮询的厂商指标。原始表和[增量物化视图](https://clickhouse.com/docs/resources/support-center/knowledge-base/materialized-views/are-materialized-views-inserted-asynchronously)消费的是同一次被冲刷的插入块，两者之间没有独立的刷新间隔。

> ClickHouse 在摄入期间让预聚合保持最新；Snowflake 的刷新滞后把追赶工作转移到了查询上。

我们会在下面的查询服务对比中审视这部分额外工作；先看下一张图对准备成本的核算。

### 让到来的数据保持可查询的成本

ClickHouse 在引擎内原生完成 ① 列式存储、② 原始数据排序和 ③ 有序预聚合。Snowflake 把同样的工作拆到分别计费的服务上。

{{< figure src="/images/posts/clickhouse/blog-0375-clickhouse-vs-snowflake-real-time-performance-per-dollar/01-preparation.svg" caption="同样的三项准备工作：ClickHouse 在一个摄入服务里串行完成，Snowflake 拆成 Snowpipe Streaming 与独立的 serverless 刷新两个计费单元。" >}}

> 💡 **译注**：准备成本相差 2.8 倍，原因不只是单价。ClickHouse 的排序、预聚合都发生在同一次插入冲刷的临界区里——数据在内存里只过一遍，顺手按 `(sym, t)` 排好写下去，同一个块再喂给增量视图算出 `(sym, day)` 汇总。Snowflake 为了让摄入和刷新能各自伸缩，把这两步拆成了两个服务，于是同一份字节要被序列化、传输、再解析两次，还得额外付一份独立算力的钱。这是「解耦」换来的弹性所必须支付的代价，而不是实现水平的高低。

下图比较了双方累计的准备成本。

*（原文此处嵌入交互式图表：[查看](https://clickhouse.com/uploads/costbench_p02_10_frame_fit_20261103_cfd1a0d04a.html)）*

ClickHouse 的完整摄入服务花费 $28.69。Snowflake 的准备成本合计 $79.42：其中 $53.15 是 Snowpipe Streaming 的列式存储与排序（① ②），$26.27 是通过物化视图刷新实现的有序预聚合（③），约为前者的 2.8 倍。

> ClickHouse 用一个摄入服务同时完成列式存储、排序与预聚合；Snowflake 分别计费的服务成本是它的 2.8 倍。

现在我们把准备好的原始数据和汇总带进查询服务环节。

## ClickHouse Cloud 如何服务查询

有序的原始数据让下钻可以跳过无关的行；预聚合让交互式聚合只需合并已准备好的结果，而不必从单条行情重新计算。下图展示了穿过 ClickHouse Cloud 读服务的两条路径：一个 16 CPU、64 GiB 内存的节点，与 Snowflake Small 仓库估算的 CPU 数相匹配。

*（原文此处嵌入交互式图表：[查看](https://clickhouse.com/uploads/costbench_p02_11_frame_fit_20261103_9cdbaa564c.html)）*

**下钻：** 查询在[事件级 MergeTree 表](https://github.com/ClickHouse/CostBench/blob/6fb94fd628b100db69bc2bf9f8d6f149eec54601/full-path-realtime/quotes/clickhouse-cloud/create.sql#L7)中对有序原始数据做裁剪。按代码过滤——它是 `(sym, t)` 排序键的首列——让读服务可以跳过无关行情。

**交互式聚合：** 查询从 [AggregatingMergeTree 表](https://github.com/ClickHouse/CostBench/blob/6fb94fd628b100db69bc2bf9f8d6f149eec54601/full-path-realtime/quotes/clickhouse-cloud/create.sql#L53)读取[当前的预聚合](https://clickhouse.com/docs/resources/support-center/knowledge-base/materialized-views/are-materialized-views-inserted-asynchronously)，合并一小批每日汇总行中已准备好的计数、求和、最小值和最大值。不需要任何刷新追赶工作。

> 结果：下钻裁剪有序原始数据；交互式聚合读取在摄入期间保持最新的汇总。

Snowflake 使用同样的两条查询路径，只是在汇总落后时需要额外的工作。

## Snowflake 如何服务查询

下图展示 Snowflake 的 Small [Interactive Warehouse](https://docs.snowflake.com/en/user-guide/interactive) 服务这两类负载，估算为 16 CPU 和[约 600 GB](https://docs.snowflake.com/en/user-guide/interactive#choosing-a-size-for-an-interactive-warehouse) 的[本地 SSD](https://medium.com/snowflake/cost-effective-performance-with-snowflake-interactive-warehouses-3892ede05f4c) 缓存。

*（原文此处嵌入交互式图表：[查看](https://clickhouse.com/uploads/costbench_p02_12_frame_fit_20261103_53b15ecfba.html)）*

**下钻：** 查询直接对 [Interactive Table](https://github.com/ClickHouse/CostBench/blob/254400222ce969083b67c61e51cab05a2d707df1/full-path-realtime/quotes/snowflake/t2/setup_streaming.sql#L27) 中的有序原始数据做裁剪。它在摄入时施加的 `(sym, t)` 聚类让查询在按代码过滤时可以跳过无关行情。

**交互式聚合：** 查询打到 [Interactive MV](https://github.com/ClickHouse/CostBench/blob/254400222ce969083b67c61e51cab05a2d707df1/full-path-realtime/quotes/snowflake/t2/setup_streaming.sql#L71)，并在读取时把它的汇总与上次刷新以来新增到 [Interactive Table](https://github.com/ClickHouse/CostBench/blob/254400222ce969083b67c61e51cab05a2d707df1/full-path-realtime/quotes/snowflake/t2/setup_streaming.sql#L27) 的行合并，以此追赶。因此答案仍然包含当前数据。

**超时与回退：** Interactive Warehouse [会取消超过五秒的查询](https://docs.snowflake.com/en/user-guide/interactive#automatically-handling-statement-timeouts)；这个上限只能往低调。我们另外配置了一个 Gen2 Small 标准仓库（同样估算为 16 CPU），通过 Snowflake 的[自动回退机制](https://docs.snowflake.com/en/user-guide/interactive#automatically-handling-statement-timeouts)接收符合条件的超时查询。

> **Snowflake 的追赶与回退路径该如何解读？（点击展开）**
>
> **当前答案契约**
> 对 Interactive MV 的查询会包含自上次刷新以来新增到基表的行。新数据的量在两次刷新之间增长，在刷新追上时收缩，这解释了聚合曲线中上升—重置的形态。
>
> **回退配置**
> 被测的 Interactive Warehouse 使用五秒上限，并为符合条件的查询配置了独立的 Gen2 Small 回退仓库。基准的归一化成本模型用一个基于耗时的代理来定价；它并不能确定每条查询实际由哪个仓库执行。
>
> **归因规则**
> 每条被接受、客户端可见完整耗时严格大于五秒的查询，全程按 Gen2 Small 费率计价。五秒及以下的查询按 Interactive Small 费率计价。恰好五秒仍算 Interactive 计价。每条查询只属于一个桶，回退计价的工作不会额外收取 Interactive 费用。
>
> **实际分配**
> 在 836 次聚合执行中，[477 次（57.1%）](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/costs/out/t2/run14/dashboard.json)超过五秒；[全部 70 次下钻](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/costs/out/t2/run14/drilldown.json)都在五秒及以下。现实中阈值及以下的查询也可能用到回退，因此这个代理可能低估回退量。
>
> **成本排除项**
> 常备回退容量、最低计费、空闲容量，以及回退计价查询可能额外产生的原仓库费用都被排除。全时长计时保留；没有任何查询阶段从延迟或归一化成本中被剔除。下面的定价说明给出了费率和计算过程。

> 结果：下钻裁剪有序原始数据；交互式聚合在汇总落后时于读取阶段追赶。

## 这对查询性能与成本意味着什么

### 基于有序原始数据的下钻

两套系统都在数据到来时对原始数据排序，因此下钻都能裁剪无关数据。[D1 和 D2](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/queries_raw.sql) 直接查询单只股票不断增长的历史：小时级价格汇总，以及一份风险与流动性画像。下图沿这条原始数据路径展开，它绕开了物化视图。

*（原文此处嵌入交互式图表：[查看](https://clickhouse.com/uploads/costbench_p02_13_frame_fit_20261103_c006edf637.html)）*

ClickHouse Cloud 是黄色；Snowflake 是蓝色。

> **查询延迟与累计结果是如何比较的？（点击展开）**
>
> **查询定义**
> [第一部分](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar) [解释了](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#how-costbench-keeps-the-comparison-fair)四类聚合查询 A1–A4 和两类下钻 D1–D2，包括新摄入的行情如何进入它们的结果。两套系统使用相同的查询语义和调度。
>
> **缓存策略**
> 查询结果缓存被关闭，因此每条被测量的查询都真实执行。底层数据缓存允许保持温热。两套系统都使用方法论说明中描述的读侧规格。
>
> **计时**
> 延迟和累计运行时间使用每条查询的完整客户端可见耗时。单查询的中位数、P99 和最大值统计汇总到 1000 亿行为止的未平滑观测。
>
> **延迟图表**
> 每套系统都按自身观测到的行数绘制，而不是按相同的迭代序号或在系统之间插值。聚合趋势使用中心化的七观测滚动中位数；[下钻趋势](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/t2/charts/run14/drilldown_query_latency_clickhouse_vs_snowflake_wide_summary.json)使用中心化的五观测滚动中位数。[聚合图](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/t2/charts/run14/aggregate_query_latency_clickhouse_vs_snowflake_wide_summary.json)保留了仅对 Snowflake 生效的 Tukey 上围栏规则，被排除的点在源数据与汇总中仍有保留。下钻不做离群值过滤。
>
> **交互式读数**
> 图表下方的数值按选定行数跟随显示的趋势。对数刻度让毫秒和秒可以一起阅读；Linear 显示绝对差异。每张图都有独立的播放和行位置控件。
>
> **被接受的累计负载**
> 运行时间与归一化查询成本使用每套系统[209 批四查询聚合和 35 批两查询下钻](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/t2/charts/run14/full_path_cost_performance_clickhouse_vs_snowflake_wide_summary.json)：836 + 70 = 906 次执行。观测按摄入进度对齐。第一个完整数据集的观测属于持续摄入；之后摄入结束的观测被排除。
>
> **累计图**
> 记录的耗时在对齐的行位置上累加，观测之间不做平滑或插值。总量是各次查询耗时之和，而不是摄入经过的时间。其中聚合部分使用维护好的预聚合；后文提到的原始表替代测试不在头条分数之内。

ClickHouse Cloud：

* 中位数 722.5 ms——比 Snowflake 快 1.38 倍
* P99 1.15 s——快 2.06 倍
* 最大值 1.18 s——快 2.17 倍

累计运行时间为 50.47 秒。延迟增长更平缓，在更大数据量下依然更低。

**Snowflake：**

* 中位数 993.5 ms
* P99 2.37 s
* 最大值 2.56 s

累计运行时间为 74.81 秒。随着数据累积延迟上升更陡；[全部 70 次执行都低于五秒的回退阈值](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/costs/out/t2/run14/drilldown.json)。

> **Snowflake 的服务缓存改变了什么？（点击展开）**
>
> **更早的诊断证据**
> Snowflake 把[缓存预热](https://docs.snowflake.com/en/user-guide/interactive#adding-an-interactive-table-to-an-interactive-warehouse)描述为一个非阻塞的后台过程。针对该负载[更早的查询 profile](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/t2/query_stats_drilldowns.csv)显示，在持续摄入期间远端读取为零或可忽略，字节数的中位 100% 由缓存提供。在约 75 MB/s 的摄入速率下，被查询的工作集能放进 Small 约 [600 GB 的缓存](https://docs.snowflake.com/en/user-guide/interactive#choosing-a-size-for-an-interactive-warehouse)，预热也跟得上。这些诊断描述的是更早的那套配置，并不是单独测量本文头条运行的缓存命中率。
>
> **这说明什么**
> 更早的诊断代表了一个对缓存有利的场景。即便相关数据都在本地，读取并过滤不断增长的原始表这项工作依然存在。
>
> **工作集容量**
> 即便是最大的 Interactive Warehouse（4X-Large），其有文档记载的[缓存也只有 44 TB](https://docs.snowflake.com/en/user-guide/interactive#choosing-a-size-for-an-interactive-warehouse)。工作集一旦超过缓存容量，就需要更多远端读取。因此仓库规格同时影响缓存容量和成本。
>
> **预热吞吐**
> Snowflake 记载即使 X-Small 也有约 [300–400 MB/s](https://docs.snowflake.com/en/user-guide/interactive#resuming-and-suspending-an-interactive-warehouse) 的预热吞吐，更大的仓库预热更快。这超过了更早负载约 75 MB/s 的摄入速率。在更高的源速率下，即便总工作集仍能放下，最近到达的数据也可能需要远端读取。
>
> **对规格选择的含义**
> Interactive Warehouse 必须同时按查询触及的数据量和新数据到达的速率来选规格。ClickHouse 的查询路径直接读取有序的 MergeTree 表，不需要一个单独填充的 Interactive Warehouse 服务缓存。

> 在整条下钻负载上，ClickHouse Cloud 整体快 1.48 倍。

### 基于有序预聚合数据的交互式聚合

每日预聚合让 [A1–A4](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/queries_mv.sql) 可以合并已准备好的计数、求和以及价格最小值与最大值。A1–A2 按代码过滤有序汇总；A3–A4 跨全部代码读取。ClickHouse 读取当前汇总；Snowflake 还必须纳入更新的行。下图展示了随数据累积形成的延迟差距。

*（原文此处嵌入交互式图表：[查看](https://clickhouse.com/uploads/costbench_p02_14_frame_fit_20261103_709bb865b0.html)）*

**ClickHouse Cloud：**

* 中位数 13 ms——比 Snowflake 快 801 倍
* P99 42 ms——快 533 倍
* 最大值 111 ms——快 218 倍

累计运行时间为 11.36 秒。

**Snowflake：**

* 中位数 10.41 s
* P99 22.20 s
* 最大值 24.17 s

Snowflake 的锯齿曲线在两次刷新之间随行数累积而上升，在刷新追上时下降。累计运行时间为 2.11 小时。在基准的五秒回退代理下，[836 次执行中有 477 次（57%）](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/costs/out/t2/run14/dashboard.json)按回退费率计价。

> 在整条交互式聚合负载上，ClickHouse Cloud 整体快 669 倍。

### 累计查询成本与运行时间

这些单查询差异会累积：交互式聚合占了差距的大部分。下面的图表合并了两类负载，并用基准的读侧成本模型给实测运行时间定价。

*（原文此处嵌入交互式图表：[查看](https://clickhouse.com/uploads/costbench_p02_15_frame_fit_20261103_a0d93c930f.html)）*

ClickHouse Cloud 累计了 1.03 分钟的查询运行时间，Snowflake 则是 2.13 小时。两者归一化的查询服务成本分别约为 $0.05 和 $15.99。这些是查询工作的归一化成本，不是完整的仓库账单。

> 在整条查询负载上，ClickHouse Cloud 整体快 124 倍，归一化查询成本低 298 倍。

## 来自一线的声音：Appcues

Appcues 从 Snowflake 迁到 ClickHouse Cloud 的经历，在生产环境里印证了同样的全路径效率：更快的查询、更新的数据，以及面向客户仪表盘更低的 analytics 开销。"页面加载时间必须近乎瞬时，"工程副总裁 Chris Brookins 说。他们原先的 Snowflake + Airflow 栈每五到十分钟才汇总一次数据，既延迟了新鲜结果，又多出一套要维护的基础设施。把聚合计算放到插入期间后，团队得以退役其 Airflow 基础设施。

P95 查询延迟从 20 秒以上降到 **2 秒以内**，新到达的事件在**约 5 秒**内即可查询，而此前需要十分钟以上。即便 Appcues 增加了更多负载和功能，analytics 开销仍下降了 **23%**。[阅读 Appcues 的迁移故事](https://clickhouse.com/blog/appcues-customer-engagement-analytics)。

## Snowflake 在实时分析上追不上 ClickHouse Cloud

在新鲜数据持续涌入的过程中，ClickHouse Cloud 在整条负载上全面优于 Snowflake：

**① 准备成本：低 2.8 倍**——涵盖摄入、排序与预聚合。<br/>
**② 归一化查询成本：低 298 倍**——针对相互匹配的查询。<br/>
**③ 累计查询运行时间：低 124 倍**——覆盖两类查询负载。

最后一张图把这些结果合到一起，把综合准备与归一化查询成本对累计查询运行时间作图，随新鲜数据到达推进。

*（原文此处嵌入交互式图表：[查看](https://clickhouse.com/uploads/costbench_p02_16_frame_fit_20261103_e648350aa7.html)）*

越靠上代表总成本越低；越靠右代表累计查询运行时间越长。

> ClickHouse Cloud 在摄入新鲜数据并服务当前答案的同时，实现了 412 倍更好的端到端每美元性能。

最大的服务优势来自交互式聚合。ClickHouse 读取当前汇总；Snowflake 必须把汇总与更新的行合并才能返回当前答案。在摄入期间就把这部分工作做掉，在查询速度和成本上都收到了回报。

这就是为什么 Snowflake 在实时分析上追不上 ClickHouse Cloud。

---

## 总结

1. **「每美元性能」的分母是准备工作，不是查询**：ClickHouse 的准备成本只低 2.8 倍，但归一化查询成本低 298 倍、累计运行时间低 124 倍。差距被 `准备 + 查询成本` 与 `运行时间` 相乘放大成了 412 倍——单看任何一项都会低估这个结构性差异。
2. **同步 vs 异步的预聚合是核心分水岭**：ClickHouse 的增量物化视图消费的是同一次被冲刷的插入块，所以汇总与原始数据天然同步；Snowflake 的 serverless 刷新是独立周期，平均滞后约 1.4 分钟，这段滞后必须在每次查询时用「汇总 + 增量行」的方式补齐，成本就转移到了读侧。
3. **五秒超时机制会放大成本**：Interactive Warehouse 超过五秒就取消并回退到标准仓库，而 57% 的聚合执行落在这个区间，回退费率是 Interactive 的 2.25 倍（2.7 对 1.2 credits/小时）。设计实时看板时，把单查询控制在五秒内不只是性能问题，直接决定账单。
4. **缓存不是万能解**：Snowflake 的 Interactive Warehouse 有明确的缓存容量上限（最大 4X-Large 也只有 44 TB）和预热吞吐上限（约 300–400 MB/s），而工作集和到达速率都会随业务增长。缓存命中率高说明数据在本地，但读取和过滤不断增长的表这项工作本身不会消失。
5. **注意可比性边界**：两套系统的读侧算力都按约 16 CPU 估算对齐，查询结果缓存关闭，且排除数据库存储成本与摄入结束后的观测。因此 412 倍是「同等工作量、同一摄入速率」下的相对值，不是两家的绝对账单之比。
6. **容易踩的坑**：把「客户端批大小」当成「存储写入大小」（两边都还有服务端缓冲）、以及把「归一化查询成本」当成「完整仓库账单」，都会得出错误结论。
