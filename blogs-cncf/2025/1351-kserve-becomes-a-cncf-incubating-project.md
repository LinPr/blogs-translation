# KServe 成为 CNCF 孵化项目

> 原文标题：KServe becomes a CNCF incubating project
> 原文链接：https://www.cncf.io/blog/2025/11/11/kserve-becomes-a-cncf-incubating-project/
> 发布日期：2025-11-11

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过，**KServe 正式成为 CNCF 孵化（Incubating）项目**，与 Knative、Kubeflow、OpenTelemetry 等同处该级别。
- KServe 的定位是**统一的生成式与预测式 AI 推理平台**，用 Kubernetes CRD 做多框架部署，小到快速试跑、大到企业级负载都能覆盖。
- 履历清晰：**2019 年**由 Google、IBM、Bloomberg、NVIDIA、Seldon 在 Kubeflow 下共同发起，**2022 年 2 月**捐给 LF AI & Data，**2022 年 9 月**从 KFServing 更名为独立项目 KServe，**2025 年 9 月**进入 CNCF 孵化。
- 社区规模：**4.6k+ star、2,400+ PR、2.1k issue、300+ 贡献者、40+ 次发布、19 位 maintainer、30+ 家采用方**。
- **v0.15** 是集成密度最高的一版：初步支持 Envoy AI Gateway、大幅增强 vLLM 后端、通过新的 `LLMInferenceService` CRD 接入 llm-d、引入 LMCache 做分布式 KV cache。
- 下一步目标是把推理平台**完全抽象化**：用户只管模型与前后处理，编排、扩缩容、资源管理、部署全部由 KServe 承担。

## 导读

这是一篇项目晋级的官方公告，但它同时是一份很好的 KServe 现状说明书：它从哪里来（Kubeflow 时代的 KFServing）、现在长什么样（三大组件 + 与十来个 CNCF 项目的集成点）、凭什么被接受（TOC sponsor 对架构成熟度与社区包容性的评价）。对做 AI 平台的人来说，最值得留意的是 v0.15 暴露出的技术方向——生成式推理正在把权重从「一个模型一个 Deployment」推向多节点推理、前缀缓存、KV cache 分离与智能调度，KServe 试图把这些能力收拢到同一套 CRD 后面。

---

CNCF [技术监督委员会](https://www.cncf.io/people/technical-oversight-committee/)（TOC）已投票通过，接受 [KServe](https://kserve.github.io/website/) 成为 CNCF 孵化项目。KServe 加入了一个不断壮大的技术生态，这些技术在云原生基础设施的前沿解决真实世界的问题。

## KServe 是什么？

KServe 是一个标准化的分布式生成式与预测式 AI 推理平台，用于在 Kubernetes 上做可扩展的多框架部署。它被设计成 Kubernetes 上生成式与预测式 AI 推理的单一统一平台。它足够简单，可以快速部署；也足够强大，靠高级特性支撑企业级 AI 负载。

## 关键里程碑与生态成长

KServe 于 2019 年起源，是 Google、IBM、Bloomberg、NVIDIA 和 Seldon 在 [Kubeflow](https://www.kubeflow.org/) 项目下的协作成果。它后来于 2022 年 2 月被捐赠给 [LF AI & Data 基金会](https://lfaidata.foundation/)。2022 年 9 月，项目从 KFServing 更名为独立的 KServe，从 Kubeflow 毕业。随后 KServe 于 2025 年 9 月以孵化项目身份转入 CNCF。

KServe 已在不同行业与地域展现出持续且增长的采用度，生产部署既有大规模多云企业平台，也有专门的内部 AI 基础设施。使用该项目的机构包括 Bloomberg、Red Hat、Cloudera、CyberAgent、Nutanix、SAP、NVIDIA 等，横跨企业软件、云基础设施、在线媒体、游戏和金融服务等行业。这些部署在规模化支撑生成式与预测式 AI 负载。用例覆盖多云企业 AI 平台、大型 GPU 集群、内部开发者平台，以及与超大规模云厂商无关的服务，某些场景下服务着数千个租户。

下图是 KServe 在云原生生态里的位置——上接网关与路由，下接各类推理后端：

{{< figure src="/images/posts/cncf/1351-kserve-becomes-a-cncf-incubating-project/01-kserve-stack.svg"
    caption="请求从 Gateway API / Envoy AI Gateway 进来，由 KServe controller 把 InferenceService、LLMInferenceService 这类 CRD 翻译成 Knative 的弹性伸缩与具体 runtime 的 Pod；多框架后端（vLLM、TensorFlow、PyTorch、ONNX 等）通过 Open Inference Protocol 暴露统一接口。" >}}

## 与云原生版图的集成

KServe 与许多 CNCF 项目顺畅衔接，包括：

- **Kubernetes**：KServe 本质上就是 Kubernetes 上可扩展、多框架部署的平台。它用 Kubernetes Custom Resource Definition（CRD）简化 ML 模型部署。
- **Envoy：**KServe v0.15 引入了对 Envoy AI Gateway 的初步支持，后者是建立在 Envoy 之上的 CNCF 开源项目。
- **Kubeflow：**KServe 于 2019 年在 Kubeflow 项目下起源，由 Google、IBM、Bloomberg、NVIDIA 和 Seldon 协作产出。虽然它在 2022 年 9 月从 Kubeflow 毕业、成为独立的 KServe 项目，但仍与这个生态保持连接。
- **vLLM：**vLLM 后端在 KServe v0.15 中被显著增强，以更好地服务生成式 AI 模型。
- **llm-d：**KServe 提供与 llm-d 的集成，通过新的 `LLMInferenceService` CRD 支持分离式服务（disaggregated serving）、前缀缓存（prefix caching）、智能调度、变体自动扩缩容等能力。
- **LMCache：**KServe 集成了 LMCache 库，用于分布式 Key-Value（KV）Cache。
- **Kubernetes Gateway API：**KServe 支持 Kubernetes Gateway API，以及与 Envoy Gateway 的集成。
- **Knative：**KServe 通过 Knative 集成支持 serverless 部署，按请求量自动扩缩容，支持缩到零与从零扩起，也支持金丝雀发布。
- **Istio：**KServe 与 Istio 集成，以便使用服务网格能力。
- [**多种服务运行时**](https://kserve.github.io/website/docs/model-serving/predictive-inference/frameworks/overview)**：**KServe 是多框架平台，支持主流预测式 AI 框架，包括 TensorFlow、PyTorch、scikit-learn、XGBoost、ONNX 等。

## 技术组件

- [**KServe**](https://github.com/kserve/kserve)**：**主 Kubernetes controller，负责调和 KServe CRD 与其他 Kubernetes 对象。
- [**ModelMesh**](https://github.com/kserve/modelmesh)**：**成熟、通用的模型服务管理与路由层，为高规模、高密度、模型频繁变更的用例设计。
- [**Open Inference Protocol**](https://github.com/kserve/open-inference-protocol)：定义了跨不同 ML 框架服务运行时执行模型推理的标准协议。

> 💡 **译注**：为什么一个推理平台要有「协议」这一层？因为推理后端非常碎片化：TensorFlow Serving、Triton、vLLM、scikit-learn 各自的 HTTP 路径与请求体都不一样，如果客户端直接对接框架，换模型就等于改代码。Open Inference Protocol 把「v1/models/{name}:predict」这类端点标准化，KServe 负责把请求翻译到具体 runtime，于是调用方只认协议、不认框架。这也是它敢说自己「多框架」的底层原因——抽象不是靠文档约定，而是靠一层真正的协议边界。

## 社区亮点

- **4.6k+** GitHub Stars
- **2,400+** 个 pull request
- **2.1k** 个 issue
- **300+** 名贡献者
- **40+** 次发布
- **19** 位 maintainer
- **30+** 家采用企业，从厂商到最终用户

## 维护者视角

“把 KServe 项目带到 CNCF 孵化的这段旅程，印证了社区对「在 Kubernetes 上做模型服务」的投入。我们从一开始的愿景就是创建一个开放、标准化的推理平台，而如今生成式 AI 采用量快速攀升，这个愿景比以往任何时候都关键。KServe 独特地定位于解决服务大语言模型（LLM）的复杂挑战，为社区提供了一个健壮、可扩展且成本高效的方案。转入 CNCF 将为项目提供一个厂商中立的家，以及一条清晰的协作路径，让我们继续一起构建 AI 推理的未来。”

——**Dan Sun，**KServe 联合创始人、Bloomberg 云原生计算服务 AI 推理工程团队负责人

“这对 KServe 社区是一个重要的里程碑，也是云原生模型服务向前迈出的重要一步。看到 KServe 被这么多组织采用、看到 AI 与云原生项目之间持续的协作，非常鼓舞人心。我们很高兴能在这个势头上继续推进，并在更广的云原生生态中深化协作。非常感谢每一位为这一成就做出贡献的人！”

——**Yuan Tang**，KServe 项目负责人、Red Hat 高级首席软件工程师

## 来自 TOC

“KServe 是一个真正体现云原生精神的项目——技术扎实、社区驱动、深度协作。在孵化的尽职调查过程中，我惊讶于它的架构、治理和采用模式已经如此成熟。维护者始终积极响应、乐于接受反馈——这种信任和投入很罕见，也很宝贵。

在技术层面，KServe 与 Envoy、Knative 和 Gateway API 的丰富集成，把它牢牢锚定在 CNCF 生态里。它对多节点推理、自动扩缩容（包括缩到零）、推理流水线、路由和模型可解释性的支持，表明这个项目是为企业级 AI 负载而建的。社区的好客让新贡献者和采用者很容易参与进来，这本身就说明了它的健康度与包容性。

同样令人振奋的是，越来越多的最终用户——从初创公司到大型企业——在积极采用 KServe 并回馈它的演进。我很荣幸欢迎 KServe 进入孵化阶段，也很期待看到这个充满活力的社区如何继续塑造云原生环境中 AI 推理的未来。”

**—— Faseela K**，CNCF TOC Sponsor

“现代 AI 负载日益增加的复杂度，催生了对 Kubernetes 上健壮、标准化模型服务平台的需求。KServe 被 CNCF 接受为孵化项目正体现了这一需求。它对可扩展性的关注，尤其是面向大语言模型的多节点推理，是云原生 AI 基础设施提供高效服务与部署方案的关键。我们期待这一里程碑能催化 CNCF 生态内的更多创新，推进云原生技术在各行业赋能智能负载的方式。”

**—— Kevin Wang，**TOC Sponsor

## 往后看

KServe 将持续改进其面向预测式与生成式推理的现有特性。为满足 GenAI 应用日益增长的需求，KServe 的目标是演进为一个完全抽象、弹性的推理平台：用户只需关注模型与前后处理，而 KServe 负责编排、扩缩容、资源管理与部署。

作为 CNCF 托管的项目，KServe 归属于一个与自身技术利益一致的中立基金会，同时也归属于更大的 Linux Foundation，后者提供治理、市场支持与社区外联。KServe 加入了这些孵化技术之列：Backstage、Buildpacks、cert-manager、Chaos Mesh、CloudEvents、Container Network Interface（CNI）、Contour、Cortex、CubeFS、Dapr、Dragonfly、Emissary-Ingress、Falco、gRPC、in-toto、Keptn、Keycloak、Knative、KubeEdge、Kubeflow、KubeVela、KubeVirt、Kyverno、Litmus、Longhorn、NATS、Notary、OpenFeature、OpenKruise、OpenMetrics、OpenTelemetry、Operator Framework、Thanos 和 Volcano。关于各成熟度级别的要求，请看 [CNCF Graduation Criteria](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

## 总结

- **晋级的含义是治理而非功能**：孵化级别带来的是厂商中立的家、TOC 的持续监督和更明确的贡献路径，代码本身不会因此改变。
- **KServe 的六年是一条持续「脱胎」的路线**：Kubeflow 子项目 → LF AI & Data → 独立更名 → CNCF 孵化，每次迁移都在换取更中立的归属。
- **多框架能力的底层是协议，不是适配器堆砌**：Open Inference Protocol 把调用方与具体 runtime 解耦，这是它能在十来个框架之间保持一致接口的关键。
- **v0.15 的重心明显偏向生成式推理**：Envoy AI Gateway、vLLM 增强、llm-d 的分离式服务与前缀缓存、LMCache 的分布式 KV cache，全都指向「让 LLM 推理在 K8s 上更省更稳」。
- **采用面比 star 数更能说明问题**：Bloomberg、Red Hat、SAP、NVIDIA 等 30+ 家采用方，覆盖多租户内部平台到大型 GPU 集群，说明它已经过了玩具阶段。
- **抽象化是双向的**：用户少管编排是好事，但也意味着排障时要理解 KServe、Knative、Istio、Gateway API 这条链路，不能只盯着自己的模型容器。
