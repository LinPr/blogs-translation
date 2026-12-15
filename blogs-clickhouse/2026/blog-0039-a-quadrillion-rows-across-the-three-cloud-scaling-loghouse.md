# 千万亿行、横跨三家云：LogHouse 的扩容之路

> 原文标题：A Quadrillion Rows across three Clouds: scaling LogHouse
> 原文链接：https://clickhouse.com/blog/a-quadrillion-rows-across-the-three-cloud-scaling-loghouse
> 发布日期：2026-06-30
> 原文作者：Sergey Veletskiy

---

## 核心要点

- LogHouse 现在存着 **431 PiB** 未压缩数据、**1.59 千万亿行（1.59 × 10¹⁵）**，横跨三家云、30 多个 region，任意 region 上的典型查询都在几百毫秒内返回。
- 相比两年前的 19 PiB，数据量涨了 **23 倍**（行数从 37 万亿涨到 1.59 千万亿）；落盘压缩后只剩 **27 PiB**，压缩比约 **16 倍**。
- 写入峰值达到 **80 GiB/s、每秒 1.9 亿行**，由 **33 个 geoshard（共 36 个 cell）** 承接；最忙的单个 cell 独自扛下 21 GiB/s、每秒 6100 万行。
- 写路径靠 **Async Inserts** 把大量小插入聚成大方块，`otel_logs` 的 batching ratio 约 **24×**、`text_log` 约 **4×**，把 `TOO_MANY_PARTS` 风险压了下去。
- 读路径靠**三级 Distributed 表**把 cell 与 region 藏起来，再用 `optimize_skip_unused_shards` + 基于 `system.clusters` 的字典做分片裁剪，一条本该打到 36 个 cell 的查询只打到 2 个。
- 带 `Region` 过滤的查询耗时从约 **1.6 秒（全 fleet 扇出）** 降到 **270 ms 以内**；跨洲查询 291 ms 反而比同云查询更快，因为瓶颈是扫描数据量而不是网络距离。

## 导读

这篇文章回答一个具体问题：当日志平台的写入量涨到每秒 1.9 亿行、数据分散在三家云的 30 多个 region 上时，怎么让写入可以随便水平切分，而读取侧却完全感觉不到底下有几十个集群。LogHouse 的答案是两侧分别解决——写入侧用 geosharding 加 cell、用 Async Inserts 治小写入、用日分区治 part 爆炸；读取侧用三级 Distributed 表加 sharding key 裁剪。读完你能拿到一套可复用的取舍框架：什么时候该复制拓扑、什么时候该让客户端感知、什么时候该老老实实退回本地表。

---

LogHouse 是 ClickHouse Cloud 内部的日志平台，现在存着 **431 PiB** 未压缩数据、共 **1.59 千万亿行**。它横跨三家云服务商的 30 多个 region，而在任意一个 region 上跑典型查询，都能在几百毫秒内返回结果。

这是系列文章的第三篇。第一篇里我们建起 LogHouse 并替掉了 Datadog，当时是 19 PiB；第二篇里我们越过了 100 PB，并引入了 SysEx——专为 system table 遥测打造的管道，如今与 OpenTelemetry 并存于我们的技术栈。三篇连起来是一条陡峭的曲线：从 19 PiB 到 431 PiB，两年涨了 23 倍；从 37 万亿行到 1.59 千万亿行。

## 引言

两年前架构很简单：每个 region 一个 ClickHouse 实例，谁要查日志就连到那个 region。在只有几个 AWS region、19 PiB 的规模下这没问题。到了 30 多个 region、431 PiB，就行不通了。

压力最早来自写路径。随着 ClickHouse Cloud 自身增长，流过它的数据量也在增长，峰值达到 **80 GiB/s、每秒 1.9 亿行**。要跟上这个节奏，写路径得做好两件事：水平扩展，以及在扩展的同时保持可靠。

第一个挑战的答案是 geosharding。写入停留在它到达的那个 region，避免跨 region 的出网费用，也让每个 region 能独立扩展。随着需求增长，繁忙的 region 可以有多个 cell，从而获得接近线性的扩展能力，且不影响系统其余部分。

代价在于：geosharding 是写入侧的决策，账单却记在读取侧。即便每个 region 只有一个 cell，「每个 region 一个数据源」这个模型在管理和使用上已经很别扭了；再引入 cell 就彻底维持不下去。而我们不愿意把这份复杂度推给查 LogHouse 的人。

所以我们决定把两侧调和起来：让写入想怎么切就怎么切，同时让读取表现得好像底下的拓扑根本不存在。本文剩下的部分就讲这件事——先讲写路径，再讲让 cell 创建变得透明的读层，最后讲我们开始撞到的扩展上限。

## 数字：千万亿行

今天 LogHouse 存着 **431 PiB** 未压缩数据、共 **1.59 千万亿行（1.59 × 10¹⁵）**，大约是两年前的 **23 倍**。

![loghouse_growth_2024_2026 (2).svg](https://clickhouse.com/uploads/loghouse_growth_2024_2026_2_502338d93f.svg)

| 系统 | 未压缩大小 | 行数 |
|:------:|:-----------------:|:----------------:|
| SysEx  | 335 PiB           | 1.48 千万亿 |
| OTel   | 95 PiB            | 109 万亿 |
| 合计  | 431 PiB           | 1.59 千万亿 |

[SysEx](/blog/scaling-observability-beyond-100pb-wide-events-replacing-otel)（负责导出 ClickHouse system table）占了总量的 78%、行数的 93%，这清楚验证了我们上一篇文章里押的那个架构赌注。OpenTelemetry 继续承担 stdout/stderr 中 info 级别及以上的采集，作为 crash-looping 服务的兜底——那种场景下 SysEx 抓不到 system table。

431 PiB 落盘后压到 **27 PiB**，压缩比约 16 倍，与 LogHouse 早期以来观察到的水平一致。多数表的保留期是 **180 天**，不少 SysEx 表保留到 **365 天**，给了用户足够长的排查与历史分析窗口。

### 增长从哪来

自上一篇文章以来我们加了新的数据源：OTel traces、Kubernetes 对象历史，以及通过 SysEx 采集的更多 system table。但增长的主要驱动力比这些都简单：ClickHouse Cloud 自己在长。更多客户意味着更多集群，也就意味着更多日志与事件、更多查询历史、更多系统遥测。数据量与我们所运营的集群数量大致线性相关。

### 背后的基础设施

LogHouse 现在跑在 **33 个 geoshard（共 36 个 cell）** 上，横跨三家云服务商，每个 cell 是一个独立的 ClickHouse Cloud 实例。多数 geoshard 只含一个 cell，但我们最繁忙的 region 有多个 cell。

![geo_sharding.png](https://clickhouse.com/uploads/geo_sharding_34d4e97f39.png)

峰值时系统摄入：

- **80 GiB/s** 未压缩数据
- **每秒 1.9 亿行**
- 来自**每秒约 5,800 次 insert**

![loghouse_sizes.png](https://clickhouse.com/uploads/loghouse_sizes_2810b815db.png)

我们最忙的单个 cell 峰值时处理 **21 GiB/s、每秒 6100 万行、每秒 620 次 insert**。

![cell_traffic_loghouse.png](https://clickhouse.com/uploads/cell_traffic_loghouse_4e4bf4c286.png)

### 为什么要造 cell

第一是爆炸半径。某个 cell（ClickHouse 集群）出问题时，只有流过它的日志受影响，region 其余部分读写照常。如果每个 region 只有一个 cell，任何运维故障都会让整个 region 失去可见性。

第二是与 data plane 对齐。ClickHouse Cloud 自身在底下就是按 cell 组织的，我们的日志基础设施可以镜像这个结构。这样每个 LogHouse cell 都能放进一个负载可预测、分布均匀的 Kubernetes 集群里，而不是逼着单个 Kubernetes 集群吞下整个 region 的日志流量。

---

## 立即开始

想看看 ClickHouse 在你自己的可观测性数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获赠 300 美元的免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=o11y&loc=blog-cta-1135-get-started-today-sign-up&utm_blogctaid=1135)

---

## 相互隔离的 cell 写入

当一个 cell 不够用时，我们在 region 内再加 cell，并以源 Kubernetes 集群作为二级 sharding key。只要客户端侧再做点工作，多造几个 cell 也完全可行。结果就是 36 个独立的 ClickHouse 集群并行写入，整条路径上没有任何争用点。

### 用 Async Inserts 驯服小写入问题

「cell 永远建在本地」解决了扩展问题，同时也把我们直接推进了每个 ClickHouse 用户迟早会遇到的失败模式。我们有几百个写入方（SysEx scraper、OTel collector、data-plane 服务），都在持续发数据，多数是小块。天真地直接打到 ClickHouse 上，每次同步 insert 都会变成独立的数据 part：每秒数千个碎片 part。每个新 part 都意味着 ClickHouse Keeper 里的一次元数据更新、一次刷盘网络传输，以及把小块合并成大块的 merge 压力。merge 调度器跟不上，ClickHouse 最终会用 `TOO_MANY_PARTS` 错误直接拒绝写入。

官方建议是每批至少 10,000–100,000 行，且每张表大约每秒最多 insert 一次。但要求几百个生产者在本机缓冲这么大的批次并不现实：数据有时效性，collector 一崩，手里攒的东西就全丢了。

Async Inserts 正面解决这个问题。它不再让每次小插入立刻在磁盘上生成新 part，而是把进来的行累积到服务端缓冲区里。当缓冲区达到配置的阈值（时间上限或数据量上限），累积的行会被一起刷出，成为一个规格合理的 part。

下面是我们最重的 cell 在高峰期两个最忙表的实际情况。

|                       |       `otel_logs`      |                  `text_log`                 |
|:---------------------:|:--------------------:|:-----------------------------------------:|
| 写入方                | OTel collector       | SysEx scraper                             |
| 客户端插入大小        | 约 8 MiB，波动很小   | 波动极大——p50 23 MiB，p99 696 MiB          |
| 客户端每小时 insert 数 | 290,284              | 74,373                                    |
| 每小时创建的 part 数  | 12,082               | 18,197                                    |
| 聚合比                | 约 24×               | 约 4×                                     |
| 结果 part 大小        | 195 MiB / 17.8 万行  | 311 MiB / 91.1 万行                       |


`otel_logs` 正是 Async Inserts 设计时针对的典型场景：几百个 OTel collector 稳定地发来约 8 MiB 的写入。大约 24 次这样的写入被合并成一个 part，把 part 创建速率压下去一个数量级以上。

`text_log` 的形态完全不同。我们的 SysEx scraper 在发送前已经做了激进批处理，单次请求从 23 MiB 到接近 700 MiB。我们有意不再加大客户端侧批处理，因为 scraper 上更大的缓冲区意味着显著的内存压力和不少基础设施改造。所以聚合比只有 4×。但在这个量级上，4× 也是大赢：单 cell 单表每小时从 74,373 个 part 变成 18,197 个，相当于 Keeper 里每小时少掉约 56,000 条 part 创建记录，merge 调度器也少处理 56,000 个条目。

写入形态差异很大，结果却一致：part 落在 195–311 MiB、17.8 万–91.1 万行这个区间。

### 选对分区键

正如[分区最佳实践](/docs/best-practices/choosing-a-partitioning-key)指南所说，ClickHouse 里的分区首先是一种数据管理手段。它决定数据在磁盘上如何组织、TTL 策略如何丢弃旧数据、part 如何合并——因为 ClickHouse 只合并同一分区内的 part，绝不跨分区合并。关键约束是基数：指南建议不同分区值控制在 100–1,000 个以内，以保证 part 数量可控。

![partitioning_loghouse.png](https://clickhouse.com/uploads/partitioning_loghouse_19bcfa6c4a.png)

_示例分区策略。更详细的解释见[文档](https://clickhouse.com/docs/partitions)。_

我们多数 SysEx 表按月分区。配上 180 天或 365 天的 TTL，任意时刻只有 6 到 12 个活跃分区，稳稳落在建议范围内，也与保留策略对得整齐。

对最大的表（比如 `text_log`），按月分区成了问题，而我们花了一段时间才看清原因。不是因为 merge 太慢。在最大的表上，单个月份会累积大量已达最大合并体积（150GB）的 part，于是 ClickHouse [停止继续合并](https://clickhouse.com/docs/merges)。这个体积本身是个可以调大的设置，但更大的 part 会拖累读取性能，所以靠合并硬扛不是答案。月内的 part 数量只会继续爬升，把我们推向 too-many-parts 的天花板。

为解决这一点，我们把分区从按月改成按日。配上 180 天 TTL，这样约有 180 个活跃分区，仍舒适地落在建议的基数范围内。每个分区接收的 insert 变少，part 保持更小更可控，merge 也跟得上。TTL 删除同样更干净，因为 ClickHouse 可以用一次元数据操作丢掉整天分区。代价是跨长时间范围的查询现在要碰更多分区，但实践上 LogHouse 用户大多按较窄的时间窗过滤，所以这很少成为问题。

### OTel 数据的可靠投递

在[上一篇文章](https://clickhouse.com/blog/scaling-observability-beyond-100pb-wide-events-replacing-otel)里，我们讲了 SysEx 的拉取式模型，以及它如何天然处理回填、避免数据丢失。我们的 OTel 管道（仍承载 95 PiB、109 万亿行）需要自己的可靠性方案。

Async Inserts 和分区帮我们走了很远，但它们救不了更难的那个问题：目标 ClickHouse cell 本身不可用时怎么办？collector 的内存缓冲区有限，而日志不会因为没准备好就停下来。

OpenTelemetry 在 insert 失败时的默认行为是把批次缓存在内存里重试。我们的管道起初就是这样：collector 把失败批次留在内存，Horizontal Pod Autoscaler（HPA）加副本以应对上涨的内存压力。问题在容量：内存缓冲区受 pod 内存上限约束，而 HPA 扩容需要时间——一次足够长的 LogHouse 故障能同时跑赢这两者。

所以我们在底下垫了一层 S3。collector 默认仍把失败批次缓存在内存，但内存紧张时缓冲区会溢出到 S3 桶——一个持久、几乎无上限的后备。后台进程排空这个桶，一旦 cell 恢复健康就对着 LogHouse 重试这些批次。批次成功插入后即从 S3 移除。

于是 LogHouse 故障从数据丢失变成了摄入延迟。**内存缓冲区吸收短时中断，S3 兜住长尾**，ClickHouse 恢复后按自己的节奏消化积压。我们用一点点写入延迟换来了安静得多的失败模式：管道不健康时，collector 不崩、不丢数据、也不需要人工介入恢复。

{{< figure src="/images/posts/clickhouse/blog-0039-a-quadrillion-rows-across-the-three-cloud-scaling-loghouse/01-loop.svg" caption="OTel 写入的三级缓冲：内存吸收短时抖动，S3 承接长尾，cell 恢复后由后台进程重放并清理——故障被降级为延迟，而不是丢数据。" >}}

Async Inserts、日分区、S3 兜底都不是什么英雄式的大修——它们是我们一直在调的曲线上的一些点。写路径我们是持续微调的：这里挪一个 Async Insert 阈值，那里改一个分区键，某个索引不再划算就撤掉。

## 跨云、跨 region 的低延迟分布式查询

在此之前，读 LogHouse 意味着你得知道数据在哪。每个 region 是独立 ClickHouse 实例、有自己的 FQDN，用户通过 `clickhouse-client` 或每 region 一个 Grafana 数据源直连自己关心的 region。哪怕只有十几个 region，这在管理和使用上都很别扭，而情况还要变糟：一旦我们把繁忙 region 切成多个 cell，用户不仅要知其 region，还要知其在哪个 cell。这条线我们不想跨过去。

所以我们在给任何 region 加第二个 cell 之前，就先引入了 [Distributed 表](https://clickhouse.com/docs/engines/table-engines/special/distributed)——它是创建 cell 的前提，而不是后果。目标是一个完全隐藏拓扑的单一端点：用户查一张表，路由在底下发生。

这些表也让 ClickStack 好用得多。有段时间我们一直想把更多内部可观测性工作流搬进 ClickStack 的界面。此前 Grafana 依赖 region 感知的路由，用户必须先选定某个区域数据源才能查数据。在通用可观测性界面里复制这套模型和 UI 逻辑并不现实。Distributed 表去掉了这层复杂度，让用户通过单一逻辑数据源就能跨 region 查询。

### 三级表结构

做到这点不止需要单一端点。我们需要一个能对用户隐藏 cell 与 region、同时保留高效路由、并允许底层拓扑随时间演进的层级结构。

我们用三级表结构解决了这个问题，三层使用完全相同的 schema，在每个 cell 上以一致方式部署。

{{< figure src="/images/posts/clickhouse/blog-0039-a-quadrillion-rows-across-the-three-cloud-scaling-loghouse/02-flow.svg" caption="三级表结构：全局 Distributed 表按 region 名做 sharding key 裁剪，区域 Distributed 表用 Kubernetes Service 寻址本 region 的 cell，最底层才是 SharedMergeTree 里的真实数据——用户只见最上一层。" >}}

![three_level_table_hierarchy.png](https://clickhouse.com/uploads/three_level_table_hierarchy_d0f8970595.png)

_Distributed 表是位于物理表与 cell 之上的虚拟联邦层。在 LogHouse 里，它们提供一个稳定的查询端点，透明地把请求路由到跨 cell、跨 region。虽然图里画成单个逻辑层，Distributed 表本身不存任何数据，且必须在每个 ClickHouse 节点上分别创建。_

最底层是 SharedMergeTree 表中的真实数据，比如 `otel.generic_logs_0`。

其上是**区域 Distributed 表**（`otel.generic_logs_region`），引用名为 `regional` 的集群。这个集群只列出本 region 内的 cell，以 Kubernetes Service 寻址，因此流量从不离开 Kubernetes 集群，也没有 Istio 或 NLB 开销。

最上层是全局 Distributed 表（`otel.generic_logs`），引用名为 `global` 的集群。这个集群列出每个 region，通过 Istio endpoint 寻址（也就是 ClickHouse Cloud 客户所用的同一批负载均衡器）。关键在于，这个集群配置里的 `shard_name` 被设成 region 名。这对分片裁剪很重要。


```sql
-- 第 1 级：全局 —— 覆盖所有 region 与云
otel.generic_logs
  Engine: Distributed('global', 'otel', 'generic_logs_region', sharding_key)

-- 第 2 级：区域 —— 覆盖同一 region 内的多个 cell
otel.generic_logs_region
  Engine: Distributed('regional', 'otel', 'generic_logs_0')

-- 第 3 级：本地 —— 真正的数据
otel.generic_logs_0
  Engine: SharedMergeTree
```

这个层级让新增 region（往 `global` 集群配置加一条）或给热点 region 加 cell（往该 region 的 `regional` 集群配置加条目）都变得容易，且无需改动用户查询的表。Distributed 表充当稳定的 API 契约：用户永远查全局表，路由透明发生。

每个 cell 有自己独立的 `remote_servers` 配置。本 region 与本 cell 永远表示为 `localhost`，因此不需要离开 region 的查询从不碰网络。

除了隐藏拓扑，Distributed 引擎在这个量级上还给了我们两样东西。

第一，它们对所有 cell 维护持久的连接池，免掉了每次查询的 DNS 解析、TLS 握手和连接建立。当你跨 36 个 cell 查询时，这一点很关键。

第二，它们内置重试逻辑：当到远端 cell 的连接因瞬时网络问题或过期池化连接而失败时，引擎会用新连接重试。当瞬时故障在跨云边界上规律性发生时，这必不可少。

第三块是 sharding key 支持，它才是真正让 SELECT 延迟保持低位的东西，下一节单独讲。

### 用 `optimize_skip_unused_shards` 保持查询快

多数 LogHouse 查询长这样：「给我看 region Y 里 namespace X 最近一小时的日志。」时间和 namespace 由分区（`EventDate`）与主键（`Namespace`、`EventTime`）处理。那 region 呢？

一张全局 Distributed 表很容易写对，也很容易变慢。放任不管，它回答每个查询的方式都是扇出到全部 36 个 cell，然后等最慢的那个——即便数据完全只在一个 region 里。那条长尾就是问题的全部：每一次跨 region 跳转，都是过期连接或慢 cell 可能毁掉 p99 的新地方。

解法是 ClickHouse 的 `optimize_skip_unused_shards` 设置配合 sharding key。如果 Distributed 表知道某个 region 的数据在哪个 cell，它就能跳过其余所有 cell。

我们不想手工维护 region→shard 的映射，而是想让它直接来自 ClickHouse 已经知道的集群拓扑。一个源自 `system.clusters` 的字典正是干这个的——它把 `global` 集群布局提升成可当作 sharding-key 函数来调用的东西。这不是字典最显眼的用法，但很干净，而且因为我们经常加 region 和 cell，我们让它以较短的生命周期刷新，保证映射永不过期：

```sql
CREATE DICTIONARY default.regionToShard
(
    `region` String,
    `shardID` Int64
)
PRIMARY KEY region
SOURCE(CLICKHOUSE(
    QUERY 'SELECT shard_name AS region, shard_num - 1 AS shardID
           FROM system.clusters
           WHERE name = ''global'''
))
LIFETIME(MIN 0 MAX 300)
LAYOUT(COMPLEX_KEY_HASHED())
```

全局 Distributed 表用 `dictGet('default.regionToShard', 'shardID', Region)` 作为 sharding key。现在，当查询包含 `WHERE Region = 'us-east-1'` 且启用了 `optimize_skip_unused_shards`，ClickHouse 会求值 sharding key 表达式、确定哪些 cell 匹配，然后只把查询发到那里。一条本要碰 36 个 cell 的查询，现在只碰两个。

![query_routing_loghouse.png](https://clickhouse.com/uploads/query_routing_loghouse_1d477af092.png)

同一套机制当然也能下推到区域层——在 region 的各 cell 之间裁剪——但这些 cell 物理上很近，收益不足以抵消复杂度，所以我们没做。价值基本上全在 region 级裁剪上。

### 实际延迟

为了具体化，考虑一个典型查询模式——统计最近一小时各 region 的 `otel-collector` 错误：


```sql
SELECT
    Region,
    count() AS errors
FROM otel.generic_logs
WHERE (EventDate = today()) AND (EventTime >= (now() - toIntervalHour(1))) AND (SeverityText = 'ERROR') AND (Namespace = 'o11y') AND (PodName LIKE 'loghouse-agent%')
GROUP BY ALL
ORDER BY ALL ASC
SETTINGS force_optimize_skip_unused_shards = 0

    ┌─Region───────────────┬─errors─┐
 1. │ af-south-1           │      3 │
 2. │ ap-east-1            │      2 │
 3. │ ap-northeast-1       │     37 │
 4. │ ap-northeast-2       │      2 │
 5. │ ap-south-1           │     52 │
 6. │ ap-southeast-1       │     42 │
 7. │ ap-southeast-2       │     25 │
 8. │ asia-northeast1      │     14 │
 9. │ asia-southeast1      │     32 │
10. │ australia-southeast1 │      2 │
11. │ australiaeast        │      1 │
12. │ ca-central-1         │      2 │
13. │ eastus2              │      1 │
14. │ eu-central-1         │    169 │
15. │ eu-north-1           │      6 │
16. │ eu-west-1            │    218 │
17. │ eu-west-2            │     53 │
18. │ europe-west2         │      4 │
19. │ europe-west3         │      1 │
20. │ europe-west4         │    194 │
21. │ germanywestcentral   │      9 │
22. │ il-central-1         │      2 │
23. │ sa-east-1            │      1 │
24. │ us-central1          │     79 │
25. │ us-east-1            │    535 │
26. │ us-east-2            │    216 │
27. │ us-east1             │     27 │
28. │ us-west-2            │    260 │
29. │ westus3              │      2 │
    └──────────────────────┴────────┘

29 rows in set. Elapsed: 1.591 sec. Processed 33.39 million rows, 248.34 MB (20.99 million rows/s., 156.13 MB/s.)
Peak memory usage: 299.57 MiB.
```

**不带 `Region` 过滤**时，它扇出到全部 36 个 cell。查询返回了 29 个有错误的 region，耗时约 **1.6 秒**，处理 3300 万行。这比典型的全 fleet 查询要慢，而 `text_log` 恰好说明了原因：协调节点撞上五个过期的池化 TCP 连接，其中之一连的是 `asia-southeast1`。到新加坡的完整 TCP+TLS 握花费了约 700 ms，之后新加坡 cell 又需要约 600 ms 执行并回流结果。本地计划、主键裁剪和聚合加起来只有约 75 ms——剩下的正是在规避的那条长尾。

**过滤到本 region**（`Region = 'us-east-2'`，查询发起处），类似的按组件统计错误的查询在 **270 ms** 完成，处理 270 万行。

```sql
SELECT
    LA['component'] AS component,
    count() AS errors
FROM otel.generic_logs
WHERE (EventDate = today()) AND (EventTime >= (now() - toIntervalHour(1))) AND (SeverityText = 'ERROR') AND (Namespace = 'o11y') AND (PodName LIKE 'loghouse-agent%') AND (Region IN ('us-east-1'))
GROUP BY ALL
ORDER BY ALL ASC

 ┌─component────┬─errors─┐
 │              │      3 │
 │ fileconsumer │    612 │
 └──────────────┴────────┘

2 rows in set. Elapsed: 0.831 sec. Processed 9.55 million rows, 240.12 MB (11.48 million rows/s., 288.83 MB/s.)
Peak memory usage: 386.84 MiB.
```

过滤到跨云、跨洲的 region（`Region = 'europe-west4'`），我们只看到约 **291 ms**——实际上比同云查 us-east-1 还快。跨洲网络跳转带来真实但适度的成本；主导因素其实是每个 cell 要扫多少数据，而 `europe-west4` 恰好行数更少（281 万行）。

```sql
SELECT
    LA['component'] AS component,
    count() AS errors
FROM otel.generic_logs
WHERE (EventDate = today()) AND (EventTime >= (now() - toIntervalHour(1))) AND (SeverityText = 'ERROR') AND (Namespace = 'o11y') AND (PodName LIKE 'loghouse-agent%') AND (Region IN ('europe-west4'))
GROUP BY ALL
ORDER BY ALL ASC

 ┌─component────┬─errors─┐
 │              │     41 │
 │ fileconsumer │    136 │
 └──────────────┴────────┘

2 rows in set. Elapsed: 0.291 sec. Processed 2.81 million rows, 60.71 MB (9.65 million rows/s., 208.60 MB/s.)
Peak memory usage: 275.53 MiB.
```

**过滤到多个 region**（`Region IN ('europe-west4', 'us-east-1', 'us-east-2')`），总延迟落在约 **900 ms**。各 cell 并行执行，所以总耗时由最慢的那个决定，而不是它们的和。


```sql
SELECT
    Region,
    LA['component'] AS component,
    count() AS errors
FROM otel.generic_logs
WHERE (EventDate = today()) AND (EventTime >= (now() - toIntervalHour(1))) AND (SeverityText = 'ERROR') AND (Namespace = 'o11y') AND (PodName LIKE 'loghouse-agent%') AND (Region IN ('europe-west4', 'us-east-1', 'us-east-2'))
GROUP BY ALL
ORDER BY errors DESC

 ┌─Region───────┬─component────┬─errors─┐
 │ us-east-1    │ fileconsumer │    612 │
 │ us-east-2    │ fileconsumer │    193 │
 │ europe-west4 │ fileconsumer │    132 │
 │ europe-west4 │              │     41 │
 │ us-east-1    │              │      3 │
 │ us-east-2    │              │      1 │
 └──────────────┴──────────────┴────────┘

6 rows in set. Elapsed: 0.909 sec. Processed 15.23 million rows, 388.90 MB (16.75 million rows/s., 427.70 MB/s.)
Peak memory usage: 385.83 MiB.
```

只要 LogHouse 用户带上 `Region` 过滤，查询都能在远低于一秒内返回，延迟由匹配 cell 需要扫描的数据量主导，而不是它们在世界上的位置。那一个过滤条件配合 sharding key 机制，正是让一张全局 Distributed 表感觉像本地表的原因。

### 什么时候本地表才是对的

有一种模式值得特别说明。Distributed 表是读日志的正确默认，但当查询包含 JOIN 或子查询时需要当心。

多数日志排查只需要 join 或关联已经落在同一个 cell 本地的数据。看这个朴素查询：

```sql
SELECT col1, col2
FROM otel.generic_logs
WHERE Region = 'us-east-1'
  AND col3 IN (SELECT col4 FROM otel.generic_logs_0 WHERE ...)
```

外层查询仍然受益于 `optimize_skip_unused_shards`，只会在相关 cell 上跑。子查询在那个同一个 cell 上对 `generic_logs_0` 本地执行，不经过分布式解析。

### 全 fleet 查询：当你真的需要全部

有时 LogHouse 用户确实需要全 fleet 可见性，无论是跨 region 分析、全 fleet 的版本发布验证，还是排查一个不属于任何单一 region 的模式。这类查询在每个 cell 上并行执行，而如上文数字所示，即便跨洲扫几十 GB 也表现良好。

不过我们实际跑的全 fleet 查询并不总是简单计数。下面是一个真实例子，跨全部 36 个 cell 处理 50 GB 日志数据：


```sql
SELECT
    Timestamp,
    Body,
    SeverityText,
    ServiceName,
    PodName,
    ContainerName,
    Region,
    Cell,
    Namespace,
    LogAttributes AS LA,
    ResourceAttributes AS RA
FROM otel.generic_logs
WHERE ((EventTime >= (now() - toIntervalMinute(5))) AND (EventTime <= now())) AND (EventDate = today()) AND (Namespace = 'o11y')
ORDER BY Timestamp DESC
LIMIT 500

 500 rows in set. Elapsed: 1.501 sec. Processed 646.35 million rows, 49.64 GB (430.68 million rows/s., 33.08 GB/s.)
Peak memory usage: 1.06 GiB.
```

50 GB、跨三家云、不到两秒。全 fleet 分析是可用的探索工具，而不只是最后手段。

有两点需要注意。全 fleet 延迟由最慢的 cell 兜底，所以一次网络抖动就能拖住总耗时。这对临时分析没问题，对任何要告警的东西都不合适。另外 `skip_unavailable_shards` 默认保持关闭——当一个 cell 不可用时，我们宁愿大声失败，也不愿静默返回不完整结果。确实有场景需要时，我们会手动开启。

> 💡 **译注**：为什么全 fleet 查询要关掉 `skip_unavailable_shards`，宁可失败？因为 Distributed 引擎默认会跳过失败的 shard 并返回部分结果——在监控或发布验证这类场景里，"少了一个 region 的 535 个错误"看起来和"真的只有这么多错误"完全一样，没人能分辨。静默的不完整比显式的报错危险得多。反过来，对临时的探索式分析，跳过不可用分片让人至少能先看到能看的数据，所以才保留手动开启的开关。

## 下一步

LogHouse 从来不是"做完了"的。两年前它是单云 19 PiB、每 region 一个 ClickHouse 实例、连到那个 region 直接查。今天是三家云上的 400+ PiB，藏在一张 Distributed 表后面，表下是每一个 cell。每一步都逼我们重建点东西：先是摄入管道，然后是采集模型与 schema，再是这里讲的读写两层。

我们正在做的几件事：

**降低内存占用。** 随着表变大，主索引和 granule 元数据的内存占用已成为真实约束。我们最近采用了 adaptive granularity 与 primary key cache 把内存用量拉回可控。这两件事都足够大，我们很可能把下一篇文章专门献给它们。

**收紧 async insert 的持久性。** 我们目前跑在 `wait_for_async_insert=0`，也就是客户端发完即忘，写入延迟低、客户端缓冲小。代价是批次一旦进入缓冲，客户端就已经走了，如果刷盘在完成前被打断，没有任何东西会重试它。切到有确认的 async insert，并教会客户端处理随之而来的反压，是我们清单上的下一项。

**对客户零影响的 SysEx 采集。** 目前还有些 system table 数据我们不采集，因为从繁忙的 ClickHouse 实例上拉取可能影响客户负载。我们计划改为直接从对象存储读这些数据，完全绕开活跃实例。这样就能在不影响客户的前提下补齐遥测里剩下的缺口。

**更多 OTel traces 与 metrics。** 除了补 SysEx 的缺口，我们还想拓宽 LogHouse 存储的遥测范围，尤其是 OTel traces 和 OTel metrics。基础设施已就绪，下一步是确保在大规模引入这些新数据类型时，摄入、保留和查询模式都能撑住。

---

## 总结

- **读写两侧的复杂度必须有一侧承担。** geosharding 让写入自由切分，但「每 region 一个数据源」的模型撑不住；LogHouse 的选择是把复杂度收进 Distributed 表这一层，而不是推给查询者。
- **cell 的第一价值是爆炸半径，第二是扩展粒度。** 一个 cell 故障只影响流过它的日志；把 cell 对齐到 data plane 的 Kubernetes 集群，还能让负载均匀分布。
- **Async Inserts 治的是 part 创建速率，不是写入量。** 判断是否需要它，看的是「每秒插入次数 ÷ 每批行数」是否远低于 10,000–100,000 行的建议，`otel_logs` 的 24× 和 `text_log` 的 4× 都来自这个视角。
- **分区是数据管理手段，不是查询优化手段。** 大表按月分区会把 part 数推向 150GB 合并上限，改成按日分区后 part 更小、TTL 删除更干净，代价是长范围查询要碰更多分区。
- **分片裁剪靠 sharding key 与集群拓扑的一致性。** `shard_name` 设成 region 名、字典从 `system.clusters` 读取并短周期刷新，才能让 `optimize_skip_unused_shards` 把 36 个 cell 收窄到 2 个。
- **延迟的主导因素通常是扫描量，不是物理距离。** 跨洲的 `europe-west4` 查询（291 ms）比同云的 us-east-1（831 ms）更快，因为前者只有 281 万行要扫。

一句话概括：让写入随便切，让读取看不见切——Distributed 表加 shard pruning 是 LogHouse 把 36 个集群变成一张表的关键。
