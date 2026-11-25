# Kubernetes 作为云原生 PaaS 的基石

> 原文标题：Kubernetes as Foundation for Cloud Native PaaS
> 原文链接：https://kubernetes.io/blog/2015/11/kubernetes-as-foundation-for-cloud-native-paas/
> 发布日期：2015-11-03
> 原文作者：Martin Buhr（Google 业务产品经理）

---

## 核心要点

- 2015 年底，Deis、Red Hat OpenShift、华为、Gondor 等多家 PaaS 把 Kubernetes 放在编排层当底座，而不是把它当竞争对手。
- Deis 在做过一轮社区主导的编排器选型后选择 Kubernetes，理由是它凝结了 Google 内部十年的大规模容器运行经验。
- 华为把 Kubernetes 作为公有云 CaaS 的核心运行时，将原本「数万模块 + 数百台 VM」的电信软件重写成微服务架构。
- Gondor 迁移的两个理由很直接：把下层交给 Kubernetes 换来应用层的专注，以及可移植到 on-prem、私有云和多家基础设施商。
- 这些平台被吸引的共同点是同一组东西：成熟速度快、核心抽象（pod / service / label）经得起推敲、贡献者社区足够厚。

## 导读

这篇文章回答的是 2015 年一个很现实的问题：做 PaaS 的人，应该自己写一套编排调度，还是直接把 Kubernetes 当地基？答案是后者，而且不是一家在这么做——文章用四个真实平台（Deis、OpenShift、华为 CaaS、Gondor）的迁移动机拼出了一张「为什么选它」的证词表。读完之后你能拿到三类信息：各家平台把 Kubernetes 放在架构的哪一层、迁移时看中了哪些具体抽象（pod、service、label、声明式生命周期），以及它们各自在这一层之上又叠了什么（负载均衡、镜像构建、多集群管理、日志监控）。文末那句关于「解耦老模块本来会很痛苦」的描述，是这个时期最真实的迁移经验。

---

随着 Kubernetes 作为构建和扩展容器化应用的关键工具持续升温，我们很欣慰地看到越来越多的平台即服务（PaaS）产品把它当作基础。PaaS 开发者被 Kubernetes 吸引，原因有三：它成熟得极快、核心架构概念足够扎实、贡献者社区足够强壮。[Kubernetes 生态](https://kubernetes.io/blog/2015/07/the-growing-kubernetes-ecosystem)还在不断扩张，这些 PaaS 项目是很棒的补充。

![](https://1.bp.blogspot.com/-xX93tnoIlGo/Vjj2fSc_CDI/AAAAAAAAAi0/lvTkT9jyFog/s1600/k8%2Bipaas%2B1.png)

> 「[Deis](http://deis.io/) 是领先的 Docker PaaS，下载量超过一百万，Mozilla、The RealReal、ShopKeep 和 Coinbase 等公司都在用。Deis 为软件团队提供一个开箱即用的容器生产运行平台，功能包括构建与存储 Docker 镜像、生产级负载均衡、精简的开发者界面，以及一套运维就绪的日志与监控基础设施，背后是 7×24×365 的世界级支持。在对替代编排器做过一轮社区主导的评估之后，结论很清楚：Kubernetes 代表着 Google 内部十年大规模运行容器的经验。Deis 项目很自豪地把底座切换到 Kubernetes，也很高兴加入这个活跃的社区。」——Gabriel Monroy，[Engine Yard](https://www.engineyard.com/) 公司 CTO

![](https://1.bp.blogspot.com/-1XZFGRHGb34/Vjj2wUtA6pI/AAAAAAAAAi8/SD-qRhVIiIs/s1600/k8%2Bipaas%2B2.png)

Red Hat 的 [OpenShift](http://www.openshift.org/) 帮助组织加速应用交付，让开发与 IT 运维团队更敏捷、响应更快、更高效。OpenShift Enterprise 3 是第一个获得完整支持、企业就绪、Web 规模的容器应用平台，它原生集成了 Docker 容器运行时与打包格式、Kubernetes 容器编排与管理引擎，底座是 Red Hat Enterprise Linux 7——从操作系统到应用运行时全部由 Red Hat 提供支持。

> 「Kubernetes 为 OpenShift 用户提供了强大的应用编排模型，借助 pod 和 service 这类概念，可以部署那些天然横跨多个容器的（微）服务，以及需要把多个服务串起来的应用拓扑。pod 可以选择性挂载存储，这意味着你既能在 OpenShift 里跑有状态服务，也能跑无状态服务。Kubernetes 还提供了强大的声明式管理模型来管理应用容器的生命周期。客户随后可以用 Kubernetes 内置的调度器在多台主机上部署和管理容器。作为 Docker 和 Kubernetes 两个开源项目的领先贡献者，Red Hat 不只是采用这些技术，更在上游社区里积极地构建它们。」——Joe Fernandes，Red Hat OpenShift 产品管理总监

![](https://2.bp.blogspot.com/-t3L1CANyhUs/Vjj28Zpf9WI/AAAAAAAAAjE/Ef-PLLmHGvU/s1600/k8%2Bipaas%2B3.png)

> 💡 **译注**：这里出现了 PaaS 和 CaaS 两个词，容易混。PaaS 卖的是「你只管推代码，构建、路由、日志、监控我全包」；CaaS（Container as a Service）只卖到「容器编排」这一层，往上留给你自己接。华为说自己提供的是「基于 Kubernetes 的 CaaS」，意思是它把 Kubernetes 当作核心运行时，再在周围补上用户管理、Portal、多集群管理这些 PaaS 能力——这也正是本文后面那句「围绕 Kubernetes 构建其他 PaaS 组件」的含义。

华为是全球领先的 ICT 技术解决方案提供商，将在公有云上为使用 Docker 应用的客户提供构建于 Kubernetes 之上的容器即服务（CaaS）。华为的 CaaS 服务会管理跨数据中心的多套集群，并为客户部署、监控和扩展容器，同时保证高可用与高资源利用率。举例来说，华为目前面向电信客户的一款软件产品，包含数万个模块、在虚拟机里跑着数百个实例。通过迁移到由 Kubernetes 驱动的容器化 PaaS 平台，华为正在把这款产品转成基于微服务的云原生架构。通过解耦模块，他们得到了一个高性能、可扩展的方案，能在系统里跑起数百甚至数千个容器。解耦已有的重型模块本来可能是一件很痛苦的事。但借助 Kubernetes 引入的几个关键概念——pod、service、label 和 proxy——华为相当轻松地完成了软件重构。

华为已经把 Kubernetes 作为容器化应用与服务的核心运行时引擎，并围绕它构建其他 PaaS 组件或能力，例如用户访问管理、组合 API、Portal 和多集群管理。此外，作为向新平台迁移的一部分，他们还在高级调度算法、多租户支持和增强的容器网络通信等方面改进自己的 PaaS 方案，以满足客户需求。

> 「华为选择 Kubernetes 作为我们产品的基础，是因为我们喜欢 service、pod 和 label 这些用来建模分布式应用的抽象概念。我们基于这些概念开发了一套应用模型，用来给已有的复杂应用建模，效果很好，能把遗留应用搬上云。此外，华为希望我们的 PaaS 平台支持很多场景，而 Kubernetes 灵活的架构和插件能力对平台架构至关重要。」——Ying Xiong，华为 PaaS 首席架构师

![](https://2.bp.blogspot.com/-Ys0Zn4IQzn0/Vjj3JIE0BVI/AAAAAAAAAjM/ktwltzVa1GE/s1600/k8%2Bipaas%2B4.png)

[Gondor](https://gondor.io/) 是一个专注于应用全生命周期托管的 PaaS，覆盖从开发、测试、预发到生产。它支持 Python、Go 和 Node.js 应用，也支持 Postgres、Redis、Elasticsearch 等技术。Gondor 团队最近重新架构了 Gondor 以纳入 Kubernetes，并在一篇[博客文章](https://gondor.io/blog/2015/07/21/rebuilding-gondor-kubernetes/)里讨论了这件事。

> 「我们转向 Kubernetes 有两个主要原因：第一，Kubernetes 以真正可扩展的方式把下层的事情处理好，让我们能专注于在应用层做出好产品。第二，Kubernetes 的可移植性让我们能把 PaaS 产品扩展到 on-prem、私有云以及众多不同的基础设施提供商。」——Brian Rosner，Eldarion 首席架构师（Gondor 背后的推动者）

这几家平台的落地方式其实是同一个分层：Kubernetes 只占中间那层编排与调度，镜像构建、路由、日志监控、多集群管理这些 PaaS 该有的能力仍然由平台自己往上叠。

{{< figure src="/images/posts/kubernetes/039-kubernetes-as-foundation-for-cloud-native-paas/01-layers.svg" caption="Kubernetes 在 PaaS 中的位置：它是运行时与编排底座，不是产品本身；各家平台在其上补齐用户管理、Portal、多集群管理等差异化能力。" >}}

## 总结

- 这篇文章是 2015 年的一份「采用者名单」：Deis、OpenShift、华为 CaaS、Gondor，各自从不同起点（Docker PaaS、企业 Linux 平台、电信软件、托管平台）走到同一个编排层选择。
- 它们的理由高度一致：pod / service / label 这组抽象既能描述无状态服务，也能描述有状态服务，还足以给遗留系统重新建模。
- 分层是共同的落地方式——Kubernetes 当运行时，镜像构建、路由、日志监控、多集群管理、用户管理继续由 PaaS 自己做，而不是指望 Kubernetes 全包。
- 可移植性是被低估的卖点：Gondor 明确把它列为两大迁移理由之一，因为它决定了 PaaS 能不能卖到 on-prem 和私有云。
- 容易踩的坑在文末那句轻描淡写的话里：解耦重型模块本来就是苦活，Kubernetes 只是让重构「有抓手」，并不会替你做领域拆分。
