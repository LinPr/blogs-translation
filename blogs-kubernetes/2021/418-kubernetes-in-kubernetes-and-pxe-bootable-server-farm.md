# Kubernetes-in-Kubernetes 与 WEDOS 的 PXE 可引导服务器集群

> 原文标题：Kubernetes-in-Kubernetes and the WEDOS PXE bootable server farm
> 原文链接：https://kubernetes.io/blog/2021/12/22/kubernetes-in-kubernetes-and-pxe-bootable-server-farm/
> 发布日期：2021-12-22
> 原文作者：Andrei Kvapil (WEDOS)

---

## 核心要点

- WEDOS 把物理服务器分成两类：**control-plane** 节点（手工装好稳定 OS、跑集群服务）与 **compute** 节点（不装 OS，从 control-plane 节点经 PXE 网络引导），引导完成后即与 PXE 服务器断开。
- 核心做法是「**Kubernetes in Kubernetes**」：etcd、apiserver、controller-manager、scheduler 作为 Helm release 跑在父集群里，并附带一个内含 `kubectl` 与 `kubeadm` 的 **admin 容器**做初始化与应急排查。
- 集群证书全部交给 **cert-manager**：把证书参数写进 values 文件即可自动签发与续期，新增外部访问域名只是改配置再 update，不再需要手工处理 `/etc/kubernetes/pki`。
- 因为 Kubernetes 不是多租户方案、隔离能力不足，WEDOS 放弃单一大集群改为每团队一集群——节点数固定时集群越多失败域越小，且集群本身也能像普通应用一样声明式部署。
- **Kubefarm** 把整套流程打包成 Helm chart：LTSP 做 PXE 服务器、`dnsmasq-controller` 自动化 DHCP，`nodePools` 静态描述节点的 hostname、MAC 地址与 IP；根分区挂 **overlayfs**、`/var/lib/docker` 与 `/var/lib/kubelet` 挂 **tmpfs**，所以「更新节点」就是重启。
- 跨集群 webhook 是这套架构绕不开的坑：apiserver 在父集群时解析不了子集群内的 `webhook.namespace.svc`，必须靠 **Konnectivity** 打通反向隧道，`logs` 与 `exec` 也走同一条通道。

## 导读

当你拥有两个数据中心、上千台物理服务器时，Kubernetes 不只是跑应用的地方，也可以是描述基础设施本身的工具。WEDOS 的工程师把 control-plane 与 compute 节点彻底分开：前者装着系统、跑着集群，后者连硬盘都不落地——直接通过网络引导一份内存里的 rootfs。这样一台节点就是「一次性的」，重启即刷新。文章先讲 Kubernetes-in-Kubernetes 如何用 Helm 在父集群里再起一套控制面（含 cert-manager 管证书），再讲 Kubefarm 如何用 LTSP + dnsmasq-controller 把裸金属纳入声明式管理，最后落在两个容易被忽略的细节：镜像怎么用 Docker 多阶段构建出来，以及为什么跨集群的 webhook 必须经过 Konnectivity。

---

当你拥有两个数据中心、数千台物理服务器、虚拟机，以及为数十万个站点提供的托管服务时，Kubernetes 实际上可以简化所有这些事情的管理。实践证明，借助 Kubernetes，你不仅可以声明式地描述和管理应用，还可以描述和管理基础设施本身。我在捷克最大的托管服务商 **WEDOS Internet a.s** 工作，今天我将向你展示我的两个项目——[Kubernetes-in-Kubernetes](https://github.com/kvaps/kubernetes-in-kubernetes) 和 [Kubefarm](https://github.com/kvaps/kubefarm)。

借助它们，你只需几条命令，就能用 Helm 在另一个 Kubernetes 里部署一套完整可用的 Kubernetes 集群。怎么做到的，又为什么这么做？

先介绍一下我们的基础设施是怎么工作的。我们所有的物理服务器可以分为两组：**control-plane** 节点和 **compute** 节点。control-plane 节点通常是手工配置的，安装了稳定的操作系统，用来运行包括 Kubernetes control-plane 在内的所有集群服务。这些节点的主要职责是保证集群本身的平稳运行。compute 节点默认不安装任何操作系统，而是直接从 control-plane 节点通过网络引导操作系统镜像。它们的工作是承载工作负载。

一旦节点下载完镜像，它们就可以继续工作，无需与 PXE 服务器保持连接。也就是说，PXE 服务器只是保存 rootfs 镜像，并不承载任何其他复杂逻辑。节点引导完成之后，我们可以放心重启 PXE 服务器，节点不会出任何问题。

引导之后，节点做的第一件事就是加入已有的 Kubernetes 集群，也就是执行 **kubeadm join** 命令，这样 kube-scheduler 就可以在它们上面调度一些 Pod，随后启动各种工作负载。一开始我们采用的方案是把节点加入 control-plane 节点所用的同一个集群。

这套方案稳定运行了两年多。不过后来我们决定在它之上加入容器化的 Kubernetes。现在我们可以非常容易地直接在 control-plane 节点上孵化新的 Kubernetes 集群——这些节点如今是特殊的 admin 集群的成员。compute 节点则可以直接加入它们自己的集群，具体取决于配置。

## Kubefarm

这个项目的目标是让任何人都能用 Helm 在几条命令内完成这种基础设施的部署，并得到大致相同的结果。

那时我们已经放弃了「单一大集群」的想法。因为事实证明，用一个集群管理多个开发团队的工作并不太方便。问题在于，Kubernetes 从来就不是按多租户方案设计的，目前它也没有提供足够的项目间隔离手段。因此，为每个团队运行独立集群被证明是个好主意。不过集群也不能太多，否则管理起来不方便；也不能太少，否则开发团队之间缺乏足够的独立性。

在那次调整之后，我们集群的可扩展性明显变好了。在节点数量固定的情况下，集群越多，失败域越小，运行也越稳定。额外的好处是，我们得到了完全声明式描述的基础设施。于是现在，部署一个新的 Kubernetes 集群，跟部署 Kubernetes 里任何其他应用是一样的。

它使用 [Kubernetes-in-Kubernetes](http://github.com/kvaps/kubernetes-in-kubernetes) 作为基础，使用 [LTSP](https://github.com/ltsp/ltsp/) 作为节点引导所依赖的 PXE 服务器，并用 [dnsmasq-controller](https://github.com/kvaps/dnsmasq-controller) 自动化 DHCP 服务器配置：

## 它是如何工作的

现在来看看它是怎么工作的。总的来说，如果你从应用的角度看 Kubernetes，可以注意到它遵循了[十二要素应用（The Twelve-Factor App）](https://12factor.net/)的所有原则，而且实际上写得非常好。也就是说，在一个 Kubernetes 里把 Kubernetes 当作应用来跑，不应该是什么大问题。

### 在 Kubernetes 里运行 Kubernetes

现在来看 [Kubernetes-in-Kubernetes](https://github.com/kvaps/kubernetes-in-kubernetes) 项目，它提供了一个现成的 Helm chart，用于在 Kubernetes 里运行 Kubernetes。

下面是你可以在 values 文件里传给 Helm 的参数：

- [**kubernetes/values.yaml**](https://github.com/kvaps/kubernetes-in-kubernetes/tree/v0.13.1/deploy/helm/kubernetes)

除 **persistence**（集群的存储参数）之外，这里还描述了 Kubernetes 的 control-plane 组件，即：**etcd 集群**、**apiserver**、**controller-manager** 和 **scheduler**。这些都是相当标准的 Kubernetes 组件。有一种轻松的说法是「Kubernetes 不过是五个二进制文件」。所以这些二进制文件的配置就放在这里。

如果你曾经用 kubeadm 引导过集群，那么这份配置会让你想起它的配置。但除了 Kubernetes 实体之外，这里还有一个 admin 容器。实际上，它是一个内部装着两个二进制文件的容器：**kubectl** 和 **kubeadm**。它们用来为上述组件生成 kubeconfig，并执行集群的初始配置。此外，在紧急情况下，你随时可以 exec 进去检查和管理集群。

在 release [部署完成](https://asciinema.org/a/407280)之后，你会看到一组 Pod：**admin-container**、两个副本的 **apiserver**、**controller-manager**、**etcd-cluster**、**scheduller**，以及一个初始化集群的 job。最后你还会得到一条命令，可以借此获得 admin 容器的 shell，用它来观察内部发生了什么：

{{< figure src="/images/posts/kubernetes/418-kubernetes-in-kubernetes-and-pxe-bootable-server-farm/01-kink-architecture.svg"
    caption="Kubernetes-in-Kubernetes 的部署形态：一套完整的控制面（etcd / apiserver / controller-manager / scheduler）以 Pod 形式跑在父集群里，admin 容器负责用 kubeadm 和 kubectl 完成初始化，证书由 cert-manager 签发。" >}}

另外，我们来看看证书。如果你安装过 Kubernetes，就会知道它有一个*吓人*的目录 `/etc/kubernetes/pki`，里面放着一堆证书。在 Kubernetes-in-Kubernetes 的场景下，这些证书完全由 cert-manager 自动管理。因此，你只需要在安装时把所有证书参数传给 Helm，所有证书都会为你的集群自动生成。

如果你看其中一张证书，比如 apiserver 的，会看到它包含一串 DNS 名称和 IP 地址。如果你想让这个集群可以从外部访问，只需在 values 文件里描述额外的 DNS 名称并更新 release。这会更新证书资源，cert-manager 会重新签发证书。你不再需要操心这件事。如果说 kubeadm 的证书至少每年需要续期一次，那么在这里 cert-manager 会负责处理并自动续期。

现在让我们登录 admin 容器，看看集群和节点。当然，目前还没有节点，因为此刻你只部署了 Kubernetes 的空白控制面。但在 kube-system namespace 里，你可以看到一些等待调度的 coredns Pod，configmap 也已经出现了。也就是说，你可以得出结论：集群已经在工作了。

这是[已部署集群的示意图](https://kvaps.github.io/images/posts/Kubernetes-in-Kubernetes-and-PXE-bootable-servers-farm/Argo_CD_kink_network.html)。你可以看到所有 Kubernetes 组件对应的 Service：**apiserver**、**controller-manager**、**etcd-cluster** 和 **scheduler**，以及右侧接收它们转发流量的 Pod。

*顺便说一句，这张图是用 [ArgoCD](https://argoproj.github.io/argo-cd/) 画的——这是我们用来管理集群的 GitOps 工具，而漂亮的示意图正是它的特性之一。*

### 编排物理服务器

好，现在你已经看到了我们的 Kubernetes 控制面是如何部署的，那工作节点呢，我们是怎么加入它们的？正如我所说，我们所有的服务器都是裸金属。我们不用虚拟化来跑 Kubernetes，而是自己编排所有物理服务器。

另外，我们非常积极地使用 Linux 的网络引导特性。而且，这确实是**引导**，不是某种安装自动化。节点引导时，只是为它们运行一份现成的系统镜像。也就是说，要更新任何节点，我们只需重启它——它会下载一份新镜像。这非常简单、方便。

为此，[Kubefarm](https://github.com/kvaps/kubefarm) 项目被创建出来，让你可以自动化这件事。最常用的示例可以在 [examples](https://github.com/kvaps/kubefarm/tree/v0.13.1/examples) 目录里找到。其中最标准的例子叫 [generic](https://github.com/kvaps/kubefarm/tree/v0.13.1/examples/generic)。我们来看看 values.yaml：

- [**generic/values.yaml**](https://github.com/kvaps/kubefarm/blob/v0.13.1/examples/generic/values.yaml)

这里你可以指定要传给上游 Kubernetes-in-Kubernetes chart 的参数。为了让你的 control-plane 可以从外部访问，在这里指定 IP 地址就够了；如果你愿意，也可以在这里指定某个 DNS 名称。

在 PXE 服务器的配置中，你可以指定时区。你还可以添加一个免密登录用的 SSH key（当然也可以指定密码），以及引导系统时应当应用的内核模块和参数。

接下来是 **nodePools** 配置，也就是节点本身。如果你用过 gke 的 terraform module，这个逻辑会让你觉得眼熟。在这里，你用一组参数静态描述所有节点：

- **Name**（hostname）；
- **MAC-addresses**——我们有带两块网卡的节点，每块网卡都可以从列出的任意一个 MAC 地址发起引导；
- **IP-address**，DHCP 服务器应当分配给该节点的地址。

在这个例子中，你有两个 pool：第一个有五个节点，第二个只有一个节点，第二个 pool 还分配了两个 tag。Tag 是为特定节点描述配置的方式。例如，你可以为某些 pool 添加特定的 DHCP 选项、为引导添加 PXE 服务器选项（比如这里开启了 debug 选项），并设置一组 **kubernetesLabels** 与 **kubernetesTaints** 选项。这意味着什么？

举例来说，在这个配置里你有一个只含一个节点的第二个 nodePool。这个 pool 被分配了 **debug** 和 **foo** 两个 tag。现在看 **kubernetesLabels** 里 **foo** tag 对应的选项。这意味着 m1c43 节点引导时会带上这两个 label 和指定的 taint。看起来很简单。现在我们[实际试一下](https://asciinema.org/a/407282)。

### 演示

进入 [examples](https://github.com/kvaps/kubefarm/tree/v0.13.1/examples)，把之前部署的 chart 更新为 Kubefarm。直接用 [generic](https://github.com/kvaps/kubefarm/tree/v0.13.1/examples/generic) 的参数，然后看 Pod。你会发现多了一个 PXE 服务器和一个额外的 job。这个 job 本质上会去访问已部署的 Kubernetes 集群并创建一个新 token。此后它每 12 小时重复运行一次以生成新 token，好让节点能够连接到你的集群。

在[图形化表示](https://kvaps.github.io/images/posts/Kubernetes-in-Kubernetes-and-PXE-bootable-servers-farm/Argo_CD_Applications_kubefarm-network.html)里，看起来差不多，但 apiserver 现在开始对外暴露了。

在图中，IP 用绿色高亮，可以通过它访问 PXE 服务器。目前 Kubernetes 默认不允许为 TCP 和 UDP 协议创建单个 LoadBalancer service，所以你不得不创建两个使用相同 IP 地址的不同 service。一个用于 TFTP，另一个用于 HTTP，系统镜像通过后者下载。

下图是物理节点的引导链路：

{{< figure src="/images/posts/kubernetes/418-kubernetes-in-kubernetes-and-pxe-bootable-server-farm/02-pxe-boot-flow.svg"
    caption="节点上电后从指定 MAC 发 DHCP 请求，被重定向到对应的 PXE 服务器；内核与 initrd 经 HTTP 下载，rootfs 镜像随后载入内存并以 loop 方式挂载，最后 systemd 拉起 kubelet 完成 kubeadm join。" >}}

但这个简单的例子并不总是够用，有时你可能需要修改引导时的逻辑。例如这里有一个 [advanced\_network](https://github.com/kvaps/kubefarm/tree/v0.13.1/examples/advanced_network) 目录，里面有一个带简单 shell 脚本的 [values 文件](https://github.com/kvaps/kubefarm/tree/v0.13.1/examples/advanced_network)。我们把它叫做 `network.sh`：

- [**network.sh**](https://github.com/kvaps/kubefarm/blob/v0.13.1/examples/advanced_network/values.yaml#L14-L78)

这个脚本所做的全部事情，就是在引导时取出环境变量，并基于它们生成网络配置。它会创建一个目录，把 netplan 配置放进去。举例来说，这里创建了一个 bonding 接口。基本上，这个脚本可以包含你需要的一切。它可以承载网络配置，也可以生成系统服务、添加钩子，或者描述任何其他逻辑。任何能用 bash 或 shell 语言描述的东西都可以放在这里，并且它会在引导时执行。

我们看看它如何[部署](https://asciinema.org/a/407284)。把 generic values 文件作为第一个参数传入，把额外的 values 文件作为第二个参数传入。这是 Helm 的标准特性。用这种方式你也可以传入 secret，不过在这个例子里，配置只是被第二个文件扩展了：

我们来看看 netboot 服务器的 configmap **foo-kubernetes-ltsp**，确认 `network.sh` 脚本确实在其中。这些命令用于在引导时配置网络：

在[这里](https://asciinema.org/a/407286)你可以看到它在原理上如何工作。机箱接口（我们用的是 HPE Moonshots 1500）上有这些节点，你可以输入 `show node list` 命令拿到所有节点的列表。现在你可以看到引导过程。

你也可以通过 `show node macaddr all` 命令获取它们的 MAC 地址。我们有一个聪明的 operator，会自动从机箱收集 MAC 地址并传给 DHCP 服务器。实际上，它只是在为运行在同一个 admin Kubernetes 集群里的 dnsmasq-controller 创建自定义配置资源。通过这个接口你还可以控制节点本身，比如开机和关机。

如果你没有通过 iLO 进入机箱、收集节点 MAC 地址列表的途径，可以考虑使用 [catchall 集群](https://asciinema.org/a/407287)模式。纯粹地说，它就是一个带动态 DHCP 池的集群。这样一来，所有未被配置到其他集群的节点都会自动加入这个集群。

例如，你可以看到一个带若干节点的特殊集群。它们以基于 MAC 地址自动生成的名字加入集群。从这时起，你就可以连上它们，看看发生了什么。你可以在这里对它们做某种准备，例如设置文件系统，然后把它们重新加入另一个集群。

现在让我们连到节点终端，看看它是如何引导的。BIOS 之后网卡完成配置，它会从特定 MAC 地址向 DHCP 服务器发送请求，DHCP 服务器将它重定向到特定的 PXE 服务器。随后内核与 initrd 镜像通过标准 HTTP 协议从服务器下载。

加载内核之后，节点下载 rootfs 镜像并把控制权交给 systemd。之后引导照常进行，随后节点加入 Kubernetes。

如果你看一下 **fstab**，会看到里面只有两条记录：**/var/lib/docker** 和 **/var/lib/kubelet**，它们以 **tmpfs**（实际上来自内存）挂载。同时，根分区以 **overlayfs** 挂载，因此你在系统上做的所有修改都会在下次重启后丢失。

查看节点上的块设备，你能看到某块 nvme 磁盘，但它还没有被挂载到任何地方。此外还有一个 loop 设备——那正是从服务器下载的 rootfs 镜像。目前它位于内存中，占用 653 MB，并以 **loop** 选项挂载。

如果你查看 **/etc/ltsp**，会找到引导时执行过的 `network.sh` 文件。在容器方面，你能看到运行中的 `kube-proxy`，以及为它服务的 `pause` 容器。

> 💡 **译注**：为什么根分区要用 overlayfs、而 `/var/lib/docker` 与 `/var/lib/kubelet` 单独挂 tmpfs？因为 overlayfs 提供的是「只读底层 + 可写上层」，上层只存在内存里，所以系统看起来可以随便改，重启后所有修改一次性消失——这正是「不可变基础设施」想要的效果。代价同样明显：镜像有多大，就要占多少内存；而容器镜像与 kubelet 的临时数据必须单独放到 tmpfs，否则会被 overlay 上层的写时复制拖慢。

## 细节

### 网络引导镜像

但主镜像从哪来？这里有个小技巧。给节点用的镜像是通过 [Dockerfile](https://github.com/kvaps/kubefarm/tree/v0.13.1/build/ltsp) 与服务器一起构建出来的。[Docker 多阶段构建](https://docs.docker.com/develop/develop-images/multistage-build/)特性让你可以恰好在镜像构建阶段方便地加入任何软件包和内核模块。它看起来是这样的：

- [**Dockerfile**](https://github.com/kvaps/kubefarm/blob/v0.13.1/build/ltsp/Dockerfile)

这里发生了什么？首先，我们拿一个普通的 Ubuntu 20.04，安装所有需要的软件包。首先要装的是**内核**、**lvm**、**systemd**、**ssh**。总之，你想在最终节点上看到的东西都应该在这里描述。我们还会在这里安装 `docker` 以及 `kubelet`、`kubeadm`，它们用于把节点加入集群。

然后我们做额外的配置。在最后一个阶段，我们只是安装 `tftp` 和 `nginx`（用于把镜像提供给客户端）以及 **grub**（引导器）。接着把前几个阶段的 root 复制到最终镜像里，并据此生成 squash 镜像。也就是说，实际上我们得到的是一个 docker 镜像，其中既包含服务器，也包含给节点用的引导镜像。同时，只要修改 Dockerfile 就能方便地更新它。

### Webhook 与 API 聚合层

我想特别强调一下 webhook 与聚合层的问题。总的来说，webhook 是 Kubernetes 的一个特性，允许你对任何资源的创建或修改作出响应。因此，你可以添加一个处理器，使得当资源被应用时，Kubernetes 必须把请求发给某个 Pod，检查该资源的配置是否正确，或者对它做额外修改。

但问题在于，webhook 要能工作，apiserver 必须能直接访问它所服务的那个集群。而如果它像我们的情况那样启动在另一个集群里，甚至独立于任何集群运行，那么 Konnectivity 服务可以帮到我们。Konnectivity 是 Kubernetes 的可选组件之一，但它是官方支持的。

我们以四节点集群为例，每个节点上运行一个 `kubelet`，而其他 Kubernetes 组件运行在外部：`kube-apiserver`、`kube-scheduler` 和 `kube-controller-manager`。默认情况下，这些组件直接与 apiserver 交互——这是 Kubernetes 逻辑中最广为人知的部分。但实际上还存在反向连接。例如，当你想查看日志或运行 `kubectl exec` 命令时，API server 会独立地与特定 kubelet 建立连接：

但问题在于，如果我们在集群里有 webhook，它通常以标准 Pod 的形式配合一个 service 运行在集群内。当 apiserver 尝试访问它时会失败，因为它会试图在自己所在集群之外访问一个名为 **webhook.namespace.svc** 的集群内 service：

这时 Konnectivity 就来救场了。Konnectivity 是为 Kubernetes 专门开发的一个巧妙代理服务器。它可以作为 server 部署在 apiserver 旁边。而 Konnectivity-agent 以多个副本直接部署在你想要访问的集群里。agent 与 server 建立连接，并搭建一条稳定的通道，使 apiserver 能够访问该集群中的所有 webhook 和所有 kubelet。于是，现在与该集群的所有通信都经过 Konnectivity-server 完成：

{{< figure src="/images/posts/kubernetes/418-kubernetes-in-kubernetes-and-pxe-bootable-server-farm/03-konnectivity.svg"
    caption="apiserver 在父集群、webhook 与 kubelet 在子集群时，直接访问会失败：kube-apiserver 解析不出子集群内的 ClusterIP 与 DNS 名。Konnectivity-agent 主动外连 Konnectivity-server 建立隧道，把这批反向请求（webhook 调用、logs、exec）统一代理进子集群。" >}}

## 我们的计划

当然，我们不打算停在这个阶段。对这个项目感兴趣的人经常给我写信。如果有足够多的感兴趣者，我希望能把 Kubernetes-in-Kubernetes 项目移到 [Kubernetes SIGs](https://github.com/kubernetes-sigs) 之下，以官方 Kubernetes Helm chart 的形式来呈现它。也许，通过让这个项目变得独立，我们能聚集起更大的社区。

我还在考虑把它与 Machine Controller Manager 集成，这样就可以创建 worker 节点——不仅是物理服务器，还可以用 kubevirt 创建虚拟机，并让它们运行在同一个 Kubernetes 集群里。顺便说一句，它还能让你在云上孵化虚拟机，而 control-plane 部署在本地。

我也在考虑与 Cluster-API 集成的方案，这样你就可以直接通过 Kubernetes 环境创建物理的 Kubefarm 集群。但此刻我对这个想法还不是完全确定。如果你对此有任何想法，我很乐意听。

---

## 总结

- **「Kubernetes 不过是几个二进制」这句话在这里变成了架构依据。** 既然控制面组件都是普通进程，它们就可以像普通应用一样被包进 Deployment / StatefulSet，跑在另一个集群里——十二要素应用的假设成立，这件事才成立。
- **把系统装进内存是这套设计的支点。** 根分区 overlayfs + 关键目录 tmpfs，意味着节点没有「需要维护的本地状态」，更新就是重启，回滚也是重启。代价是节点上不能存任何需要持久化的东西。
- **证书管理从「一年一续的手工活」变成了声明式参数。** cert-manager 接管 `/etc/kubernetes/pki` 之后，加一个外部访问域名只是改 values 再 update，剩下的签发与续期由控制器完成。
- **多集群不是为了炫技，而是因为 Kubernetes 缺隔离。** 作者明确说 Kubernetes 不是多租户方案，隔离手段不足，所以按团队切集群；同时又提醒集群不能太碎，否则管理成本反噬——这是一个需要权衡的中间地带。
- **PXE 与 DHCP 的自动化边界要划清。** PXE 服务器只负责发镜像，不参与运行期逻辑；DHCP 的配置由 `dnsmasq-controller` 根据 CRD 生成，连机箱里收集到的 MAC 地址也走这条路径。
- **跨集群 webhook 是这类架构绕不开的坑。** apiserver 无法直接访问子集群的 ClusterIP 与集群内 DNS，必须引入 Konnectivity 这类反向隧道组件；同样的通道也服务于 `kubectl logs` 与 `exec`。这套方案假设你有裸金属、可控的 DHCP/TFTP 环境，以及接受「节点无本地状态」的工作负载模型，在公有云上价值会大幅缩水。
