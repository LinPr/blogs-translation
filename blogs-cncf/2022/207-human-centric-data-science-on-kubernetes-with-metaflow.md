# 在 Kubernetes 上做以人为本的数据科学：Metaflow 的 K8s 与 Argo Workflows 支持

> 原文标题：Human-centric data science on Kubernetes with Metaflow
> 原文链接：https://www.cncf.io/blog/2022/04/27/human-centric-data-science-on-kubernetes-with-metaflow/
> 发布日期：2022-04-27
> 原文作者：Savin Goyal

---

## 核心要点

- Metaflow 新增对 Kubernetes 的原生支持，作为 AWS 原生路径（AWS Batch / Step Functions）的平等替代方案，数据科学家只需把 `run --with batch` 换成 `run --with kubernetes`，代码一行不改。
- 生产编排阶段（stage 3）原生接入 Argo Workflows，数据科学家只需一条 `argo-workflows create` 命令即可把 flow 部署为生产级定时任务。
- 三阶段迁移路径保持不变：本地原型 → 云端大规模算力 → 生产级高可用编排，关键在于「代码不变、只换后端」。
- Kubernetes 的灵活性同时是它的成本：集群需要自己定制安全策略、自动伸缩与可观测性，Metaflow 不假设集群如何配置。
- 提供了一份基线 Terraform 配置，可在 EKS 上用几条命令拉起 Metaflow 就绪的资源。
- Argo Workflows 集成最初由 SAP 发起的一个 PR 演化而来，经过一年多开发与验证后达到生产可用标准。

## 导读

数据科学的原型阶段需要「人在回路里的快速迭代」，生产阶段需要「无人工干预的高可用」，这两种需求对应的系统本就不同。Metaflow 的回答不是抹平差异，而是让同一个人、同一份代码能平滑地从前者走到后者。这篇文章讲的是这条路径的第二、第三级台阶如何在 2022 年从「只有 AWS 原生服务」变成「也可以走 Kubernetes」，以及为什么这个变化主要利好那些基础设施要求更苛刻的大组织，而不是数据科学家本人。读完你能判断自己的团队该选 AWS 原生路径还是 Kubernetes 路径，以及两条路径各自隐含的运维成本落在谁头上。

---

*就在昨天，我们发布了 [Metaflow](https://docs.metaflow.org/) 对 Kubernetes 的一流支持，作为 AWS 原生服务集成的替代方案。数据科学家可以[把算力扩展到 Kubernetes 集群](https://docs.metaflow.org/metaflow/scaling-out-and-up/effortless-scaling-with-kubernetes)，也可以[把 flow 调度给 Argo Workflows 执行](https://docs.metaflow.org/going-to-production-with-metaflow/scheduling-metaflow-flows/scheduling-with-argo-workflows)。要上手，请读我们的 [Kubernetes 部署指南](https://outerbounds.com/docs/admin/metaflow-on-aws/deployment-guide/terraform-deployment-on-k8s)。*

自从 [Metaflow](https://docs.metaflow.org/) 诞生之初，我们就相信数据科学与机器学习项目应该有一条从原型到生产的无摩擦路径。这话说起来容易，因为「愉悦的原型体验」与「生产部署」对系统的要求差别极大。

我们知道原型受益于「人在回路中」的快速迭代，而生产需要可扩展、高可用、尽可能少人工干预的运维。相应地，支撑快速实验的系统与工具，与现代生产基础设施在本质上是不同的。

我们认为，把这种区分（它有很多合理的技术与组织原因）隐藏起来会适得其反。更好的做法是让数据科学家能轻松地在两个世界之间移动。

## 逐步走向生产的路径

当一个项目从数据科学家的笔记本里毕业、走向生产时，它必须准备好与公司整体的工程基础设施良性协作。数据科学项目可以待在小规模实验专用的围墙花园里的日子已经过去了。项目越早融入其余基础设施，就能越快[开始交付真正的业务价值](https://www.youtube.com/watch?v=Dr6DsWa6Dhg)——而这应当是业界每个数据科学项目的关键目标。

遵循这一理念，Metaflow 鼓励项目通过以下阶段逐步变得生产就绪：

第一阶段，数据科学家在个人工作站上做原型。Metaflow 允许他们[在本地构建与测试工作流](https://docs.metaflow.org/metaflow/basics)，确保当项目准备进入下一阶段时，不需要重新实现或重构。

一旦 Metaflow 被配置为[与公司的云基础设施集成](https://outerbounds.com/docs/admin)（通常由工程团队协助），项目就可以进入第二阶段。代码毫无改动，数据科学家就能用[更大规模的数据与算力](https://docs.metaflow.org/metaflow/scaling-out-and-up)测试自己的工作流，借助云端计算资源。

最后，当项目被验证可以在规模下工作，就可以[部署到生产级的 workflow 编排系统](https://docs.metaflow.org/going-to-production-with-metaflow/scheduling-metaflow-flows)，由它负责以高可用方式保持工作流持续运行，并与周边的生产系统紧密集成。到这个阶段，项目就稳稳地在生产里了：模型定期重新训练，新预测在无人工干预的情况下产出。

## AWS 上以人为本的数据科学

2019 年 [Netflix 开源 Metaflow](https://netflixtechblog.com/open-sourcing-metaflow-a-human-centric-framework-for-data-science-fa72e04a5d9) 时，我们提供了一条基于 Amazon Web Services 服务的毕业路径：

[AWS Batch](https://aws.amazon.com/batch/) 为第二阶段提供了直截了当的解决方案。每当数据科学家想扩展到云端，它就负责即时拉起 EC2 实例。AWS Batch [配置简单](https://outerbounds.com/docs/admin/metaflow-on-aws/deployment-guide)、运维开销极小、除标准 EC2 价格外没有额外费用，因此对「希望以最小麻烦享受云计算好处」的团队是很好的选择。数据科学家只要执行 `run --with batch`，就能把项目扩展到云端。

生产部署方面，AWS 提供了另一个可靠服务 [AWS Step Functions](https://aws.amazon.com/step-functions/)，它在几乎零工程烦恼的前提下让工作流无人工干预地持续运行。数据科学家只需执行 `step-functions create`，就能把项目部署到生产。

总的来说，对已经使用 AWS、且希望以最小运维开销为项目提供三阶段毕业路径的公司，这些 AWS 服务是很好的选择。

## 新增：Kubernetes 上的 Metaflow

AWS 原生路径最大的优点——简单——也可能成为它最大的弱点。虽然许多公司对这条路径很满意，但过去几年里我们听到许多大型组织反映：他们的基础设施需求更苛刻，需要在毕业路径上有更多灵活性。

如今，为工程师提供近乎无限灵活性、让他们构建自定义基础设施的平台是 [Kubernetes](https://kubernetes.io/)。Kubernetes 之于工程与数据科学，就像面粉之于面包：你不该直接吃它，但可以把它当原料烤出好吃的东西（尽管这需要一些技巧与付出）：

这一特性使 Kubernetes 成为「基础设施灵活性需求超出 AWS 原生路径所能提供」的组织的理想答案。**今天我们很高兴宣布，Metaflow 原生支持 Kubernetes 路径，作为与 AWS 原生路径平等的替代方案**：

值得强调的是，Kubernetes 的好处是针对工程师的，[而不是针对使用 Metaflow 的数据科学家——他们本来不必关心底层基础设施](https://huyenchip.com/2021/09/13/data-science-infrastructure.html)。数据科学家照常编写 flow，[只需执行 `run --with kubernetes` 就能扩展到公司的 Kubernetes 集群](https://docs.metaflow.org/metaflow/scaling-out-and-up/effortless-scaling-with-kubernetes)。事实上，任何你以前用 `run --with batch` 跑的 flow，现在都可以用 `run --with kubernetes` 跑，代码一行不改！

Kubernetes 的灵活性也是它最大的缺点：它是一个由无数工具与方法构成的复杂生态。Metaflow-Kubernetes 集成对你集群的配置方式不做太多假设。不过，运营一个为 ML 工作负载量身定制的生产级 Kubernetes 集群，仍然需要做很多选择、权衡与工程投入。

我们提供了一份基线 Terraform 配置，让你能用几条命令在 [AWS 托管的 Kubernetes 服务 EKS](https://aws.amazon.com/eks/) 上部署 Metaflow 就绪的 Kubernetes 资源。但我们预计，严肃的组织大多会想自定义自己的安全策略、自动伸缩策略与可观测性系统。如果想知道怎么做，[加入我们的 Slack 交流最佳实践](http://slack.outerbounds.co/)。

## 新增：Argo Workflows 上的 Metaflow

为了在 Kubernetes 上原生支持生产级 workflow 编排——也就是第三阶段——我们选择了 [Argo Workflows](https://argoproj.github.io/argo-workflows/)。Argo Workflows 可以说是最流行的 Kubernetes 原生 workflow 编排器，除其他用例之外，它也在底层驱动着 [Kubeflow Pipelines](http://kubeflow.org/)。

Argo Workflows 满足[我们对生产级编排器提出的全部要求](https://netflixtechblog.com/unbundling-data-science-workflows-with-metaflow-and-aws-step-functions-d454780c6280)：它扩展性好、高可用，还有一个出色的 UI 帮助做可观测性。和 Kubernetes 一样，它不是数据科学家应当直接使用的工具，但它为 Metaflow 这样以人为本的工具提供了强大的后端。

要享受 Argo Workflows 的好处，数据科学家[只需要知道一条命令](https://docs.metaflow.org/going-to-production-with-metaflow/scheduling-metaflow-flows/scheduling-with-argo-workflows)：`argo-workflows create`。这条命令会把工作流调度到生产级 Kubernetes 基础设施上自动执行，数据科学家的 Python 代码无需任何改动。

想了解 Kubernetes 上的毕业路径（含 Argo Workflows）长什么样，看下面这段简短录屏（无声音）：[Metaflow on Kubernetes & Argo Workflows](https://www.youtube.com/watch?v=mscaF4KrMDY)

Metaflow-Argo Workflows 集成最初由 [SAP](https://sap.com/) 发起——这是「基础设施需求苛刻的大型组织」的典型样本。以下是全程深度参与该集成项目的 SAP **Roman Kindruk** 对采用 Argo Workflows + Metaflow 动机的描述：

> *我们的数据科学家很欣赏 Metaflow 提供的简单直接的 Python 接口。同时，我们的工程师坚定地使用 Kubernetes 与 Argo Workflows，所以我们想要一个能兼得两者之长的方案。我们很高兴看到，当初那个不起眼的 pull request 已经演化成 Metaflow 中对 Argo Workflows 与 Kubernetes 的一流支持！*
>
> Roman Kindruk / SAP

在 SAP 的初始贡献之后，我们与 Argo Workflows 社区紧密合作，确保该集成与其长期路线图一致。Argo Workflows 维护者 **Yuan Tang** 评论道：

> *我们非常高兴能与 Outerbounds 团队合作，为 Metaflow 与 Argo Workflows 之间提供一流的集成。我们致力于让 Argo Workflows 成为 Kubernetes 上最健壮、最可扩展的 workflow 编排器，能够满足即使最苛刻的组织需求。*
>
> [Yuan Tang](https://terrytangyuan.github.io/about/) / Argo Workflows & Akuity

经过一年多的大量开发、测试与验证，这个集成今天达到了我们对生产就绪的高标准。我们很高兴邀请你在自己的环境中部署并试用它！

下图是三个阶段与两种后端选择的对应关系：

{{< figure src="/images/posts/cncf/207-human-centric-data-science-on-kubernetes-with-metaflow/01-three-stages.svg"
    caption="同一份 Python flow 从笔记本走到生产：第二阶段把算力外包给 Batch 或 K8s，第三阶段把调度外包给 Step Functions 或 Argo Workflows，代码始终不变。" >}}

## 下一步

如果你想让现有的 Kubernetes 基础设施被数据科学家轻松用起来，Metaflow 是个很好的选择。他们可以依靠 Kubernetes 扩展项目、自信地部署到生产，而不必暴露在现代基础设施的复杂性面前。

要上手，请看 [Kubernetes 部署指南](https://outerbounds.com/docs/admin/metaflow-on-aws/deployment-guide/terraform-deployment-on-k8s)。如果你在犹豫该走 AWS 原生路径还是 Kubernetes 路径，加入 [Metaflow 支持 Slack](http://slack.outerbounds.co/) 获取更多信息与指导。无论选哪条，我们都非常感谢你的反馈与功能需求！

> 💡 **译注**：这里「代码不变」能成立，是因为 Metaflow 把「在哪里算」抽象成了 flow 装饰器上的一个参数（`batch` / `kubernetes`），而把「按什么顺序算、产物存哪」交给 flow 的 DAG 与 datastore 层。真正迁移时要动的往往不是 Python 代码，而是外围三样东西：镜像里是否装齐依赖、任务 Pod 的 resource request 与 service account 权限、以及 datastore（S3）的访问凭证。选 Kubernetes 路径时，这部分工程量会从「数据科学家零感知」变成「平台团队必须补齐」。

## 总结

- **切换后端只是一条命令，但决策不是**：`run --with batch` → `run --with kubernetes`、`step-functions create` → `argo-workflows create`，命令层面的迁移成本近乎为零；真正的成本在集群侧的定制与运维。
- **AWS 原生路径适合「想要最少运维开销」的团队**，Kubernetes 路径适合「基础设施需求超出托管服务表达能力」的大型组织。选型问题不是技术优劣，而是运维责任由谁承担。
- **Argo Workflows 是第三阶段在 K8s 上的答案**，它满足可扩展、高可用、有可用 UI 三项要求；注意它是数据科学家的后端而非前端，不应要求他们直接操作。
- **Metaflow 刻意不抹平原型与生产的差异**，而是让同一份产物穿过两种环境；理解这一点才能理解为什么每个阶段只换「执行后端」而不改代码。
- **容易踩的坑**：基线 Terraform 只覆盖 EKS 上的起步配置，安全策略、autoscaling、可观测性都要自己补；此外集成不对集群配置做假设，意味着元数据存储与对象存储的连通性需要自行验证。
- **组织层面的信号**：这个集成源自 SAP 的一个 PR 而非 Netflix 内部需求，说明 K8s 路径的需求方是有平台团队的大企业——如果你的团队没有专职平台工程能力，AWS 原生路径仍然是更省事的选择。
