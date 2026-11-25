# 如何排查 Prometheus 的 remote write 问题

> 原文标题：How to troubleshoot remote write issues in Prometheus
> 原文链接：https://grafana.com/blog/how-to-troubleshoot-remote-write-issues-in-prometheus/
> 发布日期：2021-04-13

---

## 核心要点

- 判断 remote write 是否落后，只需对比两个指标：`prometheus_remote_storage_highest_timestamp_in_seconds`（WAL 里最新样本时间）与 `prometheus_remote_storage_queue_highest_sent_timestamp_seconds`（已发出的最新时间），差值就是积压量。
- 落后先看分片：如果 `prometheus_remote_storage_shards_desired` 已经大于 `prometheus_remote_storage_shards_max`，说明吞吐受 `max_shards` 限制，应当调大该值。
- 长时间中断时才需要看 `prometheus_wal_watcher_current_segment` 与 `prometheus_tsdb_wal_segment_current`，两者 99% 的时间应当相等；TSDB compaction 会删除最旧的约 ⅔ WAL segment。
- v2.26 起 remote write 从 WAL 读数据而不是缓冲抓取结果，WAL 在磁盘上等效提供 2–3 小时缓冲，内存缓冲满时 watcher 原地暂停而非丢样本。
- `prometheus_remote_storage_retried_samples_total` 持续偏高通常指向网络或远端存储本身的问题，此时该降吞吐而不是继续调大队列。

## 导读

Prometheus 的 remote write 有一堆可调参数，出问题的时候往往不知道该动哪一个。这篇文章给出一套从指标到配置的排查顺序：先用时间戳差值量出积压，再用分片指标判断是「能力不够」还是「对端不接」，最后才落到 `max_shards`、`max_samples_per_send`、`capacity`、`batch_send_deadline`、`min_backoff`/`max_backoff` 这几个队列参数上。读完你会知道每个 `prometheus_remote_storage_*` 指标在回答什么问题、为什么 v2.26 之后不再因为缓冲满而丢数据，以及什么情况下调参是徒劳的——真正的瓶颈在远端。

---

*注：本文所有链接指向 Prometheus v2.26.0 的代码，具体位置或命名此后可能已经变化。*

Prometheus 的 remote write 系统有很多可调旋钮，出问题的时候，往往不清楚该调哪一个。

这篇文章会讨论一些有助于诊断 remote write 问题、并帮你判断该改哪些配置参数的指标。

## remote write 是怎么工作的？

先说说 remote write 是怎么实现的。过去，remote write 会复制通过抓取进入 [Prometheus](/oss/prometheus/?pg=how-to-troubleshoot-remote-write-issues-in-prometheus&plcmt=in-text) 的样本。

这样做的好处是 remote write 能拿到一个样本的全部相关信息，然后再把数据发给远端存储端点。主要问题在于：如果因为某种原因向远端端点发送样本出了问题，我们就需要一个固定大小的缓冲区来缓冲突变期间的样本。

需要强调的是，remote write 的设计目标之一是避免数据丢失，也就是说我们尽量保证每个被抓取并存入 Prometheus 的样本也都能通过 remote write 发出去。而固定大小的缓冲意味着：当我们往缓冲里追加、而缓冲已满时，要么丢掉新样本，要么丢掉缓冲里已有的旧样本。另一种情况是把缓冲开大到能容纳更多样本，但很多 Prometheus 实例在 remote write 正常工作时就已经跑在内存上限附近了。

把缓冲调大，意味着任何妨碍 Prometheus 向远端发送的扰动都可能导致这个实例 OOM。两种情况下我们都可能丢数据。为了降低丢数据的概率，我们对 remote write 做了一些设计改动。

最大的改动是：remote write 现在从 Prometheus 的 [write ahead log](https://en.wikipedia.org/wiki/Write-ahead_logging)（WAL）读数据，而不再直接从抓取结果缓冲样本。

抓取产生的数据会写入 WAL，所以这实际上给 remote write 提供了 2–3 小时的磁盘缓冲。remote write 系统现在有一个[子例程](https://github.com/prometheus/prometheus/blob/v2.26.0/storage/remote/queue_manager.go#L372)负责[读 WAL](https://github.com/prometheus/prometheus/blob/v2.26.0/tsdb/wal/watcher.go#L212-L264)，并[把数据交回给 remote write](https://github.com/prometheus/prometheus/blob/v2.26.0/tsdb/wal/watcher.go#L483-L508)。

remote write 仍然有一个小的内存缓冲，读 WAL 的例程在无法把新数据追加进缓冲时，就停在当前位置。这意味着缓冲满了不再丢数据，缓冲也不必大到能扛住一次长时间中断。

只要远端端点不是连续几小时不可用，remote write 就不会再丢数据（有一些例外，比如 Prometheus 重启），因为 WAL 大约每两小时会被截断一次。

下图示意这条路径：

{{< figure src="/images/posts/grafana/637-how-to-troubleshoot-remote-write-issues-in-prometheus/01-write-path.svg"
    caption="remote write 的数据路径：抓取结果先落 WAL，由 watcher 按 segment 顺序读出并分发到各 shard，最后以 HTTP + snappy 发往远端端点；内存缓冲满时 watcher 原地暂停，而不是丢样本。" >}}

这个改动的代价是：remote write 的进度现在受 WAL 生命周期约束。WAL 被截断之后，它没读到的部分就真的没了。换句话说，两种实现真正的分野是「缓冲放在哪」：

{{< figure src="/images/posts/grafana/637-how-to-troubleshoot-remote-write-issues-in-prometheus/02-wal-vs-buffer.svg"
    caption="旧实现把缓冲放在抓取侧，容量固定、满了只能丢；现实现把缓冲交给了 WAL，内存缓冲满时读写例程暂停而非丢样本，代价是进度受 WAL 截断周期约束。" >}}

## 排查与指标

### remote write 相关指标

remote write 的指标列表可以在[这里](https://github.com/prometheus/prometheus/blob/v2.26.0/storage/remote/queue_manager.go#L76-L223)和[这里](https://github.com/prometheus/prometheus/blob/v2.26.0/tsdb/wal/watcher.go#L88-L136)找到。

下面是一些 remote write 及周边指标，以及它们能提供的信息：

- `prometheus_wal_watcher_current_segment`：每个 remote write 实例当前正在读的 WAL segment 文件。这个指标要和下面那个对比，作为判断 remote write 是否落后的第一步。
- `prometheus_tsdb_wal_segment_current`：Prometheus 当前正在写入新数据的 WAL segment 文件。
- `prometheus_remote_storage_highest_timestamp_in_seconds`：基本上表示 WAL 中已存储的任意样本的最高时间戳（也就是时间上最新的那个）。
- `prometheus_remote_storage_queue_highest_sent_timestamp_seconds`：remote write 成功发出的最高时间戳。
- `prometheus_remote_storage_shards`：告诉我们对每个远端端点当前运行着多少个分片。
- `prometheus_remote_storage_shards_min` 和 `prometheus_remote_storage_shards_max`：按你当前的配置展示分片数的下限/上限。
- `prometheus_remote_storage_shards_desired`：分片计算逻辑基于吞吐量和前面提到的速率，希望运行多少个分片。
- `prometheus_remote_storage_retried_samples_total`：如果这个指标持续保持高速率，可能意味着网络或远端存储端点有问题；这可能说明我们需要降低 remote write 的吞吐，以减轻对端的负载。
- `prometheus_remote_storage_sent_batch_duration_seconds_bucket`：同样能提示这类问题。它是向远端端点发送的延迟直方图。

> 💡 **译注**：这几个指标的价值在于它们把「卡在哪」拆成了三段。`highest_timestamp_in_seconds` 减去 `highest_sent_timestamp_seconds` 是积压的时间跨度；`shards` 对比 `shards_desired` 是分片能力是否被配置掐死；`sent_batch_duration_seconds` 偏高则是每一次 HTTP 发送本身慢。三段分开看，才能区分「Prometheus 发得不够快」和「对端收得太慢」——前者调参有效，后者调参只是把压力往后堆。

### 问题与排查

一个常见问题是：由于配置重载或 Prometheus 重启，remote write 在 WAL 上落后了，没能及时把数据发到远端端点。

通过观察 `prometheus_remote_storage_highest_timestamp_in_seconds` 和 `prometheus_remote_storage_queue_highest_sent_timestamp_seconds`，你能大致判断某个端点的 remote write 落后多少。

Prometheus mixin 里包含一个[告警](https://github.com/prometheus/prometheus/blob/v2.26.0/documentation/prometheus-mixin/alerts.libsonnet#L181-L201)，就是用最后这两个指标来提示 remote write 落后。

如果中断时间较长，你可能会想看 `prometheus_wal_watcher_current_segment` 和 `prometheus_tsdb_wal_segment_current`。这两个值在 99% 的情况下应该相同；但长时间中断加上 Prometheus TSDB 的 compaction 发生时，最旧的约 ⅔ WAL segment 会被纳入删除候选。

此外，remote write 用分片来提升吞吐能力。我们把需要发送的所有样本分散到一组分片上，并根据近期吞吐量与样本进入速率来伸缩分片数。

首先，如果 remote write 落后了，我们应该用 `prometheus_remote_storage_shards` 和 `prometheus_remote_storage_shards_max` 检查是不是已经跑在最大分片数上。

我们还应该看 `prometheus_remote_storage_shards_desired`，确认它的值是否大于 `prometheus_remote_storage_shards_max`。

如果 desired shards 大于 max shards，你也许要考虑调大那个 remote write 队列配置里的 `max_shards`。

mixin 里也为这种情况包含了一个[告警](https://github.com/prometheus/prometheus/blob/v2.26.0/documentation/prometheus-mixin/alerts.libsonnet#L202-L221)。

### 配置选项

如果想提高或降低吞吐，可以调整以下[队列配置参数](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#remote_write)：

- `min_shards` 与 `max_shards`：通常你不会改 `min_shards`，除非你确定 remote write 永远会用到某个最小分片数——这种情况下调大它能缩短 Prometheus 重启后的恢复时间。更可能需要改的是 `max_shards`，通过给它设上限来增加或降低最大吞吐。例如，在 remote write 落后且永远追不上的情况下，如果你看到 desired shards 指标一直大于 max shards，就该考虑调大这个值。
- `max_samples_per_send`：这基本就是每次 remote write 发送的批大小。在分片数和网络包数相同时，调大它可以提升吞吐。如果你怀疑网络被大量小体积的 remote write 发送拥塞，就把这个值调大。
- `capacity`：这是每个分片各自的缓冲大小。一般来说，它应该能缓冲几个请求，具体取决于 `max_samples_per_send`。你可以调大它来提升单个分片的吞吐，或者调大它同时减少 max shards，试图用更小的网络开销拿到同样的吞吐。
- `batch_send_deadline`：单个分片两次发送之间的最大时间间隔。如果在这个时间内没攒够 `max_samples_per_send`，就把已缓冲的部分发出去。一般你不会想改这个值。但如果你打开 debug 日志，就能看到分片是否在频繁撞上这个截止时间——这可能说明你的配置允许的吞吐超过了实际需要，或者（如果在看到这些日志的同时 remote write 并没有在减少分片）可能存在 bug。
- `min_backoff` 与 `max_backoff`：用于重试单个分片的一批样本。因为我们尽量不丢数据，重试是无限的。如果你怀疑重试过于频繁、增加了网络负载，可以调大 max backoff。

> 💡 **译注**：为什么 `capacity` 和 `max_shards` 可以互相换算？一个分片的在途数据量约等于 `capacity × max_samples_per_send`，总在途量 ≈ 分片数 × 单分片量。把 `max_shards` 减半、`capacity` 翻倍，理论上能承载同样的峰值缓冲，但并发的 HTTP 连接少了一半——这就是文中说的「更小的网络开销」。反过来，如果你要压榨吞吐，加并发（分片）通常比加缓冲更有效，因为单个连接上的发送是串行的。

## 结语

remote write 仍在活跃开发中，我们计划继续改进 remote write 以及它所依赖的 Prometheus 其他部分，目标是让整个系统更可靠。如果你遇到 bug、有改进建议，或者想自己贡献代码，请在 GitHub 上联系 [remote storage 维护者](https://github.com/prometheus/prometheus/blob/master/MAINTAINERS.md)，或使用 Prometheus 的任何官方[讨论平台](https://prometheus.io/community/)。

---

## 总结

- **排查顺序是「时间戳 → 分片 → 队列参数」**：先用两个最高时间戳算出积压，再用 `shards` 与 `shards_desired` 判断是否被配置限制，最后才动 `max_shards` 等参数。跳步调参等于盲调。
- **v2.26 之后不该再因为缓冲满丢数据**：数据源换成 WAL 后，缓冲满表现为 watcher 暂停。如果仍然丢数据，先怀疑 Prometheus 重启和 WAL 截断这两个边界，而不是缓冲大小。
- **`desired > max` 是最明确的调参信号**：这条不等式成立时，加 `max_shards` 几乎总能提高吞吐；不成立时加参数只是浪费内存。
- **重试指标偏高时，调参方向是反的**：`retried_samples_total` 持续高说明对端或网络有瓶颈，正确做法是降低 remote write 吞吐、减轻对端负载，而不是加大队列把压力堆得更深。
- 一句话：remote write 的可调参数不多，难的是先用指标判断出「瓶颈在 Prometheus 还是在对端」。
