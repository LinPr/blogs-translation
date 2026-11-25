# 在 Kubernetes 中简化多集群

> 原文标题：Simplifying multi-clusters in Kubernetes
> 原文链接：https://www.cncf.io/blog/2021/04/12/simplifying-multi-clusters-in-kubernetes/
> 发布日期：2021-04-12
> 原文作者：Gianluca Arbezzano、Alex Palesandro

---

## 核心要点

- 多集群拓扑天然要解决两件事：控制面之间的**同步**，以及让服务跨集群可达的**互联**；现有项目大多只解决其中一半。
- KubeFed 走「专用 API Server」路线，GitOps（FluxCD / Fleet / ArgoCD）走「用 Git 当控制面」路线，两者的共同短板是**Pod 放置是静态的**，无法跨集群迁移或突发扩容。
- Virtual Kubelet 路线（Admiralty、Tensile-kube、Liqo）把远端集群映射成本地的一个虚拟节点，因此能复用原生调度器，实现动态放置与去中心化治理。
- 网络互联分两类：CNI 自带（Cilium ClusterMesh，强依赖 Cilium）与 CNI 无关（Submariner 基于 broker、Skupper 做 L7 命名空间级、Istio / Linkerd 用 sidecar 代理）。
- Liqo 把虚拟节点与自建网络织构（Wireguard overlay + 双层 NAT）组合起来，实现**CNI 无关**的多集群服务与重叠 IP 支持；0.2 是最新版本，0.3 计划 2021 年 7 月中发布，将支持 3 个以上集群与 EKS。
- 现状边界：Liqo 目前还不支持对远端集群资源的细粒度权限控制，也不支持超过 2 个集群（in progress）。

## 导读

组织里的 Kubernetes 集群越来越多，原因各不相同：扩展性、地域约束、多云策略。这篇文章是 CNCF Turin Meetup 上一次分享的整理版，先给出一份多集群方案的分类学（控制面 vs 网络互联），再用两张对比表把 Liqo、Admiralty、Kubefed、ArgoCD、Cilium、Submariner、Istio 等方案摆在一起比。核心结论是：静态放置的方案不够用，而把「虚拟节点 + 自建网络」组合起来，才能做到对一个集群管理员而言「加一个集群 = 一步操作」。读完你能判断自己该选哪一类方案，以及 Liqo 这类整合式方案在哪些地方还不成熟。

---

Kubernetes 集群在组织内部的数量与规模都在增长。这种扩散有多种原因：扩展性问题、地理约束、多云策略等等。遗憾的是，现有多集群方案在 Pod 放置、集群搭建、以及对新 API 的兼容性上都有明显局限；而且它们往往需要大量手工配置。

在第一次 CNCF Turin Meetup 上，Alex 与 Mattia 讨论了多集群管理问题，指出了现有方案的局限。他们讨论了克服这些局限的可行技术选择，并给出了一个可能的实现——Liqo，一个通过透明地聚合多个现有集群，动态创建一个「大集群」的项目。演讲最后，他们演示了 [Liqo](https://liqo.io/) 在 cloud-bursting 场景下的实际效果。

**—**

**引言 —— 多集群的好处与坏处**

Kubernetes 集群在数据中心里已经普及，跨地域部署也已是现实。容器「革命」之后，Kubernetes 成为近几年基础设施管理的事实标准。一方面，K8s 的普及建立在云上：越来越多的厂商在构建并以服务形式交付托管集群。另一方面，K8s 在本地部署同样流行——丰富的生态缩短了它与公有云之间的「目录」距离。此外，边缘场景也在变热：越来越多的项目致力于把 Kubernetes 带到轻量、地理分散的基础设施上 [1]。

尽管增加了复杂度，无处不在的多集群拓扑也带来了新的可能性。这种潜力超出了迄今探索的「在多个集群上做简单静态应用编排」。事实上，多集群拓扑可用于跨多个位置编排应用，并统一对基础设施的访问。其中一点尤其令人兴奋：把应用从一个集群透明、快速地迁移到另一个集群。在集群故障、关键基础设施维护、扩容或放置优化时，迁移工作负载都很实用。

**一份不完整的分类**

多集群拓扑主要带来两类挑战：

1. 它们需要集群控制面之间的某种**同步**。
2. 它们需要某种**互联**，让服务在不同集群中都可达。

许多项目都在解决多集群问题，这里我们总结最常见的几类方案。

**多集群控制面**

**专用 API Server**

官方的 Kubernetes Cluster Federation（又称 KubeFed）[2] 是这类方案的一个例子，它「允许你通过托管集群中的一组 API 协调多个 Kubernetes 集群的配置」[2]。为此，KubeFed 扩展了传统 Kubernetes API，引入新语义来表达某个部署应该选中哪些集群（通过「Overrides」与「Cluster Selectors」）。

**GitOps**

GitOps 是一套成熟的框架，用于编排 CI/CD 工作流。其基本思路是把 git 仓库当作应用部署的单一事实来源，并据此更新集群中对应的对象。面对多集群拓扑，GitOps 可以充当一个基础的多集群控制面。这里可以提到 [FluxCD](https://fluxcd.io/)、[Fleet](https://rancher.com/docs/rancher/v2.x/en/deploy-across-clusters/fleet/)、[ArgoCD](https://argoproj.github.io/argo-cd/) 等 GitOps 工具。

在这种场景下，应用会按目标集群代入正确的值做模板化，然后部署到目标集群。这个方法配合合适的网络互联工具，可以让你在不处理额外 API 复杂度的前提下获得多集群编排。

但是，GitOps 方案缺少跨多集群拓扑的动态 Pod 放置。它们不支持任何主动的灾难恢复策略，也不支持跨集群突发扩容。特别是，无法在出现意外故障或需要快速应对未预料的负载峰值时，自动跨集群迁移工作负载。

**基于 Virtual Kubelet 的方案**

[*Virtual Kubelet（VK）*](https://github.com/virtual-kubelet/virtual-kubelet) 是一个「[Kubernetes kubelet](https://kubernetes.io/docs/reference/generated/kubelet/) 实现，它伪装成 kubelet 把 Kubernetes 连接到其它 API」[3]。早期的 VK 实现把远程服务建模为集群中的一个节点，作为占位符，从而把无服务器计算引入 Kubernetes 集群。后来，VK 在多集群语境下流行起来：VK provider 可以把远端集群映射为本地集群的一个节点。包括 Admiralty、Tensile-kube 和 Liqo 在内的多个项目都采用这种做法。

相比专用 API Server，这种做法有几个优势。第一，它无需额外 API 就能引入多集群，且对应用透明。第二，它把远端集群的资源灵活地纳入调度器的可用资源之中：用户可以像调度本地 Pod 一样把 Pod 调度到远端集群。第三，它实现了去中心化治理。更准确地说，要调度 Pod 以及其它支持多归属的 K8s 对象，VK 可能并不需要远端集群上的特权访问。

> 💡 **译注**：为什么「把远端集群伪装成一个节点」就能换来动态放置？因为 scheduler 的决策依据只有节点的可分配资源与约束条件——它并不知道、也不关心节点背后是一台真机器还是一个 provider 的转接。VK 只要如实上报远端剩余 CPU/内存并承接 Pod 的创建请求，Pod 就会被正常绑定、正常上报状态。反过来，KubeFed 那种「用新 API 表达集群选择」的路线，等于要求调度过程绕开原生调度器，于是动态迁移、按实时负载选择集群这些能力都必须由上层重新实现一遍——这正是表 1 里 Seamless Scheduling 一栏 GitOps 与 KubeFed 全为 No 的根因。

**网络互联工具**

网络互联是多集群拓扑的第二个重要方面。Pod 应当能与其他集群的 Pod 和 Service 无缝通信。集群间连通性可以由 **CNI**（负责集群连通性的组件）的扩展提供，也可以由**专用工具**提供。

互联工具的关键设计选择主要涉及三个方面：(1) 与不同集群配置的互操作性；(2) 其它集群所用网络参数之间的兼容性；(3) 如何处理在所有集群上都暴露的服务。

下图是这份分类学的全景：

{{< figure src="/images/posts/cncf/119-simplifying-multi-clusters-in-kubernetes/01-taxonomy.svg"
    caption="多集群方案分两条正交的轴：控制面怎么同步（专用 API Server / GitOps / 虚拟节点），网络怎么互通（CNI 扩展 / 专用互联工具 / 服务网格）。" >}}

**由 CNI 提供的互联**

[**CiliumMesh**](https://docs.cilium.io/en/v1.9/concepts/clustermesh/) 是实现多集群互联的 CNI 的一个例子。更准确地说，CiliumMesh 扩展了流行的 Cilium CNI 的能力，把不同集群上的多个 Cilium 实例「联邦」起来（ClusterMesh）。Cilium 支持通过隧道或直连路由在大量 Kubernetes 集群之间做 Pod IP 路由，无需任何网关或代理。此外，它借助标准 Kubernetes Service 与 coredns 提供透明的服务发现。

CiliumMesh 这类方案的主要缺点是严格依赖某个特定 CNI，也就是 Cilium——两个集群都必须采用它。

**与 CNI 无关的互联**

[**Submariner**](https://submariner.io/) 在不同 Kubernetes 集群的 Pod 与 Service 之间提供直接网络连通，无论本地还是云上。Submariner 完全开源，设计上不依赖网络插件（CNI）。它采用以 broker 为中心的架构：broker 收集集群配置信息，并把要使用的参数回传。

Submariner 不支持端点分散在多个集群的服务（multi-cluster services）。作为替代，它提供一种更直接的方式来发现远端服务——后端 Pod 全部位于同一处。

[**Skupper**](https://skupper.io/) 是一个七层服务多集群互联方案。Skupper 通过定义一套临时虚拟网络底座，实现跨 Kubernetes 集群的安全通信。与 Submariner 和 Cilium 不同，Skupper 不做集群级互联，只对特定的一组 namespace 生效。Skupper 在暴露到 Skupper 网络的 namespace 内实现多集群服务。当一个 Service 被暴露时，Skupper 会创建特定的端点，使其在整个集群中可用。

**服务网格**

服务网格框架是专用的基础设施层，用于简化微服务应用的管理与配置。服务网格引入 sidecar 容器作为代理，提供多项能力（比如双向 TLS 的安全连接、熔断、金丝雀发布）。

一些最流行的服务网格架构（[Istio](https://istio.io/)、[Linkerd](https://linkerd.io/)）有多集群支持，以承载多集群微服务应用。不同集群之间的互联通过专用代理把流量从一个集群的网格路由到另一个集群。类似地，Istio 和 Linkerd 可以跨集群建立临时双向 TLS 隧道，并提供跨集群暴露服务的原语，从而支持跨集群流量切分等能力。

总体而言，服务网格框架里的多集群支持提供的能力很广；但要搭起这套拓扑，需要许多步骤和若干新的专用 API 来配置。

**聚焦 Liqo**

上述各类方案都有若干局限。第一，其中许多（Kubefed 与 GitOps）的 Pod 放置是静态的，做不到细粒度的集群优化。第二，这些项目只处理网络或控制面之一，因此需要第三方工具来处理互联。总体而言，这种割裂的做法使得「快速把集群插入或移出既有拓扑」无法实现。例如，稍后我们会讨论，Liqo 的整合式做法能实现 CNI 无关的多集群服务支持——服务端点会以正确的 IP 地址加入 K8s（即考虑 NAT 规则与网络拓扑）。

Liqo 背后的想法是：让多集群拓扑成为集群管理员的一步操作。这是通过组合「基于 virtual-kubelet 的多集群控制面」与「不依赖 CNI / IP 配置的专用网络织构」实现的。简而言之，Liqo 提供对集群的统一访问，让 Kubernetes 用户不必事先了解多集群拓扑。Kubernetes 管理员可以通过增删集群来改变拓扑，既不影响用户，也可能不影响正在运行的工作负载。

一方面，动态性意味着可以在运行中增减「peering」到拓扑中的集群。另一方面，Liqo 通过专用的 virtual-kubelet provider 实现 Pod offloading 与多集群服务，从而对应用保持透明。

{{< figure src="/images/posts/cncf/119-simplifying-multi-clusters-in-kubernetes/02-liqo.svg"
    caption="Liqo 把两条轴合并成一条链：用户在集群 A 提交 Deployment，Liqo 以虚拟节点参与调度，gateway 用 Wireguard 把流量送到集群 B 的实际 Pod。" >}}

Liqo 与其它项目的主要差异见表 1 与表 2。

**表 1 —— 控制面多集群项目对比**

|  |  |  |  |  |  |  |  |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Criteria** | **Liqo** | **Admiralty** | **Tensile-Kube** | **Kubefed** | **ArgoCD** | **Fleet** | **FluxCD** |
| **Seamless Scheduling** | Yes | Yes | Yes | No | No | No | No |
| **Support for Decentralized Governance** | Yes | Yes | Yes | No | Yes | Yes | Yes |
| **No Need for application extra APIs** | Yes | Yes | Yes | No | No | No | No |
| **Dynamic Cluster Discovery** | Yes | No | No | No, using Kubefed CLI | No | No | No |

**表 2 —— 网络互联项目对比**

|  |  |  |  |  |  |  |
| --- | --- | --- | --- | --- | --- | --- |
| **Criteria** | **Liqo** | **Cilium ClusterMesh** | **Submariner** | **Skupper** | **Istio Multi-Cluster** | **Linkerd Multi-cluster** |
| **Architecture** | Overlay Network and Gateway | Node to Node traffic | Overlay Network and Gateway | L7 Virtual Network | Gateway-based | Gateway-based |
| **Interconnection Set-Up** | Peer-To-Peer, Automatic | Manual | Broker-based, Manual | Manual | Manual | Manual |
| **Secure Tunnel Technology** | Wireguard | IPSec, Wireguard | IPSec (Strongswan, Libreswan), Wireguard | TLS | TLS | TLS |
| **CNI Agnostic** | Yes | No | Yes | Yes | Yes | Yes |
| **Multi-cluster Services（东西向）** | Yes | Yes | Limited | Yes | Yes, with traffic management | Yes, with traffic splitting |
| **Seamless Cluster Extension** | Yes | Yes | Yes | No | No | No |
| **Seamless Support for Overlapped IPs** | Yes | Yes | No, it relies on global IPs networking | Yes | Yes | Yes |
| **Support for more than 2 clusters** | In Progress | Yes | Yes | Yes | Yes | Yes |

**Liqo 的主要能力**

**Liqo 的发现与 peering**

Liqo 实现了在一步之内把集群发现并 peer 到另一个集群的机制。发现依赖 DNS SRV 记录（类似 SIP）、局域网 mDNS，以及作为兜底的手工录入。当发现新集群时，集群之间会建立一条管理性的互联，称为 peering，这个过程模仿了不同互联网运营商之间的互联流程。peering 依赖点对点协议，让两个集群交换参数，从而确定安全的网络配置。

**Liqo 的网络织构**

Liqo 网络的基本准则是保持单集群网络的基本行为。具体来说，重点是保留直接的 Pod 到 Pod 流量，从用户视角实现透明扩展。被发现有服务端点的 Pod，即使位于另一个集群，或者其地址与「本地」集群的 Pod 地址空间冲突，也仍然可以被访问。

在底层，集群互联通过 overlay 网络建立，把流量路由到远端集群。Liqo 借助一个「gateway」Pod，用 Wireguard 连接到远端 peer。这种架构避免了像 CiliumMesh 那样要求参与集群的所有节点都能从对端集群完全可达。此外，Liqo 还通过双层 NAT 处理可能重叠的 Pod IP 地址。

Liqo 基本不依赖所连接集群的 CNI，也不依赖兼容的 POD CIDR。CNI 可以各自独立选择；而且 Liqo 还支持托管集群（即 AKS、GKE）及其网络架构。

**Liqo 的资源共享**

peering 完成后，集群里会新增一个节点。这个虚拟节点描述另一个集群可供调度的 **CPU 与内存**数量。原生 Kubernetes 调度器可以直接把 Pod 分配到该节点上。peering 过程定义了节点的规格，事实上引入了去中心化治理的可能。集群管理员可以调整暴露给其它集群的资源数量。

使用 Liqo 时，用户面对的 Kubernetes 不会被破坏。例如，当用户在带 Liqo 标签的 namespace 中部署应用时，该 namespace 的内容会反映到另一个集群的孪生 namespace 中。更准确地说，在「孪生」namespace 内，多数 k8s 对象会被复制到远端。这使得 Pod 可以透明地在远端执行，并访问其配置对象。

这对 service reflection 尤其有意义，它实现了「东西向」的多集群服务。Pod 可以访问多集群拓扑中任意位置的服务。在底层，服务端点由 Liqo VK 处理，构造时还会考虑 NAT 转换。

最后，Liqo 的 Pod offloading 能容忍 split-brain。当 Pod 被 offload 到远端集群时，它们会被包在一个 *replicaset* 对象里。这样即使与源集群的连接断开，被 offload 的 Pod 状态仍能在远端集群被正确协调。

**未来工作**

Liqo 最近发布了第二个大版本 0.2。下个版本（v0.3，预计 2021 年 7 月中）计划中的特性如下：

- **支持跨两个以上集群的部署**：Liqo 提出的无缝集群集成将覆盖更复杂的拓扑，让一个部署（例如微服务应用）能跨三个或更多集群运行。
- **支持 Amazon Elastic Kubernetes Service（EKS）**
- **支持对远端集群资源更细粒度的权限控制**：目前 Liqo 还不处理权限管理，无法限制被 offload 的工作负载在远端集群上的权限。

**结论**

随着集群数量上升，多集群拓扑会越来越流行。

Liqo 提出了一个有趣的思路来简化这个问题：它提供了一种创建虚拟集群抽象的方式，为你的多个集群提供统一且一致的视图，从而简化多集群拓扑的创建与管理。

参考文献：

[1] <https://www.infoq.com/articles/kubernetes-trends-and-challenges/>

[2] <https://github.com/kubernetes-sigs/kubefed>

[3] <https://github.com/virtual-kubelet/virtual-kubelet>

## 总结

- **先把问题拆成两半再选型**：控制面同步和网络互联是两个正交的维度。只解决一半的方案（GitOps 之于放置、Submariner 之于跨集群 Service）都必须靠第三方工具补齐另一半，运维面因此变宽。
- **静态放置是 GitOps 类方案的硬边界**：如果你的需求包含故障迁移、跨集群突发扩容这类「运行时决策」，模板化部署再配合 Git 是做不到的，必须引入能参与调度的控制面（VK 类）。
- **VK 路线的代价与收益**：收益是复用原生调度器、对应用透明、无需远端特权；代价是把远端资源抽象成一个节点，粒度粗（只有 CPU/内存总量），且跨集群的对象语义要靠孪生 namespace 复制来维持。
- **重叠 IP 是选型的隐藏分水岭**：多集群里 Pod CIDR 撞车非常常见，Submariner 依赖全局唯一 IP 就无法处理，Liqo / Cilium 用 overlay + NAT 绕开。选型时务必确认这一条。
- **Liqo 0.2 的边界**：只支持两集群、缺少远端资源权限控制、与 EKS 的集成在 0.3 才来；把它用于生产前需要确认这三点是否影响你。
- 一句话：多集群的复杂度不在「连通」，而在「让调度器相信远端资源是自己的」。
