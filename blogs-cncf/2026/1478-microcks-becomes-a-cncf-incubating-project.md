# Microcks 成为 CNCF 孵化项目

> 原文标题：Microcks becomes a CNCF incubating project
> 原文链接：https://www.cncf.io/blog/2026/05/07/microcks-becomes-a-cncf-incubating-project/
> 发布日期：2026-05-07
> 原文作者：Katie Gamanji（CNCF TOC）

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过，**Microcks 从 Sandbox 晋升为孵化项目**，成为又一个「API mock 与契约测试」方向的中立托管项目。
- 核心价值是「一份契约两种用途」：把既有的 OpenAPI、AsyncAPI、gRPC/Protobuf、GraphQL、Postman、SOAP/WSDL 文档直接变成可用的 mock 服务，同一份资产再驱动针对真实实现的一致性测试。
- 数据面：2025 年容器镜像下载量超过 **250 万次**（2024 年的三倍）；公开采用组织超过 **34 家**（2025 年新增 13 家）；主仓库 **1800 stars / 311 forks**。
- 社区健康度：GitHub 贡献者 **645 人**，最近一季度 **51 名**活跃贡献者、**57%** 的季度环比留存率；过去 12 个月平均每月 **288** 个新 PR，issue 平均 **11 天**解决、PR 合并前置时间 **6 天**。
- 关键版本与集成：核心平台已发布 **19** 个版本，当前稳定版 **1.14.0**；原生集成 Kubernetes 与 Helm，CI/CD 侧对接 Jenkins、GitHub Actions、Tekton，并与 Dapr、OpenTelemetry、Keycloak、AsyncAPI 打通。

## 导读

这是 CNCF 的项目晋级公告：2023 年 6 月 22 日进入 Sandbox 的 Microcks，在将近三年后进入孵化阶段。文章把「为什么需要它」讲得很清楚——微服务架构下每个服务都依赖其他服务，要做到隔离开发和测试，就必须能按契约模拟对端。除去 TOC 与维护者的表态，公告里有价值的是三组东西：增长数据、架构组件清单，以及接下来要做的方向（AI 与 MCP 模拟、AsyncAPI 工具链、更多 Testcontainers 语言）。

---

[CNCF 技术监督委员会](https://www.cncf.io/people/technical-oversight-committee/)（TOC）已投票通过，接受 [Microcks](https://microcks.io/) 成为 CNCF 孵化项目。

### 关于 Microcks

现代软件团队把应用构建成一组互相连接的 API 与微服务，而这种架构带来了一个显著挑战：当这么多服务彼此依赖时，你如何隔离地开发和测试其中某一个？Microcks 的解法是提供一个开源、云原生的 API mock 与测试平台。

借助 Microcks，团队可以把既有的 API 契约文档——无论是 OpenAPI 规范、AsyncAPI 规范、gRPC/Protobuf 定义、GraphQL schema、Postman collection 还是 SOAP/WSDL 项目——立刻变成可用的 mock 服务。随后，同一批资产还能用于针对真实实现做自动化的契约一致性测试。最终得到的是一套统一的多协议方案，同时覆盖同步的 REST/RPC API 与事件驱动的异步架构——正是这种组合让 Microcks 区别于范围更窄的工具。

下图是这一「一份契约、两种用途」的流程：

{{< figure src="/images/posts/cncf/1478-microcks-becomes-a-cncf-incubating-project/01-contract-flow.svg"
    caption="Microcks 把契约文档解析成 MockDefinition 后存入 Core Server；同步协议由 Core Server 直接 mock，事件驱动协议交给 Async Minion，同一份资产同时驱动一致性测试。" >}}

### Microcks 的关键里程碑与生态发展

Microcks 由 Laurent Broudoux 于 2015 年 2 月创建，是一个社区驱动的项目，贡献者与采用者遍布全球，包括金融机构（BNP Paribas、Société Générale、Lombard Odier）与技术/咨询公司（Deloitte、Amway、J.B. Hunt）。

自 2023 年 6 月 22 日加入 CNCF Sandbox 以来，Microcks 在采用度、贡献量、开发活跃度与生态覆盖上都有显著增长。

采用量大幅上升：2025 年容器镜像下载量超过 250 万次（是 2024 年总量的三倍）。超过 34 家组织公开采用 Microcks，其中仅 2025 年就新增 13 家。项目社区关注度高，主仓库有 1800 个 GitHub star 与 311 个 fork，文档流量也持续增长。

贡献者群体在扩张，GitHub 上累计 645 人。最近一个季度有 51 名活跃贡献者，季度环比留存率达 57%，评级为「优秀」。2025 年全年有 167 名活跃贡献者，代表 35 家组织。维护者现在包括来自 Yosemite Crew 与 AXA France 的 code owner，表明社区自主性在增强。

开发[健康度](https://insights.linuxfoundation.org/project/microcks?timeRange=past365days&start=2025-05-04&end=2026-05-04&auth=success)表现强劲：在过去 365 天中有 342 天处于活跃状态。12 个月平均每月新增 288 个 PR，issue 平均解决时间 11 天，PR 合并前置时间 6 天。核心平台已发布 19 个版本，当前稳定版为 1.14.0。

进入 Sandbox 之后，Microcks 深化了与 [Dapr](https://dapr.io/)、[OpenTelemetry](https://opentelemetry.io/)、[Keycloak](https://www.keycloak.org/) 和 [AsyncAPI](https://www.asyncapi.com/)（The Linux Foundation）等 CNCF 项目的集成。它与 [Kubernetes](https://kubernetes.io/) 和 [Helm](https://helm.sh/) 原生集成的部署方式，并通过 Jenkins、GitHub Actions 与 [Tekton](https://tekton.dev/) 接入 CI/CD。面向 Java、Node.js、Go、Python 与 .NET 的 Testcontainers 模块，让开发者可以在本地测试循环中直接嵌入 Microcks。

> 💡 **译注**：「一份契约两种用途」为什么关键？因为 mock 与契约测试如果各维护一套定义，两者必然漂移——mock 还停留在 v1 而测试已经按 v2 断言，这类不一致排查起来极贵。让 mock 服务和一致性测试共享同一份解析结果（MockDefinition），本质上是把「被测试对象的定义」变成单一事实源，mock 与断言由同一份数据派生，漂移在结构上就不可能发生。

### 维护者寄语

「十年前我们刚开始做 Microcks 时，想法很简单：开发者应该能够模拟任何 API 依赖，不管是什么协议，都不用写一行自定义代码。我们没有预料到的是，随着行业转向微服务、事件驱动架构，以及如今的 AI 驱动 API，这个问题会变得如此核心。进入 CNCF 孵化阶段，不只是对技术的认可，更是对塑造了它的社区的认可；645 名贡献者、34 家公开采用者，这些组织之所以回馈项目，是因为它们真的依赖它。我们感谢 CNCF 提供的中立、协作的家园，也对未来感到振奋：更深的 AsyncAPI 工具链集成、AI 与 MCP 模拟支持，以及继续让每一个构建在 Kubernetes 之上的团队都能轻松完成多协议 API 测试。」

—— **Laurent Broudoux**，Microcks 创建者与维护者

「『在一起更好』（better together）的原则从最初就定义了我们构建 Microcks 的方式：厂商中立的设计、集成开发者已经在用的工具，并由真正在生产中运行它的组织来塑造。仅 2025 年，就有 13 家以上组织加入我们的公开采用者名单，容器镜像下载量超过 250 万次。这种增长不只是数字：它反映了金融服务、云平台与企业软件领域的团队把 Microcks 放在其 API DevOps 工作流中心来信任。CNCF 孵化给了我们治理基础与社区触达，让我们能继续开放地构建。下一章——包括面向 AI agent 的智能 mock、MCP 协议支持，以及让契约测试成为每条 CI/CD 流水线的一等公民——我们很期待与社区一起书写。」

—— **Yacine Kheddache**，Microcks 维护者与社区负责人

### 来自 TOC 的支持

[CNCF 技术监督委员会](https://www.cncf.io/people/technical-oversight-committee/)（TOC）为云原生社区提供技术领导。它定义并维护基金会的技术愿景，批准新项目，并在各成熟度层级上引导项目。TOC 还负责在整体生态中对齐项目、制定跨领域标准与最佳实践，并与最终用户合作以确保长期可持续。按其章程，TOC 会在项目满足孵化要求、并继续向毕业推进的过程中进行评估与支持。

「Microcks 填补了一个任何在 Kubernetes 上构建分布式系统的团队都会立刻认出的缺口：当一切都依赖一切时，隔离地开发与测试服务有多难。在采用者中，Microcks 一再证明自己是唯一能在 Kubernetes 上原生、无厂商锁定地、跨 REST、GraphQL、AsyncAPI、gRPC 等多种规范大规模解决 API mock 问题的开源方案。Microcks 展现出的正是 CNCF 孵化所期望支持的那种投入、可持续的社区。我期待看到这个项目在生态内继续成长。」

—— **Katie Gamanji**，CNCF TOC Sponsor

### 主要组件

Microcks 由若干模块化组件构成：

- **Core Server**：Microcks 的主应用，用 Java/Spring Boot 构建，提供 API mock 引擎、Web UI 与 REST API。它摄入 API 契约文档并对外提供动态 mock 响应。
- **Async Minion**：轻量的伴随服务，处理事件驱动与异步协议（Apache Kafka、MQTT、AMQP、WebSocket、Google Pub/Sub 等），把 mock 能力扩展到 HTTP 之外。
- **Operator**：Kubernetes Operator，用于在 Kubernetes 环境中管理 Microcks 实例的生命周期与自动化部署，并提供部署 mock、执行测试的完整 GitOps 支持。
- **Helm Chart**：生产级 Helm chart，支持灵活、可配置的 Kubernetes 部署。
- **Testcontainers 库**：社区维护的 Java、Node.js、Go、Python 与 .NET 模块，让开发者可以把 Microcks 直接嵌入自动化测试。
- **CLI**：命令行工具，用于从 CI/CD 流水线触发 API 一致性测试，已集成 Jenkins、GitHub Actions、Tekton 等。

### 项目路线图

Microcks 团队聚焦于若干关键开发方向以增强平台。其中一个主题是与 AI 和模型上下文协议（Model Context Protocol，MCP）的集成，把 Microcks 定位为面向 AI 驱动 API 与 agent 的关键测试与模拟层。

Microcks 也在扩展对 AsyncAPI 生态的支持，特别是把 Kafka 契约测试纳入 AsyncAPI Generator 的验收测试基础设施。此外，维护者致力于在更多语言与框架上扩展 Testcontainers 生态。

在 2025 年 OpenTelemetry 集成的基础上，Microcks 将持续做可观测性增强。最后，未来工作还包括支持更多事件驱动协议，以及推进 JavaScript dispatcher 以实现更动态、更复杂的 mock 场景。

完整路线图维护在 <https://github.com/orgs/microcks/projects/1>。

作为 CNCF 托管项目，Microcks 属于一个与其技术利益一致的[中立](https://contribute.cncf.io/projects/best-practices/community/vendor-neutrality/)基金会，并隶属于更大的 Linux Foundation——后者提供治理、市场支持与社区外联。Microcks 加入了那些标准化云原生基础设施、增强可观测性、简化服务间通信的[孵化技术](https://landscape.cncf.io/?group=projects-and-products&view-mode=grid&project=incubating)。关于各成熟度层级的要求，请访问 [CNCF Graduation Criteria](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

*想进一步了解 Microcks，请访问* [*microcks.io*](https://microcks.io/)*、浏览* [*GitHub 仓库*](https://github.com/microcks/microcks)*，或在* [*Discord*](https://microcks.io/discord-invite/)* 上加入社区。*

---

## 总结

- **晋升的核心依据是可量化的社区健康度，而非单一功能**：342/365 天活跃、月均 288 个 PR、issue 11 天解决、57% 的贡献者季度留存，这几项组合起来才是 TOC 判断「可持续」的依据。
- **「多协议」是它区别于窄口径工具的真正差异点**：同时覆盖 REST/RPC 这类同步协议与 Kafka、MQTT 这类异步协议，意味着同一套契约资产能贯穿两种集成范式，而不必为事件驱动架构另找工具。
- **架构上是「一个核心 + 多个卫星」**：Core Server 管同步与 UI/API，Async Minion 管异步，Operator 管 K8s 生命周期，Testcontainers 库把能力塞进单元测试——按使用场景选组件，而不是全量部署。
- **孵化后的两个方向值得盯**：MCP 与 AI agent 模拟把它推进到「agent 依赖的外部 API 也要可 mock」这个新场景；AsyncAPI 侧的 Kafka 契约测试则是在补事件驱动生态的验收缺口。
- **对使用者的现实判断**：如果你的痛点集中在「联调阶段下游服务不可用」或「契约变更缺乏自动化验收」，它值得进入评估清单；如果只是需要一个静态 mock server，成本收益并不划算。
