# 如何在 Prometheus 和 Kubernetes 中管理高基数指标

> 原文标题：How to manage high cardinality metrics in Prometheus and Kubernetes
> 原文链接：https://grafana.com/blog/how-to-manage-high-cardinality-metrics-in-prometheus-and-kubernetes/
> 发布日期：2022-10-21

---

## 核心要点

- 云原生环境的抽象层数、工作负载的**瞬时性**、以及微服务带来的插桩自治，三者叠加是时间序列数量指数增长的根源。
- 高基数不只出现在云原生：Node exporter 默认就吐出约 **500** 条时间序列，MySQL exporter 约 **1,000** 条，其中并非全部有价值。
- 治理分三步：**看清基数与价值**（四象限、cardinality management dashboard、Mimirtool）→ **定位责任方**（Usage Insights / usage groups）→ **动手优化**（scrape 频率、histogram bucket、label）。
- 把不关键的指标 `scrape_interval` 调到 **60 秒**，成本最多可降低 **75%**。
- 删 label 有个硬约束：**只要删完会产生重复序列就不能删**——先聚合（recording rule 的 `sum by`）再删是标准解法。

## 导读

这篇文章回答的是 2022 年前后越来越普遍的一个问题：观测成本涨得比被观测的东西还快，为什么？它不把高基数当归咎于某个人的错误，而是拆成环境属性（抽象层、Pod 生命周期、团队自治）来讲，然后给出一套可执行的三步流程：先用四象限和工具把「贵但没用」的指标找出来，再用 usage group 定位是哪个团队在贡献基数，最后落在三个具体动作上——调采集频率、裁 histogram bucket、删 label（或先聚合再删）。每一步都给了可以直接复制的 PromQL / relabel 配置。

---

过去几个月里，我们在与用户的交流中反复遇到一个共同主题：管理可观测性成本。这些成本的增长速度，已经超过了它所监控的应用与基础设施的规模增速。随着企业转向云原生架构、[Prometheus 的流行度](https://grafana.com/go/observabilitycon/2020/the-evolution-of-prometheus-observability/?pg=how-to-manage-high-cardinality-metrics-in-prometheus-and-kubernetes&plcmt=in-text)持续上升，[指标基数](https://grafana.com/blog/2022/02/15/what-are-cardinality-spikes-and-why-do-they-matter/?pg=how-to-manage-high-cardinality-metrics-in-prometheus-and-kubernetes&plcmt=in-text)（指标与标签的笛卡尔组合）随之增长并不令人意外。但增长的速度让一些企业措手不及，如今已成为构建和维护可观测性体系与实践时最受关注的问题之一。

如果这听起来很熟悉，而你正在探索如何控制指标增长，可以观看我们的网络研讨会「[How to control metrics growth in Prometheus and Kubernetes with Grafana Cloud](https://grafana.com/go/webinar/managing-rising-metrics-costs-and-cardinality-with-grafana-cloud/?pg=how-to-manage-high-cardinality-metrics-in-prometheus-and-kubernetes&plcmt=in-text)」，学习今天就能开始实施的可操作技巧。

## 但指标为什么会以前所未有的速度增长？

云原生环境与基于微服务的架构，再加上开发者的自治与灵活性，构成了时间序列数据指数增长的完美组合。在 [Kubernetes](https://grafana.com/solutions/kubernetes/kubernetes-monitoring-introduction/?pg=blog&plcmt=body-txt) 这类云原生基础设施中，抽象层次越高，时间序列就越多。过去一台裸金属服务器跑一个应用，现在变成了许多 Pod 跑着许多不同的微服务，散布在许多不同的节点上。每个被抽象出来的层次都需要一个 label 以便唯一标识，而每个组件都会产生自己的指标，形成各自独有的时间序列集合。

此外，Kubernetes 中工作负载的瞬时性最终也会制造更多时间序列。以 `kube_pod_status_phase` 指标（kube-state-metrics 之一）为例，每次 Pod 状态变化——比如从「pending」变成「running」，再到「failed」或「succeeded」——都会生成一条新的时间序列。取决于集群事件的发生频率，尤其是有大量短命 job 时，仅跟踪单个 Pod 的状态就可能产生大量指标。

微服务架构带来的插桩便利与自治，有时也会导致基数上升。开源生态里有丰富的 exporter，还有覆盖 15 种以上编程语言的客户端库，给你的应用插桩以暴露 Prometheus 指标从未如此简单。当每个团队都被赋能往自己的应用里加指标时，治理就变得更有挑战。有时只在开发环境有意义的指标会渗到生产环境，引发时间序列激增。当有这么多团队在为自己的应用插桩，集中式可观测性团队就很难发现并阻止这类泄漏。

## 只有云原生监控才会导致指标基数上升吗？

高基数确实在云原生环境中更常见，但当非 Prometheus 的遗留基础设施（硬件或软件）通过 [exporter](https://prometheus.io/docs/instrumenting/exporters/) 被迁移到 Prometheus 兼容格式时，它同样常见。这些 exporter 产生的指标数量可能极其吵闹，从而助长高基数。例如 Prometheus Node exporter 提供硬件与操作系统层面的系统指标，默认就输出大约 500 条 Prometheus 时间序列。MySQL exporter 则发布大约 1,000 条时间序列，而其中并非全部有价值。

无论什么环境，我们见到的最常见错误之一，是在指标数据库里使用了次优的 label。由于基数是两个集合（指标与标签）的笛卡尔积，label 如何定义对控制基数有极大影响。如果使用了随机生成、唯一值没有上限的 label（例如每次新连接都生成的 `{session_id}`），那么当系统流量上升时，时间序列数量就可能激增。`{user_id}` 或 `{device_id}` 也是同样的道理。

> 💡 **译注**：为什么特别强调「唯一值没有上限」？因为基数的爆炸不是线性的，而是**乘积**：指标名 × 每个 label 的取值数。一个 `{user_id}` label 在有 10 万个用户时，就足以把一个只有 5 条序列的指标放大到 50 万条；而这个放大倍数与你查询它的频率无关，它只是静静地躺进 TSDB 的索引里。判断某个 label 是否安全，标准不是「它有用吗」，而是「它的取值集合是否封闭且有界」——`env`、`region`、`status_code` 有界，`session_id`、`user_id`、`trace_id` 无界。真正需要无界维度的地方是日志或 trace，那里按单条记录存储，不存在基数这一说。

## 好吧，高基数是环境的症状，但它为什么重要？

基数上升意味着你现在需要更多基础设施和算力来存储与处理这些时间序列。这又直接影响到你在可观测性平台上的花费。最近这一点成了运维人员和集中式可观测性团队最关心的事。

它也会影响可观测性平台自身的性能。随着数据库增长，任何一次查询所访问的时间序列数量也在增长，这会在你查询或可视化数据时显著拖慢系统。加载缓慢的 dashboard 或迟迟不返回的查询，会在排查故障时拉长 MTTR。

*注：使用云原生可观测性平台的好处——比如由最具可扩展性的时间序列数据库 [Grafana Mimir](https://grafana.com/blog/2022/04/08/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/?pg=blog&plcmt=body-txt) 驱动的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)——在于时间序列数量增长时，你不会遇到这些性能问题。*

## 那么我该如何控制指标增长？

既然指标增长不可避免且会影响你的最终成本，那么问题就变成了如何控制并优化不断增长的指标与成本。和监控与可观测性里的其他问题一样，答案的起点是：对数据有正确的可见性与洞察。

下面是控制指标基数与成本的三个关键步骤：

### 1. 看清高基数指标与有价值指标

任何优化的第一步，都是先看清哪些指标和 label 在贡献基数，并识别出哪些指标是有价值的。被 dashboard、告警和 recording rule 用到的指标显然是必要的；但其他的可能只在排查问题时被临时查询，或者根本没人查。

下图按基数与价值把指标分成四个象限。你应当先从第 3 象限入手，找出那些成本高却没人用的指标。对于落在第 4 象限的指标，重新评估其粒度与 label 架构，能为「有价值但基数高」的指标和 label 带来很好的回报。

![按基数与使用价值划分的四象限：第 3 象限（高基数、无价值）可直接丢弃，第 4 象限（高基数、高价值）应通过降粒度、改 label 架构来压缩，而不是一刀切删掉。](/images/posts/grafana/1036-how-to-manage-high-cardinality-metrics-in-prometheus-and-kubernetes/01-cardinality-quadrant.svg)

#### 识别高基数指标与 label

Grafana Cloud Pro 与 Advanced 方案包含一套[基数管理 dashboard](https://grafana.com/docs/grafana-cloud/billing-and-usage/control-prometheus-metrics-usage/cardinality-management/?pg=blog&plcmt=body-txt)，用于识别高基数指标与 label，并指导你的优化工作。

想了解更多如何用 Grafana dashboard 轻松监控基数，可以看：

- [How to manage cardinality with out-of-the-box dashboards in Grafana Cloud](https://grafana.com/blog/2022/02/28/how-to-manage-cardinality-with-out-of-the-box-dashboards-in-grafana-cloud/?pg=how-to-manage-high-cardinality-metrics-in-prometheus-and-kubernetes&plcmt=in-text)
- [Analyzing metrics usage with cardinality management dashboards](https://grafana.com/docs/grafana-cloud/billing-and-usage/control-prometheus-metrics-usage/cardinality-management/?pg=how-to-manage-high-cardinality-metrics-in-prometheus-and-kubernetes&plcmt=in-text)

如果你是 Grafana Cloud 用户，想进一步了解指标优化，[联系我们](https://grafana.com/contact?pg=blog&plcmt=body-txt&aud=cost-opt)。

#### 发现未被使用的指标

[Mimirtool](https://grafana.com/docs/mimir/latest/operators-guide/tools/mimirtool/?pg=blog&plcmt=body-txt) 是一个开源工具，可用于识别 Mimir、Prometheus 或兼容 Prometheus 的数据库中那些没有被 dashboard、告警或 recording rule 使用的指标。Mimirtool 通过命令行执行，会生成一个包含未使用指标的 JSON 文件。

如果某些指标完全未被使用，且临时查询或未来项目不需要它们，就可以安全地丢弃。

在这些文档里可以了解更多关于用 Mimirtool 识别未使用指标的内容：

- [How to quickly find unused metrics and get more value from Grafana Cloud](https://grafana.com/blog/2021/07/02/how-to-quickly-find-unused-metrics-and-get-more-value-from-grafana-cloud/?pg=blog&plcmt=body-txt)
- [Analyzing and reducing metrics usage with Grafana Mimirtool](https://grafana.com/docs/grafana-cloud/billing-and-usage/control-prometheus-metrics-usage/usage-analysis-mimirtool/?pg=blog&plcmt=body-txt)

### 2. 弄清哪些团队对指标增长负责

接下来，你需要弄清在你的组织里，哪些团队和环境对基数的贡献最大。

Grafana Cloud Advanced 包含 Usage Insights，帮助你识别环境中基数的来源。它可以跟踪带有某个 label 或某组 label 的时间序列数量随时间的变化，从而让你理解不同团队、环境或应用对总体序列数的贡献。由于这些数据以时间序列形式提供，你可以很容易地定位到某个时间点的某个变更如何导致了可观测性账单的上升。

想了解更多关于用 usage group 监控指标分配的内容，可以看这篇博客：

- [Grafana usage insights: How to track who is sending what metrics to your stack in Grafana Cloud](https://grafana.com/blog/2022/08/11/grafana-usage-insights-how-to-track-who-is-sending-what-metrics-to-your-stack-in-grafana-cloud/?pg=blog&plcmt=body-txt)

### 3. 开始优化指标

本节介绍在你看清了导致高基数的指标与 label、并能区分高价值与低价值指标之后，如何着手优化指标。

#### 检查数据频率

在为指标预测容量需求时，考虑你的数据频率需求很重要。Prometheus 默认的 `scrape_interval` 是 15 秒，也就是每分钟 4 个数据点（DPM）。但如果不需要这个频率，默认配置会导致比预测更多的数据被存储下来。

要检查当前的 `scrape_interval`，用下面的查询找出过去一分钟内抓取的样本数，按 target 分组：

`count_over_time(scrape_samples_scraped[1m])`

然后你可以检查这些指标，并为不那么关键的指标调大 `scrape_interval` 以降低成本。**通常，可以把不那么关键的指标设为 60 秒的 `scrape_interval`，成本最多可降低 75%。**

想了解更多关于调整 `scrape_interval` 的内容，可以看我们的文档：

- [Changing your metrics scrape interval](https://grafana.com/docs/grafana-cloud/billing-and-usage/control-prometheus-metrics-usage/changing-scrape-interval/?pg=blog&plcmt=body-txt)

#### 检查 histogram

Histogram 让你能理解某个量的分布。这个分布的精度由 histogram 中 bucket 的数量决定。在 Prometheus 里，每个 bucket 都被当作一条时间序列来跟踪，带有一个特定的 `le`（小于等于）label 取值。

用 Grafana Cloud 里的基数管理 dashboard，我们可以看到 `le` label 的各个取值，以及它如何贡献到整体基数。选择最贴合你环境的 bucket。例如，某个服务的 SLO 是 50 毫秒响应时间，那你可能没必要区分耗时 5 毫秒和 10 毫秒的请求。

你可以安全地丢弃不需要的 bucket 对应的指标序列。这不会造成数据丢失，因为 bucket 是累积的。举例来说，如果你丢掉「小于等于 10」这个 bucket，这些值会简单地被包含进「小于等于 25」这个 bucket 里。如果不需要这个粒度的维度，你可以安全地丢掉 `le` label 的 `10` 这个取值。

下面是一个 relabel 配置示例：

```yaml
# drop all metric series ending with _bucket and where le="10"
- source_labels: [__name__, le]
  separator: _
  regex: ".+_bucket_10"
  action: "drop"
```

想了解更多关于减少 Prometheus 指标用量与 relabel 配置的内容，可以看我们的文档：

- [Reducing Prometheus metrics usage with relabeling](https://grafana.com/docs/grafana-cloud/billing-and-usage/control-prometheus-metrics-usage/usage-reduction/?pg=blog&plcmt=body-txt)

#### 减少 label

对于带有未使用 label 的指标，并不是简单地删掉没用到的 label 就行。删掉一个 label 可能产生重复序列，而重复序列会被 Prometheus 丢弃。看下面的例子。第一个例子里可以安全地删掉 `ip` label，因为剩下的序列仍然唯一。但在第二个例子里，你能看到删掉 `ip` label 会产生重复的时间序列，Prometheus 会丢弃它们。这个例子中，Prometheus 会收到时间戳相同的 `my_metric_total` 取值 1、3、7，并丢弃其中 2 个数据点。

```
# You can drop ip label, remaining series are still unique
my_metric_total{env=“dev”, ip=“1.1.1.1"} 12
my_metric_total{env=“tst”, ip=“1.1.1.1"} 14
my_metric_total{env=“prd”, ip=“1.1.1.1"} 18

#Remaining values after dropping ip label
my_metric_total{env=“dev”} 12
my_metric_total{env=“tst”} 14
my_metric_total{env=“prd”} 18

# You can not drop ip label, remaining series are not unique
my_metric_total{env=“dev”, ip=“1.1.1.1"} 1
my_metric_total{env=“dev”, ip=“3.3.3.3"} 3
my_metric_total{env=“dev”, ip=“5.5.5.5"} 7

#Remaining values after dropping ip label are not unique
my_metric_total{env=“dev”} 1
my_metric_total{env=“dev”} 3
my_metric_total{env=“dev”} 7
```

只要不会产生重复序列，就可以安全地删掉 label。

在你能够控制应用的环境里，可以重新配置用于指标采集的 agent，让它丢弃未被使用的 label。

如果你无法控制应用，而删 label 又会产生重复序列，那么通过 Prometheus recording rule 施加一个函数（即 `sum`、`avg`、`min`、`max`）可以让你保留聚合数据、同时丢掉单个序列。下面的例子里，我们用 `sum` 函数存储聚合指标，从而丢掉单个时间序列。

```
# sum by env
my_metric_total{env="dev", ip="1.1.1.1"} 1
my_metric_total{env="dev", ip="3.3.3.3"} 3
my_metric_total{env="dev", ip="5.5.5.5"} 7

# Recording rule
sum by(env) (my_metric_total{})

my_metric_total{env="dev"} 11
```

你可以在以下资源中了解更多关于 Prometheus recording rule 与 relabel 配置的内容：

- [Prometheus recording rules](https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/)
- [Reducing Prometheus metrics usage with relabeling](https://grafana.com/docs/grafana-cloud/billing-and-usage/control-prometheus-metrics-usage/usage-reduction/?pg=how-to-manage-high-cardinality-metrics-in-prometheus-and-kubernetes&plcmt=in-text)
- [How relabeling in Prometheus works](https://grafana.com/blog/2022/03/21/how-relabeling-in-prometheus-works/?pg=how-to-manage-high-cardinality-metrics-in-prometheus-and-kubernetes&plcmt=in-text)

## 用 Grafana Cloud 了解更多 Prometheus 与 Kubernetes 中的指标管理

想开始理解你环境中的基数、把成本归因到团队与环境、并优化指标成本，请[注册 Grafana Cloud](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。其中包含 14 天的 Grafana Cloud Pro 试用，你可以在自己的环境里试用基数管理 dashboard、usage group 以及其他技术。

想了解更多如何在 Prometheus 与 Kubernetes 环境中控制指标成本，也可以点播我们的网络研讨会「[How to control metrics growth in Prometheus and Kubernetes with Grafana Cloud](https://grafana.com/go/webinar/managing-rising-metrics-costs-and-cardinality-with-grafana-cloud/?pg=blog&plcmt=body-txt)」。

如果你是 Grafana Cloud 用户，想知道我们如何在你的指标优化旅程中提供帮助，请[联系我们](https://grafana.com/contact?pg=blog&plcmt=body-txt&aud=cost-opt)。

---

## 总结

- **基数是乘积而非加和**：指标名 × 各 label 取值数，所以新增一个无界 label 的影响远大于新增一个指标。
- **先测量再动手**：四象限定位「高成本无价值」，Mimirtool 找出未被引用的指标，Usage Insights 定位贡献基数的团队——跳过这一步的优化基本都是在猜。
- **三个优化杠杆，按风险从低到高**：调 `scrape_interval`（最安全，成本最多降 75%）→ 裁 histogram 的 `le` bucket（bucket 累积，不丢数据）→ 删 label（必须先确认不会产生重复序列）。
- **删 label 的替代路径**：无权重时用 recording rule 先 `sum by(...)` 聚合，保留聚合值、丢掉原始序列。
- 一句话：控制基数不是「少监控一点」，而是把监控预算从没人看的时间序列转移到真正支撑 SLO 的那些上。
