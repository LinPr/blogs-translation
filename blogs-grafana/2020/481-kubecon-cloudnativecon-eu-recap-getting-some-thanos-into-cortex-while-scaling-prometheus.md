# 【KubeCon + CloudNativeCon EU 回顾】在扩展 Prometheus 的路上，让 Cortex 吸收一些 Thanos 的东西

> 原文标题：[KubeCon + CloudNativeCon EU recap] Getting some Thanos into Cortex while scaling Prometheus
> 原文链接：https://grafana.com/blog/kubecon-cloudnativecon-eu-recap-getting-some-thanos-into-cortex-while-scaling-prometheus/
> 发布日期：2020-08-20

---

## 核心要点

- Cortex 新增的 blocks storage 把 Prometheus TSDB block 直接写进对象存储，block 自带索引，从而可以彻底去掉对 BigTable / DynamoDB / Cassandra 这类独立索引存储的依赖。
- 引擎思路来自 Thanos：每个 tenant、每个 ingester 各开一个 TSDB，每 2 小时落一个 block，由 shipper 上传对象存储；Cortex 在此基础上加了 store-gateway 与 compactor 两个服务。
- 复制因子 3 意味着同一份样本被存 3 份，compactor 做垂直压缩去重、水平压缩合并，最终把每个 ingester 每租户每天 12 个块，压成每租户每天 1 个块。
- shuffle sharding 把每个租户限制在少量 ingester（例如 4 个）上，写入块数随之下降，内存开销也从「随节点数增长」变成「每租户固定」。
- 查询侧靠 query-frontend 按天切分并行、querier 查 hash ring 定位 store-gateway、store-gateway 只把 index-header（约占索引 2%）常驻内存，其余靠 byte-range GET 惰性拉取，并配 metadata / index / chunks 三层缓存。
- 实测写入 2.5M samples/s 时 p99 延迟很低；生产集群单个租户 3000 万活跃序列，压缩后每天约 200GB block，按一年保留计算要能查 70TB 数据。

## 导读

这篇是 Marco Pracucci（Cortex 与 Thanos 双料 maintainer）和 HashiCorp 的 Thor Hansen 在 KubeCon + CloudNativeCon EU 2020 上那场 "Scaling Prometheus: How we got some Thanos into Cortex" 的实录整理。它要回答的问题是：Cortex 既然已经能水平扩展 Prometheus，为什么还要换掉存储引擎，以及换掉之后读写两条路径各自长什么样。结论是——索引存储是运维复杂度和成本的根源，而 Prometheus 自己的 TSDB block 本来就自带索引，把它搬进对象存储就能一次解决两个问题；代价是需要新增 store-gateway 和 compactor，并重新处理「块太多」带来的放大效应。读完你能拿到 chunks 与 blocks 两种存储引擎的取舍、写入放大与 shuffle sharding 的关系、以及 store-gateway 内部到底下载了什么。

---

昨天在 [KubeCon + CloudNativeCon EU](https://events.linuxfoundation.org/kubecon--cloudnativecon-europe/register/) 上，Grafana Labs 软件工程师、Cortex 与 Thanos 的 maintainer Marco Pracucci 与 HashiCorp 软件工程师 Thor Hansen 联手做了一场题为 "Scaling Prometheus: How we got some Thanos into Cortex" 的演讲。

在演讲中，两人讨论了他们为 Cortex 构建的新存储引擎、它如何在不为可扩展性与性能妥协的前提下降低 Cortex 的运维成本，以及在规模化运行 Cortex 过程中得到的经验教训。

（其他 Grafana Labs 团队成员的演讲可以在[这里](/blog/2020/08/14/kubecon--cloudnativecon-preview-grafana-labs-team-members-talk-about-prometheus-cortex-and-openmetrics/?pg=kubecon-cloudnativecon-eu-recap-getting-some-thanos-into-cortex-while-scaling-prometheus&plcmt=in-text)找到。）

开场前，Pracucci 先简要介绍了 Cortex——一个构建在 Prometheus 之上的分布式时序数据库。"它可以水平扩展、高可用，并为你的时序数据提供持久化的长期存储，"他说。

"Cortex 支持多租户，典型用例是在多个 [Prometheus](/oss/prometheus/?pg=kubecon-cloudnativecon-eu-recap-getting-some-thanos-into-cortex-while-scaling-prometheus&plcmt=in-text) 服务器之上提供一个全局视图。这些年来，"他补充道，"Cortex 也在读路径优化上投入了大量精力，今天 Cortex 能提供非常好的查询性能。"

## 典型用法

典型的 Cortex 用例是有多个 Prometheus 服务器，通常配置成 HA 对。Prometheus 被配置为 remote write 到一个中心化的 Cortex 集群，所有时序都写入那里，"然后你配置 Grafana，或者你惯用的查询工具，从 Cortex 把那些指标查回来，"Pracucci 说。

Cortex 内部 vendor 了 Prometheus，并使用完全相同的 Prometheus PromQL 引擎。"这保证了查询的100% 兼容性，"他指出。

## Cortex 的微服务架构

Cortex 由多个相互协作的服务组成，你可以独立地对它们做水平扩缩容。

在**写路径**上，Prometheus 被配置为 remote write 到 distributor。"distributor 是写路径的入口，负责把你的 series 打散（shard）并复制（replicate）到一组 ingester 上，"他说。"ingester 把收到的 series 样本保存在内存中，并周期性地把这些 series flush 到长期存储。"

长期存储由两种不同的数据存储组成：对象存储和索引存储。

"对象存储，比如 GCS 或 S3，用来存放压缩后的 timestamp-value 对的块，我们称之为 chunk，"Pracucci 说。"而索引存储，比如 Big Table、DynamoDB 或 Cassandra，用来存放倒排索引，我们用它按查询的 label matcher 和查询时间范围去查找 chunk。"

在**读路径**上，你配置 Grafana（或你的查询工具）把查询请求发给 query frontend，它是 Cortex 集群读路径的入口。"query frontend 的主要目的是提供结果缓存，并施加一些优化技巧——我们稍后会详细看——这些技巧让查询能并行地在多个 query node 上执行，"他说。"于是这个查询——或者说可以被 query frontend 切分的查询——由一组 querier 执行，它们会从 ingester 取最近的样本、从长期存储取更早的数据，然后在其上运行 PromQL 引擎。"

## Cortex 单二进制模式

不过，以微服务架构部署 Cortex 并非必须。Cortex 实际上支持第二种运行模式——单二进制模式——Pracucci 说这是当下部署 Cortex 集群最简单的方式。

"当你以单二进制模式部署 Cortex 时，Cortex 作为一个单一二进制、单一配置运行，"他解释道。"如果你部署在 Kubernetes 里，它就只是一个单独的 deployment。而我们实际做的是：在单个 Cortex 进程内部，运行全部 Cortex 微服务。"

以单二进制模式部署时这些微服务被隐藏起来了，但仍然可以通过运行单二进制的多个副本来水平扩展 Cortex。而 Cortex 的所有特性——水平可扩展性、高可用、查询性能——在单二进制模式下同样保留。

"这套架构随着时间推移被证明运行良好、扩展良好，"他说。"我们见过从数千万到数亿活跃序列规模的 Cortex 集群。在典型用例中，我们看到 99.5 分位查询延迟低于 2.5 秒。"

然而，同时要求对象存储和索引存储，给许多用户带来了额外的运维复杂度。而跑在 BigTable 或 DynamoDB 这类云服务上也增加了运行 Cortex 集群的成本。

## 索引存储到底能不能去掉？

Pracucci 说，大约一年前他们开始头脑风暴。

核心问题是：**我们究竟能不能去掉对索引存储的依赖，把所有数据只存在对象存储里？**

这催生了 [Cortex blocks storage](https://cortexmetrics.io/docs/blocks-storage/)，一个目前处于实验阶段的替代存储引擎。

所以现在，Cortex 可以用 chunk storage 部署——也就是上面描述的架构——也可以用新的、实验性的 blocks storage 部署。

> 💡 **译注**：为什么"索引存储"是整个方案的痛点，值得算一笔账。chunk storage 里 chunk 和索引是两套系统：chunk 写对象存储很便宜，索引却必须写进 BigTable / DynamoDB / Cassandra 这类低延迟 KV——因为按 label matcher 和 time range 反查 chunk 是随机读，S3 的 GET 延迟撑不住。于是用户要同时运维两套有状态系统、付两份账单、做两套备份与容量规划。而 Prometheus 自己的 TSDB block 里本来就带 index 文件（把 block 内 series 的 label 建了倒排），"索引与数据同生共死"是它的设计前提，这恰好让"只留对象存储"成为可能。

## Cortex blocks storage 基础

演讲随后转向 blocks storage 在底层如何工作，Hansen 开始了他的部分。

他参与 Cortex blocks storage 的起点，是他当时在一个需要为众多客户提供指标与告警的岗位上。他的小团队既需要 Cortex 的可扩展性和多租户，又不希望额外管理一套索引存储。

"blocks storage 方案背后的主要想法，"他解释道，"是为每个租户、在每个 ingester 上打开一个 Prometheus TSDB，然后把这些 block 上传到长期存储。一个 TSDB block 里包含压缩数据点的 chunk，而且重要的是，它同时也包含索引。整个 block 可以很方便地存进对象存储，基本上就消除了运行专用索引存储的必要。"

**但这不就是 [Thanos](https://github.com/thanos-io/thanos) 已经在做的事吗？**

"与其重新发明轮子，"他说，"我们可以利用从 Thanos 学到的经验，并在其上继续生长。"

Hansen 构建了这个想法的初始版本，它包含以下要素：

- 在每个 ingester 上为每个租户打开一个 TSDB 来存储写入的数据。这些 TSDB 会周期性地把 block 写到 ingester 本地磁盘上一个以租户为前缀的目录下。
- ingester 为每个租户启动一个 Thanos shipper，扫描这些 TSDB 目录，并把新写出的 block 上传到长期存储。
- ingester 现在直接从本地 TSDB 提供查询服务。
- ingester 的 TSDB 有给定的保留期，已经上传到存储但超出保留期的 block 会从本地存储中删除。
- 它还修改了 querier，使其使用 Thanos querier，后者会下载并缓存长期存储中每个租户前缀下的索引与 block。querier 随后既可以用缓存的 block 响应请求，也可以按需从 blocks storage 下载 block。

Hansen 特别感谢了 Peter Stibrany 和 Ganesh Vernekar 对这一社区协作的贡献，以及其他投入时间精力把这个想法变成真实方案的人。

"我们又花了九个月的艰苦工作，才让 blocks storage 稳定下来并扩展出去，"他说。

新东西包括：

- 两个新的 Cortex 服务：compactor 和 store-gateway
- 新增三层缓存：index、chunks 和 metadata
- 实现了大部分既有 Cortex 特性，如限流（rate limits）和运维工具
- 大量优化与 bug 修复

"今天，Cortex blocks storage 仍被标记为实验性，但在 Grafana Labs，他们已经在若干集群里规模化运行它，我们预期很快就会把这个特性标记为 stable，"他说。

## Cortex blocks storage 架构

这是当前架构的状态：

"Cortex 的架构在原始的 chunk storage（我们仍会继续支持）和新的 blocks storage 之间变化不大，"Hansen 说。"写入仍然是被分发、复制到 ingester，然后上传到对象存储。读取仍然经过 querier，从 ingester 读取最近的指标。更大的变化来自从长期存储查询时的两处新增。我们加了 store-gateway 和 compactor。"

{{< figure src="/images/posts/grafana/481-kubecon-cloudnativecon-eu-recap-getting-some-thanos-into-cortex-while-scaling-prometheus/01-write-path.svg" caption="blocks storage 的写入路径：distributor 按复制因子 3 分发到 ingester，ingester 每 2 小时落一个本地 block，shipper 上传对象存储。" >}}

**Store-gateway：** 它负责发现新上传的 block。"它会扫描新上传的 block，下载每个 block 索引的一个子集（称为 "index-header"）并缓存在本地，"他说。"借助这些常驻的 index-header，它充当长期存储之上的可查询接口，可以按需查询 block。"

**Compactor：** 它负责通过合并和去重来减少长期存储中的 block 数量。"它会周期性地扫描对象存储，找出可以被压缩的 block，"他说。"它会下载这些候选 block，用其中的数据创建一个新的、更大的 block。然后我们上传这个新 block，并把被压缩掉的 block 标记为删除。"

Hansen 补充说，compactor 和 store-gateway 复用与 Cortex ingester 分发租户相同的分片 ring 代码。"所以随着它们的规模增长，"他说，"它们需要为之工作的租户数量会下降。不过目前仍然没有办法针对单个租户扩展压缩能力。"

### 细看写入路径

对每个用户，一个给定的 metric 会被复制到多个 ingester（复制因子通常是 3）。

"所以你可以看到，同一个 metric 被写进三个不同的 block 和三个不同的 ingester，"Hansen 说。"这些 block 每两个小时写入 ingester 的本地存储一次，一个长期运行的进程——称为 shipper——会发现新写出的 block 并把它们上传到长期存储。"

{{< figure src="/images/posts/grafana/481-kubecon-cloudnativecon-eu-recap-getting-some-thanos-into-cortex-while-scaling-prometheus/02-replication.svg" caption="复制因子 3 的代价：同一份样本在三个 ingester 上各落一个 block 上传，对象存储里躺着三份重复数据，直到 compactor 做垂直压缩去重。" >}}

### 写入路径：可扩展性问题

"这就带来一个关于会创建多少 block 的有趣的扩展问题，"Hansen 说。

"block 的数量会随着集群租户数量快速增长，"他解释道。"1000 个租户、50 个 ingester 这样不大的规模，我们每天就会创建 60 万个 block，一年相当于 2 亿个 block。"

另一个问题：考虑到 Cortex 在 ingester 之间把 series 复制 3 份，样本在存储里也被复制了 3 份。

"既然我们在 ingester 里复制数据（通常建议 3 份），问题就是我们往存储里放了大量完全相同的 metric，而实际上每个数据点在存储里只需要保存一份，"Hansen 说。

解决方案是 **compactor**。

compactor 执行水平压缩（horizontal compaction），在比上传时的 2 小时更长的时间跨度上创建数量更少、体积更大的 block。它还执行垂直压缩（vertical compaction），对来自 ingester 复制的重叠 block 做去重。

结果是**每个租户每天一个 block**，而原本是按每个租户对应的 ingester 数量成倍增加（最高可达 12 倍）。同样重要的是，compactor 可以水平扩展以支撑大量租户。

这个方案降低了压缩之后对象存储的占用，但他指出仍有一个问题。"我们仍然每两小时为每个租户、每个 ingester 上传一个 block，并且在每个 ingester 上为每个租户打开一个 TSDB——这意味着内存占用并不随节点数量的变化而归一。"

解决方案是 **shuffle sharding**。于是对任意给定租户，该用户的 block 只会落在 ingester 的一个子集上。

例如，租户可能被 shuffle shard 到四个 ingester 上。"这样对每个用户来说，每两小时只有四个租户 block 被上传到对象存储，而且每个租户为 TSDB 付出的内存开销是固定的一小块，"他说。"这还有个好处：由于上传的 block 数量减少了，compactor 做压缩的工作量也不再那么大。"

这展示了写入性能，数据来自 Grafana Labs 以及我们运行的环境。可以看到在每秒摄入 250 万样本的情况下，99 分位延迟非常低。

## 把数据查回来

显然，以相当低的延迟每秒高效摄入大量样本是可行的。

但 Pracucci 带着另一个问题回来了：**我们怎么把这些数据查回来？**

"在 Grafana Labs 我们运行的一个集群里，"他说，"我们有一个 3000 万活跃序列的租户跑在 blocks storage 上，这意味着压缩后我们每天大约存 200GB 的 block。如果把这一点外推到一年保留期，意味着我们需要准备好在一个约 70TB 的存储上把这些数据查回来。"

### query-frontend

Pracucci 说，要理解 blocks storage 的读路径如何工作，需要稍微往回退一步，聚焦 **query-frontend**，它是读路径的入口。

提醒一下，query frontend 提供两个主要能力：查询执行的并行化和结果缓存。

"查询执行并行化的基本形式是基于时间切分，"Pracucci 说。"当 query-frontend 收到一个跨越很大时间范围的查询——一个覆盖超过一天的时间范围——query frontend 会把这个查询切成多个查询，每个只覆盖单独一天，并把切分后查询的时间戳对齐到 UTC 午夜。"

所以一个覆盖最近三天的查询实际上会被切成三个不同的查询。"每个查询覆盖不同的一天，这三个切分后的查询会被 querier 并发执行，"他解释道。"它们的结果随后由 query frontend 合并，再把响应发回给 Grafana 或你的查询工具。"

在内部，**querier** 执行的**单个查询**（大多数情况下）只覆盖**一天**。

Pracucci 说，这正是我们默认把 block 压缩到一天周期的首要原因。"在我们的集群里做测试时，我们发现这样能让大时间范围查询获得更好的并行度。"

### querier 与 store-gateway

**querier** 负责执行这些单日查询。

querier 会周期性发现上传到存储的新 block，对 bucket 做一次扫描，并在内存里维护一张包含存储中所有已知 block 的映射表。

每个 block 只需要一点信息：租户 ID、block ID，以及 block 内样本的最小和最大时间戳。

"当 querier 收到一个查询，"Pracucci 说，"它会找出所有在查询起止时间内至少包含一个样本的 block ID。基于筛选出的 block ID，它计算出应该去查询哪一组 store-gateway，以便从那些 block 里把数据查回来。querier 会从 ingester 取还没 flush 到存储的最新数据，并通过 **store-gateway** 查询对象存储里的 block。"

"block 会被分片，并且——可选地——在 store-gateway 之间复制，"Pracucci 说。"这意味着我们可以把 block 水平分片到 store-gateway 池上。而对属于某个 store-gateway 分片的每个 block，store-gateway 都会加载它的 index-header。"

**index-header** 是整个 block 索引的一个小子集。

"在我们的集群里，我们看到 index-header 大约相当于索引的 2%，"他补充道，"所以它只是索引的一小部分，用途是在查询时加速索引查找。"

**querier** 通过持有所需 block 的最小 store-gateway 集合来查询 block。

收到查询时，它先计算出最少需要查询哪些 block ID。然后查 **hash ring**——这是实现分片与复制的基础技术——以找到持有待查 block 的最小 store-gateway 集合，并并发地通过那些 store-gateway 查询这些 block。

### 深入 store-gateway 内部

"如果看单个 store-gateway 内部，"Pracucci 说，"它只会把 index-header 完整下载到本地磁盘，然后加载进内存。但整个索引——或者更大的 chunks 文件——从来不会被完整下载到 store-gateway。"

"完整的索引和 chunks 是在查询时通过多次 GET byte-range 请求惰性拉取的，所以我们在查询时只加载尽可能少的数据，"他说。

store-gateway 收到的单个查询通常包含四部分信息：

- 需要取样本的 series label matcher 集合
- 起始时间戳
- 结束时间戳
- 由 querier 事先算好的 block ID 列表

接下来，store-gateway 在先前下载的 index-header 中所存的符号表（symbols）和 posting 偏移表上做一次本地查找。这次查找的结果是远程查找的输入。

然后，store-gateway 拉取 postings 和 series，接着拉取 chunks——也就是匹配 series 的样本中压缩过的 timestamp-value 对片段。这次远程查找通过 GET byte-range 请求完成。

目标是减少对对象存储的调用次数，既为了性能也为了成本。"大多数对象存储的定价基于已存储数据量（GB）和你发起的 API 调用次数的组合，"Pracucci 说。

因此，他们引入了三层缓存。

**metadata** 缓存供 block 发现机制使用，该机制同时运行在 querier 和 store-gateway 内部。

**index** 缓存是位于 posting 与 series 查找之前的一层缓存。

**chunks** 缓存是位于拉取包含压缩样本的 chunk 之前的一层缓存。

index 缓存和 chunks 缓存只被 store-gateway 使用。

"由于 chunks 文件单个可达 512MB，我们从不完整下载整个对象或整个文件，也从不把一条 512MB 的条目整体缓存，"Pracucci 说。"我们做的是子对象缓存（sub-object caching），把偏移对齐到 16KB。缓存**不是**强制的，它是个可选组件，但在生产环境中推荐开启。"

这项工作在 Cortex 中是作为刚需完成的，但所有改进也都被 backport 到了 Thanos。

{{< figure src="/images/posts/grafana/481-kubecon-cloudnativecon-eu-recap-getting-some-thanos-into-cortex-while-scaling-prometheus/03-query-path.svg" caption="blocks storage 的查询路径：query-frontend 按 UTC 天切分，querier 查 hash ring 选出最小 store-gateway 集合，store-gateway 只用常驻的 index-header 做本地查找，再以 byte-range GET 惰性拉取索引与 chunk。" >}}

### 性能

Grafana Labs 目前运行着若干集群，其中一个测试集群——一个 staging 集群——的配置不太典型，Pracucci 说。

两个完全相同的集群已经运行了几个月。它们在所运行的 Cortex 版本和规模上完全一致——拥有同样数量的 Cortex 节点，摄入同样多的活跃序列，大约 1000 万活跃序列。

他们引入了一个名为 **[query-tee](https://cortexmetrics.io/docs/operations/query-tee/)**（已开源）的代理，把收到的每一个查询都镜像到两个集群，让两个后端集群——一个跑 blocks storage，另一个跑 chunks storage——在性能上比拼。

"我们看到的结论是，在大多数用例里 blocks storage 的性能相当好，与 chunks storage 可比，"Pracucci 说。"我们在 blocks storage 的 p99 延迟上仍有一些尖刺，主要归因于冷缓存。但过去几个月里我们取得的进展和测出的结果都相当不错。我个人相信我们正走在一条好路上，能让 blocks storage 达到与 chunks storage 相当的性能。"

## 下一步

"如果你今天在跑实验性的 blocks storage，或者有兴趣试一下，请注意我们非常接近把它标记为 stable 了，"Pracucci 说。"这是我们预期本季度内会发生的事。"

他补充说，他们目前在做很多事，最重要的是**持续改进查询性能**。"这是一项没有终点的工作，我们在其上做了很多次迭代，"他说。

关于**更快的查询**，有几个他们想实验的想法：

- 完整加载最近几天的索引
- write-through 缓存
- 为 block 分片引入第二个维度

另一个目标是让 **shuffle sharding** 走向生产可用。"基本上，我们希望把 Cortex 集群扩展到任意租户规模——100 个租户、1000 个租户、10000 个租户，"他说。"而我们相信 shuffle sharding 是朝这个方向走的正确道路。"

在 Thanos 社区，Pracucci 说他们最近开始了引入**删除（deletions）**支持的工作——即能够有选择地从 Thanos 中删除 series 和时序数据。

"我们 Cortex 社区对删除也非常感兴趣，"他总结道，"我们会与 Thanos 社区紧密合作把它做出来，并在 Cortex blocks storage 中也引入对删除的支持。"

想了解更多，可以看 Pracucci 最近的两篇博客："[How blocks storage in Cortex reduces operational complexity for running Prometheus at massive scale](/blog/2020/07/29/how-blocks-storage-in-cortex-reduces-operational-complexity-for-running-prometheus-at-massive-scale/?pg=kubecon-cloudnativecon-eu-recap-getting-some-thanos-into-cortex-while-scaling-prometheus&plcmt=in-text)" 和 "[Scaling Prometheus: How we're pushing Cortex blocks storage to its limit and beyond](/blog/2020/08/12/scaling-prometheus-how-were-pushing-cortex-blocks-storage-to-its-limit-and-beyond/?pg=kubecon-cloudnativecon-eu-recap-getting-some-thanos-into-cortex-while-scaling-prometheus&plcmt=in-text)"。

---

## 总结

- **换引擎的动机是运维，不是性能**：blocks storage 的核心收益是砍掉独立索引存储这一套有状态系统，从而减少依赖数量和 TCO；性能上它的目标只是「与 chunks storage 可比」，而不是更快。
- **blocks 天生的两个放大问题必须由 compaction 与 shuffle sharding 兜住**：复制因子 3 让样本在对象存储里存三份、每 2 小时每个 ingester 每个租户各出一个块，不处理就是每天 60 万个块、一年 2 亿个块。垂直压缩去重、水平压缩合并，最终每个租户每天 1 个块。
- **查询侧的关键设计是「只常驻 index-header」**：index-header 约占索引 2%，常驻内存用于本地查找；完整索引与 chunk 走 byte-range GET 按需拉取。不做这件事，70TB 级别的租户数据根本没法在合理延迟内查询。
- **成本模型决定了缓存是必选项**：对象存储按存储量 + API 调用次数计费，byte-range 请求虽小但数量巨大，所以 metadata / index / chunks 三层缓存和 16KB 对齐的子对象缓存不是优化，是成本控制手段。
- **容易踩的坑**：单租户压缩能力仍然无法扩展（compactor 只能整体扩容）；p99 尖刺主要来自冷缓存，新 store-gateway 上线或 block 刚上传时会看到；blocks storage 在 2020 年 8 月还是 experimental，讲者预期「本季度内」转 stable，生产采用需要自行评估这个时间窗。
- 一句话：这不是又造了一个 Thanos，而是把 Thanos 的「块即自包含」思想放进 Cortex 的多租户与查询并行骨架里。
