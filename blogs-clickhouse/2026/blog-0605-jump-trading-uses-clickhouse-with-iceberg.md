# Jump Trading 如何用 ClickHouse + Iceberg 做分析

> 原文标题：How Jump Trading uses ClickHouse with Iceberg for analytics
> 原文链接：https://clickhouse.com/blog/jump-trading-uses-clickhouse-with-iceberg
> 发布日期：2026-08-07

---

## 核心要点

- Jump Trading 在自管理的 ClickHouse 平台上承载 PB 级金融交易日志，零数据丢失与低延迟是行业硬性要求，日志每天还要与数据源做一次对账。
- 单个分区每天未压缩就有数百 TB，最大的单表每天存储约 **1,000 亿**个事件；集群摄取 p99 低于 **20 秒**，摄取峰值达**每秒 1,000 万行**。
- 新增的批量导出需求靠 Apache Iceberg 解决：Kafka 作为唯一入口，双写一路进 ClickHouse 实时集群、一路写成 Iceberg Parquet 落到对象存储，实现计算与存储分离。
- 在 20 节点 Iceberg 环境的一次实验中，一条不依赖元数据快捷路径的 `GROUP BY` 在 **9.6 秒**内处理 **3,760 亿行 / 109.5 TB** 数据，约合每秒 400 亿行。
- Iceberg 与 ClickHouse 共用 Keeper、复制、字典、分布式表、访问控制（同一批用户/角色/行策略）与 system 表，用户可以在两套系统上跑同一条查询并自由切换。
- 版本迭代持续变快：同一条 quantile 查询从 ClickHouse 25.12 的 **13.5 秒**降到 26.2 的 **8.5 秒**。

## 导读

在 Jump Trading，日志不是排障用的副产物，而是业务的事实记录系统——它必须不丢、必须快，还必须能被研究团队和 HPC 负载批量取走。这两个需求天然冲突：实时集群的读者要低延迟小结果集，批处理读者要大吞吐大结果集。Jump 的解法是保留 Kafka 作为唯一入口做双写，把 Iceberg 当作第二条腿，同时用 ClickHouse 直接读 Iceberg 把两边缝回一个视图。读了这篇文章，你能看到一套 PB 级双写架构的完整取舍，以及「为什么是 Iceberg 而不是别的开放表格式」。

---

## 概要

* Jump Trading 在自管理的 ClickHouse 平台上以 PB 级规模捕获金融交易日志，在这里零数据丢失与低延迟是行业硬性要求。
* ClickHouse 集群每天摄入数百 TB 数据，p99 低于 20 秒，在每天数千亿事件上提供实时分析。
* Jump 用并行的 Iceberg 流水线扩展了平台，把批量分析（报表、研究等）与实时集群分开，以服务其业务关键场景。

「人们以为日志只是用于可观测性，」[Jump Trading](https://www.jumptrading.com/) 数据库团队负责人 Arnaud Adant 说，「但在我们这里，它远不止于此。」

Jump 是一家总部位于芝加哥、以数据与研究驱动的领先交易公司，办公室遍布全球。公司的日志平台与其说是调试工具，不如说更像业务的事实记录系统。

在 [Open House SF 2026](https://clickhouse.com/openhouse/san-francisco) 上，Arnaud 分享了 Jump 如何构建自管理的 ClickHouse 平台，以及为何「全量批量导出」的需求推动他们用 Apache Iceberg 扩展平台，同时又不放弃用户已经依赖的、快速而熟悉的体验。

[在 YouTube 上观看](https://youtube.com/watch?v=UqN1y_ZLMcI)

## PB 级规模下的低延迟无损日志

在 Jump，保留海量日志对许多研究和运营用途都至关重要，但规模本身是个挑战。单个分区每天未压缩就有数百 TB。仅仅是最大的那张表，每天就存储约 1,000 亿个事件。Jump 为了分析需求长期在线保留历史，最终形成 PB 级的压缩数据。

平台还必须够快。Jump 维持着低于 20 秒的 p99，也就是 99% 的事件在这个窗口内到达数据库。而因为任何东西都不能丢失，日志每天都要与数据源做对账。

## 与 ClickHouse 成功合作 7 年以上

七年多来，Jump 一直享受着 ClickHouse 开源带来的好处。ClickHouse 稳定推进的性能改进，加上 [DateTime64](https://clickhouse.com/docs/sql-reference/data-types/datetime64) 这类新数据类型和 [Bloom filter](https://clickhouse.com/docs/optimize/skipping-indexes#bloom-filter-types) 这类特性，在 Jump 都产生了实际影响。「ClickHouse 不只是快，」他说，「它的开发速度也在随着时间变快，随着 AI 的到来，我们能看到这一点。」

>「ClickHouse 是开源的，而且超级快。当你从一项技术里拿到好的性能，你就省下了大量成本，因为你可以用更少的硬件做更多的事。」
>—— Arnaud Adant，数据库团队负责人，Jump Trading

除了作为 ClickHouse 用户，Jump 团队还是 ClickHouse 开源项目的活跃贡献者，这些年来向上游提交了不少改进。「这在商业替代品上是做不到的，」Arnaud 说，并提到他们既按自己的需求定制了 ClickHouse，也回馈了 [ClickHouse 社区](https://clickhouse.com/community)。

## 「实时分析的教科书案例」

Jump 运行着一套本地部署的 ClickHouse 集群，包含数十个大型节点，是实时分析的教科书案例。团队默认就能拿到低延迟的摄取，同时把硬件用足，包括高速 NVMe 存储、带 SIMD 指令的 CPU 和高速内存。「这在 Postgres 或 MySQL 这类其他数据库上是拿不到的，」Arnaud 说。

他特别提到 ClickHouse 的两个特性：[分布式表](https://clickhouse.com/docs/engines/table-engines/special/distributed)，负责为高吞吐的事实表做分片；以及[复制表](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replication)，让参考数据在集群每个节点上都可用。

原始数据先落进 Redpanda 集群，由数千个节点产生的日志喂入。一组分片的裸金属摄取器从该数据流读取，写入对应的 ClickHouse 分片。读取侧，用户经过一个负载均衡器，它随机挑选一个节点并在其上执行查询。

下图勾勒了 Jump 的 ClickHouse 实现：Redpanda 向分片摄取器供数，摄取器写入 ClickHouse，读取经负载均衡器路由，Keeper 负责复制与节点注册。

![jump-clickhouse-implementation 1.jpg](https://clickhouse.com/uploads/jump_clickhouse_implementation_1_1c06fd00a1.jpg)

## Jump 内部不断扩张的数据需求

这套架构在实时分析上表现很好，但新的导出需求把它推到了原本的范围之外。各团队需要数据能实时被其他读者使用，包括批处理作业和跑在 Jump HPC 基础设施上的高性能计算负载。

从同一个实时集群上服务这些负载并不合适。为了扩展，Jump 需要把计算与存储分开，走向对象存储上的 Parquet 文件，让每一层都能独立伸缩。

现在平台支撑两类截然不同的负载。一类是实时分析：读者与写者都很快，摄取峰值每秒 1,000 万行，p99 低于 20 秒。另一类是批处理：读者更慢更重，拉取巨大的结果集并产生很高的出向吞吐，对延迟的容忍度也更大。

> 💡 **译注**：双写之所以可行，前提是「同一份数据有两种消费节奏」而不是「两种数据」。Jump 坚持 Kafka 作为唯一入口，意味着实时链路与批量链路拿到的是同一批事件的同一份副本，不需要在两条链路之间做对账——这对「零数据丢失 + 每日与源对账」的金融场景是硬约束。若改成两个独立入口，需要解决的就是依赖顺序、重复与遗漏，复杂度会指数上升。

## 为什么选 Iceberg

第二类负载的加入把 Jump 引向了 Iceberg。作为一种构建在 Parquet 之上的开放表格式，Iceberg 提供了可伸缩的长期保留能力，并让数据可被多种读者访问，包括 Spark、Polars 和 DuckDB。

Iceberg 对 Jump 的场景尤其有吸引力，因为它的行为像一个 ClickHouse 服务器。表存在于 REST API 目录中，并具备分区、排序键、统计信息、删除和 Bloom filter 等熟悉的概念，压缩方式也类似。

Jump 团队希望新架构保持简单。受 [Netflix 双写流水线](https://clickhouse.com/blog/netflix-petabyte-scale-logging)启发，他们把 Kafka 保留为唯一入口，再分叉成并行路径：一组消费者写入实时 ClickHouse 集群，另一组把 Iceberg Parquet 文件写到对象存储。

这条 Iceberg 写入路径的很大一部分由 ClickHouse 自己完成。例如 [clickhouse-local](https://clickhouse.com/docs/operations/utilities/clickhouse-local) 和 ClickHouse Server 可以直接把 Parquet 文件写到 S3。而因为 [ClickHouse 完整支持读取 Iceberg](https://clickhouse.com/docs/engines/table-engines/integrations/iceberg)，同一个负责低延迟摄取的集群也能查询 Iceberg 表，从而给用户一个统一的数据视图。

下一张图展示了 Jump 的双写流水线：Kafka 向并行消费者供数，分别写入 Iceberg 与 ClickHouse，同时 ClickHouse 也直接读取 Iceberg。

![jump-double-write-pipeline 1.jpg](https://clickhouse.com/uploads/jump_double_write_pipeline_1_35ef929405.jpg)

{{< figure src="/images/posts/clickhouse/blog-0605-jump-trading-uses-clickhouse-with-iceberg/01-flow.svg" caption="双写把一条实时链路拆成两种消费节奏：Kafka 仍是唯一入口，一组消费者写 ClickHouse 实时表、一组写 Iceberg Parquet 到对象存储，再由 ClickHouse 直接读 Iceberg 把两条腿缝成统一视图——实时与批量因此各自独立伸缩，却共享同一份事件。" >}}

这种统一是硬性要求。Jump 希望团队能在 Iceberg 与 ClickHouse 之间无缝切换，在两套系统上跑同样的查询，并根据业务需求获得不同的延迟与性能特征。

>「用上 ClickHouse，它所有最好的特性都会延续到 Iceberg 上。」
>—— Arnaud Adant，数据库团队负责人，Jump Trading

通过把 Iceberg 与 ClickHouse 集成，Jump 依然可以使用 ClickHouse 的核心能力，例如 [Keeper](https://clickhouse.com/docs/guides/sre/keeper/clickhouse-keeper)、[复制](https://clickhouse.com/docs/architecture/replication)、[字典](https://clickhouse.com/docs/dictionary)和[分布式表](https://clickhouse.com/docs/engines/table-engines/special/distributed)。Iceberg 表在需要时可以分片并通过单个分布式视图暴露出来。[访问控制](https://clickhouse.com/docs/operations/access-rights)在两套系统上保持一致，用户、角色和行策略都相同。ClickHouse 的 [system 表](https://clickhouse.com/docs/operations/system-tables)与[可观测性](https://clickhouse.com/docs/use-cases/observability)能力也一并延续。

> 📹 **视频**：原文此处有演示视频（Jump 在 ClickHouse 与「ClickHouse 读 Iceberg」两种模式下分别执行查询）。

演示展示了 Jump 如何在 ClickHouse 和「ClickHouse 读 Iceberg」两种模式下运行查询。上半部分展示 Jump 运行的 ClickHouse 集群，有 18 万亿行、40 个节点；下半部分展示 ClickHouse 在最新 Iceberg 版本上运行，使用 20 个节点。

## ClickHouse 很快，而且它变快的速度也在加快

在一次 20 节点 Iceberg 环境的实验中，一条 `GROUP BY` 查询（刻意不使用元数据快捷路径）在 **9.6 秒**内处理了 **3,760 亿行、109.5 TB** 数据，大约是每秒 400 亿行。

这些基准也印证了 Jump 的体感：ClickHouse 随时间越来越快。在各种查询的冷跑与热跑中，ClickHouse 后续版本的整体耗时稳定下行。比如一条 quantile 查询，性能从 [ClickHouse 25.12](https://clickhouse.com/blog/clickhouse-release-25-12) 的 13.5 秒提升到 26.2 的 8.5 秒。这条路线图让人得以一窥[把 ClickHouse 与 Iceberg 结合起来](https://clickhouse.com/blog/climbing-the-iceberg-with-clickhouse)现在与未来能做什么。

>「从 ClickHouse 查询 Iceberg 性能非常好。ClickHouse 今天在单个进程里能做的事，我们相信它也能以分布式方式在 Iceberg 上做到。那会非常棒，因为 Iceberg 是一个到处都被采纳的标准。」
>—— Arnaud Adant，数据库团队负责人，Jump Trading

*看看像 Jump Trading 这样的数据驱动团队为什么用 ClickHouse + Iceberg 来兼顾实时分析与批量负载。[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。*

---

## 今天就开始

想知道 ClickHouse 在你的数据上表现如何？几分钟内即可开始使用 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1482-get-started-today-sign-up&utm_blogctaid=1482)

---

## 总结

- **日志即事实记录系统**：当日志承担业务账本的角色时，「零丢失」不再是一个 SLO 选项，而是与「每天与源对账」绑在一起的审计要求，这会直接决定摄入链路不能有旁路。
- **双写是解决两种消费节奏的标准手法**：Kafka 单入口 + 并行消费者，让实时集群与 Iceberg 各自按自己的节奏伸缩；代价是两条链路都要维护，收益是无需跨链路对账。
- **Iceberg 的吸引力在于「像 ClickHouse」**：分区、排序键、统计、删除、Bloom filter 都能对上，团队原有的调优直觉可复用，学习成本被压到最低。
- **统一视图靠 ClickHouse 读 Iceberg**：同一集群既能低延迟摄取、又能查 Iceberg，加上共享的 Keeper/复制/字典/分布式表/访问控制，用户才能在同一条查询上自由换引擎而不换写法。
- **9.6 秒 3,760 亿行要看清前提**：这是 20 节点、刻意不走元数据捷径的 `GROUP BY`，衡量的是「真扫数据」的吞吐，而不是裁剪优化后的假象。
- 一句话：Jump 没有在实时和批量之间二选一，而是让同一份事件同时具备两种物理形态，再用 ClickHouse 把两种形态读成一体。
