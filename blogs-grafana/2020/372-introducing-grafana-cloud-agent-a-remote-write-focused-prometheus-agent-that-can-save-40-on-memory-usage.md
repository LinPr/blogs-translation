# 推出 Grafana Cloud Agent：一个专注 remote_write、可省下 40% 内存占用的 Prometheus Agent

> 原文标题：Introducing Grafana Cloud Agent, a remote_write-focused Prometheus agent that can save 40% on memory usage
> 原文链接：https://grafana.com/blog/introducing-grafana-cloud-agent-a-remote-write-focused-prometheus-agent-that-can-save-40-on-memory-usage/
> 发布日期：2020-03-19

---

## 核心要点

- Grafana Cloud Agent 是 Prometheus 的**子集**：保留 service discovery、relabeling、WAL 与 `remote_write` 代码，砍掉本地存储和查询。
- 首版测试中，相同抓取负载下内存占用比等价的 Prometheus 进程**最多降低 40%**。
- 可选的 **host filtering** 让每个 Agent 只抓本机发现的目标，配合 Kubernetes DaemonSet 把内存摊到整个集群，而不是压在一个节点上。
- 代价是**不支持 recording rules 和 alerting rules**，告警能力下移到 Cortex / Grafana Cloud 一侧。
- 名字里带 Grafana Cloud，但任何兼容 Prometheus `remote_write` API 的平台都能用。
- 路线图包括 Graphite 与 Loki 采集，以及让 Agent 集群互相分摊抓取负载的 **scraping service mode**。

## 导读

这篇是 Grafana Cloud Agent 的发布公告（该组件后来改名为 Grafana Agent），回答的问题是「在用托管指标后端时，为什么还要跑一整个 Prometheus」。结论很直接：当数据早就通过 `remote_write` 送走了，本地存储和查询就是纯浪费，砍掉它们能换来最多 40% 的内存下降。读完你会理解 host filtering 如何把内存压力分散到集群、为什么这个 Agent 敢删掉告警规则，以及哪些能力被挪到了 Cortex 一侧。

---

今天，我们宣布 [Grafana Cloud Agent](https://github.com/grafana/agent)（编者注：现在叫 Grafana Agent），它是 [Prometheus](https://grafana.com/oss/prometheus/?pg=introducing-grafana-cloud-agent-a-remote-write-focused-prometheus-agent-that-can-save-40-on-memory-usage&plcmt=in-text) 的一个子集，为托管指标场景而生：内存占用小，并且复用了大量久经考验、让 Prometheus 如此出色的同一份代码。

在 Grafana Labs，我们热爱 Prometheus。我们把它部署用于内部监控，和 Alertmanager 搭配使用，并配置它通过 `remote_write` 把数据送到 Cortex。不幸的是，当单实例 Prometheus 要处理超过 400 万活跃序列时，我们的部署越来越难管理。虽然大多数组织没有这么多序列，但我们越来越需要垂直扩容运行 Prometheus 的节点，以应对不断增长的内存占用。

它对内存的高要求，使它成为一个有风险的单一故障点。一旦它 OOM，我们就不再监控自己的基础设施了。常见的解法是开始对 Prometheus 实例做分片，但我们更倾向于每个集群只运行一个 Prometheus 实例，而要正确地引入分片并不简单。总的来说，我们得时刻盯着 Prometheus，才能让监控系统持续运行。

对于以同样规模运行 Prometheus 的组织来说，这是个普遍问题；而在使用 Cortex 这类托管指标方案时，这种负担显得更没必要。Cortex 的用户不需要本地存储和查询：数据已经通过 `remote_write` 发到 Cortex，而那边有 Prometheus 兼容的查询 API。此外，如果给集群范围的 Prometheus 配置做分片更容易一些，我们前面提到的扩容问题也就不存在了。于是我们做了 Grafana Cloud Agent，目的是在使用托管指标方案时简化 Prometheus 式基础设施的运维。

## 它是什么？

正如本文标题所说，Grafana Cloud Agent 是 Prometheus 的一个子集，不含任何查询与本地存储功能，但使用与 Prometheus 相同的 service discovery、relabeling、WAL 和 `remote_write` 代码。正因为只保留了与 Cortex 交互所需的那些部分，我们首版发布的测试中，相比等价的 Prometheus 进程，内存占用最多下降了 40%。

Agent 可以带或者不带我们称之为 *host filtering* 的能力部署。启用 host filtering 后，凡是发现于 Agent 所在机器之外的目标都会被忽略。在 Kubernetes 上以 DaemonSet 部署 Agent 时这一点尤其有用：每个 Agent 只抓取并发送与自身运行在同一节点上的 Pod 的指标。这样可以把内存占用分散到整个集群，而不是集中在单个节点上；不过这也意味着，如果节点本身开始出问题，反映这些问题的指标不会被送到 `remote_write` 与告警系统中。

不论是否启用 host filtering，迁移到 Grafana Cloud Agent 都相对轻松，只需要少量迁移工作。我们写了一篇[简短指南](https://grafana.com/docs/agent/latest/getting-started/create-config-file?pg=introducing-grafana-cloud-agent-a-remote-write-focused-prometheus-agent-that-can-save-40-on-memory-usage&plcmt=in-text#prometheus-configmigrating-from-prometheus)，说明如何从现有 Prometheus 配置生成 Agent 配置。

下图对比两种部署形态下内存压力的落点：

![单实例 Prometheus 把全部序列的抓取与 WAL 压在一个节点上；启用 host filtering 的 Agent 以 DaemonSet 分散到每个节点，各自只抓本机目标再 remote_write 到 Cortex。](/images/posts/grafana/372-introducing-grafana-cloud-agent-a-remote-write-focused-prometheus-agent-that-can-save-40-on-memory-usage/01-host-filtering.svg)

## 不用 Grafana Cloud 也能用吗？

尽管名字与我们托管指标与日志的平台 Grafana Cloud 相近，你可以把 Grafana Cloud Agent 用在任何支持 Prometheus `remote_write` API 的平台上。未来我们计划打包一些可选特性，让 Agent 与 Grafana Cloud 配合得更顺滑，但它始终可以用于任何兼容 `remote_write` 的服务。

## 又一个 Agent？

在动手向世界发布又一个 Agent 之前，我们认真审视了当时已有的选择。虽然其他采集 Agent 也能采集 Prometheus 指标，但它们往往有同一个毛病：这些 Agent 用起来**不像** Prometheus，缺少我们依赖的 service discovery 或 relabeling 规则之类的能力。最终，市面上的替代方案给人的感觉是「样样通、样样松」。

我们走的是另一条路：直接以 Prometheus 为核心，就能让它像一等公民一样被对待。我们希望用户在我们的 Agent 上做的妥协比在其他 Agent 上更少，从而降低迁移到 Agent 时的摩擦。简而言之，虽然其他 Agent 也支持抓取 Prometheus 风格的指标，但我们的 Agent 之所以**感觉**像 Prometheus，是因为它就**基于** Prometheus。

> 💡 **译注**：这里的关键不是「重写一个更轻的采集器」，而是「在同一个代码库上做减法」。`remote_write`、WAL、relabeling 这些行为一旦自己实现，语义细节（比如 WAL 截断时机、`honor_labels` 的处理顺序、exemplar 的附带方式）极易与原版产生偏差，抓到的指标看起来一样、实际标签却不同。直接裁剪 Prometheus 保证了迁移时 `scrape_config` 可以整段搬过去，这也是它敢说「少妥协」的底气。

## 权衡

为了让 Grafana Cloud Agent 降低资源需求，我们必须做一些权衡，去掉一些 Prometheus 里属于标配的能力。最重要的是，Agent 不支持 recording rules 和 alerting rules。乍看之下，这完全违背了 Prometheus 的主要用途（当然是告警）。不过，我们现在在 Cortex 和 Grafana Cloud 里支持 recording rules 与 alerts，这在一定程度上平衡了「从 Agent 中移除支持」这个决定；但它也把你的告警可靠性绑在了托管方案的可靠性上。

## 路线图

我们计划扩展 Grafana Cloud Agent，使其能采集 Grafana Cloud 支持的所有数据类型。对 Graphite 和 Loki 的支持最终都会包含进 Agent。

同时，我们还在规划 Agent 的另一种部署模式，我们称之为 *scraping service mode*：一个 Agent 集群内的 Agent 之间会相互通信，并在彼此之间均衡抓取负载。这将有助于解决本文前面提到的一些权衡，例如在对 Agent 分片时重新获得采集问题节点指标的能力。后续请留意相关信息。

## 试一试

Docker 镜像和静态二进制文件可以在 [GitHub releases 页面](https://github.com/grafana/agent/releases)获取。Agent 给我们带来的收益让我们很满意，也很期待其他人试用。欢迎告诉我们你的想法！

## 进一步了解 Cortex

如果你想更深入了解 Cortex，可以报名参加我们定于 3 月 31 日上午 9:30（太平洋时间）的 webinar。届时会预览即将发布的 Cortex 1.0 中的新特性，还有演示环节，以及与 Cortex maintainer Tom Wilkie 和 Goutham Veeramachaneni 的问答。

[报名参加 Cortex webinar](https://grafana.zoom.us/webinar/register/8115846307436/WN_OdWpJtagRuSj4doCUeu-kQ)

---

## 总结

- **省内存的来源是「删功能」，不是「优化代码」**：40% 的下降来自去掉查询引擎与本地 TSDB，保留的仍是 Prometheus 原版的 service discovery、relabeling、WAL 与 `remote_write`。
- **host filtering 是一种纵向到横向的换算**：把单节点的内存压力拆到每个节点上，前提是你接受「节点自己挂掉时，那部分指标也一起消失」这个观测盲区。
- **告警不是一个可以随便删的能力，而是被搬了家**：recording/alerting rules 移交给 Cortex 或 Grafana Cloud 之后，告警链路的可用性上限就由托管后端决定，这一点在设计值班流程时必须算进去。
- **名字有误导性**：`remote_write` 是唯一硬性依赖，用 Mimir、Thanos Receiver 或自建 Cortex 同样成立。
- 容易踩的坑：DaemonSet + host filtering 部署后，如果忘记 Cluster 级目标（如 kube-state-metrics）需要单独安排一个不带过滤的实例，就会漏掉集群维度的指标。
