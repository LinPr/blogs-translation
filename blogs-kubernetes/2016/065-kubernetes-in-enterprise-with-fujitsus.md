# 富士通 Cloud Load Control：企业环境中的 Kubernetes

> 原文标题：Kubernetes in the Enterprise with Fujitsu’s Cloud Load Control
> 原文链接：https://kubernetes.io/blog/2016/03/kubernetes-in-enterprise-with-fujitsus/
> 发布日期：2016-03-11
> 原文作者：Florian Walker（FUJITSU）

---

## 核心要点

- 富士通的 CLC 本质上是针对**本地部署（on-premise）**场景的 Kubernetes 发行版，重点不是新功能，而是安装、运维与支持。
- 选 Kubernetes 的理由是「功能集、资源需求、复杂度」三者的平衡，而不是功能最多。
- 企业客户的三条硬要求：本地部署（可混合云）、作为更大 IT 基础设施一部分的高效运维、全球范围的企业级支持。
- 落地手段是把 Kubernetes 集群变成 OpenStack 的一等公民：在 Horizon 里建集群和建虚拟机一样简单，并附赠 Kubernetes Dashboard。
- 长期方向是去掉虚拟化层、在富士通服务器上跑裸金属 Kubernetes，从而降低总成本并提升性能；同时上游贡献 OpenStack 通用 provider 与 Docker 化部署（目标是 1.3 Beta）。

## 导读

这是一篇厂商视角的落地说明，但它难得地把「为什么选 Kubernetes」与「选完之后还缺什么」分开讲清楚了：Kubernetes 解决了编排，却没解决企业里最难的两件事——在自有基础设施上把生产级集群装出来，以及让只关心整体平台的运维团队能管好它。文章给出的答案是把集群塞进 OpenStack 的既有界面与治理流程里，让平台运维不需要学第二套系统。读完你能分辨「应用导向的运维」和「平台导向的运维」这两类需求，也能理解为什么当年裸金属 Kubernetes 会被视为降本手段。

---

今年早些时候，富士通公开发布了基于 Kubernetes 的产品 Fujitsu ServerView [Cloud Load Control](http://www.fujitsu.com/software/clc/)（CLC）。有些人可能会感到意外，因为富士通的名声未必与软件开发相关，而更多与硬件制造和 IT 服务相关。作为 Linux 基金会的长期成员、Open Container Initiative 与 Cloud Native Computing Foundation 的创始成员，富士通不只做软件，也坚定投入开源软件，并向包括 Kubernetes 在内的多个项目贡献代码。但我们相信 Kubernetes 不仅因为它是一个开源项目，更因为我们选择它作为产品的核心——在大规模运行分布式应用这件事上，它提供了功能集、资源需求与复杂度之间最好的平衡。

今天，我们想带你做一次简短巡览，讲讲这个产品的背景、我们为什么认为 Kubernetes 适合你的客户，以及 Cloud Load Control 在其之上额外提供了什么价值。

**很久很久以前……**

2014 年年中，我们审视了企业在数字化进程中面临的挑战——传统企业发现自己所在市场的核心正被越来越多来自 IT 行业的竞争者侵入。富士通的客户中很大一部分正是这类传统企业，于是我们思考如何帮助他们，并归纳出三条基本原则：

- 让应用与基础设施解耦 —— 把注意力放在客户价值所在之处：应用。
- 拆解应用 —— 用更小、松耦合的部件构建应用，并让这些部件能按业务需要重新组合；同时通过低成本试验鼓励创新。
- 一切自动化 —— 用高度自动化对抗前两点带来的复杂度上升。

我们发现 Linux 容器本身就覆盖了第一点、并触及第二点。但当时对「创建分布式应用并自动托管运行」的支持还很少。我们发现 Kubernetes 正是缺失的那一块。

**没有免费的午餐**

Kubernetes 管理容器化工作负载的总体思路很有说服力，但当我们用客户的眼光审视它时，意识到这并不是免费的午餐。许多客户是中型企业，其核心业务往往受严格的数据保护法规约束。我们识别出的前三大需求是：

- 本地部署（并可选混合场景）
- 作为（大得多的）IT 基础设施一部分的高效运维
- 企业级支持，且可能需要覆盖全球

我们正是带着这些需求打造了 Cloud Load Control。它基本上是一个面向本地部署的 Kubernetes 发行版，主要关注容器基础设施的运维层面。我们承诺与社区协作，把所有相关改动和扩展都向上游贡献给 Kubernetes 项目。

**本地部署**

正如 Kubernetes 核心开发者 Tim Hockin 在[演讲](https://speakerdeck.com/thockin)中常说的，Kubernetes 是「一个分两部分的故事」，搭起一个 Kubernetes 集群并不是容易的那部分，而且由于基础设施千差万别，往往颇具挑战。这一点在生产可用的 Kubernetes 部署上尤其成立。在公有云领域，客户可以选择 Google Container Engine（GKE）这类服务来完成这件事。而在本地，客户的选择少得多，常常只能自己考虑部署方案。

Cloud Load Control 解决的正是这些问题。它让客户能在自己的基础设施上可靠、快速地供应生产级 Kubernetes 集群，好处是：

- 经过验证的安装流程，降低搭建集群时出问题的风险
- 供应时间缩短到分钟级
- 流程可重复，这对大型多租户环境尤其重要

Cloud Load Control 在多个平台上提供这些能力：最初的几个版本从部分 OpenStack 发行版开始，之后按客户需求逐步增加平台。我们尤其期待长期能去掉虚拟化层，在富士通服务器上支持裸金属运行 Kubernetes。少一层复杂度，运行系统的总成本会降低，而省掉 hypervisor 也会带来性能提升。

下图示意 CLC 在企业基础设施栈中的位置——它不替换 OpenStack，而是把 Kubernetes 集群作为 OpenStack 的一类资源来供给和管理：

{{< figure src="/images/posts/kubernetes/065-kubernetes-in-enterprise-with-fujitsus/01-layers.svg" caption="CLC 不改动租户看到的应用形态，而是把「供应一个生产级 Kubernetes 集群」下沉成 OpenStack 的一类资源；最下面一层是长期优化目标——去掉虚拟化层直接跑裸金属。" >}}

目前我们正在向上游贡献一个通用 provider，用于在 OpenStack 上安装 Kubernetes。作为推进多平台支持的下一步，Kubernetes 的 Docker 化部署看起来至关重要。我们计划参与这个特性的开发，确保它在 Kubernetes 1.3 中进入 Beta。

**高效运维**

降低运维成本是任何提供 IT 基础设施的组织的目标。这可以通过提升运维效率、帮助运维人员完成工作来实现。考虑到大规模容器基础设施，我们发现区分两类运维很重要：

- 平台导向（platform-oriented），与整体基础设施相关，通常涉及多个系统，其中之一可能是 Kubernetes。
- 应用导向（application-oriented），更聚焦于部署在 Kubernetes 上的单个或少量应用。

Kubernetes 在应用导向这部分已经做得很好。Cloud Load Control 的诞生，是为了帮助平台导向的运维人员把 Kubernetes 作为整体基础设施的一部分高效管理，并让他们能轻松执行与自己相关的 Kubernetes 任务。

Cloud Load Control 的第一个版本提供一个集成在 OpenStack Horizon 仪表盘中的用户界面，让平台运维人员可以创建和管理他们的 Kubernetes 集群。

集群被当作 OpenStack 的一等公民。创建集群和创建一台虚拟机一样简单。运维人员不需要学习新的系统或供应方式，而自助服务的方式让大型组织能迅速把 Kubernetes 基础设施提供给自己的租户。

直观的 UI 对简化运维至关重要。这也是我们大量参与 [Kubernetes Dashboard](https://github.com/kubernetes/dashboard) 项目并在 Cloud Load Control 中随附它的原因。尤其对那些不能把 Kubernetes CLI 背得滚瓜烂熟的运维人员——他们还得照看别的系统——一个出色的 UI 非常适合完成典型的运维任务，比如检查系统健康状况或部署新应用。

监控必不可少。借助 dashboard，可以在集群层面获得洞察。为确保 OpenStack 运维人员对平台有深入理解，我们很快会加入与 [Monasca](https://wiki.openstack.org/wiki/Monasca)（OpenStack 的 monitoring-as-a-service 项目）的集成，这样 Kubernetes 的指标就能与 OpenStack 的指标在同一个访问入口下一起分析。

> 💡 **译注**：这里区分「平台导向」与「应用导向」两类运维，是为了解释产品定位——Kubernetes 原生的 kubectl / Dashboard 面向的是应用开发者，而承担集群安装、升级、容量与多租户隔离的是另一批人。Cloud Load Control 选择把集群做成 Horizon 里的资源，本质上是让后者不必切换工具，因为对他们来说 Kubernetes 只是众多被管系统之一。

**质量与企业级支持**

作为一家日本公司，质量与以客户为中心是我们交付的每一款产品和服务中优先级最高的两件事。这正是 Cloud Load Control 实际价值的来源：它提供一个经过密集测试与加固的特定版本开源软件，以确保在特定平台集合上的稳定运行。

我们承认容器技术和 Kubernetes 对许多企业而言是全新领域，因此专家协助是搭建并运行生产级容器基础设施的关键。Cloud Load Control 附带一项基于富士通成熟支持体系的支持服务，这使得在同一产品下，也能为在欧洲、日本等不同地区运行 Kubernetes 的客户提供支持。

**结论**

2014 年似乎已是光年之外，我们相信选择 Kubernetes 是正确的决定。它从底层开始就是为支持创建基于容器的分布式应用而设计的，也最好地支撑了这一用例。

借助 Cloud Load Control，我们很高兴能让企业在生产环境中运行 Kubernetes，并帮助他们的运维人员高效使用它，从而让 DevOps 团队可以在其上构建出色的应用。

## 总结

- 这篇文章的核心论点不是「Kubernetes 功能强」，而是「企业采用 Kubernetes 的瓶颈在部署与运维」，因此发行版的价值集中在安装流程、可重复性和支持体系上。
- 把集群建模成 OpenStack 的一等公民是个聪明的产品决策：既复用了既有权限、配额与自助服务流程，也让平台运维无需学习第二套供应方法。
- 文中提到的能力有明确的时间边界——Monasca 集成、OpenStack 通用 provider、Docker 化部署在写作时都还是规划或进行中，引用时应以当前版本的实际支持情况为准。
- 裸金属路线揭示了一个长期权衡：去掉 hypervisor 能降成本、提性能，但也意味着放弃一层隔离与调度便利，是否值得取决于业务对隔离强度的要求。
