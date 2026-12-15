# ClickHouse 25.4 发布：惰性物化、MergeTree 数据湖与 Iceberg 时间旅行

> 原文标题：ClickHouse Release 25.4
> 原文链接：https://clickhouse.com/blog/clickhouse-release-25-04
> 发布日期：2025-05-06
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 25.4 包含 **25** 个新功能、**23** 项性能优化、**58** 个 bug 修复。
- **惰性物化**（lazy materialization，`query_plan_optimize_lazy_materialization`）让带排序的 `ORDER BY ... LIMIT N` 查询只在最后回读被选中的那几行的其余列：Amazon 评论数据集上同一查询从 **219 秒 / 71.38 GB** 降到 **0.139 秒 / 1.81 GB**，约 **1576 倍**提速、I/O 降低约 40 倍。
- **只读磁盘上的 MergeTree 表**现在能定时刷新状态并加载后台新增的 data part（`refresh_parts_interval`），于是可以做到「**1 个 writer + 无限个 reader**」，适合数据共享与发布场景。
- **CPU 槽位调度**（`CREATE RESOURCE cpu (MASTER THREAD, WORKER THREAD)` + `max_concurrent_threads`）让同一集群在多个 workload 之间按权重与优先级分配 CPU，重 ad-hoc 查询不再拖垮实时报表。
- `EXISTS` 子句支持**关联子查询**（实验特性，需 `allow_experimental_correlated_subqueries = 1`）；clickhouse-local 的默认数据库变为**持久化**。
- Apache Iceberg 支持**时间旅行**（`iceberg_timestamp_ms`）；`MergeTree` 表可设置表级默认压缩 codec（`default_compression_codec`）；ClickHouse Server 的 SSH 协议接口已上线到 `play.clickhouse.com`。

## 导读

25.4 的主线是「少读数据」。惰性物化把 Top-N 查询的读取拆成两步——先只看排序键，选定行之后再回读其它列——在宽表上把 I/O 从几十 GB 压到 GB 级；只读 MergeTree 表则把这个思路搬到存储层，让同一份 S3 上的数据被任意多个实例只读挂载。另一半是资源治理与生态补齐：CPU 槽位调度让集群能在 workload 之间分账，`EXISTS` 关联子查询、Iceberg 时间旅行、表级默认 codec 则补上了长期缺失的能力。读完这篇你能判断哪个特性对自己当前的瓶颈最直接。

---

又过了一个月，这意味着又到了发布新版本的时候！

ClickHouse 25.4 版本包含 **25** 个新功能 🌸、**23** 项性能优化 🦛、**58** 个 bug 修复 🐝。

本次发布带来了惰性物化、Apache Iceberg 时间旅行、`EXISTS` 子句的关联子查询，以及更多内容！

## 新贡献者

特别欢迎 25.4 的所有新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

下面是新贡献者的名字：

*Amol Saini, Drew Davis, Elmi Ahmadov, Fellipe Fernandes, Grigory Korolev, Jia Xu, John Doe, Luke Gannon, Muzammil Abdul Rehman, Nikolai Ryzhov, ParvezAhamad Kazi, Pavel Shutsin, Saif Ullah, Samay Sharma, Shahbaz Aamir, Sumit, Todd Yocum, Vladimir Baikov, Wudidapaopao, Xiaozhe Yu, arf42, cjw, felipeagfranceschini, krzaq, wujianchao5, zouyunhe*

提示：如果你好奇我们是怎么生成这份名单的，[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

> 发布视频：[YouTube 回放](https://www.youtube.com/watch?v=7wbfKTlieOo)

也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2025-release-25.4/)。

## 惰性物化

### 由 Xiaozhe Yu 贡献

惰性物化是 ClickHouse 的一项新查询优化，它把列数据的读取推迟到真正需要时才做。在带排序和 `LIMIT` 的 Top N 查询中，这意味着 ClickHouse 常常可以跳过绝大部分数据的加载，从而把 I/O、内存占用和运行时间降低几个数量级。

这里有个真实例子：下面这个查询要找出[亚马逊评论](https://clickhouse.com/docs/getting-started/example-datasets/amazon-reviews)中「有用票数」最高的记录，返回前 3 条及其标题、标题行和全文。

我们先在关闭惰性物化（且文件系统缓存为冷）的情况下跑一次：

```sql
SELECT helpful_votes, product_title, review_headline, review_body
FROM amazon.amazon_reviews
ORDER BY helpful_votes DESC
LIMIT 3
FORMAT Null
SETTINGS query_plan_optimize_lazy_materialization = false;
```

```text
0 rows in set. Elapsed: 219.071 sec. Processed 150.96 million rows, 71.38 GB (689.08 thousand rows/s., 325.81 MB/s.)
Peak memory usage: 1.11 GiB.
```

然后我们跑完全相同的查询，但这次打开惰性物化（同样先清掉文件系统缓存）：

```sql
SELECT helpful_votes, product_title, review_headline, review_body
FROM amazon.amazon_reviews
ORDER BY helpful_votes DESC
LIMIT 3
FORMAT Null
SETTINGS query_plan_optimize_lazy_materialization = true;
```

```text
0 rows in set. Elapsed: 0.139 sec. Processed 150.96 million rows, 1.81 GB (1.09 billion rows/s., 13.06 GB/s.)
Peak memory usage: 3.80 MiB.
```

砰：**1576 倍提速！** I/O 少了 40 倍，内存低了 300 倍。

同一个查询。同一张表。同一台机器。
我们唯一改的是什么？ClickHouse **什么时候**去读数据。

{{< figure src="/images/posts/clickhouse/blog-0335-clickhouse-release-25-04/01-flow.svg" caption="惰性物化把一次全列扫描拆成两步：先只读排序键定位 Top N 行，再按行号回读这几行的其余列。" >}}

Tom Schreiber 最近写了一篇博文 [ClickHouse gets lazier (and faster): Introducing lazy materialization](https://clickhouse.com/blog/clickhouse-gets-lazier-and-faster-introducing-lazy-materialization)，详细讲解了这个特性。

## 从 MergeTree 表发布数据湖

### 由 Alexey Milovidov 贡献

位于只读磁盘上的 MergeTree 表现在可以刷新自身状态，并加载后台出现的新 data part。

这让你可以在外部托管、持续更新的数据集之上运行任意数量的 reader，非常适合数据共享与发布场景。

我们最多只能创建一个 writer：

```sql
CREATE TABLE writer (...) ORDER BY ()
SETTINGS
  table_disk = true,
  disk = disk(
      type = object_storage,
      object_storage_type = s3,
      endpoint = 'https://mybucket.s3.us-east-1.amazonaws.com/data/',
      metadata_type = plain_rewritable);
```

以及任意位置、任意数量的 reader：

```sql
CREATE TABLE reader (...) ORDER BY ()
SETTINGS
  table_disk = true,
  refresh_parts_interval = 1,
  disk = disk(
      readonly = true,
      type = object_storage,
      object_storage_type = s3,
      endpoint = 'https://mybucket.s3.us-east-1.amazonaws.com/data/',
      metadata_type = plain_rewritable);
```

我们来看看之前建好的一个（姑且这么说）。下面这个表的数据集包含 Hacker News 超过 4000 万条帖子：

```sql
CREATE TABLE hackernews_history UUID '66491946-56e3-4790-a112-d2dc3963e68a'
(
    `update_time` DateTime DEFAULT now(),
    `id` UInt32,
    `deleted` UInt8,
    `type` Enum8(
        'story' = 1, 'comment' = 2, 'poll' = 3, 'pollopt' = 4, 'job' = 5
    ),
    `by` LowCardinality(String),
    `time` DateTime,
    `text` String,
    `dead` UInt8,
    `parent` UInt32,
    `poll` UInt32,
    `kids` Array(UInt32),
    `url` String,
    `score` Int32,
    `title` String,
    `parts` Array(UInt32),
    `descendants` Int32
)
ENGINE = ReplacingMergeTree(update_time)
ORDER BY id
SETTINGS
  refresh_parts_interval = 60,
  disk = disk(
    readonly = true,
    type = 's3_plain_rewritable',
    endpoint = 'https://clicklake-test-2.s3.eu-central-1.amazonaws.com/',
    use_environment_credentials = false
  );
```

我们可以像普通表一样对它写查询：

```sql
SELECT type, count()
FROM hackernews_history
GROUP BY ALL
ORDER BY count() DESC;
```

```text
┌─type────┬──count()─┐
│ comment │ 38549467 │
│ story   │  5777529 │
│ job     │    17677 │
│ pollopt │    15261 │
│ poll    │     2247 │
└─────────┴──────────┘
```

> 💡 **译注**：这里的「只读表能自己变新」靠的是 `plain_rewritable` 这种元数据格式——它把「有哪些 part」编码成 S3 上可枚举、可原子覆盖的对象，reader 每隔 `refresh_parts_interval` 秒重新列一次就能看到 writer 新提交的 part，不需要共享任何元数据服务。代价是这类存储不支持 `DROP PART` 之外的原地变更（所以选 `ReplacingMergeTree` 做幂等更新而不是 `UPDATE`），且列清单刷新有延迟，读到的是「某个已知快照」而不是实时写入最新行。

## CPU workload 调度器

### 由 Sergei Trifonov 贡献

这个版本为 workload 增加了 [CPU 槽位调度](https://clickhouse.com/docs/operations/workload-scheduling#cpu_scheduling)，可以为特定的 workload 限制并发线程数。

这个特性让 ClickHouse 集群可以在不同 workload 之间共享，并为 CPU 资源提供按权重的公平分配和基于优先级的分配。
这样一来，你就能在不影响高优先级实时报表的前提下跑重量级 ad-hoc 查询。

我们来看看怎么配置。首先需要定义一个 CPU 资源：

```sql
CREATE RESOURCE cpu (MASTER THREAD, WORKER THREAD);
```

> 一旦定义了 CPU 资源，`max_concurrent_threads` 设置才会启用，用于控制 CPU 分配。如果没有声明 CPU 资源，ClickHouse 会改用服务器级的并发控制设置（`concurrent_threads_soft_limit_num` 及相关设置）。

关于线程类型，文档里的简要说明是：

* Master thread——开始处理某个查询或后台活动（如 merge、mutation）的第一个线程。
* Worker thread——master 可以派生出来处理 CPU 密集型任务的额外线程。

为了获得更好的响应性，我们也可以为 master 线程和 worker 线程分别使用不同的资源：

```sql
CREATE RESOURCE worker_cpu (WORKER THREAD);
CREATE RESOURCE master_cpu (MASTER THREAD);
```

可以通过下面的查询列出 ClickHouse 服务上的资源：

```sql
SELECT *
FROM system.resources
FORMAT Vertical;
```

然后我们就可以创建使用这些资源的 workload 了。

```sql
CREATE WORKLOAD all;

CREATE WORKLOAD admin IN all
SETTINGS max_concurrent_threads = 10;

CREATE WORKLOAD production IN all
SETTINGS max_concurrent_threads = 100;

CREATE WORKLOAD analytics IN production
SETTINGS max_concurrent_threads = 60, weight = 9;

CREATE WORKLOAD ingestion IN production;
```

> 只能有一个顶层 workload，也就是不带 `IN <workload>` 子句的那个。

可以通过下面的查询列出 ClickHouse 服务上的 workload：

```sql
SELECT *
FROM system.workloads
FORMAT Vertical;
```

之后在查询时设置合适的 workload 即可：

```sql
SET workload = 'analytics';
```

## EXISTS 的关联子查询

### 由 Dmitry Novik 贡献

下一个特性很有意思——`EXISTS` 子句现在支持关联子查询了！我们借助[英国房产数据集](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid)看看它是怎么工作的。

下面是这个数据集的 schema：

```sql
CREATE TABLE uk.uk_price_paid
(
    price UInt32,
    date Date,
    postcode1 LowCardinality(String),
    postcode2 LowCardinality(String),
    type Enum8('terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4, 'other' = 0),
    is_new UInt8,
    duration Enum8('freehold' = 1, 'leasehold' = 2, 'unknown' = 0),
    addr1 String,
    addr2 String,
    street LowCardinality(String),
    locality LowCardinality(String),
    town LowCardinality(String),
    district LowCardinality(String),
    county LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY (postcode1, postcode2, addr1, addr2);
```

假设我们要找出 2009 年平均房价最高的 district/town，要求当年至少成交 5 套，但有一个附加条件：它们在 2006 年必须至少卖出过一套 100 万英镑以上的独栋（detached）房产！

现在可以用下面这个查询算出来：

```sql
SELECT district, town,
       round(AVG(price), 2) AS avgPrice,
       COUNT(*) AS totalSales
FROM uk.uk_price_paid p1
WHERE date BETWEEN '2009-01-01' AND '2009-12-31'
AND EXISTS (
  SELECT 1
  FROM uk.uk_price_paid p2
  WHERE p2.district = p1.district
  AND p2.town = p1.town
  AND p2.type = 'detached'
  AND p2.price > 1000000
  AND p2.date BETWEEN '2006-01-01' AND '2006-12-31'
)
GROUP BY ALL
HAVING totalSales > 5
ORDER BY avgPrice DESC
LIMIT 10
SETTINGS allow_experimental_correlated_subqueries = 1;
```

```text
┌─district───────────────┬─town─────────────┬───avgPrice─┬─totalSales─┐
│ ELMBRIDGE              │ LEATHERHEAD      │  1118756.9 │         58 │
│ KENSINGTON AND CHELSEA │ LONDON           │ 1060251.76 │       1620 │
│ WOKING                 │ GUILDFORD        │     901000 │          9 │
│ CHILTERN               │ TRING            │  893333.33 │          6 │
│ ENFIELD                │ BARNET           │  891921.88 │         48 │
│ ELMBRIDGE              │ COBHAM           │   875841.6 │        202 │
│ WYCOMBE                │ HENLEY-ON-THAMES │     846300 │         10 │
│ GUILDFORD              │ GODALMING        │  831977.67 │          9 │
│ RUNNYMEDE              │ VIRGINIA WATER   │  802773.53 │         85 │
│ THREE RIVERS           │ NORTHWOOD        │  754197.22 │         36 │
└────────────────────────┴──────────────────┴────────────┴────────────┘
```

注意必须启用 `allow_experimental_correlated_subqueries`，因为这是一个实验特性。

第 10、11 行在子查询（`p2`）中引用了外层查询（`p1`）的字段。条件 `p2.district = p1.district AND p2.town = p1.town` 在两个查询层级之间建立了动态关联，子查询会针对每个 district/town 组合分别求值。

## clickhouse-local 的持久化数据库

### 由 Alexey Milovidov 贡献

使用 [clickhouse-local](https://clickhouse.com/docs/operations/utilities/clickhouse-local) 时，默认数据库现在是持久化的。

为了看出区别，我们先在 25.3 里启动 clickhouse-local：

```bash
clickhouse -m --path data
```

创建一个表：

```sql
CREATE TABLE foo (a UInt8) ORDER BY a;
```

如果我们输入 `exit;` 退出 CLI 再重新启动，下面这个查询会返回空：

```sql
SHOW TABLES
```

```text
Ok.

0 rows in set. Elapsed: 0.008 sec.
```

现在用 ClickHouse 25.4 做同样的事：

```bash
clickhouse -m --path data2
```

创建一个表：

```sql
CREATE TABLE foo (a UInt8) ORDER BY a;
```

然后退出再重启，我们会看到：

```sql
SHOW TABLES
```

```text
   ┌─name─┐
1. │ foo  │
   └──────┘

1 row in set. Elapsed: 0.006 sec.
```

## Apache Iceberg 时间旅行

### 由 Brett Hoerner、Dan Ivanik 贡献

过去几个版本里，我们一直在给 ClickHouse 增加对 Apache Iceberg / Delta Lake 这类开放表格式、以及 Unity / AWS Glue 这类 catalog 的支持，这个版本也不例外。

现在可以基于历史快照来查询 Apache Iceberg，也就是所谓的「时间旅行」。我们还[录了一段视频，演示如何配合 AWS Glue catalog 使用这个功能](https://clickhouse.com/videos/iceberg-aws-glue-clickhouse)。

> 演示视频：[YouTube 回放](https://www.youtube.com/watch?v=5fRcMByUrlY)

下面是一个展示该功能查询语法的例子：

```sql
CREATE DATABASE test
ENGINE = DataLakeCatalog
SETTINGS
  catalog_type = 'glue',
  region = '<region>',
  aws_access_key_id = '<key>',
  aws_secret_access_key = '<secret>';
```

```sql
SELECT count()
FROM test.`iceberg_benchmark.time_travel`
SETTINGS iceberg_timestamp_ms = 1742497721135;
```

更多示例见 [AWS Glue Catalog 开发者指南](https://clickhouse.com/docs/use-cases/data-lake/glue-catalog)。

## 表的默认压缩 codec

### 由 Gvoelfin 贡献

现在可以为 `MergeTree` 表中的每一列设置默认压缩 codec。例如：

```sql
CREATE TABLE t (
    time DateTime CODEC(ZSTD(3)), -- codec on a column level
    user_id UInt64, -- uses the default codec
    ...
) ORDER BY time
SETTINGS default_compression_codec = 'ZSTD(1)' -- codec on a table level
```

提醒一下，ClickHouse 在自管理版本中默认使用 `LZ4` 压缩，在 ClickHouse Cloud 中默认使用 `ZSTD`。

除了在表级别设置默认 codec，我们还可以通过配置文件为所有表全局设置：

*config.d/compression.yaml*

```sql
compression:
    case:
        min_part_size: 1000000000 # Optional condition
        method: 'zstd'
```

## SSH 接口

### 由 George Gamezardashvili、Nikita Mikhailov 贡献

ClickHouse 25.3 中，ClickHouse Server 增加了对 SSH 协议的支持，这意味着任何 SSH 客户端都可以直连它。

现在我们又把这个能力加到了 [play.clickhouse.com](https://play.clickhouse.com) 上。你可以这样连上那个服务：

```sql
ssh play@play.clickhouse.com
```

没有密码，提示输入密码时直接回车即可。

那里有一堆数据集可以玩，下面是针对股票价格表的一个查询示例：

```sql
SELECT symbol, max(price), sum(volume)
FROM stock
GROUP BY ALL
ORDER BY max(price) DESC
LIMIT 10;
```

```text
    ┌─symbol─┬─max(price)─┬─sum(volume)─┐
 1. │ RBAK   │    9963.24 │ 11569148200 │
 2. │ SEB    │    1670.01 │     2382900 │
 3. │ WPO    │     996.74 │    30127600 │
 4. │ NVR    │        938 │   178289600 │
 5. │ GIW    │        767 │     1306400 │
 6. │ WTM    │      702.5 │    21839600 │
 7. │ INFY   │    670.062 │   670302700 │
 8. │ QCOM   │        659 │ 28698244000 │
 9. │ MCHXP  │        585 │       58200 │
10. │ MTB    │     575.25 │   507431900 │
    └────────┴────────────┴─────────────┘
```

## 总结

- **惰性物化解决的是「宽表 + Top N」**：`ORDER BY ... LIMIT N` 只要排序键在索引里有，就只需回读最终 N 行的其余列，收益随表宽和 N 的比值放大；`FORMAT Null` 的测试里读 1.81 GB 仍远低于全表 71 GB。
- **只读 MergeTree 把同一份数据变成可分发的数据集**：一个 writer 提交 part、无限 reader 定时刷新，适合对外发布数据；但读的是刷新周期内的快照，别指望实时。
- **workload 调度要求先定义资源**：没有 `CREATE RESOURCE cpu`，`max_concurrent_threads` 不生效，会退回服务器级的 `concurrent_threads_soft_limit_num`；且顶层 workload 只能有一个。
- **`EXISTS` 关联子查询仍是实验特性**：必须显式 `allow_experimental_correlated_subqueries = 1`，且子查询会按外层每个组合分别求值，代价要提前评估。
- **两个易忽略的行为变更**：clickhouse-local 的默认库变成持久化（旧脚本里依赖「每次干净启动」的要留意）；表级 `default_compression_codec` 只影响未显式声明 `CODEC` 的列。
