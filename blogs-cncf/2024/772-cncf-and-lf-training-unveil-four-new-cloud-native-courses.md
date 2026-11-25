# CNCF 与 LF Training 联合推出四门新的云原生课程

> 原文标题：CNCF and LF Training unveil four new cloud native courses
> 原文链接：https://www.cncf.io/blog/2024/03/20/cncf-and-lf-training-unveil-four-new-cloud-native-courses/
> 发布日期：2024-03-20

---

## 核心要点

- CNCF 与 [Linux Foundation Training and Certification](https://training.linuxfoundation.org/) 合作新增 **四门**课程：Argo（LFS256）、KEDA（LFS257）、Kyverno（LFS255）、Kubeflow（LFS147x）。
- LFS256 面向 DevOps 工程师、SysAdmin 与 IT 经理，课程设计目标之一是帮考生通过 **CAPA（Certified Argo Project Associate）** 认证。
- LFS257 聚焦 Kubernetes 事件驱动自动伸缩，定位是 Kubernetes 管理员、DevOps 工程师与云原生从业者的必备技能。
- LFS255 面向 Kubernetes 工程师、集群运维与安全从业者，落点是策略管理、报告与资源治理三类能力。
- LFS147x 是**唯一托管在 edX 平台**上的一门，主题是 AI/ML 工具链，面向开发者、工程师、数据科学家，以及任何想理解「跑在 Kubernetes 上的机器学习工具链」的人。
- 四门课覆盖了交付（Argo）、伸缩（KEDA）、安全（Kyverno）、AI 负载（Kubeflow）四条当下最常被落地的能力线。

## 导读

这是一则课程上架公告，信息密度不高，但它给出的编号与定位值得记下来：LFS256、LFS257、LFS255 走 Linux Foundation 自有培训平台，LFS147x 走 edX，四门课分别对应 GitOps 交付、事件驱动伸缩、策略与安全、AI/ML 工具链。公告里唯一带「认证」属性的一条是 LFS256 与 CAPA 的对齐关系，其余三门目前只说明面向人群与能力目标。如果你的团队在做云原生技能盘点，这份清单可以直接当作四条能力线的课程参照。

---

我们很高兴地宣布，与 [Linux Foundation Training and Certification](https://training.linuxfoundation.org/) 一起，我们为社区新增了四门课程。

## [**DevOps and Workflow Management with Argo（LFS256）**](https://training.linuxfoundation.org/training/devops-and-workflow-management-with-argo-lfs256/)

Argo 提供了一个健壮的框架，用来在 Kubernetes 上管理复杂的 GitOps 风格工作流，使组织能够简化部署流程、提升运维效率。

这门课程教 DevOps 工程师、SysAdmin 与 IT 经理如何落地 Argo，以管理复杂的部署与工作流。除真实场景经验与配套学习之外，课程还会帮助学员获得通过 [Certified Argo Project Associate](https://training.linuxfoundation.org/certification/certified-argo-project-associate-capa/)（CAPA）认证考试所需的知识与技能。

了解更多[课程信息](https://training.linuxfoundation.org/blog/lfs256/)。

## [**Mastering Kubernetes Event-Driven Autoscaling with KEDA（LFS257）**](https://training.linuxfoundation.org/training/mastering-kubernetes-event-driven-autoscaling-with-keda-lfs257/)

对云原生从业者而言，用 KEDA 做事件驱动自动伸缩是必备技能。这门课面向 Kubernetes 管理员、DevOps 工程师与云原生从业者，为开发者提供配置与调优 KEDA 所需的核心能力，以做到高效的资源管理与及时响应的伸缩。

了解更多[课程信息](https://training.linuxfoundation.org/blog/lfs257/)。

> 💡 **译注**：KEDA 与 HPA 的分工常被混淆——HPA 依据 CPU、内存这类资源指标做伸缩，KEDA 则依据外部事件源（队列长度、Kafka lag、cron 表达式等）驱动伸缩，而且支持把副本数缩到 0。因此 LFS257 强调的「事件驱动」不是营销词，而是指一类 HPA 原生覆盖不到的伸缩信号，这也是它值得单独开一门课的原因。

## [**Mastering Kubernetes Security with Kyverno（LFS255）**](https://training.linuxfoundation.org/training/mastering-kubernetes-security-with-kyverno-lfs255/)

随着 Kubernetes 持续演化为编排领域事实上的标准，掌握 Kubernetes 与云原生安全已经变得极其重要。

这门课程是围绕 Kubernetes 工程师、集群运维人员与安全从业者设计的。它帮助 IT 从业者熟练掌握 Kubernetes 的策略管理、报告能力，以及更有效地管理 Kubernetes 资源。因此，学员可以借助这门课建立胜任 Kubernetes 安全专家、DevSecOps 工程师或 Kubernetes 管理员岗位所需的技能。

了解更多[课程信息](https://training.linuxfoundation.org/blog/lfs255/)。

## [**Introduction to AI/ML Toolkits with Kubeflow（LFS147x）**](http://www.edx.org/learn/artificial-intelligence/the-linux-foundation-introduction-to-ai-ml-toolkits-with-kubeflow)

这门课托管在 edX 平台上，面向开发者、工程师、数据科学家，以及任何想理解「一套借助 Kubernetes 能力的机器学习工具链长什么样」的人。学员将学会用 Kubeflow 部署真实世界的 ML 项目。

了解更多[课程信息](https://training.linuxfoundation.org/blog/lfs147x/)，该课程托管在 edX 平台。

CNCF 全部课程与认证的信息可以在[这里](https://www.cncf.io/training/certification/)找到。

---

## 总结

- **四门课对应四条能力线**：Argo 管交付、KEDA 管伸缩、Kyverno 管策略与安全、Kubeflow 管 AI/ML 负载，覆盖了 2024 年前后最常见的落地场景。
- **只有 LFS256 明确挂了认证**：它与 CAPA 考试对齐；另外三门目前只声明面向人群与能力目标，报考前别默认它们能直接兑换某张证书。
- **托管平台不统一**：LFS255/256/257 在 Linux Foundation 培训平台，LFS147x 在 edX——企业采购与学习记录归档时要注意这一差别。
- **课程定位是「会用」而非「读源码」**：从描述看四门课都围绕操作与配置展开，适合作为团队入职培训或考前准备，不替代官方文档与项目实践。
- **一句话**：这是一次技能清单式的补全，把当时最热的四个项目各自补上了一门系统课。
