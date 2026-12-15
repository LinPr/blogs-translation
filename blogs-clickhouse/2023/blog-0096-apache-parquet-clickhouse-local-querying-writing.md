# 深入 Apache Parquet 与 ClickHouse（上）：文件读写实操

> 原文标题：A Deep Dive into Apache Parquet with ClickHouse - Part 1
> 原文链接：https://clickhouse.com/blog/apache-parquet-clickhouse-local-querying-writing
> 发布日期：2023-04-17
> 原文作者：Dale McDiarmid

---

## 核心要点

- Parquet 自 2013 年发布以来已成为事实上的文件交换格式，并成为 Apache Iceberg 等新一代数据湖格式的地基；它与 MergeTree 同属**列式**存储，但定位是「分发」而非「在线查询」。
- 同一份英国房价数据（28 111 076 行、约 1.32 GB 原始数据）用 `file()` 读 Parquet 查询耗时 **0.625 秒**，改用 MergeTree 表只要 **0.022 秒**——差 28 倍，这就是 Parquet 适合分发、ClickHouse 适合实时查询的分界线。
- 读 Parquet 有三条路径：`file()` 读本地或 `user_files_path` 下的文件、`s3()` 直读对象存储（可替代 Athena 式临时分析）、以及 `s3Cluster()` 把读任务分散到全集群。
- 写 Parquet 首选 `INSERT INTO FUNCTION file()/s3()` 配合 `PARTITION BY`：同样的数据用这条路径写出 **243 MB**，而 `INTO OUTFILE` / `FORMAT Parquet` 各写出 **291 MB**，原因是默认 row group 大小更合理（差异机理见本系列第二篇）。
- 用 `PARTITION BY toYear(date)` 可以按年份把结果拆成 29 个文件，`_partition_id` 会替换进路径模板；同一技巧同样适用于 `s3()`。但 `PARTITION BY` 当时**不支持** `INTO OUTFILE`。
- 云上把 Parquet 灌进 MergeTree 时，`s3Cluster()` 配 `parallel_distributed_insert_select=1` 让写入也并行，同一份 28.11 M 行的导入从 **12.028 秒**降到 **6.425 秒**。

## 导读

Parquet 几乎无处不在，但大多数人对它的认识停在「一种列式文件格式」。这篇文章做的是把「ClickHouse 到底怎么读它、怎么写它」摊开来讲：读的入口有哪些、写的入口该选哪个、为什么不同写法会产出体积差 20% 的文件。作者用了 28 M 行的英国房价公开数据集做全程示例，所有数字都是可复现的实测。读完你会清楚 `file()`、`s3()`、`s3Cluster()` 三者各自的适用边界，也会知道在 ClickHouse Cloud 上为什么不该用 `INTO OUTFILE` 做批量导出。最重要的前提是：ClickHouse Local 和 ClickHouse Server 共享同一套 Parquet 读写代码，所以这些结论在笔记本上和在集群上等价。

---

![Parquet 简介](https://clickhouse.com/uploads/Parquet_Intro_e2d2a428ad.png)

## 引言

自 [2013 年发布](https://blog.twitter.com/engineering/en_us/a/2013/announcing-parquet-10-columnar-storage-for-hadoop)作为 Hadoop 的列式存储以来，Parquet 已成为一种几乎无处不在的文件交换格式，既能高效存储也能高效取回。这种普及让它成为更新一代数据湖格式的地基，例如 [Apache Iceberg](https://iceberg.apache.org/)。在本系列中，我们先探讨如何用 ClickHouse 读写这种格式，再进一步深入 Parquet 的细节。对 Parquet 的老手，我们还会讨论用 ClickHouse 写 Parquet 文件时可以做的若干优化，以最大化压缩率，以及近期在利用并行化优化读取性能方面的一些进展。

我们的示例使用[英国房价](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)数据集。它包含英格兰与威尔士自 1995 年至本文写作时的房产成交价数据。我们以 Parquet 格式把它分发在公开 s3 bucket `s3://datasets-documentation/uk-house-prices/parquet/` 中。

### ClickHouse Local

示例中我们使用本地和 S3 上的 Parquet 文件，通过 [ClickHouse Local](https://clickhouse.com/blog/extracting-converting-querying-local-files-with-sql-clickhouse-local) 来查询它们。ClickHouse Local 是 ClickHouse 的一个易用版本，适合那些需要用 SQL 对本地与远端文件做快速处理、又不想装一整套数据库服务的开发者。它专为利用你笔记本或工作站的本地算力做数据分析而设计与优化，用户可以只用 SQL 查询、过滤、转换几乎任何格式的数据文件，不用写一行 Python 代码。关于这个工具能力的概览，我们推荐阅读最近这篇博文。最关键的一点是：ClickHouse Local 与 ClickHouse Server 共享同一套 Parquet 读写代码，所以这里的所有解释对两者都成立。

{{< figure src="/images/posts/clickhouse/blog-0096-apache-parquet-clickhouse-local-querying-writing/01-compare.svg" caption="ClickHouse 读写 Parquet 的两组入口：读侧是 file() / s3() / s3Cluster() 三个表函数，写侧是 INSERT INTO FUNCTION、INTO OUTFILE 与 FORMAT 重定向；两侧共用同一套表函数抽象，但产出的文件体积并不一样。" >}}

## 什么是 Parquet？

Apache Parquet 的[官方描述](https://parquet.apache.org/)对其设计与特性做了极好的总结：“Apache Parquet 是一种开源的、**面向列**的数据文件格式，为**高效的数据存储**与**取回**而设计”。

与 ClickHouse 的 [MergeTree 格式](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree)类似，数据以[列式](https://clickhouse.com/docs/en/intro#why-column-oriented-databases-work-better-in-the-olap-scenario)存储。这实际上意味着同一列的取值被存放在一起，与之相对的是面向行的文件格式（例如 Avro），后者把一行中的数据放在一起。

这种数据朝向，加上对多种适配现代处理器流水线的[编码技术](https://parquet.apache.org/docs/file-format/data-pages/encodings/)的支持，使得高压缩率与高效存储成为可能。列式还最小化了读取的数据量，因为像 group by 这类分析查询只需要从存储中读取必要的列。再叠加上高压缩率以及每一列上提供的内部统计信息（作为元数据存储），Parquet 同时承诺了快速取回。

后一项特性在很大程度上取决于元数据被利用到什么程度、查询引擎的并行化水平，以及存储数据时做出的决策。下面我们结合 ClickHouse 讨论这些。

在深入 Parquet 内部结构之前，我们先讲清 ClickHouse 如何支持这种格式的读写。

## 用 ClickHouse 查询 Parquet

下面的示例中，我们假设房价数据已导出为单个 `house_prices.parquet` 文件，且除非另有说明都使用 ClickHouse Local 查询。

### 读取 schema

识别任何文件的 schema 都可以用 [DESCRIBE 语句](https://clickhouse.com/docs/en/sql-reference/statements/describe-table)配合 [file 表函数](https://clickhouse.com/docs/en/sql-reference/functions/files#file)：

```sql
DESCRIBE TABLE file('house_prices.parquet')

┌─name──────┬─type─────────────┬
│ price 	│ Nullable(UInt32) │
│ date  	│ Nullable(UInt16) │
│ postcode1 │ Nullable(String) │
│ postcode2 │ Nullable(String) │
│ type  	│ Nullable(Int8)   │
│ is_new	│ Nullable(UInt8)  │
│ duration  │ Nullable(Int8)   │
│ addr1 	│ Nullable(String) │
│ addr2 	│ Nullable(String) │
│ street	│ Nullable(String) │
│ locality  │ Nullable(String) │
│ town  	│ Nullable(String) │
│ district  │ Nullable(String) │
│ county	│ Nullable(String) |
└───────────┴──────────────────┴
```

### 查询本地文件

上面的 file 表函数可以作为 `SELECT` 查询的输入，让我们能在 Parquet 文件上执行查询。下面我们计算伦敦房产的均价按年变化。

```sql
SELECT
	toYear(toDate(date)) AS year,
	round(avg(price)) AS price,
	bar(price, 0, 2000000, 100)
FROM file('house_prices.parquet')
WHERE town = 'LONDON'
GROUP BY year
ORDER BY year ASC

┌─year─┬───price─┬─bar(round(avg(price)), 0, 2000000, 100)──────────────┐
│ 1995 │  109120 │ █████▍                                            	│
│ 1996 │  118672 │ █████▉                                            	│
│ 1997 │  136530 │ ██████▊                                           	│
│ 1998 │  153014 │ ███████▋                                          	│
│ 1999 │  180639 │ █████████                                         	│
│ 2000 │  215860 │ ██████████▊                                       	│
│ 2001 │  232998 │ ███████████▋                                      	│
│ 2002 │  263690 │ █████████████▏                                    	│
│ 2003 │  278423 │ █████████████▉                                    	│
│ 2004 │  304666 │ ███████████████▏                                  	│
│ 2005 │  322886 │ ████████████████▏                                 	│
│ 2006 │  356189 │ █████████████████▊                                	│
│ 2007 │  404065 │ ████████████████████▏                             	│
│ 2008 │  420741 │ █████████████████████                             	│
│ 2009 │  427767 │ █████████████████████▍                            	│
│ 2010 │  480329 │ ████████████████████████                          	│
│ 2011 │  496293 │ ████████████████████████▊                         	│
│ 2012 │  519473 │ █████████████████████████▉                        	│
│ 2013 │  616182 │ ██████████████████████████████▊                   	│
│ 2014 │  724107 │ ████████████████████████████████████▏             	│
│ 2015 │  792274 │ ███████████████████████████████████████▌          	│
│ 2016 │  843685 │ ██████████████████████████████████████████▏       	│
│ 2017 │  983673 │ █████████████████████████████████████████████████▏	│
│ 2018 │ 1016702 │ ██████████████████████████████████████████████████▊  │
│ 2019 │ 1041915 │ ████████████████████████████████████████████████████ │
│ 2020 │ 1060936 │ █████████████████████████████████████████████████████│
│ 2021 │  968152 │ ████████████████████████████████████████████████▍ 	│
│ 2022 │  967439 │ ████████████████████████████████████████████████▎ 	│
│ 2023 │  830317 │ █████████████████████████████████████████▌        	│
└──────┴─────────┴──────────────────────────────────────────────────────┘

29 rows in set. Elapsed: 0.625 sec. Processed 28.11 million rows, 750.65 MB (44.97 million rows/s., 1.20 GB/s.)
```

### 查询 S3 上的文件

上面的 file 函数虽然在 ClickHouse server 实例上也能用，但它要求文件位于服务端文件系统中配置的 [user_files_path](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#server_configuration_parameters-user_files_path) 目录下。在这些场景里，从 S3 读 Parquet 更自然。这在需要临时分析的数据湖用例中是常见需求。此时可以把上面的 file 函数换成 [s3 函数](https://clickhouse.com/docs/en/sql-reference/table-functions/s3)，做出类似 AWS Athena 的查询效果：

```sql
SELECT
	toYear(toDate(date)) AS year,
	round(avg(price)) AS price,
	bar(price, 0, 2000000, 100)
FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/uk-house-prices/parquet/house_prices_all.parquet')
WHERE town = 'LONDON'
GROUP BY year
ORDER BY year ASC

┌─year─┬───price─┬─bar(round(avg(price)), 0, 2000000, 100)───────────────┐
│ 1995 │  109120 │ █████▍                                            	 │
│ 1996 │  118672 │ █████▉                                             	 │
│ 1997 │  136530 │ ██████▊                                           	 │
│ 1998 │  153014 │ ███████▋                                          	 │
│ 1999 │  180639 │ █████████                                         	 │

...

29 rows in set. Elapsed: 2.069 sec. Processed 28.11 million rows, 750.65 MB (13.59 million rows/s., 362.87 MB/s.)
```

### 查询多个文件

这两个函数都支持 glob 模式，因此可以只选一部分文件。正如我们会在后续文章中讨论的，这带来的好处不止「跨文件查询」——主要是**并行化读取**。下面我们把查询限定在文件名带年份后缀的 `house_prices_` 文件上——这假设我们每年一个文件（见下文）。

```sql
SELECT
	toYear(toDate(date)) AS year,
	round(avg(price)) AS price,
	bar(price, 0, 2000000, 100)
FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/uk-house-prices/parquet/house_prices_{1..2}*.parquet')
WHERE town = 'LONDON'
GROUP BY year
ORDER BY year ASC

29 rows in set. Elapsed: 3.387 sec. Processed 28.11 million rows, 750.65 MB (8.30 million rows/s., 221.66 MB/s.)
```

用户还应了解 [s3Cluster](https://clickhouse.com/docs/en/sql-reference/table-functions/s3Cluster) 函数，它允许从集群中的多个节点并行处理文件——对 ClickHouse Cloud 用户尤其相关。这能带来显著性能收益，特别是在待读文件很多（因而工作可以被分发）的情况下。

## 用 ClickHouse 写 Parquet

把 ClickHouse 中的表数据写成 Parquet 文件有几种方式。首选哪种通常取决于你用的是 ClickHouse Server 还是 ClickHouse Local。下面的示例中，我们假设 `uk_price_paid` 表已经装入数据。加载细节见[这里](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)。

### 写本地文件

使用 [`INTO FUNCTION`](https://clickhouse.com/docs/en/sql-reference/statements/insert-into#inserting-into-table-function) 子句，我们可以用与读取相同的 file 函数来写 parquet。这在 ClickHouse Local 中最合适——文件可以写到本地文件系统的任意位置。ClickHouse server 会把它们写到配置参数 [`user_files_path`](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#server_configuration_parameters-user_files_path) 指定的目录。

```sql
INSERT INTO FUNCTION file('house_prices.parquet') SELECT *
FROM uk_price_paid

0 rows in set. Elapsed: 12.490 sec. Processed 28.11 million rows, 1.32 GB (2.25 million rows/s., 105.97 MB/s.)

dalemcdiarmid@dales-mac houseprices % ls -lh house_prices.parquet
-rw-r-----  1 dalemcdiarmid  staff   243M 17 Apr 16:59 house_prices.parquet
```

在多数情况下——包括 ClickHouse Cloud——本地服务端文件系统不可访问。这时用户可以通过 `clickhouse-client` 连接，利用 INTO OUTFILE 子句把 parquet 文件写到客户端文件系统上。期望的输出格式会依据文件扩展名自动识别。

```sql
SELECT *
FROM uk_price_paid
INTO OUTFILE 'house_prices.parquet'

28113076 rows in set. Elapsed: 15.690 sec. Processed 28.11 million rows, 2.47 GB (1.79 million rows/s., 157.47 MB/s.)

clickhouse@clickhouse-mac ~ % ls -lh house_prices.parquet
-rw-r--r--  1 dalemcdiarmid  staff   291M 17 Apr 18:23 house_prices.parquet
```

另一种做法是，用户直接发一条 SELECT 查询，指定输出格式为 Parquet，再把结果重定向到文件。这个示例中我们从终端给客户端传 `--query` 参数。

```bash
clickhouse@clickhouse-mac ~ % ./clickhouse client --query "SELECT * FROM uk_price_paid FORMAT Parquet" > house_price.parquet
```

后两种做法产出的文件比前面用 file 函数的方式略大。原因我们会在本系列第二篇里解释，但目前建议用户尽可能用前面的 `INSERT INTO FUNCTION` 方式，以获得更优的文件体积。

### 把文件写到 S3

客户端存储往往是有限的。这时用户可能希望把文件写到 S3、GCS 这类对象存储。两者都通过与读取相同的 [s3 函数](https://clickhouse.com/docs/en/sql-reference/table-functions/s3)支持。注意这需要凭据——下面的示例把它们作为函数参数传入，但[也支持 IAM 凭据](https://clickhouse.com/docs/en/integrations/s3#managing-credentials)。

```sql
INSERT INTO FUNCTION s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/uk-house-prices/parquet/house_prices_sample.parquet', '<aws_access_key_id>', '<aws_secret_access_key>') SELECT *
FROM uk_price_paid
LIMIT 1000

0 rows in set. Elapsed: 0.726 sec. Processed 2.00 thousand rows, 987.86 KB (2.75 thousand rows/s., 1.36 MB/s.)
```

### 写多个文件

最后，人们常常希望限制单个 Parquet 文件的体积。为了便于向多个文件写入，用户可以配合 [`INTO FUNCTION`](https://clickhouse.com/docs/en/sql-reference/statements/insert-into#inserting-into-table-function) 子句使用 PARTITION BY。它接受任意 SQL 表达式，为结果集中的每一行生成一个分区 id。这个 `parition_id` 又可以用于文件路径，从而确保行被分配到不同的文件。下面的示例中我们按年份分区，同一年份的房产成交会被写入同一个文件。文件会像下面这样带上各自的年份后缀。

```bash
INSERT INTO FUNCTION file('house_prices_{_partition_id}.parquet') PARTITION BY toYear(date) SELECT * FROM uk_price_paid

0 rows in set. Elapsed: 23.281 sec. Processed 28.11 million rows, 1.32 GB (1.21 million rows/s., 56.85 MB/s.)

clickhouse@clickhouse-mac houseprices % ls house_prices_*
house_prices_1995.parquet    house_prices_2001.parquet    house_prices_2007.parquet    house_prices_2013.parquet    house_prices_2019.parquet
house_prices_1996.parquet    house_prices_2002.parquet    house_prices_2008.parquet    house_prices_2014.parquet    house_prices_2020.parquet
house_prices_1997.parquet    house_prices_2003.parquet    house_prices_2009.parquet    house_prices_2015.parquet    house_prices_2021.parquet
house_prices_1998.parquet    house_prices_2004.parquet    house_prices_2010.parquet    house_prices_2016.parquet    house_prices_2022.parquet
house_prices_1999.parquet    house_prices_2005.parquet    house_prices_2011.parquet    house_prices_2017.parquet    house_prices_2023.parquet
house_prices_2000.parquet    house_prices_2006.parquet    house_prices_2012.parquet    house_prices_2018.parquet
```

同样的做法可以用于 s3 函数。

```sql
INSERT INTO FUNCTION s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/uk-house-prices/parquet/house_prices_sample_{_partition_id}.parquet', '<aws_access_key_id>', '<aws_secret_access_key>') PARTITION BY toYear(date) SELECT *
FROM uk_price_paid
LIMIT 1000

0 rows in set. Elapsed: 2.247 sec. Processed 2.00 thousand rows, 987.86 KB (889.92 rows/s., 439.56 KB/s.)
```

截至本文写作时，这个 `PARTITION BY` 子句[尚不支持](https://github.com/ClickHouse/ClickHouse/issues/30274)用于 `INTO OUTFILE`。

## 转换文件格式

把上面这些能力组合起来，我们就能用 ClickHouse Local 在格式之间转换文件。下面的示例里，我们用 ClickHouse Local 的 file 函数读取一份 CSV 格式的房价数据集本地副本（包含全部 2800 万行），再把它以 Parquet 写到 S3。这些文件按前面展示的方式按年份做了分区。

```sql
INSERT INTO FUNCTION s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/uk-house-prices/parquet/house_prices_sample_{_partition_id}.parquet', '<aws_access_key_id>', '<aws_secret_access_key>') PARTITION BY toYear(date) SELECT *
FROM file('house_prices.csv')

0 rows in set. Elapsed: 223.864 sec. Processed 28.11 million rows, 5.87 GB (125.58 thousand rows/s., 26.24 MB/s.)
```

![转换完成后，S3 上按年份分区的 Parquet 文件](https://clickhouse.com/uploads/s3_files_parquet_6cc0a22093.png)

## 把 Parquet 文件导入 ClickHouse

前面所有示例都假设用户是在查询本地与 S3 上的文件做临时分析，或是在把数据从 ClickHouse 迁出成 Parquet 以便分发。Parquet 作为一种与数据存储无关的文件分发格式，在查询效率上不如 ClickHouse 的 MergeTree 表——后者能够[利用索引](https://clickhouse.com/docs/en/getting-started/example-datasets/metrica#next-steps)以及针对格式的优化。看看下面这条查询的表现：它计算伦敦房产的均价按年变化，分别使用本地 Parquet 文件与按[推荐 schema](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid#create-table) 建的 MergeTree 表（都在 Macbook Pro 2021 上跑）：

```sql
SELECT
	toYear(toDate(date)) AS year,
	round(avg(price)) AS price,
	bar(price, 0, 2000000, 100)
FROM file('house_prices.parquet')
WHERE town = 'LONDON'
GROUP BY year
ORDER BY year ASC

29 rows in set. Elapsed: 0.625 sec. Processed 28.11 million rows, 750.65 MB (44.97 million rows/s., 1.20 GB/s.)

SELECT
	toYear(toDate(date)) AS year,
	round(avg(price)) AS price,
	bar(price, 0, 2000000, 100)
FROM uk_price_paid
WHERE town = 'LONDON'
GROUP BY year
ORDER BY year ASC

29 rows in set. Elapsed: 0.022 sec.
```

差距极其显著，这也解释了为什么对于要求实时性能的大数据集，用户会把 Parquet 文件加载进 ClickHouse。下面我们假设 `uk_price_paid` 表已预先创建。

> 💡 **译注**：这里 28 倍差距的根源不在「列式 vs 列式」——两者都是列存的。差别在于 MergeTree 有稀疏主键索引和跳数索引，能在 `town = 'LONDON'` 上直接跳过大量 granule；而 Parquet 的「谓词下推」当时在 ClickHouse 里还没实现，只能靠投影下推少读几列，行过滤仍要整表扫一遍。换句话说，Parquet 省掉的是「读哪些列」，MergeTree 还能省掉「读哪些行」。

### 从本地文件加载

文件可以借助 [`INFILE`](https://clickhouse.com/docs/en/sql-reference/statements/insert-into#single-file-with-from-infile) 子句从客户端机器加载。下面这条查询在 `clickhouse-client` 中执行，从本地客户端的文件系统读取数据。

```sql
INSERT INTO uk_price_paid FROM INFILE 'house_price.parquet' FORMAT Parquet
28113076 rows in set. Elapsed: 15.412 sec. Processed 28.11 million rows, 1.27 GB (1.82 million rows/s., 82.61 MB/s.)
```

如果用户的数据分散在多个 Parquet 文件中，这种做法也[支持 glob 模式](https://clickhouse.com/docs/en/sql-reference/statements/insert-into#multiple-files-with-from-infile-using-globs)。另一种做法是通过 `--query` 参数把 Parquet 文件重定向进 `clickhouse-client`：

```bash
clickhouse@clickhouse-mac ~ % ~/clickhouse client --query "INSERT INTO uk_price_paid FORMAT Parquet" < house_price.parquet
```

### 从 S3 加载

客户端存储往往有限，加上基于对象存储的数据湖兴起，Parquet 文件经常落在 S3 或 GCS 上。我们同样可以用 s3 函数读取这些文件，并用 [INSERT INTO SELECT](https://clickhouse.com/docs/en/sql-reference/statements/insert-into#inserting-the-results-of-select) 子句把数据插入 MergeTree 表。下面的示例中我们用 glob 模式读取按年份分区的文件，查询跑在三节点的 ClickHouse Cloud 集群上。

```sql
INSERT INTO uk_price_paid SELECT *
FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/uk-house-prices/parquet/house_prices_{1..2}*.parquet')

0 rows in set. Elapsed: 12.028 sec. Processed 28.11 million rows, 4.64 GB (2.34 million rows/s., 385.96 MB/s.)
```

与读取类似，这可以用 [s3Cluster](https://clickhouse.com/docs/en/sql-reference/table-functions/s3Cluster) 函数加速。要确保插入与读取都分布到集群上，必须启用设置 [`parallel_distributed_insert_select`](https://clickhouse.com/docs/en/operations/settings/settings#parallel_distributed_insert_select)（否则只有读会被分布，插入会被送到协调节点）。下面这条查询在上一示例所用的同一个 Cloud 集群上运行，展示了并行化这项工作带来的收益。

```sql
SET parallel_distributed_insert_select=1
INSERT INTO uk_price_paid SELECT *
FROM s3Cluster('default', 'https://datasets-documentation.s3.eu-west-3.amazonaws.com/uk-house-prices/parquet/house_prices_{1..2}*.parquet')

0 rows in set. Elapsed: 6.425 sec. Processed 28.11 million rows, 4.64 GB (4.38 million rows/s., 722.58 MB/s.)
```

## 结论

在本系列的第一篇里，我们介绍了 Parquet 格式，并展示了如何用 ClickHouse 查询和写入它。下一篇我们会更深入地进入格式细节，进一步探讨 ClickHouse 的集成方式、近期的性能改进，以及优化查询的若干技巧。

---

## 总结

- **两种存储、两种目标**：Parquet 为跨系统分发而生，MergeTree 为低延迟查询而生。同一份 28 M 行数据，前者 0.625 秒、后者 0.022 秒，这个差距不是调参能抹平的，只能靠「把数据灌进 ClickHouse」解决。
- **读侧按位置选函数**：文件在服务端 `user_files_path` 下用 `file()`；在对象存储上用 `s3()`；想在集群里并行读、尤其是 ClickHouse Cloud 上，用 `s3Cluster()`。三者都支持 glob，而 glob 是当时唯一的并行手段。
- **写侧优先 `INSERT INTO FUNCTION`**：它默认的 row group 大小更合理，产出 243 MB；`INTO OUTFILE` 和 `FORMAT Parquet` 各 291 MB。文件体积差异来自 row group 划分，机理在第二篇展开。
- **拆文件用 `PARTITION BY`**：`_partition_id` 会替换进文件名模板，`file()` 与 `s3()` 都可以这样拆；但这条路当时对 `INTO OUTFILE` 走不通，需要拆文件时不要走 OUTFILE。
- **导入也别忘了并行**：`parallel_distributed_insert_select=1` 让 `s3Cluster()` 的插入同样分散到各节点，12.0 秒变 6.4 秒；不开这个设置只并行读、插入还是汇聚到协调节点。
- 一个容易踩的边界：`file()` 在服务端实例上只能读 `user_files_path` 下面的文件，读写都受这个限制；要绕开它就得走 `s3()` 或客户端的 `INFILE` / `OUTFILE`，而这又牺牲了文件系统直读的便利。
