# 能 Join 就 Join：ClickHouse vs. Databricks vs. Snowflake（第二部分）

> 原文标题：Join me if you can: ClickHouse vs. Databricks vs. Snowflake - Part 2
> 原文链接：https://clickhouse.com/blog/join-me-if-you-can-clickhouse-vs-databricks-snowflake-part-2
> 发布日期：2026-04-17
> 原文作者：Al Brown and Tom Schreiber

---

## 核心要点

- 在 ClickHouse Cloud 里把 JOIN 换成内存字典之后，17 条 join 密集型查询中最好的结果提升到 **6.6 倍**（Q10，8 节点从 89.44s 降到 13.84s），成本最多下降 **60%** 以上。
- 改写量极小：只需要把 `JOIN dim_xxx` 换成 `dictGet('db.dict_xxx', '列', key)`，基准 SQL 的其余部分一字不改，也不需要重灌数据、不改表结构。
- 两类维度表各用一种 layout：`location_id` 这类字符串等值查找用 `complex_key_hashed`；产品表那种「按键 + 时间区间」的查找用 `COMPLEX_KEY_RANGE_HASHED` 配合 `RANGE(MIN from_date MAX to_date)`。
- 全量 17 条查询的总耗时：2 节点 251.05s → 133.78s（1.9×）、4 节点 182.38s → 71.54s（2.5×，成本 $0.907 → $0.356）、8 节点 169.19s → 47.31s（3.5×）。
- 字典的 `SOURCE` 可以是 ClickHouse 能查询的任何东西（Iceberg on S3、MergeTree 表、Parquet/JSON 文件等）；`LIFETIME(0)` 表示内容静态、不自动刷新。
- 前提是维度表能整表放进内存，并且同一个 key 的区间不能重叠——否则 range 字典只会返回第一个匹配。

## 导读

这是「JOIN 性能三部曲」的第二篇。第一篇的结论是：ClickHouse 在完全不做调优的情况下，跑 17 条 join 密集查询就已经比 Databricks 和 Snowflake 更快、更便宜；这一篇讲的是在此基础上再往前走一步——把维度表从磁盘上的表变成常驻内存的字典，从而让查询计划里彻底不再出现 JOIN 算子。文章给了两段可直接照抄的 `CREATE DICTIONARY` DDL（一段从 S3 上的 Iceberg 表加载，一段从原生 MergeTree 表加载），展示了把 `JOIN ... ON` 改写成 `dictGet` 的对照，然后用 14 亿行（1b scale）的三组集群规格给出总耗时、单查询耗时和成本变化。读完你应该能判断自己的星型/雪花模型是否值得做这一步改造，以及该选哪种 dictionary layout。

---

## TL;DR

在 ClickHouse Cloud 里用内存字典替代 JOIN，查询最多快了 **6.6 倍**、成本降低 **60%**，而 SQL 只需要做很小的改动。

本文会走一遍这项调优技术（字典），说明如何用它做维度表查找，并给出在 **14 亿行**数据上跑真实查询的基准结果。

其他数据规模（500m、5b）的图表在 GitHub 上。

## 为什么「快」还不够？

如果你是直接从这里开始读的，完全没问题。ClickHouse 里的 JOIN 在零调优的情况下表现得已经很好了。在[第一篇](https://clickhouse.com/blog/join-me-if-you-can-clickhouse-vs-databricks-snowflake-join-performance)里，我们跑了 17 条 join 密集型查询，什么都没调，ClickHouse 依然领先：比 Databricks 和 Snowflake 更快也更便宜。

这篇文章讲的是再往前一步。如果你想要更快的速度，ClickHouse 原生的字典可以带你到那里——快、便宜，而且几乎不费力气。

所以你现在可能在想……我该迁移吗？

好消息是：迁移的摩擦很小。在第一篇里，我们只是建了 schema 一致的表，然后直接从外部 Iceberg 表把数据灌进去（数据源也可以是 Delta Lake，或者干脆是 S3 上的 Parquet）。join 查询不用改一行，开箱就跑得又快又便宜。

但为什么要停在这里？我们来看看加上一点点 ClickHouse 原生调优之后，性能还能推到多远。

本文会展示：把维度表变成内存字典，能让你的查询性能突飞猛进。这是给 join 查找加速最简单的方法之一，而且是一个「换上就生效」的改动，能释放相当可观的性能收益。

我们开始吧。

## 用字典给 JOIN 加速

先介绍一下这项调优技术的主角：[字典（dictionaries）](https://clickhouse.com/blog/faster-queries-dictionaries-clickhouse)。

如果你跑的查询里带 join——特别是在[星型或雪花模型](/resources/engineering/real-time-analytics-star-schema-joins)里对小维度表做外键 join——字典能带来很大差别。

### 为什么用字典？

字典让你把一张表以快速键值结构的形式加载进内存，并针对超低延迟查找做过优化。当 join 的一侧能整表放进内存（比如维度表）时，你可以用字典查找替代传统 join，换回速度上的提升。

我们回顾一下基准测试的配置。

原始数据集模拟一家全国性咖啡连锁店的订单，由三张表组成：

* Sales：主事实表（订单）
* Products：产品维度表
* Locations：门店/地点维度表

这些就是第一篇里用的同一批表，其中大部分查询依赖外键 join，典型形式是大事实表与小维度表之间的 join——这让它们非常适合用内存字典来替代。

我们不再对磁盘上的表做 join，而是把 Products 和 Locations 两张表加载进字典，看看这个简单的调优步骤如何解锁更快的性能。

### 从表到字典：如何迁移维度表

我们来走一遍把现有维度表变成字典的流程。

ClickHouse 的字典非常灵活：你可以从 ClickHouse 能查询的几乎任何来源构建字典。任何 ClickHouse 能读取的格式和位置都可以作为加载来源，包括大量文件格式（Parquet、Arrow、JSON 等）和各种集成点（S3、HDFS、Kafka，以及 Iceberg、Delta Lake 这类开放格式的表）。只要 ClickHouse 能查询它，你大概率就能用它建字典。

#### 迁移 Locations 维度表：用 hashed key 字典做键查找

我们把 Locations 维度表从 S3 上的一个已有 Iceberg 表迁移过来：

```sql
CREATE DICTIONARY dicts.dict_locations
(
    location_id String,
    record_id   String,
    city        String,
    state       String,
    country     String,
    region      String
)
PRIMARY KEY location_id
SOURCE(CLICKHOUSE(
         QUERY "
            SELECT
                COALESCE(location_id, '') AS location_id,
                COALESCE(record_id, '') AS record_id,
                COALESCE(city, '') AS city,
                COALESCE(state, '') AS state,
                COALESCE(country, '') AS country,
                COALESCE(region, '') AS region
            FROM icebergS3('s3://clickhouse-datasets/coffeeshop/dim_locations/')"))
LIFETIME(0)
LAYOUT(complex_key_hashed());
```

这个 `dict_locations` 字典从外部 Iceberg 表加载，并且会自动在所有 ClickHouse Cloud 计算节点上可用。我们把 `LIFETIME` 设为 0，表示内容是静态的、不会被自动刷新。

在[基准查询](https://github.com/sdairs/coffeeshop-benchmark/blob/main/clickhouse-cloud/queries.sql)里，所有对 Locations 维度表的查找都是按 `location_id` 做的**简单键查找**（例如 `'AUSTX156'` 或 `'HOUTX133'`）。我们使用 [`complex_key_hashed`](https://clickhouse.com/docs/sql-reference/dictionaries#complex_key_hashed) 这种 layout，以支持 String 键的快速内存访问——因为 [`flat`](https://clickhouse.com/docs/sql-reference/dictionaries#flat) 和 [`hashed`](https://clickhouse.com/docs/sql-reference/dictionaries#hashed) 这类 layout 只支持 UInt64 键。

> 字典的 layout 定义了内容在内存中如何存储，并针对特定的查找模式做过优化。

#### 迁移 Products 维度表：用 range 字典做时间感知查找

为了给出第二个数据源示例，我们把 Products 维度表直接从第一篇里用到的原生 MergeTree 表迁移过来：

```sql
CREATE OR REPLACE DICTIONARY dicts.dict_products (
    record_id String,
    product_id String,
    name String,
    category String,
    subcategory String,
    standard_cost Float64,
    standard_price Float64,
    from_date Date,
    to_date Date
)
PRIMARY KEY name
SOURCE(CLICKHOUSE(db 'coffeeshop' table 'dim_products'))
LIFETIME(0)
LAYOUT(COMPLEX_KEY_RANGE_HASHED())
RANGE(MIN from_date MAX to_date);
```

基准查询里所有对 Products 维度表的查找都是**基于区间**的：用 `from_date` 和 `to_date` 找出在给定时间点上哪个产品版本是有效的（比如 [Q4 里的写法](https://github.com/sdairs/coffeeshop-benchmark/blob/dd63a6c60f61d5ff0b145d4ee2cb0ea3406d38c8/clickhouse-cloud/queries.sql#L83)）。

为了高效处理这种模式，我们用了 **[Range 字典](https://clickhouse.com/docs/sql-reference/dictionaries#range_hashed)**。它就是为这个场景优化的：把给定的 key 和一个时间点匹配到正确的产品版本。在内存里，ClickHouse 会在主键上构建一个哈希表，并在排好序的日期区间上做快速二分查找。

**只有一个坑**：要确保源数据里同一个 key 的区间不重叠，否则字典只会返回第一个匹配项，而那可能不是正确答案。我们[检查过](https://pastila.nl/?01c0241e/fc6223d0aa17106f21f85d1bf84671e6#ROElgbNXajmPEZCgL3xrkQ==)原始 Products 维度表里没有重叠区间。

> ClickHouse 还支持更多面向高级场景的字典 layout，比如[正则匹配](https://www.youtube.com/watch?v=ESlAhUJMoz8&index=51)、[CIDR 网段查找](https://www.youtube.com/watch?v=4dxMAqltygk&index=32)，或者[点在多边形内的地理查询](https://www.youtube.com/watch?v=FyRsriQp46E&index=19)。本文用不到，但如果你要做 user agent 分类、IP 归属地定位或者 GPS 点映射，值得看一看。

### 改写查询以使用字典

字典建好之后，改写查询很直接。每个 join 都变成一次极快的内存查找。下面是我们如何改造这些 join：

```sql
   SELECT
     f.order_date,
     l.city,
     p.subcategory
   FROM fact_sales f
① JOIN dim_locations l
     ON f.location_id = l.location_id
② JOIN dim_products p
     ON f.product_name = p.name
    AND f.order_date BETWEEN p.from_date AND p.to_date
   WHERE …
   GROUP BY …
   ORDER BY …
```

Sales 事实表与以下两张表 join：

① **Locations 维度表**，用 `location_id` 作为 join key

② **Products 维度表**，用 `product_name` 加日期范围过滤（`order_date` BETWEEN `from_date` AND `to_date`）作为组合 join key

我们把上面的两个 JOIN 换成两次字典查找：

```sql
   SELECT
     f.order_date,
①   dictGet(
       'dicts.dict_locations', 'city',
       f.location_id) AS city,
②   dictGet(
       'dicts.dict_products','subcategory',
       f.product_name, f.order_date) AS subcategory,
   FROM fact_sales f
   WHERE …
   GROUP BY …
   ORDER BY …
```

① 用 `location_id` 作 key，在 `dict_locations` 字典里做一次直接的**一对一查找**。
<br/>→ 这一步把简单的等值 join 换成了内存字典查找。

② 用 `product_name` 和 `order_date` 组成的复合 key，在 `dict_products` 字典里做一次**基于区间的查找**。
<br/>→ 这一步替换了带范围谓词的 join（`order_date` BETWEEN `from_date` AND `to_date`），并保证按时间返回正确的产品版本。

这些小小的改动把完整的 join 从查询计划里移除，换成了内存中的极快查找。这个模式可复用，也容易套用到[全部](https://github.com/sdairs/coffeeshop-benchmark/blob/main/clickhouse-cloud-tuned/queries.sql) 17 条基准查询上。

{{< figure src="/images/posts/clickhouse/blog-0598-join-me-if-you-can-clickhouse-vs-databricks-snowflake-part-2/01-flow.svg" caption="事实表每行带门店 ID 与下单日期，改写后两个 JOIN 各自退化为一次内存字典查找：Locations 走等值命中，Products 走键 + 日期区间的 range 命中。" >}}

> 💡 **译注**：为什么字典替换 join 会快这么多？传统 hash join 的成本花在「构建」和「探测」两段：每次执行查询，引擎都要先把维度表读进来、在查询内存里建一张哈希表（维度表有几万到几百万行时这是实打实的 CPU 和内存分配），然后逐行去探测；而且这套构建过程是**每次查询重做一遍**。字典把这部分工作前移到了 `CREATE DICTIONARY` 那一刻——表只解析一次、哈希表常驻内存、在 ClickHouse Cloud 的所有计算节点上共享，查询阶段退化成「每行一次指针跳转」。这也解释了为什么 Q10 这种 join 特别重的查询收益最大（6.6×），而本身就受 IO 限制的查询收益有限。

## 结果：到底快了多少？

在所有维度查找都换成字典、查询也完成适配之后，我们重跑了基准查询。看看性能提升了多少。

提醒一下：基准是用 ClickHouse Cloud 服务跑的，我们变化了计算节点数量（这也让我们顺带测试了 ClickHouse Cloud 的 [Parallel Replicas](https://clickhouse.com/docs/deployment-guides/parallel-replicas) 特性）。所有服务配置都是每节点 30 核、120 GB 内存。下面的图表标签遵循这个格式：

`CH 2n_30c_120g`，其中：

- `2n` = 计算节点数量

- `30c` = 每节点 CPU 核数

- `120g` = 每节点内存（GB）

为了保持聚焦，我们只展示 1b 规模（事实表 14 亿行）的结果。500m 和 5b 规模的图表在 [GitHub 仓库](https://github.com/sdairs/coffeeshop-benchmark/tree/main/charts/tuned)里。

### 总运行时长

和第一篇一样，下图展示各系统顺序执行全部 17 条基准查询的总运行时长（秒）。每根柱子还包含跑完所有查询的总成本（括号内）。

![image.png](https://cms.clickhouse-dev.com:1337/uploads/image_388111140b.png)

下面是调优后的 ClickHouse 与未调优基线对比——同样的算力、同样的数据集，只是查询更快：

* **2 节点（2n_30c_120g）**
    * 未调优：251.05s
    * 调优后：133.78s
<br/>→ 也就是 **1.9 倍加速**，仅仅把 join 换成字典就让成本降了 47%。

* **4 节点（4n_30c_120g）**
    * 未调优：182.38s
    * 调优后：71.54s
<br/>→ **2.5 倍加速**，成本也降了 60% 以上（$0.907 → $0.356）。

* **8 节点（8n_30c_120g）**
    * 未调优：169.19s
    * 调优后：47.31s
<br/>→ **3.5 倍加速**，成本降低 44%。它也比最快的非 ClickHouse 服务更便宜，同时速度快得多。

### 单条查询运行时长（不含 Q10 与 Q16）

下一张图把总运行时长拆到每条查询。

![perf_excl_q10_q16_1b.png](https://cms.clickhouse-dev.com:1337/uploads/perf_excl_q10_q16_1b_9eddc4e8af.png)

我们拆几条字典收益最明显的查询看看：

Q04
* 2n：7.96s → 2.95s
* 4n：3.86s → 1.47s
* 8n：2.06s → 0.79s
<br/>→ 约 2.5–3 倍加速，来自「用字典替换 join」的巨大收益

Q08
* 2n：8.19s → 3.55s
* 4n：4.00s → 2.55s
* 8n：2.17s → 1.29s
<br/>→ 收益很大：约 2–2.7 倍

Q15
* 2n：16.69s → 6.48s
* 4n：8.22s → 3.95s
* 8n：5.54s → 2.02s
<br/>→ 约 2–3 倍加速，在 2 节点和 8 节点上尤其亮眼

Q17
* 2n：7.30s → 3.95s
* 4n：3.99s → 2.48s
* 8n：2.66s → 1.37s
<br/>→ 又是一个稳定的约 2 倍收益

### 单条查询运行时长（仅 Q10 与 Q16）

最后是 Q10 和 Q16 的单独图表。正如第一篇提到的，这两条是离群值，比其他查询慢得多，放进总图会把刻度拉坏。所以原帖把它们单独拆了出来。

![perf_q10_q16_1b.png](https://cms.clickhouse-dev.com:1337/uploads/perf_q10_q16_1b_5f9196109d.png)

下面是调优对 Query 10 和 16 的改善幅度：

**Query 10**：大 join + 过滤
* 2n 配置：从 92.69s → 35.20s
<br/>→ 约 2.6 倍加速

* 4n 配置：从 81.05s → 17.72s
<br/>→ 约 4.6 倍加速

* 8n 配置：从 89.44s → 13.84s
<br/>→ 约 6.6 倍加速，比图上其他任何方案都快

**Query 16**：复杂、昂贵的 join
* 2n 配置：从 73.66s → 32.30s
<br/>→ 约 2.3 倍加速

* 4n 配置：从 59.00s → 23.34s
<br/>→ 约 2.5 倍加速

* 8n 配置：从 54.35s → 14.44s
<br/>→ 约 3.7 倍加速，同样全场最快

## 快者更快

ClickHouse 开箱就已经很快了。但通过几处有针对性的改动——把传统 join 换成内存字典——我们让它既更快又更便宜。

* 在 join 密集型查询上，我们看到了最高 **6.6 倍**的加速和 **60% 以上**的成本节省。

* 即便是最大、最复杂的查询（比如 Q10 和 Q16），用简单的字典查找也能快上几分钟。

* 这些改进不需要重灌数据、不需要重写 schema，并且从 2 节点到 8 节点都平稳扩展。

如果你在对维度表做 join，字典是毫无疑问的选择。它快、灵活，接入几乎没有摩擦。如果你正在评估 ClickHouse，这就是那个信号：这个引擎不只是快，你越用它，它还会越来越快。

## 总结

- **收益的最大来源是「把 JOIN 从查询计划里拿掉」**，而不是加了什么黑魔法：`dictGet` 把维度表变成常驻内存的哈希表，每次查询不再重建哈希表、不再有 join 算子。
- **两类维度表对应两种 layout**：等值查找用 `complex_key_hashed`（支持 String key；`flat`/`hashed` 只认 UInt64），带时间区间/缓慢变化维的用 `COMPLEX_KEY_RANGE_HASHED` + `RANGE(MIN ... MAX ...)`。
- **改写成本极低**：`JOIN dim ON f.k = dim.k` → `dictGet('db.dict_dim', 'col', f.k)`，其余 SQL 不动；不需要重灌数据，也不需要改表结构。
- **规模越大收益越明显**：2 节点 1.9×、4 节点 2.5×、8 节点 3.5×；最重的 Q10 在 8 节点上从 89.44s 降到 13.84s（6.6×），说明字典同时解决了 join 的 CPU 开销和跨节点数据搬运。
- **边界条件**：维度表必须能整表放进内存；`LIFETIME(0)` 意味着数据静态不刷新，维度会变时要设刷新周期或走 `Join` 表引擎那条路；range 字典要求同一 key 的区间不重叠。
- 这个模式值得作为「ClickHouse 上的维度建模默认姿势」——先跑通零调优的 join，再对最热的维度查找做字典化，投入产出比最高。
