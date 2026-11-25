# Metrictank 数据分布：寻找最佳哈希方法

> 原文标题：Metrictank Data Distribution: The Quest for the Best Hashing Method
> 原文链接：https://grafana.com/blog/metrictank-data-distribution-the-quest-for-the-best-hashing-method/
> 发布日期：2020-01-07

---

## 核心要点

- Metrictank 集群靠 gossip 自发现，每个实例持有一个或多个 32-bit partition ID；指标按元数据哈希落到同 partition 的实例上，任一实例都能代理读全集群的数据。
- 原基线是 Sarama 内置的 FNV-1a（32-bit）+ 取模：每次 205 ns、零分配；换成 jump hash 后 FNV-1a 反而涨到 286 ns。
- 六种组合里 xxHash + jump 最快（99 ns、零分配），MetroHash + jump 次之（101 ns）。
- 分布均匀度上各函数差别很小，`sum + jump` 与 `FNV-1a + jump` 只是 CPU 开销明显更高。
- 2019 年 8 月起，`xxHash + jump` 成为启用 tags 支持的 Metrictank 的默认分区器。
- 自己实现分区器后，Kafka 消息不再携带 key（原本只为算 partition），顺带省下带宽和磁盘。

## 导读

这篇要回答的是：Metrictank 把指标分配到不同实例时，该用哪个哈希函数。作者列出三条评判标准（分布是否均匀、单次计算是否够便宜、Go 里有没有可靠实现），实测了 6 种「哈希 + jump hash」组合的耗时、内存分配和分布均匀度。结论是 `xxHash + jump` 又快又均匀，于是被定为默认；jump hash 本身快到无法单独 benchmark，瓶颈落在 CPU cache miss 上。读完你能拿到一组可直接复用的哈希选型数据，也能理解为什么「换分区器」会顺手牵出「Kafka 消息不用再带 key」这种收益。

---

在这篇博客里，我们会聊聊：为了给 Metrictank 的数据分布找到最佳哈希方法，我们做了哪些实验。

## Metrictank 集群

运行一个 Metrictank 集群很容易：集群的每个成员只需要知道至少一个其他 peer 的 IP 或主机名（在 `metrictank.ini` 配置文件的 `[cluster]` 段或环境变量 `MT_CLUSTER_PEERS` 里设置），然后它们就会开始 gossip peer 状态并组成集群。

任何一个 Metrictank 实例都能为集群中任意位置的数据提供读服务。Metrictank 实例通过 gossip 知道所有其他 peer，维护全部 peer 的健康信息，并把任何 index 或 data 请求扇出到其他 peer，以覆盖集群中的所有 shard。

每个 Metrictank 实例会被分配一个或多个 partition ID（32 位整数）。每个指标也会被分配一个 partition ID。所有具有某个 partition ID 的数据都会被发送到具有相同 partition ID 的 Metrictank 实例上。把数据按 partition 切开，可以把读和写的负载分摊到多个实例上。此外，多个 Metrictank 实例可以被分配相同的 partition，这让 Metrictank 能容忍实例故障，也能更快地服务单个 partition 内数据的读查询。

## 数据分布：成功的判据

partition 分配通过对指标元数据做哈希来完成。

一个好的哈希函数满足以下几条：

1. 分布性能：指标必须尽可能均匀地分布在各个 partition 上，这样才能把 CPU 和内存负载均匀摊到各台机器。
2. 计算性能。因为我们得为**每一条**进来的数据计算 partition ID，它不能太贵。
3. 在 Go 中存在健壮、有人维护的实现。

过去我们直接使用 Sarama 内置的 partitioner：用 Fnv-1a（32 位）哈希一个 `[]byte` key，再对结果按 partition 数量取模。当我们不得不重构分区逻辑时，正好是研究一下能不能做得更好的时机。

尤其是，我们知道 [Booking.com 的 Graphite 团队在采用 jump hash 后报告了不错的结果](/blog/2019/03/21/how-booking.com-handles-millions-of-metrics-per-second-with-graphite/?pg=metrictank-data-distribution-the-quest-for-the-best-hashing-method&plcmt=in-text)，所以想看看我们会不会有类似的体验。而由于 jumphash 要求 uint64 输入（而不是任意 byte slice），我们很好奇：把输入预处理成 uint64 喂给 go-jump，最好的函数是哪一个。

### 分区函数

概念上，分区函数可以看作接收一个 byte slice 输入、返回一个 32 位整数（partitionID）。不过为了性能，[Go 里的哈希函数](https://golang.org/pkg/hash/#Hash) 暴露了 `io.Writer` 接口，这样你可以多次直接往里写（可以写多个字段，它们都会影响最终哈希），而不产生额外的分配开销。

用户可以选择指标的哪些属性决定它被分配到哪个 partition ID。Metrictank 支持三种可能的输入：

| **分区输入** | **类型** |
| --- | --- |
| Organization ID | 无符号 32 位整数（按小端内存序参与哈希） |
| Metric name | string |
| Metric name 加排序后的 tag 列表 | string + slice of strings |

## 分区函数对比

如前所述，我们对 John Lamping 和 Eric Veach 在 2014 年描述的 [jump hash 函数](http://arxiv.org/abs/1406.2294) 有特别的兴趣。Jump 需要的是 uint64 输入，不是 byte slice。为了把数据揉成 uint64，我们尝试在这些哈希函数后面接 jump：

- [Fowler–Noll–Vo（FNV）哈希](https://en.wikipedia.org/wiki/Fowler%E2%80%93Noll%E2%80%93Vo_hash_function)，1991 年由 Glenn Fowler、Landon Curt Noll 和 Kiem-Phong Vo 提出。
- [SipHash](http://131002.net/siphash/)，2012 年由 Jean-Philippe Aumasson 和 Daniel J. Bernstein 提出。
- [xxHash](http://cyan4973.github.io/xxHash/)，2014 年由 Yann Collet 提出。
- [MetroHash](https://github.com/jandrewrogers/MetroHash)，2015 年由 J. Andrew Rogers 提出。
- “sum” 函数。出于好玩，我们自己实现了一个预处理器：按每 8 字节一组遍历 byte slice，把 8 字节累加进 uint64。我们很好奇这种极简做法对上真正的哈希函数会是什么结果。注意它在内存分配方面并不是最优实现。

我们测试并对比了 6 种分区函数，每种都统计了：

- 计算 1 个 partition ID 所花的时间（至少 5,000,000 次迭代取平均）。
- 计算 1 个 partition 的内存分配量。

| **分区函数** | **算法** | **耗时** | **内存分配** |
| --- | --- | --- | --- |
| FNV-1a + modulo | 32 位 FNV-1a 对 partition 数量取模（我们基于 Sarama 的基线） | 205 ns | 0 bytes |
| FNV-1a + jump | 64 位 FNV-1a 接 jump hash，映射到 partition 数量 | 286 ns | 0 bytes |
| sum + jump | 把所有 8 字节切片求和后接 jump hash，映射到 partition 数量 | 271ns | 210 bytes |
| MetroHash + jump | 64 位 MetroHash 接 jump hash，映射到 partition 数量 | 101 ns | 0 bytes |
| SipHash-2-4 + jump | 64 位 SipHash-2-4 接 jump hash，映射到 partition 数量 | 145 ns | 0 bytes |
| xxHash + jump | 64 位 xxHash 接 jump hash，映射到 partition 数量 | 99 ns | 0 bytes |

有趣的是：jump hash 快得离谱。快到我们只能用大约一百个输入才能正经 benchmark 它。

一旦把输入指标数量加大（全部提前分配并初始化好，放在数组里随时可用），benchmark 就会因为 CPU cache miss 明显变慢。这就很清楚地说明，go-jump 本身永远不会成为担心对象。

随后我们在 3 个生产数据集上测试了这些函数，规模从 50 万到几百万条不等，分别用 32 和 128 个 partition 测试，每次都计算：

- 每个 partition 中指标数量的[变异系数](https://en.wikipedia.org/wiki/Coefficient_of_variation)（coefficient of variation）——即标准差与均值之比（一个极好的离散程度度量）。
- 各 partition 中指标数量最小值与最大值之间的百分比差异。

对这两个指标来说，值越低表示数据在 partition 之间分得越均匀。

我们只画了 128 个 partition 的结果，因为 32 个 partition 时结果非常相似。（原文此处有一张分布对比图，链接在抓取时已损坏，故未保留。）

所有函数的表现都相当接近；不过 `sum + jump` 和 `FNV-1a + jump` 在 CPU 上贵得多。

当数据量增大时，`xxHash + jump` 在两个指标上都很有竞争力，而且比其他所有函数的 CPU 开销都低。

> 💡 **译注**：jump hash 的价值在于「加 partition 时几乎不用搬数据」——它不需要像一致性哈希那样维护环或虚拟节点表，只靠 `n` 和 key 就能直接算出下标，时间复杂度 O(log n)、零内存，而且扩容时平均只有约 1/n 的 key 会换位置。代价是它只接受 uint64，所以必须先用一个真正的哈希函数把 `orgID`、metric name、tags 压成 64 位；这也是文中比较的其实是「哪个哈希函数当预处理器」而不是「哪个分配算法」的原因。反过来，FNV-1a + 取模这种经典做法在 partition 数量变化时会让几乎所有 key 重新洗牌。

{{< figure src="/images/posts/grafana/321-metrictank-data-distribution-the-quest-for-the-best-hashing-method/01-partition.svg" caption="Metrictank 的分区链路：指标元数据先被哈希压成 uint64，再由 jump hash 映射到 partition ID，同 ID 的实例收下这条指标。" >}}

## 结论

直到 2019 年 8 月，Metrictank 都只用 Sarama 的 hasher（`FNV-1a + modulo`）。根据实验结果，我们加入了 `xxHash + jump`，并把它设为所有启用 tags 支持的 Metrictank 的默认值，从而在大集群上获得更好的数据分布。

如前所述，jump hash 快得离谱。再配上同样高度优化的 xxHash，单核每秒可以哈希 1000 万个指标——如果不是还有其他活要干（数据的编码/解码、发布到 Kafka 等）的话。如果哈希哪天真的成了瓶颈，我们会非常高兴，因为那意味着我们把代码的其余部分优化到了极致。

实现自己的分区器之后，我们还能做另一个改进：Kafka 消息里不再发布 key。我们之前只是用 key 来生成 partition。这又带来了一次带宽和磁盘占用上的可观下降。

---

## 总结

- **选哈希函数先看两件事：单次开销和分布均匀度**。Metrictank 的结论是 `xxHash + jump` 在这两项上同时占优，而 `sum + jump` 虽然分布不差却带 210 bytes 分配、CPU 更贵。
- **jump hash 适合「分区数会变」的场景**：无状态、零内存、扩容只动约 1/n 的 key；但它只吃 uint64，所以前面必须挂一个真正的哈希函数，两者要一起评估。
- **别用 benchmark 骗自己**：jump 本身快到只能用约一百个输入来测，输入一多瓶颈就变成 CPU cache miss——真实环境里被压垮的往往是访存而不是算术。
- **默认值变更要注意兼容性**：分区器换了意味着同一批指标可能落到别的实例，升级前要确认历史数据的读取路径是否仍然可达（Metrictank 的读请求会扇出到全集群，这层代理让换分区器不至于影响已落盘数据的查询）。
- **顺手收益常来自「重新想清楚需求」**：既然 partition 已经由分区器算出，Kafka 消息里的 key 就纯属冗余，删掉即省带宽与磁盘。
