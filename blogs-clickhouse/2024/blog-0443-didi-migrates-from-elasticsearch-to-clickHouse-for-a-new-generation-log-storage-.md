# 滴滴将日志存储从 Elasticsearch 迁移到 ClickHouse，构建新一代日志系统

> 原文标题：Didi Migrates from Elasticsearch to ClickHouse for a new Generation Log Storage System
> 原文链接：https://clickhouse.com/blog/didi-migrates-from-elasticsearch-to-clickHouse-for-a-new-generation-log-storage-system
> 发布日期：2024-04-18
> 原文作者：Yuankai Zhong

---

## 核心要点

- 滴滴把内部日志检索从 Elasticsearch 迁到 ClickHouse 后，可观测性**硬件成本下降超过 30%**，查询速度提升约 **4 倍**。
- 迁移后的 ClickHouse 日志集群超过 **400 个物理节点**，峰值写入流量 **40 GB/s 以上**，每天支撑约 **1500 万次查询**、峰值 QPS 约 **200**。
- 新架构把 Log 集群与 Trace 集群**物理隔离**：Log 集群专注明细日志（最大一个超 **300 节点**），Trace 集群专注 trace 数据（超 **40 节点**），避免日志上的 `LIKE` 类重查询干扰 trace 上的高 QPS 查询。
- 写入链路从两条（同时写 ES 与 HDFS）收敛成**一条**：Flink 直接写 Log 集群，trace 信息通过物化视图抽出、经 Distributed 表异步写入 Trace 集群，冷数据由后台线程下沉 HDFS。
- 存储设计的关键是 `logTimeHour`（把日志时间取整到小时）作为首要排序键，让秒级定位成立；`index_granularity` 从默认 8192 降到 1024，缩短 `traceid` 检索的扫描量。
- 自研 Flink Native Connector（走 ClickHouse 原生 TCP 协议）把写入延迟率从 **20% 降到 5%**，整体性能提升 **1.2 倍**。

## 导读

这篇文章回答的是「PB 级日志每天还能不能既便宜又查得快」这个问题。滴滴原先用 Elasticsearch 存日志，ES 的分词与倒排索引在写路径上形成瓶颈，且要同时存原始文本和倒排索引，存储与内存成本都高；随着数据量增长，性能已不能满足要求。文章记录了他们换成 ClickHouse 的完整过程：为什么选、集群规模与实测收益、Log/Trace 双集群的新架构、三张核心表（Log 表、Trace 表、Trace 索引表）的排序键与分区键设计，以及在超大集群上踩到的小表碎片、流量尖峰、HDFS 冷热分离四个性能问题的解法。读完你能拿到一套可直接对照的「日志场景 ClickHouse 建模手册」，也能看清哪些坑必须改内核才能解决。

---

本文译自滴滴技术，作者 Yuankai Zhong。

滴滴是一个全球化的移动出行平台，为超过 **4.5 亿**用户提供出租车、网约车、代驾等综合出行服务。在滴滴，我们用 ClickHouse 存储日志。本文讨论我们如何成功从 Elasticsearch 完成迁移。

自 2020 年起，ClickHouse 在滴滴内部被广泛使用，服务于网约车、日志检索等核心平台与业务。本文探讨把滴滴的日志检索从 Elasticsearch 迁移到 ClickHouse 的技术探索，这一迁移让我们的可观测性硬件成本降低了 **30% 以上**。

## 背景

此前，滴滴的日志主要存储在 Elasticsearch（ES）中。为了提供全文搜索，Elasticsearch 依赖分词、倒排索引等机制。遗憾的是，这些机制在写吞吐上造成了明显的瓶颈。此外，ES 需要同时存储原始文本和倒排索引，这推高了存储成本，也带来了很高的内存需求。随着滴滴数据量的持续增长，ES 的性能已无法满足我们的要求。

为了降本增效，我们开始寻找新的存储方案。经过调研，我们决定采用 ClickHouse 作为滴滴内部日志的存储支撑。我们了解到，业内已有京东、携程、哔哩哔哩等多家公司成功用 ClickHouse 构建日志存储系统，这给了我们做这次迁移的信心。

## 挑战

我们面临的主要挑战如下：

1. **数据量大**：我们每天产生 PB 级日志数据，要求存储系统能稳定支撑 PB 级数据的实时写入与存储。
2. **查询场景多样**：包括范围查询、模糊查询、排序在内的多种查询场景，需要在给定时间段内扫描大量数据，且查询结果要在秒级返回。
3. **高 QPS**：在 PB 级数据规模下，trace 查询需要满足高 QPS 要求。

## 为什么选 ClickHouse

ClickHouse 通过以下特性满足了这些要求：

* **支持大数据量**：ClickHouse 的分布式架构支持动态扩缩容，能够承接海量数据存储需求。
* **写入性能**：ClickHouse 的 MergeTree 表写入速度高，能在最小瓶颈下提供最大吞吐。
* **查询性能**：ClickHouse 支持分区索引与排序索引，检索效率很高，单机每秒可扫描数百万行数据。
* **存储成本**：ClickHouse 采用列式存储，数据压缩比高。此外，它可以[利用 HDFS](https://clickhouse.com/docs/en/engines/table-engines/integrations/hdfs) 做[冷热数据分离](https://clickhouse.com/docs/en/guides/developer/ttl#implementing-a-hotwarmcold-architecture)，进一步降低存储成本。

## 成果

从 Elasticsearch 成功迁移到 ClickHouse 之后，我们的 ClickHouse 日志集群已超过 **400 个物理节点**，峰值写入流量超过 **40 GB/s**。它每天支撑约 **1500 万次查询**，峰值 QPS 约 **200**。与 Elasticsearch 相比，ClickHouse 的机器成本下降了 **30%**。

![](https://clickhouse.com/uploads/query_count_didi_e2c7946b91.png)

与 Elasticsearch 相比，查询速度提升了约 **4 倍**。下图展示了我们 `bamailog` 和 `bamaitrace` 两个集群的 P99 查询延迟，大多数查询在 1 秒内完成。

![](https://clickhouse.com/uploads/didi_query_time_f94d1374b2.png)

## 架构升级

![didi_architecture.png](https://clickhouse.com/uploads/didi_architecture_ae154ce9c7.png)

在旧的存储架构下，日志数据需要同时写入 Elasticsearch 和 HDFS，由 ES 提供实时查询、由 Spark 在后者的数据上做分析。这个设计要求用户维护两条独立的写入链路，资源消耗翻倍，运维复杂度也更高。

在新升级的存储架构中，ClickHouse 取代了 ES 的角色，并拆成独立的 Log 集群与 Trace 集群。Log 集群专门存储明细日志数据，Trace 集群专注存储 trace 数据。这两个集群在物理上互相隔离，有效避免日志上的高消耗查询（例如 `LIKE` 查询）干扰 trace 上的高 QPS 查询。

日志数据由 Flink 直接写入 Log 集群，trace 信息则通过物化视图从日志中抽取。这些物化视图的结果[通过 Distributed 表异步写入](https://github.com/ClickHouse/ClickHouse/issues/43625) Trace 集群。这个过程不仅分离了日志数据与 trace 数据，还让 Log 集群的后台线程可以周期性地把冷数据同步到 HDFS。

新架构只涉及一条写入链路，所有与日志冷数据下沉 HDFS、以及日志与 trace 分离相关的操作都由 ClickHouse 承担。这屏蔽了底层细节，简化了运维流程。

考虑到成本和日志数据的特性，Log 集群和 Trace 集群都采用单副本模式部署。最大的 Log 集群有 **300 多个节点**，Trace 集群有 **40 多个节点**。

{{< figure src="/images/posts/clickhouse/blog-0443-didi-migrates-from-elasticsearch-to-clickHouse-for-a-new-generation-log-storage-/01-flow.svg" caption="新架构只保留一条写入链路：Flink 直接写 Log 集群，物化视图从日志中抽出 trace 经 Distributed 表异步投递到物理隔离的 Trace 集群，冷数据由 Log 集群后台线程下沉 HDFS。" >}}

> 💡 **译注**：把 Log 与 Trace 拆成两个物理隔离的集群，本质是在**资源争抢**和**成本**之间做取舍。`LIKE` 这类模糊查询必须全量扫描，单条就能吃掉大量 IO 和 CPU；而 trace 查询数据量小、QPS 高、要求稳定低延迟——两者混在一个集群里，一条慢查询就能拖垮整条 trace 链路。拆开之后，日志侧的抖动不再传导到 trace 侧，代价是同一份数据在两侧各存一遍。

## 存储设计

存储设计是性能提升最关键的部分；没有它，ClickHouse 强大的检索性能无法被充分利用。借鉴时序数据库的思路，我们把日志时间调整成**取整到最近的小时**，并在排序键中指定它，从而让数据在存储中按时间顺序排列。这样一来，用其他排序键做查询时，也能快速定位到所需数据。

下面是我们针对 Log 表、Trace 表和 Trace 索引表——基于日志查询的特征与 ClickHouse 的执行逻辑——所制定的存储设计方案。

### Log 表

Log 表（位于 Log 集群）用于为明细日志提供存储与查询服务，由 Flink 消费 Pulsar 中的数据后直接写入。每个日志服务对应一张 Log 表，因此整个 Log 集群可能包含上千张 Log 表。最大的表每天可能产生 PB 级数据。考虑到 Log 集群面临的挑战——表数量多、单表数据量大、需要冷热数据分离——Log 表的设计思路如下：

```sql
CREATE TABLE ck_bamai_stream.cn_bmauto_local (
   `logTime` Int64 DEFAULT 0,
   `logTimeHour` DateTime MATERIALIZED toStartOfHour(toDateTime(logTime / 1000)),
   `odinLeaf` String DEFAULT '',
   `uri` LowCardinality(String) DEFAULT '',
   `traceid` String DEFAULT '',
   `cspanid` String DEFAULT '',
   `dltag` String DEFAULT '',
   `spanid` String DEFAULT '',
   `message` String DEFAULT '',
   `otherColumn` Map(String, String),
   `_sys_insert_time` DateTime MATERIALIZED now()
)
ENGINE = MergeTree
PARTITION BY toYYYYMMDD(logTimeHour)
ORDER BY (logTimeHour, odinLeaf, uri, traceid)
TTL _sys_insert_time + toIntervalDay(7), _sys_insert_time + toIntervalDay(3) TO VOLUME 'hdfs'
SETTINGS index_granularity = 8192, min_bytes_for_wide_part = 31457280
```

- 分区键：虽然大多数 SQL 查询只取一小时内的数据，但按小时分区会产生过多 part，并在 HDFS 上留下大量小文件。因此分区按天做，而不是按小时。

- 排序键：为了快速定位某一小时的数据，我们新增了 `logTimeHour` 字段，把日志时间取整到最近的小时，并把它作为首要排序键。由于大多数查询都会指定 `odinLeaf`、`uri` 和 `traceid`，这三列按基数从小到大分别作为第 2、3、4 排序键。这意味着查询某个具体 `traceid` 的数据只需要读取少量索引 granule。按这个设计，所有等值查询都能在毫秒级完成。

- Map 列：引入 Map 类型来实现动态 schema，把不用于过滤的列放进一个 Map。这有效减少了 part 文件数量，避免在 HDFS 上产生大量小文件。

### Trace 表

Trace 表位于 Trace 集群内，为高 QPS 查询而设计。这张表的数据通过物化视图从 Log 表抽取，物化视图再通过 Distributed 表写入含 Log 表的 Log 集群。

Trace 表的挑战在于同时做到查询速度快与支撑高 QPS。下面是 Trace 表的设计考量：

```sql
CREATE TABLE ck_bamai_stream.trace_view
(
   `traceid` String,
   `spanid` String,
   `clientHost` String,
   `logTimeHour` DateTime,
   `cspanid` AggregateFunction(groupUniqArray, String),
   `appName` SimpleAggregateFunction(any, String),
   `logTimeMin` SimpleAggregateFunction(min, Int64),
   `logTimeMax` SimpleAggregateFunction(max, Int64),
   `dltag` AggregateFunction(groupUniqArray, String),
   `uri` AggregateFunction(groupUniqArray, String),
   `errno` AggregateFunction(groupUniqArray, String),
   `odinLeaf` SimpleAggregateFunction(any, String),
   `extractLevel` SimpleAggregateFunction(any, String)
)
ENGINE = AggregatingMergeTree
PARTITION BY toYYYYMMDD(logTimeHour)
ORDER BY (logTimeHour, traceid, spanid, clientHost)
TTL logTimeHour + toIntervalDay(7)
SETTINGS index_granularity = 1024
```

- AggregatingMergeTree：Trace 表使用 AggregatingMergeTree 引擎，按 `traceid` 聚合数据。这个聚合大幅压缩了 trace 数据量，压缩比达到 **5:1**，检索速度显著提升。
- 分区键与排序键：与 Log 表的设计类似。
- `index_granularity`：该参数控制稀疏索引的粒度，默认值 8192。调小它有助于减少 granule 内不匹配数据的扫描，从而加快 `traceid` 检索。

### Trace 索引表

Trace 索引表的主要目的是加速 `order_id`、`driver_id`、`driver_phone` 等字段的查询：先通过这些表快速查到一个 `traceid`，再用这个 `traceid` 去查上面的 Trace 表。

为此，我们为需要提速的字段建立聚合物化视图。数据通过物化视图触发，从 Log 表抽取到 Trace 索引表。这些表可以用来快速定位某一列（下面例子中是 `order_id`）对应的 `logTimeHour` 和 `traceid`，然后再去查 Trace 表。

创建一张以「按 `order_id` 快速查找」为目标的 Trace 索引表的语句如下：

```sql
CREATE TABLE orderid_traceid_index_view
(
   `order_id` String,
   `traceid` String,
   `logTimeHour` DateTime
)
ENGINE = AggregatingMergeTree
PARTITION BY logTimeHour
ORDER BY (order_id, traceid)
TTL logTimeHour + toIntervalDay(7)
SETTINGS index_granularity = 1024
```

接下来我们讨论迁移到这套架构过程中遇到的稳定性问题及其解法。

## 实践中的稳定性挑战

用 ClickHouse 支撑超大规模日志用例时，用户必须考虑随之而来的巨大写入流量和超大集群规模。经过细致的设计，我们能够在关键节假日期间稳定承接峰值流量。下面几节主要介绍遇到的一些挑战以及对应的解决办法。

### 超大集群下的小数据碎片问题

在 Log 集群中，**90%** 的 Log 表流量低于 10MB/s。如果所有表的数据都写到数百个节点上，会造成小表严重的碎片问题。这不仅影响查询性能，还对整体集群性能有负面影响，并且在冷数据下沉 HDFS 时产生大量小文件问题。

为应对这些挑战，我们根据每张表的流量大小**动态分配写入节点**。分给每张表的写入节点数量从 2 个一直到集群节点总数上限，均匀分布在整个集群上。Flink 通过接口获取每张表的写入节点列表，把数据写到对应的 ClickHouse 节点，有效解决了大规模集群下的数据分散问题。

### 写入限流与性能改进

在流量高峰期和节假日，滴滴的流量往往大幅上涨。为避免这些时段集群因流量过大而被打爆，我们在 Flink 上实现了写入限流功能。该功能动态调整每张表写入集群的流量大小。当流量超出集群承载上限时，我们可以快速降低非关键表的写入流量，缓解集群压力，确保关键表的写入和查询不受影响。

同时，为提升脉冲式写入的性能，我们基于 ClickHouse 原生 TCP 协议开发了 Flink 的 Native Connector。相比 HTTP 协议，Native Connector 的网络开销更低。此外我们还自定义了数据类型的序列化机制，使其比此前的 Parquet 格式更高效。启用 Native Connector 后，写入延迟率从 **20%** 降到 **5%**，整体性能提升 **1.2 倍**。

### HDFS 冷热分离的性能问题

最初使用 ClickHouse 的 [HDFS](https://clickhouse.com/docs/en/engines/table-engines/integrations/hdfs) [冷数据存储](https://clickhouse.com/docs/en/integrations/s3#storage-tiers)特性时，我们遇到了几个性能问题。这最终让我们对 HDFS 冷热分离功能做出了重要贡献：

* **服务重启慢、sys CPU 占用高**：服务重启慢、系统 CPU 占用高，归因于服务重启期间从 HDFS 加载 Part 元数据时 libhdfs3 库的并发读取性能不佳。这导致过多的系统调用，并在读到文件末尾时抛出异常。为缓解该问题，我们改进了并发读取机制与元数据缓存，使服务重启时间从 **1 小时显著降到 1 分钟**。
* **历史分区数据写入性能差**：向历史分区写数据时，数据被直接写入 HDFS 而不是先落本地，导致写入性能差。此外，直接写到 HDFS 的数据还需要拉回本地做 merge，进一步拖累 merge 性能。为此我们做了优化，提升写入性能并精简 merge 流程。
* **Part 路径与 HDFS 路径用 UUID 映射**：用 UUID 把本地 Part 路径映射到 HDFS 路径，导致所有表数据都落在 HDFS 下的同一路径里。这触碰了 HDFS **100 万目录项**的上限。为此我们设计了新的映射策略，把数据分散到 HDFS 的多个目录下，避免撞到目录项上限。
* **节点故障时文件路径映射丢失**：文件路径映射关系存在本地。一旦节点故障，这份信息有丢失风险，进而导致 HDFS 上的数据丢失且无法删除。为降低风险，我们加入了相应机制，确保即使节点故障，文件路径映射也能持久化与恢复。

总体而言，这些针对 HDFS 冷热分离功能的修改与增强成功解决了遇到的问题，提升了系统的性能与可靠性。

![resource_didi.png](https://clickhouse.com/uploads/resource_didi_ed18c311a7.png)

此外我们还引入了一个新流程，防止历史数据被直接写入 HDFS：数据必须先写本地、完成 merge，然后再上传到 HDFS。同时我们重构了 HDFS 中的存储路径结构：此前所有数据都存放在单一目录下，现在按集群、分片、数据库、表分层划分，并在表级别保留本地路径映射的备份副本，以便节点故障时恢复。这确保历史数据以更有组织、更具韧性的方式被处理与存储，提升了整体系统可靠性与数据管理效率。

## 小结

> 💡 **译注**：这类「换掉搜索引擎做日志存储」的迁移，最容易低估的部分不是查询语法转换，而是**写入侧的工程配套**：滴滴最终不得不给 Flink 写一个走原生 TCP 的 Connector、给 HDFS 冷热分离改了四处内核行为，才让 400 节点规模的集群稳定下来。选型时看到的是基准测试的吞吐，落地时才见到这些「只有到规模才会暴露」的成本。

把日志从 Elasticsearch 迁移到 ClickHouse，不仅显著降低了存储成本，也给了我们更快的查询体验。加上本文描述的这些改造，系统的稳定性和性能都明显提升。不过，处理模糊查询时仍然会出现可观的集群资源消耗。未来我们将继续探索二级索引、ZSTD 压缩、存储计算分离等技术，进一步提升日志检索性能。

## 总结

- **换引擎的核心动机是成本结构**：ES 要为原始文本和倒排索引各存一份，写路径还受分词与倒排构建的拖累；ClickHouse 列存 + 高压缩 + HDFS 冷热分离，把机器成本压下来 30%、查询快约 4 倍。
- **物理隔离是稳定性的前提**：Log 与 Trace 拆成独立集群，让 `LIKE` 这类全量扫描的重查询无法干扰高 QPS 的 trace 链路；代价是同一份数据在两侧各存一遍。
- **排序键设计决定成败**：把日志时间取整成 `logTimeHour` 当首要排序键，再按基数从小到大排 `odinLeaf`、`uri`、`traceid`，等值查询才能在毫秒级完成；分区按天而非按小时，是为了避免 part 爆炸和 HDFS 小文件。
- **Trace 表用 AggregatingMergeTree 换压缩率**：按 `traceid` 预聚合把数据压实到 5:1；`index_granularity` 从 8192 降到 1024，用更细的 granule 换更少的无效扫描。
- **规模上去之后，瓶颈会从查询转到写入与文件管理**：小表碎片靠按流量动态分配写入节点解决，流量尖峰靠 Flink 侧限流解决，HDFS 的四个性能问题则必须改内核行为才能解决。
- **模糊查询仍是未解项**：作者明确表示 `LIKE` 类查询的资源消耗依然可观，后续要靠二级索引、ZSTD、存储计算分离继续优化——这也说明「换引擎」不等于所有查询都变快。
