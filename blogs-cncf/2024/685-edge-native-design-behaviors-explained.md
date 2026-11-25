# 边缘原生设计行为详解

> 原文标题：Edge Native Design Behaviors Explained
> 原文链接：https://www.cncf.io/blog/2024/01/25/edge-native-design-behaviors-explained/
> 发布日期：2024-01-25

---

## 核心要点

- CNCF IOT Edge 工作组发布《Edge Native Application Design Behaviors》白皮书，把 2023 年 1 月 17 日那版《Edge Native Application Principles》的原则落成可执行的设计行为。
- 白皮书给出 **7 类**设计行为：并发/伸缩、通过依赖与策略管理实现边缘自治、可处置性（Disposability）、能力敏感、数据持久化、指标/日志、边缘与节点的运维。
- 云原生设计（如 Twelve-Factor App）是基础，但边缘与云在若干特性上不同，因此边缘原生需要在沿用云原生原则的同时做扩展。
- 草案曾在 GitHub 与 KubeCon + CloudNativeCon North America 2023 上公开，当前版本已吸收社区反馈。

## 导读

这是一篇白皮书发布公告，信息量集中在「工作组把边缘原生的抽象原则下沉为具体设计行为」这件事上。文章先区分云原生与边缘原生：前者已有 Twelve-Factor 这类成熟方法论，后者在继承的同时必须应对边缘环境特有的约束。接着列出 7 类设计行为的清单，并说明草案的公开与反馈闭环——GitHub issue 与 KubeCon NA 2023 现场讨论。想直接落地的人，读完应该去取白皮书原文，因为本文只给了目录级的清单，没有展开每一类行为的具体要求。

---

*社区投稿，作者 Brandon Wick*

### 工作组在新白皮书中把边缘原生应用原则扩展为边缘原生设计行为

*查看完整的 [Edge Native Application Design Behaviors 白皮书](https://www.cncf.io/reports/edge-native-application-design-behaviors-whitepaper/)*

云原生应用设计的最佳实践已经相当成熟，其中一个著名例子是「Twelve-Factor App 方法论」。边缘原生应用设计建立在云原生应用设计之上，但边缘与云的若干特性并不相同。因此，边缘原生应用设计在包含云原生设计原则的同时，也对这些原则做了扩展，以满足边缘环境的独特需求。

在最初那版《Edge Native Application Principles》白皮书（最初发布于 2023 年 1 月 17 日）的基础上，[IOT Edge 工作组](https://github.com/cncf/tag-runtime/blob/master/wg/iot-edge.md)编写了这份补充文档，通过推荐面向边缘环境开发应用的设计行为，把原有原则转化为实践。这些边缘原生设计行为包括：

- 并发 / 伸缩（Concurrency / Scale）
- 通过依赖与策略管理实现边缘自治（Edge Autonomy via Dependency and Policy Management）
- 可处置性（Disposability）
- 能力敏感（Capability-Sensitive）
- 数据持久化（Data Persistence）
- 指标 / 日志（Metrics / Logs）
- 边缘与节点的运维（Operations (of Edges and Nodes)）

> 💡 **译注**：这份清单里最能体现「边缘 ≠ 云」的是**边缘自治**与**能力敏感**两条。云上假设网络稳定、节点随时可重建、算力可弹性伸缩；边缘站点常常断网、设备型号碎片化、单节点还要同时跑采集与推理。所以「自治」要求边缘在失去控制面连接时仍能按本地策略独立运行，「能力敏感」要求应用在启动时探测本机实际具备的能力（GPU、传感器、存储介质），而不是假设自己跑在一个规格统一的集群里。这两条与云原生「声明期望状态、由控制面收敛」的默认思路是相反的：边缘必须先能自己活下去。

我们在 [Github](https://github.com/cncf/tag-runtime/issues/73) 上以及 KubeCon + CloudNativeCon North America 2023 上首次公开了 [Edge Native Design Behaviors Principles 白皮书](https://www.cncf.io/reports/edge-native-application-design-behaviors-whitepaper/)草案，并把社区反馈纳入了当前版本。我们希望你去读这份白皮书，把这些设计行为应用到边缘原生开发中，并把反馈分享给 [IOT EDGE 工作组](https://docs.google.com/document/d/1Yuwy9IO4X6XKq2wLW0pVZn5yHQxlyK7wdYBZBXRWiKI/edit#heading=h.x7eowycdcihh)。

---

## 总结

- **这是原则到行为的一次下沉**：2023 年的白皮书写「边缘原生应该具备什么性质」，这份补充文档写「开发时该做哪些具体决定」，7 类行为处在抽象原则与工程实践之间。
- **继承而非推翻**：边缘原生不另起一套方法论，而是在云原生（Twelve-Factor）之上按边缘特性做扩展，意味着已有的容器、声明式配置、可观测性工具链仍然可用。
- **最容易被忽略的是自治与能力敏感**：前者决定断网时应用是否还能工作，后者决定同一份镜像能否在异构设备上跑起来；二者都是「从云往边缘搬」时最先撞上的墙。
- **可处置性在边缘是硬约束**：边缘节点随时可能断电或被替换，应用要能无状态重启、数据要能明确区分「本地暂存」与「必须回传」。
- **注意本文只是目录**：7 条清单不含具体验收标准，真正的设计细节要读白皮书原文，并向工作组反馈实践中的偏差。
