# CNCF 正式托管容器网络接口（CNI）

> 原文标题：CNCF hosts Container Networking Interface (CNI)
> 原文链接：https://www.cncf.io/blog/2017/05/23/cncf-hosts-container-networking-interface-cni/
> 发布日期：2017-05-23
> 原文作者：Natasha Woods

---

## 核心要点

- CNI（Container Networking Interface）成为 CNCF 第 10 个托管项目，与 Kubernetes、Prometheus、OpenTracing、Fluentd、Linkerd、gRPC、CoreDNS、containerd、rkt 并列。
- CNI 由 CoreOS 最初提出，目标是「容器运行时」与「网络插件」之间一个极小、极薄的通用接口——只负责容器网络连通性配置，以及容器被删除时回收已分配资源，别的什么都不管。
- 项目由三部分构成：只定义 API 的规范（JSON schema）、一批覆盖不同场景的参考插件、以及供运行时快速接入的 Go 库（libcni）；「规范不加功能」正是它被广泛采用的原因。
- 2017 年 5 月时的社区规模是 56 位贡献者、591 个 GitHub star、17 个 release、14 个插件，已被 Kubernetes 的网络插件生态和 Ticketmaster、Concur、CDK Global、BMW 等企业使用。
- 进入 CNCF 后接入的是厂商中立的社区：CNCF 网络工作组先解决「连通性与可移植性」这一层，下一个待填的空白是更高层的网络服务（模型、模式、策略框架）。
- 采用者名单本身就是当时容器网络生态的切片：Calico、Weave、Contiv、SR-IOV、Cilium、Infoblox、Multus、Romana、CNI-Genie、flannel、NSX、Nuage 全都实现了 CNI。

## 导读

这是一篇项目接纳公告，回答的问题是「CNI 到底是什么、为什么值得一个基金会来托管」。结论有两层：技术上 CNI 之所以成功恰恰因为它的克制——只规范「网络插件怎么被运行时调用」，不碰实现；生态上它已经被容器运行时和第三方网络方案同时实现，成为事实标准，于是基金会的角色从「定义」转为「维护中立性与补上层空白」。读完你能拿到 CNI 的三段式结构（规范 / 插件 / 库）、它在 2017 年的真实采用面，以及 CNCF 网络工作组当时明确留白的部分——注意文中所有「将」「计划」都停留在 2017 年 5 月的进度上。

---

今天，云原生计算基金会（CNCF）技术监督委员会（TOC）投票决定接纳 [CNI（Container Networking Interface）](https://github.com/containernetworking/cni) 作为第 10 个托管项目，与 Kubernetes、Prometheus、OpenTracing、Fluentd、Linkerd、gRPC、CoreDNS、containerd 和 rkt 并列。

基于容器的应用正在快速进入生产环境。正如 Kubernetes 让企业开发者能在数千台机器上大规模运行容器，规模化之后的容器同样需要被组网。

CNI 项目是一个由多家公司与项目共同创建的网络接口，参与者包括 CoreOS、Red Hat OpenShift、Apache Mesos、Cloud Foundry、Kubernetes、Kurma 和 rkt。CNI 最初由 CoreOS 提出，用于在网络插件与容器执行之间定义一个通用接口；它被设计成一份最小化的规范，只关心容器的网络连通性，以及在容器被删除时移除已分配的资源。

> 💡 **译注**：CNI 之所以能成为事实标准，关键在于它「什么都不承诺」。它只规定运行时在创建/删除容器网络时**调用**插件、并以 JSON 传递参数与结果，至于插件内部用什么技术——veth、bridge、macvlan、BPF、甚至直接下发硬件 SR-IOV——规范一概不管。这种「接口极薄、实现自由」的分工，让 Calico 的三层路由和 flannel 的 overlay 能同时存在于一个集群里，也让运行时（Kubernetes、rkt、Mesos）不必为每种网络方案写适配代码。反过来看，也正因为薄，它无法表达「网络策略」「服务发现」这类更高层的语义——这正是原文后半段提到的那块空白。

「CNCF TOC 希望解决云原生的基础原语，于是围绕云原生网络成立了一个工作组，」TOC 项目赞助人、Cisco CTO Ken Owens 说。「CNI 今天已经成为事实上的网络接口，并且已有多个可互操作的方案在生产中运行。把 CNI 接纳为 CNCF 面向连通性与可移植性的初始网络接口，是我们的首要事务。在 CNCF 的支持下，我们的工作组处于非常有利的位置，可以继续推进工作，并研究模型、模式与策略框架。」

「接口真的需要尽可能简单。CNI 提供的正是一个几乎微不足道的接口，人们可以基于它开发新插件。希望这能催生新的想法，以及把容器与其他网络技术集成起来的新方式，」Google 首席软件工程师 Tim Hockin 说。「CNCF 是培育 CNI 这类工作的好地方，但 CNI 还很年轻，几乎肯定还需要打磨才能真正严密可靠。在这一层，网络应该是那种『无聊』的技术——它必须能用，而且在所有环境里都要好用。」

CNI 被 Ticketmaster、Concur、CDK Global 和 BMW 等公司使用，如今用于 Kubernetes 的网络插件，并已被社区和许多产品厂商在这一场景中采用。CNI 仓库里有一个[把 Docker 容器接入 CNI 网络的基础示例](https://github.com/appc/cni/blob/master/scripts/docker-run.sh)。

「CoreOS 多年前创建 CNI，是为了让容器网络在各种容器方案与计算环境之间能够简单互操作。今天 CNI 已经拥有一个繁荣的第三方网络方案社区，用户可以从中挑选插件接入 Kubernetes 容器基础设施，」CoreOS CTO Brandon Philips 说。「而由于 CoreOS Tectonic 采用纯上游 Kubernetes 的 Enterprise Ready 配置，我们能帮助客户部署适合其环境的、基于 CNI 的网络方案，无论本地还是云上。」

## 容器化环境中的自动化网络配置

CNI 有三个主要组成部分：

1. **CNI 规范**：定义运行时与网络插件之间用于容器网络配置的 API。不多不少，仅此而已。
2. **插件**：为各种用例提供网络配置，同时充当符合 CNI 规范的插件的参考示例。
3. **库**：提供 CNI 规范的 Go 实现，运行时可以用它更轻松地接入 CNI。

下图示意这三部分在容器网络建立过程中各自的位置：

{{< figure src="/images/posts/cncf/009-cncf-hosts-container-networking-interface-cni/01-flow.svg" caption="CNI 的调用链路：运行时把 ADD/DEL 交给 libcni，libcni 读 /etc/cni/net.d 组装 JSON 参数后 exec 插件二进制，真正的设备、路由与策略全部由插件和它背后的网络方案实现。" >}}

运行时不关心插件内部用了什么技术，它只需要按规范把网络配置参数序列化成 JSON、调用插件二进制、读取返回结果；插件与库共同保证这套约定在所有运行时和所有网络方案之间一致。

CNI 提供规范与库，是为了让人能编写插件来配置 Linux 容器中的网络接口。这些插件支持把容器网络接口加入网络、以及从网络中移除。这套约定由 JSON schema 定义，其模板化的代码使得为已有的容器网络项目编写 CNI 插件变得直接，同时也为从零创建新的容器网络项目提供了良好的框架。

「作为 Kubernetes CNI 设计与实现工作的早期支持者与贡献者，Red Hat 很高兴看到云原生计算基金会决定把 CNI 接纳为托管项目并帮助扩大 CNI 的采用。跨社区的开源协作再次展现了它的力量，产出了一份能够加速容器创新的规范。Red Hat OpenShift Container Platform 拥抱 CNI，一方面是为其基于 Open vSwitch 的默认 OpenShift SDN 方案编写 CNI 插件，另一方面是为了让其他第三方 CNI 兼容网络插件更容易替换进来。CNI 现在是[为 OpenShift 启用网络方案的推荐方式](https://github.com/openshift/origin/blob/master/docs/openshift_networking_requirements.md)。[Open Virtual Networking（OVN）](http://openvswitch.org/support/slides/OVN-Vancouver.pdf)等其他项目也已使用 CNI 来更干净、更快速地与 Kubernetes 集成。随着 CNI 被广泛采用，这种集成会自动延伸到其他流行框架。」—— Red Hat OpenShift 社区发展总监 Diane Mueller

**值得注意的里程碑：**

- 56 位贡献者
- 591 个 GitHub star
- 17 个 release
- 14 个插件

**采用者（插件）：**

- 容器运行时
  - [CoreOS Tectonic](https://coreos.com/tectonic) —— Enterprise Ready、可移植的纯上游 Kubernetes
  - [rkt —— 容器引擎](https://coreos.com/blog/rkt-cni-networking.html)
  - Kurma —— 容器运行时
  - Kubernetes —— 简化容器运维的系统
  - OpenShift —— Red Hat 的容器平台
  - [Cloud Foundry —— 云应用平台](https://github.com/cloudfoundry-incubator/netman-release)
  - [Mesos —— 分布式系统内核](https://github.com/apache/mesos/blob/master/docs/cni.md)

- 第三方插件
  - **[Project Calico —— 三层虚拟网络](https://github.com/projectcalico/calico-cni)**
  - [Weave —— 多主机 Docker 网络](https://github.com/weaveworks/weave)
  - [Contiv Networking —— 面向多种用例的策略网络](https://github.com/contiv/netplugin)
  - [SR-IOV](https://github.com/hustcat/sriov-cni)
  - [Cilium —— 面向容器的 BPF 与 XDP](https://github.com/cilium/cilium)
  - [Infoblox —— 面向企业的容器 IP 地址管理](https://github.com/infobloxopen/cni-infoblox)
  - Multus —— 一个 Multi 插件
  - [Romana —— 支持 Kubernetes 网络策略的三层 CNI 插件](https://github.com/romana/kube)
  - [CNI-Genie —— 通用 CNI 网络插件](https://github.com/Huawei-PaaS/CNI-Genie)
  - [flannel —— 为容器设计、面向 Kubernetes 的网络 fabric](https://coreos.com/flannel/docs/latest/)
  - [CoreOS Kubernetes Namespace CNI](https://github.com/coreos/kube-namespace-cni) —— 按 namespace 选择 CNI 插件
  - [VMware NSX 插件](https://blogs.vmware.com/networkvirtualization/2017/03/kubecon-2017.html/)
  - [Nuage VSP 插件](https://github.com/nuagenetworks/nuage-cni)

「CNI 提供了网络层插件与容器执行之间亟需的通用接口，」云原生计算基金会 COO Chris Aniszczyk 说。「我们的许多成员与项目都已经采用 CNI，包括 Kubernetes 和 rkt。CNI 可与所有主流容器网络运行时配合工作。」

作为 CNCF 托管项目，CNI 将成为一个与技术利益一致的中立社区的一部分，并在定义网络接口规范初始指南方面获得帮助——这份规范聚焦云原生应用模式的连通性与可移植性。CNCF 还将协助 CNI 的营销与文档工作。

「CNCF 网络工作组的首要目标是梳理并推广一个可供采用的网络项目，这件事本身相当直接——CNI 在整个容器生态中的普遍性无可争议，」SolarWinds 技术战略高级总监 Lee Calcote 说。「真正的挑战在于填补更高层网络服务周围的空白。我们正准备着手这项任务，并定义和推广通用的云原生网络模型。」任何想看到 CNI 实际运行的人，可以关注 Calcote 于 6 月 21 日在 Velocity 上的[容器网络演讲](https://conferences.oreilly.com/velocity/vl-ca/public/schedule/speaker/226795)。

想进一步了解 CNI，可以读 [The New Stack](https://thenewstack.io/container-networking-landscape-cni-coreos-cnm-docker/) 的文章，或者看 CoreOS 的 Eugene Yakubovich 在 KubeCon 旧金山站的讲义《[Container Network Interface: Network Plugins for Kubernetes and beyond](https://www.slideshare.net/kubecon/container-network-interface-network-plugins-for-kubernetes-and-beyond)》。CNI 还将在 12 月 6 日于奥斯汀举办的 [CloudNativeCon + KubeCon North America 2017](http://events.linuxfoundation.org/events/cloudnativecon-and-kubecon-north-america) 上举行一场技术沙龙。

想加入或了解 Kubernetes 各 SIG 与工作组（包括 Networking SIG），点击[这里](https://github.com/kubernetes/community/blob/master/sig-list.md)。想加入 CNCF Networking WG，点击[这里](https://github.com/cncf/wg-networking)。

## 总结

- CNI 的价值在「薄」：一份 JSON schema 加一个插件调用约定，规范里任何一处功能扩张都会牺牲掉跨运行时、跨实现的互操作性。
- 三个组成部分的边界要分清：规范是契约、库（libcni）是给运行时的便利层、插件才是真正碰网络设备与策略的地方；排查网络问题时，先判断问题落在哪一层。
- 「CNI 插件」不等于「网络方案」：Calico、flannel 等方案通常同时包含插件二进制、CNI 配置文件与集群侧的守护进程，只装插件不配集群组件是常见踩坑点。
- CNI 不表达网络策略与服务发现语义——2017 年这块仍是空白，因此当时的多集群、多网卡、策略需求要靠 Multus 这类元插件或多套方案叠加来绕。
- 接纳进 CNCF 改变的是治理与中立性，不改变接口本身；升级或迁移网络方案时，真正需要回归的仍然是 CNI 配置目录下的文件与插件二进制版本匹配。
