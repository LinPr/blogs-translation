# ElasticBox 推出 ElasticKube，帮助企业在内部管理 Kubernetes

> 原文标题：ElasticBox introduces ElasticKube to help manage Kubernetes within the enterprise
> 原文链接：https://kubernetes.io/blog/2016/03/elasticbox-introduces-elastickube-to/
> 发布日期：2016-03-11
> 原文作者：Brannan Matherson（ElasticBox）

---

## 核心要点

- ElasticBox 开源了新项目 ElasticKube，定位是「原生于 Kubernetes 的容器管理体验」，用 Web 控制台补齐集群之上的团队协作、生命周期管理与报表能力。
- 它明确不负责建集群、不负责构建镜像：集群由 GKE 安装与管理、容器用你现有的工具构建，ElasticKube 只接管「运行、部署、管理」这一层。
- 之所以选 Kubernetes 1.2，关键是 Deployment API 正式 GA，让生产环境的无缝滚动更新成为可能；同时可以支持 ConfigMap 与 Horizontal Pod Autoscaler 这类新资源类型。
- 核心价值有两条：一是「谁做了什么」的可视化与权限划分（借助 namespace 做授权分区），二是把可复用模板（例如存放在 GitHub 上的 Helm 模板）做成自助式模板目录。
- 技术栈的取舍是「让每一层都保持可替换」：控制台只消费 Kubernetes 已有的抽象，不把用户锁死在某朵云或某种构建方式上。

## 导读

这是一篇供应商嘉宾文章，回答的是「企业里容器管理到底缺什么」这个问题。ElasticBox 的答案是：缺的不是编排器，而是编排器之上的协作界面与治理界面——谁能部署、部署了什么、能不能复用。于是他们做了 ElasticKube，一个跑在 Kubernetes 1.2 之上的 Web 控制台。文章讲清了它的职责边界（不建集群、不建镜像）、它依赖的 1.2 新能力（Deployment GA、ConfigMap、HPA），以及它对「namespace 即授权边界」的用法。读完之后你能判断这套东西适不适合自己的场景，也能看清 2016 年那批「Kubernetes 之上做管理平面」产品的共同思路。

---

***编者按：**今天的嘉宾文章来自 ElasticBox 的 Brannan Matherson，介绍一个旨在把企业环境中的容器部署与管理标准化的新开源项目，重点说明容器化应用在认证与用户管理方面的优势。*

很高兴分享 ElasticBox 在开源社区方面的一些工作——容器技术演进极快，我们希望能有所贡献。团队正在启动一个名为 [ElasticKube](http://elastickube.com/) 的新项目，用来解决企业内部那些棘手容器管理场景的问题。这个项目提供的是一种**原生于 Kubernetes 的容器管理体验**：它基于 Kubernetes 1.2 最新版本，借助自动化能力为容器化应用供给集群。

我与不少大中小企业聊过，云产品能力的过剩常常令人困惑，也让评估过程变得非常困难。那么为什么选 Kubernetes？在几家大型公有云玩家——Amazon Web Services、Microsoft Azure 和 Google Cloud Platform——之中，Kubernetes 在定义容器管理这个领域上有望扮演创新的领导者角色。Kubernetes 平台既不限制也不规定容器的某种技术路线，而是鼓励社区在容器市场尚未定型的阶段一起解决问题。凭借在支持开源项目上的良好记录，Kubernetes 平台让我和我的团队能够积极参与到 IT 与开发者世界的这一根本性转变中。

我们选择 Kubernetes，不只是为了它的核心基础设施服务，也是为了它的灵活性——它能把这套集群管理能力用在任何云环境上：GCP、AWS、Azure、vSphere 和 Rackspace。Kubernetes 还有一个巨大好处：用户可以在众多主流技术（Docker、Vagrant（以及 VirtualBox）、CoreOS、Mesos 等）上本地运行容器集群。这种选择空间让我们团队以及社区里的许多人能够去考虑那些适用于广泛企业场景的方案。就 ElasticKube 而言，我们对 Kubernetes 1.2 很满意——它包含正式发布的 Deployment API，这让我们可以对生产环境运行的容器化应用做无缝滚动更新。此外，我们还能够支持 ConfigMap 和 Horizontal Pod Autoscaler 这类新的资源类型。

从根本上看，ElasticKube 提供的是一个 Web 控制台，作为 Kubernetes 的补充，服务于管理集群的用户。初次使用就能获得团队协作、生命周期管理和报表能力，从而让组织以可预期的方式高效管理资源。用户会看到一个 ElasticKube 门户，它利用了基础设施抽象，让用户能够运行一个已经构建好的容器。在集群已经部署好的前提下，ElasticKube 最大的价值在于：提供「谁做了什么」的可见性，并在一个跑着多个容器的集群上定义访问权限。其次，通过把集群切分成 namespace，授权管理变得更有效。最后，通过让用户在一个现代化门户里构建一组可复用模板，ElasticKube 提供了一个交付自助式模板目录的载体——这些模板可以存放在 GitHub 上（比如使用 Helm 模板），并能被轻松部署。

ElasticKube 帮助组织加速开发者、应用运维团队以及传统 IT 运维团队的采用，并与他们共享同一个目标：提升开发者生产力、提高容器管理效率、推动微服务作为现代应用交付方法论的使用。在你的环境中使用 ElasticKube 时，用户需要确保以下技术被正确配置，才能保证一切正常运行：

- 配置 Google Container Engine（GKE）用于集群安装与管理
- 使用 Kubernetes 为容器供给基础设施与集群
- 用你现有的、顺手的工具实际构建容器
- 用 ElasticKube 运行、部署和管理容器与服务

[](http://cl.ly/0i3M2L3Q030z/Image%202016-03-11%20at%209.49.12%20AM.png)

上手 Kubernetes 与 ElasticKube

（这是一段 3 分钟的操作演示视频，涵盖以下主题）

1. 把 ElasticKube 部署到一个 Kubernetes 集群
2. 配置
3. 管理员：完成初始设置并邀请一个用户
4. 部署一个实例

听听别人怎么说

> "Kubernetes 为我们提供了企业跨复杂网络环境管理容器所需的成熟度，以及对应用生命周期恰到好处的可见性。此外，社区的投入与参与度非常出色，我们期待成为下一波现代云计算与应用管理浪潮的重要贡献者。"
>
> *~Alberto Arias Maestro，ElasticBox 联合创始人兼首席技术官*

> 💡 **译注**：文中反复出现「基础设施抽象」，指的是 Kubernetes 用 Pod、Deployment、Service 这类声明式对象把底层机器、网络、调度细节挡在了用户之外。正因为这层抽象存在，ElasticKube 才可能只写一个控制台就适配 GCP、AWS、Azure、vSphere 等不同底座——它操作的是对象，而不是某朵云的 API。

## 总结

- ElasticKube 补的是 Kubernetes 之上的治理层，不是编排层：它不建集群、不构建镜像，只做「运行、部署、管理」以及权限、协作和模板复用。
- 这套分层之所以成立，靠的是 Kubernetes 的声明式抽象——控制台操作的是 Deployment、Namespace、ConfigMap 这些对象，因此天然跨 GCP、AWS、Azure、vSphere 通用。
- 选 1.2 做基线的实际理由是 Deployment API 正式 GA：没有它，生产环境的无缝滚动更新只能自己做，而这恰恰是企业用户最不愿自己写的一块。
- 把 namespace 直接当作授权边界是低成本做法，但边界粒度粗糙——它不区分 namespace 内的读写，也不处理跨 namespace 的服务依赖。
- 模板目录（如 GitHub 上的 Helm 模板）是当年很有前瞻性的设计，但要留意：模板化部署会隐藏参数，排查问题时仍需回到集群里看实际对象。
