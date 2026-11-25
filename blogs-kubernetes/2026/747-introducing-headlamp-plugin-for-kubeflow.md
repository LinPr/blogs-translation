# 在 Kubernetes 上运行 AI/ML 工作负载：Kubeflow 的 Headlamp 插件

> 原文标题：Operating AI/ML Workloads on Kubernetes: A Headlamp Plugin for Kubeflow
> 原文链接：https://kubernetes.io/blog/2026/07/13/introducing-headlamp-plugin-for-kubeflow/
> 发布日期：2026-07-13
> 原文作者：Alok Dangre（independent）

---

## 核心要点

- Headlamp Kubeflow 插件把 Kubeflow 的 CRD（Notebook、Pipeline、Katib Experiment、TrainJob、SparkApplication 等）直接渲染在通用 Kubernetes UI 里，运维人员不必在 ML 仪表盘和 `kubectl` 之间来回切换。
- 插件通过发现集群上已安装的 Kubeflow API group 来决定显示哪些分区，因此模块化安装（只装 Notebooks 或只装 Training）也能正常工作，不会出现空面板。
- Pipelines 视图**直接读 Kubernetes API 资源**，不查询 Kubeflow Pipelines API 服务或后端数据库，所以即使该服务不可用也能查看已存的 pipeline 状态。
- Notebook 详情页一次给出 Pod condition 的 `reason`/`message`、CPU/内存/GPU 的 requests 与 limits、卷挂载及其后端类型、引用了 Secret/ConfigMap 的环境变量、sidecar 容器与节点容忍，替代多条 `kubectl describe`。
- 插件还注册了 Headlamp map source，把 Notebook、Profile、PodDefault、Experiment、Pipeline、SparkApplication、TrainJob 画成图节点，边依据 `.metadata.ownerReferences` 生成。
- 代码采用 Apache 2.0，在 Kubernetes SIG UI 下开发；可以用「只装 CRD + 样例资源」的轻量集群做评估。

## 导读

Kubernetes 已经成为 AI/ML 工作负载的默认平台，Kubeflow 则把这些工作负载都建模成 CRD——这本来是对集群运维者的礼物，因为 ML 资源可以和集群里其他东西用同一套原语观测和治理。但现实中随平台附带的专用 ML 仪表盘把底下的 Kubernetes 层藏了起来：notebook 卡住、训练失败时，运维者往往只能退回 `kubectl` 去看 Pod 层面到底发生了什么。这篇短文介绍 Headlamp Kubeflow 插件，它在通用 Kubernetes UI 里暴露 Kubeflow 的自定义资源，从而补上这一层视野。文中还给出了一个可复用的模式：任何 CRD 密集的平台，都可以在运维者本来就在用的界面里展示集群层面的真相。

---

Kubernetes 已经悄然成为 AI 与机器学习的默认平台。无论你是在为数据科学家运行 notebook server、调度分布式训练作业、调超参数，还是编排多步 ML pipeline，这些工作负载越来越多地落在 Kubernetes 集群上。[Kubeflow](https://www.kubeflow.org/) 是组装这套栈最流行的方式之一，而且它用的是 Kubernetes 原生做法：每项能力都暴露为一个 Custom Resource Definition（CRD）。

这个设计对集群运维者来说是份礼物，因为这意味着 ML 工作负载可以用与集群里其他一切相同的原语来观测和管理。但在实践中，这些平台自带的专用 ML 仪表盘把底下的 Kubernetes 层藏了起来。当一个 notebook 卡住、或一次训练运行失败时，运维者常常只能退回 `kubectl`，去弄清 Pod 层面究竟发生了什么。

本文介绍 **Headlamp Kubeflow 插件**，它把 Kubeflow 的自定义资源直接呈现在一个通用 Kubernetes UI 里，从而补上这个缺口。这也是一个可借鉴的范例：任何 CRD 密集的平台都能采用同样的模式——到运维者已经在工作的地方去找他们，并给他们看集群层面的真相。

Headlamp 本身是一个可扩展的 Kubernetes Web UI，由 [Kubernetes SIG UI](https://github.com/kubernetes-sigs/headlamp) 维护，采用 Apache 2.0 许可。它既能作为桌面应用运行，也能在集群内运行，其插件系统让任何人都能为自定义资源添加一等公民的视图。

## 为什么运维者需要另一种视图

专用 ML 仪表盘帮助数据科学家提交实验、pipeline 和 notebook。集群运维者与站点可靠性工程师（SRE）排查的则是底下那些 Kubernetes 资源，他们问的是不同的问题：

- 一个 notebook 为什么卡住？是 `ImagePullBackOff`、`OOMKilled`，还是 Pod 在等一个 PersistentVolumeClaim？
- 最近跨 namespace 有哪些 Run 资源失败了？
- 某个 Katib Experiment 报告哪一组参数是最优的？
- TrainJob 资源引用的 TrainingRuntime 资源是否符合预期？
- 有哪些批处理工作负载在运行，Kubernetes 报告的状态是什么？

Headlamp Kubeflow 插件直接从 Kubernetes API server 读取数据来回答这些问题。它展示 Pod condition、Kubernetes 的失败原因，以及跨 namespace 的资源，不需要任何中间 ML 服务或数据库。

下图对比了两条读路径：

{{< figure src="/images/posts/kubernetes/747-introducing-headlamp-plugin-for-kubeflow/01-read-path.svg" caption="传统 ML 仪表盘只认自己的 API 与数据库，Pod 层在它的视野之外；Headlamp 插件直接读 API server 里的 Kubeflow CRD，因此 CRD 状态与底下 Pod、PVC、Event 出现在同一个界面。" >}}

## 插件覆盖的范围

Kubeflow 是模块化的，团队往往只安装自己需要的组件。插件会发现在某个集群上安装了哪些 Kubeflow API group，并只显示对应的分区。

插件支持以下组件族与 API 资源：

| 组件 | 用途 | API 资源 |
| --- | --- | --- |
| **Notebooks** | 提供 Jupyter、VS Code、RStudio 等开发环境 | Notebook, Profile, PodDefault |
| **Pipelines** | 定义并追踪 pipeline、版本、实验、运行与调度 | Pipeline, PipelineVersion, Run, RecurringRun, Experiment |
| **Katib** | 自动化超参数调优与神经网络架构搜索 | Experiment, Trial, Suggestion |
| **Training** | 运行 PyTorch、TensorFlow 等分布式训练作业 | TrainJob, TrainingRuntime, ClusterTrainingRuntime |
| **Spark** | 用 Apache Spark 做大规模数据处理 | SparkApplication, ScheduledSparkApplication |

## 你能看到什么

### 检查 notebook 的 Pod

Notebook 详情视图展示 Pod condition 及其 `reason` 与 `message` 字段。它还展示 CPU、内存、GPU 的 requests 与 limits；卷挂载及其后端类型，例如 PersistentVolumeClaim、ConfigMap、Secret 或 `emptyDir`；引用了 Secret 或 ConfigMap 对象的环境变量；sidecar 容器；以及节点容忍（tolerations）。这个视图把原本需要好几条 `kubectl describe` 才能凑齐的信息集中到一处。

### 检查超参数调优

Katib 视图展示调优算法、搜索空间、每个 Trial 及其实时状态，以及当前最优 Trial 的指标值和参数取值。它们还展示 early-stopping 配置和提前停止的 Trial 资源数量，因此你可以不离开集群 UI 就跟踪整个搜索过程。

### 不依赖后端数据库检查 pipeline 状态

Pipelines 视图直接读取 Kubernetes API 资源，不查询 Kubeflow Pipelines API 服务或后端数据库。即使该服务不可用，你也能查看已存的 pipeline 状态。Pipeline 详情视图把最新与上一个 PipelineVersion 的 spec 做并排 YAML diff。Run 视图展示状态与时长，RecurringRun 视图把调度显示为人类可读的形式，artifacts 视图则汇总近期 Run 资源里的 `pipelineRoot` 取值。

> 💡 **译注**：这里的设计取舍值得注意。Kubeflow Pipelines 传统上把 pipeline/run 的元数据存在自己的 MySQL 里，UI 通过 API 服务查询——于是「数据库挂了 = 看不到状态」。而 pipeline 的 CRD 与后端数据库里其实是同一批信息的两个副本。只读 CRD 意味着 UI 的可用性不再受后端服务拖累，代价是它只能看到「集群里还存着的」那部分记录（CRD 被清理后就没有了），也无法展示只在数据库里才有的运行细节，比如每个 step 的 artifact 列表。

### 映射 ML 资源关系

插件注册了一个 [Headlamp map source](https://headlamp.dev/docs/latest/development/plugins/functionality/extending-the-map/)，把 Notebook、Profile、PodDefault、Experiment、Pipeline、SparkApplication、TrainJob 资源渲染成图节点。它依据 `.metadata.ownerReferences` 在受支持的资源之间连边。当你把鼠标悬停在这些资源上时，Headlamp 还会显示内联摘要。

## 试一下

[Kubeflow 插件 README](https://github.com/headlamp-k8s/plugins/blob/main/kubeflow/README.md) 说明了安装方式与本地集群搭建方法，其中包括一条只装 CRD 的轻量评估路径。由于插件是发现已安装的 API group，你既可以把它用在现有的模块化 Kubeflow 安装上，也可以只创建 CRD 和样例资源，搭一个用于评估的集群。

## 把这个模式用到其他平台

Kubeflow 说明了一个更普遍的模式。平台常常用自定义资源来建模领域特有的工作流，它们的仪表盘聚焦于这些工作流，而 Kubernetes 运维者同时还需要底下那些 API 资源与 Pod 的状态。在通用 Kubernetes UI 里做一个 CRD 驱动的插件，就能暴露这些状态，而不必让运维者在互不相关的工具之间切换。

该插件采用 Apache 2.0 许可，在 Kubernetes SIG UI 下开发。要报告问题或贡献改进，请使用 Headlamp 插件仓库的 [issue tracker](https://github.com/headlamp-k8s/plugins/issues) 或 [pull request](https://github.com/headlamp-k8s/plugins/pulls)。

---

## 总结

- **它是一个视图层，不是新平台**：插件只从 Kubernetes API server 读数据，不引入中间服务或数据库，所以部署成本和运维面几乎为零。
- **发现式渲染是模块化的关键**：先探测集群上有哪些 Kubeflow API group，再决定显示哪些分区；这让「只装 Training」和「装全套」的集群都能得到干净的界面。
- **对 SRE 更高的价值在 Notebook 详情页**：`reason`/`message`、requests/limits、卷后端类型、sidecar、容忍集中在一处，把「翻五条 `kubectl describe`」压缩成一次点击。
- **map source 是容易被忽略的一环**：基于 `ownerReferences` 连边，能直观看到 TrainJob 与 TrainingRuntime、Notebook 与 Profile 之间的引用是否如预期。
- **模式可复制**：凡是「领域工作流用 CRD 建模、同时在 Kubernetes 上运行」的平台（ML、数据、中间件 operator），都可以照这个思路在通用 UI 里补上集群层面的视野。
- 一句话：把 Kubeflow 的 CRD 搬进 Headlamp，让 ML 工作负载和集群里其他一切用同一套语言被观测。
