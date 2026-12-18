# ClickHouse 与 Parquet：快速 Lakehouse 分析的基础

> 原文标题：ClickHouse and Parquet: A foundation for fast Lakehouse analytics
> 原文链接：https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics
> 发布日期：2025-05-07

---

## 核心要点

- ClickHouse 为 Parquet 做了**三年多**的针对性优化，可以直接查询 Parquet 文件、无需先导入，目标是把 ClickHouse 做成全球查询 Parquet 最快的引擎。
- 当前 Parquet reader 走 Arrow 库解析再拷贝进 ClickHouse 内存格式，新的原生 reader（v3，PR #78380）将彻底去掉 Arrow 层，并加入字典过滤与 page 级 min/max 过滤。
- 查询性能由两个因素决定：**并行度**（四层：预取线程、解析线程、文件流、处理 lane）与 **I/O 削减**（列裁剪、编码压缩、谓词下推、Bloom filter）。
- 基准测试里，直接查 Parquet 跑完 43 条 ClickBench 查询冷跑合计 **56 秒**、处理 468 GiB；同条件原生 MergeTree 是 **28 秒 / 113 GiB**。
- 对比之下，Native、Arrow、CSV、JSONEachRow 等格式同一负载需要 **9–27 分钟**，比 Parquet 慢 10–30 倍。
- 关键结论：ClickHouse 直接查 Parquet 比许多流行系统查自己原生格式还快；它不是「准备迎接 Lakehouse」，而是已经在里面了。

## 导读

这篇文章回答一个很具体的问题：ClickHouse 直接查 Parquet 文件，到底有多快、为什么快、下一步还能快多少。作者从 Parquet 的物理文件结构（row group → column chunk → data page）讲起，拆解了 ClickHouse 如何在这三层上分别做并行，以及如何靠 min/max 统计和 Bloom filter 跳过不需要读的数据。随后用同一台 32 核机器、同一份 1 亿行数据集，把 Parquet 与 MergeTree 及另外 7 种格式做横向基准。读完你能拿到两件事：一套可复用的调参心智模型（`max_threads` / `max_parsing_threads` / 文件数三者的关系），以及对当前能力边界与路线图的清楚判断。

---

> **TL;DR**
>
> ClickHouse 天生就擅长跑 Parquet——它是 Iceberg、Delta Lake 这类开放表格式背后的存储格式，而 ClickHouse 已经为它优化多年。
>
> **本文带你深入查询引擎内部**，看它如何直接查询 Parquet 文件（无需导入），速度甚至超过许多系统查询自己的原生格式，以及接下来还有什么会让它更快。
>
> 这是「ClickHouse 如何自底向上支撑快速 Lakehouse 分析」系列的第一篇。
>
> **剧透：ClickHouse 不是在为 Lakehouse 做准备，它已经在里面了。**

## 一个既属偶然、也属设计使然的 Lakehouse 就绪引擎

有时候，未来会追上你早已在做的事。

ClickHouse 并不是为 [Lakehouse](https://en.wiktionary.org/wiki/data_lakehouse) 而构建的（Iceberg 与 Delta Lake 格式诞生时，ClickHouse 已经是一个成熟的 DBMS），但它恰好非常契合。凭借对 Parquet 的一流支持和直接查询文件的能力，它长期以来就原生支持许多 Lakehouse 风格的模式。

ClickHouse 的[查询引擎](https://clickhouse.com/docs/academic_overview#4-query-processing-layer)一直把「查询任意格式的数据（包括 Parquet）、访问任意位置的数据（包括对象存储）」视作核心能力。无论是加载数据，还是在没有导入的情况下直接查询，事情本来就是这样运作的。

今天的 Lakehouse 架构，只是给 ClickHouse 多年来一直在做的事起了个名字：随处运行、查询一切、从任何地方访问数据。

**随处运行**：这个引擎可以[以](https://www.youtube.com/watch?v=EOXEW_-r10A)本地部署、云上、单机或进程内模式运行：

![Blog-FormatsReads.001.png](https://clickhouse.com/uploads/Blog_Formats_Reads_001_cca890442c.png)

**查询一切**：虽然它为原生的 [MergeTree 表](https://clickhouse.com/docs/parts)做了优化，ClickHouse 也能直接查询外部格式，无需先导入。大多数数据库要求你先把 Parquet 这类文件加载成它们自己的原生格式，然后才能查询。ClickHouse 可以完全跳过这一步；ClickHouse 查询引擎开箱即可直接查询[超过 70 种文件格式](https://sql.clickhouse.com/?query=U0VMRUNUICogCkZST00gc3lzdGVtLmZvcm1hdHMKV0hFUkUgaXNfaW5wdXQKT1JERVIgQlkgbmFtZTs&chart=eyJ0eXBlIjoibGluZSIsImNvbmZpZyI6eyJ4YXhpcyI6InllYXIiLCJ5YXhpcyI6Ijk5dGhfYXZnX3RlbXAiLCJzZXJpZXMiOiJjb3VudHJ5IiwidGl0bGUiOiJUZW1wZXJhdHVyZSBieSBjb3VudHJ5IGFuZCB5ZWFyIn19&run_query=true&tab=results)，没有限制。你获得完整的 SQL 支持，包括 join、窗口函数，以及[160 多个聚合函数](https://sql.clickhouse.com/?query=U0VMRUNUICogCkZST00gc3lzdGVtLmZ1bmN0aW9ucwpXSEVSRSBpc19hZ2dyZWdhdGUKQU5EIGVtcHR5KGFsaWFzX3RvKQpPUkRFUiBCWSBuYW1l&chart=eyJ0eXBlIjoibGluZSIsImNvbmZpZyI6eyJ4YXhpcyI6InllYXIiLCJ5YXhpcyI6Ijk5dGhfYXZnX3RlbXAiLCJzZXJpZXMiOiJjb3VudHJ5IiwidGl0bGUiOiJUZW1wZXJhdHVyZSBieSBjb3VudHJ5IGFuZCB5ZWFyIn19&run_query=true&tab=results)，**全都不必先导入数据**。支持的格式包括 Parquet、JSON、CSV、Arrow 等许多种：

![Blog-FormatsReads.002.png](https://clickhouse.com/uploads/Blog_Formats_Reads_002_48fd39f633.png)

**从任何地方访问数据**：凭借 [80 多个内置集成](https://sql.clickhouse.com/?query=V0lUSCBib3RoIEFTICgKICAgICAgICBTRUxFQ1QgbmFtZSwgJ1RhYmxlIGZ1bmN0aW9uJyBhcyBjYXRlZ29yeQogICAgICAgIEZST00gc3lzdGVtLnRhYmxlX2Z1bmN0aW9ucyAKICAgIFVOSU9OIEFMTAogICAgICAgIFNFTEVDVCBuYW1lLCAnVGFibGUgZW5naW5lJyBhcyBjYXRlZ29yeQogICAgICAgIEZST00gc3lzdGVtLnRhYmxlX2VuZ2luZXMKKQpTRUxFQ1QgKiAKRlJPTSBib3RoCldIRVJFIAogICAgTk9UIG5hbWUgaWxpa2UgJyVtZXJnZVRyZWUlJyBBTkQKICAgIE5PVCBuYW1lIGlsaWtlICcldmlldyUnIEFORAogICAgTk9UIG5hbWUgaWxpa2UgJyV2YWx1ZXMlJyBBTkQKICAgIE5PVCBuYW1lIGlsaWtlICclemVyb3MlJyBBTkQKICAgIE5PVCBuYW1lIGlsaWtlICclY29zbiUnIEFORAogICAgTk9UIG5hbWUgaWxpa2UgJyVjb3NuJScgQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJWJ1ZmZlciUnIEFORAogICAgTk9UIG5hbWUgaWxpa2UgJyVyZXBsaWNhJScgQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJWRpc3RyaWJ1dGVkJScgQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJWpzb24lJyBBTkQKICAgIE5PVCBuYW1lIGlsaWtlICclcmFuZG9tJScgQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJW1lcmdlJSdBTkQKICAgIE5PVCBuYW1lIGlsaWtlICclbnVsbCUnQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJW51bWJlcnMlJ0FORAogICAgTk9UIG5hbWUgaWxpa2UgJyVvc3MlJ0FORAogICAgTk9UIG5hbWUgSU4gWydjbHVzdGVyJywgJ2Zvcm1hdCcsICdpbnB1dCcsICdKb2luJywgJ0tlZXBlck1hcCcsICdMb2cnLCAnTWVtb3J5JywgJ1NldCcsICdTdHJpcGVMb2cnLCAnVGlueUxvZyddICAgIApPUkRFUiBCWSBsb3dlcihuYW1lKQ&chart=eyJ0eXBlIjoibGluZSIsImNvbmZpZyI6eyJ4YXhpcyI6InllYXIiLCJ5YXhpcyI6Ijk5dGhfYXZnX3RlbXAiLCJzZXJpZXMiOiJjb3VudHJ5IiwidGl0bGUiOiJUZW1wZXJhdHVyZSBieSBjb3VudHJ5IGFuZCB5ZWFyIn19&run_query=true&tab=results)，该引擎能无缝连接外部系统与存储平台，包括 S3/GCP/Azure 对象存储。

这些特性让 ClickHouse 非常适合[数据湖](https://en.wiktionary.org/wiki/data_lake#English)：你可以查询 [Apache Iceberg](https://iceberg.apache.org/) 这类开放表格式，它们[主要](https://iceberg.apache.org/spec/?h=parquet#parquet)把数据存放在 **Parquet 文件**里，通常位于 S3、GCS 之类的对象存储上：

![Blog-FormatsReads.003.png](https://clickhouse.com/uploads/Blog_Formats_Reads_003_4c59b4fa2d.png)

而得益于灵活的运行模式，ClickHouse 查询引擎可以部署在你的 Lakehouse 所在的任何地方：靠近对象存储、在多租户 SaaS 环境内部、嵌入 Python 工作流以在 notebook 中用 pandas dataframe 做交互式分析，甚至作为 AWS Lambda 这类环境中的无状态 worker。

## 引擎内部：ClickHouse 如何查询 Parquet

我们仔细看看 ClickHouse 如何处理 Lakehouse 最重要的构件之一：[Parquet](https://parquet.apache.org/)。

* 今天 ClickHouse 引擎直接查询 Parquet 文件的效率如何？
* 出于好奇，它的性能与原生 MergeTree 表相比如何？
* 在 ClickHouse 支持的 70 多种格式里，还有更快的外部格式吗？
* 接下来还有什么会让它更好？

本文回答以上全部问题，并开启一个新的博客系列：ClickHouse 作为一个快速、灵活的 Lakehouse 引擎。我们从支撑 Iceberg 与 [Delta Lake](https://delta.io/) 这类开放表格式的 **Parquet 数据层**开始。

我们先考察当前 Parquet reader 如何工作、它为什么快。然后，我们会在真实分析查询上对它做基准测试，既呈现当前能力，也指出即将到来的改进。

如引言所述，ClickHouse 查询引擎支持直接查询 70 多种文件格式（包括 Parquet），无需导入。[格式专用的 reader](https://github.com/ClickHouse/ClickHouse/tree/775b7d30c814bf9f28614b472d4ae8c10b39fa92/src/Processors/Formats/Impl) 以插件方式接入引擎，如下图所示：

![Blog-FormatsReads.004.png](https://clickhouse.com/uploads/Blog_Formats_Reads_004_0fc84417b9.png)

查询①外部文件时，格式专用的 reader 读取并解析数据，②把它转换成 ClickHouse 的内存格式，交给查询引擎，引擎③处理成④最终结果。

![直接查询 Parquet 的四个步骤：reader 读文件并解析，转成内存格式后以 block 流式交给引擎，引擎完成过滤、聚合、排序后输出。](/images/posts/clickhouse/blog-0216-clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics/01-flow.svg)

在本节余下部分，我们聚焦 Parquet reader。它与 ClickHouse 查询引擎结合，正是直接查询 Parquet 文件高性能的关键组件。

### Parquet reader 今天如何工作，以及接下来做什么

有趣的细节：虽然 MergeTree 仍是原生的数据存储格式，ClickHouse 已经为 Parquet 积极调优了三年多。这一切都服务于我们的目标——让 ClickHouse 成为全球大规模查询 Parquet 最快的引擎。

[当前的 Parquet reader](https://github.com/ClickHouse/ClickHouse/blob/775b7d30c814bf9f28614b472d4ae8c10b39fa92/src/Processors/Formats/Impl/ParquetBlockInputFormat.h#L14) 使用 [Arrow 库](https://github.com/apache/arrow/tree/main/cpp)把文件解析成 [Arrow](https://arrow.apache.org/) 格式，然后[把](https://github.com/ClickHouse/ClickHouse/blob/775b7d30c814bf9f28614b472d4ae8c10b39fa92/src/Processors/Formats/Impl/ArrowColumnToCHColumn.cpp)数据拷贝进 ClickHouse 原生的内存格式以供执行。接下来几节我们探讨这个 reader 的能力。

一个新的原生 Parquet reader 已经[在做了](https://github.com/ClickHouse/ClickHouse/pull/78380)，目标是彻底去掉 Arrow 层，把文件直接读进 ClickHouse 原生的内存格式。它还带来更好的并行度与 I/O 效率。这个项目的名字很贴切地叫 **Yet Another Parquet Reader**，因为，嗯，它确实是。这是 ClickHouse 的第三个原生 Parquet reader 实现。第一个（`input_format_parquet_use_native_reader`）开了头但从未完成。第二个（v2）走到了[一个 pull request](https://github.com/ClickHouse/ClickHouse/pull/70611)，但在进入生产前停滞了。而现在，[v3](https://github.com/ClickHouse/ClickHouse/pull/78380) 正在进行中。

> 我们本可以等新 reader 完成后再发这篇文章，但对当前 reader 做基准测试能给我们一个很好的基线。在后续文章中，我们会说明新 reader 如何提升性能与效率。

ClickHouse 中 Parquet 文件的查询性能主要由两个因素决定：

1. **并行度**：ClickHouse 能并行读取和处理的文件越多、文件内互不重叠的区间越多，吞吐越高，查询完成越快。

2. **I/O 削减程度**：做的无用功（例如扫描和处理无关数据）越少，查询完成越快。

接下来两节中，我们会拆解查询引擎与当前 Parquet reader 如何协同实现并行与 I/O 削减，并指出原生 reader 即将带来的改进。我们也会介绍那些能影响这些行为、用于性能调优的设置项。

### 并行度：引擎如何扩展

在解释 ClickHouse 目前在查询 Parquet 文件时如何实现并行之前，我们需要先简要看一下 Parquet 文件的物理磁盘结构。Parquet 组织数据的方式，从根本上决定了数据能被多高效地切分成独立的工作单元，从而决定了查询执行时能施加多少并行。

下图展示了来自一个 Web 分析数据集（后续基准测试会用到）的数据，以 Parquet 文件存储时在磁盘上的[组织方式](https://parquet.apache.org/docs/file-format/)（简化视图）：

![Blog-FormatsReads.005.png](https://clickhouse.com/uploads/Blog_Formats_Reads_005_3fd2648fb1.png)

在 Parquet 中，我们的[测试数据集](https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics#benchmark-setup-hardware-dataset-and-software)逻辑上由行与列组成，实际存储在一个或多个**文件**里。每个文件按如下层级组织数据：

① **Row group**：存储的数据被划分为一个或多个水平分区，称为 row group。默认情况下，用 ClickHouse 写 Parquet 文件时，每个 row group 包含[100 万行](https://clickhouse.com/docs/operations/settings/formats#output_format_parquet_row_group_size)或[约 500 MB 数据](https://clickhouse.com/docs/operations/settings/formats#output_format_parquet_row_group_size_bytes)（压缩前）。

② **Column chunk**：每个 row group 又被垂直划分成 column chunk，数据集的每一列对应一个。每个 chunk 存储该列在 row group 中所有行上的值。

③ **Data page**：在每个 column chunk 内部，实际的值存在 data page 里。默认情况下，ClickHouse 写出的 data page 是 [1 MB](https://clickhouse.com/docs/operations/settings/formats#output_format_parquet_data_page_size)（压缩前）。一个 page 存储固定或可变数量的、经过[编码](https://parquet.apache.org/docs/file-format/data-pages/encodings/)和[压缩](https://parquet.apache.org/docs/file-format/data-pages/compression/)的值，取决于列的数据类型与所用的编码方案。

注意：为便于阅读，上图展示的 row group 只含六行，data page 每列只含三个值。

数据布局清楚了，我们现在可以看 ClickHouse 查询引擎与当前 Parquet reader 如何把数据处理并行到可用的 CPU 核上，从而最大化查询性能。

ClickHouse 不只是随处运行、查询一切，它还**几乎把一切都并行了**，查询 Parquet 时尤其如此。下图展示了查询执行期间，Parquet reader 与 ClickHouse 查询引擎内部不同层次的并行如何叠加：

![Blog-FormatsReads.006.png](https://clickhouse.com/uploads/Blog_Formats_Reads_006_91953859fe.png)

① **并行预取线程**：在一个 Parquet 文件内，Parquet 文件 reader 并行读取多个 row group（*文件内、row group 之间并行*）。默认情况下，row group 预取是[启用](https://clickhouse.com/docs/operations/settings/formats#input_format_parquet_enable_row_group_prefetch)的，使用四个并行预取线程（由 [max_download_threads](https://clickhouse.com/docs/operations/settings/settings#max_download_threads) 设置控制），并且在解析达到最大并行度（见下文）时、或解析本来就会停顿时（例如数据必须先通过网络连接加载）触发。

② **并行解析线程**：解析线程并行地从同一文件的多个 row group 读取并解析数据（*文件内、row group 之间并行*）。如果预取活跃，它们从预取缓冲区读；否则直接从文件读。解析线程数（跨所有文件流，见下文）由 [max_parsing_threads](https://clickhouse.com/docs/operations/settings/settings#max_parsing_threads) 设置控制，默认等于可用 CPU 核数。

③ **并行文件流**：不同的 Parquet 文件被并发处理，每个都有自己的并行预取线程与解析线程，以最大化跨文件的吞吐（*文件之间并行*）。文件流的数量在查询编译期间动态确定（见下文）。

④ **并行处理 lane**：当数据以 block 为单位、以流式方式从 Parquet reader 组件传给查询引擎时，过滤、聚合、排序在相互独立的 [lane](https://clickhouse.com/docs/optimize/query-parallelism#distributing-work-across-processing-lanes) 上并发进行，以获得最大并发度（算子间与算子内并行）。并行处理 lane 的数量由 [max_threads](https://clickhouse.com/docs/operations/settings/settings#max_threads) 设置决定，默认等于 ClickHouse 查询引擎可用的 CPU 核数。

无论你查的是许多小文件还是一个单个大文件，ClickHouse 都会自动平衡 Parquet 文件的处理，使查询执行保持高效。为做到这一点，用于选择 Parquet 文件的文件路径模式（例如用 [file 表函数](https://clickhouse.com/docs/sql-reference/table-functions/file)时）会在查询编译期间解析，匹配到的文件数（`num_files`）直接影响物理查询计划：

* 许多小文件会以「每个文件一个线程」的方式、跨多个文件流解析。
* 一个单个大文件会以「多个线程在单个流上并行」的方式解析。

相关计算遵循简单规则：

* 并行文件流数量 [=](https://github.com/ClickHouse/ClickHouse/blob/d66f2f168249888d7672045389350493a05a98fe/src/Storages/StorageFile.cpp#L1677-L1686) `min(max_threads, num_files)`

* 可用的并行解析线程数（`max_parsing_threads`）随后按[这个](https://github.com/ClickHouse/ClickHouse/blob/d66f2f168249888d7672045389350493a05a98fe/src/Storages/StorageFile.cpp#L1442)公式在文件流之间均摊：`max(max_parsing_threads / num_files, 1)`
这里 `/` 表示整数除法（向下取整），`max()` 保证每个文件至少分到一个解析线程。

我们简单看三个例子，了解文件流与解析线程的平衡在实践中如何工作。

![Parquet 查询的四层并行：预取线程、解析线程、文件流、处理 lane，每一层由不同设置项控制，默认都对齐 CPU 核数。](/images/posts/clickhouse/blog-0216-clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics/02-layers.svg)

### 并行度实践：三个例子

下面我们用 [EXPLAIN](https://clickhouse.com/docs/sql-reference/statements/explain#explain-pipeline) 子句检查[物理算子计划](https://clickhouse.com/docs/academic_overview#4-2-multi-core-parallelization)——也叫「查询 pipeline」——对 [ClickBench 第 11 号查询](https://github.com/ClickHouse/ClickBench/blob/f1178a21fbfdf3b2f9c71e7ed1602bb171d0cb2a/clickhouse/queries.sql#L11)的三次不同运行，数据是以 Parquet 文件存储的 Web 分析数据集（后续基准测试会用到）。这条查询对数据做过滤、聚合、排序，然后应用 LIMIT。使用 `graph` 选项时，ClickHouse 以 [DOT](https://en.wikipedia.org/wiki/DOT_(graph_description_language)) 格式输出计划，可用 [Graphviz](https://en.wikipedia.org/wiki/Graphviz) 渲染成 PDF。

#### 例 1：一个 Parquet 文件，4 核

作为第一个例子，**我们把 max_threads 与 max_parsing_threads 都设为 4**（模拟一台 4 核机器，并让计划保持可读），并使用**恰好匹配一个 Parquet 文件**的路径模式：

```bash
clickhouse local --query "
EXPLAIN Pipeline graph = 1, compact = 0
SELECT MobilePhoneModel, COUNT(DISTINCT UserID) AS u
FROM file('./output/Parquet/100000000/1000000/sorted/zstd/chunk_00.parquet')
WHERE MobilePhoneModel <> ''
GROUP BY MobilePhoneModel
ORDER BY u DESC LIMIT 10
SETTINGS max_threads = 4, max_parsing_threads = 4;
" | dot -Tpdf > pipeline.pdf
```

![Blog-FormatsReads.007.png](https://clickhouse.com/uploads/Blog_Formats_Reads_007_e7a34f6398.png)

可以看到，查询引擎用了一个文件流（依据 `min(max_threads = 4, num_files = 1)` 公式），以及 4 个并行处理 lane（`max_threads = 4`），来在一个 Parquet 文件的数据上运行查询。

上图从左向右流动。一个 `Resize` 算子把解析出来的文件数据均匀分发到四个处理 lane，在那里做过滤与[部分聚合](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#-multi-core-parallelization)。第二个 `Resize` 重新平衡各流，以维持 CPU 使用率均衡——当不同数据区间的谓词选择率不同时这一点至关重要，否则可能压垮某些 lane 而让另一些空转。这种动态再分配让跑得快的 lane 去帮跑得慢的，从而提升整体性能。排序分[三个阶段](https://clickhouse.com/blog/clickhouse-just-in-time-compiler-jit#clickhouse-compilation-of-sorting)进行：

1. `PartialSortingTransform` 在每个 lane 内对单个 block 排序。
2. `MergeSortingTransform` 通过[二路归并](https://en.wikipedia.org/wiki/K-way_merge_algorithm)在每个 lane 内维护一个局部有序流。
3. `MergingSortedTransform` 跨 lane 做 [k 路归并](https://en.wikipedia.org/wiki/K-way_merge_algorithm)，随后用 `LIMIT` 产出最终结果。

没有直接的日志或简单的办法来查看每个文件的并行解析线程数。不过，根据[源码里的公式](https://github.com/ClickHouse/ClickHouse/blob/d66f2f168249888d7672045389350493a05a98fe/src/Storages/StorageFile.cpp#L1442)：`max(max_parsing_threads / num_files, 1)`，我们可以推断：一个文件、`max_parsing_threads = 4` 时，多个 row group 是用四个线程并行解析的。

#### 例 2：两个 Parquet 文件，4 核

第二个例子里，我们保持 `max_threads` 与 `max_parsing_threads` 为 4，但把文件路径模式改成恰好匹配 2 个 Parquet 文件：

```bash
clickhouse local --query "
EXPLAIN Pipeline graph = 1, compact = 0
SELECT MobilePhoneModel, COUNT(DISTINCT UserID) AS u
FROM file('./output/Parquet/100000000/1000000/sorted/zstd/chunk_0{0..1}.parquet')
WHERE MobilePhoneModel <> ''
GROUP BY MobilePhoneModel
ORDER BY u DESC LIMIT 10
SETTINGS max_threads = 4, max_parsing_threads = 4;
" | dot -Tpdf > pipeline.pdf
```

![Blog-FormatsReads.008.png](https://clickhouse.com/uploads/Blog_Formats_Reads_008_b0a439b7b2.png)

现在查询引擎用了两个并行文件流（= `min(max_threads = 4, num_files = 2)`），以及 4 个并行处理 lane（`max_threads = 4`），来在两个 Parquet 文件的数据上运行查询。

不过，每个文件流的并行解析线程数变成了 2 而不是 4（`max(max_parsing_threads = 4 / num_files = 2, 1)`）。

#### 例 3：100 个 Parquet 文件，32 核

最后我们展示一个不人为限制 `max_threads` 与 `max_parsing_threads` 阈值的例子。在我们的[测试机器](https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics#benchmark-setup-hardware-dataset-and-software)上（32 个 CPU 核），两者默认都是 `32`。文件路径模式匹配示例数据集全部 [100](https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics#generating-files-from-the-dataset) 个 Parquet 文件：

```bash
clickhouse local --query "
EXPLAIN Pipeline graph = 1, compact = 0
SELECT MobilePhoneModel, COUNT(DISTINCT UserID) AS u
FROM file('./output/Parquet/100000000/1000000/sorted/zstd/chunk_*.parquet')
WHERE MobilePhoneModel <> ''
GROUP BY MobilePhoneModel
ORDER BY u DESC LIMIT 10;
" | dot -Tpdf > pipeline.pdf
```

![Blog-FormatsReads.009.png](https://clickhouse.com/uploads/Blog_Formats_Reads_009_9af83ce703.png)

### 横向扩展：集群级执行

到目前为止，我们展示的是单个 ClickHouse 查询引擎实例如何把 Parquet 处理并行到各个 CPU 核上。在[并行集群引擎模式](https://clickhouse.com/blog/clickhouse-release-25-03#automatic-parallelization-for-external-data)下，查询引擎会把工作分发到所有可用节点的所有可用 CPU 核上，把并行度扩展到整个集群：

![Blog-FormatsReads.010.png](https://clickhouse.com/uploads/Blog_Formats_Reads_010_49b4ff82b5.png)

发起节点（接收查询的那台服务器）上的查询引擎解析文件通配模式，连接其他节点上的引擎，并动态分配文件。远端节点处理完成后，会向发起节点索取更多文件，直到所有文件处理完毕。

> 💡 **译注**：为什么「文件数」这个看似琐碎的参数会成为并行的总开关？因为 ClickHouse 的并行单位是**文件流**，而文件流数被 `min(max_threads, num_files)` 掐住。如果你把 10 亿行数据写成 1 个巨大的 Parquet 文件，那么无论机器有多少核，文件流都只有 1 个，`max_parsing_threads` 只能在单个流内部消化——并行度的天花板被文件布局本身锁死了。这也是为什么 Lakehouse 生态里普遍推荐单文件控制在几百 MB、让文件数远大于核数：不是对象存储喜欢小文件，而是查询引擎需要足够多的切分点来喂满 CPU。

### 性能的下一步：更聪明、更细粒度的并行

[即将到来的原生 Parquet reader](https://github.com/ClickHouse/ClickHouse/pull/78380) 不仅移除了 [Arrow 依赖](https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics#how-the-parquet-reader-works-today-and-whats-next)、消除了从 Arrow 数据到 ClickHouse 内部格式的内存拷贝（省时间也省内存），还带来了更细粒度、更具自适应性的并行：

* **row group 内部的列级并行**：新 reader 不再只能并行处理整个 row group，它可以并发读取同一 row group 中的不同列，在可用 row group 较少时提升 CPU 利用率。

* **合并 I/O 请求**：通过预先登记预期的文件区间，reader 能识别出细小且相邻的 I/O 操作，把它们合并成更少、更大的读取请求，从而提升吞吐——在高延迟存储上尤其明显。

* **感知并行度的调度**：引擎可以按阶段与内存占用分配不同的并行度，例如对 [Bloom filter](https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics#io-reduction-what-we-skip-and-how) 这类小结构用高并行度，对批量列数据用更保守的并行度以降低内存压力。

这些改动的设计目的是更好地利用系统资源，并在规模与复杂度各异的工作负载上保持吞吐一致。

并行度讲完了，我们现在转向 ClickHouse 中快速查询 Parquet 的第二个关键因素：最小化不必要的 I/O。我们扫描、解析、处理的不相关数据越少，查询跑得越快。下一节我们看 ClickHouse 今天已经采用的 I/O 削减技术，以及原生 reader 即将带来的那些。

### I/O 削减：我们跳过了什么，怎么跳

要理解 ClickHouse 如何最小化不必要的读取，我们看看 Parquet 的文件结构使能了哪些 I/O 削减技术。

**列裁剪（Column projection）**
Parquet 是列式格式，所以 reader 与 ClickHouse 查询引擎只访问查询需要的列。

**压缩与编码**
通过对数据编码（例如使用字典编码或游程编码）并逐列压缩，Parquet 减少了存储与从磁盘读取的数据量。这不仅省空间，也加速查询。ClickHouse 可以扫描更少的数据、只解压需要的部分，并依据编码后的元数据跳过整段内容（见下文）。

Parquet 在 [page](https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics#parallelism-how-the-engine-scales) 级别支持多种编码与压缩方案：

* Page 编码：Parquet 定义了若干[编码方案](https://parquet.apache.org/docs/file-format/data-pages/encodings/)以高效存储值。常见例子包括字典编码（见下文）与游程编码。

* Page 压缩：编码之后，page 可以用 Snappy、LZ4、ZSTD 等算法[压缩](https://parquet.apache.org/docs/file-format/data-pages/compression/)，进一步减小文件体积与 I/O。

**谓词下推（Predicate pushdown）**
Parquet 通过存放在多个粒度层级上的元数据，实现了粗粒度的[谓词下推](https://homepages.cwi.nl/~boncz/msc/2018-BoudewijnBraams.pdf)。这些元数据[前面](https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics#parallelism-how-the-engine-scales)没有画出；下图现在把它们包含进来，依然用我们的 [Web 分析数据集](https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics#parallelism-how-the-engine-scales)作示例。同样为了清晰，图中 row group 只有六行，data page 每列只有三个值：

![Blog-FormatsReads.011.png](https://clickhouse.com/uploads/Blog_Formats_Reads_011_7333b20d77.png)

下面我们更详细地描述上图中新增的元数据元素。

① **Column chunk 级字典过滤**：对低基数列，Parquet 使用[字典编码](https://parquet.apache.org/docs/file-format/data-pages/encodings/)。每个 column chunk 包含一个字典 page，映射唯一值。当查询按特定值过滤时，例如 `WHERE status = 'cancelled'`，reader 可以先查字典，判断该 chunk 是否包含这个值；如果不包含，整个 chunk 可以直接跳过。

② **Page 级 min/max 过滤**：Parquet page 可以[包含统计信息](https://github.com/apache/parquet-format/blob/3ce0760933b875bc8a11f5be0b883cd107b95b43/src/main/thrift/parquet.thrift#L691)，例如该 page 上存储的列数据的[最小值与最大值](https://github.com/apache/parquet-format/blob/3ce0760933b875bc8a11f5be0b883cd107b95b43/src/main/thrift/parquet.thrift#L306)。当查询按特定范围过滤时，例如 `WHERE amount > 1000`，reader 可以用这些统计跳过所有值都低于阈值的 page。这在有序数据上尤其有效，大块内容常常能被提前排除。

③ **Column chunk 级 Bloom filter**：Parquet 文件可选地为每个 row group 的每一列包含一个 [Bloom filter](https://parquet.apache.org/docs/file-format/bloomfilter/)。reader 可以用这些过滤器高效判断某个值是否可能存在，并在确定不存在时跳过读取列数据。

④ **Column chunk 级 min/max 过滤**：与 page 级统计类似，Parquet 可以[存储](https://github.com/apache/parquet-format/blob/3ce0760933b875bc8a11f5be0b883cd107b95b43/src/main/thrift/parquet.thrift#L912) row group 级、按列的 min/max 统计。这使 reader 能在确定某列对查询无关时，跳过 row group 内的整列。

那么，ClickHouse 的 Parquet reader 今天支持其中多少？

ClickHouse 当前的 Parquet reader 支持
③ **[Bloom filter](https://clickhouse.com/blog/clickhouse-release-25-02#writing-bloom-filters-for-parquet)**（通过 [input_format_parquet_bloom_filter_push_down](https://clickhouse.com/docs/operations/settings/formats#input_format_parquet_bloom_filter_push_down) 设置启用）以及
④ **[row group 级 min/max 过滤](https://clickhouse.com/blog/clickhouse-release-23-08#reading-files-faster-michael-kolupaevpavel-kruglov)**（通过 [input_format_parquet_filter_push_down](https://clickhouse.com/docs/operations/settings/formats#input_format_parquet_filter_push_down) 设置控制）。

即将到来的原生 reader 将增加对

① 字典过滤 与
② page 级 min/max 过滤 的支持。

除了这些 Parquet 内建的优化，新的原生 reader 还会集成 ClickHouse 特有的 I/O 削减技术——最值得注意的是 [PREWHERE](https://clickhouse.com/docs/optimize/prewhere) 与[惰性物化（lazy materialization）](https://clickhouse.com/blog/clickhouse-gets-lazier-and-faster-introducing-lazy-materialization)——以进一步减少不必要的读取、提升性能。

至此，我们已经讲完 ClickHouse 当前 Parquet reader 如何通过并行与 I/O 削减获得性能，以及地平线上有哪些改进。既然理解了当前 reader 的工作方式，我们来看看它在真实分析查询上的表现。

## 基准测试 Parquet 查询性能

在之前的 [FastFormats](https://fastformats.clickhouse.com/) 基准测试中，我们[评估](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient)了当数据被（客户端）推送到 ClickHouse 服务器时，不同格式导入 ClickHouse 表有多快。

这一次，我们看另一面：ClickHouse 查询引擎直接查询这些格式、完全不导入，能有多快：

![Blog-FormatsReads.012.png](https://clickhouse.com/uploads/Blog_Formats_Reads_012_53fcc087da.png)

### 基准测试设置：硬件、数据集与软件

我们使用与 FastFormats 基准测试相同的环境，配置如下：

* **硬件**：AWS EC2 m6i.8xlarge 实例（32 vCPU、128 GiB 内存、1 TiB gp3 SSD）

* **数据集**：匿名化的 [Web 分析数据集](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#dataset)（与 [ClickBench](https://benchmark.clickhouse.com/) 相同）

* **ClickHouse 版本**：25.4.1，运行于 Ubuntu Linux 24.04

### 从数据集生成文件

我们复用 FastFormats 的[基准测试机制](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#benchmark-mechanics)，自动[生成](https://github.com/ClickHouse/examples/blob/2f9f05f7b04a1da6269b6d2c41499a9fa336c25c/blog-examples/FastFormatReads/main.sh#L300)各种组合：

* 文件大小（以及文件数量）
* 格式（例如 Parquet、JSON、Arrow 等）
* 预排序（匹配[原始表的排序键](https://github.com/ClickHouse/ClickBench/blob/f1178a21fbfdf3b2f9c71e7ed1602bb171d0cb2a/clickhouse/create.sql#L108)，这对某些查询有利）
* 压缩（LZ4、ZSTD 或不压缩）

具体来说，对每种被测格式，我们把数据集的 1 亿行[切分](https://github.com/ClickHouse/examples/blob/2f9f05f7b04a1da6269b6d2c41499a9fa336c25c/blog-examples/FastFormatReads/main.sh#L31)成：

* 100 个文件，每个 100 万行
* 6 个文件版本：是否[预排序](https://github.com/ClickHouse/examples/blob/2f9f05f7b04a1da6269b6d2c41499a9fa336c25c/blog-examples/FastFormatReads/main.sh#L46)与是否[压缩](https://github.com/ClickHouse/examples/blob/2f9f05f7b04a1da6269b6d2c41499a9fa336c25c/blog-examples/FastFormatReads/main.sh#L48)（LZ4、ZSTD）的所有组合

### 运行查询：面向文件的 ClickBench

我们扩展了基准测试，自动在每个生成的文件集上[顺序、隔离地运行](https://github.com/ClickHouse/examples/blob/2f9f05f7b04a1da6269b6d2c41499a9fa336c25c/blog-examples/FastFormatReads/main.sh#L227)全部 [43 条官方 ClickBench 查询](https://github.com/ClickHouse/ClickBench/blob/main/clickhouse/queries.sql)，本质上就是把 ClickBench [通过](https://github.com/ClickHouse/examples/blob/2f9f05f7b04a1da6269b6d2c41499a9fa336c25c/blog-examples/FastFormatReads/run_queries.sh#L46)[file 表函数](https://clickhouse.com/docs/sql-reference/table-functions/file)跑在基于文件的格式上。[与 ClickBench 中一样](https://github.com/ClickHouse/ClickBench/tree/main?tab=readme-ov-file#results-usage-and-scoreboards)，每条查询运行[三次](https://github.com/ClickHouse/examples/blob/main/blog-examples/FastFormatReads/run_queries.sh#L24)，并在第一次运行前[清空](https://github.com/ClickHouse/examples/blob/2f9f05f7b04a1da6269b6d2c41499a9fa336c25c/blog-examples/FastFormatReads/run_queries.sh#L40)一次 OS page cache。第一次运行用于*冷运行时*；*热运行时*取第二次和第三次中的最小值。

### 查询引擎模式

为了获取除执行时间与内存占用之外的详细运行时指标，我们让 ClickHouse 引擎以服务器模式运行所有查询，即用 `clickhouse-client` 连接一个 `clickhouse-server` 进程。虽然文件查询也可以用 `clickhouse-local` 以独立模式运行引擎，但使用服务器让我们能通过[查询日志](https://clickhouse.com/docs/operations/system-tables/query_log)系统表捕获丰富的统计信息。重要的是，所有查询仍然直接在基于文件的数据上执行；没有数据被导入表中（除了额外的 MergeTree 基准测试，见[下文](https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics#apples-vs-oranges)）。而且无论使用哪种引擎模式，底层始终是同一个查询引擎、同一条代码路径。

### 我们测了什么

借助查询日志，我们为每条查询[跟踪](https://github.com/ClickHouse/examples/blob/2f9f05f7b04a1da6269b6d2c41499a9fa336c25c/blog-examples/FastFormatReads/metrics.sql)了以下指标：

* **运行时**：每条查询执行耗时
* **内存占用**：执行期间的峰值内存
* **读取行数**：从数据集读取的行数
* **读取字节数**：从数据集读取的数据总量
* **参与线程数**：执行涉及的线程数
* **峰值线程使用**：并发运行的最大线程数
* **DiskReadElapsedMicroseconds**：[等待 read 系统调用](https://github.com/ClickHouse/ClickHouse/blob/9d60aa01a83346648eae5dc9572530388271f7b0/src/Common/ProfileEvents.cpp#L101)的时间

### 真实世界性能：Parquet 与其他格式

现在我们看看当前 Parquet reader 的并行处理与 I/O 削减优化，如何转化为在代表性分析查询上的真实世界性能。我们先看一条有代表性的 ClickBench 查询表现如何，然后把镜头拉远看全部 43 条查询的结果。

#### 苹果比橘子

作为对照，我们也在同样的硬件上、引擎以服务器模式运行，测试了原生 MergeTree 表上的查询性能。

> 我们清楚把 Parquet 与 MergeTree 比较并不完全是同类相比。Parquet 是通用的*文件格式*，而 MergeTree 是专用打造的*表引擎*，有深度集成与多年的性能调优。我们并不指望 Parquet 超过 MergeTree。

更直接的比较应该是 MergeTree 与 Iceberg、Delta Lake 这类开放表格式——后者在 Parquet 之上又构建了额外的元数据层，可能还有索引层。但那是后续文章的主题。这里我们聚焦基础：ClickHouse 直接查询 Parquet 文件有多好，以及当前性能处于什么水位。随着我们持续投入这些 Lakehouse 基础、并以市场领先性能为目标，这个差距只会不断缩小。

#### 查询 41：运行时、并行与 I/O

下图比较了 8 种选定的输入格式，维度是冷/热运行时、并发处理线程数（通过查询日志中的 `peak_threads_usage` 字段跟踪），以及最重要的一点——直接在基于文件的数据上运行 [ClickBench 第 41 号查询](https://github.com/ClickHouse/ClickBench/blob/a5a02f0da97461506ac78aa5cea257362690c10a/clickhouse/queries.sql#L41)所处理的数据量。

查询 41 是一个典型的分析型负载，会做过滤、聚合、排序并应用 LIMIT。对所有格式，数据集都以预排序、ZSTD 压缩的方式存放在磁盘上。

作为基线——尽管这是[苹果比橘子](https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics#apples-vs-oranges)——我们也包含了同样的查询在原生 MergeTree 表上运行的结果，表使用相同的预排序、ZSTD 压缩布局：

![Blog-FormatsReads.013.png](https://clickhouse.com/uploads/Blog_Formats_Reads_013_83c1f3d7c3.png)

这张图的主要焦点是：查询引擎为了执行查询必须处理总数据量的多大比例。图中条目按冷运行时排序（最快在前），有三个关键观察：

1. **MergeTree**：作为 ClickHouse 的[原生格式](https://clickhouse.com/docs/parts)，MergeTree 能实现最激进的 I/O 削减，用上[全套优化](https://clickhouse.com/blog/clickhouse-gets-lazier-and-faster-introducing-lazy-materialization#the-building-blocks-of-io-efficiency-in-clickhouse)，包括 [PREWHERE](https://clickhouse.com/docs/optimize/prewhere) 与[惰性物化](https://clickhouse.com/blog/clickhouse-gets-lazier-and-faster-introducing-lazy-materialization)。在这条查询中，10 GiB 总量里只[处理](https://github.com/ClickHouse/examples/blob/main/blog-examples/FastFormatReads/clickhouse/results/clickhouse_mergetree_100000000_1746193290.json)了 19 MiB，主要归功于[稀疏主索引](https://clickhouse.com/docs/primary-indexes)——它能一次为多个复合主键谓词列高效扫描索引项，并依据磁盘上的物理数据顺序选出匹配的 row group。这带来极低的查询延迟：冷跑 30 毫秒、热跑 10 毫秒。对一个高度优化的*表引擎*来说，这是[意料之中](https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics#apples-vs-oranges)的。

2. **Parquet**：直接查询 Parquet 文件时，ClickHouse 已经靠[谓词下推](https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics#io-reduction-what-we-skip-and-how)（min/max 统计与 Bloom filter）把 I/O 砍掉了大约一半。然而当前限制——例如缺少 PREWHERE 与惰性物化——意味着仍有改进空间。尽管如此，它表现不错：这条查询中，14 GiB 里[处理](https://github.com/ClickHouse/examples/blob/main/blog-examples/FastFormatReads/results/parquet_100000000_1000000_sorted_zstd_1746194936.json)了 7 GiB；得益于高并行度（85 个并发线程），冷跑 170 毫秒、热跑 140 毫秒完成——大约比 MergeTree 慢 5 倍，但对一个*文件格式*来说仍然非常快。

3. 其他格式：大多数其他输入格式（例如 **CSV**、**JSON**、**Arrow**），或者像 **Native** 这样的格式，主要是为了便捷的数据加载，或用于[系统间高效数据传输](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient)，而不是直接做分析查询。结果就是，ClickBench 第 41 号查询冷跑耗时 30–43 秒、热跑 29–42 秒。虽然从技术上可以为这些格式实现列裁剪之类的 I/O 削减技术，ClickHouse 目前并没有这么做，因为这些格式通常不会被考虑用于大规模直接分析。在实践中，这往往意味着整个数据集（最多 21 GiB）都要被扫描和解析。

#### 全部 43 条查询：总运行时对比

为补全图景，下图聚焦在*全部* 43 条 ClickBench 查询上的总运行时，它们与上一张图一样，直接跑在相同的文件格式上。为保持简洁，我们只报告运行时*总和*。与之前一样，被查询的数据集对每种格式都以预排序、ZSTD 压缩方式存放在磁盘上。

作为对照，[纯粹出于好奇](https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics#apples-vs-oranges)，我们再次加入一个使用相同布局的原生 MergeTree 表。

> 本图中的所有结果都使用各格式预排序、ZSTD 压缩的版本，因为这一配置在所有被测组合（无论是否预排序，无压缩、LZ4 或 ZSTD）中始终给出最快的运行时。如果你好奇，我们把所有组合的完整结果发布在[这里](https://github.com/ClickHouse/examples/tree/2f9f05f7b04a1da6269b6d2c41499a9fa336c25c/blog-examples/FastFormatReads/results)，并附有一张冷运行时*总和*的[汇总图](https://clickhouse.com/uploads/Blog_Formats_Reads_016_66ce48c3ea.png)。

![Blog-FormatsReads.014.png](https://clickhouse.com/uploads/Blog_Formats_Reads_014_22d723e649.png)

全部 43 条 ClickBench 查询的冷运行时总和印证了查询 41 上看到的同一性能模式：

1. **MergeTree**：全部查询只处理了 113 GiB 数据，MergeTree 遥遥领先地最高效，冷跑仅 28 秒完成——这是用全套原生优化做激进 I/O 削减的结果。正如[预料](https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics#apples-vs-oranges)。

2. **Parquet**：尽管目前还不支持 PREWHERE 与惰性物化，当前 reader 表现良好。得益于基于元数据的谓词下推与高并行度（单条查询最多 162 个并发处理线程），它在冷跑 56 秒内完成了全部 43 条查询的负载，处理了 468 GiB 数据。相比「43 条查询每条都从磁盘读完整 14 GiB 数据集」的 602 GiB 扫描量，这是可观的削减。虽然它比 MergeTree 慢了近 2 倍（冷跑 28 秒），但对一个*基于文件的格式*来说仍然交付了快速性能，说明 Parquet 内建的 min/max 统计与 Bloom filter 等优化确实有效。

3. 其他格式：**Native**、**Arrow**、**CSV** 与 **JSONEachRow** 等格式表现出显著更高的 I/O 与更慢的运行时，跑完全部 43 条查询的负载冷跑需要 9 到 27 分钟。这些格式缺少谓词下推与 ClickHouse 原生的 I/O 削减特性，通常需要扫描并解析整个数据集。相比之下，这比 Parquet（冷跑 56 秒）慢 10–30 倍，比 MergeTree（冷跑 28 秒）慢 20–60 倍。

> 上图中没有展示、但或许最值得注意的是：ClickHouse 查询引擎在直接查询 Parquet 文件时，性能超过了许多流行数据存储查询自己原生格式的表现。在相同硬件上，Postgres、Elasticsearch、MongoDB、MySQL 等引擎在[冷](https://benchmark.clickhouse.com/)热两种场景下都耗时明显更长。

## 收尾

本文带你深入 ClickHouse 查询引擎，看它如何查询 Parquet——支撑 Iceberg 与 Delta Lake 这类开放表格式的列式存储格式——以及它今天的性能处于什么位置。

我们展示了 ClickHouse 查询引擎是 Lakehouse 就绪的，这不仅出于设计，几乎也出于偶然。它直接查询外部文件、无需预先导入的能力，从一开始就是核心能力。

ClickHouse 已经为 Parquet 优化多年。我们的目标很简单：把它做成全球大规模查询 Parquet 最快的引擎。

当前的 Parquet reader 已经交付了强劲性能：并行贯穿每一层，从文件读取、解析到过滤、排序、聚合，并利用 min/max 统计与 Bloom filter 这类元数据跳过不必要的工作。

性能差距是真实的：ClickHouse 直接查询 Parquet 文件，已经比许多流行系统查询自己的原生格式还快。

而且它还在变快。新的原生 Parquet reader 正在路上，将支持基于字典的过滤、page 级 min/max 统计，以及 PREWHERE、惰性物化这类 ClickHouse 特有优化。

最后，我们把 Parquet 与其他文件格式、乃至原生 MergeTree 一起做了基准测试。这不是直接可比的比较（Parquet 是文件格式，MergeTree 是专用表引擎），但结果很能说明问题：我们的查询引擎在 Parquet 上的性能最接近 MergeTree。这让 ClickHouse 不仅「查 Parquet 快」，还成为 Lakehouse 架构的坚实基础。

**本文是系列第一篇。接下来我们会探讨 ClickHouse 如何处理 Lakehouse 技术栈的更高层。是的，那些层已经存在。ClickHouse 不是在为 Lakehouse 做准备，它已经在里面了。敬请期待。**

![Blog-FormatsReads.015.png](https://clickhouse.com/uploads/Blog_Formats_Reads_015_d3545f5f90.png)

---

## 总结

- **直接查 Parquet 是核心能力，不是附属功能**：70 多种格式的专用 reader 以插件接入引擎，Parquet 只是其中之一；「先导入再查」在 ClickHouse 里是可选项，不是必经步骤。
- **并行度由四个可调旋钮分层控制**：`max_download_threads`（预取）、`max_parsing_threads`（解析）、文件流数 `min(max_threads, num_files)`、`max_threads`（处理 lane）。文件数往往是最容易被忽略的那个——文件太少，核再多也喂不满。
- **I/O 削减决定另一半性能**：当前 reader 已支持 Bloom filter 与 row group 级 min/max 下推；字典过滤、page 级 min/max、PREWHERE、惰性物化要等原生 reader（v3）落地。
- **基准数字给的是量级直觉**：43 条查询冷跑，Parquet 56 秒 / 468 GiB，MergeTree 28 秒 / 113 GiB，CSV 类格式 9–27 分钟。Parquet 约为 MergeTree 的 2 倍慢，但比「只知道加载」的格式快一个数量级。
- **边界要说清**：Parquet 是文件格式，MergeTree 是表引擎，二者不可直接类比；真正该对比的是 Iceberg / Delta Lake 这类在 Parquet 之上加元数据层的开放表格式，那是后续文章的主题。
- **容易踩的坑**：生产环境别依赖 exporter / reader 自动建表，也别忽略「文件数」这个并行总开关；对高延迟对象存储，合并 I/O 请求带来的收益往往比调线程数更直接。
