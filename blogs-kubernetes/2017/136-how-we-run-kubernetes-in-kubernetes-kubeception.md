# 我们如何在 Kubernetes 里运行 Kubernetes，也就是 Kubeception

> 原文标题：How we run Kubernetes in Kubernetes aka Kubeception
> 原文链接：https://kubernetes.io/blog/2017/01/how-we-run-kubernetes-in-kubernetes-kubeception/
> 发布日期：2017-01-20
> 原文作者：Hector Fernandez、Puja Abbassi（Giant Swarm）

---

## 核心要点

- Giant Swarm 把基础设施底座从 fleet（systemd 单元 + 分布式 init）换成 Kubernetes，形成两层嵌套：外层 Giantnetes 集群负责调度内层「用户 Kubernetes 集群」。
- 内层集群不是 namespace，而是用 KVM + qemu 启动 CoreOS Container Linux 虚拟机当作节点，因此能给用户完整的特权访问与防火墙分区能力。
- 物理机由自研引导工具 Mayu 引导；Giantnetes 组件自托管（kubelet 按 manifests 目录拉起），这是第一层 Kubeception；Pod 里跑 VM 承载内层集群，是第二层。
- 网络分两级：Giantnetes 用 Calico；内层用 flannel client 在 VM 之间建网桥，VM 内部再跑 Calico BGP 连接各节点，从而复用 NetworkPolicy 做隔离。
- 每个集群一套 PKI 后端，由 Vault 按服务按需签发不同证书并定期轮转，避免单个组件被攻破后波及整个集群。
- 当时仍是早期阶段，roadmap 包括透明升级、动态重配与伸缩、把内层集群做成 Third Party Resource 交给自定义 controller 管理（类似 Operator），并计划开源。

## 导读

这篇文章回答一个听起来很怪的问题：为什么要在 Kubernetes 集群里再跑一批 Kubernetes 集群？Giant Swarm 的答案是多租户——单一集群的 namespace 隔离满足不了「给用户完整特权访问」和「合规要求的防火墙分区」这两件事，于是他们把每个客户的集群做成一个由虚拟机组成的独立单元，再由外层集群统一调度与自动化运维。文章完整交代了两层嵌套的引导链、网络方案、证书体系与对外入口，也点出了这种做法的代价：需要自己补的大量工具与监控。读完你能看清「嵌套式多租户」在 2017 年是什么形态，以及它和今天常见的 namespace 隔离、虚拟控制平面之间的取舍关系。

---

[Giant Swarm](https://giantswarm.io/) 的容器基础设施最初的定位，是给开发者提供一种简单部署容器化微服务的方式。我们的第一代方案大量使用 [fleet](https://github.com/coreos/fleet) 作为基础设施组件的基础层，也用它来调度用户容器。

为了给用户提供更强大的容器管理方式，我们在 2016 年初把 Kubernetes 引入了技术栈。不过，由于我们需要一种快速灵活的方式来弹性地创建和管理不同用户的 Kubernetes 集群，我们保留了底层的 fleet 层。

由于我们坚持把所有底层基础设施组件都跑在容器里，fleet 给了我们灵活性：用 systemd unit 文件以声明式方式定义基础设施组件。我们自研的部署工具让我们无需命令式的配置管理工具，就能部署和管理基础设施。

然而，fleet 只是一个分布式 init 系统，不是完整的调度与编排系统。除了我们在工具上要做的许多工作之外，它在节点之间的通信、reconcile 循环以及稳定性方面都需要我们做大量改进。与此同时，Kubernetes 使用量的上升也能保证问题被更快地发现和修复。

考虑到我们在用户侧引入 Kubernetes 的良好经验，以及 [rktnetes](https://kubernetes.io/blog/2016/07/rktnetes-brings-rkt-container-engine-to-Kubernetes) 和 [stackanetes](https://github.com/stackanetes/stackanetes) 等近期进展，我们觉得是时候把基础层也迁到 Kubernetes 上了。

**为什么要在 Kubernetes 里跑 Kubernetes**

你可能会问：为什么会有人想在 Kubernetes 集群里跑多个 Kubernetes 集群？我们疯了吗？答案是高级多租户用例，以及这类场景的可运维性与自动化。

Kubernetes 自带一套不断增长的、面向多租户用例的特性。然而我们的目标是为用户提供一个完全托管的 Kubernetes，并且在使用体验上与他们用任何原生的 Kubernetes 环境相比没有任何功能限制，包括对节点的特权访问。更进一步说，在较大的企业场景中，一个 Kubernetes 集群加上它内建的隔离机制，往往不足以满足合规与安全要求。更高级的（带防火墙的）分区或者分层安全概念，很难用单套安装来复刻。而在 namespace 隔离的前提下，无论特权访问还是防火墙分区，都几乎无法在不绕过安全措施的情况下实现。

当然，你完全可以去搭多个完全独立（并且互相联邦）的 Kubernetes 安装。但把这些集群的部署与管理自动化，需要额外的工具和复杂的监控设置。此外，我们希望能按需创建和销毁集群、扩缩容、升级、跟踪哪些集群可用，并能灵活地把集群分配给组织和团队。实际上，这套设置还可以与一个 federation control plane 结合，通过一个 API 端点把部署联邦到各个集群上去。

而且，如果能为这件事配一个 API 和前端，岂不是很好？

**走进 Giantnetes**

基于以上需求，我们开始构建所谓的 Giantnetes——如果你喜欢电影梗，也可以叫它 Kubeception。用最基础的抽象来说，它是一个外层 Kubernetes 集群（也就是真正的 Giantnetes），用来运行和管理多个完全隔离的用户 Kubernetes 集群。

物理机通过我们基于 CoreOS Container Linux 的引导工具 [Mayu](https://github.com/giantswarm/mayu) 完成引导。Giantnetes 的组件本身是自托管的，也就是说由一个 kubelet 负责自动引导 manifests 目录里的那些组件。你可以把这称作第一层 Kubeception。

一旦 Giantnetes 集群运行起来，我们就用它来调度用户的 Kubernetes 集群，以及我们用来管理和保护这些集群的工具。

我们选择 Calico 作为 Giantnetes 的网络插件，以确保跑在 Giantnetes 之上的所有应用的安全性、隔离性以及合适的性能。

接下来，为了创建内层 Kubernetes 集群，我们会启动几个 Pod，由它们配置网络网桥、生成证书和 token，并为未来的集群启动虚拟机。为此，我们使用 KVM 和 qemu 这类轻量技术来供给 CoreOS Container Linux VM，它们将成为内层 Kubernetes 集群的节点。你可以把这称作第二层 Kubeception。

目前这意味着我们用 Docker 容器启动 Pod，再由这些容器用 KVM 和 qemu 启动 VM。不过我们正在研究用 [rkt qemu-kvm](https://github.com/coreos/rkt/blob/master/Documentation/running-kvm-stage1.md) 来做这件事，那样 Giantnetes 就会变成一套 rktnetes 部署。

内层 Kubernetes 集群的网络方案分为两级。它结合了 flannel 的 server/client 架构模型与 Calico BGP。flannel client 用来在每个虚拟化的内层 Kubernetes 集群的 VM 之间创建网络网桥；而 Calico 运行在虚拟机内部，用来连接不同的 Kubernetes 节点，为内层 Kubernetes 构建一张统一的网络。借助 Calico，我们在每个 Kubernetes 集群内部复刻了 Giantnetes 的网络方案，并提供了通过 Kubernetes network policy API 来保护和隔离工作负载的原语。

在安全方面，我们的目标是尽可能分离权限，并让一切可审计。目前这意味着我们用证书来保护对集群的访问，并加密构成集群的所有组件之间的通信（也就是 VM 到 VM、Kubernetes 组件之间、etcd master 到 Calico worker 等等）。为此我们为每个集群创建一个 PKI 后端，然后在 Vault 中按需为每个服务签发证书。每个组件都使用不同的证书，这样即使某个组件或节点被攻破，也不会暴露整个集群。我们还会定期轮转证书。

为了确保可以从外部访问每个内层 Kubernetes 集群的 API 与服务，我们在 Giantnetes 中运行一套多级 HAproxy ingress controller，把 Kubernetes 的 VM 连接到硬件负载均衡器上。

{{< figure src="/images/posts/kubernetes/136-how-we-run-kubernetes-in-kubernetes-kubeception/01-two-levels.svg" caption="自下而上四层：Mayu 引导物理机、kubelet 自托管外层 Giantnetes、Pod 里用 KVM/qemu 跑出 VM、VM 组成内层用户集群；隔离边界落在 VM 而不是 namespace。" >}}

**用 kubectl 查看 Giantnetes**

我们来看一个最小的 Giantnetes 部署示例。

> 说明：原文此节配有两张 `kubectl` 输出截图（分别对应外层 Giantnetes 与内层用户集群），抓取到的正文已不含图片，下面按原文文字转述。

在这个示例中，你能看到一个用户 Kubernetes 集群 `customera`，它以 VM 容器的形式运行在 Giantnetes 之上。目前我们用 Job 来做网络与证书的设置。

往用户集群里看，你会看到 DNS Pod 和一个 helloworld 在运行。

这些用户集群中的每一个都可以被独立调度和使用，可以按需创建和销毁。

**结语**

总结一下，我们展示了 Kubernetes 如何不仅能轻松自托管，还能灵活地调度大量内层 Kubernetes 集群，同时保证更高的隔离性与安全性。这套设置中的一个亮点是安装过程的可组合性与自动化，以及 Kubernetes 组件之间健壮的协同。这让我们可以按需创建、销毁和重新调度集群，而不影响用户，也不牺牲基础设施的安全性。它还让我们只通过在建集群时改几个参数，就能创建不同规模、不同配置甚至不同版本的集群。

这套设置仍处于早期阶段，我们的路线图计划在很多方面做改进，例如透明升级、集群的动态重配置与伸缩、性能优化，以及（更进一步的）安全性。此外，我们期待利用不断进步的 Kubernetes 运维工具和即将到来的特性（如 Init Containers、Scheduled Jobs、Pod 与 Node 的 affinity / anti-affinity 等）来改进我们的方案。

最重要的是，我们正在把内层 Kubernetes 集群做成一种 Third Party Resource，从而由一个自定义 controller 来管理。结果会很像 [CoreOS 提出的 Operator 概念](https://coreos.com/blog/introducing-operators.html)。而为了让整个社区都能从这个项目中受益，我们将在不久的将来把它开源。

> 💡 **译注**：为什么这一层非要用「VM 里再跑一个 Kubernetes」，而不是简单地在同一个集群里多开几个 namespace？因为隔离强度决定了你能给用户什么权限。namespace 是逻辑边界，同一节点上的内核、kubelet、容器运行时都是共享的；一旦用户需要 privileged 容器或自定义节点配置，逻辑边界就不成立了。把每个租户的集群放进各自的 VM，等于把隔离下沉到 hypervisor，代价是多一层调度（VM 也是 Pod）和更复杂的网络与证书管理——这正是文章中大量篇幅在讲网络与 PKI 的原因。

## 总结

- 「Kubeception」的价值不在好玩，而在隔离等级：VM 级边界让「托管但无功能删减」的承诺成立，namespace 级的共享内核做不到这一点。
- 两层嵌套的关键是引导链的可自动化：Mayu → kubelet 自托管外层组件 → Job 配置网络与证书 → KVM/qemu 拉起内层节点，每一步都可声明、可复现。
- 网络与证书是这类架构真正的工作量所在：flannel 管 VM 之间的连通，Calico 管 VM 内部的策略，Vault 按服务签发不同证书并轮转。
- 代价同样明确：多一层虚拟化就有性能与运维成本，透明升级、动态伸缩这些能力得自己做，文章也把这一点列进了 roadmap。
- 后来的演进方向是把内层集群变成 Third Party Resource 交给自定义 controller（即 Operator 思路）——这是从「脚本编排集群」走向「用 API 声明集群」的分水岭。
