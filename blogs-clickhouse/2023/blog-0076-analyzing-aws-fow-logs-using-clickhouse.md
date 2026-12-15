# 用 ClickHouse 分析 AWS Flow Logs

> 原文标题：Analyzing AWS Flow Logs using ClickHouse
> 原文链接：https://clickhouse.com/blog/analyzing-aws-fow-logs-using-clickhouse
> 发布日期：2023-02-03

---

## 核心要点

- VPC Flow Logs 记录 ENI 上每一段流量的五元组、起止时间、协议、包数与字节数，用 ClickHouse 分析它主要解决两个问题：**排查安全组放行异常**和**定位跨可用区（AZ）流量账单**。
- 数据链路是「Flow Logs → S3（Parquet）→ ClickHouse MergeTree」：把 Log file format 选成 **Parquet** 能显著加快导入，作者用 `s3()` 表函数一次性导入 **5.17 亿行只用了 744 秒**（约 43.7 MB/s）。
- 建表时四处类型优化最关键：`account_id`/`interface_id`/`log_status` 用 `LowCardinality`、`srcaddr`/`dstaddr` 用 `IPv4`、`start`/`end` 用 `DateTime('UTC')`、`action` 用 `Enum('ACCEPT','REJECT','-')`。
- 排序键选 `(action, srcaddr, dstaddr, protocol, start, end)` 并配 `allow_nullable_key = 1`，让「按 action 过滤」的查询只扫 **322 万行 / 145 MB**，0.63 秒出结果，而不是全表。
- Flow Logs 本身不含 EC2 元数据，必须再用 `aws ec2 describe-instances` 补一份 IP→AZ→标签 的映射，灌进 ClickHouse 建成 `DICTIONARY`，才能算出「哪个组件在跨 AZ 烧钱」。
- 实测某组件的跨 AZ 结果里，同一个 core 组件在 `us-east-2c` 与 `us-east-2a` 之间单向产生 **1.9 GB** 流量，是后续优化的第一目标。

## 导读

这篇是 Marcel Birkner 的一篇端到端实操：从在 VPC 上打开 Flow Logs 开始，到用 SQL 找出「谁在跨可用区烧钱」为止。它回答的问题是「一份纯粹的连接日志，怎么变成一张能指导架构优化的账单视图」，答案是两步——先把日志按正确的类型和排序键装进 ClickHouse，再把 EC2 元数据作为字典补上去。文章给出了可直接复制的建表语句、每一步的耗时与数据量，以及五个逐渐加深的分析查询，读完你基本可以照着自己的 VPC 抄一遍。

---

![aws_flow_logs_clickhouse.png](https://clickhouse.com/uploads/aws_flow_logs_clickhouse_42c9d49cd8.png)

## 引言

AWS VPC Flow Logs 让你能捕获 VPC 内网络接口上进出流量的详细信息。它包含源目 IP、源目端口、起止时间、所用协议、发送的字节数以及其它一些指标。这些数据对于排查安全组问题、监控入向与出向流量，以及检查跨可用区流量都很有用——后者能帮你压低云账单。

ClickHouse 是一个开源的列式 DBMS，面向在线分析处理，允许用户用 SQL 查询实时生成分析报告。这篇博文里我们会用 ClickHouse 展示分析 Flow Logs 可以有多简单。

## 高层概览

为我们关心的 VPC 启用 AWS Flow Logs 之后，我通常会收集 24 小时的数据，覆盖一个典型的业务日。为了便于把数据导入 ClickHouse，我们会把它以 parquet 格式存进 S3。

下图展示了一个典型的 VPC 配置，含三个公有子网和三个私有子网。由于 AWS 对跨可用区的流量收取额外费用（红色箭头），我们的目标就是分析 flow logs 找出这些昂贵的组件负载。一旦定位到这些组件，我们就可以优先把工程精力投在改进它们上。

> 最后那句「每个方向 $0.01/GB」是误导性最强的部分。实际上，AWS 的跨 AZ 数据传输成本是每 GB 2 美分，而且传输的每 GB 在账单上算作 2GB：一次算发出，一次算接收。
> —— [https://www.lastweekinaws.com/blog/aws-cross-az-data-transfer-costs-more-than-aws-says/](https://www.lastweekinaws.com/blog/aws-cross-az-data-transfer-costs-more-than-aws-says/)

![aws_subnet_arch.png](https://clickhouse.com/uploads/aws_subnet_arch_5f81ac3f90.png)

## 第 1 步：创建 S3 桶

![create_s3_bucket.png](https://clickhouse.com/uploads/create_s3_bucket_ca31f4a984.png)

话不多说，开始吧。第一步我们需要为 VPC 启用 Flow Logs。首先你要创建一个 S3 桶，用来存放 parquet 文件。请确保这个桶不是公开可访问的。

## 第 2 步：启用 Flow Logs

进入你的 VPC 设置，在「Actions」下启用 Flow Logs。

![enable_flow_logs.png](https://clickhouse.com/uploads/enable_flow_logs_8acae9af08.png)

![create_flow_log.png](https://clickhouse.com/uploads/create_flow_log_742ac17a07.png)

对我们要用的场景来说，我们希望收集「All」数据，并把它存到第 1 步创建的 S3 桶里。

![flow-log-settings.png](https://clickhouse.com/uploads/flow_log_settings_c6c90e512f.png)

请把 Log file format 选成「Parquet」，因为这样导入数据会容易得多，加载时间也更快。

![flow-record-format.png](https://clickhouse.com/uploads/flow_record_format_9c8b2f886c.png)

现在我们要等 24 小时来收集数据。你可以在自己的 S3 桶里确认 parquet 文件是否已生成。

## 第 3 步：把数据导入 ClickHouse {#step-3-import-the-data-into-clickhouse}

要跟着做，你有三种方式把 ClickHouse 跑起来：

* [ClickHouse Cloud](https://clickhouse.com/cloud/)：官方的 ClickHouse 即服务——由 ClickHouse 的创造者构建、维护并支持
* [自管理 ClickHouse](https://clickhouse.com/docs/en/install/#self-managed-install)：ClickHouse 可以跑在任何 Linux、FreeBSD 或 macOS 上，支持 x86-64、ARM 或 PowerPC64LE CPU 架构
* [Docker 镜像](https://hub.docker.com/r/clickhouse/clickhouse-server/)：阅读 Docker Hub 上官方镜像的使用指南

这三种方式对这篇博文都适用。

### 第 3.1 步：为 flow logs 定义初始表结构

在导入数据之前，我们应该先看清数据格式并建好表结构。几乎在所有支持的[输入格式](https://clickhouse.com/docs/en/interfaces/formats)上，ClickHouse 都能自动推断输入数据的结构。下面的命令展示了我们其中一个 parquet 文件的表结构。

```bash
> clickhouse local --query "DESCRIBE TABLE file('4XXXXXXXXXXX_vpcflowlogs_us-east-2_fl-0dfd338b697dcd99d_20230124T1540Z_c83147c7.log.parquet')" --format=Pretty

┌─name─────────┬─type─────────────┬
│ version      │ Nullable(Int32)  │
│ account_id   │ Nullable(String) │
│ interface_id │ Nullable(String) │
│ srcaddr      │ Nullable(String) │
│ dstaddr      │ Nullable(String) │
│ srcport      │ Nullable(Int32)  │
│ dstport      │ Nullable(Int32)  │
│ protocol     │ Nullable(Int32)  │
│ packets      │ Nullable(Int64)  │
│ bytes        │ Nullable(Int64)  │
│ start        │ Nullable(Int64)  │
│ end          │ Nullable(Int64)  │
│ action       │ Nullable(String) │
│ log_status   │ Nullable(String) │
└──────────────┴──────────────────┴
```

基于 `DESCRIBE TABLE` 的输出，我们可以为 Flow Logs 创建初始表结构。

```sql
CREATE TABLE IF NOT EXISTS flowlogs_us_east_2
(
    `version` Int32 NULL,
    `account_id` String NULL,
    `interface_id` String NULL,
    `srcaddr` String NULL,
    `dstaddr` String NULL,
    `srcport` Int32 NULL,
    `dstport` Int32 NULL,
    `protocol` Int32 NULL,
    `packets` Int64 NULL,
    `bytes` Int64 NULL,
    `start` Int64 NULL,
    `end` Int64 NULL,
    `action` String NULL,
    `log_status` String NULL
)
ENGINE = MergeTree
ORDER BY tuple()
```

### 第 3.2 步：优化表结构

我们来改进这个表结构，以获得最好的查询性能。经过一番调优，我们最终得到了下面这条 CREATE TABLE 语句。

```sql
CREATE TABLE default.flowlogs_us_east_2_v4
(
    `version` Nullable(Int32),
    `account_id` LowCardinality(Nullable(String)), # LowCardinality
    `interface_id` LowCardinality(Nullable(String)), # LowCardinality
    `srcaddr` Nullable(IPv4), # IPv4 datatype
    `dstaddr` Nullable(IPv4), # IPv4 datatype
    `srcport` Nullable(Int32),
    `dstport` Nullable(Int32),
    `protocol` Nullable(Int32),
    `packets` Nullable(Int64),
    `bytes` Nullable(Int64),
    `start` Nullable(DateTime('UTC')), # DateTime datatype
    `end` Nullable(DateTime('UTC')), # DateTime datatype
    `action` Enum('ACCEPT', 'REJECT', '-'), # Enumerated type
    `log_status` LowCardinality(Nullable(String)) # LowCardinality
)
ENGINE = MergeTree
ORDER BY (action, srcaddr, dstaddr, protocol, start, end)
SETTINGS allow_nullable_key = 1  # SETTINGS
```

| **类型** | **说明** |
|---------|---------|
| LowCardinality | 使用 [LowCardinality](https://clickhouse.com/docs/en/sql-reference/data-types/lowcardinality/) 数据类型的效率取决于数据的多样性。如果字典中少于 10,000 个不同值，ClickHouse 在数据读取和存储上大多表现出较高效率；如果字典中超过 100,000 个不同值，ClickHouse 的表现可能反而不如使用普通数据类型。 |
| IPv4 | [IPv4](https://clickhouse.com/docs/en/sql-reference/data-types/domains/ipv4/) 是基于 UInt32 类型的一个 domain，作为存储 IPv4 值的带类型替代方案。它提供紧凑的存储、对人友好的输入输出格式，以及在检视时的列类型信息。 |
| DateTime | [DateTime](https://clickhouse.com/docs/en/sql-reference/data-types/datetime/) 允许存储一个时间点，可以表示为日历日期加一天中的时间。 |
| `Enum('ACCEPT', 'REJECT', '-')` | 由命名值组成的枚举类型。ClickHouse 只存储数字，但支持通过名称对这些值做运算。 |
| `SETTINGS allow_nullable_key = 1` | 这个设置允许在 [MergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree/#table_engines-mergetree) 表的排序键和主键中使用 [Nullable 类型](https://clickhouse.com/docs/en/sql-reference/data-types/nullable/#data_type-nullable)的值。 |

下面这条查询帮我们找出了 action 列的所有枚举值。

```sql
SELECT
    action,
    count()
FROM flowlogs_us_east_2
GROUP BY action

┌─action─┬───count()─┐
│ -      │    794510 │
│ REJECT │   3164999 │
│ ACCEPT │ 510006128 │
└────────┴───────────┘
```

> 💡 **译注**：为什么这几处类型改动值得单独列一张表？因为它们正好命中列式存储的成本所在。`LowCardinality` 把重复字符串换成字典编码，`IPv4` 把点分字符串压成 4 字节整数并顺带提供 `IPv4CIDRToRange()` 这类函数，`DateTime` 让 `start`/`end` 从「看不懂的 epoch 整数」变成可比较、可做时间函数的列，`Enum` 把三种 action 压成一个字节。更关键的是**排序键**：`ORDER BY (action, ...)` 让 `WHERE action = 'REJECT'` 这类查询能靠主键索引直接跳过数据块——下文那条 0.63 秒的查询就是靠它，而不是靠更快的机器。

### 第 3.3.1 步：直接从 S3 导入数据

把数据导入 ClickHouse 实例有多种选择。你可以用下面这条命令直接从 S3 导入文件，这是最方便的方式。

```sql
INSERT INTO flowlogs_us_east_2
SELECT * FROM s3(
  'https://s3.us-east-2.amazonaws.com/<bucket-name>/AWSLogs/<aws account>/vpcflowlogs/<region>/2023/01/**/*.log.parquet',
  'AWS_ACCESS_KEY',
  'AWS_SECRET_KEY',
  Parquet
)

0 rows in set. Elapsed: 744.802 sec. Processed 517.07 million rows, 32.55 GB (694.24 thousand rows/s., 43.70 MB/s.)
```

### 第 3.3.2 步：从本地机器导入数据

你可以把 S3 上所有 parquet 文件下载下来，然后用下面的步骤直接导入 ClickHouse 实例。这种导入会因为依赖你的网络带宽而更慢，但如果你已经能本地访问这些数据，它也是一种可用的选择。

````bash
aws s3 sync s3://<prefix>-us-east-2-flow-logs.clickhouse.cloud .

for f in **/*.log.parquet
do
  echo "Importing $f"
  cat $f | clickhouse client --query "INSERT INTO flowlogs_us_east_2_v4 FORMAT Parquet"  --host <instance>.us-west-2.aws.clickhouse.cloud  --secure  --port 9440  --password <password>
done
````

### 第 3.4 步：导入数据集统计

我为这篇博文使用的 Flow Log 数据集约有 5 亿行。

```sql
SELECT
    concat(database, '.', table) AS table,
    formatReadableSize(sum(bytes)) AS size,
    sum(rows) AS rows,
    max(modification_time) AS latest_modification,
    sum(bytes) AS bytes_size,
    formatReadableSize(sum(primary_key_bytes_in_memory)) AS primary_keys_size
FROM system.parts
WHERE active AND (table = 'default.flowlogs_us_east_2_v4')
GROUP BY
    database,
    table
ORDER BY bytes_size DESC
```

```
┌─table─────────────────────────┬─size─────┬──────rows─┬─latest_modification─┬─bytes_size─┬─primary_keys_size─┐
│ default.flowlogs_us_east_2_v4 │ 2.30 GiB │ 517069187 │ 2023-01-30 13:03:51 │ 2465625288 │ 3.63 MiB          │
└───────────────────────────────┴──────────┴───────────┴─────────────────────┴────────────┴───────────────────┘
```

同样的表统计也可以直接从系统表里取。

```sql
SELECT
    name,
    primary_key,
    total_rows,
    total_bytes
FROM system.tables
WHERE name = 'flowlogs_us_east_2_v4'
```

```
┌─name──────────────────┬─primary_key────────────────────────────────────┬─total_rows─┬─total_bytes─┐
│ flowlogs_us_east_2_v4 │ action, srcaddr, dstaddr, protocol, start, end │  517069187 │  2465625288 │
└───────────────────────┴────────────────────────────────────────────────┴────────────┴─────────────┘
```

## 第 4 步：分析数据

现在数据已经装进 ClickHouse 了，可以开始分析。下面几个示例查询可以用来分析 flow logs。

### 第 4.1 步：找出被拒绝流量最多的 IP

```sql
SELECT
    srcaddr,
    dstaddr,
    count(*) AS count
FROM flowlogs_us_east_2_v4
WHERE action = 'REJECT'
GROUP BY
    srcaddr,
    dstaddr
ORDER BY count DESC
LIMIT 10

┌─srcaddr───────┬─dstaddr───────┬─count─┐
│ 52.219.93.41  │ 10.xx.148.26  │  5068 │
│ 10.xx.34.239  │ 10.xx.158.94  │  4575 │
│ 10.xx.34.239  │ 10.xx.18.221  │  4569 │
│ 10.xx.34.239  │ 10.xx.165.205 │  4569 │
│ 10.xx.61.214  │ 10.xx.124.154 │  4567 │
│ 10.xx.34.239  │ 10.xx.57.228  │  4567 │
│ 10.xx.61.214  │ 10.xx.57.150  │  4566 │
│ 10.xx.61.214  │ 10.xx.42.227  │  4565 │
│ 10.xx.134.164 │ 10.xx.42.227  │  4565 │
│ 10.xx.34.239  │ 10.xx.7.57    │  4565 │
└───────────────┴───────────────┴───────┘

10 rows in set. Elapsed: 0.631 sec. Processed 3.22 million rows, 145.81 MB (5.10 million rows/s., 230.90 MB/s.)
```

### 第 4.2 步：找出流量最大的 IP

```sql
SELECT
    srcaddr,
    dstaddr,
    sum(bytes) AS sum_bytes,
    sum(packets) AS sum_packets,
    count(*) AS num_connects
FROM flowlogs_us_east_2_v4
GROUP BY
    srcaddr,
    dstaddr
ORDER BY sum_bytes DESC
LIMIT 10

┌─srcaddr───────┬─dstaddr───────┬────sum_bytes─┬─sum_packets─┬─num_connects─┐
│ 52.219.98.217 │ 10.xx.4.152   │ 408892749105 │   288418578 │        16720 │
│ 52.219.101.9  │ 10.xx.148.26  │ 113090806589 │    79170936 │         2354 │
│ 52.219.92.65  │ 10.xx.129.150 │ 104062457099 │    72194254 │         2787 │
│ 10.xx.151.54  │ 162.xxx.yyy.2 │  90002563685 │    62017417 │         2739 │
│ 10.xx.151.54  │ 10.xx.232.160 │  85990237301 │    60482186 │        37800 │
│ 10.xx.232.160 │ 162.xxx.yyy.2 │  83703023903 │    63673370 │         9048 │
│ 162.xxx.yyy.2 │ 10.xx.143.254 │  76876274499 │    51932321 │         7026 │
│ 162.xxx.yyy.2 │ 10.xx.232.160 │  71774911712 │    58531508 │         9069 │
│ 10.xx.232.160 │ 10.xx.143.254 │  71636349482 │    49617103 │        41563 │
│ 10.xx.72.138  │ 162.xxx.yyy.2 │  68960063436 │    46908157 │         4038 │
└───────────────┴───────────────┴──────────────┴─────────────┴──────────────┘

10 rows in set. Elapsed: 30.346 sec. Processed 517.07 million rows, 32.23 GB (17.04 million rows/s., 1.06 GB/s.)
```

### 第 4.3 步：找出流量最大且来自 VPC 外部的 IP

```sql
WITH IPv4CIDRToRange(toIPv4('10.XX.0.0'), 16) AS mask
SELECT
    srcaddr,
    dstaddr,
    sum(bytes) AS sum_bytes,
    sum(packets) AS sum_packets,
    count(*) AS num_connects
FROM flowlogs_us_east_2_v4
WHERE (srcaddr < (mask.1)) OR (srcaddr > (mask.2))
GROUP BY
    srcaddr,
    dstaddr
ORDER BY sum_bytes DESC
LIMIT 10

┌─srcaddr────────┬─dstaddr───────┬────sum_bytes─┬─sum_packets─┬─num_connects─┐
│ 52.219.98.217  │ 10.XX.4.152   │ 408892749105 │   288418578 │        16720 │
│ 52.219.101.9   │ 10.XX.148.26  │ 113090806589 │    79170936 │         2354 │
│ 52.219.92.65   │ 10.XX.129.150 │ 104062457099 │    72194254 │         2787 │
│ 162.243.189.2  │ 10.XX.143.254 │  76876274499 │    51932321 │         7026 │
│ 162.243.189.2  │ 10.XX.232.160 │  71774911712 │    58531508 │         9069 │
│ 52.219.176.33  │ 10.XX.4.152   │  64240559865 │    44917125 │         2682 │
│ 52.219.109.137 │ 10.XX.129.150 │  39752096707 │    27800978 │          823 │
│ 52.219.98.145  │ 10.XX.123.186 │  39421406790 │    28161428 │         2426 │
│ 52.219.109.153 │ 10.XX.123.186 │  32397795186 │    23754825 │         4861 │
│ 52.219.142.65  │ 10.XX.148.26  │  32010932847 │    22743875 │         3889 │
└────────────────┴───────────────┴──────────────┴─────────────┴──────────────┘

10 rows in set. Elapsed: 4.327 sec. Processed 105.19 million rows, 2.95 GB (24.31 million rows/s., 680.69 MB/s.)
```

### 第 4.4 步：找出流量最大且发往公网 IP 的 IP

```sql
WITH IPv4CIDRToRange(toIPv4('10.XX.0.0'), 16) AS mask
SELECT
    srcaddr,
    dstaddr,
    sum(bytes) AS sum_bytes,
    sum(packets) AS sum_packets,
    count(*) AS num_connects
FROM flowlogs_us_east_2_v4
WHERE (dstaddr < (mask.1)) OR (dstaddr > (mask.2))
GROUP BY
    srcaddr,
    dstaddr
ORDER BY sum_bytes DESC
LIMIT 10

┌─srcaddr───────┬─dstaddr────────┬───sum_bytes─┬─sum_packets─┬─num_connects─┐
│ 10.XX.151.54  │ 162.243.189.2  │ 90002563685 │    62017417 │         2739 │
│ 10.XX.232.160 │ 162.243.189.2  │ 83703023903 │    63673370 │         9048 │
│ 10.XX.72.138  │ 162.243.189.2  │ 68960063436 │    46908157 │         4038 │
│ 10.XX.212.81  │ 162.243.189.2  │ 61244530980 │    41655380 │         3613 │
│ 10.XX.123.186 │ 52.219.108.201 │ 18577571671 │    13228030 │        13384 │
│ 10.XX.123.186 │ 52.219.94.153  │ 16666940461 │    11551738 │         2477 │
│ 10.XX.151.54  │ 52.219.110.185 │ 14360554536 │    10297054 │         8184 │
│ 10.XX.72.138  │ 52.219.143.81  │ 14306330457 │    10432147 │        18176 │
│ 10.XX.123.186 │ 52.219.99.57   │ 14168694748 │    10038959 │         7574 │
│ 10.XX.123.186 │ 52.219.143.73  │ 14158734985 │     9845027 │         2867 │
└───────────────┴────────────────┴─────────────┴─────────────┴──────────────┘

10 rows in set. Elapsed: 4.361 sec. Processed 160.77 million rows, 3.46 GB (36.87 million rows/s., 792.99 MB/s.)
```

在网上搜一下以 `52.219.x.x` 开头的目标 IP，就会发现它们属于 AWS S3 服务。

来源：[https://www.netify.ai/resources/ips/52.219.108.201](https://www.netify.ai/resources/ips/52.219.108.201)

## 第 5 步：为 Flow Logs 补维

回到我们最初的计划——分析跨可用区（AZ）流量，我们需要加载 EC2 元数据用于分析。不幸的是，AWS flow logs 不包含任何关于 IP 的数据，也不包含 EC2 实例运行在哪个 AZ。因此我们要从 AWS API 取这些数据，并把它存进 ClickHouse。

![analyzing_flow_logs.png](https://clickhouse.com/uploads/analyzing_flow_logs_cedec304da.png)

{{< figure src="/images/posts/clickhouse/blog-0076-analyzing-aws-fow-logs-using-clickhouse/01-flow.svg" caption="整条链路：Flow Logs 以 Parquet 落到 S3，由 s3() 表函数整段摄取进以 action 打头的 MergeTree，查询时再靠 EC2 元数据字典把 IP 翻译成可用区与组件标签。" >}}

### 第 5.1 步：获取 AWS IP 的元数据

获取 VPC 中 IP 对应可用区（AZ）的一种方式是用 `aws ec2 describe-instances` CLI 命令。我们所有的 EC2 实例都打了标签，所以我们知道上面跑的是哪些组件。下面是简化后的输出示例。运行这条命令，我们得到一个制表符分隔的文件，可以很容易地导入 ClickHouse。你可以按自己环境里用的名字调整 **Tags**。

```bash
aws ec2 describe-instances --output text --query 'Reservations[*].Instances[*].[InstanceId, Placement.AvailabilityZone, PrivateIpAddress, [Tags[?Key==`Name`].Value] [0][0], [Tags[?Key==`eks:nodegroup-name`].Value] [0][0], [Tags[?Key==`dataplane_component`].Value] [0][0] ]' > us-east2-ec2-metadata.tsv
```

这条命令的输出大致如下。

```
i-0bda6c63322caa392     us-east-2b      10.xx.89.232    core    ng-us-east-2-core-b-0
i-0b283e306faa2fed3     us-east-2c      10.xx.134.164   core    ng-us-east-2-core-c-0
i-04ac9aea1fd1e04b9     us-east-2a      10.xx.61.214    core    ng-us-east-2-core-a-0
i-0c037e5f3cbf70abe     us-east-2a      10.xx.34.239    core    ng-us-east-2-core-a-0
i-039325803992c97d5     us-east-2a      10.xx.40.15     keeper  ng-us-east-2-keeper-a-0
i-00d0c53e442d6c445     us-east-2a      10.xx.45.139    keeper  ng-us-east-2-keeper-a-0
i-08a520c6a5b0f2ff9     us-east-2a      10.xx.59.108    keeper  ng-us-east-2-keeper-a-0
```

要导入这个制表符分隔文件，我们得先建一张表。可以用 `clickhouse local` 拿到 schema 描述。

```sql
> clickhouse local --query "DESCRIBE TABLE file('us-east2-ec2-metadata.tsv')" --format=Pretty

CREATE TABLE us_east_2_ec2metadata
(
    `instanceId` LowCardinality(Nullable(String)),
    `availabilityZone` LowCardinality(Nullable(String)),
    `privateIpAddress` Nullable(IPv4),
    `tagName` LowCardinality(Nullable(String)),
    `tagNodegroupName` LowCardinality(Nullable(String))
)
ENGINE = MergeTree
ORDER BY privateIpAddress
SETTINGS allow_nullable_key = 1
```

要导入这些数据，可以运行下面的命令：

```bash
cat us-east2-ec2-metadata.tsv | clickhouse client --query "INSERT INTO us_east_2_ec2metadata FORMAT TSV"
                          --host <instance>.us-west-2.aws.clickhouse.cloud
                          --secure
                          --port 9440
                          --password <password>
```

基于 EC2 元数据，我们创建一个字典，用它更方便地给结果集补上 EC2 标签。

```sql
CREATE DICTIONARY us_east_2_ec2_instances_dict
(
    `privateIpAddress` Nullable(String),
    `instanceId` Nullable(String),
    `availabilityZone` Nullable(String),
    `tagName` Nullable(String),
    `tagNodegroupName` Nullable(String)
)
PRIMARY KEY privateIpAddress
SOURCE(CLICKHOUSE(DB 'default' TABLE us_east_2_ec2metadata))
LIFETIME(MIN 1 MAX 10)
LAYOUT(COMPLEX_KEY_HASHED())
```

有了字典，我们就能方便地为某个 IP 查到标签，并给结果表补维。

```sql
SELECT dictGet(us_east_2_ec2_instances_dict, 'tagName', '10.xx.0.239')

┌─dictGet(us_east_2_ec2_instances_dict, 'tagName', '10.xx.0.239')─┐
│ core                                                            │
└─────────────────────────────────────────────────────────────────┘

1 rows in set. Elapsed: 0.485 sec.
```

> 💡 **译注**：为什么这里要用 `DICTIONARY` 而不是直接 `JOIN`？因为字典是**独立于查询预先加载**的哈希表，`dictGet()` 是一次内存查表，而 `JOIN` 每次都要现场构建哈希。下文第 5.2 步两个 `INNER JOIN` 之所以还能跑得快，是因为两边都是小表（几十个实例）且 `privateIpAddress` 是 `ORDER BY` 键；但若换成「每行都要查十几次属性」，字典的优势就出来了。另外 `LIFETIME(MIN 1 MAX 10)` 说明这份映射本身会随实例扩缩容变化，靠 1–10 秒的过期窗口自动刷新，不用手动 reload。

### 第 5.2 步：找出跨可用区流量最大的 IP

```sql
SELECT
    f.srcaddr,
    dictGetOrNull('us_east_2_ec2_instances_dict', 'tagName', IPv4NumToString(f.srcaddr)) AS tagSrc,
    dictGetOrNull('us_east_2_ec2_instances_dict', 'availabilityZone', IPv4NumToString(f.srcaddr)) AS azSrc,
    f.dstaddr,
    dictGetOrNull('us_east_2_ec2_instances_dict', 'tagName', IPv4NumToString(f.dstaddr)) AS tagDest,
    dictGetOrNull('us_east_2_ec2_instances_dict', 'availabilityZone', IPv4NumToString(f.dstaddr)) AS azDest,
    sum(f.bytes) AS sum_bytes
FROM flowlogs_us_east_2_v4 AS f
INNER JOIN us_east_2_ec2metadata AS i1 ON f.srcaddr = i1.privateIpAddress
INNER JOIN us_east_2_ec2metadata AS i2 ON f.dstaddr = i2.privateIpAddress
WHERE i1.availabilityZone != i2.availabilityZone
GROUP BY
    f.srcaddr,
    f.dstaddr
ORDER BY sum_bytes DESC
LIMIT 10

┌─f.srcaddr─────┬─tagSrc───┬─azSrc──────┬─f.dstaddr─────┬─tagDest─┬─azDest─────┬──sum_bytes─┐
│ 10.xx.171.252 │ core     │ us-east-2c │ 10.xx.0.239   │ core    │ us-east-2a │ 1902671332 │
│ 10.xx.74.154  │ core     │ us-east-2b │ 10.xx.0.239   │ core    │ us-east-2a │  507520688 │
│ 10.xx.172.251 │ core     │ us-east-2c │ 10.xx.0.239   │ core    │ us-east-2a │  224974948 │
│ 10.xx.15.27   │ dev      │ us-east-2a │ 10.xx.153.9   │ server  │ us-east-2c │   43971454 │
│ 10.xx.19.138  │ server   │ us-east-2a │ 10.xx.153.9   │ server  │ us-east-2c │   42983148 │
│ 10.xx.6.209   │ mgmt     │ us-east-2a │ 10.xx.87.223  │ mgmt    │ us-east-2b │   41120344 │
│ 10.xx.122.178 │ server   │ us-east-2b │ 10.xx.153.9   │ server  │ us-east-2c │   40911334 │
│ 10.xx.72.138  │ dev      │ us-east-2b │ 10.xx.153.9   │ server  │ us-east-2c │   37413716 │
│ 10.xx.47.141  │ server   │ us-east-2a │ 10.xx.153.9   │ server  │ us-east-2c │   37273446 │
│ 10.xx.0.239   │ core     │ us-east-2a │ 10.xx.171.252 │ core    │ us-east-2c │   33990090 │
└───────────────┴──────────┴────────────┴───────────────┴─────────┴────────────┴────────────┘
```

现在我们知道哪些组件造成了最多的跨可用区流量，就可以专注改进这些组件的数据读写方式。

## 小结

希望你能从这篇博文里找到有用的信息。既然 flow log 数据已经装进 ClickHouse，你手上就有了一整套 SQL 能力，可以随意切分分析你的数据。

期待你的评论。我很好奇你还在用 flow logs 做什么。

## 链接

* AWS Flow Logs，[https://docs.aws.amazon.com/vpc/latest/userguide/flow-logs.html](https://docs.aws.amazon.com/vpc/latest/userguide/flow-logs.html)
* 关于 AWS 跨 AZ 数据传输成本的博文，[https://www.lastweekinaws.com/blog/aws-cross-az-data-transfer-costs-more-than-aws-says/](https://www.lastweekinaws.com/blog/aws-cross-az-data-transfer-costs-more-than-aws-says/)
* ClickHouse 文档，[https://clickhouse.com/docs/en/home](https://clickhouse.com/docs/en/home)

---

## 总结

- **先定格式再谈性能**：Flow Logs 导出时选 Parquet，比 CSV/文本省掉一整轮解析，作者 5.17 亿行从 S3 直灌只用 744 秒。这是整条链路里性价比最高的一次性决策。
- **排序键决定查询能不能「只扫一小块」**：以 `action` 打头让 REJECT 类查询只碰 322 万行 145 MB（0.63 秒）；而全表 `GROUP BY srcaddr,dstaddr` 要扫 517M 行 32 GB（30 秒）。同一个表、同一份数据，差 48 倍。
- **类型不是装饰**：`IPv4` 让 `IPv4CIDRToRange()` 和范围比较成为可能，这正是第 4.3/4.4 步「区分 VPC 内外流量」的写法基础；用 `String` 存 IP 就只能靠字符串前缀匹配，既慢又错。
- **Flow Logs 单独用只能看连接，补上元数据才能看钱**：EC2 的 AZ 与组件标签不在日志里，必须从 `describe-instances` 另取一份，建表 + 建 `DICTIONARY` 后才有第 5.2 步那张「谁在跨 AZ」的表。
- **注意跨 AZ 计费的口径**：账单按「发出 + 接收」两个方向各算一次，所以日志里看到的 `sum(bytes)` 乘以 2 才是实际的计费字节数，很容易低估一半。
- 顺带一个实用结论：以 `52.219.x.x` 开头的目标地址属于 AWS S3，看到排名靠前的「外网流量」先别慌，很可能只是自家应用在读写对象存储。
