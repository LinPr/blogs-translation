# Q1 路线图回顾与 2023 Q2 展望

> 原文标题：Q1 Roadmap Review & Q2 2023 Look Ahead
> 原文链接：https://victoriametrics.com/blog/q1-roadmap-review-2023/
> 发布日期：2023-04-19

---


## 核心要点

- 103 个 bug 修复
- 12 个版本，从 1.86 到 1.89
- Data Centre & Network News：VictoriaMetrics announces 252% growth in 2022
- config rules 支持 GCS 与 S3
- VictoriaMetrics remote write 协议能把网络流量成本降低 2x-4x！

## 导读

在最近的[线上 meetup](https://www.youtube.com/watch?v=Gu96Fj2l7ls&t=1780s) 中，VictoriaMetrics 创始人团队讨论了 2023 年 Q1 的一些亮点，包括重点特性、VictoriaMetrics 的 2023 路线图，以及首次介绍即将推出的 VictoriaLogs。（全文分 7 个小节展开。）

---

本文中，我们想分享这些亮点的总结，并提前告知未来几周、几个月在哪里能找到我们的团队——首先是参加 [KubeCon Europe 2023](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/)。

让我们看看今年年初的一些亮点！

## **VictoriaMetrics 2023 Q1 数据**

从下面的数字可以看到，Vicky 社区与我们的团队在贡献方面都很忙碌——非常感谢每一位参与者！

- 180+ 个 issue
  260+ 个 PR
- 40 位贡献者
- 12 个版本，从 1.86 到 1.89：
  - 114 个新特性
  - 103 个 bug 修复

## **VictoriaMetrics 在 2023 Q1 的新东西**

### **VictoriaMetrics 企业版**

- config rules 支持 GCS 与 S3

### **Streaming Aggregation**

- StatsD 的替代方案
  - 统计输入 sample 数量
  - 对输入指标求和
  - 对输入指标计算分位数
  - 对输入指标计算直方图
- 更高效的 recording rules 替代方案
- 减少存储的 sample 数量

[](https://victoriametrics.com/blog/q1-roadmap-review-2023/image1.webp)

### **VictoriaMetrics Remote Write 协议**

- VictoriaMetrics remote write 协议能把网络流量成本降低 2x-4x！

更多细节也可阅读这篇博客：[Save network costs with VictoriaMetrics remote write protocol](https://victoriametrics.com/blog/victoriametrics-remote-write/)。

### **vmui 特性**

- 暗色主题
- Explore 模式
- 常驻 tooltip
- Cardinality explorer

## **VictoriaMetrics 路线图回顾：接下来有什么**

- 支持 OpenTelemetry 摄入协议
- vmalert：规则管理 UI
- vmalert：hysteresis 支持
- 2023 路线图中已发布的特性：
  - vmui explore tab
  - [Grafana Data Source Plugin](https://github.com/VictoriaMetrics/grafana-datasource)
  - Grafana datasource plugin：query trace

[观看我们 3 月线上 meetup 的录像](https://www.youtube.com/watch?v=Gu96Fj2l7ls)，Roman 在其中介绍了 VictoriaMetrics 当前的路线图。

> 💡 **译注**：Streaming aggregation（流式聚合）值得单独说明。传统做法是先用 vmagent 采集原始 sample 全部写入 TSDB，再用 recording rules 在库内定期聚合——代价是「原始高基数数据全量落盘」。流式聚合把聚合这一步提前到 vmagent 里，只把聚合结果写库，原始 sample 直接丢弃。它因此成为 StatsD 的替代（StatsD 正是「客户端先聚合再上报」的模式），同时显著减少存储的 sample 数量。代价是原始数据不可回溯——所以它适合那些「只要聚合值、不需要逐条明细」的指标。

## **VictoriaLogs 预览**

当然，最大的新闻是即将推出的 VictoriaLogs 的预览与预告！

以下是亮点总结：

**VictoriaLogs 是什么**

- 来自 VictoriaMetrics 的开源日志管理系统
- 易于部署与运维
- 支持垂直与水平扩展
- 针对低资源占用（CPU、内存、磁盘空间）优化
- 接受 Logstash 与 Fluentbit 以 Elasticsearch 格式发送的数据
- 接受 Promtail 以 Loki 格式发送的数据
- 支持 Loki 的 stream 概念
- 提供易于使用又强大的查询语言——LogsQL

完整的介绍请[观看 Aliaksandr](https://www.youtube.com/watch?v=Gu96Fj2l7ls) 讲述 VictoriaLogs 的一些初期细节。

最后，让我们看看未来几个月能在哪里找到我们的团队，以及我们最近的一些新闻。

## **在哪里找到 VictoriaMetrics**

以下是未来几周/几个月你能找到我们的地方汇总：我们很想与你线下见面交谈，或在线上演讲中与你交流。

- 4 月 17 日：[Cloud Native Rejekts](http://eventbrite.com/e/465064138357)，阿姆斯特丹
- 4 月 17 日至 21 日：[KubeCon Europe](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/)，阿姆斯特丹
- 5 月 15 日：[SloConf](https://www.sloconf.com/)（线上）
- 5 月 22 日至 24 日：[Percona Live](https://www.percona.com/live/conferences)，丹佛
- 6 月 26 日至 28 日：[Monitorama](https://monitorama.com/2023/pdx.html)，波特兰
- 6 月 26 日至 28 日：[GopherCon Europe](https://gophercon.eu/)，柏林

我们期待在上述一场或多场活动中与你相遇！

如果你知道并推荐我们参加某些活动，请告诉我们！

## **VictoriaMetrics 近期博客**

- [Save network costs with VictoriaMetrics remote write protocol](https://victoriametrics.com/blog/victoriametrics-remote-write/)
- [VictoriaMetrics Long-Term Support (LTS): Commitment, Current and Next LTS Versions](https://victoriametrics.com/blog/lts-status-h1-2023/)
- [Rules backfilling via vmalert](https://victoriametrics.com/blog/rules-replay/)
- [Monitoring benchmark: how to generate 100 million samples/s of production-like data](https://victoriametrics.com/blog/benchmark-100m/)
- [Latest updates about backup components of VictoriaMetrics](https://victoriametrics.com/blog/latest-updates-for-backup-compnents-2023-q1/)

## **媒体报道中的 VictoriaMetrics**

- ComputerWeekly：[Is it time for time series databases?](https://www.computerweekly.com/blog/Open-Source-Insider/Is-it-time-for-time-series-databases)
- datanami：[Open source time series database VictoriaMetrics sees significant growth](https://www.datanami.com/2023/01/26/open-source-times-series-database-victoriametrics-sees-significant-growth/)
- Data Centre & Network News：[VictoriaMetrics announces 252% growth in 2022](https://dcnnmagazine.com/news/victoriametrics-growth-2022/)
- Information Age：[Kubernetes Best Monitoring Tools](https://www.information-age.com/kubernetes-monitoring-best-tools-123501818/)
- Intelligent CIO：[VictoriaMetrics leads sustainable monitoring - slashing corporate energy usage by up to 90%](https://www.intelligentcio.com/north-america/2023/03/02/victoriametrics-leads-sustainable-data-monitoring-slashing-corporate-energy-usage-by-up-to-90/)
- Connected Technology Solutions：[Sustainable data monitoring for high performance](https://connectedtechnologysolutions.co.uk/sustainable-data-monitoring-for-high-performance/?utm_content=240538211&utm_medium=social&utm_source=twitter&hss_channel=tw-1009364910281805824)
- The Stack：[One to watch - The story of a startup from Ukraine](https://thestack.technology/one-to-watch-victoriametrics-the-story-of-a-startup-from-ukraine/amp/)
- ComputerWeekly：[KubeCon + CloudNativeCon 2023: Container no-brainers](https://www.computerweekly.com/blog/Open-Source-Insider/KubeCon-CloudNativeCon-2023-Container-no-brainers)

与往常一样，我们欢迎你的反馈与问题，请随意使用下方评论区！

下图示意 VictoriaLogs 如何兼容现有日志采集生态：

```
   ┌───────────────┐   Elasticsearch 格式   ┌───────────────────────────┐
   │  Logstash     │───────────────────────▶│                           │
   └───────────────┘                        │                           │
   ┌───────────────┐   Elasticsearch 格式   │       VictoriaLogs        │
   │  Fluentbit    │───────────────────────▶│                           │
   └───────────────┘                        │  ┌─────────────────────┐  │
   ┌───────────────┐      Loki 格式         │  │ stream 概念（同 Loki）│ │
   │  Promtail     │───────────────────────▶│  ├─────────────────────┤  │
   └───────────────┘                        │  │ LogsQL 查询语言      │ │
                                            │  └─────────────────────┘  │
                                            └─────────────┬─────────────┘
                                                          │
                                                          ▼
                                            ┌───────────────────────────┐
                                            │ Grafana / vmui 查询日志    │
                                            └───────────────────────────┘

   要点：采集端不用改，只把后端从 ES / Loki 换成 VictoriaLogs
```

---

## 总结

**关键结论**

- 103 个 bug 修复
- 12 个版本，从 1.86 到 1.89
- Data Centre & Network News：VictoriaMetrics announces 252% growth in 2022

**行文脉络**

- **VictoriaMetrics 2023 Q1 数据**
- **VictoriaMetrics 在 2023 Q1 的新东西**
- **VictoriaMetrics 路线图回顾：接下来有什么**
- **VictoriaLogs 预览**
- **在哪里找到 VictoriaMetrics**
- **VictoriaMetrics 近期博客**
- **媒体报道中的 VictoriaMetrics**

*（本段由正文结构与核心要点自动整理。）*
