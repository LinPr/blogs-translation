# Grafana 社区的 10 个热门话题

> 原文标题：10 trending topics in the Grafana community
> 原文链接：https://grafana.com/blog/10-trending-topics-in-the-grafana-community/
> 发布日期：2025-01-18

---


## 核心要点

- 它能让你的指标扩展到 10 亿活跃序列（甚至更多），同时具备高可用、持久化存储以及面向长时间范围的极快查询性能
- 如何实现 ErrorHandler 在 k6 中记录错误
- Grafana k6 入门：为什么可观测性需要测试
- 组织你的 Grafana k6 性能测试套件：上手最佳实践
- 用 k6 解释各类性能测试类型

## 导读

当社区成员把自己的 Grafana 故事与最佳实践分享给他人时——无论是在 meetup 上演讲、写博客，还是录制视频教程——这确实是双赢。它通过知识分享让更广大的社区受益，同时也为你提供了一个展示*你自己*专业能力的平台，还可能为你铺平[成为 Grafana Champion](https://grafana.com/community/champions/?pg=blog&plcmt=body-txt) 的道路。（全文分 2 个小节展开。）

---

[今天就提交你的社区内容创意！](https://grafana-labs.typeform.com/community/?typeform-source=www.google.com/?pg=blog&plcmt=body-txt)

但我们知道，要挑出一个具体的主题来演讲或写作并不容易。因此，本文希望借由分享过去一年 Grafana 社区内最受欢迎的一些话题，为你带来一点灵感。

为了整理下面的清单，我们考察了 Grafana 社区成员中最常讨论的一些话题。这涉及分析来自 [Grafana.com](https://grafana.com/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)、[Grafana Community Slack Workspace](https://slack.grafana.com/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)、我们 70 多个 [meetup 小组](https://www.meetup.com/pro/grafana/)、LinkedIn、Stack Overflow、Reddit、Medium、X 以及 YouTube 的社区数据。

清单上的话题相当宽泛，也经久不衰。如果你想进一步深挖，可以在我们的[社区论坛](https://community.grafana.com/top?ascending=false&order=views&period=all&pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)上搜索每个话题以获取更多细节。针对每个话题，我们还提供了相关内容示例，包括博客文章、YouTube 视频、会议演讲等。

## Grafana 社区的热门话题

### 1. 可视化、Dashboard 与 Panel

Dashboard 是 Grafana 的看家本领，社区非常喜欢那些讲别人如何用 Dashboard 可视化数据并从中获取价值的实用文章。

![](https://grafana.com/media/blog/2025/01/10-trending-topics/trending-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

此外，围绕 Panel 的关注也很多——Panel 是 Grafana 中最基本的可视化构建单元。每个 Panel 都有一个查询编辑器（随所选数据源而不同），让你可以构造查询来返回想要可视化的数据。Grafana 用户总是很期待听到其他社区成员如何为自己的 Panel 设置样式与格式、从而做出漂亮的 Dashboard，以及如何探索不同的 Panel 类型，比如 stat 和 [Canvas](https://grafana.com/blog/2023/05/11/use-canvas-panels-to-customize-visualizations-in-grafana/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)。

**内容示例：**

- [通过自定义 Grafana Dashboard 和 MQTT 插件可视化实时 CAN-to-USB 数据](https://grafana.com/blog/2024/11/08/visualize-real-time-can-to-usb-data-via-custom-grafana-dashboards-and-the-mqtt-plugin/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)
- [理解 Grafana 中的 Dashboard | Panel、可视化、查询与 transformation](https://www.youtube.com/watch?v=vTiIkdDwT-0&pp=ygUPZ3JhZmFuYSBxdWVyaWVz)
- [工业 IoT 可视化：United Manufacturing Hub 为何选择 Grafana 支撑它的 IIoT 平台](https://grafana.com/blog/2024/07/01/industrial-iot-visualization-why-united-manufacturing-hub-chose-grafana-to-power-its-iiot-platform/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)
- [Grafana 的 Variable Panel | 新特性与更新 | 简明教程](https://www.youtube.com/watch?v=1ogv2jstrlI)

### 2. 告警

借助 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)，你可以从多个数据源创建查询与表达式——无论数据存放在哪里——从而灵活地把数据组合起来，以全新的方式对指标和日志进行告警。我们很想知道你的团队如何使用 Grafana Alerting 快速定位并解决问题。

**内容示例：**

- [如何在 Dashboard 上展示 Grafana 告警](https://www.youtube.com/watch?v=ClLp-iSoaSY)
- [如何监控孩子的家务：Grafana 驱动的育儿入门](https://grafana.com/blog/2024/04/01/how-to-monitor-your-kids-chores-an-introduction-to-grafana-powered-parenting/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)
- [如何用 Grafana 与 Raspberry Pi 创建告警规则来监控传感器数据](https://grafana.com/blog/2024/01/03/how-to-create-alert-rules-to-monitor-sensor-data-with-grafana-and-raspberry-pi/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)

### 3. 性能测试

性能测试对于持续预防系统故障、交付可靠软件至关重要。社区成员希望进一步了解团队如何使用开源负载测试工具 [Grafana k6](https://grafana.com/oss/k6/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)，或全托管性能测试平台 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) 来实现这些目标。

> 💡 **译注**：k6 是一个用 Go 编写、以 JavaScript 编写测试脚本的开源负载测试工具，被 Grafana Labs 收购后成为 Grafana OSS 家族一员；Grafana Cloud k6 则是其托管版本，可在云端分布式发起压测并直接与 Grafana Cloud 中的指标关联。

**内容示例：**

- [Grafana k6 入门：为什么可观测性需要测试](https://youtu.be/1mtYVDA2_iQ)
- [组织你的 Grafana k6 性能测试套件：上手最佳实践](https://grafana.com/blog/2024/04/30/organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)
- [用 k6 解释各类性能测试类型](https://medium.com/@t79877005/explaining-performance-testing-types-with-k6-890f73bc7251)
- [如何模块化你的 k6 测试](https://medium.com/automation-with-donald/how-to-modularize-your-k6-tests-1837f7e394cc)

### 4. 故障排查

故障排查是社区中的另一个重要话题。在 Grafana 自身内部，有[各种方法与最佳实践](https://grafana.com/docs/grafana/latest/troubleshooting/?pg=blog&plcmt=body-txt)可用于排查问题；而 Grafana 与 Grafana Cloud 中还有大量功能——例如 [Grafana Cloud Frontend Observability](https://grafana.com/products/cloud/frontend-observability-for-real-user-monitoring/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text) 里的 Errors Overview 页面——帮助用户定位并排查系统与应用中的问题。

**内容示例：**

- [在 Grafana Cloud 中观测已删除的 Kubernetes 组件，以增强故障排查与资源管理](https://grafana.com/blog/2024/08/08/observe-deleted-kubernetes-components-in-grafana-cloud-to-boost-troubleshooting-and-resource-management/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)
- [如何实现 ErrorHandler 在 k6 中记录错误](https://razvanvancea.ro/blog/2024/08/12/how-to-add-error-handler-to-log-errors-in-k6/)

### 5. 日志（尤其是 label 与查询）

[Grafana Loki](https://grafana.com/docs/loki/latest/?pg=blog&plcmt=body-txt)——开源、可水平扩展、高可用、多租户的日志聚合系统——是另一个热门的社区话题，其中 Loki 的 label 与查询尤其受关注。[Label](https://grafana.com/docs/loki/latest/get-started/labels/?pg=blog&plcmt=body-txt) 是键值对，可以定义为任意内容；我们习惯把它们看作描述日志流的元数据。用户可以组合不同的 label 来构造灵活的日志查询。

> 💡 **译注**：Loki 的 label 与 Prometheus 的 label 同源，但只索引 label 而不索引日志正文，因此成本低；代价是查询必须先用 label selector 圈定日志流，再用 LogQL 的 pipeline（`| json`、`| logfmt`、`|= "error"` 等）在流内过滤。

**内容示例：**

- [走进 TeleTracking 借助 Grafana Cloud 构建更好可观测性平台的历程](https://grafana.com/blog/2024/01/26/inside-teletrackings-journey-to-build-a-better-observability-platform-with-grafana-cloud/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)
- [如何为你的 Grafana Dashboard 添加 annotation 查询](https://youtu.be/2istdJpPj2Y)
- [Grafana Loki 简明指南：关于 label 你需要知道的一切](https://grafana.com/blog/2023/12/20/the-concise-guide-to-grafana-loki-everything-you-need-to-know-about-labels/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)

### 6. Prometheus 指标

[Grafana Mimir](https://grafana.com/oss/mimir/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text) 是一个开源、可水平扩展、多租户的 TSDB，为 Prometheus 提供长期存储。它能让你的指标扩展到 10 亿活跃序列（甚至更多），同时具备高可用、持久化存储以及面向长时间范围的极快查询性能。

**内容示例：**

- [CERN 如何用 Grafana 与 Mimir 监控全球最大的计算机网格](https://grafana.com/blog/2025/01/02/how-cern-uses-grafana-and-mimir-to-monitor-the-worlds-largest-computer-grid/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)
- [如何使用 Ansible 搭建 Grafana Mimir](https://grafana.com/blog/2024/07/23/how-to-set-up-grafana-mimir-using-ansible/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)

### 7. Grafana Cloud（尤其是免费套餐）

Grafana Cloud 是一个全托管的云上可观测性平台，由 Grafana LGTM（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责指标）Stack 驱动。除了关于用 Grafana Cloud 可视化数据、降低运维负担、优化可观测性成本的内容之外，社区还特别喜欢读同行们[用 Grafana Cloud 免费套餐做出的各种有趣创意](https://grafana.com/blog/2023/08/01/grafana-cloud-free-actual-stories-about-our-actually-useful-hosted-free-tier/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)——从监控天气到追踪健身目标。

**内容示例：**

- [如何用 Grafana Cloud 监控你所在地的天气](https://grafana.com/blog/2024/12/26/how-to-monitor-your-local-weather-with-grafana/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)
- [用 Prometheus、Python 与 Grafana Cloud 做数据驱动的铁人三项训练](https://grafana.com/events/grafanacon/2023/triathlon-training-with-prometheus-python-grafana-cloud/?pg=blog&plcmt=body-txt)

### 8. 分布式追踪

[Grafana Tempo](https://grafana.com/oss/tempo/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text) 是一个开源、易用、可大规模扩展的分布式追踪后端。Tempo 成本高效，只需对象存储即可运行，并与 Grafana、Prometheus 和 Loki 深度集成。与其他 Grafana 开源项目相关的内容类似，无论是入门级内容还是技术深度剖析，都能引起社区共鸣。

**内容示例：**

- [OpenTelemetry Looks Good To Me：Loki、Grafana、Tempo、Mimir](https://youtu.be/0MPDPFt-t4I)
- [从 trace 到指标：在 Grafana Tempo 中用 “Aggregate by” 做即席 RED 指标](https://grafana.com/blog/2023/12/07/traces-to-metrics-ad-hoc-red-metrics-in-grafana-tempo-with-aggregate-by/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)

### 9. Grafana Alloy（以及 OpenTelemetry）

在 GrafanaCON 2024 的开场主题演讲中，我们发布了最新的 OSS 项目：[Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)，这是我们对 OpenTelemetry Collector 的开源发行版。Alloy 是一个 100% OTLP 兼容的遥测采集器，为 OpenTelemetry 与 Prometheus 两种遥测格式提供原生 pipeline，支持 metrics、logs、traces 与 profiles。作为我们在 Grafana Agent Flow 上工作的延续，Alloy 的目标是简化大规模可观测性，并轻松融入 OpenTelemetry 与 Prometheus 生态。

下图示意 Alloy 在可观测性栈中的位置——它同时接受 OTel 与 Prometheus 两种格式，再写出到各后端：

```
   OpenTelemetry SDK                Prometheus / Promtail
   ┌──────────────┐                 ┌────────────────────┐
   │  OTLP push   │                 │  scrape / push     │
   └──────┬───────┘                 └─────────┬──────────┘
          │                                   │
          ▼                                   ▼
   ┌────────────────────────────────────────────────────┐
   │                  Grafana Alloy                     │
   │  ┌──────────┐  ┌──────────┐  ┌──────────────────┐  │
   │  │ receiver │─▶│processor │─▶│     exporter     │  │
   │  └──────────┘  └──────────┘  └──────────────────┘  │
   └───────┬──────────────┬───────────────┬─────────────┘
           ▼              ▼               ▼
      ┌────────┐     ┌────────┐      ┌────────┐
      │ Mimir  │     │  Loki  │      │ Tempo  │
      │metrics │     │ logs   │      │traces  │
      └────────┘     └────────┘      └────────┘
```

除了关于 Grafana Alloy 的内容，[OpenTelemetry](https://opentelemetry.io/) 整体上[也持续是社区热门话题](https://grafana.com/blog/2024/12/11/open-source-at-grafana-labs-2024-year-in-review/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text#opentelemetry)。

**内容示例：**

- [缩短反馈回路：用 OpenTelemetry、Grafana Cloud 与 Digma.ai 做 Java 可观测性](https://grafana.com/blog/2024/06/21/shorten-your-feedback-loop-java-observability-with-opentelemetry-grafana-cloud-and-digma.ai/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)
- [指标、日志、trace 与混乱：介绍一个由 Grafana Alloy 和 OTel 驱动的可观测性冒险游戏](https://grafana.com/blog/2024/11/20/metrics-logs-traces-and-mayhem-introducing-an-observability-adventure-game-powered-by-grafana-alloy-and-otel/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)
- [用 Grafana Alloy 更省事地采集 Azure 指标](https://grafana.com/blog/2024/05/08/use-grafana-alloy-to-collect-azure-metrics-with-less-hassle/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)

### 10. 入门与新手内容

每个人都要从某处开始，这大概就是为什么 [“Configure Grafana”](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text) 一直是我们浏览量第一的文档页面。这里仍有很大的增长空间，因为我们[全球（且不断壮大的）社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)正在为各种各样的使用场景寻找 Grafana 入门资料。

**内容示例：**

- [Grafana 入门：添加数据源、选择可视化类型等快速技巧](https://grafana.com/blog/2024/10/07/grafana-for-beginners-quick-tips-to-add-a-data-source-choose-a-visualization-type-and-more/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)
- [如何在 Grafana Dashboard 中使用多个数据源：上手最佳实践](https://grafana.com/blog/2024/11/07/how-to-work-with-multiple-data-sources-in-grafana-dashboards-best-practices-to-get-started/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)
- [Grafana Scenes —— 10 条开发技巧](https://ceesbos.nl/posts/20240302-grafana-scenes-development-tips/)

## 如何提交你的博客、演讲等

虽然我们希望上述话题能为未来的演讲、视频或博客带来一些灵感，但这份清单绝非穷尽——我们欢迎所有与 Grafana 开源项目、更广泛的 OSS 生态以及 Grafana Cloud 相关的创意。要提交博客或演讲申请，请填写[这份表单](https://grafana-labs.typeform.com/community/?typeform-source=www.google.com/?pg=blog&plcmt=body-txt)。

### 在 GrafanaCON 2025 上演讲

想在一年中最盛大的社区活动上分享你的故事？[GrafanaCON 2025](https://grafana.com/events/grafanacon/?pg=blog&plcmt=body-txt) 将于 5 月 6-8 日在西雅图举行，我们正在寻找演讲者来分享真实经验、技巧与诀窍、Dashboard 演示以及酷炫的使用案例。[GrafanaCON 2025 CFP](https://pretalx.com/grafanacon-2025/) 开放投稿至 1 月 30 日。[今天就提交你的演讲！](https://pretalx.com/grafanacon-2025/)

期待你的来信！

*社区是 Grafana 的核心。现在就了解如何[加入我们这个充满热情、不断壮大的社区](https://grafana.com/community/?pg=10-trending-topics-in-the-grafana-community&plcmt=in-text)。*

---

## 总结

**关键结论**

- 它能让你的指标扩展到 10 亿活跃序列（甚至更多），同时具备高可用、持久化存储以及面向长时间范围的极快查询性能
- 如何实现 ErrorHandler 在 k6 中记录错误
- Grafana k6 入门：为什么可观测性需要测试

**行文脉络**

- Grafana 社区的热门话题
- 如何提交你的博客、演讲等

*（本段由正文结构与核心要点自动整理。）*
