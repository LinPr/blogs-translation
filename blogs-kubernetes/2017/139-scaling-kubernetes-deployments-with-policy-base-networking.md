# 用基于策略的网络扩展 Kubernetes 部署

> 原文标题：Scaling Kubernetes deployments with Policy-Based Networking
> 原文链接：https://kubernetes.io/blog/2017/01/scaling-kubernetes-deployments-with-policy-base-networking/
> 发布日期：2017-01-19
> 原文作者：Harmeet Sahni（Nuage Networks）

---

## 核心要点

- Nuage Networks 以 Kubernetes network plugin 的形式提供 VXLAN overlay，Pod 的 IP 来自所属 Namespace 的网络，**不与节点绑定**，因此 Pod 重建、漂移之后地址语义不变。
- 策略以 **Policy Group** 为单位声明：一条策略覆盖一整组 Pod，规则数随「组」增长而不是随「Pod 对」增长，避开了逐 Pod 写 ACL 带来的 N² 堆积。
- 策略由**完全分布式、基于 OVS 的有状态防火墙**在数据面执行，控制面拆成 Network Policy Engine（策略抽象）与 SDN Controller（路由能力、可水平扩展）两层。
- 覆盖四类策略用例：Namespace 隔离、跨 Namespace 策略、同一/不同 Namespace 的 Pod 组之间策略、以及 Pod/Namespace 与外部网络和服务之间的策略。
- 平台同时支持 OpenStack、VMware 等云平台与 Kubernetes 等容器平台，因此可以把 Kubernetes Pod 与 VM、裸金属服务器放进同一套策略与同一张 VXLAN overlay 里。
- 实时分析引擎把 Pod 组之间的流量流向可视化，并支持按策略事件阈值触发告警——策略是否真的生效，变成了可以看见的东西。

## 导读

这篇文章要回答的是：把 Kubernetes 用于生产时，网络这一层到底该怎么补。Kubernetes 自己只把网络做成「可插拔」，并不解决多租户隔离、细粒度策略、混合环境连通这些诉求。作者从 Nuage Networks 的视角说明了他们的答案：用 VXLAN overlay 把 Kubernetes Pod 与 VM、裸金属放进同一个二层语义里，用 Policy Group 这一层抽象把「谁可以和谁说话」从逐 Pod 的 ACL 条目里解放出来，再由分布式的 OVS 有状态防火墙在每台主机上执行。文中还点出了这类方案真正容易踩的坑——策略数量会以什么量级增长。读完你能判断一套策略网络方案在规模化时会卡在哪里，而不只是知道它支持 Network Policy API。

---

距离 Kubernetes 1.0 发布才过去十八个月，我们就已经看到 Kubernetes 成为部署分布式应用最主要的容器编排平台。推动这一点的最大原因之一，是围绕它成长起来的活跃开源社区。Kubernetes 贡献者数量众多、背景各异，这意味着我们和用户社区都可以确信，自己投资的是一个开放平台。Google（Container Engine）、Red Hat（OpenShift）、CoreOS（Tectonic）等公司都在基于 Kubernetes 构建自己的商业产品。这是件好事，它会带来更多标准化，也给用户更多选择。

**Kubernetes 应用的网络需求**

对于在 Kubernetes 上部署应用的公司来说，最大的问题之一是如何大规模地部署和编排容器。他们清楚，包括网络和存储在内的底层基础设施必须能支撑分布式应用。软件定义网络（SDN）非常契合这类应用，因为网络基础设施的灵活性和敏捷性可以与应用本身匹配。这类应用的网络需求包括：

- 网络自动化
- 分布式负载均衡与服务发现
- 带细粒度策略的分布式安全
- QoS 策略
- 可扩展的实时监控
- 混合应用环境：Service 横跨容器、VM 与裸金属服务器
- 服务插入（例如防火墙）
- 支持私有云与公有云部署

**Kubernetes 网络**

Kubernetes 提供一组核心平台服务，并通过 [API](https://kubernetes.io/docs/api/) 暴露。平台可以通过 extensions API、插件和 label 从多个方向扩展。这使得围绕 Kubernetes 发展出了大量集成与工具。Kubernetes 认识到，每个部署里的网络都会是独特的。它没有让核心系统去应付所有这些用例，而是选择把网络做成可插拔的。

我们 Nuage Networks 提供一个可扩展的、基于策略的 SDN 平台。该平台由 Network Policy Engine 管理，后者把配置这套系统所涉及的复杂性抽象掉。另有一个独立的 SDN Controller，它带有非常丰富的路由特性集，并且被设计为可水平扩展。Nuage 的数据面使用开源 [Open vSwitch（OVS）](http://www.openvswitch.org/)，并在 OVS 用户态做了一些增强。和 Kubernetes 一样，Nuage 把开放当作平台的核心原则：Nuage 提供开放的 API，让用户可以编排网络，并集成防火墙、负载均衡器、IPAM 工具等网络服务。Nuage 支持 OpenStack、VMware 等多种云平台，以及 Kubernetes 等容器平台。

下图是这条链路的分层——策略在控制面被编译成规则，最终由每台主机上的 OVS 执行：

![策略从 NetworkPolicy 对象出发，经 Network Policy Engine 与 SDN Controller 编译成每节点的流表，由 OVS 在数据面执行；控制面可水平扩展，数据面完全分布式。](/images/posts/kubernetes/139-scaling-kubernetes-deployments-with-policy-base-networking/01-overlay-policy.svg)

Nuage 平台实现了 Kubernetes 的 [network plugin](https://kubernetes.io/docs/admin/network-plugins/)，它创建 VXLAN overlay，在 Kubernetes Pod 与非 Kubernetes 环境（VM 和裸金属服务器）之间提供无缝的、基于策略的网络。每个 Pod 都从所属 [Namespace](https://kubernetes.io/docs/user-guide/namespaces/) 的网络中获得一个 IP 地址，并且这个地址不与 Kubernetes 节点绑定。

> 💡 **译注**：Pod IP「不与节点绑定」是这里的关键设计取舍。Kubernetes 原生只要求 Pod 能互相访问，并不规定地址从哪来；把地址段按 Namespace 划分，意味着策略可以按「这个 Namespace 的流量」来写，而不是按「这台机器上的流量」来写。Pod 被重建、被调度到别的节点之后，地址语义和策略归属都不变，运维不必跟着 IP 改规则。

由于云应用是用微服务构建的，控制这些微服务之间的流量就成为一项基本需求。需要指出的是，这些网络策略同样需要控制进出外部网络与服务的流量。Nuage 的策略抽象模型让为应用声明细粒度的 ingress/egress 策略变得容易。Kubernetes 有一个 Beta 阶段的 [Network Policy API](https://kubernetes.io/docs/user-guide/networkpolicies/)，用 Kubernetes Extensions API 实现。Nuage 实现了这个 Network Policy API，以覆盖多种策略用例：

- Kubernetes Namespace 隔离
- Namespace 之间的策略
- 同一或不同 Namespace 中 Pod 组（Policy Group）之间的策略
- Kubernetes Pod/Namespace 与外部网络/服务之间的策略

![](https://3.bp.blogspot.com/-jJK65zh2wE8/WIE5o3HkXFI/AAAAAAAAA7U/QkoCoYnTWAEz60H0nyP4_wN0tVG3WVWAwCEw/s1600/k8spolicy.png)

用户在考虑策略实现时必须关注一个关键问题：可扩展性。有些网络方案需要创建访问控制列表（ACL）条目，逐条告诉 Pod 之间可以如何交互。大多数情况下，这最终会导致 ACL 条目按 N 的平方堆积。Nuage 平台避开了这个问题，可以快速地把一条策略应用于一整组 Pod。Nuage 平台用一个基于 OVS 的、完全分布式的有状态防火墙来执行这些策略。

> 💡 **译注**：这里的 N² 来自「策略按 Pod 对描述」这个建模方式——N 个 Pod 两两之间都要有成对的规则。按策略组建模之所以能绕开它，不是因为实现更聪明，而是因为**规则的维度变了**：组数通常远小于 Pod 数，而且扩缩容只在组内增删成员，不产生新的规则组合。判断一套策略方案能不能规模化，先看它的规则数随什么增长。

下面这张对比说明了两种建模方式的差别：

![逐 Pod 写 ACL 时规则数随 Pod 对的组合爆炸；按 Policy Group 声明时规则数随组数增长，扩缩容只是组内成员变动。](/images/posts/kubernetes/139-scaling-kubernetes-deployments-with-policy-base-networking/02-policy-groups.svg)

能够监控 Kubernetes Pod 之间流动的流量，对开发和运维团队都非常有用。Nuage 平台的实时分析引擎为 Kubernetes 应用提供可见性和安全监控。用户可以看到 Pod 组之间流量流向的可视化表示，从而容易地看到网络策略如何生效。用户还能获得丰富的流量与策略统计。此外，用户可以基于策略事件阈值设置告警。

![](https://4.bp.blogspot.com/-5VjajIIvq-A/WIE5qN2nsNI/AAAAAAAAA7U/mMfMQpeFvH85MHNbohJifEnW658l3w1agCEw/s1600/k8spolicy2.png)

**结论**

尽管我们一年多以前就开始做与 Kubernetes 的集成，但感觉才刚刚开始。我们一直觉得这是一个真正开放的社区，我们希望成为它的一部分。你可以在我们的 [GitHub 页面](https://github.com/nuagenetworks/nuage-kubernetes)上了解更多关于我们 Kubernetes 集成的内容。

## 总结

- **Kubernetes 把网络留给插件，是为了不被具体拓扑绑死。** 代价是策略、多租户、混合环境这些能力要由插件补齐；选型时要先看清它补的是哪一层。
- **Policy Group 是这篇里最值得记的抽象。** 它的价值不在语法，而在把「规则数随什么增长」从 Pod 对换成了组，这是能不能规模化的分水岭。
- **地址语义要跟着策略走。** Pod IP 来自 Namespace 网络、不与节点绑定，策略才能按应用语义写，而不是按机器写。
- **执行点在数据面，控制面才能扩展。** 控制面负责编译策略，真正的拦截发生在每台主机的 OVS 上；这也意味着节点数量增长时，规则分发的一致性比规则本身更容易出问题。
- **可视化不是装饰。** 策略写下去不等于生效，把 Pod 组之间的实际流量画出来、按策略事件阈值告警，才是验证策略的方式。
- 一句话：在 Kubernetes 上做规模化的网络策略，关键不是支持 Network Policy API，而是选对策略的建模维度和执行位置。
