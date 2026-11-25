# Kubeflow 公布多项云原生新进展，为 AI 负载加速

> 原文标题：Kubeflow unveils new cloud native innovations to supercharge AI
> 原文链接：https://www.cncf.io/blog/2026/07/28/kubeflow-unveils-new-cloud-native-innovations-to-supercharge-ai/
> 发布日期：2026-07-28
> 原文作者：Kubeflow

---

## 核心要点

- Kubeflow 已正式提交 CNCF 毕业（Graduation）申请，定位从「实验性 ML 工具集」转向生产就绪的云原生机器学习生态。
- Kale 2.0 正式并入 Kubeflow 生态，把带注解的 Jupyter Notebook 直接编译成 Kubeflow Pipelines v2（KFPv2）流水线，无需手写 KFP SDK 代码。
- Kubeflow SDK 新增原生 Spark Connect 支持与 LLM 微调 blueprint，并把数据处理、流水线编排、分布式训练、超参调优收敛到同一个 Python 接口。
- Kubeflow Trainer 通过 MPI 支持把分布式 AI 训练与 HPC 负载统一到一套 API，社区正推进 `OptimizationJob` CRD 与 GRPO/PPO 等强化学习后训练负载。
- Kubeflow Community Distribution 26.03.1 官方验证 Kubernetes 1.34+，Pipelines v1 与 v2 均满足 Pod Security Standards Restricted；同批把 Trainer 升到 v2.2.0、Dashboards 升到 v2.0、Notebooks 升到 v1.11。
- 新增 Outreach Program 与 ML Experience 工作组，8 月 19 日举办 Kubeflow Community Showcase 2026（15:00 GMT）。

## 导读

Kubeflow 在 KubeCon + CloudNativeCon Japan 2026 上一次性放出四类更新：Kale 2.0 正式入编、Notebooks v2 重写、SDK 与 Trainer 的能力扩张、以及 26.03 发行版。这些更新指向同一个目标——让平台团队用 Kubernetes 原生的方式交付 ML 环境，同时让数据科学家少碰基础设施。本文逐项拆解每项更新的具体内容、版本号与限制条件，并给出社区参与入口。读完你能判断哪些能力已经可上生产、哪些还停在 alpha 阶段。

---

[Kubeflow](https://www.kubeflow.org/) 在 KubeCon + CloudNativeCon Japan 2026 上发布的消息，涵盖了几项重要进展与社区计划。

Kubeflow 项目正快速迈向 CNCF 毕业（Graduation），强调自身正在演进为一个成熟、生产就绪的 ML 生态。推动这一势头的是项目在多个方向上的里程碑：技术侧，Kale 2.0 正式集成，Kubeflow SDK 有显著增强；与此并行，新的 Kubeflow Trainer 被定位为 Kubernetes 上分布式 AI 与 HPC 负载的下一阶段方案；此外，Kubeflow Community Distribution 26.03 版本继续带来平台级的实质改进。

与技术进步相辅相成的是社区投入的增长。新成立的 Outreach Program 与 ML Experience 工作组正在积极推动这项工作，两者的目标都是提升采用率、降低入门门槛。为进一步促进协作，社区还在筹备 8 月 19 日（周三）的一场[线上活动](https://community2.cncf.io/events/details/cncf-virtual-project-events-hosted-by-cncf-presents-kubeflow-community-showcase-2026-genai-and-mlops-in-action/)。

## Kale 正式成为 Kubeflow 生态的一部分

Kale（Kubeflow Automated pipeLines Engine）能把加了注解的 Jupyter Notebook 转成生产可用的 [Kubeflow Pipelines](https://www.kubeflow.org/docs/components/pipelines/)，而你不必写一行 KFP SDK 代码。随着 [Kale](https://www.kubeflow.org/docs/components/kale/) 2.0 发布，这一核心使命被彻底现代化，以支持 Kubeflow Pipelines v2（KFPv2）架构。

更多细节见 [Kale 发布博客](https://blog.kubeflow.org/kale-2.0-release/)。

> 💡 **译注**：Kale 的价值在于「把 notebook 当源码」——数据科学家日常就在 notebook 里迭代，Kale 通过 cell 注解（如 `#pipeline`、`#imports`）把执行顺序、依赖和镜像解析出来，编译成 DAG。难点也在这里：KFP v2 换掉了 v1 的编译产物与执行模型（v2 IR 配合 Kubernetes 侧的 launcher/driver），旧 notebook 的转换结果无法直接复用，所以 Kale 2.0 的主要工作量是重写编译后端，而不是加几个注解。

## Kubeflow Notebooks v2

Kubeflow Notebooks 即将发布 v2——下一个大版本。

Kubeflow Notebooks v2 是一次从底层重写，引入声明式、CRD 驱动的架构，用来在 Kubernetes 上管理 JupyterLab、RStudio、VS Code 这类交互式 AI/ML 环境：平台团队获得对 notebook 环境的模板化管控，数据科学家的使用体验则被简化。目前已提供 alpha 版本，团队正在向生产可用的 GA 版本推进。

了解更多：见 [FAQ](https://github.com/kubeflow/notebooks/issues/85)，在 [#kubeflow-notebooks Slack](https://www.kubeflow.org/docs/about/community/#kubeflow-slack-channels) 频道打个招呼，并报名[每周例会](https://www.kubeflow.org/docs/about/community/#kubeflow-community-meetings)。注意：如果亚洲时区的参与意愿足够，我们会专门开一个会议时段。

## Kubeflow 技术更新

### Kubeflow SDK：原生 Spark Connect 支持 + 简化的 LLM 微调

最新版本的 Kubeflow SDK 朝着「用统一开发体验构建端到端大规模 AI 负载」迈出了一大步。在这个版本里，数据处理、流水线编排、分布式训练与超参调优全部收敛到同一个一致的 Python 接口之下，减少了把不同工具缝合在一起的摩擦。

最值得提的新增能力是原生 Spark 支持：用户可以不经任何基础设施配置就在 Kubernetes 上跑 Spark。开发者既能拉起交互式 Spark 会话做数据探索，也能提交大规模的批处理 ETL 作业。

该版本还引入了 Kubeflow Pipelines 集成，让用户从编写流水线到运行、监控流水线，全流程都在同一个 SDK 里完成。在这些能力之上，SDK 继续简化后训练（post-training）能力，内置了 LLM 微调的 blueprint。

展望后续，SDK 将通过计划中的 OpenTelemetry 插桩与 MLflow 实验追踪，带来一等公民的可观测性，让团队在 AI 生命周期的每个阶段都能一致地看到指标与运行历史。

把文中提到的各个组件按 ML 生命周期的顺序排开，大致是下面这条链路：

{{< figure src="/images/posts/cncf/1556-kubeflow-unveils-new-cloud-native-innovations-to-supercharge-ai/01-lifecycle.svg"
    caption="Notebook 与 Kale 是入口，Pipelines 负责编排，Trainer 与 Spark 负责执行，Model Registry 登记产物；箭头表示声明与产物的向下传递，不是数据面调用链。" >}}

### Kubeflow Trainer：Kubernetes 上分布式 AI 与 HPC 负载的下一阶段

新的 [Kubeflow Trainer](https://trainer.kubeflow.org/en/latest/) 被定位为引领 Kubernetes 上下一代分布式 AI 负载。Kubeflow Trainer 已超出最初的范围，现在通过 MPI 支持，让用户把分布式 AI 训练与高性能计算（HPC）负载统一起来。

社区也在持续扩展 Trainer 的能力。目前有一项提案正在推进：通过新的 `OptimizationJob` CRD 引入[超参优化作业](https://github.com/kubeflow/trainer/pull/3565)，为超参调优提供 Kubernetes 原生的做法。此外，支持[强化学习负载](https://github.com/kubeflow/trainer/issues/3508)以用于 LLM 后训练的工作也在进行中，用户可以借助 Kubeflow Trainer 在 Kubernetes 上无缝运行 GRPO、PPO 等 RL 算法。

### Kubeflow Community Distribution 26.03 发布公告

Kubeflow Community Distribution 26.03.1 带来了实质性的平台改进，聚焦可扩展性、安全性与运维效率。该版本显著降低了每命名空间的开销，强化了多租户默认配置，并提升了在 Kubernetes 上大规模运行 Kubeflow 的整体可靠性。

**关键平台更新：**

- **Kubernetes 支持：** 已针对 Kubernetes 1.34+ 完成官方验证。
- **安全增强：** 实现了 Kubeflow Pipelines v1 与 v2 同时兼容 Pod Security Standards（PSS）Restricted 策略，确保更严格的默认开箱安全合规。

**组件升级（26.03）**

该版本包含 ML 生命周期各组件的关键版本升级：

- **Kubeflow Pipelines：** v2.16.0
- **Spark Operator：** v2.5.0
- **Model Registry：** v0.3.5

**Release 26.03.1**

最新的 **26.03.1** 后续版本会在这一基础上进一步更新组件，包括：

- **Trainer：** v2.2.0
- **Dashboards：** v2.0
- **Notebooks：** v1.11
- **Notebook 2.0：** Alpha 版本
- KServe Web Application：v0.18.0

**了解更多：** 完整的发布说明、部署指引与全量 manifest，见官方 GitHub 仓库：[Kubeflow Manifests 26.03.01 Release](https://github.com/kubeflow/manifests/releases/tag/26.03)。

### Kubeflow 迈向毕业

Kubeflow 已正式申请 CNCF 毕业，并正努力演进为一个完全成熟、生产就绪的云原生机器学习生态。后续进展敬请关注。

## Kubeflow 社区工作

### Kubeflow Outreach Program

新的 Outreach Program 通过专门的导师辅导、教育项目与贡献者推广，推动全球采用与社区增长。Outreach Program 每月举办公开会议，用于讨论、辅导与社区外联。该项目同时宣布了「Contributor of the Month」计划，以表彰贡献者及其对社区的影响。更多信息见[这里](https://www.kubeflow.org/docs/about/contributor-of-the-month/)。

在[我们的日历](https://zoom-lfx.platform.linuxfoundation.org/meetings/kubeflow)上查看下一次会议。

### Kubeflow ML Experience 工作组

Machine Learning Experience 工作组专注于降低入门门槛：打磨用户界面，并理顺端到端的数据科学生命周期，Kubeflow SDK 就是一例。

### Kubeflow Community Showcase 2026：GenAI 与 MLOps 实战

Kubeflow Community Showcase 2026 是一场为期半天的线上活动，聚焦 Kubeflow 社区的真实用例与创新。欢迎与行业领袖、维护者和社区成员一起，了解实践方案、演示与成功案例。我们将分享技术深潜，讲清 Kubeflow 如何在云、混合与边缘环境中支撑 GenAI、MLOps 与 LLMOps。

- **日期**：8 月 19 日
- **时间**：15:00 GMT
- **更多信息与报名：**[**Kubeflow Community Showcase 2026 活动页面**](https://community2.cncf.io/events/details/cncf-virtual-project-events-hosted-by-cncf-presents-kubeflow-community-showcase-2026-genai-and-mlops-in-action/)

### 其他社区资源

- [Kubeflow Distribution Committee](https://github.com/kubeflow/community/blob/master/committee-distribution/README.md)
- [Kubeflow Ecosystem Process](https://github.com/kubeflow/community/blob/master/ecosystem/README.md)
- [Kubeflow Subprojects Maturity Levels](https://github.com/kubeflow/community/blob/master/subprojects/maturity_requirements.md)

---

## 总结

- **这是一次「整合」而非「新项目」的发布**：Kale 入编、SDK 收敛、Trainer 定位升级，主线是把原本分散的子项目拼成一条从数据准备到训练、调优、流水线的连续路径。
- **版本号比宣传语更值得看**：26.03.1 明确了 Kubernetes 1.34+、Pipelines v2.16.0、Trainer v2.2.0、Notebooks v1.11 这些具体锚点，PSS Restricted 同时覆盖 Pipelines v1 与 v2，这是多租户集群能不能落地的前提。
- **成熟度分层清晰**：Notebooks v2 与 Notebook 2.0 仍是 alpha，Kale 2.0 与 SDK 的新能力已可用，Trainer 的 `OptimizationJob` 与 RL 支持还停留在提案/进行中，选型时要按这个梯度安排。
- **可观测性是下一步的关键补齐**：SDK 计划引入 OpenTelemetry 插桩与 MLflow 实验追踪，意味着 Kubeflow 想把「跑得起来」推进到「跑得可解释、可复现」。
- **毕业申请是信号不是结论**：CNCF Graduation 需要证明采用规模、治理成熟度与安全审计等条件，在正式通过前，生产环境仍应以发行版的实际验证结论为准。
