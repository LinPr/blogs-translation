# 我们如何用 gossip 提升 Cortex 与 Loki 的可用性

> 原文标题：How we’re using gossip to improve Cortex and Loki availability
> 原文链接：https://grafana.com/blog/how-were-using-gossip-to-improve-cortex-and-loki-availability/
> 发布日期：2020-03-26

---

## 核心要点

- Cortex 与 Loki 的 hash ring 原本整体存放在 Consul/etcd 的单个 key 下，每次心跳更新都要「读整份 ring + CAS 写回」，ingester 越多 CAS 冲突越频繁，失败后还得重读重写。
- 用 30 个 ingester（每 10 秒一次心跳，合计 3 次更新/秒）加上 20 个 distributor 和 20 个 querier（共 40 个 watcher）估算，KV store 每秒要外推 120 次更新。
- 换成基于 memberlist 的 gossip 后只传播增量（通常就是心跳时间戳变化的 entry），单条消息大小不随 ingester 数量增长，也不再需要运维一个独立 KV store。
- ingester 的更新变成纯内存操作、不再有即时网络往返，因此可以更频繁地刷新心跳，而 gossip 自身的推送频率固定，过期更新直接丢弃。
- 代价是每个节点看到的 ring 视图短暂不一致，但 watcher 只在心跳时间戳超过 1 分钟未更新时才判 unhealthy，留给 gossip 的扩散窗口足够。
- Cortex 0.7 以及 Loki 在 1.4 之后的版本改善了 single-binary 模式下使用 gossip 的能力。

## 导读

这篇文章回答的是「Cortex 和 Loki 用 hash ring 做分片，为什么把 ring 放在 Consul/etcd 里会随集群变大而变贵，gossip 又是怎么替掉它的」。作者先算清 KV store 的账：写侧有 CAS 冲突重试，读侧有「watcher 数 × 心跳频率」的放大量，而且每次操作都要搬整份 ring。接着讲 gossip 的传播模型，以及他们在 memberlist 之上实现的一个 KV store——只交换增量、合并时按心跳时间取新。读完你会理解 gossip 版本的 ring 为什么能省掉外部依赖、代价为什么可以接受，以及 `/ring` 页面偶尔显示不一致到底是不是 bug。

---

你[听说](https://grafana.com/blog/2020/01/16/how-cortex-is-evolving-to-ingest-1-trillion-samples-a-day/?pg=how-were-using-gossip-to-improve-cortex-and-loki-availability&plcmt=in-text#the-need-for-hashrings)过在 [Loki](https://grafana.com/oss/loki/?pg=how-were-using-gossip-to-improve-cortex-and-loki-availability&plcmt=in-text) 和 Cortex 里[用](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/?pg=how-were-using-gossip-to-improve-cortex-and-loki-availability&plcmt=in-text#architecture)[hash ring](https://cortexmetrics.io/docs/architecture/#hashing) 吗？

简短版本是这样的：在 Cortex 和 Loki 中，ring 是一个由 token 切分成若干段的空间。每一段属于单个「ingester」（Cortex 和 Loki 中接收数据的组件），用来把 series/logs 分片到多个 ingester 上。除了 token，每个 ingester 还有一条记录，包含它的 ID、地址，以及周期性更新的最新心跳时间戳。这让其他组件（distributor 和 querier）能够发现哪些 ingester 可用、还活着。

在 Cortex 和 Loki 里，我们把 ring 存放在 Consul 或 etcd 这类 key-value store 中。KV store 就是一个简单的字典，每个 value 存在某个 key 下面。ring 被存成单个 value，通常放在名为「ring」的 key 下——可能带点前缀。distributor 和 querier 会 watch 这个 key 的变更，并把最新的值留在内存里以便快速访问。

这套方案运行得很好……直到它开始崩。这篇文章里，我们会讨论观察到的一些问题，以及我们如何尝试用 gossip 解决它们。

## 一些常见问题

一个问题与更新有关。每次更新都要对 KV store 做两次操作：一次把 ring 读进内存，一次用 Compare-and-Set（也叫 Compare-and-Swap，CAS）把更新后的值写回去。CAS 只在值自读取以来未被改动时才写入。如果多个 ingester 同时更新 ring，只有一个会成功，其他 ingester 需要重试这次更新。这意味着又一轮读取、内存中更新、CAS。随着 ingester 数量增长，CAS 失败率也随之上升，于是 ingester 侧和 KV store 侧都浪费了大量工作。

另一个问题出在 watch ring 变更的组件上。假设我们有 30 个 ingester，每个每 10 秒写一次心跳。那总共就是每秒 3 次更新。再假设我们有 20 个 distributor 和 20 个 querier，各自在 watch ring。也就是 40 个 watcher，每秒收到 3 次更新 = KV store 每秒必须往外发 120 次更新。这个问题可以通过给 watcher 加限流来缓解——我们最近在 Consul 客户端里就这么做了，它帮助 [Consul 少用了 CPU 和带宽](https://grafana.com/blog/2020/02/11/how-were-abusing-hashicorps-consul-at-grafana-labs/?pg=how-were-using-gossip-to-improve-cortex-and-loki-availability&plcmt=in-text#fixing-our-use-of-the-api)。

还有两个问题值得一提……由于 ring 目前是作为单个 value 存储的，每次读取或 CAS 操作都需要传输整份 ring。最后，独立的 KV store 本身就是又一个需要运维的依赖和组件。

> 💡 **译注**：CAS 的代价不在「写」这一下，而在竞争：所有 ingester 都在改同一个 value，谁先写成功其他人全部作废重来，重试又要再读一次整份 ring。所以这个方案的复杂度是「O(ingester 数) 的写竞争 × O(ring 大小) 的传输」，集群越大越糟。理解了这一点，就能理解 gossip 版本为什么强调「只传增量」和「写只发生在内存」——它把这两个乘数同时拆掉了。

## 能不能做得更好？

Consul 或 etcd 之外的一种替代方案，是用 gossip 在节点之间传播 ring 这个数据结构。gossip 算法是一种在一组节点之间分发信息的通用算法。

下图里有 25 个节点。中间的节点有一些信息，想分发给其他所有节点。在 gossip 中，每个节点跑一个简单循环：每轮迭代中，节点随机挑 3 个其他节点，把信息发给它们。

第一轮结束后，信息存在于 4 个节点上：中间那个原始节点，加上三个新节点（图中标为红色）。

现在所有节点重复同样的动作：随机挑 3 个其他节点，把信息发过去。某些节点可能从多个来源收到信息，也可能被选中的节点已经有了这份信息。这没关系。

下一轮，更多节点拿到信息，并开始往外发。再经过几轮，所有节点都会拥有它。把一条信息铺满全网所需的轮数，取决于节点总数，以及每轮随机选择多少个节点（在我们的例子里是 3 个）。

![gossip 的扩散节奏：每个节点每轮随机推给 3 个目标，覆盖范围逐轮指数式扩大，直到全集群收敛。](/images/posts/grafana/376-how-were-using-gossip-to-improve-cortex-and-loki-availability/01-gossip-rounds.svg)

如我们所见，[gossip 算法](https://en.wikipedia.org/wiki/Gossip_protocol)（有时也叫 gossip 或 epidemic protocol）具备这些特征：

- 与其他节点之间有周期性的通信。
- 交换的信息大小是有界的。
- 不要求可靠的通信（失败没关系，只是会拖慢扩散）。
- 随机选择目标节点很重要。
- 不需要存在某个中心服务器。

这个算法要求节点彼此知晓；不过节点也可以通过 gossip 了解到其他节点，这一点我们后面会看到。

为了在 Cortex 里使用，我们选择了 [Memberlist 库](https://github.com/hashicorp/memberlist)作为共享 ring 的 gossip 实现。在 memberlist 中，节点之间共享的信息实际上就是集群里的节点列表。节点并不交换完整列表，而是彼此交换「JOIN」和「LEAVE」消息。Memberlist 还会发送「PING」消息来发现故障节点，并有加快状态同步、让信息传播更快的特性。

对我们的用法来说，重要的是能通过它底层的 gossip 实现发送自定义消息。

既然有了一个做 gossip 的库，我们能拿它做什么？造一个 KV store！为什么？很简单，因为 KV store 已经是我们存 ring 所用的抽象，沿用同一个抽象可以让我们在不同实现之间轻松切换。

## 基于 memberlist 的 KV store

作为一个典型的 KV store，我们的实现会把字符串 key 映射到二进制 blob（value）。交换的状态信息就是被修改过的键值对。就 ring 而言，我们只交换 ring 中被修改的那一部分，通常就是时间戳有更新的那些 entry。KV store 一开始是空的，ingester 可以把自己的 entry 写进 ring。当另一个节点收到这次更新时，该节点需要把收到的更新合并进它内存里已有的状态。

合并两个 ring 在概念上非常简单：对于互不冲突的更新（不同 ingester 的 entry），直接放在一起即可。

如果存在冲突的 entry（图中是「Ingester-1」），则心跳更新的那条胜出。心跳在 ingester 上生成并从那里向外传播，所以更新的心跳代表更新的信息。

合并操作在该节点已有的状态与通过 gossip 收到的状态（更新）之间调用。如果合并操作确实更新了 ring，这次更新随后会通过 gossip 发给其他成员。只发更新（增量）让节点之间交换的消息保持很小。合并操作必须是[幂等、可交换且可结合的](https://en.wikipedia.org/wiki/Conflict-free_replicated_data_type#State-based_CRDTs)。

以上是 Cortex 和 Loki 中 KV store 与 ring 合并工作方式的高层概览。为了简明起见，很多细节没有展开，例如冲突 token 的处理、从 ring 中移除 entry 用的 tombstone，以及 KV store 与实际数据类型之间的解耦。

## 这么做我们得到了什么？

在生产集群里，我们用 Consul 存 ring；它运行得很好，但也造成过一些问题。改用 gossip 后，我们可以去掉 Consul 这个依赖。

ingester 的更新（也就是 CAS 操作）现在非常便宜，因为它们只发生在内存里，没有即时的网络通信。因此 ingester 可以更频繁地更新时间戳，而更高的频率不会带来问题：它不会产生*更多*的 gossip 消息，因为 gossip 以自己的频率进行，独立于更新频率。如果旧更新还在 gossip 队列里，直接丢弃即可。

watch ring 变更（distributor 和 querier 做的事）现在也不需要额外开销。带更新的消息一直在被接收，如果它们引起 ring 变化，watcher 就会收到通知。我们可能仍然想给 watch 加限流，因为 watcher 要消耗 CPU 把 KV store 中存储的 ring 转换成自己需要的表示。

gossip 的更新消息很小，因为它们只包含 ring 的一小部分，而且大小稳定：单条更新的大小不随 ingester 数量增长。这一点与 Consul/etcd 相反，因为后者上的所有操作都要传输整份 ring。

![两种 ring 存法的取舍：集中式 KV 保证强一致但每次操作搬整份 ring，gossip 只传增量、省掉外部依赖，代价是节点视图短暂分叉。](/images/posts/grafana/376-how-were-using-gossip-to-improve-cortex-and-loki-availability/02-kv-vs-gossip.svg)

不过也不是一切都好。通过 gossip 传播信息意味着每个节点看到的 ring 视图略有不同。如果没有任何更新，它们最终会收敛到同一状态，但 ingester 一直在更新 ring，所以这种向单一状态的收敛永远不会发生。不过这不算大问题。ingester 跑起来之后只更新心跳时间戳，而 watcher 只有在时间戳超过 1 分钟未更新时才把它们当作「不健康」。这个时间通常足够更新通过 gossip 扩散开。

Cortex 和 Loki 的 distributor 有 `/ring` 页面，运维可以在那里查看 ring。刷新这个页面可能每次都命中不同的 distributor，从而显示略有差异的 ring 视图。在原文的连续三次刷新截图里，最后一次刷新显示了一个更旧的 Ingester-3 时间戳。如果提供该页面的 distributor 还没收到那次更新，就会出现这种情况。

## 结论

Cortex 和 Loki 支持用 gossip 存 ring 已经有一段时间了。最近的版本（Cortex 0.7，以及 Loki 即将发布的 1.4 *之后*的版本）做了一些改进，使得在 single-binary 模式下也能使用 gossip。请试试 [Cortex 里的 gossip](https://cortexmetrics.io/docs/getting-started/getting-started-with-gossiped-ring/) 和 Loki 里的 gossip，并告诉我们效果如何。

## 了解更多关于 Cortex

如果你想进一步了解 Cortex，欢迎报名我们 3 月 31 日太平洋时间上午 9:30 的网络研讨会。届时会预览即将发布的 Cortex 1.0 的新特性、做一次演示，并与 Cortex maintainer Tom Wilkie 和 Goutham Veeramachaneni 一起做 Q&A。

[报名参加 Cortex 网络研讨会](https://grafana.zoom.us/webinar/register/8115846307436/WN_OdWpJtagRuSj4doCUeu-kQ)

---

## 总结

- **瓶颈是「整份 ring × 更新频率 × watcher 数」**：把 ring 存成单个 value，读、写、watch 三个方向都在放大同一份开销；gossip 用增量把这几个乘数拆开。
- **gossip 换来的是「最终一致 + 更低的运维负担」**：它放弃强一致，让每个节点持有略微不同的 ring 视图，但心跳超时窗口（这里是 1 分钟）比扩散时延大得多，所以判定结果仍然正确。
- **合并语义不能随手写**：ring 是 CRDT 式的状态合并，必须保证幂等、可交换、可结合，否则同一个更新以不同顺序到达不同节点会得到不同的 ring——这类 bug 只在网络乱序时出现，极难复现。
- **更新频率和传播频率解耦是关键收益**：ingester 想多勤刷心跳都行，gossip 该多久推一次还是多久推一次，旧更新丢掉即可；在 Consul 版本里这两件事是绑死的。
- **迁移有版本门槛**：Cortex 0.7 之前、以及 Loki 1.4 之前的版本在 single-binary 模式下用不了 gossip，混跑新旧节点前先确认版本。
- 一句话：gossip 把 ring 从「一个要小心运维的共享数据库」变成了「各节点内存里各自维护、靠闲聊收敛的副本」。
