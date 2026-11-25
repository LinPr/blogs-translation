# 流式 vs. 批式：用 M3 和 Thanos 做实时聚合

> 原文标题：Stream vs. Batch: Leveraging M3 and Thanos for real-time aggregation
> 原文链接：https://www.cncf.io/blog/2021/12/14/stream-vs-batch-leveraging-m3-and-thanos-for-real-time-aggregation/
> 发布日期：2021-12-14
> 原文作者：Gibbs Cullen

---

## 核心要点

- 高基数指标（跨所有 pod 与标签共 60,000 条 time series）查询一次要 20 秒；只按 `container name` 和 `namespace` 两个标签、以 1 分钟间隔预计算 sum 后，series 数量降到约 200 条，查询 0.4 秒返回。
- 流式聚合在写入路径的内存里完成，聚合结果写进 TSDB 之前就已是最终形态，因此立即可查；批式聚合从 TSDB 读回原始数据、算完再写回，适合量大但不要求即时。
- M3 用 roll-up rules：由 M3 Coordinator（部分场景再加 M3 Aggregator）在写入前把多条序列聚合并重组成 counter、histogram 或 gauge，原始数据可以丢弃，查询压力因此大幅下降。
- Thanos 靠 Sidecar + Querier + Ruler 执行 Prometheus recording rules，完全兼容任意 PromQL，代价是多一轮「读回—计算—写回」的网络开销。
- 取舍很明确：M3 能撑更多告警与 recording rules，但运维更复杂且不支持任意 PromQL；Thanos 运维简单、PromQL 完全兼容，但资源消耗大，大查询还可能错过 recording rule 的求值区间，造成数据点缺失。

## 导读

这篇文章回答的是「大规模 metrics 监控下，指标聚合应该放在写入路径上还是查询之后」。作者以 KubeCon North America 2021 的分场演讲为线索，先说明聚合为什么能同时改善查询延迟与资源占用，再把两种实现路径拆开：M3 的流式（在 ingest 路径的内存中聚合）与 Thanos 的批式（读回原始数据、按 recording rules 预计算、写回对象存储）。文章按组件把两条链路讲了一遍，最后逐项对比 pros / cons，给出选型依据。读完你能判断自己该在 Collector 侧做流式 roll-up，还是继续用 Prometheus recording rules 的批式路线，也能预判各自的运维成本。

---

## KubeCon North America 2021：分场演讲回顾

我在今年的 KubeCon North America 上做了一场分场演讲，题为 [Stream vs. Batch: Leveraging M3 and Thanos for Real-Time Aggregation](https://sched.co/lV29)。本文是这场演讲中所讨论主题与概念的回顾。完整的演讲录像见我们的 KubeCon North America [活动页](https://chronosphere.io/learn/chronosphere-at-kubecon-north-america-2021/)。

## 为什么实时场景需要聚合

当监控流程的目标是尽量缩短故障检测时间（time to detect）时，实时洞察对于维持云原生应用的可靠性至关重要。但在规模上来之后，监控业务关键型应用会变得很困难。怎样才能一边继续处理海量实时数据，一边保住有价值的洞察？聚合就是这里的解法。

举演讲中用到的例子：查询一个高基数指标（例如 CPU 使用率）时，由于要跨所有 pod 与标签抓取 60,000 条 time series，查询耗时可以达到 20 秒。

然而在多数 metrics 监控场景中，你并不需要按 pod 或按标签维度去看指标，一个聚合视图就足以判断系统整体的运行状况。仍以上面的例子来说，如果只按两个标签（例如 container name 与 namespace）聚合，以 1 分钟间隔预计算 sum，查询结果就变成实时的（0.4 秒），series 数量也降到约 200 条。

> 💡 **译注**：延迟从 20 秒掉到 0.4 秒，靠的不是更快的查询引擎，而是把「聚合」从查询期挪到写入期。代价落在哪里，决定了后面流式与批式的分野：查询期的成本与扫描的 series 数成正比，而且每来一次查询就要付一次；写入期的成本只付一次，之后所有查询都读那份已经压扁的结果。所以聚合省下的不只是延迟，还有反复扫描的 CPU 与内存。

## 流式聚合 vs. 批式聚合

理解了聚合对查询性能和实时性的价值之后，还需要知道 metrics 聚合的两种主要路径——流式（stream）与批式（batch）。

- 流式聚合下，metrics 数据持续流入，聚合在流式写入路径的内存中完成，算完才把结果写入时序数据库（TSDB）。因为是在实时聚合，流式聚合通常面向「必须立刻拿到」的信息。
- 批式聚合下，数据先随着时间累积，聚合时从 TSDB 读出原始 metrics，算完再把聚合后的 metrics 写回。因为聚合是按批次、隔一段时间做的，批式聚合通常面向「量大但不时间敏感」的信息。

下图是两条路径的差别：

{{< figure src="/images/posts/cncf/172-stream-vs-batch-leveraging-m3-and-thanos-for-real-time-aggregation/01-stream-vs-batch.svg" caption="流式聚合在写入路径的内存里先算后写，写进 TSDB 的只有聚合结果；批式聚合先落原始数据，再由 recording rules 读回、计算、写回第二份序列。" >}}

## M3 与 Thanos 的聚合实现

M3 和 Thanos 各有自己的流式与批式聚合做法，而两者的思路都源自 Prometheus 通过 recording rules 做聚合的方式。[Prometheus recording rules](https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/) 允许把频繁使用或计算昂贵的查询预先算好，再把聚合后的 metrics 存回 TSDB。它们以单个进程的形式在内存中按固定间隔执行与预计算，因此对仪表盘尤其有用。但在大规模 metrics 监控下，你通常会超出一台 Prometheus 实例的容量，转而使用 M3、Thanos、Cortex 这类 Prometheus 远程存储方案。

### 用 M3 做流式聚合

[M3](https://m3db.io/) 是一个开源的 metrics 引擎，由四个主要组件构成：

- [M3DB](https://m3db.io/docs/architecture/m3db/overview/) —— 分布式、自研的 TSDB
- [M3 Coordinator](https://m3db.io/docs/architecture/m3coordinator/) —— 优化过的写入与降采样层
- [M3 Aggregator](https://m3db.io/docs/architecture/m3aggregator/overview/) —— 流式聚合层（可选，视场景而定）
- [M3 Query](https://m3db.io/docs/architecture/m3query/overview/) —— 分布式查询引擎

M3 的聚合走 roll-up rules：按固定间隔、跨多条 time series 做聚合，执行者是 M3 Coordinator，部分场景下还会用到 M3 Aggregator。在把新聚合出的序列写入 M3DB 之前，M3 Coordinator 会把该序列重新表达成 counter、histogram 或 gauge 指标——这三者都与 PromQL 兼容（关于 Prometheus 主要指标类型的更多内容，见[我们这篇博客](https://chronosphere.io/learn/an-introduction-to-the-four-primary-types-of-prometheus-metrics/)）。由于聚合是在写入路径的内存中完成的，聚合后的 metrics 立刻就能用 M3 查询。

下图是 M3 流式聚合的简化架构：

{{< figure src="/images/posts/cncf/172-stream-vs-batch-leveraging-m3-and-thanos-for-real-time-aggregation/02-m3-stream.svg" caption="M3 流式聚合：Coordinator 在写入路径上按 roll-up rules 聚合多条序列，重组为 counter/histogram/gauge 后才落 M3DB，原始数据可直接丢弃。" >}}

### 用 Thanos 做批式聚合

与 M3 类似，[Thanos](https://thanos.io/) 也是一个开源的 metrics 监控方案。它的主要组件包括：

- [Store / Store API](https://thanos.io/tip/components/store.md/) —— 对象存储的网关
- [Querier](https://thanos.io/tip/components/query.md/) —— 可水平扩展、无状态的查询、聚合与去重层
- [Sidecar](https://thanos.io/tip/components/sidecar.md/) —— 通过 remote write/read 代理 Prometheus
- [Compactor](https://thanos.io/tip/components/compact.md/) —— 降采样与 block 压实层
- [Ruler](https://thanos.io/tip/components/rule.md/) —— 执行 Prometheus 的 recording rules 与 alerting rules

在 [Thanos sidecar 部署](https://thanos.io/v0.4/components/sidecar/)模式下，Prometheus 抓取到的 metrics 存储在各台 Prometheus 实例本地。Thanos 查询层则通过 sidecar 从这些实例拉取数据，再对 metrics 做聚合与去重。这些 metrics 在 querier 内部处理完之后，查询结果就能展示在仪表盘（例如 Grafana）上。不过对于规模更大的查询、尤其是需要定期执行的查询，querier 可以由 ruler 通知，去对已采集的 metrics 执行 Prometheus recording rules。规则求值完成后，ruler 会把新聚合出的 time series 送到 Thanos 对象存储（例如 S3），供查询和/或长期存储使用。

下图是 Thanos 批式聚合的简化架构：

{{< figure src="/images/posts/cncf/172-stream-vs-batch-leveraging-m3-and-thanos-for-real-time-aggregation/03-thanos-batch.svg" caption="Thanos 批式聚合：Querier 通过 sidecar 读回原始 block，Ruler 按 recording rules 求值后把聚合结果写进对象存储，查询与写入是两轮独立的网络往返。" >}}

## 怎么选：两种路径的优劣

下面来看这两种做法各自的收益与代价——流式（M3）与批式（Thanos）——以及它们相互之间的对比。

**M3 优点：** 在 M3 中，metrics 在写入路径的内存里完成聚合，因此立即可查。此外借助 roll-up rules，只有聚合后的 metrics 需要持久化到 M3DB，其余原始数据都可以丢弃。由于减轻了 M3DB 的查询负担，你能扩展到更多数量的告警与 recording rules。

**M3 缺点：** 在代价方面，与 Thanos 相比 M3 的聚合在运维和部署上更复杂。它也不支持任意 PromQL，而是把聚合后的 metrics 重新表达成 counter、histogram 和 gauge。

**Thanos 优点：** 与 M3 相比，Thanos 运维更简单，扩缩容时尤其明显。它还与 PromQL 完全兼容，因此可以执行任意 PromQL 查询，并通过 Prometheus recording rules 做聚合。

**Thanos 缺点：** 在代价方面，相比流式聚合，Thanos 的聚合多了一步：你需要通过网络重新查询、读取、再把 metrics 写入存储。这会带来较大的资源消耗，也会让查询变慢。由于聚合是在查询层之上执行的，规模较大的查询可能要花较长时间从每台 Prometheus 实例请求 metrics，某些情况下还会因为错过 recording rules 设定的区间而漏掉数据点。

> 💡 **译注**：最后这条「漏数据点」是批式聚合最容易被低估的坑。recording rule 在固定时间窗上求值，比如每 1 分钟算一次过去 1 分钟的 sum。如果某次求值因为读原始 block 太慢、或者上一轮还没跑完就被跳过，这个窗就再也不会被覆盖——补算不会发生，缺口永久留在聚合序列里。流式聚合反而没有这个问题，因为它在数据流过时就地累加，不存在「回读历史」这一步。所以选批式路线时，recording rule 的求值耗时与 `evaluation_interval` 之间的余量要留够。

## 小结

聚焦 M3 与 Thanos，我们得以比较大规模 metrics 监控下流式处理与批式处理各自的主要收益与代价。想进一步了解的话，可以看[完整演讲录像](https://chronosphere.io/learn/chronosphere-at-kubecon-north-america-2021/)，或查阅 [M3](https://m3db.io/) 与 [Thanos](https://thanos.io/) 的文档。

Chronosphere 是唯一能让你重新掌握主动权的可观测性平台：它驯服失控的数据增长与云原生复杂度，带来更高的业务信心。了解更多请访问 <https://chronosphere.io/> 或[预约演示](https://chronosphere.io/#request-a-demo-modal)。

---

## 总结

- **聚合的本质是把成本从查询期搬到写入期。** 60,000 条 series、20 秒的查询，压成 200 条 series、0.4 秒，省下的是每次查询都要重复付的扫描开销；判定标准不是「能不能聚合」，而是「聚合结果需要多新」。
- **流式聚合适合「马上要」的数据，批式适合「量大但不急」的数据。** 前者在 ingest 路径的内存里算，写完即可查；后者读回原始数据再算再写，天然有一轮延迟，也天然多一份存储。
- **M3 的边界是 PromQL 表达力。** 聚合结果必须重新表达成 counter / histogram / gauge 才能被 PromQL 消费，所以它不支持任意查询；换来的是能丢原始数据、能撑更多告警与 recording rules。运维复杂度是这个选择的学费。
- **Thanos 的边界是「多一轮网络往返」。** 完全兼容 PromQL、扩缩容简单是它的优势；资源开销大、大查询慢、可能错过 recording rule 求值区间导致数据点缺失，是它的代价。
- **两者不是互斥的产品选型，而是两种数据路径。** 真正要决定的顺序是：先在 Prometheus recording rules 这一层想清楚聚合粒度（标签集与间隔），再决定这份聚合放在写入路径还是查询之后。
- 一句话概括：想实时就看写入路径，想灵活就留在查询之后，别指望一套配置同时拿满两者。
