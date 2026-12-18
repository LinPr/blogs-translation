# 用 PostgreSQL 与 ClickHouse 构建变更数据捕获（CDC）管道（第二部分）

> 原文标题：Change Data Capture (CDC) with PostgreSQL and ClickHouse - Part 2
> 原文链接：https://clickhouse.com/blog/clickhouse-postgresql-change-data-capture-cdc-part-2
> 发布日期：2023-06-15
> 原文作者：Dale McDiarmid

---

## 核心要点

- 这套管道的分工是：Debezium 从 Postgres 的 WAL 里读出变更，Kafka 做缓冲，ClickHouse Kafka Connect sink 写入，再用一张物化视图把 Debezium 的嵌套 JSON 摊平成目标表的列。
- 目标表用 `ReplacingMergeTree(version, deleted)`：`version` 取 Debezium 的 `source.lsn`，`deleted` 标记删除，查询时靠 `FINAL` 去重，不需要在写入路径上做状态管理。
- 示例数据集是 2773 万行的英国房价数据，用 `INSERT INTO SELECT` + `postgresql()` 表函数做初始装载，80 秒灌完（约 34 万行/秒）。
- 要支持删除，Postgres 侧必须设 `REPLICA IDENTITY FULL`，否则 Debezium 的 DELETE 事件里没有旧值，目标表无法定位要删哪一行。
- 顺序性由三段保证：Debezium 单分区（或按主键哈希分区）、Kafka Connect 一个分区只分配给一个 task、sink 按 topic+partition 分批并在确认后才消费下一批。
- 五个已知限制：不支持 Postgres 主键变更、不支持 DDL、复制槽只能挂在主库上、Debezium 连接器只能单 task、连接器按表单实例化。

## 导读

上一篇讲了 CDC 的原理，这一篇全是实操：怎么建表、怎么配 Debezium、怎么配 Kafka Connect sink、怎么验证结果一致。作者用一个 2773 万行的公开英国房价数据集，在 Postgres 上跑随机的插入/更新/删除，然后对比两边库的行数、价格总和和房型分布是否完全相等。文中给出了完整的 DDL、物化视图定义、连接器参数清单，以及每一处「为什么这么配」的解释。读完你能照着搭一条近实时的 Postgres→ClickHouse 复制链路，也知道它在哪些边界上会失效。

> **Note**：本文中的许多方法今天仍然有效，但内容来自 2023 年。关于从 Postgres 迁移数据到 ClickHouse 的最新指引，我们建议查阅更新的资料——主要是了解 ClickPipes 这一 ClickHouse Cloud 的托管数据摄取管道，现在已经支持[通过 CDC 从 Postgres 摄取数据](https://clickhouse.com/docs/integrations/clickpipes/postgres)到 ClickHouse。

---

## 引言

延续[我们关于为 PostgreSQL 到 ClickHouse 构建变更数据捕获（CDC）管道](https://clickhouse.com/blog/clickhouse-postgresql-change-data-capture-cdc-part-1)的系列，本篇聚焦于搭建一条可用管道所需的步骤与配置。为此我们使用一份同时装载进 Postgres 和 ClickHouse 的示例数据集。把 Postgres 视作事实来源，对它施加插入、更新、删除的混合负载。用一条由 Debezium、ClickHouse Kafka Connect 和物化视图构成的 CDC 管道，我们可以在 ClickHouse 的一张表上以近实时的方式反映这些变更。

示例中我们使用 ClickHouse Cloud 集群上的一个开发实例，以及一个 AWS Aurora 的 Postgres 实例。不过这些示例在同等规格的自管集群上也应可以复现。或者，[现在就开通你的 ClickHouse Cloud](https://clickhouse.cloud/signUp) 集群，拿到 300 美元额度。基础设施的事交给我们，你只管查数据。

## 示例数据集

示例数据集我们选用广受欢迎的[英国房产成交价数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)。它规模适中（2800 万行），schema 也容易理解。每行代表过去 20 年英国的一笔房屋交易，字段包括价格、日期和位置。字段的完整说明见[此处](https://www.gov.uk/guidance/about-the-price-paid-data#explanations-of-column-headers-in-the-ppd)。我们会把这份数据集装载进 Postgres 和 ClickHouse，然后对前者施加随机的插入、更新和删除。这些变更应被 Debezium 捕获，并用于近实时地更新 ClickHouse。

### Postgres 的 schema 与数据装载

Postgres 的 schema 如下。注意这里用 serial 类型的 `id` 字段作为主键。主键并非强制，但若没有主键，Debezium 需要[额外的 Postgres 配置](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-replica-identity)才能工作。

```sql
CREATE TABLE uk_price_paid                                                                                                                                                               (
   id serial,
   price INTEGER,
   date Date,
   postcode1 varchar(8),
   postcode2 varchar(3),
   type varchar(13),
   is_new SMALLINT,
   duration varchar(9),
   addr1 varchar(100),
   addr2 varchar(100),
   street varchar(60),
   locality varchar(35),
   town varchar(35),
   district varchar(40),
   county varchar(35),
   primary key(id)
);
```

我们把这份数据集以 Postgres 兼容的 SQL 形式分发，可直接插入，[在此下载](https://datasets-documentation.s3.eu-west-3.amazonaws.com/uk-house-prices/postgres/uk_prices.sql.tar.gz)。装载数据只需要几条简单命令，前提是 [psql 客户端](https://www.postgresql.org/docs/current/app-psql.html)已经配置好[环境变量](https://www.postgresql.org/docs/current/app-psql.html)：

```sql
wget
https://datasets-documentation.s3.eu-west-3.amazonaws.com/uk-house-prices/postgres/uk_prices.sql.tar.gz
tar -xzvf uk_prices.sql.tar.gz
psql < uk_prices.sql

INSERT 0 10000
INSERT 0 10000
INSERT 0 10000
…

postgres=> SELECT count(*) FROM uk_price_paid;
  count
----------
 27734966
(1 row)
```

注意：我们使用的是 AWS Aurora 上的 Postgres 14.7，八核。装载这批数据大约耗时 10 分钟。

### ClickHouse 的 schema

下面给出的是[我们文档](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)中 schema 的修改版，使用了 ReplacingMergeTree。

```sql
CREATE TABLE default.uk_price_paid
(
	`id` UInt64,
	`price` UInt32,
	`date` Date,
	`postcode1` LowCardinality(String),
	`postcode2` LowCardinality(String),
	`type` Enum8('other' = 0, 'terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4),
	`is_new` UInt8,
	`duration` Enum8('unknown' = 0, 'freehold' = 1, 'leasehold' = 2),
	`addr1` String,
	`addr2` String,
	`street` LowCardinality(String),
	`locality` LowCardinality(String),
	`town` LowCardinality(String),
	`district` LowCardinality(String),
	`county` LowCardinality(String),
	`version` UInt64,
	`deleted` UInt8
)
ENGINE = ReplacingMergeTree(version, deleted)
PRIMARY KEY (postcode1, postcode2, addr1, addr2)
ORDER BY (postcode1, postcode2, addr1, addr2, id)
```

上面我们把原 schema 迁移成 ClickHouse 类型以做优化，不过原始的 Postgres schema 也能被 ClickHouse 自动解释（`serial` 类型除外）。例如下面这段 DDL 可以用 Postgres 类型建表——这些类型会被自动转换成 ClickHouse 类型，如所示。注意我们丢掉了主键，并手工把 `serial` 类型的 `id` 列转成 UInt64。

```sql
CREATE TABLE default.uk_price_paid
(
    `id` UInt64,
    `price` INTEGER,
    `date` Date,
    `postcode1` varchar(8),
    `postcode2` varchar(3),
    `type` varchar(13),
    `is_new` SMALLINT,
    `duration` varchar(9),
    `addr1` varchar(100),
    `addr2` varchar(100),
    `street` varchar(60),
    `locality` varchar(35),
    `town` varchar(35),
    `district` varchar(40),
    `county` varchar(35),
    `version` UInt64,
    `deleted` UInt8
)
ENGINE = ReplacingMergeTree(version, deleted)
PRIMARY KEY (postcode1, postcode2, addr1, addr2)
ORDER BY (postcode1, postcode2, addr1, addr2, id)

SHOW CREATE TABLE default.uk_price_paid

CREATE TABLE default.uk_price_paid
(
    `id` UInt64,
    `price` Int32,
    `date` Date,
    `postcode1` String,
    `postcode2` String,
    `type` String,
    `is_new` Int16,
    `duration` String,
    `addr1` String,
    `addr2` String,
    `street` String,
    `locality` String,
    `town` String,
    `district` String,
    `county` String,
    `version` UInt64,
    `deleted` UInt8
)
ENGINE = ReplicatedReplacingMergeTree('/clickhouse/tables/{uuid}/{shard}', '{replica}', version, deleted)
PRIMARY KEY (postcode1, postcode2, addr1, addr2)
ORDER BY (postcode1, postcode2, addr1, addr2, id)
SETTINGS index_granularity = 8192
```

结合我们上一篇博客中探讨的 ReplacingMergeTree 引擎相关概念，这里有几点重要说明：

* 我们在表定义中使用了 version 和 deleted 两列。这两列都是可选的。例如，如果你不需要支持删除，直接在 schema 和引擎定义里省掉这个列即可。
* 我们为 `ORDER BY` 子句选定的列是按查询访问模式优化的。注意 `id` 列放在最后，因为我们不指望它参与分析查询，但仍需要它提供的唯一性属性——尤其是我们的地址只到街道级别。
* 我们用 `PRIMARY KEY` 子句单独指定主索引，其中省略了 `id` 列，以节省内存，同时对日常查询没有影响。

## 配置 CDC 管道

### 架构概览

我们在[上一篇博客](https://clickhouse.com/blog/clickhouse-postgresql-change-data-capture-cdc-part-1)中给出的端到端架构如下图所示。

![Final CDC schema.png](https://clickhouse.com/uploads/Final_CDC_schema_021b49888b.png)

![CDC 管道各环节：Postgres 的 WAL 经 Debezium 逻辑解码成带 before/after 的 JSON 事件，Kafka 保证同一行的变更落同一分区，Kafka Connect sink 按分区成批写入，物化视图再把嵌套 JSON 摊平成 ReplacingMergeTree 的一行。](/images/posts/clickhouse/blog-0302-clickhouse-postgresql-change-data-capture-cdc-part-2/01-flow.svg)

这一架构假定用户已有 Kafka 实例并启用了 [Kafka Connect 框架](https://docs.confluent.io/platform/current/connect/index.html)。示例中我们假定用户使用 Confluent Cloud 托管 Kafka，它会为事件自动创建合适的 topic。不过自管理的 Kafka 安装同样受支持。所提出的 schema 适用于任何写入 Debezium 生成事件的摄取管道。Debezium 的安装说明以及 topic 配置的注意事项见[此处](https://debezium.io/documentation/reference/stable/install.html)。

如上一篇所述，用户应确保每一条 Postgres 行的变更事件是有序投递的（如果要让删除事件生效）。这可以通过单分区（Debezium source 的默认值）来保证；当吞吐需求要求多于一个分区时，也可以用[基于哈希的分区](https://debezium.io/documentation/reference/stable/transformations/partition-routing.html)来保证。后一种情况应属罕见，其做法是对主键做哈希，确保某条 Postgres 行的所有变更事件都发往同一分区。

Kafka 的[日志压缩](https://kafka.apache.org/documentation/#compaction)可用于只保留某行的最后一个事件，从而把 Kafka 的存储占用降到最低。但这[要求](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-delete-events)在 Debezium 中把删除时产生的 tombstone 事件也一并保留，不能省略。为简化管道，我们把这些禁用了。如果用户需要这项高级能力，应在 [Kafka Sink](#configure-kafka-connect-sink) 中丢弃它们。

### 配置 PostgreSQL

PostgreSQL 连接器既可用于单机 PostgreSQL 服务器，也可用于 PostgreSQL 服务器集群，但只支持主库——Debezium 连接器无法连接副本实例。

请注意 Debezium 文档中的[以下内容](https://debezium.io/documentation/reference/stable/connectors/postgresql.html)：

> "如果主库故障或被降级，连接器会停止。主库恢复之后，你可以重启连接器。如果另一台 PostgreSQL 服务器被提升为主库，请在重启连接器之前调整连接器配置。"

请确保 Postgres 实例已做相应配置：

- 自管理环境的配置细节见[此处](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-server-configuration)。

- 云上环境（例如 Amazon RDS）见[此处](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-in-the-cloud)。

如上一篇所述，我们假定使用输出插件 `pgoutput` 把数据从 WAL 的内部表示转换成 Debezium 可消费的格式。因此下面的示例使用逻辑复制流模式 `pgoutput`。该插件内建于 PostgreSQL 10+。更早版本的用户可以研究使用 [decoderbufs](https://github.com/debezium/postgres-decoderbufs) 插件（由 Debezium 社区维护）或 [wal2json](https://github.com/eulerto/wal2json/blob/master/README.md)。这些配置我们未做测试。

我们建议用户阅读以下关于用户安全与配置的小节：

- [设置基础权限](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-permissions)——下面示例中我们使用 `postgres` 超级用户。生产部署中不建议这样做。

- [创建 Publication 的权限](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-replication-user-privileges)——Debezium 从为表创建的 publication 中流式读取 PostgreSQL 源表的变更事件。Publication 包含由一张或多张表产生的、经过过滤的一组变更事件。每个 publication 里的数据按 publication 的规格过滤。我们假定 Debezium 拥有足够权限创建这些 publication。默认情况下 `postgres` 超级用户具备该权限。不过在生产的用例中，我们建议用户自行创建这些 publication，或[最小化](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-replication-user-privileges)分配给用于创建它们的 Debezium 用户的权限。

- 允许与 Debezium 连接器主机进行复制的[权限](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-host-replication-permissions)

#### 配置 Replica Identity

Debezium 发出的消息内容取决于你如何配置源表的 `REPLICA IDENTITY`。`REPLICA IDENTITY` 是 PostgreSQL 特有的表级设置，决定逻辑解码插件在 UPDATE 和 DELETE 事件中能拿到多少信息。更具体地说，该设置控制每次 UPDATE 或 DELETE 事件发生时，表中涉及列的前值（如果有）是否可用、可用到什么程度。

尽管支持四种取值，我们建议按是否需要支持删除来选择：

* `DEFAULT`——默认行为是：若表有主键，则 update 和 delete 事件包含该表主键列的前值。对 UPDATE 事件，只有值发生改变的主键列会出现。若表没有主键，连接器不会为该表发出 UPDATE 或 DELETE 事件。仅在以下情况使用该值：
    * 你的 ClickHouse `ORDER BY` 子句只包含 Postgres 主键列。这不太可能，因为用户通常会在 `ORDER BY` 中加列来优化聚合查询，而那些列在 Postgres 里往往不是主键。
    * 你不需要支持删除。注意：下面的配置不需要更新的旧列值。删除才需要它们，因为新状态是 null。
* `FULL`——对 update 和 delete 操作发出的事件包含表中所有列的前值。如果需要支持删除操作，就必须用这个值。

用 `ALTER` 命令设置该项。

```sql
ALTER TABLE uk_price_paid REPLICA IDENTITY FULL;
```

本篇余下部分假定用户需要支持删除。若在不需要删除支持时步骤有所不同，我们会给出替代配置的参考。

### 准备 ClickHouse

#### 初始数据装载

在处理变更事件流之前，我们需要预装载 ClickHouse 表，确保它与 Postgres 一致。这有几种做法，包括但不限于：

* 使用 [postgres 表函数](https://clickhouse.com/docs/en/sql-reference/table-functions/postgresql)，通过 `INSERT INTO SELECT` 直接从 Postgres 实例装载数据集。这是又快又简单的装载方式，但要求我们暂停 Postgres 实例上的变更。生产场景中未必可行。
* 使用提供的 Postgres 导出文件。可以把它转换成 ClickHouse [支持的格式](https://clickhouse.com/docs/en/sql-reference/formats)再装载。对大多数大数据集来说这不现实。
* 配置 Debezium 在首次启动时执行一致性快照。快照完成后，它从快照时刻的确切位置继续流式读取变更。这样连接器启动时就拥有全部数据的一致视图，快照期间发生的变更也不会被遗漏。这一完整过程的细节见[此处](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-snapshots)。该过程的结果是一串 read 事件流，形式与插入行时发出的事件类似。虽然它们也能被下面的物化视图管道处理，但这个过程在吞吐上往往不够理想。

为了速度与简洁，我们采用上面第一种做法。注意我们的 `INSERT INTO SELECT` 语句把 version 和 deleted 两列分别设为 1 和 0。

```sql
INSERT INTO uk_price_paid SELECT
	id,
	price,
	date,
	postcode1,
	postcode2,
	type,
	is_new,
	duration,
	addr1,
	addr2,
	street,
	locality,
	town,
	district,
	county,
	1 AS version,
	0 AS deleted
FROM postgresql('<host>', '<database>', '<table>', '<user>', '<password>')

0 rows in set. Elapsed: 80.885 sec. Processed 27.73 million rows, 5.63 GB (342.89 thousand rows/s., 69.60 MB/s.)
```

未经任何调优，我们就用 80 秒装载完了全部 2800 万行。

#### 物化视图

Debezium 使用嵌套 JSON 格式发送消息。若配置得当（见下文），并把 `REPLICA IDENTITY` 设为 `FULL`，变更事件会以嵌套 JSON 形式包含该行各列变更前与变更后的值。这些消息的完整示例见[此处](https://github.com/ClickHouse/examples/tree/main/blog-examples/postgresql-cdc/messages)，其中也包括不需要删除支持、`REPLICA IDENTITY` 设为 `DEFAULT` 时的示例。

作为示例，下面展示一条 update 消息（`REPLICA IDENTITY=Full`）。

```json
{
  "before": {
	"id": 50658675,
	"price": 227500,
	"date": 11905,
	"postcode1": "SP2",
	"postcode2": "7EN",
	"type": "detached",
	"is_new": 0,
	"duration": "freehold",
	"addr1": "31",
	"addr2": "",
	"street": "CHRISTIE MILLER ROAD",
	"locality": "SALISBURY",
	"town": "SALISBURY",
	"district": "SALISBURY",
	"county": "WILTSHIRE"
  },
  "after": {
	"id": 50658675,
	"price": 227500,
	"date": 11905,
	"postcode1": "SP2",
	"postcode2": "7EN",
	"type": "terraced",
	"is_new": 0,
	"duration": "freehold",
	"addr1": "31",
	"addr2": "",
	"street": "CHRISTIE MILLER ROAD",
	"locality": "SALISBURY",
	"town": "SALISBURY",
	"district": "SALISBURY",
	"county": "WILTSHIRE"
  },
  "source": {
	"version": "1.9.6.Final",
	"connector": "postgresql",
	"name": "postgres_server",
	"ts_ms": 1685378780355,
	"snapshot": "false",
	"db": "postgres",
	"sequence": "[\"247833040488\",\"247833042536\"]",
	"schema": "public",
	"table": "uk_price_paid",
	"txId": 106940,
	"lsn": 247833042536,
	"xmin": null
  },
  "op": "u",
  "ts_ms": 1685378780514,
  "transaction": null
}
```

这里的 `op` 字段表示操作类型，取值 `u`、`d`、`c` 分别表示 update、delete 和 create（插入）。`source.lsn` 字段提供我们的 version 值。对删除事件，`after` 中的各字段为 null。反之，对插入事件，`before` 中的字段为 null。

这一消息格式与我们在 ClickHouse 中的目标表 `uk_price_paid` 并不兼容。我们可以在插入时用物化视图转换这些消息。如下所示：

```sql
CREATE MATERIALIZED VIEW uk_price_paid_mv TO uk_price_paid
(
   `id` Nullable(UInt64),
   `price` Nullable(UInt32),
   `date` Nullable(Date),
   `postcode1` Nullable(String),
   `postcode2` Nullable(String),
   `type` Nullable(Enum8('other'=0, 'terraced'=1, 'semi-detached'=2, 'detached'=3, 'flat'=4)),
   `is_new` Nullable(UInt8),
   `duration` Nullable(Enum8('unknown'=0, 'freehold'=1, 'leasehold'=2)),
   `addr1` Nullable(String),
   `addr2` Nullable(String),
   `street` Nullable(String),
   `locality` Nullable(String),
   `town` Nullable(String),
   `district` Nullable(String),
   `county` Nullable(String),
   `version` UInt64,
   `deleted` UInt8
) AS
SELECT
   if(op = 'd', before.id, after.id) AS id,
   if(op = 'd', before.price, after.price) AS price,
   if(op = 'd', toDate(before.date), toDate(after.date)) AS date,
   if(op = 'd', before.postcode1, after.postcode1) AS postcode1,
   if(op = 'd', before.postcode2, after.postcode2) AS postcode2,
   if(op = 'd', before.type, after.type) AS type,
   if(op = 'd', before.is_new, after.is_new) AS is_new,
   if(op = 'd', before.duration, after.duration) AS duration,
   if(op = 'd', before.addr1, after.addr1) AS addr1,
   if(op = 'd', before.addr2, after.addr2) AS addr2,
   if(op = 'd', before.street, after.street) AS street,
   if(op = 'd', before.locality, after.locality) AS locality,
   if(op = 'd', before.town, after.town) AS town,
   if(op = 'd', before.district, after.district) AS district,
   if(op = 'd', before.county, after.county) AS county,
   if(op = 'd', source.lsn, source.lsn) AS version,
   if(op = 'd', 1, 0) AS deleted
FROM default.uk_price_paid_changes
WHERE (op = 'c') OR (op = 'r') OR (op = 'u') OR (op = 'd')
```

注意这里我们的物化视图根据操作类型为每一列选取合适的值。`version` 取自 `source.lsn` 列，`deleted` 列在 `op` 为 `d` 时置 1，否则置 0。`op = r` 的取值让我们在需要时也能支持快照事件。若不需要删除支持，这个物化视图[可以简化](https://github.com/ClickHouse/examples/blob/main/blog-examples/postgresql-cdc/views/create_update.sql)。

熟悉 ClickHouse 的读者会发现，这个视图把行插入到 `uk_price_paid`，并从 `uk_price_paid_changes` 表选取行。后一张表将接收来自 Kafka sink 的行插入。该表的 schema 必须与前面展示的 Debezium 消息对齐。该表的 schema 如下：

```sql
CREATE TABLE uk_price_paid_changes
(
	`before.id` Nullable(UInt64),
	`before.price` Nullable(UInt32),
	`before.date` Nullable(UInt32),
	`before.postcode1` Nullable(String),
	`before.postcode2` Nullable(String),
	`before.type` Nullable(Enum8('other'=0,'terraced'=1,'semi-detached'=2,'detached'=3,'flat'=4)),
	`before.is_new` Nullable(UInt8),
	`before.duration` Nullable(Enum8('unknown' = 0, 'freehold' = 1, 'leasehold' = 2)),
	`before.addr1` Nullable(String),
	`before.addr2` Nullable(String),
	`before.street` Nullable(String),
	`before.locality` Nullable(String),
	`before.town` Nullable(String),
	`before.district` Nullable(String),
	`before.county` Nullable(String),
	`after.id` Nullable(UInt64),
	`after.price` Nullable(UInt32),
	`after.date` Nullable(UInt32),
	`after.postcode1` Nullable(String),
	`after.postcode2` Nullable(String),
	`after.type` Nullable(Enum8('other'=0,'terraced'=1,'semi-detached'=2,'detached'=3,'flat'=4)),
	`after.is_new` Nullable(UInt8),
	`after.duration` Nullable(Enum8('unknown' = 0, 'freehold' = 1, 'leasehold' = 2)),
	`after.addr1` Nullable(String),
	`after.addr2` Nullable(String),
	`after.street` Nullable(String),
	`after.locality` Nullable(String),
	`after.town` Nullable(String),
	`after.district` Nullable(String),
	`after.county` Nullable(String),
	`op` LowCardinality(String),
	`ts_ms` UInt64,
	`source.sequence` String,
	`source.lsn` UInt64
)
ENGINE = MergeTree
ORDER BY tuple()
```

为了调试方便，这张表我们用了 `MergeTree` 引擎。生产场景中可以改成 [Null](https://clickhouse.com/docs/en/engines/table-engines/special/null) 引擎——此时变更不会被持久化，但转换后的行仍会发往目标表 `uk_price_paid`。若不需要删除支持、且 `REPLICA IDENTITY` 设为 `DEFAULT`，可以使用[一张更简单的表](https://github.com/ClickHouse/examples/blob/main/blog-examples/postgresql-cdc/schemas/uk_price_paid_changes_no_delete.sql)。

细心的读者会注意到，我们的 schema 把 Debezium 发来的嵌套消息摊平了。这件事我们在 Debezium 连接器里做。从 schema 角度看这样更简单，也便于我们把各列声明为 `Nullable`。涉及 `Tuple` 的替代方案更复杂。

> 💡 **译注**：这里为什么要在连接器侧摊平、而不是用 `Tuple`？因为 `Nullable` 只作用于顶层列，嵌套在 `Tuple` 里的字段无法逐字段判断 null，而 Debezium 的删除事件恰恰是「`after` 全是 null」这种形态。摊平成 `after.price`、`after.date` 这样的独立列之后，物化视图里的 `if(op = 'd', before.x, after.x)` 才能在类型层面成立——取 null 的那一侧才不会整行报错。代价是字段一多，列数就翻倍，schema 也变得冗长。

### 配置 Debezium

在 Kafka Connect 框架中部署该连接器需要以下设置。注意我们假定消息以[不带 schema 的 JSON](https://docs.confluent.io/platform/current/connect/userguide.html#json-without-sr) 形式发送：

* `value.converter`——`org.apache.kafka.connect.json.JsonConverter`
* `key.converter`——`org.apache.kafka.connect.storage.StringConverter`
* `key.converter.schemas.enable`——`false`
* `value.converter.schemas.enable`——`false`
* `decimal.format`——控制该转换器序列化 decimal 时使用哪种格式。该值不区分大小写，可以是 `BASE64`（默认）或 `NUMERIC`。这里应设为 `BASE64`。Decimal 处理的更多细节见[此处](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-decimal-types)。

该管道所需的完整配置项清单（例如数据库连接信息）可在[此处](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-connector-properties)找到。下面我们重点列出对消息格式影响最大的几项。**重要**：我们把连接器配置成按表级别跟踪变更：

* [plugin.name](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-property-plugin-name)——安装在 PostgreSQL 服务器上的 PostgreSQL 逻辑解码插件的名称。我们推荐 `pgoutput`。
* [slot.name](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-property-slot-name)——逻辑解码槽名称。它在同一数据库和 schema 内必须唯一。如果只复制一张表，用 `debezium`。
* [publication.name](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-property-publication-name)——使用 `pgoutput` 时为流式传输变更而创建的 PostgreSQL publication 的名称。如果你已把 Postgres 用户配置了[足够权限](https://clickhouse.com/blog/clickhouse-postgresql-change-data-capture-cdc-part-2#configuring-postgresql)，它会在启动时创建。也可以预先创建。可使用默认的 `dbz_publication`。
* [table.include.list](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-property-table-include-list)——可选的、逗号分隔的正则列表，匹配你想捕获其变更的表的全限定标识符。确保格式为 `<schema_name>.<table_name>`。示例中我们使用 `public.uk_price_paid`。**该参数只能指定一张表。**
* [tombstones.on.delete](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-property-tombstones-on-delete)——控制删除事件之后是否跟随一个 tombstone 事件。设为 `false`。如果你有意使用[日志压缩](https://kafka.apache.org/documentation/#compaction)，可以设为 `true`——但那要求你在 ClickHouse Sink 里丢弃这些 tombstone。
* [publication.autocreate.mode](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-publication-autocreate-mode)——设为 `filtered`。这会让 publication 只为 `table.include.list` 属性中的那批表创建。更多细节见[此处](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-publication-autocreate-mode)。
* [snapshot.mode](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-property-snapshot-mode)——快照模式我们采用 `never`，因为初始数据我们已经用 `postgres` 函数装载了。如果无法暂停 Postgres 实例上的变更，用户可以使用 `initial` 模式。
* [decimal.handling.mode](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-decimal-types)——指定连接器应如何处理 `DECIMAL` 和 `NUMERIC` 列的值。默认值 `precise` 会以二进制形式（即 `java.math.BigDecimal`）编码。结合上面的 `decimal.format` 设置，这会让它们在 JSON 中输出为数值。用户可按所需精度自行调整。

以下设置会影响 Postgres 中的变更与它们到达 ClickHouse 的时间之间的延迟。请结合所需的 SLA 以及向 ClickHouse 高效攒批来考虑这些值——见[其他注意事项](#other-considerations)。

* [max.batch.size](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-property-max-batch-size)——每批事件的最大规模。
* [max.queue.size](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-property-max-queue-size)——在把事件发往 Kafka 之前的队列长度。它提供了背压。该值应大于批大小。
* [poll.interval.ms](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-property-max-queue-size)——正整数，指定连接器在开始处理一批事件之前等待新变更事件出现的毫秒数。默认 500 毫秒。

使用 Confluent Kafka 或 Confluent Cloud 部署的用户可参考 Confluent 的[额外文档](https://docs.confluent.io/kafka-connectors/debezium-postgres-source/current/postgres_source_connector_config.html#auto-topic-creation)。Debezium 连接器可以在 Confluent Cloud 中配置，如下所示。该连接器会在收到消息时自动创建 Kafka topic。

![debezium_configuration_cdc.gif](https://clickhouse.com/uploads/debezium_configuration_cdc_5e41f3dd3a.gif)

注意上面我们把 `after.state.only` 属性设为 `false`。该设置似乎是 Confluent Cloud 特有的，必须设为 `false`，才能确保行的旧值以及 LSN 号都被提供。

我们还使用了 Kafka Connect 的 SMT 能力来[摊平消息](https://kafka.apache.org/documentation/#org.apache.kafka.connect.transforms.Flatten)，并把 Kafka topic 设为 `uk_price_paid_changes`。在自管理环境中这可以通过配置实现。更多细节见[[1][2]](https://debezium.io/documentation/reference/stable/transformations/topic-routing.html#_example)。

上例中我们假定目标 topic 只有一个分区——它由 Debezium 自动创建。如前所述，多分区必须使用[基于哈希的路由](https://debezium.io/documentation/reference/stable/transformations/partition-routing.html)，以确保同一 Postgres 行的事件投递到同一分区，从而保证下游的顺序性。这超出了本篇博客的范围，需要进一步测试。

上述配置对应的 JSON 见[此处](https://github.com/ClickHouse/examples/tree/main/blog-examples/postgresql-cdc/connectors)，可配合官方文档的[步骤](https://docs.confluent.io/cloud/current/connectors/cc-postgresql-cdc-source-debezium.html)使用。自管理的安装说明见[此处](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-deployment)。

### 配置 Kafka Connect sink

我们可以使用 [ClickHouse Kafka Connect](https://github.com/ClickHouse/clickhouse-kafka-connect) sink 从 Kafka 读取变更事件消息并发送给 ClickHouse。这假定用户已运行 Kafka Connect 框架。有[多种 Kafka Connect Sink](https://clickhouse.com/docs/en/integrations/kafka#choosing-an-option) 可与 ClickHouse 搭配，包括 [Confluent HTTP Connector](https://clickhouse.com/docs/en/integrations/kafka#confluent-http-sink-connector)。不过我们的用例选择使用官方的 [ClickHouse Kafka Connect Sink](https://clickhouse.com/blog/kafka-connect-connector-clickhouse-with-exactly-once)。ReplacingMergeTree 的属性只要求 at-least-once 语义，而这个 sink 提供[exactly-once 语义](https://github.com/ClickHouse/clickhouse-kafka-connect/blob/main/docs/DESIGN.md)，并且现在可以通过 Confluent Cloud 的 [Custom Connectors](https://docs.confluent.io/cloud/current/connectors/bring-your-connector/overview.html) 服务部署。

重要的是，Kafka Connect sink 保证消息按分区有序投递。这由以下两点保证：

* Kafka Connect 框架对任一给定分区只[分配一个 task](https://kafka.apache.org/20/javadoc/org/apache/kafka/connect/sink/SinkTask.html)——尽管一个 task 可能同时消费多个分区。
* 插入时，ClickHouse Kafka Connect sink 先按 topic 和分区对行分组再插入。一批插入被确认之后，才会消费下一批。

这样一来，topic 的分区数可以横向扩展，同时仍满足我们对「某条特定 Postgres 行的变更需有序投递」的要求——前提是我们能保证该行的任何事件都是通过 Debezium 连接器的[哈希](https://debezium.io/documentation/reference/stable/transformations/partition-routing.html)发往同一分区的。

下面展示在 Confluent Cloud 中配置 ClickHouse Kafka Connect Sink 的过程。注意我们先把连接器包上传以使其可用。该包可从[此处](https://github.com/ClickHouse/clickhouse-kafka-connect/releases)下载。我们假定用户已配置 Debezium 连接器把数据发往 topic `uk_price_paid_changes`。

![kafka_connect_config.gif](https://clickhouse.com/uploads/kafka_connect_config_e59fefc4c4.gif)

上述配置的 JSON 表示见[此处](https://github.com/ClickHouse/examples/blob/main/blog-examples/postgresql-cdc/connectors/kafka_connect.json)。

除了基于 Kafka Connect 的方案，也有替代做法，例如用户可以使用 [Vector](https://clickhouse.com/docs/en/integrations/kafka#using-vector-with-kafka-and-clickhouse)、[Kafka 表引擎](https://clickhouse.com/docs/en/engines/table-engines/integrations/kafka)，或 Confluent Cloud 提供的 [HTTP connector](https://clickhouse.com/docs/en/integrations/kafka#confluent-http-sink-connector)。

## 测试

为确认管道工作正常，我们提供了一个脚本，对 Postgres 表做随机变更——插入、更新、删除行。具体到更新，该脚本会修改随机行的 `type`、`price` 和 `is_new` 列。完整代码与依赖见[此处](https://github.com/ClickHouse/examples/blob/main/blog-examples/postgresql-cdc/randomize.py)。

```sql
export PGDATABASE=<database>
export PGUSER=postgres
export PGPASSWORD=<password>
export PGHOST=<host>
export PGPORT=5432
pip3 install -r requirements.txt
python randomize.py --iterations 1 --weights "0.4,0.4,0.2" --delay 0.5
```

注意 `weights` 参数与取值 `0.4,0.4,0.2` 表示创建、更新、删除的比例。`delay` 参数设置每次操作之间的时间间隔（默认 0.5 秒）。`iterations` 设置对表做变更的总次数。上例中我们修改了 1000 行。

脚本跑完后，我们可以对 Postgres 和 ClickHouse 执行以下查询来确认一致性。由于变更是随机的，下面显示的结果可能与你的值不同。但两个数据库的值应当完全相同。为简洁起见我们使用 `FINAL`。

### 行数完全相同

```sql
-- Postgres
postgres=> SELECT count(*) FROM uk_price_paid;
  count
----------
 27735027
(1 row)


-- ClickHouse
SELECT count()
FROM uk_price_paid
FINAL

┌──count()─┐
│ 27735027 │
└──────────┘
```

### 价格统计相同

```sql
-- Postgres
postgres=> SELECT sum(price) FROM uk_price_paid;
     sum
---------------
 5945061701495
(1 row)

-- ClickHouse
SELECT sum(price)
FROM uk_price_paid
FINAL

┌────sum(price)─┐
│ 5945061701495 │
└───────────────┘
```

### 房价分布相同

```sql
postgres=> SELECT type, count(*) c FROM uk_price_paid GROUP BY type;
 	type  	|	c
---------------+---------
 detached  	| 6399743
 flat      	| 4981171
 other     	|  419212
 semi-detached | 7597039
 terraced  	| 8337862
(5 rows)


-- ClickHouse
SELECT
	type,
	count() AS c
FROM uk_price_paid
FINAL
GROUP BY type

┌─type──────────┬───────c─┐
│ other     	│  419212 │
│ terraced  	│ 8337862 │
│ semi-detached │ 7597039 │
│ detached  	│ 6399743 │
│ flat      	│ 4981171 │
└───────────────┴─────────┘
```

## 其他注意事项

用 Debezium 为 ClickHouse 与 Postgres 运行 CDC 管道时，还有几点需要考虑：

* Debezium 连接器会尽可能攒批，最大到 `max.batch.size`。这些批按轮询间隔 `poll.interval.ms`（默认 500ms）形成。用户可以提高这些值来获得更大、更高效的批次，代价是端到端延迟更高。记住 ClickHouse 偏好[至少 1000 行](https://clickhouse.com/docs/en/cloud/bestpractices/bulk-inserts)的批次，以避免 [too many parts](https://clickhouse.com/docs/knowledgebase/exception-too-many-parts) 这类常见问题。对低吞吐环境（每秒不到 100 行），攒批没那么关键，因为 ClickHouse 一般能跟上合并节奏。但用户应避免「高频次 + 小批次」的插入。

    攒批也可以在 Sink 侧配置。ClickHouse Connect Sink 目前并不显式支持，但可以通过 Kafka Connect 框架配置——见 [`consumer.override.max.poll.records`](https://docs.confluent.io/platform/current/installation/configuration/consumer-configs.html#max-poll-records) 设置。另一种做法是用户可以启用 [ClickHouse 异步插入](https://clickhouse.com/docs/en/optimize/asynchronous-inserts#enabling-asynchronous-inserts)，让 ClickHouse 自己攒批。该模式下，可以以小批次把插入发给 ClickHouse，由 ClickHouse 在刷盘前攒批。注意在刷盘期间这些行不可被检索。因此这种做法**无助于**改善端到端延迟。

* 用户应留意 [WAL 磁盘占用](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-wal-disk-space)，以及 [`heartbeat.interval.ms`](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-property-heartbeat-interval-ms) 的重要性——在「监控的是变更很少的表、但它们所在数据库更新很多」的场景下尤其如此。
* 上述方案**目前不支持 Postgres 的主键变更**。要实现这一点，用户需要从 Debezium 中检出 `op=delete` 消息，这类消息既没有 `before` 也没有 `after` 字段。然后用 `id` 在 ClickHouse 中删除这些行——最好使用[轻量级删除](https://clickhouse.com/docs/en/guides/developer/lightweght-delete)。这需要自己写代码，而不是用 Kafka sink 把数据发给 ClickHouse。
* 如果表的主键发生变化，用户很可能需要新建一张 ClickHouse 表，把新列纳入 `ORDER BY` 子句。注意这也要求[对 Debezium 连接器执行相应流程](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-streaming-changes)。
* Debezium 连接器所依赖的逻辑解码不支持 DDL 变更。这意味着连接器无法把 DDL 变更事件上报给消费者。
* 逻辑解码的复制槽只在主库上受支持。当存在 PostgreSQL 服务器集群时，连接器只能运行在活跃的主库上，不能运行在热备或温备副本上。如果主库故障或被降级，连接器会停止。主库恢复之后，你可以重启连接器。如果另一台 PostgreSQL 服务器被提升为主库，请在重启连接器之前调整连接器配置。
* Kafka Sink 可以安全地扩展到更多 worker（前提是同一 Postgres 行的事件被哈希到同一分区），但 Debezium 连接器只允许[单个 task](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-property-tasks-max)。上面提出的方案是每张表一个连接器，从而可以在表级别扩展。
* 文档所述方案假定每张表一个连接器实例。我们目前不支持一个连接器监控多张表——尽管通过 topic 路由（即把消息路由到表专属的 topic）或许可以做到。该配置尚未测试。

## 结论

本篇博客中，我们探索了如何构建一条 CDC 管道，把 Postgres 的变更近实时地复制到 ClickHouse。我们讨论了 ReplacingMergeTree 为何是这个设计的根基，以及用户如何优化表设计并用 `FINAL` 运算符在查询时去重。我们不仅给出了搭建管道的步骤（包括如何配置 Debezium），还讨论了想把方案做成生产级时需要考虑的其他因素。虽然本篇的细节是 Postgres 特有的，但得益于 Debezium 与 DBMS 无关的消息格式，它们有可能适用于 Debezium 支持的所有源数据库。这留给读者作为练习去探索其他数据库，并告诉我们你的进展。

---

## 总结

- **核心结构是「摊平 + 替换」**：Debezium 把每行的变更以嵌套 JSON 送出，物化视图用 `if(op = 'd', before.x, after.x)` 把它摊平成目标表的一行，`ReplacingMergeTree(version, deleted)` 再靠 `version = source.lsn` 做后写覆盖。整条链路上没有一处需要记录「当前状态」，这是它能水平扩展的原因。
- **删除支持是有成本的**：`REPLICA IDENTITY FULL` 会让每条 UPDATE/DELETE 事件都带上全部列的旧值，WAL 体积和网络流量随之上升。如果业务上不需要删除，用 `DEFAULT` 并换一张更简单的 changes 表，能省下可观的资源。
- **顺序性靠三段拼出来**，缺一段就退化成「偶发脏读」：Debezium 侧同一主键要落同一分区、Kafka Connect 一个分区只给一个 task、sink 按 topic+partition 成批且上一批确认后才取下一批。想加分区数，就必须先在 Debezium 侧做哈希路由。
- **攒批大小直接决定延迟与稳定性**：Debezium 默认 500ms 轮询一次，ClickHouse 侧希望每批至少 1000 行。低吞吐场景（<100 行/秒）可以放宽，高频小批则是 `too many parts` 的经典诱因；异步插入能缓解写入压力，但因为刷盘期间数据不可查，反而会拉长端到端延迟。
- **能力边界要提前说清楚**：不支持 Postgres 主键变更、不支持 DDL 事件、复制槽只能挂主库、Debezium 连接器只能单 task。这四条决定了它适合「schema 稳定、单主、按表扩展」的场景，而不是当作通用的数据库同步工具。
