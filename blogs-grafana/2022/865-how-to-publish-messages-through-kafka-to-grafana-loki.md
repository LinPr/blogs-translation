# 如何通过 Kafka 把消息发布到 Grafana Loki

> 原文标题：How to publish messages through Kafka to Grafana Loki
> 原文链接：https://grafana.com/blog/how-to-publish-messages-through-kafka-to-grafana-loki/
> 发布日期：2022-02-25

---

## 核心要点

- Loki **2.4**（2021 年 11 月发布）新增 **Promtail Kafka Consumer**，可以直接把 Kafka 里的消息摄入 Loki 存储、查询与可视化。
- 完整示例在 [grafana-kafka-example](https://github.com/grafana/grafana-kafka-example) 仓库：四个容器（Producer、Promtail、Kafka Broker、Zookeeper）就能跑通「生产消息 → 消费 → remote write 到 Loki」。
- 扩缩容靠 Kafka 自身的语义：Topic `grafana` 设 **4 个 partition**，单个 Producer 起 **4 个并发线程**分别写各 partition，**2 个 Promtail 消费者**自动均分。
- Promtail 实例退出或新增时 Kafka 会触发 **rebalance**，把 partition 尽量均匀重新分配，无需人工介入。
- 多线程 + 多 partition + 多消费者的并发会导致消息略微乱序到达，但 Grafana Cloud Logs 支持 **1 小时窗口的乱序写入**，1 小时内的日志都会被接收。
- 仓库自带 dashboard，用 Geomap、Bar Gauge、Logs、Stats 等面板演示「返回日志行」「按查询结果算值」「log pipeline」「日志范围聚合」四类 LogQL 用法。

## 导读

Kafka 到 Loki 这条链路过去要自己写消费者，Loki 2.4 起 Promtail 内置了 Kafka consumer，配置一段 YAML 就能把 topic 当日志源。这篇文章给的是一个可运行的示例仓库，重点讲清了两件容易含糊的事：partition 与消费者组如何决定横向扩展与故障转移，以及并发写入带来的乱序为什么在 Loki 里不是问题。如果你手上有一堆事件型 JSON（IoT、位置、环境数据）正愁没地方查，这篇是起点。

---

2021 年 11 月，Grafana Labs 发布了 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 的 [2.4 版本](https://github.com/grafana/loki/releases/tag/v2.4.0)。它带来的[新特性](https://github.com/grafana/loki/releases/tag/v2.4.0)之一，是一个 [Promtail Kafka Consumer](https://grafana.com/docs/loki/latest/clients/promtail/scraping/?pg=how-to-publish-messages-through-kafka-to-grafana-loki&plcmt=in-text#kafka)，可以轻松地把消息从 Kafka 摄入 Loki，用于存储、查询和可视化。

Kafka 一直是分布式流式数据架构里的重要技术，所以我想分享一个能跑通的示例，帮你上手。想试试的话，你需要的只有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)——[在这里注册一个永久免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。

## 基础概念

日志是 metrics、logs、traces 三件套里重要的一环，不过人们通常只把日志想成「带时间戳的文本行」外加一些标记响应时间、HTTP 错误码的字段。这类日志行往往来自应用程序和服务写到磁盘上的文件，再被 tail 采集。

开源项目 [Grafana Loki](https://github.com/grafana/loki) 提供了类似 Prometheus 的体验，只不过对象是日志；相比传统日志方案，它在[性能与成本上有一些非常有意思的优势](https://grafana.com/blog/2020/09/09/all-the-non-technical-advantages-of-loki-reduce-costs-streamline-operations-build-better-teams/?pg=blog&plcmt=body-txt)。

Grafana Loki 在摄入和查询上都很灵活：既能处理传统格式的日志数据，也能处理事件型的 JSON 数据。这为 Loki 打开了新的用法——比如 IoT 设备上报位置数据（坐标）、环境数据（温度、湿度、降雨），以及工业车队资产管理数据这类基于事件的场景。

[Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt) 和 Promtail 提供单实例的二进制 agent，用来采集、解析（提取指标、关联指标）并对日志做 pipeline 处理，然后转发到 Loki。

借助 Grafana Agent 和 Promtail 的 Service Discovery 特性，日志可以从这些来源采集：

- Kubernetes Pod
- Linux 上的 Journal 抓取
- Windows Event Log
- Gcplog（GCS bucket、Load Balancer 等）
- Syslog Receiver
- HTTP Client

## 上手实践

在 GitHub 仓库 [Grafana Kafka Example](https://github.com/grafana/grafana-kafka-example) 里，你能找到所需的全部组件：向 Kafka Broker 生产消息、用 Promtail 消费、再 remote write 到 Grafana Loki。

从架构上看，部署长这样：

![Grafana Kafka 示例的部署架构：Producer 写 Kafka Broker，Promtail 消费后用 remote write 送往 Grafana Loki，Grafana 负责可视化](https://a-us.storyblok.com/f/1022730/1ae94a2dd3/kafkaconsumer1.png)

这个部署用了四个容器：

- **Producer**：生成合成消息并推送到 Kafka Broker
- **Promtail**：消费 Kafka 消息，remote write 到 Grafana Loki
- **Kafka Broker**：管理 topic、partition、producer、consumer 与消息
- **Zookeeper**：跟踪 Kafka 节点的状态

Grafana Loki 摄入、存储并支持查询从 Promtail 收到的日志消息，Grafana 则提供创建 dashboard 和可视化这些消息的能力。

下图把这条数据通路串起来看：

![Producer 把消息写进 Kafka 的 topic 分区，Promtail 以 consumer group 成员身份拉取并转成 Loki 的 push 请求，Loki 存储后由 Grafana 查询与展示。](/images/posts/grafana/865-how-to-publish-messages-through-kafka-to-grafana-loki/01-kafka-loki-flow.svg)

> 💡 **译注**：为什么用 Kafka 当中转，而不是让应用直接往 Loki 推日志？Loki 的写入路径要求按 stream 追加、不接受任意乱序，而 Loki 2.4 之前对乱序写入的限制更严；Kafka 在这里扮演的是缓冲与解耦层——它把「消息产生的速率」和「Loki 能吸收的速率」解耦，同时用 partition 给消费端提供天然的水平扩展单位。代价是引入了一个需要运维的有状态组件，以及下面会提到的乱序问题。

规模与冗余是这么处理的：

![Kafka Broker 里的 topic grafana 分为四个 partition，两个 Promtail 消费者自动均分](https://a-us.storyblok.com/f/1022730/95c082abc1/kafkaconsumer2.png)

如你所见，Kafka Broker 创建了名为 `grafana` 的 Topic，带四个 partition。partition 为消息提供了相互独立的流动通道，从而让 Producer 和 Consumer 都能横向扩展。

Producer 只有一个容器，但它会反复调度四个并发线程，每个线程分别向其中一个 partition 生产消息。

两个 Promtail 消费者会自动均分到四个 partition 上。如果其中一个 Promtail 实例意外退出，Kafka 会把 partition 重新平衡到剩下的 Promtail 实例上。同样，如果动态地向消费者组里增加 Promtail 实例，也会触发 rebalance，把 partition 尽可能均匀地分给各个消费者。

![partition 是分配的最小单位：同一组内一个 partition 只会分给一个消费者，因此消费者数超过 partition 数时多出来的实例会闲置；实例退出时它的 partition 被重新分配，期间会出现短暂的处理停顿。](/images/posts/grafana/865-how-to-publish-messages-through-kafka-to-grafana-loki/02-rebalance.svg)

考虑到这个部署里 Producer 线程、Kafka Topic partition 和多个 Promtail 消费者之间的并发，消息到达 Grafana Cloud Logs 时很可能会略微乱序。幸运的是，Grafana Cloud Logs 通过一个一小时的窗口来处理[乱序写入](https://grafana.com/blog/2021/12/03/new-feature-in-loki-2.4-no-more-ordering-constraint/?pg=blog&plcmt=body-txt)，所以最老一小时的日志都会被接受。

想自己试一遍，就克隆[这个仓库](https://github.com/grafana/grafana-kafka-example)，按 [Read Me](https://github.com/grafana/grafana-kafka-example/blob/main/README.md) 里的说明操作，就能得到一个 Kafka producer、broker 与 Promtail 协作、把消息写入 Grafana Cloud Logs 的可用集成。

## 可视化日志

仓库里包含一个用于可视化这些数据的示例 dashboard。该 dashboard 应导入 Grafana，并配置 Logs Data Source。

下面这张 Grafana dashboard 可视化的是 Producer 容器产生的 Loki 数据，用了 Geomap、Bar Gauge、Logs、Stats 等[可视化面板](https://grafana.com/docs/grafana/latest/visualizations/?pg=blog&plcmt=body-txt)。每个面板都用一条不同的 [LogQL](https://grafana.com/docs/loki/latest/logql/?pg=blog&plcmt=body-txt) 查询，演示不同的查询类型，包括：返回日志行内容的查询、基于查询结果计算数值的查询、log pipeline 的用法，以及日志范围聚合。

![示例 dashboard：用 Geomap、Bar Gauge、Logs、Stats 面板展示 Producer 产生的数据](https://a-us.storyblok.com/f/1022730/91d6468843/kafkaconsumer3.png)

## 说说你的想法！

既然消息已经可以从 Kafka 汇入 Grafana Loki，你现在就能用 Grafana 把日志与其他可观测性遥测放到一起，去探索、查询、可视化、告警，并与团队共享一个更完整的数据视图。

希望这些内容和这个可运行的示例对你有用。如果有任何反馈，欢迎在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=how-to-publish-messages-through-kafka-to-grafana-loki&plcmt=in-text) 工作区联系我们，或者直接给我[发邮件](mailto:David.Ryder@Grafana.com)。

*上手 Grafana Loki 最省事的方式是 Grafana Cloud。如果你还没有账号，[现在注册即可获得 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)，包含不限量的 metrics、logs、traces 和用户席位、长期保留，以及一个 Enterprise 插件。*

## 总结

- 这条链路的价值在于复用 Kafka 的缓冲与分区能力：应用只管往 topic 写，Promtail 负责消费并转成 Loki 的写入请求，两端速率不再互相绑架。
- 扩展性的关键是 partition 数而非消费者数：partition 是分配的最小单位，消费者超过 partition 后多出的实例不会分到工作。
- 故障转移是 Kafka 消费者组自带的语义：实例退出即 rebalance，分区被重新分配，代价是重平衡期间的处理停顿。
- 乱序是并发写入的必然产物，Loki 2.4 的 1 小时乱序窗口把这条链路的工程复杂度降了下来，但超过窗口的日志仍会被拒。
- 示例仓库除了打通链路，还示范了 LogQL 的四种典型用法，可以直接当作把事件型 JSON 接入 Loki 的模板。
