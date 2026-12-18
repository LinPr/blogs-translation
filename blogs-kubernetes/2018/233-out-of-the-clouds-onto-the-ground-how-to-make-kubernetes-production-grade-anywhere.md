# 走出云端、落到地面：如何让 Kubernetes 在任何地方达到生产级

> 原文标题：Out of the Clouds onto the Ground: How to Make Kubernetes Production Grade Anywhere
> 原文链接：https://kubernetes.io/blog/2018/08/03/out-of-the-clouds-onto-the-ground-how-to-make-kubernetes-production-grade-anywhere/
> 发布日期：2018-08-03

---

## 核心要点

- 「生产级」不是一套配置，而是 7 条可检验的性质：安装安全、流程可复现且留痕、性能可预期、变更可安全下发、日志监控到位、在预算约束下「足够高可用」、有经过演练的恢复流程。
- etcd 是生产化的第一顺位：3 节点是下限，5 节点才能「维护一台的同时再容忍一台故障」，超过 7 节点只适合跨可用区的超大安装；单节点最低 2GB RAM + 8GB SSD 盘。
- etcd 的放置有一条反直觉结论：只有 2 台宿主机时，把 3 个 etcd 实例全放在同一台反而更安全——因为 2+1 拆分会让多数派压在一台上，那台一挂就是整体中断。
- 控制面各组件的高可用机制不同：API server 是无状态的，靠负载均衡（或 DNS 多条 A 记录）横向扩展；scheduler 与 controller-manager 靠**选主**，同一时刻只有一个实例在工作。
- 证书、容器镜像、DNS、IP 规划、kubeconfig、认证信息这些状态不在 etcd 里，但同样需要备份；etcd 快照文件本身要加密，因为它包含全部集群状态。
- 小集群和大集群都别用默认值：API server 的请求限流与内存、节点的 Node Allocatable、资源配额、kubelet 的资源不足处理，都要按实际规模调整。

## 导读

在公有云上一键开集群，和在一个只有两台服务器的机房里把 Kubernetes 跑成生产级，是两件完全不同的事。这篇文章来自 VMware 的两位工程师，写给受限于机房面积、供电与预算的 on-prem 与边缘场景：它不提供「一键安装脚本」，而是给了一份判断清单——哪些组件必须冗余、etcd 该放几台、只有 1 台或 2 台机器时怎么取舍、哪些状态不在 etcd 里却必须备份。文章最有价值的部分是那些与直觉相反的结论，比如「两台宿主机时 etcd 应该集中放」和「双引擎飞机至少能选择在哪里坠毁」。读完你会知道在资源受限的地面上，哪些妥协是可接受的，哪些是自欺欺人。

---

这篇博客为在自有数据中心或边缘节点这类环境中运行生产级 Kubernetes 集群提供一些指导原则。

「生产级」到底意味着什么？

- 安装是安全的
- 部署由可重复、有记录的过程管理
- 性能可预期且稳定
- 更新与配置变更可以安全地下发
- 日志与监控到位，能发现并诊断故障和资源短缺
- 考虑到可用资源（包括资金、物理空间、电力等约束），服务「足够高可用」
- 有一套可用的、有文档的、经过测试的恢复流程，用于故障发生时

简而言之，生产级意味着预判事故，并以最小的痛苦与延迟为恢复做好准备。

本文面向在 hypervisor 或裸金属平台上部署的 on-prem Kubernetes，这类环境面对的后备资源是有限的，不像大型公有云那样可以随意扩张。不过其中一些建议在公有云中也有用——如果你的预算约束限制了你愿意消耗的资源量。

单节点裸金属的 Minikube 部署可能既便宜又简单，但它不是生产级。反过来说，你也不太可能在一家零售店、分支机构或边缘节点里复现 Google Borg 的经验，而且你多半也不需要。

这篇博客给出一些指导，帮你在面对资源约束时仍然做出一个够格生产使用的 Kubernetes 部署。

## Kubernetes 集群里的关键组件

在深入细节之前，理解 Kubernetes 的整体架构至关重要。

Kubernetes 集群是一个高度分布式的系统，基于控制平面与成组的工作节点架构，如下图所示。

典型情况下，API server、Controller Manager 与 Scheduler 这些组件会同处多个控制平面（也就是 Master）节点实例之中。Master 节点通常也包含 etcd，不过在追求高可用或集群规模很大的场景下，也会把 etcd 跑在独立主机上。这些组件可以作为容器运行，也可以选择由 Kubernetes 自身来托管，也就是以 static pod 的形式运行。

为了实现高可用，这些组件会使用冗余实例。各组件的重要程度与所需冗余程度并不相同。

### 从高可用视角看 Kubernetes 组件

这些组件面临的风险包括硬件故障、软件缺陷、错误的更新、人为错误、网络中断，以及系统过载导致的资源耗尽。冗余可以缓解其中许多危害的影响。此外，hypervisor 平台的资源调度与高可用特性也很有用，可以超越仅靠 Linux 操作系统、Kubernetes 和容器运行时所能达到的水平。

API Server 通过负载均衡之后的多个实例来实现规模与可用性。就高可用而言，负载均衡是一个关键组件。如果你没有负载均衡，多条 DNS 的 API Server `A` 记录可能是一种替代方案。

kube-scheduler 与 kube-controller-manager 采用选主（leader election）过程，而不是使用负载均衡。由于 [cloud-controller-manager](https://kubernetes.io/docs/tasks/administer-cluster/running-cloud-controller/) 只用于特定类型的托管基础设施，且各实现之间存在差异，本文不讨论它，只说明它是一个控制平面组件。

跑在 Kubernetes 工作节点上的 Pod 由 kubelet 代理管理。每个工作实例都运行 kubelet 代理和一个 [CRI 兼容](https://kubernetes.io/blog/2016/12/container-runtime-interface-cri-in-kubernetes/)的容器运行时。Kubernetes 本身被设计为能监测并从工作节点故障中恢复。但对于关键工作负载，还可以利用 hypervisor 的资源管理、工作负载隔离与可用性特性来增强可用性，让性能更可预测。

![控制面各组件的冗余方式并不相同：API server 无状态、放在负载均衡之后；scheduler 与 controller-manager 靠选主，同一时刻只有一个 active；etcd 的可用性则由多数派决定。工作节点上的 kubelet 经负载均衡连回 API server。](/images/posts/kubernetes/233-out-of-the-clouds-onto-the-ground-how-to-make-kubernetes-production-grade-anywhere/01-ha-topology.svg)

## etcd

etcd 是所有 Kubernetes 对象的持久化存储。在生产级 Kubernetes 部署中，etcd 集群的可用性与可恢复性应当是第一个要考虑的问题。

如果预算允许，5 节点的 etcd 集群是最佳实践。为什么？因为这样你可以对其中一台做维护，同时仍然能容忍一次故障。3 节点集群则是生产级服务的最低[建议](https://coreos.com/etcd/docs/latest/v2/admin_guide.html#optimal-cluster-size)，即便你只有一台 hypervisor 主机。超过 7 个节点并不推荐，除非是横跨多个可用区的[超大规模安装](https://monzo.com/blog/2017/11/29/very-robust-etcd/)。

托管一个 etcd 集群节点的最低配置建议是 2GB RAM 加 8GB 的 SSD 盘。通常 8GB RAM 与 20GB 磁盘就够用了。磁盘性能会影响故障节点的恢复时间。更多内容见 <https://coreos.com/etcd/docs/latest/op-guide/hardware.html>。

### 特殊情况下考虑多个 etcd 集群

对于非常大的 Kubernetes 集群，可以考虑为 Kubernetes 事件单独使用一个 etcd 集群，这样事件风暴就不会影响主要的 Kubernetes API 服务。如果你使用 flannel 网络，它会把配置保存在 etcd 中，且对 etcd 版本的要求可能与 Kubernetes 不同，这会让 etcd 备份变复杂——可以考虑为 flannel 专门用一个 etcd 集群。

![按宿主机数量选择 etcd 放置方式：单机仍建议 3 个实例；两台时推荐全部集中在一台而不是 2+1 拆分；三台及以上再按主机分摊。可用性由 quorum 决定，与副本数量本身无关。](/images/posts/kubernetes/233-out-of-the-clouds-onto-the-ground-how-to-make-kubernetes-production-grade-anywhere/02-etcd-placement.svg)

## 单主机部署

可用性风险清单包含硬件、软件与人三类。如果你只能使用一台主机，使用冗余存储、纠错内存和双电源可以降低硬件故障暴露面。在物理主机上运行一个 hypervisor 层，可以运行冗余的软件组件，并在部署、升级和资源消耗治理方面获得运维优势，在压力下也能有可预期、可重复的性能。举例来说，即便你只负担得起运行单实例的 master 服务，它们也需要在被应用负载争抢资源时受到保护、免于过载与资源耗尽。相比配置 Linux 调度器优先级、cgroups、Kubernetes 参数等，hypervisor 可能更有效、也更容易管理。

如果主机资源允许，你可以部署三个 etcd 虚拟机。每个 etcd 虚拟机都应由不同的物理存储设备支撑，或者使用带冗余（镜像、RAID 等）的后备存储的不同分区。

如果你的单台主机资源足够，下一步升级是 API server、scheduler 和 controller manager 的双冗余实例。

### 单主机部署选项，从最不具备生产价值到较好

## 双主机部署

有两台主机时，etcd 的存储考量与单主机相同，你需要冗余。而且你最好运行 3 个 etcd 实例。虽然可能有些反直觉，但把全部 etcd 节点集中在一台主机上更好。跨两台主机做 2+1 拆分并不会给你带来更高的可靠性——因为持有 etcd 多数实例的那台节点一旦丢失，结果就是服务中断，无论这个多数是 2 还是 3。如果两台主机并不相同，就把整个 etcd 集群放在更可靠的那台上。

> 💡 **译注**：为什么「2+1 拆分」比「全部放一台」更糟？etcd 的读写在 Raft 下要拿到多数派（quorum）的确认——3 个成员时是 2 个。若 2 个成员在同一台机器上，那台机器一挂，存活的只剩 1 个成员，永远凑不出 2 票，集群直接不可写、也不可线性一致读；反过来把 3 个都放同一台，挂掉时同样只剩 0 个成员，但此时你面对的是「已知的整体故障」，而不是「以为分散部署所以安全、结果仍然整体故障」的错误预期。换句话说，2+1 并不增加容错能力，只增加了「故障看起来更隐蔽」的风险。真正提升容错的办法是加机器，不是换放置方式。

建议运行冗余的 API Server、kube-scheduler 和 kube-controller-manager。这些组件应当跨主机拆分，以把容器运行时、操作系统和硬件故障带来的风险降到最低。

在物理主机上运行 hypervisor 层，可以让冗余软件组件在资源消耗受治理的前提下运行，并可能在计划内维护方面带来运维优势。

### 双主机部署选项，从最不具备生产价值到较好

### 三台（或更多）主机部署——进入不妥协的生产级服务

建议把 etcd 分摊到三台主机上。单次硬件故障会降低应用负载容量，但不至于导致服务完全中断。

对于非常大的集群，将需要更多的 etcd 实例。

运行 hypervisor 层会带来运维优势与更好的工作负载隔离。这超出了本文范围，但在三台或更多主机的层面，可能会有一些高级特性可用（集群化的冗余共享存储、带动态负载均衡的资源治理、带在线迁移或故障转移的自动化健康监测）。

### 三台（或更多）主机选项，从最不具备生产价值到较好

## Kubernetes 配置设置

Master 与 Worker 节点都应当受到保护，免于过载和资源耗尽。可以用 hypervisor 特性来隔离关键组件、预留资源。也有一些 Kubernetes 配置项可以限制 API 调用速率、每节点 Pod 数量之类的东西。某些安装套件与商业发行版会替你处理这些，但如果你在做自定义的 Kubernetes 部署，可能会发现默认值并不合适，尤其是在资源很少或集群很大的时候。

控制平面的资源消耗与 Pod 数量以及 Pod 的变动率相关。非常大和非常小的集群都会受益于对 kube-apiserver 的请求限流与内存做[非默认设置](https://kubernetes.io/docs/reference/command-line-tools-reference/kube-apiserver/)。把这些值设得过高，可能导致请求超限（request limit exceeded）与内存不足（out of memory）错误。

在工作节点上，[Node Allocatable](https://kubernetes.io/docs/tasks/administer-cluster/reserve-compute-resources/) 应当基于每个节点合理可支撑的工作负载密度来配置。可以把命名空间创建出来，把工作节点集群细分为多个虚拟集群，并对 CPU 与内存施以资源[配额](https://kubernetes.io/docs/tasks/administer-cluster/manage-resources/memory-default-namespace/)。kubelet 对[资源不足](https://kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/)情况的处理方式也是可配置的。

## 安全

每个 Kubernetes 集群都有一个集群根证书颁发机构（CA）。Controller Manager、API Server、Scheduler、kubelet 客户端、kube-proxy 以及管理员证书都需要生成并安装。如果你使用安装工具或发行版，这些可能已经替你处理好了。手工流程在[这里](https://github.com/kelseyhightower/kubernetes-the-hard-way/blob/master/docs/04-certificate-authority.md)有描述。你应当准备好：在节点替换或扩容时重新签发并安装证书。

由于 Kubernetes 完全由 API 驱动，控制并限制「谁能访问集群、允许执行哪些操作」是必不可少的。加密与认证选项在这份[文档](https://kubernetes.io/docs/tasks/administer-cluster/securing-a-cluster/)中讨论。

Kubernetes 的应用工作负载基于容器镜像。你会希望这些镜像的来源与内容可信。这几乎总意味着你要自己托管一个本地容器镜像仓库。从公网拉取镜像既有可靠性问题，也有安全问题。你应当选择一个支持镜像签名、安全扫描、推送与拉取的访问控制，以及操作日志的仓库。

必须有相应的流程来支撑主机固件、hypervisor、操作系统、Kubernetes 和其他依赖项的更新下发。应当有版本监控来支撑审计。

建议：

- 在默认值之上收紧控制平面组件的安全设置（例如[锁定 worker 节点](http://blog.kontena.io/locking-down-kubernetes-workers/)）
- 使用 [Pod 安全策略](https://kubernetes.io/docs/concepts/policy/pod-security-policy/)
- 考虑你的网络方案所提供的 [NetworkPolicy](https://kubernetes.io/docs/concepts/services-networking/network-policies/) 集成，包括你打算如何完成链路追踪、监控与排障
- 用 RBAC 驱动授权决策与执行
- 考虑物理安全，尤其是在部署到边缘或远程办公点位这类可能无人值守的地方。加入存储加密以限制设备被盗造成的暴露，并防护 USB 密钥这类恶意设备的接入
- 保护 Kubernetes 的明文云提供商凭据（access key、token、密码等）

Kubernetes 的 [secret](https://kubernetes.io/docs/concepts/configuration/secret/) 对象适合存放少量敏感数据，它们被保存在 etcd 中。这些对象可以直接用来存放 Kubernetes API 的凭据，但有时工作负载或集群自身的扩展需要更完整的方案。如果你需要的东西超出了内置 secret 对象能提供的范围，HashiCorp Vault 是一个流行的方案。

## 灾难恢复与备份

通过多主机、多虚拟机来利用冗余，可以减少某些类型的故障，但站点级的自然灾害、错误的更新、被入侵、软件缺陷或人为错误等场景仍可能导致中断。

生产部署的一个关键部分，是为未来可能的恢复做准备。

同样值得一提的是，你在设计、记录和自动化恢复流程上的部分投入，在需要在多个站点做大规模复制部署时也可能是可复用的。

灾难恢复计划的要素包括备份（可能还有副本）、替换件、计划好的流程、能执行该流程的人，以及周期性的演练。定期的测试演练与[混沌工程原则](https://github.com/dastergon/awesome-chaos-engineering)可以用来审计你的准备程度。

你的可用性要求可能要求你在本地保留操作系统、Kubernetes 组件与容器镜像的副本，以便在断网期间也能恢复。在「气隙（air-gapped）」场景下部署替换主机与节点的能力，也可能带来安全与部署速度上的优势。

所有 Kubernetes 对象都存储在 etcd 上。定期备份 etcd 集群数据，对于在灾难场景（比如所有 master 节点都丢失）下恢复 Kubernetes 集群是重要的。

备份 etcd 集群可以用 etcd [内置](https://coreos.com/etcd/docs/latest/op-guide/recovery.html)的快照机制完成，然后把生成的文件复制到另一个故障域的存储上。快照文件包含全部 Kubernetes 状态与关键信息。为了让敏感的 Kubernetes 数据保持安全，请对快照文件加密。

用基于磁盘卷的快照方式来恢复 etcd 可能会有问题，见 [#40027](https://github.com/kubernetes/kubernetes/issues/40027)。基于 API 的备份方案（例如 [Ark](https://github.com/heptio/ark)）可以提供比 etcd 快照更细粒度的恢复，但也可能更慢。你可以同时使用快照与基于 API 的备份，但至少要选择其中一种做 etcd 备份。

要注意，某些 Kubernetes 扩展可能会在独立的 etcd 集群、持久卷或其他机制中维护状态。如果这些状态很关键，就应当有备份与恢复计划。

有些关键状态保存在 etcd 之外。证书、容器镜像，以及其他与配置和运维相关的状态，可能由你的自动化安装/更新工具链管理。即便这些项目可以被重新生成，备份或复制也可能让故障后的恢复更快。请考虑为这些项目制定带恢复计划的备份：

- 证书与密钥对
  - CA
  - API Server
  - apiserver-kubelet-client
  - ServiceAccount 签名
  - 「Front proxy」
  - Front proxy client
- 关键 DNS 记录
- IP/子网分配与预留
- 外部负载均衡器
- kubeconfig 文件
- LDAP 或其他认证细节
- 云提供商相关的账号与配置数据

## 关于生产工作负载的考量

可以用反亲和（anti-affinity）配置把集群化服务分散到不同宿主上，但目前这些设置只在 Pod 被调度时生效。这意味着 Kubernetes 可以重启你集群化应用中失败的节点，但没有原生机制在故障节点恢复后进行再平衡。这个话题值得单独写一篇博客，不过在主机或工作节点恢复、扩容之后，补充一些逻辑来达成最优的工作负载放置可能是有用的。[Pod 优先级与抢占特性](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/)可以用来在故障或突发负载造成资源短缺时指定优先的处置顺序。

对于有状态服务，外部挂载卷是 Kubernetes 对非集群化服务（例如典型的 SQL 数据库）的标准建议。当时，由 Kubernetes 管理这些外部卷的快照还处在[路线图功能请求](https://docs.google.com/presentation/d/1dgxfnroRAu0aF67s-_bmeWpkM1h2LCxe6lB1l1oS0EQ/edit#slide=id.g3ca07c98c2_0_47)的范畴，很可能与 Container Storage Interface（CSI）的集成对齐。因此，对这类服务做备份会涉及应用特定的、Pod 内部的动作，超出了本文范围。在等待 Kubernetes 更好地支持快照与备份流程期间，把数据库服务跑在虚拟机里而不是容器里、再把它暴露给 Kubernetes 工作负载，或许值得考虑。

集群分布式的有状态服务（例如 Cassandra）可以受益于跨主机拆分，在资源允许时使用[本地持久卷](https://kubernetes.io/blog/2018/04/13/local-persistent-volumes-beta/#disclaimer)。这需要部署多个 Kubernetes 工作节点（可以是 hypervisor 主机上的虚拟机），以在单点故障下保住法定人数。

## 其他考量

[日志](https://kubernetes.io/docs/concepts/cluster-administration/logging/)与[指标](https://kubernetes.io/docs/tasks/debug/debug-cluster/resource-usage-monitoring/)（如果被采集并持久保留）对诊断中断很有价值，但考虑到可用技术种类繁多，本文不讨论这一块。如果网络连通性可用，把日志与指标集中保留在外部某个中心位置可能是值得的。

你的生产部署应当使用自动化安装、配置与更新工具（例如 [Ansible](https://github.com/kubernetes-incubator/kubespray)、[BOSH](https://github.com/cloudfoundry-incubator/kubo-deployment)、[Chef](https://github.com/chef-cookbooks/kubernetes)、[Juju](https://kubernetes.io/docs/getting-started-guides/ubuntu/installation/)、[kubeadm](https://kubernetes.io/docs/reference/setup-tools/kubeadm/)、[Puppet](https://forge.puppet.com/puppetlabs/kubernetes) 等）。手工流程会有可重复性问题，劳动密集、容易出错，也难以扩展。[经过认证的发行版](https://www.cncf.io/certification/software-conformance/#logos)很可能包含在更新之间保留配置设置的能力，但如果你自己实现安装与配置工具链，那么配置产物的保留、备份与恢复就是关键。可以考虑把部署组件与设置放在 Git 这类版本控制系统中。

## 中断恢复

记录恢复流程的[运行手册](https://en.wikipedia.org/wiki/Runbook)应当经过测试，并保存在离线位置——甚至可以打印出来。当一位值班人员在周五凌晨 2 点被叫起来时，大概不是临场发挥的好时机。最好是执行一份预先规划、经过测试的清单——并让远程与现场人员都能拿到它。

## 最后的想法

买一张商业航空公司的机票既方便又安全。但当你前往一条只有短跑道的偏远地点时，那架空客 A320 就不是选项了。这并不意味着航空出行不可行，只意味着必须做一些妥协。

航空界的谚语是：单发飞机上，发动机失效就意味着坠毁；双发时，至少你能更多地选择在哪里坠毁。在少量主机上跑 Kubernetes 也是类似的，如果你的商业理由成立，你也许能扩展到一个由大飞机和小飞机混编的更大机队（比如 FedEx、Amazon）。

设计生产级 Kubernetes 方案的人有很多选项和决策要做。一篇博客长度的文章无法给出所有答案，也无法知道你的具体优先级。我们确实希望它提供了一份可对照检查的清单，以及一些有用的指导。有些选项被留在了「剪辑室地板」上（例如用[自托管](https://github.com/kubernetes/kubeadm/blob/master/docs/design/design_v1.9.md#optional-and-alpha-in-v19-self-hosting)而不是 static pod 来运行 Kubernetes 组件）。如果读者有兴趣，这些可能会在后续文章里覆盖。另外，Kubernetes 的增强速率很高，这意味着如果你的搜索引擎在 2019 年之后才找到这篇文章，部分内容可能已经过了「保质期」。

---

## 总结

- **「生产级」是一份可核对的清单，不是某个发行版**：安全、可复现、性能可预期、变更可控、可观测、足够高可用、可恢复，七条都能指着具体机制说话，才算数。
- **etcd 放在第一顺位，而且放置策略要跟着主机数量走**：单机仍建议 3 实例；两台时集中放在更可靠的那台，2+1 拆分反而更危险；三台及以上才按主机分摊。判断依据是 quorum，不是副本数量。
- **控制面的冗余机制各不相同**：API server 无状态、必须放在负载均衡之后（没有负载均衡就用多条 DNS A 记录）；scheduler 与 controller-manager 靠选主，冗余副本只是待命，不提升吞吐。
- **备份清单要覆盖 etcd 之外**：证书与密钥、DNS 记录、IP 规划、外部负载均衡、kubeconfig、认证信息都不在 etcd 里，且重建代价高；etcd 快照本身也要加密，因为它是全量集群状态。
- **小集群别照抄大集群的默认值**：API server 的限流与内存、Node Allocatable、资源配额、kubelet 的资源不足处理，都需要按实际规模调整，否则要么浪费、要么在高峰被打爆。
- **要接受有取舍的可用性**：在单台或两台机器上追求 Google Borg 级别的容错是自欺欺人；正确的问法是「在预算、空间、电力的约束下，这套服务够不够高可用」。
