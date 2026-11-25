# DIY：用 Kubernetes 打造你自己的云（第一部分）

> 原文标题：DIY: Create Your Own Cloud with Kubernetes (Part 1)
> 原文链接：https://kubernetes.io/blog/2024/04/05/diy-create-your-own-cloud-with-kubernetes-part-1/
> 发布日期：2024-04-05
> 原文作者：Andrei Kvapil (Ænix)

---

## 核心要点

- Ænix 用一套纯开源的 Kubernetes 技术栈，把裸金属服务器变成能交付托管 Kubernetes 的云平台，这套方案就是 Cozystack。
- 云上跑 Kubernetes 与裸金属跑 Kubernetes 的根本差别是**集群边界**：云上的持久卷与负载均衡在集群外，裸金属上必须搬进集群里，系统因此复杂得多。
- 系统镜像用 Talos Linux 的 imager 预先打入 ZFS、DRBD、Open vSwitch 等内核模块，配置文件里只列 `systemExtensions` 就能出镜像。
- 节点的初始交付靠**容器里临时跑的 DHCP 与 PXE 服务**加一个 `talos-bootstrap` 脚本，大约 **5 分钟**就能拿到可用的 kubeconfig。
- 系统组件不在本地敲 `helm install`，而是**一次性装好 FluxCD**，由 Git 仓库里的清单把 24 个 HelmRelease 收敛到期望状态。
- 裸金属节点不能像云主机那样删掉重建，Talos 的混合更新模式让大部分参数（含控制面版本）可以原地生效，不必重装系统。

## 导读

这是「用 Kubernetes 造云」三部曲的第一篇，问题很直接：不引入 OpenStack，能不能只用 Kubernetes 生态交付一套属于自己的云？作者先讲清云上与裸金属的分野——真正的分水岭不是 API，而是持久卷和负载均衡究竟跑在集群里还是集群外——然后从最底下的地基开始，演示怎么构建带全部内核模块的 Talos 系统镜像、怎么用 PXE 让裸金属节点自己启动加入集群、怎么用 FluxCD 把系统组件装成可复现的状态。读完这一篇，你手里会有一套能反复重放的基础设施配方，剩下的网络、存储、虚拟化和托管集群留给了后两篇。

---

在 Ænix，我们对 Kubernetes 有着深厚的感情，也梦想着所有现代技术都能很快开始利用它那些出色的模式。

你有没有想过搭建自己的云？我打赌你想过。但能不能只用现代的技术和方法，不离开舒适的 Kubernetes 生态就做到？我们在开发 Cozystack 的过程中，不得不深入研究了这个问题。

你可能会争辩说 Kubernetes 并不是为此而生的，为什么不干脆用 OpenStack 管理裸金属服务器、再按它的设计把 Kubernetes 跑在上面。但这样做只是把责任从你手里转到了 OpenStack 管理员手里，你的生态里至少又多了一个庞大而复杂的系统。

为什么要搞得这么复杂？——毕竟到今天，Kubernetes 已经具备运行租户 Kubernetes 集群所需的一切。

我想和你分享我们开发基于 Kubernetes 的云平台的经验，重点介绍那些我们自己也在用、并且认为值得你关注的开源项目。

在这个系列文章里，我会讲我们如何只用开源技术，从裸金属开始准备托管 Kubernetes：从数据中心的基础准备、运行虚拟机、隔离网络、搭建容错存储，一直到交付带动态卷供应、负载均衡和自动伸缩的全功能 Kubernetes 集群。

本文是这个系列的第一篇：

- **第一部分**：为你的云准备地基。在裸金属上准备和运行 Kubernetes 时遇到的挑战，以及一套现成的基础设施供应配方。
- **第二部分**：网络、存储与虚拟化。如何把 Kubernetes 变成启动虚拟机的工具，以及为此需要什么。
- **第三部分**：Cluster API，以及如何一键开始供应 Kubernetes 集群。自动伸缩、动态卷供应和负载均衡如何工作。

我会尽量把各种技术讲得相对独立，同时也会分享我们的经验和为什么最终走到某个方案。

先来理解 Kubernetes 的主要优势，以及它如何改变了使用云资源的方式。

有一点很重要：在云上使用 Kubernetes，和在裸金属上使用 Kubernetes，是不一样的。

## 云上的 Kubernetes

在云上运维 Kubernetes 时，你不必操心持久卷、云负载均衡或节点的供应过程。这些都由你的云厂商处理，它把请求当作 Kubernetes 对象来接受。换句话说，服务端对你完全隐藏，你也并不真的想知道云厂商究竟是怎么实现的——那本来就不在你的职责范围内。

Kubernetes 提供了一套在哪都一样的便利抽象，让你可以把应用部署到任何云的任何 Kubernetes 上。

在云上，你通常会看到几个独立的实体：Kubernetes 控制面、虚拟机、持久卷和负载均衡器。用这些实体，你可以构建高度动态的环境。

得益于 Kubernetes，虚拟机现在只是一个用来消耗云资源的工具性实体。你不再把数据存在虚拟机里，可以在任何时刻删掉所有虚拟机再重建，而不会破坏应用。Kubernetes 控制面会继续保留「集群里该跑什么」的信息；负载均衡器会继续把流量发给你的工作负载，只是把端点换成新节点；而你的数据会安全地存放在云提供的外部持久卷里。

这个思路是云上使用 Kubernetes 的根本。原因很明显：系统越简单越稳定，而你买云上的 Kubernetes，买的正是这份简单。

## 裸金属上的 Kubernetes

在云上使用 Kubernetes 确实简单方便，裸金属部署就完全不是这么回事了。在裸金属世界里，Kubernetes 反而变得极其复杂。首先，整个网络、后端存储、云负载均衡等等通常不是跑在集群外，而是跑在你的集群里，结果就是这样的系统更新和维护起来要困难得多。

下图把两种边界画法并排放在一起，左边是云上，右边是裸金属：

{{< figure src="/images/posts/kubernetes/571-diy-create-your-own-cloud-with-kubernetes-part-1/01-cloud-vs-metal.svg"
    caption="同一个 Kubernetes API，两种边界：云上把持久卷与负载均衡交给集群外的基础设施，裸金属上只能让它们跑在集群内，系统的复杂度因此完全不同。" >}}

你自己判断：在云上，要更新一个节点，通常是删掉这台虚拟机（甚至直接用 `kubectl delete node`），然后让节点管理工具基于不可变镜像创建一台新的。新节点加入集群，然后作为一个节点「就这么工作了」——这是 Kubernetes 世界里非常简单、也非常常用的模式。很多集群每隔几分钟就订购一批新虚拟机，纯粹是因为它们能用更便宜的 spot 实例。但当你面对的是一台物理服务器时，你没法直接删掉重建：它往往还跑着某些集群服务、存着数据，更新流程也复杂得多。

解决这个问题有几种不同的路线：从原地更新（kubeadm、kubespray、k3s 采取的做法），到通过 Cluster API 和 Metal3 把物理节点的供应完全自动化。

我喜欢 Talos Linux 提供的混合方案：你的整个系统用一个配置文件描述，这个文件里的大部分参数都能在不重启、不重建节点的前提下生效，包括 Kubernetes 控制面组件的版本，同时又最大程度保留了 Kubernetes 的声明式特点。这个思路把更新裸金属节点时对集群服务的不必要影响降到最低：大多数情况下，小版本更新不需要迁移虚拟机，也不需要重建集群文件系统。

> 💡 **译注**：为什么这里要强调「不可变」？因为云上那套「删掉重建」的运维习惯，前提是这台机器上没有任何东西不可重建。裸金属节点一旦承载了 etcd、本地存储副本或者租户虚拟机，它就变成了有状态实体，重装等于停机加数据迁移。所以裸金属上的正确做法是：把节点做成一个「配置文件的函数」——配置文件改了就地生效，只有内核这类实在绕不过去的变更才允许重装。

## 为未来的云准备地基

那么，假设你已经决定要造自己的云。要有个起点，你需要一个基础层。你不仅要考虑怎么在服务器上装 Kubernetes，还要考虑怎么更新和维护它。做好心理准备：内核更新、必要模块的安装、软件包与安全补丁，这些都得你自己操心。比起直接用现成的云上 Kubernetes，你要多想很多事情。

当然，你可以用 Ubuntu、Debian 这类标准发行版，也可以考虑 Flatcar Container Linux、Fedora Core、Talos Linux 这类专用发行版，它们各有优缺点。

我们呢？在 Ænix，我们用到不少特定的内核模块，比如 ZFS、DRBD 和 Open vSwitch，所以我们决定走「预先构建好带全部所需模块的系统镜像」这条路。这么一来，Talos Linux 对我们最方便。比如下面这份配置，就足以构建一个带全部所需内核模块的系统镜像：

```
arch: amd64
platform: metal
secureboot: false
version: v1.6.4
input:
  kernel:
    path: /usr/install/amd64/vmlinuz
  initramfs:
    path: /usr/install/amd64/initramfs.xz
  baseInstaller:
    imageRef: ghcr.io/siderolabs/installer:v1.6.4
  systemExtensions:
    - imageRef: ghcr.io/siderolabs/amd-ucode:20240115
    - imageRef: ghcr.io/siderolabs/amdgpu-firmware:20240115
    - imageRef: ghcr.io/siderolabs/bnx2-bnx2x:20240115
    - imageRef: ghcr.io/siderolabs/i915-ucode:20240115
    - imageRef: ghcr.io/siderolabs/intel-ice-firmware:20240115
    - imageRef: ghcr.io/siderolabs/intel-ucode:20231114
    - imageRef: ghcr.io/siderolabs/qlogic-firmware:20240115
    - imageRef: ghcr.io/siderolabs/drbd:9.2.6-v1.6.4
    - imageRef: ghcr.io/siderolabs/zfs:2.1.14-v1.6.4
output:
  kind: installer
  outFormat: raw
```

然后我们用 `docker` 命令行工具构建操作系统镜像：

```
cat config.yaml | docker run --rm -i -v /dev:/dev --privileged "ghcr.io/siderolabs/imager:v1.6.4" -
```

结果我们得到一个包含全部所需内容的 Docker 容器镜像，可以用它在服务器上安装 Talos Linux。你也可以这么做，这个镜像里会带上所有必要的固件和内核模块。

但问题来了：你怎么把这个刚做出来的镜像送到节点上？

我考虑 PXE 引导这件事已经有一段时间了。比如我两年前写过[文章](/blog/2021/12/22/kubernetes-in-kubernetes-and-pxe-bootable-server-farm/)介绍过的 **Kubefarm** 项目，就完全是用这个思路构建的。可惜它帮不上你部署那个承载其他集群的「第一父集群」。所以现在我们准备了一套方案，让你用同样的 PXE 路子把这件事做出来。

本质上你要做的，只是在容器里[临时运行](https://cozystack.io/docs/get-started/) **DHCP** 和 **PXE** 服务。然后节点就会从你的镜像引导，你再用一个 Debian 风格的脚本帮自己引导节点。

[终端录屏演示](https://asciinema.org/a/627123)

`talos-bootstrap` 脚本的[源码](https://github.com/aenix-io/talos-bootstrap/)在 GitHub 上可以找到。

这个脚本能让你在五分钟内于裸金属上部署好 Kubernetes，并拿到访问它所需的 kubeconfig。不过前面还有很多没解决的问题。

下图是从裸金属到可用集群的完整引导链路：

{{< figure src="/images/posts/kubernetes/571-diy-create-your-own-cloud-with-kubernetes-part-1/02-provisioning.svg"
    caption="引导链路：imager 预先打好内核模块，容器化的 DHCP/PXE 服务让节点通过网络加载镜像，talos-bootstrap 负责把集群拉起来并输出 kubeconfig。" >}}

## 交付系统组件

到这一步，你已经有一个能跑各种工作负载的 Kubernetes 集群了。但它还没完全可用。换句话说，你还需要配好网络和存储，安装必要的集群扩展（比如用来跑虚拟机的 KubeVirt），以及监控栈和其他全局组件。

传统做法是往集群里装 **Helm chart**。你可以在本地跑 `helm install` 命令，但当你想要追踪更新、或者你有多个集群并希望它们保持一致时，这个做法就变得很不方便。事实上，声明式地做这件事有很多种方式。要解决这个问题，我推荐采用最佳 GitOps 实践，也就是 ArgoCD 和 FluxCD 这样的工具。

ArgoCD 凭借图形界面和中心化的控制面，在开发场景下更方便；而 FluxCD 更适合做 Kubernetes 发行版。用 FluxCD，你可以指定启动哪些 chart、带什么参数，并描述依赖关系，剩下的它都会替你处理好。

建议的做法是：在你新建的集群里做一次性的 FluxCD 安装，并把配置交给它。它会把一切必要的东西装好，让集群达到预期状态。

在新出炉的集群里装一次 FluxCD 并配置好，它就能自动部署所有必需组件，让你的集群自我升级到期望状态。例如，装好我们的平台后，你会看到下面这些预配置好的系统组件 Helm chart：

```
NAMESPACE                        NAME                        AGE    READY   STATUS
cozy-cert-manager                cert-manager                4m1s   True    Release reconciliation succeeded
cozy-cert-manager                cert-manager-issuers        4m1s   True    Release reconciliation succeeded
cozy-cilium                      cilium                      4m1s   True    Release reconciliation succeeded
cozy-cluster-api                 capi-operator               4m1s   True    Release reconciliation succeeded
cozy-cluster-api                 capi-providers              4m1s   True    Release reconciliation succeeded
cozy-dashboard                   dashboard                   4m1s   True    Release reconciliation succeeded
cozy-fluxcd                      cozy-fluxcd                 4m1s   True    Release reconciliation succeeded
cozy-grafana-operator            grafana-operator            4m1s   True    Release reconciliation succeeded
cozy-kamaji                      kamaji                      4m1s   True    Release reconciliation succeeded
cozy-kubeovn                     kubeovn                     4m1s   True    Release reconciliation succeeded
cozy-kubevirt-cdi                kubevirt-cdi                4m1s   True    Release reconciliation succeeded
cozy-kubevirt-cdi                kubevirt-cdi-operator       4m1s   True    Release reconciliation succeeded
cozy-kubevirt                    kubevirt                    4m1s   True    Release reconciliation succeeded
cozy-kubevirt                    kubevirt-operator           4m1s   True    Release reconciliation succeeded
cozy-linstor                     linstor                     4m1s   True    Release reconciliation succeeded
cozy-linstor                     piraeus-operator            4m1s   True    Release reconciliation succeeded
cozy-mariadb-operator            mariadb-operator            4m1s   True    Release reconciliation succeeded
cozy-metallb                     metallb                     4m1s   True    Release reconciliation succeeded
cozy-monitoring                  monitoring                  4m1s   True    Release reconciliation succeeded
cozy-postgres-operator           postgres-operator           4m1s   True    Release reconciliation succeeded
cozy-rabbitmq-operator           rabbitmq-operator           4m1s   True    Release reconciliation succeeded
cozy-redis-operator              redis-operator              4m1s   True    Release reconciliation succeeded
cozy-telepresence                telepresence                4m1s   True    Release reconciliation succeeded
cozy-victoria-metrics-operator   victoria-metrics-operator   4m1s   True    Release reconciliation succeeded
```

这些组件不是人工逐个安装的，而是由 FluxCD 从 Git 仓库拉取清单后逐个投递：

{{< figure src="/images/posts/kubernetes/571-diy-create-your-own-cloud-with-kubernetes-part-1/03-fluxcd-delivery.svg"
    caption="在新集群里装一次 FluxCD，它读取 Git 仓库中的 HelmRelease，把 cert-manager、Cilium、KubeVirt 等系统组件逐个收敛到期望状态。" >}}

> 💡 **译注**：为什么这里强调「装一次 FluxCD」而不是「装一堆 Helm chart」？因为裸金属上的云平台本身就是一台需要反复重建的机器：节点会坏、集群会重装、租户集群会不断被创建。如果组件是手工 `helm install` 进去的，那么每次重建都要靠人回忆「上次装了什么、用了哪些参数」；而把清单放进 Git、让 FluxCD 去收敛，集群的状态就有了唯一可复现的来源，重建只是把同一份清单再喂给一个新集群而已。

## 结语

最终你得到一个高度可复现的环境，可以交给任何人，并且确信它会按预期运行。这正是 [Cozystack](https://github.com/aenix-io/cozystack) 项目在做的事，你完全可以免费试用。

在接下来的文章里，我会讨论[如何让 Kubernetes 准备好运行虚拟机](/blog/2024/04/05/diy-create-your-own-cloud-with-kubernetes-part-2/)以及[如何一键运行 Kubernetes 集群](/blog/2024/04/05/diy-create-your-own-cloud-with-kubernetes-part-3/)。敬请期待，会很有意思！

---

## 总结

- **先把边界想清楚**：云上的 Kubernetes 之所以简单，是因为持久卷、负载均衡、节点供应都被推到了集群外；一旦搬到裸金属，这些都要自己扛，复杂度不是线性增加。
- **地基要可重建**：用 imager 把内核模块打进系统镜像，而不是装完系统再补；这样节点是「不可变的」，重装是常规操作而不是事故。
- **PXE 是裸金属的必需品**：第一个集群之前没有任何东西能帮你引导，所以 DHCP 与 PXE 服务要能在容器里临时起、用完就撤。
- **组件交付用 GitOps**：一次性安装 FluxCD，把 24 个系统组件写成 HelmRelease，集群就能自我收敛，多集群也保持一致。
- **更新策略要选对**：Talos 的混合更新让大部分参数原地生效，避免了小版本升级就迁移虚拟机的代价——这是裸金属与云上最大的一处体验差异。
- 一句话概括：裸金属上造云，本质是把「云厂商替你做的事」用声明式的方式重新实现一遍，而不是换一个 API。
