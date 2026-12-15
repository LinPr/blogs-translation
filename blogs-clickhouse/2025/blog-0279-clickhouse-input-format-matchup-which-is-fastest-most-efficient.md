# ClickHouse 输入格式大比拼：哪一种最快、最省资源

> 原文标题：ClickHouse Input format matchup: Which is fastest & most efficient
> 原文链接：https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient
> 发布日期：2025-02-26

---

## 核心要点

- ClickHouse 开箱支持 70 多种输入格式，但真正适合高吞吐持续写入的只有 **Native**：在 10k 行/批、LZ4 压缩的测试里，它比 ArrowStream 快 **10%**、RowBinary 快 **18%**、TSV 快 **31%**、Parquet 快 **32%**、CSV 快 **36%**、BSONEachRow 快 **38%**、JSONEachRow 快 **51%**。
- 优化插入的总原则只有一句：**把工作推到客户端，让服务端只做最少的活**。四件事按收益排序是「选对格式 > 压缩 > 批大小 > 预排序」。
- 压缩几乎无脑：Native + LZ4 把 5.60 GiB 未压缩数据压到 **2.55 GiB**，服务端耗时从 150 秒降到 131 秒；换 ZSTD 体积再降到 1.69 GiB（再省 **34%**），但服务端解压多花 10 秒。
- 批大小是吞吐与资源的直接换算：同一个 1000 万行数据集，10k 行/批要 **131 秒**（每插 32 MiB 内存、5.5% CPU），100k 行/批降到 **64 秒**（254 MiB、44% CPU），1M 行/批只要 **46 秒**（730 MiB、456% CPU）。
- `clickhouse-client` 是唯一做到「自动把输入转成 Native + 客户端计算 `MATERIALIZED`/`DEFAULT` 值」的客户端；其他语言客户端多数走 HTTP，默认格式各不相同（Go/Python 是 Native，Java/Rust 是 RowBinary，JavaScript 是 JSON 系）。
- 预排序收益「明显但不戏剧」，且没有任何客户端会自动预排序；ClickHouse 并行排序往往比客户端自己排更快，只有在数据本身就接近有序时才值得做。

## 导读

这篇文章要回答一个很具体的问题：当客户端以 push 方式持续往 ClickHouse 写数据、而源数据本身又没有「天然格式」时，到底该选哪种格式、要不要压缩、要不要预排序、批开多大。作者先用一张流程图把一次插入拆成客户端侧与服务端侧的十几个步骤，然后用自建基准 [FastFormats](https://fastformats.clickhouse.com/)（约 2000 份结果文档，覆盖 4 种批大小 × 约 60 种格式 × 2 种预排序 × 约 4 种压缩器）给出量化结论。后半段转向客户端实现细节：`clickhouse-client` 如何借 native 接口把 `MATERIALIZED` 计算搬到客户端，HTTP 接口为什么做不到这一点，以及各语言客户端的支持矩阵。读完你能拿到一套可执行的调参顺序，以及「为什么某些优化在你们的场景里其实不值得做」的判断依据。

---

## 引言

ClickHouse 开箱支持 [70 多种](https://sql.clickhouse.com/?query=c2VsZWN0ICogZnJvbSBzeXN0ZW0uZm9ybWF0cyBXSEVSRSBpc19pbnB1dCBPUkRFUiBCWSBuYW1lOw&chart=eyJ0eXBlIjoibGluZSIsImNvbmZpZyI6eyJ4YXhpcyI6InllYXIiLCJ5YXhpcyI6Ijk5dGhfYXZnX3RlbXAiLCJzZXJpZXMiOiJjb3VudHJ5IiwidGl0bGUiOiJUZW1wZXJhdHVyZSBieSBjb3VudHJ5IGFuZCB5ZWFyIn19&tab=results&run_query=true) 输入格式，无需第三方工具就能完成数据摄入——对一次性导入来说非常理想。但当数据没有预定义格式时，这么多选项反而让人无从下手。哪种格式最快、最高效？ClickHouse 客户端会自动挑最好的那个吗？还能怎么进一步优化？

为了回答这些问题，我们做了 [FastFormats](https://fastformats.clickhouse.com/)——一个衡量 ClickHouse 各支持格式在服务端摄入速度与硬件效率的基准测试。

本文先看 ClickHouse 插入处理的内部机制，再梳理可用的输入格式，然后拆解基准结果，找出高性能摄入的最佳格式。最后我们会揭示 ClickHouse 客户端默认是如何优化插入的，以及你还能怎样进一步调优。

> 如果你只想要一个快速建议，看[这一页](http://www.clickhouse.com/docs/interfaces/formats#input-formats)文档。
> 完整测试结果在 [FastFormats 在线看板](https://fastformats.clickhouse.com/)上可以自己筛。

## ClickHouse 的插入处理

[之前的文章](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2)讨论过一次性数据加载时的服务端插入扩展性，那种场景下由服务端主动拉取数据、客户端不参与，且数据已经是预定义格式。

本文关注更常见的 **push** 场景：客户端定期或持续发送数据，因此可以自行选择最高效的格式——尤其是源数据本身没有天然格式的时候。我们考察的是客户端侧优化，其中最重要的是输入格式的选择，以此来加速服务端处理。

先简要回顾 ClickHouse 的 MergeTree 插入机制和客户端侧的关键调优选项：

![一次插入在客户端与服务端之间的处理步骤](https://clickhouse.com/uploads/Blog_Formats_001_43eeb7a388.png)

上图展示了一个客户端把数据批次摄入远端 ClickHouse 服务器某张表的过程。下面逐步讲解所有处理步骤。

### 客户端侧步骤

要达到最佳性能，数据必须 ① [成批](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#data-needs-to-be-batched-for-optimal-performance)，因此批大小是**第一个决策**。如果批处理不可行，可以用[异步插入](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse)，但服务端的插入流程不变——只是在第 ⑦ 步（数据解压）与第 ⑧ 步（数据解析）之间多了一个缓冲区。

ClickHouse 把插入的数据按表的主键列[有序](https://clickhouse.com/docs/en/guides/best-practices/sparse-primary-indexes#data-is-stored-on-disk-ordered-by-primary-key-columns)存储在磁盘上。**第二个决策**是要不要在发送给服务端之前 ② 预排序。如果一批数据到达时已按主键列排好序，ClickHouse 就可以[跳过](https://github.com/ClickHouse/ClickHouse/blob/94ce8e95404e991521a5608cd9d636ff7269743d/src/Storages/MergeTree/MergeTreeDataWriter.cpp#L595)第 ⑨ 步排序，从而加快摄入。这能带来多少提升？客户端为此多花的功夫值得吗？后文会用数据说明——先留个悬念。

如果要摄入的数据没有预定义格式，**关键决策**就是选格式。ClickHouse 支持[超过 70 种格式](https://clickhouse.com/docs/en/interfaces/formats)的插入。不过在使用 ClickHouse 命令行客户端或各种编程语言客户端时，这个选择通常已经被自动处理了——它们默认就会挑一个高效格式，后文会详细讲。如有需要，也可以显式覆盖这个自动选择。

下一个**重大决策**是 ④ 要不要在发送到 ClickHouse 服务器之前压缩数据。压缩能减小传输体积、提升网络效率，从而加快数据传输、降低带宽占用，对大数据集尤其明显。

数据 ⑤ 通过 ClickHouse 的网络接口传输——[native 接口](https://clickhouse.com/docs/en/interfaces/tcp)或 [HTTP 接口](https://clickhouse.com/docs/en/interfaces/http)（本文后面会[对比](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#clickhouse-client-defaults)两者）。

### 服务端侧步骤

⑥ 收到数据之后，如果用了压缩，ClickHouse 先 ⑦ 解压，然后 ⑧ 按发送时的格式解析。

用解析出来的值和目标表的 [DDL](https://clickhouse.com/docs/en/sql-reference/statements/create/table)，ClickHouse ⑨ 在内存中构建一个 MergeTree 格式的 [block](https://clickhouse.com/docs/en/development/architecture#block)，⑩ 如果行还没按主键排好序就[排序](https://clickhouse.com/docs/en/parts#what-are-table-parts-in-clickhouse)，⑪ 建[稀疏主索引](https://clickhouse.com/docs/en/guides/best-practices/sparse-primary-indexes)，⑫ 做[按列压缩](https://clickhouse.com/docs/en/parts#what-are-table-parts-in-clickhouse)，最后 ⑬ 把数据作为一个新的 ⑭ [data part](https://clickhouse.com/docs/en/parts) 写到磁盘。

{{< figure src="/images/posts/clickhouse/blog-0279-clickhouse-input-format-matchup-which-is-fastest-most-efficient/01-flow.svg" caption="一次插入的两段处理：客户端负责批处理、预排序、转 Native 格式与压缩，服务端只负责解压、解析、构块并落成新的 data part；客户端做得越多，服务端越省。" >}}

## 客户端侧的插入调优选项

看清 ClickHouse 插入处理的内部机制之后，我们就有基础来梳理客户端侧的调优选项了——这些优化通过减少服务端的工作量来提升服务端摄入性能。**核心思路是把工作卸载到客户端，让服务端效率最大化**：

**① 把数据成批**，降低插入开销、提升处理效率。

**② 预排序数据**，消掉服务端的排序步骤。

**③ 把数据转换成**服务端处理起来高效的**格式**。

**④ 压缩数据**，减小传输体积、提升网络效率。

这些优化能提升服务端的摄入效率与吞吐，但通常需要在客户端消耗相当可观的额外资源。

不过正如后文将要展示的，选择高效格式（③）的影响最大，其次是压缩（④）。预排序（②）在特定场景下有用，但没那么关键；而成批（①）与其它优化是正交的——它降低插入开销，但不直接影响格式效率、压缩或排序。

记住这几个关键优化之后，下一步就是理解 ClickHouse 可用的输入格式，因为格式选择在摄入性能里扮演着如此关键的角色。下一节先简要概览 ClickHouse 的输入格式，然后进入基准测试，量化格式选择、压缩、预排序和批处理各自对摄入效率的影响。

## ClickHouse 的输入格式

ClickHouse 支持多种数据[格式](https://clickhouse.com/docs/interfaces/formats)用于输入（和输出）。当客户端持续采集的数据没有预定义格式时，必须先 ① 格式化，再 ② 发送给服务端，由服务端转换并以 [MergeTree 表格式](https://clickhouse.com/docs/parts)存储：

![格式化之后再发送，最终落到 MergeTree 表格式](https://clickhouse.com/uploads/Blog_Formats_002_9afe7111d5.png)

如上图所示，ClickHouse 的 [70 多种输入格式](https://clickhouse.com/docs/interfaces/formats)大致分三类：

**文本类**格式（例如各种 CSV、TSV、JSON 变体）和**二进制类**格式，后者又细分为**列式**（例如 Native、Parquet、Arrow 等）和**行式**（例如 RowBinary、Protobuf、Avro）。ClickHouse 对所有这些都是内置支持，无需第三方工具即可完成无缝的[数据加载](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2)。

在客户端持续向服务端推送数据、且效率很重要的场景里，实际可选项收窄得非常厉害。ClickHouse 的 [Native](https://clickhouse.com/docs/interfaces/formats/Native) 格式是最突出的高效选项，后文会证明这一点。这个格式专为高性能、低延迟处理而设计，压缩率高、网络传输高效、服务端处理开销极小。例如上图所示，Native 格式的列式结构与 MergeTree 表格式高度一致，因而减少了服务端额外转换的需要。

为了量化这些效率差异、找出高吞吐摄入下最快的输入格式，我们做了 FastFormats 基准测试。下一节简要介绍它的方法论与关键机制。

## FastFormats 基准测试

为了系统地评估前面列出的客户端侧优化，我们开发了 [FastFormats](https://github.com/ClickHouse/FastFormats/)——一个专门用来衡量不同输入格式下摄入速度与硬件效率的基准，同时衡量预排序、压缩和批处理的影响。

FastFormats 只关注**纯服务端处理时间**，确保只用客户端工作完成之后采集的指标做比较。关键原则是：服务端硬件固定不变，客户端资源可以按需扩大来加快处理。也就是说，客户端处理时间可能各不相同，但只要服务端硬件不变，服务端的处理时间就是一致的。

接下来几小节概览基准机制，说明我们如何在这个原则下保证比较的准确性。之后进入结果部分。

### 数据集

FastFormats 使用与 [ClickBench](https://github.com/ClickHouse/ClickBench) 相同的网站分析数据集，确保它反映的是典型 ClickHouse 用例的真实生产数据，而不是合成的测试用例。这个数据集源自真实的网站流量记录，做过匿名化处理但保留了关键的数据分布特征。

### 基准机制

FastFormats 的核心是一个对切成批次的数据集跑的[嵌套循环](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/main.sh#L339)：

```
For BATCH_SIZE in [10k rows, 100k rows, 1M rows]:
  · 把数据集 tsv 文件切分成 N 个 tsv 文件，每个文件 BATCH_SIZE 行。
  For FORMAT in [CSV, TSV, Native, Parquet, Avro, Arrow, ...]:
    For PRESORT in [yes, no]:
      · 把 N 个 tsv 文件转换成 FORMAT 格式的 N 个文件（通过 clickhouse-local）。
      · 如果 PRESORT 不是 no，预排序每个已格式化的文件（同样通过 clickhouse-local）。
      For COMPRESSOR in [none, lz4, zstd, ...]:
        · 用 curl 把 N 个格式化文件顺序发送给 ClickHouse，摄入目标表。
        · 如果 COMPRESSOR 不是 none，发送前先用它压缩每个文件。
        · 从系统表采集服务端插入性能指标。
        · 为本次运行组装一份结果文档，加到 results 目录。
```

借助这个做法，我们能在客户端工作全部完成之后，采集所有「批大小 × 格式\* × 预排序 × 压缩」组合对应的服务端摄入性能指标。

这会产生大量测试数据，约 2000 份结果文档（4 种批大小 × 约 60 种格式 × 2 种预排序设置 × 约 4 种压缩器）。好在我们提供了一个[在线看板](https://fastformats.clickhouse.com/)，方便浏览和分析这些结果。

> 这些结果不是静态的——我们一直在提升性能，会随新版 ClickHouse 定期更新。

\*因为我们是[用](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/convert_tsv-chunks.sh#L77) `clickhouse-local` 来方便地做格式转换的，基准只覆盖 ClickHouse 同时支持输入与输出的[约 60 种格式](https://sql.clickhouse.com/?query=c2VsZWN0IG5hbWUgZnJvbSBzeXN0ZW0uZm9ybWF0cyBXSEVSRSBpc19pbnB1dCBBTkQgaXNfb3V0cHV0IE9SREVSIEJZIG5hbWU7&chart=eyJ0eXBlIjoibGluZSIsImNvbmZpZyI6eyJ4YXhpcyI6InllYXIiLCJ5YXhpcyI6Ijk5dGhfYXZnX3RlbXAiLCJzZXJpZXMiOiJjb3VudHJ5IiwidGl0bGUiOiJUZW1wZXJhdHVyZSBieSBjb3VudHJ5IGFuZCB5ZWFyIn19&tab=results&run_query=true)。

接下来三小节讲基准为保准确性而处理的边界情况与特殊条件。

### 自带压缩的格式

有些格式内置压缩，有的在块级别（例如 [Avro](https://avro.apache.org/docs/1.7.6/spec.html) 和 [Arrow](https://arrow.apache.org/docs/python/feather.html?utm_source=chatgpt.com)），有的像现代列式格式 [Parquet](https://parquet.apache.org/docs/file-format/data-pages/compression/) 那样在列级与块级都压缩。

对这类格式，我们在 `clickhouse-local` 里准备测试数据时会[设置](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/main.sh#L22)相应的压缩[格式设置](https://clickhouse.com/docs/en/operations/settings/formats)，并在发送给 ClickHouse 之前[跳过](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/main.sh#L138)常规的压缩步骤，因为双重压缩对压缩率几乎没有增益，却白白增加 CPU 消耗。

### 不支持或冗余的格式

并非所有格式都适合我们的数据集、目标表或目的。例如 **LineAsString** 只能用于单个 String 字段，**Npy** 是为 NumPy 数组设计的，**JSONAsObject** 要求只有单个 JSON 字段。有些格式如 **ProtobufSingle** 面向单条消息而非批次，不符合我们的用例。这些在基准的测试循环里已被注释掉。另外有些格式只是同义词——例如 **NDJSON** 和 **JSONLines** 都是 **JSONEachRow** 的别名，**TSV** 是 **TabSeparated** 的同义词——所以每种只保留一个，避免冗余。

### ClickHouse 的 Native 与 HTTP 接口

只有 [HTTP 接口](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#http-interface)才能把任意输入格式的服务端摄入性能单独衡量出来。[native 接口](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#native-interface)则只接受 Native 格式。

为了完整起见，基准里也包含一个[内层循环](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/main.sh#L354)测试 HTTP 与 native 两个接口。不过[在线看板](https://fastformats.clickhouse.com/)上的结果不能直接横向比较。我们用 `curl` 通过 HTTP 发送已预排序、已格式化、已压缩的数据，因此服务端摄入指标**不包含**排序、格式化、压缩这些客户端工作。这正符合我们的目标：评估不同格式、压缩、排序对服务端性能的影响，**与数据准备成本无关**。

对 native 接口，我们使用 `clickhouse-client`，它会（1）以流式方式施加块级网络压缩，（2）[总是](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#native-interface)在传输前把输入转换成 Native 格式。因此服务端摄入指标（1）永远只反映**仅 Native 格式**的服务端处理，（2）天然**包含**压缩时间。

### 测试所用硬件

我们用一台专用 AWS EC2 `m6i.8xlarge` 实例（32 CPU 核、128 GiB 内存）作为 FastFormats 的客户端机器，用一个含三个计算节点的 ClickHouse Cloud 集群（每节点 30 CPU 核、120 GiB 内存）作为服务端。客户端与服务端机器都位于同一个 AWS 区域（`us-east-2`）。

## 常见输入格式的插入性能

下面几节我们展示使用以下条件的关键测试结果：

* ① 每次插入 10k 行的批大小
* ② ClickHouse 的 HTTP 接口

① 视格式而定，10k 行一次插入的未压缩体积从 [2 MiB](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_orc_10000_unsorted_no_compression.json#L53)（ORC）到 [27 MiB](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_json_10000_unsorted_no_compression.json#L71)（JSON）不等，多数格式落在 [5 MiB](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_native_10000_unsorted_no_compression.json#L53)（Native）到 [8 MiB](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_csv_10000_unsorted_no_compression.json#L53)（CSV）之间。这与[异步插入](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#description)默认的 10 MiB 缓冲区刷写阈值[吻合](https://clickhouse.com/docs/operations/settings/settings#async_insert_max_data_size)，意味着我们基准里用的经典「成批同步插入」具有相似的性能特征。因此，单独测试异步插入是没必要的。

② [只有](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#clickhouse-native-vs-http-interface) HTTP 接口允许发送非 Native 格式，以及额外的压缩选项。

> 10k 行批大小的完整测试结果，可以看[这个链接](https://fastformats.clickhouse.com/#eyJmb3JtYXQiOnsiQXJyb3ciOnRydWUsIkFycm93U3RyZWFtIjp0cnVlLCJBdnJvIjp0cnVlLCJCU09ORWFjaFJvdyI6dHJ1ZSwiQ2FwblByb3RvIjp0cnVlLCJDU1YiOnRydWUsIkNTVldpdGhOYW1lcyI6dHJ1ZSwiQ1NWV2l0aE5hbWVzQW5kVHlwZXMiOnRydWUsIkN1c3RvbVNlcGFyYXRlZCI6dHJ1ZSwiQ3VzdG9tU2VwYXJhdGVkV2l0aE5hbWVzIjp0cnVlLCJDdXN0b21TZXBhcmF0ZWRXaXRoTmFtZXNBbmRUeXBlcyI6dHJ1ZSwiSlNPTiI6dHJ1ZSwiSlNPTkNvbHVtbnMiOnRydWUsIkpTT05Db2x1bW5zV2l0aE1ldGFkYXRhIjp0cnVlLCJKU09OQ29tcGFjdCI6dHJ1ZSwiSlNPTkNvbXBhY3RDb2x1bW5zIjp0cnVlLCJKU09OQ29tcGFjdEVhY2hSb3ciOnRydWUsIkpTT05Db21wYWN0RWFjaFJvd1dpdGhOYW1lcyI6dHJ1ZSwiSlNPTkNvbXBhY3RFYWNoUm93V2l0aE5hbWVzQW5kVHlwZXMiOnRydWUsIkpTT05Db21wYWN0U3RyaW5nc0VhY2hSb3ciOnRydWUsIkpTT05Db21wYWN0U3RyaW5nc0VhY2hSb3dXaXRoTmFtZXMiOnRydWUsIkpTT05Db21wYWN0U3RyaW5nc0VhY2hSb3dXaXRoTmFtZXNBbmRUeXBlcyI6dHJ1ZSwiSlNPTkVhY2hSb3ciOnRydWUsIkpTT05PYmplY3RFYWNoUm93Ijp0cnVlLCJKU09OU3RyaW5nc0VhY2hSb3ciOnRydWUsIk1zZ1BhY2siOnRydWUsIk5hdGl2ZSI6dHJ1ZSwiT1JDIjp0cnVlLCJQYXJxdWV0Ijp0cnVlLCJQcm90b2J1ZiI6dHJ1ZSwiUm93QmluYXJ5Ijp0cnVlLCJSb3dCaW5hcnlXaXRoTmFtZXMiOnRydWUsIlJvd0JpbmFyeVdpdGhOYW1lc0FuZFR5cGVzIjp0cnVlLCJUYWJTZXBhcmF0ZWQiOnRydWUsIlRhYlNlcGFyYXRlZFdpdGhOYW1lcyI6dHJ1ZSwiVGFiU2VwYXJhdGVkV2l0aE5hbWVzQW5kVHlwZXMiOnRydWUsIlRTS1YiOnRydWUsIlRTViI6dHJ1ZSwiVFNWV2l0aE5hbWVzIjp0cnVlLCJUU1ZXaXRoTmFtZXNBbmRUeXBlcyI6dHJ1ZSwiVmFsdWVzIjp0cnVlfSwiaW50ZXJmYWNlIjp7Imh0dHAiOnRydWUsIm5hdGl2ZSI6ZmFsc2V9LCJiYXRjaF9zaXplIjp7IjEwMDAwIjp0cnVlLCIxMDAwMDAiOmZhbHNlLCI1MDAwMDAiOmZhbHNlLCIxMDAwMDAwIjpmYWxzZX0sInByZXNvcnRlZCI6eyJmYWxzZSI6dHJ1ZSwidHJ1ZSI6dHJ1ZX0sImNvbXByZXNzaW9uIjp7Im5vbmUiOnRydWUsImx6NCI6dHJ1ZSwienN0ZCI6dHJ1ZX0sIm1ldHJpYyI6InNlcnZlci10aW1lIn0=)，它已在 FastFormats 在线看板上预筛好。

下图展示 8 种常见输入格式，顺序执行 1000 次、每次 10k 行的插入时，服务端接收并执行的总耗时。每种格式都用独立的运行分别发送以下形态的数据：

* 未压缩
* LZ4 压缩
* 预排序 + LZ4 压缩
* ZSTD 压缩
* 预排序 + ZSTD 压缩

除了总耗时（1000 次插入加起来的时间），我们还展示了服务端接收数据的总体积：

![8 种常见输入格式的总耗时与服务端接收体积](https://clickhouse.com/uploads/Blog_Formats_003_93c66d9a7e.png)

我们选择展示三种常见的二进制列式格式（Native、ArrowStream、Parquet）、一种二进制行式格式（RowBinary）、三种典型文本格式（TSV、CSV、JSONEachRow），以及一种 JSON 的二进制表示（BSONEachRow）。

在 10k 行批大小下，Native 格式不只是上图里最快的，而是所有被测格式里最快的。图上其他格式的相对排名，准确反映了它们在完整测试结果中的位置。

用 **Native** 格式加 LZ4 压缩接收完整数据集，服务端接收并摄入 [2.55 GiB](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_native_10000_unsorted_lz4.json#L23) 数据耗时 [131 秒](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_native_10000_unsorted_lz4.json#L29)。这意味着它

* 比 **ArrowStream** 快 **10%**（[146 秒](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_arrowstream_10000_unsorted_lz4.json#L29) / [2.93 GiB](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_arrowstream_10000_unsorted_lz4.json#L23)）
* 比 **RowBinary** 快 **18%**（[161 秒](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_rowbinary_10000_unsorted_lz4.json#L29) / [3.27 GiB](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_rowbinary_10000_unsorted_lz4.json#L23)）
* 比 **TSV** 快 **31%**（[190 秒](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_tsv_10000_unsorted_lz4.json#L29) / [4.22 GiB](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_tsv_10000_unsorted_lz4.json#L23)）
* 比 **Parquet** 快 **32%**（[192 秒](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_parquet_10000_unsorted_lz4.json#L29) / [2.77 GiB](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_parquet_10000_unsorted_lz4.json#L23)）
* 比 **CSV** 快 **36%**（[204 秒](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_csv_10000_unsorted_lz4.json#L29) / [4.32 GiB](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_csv_10000_unsorted_lz4.json#L23)）
* 比 **BSONEachRow** 快 **38%**（[210 秒](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_bsoneachrow_10000_unsorted_lz4.json#L29) / [4.65 GiB](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_bsoneachrow_10000_unsorted_lz4.json#L23)）
* 比 **JSONEachRow** 快 **51%**（[266 秒](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_jsoneachrow_10000_unsorted_lz4.json#L29) / [5.39 GiB](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_jsoneachrow_10000_unsorted_lz4.json#L23)）

> 我们推荐用 Native 格式做数据摄入。

只要目标表的 [DDL](https://clickhouse.com/docs/sql-reference/statements/create/table) 里不含依赖格式的查找（例如 JSON 路径查找）的 [MATERIALIZED](https://clickhouse.com/docs/sql-reference/statements/create/table#materialized) 或 [DEFAULT](https://clickhouse.com/docs/sql-reference/statements/create/table#default) 表达式，Native 格式就总是可以直接用来插入。

否则，能否使用它取决于客户端能不能在发送数据之前把这些值在客户端算出来、并指示服务端跳过计算——目前[只有](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#native-interface) clickhouse-client 支持这一点。

另外，不要混淆数据传输格式（例如 JSONEachRow）与目标表的列类型（例如 JSON）——它们是彼此独立的。例如在可观测性场景里，你可以采集 JSON 数据、以 Native 格式高效发送，并存进一个 [JSON](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse) 列。ClickHouse 的 [Go 客户端](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#support-matrix)可以把 JSON 对象序列化成 [Variant](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#building-block-1---variant-type) 或 [Dynamic](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#building-block-2---dynamic-type) 列，转成 Native 格式，并施加高效压缩。

> 💡 **译注**：这里点出的「传输格式 ≠ 列类型」是实践中最容易搞错的一处概念。JSONEachRow 描述的是网络上那一串字节长什么样，JSON 列描述的是数据落盘之后 ClickHouse 用什么结构存、能怎么查。两者可以自由组合：完全可以用 Native 传输、用 JSON 列存储，既拿到 Native 的解析速度，又拿到 JSON 列的动态路径查询能力。反过来说，如果仅仅因为目标是 JSON 列就坚持用 JSONEachRow 传输，等于主动放弃了 51% 的性能。

### 压缩的影响

`LZ4` 优先速度而非压缩率，因此非常适合快速网络传输，客户端与服务端的 CPU 开销都[极小](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#insert-efficiency-of-common-input-formats)。

`ZSTD` 在服务端解压依然轻量，压缩率更高，但解压所需的 CPU 比 `LZ4` [略多](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#insert-efficiency-of-common-input-formats)，而客户端压缩的计算开销则明显更大。

**Native** 格式在所有被测格式与编解码器组合中既最快、压缩率也最高，因此非常适合网络传输成本敏感的场景，比如跨区域流量会产生云厂商费用的情形。

未压缩时，服务端以 Native 格式摄入完整的 [5.60 GiB](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_native_10000_unsorted_no_compression.json#L23) 数据集需要 [150 秒](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_native_10000_unsorted_no_compression.json#L29)。客户端加 LZ4 压缩后，耗时降到 [131 秒](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_native_10000_unsorted_lz4.json#L29)、体积降到 [2.55 GiB](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_native_10000_unsorted_lz4.json#L23)——不到原来的一半。换成 ZSTD 后体积进一步降到 [1.69 GiB](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_native_10000_unsorted_zstd.json#L23)（再省 34%），但由于解压开销更高，服务端处理时间[增加](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_native_10000_unsorted_zstd.json#L29)了 10 秒，把网络效率带来的收益抵消掉了。不过在带宽较低的环境里，网络传输时间会成为主导因素，此时 ZSTD 仍可能带来整体提速。

**在我们的测试设置里，客户端与服务端位于同一云厂商区域。** 因此未压缩与压缩数据之间，服务端插入处理时间（[含](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_native_10000_unsorted_lz4.json#L41)数据传输）的差异相对温和。

> 如果网络传输成本是个顾虑，就用可用的最高压缩率，比如 ZSTD。否则 LZ4 是毫无疑问的选择——它用极小的开销减小数据体积，在任何情况下都能加快传输、缩短整体摄入时间。

### 预排序的影响

以预排序且压缩的形式传输数据有双重好处。预排序提升压缩效率，因为压缩在有序数据上更有效。此外预排序让服务端可以[跳过](https://github.com/ClickHouse/ClickHouse/blob/94ce8e95404e991521a5608cd9d636ff7269743d/src/Storages/MergeTree/MergeTreeDataWriter.cpp#L595)[排序步骤](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#clickhouse-insert-processing)，进一步缩短总处理时间。

> 预排序带来的整体性能提升可以感知，但不算戏剧性。

而且 ClickHouse 处理数据——包括排序——在并行上效率极高，往往比客户端侧的定制实现排得更快。我们建议只在额外代价很小（例如数据本来就接近有序）、且客户端有足够计算资源时才做预排序。

## 常见输入格式的插入效率

我们的基准用**单线程（单客户端）**、每种格式独立跑的受控插入[序列](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/ingest.sh#L181)来评估格式。

但在真实场景里，比如可观测性，往往是成百上千个客户端并发发送数据。为了评估负载下的表现，我们先分析上一节 8 种常见输入格式在单线程插入时的 CPU 与内存占用，然后用选定的格式评估并发插入性能。

下图展示上一节图表所对应测试运行中，每次插入的单服务端节点 CPU 与内存占用（99 分位）：

![8 种格式每次插入的 CPU 与内存占用（99 分位）](https://clickhouse.com/uploads/Blog_Formats_004_1a9d783907.png)

上图的排名与上一张略有不同，因为它是按低 CPU 与内存消耗排序，而不是按整体摄入速度。

**ArrowStream** 每次插入[比](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_arrowstream_10000_unsorted_lz4.json#L74) **Native** [略更省](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_native_10000_unsorted_lz4.json#L74)，**Parquet** [比](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_parquet_10000_unsorted_lz4.json#L74) **RowBinary** [更省](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_rowbinary_10000_unsorted_lz4.json#L74)。不过 Native 的压缩更好（见上一节），因此整体插入更快。

文本格式比 Native 慢 30–51%（见上一节），CPU 消耗也明显更高。以 LZ4 压缩的数据为例：

* **TSV**：[11%](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_tsv_10000_unsorted_lz4.json#L74) vs. Native：5.5% → **高 100%**
* **CSV**：[12%](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_csv_10000_unsorted_lz4.json#L74) vs. Native：5.5% → **高 118%**
* **JSONEachRow**：[17%](https://github.com/ClickHouse/FastFormats/blob/1705a83c301faf6657798b1077098c682202f98a/results/http_jsoneachrow_10000_unsorted_lz4.json#L74) vs. Native：5.5% → **高 209%**

这让它们在负载下不如 Native 理想，尤其是多个客户端并发发送时。正如[前面](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#insert-performance-of-common-input-formats)提到的，要把 JSON 数据高效插入 JSON 列并不需要 JSONEachRow——可以用 Native 格式代替。

### 压缩与预排序的影响

上图展示了客户端侧压缩与预排序在服务端的影响：主要体现为每次插入的 CPU 占用变化，对内存消耗的影响较小。LZ4 压缩带来轻微的 CPU 上升，ZSTD 压缩的影响更大一些——两者在数据未预排序时都更明显。

对某些格式，客户端压缩甚至**降低**了服务端 CPU 占用，因为接收数据量的下降抵消了额外的解压工作量。

如前所述，以预排序且压缩的形式传输数据有双重好处。预排序提升压缩效率，进一步减少服务端接收的数据量，同时让服务端[绕过](https://github.com/ClickHouse/ClickHouse/blob/94ce8e95404e991521a5608cd9d636ff7269743d/src/Storages/MergeTree/MergeTreeDataWriter.cpp#L595)[排序步骤](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#clickhouse-insert-processing)。

观察每次插入的服务端 CPU 与内存消耗可以确认：以 LZ4 压缩发送数据的影响可以忽略，而 ZSTD 压缩只带来适度的 CPU 上升。同时我们[已经展示](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#insert-performance-of-common-input-formats)了压缩带来的网络数据量显著下降，即使只用 LZ4 也是如此。以压缩且预排序的形式发送数据，会进一步提升服务端资源效率。

> 总的来说，我们仍然推荐用 Native 格式加压缩来摄入数据。

它在低资源占用、高压缩效率、极小服务端处理开销之间提供了最好的平衡——是所有被测格式中的首选。客户端预排序能进一步降低服务端 CPU 占用，但只在数据本来接近有序、且客户端计算资源充足时才推荐，因为 ClickHouse 往往比客户端排得更快。

### 并发客户端下的插入效率

到目前为止，我们分析的都是单客户端顺序执行的插入，用 [query_log](https://clickhouse.com/docs/operations/system-tables/query_log) 系统表[跟踪](https://github.com/ClickHouse/FastFormats/blob/main/metrics.sql)每次插入的 CPU 与内存占用。真实的 ClickHouse 负载往往涉及多个并发客户端——例如在可观测性场景里，成百上千个 agent 同时发送指标。

并发插入时跟踪服务端资源占用会复杂得多。单客户端插入可以从 query_log 里直接汇总每次插入的 CPU 与内存指标；而跨多个负载均衡节点的并发插入，在服务端处理发生重叠时，需要按服务端机器汇总资源消耗。此外，此前我们也排除了 [part 合并](https://clickhouse.com/docs/merges)这类后台任务以及一般性的后台资源占用。

为了评估负载下的表现，我们用 [metric_log](https://clickhouse.com/docs/operations/system-tables/metric_log) 系统表[跟踪](https://github.com/ClickHouse/FastFormats/blob/main/cpu_memory_usage-whole_service.sql)服务端整体 CPU 与内存占用。我们先[测量](https://github.com/ClickHouse/FastFormats/blob/c6457ff17be6016d7b59543b62ad332b6f382858/main_multi_threaded.sh#L22)了[基线](https://github.com/ClickHouse/FastFormats/blob/main/cpu_memory_usage-whole_service-baseline.sql)空闲负载，然后与用最快格式（Native + LZ4 压缩）、不同批大小做并发插入时的占用做对比：

![不同批大小与并发度下的服务端 CPU / 内存占用（99 分位）](https://clickhouse.com/uploads/Blog_Formats_005_f7b3536248.png)

上图展示每台服务端机器在 1、5、10 个并发客户端、不同批大小插入时的 CPU 与内存占用（99 分位，[含](https://github.com/ClickHouse/FastFormats/tree/c6457ff17be6016d7b59543b62ad332b6f382858/results/multi_threaded)后台合并）。这些是用测试机上的脚本[模拟](https://github.com/ClickHouse/FastFormats/blob/main/multi_threaded_ingest.sh#L71)的并发摄入序列。测试限制在 10 个客户端，以免 32 核客户端机器本身成为瓶颈，确保评估焦点始终在服务端。

如上图所示，CPU 与内存占用随并发客户端数量**亚线性**增长，批越大增长越陡。这是因为来自并发客户端的插入并非精确同时到达服务端，而较小的插入处理得[很快](https://github.com/ClickHouse/FastFormats/blob/c6457ff17be6016d7b59543b62ad332b6f382858/results/http_native_10000_unsorted_lz4.json#L38)。结果就是服务端处理只是偶尔重叠，CPU 与内存出现周期性尖峰，而不是稳定的线性增长：

![小插入下的周期性尖峰](https://clickhouse.com/uploads/Blog_Formats_006_ebdf28f9e0.png)

插入越大，服务端处理[越久](https://github.com/ClickHouse/FastFormats/blob/c6457ff17be6016d7b59543b62ad332b6f382858/results/http_native_1000000_unsorted_lz4.json#L38)，执行重叠的可能性就越大，CPU 与内存的增长也就越持续：

![大插入下更持续的资源增长](https://clickhouse.com/uploads/Blog_Formats_007_796691913c.png)

> 对小插入而言，CPU 与内存随并发客户端数量亚线性增长。随着插入体积与并发客户端数增加，资源占用增长更陡，在所有客户端的插入同时被处理时达到峰值，此时等于「单客户端占用 × 并发度」。

最后我们来分析批大小对服务端处理效率的影响。

## 批大小的影响

我们在[别处](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#data-needs-to-be-batched-for-optimal-performance)提到过——使用 ClickHouse 就像开一台高性能的一级方程式赛车。你有充沛的马力，也能跑到极速。但要发挥最大性能，你得在合适的时机换到足够高的挡位，并恰当地成批处理数据。下图说明了这一点：

![批大小与摄入耗时的关系](https://clickhouse.com/uploads/Blog_Formats_008_46a9b7912f.png)

上图展示用不同大小的插入（始终是 Native 格式、LZ4 压缩）从测试数据集摄入 1000 万行时的服务端总处理时间。

批越大，摄入效率显著提升，但代价是每次插入的资源占用更高：

* 在 **10k 行/次插入**（1000 万行需要 1000 次插入）时，总摄入耗时 [131 秒](https://github.com/ClickHouse/FastFormats/blob/c6457ff17be6016d7b59543b62ad332b6f382858/results/http_native_10000_unsorted_lz4.json#L29)。每次插入占 [32 MiB](https://github.com/ClickHouse/FastFormats/blob/c6457ff17be6016d7b59543b62ad332b6f382858/results/http_native_10000_unsorted_lz4.json#L71) 内存，CPU 占用 [5.5%](https://github.com/ClickHouse/FastFormats/blob/c6457ff17be6016d7b59543b62ad332b6f382858/results/http_native_10000_unsorted_lz4.json#L74)。
* 提高到 **100k 行/次插入**（100 次插入），摄入时间几乎减半到 [64 秒](https://github.com/ClickHouse/FastFormats/blob/c6457ff17be6016d7b59543b62ad332b6f382858/results/http_native_100000_unsorted_lz4.json#L29)，但每次插入的内存跳到 [254 MiB](https://github.com/ClickHouse/FastFormats/blob/c6457ff17be6016d7b59543b62ad332b6f382858/results/http_native_100000_unsorted_lz4.json#L71)，CPU 利用率升到 [44%](https://github.com/ClickHouse/FastFormats/blob/c6457ff17be6016d7b59543b62ad332b6f382858/results/http_native_100000_unsorted_lz4.json#L74)。
* 推到 **1M 行/次插入**（仅 10 次插入），摄入时间降到 [46 秒](https://github.com/ClickHouse/FastFormats/blob/c6457ff17be6016d7b59543b62ad332b6f382858/results/http_native_1000000_unsorted_lz4.json#L29)。但每次插入现在需要 [730 MiB](https://github.com/ClickHouse/FastFormats/blob/c6457ff17be6016d7b59543b62ad332b6f382858/results/http_native_1000000_unsorted_lz4.json#L71) 内存，CPU 占用升到 [456%](https://github.com/ClickHouse/FastFormats/blob/c6457ff17be6016d7b59543b62ad332b6f382858/results/http_native_1000000_unsorted_lz4.json#L74)，并行使用多个核心。

> 我们建议在可用内存与 CPU 允许的范围内把批开到尽可能大，同时考虑并发客户端数量与整体系统负载。优化批大小能显著提升摄入速度，但平衡资源约束才是维持稳定性能的关键。

既有已经把常见 ClickHouse 输入格式的性能与效率讲清楚、并做了演示，接下来我们看看 ClickHouse 客户端默认是如何优化插入的——大概比你预期的要多。

## ClickHouse 客户端的默认行为

ClickHouse 命令行客户端和各语言客户端会根据自身典型用例与所用接口，自动选择一个高效的输入格式（例如 Native）。下面两节详细探讨这两个接口。

### Native 接口

为了描绘 native 接口的能力边界，我们用 [clickhouse-client](https://clickhouse.com/docs/en/interfaces/cli)——它是最能发挥 native 接口全部潜力的客户端。

下图展示用 clickhouse-client 向 ClickHouse 服务端发送数据时的摄入处理：

![clickhouse-client 走 native 接口时的摄入流程](https://clickhouse.com/uploads/Blog_Formats_001_a0d69d766b.png)

clickhouse-client 只使用 [native 接口](https://clickhouse.com/docs/interfaces/tcp)，遵循[核心原则](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#client-side-tuning-options-for-inserts)：把工作卸载到客户端，让服务端效率最大化。它不发送原始数据（例如 TSV 或 JSON），而是 ① 先解析、③ 把输入转换成高效的 Native 格式，从而保证网络传输的[最佳压缩](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#insert-performance-of-common-input-formats)与服务端处理[开销最小](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#insert-performance-of-common-input-formats)。

由于 Native 格式与 MergeTree 表[共享](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#clickhouse-input-formats)同样的真实列式结构，摄入被简化成一次简单的 1:1 拷贝，把服务端第 ⑧ 步的转换开销降到最低。Native 是 native 接口唯一支持的格式。

此外 native 接口支持块级压缩与解压——clickhouse-client ④ 总是用 [LZ4（默认）或 ZSTD](https://clickhouse.com/docs/operations/settings/settings#network_compression_method) 压缩，并 ⑤ 以流式发送数据块，优化传输效率。

### 客户端侧计算 materialized 与 default 值

clickhouse-client 在任何情况下都会把输入数据自动转成 Native 格式，这需要额外的工程投入，也只有依靠 native 接口与服务端之间的高级通信机制才可能实现。

设想这样一个场景：往服务端上由下面这条 DDL 语句创建的表里插入数据：

```sql
CREATE TABLE test
(
  data JSON,
  c String MATERIALIZED data.b.c
)
ORDER BY();
```

要在第 ⑧ 步构建 MergeTree 表格式的数据块，ClickHouse 服务端需要访问原始的 JSON 输入。这是计算列 c 的 [MATERIALIZED](https://clickhouse.com/docs/sql-reference/statements/create/table#materialized) 值所必需的，而该值依赖于从 JSON 数据的嵌套路径 `b.c` 中提取。

为了解决这个问题，clickhouse-client 通过 native 接口从服务端取回目标表的 DDL 语句，然后把 MATERIALIZED（或 [DEFAULT](https://clickhouse.com/docs/sql-reference/statements/create/table#default)）值的计算从服务端第 ⑧ 步卸载到客户端第 ② 步。它还用 native 接口指示服务端跳过这些值的计算，从而用更高效的 Native 格式取代 JSON。通过在本地计算 materialized 与 default 值，客户端以最高效的格式发送完全准备好的数据：

![客户端侧完成 MATERIALIZED 计算后再以 Native 发送](https://clickhouse.com/uploads/Blog_Formats_010_437b47d697.png)

注意，目前只有 clickhouse-client 实现了客户端侧计算 MATERIALIZED 与 DEFAULT 值，从而始终使用 Native 格式。

> ClickHouse 服务端是为高效率与高速度而设计的，clickhouse-client 遵循同样的原则。native 接口支撑了各种优化插入的高级技巧，既能保证高效传输，又能把服务端处理降到最少。

### HTTP 接口

我们用 [curl](https://curl.se/) 作为客户端来演示 HTTP 接口：

![curl 走 HTTP 接口时的摄入流程](https://clickhouse.com/uploads/Blog_Formats_011_07446330be.png)

与 native 接口不同，[HTTP 接口](https://clickhouse.com/docs/interfaces/http)支持用任意受支持的输入格式发送数据，而不只是 Native。

为此 HTTP 接口支持 [FORMAT](https://clickhouse.com/docs/en/sql-reference/statements/insert-into) 子句，但不支持 [COMPRESSION](https://clickhouse.com/docs/en/sql-reference/statements/insert-into) 类型子句，也不会自动检测压缩。要为 HTTP 插入启用压缩，必须配合 [Content-Encoding 头](https://github.com/ClickHouse/FastFormats/blob/13fe23acc64d37e720f7d1f42c1651574b8d6e0c/ingest.sh#L64)使用 [HTTP 压缩](https://clickhouse.com/docs/en/interfaces/http#compression)。整个数据批次在传输前被整体压缩。

要注意的是，虽然 HTTP 接口也支持用 Native 格式发送数据，但它缺少客户端处理 MATERIALIZED 与 DEFAULT 值所需的高级通信机制——当目标表的 DDL 依赖 JSON 这类特定格式时就需要这些机制。native 接口允许取回表的 DDL 并指示服务端跳过这些值的计算，而 HTTP 接口不支持这类交互。因此使用 HTTP 的客户端无法总是自动把输入数据转换成 Native 格式。

> 在选择发送给服务端的输入格式方面，HTTP 接口比 native 接口更灵活。它还支持 LZ4 与 ZSTD 之外的额外压缩选项。

### 支持矩阵

前面几节我们用 `clickhouse-client` 演示 native 接口、用 `curl` 演示 HTTP 接口。除了这些命令行工具，各种[编程语言客户端](https://clickhouse.com/docs/integrations/language-clients)对每个接口的支持程度各不相同。下面的支持矩阵给出概览，为完整起见也列上了 clickhouse-client：

| 客户端 | Native 接口 | HTTP 接口 | 默认格式 | 自动转 Native | 压缩 | 预排序 |
|--------|:-----------:|:---------:|:--------:|:-------------:|:----:|:------:|
| [ClickHouse 命令行客户端](https://clickhouse.com/docs/en/interfaces/cli) | ✅ | - | Native | ✅ | ✅ | - |
| [C++](https://github.com/ClickHouse/clickhouse-cpp) | ✅ | - | Native | - | ✅ | - |
| [Go](https://clickhouse.com/docs/integrations/go) | ✅ | ✅ | Native | - | ✅ | - |
| [Java](https://clickhouse.com/docs/integrations/java/client-v2) | - | ✅ | RowBinary | - | ✅ | - |
| [Python](https://clickhouse.com/docs/integrations/python) | - | ✅ | Native | - | ✅ | - |
| [JavaScript](https://clickhouse.com/docs/integrations/javascript) | - | ✅ | JSON 系格式 | - | ✅ | - |
| [Rust](https://clickhouse.com/docs/integrations/rust) | 计划中 | ✅ | RowBinary，Native 计划中 | - | ✅ | - |

除 ClickHouse 命令行客户端之外，目前只有 C++ 和 Go 客户端支持 native 接口，Rust 的支持在计划中。除 C++ 之外的所有主要语言客户端都支持 HTTP 接口。

clickhouse-client 目前是最先进的客户端，完整使用 native 协议，包括自动把输入数据转换成 Native 格式，以及在客户端侧计算 MATERIALIZED 与 DEFAULT 值。

没有任何客户端会在传输前自动预排序数据。这必须手工实现，而手工实现可能还不如服务端的排序过程高效。

> 客户端能力取决于应用的典型负载形态。C++ 和 Go 这类语言常用于高吞吐插入，而 JavaScript 这类语言更多用于查询密集的应用。这个区别反映在各语言客户端的特性集合上。

## 总结

本文考察了 ClickHouse 的输入格式，找出服务端摄入最高效的选项。

客户端插入优化的一个关键原则是**把工作卸载到客户端，减少服务端处理**。影响最大的因素是**选择高效的输入格式**。基于 [FastFormats](https://fastformats.clickhouse.com/)——我们比较所有受支持格式摄入速度与资源效率的基准——我们发现：

* **Native 是最高效的格式**，在所有被测场景里都表现最好：最佳压缩率、低资源占用、极小的服务端处理开销。
* **压缩是必需的**。LZ4 以极小的 CPU 开销减小数据体积，提升传输速度与摄入耗时。如果网络传输成本敏感，ZSTD 提供更高压缩率，代价是额外的 CPU 开销。
* **预排序的影响中等**。但 ClickHouse 排序数据很高效，往往比客户端更快。如果数据本来就接近有序、且客户端资源允许，预排序是有益的。
* **批处理显著提升效率**。我们建议在内存与 CPU 允许范围内把批开到尽可能大，因为更大的批降低插入开销、提升吞吐。

ClickHouse 客户端通过选择契合自身典型用例的格式来优化效率，那些面向高吞吐插入设计的客户端会自动选择 Native。

---

## 总结

- **调参顺序别搞反。** 先换格式（Native），再开压缩（LZ4），再调批大小，最后才考虑预排序。反过来做，可能辛苦优化了 3% 的预排序收益，却放着 51% 的格式收益没拿。
- **Native 的优势来自结构对齐。** 它的列式布局与 MergeTree 表格式一致，服务端第 ⑧ 步几乎是 1:1 拷贝；JSONEachRow、TSV、CSV 都要现场解析成列，这就是那 30–51% 差距的来源。
- **压缩在低带宽环境下才真正兑现。** 同区域测试时压缩只带来温和收益，甚至 ZSTD 因解压更贵而变慢；跨区域或公网传输时，网络时间成为主导项，结论会反转。判断依据是「你的瓶颈在 CPU 还是在网络上」。
- **批大小是吞吐与资源的显式换算。** 10k → 1M 行/批，耗时 131 → 46 秒，但单次插入内存从 32 MiB 涨到 730 MiB、CPU 从 5.5% 涨到 456%。并发客户端越多，这个乘法越危险，必须按「单次占用 × 并发度」估算余量。
- **客户端能力差异是选型依据。** 需要客户端侧计算 `MATERIALIZED`/`DEFAULT`、又不想退回 JSON 传输，目前只有 `clickhouse-client` 能做到；Java/Rust 默认 RowBinary、JavaScript 默认 JSON 系格式，都需要自己在代码里显式指定 Native 才能拿到最好性能。
- **预排序基本可以跳过。** 没有客户端会自动做，手工实现在多数情况下还慢于 ClickHouse 的并行排序，只在数据接近有序时才值得。
