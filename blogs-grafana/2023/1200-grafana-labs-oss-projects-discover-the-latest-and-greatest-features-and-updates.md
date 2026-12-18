# Grafana Labs 开源项目：了解最新最强的特性与更新

> 原文标题：Grafana Labs OSS projects: Discover the latest and greatest features and updates
> 原文链接：https://grafana.com/blog/grafana-labs-oss-projects-discover-the-latest-and-greatest-features-and-updates/
> 发布日期：2023-05-31

---


## 核心要点

- GrafanaCON 向来都意味着 Grafana 可视化平台的一次重要新版本发布——2023 年的活动当然也不例外
- 这就是为什么我们即将举办的 GrafanaCON 2023——6 月 12 日至 14 日从斯德哥尔摩现场直播——将聚焦 Grafana Labs 最新最强的开源创新
- 之后，参会者可以在技术分论坛（breakout session）与深度演示中更仔细地了解 Grafana 10 的特性和功能
- 周三，6 月 14 日 | 07:00 PDT，16:00 CEST，14:00 UTC
- 本场将首次深入介绍 Grafana 10

## 导读

在 Grafana Labs，我们深深致力于开源软件以及驱动它的社区。毕竟，开源已[融入我们的 DNA](https://grafana.com/blog/2020/12/09/the-7-cultural-values-that-drive-grafana-labs/?pg=blog&plcmt=body-txt)。

---

这就是为什么我们即将举办的 [GrafanaCON 2023](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)——6 月 12 日至 14 日从斯德哥尔摩现场直播——将聚焦 Grafana Labs 最新最强的开源创新。剧透一下：社区一直很忙。

Grafana Labs 联合创始人、Grafana 的创造者 Torkel Ödegaard 将在[开场主题演讲](https://grafana.com/about/events/grafanacon/2023/session/keynote-grafana-10/?pg=blog&plcmt=body-txt)中正式揭开 Grafana 10 的面纱——这是这个可观测性与数据可视化平台的最新大版本。之后，参会者可以在技术分论坛（breakout session）与深度演示中更仔细地了解 Grafana 10 的特性和功能。

除 Grafana 10 之外，这场线上活动还将展示完整的 Grafana LGTM Stack 的近期更新（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责指标）。今天就报名 GrafanaCON，了解更多最新特性，以及与其他开源项目相关的激动进展，例如用于持续性能剖析的 Grafana Pyroscope、用于性能测试的 Grafana k6。

[报名参加 GrafanaCON](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=button)

> 💡 **译注**：**LGTM Stack** 是 Grafana Labs 开源可观测性栈的缩写，取自四个组件首字母：**L**oki（日志）、**G**rafana（可视化）、**T**empo（追踪）、**M**imir（指标）。读作「L-G-T-M」，正好也是英文里「looks good to me」的缩写，是个双关。之后 Pyroscope（持续性能剖析）加入后，这套栈覆盖了 metrics / logs / traces / profiles 四类信号。

### 开源的 Grafana LGTM Stack 有哪些新东西？

### [深入 Grafana 10](https://grafana.com/about/events/grafanacon/2023/session/grafana-10-deep-dive/?pg=blog&plcmt=body-txt)

周三，6 月 14 日 | 07:00 PDT，16:00 CEST，14:00 UTC

GrafanaCON 向来都意味着 Grafana 可视化平台的一次重要新版本发布——2023 年的活动当然也不例外。本场将首次深入介绍 Grafana 10。团队成员将演示最新版本中的所有新特性、功能与易用性改进。

### [Loki 新 TSDB 索引与 Grafana 如何共同提升性能、降低成本](https://grafana.com/about/events/grafanacon/2023/session/loki-new-tsdb-improve-performance-lower-costs/?pg=blog&plcmt=body-txt)

周二，6 月 13 日 | 08:45 PDT，17:45 CEST，15:45 UTC

本场中，Grafana Loki 贡献者 Kavi Kanagaraj 与 Travis Patterson 将谈论团队把 Grafana Cloud Logs（Grafana Labs 全托管的 Loki-as-a-service 产品）全部切换到 Loki 新 TSDB 索引之后，在成本与性能上所看到的改进。他们还会讨论 Grafana 中查询渲染方式上一些令人兴奋的新更新。

### [Grafana 与 Tempo 2.0 如何让探索分布式追踪更轻松](https://grafana.com/about/events/grafanacon/2023/session/oss-distributed-tracing-with-traceql/?pg=blog&plcmt=body-txt)

周三，6 月 14 日 | 09:45 PDT，18:45 CEST，16:45 UTC

Tempo 2.0 来了，并带来了全新的 TraceQL 查询语言！本场将教你如何最大程度地利用这个开源分布式追踪项目的最新大版本。

首先，软件工程师 Zach Leslie 将分享他的团队在超大规模运行 Grafana Tempo 以支撑 Grafana Cloud Traces 时学到的经验。随后，Tempo 维护者 Joe Elliott 将分享他用 TraceQL 查找并可视化「大海捞针」式 trace 的技巧与诀窍，并解释 Tempo 2.0 如何借助 Apache Parquet 与大规模并行处理来极快地响应查询。

### [为什么 Grafana Mimir 对各种形态规模的时序数据都前所未有地好](https://grafana.com/about/events/grafanacon/2023/session/tsdb-mimir-recap/?pg=blog&plcmt=body-txt)

周三，6 月 14 日 | 11:30 PDT，20:30 CEST，18:30 UTC

自开源 TSDB Grafana Mimir 发布以来的一年多里发生了很多事。本场中，项目维护者将梳理这些重要进展——历史数据回填（backfill）、原生直方图（native histograms）、Helm chart 投入、内存与性能优化等等——正是它们让 Mimir 既能胜任你的 DIY 项目，也能支撑工业级规模的数据中心。

### [用 Grafana Pyroscope 做持续性能剖析：开发者体验、火焰图等](https://grafana.com/about/events/grafanacon/2023/session/continuous-profiling-with-grafana-pyroscope/?pg=blog&plcmt=body-txt)

周二，6 月 13 日 | 11:00 PDT，20:00 CEST，18:00 UTC

你听说这个消息了吗？Grafana Phlare 与 Pyroscope 正在合并，形成一个新的开源持续性能剖析项目，名为 Grafana Pyroscope。本场中，项目负责人将分享他们的理念：持续性能剖析如何改善开发者体验，帮助工程师更深入地理解自己的系统、快速定位并解决问题，最终更快地交付更好的软件。

他们还会介绍新项目的路线图与目前的进展，包括持续性能剖析数据库在性能与规模上的近期改进、Grafana 中剖析数据的火焰图可视化，以及 profile 采集易用性的提升。

### [用 Grafana Agent 扩展 Grafana 的大帐篷](https://grafana.com/about/events/grafanacon/2023/session/oss-telemetry-collector-grafana-agent/?pg=blog&plcmt=body-txt)

周二，6 月 13 日 | 12:30 PDT，21:30 CEST，19:30 UTC

Grafana Agent 是为把指标、日志与追踪数据发送到 Grafana LGTM Stack 而构建的开源遥测采集器，让你能在 Grafana 仪表盘中可视化并关联所有异构数据。因此，它是 Grafana 大帐篷（big tent）理念的重要一环。

在 Grafana Agent 今年晚些时候发布 1.0 之前，团队已推出 Grafana Agent Flow——一种配置 Agent 的新方式，它支持更快的迭代，并能轻松添加组件来处理不同信号类型与厂商。本场你将了解 Flow，以及 Agent 团队为确保 Agent 成为对各种信号（无论厂商或平台）都最优秀的数据采集器所采取的方法。

### [Grafana k6 如何帮你「打碎」API 以使其更强](https://grafana.com/about/events/grafanacon/2023/session/performance-testing-with-grafana-k6-at-swisslife-ag/?pg=blog&plcmt=body-txt)

周三，6 月 14 日 | 10:15 PDT，19:15 CEST，17:15 UTC

本场中，SwissLife AG 的软件架构师兼开发者社区负责人 Jose Luis Latorre Millas 将解释为什么定期「打碎」自己的 API 是让它们变强的最佳方式。他将用 Grafana k6 做性能测试，讨论该看哪些指标、该测什么、以及实施的最佳实践。你将学到如何编写 k6 测试并在托管于 Azure App Service 的测试用 API 上运行它们，如何从简单的 k6 测试扩展为完整的性能测试，以及如何用 Grafana Cloud k6 内置的可视化来解读结果。

下图示意本次 GrafanaCON 中 LGTM Stack 各组件与专场议题的对应关系：

```
                   Grafana 10（开场 keynote + 深度专场）
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
   ┌────▼─────┐       ┌─────▼──────┐      ┌─────▼──────┐
   │  Loki    │       │   Tempo    │      │   Mimir    │
   │  logs    │       │  traces    │      │  metrics   │
   │ 新 TSDB  │       │  2.0 +     │      │ 回填/原生  │
   │ 索引降本 │       │  TraceQL   │      │ 直方图/优化│
   └────┬─────┘       └─────┬──────┘      └─────┬──────┘
        └───────────┬───────┴───────────────────┘
                    │ 统一采集
             ┌──────▼───────┐
             │ Grafana Agent│  ← Flow 配置模式，面向 1.0
             └──────┬───────┘
                    │
        ┌───────────┴────────────┐
        │                        │
  ┌─────▼──────────┐     ┌───────▼────────┐
  │ Grafana        │     │ Grafana k6     │
  │ Pyroscope      │     │ 性能测试       │
  │ 持续性能剖析   │     │（打碎 API）    │
  └────────────────┘     └────────────────┘
        profiles              合成负载
```

四类信号（metrics / logs / traces / profiles）加上「主动施加负载」的 k6，构成本届 GrafanaCON 开源议题的全景。

*GrafanaCON 2023 还将包含关于近期* *[homelab 项目](https://grafana.com/blog/2023/05/15/from-home-automation-to-personal-fitness-check-out-these-grafana-homelab-projects/?pg=blog&plcmt=body-txt)**、* *[社区中独特的 Grafana 用例](https://grafana.com/blog/2023/05/08/space-energy-security-discover-different-grafana-use-cases/?pg=blog&plcmt=body-txt)**，以及* *[IoT 实践](https://grafana.com/blog/2023/04/24/learn-how-to-monitor-iot-devices-with-grafana/?pg=blog&plcmt=body-txt)**的专场。查看* *[完整活动日程](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)* *了解我们到底准备了什么；如果你还没报名，* *[现在就免费注册](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)* *。*

---

## 总结

**关键结论**

- GrafanaCON 向来都意味着 Grafana 可视化平台的一次重要新版本发布——2023 年的活动当然也不例外
- 这就是为什么我们即将举办的 GrafanaCON 2023——6 月 12 日至 14 日从斯德哥尔摩现场直播——将聚焦 Grafana Labs 最新最强的开源创新
- 之后，参会者可以在技术分论坛（breakout session）与深度演示中更仔细地了解 Grafana 10 的特性和功能

*（本段由正文结构与核心要点自动整理。）*
