# KubeCon + CloudNativeCon North America 2026：规划你的基础设施工程师路线

> 原文标题：KubeCon + CloudNativeCon North America 2026: Build your infrastructure engineer journey
> 原文链接：https://www.cncf.io/blog/2026/10/01/kubecon-cloudnativecon-north-america-2026-build-your-infrastructure-engineer-journey/
> 发布日期：2026-10-01

---

## 核心要点

- 本篇是「参会路线」系列中的**基础设施工程师路线**，同样指向盐湖城的 KubeCon + CloudNativeCon North America 2026。
- 基础设施工程师横跨七个 track：Platform Engineering、Operations + Performance、Connectivity、Data Processing + Storage、Security、AI Infrastructure、Maintainer Track。
- 周一的 co-located 活动里，四个对口选择是 Platform Engineering Day、CiliumCon、OpenTofu Day、FluxCon，且都需要 All-Access Pass。
- 主会推荐场次覆盖扩缩容矩阵（in-place resize / VPA / HPA）、CNI 迁移、GPU 跨云调度、多集群 GPU 池、RBAC 平台化等真实生产题。
- 官方立场很明确：AI 基础设施不意味着要重学一套栈——「跑在哪、怎么扩、怎么保安全、怎么观测、挂了怎么办」这些问题没变。
- 议程不要排满：架构权衡塞不进 35 分钟的场次，Project Pavilion 里能问「上个季度你们改了什么」这类幻灯片外的问题。

## 导读

这篇指南假设读者手里已经有一个待验证的基础设施决策——扩容方案、CNI 迁移、多集群模型、GPU 池化，或者成本约束。文章因此不按议程顺序讲，而是先把基础设施工程师的位置讲清楚：他们站在集群、网络、存储、平台、安全与新兴 AI 负载的交汇点上，所以路线必然跨 track。接着给出周一的四个专精选项、主会期的一批具体场次，以及一个关于 AI 基础设施的判断：底层原理没变，变的是工作负载的形状。

---

基础设施工程师坐在云原生里最繁忙的十字路口之一。

Kubernetes 集群需要扩容，网络需要把它们连起来，存储需要跟着工作负载走，平台需要让基础设施变得可用，安全需要内建进去。而且，基础设施团队越来越被要求支持 GPU 密集型、AI 与 agentic 工作负载。

这意味着你的 [KubeCon + CloudNativeCon North America 2026](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/?utm_source=blog&utm_medium=content&utm_campaign=45192315-KubeCon-NA-2026) 路线不太可能停留在单个 track 里。

可以预期整周都在 Platform Engineering、Operations + Performance、Connectivity、Data Processing + Storage、Security、AI Infrastructure 与 Maintainer Track 场次之间移动。查看[全部 track](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/explore-the-tracks/) 与[日程](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/)。

[现在就注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)！

# 基础设施工程师为什么该来

基础设施团队被要求支持更多类型的工作负载、更多集群、更多自动化，以及越来越多的 GPU 与 [AI 基础设施](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/ai-goes-cloud-native/)，同时不能放弃可靠性、安全与成本控制。KubeCon + CloudNativeCon 把这些挑战放在一起——平台工程、网络、存储、运维、安全与 AI 基础设施。

对基础设施工程师来说，价值在于能跟同行比较架构与运营模型，听别的组织怎么在规模下解决生产问题，并直接跟构建他们平台之下那些项目的维护者对话。

从调度、网络、存储、访问控制到集群基座，每一层都有自己的 track 和 co-located 活动；而真正的难点，几乎总是发生在层与层之间的交界面上。

> 💡 **译注**：为什么基础设施工程师的路线必然跨 track？因为大会的 track 是按「问题域」切的，而基础设施的故障是按「交界面」发生的——CNI 迁移会同时牵动网络与运维，GPU 池化会同时牵动调度、存储与成本。参加会议时按问题域找场次容易，但真正值得带回去的往往是「两条 track 的场次互相印证」的那部分，比如同一天既听 CiliumCon 的网络模型，又听 Operations + Performance 里的故障复盘。

# 带着一个架构决策来

基础设施工程师很少在抽象层面评估技术。通常背后都有一个具体的平台决策、扩容挑战、迁移、成本约束或新工作负载在推动对话。带一个这样的决策过来，用这一周去压测它。

值得带来的问题包括：

- 你当前的平台在哪里触到极限？
- 哪些关于网络、存储、身份或多集群运维的决策正变得越来越难管？
- GPU 密集型、推理或 agentic 工作负载会如何改变你已经在运营的基础设施？
- 你的平台该自动化什么，又该让什么对使用它的团队保持可见？

# 用周一来选一个专精方向

如果你想参加周一由 CNCF 主办的 co-located 活动，请选择 All-Access Pass；KubeCon + CloudNativeCon Only Pass 不包含这些活动。

基础设施工程师在周一的 CNCF 主办 co-located 活动里有几个不错的选择。

[Platform Engineering Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/platform-engineering-day/) 聚焦搭建与扩展内部开发者平台的现实挑战。

[CiliumCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/ciliumcon/) 用 Cilium、Hubble、Tetragon 与 eBPF 深入云原生网络、可观测性与安全。

[OpenTofu Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/opentofu-day/) 是基础设施即代码实践者的自然去处。

而 [FluxCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/fluxcon/) 为运营 GitOps 基础设施与持续交付环境的团队提供了另一条路径。

你的挑战可能是只选一个。

# 跟着基础设施生命周期走

在主会期间，寻找那些把架构决策与「规模化运维的现实」连起来的场次。可以考虑加入这些：

- [When Infrastructure Breaks in Production: How EarnIn Brought Testing to the Full CNCF Stack](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1246033)
- [The New Scaling Matrix: Balancing In-Place Resizing, VPA, HPA and Automation Solutions](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1250487)
- [From Pending Pod to Ready Node: Declarative Worker Images for Kubernetes Scale-Out](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1247881)
- [Zero Downtime CNI Migration at Scale: Canal to Cilium Across Hundreds of Production Clusters](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1250187)
- [Follow the GPUs: How a Regulated Fortune 100 Serves Customers When No Single Cloud Has Enough](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1250973)
- [Many Clusters, One GPU Pool: Locality-Aware Scheduling and Data Delivery With Kueue and Dragonfly](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1249894)
- [RBAC as a Platform Capability: Applying Platform Engineering to Kubernetes Access](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1248120)

它们合在一起覆盖了扩容、GitOps、网络、GPU 基础设施、多集群环境、访问管理、平台可靠性与生产运维。

# 找到你平台底下的那些项目

基础设施工程师可能想留出时间给 Cilium、Flux、Argo、OpenTofu、SPIFFE/SPIRE、Kueue、Dragonfly、etcd、KubeVirt 等与自身技术栈相关的项目社区。

[Project Pavilion](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/features-add-ons/project-engagement/#project-pavilion) 是特别有用的一站。

比起只通过文档评估一项技术，你可以直接跟维护者聊架构选择、部署模式、即将到来的功能，以及你在生产里正在遇到的问题。

# 跟进 AI 基础设施，但不要丢掉基本功

AI 基础设施在今年的日程里越来越显眼，从 GPU 调度、推理一直到网络、存储、可观测性与安全。

对基础设施工程师来说，这不一定意味着要学一整套全新的技术栈。

很多同样的问题依然重要：工作负载跑在哪？怎么扩容？怎么保证安全？怎么观测？出故障时会发生什么？

用那些 AI 相关场次去理解：熟悉的基础设施原则正在如何被应用到新一代工作负载上。

> 💡 **译注**：这句话是官方对「AI 基础设施」最实用的定调。GPU 让调度变得更难（整卡/切分卡、拓扑亲和、显存是不可压缩资源），但它的工程形状仍然是资源调度 + 网络 + 存储 + 可观测性。所以对已有 Kubernetes 运营经验的团队，正确的动作是把 Kueue、device plugin、NCCL/IB 网络这些新变量插进已有的运维模型里，而不是另起一套栈——另起一套往往意味着可观测性、RBAC、升级流程全部要从零补。

# 不要把每一分钟都排满

架构权衡很少能整齐地塞进一场 35 分钟的场次。待在 KubeCon + CloudNativeCon 现场的意义，是你能跟讲者、维护者以及那些已经在生产里做过类似决策的工程师把对话继续下去。

留点时间去 Project Pavilion 和 Solutions Showcase，比较实现细节，问那些塞不进幻灯片的问题：什么坏了？你们改了什么？如果规模翻倍你会怎么做？

# 你能带回团队什么

这一周的价值，在于能跟已经把这些架构选择在生产里验证过的人（包括底层项目的维护者）比较你们的架构选择。

你离开时可能带走：

- 平台、网络、存储、访问与多集群架构决策的参照点
- 对 GitOps、自动扩缩、基础设施即代码与平台自动化背后权衡的更清晰认识
- 在不放弃核心可靠性与安全实践的前提下支持 AI 与 GPU 工作负载的思路
- 项目 roadmap 的上下文，以及能影响你下一次设计评审或迁移的同行人脉

# 基础设施路线接下来通向哪里

如果可靠性与生产运维占了你工作的大头，接着看 SRE Journey。

如果你主要在搭建平台以改善开发者的工作方式，Application Developer Journey 能帮你从另一侧看你的平台。

而如果你想影响组织所依赖的基础设施项目，去看看 Maintainer Journey。

到盐湖城来，开始规划你在 KubeCon + CloudNativeCon North America 上的路径。

[别忘了注册 KubeCon + CloudNativeCon North America 2026。](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/?utm_source=blog&utm_medium=content&utm_campaign=45192315-KubeCon-NA-2026)

---

## 总结

- **路线由交界点定义**：基础设施工程师站在调度、网络、存储、访问、交付与 AI 负载的交汇处，所以官方给出的是一条跨七个 track 的路径，而不是一个 track。
- **周一只选一个专精**：Platform Engineering Day、CiliumCon、OpenTofu Day、FluxCon 四选一，且必须 All-Access Pass。
- **推荐场次是生产题的切片**：扩缩容矩阵、CNI 迁移、GPU 跨云、多集群 GPU 池、RBAC 平台化，覆盖了当下最常被问到的那几类决策。
- **AI 基础设施不等于换栈**：基本原理（跑在哪、怎么扩、怎么保安全、怎么观测、挂了怎么办）不变，变的是资源形状与调度约束。
- **带一个决策来、带一批问题走**：幻灯片外的问题（什么坏了、你们改了什么、规模翻倍会怎么做）才是这一周真正的稀缺信息。
- 一句话：到现场去比较架构取舍，而不是去收集项目名单。
