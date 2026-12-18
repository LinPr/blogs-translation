# Lightbend 如何用 Grafana Cloud 监控一次平台即服务的发布

> 原文标题：How Lightbend uses Grafana Cloud to monitor a platform-as-a-service launch
> 原文链接：https://grafana.com/blog/how-lightbend-uses-grafana-cloud-to-monitor-a-platform-as-a-service-launch/
> 发布日期：2021-10-01

---

## 核心要点

- Lightbend 在 2021 年 6 月发布 Akka Serverless 公测版（同年 11 月 GA），用 Grafana Cloud 监控「不知道内部逻辑」的用户函数。
- 一套 Grafana 仪表盘在每次故障处理中为支持团队成员节省至少 20–30 分钟。
- 核心仪表盘有两类：运营总览（全部生产部署、容器与运行中组件）与合成监控（synthetic monitoring，Grafana Cloud 的关键能力）。
- Akka Serverless 的通用指标盘每天在公司内共享，覆盖 total / active projects、服务数、gRPC 请求、commands、趋势与告警。
- Kubernetes 仪表盘支持按集群名、区域、类型等维度筛选，用于统一观察各种资源消耗。
- 下一步计划接入 Loki（Grafana Cloud Logs），把指标与日志关联起来排障。

## 导读

这是一篇客户案例，但它的价值不在赞美，而在于点出了一个具体的技术难题：Akka Serverless 把「状态」和函数放得很近，函数所需的数据在需要时被投递给函数，平台方**并不知道这些函数在做什么、逻辑是什么**。要在这种黑盒之上保证 SLA/SLO，就只能从外部建立可观测性。文章给出了 Lightbend 用完 Grafana Cloud 之后的三条直接收益、两张主力仪表盘的具体内容，以及下一步为什么要引入日志。

---

当顶尖公司需要一个能够支撑其严苛、全球分布、云原生应用环境与流数据管道的平台时，他们会转向 [Akka](https://akka.io/) —— 运行在 Kubernetes 上的云原生应用中，Actor Model 最流行的实现。

Akka 背后的公司是 [Lightbend](https://www.lightbend.com/)，云原生应用与架构领域的领先者。2021 年 6 月，Lightbend 宣布 [Akka Serverless](https://www.lightbend.com/company/news/lightbend-launches-akka-serverless-a-new-class-of-cloud-native-development-platform-as-a-service) 进入公测（Open Beta，2021 年 11 月正式可用），这是一类新的云原生开发平台即服务。

借助 Akka Serverless，Lightbend 把「状态」与函数放在一起，意思是函数所需的数据会在需要时被送达该函数。「我们在运行这些函数时，并不了解它们做什么，也不了解它们的逻辑，」公司首席站点可靠性工程师（Lead Site Reliability Engineer）Fernando Costa 说。「可观测性让我们能从外部更好地理解它们。」

> 💡 **译注**：这段话是整篇案例的题眼。传统 PaaS 上，平台方多少知道应用在跑什么；而 Akka Serverless 这类「函数 + 托管状态」的平台，平台方只负责调度与投递数据，业务逻辑完全属于用户。于是「从外部理解」——也就是只依赖指标、日志、探针这些外部信号做诊断——不再是锦上添花，而是唯一可行的观测手段。这也解释了为什么下面两张主力仪表盘都是「横向汇总」而非「深入单实例」的视角：平台方只能看到聚合后的行为特征。

多亏了 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-lightbend-uses-grafana-cloud-to-monitor-a-platform-as-a-service-launch&plcmt=in-text)，Lightbend 无需每时每刻逐个盯住客户的所有函数，也能掌握它们的整体状况；能够以更快的响应速度满足 SLA 与 SLO；甚至在客户察觉之前就发现问题。

## 关键仪表盘

在某些情况下，只要出现一次问题，一张 Grafana 仪表盘就能为 Lightbend 支持团队的成员节省至少 20 到 30 分钟。他们常用的仪表盘包括一个运营盘（展示所有生产部署、所有容器以及所有正在运行的组件），以及一个[合成监控](https://grafana.com/grafana/plugins/grafana-synthetic-monitoring-app/?pg=how-lightbend-uses-grafana-cloud-to-monitor-a-platform-as-a-service-launch&plcmt=in-text)盘（合成监控是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-lightbend-uses-grafana-cloud-to-monitor-a-platform-as-a-service-launch&plcmt=in-text) 的一项关键能力）。

下面是该公司另外两张关键仪表盘：

### Akka Serverless 通用指标

Costa 最喜欢的仪表盘之一用于监控高层级指标。盘上的 panel 包括项目总数、活跃项目数、运行在 Akka Serverless 上的服务、gRPC 请求、commands、趋势以及告警。这些数据每天在公司范围内共享。「基本上就是过去 24 小时的所有数字，」他解释道。

### Kubernetes 仪表盘

这张盘帮助 Lightbend 自上而下完整地可视化其 Kubernetes 集群。可以一次性查看所有集群以获得整体视图，也可以按名称、区域、类型等过滤器选择特定集群。「它让我们能观察各类资源消耗，」Costa 说。

## 展望未来

Costa 希望未来 Lightbend 能开始使用 Loki（以及 [Grafana Cloud Logs](https://grafana.com/products/cloud/features/?pg=how-lightbend-uses-grafana-cloud-to-monitor-a-platform-as-a-service-launch&plcmt=in-text#cloud-logs)），这样他就能把指标与日志无缝关联起来。

在回顾自己在 Lightbend 依赖 Grafana 的方式时，他感叹技术演进在这些年里如何改变了监控与可观测性。「看到借助可观测性与自动化，我们能够管理成千上万台服务器和成千上万个应用，这真的很惊人。」

想进一步了解 Lightbend 基于 Grafana 的监控实践、并看到更多该公司的仪表盘，可以在[这里](https://grafana.com/success/lightbend/?pg=how-lightbend-uses-grafana-cloud-to-monitor-a-platform-as-a-service-launch&plcmt=in-text)查看完整案例。

*上手 Grafana、* *[Prometheus](https://grafana.com/oss/prometheus?pg=how-lightbend-uses-grafana-cloud-to-monitor-a-platform-as-a-service-launch&plcmt=in-text)**、* *[用于日志的 Loki](https://grafana.com/oss/loki/?pg=how-lightbend-uses-grafana-cloud-to-monitor-a-platform-as-a-service-launch&plcmt=in-text)** 和* *[用于追踪的 Tempo](https://grafana.com/oss/tempo/?pg=how-lightbend-uses-grafana-cloud-to-monitor-a-platform-as-a-service-launch&plcmt=in-text)* *最简单的方式就是 Grafana Cloud，我们* *[最近还新增了免费方案并升级了付费方案](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=how-lightbend-uses-grafana-cloud-to-monitor-a-platform-as-a-service-launch&plcmt=in-text)**。如果你还没有在用 Grafana Cloud，* *[现在就免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)* *，看看哪个方案适合你的使用场景。*

---

## 总结

- **平台方的观测对象是「聚合行为」而非「单实例」**：Akka Serverless 的函数逻辑属于客户，Lightbend 只能靠外部信号判断整体是否健康。
- **收益是时间而非功能**：20–30 分钟的单次节省，在支持团队反复处理问题的节奏下累积成可观的响应能力。
- **仪表盘按决策场景划分**：运营盘回答「现在有什么在跑」，合成监控盘回答「从用户视角看是否可达」，指标盘回答「业务量在怎么变」，K8s 盘回答「资源被谁吃掉」。
- **横向汇总 + 可选过滤是正确形态**：默认看全量集群，需要时再按名称、区域、类型下钻，避免维护几十张专属盘。
- **指标之后是日志**：Loki 被定位为下一步，因为「指标看到异常、日志解释原因」这条关联路径是排障效率的下一个台阶。
- 一句话：当你托管的是别人的逻辑，可观测性就是唯一的产品质量证据。
