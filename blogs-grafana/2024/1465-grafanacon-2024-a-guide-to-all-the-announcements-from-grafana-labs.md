# GrafanaCON 2024：Grafana Labs 全部发布公告指南

> 原文标题：GrafanaCON 2024: A guide to all the announcements from Grafana Labs
> 原文链接：https://grafana.com/blog/grafanacon-2024-a-guide-to-all-the-announcements-from-grafana-labs/
> 发布日期：2024-04-10

---


## 核心要点

- 在我们的 2024 可观测性调查里，54% 的受访者表示他们使用 OpenTelemetry 比去年更多，OTel 的采用仍在增长
- 在 Loki 3.0 里，我们还引入了对 OpenTelemetry 日志的原生支持
- 看看我们的 Grafana 11 发布博客
- 项目启动五年之后，广受欢迎的开源日志项目 Grafana Loki 背后的团队自豪地宣布 3.0 版本发布
- 想了解更多开源日志的最新进展，请阅读 Loki 3.0 发布博客

## 导读

郁金香盛开。阳光下的骑行。最新的可观测性趋势。种种迹象都指向阿姆斯特丹的春天 —— Grafana Labs 很兴奋能在五年之后首次线下举办 GrafanaCON 2024。（全文分 4 个小节展开。）

---

这场聚焦 Grafana 及其延伸开源生态的年度大会于 4 月 9 日开幕，门票售罄的人群汇聚一堂，从 20 多场演讲、深度剖析与动手实践中学习，内容覆盖 Grafana、Prometheus、OpenTelemetry、Loki、Mimir、Tempo 等。但在我们进入那些关于 Grafana 酷炫用例的场次之前 —— 从监控啤酒生产到「观鸟可观测性（obirdability）」—— 我们用一场资讯密集的主题演讲开启了两天的会议，其中包含新的 OSS 发布、年度 Golden Grot Awards 的社区获奖者，以及更多内容。

本文汇总了 GrafanaCON 2024 上的最新消息。想了解更多？别错过我们的[回顾网络研讨会](https://grafana.com/go/webinar/grafanacon-2024-keynote-recap/?pg=grafanacon-2024-a-guide-to-all-the-announcements-from-grafana-labs&plcmt=in-text)，它会梳理 GrafanaCON 2024 的所有头条。（顺便说一句，我们还会用不同语言举办这些回顾场次！）

## Grafana 11 发布

按照传统，我们在 GrafanaCON 的开场主题演讲中抢先展示了 Grafana 11 的所有最新更新。Grafana 创始人 Torkel Ödegaard 现场演示了最新的可视化与功能，它们旨在帮助你在自己的可观测性生态里运行、管理与扩展 Grafana。

%3Aquality(90)%2F&w=3840&q=75)

Grafana 11 今天已可预览，包含令人兴奋的功能，例如：

- **Explore Metrics**，一种全新的无查询（queryless）体验，让你不写任何 PromQL 就能钻取 Prometheus 指标。（另外，我们也为日志数据引入了无查询体验。详见我们的 [Explore Logs 博客文章](https://grafana.com/blog/2024/04/09/find-your-logs-data-with-explore-logs-no-logql-required/?pg=grafanacon-2024-a-guide-to-all-the-announcements-from-grafana-labs&plcmt=in-text)。）
- **由 Scenes 驱动的仪表盘**，包含新的仪表盘编辑模式，以及社区一直要求的模板变量与时间选择器固定定位！
- **Canvas panel 里的流程图能力**，包含更多连接线样式（虚线、圆角半径、方向控制）；连接线的水平与垂直吸附；以及旋转元素的能力。
- **改进的告警规则总览**，顶部有有用的元数据，更多信息分布在实用的 tab 里。

还有更多、更多！要看 Grafana 11-preview 所有新功能的完整清单，请查阅我们的 [Grafana 文档](https://grafana.com/docs/grafana/v11.0/?pg=blog&plcmt=body-txt)、Grafana [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或我们的 [What's New 文档](https://grafana.com/docs/grafana/v11.0/whatsnew/whats-new-in-v11-0/?pg=blog&plcmt=body-txt)。

你可以今天就[升级你的实例](https://grafana.com/docs/grafana/latest/installation/upgrading/?pg=blog&plcmt=body-txt)或[下载 Grafana 11-preview](https://grafana.com/grafana/download/?pg=blog&plcmt=body-txt) 来体验*所有*新功能。等不及要开始了？注册 Grafana Cloud —— 我们完全托管的可观测性平台，包含所有这些 Grafana 功能以及更多。我们提供慷慨的免费套餐，以及适配各种场景的方案。[今天就获取你的免费账号！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)

*注意：这个最新的 Grafana 版本是预览版，你可以开始试用和把玩这些更新，但我们还不建议把它部署到生产环境。我们会持续做内部测试直到 5 月 14 日，届时 Grafana 11 将正式可用。*

想听更多？看看我们的 [Grafana 11 发布博客](https://grafana.com/blog/2024/04/09/grafana-11-release-all-the-new-features/?pg=grafanacon-2024-a-guide-to-all-the-announcements-from-grafana-labs&plcmt=in-text)。

## Grafana Loki 3.0 发布

项目启动五年之后，广受欢迎的开源日志项目 [Grafana Loki](https://grafana.com/oss/loki/?pg=grafanacon-2024-a-guide-to-all-the-announcements-from-grafana-labs&plcmt=in-text) 背后的团队自豪地宣布 3.0 版本发布。这次大版本发布带来了日志查询性能与 OpenTelemetry 摄取方面的关键更新。

%3Aquality(90)%2F&w=3840&q=75)

借助 Bloom filter，Loki 现在能提供加速查询，在日志数据里搜索特定信息时更高效。Bloom filter 让 Loki 不必检查每一条日志行，而是可以搜索文本字符串（例如 order ID 或 user ID），跳过那些不包含你所找信息的大块数据。这就像有一张地图告诉你针可能在哪里，于是你不必把整堆日志数据翻一遍。

在 Loki 3.0 里，我们还引入了对 OpenTelemetry 日志的原生支持。在我们的 [2024 可观测性调查](https://grafana.com/observability-survey/?pg=grafanacon-2024-a-guide-to-all-the-announcements-from-grafana-labs&plcmt=in-text#oss-is-the-de-facto-approach-to-observability)里，54% 的受访者表示他们使用 OpenTelemetry 比去年*更多*，OTel 的采用仍在增长。有了 Loki 3.0，你现在可以摄取、存储与查询 OTLP 日志与元数据，用来排查问题。

想了解更多开源日志的最新进展，请阅读 [Loki 3.0 发布博客](https://grafana.com/blog/2024/04/09/grafana-loki-3.0-release-all-the-new-features/?pg=grafanacon-2024-a-guide-to-all-the-announcements-from-grafana-labs&plcmt=in-text)。

## 介绍 Grafana Alloy

我们兴奋地宣布最新的 OSS 项目：Grafana Alloy —— 我们的开源 OpenTelemetry Collector 发行版。Alloy 是一个 100% 兼容 OTLP 的遥测采集器，为 OpenTelemetry 与 Prometheus 两种遥测格式提供原生 pipeline，支持 metric、log、trace 与 profile。

我们在 Grafana Agent 的工作基础上构建 Alloy，同时融入了这些年从最难的一些用例中学到的经验。结果是：Alloy —— 已生产就绪，以 v1.0 发布 —— 与最流行的开源遥测信号广泛兼容。此外，它还开箱即带企业级能力 —— 例如面向规模化生产的原生 clustering，以及内置的 Hashicorp Vault 支持以增强安全性。

去读我们的 [Grafana Alloy 发布博客](https://grafana.com/blog/2024/04/09/grafana-alloy-opentelemetry-collector-with-prometheus-pipelines/?pg=grafanacon-2024-a-guide-to-all-the-announcements-from-grafana-labs&plcmt=in-text)，了解 Grafana Labs 最新开源项目的更多内容。

## 介绍 2024 Golden Grot Award 获奖者

今年我们举办了第二届年度 Golden Grot Awards，表彰专业与个人 Grafana 仪表盘中最好的作品。今天，我们很荣幸介绍 2024 Golden Grot Award 获奖者 —— 他们在 GrafanaCON 主题演讲的舞台上接受了表彰。请鼓掌……

### 监控亚特兰大的日常通勤：Ruben Fernandez

Ruben 构建这个个人仪表盘，是为了改善他在亚特兰大的日常通勤 —— 那里的通勤可能被恶劣天气与拥堵交通严重影响。他用 API 与 GTFS 实时数据源，从 [weather.gov](http://weather.gov) 与 Metropolitan Atlanta Transit Authority 拉取数据，也从 Google Maps 与 Bing Maps 获取行驶时间与交通信息。他还用了一个 Prometheus 的 Python 插桩库来合并指标，并通过 Grafana Agent 发到 Grafana Cloud。

%3Aquality(90)%2F&w=3840&q=75)

### 监控钢合金中的缺陷：Christopher Field

Christopher 的仪表盘监控用于下一代核裂变反应堆与聚变能源的钢合金，在辐射照射下缺陷的生长情况。电子显微镜图像被流式写入一个时序数据库，并用机器学习模型即时识别缺陷。这个专业仪表盘在 Christopher 所在的 Theia Scientific 同事内部共享，其他变体则被美国能源部（DOE）国家实验室与研究型大学使用。

%3Aquality(90)%2F&w=3840&q=75)

祝贺两位获奖者，也祝贺所有入围者！

想听今年获奖者的更多故事，请查看我们的 [Golden Grots 网页](https://grafana.com/about/events/grafanacon/2024/golden-grot-awards/?pg=grafanacon-2024-a-guide-to-all-the-announcements-from-grafana-labs&plcmt=in-text)。

下图把这场主题演讲的四块内容与它们各自的详细博客对应起来：

```
  ┌──────────────────── GrafanaCON 2024 主题演讲 ────────────────────┐
  │                                                                │
  │  ① Grafana 11（preview，5/14 GA）                               │
  │     Explore Metrics / Scenes 仪表盘 / Canvas 流程图              │
  │     告警规则详情改版                                             │
  │            └──▶ 详见《Grafana 11 发布》博客                      │
  │                                                                │
  │  ② Grafana Loki 3.0（GA）                                      │
  │     Bloom filter 加速查询 / 原生 OTel 日志摄取                   │
  │            └──▶ 详见《Loki 3.0 发布》博客                        │
  │                                                                │
  │  ③ Grafana Alloy v1.0（新 OSS 项目）                            │
  │     OTel Collector 发行版 / OTLP 100% 兼容                      │
  │     OTel + Prometheus 原生 pipeline / clustering / Vault        │
  │            └──▶ 详见《Alloy 发布》博客                           │
  │                                                                │
  │  ④ Golden Grot Awards 2024                                     │
  │     通勤监控（Ruben Fernandez）                                  │
  │     钢合金缺陷监控（Christopher Field）                          │
  │            └──▶ 详见 Golden Grots 网页                          │
  │                                                                │
  └────────────────────────────────────────────────────────────────┘

  另有 20+ 场演讲：啤酒生产监控、obirdability（观鸟可观测性）等
```

三款 OSS 产品在同一天发布并非巧合 —— 它们共享同一套底层思路：**用 OpenTelemetry 作为统一的数据入口**。

> 💡 **译注**：几个要点。第一，**三款产品的关系**：Loki 3.0 与 Alloy 都是「让 OTel 数据进来」的工作 —— Alloy 负责采集与转换，Loki 负责存储与查询；Grafana 11 里的 Explore Metrics / Explore Logs 则负责「不用写查询也能看」。串起来就是一条完整的 OTel-first 可观测性链路。第二，**Grafana 11 此时还只是 preview**：真正的 GA 是 5 月 14 日，文中专门用斜体的 Note 提醒不要上生产。第三，**Golden Grot Awards 的定位**：它不是「最佳企业实践」奖，而是同时表彰专业与个人仪表盘 —— 所以会有通勤监控这种纯个人项目与 DOE 国家实验室的科研项目并列。第四，**GTFS**（General Transit Feed Specification）是公共交通时刻表的开放数据格式，能拿到实时车辆位置与预计到达时间，这是公交类仪表盘的标准数据源。第五，文中 Loki 3.0 博客链接写作 `3.0`（带点），而实际 slug 是 `3-0`（带横线）—— 原文如此，按原样保留。

*想了解这些公告的更多信息，请阅读我们关于 [GrafanaCON 2024 的完整新闻稿](https://grafana.com/about/press/2024/04/09/grafana-labs-unveiled-open-source-project-updates-at-annual-grafanacon-community-conference/?pg=grafanacon-2024-a-guide-to-all-the-announcements-from-grafana-labs&plcmt=in-text)。*

---

## 总结

**关键结论**

- 在我们的 2024 可观测性调查里，54% 的受访者表示他们使用 OpenTelemetry 比去年更多，OTel 的采用仍在增长
- 在 Loki 3.0 里，我们还引入了对 OpenTelemetry 日志的原生支持
- 看看我们的 Grafana 11 发布博客

**行文脉络**

- Grafana 11 发布
- Grafana Loki 3.0 发布
- 介绍 Grafana Alloy
- 介绍 2024 Golden Grot Award 获奖者

*（本段由正文结构与核心要点自动整理。）*
