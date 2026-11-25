# KServe v0.15 发布：把生成式 AI 模型服务推进一步

> 原文标题：Announcing KServe v0.15: Advancing Generative AI Model Serving
> 原文链接：https://www.cncf.io/blog/2025/06/18/announcing-kserve-v0-15-advancing-generative-ai-model-serving/
> 发布日期：2025-06-18

---

## 核心要点

- KServe v0.15 从"预测式 AI"正式跨到"生成式 AI"，新增专门的 Generative AI 文档区，并提供面向 LLM 的**轻量安装**方式，KEDA 与 Envoy AI Gateway 都是可选组件。
- 四个核心特性：Envoy AI Gateway 集成、多节点推理、基于 KEDA 的 LLM 自动扩缩容、基于 LMCache 的分布式 KV cache。
- 多节点推理通过 `workerSpec` 里的 `pipelineParallelSize` / `tensorParallelSize` 把单机放不下的模型（如 Llama 3.1 405B）切到多个节点。
- vLLM 后端升级到 **0.8.5**，新增 Qwen3 与 Llama4 支持、reranking 模型、以及 OpenAI 兼容的 embeddings API。
- 同时支持 Kubernetes Gateway API 与 Envoy Gateway；分布式推理 API 与 Disaggregated Prefilling 仍在设计中。

## 导读

KServe 过去几年主要解决"预测式模型"的服务化——把一个已经训练好的分类或回归模型包成可扩缩的 `InferenceService`。生成式模型打破了这套假设：单次请求的耗时从毫秒变成秒级、资源占用由输出长度决定、模型大到一台机器装不下。v0.15 的四个特性正好对应这四类新问题。下面按"请求怎么进来、模型怎么拆、负载怎么扩、缓存怎么复用"的顺序展开。

---

我们很高兴宣布 **KServe v0.15** 发布，它在预测式 AI 与生成式 AI 模型的服务化上都迈出了一大步。这个版本增强了对生成式 AI 负载的支持，包括服务大语言模型（LLM）的进阶特性、改进的模型缓存与 KV cache 机制，以及与 Envoy AI Gateway 的集成。

> 本文最初发布在 [KServe 博客](https://kserve.github.io/website/0.15/blog/articles/2025-05-27-KServe-0.15-release/)。

## 拥抱生成式 AI 负载

KServe v0.15 为生成式 AI 负载带来一等的支持，这是超越传统预测式 AI 的一次关键演进。预测式模型从已有数据中推断结果，而 LLM 这类生成式模型则根据 prompt 创造新内容。这个根本差异引入了新的服务化挑战。KServe 现在提供了高效、规模化地服务这些模型所需的基础设施与优化。

为了支撑这些负载，我们在文档中新增了专门的 **Generative AI** 章节，详述为生成式模型定制的新能力与配置。

KServe 现在提供一种在 Kubernetes 上托管 LLM 的**轻量**安装方式，请参照[生成式推理安装指南](https://kserve.github.io/website/0.15/admin/kubernetes_deployment)开始。KEDA 是可选组件，用于基于 LLM 特有的指标做扩缩容；Envoy AI Gateway 则被集成进来，提供 token 限流、统一 API 和智能路由等进阶流量管理能力。

下图是 v0.15 里一条生成式推理请求的典型路径：

{{< figure src="/images/posts/cncf/1230-announcing-kserve-v0-15-advancing-generative-ai-model-serving/01-serving-path.svg" caption="客户端以 OpenAI 兼容协议访问 Envoy AI Gateway，网关按模型路由并做 token 级限流，再交给 InferenceService 定义的 predictor（通常是 vLLM Pod）执行推理。" >}}

## v0.15 的关键生成式 AI 特性

- **Envoy AI Gateway 集成**
- **多节点推理**
- **基于 KEDA 的 LLM 自动扩缩容**
- **基于 LMCache 的分布式 KV Cache**

## Envoy AI Gateway 支持

KServe v0.15 增加了对 [**Envoy AI Gateway**](https://aigateway.envoyproxy.io/) 的初步支持。后者是一个基于 [Envoy Gateway](https://gateway.envoyproxy.io/) 构建的 CNCF 开源项目，专门用于规模化地管理生成式 AI 流量。

[Envoy Gateway](https://gateway.envoyproxy.io/) 与 [Kubernetes Gateway API](https://gateway-api.sigs.k8s.io/) 现在也一并被 KServe 支持。与传统网关方案不同，Envoy AI Gateway 提供的是为 AI 服务化定制的进阶能力，包括：

- 基于请求内容、模型元数据或用户上下文的动态模型路由。
- 内建多租户推理支持，含细粒度访问控制与身份认证。
- 统一 API，便于路由和管理 LLM/AI 流量。
- 集成的可观测性，提供模型级别的性能洞察。
- 针对推理特定策略的可扩展性，例如按 token 限流和模型生命周期管理。
- 自动故障转移机制，保障服务可靠性。

这一集成让预测式与生成式负载拥有统一、智能的入口——从传统模型扩展到复杂 LLM——同时把基础设施的复杂度对用户隐藏起来。更多细节请参阅 [Envoy AI Gateway 集成文档](https://kserve.github.io/website/0.15/admin/ai-gateway_integration)。

> 💡 **译注**：为什么生成式负载需要一个专门的网关？传统 Ingress 只看 HTTP 路径和 header，而 LLM 的成本与限流单位是 **token**：同一个 `/v1/chat/completions` 端点，一次请求可能消耗 50 个 token 也可能消耗 50 万个。Envoy AI Gateway 把 token 计数、模型名、租户身份纳入路由与限流决策，这正是普通网关做不到的。

## 多节点推理

为了支持单个节点装不下的 LLM（例如 Llama 3.1 405B），KServe v0.15 引入了跨分布式 GPU 的多节点推理，解锁大规模的大模型服务化能力。随着模型规模持续增长，对于要求实时用户体验的生产部署而言，多节点推理能力正变得越来越重要。更多细节请参阅[多节点推理文档](https://kserve.github.io/website/0.15/modelserving/v1beta1/llm/huggingface/multi-node)。

社区还在推进一个[新的分布式推理 API](https://github.com/kserve/kserve/issues/4433)，用于支撑多节点推理的扩缩容，并支持面向大型 LLM 部署的 Disaggregated Prefilling（预填充与解码分离）。

```
apiVersion: serving.kserve.io/v1beta1
kind: InferenceService
metadata:
  name: huggingface-llama3
spec:
  predictor:
    model:
      modelFormat:
        name: huggingface
      storageUri: pvc://llama-3-8b-pvc/hf/8b_instruction_tuned
    workerSpec:
      pipelineParallelSize: 2
      tensorParallelSize: 1
```

{{< figure src="/images/posts/cncf/1230-announcing-kserve-v0-15-advancing-generative-ai-model-serving/02-multi-node.svg" caption="一个 InferenceService 通过 workerSpec 声明并行切分方式：pipelineParallelSize 决定切成几个流水线阶段（即几个节点），tensorParallelSize 决定每个阶段内部把单层张量切到几张卡。" >}}

上面这份 YAML 的含义是：模型被切成 2 个 pipeline stage，分别落在两个 worker 上，每个 stage 内部不做张量并行。流水线并行的代价是节点间要传递激活值，所以 stage 越多、通信开销越大；张量并行的代价则是每一步都要做 all-reduce。选哪种切法取决于模型大小、单卡显存和节点间带宽——这也是为什么两者要分开配置，而不是给一个"总卡数"。

## 基于 KEDA 的 LLM 自动扩缩容

LLM 的自动扩缩容很难，因为它们对资源需求高、推理流量模式多变。LLM 推理的动态特性——输入长度不同、token 生成速度不同——进一步增加了预测资源需求的难度，因此需要复杂且自适应的扩缩容方案。KServe 现在集成了 [**KEDA**](https://keda.sh/)（Kubernetes Event-Driven Autoscaling），通过扩展 Kubernetes 原生 Horizontal Pod Autoscaler（HPA）的能力，为 LLM 扩缩容的诸多难题提供了有力解法。KEDA 可以监控自定义指标，这意味着你可以从 LLM 推理服务器暴露 LLM 指标，并让 KEDA 基于这些精确指标来扩缩容。

这让用户能基于负载特征做出更智能的扩缩容决策，从而更高效地管理 LLM 工作负载，获得更好的性能与成本表现。请参照[教程文档](https://kserve.github.io/website/0.15/modelserving/autoscaling/keda/autoscaling_llm)了解如何基于 vLLM 指标做自动扩缩容。

```
apiVersion: serving.kserve.io/v1beta1
kind: InferenceService
metadata:
  name: huggingface-llama3-keda
  annotations:
    serving.kserve.io/autoscalerClass: "keda"
    sidecar.opentelemetry.io/inject: "huggingface-llama3-keda"
spec:
  predictor:
    model:
      modelFormat:
        name: huggingface
      args:
        - --model_name=llama3
        - --model_id=meta-llama/meta-llama-3-70b
    minReplicas: 1
    maxReplicas: 5
    autoScaling:
      metrics:
        - type: PodMetric
          podmetric:
            metric:
              backend: "opentelemetry"
              metricNames:
                - vllm:num_requests_running
              query: "vllm:num_requests_running"
            target:
              type: Value
              value: "4"
```

> 💡 **译注**：为什么默认的 HPA 不够用？HPA 的标准指标是 CPU / 内存，而 LLM 推理 Pod 在排队请求很多时 GPU 利用率可能早已打满、CPU 却并不高；反过来，一个正在生成超长回答的副本 CPU 很闲，却已经无法再接新请求。`vllm:num_requests_running`（正在执行的请求数）才是真正反映"还能不能再接一个"的指标，这也是示例里把目标值设为 4 的原因——超过 4 个并发请求，排队延迟就开始影响 TTFT。

## 基于 [LMCache](https://lmcache.ai/) 的分布式 KV Cache

Key-Value（KV）缓存卸载是 LLM 服务化中常用的一种技术：把模型推理过程中生成的中间 key、value 张量存起来以便复用。在基于 transformer 的模型里，这些 KV cache 代表了每个已处理 token 的上下文，复用它们可以让模型避免对重复或相似 prompt 做冗余计算。

在多个请求和多个服务实例之间启用 KV cache 卸载，可以降低首 token 时延（Time To First Token，TTFT），提升跨副本共享缓存的可扩展性，并改善多轮问答或 RAG 场景的用户体验。

KServe 集成了 [LMCache](https://lmcache.ai/)——由 LMCache Lab 开发的当前最先进的 KV cache 层库——以降低推理成本，并在规模化下同时保障时延与吞吐的 SLO。请参照 [LMCache 集成文档](https://kserve.github.io/website/0.15/modelserving/v1beta1/llm/huggingface/kv_cache_offloading/#overview)来优化你的 GenAI 推理负载。

{{< figure src="/images/posts/cncf/1230-announcing-kserve-v0-15-advancing-generative-ai-model-serving/03-kv-cache.svg" caption="KV cache 的三层归属：GPU HBM 只放当前请求，LMCache 把历史 prefix 缓存到主机内存或远端存储，命中时省掉 prefill 的前向计算，直接进入 decode。" >}}

```
apiVersion: serving.kserve.io/v1beta1
kind: InferenceService
metadata:
  name: huggingface-llama3-lmcache
spec:
  predictor:
    minReplicas: 2
    model:
      modelFormat:
        name: huggingface
      args:
        - --model_name=llama3
        - --model_id=meta-llama/meta-llama-3-70b
        - --kv-transfer-config
        - '{"kv_connector":"LMCacheConnectorV1", "kv_role":"kv_both"}'
        - --enable-chunked-prefill
```

## 进阶的模型缓存机制

为了减少模型加载时间、提升大模型服务化的整体效率，KServe v0.15 引入了进阶的模型缓存特性：

- **LocalModelCache 增强**：改进 LocalModelCache 自定义资源以支持多个节点组，在模型放置与缓存策略上提供更大灵活性。
- **Node Agent 改进**：增强了本地模型 node agent 的性能与可靠性。

## 增强的 vLLM 后端支持

vLLM 后端经过大幅升级，以更好地服务生成式 AI 模型：

- **版本升级**：升级到 vLLM 0.8.5，借助 v1 后端带来性能改进与新特性。
- **Qwen3 与 Llama4**：新增对 Qwen3 和 Llama4 模型的支持。
- **Reranking 支持**：新增对 reranking 模型的支持。
- **Embedding 支持**：新增对 OpenAI 兼容 embeddings API 的支持，使应用范围更广。

## 其他改进

本版本还包含若干其他增强：

- 支持深度健康检查 [#3348](https://github.com/kserve/kserve/pull/3348)
- Collocated Transformer & Predictor 特性 [#4255](https://github.com/kserve/kserve/pull/4255)
- 支持 Kubernetes Gateway API [#3952](https://github.com/kserve/kserve/pull/3952)
- 安全更新

完整变更列表请参阅官方 release notes。

## 加入社区

我们邀请你探索 KServe v0.15 的新特性，并为项目的持续发展做贡献：

- 访问 [KServe 官网](https://kserve.github.io/website/master/)
- 浏览 [KServe GitHub 仓库](https://github.com/kserve/kserve)
- 在 CNCF Slack 的 [#kserve](https://cloud-native.slack.com/archives/C06AH2C3K8B) 频道参与讨论
- 订阅 [KServe 日历](https://zoom-lfx.platform.linuxfoundation.org/meetings/kserve?view=month)，参加社区会议

我们感谢所有让这个版本成为可能的贡献者。你们的努力持续推动 KServe 成为服务机器学习模型的领先平台。

**Happy serving!**

---

## 总结

- **v0.15 的分界线是"负载形态"而非"功能数量"**：预测式模型是短请求、固定资源、单机可承载；生成式模型是长请求、资源随输出长度变化、单机装不下。四个特性分别对应入口、切分、扩缩、缓存四个环节。
- **网关的选择要看清层次**：Envoy Gateway 负责通用流量，Envoy AI Gateway 在其上加 token 限流与模型路由；只做灰度发布的话前者够用，要做多租户 LLM 平台才需要后者。
- **并行的两个维度不能混淆**：`pipelineParallelSize` 省显存但吃节点间带宽，`tensorParallelSize` 吃卡间 all-reduce 带宽；示例里 `pipelineParallelSize: 2` + `tensorParallelSize: 1` 是"两个节点、每节点一张卡"的最小可行配置。
- **KV cache 复用是成本优化而非功能开关**：它不改变模型质量，缩短的是 TTFT；收益最大的场景是 RAG 与多轮问答这类共享长 prefix 的流量，纯随机 prompt 的收益有限。
- **仍属早期**：分布式推理 API 与 Disaggregated Prefilling 只在设计阶段，多节点推理目前需要手动规划切分方式，还没有自动的拓扑决策。
