# Kubeflow 简介：为 Kubernetes 打造的可组合、可移植、可扩展的机器学习栈

> 原文标题：Introducing Kubeflow - A Composable, Portable, Scalable ML Stack Built for Kubernetes
> 原文链接：https://kubernetes.io/blog/2017/12/introducing-kubeflow-composable/
> 发布日期：2017-12-21
> 原文作者：Jeremy Lewi（Google）、David Aronchick（Google）

---

## 核心要点

- Kubeflow 是一个新的开源 GitHub 仓库，目标是把机器学习栈在 Kubernetes 上变得「好用、快速、可扩展」，首批内容只有三块：JupyterHub、TensorFlow CRD（TFJob）、TF Serving 容器。
- 它依赖 **ksonnet** 做包管理与多环境抽象：同一个组件可以用 `ks apply minikube` 与 `ks apply gke` 部署到两套集群，靠环境隔离参数而不是复制 YAML。
- 参数可以按环境分别设置（`ks param set --env=gke cnn num_gpus 1`），因此 minikube 上的配置不会被 GKE 的调优污染。
- CPU / GPU、单机 / 多节点、训练 / 推理都被收敛成「改一个参数」的事，这是它宣称「可移植」的实际含义。
- 2017 年底已参与协作的团队包括 CaiCloud、Red Hat/OpenShift、Canonical、Weaveworks、Container Solutions、CoreOS，并提供 Katacoda 在线实验环境。
- 边界：它不是一个训练框架，也不替代 Kubernetes；它只是把已有的 ML 组件打包成能在任意 Kubernetes 上复现的栈。

## 导读

把机器学习跑在生产上，难的不是训练代码，而是训练代码外面那一圈东西：notebook 环境、分布式作业的进程编排、GPU 调度、模型服务。这些组件往往来自不同厂商，还得手工调 YAML，一旦从笔记本搬到云上集群，几乎等于重写一遍。Kubeflow 的出发点是承认 Kubernetes 已经解决了「调度与可靠性」这层，于是把 ML 栈里剩下的部分打成一个可安装的包，用 ksonnet 的环境概念把「同一套栈、不同集群、不同参数」变成一等公民。读完这篇你会知道 2017 年 Kubeflow 最初的形态——只有三块组件——以及它为什么选择 ksonnet 而不是 Helm 作为当时的载体。

---

## Kubernetes 与机器学习

Kubernetes 迅速成为「在任何地方部署复杂工作负载」的混合方案。它起步时只服务无状态服务，但客户已经开始把复杂工作负载迁上来，利用 Kubernetes 提供的丰富 API、可靠性与性能。其中增长最快的用例之一，就是把 Kubernetes 作为机器学习的首选部署平台。

构建任何生产可用的机器学习系统都涉及众多组件，而且往往是厂商方案与手写方案的混合。哪怕只是中等复杂度的配置，把这些服务连接起来并管理好，也会在采用机器学习时引入巨大的复杂度壁垒。基础设施工程师常常要花大量时间手工调整部署、手写方案，才能测到第一个模型。

更糟的是，这些部署与它们所在的集群绑得太死，导致整套栈不可迁移——也就是说，想把一个模型从笔记本搬到高可扩展的云上集群，不做大规模重构基本不可能。这些差异累加起来就是白费的努力，而且每次迁移都制造了引入 bug 的机会。

## Kubeflow 登场

为解决这些问题，我们宣布创建 Kubeflow 项目：一个新的开源 GitHub 仓库，致力于让在 Kubernetes 上使用 ML 栈变得简单、快速且可扩展。这个仓库包含：

- JupyterHub，用于创建与管理交互式 Jupyter notebook
- 一个 TensorFlow [Custom Resource](https://kubernetes.io/docs/concepts/api-extension/custom-resources/)（CRD），可以配置为使用 CPU 或 GPU，并通过一个设置调整到集群的规模
- 一个 TF Serving 容器

因为这个方案依赖 Kubernetes，所以它能在 Kubernetes 能跑的任何地方运行。起一个集群就能开工。

这三块东西在一次部署里是怎么组合起来的：

![Kubeflow 最初的三块组件：JupyterHub 负责交互式开发，TFJob（TensorFlow CRD）用声明式 YAML 描述 trainers / PS / GPU 数量，TF Serving 把导出的模型挂成在线推理服务。](/images/posts/kubernetes/184-introducing-kubeflow-composable/01-kubeflow-stack.svg)

## 使用 Kubeflow

假设你手上有两个不同的 Kubernetes 集群：一个本地 [minikube](https://github.com/kubernetes/minikube) 集群，和一个[带 GPU 的 GKE 集群](https://docs.google.com/forms/d/1JNnoUe1_3xZvAogAi16DwH6AjF2eu08ggED24OGO7Xc/viewform?edit_requested=true)；并且你已经定义了两个 [kubectl context](https://kubernetes.io/docs/tasks/access-application-cluster/configure-access-multiple-clusters/#define-clusters-users-and-contexts)，分别叫 minikube 和 gke。

首先初始化我们的 [ksonnet](https://github.com/ksonnet) 应用，并安装 Kubeflow 包。（要用 ksonnet，得先在操作系统上装好它——安装说明在[这里](https://github.com/ksonnet/ksonnet)）

```
     ks init my-kubeflow
     cd my-kubeflow
     ks registry add kubeflow \
     github.com/google/kubeflow/tree/master/kubeflow
     ks pkg install kubeflow/core
     ks pkg install kubeflow/tf-serving
     ks pkg install kubeflow/tf-job
     ks generate core kubeflow-core --name=kubeflow-core
```

现在我们可以定义与这两个集群对应的[环境](https://ksonnet.io/docs/concepts#environment)。

```
     kubectl config use-context minikube
     ks env add minikube

     kubectl config use-context gke
     ks env add gke
```

到这儿就完事了。接下来把环境创建到集群上。先在 minikube 上：

```
     ks apply minikube -c kubeflow-core
```

再在我们的多节点 GKE 集群上创建，用于更快的训练：

```
     ks apply gke -c kubeflow-core
```

通过在何处都能轻松部署同一套完整的 ML 栈，这些环境之间的漂移与重写被压到了最低。

要访问任一部署，执行下面的命令：

```
     kubectl port-forward tf-hub-0 8100:8000
```

然后打开 http://127.0.0.1:8100 就能访问 JupyterHub。要切换 kubectl 使用的环境，用下面任一命令：

```
     # To access minikube
     kubectl config use-context minikube

     # To access GKE
     kubectl config use-context gke
```

执行 apply 时，你在 Kubernetes 上启动的是：

- JupyterHub，用于在 Kubernetes 上启动与管理 Jupyter notebook
- 一个 [TF CRD](https://github.com/tensorflow/k8s)

假设你想提交一个训练作业。Kubeflow 提供了 ksonnet 的[原型](https://ksonnet.io/docs/concepts#prototype)，让定义[组件](https://ksonnet.io/docs/concepts#component)变得简单。`tf-job` 原型方便你为自己的代码创建作业，但这个示例里我们用 `tf-cnn` 原型，它跑的是 [TensorFlow 的 CNN benchmark](https://github.com/tensorflow/benchmarks/tree/master/scripts/tf_cnn_benchmarks)。

要提交训练作业，先从原型生成一个新作业：

```
     ks generate tf-cnn cnn --name=cnn
```

默认情况下 `tf-cnn` 原型只用 1 个 worker、不用 GPU，对 minikube 集群来说正好，所以可以直接提交：

```
     ks apply minikube -c cnn
```

在 GKE 上，我们希望调整原型以利用多节点和 GPU。先列出所有可用参数：

```
     # To see a list of parameters
     ks prototype list tf-job
```

然后调整参数，用上 GPU 和多节点：

```
     ks param set --env=gke cnn num_gpus 1
     ks param set --env=gke cnn num_workers 1

     ks apply gke -c cnn
```

注意这些参数只在部署到 GKE 时生效，你在 minikube 上的参数没有被改动。

训练完成后，把[模型导出](https://www.tensorflow.org/serving/serving_basic)到一个用于服务的位置。

Kubeflow 也包含一个 serving 包。

要部署训练好的模型来提供服务，执行：

```
     ks generate tf-serving inception --name=inception \
     ---namespace=default --model_path=gs://$bucket_name/$model_loc
     ks apply gke -c inception
```

这体现了 Kubeflow 的另一项能力：可以把输入按你的部署情况传进去。这条命令在 GKE 集群上创建了一个 tf-serving 服务，并让它对你的应用可用。

关于部署与监控 TensorFlow 训练作业和模型的更多信息，请参考[用户指南](https://github.com/google/kubeflow/blob/master/user_guide.md)。

## Kubeflow 与 ksonnet

有一个选择我们要特意说明，就是采用 ksonnet 项目。我们认为与多环境（dev、test、prod）打交道会成为大多数 Kubeflow 用户的常态。通过把环境变成一等概念，ksonnet 让 Kubeflow 用户能轻松地在不同环境之间搬动工作负载。

尤其是现在 [Helm 正在把 ksonnet 集成](https://blog.heptio.com/ksonnet-intro-43f6183a97a6)进下一版平台，我们觉得这对我们来说正是完美的选择。更多关于 ksonnet 的信息见其[文档](https://ksonnet.io/)。

也要感谢 [Heptio](https://heptio.com/) 团队，他们加速交付了对 Kubeflow 使用 ksonnet 至关重要的功能。

> 💡 **译注**：为什么 2017 年的 Kubeflow 选 ksonnet 而不是 Helm？因为当时 Helm 的 release 模型是「一个 chart 对应一次安装」，参数靠 `--set` 在命令行临时覆盖，无法持久化地按环境保存差异；而 ksonnet 把「环境」做进了模型里——同一个组件在 `minikube` 与 `gke` 两个 environment 下各有一份参数集，`ks apply <env>` 就是「用这份参数应用」。对 ML 栈这种「本地调试用小配置、云上训练用大配置」的场景，这个抽象比 release 更贴合。代价是引入了额外的心智负担与工具依赖，这也是后来 Kubeflow 转向 kustomize 的原因。

## 接下来

我们正处在构建社区力量的过程中，非常希望得到你的帮助！我们已经在和许多团队协作——[CaiCloud](https://caicloud.io/article_detail/5a3b58fce928ca1c69e1aa70)、[Red Hat 与 OpenShift](https://blog.openshift.com/machine-learning-openshift-kubernetes/)、[Canonical](https://tutorials.ubuntu.com/tutorial/get-started-kubeflow)、[Weaveworks](https://www.weave.works/blog/kubeflow-and-weave-cloud)、[Container Solutions](http://container-solutions.com/tensorflow-on-kubernetes-kubeflow/) 等等。例如 [CoreOS](https://coreos.com/) 已经看到了 Kubeflow 的前景：

> "The Kubeflow project was a needed advancement to make it significantly easier to set up and productionize machine learning workloads on Kubernetes, and we anticipate that it will greatly expand the opportunity for even more enterprises to embrace the platform. We look forward to working with the project members in providing tight integration of Kubeflow with Tectonic, the enterprise Kubernetes platform." -- Reza Shafii, VP of product, CoreOS

如果你想直接在浏览器里试用 Kubeflow，我们和 [Katacoda](https://www.katacoda.com/) 合作做了一件很省事的事。可以在[这里](https://www.katacoda.com/kubeflow)试试！

而且我们才刚开始！非常希望你来帮忙。怎么帮？这样：

- 请加入 [slack channel](https://join.slack.com/t/kubeflow/shared_invite/enQtMjgyMzMxNDgyMTQ5LWUwMTIxNmZlZTk2NGU0MmFiNDE4YWJiMzFiOGNkZGZjZmRlNTExNmUwMmQ2NzMwYzk5YzQxOWQyODBlZGY2OTg)
- 请加入 [kubeflow-discuss](https://groups.google.com/forum/#!forum/kubeflow-discuss) 邮件列表
- 请关注 [Kubeflow 的 twitter](http://twitter.com/kubeflow) 账号
- 请下载并运行 Kubeflow，然后提交 bug！

感谢你一直以来的支持，我们无比期待。

说明：

- 本文于 2023 年 6 月修订，更新了训练模型的 bucket 位置。

---

## 总结

- **Kubeflow 的定位是「打包」不是「发明」。** 它没造新的训练框架，而是把 JupyterHub、TFJob CRD、TF Serving 这三块拼成一个可安装单元，让「同一套栈在任何 Kubernetes 上可复现」成为产品承诺。
- **可移植的抓手是环境抽象。** 两台集群的差异被收敛成同一组组件的两份参数集，代码与 manifest 不复制——这是 ksonnet 在 2017 年被选中的核心原因。
- **初始形态非常小。** 三块组件、一个 registry、几个 package，与今天包含 pipelines、katib、serving、training operator 的 Kubeflow 完全不是一个量级；读这篇时要把它当起点，而不是全貌。
- **容易踩的坑：把 `ks param set --env=gke` 当成全局设置。** 参数是按环境存的，忘记 `--env` 或切错 context，都会出现「参数改了但部署没变」。
- **一句话概括**：Kubeflow 把「ML 栈的部署」从手工调 YAML 变成了一条声明式的、可在开发机与 GPU 集群之间迁移的命令。
