# Grafana Mimir 新特性：支持乱序样本写入

> 原文标题：New in Grafana Mimir: Introducing out-of-order sample ingestion
> 原文链接：https://grafana.com/blog/new-in-grafana-mimir-introducing-out-of-order-sample-ingestion/
> 发布日期：2022-09-08

---

## 核心要点

- Grafana Mimir 2.2 引入**实验性**的乱序（out-of-order）样本写入，通过新参数 `out_of_order_time_window` 指定可接受的迟到窗口，默认值 `0` 即关闭。
- head block 中每条时间序列额外维护最近 **30** 个**未压缩**的 OOO 样本（in-order 样本是压缩 chunk、每块最多 120 个），攒满 30 个后压缩落盘并由 head block 以 mmap 读取。
- 新增 **Write-Behind-Log（WBL）**：样本先写入 TSDB 再记日志，与 WAL 的「先写日志」相反——因为在真正写入之前无法判断样本是 in-order 还是 OOO。
- 查询侧把 head block 包装成两个 block reader（只读 in-order / 只读 OOO），重叠 chunk 在查询过程中**即时合并**，不重建 chunk。
- 压实阶段 in-order 压实后紧接着 OOO 压实；OOO 数据可能横跨多个 2 小时块区间，一次压实因此会产出**多个** persistent block，允许与磁盘上已有块在时间上重叠。
- 代价集中在 ingester：OOO 比例很高时 CPU 最多增加约 **50%**，内存增长不明显，Mimir 其他组件不受影响。

## 导读

Prometheus 的 TSDB 长期只接受一小时内、按序到达的样本，这个约束换来极高的存储效率，但把 IoT 异步上报、Kafka 投递链路、断网后补传等场景挡在门外。Grafana Mimir 2.2 用一组克制的改动把这条路打通：写入侧加一段隔离的 OOO 内存缓冲和一份 WBL，查询侧把 head block 伪装成两个 block reader，压实侧让 OOO 数据独立成块。读完之后你会清楚这套机制的三个组成部分各自解决什么问题、开销落在哪个组件上，以及 `out_of_order_time_window` 这个参数到底在控制什么。

---

传统上，Prometheus TSDB 只接受一小时以内、按时间顺序（in-order）到达的样本，其余一律丢弃。这个约束让 Prometheus 在样本存储上做到极致高效。而且实践中它几乎算不上什么限制，因为 Prometheus 采用拉取模型，会按固定节奏从被观测的目标上抓取数据。

不过，有若干场景确实需要乱序支持。例如：

- IoT 设备异步唤醒后才写入指标。
- 借助 Kafka 这类消息总线构建的复杂指标投递链路——分片是随机的，拥塞还会带来延迟。
- 与网络隔离一段时间的独立 Prometheus 实例，恢复后试图推送旧样本。

随着 Prometheus 被引入越来越多的新领域和行业，只接受顺序采样的限制正变成一个日益棘手的问题。我们的方案是？[Grafana Mimir 2.2](https://grafana.com/docs/mimir/latest/release-notes/v2.2/?pg=blog&plcmt=body-txt) 已经发布，其中包含接受乱序样本的实验性支持。使用 [Grafana Enterprise Metrics v2.2](https://grafana.com/docs/enterprise-metrics/latest/release-notes/v2-2/?pg=blog&plcmt=body-txt) 及以上版本的 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=blog&plcmt=body-txt) 客户同样可以使用该特性。本文会讲清这个实验性特性的工作原理，以及如何在 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 中使用它。

## 设计乱序支持

我们与 Dieter Plaetinck 一起写了一份[设计文档](https://docs.google.com/document/d/1Kppm7qL9C-BJB1j6yb6-9ObG3AbdZnFUBYPNNWwDBYM/edit?usp=sharing)，用来解决乱序问题，并与 Prometheus 社区共享。

下面是它的高层工作方式。

### 写入

Prometheus TSDB 有一个称为 **head block** 的内存部分。我们共享这个 head block，以避免重复维护内存中的索引，从而降低内存消耗。对于 head block 中的每条时间序列，我们额外把最近 30 个乱序样本以**未压缩**形式存在内存里，与顺序样本完全隔离。当这段内存数据攒到 30 个乱序样本后，它会被压缩、刷写到磁盘，并由 head block 以 mmap 方式读取。

这与 head block 处理顺序样本的方式类似：内存中的顺序样本保存在压缩 chunk 里，一块最多存 120 个样本。由于内存中的乱序 chunk 保存的是未压缩样本，我们把数量限制在 30 个，作为避免内存占用过高的手段。

我们还引入了一个新的产物：**Write-Behind-Log（WBL）**。WBL 与 Prometheus TSDB 中的 Write-Ahead-Log（WAL）类似。区别在于：在 WBL 中，数据是在样本写入 TSDB **之后**才记录的；而 WAL 是在对 TSDB 做任何改动**之前**就写入数据。我们用 WBL 记录那些被写入的乱序样本，因为在写入真正发生之前，我们无法确定这个样本是顺序的还是乱序的。

> 💡 **译注**：为什么不能直接用 WAL？WAL 的语义是「先记账、后动手」，崩溃后凭日志重放即可恢复。但乱序样本在写入路径上要先经过一次判定和排序预处理，此刻它究竟算 in-order 还是 OOO 尚未确定，若提前写进 WAL，重放时就无法还原它当时落在哪个 chunk。WBL 把记账推到写入完成之后，代价是崩溃时会丢掉「已进内存但还没进 WBL」的那批 OOO 样本，换来的是日志内容与内存状态严格一致。

下图是该流程的可视化。注意乱序 chunk 之间可能在时间上互相重叠，也可能与顺序 chunk 重叠。（图中 OOO = Out of Order）

![head block 内部分层：顺序样本走压缩 chunk（≤120/块），乱序样本先驻留未压缩缓冲（≤30/序列），攒满后压缩刷盘再由 head block mmap 读取，WBL 在写入完成后记录乱序样本。](/images/posts/grafana/1005-new-in-grafana-mimir-introducing-out-of-order-sample-ingestion/01-head-block-layout.svg)

### 查询

Prometheus TSDB 有几个好用的抽象：对查询器而言，无论是内存里的 head block 还是磁盘上的持久化 block，看到的都是统一的 "block reader"。TSDB 本来就围绕 head block 包了一层 wrapper，用来在固定时间范围内读取 head 中的顺序数据。与此类似，我们实现了一个只读乱序 chunk 的 head block wrapper。这样一来，借助这套抽象，head block 可以表现为两个 block reader：一个只读顺序数据，另一个只读乱序数据。

现有的查询逻辑会自动把两个 block reader 以及其它持久化 block 的结果合并起来。但查询器要求 block reader 提供的是**排序且互不重叠**的 chunk。因此，head 的乱序 block reader 会在查询过程中合并重叠的 chunk，如下图所示。合并发生在访问样本时的 in-flight 阶段，chunk 本身不会被重建。（图中 OOO = Out of Order）

![查询侧把 head block 拆成两个 block reader：in-order reader 按固定时间范围读取，OOO reader 只读乱序 chunk 并在查询时合并重叠部分，最终由 querier 与磁盘上的持久化 block 一起归并。](/images/posts/grafana/1005-new-in-grafana-mimir-introducing-out-of-order-sample-ingestion/02-query-readers.svg)

### 压实

TSDB 中的持久化 block 以 2 小时 Unix 时间戳对齐。每 2 小时，我们把 head block 中最旧的 2 小时顺序数据取出，转成一个持久化 block。这称为 **head block 的压实**。顺序数据压实完成后，紧接着也会压实乱序数据。

由于乱序数据的特性，它可能包含横跨多个 2 小时块区间的样本。因此在一次乱序数据压实中，我们会按需产出多个持久化 block，如下图所示。这些持久化 block 与其它持久化 block 没有区别。压实之后，WBL 及其它产物会按需清理。这些块在时间上可能与磁盘上的已有块重叠，甚至与 head block 中的顺序数据重叠。

![一次乱序压实可能横跨多个 2 小时边界，因此会产出多个持久化 block；产出之后乱序代码即退出舞台，后续查询完全交给 TSDB 原有的重叠块归并能力。](/images/posts/grafana/1005-new-in-grafana-mimir-introducing-out-of-order-sample-ingestion/03-compaction.svg)

这些块产出之后，乱序相关代码的使命就结束了。TSDB 本就有能力查询重叠块中的数据，也能按需合并重叠块。

## Grafana Mimir 与 Grafana Cloud 中的乱序样本写入

我们新增了一个配置参数 `out_of_order_time_window`，用于指定乱序样本最多可以「旧」到什么程度。默认值为 0，即不允许任何乱序样本。举例来说，若把它设为 1 小时，Grafana Mimir 会接收最近一小时内所有乱序样本——这些样本以前会被直接丢弃。

关于如何在 Grafana Mimir 2.2 及更高版本中启用乱序支持，详见 [Grafana Mimir 文档](https://grafana.com/docs/mimir/latest/operators-guide/configure/configure-out-of-order-samples-ingestion/?pg=new-in-grafana-mimir-introducing-out-of-order-sample-ingestion&plcmt=in-text)。

我们已经为部分 beta 测试该特性的用户启用了 Grafana Cloud 中的乱序支持。经过更多测试后，该特性会对所有 Grafana Cloud 用户默认开启。初始配置允许 `out_of_order_time_window` 最大取 10 分钟。

对乱序支持感兴趣、想进一步了解的 Grafana Cloud 用户，请提交支持工单。

## 将乱序支持贡献到上游

上述全部工作都在 [grafana/mimir-prometheus GitHub 仓库](https://github.com/grafana/mimir-prometheus)中完成——Grafana Mimir 用这个仓库替代上游 Prometheus。这让我们能更自由地试验，并通过在自己的云环境中运行来更早发现问题。

如今我们已在生产环境、以相当可观的规模为部分用户 beta 测试了该特性，并修复了一些关键问题，因此很高兴把它作为实验性特性开放给更多用户。我们已经[提交了一个 PR](https://github.com/prometheus/prometheus/pull/11075)，把这项工作贡献到上游。

## 性能特征

我们观察到的性能表现差异很大，取决于：

- 乱序写入的模式。
- 收到乱序样本的时间序列数量。
- 乱序样本的写入速率。

很多情况下，真正承担上述乱序样本处理的 ingester 的 CPU 使用率会上升。在有限的样本中，我们看到过 CPU 完全没有变化的情况，也见过乱序样本处理速率（写入与查询）相当高的 ingester CPU 增加多达 50%。请注意，Grafana Mimir 中没有其它组件受到影响。

在我们的环境中，内存占用的增长并不明显。不过，如果大量时间序列长时间持续涌入乱序样本，情况会有所变化。总体增幅应当仍然不大。

## 结论

引入乱序支持之后，Grafana Mimir 可以接受任何需要写入旧样本的指标系统的时序数据。这让 Grafana Mimir [成为一个通用 TSDB](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=new-in-grafana-mimir-introducing-out-of-order-sample-ingestion&plcmt=in-text)，而不再只是 Prometheus 的长期存储。想了解 Grafana Mimir 这一个后端如何同时接收 Graphite、Datadog、Influx 和 Prometheus 指标，请参阅[这篇关于 Grafana Mimir proxy 的博客](https://grafana.com/blog/2022/07/25/new-in-grafana-mimir-ingest-graphite-datadog-influx-and-prometheus-metrics-into-a-single-storage-backend/?pg=new-in-grafana-mimir-introducing-out-of-order-sample-ingestion&plcmt=in-text)。

---

## 总结

- **乱序不是把时间约束放宽，而是新增一条旁路**：OOO 样本走独立的内存缓冲、独立的落盘 chunk、独立的 block reader，顺序路径的热点代码几乎不动，这是它能在 Mimir 里以实验特性快速落地、又能整体回退的原因。
- **30 个 vs 120 个的门槛差异来自压缩与否**：in-order 的 120 个是压缩后驻留，内存便宜；OOO 的 30 个是裸样本，必须按条数硬性设限，避免高基数序列把 ingester 撑爆。
- **WBL 是这套设计的诚实代价**：它换来日志与内存状态一致，但也意味着崩溃恢复时可能丢失最后一批未落盘的 OOO 样本——对「补传旧数据」这类场景可以接受，但别指望它像 WAL 那样承担强一致的恢复语义。
- **查询侧的重叠是常态，不是错误**：OOO chunk 与 in-order chunk、与磁盘块都可能时间重叠，归并发生在查询期的 in-flight 阶段，chunk 不重写——所以查询开销略升、压实逻辑复杂，但存储格式保持干净。
- **选型时要算窗口**：`out_of_order_time_window` 是唯一的成本旋钮，窗口越大、OOO 命中率越高，ingester CPU 与内存压力也越大；Grafana Cloud 初始只放开到 10 分钟，可见官方对成本的判断。
- 一句话概括：Mimir 用「隔离缓冲 + 后置日志 + 双 reader」三个小改动，把 Prometheus 只收顺序样本的硬约束变成一个可配置的窗口。
