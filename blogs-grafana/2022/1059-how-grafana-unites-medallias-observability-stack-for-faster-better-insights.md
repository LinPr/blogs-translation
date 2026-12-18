# Grafana 如何统一 Medallia 的可观测性栈：更快、更好的洞察

> 原文标题：How Grafana unites Medallia’s observability stack for faster, better insights
> 原文链接：https://grafana.com/blog/how-grafana-unites-medallias-observability-stack-for-faster-better-insights/
> 发布日期：2022-11-22

---

## 核心要点

- Medallia 用 **六年时间**从「metrics、logs、traces 分散在三个不同界面」走到统一，最终形态是 **Grafana + Prometheus + Thanos + Jaeger + Loki**。
- 早期选择云托管 metrics 平台，但计费随写入数据量线性增长，公司规模扩张后账单同步膨胀，于是自建平台替换掉外部厂商。
- 中间阶段选了 **TICK stack**（Telegraf、InfluxDB、Chronograf、Kapacitor），由 Grafana 充当可视化层，原因是它支持多个数据源。
- 加入 **Thanos** 是关键一步：用对象存储做低成本一年期保留而不牺牲查询延迟，靠 Prometheus 水平分片绕开 cardinality 瓶颈，联邦查询提供单一视图。
- 当前规模：**2.5 亿活跃时间序列、21 套环境、300+ Prometheus 实例、每分钟 2.5 万条告警与 recording rule、每小时读取 16 亿行日志**。

## 导读

一家客户体验管理公司在十年间靠并购快速长大，代价是可观测性被拆成互不相通的几套系统。这篇文章记录的不是一次技术选型，而是一条被反复修正的路径：先买云托管、被账单教育、换成 TICK stack、再引入 Thanos 补齐长期存储与横向扩展。值得留意的是 Medallia 的取舍逻辑——每一步都以「不能破坏全公司已经依赖的系统」为前提，而不是推倒重来。对正在做指标平台整合的团队来说，文中那份真实规模数据（2.5 亿时间序列、21 套环境、300+ Prometheus）比任何基准测试都更有参考价值。

---

总部位于加州的 Medallia 采集反馈信号——面对面互动、客户问卷、呼叫中心、社交媒体等等——帮助企业改善客户体验。与此类似，公司的性能与可观测性工程团队采集可观测性信号，以优化内部用户的体验。

「对我们来说，身处这个行业，关键在于通过自家产品的可靠性和性能为用户提供出色的体验，」[Medallia](https://www.medallia.com/) 高级软件工程师 Anugrah Vijay 说。

要走到能自信实现这些目标的位置需要时间。但经过多年迭代，Medallia 找到了成功路径：让 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 成为可观测性的统一工具。Grafana 与 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 指标、[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 日志以及 Jaeger 链路追踪配合，使他们能够跟上公司收购、客户增长与创新的加速节奏。

在最近一次 GrafanaCONline 演讲「[Medallia 的集中式可观测性之路：由 Grafana dashboard 统一起来](https://grafana.com/go/grafanaconline/2022/medallia-centralized-observability-use-case/?pg=blog&plcmt=body-txt)」中，Medallia 性能与可观测性工程团队的成员分享了转型经验。他们讨论了踩过的坑，希望这些经验能引起其他准备踏上同样旅程的公司共鸣。

## 成长的阵痛促使 Medallia 统一可观测性

大约十年前，Medallia 走到了一个拐点。公司通过有机增长和收购实现了显著扩张，系统变得过于分化，既限制了它们的用途，也拖累了生产力。

「很明显，能够观测到应用、服务和硬件里正在发生什么，对我们继续增长和扩展至关重要，」Medallia 首席软件工程师 Vic Thomas 说。「不幸的是，工程部门里的各个团队开始为可观测性的不同支柱各自构建互不相通的方案。」

结果是一堆彼此不协调的系统。「我们的指标在 Grafana 里，但日志在另一个界面——如果还能算有界面的话……而链路追踪又在第三个界面，」Thomas 说。「对 Medallia 员工而言，这是很糟糕的使用体验。」

他们的监控体系依赖遗留的工具与方法论，随之而来的是六年的试错，其间他们试图为可观测性建立统一的愿景与归属。

## Grafana 作为可观测性的枢纽

起初，团队采用了一个云端指标平台。这是理解他们必须如何演进、并在这类新工具上建立能力的关键第一步，但它有个隐患：成本随发送的数据量线性增长，而随着 Medallia 指数级增长，账单也水涨船高。

公司希望削减外部成本，并支持云厂商不覆盖的用例，于是他们切断了与指标厂商的合作，自建一套便于平滑过渡的内部平台。「我们必须在做这件事的同时，不破坏整个组织已经依赖的系统，」Vijay 说。

他们选择了 TICK stack（Telegraf、InfluxDB、Chronograf、Kapacitor），它在当时正变得流行，且已被部分团队在内部使用。InfluxDB 沿用了与他们此前厂商类似的 push 模型，而 Grafana 充当可视化层，部分原因是它支持多个数据源。

他们后来又加入了 Thanos，从而能够通过对象存储实现低成本的长期数据保留，同时不牺牲查询延迟。它还支持 Prometheus 的水平分片，以绕过 cardinality 瓶颈；而联邦查询意味着他们可以为所有指标提供单一视图。

更多调整接踵而至，包括计划引入 Grafana Loki，以解决全球数据中心布局扩张带来的延迟、日志摄取、日志聚合等问题。最终，他们建成了一套能轻松纳入新环境的系统，从而可以随需求演变而调整。

下图示意这条六年迭代路径：

![Medallia 可观测性的演进阶段：从云托管 metrics 平台被账单逼走，到 TICK stack 自建，再到 Prometheus + Thanos 统一采集、存储与查询，最后以 Grafana 作为所有指标的单一入口。](/images/posts/grafana/1059-how-grafana-unites-medallias-observability-stack-for-faster-better-insights/01-journey.svg)

「经过六年和许多次迭代，我们已经能够用 Prometheus 和 Thanos 统一采集、存储与查询，」Vijay 说。「这让 Grafana 成为我们所有指标的唯一访问点，无论环境、来源或用途是什么。」

复杂性依然存在：2.5 亿条活跃时间序列指标、21 套环境（同地部署的，以及分布在多个公有云上的）、一年保留策略、300 多个 Prometheus 实例、每分钟 25,000 条告警与 recording rule、每小时读取 16 亿行日志。不过，这些复杂性如今大多退到了幕后，简化了排查、帮助开发者和 SRE 提效，并推动了更好的业务决策。

借助 Grafana 统一并可视化海量数据，「我们能够向工程管理层交付以前交付不了的洞察，」Thomas 说。「这很有力量，因为它能真正影响组织高层决策的质量。」

*观看完整场次，可以进一步了解 Medallia 的 Grafana 之旅，并弄清他们为什么考虑引入包括 OpenTelemetry、[Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 和 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 在内的其他开源工具。我们 [GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt) 的所有场次现已可点播观看。*

## 总结

- 自建指标平台的真正门槛不是「能不能存」，而是「长期保留 + 低查询延迟 + 横向扩展」三者能否同时满足；Thanos 用对象存储解决前两者、用分片与联邦查询解决第三者，这正是 Medallia 补上的最后一块。
- 从云托管回迁自建，通常被描述成成本问题，但 Medallia 的表述更准确：是「云厂商不支持的用例」加上按量计费共同作用。只盯着账单回迁，往往会踩到功能缺口。
- 演进过程中最硬的约束是「不能破坏全公司已经依赖的系统」。这解释了为什么他们没有一步跳到 Prometheus + Thanos，而是先借道 TICK stack 保住 push 模型与现有使用习惯。
- Grafana 在整条路径里始终没换过，因为它站在查询与可视化层——底下从 InfluxDB 换成 Prometheus/Thanos，上层体验不变。这是「用可视化层解耦存储演进」的典型收益。
- 2.5 亿活跃时间序列、21 套环境、300+ Prometheus 实例这三项放在一起，说明规模化指标平台的主体工作量在环境治理与规则管理，而不在单点组件。

> 💡 **译注**：这里需要一个概念澄清——TICK stack 的 InfluxDB 是 push 模型（应用主动写入），而 Prometheus 是 pull 模型（服务端定时抓取目标）。从 InfluxDB 迁到 Prometheus，不只是换了数据库，而是换了整条采集链路的控制权归属：抓取目标、间隔、超时都要在 Prometheus 侧配置。Medallia 之所以在中间用了六年 TICK stack 而不是直接上 Prometheus，很可能就是因为 push 模型对已有的上报型应用改造量最小——这也解释了文中反复出现的「不能破坏现有系统」。
