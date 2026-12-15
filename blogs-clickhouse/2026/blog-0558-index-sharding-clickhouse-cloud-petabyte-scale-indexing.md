# ClickHouse Cloud 的索引分片：PB 级数据需要 PB 级的索引能力

> 原文标题：Index sharding in ClickHouse Cloud: Petabyte-scale data needs petabyte-scale indexing
> 原文链接：https://clickhouse.com/blog/index-sharding-clickhouse-cloud-petabyte-scale-indexing
> 发布日期：2026-04-21
> 原文作者：James Cunningham

---

## 核心要点

- 索引分片（Index Sharding）把主键索引与二级索引的**分析工作**按 part 拆给集群里所有副本，每个副本只加载 **1/N** 的索引，于是索引占用的工作内存总量被静态钉死在「索引本身有多大」，不再随副本数线性增长。
- 在此之前，一个 100 GB 的主键索引在 12 副本集群里会占掉 **1.2 TB** 工作内存；PB 级表的主键索引单副本就能到 **100–400 GiB**，再叠加 bloom filter、全文索引和向量索引，加副本反而越加越糟。
- 在 **500 亿行**、17,000 个 part、600 万个 mark 的表上、**10 副本**基准：bloom filter 查询从 8.5s 降到 1.1s（**7.7×**），向量检索 6.5s→0.9s（**7.2×**），全文检索 3.1s→0.53s（**5.8×**），主键范围查询 1.0s→0.23s（**4.3×**）。
- 副本从 10 扩到 20 还能再快 **1.4–1.7×**；而不开分片时，加副本对索引分析毫无帮助，那部分始终是单节点工作。
- 分片自动触发，但要同时满足两个表级阈值：`distributed_index_analysis_min_parts_to_activate`（默认 `10` 个 part）与 `distributed_index_analysis_min_indexes_bytes_to_activate`（默认 `1073741824`，即 1 GB 未压缩索引）；单个 part 分析失败时不做重试，直接回退到发起节点本地加载分析，新增了失败面却没新增可用性风险。
- 目前该能力在 ClickHouse Cloud 上以 **private preview** 形式提供给 **SharedMergeTree** 表，需要向客户团队申请。

## 导读

当表大到 PB 级、副本多到几十个时，ClickHouse 的瓶颈会从「读数据」前移到「读索引」——因为索引必须先整块进工作内存，分析才能开始，而每个副本都在重复加载同一份索引。这篇文章讲的是 ClickHouse Cloud 如何把这一步也做成横向扩展：用一致性哈希把 part 的分析任务分给所有副本，各自只加载属于自己的那一片索引，再把匹配的 granule 区间汇总给发起节点。结论是一个「三重收益」——每副本索引内存随扩副本下降、索引分析吞吐随副本数上升、而且因为局部性变好单机处理也更快。读者能拿到具体的触发阈值、失败回退策略、可复现的基准数字，以及判断自己负载是否适合开启分片的标准。

---

> **TL;DR**：索引分片把主键索引和二级索引的分析任务分散到各个副本上，把工作内存让给查询执行本身，在我们对一个 500 亿行表的测试中让索引分析最快提速 **7.7×**。

## 下一个需要扩展的瓶颈

ClickHouse 生来就是为了在大规模下保持高速。

但「规模」对每个人意味着不同的东西。对 ClickHouse 工程团队来说，它是一个循环：盯住一个被认为是「大」的数字，努力把它的感知变成「正常」，然后再去找下一个数字。我们最近盯住的两个数字是**索引大小**和**索引分析时间**。

ClickHouse 23.3 引入的**[并行副本（parallel replicas）](https://clickhouse.com/blog/clickhouse-release-23-03#parallel-replicas-for-utilizing-the-full-power-of-your-replicas-nikita-mikhailov)**，通过把数据读取分散到整个集群，让查询执行实现了横向扩展。

（原文此处有一段演示动画：<https://clickhouse.com/uploads/Blog_Index_Sharding_Animations_01_8b418cd431.mp4>）

索引分片把同一个原则又往前推了一步：推到**任何数据被读取之前**发生的那个索引分析阶段。

到目前为止，ClickHouse 一直运行在一个假设之下：每个副本都会把完整的索引从对象存储加载进工作内存。

（原文此处有一段演示动画：<https://clickhouse.com/uploads/Blog_Index_Sharding_Animations_02_529e2bc641.mp4>）

对大多数负载来说这不是问题。索引很小，工作内存很充裕，而 ClickHouse 的稀疏索引设计本身就让一切保持精简。

但在真正巨大的规模下——几千亿行、几 PB 数据、几十个副本——光主键索引在每个副本上就可能达到 100 GB 甚至更多。再叠加向量检索索引、bloom filter 和全文检索索引，你面对的就是一个非常昂贵的局面：同一份庞大的索引，在每一个副本上被冗余加载。

索引分片改变了这个约定。不再是每个副本都加载全部，索引被切分到整个集群上。每个副本只拥有一片，合起来覆盖全部。

（原文此处有一段演示动画：<https://clickhouse.com/uploads/Blog_Index_Sharding_Animations_03_3d31b3b64b.mp4>）

结果是三个叠加的收益：

1. 随着你横向扩展，每个副本分配给索引的工作内存更少；
2. 因为工作被并行分摊到更多机器上，索引分析可以横向扩展；
3. 因为[引用局部性（locality of reference）](https://en.wikipedia.org/wiki/Locality_of_reference)大幅提升，单个节点的处理也更快。

## 索引分析是怎么工作的

数据写入 ClickHouse 的 MergeTree 表时，会被组织成 *[part](https://clickhouse.com/docs/parts)*：不可变、自包含的列数据单元。每个 part 写入时，ClickHouse 会就地构建它的索引，并把索引和列数据一起存进对象存储。

![Blog-Index_Sharding.001.png](https://clickhouse.com/uploads/Blog_Index_Sharding_001_be93967e06.png)

在 ClickHouse Cloud 里，这意味着[主键索引](https://clickhouse.com/docs/primary-indexes)、[mark 文件](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes#mark-files-are-used-for-locating-granules)以及任何[二级索引](https://clickhouse.com/docs/optimize/skipping-indexes)都和 part 数据本身放在同一个位置。

当一个查询到来并触及某个带索引的列时，ClickHouse 必须先把这些索引文件从对象存储加载进工作内存，然后才能判断哪些 granule 值得读。

![Blog-Index_Sharding.002.png](https://clickhouse.com/uploads/Blog_Index_Sharding_002_52ae76e4b0.png)

索引没法在磁盘上、也没法直接在对象存储里被查询；它必须驻留在内存中，分析才能进行。

这就是为什么索引内存对每个副本都是一项固定成本：每一个参与查询分析的副本，都必须在开始分析之前把相关索引加载好。

ClickHouse 的主索引是刻意稀疏的。它不追踪每一行，而是每个 granule 只存一条记录（称为一个 mark）；granule 默认是 8,192 行一个块。

![Blog-Index_Sharding.003.png](https://clickhouse.com/uploads/Blog_Index_Sharding_003_10c91d8985.png)

> 这让索引小到足以完整放进内存，同时仍然提供[快速二分查找](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes#the-primary-index-is-used-for-selecting-granules)的能力，用来跳过索引判定为无关的数据。

当你执行一个带 **`WHERE`** 子句、且读取了带索引列的查询时，ClickHouse 会执行*索引分析*：这是一个两步过程。第一步，如果表配置了[分区键](https://clickhouse.com/docs/engines/table-engines/mergetree-family/custom-partitioning-key)，它会先把无关分区从查询里剔除；第二步，它扫描每个数据 part 的 mark，找出哪些 granule *可能*包含匹配的行，把其余部分完全跳过，然后只把选中的 granule 从磁盘流式读出来。这就是 ClickHouse 那股标志性速度的来源。在一张索引建得好的表上，它只读取了数据中极小的一部分。

同一套机制也适用于二级索引：用于集合成员判断的 bloom filter、用于全文检索的[文本索引](https://clickhouse.com/blog/clickhouse-full-text-search-object-storage)，以及用于近似最近邻的向量索引——它们都会从各自的索引文件被加载进工作内存，用来驱动 granule 跳过。

对一张典型的有几十亿行的表来说，这完全可控。瓶颈出现在规模曲线的高端。

## 瓶颈：索引不会随副本一起横向扩展

在 ClickHouse Cloud 里，所有副本共享存储。一张有 5 PB 数据放在对象存储里的表，并不需要在副本之间复制这份数据；被复制的只有计算。数据留在一个地方，副本在需要的时候流式拉取自己需要的部分。

![Blog-Index_Sharding.004.png](https://clickhouse.com/uploads/Blog_Index_Sharding_004_f538eee94f.png)

但到目前为止，索引并没有享受同等待遇。虽然每个索引都和存储里的数据存在一起，每一个对外提供查询服务的副本，都必须把活跃的主键索引从对象存储加载进**自己**的工作内存。

![Blog-Index_Sharding.005.png](https://clickhouse.com/uploads/Blog_Index_Sharding_005_1d181fd80c.png)

每一个要评估 bloom filter 或文本索引的副本，也会加载那份索引；或者通过 `use_skip_indexes_on_data_read`，把 skip index 的评估从索引分析阶段下推到数据读取阶段。如果你为了更高的查询并发或更大吞吐而加副本，每个新副本都会带来一份完整的索引副本。

在 PB 级规模下，光主键在内存里就可能达到每副本 100–400 GiB。再叠加二级索引的 mark，加上向量检索与全文检索越来越流行，加副本的内存成本会占到工作内存的相当一部分——而这部分内存本可以用来处理查询。

瓶颈在于：你加副本的目的恰恰是为了获得更多横向扩展的性能，而加得越多，情况越糟。对一个 100 GB 的索引来说，整个集群累计消耗的工作内存直接随副本数增长：

| 副本数 | 每副本索引内存 | 累计索引内存 |
|--------|----------------|--------------|
| 1      | 100 GB         | 100 GB       |
| 3      | 100 GB         | 300 GB       |
| 6      | 100 GB         | 600 GB       |
| 9      | 100 GB         | 900 GB       |
| 12     | 100 GB         | 1.2 TB       |

每个副本都持有同一份完全相同的索引。这份索引的每一个字节都在整个集群里被完整复制了一遍，而账单随着你添加的每一个节点增长。

![Blog-Index_Sharding.006.png](https://clickhouse.com/uploads/Blog_Index_Sharding_006_1fb52ec0f5.png)

## 索引分片与核心概念

索引分片背后的核心洞察很简单：

> 如果你有 N 个副本，每个副本只需要负责整个索引的 1/N。

![Blog-Index_Sharding.007.png](https://clickhouse.com/uploads/Blog_Index_Sharding_007_94537217c1.png)

具体机制是这样的：当查询到来时，查询发起节点不再在本地加载并分析完整索引，而是把工作分散到所有可用副本上。每个副本通过一个虚拟哈希环收到一部分要分析的数据 part——这项技术称为一致性哈希（consistent hashing）。每个副本从对象存储加载分配给自己的那部分索引，执行分析，返回匹配到的 granule 区间。发起节点把这些结果合并成「需要读什么」的完整视图，而没有任何一个节点曾经碰过整份索引。

实际的数据读取随后照常通过并行副本进行，每个副本负责读取自己分析过的那部分数据。

你可以用 `EXPLAIN indexes=1` 看到这种分配：

```sql
EXPLAIN indexes=1
SELECT UserID FROM hits
WHERE UserID = 1
SETTINGS distributed_index_analysis = 1
FORMAT LineAsString;
```

```text
Indexes:
PrimaryKey
  Keys: UserID
  Condition: (UserID in [...])
  Parts: 208/208
  Granules: 247702/143169495
  Distributed:
    Address: replica-1:9000  Parts received: 35  Granules received: 45094
    Address: replica-2:9000  Parts received: 47  Granules received: 53988
    Address: replica-3:9000  Parts received: 43  Granules received: 47387
    Address: replica-4:9000  Parts received: 43  Granules received: 56130
    Address: replica-5:9000  Parts received: 40  Granules received: 45103
```

同样的分配关系画成图：

{{< figure src="/images/posts/clickhouse/blog-0558-index-sharding-clickhouse-cloud-petabyte-scale-indexing/01-flow.svg" caption="索引分片的分析路径：发起节点按 part 把分析任务哈希分派给各副本，每个副本只加载 1/N 的索引并返回匹配的 granule 区间，发起节点合并后交给并行副本去读数据。" >}}

> 这种分配覆盖了所有索引类型。

主键索引、bloom filter、全文检索索引和向量检索索引都包含在内。这对二级索引尤其重要——二级索引相对于表本身的体积可能更大。一张带多个文本索引或向量索引的表，很容易累积几百 GB 的索引数据，而这些数据过去不得不在每个节点上复制一份。

> 💡 **译注**：为什么索引「必须驻留内存」而不能像数据那样流式读取？因为索引分析是**随机访问**——二分查找每跳一次都要落到一个任意位置，对象存储的一次 GET 延迟在几十毫秒量级，一次查询要做几十跳，光延迟就足以毁掉整个查询。而列数据是**顺序扫描**，可以批量大块拉取、延迟被摊薄。所以索引的成本结构是「一次性把整块搬进内存，之后每次访问都近乎免费」，这也正是它能被分片解决的原因：只要求每个副本手上那份完整，不要求每个副本都有全部。

## 往服务里加一个副本时会发生什么？

当有新副本加入服务时，part 的分配会按新的副本数重新平衡。新副本加入集群时，可以选择在 `prewarm_primary_key_cache` 和 `prewarm_mark_cache` 都开启的情况下，带着已经预填充的主键缓存和 mark 缓存就位。如果没有开启，新副本一开始消耗的内存更少，会在分析请求到来时按需从对象存储加载分配给它的索引。当 `use_primary_key_cache` 开启时，已有副本会检测到某些 part 不再由自己负责，并在后台把它们卸载掉，自动回收工作内存。

这正是 ClickHouse Cloud 的计算存储分离发挥特别红利的地方。

在传统的 shared-nothing 架构里，加一个副本意味着先把数据搬过去或复制到新节点，它才能参与查询执行。在 ClickHouse Cloud 里，数据从不移动。所有副本从同一份共享对象存储读取，所以新副本只要加载完自己那份索引分片，就能立刻开始响应索引分析请求。横向扩展的成本完全由索引加载时间决定，而不是数据传输。

结果是，索引分片的内存收益恰好在最需要的时候复利：随着你扩展，每个副本的索引占用缩小，而添加下一个副本只需要「预热总索引的一小部分」那点时间。

![Blog-Index_Sharding.009.png](https://clickhouse.com/uploads/Blog_Index_Sharding_009_3f8d705b6b.png)

## 索引分析失败时 ClickHouse 如何自保？

瞬时故障处理是分布式系统里必须考虑的关键环节。对某个特定 part 的索引分析请求会瞬时失败的原因有好几种，常见的包括发起节点与负责副本之间的网络故障，以及负责副本还没有加载被请求的那个 part；但分布式系统里「事情能怎么坏」这份清单每天都在增加令人兴奋的新条目，所以我们先聊聊已知情况是怎么处理的。

当发起节点把一次索引分析分散到所有副本时，副本会针对每个被要求分析的 part 返回分析结果。如果某个 part 分析失败，我们的方案很简单：**退回本地分析该 part**。发起节点不会去重试那个初次失败的副本，而是把这个 part 的索引加载进本地内存，自己跑分析。后续请求仍然会继续找那个负责节点，任何失败都会导致回退到发起节点的内存。

## 索引分片如何降低副本的内存占用？

在索引分片之前，副本数与索引内存之间的关系是线性且无法回避的。一个 100 GB 的索引分布在三个副本上，合计消耗 300 GB 工作内存。扩展到九个副本，这个数字变成 900 GB，每个副本都背着完整的重量，无论有多少别的副本在做同一件事。

引入索引分片之后，整个集群中索引累计消耗的工作内存被静态地限制在「索引本身有多大」这个上界，与你跑多少副本无关。加更多副本，累计总量保持平稳，而每个副本的份额按比例缩小。

![Blog-Index_Sharding.010.png](https://clickhouse.com/uploads/Blog_Index_Sharding_010_3eca2acf20.png)

我们看一个例子，索引分析在 ClickHouse 集群里可能怎么被分配。一张表有 16 GB 主键、分布在 25 个 part 上，在 10 个副本上启用分布式索引分析，内存分布如下：

| 副本      | 主键内存 | 分配的 part 数 |
|-----------|----------|----------------|
| replica-1 | 3.57 MB  | 193            |
| replica-2 | 3.41 MB  | 210            |
| replica-3 | 3.69 MB  | 219            |
| replica-4 | 3.72 MB  | 226            |
| replica-5 | 3.84 MB  | 226            |

每个副本只持有自己需要的部分。那 16 GB 索引在整个集群里只存在一份（合计），而不是每个节点各存一份。这改变了扩容的经济账：你可以为了并发和吞吐增加副本数，而不必被迫为了吸收索引内存开销去采购越来越大的实例。

> 每个副本上释放出来的工作内存，可以用回它本来该用的地方：处理查询。

## 索引分片如何提升分析性能？

还有第二个收益，它会和第一个叠加：当索引分析被分散之后，它也**更快**了。

没有索引分片时，从单个查询的视角看，索引分析本质上被绑在单节点上。一个节点干完所有的活，在几亿个 granule 的 mark 里扫一遍，然后才能真正开始读数据。对带重度且高选择性二级索引（比如向量检索和全文检索）的表来说，这个分析阶段往往是查询的主要成本。

把分析分散到副本上，就把这个单点瓶颈变成了分布式瓶颈。每个副本同时处理自己那一片，发起节点合并的是紧凑的区间结果，而不是自己做完整评估。更多副本意味着更多并行，更多并行意味着更快的分析。

在一张 500 亿行的表上（17,000 个 part，600 万个 mark），以 10 个副本做基准测试：

| 查询类型       | 无分布式索引分析 | 有分布式索引分析 | 加速比 |
|----------------|------------------|------------------|--------|
| 主键范围查询   | 1.0s             | 0.23s            | 4.3x   |
| Bloom filter 查找 | 8.5s          | 1.1s             | 7.7x   |
| 向量检索       | 6.5s             | 0.9s             | 7.2x   |
| 全文索引检索   | 3.1s             | 0.53s            | 5.8x   |

随着副本增加，收益还会进一步叠加。开启索引分片后从 10 个副本扩到 20 个：

| 查询类型       | 10 副本 | 20 副本 | 额外加速比 |
|----------------|---------|---------|------------|
| 主键范围查询   | 0.23s   | 0.16s   | 1.4x       |
| Bloom filter 查找 | 1.1s | 0.65s   | 1.7x       |
| 向量检索       | 0.9s    | 0.52s   | 1.7x       |
| 全文索引检索   | 0.53s   | 0.37s   | 1.4x       |

不开索引分片时，加副本能提升数据读取吞吐，但对索引分析毫无帮助——它仍然是单节点工作。开了之后，你加的每一个副本都同时贡献分析吞吐和内存分摊。对那些索引分析是瓶颈的查询（在带二级索引的大表上很常见，尤其是全文检索和向量检索），这就是「索引分析是每查必付的税」和「索引分析是你在副本上投入的倍增器」之间的差别。

## 什么样的负载收益最大？

在索引分析**已经**是查询成本重要组成部分的场景下，索引分片效果最好：大表、多个二级索引、高副本数、依赖这些索引在数据读取前剔除 granule 的高选择性过滤条件。全文检索、向量相似度和 bloom filter 索引是最清楚的例子。在大表上，它们每一个都可能占用每副本数 GB 的工作内存；一旦表跨进这个区间，内存节省和分析并行度都会随每一个新增副本复利。

为了保证「分散分析」的协调开销始终值回票价，索引分片要同时满足两个表级阈值才会自动激活。第一个是 `distributed_index_analysis_min_parts_to_activate`（默认 `10`），要求 part 数达到下限才尝试分散。第二个、也是更重要的一个是 `distributed_index_analysis_min_indexes_bytes_to_activate`（默认 `1073741824`，即 1 GB），要求磁盘上所有索引未压缩大小合计超过 1 GB。低于这个阈值，本地加载索引又快又便宜；超过这个阈值，分析成本才开始以「分散能有效缓解」的方式影响查询延迟和每副本工作内存。

两个阈值都是表级设置，可以按你的负载调整：

```sql
ALTER TABLE my_favorite_table MODIFY SETTING
    distributed_index_analysis_min_parts_to_activate = 20,
    distributed_index_analysis_min_indexes_bytes_to_activate = 21474836480; -- 20 GB
```

在开启 `distributed_index_analysis` 的前提下，两个条件都需要满足，分析才会从本地升级为分布式，从而确保较小的分析仍然保持良好性能。

## 能看个演示吗？

在我们一个内部数据库上，有一个覆盖八张子表的 merge 表；我们可以构造 `SELECT * ... LIMIT 1` 这样的查询，保证所有 granule 都被选中、让查询处理阶段来限制我们的查询。用一段精简的索引分析输出，可以看出共有十个副本参与索引分析的分发：

```text
EXPLAIN indexes=1 select * from merge_table.merge_table LIMIT 1
SETTINGS distributed_index_analysis = 1
FORMAT LineAsString;

Expression ((Project names + (Projection + Change column names to column identifiers)))
  Limit (preliminary LIMIT)
    ReadFromMerge
      Expression
        ReadFromMergeTree (merge_table.merge_table)
        Indexes:
          MinMax
            Condition: true
            Parts: 1877/1877
            Granules: 292646425/292646425
          Partition
            Condition: true
            Parts: 1877/1877
            Granules: 292646425/292646425
          PrimaryKey
            Condition: true
            Parts: 1877/1877
            Granules: 292646425/292646425
            Distributed:
              Replicas: 10
              Parts send: 1074
              Parts received: 1074
              Granules send: 279134908
              Granules received: 279134908
          Ranges: 1877
          Tables: 8
```

如果我们去掉 `compact=1` 把分析展开、放大到各个部分，就能看到有两张表因为体积而获得了分布式分析的资格：

```text
EXPLAIN indexes=1 select * from merge_table.merge_table LIMIT 1
SETTINGS distributed_index_analysis = 1
FORMAT LineAsString;

Expression ((Project names + (Projection + Change column names to column identifiers)))
...
      Expression
        ReadFromMergeTree (merge_table.table-1)
        Indexes:
          ...
          PrimaryKey
            Condition: true
            Parts: 11/11
            Granules: 1314708/1314708
          Ranges: 11
      Expression
        ReadFromMergeTree (merge_table.table-2)
        Indexes:
          ...
          PrimaryKey
            Condition: true
            Parts: 112/112
            Granules: 76119629/76119629
            Distributed:
              Address: replica-1:9000
              Parts send: 24
              Parts received: 24
              Granules send: 16902011
              Granules received: 16902011
              Address: replica-2:9000
              Parts send: 21
              Parts received: 21
              Granules send: 13104084
              Granules received: 13104084
              ...
          Ranges: 112
      Expression
        ReadFromMergeTree (merge_table.table-3)
        Indexes:
          ...
          PrimaryKey
            Condition: true
            Parts: 14/14
            Granules: 41/41
          Ranges: 14
      Expression
        ReadFromMergeTree (merge_table.table-4)
        Indexes:
          ...
          PrimaryKey
            Condition: true
            Parts: 21/21
            Granules: 1955/1955
          Ranges: 21
      Expression
        ReadFromMergeTree (merge_table.table-5)
        Indexes:
          ...
          PrimaryKey
            Condition: true
            Parts: 401/401
            Granules: 654988/654988
          Ranges: 401
      Expression
        ReadFromMergeTree (merge_table.table-6)
        Indexes:
          ...
          PrimaryKey
            Condition: true
            Parts: 962/962
            Granules: 203015279/203015279
            Distributed:
              Address: replica-1:9000
              Parts send: 195
              Parts received: 195
              Granules send: 43951345
              Granules received: 43951345
              Address: replica-2:9000
              Parts send: 172
              Parts received: 172
              Granules send: 37951746
              Granules received: 37951746
              ...
      Expression
        ReadFromMergeTree (merge_table.table-7)
        ...
          PrimaryKey
            Condition: true
            Parts: 253/253
            Granules: 11413730/11413730
          Ranges: 253
      Expression
        ReadFromMergeTree (merge_table.table-8)
        Indexes:
          ...
          PrimaryKey
            Condition: true
            Parts: 103/103
            Granules: 125095/125095
          Ranges: 103
```

我们得到的结果是：granule 在两次分布式分析之间分布得相当均匀，其余的表则本地分析。

**分布在 5 个副本上（table-2 与 table-6）：**

| 副本      | 分配的 part 数 | 分配的 granule 数 |
|-----------|----------------|-------------------|
| replica-1 | 193            | 51,055,830        |
| replica-2 | 210            | 51,297,728        |
| replica-3 | 219            | 60,853,356        |
| replica-4 | 226            | 57,846,820        |
| replica-5 | 226            | 58,081,174        |

**在发起节点本地分析（全部低于阈值的表）：**

| 表      | part 数 | granule 数  |
|---------|---------|-------------|
| table-1 | 11      | 1,314,708   |
| table-3 | 14      | 41          |
| table-4 | 21      | 1,955       |
| table-5 | 401     | 654,988     |
| table-7 | 253     | 11,413,730  |
| table-8 | 103     | 125,095     |

### 分布式索引分析的完整 EXPLAIN 输出


```text
EXPLAIN indexes=1 select * from merge_table.merge_table LIMIT 1
SETTINGS distributed_index_analysis = 1
FORMAT LineAsString;

Expression ((Project names + (Projection + Change column names to column identifiers)))
  Limit (preliminary LIMIT)
    ReadFromMerge
      Expression
        ReadFromMergeTree (merge_table.table-1)
        Indexes:
          MinMax
            Condition: true
            Parts: 11/11
            Granules: 1314708/1314708
          Partition
            Condition: true
            Parts: 11/11
            Granules: 1314708/1314708
          PrimaryKey
            Condition: true
            Parts: 11/11
            Granules: 1314708/1314708
          Ranges: 11
      Expression
        ReadFromMergeTree (merge_table.table-2)
        Indexes:
          MinMax
            Condition: true
            Parts: 112/112
            Granules: 76119629/76119629
          Partition
            Condition: true
            Parts: 112/112
            Granules: 76119629/76119629
          PrimaryKey
            Condition: true
            Parts: 112/112
            Granules: 76119629/76119629
            Distributed:
              Address: replica-1:9000
              Parts send: 24
              Parts received: 24
              Granules send: 16902011
              Granules received: 16902011
              Address: replica-2:9000
              Parts send: 21
              Parts received: 21
              Granules send: 13104084
              Granules received: 13104084
              Address: replica-3:9000
              Parts send: 20
              Parts received: 20
              Granules send: 12832693
              Granules received: 12832693
              Address: replica-4:9000
              Parts send: 23
              Parts received: 23
              Granules send: 16373147
              Granules received: 16373147
              Address: replica-5:9000
              Parts send: 24
              Parts received: 24
              Granules send: 16907694
              Granules received: 16907694
          Ranges: 112
      Expression
        ReadFromMergeTree (merge_table.table-3)
        Indexes:
          MinMax
            Condition: true
            Parts: 14/14
            Granules: 41/41
          Partition
            Condition: true
            Parts: 14/14
            Granules: 41/41
          PrimaryKey
            Condition: true
            Parts: 14/14
            Granules: 41/41
          Ranges: 14
      Expression
        ReadFromMergeTree (merge_table.table-4)
        Indexes:
          MinMax
            Condition: true
            Parts: 21/21
            Granules: 1955/1955
          Partition
            Condition: true
            Parts: 21/21
            Granules: 1955/1955
          PrimaryKey
            Condition: true
            Parts: 21/21
            Granules: 1955/1955
          Ranges: 21
      Expression
        ReadFromMergeTree (merge_table.table-5)
        Indexes:
          MinMax
            Condition: true
            Parts: 401/401
            Granules: 654988/654988
          Partition
            Condition: true
            Parts: 401/401
            Granules: 654988/654988
          PrimaryKey
            Condition: true
            Parts: 401/401
            Granules: 654988/654988
          Ranges: 401
      Expression
        ReadFromMergeTree (merge_table.table-6)
        Indexes:
          MinMax
            Condition: true
            Parts: 962/962
            Granules: 203015279/203015279
          Partition
            Condition: true
            Parts: 962/962
            Granules: 203015279/203015279
          PrimaryKey
            Condition: true
            Parts: 962/962
            Granules: 203015279/203015279
            Distributed:
              Address: replica-1:9000
              Parts send: 195
              Parts received: 195
              Granules send: 43951345
              Granules received: 43951345
              Address: replica-2:9000
              Parts send: 172
              Parts received: 172
              Granules send: 37951746
              Granules received: 37951746
              Address: replica-3:9000
              Parts send: 190
              Parts received: 190
              Granules send: 38465035
              Granules received: 38465035
              Address: replica-4:9000
              Parts send: 203
              Parts received: 203
              Granules send: 41708027
              Granules received: 41708027
              Address: replica-5:9000
              Parts send: 202
              Parts received: 202
              Granules send: 40939126
              Granules received: 40939126
          Ranges: 962
      Expression
        ReadFromMergeTree (merge_table.table-7)
        Indexes:
          MinMax
            Condition: true
            Parts: 253/253
            Granules: 11413730/11413730
          Partition
            Condition: true
            Parts: 253/253
            Granules: 11413730/11413730
          PrimaryKey
            Condition: true
            Parts: 253/253
            Granules: 11413730/11413730
          Ranges: 253
      Expression
        ReadFromMergeTree (merge_table.table-8)
        Indexes:
          MinMax
            Condition: true
            Parts: 103/103
            Granules: 125095/125095
          Partition
            Condition: true
            Parts: 103/103
            Granules: 125095/125095
          PrimaryKey
            Condition: true
            Parts: 103/103
            Granules: 125095/125095
          Ranges: 103
```

## 我怎么自己试试索引分片？

索引分片目前已在 ClickHouse Cloud 上以 **private preview** 形式提供，适用于 **SharedMergeTree** 表。如果你的负载规模已经到了「索引内存是约束」或者「索引分析时间是查询延迟的重要组成」的程度，我们希望听到你的情况。

要申请访问权限，请联系你的 ClickHouse 客户团队，或通过 [clickhouse.com/contact](https://clickhouse.com/contact) 联系我们。

## 总结

1. **索引分析的瓶颈是「每副本一份全量索引」这个假设**。数据已经共享存储、可以流式拉取，但索引必须先整块进内存才能做二分查找，所以它成了唯一还随副本数线性复制的固定成本。PB 级表主键单副本 100–400 GiB，这个成本会挤掉本该用于查询执行的工作内存。
2. **分片把它变成「按 part 分摊」**：一致性哈希把 part 分给各副本，每个副本只加载 1/N，发起节点合并各副本返回的 granule 区间。累计索引内存因此被静态钉在「索引本身大小」，加副本不再抬总内存。
3. **收益是三重叠加的**：内存下降、分析并行度上升、局部性变好让单机处理也更快。500 亿行表 10 副本上，bloom filter 快 7.7×、向量检索快 7.2×、全文检索快 5.8×；10→20 副本再快 1.4–1.7×。
4. **默认是自动触发的，但阈值可以按负载调**：`distributed_index_analysis_min_parts_to_activate`（默认 10）与 `distributed_index_analysis_min_indexes_bytes_to_activate`（默认 1 GB 未压缩索引）两个条件同时满足才从本地升级为分布式——这是为了不让协调开销吃掉小分析的收益。
5. **失败语义是「回退本地」，不是重试**：某个 part 分析失败时，发起节点自己把它加载进内存分析，后续请求仍走负责节点。这避免了分布式路径引入新的可用性风险，代价是失败期间该 part 会临时消耗发起节点的内存。
6. **适用边界**：索引分析已经是查询成本重要组成部分的负载收益最大——大表、多个二级索引（全文、向量、bloom filter）、高副本数、高选择性过滤。条件不足的小表开不开都行，因为本地加载本来就又快又便宜。

一句话概括：索引分片没有让索引变小，而是让「每个副本都必须拥有整份索引」这条假设不再成立——这把索引内存从随副本数增长的成本，变成了一个与副本数无关的常数。
