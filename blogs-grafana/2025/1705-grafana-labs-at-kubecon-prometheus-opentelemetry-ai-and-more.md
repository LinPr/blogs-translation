# Grafana Labs 在 KubeCon：Prometheus、OpenTelemetry、AI 等

> 原文标题：Grafana Labs at KubeCon: Prometheus, OpenTelemetry, AI, and more
> 原文链接：https://grafana.com/blog/grafana-labs-at-kubecon-prometheus-opentelemetry-ai-and-more/
> 发布日期：2025-03-22

---


## 核心要点

- 去年 Prometheus 发布了 3.0 版本，其中包含若干新特性与增强，以及焕新的 UI/UX
- Grafana Labs 是今年 KubeCon Europe 的骄傲的银牌赞助商，包括 Observability Day 2025
- 如果你打算参加，欢迎到 KubeCon 赞助商解决方案展区的 S462 展台，和团队见面并领些周边（毕竟谁不想来张新的 Grot 贴纸呢？
- 实际动手参与的前置条件：Linux 或 Mac 开发机、git、已安装 Go 1.23
- 了解如何参与 v3 的新倡议、如何反馈，并获得解答疑问的机会！

## 导读

又到了一年中的这个时候：我们正在为 KubeCon 做准备，迫不及待想在那里见到你！（全文分 1 个小节展开。）

---

[KubeCon + CloudNativeCon Europe 2025](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 将于 4 月 1–4 日在伦敦举行，把开源爱好者汇聚到 Cloud Native Computing Foundation 的旗舰大会。Grafana Labs 是今年 KubeCon Europe 的[骄傲的银牌赞助商](https://grafana.com/events/kubecon/?pg=grafana-labs-at-kubecon-prometheus-opentelemetry-ai-and-more&plcmt=in-text)，包括 [Observability Day 2025](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/observability-day/)。

如果你打算参加，欢迎到 KubeCon 赞助商解决方案展区的 S462 展台，和团队见面并领些周边（毕竟谁不想来张新的 Grot 贴纸呢？！）。

![](https://grafana.com/media/blog/2025/03/kubecon-eu-2025/kubecon-eu-2025-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

你也可以[联系我们安排一次会面](https://go2.grafana.com/KubeCONEU2025-ExternalMeetingRequestPage.html?pg=grafana-labs-at-kubecon-prometheus-opentelemetry-ai-and-more&plcmt=in-text)，与我们的专家交流，或参加我们参与的某场演讲（详见下文）。

## Grafana Labs 参与的 KubeCon 场次

以下演讲（均为当地时间）由 Grafana Labs 团队成员主讲或参与：

### [Contribfest：贡献指南与工作坊——帮我们一起改进 Prometheus 生态！](https://kccnceu2025.sched.com/event/1tcx4/contribfest-contribution-guide-and-workshop-help-us-improve-the-prometheus-ecosystem)

**4 月 2 日周三** • **11:15 - 12:30 BST**

你是否想过，把你一直想对 Prometheus 或 Alertmanager server 做的那个小修补贡献上去？或者向 Prometheus 提更大的改动，比如改进 TSDB 存储、API，或者 PromQL、OpenMetrics、Remote Write 这类 Prometheus 标准？

这可能比你想象的容易！在这个工作坊中，我们会给 Prometheus 提一个示例代码改动。参与者将学习并练习：

- 如何在 Prometheus 与 Alertmanager、avalanche 等辅助项目的 Go 代码库中找到各个代码组件
- 如何通过 Prometheus 提案流程提出更大的改动
- 如何测试与基准测试 Prometheus
- 如何为改动写文档
- 有一天成为 maintainer 需要什么！

本场由以下讲师主讲：

- Björn Rabenstein，Grafana Labs 首席软件工程师
- Arthur Silva Sens，Grafana Labs 高级软件工程师
- Bartłomiej Płotka，Google 高级软件工程师
- Arianna Vespri，软件工程师

实际动手参与的前置条件：Linux 或 Mac 开发机、git、已安装 Go 1.23。

### [Prometheus 深度解析：v3.0 及之后的新特性](https://kccnceu2025.sched.com/event/1tcxG/prometheus-30-has-released-deep-dive-into-features-and-roadmap-richard-hartman-grafana-labs?iframe=no)

**4 月 2 日周三** • **14:30 - 15:00 BST**

Prometheus 诞生于 SoundCloud，如今已是 CNCF 的毕业项目，成为 Kubernetes 及其之外监控与告警的事实标准。它受益于丰富的生态，包括 Alertmanager、多语言的高效 client library、可安装在 Kubernetes 上的 Prometheus Operator、提供原始数据的大量 Exporter，甚至还有能把它跑到超大规模的项目。

去年 [Prometheus 发布了 3.0 版本](https://prometheus.io/blog/2024/11/14/prometheus-3-0/)，其中包含若干新特性与增强，以及焕新的 UI/UX。来听 Grafana Labs 资深软件工程师 Fiona Liao 与 Red Hat 高级软件工程师 Saswata Mukherjee——两位都是 Prometheus 团队成员——讲解它为社区带来了什么、上游在 v3 特性上的持续进展，以及如何充分利用它们。了解如何参与 v3 的新倡议、如何反馈，并获得解答疑问的机会！

### [用 OpenTelemetry 增强数据库可观测性](https://kccnceu2025.sched.com/event/1txE9/enhancing-database-observability-with-opentelemetry-marylia-gutierrez-grafana-labs?iframe=no)

**4 月 2 日周三** • **14:30 - 15:00 BST**

随着 OpenTelemetry 数据库语义约定（semantic conventions）近期趋于稳定，现在正是 OSS 库为用户提供他们一直想要的可观测性的绝佳时机。这场由 Grafana Labs 资深软件工程师 Marylia Gutierrez 主讲的演讲，将深入讲解如何用 OpenTelemetry SDK 为你的应用做插桩，以改善可观测性并从数据库中采集可付诸行动的遥测数据。了解目前按语言与数据库划分的 SDK 实现情况、它们当前的不足，以及你如何贡献并开发缺失的插桩。

无论你是 SRE、开发者还是数据库管理员，这场演讲都会为你提供工具与知识，让你的数据库系统更清晰、更高效。

### [阿西莫夫的机器人第零定律：面向 AI 的可观测性](https://kccnceu2025.sched.com/event/1txEF/asimovs-zeroth-law-of-robotics-observability-for-ai-nicole-van-der-hoeven-grafana-labs?iframe=no)

**4 月 2 日周三** • **16:15 - 16:45 BST**

机器人不得伤害人类。机器人必须服从人类。机器人必须保护自身的存在。

这是 Isaac Asimov 的三条[机器人定律](https://en.wikipedia.org/wiki/Three_Laws_of_Robotics)，用于规范人工智能的伦理编程。从巴特勒圣战到天网再到赛昂人，多年来我们一直在把关于人工智能的集体噩梦变成不朽的神话。但还有一条未被提及、却是这一切前提的定律：机器人必须是可观测的。

在这场由 Grafana Labs 高级开发者关系倡导者 Nicole van der Hoeven 主讲的演讲中，你将探索 AI 的不同类型、让观测 AI 有别于观测应用的因素，以及我们可能想"倾听"的 AI 专属遥测信号。如何处理大数据集？如何观测模型漂移（model drift）？如何考虑 LLM 的成本？如何用分布式追踪来跟踪事件序列？这场演讲一半是警示寓言、一半是技术演示，展示如何用 OpenTelemetry、Prometheus、OpenLit 等对 AI 应用做插桩与监控。

### [下一代 DaemonSet 自动扩缩容](https://kccnceu2025.sched.com/event/1tx8F/the-next-generation-of-daemonset-autoscaling-adam-bernot-google-cloud-bryan-boreham-grafana-labs?iframe=no)

**4 月 2 日周三** • **17:00 - 17:30 BST**

想象同一个集群里既有 4 核的小节点，也有 64 核的大节点，而某个 DaemonSet 在大节点上要做的工作多得多。你要如何恰当地设置资源 request 与 limit？

当负载在节点间分布不均时，为以 DaemonSet 形式部署的工作负载管理资源可能很困难。静态分配会导致利用率过高或过低，以及调度问题。VPA 有帮助，但它目前假设所有 pod 的负载是一致的——对某些类型的工作负载来说，这是个糟糕的假设。

在这场演讲中，Grafana Labs 杰出工程师 Bryan Boreham 与 Google Cloud 软件工程师 Adam Bernot 将讨论他们的案例研究、为什么这个特性会有用，以及他们的原型如何为 DaemonSet 实现按 pod 的 VPA，以提升资源效率与稳定性，并免除手工调参的需要。这是你了解这项即将推出的特性，并与正在实现它的人直接交流的机会！

### [日志、指标、Trace 与混乱：一场交互式可观测性冒险游戏](https://kccnceu2025.sched.com/event/1txG5/logs-metrics-traces-and-mayhem-an-interactive-observability-adventure-game-jay-clifford-tom-glenn-grafana-labs?iframe=no)

**4 月 2 日周三 • 17:45 - 18:15 BST**

你是否曾想过在你自己的可观测性栈上真的玩一局游戏？嗯，你可以。不仅 [Doom 能在 Grafana 上跑](https://grafana.com/blog/2022/03/31/can-grafana-run-doom/?pg=grafana-labs-at-kubecon-prometheus-opentelemetry-ai-and-more&plcmt=in-text)，我们还[做了一个真正的文字冒险游戏](https://grafana.com/blog/2024/11/20/metrics-logs-traces-and-mayhem-introducing-an-observability-adventure-game-powered-by-grafana-alloy-and-otel/?pg=grafana-labs-at-kubecon-prometheus-opentelemetry-ai-and-more&plcmt=in-text)。

来和 Grafana Labs 的两位高级开发者关系倡导者 Jay Clifford 与 Tom Glenn 一起玩一局真正的文字式可观测性冒险游戏！手持行业工具——指标、日志与 Trace——你将学会穿越调试与优化的迷宫，从黑暗巫师的魔爪中拯救你的应用！

在这场互动式演讲中，你会进入一局现场演示的游戏，看到每种遥测类型如何被用来解决真实世界的可观测性难题。当玩家遇到障碍时，他们将运用 OpenTelemetry 的力量收集关键数据，并使用 Grafana、Loki、Tempo 与 Prometheus 等 OSS 工具做出明智决策。

无论你是可观测性新手还是资深工程师，这场演讲都会提升你的调试技能，并展示如何为你的团队把可观测性培训"游戏化"。所以，装备起来吧，冒险者——你的任务在等着你！

### [在 Etsy 把 Prometheus 推到极限](https://kccnceu2025.sched.com/event/1txHp/pushing-the-limits-of-prometheus-at-etsy-chris-leavoy-etsy-bryan-boreham-grafana-labs?iframe=no)

**4 月 3 日周四** • **11:45 - 12:15 BST**

深入探索把 Prometheus 推过其性能极限的旅程。这场由 Etsy 资深可观测性工程师 Chris Leavoy 与 Grafana Labs 杰出工程师 Bryan Boreham 主讲的演讲，提供了内部人士视角：如何用一台 128 核、4TB 内存的强力机器扩展单个 Prometheus 实例，并在峰值时处理惊人的 5 亿个指标。这是一个充满经验教训、洞察与可付诸行动要点的故事，来自运营业界最大 Prometheus 服务器之一的实践。

演讲将涵盖：

- **突破边界**：探讨在 Prometheus 设计中遇到的挑战，以及他们如何应对。
- **定位瓶颈**：了解如何结合可观测性信号——指标、profile 与 Trace——来精确定位并克服性能障碍。
- **构建韧性**：揭示优化指标体量、提升 Prometheus 在高负载下可靠性的策略。

这场演讲不只是把技术推到边缘——它讲的是学会更聪明地工作、构建更好的系统，并打造更有韧性的可观测性栈。

### [Prometheus 与 OpenTelemetry 互操作性的现状](https://kccnceu2025.sched.com/event/1txIA/the-state-of-prometheus-and-opentelemetry-interoperability-arthur-sens-grafana-juraj-michalek-swiss-re?iframe=no)

**4 月 4 日周五** • **11:45 - 12:15 BST**

Prometheus 与 OpenTelemetry 是两个专注可观测性的 CNCF 项目，在各自的主要目标上都表现出色。然而它们采取了略有不同的路径，让两个项目良好协作一直是件难事。

在这场演讲中，Grafana Labs 高级软件工程师 Arthur Silva Sens 与 Swiss RE 高级日志与监控工程师 Juraj Michálek（两人都是 Prometheus 与 OpenTelemetry 社区的活跃贡献者）将展示用户在集成 Prometheus 与 OTel 时会遇到的所有常见挫败，以及 OpenTelemetry-Prometheus SIG（特别兴趣小组）过去一年为把 Prometheus+OTel 变成一段爱情故事所做的全部工作。

听完这场演讲，你将理解这两个项目之间让互操作如此困难的核心哲学差异、为改善现状已取得的进展，以及近期可以期待什么。

### [C.A.L.L.I.N.G. now I'm calling you, calling you now](https://kccnceu2025.sched.com/event/1txDH/calling-now-im-calling-you-calling-you-now-mario-macias-terra-tauri-grafana-labs?iframe=no)

**4 月 4 日周五** • **14:30 - 15:00 BST**

Kubernetes API 很棒，也很有吸引力，尤其是在构建可观测性方案时。没人希望自己的网络或请求遥测里只有裸的 IP 地址与端口；能看到 pod 与 service 元数据要好得多。但更好的是：获取集群中所有节点的信息，可以帮你产出出色的服务图（service graph）。

这场来自 Grafana Labs 两位资深软件工程师 Mario Macías 与 Terra Tauri 的演讲，讲述了他们如何通过部署大量使用 Kubernetes API 的可观测性工具，把自家最大的生产集群的 Kubernetes API 搞挂了。他们将展示为避免重蹈覆辙所用的技巧：通过应用配置变更并构建服务，帮助把 Kubernetes API 与那些"渴求信息"的可观测性工具隔离开，同时保持功能完整。

### [用 eBPF 实现非侵入、高性能、即时的网络监控](https://kccnceu2025.sched.com/event/1txDK/using-ebpf-for-non-invasive-performant-instant-network-monitoring-mario-macias-marc-tuduri-grafana?iframe=no)

**4 月 4 日周五** • **15:15 - 15:45 BST**

传统上，监控网络连接需要设备能导出数据流（flow）。随着软件定义网络的兴起，提供可观测性能力成了 SDN 供应商的责任，或者依赖基于软件的数据包分析器——而后者往往对集群性能有明显影响。

eBPF 被认为是一种高效、非侵入的机制，可观测集群网络各层（从 L3 到 L7），并自动提取相关信息，而无需重新部署网络基础设施或应用。

这场由 Grafana Labs 资深软件工程师 Mario Macías 与高级软件工程师 Marc Tudurí 主讲的演讲，讲解了 Grafana 在提供开箱即用的网络与服务可观测性方面的旅程：他们如何连接到服务基础设施的不同层次、网络数据包如何在系统中流动、低层网络信息如何与 Kubernetes 元数据匹配以改善用户的数据导航，等等。

### [从混乱到可控：在多租户世界把访问控制迁移到 OpenFGA](https://kccnceu2025.sched.com/event/1txIJ/from-chaos-to-control-migrating-access-control-to-openfga-in-a-multi-tenant-world-jo-guerreiro-grafana-labs-poovamraj-thanganadar-thiagarajan-okta?iframe=no)

**4 月 4 日周五** • **15:15 - 15:45 BST**

设计既能让个人无缝使用、又能扩展到数百万资源的访问控制，是一项复杂挑战。

从糟糕的搜索性能，到功能不一致，再到多租户 schema 差异，问题总是层出不穷。在这场演讲中，Grafana Labs 工程经理 Jo Guerreiro 与 Okta 高级软件工程师 Poovamraj Thanganadar Thiagarajan 将讲解 Grafana Access 团队如何借助 CNCF 沙箱项目 OpenFGA 来应对这些问题：迁移现有访问控制 schema，并重新思考资源搜索策略。

如果你曾好奇，作为一名平台工程师要支撑一个拥有数百万资源的多租户系统上的访问控制需要付出什么，这就是你了解如何编排一次从现有访问控制系统迁移的机会，也能听到开发安全关键系统的那些奇特挑战。

下图示意 Grafana Labs 在这些演讲中覆盖的技术栈层次：

```
   应用 / AI 层      ┌───────────────────────────────────────┐
                    │ AI 可观测性（第零定律）               │
                    │ 数据库插桩（OTel SemConv）            │
                    └───────────────────────────────────────┘
   指标 / 采集层      ┌───────────────────────────────────────┐
                    │ Prometheus 3.0 / 极限压测 / 贡献流程  │
                    │ OTel ↔ Prometheus 互操作              │
                    │ DaemonSet 按 pod 的 VPA               │
                    └───────────────────────────────────────┘
   集群 / 网络层      ┌───────────────────────────────────────┐
                    │ K8s API 保护（别把 API 打挂）         │
                    │ eBPF 网络可观测（L3→L7）              │
                    └───────────────────────────────────────┘
   平台 / 安全层      ┌───────────────────────────────────────┐
                    │ OpenFGA 访问控制迁移（多租户）        │
                    └───────────────────────────────────────┘
```

这些议题大致可以看出 Grafana Labs 关注点的重心：从"把指标存下来"转向"在超大规模下保持可控"，以及"把可观测性延伸到 AI 与网络这些新领域"。

> 💡 **译注**：Prometheus 与 OTel 的"哲学差异"主要在于数据模型与生命周期的定位：Prometheus 以拉取（pull）+ 周期性 scrape 为核心，指标天然是"聚合后的时间序列"；OTel 以推送（push）+ 事件为中心，指标只是三种信号之一，且强调 resource 属性描述来源。互操作的主要摩擦点集中在：指标命名与单位约定、直方图表示（classic vs exponential）、resource attribute 与 target label 的映射，以及 Remote Write 与 OTLP 的语义对齐。

---

## 总结

**关键结论**

- 去年 Prometheus 发布了 3.0 版本，其中包含若干新特性与增强，以及焕新的 UI/UX
- Grafana Labs 是今年 KubeCon Europe 的骄傲的银牌赞助商，包括 Observability Day 2025
- 如果你打算参加，欢迎到 KubeCon 赞助商解决方案展区的 S462 展台，和团队见面并领些周边（毕竟谁不想来张新的 Grot 贴纸呢？

**行文脉络**

- Grafana Labs 参与的 KubeCon 场次

*（本段由正文结构与核心要点自动整理。）*
