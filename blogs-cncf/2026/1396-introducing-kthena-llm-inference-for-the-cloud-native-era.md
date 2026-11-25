# 认识 Kthena：云原生时代的 LLM 推理

> 原文标题：Introducing Kthena: LLM inference for the cloud native era
> 原文链接：https://www.cncf.io/blog/2026/01/28/introducing-kthena-llm-inference-for-the-cloud-native-era/
> 发布日期：2026-01-28
> 原文作者：Volcano Maintainers

---

## 核心要点

- Volcano 社区发布子项目 Kthena，定位是 Kubernetes 上的 LLM 推理路由、编排与调度层，不替换 vLLM / SGLang 等推理引擎，而是覆盖在其之上。
- 在系统提示词长 4096 token 的场景下，「KV Cache Awareness + Least Request」策略对比 Random 基线：吞吐提升约 2.73 倍，TTFT 降低约 73.5%，端到端延迟降低超过 60%。
- 工作负载模型分三层：ModelServing → ServingGroup → Role，一套 PD 分离部署收敛为单个 ModelServing 资源。
- 内置 PD 分离、拓扑感知、Gang 调度、LoRA 热切换与 token 级限流；自有 Router 取代了单独部署 Envoy Gateway 的需要。
- 同一基准的吞吐绝对值（req/s）：KV Cache 感知 32.22、仅 Prefix Cache 23.87、Random 11.81，E2E 延迟从 2.15s 降到 0.57s。

## 导读

把 LLM 服务化搬到 Kubernetes 上之后，难点往往不在推理引擎本身，而在「请求该发给哪个副本」——KV Cache 的动态占用、Prefill 与 Decode 两阶段的资源画像不同、多模型与 LoRA 适配器共存，这些都让传统 Round-Robin 负载均衡器失效。Volcano 社区给出的答案是 Kthena：它把批处理调度领域已验证的拓扑感知与 Gang 调度能力，迁移到在线推理场景，并配上 KV Cache 感知的路由算法。本文给出四类核心痛点、架构组成、六项功能清单、一组基准数字，以及来自华为云、中国电信、DaoCloud、小红书、联通云与 CNCF TOC 的背书。读完你能判断它解决的是不是你当前集群里的那个瓶颈。

---

[Volcano](https://volcano.sh/) 社区宣布推出 [Kthena](https://github.com/volcano-sh/kthena)，这是一个面向全球开发者与 MLOps 工程师的新子项目。

Kthena 是一个云原生、高性能的大语言模型（LLM）推理路由、编排与调度系统，专为 Kubernetes 量身定制。它针对生产规模下 LLM 服务化的复杂性而设计，提供更细粒度的控制与更强的灵活性。借助拓扑感知调度、KV Cache 感知路由、Prefill-Decode（PD）分离等特性，它显著提升 GPU/NPU 利用率与吞吐，同时压低延迟。

作为 Volcano 的子项目，Kthena 把 Volcano 的能力从 AI 训练延伸到推理，为整个 AI 生命周期提供统一、端到端的方案。

## LLM 服务化的「最后一公里」难题

LLM 正在重塑各个行业，但要在 Kubernetes 上高效部署它们，仍是一项复杂的系统工程挑战。开发者面临四个关键障碍：

1. **资源利用率低**：LLM 推理的内存占用是动态的——尤其是 KV Cache——这给 GPU/NPU 资源带来巨大压力。传统的 Round-Robin 负载均衡器感知不到这些特征，结果是一边资源闲置、一边请求排队，成本被推高。
2. **延迟与吞吐的权衡**：推理由两个截然不同的阶段组成：Prefill（计算密集）与 Decode（访存密集）。两者耦合调度限制了优化空间。PD 分离已是业界标准解法，但为它做高效的路由与调度依然困难。
3. **多模型管理复杂**：企业常常同时服务多个模型、多个版本以及多个 LoRA 适配器。要做到公平调度、优先级管理与动态路由并不容易，于是一些团队退回到 AI Gateway 与模型之间僵硬的 1:1 映射。
4. **缺乏原生 K8s 集成**：许多现有方案要么与 Kubernetes 生态割裂，要么复杂到不适合标准的平台运维。

## Kthena：云原生推理的智能大脑

Kthena 正是为攻克这些挑战而生。它不替换现有的推理引擎（如 vLLM 或 SGLang），而是在它们之上充当智能编排层，并与 Kubernetes 深度集成。

Kthena 由两个核心组件构成：

- **Kthena Router**：高性能的多模型路由器，是所有推理请求的入口。它依据 ModelRoute 规则把流量智能分发到后端的 ModelServer。
- **Kthena Controller Manager**：控制面，负责工作负载编排与生命周期管理。它 reconcile ModelBooster、ModelServing、AutoScalingPolicy 等自定义资源（CRD），把声明式意图转换成运行时资源。

- 它编排 ServingGroup 与角色（Prefill/Decode）。
- 它处理拓扑感知亲和、Gang 调度、滚动更新与故障恢复。
- 它根据既定策略驱动弹性伸缩。

下图是 Kthena 的三层工作负载模型，从上到下的声明逐层收敛为实际 Pod：

{{< figure src="/images/posts/cncf/1396-introducing-kthena-llm-inference-for-the-cloud-native-era/01-hierarchy.svg"
    caption="ModelServing 是顶层声明，ServingGroup 是原子调度的最小单位，Role 对应 Prefill 或 Decode 的实际进程。" >}}

## 核心特性与优势

### 1. 生产级推理编排（ModelServing）

Kthena 引入了分层工作负载架构（ModelServing -> ServingGroup -> Role）。

- **统一 API**：单个 API 支持多种形态，从单体部署到复杂的 PD 分离与专家并行（Expert Parallelism，EP）。
- **简化管理**：例如，一个庞大的 PD 部署只需作为一个包含多个 ServingGroup 的 ModelServing 资源来管理。
- **原生 PD 分离**：Kthena 把计算密集的 Prefill 任务路由到高算力节点、把访存密集的 Decode 任务路由到高带宽内存（HBM）节点，以此优化硬件使用；并支持独立伸缩，动态调整 Prefill/Decode 比例。
- **拓扑感知与 Gang 调度**：Gang 调度保证一个 ServingGroup 内的 Pod 作为原子单位被调度，避免死锁；拓扑感知则把相关 Pod 在网络结构中放得更近，减少数据传输延迟。

PD 分离之后，请求路径变成「Router → Prefill 池 → Decode 池」：

{{< figure src="/images/posts/cncf/1396-introducing-kthena-llm-inference-for-the-cloud-native-era/02-pd-disaggregation.svg"
    caption="Prefill 与 Decode 拆成两个可独立伸缩的池，Router 先按 ModelRoute 规则选路，再把 Prefill 产出的 KV Cache 交给 Decode 侧。" >}}

### 2. 开箱即用（ModelBooster）

- **模板**：为主流模型提供内置模板（含 PD 分离形态），自动生成所需的路由资源与生命周期资源。
- **灵活性**：覆盖通用场景，同时允许通过 ModelServing 对复杂需求做细粒度控制。

### 3. 智能的、模型感知的路由

- **多模型路由**：兼容 OpenAI API，可依据 header 或 body 内容路由流量。
- **可插拔算法**：包含 Least Request、Least Latency、KV Cache Awareness、Prefix Cache Awareness、LoRA Affinity 与公平性调度。
- **LoRA 热切换**：探测已加载的 LoRA 适配器，实现无中断的热切换与路由。
- **流量治理**：支持金丝雀发布、token 级限流与故障转移。
- **一体化架构**：原生处理路由逻辑，不再需要单独部署 Envoy Gateway。

### 4. 成本驱动的自动伸缩

- **同构伸缩**：精确依据业务指标（CPU/GPU/内存/自定义指标）伸缩。
- **异构优化**：按「性价比」在不同加速器之间优化资源分配。

### 5. 广泛的硬件与引擎支持

- **推理引擎**：通过统一的 API 抽象支持 vLLM、SGLang、Triton/TGI 等。
- **异构算力**：允许 GPU 与 NPU 资源共池，在成本与服务等级目标（SLO）之间取得平衡。

### 6. 内置流控与公平性

- **公平调度**：依据使用历史为流量排优先级，避免低优先级用户被「饿死」。
- **流控**：按用户、模型与 token 长度做细粒度限制。

## 性能基准

在系统提示词较长的场景（例如 4096 token）中，Kthena 的「KV Cache Awareness + Least Request」策略相比随机基线有显著收益：

- **吞吐**：提升约 **2.73 倍**
- **TTFT（Time To First Token）**：降低约 **73.5%**
- **端到端延迟**：降低超过 **60%**

|  |  |  |  |
| --- | --- | --- | --- |
| **插件配置** | **吞吐（req/s）** | **TTFT（s）** | **E2E 延迟（s）** |
| **Least Request + KVCacheAware** | **32.22** | **9.22** | **0.57** |
| Least Request + Prefix Cache | 23.87 | 12.47 | 0.83 |
| Random | 11.81 | 25.23 | 2.15 |

*注：提示词变短时差距会收窄，但对于多轮对话与模板化较重的负载，KV Cache 感知具有决定性优势。*

> 💡 **译注**：为什么「感知 KV Cache」能把 TTFT 砍掉近四分之三？因为 KV Cache 是请求之间唯一可复用的状态：如果新请求的 system prompt 前缀与某个副本上已有内容相同，直接路由过去就能跳过这段 Prefill 计算；反之，路由到随机副本则要从零算一遍 4096 个 token。所以这本质上是把「负载均衡」从按连接数均摊，换成了按「已有缓存命中」匹配——收益与提示词前缀的重复度成正比，这也解释了为什么短提示词下差距会收窄。

## 社区与业界背书

Kthena 自诞生起就获得了业界领导者的广泛关注与支持。

「开源是技术创新的命脉，也是产业标准化的主要驱动力。作为 Volcano 的发起者，华为云很自豪能与社区伙伴一同推出 Kthena。

本次发布不仅是 Volcano 技术演进中的一个重要里程碑，也印证了华为云对 Cloud Native AI 的长期投入。通过与华为云 CCE、CCI 等基础设施深度集成，Kthena 释放了包括 Ascend 在内的多样化算力的全部潜力，为客户带来更优的成本效益。

通过 Kthena，我们期待与全球开发者协作，共建开放、繁荣的生态，为全球产业的智能化转型打下坚实基础。」

—— **Xiaobo Qi**，华为云通用计算服务总监

「Kthena 进一步巩固了 Volcano 在智能工作负载调度领域的领导地位。借助 Volcano 的统一调度与资源池化能力，我们的平台可以在单一、统一的框架内满足多样化的算力需求——涵盖通用计算、AI 训练与推理。

这使得跨场景的动态资源分配成为可能，有效消除了资源孤岛。展望未来，我们很期待把 Kthena 与 Volcano 的弹性伸缩、Volcano Global 的跨集群调度结合起来，把资源利用率推向新的高度。」

—— **Lei Yang**，中国电信 AI PaaS 研发总监

「自诞生以来，Volcano 与社区同步演进，应对多样化的 AI 场景，为 AI 批处理建立了完整的生态。

Kthena 的发布是一个重要里程碑，把 Volcano 的能力延伸到关键的大模型推理领域。它把 Volcano 多年来在调度、弹性与多架构支持上的最佳实践，凝练成一台统一编排与智能路由的强大引擎。

借助现有的 Kubernetes 与 Volcano 生态，团队可以以更低的成本获得更聪明的调度决策和更高的算力效率。对 DaoCloud 而言，Kthena 不仅解决了实实在在的推理难题，也体现了 Cloud Native AI 的未来——一个开放、智能、值得我们长期投入与深度参与的生态。」

—— **Paco Xu**，DaoCloud 开源团队负责人，Kubernetes Steering Committee 成员

「在生产规模上部署与管理自建 LLM 推理服务，是一项复杂的系统工程挑战。它覆盖从部署、运维、弹性到故障恢复的整个生命周期，同时还有 GPU 稳定性、调度效率与 AI 可观测性等关键要求。Kthena 正是为解决这些复杂性而打造。

在 Kthena 的规划阶段，小红书云原生团队就与贡献者深度协作，共同设计了多种智能流量调度策略。接下来，我们会继续在 AI Gateway 方向合作。借助小红书的生产经验，我们希望为社区提供生产可用的能力，包括细粒度流量调度、模型 API 管理与 MCP 协议支持。」

—— **Kong Gu（Huachang Chen）**，小红书云原生业务网关负责人

「在对 Kthena 做深入评估后，中国联通云对其前瞻性设计印象深刻。我们尤其看好它与 Volcano 的联合调度能力。

拓扑感知与 Gang 调度这类特性，直接命中大规模分布式推理固有的效率与可靠性挑战，为复杂的调度瓶颈提供了有前景的解法。

我们相信 Kthena 优异的低延迟、高吞吐与智能路由，会为开源社区带来真正生产可用的方案，让开发者更高效地构建和管理云原生 AI 应用。」

—— **Zhaoxu Lu**，联通云智能计算中心团队负责人

「开放与协作驱动创新。在 CNCF 生态中，我们致力于推动基础设施走向「AI Native」的未来。

通过推出 Kthena 子项目，Volcano 社区把它在批处理计算领域已验证的专长——比如拓扑感知与 Gang 调度——应用到了在线 LLM 推理上。Kthena 引入了必要的云原生调度原语，让复杂的 LLM 工作负载能以一等公民的身份在 Kubernetes 上高效运行。

我们邀请全球开发者加入我们，共同打磨这一关键基础设施，加速 AI Native 时代的到来。」

—— **Kevin Wang**，Volcano Maintainer，CNCF TOC Vice Chair

## 今天就开始探索 Kthena

这只是开始。我们计划支持更高效的调度算法，以及更丰富的大模型部署最佳实践。

- **GitHub 仓库：** <https://github.com/volcano-sh/kthena>
- **官方网站：** <https://kthena.volcano.sh/>
- **社区：** [加入我们的 Slack](https://cloud-native.slack.com/archives/C011GJDQS0N)

**加入我们，释放云原生 LLM 的全部潜力！**

---

## 总结

- **分工边界清晰**：Kthena 不碰推理引擎内部（vLLM / SGLang 继续做计算），只解决「哪个副本、怎么摆、怎么扩」这三个编排问题，这也是它敢自称「智能大脑」而非「推理框架」的原因。
- **PD 分离是架构主轴**：Prefill 走算力、Decode 走带宽，两种池独立伸缩，Router 负责把 KV Cache 从前者交到后者——基准数字里的收益主要来自这条链路的选路质量。
- **三层 CRD 是复杂度的收纳盒**：ModelServing / ServingGroup / Role 让一个几十 Pod 的 PD 部署对外只呈现为一个资源，运维面变窄；Gang 调度则保证这个原子单位不会因为部分 Pod 起不来而死锁。
- **基准要看前提**：2.73 倍吞吐与 73.5% TTFT 降幅都建立在 4096 token 长系统提示词上，原文也承认短提示词下差距会收窄，别把这组数字当成通用加速比。
- **代价是绑定 Kubernetes**：一体化路由省掉了 Envoy Gateway，但也意味着不跑在 K8s 上的推理栈用不上它。
- 一句话概括：Kthena 把 Volcano 从「批处理调度器」扩展成覆盖训练与推理的调度底座，赌的是长提示词与多轮对话成为主流负载形态。
