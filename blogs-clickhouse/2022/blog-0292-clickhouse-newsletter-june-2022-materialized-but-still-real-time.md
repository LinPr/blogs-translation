# ClickHouse 2022 年 6 月简报：物化了，但依然是实时

> 原文标题：ClickHouse Newsletter June 2022: Materialized, but still real-time
> 原文链接：https://clickhouse.com/blog/clickhouse-newsletter-june-2022-materialized-but-still-real-time
> 发布日期：2022-07-11

---

## 核心要点

- v22.5 把内存超配（memory overcommit）改为默认开启，软/硬两档上限让同一实例能同时跑差异极大的查询，旧的 `max_memory_usage` 已从默认设置里移除。
- 并行哈希连接（`join_algorithm = 'parallel_hash'`）把一次 join 拆成多个 block 并行执行，大 join 上最高可减少 80% 以上的查询耗时。
- `GROUP BY` 新增 `GROUPING SETS` 修饰符，可按任意列组合聚合，配合已有的 `WITH TOTALS` / `WITH ROLLUP` / `WITH CUBE`。
- ClickHouse 切到更新版 BoringSSL 模块，现已符合 FIPS 合规要求。
- 本月查询的核心是用「15 分钟预聚合物化视图 + 最近一段原始数据」`UNION ALL` 拼出任意时间点的快照，在 2 亿行数据集上把查询时间降低 98%。
- `argMax(arg, val)` 是补齐不完整时序数据的常用手段：对每列取最近的观测值。

## 导读

这是一篇把「不完整时序数据怎么查」讲得很具体的技术月报。金融 tick 或传感器数据往往写不满每一行——开盘价一整天不变、设备可能掉线、字段可能缺失，要看某个时刻的完整快照就得往前回溯。朴素做法是对每个指标写一个 `argMax(col, timestamp)`，但它在每个设备上都要全扫。文中给出的解法是把物化视图的预聚合与原始数据的实时部分用 `UNION ALL` 拼起来：历史交给 15 分钟粒度的 `AggregatingMergeTree`，边界那一段回原始表补，从而兼得性能与「任意时间点可查」的灵活性。

---

欢迎来到北半球的夏天，也欢迎收下你每月一份的 ClickHouse 好料。另外，我们常规的 5 月版本给跑大内存消耗负载的用户带来了新特性，我们聊聊如何查询不完整的时序数据，最后还准备了一些阅读材料，方便你在花园或阳台上享受。

## **即将举行的活动**

在日历上标好这件事：

**ClickHouse v22.6 发布网络研讨会**
 * **_时间？_** 6 月 16 日（周四）9 am PDT / 5 pm GMT
 * **_怎么参加？_** 在[这里](https://clickhouse.com/company/events/v22-6-release-webinar/)注册。

## **ClickHouse v22.5**

我们常规的 5 月版本里有什么：

1. **内存超配（Memory Overcommit）** [在 22.2 版本里](https://clickhouse.com/blog/clickhouse-22-2-released/)我们把它作为实验性特性发布。它由软上限和硬上限两部分组成，允许查询在可能时突破软上限，从而更容易在同一台 ClickHouse 上跑差异极大的查询。在 22.5 里内存超配[已默认开启](https://github.com/ClickHouse/ClickHouse/pull/35921)，旧的 `max_memory_usage` 设置已从默认设置中移除。
2. **[并行哈希连接](https://github.com/ClickHouse/ClickHouse/pull/36415)** 一种新的 join 类型，把一次 join 拆成多个 block 并行执行。这对大 join 特别有用，高并行度可以把查询执行时间缩短 80% 以上。用 `join_algorithm = 'parallel_hash'` 在你自己的 join 查询上试试。
3. **[Grouping sets](https://github.com/ClickHouse/ClickHouse/pull/33631)** `GROUP BY` 多了一个修饰符 `GROUPING SETS`，允许你按任意列组合聚合。顺便问一句，你知道已有的修饰符 `WITH TOTALS`、`WITH ROLLUP` 和 `WITH CUBE` 吗？
4. **FIPS** 我们[切换](https://github.com/ClickHouse/ClickHouse/pull/35914)到了更新版的 BoringSSL 模块，ClickHouse 现在符合 FIPS 要求！
5. 最后，我们还加了一个新设置，打开它会导致「不可避免、无法回避、致命且危及生命的性能退化」。这个设置是什么就留给你自己发现了。不要在生产环境用。

看看[发布网络研讨会的幻灯片](https://presentations.clickhouse.com/release_22.5/)、[录像](https://youtu.be/jkXmXrmjaKQ?t=469)，然后请升级（除非你想留在 LTS 版本上）。

## **本月查询：物化了，但依然是实时**

ClickHouse 常被用来存高频时序数据。比如金融 tick 数据（股票、债券、加密货币等的价格）或传感器数据。

这类数据的一个特点是：要得到完整准确的图景，往往需要往回看得足够远。例如，一条股票的 tick 记录并不会包含在财经网站或手机 App 上展示实时行情所需的全部信息——通常至少需要当前价格、最近的开盘价、最低/最高价、52 周最低/最高价以及成交量。原因很多，但主要是因为其中大量数据并不变化——开盘价一整天都一样，没必要把它写进每一条记录。

类似地，一个 IoT 设备或传感器可能上报多种指标，例如不同位置的几个温度值、压力、电压、流量等等。这类数据在某个时刻往往是**不完整**的——数据迟到、设备临时或永久离线、并非所有信息时时刻刻都在被测量，等等。

为了仍然能用 ClickHouse 得到准确的数据图景，常常需要采用「时间点查询」（point-in-time query），从一个给定的时间戳开始——这个时间戳可以是当前时间，也可以是过去某个有意义的时间点。在 ClickHouse 里，写「为以独立列存储的不同指标找出最近值」这类查询的常见做法是用 `argMax(arg, val)` 函数。对给定的 `val` 列，它会找出最大值并返回对应的 `arg` 列。在时序数据集上，写出来就类似 `argMax(temp, timestamp)`，找出最近一次温度读数。

因为像阈值告警触发这类高频查询往往不只看一列，查询最终常常长这样：

```
SELECT device_id, timestamp,
	argMax(temp1, timestamp),
	argMax(pressure, timestamp),
	argMax(flowRate, timestamp)
FROM readings
WHERE device_id IN (<list_of_devices>)
GROUP BY device_id
```

结果发现，这是一条非常昂贵的查询！对每个 `device_id` 和每个 `argMax` 函数，ClickHouse 都需要扫描所有记录直到找到最近的那个值。

加速这类查询的常见做法是用物化视图，为给定时间段预聚合所有设备的最新值。然而，这只在所有指标都事先已知（永远不加新列）的情况下才管用，而且它会降低数据粒度，导致无法再对任意时间戳做准确的时间点查询。替代方案是把两者结合起来，既能拿到物化视图的性能提升，又保留查询原始数据的灵活性。思路是：生成一个物化视图并用它查询全部历史数据，但把它与截至最近请求时间戳的实时数据合并。

先创建一张汇总表，让物化视图把数据的 15 分钟汇总写进去（也可以用其它合适的间隔，比如 5 分钟或 1 小时）：

```
CREATE TABLE readings_15min
	device_id LowCardinality(String),
	timestamp_start DateTime64,
	temp AggregateFunction(argMax, Nullable(Float64), DateTime64),
	pressure AggregateFunction(argMax, Nullable(Float64), DateTime64),
	flowRate AggregateFunction(argMax, Nullable(Float64), DateTime64)
ENGINE = AggregatingMergeTree
ORDER BY (timestamp_start, device_id)
```

创建物化视图：

```
CREATE MATERIALIZED VIEW readings_mv TO readings_15min
AS SELECT toStartOfFifteenMinutes(timestamp) AS timestamp_start,
	device_id,
	argMaxState(temp, timestamp) AS temp,
	argMaxState(pressure, timestamp) AS pressure,
	argMaxState(flowRate, timestamp) AS flowRate
FROM readings
GROUP BY device_id, toStartOfFifteenMinutes(timestamp)
```

查询时，把物化视图的数据与原始数据中最近的一段合并，在最终聚合里把结果合并起来得到正确答案：

```
WITH '2022-06-06 15:02:00'::DateTime64 as point_in_time
SELECT
	device_id,
	argMax(temp, timestamp_outer) as temp,
	argMax(pressure, timestamp_outer) as pressure,
	argMax(flowRate, timestamp_outer) as flowRate
FROM
	(SELECT max(timestamp_start) as timestamp_outer,
       device_id,
       argMaxMerge(temp) as temp,
       argMaxMerge(pressure) as pressure,
       argMaxMerge(flowRate) as flowRate
	FROM readings_15min
	WHERE timestamp_start <= toStartOfFifteenMinute(point_in_time)
	GROUP BY device_id
	UNION ALL
	SELECT max(timestamp) as timestamp_outer,
		device_id
		argMax(temp, timestamp) as temp,
		argMax(pressure, timestamp) as pressure,
		argMax(flowRate, timestamp) as flowRate
	FROM readings
	WHERE timestamp BETWEEN toStartOfFifteenMinute(point_in_time) AND point_in_time
	GROUP BY device_id)
GROUP BY device_id
```

注意 `UNION ALL` 子句把两张表的值合到了一起，以及两个互相补位的 `WHERE` 条件。

在最近一次针对 2 亿多行数据集的测试中，这个做法把查询时间降低了 98%！


> 💡 **译注**：这套方案能成立的前提是「`argMax` 可结合」。`argMaxState` / `argMaxMerge` 让每个 15 分钟桶只保留一个 `(值, 时间戳)` 的状态，桶与桶之间再取最大时间戳就等价于对原始行做 `argMax`——也就是说聚合是**半群**的，可以先分桶再合并，结果不变。两个 `WHERE` 条件的边界关系同样关键：物化视图取 `timestamp_start <= 窗口起点`（覆盖已闭合的桶），原始表取 `BETWEEN 窗口起点 AND point_in_time`（覆盖尚未闭合的那个桶），两段在时间上首尾相接且不重叠，所以不会重复计算也不会漏行。反过来说，如果指标集合会动态新增列，或者需要按任意维度下钻，这套预聚合就退化回「只有你预设的那些列可用」——灵活性是用固定的物化视图结构换来的。

## 阅读角

我们最近在读：

1. 我们在新的 AWS Graviton 3 机器上给 ClickHouse 做了基准测试——结果很惊人，[看看吧](https://twitter.com/ClickHouseDB/status/1529200554601234434)。
2. [ClickHouse 鲜为人知的特性](https://pradeepchhetri.xyz/clickhouselesserknownfeatures/)：用无头 ClickHouse 做数据转换、用户自定义函数、直接查询文件与其它数据库、数据匿名化，以及其它很酷的内建特性。
3. ClickHouse 的[活跃 committer 数（349）](https://twitter.com/SemenovBv/status/1522596825227837442)超过其它任何开源数据库！
4. ClickHouse Inc. CEO Aaron Katz 在 dbt 的「The Analytics Engineering Podcast」上[做了分享](https://open.spotify.com/episode/15rg6lA4HIADLMHvBJ3SGo)。
5. [Apache SeaTunnel](https://seatunnel.apache.org/)，一个高性能数据集成框架，新增了用 clickhouse-local 在服务端之外生成 ClickHouse 数据文件的支持，并写了[这篇](https://developpaper.com/how-to-realize-10-billion-level-data-synchronization-based-on-clickhouse-of-seatunnel/)文章。
6. Yugabyte [写了](https://blog.yugabyte.com/change-data-capture-cdc-yugabytedb-clickhouse/)如何用 Debezium 和 Kafka 把变更数据捕获（CDC）流写进 ClickHouse。
7. [ClickHouse 新采纳者](https://clickhouse.com/docs/en/introduction/adopters/)**：**这个月阵容很大！欢迎 [Uptrace](https://uptrace.dev/open-source/)、[Luabase](https://luabase.com/)、[June](https://www.june.so/)、[PoeticMetric](https://www.poeticmetric.com/)、[WebGazer](https://www.webgazer.io/)、[GraphQL Hive](https://graphql-hive.com/)、[Xenoss](https://xenoss.io/)、[ClickVisual](https://clickvisual.gocn.vip/)、[G-Core Labs](https://gcorelabs.com/)、[TeamApt](https://www.teamapt.com/) 和 [QuickCheck](https://quickcheck.ng/)。也把你自己加进去吧！

感谢阅读。下个月见！

ClickHouse 团队

图片：由 [Maxim Hopman](https://unsplash.com/@nampoh?utm_source=unsplash&utm_medium=referral&utm_content=creditCopyText) 拍摄，来自 [Unsplash](https://unsplash.com/?utm_source=unsplash&utm_medium=referral&utm_content=creditCopyText)

---

## 总结

- **内存超配转正意味着配置方式变了**：`max_memory_usage` 已从默认设置里移除，过去靠它硬性限制单查询内存的部署需要按软/硬两档上限重新规划。
- **`parallel_hash` 值得在慢 join 上先试一把**：它不改语义、只改执行方式，大 join 上减少 80% 以上耗时的收益足够直接，属于低风险调优项。
- **时间点查询的通用模式是「预聚合 + 尾段补算」**：预聚合负责历史吞吐，原始表负责恢复到任意时间戳的精度，两者用互不重叠的时间区间拼接。
- **是否可用取决于两个前提**：指标集合封闭（不加新列）、聚合函数可合并（用 `-State` / `-Merge` 家族）。任一前提被破坏，就得退回原始表查询。
- **98% 的提升是特定数据集上的结果**，并不是普适常数：收益大小取决于预聚合能把需要扫描的行数压缩多少，以及目标时间点距最近一个闭合桶有多远。
- **`argMax` 是补不完整时序数据的基础工具**：理解「取最大时间戳对应的值」这个语义，比记住某个具体查询模板更有用。
