# 用 Chelsio T6 Unified Wire 网卡优化 Kubernetes 网络

> 原文标题：Optimizing Kubernetes Networking with Chelsio T6 Unified Wire Adapters
> 原文链接：https://www.cncf.io/blog/2024/10/08/optimizing-kubernetes-networking-with-chelsio-t6-unified-wire-adapters/
> 发布日期：2024-10-08
> 原文作者：Chelsio Communications

---

## 核心要点

- T6 网卡通过 SR-IOV 把 Virtual Function（VF）直通给 Pod，让容器绕过宿主网络栈直接读写硬件队列，绕开了 veth / iptables 这条软件路径的开销。
- 实测在 3 节点集群上跑到 **98 Gbps 线速**，宿主 CPU 占用仅 **35%**，省下的 CPU 可以直接超卖给容器。
- 组网用 CNI 插件拼装：Flannel 提供节点间 L3 IPv4 网络，Multus 让一个 Pod 挂多张网卡，SR-IOV CNI plugin 把 VF 插进 Pod。
- 协议卸载覆盖 iWARP、NVMe/TCP、NVMe-oF 以及 TLS/SSL、IPsec，存储与加密流量都不必挤占 CPU。
- 收益的边界在于：这是会员投稿的厂商宣传材料，性能数字来自厂商自己的测试报告，没有跨厂商对比，也没有给出业务侧的吞吐/延迟曲线。

## 导读

Kubernetes 的网络默认走软件栈：veth 对、网桥、iptables/eBPF 规则，每一跳都要消耗 CPU。当工作负载变成 AI 训练、分布式存储、高频数据分析这类吃带宽的场景时，这条软件路径本身就成了瓶颈。这篇文章讲的是另一种思路——把网卡能力直接暴露给 Pod：用 SR-IOV 切出 VF，用 CNI 插件把 VF 塞进容器网络命名空间，再让网卡用硬件卸载 iWARP、NVMe-oF、TLS 这些协议。读完你应该能判断：什么规模的集群值得为 SR-IOV 付出运维复杂度，以及 Flannel、Multus、SR-IOV CNI 三者在一条 Pod 创建链路上各自负责哪一段。

---

## 引言

随着 Kubernetes 持续改造云原生基础设施，高性能网络已成为容器化应用保持顺畅运行的关键。Chelsio T6 Unified Wire 网卡提供的先进网络能力，能够满足现代 Kubernetes 部署的需求，尤其是在处理数据密集型工作负载时。凭借 **SR-IOV**、硬件卸载，以及对 **iWARP**、**NVMe/TCP**、**NVMe-oF** 等多种协议的加速，T6 网卡让 Kubernetes 集群在保证性能的前提下高效扩展。

本文将探讨如何借助 **CNI 插件**把 Chelsio T6 网卡集成进 Kubernetes 环境，并说明这种灵活性如何改善各类应用的网络表现。

## T6 网卡为 Kubernetes 带来的关键收益

### 1. 通过 SR-IOV 获得性能提升

Chelsio T6 网卡支持 **单根 I/O 虚拟化（SR-IOV）**，可以把多个 **虚拟功能（Virtual Function，VF）** 暴露给 Kubernetes Pod，从而对网络硬件实现直接 I/O 访问。这带来低延迟、高吞吐的网络能力，对承载关键工作负载的 Kubernetes 集群至关重要。通过把网络任务卸载到硬件，T6 网卡降低了宿主 CPU 的负载，把更多资源留给容器化应用，从而提升其性能——在管理大批量数据时尤为明显。

借助 SR-IOV，T6 网卡让 Kubernetes 部署在不牺牲性能的情况下高效扩展，因此成为 **AI**、**分析**、**机器学习** 等高性能需求场景的理想选择。

> 💡 **译注**：为什么 SR-IOV 能省 CPU？默认的容器网络路径是「容器 → veth → 网桥 → 宿主机协议栈 → 网卡驱动」，每个数据包都要经过多次内存拷贝和内核协议栈处理，这些工作全落在宿主 CPU 上，且无法并行扩展。SR-IOV 的做法是让网卡硬件虚拟出多个 VF（每个 VF 有独立的队列和 PCI 地址），再把 VF 直接分配给 Pod。于是数据包从容器直达硬件队列，宿主内核完全不在路径上——省下的不只是拷贝开销，还有中断处理和软中断（softirq）的争抢。代价是 VF 数量受硬件限制，且 Pod 一旦绑定 VF 就失去了 kube-proxy 那套基于 iptables 的 Service 能力，需要额外方案补齐。

下图是从 Pod 到硬件的路径：

{{< figure src="/images/posts/cncf/960-optimizing-kubernetes-networking-with-chelsio-t6-unified-wire-adapters/01-datapath.svg"
    caption="SR-IOV CNI 把 VF 移进 Pod 的网络命名空间，此后收发都走 VF 的硬件队列，iWARP / NVMe-oF / TLS 的卸载在网卡上完成。" >}}

### 2. CNI 插件集成

Chelsio T6 网卡与 Kubernetes 的 **容器网络接口（Container Networking Interface，CNI）** 插件完全兼容，而 Pod 网络正是由这类插件管理的。在 T6 的测试环境中，使用 **Flannel** 与 **Multus** 作为 CNI 插件。这证明了 T6 网卡可以无缝集成进 Kubernetes，用于管理三层 IPv4 网络以及每个 Pod 的多网络配置。

**SR-IOV CNI 插件** 与 **SR-IOV Network Device Plugin** 用来把 Chelsio 的虚拟功能（VF）直接挂载到 Pod 上。这一集成让 Kubernetes 管理员既能获得高性能网络，又能保持网络配置的灵活性。有了这些插件，T6 网卡可以在多个 Kubernetes 节点之间提供接近线速的性能，保证 Pod 之间的高效通信。

下图说明这三个插件在一次 Pod 创建中各自的分工：

{{< figure src="/images/posts/cncf/960-optimizing-kubernetes-networking-with-chelsio-t6-unified-wire-adapters/02-cni-stack.svg"
    caption="Multus 是 meta-CNI：它按 NetworkAttachmentDefinition 依次调用 Flannel（默认网络）和 SR-IOV CNI（高性能网络），一个 Pod 因此同时拥有 eth0 与 net1。" >}}

### 3. 协议灵活性

Chelsio T6 网卡对多种网络协议提供硬件卸载，例如 **iWARP**、**NVMe/TCP** 与 **NVMe-oF**（NVMe over Fabrics）。这种灵活性让 T6 网卡适合网络需求多样的 Kubernetes 集群。

**NVMe/TCP** 与 **NVMe-oF** 为存储密集型应用提供高性能的数据传输能力，因此 T6 网卡适合那些要求快速可靠访问存储资源的环境。T6 网卡还支持 **TLS/SSL** 与 **IPsec** 卸载，在提升数据传输安全性的同时降低加解密带来的 CPU 消耗。这些卸载特性让 T6 网卡在需要安全且高速数据传输的环境中更具优势。

### 4. 使用场景：高性能工作负载

对于需要大吞吐量的工作负载，例如 **AI** 与 **机器学习** 应用，Chelsio T6 网卡能提供所需的性能。在测试中，T6 网卡达到了 **98 Gbps 线速吞吐**，而 CPU 资源占用仅为 **35%**。这为部署更多容器留出了充足的 CPU 余量，使 T6 网卡适合实时、数据驱动的 Kubernetes 环境。

除了提升网络性能，T6 网卡的卸载能力还显著降低了 CPU 利用率，让 Kubernetes 集群无需昂贵的 CPU 升级即可扩展。这使 T6 网卡成为高吞吐应用数据中心、或希望把网络、存储与计算整合到统一平台上的理想方案。

## 技术实操

在技术报告中描述的测试环境里，**CRI-O** 作为容器运行时，**Flannel** 提供节点间的三层 IPv4 网络。**Multus** 用来为每个 Pod 配置多个网络，从而支持更高级的网络配置。Chelsio T6 的 VF 通过 **SR-IOV CNI 插件** 分配给 Pod，在 3 节点 Kubernetes 集群上实现了接近线速的性能。

这套配置说明，Kubernetes 管理员可以很容易地在真实环境中部署 T6 网卡，利用 SR-IOV 提升性能与效率。

## 结论

Chelsio T6 网卡为 Kubernetes 提供了前沿的网络方案，借助 **SR-IOV** 与 **Flannel**、**Multus** 等 **CNI 插件**，实现高吞吐、低延迟的连接。协议卸载与加速（包括 **NVMe/TCP**、**NVMe-oF**、**iWARP**、**TLS/SSL** 与 **IPsec**）的组合，使 T6 网卡成为运行高性能、数据密集型应用的 Kubernetes 环境的上佳选择。

Chelsio T6 网卡具备平滑的扩展能力并支持多种网络协议，让 Kubernetes 集群能够轻松承载现代工作负载。

## 行动号召

想了解更多，可以查看关于 T6 在 Kubernetes 上性能表现的完整技术报告（[链接](https://www.chelsio.com/wp-content/uploads/resources/t6-kubernetes-linux.pdf)），或访问 [Chelsio Communications 官网](https://www.chelsio.com) 了解 T6 网卡如何改善你的 Kubernetes 部署。

---

## 总结

- **收益机制**：SR-IOV 把 VF 直通给 Pod，让数据面整体跳过宿主内核协议栈，CPU 从网络处理中解放出来；这是 98 Gbps / 35% CPU 这组数字的来源，而不是软件调优的结果。
- **组网方式**：Flannel 管节点间三层互通，Multus 负责「一个 Pod 多张网卡」，SR-IOV CNI 与 Network Device Plugin 负责把 VF 交给 Pod。三者是叠加关系，不是替代关系。
- **适用边界**：适合 AI 训练、分布式存储、数据分析这类真正吃满带宽的场景；普通 Web 服务用 SR-IOV 只会换来 VF 数量受限、Service 语义缺失和排障困难。
- **要注意的坑**：原文没有提 VF 数量上限、Pod 迁移时 VF 的回收、以及绑定 VF 后 kube-proxy 的 Service 负载均衡如何补充——这些恰是上生产前必须先回答的问题。
- **信息可信度**：文章是会员投稿，数字来自 Chelsio 自己的测试报告，没有第三方复现或横向对比，宜作为「能力上限」而非「典型收益」看待。
