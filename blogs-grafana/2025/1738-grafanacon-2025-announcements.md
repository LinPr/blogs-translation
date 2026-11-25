# GrafanaCON 2025：Grafana Labs 全部公告指南

> 原文标题：GrafanaCON 2025: A guide to all the announcements from Grafana Labs
> 原文链接：https://grafana.com/blog/grafanacon-2025-announcements/
> 发布日期：2025-05-08

---


## 核心要点

- 使总数超过 50 个。其中包括我们前两个由社区成员实现并维护的社区组件：Datadog Exporter 与 Splunk HEC exporter
- 支持语义化版本：k6 现在遵循语义化版本（Semantic Versioning），这意味着破坏性变更只会在经过明确的弃用警告之后出现在大版本（如 2.0）中
- 今天在 GrafanaCON 2025 上，我们庆祝 k6 开源项目的最新里程碑：它的首个大版本发布
- 今天，Grafana Labs 工程与领导团队的成员带来了一场干货密集的主题演讲，重点介绍了新的开源版本发布（Grafana 12 来了！
- 想了解更多，请看我们的 Grafana 12 发布博客与 observability as code 博客

## 导读

[GrafanaCON 2025](https://grafana.com/events/grafanacon/2025/?pg=blog&plcmt=body-txt) 正在西雅图如火如荼进行中，开源社区的成员们齐聚一堂，探索 Grafana Labs 开源项目的最新更新、分享鼓舞人心的用例，并在这场迄今最大的社区活动中建立持久的联系。（全文分 7 个小节展开。）

---

我们的年度大会聚焦 Grafana 及其扩展开源生态的一切，5 月 6 日以[排得满满当当的议程](https://grafana.com/events/grafanacon/2025/agenda/?pg=blog&plcmt=body-txt)拉开帷幕，包括动手实验室（hands-on labs）、30+ 场现场演讲，以及大量让今年活动独一无二的活动（有人说要办 GrafanaCON *科学展* 吗？！）。

今天，Grafana Labs 工程与领导团队的成员带来了一场干货密集的主题演讲，重点介绍了新的开源版本发布（Grafana 12 来了！）、与 Grafana Alloy 和 Beyla 相关的激动人心的更新，以及更多内容。

继续阅读，了解 GrafanaCON 2025 最新消息汇总。

## Grafana 12 发布

在 [GrafanaCON 2025 开幕主题演讲](https://grafana.com/events/grafanacon/2025/keynote-grafana-12/?pg=blog&plcmt=body-txt)中，我们揭晓了几十个爱上 [Grafana 12](https://grafana.com/grafana/download/12.0.0/?pg=blog&plcmt=body-txt) 的理由——尤其是当你的工作就是让团队、服务，当然还有一大堆漂亮的 Grafana dashboard 保持井然有序时。

本次发布带来强大的新工具，让你的可观测性工作流更上一层楼。你可以用新的 Drilldown 体验深入指标、日志与 Trace；原生管理告警与 recording rule；用 [Git Sync](https://grafana.com/blog/2025/05/07/git-sync-grafana-12/?pg=grafanacon-2025-announcements&plcmt=in-text) 把 dashboard 同步到 GitHub。得益于 [dynamic dashboards](https://grafana.com/blog/2025/05/07/dynamic-dashboards-grafana-12/?pg=grafanacon-2025-announcements&plcmt=in-text)，dashboard 更快、更灵活，具备 tab、条件逻辑，以及极速的表格与 geomap。别错过尝试 SQL Expressions——它可以组合来自任何地方的数据；在 Grafana Cloud 与 Grafana Enterprise 中，你还能用 SCIM 即时同步用户与团队。额外惊喜：全新的配色主题，让 Grafana 真正成为你的。

想了解更多，请看我们的 [Grafana 12 发布博客](https://grafana.com/blog/2025/05/07/grafana-12-release-all-the-new-features/?pg=grafanacon-2025-announcements&plcmt=in-text)与 [observability as code 博客](https://grafana.com/blog/2025/05/07/observability-as-code-grafana-12/?pg=grafanacon-2025-announcements&plcmt=in-text)。如果你希望抢先体验 Git Sync（目前对自建 Grafana OSS 与 Grafana Enterprise 用户为实验性，对 Grafana Cloud 用户为 private preview），请填写[这份意向表](https://docs.google.com/forms/d/e/1FAIpQLSdpzEKac2LL30pc21r12_zFR3s-A7pNNy36gzKOQrJ3Y1S8ww/viewform)。

## Grafana Beyla 捐赠给 OpenTelemetry

大约六个月前，我们踏上了[把 Grafana Beyla 捐赠给](https://github.com/open-telemetry/community/issues/2406) OpenTelemetry 项目的旅程——Beyla 是基于 eBPF 的开源零代码插桩工具。考虑到这一路上开源社区给予的惊人支持，GrafanaCON 显然是分享好消息的完美场合：我们已完成 Beyla 向 OpenTelemetry 的[首批代码投放](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/pull/15)，新项目名为 **OpenTelemetry eBPF Instrumentation**。

我们正全职投入以满足[尽职调查报告（due diligence document）](https://docs.google.com/document/d/1ASIhxHCVCToo2lNrKgGHntb8cRzkShiZ43xlBcP5_Is/edit?tab=t.0)中列出的代码接收标准，这将完成整个捐赠流程。与此同时，我们要衷心感谢自 2023 年以来为 Beyla 以及此次捐赠做出贡献的每一位。没有你们就没有今天，我们期待在 OpenTelemetry 社区内推动零代码插桩的进一步创新。

想了解更多关于此次捐赠的信息，请看[最新的 Beyla 博客](https://grafana.com/blog/2025/05/07/opentelemetry-ebpf-instrumentation-beyla-donation/?pg=grafanacon-2025-announcements&plcmt=in-text)。

## Grafana Assistant：上下文感知的集成式 LLM agent

Grafana Assistant 是一个紧密集成、上下文感知的对话体验。Grafana Assistant 在 Grafana Cloud 中以 private preview 方式提供，通过灵活界面连接你的可观测性数据，让你用自然语言提问任何问题、跳转到任意位置、做出修改，甚至执行调查。

如果你是 Grafana 生态的新手，可以向 Grafana Assistant 询问通用概念；随着你深入具体问题，agent 会钻取 Grafana 中实际可用的可观测性数据，为你的问题提供高度贴合上下文的回答。如果你是更有经验的用户，你可以用自然语言执行查询，甚至让数据在**多步调查**中被分析。

Grafana Assistant 以侧边栏形式出现在 Grafana 界面中，接收当前页面的上下文并提供相关建议。我们会继续改进与调整功能，但目前我们聚焦于在以下核心领域给你最佳体验：

1. **学习、发现与支持**：询问关于你的可观测性数据与配置的问题。agent 还能基于我们的文档、博客与其它网站内容提供上下文相关的最佳实践——全程无需离开 UI。
2. **调研与调查**：为你的故障事件沿合理的思路路径推进，基于真实 SRE 经验提供协助。你甚至可以同时进行多个多步调查。
3. **Dashboarding**：用自然语言创建 dashboard、编辑面板。
4. **在 Grafana 中导航**：agent 理解 Grafana 的 URL 与各类应用，能把你带到需要去的地方——从查看指标、日志、Trace、profile，到声明故障事件、创建 SLO、设置告警。

你可以在我们的 [Grafana Assistant 公告博客](https://grafana.com/blog/2025/05/07/llm-grafana-assistant?pg=grafanacon-2025-announcements&plcmt=in-text)中了解更多。如果你想帮助塑造这个令人兴奋的项目，请今天就[报名参与 private preview](https://docs.google.com/forms/d/e/1FAIpQLSfnuw6efbLjQIS-fkt0jt8E4tismS_Ruzr6wPXfK8PaQ0-mlw/viewform)！

## Grafana k6 1.0：开发者友好的性能测试

近十年来，开源负载与性能测试工具 [Grafana k6](https://grafana.com/oss/k6/?pg=blog&plcmt=body-txt) 一直让团队能主动提升应用可靠性。今天在 GrafanaCON 2025 上，我们庆祝 k6 开源项目的最新里程碑：它的首个大版本发布。

Grafana k6 1.0 正式到来，提供一系列特性，帮助赋能下一代可靠性测试。亮点包括：

- **原生 TypeScript 支持**：k6 1.0 兑现了我们从社区听到的最常见需求之一：一等公民级的 TypeScript 支持。你现在可以借助类型安全与 IDE 自动补全，编写更健壮、更可预测、更易维护的测试，并在测试中直接复用你现有的 TypeScript 代码与类型。
- **支持语义化版本**：k6 现在遵循[语义化版本（Semantic Versioning）](https://semver.org/)，这意味着破坏性变更只会在经过明确的弃用警告之后出现在大版本（如 2.0）中。
- **重构后的测试洞察**：k6 1.0 包含现代化的测试结束摘要，包括按 scenario 区分的指标、结果的层级化分组，以及改进的 check 结果。

想进一步了解 k6 1.0 发布，请看[这篇博客](https://grafana.com/blog/2025/05/07/grafana-k6-1.0-release?pg=grafanacon-2025-announcements&plcmt=in-text)以及 GitHub 上的官方 [k6 release notes](https://github.com/grafana/k6/releases/tag/v1.0.0)。

## 用 Grafana Traces Drilldown 做免查询追踪

当微服务环境出现错误激增时，每一秒都很关键。这正是去年我们推出 [Grafana Traces Drilldown（前身为 Explore Traces）](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/traces/?pg=blog&plcmt=body-txt)的原因——这个应用让你通过简化、免查询的体验，快速调查并可视化 Trace 数据。

今天，我们宣布 Traces Drilldown 正式可用，提供一系列功能以促进深度 Trace 分析——无需编写 TraceQL 查询。最新更新包括：

- **用 exemplar 快速定位问题**：[Exemplar](https://grafana.com/docs/grafana/latest/fundamentals/exemplars/?pg=blog&plcmt=body-txt) 会突出显示代表关键事件或异常的代表性 span，为 Trace 数据中的关键操作提供快速可视摘要。它们帮你关联并优先处理值得进一步调查的区域，无需手工翻查大量 Trace 细节。
- **TraceQL 流式返回带来更快的反馈闭环**：借由对 [TraceQL 查询流式返回](https://grafana.com/docs/tempo/latest/traceql/?pg=grafanacon-2025-announcements&plcmt=in-text#stream-query-results)的支持，Traces Drilldown 现在会在结果产生时逐步返回部分结果，你不再需要等全部结果处理完才能开始分析。
- **性能与可用性改进**：通过修复 public preview 阶段报告的一系列 bug，Traces Drilldown 的 GA 版本带来更好的整体性能与改进的 UI，让你能根据数据中观察到的内容，轻松前进、回溯或从工作流中分叉。

想进一步了解 Traces Drilldown——它属于我们更广义的 [Grafana Drilldown 应用套件](https://grafana.com/blog/2025/02/20/grafana-drilldown-apps-the-improved-queryless-experience-formerly-known-as-the-explore-apps/?pg=grafanacon-2025-announcements&plcmt=in-text)——请看[我们的文档](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/traces/?pg=blog&plcmt=body-txt)。

## Grafana Alloy 更新

我们正在庆祝 [Grafana Alloy 发布](https://grafana.com/blog/2024/04/09/grafana-alloy-opentelemetry-collector-with-prometheus-pipelines/?pg=grafanacon-2025-announcements&plcmt=in-text)一周年——Alloy 是我们的 OpenTelemetry Collector 发行版，内置 Prometheus pipeline，并支持指标、日志、Trace 与 profile。

OpenTelemetry 正迅速成为遥测数据采集、处理与投递的行业标准，而我们致力于让 [Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt) 成为最好的遥测数据 Collector，无论你是否搭配 Grafana Cloud 使用。

事实上，我们非常高兴地看到，在近期 OpenTelemetry 社区的一次 [DevEx 调研](https://opentelemetry.io/blog/2025/devex-survey/)中，Alloy 成为使用量仅次于上游 OpenTelemetry Collector 的 Collector 发行版！

发布一年后，以下只是我们达成的一部分里程碑：

- 目前全球有超过 525000 个活跃 Alloy 实例——而且还在增长。
- 我们为 Alloy 新增了 18 个 [OTel 组件](https://grafana.com/docs/alloy/latest/reference/components/otelcol/?pg=blog&plcmt=body-txt)，使总数超过 50 个。其中包括我们前两个由社区成员实现并维护的[社区组件](https://grafana.com/docs/alloy/latest/get-started/community_components/?pg=blog&plcmt=body-txt)：Datadog Exporter 与 Splunk HEC exporter。
- 在 [/opentelemetry-collector](https://github.com/open-telemetry/opentelemetry-collector) 与 [/opentelemetry-collector-contrib](https://github.com/open-telemetry/opentelemetry-collector-contrib) 仓库中，Grafana Labs 员工总共做出超过 3100 次贡献。其中包括我们在上游 [Datadog receiver](https://grafana.com/blog/2024/06/18/translate-datadog-metrics-into-otlp-with-the-opentelemetry-collector-and-grafana-alloy/?pg=grafanacon-2025-announcements&plcmt=in-text) 上的工作，我们随即把它引入到 Alloy 中。

我们还加入了帮助你从其它 OpenTelemetry 发行版迁移、调试 pipeline，以及在 Grafana Cloud 中通过 [Fleet Management](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/?pg=grafanacon-2025-announcements&plcmt=in-text) 远程管理 Alloy 的功能。我们对未来同样兴奋，包括与 OpenTelemetry 的进一步对齐，以及调试与 Fleet Management 的改进。

想更细致地了解我们一直在做什么、未来还有什么，请看[周年博客](https://grafana.com/blog/2025/05/08/alloy-one-year/?pg=grafanacon-2025-announcements&plcmt=in-text)。

## 2025 Golden Grot Awards 获奖者揭晓

今年，我们庆祝了第三届年度 Golden Grot Awards，表彰来自世界各地最具创意与影响力的 Grafana dashboard——无论出于个人好奇还是关键任务运维而构建。

今天，我们很高兴揭晓 2025 年 Golden Grot 获奖者在个人组与专业组的名单。掌声响起来……

### 实时追踪国际空间站：Ruben Fernandez

Ruben 带着一个追踪国际空间站（ISS）实时位置的全新、令人惊叹的 dashboard 重返 Golden Grot 领奖台。他的交互式 Grafana dashboard 包含 ISS 实时位置地图、NASA 视频流，以及不断更新的高度、速度、乘员与对接航天器数据。该 dashboard 使用多个 API、Python 与 Prometheus 构建，甚至能显示 ISS 何时会从头顶经过——这使它成为天文观测者与太空爱好者共同的心头好。

### 精准清晰地监测污水：Grant Chase

Grant 的 dashboard 为 Morro Bay 污水处理厂提供实时与历史洞察。它面向厂区操作员日常使用而设计，可视化来自数百个传感器、电机、分析仪与厂外提升泵站的数据——这些数据通过 PLC 与 MQTT 采集，存储在 InfluxDB 中。该 dashboard 动态调整数据分辨率以实现逐秒精度，集成实验室数据以支持合规监测，甚至内嵌显微镜视频流。凭借清爽的界面与直观的导航，它已成为确保法规合规并优化厂区性能的关键任务工具。

祝贺两位获奖者以及所有入围者！

*想了解全部公告的更多信息，请阅读我们关于 GrafanaCON 2025 的完整*[新闻稿](https://grafana.com/about/press/2025/05/07/grafana-labs-demonstrates-open-source-leadership-at-grafanacon-2025/?pg=blog&plcmt=body-txt)*。*

---

下图汇总 GrafanaCON 2025 的几条主线及其状态：

```
 ┌────────────────────────────────────────────────────────────────────┐
 │ GrafanaCON 2025（Seattle, 5/6 起）                                 │
 └────────────────────────────────────────────────────────────────────┘
        │                    │                    │
        ▼                    ▼                    ▼
 ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐
 │ 产品发布     │    │ 生态与开源   │    │ 社区与奖项       │
 ├──────────────┤    ├──────────────┤    ├──────────────────┤
 │ Grafana 12   │    │ Beyla → OTel │    │ Golden Grot 2025 │
 │  k6 1.0 GA   │    │  代码已投放  │    │  个人组 Ruben    │
 │ Traces       │    │ Alloy 一周年 │    │  专业组 Grant    │
 │  Drilldown GA│    │  52.5 万实例 │    │                  │
 │ Assistant    │    │  OTel 组件50+│    │                  │
 │  (private    │    │  上游贡献    │    │                  │
 │   preview)   │    │  3100+       │    │                  │
 └──────────────┘    └──────────────┘    └──────────────────┘
```

> 💡 **译注**：注意 Beyla 捐赠的措辞——"initial code drop（首批代码投放）"不等于"捐赠已完成"。开源项目移交要过两道关：一是代码搬进目标仓库（这次做到了），二是满足尽职调查文档里的接收标准（仍在进行）。在此之前，Beyla 的商标、治理与发布节奏仍由 Grafana Labs 掌握，所以文中同时出现"新项目名 OpenTelemetry eBPF Instrumentation"与"Grafana Beyla"两个名字，指的都是同一份代码。

> 💡 **译注**：`hands-on labs`（动手实验室）在这类大会里通常是独立售票的深度培训场次（半天到一天，需要自带笔记本、有讲师带练），与议程里的普通 talk 分开报名。这就是为什么文中把它与"30+ live talks"并列强调——它代表的是大会里"能动手"的那部分内容，而不只是听。

> 💡 **译注**：Grafana Assistant 的四个能力方向里，"Navigating Grafana"最容易被低估。它本质上是把"agent 知道每个页面的 URL 结构与所需参数"这件事产品化了——当你说“帮我看 xxx 服务的 trace”，agent 需要自己拼出 Explore/Traces Drilldown 的 URL 并带上正确的数据源与时间范围。这依赖 Grafana 内部对路由与 app 的强约定，也是"紧耦合"这个词的实际含义。

---

## 总结

**关键结论**

- 使总数超过 50 个。其中包括我们前两个由社区成员实现并维护的社区组件：Datadog Exporter 与 Splunk HEC exporter
- 支持语义化版本：k6 现在遵循语义化版本（Semantic Versioning），这意味着破坏性变更只会在经过明确的弃用警告之后出现在大版本（如 2.0）中
- 今天在 GrafanaCON 2025 上，我们庆祝 k6 开源项目的最新里程碑：它的首个大版本发布

**行文脉络**

- Grafana 12 发布
- Grafana Beyla 捐赠给 OpenTelemetry
- Grafana Assistant：上下文感知的集成式 LLM agent
- Grafana k6 1.0：开发者友好的性能测试
- 用 Grafana Traces Drilldown 做免查询追踪
- Grafana Alloy 更新
- 2025 Golden Grot Awards 获奖者揭晓

*（本段由正文结构与核心要点自动整理。）*
