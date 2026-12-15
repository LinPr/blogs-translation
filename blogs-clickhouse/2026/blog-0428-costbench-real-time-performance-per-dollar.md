# CostBench：把实时分析真正放到测试台上

> 原文标题：CostBench: Putting real-time analytics to the test
> 原文链接：https://clickhouse.com/blog/costbench-real-time-performance-per-dollar
> 发布日期：2026-11-20

---

## 核心要点

- 实时分析的「每美元性能」由两部分共同决定：**把到达数据准备到可查询态的成本**，以及**这种准备给查询引擎留下多少工作**。
- CostBench 在持续负载下把两者当成一个连续工作负载来测：一边以每秒 100 万行的目标速率摄入新数据并保持可查询，一边按固定节奏跑聚合查询与下钻查询。
- 用各厂商推荐的实时摄入路径，向 ClickHouse Cloud、Snowflake、Databricks、BigQuery、Redshift Serverless 推入 **1132 亿行**股票行情数据。
- ClickHouse Cloud 在「新鲜数据路径成本」「查询服务成本」「累计查询运行时间」三项上都最低；被对比方案端到端的每美元性能差 **412–1,996 倍**。
- 与上一轮只测查询侧（23–101 倍）相比，把数据准备纳入后差距扩大到 412–1,996 倍，说明完整路径对每美元性能的影响和查询执行本身一样大。
- 存储成本被排除在评分之外，因为基准时长内它的影响很小：以 ClickHouse Cloud 与 Snowflake 为例，37 小时摊到存储上分别只增加约 $0.50 和 $0.81。

## 导读

大多数数据仓库基准都在「数据已经加载好」的前提下比查询速度，但真实系统从不处于这个状态：数据一直在进来，查询一直在跑。这篇是 CostBench 系列的第一篇，解决的问题是把「新鲜数据路径」——摄入、维护利于裁剪的物理布局、维护最新预聚合——纳入成本度量。作者的论证线索是：准备数据本身要钱，而准备得好不好又决定了查询要花多少钱和多久，把三者合成一个分数才能看清端到端差距。读完能拿到一套可复现的公平性控制（同一份数据、同一客户端、同一节奏、对齐资源），以及为什么「能跟上摄入」和「能高效查询」是两件不同的事。

---

## TL;DR

**实时的每美元性能，同时取决于让新到数据保持可查询的代价，以及这种准备给查询引擎留下多少活。**

* CostBench 在持续负载下把这两种效应当成一个连续工作负载来衡量：新数据行不断被摄入并变得可查询，同时聚合查询与下钻查询持续运行。
* 我们用各厂商推荐的实时摄入路径测试了 ClickHouse Cloud、Snowflake、Databricks、BigQuery 和 Redshift Serverless，以每秒 100 万行的目标速率流式写入超过 1000 亿条股票行情。
* ClickHouse Cloud 的新鲜数据路径成本、查询服务成本和累计运行时间都是最低的。被测试的替代方案端到端每美元性能差 **412–1,996 倍**。
* 本文开启一个系列，逐篇 1:1 追踪这些结果背后的架构与计费。

**这是 CostBench 系列的第 1 篇。**
其他篇目：[Snowflake](https://clickhouse.com/blog/clickhouse-vs-snowflake-real-time-performance-per-dollar) · [Databricks](https://clickhouse.com/blog/clickhouse-vs-databricks-real-time-performance-per-dollar) · [BigQuery](https://clickhouse.com/blog/clickhouse-vs-bigquery-real-time-performance-per-dollar) · [Redshift](https://clickhouse.com/blog/clickhouse-vs-redshift-serverless-real-time-performance-per-dollar) · [为什么 ClickHouse Cloud 胜出](https://clickhouse.com/blog/why-clickhouse-cloud-wins-at-real-time-analytics)

## 从新鲜数据到快速查询的这条路径，决定了每美元性能

[实时分析系统](https://clickhouse.com/blog/selecting-a-real-time-analytical-database)要在一个不断变化的数据集上服务查询。新行持续到达，而用户、应用和智能体查询的数据可能已经横跨数十亿甚至[数万亿](https://clickhouse.com/blog/how-tesla-built-quadrillion-scale-observability-platform-on-clickhouse)行。每一条新行都必须变得可查询，同时那些查询还得继续跑。

[CostBench](https://clickhouse.com/blog/costbench-data-warehouse-cost-performance) 衡量云数据仓库之间实时分析的端到端性能与成本。它的首批结果显示，查询引擎只是这些系统差异的一部分：

> 各系统在「把到达数据从抵达带到可查询」这件事的成本与效率上，差异极其悬殊。

**在持续负载下，这项工作的影响可以和查询执行本身一样大：它有自己的直接成本，而它产生的数据状态又决定了查询引擎还剩下多少工作。**

本轮用 push 式摄入测试了 ClickHouse Cloud、Snowflake、Databricks、BigQuery 和 Redshift Serverless。新行情持续到达，聚合查询与下钻查询同时运行，因此每个系统都必须一边准备新数据、一边回答查询。

我们先说明是什么让数据变得「可查询」，再把各系统置于持续负载下。结果揭示出运行时间与成本两方面的差距。接下来我们会解释 CostBench 如何把这些维度组合起来，以及为什么「从一条到达的行到一个当下的答案」这段路径如此重要。

## 什么让数据变得可查询

考虑一个关于股票行情的常见分析问题：**每天到达多少条 AAPL 行情更新？**

查询会筛出 AAPL、按天分组、再数出每组的行数：

```sql
SELECT day, COUNT(*)
FROM quotes
WHERE sym = 'AAPL'
GROUP BY day;
```

这正是分析系统天生该跑得很快的那类查询。

> **可查询的数据**，是指经过组织与准备，让查询引擎在查询时读更少数据、做更少工作的数据。

对我们的 **「每天多少 AAPL」查询**来说，有三个步骤能让引擎读更少、做得更少。

### 按列存储数据

我们的查询需要 `sym` 来找到 AAPL 的行情、需要 `day` 来分组，其他列一概不需要。

[列式存储](https://en.wikipedia.org/wiki/Data_orientation)让引擎只读这两列、跳过其余部分。在下面的例子里，这意味着**读 2 列而不是 7 列**。

[交互式图示：列式存储只读需要的两列](https://clickhouse.com/uploads/costbench_p01_01_frame_fit_20261103_5b1a9dfc5b.html)

#### 研究背景：列式存储

列式存储有很长的研究史。[《A Decomposition Storage Model》](https://doi.org/10.1145/318898.318923)（Copeland 与 Khoshafian，SIGMOD 1985）考察了把各属性分开存储以及其中的权衡。Monet 那篇[《Database Architecture Optimized for the New Bottleneck: Memory Access》](https://www.vldb.org/conf/1999/P5.pdf)（Boncz、Manegold 与 Kersten，VLDB 1999）则探讨了数据库布局与算法如何更高效地利用内存层次。

这些论文为「为什么在查询执行开始之前，数据的排列方式就已经很重要」提供了背景。

### 为向量化执行与数据块裁剪组织数据

列式布局也帮助引擎高效处理它读到的数据。一列的值在内存里连续存放，引擎就能用简单的循环对一整块值施加操作。这种[向量化执行](https://www.cidrdb.org/cidr2005/papers/P19.pdf)降低了逐行处理的额外开销。合适的操作还能用上 [SIMD 指令](https://en.wikipedia.org/wiki/Single_instruction,_multiple_data)，一条指令处理多个值。

在读一块已存储数据之前，引擎会检查它的元数据，当元数据显示这块不可能包含符合查询过滤条件的值时就直接跳过。这就是**数据块裁剪**。

我们的查询已经只读 `sym` 和 `day` 两列了。但在未排序的例子中，AAPL 的行情出现在全部三个数据块里，引擎必须把三块都读一遍。

按 `sym` [排序](https://en.wikipedia.org/wiki/Database_index#Clustered)能让同一只股票的行情聚在一起。对 `WHERE sym = 'AAPL'`，引擎现在只读**一个 AAPL 数据块**，跳过 MSFT 和 NVDA 的块。剩下**三条 AAPL 行情**需要按天分组计数。

[交互式图示：按 sym 排序后只读一个数据块](https://clickhouse.com/uploads/costbench_p01_02_frame_fit_20261103_7fead9a906.html)

#### 研究背景：向量化执行

[《MonetDB/X100: Hyper-Pipelining Query Execution》](https://www.cidrdb.org/cidr2005/papers/P19.pdf)（Boncz、Zukowski 与 Nes，CIDR 2005）解释了按块处理值如何降低逐元组解释的开销，同时避免整列执行那种巨大的中间结果。

这有助于区分上面两件事：裁剪减少了引擎要处理的数据量；向量化执行让处理剩下的数据更高效。

#### 研究背景：物理排序与数据块裁剪

[《C-Store: A Column-oriented DBMS》](https://www.vldb.org/archives/website/2005/program/paper/thu/p553-stonebraker.pdf)（Stonebraker 等，VLDB 2005）描述了把列式数据按选定键排序存放在 projection 中，从而支持高效查找与压缩。[《Small Materialized Aggregates》](https://www.vldb.org/conf/1998/p476.pdf)（Moerkotte，VLDB 1998）解释了紧凑的摘要信息（包括最小值和最大值）如何让查询跳过无关的数据块。

把这些想法合起来就解释了上面的例子：按股票代码排序把每只股票的行情集中到更少的数据块里，而数据块元数据让引擎知道哪些块可以跳过。

### 预聚合以减少查询期的工作

在数十亿甚至数万亿行的规模上，扫描并聚合原始数据对交互式分析来说可能太慢。而当这些查询反复执行时（仪表盘里很常见），计算成本还会不断累积。

[预聚合](https://en.wikipedia.org/wiki/Aggregate_\(data_warehouse\))把这项工作从每次查询中移出来，放进数据准备阶段。它维护一组小得多的汇总行，从而既减少读取的数据量，也减少查询期的分组与聚合。汇总行保留了查询需要的分组维度和聚合结果，让引擎可以合并已准备好的结果，而不是从单行重新计算。

在我们的例子里，裁剪之后剩下**三条 AAPL 行情**要按天分组计数。预聚合提前把这些计数准备好：按 `sym` 和 `day` 对行情分组，并为每组算出 `COUNT(*)`。这样**九条行情变成四行汇总**，每行是一只股票在某一天的计数。

由于查询仍然可能对汇总行做过滤，预聚合数据同样受益于便于裁剪的物理布局。我们的汇总行按 `sym` 排序。对 `WHERE sym = 'AAPL'`，引擎只读**两行 AAPL 汇总**，跳过 MSFT 和 NVDA 的行。这两行里已经包含每日计数——**D1 两条行情、D2 一条**——所以引擎不再需要在每次执行时对单条 AAPL 行情做分组计数。

对监控市场活动这类对时间敏感的用例，这些汇总必须与底层行情保持同步，理想情况下应当在新行情变得可查询时同步更新。

[交互式图示：预聚合把九条行情压成四行汇总](https://clickhouse.com/uploads/costbench_p01_03_frame_fit_20261103_7cdc6af916.html)

#### 研究背景：预聚合与增量维护

[《Implementing Data Cubes Efficiently》](https://dsf.berkeley.edu/cs286/papers/datacube-sigmod1996.pdf)（Harinarayan、Rajaraman 与 Ullman，SIGMOD 1996）研究了预计算聚合视图如何减少重复的查询工作。[《Maintenance of Data Cubes and Summary Tables in a Warehouse》](https://doi.org/10.1145/253260.253277)（Mumick、Quass 与 Mumick，SIGMOD 1997）则描述了如何根据底层数据的变化更新聚合汇总。

这些论文为「提前准备好每日计数、并在新行情到达时维护它们，从而减少每次查询剩下的分组与计数工作」提供了背景。

对我们的 AAPL 查询来说，**列式存储**让引擎跳过无用字段，**按 `sym` 排序**让它跳过无关股票，**最新的预聚合**让它跳过对单条行情的分组与计数。这些准备合起来，让数据**对这类分析查询变得可查询**：查询引擎读得更少、算得更少。

---

## 实时每美元性能最高提升 1,996 倍

这就是 ClickHouse Cloud 在 CostBench 持续负载测试中给出的结果。看看它能为你的数据做什么——今天就来注册。

[试用 ClickHouse Cloud](https://console.clickhouse.cloud/signUp?loc=blog-cta-3112-up-to-1-996-better-real-time-performance-per-dollar-try-clickhouse-cloud&utm_blogctaid=3112)

---

## 实时系统必须在数据到达时就把它变得可查询

在固定数据集上，这些准备可以在查询开始之前完成。而在实时系统里，新行持续到达，查询也一直在跑。

> 「实时系统应当能访问实时数据，这样才有可能基于**最新鲜的数据**做出实时决策。」—— [Instacart Engineering](https://tech.instacart.com/real-time-fraud-detection-with-yoda-and-clickhouse-bd08e9dbe3f4)

我们把「把每条新行从抵达带到可查询」这段持续进行的工作叫做 **fresh-data path**（新鲜数据路径）。它包含三项必须并行常驻的职责：

[交互式图示：fresh-data path 的三项职责](https://clickhouse.com/uploads/costbench_p01_04_frame_fit_20261103_95d4eeb771.html)

{{< figure src="/images/posts/clickhouse/blog-0428-costbench-real-time-performance-per-dollar/01-flow.svg" caption="fresh-data path 的三项职责与两条查询路径：三项职责并行常驻并共同决定查询引擎还剩多少工作，① 只是入口，②③ 完成得如何直接决定查询侧的扫描与聚合量。" >}}

① **把新鲜数据摄入列式存储**，随到随写。

② **维护利于裁剪的物理布局**，对事件级数据与预聚合数据都通过排序、聚簇、分区或等价结构来实现。

③ **在新数据到达时维护最新的预聚合**，把常见的分组与聚合工作挡在查询期之外。

这些是逻辑上的职责，不是严格的执行顺序。系统可以把它们融合进同一条写入路径——例如先把到达的行排序、再计算预聚合、再对结果排序，然后才把两种表示写入存储。另一些系统则在摄入之后异步完成其中一部分工作。

索引、元数据、compaction 以及其他厂商特有的结构，也会影响这项工作的成本与效率。

**在 fresh-data path 之外，查询引擎还服务两条典型分析路径。两者都依赖前面描述的数据准备：**

* **预聚合路径**：交互式聚合查询依赖 ③，把重复的分组与聚合挡在查询期之外。如果它们对汇总行做过滤，还依赖 ② 来裁剪无关的数据块。

* **事件级路径**：选择性下钻查询直接读事件级数据，因此依赖 ② 来避免扫描掉大部分数据。即便这些查询要花几秒，也是裁剪让它们在大规模下可行；它们可能仍要对剩余的行做分组或聚合。

## 高效的 fresh-data path 既降低自身成本，也减少留给查询的工作

> 一个系统可以维持摄入，同时它的「可查询性」正在落后。

跟得上到达的数据，并不保证系统跟得上「高效查询这些数据」所需的全部工作。

这个落差会影响**答案新鲜度**：新行情可能被及时摄入了，但一条风险查询仍可能给出基于过时市场视图的结果。

它也会影响**查询效率**，即便查询能看到最新数据。如果排序或预聚合落后了，查询引擎可能得扫描更多数据、调和更新的行，或在查询期重复做分组与聚合。

下面的交互图展示了数据持续流入时的第二种效应。观察循环播放或拖动滑块，就能看到随着排序与预聚合追赶上来，查询引擎的扫描与聚合工作如何缩小——当准备落后时又如何变大。

[交互式图示：准备落后时查询侧工作如何膨胀](https://clickhouse.com/uploads/costbench_p01_05_frame_fit_20261103_a8012fd40b.html)

这些额外的查询工作消耗读侧算力，让查询更贵、答案更慢。因此一条高效的 fresh-data path 有三重回报：**更低的准备成本、更低的查询成本、更快的答案**。

## CostBench 在持续负载下测量准备成本、查询成本与运行时间

CostBench 跟踪同一个持续增长的数据集，从摄入、行可见性、事件级布局维护一直到预聚合新鲜度，同时按固定节奏运行聚合查询与下钻查询。查询定义保持不变，但它们的答案必须持续把新到达的数据算进去。这让两侧都变得可见：保持数据可查询的直接成本，以及从系统实际达到的状态服务查询的性能与成本。

> 首批结果显示，有些系统维持住了摄入，但预聚合延迟在累积、或查询延迟在上升——把更多工作推到了读路径上，抬高了查询服务成本。

### CostBench 如何保证对比公平

本轮对 **ClickHouse Cloud**、**Snowflake**、**Databricks**、**BigQuery** 和 **Redshift Serverless** 使用 **push 式摄入**：同一个共享客户端直接通过各系统推荐的低延迟摄入路径发送数据流。四项控制措施在尊重各系统架构的前提下保持可比：

* **相同工作负载**：每个系统收到同一份 1132 亿行的美国最优买卖报价（NBBO）股票行情数据集、相同 schema、相同布局意图、每秒 100 万行的目标摄入速率、相同查询与相同节奏。

* **可比资源**：在能做出有意义对比的地方对齐了读侧算力；对可配置的新鲜数据路径算力，使用在标定过程中能维持目标速率的最小测试配置。

* **完整的平台路径**：每个系统都使用其推荐的实时架构，配低延迟 push 式摄入路径。托管与 serverless 服务保留原生伸缩能力，其计量工作量仍计入基准成本。

* **同一套 harness**：同一批源文件、解码逻辑、客户端主机、速率控制器、调度器、计时与记录逻辑驱动所有系统；只有目的端适配器不同。

我们在各系统之间为原始数据和每日预聚合配置了相匹配的排序键或聚簇键。这些布局支撑工作负载中的股票符号过滤。预聚合按股票符号和日期对行情分组，维护聚合查询所用的计数、求和以及价格最小值和最大值。因此每个系统都必须在新行到达时为同一套查询工作负载维持相同的准备状态。

后续轮次还可能测试**pull 式**变体，即使用一个共享的外部数据流，以更完整地描绘实时的每美元性能。

> 共享 harness 把工作负载固定住。CostBench 测的是各系统如何应对它。

#### 基准方法论与公平性控制

**摄入模型**

客户端从 Parquet 文件读取 NBBO 数据，解码成原始行，然后通过各平台厂商推荐的低延迟实时摄入路径，把数据流直接推入目标表。后续轮次将测试使用一个共享外部数据流的 pull 式变体。

**工作负载模型**

在[实时分析系统](https://clickhouse.com/blog/selecting-a-real-time-analytical-database)中，新事件在源头以应用驱动的速率持续产生。未来的行尚未存在，所以数据库从不会被交付一整个待加载的历史积压、要求尽快灌完。CostBench 用 Parquet 文件作为确定性来源来复现这种运行条件：解码其中的行，以一个受控节奏的连续流释放出来，同时各平台维持到达数据的可查询性并服务定时查询。

**数据集与活跃窗口**

每个系统都收到同一份完整、1132 亿行、12 列的美国最优买卖报价（NBBO）股票行情数据集。

所有系统使用以下排序键或聚簇键：

* **事件级数据**：`(sym, t)` —— 股票符号与事件时间戳。
* **每日预聚合**：`(sym, day)` —— 股票符号与日期。

harness 把整个数据源作为一条不间断的流回放，目标速率每秒 100 万行，直到最后一行源数据被摄入。恰好按目标速率计算，这个活跃摄入窗口会持续约 31.4 小时；实际观察到的时长因系统而异。

**共享摄入客户端**

相同的源文件、schema、行解码逻辑和工作负载生成代码驱动了 ClickHouse Cloud、Snowflake、Databricks、BigQuery 和 Redshift Serverless。对每个系统，客户端都跑在同一台 AWS EC2 m6i.8xlarge 上，使用相同的速率控制器，并调整批次大小与 worker 并行度来把目的端节奏控制在目标附近。

**最佳实践的平台配置**

只有目的端特有的投递适配器发生变化。在每个平台内部，我们使用其厂商推荐的低延迟 push 式实时摄入路径，以及有文档记载的保持到达数据可查询的最佳实践。这些路径之间的差异本身就是基准的一部分。

**资源规格策略**

在平台允许做出有意义对比的地方，我们按估算的 CPU 容量对齐了读侧算力。对可配置的新鲜数据路径算力，我们使用在标定过程中能维持每秒 100 万行目标速率、同时保持到达数据可查询的最小测试配置。托管与 serverless 组件使用其原生伸缩，其计量工作量仍属于基准成本的一部分。观测到的端到端吞吐量与配置的目标值分开报告。

**共享查询驱动**

从摄入开始直到最后一行源数据，同样的四条交互式聚合查询每 10 分钟运行一次，同样的两条选择性下钻查询每小时运行一次，使用完全相同的固定速率调度、计时与结果记录逻辑。

**查询工作负载**

这套工作负载是刻意设计来压测 fresh-data path 效率的：查询贯穿整个摄入过程运行，且它们的答案必须把新到达的数据算进去，而不是一个固定的历史切片。因此每个系统都必须一边继续为这些查询准备新鲜数据，一边持续服务它们。

查询的标签描述的是数据路径，而不是 SQL 本身是否包含聚合：聚合查询读的是维护好的预聚合；下钻查询直接从事件级行计算。

**新到达的数据如何进入查询**

六条查询都覆盖到目前为止已摄入的全部历史，没有日期或时间截断：

* **按符号过滤的查询（A1、A2、D1、D2）**：选定的符号保持不变，但其匹配数据随着更多行情到达而持续增长。例如 `sym = 'AAPL'` 会把新摄入的 Apple 行情与更早的行情一起纳入。八符号自选列表同理。
* **不带符号过滤的查询（A3、A4）**：这些查询通过维护好的每日预聚合覆盖所有符号。新摄入的行情会贡献给用于查询历史价格区间与每日市场活动的汇总。

对聚合查询来说，这些新到的行情必须被并入预聚合。对下钻查询来说，新的事件级行必须以支持高效过滤的布局可用。

**每条查询做什么**

**[交互式聚合查询（A1–A4）](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/queries_mv.sql)** 读取持续维护的每日预聚合。A1 返回单个符号的全时段摘要；A2 汇总一个八符号自选列表；A3 找出各符号历史价格区间最大的；A4 按天返回全市场活动。A1 和 A2 使用前导的 `sym` 布局键，A3 和 A4 读取完整的汇总。

**[选择性下钻查询（D1–D2）](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/queries_raw.sql)** 直接读取某个符号全部历史的事件级数据。D1 构建带 VWAP、波动率、价差与行情数量的小时级 OHLCV 柱；D2 返回单行风险与流动性画像，覆盖中间价波动率、价差分布与尾部百分位、订单簿不平衡度，以及价差与深度的相关性。

**数据准备如何匹配查询**

这套工作负载同时检验了两种准备形式。D1/D2 按 `sym` 过滤原始数据，而 `sym` 是 `(sym, t)` 的前导列。A1/A2 按 `(sym, day)` 中同一个前导列过滤每日汇总；A3/A4 读取覆盖所有符号的汇总。

每日预聚合按 `(sym, day)` 分组，维护 A1–A4 所用的计数、求和、最小值与最大值。例如总行情数来自对已准备好的行情计数求和，而平均价差来自累计价差和除以累计行情数。

**缓存策略**

所有系统都禁用了查询结果缓存，让测得的运行时间反映查询执行本身，而不是取回一个先前算好的答案。这也符合工作负载的新鲜度要求：新到达的数据必须贡献到答案里，因此早先缓存的结果可能已经不再最新。

普通的底层数据缓存允许保持温热，以反映持续运行的状态。这些缓存能降低读数据的成本，但不能替代查询执行：引擎仍然必须处理新到达的数据，并完成每条查询所需的过滤、调和或聚合。

[完整的基准定义、被接受的运行、结果、成本汇总与复现步骤](https://github.com/ClickHouse/CostBench/tree/main/full-path-realtime/quotes)都在 CostBench 仓库中开放。

## 差距在数据还在到达时就已拉开

随着数据集增长到 1132 亿行，各系统一直在准备新鲜行情并回答查询。下面三张图展示了沿途累积的量：新鲜数据路径成本、归一化后的查询服务成本、以及查询运行时间。

[交互式图表：三项指标随数据量增长](https://clickhouse.com/uploads/costbench_p01_08_frame_fit_20261103_5d25823104.html)

ClickHouse Cloud 在三张图里都贴近底部。在被接受的对比中，它在保持到达数据可查询上花得更少，在服务被测查询上花得更少，回答它们也用时更少。它的优势在摄入还在进行时就已经可见了。

这三项结果是相互关联的。高效地准备数据本身有直接成本，但它也改变了留给查询引擎的工作量。CostBench 把准备成本、查询服务成本和查询运行时间合成一个分数，来展示它们的总体影响。

## 把运行时间与成本折成每美元性能

一条快查询有用；但在新数据不断到达的同时经济地交付它，才是完整挑战。CostBench 把上面三项输入组合起来：

1. **新鲜数据路径成本**：整个摄入过程中的摄入、布局维护与预聚合。
2. **归一化查询服务成本**：被测查询工作负载按适用的读侧算力单价计价。
3. **累计查询运行时间**：在摄入持续期间回答被接受查询所花的时间。

[交互式图表：三项输入如何合成一个分数](https://clickhouse.com/uploads/costbench_p01_09_frame_fit_20261103_8e87af561d.html)

分数是「合并成本 × 累计查询运行时间」。成本越低分数越好；查询越快分数也越好。每个厂商的结果都与其匹配的 ClickHouse 基线对比。

> 这个分数奖励那些既经济地保持到达数据可查询、又能快速服务工作负载的系统。越低越好。

数据库存储成本被排除在分数之外，因为在基准时长内它的影响很小；详见下面的计算说明。

#### 分数计算与计量归一化

**全路径分数意味着什么**

这个分数回答一个问题：
**你在哪里能用每一美元换到最多的全路径实时性能？**

它把「持续到达的数据保持可查询的成本」与「服务同一套查询调度的成本加总运行时间」合并在一起。更低的分数意味着在持续摄入下，更低的端到端成本与更快的查询服务这一更好的组合。

**计算方式**

端到端分数 =（新鲜数据路径成本 + 归一化查询服务成本）× 总查询运行时间。越低越好。

**新鲜数据路径成本**

新鲜数据路径这一项，使用接受完整 1132 亿行数据流、并保持事件级与预聚合数据可查询的完整摄入成本。可配置算力按观测到的活跃时长计价；托管与 serverless 服务使用其计量工作量。

**归一化查询服务成本**

我们把查询成本归一化为**累计端到端运行时间 × 读侧算力单价**，就像算力按秒计费一样。**这样比较的是各系统在同样的付费计算时间内完成了多少查询工作。**秒级归一化消除了空闲超时和最小计费窗口带来的差异。

对本基准，我们把这一计算施加到摄入运行期间相同数量的查询执行上，并按数据集进度配对。每次执行的完整端到端运行时间乘以适用的读侧算力单价，再求和。得到的是一个归一化的对比成本，而不是真实账单的重建。

**存储成本呢？**

数据库存储被排除在分数之外。CostBench 早前针对约 1132 亿行的实验说明了它在短时摄入运行中的有限影响：[实测的原始表与预聚合占用](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/t2/storage.json)按基准记录的 [ClickHouse](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/costs/summarize_queries.sh#L43-L47) 与 [Snowflake](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/costs/pricings/gen2_warehouse.json) 存储单价折算，大约相当于 **ClickHouse Cloud 每月 $9.83、Snowflake 每月 $16.07**。

把这两份完整占用按整个 **37 小时的运行**计费（以 730 小时/月换算），分别只会增加约 **$0.50 和 $0.81**。这里刻意按最终占用全程计费，尽管数据集在摄入期间是增长的。作为参照，当前对比的新鲜数据路径成本分别是 **$28.69 和 $79.42**。这些存储估算只是说明量级；它们不是本次运行实测的存储账单。[当前成本结果](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/t2/charts/run14/full_path_cost_performance_clickhouse_vs_snowflake_summary.json)。

在更长的保留周期下，存储成本会变得更重要。这里的排除只针对数据库存储；所需的摄入基础设施，包括 [Redshift 的 MSK broker 存储](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/redshift-serverless/results/t2/msk_cost.json)，仍计入新鲜数据路径成本。

**边界与排除项**

新鲜数据路径成本覆盖完整的 1132 亿行摄入。查询服务成本与总运行时间覆盖活跃摄入期间被接受、已匹配的查询。存储、免费额度、折扣、空闲容量、最小计费、摄入后查询、失败尝试以及常备的兜底容量均被排除。被接受查询成本模型中与厂商相关的兜底分配仍然计入。

**排名方式**

每个厂商的端到端分数除以其匹配的 ClickHouse 对比分数。ClickHouse 在每次对比中都是 1× 基线。

**相关方法论**

这把 CostBench 早前关于[计量粒度](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison#a-note-on-metering-granularity)与[整体成本性能排名方法](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison#how-we-measure-overall-cost-performance-ranking)的做法，从查询侧测试扩展到了完整的 fresh-data path。

## fresh-data path 拉大了每美元性能的差距

我们从这样一个命题开始：

> 在持续负载下，保持数据可查询对每美元性能的影响，可以和查询执行本身一样大。

现在结果显示了这种影响能有多大。

### 查询侧性能：23–101 倍优势

早前的[查询侧对比](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison)从已加载好的数据集出发，测量查询服务成本与运行时间。ClickHouse 在那轮中领先：Databricks、Snowflake、Redshift Serverless 和 BigQuery Capacity 的查询侧分数**高出 23–101 倍**。

[交互式图表：查询侧的分数对比](https://clickhouse.com/uploads/costbench_p01_10_frame_fit_20261103_29c92c944f.html)

本轮提出了一个更宽的问题：当新鲜数据持续到达、每个系统都必须在服务查询的同时准备它，每美元性能会变成什么样？

### 端到端性能：412–1,996 倍优势

在持续摄入基准中，Snowflake 的端到端分数比其匹配的 ClickHouse 基线**高 412 倍**；BigQuery Capacity **438 倍**，Databricks **752 倍**，Redshift Serverless **1,996 倍**。越低越好。

[交互式图表：端到端的分数对比](https://clickhouse.com/uploads/costbench_p01_11_frame_fit_20261103_7ce57cd44a.html)

更大的差距区间来自更宽的基准范围：数据准备与查询服务同时运行。它说明完整路径对每美元性能的影响能有多大。

### 完整路径为什么重要

最后一张图把运行时间与成本放在一起。在被接受的对比中，ClickHouse Cloud 同时拥有最低的累计查询运行时间和最低的准备成本与归一化查询服务成本之和。

[交互式图表：运行时间与成本的联合视图](https://clickhouse.com/uploads/costbench_p01_12_frame_fit_20261103_f5810a7c75.html)

它的 fresh-data path 在插入到达的数据块时就完成排序与预聚合。原始数据与汇总同步推进，因此查询可以用上当下已准备好的数据，而不必等待一个独立的汇总刷新周期。

#### 研究背景：ClickHouse 的架构

[《ClickHouse — Lightning Fast Analytics for Everyone》](https://www.vldb.org/pvldb/vol17/p3731-schulze.pdf)（Schulze 等，PVLDB 2024）描述了这些例子背后的引擎机制。3.1–3.3 节覆盖存储 part、裁剪与 merge 期转换，包括对增量物化视图的讨论。第 4 节解释查询处理与向量化执行。

这篇论文提供架构背景；本文的每美元性能结果来自 CostBench 的实测。

这把结果又连回了 AAPL 那个例子。读更少的列、裁剪无关数据、复用已准备好的聚合，都在减少查询工作。

> 实时系统必须在数据集变化时保持这些优势。在这些对比中，ClickHouse Cloud 以测得的最低成本做到了这一点。

各厂商的深度分析会考察每个系统把准备功夫花在哪里，以及当它落后时会发生什么。[ClickHouse Cloud 与 Snowflake 的对比](https://clickhouse.com/blog/clickhouse-vs-snowflake-real-time-performance-per-dollar)会沿着摄入、物化视图刷新、查询编译和计费，把 412 倍这个结果追踪到底。

> 💡 **译注**：为什么「准备数据」这件事必须和查询性能一起算钱？因为实时系统里这两笔开销是此消彼长的：Skip index、排序、预聚合都要在写入侧持续付出算力，但换来的是查询侧读更少数据、算更少行。传统基准把数据预先加载好，等于让被测系统白拿这份准备成果——准备好的一方不用为准备付钱，没准备好的一方也不因准备不足而受罚。CostBench 把两侧放回同一条时间线，才让「412–1,996 倍」这种差距显现出来。反过来说，如果一个系统读取模式极其固定、查询量很小，那么写侧准备的成本可能超过收益，这个分数对它就未必友好。

## 总结

- **实时成本必须分两段算**：fresh-data path（摄入 + 布局维护 + 预聚合）和查询服务。只测查询侧只能看到 23–101 倍的差距，把准备纳入后端到端差距扩大到 412–1,996 倍。
- **「跟得上摄入」不等于「能高效查询」**：系统可以维持摄入速率，同时让预聚合延迟累积、查询延迟上升，把工作推给读路径。这个落差同时损害答案新鲜度和查询效率，两类损失都要付费。
- **公平性靠四项控制**：同一份 1132 亿行数据与 schema、同一台 m6i.8xlarge 客户端与速率控制器、各平台自身推荐的摄入路径、最小可行算力而非过量配置。差异来自架构本身，不是配置差异。
- **分数是「成本 × 运行时间」**：分数越低越好，ClickHouse 为 1× 基线。它奖励既经济地准备数据、又快速完工的系统；存储被排除是因为 37 小时里它只值约 $0.50–$0.81。
- **缓存被刻意禁用**：查询结果缓存全线关闭，否则测到的是取回旧答案而不是执行查询；底层数据缓存保持温热，以反映持续运行的真实状态。
- **适用边界**：本轮只测 push 式摄入、单一 NBBO 行情数据集、固定查询集，pull 式变体与更广的数据形态留待后续轮次。
