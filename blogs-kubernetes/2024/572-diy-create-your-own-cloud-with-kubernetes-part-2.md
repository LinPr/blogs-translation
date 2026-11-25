# DIY：用 Kubernetes 打造你自己的云（第二部分）

> 原文标题：DIY: Create Your Own Cloud with Kubernetes (Part 2)
> 原文链接：https://kubernetes.io/blog/2024/04/05/diy-create-your-own-cloud-with-kubernetes-part-2/
> 发布日期：2024-04-05
> 原文作者：Andrei Kvapil (Ænix)

---

## 核心要点

- 容器不提供足够的隔离级别：逃逸容器沙箱的漏洞年年都有，而 Kubernetes 本身也不是为多租户设计的，所以云里隔离租户要靠**虚拟机**。
- KubeVirt 与 Kata Containers 路线不同：Kata 实现 CRI、把容器塞进虚拟机里跑，KubeVirt 则用 Kubernetes API 管理传统虚拟机，VM 就是 Pod 里的 QEMU 进程，热迁移等于换个容器。
- 虚拟机更适合用**块设备**而不是文件系统：少一层抽象、性能更好，而且多数情况下能拿到 `ReadWriteMany`，这是热迁移的前提。
- 存储选型上 Ænix 选了 LINSTOR：后端是久经考验的 LVM / ZFS，DRBD 复制快且开销小，通过 Piraeus 项目装进 Kubernetes。
- Kubernetes 网络要拆成四层看：节点网络、Pod 网络（CNI）、Service 网络、外部负载均衡；把虚拟机的 IP/MAC 固定住还需要 IPAM 与 Kubemacpool 之类的组件。
- 作者最终用 Kube-OVN 替代默认 CNI，因为它原生支持 VPC、保留 IP 的热迁移，并能与 Cilium 的 eBPF 服务网络配合；对外负载均衡则选 MetalLB 的 L2 模式。

## 导读

第一篇讲完了地基——裸金属上的 Talos 镜像与 FluxCD。这一篇要回答的是：一个只会跑容器的 Kubernetes，怎么变成能跑虚拟机的平台？作者先从「为什么必须是虚拟机」讲起（容器隔离不够硬，而 Kubernetes 天生不是多租户系统），然后对比 KubeVirt 与 Kata Containers 两种虚拟化路线的实现差异，接着分别深入虚拟机最依赖的两块地基：块存储与网络。存储部分解释了为什么块设备优于文件系统、外部存储与超融合各适合什么场景；网络部分把 Kubernetes 的网络拆成四层，逐层说明虚拟机在这四层里各自需要什么。读完你会明白，把 Kubernetes 变成 IaaS 的关键不在虚拟化本身，而在存储与网络的每一个细节。

---

继续我们这个「只用 Kubernetes 生态造自己的云」系列。在[上一篇文章](/blog/2024/04/05/diy-create-your-own-cloud-with-kubernetes-part-1/)里，我们讲了如何基于 Talos Linux 和 Flux CD 准备一套基础的 Kubernetes 发行版。这一篇我们会介绍 Kubernetes 里几种不同的虚拟化技术，并把在 Kubernetes 里运行虚拟机所需的一切准备好——主要是存储和网络。

我们会聊到 KubeVirt、LINSTOR 和 Kube-OVN 这些技术。

但首先，先解释一下为什么需要虚拟机，以及为什么不能干脆用 Docker 容器来造云？原因是容器提供的隔离级别不够。虽然情况一年比一年好，但我们仍然经常遇到能逃出容器沙箱、在系统里提权的漏洞。

另一方面，Kubernetes 最初并不是按多租户系统设计的，也就是说它的基本使用模式是：每个独立项目、每个开发团队都建一个自己的 Kubernetes 集群。

虚拟机是云环境里把租户彼此隔离开的主要手段。在虚拟机里，用户可以用管理员权限执行代码和程序，但这不会影响其他租户或环境本身。换句话说，虚拟机让你实现[硬多租户隔离](/docs/concepts/security/multi-tenancy/#isolation)，从而可以运行在租户之间互不信任的环境里。

## Kubernetes 里的虚拟化技术

有几种不同的技术把虚拟化带进 Kubernetes 世界：[KubeVirt](https://kubevirt.io/) 和 [Kata Containers](https://katacontainers.io/) 是最流行的两个。但你要知道它们的工作方式不同。

**Kata Containers** 实现的是 CRI（Container Runtime Interface），通过把标准容器跑在虚拟机里，为容器提供额外一层隔离。但它们仍然工作在同一个 Kubernetes 集群里。

**KubeVirt** 则允许你用 Kubernetes API 运行传统虚拟机。KubeVirt 的虚拟机是作为普通 Linux 进程跑在容器里的。换句话说，在 KubeVirt 里，容器是运行虚拟机（QEMU）进程的沙箱。KubeVirt 的虚拟机热迁移就是最直观的例子：需要迁移时，虚拟机从一个容器搬到另一个容器。

下图是一台 KubeVirt 虚拟机从 API 对象到落盘的运行路径，注意热迁移发生时换掉的是承载它的容器：

{{< figure src="/images/posts/kubernetes/572-diy-create-your-own-cloud-with-kubernetes-part-2/01-vm-stack.svg"
    caption="KubeVirt 的 VM 就是一个跑在 virt-launcher Pod 里的 QEMU 进程：迁移时换的是容器，卷则通过 CSI 以块设备形式直接挂给虚拟机。" >}}

还有一个替代项目 [Virtink](https://github.com/smartxworks/virtink)，它用 [Cloud-Hypervisor](https://github.com/cloud-hypervisor/cloud-hypervisor) 实现轻量虚拟化，最初的目标是用 Cluster API 运行虚拟的 Kubernetes 集群。

考虑到我们的目标，我们决定用 KubeVirt，因为它是这个领域最流行的项目。此外我们有丰富的经验，也已经给 KubeVirt 做过很多贡献。

KubeVirt [安装很简单](https://kubevirt.io/user-guide/operations/installation/)，并且开箱就能用 [containerDisk](https://kubevirt.io/user-guide/virtual_machines/disks_and_volumes/#containerdisk) 特性跑虚拟机——这让你可以把 VM 镜像直接当作 OCI 镜像，从容器镜像仓库里存储和分发。带 containerDisk 的虚拟机非常适合用来创建 Kubernetes worker 节点，以及其他不需要持久化状态的 VM。

要管理持久化数据，KubeVirt 提供了另一个工具：Containerized Data Importer（CDI）。它可以克隆 PVC，并用基础镜像的数据填充它们。如果你想为虚拟机自动供应持久卷，CDI 是必需的；它也是 KubeVirt CSI Driver 的前置条件，后者负责处理来自租户 Kubernetes 集群的持久卷声明。

但首先，你得决定数据存在哪、怎么存。

## 为 Kubernetes 上的虚拟机准备存储

随着 CSI（Container Storage Interface）的出现，一大批能与 Kubernetes 集成的存储技术变得可用。事实上 KubeVirt 完全利用了 CSI 接口，所以为虚拟化选存储，和给 Kubernetes 本身选存储非常接近。不过有一些细节需要留意：与通常使用标准文件系统的容器不同，**块设备对虚拟机来说效率更高**。

尽管 Kubernetes 里的 CSI 接口允许申请文件系统和块设备两种卷，但重要的是确认你的存储后端确实支持。

给虚拟机使用块设备可以省掉文件系统这层额外的抽象，因此性能更好，并且在大多数情况下能启用 *ReadWriteMany* 模式。这个模式允许多个节点并发访问同一个卷，而它正是 KubeVirt 里启用虚拟机热迁移的关键前提。

> 💡 **译注**：这里的因果关系容易被读反——不是因为用块设备所以性能好、顺带支持了热迁移，而是热迁移本身就要求同一个卷能同时被两个节点访问：源节点上的 QEMU 还在写，目标节点上的 QEMU 已经开始读，直到最后一轮内存同步完成。文件系统层的 `ReadWriteOnce` 语义根本表达不了这种并发，所以块设备加 `ReadWriteMany` 才是热迁移的物理前提。

存储系统可以是外部的，也可以是内部的（超融合基础设施的情形）。很多情况下使用外部存储会让整个系统更稳定，因为数据与计算节点分开存放。

下图把外部存储与超融合本地存储这两种布局并排放在一起：

{{< figure src="/images/posts/kubernetes/572-diy-create-your-own-cloud-with-kubernetes-part-2/02-storage.svg"
    caption="外部存储把数据放在计算节点之外，由厂商或独立团队运维；超融合则把本地盘做成软件定义存储，数据局部性更好但运维更复杂。" >}}

外部存储在企业系统里通常很受欢迎，因为这类存储往往由外部厂商提供，运维也由厂商负责。与 Kubernetes 的集成只需要在集群里装一个小组件——CSI driver，它负责在这个存储里供应卷，并把卷挂到 Kubernetes 运行的 Pod 上。不过这类存储方案也可以用纯开源技术实现，比较流行的方案之一是由 [democratic-csi](https://github.com/democratic-csi/democratic-csi) driver 驱动的 [TrueNAS](https://www.truenas.com/)。

另一方面，超融合系统通常用本地存储（当你不需要副本时）和软件定义存储来实现，这些存储往往直接装在 Kubernetes 里，例如 [Rook/Ceph](https://rook.io/)、[OpenEBS](https://openebs.io/)、[Longhorn](https://longhorn.io/)、[LINSTOR](https://linbit.com/linstor/) 等等。

超融合系统有它的优点，比如数据局部性：数据存在本地，访问就更快。但也有缺点，这类系统通常更难管理和维护。

在 Ænix，我们想提供一个开箱即用的方案，既不需要额外采购和配置外部存储，又在速度和资源利用率上最优。LINSTOR 就是这个方案。后端用的是 LVM 和 ZFS 这些久经考验、业界流行的技术，这让我们对数据的安全存放有信心；基于 DRBD 的复制速度极快，而且只消耗很少的计算资源。

要在 Kubernetes 里安装 LINSTOR，有 Piraeus 项目，它已经提供了可直接配合 KubeVirt 使用的块存储。

#### 注意：

如果你用的是我们[上一篇文章](/blog/2024/04/05/diy-create-your-own-cloud-with-kubernetes-part-1/)里描述的 Talos Linux，你需要提前启用必要的内核模块，并按[这份说明](https://github.com/piraeusdatastore/piraeus-operator/blob/v2/docs/how-to/talos.md)配置 piraeus。

## 为 Kubernetes 上的虚拟机准备网络

尽管接口看起来相似——都是 CNI——Kubernetes 里的网络架构实际上更复杂，通常由许多彼此没有直接联系的独立组件构成。事实上，你可以把 Kubernetes 的网络拆成下面四层。

下图把这四层自下而上叠在一起：

{{< figure src="/images/posts/kubernetes/572-diy-create-your-own-cloud-with-kubernetes-part-2/03-network-layers.svg"
    caption="Kubernetes 网络的四层：节点网络由数据中心提供，Pod 网络由 CNI 提供，Service 网络负责服务发现，最上面一层才轮到外部负载均衡把流量放进来。" >}}

> 💡 **译注**：为什么要把网络硬拆成四层？因为虚拟机同时出现在这四层里：它的网卡由 CNI 附着（第二层）、它的 IP 要在热迁移后保持不变（跨节点，第一层的地址空间）、它的业务要能通过 Service 被访问（第三层）、它对外还要有稳定 VIP（第四层）。搞混层次，就会出现「VM 能 ping 通但集群外访问不到」这类问题。

### 节点网络（数据中心网络）

节点之间互联所经过的网络。这个网络通常不由 Kubernetes 管理，但它很重要，因为没有它什么都跑不起来。实践中，裸金属基础设施通常不止一张这样的网络，比如一张做节点间通信，一张做存储复制，一张做对外访问，等等。

配置节点之间物理网络的互通超出了本文范围，因为大多数情况下 Kubernetes 利用的是已经存在的网络基础设施。

### Pod 网络

这是由你的 CNI 插件提供的网络。CNI 插件的任务是保证集群里所有容器与节点之间透明互通。大多数 CNI 插件实现的是一个扁平网络，从中为每个节点划分独立的 IP 地址段来使用。

实践中，你的集群可以有好几个 CNI 插件，由 [Multus](https://github.com/k8snetworkplumbingwg/multus-cni) 管理。这种做法在基于 KubeVirt 的虚拟化方案里很常见，比如 [Rancher](https://www.rancher.com/) 和 [OpenShift](https://www.redhat.com/en/technologies/cloud-computing/openshift/virtualization)。主 CNI 插件用来与 Kubernetes Service 集成，额外的 CNI 插件则用来实现私有网络（VPC）以及与你数据中心物理网络的对接。

[默认的 CNI 插件](https://github.com/containernetworking/plugins/tree/main/plugins)可以用来连接网桥或物理网卡。此外还有专门为更高性能设计的插件，比如 [macvtap-cni](https://github.com/kubevirt/macvtap-cni)。

在 Kubernetes 里运行虚拟机还有一个额外要考虑的方面：IPAM（IP 地址管理），尤其是对 Multus 提供的辅助网卡。这通常由你基础设施里运行的 DHCP 服务器来管理。此外，虚拟机的 MAC 地址分配可以由 [Kubemacpool](https://github.com/k8snetworkplumbingwg/kubemacpool) 管理。

不过在我们的平台里，我们决定走另一条路，完全依赖 [Kube-OVN](https://www.kube-ovn.io/)。这个 CNI 插件基于最初为 OpenStack 开发的 OVN（Open Virtual Network），为 Kubernetes 里的虚拟机提供了完整的网络方案：用自定义资源管理 IP 与 MAC 地址、支持在迁移时保留 IP 地址、并且能为租户之间的物理网络隔离创建 VPC。

在 Kube-OVN 里，你可以给整个 namespace 分配独立的子网，也可以通过 Multus 把它们作为额外的网络接口接入。

### Service 网络

除了 CNI 插件，Kubernetes 还有一个 Service 网络，主要用来做服务发现。与传统虚拟机不同，Kubernetes 原本是为运行地址随机的 Pod 而设计的，而 Service 网络提供了一个方便的抽象（稳定的 IP 地址与 DNS 名称），总能把流量导向正确的 Pod。同样的做法在云上的虚拟机里也很常用，尽管它们的 IP 通常是静态的。

Kubernetes 里 Service 网络的实现由 services network plugin 负责。标准实现叫 **kube-proxy**，多数集群都在用。但如今这个功能也可能由 CNI 插件一并提供，其中最先进的实现来自 [Cilium](https://cilium.io/)，它可以跑在 kube-proxy replacement 模式下。

Cilium 基于 eBPF 技术，可以高效地把 Linux 网络栈的活儿下推，从而比基于 iptables 的传统方式带来更好的性能与安全性。

实践中，Cilium 和 Kube-OVN 可以很轻松地[集成](https://kube-ovn.readthedocs.io/zh-cn/stable/en/advance/with-cilium/)起来，提供一个统一方案：既为虚拟机提供无缝的多租户网络，又提供高级网络策略和合并的 Service 网络能力。

### 外部流量负载均衡

到这一步，你已经具备在 Kubernetes 里运行虚拟机所需的一切了。但其实还有一件事：你仍然需要从集群外部访问你的服务，而外部负载均衡器能帮你组织这件事。

对裸金属 Kubernetes 集群来说，有几种负载均衡器可用：[MetalLB](https://metallb.universe.tf/)、[kube-vip](https://kube-vip.io/)、[LoxiLB](https://www.loxilb.io/)，另外 [Cilium](https://docs.cilium.io/en/latest/network/lb-ipam/) 和 [Kube-OVN](https://kube-ovn.readthedocs.io/zh-cn/latest/en/guide/loadbalancer-service/) 也提供内置实现。

外部负载均衡器的作用是提供一个对外可用的稳定地址，并把外部流量导向 Service 网络。Service 网络插件会像往常一样把它导向你的 Pod 和虚拟机。

多数情况下，在裸金属上搭负载均衡器的做法是：在集群内的节点上创建一个浮动 IP，然后用 ARP/NDP 或 BGP 协议对外宣告它。

在了解各种方案之后，我们认为 MetalLB 是最简单也最可靠的，尽管我们并不强制只用它。

另一个好处是，在 L2 模式下 MetalLB 的 speaker 会用 memberlist 协议持续发送存活检查，互相确认邻居状态。这让故障切换可以独立于 Kubernetes 控制面工作。

## 结语

关于 Kubernetes 里虚拟化、存储与网络的概览就到这里。文中提到的这些技术都已在 [Cozystack](https://github.com/aenix-io/cozystack) 平台上可用并预先配置好，你可以在上面无限制地试用它们。

在[下一篇文章](/blog/2024/04/05/diy-create-your-own-cloud-with-kubernetes-part-3/)里，我会详细讲如何在此基础上，实现一键供应全功能 Kubernetes 集群。

---

## 总结

- **虚拟机不是怀旧，而是隔离刚需**：只要租户之间互不信任，容器沙箱就不够硬；Kubernetes 的多租户模型本来就是「一个团队一个集群」。
- **KubeVirt 与 Kata 的分界在抽象层**：Kata 在 CRI 层面把容器包进 VM，工作单元仍是 Pod；KubeVirt 在 API 层面管理 VM，工作单元是虚拟机。热迁移、状态持久化这类需求只能选后者。
- **块设备是虚拟机的默认答案**：省掉文件系统层既提性能，又换来 `ReadWriteMany`，进而让热迁移成为可能；选存储前先确认后端支不支持块设备。
- **四层网络要分开设计**：节点网络归数据中心，Pod 网络归 CNI，Service 网络归 kube-proxy/Cilium，外部负载均衡归 MetalLB 之类的组件。虚拟机跨了全部四层，所以每一层都得为它单独考虑 IP 保持、MAC 分配与 VPC 隔离。
- **超融合是取舍而非升级**：数据局部性更好、不用额外采购阵列，但运维复杂度和故障域都更集中；外部存储则把这份复杂度外包出去。
- 一句话概括：让 Kubernetes 变成 IaaS 的难点不在虚拟化本身，而在把存储和网络这两块「云厂商替你做的事」重新做对。