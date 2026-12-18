# 用 Grafana Cloud 快速为 Apache Kafka 生态实例搭建全面监控

> 原文标题：Get comprehensive monitoring for your Apache Kafka ecosystem instances quickly with Grafana Cloud
> 原文链接：https://grafana.com/blog/get-comprehensive-monitoring-for-your-apache-kafka-ecosystem-instances-quickly-with-grafana-cloud/
> 发布日期：2021-07-27

---

## 核心要点

- Grafana Cloud 上线 **Kafka 集成**，一次性提供 7 类预置 dashboard：Kafka overview、Topics、Kafka lag、Zookeeper、Schema Registry、Kafka Connect、KSqlDB。
- 大多数 dashboard 的数据由**每个实例旁路运行的 JMX exporter** 采集，再交给 Grafana Agent 抓取。
- 唯独消费 lag 相关数据来自[外部 exporter](https://github.com/davidmparrott/kafka_exporter)，该 exporter 已内嵌进 Grafana Agent，免去单独部署。
- 集成方案大量参考了 [Confluent 的这篇文章](https://www.confluent.io/blog/monitor-kafka-clusters-with-prometheus-grafana-and-confluent/)。
- 配置 JMX exporter 与 Grafana Agent 的方法在官方集成文档里，dashboard 本身开箱即用。

## 导读

Kafka 生态的监控难点不在指标本身，而在组件太多：Broker、Zookeeper、Kafka Connect、Schema Registry、ksqldb 各有各的 JMX 指标，再加上「谁消费到哪里了」这种必须靠 Kafka 协议自身查询的 lag 数据。这篇公告回答的是：Grafana Cloud 怎么把这堆东西打包成开箱可用的 dashboard。答案是两条采集路径——JMX exporter 负责组件内部指标，内嵌在 Grafana Agent 里的 kafka_exporter 负责消费 lag。读完你能知道每个 dashboard 覆盖哪些面板，以及要让它跑起来必须先配好哪两样东西。

---

我们很高兴地宣布，[Grafana Cloud](https://grafana.com/products/cloud/?pg=get-comprehensive-monitoring-for-your-apache-kafka-ecosystem-instances-quickly-with-grafana-cloud&plcmt=in-text) 现已支持 Kafka 集成。Grafana Cloud 是我们把 metrics、logs、traces 与 Grafana 结合起来的可组合可观测性平台。

[Apache Kafka](https://kafka.apache.org/) 是一个开源的分布式事件流平台，提供高性能的数据管道、流式分析、数据集成，以及支撑关键业务应用的能力。Kafka 是全球使用最广的事件流平台，其生态包含大量用于数据治理、查询、批处理和连接器的组件。

我们的 Grafana Cloud 集成大量参考了 [Confluent 的这篇博客](https://www.confluent.io/blog/monitor-kafka-clusters-with-prometheus-grafana-and-confluent/)，为 Kafka Broker 集群、Zookeeper 集群、Kafka Connect 集群、Schema Registry 集群和 ksqldb 集群提供 dashboard，另外还有一个专门展示 topic 信息与消费 lag 的 dashboard。

大多数 dashboard 依赖的采集方式是：在你的每个 Kafka 组件实例旁路运行一个 JMX exporter，作为 agent 采集数据。只有消费 lag dashboard 的数据来自一个[外部 exporter](https://github.com/davidmparrott/kafka_exporter)，它已被内嵌进 [Grafana Agent](https://github.com/grafana/agent/) 以便使用。关于[如何配置 JMX exporter 与 Grafana Agent 的细节可以在这里找到](https://grafana.com/docs/grafana-cloud/reference/integrations/integration-kafka/?pg=get-comprehensive-monitoring-for-your-apache-kafka-ecosystem-instances-quickly-with-grafana-cloud&plcmt=in-text#configuring-the-jmx-exporters)。

下图是这两条采集路径：

![Kafka 集成的两条采集路径：JMX exporter 采组件内部指标，内嵌在 Grafana Agent 里的 kafka_exporter 采消费 lag，最终都写进 Grafana Cloud 驱动预置 dashboard。](/images/posts/grafana/709-get-comprehensive-monitoring-for-your-apache-kafka-ecosystem-instances-quickly-with-grafana-cloud/01-kafka-collection.svg)

> 💡 **译注**：为什么消费 lag 不能走 JMX？因为 lag = 分区最新 offset − 消费组已提交 offset，后者属于 Kafka 的消费组协议状态，JMX 里的 broker 指标拿不到「某个消费组读到哪」这种粒度的视图。kafka_exporter 是直接调 Kafka 的 offset 查询 API 才拿到的，所以必须单独一路。这也是为什么它被内嵌进 Agent：多一个 exporter 就多一套部署和版本管理，能塞进已有 agent 里最省事。

下面简要说明每个 dashboard。

## Kafka overview

这是一张综合 dashboard，展示 Kafka 集群的整体健康状况，包括集群里有多少 broker 存活、分区相关指标、JVM、吞吐量、请求与响应队列长度、Zookeeper 连接，以及生产者和消费者指标。

## Topics overview

这张 dashboard 深入展示每个 topic 的健康状况，给出以字节计的吞吐量、消息数量以及 offset。

## Kafka lag overview

这张 dashboard 展示每个 topic 的消费 lag，包括以数量计的 offset lag、以秒计的预估时间，以及每分钟、每秒的消息吞吐量。它的数据来自[外部 exporter](https://github.com/davidmparrott/kafka_exporter)，该 exporter 内嵌在 Grafana Agent 中。

## Zookeeper overview

这张 dashboard 给你 Zookeeper 集群的整体总览，重点在 JVM 指标、在线节点数、活跃连接数与吞吐量。

## Schema Registry overview

这张 dashboard 聚焦 Schema Registry，展示已注册、已创建、已删除的 schema 数量，以及 JVM 与吞吐量指标。

## Kafka Connect overview

这张 dashboard 聚焦 Kafka Connect 任务，展示有多少任务处于运行、暂停、失败、未分配和已销毁状态。往下滚动，面板会展示任务的更多技术细节，比如网络、IO、认证和连接统计，以及 batch size、offset 和任务错误指标。这张 dashboard 还会展示 Kafka Connect 集群 JVM 的整体健康状况。

## KSqlDB overview

这是一张覆盖面很广的 dashboard，涵盖 ksqldb 集群的大量指标：处于 active、running、stopped、idle 状态的数量，每个查询的状态，集群存活时长，消息吞吐量，JVM 指标等等。

## 开始使用！

[Kafka 集成](https://grafana.com/docs/grafana-cloud/reference/integrations/integration-kafka/?pg=get-comprehensive-monitoring-for-your-apache-kafka-ecosystem-instances-quickly-with-grafana-cloud&plcmt=in-text)现在已对 Grafana Cloud 用户开放。

如果你还没有在用 Grafana Cloud，我们有新的免费与付费方案来适配各种使用场景——[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。这是开始观测 metrics、logs、traces 和 dashboard 最省事的方式。

想了解更多关于 Grafana Cloud 与 Kafka 的监控和告警信息，请[查看我们的文档](https://grafana.com/docs/grafana-cloud/reference/integrations/integration-kafka/?pg=get-comprehensive-monitoring-for-your-apache-kafka-ecosystem-instances-quickly-with-grafana-cloud&plcmt=in-text)，或者加入 Grafana Community Slack 的 #integrations 频道。

## 告诉我们你的想法

请期待我们后续关于如何最好地使用 Grafana Cloud 集成的内容。也请告诉我们你想看到什么！你可以在 [Community Slack](https://grafana.slack.com/archives/C02258LJ6HY) 上与 Cloud Integrations 团队交流。

---

## 总结

- **7 类 dashboard 覆盖 Kafka 生态主要组件**：Broker、Topic、lag、Zookeeper、Schema Registry、Kafka Connect、KSqlDB，开箱即用。
- **两条采集路径要分清**：JMX exporter 采组件内部指标（JVM、吞吐、连接数等），kafka_exporter 采消费组 lag，后者已内嵌在 Grafana Agent 里。
- **前置条件是配好 exporter**：dashboard 不是零配置，必须先按文档把 JMX exporter 和 Grafana Agent 跑起来，否则面板全空。
- **容易踩的坑**：JMX exporter 要按实例旁路部署，漏掉某个 Connect 节点就会出现局部面板缺数据；lag 面板的时延估算依赖 offset 采样间隔，采样太稀会跳变。
- **方案来源可追溯**：整个集成基于 Confluent 的公开实践，遇到指标定义不清时可以直接回看那篇原文。
