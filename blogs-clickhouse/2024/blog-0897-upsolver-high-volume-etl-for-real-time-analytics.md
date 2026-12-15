# Upsolver：为 ClickHouse Cloud 实时分析打造的高吞吐 ETL

> 原文标题：Upsolver: High Volume ETL for Real-Time Analytics with ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/upsolver-high-volume-etl-for-real-time-analytics
> 发布日期：2024-04-30

---

## 核心要点

- Upsolver 新增 ClickHouse Cloud 作为目标端，可从数据库、文件与流式来源近实时地灌入大量数据，并只把发生变化的行流进 ClickHouse。
- 官方称这条路比现有 ETL / CDC 方案快 50 到 100 倍，也更省钱；典型客户负载是每秒 100 万–200 万事件，峰值可达该值的 2–5 倍。
- 基准测试里，44.7B 行、68,783 个文件、约 480 GB 数据，用 16 节点 Upsolver 集群在 108 分钟（1 小时 48 分）内加载完成，实例价 $3.60/小时，总成本约 **$100**。
- 架构主张是「少组件」：去掉 Debezium、队列、为持续加载文件而写的通知脚本，以及处理增量更新/删除的复杂转换逻辑。
- 两类作业分工清晰——ingestion job 把数据转成 Parquet/ORC 并分区落到 S3，transformation job 用 SQL 读暂存表、过滤转换后写入 ClickHouse 表。
- 与 CDC 场景配合时，Upsolver 会自动补齐 `IS_DELETED`、`EVENT_TIME` 等列，并对接 `CollapsingMergeTree` / `VersionedCollapsingMergeTree` 的更新删除语义。

## 导读

这是一篇厂商客座文章，介绍 Upsolver 如何把高吞吐 ETL 接到 ClickHouse Cloud 上。它要回答的问题是：当 ClickHouse 每秒要吞下数十亿行时，上游的转换、过滤和 CDC 该由谁来做，才能既不拖慢链路也不把架构搞复杂。文章的答案是「一个能按需扩缩的流式摄取层 + SQL 定义的作业」，并给出一份 44.7B 行的实测吞吐与成本数据。对正在设计 ClickHouse 上游管道的团队，文中关于架构简化、监控维度与 CDC 表引擎配合的部分最值得细读。

---

> 今天我们很高兴欢迎 Upsolver 作为客座作者来到博客。在数据世界里，ClickHouse 常常要处理每秒数十亿行的插入，能找到一个既高效又负担得起的 ETL 工具，总是值得关注的事。这正是我们在 Upsolver 分享其集成 ClickHouse 的方案时如此兴奋的原因。他们展示的 ETL 行吞吐量非常可观，同时还提供了丰富的转换能力，更重要的是，成本是算得过来的。让我们仔细看看他们的工作，以及它对 ClickHouse 数据处理意味着什么。

[Upsolver](https://upsolver.com) 是高规模数据摄取与转换的「傻瓜按钮」，我们很高兴宣布支持 [ClickHouse Cloud](https://clickhouse.com) 作为目标端。这项新集成让客户能够可靠地把数据库、文件和流式来源中的大量数据近实时地灌入 ClickHouse Cloud。Upsolver 会自动检测源端变化，并只把发生变化的行流进 ClickHouse，从而比现有 ETL 与 CDC 方案快 50 到 100 倍、成本也更低。

我们的客户经常用 Upsolver 投递高容量的嵌套流式数据，量级通常在每秒 100 万到 200 万事件，**峰值是这个数字的 2 到 5 倍**。[看看客户怎么说](https://www.upsolver.com/case-studies?nav_bar=customers)。同样地，[客户用 ClickHouse Cloud](https://clickhouse.com/use-cases) 在数秒内处理、存储和分析数十亿行数据。

## 规模化 ETL 的挑战

ClickHouse 是用于实时分析、数据驱动应用、以及越来越多低延迟 AI 用例的最快、最高效的开源数据库。只有当数据被加载进它众多专用表引擎之一时，用户才能从 ClickHouse 获得最大收益。虽然针对大批量加载的挑战已有现成方案，但在规模上做转换和过滤，会给用户带来更进一步的难题。

用 ClickHouse 在规模上做 ETL 所需的主要能力是：

1. **简单的高性能架构**——一种让数据必须穿过的系统和组件数量最少的架构

2. **流式摄取与转换**——可靠、高效地转换和过滤数据的能力

3. **对摄取作业的全面监控**——需要深入监控数据与摄取任务，这也能加速问题定位

Upsolver 提供了上述全部能力，下面我们详细说明。

## 简单的高性能架构

开箱即用地，ClickHouse 提供了大量面向主流数据源的 [connector](https://clickhouse.com/docs/en/integrations)，以及用于 ClickHouse Cloud 托管式持续摄取的 [ClickPipes](https://clickhouse.com/cloud/clickpipes)。有些 connector 由 ClickHouse 团队开发和维护，有些来自第三方厂商，还有一些来自社区。

如前所述，高性能且可靠的 ETL 与 CDC 的关键在于简单架构：只加载所需的数据、执行高效的过滤与转换、并提供可据以行动的观测能力。因此，为自己的用例识别、测试并落地合适的方案可能相当令人生畏。尤其是当数据量与吞吐上升时，要确保数据以正确一致的格式恰好投递一次，会变得越来越难。

用 Upsolver，ClickHouse Cloud 用户可以选择直接连接业务源系统、监听新事件并在传输过程中转换原始事件数据，同时 Upsolver 会自动扩缩容以匹配需求。

这使得简化架构成为可能——你可以去掉用于 CDC 的 Debezium、队列、用于持续加载文件的通知脚本，以及为处理行级增量加载、更新、删除而写的复杂转换。

ClickHouse Cloud 用户一直在寻找简单、高度可扩展、可靠且划算的方案，把多个来源的数据流进 ClickHouse，同时在写入前完成复杂的转换。Upsolver 的 [ClickHouse connector](https://docs.upsolver.com/reference/sql-commands/connections/create-connection/clickhouse) 正是做这件事的，而且不止于此。

## 流式摄取与转换

常见的做法是在你所选数据仓库之外建一个原始暂存区，先把数据过滤、转换、富化，再发往首选目标端。

要实现这种设计，用户需要一个成本高效的工具，它不仅要提供足够强大的过滤与处理能力，还要能扩展到仓库里常见的 TB 级数据量。

Upsolver 满足所有这些要求，让仓库用户可以声明两类作业：

[摄取作业（Ingestion job）](https://docs.upsolver.com/reference/sql-commands/jobs/create-job/ingestion) 让你从来源取数据，转成列式格式（Parquet 或 ORC），分区后暂存到 Amazon S3 这样的对象存储里。之后用户既可以灵活地把数据直接加载进 ClickHouse，也可以发往自己选择的其它目标端。

[转换作业（Transformation job）](https://docs.upsolver.com/reference/sql-commands/jobs/create-job/transformation) 让你从摄取作业在 S3 上创建的暂存表读取数据，用 SQL 近实时地过滤、转换和操纵这些行。转换作业可以组装成一条管道，最终把结果流入 ClickHouse 表。

{{< figure src="/images/posts/clickhouse/blog-0897-upsolver-high-volume-etl-for-real-time-analytics/01-flow.svg" caption="Upsolver 的两段式管道：摄取作业把任意来源落地成 S3 上的列式暂存表，转换作业再用 SQL 定义过滤与转换语义，最后写入 ClickHouse 的 MergeTree 表。" >}}

### 简单的配置

Upsolver 让用户能以极小的学习曲线构建上述生产级摄取作业。摄取作业既能用 UI 创建，也能用 SQL 创建。用户可以把 Upsolver 集成进自己的 CI/CD 流程，用 SDK 和 API 自动化管道的变更。[用向导开始](https://docs.upsolver.com/quickstarts/data-ingestion-wizard/using-the-wizard)。

![Upsolver 界面](https://clickhouse.com/uploads/upsolver_eec7e29909.png)

对习惯 SQL 的用户，作业可以用熟悉的 DDL 语法定义。下面这个简单例子展示了如何创建到 ClickHouse Cloud 的连接，以及一个持续从 S3 读取对象并加载进 ClickHouse 表的作业。

```sql
CREATE CLICKHOUSE CONNECTION my_ch_connection
CONNECTION_STRING = 'http://x.us-east-1.aws.clickhouse.cloud:8123/prod_db'
USER_NAME = 'username'
PASSWORD = 'password';

CREATE SYNC JOB load_iceberg_from_s3
DEDUPLICATE_WITH = (COLUMNS = (event_id), WINDOW = 12 HOURS)
AS COPY FROM S3 raw_s3_landingzone_connection
  location = 's3://landingzone/partner/'
INTO CLICKHOUSE my_ch_connection.prod_db.target_tbl;
```

## 全面监控与全托管数据同步

Upsolver 会自动保持源端与目标端同步、演进 schema，并确保数据类型正确匹配。它会自动从连接故障和网络抖动中恢复，并把流量尖峰的影响降到最低。此外，Upsolver 保证去重，并把迟到数据无缝纳入。[了解这是如何做到的](https://docs.upsolver.com/articles/get-started/understanding-sync-and-non-sync-jobs)。

对摄取作业的监控、对数据质量与健康状况的观测，都集中在同一个地方。Upsolver 的实时作业监控与数据可观测性让用户能快速发现并修复作业或数据层面的问题。用户可以对连接失败、schema 变更、处理量速率变化进行监控和告警。还能创建更复杂的告警，用于检测列值的唯一性、并确保满足用户自定义的数据质量预期。[进一步了解数据可观测性](https://docs.upsolver.com/reference/monitoring/datasets)。

![Upsolver 指标面板](https://clickhouse.com/uploads/upsolver_metrics_db135377e2.png)

> 💡 **译注**：为什么这里强调「监控集中在一个地方」而不是罗列功能？因为它是「简化架构」主张能否兑现的前提。少组件架构的代价是黑盒更多——你去掉了 Debezium、去掉了队列、去掉了通知脚本，出问题时就没有那层可以逐段排查的中间件。所以摄取层必须自己把连接状态、schema 变化、处理速率、去重结果都暴露出来，否则省掉的组件成本会以排障工时的形式还回来。移动/演进Schema 的告警尤其关键：源端加一列，若不能自动感知，下游 ClickHouse 表就会静默丢字段。

## 测试持续摄取的性能

高容量、持续的数据摄取是许多 ClickHouse Cloud 客户的常见场景，我们想评估 Upsolver 能多快加载 **44.7B** 行数据——这些数据分成 68,783 个文件，总计约 480 GB（每个文件约 7 MB）。

在这个测试里，我们展示的是 Upsolver 持续把新数据加载进 ClickHouse 的速度，不包含一次性的历史回填。为此我们建了一个与上面示例类似的作业（`load_orders_to_clickhouse`）。Upsolver 是流处理系统，所以它会按事件顺序尝试加载数据。执行计划生成后，Upsolver 开始读文件、把行切成块、再把块加载进 MergeTree 表。

我们使用了一个 3 节点、360 GiB 内存、96 vCPU 的 ClickHouse Cloud 集群，以及一个 16 节点、96 vCPU、760 GiB 内存的 r6i.24xlarge 集群给 Upsolver。默认情况下 Upsolver 使用 AWS EC2 Spot 实例（原文写作 SpotSPOT），因此单实例成本只有 $3.60/小时/实例。

下图展示了 Upsolver 从 S3 复制文件、解析行、加载进 ClickHouse 的各项任务。平均来看，复制任务耗时约 3.5 分钟。作业从 15:22 开始复制数据，17:10 结束，运行时间 108 分钟，也就是**1 小时 48 分钟**加载完 44.7B 行。按 $3.60/小时/实例计算，加载 44.7B 行的总成本只有 **$100**。

![插入性能](https://clickhouse.com/uploads/insert_performance_upsolver_3c28cc40b8.png)

Upsolver 会自动检测源端变化，只把变化的行流进 ClickHouse。编排与任务调度在内部处理，无需 Airflow 或 AWS Lambda 之类的外部工具。[进一步了解](https://docs.upsolver.com/reference/sql-commands/jobs/create-job/transformation/insert)转换作业。

## 什么时候该把 Upsolver 与 ClickHouse Cloud 一起用

Upsolver 是专门为让用户可靠地在业务系统与分析系统之间搬运高容量、高吞吐数据而构建的。Upsolver 与 ClickHouse 常一起用于下面四类场景。

### 流式 ETL → ClickHouse Cloud

Upsolver 支持从 Apache Kafka（自管理）、Confluent、Amazon Kinesis 或 Amazon MSK 直接流式写入 ClickHouse 表。通常情况下，应用事件以每秒数千条的速率流式产生，而在广告技术和游戏等更极端的场景里，速率会超过每秒 100 万条。如果你需要在写入前对这些数据做转换和过滤，Upsolver 在满足这些要求上独具优势。

![Upsolver 流式 ETL](https://clickhouse.com/uploads/Upsolver_streaming_data_e650bd139b.png)

### 对象存储（S3）→ ClickHouse Cloud

你可以用 Upsolver 把对象存储（如 Amazon S3）中批量产出的数据持续加载进 ClickHouse 表。这类数据常来自合作伙伴、从遗留系统导出，或由安全、基础设施、系统日志与链路追踪工具生成。在这些场景里，用户通常希望先过滤和整理（修时间戳、剔除坏行、富化等）TB 级数据，再尽可能快、尽可能省地把行加载并合并进 ClickHouse。

![Upsolver 对象存储](https://clickhouse.com/uploads/Upsolver_object_storage_3be8ad6b77.png)

### 摄取到 ClickHouse Cloud + Iceberg

虽然 ClickHouse 是一个极快且能力强的实时数据库，许多公司仍会用一系列工具做分析、用结构化与半结构化数据训练 ML 模型。为服务这些用例，他们必须用 [Apache Iceberg](https://iceberg.apache.org/) 把原始事件存进湖仓。Iceberg 表格式让在对象存储中组织和管理大量结构化数据变得容易，也让你能轻松重排和演进大型数据集以更好满足业务需求，而不必昂贵地重写数据文件。数据入湖之后，表可以从 ClickHouse、带 Python 的 Jupyter notebook、以及 Apache Spark 和 Flink 等其它现代处理引擎访问。

![Upsolver 摄取到 ClickHouse + Iceberg](https://clickhouse.com/uploads/Upsolver_ingestion_into_CH_Iceberg_10803c4f42.png)

### 变更数据捕获（CDC）

ClickHouse 允许用户就地查询数据，比如直接查 S3 或 MySQL 而不必先加载进本地表；这也被称为查询联邦（query federation）。此外，用户也可以从外部系统临时抽取数据、插入 ClickHouse 本地表以做快速分析。然而这些方式都有局限，并不适合在源数据变化时保持本地表最新。

为解决这个问题，Upsolver 让用户可以把业务数据库中的源端变更（CDC）流进 Iceberg 湖仓和 ClickHouse。Upsolver 确保这些事件被转换成合适的格式，以利用 ClickHouse 实现 CDC 更新/删除逻辑的 [CollapsingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/collapsingmergetree#table_engine-collapsingmergetree) 或 [VersionedCollapsingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/versionedcollapsingmergetree#versionedcollapsingmergetree) 表引擎。Upsolver 会补齐 `IS_DELETED` 和 `EVENT_TIME` 等额外列，也允许你加入有助于在 ClickHouse 里实现高效 CDC 的计算字段。

## 打包一大堆价值

Upsolver 面向 ClickHouse Cloud 的高容量 connector 让用户能统一数据摄取与搬运，简化架构，并把快速、可靠、高质量的数据送进 ClickHouse、Iceberg 湖仓和业务系统。这项新集成让客户能够可靠地把数据库、文件和流式来源中的大量数据近实时地灌入，比其它方案快 50 到 100 倍，而且便宜得多。

[免费试用 Upsolver 14 天！](https://www.upsolver.com/ingestion-signup?utm_page=clickhouse)

## 总结

- **吞吐瓶颈往往不在 ClickHouse，而在上游。** 3 节点 ClickHouse Cloud 配 16 节点 Upsolver，108 分钟灌完 44.7B 行；这说明把转换和过滤前移到独立、可扩缩的摄取层，是让 ClickHouse 吃满写入带宽的常见做法。
- **成本数据要看清口径。** 约 $100 的加载成本建立在 Spot 实例 $3.60/小时之上，且不含一次性历史回填；如果换成按需实例或包含回填，成本结构会完全不同。
- **「少组件」是这套方案的核心卖点。** 去掉 Debezium、队列、文件通知脚本与增量更新转换，换来的复杂度转移到摄取层自身的可观测性上，所以监控告警能力必须一起评估，而不是当作附加项。
- **两类作业的分界很清楚。** ingestion job 负责格式与分区（Parquet/ORC + S3 暂存），transformation job 负责 SQL 语义的过滤与转换；把两件事分开，才能让同一条暂存数据服务多个下游（ClickHouse、Iceberg）。
- **CDC 场景要预先想好表引擎。** `CollapsingMergeTree` / `VersionedCollapsingMergeTree` 的更新删除语义依赖 `IS_DELETED`、`EVENT_TIME` 这类辅助列，写入端必须配合生成，事后补列成本很高。
- **边界提醒：** 本文是 Upsolver 的客座文章，50–100 倍的对比对象与测试条件由厂商给出，落地前应在自己的数据形态（文件大小、嵌套层级、去重窗口）上复测。
