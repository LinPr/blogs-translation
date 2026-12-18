# Grafana Labs 的 OpenTelemetry 实践：我们如何投资这一新兴行业标准的最新进展

> 原文标题：OpenTelemetry at Grafana Labs: the latest on how we're investing in the emerging industry standard
> 原文链接：https://grafana.com/blog/opentelemetry-at-grafana-labs-the-latest-on-how-were-investing-in-the-emerging-industry-standard/
> 发布日期：2025-07-22

---


## 核心要点

- 开发者项目总监 Ted Young 在 GrafanaCON 2025 主题演讲中分享了几条 OpenTelemetry 之所以重要的关键理由
- 而让这两个项目协同工作，正是 Prometheus 3.0 发布的一大重点
- 关于 OpenTelemetry 如何影响我们内部研发的其它引述散落在 GrafanaCON 2025 各处
- 所以，我们全力投入 OpenTelemetry——一个正快速成为"厂商中立遥测数据"行业标准的开源项目——也就不足为奇了
- 他谈到厂商中立性的作用，以及行业范围内更广泛采用的需要

## 导读

在 Grafana Labs，开源始终是我们所做事情的核心。所以，我们全力投入 OpenTelemetry——一个正快速成为"厂商中立遥测数据"行业标准的开源项目——也就不足为奇了。（全文分 5 个小节展开。）

---

正如 Grafana Labs CTO Tom Wilkie 在 [GrafanaCON 2025](https://grafana.com/events/grafanacon/?pg=opentelemetry-at-grafana-labs-the-latest-on-how-were-investing-in-the-emerging-industry-standard&plcmt=in-text) 上所说，Grafana Labs 用"大帐篷"（big tent）哲学颠覆可观测性生态已超过十年。这套哲学优先考虑互操作性——从最初在 Grafana 里做可视化，到我们持续对 Prometheus 与[许多其它开源项目](https://grafana.com/oss/?pg=opentelemetry-at-grafana-labs-the-latest-on-how-were-investing-in-the-emerging-industry-standard&plcmt=in-text)的贡献。这帮助了市场商品化，让你能以更低成本存储更多数据、获得更好的洞察。而市场正在被再次颠覆——这一次是 OpenTelemetry。

"用户现在真的只需要插桩一次，这份插桩数据就可以发送到外面任何技术栈上，"他在 GrafanaCON 主题演讲中说。"我非常、非常自豪能参与这场运动，用这套很酷的开源方案去颠覆我眼中那个相对停滞的专有技术生态。"

本文我们花点时间回顾一下，在 OpenTelemetry 这件事上我们最关心什么。我们会分享从 GrafanaCON 2025（我们一年中最大的开源活动）得到的一些关键要点，也会更新我们为增加 OpenTelemetry 贡献所做的努力，以及未来几个月我们最期待的方向。

## 为什么 OpenTelemetry 对可观测性——以及对 Grafana Labs——如此重要

开发者项目总监 Ted Young 在 GrafanaCON 2025 主题演讲中分享了几条 OpenTelemetry 之所以重要的关键理由。首先，他谈到厂商中立性的作用，以及行业范围内更广泛采用的需要。

"当你搭建可观测性时，最重的活儿之一就是给你的所有应用、服务和基础设施加上插桩，"Young 说——他是 OpenTelemetry 项目的联合创始人，也是[相对较新加入 Grafana Labs 团队](https://grafana.com/blog/2025/03/27/meet-ted-young-opentelemetry-co-founder-and-the-newest-grafanista/?pg=opentelemetry-at-grafana-labs-the-latest-on-how-were-investing-in-the-emerging-industry-standard&plcmt=in-text)的成员。"如果你每想试一个不同的可观测性工具，就得拆掉并替换掉全部插桩，我们认为那实在不可接受。我们认为你应该写一次、到处运行，而 OpenTelemetry 就是提供这个特性的工具。"

OpenTelemetry 的另一个重要方面是，它通过 Semantic Conventions 标准化来自你系统的数据，这种标准化带来的可预测性，对任何下游任务都非常有帮助——无论是构建 dashboard，还是用 AI 发现相关性。

"它的基本意思就是，如果我们上报一个 HTTP 请求，那它总是以同样的方式上报，"他说。"无论来自 Java 服务、Python 应用还是 Kubernetes，HTTP 就应该看起来像 HTTP。SQL 和其它一切也一样。它应该被高度规范化。"

他还谈到统一不同 signal 的重要性。

"传统上 tracing、metrics、logs，以及现在的 profiling，都是彼此分离的工具，有着完全独立的栈，彼此隔离，使得在这些不同的数据系统之间穿梭很困难，"他说。"OpenTelemetry 不只是把这些不同的 signal 并排放在一起。它把所有这些信息真正整合进一张单一的图里。"

Young 接着谈到我们近期对 OpenTelemetry 项目的一些贡献。我们在 2023 年推出了 Grafana Beyla——一个基于 eBPF 的开源零代码插桩工具——并且[最近把该项目捐赠](https://grafana.com/blog/2025/05/07/opentelemetry-ebpf-instrumentation-beyla-donation/?pg=opentelemetry-at-grafana-labs-the-latest-on-how-were-investing-in-the-emerging-industry-standard&plcmt=in-text)上游，新项目名为 OpenTelemetry eBPF Instrumentation。（注：Beyla 将继续作为 Grafana Labs 对 OpenTelemetry eBPF Instrumentation 工具的发行版存在。）

"我们很高兴它能成为 OpenTelemetry 的一部分，因为对于标准化数据，我们希望做到无论自动插桩还是手动插桩，数据看起来都一样，"Young 说。"我们也对统一遥测感兴趣——尤其是把 eBPF 与 profiling 结合起来。"

## 我们如何把 OpenTelemetry 构建进自己的工具：Grafana Alloy 等

当天晚些时候 Young 与高级软件工程师 Johanna Öjeling 再次登台，谈论 [Grafana Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt)。这个 OpenTelemetry Collector 的开源发行版，专注于把 OTel 与 Prometheus 的精华汇于一处，带来真正优化的混合体验。

[两人讨论了](https://grafana.com/events/grafanacon/2025/opentelemetry-collector-distribution-with-native-prometheus-pipeline-grafana-alloy/?pg=blog&plcmt=body-txt) OpenTelemetry Collector 的历史与定义，以及 Grafana Alloy 如何嵌入 OpenTelemetry 生态。Young 把 Alloy 描述为一把"可观测性瑞士军刀"，用一个工具收集你全部的遥测数据。

Öjeling 还演示了 Alloy 的[实时调试能力](https://grafana.com/docs/alloy/latest/reference/config-blocks/livedebugging/?pg=blog&plcmt=body-txt)、原生 Prometheus pipeline 以及 Fleet Management 特性。她说，Fleet Management 提供了一个便利之处：在一个地方总览你所有的 collector，并远程配置它们。你还可以用它启用和停用 pipeline，而无需重新部署任何 collector。

"这让你能控制成本，同时在你需要的时候能拿到你需要的数据，"她说。

关于 OpenTelemetry 如何影响我们内部研发的其它引述散落在 GrafanaCON 2025 各处。例如，Staff Software Engineer Trevor Whitney 提到他的团队正在[用 OpenTelemetry 改进 Logs Drilldown](https://grafana.com/events/grafanacon/2025/logs-drilldown-grafana-loki/?pg=blog&plcmt=body-txt)——它是 Grafana Drilldown 应用套件的一部分，提供无需查询、点选式的体验，让你快速从可观测性数据中找到洞察。

"大家都知道 Grafana 是一家'大帐篷'公司。所以我们真的很兴奋 OpenTelemetry 带给可观测性社区的这种可移植性，以及这个新标准——它是为你的日志数据增加结构、让你的 Drilldown 活起来的好办法，"他说。

## Prometheus + OTel：Prometheus 3.0 如何解决 OTel 兼容性

你可能会问：为什么一篇讲 OpenTelemetry 的博客里会有 Prometheus 的议题？事实证明，这两个社区重叠度很高——根据我们[第三次年度 Observability Survey](https://grafana.com/observability-survey/?pg=blog&plcmt=body-txt)，70% 的组织在某种程度上同时使用 Prometheus 与 OpenTelemetry，34% 在生产环境中同时使用两者。

而让这两个项目协同工作，正是 Prometheus 3.0 发布的一大重点。

"OTel 的采用率在上升，"产品经理 Goutham Veeramachaneni 说。"我们真的很喜欢 OTel，而如果你回到一年前，在 Prometheus 里用 OTel 并不理想——嗯，是挺痛苦的。但过去一年我们大力推进在 Prometheus 中原生支持 OTel。"

Veeramachaneni 与 Staff Software Engineer Carrie Edwards [讨论了若干更新](https://grafana.com/events/grafanacon/2025/prometheus-3.0-everything-you-need-to-know/?pg=blog&plcmt=body-txt)，包括资源属性（resource attributes）的加入，以及对 OTLP、delta 时间性和 UTF-8 的支持。

"Prometheus 现在原生支持 OpenTelemetry，允许用户把 OTel 指标直接推入 Prometheus，"Veeramachaneni 说。

## 试用 OTel：用 Beyla 玩转 homelab

当然，没有一些有趣副业项目的讨论，就不算 GrafanaCON。如果你只是想起步用 OpenTelemetry，这场 homelab 分享是个不错的起点。

Veeramachaneni 与 Principal Software Engineer Nikola Grcevski 同台，演示了 Beyla 如何在 homelab 中使用——那里的应用由各种语言与框架写成，你对它们的插桩完全没有控制权。

两人演示了如何把 Beyla 与 Prometheus 一起部署。他们还讨论了 OpenTelemetry 的 Semantic Conventions 这个"超能力"，并说明用 Beyla 观测你的服务有多容易。想查看完整场次、了解如何在自家开始试验 OpenTelemetry，[请看完整分享](https://grafana.com/events/grafanacon/2025/homelab-observability-with-ebpf-and-opentelemetry/?pg=blog&plcmt=body-txt)。

## Grafana Labs 现在与未来的 OpenTelemetry 贡献

作为 OpenTelemetry 社区的一部分，Grafana Labs 努力维护着 OpenTelemetry 各语言 SDK、Prometheus 集成以及 OpenTelemetry Collector 生态。我们是 OpenTelemetry [Profiling](https://github.com/open-telemetry/opentelemetry-ebpf-profiler) 努力的重要组成部分，也是新的 [Browser](https://github.com/open-telemetry/community/blob/main/projects/browser-phase-1.md) 与 Mobile 项目的参与者。

还有前面提到的 [Beyla 捐赠](https://grafana.com/blog/2025/05/07/opentelemetry-ebpf-instrumentation-beyla-donation/?pg=opentelemetry-at-grafana-labs-the-latest-on-how-were-investing-in-the-emerging-industry-standard&plcmt=in-text)。把 [OpenTelemetry eBPF Instrumentation](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation) 与 profiling 以及 OpenTelemetry 的其它部分结合起来，能让我们接近"完全自动的全面可观测性"，我们对此很期待。

往前看，我们认为 OpenTelemetry 的 [Semantic Conventions](https://github.com/open-telemetry/semantic-conventions) 很有价值。Semantic Conventions 构成了一份契约，连接遥测数据与遥测所要表达的概念。用 [weaver](https://github.com/open-telemetry/weaver) 等工具生成更好的插桩 API、自动生成 dashboard、改进 AI 编码 agent——我们认为来自 Semantic Convention Tooling SIG 的一系列项目会成为明年 OpenTelemetry 的意外爆款。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等最简单的方式。我们提供慷慨的永久免费额度，以及适用于各种场景的套餐。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

下图示意 Grafana Labs 在 OpenTelemetry 上的投入分布：

```
                    ┌───────────────────── OpenTelemetry 项目 ─────────────────────┐
                    │                                                              │
   Grafana Labs     │  ┌──────────────┐  ┌──────────────┐  ┌───────────────────┐   │
   的投入 ─────────▶ │  │ 语言 SDK      │  │ Collector     │  │ Semantic          │   │
                    │  │ (多语言维护)   │  │ 生态          │  │ Conventions       │   │
                    │  └──────┬───────┘  └──────┬───────┘  └────────┬──────────┘   │
                    │         │                 │                   │              │
                    │  ┌──────▼───────┐  ┌──────▼───────┐  ┌────────▼──────────┐   │
                    │  │ Profiling    │  │ Browser      │  │ weaver / Tooling  │   │
                    │  │ eBPF profiler│  │ Mobile       │  │ SIG（生成式工具）   │   │
                    │  └──────┬───────┘  └──────────────┘  └───────────────────┘   │
                    │         │                                                    │
                    │  ┌──────▼──────────────────────┐                             │
                    │  │ OTel eBPF Instrumentation    │  ◀── 由 Beyla 捐赠而来      │
                    │  │ （Beyla 仍是其发行版）         │                             │
                    │  └──────────────────────────────┘                             │
                    └──────────────────────────────────────────────────────────────┘
                                        │
                     Grafana Labs 自己的产品如何消费这些成果
                                        ▼
        ┌───────────────────────────────────────────────────────────────────┐
        │ Grafana Alloy（OTel Collector 发行版 + 原生 Prometheus pipeline）      │
        │   · Live debugging  · Fleet Management（远程配置 / 启停 pipeline）      │
        ├───────────────────────────────────────────────────────────────────┤
        │ Prometheus 3.0：resource attributes · OTLP · delta temporality · UTF-8 │
        ├───────────────────────────────────────────────────────────────────┤
        │ Drilldown 系列（Logs Drilldown 借 OTel 结构化日志做无查询下钻）           │
        └───────────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：**"插桩一次，随处发送"（instrument once, send anywhere）是 OpenTelemetry 最根本的价值主张**，而它解决的其实是一个**沉没成本**问题。插桩是一项不产生业务价值、但必须做的重活；如果它和某个厂商绑定，那么"换厂商"的成本就等于"重新插桩一遍所有服务"。这个成本高到足以把客户锁死——所以厂商中立性不是理想主义，而是**把切换成本从客户端转移到数据格式上**。理解了这一点，就能理解为什么 Grafana Labs 愿意把 Beyla 这样自己做的项目捐给上游。

> 💡 **译注**：**Semantic Conventions 是"契约"这个比喻值得琢磨**。它约束的不是代码接口，而是**数据字段的语义**：`http.request.method` 这个名字下放的必须是 HTTP 方法，不能是别的东西。有了这份契约，下游一切——dashboard 模板、告警规则、AI 做相关性分析——都可以基于字段名而不是"猜这个团队怎么命名的"来工作。文中说 Tooling SIG 会成"意外爆款"，逻辑就在这里：**一旦语义稳定，工具就能自动生成**（用 weaver 生成插桩 API、生成 dashboard），而生成的东西比人手写的更一致。

> 💡 **译注**：注意 **70% 用 Prometheus、34% 生产环境同时用两者** 这组数字的解读方式。70% 说明 Prometheus 是既成事实的指标标准；34% 说明"两者并用"还不是主流——也就是说，**OTel 与 Prometheus 的融合仍处在早期**。这也是 Prometheus 3.0 把 OTLP 原生接收、UTF-8 指标名、delta temporality 都做进去的原因：不是要谁取代谁，而是**降低同时使用两者的摩擦**。对你的实践含义是：短期内不必在"用 OTel 还是 Prometheus"之间二选一，规划时就按"两者共存"来设计。

> 💡 **译注**：**Beyla 捐赠给 OpenTelemetry 之后，"Beyla"这个名字仍然存在**——这一点很容易搞混。准确的关系是：上游项目叫 **OpenTelemetry eBPF Instrumentation**（社区共同维护），**Beyla 是 Grafana Labs 基于它构建的发行版**（类似 Prometheus 与各种发行版、或 Linux 与各发行版的关系）。所以在文档、issue、配置里看到 Beyla 特有的字段时，要意识到那是发行版的增量，不一定是上游标准。

> 💡 **译注**：**"把不同 signal 整合进一张单一的图"** 这句话是 OTel 与"多合一平台"式方案的分野。很多平台的做法是把 traces、metrics、logs 分别存、分别查，再在 UI 上并排展示——这是"堆叠"；而 OTel 的模型里，同一个 span 上可以挂 metrics 的 exemplar、可以挂 log 的 trace_id、可以挂 profile 的关联，**它们共享同一套 Resource 与 context**。真正的差别在"关联是否靠 ID 硬凑"与"关联是否是数据模型自带的"。这直接决定了你排查问题时能不能一跳到底。

---

## 总结

**关键结论**

- 开发者项目总监 Ted Young 在 GrafanaCON 2025 主题演讲中分享了几条 OpenTelemetry 之所以重要的关键理由
- 而让这两个项目协同工作，正是 Prometheus 3.0 发布的一大重点
- 关于 OpenTelemetry 如何影响我们内部研发的其它引述散落在 GrafanaCON 2025 各处

**行文脉络**

- 为什么 OpenTelemetry 对可观测性——以及对 Grafana Labs——如此重要
- 我们如何把 OpenTelemetry 构建进自己的工具：Grafana Alloy 等
- Prometheus + OTel：Prometheus 3.0 如何解决 OTel 兼容性
- 试用 OTel：用 Beyla 玩转 homelab
- Grafana Labs 现在与未来的 OpenTelemetry 贡献

*（本段由正文结构与核心要点自动整理。）*
