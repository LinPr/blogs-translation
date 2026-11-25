# 大迁移：为什么每个 AI 平台都在向 Kubernetes 收敛

> 原文标题：The great migration: Why every AI platform is converging on Kubernetes
> 原文链接：https://www.cncf.io/blog/2026/03/05/the-great-migration-why-every-ai-platform-is-converging-on-kubernetes/
> 发布日期：2026-03-05
> 原文作者：Vara Bonthu（Amazon Web Services Inc.）

---

## 核心要点

- CNCF 2026 年 1 月的年度调查显示：**82%** 的容器用户在生产环境跑 Kubernetes，**66%** 托管生成式 AI 模型的组织用 Kubernetes 承载部分或全部推理负载。
- 三波负载叠加而非替换：微服务（2015–2020）、数据 + GenAI（2020–2024）、Agentic（2025+），最终要在同一个平台上共存。
- 训练侧的关键约束是 gang scheduling——**all-or-nothing**，Volcano、Yunikorn 开创，Kueue + JobSet 正成为 `kubernetes-sigs` 下的社区标准。
- 推理侧的关键差异是在线、延迟敏感、成本敏感：vLLM / SGLang 的 PagedAttention 与连续批处理，KServe 管版本与流量，LWS 扛 400B+ 参数的多机推理。
- GPU 是唯一真正的瓶颈：MIG、time-slicing、MPS、DRA 四代共享技术在演进，Karpenter 负责按需供给并按闲置回收。
- 单集群撑不住之后是多集群调度（Armada）与 CNCF 正在推进的 Kubernetes **AI conformance** 认证；上游 etcd v3.6.0 已省下 50% 内存，但 100k+ 节点仍需重想控制面存储。

## 导读

这篇文章回答的是一个具体的架构问题：为什么 AI 平台（数据、训练、推理、agent）最终会全部落到 Kubernetes 上，而不是各自建一套专用基础设施？作者的论证不是「Kubernetes 也能跑 AI」，而是「拆开跑的运维成本会先于性能收益把你压垮」。文中按数据、编排、训练、推理、agent 五个阶段拆解了各阶段真正稀缺的资源与对应的生态项目，随后讨论了 GPU 经济性、多集群调度与控制面瓶颈。读者拿到的是一张带版本号和项目名的落地地图，而不是一份趋势评论。

---

十年前 Kubernetes 发布时，它的承诺很清晰：让部署微服务像运行一个容器一样简单。快进到 2026 年，Kubernetes 已经不再「只是」跑无状态 web 服务的了。在 2026 年 1 月发布的 [CNCF 年度调查](https://www.cncf.io/announcements/2026/01/20/kubernetes-established-as-the-de-facto-operating-system-for-ai-as-production-use-hits-82-in-2025-cncf-annual-cloud-native-survey/)中，82% 的容器用户表示在生产环境运行 Kubernetes，而 66% 托管生成式 AI 模型的组织用 Kubernetes 承载部分或全部推理负载。

讨论的重心已经从根本上从无状态 web 应用转向分布式数据处理、分布式训练任务、LLM 推理和自主 AI agent。这不仅仅是演进，这是平台收敛——驱动它的是一个现实：把数据处理、模型训练、推理和 agent 分别放在各自的基础设施上跑，会让运维复杂度成倍增长；而 Kubernetes 能为它们全部提供统一的基础。

> 💡 **译注**：这里的「收敛」不是指这些负载都用同一套 YAML，而是指它们共享同一批**稀缺资源**（GPU、节点、网络）和同一套**调度决策**。一旦训练和推理跑在两个互不相通的集群池里，GPU 就没法在「训练空窗期」借给推理用，而 GPU 空闲正是这类平台最大的成本项。收敛的根本动因是资源池化，不是 API 统一。

### 三个时代，一个平台

Kubernetes 的历程映射了软件的演化方式。

- **微服务时代（2015–2020）**：无状态服务的加固、发布模式、多租户平台。
- **数据 + GenAI 时代（2020–2024）**：把分布式数据处理和 GPU 密集的训练/推理带入主流。
- **Agentic 时代（2025+）**：工作负载从请求/响应式 API 转向长时间运行的推理循环。

每一波都建立在上一波之上，最终形成同一个平台：数据处理、训练、推理和 agent 在其中共存。

{{< figure src="/images/posts/cncf/1422-the-great-migration-why-every-ai-platform-is-converging-on-kubernetes/01-eras.svg"
    caption="三个时代是叠加关系：微服务那套发布、多租户与可观测性能力，正是后面两波能快速落地的前提。" >}}

### 地基：大规模数据处理

在模型训练之前，数据必须先准备好。Kubernetes 现在是数据工程与机器学习交汇的统一平台，既处理稳态 ETL，也承接能在几分钟内从数百核扩到数千核的突发负载。根据 [2024 年 Data on Kubernetes 社区报告](https://dok.community/data-on-kubernetes-2024-report/)，近一半组织已经在生产环境的 Kubernetes 上运行 50% 或更多的数据负载，领先组织更是超过 75%。

**Apache Spark** 仍然是大规模数据处理的金标准。[Kubeflow Spark Operator](https://github.com/kubeflow/spark-operator) 让 Spark 可以在 Kubernetes 内以声明式方式管理。组织的 Spark 规模可以非常大：数千节点、单集群 100k+ 核、横跨数百个集群。Spark 预处理 PB 级的训练数据，并触发下游训练任务，全部通过 Kubernetes 原生原语来编排。

### 编排：把流水线串起来

当 PB 级训练数据已就绪、模型又需要按计划重训时，协调多步工作流就变得关键。一条典型的 ML 流水线包含 Spark 预处理、跨数千张 GPU 的分布式训练、模型验证和模型部署。手工运行这些环节无法规模化。

[Kubeflow Pipelines](https://www.kubeflow.org/docs/components/pipelines/overview/) 提供可移植的 ML 工作流与实验追踪。[Argo Workflows](https://argoproj.github.io/workflows/) 支持跨越 Spark 任务、PyTorch 训练和 KServe 部署的复杂 DAG。编排层把零散的脚本变成了生产流水线——当检测到数据漂移时自动触发重训。

### 训练：Gang scheduling 与资源协调

一旦编排层触发了训练任务，分布式训练最根本的挑战就浮现出来：资源协调。申请 120 张 GPU 但只有 100 张可用怎么办？那 100 张会先被占住空转，既烧钱又堵住别人的工作。在多个团队争抢 GPU 的共享集群里，这是默认状态。

Gang scheduling 因此成了入场券。[Volcano](https://github.com/volcano-sh/volcano) 和 [Apache Yunikorn](https://github.com/apache/yunikorn-core) 开创了这一模式：多节点训练任务只有在所有申请的资源都可用时才启动。

[Kueue](https://github.com/kubernetes-sigs/kueue) 正在成为 Kubernetes 上批处理工作负载管理的社区标准。它带来配额管理、公平份额调度和多租户控制，解决了多个团队争抢有限 GPU 资源的问题。[JobSet](https://github.com/kubernetes-sigs/jobset) 与 Kueue 互补，提供管理分布式 Job 组的原生 API，并带有协调一致的失败处理。

{{< figure src="/images/posts/cncf/1422-the-great-migration-why-every-ai-platform-is-converging-on-kubernetes/03-gang-scheduling.svg"
    caption="gang scheduling 解决的是「部分启动即浪费」：要么整组 GPU 一起到位，要么一张都不占，中间态才是最贵的。" >}}

### 服务：大规模推理

训练完成后，向用户提供预测需要一套完全不同的方法。训练是批量的、把 GPU 压满的。推理是在线的、延迟敏感的、成本敏感的，还必须应对不可预测的流量。

[vLLM](https://github.com/vllm-project/vllm) 和 [SGLang](https://github.com/sgl-project/sglang) 借助 PagedAttention 和连续批处理，成为 Kubernetes 上高吞吐 LLM 推理负载的标准做法。

[**KServe**](https://github.com/kserve/kserve) 提供标准化的模型服务层，包含自动伸缩、版本管理和流量切分。KServe 与 [Knative](https://knative.dev/) 集成以支持 GPU 负载缩容到零。对于参数规模超过 400B 的多机推理服务，[LeaderWorkerSet](https://github.com/kubernetes-sigs/lws) 把 Pod 组当作一个整体来对待。

### Agentic 负载：构建 agent 操作系统

当推理能以规模化方式提供预测之后，最新的模式出现了：自主 agent。与单次预测不同，agent 会进行链式 LLM 调用、维护会话状态、访问外部工具，并持续运行数分钟到数小时。它们是长时间运行的推理循环，需要编排、状态管理和安全边界。

能在 Kubernetes 上构建并编排 AI agent 吗？完全可以。[LangGraph](https://github.com/langchain-ai/langgraph) 这类框架提供带持久化执行的有状态 agent 编排。[KEDA](https://keda.sh/) 支持事件驱动伸缩——当 100 个用户请求需要 100 个 agent pod 时这至关重要，而空闲时又能缩容到零。StatefulSet 为 agent 状态提供持久卷，向量数据库则承担语义记忆。

安全需要纵深防御。通过 [SPIFFE/SPIRE](https://github.com/spiffe/spire) 实现 workload identity，为每个 agent 提供可验证的身份。使用 [gVisor](https://github.com/google/gvisor) 或 [Kata Containers](https://github.com/kata-containers/kata-containers) 做沙箱化执行，有助于隔离不可信的代码路径。用 [OPA](https://github.com/open-policy-agent/opa) 或 [Kyverno](https://github.com/kyverno/kyverno) 做策略执行，在 Pod 准入层定义并强制运行时护栏。

> 💡 **译注**：agent 的安全模型和传统微服务有本质区别。微服务的信任边界在服务之间，agent 的信任边界在**每次工具调用**——一个被 prompt injection 操纵的 agent 会用它自己的合法身份去调用你给它的每一个工具，所以 SPIFFE 给的是「可验证身份」，而 gVisor / Kata 给的是「即使身份合法也无法越界」。两者必须同时存在，缺一不可。

把前面几节串起来看，AI 负载在 Kubernetes 上其实叠成了四层，每层都在解决上一层留下的缺口：

{{< figure src="/images/posts/cncf/1422-the-great-migration-why-every-ai-platform-is-converging-on-kubernetes/02-stack.svg"
    caption="四层并非都要自建：多数团队只自建最贴近业务的那一层，其余用 CNCF 与 kubernetes-sigs 项目拼装。" >}}

### 为 GPU 经济性做优化

在所有这些负载之下，GPU 的可得性与成本占据主导。瓶颈不是 CPU 或内存，而是「需要时能不能拿到 GPU」以及「能不能把利用率做上去」。

GPU 共享在演进。**Multi-Instance GPU（MIG）** 把 GPU 划分成互相隔离的实例。**Time-slicing** 交错执行。**Multi-Process Service（MPS）** 支持并发 kernel。Kubernetes 中的 **Dynamic Resource Allocation（DRA）** 超越了 Device Plugins，允许在运行时对 GPU 进行划分与重新分配。

在基础设施层，[**Karpenter**](https://github.com/kubernetes-sigs/karpenter)（kubernetes-sigs）按需供给精确的节点类型，并激进地回收闲置容量以优化成本。使用 Seekable OCI（SOCI）的容器镜像加速可以缩短大镜像的启动时间——这对模型服务容器尤为重要。

### 多集群编排与 AI conformance

随着 AI 负载规模扩大，即便是优化过的单集群也会触到上限。团队现在会为批处理、分布式训练和推理运行数百个集群。当一个 100 GPU 的训练任务占满容量时，推理队列会积压、数据处理会停滞。

多集群调度因此变得关键。[Armada](https://github.com/armadaproject/armada)（CNCF Sandbox）这类方案把多个集群视为单一资源池，提供智能的工作负载分发、全局队列管理和跨集群边界的 gang scheduling。

随着 Kubernetes 成为 AI 的底座，生态也在把可移植性预期正式化。CNCF 社区已经启动了 Kubernetes [AI conformance](https://www.cncf.io/announcements/2025/11/11/cncf-launches-certified-kubernetes-ai-conformance-program-to-standardize-ai-workloads-on-kubernetes/) 相关工作，目标是定义基线能力，让 AI 负载能在各种符合规范的集群上一致地运行。

### 下一步：由 AI 规模驱动的基础设施创新

AI 的规模正把创新推向少数人预料到的方向。**控制面可扩展性**正在被重新构想——在超大规模下，标准的 etcd 成为瓶颈。云厂商正在用自定义复制系统和内存存储来超越 etcd。[上游 etcd v3.6.0](https://kubernetes.io/blog/2025/05/15/announcing-etcd-3.6/) 带来了 50% 的内存下降，但 100k+ 节点的集群仍需要重新思考控制面的数据存储。

**统一的 agent operator** 正在出现，用内置的伸缩、安全和生命周期管理来简化 agent 部署。**多集群的工作负载感知调度**正在演进，把数百个集群当作一块智能资源织物，工作负载根据 GPU 可得性、网络拓扑和成本决定落在哪。

### 前行的方向

平台指标正在改变。衡量成功越来越看 **token 每秒每美元**，而不是 Pod 密度。可靠性包含了检测输出漂移和模型质量退化。可观测性必须能追踪推理循环、工具调用以及 prompt/context 的路径。

好消息是：这些工作中的很大一部分正在公开构建——遍布 CNCF 和 Kubernetes SIG 项目——把 Kubernetes 变成 AI 团队构建端到端系统的平台，而不只是部署容器的平台。

---

*想动手探索这些模式？社区维护了面向 Kubernetes 上数据与 AI 负载的实践工作坊和参考架构。可以查看 [Kubeflow 文档](https://www.kubeflow.org/docs/)、[CNCF landscape 指南](https://landscape.cncf.io/)，以及针对你所使用平台的云厂商示例。*

---

## 总结

- **收敛的驱动力是资源池化**：训练、推理、数据处理共享同一批 GPU 才有利用率可言；拆成独立基础设施，等于把最贵的资源切成互不相通的孤岛。
- **每个阶段有自己的稀缺物**：数据阶段缺的是弹性算力，训练阶段缺的是「整组资源同时可用」，推理阶段缺的是延迟与成本，agent 阶段缺的是状态与身份。选项目时按稀缺物选，而不是按热度选。
- **gang scheduling 不是可选项**：多机训练的 all-or-nothing 约束决定了没有它就只能靠「独占集群」来规避，而独占恰恰摧毁资源池化带来的收益。
- **推理与训练要用不同度量**：训练看 GPU 饱和时长，推理看 token/秒/美元。把训练的容量规划方法套到推理上，会得到严重超配的集群。
- **单集群之后的问题是调度，不是容量**：数百个集群时，工作负载该落在哪取决于 GPU 可得性、网络拓扑和成本，这类决策已经超出单集群调度器的能力边界。
- **控制面是下一个瓶颈**：100k+ 节点规模下 etcd 成为限制，这也是云厂商开始在 etcd 之外自研复制层的原因。
