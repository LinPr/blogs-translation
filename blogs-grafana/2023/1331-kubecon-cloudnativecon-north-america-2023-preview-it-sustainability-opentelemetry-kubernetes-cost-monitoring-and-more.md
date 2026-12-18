# KubeCon + CloudNativeCon 北美 2023 前瞻：IT 可持续性、OpenTelemetry、Kubernetes 成本监控等

> 原文标题：KubeCon + CloudNativeCon North America 2023 preview: IT sustainability, OpenTelemetry, Kubernetes cost monitoring, and more!
> 原文链接：https://grafana.com/blog/kubecon-cloudnativecon-north-america-2023-preview-it-sustainability-opentelemetry-kubernetes-cost-monitoring-and-more/
> 发布日期：2023-10-28

---


## 核心要点

- KubeCon + CloudNativeCon 北美 2023 就在眼前，OSS 与云原生社区正热切期待这场将于 11 月 6 日至 9 日在芝加哥举行的盛会
- %3Aquality(90)%2F&w=3840&q=75)
- 随后他们将探讨最近发布或正在推进的一些令人兴奋的新特性
- 另外一定要看看以下由 Grafana Labs 团队参与或主讲的演讲
- 这场圆桌聚焦一个正在 IT 世界占据中心位置的话题：环境可持续性

## 导读

KubeCon + CloudNativeCon 北美 2023 就在眼前，OSS 与云原生社区正热切期待这场将于 11 月 6 日至 9 日在芝加哥举行的盛会。（全文分 4 个小节展开。）

---

对还不了解的人来说，KubeCon 是[云原生计算基金会（CNCF）的旗舰大会](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/)，被广泛视作一年一度的聚会：工程师们可以在这里与异地和线上的朋友重逢、探索新技术与新厂商，并跟上云原生技术的新兴趋势。

Grafana 是今年 KubeCon 北美大会的[自豪的金牌赞助商](https://grafana.com/about/events/kubecon/2023/?pg=blog&plcmt=body-txt)，其中也包括 [Observability Day 2023](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/observability-day/#about) —— 一场 11 月 6 日举行的厂商中立活动，旨在促进围绕云原生可观测性项目的协作，并探索可观测性领域的新兴最佳实践。

我们邀请你到 KubeCon 赞助商解决方案展示区的 C18 展位来找我们。我们已准备好提供深入演示、回答你的问题，当然还会发一些周边礼品。

%3Aquality(90)%2F&w=3840&q=75)

另外一定要看看以下由 Grafana Labs 团队参与或主讲的演讲：

## [主题演讲：云中的环境可持续性不是神话生物](https://kccncna2023.sched.com/event/1R4Tl/keynote-environmental-sustainability-in-the-cloud-is-not-a-mythical-creature-rimma-iontel-red-hat-tammy-mcclellan-microsoft-marlow-weston-intel-niki-manoledaki-grafana-labs?iframe=no)

**11 月 7 日（周二）| 上午 9:40 CST**

这场圆桌聚焦一个正在 IT 世界占据中心位置的话题：环境可持续性。嘉宾们将讨论云厂商与云用户如何通过功耗问责、能效策略、GreenOps 与成本优化技术，开始应对可持续性挑战。

听听该领域领先专家的看法，包括 Grafana Labs 软件工程师 Niki Manoledaki、KubeCon 联合主席 Frederick Kautz、Red Hat 首席架构师 Rimma Iontel、Intel 云软件架构师 Marlow Weston，以及 Microsoft 高级云解决方案架构师 Tammy McClellan。作为 Green Software Foundation、CNCF 环境可持续性 TAG 与 O-RAN 的代表，这些嘉宾还将审视与特定负载（如电信、高性能计算与 AI/ML）相关的可持续性影响与挑战。

## [两个火焰图的故事：在多样化的应用版图中解锁性能洞见](https://kccncna2023.sched.com/event/1R2mo/a-tale-of-two-flamegraphs-unlocking-performance-insights-in-a-diverse-application-landscape-ryan-perry-grafana-labs?iframe=no)

**11 月 7 日（周二）| 上午 11:55 CST**

在这场由 Grafana Labs 工程总监 Ryan Perry 主持的分享中，你将深入性能剖析（profiling）的世界，探索跨多种编程语言与平台优化应用所面临的挑战与机遇。你还会发现火焰图在增强应用性能分析方面的威力。本演讲取材于我们把 profiling 集成进 OpenTelemetry 的经历，突出可观测性在现代软件开发中的重要性。借助真实案例与官方 OpenTelemetry 演示应用，Perry 将呈现「两个火焰图的故事」，揭示不同语言生态中的性能陷阱与有效优化方法。

## [Contribfest：OpenTelemetry Contribfest](https://kccncna2023.sched.com/event/1R2rQ/contribfest-opentelemetry-contribfest-daniel-dyla-dynatrace-tyler-helmuth-honeycomb-juraci-paixao-krohling-grafana-labs-alex-boten-lightstep-anthony-mirabella-aws?iframe=no)

**11 月 8 日（周三）| 下午 2:30 CST**

在这场分享中，Grafana Labs 首席软件工程师 Juraci Paixão Kröhling 将与 Prometheus 项目的其他维护者一起 —— Dynatrace 高级开源架构师 Daniel Dyla、AWS 高级 SDE Anthony Mirabella、Honeycomb 高级软件工程师 Tyler Helmuth，以及 ServiceNow Cloud Observability（原 Lightstep）高级主任软件工程师 Alex Boten —— 从最基础的地方带你了解这个项目。

随后他们将探讨最近发布或正在推进的一些令人兴奋的新特性。这场独特的分享混合了 Prometheus 入门内容、对当前开发的深入探讨，以及开放问答。

## [你的钱都花哪儿了？度量 Kubernetes 成本的初学者指南](https://kccncna2023.sched.com/event/1R2vE/wheres-your-money-going-the-beginners-guide-to-measuring-kubernetes-costs-mark-poko-juanjo-ciarlante-grafana-labs?iframe=no)

**11 月 9 日（周四）| 下午 2:55 CST**

随着云系统不断演进，精确跟踪云成本可能很有挑战。在这场分享中，Grafana Labs 首席工程师 JuanJo Ciarlante 与 Grafana Labs 高级软件工程师 Mark Poko 将分享公司在为 Kubernetes 集群实现可靠成本估算方面的历程。他们从 kube-state-metrics 与 Prometheus 的基础指标讲起，解释如何转向 CNCF 孵化项目 OpenCost，从而为 Grafana Cloud 度量跨多个云厂商的成本。

下图示意这场演讲中成本估算方法的演进路径：

```
  阶段一：看得见「用量」
  ┌──────────────────────┐        ┌──────────────────────┐
  │ kube-state-metrics   │───────▶│ Prometheus           │
  │ （Pod/节点/请求量）   │        │ 原始指标，无单价概念  │
  └──────────────────────┘        └───────────┬──────────┘
                                              │ 只能算 CPU/内存用量
                                              ▼
                                   ❓ 换算成「钱」需要价格表
  阶段二：看得见「成本」
  ┌──────────────────────────────────────────────────────────┐
  │ OpenCost（CNCF 孵化项目）                                 │
  │  用量指标 × 云厂商定价（AWS / GCP / Azure 价目）           │
  │  → 按 namespace / workload / 集群维度分摊成本              │
  └───────────────────────────┬──────────────────────────────┘
                              ▼
                   ┌──────────────────────┐
                   │ Grafana Cloud        │
                   │ 多集群成本统一视图    │
                   └──────────────────────┘
```

核心难点不在采集用量，而在「把用量换算成钱」—— 这需要云厂商定价数据，并且要在多云、共享资源（如节点复用）之间做合理分摊。

> 💡 **译注**：OpenCost 是 CNCF 的孵化项目，也是 Kubernetes 成本监控的事实标准实现之一。它把 kube-state-metrics 提供的资源请求/实际用量指标，与云厂商的计费模型结合，输出按 namespace、workload 等维度拆分的成本数据，从而回答「哪个团队/哪个服务花了多少钱」。

*想寻找与 Grafana Labs 互动的更多方式？看看我们的[活动页面](https://grafana.com/about/events/?pg=blog&plcmt=body-txt)，了解即将到来的线下与线上活动。*

---

## 总结

**关键结论**

- KubeCon + CloudNativeCon 北美 2023 就在眼前，OSS 与云原生社区正热切期待这场将于 11 月 6 日至 9 日在芝加哥举行的盛会
- %3Aquality(90)%2F&w=3840&q=75)
- 随后他们将探讨最近发布或正在推进的一些令人兴奋的新特性

**行文脉络**

- [主题演讲：云中的环境可持续性不是神话生物](https://kccncna2023.sched.com/event/1R4Tl/keynote-environmental-sustainability-in-the-cloud-is-not-a-mythical-creature-rimma-iontel-red-hat-tammy-mcclellan-microsoft-marlow-weston-intel-niki-manoledaki-grafana-labs?iframe=no)
- [两个火焰图的故事：在多样化的应用版图中解锁性能洞见](https://kccncna2023.sched.com/event/1R2mo/a-tale-of-two-flamegraphs-unlocking-performance-insights-in-a-diverse-application-landscape-ryan-perry-grafana-labs?iframe=no)
- [Contribfest：OpenTelemetry Contribfest](https://kccncna2023.sched.com/event/1R2rQ/contribfest-opentelemetry-contribfest-daniel-dyla-dynatrace-tyler-helmuth-honeycomb-juraci-paixao-krohling-grafana-labs-alex-boten-lightstep-anthony-mirabella-aws?iframe=no)
- [你的钱都花哪儿了？度量 Kubernetes 成本的初学者指南](https://kccncna2023.sched.com/event/1R2vE/wheres-your-money-going-the-beginners-guide-to-measuring-kubernetes-costs-mark-poko-juanjo-ciarlante-grafana-labs?iframe=no)

*（本段由正文结构与核心要点自动整理。）*
