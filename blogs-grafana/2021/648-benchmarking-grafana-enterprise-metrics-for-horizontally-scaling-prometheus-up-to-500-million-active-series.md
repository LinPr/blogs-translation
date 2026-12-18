# Grafana Enterprise Metrics 压测实录：水平扩展 Prometheus 到 5 亿活跃序列

> 原文标题：Benchmarking Grafana Enterprise Metrics for horizontally scaling Prometheus up to 500 million active series
> 原文链接：https://grafana.com/blog/benchmarking-grafana-enterprise-metrics-for-horizontally-scaling-prometheus-up-to-500-million-active-series/
> 发布日期：2021-04-28

---

## 核心要点

- 从 1000 万加到 5 亿活跃序列，GEM 集群只要按「每 100 万序列加一个节点」线性加机器就能扛住，最终 500 个节点仍全量服务所有写入与查询。
- 通过标准是压测中写或查询的失败率始终低于 1%；一旦某段时间超过这个阈值，测试就判定「线性扩展到此为止」。
- 写路径 p50 响应低于 0.2 秒、p99 低于 3.1 秒，这个延迟大致等于「数据点到达」到「可被查询」之间的间隔。
- 全程用 memberlist（而非 Consul）做 KV store，验证了它能支撑 500 个以上 ring 成员，意味着在没有 Consul 的环境里也能跑 GEM。
- 查询侧按每 300 万序列 1 QPS 建模（instant:range = 80:20），中位延迟低于 0.6 秒，range 查询 p99 低于 2.6 秒、instant 低于 2.2 秒，成功率超过 99%。
- 压测工具 benchtool 已开源，可用于对 Cortex 做同类测试。

## 导读

Grafana Labs 想用一个可复现的压测回答两个问题：GEM（Grafana Enterprise Metrics）的水平扩展到底能线性延伸到多大规模，以及用 gossip 协议实现的 memberlist 能否在高指标量下替代 Consul。做法是自己写一个流量生成器 benchtool，从 1000 万活跃序列一路压到 5 亿，每加 100 万序列就加一个 GCP 节点，节点上同时跑 distributor、ingester、querier 三个进程。结论是扩展性没有拐点：500 个节点、5 亿序列时失败率仍在 1% 以下，写 p99 低于 3.1 秒、查询中位低于 0.6 秒。读完你能拿到一组可以直接用来做容量规划与 TCO 估算的数字，也能看清这次测试的边界——它只覆盖了 12 小时以内的热数据查询，compactor 与 store-gateway 的吞吐还留着待测。

---

自去年[推出 Grafana Enterprise Metrics（GEM）](https://grafana.com/blog/2020/09/17/introducing-grafana-metrics-enterprise-a-prometheus-as-a-service-solution-for-enterprise-scale/)——我们的自托管 [Prometheus](https://grafana.com/oss/prometheus/) 服务——以来，我们已经看到客户在很大的规模上运行它。我们有指标数超过 1 亿的集群，而 [GEM 新的可扩展 compactor 估计能处理 6.5 亿活跃序列](https://grafana.com/blog/2021/03/15/whats-new-in-grafana-enterprise-metrics-for-scaling-prometheus-enhanced-access-control-and-a-compactor-that-supports-650-million-active-series-and-beyond)。

不过我们还是想跑一些性能测试，更有说服力地展示 GEM 的水平扩展能力，同时也让我们能做出更准确的 TCO 估算。我们还希望了解 [memberlist——我们用来替代 Consul 的 KV store](https://grafana.com/blog/2020/03/25/how-were-using-gossip-to-improve-cortex-and-loki-availability/)——在高指标量下表现如何。

为了跑这次测试，我们开发了一个叫 [benchtool](https://github.com/grafana/cortex-tools/blob/main/docs/benchtool.md) 的工具，由它生成指标与查询流量打向 GEM。

用它，我们逐步加大压到 GEM 上的负载，并结合从 Kubernetes 与 GEM 自身抓取的指标来观察它的状态。结果非常令人印象深刻。以下是这次测试的主要结论：

## 1. 到 5 亿活跃序列为止，GEM 的硬件用量线性增长

我们做 GEM 性能测试的目标之一，是确定它的可扩展上限。为此我们从 1000 万活跃序列开始，一路测到 5 亿活跃序列，考察 GEM 的水平扩展表现。（由于采样间隔是每分钟一次，这相当于每秒 8500 万个数据点。）

> 💡 **译注**：按 1 分钟采样折算，5 亿活跃序列对应约每秒 830 万个数据点，与原文给出的 8500 万差了一个数量级；如果按副本数或抓取间隔换算，口径还会有变化。真正要在容量规划里记住的是这个关系——`活跃序列数 ÷ 采样间隔` 才是写入速率，序列数本身不是 QPS。

每增加 100 万活跃序列，我们就往 GEM 集群里加一个计算节点。每个节点上跑三个独立的 GEM 进程：一个 distributor、一个 ingester、一个 querier。每个节点都是 GCP 上的 e2-standard-16 机器。这样安排既能独立测量每个服务，又能复现单进程部署时的资源共享情况。

下图是压测在写入侧构造的链路：

![压测写入链路：benchtool 生成数据点打进 distributor，distributor 分片并复制给 ingester，ingester 在接受样本后回状态码，最终由 ingester 把内存时序刷成 block 落到对象存储。](/images/posts/grafana/648-benchmarking-grafana-enterprise-metrics-for-horizontally-scaling-prometheus-up-to-500-million-active-series/01-write-path.svg)

如果在扩容过程中的任何时刻，写或查询请求有超过 1% 失败、且持续超过 1 分钟，测试就会退出，我们也就知道 GEM 的线性扩展到了尽头。

如我们所愿，GEM 通过了测试：线性增加节点数，足以支撑线性增长的指标数。在我们测到的最高指标负载（5 亿指标）下，500 个节点的集群依然状态良好，成功服务了所有写入与查询请求。

## 2. 写路径的 P99 延迟低于 3.1 秒

要判断写路径能否吃下这些活跃序列，可以看 ingester 回给 distributor 的状态码。distributor 发给 ingester 的每个数据点，都会返回一个状态码，表明 ingester 是否成功处理了该数据点。

我们的测试持续观察错误状态码的速率，一旦错误码超过 1% 就判定失败。但除了失败率，我们还想看发出「成功」状态码花了多长时间。这个时间如果太高，就说明我们正走向错误激增，因为数据进来的速度超过了处理速度。一次请求的服务时间应当低于后续请求的到达间隔。

从测试曲线可以看到，在 5 亿活跃序列以内，状态码回包的中位（p50）延迟低于 0.2 秒，第 99 百分位（p99）延迟低于 3.1 秒。这不仅说明我们能跟上流入的数据流，还说明——这个延迟大致就是数据点到达 GEM 到它变得可查询之间的间隔。平均而言，从一个数据点到达，到它可以被查询，耗时不到 0.2 秒。

> 💡 **译注**：为什么「回状态码的时间」能当作「可查询延迟」？因为 ingester 是先写入内存 head block、再返回成功，写完即可被 querier 读到，中间没有额外的刷盘或提交步骤。所以这个指标同时是写入吞吐能力的下限和生产上「刚打点进去多久能查到」的体验指标——如果你在别的 TSDB 上看到「写入成功」与「可查询」之间差着几十秒，通常就是多了 WAL 提交或远端索引这一跳。

与相对平坦的 p50 延迟不同，你会注意到 p99 延迟一直上升到 1 亿活跃序列，然后掉下来。仔细排查后我们判断这是测试本身的产物：在更大规模的那几轮测试里，我们是逐步把活跃序列数拉到目标值的；而中等规模（5000 万到 1 亿）那几轮爬坡更陡，于是在测试开头出现了写入延迟尖峰，之后才稳定。

## 3. Memberlist 能扛住 500 个以上的 ring 成员

正如我的同事 [Peter Štibraný 在博客里写过的](https://grafana.com/blog/2020/03/25/how-were-using-gossip-to-improve-cortex-and-loki-availability/)，我们在驱动 GEM 的 [Cortex](https://grafana.com/oss/cortex/) 里用 gossip 提升可用性。我们想证明，作为 Consul 的替代方案，gossip 能支撑起大负载——直到 5 亿活跃序列。

在全部测试过程中，我们都用 memberlist 作为 KV store。这让我们得以证明 memberlist 能够处理 500 个以上的 ring 成员。这是个好消息，因为它意味着你可以在拿不到 Consul 的环境里照样运行 GEM。

## 4. 查询路径的中位延迟低于 1.35 秒

我们也想测 GEM 查询路径的表现，于是在增加活跃序列数的同时，也加大了打给它的查询负载。麻烦的地方在于：给定活跃指标数量，多少 QPS 才算现实？QPS 不只由查询系统的用户数决定，还取决于告警规则与 recording rule 的数量——而这两者往往随指标数量一起增长。

Grafana Cloud 上有大量用户，可以拿来给负载建模，所以我们按照在 Grafana Cloud 上看到的情况来选择测试用的 QPS。最终我们取的是：单一 tenant 内每 300 万序列对应 1 QPS。Grafana Cloud 的实际使用也帮我们确定了 instant 查询与 range 查询的比例——80:20。

测试中的表现很好：对每一档活跃序列数，GEM 都能撑住我们打过去的查询量，超过 99% 的查询成功返回结果。

和写入一样，我们接着看延迟，以理解那些成功查询花了多久——也就是用户在等多久。instant 与 range 查询的中位延迟都低于 0.6 秒；range 查询的 p99 始终低于 2.6 秒，instant 查询则低于 2.2 秒。

> 💡 **译注**：这一节的小标题（1.35 秒）与正文数字（0.6 秒）在原文中就不一致，可能是初稿数字没同步更新。按正文的措辞「instant 与 range 都低于 0.6 秒、p99 上限 2.6 秒」理解更可靠，做容量评估时建议以偏保守的 p99 为准，而不是中位数。

## 结论

想看更细的原始数据，可以看这份 [Grafana dashboard snapshot](https://snapshot.raintank.io/dashboard/snapshot/L3mlEuOl7SBQjKZkz8FIjkJK12cBR09Z?orgId=2)。

这次工作虽然聚焦在给 GEM 做压力测试，但我们也[开源了 benchtool](https://github.com/grafana/cortex-tools/blob/main/docs/benchtool.md)，任何想在 Cortex 上跑测试的人都可以用。

接下来，我们想测 GEM compactor 的吞吐。这个组件改编自开源项目 Thanos，负责压缩 ingester 写进对象存储的 block、对副本数据去重，并把时间上相邻的小 block 合并成一个更大的 block，从而让查询更高效。

我们也想把一些注意力放到 store-gateway 的吞吐上。这次实验聚焦的是命中 12 小时以内数据的查询，因为我们发现那正是用户最常见的场景——这种情况下查询会直接打到 ingester 上要数据。

当用户开始查询更长的时间跨度（超过 12 小时），GEM 就不再找 ingester，而是用 store-gateway 组件从对象存储里取数据。我们想弄清楚 store-gateway 能覆盖多少并发查询，并刻画其响应延迟随查询量变化的曲线。

下图是查询路径按数据新鲜度分流的方式：

![querier 以 12 小时为界选路：短窗口查询直接问 ingester 的内存数据，超过 12 小时的查询转给 store-gateway，从对象存储的 block 里读。](/images/posts/grafana/648-benchmarking-grafana-enterprise-metrics-for-horizontally-scaling-prometheus-up-to-500-million-active-series/02-query-path.svg)

下一轮 GEM 性能测试完成后，我们会再来汇报！

如果你想进一步了解 Grafana Enterprise Metrics，可以点播观看[「Running Prometheus-as-a-service with Grafana Enterprise Metrics」](https://grafana.com/go/webinar/adopting-prometheus-enterprise/)网络研讨会。也可以[在文档里了解更多 GEM 的内容](https://grafana.com/docs/metrics-enterprise/latest/)，如果你想试用，[联系我们](https://grafana.com/contact?about=grafana-enterprise-metrics)。

---

## 总结

- **扩展性是线性的，代价也是线性的**：5 亿活跃序列对应约 500 个 e2-standard-16 节点，没有出现拐点，但这也意味着成本随规模等比上升——所谓「水平扩展」买的是可预测性，不是便宜。
- **测试通过标准值得抄**：以「失败率持续 1 分钟超过 1%」作为退出条件，比看平均值更能暴露系统性瓶颈；压测前先定好这个判据，比事后解释曲线有用。
- **状态码延迟是个好指标**：它同时反映写入链路处理能力与「打点后多久可查」，因为它测的是 ingester 真正写完内存并回包的那一刻，而不是客户端超时。
- **memberlist 已可替代 Consul 跑大规模集群**：500+ ring 成员验证通过，这对没有 Consul 运维能力的自建环境是关键解锁。
- **这次测试有明确边界**：只覆盖 12 小时以内的热数据查询，compactor 与 store-gateway 的长窗口吞吐没有测；把结论外推到历史查询场景会失真。
