# 2024 Q2 回顾：VictoriaMetrics 与 VictoriaLogs 更新

> 原文标题：Q2 2024 Round Up: VictoriaMetrics & VictoriaLogs Updates
> 原文链接：https://victoriametrics.com/blog/q2-2024-round-up-victoriametrics-and-victorialogs-updates/
> 发布日期：2024-07-05

---


## 核心要点

- 相比 Elasticsearch，最多节省 30 倍内存与 15 倍磁盘空间
- 20（！）个 VictoriaLogs 版本发布 😎
- 试试使用持久卷的单节点 VictoriaLogs：它能把 Kubernetes 上 1TB 的生产日志压缩到 20GB
- Slack 用户：3.4K
- Telegram 用户：2K

## 导读

非常感谢所有参加我们最近这场[线上 meetup](https://www.youtube.com/watch?v=hzlMA_Ae9_4)的朋友，活动中我们讨论了一些 2024 Q2 的亮点，包括功能亮点、VictoriaMetrics 的 2024 路线图，以及 VictoriaLogs 的全部最新消息！（全文分 13 个小节展开。）

---

在这篇博文中，我们想分享这些亮点的摘要。

## 最新社区数据

- 下载量：6.5 亿+
- [Slack](https://slack.victoriametrics.com/) 用户：3.4K
- [Telegram](https://t.me/VictoriaMetrics_en) 用户：2K
- 贡献者：254
- 20（！）个 [VictoriaLogs](https://victoriametrics.com/products/victorialogs/) 版本发布 😎
- GitHub 上 15K stars

## VictoriaMetrics 在 2024 Q2 的新变化

### 新功能亮点

**支持 Let's Encrypt**

所有 VictoriaMetrics Enterprise 组件都支持通过 Let's Encrypt 服务，为对外提供服务的 HTTPS server 自动签发 TLS 证书。[了解更多](https://docs.victoriametrics.com/victoriametrics/#automatic-issuing-of-tls-certificates)。

**VictoriaMetrics k8s operator**

Operator 简化了 VictoriaMetrics cluster 的安装、升级与管理。[查看全部最新特性](https://github.com/VictoriaMetrics/operator/releases)。

**[Helm chart: victoriametrics-distributed](https://github.com/VictoriaMetrics/helm-charts/tree/master/charts/victoria-metrics-distributed)**

该 chart 会在多个可用区（Availability Zone）上部署多个 VictoriaMetrics cluster 实例：

- 提升可靠性
- 更快的读取查询
- 易于维护

查看全部最新特性更新，见[这里](https://docs.victoriametrics.com/changelog/)。

## 云上的 VictoriaMetrics：更新

- [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 试用期延长至 30 天，从你创建第一个 deployment 时开始计算
- 新的 API Keys
  - 提供全局与按 deployment 两种作用域
  - 支持告警规则与 recording rules 管理
- 新的告警与 recording rules
  - 可通过 UI 与 API 上传 recording rules 与告警规则
  - 无额外费用
  - 内置 Alertmanager
  - 每个 deployment 独立安装 vmalert 与 alertmanager
  - 全部告警总览
  - 单条告警的深度视图
  - 支持 silences，并完全掌控 AM 配置
- Monitoring 标签页更新
  - 更好的 UI 与导航
  - 每个 panel 都有说明
- 集成方面的更新
  - Managed Prometheus
  - 兼容主流写入协议
    - OpenTelemetry、InfluxDB、DataDog、NewRelic、OpenTSDB 与 Graphite
  - Grafana Cloud
  - AWS PrivateLink

## VictoriaLogs 最新进展：一周年快乐

- [面向日志的开源数据库](https://victoriametrics.com/products/victorialogs/)
- 易于部署与运维——单个可执行文件，默认配置即可用
- 对结构化日志与纯文本日志都能很好地工作
- 相比 Elasticsearch，最多节省 30 倍内存与 15 倍磁盘空间
- 为 VictoriaLogs 提供简单而强大的查询语言——[LogsQL](https://victoriametrics.com/products/logsql/)

[](https://victoriametrics.com/blog/q2-2024-round-up-victoriametrics-and-victorialogs-updates/victorialogs-one-year-anniversary.webp)

## 新功能亮点

- 改进的查询 HTTP API
- 新增 `/select/logsql/tail` HTTP endpoint，可用于[实时 tail LogsQL 查询结果](https://docs.victoriametrics.com/victorialogs/logsql/)
- 支持通过 Syslog 协议写入数据
- 自动解析 Syslog 字段
- 支持的传输方式：
  - UDP
  - TCP
  - TCP+TLS
- 支持 gzip 与 deflate 压缩
- 可为不同的 TCP 与 UDP 端口配置不同的参数
- 基于（hostname, app_name, app_id）字段自动划分 log streams

[查看 VictoriaLogs 全部最新特性](https://docs.victoriametrics.com/victorialogs/changelog/)

## LogsQL 改进

最新这批特性聚焦于分析能力的增强：

我们很高兴地分享，我们的查询语言 LogsQL 现在可用于日志分析——无论数据以何种方式封装（json、syslog），都能从消息中提取子字段，并支持增强型过滤器。

- 过滤简写
- `week_range` 与 `day_range` 过滤器
- Limiters
- 日志分析
- 数据提取与转换
- 附加过滤
- 排序

更多细节请访问 [LogsQL 文档](https://docs.victoriametrics.com/victorialogs/logsql/)

## VictoriaLogs 路线图

- 支持通过 OpenTelemetry 协议接收日志
- 基于 HTTP 查询 API 的 VMUI 改进
- 改进 VictoriaLogs 的 Grafana 插件
- Cluster 版本
  - 试试单节点 VictoriaLogs：它在生产环境可以替代 30 节点的 Elasticsearch 集群
- 将历史数据透明迁移到 S3 等对象存储
  - 试试使用持久卷的单节点 VictoriaLogs：它能把 Kubernetes 上 1TB 的生产日志压缩到 20GB

查看 [VictoriaLogs 路线图](https://docs.victoriametrics.com/victorialogs/roadmap/)

也请看看新的 [VictoriaLogs PlayGround](https://play-vmlogs.victoriametrics.com/)

## 2024 Q2 VictoriaMetrics 线上 meetup

关于本文所涵盖话题的更详细描述与讨论，请观看我们今年第二场线上 meetup 的录像。

特别感谢来自 Blackswift 的 Alexis Ducastel 与来自 Millersoft 的 Calum Miller 带来的嘉宾分享！

感谢所有参与 meetup 的朋友——你可以在这里观看录像，并请[订阅我们的 YouTube 频道](https://bit.ly/VictoriaMetrics-Youtube)。

[VictoriaMetrics Meetup June 2024 - VictoriaLogs Update](https://www.youtube.com/watch?v=hzlMA_Ae9_4&t=207s)

## 社区播客与演讲

- [Measure PromQL / MetricsQL Expression Complexity](https://www.youtube.com/watch?v=lDyxBqoC_ww&list=PLXT8DSiuv5ylmEbeWptT-512GpOF8_Ppj&index=2) | Roman Khavronenko | Conf42 Observability 2024
- [Monitoring the Future: Insights from VictoriaMetrics](https://www.youtube.com/watch?v=FUDUCfG-oBo&list=PLXT8DSiuv5ylmEbeWptT-512GpOF8_Ppj&index=1) with Aliaksandr Valialkin | Live On Production Podcast
- Roman Khavronenko - [How to monitor the monitoring in open source projects](https://www.youtube.com/watch?v=CJcKUIoD-gs&list=PLXT8DSiuv5ylmEbeWptT-512GpOF8_Ppj&index=4) | Schrödinger Hat
- Roman Khavronenko: [Grafana Mimir and VictoriaMetrics: Performance Tests](https://www.youtube.com/watch?v=tsNbDdGEjoo&list=PLXT8DSiuv5ylmEbeWptT-512GpOF8_Ppj&index=5) | Data Miner
- [VictoriaMetrics Internals with Alex and Roman @victoriametrics](https://www.youtube.com/watch?v=umEw0PODDjs&list=PLXT8DSiuv5ylmEbeWptT-512GpOF8_Ppj&index=3) | The Geek Narrator
- [Solving monitoring scalability challenges with VictoriaMetrics](https://www.youtube.com/watch?v=-jzNpa-3JMQ) | ITGix
- 法语：[Observabilité : dépoussiérer Prometheus avec VictoriaMetrics](https://www.youtube.com/watch?v=bzLtWjUj2k0) | Julien Briault | Devoxx France
- 法语（新剧集）：[Série sur VictoriaMetrics, une technologie prometteuse pour le stockage, la collecte et l'exploitation des métriques](https://www.youtube.com/watch?v=5256wndpyOI&t=35s) | xavki

## 加入 VictoriaMetrics 用户 meetup 小组

我们也开始组织线下 meetup 了，欢迎加入以下任意一个小组。如果你想在尚未列出的城市发起小组，请在评论区告诉我们。

- [柏林](https://www.meetup.com/monitoring-observability-victoriametrics-berlin/)
- [克拉科夫](https://www.meetup.com/monitoring-observability-victoriametrics-krakow/)
- [伦敦](https://www.meetup.com/monitoring-and-observability-victoriametrics-london/)
- [巴黎](https://www.meetup.com/open-source-monitoring-observability-victoriametrics/)
- [旧金山](https://www.meetup.com/monitoring-observability-victoriametrics-san-francisco/)
- 其他城市？告诉我们！

## 在哪里遇见我们的团队：即将到来的演讲与活动

- [DevConf.US, Boston](https://pretalx.com/devconf-us-2024/talk/XPTRR3/)，8 月 14-16 日
- [KubeCon China](https://events.linuxfoundation.org/kubecon-cloudnativecon-open-source-summit-ai-dev-china/)，香港，8 月 21-23 日
- [PromCon Europe](https://promcon.io/2024-berlin/)，柏林，9 月 11-12 日
- [KubeCon North America](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/)，盐湖城，11 月 12-15 日
- 留意即将到来的用户 meetup 日期

## 媒体报道中的 VictoriaMetrics！

过去几个月我们获得了一些不错的媒体报道，也有一些社区文章发表——谢谢大家，如果你想和我们聊聊我们在做的事，或者对我们可以协助的文章有任何建议，请告诉我们。

- [KubeCon24: VictoriaMetrics' Simpler Alternative to Prometheus](https://thenewstack.io/kubecon24-victoriametrics-simpler-alternative-to-prometheus/)
- [VictoriaMetrics Machine Learning takes monitoring to the next level](https://digitalisationworld.com/news/67266/victoriametrics-machine-learning-takes-monitoring-to-the-next-level)
- [OpenTelemetry Is Too Complicated, VictoriaMetrics Says](https://www.datanami.com/2024/04/01/opentelemetry-is-too-complicated-victoriametrics-says/)
- [AI and Machine Learning will not save the planet (yet)](https://www.techradar.com/pro/ai-and-machine-learning-will-not-save-the-planet-yet)
- [How VictoriaMetrics' open source approach led to mass industry adoption](https://tech.eu/2024/05/03/how-victoriametrics-open-source-approach-led-to-mass-industry-adoption/)
- [Green coding - VictoriaMetrics: The efficiency vs complexity trade-off](https://www.computerweekly.com/blog/CW-Developer-Network/Green-coding-VictoriaMetrics-The-efficiency-vs-complexity-trade-off)
- [How will energy prices affect data center costs in 2024 and beyond?](https://www.itpro.com/infrastructure/data-centres/how-will-energy-prices-affect-data-center-costs-in-2024-and-beyond)
- [VictoriaMetrics slashes data storage bills by 90%](https://msp-channel.com/news/67792/victoriametrics-slashes-data-storage-bills-by-90)
- [Millions forced to use brain as OpenAI's ChatGPT takes morning off](https://www.theregister.com/2024/06/04/openai_chatgpt_outage/)

## 我们最近的博文

- [通过 Managed VictoriaMetrics 监控 Proxmox VE](https://victoriametrics.com/blog/proxmox-monitoring-with-vmcloud/)
- [托管监控入门](https://victoriametrics.com/blog/introduction-to-managed-monitoring/)
- [如何降低监控开销：在数据上更聪明](https://victoriametrics.com/blog/reducing-costs-p2/)
- [VictoriaMetrics 以全球最具成本效益的监控方案削减 90% 数据存储账单](https://victoriametrics.com/blog/victoriametrics-slashes-data-storage-bills-with-worlds-most-cost-efficient-monitoring/)
- [ilert 如何通过 VictoriaMetrics 集成增强你的监控能力](https://victoriametrics.com/blog/using-victoriametrics-and-ilert/)

2024 Q2 的总结就到这里！

一如既往，我们欢迎你的反馈与问题，请随意使用下方评论区！

下图概括了这一季度扩展的接入方式与产品边界：

```
        写入侧（ingestion）                       存储 / 查询侧
  ┌──────────────────────────┐            ┌───────────────────────────┐
  │ Prometheus remote_write  │            │  VictoriaMetrics           │
  │ OpenTelemetry (OTLP)     │            │  ┌─────────────────────┐   │
  │ InfluxDB line protocol   │───────────▶│  │ vminsert → vmstorage│   │
  │ DataDog / NewRelic       │            │  │        ↓            │   │
  │ OpenTSDB / Graphite      │            │  │ vmselect（MetricsQL）│   │
  │ Syslog (UDP/TCP/TCP+TLS) │            │  └─────────────────────┘   │
  └──────────────────────────┘            └───────────┬───────────────┘
                                                      │
                        ┌─────────────────────────────┴──────────────┐
                        ▼                                            ▼
              ┌──────────────────┐                        ┌────────────────────┐
              │ VictoriaLogs     │                        │ Grafana / VMUI     │
              │ LogsQL + tail    │                        │ dashboards、告警    │
              │ 单节点 / cluster │                        └────────────────────┘
              └──────────────────┘
```

> 💡 **译注**：文中的「Availability Zone（可用区）」指同一地域内电力与网络相对独立的机房单元，`victoriametrics-distributed` chart 把这些 cluster 实例分散到多个 AZ，从而在一个 AZ 故障时仍可查询——这也是「更快读取查询」的来源：查询可以就近路由到本地 AZ 的实例。另外，VictoriaLogs 的「cluster 版本」在这篇写作时仍在路线图上，因此作者特意强调先用单节点版本验证「单节点替代 30 节点 Elasticsearch」的可行性。

- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [roadmap](https://victoriametrics.com/blog/tags/roadmap/)
- [achievements](https://victoriametrics.com/blog/tags/achievements/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [database](https://victoriametrics.com/blog/tags/database/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [timeseries](https://victoriametrics.com/blog/tags/timeseries/)
- [victorialogs](https://victoriametrics.com/blog/tags/victorialogs/)
- [logs management](https://victoriametrics.com/blog/tags/logs-management/)
- [observability](https://victoriametrics.com/blog/tags/observability/)

---

## 总结

**关键结论**

- 相比 Elasticsearch，最多节省 30 倍内存与 15 倍磁盘空间
- 20（！）个 VictoriaLogs 版本发布 😎
- 试试使用持久卷的单节点 VictoriaLogs：它能把 Kubernetes 上 1TB 的生产日志压缩到 20GB

**行文脉络**

- 最新社区数据
- VictoriaMetrics 在 2024 Q2 的新变化
- 云上的 VictoriaMetrics：更新
- VictoriaLogs 最新进展：一周年快乐
- 新功能亮点
- LogsQL 改进
- VictoriaLogs 路线图
- 2024 Q2 VictoriaMetrics 线上 meetup

*（本段由正文结构与核心要点自动整理。）*
