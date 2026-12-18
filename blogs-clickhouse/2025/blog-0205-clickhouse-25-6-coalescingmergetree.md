# ClickHouse 25.6 夏季彩蛋：CoalescingMergeTree 表引擎

> 原文标题：ClickHouse 25.6 summer bonus: CoalescingMergeTree table engine
> 原文链接：https://clickhouse.com/blog/clickhouse-25-6-coalescingmergetree
> 发布日期：2025-07-14

---

## 核心要点

- CoalescingMergeTree 是 MergeTree 家族的新成员，在**后台 merge** 时把同一排序键的多条稀疏记录按列合并，每列只保留最新的非 NULL 值，从而在磁盘上就把行数压下来。
- 它解决的问题是"每次更新只改一两列"的高吞吐写入：不需要 `UPDATE` 去定位并重写整行，只要把新字段 `INSERT` 进来。
- 按 VIN 举例，5 次插入把电池、GPS、固件、温度、速度分散在不同行里，合并后每辆车只剩一行完整状态；旧 part 自动变 inactive 并被删除。
- **"最新"由插入顺序决定，而不是时间戳列**：merge 时用的是被合并 part 的物理落盘顺序，取最近写入 part 里那条适用行的值。所以用 `argMax()` 查询时必须自己带上 `last_update` 这类时间戳。
- 查询有两条路：读未合并完的数据用 `GROUP BY vin + argMax(...)`；不想聚合时用 `FINAL`，它在查询期在内存里套用同一套合并逻辑，`last_update` 因此变成可选。
- 推荐**双表模式**：普通 MergeTree 存原始事件流保留全历史，CoalescingMergeTree（通常经物化视图写入）存收敛后的最新状态，兼顾审计与查询效率。

## 导读

这是一篇针对单个特性的专题短文，作为 25.6 发布说明的"夏季彩蛋"单独成篇。它回答的问题是：当 IoT 设备把状态拆成一条条只改一两列的稀疏写入时，怎么在不牺牲完整性的前提下把行数收下来。答案是新增一个 MergeTree 变体，把"按列取最新非 NULL 值"这件事从查询期搬到 merge 期。文章给了完整的建表语句、五次插入的执行示例、`argMax` 与 `FINAL` 两种读法，以及一个容易踩的坑——这里的"最新"看的是写入顺序而不是时间戳。

我们这篇 [ClickHouse 25.6 发布说明](https://clickhouse.com/blog/clickhouse-release-25-06)本来已经很满了，但看来我们还有一个很酷的新特性留在冰箱里忘了拿出来。😎

所以这是给你的**夏季彩蛋博客**，正好赶上你的海滩读物：专门讲讲 CoalescingMergeTree，一个全新的表引擎，用来收敛稀疏更新、减少行数，同时不牺牲保真度。

如果你是那种涂防晒霜间隙还要刷一眼 ClickHouse 更新的人，这篇就是为你写的。🏖️

我们开始吧。

## CoalescingMergeTree 表引擎

### 由 Konstantin Vedernikov 贡献

[MergeTree 表引擎家族](https://clickhouse.com/docs/engines/table-engines/mergetree-family)不是每天都有新成员，所以每次有，都值得专门写一篇来庆祝。

最新的成员是 [CoalescingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/coalescingmergetree)，它会随时间逐步收敛稀疏记录，特别适用于这些场景：

- 你希望高效地只保留每个实体最完整的那一版。
- 你可以接受在 merge 期间完成的、落盘层面的最终收敛。
- 你想避免整行覆盖（比如用 ReplacingMergeTree 那样），只想把缺失的值补上。

一个很好的例子：**IoT 设备状态或配置快照**。（想想车队可观测性，比如 [Tesla](https://clickhouse.com/blog/how-tesla-built-quadrillion-scale-observability-platform-on-clickhouse)。）

在现代联网车辆（比如电动车）里，遥测更新是分散在各个子系统中的：

- 电池上报它的电量
- GPS 模块发送位置
- 软件更新器上报固件版本
- 传感器周期性更新温度与速度

我们想用 CoalescingMergeTree 把这些增量的、稀疏的更新合并成一份每车的完整视图。

### 表定义

```sql
CREATE TABLE electric_vehicle_state
(
    vin String, -- vehicle identification number
    last_update DateTime64 Materialized now64(), -- optional (used with argMax)
    battery_level Nullable(UInt8), -- in %
    lat Nullable(Float64), -- latitude (°)
    lon Nullable(Float64), -- longitude (°)
    firmware_version Nullable(String),
    cabin_temperature Nullable(Float32), -- in °C
    speed_kmh Nullable(Float32) -- from sensor
)
ENGINE = CoalescingMergeTree
ORDER BY vin;
```

### 插入示例

```sql
-- ① Initial battery and firmware readings
INSERT INTO electric_vehicle_state VALUES
('5YJ3E1EA7KF000001', 82, NULL, NULL, '2024.14.5', NULL, NULL);

-- ② GPS reports in later
INSERT INTO electric_vehicle_state VALUES
('5YJ3E1EA7KF000001', NULL, 37.7749, -122.4194, NULL, NULL, NULL);

-- ③ Sensor update: temperature + speed
INSERT INTO electric_vehicle_state VALUES
('5YJ3E1EA7KF000001', NULL, NULL, NULL, NULL, 22.5, 67.3);

-- ④ Battery drops to 78%
INSERT INTO electric_vehicle_state VALUES
('5YJ3E1EA7KF000001', 78, NULL, NULL, NULL, NULL, NULL);

-- ⑤ Another car, initial firmware and temp readings
INSERT INTO electric_vehicle_state VALUES
('5YJ3E1EA7KF000099', NULL, NULL, NULL, '2024.14.5', 19.2, NULL);
```

### 为什么不直接用 UPDATE？

在很多数据库里，处理这类状态变更会涉及更新已有的那一行——比如发一条 `UPDATE` 去设置最新的温度或固件版本。ClickHouse 本身**确实**支持快速、频繁的单行 `UPDATE`（可以看我们在最近的 [Open House 2025 用户大会](https://clickhouse.com/openhouse) 上的那条更新（双关）[视频](https://youtu.be/UN0RM56uiFI?si=9TgYbUZWYe1ZzTTm)），对某些负载来说它们完全可行。

但在高吞吐的 IoT 场景里，这种模式效率不高：`UPDATE` 需要先定位到有上一状态的那一行、重写它，而且经常要锁住或重写超出必要范围的数据。

ClickHouse 鼓励一种更简单的、只追加的模型：新字段到了就插进来。CoalescingMergeTree 在此基础上又往前走了一步——让引擎在后台 merge 期间，自动把这些稀疏插入收敛成一条完整、紧凑的记录（下面会深入讲）。对于更新频繁但只更新部分字段的高摄入、高基数场景，它更合适。

> ClickHouse 对写入负载做了特别优化：[插入是完全隔离的](https://clickhouse.com/docs/concepts/why-clickhouse-is-so-fast#storage-layer-concurrent-inserts-are-isolated-from-each-other)，并行执行互不干扰，并且全速落盘，因为没有需要加锁或更新的全局结构（比如全局 B++ 索引）。插入之所以保持轻量，是因为把额外的工作——比如记录收敛——[推迟到了后台 merge](https://clickhouse.com/docs/concepts/why-clickhouse-is-so-fast#storage-layer-merge-time-computation)。
>
> 这套架构支撑极高的摄入吞吐；在某次生产部署中，ClickHouse 在内存与 CPU 使用稳定情况下持续做到[每秒超过 10 亿行](https://clickhouse.com/blog/how-tesla-built-quadrillion-scale-observability-platform-on-clickhouse#proving-the-system-at-scale)。

### 问题所在：上万亿行

在大规模 IoT 部署中，数据从成千上万（甚至上百万）台设备源源不断地到来。每次更新通常只改一两个字段，结果就是产生了大量充满稀疏、冗余行的大表。

要还原每台设备的最新完整状态，你得为每一列取出最近的非 NULL 值。ClickHouse 已经能用 [argMax()](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/argmax) 聚合函数做到这一点，**即使表用的是普通 MergeTree 引擎也可以**。

下面是经过几次稀疏更新后 `electric_vehicle_state` 表的当前内容（假设还没有发生 part merge，稍后我们会解释这一点）。`last_update` 的时间戳为简洁起见做了截断：

```sql
SELECT
    vin,
    right(toString(last_update), 12) AS last_update,
    battery_level AS batt,
    lat,
    lon,
    firmware_version AS fw,
    cabin_temperature AS temp,
    speed_kmh AS speed
FROM electric_vehicle_state
ORDER BY vin ASC;
```

```text
┌─vin───────────────┬─last_update──┬─batt─┬─────lat─┬───────lon─┬─fw────────┬─temp─┬─speed─┐
│ 5YJ3E1EA7KF000001 │ 10:41:37.731 │   82 │    ᴺᵁᴸᴸ │      ᴺᵁᴸᴸ │ 2024.14.5 │ ᴺᵁᴸᴸ │  ᴺᵁᴸᴸ │
│ 5YJ3E1EA7KF000001 │ 10:41:37.734 │ ᴺᵁᴸᴸ │ 37.7749 │ -122.4194 │ ᴺᵁᴸᴸ      │ ᴺᵁᴸᴸ │  ᴺᵁᴸᴸ │
│ 5YJ3E1EA7KF000001 │ 10:41:37.737 │ ᴺᵁᴸᴸ │    ᴺᵁᴸᴸ │      ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ      │ 22.5 │  67.3 │
│ 5YJ3E1EA7KF000001 │ 10:41:37.739 │   78 │    ᴺᵁᴸᴸ │      ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ      │ ᴺᵁᴸᴸ │  ᴺᵁᴸᴸ │
│ 5YJ3E1EA7KF000099 │ 10:41:37.742 │ ᴺᵁᴸᴸ │    ᴺᵁᴸᴸ │      ᴺᵁᴸᴸ │ 2024.14.5 │ 19.2 │  ᴺᵁᴸᴸ │
└───────────────────┴──────────────┴──────┴─────────┴───────────┴───────────┴──────┴───────┘
```

而下面是用 `argMax()` 查询**每台设备最新状态**的写法：

```sql
SELECT
    vin,
    argMax(battery_level, last_update) AS batt,
    argMax(lat, last_update) AS lat,
    argMax(lon, last_update) AS lon,
    argMax(firmware_version, last_update) AS fw,
    argMax(cabin_temperature, last_update) AS temp,
    argMax(speed_kmh, last_update) AS speed
FROM electric_vehicle_state
GROUP BY vin
ORDER BY vin;
```

```text
┌─vin───────────────┬─batt─┬─────lat─┬───────lon─┬─fw────────┬─temp─┬─speed─┐
│ 5YJ3E1EA7KF000001 │   78 │ 37.7749 │ -122.4194 │ 2024.14.5 │ 22.5 │  67.3 │
│ 5YJ3E1EA7KF000099 │ ᴺᵁᴸᴸ │    ᴺᵁᴸᴸ │      ᴺᵁᴸᴸ │ 2024.14.5 │ 19.2 │  ᴺᵁᴸᴸ │
└───────────────────┴──────┴─────────┴───────────┴───────────┴──────┴───────┘
```

> **argMax 在这里好用，是因为它只保留每列最新的非 NULL 值。**
>
> 具体来说，`argMax(x, t)` 返回的是 `t` 最大的那一行里的 `x` 值（比如时间戳最新），**并且要求该行的 x 不为 NULL**。如果存在 `t` 更大的行，但那些行里 x 是 NULL，它们会被跳过。

但仅靠普通 MergeTree 加 `argMax()` 意味着：

- 所有行都必须被扫描
- 每次查询都要即时计算聚合

这在规模上去以后会变得低效，尤其是当表增长到数十亿甚至上万亿行时。

### CoalescingMergeTree 为什么有用

用 CoalescingMergeTree，ClickHouse 会物理上把拥有相同排序键（比如 VIN）的行合并在一起。在[后台 part merge](https://clickhouse.com/docs/merges) 期间，它每列只保留最新的非 NULL 值，实际上是在**磁盘上**预先聚合了状态：

![CoalescingMergeTree 的收敛过程：各子系统稀疏插入产生多个 part，后台 merge 按排序键归并、每列取最新非 NULL 值，最终只剩一个包含每车完整状态的 part。](/images/posts/clickhouse/blog-0205-clickhouse-25-6-coalescingmergetree/01-flow.svg)

上图展示了来自不同子系统（电池、GPS、传感器）的稀疏更新如何被 CoalescingMergeTree 逐步合并成一条收敛后的状态。每次更新只改动一部分列，ClickHouse 在后台 merge 时自动把共享同一排序键（本例中的 `vin`）的行合并起来，形成每辆车最新的完整状态。

我们画出了七个 [data part](https://clickhouse.com/docs/parts)：原始插入（①–④）、中间合并出的 part（⑤、⑥），以及最终活跃的 part ⑦。合并之后，part ①–⑥ 变为 inactive 并被自动删除。现在所有查询都在这个单一的、紧凑的 part ⑦ 上高效执行。

> **注意：**这里所谓"最新"，**不是**由行上的时间戳列决定的，而是由行的**插入顺序**决定的。merge 期间，`CoalescingMergeTree` 使用被合并 part 中行在**磁盘上的物理顺序**。对每一列，它为给定排序键保留最新的非 NULL 值，其中"最新"指的是在被合并的 part 里、**最近写入的那个 part** 中最后一条（也就是最新一条）适用行的值。
>
> 举例来说，在上面的图里，part ①–⑦ 是按写入顺序展示的，① 最早、⑦ 最晚。

这大幅减少：

- 每台设备的行数
- 查询期间扫描的数据量

### 读取最新状态：argMax 还是 FINAL

在 IoT 这类高摄入场景里，**后台 merge 永远处于落后状态**（也就是说 merge 一直在跑，但插入速度更快，可以理解为一个滞后的收敛窗口）。

**为了在这种情况下保持准确性**，我们仍然使用 `GROUP BY` 和 `argMax()`，只是现在行数少得多，因为后台 merge 已经完成了大部分收敛工作。

> （在上面的图里，为了清晰我们省略了 `last_update` 列。它对 CoalescingMergeTree 的合并逻辑不起任何作用。和其他所有列一样，它在 merge 期间也会被自动保留最新的非 NULL 值。但如果你在查询里用 `argMax()`，那就需要一个像 `last_update` 这样的时间戳，来判断查询时刻哪一行算"最新"。）

```sql
SELECT
    vin,
    argMax(battery_level, last_update) AS batt,
    argMax(lat, last_update) AS lat,
    argMax(lon, last_update) AS lon,
    argMax(firmware_version, last_update) AS fw,
    argMax(cabin_temperature, last_update) AS temp,
    argMax(speed_kmh, last_update) AS speed
FROM electric_vehicle_state
GROUP BY vin
ORDER BY vin;
```

```text
┌─vin───────────────┬─batt─┬─────lat─┬───────lon─┬─fw────────┬─temp─┬─speed─┐
│ 5YJ3E1EA7KF000001 │   78 │ 37.7749 │ -122.4194 │ 2024.14.5 │ 22.5 │  67.3 │
│ 5YJ3E1EA7KF000099 │ ᴺᵁᴸᴸ │    ᴺᵁᴸᴸ │      ᴺᵁᴸᴸ │ 2024.14.5 │ 19.2 │  ᴺᵁᴸᴸ │
└───────────────────┴──────┴─────────┴───────────┴───────────┴──────┴───────┘
```

为了完整起见再补一句：如果所有 part 都已完全合并、并且没有新行插入，那么不带 `GROUP BY` 的简单 `SELECT *` 就够了：

```sql
OPTIMIZE TABLE electric_vehicle_state FINAL; -- force merge all parts into a single part

SELECT -- select from the fully consolidated, merged part
    vin,
    battery_level AS batt,
    lat AS lat,
    lon AS lon,
    firmware_version AS fw,
    cabin_temperature AS temp,
    speed_kmh AS speed
FROM electric_vehicle_state
ORDER BY vin;
```

```text
┌─vin───────────────┬─batt─┬─────lat─┬───────lon─┬─fw────────┬─temp─┬─speed─┐
│ 5YJ3E1EA7KF000001 │   78 │ 37.7749 │ -122.4194 │ 2024.14.5 │ 22.5 │  67.3 │
│ 5YJ3E1EA7KF000099 │ ᴺᵁᴸᴸ │    ᴺᵁᴸᴸ │      ᴺᵁᴸᴸ │ 2024.14.5 │ 19.2 │  ᴺᵁᴸᴸ │
└───────────────────┴──────┴─────────┴───────────┴───────────┴──────┴───────┘
```

**另一种做法：在更新源源不断的场景里**，你可以用 `FINAL` 修饰符，把 CoalescingMergeTree 的合并逻辑（就是上面图里讲的那套）**临时性**地套用一遍，从而避免在查询时做聚合。这不会在磁盘上进行真正的合并——它在内存中把查询开始那一刻所有相关 part 合并一遍，产出完整收敛后的行，不需要 `GROUP BY` 或 `argMax()`：

```sql
SELECT
    vin,
    battery_level AS batt,
    lat AS lat,
    lon AS lon,
    firmware_version AS fw,
    cabin_temperature AS temp,
    speed_kmh AS speed
FROM electric_vehicle_state FINAL
ORDER BY vin;
```

```text
┌─vin───────────────┬─batt─┬─────lat─┬───────lon─┬─fw────────┬─temp─┬─speed─┐
│ 5YJ3E1EA7KF000001 │   78 │ 37.7749 │ -122.4194 │ 2024.14.5 │ 22.5 │  67.3 │
│ 5YJ3E1EA7KF000099 │ ᴺᵁᴸᴸ │    ᴺᵁᴸᴸ │      ᴺᵁᴸᴸ │ 2024.14.5 │ 19.2 │  ᴺᵁᴸᴸ │
└───────────────────┴──────┴─────────┴───────────┴───────────┴──────┴───────┘
```

> **注意：**查询里带了 `FINAL` 修饰符后，表上的 `last_update` 字段就变成可选的了，因为 `FINAL` 在查询时套用的是 CoalescingMergeTree 的**自有合并逻辑**。那套逻辑判断新旧依据的是行的**插入顺序**，而不是时间戳列。
>
> 不过，如果你不用 `FINAL`、而是依赖 `argMax()` 来查询，那么在 part 尚未完全合并时，仍然需要一个像 `last_update` 这样的时间戳，才能在查询时刻正确找出最新的非 NULL 值——因为在这种状态下，查询引擎没法直接拿到 data part 的写入时间或物理行号来可靠推断插入顺序。

### 推荐的存储模式：raw 表 + coalesced 表

我们建议把 CoalescingMergeTree 和一张普通 MergeTree 表配合使用（通常通过[物化视图](https://clickhouse.com/docs/materialized-views)）：

- 用 MergeTree 表存原始事件流，保留每辆车或每台设备所有上报更新的完整历史。

- 用 CoalescingMergeTree 表存收敛后的视图，比如每辆车的最新已知状态，非常适合仪表盘、定期报表或分析查询。

这种双表模式既能保留全部细粒度数据，又能享受物理行收敛带来的效率。它还提供一层安全网：如果排序键不能唯一标识每个事件，raw 表仍然保留着完整记录，可用于恢复或重处理。

> 💡 **译注**：这里"排序键不能唯一标识事件"的情况比想象中常见。CoalescingMergeTree 的合并单位是排序键，所以两个本应独立的事件如果碰撞到同一个键，就会被 merge 逻辑当成"同一实体的两次部分更新"而粘成一行。比如把 `(vin)` 当键，但同一辆车在同一秒上报了两条互斥的状态（充电中 / 行驶中），合并后只会剩下一条。用上 `(vin, toStartOfHour(ts))` 这类复合键可以缓解，但真正的兜底还是 raw 表——这也是为什么作者把"双表"写成推荐模式而不是可选项。

### 更多用例

除了 IoT 快照，凡是稀疏的、只追加的更新逐步丰富一条记录的场景，CoalescingMergeTree 都有用。例如：

- **用户画像补全**——email、phone、location 这类字段随用户交互逐步被填上。

- **安全审计轨迹**——事件慢慢补上上下文（比如操作者身份、受影响的系统）。

- **维表延迟到达的 ETL 管道**——补全步骤逐步填充缺失字段。

- **患者健康记录**——化验结果、医生笔记和生命体征在不同时间从不同系统到达。

- **广告或活动追踪**——曝光和点击在不同时间从不同系统到达。

- **客服工单**——随着更多信息被收集（严重程度、处理结论），工单在演进。

在所有这些场景里，CoalescingMergeTree 都能在不牺牲完整性的前提下降低存储成本和查询延迟。

## 好了，回到你原定的夏天

现在 ClickHouse 知识刷新完了，该去刷新一下你自己了。

你回来的时候我们还在这里。🏖️🍹

夏天快乐，查询快乐！

---

## 总结

- **合并发生在 merge，不在写入。** 插入路径没有任何额外负担，收敛的代价摊到后台 merge 上；这也意味着刚写入的数据还没收敛，读的时候仍要看得到中间状态。
- **"最新"的定义是陷阱所在。** 引擎按 part 的写入顺序 + 行在 part 内的物理顺序判定新旧，完全不看你的时间戳列。所以只要查询方式不是 `FINAL`，就得自己带一个单调递增的列给 `argMax()` 用。
- **三种读法，按场景选。** 数据量不大且已 `OPTIMIZE ... FINAL` 过：直接 `SELECT`；有持续写入但仍想省聚合开销：`SELECT ... FINAL`（内存里合并，代价随 part 数上升）；均衡之选：`GROUP BY key + argMax(col, ts)`。
- **不要用 CoalescingMergeTree 当唯一存储。** 排序键碰撞会静默丢事件，推荐 raw MergeTree + 物化视图写 coalesced 表的双表结构。
- **它替代的是 ReplacingMergeTree 的"整行覆盖"语义。** Replacing 保留整行（后写覆盖先写），Coalescing 是逐列"补空"，所以更适合字段各自独立到达的场景。
- 一句话：把"每列的最后一个非 NULL 值"从一条 SQL 语义变成一种存储布局，换来的就是磁盘上行数与扫描量的数量级下降。
