# 为什么 Redshift Serverless 在实时分析上比不上 ClickHouse Cloud

> 原文标题：Why Redshift Serverless can’t match ClickHouse Cloud for real-time analytics
> 原文链接：https://clickhouse.com/blog/clickhouse-vs-redshift-serverless-real-time-performance-per-dollar
> 发布日期：2026-11-20

---

## 核心要点

- 在持续摄入场景下（边摄入边查询），ClickHouse Cloud 的端到端**每美元性能**比 Redshift Serverless 好 **1,996 倍**：综合得分 1,670.28 对 3,333,133.71。
- 差距来自三个可分解项：① 数据准备成本 **$28.69 vs $522.03**（18.2 倍）；② 归一化查询成本 **约 $0.05 vs $24.97**（495 倍）；③ 累计查询运行时 **58.12 秒 vs 1.69 小时**（104.8 倍）。
- 准备成本差距的根源是架构而非算力：ClickHouse 用 2 个 2-CPU 节点（共 4 核）在插入路径上同时完成排序与预聚合；Redshift 需要 **32 RPU 的 writer + 3 台 MSK broker**，且流式视图、后台排序、日聚合 MV 刷新是三个独立阶段。
- 新鲜度差一个数量级：Redshift 日聚合 MV 落后 Kafka 事件水位**中位 46 秒**（P95 53 秒，最大 79 秒），而 ClickHouse 的原始数据与增量 MV 消费同一个已 flush 的插入 block，两者同步前进。
- 查询延迟：drill-down 中位 **722.5 ms vs 71.27 s**（98.6 倍）、P99 **1.15 s vs 322.96 s**；交互式聚合中位 **13 ms vs 449.4 ms**（34.6 倍）。826 次执行合计 58.12 秒 vs 1.69 小时。
- 数据集为 **113,219,565,734 行**（约 1132 亿行、12 列）的 NBBO 股票报价，目标速率 100 万行/秒；Redshift 实测均值 999,933 行/秒，ClickHouse 约 0.86 百万行/秒。基准代码与结果全部开源，但行情数据需单独授权。

## 导读

这是一篇「成本从哪来」的拆解，而不是一句「我们快 2000 倍」的营销口号。CostBench 第 5 篇用同一份 1132 亿行的股票报价数据集、同一套查询计划，让两套系统各走自己官方推荐的实时路径——ClickHouse 用异步插入加增量物化视图，Redshift 用 MSK 流式摄入加 `REFRESH MATERIALIZED VIEW`——然后按「准备成本 + 查询成本 × 累计运行时」的公式折算成每美元性能。关键在于它把两条准备链路一节一节摆出来：ClickHouse 在插入时就把排序和聚合做完，Redshift 则要在流、后台排序、MV 刷新三个阶段之间等。读完你会明白 46 秒的新鲜度滞后和 71 秒的 drill-down 中位数不是调参问题，而是这条准备路径的结构性结果。

---

## 摘要（TL;DR）

实时系统在「把进来的数据变成可查状态」这件事上，成本和效率差异极大。本系列沿着数据从到达到出答案的路径，展示准备成本、查询成本和查询运行时分别在哪里累积。

在这一篇里，ClickHouse Cloud 与 Redshift Serverless 在查询持续运行的同时摄入 **1132 亿条报价**。在测试对比中（Redshift 侧使用其实时流式视图做下钻），ClickHouse Cloud 的**端到端每美元性能好 1,996 倍**。下面我们沿着完整的流式与准备路径来解释这个结果。

**这是 CostBench 系列的第 5 篇。**<br/>
其它篇章：[方法论](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar) · [Snowflake](https://clickhouse.com/blog/clickhouse-vs-snowflake-real-time-performance-per-dollar) · [Databricks](https://clickhouse.com/blog/clickhouse-vs-databricks-real-time-performance-per-dollar) · [BigQuery](https://clickhouse.com/blog/clickhouse-vs-bigquery-real-time-performance-per-dollar) · [为什么 ClickHouse Cloud 赢了](https://clickhouse.com/blog/why-clickhouse-cloud-wins-at-real-time-analytics)

## 从新鲜数据到快速答案

[实时分析](https://clickhouse.com/blog/selecting-a-real-time-analytical-database)必须在新鲜数据不断到来的同时保持快速。[**CostBench**](https://clickhouse.com/blog/costbench-data-warehouse-cost-performance) **在持续摄入的过程中全程运行查询**，既测量准备新数据的工作量，也测量给出答案的工作量。高效的准备能降低让数据保持[可查状态](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#what-makes-data-query-ready)的成本，并减少留给查询去做的扫描与聚合。

列式存储让查询能跳过未使用的字段；排序让下钻能跳过无关的报价；当前的预聚合让交互式聚合可以直接组合已备好的汇总。下图展示了[新鲜数据路径](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#real-time-systems-must-make-fresh-data-query-ready-as-it-arrives)如何在「准备跟得上」与「准备跟不上」两种情况下塑造查询的工作量。

（原文此处是一张交互式图表，展示新鲜数据路径，可在原文页面查看。）

CostBench 测量 ① 准备成本、② 查询成本、③ 运行时，然后把它们组合成一个[端到端每美元性能得分](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#turning-runtime-and-cost-into-performance-per-dollar)。

本文沿着这三个效应，走一遍 ClickHouse 与 Redshift Serverless 的对比，从准备进来的数据一直到提供查询服务。

## 负载与结果

> **在这次持续摄入对比中，ClickHouse Cloud 的端到端每美元性能比 Redshift Serverless 好 1,996 倍。**

两套系统都使用了各自推荐的实时摄入路径和原生准备特性：ClickHouse 的异步插入；Redshift 从 Amazon MSK 的流式摄入加增量物化视图。CostBench 以**每秒 100 万行**为目标速率流式写入了 **1132 亿条股票报价**，两边采用等价的排序键，并按股票代码做日预聚合。**在整个摄入过程中，每十分钟运行四个交互式聚合查询；每小时运行两个下钻查询。** Redshift 侧的下钻使用其实时流式视图，聚合使用最近一次完成的日 MV 刷新。查询结果缓存已关闭。

CostBench 用下面的公式计算**端到端每美元性能得分**：**得分 =（① 准备成本 + ② 归一化查询成本）× ③ 累计查询运行时。**

（原文此处是一张交互式图表，展示得分公式的构成，可在原文页面查看。）

准备成本覆盖完整的的新鲜数据路径。归一化查询成本把服务资源按比例分摊到被采纳的查询上；累计查询运行时是这些查询耗时之和。**得分越低越好。** 折叠的说明文字里解释了 writer 容量模型、读路径选择和汇总新鲜度。

> **我们如何测量 ① ② ③ ？（点击展开）**
>
> （原文此处有一张交互式图表，展示测量方法，可在原文页面查看。）
>
> **共用测试框架：** 两套系统使用相同的数据源、分析工作负载、目标速率模型、查询时间表和结果格式。目的地专用适配器负责投递与时序。[第 1 篇](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar)解释了共用的方法论；[Redshift 架构文档](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/redshift-serverless/README.md)记录了该提供商的实现。
>
> **数据集与准备：** 完整的 [NBBO 数据集](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes#dataset)包含 113,219,565,734 行、每行 12 个窄列。原始数据的排序列为 (sym, t)，即股票代码和事件时间戳；日汇总使用 (sym, day)，即股票代码和 UTC 日，维护计数、求和以及价格的最小值与最大值。
>
> **持续负载：** 新鲜事件按每秒 100 万条的速度投放，同时聚合查询和下钻查询按十分钟与每小时的节奏运行。这模拟了持续产生、并在到达时被准备的数据。Redshift 的聚合查询读取最近一次完成的日 MV 刷新；对齐摄入进度并不能让这个快照和 ClickHouse 插入时生成的汇总一样新鲜。
>
> **推荐技术栈与规格：** ClickHouse Cloud 使用 16 CPU、64 GiB 的读节点。Redshift 使用独立的 writer 与 reader workgroup，通过 live datashare 连接。reader 固定为 **32 RPU**。RPU 是提供商的容量单位，不代表 CPU 或内存资源完全相同。MSK 使用**三台 kafka.m7g.xlarge broker**、**24 个分区**、复制因子三，每台 broker 500 GB 存储。
>
> **① 准备成本：** 模型包含 ClickHouse 完整的双节点高可用摄入服务，以及 Redshift 的 writer 加 MSK broker 与存储费用。被采纳的 [writer 容量场景](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/redshift-serverless/costs/writer_capacity_assumption.json)在整个 producer 窗口内按 **32 个活跃 RPU** 计价。原始长跑使用 128 个 writer RPU；后续的特性刻画发现 32 个足以维持目标速率，而 16 个不足。成本按 32 建模；记录的延迟与新鲜度仍来自那次长跑。
>
> **② 查询成本与 ③ 运行时：** ClickHouse 按其读侧计算费率给记录的查询时长计价。Redshift 把每小时的 reader `compute_seconds` 按各语句记录的耗时比例分摊给语句，然后对查询分摊量计价。累计运行时是被采纳查询的耗时之和。这个分摊代表查询工作量，而不是重建一份完整账单。
>
> **目标速率与实际速率：** Redshift 的[完整运行](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/redshift-serverless/README.md)在 **113,227 秒**（约 **31.45 小时**）内摄入了全部 **113,219,565,734 行**，均值 **999,933 行/秒**。ClickHouse 在约 **36.75 小时**内完成摄入，均值约 **86 万行/秒**。目标是共用的，实际进度不同。Kafka 投递、流式视图可见性、子 MV 可见性是三个不同的里程碑。
>
> **报告窗口：** 每查询延迟的图在 1000 亿行处截止。准备成本覆盖完整 producer 窗口；累计查询成本与运行时使用到参考端点为止、被采纳的活跃摄入期观测。之后的查询观测和新鲜度样本被排除。writer 模型还包含两条子 MV 刷新路径，下面会讲。

ClickHouse Cloud 在三个测量项上都领先：

- ① **准备成本：** $28.69 对 $522.03。
- ② **归一化查询成本：** 约 $0.05 对 $24.97。
- ③ **累计查询运行时：** 58.12 秒对 1.69 小时。

下面的图表跟踪了数据持续到达过程中这些差异的变化。

（原文此处是一张交互式图表，展示三项指标随摄入推进的曲线，可在原文页面查看。）

下一张图应用得分公式：**准备成本与归一化查询成本的合计低 19.0 倍**，乘以**累计查询运行时低 104.8 倍**，得出 ClickHouse Cloud 的端到端领先。

（原文此处是一张交互式图表，展示得分公式的应用，可在原文页面查看。）

> **定价、公式与 1,996 倍得分（点击展开）**
>
> **定价基准：** ClickHouse Cloud 使用**每计算单元（CU）每小时 $0.3903**。Redshift 使用登记在案的 [**eu-west-2 费率**](https://aws.amazon.com/redshift/pricing/) **$0.467/RPU-小时**。[MSK](https://aws.amazon.com/msk/pricing/) 使用**每 broker 小时 $0.47175**，broker 存储**每 GB-月 $0.116**。[被采纳的完整路径汇总](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/redshift-serverless/costs/out/t2/full_path_super.json)保留了模型与全精度输入。
>
> **① 完整准备成本：** 完整路径场景包含整个 113,227 秒 producer 窗口内的 writer 计算、MSK broker 在线时长，以及按比例分摊的 broker 存储。writer 覆盖流式摄入、后台排序和两条子 MV 刷新。
>
> **ClickHouse Cloud：** 2 CU × 36.75 小时 × $0.3903/CU-小时 = **$28.68705**，包含两个高可用摄入节点。
>
> **Redshift writer：** [32 活跃 RPU 场景](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/redshift-serverless/costs/writer_capacity_assumption.json)使用 **32 × (113,227 ÷ 3,600) 小时 × $0.467/RPU-小时 = $470.01785778**。长跑使用 128 个 writer RPU；32 RPU 的成本场景基于后续的跟得上能力刻画，不是原始运行的账单。
>
> **MSK：** 三台 broker × producer 在线时长 × $0.47175/broker-小时，加上 1,500 GB × $0.116/GB-月 × 在线小时数 ÷ 730，合计 **$52.00912922**。
>
> **共用准备路径：** Writer + MSK = **$522.02698699**。这个完整总额在此得分中只计一次，既不在两个读方案之间拆分，也不在对比中重复计。
>
> **② 归一化查询成本：** ClickHouse 按记录的时长计价。Redshift 把每个小时的 reader `SYS_SERVERLESS_USAGE.compute_seconds` 按语句耗时比例分摊给在该小时内开始的语句；被采纳的查询份额按 $0.467/RPU-小时计价。
>
> **ClickHouse Cloud：** 8 CU × $0.3903/CU-小时 × (10.207 秒聚合 + 47.915 秒下钻) ÷ 3,600 ≈ **$0.05041**，使用四舍五入后的成本汇总输入。
>
> **Redshift 聚合工作：** [已提交的每小时分摊](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/redshift-serverless/results/t2/billed_per_query_reader.csv)给 760 次聚合执行分配了 **$2.955693203**。这用的是记录的 reader 计算量和语句时长，而不是把 32 RPU 的固定费率乘以每个查询的墙钟时间。
>
> **Redshift 下钻工作：** 66 次执行获得 **$22.011782831**，使归一化查询成本合计为 **$24.967476034**。两项工作负载合计获得 **53.4635461 RPU-小时**的分摊 reader 计算。
>
> **分摊边界：** 名为 billed_times 或 billed_rpu_seconds 的历史证据字段保存的是每小时计算分摊；它们的名字并不构成账单事实。数据库存储、客户端跨可用区传输、producer 虚拟机成本、折扣，以及摄入结束后的观测，都不在头条结论范围内。MSK 的 broker 存储已计入其准备部分。
>
> **③ 累计查询运行时：** ClickHouse：**10.207 秒聚合 + 47.915 秒下钻 = 58.122 秒**。Redshift：**722.871916 秒聚合 + 5,370.670031 秒下钻 = 6,093.541947 秒**。
>
> **对比边界：** ① 使用完整 producer 窗口与声明的 32 RPU writer 模型。② 与 ③ 使用针对流式视图的 190 个四查询聚合批次和 33 个两查询下钻批次。writer 还维护强类型子表，但强类型查询执行不在此得分内。延迟统计使用独立的 1000 亿行窗口。
>
> **最终得分：** ClickHouse：**($28.68705 + $0.05041) × 58.122 = 1,670.27865**。Redshift：**($522.02698699 + $24.967476034) × 6,093.541947 = 3,333,133.70523**。比值是 **1,995.555 倍**，取整为 **1,996 倍**。

---

## 实时每美元性能好 1,996 倍

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 $300 免费额度。

[立即注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-3116-1-996-better-real-time-performance-per-dollar-sign-up&utm_blogctaid=3116)

---

所有基准代码和结果都在 [CostBench 仓库](https://github.com/ClickHouse/CostBench/tree/main/full-path-realtime/quotes)中。股票报价数据集需要[单独的数据授权](https://github.com/ClickHouse/CostBench/tree/main/full-path-realtime/quotes#data-source-and-licensing)，因此数据本身不能重新分发。

为了解释这个结果，我们沿着与数据相同的路径走：先看准备，再看查询服务。

## ClickHouse Cloud 如何准备进来的数据

基准使用了一个专用的 ClickHouse Cloud 摄入服务，**两个 2-CPU 节点用于高可用**——这是校准过程中能承受目标速率的最小高可用配置。共用的客户端通过内建于每个节点的[异步插入](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse)发送行。

下图展示了这些相同的节点如何在**总共四个 CPU 核**上同时完成 ① 列式存储、② 原始数据排序、③ 有序预聚合，以及后台 merge。

（原文此处是一张交互式图表，展示四个核上的准备路径，可在原文页面查看。）

**① 按列存储与 ② 排序数据：** 当摄入节点 flush 它的异步插入缓冲区时，它会按 [MergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree) 表的 (sym, t) 键（股票代码与事件时间戳）对原始报价排序，并写出一个有序的 [data part](https://clickhouse.com/docs/parts)。

**③ 排序并预聚合：** 同一个节点在内存中对进来的 block 运行[增量 MV](https://clickhouse.com/docs/materialized-view/incremental-materialized-view) 查询，计算聚合状态，并按 [AggregatingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/aggregatingmergetree) 表的 (sym, day) 键对结果排序，然后写出一个包含汇总的有序 part。

[后台 merge](https://clickhouse.com/docs/merges) 会在两张表里合并 part。

> 结果是：原始数据与预聚合[同步前进](https://clickhouse.com/docs/resources/support-center/knowledge-base/materialized-views/are-materialized-views-inserted-asynchronously)，它们来自同一个已 flush 的插入 block，不需要单独的刷新周期。

> 💡 **译注**：这里「同步前进」的含义值得展开。ClickHouse 的增量物化视图并不是一个后台刷新任务，它挂在**插入路径**上：异步插入缓冲区 flush 成一个 block 时，原始表的 part 和 MV 的聚合状态在同一个 block 上算出来，一起落盘。所以「原始数据到汇总」的滞后在语义上是 0——不是「刷新得很快」，而是根本没有第二个环节。Redshift 的 MV 是另一套模型：子 MV 由控制器显式 `REFRESH`，每次刷新只反映父表**已提交**的状态，因此滞后由刷新周期决定。这也解释了为什么 46 秒的差距没法靠调参数消掉，只能靠改架构。

> **这个四核摄入服务承担了多少工作？（点击展开）**
>
> [ClickHouse writer 利用率结果](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/results_t2)显示，摄入与后台维护工作是同时在跑的。CPU 使用率保持在 4 个可用核中约 3.1 个，跟踪的内存未超出容量，后台 merge 每秒处理数百万行，每个分区的最大活跃 part 数保持在 100 左右。这些诊断描述的是复用于本次对比的 ClickHouse 源运行。
>
> 两个节点都保留用于高可用，所以准备成本包含完整的双节点部署。

现在我们沿着同样的准备任务走一遍 Redshift Serverless，从 MSK 流到流式视图及其日汇总。

## Redshift Serverless 如何准备进来的数据

基准使用 [Redshift 流式摄入](https://docs.aws.amazon.com/redshift/latest/dg/materialized-view-streaming-ingestion.html)从 Amazon MSK 直接写入一个物化视图，没有 S3 落地暂存阶段。视图把每条报价的载荷存在 Redshift 的 [SUPER 数据类型](https://docs.aws.amazon.com/redshift/latest/dg/super-overview.html)中，并把 symbol 和事件时间戳暴露为强类型排序列。图表把这条读路径标注为「SUPER」。

下图沿着 ① 流式视图里的列式存储、② 后台排序、③ 日聚合 MV 的增量刷新走一遍。它展示的是用于准备定价的 **32 RPU writer 场景**，与查询侧消费者分开。

（原文此处是一张交互式图表，展示 Redshift 的准备路径，可在原文页面查看。）

**① 按列存储：** producer 把报价发送到 MSK。Redshift 的 writer 消费该 topic 写入 [quotes_streamed 物化视图](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/redshift-serverless/sql/setup_streaming.sql)，并设置 AUTO REFRESH YES。实时流式视图保留了头条结论中下钻查询所使用的事件级载荷。

**② 排序数据：** 流式视图使用 SORTKEY (sym, t)，配合 DISTSTYLE EVEN 以保留针对 symbol 过滤的扫描并行性。Redshift [在后台排序](https://docs.aws.amazon.com/redshift/latest/dg/t_Reclaiming_storage_space202.html#automatic-table-sort)，所以新到达的行可能在该布局工作完成之前就已可见。

**③ 排序并预聚合：** 一个独立的日 MV 直接从流式视图按 (sym, day) 分组，有它自己的排序键。控制器反复发出增量的 [REFRESH MATERIALIZED VIEW ... RESTRICT](https://docs.aws.amazon.com/redshift/latest/dg/materialized-view-refresh-sql-command.html)。日 MV 和强类型原始投影是两条兄弟分支；日汇总不必等强类型分支。

> 结果是：Redshift 的流式视图、后台排序和日汇总分别推进，因此查询可能遇到尚未完成的准备工作。

> **为什么选这些摄入路径，缓冲区是怎么做的？（点击展开）**
>
> **同一个摄入问题：** 数据源产生频繁写入，这些写入必须变成高效的分析型存储。ClickHouse 通过原生异步插入接收它们。Redshift 推荐的高速率流式路径包含一个 MSK broker 集群加一个消费它的 writer workgroup；两者都属于准备成本。
>
> **Redshift 的流式路径：** [producer](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/redshift-serverless/broker/produce_quotes.py) 使用 **16 个进程**和 lz4 压缩。MSK 在三个可用区提供三台 broker，24 个分区、复制因子三。Redshift 直接消费该流；没有加入中间 S3 加载作业。
>
> **ClickHouse 的原生路径：** 打开了 async_insert 的普通 INSERT 请求会在每个接收节点上被缓冲。一个[自适应 flush 超时](https://clickhouse.com/docs/optimize/asynchronous-inserts)根据进来的流量调整。排序和预聚合在摄入节点上运行；专用的[摄入服务](https://clickhouse.com/docs/cloud/reference/warehouses)与独立规格的读服务共享存储。
>
> **共用的节奏：** 两个适配器读取同一份 Parquet 数据集，在同样的目标速率模型下解码同样的 schema。并行度与客户端批大小按各自目的地的 API 适配；没有强制要求完全一致。
>
> **ClickHouse 的批次：** 客户端通过异步插入发送 3000 行一批。默认缓冲在三个阈值中最先满足者触发 flush：缓冲达到 100 MiB、50 毫秒到 1 秒之间的自适应超时，或 450 个排队插入查询。
>
> **Redshift 的投递：** producer 的确认表示 Kafka 已投递，而不代表所有下游视图都已完成。流式摄入推进原始流式视图；强类型投影和日汇总由各自独立的刷新事务推进。
>
> **批大小边界：** 客户端 INSERT 批次与 Kafka 批次是传输单位。它们不定义最终的 MergeTree part、Redshift 存储块或日 MV 刷新的大小。
>
> **进度与刷新证据：** 监控在摄入期间采样 [SYS_STREAM_SCAN_STATES](https://docs.aws.amazon.com/redshift/latest/dg/SYS_STREAM_SCAN_STATES.html) 并记录子表刷新日志。这些时间点观测是在负载运行期间记录的，不是从运行后的视图重建的。
>
> **增量维护：** 两个子 MV 直接定义在 quotes_streamed 上，并用 RESTRICT 刷新。刷新日志的 server status 标识增量更新；仅有 Manual 或 Auto 这类标签并不能证明是增量还是全量刷新。每个子表独立刷新。
>
> **writer 容量边界：** 图中的 32 RPU 来自[被采纳的容量场景](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/redshift-serverless/costs/writer_capacity_assumption.json)：在特性刻画中 32 RPU 能维持目标速率，流式摄入滞后中位数约 5 秒，而 16 个会跟不上。长跑测量是用 128 RPU 的 writer 记录的。按 32 RPU 计价并不会把那些延迟或新鲜度测量变成一次 32 RPU 的重跑。

## 这对新鲜度和准备成本意味着什么

### 预聚合滞后

ClickHouse 在插入过程中构建汇总；Redshift 单独刷新它们。下图跟踪 **Redshift 从 Kafka 事件水位到其日聚合 MV** 的滞后：底层的活跃观测显示**中位 46 秒**。ClickHouse 的零线表示原始数据与汇总同步前进。

（原文此处是一张交互式图表，展示预聚合滞后曲线，可在原文页面查看。）

Redshift 序列包含流式摄入与日刷新路径，而 ClickHouse 的基线描述的是原始数据到汇总的同步关系。针对 Redshift 日 MV 的查询读取其最近一次完成的刷新；它们不会自动把更新的流式行合并进来。下面的服务对比保留了这个新鲜度行为。

> **预聚合新鲜度是怎么测的？（点击展开）**
>
> **Redshift 序列：** [新鲜度证据](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/redshift-serverless/results/t2/charts/redshift_freshness_wide_summary.json)使用到活跃端点为止成功的日刷新记录。它测量的是日 MV 中体现出来的 Kafka 事件水位，而不只是刷新完成之间的间隔。滞后采样器提供行进度时间线。
>
> **统计与展示：** 活跃日 MV 序列包含 **1,884 个观测**，滞后**中位 46 秒**、**P95 53 秒**、**最大 79 秒**。图表应用了居中的五观测滚动中位数；其显示曲线达到约 **64 秒**。第一个非单调滞后样本以及 **463 次日刷新（摄入结束后）**被排除。
>
> **ClickHouse 基线：** 零线是基准语义上的「原始到汇总」基线，不是单独轮询的「源到查询」指标。原始表与增量 MV 消费同一个已 flush 的插入 block。它并不声称零摄入延迟，也没有使用与 Redshift 序列相同的源水位边界。

> ClickHouse 把原始数据和汇总放在一起推进；Redshift 的日汇总落后 Kafka 事件水位**中位 46 秒**。

新鲜度是准备路径的一个后果。下一张图核算了运行这条路径的成本。

### 让新数据保持可查的成本

ClickHouse 在其摄入服务内部处理 ① 列式存储、② 原始数据排序、③ 有序预聚合。Redshift 在其 writer 里做这些工作，而 writer 由一个单独计费的 MSK 集群供料。下图把 ClickHouse 的准备成本与 **32 RPU 的 Redshift writer 场景加 MSK** 做对比。

（原文此处是一张交互式图表，展示准备成本对比，可在原文页面查看。）

ClickHouse 完整的摄入服务成本为 **$28.69**。Redshift 建模的准备路径合计 **$522.03**：writer 部分 **$470.02**（包含流式摄入、排序和两条子 MV 刷新路径），加上 MSK broker 与存储的 **$52.01**。共用路径只计一次费。

> ClickHouse 以比 Redshift writer 加 MSK 场景**低 18.2 倍的成本**完成了完整的准备路径。

现在我们沿着原始数据与汇总进入查询服务。

{{< figure src="/images/posts/clickhouse/blog-0372-clickhouse-vs-redshift-serverless-real-time-performance-per-dollar/01-flow.svg" caption="两条让新数据可查的路径：ClickHouse 在插入路径上同时完成排序与增量预聚合，Redshift 则要经过流式视图、后台排序和独立的 MV 刷新三个阶段。" >}}

## ClickHouse Cloud 如何提供查询

有序的原始数据让下钻能跳过无关行；预聚合让交互式聚合可以组合已备好的结果，而不必从单条报价重新计算。下图沿着穿过 ClickHouse Cloud 读服务的两条路径：**一个 16 CPU、64 GiB 内存的节点**。

（原文此处是一张交互式图表，展示读服务的两条路径，可在原文页面查看。）

**下钻：** 查询在[事件级 MergeTree 表](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree)里对有序原始数据做剪枝。按 symbol（其 (sym, t) 排序键的首列）过滤，让读服务能跳过无关的报价。

**交互式聚合：** 查询从 [AggregatingMergeTree 表](https://clickhouse.com/docs/engines/table-engines/mergetree-family/aggregatingmergetree)读取当前的预聚合，在一组小得多的日汇总行上组合已备好的计数、求和、最小值与最大值。没有独立的刷新需要等待。

> 结果是：下钻对有序原始数据做剪枝；交互式聚合读取在摄入期间保持最新的汇总。

Redshift 把服务拆成一个消费者 workgroup，通过 live datashare 读取流式视图和聚合视图。

## Redshift Serverless 如何提供查询

下图展示一个独立的 **32 RPU 消费者 workgroup** 从 writer 读取共享数据。[live datashare](https://docs.aws.amazon.com/redshift/latest/dg/datashare-overview.html) 暴露流式视图和日聚合 MV，而不必把它们复制进第二个服务数据库。

（原文此处是一张交互式图表，展示 Redshift 的服务路径，可在原文页面查看。）

**下钻：** [下钻查询](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/redshift-serverless/sql/queries_drilldown_super.sql)在 quotes_streamed 里过滤强类型的 sym 列，然后从载荷中导航并转换测量字段。它的 (sym, t) 排序键支持剪枝，但进来的行可能在后台排序完成之前就被读到。

**交互式聚合：** 查询读取[日聚合 MV](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/redshift-serverless/sql/queries_dashboard.sql) 截至最近一次完成刷新的状态。它们不会在查询时把更新的流式视图行合并进答案，所以返回的汇总可能落后于进来的数据。

图中的两条路径展示了准备在哪些地方对读者仍然可见：下钻可能遇到未排序的数据，而聚合查询可能读到更早的汇总快照。

> **Redshift 的刷新与 datashare 保证意味着什么？（点击展开）**
>
> **快照契约：** 查询读取日 MV 已提交的内容。基准没有在每个查询前强制刷新，也没有用更新的流式行重建答案。因此测得的聚合延迟保留了 Redshift 的汇总刷新滞后。
>
> **刷新契约：** AUTO REFRESH YES 驱动流式摄入。控制器单独刷新下游 MV，因为 Redshift 不允许在定义于另一个 MV 之上的 MV 上使用[自动刷新](https://docs.aws.amazon.com/redshift/latest/dg/materialized-view-create-sql-command.html#mv_CREATE_MATERIALIZED_VIEW-limitations)。RESTRICT 只从已提交的父状态更新指定的子表。这避免了把强类型投影的刷新延迟叠加到日汇总的新鲜度上。
>
> **live-share 契约：** 共享把 writer 已提交的对象暴露给 reader workgroup。它把读计算与准备计算分开；它并不会让这些对象更新鲜，也不会在查询访问之前给它们最新的行排序。
>
> **读路径边界：** 头条的下钻结果来自实时流式视图。同时也维护了一个强类型投影，并作为替代方案测量。它的刷新和存储布局工作保留在共用准备场景中，尽管它的查询执行不在此文的得分内。
>
> **规格边界：** 长跑期间 reader 固定为 base=max 32 RPU。writer 容量为准备成本单独建模。得分把这些声明的成本假设与记录的读路径结果组合起来；它并不把它们呈现为一份字面的提供商账单。

> 结果是：Redshift 的下钻可能在后台排序完成之前就读到行；交互式聚合可能返回更早一次刷新产生的汇总。

## 这对查询性能和成本意味着什么

### 在有序原始数据上下钻

ClickHouse 在插入时使用 ORDER BY (sym, t) 并写入有序行；Redshift 使用 SORTKEY (sym, t) 并依赖后台排序。[D1 与 D2](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#the-continuous-query-workload)研究单只股票不断增长的历史：每小时价格汇总，以及风险与流动性画像。图表跟踪 Redshift 的实时流式视图，绕开了日聚合 MV。

（原文此处是一张交互式图表，展示下钻延迟曲线，可在原文页面查看。）

ClickHouse Cloud 是黄色；Redshift Serverless 是橙色。

> **查询延迟和累计结果是如何对比的？（点击展开）**
>
> **查询定义：** 第 1 篇描述了 A1–A4 与 D1–D2。Redshift SQL 保留了 symbol 过滤和全历史范围，并有引擎相关的替换。D1 用窗口函数求首末价格；D2 用近似离散百分位和矩计算。它的超值峰度约定与 ClickHouse 的原始总体峰度不同，因此该字段不主张严格的数值等价。
>
> **缓存策略：** `enable_result_cache_for_session` 已关闭。底层数据缓存允许正常运行；基准没有在查询之间清空它们。
>
> **计时：** Redshift 延迟使用 [SYS_QUERY_HISTORY.elapsed_time](https://docs.aws.amazon.com/redshift/latest/dg/SYS_QUERY_HISTORY.html#SYS_QUERY_HISTORY-table-columns)并换算成秒；ClickHouse 使用其记录的 runner 耗时。中位数、P99 和最大值池化未平滑的每查询观测，条件为 **0 < raw_rows ≤ 1000 亿**。P99 使用线性插值。累计运行时使用相同的记录计时基准。
>
> **延迟图：** 每套系统都按自身观测到的摄入进度绘制。聚合趋势使用居中的七观测滚动中位数；下钻使用五观测，边缘窗口会收缩。没有移除离群点。曲线是显示平滑；统计量和累计总量使用原始记录的耗时。
>
> **交互式读数：** 图下方的数值跟随所选行数处的显示趋势。对数刻度让毫秒与秒能一起读；Linear 显示绝对差异。每张图都有自己的播放与行位置控件。
>
> **被采纳的累计负载：** [选择集](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/redshift-serverless/results/t2/charts/full_path_cost_performance_clickhouse_vs_redshift_super_wide_summary.json)对每套系统包含 **190 个四查询聚合批次**和 **33 个针对流式视图的两查询下钻批次**：**760 + 66 = 826 次执行**。ClickHouse 的观测通过 **113,219,565,734 行的参考视野**单调对齐到 Redshift 的行进度。之后（摄入结束后）的观测被排除。
>
> **累计图：** 查询耗时按对应的摄入计数以阶跃求和方式累加，不做平滑，也不把未来的执行插值到更早的位置。准备成本线按行进度比例分摊整个摄入期的总量；它们不是按时间计量的实时成本轨迹。得分累加的是查询耗时，不是摄入经过的时间。

**ClickHouse Cloud：**

- **中位 722.5 ms** —— 比 Redshift Serverless 快 98.6 倍
- **P99 1.15 秒** —— 快 281 倍
- **最大 1.18 秒** —— 快 378 倍

在 33 个两查询批次中，累计运行时为 **47.92 秒**。两条下钻在绘图窗口的大部分时间里都保持在 1 秒左右或以下。

**Redshift Serverless：**

- **中位 71.27 秒**
- **P99 322.96 秒**
- **最大 446.00 秒**

在同样的 33 个批次中，累计运行时为 **89.51 分钟**。读取不断增长的流式视图耗时明显更长，其中基于窗口做每小时汇总的 D1 呈现出更大的延迟曲线。

> 在这个下钻负载上，ClickHouse Cloud 整体上**快 112 倍**。

> **为什么用 Redshift 的流式视图？强类型列呢？（点击展开）**
>
> **流式视图：** [流式视图](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/redshift-serverless/sql/setup_streaming.sql)把载荷保留为 SUPER，并把 sym 和 t 提升为强类型排序列。D1 和 D2 过滤强类型的 sym 列，保留了剪枝意图；它们在计算结果时对载荷里的测量字段做类型转换。这与 ClickHouse 的强类型原始表是不同的表示方式。
>
> **强类型替代方案：** 一个兄弟强类型 MV 把载荷字段投影成列，使用相同的 (sym, t) 排序键和 EVEN 分布。它的查询实现同样的 Redshift 下钻逻辑。两种表示方式在长跑期间都被测量了。
>
> **观测结果：** 在活跃摄入期的对比中，[强类型替代方案](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/redshift-serverless/results/t2/charts/drilldown_query_latency_redshift_super_vs_typed_wide_summary.json)累计的下钻运行时是流式视图的 **2.11 倍**。D1 大致相当；D2 在强类型数据上**慢 4.42 倍**。主文章跟随的是更快的那个实测替代方案，即读取流式视图。
>
> **成本边界：** writer 加 MSK 的准备成本包含两条子表刷新，并在两个读替代方案之间原样共享。流式视图的得分只计入其聚合与下钻查询分摊量，不加入强类型查询执行。
>
> **解读：** 基准测量的是完整记录的查询结果。它没有分离出差距中有多少来自后台排序、载荷导航、查询写法或其它引擎工作。当完整运行显示相反结果时，不能凭一次简短特性刻画就认定强类型布局更快。

### 在有序预聚合数据上做交互式聚合

日预聚合让 [A1–A4](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar#the-continuous-query-workload)能组合已备好的计数、求和以及价格最小最大值。A1–A2 按 symbol 过滤汇总；A3–A4 跨所有 symbol 读取。ClickHouse 读取当前汇总；Redshift 读取其最近一次完成的日 MV 刷新。图表在摄入持续进行的同时比较聚合延迟。

（原文此处是一张交互式图表，展示聚合延迟曲线，可在原文页面查看。）

**ClickHouse Cloud：**

- **中位 13 ms** —— 比 Redshift Serverless 快 34.6 倍
- **P99 42 ms** —— 快 128 倍
- **最大 111 ms** —— 快 57.2 倍

在 190 个四查询批次中，累计运行时为 **10.21 秒**。

**Redshift Serverless：**

- **中位 449.4 ms**
- **P99 5.32 秒**
- **最大 6.35 秒**

在同样的 190 个批次中，累计运行时为 **12.05 分钟**。这些查询读取已刷新的汇总，无需等待下一次更新。ClickHouse 在插入期间维护汇总的同时更快地服务了它们；Redshift 测得的延迟伴随着一个依赖刷新的新鲜度边界。

> 在交互式聚合负载上，ClickHouse Cloud 整体上**快 70.8 倍**，且汇总在插入期间保持维护。

### 累计查询成本与运行时

下钻占了 Redshift 累计查询运行时的大部分。下面的图表合并两项工作负载，并展示分摊到这些查询工作上的 reader 计算。

（原文此处是一张交互式图表，展示累计查询成本与运行时，可在原文页面查看。）

在**每套系统 826 次被采纳执行**中，ClickHouse Cloud 累计查询运行时 **58.12 秒**，Redshift 为 **1.69 小时**。归一化查询服务成本分别约为 **$0.05** 与 **$24.97**。这些是分摊到被采纳查询工作上的成本，不是完整的提供商账单。

> ClickHouse Cloud 提供查询服务整体上**快 104.8 倍**，**归一化查询成本低 495 倍**。

## 来自一线：Clay

Clay 的客户感受到了它 Redshift 报表系统的极限。额度使用量看板经常超时，或者加载得太久，P95 查询延迟约为 60 秒。

把报表负载迁移到 ClickHouse 之后，Clay 同时提升了答案的速度和背后数据的新鲜度。在其 Open House 演讲中，软件工程师 Paul Noble 报告 P95 查询延迟从约 60 秒降到 1 秒，同时看板的数据新鲜度从约 75 秒改善到 4 秒。[观看 Clay 的迁移案例](https://clickhouse.com/videos/openhouse-nyc-clay)。

这些改进回应了面向客户的分析的两项要求：较新的数据，以及快到可以交互使用的答案。Clay 的数字描述的是它自己的生产迁移；CostBench 测量的是上面描述的、独立的 Redshift Serverless 负载。

## Redshift Serverless 在实时分析上比不上 ClickHouse Cloud

在新鲜数据持续到达的同时，ClickHouse Cloud 在三个测量项上都领先：

- **① 准备成本：低 18.2 倍**，对比 Redshift writer 加 MSK 场景。
- **② 归一化查询成本：低 495 倍**，按被采纳的查询工作计算。
- **③ 累计查询运行时：低 104.8 倍**，覆盖两项查询负载。

最后一张图把这些结果合到一起，把准备成本加归一化查询成本对累计查询运行时作图，随新鲜数据到达而演进。

（原文此处是一张交互式图表，展示成本与运行时的合成视图，可在原文页面查看。）

向上表示总建模成本更低；向右表示累计查询运行时更低。

> **在这次流式对比中，ClickHouse Cloud 的端到端每美元性能好 1,996 倍，且汇总在插入期间保持最新。**

差距从准备路径就开始了。ClickHouse 在插入时对原始报价排序并构建当前汇总。Redshift 的流、后台排序和子 MV 刷新是分别推进的。它的下钻耗时长得太多，而聚合查询即使在读取依赖刷新的快照时也更慢。

这就是为什么 Redshift Serverless 在实时分析上比不上 ClickHouse Cloud。

## 总结

- **差距来自准备阶段，不是峰值算力**：ClickHouse 用 4 个 CPU 核完成的事，Redshift 需要 32 RPU 的 writer 加 3 台 MSK broker，而且还在三个独立阶段之间排队。
- **「汇总即插即得」是关键优势**：增量 MV 消费同一个已 flush 的插入 block，所以原始数据和预聚合零滞后；Redshift 的日 MV 必须由控制器 `REFRESH`，中位滞后 46 秒。
- **新鲜度差异会直接放大到查询延迟**：drill-down 中位 71.27 秒背后是「读增长的流式视图 + 后台排序未完成」；聚合中位 449.4 ms 背后是「读上一次刷新快照」。
- **1,996 倍是三个因子的乘积**：19.0 倍（成本）× 104.8 倍（运行时）。单独看任一项都不足以解释结论，这也说明成本与延迟必须一起度量。
- **口径要看清楚**：writer 按 32 RPU 建模，但延迟与新鲜度数据来自 128 RPU 的长跑；两侧实际摄入进度也不同（Redshift 999,933 行/秒，ClickHouse 约 86 万行/秒）。引用这类基准时要回看 footnote，而不是只看头条倍率。
- **Redshift 的「按次刷新」并非缺陷而是契约**：`REFRESH ... RESTRICT` 只从已提交的父状态更新子表，datashare 只分离读写计算。理解这一点才能判断你的场景是「可以接受几十秒滞后」还是「必须实时」。
