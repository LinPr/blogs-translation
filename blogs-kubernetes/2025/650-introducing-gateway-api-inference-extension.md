# 认识 Gateway API Inference Extension

> 原文标题：Introducing Gateway API Inference Extension
> 原文链接：https://kubernetes.io/blog/2025/06/05/introducing-gateway-api-inference-extension/
> 发布日期：2025-06-05
> 原文作者：Daneyon Hansen（Solo.io）、Kaushik Mitra（Google）、Jiaxin Shan（Bytedance）、Kellen Swain（Google）

---

## 核心要点

- LLM 推理流量与普通 HTTP 请求的结构不同：会话长、吃资源、**部分有状态**（GPU 上常驻内存中的 token cache），轮询式负载均衡会把请求打到队列最长的副本上。
- Gateway API Inference Extension 在既有 Gateway API 之上加一层推理感知路由，把普通 Gateway 变成 **Inference Gateway**，以「模型即服务」的思路自托管 GenAI/LLM。
- 只引入两个 CRD：**InferencePool**（平台管理员管「在哪跑、怎么扩」，相当于面向推理的 Service）与 **InferenceModel**（AI/ML 负责人管「提供什么模型」，把 `gpt-4-chat` 这类公开名映射到池内真实模型）。
- 请求流程多一步：Gateway 选出 InferencePool 后，交给 **Endpoint Selection Extension（ESE）** 依据队列长度、内存占用、已加载 adapter 等实时指标挑出最合适的 Pod。
- 基准测试用 10 个 Llama2 副本（H100 80GB、vLLM v1）承载 ShareGPT 流量，从 100 QPS 压到 1000 QPS：吞吐与普通 Service 相当，但在 400–500 QPS 以上 p90 尾延迟明显更低。
- 通向 GA 的路线图包括 prefix-cache 感知负载均衡、LoRA adapter 流水线、HPA 集成、异构加速器与解耦式 serving。

## 导读

把 vLLM 部署到 Kubernetes 上，Service 的轮询均衡很快会成为瓶颈：每个副本的队列长度、KV cache 占用都不同，而 Service 对此一无所知。Inference Extension 的思路不是换掉 Gateway API，而是在它上面加一个可插拔的「选 Pod」环节。这篇文章解释了为什么需要它、两个 CRD 各自归谁管、一次请求在链路上多了哪一步，并给出了一组实测数据。读完你能判断自己的推理平台该不该引入这层抽象。

---

现代生成式 AI 与大语言模型（LLM）服务在 Kubernetes 上带来了独特的流量路由挑战。与典型的短生命周期、无状态 Web 请求不同，LLM 推理会话往往是长时运行的、资源密集的，而且部分有状态。举例来说，单个由 GPU 支撑的模型服务器可能同时保持多个推理会话活跃，并在内存中维护 token cache。

传统负载均衡器关注的是 HTTP 路径或轮询，缺少这类工作负载所需的专门能力。它们也没有考虑模型身份或请求的关键级别（例如交互式对话 vs. 批处理任务）。各组织往往只能拼凑临时方案，缺少标准化的做法。

## Gateway API Inference Extension

[Gateway API Inference Extension](https://gateway-api-inference-extension.sigs.k8s.io/)正是为填补这一空白而生：它构建在已有的 [Gateway API](https://gateway-api.sigs.k8s.io/) 之上，增加推理专用的路由能力，同时保留大家熟悉的 Gateway 与 HTTPRoute 模型。只要给现有 gateway 加上这个推理扩展，你就把它变成了一个 **Inference Gateway**，从而可以带着「模型即服务」的思路自托管 GenAI/LLM。

该项目的目标是改进并标准化整个生态中面向推理工作负载的路由。关键目标包括：支持模型感知的路由、支持按请求的关键级别处理、支持安全的模型灰度发布，以及基于实时模型指标优化负载均衡。通过这些目标，项目希望为 AI 工作负载降低延迟、提升加速器（GPU）利用率。

## 工作原理

这个设计引入了两个职责不同的新自定义资源（CRD），各自对应 AI/ML 服务流程中的特定用户角色：

1. [InferencePool](https://gateway-api-inference-extension.sigs.k8s.io/api-types/inferencepool/)
   定义一个 Pod（模型服务器）池，这些 Pod 运行在共享算力上（例如 GPU 节点）。平台管理员可以配置这些 Pod 如何部署、扩缩与均衡。InferencePool 保证一致的资源使用方式，并执行平台级策略。它类似于 Service，但专为 AI/ML 服务需求定制，并且理解模型服务协议。
2. [InferenceModel](https://gateway-api-inference-extension.sigs.k8s.io/api-types/inferencemodel/)
   一个面向用户的模型端点，由 AI/ML 负责人管理。它把公开名称（例如 "gpt-4-chat"）映射到 InferencePool 内的真实模型。这让工作负载负责人可以指定他们想服务的模型（以及可选的微调版本），外加流量拆分或优先级策略。

总之，InferenceModel API 让 AI/ML 负责人管理「提供什么」，而 InferencePool 让平台运维管理「在哪里、以何种方式提供」。

下图是这两个 CRD 与底层 Pod 的关系：

{{< figure src="/images/posts/kubernetes/650-introducing-gateway-api-inference-extension/01-crd-layers.svg"
    caption="InferenceModel 是面向调用方的名字层，InferencePool 是面向基础设施的 Pod 池层；同一个池可以被多个 InferenceModel 以不同权重引用，从而在模型级别做流量拆分。" >}}

## 请求流程

一次请求的流转建立在 Gateway API 模型（Gateway 与 HTTPRoute）之上，只是在中间多了一个或多个推理感知的步骤（扩展）。下面是配合 [Endpoint Selection Extension（ESE）](https://gateway-api-inference-extension.sigs.k8s.io/#endpoint-selection-extension)时的一次高层请求流程：

1. **Gateway 路由**
   客户端发来一个请求（例如向 `/completions` 的 HTTP POST）。Gateway（例如 Envoy）检查 HTTPRoute，找出匹配的 InferencePool 后端。
2. **端点选择**
   Gateway 不会简单地转发给任意可用 Pod，而是咨询一个推理专用的路由扩展——Endpoint Selection Extension——在可用 Pod 中选出最合适的那个。该扩展考察 Pod 的实时指标（队列长度、内存使用、已加载的 adapter）来为请求挑选理想的 Pod。
3. **推理感知调度**
   在给定用户关键级别或资源需求的前提下，被选中的 Pod 是能以最低延迟或最高效率处理该请求的那个。随后 Gateway 把流量转发到该特定 Pod。

下图展示这三步在链路中的位置：

{{< figure src="/images/posts/kubernetes/650-introducing-gateway-api-inference-extension/02-request-flow.svg"
    caption="与普通 Service 的差别就在第 2 步：Gateway 先向 ESE 要一个「该发给谁」的答案，ESE 则持续从各副本采集队列长度和 KV cache 占用等指标。" >}}

这个额外步骤提供了一种更聪明、模型感知的路由机制，而客户端仍然感觉像是一次普通的单次请求。此外，这个设计是可扩展的——任何 Inference Gateway 都可以通过增加推理专用扩展来支持新的路由策略、更高级的调度逻辑或特殊硬件需求。随着项目持续成长，我们鼓励贡献者开发与同一套底层 Gateway API 模型完全兼容的新扩展，进一步拓展高效、智能的 GenAI/LLM 路由的可能性。

> 💡 **译注**：为什么不能直接用 Service + 轮询？因为 LLM 推理的耗时几乎完全由**排队**决定：一个副本如果 KV cache 快满了，新请求进去后要等前面几个长会话腾出显存，首 token 延迟会成倍上升，而轮询完全不看这个。ESE 的作用相当于把「最少连接数」这个古老的负载均衡启发式，换成「用推理引擎自己暴露的队列深度/显存占用做决策」。代价是 Gateway 需要一条额外的 gRPC 通道去询问 ESE，且 ESE 需要访问每个 Pod 的指标端点——这也是为什么它被设计成独立扩展而不是塞进 Gateway 里。

## 基准测试

我们在一个基于 [vLLM](https://docs.vllm.ai/en/latest/) 的模型服务部署上，把这个扩展与标准 Kubernetes Service 做了对比评估。测试环境由多个运行 vLLM（[version 1](https://blog.vllm.ai/2025/01/27/v1-alpha-release.html)）的 H100（80 GB）GPU Pod 组成，部署在同一个 Kubernetes 集群上，共 10 个 Llama2 模型副本。[Latency Profile Generator（LPG）](https://github.com/AI-Hypercomputer/inference-benchmark)工具用于生成流量并测量吞吐、延迟等指标。[ShareGPT](https://huggingface.co/datasets/anon8231489123/ShareGPT_Vicuna_unfiltered/resolve/main/ShareGPT_V3_unfiltered_cleaned_split.json)数据集作为工作负载，流量从 100 QPS（每秒查询数）逐步升到 1000 QPS。

### 关键结果

- **吞吐相当：** 在整个测试的 QPS 区间内，ESE 提供的吞吐量与标准 Kubernetes Service 大致持平。
- **延迟更低：**

  - **每输出 token 延迟：** 在较高 QPS（500+）下，ESE 的 p90 延迟显著更低，说明当 GPU 内存接近饱和时，它的模型感知路由决策减少了排队与资源争抢。
  - **整体 p90 延迟：** 趋势类似，与基线相比 ESE 降低了端到端尾延迟，尤其在流量超过 400–500 QPS 之后。

这些结果表明，该扩展的模型感知路由显著降低了 GPU 支撑的 LLM 工作负载的延迟。通过动态选择负载最低或表现最好的模型服务器，它避免了传统负载均衡方法在处理大体积、长时运行推理请求时容易出现的热点。

## 路线图

在 Gateway API Inference Extension 走向 GA 的过程中，计划中的特性包括：

1. 面向远程缓存的 **prefix-cache 感知负载均衡**
2. 用于自动化发布的 **LoRA adapter 流水线**
3. 同一关键级别内工作负载之间的**公平性与优先级**
4. **HPA 支持**，基于按模型聚合的指标进行扩缩
5. **支持大型多模态输入/输出**
6. **更多模型类型**（例如扩散模型）
7. **异构加速器**（在多种加速器类型上提供服务，并做延迟与成本感知的负载均衡）
8. **解耦式 serving**，让各池可以独立扩缩

## 结语

通过让模型服务与 Kubernetes 原生工具对齐，Gateway API Inference Extension 旨在简化并标准化 AI/ML 流量的路由方式。凭借模型感知路由、基于关键级别的优先级等能力，它帮助运维团队把正确的 LLM 服务平稳、高效地交付给正确的用户。

**想了解更多？** 访问[项目文档](https://gateway-api-inference-extension.sigs.k8s.io/)深入了解，按照几个[简单步骤](https://gateway-api-inference-extension.sigs.k8s.io/guides/)试用 Inference Gateway 扩展，如果你有兴趣为项目做贡献，也欢迎[参与进来](https://gateway-api-inference-extension.sigs.k8s.io/contributing/)！

---

## 总结

- **它不是一个新网关，而是 Gateway API 的一个扩展层。** 你仍然用 Gateway + HTTPRoute 描述入口，只是后端从 Service 换成了 InferencePool。
- **两个 CRD 划清了职责边界：** InferenceModel 归 AI/ML 团队（提供哪些模型、怎么分流），InferencePool 归平台团队（Pod 怎么部署、怎么扩、怎么均衡）。
- **关键增量是「选 Pod」这一步。** Gateway 不再随机/轮询转发，而是向 ESE 要一个基于实时指标（队列长度、显存、已加载 adapter）的决策结果。
- **收益有明确的临界点：** 实测 10 副本 Llama2 场景下吞吐与 Service 持平，但 400–500 QPS 以上 p90 尾延迟才明显占优；低负载时两者差别不大。
- **注意它解决的问题域：** 面向的是长时、有状态、吃 GPU 的推理请求；普通短请求用 Service 就够了，加这层只会多一次 gRPC 调用。
- **还在演进：** prefix-cache 感知、HPA、异构加速器、解耦 serving 都在路线图上，说明当前的「按队列深度选副本」只是起点。