# Q2 汇总：路线图回顾与 2023 Q3 展望

> 原文标题：Q2 Round Up: Roadmap Review & Q3 2023 Look Ahead
> 原文链接：https://victoriametrics.com/blog/q2-round-up-roadmap-review-q3-2023-look-ahead/
> 发布日期：2023-07-12

---


## 核心要点

- 在 arm64 机器上支持 Kafka producer 与 consumer
- 在生产负载下，所需磁盘空间与内存最多比 ElasticSearch 少 10x
- ComputerWeekly：KubeCon 2023 - Container No-brainers
- Q1 Roadmap Review & Q2 2023 Look Ahead
- 非常感谢参加我们最近线上 meetup 的每一位，我们在其中讨论了 2023 年 Q2 的一些亮点，包括重点特性、VictoriaMetrics 的 2023 路线图，当然还有

## 导读

非常感谢参加我们最近[线上 meetup](https://www.youtube.com/watch?v=yt0ukL5X2pQ&t=239s) 的每一位，我们在其中讨论了 2023 年 Q2 的一些亮点，包括重点特性、VictoriaMetrics 的 2023 路线图，当然还有：（全文分 6 个小节展开。）

---

[VictoriaLogs 的发布！](https://victoriametrics.com/blog/victorialogs-release/)

本文中，我们想分享这些亮点的总结。

## **VictoriaMetrics 在 2023 Q2 的新东西**

### 1. 在开源版 VictoriaMetrics 中发布 Graphite 查询语言

支持 [Grafana 中 Graphite 数据源](https://grafana.com/docs/grafana/latest/datasources/graphite/)所需的 Graphite 查询 API：

- [Render API](https://docs.victoriametrics.com/victoriametrics/integrations/graphite/#render-api)
- [Metrics API](https://docs.victoriametrics.com/victoriametrics/integrations/graphite/#metrics-api)
- [Tags API](https://docs.victoriametrics.com/victoriametrics/integrations/graphite/#tags-api)

从 VictoriaMetrics [v1.90](https://docs.victoriametrics.com/victoriametrics/changelog/#v1900) 起可用

更多内容见 [Graphite API 用法文档](https://docs.victoriametrics.com/victoriametrics/integrations/graphite/#graphite-api-usage) 和/或我们的[公告博客](https://victoriametrics.com/blog/graphite-query-language-opensource/)。

[](https://victoriametrics.com/blog/graphite-query-language-opensource/)

### 2. VictoriaMetrics 现在支持 Windows！

为以下组件发布 Windows 二进制包：

- [单机版 VictoriaMetrics](https://docs.victoriametrics.com/)
- [集群版 VictoriaMetrics](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/)
- [vmbackup](https://docs.victoriametrics.com/victoriametrics/vmbackup/) 与 [vmrestore](https://docs.victoriametrics.com/victoriametrics/vmrestore/)

从 VictoriaMetrics [v1.90](https://docs.victoriametrics.com/victoriametrics/changelog/#v1900) 起可用

[](https://docs.victoriametrics.com/quick-start/)

### 3. vmui 的新特性

- 支持 Heatmap
- Relabeling playground
- WITH 模板 playground
- Cardinality explorer 变更追踪
- vmui 能检测未匹配任何 series 的表达式

在这里看它们的实际效果：<https://play.victoriametrics.com/>

[](https://play.victoriametrics.com/)

### 4. vmauth 改进

- 按 IP 过滤进入请求
- 为未授权用户把请求代理到指定的后端
- 为未匹配的请求提供默认路由
- 当当前选中的后端不可达时，自动在剩余后端上重试 POST 请求

细节见这里：<https://docs.victoriametrics.com/victoriametrics/vmauth/>

### 5. vmagent Kafka 集成改进

- 在 arm64 机器上支持 Kafka producer 与 consumer
- 可通过 -kafka.consumer.topic.concurrency 调整 consumer 并发度
- 在从 Kafka 消费数据或向 Kafka 推送数据时支持 [VictoriaMetrics remote write 协议](https://docs.victoriametrics.com/victoriametrics/vmagent/#victoriametrics-remote-write-protocol)

细节见这里：<https://docs.victoriametrics.com/victoriametrics/integrations/kafka/>

### 6. vmalert 的新特性

- vmalert 能检测未匹配任何 series 的告警规则
- 针对告警规则与 recording rules 的告警

[](https://docs.victoriametrics.com/victoriametrics/vmalert/)

细节见这里：<https://docs.victoriametrics.com/victoriametrics/vmalert/>

> 💡 **译注**：`vmalert_alerting_rules_last_evaluation_series_fetched` 这类「监控监控系统自身」的指标，是可观测性体系里的一个成熟模式——自监控（self-monitoring）。它的价值在于：当告警系统本身失效（规则写错、selector 失效、上游指标消失）时，通常**不会有任何告警发出**，因为它本来就不该发；这种「静默的失效」比「错误的告警」更难发现。因此必须把「规则是否真的匹配到数据」变成一条可被观测、可被告警的指标。VictoriaMetrics 后续在 `self-monitoring` 方向上持续投入，也是同一逻辑的延伸。

## **2023 路线图回顾**

以下特性正在开发中：

- Grafana datasource plugin
- Grafana datasource plugin：WITH 模板支持
- 支持 OpenTelemetry 摄入协议

更详细的路线图回顾更新，请观看我们最近线上 meetup 的这段节选：<https://www.youtube.com/watch?v=yt0ukL5X2pQ&t=3323s>

## **宣布 VictoriaLogs**

上一季度对我们最大的新闻，当然就是期待已久的 VictoriaLogs 发布！

VictoriaLogs 由工程师为工程师打造，是我们新的开源可扩展日志方案。它建立在自 VictoriaMetrics 创立以来一直坚持的同一套原则之上：

- 简单
- 可靠
- 成本高效

关键亮点包括：

- 在生产负载下，所需磁盘空间与内存最多比 ElasticSearch 少 10x
- 比 ElasticSearch 与 Grafana Loki 更易配置与运维
- [LogsQL](https://victoriametrics.com/products/logsql)：一门简单却强大的查询语言

在这里获取全部细节：

- [公告博客](https://victoriametrics.com/blog/victorialogs-release/)
- [产品页](https://victoriametrics.com/products/victorialogs/)
- [文档](https://docs.victoriametrics.com/victorialogs/)
- [LogsQL 页面](https://victoriametrics.com/products/logsql/)

[](https://victoriametrics.com/products/victorialogs/)

## **Q2 VictoriaMetrics 线上 Meetup**

关于本博客所涉主题的更详细描述与讨论，请观看我们今年第二次线上 meetup 的录像。感谢所有参与 meetup 的朋友——你可以在这里观看录像：

<https://www.youtube.com/watch?v=yt0ukL5X2pQ&t=3323s>

## **媒体报道中的 VictoriaMetrics！**

过去几个月我们获得了一些不错的媒体报道，以及一些社区驱动的文章——感谢这些内容，如果你想就我们所做的事与我们交流，或对我们能帮忙的文章有任何建议，请告诉我们。

- Forbes：[The Agility in Cloud Observability](https://www.forbes.com/sites/adrianbridgwater/2023/07/05/the-agility-in-cloud-observability/)
- Datanami：[Why Roblox picked VictoriaMetrics for Observability Data Overhaul](https://www.datanami.com/2023/05/30/why-roblox-picked-victoriametrics-for-observability-data-overhaul/)
- ComputerWeekly：[KubeCon 2023 - Container No-brainers](https://www.computerweekly.com/blog/Open-Source-Insider/KubeCon-CloudNativeCon-2023-Container-no-brainers)
- Digitalization World：[Turbocharge your data monitoring while slashing costs](https://sdc-channel.news/blogs/57501/turbocharge-your-data-monitoring-whilst-slashing-costs)
- vm-blog：[Pushing your platform full stream ahead](https://vmblog.com/archive/2023/04/03/pushing-your-platform-full-stream-ahead.aspx#.ZCrgKi1Q1p9)

- RTFM（英文）：[VictoriaMetrics: An overview and its use instead of Prometheus](https://rtfm.co.ua/en/victoriametrics-an-overview-and-its-use-instead-of-prometheus/)
- RFTM（乌克兰文）：[VictoriaMetrics: знайомство та використання замість Prometheus](https://rtfm.co.ua/victoriametrics-znajomstvo-ta-vikoristannya-zamist-prometheus/)
- dbi-services：[Prometheus vs VictoriaMetrics](https://www.dbi-services.com/blog/prometheus-vs-victoriametrics/)
- dbi-services：[Migrating Monitoring Data from Prometheus to VictoriaMetrics](https://www.dbi-services.com/blog/migrating-monitoring-data-from-prometheus-to-victoriametrics/)

## **我们近期的博客文章**

补看我们最新的博客文章，如果你想在后续博客中看到某些主题，请告诉我们。

- [VictoriaMetrics bolsters move from monitoring to observability with VictoriaLogs release](https://victoriametrics.com/blog/victorialogs-release/)
- [Never-firing alerts: What they are and how to deal with them](https://victoriametrics.com/blog/never-firing-alerts/)
- [How to use VictoriaMetrics for monitoring with Netdata Agent](https://victoriametrics.com/blog/using-victoriametrics-and-netdata/)
- [Releasing Graphite Query Language in Open Source VictoriaMetrics](https://victoriametrics.com/blog/graphite-query-language-opensource/)
- [Q1 Roadmap Review & Q2 2023 Look Ahead](https://victoriametrics.com/blog/q1-roadmap-review-2023/)

这就是我们 2023 Q2 的总结！

与往常一样，我们欢迎你的反馈与问题，请随意使用下方评论区！

下图示意 2023 年 Q2 交付内容与 Q3 在研内容的对应关系：

```
   ┌────────────────────────── Q2 2023 已交付 ──────────────────────────┐
   │                                                                    │
   │  查询兼容性          平台覆盖            vmui                       │
   │  ┌────────────────┐  ┌──────────────┐  ┌────────────────────────┐  │
   │  │ Graphite 查询  │  │ Windows 二进制│  │ Heatmap                │  │
   │  │ Render API     │  │ single-node  │  │ Relabeling playground  │  │
   │  │ Metrics API    │  │ cluster      │  │ WITH 模板 playground   │  │
   │  │ Tags API       │  │ vmbackup     │  │ 基数变更追踪           │  │
   │  │ (v1.90 起开源) │  │ vmrestore    │  │ 空结果表达式检测       │  │
   │  └────────────────┘  └──────────────┘  └────────────────────────┘  │
   │                                                                    │
   │  接入 / 治理                         告警 / 可靠性                  │
   │  ┌────────────────────────────────┐  ┌───────────────────────────┐ │
   │  │ vmauth: IP 过滤 / 默认路由 /   │  │ vmalert: 零匹配规则检测   │ │
   │  │         POST 自动重试          │  │ vmalert: 规则自身的告警   │ │
   │  │ vmagent: Kafka arm64 / 并发度  │  └───────────────────────────┘ │
   │  │          / VM remote write     │                                │
   │  └────────────────────────────────┘                                │
   │                                                                    │
   │  ★ 最大新闻：VictoriaLogs 发布（存储省 10x，LogsQL 查询语言）      │
   └────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
   ┌────────────────────────── Q3 2023 在研 ────────────────────────────┐
   │  · Grafana datasource plugin                                       │
   │  · Grafana datasource plugin：WITH 模板支持                        │
   │  · 支持 OpenTelemetry 摄入协议                                     │
   └────────────────────────────────────────────────────────────────────┘
```

---

## 总结

**关键结论**

- 在 arm64 机器上支持 Kafka producer 与 consumer
- 在生产负载下，所需磁盘空间与内存最多比 ElasticSearch 少 10x
- ComputerWeekly：KubeCon 2023 - Container No-brainers

**行文脉络**

- **VictoriaMetrics 在 2023 Q2 的新东西**
- **2023 路线图回顾**
- **宣布 VictoriaLogs**
- **Q2 VictoriaMetrics 线上 Meetup**
- **媒体报道中的 VictoriaMetrics！**
- **我们近期的博客文章**

*（本段由正文结构与核心要点自动整理。）*
