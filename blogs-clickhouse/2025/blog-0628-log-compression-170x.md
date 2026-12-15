# 用列式存储把 nginx 日志压缩 170 倍

> 原文标题：Compressing nginx logs 170x with column storage
> 原文链接：https://clickhouse.com/blog/log-compression-170x
> 发布日期：2025-10-23

---

## 核心要点

- 用 6675 万行、20 GB 的 nginx access log 做实验，经「结构化 → 优化类型 → 优化排序键」三步，磁盘占用降到 **109.12 MiB**，压缩比 **178 倍**。
- 单纯拆列就能把压缩比从 35x 提到 **56x**：把 IP、时间、方法、路径、状态码、UA 各自落进独立列，信息一点没丢，日志仍可完整重建。
- 换成 `LowCardinality` 加列级 `CODEC`（`Delta(4)`、`ZSTD(6)`）后进一步到 **92x**，未压缩体积还从 18.48 GiB 降到 9.69 GiB。
- 排序键是最后也是最猛的一档：`ORDER BY (referer, user_agent, remote_user, request_path)` 把 92x 拉到 **178x**；但这套排序是**为压缩而选**的，不是为查询而选。
- 换成按时间过滤的真实访问模式（`ORDER BY toStartOfDay(time_local), ...`）后，压缩比回落到约 **50x**——排序键与查询模式必须一起权衡。

## 导读

日志是典型的「文本多、结构弱、压不动」的数据，但它们承载着排障时最需要的上下文，不能随手丢掉。这篇文章用一个公开的 nginx access log 数据集做了完整实验：先把半结构化的文本切成列，再为每列挑最省的 ClickHouse 类型和编码器，最后通过排序键把相似值聚到相邻位置，看压缩比能推到多远。读完之后你会知道列式存储里压缩比到底由哪几个杠杆决定、每个杠杆大约值多少，以及为什么 178x 这个数字在真实查询模式下会缩水到 50x。

---

> **TL;DR**
>
> 列式存储提供了一条既高效存日志、又能保持查询快速灵活的路径。把原始日志转成结构化的列、选用最优的数据类型、把相似的值排到一起，就可以做到 170 倍以上的压缩。

大规模存日志是件难事。

日志通常是非结构化文本，压缩效率不高。可它们又承载着应用与系统行为的重要历史细节——这些信息你不愿丢，排障时极其有价值。

在可观测性系统里，日志与 traces、metrics 并列。与日志不同，traces 和 metrics 本身就是结构化且高度重复的，因此天然适合列式格式，压缩效果很好。Timestamp、ServiceName、Latency 这类字段放进列式存储既贴合又高效。

但如果我们能给日志也赋予类似的结构呢？只要识别出每条消息中可变的部分、把它们抽到独立的列、选用最高效的数据类型、并把相似的数据在磁盘上放在一起，日志也可以获得同等量级的压缩效率。

在这第一篇里，我们先验证这个思路，把原始日志转成结构化数据，目标 170 倍压缩。**在后续的一篇博客里，我们会探索如何借助日志聚类技术，把这套思路推广到任意类型的日志，并自动提升它们的压缩比。**

## 为什么压缩很重要

压缩不只意味着省存储，它对性能和资源占用也有正面影响。

**更少的 I/O，更快的查询**

数据更小，从磁盘读的时间就更短。在列式数据库中，查询往往要扫描大量数据，读取压缩块能显著减少 I/O。这会降低磁盘带宽、网络等资源的压力，最终带来更快的查询执行。

**更低的存储需求**

需要存的数据量变小，存储成本就下降。即便用 S3 这类对象存储、容量相对便宜，压缩依然有意义——更多的数据可以被缓存在本地 NVMe 上以提供快速访问。

**更好的缓存效率**

压缩后的数据更容易装进内存和各级缓存。这会提高缓存命中率，减少从磁盘取数据的次数。

## 用 Nginx access log 做实验

Nginx access log 记录 Nginx 服务器处理的每一个请求。这是一个广为人知的数据集，任何人都容易理解并复现这个实验。

每条日志通常包含客户端 IP 地址、时间戳、HTTP 方法、状态码、user agent 和响应时间等信息。下面是一条 nginx 日志的示例。

```
185.161.113.50 - - [2019-02-04 23:40:49] "GET /filter/p62,b113?page=0 HTTP/1.1" 200 33948 "https://www.zanbil.ir/" "Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/71.0.3578.98 Safari/537.36"
```

这些日志非常适合我们的实验：

1. **结构一致**：它们遵循 [Nginx 日志格式](https://docs.nginx.com/nginx/admin-guide/monitoring/logging/)定义的固定模式。虽然值会变（时间戳、IP、URL、响应时间），但整体结构保持稳定。

2. **数据类型混合**：一条 nginx access log 里有 IP 地址、数字、字符串和日期。这构成了一个绝佳的类型混合样本，可以展示每一类该怎么存最省。

3. **体量大**：生产系统里的 access log 累积很快，常常产出 GB 甚至 TB 级数据。这个规模直接影响压缩效率和存储成本。

> 虽然 nginx 日志通常存成纯文本文件，但它们的格式是可预测的。这可能不能代表典型的应用日志。我们清楚这一点，但仍然选这个数据集，是为了建立一个乐观的上界。后续文章会看结构不那么明显的日志能达到什么样的压缩比。

---

**上手 ClickStack**

几秒钟就能拉起世界上最快的开源可观测性栈之一。

[立即试用](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started?loc=blog-o11y-global-cta&utm_source=clickhouse&utm_medium=web&utm_campaign=blog)

---

## 建立基线

任何以基准测试为目标的实验，都需要先建立基线。对我们来说，基线就是一份日志数据集**未压缩**存到本地磁盘时占多少空间。

我们的实验使用一个包含 6675 万条记录的 nginx access log 数据集。用户可以复现这些测试——我们已经在下面的命令里把这个文件公开了。未压缩时，这个文件在磁盘上占用 20 GB。

```
$ wc -l nginx-66.log
66747290 nginx-66.log

$ du -h nginx-66.log
20G	nginx-66.log
```

由于 ClickHouse 在把数据存到磁盘时会压缩，并支持多种[压缩算法](https://clickhouse.com/docs/data-compression/compression-in-clickhouse#choosing-the-right-column-compression-codec)，所以也有必要先记录几个算法的表现，方便与我们的实验对比。

我们用 GZIP、ZSTD(3) 和 LZ4 压缩了原始日志文件以便对比性能。可以看到，磁盘上的压缩其实已经相当可观，ZSTD(3) 已经达到 38 倍压缩比。

| 压缩方式 | 磁盘占用 | 压缩比 |
|-------------|--------------|-------------------|
| 无        | 20 GB        | 1                 |
| LZ4         | 1 GB         | 20x               |
| GZIP        | 641 MB       | 31x               |
| ZSTD(3)     | 522 MB       | 38x               |

*计算压缩比的方式是用压缩后体积除以原始未压缩体积。*

基线记录完毕，接下来把数据摄入 ClickHouse，开始验证我们的想法。

## 把日志摄入 ClickHouse

首先需要建一张表来插入日志，我们把它叫 `nginx_raw`，只有一个简单的 String 字段，不指定顺序。

```sql
CREATE TABLE nginx_raw
(
    `Body` String
) ORDER BY ()
```

表建好后就可以摄入日志文件了。下面的示例直接从 S3 插入。我们也可以顺便验证整个数据集是否被正确摄入。

```sql
INSERT INTO nginx_raw SELECT line As Body FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/http_logs/nginx-66.log.gz', 'LineAsString')

SELECT count() FROM nginx_raw

┌──count()─┐
│ 66747290 │ -- 66.75 million
└──────────┘
```

> 上面的插入命令可以直接用来把数据加载到你自己的 ClickHouse 实例。加载时间取决于你本地 ClickHouse 的资源与网络连通性（文件约 640 MB）。

我们来看看这张表占用了多少磁盘空间。可以查询 [system.parts](https://clickhouse.com/docs/operations/system-tables/parts) 表，它保存了每个表 part 的详细信息，包括其在磁盘上的未压缩和压缩后大小。

```sql
SELECT
    `table`,
    formatReadableSize(SUM(data_uncompressed_bytes)) AS uncompressed_size,
    formatReadableSize(SUM(data_compressed_bytes)) AS compressed_size
FROM system.parts
WHERE (database = 'logs_blog') AND (`table` = 'nginx_raw') AND active
GROUP BY `table`
ORDER BY `table` ASC

   ┌─table─────┬─uncompressed_size─┬─compressed_size─┐
   │ nginx_raw │ 20.19 GiB         │ 575.62 MiB      │
   └───────────┴───────────────────┴─────────────────┘
```

没有任何意外：未压缩大小与本地磁盘上的一致。ClickHouse 内部默认使用 ZSTD(1) 压缩，所以压缩后大小也可比。

### 把 Nginx 日志变成结构化日志（最高 56x）

通往 170 倍压缩的第一步，是把手上的纯文本日志转成结构化日志，让每个有意义的值（如 IP 地址、请求方法、URL、状态码、user agent）各占一列。

不是把整行字符串作为一列来存，而是把它解析成若干独立的列：

|  列名 | 数据类型 |    示例值    |
|:------------:|:---------:|:-------------------:|
| remote_addr  | IPv4      | 185.161.113.50      |
| remote_user  | String    | user                |
| time_local   | DateTime  | 2025-10-13 10:00:00 |
| request_type | String    | GET                 |
| request_path | String    | /index.html         |
| status       | String    | HTTP/1.1            |
| size         | UInt16    | 200                 |
| referrer     | String    | -                   |
| user_agent   | String    | Mozilla/5.0 (...)   |

Nginx 日志的格式是定义好的，因此可以用正则表达式匹配函数轻松解析。

接下来用我们为 nginx access log 定义的 schema 建一张新表。

```sql
CREATE TABLE nginx_column_tuple
(
    `remote_addr` String,
    `remote_user` String,
    `time_local` DateTime,
    `request_type` String,
    `request_path` String,
    `request_protocol` String,
    `status` UInt64,
    `size` UInt64,
    `referer` String,
    `user_agent` String
)
ORDER BY ()
```

现在把日志数据集摄入这张表：以 `nginx_raw` 为源，用正则把每个值抽取到各自的列。

```sql
INSERT INTO nginx_column_tuple
SELECT
    m[1],
    m[2],
    parseDateTimeBestEffortOrNull(m[3]),
    m[4],
    m[5],
    m[6],
    toUInt64OrZero(m[7]),
    toUInt64OrZero(m[8]),
    if(length(trim(m[9])) = 0, '-', m[9]),
    m[10]
FROM (
    SELECT arrayElement(extractAllGroups(
        toValidUTF8(Body),'^(\S+) - (\S+) \[([^\]]+)\] "([A-Z]+)?\s*(.*?)\s*(HTTP\S+)?" (\d{3}) (\d+) "([^"]*)" "([^"]*)"'
    ), 1) AS m
    FROM nginx_raw
);
```

再看一下这张表的大小。

```sql
SELECT
    `table`,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size
FROM system.columns
WHERE `table` = 'nginx_column_tuple'
GROUP BY `table`
FORMAT VERTICAL

Row 1:
──────
table:             nginx_column_tuple
compressed_size:   359.52 MiB
uncompressed_size: 18.48 GiB
```

> 注意这里的未压缩大小比上一个实验更小。这个缩减来自列式格式，也来自正则过滤——它去掉了不必要的字符。

压缩后大小现在是 359.52 MB，压缩比 56 倍。仅仅把日志结构化成独立列，就把压缩比从 35x 提升到 56x。虽然日志不再以原始格式存储，但没有任何重要信息丢失。需要的话我们仍能重建出原始日志——本文后面就会做这件事。

## 优化数据类型（最高 92x）

在列式数据库中，[谨慎选择列的数据类型](https://clickhouse.com/docs/best-practices/select-data-types)很重要。数据类型决定了为容纳该类型可能的最大值预留多少磁盘空间。即使实际值很小，数据库仍按该类型的完整大小占用空间。注意，如果这一列只存较小的值，数据本身会压得不错（大量 0 序列对压缩有利），但读取时解压仍会浪费可观的内存。

我们已经注意到 nginx access log 中的数据能匹配 ClickHouse 支持的特定类型，并在第一个实验里就用上了。现在我们想进一步优化所用的类型。

可以利用 [LowCardinality](https://clickhouse.com/docs/sql-reference/data-types/lowcardinality) 类型，它对列施加字典编码，从而优化磁盘上的存储方式。唯一的限制是这种方法在一定规模内才高效。最好实测一下，但经验法则是：**基数低于 10 万个不同值的列**都能从这种做法中获益。

我们来看看各列的基数。

```sql
SELECT * APPLY uniq
FROM nginx_column_tuple
FORMAT VERTICAL

Row 1:
──────
uniq(remote_addr):      258115
uniq(remote_user):      2
uniq(time_local):       2579628 -- 2.58 million
uniq(request_type):     5
uniq(request_path):     881124
uniq(request_protocol): 3
uniq(status):           15
uniq(size):             69712
uniq(referer):          103048
uniq(user_agent):       28344
```

由此可以看出，String 列 `remote_user`、`request_type`、`request_protocol` 和 `user_agent` 都是 `LowCardinality` 的好候选。

接着，我们可以利用 ClickHouse 支持的[压缩编解码器](https://clickhouse.com/docs/data-compression/compression-in-clickhouse#choosing-the-right-column-compression-codec)来进一步优化压缩比。

我们用 LowCardinality 和不同的编解码器做个新实验。

```sql
CREATE TABLE nginx_column_tuple_optimized_types
(
    `remote_addr` IPv4,
    `remote_user` LowCardinality(String),
    `time_local` DateTime CODEC(Delta(4), ZSTD(1)),
    `request_type` LowCardinality(String),
    `request_path` String CODEC(ZSTD(6)),
    `request_protocol` LowCardinality(String),
    `status` UInt16,
    `size` UInt32,
    `referer` String CODEC(ZSTD(6)),
    `user_agent` LowCardinality(String)
)
ORDER BY ()
```

现在直接从上一次那张表重新摄入数据即可，因为它已经是按列存储的。

```sql
INSERT INTO nginx_column_tuple_optimized_types SELECT * FROM nginx_column_tuple;
```

看一下表的大小。

```sql
SELECT
    `table`,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size
FROM system.columns
WHERE `table` = 'nginx_column_tuple_optimized_types'
GROUP BY `table`
FORMAT VERTICAL

Row 1:
──────
table:             nginx_column_tuple_optimized_types
compressed_size:   218.42 MiB
uncompressed_size: 9.69 GiB
```

压缩后大小降到 218 MB——压缩比 92 倍。这已经很不错，但还没到我们承诺的 170 倍。还剩最后一个杠杆没动：数据在磁盘上的排列顺序。

## 优化磁盘上的数据顺序（达到 178x！）

大多数压缩算法都受益于把相同、相似的值放在相邻位置。ClickHouse 允许通过主键/排序键指定表中列的写入顺序。因此，当我们追求尽可能高的压缩比时，可以刻意挑一个有利于压缩的排序键。

> 注意排序键也应该考虑用户的访问模式——按靠前的键过滤比靠后的（或不在键里的）更快。这里我们只为压缩做优化。在生产环境中，用户通常需要在查询访问模式与最优压缩之间做平衡——不过更高的压缩通常也有助于改善查询性能。

要获得更高的压缩比，需要选一个能让表中所有列都压得最省的排序键。它需要在列的总大小与其基数之间取得平衡。高基数的列即使占很多空间，也不会因排序而明显受益，还会拖累后续列的压缩，减少它们出现连续序列的机会。如下图所示，当使用的列能让数据聚簇在一起时，压缩效率更高。

![blog-100x-1.jpg](https://clickhouse.com/uploads/blog_100x_1_bd2163accc.jpg)

要取得最佳压缩，我们需要选一个在「影响最大」与「基数最低」之间平衡的排序键。先要弄清哪些列占用了表里最多的空间。为此可以查询 [system.columns](https://clickhouse.com/docs/operations/system-tables/columns) 表，它包含表列的统计信息。

```sql
INSERT INTO nginx_column_tuple_optimized_types SELECT * FROM nginx_column_tuple;
```

看一下表的大小。

```sql
SELECT
    name,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size
FROM system.columns
WHERE `table` = 'nginx_column_tuple_optimized_types'
GROUP BY name
ORDER BY sum(data_uncompressed_bytes) DESC

    ┌─name─────────────┬─compressed_size─┬─uncompressed_size─┐
 1. │ referer          │ 13.69 MiB       │ 4.96 GiB          │
 2. │ request_path     │ 127.19 MiB      │ 3.55 GiB          │
 3. │ size             │ 39.37 MiB       │ 254.62 MiB        │
 4. │ time_local       │ 22.58 MiB       │ 254.62 MiB        │
 5. │ remote_addr      │ 10.76 MiB       │ 254.62 MiB        │
 6. │ user_agent       │ 589.91 KiB      │ 129.05 MiB        │
 7. │ status           │ 3.42 MiB        │ 127.31 MiB        │
 8. │ request_type     │ 722.43 KiB      │ 63.78 MiB         │
 9. │ request_protocol │ 62.79 KiB       │ 63.78 MiB         │
10. │ remote_user      │ 56.81 KiB       │ 63.78 MiB         │
    └──────────────────┴─────────────────┴───────────────────┘
```

结合前面的基数和这张表，就可以找出压缩效果最好的排序键。

| 列          | 未压缩大小 | 基数 |
|------------------|-------------------|-------------|
| referer          | 4.96 GiB          |      103048 |
| request_path     | 3.55 GiB          |      881124 |
| size             | 254.62 MiB        |       69712 |
| time_local       | 254.62 MiB        |     2579628 |
| remote_addr      | 254.62 MiB        |      258115 |
| user_agent       | 129.05 MiB        |       28344 |
| status           | 127.31 MiB        |          15 |
| request_type     | 63.78 MiB         |           5 |
| request_protocol | 63.78 MiB         |           3 |
| remote_user      | 63.78 MiB         |           2 |

据此，我们把 `referrer`、`remote_addr` 和 `user_agent` 识别为排序键的候选列。`request_path` 因其体积也是个有趣的候选，但由于基数很高，它不太可能带来好的压缩效果。

还有一个因素要考虑：值的分布。即使基数中等或偏高，只要少数几个值覆盖了大部分数据，这一列仍可能是好的排序键。

对 `referer`、`remote_addr`、`user_agent` 和 `request_path`，我们各取前 20 个值，计算它们的占比。

`referer` 和 `user_agent` 两列的分布比其他两列更倾斜。我们还看到大约到第 12 个值之后分布就变平了，所以没必要分析更长的尾部。
由此我们可以选这样的排序键：`referer`、`remote_user`、`user_agent`、`request_path`。思路是先从最大的 `referer` 开始——它的高基数被倾斜的分布所抵消，有助于压缩。接下来是 `remote_addr`，一个低基数列，不会打断后续列的数据聚簇。然后加入 `user_agent`，理由与 `referer` 类似。最后按 `request_path` 排序，为这个大列争取额外的压缩收益。

我们建表并摄入数据。

```sql
-- Create table
CREATE TABLE nginx_column_tuple_optimized_types_sort
(
    `remote_addr` IPv4,
    `remote_user` LowCardinality(String),
    `time_local` DateTime CODEC(Delta(4), ZSTD(1)),
    `request_type` LowCardinality(String),
    `request_path` String CODEC(ZSTD(6)),
    `request_protocol` LowCardinality(String),
    `status` UInt16,
    `size` UInt32,
    `referer` String CODEC(ZSTD(6)),
    `user_agent` LowCardinality(String)
)
ORDER BY (referer, user_agent, remote_user, request_path);

-- Ingest data to new table
INSERT INTO nginx_column_tuple_optimized_types_sort SELECT * FROM nginx_column_tuple;
```

看一下这张表占用的总空间。

```sql
SELECT
    `table`,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size
FROM system.columns
WHERE `table` = 'nginx_column_tuple_optimized_types_sort'
GROUP BY `table`
FORMAT VERTICAL

Row 1:
──────
table:             nginx_column_tuple_optimized_types_sort
compressed_size:   109.12 MiB
uncompressed_size: 9.70 GiB
```

相对于磁盘上的原始日志文件，这带来了非常惊人的压缩率。20 GB 降到 109 MB——**178 倍压缩比**！

{{< figure src="/images/posts/clickhouse/blog-0628-log-compression-170x/01-flow.svg" caption="四级台阶：拆列把 35x 提到 56x，换类型与编码器到 92x，再靠排序键把相似值聚簇，最终到 178x；三个杠杆都只改变组织方式，不删任何数据。" >}}

## 回到（残酷的）现实

这是个了不起的成果，但说实话，人们并不常按 `referer` 或 `user_agent` 过滤 nginx 日志。这些字段在分析时有用，但大多数查询是按时间过滤，例如「给我看过去一小时的 access log」。我们快速看一下这种更典型场景下的压缩比。

我们建一张以 `time_local` 为第一排序键的表。为了削弱时间戳高基数的影响，可以把值取整到更粗的时间粒度——比如按天。

```sql
-- Create table
CREATE TABLE logs_blog.nginx_column_tuple_optimized_types_time_sort
(
    `remote_addr` IPv4,
    `remote_user` LowCardinality(String),
    `time_local` DateTime CODEC(Delta(4), ZSTD(1)),
    `request_type` LowCardinality(String),
    `request_path` String CODEC(ZSTD(6)),
    `request_protocol` LowCardinality(String),
    `status` UInt16,
    `size` UInt32,
    `referer` String CODEC(ZSTD(6)),
    `user_agent` LowCardinality(String)
)
ORDER BY (toStartOfDay(time_local), referer, user_agent, remote_user, request_path);

-- Ingest data
INSERT INTO logs_blog.nginx_column_tuple_optimized_types_time_sort SELECT * FROM logs_blog.nginx_column_tuple_optimized_types_sort;

-- Check size
SELECT
    `table`,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size
FROM system.columns
WHERE `table` = 'nginx_column_tuple_optimized_types_time_sort'
GROUP BY `table`
FORMAT VERTICAL

Row 1:
──────
table:             nginx_column_tuple_optimized_types_time_sort
compressed_size:   380.82 MiB
uncompressed_size: 9.76 GiB
```

结果就没那么强了：这种情况下只达到约 50 倍压缩。这说明排序键的选择对整体压缩效率影响极大。

> 💡 **译注**：排序键之所以能左右压缩比，是因为 ClickHouse 的列式文件在块内按行序排列，同一列相邻的值越相似，通用压缩算法（ZSTD/LZ4）越容易找到重复片段，`Delta` 这类编码器也越容易只存出小差值；反过来，一个高基数、分布均匀的列放在键首，会把后面所有列的值打散，谁都压不好。所以「178x」和「50x」的区别不在数据本身，而在你让谁先排——这也是为什么压缩优化与查询优化经常互相妥协。

## 快速小结

把上面的思路用于高效压缩原始日志，我们达到了 178 倍压缩率。下表汇总了所有实验及其结果。

|            名称           |   存储  |  压缩 | 大小（字节） | 大小（可读） | 比率  |
|:-------------------------:|:----------:|:------------:|:---------------:|:------------:|-----------------------|
|        nginx-66.log       |    本地   |     无     |   21237294480   |      20G     |                  1.00 |
|      nginx-66.log.gz      |    本地   |     GZIP     |    672053616    |     641M     |                 31.60 |
|         nginx_raw         | Clickhouse | 未压缩 |   21673487121   |   20.19 GiB  |                  0.98 |
|         nginx_raw         | Clickhouse |  已压缩  |    603582977    |  575.62 MiB  |                 35.19 |
|     nginx_column_tuple    | Clickhouse |  已压缩  |    1387994151   |   1.29 GiB   |                 15.30 |
|      optimized_types      | Clickhouse |  已压缩  |    229027241    |  218.42 MiB  |                 92.73 |
|    optimized_types_sort   | Clickhouse |  已压缩  |    118984801    |  109.12 MiB  |                178.49 |
| optimized_types_sort_time | Clickhouse |  已压缩  |    402837184    |  380.82 MiB  |                 52.71 |

## 结语

以很高的压缩比存储日志是有挑战的，但像 ClickHouse 这样的列式数据库让它可以实现。把原始日志转成结构化格式、用高效的数据类型存每个字段、并通过排序把相似的值聚到一起，我们就能达到惊人的压缩水平。虽然这种布局对查询性能未必总是理想，但当目标是尽可能省空间地保留日志数据时，它是一个极佳的选择。

本文中，我们展示了列式存储如何带来顶级的日志压缩能力，改善 I/O 效率、加速查询并降低存储成本。以 Nginx access log 为例，我们实现了 170 倍以上的压缩。

## 总结

- **压缩比是三个杠杆的乘积，不是一次性的魔法**：拆列（结构）+ 选类型与编码器 + 定排序键。本文的实测台阶是 35x → 56x → 92x → 178x，每一档都有明确的机制解释。
- **拆列几乎无损**：56x 这一步没有丢信息，日志仍可从列重建；代价只是解析成本与更复杂的 schema。
- **`LowCardinality` 有适用边界**：经验值是基数低于 10 万才划算，`time_local`（258 万）、`request_path`（88 万）这类列套上去反而可能更差。
- **排序键是压缩与查询的公共开关**：为压缩挑的键（`referer` 打头）在真实访问模式下会把压缩比砍到约 50x。生产上应该按主要过滤维度设计排序键，把压缩收益当作副产品而不是首要目标。
- **数据集本身是乐观的**：nginx access log 格式固定，代表的是上界。结构模糊的应用日志需要用后续文章里的日志聚类方法来逼近同样的效果。
