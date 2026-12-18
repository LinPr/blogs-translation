# Prometheus v2.11 发布

> 原文标题：Prometheus v2.11 Released
> 原文链接：https://grafana.com/blog/prometheus-v2-11-released/
> 发布日期：2019-07-12

---

## 核心要点

- v2.11 于 2019 年 7 月 9 日发布，是 Prometheus 毕业 CNCF 后「每六周一次」发布节奏下的一个常规版本。
- WAL 记录可以用 Snappy 压缩，显著减小 WAL 体积——这是本版对磁盘占用影响最直接的一项。
- 查询侧有两处性能改进：`HashForLabels` / `HashWithoutLabels` 改为避免迭代时拷贝 slice 并使用更快算法，Cortex 内部的重查询实测快 30%–40%；PromQL 聚合的分配次数减少约 5%，耗时改善约 10%。
- remote write 做了一批分配优化：去掉多余的临时变量、`pendingSamples` 每 shard 只分配一次、用掩码代替反复拷贝样本、Snappy buffer 按 shard 而非按请求分配。
- 新增 Kubernetes `initContainers` 的服务发现，可用于抓取初始化阶段的排障信息；同时新增 `prometheus_http_requests_total`，并把 `prometheus_tsdb_wal_reader_corruption_errors` 改名为 `..._total`。

## 导读

这篇是 Prometheus v2.11 的发布说明汇总，回答的是「这个版本我该关心什么」。表面上它是一串变更条目，但真正的价值在于几条性能数字背后的动因：这些优化大多先在 Cortex 里发现问题、再回流到上游，而这正是 Prometheus 生态「下游反哺上游」的典型路径。读完你能知道该不该开 WAL 压缩、哪些指标名变了可能打破现有告警或看板、以及为什么升级后仪表盘查询会变快。

---

自从[去年 8 月在 CNCF 毕业](https://www.cncf.io/announcement/2018/08/09/prometheus-graduates/)以来，[Prometheus](https://grafana.com/oss/prometheus/?pg=prometheus-v2-11-released&plcmt=in-text) 采用了每六周一次的新发布节奏。[最新版本 v2.11](https://github.com/prometheus/prometheus/releases/tag/v2.11.0) 于 7 月 9 日发布。Prometheus 2.11 包含用 Snappy 压缩 WAL 记录的新选项、查询性能改进、使用 Alertmanager API v2 的选项，以及更多内容。

## Prometheus v2.11 的新内容

- 指标名变更
- 使用 Alertmanager API v2 的选项
- Kubernetes 服务发现支持 InitContainers
- WAL 记录压缩
- 查询性能改进
- 减少 PromQL 聚合中的分配
- remote write 分配优化
- 集合查找的正则匹配器
- 修复不安全的快照

你可以从[这里](https://prometheus.io/download/)下载最新版本。

### 指标名变更

`prometheus_tsdb_wal_reader_corruption_errors` 现在更名为 `prometheus_tsdb_wal_reader_corruption_errors_total`。

此外，新增了一个名为 `prometheus_http_requests_total` 的指标，它是发往 Prometheus API 的 HTTP 请求的 counter。

### 使用 Alertmanager API v2 的选项

对于已经升级到最新版 Alertmanager 的用户，这个补丁为 Prometheus 加了一个配置选项，让它把告警发往新的 API v2 端点，而不是默认的 v1 端点。

### Kubernetes 服务发现支持 InitContainers

新版本为 `initContainers` 增加了 Kubernetes 服务发现。这个功能的[原始请求](https://github.com/prometheus/prometheus/issues/5563)认为，抓取它们会很有用：因为它们可能含有排障信息、能帮用户发现问题，并且能提供关于初始化耗时多久的有用信息。

### WAL 记录压缩

这个功能由 [Chris Marchbanks](https://github.com/csmarchbanks) 构建，提供了用 Snappy 压缩 WAL 记录的选项，可以显著减小 WAL 的体积。

> 💡 **译注**：为什么 WAL 压缩值得单独列一条？WAL 是 Prometheus 里「写入放大」最明显的地方——每个被抓取的样本都要先追加进 WAL 才可能被读到，所以 WAL 的写入带宽和落盘体积直接决定了高负载下的磁盘压力。Snappy 的设计取舍是「解压速度优先、压缩比次之」，正好匹配 WAL 的使用模式：写入时压一次，崩溃恢复或 remote write 读取时要解压很多次，所以这里宁可少压一点也要解压快。注意它是**可选开关**而非默认开启，因为压缩会消耗额外 CPU；如果你的瓶颈是磁盘 IO 而不是 CPU，收益会很直接，反之亦然。

### 查询性能改进

我参与了这项增强，为 `HashForLabels` 和 `HashWithoutLabels` 两个函数实现了高效的迭代与查找。它避免了在迭代 label 时拷贝 slice 数据，并使用了更快的算法。我们在 Cortex 内部也用同一套查询引擎，当时就注意到这两个函数花的时间比应有的长。在我深入下去并做了优化之后，我们看到一些重查询的耗时缩短了 30%–40%。这就是一个很好的例子，说明 Cortex 的开发成果是如何作为增强回流到上游的！

### 减少 PromQL 聚合中的分配

负责这项增强的 [Thomas Jackson](https://github.com/jacksontj) 报告说，他在聚合上的基准测试显示，分配次数减少了约 5%，耗时改善了约 10%。

### remote write 分配优化

[Chris Marchbanks](https://github.com/csmarchbanks) 优化了 remote write 的分配：去掉了一个不需要的临时变量、`pendingSamples` 每个 shard 只分配一次、大幅减少发送切片的分配次数、用掩码（mask）而不是每次都把样本拷贝进一个临时切片，以及按 shard 分配 Snappy buffer 而不是每个请求都创建一个。

### 集合查找的正则匹配器

[Goutham Veeramachaneni](https://github.com/gouthamve) 和我在指导一位 [Google Summer of Code](https://summerofcode.withgoogle.com/) 学生 [Alec Wang](https://github.com/naivewong)，他做了这项针对「用正则做集合查找」的查询优化。它让 Grafana 仪表盘发出的查询变快，原因在于 Grafana 仪表盘向 Prometheus 发查询的方式。

### 修复不安全的快照

这是 [Krasi Georgiev](https://github.com/krasi-georgiev) 和 [Bartek Płotka](https://github.com/bwplotka) 的合作成果，修复了对包含 head block 的 Prometheus 做快照时的一个 bug。

## 发布说明

查看[发布说明](https://github.com/prometheus/prometheus/releases/tag/v2.11.0)以获取新功能、增强和 bug 修复的完整列表。

## 下载

前往[下载页面](https://prometheus.io/download/)获取下载链接与说明。

## 总结

- 升级前先查指标名：`prometheus_tsdb_wal_reader_corruption_errors` 改名带上了 `_total` 后缀，直接依赖旧名的告警规则和看板会静默失效——这类改名是「告警不再触发」的常见隐形原因。
- WAL 压缩（Snappy）是可选开关，本质是在磁盘 IO 与 CPU 之间换筹码，按你的实际瓶颈决定是否开启。
- 查询性能改进的来源值得记住：问题是在 Cortex 里跑同一套引擎时发现的，修好后回流上游——用下游产品当真实负载发生器，是这个生态反复奏效的模式。
- 两处收益的数字量级不同：`HashForLabels` 优化在重查询上是 30%–40%，聚合分配优化是约 5% 分配、约 10% 耗时；不要指望普通小查询也能拿到前者。
- 新增 `initContainers` 服务发现解决的是「初始化阶段无观测」的盲区，适合排查启动慢的问题，但这类容器通常生命周期极短，抓取间隔和保留策略要相应调整。
