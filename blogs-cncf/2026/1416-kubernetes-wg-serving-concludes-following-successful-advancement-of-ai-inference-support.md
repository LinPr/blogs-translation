# Kubernetes WG Serving 完成使命后解散：AI 推理支持已在社区落地

> 原文标题：Kubernetes WG Serving concludes following successful advancement of AI inference support
> 原文链接：https://www.cncf.io/blog/2026/02/26/kubernetes-wg-serving-concludes-following-successful-advancement-of-ai-inference-support/
> 发布日期：2026-02-26
> 原文作者：Yuan Tang，代表 Kubernetes WG Serving 联合主席

---

## 核心要点

- Kubernetes WG Serving 宣告目标达成并解散，其目标——让 Kubernetes 成为推理工作负载首选的编排平台——已经实现。
- 工作组的直接产出是把「推理工作负载到底特殊在哪」变成社区共识，而不是交付某个具体组件。
- 推理网关（inference gateway）被采纳为请求调度器，早期参与者后来在 SIG Network 里催生了 agent networking 方向的工作。
- 工作组收集的用例与问题陈述直接影响了 AIBrix 的设计；分布式推理中悬而未决的基准测试与最佳实践问题由 llm-d 接手。
- 剩余工作按领域拆回 SIG：自动扩缩容去 SIG Node / SIG Scheduling，多主机多节点去 SIG Apps，DRA 去 WG Device Management。
- Gateway API Inference Extension 仍由 SIG Network 赞助，Serving Catalog 并入 Inference Perf，后者继续由 SIG Scalability 赞助、无需换归属。

## 导读

一个工作组解散，通常意味着两件事之一：项目失败了，或者它要解决的问题已经被接住了。WG Serving 属于后者。它成立时 Kubernetes 上跑 AI 推理还是一堆各家自说自话的实践，两年后推理网关、AI Conformance、LWS、DRA 这些名词已经各自有了明确的归属方。这篇公告的价值不在告别，而在于那张「谁接手什么」的迁移清单——如果你在 Kubernetes 上做推理平台，它等于告诉你未来两年该盯哪几个 SIG 和哪两个上游项目。

---

Kubernetes 工作组（WG）Serving 成立的初衷，是为 Kubernetes 上的 AI 推理栈提供开发支持。这个工作组的目标，是确保 Kubernetes 成为推理工作负载首选的编排平台。如今这一目标已经达成，工作组也随即解散。

WG Serving 下设了多个工作流（workstream），用来收集来自各类模型服务器（model server）、硬件厂商与推理厂商的需求。这些工作带来了对推理工作负载特性与趋势的共同理解，也为 Kubernetes 众多 SIG 的一系列改进打下了基础。

工作组见证并推动了与负载均衡、工作负载相关的若干关键演进。推理网关（inference gateway）被采纳为请求调度器；多个小组共同推进了 AI 网关功能的标准化；早期参与推理网关的成员，后来在 SIG Network 中播下了 agent networking 相关工作的种子。

工作组收集的用例与问题陈述，也影响了 [AIBrix](https://github.com/vllm-project/aibrix) 的设计。

分布式推理中许多尚未解决的问题——尤其是基准测试（benchmarking）与推荐最佳实践——已经由 [llm-d 项目](https://github.com/llm-d/llm-d)接手。该项目把基础设施生态与 ML 生态混合在一起，更有能力引导模型服务器的协同演进。

> 💡 **译注**：工作组（Working Group）在 Kubernetes 社区里是一种**临时性**的收敛工具，而不是常设机构。它的作用是当某个新领域还没有明确归属、需求又散落在多个 SIG 之外时，先把「大家到底在痛什么」收集起来形成共识；一旦共识成型、上游有了能承接迭代的项目（这里就是 llm-d 与 AIBrix），工作组继续存在就只会变成一层重复的会议开销。所以「解散」在这里是成功信号：需求找到了能长期演进的家，而不是被搁置。

具体来说，相比本工作组，llm-d 与 AIBrix 是更合适的、向 Kubernetes SIG 传递需求的场所。llm-d 的目标是为达到业界最先进水平的推理提供「铺好路灯的路径」（well-lit paths），并给出可以组合进现有推理用户平台的建议。AIBrix 则提供一套完整的平台方案，用于成本高效的 LLM 推理。

WG Serving 还参与了 Kubernetes [AI Conformance](https://github.com/cncf/k8s-ai-conformance) 需求的制定。llm-d 项目正在使用该 profile 中的多个组件，并向终端用户给出与 Kubernetes 方向一致的建议（包括 Kueue、inference gateway、LWS、DRA 及相关工作）。被广泛采用的模式与方案，预计会进入 conformance 计划。

目前 WG Serving 内运行的所有工作，都可以迁移到其他工作组，或直接迁移到 SIG。需求将在各 SIG 以及 llm-d 社区中讨论。具体来说：

- 与自动扩缩容相关的问题——主要与快速启动（fast bootstrap）有关——将在 SIG Node 或 SIG Scheduling 中讨论。
- 多主机、多节点相关工作可以作为 SIG Apps 的一部分继续推进（例如 LWS 项目），DRA 相关需求将在 WG Device Management 中讨论。
- 编排相关议题将由 SIG Scheduling 与 SIG Node 承接。
- DRA 的需求将在 WG Device Management 中讨论。

Gateway [API Inference Extension 项目](https://github.com/kubernetes-sigs/gateway-api-inference-extension)已经由 SIG Network 赞助，并将继续留在那里。[Serving Catalog](https://github.com/kubernetes-sigs/wg-serving/tree/main/serving-catalog) 这项工作可以迁移到 Inference Perf 项目。它最初是按更大的范围设计的，但实际主要用于推理性能测试。

[Inference Perf](https://github.com/kubernetes-sigs/inference-perf) 项目由 SIG Scalability 赞助，无需变更归属。

{{< figure src="/images/posts/cncf/1416-kubernetes-wg-serving-concludes-following-successful-advancement-of-ai-inference-support/01-workstreams.svg"
    caption="WG Serving 收集到的需求在解散后的流向：一部分交给 llm-d 与 AIBrix 继续演进，其余按领域拆回常设 SIG 与工作组，Gateway API Inference Extension 归属不变。" >}}

CNCF 感谢所有参与 WG Serving、帮助推动 Kubernetes 成为 AI 推理工作负载平台的贡献者。

## 总结

- **解散是目标达成的结果，不是失败**：工作组存在的意义就是给一个尚未归属的新领域建立共识，共识建成后它的历史任务就结束了。
- **真正的遗产是「归属关系」**：推理网关归 SIG Network、DRA 归 WG Device Management、自动扩缩容归 SIG Node / SIG Scheduling——这张清单决定了后续需求的入口。
- **llm-d 与 AIBrix 取代了工作组的需求通道职能**：前者侧重「推荐路径」与模型服务器协同演进，后者侧重开箱即用的成本高效推理平台，定位不重叠。
- **AI Conformance 是长期抓手**：被广泛采用的模式会沉淀进 conformance 计划，这意味着今天的实践可能变成明天的一致性要求。
- **Serving Catalog 的教训值得记一笔**：设计时按大范围做，实际只被当成性能测试工具用——工具的范围应该跟着真实用法收敛，而不是反过来。

