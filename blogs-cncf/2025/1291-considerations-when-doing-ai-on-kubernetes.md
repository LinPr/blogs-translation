# 在 Kubernetes 上做 AI 的几点考虑

> 原文标题：Considerations when doing AI on Kubernetes
> 原文链接：https://www.cncf.io/blog/2025/09/05/considerations-when-doing-ai-on-kubernetes/
> 发布日期：2025-09-05

---

## 核心要点

- GenAI 负载由用户 prompt、流式数据和后台任务驱动，基础设施必须「事件驱动 + 能缩到零」，Knative Serving（HTTP 驱动）与 KEDA（外部事件驱动）是这一层的主力组合。
- LLM 服务化的三个硬指标是：扩缩容灵敏度、可观测性、prompt/模型漂移——分别对应 KEDA/KServe 的自定义指标扩容、OpenTelemetry + Prometheus、Evidently/Langfuse/LLMGuard。
- GPU 是稀缺资源，要靠 Karpenter/Cluster Autoscaler 按需拉节点、Kueue 排队凑齐整批 GPU、Device Plugin 做卡级调度，避免碎片化浪费。
- PromptOps 的核心主张是「prompt 即版本化资产」：像管代码一样用 Argo CD 管模板、Argo Workflows 跑 CI/CD、Prometheus/Grafana 监控、KServe 动态服务版本。
- GenAI 的发布可以复用既有流量工具：Istio + Knative + KServe 组合即可实现 shadow 部署与流量切分，先影子跑再放量。

## 导读

生成式 AI 进了应用和流程之后，Kubernetes 很自然成了默认选项——它擅长管容器化工作负载。但 AI 负载是另一种动物：GPU 昂贵且稀缺、请求模式由 prompt 驱动而非固定 QPS、行为本身不透明。这篇文章不谈模型训练，只谈**在云原生环境里跑 AI 服务需要准备什么**，并按三个层面给了具体工具：事件驱动的基础设施、LLM 服务化的四个关注点、以及长大后的 MLDevOps（prompt 也要版本化、也要灰度）。如果你正准备把 LLM 推理搬上 Kubernetes，这里有一份可直接对照的工具清单。

---

随着越来越多团队开始把生成式 AI（GenAI）织进应用和工作流，Kubernetes 自然而然地成为首选平台。它是管理容器化工作负载久经验证的方案，但 AI 负载是另一种动物。

下面梳理在云原生环境里跑 AI 负载时该考虑什么，以及哪些工具能帮上忙。

### 1. GenAI 负载需要事件驱动的基础设施

GenAI 特性往往取决于用户 prompt、流式数据或后台任务。这意味着你需要反应式、可伸缩且轻量的基础设施。

- [**Knative Serving**](https://knative.dev/docs/concepts/)：非常适合基于 HTTP 的 GenAI 服务（比如 LLM API）。有请求时自动扩容，没请求时缩到零。对于受 GPU 约束的负载，这是省钱的关键。
- [**KEDA**](https://keda.sh/docs/2.11/concepts/)：基于 Kafka、RabbitMQ 或 Prometheus 等外部来源做事件驱动扩缩容。它扩展了「什么可以触发扩容」的范围，与 Knative 互补。

两者配合，你得到一个反应快、且能把基础设施成本控住的轻巧方案。

{{< figure src="/images/posts/cncf/1291-considerations-when-doing-ai-on-kubernetes/01-ai-stack.svg" caption="在 Kubernetes 上跑 AI 的五层工具栈：入口与伸缩、模型服务、算力调度、可观测与评估、交付与发布。真正的复杂度不在单层，而在层与层之间的接口。" >}}

### 2. 在云原生环境中服务 LLM 时的考量

云原生工具提供了健壮的积木来解决下面这些考量。关键在于把可伸缩的服务化、可观测性和 DevOps 最佳实践整合进你的 AI 栈。

- **扩缩容灵敏度**：打到 LLM 的流量可能不可预测地尖峰。自动扩缩器必须用自定义指标精细调优。
  - [**KEDA**](https://keda.sh/docs/2.11/concepts/)：擅长基于事件扩缩容——队列长度，或者像 token 用量这样的自定义指标。
  - [**Knative Serving**](https://knative.dev/docs/concepts/)：按实际 HTTP 流量扩缩容，空闲时缩到零——对 API 非常合适。
  - [**VPA**](https://kubernetes.io/docs/concepts/workloads/autoscaling/)：帮助自动调整 Pod 的 CPU 和内存 request。
  - [**KServe**](https://www.kubeflow.org/docs/external-add-ons/kserve/introduction/)：为 ML 而生，支持按推理吞吐或请求数这类指标扩缩容。

- **可观测性与调试**：GenAI 的行为是不透明的。你需要指标、追踪和反馈，才能知道什么在起效。
  - [**OpenTelemetry**](https://opentelemetry.io/docs/concepts/)：把日志、指标和追踪统一采集的首选方案。
  - [**Prometheus**](https://prometheus.io/docs/introduction/overview/)：系统监控与告警工具集。

- **Prompt 与模型漂移**：和模型漂移一样，prompt 也会过期，或者产出不一致的结果。
  - [**Evidently AI**](https://github.com/evidentlyai/evidently)：适合用实时监控盯住 prompt 或输入漂移。
  - [**Langfuse**](https://github.com/langfuse/langfuse) **/ PromptLayer**：追踪 prompt 的表现与演进——相当于给 LLM 调用做分析。
  - [**LLMGuard**](https://github.com/protectai/llm-guard)：给输出加上护栏，让它保持在正轨且安全。

- **资源强度**：考虑智能调度以避免资源浪费。LLM 极度消耗 GPU 和内存。
  - **Karpenter 或 Cluster Autoscaler**：在工作负载需要时自动供给节点（比如带 GPU 的节点）。
  - [**Kubeflow Pipelines**](https://www.kubeflow.org/docs/components/pipelines/concepts/)：在基于 Kubernetes 的系统上用容器部署可伸缩的 ML 工作流。
  - [**Kueue**](https://kueue.sigs.k8s.io/docs/concepts/)：管理批任务的队列，尤其在资源紧张时。一个大任务需要四张 GPU？Kueue 会确保资源全部就绪后才启动该工作负载。
  - [**Kubernetes GPU Scheduling（Device Plugins）**](https://kubernetes.io/docs/tasks/manage-gpus/scheduling-gpus/)：可以用标签和选择器精细控制 Pod 放置，让你通过选择器和容忍度申请特定资源。

{{< figure src="/images/posts/cncf/1291-considerations-when-doing-ai-on-kubernetes/02-scheduling-fanout.svg" caption="一次 LLM 请求会同时触碰四个调度面：Knative 看并发、KEDA 看队列、KServe 选模型版本、Kueue 保 GPU 配额——这正是 AI 负载比普通无状态服务难调的原因。" >}}

> 💡 **译注**：为什么 AI 负载要同时用 Knative、KEDA、KServe 三个东西，而不是一个 HPA 搞定？因为它们的**触发信号来源不同**：Knative 看的是 HTTP 并发（有多少请求正在被处理），KEDA 看的是外部事件（队列里积了多少活），KServe 看的是模型侧的指标（推理吞吐）。更麻烦的是 GPU 节点的伸缩有分钟级的冷启动——从「决定扩容」到「卡可用」之间可能隔着几分钟，而这期间请求已经在排队了。所以真上生产时，缩容策略往往比扩容策略更重要：缩到零省钱，但如果流量有周期性回潮，反复冷启动的延迟代价可能比省下的钱更高。Kueue 的存在则是为了解决另一半问题——GPU 碎片，四张卡被三个小任务各占一张，大任务永远排不上。

### 3. MLDevOps 正在成熟：不再只是模型的事

有了 GenAI，事情就不只是模型了。我们现在还要管理 prompt、路由、评估闭环——而所有这些都需要版本控制、可观测性和自动化。

1. **PromptOps——把 prompt 当作版本化产物**：像对待代码一样对待 prompt。用 Argo CD 之类的 GitOps 工具管理 prompt 模板，用 Argo Workflows 这类 CI/CD 工具部署与校验，用 Prometheus 和/或 Grafana 监控。你可以用 KServe 动态服务带版本的 prompt。
2. **GenAI 的影子部署**：在后台部署新的 prompt 或模型，观察其行为，然后再放量。可以借助 Istio、Knative（处理请求路由与伸缩）和 KServe（构建在 Knative 之上，额外提供模型生命周期与推理管理）来实现流量路由、流量切分和 shadow 支持。
3. **评估流水线——自动化模型与 prompt 测试**：用持续评估保持质量。用 MLflow/Weights and Biases 记录 prompt 与模型变更，用 Kubeflow Pipelines 管理 ML 原生工作流。

### **最后的思考**

在 Kubernetes 上跑 AI 不仅可行，而且很强大。用对工具，你可以把 prompt、模型和 GenAI 服务当作任何其他生产级软件组件来对待。但要做到这一点需要一次思维转变：prompt 不只是字符串，它们是资产；评估不只是测试脚本，它们是流水线。拥抱云原生生态，让你的 AI 工作流跟着基础设施一起演进。

---

## 总结

- **事件驱动是这个栈的地基。** GenAI 的流量特征（prompt 触发、流式、后台批任务）决定了它不适合按固定副本数常驻，Knative 的缩到零 + KEDA 的外部事件扩容是性价比最高的起点。
- **可观测性在 AI 场景不只是排障，更是质量保证。** 传统服务看延迟和错误率就够了；LLM 服务还得看 prompt 是否漂移、输出是否越界，所以 OpenTelemetry/Prometheus 之外还要叠 Evidently、Langfuse、LLMGuard 这类工具。
- **GPU 调度要同时解决两个问题：供给和碎片。** Karpenter 解决「有没有节点」，Kueue 解决「四张卡能不能凑齐一起用」，Device Plugin 解决「具体放到哪张卡」。
- **PromptOps 的本质是把 prompt 纳入软件工程流程。** 版本化、CI/CD、监控、影子发布——每一步都有现成工具，缺的是把它们当成正式产物来对待的意识。
- **发布策略可以完全复用云原生既有能力。** Istio 做流量切分、Knative 做路由与伸缩、KServe 做模型生命周期，这套组合能直接支撑 shadow 部署，不需要为 AI 另造一套发布体系。

一句话概括：AI 负载没有推翻云原生的方法论，只是把伸缩信号、可观测对象和发布单元都换成了新的东西。
