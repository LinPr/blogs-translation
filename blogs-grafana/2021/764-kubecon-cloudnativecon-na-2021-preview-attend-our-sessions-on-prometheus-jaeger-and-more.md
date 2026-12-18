# KubeCon + CloudNativeCon NA 2021 前瞻：来听我们的 Prometheus、Jaeger 等主题分享

> 原文标题：KubeCon + CloudNativeCon NA 2021 preview: Attend our sessions on Prometheus, Jaeger, and more
> 原文链接：https://grafana.com/blog/kubecon-cloudnativecon-na-2021-preview-attend-our-sessions-on-prometheus-jaeger-and-more/
> 发布日期：2021-10-12

---

## 核心要点

- Grafana Labs 在 KubeCon + CloudNativeCon North America 2021 共有 **6 场**分享，场地是洛杉矶会议中心 **S81 展位**。
- Jaeger 专场（周五 11:00 PT）讲的是 **Jaeger 建在 OpenTelemetry Collector 之上**之后的架构与后续功能规划。
- Prometheus 专场（周五 11:55 PT）由两位 maintainer 讲**进阶、实验性、尚未发布**的能力，对应新的部署形态与架构需求。
- Cortex 专场（周五 11:00 PT）除了项目近况，还给了一份**生产环境 top 5 建议**。
- Prometheus Conformance Program 专场（周四 17:25 PT）针对「人人自称兼容 Prometheus、实际很多不兼容」的现状：最好情况是用户困惑，最坏情况是**丢数据、数据被改、告警漏报**。
- OpenMetrics 已是 CNCF **孵化级**项目，同时也是 Prometheus 一致性认证的必需组成部分。

## 导读

这是一篇会议前瞻，不是技术长文：六场 talk 的时间、场地和一句话摘要。但它顺带记录下了 2021 年云原生监控生态的两个关键转折——Jaeger 正在把自己重新架到 OpenTelemetry Collector 之上，Prometheus 则开始用一致性认证（Conformance Program）来处理「兼容性通胀」带来的实际问题。如果你只想知道该去听哪几场，看时间表即可；如果你关心生态走向，值得读一读 Prometheus 和 Jaeger 两场的描述，它们各自点出了接下来一两年架构层面的变动方向。

---

[KubeCon + CloudNativeCon North America 2021](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/)，云原生社区的旗舰会议，今天开幕，Grafana Labs 的团队成员会在这场混合形式的大会里通过线上演讲和现场交流分享他们的知识。（你还可以[注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)获取参会资格！）

你可以在洛杉矶会议中心的 **S81 展位**找到我们。另外，请把下面这几场有 Grafanista 参与的分享记进日历：

## [Jaeger: Intro + Deep Dive](https://sched.co/lV9k)

周五，10 月 15 日，太平洋时间上午 11:00

在这场分享中，首席软件工程师 Joe Elliott 和来自 [Logz.io](http://Logz.io) 的 Jonah Kowall 将概述 Jaeger 这个分布式追踪后端：安装 Jaeger 的几种方式、分布式追踪的基础知识，以及**把 Jaeger 构建在 OpenTelemetry Collector 之上**的计划——这对 Jaeger 的架构、以及未来的开发和功能意味着什么。

## [Evolving Prometheus for More Use Cases](https://sched.co/lV8s)

周五，10 月 15 日，太平洋时间上午 11:55

高级软件工程师 Chris Marchbanks 和 Red Hat 的 Bartek Plotka 都是 Prometheus 的 maintainer，他们将一起聊聊 [Prometheus](https://grafana.com/oss/prometheus/?pg=kubecon-cloudnativecon-na-2021-preview-attend-our-sessions-on-prometheus-jaeger-and-more&plcmt=in-text) 如何随云原生生态一同演进。随着越来越多组织采用云原生方式，所有项目都在创新、都在寻求改进，以跟上不同部署形态与架构带来的需求。Chris 和 Bartek 会重点介绍那些进阶的、实验性的或即将推出的功能，用来支撑新的用例。

## [Cortex: Intro and Production Tips](https://sched.co/lV8d)

周五，10 月 15 日，太平洋时间上午 11:00

在这场分享中，杰出工程师 Bryan Boreham 和来自 AWS 的 Alvin Lin 将概述 Cortex——这个基于 Prometheus 的时序数据存储，也是 CNCF 的孵化级项目。他们还会介绍项目近况，并过一遍**在生产环境运行 Cortex 的 top 5 建议**。

## [The Prometheus Conformance Program](https://sched.co/lV2v)

周四，10 月 14 日，太平洋时间下午 5:25

作为云原生指标监控及更广领域的标准，Prometheus 算是被自己的成功所累——人人都声称自己兼容 Prometheus，而其中很多并不兼容。最好的情况，这让用户困惑；最坏的情况，这导致数据丢失、数据被改，以及告警漏报。为了解决这个问题，CNCF 和 Prometheus 团队启动了 Prometheus Conformance Program。在这场分享中，社区总监 Richard “RichiH” Hartmann 会讲解它的设计、当前可用的测试套件、当前的测试结果，并演示如何申请官方的 Prometheus 兼容性认证标识。

> 💡 **译注**：为什么 Prometheus 的「Incompatibility」值得专门搞一个 Conformance Program？因为 Prometheus 的抓取协议和指标文本格式是事实标准，但历史上很多「兼容 Prometheus」的实现只在最简单的 `gauge` + 单行样本上能跑通。一旦遇到 `histogram`、`Summary`、`Exemplar`、stale marker、或者指标名与标签的转义规则，行为就会出现分歧——而这恰恰是 Prometheus 生态里聚合、`rate()` 计算和告警规则的依赖基础。分歧的表现不是「报错」，而是「值算错了」，这比直接失败更难排查，所以才有必要用一套公开的测试套件把兼容程度量化出来。

## [OpenMetrics update](https://sched.co/mNuR)

周四，10 月 14 日，太平洋时间上午 11:55

OpenMetrics 现在是 CNCF 的孵化级项目，同时也是 Prometheus Conformance Program 的必需组成部分。这意味着什么？有哪些更新需要留意？今天你能怎么用上这些？OpenMetrics 的创建者 Richard “RichiH” Hartmann 会回答这些问题以及更多。

## [Panel Discussion: CNCF Mentees](https://sched.co/lV2g)

周四，10 月 14 日，太平洋时间上午 11:55

CNCF 社区已经证明，开源属于每一个人，每一份贡献都算数。为了支撑这个主张，CNCF 社区提供了很多机会，让更多年轻人和新贡献者参与到项目中来：GSoC、GSoD、LFX Mentorship 项目、CROSS、Outreachy。这场圆桌由前 CNCF 学员和 CNCF 项目经理组成：软件工程师 Uche Obasi、来自 HSBC 的 Divya Mohan、来自 Civo 的 Kunal Kushwaha，以及来自 CNCF 的 Ihor Dvoretskyi。他们会分享自己的经历、如何起步参与 CNCF，以及他们在实习与导师计划中的旅程。

---

## 总结

- **六场分享的定位很清楚**：Jaeger 讲架构重构，Prometheus 讲新用例与实验性能力，Cortex 讲生产运维，Conformance Program 讲兼容性治理，OpenMetrics 讲标准落地，最后一场是社区人才培养。
- **Jaeger 迁移到 OTel Collector 之上是这届大会最值得关注的结构性变化**：它不只是换个数据接收端，而是决定了 Jaeger 未来能复用多少 OpenTelemetry 生态的采集与处理能力。
- **兼容性认证出现的动因是「声称兼容」的成本已高于收益**：数据丢失、数据被改、告警漏报这三类后果，最终都由用户承担，因此需要可执行的一致性测试套件来把「兼容」变成可验证的声明。
- **OpenMetrics 与 Prometheus 的绑定在加深**：既是 CNCF 孵化项目，又是 Conformance Program 的必需项，意味着只做 Prometheus 文本格式兼容已经不够了。
- **Cortex 的「生产 top 5 建议」比项目介绍更实用**：对正在自建多租户时序存储的团队，这类带血泪经验的运维清单通常是会议里 ROI 最高的内容。
