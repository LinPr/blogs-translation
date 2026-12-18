# 推出面向 Grafana Cloud 的全新 Confluent Cloud 集成

> 原文标题：Introducing the new Confluent Cloud integration for Grafana Cloud
> 原文链接：https://grafana.com/blog/introducing-the-new-confluent-cloud-integration-for-grafana-cloud/
> 发布日期：2022-04-28

---

## 核心要点

- 集成只用一个带 **MetricsViewer** 角色的 Confluent Cloud API Key 授权，Grafana Cloud 侧以 scrape job 的形式拉取 Confluent 的 Metrics API，**不需要自建 exporter、也不需要装 Agent**。
- 覆盖四类资源：Kafka 集群、Connector、ksqlDB、Schema Registry；指标落在托管的 Prometheus 兼容服务里，可长期保留、用 PromQL 查询。
- 配置完成后会自动安装预置 dashboard，含 topic 读写速率、分区数、活跃连接数、topic 级收发与保留字节、connector 处理量、KSQL stream 与 schema 总览。
- 资源 ID 形如 `lkc-or7g9`，可在 Confluent Cloud UI 的 **ID** 字段、CLI，或 descriptors endpoint 中获取。
- 官方建议为 Grafana 单独新建一个 API Key，而不是复用已有凭证——既是最小权限，也方便日后单独轮换。

## 导读

Grafana Cloud 的集成清单里又多了一项：Confluent Cloud。这篇公告讲的是「怎么把托管的 Kafka 平台接进 Grafana」——从一个只读 API Key 开始，到 scrape job、预置 dashboard，再到能自己写 PromQL 报警。它想传达的结论很直接：监控托管 Kafka 不该再需要自己维护一套 exporter。看完你能拿到具体的接入步骤，以及预置面板到底能看到哪些指标。

---

在 Grafana Labs，我们正在持续扩展 [Grafana Cloud 集成](https://grafana.com/docs/grafana-cloud/integrations/?pg=blog&plcmt=body-txt)这一平台能力，让连接和监控外部系统比以往任何时候都更简单。这些集成让你能在组织内回答「全局性」的问题，并把你的可观测性故事讲完整。

我们很高兴推出 Grafana Cloud 中最新可用的集成：[Confluent Cloud](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-confluent-cloud/?pg=blog&plcmt=body-txt)。这是一个完全托管的集成，让你可以轻松地在 Grafana 里监控和可视化你的 [Confluent Cloud](https://www.confluent.io/) 平台资源。

## Confluent Cloud + Grafana Cloud

Confluent Cloud 是一个完全托管的云原生数据流平台，由 Apache Kafka® 的创始团队打造，开创了一类全新的数据基础设施——让数据流动起来。它的设计目标是成为「智能连接组织」，让来自多个来源的实时数据能在整个组织内持续流动。如果你还没在用 Confluent Cloud，[开始使用是免费的](https://www.confluent.io/get-started/)。

通过 Confluent Cloud 集成，你可以在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中监控你所有的 Confluent 资源。只需点几下就能连接你的 Confluent Cloud 账号，开始导入 Kafka 集群、connector、ksqlDB 应用和 schema registry 的指标。我们可扩展的托管 [Grafana Cloud Metrics](https://grafana.com/products/cloud/features/?pg=introducing-the-new-confluent-cloud-integration-for-grafana-cloud&plcmt=in-text#cloud-metrics) 服务兼容 Prometheus 指标——**无需 Agent，也无需自定义 exporter**。因此存放在 Grafana Cloud 中的数据可以长期保留，能用 PromQL 查询，并用预置的 Grafana dashboard 可视化。

下图是这条指标链路：

![Confluent Cloud 集成的指标链路：Grafana Cloud 用 scrape job 主动从 Metrics API 拉取，写入托管 Prometheus，再由预置 dashboard 呈现。](/images/posts/grafana/911-introducing-the-new-confluent-cloud-integration-for-grafana-cloud/01-metrics-path.svg)

## 配置 Confluent Cloud 集成

在 Confluent Cloud 中，用 console 或 CLI 创建一个 **[Cloud API Key](https://docs.confluent.io/cloud/current/monitoring/metrics-api.html#add-the-metricsviewer-role-to-a-new-service-account-in-the-ccloud-console)**，并赋予 **MetricsViewer** 角色。这个 API Key 用于授权 Grafana 抓取 Kafka 指标，因此我们建议你专门为 Grafana Cloud 集成新建一个 key。

同时记下你想要监控的资源的 Confluent Cloud Resource ID。你可以监控 Kafka、Kafka Connect、ksqlDB 和 Schema Registry 这几类组件。Confluent Cloud Resource ID 在 UI 里叫「**ID**」，在 CLI 中同样可以拿到。你也可以用 Confluent Cloud 的 [descriptors endpoint 列出可监控的资源](https://docs.confluent.io/cloud/current/monitoring/metrics-api.html#discover-available-resources)。一个 Confluent Cloud 集群的资源 ID 示例是 `lkc-or7g9`。[这个仓库](https://github.com/confluentinc/demo-grafana-metrics)里有一些生成 API Key 和获取资源 ID 的简单脚本。

### 在 Grafana Cloud 里配置 API Key 并找到资源 ID

进入 Grafana Cloud 的 **Integrations and Connections** 区域，在列表中选 Confluent Cloud。在这里你可以创建和管理任意数量的 job，也就是一组「抓取哪些资源指标」的配置。

给这个 job 起个名字，然后填入你上面创建的 Confluent Cloud API Key。记得测试连接，确认一切配置正确。

![在 Grafana Cloud 中创建 Confluent Cloud 集成的配置界面：填写 job 名称与 API Key](https://a-us.storyblok.com/f/1022730/c8ed199466/confluent-cloud-integration-grafana-cloud-configuration-ui.png)

接下来，选择你希望采集指标的资源。从下拉菜单里选 **Resource Type**，并填入你想要监控的资源 ID。

![选择资源类型并填入 Confluent Cloud Resource ID](https://a-us.storyblok.com/f/1022730/9ed20a49a4/confluent-cloud-integration-grafana-cloud-save-scrape-job-ui.png)

最后点击 **Save Scrape Job** 完成账号连接。到这里，Confluent Cloud 就会开始把你的 Confluent 资源指标推送进你的 Grafana Cloud 账号。

## 用 Grafana Cloud 监控 Confluent Cloud

配置完成后，预置的 Confluent Cloud dashboard 会被自动安装，你可以立刻跳进去可视化你的资源。dashboard 会立即开始填充数据，但完全填充可能需要几分钟。用提供的选择器，你可以过滤出特定的资源来查看。

![Confluent Cloud 预置 dashboard：Kafka 集群总览](https://a-us.storyblok.com/f/1022730/1adf5cc346/confluent-cloud-integration-grafana-cloud-dashboard-kafka-clusters.png)

首先是 Kafka 集群的总览（如上），给出 topic 上的读写速率、分区数量、活跃连接数这些关键指标。再往下可以看到 topic 级别的细节（比如已发送、已接收、已保留的字节数以及请求速率），帮助你识别出「热点 topic」。

![dashboard 中的 connector 活动视图](https://a-us.storyblok.com/f/1022730/69a96de542/confluent-cloud-integration-dashboard-connector-activity.png)

dashboard 同时也会可视化 connector 的活动（如上），让你一眼看出它们正在处理多少记录。

![dashboard 中每个 schema registry 内的 KSQL stream 与 schema 总览](https://a-us.storyblok.com/f/1022730/321a6b6429/confluent-cloud-integration-grafana-cloud-ksql-streams.png)

最后，它还会展示每个 schema registry 中包含的 KSQL stream 和 schema 的总览（如上所示）。

与所有 Grafana Cloud 集成一样，采集到的 Confluent Cloud 指标存放在你托管的 Prometheus 服务中，因此你可以继续用 PromQL 构建新的 dashboard 和告警。想了解可用的指标详情，请查阅 [Confluent Cloud 集成文档](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-confluent-cloud/?pg=introducing-the-new-confluent-cloud-integration-for-grafana-cloud&plcmt=in-text#metrics/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：这里说的「推送」是行文上的简化——实际数据流是 Grafana Cloud 按 scrape job 的配置，定期去 Confluent Cloud 的 Metrics API 拉数据，Confluent 并不会主动推。这也是为什么必须给 Grafana 一个带 **MetricsViewer**（只读指标）角色的 key：它只需要读指标，不需要改集群、发消息的权限。单独新建而不是复用现有 key，一是把权限收窄到最小，二是将来轮换或删除时不会牵动别处的业务。

## 进一步了解 Confluent Cloud 集成

面向 Grafana Cloud 的新 Confluent Cloud 集成让监控你的 Confluent Cloud 环境变得前所未有的简单，只要几步操作。有了预置 dashboard，你只需关注最重要的那些指标——并在出问题时快速发现。

想了解更多，请前往我们的 [Confluent Cloud 集成文档](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-confluent-cloud/?pg=blog&plcmt=body-txt)。

我们很期待听到你的想法，欢迎在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=blog&plcmt=body-txt) 的 [#integrations](https://app.slack.com/client/T05675Y01/C02258LJ6HY) 频道给我们反馈！

*来试试 Confluent Cloud 集成吧，就在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)——上手 metrics、logs、traces 和 dashboard 最省事的方式。看看我们慷慨的永久免费套餐和适配各种用例的方案，[立即注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **这次发布的价值在「少一层」**：过去监控 Confluent Cloud 得自己跑 exporter 再 remote_write，现在一个 scrape job 加一个 API Key 就完事，运维面缩小到「凭证管理」。
- **权限设计值得照抄**：为监控单独建一个只有 MetricsViewer 角色的 service account key，遵守最小权限，且后续轮换不影响其他业务。
- **资源 ID 是配置的核心输入**：`lkc-xxxxx` 这类 ID 决定采哪一份指标，一个 job 采一个资源；资源多了就多建几个 job，dashboard 里用选择器切换。
- **指标落在托管 Prometheus 里**，意味着预置 dashboard 只是起点：真正长期有价值的是你能用同一份数据写 PromQL 告警和自定义面板。
- **适用边界**：这套集成面向「平台侧指标」（集群、topic、connector、schema），不含消息内容本身——要做业务链路可观测，还得靠应用侧插桩。

一句话概括：把托管 Kafka 的监控成本从「维护一套采集链路」降到「管好一个只读凭证」。
