# 用 Grafana Enterprise Metrics 在客户自有基础设施上把 Grafana Mimir 扩展到 5 亿活跃序列

> 原文标题：Scaling Grafana Mimir to 500 million active series on customer infrastructure with Grafana Enterprise Metrics
> 原文链接：https://grafana.com/blog/scaling-grafana-mimir-to-500-million-active-series-on-customer-infrastructure-with-grafana-enterprise-metrics/
> 发布日期：2022-05-25

---

## 核心要点

- 测试目标是单个 GEM 租户跑到 **5 亿活跃序列、每分钟 1 万次查询、持续 72 小时**，单个指标的基数最高到 500 万。
- 集群不是边测边扩的：在 3 亿阶段就直接按 5 亿铺规模——ingester / distributor / querier 各 100+ 副本、30 个 compactor、50 个 store-gateway、20 个 query-frontend。
- ingester 单实例承载 1500 万活跃序列，是常规值 150 万的 10 倍，目的是减少副本数、减轻 gossip ring 压力并加快配置滚动发布（对比 10 亿序列那次测试用的是每实例 500 万）。
- 查询报错每 2 小时准点爆发，根因是 ingester 上的 TSDB head compaction；而只有约 50% 的查询是可分片的，`irate(test_metric[5m])` 这类写法会把 500 万条序列全压到一个 querier 上。
- 两个参数解决大部分问题：把 `-query-frontend.query-sharding-total-shards` 从 72 降到 12，把 query scheduler 队列上限按 `10k qpm × 12 分片 × 2 分钟超时` 算到 24 万。
- 这套配置是压测形态，不是生产建议：生产应拆成多个租户（每租户不超过约 1000 万活跃序列），并启用 shuffle sharding 与 zone-aware replication。

## 导读

这是一篇压测复盘：一位对可扩展性要求极端苛刻的客户要求在自有基础设施上稳定承载 5 亿活跃序列两周，而 Grafana Cloud 那套托管环境不在选项里，于是团队用 Grafana Enterprise Metrics（GEM）在客户环境里复刻了一套镜像集群，从 5000 万序列一步步压到 5 亿。文章的价值不在「我们做到了」这个结论，而在三次压测各自暴露了什么：内存与磁盘怎么配、为什么要把集群提前扩到目标规模、以及那每两小时一次的报错峰到底来自哪里。最后一段关于「压测配置 ≠ 生产配置」的三条提醒，比前面的数字更值得抄走。

---

> 更新：如果你想复现本文中的压测，可以在 [GitHub 上找到 k6 脚本](https://github.com/grafana/mimir/tree/main/operations/k6)。

在 Grafana Labs，我们看到越来越多的客户在抓取数亿条活跃时间序列，他们需要一个能可靠存储并查询如此海量数据的方案。

于是在 3 月，我们[发布](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=blog&plcmt=body-txt)了新的开源 TSDB——[Grafana Mimir](https://github.com/grafana/mimir/?pg=blog&plcmt=body-txt)，号称世界上可扩展性最强、性能最好的开源时间序列数据库。我们希望在向客户开放之前，先确认跑在 [Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 之上的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 能从容支撑超大规模指标，所以 2021 年我们对 Mimir 做了大量压测，一路压到[10 亿活跃序列](https://grafana.com/blog/2022/04/08/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/?pg=scaling-grafana-mimir-to-500-million-active-series-on-customer-infrastructure-with-grafana-enterprise-metrics&plcmt=in-text)（没错，10 亿）。

我们也有机会测试同样跑在 Mimir 上的 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=blog&plcmt=body-txt) 的极限。有一位可扩展性要求极高的客户找到 Grafana Labs，希望压测持续 5 亿活跃序列并保持稳定状态两周。此前没有任何厂商能满足这位客户的要求，这给了 Grafana Labs 一个机会，以大规模 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 专家的身份与他们合作。2022 年 2 月，我们与这位 GEM 客户开会，确定了本次测试的目标：

- 5 亿活跃序列，单个指标基数最高到 500 万
- 每分钟 10,000 次查询
- 持续运行 72 小时

本文会逐阶段复盘我们如何与客户协作完成这次大规模测试，以及如何用 Grafana Enterprise Metrics 在客户的基础设施上成功扩展 Grafana Mimir。

## 第一次压测：5000 万活跃序列，每分钟 100 次查询

对这位客户来说，使用我们的云服务是被排除的选项。我们需要运行 Grafana Enterprise Metrics——基于 Grafana Mimir 的本地部署企业级指标方案。既然要用客户的云，我们决定在 AWS 上搭建一套镜像环境，用 EKS 集群复刻客户环境的配置，只是规模更小。我们从用 [Tanka](https://grafana.com/oss/tanka/?pg=blog&plcmt=body-txt) 部署 GEM 开始，先在 5000 万活跃序列上跑了一次基础压测。

为了达成第一个基准，我们决定用 [Grafana k6 Cloud](https://k6.io/cloud/) 逐步提高内部负载，同时根据 [Grafana k6](https://k6.io/) 给出的错误率与延迟结果不断微调，让集群稳定下来。*注意，我们现在提供 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=scaling-grafana-mimir-to-500-million-active-series-on-customer-infrastructure-with-grafana-enterprise-metrics&plcmt=in-text)：这是我们托管在 Grafana Cloud 上的性能测试方案。*

最终我们把 ingester 承载的活跃序列提高到常规值的 10 倍——1500 万对 150 万——以减少所需副本数。减少副本数很重要，原因有两个：它减轻了用于存放 ingester ring 的 gossip 集群压力，也缩短了把配置更新滚动到每个 ingester 的耗时。我们知道自己会一路调整 ingester 配置直到 5 亿，因此相对快速的滚动发布对高效推进至关重要。（作为参考，做 10 亿活跃序列压测时，我们的配置是每个 ingester 500 万活跃序列。）

我们成功向客户交付了第一套 Kubernetes manifest，证明我们有能力运行 5000 万活跃序列和每分钟 100 次查询。于是我们以为接下来很简单：从这里把规模乘以 10，然后 🤞……对吧？

> ### 在 GEM 上测试 Grafana Mimir 与在 Grafana Cloud 上的差异
>
> 有一点值得指出：用 GEM 扩展到 5 亿活跃序列，与用 Grafana Cloud 扩展到 10 亿活跃序列，在做法上有几处重大差异。
>
> 虽然两者技术上用的是同一个二进制，但 Grafana Cloud 有层层自动化，还有一整支 Grafana Labs 团队专职维护平台。所以在这 5 亿活跃序列的测试里，达成目标不是唯一目的。我们还想看看能多大程度让客户自己的运维团队在他们的基础设施上跑好 GEM，而客户的基础设施并不具备 Grafana Cloud 所用的全部特性。
>
> 举例来说，Grafana Cloud 有一层自研的鉴权，用来支撑计费以及把 Mimir 作为 SaaS 产品运营的其他方面。改用 GEM 后，这位客户的 5 亿活跃序列测试必须跑在 GEM 内置的鉴权之上。随着测试规模上升，我们把 GEM 的鉴权推到了极限，并发现它在缓存鉴权相关错误的方式上有个 bug。定位之后我们开发了修复，第二天就推出了新的 GEM 镜像。
>
> 最后，针对这位客户，我们与 Grafana k6 Cloud 工程团队紧密合作，对 Grafana k6 的 remote write 包做了大幅性能改进。这最终省下了可观的 infra 成本：测试的最终形态只用了 3 台底层 AWS EC2 实例，而不是最初根据既往测试估算的 12 台。

## 配置客户的 Mimir 测试集群

测试集群（原文此处附有架构图）的配置方式，是把客户基础设施上的 GEM 配置与我们内部测试集群对齐。我们放通了来自 Grafana k6 Cloud 出口 IP 的流量以便压测。最后，我们还把指标和日志发送到一个 Grafana Cloud 技术栈，这一步价值极高。如果没有把指标和日志送到 Grafana Cloud、从而获得对 GEM 的可观测性和洞察，我们不可能在客户基础设施上把测试做成功。

## 第二次压测：3 亿活跃序列，每分钟 2,000 次查询

下一个里程碑是 3 亿活跃序列、每分钟 2,000 次查询。

为此，我们先把客户侧的压测规模提到 1.5 亿活跃序列、每分钟 1,500 次查询。此时我们发现了 GEM 缓存鉴权错误方式上的那个 bug（就是上面 GEM 与 Grafana Cloud 对比框里提到的那个）。我们还上调了 ingester 内存，以及 ingester、store-gateway 和 compactor 的磁盘。

在此之前的每个压测阶段，我们都只是把客户集群扩到刚好能承受该阶段写入量。但既然 5 亿已经近在眼前，我们决定跳过中间档，在跑 3 亿活跃序列测试之前就把集群按 5 亿规模铺好。最终规模是 ingester、distributor、querier 各 100+ 个，外加 30 个 compactor、50 个 store-gateway、20 个 query-frontend。由于这次快速扩容，我们撞上了运行 ingester 和 compactor 所需 EBS 卷的 AWS 配额限制。这导致扩容被卡了两天，直到 AWS 支持团队帮忙解决。

我们还扩大了 compactor 磁盘空间，并启用了 Grafana Mimir [split-and-merge compactor](https://grafana.com/blog/2022/04/19/how-grafana-mimirs-split-and-merge-compactor-enables-scaling-metrics-to-1-billion-active-series/?pg=scaling-grafana-mimir-to-500-million-active-series-on-customer-infrastructure-with-grafana-enterprise-metrics&plcmt=in-text) 的 compaction 分片。这个组件负责把 ingester 上传的多个 TSDB block 合并成一个更大的 block。扩到这个规模以及更高，直接得益于 [split-and-merge 压缩算法](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/compactor/?pg=blog&plcmt=body-txt)。由于新算法的性能极为出色，我们几乎忘了 compactor 的存在，每次测完只是抽查一下它是否还在正常工作。

![5 亿活跃序列压测时的写入路径：k6 Cloud 压测端经 remote write 打到 distributor，由持有内存中近期样本的 ingester 承接，每 2 小时切出 TSDB block 交给 compactor 落到对象存储。](/images/posts/grafana/932-scaling-grafana-mimir-to-500-million-active-series-on-customer-infrastructure-with-grafana-enterprise-metrics/01-write-path.svg)

## 第三次压测：5 亿活跃序列，每分钟 10,000 次查询

当客户侧压测规模提到 5 亿活跃序列、每分钟 10,000 次查询时，我们一开始遇到一个奇怪的问题：少量查询持续失败，而且每 2 小时就会看到错误率大幅尖峰。

在原文的仪表盘截屏中，左侧图表里红色的凹陷就是那些失败查询的尖峰，像钟表一样每两小时出现一次。你可能还会注意到，错误率尖峰在时间上与 p99 查询延迟尖峰完全吻合。后来发现，这是 ingester 上的 TSDB head compaction 触发的。这个流程每 2 小时发生一次，把当前在内存中的样本切成一个新的 TSDB block 以便长期存储。在这段时间里，查询延迟略微升高是正常现象，尤其是那些需要从 ingester 读取近期数据的查询。

> 💡 **译注**：为什么「每 2 小时准点」是个重要线索？因为定期出现的故障通常不是随机过载，而是某个周期性后台任务。Mimir 的 ingester 每 2 小时做一次 TSDB head compaction，把内存里的样本切成 block；这个动作会争抢 CPU 与磁盘 I/O，于是 p99 延迟抬升，进而顶到网关超时，最终表现为「少量查询失败」。这也解释了为什么修法分两半：一半是降低 compaction 的冲击（把 `-blocks-storage.tsdb.head-chunks-write-queue-size` 这类实验性开关打开），另一半是让查询侧的缓冲更厚（队列容量、分片数），从而把「失败」变成「变慢但成功」。

到这里，值得更详细地说明一下所用的读测试。如前所述，我们每分钟跑 10,000 次查询。每次查询被调度执行时，k6 Cloud 测试会随机挑选若干参数，决定实际使用哪条查询。这些参数是与客户一起、基于他们对 GEM 的预期使用方式来商定的。

每个参数都有若干选项，每个选项有对应的被选中概率。例如，每条查询有 1% 的概率带上一个会返回 500 万条序列的 label selector，其余 99% 的查询使用的 label selector 只返回 1000 条序列。类似地，针对具体 PromQL 表达式、查询是 instant 还是 range、以及时间范围长度，也都定义了相应的参数。

所以这次测试的关键因素是：

1. 部分查询的基数极高
2. 所有查询都涉及最近一分钟内的数据
3. 具体 PromQL 表达式略有随机性，但意在复刻真实使用场景

带着这些信息，我们做了几处简单改动，就把错误率降到可忽略的水平。首先，我们仔细看了一下[查询分片的性能](https://grafana.com/docs/mimir/latest/operators-guide/architecture/query-sharding/?pg=scaling-grafana-mimir-to-500-million-active-series-on-customer-infrastructure-with-grafana-enterprise-metrics&plcmt=in-text)。结果发现，由于写法原因，只有约 50% 的查询是可分片的。例如 `irate(test_metric[5m])` 就不可分片。对于高基数查询，这会真的返回 500 万条不同的结果序列。执行慢并不意外，因为在产出结果之前，必须把巨量数据装进单个 querier pod。

下面这张图把读取路径上各组件的位置画出来——查询分片就发生在 query-frontend：

![读取路径：query-frontend 把一条查询按 label 取值集合拆成若干分片，交给 query-scheduler 排队，再由 querier 并行执行、必要时回 store-gateway 取长期数据块。](/images/posts/grafana/932-scaling-grafana-mimir-to-500-million-active-series-on-customer-infrastructure-with-grafana-enterprise-metrics/02-query-path.svg)

修复很直接：实践中，即便是极高基数的查询，在可视化之前通常也会先按某个低基数标签聚合。我们把查询改写成 `sum by (label_with_50_values) (irate(test_metric[5m]))`。这样返回的不再是 500 万条不同结果，而只有 50 条，尽管仍然要处理 `test_metric` 下的全部数据。现在 GEM 可以把这条查询高效地分片到多个 querier pod 上并行执行，查询延迟因此大幅改善。

下图对比了两种写法的差别：

![左：不可分片的 irate 查询会把 500 万条序列压进单个 querier；右：加一层 sum by 聚合后结果只剩 50 条，可以扇出到多个 querier 并行执行。](/images/posts/grafana/932-scaling-grafana-mimir-to-500-million-active-series-on-customer-infrastructure-with-grafana-enterprise-metrics/03-query-sharding.svg)

第二，我们注意到有些查询被拆成了过多分片，对于只有 1000 条序列这类简单查询来说纯属额外开销。为此我们把 `-query-frontend.query-sharding-total-shards` 从 72 降到 12。这大幅减少了 ingester 需要处理的请求数，而查询延迟并没有明显变差。

最后，重新审视 query scheduler 的行为之后，我们大幅提高了 query scheduler 队列上限，让系统在这些临时延迟尖峰期间多一点缓冲。我们计算了在网关超时时间内预期会执行的分片查询最大数量，算法是（每分钟 1 万次查询 × 每条查询 12 个分片 × 2 分钟超时），得出队列上限为 24 万。

做完这些改动之后，仪表盘呈现的完全是另一幅景象。虽然在 TSDB head compaction 期间延迟依然会尖峰，但已经没有任何查询失败。查询只是在 query scheduler 里排队，然后尽快被处理。

最后补充一点：GEM 里已经有一个[实验性特性](https://grafana.com/blog/2022/04/08/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/?pg=scaling-grafana-mimir-to-500-million-active-series-on-customer-infrastructure-with-grafana-enterprise-metrics&plcmt=in-text#ingester-disk-io-operations-distribution)可以彻底消除 head compaction 带来的延迟尖峰，通过 `-blocks-storage.tsdb.head-chunks-write-queue-size` 标志启用。本次测试我们没有开启它，因为我们仍在收集它在 Grafana Cloud 中真实表现的数据，而且我们通常不向本地部署客户推荐实验性特性。

## 最后一轮压测：采样写入速率骤增

到这个阶段，我们已经成功证明了 GEM 具备扩展到 5 亿活跃序列的能力，并且没有看到任何会阻止继续扩展的重大问题。客户要求我们再跑一次测试，验证一个特定场景：如果在很短时间内向 GEM 添加数百万条活跃序列，会发生什么？

我们一起设计了下面这个测试场景，用来展示 GEM 应对该场景的能力：

1. 发送 4 亿活跃序列，持续 1 小时
2. 在 1 分钟内爬升到 5 亿活跃序列
3. 发送 5 亿活跃序列，持续 1 小时
4. 在 1 分钟内回落到 4 亿活跃序列
5. 发送 4 亿活跃序列，持续 1 小时
6. 整个 3 小时期间保持每分钟 1 万次查询

我们对 k6 Cloud 测试脚本做了些改动，增加了按任意时间区间爬升和回落的能力。我们在周五下午早些时候启动这最后一轮测试，到周末就有了结果：GEM 表现完美。新增的 1 亿活跃序列被均匀分配到各个 ingester 上，并在数据停止到达后的下一次 head compaction 中被清理掉。

## 最终的资源分配

最终，整个集群的规模如下（原文此处以一张资源总表截图呈现）：

- ingester、distributor、querier：各 100+ 个
- compactor：30 个
- store-gateway：50 个
- query-frontend：20 个

## 结论

需要注意，这次测试是针对 GEM 架构的压测，这里的配置与推荐的生产环境配置之间存在几处明显差异：

1. 这次测试完全跑在单个 GEM 租户里。我们建议把用量拆分到多个租户，理想情况下单个租户不超过约 1000 万活跃序列。
2. 在多租户环境下，我们建议启用 [shuffle sharding](https://grafana.com/docs/mimir/latest/operators-guide/configuring/configuring-shuffle-sharding/?pg=scaling-grafana-mimir-to-500-million-active-series-on-customer-infrastructure-with-grafana-enterprise-metrics&plcmt=in-text)。这可以避免某个租户因配置错误、恶意行为等原因给其他租户造成故障。
3. 我们建议启用 [zone-aware replication](https://grafana.com/docs/mimir/latest/operators-guide/configuring/configuring-zone-aware-replication/?pg=scaling-grafana-mimir-to-500-million-active-series-on-customer-infrastructure-with-grafana-enterprise-metrics&plcmt=in-text)。它能通过 [Grafana Rollout Operator](https://github.com/grafana/rollout-operator) 加快滚动发布，也能避免某个可用区故障导致 GEM 不可用。

最终我们证明，Grafana Enterprise Metrics 能帮助客户把指标扩展到 5 亿活跃序列甚至更高，同时提供本地部署方案，让你在既有基础设施里工作并自己掌握数据。想进一步了解 Grafana Enterprise Metrics，可以[向我们的团队索取演示或更多信息](https://grafana.com/contact/?pg=blog&plcmt=body-txt)。

如果没有 Grafana k6——这款由斯德哥尔摩初创公司 k6 打造的现代开源压测工具（[Grafana Labs 于 2021 年收购了它](https://grafana.com/about/press/2021/06/17/grafana-labs-brings-modern-open-source-load-testing-to-observability-with-acquisition-of-k6/?pg=scaling-grafana-mimir-to-500-million-active-series-on-customer-infrastructure-with-grafana-enterprise-metrics&plcmt=in-text)）——我们不可能摸清 Grafana Mimir 与 Grafana Enterprise Metrics 的能力边界。想了解如何在你的组织内部署 Grafana k6 做压测，请[联系我们的 Grafana k6 团队](https://go2.grafana.com/k6-contact.html?pg=scaling-grafana-mimir-to-500-million-active-series-on-customer-infrastructure-with-grafana-enterprise-metrics&plcmt=in-text)。

## 总结

- **先铺规模，再压负载。** 团队在 3 亿阶段就把集群按 5 亿铺满，而不是边测边扩。代价是撞上 AWS EBS 配额、被卡了两天；收益是后续所有测试都在同一个稳定拓扑上跑，指标可比。压测里「环境稳定」比「节省资源」重要得多。
- **ingester 靠「大实例少副本」换效率。** 单实例 1500 万活跃序列（常规值 10 倍）减少了副本数，从而减轻 gossip ring 压力、加快配置滚动，这对一个要反复调参的压测来说是关键的前置条件。注意这不是生产默认值——10 亿序列那次测试反而只用每实例 500 万。
- **可分片性是查询写法决定的，不是集群决定的。** `irate(test_metric[5m])` 不可分片，5M 条结果只能挤在一个 querier 里算；加一层 `sum by (...)` 后结果降到 50 条，才谈得上扇出。而分片数也不是越大越好：简单查询用 72 个分片纯属浪费，降到 12 反而整体更快。
- **排队比失败好。** 面对每 2 小时一次的 head compaction 延迟尖峰，正确做法不是消除尖峰，而是把队列容量算够（24 万），让查询在 scheduler 里等而不是被网关超时打断。
- **压测配置不等于生产配置。** 单租户 5 亿只是验证架构上限；生产应当拆租户（每租户 ≤ 约 1000 万活跃序列）、开 shuffle sharding 隔故障、开 zone-aware replication 抗可用区故障。

一句话概括：5 亿活跃序列靠的不是某个神奇参数，而是「按峰值铺拓扑 + 把查询改写成可聚合形式 + 给排队留足容量」这三件朴素的事。
