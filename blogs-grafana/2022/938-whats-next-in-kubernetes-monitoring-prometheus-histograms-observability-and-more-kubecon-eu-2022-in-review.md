# Kubernetes 监控、Prometheus 直方图、可观测性的下一步：KubeCon EU 2022 回顾

> 原文标题：What’s next in Kubernetes monitoring, Prometheus histograms, observability, and more: KubeCon EU 2022 in review
> 原文链接：https://grafana.com/blog/whats-next-in-kubernetes-monitoring-prometheus-histograms-observability-and-more-kubecon-eu-2022-in-review/
> 发布日期：2022-06-04

---

## 核心要点

- `kubectl alpha events` 在 Kubernetes 1.23 作为 alpha 特性引入，解决的是通用 `kubectl get` 无法修复的一类问题。
- Prometheus 稀疏高分辨率直方图已经能跑通完整链路：插桩 → 摄取 → 存储 → 查询 → 图形化，可做到精确分位数估计和高分辨率热图。
- 不同分辨率、跨时间、跨 target 的直方图依然可以聚合，这是稀疏直方图相对固定桶设计的核心优势。
- Grafana Labs 已把产品部署在 AWS、Azure、DigitalOcean、GCP、Linode 五个云、30 多个区域，包含云间网络互联。
- CNCF TAG Observability 正在补齐监控与可观测性领域的支撑材料与最佳实践，并明确需要多样化的技能与背景。
- Grafana Labs 把 Alertmanager 的扩展性改进从 Cortex 带到 Grafana 内部，计划再回流到上游 Prometheus Alertmanager，形成闭环。

## 导读

2022 年 5 月，Grafana Labs 团队去了西班牙瓦伦西亚参加 KubeCon + CloudNativeCon EU 2022，一共讲了六场。这篇是会后汇总，每场一段摘要加视频链接，主题从 `kubectl` 的新子命令一直排到跨云部署的经验。信息密度不高但方向感很强：Kubernetes 的运维接口在细化、Prometheus 的直方图在换代、可观测性正在从各家自建变成 CNCF 层面的标准化工作。想快速判断 2022 年下半年云原生可观测性的几个主要动向，看这一篇就够了。

---

今年 5 月，Grafana Labs 的一支团队奔赴西班牙瓦伦西亚，在 [KubeCon + CloudNativeCon EU 2022](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 上分享了他们对云原生生态最新动向的观察。

除了用 `kubectl alpha events` 和多云部署来探讨 [Kubernetes 监控](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)的未来，Grafana 的同事们还概述了 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 生态的现状，并特别关注了[稀疏高分辨率直方图](https://grafana.com/blog/2021/11/03/how-sparse-histograms-can-improve-efficiency-precision-and-mergeability-in-prometheus-tsdb/?pg=blog&plcmt=body-txt)将如何改变游戏规则。此外还有一场关于可观测性未来、以及你如何参与塑造它的讨论。

现在，你可以回看 Grafana Labs 专家们在 KubeCon EU 2022 上的全部演讲。

> 💡 **译注**：为什么一份「会议回顾」值得单独写一篇？因为 KubeCon 的议程本身就是生态的风向标：哪个项目在扩接口（`kubectl` 加子命令）、哪个数据结构在被重做（直方图）、哪个领域刚从「各家自建」走向「基金会标准化」（TAG Observability），基本能反映未来 12–18 个月的工作重心。把六场讲题串起来看，比逐场看录像更容易看出趋势。

## [The soul of a new command: Adding 'Events' to kubectl](https://www.youtube.com/watch?v=YI1ZuN-OHNw)

`kubectl alpha events` 命令作为 alpha 特性在 Kubernetes 1.23 中引入，它解决了通用 `kubectl get` 命令里无法修复的一些问题。Grafana Labs 的杰出工程师 Bryan Boreham 讲述了 `kubectl events` 的需求是怎么产生的，以及他如何参与到开发中。这场分享还聚焦于 Kubernetes 增强提案（KEP）的生命周期、一个 kubectl 命令是如何组织的，并展望了 `kubectl [alpha] events` 可能的未来。

## [Prometheus intro and deep dive](https://www.youtube.com/watch?v=eM3RXdK1yys)

Grafana Labs 工程师 Björn "Beorn" Rabenstein 与 Prometheus 项目的其他维护者一起，先介绍了 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)，随后深入讲解了近期已发布或正在路上的新特性。你会了解到使用 Prometheus 的诸多机会——也许还会被说动，自己动手给项目做点贡献。

## [Alerting in the Prometheus ecosystem: The past, present and future](https://www.youtube.com/watch?v=9AX8u-bt4J8)

Prometheus 最重要的功能之一是能基于指标做告警。Prometheus Alertmanager 是云原生可观测性的关键组件，在这场分享中，Grafana Labs 软件工程师 Josue [(Josh) Abreu](https://kccnceu2022.sched.com/#) 讲了大致的经过：大约一年前，他开始着手改进 Cortex Alertmanager 组件的扩展性；后来他决定把 Alertmanager 纳入 Grafana，以继续推动开源协作。至于未来，他的计划是把这段旅程中学到的所有好东西带回 Prometheus Alertmanager，从而走完一个完整的圆。

## [Prometheus sparse high-resolution histograms in action](https://www.youtube.com/watch?v=T2GvcYNth9U)

稀疏高分辨率直方图将彻底改变 Prometheus 处理[直方图](https://grafana.com/blog/2020/06/23/how-to-visualize-prometheus-histograms-in-grafana/?pg=blog&plcmt=body-txt)的方式。你第一次能看到一套完整可用的装置：从插桩，到摄取、存储、查询，一直到图形化呈现。Grafana Labs 高级软件工程师 Ganesh Vernekar 演示了这类直方图令人惊叹的可能性，包括精确的分位数估计和高分辨率热图，并且可以按需聚合与分区——即便参与其中的直方图在时间维度或不同 target 之间拥有不同的分辨率。

## [What is the CNCF TAG Observability and how you can join our effort!](https://www.youtube.com/watch?v=50s0XrD-ZEQ)

技术咨询组（TAG，前身是 SIG）由 CNCF 设立，用于在特定领域内为各项目提供技术指导与专业支持。云原生生态中需求旺盛、创新活跃的领域之一就是可观测性。这场分享中，Grafana Labs 社区总监、CNCF 可观测性技术咨询组主席 Richard "RichiH" Hartmann 与其他 TAG Observability 成员一起，说明了他们负责什么、你可以怎么参与、去哪里找他们。团队还分享了目前已完成的工作，以及你可以如何加入进来改善我们身边的可观测性生态——包括他们正在寻找多样化的技能与背景，以便为终端用户和贡献者提供更多关于监控与可观测性的支撑材料和最佳实践。

## [Kubernetes everywhere: Lessons learned from running multi-cloud](https://www.youtube.com/watch?v=ZY5h8Atc14A)

很多公司有兴趣把产品部署到多家云厂商上，但真正做到的很少。虽然避免厂商锁定、在厂商故障期间保持更高可用性这些好处很吸引人，但有几个因素必须仔细考量。Grafana Labs 已成功把产品部署到 AWS、Azure、DigitalOcean、GCP 和 Linode 五个平台上、覆盖 30 多个区域，其中还包括云间网络连接。Grafana Labs 站点可靠性工程师 Niko Smeds 探讨了这些厂商之间在网络和管理型 Kubernetes 服务上一些大而微妙的差异。他讲了我们把基础设施扩展到多个环境时采取的办法、遇到的挑战，以及最终哪些做法奏效了。

想进一步了解如何在 Grafana Cloud 中开始使用 Kubernetes 监控，请访问我们的 [Kubernetes 监控解决方案页面](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)。

*想看到更多来自 Grafana Labs 专家和社区成员的精彩分享，欢迎参加 6 月 13–17 日的 [GrafanaCONline 2022](https://grafana.com/blog/2022/04/20/grafanaconline-2022-first-look-at-this-years-lineup/?pg=whats-next-in-kubernetes-monitoring-prometheus-histograms-observability-and-more-kubecon-eu-2022-in-review&plcmt=in-text)。[现在就免费注册](https://grafana.com/about/events/grafanacon/2022/?pg=whats-next-in-kubernetes-monitoring-prometheus-histograms-observability-and-more-kubecon-eu-2022-in-review&plcmt=in-text)！*

## 总结

- **Kubernetes 的运维接口在细化。** `kubectl alpha events` 说明 `get` 已经承载不了事件查询这类专门需求，官方选择用独立子命令而不是继续往 `get` 里塞参数。
- **直方图是 Prometheus 这一轮变化的核心。** 稀疏高分辨率直方图解决的是「精度」和「可合并性」这对老矛盾：不再需要预先猜桶边界，不同分辨率的样本仍可聚合。
- **可观测性正在从产品问题变成标准问题。** TAG Observability 的存在意味着跨项目的语义、最佳实践和支撑材料开始由基金会层面推动，这对终端用户是好事。
- **跨云是工程细节的堆叠，不是架构图上的一个箭头。** 五个云、30 多个区域、含云间互联——真正的成本在网络差异和管理型 Kubernetes 服务的行为差异上。
- **开源改进是双向流动的。** Alertmanager 的扩展性改进从 Cortex 进 Grafana、再回到上游 Prometheus，这个往返过程本身就是开源协作的常态。

一句话概括：这六场分享合起来指向同一件事——云原生可观测性正在从「能采能看」过渡到「采得准、合得动、说得清」。
