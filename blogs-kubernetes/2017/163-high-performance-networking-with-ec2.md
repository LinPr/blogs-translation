# 在 EC2 虚拟私有云上实现高性能网络

> 原文标题：High Performance Networking with EC2 Virtual Private Clouds
> 原文链接：https://kubernetes.io/blog/2017/08/high-performance-networking-with-ec2/
> 发布日期：2017-08-11
> 原文作者：Juergen Brendel、Chris Marino（Pani Networks）

---

## 核心要点

- EC2 VPC 路由表最多 50 条，用 kubenet 给每个节点加一条 Pod 路由时，集群规模就被卡在 50 个节点以内。
- Romana v2.0 把每个 subnet 的 VPC 路由聚合成一条，再由宿主机路由表转发到目标节点，绕开 50 条上限。
- 在此之前，跨 Availability Zone 部署 HA 集群的所有 CNI 插件都必须叠一层 overlay，代价是失去原生 VPC 的性能与可见性。
- 宿主机之间的路由让节点本身充当路由器，任何节点都能接收来自其他 zone 的 Pod 流量并转给本 subnet 的目标节点。
- v2.0 新增拓扑感知的 IPAM、AWS 路由自动配置与健康检查：转发节点故障时会自动更新 VPC 路由。
- 在不引入 overlay 的前提下仍支持 Network Policy，用网络隔离提升安全性。

## 导读

AWS EC2 是跑 Kubernetes 最流行的平台之一，但它的 VPC 网络有两个硬约束：Pod 网络与实例网络分离，导致跨实例的 Pod 流量必须靠 VPC 路由打通；而 VPC 路由表只有 50 条。本文作者来自 Pani Networks，他们用 Romana v2.0 给出的解法是把「每个节点一条路由」改成「每个 subnet 一条聚合路由」，中间的转发工作交给宿主机路由表。读懂这条从「VPC 路由表」到「宿主机 router」再到「目标 Pod」的转发链条，就能理解为什么这个方案既不牺牲原生的 VPC 性能，又能支撑跨 AZ 的大规模 HA 集群。

---

在 AWS EC2 上运行 Kubernetes，是最受欢迎的选择之一。十多年来，EC2 一直在交付 IaaS，并逐步扩展出丰富的服务与易于使用的 API，因而在全球范围内赢得了开发者的关注与忠诚。

不过在网络方面，EC2 有一些限制会拖累性能，也让把 Kubernetes 集群部署到生产环境变得不必要地复杂。面向云原生应用的网络与安全自动化方案 Romana v2.0 的预览版，就包含了一些特性，专门处理在 EC2 中运行 Kubernetes 时那些众所周知的网络问题。

## 传统 VPC 网络的性能障碍

Kubernetes 的 Pod 网络与 Amazon Virtual Private Cloud（VPC）的实例网络是两套网络；因此，离开实例的 Pod 流量需要一条通往目标 Pod 的路由。好在 VPC 支持设置这类路由。用 [kubenet](/docs/concepts/cluster-administration/network-plugins/#kubenet) 插件构建集群网络时，只要有新节点加入，AWS cloud provider 就会自动为这个节点上的 Pod 添加一条 VPC 路由。

用 kubenet 设置路由，能获得原生 VPC 的网络性能与可见性。但 kubenet 不支持更高级的网络功能，比如用 Network Policy 隔离 Pod 流量，所以很多用户选择在后端运行一个 Container Network Interface（CNI）provider。

在 Romana v2.0 之前，所有 CNI 网络 provider 在跨 Availability Zone（AZ）使用时都必须引入 overlay，于是想部署 HA 集群的 CNI 用户拿不到原生 VPC 网络的性能。

即便不需要高级网络的用户也会撞上限制：VPC 路由表最多支持 50 条条目，这就把集群规模限制在 50 个节点（如果还要留一些 VPC 路由给别的用途，能用的节点更少）。在 Romana v2.0 之前，用户还得再跑一套 overlay 网络来绕过这个上限。

无论你要的是用高级网络做流量隔离，还是要跑大型生产 HA 集群（或者两者都要），你都拿不到原生 VPC 网络的性能与可见性。

## 多网段网络上的 Kubernetes

避免耗尽 VPC 路由的办法，是节省着用：让一条路由为多个实例转发 Pod 流量。从网络角度看，这意味着 VPC 路由要指向一个路由器，再由这个路由器把流量转发到最终的目标实例。

Romana 是一个 CNI 网络 provider，它在宿主机上配置路由来转发 Pod 网络流量，不需要 overlay。由于节点间路由是装在宿主机上的，所以根本不需要 VPC 路由。但当 VPC 为了跨 zone 的 HA 部署而被切成多个 subnet 时，VPC 路由又是必需的。

幸运的是，宿主机上的节点间路由让它们可以充当网络路由器：从另一个 zone 进来的流量，会像本地 Pod 的流量一样被转发。这样一来，任何由 Romana 配置的 Kubernetes 节点，都能接收来自其他 zone 的 Pod 流量，并把它转发给本 subnet 上正确的目标节点。

正因为存在这种本地路由能力，指向 subnet 上其他实例中 Pod 的顶层路由可以被聚合，把所需路由总数压缩到每个 subnet 少至一条。如果不想只用一个实例转发所有流量，可以多用几条路由把流量分散到多个实例上，最多可以用满可用路由数（也就是与 kubenet 等价）。

最终结果是：你现在可以跨 AZ 构建任意规模的集群，而且不需要 overlay。Romana 集群同样支持 Network Policy，通过网络隔离获得更好的安全性。

下图示意这条转发链路：

{{< figure src="/images/posts/kubernetes/163-high-performance-networking-with-ec2/01-aggregated-route.svg"
    caption="聚合路由 + 节点转发的路径：跨 zone 流量先落到 subnet 的一条聚合 VPC 路由，由宿主机路由表把包转给同 subnet 的目标节点，再经本地路由抵达目标 Pod，全程没有 overlay 封装。" >}}

## 让这一切成立

在一个 subnet 上，聚合路由与节点转发这套组合消除了 overlay，也避开了 VPC 的 50 条路由限制，但它对 CNI provider 提出了一些要求。比如，宿主机上的节点间路由应该只指向同一 zone、同一本地 subnet 内的其他节点。发往其他所有主机的流量必须走宿主机的默认路由出网，再用（聚合后的）VPC 路由把流量转发出去。另外：新增主机时，为了维持聚合后的 VPC 路由，CNI 插件必须为新主机上的 Pod 分配可被访问的 IP 地址。

Romana 的最新版本还回答了这样一些问题：VPC 路由是怎么安装的；作为转发者的节点故障时会发生什么；转发节点故障如何被检测到；路由如何更新、集群如何恢复。

Romana v2.0 包含一个新的 AWS 路由配置函数来设置 VPC 路由。这是一组新的「网络通告（network advertising）」特性的一部分，用于在 L3 网络中自动化路由配置。Romana v2.0 还包含拓扑感知的 IP 地址管理（IPAM），让 VPC 路由聚合能像上文所述那样保持在 50 条上限以内；以及新的健康检查，在某个路由实例故障时更新 VPC 路由。对于较小的集群，Romana 采用与 kubenet 相同的方式配置 VPC 路由——每个实例一条路由，把可用的 VPC 路由全部用上。

> 💡 **译注**：这里的关键不是「聚合」这个技巧本身，而是把「谁来做路由决策」从云平台下移到了宿主机。VPC 路由表是 AWS 侧的资源，条数有硬上限、变更要走 API，颗粒度天然是 subnet 级；而宿主机路由表是内核里的东西，条数按节点数量增长，且由 CNI 插件直接写。所以「每 subnet 一条 VPC 路由 + 宿主机按目标节点转发」实际上是在两个不同层级各用其所长：云上只保留最粗的那一层，细粒度转发交给已经知道所有 Pod IP 的节点。代价是转发节点的带宽与可用性变成新的关键路径——这也是 v2.0 必须补上健康检查和路由更新的原因。

## 到哪儿都是原生 VPC 网络

使用 Romana v2.0 时，任意规模的集群都能用上原生 VPC 网络——无论是否需要 Network Policy，也无论是否要跨多个 zone 做 HA 生产部署。

---

## 总结

- **约束的根源是「一层网络一次决策」。** VPC 路由表的 50 条上限是按 cloud provider 的粒度设计的，而 Kubernetes 的 Pod 路由是按节点粒度增长的，两者一对齐就必然撞墙。
- **聚合的前提是节点能路由。** 只有宿主机自己持有全部节点间路由、愿意代转发，才可能把每个节点一条 VPC 路由压缩成每个 subnet 一条。
- **原生网络与 overlay 的取舍在于「省掉的那层封装」。** 没有 overlay 就没有额外的包头与 MTU 损耗，也就能在 VPC 的流量日志、Security Group 里看到真实地址。
- **转发的代价是新的故障域。** 转发节点一挂，整个 subnet 的跨 zone 流量就断；所以健康检查驱动的 VPC 路由更新不是锦上添花，而是这套设计的必要条件。
- **IPAM 必须跟着拓扑走。** 要让聚合路由成立，新主机上的 Pod IP 必须在既有的聚合前缀范围内可达，否则聚合出来的路由会把流量带到黑洞。
- **小集群不必吃这份复杂度。** Romana 对较小的集群仍然一比一配置 VPC 路由，说明聚合是为了突破上限，而不是为了替代简单方案。
