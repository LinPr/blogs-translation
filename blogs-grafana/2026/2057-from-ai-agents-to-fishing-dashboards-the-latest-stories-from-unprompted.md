# 从 AI agent 到钓鱼仪表盘：Unprompted（Grafana Labs 工程博客）上的最新故事

> 原文标题：From AI agents to fishing dashboards: The latest stories from Unprompted, the Grafana Labs engineering blog
> 原文链接：https://grafana.com/blog/from-ai-agents-to-fishing-dashboards-the-latest-stories-from-unprompted
> 发布日期：2026-11-20

---

## 核心要点

- Unprompted 是 Grafana Labs 今年早些时候在 Medium 上开的工程博客，专门给自家工程师和更广泛的 OSS 社区一个展示作品的窗口。
- 本轮精选 9 篇，分三组：内部工程幕后 3 篇、可观测性教程 3 篇、创意玩法 3 篇。
- 最有说服力的一组数字：Grafana Assistant 的 dashboarding 模式靠生产遥测 + 离线评测 + Agent Observability，把错误率降了 73%、p95 延迟降了 50%、成本降了 18%。
- 工程侧的两条主线是「拆」与「管」：把数据源插件从 Grafana 单体里解耦出来独立发版，用 Git Sync + Terraform 把 Grafana Play 的数百个仪表盘当代码管。
- 教程侧覆盖三类常见坑：混合 Kubernetes 工作负载下的 SLO 仪表盘、Apache APISIX 网关日志进 Loki、用 OpenTelemetry traces 排查 CI/CD 流水线。
- 创意侧则是三个「非常规」用例：钓鱼出行的潮汐/风力/水温看板、《The Traitors》投票追踪、给分布式团队用的天气看板。

## 导读

这篇文章是一份导读式合集：Grafana Labs 把 Unprompted（他们在 Medium 上的工程博客）近期值得一看的内容做了分组盘点，每条都给出摘要和原文链接。它回答的问题不是「Grafana 有什么新功能」，而是「Grafana 内部和社区正在拿它做什么、踩过什么坑」。对读者来说，价值在于用五分钟建立一张地图：想学 agent 成本优化、想拆单体、想写 SLO 看板、或者只想找点乐子，都能直接跳到对应那篇。

---

最好的技术洞见，往往来自「我做了什么、我从中学到了什么」的分享。

这正是 [Unprompted](https://medium.com/grafana-labs) 背后的核心理念之一。这个博客我们今年早些时候在 Medium 上开办，目的是给 Grafana Labs 的工程师以及更广泛的 OSS 社区一块展示自己工作的空间。从幕后工程故事、技术深潜，到 Grafana 的创意用法（比如——有人要钓鱼看板吗？），这里是一个交换想法、彼此学习的地方。

为了让你大致感受一下能看到什么，我们挑选了近期几篇值得一读的文章，内容从 Grafana 的架构一直覆盖到监控你最爱的那档真人秀。

[在 Medium 上关注 Unprompted](https://medium.com/grafana-labs)

## Grafana Labs 幕后

![使用 Grafana Assistant 的 dashboarding 模式构建的仪表盘截图](https://a-us.storyblok.com/f/1022730/1400x854/4cca4320ce/unprompted-roundup_assistant-dashboarding-mode.png)

这一组文章探讨了团队在 Grafana Labs 解决过的一些技术难题，包括塑造这些工作的决策、权衡与教训。

### [我们如何改进 Grafana Assistant 的 dashboarding 模式](https://medium.com/grafana-labs/our-journey-to-improve-grafana-assistant-dashboarding-mode-66571dde23a1)

要让一个 AI agent 更快、更可靠、更便宜，光调 prompt 是远远不够的。高级软件工程师 Dominik Broj 讲述了团队如何用生产遥测、离线评测和 [Agent Observability](https://grafana.com/docs/grafana-cloud/observe-and-act/agent-observability/?pg=from-ai-agents-to-fishing-dashboards-the-latest-stories-from-unprompted&plcmt=in-text) 来改进 [Grafana Assistant](https://grafana.com/docs/grafana-cloud/platform/grafana-assistant/?pg=from-ai-agents-to-fishing-dashboards-the-latest-stories-from-unprompted&plcmt=in-text) 的 dashboarding 模式，最终把错误率降低 73%、p95 延迟降低 50%、成本降低 18%。

> 💡 **译注**：这里值得注意的不是那三个百分比，而是优化手段的顺序——先有生产遥测看清 agent 到底在哪一步失败，再有离线评测把「改一版 prompt」变成可复现的对照实验，最后才谈成本。只盯 prompt 的团队通常无法解释指标为什么动了，也就无法在下一轮改动中复用经验。

### [我们为什么、以及如何把数据源从 Grafana 单体中拆出来](https://medium.com/grafana-labs/how-and-why-were-bringing-data-sources-out-of-the-grafana-monolith-775f58eaebc3)

Grafana 的数据源在历史上与 Grafana 单体紧密绑定。为了能独立于 Grafana 核心的发版周期去开发、维护和发布数据源插件，团队一直在推进把它们从单体里解耦出来。但这具体意味着什么？高级工程经理 Kate Vredenburgh 完整梳理了这件事，包括迁移既有代码的挑战，以及团队如何借助 AI agent 推进这项工作。

> 💡 **译注**：数据源插件被绑在单体里时，一个插件的小修也得等 Grafana 的主版本窗口，而且插件作者要跟着核心仓库一起跑测试。解耦的代价是一次性的迁移成本（接口、生命周期、依赖注入都要重划边界），换来的则是插件自己的发布节奏——对第三方数据源尤其关键。

### [我们如何用 Git Sync 和 Terraform 大规模供给 Grafana Play 仪表盘](https://medium.com/grafana-labs/how-we-provision-grafana-play-dashboards-at-scale-with-git-sync-and-terraform-0916f624645b)

[Grafana Play](https://play.grafana.org/) 是我们的公开沙箱，你可以在里面探索数百个 Grafana 仪表盘和几十个数据源。它是了解和学习 Grafana 的好地方，但要让这些仪表盘在开发和生产环境之间保持一致，工作量不小。高级开发者关系工程师 Marie Cruz 分享了团队如何使用 [Git Sync](https://grafana.com/docs/grafana/latest/as-code/git-sync/?pg=from-ai-agents-to-fishing-dashboards-the-latest-stories-from-unprompted&plcmt=in-text)（毕竟谁不喜欢吃自己的狗粮呢？）和 [Terraform](https://developer.hashicorp.com/terraform) 把仪表盘当代码来管理，并精简部署流程。

## 可观测性教程与操作指南

![展示可用性、可达性、平均延迟、SSL 到期时间和频率的 SLO 仪表盘截图](https://a-us.storyblok.com/f/1022730/1400x793/22af3589aa/unprompted-roundup_slo-dashboard.png)

从排查 CI/CD 流水线，到监控 Kubernetes 工作负载、分析 API 网关日志，这些技术教程针对常见的可观测性难题给出了可操作的指引。

### [如何在 Grafana 中为混合 Kubernetes 工作负载构建工作负载感知的 SLO 仪表盘](https://medium.com/grafana-labs/how-to-build-workload-aware-slo-dashboards-in-grafana-for-mixed-kubernetes-workloads-0ad53853b4fe)

一个 Kubernetes 仪表盘整体看起来可能很健康，即使其中某些工作负载已经出现性能问题。在这篇文章里，社区成员、SRE Sai Joshitha Kathari 展示了如何构建能区分不同工作负载类型的 Grafana 仪表盘，用 Prometheus 指标、SLO、错误预算燃烧率（error-budget burn rate）和告警，得到更贴近真实可靠性的视图。

### [从网关日志到可行动的洞见：Apache APISIX + Loki + Grafana](https://medium.com/grafana-labs/from-gateway-logs-to-actionable-insights-with-apache-apisix-loki-and-grafana-b22f3efb1fd7)

API 网关日志里包含关于流量、错误和延迟的宝贵信息，但要让这些数据变得可读并不总是容易的事。在这篇教程中，社区成员、[Apache APISIX](https://apisix.apache.org/) 技术贡献者 Yilia Lin 讲解了如何把 APISIX 的结构化日志发送到 [Loki](https://grafana.com/oss/loki/?pg=from-ai-agents-to-fishing-dashboards-the-latest-stories-from-unprompted&plcmt=in-text)，再用 [LogQL](https://grafana.com/docs/loki/latest/query/?pg=from-ai-agents-to-fishing-dashboards-the-latest-stories-from-unprompted&plcmt=in-text) 和 Grafana 仪表盘定位失败的 route、排查延迟，并在事故期间更好地理解 API 的行为。

### [用 OpenTelemetry traces 和 Grafana Cloud 排查 CI/CD 流水线（以及更多）](https://medium.com/grafana-labs/troubleshooting-ci-cd-pipelines-and-more-with-opentelemetry-traces-and-grafana-cloud-9c097d3fce22)

当一条 CI/CD 流水线变慢时，要弄清是哪几个步骤拖了后腿，往往得从各个日志里拼凑时间戳。好在有更好的办法。Grafana Labs 高级解决方案工程师 Matt Simonsen 讲解了如何用 [OpenTelemetry](https://opentelemetry.io/) 给 [GitHub Actions](https://github.com/features/actions) workflow 打点，并配合 Grafana Cloud 里的 [Traces Drilldown](https://grafana.com/docs/grafana/latest/visualizations/simplified-exploration/traces/?pg=from-ai-agents-to-fishing-dashboards-the-latest-stories-from-unprompted&plcmt=in-text)，让流水线排查变轻松。

## Grafana 的创意与趣味用法

![展示气压、风速、降雨概率等指标的仪表盘截图](https://a-us.storyblok.com/f/1022730/1999x883/847c93a83c/unprompted-roundup_fishing-dashboard.png)

Grafana 最有趣的用例，往往也最出人意料。不管你是在计划下一次钓鱼出行，还是想更密切地关注你最喜欢的电视剧，这些文章都能启发一些好玩又有创意的 Grafana 用法。

### [带着 Grafana Cloud 去钓鱼：一个仪表盘如何帮你多钓几条鱼](https://medium.com/grafana-labs/gone-fishin-with-grafana-cloud-how-a-dashboard-helps-me-catch-more-fish-09e437acf970)

有没有想过把一次钓鱼出行的所有条件集中在一个地方查看？Grafana Labs 高级 IT 运维工程师 Thomas Mack 就做了这件事：他用一个 Grafana Cloud 仪表盘可视化潮汐、风力、水温和海洋预报，帮你判断什么时候最适合出海。

### [用 Grafana 的 SQL expressions 追踪《The Traitors》](https://medium.com/grafana-labs/tracking-the-traitors-tv-show-with-sql-expressions-in-grafana-33b8bd6fe84e)

一档真人秀竞赛节目能教你什么关于 SQL expressions 的知识？大概比你想的多。Grafana Labs 高级开发者关系工程师 Simon Prickett 把对《The Traitors》的热情变成了一次 [Grafana SQL expressions](https://grafana.com/docs/grafana/latest/visualizations/panels-visualizations/query-transform-data/sql-expressions/?pg=from-ai-agents-to-fishing-dashboards-the-latest-stories-from-unprompted&plcmt=in-text) 的动手之旅，把 Google Sheets 和其他来源的数据组合起来，可视化节目的投票模式、淘汰情况等等。

### [从闲聊到共同话题：为分布式团队构建一个天气仪表盘](https://medium.com/grafana-labs/from-small-talk-to-shared-stories-building-a-weather-dashboard-for-distributed-teams-d7f44df8ef45)

对分布式团队来说，哪怕只是聊聊天气这种小事，也可以是一种建立连接的方式。这篇文章由 Grafana Labs 高级工程经理 Yaëlle Chaudy 撰写，探讨 Grafana Cloud 里的一个仪表盘如何把日常天气数据变成共享体验，让世界各地的同事在日常同步会上多了一个开启话题的新方式。

## 在 Unprompted 上发现更多故事

这些只是我们在 Unprompted 上分享的一部分内容。无论你对幕后工程故事感兴趣，还是单纯好奇社区里的其他人在构建什么，都有很多可以继续探索。

**[在 Medium 上关注 Unprompted](https://medium.com/grafana-labs)**，获取更多技术深潜、工程经验和来自 Grafana 社区的故事。

*你也有一个有趣的 Grafana 项目或技术故事？我们一直在寻找社区贡献者，欢迎* *[联系我们](https://grafana.qualtrics.com/jfe/form/SV_4OQ9dzUAbSHfrAG)**。*

---

## 总结

- **这是一份「地图」，不是一篇「公告」**：9 篇原文各自独立，本文只给摘要和链接，真正的技术细节要点进去看。把它当索引读，别当结论读。
- **成本优化有可复制的套路**：生产遥测定位失败点 → 离线评测量化改动 → 再压成本。73% / 50% / 18% 三个数字背后是这套流程，而不是更聪明的 prompt。
- **平台工程的两条老问题在这里都有样本**：插件从单体解耦换来独立发版节奏，代价是一次性迁移；仪表盘规模化靠 Git Sync + Terraform 变成 as-code，代价是先有纪律。
- **教程侧的共同前提被省略了**：SLO 看板、APISIX 日志进 Loki、CI/CD 打 trace，效果都依赖「标签/属性设计得当」。原文假设你已经按工作负载、route、step 打好了标签，实际落地时这才是主要工作量。
- **创意用例不是玩具**：钓鱼看板和天气看板用的都是同一套数据源接入 + 转换 + 面板能力，只是数据源换成了潮汐和气象 API；拿来给团队做 Grafana 入门练习反而比虚构的 demo 数据更有效。
- 一句话：想判断 Grafana 能干什么，看这三组文章比看功能列表更快。
