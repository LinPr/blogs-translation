# Streamkap：面向 ClickHouse 的开箱即用 CDC 方案

> 原文标题：Streamkap: An out-of-the-box CDC solution for ClickHouse
> 原文链接：https://clickhouse.com/blog/change-data-capture-solution-clickhouse-streamkap-cdc
> 发布日期：2024-02-21

---

## 核心要点

- Streamkap 发布了 ClickHouse connector，可从 PostgreSQL、MySQL、SQL Server、Oracle、MongoDB 把 CDC 数据流式写入 ClickHouse；底层组合 Kafka、Debezium、Flink 与生产级 pipeline。
- 现有 connector 对复杂类型支持不足：嵌套 Struct、嵌套 Array、微秒精度 Timestamp/Time、纯日期、以及被当普通字符串传输的 JSON。
- Connector 给每张表加 5 个元数据列：`_streamkap_ts_ms`、`_streamkap_deleted`、`_streamkap_partition`、`_streamkap_source_ts_ms`、`_streamkap_op`（c/u/d/r/t）。
- 两种摄入模式：**Insert（append）** 用 `MergeTree` 保留全部变更历史，**Upsert** 用 `ReplacingMergeTree` 只保留最终态——Upsert 是默认模式，查询需加 `FINAL` 才能保证读到最新版本。
- 交付语义是 **at-least-once**：append 模式需要自己在 MV 里去重；upsert 模式靠源记录主键去重，因此追求 exactly-once 只增加开销而无额外收益。
- Schema 演进自动处理三种情况：新增列自动建列、删除列忽略、改类型则用 `ColumnName_type` 后缀新建一列；性能测试中 8 个 task 下吞吐**近似线性扩展**。

## 导读

这篇是 Streamkap 的客座文章，回答的是「把 CDC 数据灌进 ClickHouse 到底难在哪」。作者把难点拆成六项：数据类型映射、元数据补齐、insert/upsert 双模式、schema 演进、半结构化数据、以及快照加载与一致性保证。每一项都配了真实的 `SHOW CREATE TABLE` 输出和查询结果，能直接看出 connector 把嵌套 JSON 映射成了什么 Tuple/Array 类型。最后给了单分区基线与扩展性两组压测，说明 bulk size 实际是在吞吐和延迟之间做权衡。读完可以判断这套方案是否覆盖自己的源库类型和 schema 变更频率。

---

## 引言

> 今天我们欢迎来自技术合作伙伴 Streamkap 的客座文章。Streamkap 是面向 ClickHouse 的开箱即用变更数据捕获（CDC）方案。本文深入探讨构建这样一款产品的细节与挑战。对于那些只想为 ClickHouse 找一个能用的开箱即用 CDC 方案的人，我们乐于推荐 Streamkap 作为托管服务。

我们很高兴宣布新的 ClickHouse connector，可从 PostgreSQL、MySQL、SQL Server、Oracle 与 MongoDB 等数据库把 CDC 数据流式写入 [ClickHouse](https://clickhouse.com/)。

Streamkap 最近把自身所有日志与指标的处理都切换到了 ClickHouse，实时进行，因为此前我们发现其他方案无法达到我们要求的查询性能。在自己采用 ClickHouse 之后，我们希望开始提供 ClickHouse 的 CDC 集成，却发现现有 connector 存在诸多问题，于是我们着手构建一个新的 connector 来解决这些问题。

本文假定你熟悉 ClickHouse 数据库与变更数据捕获（CDC）概念；如果不熟悉，可以阅读 [Streaming 中的 Change Data Capture](https://streamkap.com/blog/change-data-capture-for-streaming-etl) 了解。

我们会深入探讨为 ClickHouse 构建 CDC 方案的挑战以及我们如何应对，讨论如何处理 schema 演进、数据一致性和快照。最后我们会展示，这一切都可以在保持流式 pipeline 高性能的前提下实现。

## 所用技术

[ClickHouse](https://clickhouse.com/) 是一个开源列式数据库。列式结构意味着数据按列而非按行存储和读取。ClickHouse 已成为构建实时应用的事实选择，原因是它既能摄入大容量数据，又能在**写入时**而非读取时物化数据。这带来显著更快的查询，使 ClickHouse 适合为实时应用提供服务。

[Streamkap](https://streamkap.com/) 是一个 Serverless 流式平台，支持把变更数据捕获（CDC）实时摄入 ClickHouse。其底层把 [Kafka](https://kafka.apache.org/)、[Debezium](https://debezium.io/)、[Flink](https://flink.apache.org/) 等技术，与生产级 connector/pipeline 组合在一起。

下面是 Streamkap 从数据库流式写入 ClickHouse 的概览：

![streamkap_architecture.png](https://clickhouse.com/uploads/streamkap_architecture_19cc03bc3b.png)

{{< figure src="/images/posts/clickhouse/blog-0157-change-data-capture-solution-clickhouse-streamkap-cdc/01-flow.svg" caption="Streamkap 的 CDC 链路：源库变更经 Debezium 捕获写入 Kafka，Flink 在管道内完成类型映射、变换与去重，最后按 append 或 upsert 模式落到 MergeTree / ReplacingMergeTree。" >}}

## 挑战

最初我们想把 CDC 数据流式写入 ClickHouse 时，先去找了现成可用的 connector。在评估了官方 ClickHouse Kafka Connect connector 以及市面上的其他方案之后，我们很快意识到必须对它们做大量修改才能支持各种用例。既然这些 connector 需要大幅改动，我们就着手构建自己的方案。以下是我们把方案投入生产前必须确保解决的关键需求。

### 数据类型

现有方案对数据类型的支持并不好：

* 嵌套 Struct
* 嵌套 Array，以及包含嵌套 Struct 的数组
* 微秒精度的 Timestamp
* 微秒精度的 Time
* 不含时间信息的日期（自 epoch 起的天数）
* 以普通字符串字段传输的 JSON

### 元数据

处理 CDC 数据时，补充一些额外的元数据列会很有帮助，比如时间戳和 CDC 记录类型。这让摄入后的变换更简单也更有力，同时也便于诊断延迟问题。

### 插入与 upsert

在 Streamkap 我们看到，希望用插入和希望用 upsert 的客户大约各占一半。插入是 append-only 模式，因此保留所有变更的历史；upsert 则只让最终数据可见（inserts + updates）。多数企业已习惯批处理 ETL 下的这种能力，但当它与流式 ETL 结合时就是一个新概念。更多内容见 [批处理与实时处理](https://streamkap.com/blog/batch-processing-vs-real-time-stream-processing)。

### Schema 演进

当源表发生变更时，我们需要目标表也随之更新以处理这种 schema 漂移，而不是让 pipeline 断掉。

### 半结构化数据

MongoDB/Elasticsearch 这类源允许复杂嵌套记录结构内部存在不一致，需要在摄入 pipeline 中先行协调，再写入 ClickHouse。例如：

* 某些记录中 Date/Time 表示为数字（自 epoch 起的秒/毫秒），另一些记录中表示为字符串（ISO 格式）
* 嵌套字段在某些记录中是字符串，在另一些记录中是更复杂的嵌套 struct
* 深度嵌套的复杂半结构化数据通常需要在写入 ClickHouse 之前做预处理，并映射到合适的类型，例如 Tuple、Nested

## 我们的做法

现在深入我们的 connector，看我们如何应对上述每一项挑战。

### 数据类型

我们发现默认做法往往是把数据以 JSON 形式直接插入 ClickHouse，然后在加载后做变换。

我们内置了对以下数据类型的支持：

| Kafka Connect 数据类型 | ClickHouse 数据类型 |
|:---:|:---:|
| INT8 | Int8 |
| INT16 | Int16 |
| INT32 | Int32 |
| INT64 | Int64 |
| FLOAT32 | Float32 |
| FLOAT64 | Float64 |
| BOOLEAN | Bool |
| BYTES | BLOB (String) |
| STRING | String |
| org.apache.kafka.connect.data.Decimal | DECIMAL(38, 0) |
| org.apache.kafka.connect.data.Timestamp / io.debezium.time.ZonedTimestamp | DateTime64 |
| org.apache.kafka.connect.data.Date | Date |
| io.debezium.data.Json | String |
| STRUCT | Tuple |
| ARRAY | Array |

JSON 字段目前以字符串形式摄入，`allow_experimental_object_type=1` 的用法仍在测试中。

### 元数据

Connector 会为每次向 ClickHouse 表的插入添加额外的 key 列，以便加载后更好地分析与建模，同时也用于支持 upsert。

以下元数据列会被加到每张 ClickHouse 表上：

* `_streamkap_ts_ms`：CDC 事件时间戳
* `_streamkap_deleted`：当前 CDC 事件是否为删除事件
* `_streamkap_partition`：smallint，表示 Streamkap 内部的 partition 编号，通过对源记录 key 字段做一致性哈希得到
* `_streamkap_source_ts_ms`：变更事件在源数据库中发生的时间戳
* `_streamkap_op`：CDC 事件操作类型（c 插入、u 更新、d 删除、r 快照、t 截断）

### 插入与 Upsert

Streamkap connector 支持两种向 ClickHouse 摄入数据的模式：**Insert**（append）和 **Upsert**。

Upsert 模式是 connector 的默认模式，用于要求 ClickHouse 表保存源数据最新版本的场景。

#### Insert（Append）模式

Insert 模式下每一次变更都会被追踪并作为新行插入 ClickHouse，而删除事件会在 ClickHouse 中通过元数据值 `_streamkap_deleted` 标记为已删除。

这在数据量较大时很有用，既能保持低延迟，又能维护变更历史。

例如，Streamkap 在采集自身指标时就使用 insert 模式，因为插入的只是不可变数据。

随后我们在指标表之上使用 [Materialized View](https://clickhouse.com/docs/en/guides/developer/cascading-materialized-views)，在摄入时创建若干聚合用于时序分析。并为该表设置了合适的 [TTL](https://clickhouse.com/docs/en/guides/developer/ttl)，让 ClickHouse 替我们处理删除操作，同时保留足够的历史数据用于排查问题，或在某些原因下需要重建 Materialized View 时使用。

要使用 Insert（Append）模式，需使用 ClickHouse 引擎 [MergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree)。

![appends_streamkap.png](https://clickhouse.com/uploads/appends_streamkap_6c1b60b712.png)

#### Upsert 模式

Upsert 是插入与更新的结合。如果与行的主键匹配，值会被覆盖；反之，若不匹配，事件会被插入。

Upsert 模式通过 ClickHouse 的 [ReplacingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree) 引擎实现。

ReplacingMergeTree 引擎在周期性后台合并中基于排序键对数据去重，从而清理旧记录。该过程的异步特性意味着可能存在一个小窗口，你会在视图中看到旧记录。因此查询必须使用 [FINAL](https://clickhouse.com/docs/en/sql-reference/statements/select/from#final-modifier) 修饰符来确保返回最新版本的数据，它会在查询时对任何残留的完全相同记录执行去重。

> 💡 **译注**：为什么 upsert 一定要靠 `FINAL`，而不能像常规数据库那样「更新即生效」？因为 ClickHouse 的写入是 append-only 的：一条 update 在物理上就是插入一行新记录，旧行仍然躺在某个 part 里，只有后台 merge 才会把同主键的多行收拢。这个设计换来的是极高的写入吞吐（不需要就地改页），代价是「逻辑上的唯一版本」并不在任意时刻都成立。`FINAL` 就是把这个收拢动作搬到查询时做，所以它是正确性保证而不是可选优化。真正高频点查的场景，通常会用「查询时 `FINAL` + 定期 `OPTIMIZE ... FINAL`」或者干脆在 MV 里预聚合来摊薄这笔开销。

**基础类型的 Upsert 示例**

下面以 JSON 格式展示一条用于 upsert 的输入记录。key 只有一个字段 `id`，即用于去重的主键：

```json
{
    "id": "123456hYCcEM62894000000000",
    "str_col": "some-str-values-000000000",
    "IntColumn": 123000,
    "Int8": 0,
    "InT16": 10,
    "bool_col": true,
    "double_col": 1.7976931348623157E308,
    "json_col": "{\"a\": 0}",
    "__deleted": false,
    "created_at": 1707379532748,
    "date_col": 19761,
    "ts_tz": "2023-10-24T15:19:51Z",
    "_streamkap_ts_ms": 1707379532748,
    "binary_col": "AQIDBAU=",
    "byte_buf": "AQIDBAU=",
    "bigint_col": "E4f/////0tCeAA=="
}
```

生成的表：

```sql
SHOW CREATE TABLE streamkap_test_nominal_upsert
FORMAT Vertical

Query id: 1abf2898-69b3-4785-a849-65c3879493bb

Row 1:
──────
statement: CREATE TABLE streamkap.streamkap_test_nominal_upsert
(
    `id` String COMMENT 'id',
    `str_col` String COMMENT 'str_col',
    `IntColumn` Int32 COMMENT 'IntColumn',
    `Int8` Int8 COMMENT 'Int8',
    `InT16` Int16 COMMENT 'InT16',
    `bool_col` Bool COMMENT 'bool_col',
    `double_col` Float64 COMMENT 'double_col',
    `json_col` String COMMENT 'json_col',
    `__deleted` Bool COMMENT '__deleted',
    `created_at` DateTime64(3) COMMENT 'created_at',
    `date_col` Date COMMENT 'date_col',
    `ts_tz` DateTime64(3) COMMENT 'ts_tz',
    `_streamkap_ts_ms` Int64 COMMENT '_streamkap_ts_ms',
    `binary_col` String COMMENT 'binary_col',
    `byte_buf` String COMMENT 'byte_buf',
    `bigint_col` Decimal(38, 0) COMMENT 'bigint_col',
    `_streamkap_partition` Int32 COMMENT '_streamkap_partition',
    `_streamkap_deleted` UInt8 MATERIALIZED if(__deleted = true, 1, 0)
)
ENGINE = ReplicatedReplacingMergeTree('/clickhouse/tables/{uuid}/{shard}', '{replica}', _streamkap_ts_ms, _streamkap_deleted)
PARTITION BY _streamkap_partition
PRIMARY KEY id
ORDER BY id
SETTINGS index_granularity = 8192
```

示例数据：

```sql
SELECT *
FROM streamkap_test_nominal_upsert
FORMAT Vertical

Row 1:
──────
id:                   123456hYCcEM62894000000000
str_col:              some-str-values-000000000
IntColumn:            123000
Int8:                 0
InT16:                10
bool_col:             true
double_col:           1.7976931348623157e308
json_col:             {"a": 0}
__deleted:            false
created_at:           2024-02-08 08:03:37.368
date_col:             2024-02-08
ts_tz:                2023-10-24 15:19:51.000
_streamkap_ts_ms:     1707379417368
binary_col:
byte_buf:
bigint_col:           92233720368547000000000
_streamkap_partition: 0

Row 2:
──────
id:                   123456hYCcEM62894000000000
str_col:              some-str-values-000000000
IntColumn:            123000
Int8:                 0
InT16:                10
bool_col:             true
double_col:           1.7976931348623157e308
json_col:             {"a": 0}
__deleted:            false
created_at:           2024-02-08 08:03:41.608
date_col:             2024-02-08
ts_tz:                2023-10-24 15:19:51.000
_streamkap_ts_ms:     1707379421608
binary_col:           java.nio.HeapByteBuffer[pos=0 lim=5 cap=5]
byte_buf:             java.nio.HeapByteBuffer[pos=0 lim=5 cap=5]
bigint_col:           92233720368547000000000
_streamkap_partition: 0
```

使用 `FINAL` 去重后的数据：

```sql
SELECT *
FROM streamkap_test_nominal_upsert
FINAL
FORMAT Vertical

Row 1:
──────
id:                   123456hYCcEM62894000000000
str_col:              some-str-values-000000000
IntColumn:            123000
Int8:                 0
InT16:                10
bool_col:             true
double_col:           1.7976931348623157e308
json_col:             {"a": 0}
__deleted:            false
created_at:           2024-02-08 08:03:41.608
date_col:             2024-02-08
ts_tz:                2023-10-24 15:19:51.000
_streamkap_ts_ms:     1707379421608
binary_col:           java.nio.HeapByteBuffer[pos=0 lim=5 cap=5]
byte_buf:             java.nio.HeapByteBuffer[pos=0 lim=5 cap=5]
bigint_col:           92233720368547000000000
_streamkap_partition: 0
```

### 处理半结构化数据

#### 嵌套数组与 struct

下面我们给出一些示例，说明复杂结构如何被自动映射到 ClickHouse 类型。

为了支持包含 struct 的 Array，我们需要修改 Streamkap 在 ClickHouse 中的角色，把 [flatten_nested](https://clickhouse.com/docs/en/operations/settings/settings#flatten-nested) 设为 0：

```sql
ALTER ROLE STREAMKAP_ROLE SETTINGS flatten_nested = 0;
```

#### 嵌套 struct 字段中包含子数组

下面以 JSON 格式展示一条输入记录，其中 key 只有一个字段 `id`：

```json
{
	"id": 1,
	"obj": {
		"nb": 123,
		"str": "abc",
		"sub_arr": [
			{
				"sub_nb": 789,
				"sub_str": "mnp"
			}
		]
	}
}
```

生成的表。注意 `obj` 列如何被映射为 `Tuple(nb Int32, str String, sub_arr Array(Tuple(n Int32, s String)), sub_arr_str Array(String))` 来处理复杂结构：

```sql
SHOW CREATE TABLE chdb.streamkap_nested_struct_with_array

CREATE TABLE chdb.streamkap_nested_struct_with_array
(
    `obj` Tuple(nb Int32, str String, sub_arr Array(Tuple(n Int32, s String)), sub_arr_str Array(String)) COMMENT 'obj',
    `__deleted` Bool COMMENT '__deleted',
    `_streamkap_ts_ms` Int64 COMMENT '_streamkap_ts_ms',
    `_streamkap_partition` Int32 COMMENT '_streamkap_partition',
    `id` Int32 COMMENT 'id',
    `_streamkap_deleted` UInt8 MATERIALIZED if(__deleted = true, 1, 0)
)
ENGINE = ReplacingMergeTree(_streamkap_ts_ms, _streamkap_deleted)
PARTITION BY _streamkap_partition
PRIMARY KEY id
ORDER BY id
SETTINGS index_granularity = 8192
```

示例数据：

```sql
SELECT *
FROM chdb.streamkap_nested_struct_with_array
LIMIT 1 format Vertical

obj:                               (123,'abc',[(789,'mnp')],['efg'])
__deleted:                         false
_streamkap_ts_ms:                  1702519029407
_streamkap_partition:              0
id:                                1
```

#### 嵌套数组字段中包含子 struct

下面以 JSON 格式展示一条输入记录，其中 key 只有一个字段 `id`：

```json
{
    "id": 1,
    "arr": [
        {
            "nb": 123,
            "str": "abc"
        }
    ]
}
```

```sql
SHOW CREATE TABLE streamkap_nested_array_of_struct

CREATE TABLE streamkap.streamkap_nested_array_of_struct
(
    `arr` Array(Tuple(nb Int32, str String)) COMMENT 'arr',
    `__deleted` Bool COMMENT '__deleted',
    `_streamkap_ts_ms` Int64 COMMENT '_streamkap_ts_ms',
    `_streamkap_partition` Int32 COMMENT '_streamkap_partition',
    `id` Int32 COMMENT 'id',
    `_streamkap_deleted` UInt8 MATERIALIZED if(__deleted = true, 1, 0)
)
ENGINE = ReplacingMergeTree( _streamkap_ts_ms, _streamkap_deleted)
PARTITION BY _streamkap_partition
PRIMARY KEY id
ORDER BY id
SETTINGS index_granularity = 8192
```

示例数据：

```sql
SELECT *
FROM streamkap_nested_array_of_struct
LIMIT 1 format Vertical

arr:                            [(123,'abc')]
__deleted:                      false
_streamkap_ts_ms:               1702529856885
_streamkap_partition:           0
id:                             1
```

### 快照

快照指的是把数据库中已有数据加载到 ClickHouse 的过程。

我们有两种加载这类历史数据的方法。

#### 阻塞式快照

阻塞式快照的用途是捕获数据库表当前的完整状态，会用大的 select 语句来完成。它们也可以并发运行，速度很快。从效率上看，阻塞式快照对系统资源的影响可能更大，尤其对大表而言，单次查询耗时也可能更长。

#### 增量快照

增量快照追求高效，对系统资源的影响通常更小，特别适合非常大的表，或者你希望同时进行快照与流式传输的场景。

### 数据一致性与交付保证

交付保证主要指失败场景：未确认的 CDC 事件可能被重放，导致 ClickHouse 中插入重复行。

Streamkap 为 ClickHouse 提供 **at-least-once** 的交付保证。

在 insert 摄入模式下，ClickHouse 中可能插入一些重复行。不过，只要在 Materialized View 中加入去重代码，就不会有任何影响。

如前所述，在 upsert 摄入模式下，我们按源记录 key 做去重。强制 **exactly-once** 交付保证只会带来性能损失而没有额外收益，因为同一套流程已经在处理重复的 CDC 事件——把一条记录的所有 CDC 事件合并成最终状态。

### 变换

Streamkap 支持在 pipeline 中做变换，使数据在送往 ClickHouse 之前完成预处理。

这对半结构化数据、预处理和清洗任务尤其有用。相比在摄入后处理数据，这样做效率可能高得多。

对清洗后的结构化数据做实时分析自然是在 ClickHouse 中完成，而把数据变换前移到插入阶段，正好让查询性能受益。

下面我们展示一些 Streamkap 中常用的变换。

#### 修复半结构化数据中的不一致

考虑修复一个不一致的半结构化日期字段：

```js
"someDateField": {"$date": "2023-08-04T09:12:20.29Z"}
"someDateField": "2023-08-07T08:14:57.817325+00:00"
"someDateField": {"$date": {"$numberLong": 1702853448000}}
```

使用 Streamkap 变换，可以把所有记录转换成统一格式，以便摄入 ClickHouse 的 [DateTime64](https://clickhouse.com/docs/en/sql-reference/data-types/datetime64) 列：

```js
"someDateField": "yyyy-MM-dd HH:mm:ss.SSS"
```

#### 拆分大型半结构化 JSON 文档

在文档数据库中，子实体可以建模为嵌套在父实体文档内部的子数组：

```json
{
    "key": "abc1234",
    "array": [
        {
            "id": "11111",
            "someField": "aa-11"
        },
        {
            "id": "22222",
            "someField": "bb-22"
        }
    ]
}
```

在 ClickHouse 中，把这些子实体表示为独立的行可能更合理。使用 Streamkap 变换，子实体记录可以被拆分成单条记录：

```json
{
    "id": "11111",
    "parentKey": "abc1234",
    "someField": "aa-11"
}

{
    "id": "22222",
    "parentKey": "abc1234",
    "someField": "bb-22"
}
```

### Schema 演进

Schema 演进或漂移处理，是指为了让目标表反映上游变化而对其所做的修改。

Streamkap connector 在以下场景会自动处理 schema 漂移。

* **新增列**：检测到新字段，并在表中新建一列来接收新数据。
* **删除列**：该列此后被忽略，不再采取进一步动作。
* **修改列类型**：在表中新建一列，用后缀表示新类型，例如 `ColumnName_type`。

额外的表可以在任何阶段加入 pipeline。下面展示一些 schema 演进的示例。

#### 新增列

考虑 schema 演进前的这条输入记录：

```json
{
    "id": "123456hYCcEM62894000000000",
    "str_col": "some-str-values-000000000",
    "IntColumn": 123000,
    "Int8": 0,
    "InT16": 10,
    "bool_col": true,
    "double_col": 1.7976931348623157E308,
    "json_col": "{\"a\": 0}",
    "binary_col": "AQIDBAU=",
    "byte_buf": "AQIDBAU=",
    "bigint_col": "E4f/////0tCeAA==",
    "__deleted": false,
    "created_at": 1702894985613,
    "ts_tz": "2023-10-24T15:19:51Z",
    "_streamkap_ts_ms": 1702894985613
}
```

上游 schema 新增了一列 `new_double_col`。这导致 ClickHouse schema 演进：

```json
{
    "id": "123456hYCcEM62894xxx",
    "str_col": "some-str-values-000000000",
    "IntColumn": 123000,
    "Int8": 0,
    "InT16": 10,
    "bool_col": true,
    "double_col": 1.7976931348623157E308,
    "json_col": "{\"a\": 0}",
    "binary_col": "AQIDBAU=",
    "byte_buf": "AQIDBAU=",
    "bigint_col": "E4f/////0tCeAA==",
    "__deleted": false,
    "created_at": 1702894985613,
    "ts_tz": "2023-10-24T15:19:51Z",
    "_streamkap_ts_ms": 1702894985613,
    "new_double_col": 1.7976931348623157E308
}
```

ClickHouse 中的数据：

```sql
SELECT
    id,
    new_double_col
FROM streamkap_test_nominal_add_new_column
ORDER BY _streamkap_ts_ms ASC

┌─id─────────────────────────┬─new_double_col─┐
│ 123456hYCcEM62894000000000 │              0 │
└────────────────────────────┴────────────────┘
┌─id───────────────────┬─────────new_double_col─┐
│ 123456hYCcEM62894xxx │ 1.7976931348623157e308 │
└──────────────────────┴────────────────────────┘
```

#### 把 Int 演进为 String

schema 演进前的输入记录：

```json
{
    "id": "123456hYCcEM62894000000000",
. . .
    "IntColumn": 123000,
. . .
    "_streamkap_ts_ms": 1702894492041
}
```

上游 schema 演进之后摄入的新记录：

```json
{
    "id": "123456hYCcEM62894xxx",
. . .
    "IntColumn": "new-str-value",
. . .
}
```

新增列 `IntColumn_str` 之后的 ClickHouse 数据：

```sql
SELECT
    id,
    IntColumn,
    IntColumn_str
FROM streamkap_test_nominal_evolve_int2string
ORDER BY _streamkap_ts_ms ASC


┌─id─────────────────────────┬─IntColumn─┬─IntColumn_str─┐
│ 123456hYCcEM62894000000000 │    123000 │               │
└────────────────────────────┴───────────┴───────────────┘
┌─id───────────────────┬─IntColumn─┬─IntColumn_str─┐
│ 123456hYCcEM62894xxx │         0 │ new-str-value │
└──────────────────────┴───────────┴───────────────┘
```

## 性能

下面这组 15 分钟压测旨在展示不同 bulk 大小下的延迟特性，同时评估 Streamkap ClickHouse destination connector 的可扩展性。

ClickHouse Cloud 实例规格：3 个节点，每节点 32GiB 内存、8 vCPU。

输入记录格式包含基础类型、约 100 字符的中等字符串，以及约 1000 字符的大字符串：

```sql
select * from streamkap_test_nominal_perf limit 1 format Vertical;

id:                   123456hYCcEM62894000000001
str_col:              some-str-values-000000001
IntColumn:            123001
Int8:                 1
InT16:                10
bool_col:             true
double_col:           1.7976931348623157e308
json_col:             {"a": 1}
__deleted:            false
created_at:           1970-01-01 00:00:19.751
ts_tz:                2023-10-24 15:19:51.000
_streamkap_ts_ms:     1706539233685
binary_col:           java.nio.HeapByteBuffer[pos=0 lim=5 cap=5]
byte_buf:             java.nio.HeapByteBuffer[pos=0 lim=5 cap=5]
bigint_col:           92233720368547000000001
medium_str:           str-medium-000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001
large_str:            str-large-000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001x000000001
_streamkap_partition: 0
```

当前测试的摄入模式设为 "upsert"。使用 "append" 时吞吐会略好，因为不需要部分内存去重逻辑。

### 单分区基线

用单个 Streamkap task 和单个 ClickHouse partition 做基线，测试多种 bulk 大小。

吞吐：

![streamkap_throughput.png](https://clickhouse.com/uploads/streamkap_throughput_91dc8e3518.png)

各 bulk 大小的延迟：

![latency_streamkap.png](https://clickhouse.com/uploads/latency_streamkap_1fb40c8f73.png)

一般说来，回填需要的是原始吞吐，延迟不是问题。这种情况下 10 万行以上的较大 bulk 大小更合适。

而流式变更的吞吐要求通常更低，可能希望更小的延迟。这种情况下较小的 bulk 大小更合适。

这些是用固定 bulk 大小做的刻意测试，用以说明吞吐与延迟之间的权衡。实践中 bulk 大小会随内部队列长度变化：如果队列里等待的记录很多，bulk 会变大，吞吐也随之提高。

### 可扩展性

使用相同 bulk 大小做测试：每个 bulk 10 万条记录，逐步增加 task 数量：1、2、4 和 8。可以看到吞吐随 task 数量近似线性扩展。

![streamkap_scalability.png](https://clickhouse.com/uploads/streamkap_scalability_48c507d9fe.png)

## 小结

这只是我们与 ClickHouse 合作的开始。接下来几周，我们会继续打造尽可能好的集成，以处理变更数据捕获事件以及更多。

以下几个方向我们希望得到反馈，看社区是否会为它们投票

* `allow_experimental_object_type=1` 的使用
* 自动创建基于模板的 Materialized View
* 跨多表的流式 ACID 事务
* 单记录变换
* 多记录变换（拆分、连接、聚合）
* Exactly-once

希望这个 connector 能让你像我们一样更轻松地享受 ClickHouse 的好处。

Streamkap 与 ClickHouse 都提供免费试用，你可以在 [Streamkap.com](https://streamkap.com/) 和 [ClickHouse.com](https://clickhouse.com/cloud) 注册。

---

## 总结

- **CDC 到 ClickHouse 的真正难点不在传输，而在类型映射与 schema 变更**。嵌套 Struct/Array、微秒时间戳、纯日期这几类字段，决定了你是「直接灌 JSON 再洗」还是「落表即可查询」。
- **append 与 upsert 的选择应由查询语义决定**：需要追溯历史、需要低延迟就用 `MergeTree` + append（删除靠 `_streamkap_deleted` 标记 + TTL 清理）；只需要最新态就用 `ReplacingMergeTree` + upsert。
- **`FINAL` 是 upsert 模式的必付成本**。ReplacingMergeTree 的去重是后台异步的，不加 `FINAL` 可能读到旧版本；而 `FINAL` 在查询期做去重，大表上开销可观——这是「只保留最终态」方案绕不开的取舍。
- **at-least-once 足够，不必强求 exactly-once**。insert 模式在 MV 里去重、upsert 模式按主键去重，两条路都能吸收重复事件；反而强制 exactly-once 会引入额外同步开销。
- **schema 演进要看清三种行为**：加列是自动建列（旧行补默认值）、删列是静默忽略（数据仍在表里但不再更新）、改类型是**并列新建一列**（`ColumnName_type`）而非原地改类型。最后这点意味着频繁改类型会让表越来越宽，需要定期清理。
- **性能上的取舍是 bulk size**：回填要大 bulk 换吞吐，流式要小 bulk 换延迟；内部队列长度会让 bulk 自适应变化，所以这两组曲线是边界而非定值。
