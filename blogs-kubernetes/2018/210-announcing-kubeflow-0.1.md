# 宣布 Kubeflow 0.1

> 原文标题：Announcing Kubeflow 0.1
> 原文链接：https://kubernetes.io/blog/2018/05/04/announcing-kubeflow-0.1/
> 发布日期：2018-05-04

---

## 核心要点

- 距 2017 年 12 月首次公布仅五个多月，Kubeflow 已有 **70+ 贡献者、20+ 贡献组织、15 个仓库、3100+ GitHub star、700+ commit**，进入 GitHub 项目的前 2%。
- Kubeflow 0.1 提供「最小可用包集」：**Jupyter Hub**（交互式协作训练）、**TensorFlow Training Controller**（原生分布式训练）、**TensorFlow Serving**（托管）、**Argo**（工作流）、**Seldon Core**（复杂推理与非 TF 模型）、**Ambassador**（反向代理）。
- 上手只需 `ks init` + 4 条 `ks pkg install` + `ks generate` + `ks apply`，版本钉在 `v0.1.3`，全部基于 ksonnet。
- 社区贡献覆盖 Caffe2、PyTorch 的 operator，Horovod & OpenMPI 的分布式训练加速，Katib 超参调优，Pachyderm 数据流水线，Kubebench 基准测试，IAP 身份认证，以及实验性的 Kubernetes volume controller。
- 0.2 版计划在当年夏天发布，重点包括 **bootstrap container 简化安装**、加速器集成改进、支持 Spark ML / XGBoost / sklearn、TF Serving 自动伸缩、程序化数据变换（如 tf.transform）。
- 官方强调最重要的一项特性「还没被提出来」，明确征集社区反馈——这是当时项目早期的典型姿态。

## 导读

这是 Kubeflow 从一次 KubeCon 主题演讲变成「可安装的东西」的节点。2017 年 12 月它还只是一个组合式 ML 栈的构想，五个月后 0.1 版本给出了六个组件加一条 ksonnet 安装路径。这篇文章信息密度不高，但很值得作为历史坐标来看：它列出的组件清单（JupyterHub、TFJob、TF Serving、Argo、Seldon、Ambassador）几乎定义了此后两年 Kubeflow 的骨架，而它坦白的短板（安装复杂、加速器支持弱、只支持 TF）也正好是后续版本逐个攻破的目标。想理解「为什么 Kubeflow 后来转向 Kustomize 并拆分出独立 operator」，从这里能看出起点。

---

# 上次见面之后

自从 Kubeflow 在[上届 KubeCon+CloudNativeCon](https://kccncna17.sched.com/event/CU5v/hot-dogs-or-not-at-scale-with-kubernetes-i-vish-kannan-david-aronchick-google) [首次公布](https://kubernetes.io/blog/2017/12/introducing-kubeflow-composable)以来，社区对「为 Kubernetes 打造优秀 ML 栈」的热情既让我们意外，也让我们欣喜。短短五个多月里，[Kubeflow 项目](https://github.com/kubeflow)如今已经有：

- 70+ 贡献者
- 20+ 贡献组织
- 15 个仓库
- 3100+ GitHub star
- 700+ commit

并且已经跻身 GitHub 项目历史前 2%。

人们也很乐于聊 Kubeflow！Kubeflow 社区还在世界各地举办了 meetup、演讲和公开分享，参与者数以千计。有了这些帮助，我们从「构建第一个模型」一直到「构建可用于生产的高规模部署」，在 ML 的每一步上都已经开始取得实质进展。归根到底，我们的使命始终不变：我们希望让数据科学家和软件工程师专注于他们擅长的事，办法是给他们一个易用、可移植、可扩展的 ML 栈。

# 介绍 Kubeflow 0.1

今天，我们很自豪地宣布 Kubeflow 0.1 可用。它提供了一组最小化的包，让你可以开始开发、训练和部署 ML。只要几条命令，你就能得到：

- **Jupyter Hub** —— 用于协作式、交互式训练
- 一个**带原生分布式训练的 TensorFlow Training Controller**
- 一个用于托管的 **TensorFlow Serving**
- **Argo** —— 用于工作流
- **SeldonCore** —— 用于复杂推理和非 TF 模型
- **Ambassador** —— 用于反向代理
- 一套「接线」，让它能在任何地方的任何 Kubernetes 上跑起来

{{< figure src="/images/posts/kubernetes/210-announcing-kubeflow-0.1/01-kubeflow-stack.svg"
    caption="Kubeflow 0.1 的组件分工：Ambassador 作为入口，JupyterHub 开发、TFJob 训练、Argo/Pachyderm/Katib 管流水线与调参、TF Serving 与 Seldon 负责推理，全部由 ksonnet 渲染成 Kubernetes 资源。" >}}

要上手，还是和以前一样简单：

```
# Create a namespace for kubeflow deployment
NAMESPACE=kubeflow
kubectl create namespace ${NAMESPACE}
VERSION=v0.1.3

# Initialize a ksonnet app. Set the namespace for its default environment.
APP_NAME=my-kubeflow
ks init ${APP_NAME}
cd ${APP_NAME}
ks env set default --namespace ${NAMESPACE}

# Install Kubeflow components
ks registry add kubeflow github.com/kubeflow/kubeflow/tree/${VERSION}/kubeflow
ks pkg install kubeflow/core@${VERSION}
ks pkg install kubeflow/tf-serving@${VERSION}
ks pkg install kubeflow/tf-job@${VERSION}

# Create templates for core components
ks generate kubeflow-core kubeflow-core

# Deploy Kubeflow
ks apply default -c kubeflow-core
```

就这样！JupyterHub 已经部署好，我们现在就可以用 Jupyter 开始开发模型。一旦有了构建模型的 Python 代码，我们就可以构建一个 docker 镜像，并通过 TFJob operator 训练模型，执行的命令类似下面这样：

```
ks generate tf-job my-tf-job --name=my-tf-job --image=gcr.io/my/image:latest
ks apply default -c my-tf-job
```

接着我们就能这样部署模型：

```
ks generate tf-serving ${MODEL_COMPONENT} --name=${MODEL_NAME}
ks param set ${MODEL_COMPONENT} modelPath ${MODEL_PATH}
ks apply ${ENV} -c ${MODEL_COMPONENT}
```

只需要几条命令，数据科学家和软件工程师现在就能搭出哪怕相当复杂的 ML 方案，并专注于他们最擅长的事：回答对业务至关重要的问题。

> 💡 **译注**：上面第二个代码块在**上游原文里就有格式问题**——作者把「We could then deploy the model by doing」这段说明文字误写进了代码围栏内部，导致第一个块的结尾断开。译文按语义把它拆成两个完整的代码块，命令内容一字未改。另外值得注意的是 `ks`（ksonnet）这条路径：它用「原型 + 参数覆盖」的方式生成 YAML，本质上是一种早期的包管理思路。ksonnet 项目在 2019 年归档，Kubeflow 随后转向 Kustomize——这也解释了为什么今天在网上找 Kubeflow 教程时，凡是 `ks init` 开头的都是这个时期（0.1–0.3）的产物。

# 社区贡献

如果没有社区每个人的巨大帮助，我们不可能走到今天。我们想特别强调的具体贡献包括：

- [Argo](https://github.com/kubeflow/kubeflow/tree/v0.7.0/kubeflow/argo) —— 管理 ML 工作流
- [Caffe2 Operator](https://github.com/kubeflow/caffe2-operator) —— 运行 Caffe2 job
- [Horovod & OpenMPI](https://github.com/kubeflow/kubeflow/tree/master/components/openmpi-controller) —— 提升 TensorFlow 的分布式训练性能
- [Identity Aware Proxy](https://github.com/kubeflow/kubeflow/blob/master/docs/gke/iap_request.py) —— 让你的服务用身份（identity）来保障安全，而不是靠 VPN 和防火墙
- [Katib](https://github.com/kubeflow/katib) —— 超参数调优
- [Kubernetes volume controller](https://github.com/kubeflow/experimental-kvc) —— 使用 Kubernetes 集群中的 volume 与 volume source 提供基础的 volume 与数据管理
- [Kubebench](https://github.com/kubeflow/kubebench) —— 对硬件与 ML 栈做基准测试
- [Pachyderm](https://github.com/kubeflow/kubeflow/tree/v0.7.0/kubeflow/pachyderm) —— 管理复杂的数据流水线
- [PyTorch operator](https://github.com/kubeflow/pytorch-operator) —— 运行 PyTorch job
- [Seldon Core](https://github.com/kubeflow/kubeflow/tree/v0.7.0/kubeflow/seldon) —— 运行复杂的模型部署与非 TensorFlow 的 serving

社区在帮助所有这些项目（以及更多项目）开花结果上出了多少力，怎么强调都不为过。参与贡献的公司仅举几例：Alibaba Cloud、Ant Financial、Caicloud、Canonical、Cisco、Datawire、Dell、GitHub、Google、Heptio、Huawei、Intel、Microsoft、Momenta、One Convergence、Pachyderm、Project Jupyter、Red Hat、Seldon、Uber 和 Weaveworks。

# 进一步了解

如果你想试试 Kubeflow，我们有好几种选择：

1. 你可以使用托管在 [Katacoda](https://www.katacoda.com/kubeflow) 上的示例演练。
2. 你可以按照 [examples 仓库](https://github.com/kubeflow/examples)里的现有模型跟着做一份引导式教程。这些包括 [GitHub Issue Summarization](https://github.com/kubeflow/examples/tree/master/github_issue_summarization)、[MNIST](https://github.com/kubeflow/examples/tree/master/mnist) 和 [Reinforcement Learning with Agents](https://github.com/kubeflow/examples/tree/v0.5.1/agents)。
3. 你可以自己起一个集群，试自己的模型。任何符合 Kubernetes 规范的集群都能支持 Kubeflow，包括来自这些贡献者的集群：[Caicloud](https://www.prnewswire.com/news-releases/caicloud-releases-its-kubernetes-based-cluster-as-a-service-product-claas-20-and-the-first-tensorflow-as-a-service-taas-11-while-closing-6m-series-a-funding-300418071.html)、[Canonical](https://jujucharms.com/canonical-kubernetes/)、[Google](https://cloud.google.com/kubernetes-engine/docs/how-to/creating-a-container-cluster)、[Heptio](https://heptio.com/products/kubernetes-subscription/)、[Mesosphere](https://github.com/mesosphere/dcos-kubernetes-quickstart)、[Microsoft](https://learn.microsoft.com/en-us/azure/aks/kubernetes-walkthrough)、[IBM](https://cloud.ibm.com/docs/containers?topic=containers-cs_cluster_tutorial#cs_cluster_tutorial)、[Red Hat/Openshift](https://docs.openshift.com/container-platform/3.3/install_config/install/quick_install.html#install-config-install-quick-install) 和 [Weaveworks](https://www.weave.works/product/cloud/)。

KubeCon + CloudNativeCon EU 2018 上还有若干场覆盖 Kubeflow 的演讲。演讲链接在这里；相关视频会在接下来几天发布。

- 5 月 2 日（周三）：

  - [Kubeflow Intro - Michał Jastrzębski & Ala Raddaoui, Intel](http://sched.co/Drmt)
- 5 月 3 日（周四）：

  - [Kubeflow Deep Dive - Jeremy Lewi, Google](http://sched.co/Drnd)
  - [Write Once, Train & Predict Everywhere: Portable ML Stacks with Kubeflow - Jeremy Lewi, Google & Stephan Fabel, Canonical](http://sched.co/Dquu)
  - [Compliant Data Management and Machine Learning on Kubernetes - Daniel Whitenack, Pachyderm](http://sched.co/DqvC)
  - [Bringing Your Data Pipeline into The Machine Learning Era - Chris Gaun & Jörg Schad, Mesosphere](https://kccnceu18.sched.com/event/E46y/bringing-your-data-pipeline-into-the-machine-learning-era-chris-gaun-jorg-schad-mesosphere-intermediate-skill-level)
- 5 月 4 日（周五）：

  - [Keynote: Kubeflow ML on Kubernetes - David Aronchick & Vishnu Kannan, Google](http://sched.co/Duoq)
  - [Conquering a Kubeflow Kubernetes Cluster with ksonnet, Ark, and Sonobuoy - Kris Nova, Heptio & David Aronchick, Google](http://sched.co/Dqv6)
  - [Serving ML Models at Scale with Seldon and Kubeflow - Clive Cox, Seldon.io](http://sched.co/Dqvw)

# 下一步是什么？

我们的下一个重要版本将是 0.2，当年夏天发布。在这一版里，我们预计会落地以下新特性：

- 通过 bootstrap container 简化安装
- 改进加速器（accelerator）集成
- 支持更多 ML 框架，例如 Spark ML、XGBoost、sklearn
- 自动伸缩的 TF Serving
- 程序化数据变换，例如 tf.transform

但最重要的特性，是我们还没听说的那一个。请告诉我们！以下是一些让你发声的渠道：

- [Kubeflow Slack 频道](https://join.slack.com/t/kubeflow/shared_invite/enQtMjgyMzMxNDgyMTQ5LWUwMTIxNmZlZTk2NGU0MmFiNDE4YWJiMzFiOGNkZGZjZmRlNTExNmUwMmQ2NzMwYzk5YzQxOWQyODBlZGY2OTg)
- [Kubeflow-discuss](https://groups.google.com/forum/#!forum/kubeflow-discuss) 邮件列表
- [Kubeflow twitter](http://twitter.com/kubeflow) 账号
- 我们的[每周社区会议](https://github.com/kubeflow/community)
- 请下载并运行 [kubeflow](https://github.com/kubeflow/kubeflow/pull/330/files)，然后提 bug！

---

## 总结

1. **0.1 的意义是「可安装」，不是「功能完整」**。六个组件里，TFJob controller 与 TF Serving 是自研，Argo、Seldon、Ambassador、JupyterHub 都是集成既有项目——这正是 Kubeflow 的定位：不重造 ML 工具，只负责把它们接到 Kubernetes 上。
2. **ksonnet 是这一代的安装方式，也是这一代的债**。用 `ks generate` + `ks param set` 生成 YAML 的思路在当时很先进（相当于模板 + 覆盖），但 `ks` 生态未能延续，Kubeflow 后来改用 Kustomize。看到 `ks init` 开头的教程，基本可以判断写于 0.1–0.3 时代。
3. **组件清单本身就是路线图**。JupyterHub 对应交互开发，TFJob 对应训练，TF Serving / Seldon 对应推理，Argo / Pachyderm 对应流水线，Katib 对应调参，Kubebench 对应评测——这个分工在 0.1 就已定型，后续版本主要是把每个组件拆成独立可维护的 operator。
4. **明确的短板在文中被承认**：安装依赖 ksonnet、加速器（GPU）集成不完善、只支持 TensorFlow 系框架。0.2 的五项计划恰好逐条对应这些短板，其中「支持 Spark ML / XGBoost / sklearn」是走向框架中立的第一步。
5. **社区姿态值得注意**。原文最后一句是「最重要的特性是我们还没听说的那个」，并列出 Slack、邮件列表、weekly meeting、直接提 PR 四条渠道。对一个五个月长到 3100 star 的项目，这种公开征集是对早期采用者的明确邀请——Kubeflow 早期的组件多样性（Caffe2、PyTorch、Pachyderm 都是外部贡献）也印证了这条路径有效。
