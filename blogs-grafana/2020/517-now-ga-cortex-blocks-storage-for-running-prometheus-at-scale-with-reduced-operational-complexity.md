# 现已 GA：Cortex blocks 存储，让 Prometheus 大规模运行同时降低运维复杂度

> 原文标题：Now GA: Cortex blocks storage for running Prometheus at scale with reduced operational complexity
> 原文链接：https://grafana.com/blog/now-ga-cortex-blocks-storage-for-running-prometheus-at-scale-with-reduced-operational-complexity/
> 发布日期：2020-10-07

---

## 核心要点

- Cortex 1.4.0 中，新的 blocks 存储引擎结束实验阶段，正式标记为 GA（Generally Available）。
- blocks 存储去掉了「用 NoSQL 数据库存序列索引」这个依赖，所有摄入的序列只落在对象存储（S3、GCS、Azure Blob）上，且不牺牲可靠性、可扩展性与性能。
- 成本收益来自存储介质本身：NoSQL 数据库的运维成本远高于对象存储，无论自建还是买托管都一样。
- 整体架构没变，只新增两个组件：`store-gateway` 与 `compactor`。
- Grafana Labs 已把 blocks 存储跑在生产三个月，正在完成所有生产集群从 chunks 到 blocks 的迁移。
- 1.4.0 同时带来：Cassandra GA、Redis sentinel / cluster 缓存后端、ruler 与 alertmanager 大幅改进、store-gateway 支持 shuffle-sharding。

## 导读

这篇是 Cortex 1.4.0 的发布公告，回答的是「blocks 存储到底值不值得迁」这个问题。结论很明确：blocks 引擎在这一版正式 GA，它把 Cortex 从「必须额外维护一套 NoSQL 索引库」变成「只需要对象存储」，从而在架构不变的前提下砍掉一整类运维负担与成本。文章很短，但把三件事说清楚了——新增的两个组件叫什么、GA 的依据是什么（Grafana Labs 自己跑了三个月生产）、以及 1.4.0 里同时落地的其它改动。读完你能判断这次升级对自建 Cortex 的团队意味着什么，以及迁移的参照系在哪里。

---

我们刚刚[发布了 Cortex 1.4.0](https://github.com/cortexproject/cortex/releases/tag/v1.4.0)，这是 2020 年最重要的版本之一。最大的头条是：新的 blocks 存储引擎已走出实验阶段，现在被标记为 Generally Available。

[blocks 存储的目标是降低大规模运行 Cortex 集群的运维复杂度与成本](https://grafana.com/blog/2020/07/29/how-blocks-storage-in-cortex-reduces-operational-complexity-for-running-prometheus-at-massive-scale/)。具体来说，它消除了「必须用 NoSQL 数据库存序列索引」这个依赖，只依赖对象存储（例如 S3、GCS 或 Azure Blob Storage）来存放所有摄入的序列，同时不牺牲可靠性、可扩展性和性能。去掉这个依赖应当能显著降低运行 Cortex 的成本，因为相比对象存储，NoSQL 数据库的运维成本相当高——不管你是付钱让云厂商托管，还是在自建机房跑。

在 blocks 存储模式下，Cortex 的架构长这样：

![blocks 存储模式下的 Cortex：写路径仍经 distributor → ingester，读路径由 store-gateway 代理对象存储中的 block，compactor 在后台合并 block；外部 NoSQL 索引库被整体移除。](/images/posts/grafana/517-now-ga-cortex-blocks-storage-for-running-prometheus-at-scale-with-reduced-operational-complexity/01-blocks-arch.svg)


如果你熟悉 Cortex，会注意到整体架构没有变化，只是新增了两个服务：`store-gateway` 和 `compactor`。

> 💡 **译注**：这两个新组件正好对应「不再用 NoSQL 索引」之后留下的两个空缺。`store-gateway` 补的是「查询时如何快速定位到该读哪个 block」——它把 block 的索引（symbol table、postings）缓存在本地磁盘，Series 查询先问它，避免每次都去对象存储里翻整块数据；`compactor` 补的是「对象存储没有后台合并」这件事——TSDB block 需要不断把小块合成大块、执行保留期删除与去重，以前这些由 ingester 顺带完成，现在必须有个独立进程按租户周期性扫描 bucket。换句话说，blocks 存储省掉的是外部数据库，代价是把两项原本隐含的工作显式化了。

在把 blocks 存储成功跑在生产环境三个月之后，Grafana Labs 目前正在完成所有生产集群从 chunks 到 blocks 存储的迁移。关于[我们在 Grafana Labs 使用 blocks 存储的经验](https://grafana.com/blog/2020/08/12/scaling-prometheus-how-were-pushing-cortex-blocks-storage-to-its-limit-and-beyond/)，可以读这篇博客。

Cortex 1.4.0 里其它值得注意的进展包括：

- Cassandra 标记为 GA。
- Redis 缓存后端新增对 Redis sentinel 与 Redis cluster 的支持。
- ruler 与 alertmanager 有大幅改进。
- store-gateway 的 block 分片引入了 shuffle-sharding 支持。它允许把租户的 block 分散到 store-gateway 实例的一个子集上，从而限制任何单个租户的工作负载可能带来的影响范围。关于 shuffle-sharding 的更多内容会在下个版本里讲。

详情请阅读 [Cortex 1.4.0 发布说明](https://github.com/cortexproject/cortex/releases/tag/v1.4.0)。

最后，我们[最近发布](https://grafana.com/about/press/2020-09-17-grafana-metrics-enterprise/)的商业产品 [Grafana Metrics Enterprise](https://grafana.com/products/metrics-enterprise/) 在 Cortex 之上加了一些很好的企业特性，它自带完整的上游 Cortex，因此自然会在未来的版本里包含这些新改动。

---

## 总结

- **GA 的含义是「可以迁了」，不是「不用管了」**：blocks 引擎在 1.4.0 摘掉 experimental 标签，而且有 Grafana Labs 三个月生产运行与全量迁移作为依据，这是这次发布最实在的信号。
- **省的是一整类基础设施**：NoSQL 索引库从架构里消失，剩下对象存储这一种持久化介质；成本差异来自介质本身，而不是靠调优参数省出来的。
- **架构没变，但组件多了两个**：`store-gateway` 负责查询时的索引定位与缓存，`compactor` 负责 block 合并与保留期清理。运维清单要相应加上这两项的容量与健康度监控。
- **shuffle-sharding 是隔离手段**：把租户 block 限制在 store-gateway 子集上，防的是「一个吵闹的租户拖垮所有查询」；1.4.0 只做到 store-gateway 这一层，完整方案留到下个版本。
- **商业版跟随上游**：Grafana Metrics Enterprise 自带完整上游 Cortex，因此这些改动会在其后续版本中出现，不必单独等待。
- 一句话：Cortex 用「只依赖对象存储」换掉了「必须维护 NoSQL」，代价是把 block 生命周期管理显式交给了 `compactor`。
