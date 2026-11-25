# 本周网络研讨会：用 Grafana Cloud 打牢 Kubernetes 监控的基础

> 原文标题：Learn all the basics about monitoring Kubernetes with Grafana Cloud in this week’s webinar
> 原文链接：https://grafana.com/blog/learn-all-the-basics-about-monitoring-kubernetes-with-grafana-cloud-in-this-weeks-webinar/
> 发布日期：2021-10-20

---

## 核心要点

- 研讨会时间：10 月 21 日（周四）9:30 PDT / 12:30 EDT / 16:30 UTC，主题是「Intro to monitoring Kubernetes with Grafana Cloud」。
- 讲者是 Grafana Labs 的 Éamon Ryan（Senior Operations Solutions Engineer）与 Catherine Johnson（Senior Principal Solutions Engineer）。
- 内容覆盖 Kubernetes 基础、集群核心指标的监控与告警，以及用 **Grafana Agent** 采集集群数据。
- 现场会演示如何在 metrics、logs、traces 三种信号之间即时关联（correlate），这是排障时最耗时的环节。
- 还会演示如何用 **Kubernetes mixin** 直接拿到现成的 Grafana 看板、告警规则和 recording rules，而不必从零写 PromQL。

## 导读

这是一个面向入门者的研讨会预告，回答的是「Kubernetes 每天产出几百 GB 遥测数据，怎么才能看懂」这个问题。文章给出的答案分三层：先用 Grafana Agent 把集群指标采上来，再用 Grafana Cloud 把数据可视化，最后用 Kubernetes mixin 里打包好的看板和告警规则省掉手写查询的成本。虽然篇幅很短，但把一场研讨会的信息密度、时间、讲者和演示范围都交代清楚了。如果你正在评估「自建 Prometheus 还是用托管服务」，这篇可以当成一个了解 Grafana Cloud 上手路径的入口。

---

你在跑 Kubernetes 吗？你被采集到的海量遥测数据压得喘不过气了吗？还是说你压根还没开始采集？

不管你跑的是简单的还是复杂的 Kubernetes 集群，每天积累几百 GB 的日志、指标和 trace 都是很容易的事。真正的挑战从「把这些数据看懂」才开始。

想找些省事的办法，就来听我们的 [「Intro to monitoring Kubernetes with Grafana Cloud」网络研讨会](https://grafana.com/go/webinar/intro-to-monitoring-kubernetes/?pg=videos&plcmt=featured-1)：10 月 21 日（周四）9:30 PDT / 12:30 EDT / 16:30 UTC，学习如何用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=learn-all-the-basics-about-monitoring-kubernetes-with-grafana-cloud-in-this-weeks-webinar&plcmt=in-text) 梳理 Kubernetes 的全部遥测数据，并用 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=learn-all-the-basics-about-monitoring-kubernetes-with-grafana-cloud-in-this-weeks-webinar&plcmt=in-text) 顺畅地监控 Kubernetes 集群的核心指标并配置告警。

在这场入门讲座里，Grafana Labs 的高级运维解决方案工程师 Éamon Ryan 和高级首席解决方案工程师 Catherine Johnson 会拆解 Kubernetes 的基础知识，并带你过一遍 Grafana Cloud 如何把集群上的所有数据可视化、让你更清楚地判断系统的健康状态。

Grafana Labs 团队还会现场演示如何在 metrics、logs 和 traces 之间即时做关联，以及如何用 [Kubernetes mixin](https://grafana.com/blog/2018/09/13/everything-you-need-to-know-about-monitoring-mixins/?pg=learn-all-the-basics-about-monitoring-kubernetes-with-grafana-cloud-in-this-weeks-webinar&plcmt=in-text) 拿到你的 Grafana 看板、配好关键的告警和 recording rules。

> 💡 **译注**：为什么研讨会要专门讲「三种信号之间的关联」？因为在 Kubernetes 里排查一个故障，通常的路径是「告警说某个服务 P99 延迟升高（metric）→ 去看这个服务在那个时间点的日志（log）→ 再顺着某个请求的 trace ID 钻到具体哪个下游调用变慢（trace）」。三种信号分别存在三套系统里，字段命名和标识符还往往对不上，这一步手工跳转极其费时。Grafana 的思路是让三种数据源共用同一套标签（尤其是 `cluster`、`namespace`、`pod` 和服务名），这样在看板里点一个数据点就能带着筛选条件跳到另外两个视图——这也是「可关联的遥测」比「采得全的遥测」更值钱的原因。

期待你的参与！

*Grafana Cloud 是上手 metrics、logs、traces 和看板最省事的方式。我们提供慷慨的永久免费额度，以及适配各种使用场景的付费方案。**[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)**！*

---

## 总结

- 这是一场入门级研讨会，时间固定在 10 月 21 日 16:30 UTC，重点是「怎么开始」而不是「怎么调优」。
- 采集侧的主角是 Grafana Agent，它负责把集群指标送到 Grafana Cloud；对不想自己运维 Prometheus + 远程存储的团队来说，这是最省事的路径。
- 演示的两块硬内容值得关注：跨 metrics / logs / traces 的即时关联，以及 Kubernetes mixin 提供的现成看板与告警规则。
- 如果你只关心「告警规则怎么写」，Kubernetes mixin 是比从零手写 PromQL 更可靠的起点——它遵循社区沉淀的 recording rules 与告警阈值约定。
- 一句话概括：先在采集和可视化上搭好一条通路，再谈看懂数据。
