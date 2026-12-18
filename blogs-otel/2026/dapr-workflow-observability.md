# 提升 Dapr 中的异步工作流可观测性

> 原文标题：Improving Async Workflow Observability in Dapr
> 原文链接：https://opentelemetry.io/blog/2026/dapr-workflow-observability/
> 发布日期：文中未注明

---

## 核心要点

- 结果是 Jaeger 中显示单一连续 trace，工作流生命周期清晰可见
- Pub/Sub：发布订阅消息
- 支持长时间运行（秒到小时）
- Workflow：长时间运行的编排
- State Management：状态存储抽象

## 导读

本文讲述了云原生社区各方的贡献者如何协作增强 [Dapr](https://dapr.io/) 的 OpenTelemetry 集成，特别是在异步工作流方面。文章还重点介绍了使用 [OpenTelemetry Weaver](https://github.com/open-telemetry/weaver) 将 Dapr 与 OpenTelemetry 语义约定对齐的持续努力，并探讨了这种合作如何为其他 CNCF 项目提供有益的范例。这些工作都不是从正式倡议开始的，而是在讨论、实验和让遥测更易理解、更一致的共同目标中逐步形成。（全文分 8 个小节展开。）

---

> 💡 **译注**：Dapr 是一个可移植的、事件驱动的运行时，用于在云和边缘环境中构建微服务。工作流编排（workflow orchestration）指协调多个服务或任务执行的逻辑。OpenTelemetry Weaver 是一个用于管理语义约定的工具，支持以机器可读格式定义和生成约定代码。

## 在复杂编排中传播 trace 的挑战

[Dapr 的工作流引擎](https://docs.dapr.io/developing-applications/building-blocks/workflow/workflow-overview/)提供了一种实现长时间运行的同步和异步编排的直接方式。工作流编排运行在 Dapr sidecar 中，而工作流和活动代码运行在使用 Dapr SDK 的应用中。它们之间的通信通过一个长期 gRPC 流进行。

这很高效，但使得 W3C trace context 传播变得困难。HTTP 和 unary gRPC 调用自然地随每个请求携带 traceparent 和 tracestate 头。长期流则不然。一旦流打开，工作流步骤无法附加新的元数据。这意味着工作流引擎可能在 sidecar 内部创建具有正确上下文的 span，但活动消息到达应用时没有父上下文。活动中的出站调用随后创建自己的 trace。

结果是碎片化：工作流 span、活动 span 和用户级 span 出现在追踪后端中，但它们不形成一个连贯的层级结构。

![Dapr 工作流 gRPC 流](https://opentelemetry.io/blog/2026/dapr-workflow-observability/dapr-workflow.png)

此图说明了问题：即使工作流引擎在产生 span，上下文在 gRPC 流边界处断开，因此活动代码无法将自己附加到工作流的 trace 上。

> 💡 **译注**：W3C trace context 是 W3C 标准化的分布式追踪上下文格式，通过 traceparent 和 tracestate 两个头部在请求间传递追踪信息。sidecar 是与主应用容器同在一个 Pod 中运行的辅助容器，在 Dapr 中负责提供运行时能力。

## 典型工作流编排的复杂性

工作流表面上看起来简单，但一旦开始追踪它，涉及的组件数量就显而易见了。工作流不是一个单一的请求。它是一个由决策和状态转换组成的长时间运行的序列，每个决策和转换可能与不同的下游系统交互。其中一些交互是同步的，例如当活动调用外部服务并等待结果时。其他是异步的，如调度工作、等待外部信号或暂停直到定时器触发。这些差异很重要，因为它们改变了请求在系统中的流动方式，也塑造了 trace 应有的样子。

每个工作流还携带自己的身份。工作流实例 ID 在概念上将所有步骤联系在一起，即使它们在时间上是分开的。一个工作流可能运行几秒或几小时。它可能在失败后重新水合（rehydrate），或在服务器重启后恢复。持久化执行（durable execution）意味着工作流引擎持久化状态、重放事件，并在外部条件变化时推进工作流。从追踪的角度看，这与普通请求或后台任务非常不同。单个工作流执行可以跨越许多网络调用、等待期、重试和部分进展。

因此，追踪工作流意味着既要捕获立即执行的同步调用，也要捕获工作流引擎调度或恢复工作的异步边界。这意味着将一个进程中运行的用户代码与另一个进程中运行的编排逻辑关联起来。还意味着在持久化边界之间保持上下文完整，使 trace 反映工作流的实际生命周期，而不是一系列孤立的操作。

这些特性使工作流追踪充满挑战，也使其极具价值。当 trace 准确表示编排时，它就成为理解工作流如何随时间运行及其步骤如何相互影响的强大工具。

## 跨工作流边界恢复上下文

解决这一问题需要在多个仓库中协调变更。第一步是让 [durabletask-go](https://github.com/dapr/durabletask-go)（一个用于跟踪工作流编排的库）在发送活动消息之前将 W3C 上下文序列化到消息中。

通过将 [traceparent 和 tracestate 直接嵌入](https://github.com/dapr/durabletask-go/pull/57)活动消息中，工作流引擎可以在不依赖每条消息 gRPC 元数据的情况下传播上下文。

在应用端，[durabletask-java SDK](https://github.com/dapr/durabletask-java/pull/46) 已更新为读取此上下文，并在运行活动代码之前恢复它。可以在[探索性分支](https://github.com/kaspernissen/pizza/tree/agentic-workflows)中查看实现。

在应用中恢复上下文后，OpenTelemetry 的 Java 自动插桩即可生效。因为 OpenTelemetry Java agent 能看到有效的父上下文，它可以自动插桩出站 HTTP 调用和其他操作。无需修改应用代码。

OpenTelemetry Operator 在这些实验中发挥了重要作用，它自动将 Java agent 注入工作流应用容器中。这使我们能专注于理解和改进上下文传播，而无需手动配置插桩。

最后，Dapr 运行时经过改进，优先确保工作流 span 之间清晰的父子关系，目标是提升开发者体验的清晰度。仍需进一步工作来评估 span links 是否能更好地表示某些异步关系。

## Jaeger 中的新图景

当这些部分就位后，在 Jaeger 中查看时改进非常明显。此前，入站请求、工作流编排器和每个活动的出站调用显示为独立的 trace。

变更后，Jaeger 瀑布图显示了一个单一、连续的 trace。入站请求 span 位于顶部。工作流编排器 span 出现在其下方。每个活动嵌套在工作流 span 下。出站调用出现在相应活动之下。

工作流最终呈现为一个连贯的生命周期。

![Jaeger trace](https://opentelemetry.io/blog/2026/dapr-workflow-observability/jaeger.jpg)

连续的瀑布图不仅使工作流的结构清晰，也使其节奏易于理解。等待期、重试、状态转换和长时间运行的操作都出现在它们应在的位置。

## 从 trace 连续性到语义对齐

当 Dapr 工作流产生完整 trace 后，新问题出现了：这些 span 应该表示什么？应如何命名？Dapr 与许多组件交互，如定时器、状态存储、发布/订阅代理、绑定、密钥和配置 API。没有稳定的语义，不同的 SDK 或运行时组件可能以不同方式表示类似操作。

为此，Dapr 正在采用 OpenTelemetry Weaver，该工具允许项目以机器可读格式存储语义约定。[这个初始 PR](https://github.com/dapr/dapr/pull/9213) 将 Weaver 引入 Dapr。

Weaver 为 Dapr 提供了一个统一定义工作流、状态交互、组件调用、发布/订阅交付等遥测属性的地方。这有助于统一 SDK 间的行为，并将 Dapr 与更广泛的 OpenTelemetry 语义模型对齐。这只是采用的开始，对齐 Dapr 其余交互方面仍有工作要做。

## 更好地建模异步行为

在审查改进后的工作流 trace 时，我们也开始探索 Dapr 如何使用 span kind 更好地表示异步执行。从历史上看，工作流引擎几乎将所有与工作流相关的 span 作为 client span 发出。这反映了引擎在调用操作的事实，但没有清楚表达调度工作与实际运行工作之间的区别。一旦工作流 trace 形成连续、可读的层级结构，这一区别就变得更加重要。

在异步系统中，producer 语义在调度工作时通常提供更清晰的信号，而 consumer 语义可以表示工作执行的节点。活动代码内部的出站调用仍然是 client span，内部工作流转换仍为 internal span。这种方式可以帮助追踪工具更自然地传达工作流行为。

这些变更目前还不是 Dapr 的一部分。这是由追踪改进引发的早期探索，是我们已开始与 Dapr 维护者讨论的方向。目标不是重新设计 Dapr 的遥测，而是开始塑造一个更准确反映异步行为并与 OpenTelemetry 语义指导对齐的模型。我们预计这项工作会随着更多贡献者的参与而协作演进。

## 为什么这项工作对整个云原生生态很重要

虽然这次合作聚焦于 Dapr，但底层挑战存在于许多云原生项目中。代理、服务网格、事件路由器、工作流引擎和控制器经常面对类似问题：如何通过 sidecar 或非 HTTP 路径传播 W3C 上下文，如何定义语义约定，如何建模异步行为，以及如何确保 SDK 保持一致。

跨项目协作有助于解决这些问题。Linkerd 和 Traefik 也经历了类似的改进工作。每个与 OpenTelemetry 语义对齐的新项目都改善了依赖来自多个组件信号的运维者的整体体验。

## 展望未来

随着 OpenTelemetry 在 CNCF 生态中的采用不断增加，或许是在 OpenTelemetry 社区中就如何最好地支持项目维护者展开更广泛讨论的时候了。许多人希望改进遥测但不确定从何处开始。其他人需要关于 span kind、采用 Weaver 或建模异步操作等主题的指导。

这种讨论不需要从正式工作组开始。即使是一个非正式的空间也可以帮助项目比较方法、分享最佳实践，避免重复解决已在其他地方解决的模式。Dapr 与 OpenTelemetry 贡献者之间的合作展示了社区协作能走多远。

如果你维护或贡献 CNCF 项目并希望加强其 OpenTelemetry 集成，我们邀请你加入对话。共享遥测有助于创建更可预测、更易解读、更易运维的分布式系统。

---

## 总结

**关键结论**

- 结果是 Jaeger 中显示单一连续 trace，工作流生命周期清晰可见
- Pub/Sub：发布订阅消息
- 支持长时间运行（秒到小时）

**行文脉络**

- 在复杂编排中传播 trace 的挑战
- 典型工作流编排的复杂性
- 跨工作流边界恢复上下文
- Jaeger 中的新图景
- 从 trace 连续性到语义对齐
- 更好地建模异步行为
- 为什么这项工作对整个云原生生态很重要
- 展望未来

*（本段由正文结构与核心要点自动整理。）*
