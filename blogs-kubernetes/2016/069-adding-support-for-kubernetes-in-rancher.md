# 在 Rancher 中加入 Kubernetes 支持

> 原文标题：Adding Support for Kubernetes in Rancher
> 原文链接：https://kubernetes.io/blog/2016/04/adding-support-for-kubernetes-in-rancher/
> 发布日期：2016-04-08
> 原文作者：Darren Shepherd（Rancher Labs）

---

## 核心要点

- Rancher v1.0 起可以在新建环境时选择 Kubernetes 作为编排框架，整个集群拉起是自动化的，5–10 分钟可用。
- 这次集成没有改动 Kubernetes 代码库：Rancher 通过插件与扩展点把自己做成了一套 Kubernetes 发行版（distribution）。
- Rancher 的软件定义网络、存储管理、负载均衡、DNS 与基础设施管理被直接插进 Kubernetes，复用同一套底层能力。
- 应用目录（catalog）从「只支持 Docker Compose 模板」扩展到支持用 Kubernetes services、replication controllers、Pod 来部署应用。
- 用户把 catalog 接到自己的 git 仓库，即可一键部署并自动升级多节点企业应用，升级还能被中心化地推送给所有用户。
- 官方明确定位：Kubernetes 将成为一等（first-class）支持，原生 Docker 部署继续保留。

## 导读

这是一篇厂商投稿，回答的是「Rancher 为什么要、以及怎么在自家平台里支持 Kubernetes」。作者的立场很清楚：企业内部需要一个集中的容器管理面，让用户能方便地拿到容器、同时让 IT 保留可见性与控制权——而在这个管理面里只支持一种编排方式是行不通的。真正的技术看点在第二节：Rancher 之所以能在不动 Kubernetes 代码的前提下把网络、存储、负载均衡、DNS 全部接进去，是因为 Kubernetes 本身的设计留出了足够的扩展点，这让「做发行版」比「做 fork」成本低得多。读完你能理解 2016 年多编排器管理平台的典型集成路径，也能看清应用目录这类「模板经济」的商业意义。

---

过去一年里，我们看到越来越多的公司希望在软件开发和 IT 组织中利用容器。要做到这一点，各组织一直在思考如何建立一个集中的容器管理能力：既让用户能简单地拿到容器，又把可见性与控制权集中在 IT 部门手里。2014 年我们启动了开源的 Rancher 项目，通过构建一个面向容器的管理平台来回应这个需求。

最近我们发布了 Rancher v1.0。在这个最新版本里，[Rancher](http://www.rancher.com/)——一个用于管理容器的开源软件平台——在创建环境时已支持把 Kubernetes 作为容器编排框架。现在，用 Rancher 启动一个 Kubernetes 环境是全自动的，5–10 分钟就能交付一个可用集群。

我们做 Rancher 的初衷，是为组织提供一个完整的容器管理平台。作为其中的一部分，我们一直支持用 Docker API 和 Docker Compose 以原生方式部署 Docker 环境。自项目诞生以来，Kubernetes 在运维成熟度上的表现一直让我们印象深刻；借这次发布，我们让用户可以在同一个管理平台内部署多种容器编排与调度框架。

下图示意 Rancher 管理面与 Kubernetes 的接入关系：

{{< figure src="/images/posts/kubernetes/069-adding-support-for-kubernetes-in-rancher/01-fanout.svg" caption="Rancher 用一个统一管理面同时承载 Kubernetes 编排、原生 Docker 部署与基于 git 的应用目录，Kubernetes 侧复用 Rancher 已有的网络、存储、DNS 等基础设施服务。" >}}

加入 Kubernetes，让用户得以用上增长最快的生产级容器部署与管理平台之一。今后我们会在 Rancher 中提供一等的 Kubernetes 支持，同时继续支持原生 Docker 部署。

**把 Kubernetes 带进 Rancher**

我们的平台本来就已经可以扩展以支持多种打包格式，所以我们对拥抱 Kubernetes 持乐观态度。事实证明我们是对的——作为开发者，与 Kubernetes 项目合作是一次非常棒的体验。这个项目的设计让整件事变得极其简单，我们得以利用插件和扩展点构建出一个 Kubernetes 发行版，并复用了我们的基础设施与应用服务。举例来说，我们能够把 Rancher 的软件定义网络、存储管理、负载均衡、DNS 和基础设施管理功能直接插进 Kubernetes，甚至不需要改动代码库。

更好的是，我们还在 Kubernetes 核心功能之上加了一系列服务。例如，我们在 Kubernetes 之上实现了广受欢迎的[应用目录](https://github.com/rancher/community-catalog/tree/master/kubernetes-templates)。过去我们用 Docker Compose 定义应用模板，而从这个版本开始，我们也支持用 Kubernetes 的 services、replication controllers 和 Pod 来部署应用。借助 catalog，用户连上自己的 git 仓库，就能自动化一个以 Kubernetes services 形式部署的应用的发布与升级。用户随后只需点一下按钮，就能配置并部署一个复杂的多节点企业应用。升级同样是全自动的，并被中心化地推送给用户。

**回馈社区**

和 Kubernetes 一样，Rancher 是一个开源软件项目，任何人可自由使用，并无任何限制地交给社区。你可以在 [GitHub](http://www.github.com/rancher/rancher) 上找到 Rancher 的全部源代码、后续版本计划和 issue。我们非常高兴能加入 Kubernetes 社区，并期待与其他所有贡献者一起工作。Rancher 中 Kubernetes 新支持的演示[见此](http://rancher.com/kubernetes/)。

> 💡 **译注**：为什么「不改 Kubernetes 代码库就能插进网络和存储」这件事值得单独强调？因为 Kubernetes 把「集群该用什么网络、什么存储」这类决定交给了外部：CNI 负责 Pod 网络、FlexVolume/后来的 CSI 负责存储卷、Cloud Provider 接口负责负载均衡，kubelet 与 apiserver 只负责调用这些接口。所以 Rancher 的做法不是给 Kubernetes 打补丁，而是实现这些接口再把自己的实现装进去——同一份上游二进制，配不同的插件，就是一个「发行版」。这条设计后来被所有托管 Kubernetes 服务沿用，也是理解「发行版 vs fork」成本差异的起点。

## 总结

- 这次发布的核心是「编排器可选」：同一个管理面里同时提供 Kubernetes 与原生 Docker/Compose，用户按环境选，不必二选一。
- 5–10 分钟拉起可用集群是自动化带来的直接收益；在 2016 年，手工搭一套可用的 Kubernetes 通常要按天计。
- 「零代码改动做发行版」依赖的是 Kubernetes 的插件化设计（网络、存储、负载均衡、DNS 都走接口），这条路径比维护 fork 长期成本低得多。
- 应用目录的扩展方向值得注意：模板从 Docker Compose 迁到 Kubernetes services/RC/Pod，意味着交付物的单位从「一组容器」变成了「一组 API 对象」。
- 作为厂商投稿，文中没有给出性能对比或第三方验证；判断其价值应看集成方式本身（插件复用之下的发行版），而不是「最快的平台之一」这类措辞。
