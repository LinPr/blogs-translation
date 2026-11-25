# 欢迎 llm-d 加入 CNCF：把 Kubernetes 演进为 SOTA AI 基础设施

> 原文标题：Welcome llm-d to the CNCF: Evolving Kubernetes into SOTA AI infrastructure
> 原文链接：https://www.cncf.io/blog/2026/03/24/welcome-llm-d-to-the-cncf-evolving-kubernetes-into-sota-ai-infrastructure/
> 发布日期：2026-03-24
> 原文作者：Carlos Costa（IBM Research）、Clayton Coleman（Google）、Rob Shaw（Red Hat）

---

## 核心要点

- llm-d **2025 年 5 月**由 Red Hat、Google Cloud、IBM Research、CoreWeave、NVIDIA 联合发起，现正式成为 CNCF **Sandbox** 项目，创始愿景是「any model, any accelerator, any cloud」。
- 它要填的是**控制面与推理引擎之间的空白**：上面是 KServe 这类高层控制面，下面是 vLLM 这类推理引擎，中间缺一层感知推理状态的调度框架。
- 四项核心能力：基于 Gateway API Inference Extension（GAIE）与 Endpoint Picker（EPP）的前缀缓存感知路由、基于 LeaderWorkerSet（LWS）的多机编排、Prefill/Decode 解耦、KV cache 在 GPU/TPU/CPU/存储间的分层卸载。
- 可量化的结果：在 Qwen3-32B、8 个 vLLM Pod、16 张 NVIDIA H100 上，llm-d 的推理调度把 TTFT 维持在接近零并扩展到约 **120k tok/s**，而基线 Kubernetes Service 在高负载下迅速劣化。
- 直面的问题是「传统路由与自动扩缩不知道推理状态」：请求成本随 prompt 长度、缓存局部性、模型阶段剧烈变化，导致放置低效、缓存碎片化、负载下延迟不可预测。
- 项目主打「well-lit paths」：不留给平台团队拼装黑盒，而是提供经过端到端压测验证的部署配方。

## 导读

把大模型推理搬上 Kubernetes，难点从来不在「起一个 vLLM Pod」，而在调度：同一时刻进来的两个请求，成本可能相差一个数量级——长 prompt 的 prefill 和短 prompt 的 decode 抢的是不同资源，而缓存是否命中又决定了要不要重算。llm-d 的判断是，这些状态必须被路由层和编排层看见，否则 Kubernetes 再强也只能做无状态负载均衡。本文交代了 llm-d 加入 CNCF 的定位、四项具体能力、在 H100 上的基准结果，以及它想通过「well-lit paths」解决的可复现性问题。

---

我们非常高兴地宣布，**llm-d** 已被正式接纳为云原生计算基金会（CNCF）的 Sandbox 项目！

随着生成式 AI 从研究实验室走向生产环境，平台工程团队正面临一片全新的基础设施挑战。llm-d 加入 CNCF，旨在引领 Kubernetes 及整个 CNCF 版图演进为最先进（State of the Art，SOTA）的 AI 基础设施，把分布式推理当作一等云原生工作负载。加入 CNCF 后，llm-d 获得了 Linux Foundation 可信赖的托管与开放治理，让各组织有信心在一个真正中立的标准之上构建。

llm-d 于 2025 年 5 月由 Red Hat、Google Cloud、IBM Research、CoreWeave 与 NVIDIA 协作发起，创立时的愿景很明确：**any model, any accelerator, any cloud**（任意模型、任意加速器、任意云）。随后 AMD、Cisco、Hugging Face、Intel、Lambda 与 Mistral AI 等行业领先者加入，加州大学伯克利分校与芝加哥大学也作为高校支持方参与其中。

> 「在 Mistral AI，我们认为优化推理不只是优化引擎，还需要解决 KV cache 管理与解耦式服务（disaggregated serving）等挑战，才能支撑 MoE 这类下一代模型。围绕这些问题的开放协作，对构建灵活、面向未来的基础设施至关重要。我们通过参与 llm-d 生态来支持这项工作，包括为 LeaderWorkerSet（LWS）开发 DisaggregatedSet operator，以推动 AI 服务开放标准的进步。」—— Mathis Felardos，Mistral AI 推理软件工程师

### llm-d 为 CNCF 版图带来了什么

CNCF 是解决复杂工作负载编排挑战的自然归宿。AI 服务高度有状态且对延迟敏感，请求成本会随 prompt 长度、缓存局部性与模型阶段剧烈变化。传统的服务路由与自动扩缩机制并不感知这些推理状态，于是导致放置低效、缓存碎片化，以及负载下的延迟不可预测。**llm-d** 通过提供一个预集成、Kubernetes 原生的分布式推理框架来解决这个问题，它填补了高层控制面（如 KServe）与底层推理引擎（如 vLLM）之间的空白。llm-d 计划与 [CNCF AI Conformance 计划](https://github.com/cncf/k8s-ai-conformance)合作，确保解耦式服务这类关键能力在整个生态中可互操作。

基于开放 API 与可扩展的网关原语，llm-d 为 CNCF 生态引入了多项关键能力：

- **推理感知的流量管理**：作为 Kubernetes Gateway API Inference Extension（GAIE）的主要实现，llm-d 使用 Endpoint Picker（EPP）实现可编程、感知前缀缓存的路由。
- **Kubernetes 原生编排**：借助 LeaderWorkerSet（LWS）等原语，llm-d 编排复杂的多节点副本与宽专家并行（wide expert parallelism），把定制的 AI 基础设施转化为可管理的云原生微服务。
- **Prefill/Decode 解耦**：prompt 处理与 token 生成在资源利用上并不对称，llm-d 把这两个阶段拆分为可独立扩缩的 Pod 来解决该问题。

**高级状态管理**：项目引入了跨 GPU、TPU、CPU 与存储层级的 KV cache 分层卸载。

下图是这四项能力在推理链路中的分工：

{{< figure src="/images/posts/cncf/1450-welcome-llm-d-to-the-cncf-evolving-kubernetes-into-sota-ai-infrastructure/01-capabilities.svg"
    caption="llm-d 的四项能力：EPP 负责选中「缓存最可能命中」的端点，LWS 负责把多节点副本当成一个单元编排，Prefill/Decode 解耦让两个阶段独立扩缩，KV cache 分层卸载则扩大缓存容量。" >}}

> 💡 **译注**：为什么「前缀缓存感知路由」能省下大量算力？因为多轮对话、few-shot 提示、共享系统提示词的请求，前面那一大段 token 是完全相同的。如果这些请求被随机分散到不同副本上，每个副本都要重新 prefill 一遍相同前缀——这部分 GPU 时间纯属浪费。EPP 的作用就是把共享前缀的请求尽量打到同一副本，让它在 KV cache 里命中已有结果。这也是「路由必须知道推理状态」最直观的一个理由。

### 在任意加速器上达到 SOTA 推理性能

云原生哲学的一个核心信条是防止厂商锁定。对 AI 基础设施而言，这意味着服务能力必须与硬件无关。

我们相信，以加速器中立的心态让 SOTA 推理民主化，是 LLM 被广泛采用最重要的前提。llm-d 的主要使命就是**在任意加速器上实现 SOTA 推理性能**。通过引入感知模型与状态的策略，让请求放置与具体硬件特性相匹配，llm-d 最大化了利用率，并在 Time to First Token（TTFT）、Time Per Output Token（TPOT）、token 吞吐量与 KV cache 利用率等关键推理指标上带来可测量的提升。无论你运行在 NVIDIA、AMD 还是 Google 的加速器上，llm-d 都能确保高性能 AI 服务始终是你技术栈中一个核心、可组合的能力。

同样关键的是，能证明这些优化价值的清晰基准测试是项目的核心。AI 行业常常缺乏标准、可复现的推理性能度量方式，转而依赖营销宣传或商业分析师的结论。llm-d 希望成为定义与运行推理基准测试的中立事实标准，靠的是严谨的**开放基准测试**。举例来说，在「多租户 SaaS」场景中，共享的客户上下文可以通过前缀缓存带来可观的计算节省。正如最近的 [v0.5 版本](https://llm-d.ai/blog/llm-d-v0.5-sustaining-performance-at-scale)所展示的，与基线的 Kubernetes Service 相比，llm-d 的推理调度维持了接近零的延迟与巨大的吞吐量：

图 1：Qwen3-32B（8 个 vLLM Pod，16 张 NVIDIA H100）上的 TTFT 与吞吐量随 QPS 变化。
llm-d 的推理调度维持接近零的 TTFT 并扩展至约 120k tok/s，
而基线的 Kubernetes Service 在负载下迅速劣化。

### 连接云原生与 AI 原生生态

要构建终极的 AI 基础设施，我们必须弥合 Kubernetes 编排与前沿 AI 研究之间的差距。llm-d 正在与大型基础模型厂商和 AI 原生公司中的 AI/ML 负责人建立深入关系，同时也在与那些正在全组织范围内快速整合 AI 的传统企业建立联系。此外，我们承诺加强与 **PyTorch Foundation** 的协作，确保形成一个无缝、端到端的开放生态，把模型开发与训练直接连接到分布式云原生服务。

### 参与进来：沿着「well-lit paths」走

llm-d 的核心遵循「well-lit paths」（灯火通明的路径）哲学。它不把一堆脆弱的黑盒丢给平台团队去拼装，而是提供经过验证、可直接用于生产的部署模式——在真实负载下端到端测试过的、带基准数据的配方。

我们邀请开发者、平台工程师与 AI 研究者加入我们，一起塑造开放 AI 基础设施的未来：

- **探索 Well-Lit Paths**：访问 [llm-d 指南](https://llm-d.ai/docs/guide)，今天就开始在你的基础设施上部署 SOTA 推理栈。
- **了解更多**：访问官网 [llm-d.ai](https://llm-d.ai/)。
- **参与贡献**：加入 [slack](https://llm-d.ai/docs/community) 上的社区，并参与我们在 <https://github.com/llm-d/> 的 GitHub 仓库。

欢迎加入 CNCF，llm-d！我们期待与你一起构建 AI 基础设施的未来。

## 总结

- **llm-d 填的是层级空隙**：KServe 一类控制面管模型版本与流量策略，vLLM 一类引擎管单机推理效率，中间「按推理状态选端点、按阶段拆资源」这件事原先没人标准化，这正是 llm-d 的立足点。
- **四项能力其实指向同一件事**：让推理的「状态」（前缀缓存、所处阶段、KV cache 位置）成为调度可见的输入。EPP 让缓存位置可见于路由，LWS 让多机拓扑可见于编排，Prefill/Decode 解耦让阶段差异可见于资源分配，分层卸载则把「缓存放不下」变成可缓解的问题。
- **基准数据要注意限定条件**：120k tok/s 与接近零 TTFT 是在 Qwen3-32B、8 个 vLLM Pod、16 张 H100 这一具体配置下、且以基线 Kubernetes Service 为对照得出的，不能直接外推到其他模型尺寸与硬件。
- **「加速器中立」是需要持续验证的承诺**：原文同时提到 NVIDIA、AMD 与 Google 的加速器，但公开的量化结果来自 NVIDIA H100。跨硬件的性能等价性应看各自的基准，而不是把这组数字当成通用结论。
- **对平台团队的实用价值在 well-lit paths**：比起自己拼 GAIE + LWS + vLLM 的组合，采用经过压测的部署配方能少走很多弯路；但这也意味着要跟进它的版本节奏。
