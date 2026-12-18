# 我们如何在 Grafana Labs（滥）用 Hashicorp 的 Consul

> 原文标题：How We’re (Ab)using Hashicorp’s Consul at Grafana Labs
> 原文链接：https://grafana.com/blog/how-were-abusing-hashicorps-consul-at-grafana-labs/
> 发布日期：2020-02-12

---

## 核心要点

- Cortex 只把 Consul 当一块共享内存用：整个集群只有**一个 key**——ring，里面是 ingester 列表、各自持有的 token 和最后更新时间戳。
- 扩容到 50 个 ingester 后 CAS 写入开始互相打架，ring 涨到 1–2 MB，而 Consul 默认保留 1024 个版本，BoltDB 的「删除」其实只是写零，一次 compaction 要落盘 2 GB 零字节。
- 两个改法把写入压了下去：把版本压缩阈值从 1024 改成 128，以及把 Consul 的数据目录挂到内存盘（RAM disk）。
- 单节点 Consul 就够用：ring 数据可以丢，ingester 每 5 秒的心跳会顺带把全部 token 写回来，Consul 停机 30 秒以内完全无感，重启不到一秒。
- 真正的瓶颈最后落在 blocking API：30 个 ingester + 60 个 watcher 会把 2 次/秒的更新放大成 120 次通知/秒，给每个 watcher 限流到 1 次/秒才压住。
- 长期方案是用 gossip 协议替代 Consul，让 Cortex 彻底去掉这个外部依赖。

## 导读

这篇讲的是一个很具体的问题：当 Cortex 的 ring 从 20 个 ingester 长到 50 个，为什么一个「只存一个 key」的 KV 存储会撑不住，以及 Grafana Labs 是怎么靠在三个地方突破常规用法把它救回来的。结论不是「Consul 不行」，而是 Consul 的一致性和可靠性对 ring 这种可以重建的数据来说都是过度消费——于是他们把一个高可用集群换成了单节点内存盘，把版本历史砍到 1/8，再给 watch 加上限流。读完你能理解 ring 的心跳与 CAS 机制、BoltDB 删除语义带来的隐藏放大效应，以及为什么「数据可重建」是这套取舍成立的前提。

---

Hashicorp 的 [Consul](https://www.consul.io/intro/index.html) 是一个分布式、高可用的系统，提供服务网格方案，包含服务发现、配置和分段隔离能力。

Cortex 用 Consul 的 KV 存储来共享「把数据分发到各组件」所需的信息。在 Grafana Labs，往 Consul 写数据一直是好用的，但随着我们扩大运维规模，问题开始冒出来。于是我们想出了一套绕路方案，说得好听是「使用」，说得直白就是「滥用」这个服务，好让它在更大规模上更高效地为我们工作。

## Consul 与 Cortex

Consul 是一个一致性 KV 存储，底层用 raft。这意味着你可以跑一个 Consul 集群，并确信集群里所有节点在被查询时返回相同的数据。在 Cortex 里，我们只用一个 key：[Cortex 的 ring 结构](https://grafana.com/blog/2020/01/16/how-cortex-is-evolving-to-ingest-1-trillion-samples-a-day/)，里面是 ingester 列表（它们的名字、持有的 token 列表，以及最后一次更新的时间戳）。distributor 往 ingester 发数据时，就是靠这个 ring 知道该发给谁。说起来，我们其实并不需要高一致、高可用的存储来做这件事——Cortex 最初的设计文档里甚至提过直接用 gossip 协议来共享 ring。

ingester 加入集群时会随机生成自己的 token，然后通过把 token 写进 ring 来创建条目。distributor 通过 API 收到数据时，会查 ring 看这个 token 区间归哪个 ingester，然后把数据发过去。

写 Consul 时，ingester 用的是 Compare-and-Swap（CAS）操作：先把 ring 的最新版本拉下来，在内存里更新，再写回存储。但这只有在「更新过程中 ring 没被别人改过」时才成立。ingester 知道自己拿到的是哪个版本的 ring，所以写回 Consul 时可以带上原始版本号；Consul 会检查这个版本号是否仍是最新的，只有在是的情况下才真正更新 ring。

[hash ring 用来分发数据](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/)。querier 处理查询时，会依据 ring 里的数据去 ingester 拉最新的数据。

基本上，distributor 和 querier 一直在盯着 ring 的变化，而 ingester 负责更新 ring。

## 扩容初期遇到的问题

ingester 每 5 秒就用自己的当前时间戳刷新一次它在 ring 里的条目（心跳）。如果 distributor 和 querier 看到某个 ingester 的时间戳超过 30 秒没更新，就认为这个 ingester 不健康（比如它可能已经崩了）。

ring 的读写路径大致是这样：

![Consul KV 里的单个 ring 是三方共用的中枢：ingester 每 5 秒用 CAS 写回 token 与时间戳，distributor 据它决定样本发给谁，querier 据它决定查询向谁要。](/images/posts/grafana/346-how-were-abusing-hashicorps-consul-at-grafana-labs/01-ring-flow.svg)

在 ingester 不超过 20 个、每个每 5 秒更新一次心跳时（也就是总共每秒 4 次更新），一切都很顺利。但扩到 50 个 ingester 时，CAS 开始崩。大量 ingester 同时做更新，很多 CAS 操作会失败，然后 ingester 需要重试，这反过来又加重了 Consul 的负载。而且在这个规模下，ring 的大小能到一到两兆（虽然此后我们优化过）。

Consul 默认为一个 key 保留最多 1,024 个版本。这个数字乍看对 compaction 流程挺合适，但我们发现：因为 Consul 用的是 BoltDB，它实际上并没有删除旧版本，而是把数据写成零——于是对于一个 2 MB 的 key 乘上一千个版本，它突然要写 2 GB 的零。不用多说，这拖慢了整个流程，并导致 ingester 心跳失败。

于是我们想出两个办法：

- 每 128 个版本做一次 compact，而不是 1,024 个。
- 挂一块内存盘，写 RAM 而不是直接写磁盘。

靠这种本质上「滥用」Consul 的方式，我们得以扩大 ingester 数量，而不至于撞上 BoltDB 内置删除机制带来的固有问题。

> 💡 **译注**：这里的放大效应容易被忽略：ring 本身只有 1–2 MB，看起来写 1,024 个版本无非是二十亿字节里的零头；但原文说的「没有真正删除，只是把数据变成零」意味着旧版本占用的空间并没有因为 compaction 而立刻释放，写入量要按「key 大小 × 版本数」这个量级去估。所以对策不是把 key 变小（ring 的语义决定了它就是这么大），而是同时从「版本数」和「写入介质」两头削减——128 个版本把放大系数降到 1/8，内存盘则让这些写不再落到磁盘上。也正因如此，memdisk 只是权宜：它不减少写放大，只是让写放大不消耗磁盘 IOPS。

## 宁要一致性，不要可靠性

既然能跑在更大规模上了，我们开始回头看：到底需要什么级别的保证。Consul 是一个分布式系统，需要三个节点才能工作，因此它有很高的可靠性。但我们需要的是一致性保证。

深入分析之后，我们意识到丢掉可靠性保证是安全的：即便 Consul 的数据意外丢失，ingester 在心跳更新时会连同时间戳一起把全部 token 写回来，把 Consul 需要的数据全部补齐。

所以我们在这里「滥用」了系统：只跑一个 Consul，而不用操心三节点副本和集群。这让 Consul 最多可以停 30 秒而不出问题——毕竟 distributor 本来就要等那么久才能判断出 ring 有不一致。如果你有一个临时的单节点 Consul 集群，你依然能得到一致性和性能，而且不会产生任何中断。真出了问题，它重启后会继续跟上节奏。更进一步，因为根本没有需要恢复的数据，它不到一秒就能起来。

## 修正我们对 API 的用法

distributor 和 querier 会要求 Consul 在 ring 每次变化时通知它们：发一个请求给 Consul 然后等通知，通知到了就再发一个请求等着下一个通知，如此保持持续更新。

随着 distributor 和 querier 越来越多，Consul 分发通知的负担越来越重。即便总更新量很低（比如 30 个 ingester 每个每 15 秒更新一次 ring，总共也只有每秒 2 次更新），把每次更新推给所有 distributor 和 querier 依旧是很大的工作量（30 个 distributor 加 30 个 querier，加起来就是每秒 120 条通知）。本质上，这是我们在滥用它的 API，把 Consul 压死了。

Hashicorp 对于[如何使用 Consul 的 blocking API](https://www.consul.io/api/features/blocking.html) 有自己的建议，而 Cortex 正是用它来 watch ring 的。其中一条建议就是给 watch 加限流：让每个 distributor 和 querier 每秒只发一次 API 调用，Consul 才有喘息空间、跑得更有效率。

## 下一步

我们正在把 [gossip 协议](https://en.wikipedia.org/wiki/Gossip_protocol)引入进来，用来在 ingester、distributor 和 querier 之间共享 ring。这将使 Cortex 可以摆脱对 Consul 的依赖，同时保留我们使用所需的那些特性。但在那之前，这三种「滥用」方式已经让我们能以更精简的方式使用 Consul 了。

---

## 总结

- **ring 是可以重建的状态，这决定了所有取舍**：token 归属与心跳时间戳都能由 ingester 自己重新写回，所以 Consul 的高可用在这里是纯浪费，换成单节点 + 内存盘反而更快。
- **BoltDB 的「删除」不等于释放空间**：默认 1,024 个版本配 1–2 MB 的 key，compaction 时要写 GB 级零字节。看到「只存一个 key」就以为写入量很小，是这套系统里最容易踩的坑。
- **CAS 冲突会随 ingester 数量非线性放大**：所有 ingester 抢同一个 key，失败即重试，20 个时的 4 次/秒到 50 个就变成互相踩踏——这也是后来 Cortex 改用 gossip 的根本动机。
- **watch 是有成本的广播**：更新 2 次/秒、watcher 60 个，就是 120 次通知/秒；限流到每人 1 次/秒是官方建议里最容易被忽略的一条。
- **这套方案的上限在于 30 秒容忍窗口**：Consul 停机时间必须短于 distributor 判定 stale 的阈值，一旦超出就会产生误判，扩大停机会把 ring 抖动传导成数据分发错误。
- 一句话：Cortex 的 Consul 用法的全部精髓，是把一个分布式一致性存储当本地缓存来使。
