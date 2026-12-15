# 用 ClickHouse 构建 Medallion 架构

> 原文标题：Building a Medallion architecture with ClickHouse
> 原文链接：https://clickhouse.com/blog/building-a-medallion-architecture-with-clickhouse
> 发布日期：2026-04-17
> 原文作者：PME Team

---

## 核心要点

- Medallion 架构把数据流水线分成 **Bronze / Silver / Gold** 三层，数据质量逐层提升；本文证明这三层**全部可以用 ClickHouse 原生构件实现**，不需要 Spark、Delta Lake 之类的外部框架。
- Bronze 层负责高速落地：用 MergeTree 承接插入、用 **24.8 引入的 `JSON` 类型**容忍不确定结构、用物化列做非破坏性加工，排序键按「全表扫描」的读顺序（通常是时间）来定。
- Silver 层靠**增量物化视图**在插入时过滤脏行、统一 schema；需要去重或处理 CDC 时换 `ReplacingMergeTree`，但它只是最终一致，查询要加 `FINAL`，非法行可以分流到死信队列。
- Gold 层靠**可刷新物化视图**做 join 与聚合，产出按访问模式定排序键的反范式表；再挂一层增量物化视图把 `GROUP BY` 结果预计算进 `AggregatingMergeTree`，把计算从查询时移到插入时。
- 这套架构的代价明确：Gold 层天然要复制多份数据、多层带来了运维复杂度、而**层间搬运必然引入数据可用性延迟**，因此它更适合高重复率、对实时性要求不那么苛刻的数据集。
- 三层不是必须全用——数据质量本来就干净、没有重复时，可以整层跳过 Silver。

## 导读

这是一篇「方法论 + 落地映射」的文章：Medallion 这套分层模式过去基本和 Spark + Delta Lake 绑定，作者想做的是把它完整搬进 ClickHouse 的原生能力里。文章按 Bronze / Silver / Gold 逐层讲，每层给出该用哪个表引擎、哪种物化视图、哪些参数，并且不回避缺点——数据复制、多层运维、以及最重要的「延迟换质量」这个根本取舍。读完你能得到一张对照表：每一层要解决什么问题、ClickHouse 里对应什么构件、以及什么情况下该砍掉某一层。下一篇会拿 Bluesky 的实时数据流做完整的实战演示。

## Medallion 架构是什么？

大规模数据工程需要高效地组织、变换和分析数据集。Medallion 架构——一种通过分层变换来组织数据并提升数据质量的数据工作流设计模式——已成为管理复杂数据集的广泛采用方案。传统上它用 Spark 和 Delta Lake 这类工具实现，这套工作流确保原始的、「脏」的数据能被系统性地提纯为干净、高质量、可供终端用户分析与应用直接使用的数据集。

本文探讨如何**完全用 ClickHouse 原生构件**实现 Medallion 架构，彻底摆脱对外部框架或工具的依赖。凭借[领先的查询性能](https://benchmark.clickhouse.com/)、对大量数据格式的支持，以及内建的数据管理与变换能力，ClickHouse 可以高效实现该架构的每一个阶段。

虽然本文旨在说明 Medallion 架构的三个阶段如何在理论上用 ClickHouse 构建，后续文章会用 Bluesky 数据集的实时流做实践演示。那份数据集包含许多常见的数据挑战，包括畸形事件、高重复率和时间戳不一致，非常适合展示下文描述的流程。

## Medallion 架构的组成

Medallion 架构是一种被广泛采用的数据工作流，把数据组织成层级结构，数据质量随着流经各阶段而逐步提升。虽然它主要应用于数据湖仓（data lake house），这套架构同样可以用于实时数据仓库，作为实现高效数据管理与变换的手段。

![diagram-1-medallion.png](https://clickhouse.com/uploads/diagram_1_medallion_6575d8d50e.png)

该架构包含三层（或三个阶段），每层在数据 pipeline 中承担不同职责：

- **Bronze 层**——这一层是原始、未经处理的数据从源系统直接落地的区域：简单说就是「暂存区」。数据以原始结构存储，只做最少的变换并附加元数据。这一层针对快速写入优化，同时可以作为源数据的历史存档，随时可供重处理或调试。

> Bronze 层是否应存储全部数据是个有争议的点，有些用户倾向于先过滤数据并应用变换，例如展平 JSON、重命名字段，或过滤掉格式不佳的数据。我们对此不过分坚持立场，但建议只针对 Silver 层的消费来优化存储——不要为其他消费者优化。

- **Silver 层**——在这里，数据被清洗、去重，并统一到一致的 schema；上一层的原始数据被丰富和变换，提供更准确、更一致的视图。这些数据可以稳定地用于企业级用例，例如机器学习和分析。数据模型应当在这一层浮现，重点确保主键与外键一致，以简化后续的 join。虽然不常见，但应用和下游消费者也可以读这一层——通常是需要整份已清洗数据集的业务级应用，比如 ML 工作流。重要的一点是：**数据质量在这一层之后不会再提升，提升的只是查询它的效率**。

- **Gold 层**——这一层旨在提供完全治理过的、业务就绪的、面向具体项目的数据集，让消费者更容易（也更高性能地）访问数据。这些数据集通常被反范式化或预聚合，以获得最优的读性能，并且可能由上一层 Silver 的多个表组合而成。这一层的重点在于应用最终的变换，确保最高数据质量，供终端用户或应用（例如报表和面向用户的仪表盘）消费。

这种分层的数据 pipeline 思路，旨在高效解决数据质量、重复和 schema 不一致等挑战。通过增量式变换原始数据，Medallion 架构力求保证清晰的 lineage（血缘），并让数据集逐步提纯、最终可用于分析或生产运营。

> 我们觉得 Medallion 架构的命名其实可以更好，因为它没有直接表达各层的内容；但每层都有值得借鉴的流程，以及它帮助强制的纪律。

> 💡 **译注**：为什么「Medallion」这个名字不好用？因为它描述的是**结果的光泽度**（铜→银→金）而不是**职责边界**。实际工程里真正决定架构是否成立的是每层的「合同」：Bronze 只承诺「原样可重放」、Silver 只承诺「同一行只有一份且类型正确」、Gold 只承诺「按某个访问模式最快」。一旦按「光泽度」理解，就容易在 Bronze 层提前做清洗，结果既丢了重放能力，也没换来查询性能——原文后面反复强调「Silver 之后质量不再提升」，说的就是这件事。

## 用 ClickHouse 实现 Medallion 架构

本节我们提出 Medallion 架构每一层如何用 ClickHouse 实现，以及如何用原生特性在层间搬运数据。这套做法基于我们的内部经验和对用户的观察，是灵活且持续演进的，欢迎反馈以进一步改进。

### ClickHouse 的 Bronze 层

Bronze 层是原始、未处理数据的入口，用 ClickHouse 灵活且高性能的构件针对高吞吐写入做了优化。它可能充当历史存档，为 lineage、调试或重处理保留原始数据，而不需要事先做完整的清洗或去重。这种对性能与灵活性的侧重，为后续阶段的提纯与变换奠定了坚实基础。

![diagram_2_medallion_d8eba4506b.png](https://clickhouse.com/uploads/diagram_2_medallion_d8eba4506b.png)

用 ClickHouse 实现 Bronze 层时，其关键特性包括：

#### 从数据源写入

数据可以通过客户端、Fivetran 这类 ELT 工具直接写入这一层，或用 ClickPipes、ClickHouse Kafka connector 消费 Kafka 流。在 ClickHouse Cloud 里，[S3Queue](https://clickhouse.com/docs/en/engines/table-engines/integrations/s3queue) 与 [ClickPipes](https://clickhouse.com/docs/en/integrations/clickpipes) 提供了额外选项，可以从 S3 bucket 增量读取 **70 多种数据格式**（可选压缩），包括 Parquet 以及 Iceberg 这类湖格式。用 S3 作为暂存区的做法，在处理 schema 一致性较差的较大半结构化数据时尤其常见。

#### 针对快速插入的优化

我们的 Bronze 层通常用 MergeTree 实现，它天生为高效处理快速插入而设计。表的 schema 与排序键的设计要同时支持高效插入，以及在数据需要重放（到 Silver 层）或为排查数据质量问题而探索时保持可接受的读性能。考虑到这一层不服务消费者，我们建议把排序键针对高效的全量扫描优化，即用一个与读顺序一致的排序键——通常是时间。

#### 支持半结构化 JSON 数据

ClickHouse 新增的 [JSON 类型](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)是 Bronze 层处理半结构化数据的关键特性。这个类型允许写入动态、不可预测的 schema，无需事先做强约束，因此对结构不一致或持续演进的数据集特别有价值。通过支持高度动态的 JSON，Bronze 层成为原始数据的有效落地场所，能容纳 schema 一致性无保证的场景。注意 JSON 类型[支持过滤规则](https://clickhouse.com/docs/en/sql-reference/data-types/newjson)，可以控制保留哪些对象路径。用户也可能希望在写入这一层之前过滤掉所有非法 JSON，并视情况展平复杂结构。

> 这个类型的使用并不局限于 Bronze 层，在其他层也有合理用法，例如那些设计上就是动态 schema 的列，比如用户标签。

#### 用物化列做基础处理

物化列提供了一种强大机制，在写入时抽取和变换特定字段。虽然作用范围有限，但它能为常查属性创建派生列，从而高效处理 JSON 数据。这在 JSON 数据包含不规则路径或结构时特别有用，可以在不做完整 schema 约束的前提下完成基础预处理。这些抽取出来的列通常还用于后续的条件过滤。

#### 分区与数据保留

Bronze 层的表可以[分区以优化查询性能并实现高效的数据管理](https://clickhouse.com/docs/en/migrations/postgresql/data-modeling-techniques)。建议配置[ TTL 规则](https://clickhouse.com/docs/en/guides/developer/ttl)让不再需要的旧数据过期，确保合规并高效使用存储。

### ClickHouse 的 Silver 层

Silver 层是 Medallion 工作流的下一阶段，把 Bronze 层的原始数据变换成更一致、结构更好的形态。这一层处理数据质量问题，例如过滤非法行、统一 schema、执行变换。用 ClickHouse 时，我们通常看到 Bronze 表被直接映射为 Silver 等价表，但数据集更干净、更丰富，成为 Gold 层高级呈现的基础。

![diagram_4_medallion_ffac29be44.png](https://clickhouse.com/uploads/diagram_4_medallion_ffac29be44.png)

#### 增量物化视图

Silver 层通常用挂在 Bronze 层上的[增量物化视图](https://clickhouse.com/docs/en/materialized-view)填充。这些视图对新插入 Bronze 层的数据块执行查询，应用过滤、变换与 schema 归一化，再把结果写入 Silver 层表持久化。这些视图实现了高效、持续的数据变换；通过挂多个视图，用户可以创建数据的不同版本，各自指向不同的 Silver 层表以服务不同的下游用例。此外，非法或无法处理的行可以通过单独的物化视图重定向到死信队列，从而在不污染主数据集的前提下进行检查与潜在恢复。

#### 处理去重与 CDC

对需要去重或处理 Change Data Capture（CDC）流的用例，可以使用 [ReplacingMergeTree 表引擎](https://clickhouse.com/docs/en/guides/replacing-merge-tree)。该引擎用排序键执行去重（用唯一值集合标识一行），更新则被摊薄为带版本号的插入——这在 CDC 场景里特别有用。注意 ReplacingMergeTree 在合并时去重，因此只是最终一致，需要在查询时使用 [`FINAL` 运算符以确保结果零重复](https://clickhouse.com/docs/en/guides/replacing-merge-tree#querying-replacingmergetree)。总体而言，我们建议下游应用从这一层谨慎读取，因为这个子句会带来可观的查询时间开销。

#### 分区与数据保留

与 Bronze 层类似，Silver 层的表也可以分区，以优化查询性能并用 TTL 管理数据。在用 `FINAL` 读取 ReplacingMergeTree 表时，[分区还能带来性能提升](https://clickhouse.com/docs/en/guides/replacing-merge-tree#exploiting-partitions-with-replacingmergetree)。我们建议用户遵循最佳实践，例如优化合并操作以维持性能。由于这一层不承担长期存档职责、也可能不作为下游用例的数据源，数据在这一层的保留期可以比 Bronze 和 Gold 层更短，分区粒度也可以更细。

### ClickHouse 的 Gold 层

Gold 层是 Medallion 架构的最后阶段，数据在这里被治理成完全反范式的、业务就绪的数据集，针对终端应用与分析场景的消费做了优化。它由 Silver 层通过可刷新物化视图（Refreshable Materialized Views）填充，这类视图执行包括 join 与聚合在内的复杂变换。这确保数据处于最可用的形态，把查询时的 join 甚至聚合需求降到最低——不过 ClickHouse 的亚秒级性能也让[实时星型模型 join](/resources/engineering/real-time-analytics-star-schema-joins)成为严格反范式化之外的可行替代。Gold 层的表以高性能为目标设计，以最小延迟和最高效率支撑下游应用。

![diagram_3_medallion_32a773efdd.png](https://clickhouse.com/uploads/diagram_3_medallion_32a773efdd.png)

#### 可刷新物化视图

与用于填充 Silver 层的增量物化视图不同，Gold 层用[可刷新物化视图](https://clickhouse.com/docs/en/materialized-view/refreshable-materialized-view)填充。这些视图定期对 Silver 层表执行，支持诸如复杂 join 之类的高级变换，在写入 Gold 层表之前把数据反范式化。当数据源是使用 ReplacingMergeTree 的 Silver 表时，这些视图可以在查询中带上 [`FINAL` 运算符](https://clickhouse.com/docs/en/sql-reference/statements/select/from#final-modifier)，确保插入 Gold 层的是完全去重后的数据。这种做法在保持最高数据质量的同时，保留了应对高级查询需求的灵活性。

#### 面向下游应用的表设计

Gold 层的表通常用标准 MergeTree 实现，[排序键专门针对下游应用的访问模式优化](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)。这些反范式数据集的设计目标是尽量减少额外 join，让应用能做快速、高效的读取。通过让 schema 与键贴合终端查询的需求，这些表能无缝接入报表工具、仪表盘和交互式用户体验。

#### 用增量物化视图做预聚合

除了存储反范式数据集，Gold 层还常包含用于预计算聚合的增量物化视图。这些视图对新插入 Gold 层表的数据执行 `GROUP BY` 查询，把中间聚合结果用 [AggregatingMergeTree 引擎](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/aggregatingmergetree)写入目标表。把计算从查询时移到插入时，能显著降低查询延迟。相应地，下游查询只需合并更小的中间状态，因而极具性能优势，适合支撑带有丰富过滤与聚合能力的面向用户的应用。

> 我们的演示应用 ClickPy 就大量利用物化视图，为一个万亿行的 Python PYPI 数据集提供可视化与过滤能力。更多细节见 [ClickPy 的 GitHub 仓库](https://github.com/ClickHouse/clickpy)。

### 完整的 ClickHouse Medallion 架构

把上述各阶段拼起来，我们就得到完整的 ClickHouse 驱动 Medallion 架构：

![diagram_5_medallion_f7d71b9a08.png](https://clickhouse.com/uploads/diagram_5_medallion_f7d71b9a08.png)

{{< figure src="/images/posts/clickhouse/blog-0131-building-a-medallion-architecture-with-clickhouse/01-flow.svg" caption="Medallion 三层在 ClickHouse 中的落地：Bronze 用 MergeTree + JSON 类型接住原始数据，Silver 用增量物化视图清洗去重，Gold 用可刷新物化视图反范式化并用 AggregatingMergeTree 预聚合。" >}}

这套用 ClickHouse 实现的 Medallion 架构，通过分层变换为数据 pipeline 管理提供了一种结构化方法。借助对 70 多种文件格式的支持，原始数据可以直接写进 Bronze 层（用 [s3Queue](https://clickhouse.com/docs/en/engines/table-engines/integrations/s3queue) 或 ClickHouse Cloud 里的 [Clickpipe](https://clickhouse.com/docs/en/integrations/clickpipes)），然后在 Silver 层被增量式提纯和丰富，最后在 Gold 层完成治理，以最优形态供应用与分析消费。利用 ClickHouse 的 MergeTree 表、（增量/可刷新）物化视图以及对多样文件格式的支持，这套架构无需依赖外部工具即可完成数据写入、变换与交付。

> 注意用户并不被绑定为必须部署全部三个阶段，可以砍掉任意一层。例如，如果数据交付时质量问题极少、也没有重复，用户可能愿意跳过 Silver 阶段。

虽然这套架构的好处很有说服力——它为向终端用户和应用交付干净、优化的数据提供了一套清晰的方法论与工具集——但它也确实有一些缺点。

Gold 表天然会以多种方式呈现同一份数据，每种都针对其消费应用优化，因此需要复制数据。不过，相关的数据复制成本可以通过为 MergeTree 表使用对象存储、实现存算分离来缓解。

此外，这套架构需要管理多个层级，给数据 pipeline 带来额外复杂度。这需要监控，而监控可以通过 [ClickHouse 系统表](https://clickhouse.com/docs/en/operations/system-tables)实现——它们提供了对[物化视图](https://clickhouse.com/docs/en/materialized-view)状态与数据迁移过程的可见性；同时借助 [ClickHouse 数据源](https://grafana.com/grafana/plugins/grafana-clickhouse-datasource/)，Grafana 这类工具可以对视图失败或数据不一致等问题告警。

更难缓解的是这套架构固有的数据可用性延迟——因为数据必须系统性地逐层流转。因此在数据可用性至关重要的实时场景中，这套架构更难优化。

## 结语

用 ClickHouse 实现的 Medallion 架构展示了一种强大、自包含的数据工作流管理方法，让数据写入、变换与消费成为一体。借助 ClickHouse 的原生特性，组织可以构建高效、可扩展的 pipeline，为分析与应用交付干净、优化的数据集。

ClickHouse 实现中最突出的特点是它的自包含性：所有数据写入、变换与消费都原生发生在 ClickHouse 内，无需外部工具。

下一篇博客我们会展示为 Bluesky 数据搭建 Medallion 架构实用部署的步骤，托管在 [sql.clickhouse.com](http://sql.clickhouse.com) 上，届时你可以直接探索和查询该架构的每一层。敬请期待！

---

## 总结

- **Medallion 的本质是「层间合同」而不是「三次清洗」**：Bronze 只承诺原样可重放，Silver 承诺同一行只有一份且类型正确，Gold 只承诺按某个访问模式最快。搞混这三者的承诺，架构就会退化成一堆重复的表。
- **物化视图的选择是分层设计的核心决策**：插入时触发的增量物化视图适合 Bronze→Silver（过滤、schema 归一、死信分流），定期执行的可刷新物化视图适合 Silver→Gold（join、聚合、反范式化），因为后者的数据源需要「已经不再变化」。
- **去重的代价要提前算清**：`ReplacingMergeTree` 只是最终一致，查询必须带 `FINAL` 才有零重复保证，而这个子句在宽时间范围上开销显著——这就是原文建议「下游应用谨慎读 Silver 层」的原因。
- **适用边界要承认**：这套架构适合重复率高、对实时性要求不苛刻的数据集。实时场景下，「数据必须逐层流转」本身就是延迟来源，硬套三层反而比直接一层落地+视图预聚合更慢。
- **三层不必全上**：数据本来就干净、无重复时，砍掉 Silver 层直接 Bronze→Gold 是合理的简化；反过来强行保留每一层只会增加运维面而不增加数据质量。
- 一句话概括：分层架构省下的是「重复计算与重复排查」的成本，付出的是「数据延迟与层间运维」的成本，是否划算取决于你的数据有多脏、以及业务能容忍多久的延迟。
