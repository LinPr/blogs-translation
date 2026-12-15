# EMQ 与 ClickHouse：工业边缘的实时 AI 辅助分析

> 原文标题：EMQ and ClickHouse: Real-time, AI-assisted analytics at the industrial edge
> 原文链接：https://clickhouse.com/blog/emq-ai-assisted-analytics
> 发布日期：2026-07-30
> 原文作者：ClickHouse

---

## 核心要点

- EMQ 用 ClickHouse Cloud 支撑其 MQTT 工业 IoT 平台的实时分析，服务**超过 1000 家企业客户**、连接**超过 2.5 亿台设备**，客户包括 Geely、HPE、VMware、Verifone、SAIC Volkswagen、Lucid、Ericsson。
- 典型链路是**工业设备 → NeuronEX（南向协议归一化）→ EMQX → Kafka → ClickHouse Cloud**，即便跨公网也能做到**亚秒级**分析。
- EMQX 在 2024 年部署的集群做到 **1 亿并发连接、每秒 200 万条消息**，当时最多 **23 个节点**；近期把规模推到 **75 个节点**。
- 架构上用两类节点解耦：**core 节点**管会话状态，**replica 节点**负责横向扩容，这是「可以无限扩展」的前提。
- 借助 [ClickHouse MCP server](https://clickhouse.com/blog/integrating-clickhouse-mcp)，运维可以用自然语言问「机器为什么坏了」「延迟出在哪」，把 trace ID、向量检索和错误码查在同一个系统里完成。
- 下一步在探索把 MCP server proxy 装在 broker 上，让**装不了 MCP 的轻量设备也能获得 AI 能力**。

## 导读

这是一篇合作方技术分享，价值在于把「消息中间件 + 分析数据库」的分工讲清楚了。MQTT 的强项是**低延迟、高并发地把数据从边缘搬到云**，但它天生不擅长「查历史、做聚合、找规律」；ClickHouse 反过来，不做消息路由但能把沉淀下来的遥测和事务数据变成秒级可查的分析面。文章用 EMQ 自己的产品线（NeuronEX、EMQX、EMQX Cloud）串出一条完整链路，并给出了真实规模数字：1 亿并发连接、200 万 msg/s、75 节点。后半段是更有意思的部分——EMQ 想用 ClickHouse 同时替代时序库、关系库和向量库三套存储，靠 MCP 让 AI agent 直接在实时数据上做排查。对正在设计工业 IoT 数据栈的读者，这篇提供了一个「不要为每种查询各买一套数据库」的思路。

## 摘要

EMQ 用 ClickHouse Cloud 为其基于 MQTT 的工业 IoT 平台提供实时分析能力，服务超过 1000 家企业客户。一套以 ClickHouse 为核心的数据管道把边缘设备与云端看板连起来，支撑高吞吐导入和亚秒级查询。借助 ClickHouse MCP，EMQ 正在构建 AI 驱动的可观测性工具，帮助运维用自然语言排查问题、查询实时数据。

说到「工业 IoT」，你想到的是什么？大概是工厂里不停跳动的传感器、智能车辆的遥测、产线上机器发出的自动告警。但常常被忽略的，是让这一切运转起来的系统——那些在幕后支撑实时智能的消息中间件、数据管道和分析引擎。

十多年来，[EMQ](https://www.emqx.com/en) 一直处在这套基础设施的前沿。它的旅程始于 2013 年发布的 [EMQX](https://www.emqx.com/en/platform)——一个为低带宽、高并发环境设计的开源 MQTT broker。它很快成为全球最具扩展性的 MQTT 平台，在 IoT、IIoT 和车联网应用中广受信任。

此后 EMQ 成长为全球领先者，服务超过 1000 家企业客户，连接超过 2.5 亿台设备。它的技术支撑着从工厂设备、电网到自动驾驶车辆和机器人系统的各类场景，客户包括 Geely、HPE、VMware、Verifone、SAIC Volkswagen、Lucid 和 Ericsson。

随着 EMQ 的规模与覆盖面增长，对其平台的要求也在增长。客户不只是要在设备之间路由消息，他们需要理解这些消息意味着什么。他们要实时洞察、灵活分析，以及在数据到达的那一刻就采取行动的能力。这种从「连通」到「智能」的转变，要求新的东西。

今年早些时候，解决方案架构师 Cheng Sun 在东京的两场 ClickHouse meetup 上——[4 月](https://clickhouse.com/ja/videos/tokyo-meetup-EMQ-15apr25)和[6 月](https://clickhouse.com/ja/videos/tokyo-meetup-emq-29jul25)——分享了 [EMQ 如何与 ClickHouse 集成](https://clickhouse.com/docs/integrations/emqx)，从边缘到云端提供快速、灵活、端到端的可见性。从消息骨干到 AI 驱动的可观测层，他展示了当消息与分析不再是两套系统、而是同一个实时平台的一部分时，会是什么样子。

## 让 MQTT 在规模上工作

EMQ 的旗舰产品是一个叫 [EMQX](https://www.emqx.com/en) 的 MQTT broker。「Kafka 更侧重数据事务能力，我们侧重的是并行度与延迟，」Cheng 解释说。「我们的挑战是以最小延迟把数据从边缘送到云服务。」

[MQTT](https://en.wikipedia.org/wiki/MQTT) 是一个轻量协议，最初于 1999 年在 IBM 创建，2010 年公开。与采用点对点通信的 HTTP 不同，MQTT 在发布者和订阅者之间引入了一个 broker。「broker 的职责是正确路由消息，同时管理每条消息和每个连接的状态，」Cheng 说。

开发者还可以通过 MQTT 的 Quality of Service 设置微调消息投递。「level 0 可以用于轻量、不太重要的数据——发一次就完事，」Cheng 解释。「对关键数据，可以用 level 1 确保至少投递一次。根据需求，还可以用 level 2 确保只投递一次。」

这种灵活性，加上支持高并发环境的能力，是 MQTT 成为 IoT 与工业负载首选协议的重要原因。

但运行一个大规模 MQTT 集群是有挑战的，尤其是在状态管理上。每个连接都携带元数据：消息头、消息尾、发布者与订阅者之间的连接状态。「有大量数据需要被监控，」Cheng 说。「这就是为什么在集群内同步服务器之间的数据是个复杂挑战。」

EMQX 用一个包含两类节点的云架构解决它：管理会话状态的 **core 节点**，以及横向扩展处理能力的 **replica 节点**。「这让你可以构建一个能无限扩展的云环境，」Cheng 说。

2024 年，团队部署了一个能处理 1 亿并发连接的集群。「我们在这个云上实现了极高的吞吐，达到每秒 200 万条消息，」Cheng 说。「当时我们最多跑 23 个节点。最近我们已经能构建多达 75 个节点的大规模 IoT 云。」

{{< figure src="/images/posts/clickhouse/blog-0453-emq-ai-assisted-analytics/01-flow.svg" caption="EMQ 的数据链路：NeuronEX 在边缘把 OPC-UA / Modbus 等南向协议归一化，经 MQTT 交给 EMQX，再由 sink 与 Kafka 送入 ClickHouse Cloud 做实时聚合。" >}}

## 用 ClickHouse 做实时分析

要把原始设备数据变成实时洞察，EMQ 需要一个能支撑高导入速率、低延迟查询，并且广泛兼容工业协议与现代分析工具的方案。为此他们选择了 [ClickHouse Cloud](https://clickhouse.com/cloud)。

![EMQ 基于 ClickHouse 的分析架构把边缘设备连到云端看板](https://clickhouse.com/uploads/User_Story_EMQ_Issue_1209_2_8bbcc13f2d.png)

*EMQ 基于 ClickHouse 的分析架构把边缘设备连到云端看板。*

ClickHouse 处在 EMQ 分析栈的核心，从导入到可视化都在驱动。它从多种来源拉数据，包括 Postgres、MySQL 这类关系数据库，Kafka 这类流式系统，以及 EMQX 这类工业 broker。

在一条典型的数据流里，工业设备通过南向协议把遥测发给 [NeuronEX](https://www.emqx.com/en/products/neuronex)——EMQ 用于数据归一化的边缘网关。数据从那里经 MQTT 到 EMQX，再经 Kafka 最终进入 ClickHouse Cloud。「用这种架构，你可以把数据从边缘一路连到数据库，」Cheng 说，并指出这套设置即便跨公网也能提供亚秒级分析。

![从边缘设备到 ClickHouse 分析平台的端到端数据管道](https://clickhouse.com/uploads/User_Story_EMQ_Issue_1209_1_d6d2b3001b.png)

*从边缘设备到 ClickHouse 驱动的分析平台的端到端数据管道。*

数据一旦进入 ClickHouse，就立即可供快速查询。[dictionaries](https://clickhouse.com/docs/sql-reference/dictionaries)、[projections](https://clickhouse.com/docs/sql-reference/statements/alter/projection) 和[物化视图](https://clickhouse.com/docs/materialized-views)这类特性可以加速访问并降低资源消耗。工程师可以用 Grafana、Power BI 或 Tableau 之类的工具探索数据，也可以直接用 Python、Java、Rust 或 Go 操作。ClickHouse 还能与 [S3](https://clickhouse.com/docs/integrations/s3)、[Delta Lake](https://clickhouse.com/docs/integrations/deltalake) 这类外部数据湖集成，从而很容易把实时流与历史数据结合起来。

在 4 月的 meetup 上，Cheng 做了一个用 Python 生成模拟工厂数据的实时演示。OPC-UA 设备产生温度和湿度这类传感器读数，Modbus 设备则发送产量和错误码之类的内容。数据用 NeuronEX 归一化，然后经 MQTT 流到 EMQX。EMQX 的 sink 功能再用 SQL 配置的管道把它路由进 ClickHouse。

导入之后，数据立即可供查询和可视化。Cheng 重点介绍了 ClickHouse 的 [AI 辅助查询构建器](https://clickhouse.com/docs/use-cases/AI/ai-powered-sql-generation)，它能把自然语言提示翻译成 SQL。「我觉得 ClickHouse 提供的 AI 功能非常易用，」他说。「AI 能在一句话之内完成分析并立即生成 SQL 语句，让你实时检查数据。」

他还展示了 ClickHouse Cloud 内置的[看板](https://clickhouse.com/docs/cloud/manage/dashboards)，把刷新间隔设为 10 秒来展示最新数据。「你能立刻看到产量、缺陷数等等——全都是实时的，」他说。

## 用 ClickHouse MCP 把 AI 带到边缘

（原文此处内嵌 7 月 meetup 的演讲视频，可在 [YouTube](https://www.youtube.com/embed/eY_kVWsOlOk) 观看。）

在 7 月的 meetup 上，Cheng 分享了 EMQ 如何持续扩大对 ClickHouse AI 特性的使用，为工业 IoT 环境构建实时、AI 驱动的分析工具。要做到这一点，他们先得解决制造业客户面临的三个核心难题。

第一个是管理差异化边缘设备的复杂度。「设备类型和生产现场那么多，」Cheng 说，「管理就变得很复杂。」

第二个是跟踪消息延迟。「我们没法跟踪每一条消息的延迟，」他解释。「我们只能监控平均延迟，或者部分消息的延迟。」

第三个是在架构北向（也就是面向云端的一侧）摆弄多个数据库。「我们需要一个时序数据库存每条消息，一个关系数据库存设备详细信息，还需要一个向量数据库记录内部知识。」

用 Cheng 的话说，团队的目标是「把 ClickHouse 当作统一数据平台，把三种数据库的功能合而为一」。

于是他们转向了 [ClickHouse MCP server](https://clickhouse.com/blog/integrating-clickhouse-mcp)。MCP（Model Context Protocol）是一个新的开放协议，设计目标是让 AI agent 通过自然语言与第三方系统（例如数据库、API、工具）交互。每个系统被包装成一个 MCP server，使开发者能用 AI 增强的工作流去追踪、调试、查询和分析事件。对 EMQ 来说，这意味着运维可以问「机器为什么坏了？」或「延迟出在哪里？」，然后基于 ClickHouse 里的实时数据得到答案。

在演示中，Cheng 展示了 MCP 如何实现实时可观测性、高级分析和 AI 驱动的排查。借助 trace ID 和向量检索，运维可以立刻定位机器错误的来源、取回关联的错误码、查到相关解决方案，全部在同一个系统里完成。「用 MCP，你可以做非常复杂的分析、监控数据，并做细粒度控制，」Cheng 说。「借此你可以实时发现延迟变化和错误。」

他还演示了新的开发者工具：模拟传感器数据、生成 schema 建议，以及用 LLM 自动配置 EMQX 规则引擎。「我不太擅长 SQL，」Cheng 承认，「所以有这类功能真的很有帮助。」

系统能在大规模上流式处理数据，即便轻量级边缘硬件也能把数据送进云端看板，获得跨集群的可见性。为了支持更受限的环境，团队正在研究把 MCP 与 MQTT 集成的方式。「因为很难在各种轻量设备上安装 MCP，我们正在探索新方法，」Cheng 说。「把 MCP server proxy 装在 broker 上，就能给即便是传统的标准设备也加上 AI 能力。所有设备都能被 AI 增强。」

> 💡 **译注**：为什么「把 MCP proxy 放在 broker 上」是这类工业场景的关键设计？工业现场的 PLC、老式仪表、专用网关往往固件冻结、算力只有几十 MB 内存，不可能跑一个 MCP server 进程，但它们都能说 MQTT。把 MCP 的翻译层上移到 broker，等于用「协议适配」换掉了「设备升级」：broker 已经持有每个 topic 的会话与元数据，天然知道「谁在发什么」，因此可以代设备响应 agent 的查询、代 agent 下发指令。这样 AI 能力的接入点从 N 台设备收敛到 1 个集群入口，既避免了对现场设备的大规模改造，也让权限与审计有统一的落点。

## 为未来的工厂供能

EMQ 对 ClickHouse 的集成——从实时管道到 ClickHouse MCP 驱动的 AI 可观测性——展示了工业 IoT 基础设施已经走了多远。企业不再需要为消息、存储和分析分别拼接不同系统，而是可以构建一套从第一天起就快速、灵活、AI-ready 的统一栈。

通过让数据更容易被查询、监控和行动，EMQ 正在帮助客户运行更聪明、响应更快的运营。而凭借 EMQX 与 ClickHouse 之间的无缝集成，加上 MCP 这类 AI 特性，ClickHouse 正迅速成为未来智能化、数据驱动工厂的首选平台。

了解更多 [EMQX 如何与 ClickHouse 集成](https://clickhouse.com/docs/integrations/emqx)，并免费试用 [EMQX Cloud](https://www.emqx.com/en/try) 和 [ClickHouse Cloud](https://clickhouse.com/cloud)。

---

## 立即上手

想看看 ClickHouse 在你的数据上跑得怎么样？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1446-get-started-today-sign-up&utm_blogctaid=1446)

---

## 总结

- **MQTT 与 ClickHouse 是互补而非竞争。** EMQX 的 KPI 是延迟与并发（1 亿连接、200 万 msg/s），ClickHouse 的 KPI 是扫描与聚合。把「搬数据」和「算数据」拆到两套系统，各自都能选到最合适的引擎。
- **core / replica 两类节点是 EMQX 能「无限扩展」的结构性原因。** 会话状态必须强一致，所以收敛到 core 节点；吞吐可以无状态复制，所以交给 replica 横向扩。这个划分方式值得对照 ClickHouse 的 shared-nothing 与 Cloud 的存储计算分离来看。
- **为什么要给消息链路加 Kafka。** 演示里的路径是 EMQX → Kafka → ClickHouse，Kafka 在这里不是多余的：它把「设备侧突发流量」与「ClickHouse 的写入批次」解耦，也让同一份遥测能被多个下游消费。
- **一次 ClickHouse 顶三套库的诱惑与边界。** EMQ 想用它同时做时序、关系明细和向量检索；这在「数据量不大、延迟要求不高」时成立，但向量检索的召回质量与专用向量库仍有差距，实际选型要按查询形态拆开验证。
- **AI 能力的接入点比模型本身更重要。** 把 MCP proxy 放在 broker 而不是设备上，是让老设备也能被 agent 查询的关键一步——工程现实里，「能不能不动现场设备」往往决定项目能不能落地。
