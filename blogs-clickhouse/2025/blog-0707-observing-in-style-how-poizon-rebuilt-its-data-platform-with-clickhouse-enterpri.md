# 有型地观测：Poizon 如何用 ClickHouse Enterprise Edition 重建数据平台

> 原文标题：Observing in style: How Poizon rebuilt its data platform with ClickHouse Enterprise Edition
> 原文链接：https://clickhouse.com/blog/observing-in-style-how-poizon-rebuilt-its-data-platform-with-clickhouse-enterprise-edition
> 发布日期：2025-03-30
> 原文作者：Poizon

---

## 核心要点

- 得物（Poizon）的 trace 数据量自 2022 年起从每日**数百 TB 涨到数 PB**，增长约 **30 倍**，旧的自建「存算一体」架构无法承受。
- 迁移到阿里云 ClickHouse Enterprise Edition（即 ClickHouse Cloud）后，写入速度最高达 **2000 万行/秒**，40 万行的大请求约 **1 秒**处理完。
- 存算分离让存储落在 OSS 这类共享对象存储上、计算节点无状态，横向扩容是**分钟级**且扩容期间集群可读写。
- 存储成本在超大规模场景下降低 **70% 以上**，整体基础设施成本下降 **60%**；按量计费最小粒度 **1 CCU**（约 1 核 4 GB），按秒计费。
- `SharedMergeTree` 引擎兼容社区版的 `MergeTree`，建表语句会被自动改写（如 `ReplacingMergeTree` → `SharedReplacingMergeTree`），迁移无需改 DDL。
- Parallel Replica 把查询分发到多节点并行执行，特定场景下查询速度提升最多 **2.5 倍**。

## 导读

这是一份客户案例：得物把每天数 PB 的 trace 数据从自建的 ClickHouse 集群搬到了存算分离的 ClickHouse Enterprise Edition。文章先讲清旧架构的四个痛点——成本、扩展性、容灾、写入负载均衡，再逐项说明新架构如何解决：`SharedMergeTree` 让计算节点无状态、扩容无需搬数据；Keepers 加共享对象存储让单节点故障不影响服务；按量计费的 1 CCU 粒度让成本随流量走。读完后你可以对照自己的集群，判断「分片 + 本地盘」这套架构在什么规模上会开始成为负担，以及换成存算分离后运维方式会怎么变。

---

![Customer Story blog cover - yellow-2.png](https://clickhouse.com/uploads/Customer_Story_blog_cover_yellow_2_509eee3c28.png)

[得物（Poizon）](https://www.dewu.com/)是中国最大的奢侈品电商平台之一。它 2015 年以球鞋爱好者的交易市场起步，多年来扩展到服装、手袋、腕表、电子消费品等品类，赢得了数千万 Z 世代与 Alpha 世代消费者的关注与忠诚。

但和许多高速成长的创业公司一样，成功也带来了新挑战。这个平台的可观测性系统每天产生 PB 级的 trace 数据、数万亿条 span 记录，需要高效的实时处理和成本可控的存储方案。Poizon 的基础设施最初建立在传统的存算一体架构上，很快就开始跟不上数据量的暴涨。计算与存储资源必须一起扩容，成本高、效率低；而集群扩容又引入了运维复杂度，在大促期间还会拖慢性能。

为了解决这些问题，Poizon 团队转向阿里云 ClickHouse Enterprise Edition（也就是 [ClickHouse Cloud](https://www.alibabacloud.com/en/product/clickhouse)），从底层重建了数据基础设施。通过采用存算分离架构、并把 AutoMQ 与 Kafka 等技术同 ClickHouse 集成，他们搭出了一套成本高效、性能与可扩展性都足以支撑用户规模与数据需求增长的可观测性平台。

## 规模带来的成长的烦恼

Poizon 的可观测性平台在分布式链路追踪系统中用 ClickHouse 作为 trace 索引数据的存储引擎，每天管理数千万条 trace 记录。从一开始，ClickHouse 出色的性能以及在超大规模下仍能提供极快查询响应的能力，就让它成为实时分析与监控的理想选择。

<img preview="/uploads/396323659_40586180_b4d0_4cf5_a28a_6fee1272293a_490159e965.png"  src="/uploads/396323659_40586180_b4d0_4cf5_a28a_6fee1272293a_490159e965.png" alt="Poizon arc" class="h-auto w-auto max-w-full"  style="width: 100%;"/>

然而随着业务扩张、数据量飙升，平台面临双重挑战：既要保证高性能的实时查询，又要优化存储成本，同时还得应对日益复杂的集群维护。尽管早期取得了成功，这套基于云盘的自建开源分布式架构逐渐暴露出局限：

### 成本上升

自 2022 年以来，Poizon 的 trace 数据量从每日数百 TB 增长到数 PB，涨幅 30 倍。这种增长加剧了冷热数据存储管理的成本压力，让旧系统难以为继。

### 扩展性差

作为领先的电商平台，Poizon 在双 11、618 这类大型购物节期间会遇到巨大的流量峰值。要在这些峰值期间保持稳定运行，就必须频繁扩容集群。但扩容耗时且具有破坏性，往往需要暂停写入并做大量协调。由此带来的停机与维护工作量，使可扩展性成为一个长期难题。

### 容灾能力有限

为了控制成本，Poizon 采用单副本存储策略，而不是多副本冗余。这种做法省钱、占用资源少，但削弱了系统从故障中恢复的能力。在稳定性与数据安全至上的今天，这个取舍越来越难以维持。

### 写入负载均衡复杂

把写请求均衡分布到各节点上，又增加了一层运维复杂度。每次集群扩容都要和上游服务协调，把数据分布重新均衡到新节点上。这虽然保证了扩容后集群的性能，但也需要细致的管理——包括微调数据分配、维持写入负载均衡——给工程团队带来了额外开销。

## 为什么选择 ClickHouse Enterprise Edition

对 Poizon 团队来说，问题不是 ClickHouse 能否满足实时可观测性需求，而是如何在保留其性能优势的同时，解决不断上升的成本、扩展性瓶颈和运维复杂度。

认清自建方案的局限之后，Poizon 的工程师开始考察 ClickHouse Enterprise Edition（也就是 ClickHouse Cloud）。他们立刻被其[存算分离](https://clickhouse.com/docs/en/guides/separation-storage-compute)吸引——这提供了一种更高效的方式来管理计算与存储资源。与社区版相比，企业版引入了专为高性能数据处理、实时查询和存储管理设计的先进特性与架构。

<img preview="/uploads/poizon_2_3f6c2dd8f5.png"  src="/uploads/poizon_2_3f6c2dd8f5.png" alt="Poizon arc" class="h-auto w-auto max-w-full"  style="width: 100%;"/>

ClickHouse Enterprise Edition 的核心创新是存算分离架构。通过把计算资源与存储解耦，这一设计带来了更高的系统弹性与可扩展性。存储资源通过 Amazon S3 或阿里云 OSS 这类共享存储统一管理，计算节点则可以根据工作负载需求独立扩缩容。这种灵活性让 Poizon 这样的电商平台更容易应对购物高峰期的流量激增。

企业版还引入了 serverless 计算模型，让平台能根据实际负载自动调整计算资源规格。与传统的固定资源模型不同，这种 serverless 架构支持弹性伸缩，只在需要时分配计算资源。结果是资源成本显著降低，系统稳定性也更好——即便在意外流量峰值期间也是如此。

### SharedMergeTree 表引擎

ClickHouse Enterprise Edition 中的 [SharedMergeTree 引擎](https://clickhouse.com/docs/en/cloud/reference/shared-merge-tree)是实现存算分离架构的关键组件。它优化了对 Amazon S3、Google Cloud Storage、MinIO 和阿里云 OSS 等共享存储系统的支持。SharedMergeTree 与社区版的 MergeTree 引擎完全兼容，迁移因此很简单：为社区版写的建表语句会被自动转换成企业版引擎专用的形式（如下图所示）。企业无需修改 DDL 就能完成迁移。

```sql
CREATE TABLE T (id UInt64, v String)
ENGINE = ReplacingMergeTree
ORDER BY (id);

SELECT engine
FROM system.tables
WHERE name = 'T';

┌─engine────────────────────┐
│ SharedReplacingMergeTree  │
└───────────────────────────┘
```

*建表语句被自动转换为 SharedMergeTree 引擎。*

与传统 ClickHouse 集群架构相比，SharedMergeTree 引擎在多个方面改善了数据存储与查询性能：

#### 支持共享存储

所有数据都存放在共享存储中，计算节点直接访问它来完成查询与分析。这彻底把存储与计算解耦，计算节点不再需要持有数据副本，冗余更少、资源利用更高效。

#### 无状态计算节点

计算节点不再存储数据副本，而是按需从共享存储拉取数据。这让每个计算节点都是「无状态」的，可扩展性与容错能力都得到提升。在流量峰值期间，新节点可以快速加入并立即开始工作，无需数据重分布或迁移。

#### 简化集群管理

用户不再需要管理传统的分片或分布式表。使用 SharedMergeTree 引擎，建一次表就够了，从而简化了集群管理流程、降低了维护开销、提升了效率。

### 横向扩展

对 Poizon 这样的领先电商平台来说，要在节假日和特殊促销这类流量高峰期间维持高可用，系统必须能够快速、可靠地扩容。由 SharedMergeTree 引擎驱动的 ClickHouse Enterprise Edition 提供了分钟级横向扩展能力。即便在扩容过程中，集群也保持完全可用，读写活动不中断。

<img preview="/uploads/Blog_Dewu_202412_V3_0_8cd44768eb.png"  src="/uploads/Blog_Dewu_202412_V3_0_8cd44768eb.png" alt="Poizon arc" class="h-auto w-auto max-w-full"  style="width: 100%;"/>

*ClickHouse 横向扩展期间的元数据同步过程。*

横向扩展的实际过程是这样的：

1. 加入新节点（Server-3）：需要更多算力时，新节点向集群的元数据管理系统（例如 Keeper）注册，并开始监听元数据变更。

2. 元数据同步：新节点随后从 Keeper 同步最新的元数据，过程中不加集群锁，保证其他节点继续无中断运行。

3. 立即处理查询：同步完成后，新节点立刻开始处理查询、从共享存储访问数据，不存在停机窗口。

这个过程帮助 ClickHouse Enterprise Edition 在高负载下实现弹性伸缩，保证集群稳定与业务不中断。

## Poizon 的新数据架构

借助 ClickHouse Enterprise Edition 的先进特性，Poizon 的可观测性平台在写入、查询、容灾和弹性方面都得到了全面优化。成果是一套高效、高性能的分布式可观测系统。

<img preview="/uploads/poizon_4_f5d8e7bee2.png"  src="/uploads/poizon_4_f5d8e7bee2.png" alt="Poizon arc" class="h-auto w-auto max-w-full"  style="width: 100%;"/>

*Poizon 的新数据架构：用批处理与 span 结构优化数据处理。*

从自建的 ClickHouse Community Edition 升级到 Enterprise Edition，带来了许多切实的变化与收益，其驱动力正是存算分离。其中一个重要改进是消除了分片——不再需要跨不同节点和本地表管理数据与写入流量。

在企业版中，业务写入操作面向整个集群，简化了写入逻辑。这一变化解决了分片间流量与数据分布均衡的老大难问题，让运维更顺畅、效率更高。

### 写入优化

ClickHouse Enterprise Edition 让 Poizon 团队从多个角度优化写入操作，在节点间平衡负载，提升性能与稳定性。

![poizon_chart_1.png](https://clickhouse.com/uploads/poizon_chart_1_e10afa6785.png)

*监控界面显示的「每秒插入行数」达到数万量级。*

#### 负载均衡

借助负载均衡（LB），写请求被均匀分布到各个计算节点，避免单个节点过载，提升系统稳定性。LB 在正常情况下使用轮询（round-robin，RR）模式。但在集群版本升级、节点批量重启，或某个节点进行故障重建时，它会自动切换到加权轮询（weighted round-robin，WRR）模式，保证操作无缝、不影响整个集群。

#### 性能收益

企业版的 serverless 架构意味着，在分布式可观测场景下，Poizon 能支持高达每秒 2000 万行的写入速度。诸如写入 40 万行这样的大请求，已被优化到约 1 秒完成。

### 查询优化

ClickHouse Enterprise Edition 也在查询性能上带来了改进：响应更快，同时占用资源更少。

![poizon_char_2.png](https://clickhouse.com/uploads/poizon_char_2_2682732722.png)

*监控界面显示运行中的查询、失败查询、失败插入与延迟查询。*

#### 并行查询

Parallel Replica 特性把查询分发到多个节点并行处理，从而提升效率。在特定场景下，这种并行方式能把查询速度提升最多 2.5 倍。整体而言，Poizon 新系统的查询效率与自建的开源 ClickHouse 相当。

```sql
SELECT trace_id, span_id, duration
FROM span_index
WHERE service = 'order-xxx'
  and startTime between '2024-11-23 16:00:00' and '2024-11-23 17:00:00'
ORDER BY duration DESC
LIMIT 0, 30
SETTINGS max_threads = 16, allow_experimental_parallel_reading_from_replicas = 1;
```

*使用 parallel replica 优化分布式查询性能的示例查询。*

#### 索引优化

通过调整 `ORDER BY` 字段与查询顺序，Poizon 的新架构保证了最大程度的索引过滤与 block 优化，消除了不必要的数据扫描，让查询响应更快、更高效。

### 容灾

Poizon 的新架构通过分布式 Keeper 与共享对象存储来抵御逆境，结果是更持久、更有韧性的系统：

#### 单节点容错

集群默认配置三个 Keeper，以及至少双节点的架构，每个计算节点都保存一份完整的元数据副本。计算节点只管理元数据，核心业务数据存放在共享存储中。这意味着单节点故障不影响数据访问，其余节点可以继续提供服务。

#### 高可用存储

通过使用 OSS 这类分布式对象存储，平台获得了很高的数据存储冗余，提升了系统在硬件故障下的恢复能力。

### 设计即弹性

ClickHouse Enterprise Edition 的弹性架构支持实时扩缩容并带来显著成本节约，一举解决了 Poizon 此前自建方案下最大的两个难题。

![poizon_chart_3.png](https://clickhouse.com/uploads/poizon_chart_3_f763cd487e.png)

*弹性扩缩容的实际表现：CCU 随工作负载调整。*

#### 秒级弹性伸缩

平台根据实时业务负载自动调整计算资源。通过监控 CPU 与内存使用率，系统动态做出决策，并对 Pod 配置做热修改。扩缩容瞬时完成，不需要重启服务。

#### 按量付费模型

借助企业版的按量付费模型，计算资源按每个节点的实时业务需求独立扩缩容。这解决了节点间流量压力不均的顾虑，也避免了成本冗余。系统支持细粒度弹性伸缩，最小调整单位是 1 CCU（约 1 核 4 GB 内存）。计费与每次扩缩容事件同步，按秒计算，也就是说企业只为实际使用的资源付费。

在存储侧，企业版在按量付费模型下使用共享对象存储。与那些为保障集群稳定而必须预留至少 20% 存储容量的传统架构不同，这种做法避免了数据分布不均导致的低效与冗余成本。再加上对象存储本身就更低的价格，这套模型帮助 Poizon 在超大规模数据场景下把存储费用降低了 70% 以上。

> 💡 **译注**：为什么「消除分片」这件事值得单独强调？自建集群里，分片是一致性负担的根源：写入要按分片键路由、扩容要搬数据并重平衡、跨分片查询要经过分布式表聚合，每一步都可能出错。存算分离把这层抽象收进引擎——数据只有一份在对象存储里，所谓「分片」退化成计算侧的并行度，因此扩缩容不再需要数据迁移。代价是把一致性压力转移到了元数据层（Keeper / Shared Catalog）和对象存储的延迟上，这也是为什么该架构对 Keeper 的可用性要求反而更高。

## 为明天而建的数据平台

Poizon 用 ClickHouse Enterprise Edition（也就是 ClickHouse Cloud）重建可观测性平台的决定，在效率、可扩展性和韧性上带来了可衡量的改善。借助存算分离、serverless 架构和 SharedMergeTree 引擎这些方案，他们实现了最高每秒 2000 万行的写入速度，并把基础设施成本削减了 60%。最终，他们把自己最大的数据挑战变成了机会，打造出一个更快、更聪明、为增长做好准备的数据平台。

随着 Poizon 持续扩张，用 ClickHouse Cloud 打下的坚实基础将确保其数据基础设施跟得上业务的成长。从处理 PB 级数据集，到支撑一年中最大的购物节，他们已做好准备满足客户期待，并在未来多年里保持其在奢侈品电商市场的强势地位。

想进一步了解 ClickHouse、看看它如何提升你团队数据操作的可扩展性与性能，[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。

---

## 总结

- **触发迁移的是规模而非功能**：trace 数据三年涨 30 倍到每日数 PB，单副本 + 云盘 + 存算一体的组合在成本、扩容停机、容灾三方面同时失效，换架构是必然选择。
- **`SharedMergeTree` 是迁移成本的关键变量**：它与 `MergeTree` 完全兼容，建表语句自动改写（`ReplacingMergeTree` → `SharedReplacingMergeTree`），业务侧无需改 DDL，这让「换引擎」从重写变成配置级操作。
- **扩容从「搬数据」变成「加节点」**：新节点向 Keeper 注册、同步元数据、立刻从共享存储读数据，全程不加集群锁，所以扩容期间仍可读写——这正是自建架构最做不到的部分。
- **收益有具体数字，但要看口径**：2000 万行/秒写入、40 万行约 1 秒、查询最高 2.5 倍、存储费用降 70%+、总成本降 60%，这些都是其场景下的实测值，换工作负载（尤其是小批高频写或大量点查）时不能直接套用。
- **弹性与容灾是同一套机制的两面**：计算无状态 → 单节点故障不影响数据访问，对象存储冗余 → 硬件故障可恢复，扩缩容粒度到 1 CCU、按秒计费 → 成本随流量走。
- **代价转移**：分片消失了，但对 Keeper（元数据层）与对象存储延迟的依赖更强，运维重点从「数据分布均衡」转到「元数据层高可用」。
