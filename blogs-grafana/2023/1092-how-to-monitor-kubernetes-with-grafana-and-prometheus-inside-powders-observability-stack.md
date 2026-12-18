# 如何用 Grafana 与 Prometheus 监控 Kubernetes：Powder 的可观测性栈拆解

> 原文标题：How to monitor Kubernetes with Grafana and Prometheus: Inside Powder’s observability stack
> 原文链接：https://grafana.com/blog/how-to-monitor-kubernetes-with-grafana-and-prometheus-inside-powders-observability-stack/
> 发布日期：2023-01-07

---

## 核心要点

- Powder 跑在 **Amazon EKS** 上，用 `kube-prometheus-stack` 部署 Prometheus、Prometheus Operator、Grafana 与 Alertmanager，日志走 Promtail → Grafana Loki → Amazon S3。
- 多集群不部署多套 Grafana：**单一 federated Grafana 实例**通过 AWS VPC peering 查询所有集群，每个集群挂两个数据源（Prometheus 指标 + Loki 日志）。
- 作者自研的 `dotdc/grafana-dashboards-kubernetes` 通过一篇博客文章获得了社区关注，之后的改进几乎都由外部贡献者推动：ArgoCD 部署、nodes 与 pods dashboard 间的 data link、明暗主题修复。
- 核心体验改进是**容器资源 sizing**：在 pods dashboard 上直接用 requests / limits 的对比来定规格，而不是凭感觉填。
- 迁移方向是从 OpenTracing 换到 **OpenTelemetry**、从 Jaeger 换到 **Grafana Tempo**，目标是走完整个 Grafana LGTM Stack。

## 导读

这是一篇带着明确「栈长什么样」的作者自述：一个人维护的 Kubernetes dashboard 项目，怎么在一个跑 EKS 的游戏平台里变成日常工具，又怎么被社区接手演进。价值不在于「又一个监控教程」，而在于它把三件事说清楚了——多集群场景下为什么用单个 Grafana 而不是每个集群一套；为什么 dashboard 的好坏最终要落到「能不能拿 requests/limits 做容量决策」；以及一个开源项目从无人问津到有人贡献，中间差的是什么。读完你能对照检查自己的 Kubernetes 监控是不是也停在「装完 kube-prometheus-stack 就完事」的阶段。

---

*David Calvert 是一位在法国南部远程工作的 site reliability engineer。他目前专注于云基础设施的可观测性、可靠性与安全方面。你可以在 GitHub 上找到他 [dotdc](https://github.com/dotdc)，在 Twitter 上找到 [@0xDC\_](https://twitter.com/0xDC_)。*

过去三年里，我为两家不同的公司搭建并运营过 Kubernetes 集群——第一家是本地部署（on-premises），第二家是公有云平台，也就是我目前在 Powder 的工作。为了完成这项工作、也为了让日常运维更省事，我开始做一套用于 Kubernetes 监控的 Grafana dashboard，把我在这类系统上学到的东西都嵌了进去。

在这篇博客里，我会讲我们如何把 Grafana dashboard 作为一套开源 Kubernetes 监控方案的一部分来使用，帮助我按需跟踪和调整资源。

## 我们的 Kubernetes 监控用例

我在 [Powder](https://powder.gg/) 做 DevOps 工程师。Powder 是一个 AI 驱动的游戏平台，会自动保存你最喜欢游戏里的高光片段，并让你在游戏过程中赢取真实奖励。为了服务这个游戏片段平台，我们依赖 Amazon Elastic Kubernetes Service（EKS）等云服务来托管平台应用。

说到 Kubernetes 监控，Prometheus 长期以来的首选开源方案——它甚至是继 Kubernetes 之后第二个从 CNCF 毕业的项目。部署 Prometheus 时，我们选择了 [kube-prometheus-stack](https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack)，因为团队已经很熟悉这个 Helm Chart——它把 Prometheus、Prometheus Operator、Grafana、Alertmanager 以及大量内置默认配置打成了一个包。我们还用 [Promtail](https://grafana.com/docs/loki/latest/clients/promtail/?pg=how-to-monitor-kubernetes-with-grafana-and-prometheus-inside-powders-observability-stack&plcmt=in-text) 和 Grafana Loki 收集全部基础设施与应用日志，然后存到 Amazon S3。

我们管理着好几个 Kubernetes 集群，但为了方便，我们只用**一个 federated Grafana 实例**，通过 AWS 的 VPC peering 查询所有集群。Grafana 让我们很容易把全部指标汇集到一处并做可视化。每个集群我们配两个 Grafana 数据源——一个用于 Prometheus 指标，一个用于 [Grafana Loki](https://grafana.com/oss/loki/?pg=how-to-monitor-kubernetes-with-grafana-and-prometheus-inside-powders-observability-stack&plcmt=in-text) 的日志。我们的技术小队用这个 Grafana 实例来开发、测试和运维技术栈，其中包括一部分依赖 Amazon CloudWatch 指标的云基础设施，但我们的主要组件仍然是跑在 Kubernetes 上的应用。

因为 Kubernetes 位居我们基础设施的核心，我装上了 [dotdc/grafana-dashboards-kubernetes](https://github.com/dotdc/grafana-dashboards-kubernetes) 里的 dashboard——那是我自己的开源项目，我熟悉它，也知道它会给 kube-prometheus-stack 已有的 Grafana dashboard 做一个很好的补充。

下图是这套架构里各部分的连接关系：

![Powder 的监控拓扑：多个 EKS 集群各自跑 Prometheus 与 Loki，只保留一个 federated Grafana 通过 VPC peering 统一查询，日志最终落到 S3。](/images/posts/grafana/1092-how-to-monitor-kubernetes-with-grafana-and-prometheus-inside-powders-observability-stack/01-federated-grafana.svg)

> 💡 **译注**：这里「federated Grafana」不是指 Grafana 有个叫 federation 的功能，而是指**把远端的多个 Prometheus 数据源挂到同一个 Grafana 实例上**。Prometheus 自己的联邦（federation）是另一个东西：让一个 Prometheus 从另一个 Prometheus 的 `/federate` 端点抓取聚合后的序列，适合做层级汇总。两种做法各有取舍——多数据源意味着每个查询只打到目标集群、没有额外的一份聚合副本，但跨集群的联合查询（比如「所有集群的 pod 总数」）要在 Grafana 侧用 `merge` 或多次查询拼；Prometheus 联邦则能在中心侧做单次查询，代价是多一层抓取和存储。Powder 选前者，是因为它要的是「按集群切换视角」，而不是全局聚合。

我们的团队开始用这些 dashboard，并根据他们的反馈，把那些对所有用户都有益的改动回馈到项目里。同一时期，我也在业余时间实现一些我认为对项目有用的功能和想法。例如，我和项目贡献者 [Richard Durso](https://twitter.com/richdurso) 一起实现了他的想法，在「pods」dashboard 上利用 Kubernetes 的 requests 与 limits 让容器和 pod 的规格配置更容易（见[这个 issue](https://github.com/dotdc/grafana-dashboards-kubernetes/issues/21)）。我也受 Grafana 的网络研讨会「[Grafana dashboard 设计入门](https://grafana.com/go/webinar/guide-to-dashboard-design/?pg=how-to-monitor-kubernetes-with-grafana-and-prometheus-inside-powders-observability-stack&plcmt=in-text)」这类线上资源启发，推荐每个做 Grafana dashboard 的人都去看看。

## 让开源社区参与进来

尽管在 [dotdc/grafana-dashboards-kubernetes](https://github.com/dotdc/grafana-dashboards-kubernetes) 上投入了不少工作，但它一开始并没有获得多少关注，部分原因是我没怎么推广它。于是去年六月，我决定写一篇文章，题为「[一套现代化的 Kubernetes Grafana dashboard](https://0xdc.me/blog/a-set-of-modern-grafana-dashboards-for-kubernetes/)」。我想把自己的工作和社区分享，而这篇博客让项目获得了多得多的关注。世界各地的人开始使用这些 dashboard，其中一些人还带着修复和改进回到项目里。

这里是原始文章发布以来的改动清单：

- 更新了 global view，展示真实的、requests 与 limits 的资源用量
- pods 视图被重新设计，让容器资源规格配置（requests、limits）更容易
- 在已有安装方式之外，dashboard 现在可以作为 ArgoCD application 部署
- nodes dashboard 与 pods dashboard 之间的 data link
- 修复了使用 Grafana light theme 时的显示错误
- 其他各种修复和改进

这些都归功于项目贡献者：[reefland](https://github.com/reefland)、[mashun4ek](https://github.com/mashun4ek)、[kongfei605](https://github.com/kongfei605)、[vladimir-babichev](https://github.com/vladimir-babichev)、[SuperQ](https://github.com/SuperQ)、[miracle2k](https://github.com/miracle2k)、[k1rk](https://github.com/k1rk)、[William-LP](https://github.com/William-LP)、[clementnuss](https://github.com/clementnuss)、[germetist](https://github.com/germetist) 以及 [geekofalltrades](https://github.com/geekofalltrades)。

## 走向 Grafana LGTM Stack

用 Grafana 已经成了我们的日常习惯。它让我们得以理解和精细调优应用与基础设施。Grafana 周边的社区很大，在 Slack 和 GitHub 上也非常活跃，需要帮助时很有用。

再往前一步，我们正在从 OpenTracing 迁移到 OpenTelemetry，同时从 Jaeger 切换到 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=how-to-monitor-kubernetes-with-grafana-and-prometheus-inside-powders-observability-stack&plcmt=body-txt)。这将让我们再向前迈一步，走向完整使用 Grafana LGTM Stack，并确保可观测性的三大支柱良好地集成在一起。

PS：感谢 Grafana 的 Customer and Community Marketing 团队给我这个机会，在 Grafana 博客上分享这个故事。

*如果你有兴趣监控自己的 Kubernetes 集群，又不想全部自己动手，我们提供 [Grafana Cloud 中的 Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)——这是适配所有 Kubernetes 使用水平的完整方案，开箱即可访问 Kubernetes 基础设施的 metrics、logs 与 Kubernetes events，并自带预构建 dashboard 和告警。Kubernetes Monitoring 对所有 [Grafana Cloud](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 用户开放，包括我们慷慨的免费套餐用户。如果你还没有 Grafana Cloud 账号，可以[今天就注册一个免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **拓扑选型**：多集群 + 单个 federated Grafana（VPC peering 直连各集群的 Prometheus / Loki 数据源），比每个集群配一套 Grafana 省事得多，代价是跨集群聚合查询要在 Grafana 侧拼。
- **日志链路要算存储账**：Promtail 采集 → Loki 索引 → Amazon S3 落盘，这是 Loki「只索引标签、不索引正文」的直接收益——日志体积大但索引成本可控。
- **dashboard 的价值在容量决策**：真正推动团队用的是 pods 视图里 requests / limits 与真实用量的对比，而不是好看的总览图。凭感觉填 requests 是 Kubernetes 集群里最常见的资源浪费来源。
- **开源项目的转折点往往是一次解释**：项目此前无人问津，一篇讲清楚「这套 dashboard 解决什么问题」的文章带来了用户，用户又带来了贡献者（ArgoCD 部署、data link、主题修复全部来自外部）。
- **演进方向是 LGTM**：OpenTracing → OpenTelemetry、Jaeger → Tempo，把 metrics / logs / traces 收进同一套栈，让三支柱能互相跳转。
