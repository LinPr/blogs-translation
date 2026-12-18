# Grafana Cloud 客户从托管 Prometheus 服务中获得的三大收益

> 原文标题：The 3 major benefits that Grafana Cloud customers get from our hosted Prometheus service
> 原文链接：https://grafana.com/blog/the-3-major-benefits-that-grafana-cloud-customers-get-from-our-hosted-prometheus-service/
> 发布日期：2021-02-19

---

## 核心要点

- Grafana Cloud 托管 Prometheus 保留 **13 个月**数据，对查询做高度并行化与缓存，能让数百条跨越数月区间的查询在亚秒级返回。
- 自建 Prometheus 要长期留存数据，就得在单机与高可用（HA）之间做工程取舍，还要自己承担备份恢复等生命周期管理成本。
- 按数据中心分片的 Prometheus 想算「全局 P99 延迟」「全局 QPS」，在 OSS 里只能靠 federation 拼，规模一大就很难维护；托管服务给的是一个统一查询端点。
- 采集侧仍需本地的 Prometheus 或 Grafana Agent，但可以把本地 retention 压到**几小时**，只当故障时的兜底数据。
- 托管服务底层是 Cortex，与 Grafana Enterprise Metrics 同源；本地告警在网络故障时比云端告警更可靠，但多数客户并不需要这个级别的保障。

## 导读

这篇文章回答的是社区里一个很具体的疑问：既然指标还是得靠自己这边跑 Prometheus 抓，那 Grafana Cloud 的托管 Prometheus 到底值在哪？作者的答案是三条——可伸缩的查询与存储、跨集群的全局视图、以及带 SLA 的可靠性，它们把「长期存储、跨集群聚合、系统自身的高可用」这三件最耗人的事接了过去。读完你会清楚本地采集与云端存储的职责边界在哪、什么情况下保留一个小 retention 的本地 Prometheus 仍然划算，以及 federation 方案在大规模下为什么会变难维护。

---

[Grafana Cloud](https://grafana.com/products/cloud/?pg=the-3-major-benefits-that-grafana-cloud-customers-get-from-our-hosted-prometheus-service&plcmt=in-text) 是获得可观测性所需一切的最省事方式：指标用 [Prometheus](https://grafana.com/oss/prometheus/?pg=the-3-major-benefits-that-grafana-cloud-customers-get-from-our-hosted-prometheus-service&plcmt=in-text) 和 [Graphite](https://grafana.com/oss/graphite/?pg=the-3-major-benefits-that-grafana-cloud-customers-get-from-our-hosted-prometheus-service&plcmt=in-text)，日志用 [Loki](https://grafana.com/oss/loki/?pg=the-3-major-benefits-that-grafana-cloud-customers-get-from-our-hosted-prometheus-service&plcmt=in-text)，链路追踪用 [Tempo](https://grafana.com/oss/tempo/?pg=the-3-major-benefits-that-grafana-cloud-customers-get-from-our-hosted-prometheus-service&plcmt=in-text)，全部集成在 Grafana 内部，由 Grafana Labs 团队托管。从零到漂亮的图、有洞察的日志、预配置好的告警，只要几分钟。Grafana Cloud 用现代分布式系统的技术构建，能随你的应用和基础设施一起成长，轻松扩展到 1 亿以上的指标量。

最近，我们的某个社区板块上[出现了一个问题](https://community.grafana.com/t/whats-the-point-of-grafana-cloud-prometheus/42061?pg=the-3-major-benefits-that-grafana-cloud-customers-get-from-our-hosted-prometheus-service&plcmt=in-text)，问的是 Grafana Cloud 托管 Prometheus 服务的意义何在——既然抓指标还得用 Prometheus，它凭什么有价值？

这种不确定感来自一个事实：要把指标送进 Grafana Cloud，你需要[配置 Prometheus](https://grafana.com/docs/grafana-cloud/metrics/prometheus/?pg=the-3-major-benefits-that-grafana-cloud-customers-get-from-our-hosted-prometheus-service&plcmt=in-text)，或者用 [Grafana Agent](https://github.com/grafana/agent)（很快还会有 Prometheus Agent）。SaaS 不就应该**减少**你自己集群里跑的东西吗？

从我同 Grafana Cloud 客户交流的经验看，主要有三个原因，让 Grafana Cloud 的收益远远盖过这一个顾虑：

## 可伸缩的查询与存储，而且是服务化的

Grafana Cloud 对查询做了高度并行化并加了缓存，同时保存 13 个月的数据。这个服务能同时回答数百条查询——其中很多横跨数月的数据——而延迟保持在亚秒级。

你当然也可以在 Prometheus 里存上几年的数据，但大概率要为此做工程上的取舍：单节点还是高可用（HA）运行，可能还要加上 federation。这些长期存活的 Prometheus 实例需要常规的生命周期管理，包括备份与恢复。对小型、独立的团队来说这没问题，但它终究是一项整体成本。

用 Grafana Cloud，这些都由我们替你处理。另外它构建在 [Cortex](https://github.com/cortexproject/cortex/) 之上，而 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=the-3-major-benefits-that-grafana-cloud-customers-get-from-our-hosted-prometheus-service&plcmt=in-text)（我们的 Prometheus-as-a-Service 产品）同样由 Cortex 驱动。

> 💡 **译注**：Cortex 解决的是「单机 Prometheus 存不下、也查不快」这个结构性限制。它把时序数据切成 block 落到对象存储，查询时由 querier 从多个 store-gateway 并行拉取片段再合并，因此才谈得上「13 个月 + 亚秒级 + 数百条并发查询」。这也是为什么托管方案的卖点不是「帮你跑一个 Prometheus」，而是「换掉 Prometheus 的单机存储与查询模型」——本地那个 Prometheus 只负责采集，存储和查询的能力边界完全不同。

## 全局视图

Prometheus 单节点模型的另一个问题是：来自不同 Prometheus 服务器的数据怎么合并。

最典型的场景是你按最佳实践为每个数据中心跑一个 Prometheus，然后需要跨这些 Prometheus 做聚合。比如：我的全局 P99 延迟是多少？全局每秒请求数是多少？在 OSS 里这可以用 federation 实现，但要配对它并不容易，规模一大就变成一件麻烦事。如果你为了让 Prometheus 具备冗余而部署了 HA 对，这件事会更麻烦。

这又是一件 Grafana Cloud 替你接过去的事：它给你一个统一端点，让你查询自己的全部数据——不管那是几亿条序列。

## 可靠性与性能的省心程度

我们有严格的服务级别协议（SLA），整个系统以完全 HA 的方式构建，这意味着即使规模很大、或者你的集群出现故障，你也可以确信监控系统仍然在运行并负责告警。有些人更愿意依赖**我们**，而不是在本地跑一堆吃资源的 Prometheus 服务器。用托管 Prometheus 让他们可以只给本地 Prometheus 设几个小时的 retention，本地那台机器也就更好养。

如果已经有托管服务，为什么还要在本地跑 Prometheus？这个疑问很合理。你总得有东西去采集数据，而在我们做出 [Grafana Agent](https://github.com/grafana/agent/) 之前（这是我们社区成员 [@wlargou](https://community.grafana.com/u/wlargou?pg=the-3-major-benefits-that-grafana-cloud-customers-get-from-our-hosted-prometheus-service&plcmt=in-text) 在回答最初那个问题时推荐的好方案），Prometheus 是唯一的办法。现在你可以装 Agent，由它采集数据并发送到 Grafana Cloud。

我们还围绕 Agent 与 Grafana Cloud 做了[一整套 integrations](https://grafana.com/docs/grafana-cloud/integrations/?pg=the-3-major-benefits-that-grafana-cloud-customers-get-from-our-hosted-prometheus-service&plcmt=in-text)，帮你非常轻松地监控市面上最流行的那些系统，并为它们提供一套默认的强力 dashboard 和告警。我们的 integration 列表一直在扩充，[借助 Grafana Cloud，你可以更快地把 Prometheus 跑起来](https://grafana.com/blog/2021/01/13/how-to-get-started-quickly-with-metrics-logs-and-traces-using-grafana-cloud-integrations/?pg=the-3-major-benefits-that-grafana-cloud-customers-get-from-our-hosted-prometheus-service&plcmt=in-text)。

仍然有一些理由让人选择在本地跑一个 Prometheus，主要是把它当作云服务出问题时的备份。他们的做法是给本地 Prometheus 设很低的 retention（几小时）来省成本。这意味着云服务一旦出问题，本地仍有足够的数据供排查，同时还省了钱。总体而言，本地告警比云端告警更可靠（后者依赖网络可用性），但大多数客户并不需要这个级别的可靠性。

下图示意这套分工：

![托管 Prometheus 的分工：本地 Prometheus/Grafana Agent 只负责采集与短期兜底，remote_write 把数据送到 Cortex，查询与跨集群聚合在单一端点上完成。](/images/posts/grafana/600-the-3-major-benefits-that-grafana-cloud-customers-get-from-our-hosted-prometheus-service/01-data-path.svg)

总而言之，可伸缩的查询与存储、全局视图、以及可靠性与省心的性能——统统由我们代为处理——让 Grafana Cloud 成为对客户而言值得投入的选择。而且即便你确实需要跑一个本地 Prometheus 或者安装 Grafana Agent，它们本身也能带来价值。

*上手 Grafana、[Prometheus](https://grafana.com/oss/prometheus?pg=the-3-major-benefits-that-grafana-cloud-customers-get-from-our-hosted-prometheus-service&plcmt=in-text)、[用于日志的 Loki](https://grafana.com/oss/loki/?pg=the-3-major-benefits-that-grafana-cloud-customers-get-from-our-hosted-prometheus-service&plcmt=in-text) 和 [用于追踪的 Tempo](https://grafana.com/oss/tempo/?pg=the-3-major-benefits-that-grafana-cloud-customers-get-from-our-hosted-prometheus-service&plcmt=in-text) 最省事的方式就是 Grafana Cloud，而且[我们最近新增了免费套餐、升级了付费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=the-3-major-benefits-that-grafana-cloud-customers-get-from-our-hosted-prometheus-service&plcmt=in-text)。如果你还没在用 Grafana Cloud，[今天就可以免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)，看看哪个套餐适合你的场景。*

---

## 总结

- **托管 Prometheus 卖的不是采集，是采集之后的一切**：本地 Prometheus/Agent 负责 scrape 与短期兜底，长期存储、并行查询、跨集群聚合与自身 HA 都转移到 Grafana Cloud。
- **13 个月 + 亚秒级 + 数百条并发**这三个数字是一体的：它们来自 Cortex 的 block 存储与 querier 并行拉取，而不是「把单机 Prometheus 换个地方跑」。
- **federation 不是等价方案**：它在小规模能用，但要配出正确的全局 P99/QPS，还得叠加 HA 对，维护成本随集群数上升，托管服务的单端点正是在消掉这部分工程投入。
- **本地保留几小时数据仍然值得**：云服务故障时它是排查兜底，也让本地磁盘与内存压力小得多；本地告警比云端告警少一层网络依赖，但多数团队不需要这个级别的保障。
- 一句话：这篇文章的真正论点是「把单机 Prometheus 的存储与查询模型换掉」，而不是「少跑一个进程」。
