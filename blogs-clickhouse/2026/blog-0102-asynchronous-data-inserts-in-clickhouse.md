# ClickHouse 的异步数据插入

> 原文标题：Asynchronous Data Inserts in ClickHouse
> 原文链接：https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse
> 发布日期：2026-04-24

---

## 核心要点

- 传统同步插入下，每条 `INSERT` 都会立刻在磁盘上生成新 part；200 个客户端每 10 秒各插一次，就相当于每秒新增 **200 个 part**，5 分钟即触到 **300 个活跃 part** 的 `Too many parts` 阈值。
- 异步插入（`async_insert = 1`）把批量聚合从客户端搬到服务端：数据先写进内存 buffer，按时间 / 体积 / 条数阈值合并后一次性落盘，part 生成频率与客户端数量解耦。
- 默认返回行为（`wait_for_async_insert = 1`）保证**落盘才算成功**，插入错误会同步返回给客户端；代价是单线程插入循环会被 buffer flush 阻塞，直到 ClickHouse 24.2 的 adaptive asynchronous inserts 才缓解。
- `wait_for_async_insert = 0`（fire-and-forget）吞吐最高、资源占用最低，但没有持久性保证：节点崩溃可能**静默丢数据**，插入错误只能事后翻日志和 system 表。
- 实测：默认模式下 200 与 500 个客户端两种压测，活跃 part 都稳定在 **8 以下**，全部 part（含非活跃）稳定在 **1300 以下**，CPU 占用明显低于同步插入。
- 异步插入本质上是 buffer table engine 的继任者：无需建表、无需改 `INSERT` 目标、无需跟随目标表 DDL 变更。

## 导读

ClickHouse 的表被设计成每秒接收数百万行插入，但这条高速公路有个前提：数据必须先在客户端攒成批。当你的写入端是成百上千个各自为战的采集器（比如可观测性 agent），客户端攒批就不可行了——每个 agent 各自发一条小插入，part 数量会瞬间失控。这篇文章解释 ClickHouse 的异步插入如何把攒批这件事挪到服务端，并用一个模拟真实可观测性场景的示例应用（UpClick）跑通了同步 / 异步、默认 / fire-and-forget 四种组合的基准测试。读完你会明确知道该选哪种返回模式、几个 buffer 刷盘阈值怎么调，以及各自要付什么代价。

---

## 同步插入入门

用传统方式向 [merge tree 引擎家族](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family)的表[插入](https://clickhouse.com/docs/en/sql-reference/statements/insert-into)数据时，数据会[迅速地](https://clickhouse.com/docs/en/about-us/distinctive-features#real-time-data-updates)以一个新数据 [part](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#mergetree-data-storage) 的形式写入数据库存储，并与接收 insert 查询同步完成。下图展示了这一过程：

![同步插入：查询到达即写盘](https://clickhouse.com/uploads/async_inserts_01_1eee7d9d75.png)

ClickHouse ① 收到 insert 查询后，查询携带的数据会被 ② 立即（同步地）以（[至少](https://clickhouse.com/docs/en/operations/settings/settings#settings-max_insert_block_size)）一个新数据 part 的形式（[每个](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse#poorly-chosen-partitioning-key)分区键一个）写入数据库存储，随后 ③ ClickHouse 向客户端确认 insert 查询执行成功。

与此同时（且顺序任意），ClickHouse [可以](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#max_thread_pool_size)接收并执行其他 insert 查询（见上图 ④ 和 ⑤）。

## 为了最优性能，数据需要攒批

在[后台](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#background_pool_size)，为了持续优化数据的读取性能，ClickHouse 会不断把 data part [合并](https://www.youtube.com/watch?v=QDAJTKZT8y4&t=428s)成[更大](https://clickhouse.com/docs/en/operations/settings/merge-tree-settings#max-bytes-to-merge-at-max-space-in-pool)的 part。被合并掉的 part 会标记为[非活跃](https://clickhouse.com/docs/en/operations/system-tables/parts)，并在[可配置](https://clickhouse.com/docs/en/operations/settings/merge-tree-settings#old-parts-lifetime)的若干分钟后最终删除。创建与合并 data part 都要消耗集群资源：每个 part 都要创建和操作文件，在宽表格式下每个列都[会](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#mergetree-data-storage)单独存为一个文件。在[副本集部署](https://www.youtube.com/watch?v=vBjCJtw_Ei0&t=2s)中，每个 data part 还会[生成](https://youtu.be/vBjCJtw_Ei0?t=1150) [ClickHouse Keeper](https://clickhouse.com/docs/en/guides/sre/keeper/clickhouse-keeper) 条目。此外，写入新 part 时数据要[排序](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#data-is-stored-on-disk-ordered-by-primary-key-columns)并[压缩](https://clickhouse.com/docs/en/about-us/distinctive-features#data-compression)；合并 part 时数据需要解压并做归并排序；合并结果在再次压缩写盘之前，还要[应用](https://www.youtube.com/watch?v=QDAJTKZT8y4&t=428s)[表引擎](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family)相关的优化。

用户应当[避免](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse#many-small-inserts)制造过多小插入、从而产生过多小的初始 part。因为这会带来（1）文件创建开销，（2）不断上升的[写放大](https://en.wikipedia.org/wiki/Write_amplification)（导致更高的 CPU 与 I/O 占用），以及（3）ClickHouse Keeper 请求开销。于是频繁小插入会因高 CPU 和 I/O 开销而让写入性能退化，留给查询等其他操作的资源也随之减少。

ClickHouse 实际上内置了一道[防线](https://clickhouse.com/docs/en/operations/settings/merge-tree-settings#parts-to-throw-insert)，避免自己把过多资源花在创建和合并 part 上：对表 `T`，当它的单个[分区](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/custom-partitioning-key)内活跃 part 超过 300 个时，insert 查询会返回 `Too many parts` 错误。为了不让这种情况发生，我们建议在客户端缓冲数据、按批插入，做到「次数更少、批次更大」。理想情况下每批[至少 1000 行](https://clickhouse.com/docs/en/about-us/performance/#performance-when-inserting-data)，或者更多。[默认](https://clickhouse.com/docs/en/operations/settings/settings#settings-max_insert_block_size)情况下，单个新 part 最多可容纳约 100 万行；而如果单条 insert 查询包含超过 100 万行，ClickHouse 会为这条查询的数据创建不止一个新 part。

总体而言，用传统的同步插入，ClickHouse 完全能提供极高的写入吞吐——用户选择 ClickHouse，很大程度上正是因为这一点。Uber 用 ClickHouse 摄入[每秒数百万条日志](https://www.uber.com/en-ES/blog/logging/)，Cloudflare 在 ClickHouse 中存下[每秒 1100 万行](https://blog.cloudflare.com/http-analytics-for-6m-requests-per-second-using-clickhouse/)，Zomato 每天摄入多达[50 TB 日志数据](https://www.zomato.com/blog/building-a-cost-effective-logging-platform-using-clickhouse-for-petabyte-scale)。

使用 ClickHouse 就像驾驶一台高性能的一级方程式赛车 🏎️。充沛的原始马力唾手可得，你也能跑到极速。但要拿到最大性能，你需要在合适的时机换到足够高的挡位——也就是恰当地攒批数据。

## 有时候客户端攒批不可行

有些场景下客户端攒批根本不可行。想象一个[可观测性](https://clickhouse.com/blog/storing-log-data-in-clickhouse-fluent-bit-vector-open-telemetry)用例：成百上千个单一用途的 agent 各自发送日志、指标、trace 等数据，而这些数据的实时传输是尽快发现问题和异常的关键。更进一步说，被观测系统还存在事件尖峰的风险——如果在客户端缓冲可观测性数据，很可能造成内存尖峰及一系列相关问题。

## 示例应用与基准测试环境

为了演示并压测「客户端攒批不可行」的场景，我们[实现](https://github.com/nellicus/upclick-gcp)了一个简单的示例应用，命名为 `UpClick`，用于监控 [clickhouse.com](https://clickhouse.com)（或任何其他网站）的全球访问延迟。下图勾勒了 UpClick 的架构：

![UpClick 架构](https://clickhouse.com/uploads/async_inserts_02_cc71778dc4.png)

我们使用一个直白的 serverless Google [cloud function](https://cloud.google.com/functions/)，它按每 `n` 秒（`n` 可配置）被调度执行一次，然后做以下事情：

① Ping [clickhouse.com](https://clickhouse.com)（URL 可配置，该函数也很容易改造成支持一组 URL）  
② 通过 [HTTP 接口](https://clickhouse.com/docs/en/interfaces/http)把 ① 的结果连同云函数的地理位置一起写入某个 [ClickHouse Cloud](https://clickhouse.com/cloud) 服务中的目标表

基准测试使用一个服务规格为主内存 24 GiB、6 个 CPU 核的 [ClickHouse Cloud 服务](https://clickhouse.com/cloud)。该服务[由](https://clickhouse.com/docs/en/cloud/reference/architecture) 3 个计算节点组成，每节点 8 GiB 主内存、2 个 CPU 核。

此外我们还 ③ 实现了一个实时 [Grafana](https://grafana.com/) 看板，它每 `n` 秒自我刷新一次，在地图上展示欧洲、北美和亚洲所有部署了云函数的位置在过去 `m` 秒的平均延迟。下面的截图是欧洲的延迟情况：

![Grafana 看板上的欧洲延迟](https://clickhouse.com/uploads/async_inserts_03_6bb0ade5ca.png)

在上面的看板截图中，通过颜色编码可以看到：荷兰和比利时对 clickhouse.com 的访问延迟低于（可配置的）[KPI](https://en.wikipedia.org/wiki/Performance_indicator)，而伦敦和赫尔辛基则高于该 KPI。

我们将用 UpClick 应用来对比不同设置下的同步与异步插入。

为了贴近真实的可观测性场景，我们使用一个负载生成器，它可以创建并驱动任意数量的模拟云函数实例。于是我们创建并调度了 `n` 个云函数实例用于基准测试运行，每个实例每 `m` 秒执行一次。

每次基准测试运行结束后，我们用三条针对 ClickHouse [system 表](https://clickhouse.com/blog/clickhouse-debugging-issues-with-system-tables)的 SQL 查询来观察（并可视化）以下指标随时间的变化：

* 云函数目标表中的[活跃 part 数量](https://gist.github.com/tom-clickhouse/1abb84d5da6a257e2879edd81e5278a6)
* 云函数目标表中的[全部 part 数量](https://gist.github.com/tom-clickhouse/abe37a8a0883a586514a392a9ce1a6c9)（活跃 + 非活跃）
* ClickHouse Cloud 服务的 [CPU 使用率](https://gist.github.com/tom-clickhouse/dfe8db5a241473dd450a33c1478ffff7)

注意其中一些查询必须在[指定名称的集群](https://clickhouse.com/docs/en/engines/table-engines/special/distributed#distributed-clusters)上执行，用到 [clusterAllReplicas](https://clickhouse.com/docs/en/sql-reference/table-functions/cluster) 表函数。

## 同步插入基准测试

我们用以下参数跑一轮基准测试：

• 200 个 UpClick 云函数实例  
• 每个云函数每 10 秒调度 / 执行一次

实际效果是每 10 秒有 200 条 insert 发往 ClickHouse，也就是 ClickHouse 每 10 秒创建 200 个新 part。如果换成 500 个云函数实例，就会每 10 秒创建 500 个新 part，依此类推。这里能出什么问题呢？

下面三张图分别展示了基准测试期间云函数目标表的活跃 part 数量、全部 part 数量（活跃与非活跃），以及 ClickHouse 集群的 CPU 使用率：

![活跃 part 数量](https://clickhouse.com/uploads/async_inserts_04_8a3772afc9.png)

![全部 part 数量（含非活跃）](https://clickhouse.com/uploads/async_inserts_05_3f76150e30.png)

![集群 CPU 使用率](https://clickhouse.com/uploads/async_inserts_06_a89ffa4a99.png)

基准测试开始 5 分钟后，活跃 part 数量逼近前面提到的 `Too many parts` [阈值](https://clickhouse.com/docs/en/operations/settings/merge-tree-settings#parts-to-throw-insert)，我们中止了测试。以每秒约 200 个新 part 的创建速度，ClickHouse 合并目标表 part 的速度跟不上，无法把活跃 part 维持在 300 以下，于是它出手阻止自己滑向失控。`Too many parts` 错误抛出时，云函数目标表里累计已有近 3 万个 part（活跃与非活跃）。别忘了，被合并的 part 只是标记为非活跃，几分钟后才会删除。如前所述，创建和合并（过多的）part 是资源密集型操作。我们正试图让这台 F1 赛车 🏎️ 跑极速，却挂在了过低的挡位上——因为发送的插入太小、太频繁。

注意，客户端攒批对我们的云函数并不是可行的设计模式。我们本可以改用[聚合器或网关架构](https://clickhouse.com/blog/storing-log-data-in-clickhouse-fluent-bit-vector-open-telemetry#architectures)来攒批数据，但那样会让架构复杂化，还要引入额外的第三方组件。幸运的是，ClickHouse 已经内置了针对我们这个问题的完美方案。

异步插入。

## 异步插入

### 说明

在传统 insert 查询中，数据是同步写入表的：查询被 ClickHouse 接收时，数据立即写入数据库存储。

而在异步插入中，数据先写入一个 buffer，之后（也就是异步地）再写入数据库存储。下图展示了这一过程：

![异步插入把攒批从客户端搬到服务端：多条 insert 的数据先进内存 buffer，等到下一次 flush 才排序压缩成一个 part 落盘——part 的生成频率由时间/体积/条数阈值决定，与客户端数量无关。](/images/posts/clickhouse/blog-0102-asynchronous-data-inserts-in-clickhouse/01-flow.svg)

![异步插入：先写 buffer，flush 时落盘](https://clickhouse.com/uploads/async_inserts_07_e3cc129767.png)

[启用](https://clickhouse.com/docs/en/optimize/asynchronous-inserts#enabling-asynchronous-inserts)异步插入后，ClickHouse ① 收到 insert 查询时，查询的数据会 ② 先立即写入一个内存 buffer。与 ① 异步地，只有到 ③ 下一次 buffer flush 发生时，buffer 中的数据才被[排序](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#data-is-stored-on-disk-ordered-by-primary-key-columns)并作为一个 part 写入数据库存储。注意，在刷入数据库存储之前，这些数据对查询是不可见的；buffer flush 的触发是[可配置](https://clickhouse.com/docs/en/optimize/asynchronous-inserts)的，后面我们会给出一些例子。

在 buffer 被 flush 之前，来自同一客户端或其他客户端的其他异步 insert 查询的数据也会被收集进这个 buffer。由这次 flush 创建的 part 可能包含多条异步 insert 查询的数据。总体来看，这套机制把数据攒批从客户端一侧搬到了服务端（ClickHouse 实例）一侧——对我们的 UpClick 用例再合适不过。

#### 可能产生多个 part

异步插入 buffer 中缓存的行，可能包含多个不同的[分区键](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/custom-partitioning-key)值，因此在 flush 期间，ClickHouse [会](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse#poorly-chosen-partitioning-key)为 buffer 中出现的每个不同分区键值至少创建一个新 part（[至少](https://clickhouse.com/docs/en/operations/settings/settings#settings-max_insert_block_size)一个）。此外，对于没有分区键的表，[取决于](https://clickhouse.com/docs/en/operations/settings/settings#settings-max_insert_block_size) buffer 中收集到的行数，一次 flush 也可能产生多个 part。

#### 可能存在多个 buffer

每个 insert 查询 `shape`（即去掉 values 子句 / 数据部分的查询语法）加设置组合会对应一个 buffer。而在多节点集群（例如 ClickHouse Cloud）上，buffer 是按节点分别存在的。下图展示了这一点：

![多个 buffer：按 shape + settings 分桶，且每节点独立](https://clickhouse.com/uploads/async_inserts_08_59bf1253cd.png)

查询 ①、②、③（以及 ④）目标表同为 T，但语法 `shape` 不同。查询 ③ 和 ④ shape 相同，但设置不同。查询 ⑤ shape 不同，因为它写的是表 T2。因此这 5 条查询将各自拥有独立的异步插入 buffer。而当查询通过分布式表（自管理集群）或负载均衡器（ClickHouse Cloud）指向多节点集群时，buffer 是按节点分开的。

「按 settings 分流」的 buffer 让同一张表的数据可以采用不同的 flush 时间。在我们的 UpClick 示例里，可能有些重要站点需要近实时监控（用较低的 [async_insert_busy_timeout_ms](https://clickhouse.com/docs/en/operations/settings/settings#async-insert-busy-timeout-ms) 设置），而一些不太重要的站点可以用更粗的时间粒度 flush（更高的 async_insert_busy_timeout_ms），从而为这部分数据节省资源。

#### 幂等插入

对于 [MergeTree 引擎](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family)家族中的表，ClickHouse [默认](https://clickhouse.com/docs/operations/settings/settings#insert_deduplicate)会对同步插入自动[去重](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse#5-deduplication-at-insert-time)。

对异步插入，去重同样可以[启用](https://clickhouse.com/docs/operations/settings/settings#async_insert_deduplicate)。

这让异步插入具备[幂等性](https://en.wikipedia.org/wiki/Idempotence)，从而在下列情况下保证容错：

1. 如果持有 buffer 的节点在 buffer 被 flush 之前因故崩溃，该 insert 查询会超时（或收到更具体的错误），不会得到确认。

2. 如果数据已经 flush，但由于网络中断无法把确认回传给查询发送方，发送方会收到超时或网络错误。

从客户端角度看，第 1、2 种情况很难区分。不过在这两种情况下，未获确认的插入都可以立即重试。只要重试的 insert 查询携带相同顺序的相同数据，且原先（未获确认的）插入其实已经成功，ClickHouse 就会自动忽略这次重试的异步插入。

#### buffer flush 期间可能发生插入错误

buffer 被 flush 时可能发生插入错误：即便用异步插入，`Too many parts` 错误依然可能出现。例如[分区键选得不合适](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse#poorly-chosen-partitioning-key)时；或者执行 flush 的集群节点在当时恰好有运维问题。此外，异步 insert 查询的数据只有在 buffer 被 flush 时才会被解析并对照目标表 schema 校验。如果一条 insert 查询中某些行的值因解析或类型错误无法插入，那么这条查询的所有数据都不会被 flush（其他查询的数据 flush 不受影响）。ClickHouse 会把 flush 期间的插入错误详情写进日志文件和 system 表。客户端如何处理这类错误，我们稍后讨论。

### 异步插入 vs. buffer 表

借助 [buffer 表引擎](https://clickhouse.com/docs/en/engines/table-engines/special/buffer)，ClickHouse 提供了一种与异步插入类似的数据插入机制。buffer 表把收到的数据缓存在主内存中，并周期性 flush 到目标表。不过 buffer 表与异步插入之间有几个重要差异：

* buffer 表必须显式创建（在多节点集群的每个节点上都要），并与目标表建立连接。异步插入只需改一个[设置](https://clickhouse.com/docs/en/operations/settings/settings#async-insert)就能开关。

* insert 查询必须显式指向 buffer 表，而不是 `真实的`目标表。异步插入不需要这样做。

* 目标表 DDL 变更时，buffer 表需要跟着做 DDL 变更；异步插入则不需要。

* 节点崩溃时 buffer 表中的数据会丢失，这点与 [fire and forget](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#fire-and-forget-return-behavior) 模式的异步插入类似；但[默认](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#default-return-behavior)模式的异步插入不会。

* 如[前文](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#there-can-be-multiple-buffers)所述，即使所有 insert 查询都指向同一张表，异步插入也会按查询 `shape` 与 settings 分别提供 buffer，从而支持为同一张表内的不同数据设置细粒度的 flush 策略。buffer 表没有这种机制。

总的来说，与 buffer 表相比，从客户端视角看，异步插入的缓冲机制完全透明，且完全由 ClickHouse 管理。可以把异步插入视为 buffer 表的继任者。

### 支持的接口与客户端

[HTTP](https://clickhouse.com/docs/en/interfaces/http) 与[原生](https://clickhouse.com/docs/en/interfaces/tcp)接口都支持异步插入；像 Go 客户端这样的流行客户端，要么[直接](https://clickhouse.com/docs/en/integrations/go#async-insert)支持异步插入，要么在查询设置、用户设置或连接设置层级[启用](https://clickhouse.com/docs/en/optimize/asynchronous-inserts#enabling-asynchronous-inserts)后间接支持。

## 配置返回行为

你可以选择异步 insert 查询在何时返回给发送方，也就是确认插入的时机。通过 [wait_for_async_insert](https://clickhouse.com/docs/en/operations/settings/settings#wait-for-async-insert) 设置控制：

* 默认返回行为是：insert 查询要等到下一次 buffer flush 发生、插入数据落到磁盘之后才返回给发送方。

* 另一种是把该设置置为 `0`，insert 查询在数据刚写入 buffer 后立即返回。下文我们称之为 `fire and forget` 模式。

这两种模式各有相当明显的优缺点，接下来两节我们详细讨论。

## 默认返回行为

### 说明

下图勾勒了异步插入的默认返回行为（[wait_for_async_insert](https://clickhouse.com/docs/en/operations/settings/settings#wait-for-async-insert) = `1`）：

![默认返回行为：flush 落盘后才确认](https://clickhouse.com/uploads/async_inserts_09_b1f8388956.png)

ClickHouse ① 收到 insert 查询后，查询的数据会 ② 先立即写入内存 buffer。等到 ③ 下一次 buffer flush 发生时，buffer 中的数据被[排序](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#data-is-stored-on-disk-ordered-by-primary-key-columns)并作为一个[或多个](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#there-can-be-multiple-parts) data part 写入数据库存储。在 buffer 被 flush 之前，其他 insert 查询的数据也可能被收集进同一 buffer。④ 只有等下一次常规 buffer flush 发生之后，来自 ① 的 insert 查询才带着插入确认返回给发送方。换句话说，发送 insert 查询的客户端调用会被[阻塞](https://en.wikipedia.org/wiki/Blocking_(computing))，直到下一次 buffer flush 发生。因此上图勾勒的 3 次插入不可能来自同一个单线程插入循环，而是来自不同的多线程并行插入循环，或不同的并行客户端 / 程序。

#### 优点

该模式的优势是持久性保证 + 能轻松定位失败的批次：

1. **持久性保证**：当客户端收到插入确认时，数据保证已写入数据库存储（并且可被查询检索）。

2. **插入错误会返回**：buffer flush 期间[发生](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#insert-errors-can-occur-during-buffer-flush)插入错误时，查询发送方会收到详细的错误信息而不是确认。因为 ClickHouse 会等到 buffer flush 完成才返回插入确认。

3. **容易识别失败数据集**：如上所述，插入错误会及时返回，所以很容易判断哪些数据集没能插入成功。

#### 缺点

> 自 ClickHouse 24.2 版本起，这一缺点已由[自适应异步插入](https://clickhouse.com/blog/clickhouse-release-24-02#adaptive-asynchronous-inserts)解决。

一个缺点是：在单个客户端用单线程插入循环摄入数据的场景下，该模式会造成[背压](https://medium.com/@jayphelps/backpressure-explained-the-flow-of-data-through-software-2350b3e77ce7)：

1. 取下一批数据  
2. 把数据通过 insert 查询发给 ClickHouse  
**此时调用被[阻塞](https://en.wikipedia.org/wiki/Blocking_(computing))，直到下一次 buffer flush 发生**  
3. 收到插入成功的确认  
4. 回到第 1 步

这类场景下，可以通过在客户端适当[攒批](https://clickhouse.com/docs/en/optimize/bulk-inserts)、并使用多线程并行插入循环来提高写入吞吐。

### 基准测试

我们跑了两轮。

基准测试 1：

• 200 个 UpClick 云函数实例  
• 每个云函数每 10 秒调度 / 执行一次  
• buffer flush 时间 1 秒

基准测试 2：

• 500 个 UpClick 云函数实例  
• 每个云函数每 10 秒调度 / 执行一次  
• buffer flush 时间 1 秒

两轮测试都使用如下[异步插入设置](https://clickhouse.com/docs/en/operations/settings/settings#asynchronous-insert-settings)：

① [async_insert](https://clickhouse.com/docs/en/operations/settings/settings#async-insert) = 1  
② [wait_for_async_insert](https://clickhouse.com/docs/en/operations/settings/settings#wait-for-async-insert) = 1  
③ [async_insert_busy_timeout_ms](https://clickhouse.com/docs/en/operations/settings/settings#async-insert-busy-timeout-ms) = 1000  
④ [async_insert_max_data_size](https://clickhouse.com/docs/en/operations/settings/settings#async-insert-max-data-size) = 1_000_000  
⑤ [async_insert_max_query_number](https://clickhouse.com/docs/en/operations/settings/settings#async-insert-max-query-number) = 450

① 启用异步插入。② 设定上文的默认返回行为。我们配置 buffer 在以下任一条件下 flush：③ 每秒一次；④ 收集到 1 MB 数据；⑤ 收集到 450 条 insert 查询的数据。谁先触发就按谁 flush。②、③、④、⑤ 都是 ClickHouse 的默认值（③ 在 OSS 中默认 `200`，在 ClickHouse Cloud 中默认 `1000`）。

下面三张图展示了两轮基准测试第一个小时内，云函数目标表的活跃 part 数量、全部 part 数量（活跃与非活跃），以及 ClickHouse 集群的 CPU 使用率：

![两轮测试的活跃 part 数量](https://clickhouse.com/uploads/async_inserts_10_a2540f821b.png)

![两轮测试的全部 part 数量](https://clickhouse.com/uploads/async_inserts_11_026346847b.png)

![两轮测试的 CPU 使用率](https://clickhouse.com/uploads/async_inserts_12_8c2f0816e9.png)

可以看到，无论跑多少个云函数实例，活跃 part 数量都稳定在 8 以下；全部 part 数量（活跃与非活跃）也都稳定在 1300 以下。

这正是 UpClick 云函数使用异步插入的好处。无论你跑 200、500 还是 1000 个以上云函数实例，ClickHouse 都会把收到的数据攒起来，每秒只创建一个新 part——因为 `async_insert_busy_timeout_ms` 设成了 `1000`。相当于我们挂上足够高的挡位，让 F1 赛车 🏎️ 跑极速，从而把数据摄入所消耗的 I/O 与 CPU 周期降到最低。如你所见，两轮测试的 CPU 使用率都远低于本文[前面](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#synchronous-inserts-benchmark)传统同步插入那一轮。500 个并发客户端那轮的 CPU 使用率高于 200 个那轮：客户端为 500 时，每秒 flush 一次意味着 buffer 里数据更多，ClickHouse 在 flush 创建新 part、以及更大 part 后续合并时，要花更多 CPU 周期去排序和压缩。

注意 `async_insert_max_data_size` 或 `async_insert_max_query_number` 可能在 1 秒过去之前就触发 flush——客户端越多越容易发生。你可以把这两个设置调到极高值，确保只有时间设置触发 flush，代价是可能有更高的主内存占用，因为更多数据需要临时缓存。

## fire-and-forget 返回行为

### 说明

下图展示了异步插入可选的 `fire-and-forget` 返回行为（[wait_for_async_insert](https://clickhouse.com/docs/en/operations/settings/settings#wait-for-async-insert) = `0`）：

![fire-and-forget：写入 buffer 即返回](https://clickhouse.com/uploads/async_inserts_13_25908c0890.png)

ClickHouse ① 收到 insert 查询后，查询的数据 ② 先立即写入内存 buffer。随后 ③ insert 查询带着插入确认返回给发送方。④ 等到下一次常规 buffer flush 发生时，buffer 中的数据被[排序](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#data-is-stored-on-disk-ordered-by-primary-key-columns)并作为一个[或多个](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#there-can-be-multiple-parts) data part 写入数据库存储。在 buffer 被 flush 之前，其他 insert 查询的数据也可能被收集进同一 buffer。

#### 优点

该模式的一个优点是：使用单线程插入循环的客户端也能获得极高的写入吞吐（且集群资源占用极低）：

1. 取下一批数据  
2. 把数据通过 insert 查询发给 ClickHouse  
3. **立即收到「已写入 buffer」的确认**  
4. 回到第 1 步

#### 缺点

不过这个模式也有缺点：

1. **没有持久性保证**：即使客户端收到了 insert 查询的确认，也不代表这条查询的数据已经写入、或一定会写入数据库存储。buffer flush 期间[可能](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#insert-errors-can-occur-during-buffer-flush)发生插入错误。而在下一次常规 flush 发生之前，如果 ClickHouse 节点崩溃或关机，就可能发生数据丢失。更糟的是，这可能是静默丢数据——因为原始写入 buffer 的插入都成功确认过了，客户端很难察觉这类事件。对于 ClickHouse 节点的优雅关闭，有一个 SYSTEM [命令](https://github.com/ClickHouse/ClickHouse/pull/49160)可以 flush 所有异步插入 buffer；另外还有一个服务端[设置](https://github.com/ClickHouse/ClickHouse/pull/49160)决定优雅关闭时是否自动 flush 异步插入 buffer。

2. **插入错误不会返回**：buffer flush 期间[发生](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#insert-errors-can-occur-during-buffer-flush)插入错误时，最初写入 buffer 的插入对客户端仍然是成功确认的。客户端只能在事后通过检查日志文件和 [system 表](https://clickhouse.com/blog/clickhouse-debugging-issues-with-system-tables)来发现这些错误。本系列第二篇文章会给出相应指引。

3. **识别失败数据集很复杂**：对于上述静默插入错误，要定位失败的数据集是棘手且复杂的。ClickHouse 目前不会把这些失败数据集记录到任何地方。为 `fire and forget` 模式补一个死信队列（DLQ）[可以](https://github.com/ClickHouse/ClickHouse/issues/46791)帮助事后识别那些没能插入的数据集。

一般说来，`fire-and-forget` 模式的异步插入正如其名，只应在可以接受数据丢失的场景中使用。

### 基准测试

我们跑了两轮。

基准测试 1：

• 500 个 UpClick 云函数实例  
• 每个云函数每 10 秒调度 / 执行一次  
• buffer flush 时间 5 秒

基准测试 2：

• 500 个 UpClick 云函数实例  
• 每个云函数每 10 秒调度 / 执行一次  
• buffer flush 时间 30 秒

两轮测试都使用如下[异步插入设置](https://clickhouse.com/docs/en/operations/settings/settings#asynchronous-insert-settings)：

① [async_insert](https://clickhouse.com/docs/en/operations/settings/settings#async-insert) = 1  
② [wait_for_async_insert](https://clickhouse.com/docs/en/operations/settings/settings#wait-for-async-insert) = 0  
③ [async_insert_busy_timeout_ms](https://clickhouse.com/docs/en/operations/settings/settings#async-insert-busy-timeout-ms) = 5000（基准测试 1）  
　　[async_insert_busy_timeout_ms](https://clickhouse.com/docs/en/operations/settings/settings#async-insert-busy-timeout-ms) = 30_000（基准测试 2）  
④ [async_insert_max_data_size](https://clickhouse.com/docs/en/operations/settings/settings#async-insert-max-data-size) = 100_000_000  
⑤ [async_insert_max_query_number](https://clickhouse.com/docs/en/operations/settings/settings#async-insert-max-query-number) = 450_000

① 启用异步插入。② 开启上文的 `fire and forget` 返回行为。buffer 在基准测试 1 中每 5 秒 flush 一次，在基准测试 2 中每 30 秒 flush 一次。记住，数据只有在 buffer 被 flush 成数据库存储上的 part 之后才对查询可见。借助 ④ 和 ⑤，我们把另外两个 flush 阈值设到极高，确保只有时间设置 ③ 会触发 flush。

下面三张图展示了两轮基准测试第一个小时内，云函数目标表的活跃 part 数量、全部 part 数量（活跃与非活跃），以及 ClickHouse 集群的 CPU 使用率：

![fire-and-forget：活跃 part 数量](https://cms.clickhouse-dev.com:1337/uploads/Screenshot_2025_07_30_at_16_55_51_86ab10e859.png)

![fire-and-forget：全部 part 数量](https://cms.clickhouse-dev.com:1337/uploads/Screenshot_2025_07_30_at_16_55_58_a7a6356df4.png)

![fire-and-forget：CPU 使用率](https://cms.clickhouse-dev.com:1337/uploads/Screenshot_2025_07_30_at_16_56_07_e1d4606a96.png)

两轮测试的活跃 part 数量都稳定在 7 以下。当 flush 频率降低到 1/6 时，全部 part（活跃与非活跃）数量也降到约 1/6。每 5 秒或 30 秒才 flush 一次时，CPU 使用率低于本文[前面](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#benchmark)默认返回行为测试中每秒 flush 一次的情况。不过这两轮之间的 CPU 使用率非常接近：当 buffer 每 30 秒才 flush 一次时，ClickHouse 创建的是更少但更大的 part，排序与压缩数据的 CPU 需求随之上升。

> 💡 **译注**：为什么「更少更大的 part」并没有让 CPU 线性下降？part 数量决定的是**固定开销**——文件创建、Keeper 条目、压缩块头部、按主键排序的初始化成本，这些按 part 数计费。而排序与压缩的**浮点开销**大致按数据量计费，与 part 数关系不大。所以把 flush 间隔从 5 秒拉到 30 秒，省下的是那部分固定开销；30 秒攒下 6 倍数据进入同一次排序，压缩率更好但单次工作量也更大，两者相互抵消。这条曲线的形状说明：调 flush 间隔的收益有上限，真正决定资源消耗的是「每秒写入多少字节」，而 part 频率只影响那层固定成本。

## 小结

在这篇博文中，我们探究了 ClickHouse 异步数据插入的机制。我们讨论了在高写入吞吐场景下，传统同步插入需要在客户端做适当的数据攒批。相反，异步插入通过把数据攒批从客户端搬到服务端，自动把 part 的创建频率控制在合理范围，从而支持那些客户端攒批不可行的场景。我们用一个示例应用演示、压测并调优了不同设置下的传统同步插入与异步插入。希望这些内容能让你学到加速 🏎️ ClickHouse 用例的新办法。

在接下来的文章中，我们会介绍如何监控与调试异步插入的执行步骤。

敬请期待！

## 总结

- **part 数量是写入侧的核心成本单位，不是行数。** 同步插入下 part 频率等于客户端插入频率，200 个 agent 就是每秒 200 个 part，5 分钟必然撞上 300 阈值；异步插入把这个频率改由 `async_insert_busy_timeout_ms` 等阈值控制，与客户端数量解耦。判断要不要开异步插入，先看「每秒插入次数」而不是「每秒行数」。
- **两种返回模式是持久性与吞吐的正面取舍。** `wait_for_async_insert = 1` 把 flush 结果同步回传，落盘才算成功、错误当场可知，代价是单线程循环会被阻塞——24.2 之前的自适应插入才缓解这一点。`= 0` 只保证「进 buffer」，节点崩溃会静默丢数据，且失败数据集目前无法从任何地方查出来（DLQ 只是 issue）。
- **调参的关键是让只有时间阈值生效。** `async_insert_max_data_size` 与 `async_insert_max_query_number` 在高并发下会提前触发 flush，使实际 part 频率高于按时间推算的预期；把它们设到极高，用内存换确定的 flush 节奏，是默认模式下的常见做法。
- **多 buffer 是按 `shape` + settings 分的，这既是坑也是能力。** 想给同一张表里不同数据设不同 flush 粒度，就得让它们的语句 `shape` 或 settings 不同；反过来，如果以为「同一张表只有一个 buffer」，就会误判内存占用与 flush 时机。
- **异步插入可以看作 buffer 表的继任者。** 不用建表、不用改 `INSERT` 目标表、不受目标表 DDL 变更影响，还多了按 shape 分桶的能力；buffer 表能做的事它基本都能做，且对客户端完全透明。
- 一句话概括：**异步插入不是「更快的插入」，而是「改变 part 生成频率的把手」**——它换掉的是资源消耗的形态，不是单次写入的速度。
