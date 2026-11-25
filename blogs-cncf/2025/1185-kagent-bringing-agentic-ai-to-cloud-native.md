# Kagent：把 Agentic AI 带进云原生

> 原文标题：Kagent: Bringing Agentic AI to Cloud Native
> 原文链接：https://www.cncf.io/blog/2025/04/15/kagent-bringing-agentic-ai-to-cloud-native/
> 发布日期：2025-04-15

---

## 核心要点

- kagent 是面向 DevOps 与平台工程师的**开源编程框架**，目标不是聊天，而是让 AI agent 在 Kubernetes 里执行配置、排障、部署、可观测性与安全等云原生任务。
- 架构分三层：**Tools / Agents / Framework**——Tools 是 agent 可调用的预定义函数（如查 Pod 日志、查库、调外部 API），Agents 负责规划与执行，Framework 负责用 UI 或声明式方式把它们跑起来。
- 工具侧已覆盖 **Kubernetes、Prometheus、Istio、Argo** 四个生态，并支持把 Model Context Protocol（MCP）server 直接接成 tool，或自建 tool。
- 底层基于 Microsoft 的 **AutoGen** 开源框架，因此多 agent 协作与任务分解能力继承自 AutoGen 的范式。
- 定位是「可共享的 agent 目录」：不同用户面对的问题不同，框架刻意做成可扩展，让平台团队和工具作者各写各的 agent 再互相复用。

## 导读

平台工程里最费人的从来不是写 YAML，而是「这条链路到底断在哪一跳」「这个告警条件满足时怎么自动生成报告」「新版本怎么按 Argo Rollouts 灰度」这类跨项目、跨系统的组合问题——答案散在四五个 CNCF 项目的文档里，只有团队里那两三个资深工程师记得全。Kagent 的出发点就是把这类隐性知识固化成可执行的 agent：把「查日志、查指标、查拓扑」这些动作做成 tool，把「先看什么、再看什么」的推理过程写进 agent，让它在 Kubernetes 里跑起来。这篇文章是 kagent 项目的官方介绍，篇幅不长，但把三层架构和四个内置工具面讲清楚了，适合作为理解「云原生 agent 该长什么样」的入门材料。读完你会知道 agentic AI 与普通 chat bot 的边界在哪，以及为什么 kagent 把自己定义成可扩展的框架而不是一堆固定功能。

---

*用 AI agent 解决云原生运维挑战*

糟糕！你的应用访问不通，而且中间隔了好几跳连接——你怎么定位到底断在哪一环？当 Prometheus 里的某些条件被满足时，你怎么自动生成一条告警或一份 bug 报告？你要上线应用的新版本——怎么用 Argo Rollouts 做渐进式发布？当应用规模超出单个集群或单朵云时，你怎么安全地启用零信任网络安全？云原生生态里有这么多项目，你怎么搞清楚哪些适合你的需求，并把它们用正确的配置管理方式叠起来？

听着耳熟吗？作为云网络、安全与可靠性领域的从业者，我们经常从使用 Kubernetes、Envoy、Istio、Prometheus、Argo 这些 CNCF 项目的平台工程师和 DevOps 工程师那里听到这些问题。我们的客户侧工程师通常能独立解决这些问题，但有时也需要拉内部的其他专家或专项人员进来。

随着我们不断扩张、服务越来越多的客户，我们开始自问：怎样才能更高效地利用内部的专业知识？能不能「克隆」我们最顶尖的专家来协助处理这些问题？于是我们有了一个**灵光一现**的时刻——为什么不构建 **AI agent** 来处理常见的挑战、支撑我们的工程师和客户？为什么不建立一个云原生生态的 AI agent 目录，让每个人都能运行、构建和分享 AI 驱动的解决方案？

## kagent 是什么？

你大概用过 ChatGPT，那是一个用自然语言作答的 AI 聊天机器人。而 **Agentic AI** 超越了简单的对话交互——它用高级推理与迭代式规划，自主解决复杂的、非确定性的多步问题，把洞察转成可提升生产力的行动。

如果把 agentic AI 应用到云原生工程师日常面对的运维挑战上会怎样？**kagent** 就是为此而生。

kagent 是一个**开源编程框架**，为 DevOps 工程师与平台工程师设计，用来在 Kubernetes 里运行 AI agent。它帮助工程师构建强力的内部平台，去处理配置、故障排查、复杂部署场景、可观测性流水线与仪表盘、以及安全地启用网络安全（比如 mTLS、认证/授权变更等）这类云原生任务。考虑到不同用户面对的问题各不相同，我们把 kagent 设计成可扩展的——让 DevOps 工程师、平台团队和工具开发人员能够创建并分享自己的 AI agent。

kagent 构建在 Microsoft 的 [AutoGen](https://www.microsoft.com/en-us/research/project/autogen/) 开源框架之上，为云原生环境中的 AI 驱动方案提供了坚实的基础。

## kagent 的架构

kagent 建立在三个关键层上：**Tools、Agents 和 Framework**。

- **Tools**：AI agent 可以使用的预定义函数，比如发邮件、查数据库、展示 Pod 日志、调用外部 API。用户可以把 Model Context Protocol（[MCP](https://modelcontextprotocol.io/introduction)）server 接进来当工具，也可以自建工具。
- **Agents**：能够规划、执行任务、分析结果并持续改进结果的自治系统。Agent 使用一个或多个工具来达成目标。
- **Framework**：一个简单的接口，让你通过 UI 或声明式方式运行 agent。框架完全可扩展，用户可以开发新的工具或 agent，也可以扩展框架本身。

下图示意这三层的依赖关系：

{{< figure src="/images/posts/cncf/1185-kagent-bringing-agentic-ai-to-cloud-native/01-layers.svg"
    caption="kagent 的三层结构：Framework 负责运行与声明式编排，Agents 负责规划与执行，Tools 落到底层的 Kubernetes / Prometheus / Istio / Argo 操作。" >}}

> 💡 **译注**：为什么 agent 框架要强调「Tools 可扩展」而不是「功能齐全」？因为云原生运维的动作天然是发散的——查 Pod 日志、查 Prometheus 指标、读 Istio 的 mTLS 配置、触发 Argo 的一次 rollback，每个动作对应一个 API、一套鉴权。如果把这些动作硬编码进产品，agent 能解决的问题就被产品路线图锁死了；把动作抽象成 tool 并把 tool 的接入方式开放（本例中是 MCP），agent 的能力上限就取决于社区往目录里放了多少 tool。这也是 kagent 强调「agent 目录」而不是「功能列表」的原因。

基于我们的经验，我们已经构建了与 **Kubernetes**、**Prometheus**、**Istio**、**Argo** 交互的工具，以及能够自主解决一些最常见云原生问题的 AI agent。

## 加入 kagent 社区

如果你是**平台工程师或 DevOps 工程师**，并且「用 AI agent 解决云原生运维挑战」这件事让你兴奋；或者你是**开发者或 CNCF 项目维护者**，有兴趣构建 AI agent 来丰富我们的生态——我们非常乐意与你合作！

来我们的[网站](https://kagent.io/)和 [GitHub 仓库](https://github.com/kagent-dev/kagent/)看看。按照入门指南在你自己的 Kubernetes 集群里试试这些 AI agent，并贡献你自己的 agent 和工具来扩展云原生 AI 生态。欢迎加入 [CNCF Slack](https://communityinviter.com/apps/cloud-native/cncf) 上的 #kagent 频道参与讨论——我们很想听听你的想法！

让我们一起构建 AI agent 的未来，共同解决云原生运维挑战。

## 总结

- **它是什么**：kagent 不是又一个 Kubernetes 聊天助手，而是一个把「agent + tool」模式落进集群的运行框架，动作最终会落到真实的 Kubernetes API、Prometheus 查询和 Istio 配置上。
- **三层各管什么**：Tools 提供原子能力（每个 tool 对应一次真实的 API 调用与一份鉴权），Agents 负责多步推理与选 tool，Framework 负责调度执行与声明式描述——排障出问题时可以按这三层定位。
- **为什么基于 AutoGen**：多 agent 协作、任务分解、结果回灌这套范式 AutoGen 已经铺好路，kagent 补的是云原生侧的 tool 与运行环境，这样团队不用自己从头造 agent 编排逻辑。
- **适用边界**：文章里举的问题（跨集群连通性定位、Prometheus 驱动的告警生成、Argo Rollouts 灰度、mTLS 与零信任启用）都是**多项目组合型**任务，单一工具解决不了才轮到 agent；如果你只是要「把 YAML 写对」，用不着这一层。
- **落地前提**：agent 一旦能改配置，权限边界就成了第一问题——tool 用谁的 ServiceAccount、哪些动作允许自动执行、失败怎么回滚，这些必须在接 agent 之前定好。
- **一句话**：kagent 试图把资深平台工程师的排障套路固化成可共享、可执行的 agent，把「问人」变成「调用目录」。
