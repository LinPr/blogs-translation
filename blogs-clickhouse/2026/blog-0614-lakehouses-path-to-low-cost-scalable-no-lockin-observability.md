# 开放表格式 + Lakehouse 是可观测性的未来吗？

> 原文标题：Are open-table-formats + lakehouses the future of observability?
> 原文链接：https://clickhouse.com/blog/lakehouses-path-to-low-cost-scalable-no-lockin-observability
> 发布日期：2026-04-17
> 原文作者：Melvyn Peignon and Dale McDiarmid

---

## 核心要点

- 基于 Apache Iceberg / Delta Lake 的 Lakehouse 正在变得可用于可观测性：Parquet 的列式压缩与过滤能力，叠加 schema 演进、快照与 catalog，已经能撑起「对象存储的成本 + 数据库的语义」。
- 但规模化的遥测数据仍有多处硬约束：分区策略两难、元数据膨胀、并发写争用、Parquet 对半结构化数据与点查的先天不足，以及对象存储的高延迟。
- Parquet 的 `VARIANT` 类型、Databricks 的 liquid clustering，以及 Lance 这类新格式，正在缩小上述差距；其中 Lance 取消了固定 row group，允许列独立 flush 页。
- 可观测性的查询模式是「大量扫描 + 高频点查（按 `trace_id`、`span_id`）」的混合负载，而 Parquet 的 row group 与元数据模型在这两种模式之间被迫做取舍，点查尤其吃亏。
- ClickHouse 已支持直接查询 Parquet、通过 `DataLakeCatalog` 引擎挂载 AWS Glue / Unity Catalog / LakeKeeper / Nessie，并为 Iceberg 与 Delta Lake 增加了写入支持。
- 常见落地形态仍是 dual-write：热数据写 MergeTree 供实时分析，冷数据写开放表格式做低成本长期保留；代价是数据写两遍、分别管理。

## 导读

这篇文章在回答一个具体问题：既然 Lakehouse 已经把数据湖变成了「可以当数据库用」的东西，那能不能把可观测性负载也搬上去？作者的结论是「方向对、但目前还不够」——Parquet 为大规模顺序扫描而生，而可观测性是一半扫描一半点查的混合负载，加上对象存储的高延迟与元数据的放大效应，纯 Lakehouse 方案在延迟和运维复杂度上仍要付代价。读完你能拿到一份清晰的取舍清单：哪些问题已经被新格式和新特性解决、哪些是 Parquet 的结构性限制、以及为什么 ClickHouse 选择「既能查开放格式、又保留 MergeTree」的路线。

---

> **TL;DR**
>
> 使用 Apache Iceberg 与 Delta Lake 这类开放表格式的 Lakehouse 正在变得适用于可观测性：它把 Parquet 的列式压缩与过滤能力，与 schema 演进、快照、catalog 组合到了一起。
>
> 但规模化遥测仍有挑战：分区取舍、元数据增长、并发写入、Parquet 对半结构化数据与点查的限制，以及对象存储延迟。一些新工作——例如 liquid clustering、Parquet 新的 `VARIANT` 类型，以及 Lance 这类新兴格式——正在帮助缩小差距。

## 用于可观测性的 Lakehouse

过去五年里，组织管理和分析数据的方式经历了一场革命。Apache Iceberg 与 Delta Lake 这样的开放表格式，把曾经混乱的数据湖世界带进了分析与数仓的结构化时代。它们促成了[数据 Lakehouse](https://clickhouse.com/resources/engineering/data-lakehouse)——承诺对象存储的可扩展性与低成本，同时具备数据库的语义。

![table_format_adoption.png](https://clickhouse.com/uploads/table_format_adoption_98adff9c63.png)

曾经，数据湖逼着用户在灵活性与结构之间二选一；如今开放格式在简单文件之上提供了表级抽象，把一堆数据集合变成了行为更像数据库系统的东西。它们减少重复、**消除厂商锁定**，并为原本非结构化的大数据集带来数据库级的治理与一致性。更关键的是，它们**把存储与计算解耦**，造出一个**任何查询引擎都能挂载**的中立存储层。用户因此可以为每种负载挑选最合适的工具，而不必绑死在某个厂商或某个执行引擎上。

如果你和我们一样，把可观测性当成「另一类数据问题」，那么这个问题就自然而然地冒出来了：**我们能不能把带开放表格式的 Lakehouse 用在可观测性负载上？**

更具体地说：它们是否提供了可观测性场景需要的那些性质——**快速读取、适配半结构化事件的灵活 schema、良好的压缩、低成本的长期保留，以及高吞吐写入？**

这篇文章里，我们既探讨 Lakehouse 所用开放表格式及其底层技术的优势，也探讨它们的不足，同时指出那些我们认为会让这些格式未来成为可观测性负载重要组成部分的、令人鼓舞的进展。

> **今天就来试用 ClickStack**——用一条命令部署世界上最快、最可扩展的开源可观测性栈。[立即开始](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started?loc=blog-o11y-global-cta&utm_source=clickhouse&utm_medium=web&utm_campaign=blog)

## Lakehouse 在可观测性上成立的部分

很多团队已经在把日志、链路或指标直接写进对象存储，以获得低成本的长期保留。开放表格式在其上增加了数据库式的语义，让这些数据可以被包括 ClickHouse 在内的一系列引擎查询，既没有厂商锁定，也不需要把数据复制出来、再加工进专用的可观测性系统。理论上，这条路径能带来更低的计算成本、更少的数据重复——以及通常伴随数据搬移产生的网络成本——同时提供**低成本的长期保留**。下面我们从最底层的文件格式 Parquet 开始，逐层看这些性质。

### Parquet——扎实的列式基础

[Apache Parquet](https://en.wikipedia.org/wiki/Apache_Parquet) 是一种为大数据集高效分析处理而设计的列式文件格式。它不像传统数据库那样把行存在一起，而是按列存储，查询因此可以只读取需要的字段——**这对可观测性里的聚合与图表来说再合适不过**。这种列式布局还带来了**极高的压缩效率**，尤其在取值有序或大量重复时。在每一列内部，Parquet 会施加 run-length、dictionary、delta 等数据感知编码，减少冗余、把值存得更紧凑。

![parquet.png](https://clickhouse.com/uploads/parquet_905ec2ac5e.png)
_以 Parquet 文件形式呈现的 Web 分析数据集示例_

Parquet 文件中的每一列被划分为若干 column chunk（2），用来存放该列的数据。column chunk 又进一步切成 page（3），通常几 MB 大小，作为读取时的 I/O 单位。每个 page 再在 block 级别用 Zstandard（ZSTD）或 Snappy 之类的算法压缩，既降低存储占用，也减少读取时的 I/O 量。这套分层设计共同追求的是**压缩效率、快速选择性读取**与可控元数据之间的平衡——与 ClickHouse 自己的列式 MergeTree 引擎是同一套原理。

最后，Parquet 把 column chunk 归组为 row group（1），每个 row group 代表数据集的一个横向切片。row group 往往是并行的关键：多数查询引擎会在多个线程或节点上独立处理它们。每个 row group 的大小由写入方决定。虽然大多数引擎按 row group 并行，较新的实现（包括 ClickHouse 的 v2 reader）还能在 page 内部按列并行、或跨多个文件并行，在宽表上性能更好。

Parquet 还带有一层丰富的元数据与统计信息，**让数据在真正被读取之前就能被高效过滤**。每个文件把这些信息存在 footer（4）里，描述 schema、编码方式以及列级的 min-max 统计。在 column chunk 层（1），Parquet 可能包含用于[编码列值](https://parquet.apache.org/docs/file-format/data-pages/encodings/)的字典，既改善压缩也加速存在性检查。在这些 chunk 内部，单个 page（2）也可以携带 min/max 统计，从而支持**细粒度裁剪、实现快速读取**。此外 row group 层（3）支持 Bloom filter，用来高效判断某个值是否可能存在。这些元数据结构让查询引擎能迅速定位文件里相关的部分，把 I/O 和 CPU 开销降到最低。

![parquet_structure.png](https://clickhouse.com/uploads/parquet_structure_645d593488.png)

> Parquet 的列式布局、统计信息与现代压缩算法的使用，同时带来了高压缩比与高效过滤。这些特性使它很适合那些「选择性过滤 + 大范围扫描与聚合」的可观测性负载。

### 开放表格式——在坚实基础上往上盖

Parquet 为大多数 Lakehouse 系统提供物理存储基础，但它只是一个文件格式：定义了数据布局，却不管理变更、也不协调写入方。Apache Iceberg 与 Delta Lake 这样的表格式在 Parquet 之上补齐了必不可少的表语义：[快照](https://iceberg.apache.org/docs/nightly/branching/)、[schema 演进](https://iceberg.apache.org/docs/nightly/evolution/)、time travel 与原子提交。它们引入了 [catalog](https://iceberg.apache.org/docs/nightly/aws/#catalogs)——跟踪表位置、版本与 schema 历史的元数据服务，例如 [Unity](https://www.databricks.com/product/unity-catalog)、[AWS Glue](https://aws.amazon.com/glue/) 与 [Nessie](https://projectnessie.org/)。这就把松散的文件集合变成了连贯、可变的表。

本文的讨论聚焦于与可观测性最相关的那些特性——在这个场景里事务性保证没那么关键，而且数据基本不可变。虽然各表格式在实现上有差异，但目标是一致的。为了举例方便，我们主要围绕 Apache Iceberg 展开。

![iceberg_catalog.png](https://clickhouse.com/uploads/iceberg_catalog_0dfd758300.png)
_带 catalog 的 Iceberg 表格式_

### Schema 演进

表格式带来的最有价值的能力之一是 [schema 管理与演进](https://iceberg.apache.org/docs/nightly/evolution/)。在可观测性里，遥测结构变化频繁、新属性不断出现，这种灵活性让数据可以演进，而不必重写历史文件、也不必自己维护一套自定义的元数据层来管 schema。没有表格式时，要处理这件事就得让查询引擎（或用户）自己理解 schema 的差异并相应改写查询。表格式把 schema 版本记录在元数据里，因此即使 schema 增长或变化，旧数据依然可查。总结一句：相比「就是一堆 Parquet 文件」，这使可观测性的查询更简单、更可靠。

![partitioning.png](https://clickhouse.com/uploads/partitioning_2c913f9001.png)

### 分区

表可以[按时间](https://iceberg.apache.org/docs/nightly/partitioning/)、按服务或其他维度分区，让引擎只读取相关分区，从而提升查询效率。配合文件级与列级的统计信息等额外元数据，这些格式支持基于元数据的裁剪——引擎可以在真正扫描 Parquet 数据之前就跳过整个分区和文件，同时降低 I/O 与延迟。

### Compaction 与排序

要在 Lakehouse 里**维持快速读取**，取决于两个相关因素：保持[数据有序](https://iceberg.apache.org/docs/latest/spark-ddl/#alter-table-write-ordered-by)，以及尽量减少小文件数量。排序确保相近的值被写在相邻位置，这**改善压缩**，也让文件级与列级统计在过滤时更有效。然而小文件太多会带来可观的元数据与 I/O 开销：每个文件都有自己的 footer，都要被单独打开、读取、纳入计划，延迟上升、扫描效率下降。缺少一致的排序与文件合并，数据就会碎片化，裁剪失去效果，查询被迫读取远超实际所需的数据。

在写入时实现这种有序，原理上很简单，实践中可以很复杂。进来的数据必须先攒批、排序再写出，确保每个 Parquet 文件里的值按分区键（比如时间戳或服务名）对齐。这个过程往往需要借助 Kafka、Flink 或 Spark 之类的外部系统来协调缓冲与排序。

即便文件是有序写出的，随着新数据到达或迟到事件被摄入，这个顺序也会随时间退化。维持局部性需要[周期性 compaction](https://docs.aws.amazon.com/prescriptive-guidance/latest/apache-iceberg-on-aws/best-practices-compaction.html)：把许多小的或乱序的文件合并成更大、有序的文件。compaction 降低元数据开销、合并删除与更新，并维持支撑良好压缩与查询性能的数据局部性。在 Lakehouse 环境中，这通常由 Spark、Athena 之类的外部引擎执行，或在 Databricks 这类托管系统里由持续的后台进程自动处理。

![iceberg_compaction.png](https://clickhouse.com/uploads/iceberg_compaction_4adbb2f602.png)
_用户必须配置 compaction 时的文件数量、文件大小上下限，以及每个文件组的总字节数，以在性能与资源效率之间取得平衡。_

> ClickHouse 原生处理攒批与 compaction。来自边缘 agent 或遥测采集器的小插入会[被自动攒批并排序](https://clickhouse.com/docs/best-practices/selecting-an-insert-strategy)后再写出，确保值共置以获得最佳压缩与高效过滤。随后[后台 merge 进程](https://clickhouse.com/docs/merges)持续把小 data part 合并成更大、有序的文件——对用户完全透明。

### 快照

[快照](https://iceberg.apache.org/spec/?h=snapshots#snapshots)与 time travel 这类特性，使表格式对生产级的可观测性管道很有吸引力。快照捕获数据集的某个时间点版本，在大型分布式写入之上提供一致视图。这支撑了可复现的分析，也支持在摄入任务失败或需要重处理时安全回滚。

### 表格式与对象存储

对象存储是 Lakehouse 可扩展性的底座。虽然理论上这些表可以放在本地 SSD 上，但实践中几乎总是托管在 Amazon S3、Azure Blob Storage 或 Google Cloud Storage 这类系统上——它们提供了事实上的**无限期、低成本保留**。包括 ClickHouse 在内的多数现代查询引擎，都能直接从对象存储原生读取 Parquet 文件以及与之关联的表格式，这使得「开放格式 + 云原生基础设施」的组合格外强大。

文件格式与表格式都能与对象存储良好集成，但这套架构也暴露出若干现实限制——下面就来探讨。

{{< figure src="/images/posts/clickhouse/blog-0614-lakehouses-path-to-low-cost-scalable-no-lockin-observability/01-layers.svg" caption="Lakehouse 的分层堆栈：对象存储之上是 Parquet 文件，再往上是开放表格式与 catalog，最上面才是查询引擎——每一层都在为上一层补语义，而可观测性要的「快速点查」正好落在最吃力的那一层。" >}}

## 把开放表格式用于可观测性的挑战

### 选一套分区策略

使用开放表格式时，选对[分区策略](https://iceberg.apache.org/docs/1.10.0/docs/partitioning/?h=parti)至关重要。分区决定了数据的物理组织方式，也决定了**查询能以多高的效率命中相关子集、实现快速读取**。ClickHouse 同样[支持分区](https://clickhouse.com/docs/partitions)，但它还允许定义[主键](https://clickhouse.com/docs/primary-indexes)，从而在细得多的粒度上做排序与过滤。过度分区会导致小文件爆炸，分区不足则逼出不必要的宽扫描。要缓解这些问题，用户必须用外部进程手工处理，或者采用 Databricks、AWS S3 tables 这类托管方案。当迟到数据使某些分区碎片化、产生小文件时，这个问题尤其突出，之后必须显式 compaction 才能恢复性能。相比之下，多数分析型数据库内置了[merge 进程](https://clickhouse.com/docs/merges)来透明地解决这些问题。

### 元数据的规模增长

元数据规模与快照管理是 Lakehouse 的另一项挑战。Iceberg 这类格式里的每一次写入、schema 变更或 compaction，都会产生新的元数据文件来记录表的状态，包括 manifest、快照与文件清单。在**可观测性这种高摄入环境**里，这些结构可以增长到数百万条目，抬高查询规划延迟与内存占用，并拖低插入性能。为了控制增长，引擎必须定期合并 manifest、过期快照并执行垃圾回收，这需要协调与算力。虽然这些维护任务本身已被充分理解，但它们带来的运维复杂度在规模上必须被计入。

### 并行写入

表格式通过**乐观并发控制**提供了稳健的写入语义，允许多个写入方同时安全地提交到同一张表。每个写入方基于表的最新快照工作，提交由 catalog 原子完成；如果另一个写入方先更新了表，后到者会用新状态重试。这个模型很有吸引力，因为它把数据库式的隔离带到了对象存储，但在**可观测性负载中常见的极高摄入速率**下，对表元数据指针的争用会成为瓶颈，导致反复重试、提交吞吐下降。用户可以靠攒批写入、按分区并行（让每个写入方负责独立分区或桶）以及定期 compact 小文件来缓解。但即便用了这些手段，扩展并发写入仍比传统数据库需要更多的编排与调优——在传统数据库里，这类协调由存储引擎自身透明完成。

### Parquet 可能是限制所在

上面讨论的开放表格式的多数挑战，都能靠合适的工具或托管服务缓解；但面对可观测性，Parquet 文件格式本身存在更根本的问题。

#### 对半结构化数据的支持

其中一些约束源自它作为静态列式存储格式（而非动态数据库引擎）的设计目标。对于结构化的分析数据，它极其高效；但 Parquet 在数据类型与物理布局之间的紧耦合，使类型演进困难，也限制了它相比现代数据库系统所能支持的类型多样性。它对半结构化数据的处理能力有限，而可观测性里的动态数据正需要这一点。

在多数引擎里，处理 Parquet 中的半结构化数据往往要读取并解压整页编码数据，只为拿到一个字段——因为嵌套结构（例如 [struct](https://parquet-writer.readthedocs.io/en/latest/struct_types.html)、[`LIST`](https://github.com/apache/parquet-format/blob/master/LogicalTypes.md#lists)）是用 definition level 与 repetition level 存储的，必须顺序解码才能重建层次。这种处理方式让针对类 JSON 数据的查询又慢又费资源，尤其当你只需要层次深处少数几个属性时。更重要的是，使用 struct 与 `LIST` 要求用户事先知道 schema，并且保证每个字段类型一致。此外，每遇到新字段都必须更新格式的表 schema——在规模上这是一次昂贵的元数据操作。另一种做法是把 JSON [编码为字节数组](https://github.com/apache/parquet-format/blob/master/LogicalTypes.md#json)，但这样查询时必须解码并读取每一个值——在规模上既不可行也慢。

> 最近 Parquet 引入了 [`VARIANT`](https://github.com/apache/parquet-format/blob/master/LogicalTypes.md#variant) 类型，在应对这些挑战上显示出潜力——见下文。

![parquet_vs_clickhouse_json.png](https://clickhouse.com/uploads/parquet_vs_clickhouse_json_dbfb08a45a.png)
_Parquet 的 JSON 与 ClickHouse 的 JSON 对比_

相比之下，ClickHouse 这样的分析型数据库为半结构化数据[提供了更高级的支持](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)：JSON 字段可以在插入时自动展开为按类型划分的列，用户因此可以直接查询单个 key，而不必扫描或解析整个对象——同时保留原生列式存储带来的压缩、索引与过滤收益。

#### 为大扫描而生，而非小读取

Parquet 从根本上是为大规模顺序扫描优化的，而不是点读。它的设计偏向吞吐而非延迟：数据以大而压缩的 page 存放在 row group 内，常常横跨几十甚至几百 MB。哪怕只读一条记录，查询引擎也得先定位正确的 row group、取出对应的 column chunk、再解压整页（包括字典）才能提取所需的值。这些环节带来额外开销，使单记录读取又慢又贵。相比之下，ClickHouse 这类数据库维护内存索引，可以直接定位到包含目标值的那个 block。

这种低效对可观测性负载尤其相关，因为点查在这里很常见。排查某条特定 trace 或日志事件时，分析师往往按 `trace_id`、`span_id` 这类唯一标识查询。这些查找的选择性极高，而 Parquet 的结构根本不是为这种访问模式设计的。

变通方案有一些，但都带着取舍。Elasticsearch 或 KV 存储之类的外部索引能加速查找，却引入了额外基础设施、复杂度与一致性风险。按高基数键分区能提高选择性，但会产生大量小文件、降低压缩效率。[Bloom filter](https://parquet.apache.org/docs/file-format/bloomfilter/)能缩小搜索范围，但仍然意味着要读取并解压整页。总结一下：**高延迟的点读，是把 Lakehouse 用于可观测性的一项限制**。

#### 元数据开销

Parquet 的一大挑战是元数据开销与 row group 大小的管理。每个文件的 footer 里存着每一列、每个 row group 的 schema、编码、压缩与统计信息。当数据集变宽，或使用许多小 row group 时，这些元数据可能膨胀到每个文件几十 MB。由于访问数据前必须先读取并解析 footer，庞大的元数据会直接拖慢查询规划、抬高延迟。在宽表或细粒度分区的数据集上，尤其是在对象存储上并行扫描许多文件时，引擎花在元数据上的时间可能超过读数据的时间。

选对 row group 大小是性能平衡的关键。更小的组提供更细的统计，带来更好的数据跳过与并行度，但每个组都增加元数据、撑大 footer，拖慢规划。更大的组减少元数据、提升扫描效率，却牺牲裁剪能力、降低并行度，并在解压宽数据时抬高内存占用。最优大小取决于负载与数据，很少显而易见。

这类优化是底层的，且往往极其费时才能做对。它们远超多数可观测性团队的兴趣与职责范围——他们通常只想要一个「能正常工作」的存储引擎。

#### 为对象存储做优化

尽管 Parquet 在本地或分布式文件系统上表现极其出色，但直接用在 S3 这类对象存储上时，它的设计暴露出弱点。该格式由元数据驱动的结构要求一串读取：(1) footer 以发现 schema 与 row group，然后是相关的 (2) page group 元数据、(3) page 与 (4) column 元数据，最后才是数据页本身。

![parquet_object_storage.png](https://clickhouse.com/uploads/parquet_object_storage_4c261ae077.png)

每一步都会转化为多次网络往返请求；而 S3 请求延迟相对较高，于是一个很小的查询在任何数据处理开始之前就可能触发几十次串行的 HTTP range 请求。这种「请求放大」效应使 Parquet 在对象存储上天生「话多」。情况还因庞大的元数据块而加剧：详尽的统计与 page 索引能改善裁剪，却让查询规划阶段必须下载并解析的非数据字节变多。ClickHouse 这类引擎会通过异步 I/O、激进预取与元数据缓存来缓解，但为了给可观测性提供**快速读取**，对象存储高延迟、高吞吐的特性仍然留下底层挑战。

## 创新正在解决问题

上面描述的许多挑战看起来复杂、难管理，但业界的推进速度令人鼓舞。

### 表格式层面的创新

最值得注意的进展之一在 compaction 与 clustering。现代引擎正越来越多地自动化这些任务，去掉过去需要专职 Spark 作业的大量手工开销。Databricks 提出的 liquid clustering 尤其有前景，如今也在影响更广泛的生态发展。它不做昂贵的整表重写，而是在后台增量地重新聚簇数据，在保持排序的同时把写放大降到最低。这让数据持续保持良好组织与压缩效率，无需不断人工干预，也确保近期写入对查询依然保持性能。

按设计，Iceberg 里没有 ClickHouse 用于更细粒度裁剪的那种稀疏主索引或倒排索引的原生支持。一些专有实现通过增加外部或辅助索引层来填补这个空白、加速其他访问模式，但这些是厂商私有的，并非开源标准。最近也出现了旨在解决这一问题的[开源项目](https://github.com/indextables/indextables_spark)。

### Parquet 的改进与更多

在文件格式层面，Parquet 也在演进以更好地处理半结构化数据。[`VARIANT` 类型](https://github.com/apache/parquet-format/blob/master/VariantEncoding.md)的引入允许单列在统一结构中存放灵活、嵌套的值——对象、数组或标量。这让表示 JSON 这类 schema 会演进、字段可选、同一字段名类型还可能不一致的半结构化数据变得更容易。该格式会记录结构元数据，使引擎能直接导航到记录的相关部分，而不必完整解码每个嵌套元素。字段与取值分开编码，分别存入元数据列与值列，前者使用字典编码——这对「JSON 字段在事件间往往高度重复」的场景很有利。该类型还引入了新的更细粒度类型，以及 shredding 的概念：把嵌套或重复字段物化成独立列以提升查询性能——这与 ClickHouse JSON 类型让半结构化数据里的单个 key 获得高效列式访问的做法类似。虽然采用尚早，但这一特性有望减少不必要的页读取，并提升那些过去在 Parquet 中难以过滤的稀疏半结构化数据的查询效率。

![variant_parquet.png](https://clickhouse.com/uploads/variant_parquet_7060ac36b4.png)

_`VARIANT` 类型使用两级字典编码：字段名作为元数据被字典编码。这优化了字段名相同的对象的存储。原图作者：Andrew Lamb - [https://andrew.nerdnetworks.org/speaking/](https://andrew.nerdnetworks.org/speaking/)_

不过，这些改进并不能解决 Parquet 的一些固有局限。除了为本地文件系统上的大规模顺序扫描（而非细粒度点读或 S3 这类高延迟对象存储）做优化之外，它还缺少 ClickHouse 这类数据库内置的许多优化——那些优化的目标正是减少和最小化 S3 请求——也缺少把列独立存储以实现快速读取的手段，例如 ClickHouse 的 wide part。

对于把实时查找与宽范围分析扫描混在一起的负载（可观测性正是如此），Parquet 的 row group 结构与元数据模型会变成瓶颈。

因此，业界开始探索在继承 Parquet 优点的同时解决其弱点的新文件格式。新兴的替代方案包括 **[Vortex](https://github.com/vortex-data/vortex)**、**[FastLanes](https://github.com/cwida/FastLanes)**、**[BtrBlocks](https://www.cs.cit.tum.de/fileadmin/w00cfj/dis/papers/btrblocks.pdf)** 与 **[Lance](https://lancedb.github.io/lance/)**——它们各自重新思考了数据如何存储、压缩与访问的某些方面。其中 **Lance** 的势头尤其强劲。

![formats_stars.png](https://clickhouse.com/uploads/formats_stars_90693c58c9.png)

[Lance 采用了不同的方式](https://blog.lancedb.com/lance-v2/)来处理布局与访问：它不依赖固定大小的 row group，而是把数据存入独立 flush 的 fragment，既能高效扫描、也能做细粒度随机读——实际上取消了 row group 这个概念。每一列都可以独立 flush 页，因此更新或追加频繁的列不再需要与数据集其余部分保持对齐。大小还可以与底层存储介质对齐，以优化 range 请求。这种设计改善了并发性（转而依靠 pipeline 并行），让读取小数据子集时不必解压大块连续区域，同时也免去了「必须理解 group 与元数据大小、并知道如何为效率调优」的负担。

![lance_format.png](https://clickhouse.com/uploads/lance_format_e096e66db5.png)
_图片来源：LanceDB。原始图片来自 https://blog.lancedb.com/lance-v2_

> 💡 **译注**：Parquet 的 row group 是「写入时定死、读取时按组并行」的粗粒度单位，一旦某个字段写得稀疏或更新频繁，整组都要为它陪绑。Lance 把 flush 单位下沉到列甚至页，本质上是把「局部性」从写入侧承诺改成了读取侧按需选择——代价是失去 row group 带来的整组顺序读优化，换来点查与增量更新的空间。

Lance 还用基于插件的架构取代了 Parquet 那套刚性编码系统：编码与统计被定义为扩展——数据只是字节，由插件编解码。这样添加新的压缩方案或索引策略就变得轻而易举，无需修改文件读取器或格式规范——只要写一个新的 (en/de)coder。字典、skip table 之类的元数据也可以存在列级或页级——前者对点查往往更合适。

![lance_metadata.png](https://clickhouse.com/uploads/lance_metadata_98ff0b58be.png)
_图片来源：LanceDB。原始图片来自 https://blog.lancedb.com/lance-v2_

Lance 最终未必会成为可观测性所用的格式，但它与其他新兴方案一起提出了若干有前景的想法。这些格式都还处在生命周期早期，也都还没有在生产级可观测性管道的完整规模与复杂度上经受过检验。关键在于确保查询引擎保持开放、与格式无关，让存储层的创新能独立推进，并让最好的格式凭技术优势胜出。

## ClickHouse 与开放表格式

我们相信开放表格式最终会成为[开放、低成本可观测性架构](/blog/breaking-free-from-rising-observability-costs-with-open-cost-efficient-architectures)的核心组件，为海量遥测数据提供长期存储。ClickHouse 在支持这一转变上处于独特位置。作为一个已在可观测性数据存储与查询上得到规模验证的数据库，它同时具备快速摄入、高效压缩、低延迟分析这些性能特征，天然适合与开放表格式集成。

ClickHouse 多年来一直支持查询 Parquet 文件，并通过持续[改进 Parquet reader](https://clickhouse.com/blog/clickhouse-release-25-08) [保持性能领先](http://bit.ly/3WETHVh)。近期的更新引入了 row group 内部的跨列并行化，允许同一 row group 中的不同列被并发读取。这一方式充分利用现代多核系统，显著提升宽表吞吐。新 reader 还会合并 I/O 请求，把相邻的小读取拼成更大、更高效的操作。这在高延迟对象存储上尤其有效：ClickHouse 可以预先登记预期的字节范围，发出更少、更大的读请求，从而最大化顺序吞吐。

![clickbench_parquet.png](https://clickhouse.com/uploads/clickbench_parquet_6b2b16f998.png)

_Clickbench 是一个独立基准，用于评估分析型数据库在测试数据集上的性能。这里我们只展示纯 Parquet 场景下的性能。_

除了 Parquet 本身，ClickHouse 也扩展了与表 catalog 及开放表格式的集成。它现在可以查询由 AWS Glue、Unity Catalog、LakeKeeper 与 Nessie 等 catalog 管理的数据，并把它们直接暴露为普通的 ClickHouse 数据库与表。

```sql
CREATE DATABASE unity
ENGINE = DataLakeCatalog('https://<workspace-id>.cloud.databricks.com/api/2.1/unity-catalog/iceberg')
SETTINGS catalog_type = 'rest', catalog_credential = '<client-id>:<client-secret>', warehouse = 'workspace',
oauth_server_uri = 'https://<workspace-id>.cloud.databricks.com/oidc/v1/token', auth_scope = 'all-apis,sql'
```

通过把 Iceberg 与 Delta Lake 表暴露成 ClickHouse 里的「又一张普通表」，现有的 ClickHouse 可观测性工具链（例如 ClickStack）无需改动即可工作。

近期版本还为 Iceberg 与 Delta Lake 引入了写入支持，功能覆盖持续扩大，包括基于统计与分区的裁剪、并发读、time travel 与删除操作。这让 ClickHouse 既能作为查询引擎、也能作为开放表格式的写入方，把数据库级性能带给存储在开放、可互操作格式中的数据。

在真实的可观测性部署中，一些用户采用了 dual-write 架构：可观测性数据同时写入 ClickHouse 的 MergeTree 表用于热数据实时分析，以及写入开放表格式用于长期冷数据保留。

![clickhouse_lakes.png](https://clickhouse.com/uploads/clickhouse_lakes_02023f8174.png)

MergeTree 引擎兼具 Lakehouse 与开放表格式的许多优势，同时在可观测性场景中解决并简化了它们的挑战。它把**自动后台 merge**（维持数据局部性）、**稀疏索引实现快速读取**、**写入时确定 schema 并支持 JSON**，以及生命周期管理统一在同一个系统里。用户因此不必再管理 compaction、元数据或文件优化。它的列式结构提供**出色的压缩**，**对 S3 的原生支持**带来**低成本的长期保留**；同时，内建的插入与读取隔离确保高吞吐摄入不影响查询性能。

与此同时，开放表格式提供了对象存储的持久性与成本优势。这种 dual-write 模式被 Netflix 等组织采用，仍然流行，但引入了低效——数据必须写两遍并分别管理。

> 原文此处嵌入了一段 YouTube 视频：[https://www.youtube.com/watch?v=64TFG_Qt5r4](https://www.youtube.com/watch?v=64TFG_Qt5r4)

展望未来，ClickHouse 的愿景是让开放表格式与数据库表收敛成单一、统一的模型。在那个未来里，以开放格式存储的表会像其他任何 ClickHouse 表一样工作，享受 materialized view 之类的特性——用户在用 ClickHouse 存储可观测性数据时大量依赖这些特性。

用户将同时获得开放数据格式的互操作性与数据库引擎的性能与可管理性。这代表着数据库世界与 Lakehouse 世界的融合——存储格式成为实现细节，ClickHouse 在底下透明地管理性能与布局。对于大规模可观测性负载，这个模型承诺了两者的最佳组合：开放、低成本的存储，加上 ClickHouse [已被证明的能力](https://clickhouse.com/user-stories)——在 PB 级规模上提供实时分析。

## 结论

总的来说，开放表格式代表了可观测性数据存储与访问方式上一次令人兴奋的演进——开放、可扩展，并且在查询引擎之间日益可互操作。尽管在性能、元数据管理与运维简洁性上仍有挑战，文件格式、表标准与查询引擎三个层面的创新都在快速推进。随着这些生态成熟，ClickHouse 这样的数据库处于有利位置，可以在对象存储的原始可扩展性与可观测性所要求的低延迟性能之间架起桥梁。数据库与开放表格式的融合最终会给用户两边的好处：湖的开放与成本效率，加上专用分析引擎的速度、可靠性与简洁。

> 近期 Lakehouse 与可观测性领域最值得注意的进展之一，是 [Cloudflare 宣布支持用 SQL 查询 R2 对象存储上的数据](https://blog.cloudflare.com/cloudflare-data-platform/)。Cloudflare 计划将其扩展到与 Logpush 集成，让用户可以在其平台内原生地转换、存储与查询日志。

## 总结

- **Lakehouse 的可观测性适用性要分层看**：Parquet 的列式压缩与统计裁剪对「大范围扫描 + 聚合」非常合适；Iceberg / Delta Lake 补上的快照、schema 演进与 catalog 让数据可长期演进。这一半是成立的。
- **不成立的是「点查」那一半**。按 `trace_id`、`span_id` 的定位查询选择性极高，Parquet 却必须定位 row group、取 column chunk、解压整页（含字典）才能拿到一条记录；外部索引、Bloom filter 都只是缓解。
- **规模化的运维成本是隐形账单**：小文件与 manifest 随每次写入、schema 变更、compaction 增长，可能达到数百万条目；乐观并发控制在极高摄入速率下会在元数据指针上产生争用与重试。这些在传统数据库里由引擎透明处理。
- **Parquet 在对象存储上「话多」**：footer → page group → page → column 元数据这一串读取会转化成多次串行 HTTP range 请求，小查询也能触发几十次往返，元数据越大越吃亏。
- **新进展值得跟踪但别急着押注**：`VARIANT` 类型与 shredding 缓解半结构化数据的痛点，liquid clustering 免去整表重写，Lance 取消 row group、改列级 flush 与插件式编码——但都还没在生产级可观测性管道的完整规模上验证过。
- **当下的务实选择是分工而非替代**：热路径交给 MergeTree（自动 merge、稀疏索引、写入时确定 schema + JSON、S3 生命周期），冷路径交给开放表格式；dual-write 能跑通，但要接受写两遍与分别管理的成本。真正的目标形态是二者收敛成同一个表模型。
