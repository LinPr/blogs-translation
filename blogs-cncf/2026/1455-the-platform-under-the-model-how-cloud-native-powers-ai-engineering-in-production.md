# 模型之下的平台：云原生如何支撑生产环境的 AI 工程

> 原文标题：The platform under the model: How cloud native powers AI engineering in production
> 原文链接：https://www.cncf.io/blog/2026/03/26/the-platform-under-the-model-how-cloud-native-powers-ai-engineering-in-production/
> 发布日期：2026-03-26
> 原文作者：Max Körbächer（CNCF Ambassador）

---

## 核心要点

- 生产级 AI 的瓶颈已经不在模型，而在**调度、路由、可观测性、策略与发布**这些基础设施问题上，它们与云原生能力高度重合。
- **DRA（Dynamic Resource Allocation）在 Kubernetes 1.34 达到 GA**，用 CEL 过滤与声明式 ResourceClaims 取代 device plugin 的粗粒度 GPU 分配。
- **Gateway API Inference Extension 已 GA**，可按模型名、LoRA adapter 与端点健康度路由推理流量，让多个 GenAI 工作负载共享模型服务器池以提升利用率、减少所需加速卡。
- 2025 CNCF 年度调研显示 **82%** 的容器用户在生产中运行 Kubernetes；但**只有 41%** 的专业 AI 开发者自我认同为云原生开发者。
- 同一份调研指出，云原生采用的首要障碍已从技术转为**文化**（团队动态与领导层对齐），这本身是技术成熟的信号。

## 导读

这篇文章要回答的是一个被反复问到的问题：AI 应用跑起来了，但从「模型能跑」到「系统可靠」中间那一段路该怎么走。作者是 CNCF Ambassador，他没有讲模型或提示词，而是把 AI 工程拆成六个基础设施问题——编排调度、推理路由、可观测性、ML 工作流、策略安全、GitOps 发布——再逐个对应到 CNCF 生态里已经存在的项目。文章还给两组人（想上 Kubernetes 的 AI 工程师、要接 AI 负载的平台工程师）分别写了入门建议。核心判断是：平台决定创新能否可靠到达用户。

---

AI 工作负载正越来越多地在生产环境的 Kubernetes 上运行，但对许多团队来说，从「模型能跑」到「系统可靠」之间的路径依然模糊。云原生生态——它的项目、模式与社区——提供了一组持续增长的构件，帮助团队跨接这两个世界。

## 从模型到系统

AI 工程（AI Engineering）是一门以 AI 模型为组件、构建可靠的生产级系统的学科。它超越了模型训练与提示词设计，进入那些跑大规模推理的团队都会认出的运维难题：以低延迟与高可用服务模型、高效调度 GPU 与加速器资源、在传统基础设施指标之外观测 token 吞吐与成本、安全地管理模型版本与发布、以及在多租户环境中执行治理与访问策略。

这些都是基础设施问题，而它们与云原生生态多年来积累的能力高度吻合。

## 面向（生成式）AI 的云原生技术栈

如果你是一名平台工程师或 SRE，被要求支持 AI 工作负载，好消息是：你需要的东西大部分已经存在于 CNCF 全景图里。

**编排与调度**：Kubernetes 是 AI 推理与训练所需的编排层。[2025 CNCF 年度调研](https://www.cncf.io/wp-content/uploads/2026/01/CNCF_Annual_Survey_Report_final.pdf)发现，82% 的容器用户在生产中运行 Kubernetes，而这个平台早已远远超出无状态 Web 服务的范畴。一个关键进展是 [Dynamic Resource Allocation（DRA）](https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/)，它在 Kubernetes 1.34 达到 GA。DRA 用基于 CEL 的过滤与声明式 ResourceClaims 实现了细粒度、拓扑感知的 GPU 调度，取代了 device plugin 的局限。对于管理 GPU 集群的团队来说，DRA 是一次显著的进步。

**推理路由与负载均衡**：[Gateway API Inference Extension](https://github.com/kubernetes-sigs/gateway-api-inference-extension)（Inference Gateway）已 GA，它提供 Kubernetes 原生 API，可按模型名、LoRA adapter 与端点健康度路由推理流量。这让平台团队能够在共享的模型服务器池上服务多个 GenAI 工作负载，从而提升利用率、减少所需加速卡数量。在此之上，新成立的 [WG AI Gateway](https://www.kubernetes.dev/blog/2026/03/09/announcing-ai-gateway-wg/) 正在制定 AI 专属网络能力的标准：基于 token 的限流、语义路由、用于提示词过滤的载荷处理，以及检索增强生成的集成模式。

下图把这套栈按调用方向串起来，可以看到每一层对应的是哪一类工程问题：

{{< figure src="/images/posts/cncf/1455-the-platform-under-the-model-how-cloud-native-powers-ai-engineering-in-production/01-ai-stack.svg"
    caption="从请求到模型：网关按模型名与端点健康度选路，DRA 决定 Pod 落在哪张 GPU 上，工作负载层由 Kubeflow 与 Kueue 编排，观测与策略横切所有层。" >}}

**可观测性**：OpenTelemetry 与 Prometheus 依然是核心。AI 工作负载引入了新指标：每秒 token 数、首 token 延迟（time to first token）、队列深度、缓存命中率。它们都需要与传统基础设施遥测共存。[inference-perf](https://github.com/kubernetes-sigs/inference-perf) 基准测试工具是某项指标标准化工作的一部分，它报告关键的 LLM 性能指标，并与 Prometheus 集成，从而在各个模型服务器之间提供一致的测量框架。

> 💡 **译注**：为什么 AI 负载的可观测性不等于「再加几个面板」？因为原有的黄金信号在这里会失真：CPU 使用率高的推理 Pod 可能只是在做批处理预热，而 CPU 使用率低的那个可能正卡在排队上。真正决定用户体验的是首 token 延迟与每秒 token 数——前者反映排队与预填阶段，后者反映解码吞吐；再叠上队列深度与 KV cache 命中率，才能区分「模型慢」与「调度慢」。这也是为什么 inference-perf 这类统一测量框架有价值：指标定义不一致时，跨模型服务器的对比毫无意义。

**ML 工作流**：[Kubeflow](https://github.com/kubeflow/kubeflow) 已成长为 CNCF 排名前 30 的项目，拥有数百名活跃贡献者，提供 ML 团队需要的流水线编排、实验追踪与模型服务组件。[Kueue](https://github.com/kubernetes-sigs/kueue) 负责批处理与训练工作负载的作业排队与公平调度。

**策略与安全**：Open Policy Agent（OPA）与 SPIFFE/SPIRE 提供了生产 AI 部署所需的治理原语——从控制哪些团队能访问哪些模型，到在推理服务之间建立工作负载身份。

**GitOps 与部署**：Argo 与 Flux 把平台团队已经用于应用交付的声明式、版本受控的部署模式带到了模型服务上。当错误的模型版本可能产生不正确甚至有害的输出时，安全发布就更加重要。

## 弥合鸿沟

今天，AI 从业者与云原生从业者之间确实存在鸿沟。尽管 AI 工作负载对基础设施的依赖极重，但根据 CNCF 与 SlashData 的《State of Cloud Native Development》报告，目前只有 41% 的专业 AI 开发者自我认同为云原生开发者。许多 AI 开发者来自数据科学背景，那里的托管 notebook 环境把运维细节都抽象掉了。与此同时，云原生从业者有时会把 AI 工作负载视为架构上的异类——有状态、极度消耗 GPU，与 Kubernetes 最初设计的服务形态不同。

两种视角都各有道理，而弥合这道鸿沟对两个社区都有益。

**如果你是正在转向 Kubernetes 的 AI 工程师**，请从推理服务栈开始。在 Inference Gateway 后面部署一个模型服务器（vLLM 或类似方案），用 DRA 以声明式方式管理 GPU 资源，并且从一开始就用 OpenTelemetry 做埋点。如果你曾在规模化场景下处理过任何请求-响应式服务，这些模式会让你觉得熟悉。

**如果你是支持 AI 团队的平台工程师**，请理解新的工作负载模式。推理服务需要基于 token 吞吐而非仅 CPU 的自动扩缩容。训练作业是长时运行的，可能跨多个节点并使用专用互联。模型构件体积很大，能从缓存策略中受益。[CNCF Platform Engineering Maturity Model](https://tag-app-delivery.cncf.io/whitepapers/platforms/) 提供了一个有用的框架，用来构建包含 AI 能力的自助式黄金路径。

我知道，说起来容易做起来难。我也并不是说这只是从 A 到 B 的一次简单切换。AI 在很多方面与我们已知的东西相似，但它本身也是不同的——复杂度、规模与行为都不同。作为一名工程师，我觉得这很令人兴奋：在千篇一律的应用需求之外，终于有了新东西。

## 为什么开源在这里很重要

AI 系统正在成为关键基础设施。[2025 CNCF 年度调研](https://www.cncf.io/wp-content/uploads/2026/01/CNCF_Annual_Survey_Report_final.pdf)发现，组织在云原生采用上面临的首要挑战如今是文化性的，而非技术性的。团队动态与领导层对齐已经超过了工具复杂度与培训，成为主要阻碍。这是成熟的信号：技术是可行的，难题在组织层面。

具体到 AI 基础设施，开源与厂商中立的治理提供了三样专有技术栈难以复制的东西：

**可组合性**。没有任何单一项目能解决完整的 AI 生产栈。它需要一个容器运行时、一个调度器、一个策略引擎、一条可观测性流水线、一个工作流编排器、一个推理网关，以及模型服务框架，全部组合在一起。CNCF 全景图通过互操作性与共享标准使这种组合成为可能。

**可移植性**。组织正在超大规模云厂商、以 GPU 为重点的云厂商以及本地基础设施上运行 AI 工作负载。Kubernetes 与云原生生态提供了抽象层，防止被锁死在任何单一厂商的 AI 栈上。

**社区驱动的演进**。Kubernetes 社区响应 AI 工作负载需求的速度，展示了开放治理如何实现快速适配。DRA、各类 AI 专项工作组、Inference Gateway、AI Gateway、AI Conformance Program……这些都不是自上而下的产品决策，而是社区对真实从业者需求的回应，通过 KEP、工作组与公开设计讨论逐步成形。

## 上手路径

如果你想探索云原生与 AI 工程的交叉领域，这里有几个入口：

- **试用 Inference Gateway**：[入门指南](https://github.com/kubernetes-sigs/gateway-api-inference-extension)会带你在这个集群上部署一个推理感知的负载均衡器。
- **探索用 DRA 做 GPU 调度**：[Kubernetes 上关于 DRA 的文档](https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/)覆盖了概念与 API 对象。从理解 ResourceClaims 与 DeviceClasses 开始。
- **加入社区**：[有多个活跃的工作组](https://github.com/kubernetes/community/tree/master)正在制定新的 AI 标准提案。Kubernetes Slack 上的 #wg-ai-gateway 频道是个不错的起点。
- **参加 KubeCon + CloudNativeCon**：AI 相关 track 与同场活动能让你上手这些模式，并有机会认识正在解决同样问题的从业者。

## 展望

云原生生态并非专为 AI 而生，但它越来越适合在生产环境中支撑 AI 系统。模型可能驱动创新，但平台决定这份创新能多可靠地抵达用户。

未来许多重要工作都位于这两个社区的交汇处。无论你是在构建模型还是构建平台，都有机会通过开放协作、共享标准与真实经验，去塑造 AI 系统在实践中被运维的方式。

---

## 总结

- **AI 工程的难点是可以逐项映射到既有云原生能力的**：调度对 DRA、路由对 Inference Extension、观测对 OpenTelemetry/Prometheus、发布对 Argo/Flux，这套映射让「要不要重造轮子」这个问题有了明确答案。
- **DRA GA 与 Inference Extension GA 是两个可落地的锚点**：前者解决 GPU 分配的粒度与拓扑问题，后者解决「多个模型共享一个服务器池」的利用率问题，两者叠加才有成本收益。
- **指标定义必须统一，否则跨模型服务器对比无意义**：tokens/s、TTFT、队列深度、缓存命中率要与传统基础设施遥测并排放，而不是各建一套面板体系。
- **41% 这个数字说的是人的问题，不是技术的问题**：AI 开发者多出身数据科学、习惯了托管 notebook，平台工程师则把 AI 视为有状态且饥饿 GPU 的异类，两边都需要对方的知识。
- **首要障碍变成文化，是成熟而非退步**：工具复杂度不再排第一，意味着选型空间已经足够大，真正的瓶颈在团队边界与责任划分。
