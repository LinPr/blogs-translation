# 超越批处理：Volcano 演进为 AI 原生的统一调度平台

> 原文标题：Beyond Batch: Volcano Evolves into the AI-Native Unified Scheduling Platform
> 原文链接：https://www.cncf.io/blog/2026/03/23/beyond-batch-volcano-evolves-into-the-ai-native-unified-scheduling-platform/
> 发布日期：2026-03-23
> 原文作者：Volcano 社区

---

## 核心要点

- Volcano v1.14 引入 Sharding Controller，为 Batch、Agent 等不同调度器实时动态计算资源池，取代静态资源划分，使延迟敏感的 Agent 任务与大规模训练作业能跑在**同一个**集群里而不互相争抢。
- v1.14 新增 Agent Scheduler（Alpha），为短生命周期、高并发的 AI Agent 任务提供高性能快路径；同时把 CPU Throttling、Memory QoS 这类原属企业版的能力下放，并原生支持 Ascend vNPU。
- Kthena v0.3.0 用控制面 + 数据面架构平衡大模型服务的速度与成本：Prefill/Decode 分离、网络拓扑感知、能识别 KV-Cache 与 LoRA 适配器的 Smart Router。
- ModelBooster 把大模型部署收敛为一次声明式定义，底层资源的供给与生命周期全自动完成；自动伸缩器支持异构伸缩，允许在严格预算内混用高端与低成本 GPU。
- AgentCube 用轻量 MicroVM 的 Warm Pool 把 Agent 启动延迟从秒级压到毫秒级，并用内置 Session 管理在无状态的 Kubernetes 上实现有状态的多轮交互。
- 三者合起来覆盖 AI 全生命周期——训练调度（Volcano）、推理服务（Kthena）、Agent 运行时（AgentCube），并通过 Kubernetes AI Conformance Program 对齐可移植性诉求。

## 导读

AI 负载的重心正在从「跑长训练任务」转向「服务推理与支撑 Agent」：前者的瓶颈是吞吐和排队，后者的瓶颈是延迟、启动速度和状态保持，两种诉求挤在同一个集群里，传统静态划分资源的调度方式立刻捉襟见肘。Volcano 社区的应对不是再造一个调度器，而是把平台拆成三层——v1.14 负责统一调度、Kthena v0.3.0 负责 LLM 推理服务、AgentCube 负责 Agent 的 serverless 运行时。读完你能看清这三层各自解决哪个具体瓶颈，以及它们为什么必须共用同一个 Kubernetes 集群。

---

AI 负载的世界变化很快。几年前，「在 Kubernetes 上跑 AI」基本等同于运行长时间的训练作业。今天，随着大语言模型（LLM）的兴起，重心已经转向复杂的推理服务与自治 Agent。行业共识很明确，CNCF 最新的[年度云原生调查](https://www.cncf.io/reports/the-cncf-annual-cloud-native-survey/)也印证了这一点：Kubernetes 已经成为智能系统的基础平台。从传统训练作业向实时推理与 Agent 的迁移，正在重塑云原生基础设施。

这种迁移带来了新的挑战：

- **推理需求复杂**：服务 LLM 需要高性能 GPU 资源，以及足够精细的管理手段来控制成本与延迟。
- **Agent 需求独特**：AI Agent 带来「突发式」流量特征，要求瞬时启动能力与状态保持——这些能力 Kubernetes 原生并未针对性地优化。

Volcano 社区正在回应这些需求。随着 **Volcano v1.14**、**Kthena v0.3.0** 的发布，以及全新的 **AgentCube** 问世，Volcano 正从一个批处理计算工具转变为**全场景、AI 原生的统一调度平台**。

## 1. Volcano v1.14：突破规模与速度的上限

随着集群规模扩张、负载类型多样化，调度器很容易成为瓶颈并拖累整体性能。Volcano v1.14 为此引入了重大的架构演进。

### 可扩展的多调度器架构

传统方案往往依赖静态资源划分，导致容量被浪费。Volcano v1.14 引入 **Sharding Controller**，实时为不同调度器（Batch、Agent 等）动态计算各自的资源池。

- **关键收益**：让延迟敏感的 Agent 任务与海量训练作业在同一集群内并行运行而不发生资源争抢，同时保证较高的集群利用率与成本效率。

### 高吞吐的 Agent 调度

标准 Kubernetes 调度在面对 AI Agent 的高频创建销毁时往往力不从心。v1.14 新增的 **Agent Scheduler**（Alpha）提供了一条高性能快路径，专门为短生命周期、高并发的任务设计。

### 更强的资源效率

为优化基础设施成本，v1.14 增加了对**通用 Linux 操作系统**（Ubuntu、CentOS）的支持，并把 **CPU Throttling**、**Memory QoS** 这类企业级特性普及化。此外，对 **Ascend vNPU** 的原生支持进一步提升了多样化 AI 硬件的利用率。

## 2. Kthena v0.3.0：高效、可扩展的 LLM 服务

CNCF 的调查已经把 AI 推理列为下一个主要的云原生负载类型——它在长期成本、价值与复杂度中都占据大头。Kthena v0.3.0 直接应对这一挑战，引入专门的**数据面**与**控制面**架构，解决大模型服务在速度与成本之间的平衡问题。

### 优化的 Prefill-Decode 分离

把「Prefill」与「Decode」两个阶段拆开可以提升效率，但会引入大量跨节点流量。

- **关键收益**：Kthena 借助**网络拓扑感知**把相互依赖的任务放到邻近位置（例如同一台交换机下）。配合能识别 KV-Cache 与 LoRA 适配器的 **Smart Router**，请求得以以最小延迟、最大吞吐被路由到位。

### 用 ModelBooster 简化部署

部署大模型通常意味着要维护一堆零散的 Kubernetes 资源。

- **关键收益**：新增的 **ModelBooster** 特性提供声明式的一站式部署体验。用户只需定义一次模型意图，Kthena 就会自动完成所有底层资源的供给与生命周期管理，大幅降低运维复杂度。

### 成本友好的异构弹性伸缩

把 LLM 全部跑在顶级 GPU 上，成本往往难以承受。

- **关键收益**：Kthena 的自动伸缩器支持**异构伸缩**，允许在严格的预算约束内混用不同硬件（例如高端 GPU 与高性价比 GPU），在性能与开销之间取得最优平衡。

> 💡 **译注**：Prefill 与 Decode 拆开之所以需要「识别 KV-Cache 的 Smart Router」，是因为 Prefill 阶段为输入 token 算出的 KV-Cache 可以在后续请求中复用。理想情况下，携带相同前缀的新请求应被路由到已经持有该前缀缓存的那个实例，从而跳过重复的 Prefill 计算。若路由是随机的，缓存反而变成跨节点传输的负担——分离架构的收益会被网络开销吃掉。这也是 Kthena 同时强调拓扑感知的原因：复用缓存的收益，取决于缓存离请求有多近。

{{< figure src="/images/posts/cncf/1442-beyond-batch-volcano-evolves-into-the-ai-native-unified-scheduling-platform/02-prefill-decode.svg"
    caption="Kthena 的 Prefill-Decode 分离路径：Smart Router 先做缓存命中判断，Prefill 与 Decode 分别落在算力密集与带宽密集的节点上，跨节点传输的 KV-Cache 由拓扑感知压低延迟。" >}}

## 3. AgentCube：为 AI Agent 准备的 Serverless 基础设施

Kubernetes 提供了扎实的基础设施底座，但缺少面向 AI Agent 的原语。**AgentCube** 用一组专门能力补上这段空白。

### 依靠 Warm Pool 实现瞬时启动

Agent 需要即时响应，而标准容器的启动时间达不到这个要求。

- **关键收益**：AgentCube 维护一个由轻量 MicroVM 沙箱组成的 **Warm Pool**。该机制把启动延迟从秒级降到毫秒级，交付用户期待的「即点即得」体验。

### 原生 Session 管理

与典型的无状态微服务不同，AI Agent 需要在多轮交互中保持状态。

- **关键收益**：内置的 **Session 管理**会自动把对话路由到正确的上下文，在无状态的 Kubernetes 环境中无缝实现有状态交互。

### Serverless 抽象

开发者应当专注于 Agent 逻辑，而不是服务器管理。

- **关键收益**：AgentCube 提供一套精简的 API，用于申请安全的环境（例如 Code Interpreter）。它接管完整生命周期——安全创建、执行、自动回收——提供真正的 serverless 体验。

> 💡 **译注**：Agent 的「突发式」流量与微服务的常态负载不同：空闲时可能完全没有请求，被唤醒时又要求毫秒级响应。按需创建容器做不到这一点，而常驻实例又浪费资源。Warm Pool 的思路是把「启动」从请求路径上挪走——预先起好一批沙箱待命，请求到达时只做沙箱的领取与上下文挂载，因此延迟不再是容器启动时间，而是一次调度的开销。

{{< figure src="/images/posts/cncf/1442-beyond-batch-volcano-evolves-into-the-ai-native-unified-scheduling-platform/01-platform-stack.svg"
    caption="Volcano 的三层演进：底层是 Kubernetes 与异构算力，v1.14 负责统一调度，Kthena 负责 LLM 推理服务，AgentCube 负责 Agent 的 serverless 运行时，三层共用同一个集群。" >}}

## 结论

Volcano 已经不止于批处理作业。借助 v1.14、Kthena 与 AgentCube，我们现在为整个 AI 生命周期提供了完整的平台——从训练基础模型，到大规模服务这些模型，再到驱动下一代智能 Agent。

通过拥抱云原生原则，为 AI 生命周期交付可扩展、可靠的基础设施，Volcano 正在为社区的目标贡献力量：让 AI 负载在规模上表现可预期。随着各组织寻求一致、可移植的 AI 基础设施（这一理念正由 [Kubernetes AI Conformance Program](https://github.com/cncf/k8s-ai-conformance) 等项目推动），Volcano 正把自己定位为这套方案的核心组件。

我们邀请你体验这些新特性，并与我们一起构建 AI 基础设施的未来。

- **Volcano GitHub**：[github.com/volcano-sh/volcano](https://github.com/volcano-sh/volcano)
- **Kthena GitHub**：[github.com/volcano-sh/kthena](https://github.com/volcano-sh/kthena)
- **AgentCube GitHub**：[github.com/volcano-sh/agentcube](https://github.com/volcano-sh/agentcube)

如果你要参加 KubeCon + CloudNativeCon Europe，欢迎来[项目展区](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/features-add-ons/project-engagement/#project-pavilion-directory)的 P-14A 展位打个招呼，了解更多最新进展。

---

## 总结

- **分层而非单体**：Volcano 没有把所有问题塞进调度器，而是分成调度（v1.14）、推理服务（Kthena）、Agent 运行时（AgentCube）三层，每层解决一个明确的瓶颈。
- **静态资源划分是首先要扔掉的东西**：Sharding Controller 的价值不在于「多调度器」，而在于资源池随负载动态重算，这是让延迟敏感任务与批处理共存的必要条件。
- **Prefill/Decode 分离是收益与网络成本的交换**：分离本身不保证变快，只有当 Smart Router 的缓存命中判断与拓扑感知同时到位，收益才落得下来。
- **启动延迟要靠「提前准备」而不是「更快启动」**：Warm Pool 把容器启动从关键路径上移走，这是 Agent 场景在 Kubernetes 上获得 serverless 体验的现实做法。
- **异构伸缩是成本约束下的默认选择**：把推理全压在顶级 GPU 上通常不划算，按预算混用不同档位硬件才是可运营的方案。
- 一句话概括：Volcano 的这次演进，本质上是在同一套 Kubernetes 底座上，把训练、推理、Agent 三类差异极大的负载统一到可调度、可隔离、可计费的资源模型里。
