# Kubernetes 持久化存储对比：本地盘 vs. 企业级存储 vs. Kubernetes 原生存储

> 原文标题：Persistent storage for Kubernetes compared: local disk vs. enterprise storage vs. Kubernetes-native storage
> 原文链接：https://www.cncf.io/blog/2023/11/17/persistent-storage-for-kubernetes-compared-local-disk-vs-enterprise-storage-vs-kubernetes-native-storage/
> 发布日期：2023-11-17

---

## 核心要点

- **本地盘的优势只在 I/O 路径短**：性能最好，但节点故障即数据不可用，且无法跨节点共享，只适合容器化初期的小规模试点或低优先级应用。
- **企业级存储靠 CSI 接入，但「代际不匹配」**：集中式（SAN/NAS）受控制器与机架部署限制，高并发下控制器就是瓶颈；分布式存储扩展性好，但市场上大量产品只是开源方案的简单换壳。
- **Kubernetes 原生存储面向容器设计**：可提供容器粒度的数据服务与自动供给，在弹性与扩展性上普遍优于传统企业级存储；开源可选 Rook（基于 Ceph）、Longhorn，商业可选 Portworx、IOMesh。
- **选型要按 9 个维度逐项打分**：架构简洁性、性能、资源共享、扩展性、HA 特性、安全、运维易用性、Kubernetes 原生支持度、成本——在作者的对比表里，原生存储在资源共享、扩展性、Kubernetes 原生支持度 3 项上拿到最高分，安全与成本则不如集中式存储。
- **本地盘在 9 项里有 6 项得分为最低档**（资源共享、扩展性、HA、安全、运维易用性、成本），只有性能与架构简洁性两项占优，这也解释了它为何难以进入大规模生产。

## 导读

Kubernetes 上跑数据库和中间件已经是常态，但「用什么存数据」这个问题始终没有统一答案。这篇文章把三条路线摆在一起比较：直接挂服务器本地盘、把已有企业级存储通过 CSI 接进来、以及为容器重新设计的 Kubernetes 原生存储。作者逐条分析三者在可用性、扩展性、资源利用率与运维负担上的取舍，最后用一张九维对比表收口，结论是原生存储在云原生环境里优势更明显。文章来自 IOMesh（一家 Kubernetes 原生存储厂商）的成员投稿，因此对原生存储的偏向需要读者自行折价看待，但它对本地盘与集中式存储短板的描述是行业共识，仍然值得作为选型清单使用。

---

在云计算时代，Kubernetes 已经成为容器编排的首选平台。随着越来越多的企业在 Kubernetes 上运行数据库和中间件，对与 Kubernetes 兼容的持久化存储方案的需求也在上升。

哪些存储产品适合 Kubernetes？企业能否沿用已有的本地盘和 NAS 之类的存储产品？这些存储在 Kubernetes 上表现如何？本文考察三种主流方案——本地盘、企业级存储、Kubernetes 原生存储——并比较它们为容器化应用提供存储服务的能力。

三条路线的分岔点不在「怎么把卷挂进容器」，而在「卷背后是谁在保证数据可用」：

{{< figure src="/images/posts/cncf/605-persistent-storage-for-kubernetes-compared-local-disk-vs-enterprise-storage-vs-kubernetes-native-storage/01-csi-path.svg"
    caption="三种方案共用同一条 CSI 接入路径：Pod → PVC/PV → kubelet 与 CSI 插件 → 存储系统。真正的差异在最后一跳背后的故障域与扩展方式。" >}}

## 本地盘

用户可以直接把服务器上的本地盘当作 Kubernetes 存储使用。磁盘与应用之间的 I/O 路径很短，因此本地盘的存储性能很高。RAID 也能在单盘故障时防止数据丢失。

然而，本地盘在可用性、扩展性和资源利用率上存在关键缺陷。

- **无法提供节点级可用性：** 如果物理节点故障，与之相关的应用无法在其他节点上恢复。虽然业务系统可以在数据面提高可用性，但这也会让整个系统变得更复杂。
- **无法满足 Kubernetes 的敏捷业务需求：** 本地盘的存储容量受磁盘大小限制。要扩容，用户必须加盘并手工修改 Pod 配置，过程繁琐且耗时。要进一步提升单节点内磁盘的可用性，用户还需要部署 RAID。这使得在有限的时间和预算内为大量应用部署足够的存储变得困难。
- **运维负担重、资源利用率低：** 本地盘的部署与故障恢复都需要密集的人力投入。此外，存储资源无法跨节点共享，很难被充分利用。

总体而言，在 Kubernetes 上使用本地盘只适合容器化初期的小规模试验，或作为低优先级应用的数据存储。这一方案很难在大规模生产场景中广泛使用。

## 企业级存储

为 Kubernetes 提供持久化存储的另一条路径，是通过容器存储接口（CSI）把 Kubernetes 与底层存储基础设施集成起来。这一标准让 Kubernetes 能够动态地供给和配置存储——无论存储的厂商与型号。根据 GigaOm 的报告 *[Key Criteria for Evaluating Kubernetes Data Storage Solutions v4.0](https://gigaom.com/report/key-criteria-for-evaluating-kubernetes-data-storage-solutions/)*，这类存储系统基本上有两大架构类别：企业级与 Kubernetes 原生。

企业级存储指的是最初为虚拟化设计、而后通过 CSI 插件把能力扩展到容器的存储方案。这类方案既包括软件定义存储（例如分布式存储），也包括传统存储（例如集中式存储）。与 Kubernetes 原生存储不同，企业级存储方案并非原生为容器设计；它们中的大多数是虚拟化场景中已在使用的存量存储。这给企业带来了便利：可以用更少的投入和配置工作量，为 Kubernetes 部署存储。

然而，正如 GigaOm 在上述报告中所说，「这些（企业级存储）系统虽然确实支持 CSI，但它们与其上运行的应用属于不同的代际和架构。」它们在应对容器负载的动态性方面仍然受到限制。同样值得注意的是，CNCF 认证的 Cloud-Native Storage 同时包含企业级存储与 Kubernetes 原生存储。由于这两类方案差异显著，我们建议用户在选型与对比时多加留意。

### 集中式存储

作为广泛使用的企业级存储方案，集中式存储（例如 SAN 和 NAS）相比本地盘提高了可用性与资源利用率，这得益于共享存储以及快照、克隆、容灾等高级特性。但其基于控制器的架构与机架式部署方式，仍然限制了性能与敏捷性。

- 在高并发下，存储控制器会造成性能瓶颈。为应对大量并发访问，用户需要部署多套集中式存储系统，导致存储运维成本激增。
- 集中式存储以机架方式部署，扩容以及处理短时间内大量 Volume 创建与删除请求都需要较高的运维投入。

### 分布式存储

分布式存储把数据存放在网络中多个独立设备上，因此具备出色的扩展性与敏捷性。在与基于分布式计算架构的云原生应用集成时，它在性能和可用性上都超过集中式存储。这也是 Gartner 在其报告 *[How Do I Approach Storage Selection and Implementation for Containers and Kubernetes Deployments](https://www.gartner.com/account/signin?method=initialize&TARGET=http%3A%2F%2Fwww.gartner.com%2Fdocument%2F4013517)* 中强调：提供云原生数据服务的存储应当「基于可任意规模部署的分布式架构」。

然而，市场上充斥着各种各样的分布式存储方案，其中一些产品只是对开源方案做了简单封装。它们的性能、稳定性以及与 Kubernetes 的集成程度往往达不到生产级标准。建议用户关注拥有自主研发技术的存储方案，并综合评估产品的性能、可用性、可靠性、安全性以及运维易用性。

## Kubernetes 原生存储

与企业级存储不同，Kubernetes 原生存储是专为容器环境设计的。这类方案与 Kubernetes 紧密集成，能够提供容器粒度的数据服务以及自动化的存储供给操作。因此总体来说，Kubernetes 原生存储比传统企业级存储更能满足容器化应用对敏捷性与扩展性的需求。

目前，用户既可以选择开源的 Kubernetes 原生存储方案，例如 Rook（基于 Ceph）和 Longhorn，也可以选择闭源的企业级 Kubernetes 原生存储方案，例如 Portworx 和 IOMesh。

尽管两者都能以 Kubernetes 原生的方式提供数据服务，但在成本与支持服务上存在差异：一方面，开源方案省去了采购投入，让对自身技术能力有信心的企业可以借助社区自主开发应用；另一方面，一旦发生重大故障，开源方案无法像闭源厂商那样迅速提供专业支持服务。

此外，与开源方案相比，闭源方案由于做了技术增强，能够展现更好的性能与稳定性。想了解更多主流 Kubernetes 原生存储方案的性能测试，请参考我们之前的博客：*[Kubernetes Storage Capabilities & Performance Analysis: Longhorn, Rook, OpenEBS, Portworx, and IOMesh Compared](https://www.iomesh.com/blog/kubernetes_persistent_storage_comparison)*。

## 三种方案的综合对比：优劣分析

基于以上分析，以及运行在 Kubernetes 上的关键应用（数据服务）对存储服务的基本要求，我们在架构、性能、资源共享\*、扩展性、可用性、安全、运维易用性、与 Kubernetes 的集成\*\* 以及成本等方面，对本地盘、企业级存储和 Kubernetes 原生存储做了综合对比。

| Metrics | Local Disk | Enterprise Storage：Centralized | Enterprise Storage：Distributed | Kubernetes-Native Storage |
| --- | --- | --- | --- | --- |
| Architecture Simplicity | ++++ | + | ++ | +++ |
| Performance | +++++ | ++ | +++ | ++++ |
| Resource Sharing | + | +++ | +++ | +++++ |
| Scalability | + | ++ | ++++ | +++++ |
| HA Features | + | +++ | ++++ | ++++ |
| Security | + | +++++ | ++++ | ++++ |
| Ease of O&M | + | ++ | +++ | ++++ |
| Kubernetes-Native Support | ++++ | + | ++ | +++++ |
| Cost | ++ | ++++ | +++ | +++ |

\* 指有状态应用灵活跨节点调度、多个 Pod 并发读写的能力。

\*\* 指充分利用 Kubernetes 在轻量化、自动化、标准化和敏捷性方面优势的能力。

总体而言，Kubernetes 原生存储在云原生环境中展现出更多优势。

> 💡 **译注**：为什么本地盘「性能最好」却在对比表里几乎全线垫底？因为持久化存储的评分从来不是在评磁盘，而是在评**故障域**。本地盘的故障域等于单台物理节点：节点挂了，数据就随之不可达，重建 Pod 也搬不走盘上的数据。要把可用性补回来，只能在数据面自己做副本（比如数据库主从），这等于把存储系统该做的事下移到应用层，复杂度和运维成本都转嫁给了业务团队。相比之下，集中式存储把故障域收敛到控制器——控制器成了单点也是瓶颈；分布式存储把故障域摊到多个节点，代价是需要跨网络复制，写放大与延迟随之上升。所以这张表里「性能」和「HA/扩展性」几乎是互补的：分数越高的那一侧，都要用另一侧的能力去换。

> 注：上表由原文图片转录而来，`+` 的数量代表该项的相对强弱。

想了解更多关于 IOMesh 的信息，请参考 [IOMesh Docs](https://docs.iomesh.com/deploy-iomesh-cluster/install-iomesh)，并加入 [IOMesh community on Slack](https://iomesh.slack.com/join/shared_invite/zt-pnqohdau-vZnhWMsm0ETSbPA_AJGCRw#/shared-invite/email) 获取更多动态与社区支持。

参考：

1. [Key Criteria for Evaluating Kubernetes Data Storage Solutions v4.0, GigaOm, 2023](https://research.gigaom.com/report/key-criteria-for-evaluating-kubernetes-data-storage-solutions/)
2. [How Do I Approach Storage Selection and Implementation for Containers and Kubernetes Deployments, Gartner, 2022](https://www.gartner.com/document/4013517)

---

## 总结

- **先问故障域，再问性能**：本地盘、集中式、分布式、K8s 原生这四类的根本区别是「一台机器或一台控制器挂掉时，数据还在不在、多久能重新可用」。本地盘在性能一栏拿满分，恰恰是因为它省掉了副本与网络这两层开销，代价全部记在可用性与扩展性上。
- **CSI 只是接入标准，不是能力标准**：CNCF 的 Cloud-Native Storage 认证同时覆盖企业级与原生存储，通过认证不代表架构适配容器负载；选型时要看它是否为容器动态性设计，而不只是看有没有 CSI 插件。
- **「开源换壳」是分布式存储的主要坑**：文章明确点出市场上存在对开源方案的简单封装，性能、稳定性与 Kubernetes 集成度往往达不到生产级。评估时应要求提供独立的技术细节与可复现的压测数据，而不是只看功能列表。
- **开源与闭源的取舍在故障时刻才显现**：开源省采购成本、可自主掌控，但重大故障时缺少厂商的分钟级响应；闭源性能与稳定性更好，代价是长期授权费用与厂商锁定。
- **本地盘不是不能用，而是要限定场景**：容器化初期的小规模试验、可重建的低优先级数据、以及明确接受「节点级丢失」的缓存类负载，都是合理用途；把它当作生产数据库的底座则不合适。
