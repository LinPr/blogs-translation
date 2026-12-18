# \[PromCon EU 回顾\]「修好」remote write

> 原文标题：\[PromCon EU Recap\] ‘Fixing’ Remote Write
> 原文链接：https://grafana.com/blog/promcon-eu-recap-fixing-remote-write/
> 发布日期：2020-01-08

---

## 核心要点

- 老版 remote write 会在内存里复制每个 sample 并放进固定大小的 buffer，远端一挂就一直攒，攒满就丢数据，攒太大就 OOM。
- 重构后 remote write 直接 tail Prometheus 已经在写的 WAL，等于凭空得到一个约 2 小时的磁盘 buffer。
- buffer 一满就不再继续读 WAL，把背压传回读取端，理论上不会再 OOM 掉 Prometheus。
- 代价是要自己缓存 labels：WAL 格式里标签只出现一次，之后都是 ID 引用。
- 正常路径内存略增，但最坏情况从「崩溃」变成「落后」；重构后还有 sharding 精度、WAL 解码独立 goroutine、指标补充等改进。

## 导读

这篇是 PromCon EU 上一场 lightning talk 的文字回顾，回答的是「Prometheus 的 remote write 为什么老是丢数据或把进程搞挂」。结论是根因不在网络而在架构：旧实现把数据复制到内存里的定长 buffer，落盘一次都没有；新实现改成 tail 本地 WAL，让磁盘成为天然缓冲，buffer 满时停止读 WAL 而不是丢样本。读完你能理解 WAL 复用为什么同时解决了 OOM 与丢数据，也能知道重构后遗留的坑——重启后 sharding 追不平、以及 label 缓存带来的额外内存。

---

去年 11 月在 PromCon EU 的一场 lightning talk 里，Grafana Labs 开发者 [Callum Styan](https://grafana.com/blog/2019/09/20/meet-the-grafana-labs-team-callum-styan/?pg=promcon-eu-recap-fixing-remote-write&plcmt=in-text)——他同时为 [Cortex](https://github.com/cortexproject/cortex) 和 [Prometheus](https://github.com/prometheus) 贡献代码——聊了 [Prometheus](https://grafana.com/oss/prometheus/?pg=promcon-eu-recap-fixing-remote-write&plcmt=in-text) remote write 上做出的改进，那是大约半年的工作成果。

开场时，Styan 简要介绍了 remote write 的基础。

他提醒听众：只要你配置了，remote write 就会把你所有指标发到 Prometheus 之外的某个地方，理由各不相同——长期存储，或者送到别的、用另一种查询语言的系统。

在他这里，是想送到 Cortex，利用 Cortex 提供的查询并行化能力。

## 问题在哪

以前，Prometheus 的抓取部分（见上文的 Retrieval）会 scrape 目标，然后 remote write 会给每个 sample 做一份拷贝，并把尚未发送的样本缓存在内存里，直到成功送到 remote write 系统。

Styan 说这不太好：「如果远端 endpoint 挂了，而你一直在缓冲数据，会发生什么？」

他解释说，那个 buffer 大小是固定的，所以如果填满 buffer 没有先把你的 Prometheus OOMkill 掉，remote write 最终也只会在 buffer 填满时开始丢样本——这同样不是你想要的。「如果这个远端存储系统本来是你的长期存储，结果你的数据没能全部落到那里，」他说，「那也不太好。」

## 修法

现在 remote write 是这样工作的：

**它读的是 Prometheus 本来就在生成的同一个 write-ahead log（WAL）。**

「所有抓取到的数据都会写入 write-ahead log，数据一直在那儿，直到最终有东西被写到磁盘上的长期存储，」他说。「所以我们只是 tail 这份已经在写的 write-ahead log。」

**如果 buffer 满了，它就不再读入更多数据。**

「内部仍然有一个固定大小的 buffer，」他说。「关键在于，如果 buffer 已经满了，我们就不再继续读 write-ahead log。所以理论上，remote write 不会再让你的 Prometheus OOM。」

**你必须缓存 labels。**

这些改动带来一个副作用：「scrape 端点时，你拿到的是指标名、所有可能的标签，然后是值，」他说。「但在 write-ahead log 的格式里，标签和指标名只出现一次，从那儿之后你只有一个指向某个 ID 的引用，得自己回去查那些标签。」

「在正常路径上，新版本的 remote write 会用更多内存，」他补充道，「但在最坏情况下，它不会崩溃。」

换句话说……Prometheus 的 write-ahead log 包含了 remote write 正常工作所需的全部信息：既有抓取到的样本（时间戳和值），也有包含标签数据的记录。通过复用 WAL，remote write 实质上获得了约 2 小时数据量的磁盘缓冲区。这意味着只要 remote write 不落后太多，它就永远不会丢数据，也不会往内存里缓冲太多东西，从而避免了 OOMkill 的场景。

> 💡 **译注**：这里的关键转变是「谁负责持久化」。旧实现里，sample 从 scrape 到发出之间只存在于内存，进程一挂或者 buffer 一满就永久丢失；改成 tail WAL 后，sample 落地（至少落到本地 WAL 段）之后才被 remote write 读到，此时内存里只需要放一小段待发送的批次，进程重启还能从 WAL 续上。代价是「读 WAL」是顺序读、不能回退太快，所以当下游堵住时唯一正确的动作是暂停读取而不是丢弃——背压代替了丢弃，这是这套设计能宣称「不丢数据」的根本原因。

![WAL-based remote write：抓取的样本先落 WAL，remote write 从 WAL tail 出来进定长 buffer，buffer 满则暂停读 WAL 而非丢样本。](/images/posts/grafana/322-promcon-eu-recap-fixing-remote-write/01-wal-remote-write.svg)

## 后续工作

这些改动落地之后，还有更多进展。「我们还在做 sharding 的部分，」他说。「现在大部分都能用了，除了重启 Prometheus 之后，它不一定能很好地追上进度。」

自这场演讲讨论的重构之后，remote write 又做了一些小的改进：

- [提升 sharding 计算的准确性](https://github.com/prometheus/prometheus/pull/5763)（[这里也有](https://github.com/prometheus/prometheus/pull/6511)）
- [在单独的 Go routine 里解码 WAL 记录](https://github.com/prometheus/prometheus/pull/6230)
- 用于调试的补充指标：[这里](https://github.com/prometheus/prometheus/pull/5787)、[这里](https://github.com/prometheus/prometheus/pull/6344) 和 [这里](https://github.com/prometheus/prometheus/pull/6337)
- [更换缓存的 label 类型以减少内存占用](https://github.com/prometheus/prometheus/pull/5849)

想了解更多 Styan 在 remote write 上的工作，可以看他的博客文章 [《What's New in Prometheus 2.8: WAL-Based Remote Write》](https://grafana.com/blog/2019/03/25/whats-new-in-prometheus-2.8-wal-based-remote-write/?pg=promcon-eu-recap-fixing-remote-write&plcmt=in-text)。

---

## 总结

- **丢数据和 OOM 是同一个根因的两面**：旧实现把「未发送的样本」放在内存的定长 buffer 里，缓冲不够就丢、缓冲太大就崩；换存储介质（WAL on disk）比调 buffer 大小有效得多。
- **背压优于丢弃**：buffer 满时暂停读 WAL，让堵点向上游传导；这要求上游本身有持久化兜底，否则「暂停」也会变成「丢」。
- **约 2 小时的 WAL 窗口划出了下游故障的容忍上限**：落后一旦超出这个窗口，本地 WAL 已不再保留那些样本，这时才会真的丢数据。
- **内存换稳定**：label 需要缓存（WAL 里标签只出现一次，之后是 ID 引用），正常路径内存上升，但最坏情况不再 crash——这是有意识的取舍。
- **重启后追进度仍是弱项**：sharding 在重启场景下不一定能很快追平，做长时间停机演练时要特别留意这一点。
