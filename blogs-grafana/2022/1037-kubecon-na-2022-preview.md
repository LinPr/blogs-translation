# KubeCon + CloudNativeCon NA 2022 前瞻：Prometheus、OpenTelemetry、SLO 与更多

> 原文标题：KubeCon + CloudNativeCon NA 2022 preview: Prometheus, OpenTelemetry, SLOs, and more!
> 原文链接：https://grafana.com/blog/kubecon-na-2022-preview/
> 发布日期：2022-10-22

---

## 核心要点

- KubeCon + CloudNativeCon North America 2022 于 10 月 24 日（周一）在底特律开幕，为期五天，Grafana Labs 展位为 **S23**。
- 四场 Grafana 团队相关议程集中在周三至周五：Jaeger 与 OpenTelemetry 的迁移（周三 16:30 ET）、Prometheus 入门与深度问答（周四 15:25 ET）、基于 SLO 的 Kubernetes 集群组件可观测性（周五 11:55 ET）、用「SneakOps」让用户在无感知的情况下用上 GitOps（周五 14:55 ET）。
- Jaeger 已弃用原生客户端、转向由 OpenTelemetry 维护的客户端，Grafana Labs 首席软件工程师 Joe Elliott 与 Logz.io CTO Jonah Kowall 会讲清这对用户的影响以及可扩展 trace pipeline 的搭建方式。
- Prometheus 专场由两位 Prometheus 团队成员 Ganesh Vernekar 与 Richard “RichiH” Hartmann 主讲，既有面向新手的入门内容，也有当前开发进展的深潜。
- Pyrra 把 Prometheus 的 SLO 变得可管理、易用；现场演示会覆盖在 Kubernetes 上部署 Pyrra、对接 Prometheus/Thanos，以及集群故障后的告警表现。

## 导读

这是一篇会议前瞻，不是技术长文：它把 Grafana Labs 团队在 KubeCon NA 2022 上的四场演讲按时间顺序列了出来，并说明每场讲什么、谁来讲、适合谁听。四场的主题恰好覆盖云原生可观测性的四条主线——追踪体系从 Jaeger 原生客户端迁向 OpenTelemetry、Prometheus 的现状与走向、用 SLO 表达集群组件的可靠性、以及 GitOps 落地时如何绕开「用户必须学会 Git」这一最大阻力。如果你要去底特律现场，可以据此排日程；如果不去，也可以把它当作这几场演讲的导读，按主题去找回放。

---

[KubeCon + CloudNativeCon North America 2022](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/) 是云原生社区最重要的聚会，下周即将回归，Grafana 的同事们也会到场分享知识、回答你的问题。

今年的会议在底特律举办，从 10 月 24 日（周一）开始，为期五天。（[门票仍在发售](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)，线上、线下均可参加。）想聊天的话，来 [S23 展位](https://events.linuxfoundation.org/wp-content/uploads/2022/10/KubeCon_NA_2022_Collateral_SS.pdf)找我们；也别忘了看看下面这些由 Grafana Labs 团队带来的演讲：

## [Jaeger：与 OpenTelemetry 和 Metrics 同行的未来](https://kccncna2022.sched.com/event/182O7?iframe=no)

10 月 26 日（周三）16:30 ET

在从追踪系统转向监控系统的过程中，Jaeger 最近弃用了自己的原生客户端，改用由即将到来的 OpenTelemetry 项目维护的客户端。Grafana Labs 首席软件工程师 [Joe Elliott](https://grafana.com/author/joe/?pg=blog&plcmt=body-txt) 与 [Logz.io](http://Logz.io) CTO [Jonah Kowall](https://twitter.com/jkowall) 会讨论这对用户的影响以及前行的路径。他们会讲解如何用 OpenTelemetry 客户端对应用做自动插桩，以及构建可扩展 trace pipeline、把数据送到 Jaeger 后端的最佳实践。

这既是了解这次变更的好机会，也是参与贡献的入口——项目维护者一直在寻找新的协作者、贡献者和用户，如果你有兴趣帮忙，也欢迎来听。

## [Prometheus：入门、深潜与公开问答](https://sched.co/182OV)

10 月 27 日（周四）15:25 ET

欢迎加入 Grafana Labs 高级软件工程师 [Ganesh Vernekar](https://grafana.com/author/ganesh/?pg=kubecon-na-2022-preview&plcmt=in-text) 与 Grafana Labs 社区总监 [Richard “RichiH” Hartmann](https://grafana.com/author/richih/?pg=kubecon-na-2022-preview&plcmt=in-text) 的这场广泛讨论，主题是 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)——云原生指标监控事实上的标准。两人会为云原生技术的新手准备入门内容，同时也会深入当前的发展动态。

Ganesh 和 RichiH 都是 Prometheus 团队成员，所以这也是你提出任何与项目相关问题的机会。

## [面向所有 Kubernetes 集群组件的 SLO 可观测性](https://sched.co/182G2)

10 月 28 日（周五）11:55 ET

来了解一下 [Pyrra](https://github.com/pyrra-dev/pyrra)，这个项目旨在让 Prometheus 的 service level objective（SLO）变得可管理、可接近、易用。项目联合创造者、Grafana Labs UX 设计师 [Nadine Vehling](https://twitter.com/nadinevehling) 与 Polar Signals 高级软件工程师 [Matthias Loibl](https://twitter.com/MetalMatze?ref_src=twsrc%5Egoogle%7Ctwcamp%5Eserp%7Ctwgr%5Eauthor) 会分工完成这场演讲。

Nadine 侧重项目的方法论与研究结论，Matthias 则走一遍在 Kubernetes 上搭建 Pyrra 实例、以及把它与 Prometheus 或 Thanos 对接的过程。演示还会展示集群故障后产生的告警，以及这如何让 on-call 工程师的日子好过一些。

> 💡 **译注**：SLO（Service Level Objective）是把「系统够不够稳」从主观判断变成可计算目标的方式：先定义 SLI（如请求成功率 = 成功请求数 / 总请求数），再约定一个目标值和时间窗口（如「30 天内 99.9%」）。它之所以重要，是因为错误预算（1 − SLO）直接决定了发布节奏和告警阈值——预算没烧完就可以继续上线，烧得太快就该停下来修可靠性。Pyrra 的价值在于把这件事从「写一堆 PromQL 规则」变成声明式配置，并自动生成 recording rule 和告警。

## [SneakOps：让用户在自己毫无察觉的情况下用上 GitOps！](https://sched.co/182HI)

10 月 28 日（周五）14:55 ET

对 Kubernetes 部署来说，GitOps 能让审批集成、变更历史校验和 hook 自动化都更容易。但如果你的用户已经习惯了另一种工作方式，推广起来就会很困难。如果你的用户日常并不直接在 Git 里干活，而你既想拿到 GitOps 的好处、又不想拖慢他们，那这场演讲就是为你准备的。

Grafana Labs 的两位首席现场工程师 [Éamon Ryan](https://grafana.com/author/eamon/?pg=kubecon-na-2022-preview&plcmt=in-text) 和 [Heds Simons](https://grafana.com/author/heds_simons/?pg=kubecon-na-2022-preview&plcmt=in-text) 会讲 Grafana Labs 如何把一个混乱、不可靠的内部环境，改造成由 GitOps、Kubernetes、Terraform 等驱动的高效运转的系统。更重要的是，他们会讲清如何在最终用户完全不需要学习或接触 Git 的前提下做到这一点。

*出发前想多了解 Kubernetes 监控？可以看看我们的* *[Kubernetes 监控入门指南](https://grafana.com/solutions/kubernetes/kubernetes-monitoring-introduction/?pg=blog&plcmt=body-txt)**。如果你想了解 Grafana Cloud 的 Kubernetes Monitoring 能如何帮助你的组织，请访问我们的* *[Kubernetes 解决方案页面](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)**，阅读* *[Kubernetes Monitoring 相关文档](https://grafana.com/docs/grafana-cloud/kubernetes-monitoring/?pg=blog&plcmt=body-txt)**，或点播观看我们的网络研讨会「**[用 Grafana Cloud 开箱即用地做 Kubernetes 监控](https://grafana.com/go/webinar/kubernetes-monitoring-with-grafana-cloud/?pg=blog&plcmt=body-txt)**」。*

## 总结

- 这是一份会议日程预告，四场演讲集中在 10 月 26–28 日，覆盖追踪迁移、指标标准、SLO 与 GitOps 四个方向。
- Jaeger 弃用原生客户端是本年度追踪生态最值得关注的变化：插桩责任正式移交 OpenTelemetry，Jaeger 回归「存储 + 查询」的定位。
- Prometheus 专场适合两类人：刚接触云原生指标的新手，以及想直接向维护者提问当前开发方向的老用户。
- Pyrra 的思路值得留意——把 SLO 从一堆手写 PromQL 规则变成声明式配置，是让 SLO 真正用起来的关键一步。
- 「SneakOps」针对的是 GitOps 落地中最常见的组织阻力：用户不学 Git。技术方案本身不新，把使用者挡在复杂度之外才是难点。
