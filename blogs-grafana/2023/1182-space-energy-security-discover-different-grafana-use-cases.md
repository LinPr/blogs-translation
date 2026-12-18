# 太空、能源、安全：探索 Grafana 的多样使用场景

> 原文标题：Space, energy, security: Discover different Grafana use cases
> 原文链接：https://grafana.com/blog/space-energy-security-discover-different-grafana-use-cases/
> 发布日期：2023-05-09

---


## 核心要点

- 来听听 Sentry Software CEO Bertrand Martin 分享 Grafana 如何帮助公司将数据中心用电量降低 15%
- 他们采集车速、GPS 位置、加速度值、制动力等遥测数据，吞吐量约为每秒 300,000 条消息——峰值 7 MB——从车辆产生数据到可被消费的平均延迟约为 5 秒
- 团队成功把机房温度从 18°C 提升到 27°C，同时仍保持最优运行条件，带来显著的节能效果
- 下个月，你将有机会在我们年度最大的活动 GrafanaCON 2023 上直接听到其中一些社区成员分享
- 6 月 13 日（周二）| 09:15 PDT、18:15 CEST、16:15 UTC

## 导读

我们热爱社区的一点，就是他们使用 Grafana 的千姿百态。从家乡的业余爱好者到全球最大的企业，他们不断以创造力与资源整合能力让我们惊讶。（全文分 1 个小节展开。）

---

下个月，你将有机会在我们年度最大的活动 [GrafanaCON 2023](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt) 上直接听到其中一些社区成员分享。6 月 12 日至 6 月 14 日直播期间，来自 NVIDIA、NASA、DHL 等机构的用户将分享他们用 Grafana 支撑各种有趣场景的经验——从外层空间作业到减少地球上的排放。

这也是了解 Grafana LGTM Stack（[Loki](https://grafana.com/about/events/grafanacon/2023/session/loki-new-tsdb-improve-performance-lower-costs/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/about/events/grafanacon/2023/session/grafana-10-deep-dive/?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/about/events/grafanacon/2023/session/oss-distributed-tracing-with-traceql/?pg=blog&plcmt=body-txt) 负责 trace、[Mimir](https://grafana.com/about/events/grafanacon/2023/session/tsdb-mimir-recap/?pg=blog&plcmt=body-txt) 负责 metrics）以及 [Grafana Pyroscope](https://grafana.com/about/events/grafanacon/2023/session/continuous-profiling-with-grafana-pyroscope/?pg=space-energy-security-discover-different-grafana-use-cases&plcmt=in-text) 等其他开源项目最佳实践与经验教训的好机会。所以今天就注册 GrafanaCON，看看这些不容错过的社区分享。

> 💡 **译注**：LGTM Stack 是 Grafana Labs 对自家四件套的简称——**L**oki（logs）、**G**rafana（可视化与查询入口）、**T**empo（traces）、**M**imir（metrics，Prometheus 兼容的长期存储）。四个组件各自独立部署、各自水平扩展，但在 Grafana 里可以用同一个数据源选择界面、同一套告警与 Explore 工作流串起来，这也是它区别于「一体化 APM 商业套件」的主要卖点。

[注册 GrafanaCON](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=button)

## 来自社区，为了社区

### [用 Grafana、k6 与 Prometheus 改造 DHL Express 的 IT 与业务流程](https://grafana.com/about/events/grafanacon/2023/session/grafana-k6-prometheus-at-dhl-express/?pg=blog&plcmt=body-txt)

6 月 13 日（周二）| 09:15 PDT、18:15 CEST、16:15 UTC

DHL Express 瑞士的 Djamel Djedid（应用开发与集成负责人）与 Michael Lerch（首席架构师）将讲述公司采用 Grafana 可观测性栈、Prometheus 与性能测试工具 Grafana k6 的经历。

在切换之前，这家国际物流与运输公司的瑞士分部一直在应对昂贵、笨重、彼此割裂且被动的 IT 与业务支持。来听听他们如何把支持问题转化为巨大的业务与 IT 收益。

### [NVIDIA 威胁检测系统如何用 Grafana 与 Loki 做大规模日志分析](https://grafana.com/about/events/grafanacon/2023/session/threat-detection-system-tds-with-loki-stack-at-nvidia/?pg=blog&plcmt=body-txt)

6 月 13 日（周二）| 13:00 PDT、22:00 CEST、20:00 UTC

NVIDIA 是领先的 GPU 与 AI 软硬件厂商，其安全团队构建了一套强大的威胁检测系统（TDS），用于大规模分析安全日志以发现恶意活动。本次分享中，NVIDIA 云安全负责人 Gurpreet Singh 与数据科学与 ML 高级软件工程师 Amit Singh Hora 将讨论公司的 Grafana-Loki 栈——它可以部署在任何云服务商（包括 AWS）上，并用 Datadog vector 作为日志传输的客户端。

团队依赖 Grafana 与 Grafana Loki 构建强大的平台，用来分析不同类型的数据（例如把网络日志与访问日志放在一起看），从而快速识别并响应任何可疑活动。在本次分享中，他们将分享部署与管理这套低成本威胁识别方案的最佳实践；也会分享如何为规模与多租户部署和管理这套栈、如何优化性能/效率/成本，以及如何处理突发场景。

### [ESnet 如何构建可视化网络数据的 Grafana 插件](https://grafana.com/about/events/grafanacon/2023/session/visualize-telemetry-data-at-berkeley-national-lab-esnet/?pg=blog&plcmt=body-txt)

6 月 13 日（周二）| 13:30 PDT、22:30 CEST、20:30 UTC

伯克利国家实验室的 ESnet（Energy Sciences Network）是一条高性能网络骨干，为随时随地开展的协作式科学研究提供支撑。ESnet 团队使用 Grafana 可视化并理解遥测数据，从而预测容量需求、轻松查看基础设施上的流量激增。团队还构建了若干针对 ESnet 网络分析场景的可视化，并贡献给 Grafana 社区：Sankey Diagram、Slope Graph、Bump Chart、Chord Diagram 与 Matrix panel。

本次分享中，软件工程师 Katrina Turner、Andy Lake 与 Dan Doyle 将深入讲解 ESnet 为何需要这些新可视化、他们如何构建，以及社区其他人如何将它们用于自己的目的（网络或其他场景）。团队最近部署了 Grafana Enterprise，也会谈及后续工作，包括利用新的授权与团队特性，在单个实例上为 ESnet 用户提供定制化的登录与仪表盘体验。

### [用 NASA Open MCT、Grafana Cloud 与 k6 做自动化性能建模](https://grafana.com/about/events/grafanacon/2023/session/automated-performance-modeling-with-nasa-open-mct-grafana-cloud-k6/?pg=blog&plcmt=body-txt)

6 月 14 日（周三）| 12:00 PDT、21:00 CEST、19:00 UTC

在底层系统性能问题上，前端历来是坏消息的传递者。后端刚修好，前端又把标准抬高了。使用 k6 与 k6-browser 这类工具，可以让前端性能工具链与后端性能保持同步，并与特性开发节奏一致。

在这场现场演示中，Space Mission Controls 的 Web UI 测试工程师 John Hill 将使用 Grafana k6、k6-browser 与 NASA Open MCT 展示如何把前后端性能建模工具结合起来。他会详细讲解前端性能建模策略，使特性开发团队与性能测试保持同步。最后，他会说明如何用 Grafana 与 k6 生态确保 NASA Open MCT 这类任务关键型应用的性能。

### [用 Grafana 降低数据中心能耗：一个绿色 IT 成功案例](https://grafana.com/about/events/grafanacon/2023/session/grafana-opentelemetry-to-reduce-electricity-usage-at-sentry-software/?pg=blog&plcmt=body-txt)

6 月 13 日（周二）| 10:15 PDT、19:15 CEST、17:15 UTC

Sentry Software 在帮助公司进行 IT 监控解决方案的业务中，自营了一个数据中心。来听听 Sentry Software CEO Bertrand Martin 分享 Grafana 如何帮助公司将数据中心用电量降低 15%。

面对欧洲的能源危机，Sentry Software 决定借助 Grafana 与 OpenTelemetry 分析其能源足迹并找出优化机会。团队成功把机房温度从 18°C 提升到 27°C，同时仍保持最优运行条件，带来显著的节能效果。不要错过这场分享，学习如何复制 Sentry Software 的成功，达成你所在组织的可持续发展目标。

### [用 Grafana Stack 监控 Daimler Truck 的高吞吐实时遥测数据](https://grafana.com/about/events/grafanacon/2023/session/real-time-telemetry-data-at-daimler-truck/?pg=blog&plcmt=body-txt)

6 月 14 日（周三）| 08:00 PDT、17:00 CEST、15:00 UTC

Daimler Truck 管理着欧洲 8,000 多辆联网巴士的匿名化数据。他们采集车速、GPS 位置、加速度值、制动力等遥测数据，吞吐量约为每秒 300,000 条消息——峰值 7 MB——从车辆产生数据到可被消费的平均延迟约为 5 秒。他们在 Kubernetes 环境中完成这些工作，并通过 Grafana、Grafana Loki、Prometheus（借助 Grafana Mimir）与 Pyrra 组成的栈进行近实时监控。

来观看 tb.lx by Daimler Truck 首席工程师 Adrien Bestel 演示他们如何运行三套环境（dev / int / prod）、使用三个独立的 Grafana 实例，以及如何用 Grafana API 同步对应的仪表盘。

### [用 Grafana 与 Libre Space Foundation 一起追踪卫星](https://grafana.com/about/events/grafanacon/2023/session/satellite-tracking-dashboards-at-libre-space-foundation/?pg=blog&plcmt=body-txt)

6 月 13 日（周二）| 08:15 PDT、17:15 CEST、15:15 UTC

Libre Space Foundation 核心贡献者 Patrick Dohmen 将讲述 SatNOGS——全球最大的开源卫星地面站网络——如何用 Grafana 仪表盘帮助研究者识别并追踪自己的卫星、利用所采集的数据。Grafana 仪表盘是社区的关键连接点，Patrick 将展示你也可以如何用 Grafana 参与卫星搜寻。

下图示意社区分享覆盖的场景谱系：

```
   Grafana CON 2023 社区场次
   ┌──────────────────────────────────────────────────────────────┐
   │  太空          NASA Open MCT / SatNOGS 卫星追踪              │
   │  网络          ESnet 骨干流量与容量预测                      │
   │  安全          NVIDIA TDS 大规模日志威胁检测                 │
   │  物流          DHL Express 业务与 IT 流程改造                │
   │  制造           Daimler Truck 每秒 30 万条车辆遥测           │
   │  可持续        Sentry Software 数据中心节能 15%              │
   └──────────────────────────────────────────────────────────────┘
                     共同的底层：LGTM Stack
        Loki(logs) · Grafana(可视化) · Tempo(traces) · Mimir(metrics)
```

场景千差万别，但底层都是同一套存储与查询组件。

*GrafanaCON 2023 上还有更多内容可以学习。查看[完整日程](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)了解我们还有哪些安排；如果还没注册，请[立即免费注册](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 来听听 Sentry Software CEO Bertrand Martin 分享 Grafana 如何帮助公司将数据中心用电量降低 15%
- 他们采集车速、GPS 位置、加速度值、制动力等遥测数据，吞吐量约为每秒 300,000 条消息——峰值 7 MB——从车辆产生数据到可被消费的平均延迟约为 5 秒
- 团队成功把机房温度从 18°C 提升到 27°C，同时仍保持最优运行条件，带来显著的节能效果

**行文脉络**

- 来自社区，为了社区

*（本段由正文结构与核心要点自动整理。）*
