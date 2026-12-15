# 为什么 BigQuery 在实时分析上比不过 ClickHouse Cloud

> 原文标题：Why BigQuery can’t match ClickHouse Cloud for real-time analytics
> 原文链接：https://clickhouse.com/blog/clickhouse-vs-bigquery-real-time-performance-per-dollar
> 发布日期：2026-11-20
> 原文作者：Tom Schreiber and Lionel Palacin

---

## 核心要点

- 在持续摄入 **1,132 亿条**股票行情、同时执行交互式查询的条件下，ClickHouse Cloud 的端到端每美元性能（performance per dollar）比 BigQuery 好 **438 倍**（Capacity 计费）或 **512 倍**（On-demand 计费）。
- 三个分项全面落后：准备成本 **$28.69 对 $243.09 / $264.59**，归一化查询成本 **约 $0.05 对 $4.75 / $24.80**，累计查询耗时 **58.29 秒对 49.36 分钟**。
- 差距的根源在写入路径：ClickHouse 在节点内把「列存 + 排序 + 预聚合」一次做完，原始数据与汇总同步前进；BigQuery 把聚类（automatic reclustering）与物化视图刷新拆成异步服务，落后部分只能在查询时补算。
- BigQuery 的 MV 刷新周期峰值平均 **4.9 分钟**、最高 **6.1 分钟**，期间查询要靠扫描基表新增行来保证答案最新——这部分工作直接体现为查询延迟与成本。
- 聚合查询差距最大（中位数 **13 ms 对 3.508 s**），下钻查询差距较小（**722.5 ms 对 3.232 s**），因为下钻两条路径都要扫原始数据。

## 导读

这是 CostBench 系列的第四篇，回答的问题是：当数据还在源源不断写入、查询又必须回答「包括刚到的新数据」时，实时系统的钱和延迟到底花在哪儿。作者把路径拆成「准备成本、查询成本、累计查询耗时」三项，再合成一个每美元性能分数，让 ClickHouse Cloud 与 BigQuery 在完全相同的负载、schema、查询计划下对比。结论是 438 倍（Capacity）/ 512 倍（On-demand）的整体差距，而差距几乎全部来自「预聚合能不能跟上写入」。读完你会明白：这个基准比的不是谁扫描快，而是谁在数据新鲜度和查询成本之间少做了一次妥协，以及读厂商基准时该盯住哪些口径。

---

## TL;DR

实时系统在「把到达的数据搬运到可查询状态」这件事上，成本与效率差异极大。在本系列中，我们沿着这条路径走一遍，看它如何决定准备成本、查询成本和查询运行时。

本文中，ClickHouse Cloud 与 BigQuery 在查询持续运行的同时摄入 1,132 亿条行情报价。ClickHouse Cloud 在 BigQuery Capacity 计费下交付了 **438 倍的端到端每美元性能优势**，在 On-demand 计费下为 **512 倍**。本文的比较会追踪这些差异从何处开始。

**这是 CostBench 系列的第 4 篇。**<br/>
其他篇目：[方法论](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar) · [Snowflake](https://clickhouse.com/blog/clickhouse-vs-snowflake-real-time-performance-per-dollar) · [Databricks](https://clickhouse.com/blog/clickhouse-vs-databricks-real-time-performance-per-dollar) · [Redshift](https://clickhouse.com/blog/clickhouse-vs-redshift-serverless-real-time-performance-per-dollar) · [ClickHouse Cloud 为什么胜出](https://clickhouse.com/blog/why-clickhouse-cloud-wins-at-real-time-analytics)

## 从新鲜数据到快速答案

[实时分析](https://clickhouse.com/blog/selecting-a-real-time-analytical-database)必须在新数据到达时持续保持回答速度。**[CostBench](https://clickhouse.com/blog/costbench-data-warehouse-cost-performance) 直接测试这一点：查询在持续摄入的过程中运行，答案要包含刚到达的数据。** 高效地准备数据，能降低让数据保持[可查询状态](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#what-makes-data-query-ready)的成本，并减少留给查询的工作量，从而降低查询成本与运行时。

列式存储让查询可以跳过未使用的字段；排序让下钻可以跳过不相关的报价；当前可用的预聚合让交互式聚合可以直接合并已准备好的汇总结果。下图展示了[新鲜数据路径](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#real-time-systems-must-make-fresh-data-query-ready-as-it-arrives)在「准备跟得上」与「准备落后」两种情况下，如何改变留给查询的工作量。

*（原文此处嵌有一张交互式示意图，演示新鲜数据路径如何影响查询工作量。）*

CostBench 测量 ① 准备成本、② 查询成本、③ 运行时，然后把三者合成一个[端到端每美元性能分数](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#turning-runtime-and-cost-into-performance-per-dollar)。

本文沿着这三项效应走完 ClickHouse-BigQuery 的比较，从准备新到达的数据一直到服务查询。

## 负载与结果

> **在摄入与查询同时运行的情况下，ClickHouse Cloud 的端到端每美元性能在 Capacity 计费下比 BigQuery 好 438 倍，在 On-demand 计费下好 512 倍。**

两个系统都使用各自推荐的实时摄入路径与原生准备能力：ClickHouse 的异步插入；BigQuery 的 Storage Write API committed streams、聚类与增量物化视图。CostBench 以每秒 **100 万行**为目标速率流入 **1,132 亿条**股票市场行情，两边使用等价的排序键或聚簇键，并按股票代码做天级预聚合。**在整个摄入过程中，每十分钟运行四条交互式聚合查询；每小时运行两条针对原始报价的下钻查询。** 每条查询覆盖当时已经摄入的全部历史，包括刚到达的报价。查询结果缓存被禁用。

CostBench 用下面的公式计算**端到端每美元性能分数**：**Score = (① 准备成本 + ② 归一化查询成本) × ③ 累计查询运行时。**

*（原文此处嵌有一张交互式图表，展示该评分公式的组成。）*

准备成本覆盖完整的新鲜数据路径。归一化查询成本把查询实际消耗的资源折算成钱；累计查询运行时是这些查询耗时之和。**分数越低越好。** BigQuery 的 Capacity 与 On-demand 是同一份实测负载的两种价格，查询延迟完全相同。

#### 我们是怎么测量 ① ② ③ 的？

*（原文此处另嵌有两张交互式图表。）*

**共享测试框架**

两个系统使用相同的源数据集、schema、分析负载、节奏模型、查询计划与结果格式。目标端特定的适配器负责投递与时序。第 1 篇解释了共享方法论；[BigQuery 基准契约](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/bigquery/BIGQUERY_BENCHMARK_CONTRACT.md)记录了本 provider 的实现。

**数据集与准备**

完整的 [NBBO 数据集](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes#dataset)包含 113,219,565,734 行窄表、12 列。原始表使用 (sym, t)，即股票代码与事件时间戳；天级汇总使用 (sym, day)，即股票代码与 UTC 日期。汇总表维护聚合查询所需的计数、求和以及价格最小值和最大值。

**持续负载**

新行以每秒 100 万行为目标速率注入，同时聚合查询与下钻查询按十分钟和每小时的计划运行。这模拟的是数据被持续产生、并在到达时即被准备，而不是测量一个已有数据集能被多快地批量加载或回填。BigQuery 的 [max_staleness 选项](https://docs.cloud.google.com/bigquery/docs/materialized-views-create#use_materialized_views_with_max_staleness_option)保持未设置，因此 MV 查询必须把更新的基表数据算进去。

**推荐技术栈与规格**

ClickHouse Cloud 使用一个 16 CPU、64 GiB 的读节点。BigQuery 使用[按需 serverless 查询算力](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/bigquery/REAL_RUN.md)，slot 动态分配、无固定预留。这不是两种固定 16 CPU 配置之间的比较。Capacity 这一档是按 Enterprise 标价对同一份实测 slot 消耗重新计价，不代表另外跑了一次 Capacity 模式的测试。

**① 准备成本**

完整路径包含 ClickHouse 的完整双节点 HA 摄入服务，以及 BigQuery 的 Storage Write API 摄入加自动 MV 刷新。BigQuery 的自动重新聚类[不单独收费](https://docs.cloud.google.com/bigquery/docs/clustered-tables#clustered_table_pricing)。Capacity 与 On-demand 的准备成本总额都保留了同一份摄入计量，并按各自的计费模型为刷新资源定价。

**② 查询成本与 ③ 运行时**

ClickHouse 的查询成本是用记录的耗时乘以读侧算力单价。BigQuery Capacity 使用 job slot-seconds；On-demand 使用计费字节数。两种 BigQuery 计价档在 ③ 上都使用同一份记录的查询耗时。这些归一化成本描述的是被接受的查询工作，而不是完整的 provider 账单。

**目标速率与实际速率**

BigQuery 在约 **31.5 小时**内确认完成了全部逻辑数据集，平均 **999,495 行/秒**；ClickHouse 在约 **36.75 小时**内完成摄入，平均约 **86 万行/秒**。这份[摄入摘要](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/bigquery/results/bq-full-t2-20260810_152224/ingest/ingest_summary.json)把 BigQuery 已确认的行与 provider 的成功写入计量分开记录。该计量包含 113,172,471,254 条成功行；ClickHouse 的写入成本证据包含 113,217,743,918 行，相差 0.040%。查询比较使用 113,219,565,734 行作为参考基准。

**统计窗口**

单查询延迟图在 1,000 亿行处截止。准备成本保留完整摄入计量与采集到的刷新用量。累计查询成本与运行时使用截至参考终点的、被接受的「活跃摄入期」观测；之后的查询观测被排除。展示的总额已做四舍五入。定价说明给出了刷新导出的边界与排除项。

ClickHouse Cloud 在三个测量分项上全部领先：

① **准备成本：** $28.69，对比 Capacity 的 $243.09 / On-demand 的 $264.59。<br/>
② **归一化查询成本：** 约 $0.05，对比 Capacity 的 $4.75 / On-demand 的 $24.80。<br/>
③ **累计查询运行时：** 58.29 秒，对比两种 BigQuery 计价模型下的 49.36 分钟。

下图展示了这些成本与运行时在数据到达过程中如何累积。

*（原文此处嵌有一张交互式图表，展示成本与运行时随时间累积的曲线。）*

下一张图把评分公式套用到这些分项上：ClickHouse 在 Capacity 计价下**合并成本低 8.62 倍**、On-demand 下**低 10.07 倍**，再乘以**低 50.8 倍的累计查询运行时**。

*（原文此处嵌有一张交互式图表，展示评分公式的拆解。）*

#### 定价、公式与 438× / 512× 分数

**定价基准**

ClickHouse Cloud 使用**每计算单元（CU）每小时 $0.3903**。BigQuery 使用已记录的[美国标价](https://cloud.google.com/bigquery/pricing)：Storage Write API 摄入 **$0.025/GiB**，Enterprise Capacity **$0.06/slot-hour**，On-demand 分析 **$6.25/TiB**。[已接受的汇总](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/bigquery/results/bq-full-t2-20260810_152224/charts/full_path_cost_performance_clickhouse_vs_bigquery_wide_summary.json)保留全精度输入。Capacity 与 On-demand 是对同一批作业的两种建模成本。

**① 完整准备成本**

这覆盖完整的流式摄入计量、不单独收费的自动重新聚类，以及采集到的 MV 刷新用量。

**CLICKHOUSE CLOUD**

2 CU × 36.75 小时 × $0.3903/CU-hour = **$28.68705**，包含两个 HA 摄入节点。

**BIGQUERY 摄入**

[Write API 计量](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/bigquery/costs/out/bq-full-t2-20260810_152224/ingest.json)记录 **9,642.7384687 GiB × $0.025/GiB = $241.06846172**，使用成功输入的字节数。客户端确认的 Arrow 字节与 provider 计量的输入字节是两个不同的量。

**BIGQUERY 聚类**

自动重新聚类不单独收费，也没有额外加上付费的手工重排作业。

**BIGQUERY MV 刷新**

[362 个作业的导出](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/bigquery/costs/out/bq-full-t2-20260810_152224/mv_refresh.json)包含 **121,166.568 slot-seconds**，按 $0.06/slot-hour 计为 **$2.0194428**；或按 **4,137,783,656,448 计费字节**、$6.25/TiB 计为 **$23.52057695**。准备成本总额为 **$243.08790452（Capacity）**与 **$264.58903867（On-demand）**。

**② 归一化查询成本**

BigQuery 按消耗的 slot-seconds 或计费字节为同一批已接受的查询作业定价。ClickHouse 按记录的耗时与读侧单价定价。

**CLICKHOUSE CLOUD**

8 CU × $0.3903/CU-hour × (10.324s 聚合 + 47.962s 下钻) ÷ 3,600 ≈ **$0.05055**，使用四舍五入后的成本汇总输入。

**BIGQUERY CAPACITY**

聚合作业成本 **$4.29558297**，下钻作业 **$0.45264198**，合计 **$4.74822495**。合并的 **79.1370825 slot-hours × $0.06/slot-hour** 分摊使用记录的作业 slot 消耗。

**BIGQUERY ON-DEMAND**

聚合作业成本 **$20.94800472**，下钻作业 **$3.85683775**，合计 **$24.80484247**。合并计费量为 **3.9687748 TiB × $6.25/TiB**。这是 Capacity 定价的替代方案，不是叠加项。

**成本边界**

准备成本模型保留完整的成功写入计量与全部 362 个采集到的刷新作业，包括生产者完成后那次收尾刷新。查询总额排除摄入结束后的观测与证据采集作业。数据库存储、免费额度、折扣、空闲/最小容量费用、生产者基础设施与网络费用均排除在外。

**③ 累计查询运行时**

ClickHouse：**10.324s 聚合 + 47.962s 下钻 = 58.286s**。BigQuery：**2,751.868s 聚合 + 209.518s 下钻 = 2,961.386s**，两种计价模型相同。

**比较边界**

① 保留完整摄入期的准备用量。② 与 ③ 使用 190 个四查询聚合批次与 33 个双查询下钻批次，按参考基准内的行进度对齐。延迟统计使用独立的 1,000 亿行窗口。Capacity 这个替代方案只改变套用到实测资源上的价格，不改变查询硬件，也不重跑负载。

**最终分数**

ClickHouse：**($28.68705 + $0.05055) × 58.286 = 1,674.99975**。BigQuery Capacity：**($243.08790452 + $4.74822495) × 2,961.386 = 733,938.44411**，比值 **438.172×**。BigQuery On-demand：**($264.58903867 + $24.80484247) × 2,961.386 = 857,006.98809**，比值 **511.646×**。标题数字取整为 **438× 与 512×**。

---

## 每美元实时性能好 438 倍

想看看 ClickHouse 在你的数据上表现如何？几分钟即可上手 ClickHouse Cloud，并获得 $300 免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-3115-438-better-real-time-performance-per-dollar-sign-up&utm_blogctaid=3115)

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

{{< figure src="/images/posts/clickhouse/blog-0368-clickhouse-vs-bigquery-real-time-performance-per-dollar/01-flow.svg" caption="两侧要做的准备是同样三步——列存、按 (sym, t) 排序、按 (sym, day) 预聚合；差别在于 ClickHouse 把它们放进写入路径同步完成，BigQuery 拆给流式写入、异步聚类与每分钟一次的 MV 刷新，落后部分留给查询时补算。" >}}

#### 这个四核摄入服务承担了多少工作？

[ClickHouse 写入端利用率结果](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/results_t2)显示，摄入与后台维护是并行进行的。CPU 使用率保持在 4 个可用核中的约 3.1 核，追踪到的内存始终在容量之内，后台合并每秒处理数百万行，每个分区的最大活跃 part 数保持在 100 左右。这些诊断数据描述的是本次比较复用的 ClickHouse 源端运行。

两个节点都保留用于高可用，因此准备成本包含完整的双节点部署。

现在沿着同样三项准备任务去看 BigQuery——在那里，流式摄入、聚类与 MV 刷新是分头推进的。

## BigQuery 如何准备新到达的数据

基准使用 [BigQuery 的 Storage Write API](https://docs.cloud.google.com/bigquery/docs/write-api-grpc)，由应用创建 committed streams，通过长生命周期的 gRPC 连接发送 Arrow record batch。append 成功即让数据行可被查询。

如下图所示，流式路径负责 ① 列式存储，而 BigQuery 以异步方式管理 ② 聚类与 ③ 增量 MV 刷新。

*（原文此处嵌有一张交互式示意图，展示 BigQuery 的三条异步准备路径。）*

**① 列存：** Storage Write API 把数据行送入[原生 BigQuery 表](https://docs.cloud.google.com/bigquery/docs/tables-intro#standard-tables)。BigQuery 的列式存储与查询算力分开管理；一个被确认的 committed append 并不保证该表的聚类已经充分优化。

**② 排序：** 原始表使用 [CLUSTER BY sym, t](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/bigquery/create.sql)，让按代码过滤可以裁剪存储块。BigQuery 通过[自动重新聚类](https://docs.cloud.google.com/bigquery/docs/clustered-tables#automatic_reclustering)维护这种布局；它不保证每个新 append 的批次都已经有序。

**③ 排序并预聚合：** 一个[原生增量 MV](https://docs.cloud.google.com/bigquery/docs/materialized-views-intro#types)按 (sym, day) 对报价分组，维护计数、求和与价格极值，聚簇键相同。自动刷新已启用，refresh_interval_minutes = 1，即[支持的最小间隔](https://docs.cloud.google.com/bigquery/docs/materialized-views-manage#frequency_cap)。这允许自动刷新最快每分钟一次，但不保证汇总能在一分钟内变为最新。

> 结果：BigQuery 可以在聚类还没跟上时就让新行可查，而预聚合则通过独立的刷新周期推进。

#### 为什么选这些摄入路径，它们是如何缓冲的？

**同一个摄入问题**

应用频繁写入，必须转化成高效的存储写入。ClickHouse 在摄入节点上缓冲 INSERT 请求。BigQuery 通过 committed Storage Write API streams 接收 Arrow 批次，被测路径中没有 Kafka broker，也没有文件落地阶段。

**BIGQUERY 的流式路径**

[完整运行配置](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/bigquery/REAL_RUN.md)使用 **40 个 committed streams**、显式行 offset、**131,000 行**的客户端批次，以及 16,000,000 字节的请求上限。一个全局速率控制器把 append 的启动节奏控制在每秒 100 万行附近。进度由成功确认定义，而不是由从 Parquet 读出多少行定义。

**CLICKHOUSE 的原生路径**

启用 async_insert 的普通 INSERT 请求在每个接收节点上被缓冲，[自适应刷新超时](https://clickhouse.com/docs/optimize/asynchronous-inserts)根据入流量响应。排序与预聚合在摄入节点上完成；专用[摄入服务](https://clickhouse.com/docs/cloud/reference/warehouses)与独立规格的读服务共享存储。

**共享节奏**

两个适配器读取同一个 Parquet 数据集、解码同一个 schema，遵循同一个目标速率模型。并行度与客户端批次大小按各自目标端的 API 调整；它们并未被强制设为相同。

**CLICKHOUSE 批次**

客户端通过异步插入发送 3,000 行的批次。默认缓冲在三个阈值中最先满足者处刷新：缓冲 100 MiB、50 毫秒到 1 秒之间的自适应超时、或 450 条排队中的 insert 查询。

**BIGQUERY 批次**

每个 worker 拥有一个 committed stream，发送序列化的 Arrow record batch。这是实时流式投递；数据行不是作为文件上传后再跑加载作业。也没有使用 pending-stream 的批次提交。

**批次大小边界**

ClickHouse 的 3,000 行与 BigQuery 的 131,000 行描述的都是客户端投递粒度，它们并不规定最终 MergeTree part 或 BigQuery 存储块的大小。

**重试与核对**

显式 offset 让 BigQuery 能在确认丢失后检测出精确的重放。[客户端契约](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/bigquery/BIGQUERY_BENCHMARK_CONTRACT.md)把一次被确认的重放只计一次并重连。这在实时运行内提供了 exactly-once 的重试处理，而不是崩溃后可续跑的源端检查点。客户端确认、provider 成功写入行数、表元数据作为三种独立证据分别保留。

**增量维护**

MV 定义对只追加的源表使用了受支持的 COUNT、MIN、MAX 与 SUM 操作。[刷新作业导出](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/bigquery/costs/out/bq-full-t2-20260810_152224/mv_refresh.json)包含 **362 个成功的自动刷新作业**，无失败作业。刷新 slot-seconds 与计费字节独立于仪表盘作业被记录。

**布局与分区**

原始表被有意设为不分区，因为 D1 与 D2 按代码过滤整个已摄入历史，不带时间谓词。按 (sym, t) 聚类正服务这一负载。自动重新聚类由平台管理、不额外收算力费用；基准中未加入手工重写。

## 这对新鲜度与准备成本意味着什么

### 预聚合滞后

ClickHouse 在插入过程中更新汇总；BigQuery 异步刷新汇总。下图展示**每个完整刷新周期中观测到的一个最大滞后**：BigQuery 图中周期峰值的平均为 **4.9 分钟**，最高 **6.1 分钟**。在这个配置下，ClickHouse 的原始数据与汇总同步前进。

*（原文此处嵌有一张交互式图表，展示 MV 刷新滞后随时间的变化。）*

这测量的是汇总维护的滞后。BigQuery 仍然通过在查询时纳入更新的基表行来返回当前的 MV 答案。

#### 预聚合滞后是如何测量的？

**BIGQUERY 序列**

[新鲜度监控](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/bigquery/results/bq-full-t2-20260810_152224/charts/mv_lag_clickhouse_vs_bigquery_wide_summary.json)每分钟采样一次 [refresh_watermark](https://docs.cloud.google.com/bigquery/docs/information-schema-materialized-views#schema)。滞后是该 watermark 到观测时刻的流逝时间。截至第一次全行观测，共有 **1,889 个活跃样本**纳入；**441 个更晚的样本**被排除。这是维护 watermark 的度量，不是答案陈旧度的度量。

**展示与读数**

图中为每个被完整观测的刷新 watermark 周期选取一个实测最大值，共得到 **359 个周期峰值**。首尾不完整的周期被排除。其均值为 **4.861 分钟**、最大值为 **6.100 分钟**，取整为 4.9 与 6.1。完整的活跃原始序列中有一个 **8.023 分钟的启动峰值**，不在这个周期峰值展示范围内。读数跟随图中展示的曲线。

**CLICKHOUSE 基线**

零线是基准语义上的基线，不是单独轮询的 provider 指标。原始表与增量 MV 消费同一个被刷新的插入数据块，两者之间没有独立的汇总刷新间隔。它并不声称源到查询的摄入延迟为零。

> ClickHouse 让汇总与原始数据保持同步；BigQuery 图中刷新周期的滞后峰值平均为 4.9 分钟，更新的行只能留到查询时补入。

这些更新的行会给查询增加工作量。先比较准备路径本身的成本。

### 让新到达数据保持可查询的成本

ClickHouse 在引擎内部处理 ① 列式存储、② 原始数据排序、③ 有序预聚合。BigQuery 把分别计价的流式摄入与 MV 维护组合起来；自动重新聚类不额外收费。下图比较两种 BigQuery 计价模型下的完整准备成本。

*（原文此处嵌有一张交互式图表，比较三方的准备成本。）*

ClickHouse 的完整摄入服务成本为 **$28.69**。BigQuery 的 Storage Write API 成本 **$241.07**（①）；自动重新聚类（②）不单独收费。MV 刷新（③）在 Capacity 计价下增加 **$2.02**、在 On-demand 下增加 **$23.52**，因此准备成本总额分别为 **$243.09** 与 **$264.59**。

> ClickHouse 以比 BigQuery Capacity **低 8.5 倍**、比 On-demand **低 9.2 倍**的成本完成了完整的准备路径。

现在带着原始数据与汇总进入查询服务。

## ClickHouse Cloud 如何服务查询

有序的原始数据让下钻可以跳过不相关的行；预聚合让交互式聚合可以直接合并已准备好的结果，而不必从单条报价重新计算。下图展示两条路径如何穿过 ClickHouse Cloud 的读服务：**一个 16 CPU、64 GiB 内存的节点**。

*（原文此处嵌有一张交互式示意图，展示读服务上的两条查询路径。）*

**下钻：** 查询在[事件级 MergeTree 表](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree)上裁剪有序原始数据。按 code 过滤——它是 (sym, t) 排序键的首列——可以让读服务跳过不相关的报价。

**交互式聚合：** 查询从 [AggregatingMergeTree 表](https://clickhouse.com/docs/engines/table-engines/mergetree-family/aggregatingmergetree)读取当前的预聚合结果，从一小批天级汇总行中合并已准备好的计数、求和、最小值与最大值。没有独立的刷新需要等待。

> 结果：下钻裁剪有序原始数据；交互式聚合读取在摄入期间就已保持最新的汇总。

BigQuery 走同样的两条查询路径，但当聚类或汇总刷新落后时，会多出额外工作。

## BigQuery 如何服务查询

下图展示两种负载如何穿过 [BigQuery 的 serverless 算力池](https://docs.cloud.google.com/bigquery/docs/slots)。slot 动态分配；本次运行中没有固定 CPU 数的专用仓库。

*（原文此处嵌有一张交互式示意图，展示 BigQuery serverless slot 池上的查询路径。）*

**下钻：** 查询直接读取[聚簇原始表](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/bigquery/queries_raw.sql)。按 sym 过滤可以裁剪不相关的块，但在重新聚类优化布局之前，新到达的数据可能需要被扫描。

**交互式聚合：** 查询面向[增量 MV](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/bigquery/queries_mv.sql)，把它已有的汇总与上次刷新以来基表新增的变更合并。这种[补齐工作](https://docs.cloud.google.com/bigquery/docs/materialized-views-use#incremental_updates)让答案在 MV watermark 落后于新数据时仍然保持最新。

因此两条路径都可能遇到尚未完成的准备：下钻可能扫描到聚类不完整的数据；聚合查询必须纳入刷新还没汇总的行。

#### BigQuery 的「当前答案」与算力模型是怎么运作的？

**当前答案契约**

在 max_staleness 未设置的情况下，直接查询物化视图会包含尚未体现在 MV 中的基表变更。刷新 watermark 落后并不意味着返回的答案是陈旧的，而是意味着部分准备工作仍留在查询路径上。

**刷新契约**

一分钟的刷新间隔是频率上限。自动刷新是尽力而为的，在高负载下可能更久才完成。刷新 watermark 滞后与查询延迟是分别被测量的；本基准没有把全部延迟差距都归因于增量处理。

**算力契约**

被测量的作业运行在按需、动态分配的 slot 上。Enterprise Capacity 定价把 $0.06/slot-hour 套用到实测的作业 slot-seconds 上。它不会在固定预留上重放这些作业，也不改变它们实测的延迟。

**ON-DEMAND 契约**

替代口径把 $6.25/TiB 套用到每个作业的计费字节上。字节与 slot-seconds 是以不同计价惯例描述同一批作业；两者的成本从不相加。

**可见性边界**

一个成功的 committed append 让数据行可查，而表元数据可能稍后才更新。runner 的进度信号使用已确认的行数。可查询性、元数据更新、聚类与汇总刷新是彼此独立的里程碑。

> 结果：BigQuery 的下钻可能在聚类跟上之前就扫描新到达的数据；交互式聚合则要纳入其汇总尚未覆盖的更新行。

## 这对查询性能与成本意味着什么

### 有序原始数据上的下钻

两个系统都使用 (sym, t) 键，但 ClickHouse 在插入时对行排序，而 BigQuery 异步管理聚类。[D1 与 D2](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#the-continuous-query-workload)直接考察某只股票不断增长的历史：小时级价格汇总，以及风险与流动性画像。下图沿这条原始数据路径走，绕开预聚合 MV。

*（原文此处嵌有一张交互式图表，展示下钻查询延迟随行数增长的变化。）*

ClickHouse Cloud 为黄色；BigQuery 为蓝色。

#### 查询延迟与累计结果是如何比较的？

**查询定义**

第 1 篇描述了 A1-A4 与 D1-D2。[BigQuery SQL](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/bigquery/queries_raw.sql)保留了代码过滤、全历史范围、分组、排序与 limit。D2 使用总体中心矩与 APPROX_QUANTILES 计算百分位；该百分位算法与 ClickHouse 的 quantilesTDigest 不同，需要基于容差的比较。

**缓存策略**

查询结果缓存通过 [use_query_cache=False](https://docs.cloud.google.com/bigquery/docs/cached-results#disabling_retrieval_of_cached_results) 禁用。底层数据缓存允许正常运行，查询之间未被清空。

**计时**

BigQuery 延迟为已完成作业的 finalExecutionDurationMs 除以 1,000；ClickHouse 使用其记录的 runner 耗时。中位数、P99 与最大值汇总的是**0 &lt; raw_rows ≤ 1,000 亿**范围内的、未平滑的单查询观测。P99 使用线性插值。记录的计时口径在累计运行时中保持一致。

**延迟图**

每个系统按各自观测到的摄入进度绘制。聚合趋势使用居中的七观测滚动中位数；下钻使用五个观测，边缘窗口收缩。不剔除任何离群值。曲线是展示用平滑；统计量与累计总额使用原始记录的耗时。

**交互读数**

图下方的数值跟随所选行数处展示的趋势。对数刻度让毫秒与秒可以同图阅读；Linear 显示绝对差异。每张图都有自己的播放与行位置控件。

**被接受的累计负载**

[选择集](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/bigquery/results/bq-full-t2-20260810_152224/charts/full_path_cost_performance_clickhouse_vs_bigquery_wide_summary.json)包含每个系统的 **190 个四查询聚合批次**与 **33 个双查询下钻批次**：**760 + 66 = 826 次执行**。ClickHouse 的观测按行进度对齐到 BigQuery，直到 **113,219,565,734 行的参考基准**。初始观测在存在时保留；更晚的摄入结束后观测被排除。

**累计图**

查询耗时按对应的摄入行数作为阶梯求和累加，不做平滑，也不把未来的执行插值到更早的位置。准备成本线按行进度比例分摊完整摄入总额；它们不是按时间计量的成本轨迹。分数累加的是查询耗时，而不是流逝的摄入时间。

**ClickHouse Cloud：**

* **中位数 722.5 ms**——比 BigQuery 快 4.47 倍
* **P99 1.15 s**——快 3.90 倍
* **最大值 1.18 s**——快 4.05 倍

在 33 个双查询批次上，累计运行时为 **47.96 秒**。在图中大部分窗口内，两条下钻查询都保持在 1 秒附近或以下。

**BigQuery：**

* **中位数 3.232 s**
* **P99 4.49 s**
* **最大值 4.78 s**

在同样的 33 个批次上，累计运行时为 **209.52 秒**。随着原始表增长，BigQuery 的两条下钻查询始终停留在数秒量级。

> 在下钻负载上，ClickHouse Cloud 整体快 **4.37 倍**。

### 有序预聚合数据上的交互式聚合

天级预聚合让 [A1-A4](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#the-continuous-query-workload)可以直接合并已准备好的计数、求和与价格最小/最大值。A1-A2 按代码过滤汇总；A3-A4 跨全部代码读取。ClickHouse 读取当前的汇总；BigQuery 还必须纳入更新的基表行。下图展示摄入持续时的聚合延迟。

*（原文此处嵌有一张交互式图表，展示聚合查询延迟随行数增长的变化。）*

**ClickHouse Cloud：**

* **中位数 13 ms**——比 BigQuery 快 270 倍
* **P99 42 ms**——快 141 倍
* **最大值 111 ms**——快 62.5 倍

在 190 个四查询批次上，累计运行时为 **10.32 秒**。

**BigQuery：**

* **中位数 3.508 s**
* **P99 5.86 s**
* **最大值 6.93 s**

在同样的 190 个批次上，累计运行时为 **45.86 分钟**。四条聚合查询都停留在秒级，而 ClickHouse 以毫秒级服务它们。BigQuery 的「当前答案」路径要把更新的行与已刷新的汇总一并计算。

> 在交互式聚合负载上，ClickHouse Cloud 整体快 **267 倍**，且汇总是在插入过程中维护的。

### 累计查询成本与运行时

交互式聚合占了 BigQuery 累计查询运行时的大部分。下图把两种负载合并，展示它们在 Capacity 与 On-demand 计价下的查询成本。

*（原文此处嵌有一张交互式图表，展示累计查询成本与运行时。）*

ClickHouse Cloud 累计查询运行时为 **58.29 秒**，BigQuery 为 **49.36 分钟**。归一化查询成本对 ClickHouse 约为 **$0.05**，对 BigQuery 为 **$4.75（Capacity）**或 **$24.80（On-demand）**。

> ClickHouse Cloud 整体查询速度快 **50.8 倍**，归一化查询成本比 BigQuery Capacity 低 **94 倍**、比 On-demand 低 **491 倍**。

## 来自现场：METRO Markets 与 Fountain

METRO Markets 采用 ClickHouse Cloud 的案例展示了更快查询与更可预测成本在生产环境中的收益。该团队把 ClickHouse 与 BigQuery、Snowflake 一起用其生产查询做测试后选择了 ClickHouse。ClickHouse 在大查询和小查询上都更快，其中一条查询从**四秒降到 200 毫秒以内**。它如今支撑着近实时的卖家仪表盘与全公司分析，同时让团队的成本更可预测。[阅读 METRO Markets 的故事](https://clickhouse.com/blog/metro-markets-data-warehouse)。

Fountain 从一个包含 BigQuery 的批式分析栈迁移到 ClickHouse Cloud，展示了更新鲜的数据与更快的查询对实时应用的收益。它现在用 ClickPipes 和 ClickHouse Cloud 支撑其一线招聘平台 Cue。数据刷新延迟从三小时降到两分钟以内，大多数查询现在一秒内返回，公司报告平台成本降低约 **66%**。增量物化视图在数据到达时就完成准备，减少了查询时必须做的工作。[阅读 Fountain 的故事](https://clickhouse.com/blog/fountain-agentic-ai-for-high-volume-hiring)。

CostBench 在完整分析路径上评估这种效率，从准备新到达的数据一直到服务查询。

## BigQuery 在实时分析上比不过 ClickHouse Cloud

在新数据持续到达的同时，ClickHouse Cloud 在三个测量分项上全部领先：

① 准备成本：比 BigQuery Capacity 低 8.5 倍 / 比 On-demand 低 9.2 倍。<br/>
② 归一化查询成本：比 Capacity 低 94 倍 / 比 On-demand 低 491 倍。<br/>
③ 累计查询运行时：在两种 BigQuery 计价模型下都低 50.8 倍。

最后一张图把这些结果汇总：在新数据不断到达的过程中，把合并的准备成本与归一化查询成本对累计查询运行时作图。

*（原文此处嵌有一张交互式图表，把准备+查询合并成本与累计运行时放在同一张图上。）*

向上表示总建模成本更低；向右表示累计查询运行时更低。

> **在新数据持续摄入、并要回答最新数据的同时，ClickHouse Cloud 的端到端每美元性能比 BigQuery Capacity 好 438 倍、比 On-demand 好 512 倍。**

差异在查询到来之前就已经产生。ClickHouse 在插入时对原始数据排序并构建当前汇总。BigQuery 在新行可查之后，聚类与 MV 刷新仍在后台继续；它的聚合查询必须纳入刷新尚未汇总的行。

这就是为什么 BigQuery 在实时分析上比不过 ClickHouse Cloud。

> 💡 **译注**：这个基准最容易被误读的一点是「BigQuery 慢」。BigQuery 的聚合查询中位数 3.508 秒并非慢在扫描引擎，而是慢在「查询时要补上 MV 没刷完的那部分行」——它选择了更宽松的一致性模型：先让数据可查，汇总慢慢追。ClickHouse 选择了另一条路：写入路径上多花一点 CPU（四个核跑排序+预聚合），换取查询零等待。所以真正的结论不是「谁更快」，而是「谁把成本放在了写入侧」——当写入速率是每秒百万行、查询是每十分钟一次时，把成本挪到写入侧明显更划算；反过来，如果数据集是每天批量导入一次、查询成千上万次，BigQuery 的模型未必吃亏。看懂这一点，才知道该把哪个数字套到自己的场景上。

## 总结

- **差距在写入路径，不在扫描引擎**：ClickHouse 在节点内把列存、排序、预聚合一次做完，原始数据与汇总同步前进；BigQuery 拆成流式写入 + 异步聚类 + 每分钟一次的 MV 刷新，落后部分留给查询补算。
- **三个分项全部落后，聚合查询最严重**：准备成本 8.5×、归一化查询成本 94×（Capacity）、累计运行时 50.8×；聚合查询中位数 13 ms 对 3.508 s（270×），下钻 722.5 ms 对 3.232 s（4.37 倍）——因为下钻两边都要扫原始数据。
- **滞后是可量化的**：BigQuery 的 MV 刷新周期峰值平均 4.9 分钟、最高 6.1 分钟，但答案并不因此陈旧（查询时补算基表新增行），代价是延迟与成本。
- **口径要注意**：Capacity 与 On-demand 是对同一份实测 slot 消耗的两种计价，不是两次运行；① 保留完整摄入成本、②③ 只算被接受的活跃摄入期观测；数据库存储、免费额度、折扣、网络费用均不计入。
- **一句话**：438× / 512× 比的不是「谁跑得快」，而是「谁在写入时多花的那一点 CPU，省掉了查询时的追赶工作」。
