# 用 Dapr 轻松构建微服务

> 原文标题：Building microservices the easy way with Dapr
> 原文链接：https://www.cncf.io/blog/2025/12/09/building-microservices-the-easy-way-with-dapr/
> 发布日期：2025-12-09

---

## 核心要点

- Dapr（Distributed Application Runtime）把微服务的横切能力（服务调用、pub/sub、状态、缓存、密钥）沉到 sidecar，业务代码只与 `localhost` 交互。
- 它从第一天起就是开源项目，2021 年**跳过 CNCF sandbox 直接以 incubating 项目加入**，并在 2024 年 10 月的 KubeCon NA 上正式毕业。
- 内置可观测性是它最有力的卖点：**不用在代码里接 SDK**，Dapr 自动在 Kafka、SQS 这类异步系统和 HTTP 这类同步系统之间传播上下文。
- 一份 YAML 就能把全部 trace 送往 Jaeger、Zipkin、AWS X-Ray 等 OpenTelemetry 兼容后端；接上数据库后 Prometheus 可直接采集黄金信号。
- 最新方向是 **workflow 与 AI/LLM 集成**：Conversation API 抽象 OpenAI、Anthropic、AWS Bedrock 等多家模型，并可做 PII 脱敏。
- 与 KEDA 共用同一套集成生态，事件驱动负载写完 Dapr 组件 YAML 后再加一份 KEDA YAML 即可自动扩缩。

## 导读

微服务这件事已经做了快二十年，但在多语言环境里规模化开发依旧不轻松：服务间怎么调、异步事件怎么追、失败怎么兜、缓存和消息怎么接，这些样板代码每个团队都在重写一遍。这篇文章是 OpenObservability Talks 的一期访谈整理，Dapr 联合创始人 Yaron Schneider 讲了项目要解决的问题、为什么第一天就开源、可观测性为什么可以直接「白送」，以及 workflow、Conversation API、Dapr Agents 这些新能力的方向。如果你是平台工程师或正在评估「要不要引入 Dapr」，它能帮你说清引入它的收益边界，以及它和 KEDA 之间为什么是互补而不是重叠。

---

微服务陪伴我们已经将近二十年，但在多语言（polyglot）环境里做规模化开发，依然远谈不上轻松。Dapr——Distributed Application Runtime——正是为缓解这个痛点而生的开源项目，它也是[云原生计算基金会（CNCF）](https://horovits.medium.com/a-fireside-chat-with-cncfs-cto-on-opentelemetry-and-more-8badb90d945)旗下的毕业项目。

在最新一期 [OpenObservability Talks](https://podcasters.spotify.com/pod/show/openobservability/episodes/Cloud-Native-Spotlight-KEDA--Dapr-Projects---OpenObservability-Talks-S6E04-e38nc46) 中，我请到了 [Yaron Schneider](https://www.linkedin.com/in/yaron-schneider-2130b7a3/)——他是 Dapr 的联合创作者（也是 KEDA 的联合创作者，KEDA 会在[下一篇博客](https://medium.com/p/d74f75c0021a/)里讲），同时是 Dapr 主要支持公司 Diagrid 的联合创始人兼 CTO，来聊这个项目的来龙去脉。

Cloud Native Spotlight: KEDA & Dapr Projects | OpenObservability Talks

### 催生 Dapr 的需求

构建微服务很难。做过分布式系统的人都清楚这些挑战：连接服务、追踪异步事件、处理失败、动态扩缩、访问缓存与消息系统等等。在 Dapr 出现之前，开发者必须手工实现这些模式。以追踪为例：引入 OpenTelemetry 的 SDK，把 trace 传播串进 Kafka header，再协调跨多个服务的请求。

即便在 Microsoft 也是如此——Yaron 在 Azure Container Apps 上工作，这些问题在大规模场景下同样明显。团队花上数月和大量资源，只是为了在分布式工作负载之间维持一致性。Dapr 的设计目标就是消除这些低效：把过去要花几个月的事，压缩到一个开发者五分钟就能完成。

[Dapr](https://dapr.io/) 为在 Kubernetes 上构建微服务提供了应用运行时。一个与应用并排的智能 sidecar 接管了消息、pub-sub、服务间通信、存储、缓存、密钥管理等事务，因此你的应用除了本机 sidecar 之外，不需要再操心别的。

{{< figure src="/images/posts/cncf/1366-building-microservices-the-easy-way-with-dapr/01-dapr-sidecar.svg"
    caption="Dapr 把中间件细节挡在 sidecar 里：应用只与本机进程对话，组件实现（Kafka、Redis、数据库）可替换，扩缩交给 KEDA。" >}}

### 走向开源

Dapr 从第一天起就是开源的。这不是事后补上的决定，而是设计哲学的一部分。Yaron 强调，公司本身非常 DevOps 导向，而他的团队主张也要把开发者这个角色照顾好——这依然服务于 DevOps 的目标：

> *「最大的收获不只是开发者能更快写代码，而是单个 DevOps 工程师能在几分钟而不是几个月里把整套工作流标准化。正是这种力量，促使我们从第一天起就把 Dapr 做成开源。」*

我在 CNCF 内部也看到过类似的演进过程。最初基金会非常聚焦 DevOps，Dapr 是早期把开发者纳入视野的信号之一；这个趋势延续下来，一路走到今天的平台工程、FinOps 等领域——而 CNCF 已经十岁了。

加入 CNCF 的决定被证明是对的，Alibaba、HashiCorp 等大厂很早就加入了 Dapr。项目当时已经足够成熟，得以跳过 CNCF sandbox，成为 2021 年**第一个以 incubating 身份加入 CNCF 的项目**。在上一届 KubeCon NA（2024 年 10 月）上看到 [Dapr 毕业](https://medium.com/p/1362959030c1#8498)，对项目来说是重要的里程碑。今天这个项目拥有来自数百个组织的数千名个人贡献者。

[](https://www.linkedin.com/feed/update/urn:li:share:7262354292794159105)

### 内置可观测性

Dapr 最吸引人的特性之一是内置可观测性。开发者不再需要手工为服务埋点来采集指标或 trace。Dapr 会自动在 Kafka、SQS 这类异步系统与 HTTP 这类同步系统之间传播上下文。

> *「你唯一需要知道的就是那条 trace。你甚至不需要在代码里放 SDK……Dapr 会把整张调用图直接展示给你。」*

开发者只要写一个 YAML 文件，就能把所有 trace 送到自选后端——Jaeger、Zipkin 或 AWS X-Ray 这类 OpenTelemetry 兼容系统。指标同样是内建的：把 Dapr 接到数据库，Prometheus 就能采集黄金信号（请求速率、错误率、延迟），完全不用碰你的代码。这种 sidecar 模式让人想到 Istio 这类服务网格，优雅且可扩展。

> 💡 **译注**：为什么「sidecar 里做可观测性」比「SDK 里做」更有价值？因为跨语言的 SDK 生态永远是不齐的：Java、Go 有完整支持，冷门语言或遗留系统可能连 SDK 都没有。把 trace 传播、指标暴露、上下文注入这些动作下沉到 sidecar，等于用一次基础设施侧的改造换来全语言覆盖——代价是运维多了一个进程与一套 CRD，收益是「任何能被 sidecar 拦住的工作负载自动获得可观测性」。这也是 Dapr 与 Istio 在架构上同源的深层原因。

### 最新能力与路线图

Dapr 一直在演进，最新的创新集中在 **workflow** 与 **AI/LLM 集成**上。workflow 允许把分布式流程当作一个事务来编排，并且完全可以用 OpenTelemetry 观测。Dapr 的 **Conversation API** 抽象了多家 LLM 供应商——OpenAI、Anthropic、AWS Bedrock——同时加入 PII 脱敏这类企业级能力。

Yaron 还重点提到了[最近公布的 Dapr Agents](https://www.cncf.io/blog/2025/03/12/announcing-dapr-ai-agents/)，这个由 NVIDIA 贡献、与 Diagrid 共同维护的 agentic 框架，为多步自主工作流加上了持久性与失败恢复能力。这样一来，昂贵的 LLM 调用在失败时不会被白白浪费，既省钱也省基础设施——毕竟，面对现实吧，如今最珍贵的资源是 LLM token。

### KEDA 的完美搭档

Dapr 把开发者从样板代码的复杂度里解放出来，让构建分布式应用几乎像变魔法。但只有 Dapr 只是图景的一部分——还有 **KEDA** 这个天然的补充。Dapr 让工作负载具备事件驱动能力之后，KEDA 负责动态自动扩缩。

重要的是，Dapr 与 KEDA **共享同一套集成生态**，因此组合起来毫无缝隙：

> *「当初设计 KEDA 和 Dapr 的时候，我就希望它们能有重叠，这样……你可以立刻用 KEDA 把它自动扩缩起来。你只需要两个 YAML 文件。」—— Yaron Schneider*

想了解更多 Yaron 关于 KEDA（他也是该项目的联合创作者）的内容，可以看我[下一篇博文](https://medium.com/p/d74f75c0021a/)。

---

## 总结

- **Dapr 的定位是「应用运行时」而不是框架**：它不要求你继承某个基类或引入特定 SDK，只要求你把出站调用改成走本机 sidecar，因此对遗留代码和多语言栈都友好。
- **它解决的是「重复实现」而非「功能缺失」**：重试、幂等、pub/sub、状态存储这些模式人人都得写，Dapr 把它们收敛成一份可替换的组件配置。
- **可观测性的关键收益是覆盖面**：Kafka/SQS 的异步链路与 HTTP 的同步链路都能自动传播上下文，这是纯 SDK 方案最难补齐的部分。
- **它和 KEDA 是同一设计思路的两半**：Dapr 负责「能按事件驱动起来」，KEDA 负责「按事件量扩缩」，共享集成生态意味着两份 YAML 即可闭环。
- **AI 方向是当前投入重点**：Conversation API 屏蔽多供应商差异并加 PII 脱敏，workflow 与 Dapr Agents 则试图用持久化执行解决 LLM 调用失败即浪费的问题。
- **需要留意代价**：每个 Pod 多一个 sidecar，意味着额外资源开销与一次额外网络跳转；控制面组件（operator、placement、sentry）也进入运维范围。
