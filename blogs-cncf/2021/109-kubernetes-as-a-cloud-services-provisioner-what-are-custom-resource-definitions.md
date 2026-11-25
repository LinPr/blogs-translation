# Kubernetes 作为云服务供给器：Custom Resource Definition 是什么？

> 原文标题：Kubernetes as a cloud services provisioner: what are custom resource definitions?
> 原文链接：https://www.cncf.io/blog/2021/02/23/kubernetes-as-a-cloud-services-provisioner-what-are-custom-resource-definitions/
> 发布日期：2021-02-23
> 原文作者：Brad Campbell

---

## 核心要点

- CRD（Custom Resource Definition）是 Kubernetes 的扩展机制：它让 API Server 能接受默认安装里不存在的资源类型，因此可以把「云资源」也建模成 Kubernetes 对象。
- CRD 并不冷门——Calico、Kubeflow、OperatorHub 上的几乎每个 Operator 都由多个 CRD 组成；Kubernetes 自身的许多核心功能也正在用自定义资源实现。
- 借助 Crossplane 的 AWS CRD，任何能往集群里部署应用的人都能直接在集群内声明式创建云资源，写法与 Pod、Deployment 一样（YAML 或 `kubectl` 命令式都行）。
- CRD 只是扩展的「类型定义」，本身不干活；必须额外安装并配置对应的控制器软件，云资源才会真正被创建——这不在任何标准集群发行版里。
- Crossplane 的 AWS CRD 同时提供 alpha 与 beta 两个版本，功能覆盖不同；示例用到 SNS Topic，只能走 alpha，所以作者显式选了 alpha。

## 导读

这篇文章是「用 Kubernetes 供给云资源」系列的第一篇，只解决一个前置问题：CRD 到底是什么，为什么它能让 Kubernetes 去管云服务。作者先引官方定义说明 CRD 是 API 扩展机制，再用 Calico、Kubeflow、OperatorHub 说明它其实无处不在，最后落到 Crossplane 上——用一段 `minikube start` 和一次 alpha/beta 版本选择，把「把云资源当成 Pod 来 apply」这件事讲清楚。读完后你能理解声明式 API + 控制器调谐这个组合为什么能延伸到云平台，以及为什么这类扩展必须额外装软件。注意这是系列的第一半，真正部署应用的步骤在下一篇。

---

**在分两篇讨论「用 Kubernetes 作为云服务供给器」的文章里，这是第一篇。Brad Campbell 在此回答一个问题：Custom Resource Definition 是什么？**

在一个「云」和「把一切东西的生命周期都自动化」被很多 IT 从业者放在心上的世界里，聊 Terraform、CloudFormation（现在也开始经常带上 AWS CDK 和 Pulumi）是很常见的事。但随着 Kubernetes 被越来越多地采用，它出现在「容器该跑在哪」之外话题里的能力也在增长。

事实上，这次讨论的主题正是我们开头说的那件事：把基于云的对象与服务的生命周期自动化。而这次讨论与这个领域里大多数讨论的不同之处在于，它聚焦于**如何通过 Kubernetes 来做这件事**。为了把「我们怎么做到」以及「为什么在某些场景下这么做是合理的」这些点连起来，我们先讨论几个在整个过程中很重要的概念。

## **Custom Resource Definition**

那么 Custom Resource Definition（简称 CRD）到底是什么？来自 Kubernetes 的[文档](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/#custom-resources)：

> *自定义资源（custom resource）是对 Kubernetes API 的扩展，它不一定在默认的 Kubernetes 安装中可用。它代表了某一次特定 Kubernetes 安装的定制化。不过，许多 Kubernetes 核心功能现在都是用自定义资源构建的，这让 Kubernetes 更加模块化。*

从这个定义可以看出，CRD 是 Kubernetes 为可扩展性提供的一种机制。

{{< figure src="/images/posts/cncf/109-kubernetes-as-a-cloud-services-provisioner-what-are-custom-resource-definitions/01-crd-flow.svg"
    caption="CRD 本身只是类型定义：API Server 负责持久化自定义资源对象，真正调用云 API 创建资源的是 watch 该对象的控制器。" >}}

## **Custom Resource Definition 的实现者**

CRD 看起来可能像某种很少在真实世界用到的花哨特性。但实际上 CRD 到处都是。如果你听过 [Calico](https://github.com/projectcalico/calico)，那你就听过一个使用 CRD 的项目。其他流行项目比如 [kubeflow](https://www.kubeflow.org/) 也在用。[OperatorHub](https://operatorhub.io/) 是一个实现 [Operator 模式](https://kubernetes.io/docs/concepts/extend-kubernetes/operator/)的应用与组件开放市场，其中每一个通常都由多个 CRD 组成。

回到开头的主题，本文要用一家叫 Crossplane 的公司提供的 CRD。Crossplane 有一套很棒的 CRD，让任何能把应用部署到集群里的开发者或集群运维人员，都能直接从集群内供给云资源。用 Crossplane 的 CRD，云资源像 Pod 或 Deployment 一样通过 YAML 文件声明式管理；你也可以在 CLI 上用 `kubectl` 以命令式方式创建资源。

> 💡 **译注**：为什么「一个 YAML 就能创建云资源」这件事成立？关键在于 Kubernetes 的 API 是「期望状态 + 调谐」模型：API Server 只负责把对象持久化，真正干活的是 watch 这个对象的控制器。CRD 提供的是**类型**（schema 与 API 路径），控制器才是**行为**（把 `spec` 翻译成 `CreateTopic` 之类的云 API 调用，并把结果写回 `status`）。两者必须成对出现——只装 CRD 不装控制器，你会得到一个永远 Pending、什么都没有发生的对象。

## **用 Crossplane for AWS 从零搭一个自包含的应用**

### **有集群了吗？**

如果你打算跟着做，你需要一个集群。本文我用的是 [Minikube](https://minikube.sigs.k8s.io/docs/) 创建的、跑在 MacBook Pro 上的集群（不过你完全可以用任何方式创建集群）。那么，先把集群开起来。

```
➜  ~ minikube start
😄  minikube v1.14.2 on Darwin 10.15.7
✨  Using the docker driver based on existing profile
👍  Starting control plane node minikube in cluster minikube
🔄  Restarting existing docker container for "minikube" ...
🐳  Preparing Kubernetes v1.19.2 on Docker 19.03.8 ...
🔎  Verifying Kubernetes components...
🌟  Enabled addons: default-storageclass, storage-provisioner
🏄  Done! kubectl is now configured to use "minikube" by default
```

### **额外的部分**

根据前面的讨论我们知道，CRD 是对 Kubernetes 核心的扩展。这些扩展由额外的软件驱动，而那些软件需要安装到你的集群里。我不打算在这里讲 [Crossplane 的 AWS CRD](https://doc.crds.dev/github.com/crossplane/provider-aws) 的安装过程，因为我有一个脚本，会在部署应用时把相关组件一起装上；但值得说明的是：这些扩展不会随标准集群发行版一起提供，而且无论什么场景，通常都需要额外的软件安装与配置才能让一切跑起来。在这个例子里，我们是从一个全新安装的 Minikube 本地集群开始的。

Crossplane 的 AWS CRD 以 alpha 和 beta 两个版本发布。beta 更稳定，但本文用的是 alpha，因为它实现了我们应用要用到的那种资源类型（SNS Topic）。如果你决定在自己的项目里用 Crossplane 的 AWS CRD，请查一下[资源页面](https://doc.crds.dev/github.com/crossplane/provider-aws)，弄清你需要用哪个版本的安装器，以确保你要的资源类型已被实现。

## **接下来？**

本文我们看了 CRD 以及它为什么有用。[接下来我们看 Crossplane 为供给 AWS 资源提供的能力，并以此为铺垫，在下一篇深入我们的应用以及如何把它部署到集群里](https://www.cloudreach.com/en/?post_type=technical-blog&p=2786&preview=true)。

## 探索 Kubernetes 如何帮助你的业务现代化

**我们的 Kubernetes Launchpad 是一个高影响力的解决方案，通过快速部署 DevOps 平台并在你选定的云平台上重新托管应用（[AWS](https://campaigns.cloudreach.com/aws-launchpad/)、[GCP](https://campaigns.cloudreach.com/gcp-launchpad/) 或 [Azure](https://campaigns.cloudreach.com/azure-launchpad/)），帮助企业团队快速体验云原生应用开发的好处。**

---

## 总结

- CRD 的价值是「把外部世界的资源纳入 Kubernetes 的声明式模型」，而不是「让 Kubernetes 变成 Terraform 的替代品」；它复用现有的 RBAC、审计、GitOps 与 watch 机制，这是它相对独立 IaC 工具的主要优势。
- 必须区分两层：CRD（API 类型）与 controller（行为）。只有 CRD 时对象可以创建成功但永远不动，这也是排查「apply 成功但资源没出现」时的第一检查点。
- 版本选择是真实存在的坑：Crossplane AWS provider 的 alpha 与 beta 覆盖的资源类型不同，用错版本会得到「资源类型不存在」而不是「调用失败」，报错位置离根因很远。
- 适用边界：作者自己也没回避——Crossplane 位于集群内，而 Terraform 一类工具更适合管理集群本身以及集群之外的账号、网络等资产；两者通常是配合关系而不是替代关系。
- 这篇是系列第一篇，只讲概念与前置条件；真正把 SNS Topic 建出来的步骤在下一篇，不要指望照本文能跑通完整 demo。
