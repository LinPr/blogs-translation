# 用 Grafana Stack、OpenTelemetry 与 k6 实践「左移」可观测性

> 原文标题：Testing shift left observability with the Grafana Stack, OpenTelemetry, and k6
> 原文链接：https://grafana.com/blog/testing-shift-left-observability-with-the-grafana-stack-opentelemetry-and-k6/
> 发布日期：2021-12-07

---

## 核心要点

- JPMorgan Chase 平台工程执行总监 Vinodh Ravi 主张把可观测性工具当成关键代码同等对待，在设计开发早期就纳入。
- 他提出可观测性驱动的开发三要素：采用 OpenTelemetry、Sqlcommenter 这类开放标准与开源库；使用 Loki、Prometheus、Tempo 等开源工具；引入 Open Annotation、Hypothesis 等项目让团队有可推导上下文的对话基础。
- 实验闭环的做法是用 k6 施加负载、Gremlin 注入混沌，再用 Loki 与 Tempo 原生关联能力自动归集实验洞察，结果是缩短了检测时间。
- 他强调开发者的构建部署循环与 DevOps 的稳定性维护循环是两套不同的认知回路，必须互联才能支撑持续的快速实验。
- 起步建议是信任开源社区，并关注社区里正在发生的项目与贡献。

## 导读

这是一篇 ObservabilityCON 2021 演讲的回顾，核心论点不是「用哪些工具」，而是「可观测性应当像测试一样左移进开发循环」。Ravi 用 JPMorgan Chase 的实践说明，两套彼此割裂的认知回路——开发者求快、DevOps 求稳——需要一个共享的信号层才能对话。读完你能拿到他给出的三要素框架，以及一个用 k6 + Gremlin + Loki/Tempo 串起来的端到端实验闭环示例。

---

开发不再是点到点的线性旅程。随着越来越多项目进入有机增长状态，用户反馈与持续实验正日益成为工程工作的常态，甚至标准。

「为了支撑这种快速实验，我们开始拥抱新的工作方式与实践，」JPMorgan Chase 平台工程执行总监 Vinodh Ravi 说。

但有两套截然不同的认知回路必须互联：开发者通过持续构建与部署来创造应用的方式，与 DevOps 工程师维护应用、让代码更可靠更韧性所需的方式，并不相同。

「我们今天的系统有太多不断变动的部件，」Ravi 说。这也是为什么他相信，开发期间的实验性观察与开发者叙事可以作为一种有效的「故事讲述」，用来对产品做出预测。

这些预测随后可用于构建可靠的系统，去检测与度量缺陷——把 [k6 这样的负载测试服务](https://k6.io/)与 [Gremlin](https://www.gremlin.com/) 这类混沌工程平台结合起来，帮助代码演进并形成更好的反馈回路。

在他在 [ObservabilityCON 2021](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 题为[《JPMorgan Chase 的可观测性驱动开发》](https://grafana.com/go/observabilitycon/2021/observability-driven-development-jpmc/?pg=blog&plcmt=in-text)的演讲中，Ravi 强调了可观测性对这一渐进式学习过程同样至关重要，并着重谈到「左移韧性实践带来的收益，以及这样做如何让业务快速前进」。

## 为什么可观测性等同于基础设施创新

在渐进式学习中，会产生大量数据；当团队试图分辨哪些对推进项目有益、哪些只是噪声时，这些数据常常令人分心。

「为了放大或抑制这些反馈回路中涌出的信号，我们需要好的可观测性工具，」Ravi 说。「拥抱 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text)、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 和 k6 这样的开源社区项目，是通往基础设施自动化与基础设施创新的前进方向。」

Ravi 概述了他可观测性驱动开发策略的三个关键组成部分：

1. 利用 [OpenTelemetry](https://opentelemetry.io/) 这样的开放标准，以及 [Sqlcommenter](https://cloud.google.com/blog/topics/developers-practitioners/introducing-sqlcommenter-open-source-orm-auto-instrumentation-library) 这样的开源库
2. 纳入 Loki、Prometheus、Tempo 这类开源工具
3. 引入 Open Annotation 这类规范和 Hypothesis 这类项目，为团队提供一个可以展开有意义对话、并从中推导上下文的平台

> 💡 **译注**：为什么 Sqlcommenter 会出现在「可观测性三要素」的第一条？因为它解决的是一个跨层归因问题：trace 里能看见一次 HTTP 调用，但看不到这条链路在数据库里执行了哪条 SQL，于是应用层与数据库层的信号彼此孤立。Sqlcommenter 以 ORM 自动插桩的方式，把 trace 上下文（traceparent 之类）以注释形式注入 SQL 文本，数据库侧的日志或指标就能反向对上应用侧的 span。这是「开放标准 + 自动插桩」能带来的典型收益——不写业务代码、也不依赖某个商业 APM 的专有埋点，就打通了层与层之间的关联。同理，Open Annotation 试图标准化的是「标注」这件事本身，让实验记录能机器可读地与指标、链路对齐。

Ravi 随后完整演示了一个假想项目 Climeat，其使命是劝人们少吃肉，从而有效减少气体排放。

Ravi 模拟了一个三人团队，在一个用 OpenTelemetry 插桩的分布式系统上做实验：用 k6 模拟负载，用 Gremlin 运行混沌场景。然后他利用 Loki 与 Tempo 原生的数据关联能力，自动从实验中收集洞察。

结果呢？把数据与反馈、协作结合起来之后，检测时间被缩短了。

Ravi 说，把通常在关键软件代码上才会施加的那份严谨，同样施加到可观测性工具上，「我们就拥抱了不断应对复杂问题的那种复杂性」。「解决方案是，我们开始换一种思考方式，在设计开发的早期阶段就把这类卫生习惯建立起来。」

那 Ravi 对如何起步的建议是什么？「开始信任开源社区，并关注就在我们身边发生的那些精彩项目与贡献。」

---

## 总结

- **「左移」的对象不只是测试，也包括可观测性工具本身**：Ravi 的论点是，工具的质量决定了团队能否从实验数据里分辨信号与噪声，因此它应当和关键代码一样被认真对待。
- **两套回路要共享同一层信号**：开发者求快的构建部署回路、DevOps 求稳的维护回路，靠 OTel 标准化的 traces/metrics/logs 才能对话；否则双方各自拿一套数据争论。
- **三要素框架里最容易被忽略的是第三条**：标准与工具是「采集」层面的事，Open Annotation、Hypothesis 这类规范与项目解决的是「上下文可推导」，缺了它，数据再多也难以形成团队共识。
- **这是一篇演讲回顾，不是操作指南**：文中的 Climeat 是假想项目，k6 + Gremlin + Loki/Tempo 的闭环是演示意义上的，具体配置要去看演讲录像。
- **套用边界**：整套方法论假设团队已有分布式追踪基础并且愿意接受开源工具链，对追踪覆盖尚不完整的团队，先补齐插桩再谈「可观测性驱动开发」更实际。
