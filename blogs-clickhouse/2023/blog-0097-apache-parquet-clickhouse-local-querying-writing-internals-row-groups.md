# 深入 Apache Parquet 与 ClickHouse（下）：row group、压缩与并行读

> 原文标题：A Deep Dive into Apache Parquet with ClickHouse - Part 2
> 原文链接：https://clickhouse.com/blog/apache-parquet-clickhouse-local-querying-writing-internals-row-groups
> 发布日期：2023-04-27
> 原文作者：Dale McDiarmid

---

## 核心要点

- Parquet 文件是三级结构：**row group → column chunk → page**，写入时定下的 row group 行数直接决定了后续「能并行到什么程度」，也间接决定压缩率。
- 压缩实测（28.11 M 行房价数据）：Parquet 不压缩就已经只有 348 MB，比 CSV 不压缩的 3.5 GB 小一个量级；最好的组合是 Parquet + Brotli **174 MB**，比最优文本方案 CSV + BZIP2 的 233 MB 还小 30%。
- 速度上差距更大：CSV + BZIP2 写出要 **362.5 秒**，Parquet + Brotli 只要 **31.7 秒**，前者是后者的 11 倍多；而 Parquet + ZSTD 用 12.5 秒就拿到与 CSV + BZIP2 相近的体积。
- 并行读按 row group 切分：开 `input_format_parquet_preserve_order = 0` 后同一个 S3 文件上的查询从 **18.017 秒**降到 **8.428 秒**；而只有一个 row group 的文件要 **19.367 秒**，并行度等于白给。
- row group 的行数在写入那一刻就定死了，取 `min_insert_block_size_bytes`（默认 256 MB 未压缩）、`min_insert_block_size_rows`（默认 100 万）、`output_format_parquet_row_group_size`（默认 100 万行）三者的最小值；经验上单个 group 落在 **100 KB – 10 MB** 比较合理，太小会在 S3 上放大 GET 次数（每个 column chunk 一次），太大则内存占用高、并行度不足。
- ClickHouse 23.3 写 Parquet **默认用 LZ4**（不是 Arrow 默认的 Snappy），可用 `output_format_parquet_compression_method` 改；当时还不支持用设置控制列编码，Delta 编码这类针对整数的优化还用不上。

## 导读

这一篇接着上一篇，回答的是「同样是写 Parquet，为什么文件大小能差 20%，为什么有的文件读起来快十倍」。答案集中在 Parquet 的三级内部结构上：row group、column chunk、page。理解了这个结构，就能明白为什么 `INSERT INTO FUNCTION` 比 `FORMAT Parquet` 写出的文件更小，为什么 row group 数目要和核数对齐，为什么在 S3 上小 row group 会让账单变贵。作者给出了完整的压缩率与耗时对照表（Parquet / CSV / JSONEachRow × 8 种压缩算法），也给出了当时 ClickHouse 并行读的最新进展和边界——只有 `s3()` 和 `url()` 受益，`file()` 还要等后续版本。

---

## 引言

本篇是 Parquet 与 ClickHouse 系列的第二篇。这一篇我们更深入地探索 Parquet 格式，指出用 ClickHouse 读写文件时需要考虑的关键细节。对 Parquet 的老手，我们还会讨论写 Parquet 文件时可以做哪些优化来最大化压缩率，以及近期利用并行化优化读取性能的一些进展。

我们的示例继续使用英国房价数据集。它包含英格兰与威尔士自 1995 年至本文写作时的房产成交价数据。我们以 Parquet 格式把它分发在公开 s3 bucket `s3://datasets-documentation/uk-house-prices/parquet/` 中。读写本地与 S3 上的 Parquet 文件都用 ClickHouse Local。ClickHouse Local 是 ClickHouse 的一个易用版本，适合需要用 SQL 对本地与远端文件做快速处理、又不想装一整套数据库服务的开发者。最关键的是，ClickHouse Local 与 ClickHouse Server 共享同一套 Parquet 读写代码，所以这里的细节对两者都成立。更多细节见本系列的[上一篇](https://clickhouse.com/blog/apache-parquet-clickhouse-local-querying-writing)以及其他[近期专门](https://clickhouse.com/blog/extracting-converting-querying-local-files-with-sql-clickhouse-local)的内容。

## Parquet 格式概览

### 结构

理解 Parquet 文件格式能让用户在写文件时做出正确决策，而这些决策会直接影响压缩率和后续的读取性能。下面的描述是简化版，但对大多数用户足够。

Parquet 格式依赖三个层次相关的核心概念：**row group**、列 **chunk** 与 **page**。

从高层看，一个文件被切分成若干 **row group**。每个 row group 包含最多 N 行，这个 N 在写入时确定。每个 row group 内，每一列有一个 **chunk**——各自保存对应列的数据，这正是列式朝向的来源。理论上不同 column chunk 的行数可以不同，但为简化我们假设相同。这些 chunk 由 **page** 组成，原始数据就存在这些 data page 里。每个 data page 的最大大小理论上是可配置的，但目前 ClickHouse 并未暴露，用的是默认值 1 MB。数据块在写入前也会被压缩（见下文）。

下图把这些概念和逻辑结构可视化。为便于说明，我们假设 row group 大小为 6、共 11 行、每行 3 列，并假设 data page 大小使得每页稳定容纳 3 个值（第二个 row group 的每个 chunk 的最后一页除外）：

![Parquet 文件的三级结构示意](https://clickhouse.com/uploads/Parquet_Structure_f3825bde92.png)

page 有两类：data page 与 dictionary page。当对 data page 中的值应用[字典编码](https://parquet.apache.org/docs/file-format/data-pages/encodings/#dictionary-encoding-plain_dictionary--2-and-rle_dictionary--8)时，就会产生 dictionary page。对 ClickHouse 而言，写 Parquet 文件时这是默认开启的。对于已做字典编码的 data page，它们前面会是一个 dictionary page。这实际上意味着 dictionary page 与 data page 交替出现，如下图所示。[dictionary page 大小](https://arrow.apache.org/docs/python/generated/pyarrow.parquet.ParquetWriter.html)可以设上限，默认 1 MB。一旦超出，写入器就退回到[写包含原始值的 plain data page](https://parquet.apache.org/docs/file-format/data-pages/encodings/#a-nameplainaplain-plain--0)。

![dictionary page 与 data page 交替出现](https://clickhouse.com/uploads/data_page_1_4f71a9f2e9.png)

以上是 Parquet 格式的简化版。想深入理解的读者，我们推荐去读关于 [repetition level 与 definition level](https://blog.twitter.com/engineering/en_us/a/2013/dremel-made-simple-with-parquet)的内容，因为要完整理解 data page 如何处理 Array 与 Nested 类型以及 Null 值，这两个概念必不可少。

注意，虽然 Parquet 官方被描述为基于列，但 row group 的引入以及列的 chunk 被连续存储，使人们常把它称作混合（Hybrid）格式。这让格式的读者可以轻松实现下文描述的投影与下推。

{{< figure src="/images/posts/clickhouse/blog-0097-apache-parquet-clickhouse-local-querying-writing-internals-row-groups/01-layers.svg" caption="Parquet 的三级结构：文件由 row group 顺序排列，每个 row group 内每列一个 column chunk，chunk 再切成 data page / dictionary page；row group 定并行粒度，column chunk 定投影下推能省多少列，page 定压缩的基本单元。" >}}

## 元数据、投影与下推

除了存储数据值，Parquet 格式还包含[元数据](https://parquet.apache.org/docs/file-format/metadata/)。它写在[文件末尾](https://parquet.apache.org/docs/file-format/)的 footer 中，以便支持单遍写入（更高效），内容包含指回 row group、chunk 与 page 的引用。

![Parquet 文件布局：数据在前，元数据在文件末尾的 footer](https://clickhouse.com/uploads/parquet_metadata_04e1af45dc.png)

*图片来源：https://parquet.apache.org/docs/file-format/*

除了存储数据 schema，以及辅助解码的信息（例如 offset 取值与所用编码），Parquet 还包含查询引擎可以用来跳过 column chunk 的信息。读者被期望先读文件元数据，找出所有它感兴趣的 column chunk，然后才顺序读取那些真正需要的部分。这被称为**投影下推（projection pushdown）**，目的是最小化 I/O。

更进一步，row group 级别还可以带上描述每列最小值与最大值的统计信息。这让读者可以把这些信息与任意谓词（用 SQL 查询时即 WHERE 子句）对照，进一步跳过 column chunk。这种**谓词下推（predicate pushdown）**目前在 ClickHouse 中尚未实现，但已列入计划[[1][2][3]](https://github.com/ClickHouse/ClickHouse/issues/48725)。最后，官方规范还允许存在独立的元数据文件，引用多个 Parquet 文件（例如每列一个）。ClickHouse 目前不支持，但我们计划加上。

> 💡 **译注**：投影下推与谓词下推经常被混为一谈，但省的东西完全不同。投影下推省的是**列**——`SELECT avg(price)` 就只读 price 那一列的几个 chunk，因为数据本来就按列排在一起，跳过别的列几乎零成本。谓词下推省的是**行范围内的整块数据**——它靠 row group 里的 min/max 统计判断「这个 group 里不可能有 town='LONDON'」，于是整个 chunk 都不用读。前者 Parquet 天然支持、ClickHouse 已实现；后者需要引擎主动去读统计并对谓词做区间判断，所以 ClickHouse 当时还没做，也就是下文那个 28 倍差距的重要来源。

### 读写 row group

用 ClickHouse 写 Parquet 文件时，用户可能想控制写入的 row group 数量，以提高读时的并行度——详见「并行读」一节。截至本文写作时，如果想在写入时控制 row group 数量，我们建议用户使用 `INSERT INTO FUNCTION <file/s3>` 语法。这个语法的相关设置使得 row group 数量容易推算，其中每组的行数等于以下三者的最小值：

- [min_insert_block_size_bytes](https://clickhouse.com/docs/en/operations/settings/settings#min-insert-block-size-bytes) - 设置块中的最小字节数，更小的块会被压进更大的块。这实际上用字节数限制了行数。默认 256 MB（未压缩）。
- [min_insert_block_size_rows](https://clickhouse.com/docs/en/operations/settings/settings#min-insert-block-size-rows) - 传给 arrow 客户端的块中的最小行数，更小的块会被压进更大的块。默认 100 万。
- [output_format_parquet_row_group_size](https://clickhouse.com/docs/en/operations/settings/formats#output_format_parquet_row_group_size)。row group 的行数，默认 100 万。

用户可以根据总行数、平均行长和目标 row group 数量来调整这些值。

对于使用 `FORMAT` 子句的 `SELECT` 查询，例如 `SELECT * FROM uk_price_paid FORMAT Parquet`，以及 [`INTO OUTFILE`](https://clickhouse.com/docs/knowledgebase/file-export#using-into-outfile-clause) 子句，决定 group 大小的因素更复杂。最重要的是，这些做法往往会产生数量极多的 row group，可能对压缩率和读取性能产生负面影响。出于这些原因，我们目前建议使用 `INSERT INTO FUNCTION` 的做法。

这两种导出 Parquet 的方式的差异，会导致不同做法产出的文件大小不同，有效压缩率也不同。对从上一篇博文过来的读者，这解释了为什么不同查询产出的文件大小会变化——更小的 row group 压缩得没那么好。总体而言，我们建议用 `INSERT INTO FUNCTION <file/s3>` 写入，因为它采用更合理的默认值，并且让 row group 大小易于控制。在未来的版本中，我们计划消除行为上的不一致。

其他工具，以及写 Parquet 文件所用的官方 Apache Arrow 库（ClickHouse 使用的正是它），也允许配置 row group 数量。关于 row group 大小会如何影响读取性能，请继续往下读。

### 类型与编码

Parquet 是一种二进制格式，列值以特定类型存储，类型[要么是 boolean、数值（int32、int64、int96、float、double）、字节数组（binary），要么是定长二进制](https://parquet.apache.org/docs/file-format/types/)。这些原始类型可以被附注信息，说明应当如何解释它们，从而构成 String、Enum 这类「逻辑类型」。例如逻辑 String 类型被编码在字节数组里，并带一条指明 UTF8 编码的附注。更多细节见[这里](https://github.com/apache/parquet-format/blob/master/LogicalTypes.md)。

自诞生以来，Parquet 有过多项扩展，尤其是在数据如何被编码方面。包括：

* **字典编码**为某列所有不重复的值构建一本字典，用该值在字典中的下标替换原始值。这对低基数（low cardinality）列尤其有效，并有助于在不同列类型上给出一致的性能。它可以应用于数值类型和基于字节数组的类型。
* [字典编码](https://en.wikipedia.org/wiki/Dictionary_coder)的值、boolean，以及 repetition level 与 definition level 都用 [Run Length Encoding](https://en.wikipedia.org/wiki/Run-length_encoding)（RLE）。它把连续重复的值替换为一次出现加一个表示重复次数的数字，从而压缩列。这种情况下，相同值连续出现越多，压缩率越高。因此列的基数也直接影响压缩效率。注意这里的 RLE 与 [Bit Packing](https://parquet.apache.org/docs/file-format/data-pages/encodings/#a-namerlearun-length-encoding--bit-packing-hybrid-rle--3) 结合使用，以最小化存储所需的位数。
* [Delta 编码](https://parquet.apache.org/docs/file-format/data-pages/encodings/#a-namedeltaencadelta-encoding-delta_binary_packed--5)可以应用于整数值。这种情况下存的是值之间的差值而非真实值（第一个值除外）。当相邻值变化很小或恒定（例如毫秒精度的 DateTime）时尤其有效，因为差值占用的位数更少。
* 现在还可用其他编码技术，包括 [Byte Stream Split](https://parquet.apache.org/docs/file-format/data-pages/encodings/#a-namedeltaencadelta-encoding-delta_binary_packed--5)。

目前 ClickHouse 写 Parquet 文件时使用默认编码，即默认启用字典编码。列的编码无法通过设置控制，因此整数还不能用 Delta 编码，不过这被列为未来改进的一部分（见下文）。

读的时候 Parquet 类型必须转换成 ClickHouse 类型，写的时候反之。受支持的 Parquet 逻辑类型及其对应的 ClickHouse 类型的完整清单见[这里](https://clickhouse.com/docs/en/interfaces/formats#data-types-matching-parquet)，其中还有一些[待实现](https://github.com/ClickHouse/ClickHouse/issues/40580)。

#### 字符串

由 ClickHouse 写出的文件，字符串同样使用原始类型 `BYTE_ARRAY`。如果你打算之后再用 ClickHouse 读这些文件，这就够了，因为它与我们内部对[字符串的表示](https://clickhouse.com/docs/en/sql-reference/data-types/string#encodings)一致——字节按原样存储（另有若干变体函数假定字符串包含一组表示 UTF-8 编码文本的字节，例如 [lengthUTF8](https://clickhouse.com/docs/en/sql-reference/functions/string-functions#lengthutf8)）。然而某些应用可能要求字符串用[逻辑类型 String](https://github.com/apache/parquet-format/blob/master/LogicalTypes.md#string-types) 表示。这些情况下，可以在写文件前设置 `output_format_parquet_string_as_string=1`。

#### 枚举

得益于[近期的改进](https://github.com/ClickHouse/ClickHouse/pull/48126)，在未来版本的 ClickHouse 中，ClickHouse 的 Enum 写 Parquet 文件时会被序列化为 Int8/Int16（把它们写成字符串的支持尚在等待中）。反过来，读文件时这些整数类型可以被转换成 ClickHouse 的 Enum。Parquet 文件中的字符串在可能时也会被转换成 ClickHouse 的 Enum。[Parquet 的 Enum](https://github.com/apache/parquet-format/blob/master/LogicalTypes.md#enum) 可以被读成字符串，或读成兼容的 ClickHouse Enum。

### 检查 Parquet 元数据

要检查 Parquet 文件的结构，用户过去需要用 [parquet-tools](https://github.com/ktrueda/parquet-tools) 这类第三方工具。随着 ClickHouse 22.4 版本的到来，用户用一条简单查询就能拿到这些元数据，这要归功于 [ParquetMetadata](https://clickhouse.com/docs/en/sql-reference/formats#parquetmetadata-data-format-parquet-metadata) 输入格式的[加入](https://github.com/ClickHouse/ClickHouse/pull/48911)。下面我们用它查询房价 Parquet 文件的元数据，输出为单行。为便于阅读，我们还指定了输出格式 `PrettyJSONEachRow`（同样是 [22.4 的新增](https://github.com/ClickHouse/ClickHouse/pull/48898)），并且只展示元数据的一个片段。注意输出里包含了 row group 数量、所用编码，以及列统计信息（如大小与压缩率）。

```bash
./clickhouse local --query "SELECT * FROM file('house_prices.parquet', ParquetMetadata) FORMAT PrettyJSONEachRow"
```
```sql
{
   "num_columns": "14",
   "num_rows": "28113076",
   "num_row_groups": "53",
   "format_version": "2.6",
   "metadata_size": "65503",
   "total_uncompressed_size": "365131681",
   "total_compressed_size": "255323648",
   "columns": [
       {
           "name": "price",
           "path": "price",
           "max_definition_level": "0",
           "max_repetition_level": "0",
           "physical_type": "INT32",
           "logical_type": "Int(bitWidth=32, isSigned=false)",
           "compression": "LZ4",
           "total_uncompressed_size": "53870143",
           "total_compressed_size": "54070424",
           "space_saved": "-0.3718%",
           "encodings": [
               "RLE_DICTIONARY",
               "PLAIN",
               "RLE"
           ]
       },
       ...
   ],
   "row_groups": [
       {
           "num_columns": "14",
           "num_rows": "1000000",
           "total_uncompressed_size": "10911703",
           "total_compressed_size": "8395071",
           "columns": [
               {
                   "name": "price",
                   "path": "price",
                   "total_compressed_size": "1823285",
                   "total_uncompressed_size": "1816162",
                   "have_statistics": 1,
                   "statistics": {
                       "num_values": "1000000",
                       "null_count": "0",
                       "distinct_count": null,
                       "min": "50",
                       "max": "6250000"
                   }
               },
               ...
           ]
       },
       ...
   ]
}
```

## 压缩

相对于其他交换格式，Parquet 的压缩率非常好。下面用我们的[房价数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)做说明：在各自默认设置下，对比 CSV、行分隔 JSON 与使用不同压缩技术的 Parquet 的文件大小。这个示例中我们导出时不带 `ORDER BY` 子句，依赖 ClickHouse 的自然顺序（随机、不确定），使用 ClickHouse Local 与 [file 函数](https://clickhouse.com/docs/en/sql-reference/table-functions/file)。

```sql
INSERT INTO FUNCTION file('house_prices.<format>.<compression>') SELECT * FROM uk_price_paid
```

> **Note**：不要在 parquet 格式后面再加压缩扩展名，例如 `house_prices.parquet.gzip`。这会导致 Parquet 文件写出之后被再次压缩——纯属不必要的开销，收益几乎为零。

| **压缩（级别）** 	|    **CSV**    	| **JSONEachRow** 	|  **Parquet**  	|
|-------------------------	|:-------------:	|:---------------:	|:-------------:	|
|           None          	|     3.5 GB    	|      6.9 GB     	|     348 MB    	|
|         LZ4 (1)         	|     459 MB    	|      493 MB     	|     244 MB    	|
|         GZIP (6)        	|     417 MB    	|      481 MB     	|     183 MB    	|
|         ZSTD (1)        	|     388 MB    	|      434 MB     	|     196 MB    	|
|          Snappy         	| Not Supported 	|  Not Supported  	|     241 MB    	|
|          XZ (6)         	|     321 MB    	|      321 MB     	| Not Supported 	|
|        BZIP2 (6)        	|     233 MB    	|      248 MB     	| Not Supported 	|
|        Brotli (1)       	|     360 MB    	|      400 MB     	|   **174 MB**  	|


如表中所示，即便不压缩，Parquet 也只比最好的文本方案 CSV + BZIP2 大 40%。用 Brotli 压缩后，Parquet 比这份压缩后的 CSV 还小 30%。虽然 BZIP2 在文本格式上取得最好的压缩率，但这种压缩方式也慢得多。下面的表格展示了上述操作的耗时（3 次中最快的一次）。虽然这取决于 ClickHouse 实现与硬件（Mac Pro 2021），Parquet 的写入速度与所有压缩后的文本格式相当，压缩开销极小。与用 BZIP2 的 CSV 相比，Parquet 的最佳压缩（Brotli）快了将近 10 倍。这种压缩技术用在 Parquet 上比用在其他格式上慢一倍，而 ZSTD 与 GZIP 能以超过 25 倍的速度提供与 CSV + BZIP2 相近的压缩率。尽管 Parquet 编码目前是单线程的（文本格式化不是），这个格式在写入性能上仍然表现不错。我们预期未来把 Parquet 编码并行化，会对这些写入耗时产生显著影响。


| 压缩（级别） 	|      CSV      	|  JSONEachRow  	|    Parquet    	|
|:-------------------:	|:-------------:	|:-------------:	|:-------------:	|
|         None        	|     2.14 s    	|     4.68 s    	|    11.78 s    	|
|       LZ4 (1)       	|     16.6 s    	|     24.4 s    	|     12.4 s    	|
|       GZIP (6)      	|     14.1 s    	|     19.6 s    	|    17.56 s    	|
|       ZSTD (1)      	|     6.5 s     	|     11.3 s    	|     12.5 s    	|
|        Snappy       	| Not Supported 	| Not Supported 	|     12.3 s    	|
|        XZ (6)       	|     176 s     	|     173 s     	| Not Supported 	|
|      BZIP2 (6)      	|    362.5 s    	|    837.8 s    	| Not Supported 	|
|      Brotli (1)     	|     14.8 s    	|     23.7 s    	|     31.7 s    	|


注意：默认情况下（23.3），[ClickHouse 压缩 Parquet 文件时使用 LZ4](https://clickhouse.com/blog/lz4-compression-in-clickhouse)（不过考虑到与 Spark 等工具的兼容性，这[可能会变](https://github.com/ClickHouse/ClickHouse/issues/49141)）。这与 Apache Arrow 默认的 Snappy 不同，可以通过设置 [`output_format_parquet_compression_method`](https://clickhouse.com/docs/en/operations/settings/formats#output_format_parquet_compression_method) 修改。

```sql
INSERT INTO FUNCTION file('house_prices.native.zst') SELECT *
FROM uk_price_paid
```
```bash
-rw-r--r--   1 dalemcdiarmid  wheel   189M 26 Apr 14:44 house_prices.native.zst
```

### 排序数据

眼尖的读者可能已经注意到，RLE 编码依赖相邻值。从逻辑上说，只要在写入时用 `ORDER BY` 查询子句给数据排序，这种压缩技术就能得到改善。但若从一张表中写出大量行，这种做法有它的局限——任意排序顺序会受内存限制：用于排序的内存与待排序数据量成正比。这种情况下用户有几个选项：

* 使用设置 `max_bytes_before_external_sort`。若设为 0（默认），外排被禁用。若启用，当待排序的数据量达到指定的字节数时，已收集的数据会被排序并落盘到临时文件。这会比内存排序慢得多。这个值应当保守设置，并小于 `max_memory_usage`。
* 如果 `ORDER BY` 表达式的前缀与表的排序键重合，可以用 `optimize_read_in_order` 设置。它默认开启，意味着利用数据的既有顺序，从而避免内存问题。注意禁用此设置也有性能收益，特别是对于带大 LIMIT、且需要读到很多行才匹配 WHERE 条件的查询。

多数情况下，ClickHouse 表的排序（通过建表时的 ORDER BY 子句）已经为查询性能和压缩做过优化。方案 2 往往有意义并能立刻见效，但效果因情况而异。用户也可以用前面展示的方式检查 Parquet 元数据，找出压缩得不好的列，作为 ORDER BY 子句的候选。当列顺序把低基数的键放在 ORDER BY 前面时，压缩率可能达到最优（[与 ClickHouse 类似](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#ordering-key-columns-efficiently)），因为这保证了最长的不重复值连续序列。

用英国房价表的 `ORDER BY` 键 `(postcode1, postcode2, addr1, addr2)`，我们用 GZIP 重做一次 Parquet 导出。这让 parquet 文件缩小约 20% 至 148 MB，代价是写入性能。我们同样可以用新的 `ParquetMetadata` 查看每列的压缩情况——下面我们给出排序前后 postcode1 列的差异。注意这一列未压缩后的大小大幅下降。

```sql
INSERT INTO FUNCTION file('house_prices-ordered.parquet') SELECT *
FROM uk_price_paid
ORDER BY
	postcode1 ASC,
	postcode2 ASC,
	addr1 ASC,
	addr2 ASC

0 rows in set. Elapsed: 38.812 sec. Processed 28.11 million rows, 2.68 GB (724.34 thousand rows/s., 69.07 MB/s.)
```

```bash
-rw-r--r--  1 dalemcdiarmid  wheel   148M 26 Apr 13:42 house_prices-ordered.parquet
-rw-r--r--  1 dalemcdiarmid  wheel   183M 26 Apr 13:44 house_prices.parquet
```

```bash
./clickhouse local --query "SELECT * FROM file('house_prices.parquet', ParquetMetadata) FORMAT PrettyJSONEachRow"
```
```json
{
  "num_columns": "14",
  "num_rows": "28113076",
  "num_row_groups": "53",
  "format_version": "2.6",
  "metadata_size": "65030",
  "total_uncompressed_size": "365131618",
  "total_compressed_size": "191777958",
  "columns": [{
     "name": "postcode1",
     "path": "postcode1",
     "max_definition_level": "0",
     "max_repetition_level": "0",
     "physical_type": "BYTE_ARRAY",
     "logical_type": "None",
     "compression": "GZIP",
     "total_uncompressed_size": "191694",
     "total_compressed_size": "105224",
     "space_saved": "45.11%",
     "encodings": [
       "RLE_DICTIONARY",
       "PLAIN",
       "RLE"
     ]
    },
```
```sql
INSERT INTO FUNCTION file('house_prices-ordered.parquet') SELECT *
FROM uk_price_paid
ORDER BY
	postcode1 ASC,
	postcode2 ASC,
	addr1 ASC,
	addr2 ASC
```
```bash
./clickhouse local --query "SELECT * FROM file('house_prices-ordered.parquet', ParquetMetadata) FORMAT PrettyJSONEachRow"
```
```json
{
  "num_columns": "14",
  "num_rows": "28113076",
  "num_row_groups": "51",
  "format_version": "2.6",
  "metadata_size": "62305",
  "total_uncompressed_size": "241299186",
  "total_compressed_size": "155551987",
  "columns": [
  {
     "name": "postcode1",
     "path": "postcode1",
     "max_definition_level": "0",
     "max_repetition_level": "0",
     "physical_type": "BYTE_ARRAY",
     "logical_type": "None",
     "compression": "GZIP",
     "total_uncompressed_size": "29917",
     "total_compressed_size": "19563",
     "space_saved": "34.61%",
     "encodings": [
       "RLE_DICTIONARY",
       "PLAIN",
       "RLE"
     ]
},
```

## 并行读

历史上，ClickHouse 读取 Parquet 文件是顺序操作。这限制了性能，并要求用户自己把 Parquet 文件拆开来并行读——当路径里给了 glob 模式时，ClickHouse 会在一组文件之间并行。下面用 ClickHouse Local 对比「单个文件」与「29 个文件（按年分区）」上的均价按年计算，展示这个差异。这里所有文件都用 GZIP、按前面给出的 ORDER BY 键写入，我们取 3 次中最快的一次。

```sql
SELECT
	toYear(toDate(date)) AS year,
	round(avg(price)) AS price,
	bar(price, 0, 1000000, 80)
FROM file('house_prices.parquet')
GROUP BY year
ORDER BY year ASC


┌─year─┬──price─┬─bar(round(avg(price)), 0, 1000000, 80)─┐
│ 1995 │  67937 │ █████▍                             	 │
│ 1996 │  71513 │ █████▋                             	 │
│ 1997 │  78538 │ ██████▎                            	 │
│ 1998 │  85443 │ ██████▊                            	 │
│ 1999 │  96040 │ ███████▋                           	 │
│ 2000 │ 107490 │ ████████▌                          	 │
│ 2001 │ 118892 │ █████████▌                         	 │
│ 2002 │ 137957 │ ███████████                        	 │
│ 2003 │ 155895 │ ████████████▍                      	 │
│ 2004 │ 178891 │ ██████████████▎                     	 │
│ 2005 │ 189361 │ ███████████████▏                   	 │
│ 2006 │ 203533 │ ████████████████▎                  	 │
│ 2007 │ 219376 │ █████████████████▌                 	 │
│ 2008 │ 217043 │ █████████████████▎                 	 │
│ 2009 │ 213423 │ █████████████████                  	 │
│ 2010 │ 236115 │ ██████████████████▉                	 │
│ 2011 │ 232807 │ ██████████████████▌                	 │
│ 2012 │ 238385 │ ███████████████████                	 │
│ 2013 │ 256926 │ ████████████████████▌              	 │
│ 2014 │ 280024 │ ██████████████████████▍            	 │
│ 2015 │ 297285 │ ███████████████████████▊           	 │
│ 2016 │ 313548 │ █████████████████████████          	 │
│ 2017 │ 346521 │ ███████████████████████████▋       	 │
│ 2018 │ 351037 │ ████████████████████████████       	 │
│ 2019 │ 352769 │ ████████████████████████████▏      	 │
│ 2020 │ 377149 │ ██████████████████████████████▏    	 │
│ 2021 │ 383034 │ ██████████████████████████████▋    	 │
│ 2022 │ 391590 │ ███████████████████████████████▎   	 │
│ 2023 │ 365523 │ █████████████████████████████▏     	 │
└──────┴────────┴────────────────────────────────────────┘

29 rows in set. Elapsed: 0.182 sec. Processed 14.75 million rows, 118.03 MB (81.18 million rows/s., 649.41 MB/s.)

SELECT
	toYear(toDate(date)) AS year,
	round(avg(price)) AS price,
	bar(price, 0, 1000000, 80)
FROM file('house_prices_*.parquet')
GROUP BY year
ORDER BY year ASC

…

29 rows in set. Elapsed: 0.116 sec. Processed 26.83 million rows, 214.63 MB (232.17 million rows/s., 1.86 GB/s.)
```

这里的示例用的是 file 函数，但这同样适用于 s3 等其他表函数（尽管这里会有别的因素——见「关于 S3 的一点补充」）。在更大的文件上，这个差异会更明显。

幸运的是，近期把这项工作并行化的进展显著提升了性能（尽管还能做更多——见「未来工作」）。这些改进目前只对 s3 与 url 函数有效，并且**代表着并行化方面的最初努力**。未来版本的 ClickHouse 会并行读取与解码单个 Parquet 文件，包括对 file 函数，线程数由设置 `max_threads` 控制（默认等于 CPU 核数）。下面我们用上面的查询去查单个 Parquet 文件，以凸显改动前后性能的差异。注意这些文件在 s3 上，这个近期改进才适用：

```sql
SELECT
	toYear(toDate(date)) AS year,
	round(avg(price)) AS price,
	bar(price, 0, 1000000, 80)
FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/uk-house-prices/parquet/house_prices_all.parquet')
GROUP BY year
ORDER BY year ASC

29 rows in set. Elapsed: 18.017 sec. Processed 28.11 million rows, 224.90 MB (1.56 million rows/s., 12.48 MB/s.)

//with changes

SET input_format_parquet_preserve_order = 0

SELECT
	toYear(toDate(date)) AS year,
	round(avg(price)) AS price,
	bar(price, 0, 1000000, 80)
FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/uk-house-prices/parquet/house_prices_all.parquet')
GROUP BY year
ORDER BY year ASC

29 rows in set. Elapsed: 8.428 sec. Processed 26.69 million rows, 213.49 MB (3.17 million rows/s., 25.33 MB/s.)
```

如表中所示，这里的性能有了显著改善。

### row group 的重要性

这里的并行是在 row group 级别实现的。虽然实现细节可能变化、还会有进一步改进，这个改进为每个 row group 分配一个线程，由它负责读取和解码。为避免过多的内存消耗，`input_format_parquet_max_block_size` 控制每个线程一次解码多少、因而决定了内存中持有多少未压缩数据。能控制这一点，对高压缩率数据或线程很多（可能导致高内存占用）的场景很有用。

鉴于并行目前是在 row group 级别完成的，用户可能需要考虑文件中的 row group 数量。如前所示，可以用 ClickHouse Local 确定 row group 数量：

```bash
clickhouse@dclickhouse % ./clickhouse local --query "SELECT num_row_groups FROM file('house_prices.parquet', ParquetMetadata)"
53
```

关于写 Parquet 文件时如何用设置控制 row group 数量，见前面章节。

因此，要想完全并行，**row group 的数量至少要和核数一样多**。下面我们查询一个只有单个 row group 的 `house_price.parquet` 版本——它怎么造出来的见[这里](https://gist.github.com/gingerwizard/80e60c61ee7d0623003a688f21e17a14)。注意对查询性能的影响。

```sql
SET input_format_parquet_preserve_order = 0
SELECT
	toYear(toDate(date)) AS year,
	round(avg(price)) AS price,
	bar(price, 0, 1000000, 80)
FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/uk-house-prices/parquet/house_prices-1-row-group.parquet')
GROUP BY year
ORDER BY year ASC

29 rows in set. Elapsed: 19.367 sec. Processed 26.64 million rows, 213.12 MB (1.05 million rows/s., 8.40 MB/s.)
```

反过来说，远超核数的 row group 数量也很可能损害性能。这可能引发大量极小的读，让 IO 延迟相对于实际解码工作占比升高。如果只读少数几列，由于读的碎片化，这会最明显。当选择所有列时可以缓解，因为相邻的读会被合并。这些行为在通过 s3 与 url 函数读取时最明显（见「关于 S3 的一点补充」）。因此需要在并行解码与高效读取之间取得平衡。row group 大小落在 100 KB 到 10 MB 之间可以认为是合理区间。经过进一步测试，我们希望这里的建议能变得更具体。

ClickHouse 会把正在读的每个 row group 的压缩数据保留在内存中（未压缩数据则是 `线程数 × input_format_parquet_max_block_size`）。因此大 row group 会占用大量内存，尤其在高线程数读取时。总之，默认值通常是合理的，但对于核数很多的机器或内存紧张的环境，用户可以考虑让 row group 数量更高一些，并让其大小与可用内存和线程数相匹配。如果是在读文件，内存紧张或要调大 `max_threads` 时，请考虑内存开销。

最后注意，我们前面设置了 `input_format_parquet_preserve_order = 0`。其默认值 1 是为向后兼容，保证数据按原始顺序返回，也就是一次一个 row group。这限制了可并行的工作量。这一点后续可能变化，但目前要拿到最大收益，必须做这个行为改变。

{{< figure src="/images/posts/clickhouse/blog-0097-apache-parquet-clickhouse-local-querying-writing-internals-row-groups/02-compare.svg" caption="row group 数量的两侧代价：太少则并行度封顶（单 group 文件 19.367 秒，与不并行的 18.017 秒几乎无差），太多则读被切成大量小请求、IO 延迟与 S3 GET 次数上升；100 KB–10 MB 是文中给的合理落点。" >}}

### 关于 S3 的一点补充

虽然并行读取 Parquet 文件为查询带来可观的改善，其他因素也可能影响用户实际感受到的绝对查询时间。如果查询的是 S3 上的数据，多文件仍然带来显著好处。例如，[s3Cluster](https://clickhouse.com/docs/en/sql-reference/table-functions/s3Cluster) 函数需要多个文件才能把读分散到集群所有节点——发起节点先与集群中所有节点建立连接，然后动态分派每个匹配 glob 模式的文件。这提升了并行度和性能。你服务器实例的区域邻近性与网络吞吐也很可能显著影响查询性能。

我们前面提到过小 row group（因而小 column chunk）对读取性能的影响。这也可能影响 S3 的费用。从 S3 请求数据时，每个 column chunk 会发起一次 GET 请求。因此更大的 row group 大小应当减少 column chunk 数量，从而减少 GET 请求，可能降低成本。同样，当请求连续的列时可以缓解，因为请求会被合并；这一点需要与并行解码的潜力相权衡。用户需要实验来优化成本/性能。

## 多文件与数据湖格式

Parquet 已经确立为数据湖的首选数据文件格式，但「表」通常表现为 bucket 或文件夹里的一组文件。虽然 ClickHouse 可以读取目录中的多个 Parquet 文件，这通常只够做临时查询。管理大数据集会变得笨重，而且意味着 ClickHouse 这类工具提供的表抽象充其量是松散的，不支持 schema 演进，也没有写一致性。对 ClickHouse 而言最关键的是，这种做法依赖文件列举操作——在 s3 这类对象存储上可能很昂贵。过滤数据需要把所有数据打开读取，除了用 glob 模式按命名规则做有限的文件裁减之外别无他法。

Apache Iceberg 这类现代数据格式，目标是以开放、可访问的方式把类 SQL 表的能力带给数据湖中的文件，从而解决这些挑战，包括以下特性：

* schema 演进，追踪表随时间的变化
* 能够为数据创建定义特定版本的快照。这些版本可以被查询，让用户在世代之间「时间旅行」。
* 支持快速回滚到之前的数据版本
* 自动分区文件以辅助过滤——历史上用户需要手工完成这件易错的事，并在多次更新之间维护它。
* 元数据，供查询引擎用于高级的规划与过滤。

这些表能力通常由 manifest 文件提供。这些 manifest 维护底层数据文件的历史，并完整描述其 schema、分区与文件信息。这层抽象支撑了不可变快照，并以高效组织的层级结构追踪表随时间的全部变化。

关于这些文件格式以及如何与 ClickHouse 配合使用，我们留待后续博文探讨。敬请关注。

## 结论与未来工作

这篇博文详细探讨了 Parquet 格式，以及用 ClickHouse 读写文件时重要的设置与考量。我们也重点介绍了并行化方面的近期进展。我们会持续演进并改进对 Parquet 的支持，计划中的可能改进包括但不限于：

* 把元数据用于任意 `WHERE` 子句中的条件，可能大幅提升含范围条件（例如日期过滤）的查询性能。这些元数据也可以用来改进[特定的聚合函数，例如 count](https://github.com/ClickHouse/ClickHouse/issues/44334)。
* 写 Parquet 文件时，我们目前不允许用户控制列所用的编码，而是用合理的默认值。未来的改进会让我们能用上其他压缩技术，例如对日期时间与数值做 Delta 编码，或对特定列关掉字典编码。
* Arrow API 在[写文件](https://arrow.apache.org/docs/python/generated/pyarrow.parquet.ParquetWriter.html)时暴露了若干设置，包括限制字典大小的能力。我们欢迎用户提出哪些值得对外暴露。
* 并行读取是一项持续的工作，还有多项底层改进可做[[1](https://github.com/ClickHouse/ClickHouse/pull/47964)][[2](https://github.com/ClickHouse/ClickHouse/pull/49121)]。我们预期把编码并行化会对写入性能产生显著影响。
* 我们对 Parquet 的支持在不断改进。除了处理本文提到的一些行为不一致，我们还计划其他改进，例如改进逻辑类型支持 [[1]](https://github.com/ClickHouse/ClickHouse/issues/40580)，以及确保 Null 列被正确识别 [[2]](https://github.com/ClickHouse/ClickHouse/issues/46703)。

关于 Parquet 进展的最新信息，我们推荐月度发布网络研讨会与博客，或者[直接盯 issue](https://github.com/ClickHouse/ClickHouse/issues?q=is%3Aissue+is%3Aopen+Parquet+label%3Afeature)。

---

## 总结

- **三级结构决定三件事**：row group 决定并行粒度与内存占用，column chunk 决定投影下推能跳过多少列，page 决定压缩的基本单元（ClickHouse 默认 1 MB 一页）。调优时先想清楚要动哪一级，否则参数会互相打架。
- **写文件一律优先 `INSERT INTO FUNCTION`**：它的 row group 行数由 `min_insert_block_size_bytes`（256 MB）、`min_insert_block_size_rows`（100 万）、`output_format_parquet_row_group_size`（100 万行）三者取最小来推算，可控；`FORMAT Parquet` 与 `INTO OUTFILE` 会切出过多 row group，压缩率和读性能都受损。
- **压缩要按「体积 + 耗时」一起看**：Parquet + Brotli 体积最小（174 MB）但要 31.7 秒；Parquet + ZSTD 用 12.5 秒换来 196 MB，是更均衡的默认选择；CSV + BZIP2 的 233 MB 需要 362.5 秒，慢一个数量级。
- **写之前先排序**：RLE 与字典编码都吃相邻重复，用 `ORDER BY` 把低基数键放前面，实测能让 GZIP 压缩的 Parquet 再降 20%（183 MB → 148 MB）。代价是排序本身；数据量大时配置 `max_bytes_before_external_sort`，并让它小于 `max_memory_usage`。
- **并行读的两个必要前提**：row group 数量至少等于核数，且必须设 `input_format_parquet_preserve_order = 0`。缺一条，并行收益就被吃掉——单 row group 文件 19.367 秒，和不设开关的 18.017 秒几乎一样。
- **坑与边界**：并行读这项改进当时只覆盖 `s3()` / `url()`，`file()` 还不并行（未来由 `max_threads` 控制）；row group 太小会在 S3 上放大 GET 次数而推高账单；给 parquet 文件名加压缩扩展名（`house_prices.parquet.gzip`）会导致二次压缩，纯属开销。
