# 认识 OpenTelemetry eBPF Instrumentation：我们为何把 Grafana Beyla 捐赠给 OpenTelemetry

> 原文标题：Introducing OpenTelemetry eBPF Instrumentation: Why we donated Grafana Beyla to OpenTelemetry
> 原文链接：https://grafana.com/blog/opentelemetry-ebpf-instrumentation-beyla-donation/
> 发布日期：2025-05-08

---


## 核心要点

- Beyla 的使用量显著增长，每月从我们的官方仓库拉取超过 100000 个 Docker 镜像
- 第一个版本的 Beyla于 2023 年 11 月发布，功能与插桩支持都很有限，但它能为任何编程语言编写的应用生成 OpenTelemetry HTTP 指标
- 基于客户反馈，我们还增加了对网络指标采集的支持，以及 SQL、HTTP/2、Redis、Kafka 等额外协议
- 虽然我们在 2023 年就知道 Beyla 能填补 OpenTelemetry 工具链的一处空白，但我们也清楚，开源世界到处是没能获得关注的项目
- 2024 年秋天，我们能够用单个 Beyla 实例插桩完整的 OpenTelemetry demo，且只需一条 Helm 命令即可安装（见下）

## 导读

在 Grafana Labs，我们对 OpenTelemetry 项目有着深刻而长期的承诺。多年来，我们一直优先在产品与开源项目中构建与 OTel 的兼容性——[Grafana Beyla](https://grafana.com/oss/beyla-ebpf/?pg=blog&plcmt=body-txt) 一直是这些努力中的领先范例。（全文分 3 个小节展开。）

---

事实上，大约六个月前，我们踏上了[把 Beyla 捐赠](https://github.com/open-telemetry/community/issues/2406)给 OpenTelemetry 项目的旅程——Beyla 是基于 eBPF 的开源零代码插桩工具。在 Grafanista 们与开源社区的大力帮助与支持下，我们很高兴在 [GrafanaCON 2025](https://grafana.com/blog/2025/05/07/grafanacon-2025-announcements/?pg=opentelemetry-ebpf-instrumentation-beyla-donation&plcmt=in-text) 上宣布：我们已完成 Beyla 向 OpenTelemetry 的[首批代码投放](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/pull/15)，新项目名为 **OpenTelemetry eBPF Instrumentation**。

我们正全职投入以满足[尽职调查报告](https://docs.google.com/document/d/1ASIhxHCVCToo2lNrKgGHntb8cRzkShiZ43xlBcP5_Is/edit?tab=t.0)中列出的代码接收标准，这将完成整个捐赠流程。

首先，作为 Beyla 的维护者，我想借此机会感谢每一位为该项目做出贡献的人。没有你们的贡献，我们绝不可能把 Beyla 做成今天这样，也不可能向开源社区做出这一重要贡献。我还要感谢 OpenTelemetry 社区中审阅了我们提案与尽职调查报告的每一位（后文会详细说明）。

现在，我们仔细看看为什么捐赠 Beyla、这对用户与更广泛的开源社区意味着什么，以及接下来的安排。

## 为什么 Grafana Labs 把 Beyla 捐赠给 OpenTelemetry

两年多前开始做 Beyla 时，我们并不确切知道会面对什么。我们知道需要一个工具，能为编译型语言捕获应用级遥测，而无需重新编译应用。作为开源优先、指标优先的公司，且没有遗留的专有插桩协议，我们决定构建一个能用 OpenTelemetry 与 eBPF 导出应用级指标的工具。

[第一个版本的 Beyla](https://grafana.com/blog/2023/11/14/grafana-beyla-1.0-release-zero-code-instrumentation-for-application-telemetry-using-ebpf/?pg=opentelemetry-ebpf-instrumentation-beyla-donation&plcmt=in-text)于 2023 年 11 月发布，功能与插桩支持都很有限，但它能为任何编程语言编写的应用生成 OpenTelemetry HTTP 指标。它没有其它依赖、资源消耗极低、不需要专门的额外 agent，而且单个 Beyla 实例就能插桩多个应用。

在少数用户的成功部署之后，我们意识到这个工具有一项独特的超能力：**在所有其它方案都失败的地方完成插桩并产生遥测**。

Beyla 的主要用户在运行遗留应用——这些应用无法轻易用 OpenTelemetry 插桩，也无法从专有插桩方案迁移出来。我们也开始看到一些用户：他们无法方便地获取源码或应用配置、运行着非常多样的技术栈、希望各环境之间有统一的指标。

我们实质上在既有的 OpenTelemetry 工具中找到了一个**细分场景**，或者说功能空白。有大量人更偏好零代码（零投入）插桩——出于这样那样的原因，他们不能或不情愿为所运行的各种技术栈逐一实现 OpenTelemetry。这时我们意识到，Beyla 应该成为一个真正由社区拥有的项目——既然如此，它就该归属于 OpenTelemetry 这顶伞下。

## 为什么现在把 Beyla 捐赠给 OpenTelemetry？

虽然我们在 2023 年就知道 Beyla 能填补 OpenTelemetry 工具链的一处空白，但我们也清楚，开源世界到处是没能获得关注的项目。我们想先看看 Beyla 的使用量能否保持并增长。

随着早期采用者的反馈进来，我们也知道 Beyla 还缺不少功能。在捐赠项目之前，有几件事我们想先处理好。

例如，第一版 Beyla 不支持分布式追踪，而且只能插桩 HTTP 与 gRPC 协议。我们花了大约一年、经过许多次迭代，才最终搞定了基于 eBPF 的通用 OpenTelemetry 分布式追踪。基于客户反馈，我们还增加了对网络指标采集的支持，以及 SQL、HTTP/2、Redis、Kafka 等额外协议。

2024 年秋天，我们能够[用单个 Beyla 实例插桩完整的 OpenTelemetry demo](https://grafana.com/events/observabilitycon/2024/opentelemetry-grafana-alloy-beyla-demo-of-instrumentation-ingestion/?pg=opentelemetry-ebpf-instrumentation-beyla-donation&plcmt=in-text)，且只需一条 Helm 命令即可安装（见下）。我们也摸清了在生产环境支持并运行 eBPF 工具需要付出的代价。Beyla 的使用量显著增长，每月从我们的官方仓库拉取超过 100000 个 Docker 镜像。

Beyla 的社区贡献者数量也达到 Grafana Labs 员工数量的十倍以上。此时，我们确信能够持续发展并维持这个项目，是时候提议捐赠了。

## 展望：捐赠之后 Beyla 何去何从？

简而言之，Beyla 将继续作为 Grafana Labs 对上游 OpenTelemetry eBPF Instrumentation 的**发行版**存在。随着上游 OpenTelemetry 仓库的推进，我们会逐步从 Beyla 仓库中移除代码，改为从 OpenTelemetry eBPF Instrumentation 项目拉取。Beyla 维护者会**先在上游工作**，以避免代码与工作量的重复。

我们希望 Beyla 仓库最终成为一个薄封装（thin wrapper），只保留 Grafana 特有、不适合厂商中立项目的功能。例如，Beyla 可能保留便于上手 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 的功能，或与 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=opentelemetry-ebpf-instrumentation-beyla-donation&plcmt=in-text)（我们的 OpenTelemetry Collector 发行版，内置 Prometheus pipeline 并支持指标、日志、Trace 与 profile）集成的功能。

再次衷心感谢自 2023 年以来为 Beyla 以及此次捐赠做出贡献的每一位。特别要感谢 Juraci Paixão Kröhling——Grafana Labs 前首席工程师、OpenTelemetry 维护者，他在捐赠流程的每一步都为我们提供了指导。

我还要特别感谢 OpenTelemetry 维护者 Tyler Yahn 与 OpenTelemetry 联合创始人 Morgan McLean，他们审阅了我们的提案、持续给出宝贵反馈，并准备了尽职调查报告。

我们期待在 OTel 社区内推动零投入插桩的进一步创新！想了解更多或分享反馈，欢迎参加我们的 [OpenTelemetry eBPF Instrumentation 特别兴趣小组（SIG）例会](https://docs.google.com/document/d/1ZkmUT2EHKfgtLqrgx3WI8aBy2QNyZeTwSKXxe3DI6Pw/edit?tab=t.0#heading=h.qmcppej1vhtj)，或通过 [GitHub](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation) 联系我们。我们很想知道你的想法。

---

下图示意捐赠之后代码与发行版的关系：

```
 ┌──────────────────────────────────────────────────────────────┐
 │  open-telemetry/opentelemetry-ebpf-instrumentation           │
 │  （厂商中立，社区共治）                                       │
 │    eBPF 采集核心 / 协议解析 / 分布式追踪 / OTLP 导出           │
 └──────────────────────────┬───────────────────────────────────┘
                            │  上游开发 → 下游拉取
                            ▼
 ┌──────────────────────────────────────────────────────────────┐
 │  grafana/beyla（Grafana Labs 发行版 / 薄封装）                │
 │    仅保留 Grafana 特有部分：                                  │
 │      · 与 Grafana Cloud 的顺畅上手                            │
 │      · 与 Grafana Alloy 的集成                                │
 └──────────────────────────────────────────────────────────────┘

 时间线 →
 2023-11  Beyla 1.0（HTTP metrics）
 2024     分布式追踪 + SQL/HTTP2/Redis/Kafka + 网络指标
 2024-10  单实例插桩整个 OTel demo；月拉取 10 万+ 镜像
 2025-05  首批代码投放 → OpenTelemetry eBPF Instrumentation
 后续     满足尽职调查标准 → 捐赠流程收尾
```

> 💡 **译注**：这里最关键的概念区分是"**捐赠**"与"**发行版**"并存。捐赠之后不等于 Beyla 消失，而是变成了类似 "RHEL 之于 Fedora" 的关系：核心在上游（厂商中立、社区共治），下游 Beyla 只保留 Grafana 特有部分。文中"thin wrapper（薄封装）"和"work upstream first（先在上游工作）"是同一件事的两面——避免 fork 出两套逐渐分叉的代码。

> 💡 **译注**：`due diligence document`（尽职调查报告）是 CNCF/OpenTelemetry 接收项目的必过关卡。它由 OTel 维护者牵头撰写，逐项审查代码来源、许可证、商标、依赖、安全实践、治理与贡献者多样性等。文中"initial code drop"只是把代码搬进目标仓库，**只有这份文档列出的标准全部满足，捐赠才算完成**。所以两个名字会并存一段时间。

> 💡 **译注**：文中那条社区贡献者的数据（"社区贡献者数量是 Grafana Labs 员工的十倍以上"）其实是捐赠决策的**核心依据**之一。开源项目捐赠的目的是把治理权交给中立方，但如果项目实际上没有外部贡献者，捐出去也只是换个仓库地址。这条数据加上"每月 10 万+ 镜像拉取"，共同构成了"这个项目有真实的社区生命力、不依赖单一厂商"的证据。

---

## 总结

**关键结论**

- Beyla 的使用量显著增长，每月从我们的官方仓库拉取超过 100000 个 Docker 镜像
- 第一个版本的 Beyla于 2023 年 11 月发布，功能与插桩支持都很有限，但它能为任何编程语言编写的应用生成 OpenTelemetry HTTP 指标
- 基于客户反馈，我们还增加了对网络指标采集的支持，以及 SQL、HTTP/2、Redis、Kafka 等额外协议

**行文脉络**

- 为什么 Grafana Labs 把 Beyla 捐赠给 OpenTelemetry
- 为什么现在把 Beyla 捐赠给 OpenTelemetry？
- 展望：捐赠之后 Beyla 何去何从？

*（本段由正文结构与核心要点自动整理。）*
