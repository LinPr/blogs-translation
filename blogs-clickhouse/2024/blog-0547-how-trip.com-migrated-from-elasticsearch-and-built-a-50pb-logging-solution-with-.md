# trip.com 如何从 Elasticsearch 迁移，并用 ClickHouse 建起 50PB 的日志方案

> 原文标题：How trip.com migrated from Elasticsearch and built a 50PB logging solution with ClickHouse
> 原文链接：https://clickhouse.com/blog/how-trip.com-migrated-from-elasticsearch-and-built-a-50pb-logging-solution-with-clickhouse
> 发布日期：2024-06-12
> 原文作者：Dongyu Lin

---

## 核心要点

- trip.com 的日志平台从 2012 年的 Elasticsearch 起家，在 **4PB** 时撞上集群稳定性瓶颈；迁到 ClickHouse 后存储节省 **超过 50%**，同样的服务器可支撑 **4 倍**数据量。
- 查询速度比 Elasticsearch 快 **4 到 30 倍**，P90 小于 **300 ms**，P99 小于 **1.5 s**。
- 迁移完成于 **2022 年**，之后平台从 4PB 长到 **20PB** 并向 **30PB** 推进；单集群管理不下，改为**多集群 + 虚拟表分区 + 代理路由**。
- 数据写入统一落到 Kafka，再由 trip.com 自研的 **gohangout**（Logstash 的替代品）做 ETL 后写入 ClickHouse；Kibana 被改造出 `chhistogram`、`chhits` 等 8 个 ClickHouse 专用面板。
- 用 **Antlr4** 把用户 SQL 解析成 AST，实现精确路由、查询重写与 QPS／大表扫描／执行时长的统一治理。
- 在阿里云上实测 **ClickHouse 企业版**（SharedMergeTree，对象存储存算分离）：并发压力下社区版开始报错时，企业版能处理的并发查询约为其 **3 倍**，P50 / P90 / P99 分别只有社区版的 **40.3% / 22.2% / 71.4%**。

## 导读

这是一篇来自 trip.com 的一手迁移复盘，回答的问题是：一个已经用 Elasticsearch 跑了十年、日增数据以百 TB 计的中心化日志平台，在撞到集群稳定性和成本天花板之后，该怎么换存储层，而且不能停服务。作者的答案分三段：先用 Elasticsearch 的架构（master / coordinator / data 节点、Kibana 可视化、gohangout 做 ETL）说明为什么必须换；再用「Logs 2.0」讲清楚选型对比、表设计和 95% 仪表盘自动迁移的打法；最后用「Logs 3.0」讲规模从 20PB 涨到 30PB 后单集群管理不住，如何靠多集群、按时间切分的虚拟表路由和 Antlr4 网关把复杂度收回去。读完你能拿到的不只是「ClickHouse 更快更省」，还有一套在大规模下**把表跨集群调度**的具体做法，以及企业版在真实负载下的对比数据。

---

在 trip.com，我们为用户提供门类广泛的数字化服务，包括酒店与机票预订、景点门票、旅游套餐、商旅管理，以及与旅行相关的内容。你可能已经猜到了，一套可扩展、健壮且快速的[日志](https://clickhouse.com/engineering-resources/log-monitoring)平台，是我们业务健康运转的关键。

在开始之前，先让我们勾一勾你的好奇心，用几个数字展示我们基于 ClickHouse 构建的平台：

![Stats (1).png](https://clickhouse.com/uploads/Stats_1_786f2569d0.png)

这篇文章会讲我们日志平台的故事：最初为什么要建它、我们用了什么技术，以及最终我们计划如何基于 ClickHouse 的一些特性（比如 SharedMergeTree）来规划它的未来。

下面是我们这段旅程中要谈的几个话题：

- 我们如何构建了一套中心化的日志平台
- 我们如何把日志平台扩容，并从 Elasticsearch 迁移到 ClickHouse
- 我们如何改进了运维体验
- 我们如何在阿里云上测试 ClickHouse Cloud

简单起见，把它放在一条时间线上：

![Timeline (1).png](https://cms.clickhouse-dev.com:1337/uploads/Timeline_1_df9d7d029e.png)

## 构建中心化的日志平台

每个伟大的故事都始于一个伟大的问题。在我们的例子里，这个项目之所以启动，是因为 2012 年之前 trip.com 没有任何统一或中心化的日志平台。每个团队和业务单元（BU）各自采集、各自管理自己的日志，这带来了很多不同的挑战：

* 需要投入大量人力去开发、维护和运维所有这些环境，而这不可避免地导致了大量重复劳动。
* 数据治理与管控变得复杂。
* 全公司没有统一标准。

既然如此，我们就知道自己需要构建一套中心化、统一的日志平台。

2012 年，我们上线了第一版平台。它构建在 Elasticsearch 之上，并开始为 ETL、存储、日志访问和查询制定标准。

尽管我们已经不再用 Elasticsearch 支撑日志平台，但回顾当初的实现方式仍然值得，因为它驱动了我们后续的大量工作，而这些在后来迁移到 ClickHouse 时都必须纳入考虑。

## 存储

我们的 Elasticsearch 集群主要由 master 节点、coordinator 节点和 data 节点组成。

### Master 节点

每个 Elasticsearch 集群至少由三个有资格成为 master 的节点组成。其中会有一个被选举为 master，负责维护集群状态。集群状态是包含各索引、分片、副本等信息的元数据。任何修改集群状态的操作都由 master 节点执行。

### Data 节点

Data 节点存储数据，并用于执行 CRUD 操作。它们可以划分成多个层次：hot、warm 等。

### Coordinator 节点

这类节点不具备任何其它职能（master、data、ingest、transform 等），而是充当一个会考虑集群状态的智能负载均衡器。如果 coordinator 收到一个带 CRUD 操作的查询，它会转发给 data 节点。反之，如果收到的是新增或删除索引的请求，则转发给 master 节点。

![Coordinator nodes.png](https://clickhouse.com/uploads/Coordinator_nodes_bd31e25a76.png)

## 可视化

在 Elasticsearch 之上，我们用 Kibana 作为可视化层。下面是可视化效果的一个示例：

![trip.com-visualization.png](https://clickhouse.com/uploads/trip_com_visualization_e5825ad405.png)

## 数据写入

用户有两种方式把日志送到平台：通过 Kafka，或通过 agent。

### 通过 Kafka

第一种方式是使用公司的框架 TripLog，把数据摄取进 Kafka 消息队列（借助 [Hermes](https://hermes-pubsub.readthedocs.io/en/latest/)）。

```java
private static final Logger log = LoggerFactory.getLogger(Demo.class);

public void demo (){
  TagMarker marker = TagMarkerBuilder.newBuilder().scenario("demo").addTag("tagA", "valueA").addTag("tagA", "valueA").build();
  log.info(marker, "Hello World!");
}
```

这为用户提供了一个把日志轻松送到我们平台的框架。

### 通过 agent

另一种方式是使用 agent，比如 Filebeat、Logstash、Logagent，或者一个直接写 Kafka 的自定义客户端。下面是 Filebeat 配置的一个示例：

```yaml
filebeat.config.inputs:
  enabled: true
  path: "/path/to/your/filebeat/config"
filebeat.inputs:
  - type: log
    enabled: true
    paths:
      - /var/log/history.log
      - /var/log/auth.log
      - /var/log/secure
      - /var/log/messages
    harvester_buffer_size: 102400
    max_bytes: 100000
    tail_files: true
    fields:
      type: os
    ignore_older: 30m
    close_inactive: 2m
    close_timeout: 40m
    close_removed: true
    clean_removed: true
output.kafka:
  hosts: ["kafka_broker1", "kafka_broker2"]
  topic: "logs-%{[fields.type]}"
  required_acks: 0
  compression: none
  max_message_bytes: 1000000
processors:
  - rename:
      when:
        equals:
          source: "message"
          target: "log_message"
```

## ETL

无论用户选择哪种方式，数据最终都会进入 Kafka，在那里可以通过 [gohangout](https://github.com/childe/gohangout) 管道化写入 Elasticsearch。

gohangout 是由 trip.com 开发和维护的开源应用，作为 Logstash 的替代品。它的设计目标是消费 Kafka 数据、执行 ETL 操作，最终把数据输出到各种存储介质，比如 ClickHouse 和 Elasticsearch。Filter 模块里的数据处理包含数据清洗的常用功能，比如 JSON 处理、Grok 模式匹配、时间转换（如下所示）。下面的例子里，GoHangout 用正则匹配从 `Message` 字段中抽取出 `num` 数据，并存成一个独立字段。

![gohangout.png](https://clickhouse.com/uploads/gohangout_f652651959.png)

 ## 撞上玻璃天花板

很多人用 Elasticsearch 做可观测性，但这个选择在现代[基础设施监控工具](https://clickhouse.com/resources/engineering/top-infrastructure-monitoring-tools-comparison)面前暴露了一个关键的架构性挑战。它在数据量较小时表现出色，但在我们这样的规模上部署时，它有一批众所周知的难题。它提供了易用的软件、免 schema 的体验、丰富的功能，以及一个流行的 UI（Kibana）。然而它面向搜索的架构在规模上带来了显著的成本与性能挑战——这个核心问题在我们的[可观测性成本优化手册](/resources/engineering/observability-cost-optimization-playbook)里有详细讨论。

当我们在 Elasticsearch 里存下 4PB 数据时，我们开始遭遇一系列围绕**集群稳定性**的问题：

1. 集群上的高负载导致大量请求被拒绝、写入延迟和查询缓慢。
2. 每天要把 200 TB 数据从 hot 节点迁移到 cold 节点，造成了显著的性能下降。
3. 分片分配是个难题，导致部分节点过载。
4. 大查询引发了内存溢出（OOM）异常。

围绕**集群性能**：

1. 查询速度受整体集群状态影响。
2. 由于写入期间的 CPU 占用很高，我们很难提升插入吞吐。

最后，围绕**成本**：

1. 数据量、数据结构，以及缺乏压缩，导致了很高的存储需求。
2. 压缩率不佳带来了业务影响，迫使我们把保留期设得更短。
3. Elasticsearch 的 JVM 与内存限制导致更高的 TCO（总拥有成本）。

所以，在意识到以上全部之后，我们开始寻找替代方案，于是 ClickHouse 登场了！

### ClickHouse 对比 Elasticsearch

Elasticsearch 和 ClickHouse 之间有一些根本性的差异，我们逐项来看。

#### 查询 DSL vs SQL

Elasticsearch 依赖一种专门的查询语言，叫做 Query DSL（Domain Specific Language）。尽管现在有了更多选项，它仍然是主要的语法。ClickHouse 这边依赖的是 SQL，这极为主流、非常友好，并且兼容大量不同的集成和 BI 工具。

#### 内部机制

Elasticsearch 和 ClickHouse 在内部行为上有一些相似之处：Elasticsearch 生成 segment，ClickHouse 写入 part。两者都会随时间异步 merge，形成更大的 part 和 segment。ClickHouse 的不同之处在于它的列式模型——数据按 `ORDER BY` 键排序。这使得可以构建稀疏索引以实现快速过滤，并因高压缩率而获得高效存储。你可以在[这份优秀的指南](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)里读到更多关于这套索引机制的内容。

#### 索引 vs 表

Elasticsearch 的数据存储在 index 中，并被拆成 shard。这些 shard 需要保持在相对较小的尺寸范围内（我们那时推荐的 shard 大小约为 50GB）。相比之下，ClickHouse 的数据存储在表中，表可以大得多（TB 级；在不受磁盘容量限制时可以更大）。此外，ClickHouse 允许你创建[分区键](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/custom-partitioning-key)，把数据物理上分到不同的目录。这些分区随后可以在需要时被高效地操作。

总体而言，ClickHouse 的特性给我们留下了深刻印象：列式存储、向量化查询执行、高压缩率和高插入吞吐。这些满足了我们日志方案在性能、稳定性和成本效益上的要求。因此，我们决定用 ClickHouse 替换我们的存储与查询层。

下一个挑战是：如何在不中断服务的前提下，从一种存储无缝迁移到另一种。

## Logs 2.0：迁移到 ClickHouse

决定要迁到 ClickHouse 之后，我们识别出了若干需要完成的任务：

![Migration plan.png](https://clickhouse.com/uploads/Migration_plan_f83ccc024a.png)

### 表设计

这是我们最终确定的初始表设计（请记住那是几年前，当时 ClickHouse 里还没有今天所有的数据类型，比如 map）：

```sql
CREATE TABLE log.example
(
  `timestamp` DateTime64(9) CODEC(ZSTD(1)),
  `_log_increment_id` Int64 CODEC(ZSTD(1)),
  `host_ip` LowCardinality(String) CODEC(ZSTD(1)),
  `host_name` LowCardinality(String) CODEC(ZSTD(1)),
  `log_level` LowCardinality(String) CODEC(ZSTD(1)),
  `message` String CODEC(ZSTD(1)),
  `message_prefix` String MATERIALIZED substring(message, 1, 128) CODEC(ZSTD(1)),
  `_tag_keys` Array(LowCardinality(String)) CODEC(ZSTD(1)),
  `_tag_vals` Array(String) CODEC(ZSTD(1)),
  `log_type` LowCardinality(String) CODEC(ZSTD(1)),
   ...
   INDEX idx_message_prefix message_prefix TYPE tokenbf_v1(8192, 2, 0) GRANULARITY 16,
   ...
)
ENGINE = ReplicatedMergeTree('/clickhouse/tables/{shard}/example', '{replica}')
PARTITION BY toYYYYMMDD(timestamp)
ORDER BY (log_level, timestamp, host_ip, host_name)
TTL toDateTime(timestamp) + toIntervalHour(168)
```

* 我们用双列表的方式存储动态变化的 tag（未来打算改用 map），也就是说，用两个数组分别存键和值。
* 按天分区，便于数据操作。对我们的数据量来说，按天分区是合理的，但大多数情况下，月度或周度这类更粗的粒度更好。
* 取决于查询里会有什么过滤条件，你可能需要一个与上表不同的 `ORDER BY` 键。上面的键是为使用 `log_level` 和时间的查询优化的。举例来说，如果你的查询不利用 `log_level`，那么键里只放时间列才合理。
* 用 [Tokenbf_v1 Bloom filter](https://clickhouse.com/docs/en/optimize/skipping-indexes#bloom-filter-types) 优化词项查询与模糊查询。
* `_log_increment_id` 列保存全局唯一的自增 ID，用于实现高效的滚动分页和精确的数据定位。
* 用 ZSTD 压缩方法，节省了超过 40% 的存储成本。

### 集群搭建

考虑到我们既有的部署方式和在 Elasticsearch 上的经验，我们决定复刻一套相似的架构。我们的 ClickHouse Keeper 实例充当 master 节点（类似 Elasticsearch）。我们部署了多个 query 节点，它们不存数据，但持有指向 ClickHouse server 的分布式表。这些 server 承载 data 节点，负责存储和写入数据。下图是我们最终的架构：

![Operational challenges - one cluster.png](https://clickhouse.com/uploads/Operational_challenges_one_cluster_0e466b7430.png)

### 数据可视化

我们希望在迁到 ClickHouse 之后给用户一个无缝的体验。为此，必须保证他们所有的可视化和仪表盘都能用 ClickHouse。这里有个挑战：Kibana 最初是构建在 Elasticsearch 之上的工具，不支持其它存储引擎。因此我们必须对它做定制，确保它能与 ClickHouse 对接。这需要我们在 Kibana 里新建一批可用于 ClickHouse 的数据面板：`chhistogram`、`chhits`、`chpercentiles`、`chranges`、`chstats`、`chtable`、`chterms` 和 `chuniq`。

随后我们编写脚本，把 95% 现有的 Kibana 仪表盘迁移到使用 ClickHouse。最后，我们增强了 Kibana，让用户可以写 SQL 查询。

![trip-kibana.png](https://clickhouse.com/uploads/trip_kibana_dc439229b1.png)

## Triplog

我们的日志管道是自助式的，用户可以自己送日志。这些用户需要能够创建索引，并定义归属、权限和 TTL 策略。因此我们创建了一个叫 Triplog 的平台，为用户提供管理表、用户和角色、监控数据流、创建告警的界面。

![triplog.png](https://clickhouse.com/uploads/triplog_1a8259f2ea.png)

## 回顾

既然一切都迁完了，是时候看看平台的新性能了！
尽管我们把 95% 的迁移自动化了、也实现了无缝过渡，但回过头去看我们定的成功指标、看新平台表现如何，仍然很重要。最重要的两个指标是查询性能和总拥有成本（TCO）。

### 总拥有成本（TCO）

我们原本成本中的一大块是存储。下面就用同一份样本数据比较 Elasticsearch 与 ClickHouse 的存储占用：

![storage_trip.com.png](https://clickhouse.com/uploads/storage_trip_com_5da2cb9607.png)

**存储空间节省超过 50%，使得现有的 Elasticsearch 服务器在换用 ClickHouse 后能支撑 4 倍的数据量。**

### 查询性能

![trip.com-query-performance.png](https://clickhouse.com/uploads/trip_com_query_performance_db814cbbd5.png)

**查询速度比 Elasticsearch 快 4 到 30 倍，P90 低于 300 ms，P99 低于 1.5 s。**

## Logs 3.0：改进我们的 ClickHouse 平台

自 2022 年完成从 Elasticsearch 的迁移以来，我们给平台增加了更多日志用例，把它从 4PB 做到了 20PB。随着它继续增长、向 30PB 推进，我们遭遇了新的挑战。

### 性能与功能上的痛点

1. 这种规模的单个 ClickHouse 集群很难管理。部署时还没有 ClickHouse-Keeper 或 SharedMergeTree，我们在 Zookeeper 上遇到性能问题，导致 DDL 超时异常。
2. 用户选择了糟糕的索引，导致查询性能不佳，还得用更好的 schema 重新插入数据。
3. 写得不好、未优化的查询带来性能问题。

### 运维挑战

1. 集群构建依赖 Ansible，导致部署周期很长（数小时）。
2. 我们当前的 ClickHouse 实例落后社区版本好几个版本，而当前的集群部署方式不便于执行升级。

为了解决上面提到的性能挑战，我们首先放弃了单集群方案。在我们的规模下，没有 SharedMergeTree 和 ClickHouse Keeper，元数据管理变得困难，而且会因为 Zookeeper 瓶颈遭遇 DDL 语句超时。因此，我们不再维护单个集群，而是创建多个集群，如下所示：

![Operational challenges.png](https://clickhouse.com/uploads/Operational_challenges_899dcd40f7.png)

这套新架构帮助我们扩展并绕过了 Zookeeper 的限制。我们把这些集群部署到 Kubernetes 上，使用 StatefulSet、反亲和性和 ConfigMap。这把单个集群的交付时间从 2 天缩短到 5 分钟。同时，我们标准化了部署架构，简化了全球多个环境的部署流程。这种做法显著降低了我们的运维成本，也帮助了上述方案的落地。

### 查询路由

尽管上述做法解决了不少挑战，但它引入了一层新的复杂度：如何把用户的查询分配给某个特定集群。

举个例子来说明：

假设我们有三个集群：Cluster 1、Cluster 2 和 Cluster 3，以及三张表：A、B 和 C。在实施下面要讲的虚拟表分区方案之前，一张表（比如 A）只能驻留在一个数据集群里（比如 Cluster 1）。这个设计限制意味着，当 Cluster 1 的磁盘空间满了，我们没有快捷办法把表 A 的数据迁到 Cluster 2 相对空闲的磁盘上。我们只能靠双写，把表 A 的数据同时写进 Cluster 1 和 Cluster 2。然后等 Cluster 2 里的数据过期（比如 7 天后），再从 Cluster 1 删除表 A 的数据。这个过程既笨重又缓慢，管理集群需要投入大量人工。

![Query routing 1.png](https://clickhouse.com/uploads/Query_routing_1_8eec2445cf.png)

为了解决这个问题，我们设计了一套类分区的架构，让表 A 能在多个集群（Cluster 1、Cluster 2 和 Cluster 3）之间来回移动。如右图所示，改造后表 A 的数据按时间区间切分（可以精确到秒，但为简单起见这里以天为例）。例如，6 月 8 日的数据写入 Cluster 1，6 月 9 日的数据写入 Cluster 2，8 月 10 日的数据写入 Cluster 3。当查询命中 6 月 8 日的数据时，我们只查 Cluster 1 的数据。当查询需要 6 月 9 日和 6 月 10 日的数据时，我们同时查 Cluster 2 和 Cluster 3 的数据。

我们通过建立不同的分布式表来实现这个能力，每张表代表某个特定时间段的数据，每张分布式表关联到一组集群的逻辑组合（比如 Cluster 1、Cluster 2 和 Cluster 3）。这个方案解决了表跨集群的问题，不同集群之间的磁盘使用也更趋均衡。

![Query routing 2.png](https://clickhouse.com/uploads/Query_routing_2_b66bf6d20f.png)

从上图可以看到，每个查询会根据它的 `WHERE` 子句，被代理智能地重定向到含有所需表的正确集群。

{{< figure src="/images/posts/clickhouse/blog-0547-how-trip.com-migrated-from-elasticsearch-and-built-a-50pb-logging-solution-with-/01-flow.svg" caption="虚拟表分区的路由机制：日志按天切进不同集群，每张分布式表只覆盖一段日期，代理解析 WHERE 里的时间条件后只把查询发给命中的那些集群——表因此可以在集群间「移动」，而磁盘占用自然均衡。" >}}

这套架构也能帮助应对随时间演进的 schema。由于列可以增删，有些表的列会多、有些会少。上面的路由可以下沉到列级别来处理这件事，代理能够过滤掉那些不包含查询所需列的表。

除此之外，这套架构还帮我们支持了不断演进的 `ORDER BY` 键——通常用 ClickHouse 时，你无法动态修改表的 `ORDER BY` 键。采用上述做法，你只要在新表上改 `ORDER BY` 键，然后让老表自然过期（靠 [TTL](https://clickhouse.com/docs/en/guides/developer/ttl)）。

## Antlr4 SQL 解析

在查询层，我们用 Antlr4 技术把用户的 SQL 查询解析成抽象语法树（AST）。有了 AST，我们就能快速从 SQL 查询里获取表名、过滤条件、聚合维度等信息。有了这些信息，我们可以很方便地对 SQL 查询实施实时的定向策略，比如数据统计、查询重写和治理限流。

![Antlr4_parser.png](https://clickhouse.com/uploads/Antlr4_parser_6ec63286af.png)

我们为所有用户 SQL 查询实现了一个统一的查询网关代理。这个程序依据元数据信息和策略重写用户 SQL，提供精确路由和自动性能优化等功能。此外，它会记录每个查询的详细上下文，用于集群查询的统一治理——对 QPS、大表扫描和查询执行时长施加限制，以提升系统稳定性。

> 💡 **译注**：这里选择「解析成 AST 再重写」而不是「用正则改 SQL 字符串」，是因为日志平台的查询由成千上万的用户自助编写，语法形态无法穷举。AST 让代理能可靠地区分「WHERE 里的时间常量」和「被别名遮住同名列」，从而只在语义层面注入分区裁剪与集群裁剪条件——换个说法，正则改 SQL 在遇到子查询和 CTE 时几乎必然出错，而 AST 不会。

## 我们平台的未来是什么？

我们的平台已经在 40PB+ 的规模上得到验证，但仍有很多需要改进的地方。我们希望具备更强的动态伸缩能力，以便在假期这类高峰时段更优雅地吸收尖峰用量。为了应对这种增长，我们开始探索 ClickHouse 企业服务（通过阿里云），它引入了 [SharedMergeTree](https://clickhouse.com/docs/en/cloud/reference/shared-merge-tree) 表引擎。这提供了原生的存算分离。有了这套新架构，我们可以提供几乎无限的存储，支撑 trip.com 内部更多的日志用例。

> 阿里云上提供的 ClickHouse 企业服务，与 ClickHouse Cloud 使用的 ClickHouse 版本相同。

### 在阿里云上测试 ClickHouse 企业服务

为了测试 ClickHouse 企业服务，我们先对数据做双写，同时写入我们现有的部署和一个使用 SharedMergeTree 的新服务。为了模拟真实负载，我们：

* 向两个集群各加载 3TB 数据，随后持续施加插入负载。
* 收集了各种查询模板作为测试集。
* 用脚本构造查询，随机选取 1 小时的时间区间并配上特定取值，确保结果集非空。

基础设施方面：

* ClickHouse 企业版：3 个 32 CPU / 128 GiB 内存的节点，使用对象存储（开启 SMT）
* 社区版（开源）：2 个 40 CPU / 176 GiB 内存的节点，使用 HDD

为了执行查询负载，我们对两个服务都使用了[`clickhouse-benchmark`](https://clickhouse.com/docs/en/operations/utilities/clickhouse-benchmark) 工具（ClickHouse 自带）。

1. 企业版和社区版都配置为使用 filesystem cache，因为我们想复现与生产相近的条件（生产环境因数据量更大，缓存命中率预计会更低）。
2. 第一个测试的并发为 2，每个查询执行 3 轮。

|  | 测试轮次 | P50 | P90 | P99 | P9999 | Avg |
|---|---|---|---|---|---|---|
| 阿里云企业版 | 第 1 轮 | 0.26 | 0.62 | 7.2 | 22.99 | 0.67 |
|  | 第 2 轮 | 0.24 | 0.46 | 4.4 | 20.61 | 0.52 |
|  | 第 3 轮 | 0.24 | 0.48 | 16.75 | 21.71 | 0.70 |
|  | 平均 | 0.246（40.3%） | 0.52（22.2%） | 7.05（71.4%） | 21.77（90.3%） | 0.63（51.6%） |
| 阿里云社区版 | 第 1 轮 | 0.63 | 3.4 | 11.06 | 29.50 | 1.39 |
|  | 第 2 轮 | 0.64 | 1.92 | 9.35 | 23.50 | 1.20 |
|  | 第 3 轮 | 0.58 | 1.60 | 9.23 | 19.3 | 1.07 |
|  | 平均 | 0.61（100%） | 2.31（100%） | 9.88（100%） | 24.1（100%） | 1.07（100%） |

ClickHouse 企业服务的结果标为黄色，阿里云社区版的结果标为红色。相对于社区版的性能百分比标为绿色（越低越好）。

那么，随着我们提高并发，社区版很快就无法承受负载并开始返回错误。这实际上意味着企业版能够有效处理三倍数量的并发查询。

尽管 ClickHouse 企业服务用对象存储作为存数据的手段，它的表现仍然更好——尤其是在高并发负载下。我们相信这种无缝的原地升级能为我们省去大量运维负担。

这次测试的结果是，我们决定开始把业务指标迁移到企业服务上。这包含支付完成率、订单统计等信息，我们推荐所有社区用户都去试一试企业服务！

## 总结

- **换存储层的动因是稳定性与成本，而非功能**：Elasticsearch 在 4PB 时的问题是请求拒绝、日迁 200TB hot→cold 的性能抖动、分片分配失衡、大查询 OOM；换成 ClickHouse 后存储省 50%+、查询快 4–30 倍，这才是 TCO 真正下降的地方。
- **表设计的几个决定值得抄**：`LowCardinality` 收窄高重复字符串、ZSTD(1) 换来超 40% 存储节省、`_log_increment_id` 支撑滚动分页、`message_prefix` 上 `tokenbf_v1` 跳数索引优化模糊搜索。`ORDER BY` 必须按真实查询的前缀来定，不能照抄别人的。
- **迁移可行性来自把「兼容层」做在客户端**：改造 Kibana 出 8 个 ClickHouse 面板、脚本自动迁移 95% 仪表盘、再补上 SQL 输入框——用户感知不到后端换了引擎，这是无缝迁移的关键。
- **单集群到 30PB 就会失效**：Zookeeper 元数据瓶颈导致 DDL 超时。解法是拆成多集群，再用「按时间切片的虚拟表」+ 代理路由把跨集群的表重新拼成一个逻辑表，顺带解决了 schema 演进和 `ORDER BY` 变更不能原地改的问题。
- **治理必须分层**：Antlr4 解析出 AST 后，代理才有能力做精确路由、查询重写，以及对 QPS、大表扫描、执行时长的统一限流——这是把「用户随便写 SQL」变成可控系统的前提。
- **企业版的价值在高并发而非单查询延迟**：对象存储的存算分离在 P90 上有 4 倍以上优势，并发拉高后社区版直接返回错误，企业版仍能处理约 3 倍的并发量——它的卖点是弹性而不是单点性能。
