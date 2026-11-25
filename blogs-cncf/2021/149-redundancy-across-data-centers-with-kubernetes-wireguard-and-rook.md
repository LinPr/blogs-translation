# 用 Kubernetes、WireGuard 和 Rook 实现跨数据中心冗余

> 原文标题：Redundancy across data centers with Kubernetes, WireGuard and Rook
> 原文链接：https://www.cncf.io/blog/2021/09/16/redundancy-across-data-centers-with-kubernetes-wireguard-and-rook/
> 发布日期：2021-09-16
> 原文作者：Cristian Klein

---

## 核心要点

- 欧盟法院的多项裁决与 EDPB 的指南让「在美资云上处理欧盟个人数据」成为高风险行为，大量 Kubernetes 运维者转向欧盟云或自建机房。
- 但这类环境通常只有 region、没有可用区（availability zone），缺的正是跨机房的三件套：拉平的私有网络、跨机房复制的磁盘、入口流量的故障切换。
- 方案需要三个 region：1 和 2 跑负载并存数据，3 只做仲裁（arbiter），用极小的容量避免「脑裂」。
- 存储不能用云厂商的 CSI 云盘——盘不会跨 region 同步，丢一个 region 就丢数据；改用 Rook / Ceph，由 CRUSH map 按节点的 topology 标签跨机房复制副本。
- 入口靠带健康检查的 DNS 指向 Ingress controller 的 healthz，配合低 TTL 把流量切到健康 region；DNS 服务只看到递归解析器的 IP，不涉及个人数据。
- 韧性必须定期做故障演练：作者实测副本数为 1 的 StatefulSet 在所属 region 挂掉后，Pod 不会自动迁到健康 region，最终把副本改成 2 才解决。

## 导读

这篇讲的是一个具体的合规驱动场景：因为法律风险要迁出美资云，而欧盟云和自建机房又没有 AWS / GCP 那种「可用区」抽象，跨机房高可用得自己搭。作者给出了一个完整的三层方案——Kubespray 拉平 Kubernetes 集群、Rook / Ceph 用 CRUSH map 跨机房复制数据、带健康检查的 DNS 做入口切换，并用第三个小 region 当 Ceph Mon 的仲裁者。读完你能拿到一套可落地的组件清单和拓扑设计，更重要的是知道这套东西最容易在哪一步翻车。

---

[多项](https://www.europarl.europa.eu/RegData/etudes/ATAG/2020/652073/EPRS_ATA(2020)652073_EN.pdf)[法院](https://gdprhub.eu/index.php?title=CE_-_450163)裁决以及欧洲数据保护委员会（EDPB）的一份[指南](https://edpb.europa.eu/our-work-tools/documents/public-consultations/2020/recommendations-012020-measures-supplement_en)已经说得很清楚：在美资云上处理欧盟个人数据存在巨大的法律风险。因此，许多 Kubernetes 运维者正忙着把环境迁移到欧盟的云服务商或自建数据中心。不幸的是，这类环境往往缺少「可用区」这个概念，让跨数据中心冗余变得困难。本文介绍我们如何用 Kubernetes、Rook / Ceph、Calico 和 WireGuard 应对这一需求。

## Region 与可用区

美资云服务商把自己的数据中心称作「可用区」（availability zone），并把它们归组成 region。同一 region 内的数据中心在物理上相隔足够远，不太可能被同一次互联网中断、断电或极端天气同时影响；但它们又足够近，延迟低、带宽充足，可以被当作一个整体来暴露。

确实，从使用角度看，一个 region「感觉上」就是一个数据中心。例如，运维者可以享受一张横跨多个可用区的私有网络；同样，一个区域级负载均衡器可以指向多个可用区里的虚拟机。一些美资云服务商甚至提供区域级磁盘（regional disk）。

因此，把工作负载铺到同一 region 的两个可用区上，能显著提升抗故障能力，而你这边不需要额外做什么。

## 我一定有可用区可用吗？

不幸的是，大多数欧盟云服务商和自建数据中心都没有可用区的概念，只把数据中心归组到 region。这意味着，尽管它们的数据中心之间可能物理距离很近、延迟低、带宽充足，它们在体验上并不「像一个」数据中心。具体来说，它们缺少拉平的私有网络、跨数据中心复制的磁盘，以及让入口流量在数据中心之间故障切换的手段。

如果你的韧性要求需要把工作负载铺到多个数据中心，你就得付出大量额外努力。

## 云原生来救场！

Kubernetes 这类云原生项目，足以让你搭出一个满足韧性要求的应用平台。下面我们按架构图的顺序，一步步描述我们搭的平台。

## 选择 region

首先，你需要选三个 region。Region 1 和 2 运行工作负载并存储数据，所以需要更多容量。Region 3 只充当「仲裁者」（arbiter）来避免「脑裂」（split brain），需要的容量极小。脑裂可能这样发生：region 1 认为 region 2 挂了，而 region 2 认为 region 1 挂了，双方都认为自己应该负责写操作。在没有正确同步的情况下，系统的两部分同时发生写入，可能导致巨量数据丢失。仲裁者的存在就是裁定哪个 region 是「对的」，确保只有一个 region 负责写。

三个 region 的职责划分如下：

{{< figure src="/images/posts/cncf/149-redundancy-across-data-centers-with-kubernetes-wireguard-and-rook/02-region-layers.svg" caption="三层 region 的分工：入口、网络、编排、存储在 1/2 两个 region 上拉平，第三个 region 只承担 Ceph Mon 仲裁。" >}}

## 创建基础设施

下一步是创建基础设施。要准备足够的虚拟机（VM），把控制面节点与工作负载节点彻底分开。你甚至可能想要[独立的存储节点](https://documentation.suse.com/sbp/all/single-html/SBP-rook-ceph-kubernetes/index.html#sec-segregate-ceph-user-app)，它们不跑任何应用容器，只承载 Ceph 实例。

大多数基础设施服务商都会提供通过 SecurityGroup 配置的防火墙。请务必同时为管理员访问、以及 Kubernetes 与应用组件之间的通信开放正确的端口，就像架构图里画的那样。由于 SecurityGroup 不跨 region 共享——记住，这实际上是三朵不同的云——你只能用 IP 白名单。尽可能收紧，比如别把 Kubelet 的 TCP 端口对整个世界开放。

## 创建一个拉平的 Kubernetes 集群

下一步是在刚创建的基础设施之上铺开 Kubernetes 集群。我们是 [Kubespray](https://github.com/kubernetes-sigs/kubespray) 的忠实用户，甚至给它提交代码。Kubespray 能通过添加正确的 taint，帮你把控制面节点和数据面节点妥善分开。用[拓扑标签](https://kubernetes.io/docs/reference/labels-annotations-taints/)正确标注节点，应用就能用 [PodTopologySpreadConstraints](https://kubernetes.io/docs/concepts/workloads/pods/pod-topology-spread-constraints/#spread-constraints-for-pods) 把副本打散到各个数据中心，从而获得所需的跨数据中心韧性。

另一个要记在心里的问题是：集群内流量可能会经过不可信网络。多数数据安全法规要求你对这类流量全部加密。幸运的是，Kubespray [最近支持了用 WireGuard 配置 Calico](https://github.com/kubernetes-sigs/kubespray/pull/7638)。不展开细节的话，WireGuard 可以理解成一种节点到节点的 VPN，说是「打了兴奋剂的 IPsec」也不为过：同等的安全保障，零麻烦。

## 创建一个拉平的 Rook 集群

既然你在创建的是一个拉平的 Kubernetes 集群，就不能用 Container Storage Interface（CSI）来对接这三个 region 提供的存储——也就是动态挂载的虚拟磁盘。虚拟磁盘不会在 region 之间同步，这意味着丢掉一个 region 就会丢掉该 region 上 PersistentVolume 里的全部数据——这离我们的目标差得远。

幸运的是，[Rook 这个 CNCF 项目](https://elastisys.com/elastisys-engineering-how-to-set-up-rook-with-ceph-on-kubernetes/)可以用挂在 VM 上的磁盘，构建一个 Kubernetes 原生的存储集群。底层上，Rook 使用一个久经考验的存储方案 Ceph，由它负责数据映射与复制。事实上，你可以很轻松地创建一个拉平的存储集群：Rook 理解 Kubernetes 节点的拓扑标签，并据此配置所谓的 Ceph CRUSH map，确保数据跨数据中心复制。

通过配置合适的 toleration，你可以保证有一个 Ceph Mon 运行在仲裁 region 上，这样即使一个数据中心整站挂掉，Ceph Mon 仍能维持 quorum。没有 Mon quorum，真正存储数据的组件 Ceph OSD 将不被允许执行写操作，从而避免脑裂和巨量数据丢失。

> 💡 **译注**：为什么非要第三个站点？Ceph Mon 靠多数派（quorum）决定谁是主，两个站点一旦断联，两边各有一票，谁也凑不出多数，系统要么停写要么脑裂。第三个站点不需要存数据、不需要大机器，只要能在两个数据站点之间投出决定性的第三票，成本很低但价值极大——这也是「仲裁」这个词的字面意思。

## 把流量送进集群

最后的挑战是把流量送进集群，并且只路由到健康的 region。幸运的是，带健康检查的 DNS 服务有很多。这类服务提供一条动态 DNS 记录，只指向通过了健康检查的 IP 地址。如果你在用 [Ingress controller](https://kubernetes.io/docs/concepts/services-networking/ingress-controllers/)——大多数（所有？）Kubernetes 集群都在用——只要把健康检查指向 Ingress controller 的 healthz 端点就行。再配合较低的 DNS TTL，你的应用用户——无论是浏览器还是 App——都会被导向健康的 region。

DNS 服务你可以自由选择美资或欧盟实体。DNS 服务只能看到解析请求的 DNS 服务器 IP 和正在被解析的域名。因此，不会有任何个人数据——甚至包括应用用户的 IP 地址（它[已被裁定为个人数据](https://curia.europa.eu/juris/document/document.jsf?text=&docid=184668&pageIndex=0&doclang=en&mode=lst&dir=&occ=first&part=1&cid=1116945)）——被 DNS 服务处理。

如果你想对 Kubernetes 开发者格外友善一点——你总归是希望他们给你发 hugops 的吧？——可以考虑给他们一条 DNS 记录而不是 IP 地址来访问 Kubernetes API。这样你就能用同一个带健康检查的 DNS 服务，把 region 故障对开发者隐藏起来。

整条链路串起来是这样：

{{< figure src="/images/posts/cncf/149-redundancy-across-data-centers-with-kubernetes-wireguard-and-rook/01-traffic-storage-path.svg" caption="入口侧靠健康检查 DNS 只解析健康 region 的 Ingress IP；存储侧靠 Rook 读取 topology 标签配置 CRUSH map，让副本跨 region 落盘。" >}}

## 听起来很简单！这就完事了？

**用瑞典人的话说：「nja」（是，也不是）。** 你的集群有需求量的两倍容量吗？所有应用都正确配置了合适的 PodTopologySpreadConstraints 吗？所有 Deployment 和 StatefulSet 都配了足够的副本吗？故障切换足够快吗？

回答这些问题不是做一遍清单就能完事的，韧性应该被定期测试。这样当故障真的发生时，你不会被意料之外的失效模式咬一口，而是提前发现缺口并按需补上。

举个例子，我们有个应用用了副本数为 1 的 StatefulSet，当时认为足够了，因为该应用能容忍故障切换期间几分钟的停机。当我们人为让承载这个 StatefulSet 唯一 Pod 的 region 发生故障时，我们惊讶地发现 Kubernetes 并没有把 Pod 重新调度到健康 region，我们必须手动删除这个 Pod。实际上，我们撞上了 Kubernetes 一个[有意为之的特性](https://github.com/kubernetes/enhancements/pull/1863)：它被设计成谨慎对待 StatefulSet。幸运的是，我们是在故障演练中发现的，解决办法也很简单：把副本数设为 2。

这一点太重要了，我要再写一遍：**韧性必须定期测试。**

---

## 总结

- **可用区不是免费的抽象**：公有云的 region / AZ 体系背后是拉平的私网、区域级磁盘和区域负载均衡。换到只分 region 的环境，这三样都得自己用开源组件拼出来。
- **三站点是仲裁的最小配置**：Region 3 不需要跑负载，只承载 Ceph Mon，用很小的成本换取 quorum 的存活能力，避免脑裂导致的写冲突与数据丢失。
- **不要用云盘跨机房**：CSI 动态盘绑定在单个可用区 / region，不做跨域复制；要跨机房一致性就得上 Rook / Ceph 这种能理解 topology 的分布式存储。
- **加密与调度是两件容易被忽略的事**：Calico + WireGuard 解决不可信网络上的集群内加密，topology 标签 + PodTopologySpreadConstraints 解决副本落点，缺一个都不算跨机房高可用。
- **最常踩的坑是「以为它会自动恢复」**：StatefulSet 副本为 1 时，Pod 所属节点 / region 失联并不会触发自动重建，这是 Kubernetes 的刻意设计，只能靠提高副本数或演练时暴露出来。
- **一句话**：跨数据中心韧性是一组可验证的假设，没做过故障演练的方案只是纸面上的高可用。
