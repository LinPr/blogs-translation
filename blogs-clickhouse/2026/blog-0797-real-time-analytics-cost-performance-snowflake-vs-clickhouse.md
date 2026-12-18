# 实时分析的端到端成本性能：Snowflake 对比 ClickHouse Cloud

> 原文标题：The end-to-end cost-performance of real-time analytics: Snowflake vs. ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/real-time-analytics-cost-performance-snowflake-vs-clickhouse
> 发布日期：2026-06-26
> 原文作者：Tom Schreiber, Mark Needham and Lionel Palacin

---

## 核心要点

- CostBench 把「持续写入 + 数据整理 + 预聚合保鲜 + 持续查询」四段一起计量。在 1000 亿行/28 小时的固定 100 万行/秒写入下，Snowflake 标准表方案维持新鲜数据可查的成本为 **$286.58**，ClickHouse Cloud 为 **$21.86**，前者贵约 **13 倍**。
- 计入查询成本后（同样的读侧 16 核、同样的查询节奏），Snowflake 标准方案的全链路成本性能分（越低越好）比 ClickHouse **差 969 倍**；改用 Interactive Tables 后收窄到 **180 倍**。
- 差距的主因是「保鲜机制」而非「查询速度」：Snowflake 物化视图由无 SLA 的后台服务异步刷新，实测持续落后 **60–72 分钟**；ClickHouse 的物化视图在写入路径上同步更新，与基表无延迟。
- Interactive Tables 把查询延迟大幅拉低，但成本转移到了刷新侧：为了守住 Snowflake 允许的最小 **1 分钟** target lag，刷新仓必须从 Gen2 Small（约 3 小时后掉队）一路加到 **Gen2 X-Large** 才能撑过 24 小时，28 小时刷新成本 **$1,814.40**，占全链路 **$1,927.80** 的绝大部分。
- 原料表存储不是决胜点：31.4 小时后 ClickHouse 原始数据 362 GiB（$9.83/月）、Snowflake 标准表 701 GiB（$17.31/月）、Snowflake Interactive 表 2.9 TiB（$74.12/月），相对算力与刷新成本都很小。
- 结论：实时分析不能用「静态数据上的热缓存查询」来度量。哪个系统能把「让新数据变成可查状态」这件事做便宜，才决定全链路成本。

## 导读

大多数数据库基准是这么做的：一次性灌入静态数据集，等系统整理好，再把每条查询跑很多遍，报最快的那次热缓存结果。这个数字回答不了实时分析的真问题——新数据持续到来时，让它变成「可查」要花多少钱、查询延迟会不会随数据量漂移。这篇文章用 ClickHouse 团队自建的 CostBench 框架，在同一套 100 万行/秒的实时写入负载下，把 Snowflake（标准表 + 物化视图、Interactive Tables 两条路径）与 ClickHouse Cloud 的写入、整理、预聚合刷新、持续查询四段成本逐项拆开对比。读完你能拿到每个环节的具体金额、延迟曲线走向，以及为什么「刷新机制」而不是「查询引擎」才是决定全链路成本的那个变量。

---

## 太长不看（TL;DR）

衡量实时分析的基准必须端到端地度量系统：新鲜数据进来、数据被维护成「可查」状态、查询快速返回，以及维持这整条路径运行的成本。

这正是 CostBench 度量的东西。它把持续写入、数据维护和查询执行的成本与延迟放在一起抓，因为不同系统把工作量花在不同的地方。

一个只读的、建立在静态数据集上的基准，只能展示数据已经准备好之后查询有多快。它既展示不出「把数据变成可查状态」的成本，也看不出在新数据持续到来、并行维护的同时查询是否还能保持快。

本文用 CostBench 覆盖整条实时分析链路，把 Snowflake 与 ClickHouse Cloud 对比一遍。

**更想看视频讲解？**

[这场 webinar](https://www.youtube.com/embed/_b-FD39YF5A?si=bgKNWKQSFv1ZigCU) 用视频形式讲了同一套基准故事，并更深入地看了结果背后的机制：全链路成本性能、持续变化的数据，以及为什么 ClickHouse 能做到「写入即可查」、物化视图与基表始终同步。

## 实时分析不是从查询开始跑的 {#realtime_analytics_does_not_start_when_a_query_runs}

> 实时分析从新鲜数据到达的那一刻就开始了。

在看板、用户或 AI agent 拿到快速答案之前，系统已经做了大量工作：摄取新行、把它们组织好以便裁剪、维护派生表、保持新鲜度，并留出足够的读算力给低延迟查询。

这条完整路径正是 [CostBench](https://clickhouse.com/blog/costbench-data-warehouse-cost-performance) 要度量的对象：不只是最后那次读查询，而是把新鲜数据变成快速答案的整个运行系统。

这也是我们[早先那个「可查数据」基准](https://clickhouse.com/blog/write-side-cost-performance-snowflake-clickhouse)背后的核心想法。我们度量了这条路径上一个重要方面：持续摄取数据 **并且** 让原始数据在物理上组织良好、便于快速分析读取，这件事的成本性能如何。

Snowflake [回应](https://www.snowflake.com/en/blog/engineering/efficient-snowflake-ingestion-query-ready/)了那个基准，给出了一组建议：使用不同的摄取方式、用更大的仓库做加载、在可用的情况下使用 Snowflake 更新的实时特性。

其中一些建议确实能改善 Snowflake 的配置。另一些回答的是另一个问题，比如当目标是最大吞吐而不是持续可查时，Snowflake 批量加载能有多快。但它们都指向我们一开始的那个原则：

> 实时分析系统应当按整条链路来度量，而不是拆成孤立的写入、维护、读取测试。

本文做的就是这件事。我们用 CostBench 把对比重做成端到端基准：持续写入、原始数据整理、预聚合保鲜、持续查询服务。我们测了 Snowflake 的两条路径：广泛可用的标准表方案，以及更新的 Interactive Tables 方案。

全部基准代码与结果都在 [CostBench 仓库](https://github.com/ClickHouse/CostBench/tree/main/full-path-realtime/quotes)。股票行情数据集需要[单独的数据许可](https://github.com/ClickHouse/CostBench/tree/main/full-path-realtime/quotes#data-source--licensing)，因此数据本身不能再分发。

## CostBench 度量的是完整的分析链路

> 灌入静态数据集、把每条查询跑多遍、报最快的热缓存结果，这既不反映实时分析系统的性能，也不反映它的成本。

大多数数据库基准都是：一次性灌入静态数据集，让系统充分整理，然后把每条查询跑多遍、报最快的热缓存结果。这样度量的是对稳定、已准备好的数据的重复读取。它展示不出把新鲜数据变成可查状态需要的时间和成本，也看不出当查询持续跑在不停变化的数据上、写入与维护与刷新并行进行、缓存永远无法收敛到某个静态视图时，查询会表现成什么样。

这就是我们做 CostBench 的动机。

CostBench 度量整条分析链路上的成本性能：

![CostBench 计量的四段链路：写入、写入即有序、预聚合保鲜、持续查询，四段同时运行，成本必须一起结算。](/images/posts/clickhouse/blog-0797-real-time-analytics-cost-performance-snowflake-vs-clickhouse/01-flow.svg)

① 新鲜数据持续到达。

② 系统把数据写下来，并让它变成[可查状态](https://clickhouse.com/blog/write-side-cost-performance-snowflake-clickhouse#what-does-query-ready-mean)。

③ 原始数据以有序布局保存，让后续查询能跳过大部分表，而不是全表扫描。

④ 系统维护预聚合数据，让延迟最低的那些查询在查询时读得更少。

⑤ 最后，系统必须在数据不断变化的同时持续提供快速答案，而写入、维护与刷新工作仍在后台运行。

> **CostBench 不是批量加载或回填基准**
> CostBench 模拟的是一个[实时分析系统](https://clickhouse.com/blog/selecting-a-real-time-analytical-database)，其中新鲜数据在源头持续产生，并且必须在到达时就变成可查状态。它不是批量加载或回填基准——那种基准问的是系统能把已经存在的数据多快加载完。

本文把这种方法论应用到 Snowflake 和 ClickHouse 上。

---

## 在 ClickHouse Cloud 上开始用实时分析

摄取新鲜数据、让它保持可查、用 ClickHouse Cloud 提供低延迟查询。几分钟就能开始，附赠 $300 免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1107-get-started-with-real-time-analytics-on-clickhouse-cloud-sign-up&utm_blogctaid=1107)

---

## 第一个基准度量了什么：可查的原始数据 {#what_our_first_benchmark_measured_queryready_raw_data}

我们的[原始基准](https://clickhouse.com/blog/write-side-cost-performance-snowflake-clickhouse)度量了完整[实时分析](https://clickhouse.com/blog/selecting-a-real-time-analytical-database)路径上的一个重要部分：把持续写入的新鲜原始数据变成可查原始数据的成本。

下面是最初的设置，以及 Snowflake 的主要意见——那些意见有助于把问题讲清楚。

![原始基准的整体设置](https://clickhouse.com/uploads/super_cool_02_cfb22bda80.gif)

### **① 数据集与排序键** {#dataset_and_ordering_key}

我们用了 [ClickBench](https://benchmark.clickhouse.com/) 的 web analytics 数据集，包含[一百多列以及原始的多列排序键](https://github.com/ClickHouse/ClickBench/blob/main/clickhouse-cloud/create.sql)，与 ClickBench 的[工作负载](https://github.com/ClickHouse/ClickBench/blob/main/clickhouse-cloud/queries.sql)一致。

这个选择是刻意的。很多 ClickBench 查询在 ClickHouse 里能从这个排序中受益，所以为了让后面的查询性能测量保持公平，我们在 Snowflake 里用了等价的 clustering key。

> **Snowflake 的意见：** 用一个更简单的 clustering key，并且避免由「重复原始 ClickBench 数据集以凑到 1000 亿行」所造成的人为到达模式。

这话说得对，下面扩展后的基准把这两点都处理了。不过它们其实回答的是不同问题：数据如何到达，以及系统为这个工作负载必须维护怎样的物理布局。

### **② 固定速率的持续写入** {#continuous_ingest_at_a_fixed_rate}

我们以大约每秒 100 万行、或约每秒 1 GB 未压缩数据的速率持续写入。

这不是最大吞吐加载测试。写入速率被刻意固定，用来模拟新数据持续到达的实时工作负载；目标是找出能维持这个速率、同时让表保持可查的**最小、最便宜**的 Snowflake 配置。

> **Snowflake 的意见：** 用 COPY INTO、Snowpipe Streaming、更大的仓库，以及 Gen2 仓库。

这些对其他写入测试来说是合理的选择。但在这个基准里，加载机制是次要的。问题不是 Snowflake 能多快加载完 1000 亿行，而是在实时分析场景中常见的、固定的实时写入速率下，跟上这个速率要花多少钱。

### **③ 可查的原始数据，不含预聚合** {#queryready_raw_data_not_preaggregation}

第一个基准聚焦于基表：新写入的原始数据进，可查的原始数据出。它没有度量物化视图。

> **Snowflake 的意见：** 更接近生产的配置应当把数据管道中更多环节纳入。

同意。这正是 CostBench 接下来补上的部分：派生数据维护、新鲜度，以及读取，与写入和原始数据整理并列。

### **④ 写入完成后再测读取** {#reads_measured_after_loading}

表达到 1000 亿行之后，我们把 ClickBench 查询工作负载跑了一遍，用于验证查询性能。

所以第一个基准并没有度量「在写入、clustering、刷新或其他维护工作持续进行的后台情况下」的持续查询服务。

> **Snowflake 的意见：** 用 Interactive Tables 和 Interactive Warehouses 来做高并发、低延迟服务。

有道理。第一个基准没有包含 Interactive Tables，因为它用的是大多数客户实际能用的 Snowflake 路径：带 clustering 的标准表。Interactive Tables 是更新的特性，目前只在部分区域提供。

因此在扩展后的基准里，我们两条路径都测：广泛可用的、使用标准表与物化视图的 Snowflake 配置，以及受支持区域里的 Interactive Tables 配置。

## 扩展后的基准回答更宽的问题 {#the_expanded_benchmark_addresses_the_broader_question}

在 Snowflake 发布回应之前，我们就已经开始把新的 CostBench 方法论用于[一个更宽的全链路基准](https://github.com/ClickHouse/CostBench/tree/main/full-path-realtime/quotes)。

这一次我们刻意从更容易的那一端开始：简单得多的数据集与排序键、更干净的到达模式，以及在数据不断移动的同时做持续读取——这套配置去掉了 Snowflake 对原始 ClickBench 测试提出异议的若干个因素。

后面我们会用更重的数据集重复。但首先，我们想在尽可能干净的情况下把全链路测出来。

![扩展基准的设置](https://clickhouse.com/uploads/super_cool_03_511670f5b9.gif)

### **① 更简单的数据集，按时间戳顺序写入** {#simpler_dataset_timestampordered_ingest}

我们使用一份[真实的股票市场行情数据集](https://github.com/ClickHouse/CostBench/tree/main/full-path-realtime/quotes#dataset)，来自[数据供应商](https://github.com/ClickHouse/CostBench/tree/main/full-path-realtime/quotes#data-source--licensing)授权，可访问数千亿行。

与 ClickBench 相比，它的形状简单得多：[12 列](https://github.com/ClickHouse/CostBench/tree/main/full-path-realtime/quotes#schema-vendor-agnostic)、一个简单的两列排序键，以及自然的时间戳顺序。

我们以每秒 100 万行的稳定速率、严格按时间戳顺序写入。按这个速率，系统每 28 小时会收到 1000 亿行新数据。

### **② 简单的 clustering key** {#simple_clustering_key}

这一次排序键 / clustering key 只有两列：`(sym, t)`——股票代码与时间戳。这已经是最自然最简单的形式了。

ClickHouse 按这两列[排序](https://github.com/ClickHouse/CostBench/blob/6fb94fd628b100db69bc2bf9f8d6f149eec54601/full-path-realtime/quotes/clickhouse-cloud/create.sql#L22)原始表，Snowflake 按这两列[聚簇](https://github.com/ClickHouse/CostBench/blob/6fb94fd628b100db69bc2bf9f8d6f149eec54601/full-path-realtime/quotes/snowflake/create.sql#L58)原始表。

### **③ 包含预聚合** {#preaggregations_included}

与原始基准不同，这一轮包含持续维护的预聚合。

也就是说，我们也度量了「在新行不断到达的同时让派生数据保持新鲜」的成本。

### **④ 在与布局匹配的查询上持续发压** {#continuous_queries_on_the_matching_layouts}

这一次，查询在新数据持续到达的同时持续运行。

工作负载包含两类查询：**打在预聚合数据上的看板查询**，以及**打在原始数据上的下钻查询**——后者的过滤条件与原始表的排序键 / clustering key 匹配。

**我们把系统的缓存保持开启。** 在静态数据的基准里，我们通常关闭查询结果缓存，以免测的其实是内存查找而不是引擎本身的性能。这里数据一直在变，缓存没什么用，保持开启更贴近真实使用。

**每条查询每轮只跑一次。** 这符合这些查询在实践中的用法：一次看板刷新、一次用户下钻、一次探索性的临时查询，都是针对数据的最新状态跑一次。

这样更直接地模拟了实时场景：写入、维护、保鲜与读取同时发生。

## ClickHouse Cloud 配置 {#clickhouse_cloud_setup}

对 ClickHouse Cloud，我们把写入和读取放在不同的 service 上，让写路径与查询路径彼此[隔离](https://clickhouse.com/blog/introducing-warehouses-compute-compute-separation-in-clickhouse-cloud)。

![ClickHouse Cloud 的写入与读取分离](https://clickhouse.com/uploads/super_cool_04_ed5d57168d.gif)

### **① 客户端配置** {#client_setup}

[客户端](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/ingest_parquet_dir.py)（基准驱动）被刻意保持简单，并且对 ClickHouse 与 Snowflake 执行完全一样的工作。

它直接从现成的 Parquet 文件里以二进制形式读取 row group，把它们合并成约 100 万行一批，再把这些批次发送给目标系统。客户端不做解码、不做解压、不做编码、不做压缩。

这一点很重要，因为 Snowflake 的回应把客户端侧成本列为第一个基准缺失的因素。在这套配置里，两个系统的客户端工作完全相同，且占用很少的 CPU 与内存，客户端侧成本不再是有效的区分因素。

### **② 写入 service** {#ingest_service}

写入跑在一个专用的 ClickHouse Cloud service 上，2 个节点，每个节点 2 个 CPU、8 GiB 内存。

这就[足够](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/results/utilization/writer/README_clickhouse_writer_utilization.md)持续摄取每秒 100 万行的数据流、对到达的数据排序、更新预聚合数据，同时通过[持续的后台合并](https://clickhouse.com/docs/merges)把各表活跃 data part 的总数稳定在 60 左右。

> 这种效率在实践中也有意义：它让我们能低成本地跑 [StockHouse](https://stockhouse.clickhouse.com/) 这样的演示——用的正是这个基准里的市场数据，**实时**流入并在到达时变成可查状态。

### **③ 有序的原始数据与物化视图** {#sorted_raw_data_and_materialized_views}

ClickHouse 用 MergeTree 表把原始数据直接以[有序形式](https://clickhouse.com/blog/write-side-cost-performance-snowflake-clickhouse#clickhouse-ordering-on-the-write-path)写到磁盘。这张表服务原始数据下钻工作负载。

同时，一个增量物化视图在新行到达时把预聚合数据维护在 AggregatingMergeTree 表里。这张表服务看板工作负载。

代码：[原始 MergeTree 表](https://github.com/ClickHouse/CostBench/blob/6fb94fd628b100db69bc2bf9f8d6f149eec54601/full-path-realtime/quotes/clickhouse-cloud/create.sql#L7)、[AggregatingMergeTree 表](https://github.com/ClickHouse/CostBench/blob/6fb94fd628b100db69bc2bf9f8d6f149eec54601/full-path-realtime/quotes/clickhouse-cloud/create.sql#L31)、[增量物化视图](https://github.com/ClickHouse/CostBench/blob/6fb94fd628b100db69bc2bf9f8d6f149eec54601/full-path-realtime/quotes/clickhouse-cloud/create.sql#L53)。

> 基准运行期间任意时刻，原始 MergeTree 表都保持有序、便于快速下钻，AggregatingMergeTree 表保存预聚合数据供看板查询使用，与基表之间没有新鲜度缺口。两张表始终是最新的，且始终[可供查询](https://clickhouse.com/blog/write-side-cost-performance-snowflake-clickhouse#what-does-query-ready-mean)。

### **④ 读取 service** {#read_service}

读查询跑在[另一个](https://clickhouse.com/blog/introducing-warehouses-compute-compute-separation-in-clickhouse-cloud) ClickHouse Cloud service 上，1 个节点、16 个 CPU。

> 对 Snowflake 的各套配置我们也用同等数量的读算力，这样读侧容量在各系统之间是对齐的。

注：业内广泛[认为](https://select.dev/posts/snowflake-warehouse-sizing)，AWS 上的一个 Snowflake Gen2 Small 仓库[使用](https://medium.com/snowflake-engineering/deep-dive-inside-snowflakes-new-gen2-standard-warehouses-powered-by-aws-graviton3-6aacca73ae2d) 16 个 AWS Graviton3 核心。ClickHouse Cloud 在 AWS 部署中也使用 AWS Graviton3 核心，因此这个对比把两条读路径对齐到同一代 CPU 的 16 个核。

### **⑤ 持续查询工作负载** {#continuous_query_workload}

为了模拟持续读取负载，我们在整个基准期间周期性地运行两类查询。

每 10 分钟，我们向预聚合表发送 [4 条看板查询](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/queries_mv.sql)。

每 1 小时，我们向原始表发送 [2 条临时下钻查询](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/queries_raw.sql)。这些下钻查询的过滤条件与原始表的排序顺序匹配。

> 我们在 Snowflake 上跑同样的查询计划，并用等价的物理布局：原始数据按同一个键聚簇，聚合数据以同样方式预聚合。

## Snowflake 配置 1：标准表与物化视图 {#snowflake_setup_1_standard_tables_and_materialized_views}

第一套 Snowflake 配置使用当今大多数 Snowflake 客户都能用的路径：标准表、标准[物化视图](https://docs.snowflake.com/en/user-guide/views-materialized)，以及 Gen2 仓库。

![Snowflake 标准表方案](https://clickhouse.com/uploads/super_cool_05_40334945a6.gif)

### **① 客户端配置** {#client_setup_2}

> [客户端](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/ingest.py)配置（基准驱动）与 ClickHouse 配置中相同。

它以二进制形式直接读取 Parquet row group，合并成约 100 万行一批，再把这些批次发送给 Snowflake。这一次客户端用 `COPY INTO` 把 Parquet 数据加载进原始表。

如前所述，客户端不做解码、不做解压、不做编码、不做压缩。因此客户端侧完成的工作量与 ClickHouse 完全相同。

### **② 写入仓库** {#ingest_warehouse}

写入方面，我们同样选择能维持固定每秒 100 万行写入速率的**最小** Snowflake 仓库。

但这一次按照 Snowflake 的建议，我们使用 Gen2 硬件：具体是 8 个 CPU 的 Gen2 X-Small 仓库。

> 目标仍然不是最大加载吞吐。

目标是用最低成本的配置守住固定写入速率，以模拟新数据持续到达的实时工作负载。

### **③ Serverless clustering** {#serverless_clustering}

原始数据被写入一张标准 Snowflake 表。这张表服务每小时一次的原始数据下钻工作负载。

数据排序随后由 Snowflake 的 [serverless clustering 服务](https://docs.snowflake.com/en/user-guide/tables-auto-reclustering)在后台处理，与原始基准中一样。目标是让原始表在物理上针对下钻查询保持优化。

代码：[原始 Snowflake 表](https://github.com/ClickHouse/CostBench/blob/6fb94fd628b100db69bc2bf9f8d6f149eec54601/full-path-realtime/quotes/snowflake/create.sql#L44)。

### **④ 物化视图刷新** {#materialized_view_refresh}

为了把预聚合纳入端到端基准，我们在原始表上使用一个 Snowflake 物化视图。看板工作负载查的就是这个视图。

物化视图是 Snowflake 仅限 Enterprise 版的功能。刷新工作由 Snowflake 的 [serverless 物化视图刷新服务](https://docs.snowflake.com/en/user-guide/views-materialized#materialized-views-cost)在后台处理。

代码：[Snowflake 物化视图](https://github.com/ClickHouse/CostBench/blob/6fb94fd628b100db69bc2bf9f8d6f149eec54601/full-path-realtime/quotes/snowflake/create.sql#L79)。

### **⑤ 读取仓库** {#read_warehouse}

与 ClickHouse 配置一样，我们把写入与读取放在不同仓库，让写路径与查询路径彼此隔离。

读取方面我们使用 16 个 CPU 的 Gen2 Small 仓库。

> 这与 ClickHouse 侧使用的读侧 CPU 数量一致。

### **⑥ 持续查询工作负载** {#continuous_query_workload_2}

我们运行与 ClickHouse 相同的持续查询计划。

每 10 分钟，我们对预聚合数据运行 [4 条查询](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/queries_mv.sql)，模拟看板刷新。

每 1 小时，我们对原始表运行 [2 条原始数据下钻查询](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/queries_raw.sql)。

## **Snowflake 配置 2：Interactive Tables** {#snowflake_setup_2_interactive_tables}

第二套 Snowflake 配置对原始数据和预聚合数据都使用 [Interactive Tables](https://docs.snowflake.com/en/user-guide/interactive)。

Interactive Tables 目前[只在部分区域提供](https://docs.snowflake.com/en/user-guide/interactive#label-interactive-region-availability)。为了测它，我们不得不在受支持的区域建了一个 Snowflake 账号。正因如此，我们把 Snowflake 的两条路径都包含进来：广泛可用的标准表 + 物化视图方案，以及在可用区域使用更新版 Interactive Tables 的方案。

![Snowflake Interactive Tables 方案](https://clickhouse.com/uploads/super_cool_06_71a35fb20c.gif)

### **① 客户端配置** {#client_setup_3}

[客户端](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/ingest.py)与 ClickHouse 配置和第一套 Snowflake 配置中相同。

它以二进制形式直接读取 Parquet row group，合并成约 100 万行一批，并用 `COPY INTO` 把数据加载进 Snowflake。客户端不做解码、不做解压、不做编码、不做压缩。

### **② 写入仓库** {#ingest_warehouse_2}

与前面一样，写入使用能维持固定每秒 100 万行写入速率的**最小 Snowflake 仓库**。

我们使用 8 个 CPU 的 Gen2 X-Small 仓库。

### **③ 原始数据刷新** {#raw_data_refresh}

进入的数据先落进一张标准 Snowflake 表。原始 Interactive Table 随后由一个用户管理的仓库从这张源表维护，按需触发刷新以满足配置的 target lag。这是 Interactive Tables 的标准模式。

> 对原始 Interactive Table 我们使用 10 分钟的 target lag，它服务每小时一次的下钻工作负载。

*（通过 Snowflake 托管的写入路径可以直接写入 Interactive Tables，我们[另外](https://clickhouse.com/blog/real-time-analytics-cost-performance-snowflake-vs-clickhouse#outlook_more_paths_and_heavier_workloads)处理这条路径，因为它覆盖不到这里度量的预聚合路径。）*

代码与文档：[标准 Snowflake 表](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/create.sql#L44)、[原始 Interactive Table](https://github.com/ClickHouse/CostBench/blob/6fb94fd628b100db69bc2bf9f8d6f149eec54601/full-path-realtime/quotes/snowflake/ops/setup_interactive.sh#L59)、[target lag 刷新行为](https://docs.snowflake.com/en/user-guide/interactive#specifying-auto-refresh-for-an-interactive-table)，以及 [insert-only 限制](https://docs.snowflake.com/en/user-guide/snowpipe-streaming/snowpipe-streaming-table-support#insert-only-operations)。

### **④ 预聚合数据刷新** {#preaggregated_data_refresh}

预聚合数据同样保存在一张 Interactive Table 里。

这里，刷新仓库定期取出上一次刷新以来的新行，对它们做聚合，再把结果合并进预聚合 Interactive Table。

> 我们使用 1 分钟的 target lag，这是可用的最小 target lag。
> 这张表服务看板工作负载，所以我们要配置 Snowflake 允许的最新鲜的预聚合路径。

这样我们就能把它与 ClickHouse 的增量物化视图对比——后者在写入路径上更新——并度量在 Snowflake 上尽可能贴近这种新鲜度模型要付多少成本。Snowflake 也提供 Interactive Materialized Views；我们[将会](https://clickhouse.com/blog/real-time-analytics-cost-performance-snowflake-vs-clickhouse#outlook_more_paths_and_heavier_workloads)单独测那条路径。

我们最终用 Gen2 X-Large 仓库做刷新，因为 Small、Medium 和 Large 仓库都无法稳定地把预聚合刷新控制在 1 分钟 target lag 之内。

代码与文档：[预聚合 Interactive Table](https://github.com/ClickHouse/CostBench/blob/6fb94fd628b100db69bc2bf9f8d6f149eec54601/full-path-realtime/quotes/snowflake/ops/setup_interactive.sh#L50)、[聚合查询](https://github.com/ClickHouse/CostBench/blob/6fb94fd628b100db69bc2bf9f8d6f149eec54601/full-path-realtime/quotes/snowflake/ops/setup_interactive.sh#L54)、[target lag 行为](https://docs.snowflake.com/en/user-guide/interactive#specifying-auto-refresh-for-an-interactive-table)、[Interactive Materialized Views](https://docs.snowflake.com/en/user-guide/interactive#materialized-view-support-for-interactive-tables)，以及[刷新体量对比](https://clickhouse.com/blog/real-time-analytics-cost-performance-snowflake-vs-clickhouse#freshness_scheduled_refresh_has_to_keep_up)。

### **⑤ 交互式读取仓库** {#interactive_read_warehouse}

读取方面，我们使用 16 个 CPU 的 Small [Interactive Warehouse](https://docs.snowflake.com/en/user-guide/interactive)。

> 这与 ClickHouse 和第一套 Snowflake 配置使用的读侧 CPU 数量一致。

与标准仓库不同，Interactive Warehouse 还自带一个[很大的缓存](https://docs.snowflake.com/en/user-guide/interactive#choosing-a-size-for-an-interactive-warehouse)。对 Small Interactive Warehouse，这个缓存约为 600 GB，足以把 Interactive Tables 的工作集放在内存里。

注意 Interactive Warehouses 有 1 小时的最小计费时长，auto-suspend 的最小设置为 24 小时。在这个基准里，这种计费模型与工作负载契合：我们度量的是一个持续运行的实时分析服务，写入、刷新和查询一直在进行。

### **⑥ 持续查询工作负载** {#continuous_query_workload_3}

我们运行与前面相同的持续查询计划。

每 10 分钟，我们对预聚合数据运行 [4 条查询](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/queries_mv_it.sql)，模拟看板刷新。

每 1 小时，我们对原始 Interactive 表运行 [2 条原始数据下钻查询](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/queries_raw_it.sql)。

## 结果：ClickHouse 对比 Snowflake 标准表 {#results_clickhouse_vs_snowflake_standard_tables}

首先，我们把 ClickHouse 与大多数客户今天能用的 Snowflake [配置](https://clickhouse.com/blog/real-time-analytics-cost-performance-snowflake-vs-clickhouse#snowflake_setup_1_standard_tables_and_materialized_views)对比：标准表、标准物化视图、serverless clustering、serverless MV 刷新，以及 Gen2 仓库。

### 性能：持续写入下的延迟与新鲜度 {#performance_latency_and_freshness_under_continuous_ingest}

> 这些测量中两个系统使用相同的读侧算力：16 个 AWS Graviton3 核心。

查询计划也完全相同。

#### 看板查询：预聚合只有在保持新鲜时才有帮助 {#dashboard_queries_preaggregations_only_help_if_they_stay_fresh}

这张图展示我们每 10 分钟对预聚合数据运行的 4 条看板查询。x 轴是写入原始表的行数，从运行开始到约 28 小时后的 1000 亿行。y 轴是查询延迟。

![看板查询延迟随写入行数的变化](https://clickhouse.com/uploads/Blog_Snowflake_response_02_002_5961766d69.png)

*每条查询的运行明细都在 CostBench 仓库里：[ClickHouse](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/results/mv/dashboard_20260609T154019Z.jsonl)、[Snowflake](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/t0/dashboard_20260609T154304Z.jsonl)。*

随着原始表增长，ClickHouse 几乎完全保持平坦，看板查询停留在个位数毫秒级。这是因为 ClickHouse 在写入路径上更新预聚合表，所以它持续保持新鲜且可查。

Snowflake 的标准物化视图方案表现很不一样。查询延迟高得多，而且波动剧烈：较简单的看板查询停留在低个位数秒，较重的看板查询则跳到高个位数秒甚至几十秒。

原因在于新鲜度。即使物化视图本身落后，Snowflake 物化视图仍然会为最新写入的数据返回结果。这时 Snowflake 必须在查询时把物化视图与原始表中缺失的行合并起来。对看板工作负载来说，这意味着刷新不只是变慢，而是变得不可预测。

#### 新鲜度落后：慢看板背后的隐性成本 {#freshness_lag_the_hidden_cost_behind_slow_dashboards}

下一张图直接展示底层的新鲜度落后情况。

![Snowflake 物化视图的新鲜度落后](https://clickhouse.com/uploads/Blog_Snowflake_response_02_003_8b2b3d9fbe.png)

*我们用 `SHOW MATERIALIZED VIEWS` 每分钟[轮询](https://github.com/ClickHouse/CostBench/blob/6fb94fd628b100db69bc2bf9f8d6f149eec54601/full-path-realtime/quotes/snowflake/ops/mv_latency.sh#L39)一次 Snowflake 的物化视图元数据来测量这个落后量；详细的新鲜度采样见[此处](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/t0/mv_latency_20260609T154304Z.jsonl)中的 behind_by 列。*

ClickHouse 保持实时，因为它的物化视图在写入路径上同步更新。

Snowflake 的物化视图由一个 serverless 后台服务刷新，既没有新鲜度 SLA，用户也无法控制它何时运行、用多少算力。在这次运行中，Snowflake 物化视图持续落后，落后量反复达到约 **60 至 72 分钟**。

#### 下钻查询：clustering 有帮助，但不能让延迟保持平坦 {#drilldown_queries_clustering_helps_but_does_not_keep_latency_flat}

下一张图展示我们每小时对原始数据运行的 2 条下钻查询。x 轴是写入原始表的行数，从运行开始到约 28 小时后的 1000 亿行。y 轴是查询延迟。

![下钻查询延迟随写入行数的变化](https://clickhouse.com/uploads/Blog_Snowflake_response_02_004_8f3328b964.png)

*每条查询的运行明细都在 CostBench 仓库里：[ClickHouse](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/results/raw/drilldown_20260617T162929Z.jsonl)、[Snowflake](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/t0/drilldown_20260617T155914Z.jsonl)。*

这些查询的过滤条件与原始表的排序键 / clustering key 匹配。换句话说，两个系统都得到了同样的物理布局优势：ClickHouse 按键排序，Snowflake 按同一个键聚簇。

即便如此，模式与我们[最初的读侧基准](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison)相同：随着数据集增长，两个系统开始分化。ClickHouse 大致保持平坦，基本不受数据规模影响。Snowflake 逐渐变慢，到运行结束时达到数秒。

### 成本：写入、维护与读取 {#cost_ingest_maintenance_and_reads}

成本方面我们使用 AWS us-east 的 Enterprise 定价。这样 Snowflake 才能用物化视图——它需要 Enterprise 版；而 ClickHouse 的物化视图在开源版就有。

#### 新鲜数据路径成本：让数据保持可查 {#freshdata_path_cost_keeping_data_queryready}

下一张图展示运行最初 28 小时的新鲜数据路径总成本：以每秒 100 万行的持续速率写入 1000 亿行新数据，同时保持原始数据有序 / 聚簇，并维护预聚合数据。

![新鲜数据路径成本对比](https://clickhouse.com/uploads/Blog_Snowflake_response_02_005_6636922c38.png)

对 ClickHouse，写入 service 使用 2 个节点，每节点 2 个 CPU、8 GiB 内存。按 [ClickHouse Cloud 定价](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you#clickhouse-cloud)，这对应 2 个 compute unit。28 小时运行下来：2 compute unit × 28 小时 × $0.3903/小时 = **$21.86**。

对 Snowflake，写入仓库是 Gen2 X-Small。按[每小时 1.35 credit](https://www.snowflake.com/legal-files/CreditConsumptionTable.pdf)、每 credit $3 计算，写入仓库成本为：1.35 credit/小时 × 28 小时 × $3/credit = **$113.40**。

Snowflake 写侧其余成本来自 serverless 服务。我们从 Snowflake 系统表取出消耗的 credit，再乘以同样的每 credit $3：serverless clustering：[54.12 credit](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/system_tables/clustering-raw_table-details.md) × $3 = **$162.37**；serverless 物化视图刷新：[3.60 credit](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/system_tables/refresh-mv_table-details.md) × $3 = **$10.8**。

合计，Snowflake 的新鲜数据路径成本为 **$286.58**。

在还没计入查询成本之前，Snowflake 的标准配置维持新鲜数据可查就已经贵了约 **13 倍**。

#### 查询成本：服务同样的查询计划 {#query_cost_serving_the_same_schedule}

最后我们测读侧：在 28 小时运行中服务同一套持续查询计划，各系统需要多少运行时长和多少查询成本。

查询成本我们沿用[最初读侧基准](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison)方法论里的同一个[简化](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison#a-note-on-metering-granularity)：累计查询运行时长 × 读侧算力单价，就好像查询算力按完美的逐秒粒度计费。

现实中，Snowflake 和 ClickHouse Cloud 都会[持续计费](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you)，直到达到可配置的空闲超时。但这个归一化能直接比较查询引擎效率：

> 给定一段付费算力时间，系统能完成多少查询工作？

下图是结果。

![查询运行时长与成本对比](https://clickhouse.com/uploads/Blog_Snowflake_response_02_006_8b1789565f.png)

*每条查询的运行明细都在 CostBench 仓库里：ClickHouse [看板查询](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/results/mv/dashboard_20260609T154019Z.jsonl)与[下钻查询](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/results/raw/drilldown_20260617T162929Z.jsonl)，Snowflake [看板查询](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/t0/dashboard_20260609T154304Z.jsonl)与[下钻查询](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/t0/drilldown_20260617T155914Z.jsonl)。*

查询成本方面，我们用持续读取负载的累计运行时长乘以读侧算力单价。

ClickHouse 使用一个 16 CPU、64 GiB 内存的读 service，对应 8 个 compute unit：8 compute unit × $0.3903/小时 × 70.4 秒 = **$0.061**。

Snowflake 使用 16 CPU 的 Gen2 Small 读仓库。按每小时 2.7 credit、每 credit $3 计算，即每小时 $8.10：2.7 credit/小时 × $3/credit × 5,017 秒 = **$11.288**。

在这个工作负载上，仅查询算力一项 ClickHouse 就便宜约 **185 倍**，这还没和新鲜数据路径成本合并。

### 成本性能：全链路得分 {#costperformance_the_fullpath_score}

> 每花一美元，你能拿到多少全链路实时性能？

为了直接比较全链路实时成本效率，我们把成本和性能压缩成一个越低越好的单一得分。

得分公式是：

**(新鲜数据路径成本 + 查询成本) × 总查询运行时长**

这抓住了成本性能的基本权衡：路径便宜、查询快的系统得分更好。贵的系统得分更差。慢的系统得分更差。而当一个系统又贵又慢时，两个效应会叠加。

![全链路成本性能得分](https://clickhouse.com/uploads/Blog_Snowflake_response_02_007_12778f7554.png)

Snowflake 标准配置的得分**差 969 倍**。

这就是叠加效应：Snowflake 花更多钱维持路径运行，却仍需要多得多的运行时长来服务同一套持续查询计划。

而这还没算上预算差额。按 Snowflake 的支出水平，ClickHouse 可以扩到更大的 service、把延迟压得更低，同时总成本仍低于对方。

## 结果：ClickHouse 对比 Snowflake Interactive Tables {#results_clickhouse_vs_snowflake_interactive_tables}

上一节我们拿 ClickHouse 对比了 Snowflake 广泛可用的标准表路径。接下来，我们用同一套 CostBench 工作负载跑 Snowflake 的 [Interactive Tables 方案](https://clickhouse.com/blog/real-time-analytics-cost-performance-snowflake-vs-clickhouse#snowflake_setup_2_interactive_tables)。

工作负载、客户端行为、写入速率、查询计划与读侧 CPU 数量都不变。变的是 Snowflake 的服务路径：原始数据和预聚合数据现在都放在 Interactive Tables 里，由用户管理的仓库刷新，并由带大缓存的 Interactive Warehouse 提供服务。

再提醒一次：

> 这些测量中两个系统使用相同的读侧算力：16 个 AWS Graviton3 核心。

### 性能：Interactive Tables 改善了读取，但没有消除差距 {#performance_interactive_tables_improve_reads_but_do_not_remove_the_gap}

图表格式与上面相同：x 轴是写入的原始行数，约 28 小时后到 1000 亿行；y 轴是查询延迟。

#### 看板查询：用 Interactive Tables 更快，但仍然不够平坦 {#dashboard_queries_faster_with_interactive_tables_but_still_not_as_flat}

对看板查询来说，Interactive Tables 配合 interactive warehouse 大幅改善了 Snowflake 的延迟，相比标准物化视图方案进步明显。但 ClickHouse 仍然更低、更平坦——而且读侧 CPU 数量还是一样的。

![Interactive Tables 下的看板查询延迟](https://clickhouse.com/uploads/Blog_Snowflake_response_02_009_7141f2ac69.png)

*每条查询的运行明细都在 CostBench 仓库里：[ClickHouse](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/results/mv/dashboard_20260609T154019Z.jsonl)、[Snowflake](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/t1/dashboard_20260617T154602Z.jsonl)。*

> **Interactive 的预聚合结果总是落后一个刷新周期**
>
> 即使 Snowflake 的看板查询返回很快，它们读的也是带 1 分钟 target lag 的预聚合 Interactive Table。ClickHouse 既更快又是实时的，因为预聚合发生在写入路径上。

#### 新鲜度：计划刷新必须跟得上 {#freshness_scheduled_refresh_has_to_keep_up}

下一张图展示在 Interactive Tables 方案里维持预聚合新鲜需要付出什么。

![预聚合 Interactive Table 的新鲜度落后](https://clickhouse.com/uploads/Blog_Snowflake_response_02_010_a75c3d811c.png)

*我们每分钟[轮询](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/ops/it_refresh.sh)一次 Snowflake 的 INFORMATION_SCHEMA.INTERACTIVE_TABLE_REFRESH_HISTORY 表来测量这个落后量，结果见[此处](https://github.com/ClickHouse/CostBench/tree/main/full-path-realtime/quotes/snowflake/results/t1/it_refresh)。*

ClickHouse 在整个运行期间保持实时，因为它的物化视图在新行插入时同步更新。

原始 Interactive Table 表现符合预期：刷新目标是 10 分钟，在测试过的各仓库规格下都能守住该目标。这让原始表对每小时一次的下钻工作负载足够新鲜。

更难的是预聚合 Interactive Table。如前所述，我们用了 Snowflake 允许的最小刷新间隔——1 分钟——因为这张表服务股票行情看板工作负载，也是 Snowflake 能最接近 ClickHouse 物化视图的程度。

Gen2 Small 刷新仓库约 3 小时后掉队，Gen2 Medium 约 8 小时后掉队，Gen2 Large 约 15 小时后掉队。红色叉号标出各配置无法再把预聚合 Interactive Table 控制在所配置的 1 分钟目标之内的时点。

这不是因为 Snowflake 每次刷新都重新聚合整张原始表。写入预聚合 Interactive Table 的刷新是增量的，这已由针对我们配置的系统表查询确认。即便如此，刷新仓库仍必须在下次刷新到期之前，处理完新行、聚合它们，并把结果合并进目标表。

这就是最终配置使用 Gen2 X-Large 刷新仓库的原因。它在最初 24 小时内让两张 Interactive Tables 都落在配置目标之内。

> 预聚合的落后量仍在缓慢上行。它在第一天没有突破 1 分钟目标，但曲线并不平坦。对更长的运行，Snowflake 要么需要更多刷新算力，要么需要放宽新鲜度目标。

#### 下钻查询：Interactive warehouse 缓存有帮助，但规模效应仍在 {#drilldown_queries_interactive_warehouse_cache_helps_but_scaling_still_shows}

对下钻查询，Interactive Tables 相比标准表方案明显改善了 Snowflake。

![Interactive Tables 下的下钻查询延迟](https://clickhouse.com/uploads/Blog_Snowflake_response_02_011_d5d25d84eb.png)

*每条查询的运行明细都在 CostBench 仓库里：[ClickHouse](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/results/raw/drilldown_20260617T162929Z.jsonl)、[Snowflake](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/t1/drilldown_20260617T154602Z.jsonl)。*

但随着数据量增长，这种改善并不能保持平坦。

尽管在最初 1000 亿行的整个过程中工作集仍能放进 Interactive Warehouse 缓存，Snowflake 的延迟仍随数据规模上升。ClickHouse 则平坦得多，而且还没有 Interactive Warehouse 那么大的缓存。对其中一条下钻查询，Snowflake 在约 500 亿行时就已比 ClickHouse 慢；到运行结束时，两条下钻查询的延迟都达到或超过 ClickHouse。

> **要点：** 即便在一个轻量数据集上，以每秒 100 万行这种[并不算大](https://clickhouse.com/blog/how-tesla-built-quadrillion-scale-observability-platform-on-clickhouse)的写入跑约一天之后，Snowflake Interactive Tables 在下钻工作负载上的延迟就已经达到或超过 ClickHouse。

**关于扩展的注记**

关键点是：工作集还放得进 Interactive Warehouse 缓存时，延迟就已经开始增长。

这引出了下一个扩展问题：当工作集连最大的 Interactive Warehouse 缓存都放不下时，会发生什么？

Snowflake 的 Interactive Warehouse 模型还有一个硬性的 5 秒查询超时。一旦查询超过这个阈值，[Snowflake 建议改用 fallback 仓库](https://docs.snowflake.com/en/user-guide/interactive#automatically-handling-statement-timeouts)。这又增加了一个成本维度：fallback 仓库必须在需要时可用，而用户可见的运行时长包含失败的那次尝试加上在 fallback 算力上的重试。

### 成本：写入与刷新 {#cost_ingest_and_refresh}

Interactive Tables 让查询路径比 Snowflake 标准配置便宜，但成本转移到了刷新上。

#### 新鲜数据路径成本：刷新成为主要成分 {#freshdata_path_cost_refresh_becomes_the_dominant_component}

![Interactive Tables 的新鲜数据路径成本](https://clickhouse.com/uploads/Blog_Snowflake_response_02_012_e41ab31195.png)

对 ClickHouse，新鲜数据路径不变：同一个写入 service 处理写入、排序、合并和物化视图更新。与之前一样，成本为 2 compute unit × 28 小时 × $0.3903/小时 = **$21.86**。

对 Snowflake，写入仓库也不变。Gen2 X-Small 写入仓库成本：1.35 credit/小时 × 28 小时 × $3/credit = **$113.40**。

差别在刷新。要把预聚合 Interactive Table 维持在 Snowflake 最小的 1 分钟目标上，刷新仓库实际上必须持续运行。最终配置使用 Gen2 X-Large 刷新仓库。按每小时 21.6 credit、每 credit $3 计算，成本为：21.6 credit/小时 × 28 小时 × $3/credit = **$1,814.40**。

合计，Snowflake Interactive Tables 的新鲜数据路径成本为 $1,927.80。

在计入查询成本之前，让新鲜数据路径保持可查的成本就已是 ClickHouse 的约 **88 倍**。

#### 查询成本：Interactive 表的读取更接近了 {#query_cost_interactive_table_reads_get_closer}

查询成本方面，我们沿用标准配置那一节[描述](https://clickhouse.com/blog/real-time-analytics-cost-performance-snowflake-vs-clickhouse#query_cost_serving_the_same_schedule)过的逐秒运行时长归一化方法。

下图展示 Interactive Tables 读负载的总累计运行时长与查询成本。

![Interactive Tables 的查询运行时长与成本](https://clickhouse.com/uploads/Blog_Snowflake_response_02_013_c6361b732c.png)

*每条查询的运行明细都在 CostBench 仓库里：ClickHouse [看板查询](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/results/mv/dashboard_20260609T154019Z.jsonl)与[下钻查询](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/results/raw/drilldown_20260617T162929Z.jsonl)，Snowflake [看板查询](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/t1/dashboard_20260617T154602Z.jsonl)与[下钻查询](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/results/t1/drilldown_20260617T154602Z.jsonl)。*

ClickHouse 使用的读 service 与之前相同：16 CPU、64 GiB 内存，即 8 个 compute unit。8 compute unit × $0.3903/小时 × 70.4 秒 = **$0.061**。

Snowflake 使用 Small Interactive Warehouse。按每小时 1.2 credit、每 credit $3 计算，即每小时 $3.60。1.2 credit/小时 × $3/credit × 144 秒 = **$0.144**。

在相同的读侧 CPU 数量下，ClickHouse 仍然快约 **2 倍**、查询算力便宜约 **2.4 倍**。

### 成本性能：全链路得分 {#costperformance_the_fullpath_score_2}

现在我们可以直接比较全链路：让新鲜数据保持可查要花多少钱，以及系统服务持续工作负载需要多少运行时长。

![Interactive Tables 的全链路成本性能得分](https://clickhouse.com/uploads/Blog_Snowflake_response_02_014_38a48b41f8.png)

相比标准配置，Interactive Tables 显著改善了 Snowflake 的得分。

但整条链路的运行成本仍然高得多。Snowflake Interactive Tables 配置的得分**差 180 倍**。

这个差距有实际含义：

> ClickHouse 用户本可以花更多钱用更大的算力，以更大的幅度击败 Interactive Tables 的延迟，而总成本仍低于 Snowflake。

## 为什么保鲜机制很重要 {#why_freshness_mechanics_matter}

上面的结果还展示了一个更基础的差异：在新行不断到达时，各系统如何让派生数据保持新鲜。

![两种保鲜机制的差异](https://clickhouse.com/uploads/Blog_Snowflake_response_02_015_49b5b36e24.png)

① **新鲜数据持续到达。**
这是整个基准的起点：基表一直在动，所以预聚合必须跟上一条实时的流，而不是一个静态数据集。

② **Snowflake 物化视图是异步刷新的。**
这正是 Snowflake 标准配置里出现的情况：写入持续进行的同时，物化视图反复落后基表 **60 至 72 分钟**。Snowflake 仍会通过在查询时把物化视图与原始表中缺失的行合并来返回最新的查询结果，但这也正是看板延迟变慢且不可预测的原因。

③ **Snowflake Interactive Tables 使用计划刷新。**
Interactive Tables 改善了新鲜度控制，但依然通过计划刷新工作。对预聚合来说，最小 target lag 是 **1 分钟**。这意味着刷新仓库成为持续写路径的一部分：它必须在写入期间按该节奏运行，并且必须配置到每次刷新都能在下次到期前完成。如果做不到，落后量就会累积。随着表变大，维持这个 1 分钟目标会变成扩展与成本问题。

④ **ClickHouse 增量物化视图在写入时更新。**
ClickHouse 走的是另一条路：物化视图在新数据插入时同步更新。因此预聚合表始终与基表对齐，而不是等着一个独立的刷新周期。

⑤ **这改变了哪些实时用例成为可能。**
对看板而言，1 分钟的刷新目标也许可以接受。对亚分钟级决策工作负载——尤其是金融服务和欺诈检测，那里有用的新鲜度窗口以数百毫秒计——计划刷新已经太晚了。在这些场景里，新鲜度直接决定系统能不能支撑这个工作负载。

> 💡 **译注**：这里的分歧不在「查询引擎谁更快」，而在「派生数据由谁、在什么时刻变新鲜」。Snowflake 的物化视图是**物化 + 后台补差**模型：查询时会用基表补齐落后的部分，所以正确性没问题，代价是每次查询的代价随落后量浮动——这就是延迟「不可预测」的来源。ClickHouse 的物化视图是**插入触发器**：写入数据块时同步把聚合结果写进目标表，读写两侧都不需要事后补账。前者把成本放在读侧且波动，后者把成本放在写侧且恒定。基准之所以必须端到端，就是因为这两种成本分布只有在「写入 + 刷新 + 查询」一起计时时才可比。

## 存储占用：不是这个基准的决胜点

为完整性起见，我们也测量了各系统的存储占用。

存储在运维上有意义，但不是这个基准的决胜点。ClickHouse Cloud 和 Snowflake 都把持久化数据存在低成本对象存储上。在这个工作负载里，月度存储账单相比持续写入、维护可查布局、刷新派生数据和提供查询的成本要小得多。

下图展示持续写入最初 **31.4 小时**后测得的存储占用。到那个时点，每个系统都已按 **每秒 100 万行**、约**每秒 75 MB** 的速率写入约 **1130 亿行**股票行情数据。

![存储占用对比](https://clickhouse.com/uploads/Blog_Snowflake_response_02_001_91bf03b326.png)
*测量查询：[ClickHouse](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/clickhouse-cloud/results/storage-size-raw.md)、[Snowflake](https://github.com/ClickHouse/CostBench/blob/main/full-path-realtime/quotes/snowflake/ops/collect_storage.sh)。*

图表使用所测区域的当前 list 存储价格：[ClickHouse Cloud 每 TB-月 $25.30](https://clickhouse.com/pricing)、AWS US East 上 [Snowflake 每 TB-月 $23.00](https://www.snowflake.com/en/pricing-options/)。

**ClickHouse 原始数据：** [362 GiB](https://github.com/ClickHouse/CostBench/blob/7f55e45e8f2ff45149af007d1098df87acb884f3/full-path-realtime/quotes/snowflake/results/t1/storage.json) × 2^30 / 10^12 × $25.30 = $9.83/月

**Snowflake 标准原始数据：** [701 GiB](https://github.com/ClickHouse/CostBench/blob/7f55e45e8f2ff45149af007d1098df87acb884f3/full-path-realtime/quotes/snowflake/results/t1/storage.json) × 2^30 / 10^12 × $23.00 = $17.31/月

**Snowflake Interactive 原始数据：** [2.9 TiB](https://github.com/ClickHouse/CostBench/blob/7f55e45e8f2ff45149af007d1098df87acb884f3/full-path-realtime/quotes/snowflake/results/t1/storage.json) × 2^40 / 10^12 × $23.00 = $74.12/月

预聚合表用同样的算法。

这也展示了 Snowflake Interactive Tables 一个值得注意的存储副作用。

> 原始 Interactive Table 比 Snowflake 标准原始表大约 **4.2 倍**，比 ClickHouse 原始表大约 **8.2 倍**。

这与 Snowflake 的[文档](https://docs.snowflake.com/en/user-guide/interactive#cost-and-billing-considerations)一致：

**"Interactive tables may be larger than equivalent standard tables, due to differences in data encoding and additional indexes."**（Interactive 表可能比等价的标准表更大，原因是数据编码方式不同以及额外的索引。）

如果同样的写入速率持续整整 730 小时的一个月，月末存储占用大致按下面这样放大：

| 数据路径 | 31.4 小时后 | 该规模的成本 | 730 小时后预估 | 预估规模的成本 |
|---|---:|---:|---:|---:|
| ClickHouse 原始数据 | 362 GiB | $9.83/月 | ~8.2 TiB | ~$229/月 |
| Snowflake 标准原始数据 | 701 GiB | $17.31/月 | ~15.9 TiB | ~$402/月 |
| Snowflake Interactive 原始数据 | 2.9 TiB | $74.12/月 | ~67.4 TiB | ~$1,724/月 |

注意我们并不知道 interactive 表的存储规模是否线性增长，这里只是假设它线性增长。

不过，存储成本的绝对值相比 CostBench 测得的算力与刷新成本仍然很小。全链路成本性能的差距由运行中的系统驱动：写入算力、clustering 或刷新工作，以及在新数据不断到达时执行查询。

## 展望：更多路径与更重的工作负载 {#outlook_more_paths_and_heavier_workloads}

CostBench 是一个在不同系统设计下测试完整实时分析链路的框架。

### 托管写入路径 {#managed_ingest_paths}

我们接下来想测的变体是 Snowflake 的托管写入路径——Snowpipe Streaming 可以直接写入原始数据 Interactive Table，但[无法直接维护预聚合数据](https://docs.snowflake.com/en/user-guide/snowpipe-streaming/snowpipe-streaming-table-support#insert-only-operations)。

![托管写入路径](https://clickhouse.com/uploads/super_cool_07_47ea6fcb27.gif)

ClickHouse 上可比的路径是 [ClickPipes](https://clickhouse.com/cloud/clickpipes)。

这样我们就能对比两侧的托管写入，而不用像本基准这样由一个轻量客户端直接写数据。

### 更高的查询并发 {#higher_query_concurrency}

我们还会用同一个框架对读侧加压，把查询工作负载独立扩展，并在新数据持续到达时测试更高的并发。

### 更重的实时数据集 {#heavier_realtime_datasets}

如前所述，这一轮刻意从谱系更容易的那一端开始：一个小的窄数据集、一个简单排序键，以及一个对 Snowflake 有利的到达模式。

接下来我们会在另一端重复测试：一个宽得多、重得多的数据集，形状是 ClickHouse 实时分析工作负载中常见的那种。

这样就能展示谱系的两端：给出 Snowflake 最好机会的干净场景，以及 ClickHouse 生来要发光发热的重场景。

当然，我们也欢迎 Snowflake 认为应当测试的其他配置。框架是灵活的；重要的是对比始终保持全链路。

## 结论：看全链路，答案就变了 {#conclusion_the_full_path_changes_the_answer}

Snowflake 的回应帮助把问题磨得更锋利。其中很多建议是有效的优化：简化 clustering、把读取迁到 Interactive Tables，或者调优刷新路径。

但实时系统是全链路系统。改善某一个阶段可能把成本移到别处：更快的读取可能需要更多刷新算力，更新鲜的预聚合可能需要一个持续运行的刷新仓库，更好的物理组织可能增加维护工作。

所以我们度量了整条链路。

有些结果确实改善了。Interactive Tables 让 Snowflake 的读取比标准物化视图方案快得多。但一旦度量整条链路——写入、物理组织、预聚合新鲜度、刷新成本、持续查询服务——权衡就清楚了。

在最初的「可查数据」基准里，ClickHouse 的写侧成本性能比 Snowflake 好 **28 倍**。在扩展后的这个基准里，ClickHouse 的成本性能比 Snowflake 标准物化视图方案好 **969 倍**，比 Snowflake Interactive Tables 方案好 **180 倍**。

主要结论就是这个：[实时分析不只是让查询变快](https://clickhouse.com/blog/selecting-a-real-time-analytical-database)，而是让新鲜数据保持可查、让派生数据保持新鲜、持续提供低延迟查询，同时不让刷新变成主要成本。

对亚分钟级决策工作负载，新鲜度模型更重要。在被测的各条路径中，只有 ClickHouse 的增量物化视图能让预聚合与基表持续同步、没有任何落后。

> ClickHouse 是为全链路成本高效的实时分析而构建的。MergeTree 表让原始数据保持有序、保持可查。AggregatingMergeTree 表让预聚合保持新鲜、没有刷新缺口。查询引擎则让延迟在数据增长时仍然保持低水平。

我们最新的[迁移故事](https://clickhouse.com/blog/appcues-customer-engagement-analytics)在生产中展示了同样的全链路效率。Appcues 把面向客户的实时分析从 Snowflake 迁到 ClickHouse Cloud，覆盖 **1.31 PB 数据和 4100 亿事件**。P95 查询延迟从 20 多秒降到 2 秒以内，写入延迟从 10 多分钟降到约 5 秒，而分析支出在新增工作负载的同时还下降了。

这就是 CostBench 要评估的路径。我们会继续测试更多系统、更多写入路径、更重的数据集和更高的并发。敬请关注。

## 总结

- **度量全链路，而非单点。** 只看「数据准备好之后的查询延迟」，会漏掉让数据可查的成本；而在实时分析里，这部分往往才是成本的大头。
- **成本差距主要来自保鲜机制。** Snowflake 标准配置的 28 小时新鲜数据路径成本 $286.58 中，clustering 与 MV 刷新这类 serverless 后台工作占 $173.17；ClickHouse 用写入路径上的同步排序与增量物化视图，把这一段压到 $21.86。
- **Interactive Tables 是把成本搬了家，不是消掉。** 查询算力成本从 $11.288 降到 $0.144，但 1 分钟 target lag 逼着刷新仓从 Gen2 Small 一路上到 X-Large，刷新一项就花 $1,814.40，全链路仍贵 88 倍（成本）/ 180 倍（成本性能分）。
- **新鲜度不是可调参数，是能力边界。** 60–72 分钟的落后量、最小 1 分钟的 target lag、Interactive Warehouse 5 秒硬超时，这些都决定了哪些「亚分钟决策」场景根本不可能在这个系统上做。
- **存储不应成为选型依据。** 在 100 万行/秒这个量级上，存储月账单（$9.83 到 $74.12）相比算力与刷新成本小一到两个数量级；Interactive Tables 4.2–8.2 倍的存储膨胀值得知道，但不足以改变结论。
- **换数据集前先读清基准的边界。** 这一轮刻意选了窄表、简单两列排序键、自然时间戳顺序，是对 Snowflake 有利的一端；作者已明说后续会用宽表、重负载再测一遍，届时差距方向应相同但幅度会变。
