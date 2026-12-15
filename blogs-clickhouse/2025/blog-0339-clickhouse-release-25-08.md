# ClickHouse 25.8 发布：原生 Parquet reader v3、Hive 风格分区写入与 PromQL 初版支持

> 原文标题：ClickHouse Release 25.8
> 原文链接：https://clickhouse.com/blog/clickhouse-release-25-08
> 发布日期：2025-09-04
> 原文作者：ClickHouse

---

## 核心要点

- 25.8 包含 **45 项新功能、47 项性能优化、119 个 bug 修复**。
- 新的**原生 Parquet reader（v3，实验特性）**不再借道 Apache Arrow，直接把 Parquet 读进 ClickHouse 的内存格式；支持同一 row group 内多列并发解码、page 级 min/max 过滤与 `PREWHERE`，ClickBench 查询平均提速 **1.81 倍**。
- Demo 中同一条 `WHERE URL LIKE '%google%'` 查询从 **1.513 s 扫描 14.69 GB** 变为 **0.703 s、只处理 6.67 MB**，靠的正是 page 级裁剪加上 `PREWHERE` 先只读 `EventTime`。
- `S3` 表引擎新增 `partition_strategy = 'hive'`，可以把数据写成 `PULocationID=199/DOLocationID=79/` 这样的目录结构，供 Hive / Spark / Iceberg 生态直接识别。
- Data Lake 能力继续扩展：`IcebergLocal` / `IcebergS3` 支持建表、写入、删除、改 schema 与 `ALTER ... UPDATE`；Unity、REST、Glue、Hive Metastore 四个 catalog 从实验升级为 **beta**。
- 新增 `_table` 虚拟列可在 `UNION ALL` 等查询中标注行来源；S3 支持自定义 IAM role 与按 URL 的 `GRANT`；**Arrow Flight** 客户端/服务端集成落地；**PromQL 初版支持**（仅 `rate`、`delta`、`increase`）；Azure Blob Storage 更换 HTTP 客户端后消除最长 15 秒的延迟尖峰。

## 导读

25.8 的主线是「让 ClickHouse 更擅长读别人的文件」。Parquet reader v3 是这版最重要的工程：去掉 Arrow 中转层，把并行粒度从 row group 下推到列与 page，再叠加 page 级统计信息裁剪和 `PREWHERE`，于是同样的查询少读了三个数量级的数据。配套的是写入方向——Hive 风格分区让 ClickHouse 写出的目录能被整个湖仓生态读懂，Iceberg 则补上了删除、改列和 `ALTER UPDATE`。此外还有 Arrow Flight 与 PromQL 两个「接别人生态」的初版支持。读完你能判断：哪些能力已经可以试、哪些还挂着 experimental 开关。

---

又过了一个月，又到了发布新版本的时候！

ClickHouse 25.8 版本包含 **45 个新功能** 🌻 **47 项性能优化** 🏍 **119 个 bug 修复** 🐝

本次发布带来了更快的新 Parquet reader、Data Lake 改进、Hive 风格分区写入、PromQL 初版支持，以及更多内容！

## 新贡献者

特别欢迎 25.8 的所有新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

以下是新贡献者的名字：

*Alexei Fedotov, Bulat Sharipov, Casey Leask, Chris Crane, Dan Checkoway, Denny [DBA at Innervate], Evgenii Leko, Felix Mueller, Huanlin Xiao, Konstantin Dorichev, László Várady, Maruth Goyal, Nick, Rajakavitha Kodhandapani, Renat Bilalov, Rishabh Bhardwaj, RuS2m, Sahith Vibudhi, Sam Radovich, Shaohua Wang, Somrat Dutta, Stephen Chi, Tom Quist, Vladislav Gnezdilov, Vrishab V Srivatsa, Yunchi Pang, Zakhar Kravchuk, Zypperia, ackingliu, albertchae, alistairjevans, craigfinnelly, cuiyanxiang, demko, dorki, mlorek, rickykwokmeraki, romainsalles, saurabhoja, somratdutta, ssive7b, sunningli, xiaohuanlin, ylw510*

提示：如果你好奇我们是怎么生成这份名单的……[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

> 发布视频：[YouTube 回放](https://www.youtube.com/watch?v=HB_-vji9RB0)

也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2025-release-25.8/)。

## Parquet reader v3

### 由 Michael Kolupaev 贡献

ClickHouse 是为自家的 **MergeTree** 表设计的，但它也能直接查询 **Parquet、JSON、CSV、Arrow** 等 70 多种外部格式，无需先导入。大多数数据库会强迫你先把文件加载成原生格式，ClickHouse 跳过了这一步，却仍然给你完整的 SQL：join、窗口函数、170 多个聚合函数等等。

在这些格式中，**Parquet 地位特殊**：它是 **Iceberg**、**Delta Lake** 等现代 Lakehouse 表格式背后的存储层。所以近几年我们大力优化 Parquet，这是我们「让 ClickHouse 成为世界上查询 Parquet 最快的引擎」这一使命的一部分。

本次发布引入了新的、更快的 **原生 Parquet reader**（目前为实验特性）。此前那个非原生 reader 依赖 [Apache Arrow 库](https://github.com/apache/arrow/tree/main/cpp)：Parquet 文件先被解析成 [Arrow](https://arrow.apache.org/) 格式，再（以流式方式）[复制](https://github.com/ClickHouse/ClickHouse/blob/775b7d30c814bf9f28614b472d4ae8c10b39fa92/src/Processors/Formats/Impl/ArrowColumnToCHColumn.cpp)进 ClickHouse 原生的内存格式以便执行。新的原生 reader 去掉了这层额外开销，把 Parquet **直接读进 ClickHouse 的内存格式**，并行度和 I/O 效率都更好。

> 我们内部叫它 Yet Another Parquet Reader，因为它确实是第三个。第一次尝试（`input_format_parquet_use_native_reader`）开了头但没做完；第二次（v2）走到了 PR 阶段却停住了。现在有了 v3，我们终于有了一个完整集成的原生 Parquet reader。

接下来看看这个新 reader 解锁了什么：更好的并行度与更高效的 I/O。

### 更好的并行度

下图（出自我们[早前的深潜文章](https://clickhouse.com/blog/clickhouse-and-parquet-a-foundation-for-fast-lakehouse-analytics)）展示了 Parquet 文件在磁盘上的物理结构：

![Blog-release-25.8.001.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_release_25_8_001_4d2fc7259a.png)

这里不展开细节（可以读那篇深潜），只简单说：

**Parquet 文件是分层的：**

**① Row group** —— 水平切分，通常约 100 万行 / 约 500 MB。
**② Column chunk** —— 垂直切片，每个 row group 内每一列一个。
**③ Page** —— 最小单元，约 1 MB 的编码值块。

记住这个布局，ClickHouse 就据此在可用 CPU 核心间并行化 Parquet 查询。

旧 reader 已经支持**并行扫描多个 row group**，新 reader 更进一步：它不再只能并行处理整个 row group，而是**可以并发读取同一 row group 内的不同列**，在 row group 数量较少时也能提高 CPU 利用率。

而由于 ClickHouse 引擎几乎每个查询执行阶段（过滤、聚合、排序）都是并行的，新 reader 能无缝接入这个端到端并行的执行模型：

![1_25.8-release.png](https://clickhouse.com/uploads/1_25_8_release_88a03c5498.png)

① prefetch 线程——并行抓取多列。
② parsing 线程——并行解码列。
③ file stream——并发处理不同 Parquet 文件。
④ 处理 lane——跨 CPU 核心并行过滤、聚合、排序。

**注意新 reader 的 ① 预取更聪明**：它跑在独立的线程池里，只取真正需要的东西。例如非 PREWHERE 列要等 [PREWHERE](https://clickhouse.com/docs/optimize/prewhere) 做完、知道要读哪些 page 之后才预取，从而消除无用读取。*（下一节会多讲 PREWHERE。）*

并行处理 Parquet 数据能提升查询性能，但扫描的数据量对速度的影响同样巨大。这方面新 Parquet reader 也更高效！

### 更高效的 I/O

并行度加速了处理，而更聪明的过滤则从一开始就减少需要处理的数据量。

下图展示了 Parquet 为过滤所存储的元数据：

![Blog-release-25.8.003.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_release_25_8_003_8c3178fd05.png)

① **字典** —— 为低基数映射唯一值。
② **Page 统计** —— 每页的 min/max。
③ **布隆过滤器** —— 按列的提示，用于跳过无关数据。
④ **Row group 统计** —— 整个 row group 的 min/max。

此前 ClickHouse 的 Parquet reader 已经用 **row group 级**的 min/max 和布隆过滤器来避免扫描无关数据。

新的原生 reader 增加了 **page 级 min/max 过滤**和对 [**PREWHERE**](https://clickhouse.com/docs/optimize/prewhere) 的支持，效率更高。下面演示。

### Parquet reader 性能

新 Parquet reader 整体把 [ClickBench](https://benchmark.clickhouse.com/) 查询的性能平均提升了 **1.81 倍**——直接在 Parquet 文件上跑这些查询时，速度几乎翻倍：

![3_25.8-release.png](https://clickhouse.com/uploads/3_25_8_release_ca1207554d.png)

### 演示

为了演示 Parquet reader 的性能提升，我们在 ClickBench 使用的数据集上跑一条查询。

第 1 步：建一个目录，用来存放 ClickBench 的[匿名化 Web 分析数据集](https://clickhouse.com/docs/getting-started/example-datasets/metrica)（Parquet 格式）

```bash
mkdir ~/hits_parquet
cd ~/hits_parquet
```

第 2 步：下载 Parquet 格式的数据集：

```bash
wget --continue --progress=dot:giga 'https://datasets.clickhouse.com/hits_compatible/hits.parquet'
```

第 3 步：下载最新版 ClickHouse：

```bash
curl https://clickhouse.com/ | sh
```

第 4 步：以交互模式启动 clickhouse-local：

```bash
./clickhouse local
```

现在，用旧的 Parquet reader 实现跑一条涉及 `URL` 和 `EventTime` 列的典型分析查询：

```sql
SELECT URL, EventTime
FROM file('./hits_parquet/hits.parquet')
WHERE URL LIKE '%google%'
ORDER BY EventTime
LIMIT 10
FORMAT Null;
```

```text
0 rows in set. Elapsed: 1.513 sec. Processed 99.57 million rows, 14.69 GB (65.82 million rows/s., 9.71 GB/s.)
Peak memory usage: 1.36 GiB.
```

注意这条查询扫描并处理了 **9957 万行、14.69 GB**，耗时 **1.513 秒**。

接着，在启用新 Parquet reader 的情况下跑同一条查询：

```sql
SELECT URL, EventTime
FROM file('./hits_parquet/hits.parquet')
WHERE URL LIKE '%google%'
ORDER BY EventTime
LIMIT 10
FORMAT Null
SETTINGS
    input_format_parquet_use_native_reader_v3 = 1
```

```text
0 rows in set. Elapsed: 0.703 sec. Processed 14.82 thousand rows, 6.67 MB (21.07 thousand rows/s., 9.48 MB/s.)
Peak memory usage: 1.91 GiB.
```

现在查询只处理了 **4.82K 行、6.67 MB**，耗时 **0.703 秒**，快了约 **2 倍**。

这个提速来自 **page 级 min/max 过滤**与 **PREWHERE** 的组合。

* 有了 page 级统计，ClickHouse 能裁掉那些在 `URL` 列上不可能满足 WHERE 条件的整个 Parquet page。

* 有了 [PREWHERE](https://clickhouse.com/docs/optimize/prewhere)，ClickHouse 只为匹配的 URL 按 page 粒度读取 `EventTime` 值。

{{< figure src="/images/posts/clickhouse/blog-0339-clickhouse-release-25-08/01-flow.svg" caption="Parquet reader v3 的读取链路：prefetch 抓列、parsing 解码、按 page 级统计与 PREWHERE 裁剪后再进入处理 lane，剪掉的 page 根本不读。" >}}

> 💡 **译注**：为什么 page 级裁剪能带来三个数量级的差异？row group 级 min/max 只能告诉你「这个 100 万行的组里有没有可能命中」，一旦可能命中就整组读进来；而 page 只有约 1 MB，min/max 的区分度高得多，能把范围缩到几十行。这也解释了 `Processed` 从 9957 万行掉到 4.82K 行——真正被解码的数据只剩下命中 page 里的那些。写 Parquet 时若按 URL 这类高基数列做排序（sorting key），page 级统计的裁剪效率会显著高于随机分布。

### 为什么这很重要

快速的 Parquet 处理是 ClickHouse 作为 Lakehouse 引擎的地基。**Apache Iceberg**（以及 Delta Lake、Hudi 等）这些开放表格式都以 Parquet 作为存储层：

![4_25.8-release.png](https://clickhouse.com/uploads/4_25_8_release_50c98f2d38.png)

也就是说，每一条查 Iceberg 表的查询，最终都归结为引擎读取和处理 Parquet 文件的效率。

把 Parquet 读取做得更快更聪明，我们就让 ClickHouse 成为数据湖的高性能选择：在开放格式上直接给你原生引擎的原始速度。

## Hive 风格分区写入

### 由 Arthur Passos 贡献

ClickHouse 现在支持以 Hive 风格分区写入数据。数据按目录切分，目录结构表示分区键的取值。

我们看看它在 [S3 表引擎](https://clickhouse.com/docs/engines/table-engines/integrations/s3#partition-by)里怎么用。为了能在本地测试，我们用 MinIO，先安装 MinIO 客户端和服务端：

```bash
brew install minio/stable/minio
brew install minio/stable/mc
```

接着启动服务端：

```bash
minio server hive-data
```

然后创建一个 bucket：

```bash
mc alias set minio http://127.0.0.1:9000 minioadmin minioadmin
mc mb minio/taxis
```

```text
Added `minio` successfully.
Bucket created successfully `minio/taxis`.
```

我们从纽约出租车数据集下载一些 Parquet 文件：

```bash
curl "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2023-06.parquet" -o yellow_tripdata_2023-06.parquet
```

现在建表。我们按 `PULocationID` 和 `DOLocationID`（上车与下车地点）分区。

```sql
CREATE TABLE taxis
(
    VendorID              Int64,
    tpep_pickup_datetime  DateTime64(6),
    tpep_dropoff_datetime DateTime64(6),
    passenger_count       Float64,
    trip_distance         Float64,
    RatecodeID            Float64,
    store_and_fwd_flag    String,
    PULocationID          Int64,
    DOLocationID          Int64,
    payment_type          Int64,
    fare_amount           Float64,
    extra                 Float64,
    mta_tax               Float64,
    tip_amount            Float64,
    tolls_amount          Float64,
    improvement_surcharge Float64,
    total_amount          Float64,
    congestion_surcharge  Float64,
    airport_fee           Float64
)
ENGINE = S3(
    'http://127.0.0.1:9000/taxis',
    'minioadmin', 'minioadmin',
    format='Parquet', partition_strategy = 'hive'
)
PARTITION BY (PULocationID, DOLocationID);
```

接着把这些 Parquet 文件插进去：

```sql
INSERT INTO taxis
SELECT *
FROM file('*.parquet');
```

然后就可以这样查询：

```sql
SELECT DOLocationID, _path, avg(fare_amount)
FROM taxis
WHERE PULocationID = 199
GROUP BY ALL;
```

```text
┌─DOLocationID─┬─_path───────────────────────────────────────────────────────────────┬─avg(fare_amount)─┐
│           79 │ taxis/PULocationID=199/DOLocationID=79/7368231474740330498.parquet  │             45.7 │
│          163 │ taxis/PULocationID=199/DOLocationID=163/7368231447649320960.parquet │               52 │
│          229 │ taxis/PULocationID=199/DOLocationID=229/7368231455001935873.parquet │             37.3 │
│          233 │ taxis/PULocationID=199/DOLocationID=233/7368231484399812609.parquet │             49.2 │
│           41 │ taxis/PULocationID=199/DOLocationID=41/7368231474941657088.parquet  │             31.7 │
│          129 │ taxis/PULocationID=199/DOLocationID=129/7368231437356498946.parquet │               10 │
│           70 │ taxis/PULocationID=199/DOLocationID=70/7368231504532471809.parquet  │                3 │
│          186 │ taxis/PULocationID=199/DOLocationID=186/7368231493912494080.parquet │             44.3 │
└──────────────┴─────────────────────────────────────────────────────────────────────┴──────────────────┘
```

## Data Lake 改进

### 由 Konstantin Vedernikov 贡献

ClickHouse 的 Data Lake 支持也获得了改进。通过 `IcebergS3` 表引擎，你现在可以创建 Apache Iceberg 表、插入数据、删除数据、更新数据，以及调整 schema。

先从一个用 `IcebergLocal` 表引擎建的表开始：

```sql
CREATE TABLE demo (c1 Int32)
ENGINE = IcebergLocal('/Users/markhneedham/Downloads/ice/');
```

向 Iceberg 写入仍属实验特性，需要先打开下面的配置：

```bash
SET allow_experimental_insert_into_iceberg=1;
```

插入一些数据：

```sql
INSERT INTO demo VALUES (1), (2), (3);
```

查询该表：

```sql
SELECT *
FROM demo;
```

如预期，有三行：

```text
┌─c1─┐
│  1 │
│  2 │
│  3 │
└────┘
```

接着删掉 `c1=3` 的行：

```sql
DELETE FROM demo WHERE c1=3;
```

再查一次：

```text
┌─c1─┐
│  1 │
│  2 │
└────┘
```

很好，少了一行。下一步我们改表 DDL，加一列：

```sql
ALTER TABLE demo
ADD column c2 Nullable(String);
```

再查一次：

```text
┌─c1─┬─c2───┐
│  1 │ ᴺᵁᴸᴸ │
│  2 │ ᴺᵁᴸᴸ │
└────┴──────┘
```

完美，新列全是 null。我们插入一行新数据：

```sql
INSERT INTO demo VALUES (4, 'Delta Kernel');
```

然后再查一次表！

```text
┌─c1─┬─c2───────────┐
│  4 │ Delta Kernel │
│  1 │ ᴺᵁᴸᴸ         │
│  2 │ ᴺᵁᴸᴸ         │
└────┴──────────────┘
```

现在把 `c1=1` 那一行的 `c2` 更新一下：

```sql
ALTER TABLE demo
 (UPDATE c2 = 'Equality delete' WHERE c1 = 1);
```

最后再查一次：

```text
┌─c1─┬─c2──────────────┐
│  1 │ Equality delete │
│  4 │ Delta Kernel    │
│  2 │ ᴺᵁᴸᴸ            │
└────┴─────────────────┘
```

我们可以看看这些操作在 bucket 里生成了哪些底层文件，运行下面的命令：

```bash
$ tree ~/Downloads/ice
```

```text
/Users/markhneedham/Downloads/ice
├── data
│   ├── 8ef82353-d10c-489d-b1c4-63205e2491e4-deletes.parquet
│   ├── c5080e90-bbee-4406-9c3f-c36f0f47f89f-deletes.parquet
│   ├── data-369710b6-6b9c-4c68-bc76-c62c34749743.parquet
│   ├── data-4297610d-f152-4976-a8aa-885f0d29e172.parquet
│   └── data-b4a9533f-2c6d-4f5f-bff9-3a4b50d72233.parquet
└── metadata
    ├── 50bb92f9-1de1-4e27-98bc-1f5633b71025.avro
    ├── 842076c9-5c9a-476c-9083-b1289285518d.avro
    ├── 99ef0cd6-f702-4e5a-83e5-60bcc37a2dcf.avro
    ├── b52470e3-2c24-48c8-9ced-e5360555330a.avro
    ├── c4e99628-5eb8-43cc-a159-3ae7c3d18f48.avro
    ├── snap-1696903795-2-4ca0c4af-b3a8-4660-be25-c703d8aa88be.avro
    ├── snap-2044098852-2-e9602064-a769-475c-a1ae-ab129a954336.avro
    ├── snap-22502194-2-86c0c780-60a7-4896-9a29-a2317ad6c3f6.avro
    ├── snap-227376740-2-37010387-0c95-4355-abf7-1648282437cd.avro
    ├── snap-326377684-2-0d0d0b37-8aec-41c0-99ce-f772ab9e1f6b.avro
    ├── v1.metadata.json
    ├── v2.metadata.json
    ├── v3.metadata.json
    ├── v4.metadata.json
    ├── v5.metadata.json
    ├── v6.metadata.json
    └── v7.metadata.json
```

可以从 ClickHouse 里用 `DROP TABLE demo` 删表，但要注意这**不会**删除存储 bucket 里的底层表。

Data Lake 支持还有其他更新，包括：

* Iceberg 写入现在支持 REST 与 Glue catalog。
* REST 与 Glue catalog 中的 Iceberg 表支持 `DROP TABLE`。
* Delta Lake 表支持写入与时间旅行。

Unity、REST、Glue、Hive Metastore 四个 catalog 也从实验状态升级为 **beta**。

## `_table` 虚拟列在所有地方可用

### 由 Xiaozhe Yu 贡献

`merge` 表函数（可以并发查询多张表）提供了 `_table` 虚拟列，用来追踪某行结果来自哪张底层表。现在这个虚拟列在其他查询里也可用了。

例如，假设我们有另一张表 `foo`，定义如下：

```sql
CREATE TABLE foo
(
  c1 Int,
  c2 String,
  c3 String
)
ORDER BY c1;

INSERT INTO foo VALUES (7, 'ClickHouse', 'ClickStack');
```

我们针对这张表和 `icebergLocal` 表函数写一条查询：

```sql
SELECT c1, c2,
FROM icebergLocal('/Users/markhneedham/Downloads/ice')
UNION ALL
SELECT c1, c2
FROM foo;
```

```text
┌─c1─┬─c2──────────────┐
│  1 │ Equality delete │
│  7 │ ClickHouse      │
│  4 │ Delta Kernel    │
│  2 │ ᴺᵁᴸᴸ            │
└────┴─────────────────┘
```

现在可以用 `_table` 虚拟列，从而知道每一行来自 `UNION ALL` 的哪一部分：

```sql
SELECT c1, c2, _table
FROM icebergLocal('/Users/markhneedham/Downloads/ice')
UNION ALL
SELECT c1, c2, _table
FROM foo;
```

```text
┌─c1─┬─c2──────────────┬─_table───────┐
│  7 │ ClickHouse      │ foo          │
│  1 │ Equality delete │ icebergLocal │
│  4 │ Delta Kernel    │ icebergLocal │
│  2 │ ᴺᵁᴸᴸ            │ icebergLocal │
└────┴─────────────────┴──────────────┘
```

## S3 安全特性

### 由 Artem Brustovetski 贡献

这个版本又为 S3 上的数据增加了若干安全特性。

现在可以在 `s3` 表函数中使用自定义 IAM role：

```sql
SELECT *
FROM s3('s3://mybucket/path.csv', CSVWithNames,
    extra_credentials(role_arn =
'arn:aws:iam::111111111111:role/ClickHouseAccessRole-001'));
```

也可以为 S3 中特定 URL 定义 GRANT，而不是对所有 S3 bucket 授权：

```sql
GRANT READ ON S3('s3://foo/.*')
TO user;
```

## Arrow Flight 集成

### 由 zakr600、Vitaly Baranov 贡献

[Arrow Flight](https://arrow.apache.org/docs/format/Flight.html) 是一个高性能数据交换协议，基于 Apache Arrow 的列式内存格式，用 gRPC 传输。与传统的行式协议不同，Arrow Flight 在传输过程中保持数据的原生列式表示，消除昂贵的序列化开销，因此特别适合分析型负载。可以把它看作 ODBC、JDBC 这类协议的现代高效替代品，专为列式数据处理时代设计。

ClickHouse 现在包含初版 Arrow Flight 支持，可以在 Arrow Flight 生态中同时充当客户端和服务端。作为客户端，ClickHouse 可以用 `arrowflight` 表函数查询远程 Arrow Flight 数据源；作为服务端，它可以把数据暴露给 PyArrow 等兼容 Arrow Flight 的客户端或支持该协议的其他系统。

这提供了一条新的集成路径，让 ClickHouse 能与不断壮大的 Arrow 原生工具与应用生态协作。虽然这还是一项新兴能力，但 Arrow Flight 支持是 ClickHouse 迈向「在自有协议之外兼容更广泛列式数据处理流程」的第一步。

先看如何把 ClickHouse 当作 Arrow Flight 服务端。需要指定它监听的端口。你可能还需要指定 `listen_host`，否则它可能会尝试监听 IPv6 地址，而有些系统并不支持。

```yaml
arrowflight_port: 6379
arrowflight:
  enable_ssl: false
listen_host: "127.0.0.1"
```

然后启动 ClickHouse Server：

```bash
./clickhouse server
```

你应该能看到这样一行：

```text
Application: Listening for Arrow Flight compatibility protocol: 127.0.0.1:6379
```

接着启动 ClickHouse Client：

```bash
./clickhouse client
```

然后基于纽约出租车数据集建一张表：

```sql
CREATE TABLE taxis
ORDER BY VendorID
AS SELECT *
FROM url('https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2023-06.parquet')
SETTINGS schema_inference_make_columns_nullable = 0;
```

完成后，启动以 pyarrow 为依赖的 iPython REPL：

```bash
uv run --with pyarrow --with ipython ipython
```

然后运行下面的代码计算平均小费与平均乘客数：

```python
import pyarrow.flight as fl

client = fl.FlightClient("grpc://localhost:6379")
token = client.authenticate_basic_token("default", "")

ticket = fl.Ticket(b"SELECT avg(tip_amount), avg(passenger_count) FROM taxis LIMIT 10")
call_options = fl.FlightCallOptions(headers=[token])

try:
    reader = client.do_get(ticket, call_options)

    table = reader.read_all()
    print("Table shape:", table.shape)
    print("Schema:", table.schema)
    print("nData:")
    print(table)
except Exception as e:
    print(f"Error: {e}")
```

```text
Table shape: (1, 2)
Schema: avg(tip_amount): double not null
avg(passenger_count): double not null

Data:
pyarrow.Table
avg(tip_amount): double not null
avg(passenger_count): double not null
----
avg(tip_amount): [[3.5949154187456926]]
avg(passenger_count): [[1.327664447087808]]
```

如前所述，ClickHouse 也能充当 Arrow Flight 客户端。这通过 `arrowFlight` 表函数或 `ArrowFlight` 表引擎完成。

然后就可以这样查询 Arrow Flight 服务端：

```sql
SELECT *
FROM arrowflight('localhost:6379', 'dataset');
```

## PromQL 初版支持

### 由 Vitaly Baranov 贡献

这个版本还增加了对 PromQL（Prometheus 查询语言）的初版支持。
在 ClickHouse client 里设置 `dialect='promql`，并用 `promql_table_name='X'` 指向一张时序表即可使用。
然后就能跑这样的查询：

```sql
rate(ClickHouseProfileEvents_ReadCompressedBytes[1m])[5m:1m]
```

也可以把 PromQL 查询包在 SQL 语句里：

```sql
SELECT *
FROM prometheusQuery('up', ...)
```

截至 25.8，只支持 `rate`、`delta` 和 `increase` 三个函数。

## Azure Blob Storage 性能改进

### 由 Alexander Sapin 贡献

AWS S3、GCP、Azure Blob Storage 这类对象存储是复杂的分布式系统，各有各的怪脾气。延迟尤其容易出问题：我们观察到偶发的意外延迟尖峰，能到 5 秒、10 秒、15 秒……

几年前我们用自己实现的 HTTP 客户端解决了 AWS 和 GCP 上的这个问题：
- 对多个端点使用多条连接
- 轮转端点以更好地分散负载
- 一旦出现软超时就立刻发出第二个请求
- 积极地进行大量推测性重试

现在我们也解决了 Azure Blob Storage 的延迟问题：用我们的实现替换了 Azure SDK 里的 HTTP 客户端，复用与 AWS S3 相同的激进重试逻辑。

结果：

不再有延迟尖峰！

该特性默认开启，可以通过 `azure_sdk_use_native_client=false` 回到旧实现。

## 总结

- **Parquet reader v3 是这版最重要的工程收益**：去掉 Arrow 中转、把并行粒度下推到列与 page、叠加 page 级统计与 `PREWHERE`，ClickBench 查询平均快 1.81 倍，Demo 查询从扫描 14.69 GB 降到 6.67 MB。注意它仍是实验特性，需要 `input_format_parquet_use_native_reader_v3 = 1` 手动开启。
- **读写两个方向同时补齐**：读靠新 reader，写靠 Hive 风格分区（`partition_strategy = 'hive'`）——写出的目录能被 Hive / Spark / Iceberg 生态直接消费。分区键的选择直接决定目录数量，高基数列组合要小心小文件问题。
- **Iceberg 写入仍是实验特性**，需要 `allow_experimental_insert_into_iceberg=1` 才能 `INSERT`；`DROP TABLE` 不会清理 bucket 里的底层数据，删表与删数据是两件事。
- **Arrow Flight 与 PromQL 都是「初版」**：Arrow Flight 目前只能查询 `default` 库（可用 `Alias` 表引擎绕开），PromQL 只支持 `rate`、`delta`、`increase`。适合验证集成可行性，不适合直接上生产。
- **Azure 的延迟尖峰靠换 HTTP 客户端解决**，与 AWS/GCP 复用同一套推测性重试逻辑，默认开启，可用 `azure_sdk_use_native_client=false` 回退。
- 一句话：25.8 把 ClickHouse 往「湖仓引擎」的位置又推了一步——读 Parquet 更快，写出去的文件别人也能读。
