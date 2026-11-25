# 在 Cortex 中对 HA Prometheus 的样本去重

> 原文标题：Deduping HA Prometheus Samples in Cortex
> 原文链接：https://grafana.com/blog/deduping-ha-prometheus-samples-in-cortex/
> 发布日期：2019-10-04

---

## 核心要点

- HA Prometheus 的标准做法是多个实例抓同一批 target，但此前 Cortex 会把这些重复样本全部存下来——除非用户自己加一个每实例唯一的标签，代价是存储翻倍。
- Cortex 的解法是要求客户端给每个 HA 实例配两个保留标签 `prom_ha_cluster` 和 `prom_ha_instance`；同一 cluster 同一时刻只有一个副本被「选举」（elected）为写入者。
- 判定全部发生在 distributor：本地缓存里有这个 cluster 且副本匹配、update timeout 未到，就直接接受；副本不匹配但 failover timeout 未过，**仍然返回 HTTP 202**，让非当前副本的 remote write 不报错、不刷日志。
- 选举状态存在分布式 KV store（如 Consul）里，用 Compare and Swap + ModifyIndex 做原子更新——因为多个 distributor 会并发写入同一个 key。
- 设计目标是尽量少写 KV store：只在选举变化或 update timeout 到期时才做 CAS，因为带 consensus 的分布式 KV 写入是昂贵的。
- 接受样本时会剥掉 `prom_ha_instance` 标签，`prom_ha_cluster` 保留，因此在 Cortex 内部每个 HA 集群只对应 1:1 的一条 series，而不是每副本一条。

## 导读

这篇讲的是「多副本抓同样目标，怎么在服务端只存一份」——一个看起来简单、实际上全是并发边界情况的问题。它会先说明不加处理会发生什么（存储翻倍，或者只让一个副本 remote_write、该副本挂掉就出现空洞），再逐层拆开 Cortex distributor 里的去重判定：先查本地缓存，再看副本标签是否匹配，再看两个超时（failover timeout 与 update timeout），每一步都对应一种真实故障形态。读完你能理解为什么这里必须用 CAS 而不能直接写 KV、为什么非当选副本还要返回 202、以及为什么最终选择在存储前剥掉副本标签。文末给出的 Consul 例子把 ModifyIndex 的故事讲得很具体，适合作为分布式锁/选主的入门读物。

---

在生产环境运行 [Prometheus](https://prometheus.io/docs/visualization/grafana/) 的最佳实践之一，是采用高可用部署：多个 Prometheus 实例都去抓同一批 target。这意味着多个实例都持有你的全部指标数据，所以其中一个挂了，数据在另一个上仍然可用。理想情况下，每个实例应该跑在独立的机器上。

直到不久前，[Cortex](https://github.com/cortexproject/cortex) 还无法接受来自 HA [Prometheus](/oss/prometheus/?pg=deduping-ha-prometheus-samples-in-cortex&plcmt=in-text) 部署的样本，除非用户额外加一个每个 Prometheus 取值都不同的标签。可惜这样做会导致重复指标被存下来。一种常见做法是只给一个 Prometheus 副本配置 remote write；如果这个副本挂了，最好的情况也只是它在重启期间指标出现一段空洞。现在，Cortex 可以无缝接收来自多个 Prometheus 副本的样本，并实时把它们去重成每个 HA 部署一条 series。

## 解决方案

我们想要一个方案：让多个抓同样 job 的 Prometheus 都能写入同一个 Cortex 实例，客户端看不到任何错误，同时每个时间序列只存一份，这样成本不会翻倍。

为此，我们依靠客户端的配置——给每个 HA 实例配唯一的外部标签（external labels）——在存储之前完成去重。保留标签（reserved labels），例如 `prom_ha_cluster` 和 `prom_ha_instance`，用来区分不同副本，并保证在任意时刻，一个 Prometheus HA 集群里只有一个副本的样本会被存下来。这些标签可以按 Cortex tenant（租户）分别配置。

### 它是怎么工作的

HA 样本的处理发生在 [distributor 里](https://github.com/cortexproject/cortex/blob/master/docs/architecture.md)。首先，我们检查进来的样本是否同时包含前面提到的两个标签。如果没有，默认接受。如果两个标签都在，我们就查 distributor 的本地缓存，看它当前正在接受哪些副本的样本，以此决定这个样本怎么处理。内部把这些副本称作被「选举」（elected）出来的副本。对于一个给定的 cluster/replica，每次成功写 KV store 时，我们都会记下「选举该副本」的时间戳。

Cortex 的官方架构图把写入链路画得很清楚：Prometheus 的 remote write 先到 Gateway，再进 Distributor，Distributor 负责去重判定后把样本交给 Ingester，选举状态则存在 Consul 里。

![Cortex 架构：写路径（红）从 Remote Write API 经 Gateway 进入 Distributor，再由 Ingester 落盘；Consul 是各组件共享状态的后端](https://a-us.storyblok.com/f/1022730/b605d57c2d/cortex_architecture.png)

下面这张图把去重判定在链路中的位置单独拎出来：

{{< figure src="/images/posts/grafana/270-deduping-ha-prometheus-samples-in-cortex/01-flow.svg" caption="重复样本在 distributor 就被拦下：只有被选举的副本能穿过这一步，KV store 只保存 cluster→replica 的映射与选举时间戳，ingester 拿到的已经是剥掉副本标签的单份数据。" >}}

对于一个同时带两个标签的样本，是否接受它的判定如下：

**本地缓存里有没有这个 cluster 标签对应的条目？**

- *如果没有，就对 cluster/replica 数据向 KV store 执行一次 compare and swap（CAS）。*

**如果有条目，replica 标签是否匹配？**

- *如果不匹配，就要看超时。*

  - 如果 failover timeout 已经过去，我们就通过 CAS 把这个新 replica 写进 KV store，并开始接受来自它的样本；否则不接受这个样本。
- *如果匹配，就看 update timeout。*

  - 如果 update timeout 还没到，直接接受这个样本。
  - 如果 update timeout 已经过去，我们应该执行一次 CAS，并用它的结果来决定是否接受样本。此时可能有另一个 distributor 已经写过 KV store，所以我们不希望把本 distributor 的时间戳当作更新后的选举时间写下去。

注意，在副本标签不匹配、但 failover timeout 还没过去的情况下，我们仍然通过 HTTP 202 返回成功状态码。这样，在各自 HA 部署里不是当前被选举副本的那些 Prometheus，就不会因为所有 remote write 调用都收到错误，从而把日志刷满错误信息。对每个副本自己来说，它的 remote write 调用都是成功的。

这段 HA 跟踪代码的设计目标是尽量减少对 KV store 的写入。前提假设是：KV store 是某种带 consensus 的分布式 KV store，因此写入可能很昂贵。

去重实现用到了一种叫[比较并交换](https://en.wikipedia.org/wiki/Compare-and-swap)（Compare and Swap）的操作。像 [Consul](https://www.consul.io/) 这样的分布式 KV store 通过 [consensus](https://en.wikipedia.org/wiki/Consensus_(computer_science)) 提供这项能力。

对不熟悉 Compare and Swap 的人解释一下：它本质上是一种保证 KV store 中某个 key 原子更新的方式。Cortex 的去重代码需要它，因为可能同时有多个来自 Distributor 的写操作。在 Cortex 的 HA 跟踪里，内部的 CAS 操作会先取得该 key 的当前值。做这一步时，我们不只拿到了 replica 的值，还拿到了这个值对应的修订号（revision number）。接着我们根据 KV store 里的值决定要不要真的发起 CAS 调用；如果要发起，就把那个修订号一并传过去。

最后，当存储来自 HA 副本、带这些 cluster/replica 标签的样本时，一旦决定接受，我们会在存储前剥掉副本标签。这意味着在 Cortex 内部，你当前的 series 只有 1:1 的映射，而不是每个副本一条 series。cluster 标签会保留。

> 💡 **译注**：为什么这里非要 CAS，而不是「读一下再写」？因为同一时刻可能有多个 distributor 在为同一个 `cluster` key 做选举判定，两次读到的都是「replica2 当选」，然后两个都写「replica1 当选」——结果虽然都一样，但选举时间戳会被后写者覆盖，甚至出现「A 认为选举时间已刷新、B 认为没有」的分歧。CAS 把「读到的旧值」一起提交做条件校验，只有旧值没变才落写，这就把「判定 + 写入」合成了一个原子步。另外要留意 202 那个设计：它不是「假装成功」，而是明确告诉客户端「我已收下、但不是由你负责存储」——remote write 的错误码语义在这里被用来控制副本的日志噪音。

### 用 Consul 做去重

Consul 是 [Cortex](https://github.com/cortexproject/cortex/tree/master/pkg/ring/kv) 可以使用的后端 KV store 之一。

在 Consul 里，一个叫 ModifyIndex 的值被用来支撑 CAS 操作。HTTP GET 调用除了返回你查询的 key/value，还会返回 ModifyIndex。只要从上次读取该 key 之后 ModifyIndex 没有变化，客户端就被允许更新 KV store 中的值。

假设在某个 distributor 上，我们读了 key `cluster`，拿回的值是 `replica2`，ModifyIndex 是 10。接着我们按前面说的检查超时（这段逻辑实际上都交给了一个接受回调的内部 CAS 函数）。如果我们判定要写入 Cortex——假定 failover timeout 已经过去——就向 KV store 发起一次 CAS 调用，把上一次读取调用得到的 ModifyIndex 10 传进去，并给出 cluster1 的新 replica，也就是 `replica1`。

如果 ModifyIndex 没有变化，KV store 会接受这次写入。如果在此期间另一个 distributor 也做出了同样的决定——开始从 `replica2` 切到 `replica1`——而它的 CAS 操作先于我们完成，那 ModifyIndex 就已经变了，可能现在是 11 而不是 10。从我们正在观察的这个 distributor 看，这次写入会被拒绝。之后我们会把新的被选举副本存到本地。

## 接下来

有了这些改动，Cortex 用户只要做很小的配置调整，就能让 HA Prometheus 部署里的每个副本都写入，而 Cortex 不必存双份数据。未来我们还计划对去重代码与 KV store 之间的交互做小幅调整，以进一步减少写入。

## 总结

- 去重是客户端的责任配合服务端的判定：客户端必须给每个 HA 实例配上 `prom_ha_cluster` + `prom_ha_instance`，服务端才有依据选主；没有这两个标签的样本一律直接接受，不参与去重。
- 两个超时是这套机制的全部容错边界：failover timeout 决定「多久没动静才允许换副本」，update timeout 决定「多久刷新一次选举时间戳」。两者设得太短会频繁翻主，太长会在副本真挂时留下更长的空洞。
- 非当选副本收到 HTTP 202 而不是错误码，这是刻意为之——否则每个 HA 集群里有一半实例的日志会常年被写入错误淹没，真实的故障信号反而被埋掉。
- 不要在热路径上随便写 KV store。带 consensus 的 KV 写入是要在多数派之间达成一致的，这里的一切设计（本地缓存、只在选举变化或超时到期时才 CAS）都是为了把写入次数压下来。
- 选主状态是「最终一致 + 原子更新」的组合：CAS 保证同一时刻只有一个 distributor 能成功改写选举结果，被拒绝的一方只需本地更新缓存，不需要重试循环。
