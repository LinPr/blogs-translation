# 推出 chdb Postgres 扩展：从云存储高性能导入数据

> 原文标题：Introducing chdb Postgres extension: High-performance imports from cloud storage
> 原文链接：https://clickhouse.com/blog/introducing-chdb-postgres
> 发布日期：2026-09-08
> 原文作者：David Wheeler

---

## 核心要点

- 新发布的 Postgres 扩展 [chdb](https://pgxn.org/dist/chdb/) 把 [chDB 库](https://clickhouse.com/docs/chdb)——一个进程内的 [ClickHouse](https://github.com/ClickHouse/ClickHouse) 引擎——接进 Postgres，扩展现有的 `COPY` 导入导出能力。
- 在 100 万行宽表的 NYC Taxi 数据集上，chdb 导入 CSV / JSON / Parquet 的耗时约为 [pg_duckdb](https://github.com/duckdb/pg_duckdb) 与 [pg_lake](https://github.com/Snowflake-Labs/pg_lake) 的 **1/2 到 1/3**；[aws_s3](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_PostgreSQL.S3Import.html) 性能接近，但支持的数据格式少得多。
- 压缩算法支持 **gzip、zstd、lz4、bz2、snappy、brotli**；数据格式覆盖 TSV、CSV、JSON、BSON、Protobuf、Avro、Parquet、Arrow、ORC、CapnProto、MsgPack 等，新的格式随 ClickHouse 上游自动获得。
- 包内提供两个组件：`CREATE EXTENSION` 形态的 **chdb**（提供 `chdb_query()`）与 hook 模块 **chdb_hook**（接管 `COPY`）。
- 关键架构选择是**不把 chDB 链进 Postgres 进程**：扩展按需拉起一个 helper 程序，通过 `STDIN` / `STDOUT` / `STDERR` 加一个配置管道通信，命令跑完就退出、把资源还给 Postgres。
- URL 支持 `file`、`http(s)`、`s3`、`gs`/`gcs`/`oss`、`az`/`azure`/`abfss`/`abfs`、`hdfs`，并可用通配符并发抓取多个文件。

## 导读

这篇文章回答一个很务实的问题：Postgres 想做「从 S3 上的 Parquet 直接建表」这件事，有哪几种实现路径，各自的代价是什么。作者先给出与 pg_duckdb、pg_lake、aws_s3 的横向基准，再说明 chdb 选择了一条不同的路——把 chDB 放进一个按需启动的 helper 进程，而不是嵌进 Postgres 后端或用后台 worker。文中把三类方案的取舍逐条列了出来（aws_s3 只会下载再交给 COPY、pg_duckdb 为偶尔一次的 COPY 背了整个 DuckDB、pg_lake 常驻服务持续占资源），因此读完你不只是知道 chdb 更快，还知道它为什么快、以及这份快是用什么换来的。

---

我们很高兴宣布一个新的 Postgres 扩展：[chdb](https://pgxn.org/dist/chdb/)。这个扩展通过 [chDB 库](https://clickhouse.com/docs/chdb)——一个进程内的 [ClickHouse](https://github.com/ClickHouse/ClickHouse) 引擎——扩展了 Postgres 的导入导出能力，可以在你喜欢的各种云存储系统上的海量[数据格式](https://clickhouse.com/docs/reference/formats/index)之间做高效、灵活的转换。

## 基准测试 {#benchmark}

我们说的*高效*，是真的*非常*高效！我们把 [chdb](https://pgxn.org/dist/chdb/) 以多种数据格式导入 [NYC Taxi 数据集](https://clickhouse.com/docs/get-started/quickstarts/tutorial)（100 万行、宽表）的性能，与另外三个 Postgres 扩展做了对比，数据都从同一个区域就近的 [AWS S3](https://aws.amazon.com/s3/) 桶读取。看图吧！

![](https://clickhouse.com/uploads/pg_chdb_sep2026_image1_dark_f0b53a5236.png)

> 为了尽量减少差异、并让测量针对扩展本身的性能而不是基础设施，[chdb](https://pgxn.org/dist/chdb/)、[pg_lake](https://github.com/Snowflake-Labs/pg_lake) 和 [pg_duckdb](https://github.com/duckdb/pg_duckdb) 的基准测试跑在 `r8id.xlarge` 规格的 [ClickHouse Managed Postgres](https://clickhouse.com/cloud/postgres) 服务上，4 vCPU、32 GB 内存；[aws_s3](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_PostgreSQL.S3Import.html) 的基准测试跑在一台 `db.r8g.xlarge` 的 [AWS RDS](https://aws.amazon.com/rds/postgresql/) 主机上，同样是 4 vCPU、32 GB 内存。每个导入任务的结果取三次运行的平均值。细节见[基准测试源码](https://github.com/ClickHouse/pg_chdb/blob/main/dev/benchmark/)。

在四个扩展中，[chdb](https://pgxn.org/dist/chdb/) 的性能最为稳定。同样基于 [DuckDB](https://duckdb.org) 的 [pg_duckdb](https://github.com/duckdb/pg_duckdb) 和 [pg_lake](https://github.com/Snowflake-Labs/pg_lake) 从 CSV、JSON 和 Parquet 导入数据的耗时大约是它的 2–3 倍。只有 [aws_s3](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_PostgreSQL.S3Import.html) 的性能接近 [chdb](https://pgxn.org/dist/chdb/)，但它支持的数据格式要有限得多。

## 数据格式 {#data_formats}

我们提过数据格式吗？[chdb](https://pgxn.org/dist/chdb/) 扩展可以读写一大堆数据格式——也就是 [ClickHouse 自身支持](https://clickhouse.com/docs/reference/formats/index)的全部格式。下表汇总了我们对比的这几个扩展所支持的数据格式与压缩算法；请注意，这里列出的 [chdb](https://pgxn.org/dist/chdb/) 格式只是[它支持的格式](https://clickhouse.com/docs/reference/formats/index)的一个子集：

| 扩展 | 压缩 | 数据格式 |
| --------- | ------------------------------------ | -------------------------------- |
| aws_s3    | 无                                 | Text (TSV)、CSV、Postgres Binary |
| pg_lake   | gzip、zstd、snappy（仅 Parquet）    | CSV、JSON、Parquet               |
| pg_duckdb | gzip、zstd、snappy（仅 Parquet）    | CSV、JSON、Parquet               |
| chdb      | gzip、zstd、lz4、bz2、snappy、brotli | TSV、CSV、JSON、BSON、Prometheus、Protobuf、Avro、Parquet、Arrow、XML、CapnProto、Markdown、MsgPack、ORC，以及[更多](https://clickhouse.com/docs/reference/formats/index)！ |

随着 [ClickHouse](https://github.com/ClickHouse/ClickHouse) 和 [chDB 库](https://clickhouse.com/docs/chdb)增加更多格式，[chdb](https://pgxn.org/dist/chdb/) 扩展会免费获得这些能力！

我们针对其中多种格式基准测试了 [chdb](https://pgxn.org/dist/chdb/) 加载 [NYC Taxi 数据集](https://clickhouse.com/docs/get-started/quickstarts/tutorial)的性能，表现相当一致：

![](https://clickhouse.com/uploads/pg_chdb_sep2026_image2_dark_be65cf7ea0.png)

为了与其他扩展保持可比，我们使用了 [JSONCompact](https://clickhouse.com/docs/reference/formats/JSON/JSONCompact) 格式。其他 JSON 格式，例如 [JSONCompactEachRow](https://clickhouse.com/docs/reference/formats/JSON/JSONCompactEachRow)，会更接近其他格式的性能水平。

## 用法 {#usage}

[chdb](https://pgxn.org/dist/chdb/) 包附带两个扩展：一个名为 chdb 的 [CREATE EXTENSION](https://www.postgresql.org/docs/current/sql-createextension.html) 扩展，以及一个名为 chdb_hook 的 [hook 模块](https://wiki.postgresql.org/wiki/PostgresServerExtensionPoints#Hooks)。

### chdb 扩展

chdb 扩展（[文档](https://pgxn.org/dist/chdb/doc/chdb.html)）提供 `chdb_query()` 函数，用于执行单条 chDB 查询。例如这条查询：

```sql
SELECT * FROM chdb_query($$
  SELECT * FROM s3('s3://datasets-documentation/my-test-bucket-768/some_prefix/some_file_1.csv');
$$) AS (id int, months int, days int);
```

输出：

```shell
 id | months | days
----+--------+------
  1 |      2 |    3
  3 |      2 |    1
  4 |      5 |    6
(3 rows)
```

### chdb_hook 模块

`chdb_hook` 模块（[文档](https://pgxn.org/dist/chdb/doc/chdb_hook.html)）挂进 [COPY](https://www.postgresql.org/docs/current/sql-copy.html) 命令，从而把数据拷到 [AWS S3](https://aws.amazon.com/s3/)、[Google Cloud Storage](https://cloud.google.com/storage)、[Azure Blob Storage](https://azure.microsoft.com/en-us/products/storage/blobs/)、文件或 HTTP URL，或从中拷出。下面这个例子从 S3 上的一个 CSV 文件加载记录：

```sql
CREATE TABLE times (
    id     INT NOT NULL,
    months INT NOT NULL,
    days   INT NOT NULL
);

LOAD 'chdb_hook';
COPY times FROM 's3://datasets-documentation/my-test-bucket-768/some_prefix/some_file_1.csv';
```

之后 `times` 表里就含有该文件的记录：

```shell
# SELECT * FROM times;
 id | months | days
----+--------+------
  1 |      2 |    3
  3 |      2 |    1
  4 |      5 |    6
(3 rows)
```

[CREATE TABLE](https://www.postgresql.org/docs/current/sql-createtable.html) 命令也可以从这样的 URL 推导列定义并加载行。试试这一句（本文所有 URL 都指向真实数据文件）：

```sql
CREATE TABLE reviews () WITH (
    copy_from = 's3://datasets-documentation/amazon_reviews/amazon_reviews_2015.snappy.parquet'
);
```

得到的、已完整加载的表结构如下：

|      列       |     类型      |
|------------------ | ------------- |
| review_date       | integer       |
| marketplace       | text          |
| customer_id       | numeric(20,0) |
| review_id         | text          |
| product_id        | text          |
| product_parent    | numeric(20,0) |
| product_title     | text          |
| product_category  | text          |
| star_rating       | smallint      |
| helpful_votes     | bigint        |
| total_votes       | bigint        |
| vine              | boolean       |
| verified_purchase | boolean       |
| review_headline   | text          |
| review_body       | text          |

## 数据类型 {#data_types}

和 [pg_clickhouse](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/) 一样，[chdb](https://pgxn.org/dist/chdb/) 依赖只含头文件的 [pg-clickhouse-c](https://github.com/ClickHouse/pg-clickhouse-c/) 库在 ClickHouse 与 Postgres 之间转换值，包括它的[类型映射](https://github.com/ClickHouse/pg-clickhouse-c/#type-mapping)，就像上面那个 `CREATE TABLE` 例子一样。当前版本几乎把 ClickHouse 的所有类型都映射到了 Postgres 类型，反过来也一样。这些映射在大多数情况下都能用；当它们不能用时，用 `structure` 选项告诉 [chdb](https://pgxn.org/dist/chdb/) 该用哪个类型。

举例来说，[pg-clickhouse-c](https://github.com/ClickHouse/pg-clickhouse-c/) 会把 Postgres 的 JSON 值映射成 ClickHouse 的 String，因为 [ClickHouse JSON](https://clickhouse.com/docs/reference/data-types/newjson) 目前只识别 JSON *对象*，而 Postgres 的 JSON 支持对象、数组以及 JSON 标量值。但如果你通过一个 check 约束确信自己的 JSON 列只包含对象：

```sql
CREATE TABLE projects (
    name   TEXT PRIMARY KEY,
    meta   JSON NOT NULL CHECK (json_typeof(meta) = 'object')
);

INSERT INTO projects
VALUES ( 'chdb',   '{"status": "release"}' ),
       ( 'walrus', '{"status": "revise"}'  );
```

那么为了享受 [Parquet JSON](https://parquet.apache.org/docs/file-format/types/logicaltypes/#json) 这类对象感知存储格式带来的灵活性和存储效率，可以用 `structure` 选项把它映射到 [ClickHouse JSON](https://clickhouse.com/docs/reference/data-types/newjson)：

```sql
COPY projects to 'file:///tmp/projects.parquet' (
    structure 'name String, meta JSON'
);
```

## 云存储 URL {#cloud_storage_urls}

[chdb_hook](https://pgxn.org/dist/chdb/doc/chdb_hook.html) 扩展可以读写你喜欢的各种存储平台。它从 URL 的 scheme 判断该用哪个协议。

| Scheme                        | 目标                               |
| ------------------------------ | ------------------------------------ |
| `file`                         | Postgres 服务器上的绝对路径 |
| `http`、`https`                | HTTP URL                             |
| `s3`                           | [AWS S3](https://aws.amazon.com/s3/)                             |
| `gs`、`gcs`、`oss`             | [Google Cloud Storage](https://cloud.google.com/storage)               |
| `az`、`azure`、`abfss`、`abfs` | [Azure Blob Storage](https://azure.microsoft.com/en-us/products/storage/blobs/) 或 [Azure ABFS](https://learn.microsoft.com/en-us/azure/storage/blobs/data-lake-storage-introduction-abfs-uri) |
| `hdfs`                         | [Hadoop Distributed File System](https://en.wikipedia.org/wiki/Apache_Hadoop#Overview)     |

URL 还可以使用多种[通配符](https://pgxn.org/dist/chdb/doc/chdb_hook.html#Path.Wildcards)，并发抓取多个文件。回到上面那个 `CREATE TABLE` 例子，这条命令会从 S3 找到并导入六个文件：

```sql
CREATE TABLE times () WITH (
    copy_from = 's3://datasets-documentation/my-test-bucket-768/{some,another}_prefix/some_file_{1..3}.csv'
);
```

之后 `times` 表里就含有它加载的每个文件的记录：

```shell
SELECT * FROM times;
 c1 | c2 | c3
----+----+----
  1 |  2 |  3
  3 |  2 |  1
  4 |  5 |  6
  1 |  2 |  3
  3 |  2 |  1
  4 |  5 |  6
  1 |  2 |  3
  3 |  2 |  1
  4 |  5 |  6
  1 |  2 |  3
  3 |  2 |  1
  4 |  5 |  6
  1 |  2 |  3
  3 |  2 |  1
  4 |  5 |  6
  1 |  2 |  3
  3 |  2 |  1
  4 |  5 |  6
 (18 rows)
```

## 架构 {#architecture}

支持如此繁多的数据格式和云平台，意味着需要一大堆依赖。我们通过把这个问题委托给 [chDB 库](https://clickhouse.com/docs/chdb)来避免自己管理这些依赖。但把这个库加载进 Postgres 后端又太重了，尤其是对于「每天从数据源加载一次」这种典型的偶发或周期性任务而言。

因此各类数据加载扩展用了不同的办法来应对这种库的体积与复杂度：

*   [aws_s3](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_PostgreSQL.S3Import.html) 只是把文件下载到本地文件系统，然后把控制权交给 [COPY](https://www.postgresql.org/docs/current/sql-copy.html)；这也解释了它为什么只支持 [AWS S3](https://aws.amazon.com/s3/) 源，以及仅限 Postgres [COPY](https://www.postgresql.org/docs/current/sql-copy.html) 支持的格式
*   [pg_duckdb](https://github.com/duckdb/pg_duckdb) 把 [DuckDB](https://duckdb.org) 引擎嵌进 Postgres 后端，对偶发的 [COPY](https://www.postgresql.org/docs/current/sql-copy.html) 需求来说是大材小用
*   [pg_lake](https://github.com/Snowflake-Labs/pg_lake) 跑一个独立的、由 [DuckDB](https://duckdb.org) 驱动的服务，通过 [libpq 协议](https://www.postgresql.org/docs/current/libpq.html)与它通信，这会永久占用 Postgres 主机上的资源

[chdb 扩展](https://pgxn.org/dist/chdb/)采用了它自己独特的架构：它把 [chDB 库](https://clickhouse.com/docs/chdb)嵌进一个独立的 helper 程序里。扩展本身和 [chdb_hook](https://pgxn.org/dist/chdb/doc/chdb_hook.html) 都不链接 chDB。相反，它们按需启动这个 helper 程序，并通过一条高效的内存内通道与它通信：文件描述符（`STDIN`、`STDOUT`、`STDERR`，外加一个用于传递配置信息）。

{{< figure src="/images/posts/clickhouse/blog-0568-introducing-chdb-postgres/01-flow.svg" caption="chdb 扩展的进程边界：Postgres 后端只在执行命令时按需拉起 helper 程序，chDB 库和它的全部依赖都活在这个子进程里，结果以 ClickHouse Native 格式经 STDOUT 回传，命令结束即退出。" >}}

这种设计让 [chDB 库](https://clickhouse.com/docs/chdb)占用的资源不超过执行单条命令所需的量。它同时把 PostgreSQL 集群本身与[内存耗尽](https://en.wikipedia.org/wiki/Out_of_memory)问题隔离开来——如果改用[后台 worker](https://www.postgresql.org/docs/current/bgworker.html) 共享内存，就会遭遇那类问题。

当 helper 程序执行完一条命令、并把所有结果传给后端之后（用 [ClickHouse Native](https://clickhouse.com/docs/reference/formats/Native) 格式，直接从源头来），它就简单清理并退出，把服务器资源留给最重要的那个服务：PostgreSQL。

```shell
                  +-------------+
                  |   helper    |
+----------+      |    app      |      +------+
| Postgres |      | +---------+ |      | chDB |
| Backend  |<---->| |  chDB   | |<---->| Data |
+----------+      | | Library | |      +------+
                  | +---------+ |
                  +-------------+
```

> 💡 **译注**：为什么值得为「启动一个子进程」付出代价？因为 Postgres 是一个多进程、共享内存的架构：任何链接进后端的动态库，其内存分配都会落在 `postgres` 的地址空间里，一旦 OOM 就是整个实例被内核杀掉，连接全部断开。放进后台 worker 也没解决问题，因为 worker 共享同一套共享内存缓冲。把 chDB 关进一个按需启动、跑完即走的子进程，等于给这个「重依赖」划了一道进程边界——最坏情况只是这一条 `COPY` 失败。代价是每次导入多一次进程启动和 IPC 开销，但对「一天加载一次」的场景这笔账显然划算。

## 下一步是什么？ {#whats_next}

我们计划继续把 [chdb](https://pgxn.org/dist/chdb/) 做得更好。可能的路线图项包括：

*   补全类型映射。我们正在逐步填补 Postgres 与 ClickHouse 数据类型之间的空白，这对 [chdb](https://pgxn.org/dist/chdb/) 和 [pg_clickhouse](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/) 都有好处。
*   通过凭据链实现对对象存储的访问控制。目前读写对象存储所需的凭据必须在每次 [chdb](https://pgxn.org/dist/chdb/) 调用中显式传入。我们希望能支持由服务器配置的、透明的凭据机制。
*   支持 `COPY (query) TO`
*   支持在 [COPY](https://www.postgresql.org/docs/current/sql-copy.html) 上使用 `WHERE` 条件
*   支持现有的全部 [COPY](https://www.postgresql.org/docs/current/sql-copy.html) 选项
*   支持 [Iceberg](https://iceberg.apache.org) 格式
*   直接从存储查询文件

## 试一试 {#give_it_a_try}

你可以在所有常见渠道找到 [chdb 扩展](https://pgxn.org/dist/chdb/)，包括 [GitHub](https://github.com/ClickHouse/pg_chdb) 和 [PGXN](https://pgxn.org/dist/chdb/)。我们也把它作为更大的 [pg_clickhouse](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/) 包的一部分，在 [ClickHouse Managed Postgres](https://clickhouse.com/cloud/postgres) 上提供；联系你的支持人员，把 `chdb_hook` 加进你的默认配置，或者直接用 `psql` 或你喜欢的客户端连上超级用户账号，执行 `CREATE EXTENSION chdb;` 或 `LOAD 'chdb_hook';` 就可以开始了！

---

## 立即上手 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 $300 免费额度。

[立即注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-1837-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=1837)

---

## 总结

- **chdb 的快来自两件事：底下的 chDB/ClickHouse 引擎，以及它没有把这份重量塞进 Postgres 进程。** 基准里 CSV / JSON / Parquet 都比 DuckDB 系的两个扩展快 2–3 倍，但这只是这台 4 vCPU / 32 GB 机器、这份 100 万行数据集上的结果，不能直接外推到别的负载。
- **格式覆盖面是这个扩展最实用的部分。** 六种压缩算法、十几种数据格式，且随 ClickHouse 上游自动增长——这一点上 aws_s3 完全没法比，它只能处理三种格式。
- **两个组件分工明确**：`chdb_query()` 用于即席执行一条 chDB 查询，`chdb_hook` 接管 `COPY` 与 `CREATE TABLE ... WITH (copy_from = ...)`，后者是从云存储直接建表的主力。
- **进程边界是这份设计的核心取舍。** 用 helper 程序把 chDB 关在外面，换来的是 OOM 不外溢到 Postgres 实例；付出的是每次调用一次进程启动和 IPC 开销，适合周期性批量导入而不是高频小查询。
- **通配符让多文件导入变成一行 SQL**，`{some,another}_prefix/some_file_{1..3}.csv` 会在服务端并发抓取，不需要先写脚本把文件列表拼出来。
- **目前的短板在凭据管理**：对象存储的访问凭据必须每次显式传，凭据链与 `COPY (query) TO`、`WHERE` 条件、Iceberg 都还在路线图上。
