# 为一个全息 KubeCon EU 构建的云原生网络

> 原文标题：A Cloud Native Network for a Holographic KubeCon EU
> 原文链接：https://www.cncf.io/blog/2020/09/14/a-cloud-native-network-for-a-holographic-kubecon-eu/
> 发布日期：2020-09-14
> 原文作者：Vijoy Pandey（Cisco 云、分布式系统与投资业务 VP / CTO，KubeCon + CloudNativeCon 赞助商特约文章）

---

## 核心要点

- 2020 年首届线上 KubeCon 注册人数超过 18,000，是本系列史上规模最大的一届；NSMCon 从 50 人小房间扩张到单日峰值约 700 人、预注册 1200+，增长 2300%。
- 网络的核心矛盾：云原生应用组件越来越薄（微服务、函数）、地理上越来越分散（云区域、本地、跨全球），导致**单个应用**的连接问题都变得极其复杂。
- Network Service Mesh（NSM）2019 年 4 月进入 CNCF Sandbox，贡献方包括 RedHat、Cisco、VMware；它让 Kubernetes 开发者用 CRD 注解的方式消费网络，不必碰 BGP、VLAN、防火墙规则集、IP 子网与路由。
- 目标是把「用 CRD 声明式消费网络」这件事从单个集群一直拉伸到 WAN、SD-WAN fabric、分支、边缘，最终到企业终端用户，让 SD-WAN 变成应用感知的。
- 与 PlanetScale（Vitess 背后的团队）合作验证了跨多个自有或租用 K8s 集群的分片数据库场景——这类多集群用例是传统 CNI 模型无法解决的。
- 作者的结论是还需要更广义的 Application Network：只连接服务端点（无论云原生还是传统单体）、具备窄而深的应用上下文，而不关心底层物理与虚拟网络的统计流量。

## 导读

这是 Cisco 在 KubeCon EU 2020 期间的一篇赞助商特约文章，但技术内容比一般的活动复盘实在：它解释了为什么云原生时代需要「网络也云原生」，以及 NSM 用什么抽象来解决这个问题——把服务端点看成 K8s 集群之间、直到终端用户的一条虚拟连线上的会合点。文章用一段虚构的全息会议应用 HooliConf 串起需求：多集群、多云、3D 视频与音频混合、要跨 SD-WAN 送到办公室。读完你能理解 NSM 的定位（不是又一个 CNI 插件）、它想替代掉哪些传统网络配置工作，以及「应用感知网络」这个说法具体指什么。

---

### 网络必须变成云原生的原因

一年多以前，也就是 2019 年 5 月的 KubeCon EU/巴塞罗那，我们以一次「[Network, to Please Evolve](https://www.youtube.com/watch?v=KmCfIQFllOM)」的呼吁开启了这段网络之旅。我们当时提出：随着现代云原生应用越来越普及，应用组件正变得更薄（微服务、函数）、地理上更分散（云区域、本地部署、遍布全球），于是**哪怕只是一个应用**，它的连接问题都在变得越来越糟。随便看一眼云原生应用的服务依赖图（比如 [Monzo 银行应用](https://monzo.com/blog/we-built-network-isolation-for-1-500-services/)，或者[这里展示的 Amazon 依赖图](https://www.slideshare.net/apigee/i-love-apis-2015-microservices-at-amazon-54487258)），就能体会到待解决的是什么样的网络问题。这种现代云原生网络是给应用开发者用的。它遵循简化连接、提供相关上下文的原则，并且沿用云原生应用开发中同样的那些激活模型。

Figure 1: Amazon 微服务依赖图

（原文此处为 Amazon 微服务依赖图截图，未随正文转载。）

是时候让[网络本身也变得云原生](https://thenewstack.io/re-imagining-the-network-for-the-cloud-native-era/)了。

[Network Service Mesh](https://networkservicemesh.io/)（NSM）社区正是为解决这个挑战而成立的。该项目于 2019 年 4 月获得 [CNCF Sandbox](https://www.cncf.io/sandbox-projects/) 状态，贡献者来自 RedHat、Cisco、VMware 等。到去年 11 月的 KubeCon 北美/圣迭戈，NSM 社区已经在帮助像 Claire 这样的开发者构建[多云、多集群的 K8s](https://www.youtube.com/watch?v=GvJLCzFGbVY) 应用——方式是扩展她作为 K8s 开发者本就熟悉的核心概念，而不是让她去蹚传统 IP 网络的复杂性。Claire 现在可以用极少的运维负担构建一个多云、多集群的分片数据库（例如基于 Vitess）应用，完全不需要 BGP、VLAN、防火墙规则集、IP 子网或 IP 路由的复杂度。

[第一届 NSMCon](https://networkservicemesh.io/events/nsmcon2019/) 的 Day 0 活动在 KubeCon NA 2019 举办，公布后几天内就超出了 50 人的房间容量。

### Cloud Native WAN

因此，当 Gavin 抛出「为新的 HoloConf 应用做一张云原生、应用感知的 WAN」这个挑战时，NSM 社区立刻接了下来。[这个思路在概念上很简单](https://www.youtube.com/watch?v=J1fdkT6HdX0)：把「通过 NSM、用 CRD 注解声明式消费网络」这份简洁，一直拉伸到 WAN、穿过 SD-WAN fabric、抵达分支、边缘或企业终端用户。

– 消除为满足应用需求而把各种网络、模型、配置缝合在一起的复杂度。

– 延续 Claire 已经熟悉的「低运维、高速度」方式。

– 保持简单，不被 IP 子网划分和路由的复杂性拖住。

– 让 [SD-WAN 具备应用感知能力](https://www.sdxcentral.com/articles/news/cisco-cn-wan-smashes-together-sd-wan-and-kubernetes/2020/08/)。

– 满足 3D 视频、普通视频、音频、文件共享与文字聊天在多个 K8s 集群之间、一路[穿过 SD-WAN fabric](https://blogs.cisco.com/networking/introducing-the-cloud-native-sd-wan-project)抵达用户时的不同需求。

> 💡 **译注**：「用 CRD 声明式消费网络」到底改变了什么？传统做法里，要让服务 A 访问服务 B，你得去改网络本身：划分网段、配路由、加防火墙规则、调 SD-WAN 策略，每一层都是一份独立的配置和一批懂它的人。NSM 的做法是在 K8s 里创建一个自定义资源（比如 `NetworkService` 加 `NetworkServiceEndpoint`），声明「我要连这个服务」，由 NSM 的各个组件在数据面把这条链路搭出来。这与 CNI 的分工不同：CNI 保证 Pod 有 IP、能通，NSM 负责「服务到服务的链路」以及这条链路跨越集群、跨越 WAN 时的策略与选路。所以文中说 Claire「不需要懂 BGP/VLAN」——不是这些东西消失了，而是被下沉到平台侧，应用侧看到的只是一个 CRD。

下图是这条「云原生 WAN」的走向：

{{< figure src="/images/posts/cncf/086-a-cloud-native-network-for-a-holographic-kubecon-eu/01-flow.svg" caption="NSM 的关键动作是把「消费网络」从配置 IP 与路由，改写成用 CRD 声明一个服务端点；这张声明随后可以跨集群、跨 SD-WAN fabric 一路延伸到终端用户，而应用侧不需要知道底下是 BGP 还是 VLAN。" >}}

Figure 2: Cloud Native WAN 直接与 K8s 应用开发集成

我们与 PlanetScale（Vitess 背后那群很棒的家伙）合作，展示了一个跨多个 K8s 集群（自有或租用）的分片数据库用例如何利用 NSM 的运维简洁性，同时也解决了传统 CNI 模型在 Kubernetes 中无法解决的各种多集群场景。

我们举办了[第二届 NSMCon](https://networkservicemesh.io/events/nsmconeu2020/) 的 Day 0 活动，预注册人数高达 1200+。活动当天任意时点的在线人数约 700 人——增长了 2300%！

### 下一步是什么？

从巴塞罗那到线上阿姆斯特丹，在这段分三章演进的旅程中，我们看到了：只要把服务端点看作 K8s 集群之间、直到终端用户那条虚拟连线上的会合点，复杂的多集群连接问题就能被简化解决。

这段云原生网络的实践已经清楚地表明：业界需要一张更广义、能力更强的 Application Network。

一张连接所有服务端点、且**只**连接这些端点的网络——无论它们在哪里、以什么形态存在，是现代云原生系统还是传统单体系统。这张网络是为应用开发者构建的，它连接现代云原生应用最关心的那些服务 API，同时也把它们连回传统单体应用的端点。它具备窄而深的应用上下文，而不去操心流经其下物理与虚拟网络的统计意义上的流量。

## 总结

- NSM 的定位要看清：它不是替代 CNI 的 Pod 网络实现，而是给「服务之间如何连、连到哪」提供一层声明式抽象。Pod 的 IP 连通性仍然由 CNI 负责，NSM 负责的是跨集群、跨 WAN 的服务链路编排。
- 「不碰 BGP/VLAN/子网/路由」这句话的边界要理解正确——这些技术并没有消失，只是被下沉到平台侧实现，应用开发者不再需要直接面对。运维团队仍然要为底层的 SD-WAN fabric 负责。
- 文中关于规模的数字（18,000 注册、NSMCon 约 700 人、1200+ 预注册、2300% 增长）都是 2020 年的活动数据，反映的是疫情期间线上会议的特殊形态，不宜当作长期趋势引用。
- 跨多集群分片数据库是这类方案的典型用例：Vitess 的分片本身要求各分片之间可路由，而这恰是传统 CNI 模型难以覆盖的部分。
- 这篇是赞助商特约文章，HooliConf、Gavin Belson、Claire 都是《硅谷》剧里的虚构设定，用来串场景；只有 NSM、Vitess、PlanetScale、SD-WAN 是真实存在的项目与技术。
