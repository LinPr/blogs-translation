# Kubernetes 1.10 首个 beta 版本发布

> 原文标题：Kubernetes: First Beta Version of Kubernetes 1.10 is Here
> 原文链接：https://kubernetes.io/blog/2018/03/first-beta-version-of-kubernetes-1-10/
> 发布日期：2018-03-02

---

## 核心要点

- Kubernetes 1.10 的首个 beta 已发布，正式版计划于 **2018 年 3 月 21 日**上线，目标包含十几个全新 alpha 特性与二十多个更成熟的特性。
- 本版有三项能力进入 **stable（生产可用）**：Kubelet TLS Bootstrap、API Aggregation、存储内部状态的详细 metrics。
- Kubelet TLS Bootstrap 是 1.10 的「头条」：新节点可自行发起证书签名请求加入集群，不必手工发证书或退回自签名。
- 存储侧集中发力：本地临时存储容量隔离、out-of-tree CSI 插件、本地持久卷、拓扑感知卷调度全部升到 beta；在线扩容 PV 与 FlexVolume 扩容为 alpha。
- 网络侧 CoreDNS 在本周期**不会**成为默认 DNS——kube-dns 仍是默认，等 CoreDNS 功能对齐后再切。
- 反馈窗口很短：**3 月 9 日前**到 1.10 milestone 提 issue 并 @ 对应 SIG。

## 导读

Kubernetes 的 release 周期里，beta 版本是一个明确的信号：功能范围基本锁定，剩下的时间用来修 bug 而不是加特性。这篇 2018 年 3 月的文章按 SIG 逐条梳理了 1.10 的清单，从认证（TLS Bootstrap、TokenRequest）、网络（CoreDNS、拓扑感知路由）、API 机制（API Aggregation）、存储（CSI、本地卷、拓扑感知调度）到节点管理（动态 Kubelet 配置、Debug Containers）。它同时也是一份很好的「alpha / beta / stable 到底意味着什么」的说明。读完你能判断哪些能力可以进生产、哪些只是试试，以及该在什么时间点提反馈。

---

Kubernetes 社区已经放出 Kubernetes 1.10 的首个 beta 版本，这意味着你现在就可以试用其中一些新特性，并在正式发布前把反馈交给 release 团队。该版本目前计划于 2018 年 3 月 21 日发布，目标包含十几个全新的 alpha 特性，以及二十多个更成熟特性的新版本。

具体来说，Kubernetes 1.10 将包含生产可用版本的 Kubelet TLS Bootstrapping、API aggregation，以及更详细的存储 metrics。

其中一些特性看起来会很眼熟，因为它们在更早的版本里就已经出现过，只是处在不同阶段。每个阶段都有明确含义：

- **stable**：等同于「generally available」。处于该阶段的特性已经过充分测试，可以用在生产环境。
- **beta**：特性存在的时间已经足够长，团队有信心它正朝着 stable 前进，且 API 调用不会再变。你可以使用和测试这些特性，但不建议放进关键任务的生产环境，因为它们还没有完全硬化。
- **alpha**：新特性通常从这个阶段开始。这些特性仍在探索中，API 与选项可能在未来版本中变化，甚至特性本身可能消失。绝对不要用于生产环境。

你可以从发布页下载 Kubernetes 1.10 的最新版本（原文此处链接缺失）。要给开发社区反馈，请在 **3 月 9 日**前到 [Kubernetes 1.10 milestone](https://github.com/kubernetes/kubernetes/milestone/37) 创建 issue，并 @ 相应的 SIG。

下面是要关注的内容。不过请记住：这只是撰写时的计划，总有可能有一两个特性被推迟到未来版本。我们先从认证说起。

### 认证（SIG-Auth）

1. [Kubelet TLS Bootstrap](https://github.com/kubernetes/features/issues/43)（stable）：Kubelet TLS bootstrapping 大概是 Kubernetes 1.10 的「头条」，因为它终于可以用于生产环境。它让新的 kubelet 能够自行创建证书签名请求（CSR），从而使你能往集群里添加新节点，而无需手工添加安全证书，也不必使用自签名证书——后者会抵消掉「有证书」的许多好处。
2. [Pod Security Policy 迁到独立 API group](https://github.com/kubernetes/features/issues/5)（beta）：Pod Security Policy 的 beta 版让管理员可以决定 pod 能在什么上下文中运行。换句话说，你可以阻止非特权用户创建特权 pod——也就是那些能执行写文件、访问 Secret 等动作的 pod——并对特定 namespace 生效。
3. [限制节点对 API 的访问](https://github.com/kubernetes/features/issues/279)（beta）：同样在 beta 中，你现在可以把某个节点对 API 的调用限制为只针对该节点自身，并确保一个节点只调用自己的 API，而不去调用其他节点上的 API。
4. [外部 client-go 凭证提供者](https://github.com/kubernetes/features/issues/541)（alpha）：client-go 是访问 Kubernetes API 的 Go 语言客户端。这个特性增加了接入外部凭证提供者的能力。例如，Amazon 可能想做一个自己的认证器来校验与 EKS 集群的交互；该特性让他们无需把认证器代码塞进 Kubernetes 代码库就能做到。
5. [TokenRequest API](https://github.com/kubernetes/features/issues/542)（alpha）：TokenRequest API 为 service account token 急需的改进打下基础。该特性让 token 可以不被持久化到 Secrets API 中，可以面向特定受众（例如外部 secret 存储），可以配置过期时间，并且可以绑定到特定 pod。

### 网络（SIG-Network）

1. [支持可配置的 pod resolv.conf](https://github.com/kubernetes/features/issues/504)（beta）：你现在可以专门控制单个 pod 的 DNS，而不必依赖整个集群的 DNS 配置。
2. 尽管特性名叫[把默认 DNS 插件切换为 CoreDNS](https://github.com/kubernetes/features/issues/427)（beta），但这个周期里实际不会发生切换。社区已经为从 kube-dns（其中包含 dnsmasq）迁移到 CoreDNS 准备了多个版本——CoreDNS 是另一个 CNCF 项目，活动部件更少。在 Kubernetes 1.10 中，默认仍然是 kube-dns；等 CoreDNS 与 kube-dns 功能对齐后，团队会考虑把它设为默认。
3. [服务的拓扑感知路由](https://github.com/kubernetes/features/issues/536)（alpha）：能够分散工作负载是 Kubernetes 的优势之一，但此前一直缺失的是「出于延迟考虑把工作负载和服务在地理上放得更近」的能力。拓扑感知路由有助于解决这个问题。（该功能可能推迟到 Kubernetes 1.11。）
4. [让 NodePort IP 地址可配置](https://github.com/kubernetes/features/issues/539)（alpha）：不必在 Kubernetes 集群里指定 IP 地址是件好事——直到你真的需要提前知道某个地址，比如为数据库复制或其他任务做准备。现在你可以专门配置 NodePort IP 地址来解决这个问题。（该功能可能推迟到 Kubernetes 1.11。）

### Kubernetes API（SIG-API-machinery）

1. [API Aggregation](https://github.com/kubernetes/features/issues/263)（stable）：Kubernetes 允许你通过创建自己的功能、注册自己的函数，让它们与核心 K8s 功能一起被提供服务，从而扩展其 API。该能力将在 Kubernetes 1.10 升为「stable」，因此可以用在生产环境。此外，SIG-CLI 正在增加一个叫 [kubectl get 和 describe 应能良好支持扩展](https://github.com/kubernetes/features/issues/515)（alpha）的特性，让服务端而不是客户端返回这些信息，以获得更顺畅的用户体验。
2. [支持自托管的 authorizer webhook](https://github.com/kubernetes/features/issues/516)（alpha）：更早版本的 Kubernetes 带来了 authorizer webhook，使得在命令执行前自定义权限校验成为可能。但这些 webhook 总得有个地方运行，而这个新特性让它们可以托管在集群自身之内。

### 存储（SIG-Storage）

1. [内部状态的详细存储 metrics](https://github.com/kubernetes/features/issues/496)（stable）：对 Kubernetes 这样的分布式系统来说，随时了解系统内部在发生什么格外重要，无论是为了排障还是单纯为了自动化。这个版本把存储系统内部的详细 metrics 带入 generally available，包括挂载与卸载耗时、处于特定状态的卷数量、孤立 pod 目录数量等。完整列表见[这份设计文档](https://docs.google.com/document/d/1Fh0T60T_y888LsRwC51CQHO75b2IZ3A34ZQS71s_F0g/edit#heading=h.ys6pjpbasqdu)。
2. [挂载命名空间传播](https://github.com/kubernetes/features/issues/432)（beta）：该特性允许容器以 rslave 方式挂载卷，从而在容器内看到宿主机的挂载；或以 rshared 方式挂载，使容器内的任何挂载都反映到宿主机的挂载命名空间。该特性的默认值是 rslave。
3. [本地临时存储容量隔离](https://github.com/kubernetes/features/issues/361)（beta）：没有这个特性时，节点上所有使用临时存储的 pod 都从同一个池子里取用，分配是「尽力而为」的；换句话说，pod 永远无法确定自己有多少可用空间。这个功能让 pod 可以预留属于自己的存储。
4. [Out-of-tree CSI 卷插件](https://github.com/kubernetes/features/issues/178)（beta）：Kubernetes 1.9 宣布了容器存储接口（CSI）的发布，它为厂商向 Kubernetes 提供存储给出了标准方式。这个功能让厂商可以创建「out-of-tree」的驱动，即位于 Kubernetes 核心之外。这意味着厂商可以自己掌控插件，不必再依赖社区做代码评审与批准。
5. [本地持久存储](https://github.com/kubernetes/features/issues/121)（beta）：该特性使 PersistentVolume 可以用本地直连磁盘创建，而不再只能是网络卷。
6. [阻止删除被 pod 使用的 PersistentVolumeClaim](https://github.com/kubernetes/features/issues/498)（beta）与 7. [阻止删除已绑定 PersistentVolumeClaim 的 PersistentVolume](https://github.com/kubernetes/features/issues/499)（beta）：在更早的 Kubernetes 版本中，有可能删掉正在被 pod 使用的存储，从而给 pod 造成严重问题。这两个特性提供了校验，阻止这种情况发生。
7. PersistentVolume 空间不够用了？如果是，你可以用[增加 PV 在线扩容支持](https://github.com/kubernetes/features/issues/531)（alpha）在不中断现有数据的情况下扩容底层卷。它还能与新增的[为 FlexVolume 增加扩容支持](https://github.com/kubernetes/features/issues/304)（alpha）配合使用；FlexVolume 是通过 [FlexVolume](http://leebriggs.co.uk/blog/2017/03/12/kubernetes-flexvolumes.html) 插件实现、由厂商支持的卷。
8. [拓扑感知卷调度](https://github.com/kubernetes/features/issues/490)（beta）：该特性让你可以给 PersistentVolume 指定拓扑约束，并由调度器评估这些约束。它还会把 PersistentVolumeClaim 的首次绑定推迟到 Pod 被调度之后，从而使卷绑定决策更聪明，并把所有 Pod 调度约束一并考虑进去。目前该特性对本地持久卷最有用，动态供给的支持仍在开发中。

### 节点管理（SIG-Node）

1. [动态 Kubelet 配置](https://github.com/kubernetes/features/issues/281)（beta）：Kubernetes 让修改现有集群变得容易，比如增加副本数或让某个服务通过网络可用。这个特性让修改 Kubernetes 自身（更准确地说，是背后运行 Kubernetes 的 Kubelet）成为可能，而且不必关停 Kubelet 所在节点。
2. [CRI 合规性测试套件](https://github.com/kubernetes/features/issues/292)（beta）：容器运行时接口（CRI）让 Kubernetes 可以运行 Docker 之外的容器（例如 Rkt 容器，甚至用 Virtlet 跑的虚拟机）。这个特性提供了一套合规性验证测试，确认这些 CRI 实现是合规的，让开发者更容易发现问题。
3. [可配置的 Pod 进程命名空间共享](https://github.com/kubernetes/features/issues/495)（alpha）：虽然 pod 可以轻松共享 Kubernetes 的 namespace，但由于 Docker 缺乏支持，进程（PID）namespace 一直是更棘手的问题。这个特性让你可以在 pod 上设置一个参数，决定各容器是拥有自己的操作系统进程，还是共享同一个进程。
4. [在 CRI 中增加 Windows 容器配置支持](https://github.com/kubernetes/features/issues/547)（alpha）：容器运行时接口最初是围绕 Linux 容器设计的，用 CRI 实现 Windows 容器支持是不可能的。这个特性解决了该问题，使指定 `WindowsContainerConfig` 成为可能。
5. [Debug Containers](https://github.com/kubernetes/features/issues/277)（alpha）：如果你有合适的工具，调试容器很容易。但如果没有呢？这个特性让调试工具可以运行在容器里，即便这些工具原本并不在容器镜像中。

### 其他变更

1. Deployment（SIG-Cluster Lifecycle）：[支持进程外与 out-of-tree 的云厂商](https://github.com/kubernetes/features/issues/88)（beta）：随着 Kubernetes 被广泛接受，越来越多的云厂商希望提供它。为更轻松地做到这一点，社区正在把厂商相关的二进制抽出来，以便更容易替换。
2. Azure 上的 Kubernetes（SIG-Azure）：Kubernetes 有 cluster-autoscaler，会在工作负载过多时自动给集群加节点，但此前它在 Azure 上不可用。[为 cluster-autoscaler 增加 Azure 支持](https://github.com/kubernetes/features/issues/514)（alpha）特性意在修复这一点。与此密切相关的是[增加对 Azure Virtual Machine Scale Sets 的支持](https://github.com/kubernetes/features/issues/513)（alpha），它利用 Azure 自身的自动伸缩能力来提供资源。

你可以从发布页下载 Kubernetes 1.10 beta（原文此处链接缺失）。再次提醒，如果你有反馈（社区非常希望听到），请在 **3 月 9 日**前到 [1.10 milestone](https://github.com/kubernetes/kubernetes/milestone/37) 提 issue 并 @ 相关 SIG。

> 💡 **译注**：为什么 1.10 要把「beta 意味着什么」单独讲一遍？因为 Kubernetes 当时正处在 API 版本纪律建立的关键期：alpha 特性可能被整个删掉，beta 特性承诺 API 形状不再变、只修 bug，stable 才敢承诺长期兼容。这份说明是在告诉集成方——尤其是准备把 CSI、PSP、聚合 API 写进产品的人——哪些接口可以开始对接、哪些还只能拿来做实验。这也是后来 1.11 起 CRD/CSI 快速铺开的前提。

（特别感谢社区成员 Michelle Au、Jan Šafránek、Eric Chiang、Michał Nasiadka、Radosław Pieczonka、Xing Yang、Daniel Smith、sylvain boily、Leo Sunmo、Michal Masłowski、Fernando Ripoll、ayodele abejide、Brett Kochendorfer、Andrew Randall、Casey Davenport、Duffie Cooley、Bryan Venteicher、Mark Ayers、Christopher Luciano 和 Sandor Szuecs 为本文准确性所做的大量审阅工作。）

---

## 总结

1. **1.10 的主题是「把已成型的特性推到生产」**：TLS Bootstrap、API Aggregation、存储 metrics 三项升 stable，说明 1.10 不是靠新概念取胜，而是让此前多个周期验证过的东西可用。
2. **Kubelet TLS Bootstrap 补齐了集群自动化的最后一环**。在它之前，加节点必须人工处理证书；在它之后，kubeadm、cluster-autoscaler 才能真正做到「申请节点即入集群」。
3. **存储是这个版本变化最密集的子系统**：CSI 走 out-of-tree、本地卷进 beta、拓扑感知调度把「卷在哪」纳入调度决策，还补上了「阻止删除在用存储」这类安全网。几条线合起来，才让 StatefulSet 跑有状态库变得可运维。
4. **要区分「发布了」与「默认开启」**：CoreDNS 的特性是 beta，但 1.10 的默认仍是 kube-dns；这类「特性在、默认没切」的情况在 release notes 里很常见，别只看标题就下结论。
5. **alpha 项要留出推迟预期**：拓扑感知路由与可配置 NodePort IP 都在文中明确标注「可能推迟到 1.11」，这是 release 周期里正常的范围浮动。
