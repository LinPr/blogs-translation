# Cortex 如何用 Prometheus 预写日志（WAL）防止数据丢失

> 原文标题：How Cortex uses the Prometheus Write-Ahead Log (WAL) to prevent data loss
> 原文链接：https://grafana.com/blog/how-cortex-uses-the-prometheus-write-ahead-log-wal-to-prevent-data-loss/
> 发布日期：2020-04-30

---

## 核心要点

- Cortex 的 ingester 先在内存里暂存时序数据、再刷进长期存储；ingester 崩溃会丢掉它手上的全部数据，而副本机制救不了「同一个 bug 把所有 ingester 一起打崩」这种场景。
- 2020 年 1 月引入的 WAL（PR #1103）借鉴 Prometheus TSDB：每次写请求同时落盘一条事件，崩溃后重放磁盘事件即可重建内存状态。
- 只有 WAL 还不够——高负载下重放太慢，因此 ingester 还会定期把内存数据压成 chunk 落盘作为 checkpoint，每个 checkpoint 单次可恢复最长 6 小时的数据。
- 恢复顺序是「先重放 checkpoint，再重放 checkpoint 未覆盖的剩余 WAL」：前者按 chunk 恢复，后者逐样本补。
- 经过 checkpoint 写入打散（PR #2321）与切换到 Prometheus TSDB WAL record 格式（PR #2436）之后，该特性即将摘掉 experimental 标签。

## 导读

这篇文章回答的是一个分布式指标系统的经典问题：数据先落在内存、再刷进对象存储，中间那段窗口怎么保证不丢。Cortex 的答案是双层结构——WAL 保证「每一笔写入都有据可查」，checkpoint 保证「恢复不用逐样本爬完整段日志」。两者叠加，才让崩溃恢复的耗时从「取决于 WAL 有多长」变成「取决于 checkpoint 有多新」。读完你会理解为什么单纯的 WAL 在重负载 ingester 上不可用、checkpoint 的 chunk 粒度换来的是什么，以及这个特性从 experimental 转正前补了哪两块短板。

---

自 Cortex 项目开始，[ingester](https://cortexmetrics.io/docs/architecture/#ingester) 服务就存在一个缺陷：它负责把进来的时序数据在内存里存一段时间，然后再写入长期存储后端。只要某个 ingester 崩溃，它持有的所有数据就会丢失。虽然有副本机制来兜底，但如果一个 ingester 能崩溃，同一个 bug 也能让其他所有 ingester 一起崩溃——那么在修复或回滚到旧版本之前，那段时间窗口内的全部数据都会丢失。

今年 1 月我们引入了类似 Prometheus TSDB 的[预写日志（WAL）](https://github.com/cortexproject/cortex/pull/1103)，这个问题随之解决。有了 WAL，ingester 每次收到写请求，都会把该事件记录到一个文件里，同时仍然存在内存中。这样一旦 ingester 崩溃，它就能重放磁盘上的这些事件，恢复崩溃前的内存状态。我们使用 [Prometheus 的 WAL 包](https://github.com/prometheus/prometheus/tree/master/tsdb/wal)来管理这些事件在磁盘上的读写。

> 💡 **译注**：副本之所以不算真正的答案，是因为它假设故障是独立的——副本能扛住单机磁盘损坏、进程被 kill，却扛不住同一个 bug 在所有副本上同时触发。Cortex 的 ingester 是同一份代码、同一个版本，滚动升级或新版本引入的缺陷会让所有副本按同样的方式出错，这时「三副本」等于「三份同时丢失」。WAL 改变的是故障模型本身：它不再假设「别的副本还活着」，而是承认「这一台一定会丢内存」，于是把恢复能力做进单个进程自己的磁盘上。代价是每次写入多一次顺序写盘，这正是它必须借用 Prometheus 已经打磨过的 WAL 实现、而不是自己写一套的原因。

但在负载很重的 ingester 上，WAL 重放通常比 Cortex 能接受的速度慢。因此除了 WAL，ingester 还会按固定间隔把内存中的全部数据以 chunk 的形式（多个样本压缩进一个 blob）快照落盘，这就是「checkpoint」。checkpoint 重放起来更快：它一次恢复一个 chunk（最多 6 小时的数据），而 WAL 的重放是一个样本一个样本地进行。最后，重放过程就是先重放 checkpoint，再重放 checkpoint 未包含的那部分剩余 WAL。

> 💡 **译注**：checkpoint 存在的唯一理由是「重放要够快」，而快的来源是粒度而非压缩率。WAL 的记录是按样本写的，恢复 1000 万条样本就要走 1000 万次解码；checkpoint 把同样这批样本压成少数几个 chunk，恢复时按 chunk 批量还原，磁盘读放大和解码次数一起降下来。这里的分工也很清楚：checkpoint 只覆盖「截至某个时刻」的存量，之后新写入的增量仍然只能靠 WAL 补齐，所以两者不能互相替代，只能串联使用。

下图是写入与崩溃恢复的完整路径：

{{< figure src="/images/posts/grafana/402-how-cortex-uses-the-prometheus-write-ahead-log-wal-to-prevent-data-loss/01-wal-recovery.svg" caption="ingester 写入时同时更新内存与 WAL；定期把内存压成 chunk 作为 checkpoint。崩溃重启后先按 chunk 重放 checkpoint，再逐样本重放剩余的 WAL，拼回崩溃前的内存状态。" >}}

这个特性刚加入时被标记为 experimental，因为还没有经过实战检验。经过一轮严格测试，以及若干增强——比如[把 checkpoint 写入打散](https://github.com/cortexproject/cortex/pull/2321)以实现更均匀的磁盘写入、[切换到 Prometheus TSDB WAL record 格式](https://github.com/cortexproject/cortex/pull/2436)——它已经准备好摘掉 experimental 标签。该标签会在几周后正式移除。

如果你想迁移到使用 WAL（或者刚开始用 Cortex :))，请查看 [WAL 的生产环境指南](https://cortexmetrics.io/docs/production/ingesters-with-wal/)了解更多信息。

## 想更深入了解 Cortex？

可以看看 Grafana Labs 近期那场 [Taking Prometheus to Scale with Cortex 网络研讨会](/go/webinar-taking-prometheus-to-scale-with-cortex?pg=how-cortex-uses-the-prometheus-write-ahead-log-wal-to-prevent-data-loss&plcmt=in-text)的点播录像，演讲者是 Cortex 联合创造者 Tom Wilkie 和维护者 Goutham Veeramachaneni。

---

## 总结

- **WAL 解决的是「单进程内存不可信」，不是「副本不够多」**：副本应对独立故障，WAL 应对相关性故障（同一 bug 打崩全部副本），两者是不同层次，不能互相替代。
- **WAL + checkpoint 是粒度上的组合，不是冗余**：checkpoint 覆盖存量、WAL 覆盖增量，少任何一半都要么丢数据、要么恢复慢到不可用。
- **checkpoint 间隔是可调的性能旋钮**：间隔越短，恢复越快、盘上重复数据越多；间隔越长，恢复时要重放的 WAL 越长。官方的默认值与调优建议需要结合 ingester 的写入速率来定。
- **容易踩的坑**：开启 WAL 不等于数据已经持久化到长期存储——WAL 写在 ingester 的本地盘上，它保护的只是「内存到长期存储」这一段窗口。如果 ingester 的磁盘本身是临时的（随 Pod 一起销毁），WAL 也就跟着没了，等于白开。
- **experimental 标签的摘除条件**：不是「功能跑通了」，而是「有规模化验证 + 关键路径细节被处理过」，这里对应的是 checkpoint 写入打散（避免磁盘写入毛刺）与 WAL 格式与 Prometheus 对齐（降低维护成本）。
- 一句话：Cortex 用 Prometheus 已经验证过的 WAL 机制，把 ingester 的崩溃从「丢一段时间的数据」降级成「重启后多花点时间重放」。
