# 为什么 Databricks 在实时分析上比不过 ClickHouse Cloud

> 原文标题：Why Databricks can’t match ClickHouse Cloud for real-time analytics
> 原文链接：https://clickhouse.com/blog/clickhouse-vs-databricks-real-time-performance-per-dollar
> 发布日期：2026-11-20
> 原文作者：Tom Schreiber and Lionel Palacin

---

## 核心要点

- 在持续摄入 **1,132 亿条**股票行情、查询同时运行的情况下，ClickHouse Cloud 的端到端每美元性能比所测 Databricks 栈好 **752 倍**。
- 三个分项全面领先：准备成本 **$28.69 对 $695.60**（24.2 倍），归一化查询成本 **约 $0.05 对 $2.65**（54.2 倍），累计查询耗时 **56.39 秒对 29.10 分钟**（31 倍）。
- 本次比较的查询服务端是 **Databricks Serverless SQL（X-Small）**，处于 Beta 的实时仓库 **Lakehouse//RT 未纳入**（测试工作区拿不到访问权限）。
- Databricks 的预聚合靠独立 serverless 管线增量刷新，观测到的两次刷新完成间隔平均约 **1.8 分钟**、峰值约 **2.0 分钟**；期间查询读到的是上一次刷新快照，可能漏掉已进入原始表的数据。
- 下钻查询差距最大：中位数 **722.5 ms 对 15.99 s**（22.1 倍），因为 ClickHouse 在写入时排序，而 Databricks 的 Liquid clustering 是异步追的。

## 导读

这是 CostBench 系列的第三篇，把同一套方法论套到 Databricks 上：在数据不断涌入、查询必须回答「包括刚到的新数据」的条件下，比较准备、查询与运行时三项成本。它的价值不只是 752 倍这个数字，更在于把 Databricks 的湖仓架构拆成三条独立路径——Zerobus 摄入、Liquid clustering、增量 MV 刷新——并逐条指出延迟与费用从哪来。作者还明确交代了边界：被测的是 Serverless SQL 而非尚在 Beta 的 Lakehouse//RT，两者的延迟与成本画像可能完全不同。读完你能判断这类对比在什么条件下可迁移，以及湖仓架构在「新鲜度」这一维度上的结构性代价。

---

## TL;DR

实时系统在「让新到达的数据变成可查询状态」这件事上，成本与效率差异极大。**在本系列中，我们追踪从数据到达至答案的整条路径**，展示它如何决定准备成本、查询成本与查询运行时。

本文中，我们在流入 1,132 亿条行情并执行查询的同时比较 ClickHouse Cloud 与 Databricks。**ClickHouse Cloud 的端到端每美元性能比所测 Databricks 栈好 752 倍**，后者的汇总可能落后于新到达的数据。

**这是 CostBench 系列的第 3 篇。**<br/>
其他篇目：[方法论](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar) · [Snowflake](https://clickhouse.com/blog/clickhouse-vs-snowflake-real-time-performance-per-dollar) · [BigQuery](https://clickhouse.com/blog/clickhouse-vs-bigquery-real-time-performance-per-dollar) · [Redshift](https://clickhouse.com/blog/clickhouse-vs-redshift-serverless-real-time-performance-per-dollar) · [ClickHouse Cloud 为什么胜出](https://clickhouse.com/blog/why-clickhouse-cloud-wins-at-real-time-analytics)

## 从新鲜数据到快速答案

[实时分析](https://clickhouse.com/blog/selecting-a-real-time-analytical-database)必须在新数据到达时保持速度。**[CostBench](https://clickhouse.com/blog/costbench-data-warehouse-cost-performance) 在持续摄入下测试这一点：查询在数据集增长的过程中运行。** 高效地准备数据，能降低让它保持[可查询状态](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#what-makes-data-query-ready)的成本，并减少留给查询的工作，从而降低查询成本与运行时。

列式存储让查询跳过未使用的字段；排序让下钻跳过不相关的报价；当前可用的预聚合让交互式聚合直接合并已准备好的汇总。下图展示了[新鲜数据路径](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#real-time-systems-must-make-fresh-data-query-ready-as-it-arrives)在「准备跟得上」与「准备落后」时，如何改变留给查询的扫描与聚合工作量。

*（原文此处嵌有一张交互式示意图，展示新鲜数据路径对查询工作量的影响。）*

CostBench 测量 ① 准备成本、② 查询成本、③ 运行时，然后合成一个[端到端每美元性能分数](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#turning-runtime-and-cost-into-performance-per-dollar)。

本文沿着这三项效应走完 ClickHouse–Databricks 的比较，从准备新到达的数据一直到服务查询。

本次比较的查询服务使用 Databricks Serverless SQL。Databricks 新的实时仓库 Lakehouse//RT 目前处于 Beta，未纳入。

## 负载与结果

> **在这个持续摄入的负载中，ClickHouse Cloud 的端到端每美元性能比 Databricks 好 752 倍。**

两个系统都使用各自推荐的低延迟摄入路径与原生准备能力：ClickHouse 的异步插入；Databricks 的 [Zerobus Ingest](https://docs.databricks.com/aws/en/ingestion/zerobus-overview#advantages)、liquid clustering 与增量物化视图。CostBench 以每秒 **100 万行**为目标速率流入 **1,132 亿条**股票市场行情，使用匹配的排序键或聚簇键，并按股票代码做天级预聚合。**在摄入过程中，每十分钟运行四条交互式聚合查询；每小时运行两条下钻查询。** 查询通过原始表或维护好的汇总覆盖不断增长的历史。**读侧算力匹配为 16 CPU**，查询结果缓存被禁用。

CostBench 用下面的公式计算**端到端每美元性能分数**：**Score = (① 准备成本 + ② 归一化查询成本) × ③ 累计查询运行时。**

*（原文此处嵌有一张交互式图表，展示评分公式的组成。）*

准备成本覆盖完整的新鲜数据路径。归一化查询成本按适用的读侧算力单价为记录的查询耗时定价。累计查询运行时是查询耗时之和。**分数越低越好。**

#### 我们是怎么测量 ① ② ③ 的？

*（原文此处另嵌有两张交互式图表。）*

**共享测试框架**

两个系统使用相同的源数据集、schema、负载定义、节奏模型、查询计划与结果格式。目标端特定的适配器负责投递与时序。第 1 篇解释了共享方法论；[Databricks 基准契约](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/databricks/DATABRICKS_BENCHMARK_CONTRACT.md)记录了本 provider 的实现。

**数据集与准备**

完整的 [NBBO 数据集](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes#dataset)包含 113,219,565,734 行窄表、12 列。原始表使用 (sym, t)，即股票代码与事件时间戳；天级汇总使用 (sym, day)，即股票代码与 UTC 日期。汇总表维护聚合查询所需的计数、求和以及价格最小值和最大值。

**持续负载**

新行以每秒 100 万行为目标速率注入，同时聚合查询与下钻查询按十分钟和每小时的计划运行。这模拟的是数据被持续产生、并在到达时即被准备，而不是测量一个已有数据集能被多快地批量加载或回填。Databricks 的 MV 路径保留了其原生快照语义；摄入进度对齐并不意味着两个系统的汇总同样新鲜。

**推荐技术栈与规格**

ClickHouse Cloud 使用一个 16 CPU、64 GiB 的读节点。Databricks 使用 X-Small Serverless SQL warehouse，固定一个 cluster、约 16 个 worker vCPU；该规格并不表示硬件或内存完全相同。[Liquid clustering](https://docs.databricks.com/aws/en/tables/clustering)、[Predictive Optimization](https://docs.databricks.com/aws/en/optimizations/predictive-optimization)与触发的增量 MV 刷新均启用。Lakehouse//RT 在测试工作区不可用，因此被接受的比较使用 [Serverless SQL 基线](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/databricks/REAL_SERVERLESS_BASELINE.md)。

**① 准备成本**

完整摄入包含 ClickHouse 的完整双节点 HA 摄入服务，以及 Databricks 的 Zerobus 摄入、异步聚类与 MV 刷新。Databricks 的摄入与刷新使用分摊的 DBU 用量；聚类使用被接受的 Predictive Optimization DBU 分摊。三者都体现在[准备成本模型](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/databricks/costs/out/serverless_20260918/fresh_data_path.json)中。

**② 查询成本与 ③ 运行时**

每条被接受的查询，其记录耗时按读侧算力单价计价，并计入累计运行时。Databricks 使用 Query History 的总耗时、排除结果拉取；ClickHouse 使用其记录的 runner 耗时。这些归一化成本代表的是被接受的查询工作，而不是完整的仓库账单。下方的查询比较与定价说明详述了计时口径与边界。

**目标速率与实际速率**

Databricks 在约 31.5 小时内完成持久摄入窗口，平均约每秒 100 万行。ClickHouse 在约 36.75 小时内完成摄入，平均约每秒 86 万行。目标速率是共享的，实际进度不同。Databricks 的[最终核对](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/databricks/results/serverless_baseline_full_20260918T170453Z/run_context.json)确认全部 113,219,565,734 行、无重复盈余。持久性确认与表内查询可见性是两个不同的里程碑。

**统计窗口**

单查询延迟图在 1,000 亿行处截止。准备成本覆盖完整的活跃摄入；累计查询成本与运行时使用被接受的活跃摄入期观测，截止于各负载共享的比较基准点。摄入结束后的查询与维护不计入标题分数。展示的总额已做四舍五入。

ClickHouse Cloud 在三个测量分项上全部领先：

**① 准备成本：** $28.69，对比 $695.60。<br/>
**② 归一化查询成本：** 约 $0.05，对比 $2.65。<br/>
**③ 累计查询运行时：** 56.39 秒，对比 29.10 分钟。

下图追踪这些成本与运行时随摄入推进的变化。

*（原文此处嵌有一张交互式图表，展示成本与运行时的累积曲线。）*

下面的分数拆解把两项优势合在一起：**合并的准备与归一化查询成本低 24.3 倍**，乘以**低 31 倍的累计查询运行时**，构成 ClickHouse Cloud 的每美元性能领先。

*（原文此处嵌有一张交互式图表，展示 752× 分数的拆解。）*

#### 定价、公式与 752× 分数

**定价基准**

ClickHouse Cloud 使用每计算单元（CU）每小时 $0.3903。Databricks 使用已记录的 AWS eu-west-1、Premium 公开标价：分摊的摄入与维护 **$0.39/DBU**，Serverless SQL **$0.91/DBU**。[已接受的汇总](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/databricks/results/serverless_baseline_full_20260918T170453Z/charts/full_path_cost_performance_clickhouse_vs_databricks_summary.json)保留全精度；这些是按标价建模的成本，不是对历史账单的还原。

**① 完整准备成本**

这覆盖全部 113,219,565,734 行的活跃摄入，包含必需的准备组件。

**CLICKHOUSE CLOUD**

2 CU × 36.75 小时 × $0.3903/CU-hour = **$28.68705**，包含两个 HA 摄入节点。

**DATABRICKS 摄入**

[分摊的 Zerobus 用量](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/databricks/results/serverless_baseline_full_20260918T170453Z/ingest/zerobus_ingest_allocation.csv)，1,098.9261167 DBU × $0.39 = **$428.58119**。标题数字使用这份被接受的 DBU 分摊，而不是把源端的字节量换算成价格代理。

**DATABRICKS 聚类**

[Predictive Optimization 分摊](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/databricks/results/serverless_baseline_full_20260918T170453Z/ingest/predictive_optimization_allocation.csv)包含 151.8613011 DBU × $0.39 = **$59.22591**。这一项使用 Predictive Optimization 的操作级 DBU 分摊，是建模出来的维护费用，而非已开票金额。

**DATABRICKS MV 刷新**

532.8145064 分摊 DBU × $0.39 = **$207.79766**。摄入、聚类与刷新合计 **$695.60475**，见[被接受的准备成本模型](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/databricks/costs/out/serverless_20260918/fresh_data_path.json)。

**② 归一化查询成本**

每条被接受查询的记录耗时乘以读侧每秒算力单价。这建模的是被接受的工作，排除空闲容量与仓库最低计费。

**CLICKHOUSE CLOUD**

8 CU × $0.3903/CU-hour × (10.312s 聚合 + 46.074s 下钻) ÷ 3,600 = **$0.04890**。

**DATABRICKS SERVERLESS SQL**

X-Small 按 6 DBU/小时 × $0.91/DBU = **$5.46/小时** 计价。聚合工作：613.164s × $5.46/小时 ÷ 3,600 = **$0.92997**。

**DATABRICKS 下钻工作**

1,133.002s × $5.46/小时 ÷ 3,600 = **$1.71839**。归一化查询成本合计：**$2.64835**。

**分摊边界**

Databricks 的摄入与维护被分摊到[生产者活跃窗口](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/databricks/costs/scopes/serverless_20260918.json)，即 2026-09-18 17:04:53 UTC 至 2026-09-20 00:33:42.627 UTC（右端不含）。摄入结束后的维护、校验/控制类 SQL、数据库存储、生产者基础设施、网络费用与仓库空闲/最低计费均排除在外。维护在摄入之后确实被观测到，但这段更晚的工作没有计入本分数。

**③ 累计查询运行时**

ClickHouse：10.312s 聚合 + 46.074s 下钻 = **56.386s**。Databricks：613.164s 聚合 + 1,133.002s 下钻 = **1,746.166s**。

**比较边界**

① 覆盖完整活跃摄入。② 与 ③ 使用 189 个四查询聚合批次与 32 个双查询下钻批次。它们的行数比较基准点与 1,000 亿行的延迟图不同。持久性对齐并不等于确立了相同的查询可见行数或 MV 新鲜度。这是完整的建模准备路径加上归一化查询工作，不是 provider 的完整账单。

**最终分数**

ClickHouse：($28.68705 + $0.04890) × 56.386 = **1,620.30528**。Databricks：($695.60475 + $2.64835) × 1,746.166 = **1,219,265.82646**。比值为 **752.491×**，取整为 **752×**，使用[全精度输入](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/databricks/results/serverless_baseline_full_20260918T170453Z/charts/full_path_cost_performance_clickhouse_vs_databricks_summary.json)。

---

## 每美元实时性能好 752 倍

想看看 ClickHouse 在你的数据上表现如何？几分钟即可上手 ClickHouse Cloud，并获得 $300 免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-3114-752-better-real-time-performance-per-dollar-sign-up&utm_blogctaid=3114)

---

所有基准代码与结果都在 [CostBench 仓库](https://github.com/ClickHouse/CostBench/tree/main/full-path-realtime/quotes)中。股票行情数据集需要[单独的数据许可](https://github.com/ClickHouse/CostBench/tree/main/full-path-realtime/quotes#data-source-and-licensing)，因此数据本身无法再分发。

为解释这个结果，我们沿着与数据相同的路径走：先看准备，再看查询服务。

## ClickHouse Cloud 如何准备新到达的数据

基准使用一个专用 ClickHouse Cloud 摄入服务，配置为**两个 2-CPU 节点以保证高可用**，这是校准时能维持目标速率的最小 HA 配置。共享客户端通过每个节点内置的[异步插入](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse)发送数据行。

下图展示了这些节点如何在**总共四个 CPU 核**上完成 ① 列式存储、② 原始数据排序、③ 有序预聚合，以及后台合并。

*（原文此处嵌有一张交互式示意图，展示两个摄入节点的处理流水线。）*

**① 列存与 ② 排序：** 当某个摄入节点刷新其异步插入缓冲区时，它按 [MergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree) 表的 (sym, t) 键（股票代码与事件时间戳）对原始报价排序，并写出一个有序的[数据 part](https://clickhouse.com/docs/parts)。

**③ 排序并预聚合：** 同一个节点在内存中对这个到达的数据块执行[增量 MV](https://clickhouse.com/docs/materialized-view/incremental-materialized-view) 查询，计算聚合状态，按 [AggregatingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/aggregatingmergetree) 表的 (sym, day) 键对结果排序，然后写出一个含有汇总结果的有序 part。

[后台合并](https://clickhouse.com/docs/merges)会把两张表中的 part 归并起来。

> 结果：原始数据与预聚合从同一个被刷新的插入数据块出发、[同步前进](https://clickhouse.com/docs/resources/support-center/knowledge-base/materialized-views/are-materialized-views-inserted-asynchronously)，不需要独立的刷新周期。

{{< figure src="/images/posts/clickhouse/blog-0369-clickhouse-vs-databricks-real-time-performance-per-dollar/01-flow.svg" caption="两侧要做的是同样三步准备，但 ClickHouse 在写入路径内一次完成，Databricks 拆成 Zerobus 摄入、Predictive Optimization 聚类、独立 serverless MV 刷新三个服务各自计费。" >}}

#### 这个四核摄入服务承担了多少工作？

[ClickHouse 写入端利用率结果](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/results_t2)显示，摄入与后台维护是并行进行的。CPU 使用率保持在 4 个可用核中的约 3.1 核，追踪到的内存始终在容量之内，后台合并每秒处理数百万行，每个分区的最大活跃 part 数保持在 100 左右。这些诊断数据描述的是本次比较复用的 ClickHouse 源端运行。

两个节点都保留用于高可用，因此准备成本包含完整的双节点部署。

现在沿着同样三项准备任务去看 Databricks——在那里，摄入、聚类与 MV 刷新由彼此独立的服务完成。

## Databricks 如何准备新到达的数据

基准使用 [Zerobus Ingest](https://docs.databricks.com/aws/en/ingestion/zerobus-ingest)，这是 Databricks 把数据行直接推送进 Delta 表的托管路径，底层走 Arrow Flight 流。

如下图所示，Zerobus 负责 ① 列式存储；异步的 serverless 聚类负责 ② 原始数据排序；独立的 serverless MV 管线负责 ③ 预聚合。

*（原文此处嵌有一张交互式示意图，展示 Databricks 三条彼此独立的准备路径。）*

**① 列存：** Zerobus 缓冲到达的行，并写入由列式 Parquet 文件支撑的托管 Delta 表。持久性确认表示 Zerobus 已持久接受数据，但不保证数据在表中立即可见。

**② 排序：** 原始表在 (sym, t) 上使用 [liquid clustering](https://docs.databricks.com/aws/en/tables/clustering)，与 ClickHouse 的排序键对应。[Predictive Optimization](https://docs.databricks.com/aws/en/optimizations/predictive-optimization)在 serverless 算力上异步执行聚类，因此新发布的文件可能在其布局工作完成之前就被查询。

**③ 排序并预聚合：** 一条独立的 [serverless 管线](https://docs.databricks.com/aws/en/ldp/dbsql/materialized)增量刷新天级汇总，按 (sym, day) 聚类。[被测定义](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/databricks/create_full_serverless_baseline_r3_20260918.sql)使用 REFRESH POLICY INCREMENTAL STRICT 与 TRIGGER ON UPDATE AT MOST EVERY INTERVAL 1 MINUTE。该触发器使用 Databricks [支持的最小间隔 1 分钟](https://docs.databricks.com/gcp/en/ldp/dbsql/schedule-refreshes#trigger-on-update)；它限制的是刷新启动频率，而非完成时间。

#### 为什么选这些摄入路径，它们是如何缓冲的？

**同一个摄入问题**

应用产生频繁写入，必须转化成高效的存储写入。两个目标端都使用应用到表的直接摄入加托管缓冲。被测路径中没有 Kafka broker、没有文件落地阶段，也没有加 Auto Loader 作业。

**DATABRICKS 的托管路径**

[被接受的 runner](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/databricks/REAL_SERVERLESS_BASELINE.md)使用 Zerobus 的 Arrow Flight DoPut 接口，16 条并发流、每批 50,000 行。流每十分钟轮换一次；SDK 恢复与有界重试已启用。Zerobus 的摄入算力与聚类、MV 刷新、SQL 服务分别分摊与计价。

**CLICKHOUSE 的原生路径**

启用 async_insert 的普通 INSERT 请求在每个接收节点上被缓冲，[自适应刷新超时](https://clickhouse.com/docs/optimize/asynchronous-inserts)根据入流量响应。排序与预聚合在摄入节点上完成；专用[摄入服务](https://clickhouse.com/docs/cloud/reference/warehouses)与独立规格的读服务共享存储。

**共享节奏**

两个适配器读取同一个 Parquet 数据集、解码同一个 schema，遵循同一个目标速率模型。并行度与客户端批次大小按各自目标端的 API 调整；它们并未被强制设为相同。

**CLICKHOUSE 批次**

客户端通过异步插入发送 3,000 行的批次。默认缓冲在三个阈值中最先满足者处刷新：缓冲 100 MiB、50 毫秒到 1 秒之间的自适应超时、或 450 条排队中的 insert 查询。

**DATABRICKS 批次**

每条 Arrow Flight 流发送 50,000 行的批次，关闭 IPC 压缩。目标速率基于源端的逻辑行数，已确认的持久进度与表可见性分别记录。这些批次没有作为文件落地再跑批量加载。

**批次大小边界**

这些是客户端投递的批次大小。两个系统都会把投递缓冲成存储写入，因此 3,000 与 50,000 行并不规定最终的 part 或 Parquet 文件大小。

**重试与核对**

Zerobus 使用持久流 offset 与 SDK 恢复。[结算校验](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/databricks/results/serverless_baseline_full_20260918T170453Z/validation/validation_report_settled_20260921T092624Z.json)确认了精确的行核对且无重复盈余。ClickHouse 支持重试时的插入去重，包括对依赖的物化视图。最终的行数核对验证的是投递，而不是摄入期间汇总新鲜度是否相等。

**增量维护**

原始 Delta 表启用了行追踪、change data feed 与 deletion vector。MV 通过了增量资格检查并使用 INCREMENTAL STRICT。[刷新证据](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/databricks/results/serverless_baseline_full_20260918T170453Z/evidence/mv_refresh_summary.json)记录了整个采集运行（含摄入结束后的观测期）中共 1,028 次增量分组聚合刷新、零次全量刷新。

**测试范围**

服务层是 Serverless SQL X-Small。Lakehouse//RT 在该工作区不可用，因此未测试。本文描述的是被接受的配置及其结果，而不是对未上线服务产品的性能做推演。

> 结果：Databricks 可以在聚类完成之前就暴露原始数据，而其预聚合则通过独立的刷新周期推进。

## 这对新鲜度与准备成本意味着什么

### 预聚合滞后

ClickHouse 在插入过程中更新汇总；Databricks 异步刷新汇总。下图追踪 Databricks 的刷新节奏：**观测到的已完成刷新平均间隔约 1.8 分钟，图中趋势峰值约 2.0 分钟**。

*（原文此处嵌有一张交互式图表，展示刷新间隔随时间的变化。）*

这些是观测到的刷新完成之间的间隔，而不是对每个汇总究竟落后原始表多少的精确测量。在两次刷新之间，针对 Databricks MV 的查询可能返回较旧的汇总。

#### 预聚合新鲜度是如何测量的？

**DATABRICKS 序列**

[新鲜度历史](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/databricks/results/serverless_baseline_full_20260918T170453Z/freshness/mv_freshness_20260918T170453Z.jsonl)每分钟轮询一次。绘制指标是不同已观测刷新 ID 之间的时间：floor(当前 completed_at − 上次观测到的 completed_at)，单位秒。选定的活跃摄入期证据包含 1,021 个这样的间隔；紧凑轮询可能漏掉中间的完成事件。

**平滑与读数**

一条居中的 61 观测滚动均值在各间隔观测上平均约 1.8 分钟。再叠加一个 11 观测的显示均值和保形插值，产生约 2.0 分钟的绘制峰值。读数跟随这条展示曲线。这是刷新间隔的代理指标，不是直接轮询的「原始表到 MV」watermark 滞后，也不是每次查询的陈旧行计数。

**CLICKHOUSE 基线**

零线是基准语义上的基线，不是单独轮询的 provider 指标。原始表与增量 MV 消费同一个被刷新的插入数据块，两者之间没有独立的汇总刷新间隔。它并不声称源到查询的摄入延迟为零。

> ClickHouse 在摄入期间保持汇总最新；Databricks 观测到的刷新间隔约 1.8 分钟，使查询可能读到较旧的汇总。

这种新鲜度差异会跟着数据进入查询。先看每条准备路径各自花了多少钱。

### 让新到达数据保持可查询的成本

ClickHouse 在引擎内部处理 ① 列式存储、② 原始数据排序、③ 有序预聚合。Databricks 把这项工作分散到摄入、serverless 聚类与 MV 刷新上。下图比较两边的累计准备成本。

*（原文此处嵌有一张交互式图表，比较准备成本。）*

ClickHouse 的完整摄入服务成本为 **$28.69**。Databricks 的建模准备成本合计 **$695.60**：Zerobus 摄入（①）**$428.58**、异步聚类（②）**$59.23**、MV 刷新（③）**$207.80**。摄入与刷新使用分摊的 DBU 用量；折叠起来的定价说明给出了边界。

> **在本次运行中，ClickHouse 完成列式存储、排序与预聚合的准备成本低 24.2 倍。**

现在带着原始数据与汇总进入查询服务。

## ClickHouse Cloud 如何服务查询

有序的原始数据让下钻跳过不相关的行；预聚合让交互式聚合直接合并已准备好的结果，而不必从单条报价重新计算。下图展示两条路径如何穿过 ClickHouse Cloud 的读服务：**一个 16 CPU、64 GiB 内存的节点**，与 Databricks X-Small 的 worker CPU 数一致。

*（原文此处嵌有一张交互式示意图，展示读服务上的两条查询路径。）*

**下钻：** 查询在[事件级 MergeTree 表](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree)上裁剪有序原始数据。按 code 过滤——它是 (sym, t) 排序键的首列——可以让读服务跳过不相关的报价。

**交互式聚合：** 查询从 [AggregatingMergeTree 表](https://clickhouse.com/docs/engines/table-engines/mergetree-family/aggregatingmergetree)读取[当前预聚合结果](https://clickhouse.com/docs/materialized-view/incremental-materialized-view)，从一小批天级汇总行中合并已准备好的计数、求和、最小值与最大值。没有独立的刷新需要等待。

> 结果：下钻裁剪有序原始数据；交互式聚合读取在摄入期间就已保持最新的汇总。

Databricks 走同样的两条查询路径，但异步准备会改变查询能读到什么。

## Databricks 如何服务查询

下图展示一个 **X-Small 的 [Serverless SQL warehouse](https://docs.databricks.com/aws/en/compute/sql-warehouse/warehouse-types)** 服务这两种负载，固定一个 cluster、[16 个 worker vCPU](https://docs.databricks.com/aws/en/compute/sql-warehouse/warehouse-behavior#sizing-and-cluster-provisioning)。

#### 为什么没有纳入 Lakehouse//RT？

Lakehouse//RT 目前处于 Beta。我们已申请访问但尚未获批。

一旦 Lakehouse//RT 正式可用且我们拿到访问权限，我们计划用 Lakehouse//RT 服务查询、完整重跑一遍 CostBench 负载并公布结果。

*（原文此处嵌有一张交互式示意图，展示 Serverless SQL warehouse 上的查询路径。）*

**下钻：** 查询直接读取 [Delta 表](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/databricks/create_full_serverless_baseline_r3_20260918.sql)并按 code 过滤。在 (sym, t) 上的 liquid clustering 在聚类跑过之后有助于跳过不相关文件，但新发布的文件可能一直处于未聚类状态，直到异步维护跟上。

**交互式聚合：** 查询从[增量 MV](https://docs.databricks.com/aws/en/ldp/dbsql/materialized)读取天级汇总。它们看到的是上一次刷新的快照；更新的原始行不会在查询时被自动合并进来。因此答案可能漏掉已经进入原始表的数据。

**两条路径揭示的区别：** 下钻可能扫描聚类尚未完成的数据；交互式聚合可能读到刷新尚未完成的汇总。两者都源自「准备与摄入分头推进」。

#### Databricks 的刷新与可见性保证意味着什么？

**快照契约**

[刷新](https://docs.databricks.com/aws/en/ldp/dbsql/materialized#refresh-a-materialized-view)会从源表更新 MV。被测量的聚合查询直接读取这份物化结果。它们没有在每次查询前强制同步刷新，也没有把原始表的增量合并进答案。因此被测量的延迟包含了 Databricks 原生允许汇总陈旧的这一部分。

**触发契约**

[TRIGGER ON UPDATE](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-materialized-view)在上游数据变化时调度刷新。AT MOST EVERY INTERVAL 1 MINUTE 规定的是两次触发之间的最小间隔，而不是数据年龄或刷新完成的一分钟上限。

**增量契约**

INCREMENTAL STRICT 控制的是维护方式：符合条件的变更被增量处理，而不是悄悄退化成全量重建。它并没有把 MV 可见性绑定到每一个摄入块上，也没有让 MV 持续保持最新。

**可见性契约**

runner 的 raw_rows 记录的是已确认的持久摄入进度。Zerobus 可以在数据行写进 Delta 表之前就持久接受它们。因此，按持久摄入进度对齐的一对查询，并不能证明两次查询看到了完全相同的原始行数或同样新鲜的汇总快照。

**比较边界**

标题数字保留被测的 MV 服务路径，包括其新鲜度行为。如果采用「强制刷新」或「查询原始表再重新聚合」的设计，延迟与成本画像会不同；那部分工作不在本结果之内。

> 结果：Databricks 的下钻可能扫描新到达、尚未聚类的数据；交互式聚合可能读到更早一次刷新的汇总。

## 这对查询性能与成本意味着什么

### 有序原始数据上的下钻

两个系统都使用 (sym, t) 键，但 ClickHouse 在插入时对行排序，而 Databricks 异步对文件聚类。[D1 与 D2](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#the-query-workload)直接查询某只股票不断增长的历史：小时级价格汇总，以及风险与流动性画像。下图沿这条原始数据路径走，绕开物化视图。

*（原文此处嵌有一张交互式图表，展示下钻查询延迟随行数增长的变化。）*

ClickHouse Cloud 为黄色；Databricks 为红色。

#### 查询延迟与累计结果是如何比较的？

**查询定义**

[第 1 篇](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#the-query-workload)描述了 A1–A4 与 D1–D2。两个系统使用相同的分析负载与计划，SQL 按各自引擎做了适配。计数、求和与极值做精确比较；D2 的近似百分位部分使用[契约中明确的容差](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/databricks/DATABRICKS_BENCHMARK_CONTRACT.md)。MV 新鲜度未被假定为相同。

**缓存策略**

查询结果缓存被禁用。Databricks 的紧凑查询证据显示被接受的查询没有命中结果缓存。底层数据缓存允许正常预热；基准没有在查询之间清空它们。

**计时**

Databricks 延迟使用 [Query History](https://docs.databricks.com/aws/en/admin/system-tables/query-history) 的 total_duration_ms ÷ 1,000，排除结果拉取时间。ClickHouse 使用其记录的查询耗时。这些计时口径在归一化查询成本中被保留。中位数、P99 与最大值统计汇总了 1,000 亿行以内的、未平滑的单查询观测；P99 使用线性插值。

**延迟图**

每个系统按各自观测到的摄入进度绘制。聚合趋势使用居中的七观测滚动中位数；下钻使用五个观测，边缘窗口收缩。不剔除任何离群值。曲线是展示用平滑；统计量与累计总额使用原始记录的耗时。

**交互读数**

图下方的数值跟随所选行数处展示的趋势。对数刻度让毫秒与秒可以同图阅读；Linear 显示绝对差异。每张图都有自己的播放与行位置控件。

**被接受的累计负载**

[被接受的选择集](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/databricks/results/serverless_baseline_full_20260918T170453Z/integration/manifest.json)包含每个系统的 189 个四查询聚合批次与 32 个双查询下钻批次：**756 + 64 = 820 次执行**。ClickHouse 的观测按 Databricks 的持久性进度对齐，聚合到 1,128.49 亿行、下钻到 1,116.49 亿行。首次全数据集观测与更晚的摄入后样本被排除。

**累计图**

查询耗时按对应的摄入行数作为阶梯求和累加，不做平滑，也不把未来的执行插值到更早的位置。准备成本线按行进度比例分摊完整摄入总额；它们不是按时间计量的成本轨迹。分数累加的是查询耗时，而不是流逝的摄入时间。

**ClickHouse Cloud：**

* **中位数 722.5 ms**——比 Databricks 快 22.1 倍
* **P99 1.15 s**——快 42.7 倍
* **最大值 1.18 s**——快 48.2 倍

在 32 个双查询批次上，累计运行时为 **46.07 秒**。随着表增长，有序原始数据路径让两条下钻查询保持在 1 秒附近或以下。

**Databricks：**

* **中位数 15.99 s**
* **P99 49.11 s**
* **最大值 56.90 s**

在同样的 32 个批次上，累计运行时为 **18.88 分钟**。曲线显示读取不断增长的原始表花了明显更多时间；异步聚类可能让新文件在按代码过滤时不够有序。

> **在下钻负载上，ClickHouse Cloud 整体快 24.6 倍。**

### 有序预聚合数据上的交互式聚合

天级预聚合让 [A1–A4](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#the-query-workload)可以直接合并已准备好的计数、求和与价格最小/最大值。A1–A2 按代码过滤汇总；A3–A4 跨全部代码读取。ClickHouse 读取插入期间维护的汇总；Databricks 读取上一次刷新的快照。下图比较摄入持续时的延迟。

*（原文此处嵌有一张交互式图表，展示聚合查询延迟随行数增长的变化。）*

**ClickHouse Cloud：**

* **中位数 13 ms**——比 Databricks 快 60.2 倍
* **P99 42 ms**——快 48.4 倍
* **最大值 111 ms**——快 47.7 倍

在 189 个四查询批次上，累计运行时为 **10.31 秒**。

**Databricks：**

* **中位数 782 ms**
* **P99 2.02 s**
* **最大值 5.30 s**

在同样的 189 个批次上，累计运行时为 **10.22 分钟**。这些查询读取 MV 快照，并不等待下一次刷新。ClickHouse 在随原始数据插入路径一同维护汇总的同时仍然更快；Databricks 测得的速度没有带来同样的新鲜度。

> **在交互式聚合负载上，ClickHouse Cloud 整体快 59.5 倍，且汇总是在插入过程中维护的。**

### 累计查询成本与运行时

两条查询路径的加总方式不同：下钻占了 Databricks 累计运行时的大部分。下图把两种负载合并，并按基准的读侧成本模型为记录的耗时定价。

*（原文此处嵌有一张交互式图表，展示累计查询成本与运行时。）*

ClickHouse Cloud 累计查询运行时为 **56.39 秒**，Databricks 为 **29.10 分钟**。归一化查询服务成本分别约为 **$0.05** 与 **$2.65**。这些是查询工作的成本，不是完整的仓库账单。

> **在整个查询负载上，ClickHouse Cloud 整体快 31 倍，归一化查询成本低 54.2 倍。**

## 来自现场：Bullet

Bullet 从 Databricks 迁移到 ClickHouse Cloud 的案例，展示了更新鲜的数据与更快的查询对实时应用的收益。这个交易平台此前在 Databricks 中按小时计算结果，再复制到 DynamoDB 提供服务，用户拿到的数据至少一小时旧。

切换之后，查询延迟从 **10–15 秒降到毫秒级**，数据新鲜度从 **1–2 小时改善到 5 秒以内**。Bullet 去掉了独立的 DynamoDB 服务层，在月成本相当的情况下于三套环境中处理了 **1,000 倍**的数据量。"我们甚至不再需要服务层了，"联合创始人 Tristan Frizza 说。[阅读 Bullet 的迁移故事](https://clickhouse.com/blog/bullet-real-time-analytics)。

CostBench 在完整分析路径上评估这种效率，从准备新到达的数据一直到服务查询。

## Databricks 在实时分析上比不过 ClickHouse Cloud

在新数据持续到达的同时，ClickHouse Cloud 在整条被测路径上领先：

**① 准备成本：低 24.2 倍**，覆盖摄入、排序与预聚合。<br/>
**② 归一化查询成本：低 54.2 倍**，覆盖这些查询。<br/>
**③ 累计查询运行时：低 31 倍**，覆盖两种查询负载。

最后一张图把这些结果汇总：在新数据不断到达的过程中，把合并的准备成本与归一化查询成本对累计查询运行时作图。

*（原文此处嵌有一张交互式图表，把合并成本与累计运行时放在同一张图上。）*

向上表示总建模成本更低；向右表示累计查询运行时更低。

> ClickHouse Cloud 在持续摄入数据并服务查询的同时，交付了 752 倍更好的端到端每美元性能，且汇总在插入期间保持最新。

差异从数据到达那一刻就开始了。ClickHouse 在插入路径上准备好有序原始数据与最新汇总。Databricks 另外加上聚类与刷新两个服务，其查询可能遇到尚未完成的布局工作或更旧的汇总。在这个负载中，这些服务运行成本更高，而两条查询路径依然更慢。

这就是为什么 Databricks 在实时分析上比不过 ClickHouse Cloud。

> 💡 **译注**：这篇的关键不是「湖仓打不过专用列存」，而是「拆分出的每个准备阶段都是一次可以被查询撞上的等待」。Zerobus 的 durable ack 只保证数据没丢，不保证可查；Liquid clustering 只保证最终会整理，不保证此刻有序；MV 刷新只保证每个触发周期跑一次，不保证查询时是最新快照。三者叠加的结果是：Databricks 的聚合查询中位数 782 ms 看起来不算慢，但它读的是旧快照——用「答案可能漏掉已写入的数据」换来的速度。评估湖仓做实时分析时，必须把这条一致性差异写进验收标准，否则基准分数再好看也不代表业务可用。

## 总结

- **752 倍来自三个分项的同时落后**：准备成本 24.2 倍、归一化查询成本 54.2 倍、累计运行时 31 倍；Databricks 的准备成本 $695.60 里，Zerobus 摄入 $428.58、聚类 $59.23、MV 刷新 $207.80，三项分别计费。
- **下钻差距（22.1 倍）大于聚合差距（60.2 倍）**：聚合虽然倍数更高，但 Databricks 读的是旧快照；下钻是实打实扫了未聚类的数据，中位数 15.99 s 对 722.5 ms，这是更「干净」的性能对比。
- **本次测的是 Serverless SQL，不是 Lakehouse//RT**：后者当时在 Beta 且拿不到访问权限，作者承诺 GA 后重跑。任何引用 752 倍的说法都应带上这个前提。
- **新鲜度差异是结构性的**：durable ack ≠ 表内可见，聚类异步 ≠ 此刻有序，MV 快照 ≠ 当前汇总；这三条构成了湖仓在持续摄入场景下的固有代价。
- **一句话**：752 倍的本质是「把三段准备合并成一段」与「拆成三段分别计费」之间的差距。

