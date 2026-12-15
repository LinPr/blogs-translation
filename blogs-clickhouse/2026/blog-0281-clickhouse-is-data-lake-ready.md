# ClickHouse 已经为数据湖做好准备了

> 原文标题：ClickHouse is data lake ready
> 原文链接：https://clickhouse.com/blog/clickhouse-is-data-lake-ready
> 发布日期：2026-08-31

---

## 核心要点

- ClickHouse 现在可以直接在数据湖上查询 Iceberg、Delta Lake、Parquet 数据，支持 AWS Glue、Unity Catalog、REST Catalog、Polaris、Microsoft OneLake 等目录，覆盖 S3、GCS、Azure Blob Storage 三种存储。
- 提供三种用法：**原地查询**（lake 数据作为一个 database 出现）、**载入 MergeTree 加速**（同一查询从 129.9 秒降到 13.6 秒）、**结果写回开放格式**（保持生态互操作）。
- 用 `icebergS3()` 直接查 GCS 上的公开 NYC 出租车 Iceberg 表，单查询扫描 **12.9 亿行 / 17.55 GB**，耗时 50 秒；改经 BigLake 目录查询耗时 51 秒。
- 同一个 `GROUP BY hour` 查询：直读湖上文件要 **129.9 秒**、峰值内存 651.80 MiB；载入 MergeTree 后只要 **13.6 秒**、峰值内存 26.40 MiB——约 9.6 倍提速，内存还不升反降。
- 两年的工程投入沿着三条线推进：Parquet 读取性能（25.8 的新原生 reader 平均快 **1.8 倍**）、开放表格式能力（Iceberg 23.3 起步，25.8 支持完整 DML）、目录集成（24.12 从 Unity Catalog 起步）。
- 关键边界：截至 2026-03-25，还**不支持**向目录管理的 Iceberg 表写入；写入只支持直接指定 `IcebergS3` 这类表函数的路径。

## 导读

这篇文章在回答一个问题：当一个团队已经把数据按 Iceberg / Delta Lake 开放格式放在对象存储里，他们还有没有必要把数据搬进实时分析库？ClickHouse 的答案是「不必」——既能就地查、也能按需加速、还能把结果写回湖里，同时不放弃开放格式带来的可移植性。文中用一份 12.9 亿行的 NYC 出租车 Iceberg 数据集做了完整的对照实验，把「直读文件」与「载入 MergeTree」的耗时、内存差异量化出来，并回顾了两年来在 Parquet、表格式、目录三方面的版本演进。读完你能判断自己的场景该用三种方式里的哪一种，以及它现在还缺什么。

---

## 引言

许多组织已经统一到基于 Apache Iceberg 与 Delta Lake 这类开放表格式构建的数据湖上。随着云存储成本下降、厂商锁定的痛点放大，开放格式给了团队一种「存一次、随处查」的方式。好处是数据保持开放、可移植、可被多个引擎查询，组织得以自由选择最契合自身技术栈的工具。但这种灵活性对实时分析来说是有代价的。

团队会撞上一堵墙，因为湖格式是为开放存储与互操作性设计的，而不是为速度设计的。缺少实时负载所需的专用索引、缓存与深度查询引擎优化，数据湖上的查询在规模一大就迅速变慢、变贵。

今天我们宣布，ClickHouse 已经[为数据湖做好准备](https://clickhouse.com/clickhouse-for-data-lakes)。你可以在原地查询数据，让 ClickHouse 直接指向你的 Iceberg 与 Delta Lake 文件，或经由任意数量的厂商目录与开源目录访问；你可以把数据载入 ClickHouse 的原生存储引擎，用亚秒级、高并发的查询来加速分析；你还可以把结果写回开放格式，让整个生态保持互操作。

![ClickHouse 与数据湖的三种配合方式](https://clickhouse.com/uploads/writes_a12d9106db.png)

## 通往「数据湖就绪」的路

我们投入了两年的工程才走到这一步。下面是演进过程。

（原文此处嵌入了一条可交互的版本时间线，按年份排列下面提到的各次发布；该嵌入内容无法在译本中呈现，相关版本节点已在下文按时间顺序说明。）

要做到真正的数据湖就绪，查询引擎必须把三件事做好：快速处理 Parquet 文件、支持 Iceberg 与 Delta Lake 这类开放表格式、并与它们之上的目录集成。下面是我们过去两年在这三方面各自的建设。

我们从交付 Apache Iceberg 格式的初始支持开始（[23.3](https://clickhouse.com/blog/clickhouse-release-23-02#iceberg-right-ahead---support-for-apache-iceberg-ucasfl)），让数据可以在对象存储上被原生读取，给了用户第一种把 **ClickHouse 当作湖数据查询引擎**的方式。随后我们做了 Parallel Replicas（[25.8](https://clickhouse.com/blog/clickhouse-release-25-08)），让查询执行可以分布到多个节点上，应对湖规模的工作负载。

接着我们在 [Parquet](https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics)——Iceberg 与 Delta Lake 表底下那个基础文件格式——上投入了大量精力。我们加了基于 Parquet 元数据的 row group 跳过（[(23.8)](https://clickhouse.com/blog/clickhouse-release-23-08)），实现了快速 count，并允许把文件名元数据用于过滤，从而避免不必要的文件读取。在（[23.7](https://clickhouse.com/blog/clickhouse-release-23-07#parquet-writing-improvements-michael-kolupaev)）我们改进了 Parquet 写入性能。存储侧我们把支持扩展到 Azure Blob Storage（[23.5](https://clickhouse.com/blog/clickhouse-release-23-05)），ClickHouse 不再局限于 S3 和 GCS。

在 [24.12](https://clickhouse.com/blog/clickhouse-release-24-12)，我们引入了第一个目录支持——Unity Catalog，同时带来 schema evolution。用户从此可以查询由外部服务管理的目录中的 Iceberg 数据，ClickHouse 会自动检测列的增删改名与类型变更。Polaris 目录也一并支持了。

我们还投入了相当大的精力把 Delta Rust Kernel 集成进 ClickHouse，替换掉我们最初的 Delta Lake reader。我们没有重新发明轮子，而是基于社区的开源内核来构建，由此解锁了 Delta Lake 的读、写、变更数据流（changed data feed）支持、schema evolution、time travel、分区裁剪和基于统计的裁剪。

目录支持在 [25.3](https://clickhouse.com/blog/clickhouse-release-25-03) 继续扩展，我们为 Unity Catalog 增加了 AWS Glue 与 Delta Lake 支持。此后我们又加上了 Microsoft OneLake、Iceberg REST Catalog 和 AWS Glue，提供一个真正与目录无关的方案，让用户自行决定如何管理表。在 [25.4](https://clickhouse.com/blog/clickhouse-release-25-04)，我们为 Iceberg 加了 time travel，用户可以查询数据的旧快照。这对需要可审计性与时间点查询的数据仓库式负载尤其重要。在 [25.6](https://clickhouse.com/blog/clickhouse-release-25-06)，我们交付了 Parquet 中的 JSON 支持，以及更深入的 Iceberg 历史探查能力，让用户对自己的表如何随时间演进有更多可见性。

[25.8](https://clickhouse.com/blog/clickhouse-release-25-08) 是数据湖演进历程中最重要的版本之一。新的原生 Parquet reader 带来页级并行，并去掉了多余的 Arrow 层，把 Parquet 文件直接读成 ClickHouse 的内存格式。结果是在 ClickBench 上平均[读取快 1.8 倍](https://clickhouse.com/blog/clickhouse-release-25-08#parquet-reader-performance)，性能极快。

![Parquet reader 性能对比](https://clickhouse.com/uploads/benchmark_f10303f9c7.png)

我们还为 Iceberg 表补齐了 insert、delete、update 与 alter schema 操作的完整支持，使得无需把数据导入 ClickHouse 就能执行交互式 DML。对底层对象存储的投入也在继续，Azure Blob Storage 获得了显著的性能改进。

在 [（25.9）](https://clickhouse.com/blog/clickhouse-release-25-09#data-lake-improvements)，我们聚焦 Iceberg、Delta Lake 与云存储集成三者的稳定性，改进了 schema 解析与元数据一致性。

我们还没做完。今年晚些时候，我们会交付更多目录支持，并继续在性能与互操作性上投入。前方有很多令人兴奋的进展！

那么这些工程投入加总起来是什么？

## 用 ClickHouse 配合数据湖的三种方式

![三种方式](https://clickhouse.com/uploads/3ways_72f6222a5b.png)

你的数据湖现在能获得 ClickHouse 的全部能力。相同的 SQL、相同的体验，无论你在哪个目录、哪个云上。下面是今天就能用的三种方式。

### 原地查询，而且快

ClickHouse 现在可以直接在你的数据湖上查询数据，而不必把它搬到任何地方。把它指向 S3、GCS 或 Azure 上的 Iceberg、Delta Lake 或 Parquet 数据，就能立刻查询。底层上，ClickHouse 读取开放表格式的元数据并自动推断 schema。它支持 AWS Glue、Unity Catalog、REST Catalog 等目录。

在某些场景下 ClickHouse 还会比其他查询引擎更快。但更大的优势是灵活性：ClickHouse 既与云无关，也与目录无关。无论数据放在哪里、由哪个目录管理，ClickHouse 都提供一个能访问全部的单一查询引擎。

你甚至可以在多个目录之间做联邦查询，用同一套 SQL 对它们 JOIN。

**你的数据湖就直接表现为 ClickHouse 里的另一个 database。**

设想这样一个场景：你的数据团队需要调查一次用户流失率的突增。数据放在 S3 上的 Iceberg 里，通过 AWS Glue 管理。他们不必搭一条管道把数据搬到某个可查询的地方，而是让 ClickHouse 直接指向它，立刻开始探索。相同的 SQL、即时访问，不用等工程排期。

下面这条查询直接指向 S3 上的一个 Iceberg 表，返回记录数与车费金额的分位数：

```sql
SELECT
    count(),
    quantiles(0.5, 0.75, 0.9, 0.99)(fare_amount)
FROM icebergS3('https://storage.googleapis.com/biglake-public-nyc-taxi-iceberg/public_data/nyc_taxicab/');
```

```shell
┌────count()─┬─quantiles(0.⋯are_amount)─┐
│ 1293069366 │ [9,14,22,52]             │
└────────────┴──────────────────────────┘

1 row in set. Elapsed: 50.068 sec. Processed 1.29 billion rows, 17.55 GB (25.83 million rows/s., 350.58 MB/s.)
Peak memory usage: 63.12 MiB.
```

或者连接一个目录，查询它管理的任意表。
你需要先配置一些权限，把用量计费到你自己的 Google 账号上：

```bash
export PROJECT_ID="<project_id>"
export EMAIL="<email>"

gcloud services enable biglake.googleapis.com  --project=$PROJECT_ID

gcloud projects add-iam-policy-binding $PROJECT_ID
  --member="user:$EMAIL"
  --role="roles/biglake.viewer"

gcloud projects add-iam-policy-binding $PROJECT_ID
  --member="user:$EMAIL"
  --role="roles/storage.objectViewer"

gcloud auth application-default set-quota-project $PROJECT_ID

gcloud auth application-default login
  --scopes="https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/iam"
```

做完之后，你可以创建一个指向 BigLake 目录的 database：

```sql
CREATE DATABASE biglake
ENGINE = DataLakeCatalog('https://biglake.googleapis.com/iceberg/v1/restcatalog')
SETTINGS
    catalog_type = 'biglake',
    google_adc_client_id = '<client-id>',
    google_adc_client_secret = '<client-secret>',
    google_adc_refresh_token = '<refresh-token>',
    google_adc_quota_project_id = '<gcp-project-id>',
    warehouse = 'gs://<bucket_name>/<optional-prefix>';
```

你需要从自己的凭据文件里把上述设置项对应的凭据读出来。

> 撰写本文时，Iceberg 支持仍是 beta，因此需要配置 `allow_database_iceberg=1` 设置。

database 创建好之后，就可以查询其中的表：

```sql
SELECT
    count(),
    avg(fare_amount),
    max(fare_amount),
    quantiles(0.5, 0.75, 0.9, 0.99)(fare_amount),
    median(fare_amount)
FROM biglake.`public_data.nyc_taxicab`
GROUP BY ALL;
```

```shell
Row 1:
──────
count():                  1293069366 -- 1.29 billion
avg(fare_amount):         12.325858933602774
max(fare_amount):         998310
quantiles(0.⋯are_amount): [9,14,22,52]
median(fare_amount):      9

1 row in set. Elapsed: 51.147 sec. Processed 1.29 billion rows, 17.55 GB (25.28 million rows/s., 343.19 MB/s.)
Peak memory usage: 122.69 MiB.
```

```sql
SELECT
    toHour(pickup_datetime) AS hour,
    avg(trip_distance) AS avg_distance,
    avg(total_amount) AS avg_fare,
    count() AS trips
FROM biglake.`public_data.nyc_taxicab`
GROUP BY hour
ORDER BY hour ASC;
```

```shell
┌─hour─┬───────avg_distance─┬───────────avg_fare─┬────trips─┐
│    0 │  8.112041044132008 │ 15.526927635270393 │ 47879195 │ -- 47.88 million
│    1 │  6.785222437788446 │ 15.052749704027802 │ 34934869 │ -- 34.93 million
│    2 │  7.407750625736156 │  14.76697933689647 │ 25650987 │ -- 25.65 million
│    3 │  7.657523650630094 │ 15.283234402593072 │ 18652780 │ -- 18.65 million
│    4 │   9.31540622346101 │ 17.573114561330925 │ 13776900 │ -- 13.78 million
│    5 │ 11.588025098571462 │ 19.706420763167998 │ 12637532 │ -- 12.64 million
│    6 │  9.745398309303608 │  15.61424064665526 │ 27208315 │ -- 27.21 million
│    7 │  5.029114605823485 │ 14.334673041209152 │ 46858474 │ -- 46.86 million
│    8 │  5.997686015180531 │ 14.345667705243487 │ 58135645 │ -- 58.14 million
│    9 │ 6.3355125177348155 │ 14.340152953723262 │ 60083794 │ -- 60.08 million
│   10 │  4.418390507581312 │ 14.416366144054908 │ 59271469 │ -- 59.27 million
│   11 │  5.419518100945745 │  14.62377920076008 │ 61551480 │ -- 61.55 million
│   12 │  6.216885853896169 │ 14.697381827240532 │ 64966072 │ -- 64.97 million
│   13 │  5.475978455895815 │ 15.154941814778102 │ 64817919 │ -- 64.82 million
│   14 │  6.652825409842271 │ 15.684872166503094 │ 67360670 │ -- 67.36 million
│   15 │  6.423309499236642 │ 15.801439058909274 │ 64772331 │ -- 64.77 million
│   16 │  6.299770010900412 │  16.67369163194398 │ 56957482 │ -- 56.96 million
│   17 │   4.95315626472069 │ 16.038749112293292 │ 67184352 │ -- 67.18 million
│   18 │  4.456214572757751 │ 15.188949293837657 │ 79296851 │ -- 79.30 million
│   19 │  5.145068799707873 │ 14.685932167610192 │ 80469021 │ -- 80.47 million
│   20 │  4.601634515827461 │   14.8398186781247 │ 75007166 │ -- 75.01 million
│   21 │  5.646558343981034 │ 15.039326033758444 │ 73539351 │ -- 73.54 million
│   22 │   6.50326126765614 │ 15.357166060024737 │ 70622385 │ -- 70.62 million
│   23 │ 6.2432607112900405 │ 15.618929242378396 │ 61432633 │ -- 61.43 million
│ ᴺᵁᴸᴸ │               ᴺᵁᴸᴸ │               ᴺᵁᴸᴸ │     1693 │
└──────┴────────────────────┴────────────────────┴──────────┘

25 rows in set. Elapsed: 129.854 sec. Processed 1.29 billion rows, 17.55 GB (9.96 million rows/s., 135.17 MB/s.)
Peak memory usage: 651.80 MiB.
```

### 加速你的分析

在湖上直接查询数据，对探索与即席分析效果很好。但当你需要高并发下的亚秒级响应时，通过网络读文件就成了瓶颈。这时候就该把数据载入 MergeTree——ClickHouse 的原生存储引擎。它会施加索引、压缩与智能数据跳过。同一条查询，之前要花几秒扫 S3 上的文件，现在快上几个数量级。

想想这解锁了什么。假设你在做一个面向客户的分析看板。用户期望亚秒级响应，而你有几百个用户并发查询。每次查询都去对象存储上读文件是满足不了的。毫秒级的延迟是有意义的。

数据一旦存进 MergeTree，ClickHouse 就能施加一系列专为分析负载设计的优化。[稀疏主索引](https://clickhouse.com/docs/primary-indexes)确保只读取相关的数据颗粒，而不是扫描整个数据集。[多层缓存](https://clickhouse.com/docs/operations/caches)——包括查询结果缓存、谓词级缓存、本地 SSD 缓存与[分布式缓存](https://clickhouse.com/blog/building-a-distributed-cache-for-s3)——进一步减少需要从存储读取的数据量。

同样重要的是，数据格式与查询引擎是一起设计的。MergeTree 支持丰富的数据类型，包括[高效的 JSON 处理](https://clickhouse.com/blog/json-data-type-gets-even-better)，并能实现直接查询开放文件时根本无法做到的引擎级优化。这个差别，就是「提供分析」与「在大规模下提供实时、亚秒级分析」的差别。

我们来看看配合 BigLake 的加速工作流长什么样。首先在 ClickHouse 里建一张原生表：

```sql
CREATE TABLE nyc_taxi
(
    `pickup_datetime` DateTime64(6, 'UTC'),
    `dropoff_datetime` DateTime64(6, 'UTC'),
    `passenger_count` Int64,
    `trip_distance` Decimal(10, 0),
    `payment_type` String,
    `fare_amount` Decimal(10, 0),
    `tip_amount` Decimal(10, 0),
    `total_amount` Decimal(10, 0),
    `pickup_location_id` String,
    `dropoff_location_id` String
)
ENGINE = MergeTree
ORDER BY pickup_datetime
```

然后从 BigLake 目录里摄入数据：

```sql
INSERT INTO nyc_taxi
  SELECT
      pickup_datetime,
      dropoff_datetime,
      passenger_count,
      trip_distance,
      payment_type,
      fare_amount,
      tip_amount,
      total_amount,
      pickup_location_id,
      dropoff_location_id
  FROM biglake.`public_data.nyc_taxicab`;
```

```shell
1293069366 rows in set. Elapsed: 683.687 sec. Processed 1.29 billion rows, 17.55 GB (1.89 million rows/s., 25.67 MB/s.)
Peak memory usage: 2.65 GiB.
```

之后就可以对它做查询：

```sql
SELECT
    toHour(pickup_datetime) AS hour,
    avg(trip_distance) AS avg_distance,
    avg(total_amount) AS avg_fare,
    count() AS trips
FROM nyc_taxi
GROUP BY hour
ORDER BY hour ASC;
```

```shell
┌─hour─┬───────avg_distance─┬───────────avg_fare─┬────trips─┐
│    0 │  8.111754213915164 │ 15.526378625225163 │ 47880888 │ -- 47.88 million
│    1 │  6.785222437788446 │ 15.052749704027802 │ 34934869 │ -- 34.93 million
│    2 │  7.407750625736156 │  14.76697933689647 │ 25650987 │ -- 25.65 million
│    3 │  7.657523650630094 │ 15.283234402593072 │ 18652780 │ -- 18.65 million
│    4 │   9.31540622346101 │ 17.573114561330925 │ 13776900 │ -- 13.78 million
│    5 │ 11.588025098571462 │ 19.706420763167998 │ 12637532 │ -- 12.64 million
│    6 │  9.745398309303608 │  15.61424064665526 │ 27208315 │ -- 27.21 million
│    7 │  5.029114605823485 │ 14.334673041209152 │ 46858474 │ -- 46.86 million
│    8 │  5.997686015180531 │ 14.345667705243487 │ 58135645 │ -- 58.14 million
│    9 │ 6.3355125177348155 │ 14.340152953723262 │ 60083794 │ -- 60.08 million
│   10 │  4.418390507581312 │ 14.416366144054908 │ 59271469 │ -- 59.27 million
│   11 │  5.419518100945745 │  14.62377920076008 │ 61551480 │ -- 61.55 million
│   12 │  6.216885853896169 │ 14.697381827240532 │ 64966072 │ -- 64.97 million
│   13 │  5.475978455895815 │ 15.154941814778102 │ 64817919 │ -- 64.82 million
│   14 │  6.652825409842271 │ 15.684872166503094 │ 67360670 │ -- 67.36 million
│   15 │  6.423309499236642 │ 15.801439058909274 │ 64772331 │ -- 64.77 million
│   16 │  6.299770010900412 │  16.67369163194398 │ 56957482 │ -- 56.96 million
│   17 │   4.95315626472069 │ 16.038749112293292 │ 67184352 │ -- 67.18 million
│   18 │  4.456214572757751 │ 15.188949293837657 │ 79296851 │ -- 79.30 million
│   19 │  5.145068671830865 │ 14.685932167610192 │ 80469021 │ -- 80.47 million
│   20 │  4.601634515827461 │   14.8398186781247 │ 75007166 │ -- 75.01 million
│   21 │  5.646558343981034 │ 15.039326033758444 │ 73539351 │ -- 73.54 million
│   22 │   6.50326126765614 │ 15.357166060024737 │ 70622385 │ -- 70.62 million
│   23 │ 6.2432607112900405 │ 15.618929242378396 │ 61432633 │ -- 61.43 million
└──────┴────────────────────┴────────────────────┴──────────┘

24 rows in set. Elapsed: 13.578 sec. Processed 1.29 billion rows, 31.03 GB (95.23 million rows/s., 2.29 GB/s.)
Peak memory usage: 26.40 MiB.
```

如果你想自己跑一遍这个对比，可以按我们的[入门指南](https://clickhouse.com/docs/use-cases/data-lake/getting-started)操作。

但你刚刚加速出来的数据怎么办？如果你想把这些结果提供给生态里其他工具呢？

### 互操作性

数据在 MergeTree 里，并不意味着它必须留在那里。你可以把结果写回 Iceberg 或 Delta Lake，用于反向 ETL 场景。无论你是直接写到数据湖，还是把数据拉进来加速后再把结果推回去，ClickHouse 都保持与开放生态的完整互操作。这是我们的开源基因。你不会被锁定。

你的分析团队在 ClickHouse 里跑一个分群模型，找出了最高价值的客户。与其导出一份 CSV 到处发邮件，他们把结果写回 Iceberg。现在数据科学团队在 Spark 里接手，市场团队通过 BI 工具访问，而数据始终没有离开数据湖。

例如，如果我们想把聚合结果写回一个 Iceberg 表，可以这样做：

```sql
CREATE TABLE output_iceberg (
  Url String,
  Cnt UInt64
) ENGINE = IcebergS3('https://your-bucket.s3.amazonaws.com/output/', 'key', 'secret');
```

```sql
INSERT INTO output_iceberg
SELECT url, count() AS cnt
FROM hits_accelerated
GROUP BY url
ORDER BY cnt DESC;
```

> 截至 2026 年 3 月 25 日，向目录写入 Iceberg 尚不支持，但该能力很快就会到来。

生成的 Iceberg 表可以被任何兼容 Iceberg 的引擎读取：Spark、Trino、DuckDB，你想得到的都行。

用 ClickHouse，你现在可以从湖里读取并原地查询、通过载入 MergeTree 加速查询、再把结果写回开放格式。你可能会三种都用，也可能只用一种。真相的来源始终是你的数据湖。

这套东西能配合你的技术栈吗？是的，应该能。

{{< figure src="/images/posts/clickhouse/blog-0281-clickhouse-is-data-lake-ready/01-flow.svg" caption="三种配合方式构成一条闭环：开放表格式的数据被 ClickHouse 原地查询或载入 MergeTree 加速，结果再写回 Iceberg / Delta，供 Spark、Trino、BI 等下游继续消费——真相始终留在湖里。" >}}

## 支持范围

ClickHouse 能配合你已经在用的格式、目录与云存储。格式方面：Iceberg、Delta Lake、Parquet、ORC、Avro 和 Hudi。目录方面：AWS Glue、Unity Catalog、REST Catalog、Polaris 等。存储方面：S3、GCS 和 Azure Blob Storage。而且操作不止于读。你能拿到写、DML、time travel 和 schema evolution。

完整清单请看[支持矩阵](https://clickhouse.com/docs/use-cases/data-lake/support-matrix)。

## 结论

开放格式给了团队「存一次、随处查」的自由。有了 ClickHouse，这个数据湖现在就是一个一等公民的数据库。把它指向任意目录、任意云，你立刻就能查询。相同的 SQL、相同的引擎、与开放生态的完整互操作。你不必迁移数据、重建管道，也不必为了性能而牺牲当初搭建技术栈时选择的开放性。

而这件事在今天比两年前更重要。随着团队在湖数据之上构建 agentic 应用、AI 驱动的可观测性工具和自然语言分析界面，这些需求看起来很像实时分析：高并发、低延迟、以及对全保真数据的大规模访问。产品与市场副总裁 Tanya Bragin 写过，[AI 的这次转向正在重画数据库市场的版图](https://clickhouse.com/blog/ai-redrawing-database-market)，以及为什么团队今天做的基础设施选择会决定他们明天能建出什么。

我们对前方感到兴奋。自己试一试，然后告诉我们你的想法。

## 开始使用

[阅读数据湖入门指南](https://clickhouse.com/docs/use-cases/data-lake/getting-started) | [查看完整支持矩阵](https://clickhouse.com/docs/use-cases/data-lake/support-matrix) | [试用 ClickHouse Cloud](https://clickhouse.com/cloud)

> 💡 **译注**：为什么「载入 MergeTree 后内存反而从 651.80 MiB 降到 26.40 MiB」值得单独提一句？因为它暴露了直读湖上文件的隐性成本：读 Parquet 要走解压、解码、按 row group 拼接，中间缓冲与列式转换都在查询期发生，内存峰值随扫描量上升；而 MergeTree 在写入时就把数据按列压好、按主键排好、把索引建好，查询期只需要按颗粒读少量已压缩的列。也就是说，那 683 秒的 `INSERT` 并不是白花的开销，它是把「每次查询都要付的账」提前一次性付掉——这也解释了为什么文章反复强调「探索用直读、面向用户的看板要载入」这个分界线。

---

## 总结

- **三种方式不是三选一，而是一条可以组合的路径。** 探索/即席分析用原地查询（无需准备，50 秒扫 12.9 亿行）；面向用户的高并发看板载入 MergeTree（同一查询 13.6 秒，快约 9.6 倍）；反向 ETL 场景再把结果写回 Iceberg / Delta。
- **瓶颈换位是核心判断依据。** 直读湖文件时瓶颈在网络与解码，内存峰值高（651.80 MiB）；载入 MergeTree 后瓶颈变成存储扫描带宽（2.29 GB/s），内存峰值反而只有 26.40 MiB。选型时该问「我的瓶颈在哪一侧」而不是「哪个快」。
- **开放格式的收益要理解成「退出成本」。** 文章反复强调不锁定：数据可以随时被 Spark、Trino、DuckDB 读取，ClickHouse 只是其中一个查询引擎。这也是它敢说「真相始终留在湖里」的前提。
- **目录无关性比单点性能更重要。** AWS Glue、Unity Catalog、REST Catalog、Polaris、OneLake 都能接，意味着同一套 SQL 可以在多云、多目录间联邦查询——这是「换引擎」比「换目录」便宜得多的现实考量。
- **当前有两条明确边界。** 一是 Iceberg 支持仍是 beta，用 `DataLakeCatalog` 前必须 `allow_database_iceberg=1`；二是截至 2026-03-25 无法向目录管理的 Iceberg 表写入，写回只能直接指定 `IcebergS3` 这类路径。
- **Parquet 是所有能力的共同底座。** 25.8 去掉 Arrow 层、把 Parquet 直读成 ClickHouse 内存格式后平均快 1.8 倍，这个改进同时惠及 Iceberg、Delta Lake 与裸 Parquet 三条路径——优化底层文件格式的读取，收益是全局的。
