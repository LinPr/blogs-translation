# 用全新的 Grafana Cloud 集成监控并告警 RabbitMQ 集群的核心指标

> 原文标题：Monitor and alert on essential RabbitMQ cluster metrics with the new Grafana Cloud integration
> 原文链接：https://grafana.com/blog/monitor-and-alert-on-essential-rabbitmq-cluster-metrics-with-the-new-grafana-cloud-integration/
> 发布日期：2021-06-02

---

## 核心要点

- Grafana Cloud 上线 RabbitMQ 原生集成：Grafana Agent 负责采集，开箱即可监控与告警集群核心指标。
- 在社区已有 dashboard 基础上改出两块面板：RabbitMQ-Overview 覆盖 Management Overview 页的全部信息，Erlang-Memory-Allocators 拆解各 allocator 与 scheduler 的内存占用。
- 两块面板都加了过滤选项，能从集群整体下钻到节点级，也做了基础设施无关化——原版是专门为 Kubernetes 环境定制的。
- 打包 5 条通用告警：内存占用达配额 90%、文件描述符接近上限、消息无法路由、节点失联、节点宕机。
- 要求 RabbitMQ 3.8 及以上——该版本起自带官方插件，开启简单，不需要独立基础设施，也不需要单独的可执行文件。

## 导读

这篇是 Grafana Cloud RabbitMQ 集成的发布公告，回答的是「在 Grafana Cloud 上看 RabbitMQ 集群，要自己搭采集链路吗」。结论是不用：Grafana Agent 加上两块预置面板和 5 条预置告警，就是完整的一套。读完你会知道这两块面板分别看什么、5 条告警各自的触发条件是什么、以及对 RabbitMQ 版本有什么硬性要求——最后这条决定了你能不能直接上手。

---

我们很高兴宣布 RabbitMQ 集成已对 [Grafana Cloud](https://grafana.com/products/cloud/?pg=monitor-and-alert-on-essential-rabbitmq-cluster-metrics-with-the-new-grafana-cloud-integration&plcmt=in-text) 开放。Grafana Cloud 是我们可组合的可观测性平台，用 Grafana 把指标、日志和链路汇聚在一起。

RabbitMQ 是最流行的开源消息中间件之一，从小型创业公司到大型企业都在用。它在本地和云端都容易部署，并支持多种消息协议。考虑到它的普及程度，再结合我们社区的使用统计和客户提出的问题，我们决定交付这个集成。

有了这个集成，Grafana Cloud 用户现在可以借助 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=monitor-and-alert-on-essential-rabbitmq-cluster-metrics-with-the-new-grafana-cloud-integration&plcmt=in-text) 轻松监控并对 RabbitMQ 集群的核心指标告警。Grafana Agent 是我们轻量的可观测性数据采集器，针对向 Grafana Cloud 发送指标、日志与链路数据做了优化。

## 建在社区 dashboard 之上

RabbitMQ 社区本来就有[非常出色的 dashboard](https://grafana.com/orgs/rabbitmq/dashboards?pg=monitor-and-alert-on-essential-rabbitmq-cluster-metrics-with-the-new-grafana-cloud-integration&plcmt=in-text)，覆盖集群整体健康概览、内存消耗以及其他一些场景。

我们在前两块 dashboard 的基础上做了一些工作，把它们和额外的过滤选项一起打包，这样你可以下钻到节点级，也能查看汇总了所有节点指标的集群整体信息。我们还让 dashboard 与底层基础设施解耦，因为原版是专门为 Kubernetes 环境定制的。

RabbitMQ-Overview 提供 RabbitMQ Management Overview 页面上的全部信息，让你一眼看清任何集群的状态。

Erlang-Memory-Allocators 则把内存消耗信息拆解到所有 allocator 和 scheduler 维度上。

![集成把「采集—面板—告警」三段预先接好：Grafana Agent 抓取 RabbitMQ 3.8+ 自带插件的 metrics 端点，指标进入 Grafana Cloud，再由两块预置面板和 5 条预置告警消费。](/images/posts/grafana/669-monitor-and-alert-on-essential-rabbitmq-cluster-metrics-with-the-new-grafana-cloud-integration/01-rabbitmq-integration-path.svg)

> 💡 **译注**：为什么 RabbitMQ 3.8 是个硬门槛——这一版起官方提供了 `rabbitmq_prometheus` 插件，直接以 Prometheus 文本格式在 `/metrics` 暴露指标。在此之前，要给 Prometheus 抓 RabbitMQ，得在边上再跑一个 `rabbitmq_exporter` 进程去轮询 Management API。这一个差别决定了集成能不能「零额外组件」：同样是指标，一条是从 broker 自己嘴里说出来，另一条要经过一个中间人翻译，前者不需要你为它准备机器、配置账号、维护进程。

## 打包了几条重要的告警

告警是可观测性策略的重要部分，它应当按场景逐个定制，才不会误报。但有些常见问题与环境无关，无论怎样都值得告警，比如某个节点挂了，或者大量已发送的消息无法路由。基于这个考虑，我们在这个集成里打包了 5 条告警：

- RabbitmqMemoryHigh：某节点已消耗分配内存的 90%。
- RabbitmqFileDescriptorsUsage：某节点的文件描述符使用率接近上限。
- RabbitmqUnroutableMessages：集群无法把消息投递到目的地。
- RabbitmqNodeNotDistributed：某节点与集群失去通信。
- RabbitmqNodeDown：某节点已下线。

## 一键即可启用

[RabbitMQ 的原生集成](https://grafana.com/docs/grafana-cloud/reference/integrations/integration-rabbitmq/?pg=monitor-and-alert-on-essential-rabbitmq-cluster-metrics-with-the-new-grafana-cloud-integration&plcmt=in-text)现已对 Grafana Cloud 用户开放。

它被设计为配合 RabbitMQ 3.8 及以上版本使用，该版本自带一个官方插件，开启容易，不需要专门的基础设施，也不需要单独的可执行文件来运行。

如果你还没在用 Grafana Cloud，我们有免费与付费方案适配各种场景——[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。这是开始观测指标、日志、链路和 dashboard 最简单的路径。

想了解更多关于 Grafana Cloud 与 RabbitMQ 的监控告警信息，加入 Grafana Community Slack 的 #integrations 频道。

> 💡 **译注**：这 5 条告警的共同点是「状态类」而非「趋势类」——它们看的是某个瞬时条件是否成立（节点在不在、内存有没有到 90%），而不是「比昨天同一时刻慢了多少」。这类阈值告警适合直接打包，因为触发条件在任何集群上都长得一样；而队列堆积速率、消费者延迟这类与业务负载强相关的指标，就属于公告里说的「得按场景定制」的部分，需要你自己补。

## 告诉我们你的想法

敬请期待后续关于如何最好地利用 Grafana Cloud RabbitMQ 集成的内容。也告诉我们你希望看到什么！你可以在我们的 [Community Slack](https://grafana.slack.com/archives/C02258LJ6HY) 上与 Cloud Integrations 团队交流。

---

## 总结

- **这个集成省掉的是采集侧的搭建**：Grafana Agent 的抓取配置、两块面板、5 条告警一起打包，用户只需在 Cloud Portal 里点一下，不用自己拼 Prometheus 抓取任务。
- **面板能力上有实质改动，不只是搬运**：原版社区 dashboard 绑死 Kubernetes，新版做了基础设施无关化，并补上了下钻到节点和汇总到集群两个方向的过滤。
- **RabbitMQ 版本是硬性前提**：3.8 之前的版本没有官方 Prometheus 插件，用不了这个集成；升级前请先确认插件可用性，而不是先配告警。
- **预置告警只覆盖通用故障**：内存、文件描述符、不可路由消息、节点失联、节点宕机这 5 条与负载无关，可以照搬；业务相关的堆积与延迟仍需自行定制，否则误报会把告警通道淹没。
- 一句话：把消息中间件的「存活与容量」这一层先用现成的东西看住，再去想业务语义的告警。
