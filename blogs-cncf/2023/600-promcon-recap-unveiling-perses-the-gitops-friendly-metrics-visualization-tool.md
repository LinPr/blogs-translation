# PromCon 回顾：初识 Perses，一个对 GitOps 友好的指标可视化工具

> 原文标题：PromCon recap: unveiling Perses, the GitOps-friendly metrics visualization tool
> 原文链接：https://www.cncf.io/blog/2023/11/11/promcon-recap-unveiling-perses-the-gitops-friendly-metrics-visualization-tool/
> 发布日期：2023-11-11
> 原文作者：Dotan Horovits

---

## 核心要点

- Perses 的直接起因是 Amadeus 内部的规模问题：**超过 5,000 个看板**，升级 Grafana 常因 schema 变化而打断看板。
- 核心主张是 **dashboard as code**：可视化与看板有一套独立于 UI 的数据模型，可以像应用代码一样存进 Git、走 GitOps。
- 部署形态是把看板做成 **Custom Resource（CR）**，与被监控应用同 namespace、同一时间 apply，这在 Grafana 上很难做到。
- 架构上一切皆插件（datasource / variable / query / panel），并能以 **NPM 包**粒度嵌入第三方 UI；Red Hat OpenShift 与 Chronosphere 已嵌入并成为贡献者。
- 项目已在 **Linux Foundation** 下，最终目标加入 **CNCF**，被视作 Grafana 从 Apache 2.0 改为 AGPLv3 之后的中立替代。
- 但它仍是个很年轻的项目，Kubernetes 原生模式、数据源自动发现、AuthN/AuthZ 都还在 roadmap 上，功能与成熟度远不及 Grafana。

## 导读

PromCon 之后最能引起讨论的项目之一是 Perses：它不是又一个看板 UI，而是想换掉「看板存在数据库里、只能靠鼠标改」这件事本身。作者与 Perses 创建者 Augustin Husson 的这场访谈，把项目的来龙去脉讲得比较完整——从 Amadeus 内部 5,000 个看板维护不过来的痛点，到 dashboard as code、CR 部署、插件化嵌入，再到 Linux Foundation 与 CNCF 的治理路径。读完后你应该能判断两件事：Perses 想解决的是哪种规模下的哪种痛，以及它现在还不能替代什么。文中对「为什么 Grafana 的数据模型不适合代码化管理」的表述，是理解整个项目定位的关键。

---

在 9 月最后一周 PromCon 热烈的氛围里，与会者享受了来自 Prometheus 宇宙的一大堆令人兴奋的[更新](https://logz.io/blog/promcon-prometheus-ecosystem-updates/)。活动的一大亮点是 Perses 项目的亮相。凭借 dashboard as code、GitOps 以及 [Kubernetes](https://logz.io/kubernetes-monitoring-and-observability-with-logz-io/) 原生这些创新做法，Perses 承诺给 [Prometheus](https://logz.io/learn/prometheus-metrics-guide/) 用户带来革命性的体验，在会上获得了大量关注。

在本期 OpenObservability Talks 中，我很荣幸与 Perses 项目的创建者 Augustin Husson 坐下来聊了聊。Augustin 同时也是 Prometheus 的 maintainer，以及 Amadeus 的首席工程师。在这次对话中，Augustin 对这个引人入胜的指标可视化工具做了很有见地的介绍，我将在本文中回顾。

更多更新，请查看 [PromCon 回顾](https://logz.io/blog/promcon-prometheus-ecosystem-updates/)与 [PrometheusDay 回顾](https://logz.io/blog/prometheus-roadmap-latest-updates/)这两篇文章。

## 指标可视化中的 dashboard as code 与 GitOps

在 Prometheus 与监控领域，有一个动向引起了社区注意：[Perses](https://github.com/perses/perses/)。这个创新项目源自 Amadeus 这家旅游科技巨头的一个内部项目，动机是解决重度使用开源 Grafana 的用户在大规模管理海量看板时遇到的共同难题。

Amadeus 内部在用的看板超过 5,000 个，跟踪它们是否还能正常工作成了令人望而生畏的任务。升级 Grafana 经常因为 schema 变化而打断看板。为了缓解这些问题，Perses 的想法诞生了。

Augustin 加入 Amadeus 时的任务，是基于 Prometheus 构建一套新的内部监控系统。Perses 并不止步于解决眼前的问题，而是想改造整个做法：以对 GitOps 友好的方式实现「*dashboard as code*」。只要各种可视化与看板有清晰的数据模型、并与 UI 解耦，用户就能把它们当作代码，与被监控的应用一起存放、一起评审，走 GitOps。

然而在 Grafana 上这极难做到。Augustin 说他们意识到 Grafana 的数据模型并不是为 dashboard as code 设计的，工程师们为此很挣扎：「基本上，有些开发者会去 UI 里改一个看板，就为了看看数据模型是怎么变化的。」

> [@nexucis](https://twitter.com/nexucis?ref_src=twsrc%5Etfw) 和 Antoine Thebaud 在 [#PromCon](https://twitter.com/hashtag/PromCon?src=hash&ref_src=twsrc%5Etfw) 上谈 Perses——一个新的 OSS 看板构建项目，走 GitOps 优先路线，目标是成为 [@CloudNativeFdn](https://twitter.com/CloudNativeFdn?ref_src=twsrc%5Etfw) 生态里 Grafana 的替代品。[pic.twitter.com/IjCtHora4y](https://t.co/IjCtHora4y)
>
> —— Julius Volz (@juliusvolz) [2023 年 9 月 28 日](https://twitter.com/juliusvolz/status/1707323047076589913?ref_src=twsrc%5Etfw)

dashboard-as-code 方式让看板的快速创建与修改成为可能，这在 on-call 事故这种高压场景下至关重要。此外，Perses 还希望提供对看板格式的完整静态校验，让用户可以在 CI/CD 流水线里用 Perses CLI 校验看板。

部署方面，对 Kubernetes 用户来说，最自然的方式是把它做成 Custom Resource（CR），与被监控应用一起、在同一时间、同一个 namespace 里部署。这个想法听起来很直观，但在 Grafana 上很难做到，而这正是 Perses 主张的路线。

> 💡 **译注**：为什么「存进 Git」这件事在 Grafana 上这么难？因为 Grafana 的看板是 UI 状态的直接序列化——面板布局、查询、变量互相耦合，字段含义随版本变动，没有一个稳定、可校验的 schema 供人和 CI 去读写。于是团队只能「在 UI 里改一下，看 JSON 哪里变了」，失败了也没有编译期报错。Perses 把数据模型从 UI 里抽出来单独定义，才让「CI 里静态校验 + CR 随应用一起 apply + 出问题 revert 一个 commit」这条链闭合。

## 插件化的、可粒度嵌入的 UI 组件

Perses 并不满足于只做一个独立工具，它还通过 NPM 包提供了嵌入能力。Perses 的架构支持插件，一个插件可以是 datasource、variable、query 或 panel（用 Grafana 里的对应概念类比）。这引发了很大兴趣，因为它让用户可以在自己的 UI 里嵌入单个图表与可视化，凸显了 Perses 的灵活性以及适配多种应用的适用性。

这种嵌入能力也意味着 Perses 可以无缝集成进更大的平台，比如 Red Hat OpenShift。Red Hat 与 Chronosphere 都看到了 Perses 的潜力，把它嵌入各自的平台，并与 Amadeus 一起成为项目的贡献者，这也说明了项目的通用性与适应性。Augustin 希望这些包能被用来改善 Prometheus UI 本身的数据展示，让 Prometheus 开箱就有更多可视化能力。

凭借粒度化的嵌入选项，Perses 为数据可视化与看板管理提供了新颖的做法。它的历程源自真实用户遇到的难题，也展示了社区驱动方案的力量。

## Linux Foundation 开源，目标直指 CNCF

Perses 战略的一个重要方面是走基金会开源路线。Perses 已经是 Linux Foundation 下的项目，这意味着它不属于 Amadeus 或任何其他贡献公司，而属于厂商中立的基金会，受其治理。更进一步，Perses 的最终目标是加入 [Cloud Native Computing Foundation](https://logz.io/blog/fireside-chat-with-cncf-cto-opentelemetry-more/)，与 Prometheus、Kubernetes 以及众多流行的云原生开源项目并列。

在 Grafana 去年把 license 从 Apache 2.0 换成限制更多的 copyleft 许可 AGPLv3、且未来还有什么变化尚未可知的背景下，基金会开源战略对社区尤为重要。社区对 Grafana 改 license 的担忧，催生了 CNCF 下的 [CoreDash Project](https://github.com/coredashio/community)，去寻找 Apache 2.0 的基金会开源替代。作为 CNCF Ambassador，我尤其高兴看到 Perses 目标加入 CNCF，补上 CNCF 可观测性栈里的这个缺口。

「我们已经加入了 CNCF 框架下的一个工作组，」Augustin 说，「我们已经用 Perses 开了头，任何愿意加入、愿意帮忙的人，我们都可以一起做，完全开放。我们希望把它交给 CNCF。」

## Perses 的未来

Perses 前景可期。Prometheus 的创建者 Julius Volz 称它是「一个新的 OSS 看板构建项目，走 GitOps 优先路线，目标是成为 Grafana 的 Cloud Native Computing Foundation 替代品」。但同样要记住，Perses 是一个非常年轻的项目，距离提供与流行 Grafana 相当的功能与成熟度还很远。项目的 roadmap 看起来不错，包括 Kubernetes 原生模式、数据源自动发现，以及 Authentication & Authorization 支持。Augustin 甚至提出了要超越指标、进入日志与追踪可视化的雄心。

项目在 Linux Foundation 之下，有三家公司积极贡献，既有最终用户也有厂商，这对一个年轻的开源项目来说也是良好的健康指标。来自 Prometheus 社区与 maintainer 的支持也很明显。接下来值得关注的是还有谁会加入，以及项目在达到 GA 时的采用情况。

想了解更多？看看 OpenObservability Talks 最新一期 *[PromCon Recap: Unveiling Perses and Prometheus Ecosystem Updates](https://www.youtube.com/watch?v=MzQZagfgIKk&ab_channel=OpenObservabilityTalks)*。

## 总结

- **定位不是「另一个看板 UI」，而是看板的代码化基础设施**：Perses 要解决的是多到无法人工维护的看板规模（Amadeus 的 5,000+），而不是单张图好不好看。
- **CR 部署是 GitOps 闭环的关键一环**：看板做成 Custom Resource，与被监控应用同 namespace、同一时间 apply，回滚就退化成 revert 一个 commit。
- **插件化 + NPM 嵌入决定了它的采用路径**：Red Hat OpenShift 与 Chronosphere 先把 Perses 嵌进各自平台，再以贡献者身份参与项目。
- **治理是卖点也是前提**：Apache 2.0、Linux Foundation、目标 CNCF——这些选择直接对位 Grafana 的 AGPLv3 改许可，对在意长期许可风险的团队是决策变量。
- **别把「愿景」当「现状」**：Kubernetes 原生模式、数据源自动发现、AuthN/AuthZ 都还没落地，GA 之前把它当生产看板系统用是不合适的。
- 一句话：Perses 值得跟踪的是它的数据模型与生态位，而不是它此刻能否替代 Grafana。
