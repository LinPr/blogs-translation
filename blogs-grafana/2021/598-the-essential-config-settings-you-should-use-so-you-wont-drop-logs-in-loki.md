# 不丢日志：Loki 里必须调优的那些配置项

> 原文标题：The essential config settings you should use so you won’t drop logs in Loki
> 原文链接：https://grafana.com/blog/the-essential-config-settings-you-should-use-so-you-wont-drop-logs-in-loki/
> 发布日期：2021-02-17

---

## 核心要点

- Loki 防丢日志靠两个机制：ingester 里按 `replication_factor`（建议 3）保存多副本，以及 2.2 起提供的 WAL。
- 写入需要 quorum（`replication_factor / 2 + 1`，即 3 副本时要 2 份）确认才返回成功；一般能丢 2 个 ingester 而不丢数据，最坏情况只能丢 1 个。
- `heartbeat_timeout` 建议 `10m`：超时后该 ingester 会被写入跳过，而它同时也是 ring 整体失联后「全集群停止写入」的上限时间。
- chunk 调优建议：`chunk_target_size` 设 1.5MB（`1572864` 字节）、`chunk_encoding` 用 `snappy`（解压更快、查询更快）、`max_chunk_age` 设 `2h`、`chunk_idle_period` 落在 `1h`–`2h`。
- WAL 的核心价值是「先落盘再确认」：ingester 挂掉后重启回放 WAL，把已确认但还没 flush 到对象存储的数据找回来。
- WAL 建议放在独立磁盘上，`replay_memory_ceiling` 取 ingester 内存上限的约 75%（Grafana Labs 自己的部署常在 10GB 左右）。

## 导读

这篇文章回答一个很具体的问题：把 Loki 从单机版推到生产部署之后，怎么保证日志不会悄悄丢掉。答案分两层——副本写入保证「进程挂了不丢」，WAL 保证「进程重启不丢」，两层叠加才敢说日志不会留在半路。读完你会拿到一份可以直接抄进配置文件的参数清单，包括每个值的建议取值和背后的取舍（比如为什么 `heartbeat_timeout` 既不能太短也不能太长）。

---

这篇我们聊的是保障 Loki 写入路径（Loki 摄取日志的地方）可靠性的技巧。更简洁地说：*Loki 如何确保我们不会丢日志*？对试过单机二进制部署、并决定搭一套更接近生产的部署的人来说，这是很常见的起点。现在来看看 Loki 用来防止日志丢失的两个工具。

## 复制因子

Loki 会在 *ingester* 组件里保存日志的多份副本，份数由可配置的 *replication factor* 决定，通常为 3。只有当 quorum（`replication_factor / 2 + 1`，这里是 2）接受写入时，Loki 才会接受这次写入。这意味着一般情况下，我们可以丢 2 个 ingester 而不出现数据丢失。注意，最坏情况下如果 3 次副本写入里只有 2 次成功，我们只能丢 1 个 ingester 而不受影响。下面看这个过程中的几个组件。

### Distributor

distributor 负责接收写入、校验并做预处理。它是无状态服务，可以水平扩展来承担这些初始步骤，从而减轻 *ingester* 的负载。它还会用 *ring* 判断该把数据转发给哪 `replication_factor` 个 ingester。

### Ring

ring 是一个子组件，负责协调 ingester 之间的职责划分。它可以由 `consul` 或 `etcd` 这类外部服务支撑，也可以在 ingester 之间通过 *gossip* 协议（`memberlist`）维护。本文不展开 ring 的细节，但它会用[一致性哈希](https://en.wikipedia.org/wiki/Consistent_hashing)构建一个 *哈希环*，把日志流调度到 `replication_factor` 个 ingester 上。

```
         ring
        /     ^
      /         \
     /           \
    v             v
distributor -> ingester -> storage
```

### Ingester

ingester 接收来自 distributor 的写入，在内存中缓冲，最终把压缩后的日志 "chunk" 刷写到对象存储。它是最重要的组件，因为它持有那些已经被确认、但还没有刷到持久化对象存储的日志。通过在刷写前先在内存中缓冲，Loki 对对象存储的写入做了去放大（de-amplification），既提升性能也降低成本。

#### 关键配置项

下面是 [`ingester_config`](https://grafana.com/docs/loki/latest/configuration/?pg=the-essential-config-settings-you-should-use-so-you-wont-drop-logs-in-loki&plcmt=in-text#ingester_config) 里几个对维持 Loki 的可用性和持久性保证很重要的配置项。

1. `replication_factor` 前面已经提到的复制因子，也就是 Loki 应该在刷写到存储之前为日志数据保留多少份副本以免丢失。我们建议设为 `3`。
2. `heartbeat_timeout` 心跳超时之后，该 ingester 会被后续写入跳过。一个重要的后果是：这*同时*也是 ring 整体无响应、导致*所有* ingester 都被写入跳过（基本等于全集群停止摄取）的最长时间。我们建议设为 `10m`，比 ring 可能出现无响应的预期时间更长（也就是说，一个 consul 被杀死后完全来得及在这段时间内恢复）。

再看几个没那么关键、但值得配的选项：

1. `chunk_target_size` chunk 目标大小是日志 "chunk" 在刷写到存储之前希望达到的理想尺寸。我们建议设为 1.5MB（`1572864` 字节），这个大小对完全填满的 chunk 来说很适合查询。
2. `chunk_encoding` chunk 编码决定存储中 chunk 使用哪种压缩算法。`gzip` 是默认值，压缩率最好；但我们建议用 `snappy`，因为它解压更快，查询速度更好。
3. `max_chunk_age` 最大 chunk 年龄是单个日志流（标签名和标签值都相同的一组日志）在 ingester 内存中最多缓冲多久就要被刷写。低吞吐的日志流通常先撞到这个阈值。为了在「chunk 覆盖的时间范围不过长」和「不产生太多小 chunk」之间取得平衡，我们建议设为 `2h`。
4. `chunk_idle_period` chunk 空闲期是 Loki 等待一条日志条目的最长时间，超过就认为该日志流空闲（过期），对应的 chunk 会被刷写。对写入很慢的日志流设得太低，会刷出太多小 chunk；设得太高，则可能让因基数变化而已经更替的日志流占用内存过久。我们建议设在 `1h` 到 `2h` 之间。它可以与 `max_chunk_age` 相同，但设得更长意味着日志流总是会在 `max_chunk_age` 时被刷写，这会让某些指标不够准确。

![写入路径：distributor 校验并预处理后按 ring 选出 3 个 ingester 写副本，收到 2 份成功即返回 ACK；ingester 在内存缓冲 chunk 的同时把写入追加到 WAL。](/images/posts/grafana/598-the-essential-config-settings-you-should-use-so-you-wont-drop-logs-in-loki/01-write-path.svg)

## WAL

第二个要讲的技术是预写日志（Write Ahead Log，WAL）。这是从 2.2 版本开始提供的新特性，它通过在确认写入之前先把所有进入的数据写到磁盘，帮助 Loki 不丢日志。如果某个 ingester 因故挂掉，它启动时会回放这份日志，把它之前留在内存里的数据安全地恢复出来。

**专业提示：** 使用 WAL 时，如果条件允许，我们建议给它一块独立的磁盘。这样能避免 WAL 受到无关的磁盘压力、吵闹邻居等影响。同时要确保磁盘的写性能足以跟上进入 ingester 的数据速率。Loki 可以水平扩展来降低这份压力。

### 关键配置项

下面几个 WAL 配置建议，位于 [`ingester_config`](https://grafana.com/docs/loki/latest/configuration/?pg=the-essential-config-settings-you-should-use-so-you-wont-drop-logs-in-loki&plcmt=in-text#ingester_config) 的一个子节里：

1. `enabled` 我们建议启用 WAL，作为防止数据丢失的第二层保护。
2. `dir` 我们建议为 WAL 指定一块独立磁盘上的目录。
3. `replay_memory_ceiling` 有一种可能：故障之后 WAL 比 ingester 的可用内存还大。幸运的是，WAL 实现了一种反压机制，即使内存受限也能回放较大的 WAL。`replay_memory_ceiling` 就是 WAL 暂停回放、通知 ingester 先刷写数据再继续的阈值。由于这个操作效率较低，我们建议把这个阈值设得高一些但仍在合理范围内，约为 ingester 正常内存上限的 `75%`。在我们的部署里，这个值通常在 `10GB` 左右。

> 💡 **译注**：为什么副本和 WAL 缺一不可？它们保护的是两种完全不同的失败。副本解决的是「某个 ingester 进程没了，另外两份还在」，数据在别的进程内存里所以写得回来；但三个 ingester 同时重启（滚动升级、机房掉电）时，三份数据都在各自内存里，副本救不了你——这时只有落过盘的 WAL 能把数据捞回来。反过来，WAL 只在本机磁盘上，磁盘或整机彻底损坏时也只能靠副本。所以原文说两者叠加才敢讲「日志不会留在半路」。

![WAL 回放：ingester 崩溃重启后从磁盘按序回放已确认的写入；当回放占用的内存触到 replay_memory_ceiling 时先 pause，让 ingester 把已有数据刷出去再继续。](/images/posts/grafana/598-the-essential-config-settings-you-should-use-so-you-wont-drop-logs-in-loki/02-wal-replay.svg)

## 结语

以上就是我们这份确保 Loki 不丢日志的简短指南。我们发现，把 `WAL` 和 `replication_factor` 提供的保证合在一起，就可以比较有把握地说：不会有日志被落下。

*上手 Grafana、Prometheus、Loki 和用于追踪的 Tempo 最省事的方式是 Grafana Cloud，我们* *[最近新增了免费套餐并升级了付费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=the-essential-config-settings-you-should-use-so-you-wont-drop-logs-in-loki&plcmt=in-text)**。如果你还没在用 Grafana Cloud，* *[今天就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)* *，看看哪个套餐适合你的场景。*

---

## 总结

- **先看 quorum 再看副本数**：`replication_factor=3` 时 quorum 是 2，所以「3 副本」并不等于「能丢 2 个还绝对不丢数据」——如果恰好只有 2 份写成功，再挂一个就丢。这是容量规划时最容易算错的地方。
- **`heartbeat_timeout` 是把双刃剑**：设短了，网络抖动会让 ingester 被过早踢出写入集合；设长了，ring 真失联时全集群停止写入的时间也跟着变长。`10m` 是按「consul 能被杀掉再拉起来」的时间尺度选的。
- **chunk 参数是在查询效率和内存之间做交换**：`snappy` 牺牲压缩率换解压速度，`max_chunk_age=2h` 牺牲一点时间局部性换更少的小 chunk，`chunk_idle_period` 与它对齐最省心。
- **WAL 改变的是确认语义**：开启后 ACK 意味着「已落盘」而不只是「已在内存」，代价是每个 ingester 多一块磁盘的写带宽，所以原文强调独立磁盘与写性能评估。
- **`replay_memory_ceiling` 是保护机制而不是调优项**：它存在的意义是让大 WAL 也能在内存受限时回放完，设成内存上限的 ~75% 是为了避免回放本身把 ingester OOM 掉。
- 一句话：副本挡住进程级故障，WAL 挡住重启级故障，参数只是让这两层保护在真实硬件上真的生效。
