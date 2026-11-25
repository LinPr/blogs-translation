# Cortex 如何演进到每天摄入 1 万亿个样本

> 原文标题：How Cortex Is Evolving to Ingest 1 Trillion Samples a Day
> 原文链接：https://grafana.com/blog/how-cortex-is-evolving-to-ingest-1-trillion-samples-a-day/
> 发布日期：2020-01-17

---

## 核心要点

- Cortex 2016 年以 Project Frankenstein 之名起步，最初的设计目标是每秒 2000 万个样本、至少 13 个月保留期，如今这套架构每天能支撑数千亿个样本。
- 写入侧不逐样本落库：按 series 做哈希把样本收敛到同一个 ingester，攒满一个 chunk 压缩后整块写入，绕开「2000 万样本 = 2000 万 QPS」的死路。
- 每个样本写到固定的三个 ingester 做复制；因为内容相同则 chunk ID 相同，最终在存储层只留一份副本。
- 索引 schema 已迭代到第 11 套：V9 把「metric name → chunk IDs」改成「metric name → series → chunk IDs」，行大小降低 3–6 倍；V10 再按 series ID 哈希拆成 16 行，支撑单 metric 700–800 万个 series。
- 查询侧靠三级缓存（chunk / index / results）加按天并行化：30 天的查询拆成 30 个并行子查询。index cache 让 Bigtable 对同一行只写一次，CPU 利用率降到 20%。

## 导读

这是一份会议演讲的整理稿，回答的是「Cortex 靠什么撑住每天上万亿个样本的写入与查询」。作者没有停留在架构图层面，而是按时间顺序讲了三次真实撞墙：逐样本写 NoSQL 撑不住、单行索引大到 Bigtable 直接拒绝存储、单个 querier 串行拉一年数据太慢。每一次的解法都能落到一个具体机制上——hashring 决定分片、schema 拆行、缓存加并行化。读完你能得到一组可以迁移到任何大规模时序系统的判断：什么时候该批量、什么时候该复制、什么时候该缓存，以及为什么「多加缓存」这种看似无脑的手段在 NoSQL 上会反过来打满 CPU。

---

随着开源监控系统 [Prometheus](/oss/prometheus/?pg=how-cortex-is-evolving-to-ingest-1-trillion-samples-a-day&plcmt=in-text) 不断成长，以多租户、可水平扩展的方式扩展它的容量、并具备处理无限量长期存储的能力，也成了刚需。

于是在 2016 年，Julius Volz 和 Tom Wilkie（现在在 Grafana Labs）发起了 Project Frankenstein，这个项目最终改名为 [Cortex](https://github.com/cortexproject/cortex)。

“那是个相当简单的系统，大部分重活都由 AWS 和你的账单完成，”Grafana Labs 软件工程师 Goutham Veeramachaneni 在去年 12 月的 Prometheus Berlin meetup 上说。

随着 Cortex 演进，它摄入大样本量的能力也在演进——现在这套架构每天可以支撑数千亿个样本。

> 💡 **译注**：标题写的是「1 万亿」，正文这句说的是「数千亿」，两者差一个数量级——这不是翻译误差，原文本身就不一致。标题更像是给演讲起的抓眼球数字（或对下一阶段目标的表述），而正文的 hundreds of billions 才是有据可依的现状描述。引用这篇文章时如果要给数字，用「数千亿/天」更稳妥；直接把 1 万亿当成 2020 年初的实际吞吐会夸大事实。

在[这次演讲](https://www.youtube.com/watch?v=VHpyP4jSSEY)中，Veeramachaneni——Cortex、Loki 和 Prometheus 的 maintainer——讨论了 Cortex 的演进历程，以及为了以最优的速度和性能承载无限量的数据，各个瓶颈是如何被逐一消除的。

## Cortex 的起源

Project Frankenstein 启动时试图达成三件事：把 Prometheus 做成服务（或者是有一个托管的 Prometheus，数据可以推上去）、提供五年数据量的长期保留、以及更好的可靠性保证。

当时 Weaveworks 想为他们的平台构建一个托管 Prometheus，让所有用户的指标都在这个系统里，并且永远可访问。所以最初的设计文档要求：每秒处理 2000 万个样本且没有上限、至少 13 个月保留期、尽可能用云来简化运维、不引入复杂的有状态服务。

思路是让 Prometheus 把数据推给 ingest 服务，ingest 再转给 storage 服务，由 storage 把数据长期存进 DynamoDB 和 S3。“这样一来，我们只需要管理 ingest、storage 和 query 三个组件，”Veeramachaneni 说，“而且 Querier 可以是无状态的。”

## 为什么需要 hashring

但这意味着 storage 服务会直接写存储。“如果你每秒摄入 2000 万个样本，又想每个样本都写进数据库，那你就是在做 2000 万 QPS，”他解释说，“我不知道有哪个系统能在不花天价的前提下撑住 2000 万 QPS。”

为了减少写入，样本按 Prometheus 的方式压缩，一整块（chunk）包含成千上万个压缩后的样本，一次性持久化。但要这么做，同一个 series 的所有样本必须落到同一个 “chunk storer” 上，这样同一 series 的样本才能被压缩到一起。

“拿到一个样本，你对它做哈希，然后根据哈希值判断它属于哪个节点，”Veeramachaneni 说，并举了五个节点组成一个环、把节点映射到某个数值区间从而明确各自落点的例子。“根本的一点是：同一个 series 的所有样本，都被送到同一个 ingester。”

> 💡 **译注**：为什么一定要「同一个 series 进同一个 ingester」，而不是简单地对样本取模分发？因为压缩的单位是 series 的时间序列片段——一个 chunk 里装着同一 series 在一段时间内的连续样本。如果同一 series 的样本被打散到不同节点，每个节点都只能攒出很小的 chunk，压缩率暴跌，存储和查询开销同时上升。而用 hashring（一致性哈希环）而不是 `hash % N`，是为了让扩缩容只搬动相邻的一段区间：加一个节点时，只有落在新节点接管区间上的 series 需要迁移，其余 series 的落点不变。

然而随之而来的问题是：在内存里做压缩的数据量可能让某个 ingester 重启，那你就丢掉了这个 ingester 上的所有 series 数据。

为了避免这点，每个样本被复制三份。每个样本被送到三个不同的 ingester——始终是同样的三个——然后刷出三个 chunk。“如果 chunk 里的数据相同，chunk ID 就会相同，所以最终你只存一份而不是三份。”

> 💡 **译注**：chunk ID 是内容寻址的——它由 chunk 的标签集合与内容算出，而不是分配一个自增序号。所以三个副本刷出的是三个字节相同、ID 相同的 chunk，存储层可以用 ID 直接去重，复制的代价只体现在写入带宽和 ingester 的内存上，不体现在最终存储容量上。这个设计后来被 Loki 复用（见 [Loki 1.3.0 发布公告](/blog/loki-1-3-0-released/)里把写入量从 2.9 倍降到 1.5 倍的那处改动）。

{{< figure src="/images/posts/grafana/329-how-cortex-is-evolving-to-ingest-1-trillion-samples-a-day/01-write-path.svg" caption="Cortex 写入路径：distributor 按 series 哈希选定 ingester，同一 series 的样本始终落到同一节点（因此复制因子固定为 3 台），攒满一个 chunk 后压缩刷盘；因为 chunk ID 由内容算出，三副本最终只占用一份存储空间。" >}}

## 梳理 schema

Cortex 最初的版本由 Volz 和 Wilkie 在约四个月内写成，所以实践中的 hashring 当然不是唯一需要落地的部分。例如，最初版本把读和写放在同一条路径上，一旦出现坏查询就会丢数据；现在两者走完全不同的路径。架构是在一次次撞上瓶颈、修掉瓶颈的过程中持续演进的。

现在 querier 服务直接与存储对话，既包括保存近期数据的内存 ingester，也包括保存旧数据的 chunk store（DynamoDB + S3）。S3 里存实际的 chunk，DynamoDB 里存索引，用来查出该查询和加载哪些 chunk。

Veeramachaneni 2018 年 3 月刚加入 Grafana 团队时，有八套不同的 schema。这其实说得通：新的 schema 不断被造出来以吸收新的经验——目前有 11 套。“好消息是你永远能读旧 schema 的数据，”他说，“Weaveworks 还有三年半前的数据，你照样能读，所以数据永远不会丢。”

话虽如此，问题还是会出现：为什么不把旧数据迁移到最新的 schema 里以获得更好的性能？“查询超过一周前的数据是极其罕见的，”他说，“想要更快，等一周就好，新数据都会落在新 schema 里。”

Veeramachaneni 刚加入项目时，立刻撞上了一堆挑战。“我们开始接客户，然后什么都崩了，”他承认，“非常慢，客户会说，我的 Prometheus 比这快多了。”

正是不同公司的差异化需求暴露了问题。像 Weaveworks 这样的公司有几千个小客户，而 Grafana 只有少数几个大客户。为了找到一个能通吃的方案，Grafana 改了 schema。问题在于：每次切出一个 chunk 就有一个 chunk ID，于是映射关系是「metric name → 该 metric name 的 chunk ID 列表」，同时也是「labels → chunk ID 列表」。在数据量大、同一个 metric_name 下有数百万个 series 的情况下，同一行里就有数百万个 chunkID，于是 Bigtable（Cortex 支持的、Grafana Labs 在用的后端之一）干脆拒绝查询——事实上连存都不肯存。

于是 V9 诞生了：映射变成「metric name → series name」，再「series name → series → chunk IDs」。这把行大小降低了 3–6 倍。

这解决了问题，但尺寸仍然巨大，于是 V10 把所有内容拆成 16 行。“我们不再查一行，而是在行上挂一个前缀（0–16），对 series ID 做哈希，把行拆成 16 份，”他解释说，“查询时我们把 16 行都查回来，这样行就可用了，单个 metric 有 700 万甚至 800 万个 series 也照样能查，全部能跑通，相当不错。”

虽然 V11 还在开发中，团队同时在做一套模拟 Prometheus TSDB schema 的新 schema。

> 💡 **译注**：V9 和 V10 解决的不是「索引太大占空间」，而是「单行太大直接不可用」。Bigtable 这类宽表对单行的尺寸有硬上限，一旦某一行写进去几百万个 chunkID，写入会被拒、查询会超时——这不是调参能绕过去的边界，只能从数据模型上拆。V10 的 16 路哈希拆分是典型的「以读放大换可写性」：一次查询要多扫 16 行，但每行都在限制之内；因为查询侧可以把 16 行的读取并行化，代价被摊薄了。等到团队决定不再往这套模型上追加复杂度，才转向以 Prometheus TSDB block 为核心的新 schema。

## 优化效率

之所以要做「metric name → series ID」这层映射，是因为很多查询只给了 metric name。此时索引查找虽然不会超时，但要花一两分钟。于是团队决定开始做索引缓存。

在此之前，除了 chunk cache 之外没有任何缓存，chunk cache 只是为了让 Cortex 不要过多访问 S3。“从 S3 查是要花钱的，而且 S3 查询很慢，”他说。团队决定把缓存扩展到其他环节。“于是我们开始在左中右各个地方加缓存。有两个月时间，我们就在干这一件事：加缓存。”

为了跟踪状态，他们加上了 index cache，结果却发现写入给 Bigtable 带来了不该有的压力。这时他们才意识到：由于复制因子，三个不同的 ingester 在刷出同一个 chunk。“当你刷一个 chunk 时，你不只是刷 chunk，还要刷 chunk ID 和 labels 索引。所以刷一个 chunk 不是单个操作，它约等于 chunk 刷新速率加上索引刷新速率之和。而现在根据内容不同，我们可能有三个不同的 chunk ID。”

chunk ID 可能略有差异，但 labels 是一样的——它们被再写一遍，等于在占用 Bigtable CPU 的同时重复覆盖已有数据。

为了解决这个问题，Veeramachaneni 说他们把写入侧的 index cache 做成「每行只写一次」，并加了一项检查来确保一切只被写一次。缓存加完之后，一切都变快了，Bigtable 的 CPU 利用率降到 20%。

仍然有改进空间，于是他们实现了查询缓存：查询方式与向 Prometheus 查一个起止时间和 step 一样。“思路本质上是：你有完全相同的数据，只是末尾多了最后 10 秒那一位，这意味着你仍然可以整段从缓存返回，”他解释说，并指出大多数人用 Grafana 是 10 秒或 5 秒刷新一次。

虽然灵感来自 Trickster，但他们加上的是新的查询前端（front end）索引缓存配合结果缓存。

为了进一步提速，他们还转向查询并行化。“当你收到一个 30 天的查询（这很常见），或者一年的查询，我们需要把这一年的数据全部加载进单个 querier、在单个线程里执行完，”他解释说。于是他们按天拆分，因为索引本来就是按天构建的（前缀就是天）。“如果按天拆，我们总是命中索引的不同部分，这保证不会有俩 querier 重复处理同一件事或命中同一批数据。”

对一个 30 天的查询并行跑 30 个子查询，终于把速度提了上来——也让客户满意了，无论他们的数据量多大。

{{< figure src="/images/posts/grafana/329-how-cortex-is-evolving-to-ingest-1-trillion-samples-a-day/02-query-path.svg" caption="Cortex 查询路径：查询前端按天把一个 30 天的查询切成 30 个分片并行下发，各 querier 命中的是索引的不同区间，因此不会重复处理同一批 chunk。" >}}

## 还在做的事

当前版本的 Cortex 已经从非常简单的架构蜕变为能够高效处理并长期存储海量数据的系统，但 Veeramachaneni 和团队还有一长串待办，以继续改进这个开源项目。

清单上包括：ring 的 gossip 化、去掉 etcd/Consul、更多查询并行化、删除功能、WAL、集中式限流（centralized limits），以及以 TSDB block 为核心重新构想这个项目。

查询前端在 Thanos 里已经可用，而删除能力仍在推进中，预计今年年初可用。

他还讲了多租户系统里集中式限流的重要性——避免单个用户压垮整个系统——以及用 Gossip 替代 Consul 来为 ring 提供一致性保证的工作。

## Cortex 的未来

“本质上，你的 Prometheus 写到一个做认证的前端，前端写到 distributor 和 ingest，另外还有一个 Consul，”他说，并补充现在也支持 Bigtable、Cassandra、DynamoDB、GCS 和 S3。“你会看到一堆缓存，还有一个 alerting 和 ruling 组件，那是你发送告警的地方。”

一切本应易于运维——告警、dashboard、日志、trace 和 postmortem 都在，但他承认有时问题只是熟不熟悉。“建立对系统的信心确实需要一些时间，但一旦有了，就没事了。”

“我看到 Cortex 的主要用例是企业里的多租户环境，在企业里你通常会看到人们走向一个中央指标团队或可观测性团队，由它负责其他所有人的监控，”他说，“你可以有很多不同的团队。它们都往中央推，你得到集中的告警、集中的 dashboard，而中央监控团队知道每个团队产生了多少指标。”

所以往前看，他强调重点会放在 Cortex 内部的 TSDB、零依赖、把告警做成 UI 的一部分，以及大型企业可以直接采用的开源计费与认证。

关于 Cortex 内部的 TSDB，可以拿 Thanos 作参照：Prometheus 带一个 sidecar，加一个中央对象存储系统。Prometheus 把 block 持久化到磁盘后，sidecar 把它上传到对象存储。

“Cortex 极快的原因之一就是它用了 NOSQL 系统。Bigtable 做索引非常好，但换成 Thanos 我们得访问对象存储，那就慢了，”Veeramachaneni 说，并补充团队正在和 Thanos 合作消除性能瓶颈。“希望到 Q1 结束时，我们能把它放到生产系统的某个位置，就为了对比性能。”

---

## 总结

- **批量是写入侧的第一性原理**：Cortex 的所有写入优化都围绕「把 N 个样本合成一个 chunk 再落盘」展开，hashring 存在的目的就是让这个合并成为可能，而不是为了分布式而分布式。
- **复制的成本可以被内容寻址抹掉**：三副本带来的是写入带宽和内存开销，只要 chunk ID 由内容决定，存储层就只留一份；这也解释了为什么压缩算法必须确定性输出（Loki 后来为此放弃 LZ4）。
- **schema 演进是被数据规模逼出来的，不是设计出来的**：V9 到 V10 的拆行发生在「单 metric 数百万 series」这个真实客户场景下，而那之前没人预料到 Bigtable 会直接拒绝存储。
- **缓存要连写入路径一起看**：只给读加缓存会把压力推到写侧，重复刷同一行索引就能打满 Bigtable；「每行只写一次」这个约束比缓存本身更关键。
- **并行化的切分维度要跟索引布局对齐**：按天并行之所以有效，是因为索引前缀就是天，这样各子查询天然不重叠；如果索引不是这个布局，同样的并行只会互相踩。
- 一句话：Cortex 的性能不是某一个设计给的，而是「批量写入 + 内容去重 + 拆行索引 + 分层缓存 + 对齐切分」这五件事叠出来的。
