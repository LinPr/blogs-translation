# ClickHouse 25.6 发布：单快照 SELECT、多投影联合裁剪与 Parquet 里的 JSON

> 原文标题：ClickHouse Release 25.6
> 原文链接：https://clickhouse.com/blog/clickhouse-release-25-06
> 发布日期：2025-07-01
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 25.6 包含 **25** 个新功能、**32** 项性能优化、**105** 个 bug 修复。
- **单快照 SELECT**：25.6 起整条查询（含所有子查询与 CTE）共享同一份数据快照，由 `enable_shared_storage_snapshot_in_query` 控制；此前每个子查询各取一次快照，可能读到不一致的版本。
- **多投影联合裁剪**：在 25.5 引入的 `_part_offset` 虚拟列基础上，一条带多个过滤条件的查询可以同时借助多个投影的主索引裁剪 part——示例中 5 个 part 最终只读 **1** 个。
- 目前该机制**只在 part 级裁剪**，granule 级裁剪尚未支持，这是一个明确的能力边界。
- **Parquet 里的 JSON**：带 `JSON` 逻辑注解的 `BYTE_ARRAY` 列不再被读成 `String`，而是直接还原为 ClickHouse 的 `JSON` 类型。
- 新增实验性的 **`Time` / `Time64`** 数据类型（`enable_time_time64_type`）、两张系统表 `system.codecs` 与 `system.iceberg_history`，并内置 **chdig** 诊断工具；Bloom filter 索引里一处除法被换成乘加，据 OpenAI 反馈 CPU 用量下降 **40%**。

## 导读

25.6 的两个主角都在「正确性」与「少读数据」上做文章：单快照解决了长期存在的隐患——同一条 SQL 里的两个子查询可能落在不同的 part 集合上，导致 join 或对比出现逻辑上不可能的结果；多投影裁剪则让「建了三个投影却只能用上一个」的限制成为历史，代价是暂时只能裁到 part 粒度。周边还有几项日常会用到的补齐：Parquet 的 JSON 逻辑类型终于被正确还原、`Time`/`Time64` 类型进入实验、`system.codecs` 可以把 codec 的用途当文档查、chdig 随安装包一起发。读完这篇你能判断是否需要打开单快照，以及多投影在你的表结构上能省多少 I/O。

---

又过了一个月，这意味着又到了发布新版本的时候！

ClickHouse 25.6 版本包含 25 个新功能 🌸、32 项性能优化 🦛、105 个 bug 修复 🐝。

本次发布带来了查询内所有子查询与表引用共享的单一一致快照、按多个投影过滤、Parquet 中的 JSON，以及更多内容！

## 新贡献者

特别欢迎 25.6 的所有新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

下面是新贡献者的名字：

*Alexander Grueneberg, Delyan Kratunov, Denis K, Engel Danila, George Larionov, Hans Krutzer, Himanshu Pandey, Joel Höner, Kenny Sun, Krishna Mannem, Lucas Pelecq, Lucas Ricoy, Nihal Z., Nikolay Govorov, Philip Dubé, Q3Master, Roy Kim, San Tran, Sav, Shakhaev Kyamran, Tanner Bruce, abashkeev, clickhouse-gh[bot], fhw12345, haowenfeng, haoyangqian, mekpro, nihalzp, roykim98, sdairs, sinfillo*

提示：如果你好奇我们是怎么生成这份名单的，[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

> 发布视频：[YouTube 回放](https://www.youtube.com/watch?v=_9IBOM3pR4U)

也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2025-release-25.6/)。

## SELECT 的单一快照

### 由 Amos Bird 贡献

ClickHouse 保证 **SELECT** 查询运行在数据的一致快照上。这意味着在整个查询期间，它看到的都是同一份数据，即使此时有新行插入、或已有行被更新、删除。

这一切的核心是[表数据 part](https://clickhouse.com/docs/parts)的不可变性：

* **插入**总是创建新的 part；已有数据从不会被原地修改。

* **删除**和**更新**最终通过 *mutation* 或 *part merge* 生效，它们会生成应用了变更的新 part。

正因为这种不可变性，**SELECT 查询**才可以安全地基于查询开始那一刻的相关数据 part 的一致快照工作。

下面的动画说明了这个快照机制：

![Blog-release-25.6 - animation 01.gif](https://cms.clickhouse-dev.com:1337/uploads/Blog_release_25_6_animation_01_d2faa106c6.gif)

① 当 ClickHouse 收到针对表 `t` 的 SELECT 查询 `Q1` 时，它在查询规划与索引分析阶段确定相关的数据 part。

② 这些 part 被该查询**标记为被引用**。

在 Q1 运行期间，下面这些变更都可以安全发生而**不影响结果**：

③ 一个 part 被删除<br/>
④ 一个新 part 被插入<br/>
⑤ 一个 part 被 mutate

得益于引用系统，Q1 继续从原始快照读取，在整个执行过程中看到的是**完全一致的视图**。

关键在于，**被引用的 part 不会被删除**，直到所有使用它的查询都结束。一旦 Q1 完成，它持有的引用被释放，旧的 part 才可以被安全清理。

### 问题所在：子查询各拿一份快照

在 25.6 之前，ClickHouse 总是为每个子查询或表引用分别取快照，这可能导致不一致：

![Blog-release-25.6 - animation 02.gif](https://cms.clickhouse-dev.com:1337/uploads/Blog_release_25_6_animation_02_5184ff1d1f.gif)

① 当 ClickHouse 收到一个含子查询 SQ1 和 SQ2 的 SELECT 查询时，

② 它先为 SQ1 确定数据 part，然后再单独为 SQ2 确定（④）。

③ 如果在此期间有 data part 被插入、删除或 mutate，

④ 两个子查询就可能看到不一致的数据版本。

### 修复：整条查询共用一个快照

自 **25.6 版本**起，即使查询涉及多个子查询或 [CTE](https://clickhouse.com/docs/sql-reference/statements/select/with)，ClickHouse 也会在整个查询范围内取**单一一致快照**。这保证了即使是最复杂的 SELECT 也具备正确性。

该行为由设置 [enable_shared_storage_snapshot_in_query](https://clickhouse.com/docs/operations/settings/settings#enable_shared_storage_snapshot_in_query) 控制：<br/>
`SET enable_shared_storage_snapshot_in_query = 1;`

启用后，**所有子查询对每张表共享同一个快照**：

![Blog-release-25.6 - animation 03.gif](https://cms.clickhouse-dev.com:1337/uploads/Blog_release_25_6_animation_03_ca1ea18825.gif)

你可以在发布直播里看到旧行为与新行为的实际对比，Alexey 走了一个具体例子（点击可在对应时间点打开录像）：
[在发布直播中查看这个例子](https://www.youtube.com/live/_9IBOM3pR4U?si=p6a4c47FaqbLqZBO&t=779)

> 💡 **译注**：为什么这件事非修不可？设想 `SELECT ... FROM t AS a JOIN t AS b ON ...` 或「子查询 A 算总数、子查询 B 算子集」这类写法：两次读取之间如果正好发生 merge，旧 part 被合并成新 part，两个子查询看到的行集合就会错位，结果里可能出现 A 的行数小于 B 这种逻辑上不可能的情况。以前的规避办法是把查询包成一条 `SELECT ... FROM t` 让上层只读一次，现在则是引擎层面统一快照。注意它是显式开关而不是默认开启——开启意味着所有子查询共同持有一份 part 引用，大查询期间旧 part 无法被清理，磁盘占用会更晚释放。

## 按多个投影过滤

### 由 Amos Bird 贡献

ClickHouse 提供了多种机制来加速大规模实时分析。其中一个尤其强大的特性是**投影**（projection）——自动维护的隐藏表，用于优化查询性能。

一个投影可以拥有与基表不同的排序顺序（因而有不同的[主索引](https://clickhouse.com/docs/primary-indexes)），甚至可以预聚合数据。查询运行时，ClickHouse 会自动选择最高效的数据路径——走基表或走某个投影——以最小化读取的数据量。

我们用一个基表加两个投影的简单例子走一遍：

```sql
CREATE TABLE page_views
(
    id UInt64,
    event_date Date,
    user_id UInt32,
    url String,
    region String,
    PROJECTION region_proj
    (
        SELECT * ORDER BY region
    ),
    PROJECTION user_id_proj
    (
        SELECT * ORDER BY user_id
    )
)
ENGINE = MergeTree
ORDER BY (event_date, id);
```

下图勾勒了基表与它的两个投影：

![Blog-release-25.6.001.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_release_25_6_001_e17a0ef47b.png)

① 基表 `page_views` 记录网站访问，按 `(event_date, id)` 排序。这定义了它的主索引，使得按这些列过滤的查询又快又高效。

② `region_proj` 投影存同一份数据，但按 region 排序。它的主索引能加速按该列过滤的查询。

③ 同理，`user_id_proj` 按 user_id 排序存储数据，为该字段上的查询做优化。

### 两个关键限制（现在改善了）

此前，投影有两个主要限制：

1. **每个投影都会完整复制一份基表数据**，带来存储开销。

2. **每条查询只能用一个投影**，当涉及多个过滤条件时优化受限。

### 用 _part_offset 实现更聪明的存储

自 25.5 版本起，ClickHouse [支持](https://github.com/ClickHouse/ClickHouse/pull/78429)在投影中使用[虚拟列](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree#virtual-columns) `_part_offset`。这解锁了一种更省空间的投影存储方式。

现在定义投影有两种方式：

1. **存完整列**（原有行为）：投影包含完整数据，可以被直接读取，当过滤条件与投影排序顺序匹配时性能最好。

2. **只存排序键 + _part_offset**：投影像索引一样工作。ClickHouse 用投影的主索引定位匹配的行，但实际数据从基表读取。这降低了存储开销，代价是查询时略多一点 I/O。

你也可以混合使用这两种方式，一部分列存在投影里，另一部分通过 `_part_offset` 间接引用。

下图说明了第二种（类索引）方式：

![Blog-release-25.6.002.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_release_25_6_002_c451512aa5.png)

① 基表现在多出一列虚拟的 `_part_offset`。

② `region_proj` 和 ③ `user_id_proj` 两个投影只存各自的排序键与 `_part_offset`，通过引用基表中的行，大幅减少了数据重复。

### 在一条查询中组合多个投影

从 **25.6 版本**开始，在上个版本引入的 `_part_offset` 支持之上，ClickHouse [现在可以](https://github.com/ClickHouse/ClickHouse/pull/80343)用**多个投影**来加速一条带多个过滤条件的查询。

重要的是，ClickHouse 仍然只从**一个**投影（或基表）读取数据，但会先用其他投影的主索引做裁剪，把不必要的 part 排除掉。

这对那些按多个列过滤、每个列可能对应不同投影的查询尤其有用。

> 目前该机制只能裁掉整个 part，尚不支持 granule 级裁剪。

为了演示，我们定义表（投影使用 `_part_offset` 列）并插入与上面图示对应的五行数据。

```sql
CREATE TABLE page_views
(
    id UInt64,
    event_date Date,
    user_id UInt32,
    url String,
    region String,
    PROJECTION region_proj
    (
        SELECT _part_offset ORDER BY region
    ),
    PROJECTION user_id_proj
    (
        SELECT _part_offset ORDER BY user_id
    )
)
ENGINE = MergeTree
ORDER BY (event_date, id);
SETTINGS
    index_granularity = 1, -- one row per granule
    max_bytes_to_merge_at_max_space_in_pool = 1; -- disable merge
```

```sql
INSERT INTO page_views VALUES (
1, '2025-07-01', 101, 'https://example.com/page1', 'europe');
INSERT INTO page_views VALUES (
2, '2025-07-01', 102, 'https://example.com/page2', 'us_west');
INSERT INTO page_views VALUES (
3, '2025-07-02', 106, 'https://example.com/page3', 'us_west');
INSERT INTO page_views VALUES (
4, '2025-07-02', 107, 'https://example.com/page4', 'us_west');
INSERT INTO page_views VALUES (
5, '2025-07-03', 104, 'https://example.com/page5', 'asia');
```

*注意：这张表为了演示使用了自定义设置，例如一行一个 granule、禁用 part 合并，这些都不建议在生产环境使用。*

这个设置会产生：

* 5 个独立的 part（每次插入一行生成一个）

* 每行一条主索引记录（基表与每个投影各一条）

* 每个 part 恰好包含一行

在这个设置下，我们运行一个**同时按 region 和 user_id 过滤的查询**（如下所示）。由于基表基于复合排序键 `(event_date, id)` 的主索引在这里帮不上忙，ClickHouse 会：

* 用 region_proj 按 region 裁剪 part

* 用 user_id_proj 进一步按 user_id 裁剪

这一行为可以通过 `EXPLAIN projections = 1` 看到，它展示了 ClickHouse 如何选择并应用投影。

```sql
EXPLAIN projections=1
SELECT * FROM page_views WHERE region = 'us_west' AND user_id = 107;
```

```text
Expression ((Project names + Projection))
  Expression
①  ReadFromMergeTree (default.page_views)
    Projections:
②     Name: region_proj
        Description: Projection has been analyzed and is used for part-level filtering
        Condition: (region in ['us_west', 'us_west'])
        Search Algorithm: binary search
        Parts: 3
        Marks: 3
        Ranges: 3
        Rows: 3
        Filtered Parts: 2
③     Name: user_id_proj
        Description: Projection has been analyzed and is used for part-level filtering
        Condition: (user_id in [107, 107])
        Search Algorithm: binary search
        Parts: 1
        Marks: 1
        Ranges: 1
        Rows: 1
        Filtered Parts: 2
```

EXPLAIN 的输出（如上所示）自上而下展示了逻辑查询计划：

* **① 计划从 page_views 基表读取**

* **② 用 region_proj 找出 region = 'us_west' 的 3 个 part**，从 5 个 part 中裁掉 2 个

* **③ 用 user_id_proj 找出 user_id = 107 的 1 个 part**，从剩下的 3 个 part 中再裁掉 2 个

最后，**5 个 part 中只有 1 个**被从基表读取。

通过结合多个投影的索引分析，ClickHouse 显著减少了扫描的数据量，在保持低存储开销的同时提升了性能。

![两个投影各按自己的排序键裁一遍 part 集合，取交集后基表只剩 1 个 part 需要读，但数据仍只从基表取。](/images/posts/clickhouse/blog-0337-clickhouse-release-25-06/01-flow.svg)

## Parquet 中的 JSON

### 由 Nihal Z. Miaji 贡献

Parquet 并不完整支持 JSON 数据类型。它有一个逻辑 `JSON` 类型，物理上把数据存成带注解的字符串。[或者用文档里的话](https://github.com/apache/parquet-format/blob/master/LogicalTypes.md#json)说：

> 它必须注解一个 BYTE_ARRAY 原始类型。该 BYTE_ARRAY 数据被解释为一个 UTF-8 编码的字符串，内容是符合 JSON 规范的合法 JSON

我们来看看它实际怎么工作——把 ClickHouse 的 JSON 类型写进一个 Parquet 文件：

```sql
SELECT '{"database": "ClickHouse", "is_it_good": true}'::JSON AS data
INTO OUTFILE 'test.parquet';
```

解析文件时可以使用 `ParquetMetadata` 输入格式：

```sql
SELECT *
FROM file('test.parquet', ParquetMetadata)
FORMAT PrettyJSONEachRow;
```

```text
{
    "num_columns": "1",
    "num_rows": "1",
    "num_row_groups": "1",
    "format_version": "2",
    "metadata_size": "232",
    "total_uncompressed_size": "174",
    "total_compressed_size": "206",
    "columns": [
        {
            "name": "data",
            "path": "data",
            "max_definition_level": "0",
            "max_repetition_level": "0",
            "physical_type": "BYTE_ARRAY",
            "logical_type": "JSON",
            "compression": "ZSTD",
            "total_uncompressed_size": "174",
            "total_compressed_size": "206",
            "space_saved": "-18.39%",
            "encodings": [
                "PLAIN",
                "RLE_DICTIONARY"
            ]
        }
    ],
    "row_groups": [
        {
            "file_offset": "4",
            "num_columns": "1",
            "num_rows": "1",
            "total_uncompressed_size": "174",
            "total_compressed_size": "206",
            "columns": [
                {
                    "name": "data",
                    "path": "data",
                    "total_compressed_size": "206",
                    "total_uncompressed_size": "174",
                    "have_statistics": true,
                    "statistics": {
                        "num_values": "1",
                        "null_count": null,
                        "distinct_count": null,
                        "min": "{\"database\":\"ClickHouse\",\"is_it_good\":true}",
                        "max": "{\"database\":\"ClickHouse\",\"is_it_good\":true}"
                    },
                    "bloom_filter_bytes": "47"
                }
            ]
        }
    ]
}
```

在 `columns` 下可以看到 `logical_type` 是 `JSON`、`physical_type` 是 `BYTE_ARRAY`，与预期一致。

在 ClickHouse 25.5 及更早版本中，我们会把逻辑 JSON 类型读回成 String：

```sql
select *, * APPLY(toTypeName)
FROM file('test.parquet');
```

```text
┌─data────────────────────────────────────────┬─toTypeName(data)─┐
│ {"database":"ClickHouse","is_it_good":true} │ Nullable(String) │
└─────────────────────────────────────────────┴──────────────────┘
```

在 ClickHouse 25.6 中情况不再如此，数据现在会被读回 JSON 数据类型：

```text
┌─data────────────────────────────────────────┬─toTypeName(data)─┐
│ {"database":"ClickHouse","is_it_good":true} │ JSON             │
└─────────────────────────────────────────────┴──────────────────┘
```

## Time / Time64 数据类型

### 由 Yarik Briukhovetskyi 贡献

为了更好地兼容其他 SQL DBMS，ClickHouse 现在有了 [Time](https://clickhouse.com/docs/sql-reference/data-types/time) 和 [Time64](https://clickhouse.com/docs/sql-reference/data-types/time64) 数据类型，可以用来存储时间值。

`Time` 精确到秒存储时间（取值范围 [-999:59:59, 999:59:59]），每个值占 32 位；`Time64` 精确到秒以下（取值范围 [-999:59:59.999999999, 999:59:59.99999999]），每个值占 64 位。

目前这是一个实验特性，因此需要设置 `enable_time_time64_type` 才能使用：

```sql
SET enable_time_time64_type=1;
```

之后我们可以把 `now()` 的输出转换成 Time 来取出当前时间：

```sql
SELECT now()::Time;
```

```text
┌─CAST(now(), 'Time')─┐
│            13:38:25 │
└─────────────────────┘
```

或者我们想存跑步用时：

```sql
CREATE TABLE runningTimes(
  time Time64(3)
)
ORDER BY time;

INSERT INTO runningTimes VALUES ('00:07:45.143') ('00:08:02.001') ('00:07:42.001');
```

如果我们想求平均用时，目前还不能直接在 `Time` 数据类型上做（但[已经在推进](https://github.com/ClickHouse/ClickHouse/issues/82267)）。不过我们可以把时间转成 `UInt32` 做聚合，再转回来：

```sql
select avg(toUInt32(time))::Time AS avg
FROM runningTimes;
```

```text
┌──────avg─┐
│ 00:07:49 │
└──────────┘
```

## 新增系统表：codecs 与 iceberg_history

### 由 Jimmy Aguilar Mena 与 Smita Kulkarni 贡献

我们有两张新的系统表：

* `system.codecs`，提供 ClickHouse 各类压缩与加密 codec 的文档说明
* `iceberg_history`，包含 Apache Iceberg 表所有可用快照的信息。

#### system.codecs：了解压缩与加密 codec

先看看 `system.codecs` 表：

```sql
DESCRIBE system.codecs;
```

```text
┌─name───────────────────┬─type───┐
│ name                   │ String │
│ method_byte            │ UInt8  │
│ is_compression         │ UInt8  │
│ is_generic_compression │ UInt8  │
│ is_encryption          │ UInt8  │
│ is_timeseries_codec    │ UInt8  │
│ is_experimental        │ UInt8  │
│ description            │ String │
└────────────────────────┴────────┘
```

然后可以写下面这条查询，返回部分 codec 的名字与描述：

```sql
SELECT name, description
FROM system.codecs
LIMIT 3
FORMAT Vertical;
```

```text
Row 1:
──────
name:        GCD
description: Preprocessor. Greatest common divisor compression; divides values by a common divisor; effective for divisible integer sequences.

Row 2:
──────
name:        AES_128_GCM_SIV
description: Encrypts and decrypts blocks with AES-128 in GCM-SIV mode (RFC-8452).

Row 3:
──────
name:        FPC
description: High Throughput Compression of Double-Precision Floating-Point Data
```

#### system.iceberg_history：探查 Apache Iceberg 表的快照

接下来，对 Iceberg 用户来说，`system.iceberg_history` 表的结构如下：

```sql
DESCRIBE TABLE system.iceberg_history
```

```text
┌─name────────────────┬─type────────────────────┐
│ database_name       │ String                  │
│ table_name          │ String                  │
│ made_current_at     │ Nullable(DateTime64(6)) │
│ snapshot_id         │ UInt64                  │
│ parent_id           │ UInt64                  │
│ is_current_ancestor │ UInt8                   │
└─────────────────────┴─────────────────────────┘
```

之后我们就可以用 `made_current_at` 或 `snapshot_id` 写查询来做[时间旅行](https://clickhouse.com/docs/integrations/iceberg#time-travel)。

## Bloom filter 索引的优化

### 由 Delyan Kratunov 贡献

这个一行的修复，可能救了 OpenAI 的集群，也救了几个工程师的心率。

在 **GPT-4o 的图像生成**功能上线时，整个互联网正忙着把从宠物到头像的一切都变成**吉卜力风格**，OpenAI 的可观测性系统遭遇了**巨大的流量洪峰**。日志量一夜之间涨了 50%，CPU 使用率直冲云霄。

CPU 用量的元凶是什么？ClickHouse **Bloom filter** 索引代码深处一个昂贵的**除法**运算，每插入一个元素就执行一次。OpenAI 的工程师 [Delyan Kratunov](https://github.com/delyank) 发现了它，把除法换成了快速的**乘法加位移**。

结果？接近一行的改动，换来 **40% 的 CPU 用量下降**。危机解除，集群得救。而现在，多亏了 Delyan，整个社区都能在 25.6 里享受到这个修复。

![unnamed.png](https://cms.clickhouse-dev.com:1337/uploads/unnamed_954d2b807e.png)

完整故事可以读 OpenAI 的[用户故事](https://clickhouse.com/blog/why-openai-uses-clickhouse-for-petabyte-scale-observability)：他们为什么选择 ClickHouse 做这种规模的观测。

再次感谢 Delyan 和 OpenAI 团队把这个修复上游化！🌸

> 💡 **译注**：为什么「一个除法」能吃掉 40% 的 CPU？乘法指令在现代 CPU 上延迟约 3–5 个周期且可流水线化，而整数除法是 20–40 个周期起步、且通常独占除法单元。Bloom filter 的插入路径是每次写入每行都要走的**热点中的热点**——不是每秒几次，而是每行几个哈希位。代码里多半是 `hash % (num_bits / 8)` 这类「除以常数」的写法，编译器因为常量不一定是编译期常量而没法自动转成乘加，于是每行都在付除法的代价。这类修复的启示是：写入路径上任何按行执行的运算，都值得检查是否能换成移位或乘加。

## 彩蛋：用 chdig 深入 ClickHouse

### 由 Azat Khuzhin 贡献

最后但同样重要：现在每个 ClickHouse 安装包都自带一个强大的新命令行监控与诊断工具 **[chdig](https://github.com/azat/chdig)**。

你可以像启动其他 ClickHouse 工具一样启动它：`clickhouse-chdig`、`clickhouse chdig`，或者直接 `chdig`。

它是一个**类似 top 的 TUI 界面**，专为 ClickHouse 设计，能让你实时深入了解查询与服务器的行为。

下面是它能做的几件事：

* **到处都是火焰图**<br/>查看 CPU、内存与实时火焰图，理解查询性能瓶颈与内部行为，内置交互式的 speedscope 支持。

* **一眼看懂查询内部**<br/>可以跳转到查询处理器、pipeline、日志、系统表、查询计划等视图，还能一键 kill 掉跑飞的查询。

* **集群感知 + 历史回看**<br/>一次监控整个集群，或者从轮转过的 `system.*_log_*` 表的历史日志里回到过去。

想感受它怎么工作，可以看 Alexey 在发布直播里的演示（点击可在对应时间点打开录像）：
[在发布直播中查看 chdig 演示](https://www.youtube.com/live/_9IBOM3pR4U?si=6vwnZ2Gji97gVydX&t=2233)

## 夏日彩蛋：CoalescingMergeTree 表引擎

### 由 Konstantin Vedernikov 贡献

这篇文章有点太长了，所以我们给 [CoalescingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/coalescingmergetree) 单独开了个专题。这是一个新的 MergeTree 引擎，在后台 merge 时把稀疏更新物理合并落地，非常适合 IoT 状态、用户画像等场景。

[阅读完整的夏日彩蛋发布博文](https://clickhouse.com/blog/clickhouse-25-6-coalescingmergetree)。

## 总结

- **单快照是正确性修复而非性能特性**：`enable_shared_storage_snapshot_in_query = 1` 让子查询、CTE 共享同一快照，代价是查询期间旧 part 无法回收，长查询会推迟磁盘空间释放。
- **多投影裁剪的前提是先改成 `_part_offset` 式投影**：只有把投影从「存完整列」改成「只存排序键 + `_part_offset`」，才能既省存储又让多个投影同时参与裁剪。
- **裁剪粒度仍是 part 级**：官方明确说明 granule 级裁剪尚未支持，所以 part 越大、数据越稀疏，收益越有限；配合 `index_granularity = 1` 的演示只是为了把机制讲清楚，不代表生产配置。
- **Parquet 的 JSON 会被直接还原**：带 `JSON` 逻辑注解的列在 25.6 里读成 `JSON` 而不是 `Nullable(String)`，依赖旧类型的下游逻辑（比如按字符串做 `LIKE`）需要重新验证。
- **`Time` / `Time64` 仍是实验特性**：聚合函数尚不支持，要用 `toUInt32()` / `toUInt64()` 中转，且必须显式打开 `enable_time_time64_type`。
- **两个实用附赠**：`system.codecs` 把 codec 的适用场景变成了可查询的文档（不必再翻源码），`system.iceberg_history` 为 Iceberg 时间旅行提供了快照清单。
