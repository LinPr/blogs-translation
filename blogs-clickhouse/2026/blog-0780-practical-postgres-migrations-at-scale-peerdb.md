# 让大规模 Postgres 迁移变得可行：用 PeerDB 两小时搬完 1TB

> 原文标题：Making large Postgres migrations practical: 1TB in 2 hours with PeerDB
> 原文链接：https://clickhouse.com/blog/practical-postgres-migrations-at-scale-peerdb
> 发布日期：2026-02-19
> 原文作者：Amogh Bharadwaj

---

## 核心要点

- 基准测试用一张 1TB、36 亿行的 `firenibble` 表比较三种工具：**PeerDB 8 线程 1 小时 49 分**，原生逻辑复制 8 小时 40 分，`pg_dump`/`pg_restore` 17 小时 5 分——差距接近 **9.4 倍**。
- PeerDB 快的原因是 **Parallel Snapshotting**：用 `pg_export_snapshot()` 固定一致性视图，再按 **CTID 范围**把单张大表切成逻辑分区，多 worker 并发 `COPY BINARY` 流式搬运。
- 并行度不是越高越好：线程数超过某个阈值后就会撞上**源库网络带宽上限**，1TB 场景 16 线程（2 小时 10 分）反而慢于 8 线程（1 小时 50 分）。
- 传输走 PostgreSQL **二进制 COPY** 格式，避免文本解析带来的精度损失、`NaN`/`INF` 不支持和性能损耗。
- CDC 阶段**复用单个复制连接**、心跳保活、读写解耦，并内置复制槽延迟告警；还能在**不设 `REPLICA IDENTITY FULL`** 的前提下还原未变更的 TOAST 列。
- 未变更 TOAST 列的处理分两层：批内缓存回填，跨批用 `MERGE` 从目标表保留旧值。

## 导读

Postgres 迁移的痛点从来不是「能不能搬」，而是「搬的时候线上还能不能跑」。这篇文章把问题拆成两段——初始加载和增量追平——然后只盯住瓶颈最大的初始加载做量化：同一张 1TB 表、同一个区域、同样的硬件规格，三种工具跑出 17 小时、8 小时 40 分、1 小时 49 分三个量级不同的结果。更有价值的是它解释了「为什么快」：不是靠调参，而是靠按物理行位置（CTID）切分并行读、靠二进制格式省掉编解码。后半段关于 TOAST 列的部分是给真正动手迁移的人看的——那是 Postgres 逻辑解码最经典的坑。读完你能判断自己的库该用哪种工具，以及是否值得为 TOAST 列去掉 `REPLICA IDENTITY FULL` 这个危险前提。

---

我们在一月发布了 [Postgres managed by ClickHouse](https://clickhouse.com/cloud/postgres)，围绕这个项目的热情带来了重要的下一步：让团队能够快速、以最小停机迁移现有的 Postgres 数据库。

本文我们将走一遍 [PeerDB](https://github.com/PeerDB-io/peerdb) 如何支撑快速、可靠的大规模 Postgres 迁移。我们会比较 3 个工具在 1TB 迁移上的性能——[pg_dump](https://www.postgresql.org/docs/current/app-pgdump.html)/[pg_restore](https://www.postgresql.org/docs/current/app-pgrestore.html)、原生[逻辑复制](https://www.postgresql.org/docs/current/logical-replication.html)和 PeerDB——并看看 PeerDB 里为 Postgres 迁移专门做的优化与特性。

## 为什么用 PeerDB 做 Postgres 迁移？

对很多团队来说，在线迁移是能否采用的关键。数据库规模从数百 GB 到数 TB 不等，而生产环境往往无法容忍长时间停机。因此，一条可行的在线迁移路径必须交付：

* 足够高的初始加载吞吐，能高效地把现有数据从源 Postgres 复制到目标 Postgres。
* 持续变更数据捕获（CDC），让两个数据库保持同步。
* 能支持多样的真实 PostgreSQL 负载，包括复杂数据类型、约束、schema 演进、大型 [TOAST](https://www.postgresql.org/docs/current/storage-toast.html) 列等等。

虽然 pg_dump/pg_restore、原生逻辑复制和 [AWS DMS](https://docs.aws.amazon.com/dms/latest/userguide/Welcome.html) 这类工具各有其适用场景，但当它们被用于大规模的在线迁移时，往往在性能、可观测性或运维复杂度上存在取舍。我们会在下面的基准测试章节量化这些取舍。

PeerDB 的 Postgres 到 Postgres 迁移能力就是为直接应对这些约束而设计的。它提供**高速初始加载**和持续 CDC，同时**支持 TOAST 列而无需 `REPLICA IDENTITY FULL`**、自动**新增列**，并且 PeerDB **完全开源**。

你可以把它用于**任何 Postgres 到 Postgres 的迁移**，包括自建、托管，或跨云厂商的场景。

## 大规模 Postgres 迁移的基准测试

对大多数大规模迁移来说，主要瓶颈是**初始加载**，即把所有表里的现有数据从源 Postgres 复制到目标 Postgres。

虽然持续的变更数据捕获（CDC）会在切换前保持系统同步，但对历史数据的初始拷贝往往占据整个迁移时间线的大头。对以 TB 计的数据集，这个阶段可能耗时数天，某些工具甚至需要数周。

让我们比较 pg_dump/pg_restore、原生逻辑复制和 PeerDB 在初始加载上的性能。

### 环境配置

基准测试的配置如下：

* **源数据库**：AWS RDS 实例，Postgres 18，规格 db.r8g.2xlarge，8 VCPU、64GB RAM、12000 预置 IOPS、gp3。
* **目标数据库**：Postgres managed by ClickHouse，Postgres 18，8 VCPU、64GB RAM，NVMe 支撑，1875 GB 存储。同样位于 AWS。
* **EC2**：[c5d.12xlarge](https://us-west-2.console.aws.amazon.com/ec2/home?region=us-west-2#InstanceTypes:instanceType=c5d.12xlarge)，运行 ubuntu-noble-24.04-amd64。

上述所有资源都位于 us-west-2c 区域。

### 数据

我们使用的数据集是 [firenibble 数据库](https://github.com/PeerDB-io/ab-scale-testing/tree/main)，它由一张包含多种类型的表构成。基准测试在这张单一的大表上进行，因为这反映了大多数真实世界的 schema——它们可能有数百张表，但在大规模数据库迁移中，其中一张（或少数几张）大表会成为主要瓶颈。

```sql

CREATE TABLE IF NOT EXISTS firenibble
(
    f0 BIGINT PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    f1 BIGINT,
    f2 BIGINT,
    f3 INTEGER,
    f4 DOUBLE PRECISION,
    f5 DOUBLE PRECISION,
    f6 DOUBLE PRECISION,
    f7 DOUBLE PRECISION,
    f8 VARCHAR COLLATE pg_catalog."default",
    f9 VARCHAR COLLATE pg_catalog."default",
    f10 DATE,
    f11 DATE,
    f12 DATE,
    f13 VARCHAR COLLATE pg_catalog."default",
    f14 VARCHAR COLLATE pg_catalog."default",
    f15 VARCHAR COLLATE pg_catalog."default"
);
```

用来创建和填充这张表的工具在 PeerDB 的一个公开仓库里，你可以[在这里](https://github.com/PeerDB-io/ab-scale-testing)查看。填充时字符串长度设为 32。这张表最终大小为 1TB，共摄入 36 亿行。

```c
tb_test=> select pg_size_pretty(pg_relation_size('firenibble'));
 pg_size_pretty
----------------
 1000 GB
(1 row)
```

### 1TB 表的测试

我们把上面这张表分别用三种工具（PeerDB、pg_dump/pg_restore、原生逻辑复制）执行初始加载，到 Postgres managed by ClickHouse。

#### pg_dump 与 pg_restore

由于我们只有一张表，这里采用了 dump 与 restore 之间流式直连的方式，大致如下：

```shell
 time pg_dump
  -d '<source_postgres_connection_string>'
  -Fc
  -t firenibble
  --data-only
  --verbose
  | pg_restore
    -d '<destination_postgres_connection_string>'
  --data-only
  --verbose
  --no-owner
  --no-acl
```


这样可以让导出与恢复同时进行，无需等一个结束再开始另一个。这也避免了导出到磁盘所需的 IOPS 开销。该加载使用 pg_dump 的默认压缩设置。

顺便提一句，pg_dump 和 pg_restore **不支持对单张表并行化加载**。我们稍后会在本文中看看 PeerDB 是如何做到这一点的。

```shell
pg_restore: connecting to database for restore
pg_restore: processing data for table "public.firenibble"
pg_restore: executing SEQUENCE SET firenibble_f0_seq

real    1024m58.739s
user    1133m6.474s
sys     39m19.008s
```

整张表在目标端加载完成共耗时 **17 小时 5 分钟**。

#### 原生逻辑复制

源 RDS 作为 publisher，只针对这一张表创建了 publication。

```sql
tb_test=> CREATE PUBLICATION fire_pub FOR TABLE firenibble;
CREATE PUBLICATION
```

接着，在 Postgres managed by ClickHouse 上创建 subscription，指向上面的数据库和 publication。

```sql
logical_replication_test=# CREATE SUBSCRIPTION rds_subscription
logical_replication_test-# CONNECTION '<source_connection_string>'
logical_replication_test-# PUBLICATION fire_pub;
logical_replication_test=# NOTICE:  created replication slot "rds_subscription" on publisher
logical_replication_test-# CREATE SUBSCRIPTION
```

这会立即开始初始加载。注意，这里同样无法对单张表并行加载；它由 Postgres 中单个同步 worker 完成。

```c
// grep Postgres subscriber logs for "synchronization"
2026-02-17 21:34:27.175 UTC [35026:1] (0,521/2): host=,db=,user=,app=,client= LOG: logical replication table synchronization worker for subscription "rds_subscription", table "firenibble" has started

2026-02-18 06:15:18.842 UTC [35026:2] (0,521/8): host=,db=,user=,app=,client= LOG: logical replication table synchronization worker for subscription "rds_subscription", table "firenibble" has finished
```

总体下来，原生逻辑复制用 **8 小时 40 分钟**加载完数据。

#### PeerDB（8 线程）

PeerDB 的架构涉及 **peers**（指向数据存储）和 **mirrors**（peer 之间的数据移动管道）。这里源 peer 是 RDS，目标 peer 是 Postgres managed by ClickHouse。

在 PeerDB 中创建 mirror 时，你可以设置初始加载并行度，以及其他用于决定逻辑分片大小和**跨表并行度**的参数。

在我们的场景里，因为只有 1 张表，所以把跨表并行度设为 1，单表并行度设为 8。

总体下来，PeerDB 用 **1 小时 49 分钟**同步完这张 1 TB 的表。

![1.png](https://clickhouse.com/uploads/1_25ee8d61b6.png)

{{< figure src="/images/posts/clickhouse/blog-0780-practical-postgres-migrations-at-scale-peerdb/01-flow.svg" caption="PeerDB 的两阶段：先用固定快照按 CTID 逻辑切分、多 worker 并行 COPY，再由单条复制连接持续追平增量直到切换。" >}}

#### 测试矩阵

我们针对上面这张表的不同大小以及 PeerDB 的不同并行度配置跑了初始加载测试。结果如下。

|  | 10 GB | 100 GB | 1000 GB |
| :---- | :---- | :---- | :---- |
| **pg_dump / pg_restore** | 11 分 20 秒 | 1 小时 48 分 | 17 小时 5 分 |
| **原生逻辑复制** | 2 分 43 秒 | 23 分 33 秒 | 8 小时 40 分 |
| **PeerDB 4 线程** | 1 分 26 秒 | 18 分 45 秒 | 4 小时 39 分 |
| **PeerDB 8 线程** | 1 分 25 秒 | 15 分 24 秒 | 1 小时 50 分 |
| **PeerDB 16 线程** | 1 分 25 秒 | 10 分 34 秒 | 2 小时 10 分 |

#### 网络吞吐瓶颈

结果呈现出一个有意思的模式：对给定数据量，当并行度超过某个阈值后，负载就撞上了 RDS 实例网络带宽包络的上限，继续增加并行线程不再带来明显的性能收益。

![2.png](https://clickhouse.com/uploads/2_d3350084d4.png)
_源端网络吞吐出现平台期_

#### 百分比对比

在整个矩阵中，PeerDB 的相对性能如下。

![3.png](https://clickhouse.com/uploads/3_241afce7d2.png)

## PeerDB 为什么比 pg_dump/pg_restore 和原生逻辑复制更快？

我们在基准测试中观察到的性能提升，直接来自 PeerDB 执行初始加载的方式。PeerDB 中的 **Parallel Snapshotting（并行快照）** 通过基于 CTID 对单张大表做逻辑切分，实现了初始加载的并行化。这种方式在保持一致性快照的同时并发流式传输各个分区，相比单线程全表扫描显著缩短了加载时间。我们来看看它是怎么工作的：

### 一致性

流程首先通过 `pg_export_snapshot()` 创建**源数据库的一致性快照**。这确保所有并行线程读取的是数据库中同一时间点的数据。

### 用 CTID 做逻辑切分

CTID 是每张表上的一个[系统列](https://www.postgresql.org/docs/current/ddl-system-columns.html)，代表某一行在 Postgres 表内的物理位置。

表通过 CTID 被划分成多个逻辑段。通过把表切成 CTID 范围，我们得到了相互独立的数据块。

每个 worker 每次读取一个 CTID 范围，用限制在该范围上的 `SELECT` 查询，把结果流式发送到目标端。

按 CTID 范围过滤的查询是高效的，因为它们直接作用于表内行的物理位置。在实践中，这让数据库得以按行在磁盘上的存储顺序来读取。按存储顺序读数据能改善 I/O 性能，并避免反复扫描表的相同部分。

在较老版本的 Postgres 中，不支持 TID 范围扫描。这类场景下 PeerDB 还提供另外两种分区策略——MinMax 和 NTILE——但本文不涉及。

### 流式写入目标端

上面创建的每个逻辑分区都通过 PostgreSQL 的二进制 `COPY` 协议传输：

* 源端 `COPY TO STDOUT`
* 目标端 `COPY FROM STDIN`

这让导出和恢复同时发生，无需写入中间文件。二进制格式相较文本格式还降低了开销，后面会详细解释。

为避免占用过多内存，每个 worker 使用游标按批取数和流式传输。

![4.png](https://clickhouse.com/uploads/4_c74894f5eb.png)

### 韧性与可观测性

使用 pg_dump 或原生逻辑复制这类工具做单一顺序加载时，一个痛点是**缺乏对初始加载进度的细粒度可见性**。而 PeerDB 的并行初始加载在这点上是个优势：你能确切看到已同步多少分区、还剩多少分区。这让你更容易估算初始加载时间。

![5.png](https://clickhouse.com/uploads/5_11eda65417.png)

单分区导出的另一个陷阱是：某个时刻的失败可能导致数天甚至数周的进度全部丢失。PeerDB 对它执行的每一项活动都有**自动失败重试机制**。在并行快照下，网络中断这类间歇性错误只会影响那一个分区，触发即时重试，对整体初始加载时间的影响可以忽略。

## 用 PostgreSQL 二进制格式保持数据保真

为降低迁移开销，我们考虑的不只是并行度。我们还消除了传输中或传输后不必要的数据转换。

PostgreSQL 的 wire protocol 支持两种在客户端与服务端之间传输数据的格式。第一种是文本格式，数据被编码为人类可读的字符串。这要求在接收端做解析，而且由于 ASCII 编码会带来网络开销。

[**PeerDB 使用二进制格式**](https://github.com/PeerDB-io/peerdb/pull/1565#pullrequestreview-3818253976)，数据以 Postgres 原生二进制表示编码。这样我们无需解析信息，并把数据类型信息透传给目标端，确保目标表每一列的数据类型规格与源端完全一致。

在处理 JSON 数组这类复杂数据类型时，这一点感受最强。以文本格式接收这类数据时，反序列化 JSON 值可能导致精度损失、不支持 `NaN` 或 `INF` 这类常量，以及同步性能下降。而在二进制格式下，无需任何这类转换。

以原生二进制表示保留数据，最小化了类型不匹配或精度问题的风险，确保应用流量切到目标端时**可预测、无缝地完成 cutover**。

> 💡 **译注**：为什么二进制格式对「保真」这么关键？Postgres 的文本输出格式是**有损的投影**——它把值渲染成字符串，精度、`NaN`、`Infinity`、`timestamptz` 的时区偏移、`numeric` 的标度都可能在这一步被截断或规范化。接收端再解析回来时，得到的不一定是最初那个值。二进制格式走的是 `COPY BINARY`，字段以类型自身的紧凑表示传输（例如 `float8` 就是 IEEE754 的 8 字节），中间没有字符串这一层，所以类型和值都原样搬过去。代价是二进制格式对 schema 变更更敏感——列顺序或类型一变，旧的二进制流就不能直接复用，这也是为什么 PeerDB 会把列定义一起带过去建目标表。

## 高效可靠的 CDC

初始快照完成后，系统转入持续变更数据捕获（CDC），**在 cutover 之前保持源与目标同步**。这个阶段对最小化停机时间、在持续写入负载下维持一致性至关重要。

本节我们看两个关键的工程考量：高效消费复制槽，以及降低复制开销——尤其是对大型或复杂的行结构。

### 读取复制槽

在维持高吞吐摄入负载时，消费复制槽至关重要；一旦复制滞后跟不上，沉重的复制槽会拖累源 Postgres 实例的存储，且只能通过 drop 掉复制槽、做全量重同步来恢复。

PeerDB 在其同步批次之间**复用单个复制连接**，确保复制槽始终活跃。它还会周期性向 Postgres 发送 status standby 更新，避免触发复制超时。

它的架构还让从源拉取数据与向目标推送数据成为相互独立的进程，因此推送侧的失败不会阻碍复制槽的消费。

PeerDB 开箱即提供**复制槽延迟告警**能力（通过 Slack 和 Email），确保业务负载不会遭遇意外中断。

### 支持未变更的 TOAST 列

[TOAST](https://www.postgresql.org/docs/current/storage-toast.html) 是 PostgreSQL 处理大字段值的机制。在使用 Postgres 默认逻辑解码插件 `pgoutput` 做变更数据捕获（CDC）时，未变更的 TOAST 列不会被包含在复制流中，而是显示为 `NULL`，这在数据迁移期间会出问题。这是逻辑解码用户[常见的坑](https://blog.peerdb.io/overcoming-pitfalls-of-postgres-logical-decoding#heading-toast-columns-need-replica-identity-full)之一。可以通过在源表上设置 `REPLICA IDENTITY FULL` 来解决。然而这常常让用户顾虑，因为它要求修改源数据库。

PeerDB 支持在 CDC 期间流式传输未变更的 TOAST 列，而无需在源表上设置 `REPLICA IDENTITY FULL`。概括地说，它依赖目标端此前已存储的 TOAST 列值来重建未变更的 TOAST 列。

我们来细看一下内部算法。

#### 批次内回填的缓存技巧

在读取来自 Postgres 的逻辑复制消息时，PeerDB 会维护一份作用域为当前记录批次的 CDC 记录缓存。

带未变更 TOAST 列的 UPDATE 会利用 Postgres 逻辑复制协议消息中提供的信息被检测出来。PeerDB 随后能在同一批次里更早的 INSERT 或 UPDATE 记录中查到这些列，并**回填缺失的值**。

![6.png](https://clickhouse.com/uploads/6_399f4e40c2.png)

#### 用 MERGE 取回 TOAST 列的前一个状态

PeerDB 把所有拉取到的变更数据存放在一张 raw 表里。作为这项工作的一部分，我们在 raw 表中为批次内每张表存储所有**TOAST 列的唯一组合**。

随后用 Postgres 的 `MERGE` 命令把 insert、update、delete 记录从 raw 表复制到目标表，同时确保**未变更的 TOAST 列值在目标表中保持原样**。

我们可以用上面图示的表结构，走一遍一个简单的 `MERGE` 命令示例。

1）首先，我们按主键值对记录分组，并依据它们从源端被拉取的时间排序。

```sql
WITH src_rank AS (
    SELECT
        _peerdb_data, -- contains the change-data record (insert, update or delete)
        _peerdb_record_type, -- says if it's insert(0), update(1) or delete(2)
        _peerdb_unchanged_toast_columns, -- comma separated string of columns
        RANK() OVER (
            PARTITION BY (_peerdb_data ->> 'id') :: integer -- group by primary key
            ORDER BY
                _peerdb_timestamp DESC -- rank by latest
        ) AS _peerdb_rank
    FROM
        peerdb_temp._peerdb_raw_my_mirror -- contains all change-data of the mirror
    WHERE
        _peerdb_batch_id = $ 1
        AND _peerdb_destination_table_name = $ 2
)
```

2）接着，我们发出一条 `MERGE` 命令，把每条变更数据推入最终表。

```sql
MERGE INTO "public"."my_table" dst USING (
    SELECT
        (_peerdb_data ->> 'id') AS "id",
        (_peerdb_data ->> 'blob') AS "blob",
        (_peerdb_data ->> 'status') AS "status",
        _peerdb_record_type,
        _peerdb_unchanged_toast_columns
    FROM
        src_rank
    WHERE
        _peerdb_rank = 1
) src ON src."id" = dst."id"
```

3）首先，我们必须处理 insert，这很直接。

```sql
   WHEN NOT MATCHED THEN -- row is not on target, so it is an INSERT
        INSERT
            ("id", "blob", "status", "_peerdb_synced_at")
        VALUES
            (
                src."id",
                src."blob",
                src."status",
                CURRENT_TIMESTAMP
            )
```

4）现在进入 update 情况下的冲突处理策略。在 update 记录中，`_peerdb_unchanged_toast_columns` 是一个逗号分隔的列名列表，列出值未变更的列。如果没有任何这样的值，它会是一个空字符串，像这样。

```sql
   WHEN MATCHED -- row exists on target
    AND src._peerdb_record_type != 2  -- this means it isn't a delete, so it's an update
    AND _peerdb_unchanged_toast_columns = '' -- no unchanged toast columns, update everything
    THEN
        UPDATE
        SET
            "id" = src."id",
            "blob" = src."blob",
            "status" = src."status",
            "_peerdb_synced_at" = CURRENT_TIMESTAMP
```

5）但在上面这种情况下，`blob` 在这次 update 中并未变更。那就要这样处理：

```sql
   WHEN MATCHED -- row exists on target
    AND src._peerdb_record_type != 2 -- this means it isn't a delete, so it's an update
    AND _peerdb_unchanged_toast_columns = 'blob' -- unchanged toast column ! we cannot update this guy, because it would wipe out its value to empty string sent by PG
 THEN
        UPDATE
        SET -- blob not updated here
            "id" = src."id",
            "status" = src."status",
            "_peerdb_synced_at" = CURRENT_TIMESTAMP
            WHEN MATCHED
            AND src._peerdb_record_type = 2 THEN DELETE
```

## 展望与上手

在 ClickHouse，我们正积极让 Postgres 迁移变成一次点击的体验。这里是朝这个方向迈出的第一步。近期还会有更多更新，敬请关注！

[PeerDB](https://github.com/PeerDB-io/peerdb) 只需一条命令就能装好。你可以去我们在 GitHub 上的开源仓库[开始使用](https://github.com/PeerDB-io/peerdb?tab=readme-ov-file#get-started)。准备好之后，按照我们的[文档指南](https://docs.peerdb.io/mirror/cdc-pg-pg)，点几下就能创建一个 Postgres 到 Postgres（由 ClickHouse 承载）的 mirror。

与此同时，如果你想亲自体验，可以注册 Postgres managed by ClickHouse 的[私有预览](https://clickhouse.com/cloud/postgres)，借助我们的[快速上手](https://clickhouse.com/docs/cloud/managed-postgres/quickstart)在几分钟内启动一套高速 OLTP 技术栈。

---

## 试用 Postgres managed by ClickHouse

ClickHouse + Postgres 已成为可扩展应用的统一数据栈。Managed Postgres 现已在 ClickHouse Cloud 中可用，这套技术栈是第一天就该做的决定。

[获取访问权限](https://clickhouse.com/cloud/postgres?loc=blog-cta-70-try-postgres-managed-by-clickhouse-get-access&utm_blogctaid=70)

---

## 总结

- **初始加载才是瓶颈，不是 CDC。** CDC 只负责在 cutover 前追平增量，时间线的大头永远是把历史数据搬过去；优化要投在初始加载上。
- **单表并行是 PeerDB 的核心差异点。** pg_dump/pg_restore 和原生逻辑复制都对单表只能单线程，这是 17 小时 vs 1 小时 49 分的根因；多张小表的 schema 反而没这么依赖这一点。
- **并行度有物理上限。** 1TB 场景下 8 线程最快，16 线程因撞上源库网络带宽反而变慢；10GB 场景则随线程数单调变快。调参前先测网络吞吐平台期。
- **二进制 COPY 换来的是保真，不只是速度。** 文本格式会在解析环节丢失精度、丢失 `NaN`/`INF`、给 `timestamptz` 带入时区差异；二进制格式让目标表类型与源端逐列一致。
- **TOAST 列是逻辑解码最经典的坑。** 默认 `pgoutput` 会把未变更的 TOAST 列发成 `NULL`，粗暴的 UPDATE 会把目标端大字段冲成空；PeerDB 用「批内缓存回填 + `MERGE` 保留旧值」绕开了 `REPLICA IDENTITY FULL` 对源库的侵入。
- **复制槽要保活、要告警。** 复制槽滞后不仅影响同步延迟，还会撑大源库存储，且只能靠 drop 槽全量重同步恢复——所以单连接复用、心跳与延迟告警都是必需项，不是加分项。
