# Kubeflow 推进云原生 AI：KubeCon + CloudNativeCon Europe 2025 现场一瞥

> 原文标题：Kubeflow Advances Cloud Native AI: A Glimpse into KubeCon + CloudNativeCon Europe 2025
> 原文链接：https://www.cncf.io/blog/2025/06/06/kubeflow-advances-cloud-native-ai-a-glimpse-into-kubecon-cloudnativecon-europe-2025/
> 发布日期：2025-06-06

---

## 核心要点

- Kubeflow 平台 1.10 在 KubeCon + CloudNativeCon Europe 2025 上发布，主打 Model Registry 新 UI、Spark Operator 成为核心组件、LLM 微调超参优化、Pipelines 循环并行、Katib 新增参数分布，以及 Kubernetes/容器安全（CISO 合规）。
- Kubeflow 的产品边界已从一个"训练工具"扩到八件套：Trainer、Central Dashboard、Pipelines、Notebooks、Katib、KServe、Model Registry、Spark Operator。
- 演讲中首次公开演示了在 Kubernetes 上运行分布式 MLX——通过 Kubeflow Trainer 2.0 与 TrainJob 里的 MPI Runtime，并用 DeepSpeed 做 LLM 微调。
- 路线图的下一站是 Trainer 2.0（新 CRD + Kubeflow Python SDK）、Notebooks 2.0、Pipelines 2.5、Model Registry 的模型集成存储与目录，以及面向 CNCF 毕业的准备工作。
- 生产案例已经出现在主题演讲层面：Oracle 用 Kubernetes + Kubeflow 跑 Red Bull Racing 的 F1 赛道侧与工厂仿真，Vodafone 讨论电信云原生的落地路径。

## 导读

这是一篇会议现场速记，视角来自 Kubeflow 社区而非厂商市场部。信息密度集中在三块：KubeCon 主题演讲里 Kubeflow 出现在哪些真实系统里、Kubeflow Summit 与 AI Day 上讨论了什么、以及 1.10 版本与后续路线图具体包含哪些能力。如果你在评估"在 Kubernetes 上跑 AI/ML 该用哪一层"，文末的组件清单与路线图比演讲花絮更有用。

---

[Kubeflow](https://www.kubeflow.org/) 社区正在快速成长，因为它简化了 Kubernetes 上的 AI/ML 体验，从而推动了 AI 的落地。Kubeflow 提供一个可组合的生态，用来实现端到端的 AI/ML 方案。它包含以下项目：Trainer、Central Dashboard、Pipelines、Notebooks、Katib、KServe、Model Registry 和 Spark Operator。

在 KubeCon + CloudNativeCon 上，最终用户、贡献者和发行版厂商聚在一起交流知识、用例、最佳实践，以及他们对技术的热情，以及这些技术如何为企业和不同类型的组织带来解决方案。

下图把 Kubeflow 各组件在 AI/ML 生命周期中的位置串起来——注意这是逻辑分层，不是部署拓扑：

{{< figure src="/images/posts/cncf/1221-kubeflow-advances-cloud-native-ai-a-glimpse-into-kubecon-cloudnativecon-europe-2025/01-ml-lifecycle.svg" caption="Kubeflow 覆盖的 AI/ML 生命周期：Pipelines 定义 DAG，Trainer 承载分布式训练，KServe 提供推理入口，Model Registry 记录版本与血缘；Katib 与 Notebooks 横向服务于各阶段。" >}}

> 💡 **译注**：Kubeflow 早期是一个单体项目（用 kfctl 一次装全套），2019 年之后拆成了"可组合组件"的形态，每个组件独立发版、可以只装需要的那几个。所以这里说 1.10 是"Platform 1.10"而不是"Kubeflow 1.10"——它打包的是各组件的兼容版本组合，而非单一二进制的版本号。理解这一点，才能读懂下面路线图里 Trainer 2.0、Pipelines 2.5 各走各的节奏。

**Kubeflow 在主题演讲中的出现**

多家组织在演讲中提到 Kubeflow 以展示他们的 AI/ML 方案：

- Oracle 带来与 Oracle Red Bull Racing 合作的 F1 仿真：把 Kubernetes 和 Kubeflow 作为技术栈的一部分，在高度可扩展、可靠且经过优化的平台上运行赛道侧、工厂与仿真负载。

[**观看完整场次**](https://www.youtube.com/watch?v=r1NbsAOTvo8&list=PLj6h78yzYM2Of6psbKjeZxZIHjycSYoYF&index=23)

- Vodafone 的视角：电信行业云原生的未来
  - 电信领域采用云原生的旅程，在构建开放的电信云基础设施过程中持续存在挑战，也不断出现可用的解决方案

[**观看完整场次**](https://www.youtube.com/watch?v=qLkvDNJsCb0&list=PLj6h78yzYM2Of6psbKjeZxZIHjycSYoYF&index=24)

- 由 [Rob Koch](https://kccnceu2025.sched.com/speaker/robkoch1) 带来的实时[手语翻译](https://kccnceu2025.sched.com/event/1txBg/keynote-empowering-accessibility-through-kubernetes-the-future-of-real-time-sign-language-interpretation-rob-koch-principal-slalom-build)。

- 这是一场引人入胜且富有洞见的演讲，展示了一个真实用例：Kubeflow 提供 AI/ML 工具来消除沟通障碍，并通过 Kubernetes 赋能无障碍体验。

[**观看完整场次**](https://www.youtube.com/watch?v=UfYctUtDDfQ)

**Kubeflow Summit**

Kubeflow Summit 充满活力，在半天的活动里分享了产品发布、用例与社区独特经验。

Kubeflow Summit 的议程为各个水平的人提供了多样化场次。从 Kubeflow 对产品、路线图与未来的高层概览开始，到用 JAX 做分布式追踪与超参优化、Arrow 数据缓存、分布式边缘、Profile 自动化等等。

[查看完整议程](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/kubeflow-summit/#thank-you-for-attending)

[观看这些场次](https://youtu.be/8reZduATTHU?list=PLj6h78yzYM2NiD1QOHcD4PYY-8JxD0pNh)

**Cloud Native + Kubernetes AI Day**

**圆桌：参与 Kubeflow 社区——构建企业级 AI/ML 平台**

*讲者*：[Yuan Tang](https://www.linkedin.com/in/terrytangyuan/)，Red Hat；Andrey Velichkevich，Kubeflow 指导委员会；Andreea Munteanu，Canonical；Johnu George，Nutanix；Ronen Dar，NVIDIA

各位圆桌嘉宾分享了作为这类产品的官方发行版所面临的挑战、客户用例，以及他们对项目路线图的影响。此外，这场圆桌还强调了开放治理与公司多样性在 Kubeflow 社区中的重要性。

[观看完整场次](https://www.youtube.com/watch?v=eZYBILVeaWY)

**Kubeflow 1.10 版本**

Kubeflow Release Manager [Ricardo Martinelli de Oliveira](mailto:rmartine@redhat.com) 宣布发布 Kubeflow Platform 1.10。感谢社区以及每一位为这个版本做出贡献的人。

**Kubeflow 1.10 的主要特性**：

- Model Registry 的全新 UI
- Spark Operator 成为 Kubeflow 核心组件
- Kubernetes 与容器安全（CISO 合规）
- 面向 LLM 微调的超参优化
- Pipelines 中的循环并行
- Katib 的新参数分布

[查看完整发布说明](https://blog.kubeflow.org/kubeflow-1.10-release/)

[观看该场次](https://www.youtube.com/watch?v=qjvczLcUWo4)

**KubeCon + CloudNativeCon 场次**

在 KubeCon + CloudNativeCon 期间，Kubeflow 在不同 track 上有许多场次，包括可观测性、生成式 AI，以及社区[维护者场次](https://kccnceu2025.sched.com/event/1tcz0/kubeflow-ecosystem-whats-next-for-cloud-native-aiml-and-llmops-johnu-george-nutanix-andrey-velichkevich-apple-yuki-iwai-cyberagent-yuan-tang-valentina-rodriguez-red-hat)。这些场次形式多样、内容多元，包括圆桌、breakout session 和教程。非常感谢为 KubeCon + CloudNativeCon 的成功以及 Kubeflow 用例做出贡献的讲者们。

[查看完整议程](https://kccnceu2025.sched.com/?searchstring=kubeflow)

[观看这些场次](https://www.youtube.com/watch?v=rP1I6Cegej4&list=PLj6h78yzYM2MP0QhYFK8HOb8UqgbIkLMc)

**维护者 track：Kubeflow 生态——云原生 AI/ML 与 LLMOps 的下一步**

讲者重点介绍了 Kubeflow 的各个组件及其背后的社区。Kubeflow 作为生成式 AI 应用的方案，可以在任意 Kubernetes 集群上分布式运行，构建可扩展且安全的解决方案。内容覆盖从流水线编排与数据处理，到分布式训练、调优与推理。

*讲者*：[Andrey Velichkevich](mailto:andrey.velichkevich@gmail.com) Apple，[Johnu George](https://kccnceu2025.sched.com/speaker/johnugeo) Nutanix，Yuan Tang Red Hat，Yuki Iwai CyberAgent，[Valentina Rodriguez Sosa](mailto:varodrig@redhat.com) Red Hat

[幻灯片链接](https://static.sched.com/hosted_files/kccnceu2025/54/KubeCon%202025%20London%20-%20Kubeflow%20Maintainer%20Session.pdf)

[观看该场次](https://www.youtube.com/watch?v=gGP9QdlNr9Y)

**从高性能计算到 Kubernetes 上的 AI 负载：Kubeflow TrainJob 中的 MPI Runtime**

这场演讲介绍了与 Kubeflow Trainer 2.0 和 Kubeflow TrainJob 集成的 Kubeflow MPI Runtime，使得在 Kubernetes 上用 MLX 做分布式训练、用 DeepSpeed 做 LLM 微调成为可能。这是 KubeCon + CloudNativeCon 上首次公开演示在 Kubernetes 上运行分布式 MLX。

*讲者*：[Andrey Velichkevich](mailto:andrey.velichkevich@gmail.com) Apple，Yuki Iwai CyberAgent Inc

[幻灯片链接](https://static.sched.com/hosted_files/kccnceu2025/39/KubeCon%202025%20-%20From%20High%20Performance%20Computing%20to%20AI%20Workloads%20on%20Kubernetes_%20MPI%20Runtime%20in%20Kubeflow%20TrainJob%20.pdf?_gl=1*1u3iwh4*_gcl_au*MTIzNzk4NjE2LjE3NDU5MzA1Mjk.*FPAU*MTIzNzk4NjE2LjE3NDU5MzA1Mjk.)

[观看该场次](https://youtu.be/Fnb1a5Kaxgo)

**Project Pavilion**

Kubeflow 社区很感激有这个机会与许多贡献者、最终用户和新参会者交流。参会者可以面对面地与 Kubeflow 社区互动，进行技术与用例讨论，包括带 demo 的技术深入讲解。

**了解提案：**[**Kubernetes 上分布式训练的 Kubeflow Data Cache**](https://bit.ly/4jiMhRz)

**观看 demo：**[用 Kubernetes 驱动的内存数据加速你的 ML 负载……Rasik Pandey & Akshay Chitneni](https://youtu.be/s4KAe7AtN7s)

**Kubeflow 的下一步**

- **Kubeflow 路线图：高层特性**

- [**Trainer 2.0**](https://www.kubeflow.org/docs/components/trainer/operator-guides/migration/) **（包含新的 CRD、Kubeflow Python SDK、自定义数据集与模型初始化、LLM 微调蓝图）**

- [**Notebooks 2.0（Kubeflow Notebook 2.0 是 Kubeflow Notebooks 的下一次演进）**](https://github.com/kubeflow/notebooks/issues/85)

- [**Pipelines 2.5**](https://github.com/kubeflow/pipelines/milestone/13) **（安全与 UI 改进）**

- [**Model Registry**](https://github.com/kubeflow/model-registry/milestone/2) **（例如模型集成存储、模型目录）**

- **Spark Operator**

- **基于 Apache Arrow 的 Kubeflow Data Cache**

- **CNCF 毕业**  
  Kubeflow 社区正在为 CNCF 毕业做准备。如果你想[参与，请加入我们的毕业讨论会](https://www.kubeflow.org/docs/about/community/)。  
  了解项目详情

- [**Kubeflow 线上活动**](https://www.kubeflow.org/events/)

- **新的 Kubeflow Outreach Committee**

- **Kubeflow 新的工作组与提案**  
  了解今年将开展的众多提案与工作组。[**点此查看**](https://github.com/kubeflow/community/pulls)

**如何参与 Kubeflow**

- [**加入我们的公开会议**](https://www.kubeflow.org/docs/about/community/#kubeflow-community-calendar)
- [**开始使用 Kubeflow**](https://www.kubeflow.org/docs/started/)
- [**开始贡献**](https://www.kubeflow.org/docs/about/contributing/)

---

## 总结

- **1.10 的六个特性里真正影响运维的是两个**：Spark Operator 进核心（数据准备与训练终于在同一套 CRD 体系里）和 CISO 兼容的安全基线（否则它进不了受监管企业的集群）。
- **Trainer 2.0 是路线图的重心**：新 CRD + Python SDK + 自定义数据集/模型初始化 + LLM 微调蓝图，等于把"训练作业"从 PyTorchJob 这种单框架 CRD 抽象成框架无关的 TrainJob。
- **MLX 分布式训练首次公开演示意味着什么**：此前 MLX 在 Apple Silicon 上主要做单机开发，跑通 Kubernetes 上的分布式 MPI Runtime 之后，"本地用 MLX 写、集群上同一套代码训练"成为可能。
- **边界仍要注意**：Kubeflow 解决的是编排与生命周期，不解决 GPU 共享、队列公平性和成本归因——那些要靠 Volcano、Kueue 一类的调度层，或者云厂商的托管方案。
- **CNCF 毕业是路线图里唯一与代码无关的一项**，它决定的是生态位而非功能；对选型者的意义是长期维护承诺，而不是新能力。
