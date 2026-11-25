# OpenCost 1.121.0：业界首个 Kubernetes 推理成本追踪

> 原文标题：OpenCost 1.121.0: First-of-a-kind Kubernetes inference cost tracking
> 原文链接：https://www.cncf.io/blog/2026/08/05/opencost-1-121-0-first-of-a-kind-kubernetes-inference-cost-tracking/
> 发布日期：2026-08-05
> 原文作者：Sima Nadler（IBM Research 高级项目经理）、Alex Meijer（OpenCost Maintainer）

---

## 核心要点

- OpenCost **1.121.0** 新增推理成本指标 `llm_total_hourly_cost` 与 `llm_cost_per_million_tokens`，都带 `model_name`、`model_version`、`namespace`、`cost_basis`、`workload_type` 标签。
- 成本必须分两种口径：**allocation-based**（含 GPU 预留、模型加载、网关、KV cache 存储等持有成本）与 **usage-based**（只算活跃推理消耗的计算），两者之比直接就是 GPU 利用率，不用另设指标。
- build-vs-buy 只能用 allocation-based 去比外部 API 价格：25% 利用率下 usage-based 显示 `$1.00/百万 token`，真实成本是 `$4.00`，而 SaaS API 报价 `$2.00` —— 用错口径会系统性高估自建收益。
- 输入 token（prefill 阶段）与输出 token（decode 阶段，含 reasoning token）分开计价，这在 prefill/decode 分离部署时是准确归因的前提；KV cache 命中也会摊薄输入 token 的处理成本。
- 概念验证在**109 块 GPU、30 个已部署模型**的集群上完成并验证了指标；不用 llm-d 的 vLLM 用户同样受益，因为核心 token 指标来自 vLLM 本身。
- 一个正在预热中的模型可能有 **95%** 的时间处于「加载了权重但没请求」的状态，照样按 VRAM 计费，却产出 0 个有效 token。

## 导读

GPU 账单在涨、模型在服务几十亿 token，但「每个 token 到底花了多少钱」这个问题，平台团队今天基本答不上来：他们看得到基础设施开销，也看得到 token 吞吐，两边的连线是断的。CNCF 孵化项目 OpenCost 与沙箱项目 llm-d 的这次集成，就是用已有的 vLLM 指标加上 OpenCost 的成本分配引擎，把这条线接上，并刻意区分了「持有成本」与「使用成本」两种口径。这篇文章真正有价值的不是那两个指标名，而是它给出的推理：为什么用 usage-based 成本做 build-vs-buy 决策会得出反向结论，以及四象限成本矩阵怎么用来判断问题是利用率还是模型选型。

---

你的 GPU 账单在涨。你的模型正在服务几十亿 token。然而有一个问题始终没有答案：每个 token 到底花多少钱？

这不是假想出来的问题。今天的平台团队在 AI 推理成本上基本是摸黑走路——他们看得到基础设施支出，也能追踪 token 吞吐，但这两个数字之间的关系是完全不可见的。没有从真实资源消耗推导出来的按模型、按 token 成本，每一个决定都成了赌博。

- 自建比用 SaaS API 更便宜吗？你在猜。
- 在你的流量水平下，哪个模型真正成本高效？数据不存在。
- 哪个团队的 agent 工作负载在吃掉你的 AI 预算？没人知道。

结果就是一张数额很大、却解释不清的月度账单，同时高管在追问 AI 的投资回报率（ROI），而你拿不出数字来回答。

**成本 ≠ 价格：** SaaS 厂商为了抢市场份额可能定价低于成本，也可能针对高级模型定价远高于成本。把自建成本和 SaaS 相比时要记住这个区别。企业使用 SaaS 推理的「成本」，就是厂商的「价格」。

为了填上这道沟，我们把 [OpenCost](https://opencost.io/)（CNCF 孵化项目）与 [llm-d](https://llm-d.ai/)（CNCF 沙箱项目，面向 Kubernetes 上的分布式 LLM 推理）集成起来。本文讲这套集成怎么工作、产出哪些指标，以及平台团队怎么用它们做数据驱动的决策。

注意：不使用 llm-d 的 vLLM 用户也能从这些能力中受益，因为用来计算模型成本与每 token 成本的核心指标来自 vLLM。

## GPU 不过是价格标签更大、可见性更差的 CPU

OpenCost 已有的 Kubernetes 成本分配逻辑本来就处理 CPU、RAM 和通用 GPU 成本。缺的是推理这一层：把基础设施成本与流经 vLLM 的 token 流连接起来，并用对 AI 平台决策有意义的语言把这些成本暴露出来。

Kubernetes 的资源分配一直有效率问题。团队基于估算来设定 CPU 和内存 request，结果往往是工作负载过度预留、闲置容量悄悄累积。换成 GPU，算错的代价高出一个数量级。而度量工具没跟上，导致效率与 ROI 都很难衡量。

一块正在为满载 LLM 服务的 GPU 很贵。一块加载了模型但没有请求进来的空闲 GPU 同样贵，因为不管有没有在推理，模型的权重都占着 VRAM。举例来说，一个低流量模型可能有 95% 的时间处于这种「热着但空闲」的状态，一边烧你的预算，一边贡献 0 个有效 token。此外，KV cache 命中会直接影响输入 token 的处理成本，所以也必须度量。

## 两种成本，两个问题

这次集成的核心洞察是：平台团队需要回答两个本质不同的问题，而它们需要不同的成本指标。

**按模型的 allocation-based 成本**包含运行该模型所归属的全部成本：为其权重预留的 GPU 显存、活跃推理期间消耗的算力，以及网关、KV cache 存储这类公共基础设施组件的分摊份额。这是「让模型可用」的成本。它能与你的基础设施账单对账，回答的问题是：「这个模型正在花我们多少钱？」

**按模型的 usage-based 成本**只包含活跃推理期间消耗的 GPU 及其他基础设施成本。它把成本归到真正被处理的 token 上，并计入 KV cache 命中带来的节省。它回答的问题是：「这个模型实际干的活花了多少钱？」两个数字之间的差额，就是「让模型保持热备」的代价。视工作负载而定，这个差额可能是有意为之的延迟取舍，也可能是提升利用率的机会，或者两者兼有。

两个指标都可以表述为每百万 token 成本，但它们回答不同的问题，绝不该混用。

usage-based 的每百万 token 成本与模型有多忙无关，它是稳定的。它反映活跃推理的计算成本，适合用来比较模型与硬件配置，或者把活跃推理成本与外部 API 价格做基准对比。

allocation-based 的每百万 token 成本随利用率波动。服务轻量流量的模型，allocation-based 的每 token 成本会更高，因为固定持有成本——GPU 预留、模型加载、基础设施组件——被摊到更少的 token 上。这才是 build-vs-buy 决策该看的指标。

两者之间的关系直接表达了 GPU 利用率，不需要另设一个指标：

```
Utilization = usage-based cost per million tokens / allocation-based cost per million tokens

Example:
  Usage-based:       $1.00 / million tokens  (compute only)
  Allocation-based:  $4.00 / million tokens  (full hosting cost)
  Utilization:       25%
```

> 💡 **译注**：这个等式成立的前提是两个口径的计价基准一致。allocation 成本覆盖整个持有时间——不管有没有请求，GPU 都按小时计费；usage 成本只覆盖真正在推理的那部分时间。两者又都除以同一时间窗内的 token 数，所以相除之后剩下的就是「活跃时间 / 持有时间」这个比例，也就是按成本折算出来的利用率。它的实用价值在于：不需要额外埋点去测 GPU 利用率，只要同时上报两种口径的成本，利用率就是一个除法。反过来，如果两个数字不是同一时间窗，或某个模型缺 allocation 成本，这个除法就失效了。

## build-vs-buy 的陷阱

AI 基础设施成本建模里一个常见错误，是用 usage-based 成本来论证自建划算。

如果你的模型 usage-based 成本是每百万 token `$1.00`，而 SaaS API 收 `$2.00`，看起来自建更便宜。但 usage-based 成本只捕获活跃计算；它排除了 GPU 预留、空闲时间和基础设施开销。在 25% 利用率下，自建的真实成本是每百万 token `$4.00`，不是 `$1.00`。

正确的比较是 **allocation-based 成本 vs 外部 API 价格**：

{{< figure src="/images/posts/cncf/1565-opencost-1-121-0-first-of-a-kind-kubernetes-inference-cost-tracking/02-two-costs.svg"
    caption="同一份推理工作负载的两种成本口径：只有 allocation-based 能与账单对账，也只有它能用来和外部 API 价格比较。" >}}

```
Self-hosted model at 25% utilization:
  Usage-based cost per million tokens:      $1.00  (compute only — misleading)
  Allocation-based cost per million tokens: $4.00  (real cost — use this)
  External API price per million tokens:    $2.00

Conclusion: The external API is cheaper at the current utilization.
Self-hosting becomes competitive above ~50% utilization.
```

这个框架同时给了你一个优化目标：通过更聪明的路由、模型共享或流量合并来提升利用率，就能降低 allocation-based 的每 token 成本，让自建变得经济。

## 这套集成实际度量什么

集成使用的是 llm-d 部署里本来就存在的指标：vLLM 的 token 吞吐（`vllm:prompt_tokens_total`、`vllm:generation_tokens_total`）、OpenCost 既有分配引擎给出的 GPU 成本，以及支持输入/输出 token 分开计价的处理耗时指标。

下图是这些指标从采集到归因，再到对外暴露的路径：

{{< figure src="/images/posts/cncf/1565-opencost-1-121-0-first-of-a-kind-kubernetes-inference-cost-tracking/01-cost-pipeline.svg"
    caption="vLLM 的 token 计数与 OpenCost 的 GPU 成本在推理成本计算层汇合，结果同时以 Prometheus 指标和 OpenCost REST API 两种形式暴露。" >}}

结果是一组新的推理成本指标，发布到 Prometheus，也可通过 OpenCost 的 REST API 获取：

| 指标 | 度量内容 |
| --- | --- |
| `llm_total_hourly_cost` | 每个模型的小时成本 |
| `llm_cost_per_million_tokens` | 混合口径的每百万 token 成本；含拆分输入与输出每百万 token 成本的标签 |

所有指标都带 `model_name`、`model_version`、`namespace`、`cost_basis`（usage 还是 allocation）和 `workload_type`（目前恒为 "inference"）标签。

输入与输出 token 成本（含 reasoning token）分开上报，因为它们对应不同的计算负载。输入 token 触发 prefill 阶段，输出 token 驱动 decode 阶段。在分离式部署（prefill 与 decode 跑在不同硬件上）中，这个区分对准确的成本归因至关重要。每 token 指标也计入了 KV cache 命中对输入 token 处理成本的影响。

## 不止 GPU：一个运行中模型的完整成本

部署在 llm-d 上的模型并不是孤立运行的。完整的成本图景必须包含围绕它的 llm-d 基础设施组件：

- **Inference Scheduler（EPP）：** 这个网关层的路由组件按每个 InferencePool 划分作用域。它只消耗 CPU，但在高吞吐部署里仍然代表真实的运维成本。
- **llm-d gateway proxy：** 这个组件负责搭建网关，可能包含一个 proxy pod。它的作用域同样按每个 InferencePool 划分。
- **KV cache 存储：** 在分层缓存（tiered-cache）部署中，这可以达到 18 TB 持久存储。集成把它当作 allocation 成本处理，因为 KV cache 容量是在部署时确定的，而不是按请求量成比例伸缩。
- **Workload Variant Autoscaler：** 这个集群级组件会 watch 所有 InferencePool（除非被限定到某个 namespace）。它的成本通过 OpenCost 的 SharedLabels 机制分摊到各个模型。

SharedLabels 的做法让 llm-d 与 OpenCost 保持解耦：llm-d 的组件在部署时打标签，OpenCost 的共享成本分摊逻辑负责归因，而不需要 OpenCost 去理解 llm-d 的内部架构。这些共享成本计入 allocation-based 成本，但不计入 usage-based 成本。

## 好的样子：怎么读这张成本矩阵

allocation-based 与 usage-based 成本的四组组合，各自讲述一个不同的故事：

| allocation 成本 | usage 成本（每百万 token） | 诊断 |
| --- | --- | --- |
| 高 | 低 | 保持可用很贵，但推理本身高效——问题是利用率。考虑模型共享或流量合并。 |
| 高 | 高 | 托管贵、运行也贵。评估这个模型是否真的是该工作负载的正确选择。 |
| 低 | 低 | 大概率是规格合理的部署。模型与它的流量画像匹配。 |
| 低 | 高 | 托管便宜，但推理本身贵。评估模型规模、量化与硬件适配。 |

跑计费分摊（chargeback）的财务团队可以按 namespace 和团队标签查询成本，为账单周期生成 showback 报表。FinOps 团队可以找出利用率不足的模型，并量化调整规格或下线带来的节省。智能路由——llm-d 正在开发——可以用 REST API 把每 token 成本与延迟、吞吐一起纳入路由决策。

## 当前进展到哪一步

**这个特性已在 OpenCost 1.121.0 中可用！**

概念验证已在一个拥有 109 块 GPU、部署了 30 个 AI 模型的集群上实现并测试，产出的指标也经过了验证。

AI 推理成本指标与 API 已经加入 OpenCost，其中包括对 KV cache 命中度量的支持。一份把 OpenCost 与 llm-d 一起部署的指南也已经写好。

在 OpenCost 侧，工作还在继续：度量被浪费的 GPU 容量、改进对 LLM 特有模式下空闲 GPU 的检测、与 OpenCost UI 集成、把成本归到工作负载与团队，以及估算优化带来的节省。

在 llm-d 侧，正在做的是捕获工作负载与租户侧指标，以及与 OpenCost 的部署集成。

两个项目都是开源的，欢迎贡献！

---

## 总结

- **「每 token 花多少钱」需要两条曲线，不是一条。** allocation-based 回答「持有这个模型要多少钱」，usage-based 回答「实际干的活花了多少钱」，差额就是热备成本。
- **利用率是个除法**：usage-based 每百万 token 成本 ÷ allocation-based 每百万 token 成本。这省掉了单独埋点测 GPU 利用率的工程，但也要求两个口径在同一时间窗内采集。
- **build-vs-buy 的常见错法**：拿 usage-based 成本去比 SaaS 价格。25% 利用率下这会把 `$4.00` 说成 `$1.00`，让结论完全反向；自建通常在 50% 以上利用率才开始有竞争力。
- **分开计 prefill 与 decode** 不是洁癖：输入和输出 token 的计算特征不同，在 prefill/decode 分离部署中混在一起就无法归因；KV cache 命中要摊薄输入成本。
- **成本对象不只是 GPU**：EPP、gateway proxy、KV cache 存储（可达 18 TB）、集群级的 WVA 都要通过 SharedLabels 摊进来，但它们属于 allocation 而不属于 usage。
- 落地路径清晰：先在测试集群起 OpenCost + llm-d，确认 `llm_cost_per_million_tokens` 能按 `model_name` / `namespace` 拆分，再用四象限矩阵决定是提利用率、换模型还是改量化——而不是先忙着优化账单。
