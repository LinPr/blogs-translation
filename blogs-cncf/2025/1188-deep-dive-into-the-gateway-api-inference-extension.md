# 深入解析 Gateway API Inference Extension

> 原文标题：Deep Dive into the Gateway API Inference Extension
> 原文链接：https://www.cncf.io/blog/2025/04/21/deep-dive-into-the-gateway-api-inference-extension/
> 发布日期：2025-04-21

---

## 核心要点

- Gateway API Inference Extension 只新增两个 CRD——**InferenceModel** 与 **InferencePool**，再加上一个可插拔的 **endpoint picker（ESE）**，就把普通 L7 路由升级成「Inference Gateway」，让自托管 LLM 具备「模型即服务」的形态。
- 与 round robin / least request 这类传统负载均衡不同，ESE 在 Envoy 真正选定端点之前介入，用 **LLM 自身的实时指标**（队列深度、KV cache 占用、LoRA 适配器是否已加载）来挑后端。
- 请求进入 ESE 后先按 **OpenAI API 格式**解析请求体取出 `modelName`，再与 InferenceModel 的 `modelName` 比对，映射到具体后端模型或 LoRA 适配器名称。
- 过滤链只有四个判据：**请求 criticality、队列等待数、LoRA 亲和性、KV cache 使用率**；Critical 请求的门槛是队列 < 50，Sheddable 请求的门槛是 KV cache < 80% 且队列 < 5，不满足就直接丢弃（load shedding）。
- 三个算例展示了同一个设计的两面：队列全高时过滤器会退化到「队列区间的第一段」而不是一律拒绝，仍能选出已加载 LoRA 的 Pod；而不可丢弃的请求在无容量时宁可不发，也不把队列压得更深。
- 由于 GPU 稀缺且昂贵，把「哪个副本已经有这个适配器、哪个副本队列更短」纳入路由决策，直接影响 prompt 处理吞吐与整体成本。

## 导读

在 Kubernetes 上跑 AI 推理和跑普通无状态 Web API 是两件事：GPU 后端有队列、有 KV cache、还可能有按需加载的 LoRA 适配器，传统的轮询式负载均衡会把请求送到最不该去的副本上。这篇文章拆解 Gateway API Inference Extension 如何用两个新 CRD 加一个端点选择扩展，把「实时指标」接进 L7 路由的选端点环节。读完之后你会清楚请求从 HTTPRoute 到 InferencePool 再到 ESE 过滤链的完整路径，以及那四个过滤判据在临界情况下如何退化。文中三个算例值得逐个推演，它们解释了这套机制在「容量不足」时到底选择保请求还是保稳定。

---

在 Kubernetes 上运行 AI 推理工作负载有其独特的特征与挑战，Gateway API Inference Extension 项目正是为了应对其中一部分挑战而生的。我最近在 [kgateway 项目里](https://kgateway.dev/blog/smarter-ai-reference-kubernetes-gateway-api/)写过这些新能力；这篇文章我们往深处走，看看它究竟是怎么工作的。

多数人谈到 Kubernetes 上的请求路由，想到的是 Gateway API、Ingress 或 Service Mesh（我们统称 L7 router）。这些实现的工作方式高度相似：你写一些路由规则，规则去评估请求的属性（header、path 等），然后 L7 router 决定把请求发给哪个后端端点。这个「决定」由某种负载均衡算法完成（[round robin、least request、ring hash、zone aware、priority](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/load_balancing/load_balancing) 等等）。

传统负载均衡算法未必适合 AI/LLM 模型后端。与典型的无状态 Web API 不同，跑在 GPU 上的 LLM 行为方式不一样，需要更细致的处理方式，而这里省下来的钱可能非常多。如果我们能利用模型与 GPU 的实时指标，做出更聪明的路由与负载均衡决策，会怎样？举例来说：如果某个后端 LLM 已经加载了特定的微调（LoRA）适配器，那么针对该模型的请求就应该路由到那里，而不是路由到没有适配器的端点——避免按需加载带来的额外 GPU 开销。同样，如果某个后端已经被排队的 prompt 压满，再往它那里发请求只会让性能更差。而在所有后端 LLM 都高负载的情况下，我们能否在合适的场景下做负载丢弃（load shedding）以保住系统稳定性？

这正是 [Gateway API Inference Extension](https://gateway-api-inference-extension.sigs.k8s.io/) 项目在做的事。它引入了两个新的 Kubernetes CRD——[InferenceModel 与 InferencePool](https://gateway-api-inference-extension.sigs.k8s.io/concepts/api-overview/)，以及「endpoint picker」这一可以扩展 L7 路由的概念。这个 endpoint picker 利用底层 LLM 的指标，为 L7 路由基础设施做出更聪明的路由与负载均衡决策。例如 [kgateway](https://kgateway.dev/) 和 [Istio](https://istio.io/) 这类项目，都可以把它插进自己的实现里。

## Inference Extension 如何扩展 Gateway API

Gateway API Inference Extension 引入了两个新的自定义资源定义（CRD）：InferenceModel 和 InferencePool。借助这两个新资源与 endpoint picker，L7 路由基础设施就变成了一台「Inference Gateway」，让你可以以「模型即服务」的思路自托管 GenAI/LLM。

[InferenceModel CRD](https://gateway-api-inference-extension.sigs.k8s.io/api-types/inferencemodel/) 面向 AI 工程师，让他们定义逻辑上的模型推理端点。它把用户看到的模型名映射到后端模型，并为微调适配器之间的流量切分提供灵活性。举例来说，也许你想对客户端暴露一个名为 `llama2` 的模型，但后端的模型可能叫 `vllm-llama2-7b-2024-11-20` 或 `vllm-llama2-7b-2024-12-10`。用 InferenceModel 就能做到这一点，并在这些模型之间切分流量。也许你还想引入一个更新的模型，比如 `vllm-llama2-7b-2025-03-24`。

```
apiVersion: inference.networking.x-k8s.io/v1alpha2
kind: InferenceModel
metadata:
  name: inferencemodel-llama2
spec:
  modelName: llama2
  criticality: Critical
  poolRef:
    name: vllm-llama2-7b-pool
  targetModels:
  - name: vllm-llama2-7b-2024-11-20
    weight: 75
  - name: vllm-llama2-7b-2025-03-24
    weight: 25
```

此外，它还让工作负载的所有者可以声明请求的 criticality（关键性），从而确保实时服务优先于尽力而为的批处理任务。下文我们会看到，这一点在不同 LLM 指标下会如何体现。

另一方面，[InferencePool CRD](https://gateway-api-inference-extension.sigs.k8s.io/api-types/inferencepool/) 面向管理模型服务基础设施的平台运维者。它代表一组模型服务实例，充当面向 AI 工作负载的专用后端服务。换句话说，你可以通过 InferencePool CR，把 HTTPRoute 的请求直接路由到一个推理端点池。这个池通过声明「使用哪个 endpoint picker」来管理推理感知的端点选择，并基于请求队列深度、GPU 显存可用性等实时指标做出智能路由决策。

```
apiVersion: inference.networking.x-k8s.io/v1alpha2
kind: InferencePool
metadata:
  name: vllm-llama2-7b-pool
spec:
  targetPortNumber: 8000
  selector:
    app: vllm-llama2-7b
  extensionRef:
    name: vllm-llama2-7b-endpoint-picker
```

要把「发往 inference gateway 的 prompt/请求送到后端 LLM」这条路由建起来，我们需要先创建一个把流量路由到 InferencePool 的 HTTPRoute。

```
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: llm-route
spec:
  parentRefs:
  - name: inference-gateway
  rules:
  - backendRefs:
    - group: inference.networking.x-k8s.io
      kind: InferencePool
      name: vllm-llama2-7b
    matches:
    - path:
        type: PathPrefix
        value: /
```

现在，当请求抵达 inference gateway，它会按 HTTPRoute 里的规则匹配，然后把请求发给 InferencePool。接下来就是有意思的部分了。在 Envoy 支撑的 L7 router（比如 kgateway 或 Istio）里，通常由路由策略与负载均衡来挑选请求要去的端点；但面对 InferencePool，请求会先交给一个专门的扩展——「endpoint selection extension picker」，简称 ESE。这个 ESE 有逻辑，能基于 LLM 自身的指标挑选正确的后端 LLM 端点。我们再深入看看它是怎么做的。

## 端点选择是如何工作的

请求到达 Endpoint Selection Extension（ESE）时，它会从请求体里提取 `modelName`。目前 ESE 期望请求体遵循 [OpenAI API 格式](https://platform.openai.com/docs/api-reference/chat/create)。一旦识别出 `modelName`，ESE 就把它与现有 InferenceModel 对象的 `modelName` 字段比对，确定对应的后端模型名或 LoRA 适配器。举例来说，如果 ESE 检测到请求里的模型名是 `llama2`，它会找到匹配的 InferenceModel，并把请求路由到合适的端点，比如 `vllm-llama2-7b-2024-11-20` 或 `vllm-llama2-7b-2025-03-24`。

为某个模型挑选具体端点的逻辑，定义在 ESE 里的一系列「过滤器（filter）」中。这些过滤器按以下判据评估，决定最终端点：

- 请求的 criticality（Critical 或 Sheddable）
- LLM 的队列等待长度
- LoRA 适配器的可用性/亲和性
- LLM 的 KV cache 使用率

过滤流程从「这是不是一个 critical 请求」开始。如果请求是 Critical，接着检查是否存在等待队列低于 50 的 LLM 端点。如果找到了，再检查这些端点是否加载了该模型所需的 LoRA 适配器。如果通过这一系列过滤后只剩一个端点，它就是最终返回的端点。如果没有找到已加载正确 LoRA 适配器的端点，它会退而求其次，选择一个*能够*加载所需 LoRA 适配器的端点。

如果过滤器看到的是 *Sheddable* 请求，它会去找 KV cache 使用率低于 80%、且排队请求少于 5 个的 LLM。如果找不到满足该条件的 LLM 端点，这个 *Sheddable* 请求就被丢弃。

我们来走几个场景：

### **示例 1：带 LoRA 适配器的 Critical 请求**

给定这些 Pod：

- Pod A：队列=10，KV Cache=30%，已加载 LoRA-X
- Pod B：队列=5，KV Cache=70%，没有 LoRA-X
- Pod C：队列=60，KV Cache=20%，已加载 LoRA-X

对于一个需要 LoRA-X 的 critical 请求：

1. **Critical 请求检查**：通过（请求是 critical 的）
2. **低队列过滤器**：Pod A 与 Pod B 通过（队列 < 50）
3. **LoRA 亲和性检查**：只有 Pod A 通过（持有 LoRA-X）
4. **最少排队过滤器**：Pod A 通过（只剩一个 Pod）
5. **最低 KV Cache 过滤器**：Pod A 通过（只剩一个 Pod）
6. **最终选择**：Pod A

### **示例 2：非 Critical 请求**

给定这些 Pod：

- Pod A：队列=6，KV Cache=85%
- Pod B：队列=4，KV Cache=75%
- Pod C：队列=7，KV Cache=60%

对于一个非 critical 请求：

1. **Critical 请求检查**：不通过（请求不是 critical 的）
2. **容量过滤器**：只有 Pod B 通过（队列 ≤ 5 且 KV cache ≤ 80%）
3. **最少队列 + LoRA + KV Cache 过滤器链**：Pod B 继续（只剩一个 Pod）
4. **最终选择**：Pod B

### **示例 3：Critical 请求，但所有副本队列都很高**

给定这些 Pod：

- Pod A：队列=70，KV Cache=40%，已加载 LoRA-Y
- Pod B：队列=80，KV Cache=60%，已加载 LoRA-Y
- Pod C：队列=65，KV Cache=70%，没有 LoRA-Y

对于一个需要 LoRA-Y 的 critical 请求：

1. **Critical 请求检查**：通过（请求是 critical 的）
2. **低队列过滤器**：不通过（所有队列 > 50）
3. **最少排队过滤器**：Pod A 与 Pod C 通过（落在队列区间的第一段）
4. **低成本 LoRA 过滤器**：只有 Pod A 通过（持有 LoRA-Y）
5. **最低 KV Cache 过滤器**：Pod A 通过（只剩一个 Pod）
6. **最终选择**：Pod A

下图是请求从 Gateway 到具体 LLM 副本的完整路径，注意 ESE 是在 Envoy 已收窄到「哪个端点」这一步才接管决策的：

{{< figure src="/images/posts/cncf/1188-deep-dive-into-the-gateway-api-inference-extension/01-request-path.svg"
    caption="请求路径：HTTPRoute 把 modelName 交给 InferencePool，ESE 从请求体取出 modelName 与 Real-Time Metrics 后挑出具体副本，而不是让 Envoy 按 round robin 直接选。" >}}

上面三个算例里反复出现同一套判据，把它们按顺序画出来就是一条会「短路」的过滤链：

{{< figure src="/images/posts/cncf/1188-deep-dive-into-the-gateway-api-inference-extension/02-filter-chain.svg"
    caption="ESE 过滤链：Critical 与 Sheddable 在第二级分叉，Sheddable 无容量时直接丢弃，Critical 无容量时退化为按队列区间取第一段再比 LoRA 亲和。" >}}

> 💡 **译注**：为什么「确认 criticality」要放在第一步，而不是先挑最快的副本？因为这两类请求的失败代价完全不同。Critical 请求对应线上实时服务，宁可多等一会儿也要给出结果；Sheddable 请求对应离线或尽力而为的批处理，让它排队只会把 GPU 从实时流量里抢走，所以宁可丢弃——这就是 load shedding 的含义。把它放在过滤链最前面，意味着后面所有判据的阈值都可以按请求类别各用一套：Critical 看队列 < 50 就够，Sheddable 却要求队列 < 5 且 KV cache < 80%，后者更严，因为它的存在本身不该挤占前排容量。

## 收尾

Gateway API Inference Extension 项目带来了一些相当强大的模型选择与负载均衡能力，目标是提升在 Kubernetes 上运行时的 GPU 与 LLM 利用率。GPU 供给紧张，因此非常昂贵。Inference Extension 项目能显著改善 prompt 处理效率，并帮组织省下大量成本。你现在就可以在[项目官网](https://gateway-api-inference-extension.sigs.k8s.io/performance/benchmark/)看到一些初步的性能数据。

---

## 总结

- **它解决的是「选端点」问题，不是「选模型」问题。** InferenceModel 负责逻辑模型名到后端模型/LoRA 适配器的映射与权重切分，InferencePool 负责把一组模型服务实例包装成可被 HTTPRoute 引用的后端，真正在两者之间做决策的是 ESE。三者职责不要混。
- **ESE 的位置决定了它能做什么。** 它接在 Envoy 收窄端点的环节之后，因此可以读到 LLM 暴露的实时指标（队列、KV cache、已加载适配器），而传统 LB 只能在静态权重与简单算法间选择。这也是为什么 kgateway、Istio 这类 Envoy 系路由可以直接复用。
- **请求格式是有前提的。** 当前 ESE 期望请求体是 OpenAI API 格式，因为它要从中解析 `modelName`。如果你的自研推理服务请求体格式不同，这条链路不会自动生效。
- **阈值是硬编码的策略，不是自适应学习。** 文中出现的 50、5、80% 都是过滤器里的判定值，示例 3 说明队列全高时过滤链会退化到「队列区间第一段」而不是一律拒绝——这类退化行为在上生产前应当结合自己的负载特征压测确认。
- 一句话：这套扩展的价值在于把「哪个副本已经有这个适配器、哪个副本队列更短」变成路由的一等公民，而省下的正是 GPU 上最贵的那部分浪费。
