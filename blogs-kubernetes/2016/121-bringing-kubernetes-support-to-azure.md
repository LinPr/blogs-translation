# 把 Kubernetes 支持带进 Azure Container Service

> 原文标题：Bringing Kubernetes Support to Azure Container Service
> 原文链接：https://kubernetes.io/blog/2016/11/bringing-kubernetes-support-to-azure/
> 发布日期：2016-11-07
> 原文作者：Brendan Burns（Microsoft）

---

## 核心要点

- Azure Container Service（ACS）正式把 Kubernetes 列为受支持的编排器之一，可以在 Azure Portal 里点几下、或在新版 Python 版 Azure CLI 里执行一条命令就建出集群，并与其余 Azure 资源打通。
- 该能力当时处于 public preview 状态，先收集社区反馈，之后再推进到 general availability。
- 同时开源了 ACS Engine：一个 Go 写的模板处理器，把配置片段动态拼成最终的部署模板，让用户按需组合、社区共同维护。
- ACS Engine 的模板将成为通过 ACS API 部署的集群的基础，因此社区的改进有了一条进入 ACS 的天然路径。
- 作者还写了 Visual Studio Code 的 Kubernetes 扩展，支持把正在编辑的 JSON/YAML 部署到集群、把已有对象导入编辑器，以及在运行中的容器与源码之间做同步以便调试。

## 导读

这篇是 Brendan Burns 在 2016 年 KubeCon Seattle 期间发布的公告兼说明文，回答的问题是：Kubernetes 在 Azure 上到底走到了哪一步，以及微软打算怎么和社区一起维护「在 Azure 上跑容器」这件事的知识？结论有两层——一是 Kubernetes 成为 ACS 的一等编排器，创建路径收敛到「点几下」或「一条命令」；二是微软把内部积累的模板开源成 ACS Engine，用模板拼装来解决各家自维护分支彼此漂移、无法协作的老问题。读完后你能理解当时托管 Kubernetes 的产品形态，也能看清「模板可组合」这个设计背后的协作动机。

---

在我家乡西雅图，有一千多人来参加 [KubeCon](http://events.linuxfoundation.org/events/kubecon)；而在我帮助启动 Kubernetes 项目近三年之后，看到一小群人和一个激进的想法在庞大且不断壮大的社区三年努力下变成今天这样，既惊叹又让人心生谦卑。2014 年 7 月，也就是 Kubernetes 公开可用之后不到一个月，微软就宣布了对 Azure 的初步支持。[Kubernetes 1.4](https://kubernetes.io/blog/2016/09/kubernetes-1-4-making-it-easy-to-run-on-kuberentes-anywhere/) 的发布带来了对原生 Microsoft 网络、[负载均衡器](https://github.com/kubernetes/kubernetes/pull/28821)和[磁盘集成](https://github.com/kubernetes/kubernetes/pull/29836)的支持。

今天，微软[宣布](https://azure.microsoft.com/en-us/blog/azure-container-service-the-cloud-s-most-open-option-for-containers/)了 Azure 上 Kubernetes 的下一步：在 Azure Container Service（ACS）中引入 Kubernetes 作为受支持的编排器。能加入 ACS 团队并参与构建这个新增部分，对我来说非常令人兴奋。把 Kubernetes 集成进 ACS 意味着，只需在 Azure Portal 里点几下，或者在新版基于 Python 的 Azure 命令行工具里执行一条命令，你就能创建出一个功能完整、并与你其余 Azure 资源集成好的 Kubernetes 集群。

Kubernetes 今天已在 Azure Container Service 中提供 public preview。社区参与一直是 Kubernetes 体验中很重要的一部分。在接下来的几个月里，我希望你能加入我们，在把它推进到 general availability 的过程中提供你对这套体验的反馈。

本着社区精神，我们也很高兴宣布一个新的开源项目：[ACS Engine](https://github.com/azure/acs-engine)。ACS Engine 的目标是提供一个开放的、社区驱动的场所，用来开发和分享在 Azure 上编排容器的最佳实践。我们对在 Azure 上运行容器的全部知识都沉淀在了那个仓库里，我们期待随着与社区一起向前推进，不断改进和扩展它。往后，ACS Engine 里的模板将成为通过 ACS API 部署的集群的基础，因此社区驱动的改进、特性等等都有了一条进入 Azure Container Service 的天然路径。我们很兴奋地邀请你加入我们，一起改进 ACS。在 ACS Engine 出现之前，有特殊需求而 ACS API 又不支持的客户，只能各自维护自己那份模板变体。这些差异起初很小，但随着主模板不断改进、用户也在迭代自己的模板，它们会越来越大。这些差异与漂移实实在在地损害了用户协作的能力，因为每个人的模板都不一样。没有分享与协作，就很难形成一个社区——每个用户都被困在自己的变体里。

> 💡 **译注**：为什么「模板漂移」会直接杀死社区协作？因为部署模板本质上是可执行的配置代码，一旦每个用户手里都有一份喂不回去的分支，社区里就不存在「共同维护的那一份」——问题修复只落在某人的私有副本上，别人既不知道也用不上。把模板拆成可由模板处理器组合的片段，等于把「合并冲突」从用户手里收回上游：你只需维护自己关心的那几个片段，其余跟着主干走。

为了解决这个问题，ACS Engine 的核心是一个用 Go 写的模板处理器，它让你把不同的配置片段动态组合起来，形成一个最终模板，用来构建你的集群。这样一来，每个用户都能混搭这些片段，构建出符合自己需要的容器集群。同时，每个片段都可以由社区协作构建与维护。我们已经在一些客户身上 beta 测试了这种做法，到目前为止收到的反馈非常正面。

{{< figure src="/images/posts/kubernetes/121-bringing-kubernetes-support-to-azure/01-flow-engine.svg" caption="ACS Engine 把「一份巨大的模板」拆成配置片段，由 Go 写的模板处理器按用户选择拼成最终模板，而这份最终模板又是 ACS API 部署集群的输入。" >}}

除了帮助你在 Azure 上运行容器的服务之外，我认为改善「开发容器化应用并把它部署到 Kubernetes」的体验也极其重要。为此，我最近做了不少工作，为非常出色的开源编辑器 [Visual Studio Code](https://code.visualstudio.com/) 构建了一个 Kubernetes 扩展。这个扩展让你可以快速把正在编辑的 JSON 或 YAML 文件部署到 Kubernetes 集群上。此外，它还能把已有的 Kubernetes 对象导入 Code 里方便编辑。最后，它能在你运行中的容器与正在开发的源代码之间建立同步，方便你调试在生产环境里遇到的问题。

但说真的，一个演示胜过千言万语，所以请看这段[视频](https://www.youtube.com/watch?v=nhY9XdzNbbY)：

当然，和 Kubernetes 里的其他一切一样，它也是以开源形式发布的，我期待与社区一起继续推进它。再次感谢，期待今天在 OpenShift Gathering、以及明天和周三在 KubeCon 的 Microsoft Azure 展台上见到大家。欢迎来到西雅图！

- [下载](http://get.k8s.io/) Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 关注 Twitter [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- 这条公告的实质是把 Kubernetes 从「Azure 上能自己装」变成「ACS 里能一键建」，托管形态的门槛差异比功能差异更影响采用。
- ACS Engine 想解决的是模板漂移：每个客户 fork 一份自己的模板，社区就无从积累；把模板拆成可组合片段并作为 API 部署的底座，改进才有回流路径。
- 这类「模板处理器」的思路后来被各家的 cluster API、IaC 工具反复验证：配置必须可组合，否则协作不可能发生。
- 该版本仍处 public preview，生产采用需要评估升级路径与支持边界，不能按 GA 的稳定性预期来用。
- 编辑器扩展那一节值得单独看：部署、导入、源码与容器同步这三件事，构成了 2016 年「Kubernetes 开发内循环」的雏形。
