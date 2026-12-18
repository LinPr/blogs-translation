# Kubernetes 1.6：面向大规模的多用户、多工作负载

> 原文标题：Kubernetes 1.6: Multi-user, Multi-workloads at Scale
> 原文链接：https://kubernetes.io/blog/2017/03/kubernetes-1-6-multi-user-multi-workloads-at-scale/
> 发布日期：2017-03-28
> 原文作者：Aparna Sinha（Google）

---

## 核心要点

- Kubernetes 1.6 支持 **5,000 节点 / 150,000 Pod** 的集群，比 1.5 的 2,000 节点提升 150%，底层换成 CoreOS 的 etcd v3。
- 动态存储供给与 StorageClass 转 **stable**；RBAC、kubefed、kubeadm、node affinity/anti-affinity、taints and tolerations、pod affinity/anti-affinity、多调度器、Docker-CRI 全部进入 **beta**。
- 安全上的实质变化是 RBAC 的默认角色作用域收紧：默认策略给控制平面组件、节点、控制器只授予必要权限，从 1.5 升级需按官方指南核对；etcd v3 同时成为新集群 API server 的默认后端，升级要规划数据迁移窗口。
- 1.6 为 AWS、Azure、GCP、OpenStack、vSphere **预装系统级 StorageClass**，PVC 不写类名也会触发动态供给，而动态供给的卷默认回收策略是 `delete`。
- 新引入 4 项 alpha：out-of-tree cloud provider、per-pod eviction、PodPreset、HPA 自定义指标；NVIDIA 多 GPU 支持仅在 Docker 运行时下可用。
- 发布由 Dan Gillespie（CoreOS）领衔，他是**第一位非 Google 的 release manager**；约 275 位作者贡献了近 5,000 个 commit。

## 导读

这篇文章是 Kubernetes 1.6 的官方发布公告，主题词是「multi-user, multi-workloads at scale」——一个集群要给多个团队、多种工作负载用，前提是三件事同时到位：规模够大、权限够细、存储和调度够自动。公告按这五条主线组织：规模与联邦、安全与安装、高级调度、动态存储供给，以及底层的运行时/etcd/DaemonSet 更新，最后给出社区数据、发布团队和两个用户案例（JD.com 与 Spire）。它不深入任何单一特性，价值在于把「哪些能力在这个版本毕业了」一次列清，并提示升级时要注意的行为变化。读完你能画出 1.6 的能力边界，并知道升到 1.6 前必须先处理哪几件事。

---

今天，我们宣布 Kubernetes 1.6 发布。

在这次发布中，社区把重点放在规模与自动化上，帮助你在一套集群里向多个用户部署多种工作负载。我们宣布支持 5,000 节点的集群。我们把动态存储供给移到 *stable*。基于角色的访问控制（[RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)）、[kubefed](https://kubernetes.io/docs/tutorials/federation/set-up-cluster-federation-kubefed/)、[kubeadm](https://kubernetes.io/docs/getting-started-guides/kubeadm/)，以及若干调度特性正在移到 *beta*。我们还在各处加入了更智能的默认值，让开箱即用的自动化程度更高。

下图把这五条主线与它们各自的成熟度并排放在一起——同一版本里并非所有能力都在同一阶段：

![1.6 的五条主线：规模与存储先毕业（stable），安全、调度、联邦与运行时接口还在 beta。读发布公告时把成熟度一起记，能避免把 beta 特性当成可长期依赖的契约。](/images/posts/kubernetes/150-kubernetes-1-6-multi-user-multi-workloads-at-scale/01-release-lines.svg)

**新特性**

**规模与联邦**：关注大规模性能验证的大型企业用户会很高兴知道，Kubernetes 严苛的可扩展性 [SLO](https://kubernetes.io/blog/2016/03/1000-nodes-and-beyond-updates-to-Kubernetes-performance-and-scalability-in-12) 现在支持 5,000 节点（150,000 Pod）的集群。集群总规模提升 150%，动力来自 CoreOS 提供的新版 [etcd v3](https://coreos.com/blog/etcd3-a-new-etcd.html)——如果你部署的是搜索、游戏这类会成长到需要更大集群的应用，这是个好消息。

对于想扩展到 5,000 节点以上、或想跨多个区域和云部署的用户，[联邦（federation）](https://kubernetes.io/docs/concepts/cluster-administration/federation/)让你把多个 Kubernetes 集群组合起来，通过单一 API 端点访问它们。在这个版本中，[kubefed](https://kubernetes.io//docs/tutorials/federation/set-up-cluster-federation-kubefed) 命令行工具晋升为 *beta*，对本地部署（on-premise）集群的支持有所改善。kubefed 现在会在加入集群时[自动配置](https://kubernetes.io//docs/tutorials/federation/set-up-cluster-federation-kubefed.md#kube-dns-configuration) kube-dns，并且可以向联邦组件传递参数。

> 💡 **译注**：150,000 Pod 这个数字不能直接除以 5,000 得出「每节点 30 Pod」然后照抄。可扩展性 SLO 的测法是控制面在给定 API 对象总量下的响应延迟（官方当时的门槛是 99 分位 1 秒内），Pod 密度取决于节点规格和 kubelet 配置。看到「支持 5,000 节点」时要问的是：在什么对象基数、什么 API 请求速率下、控制面响应的 SLO 是多少。1.6 的答案是 etcd v3 带来的写入能力，而不是 kubelet 能塞多少 Pod。

**安全与安装**：关注安全的用户会发现，现在处于 *beta* 的 [RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/) 通过更严格限定系统组件默认角色的作用域，带来了显著的安全收益。1.6 的默认 RBAC 策略只给控制平面组件、节点和控制器授予限定范围内的权限。RBAC 允许集群管理员按命名空间，选择性地授予特定用户或服务账号对特定资源的细粒度访问权限。从 1.5 升级到 1.6 的 RBAC 用户应查看[这份指南](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#upgrading-from-1-5)。

想在物理机或云服务器上以简单方式供给一个安全集群的用户，可以使用 [kubeadm](https://kubernetes.io/docs/getting-started-guides/kubeadm/)，它现在是 *beta*。kubeadm 做了增强：一组命令行标志，以及一套基础功能集，包含 RBAC 设置、[Bootstrap Token 系统](https://kubernetes.io/docs/reference/access-authn-authz/bootstrap-tokens/)的使用，以及增强的 [Certificates API](https://kubernetes.io/docs/tasks/tls/managing-tls-in-a-cluster/)。

**高级调度**：这个版本加入了一组[强大且通用的调度构造](https://kubernetes.io/docs/user-guide/node-selection/)，让你对 Pod 如何被调度有更强的控制，包括把 Pod 限制到异构集群中特定节点的规则，以及把 Pod 在节点、机架、可用区这些故障域之间打散或紧凑放置的规则。

现在处于 *beta* 的[节点亲和/反亲和](https://kubernetes.io/docs/user-guide/node-selection/#node-affinity-beta-feature)让你根据节点标签，把 Pod 限制为只能调度到某些节点。可以用内置或自定义的节点标签来选择特定可用区、主机名、硬件架构、操作系统版本、专用硬件等等。调度规则可以是 required 或 preferred，取决于你希望调度器多严格地执行它们。

一个相关特性叫[污点与容忍（taints and tolerations）](https://kubernetes.io/docs/user-guide/node-selection/#taints-and-tolerations-beta-feature)，它能以紧凑的方式表达「把某些 Pod 排除在特定节点之外」的规则。这个特性现在也处于 *beta*，它让一些事情变得简单，例如把若干节点专门留给特定用户集合，或者通过排除不需要特殊硬件的 Pod，把带特殊硬件的节点保留给需要它的 Pod。

有时你希望把服务、或某个服务内的 Pod 在拓扑上就近协同调度，比如为了优化南北向或东西向通信。或者你希望把某个服务的 Pod 打散以获得容错能力，或者把相互冲突的 Pod 隔开，或者确保节点被独占。现在处于 *beta* 的 [Pod 亲和与反亲和](https://kubernetes.io/docs/user-guide/node-selection/#inter-pod-affinity-and-anti-affinity-beta-feature)通过允许你在任意拓扑（节点、可用区等）内为 Pod 之间的打散与紧凑放置设置硬性或软性要求，支持这类场景。

最后，为了获得极致的调度灵活性，你可以在默认的 Kubernetes 调度器旁边、或替代它运行自己的自定义调度器。每个调度器负责不同的 Pod 集合。[多调度器](https://kubernetes.io/docs/admin/multiple-schedulers/)在这个版本中是 *beta*。

**动态存储供给**：部署有状态应用的用户会从这个版本的 Kubernetes 所提供的、广泛的存储自动化能力中受益。

从早期开始，Kubernetes 就能按 Pod spec 自动挂载和卸载存储、格式化磁盘、挂载和卸载卷，并在 Pod 跨节点迁移时无缝完成这些动作。此外，PersistentVolumeClaim（PVC）和 PersistentVolume（PV）对象把对存储的请求与具体存储实现解耦，让 Pod spec 在一系列云和本地环境中都可移植。在这个版本中，[StorageClass](https://kubernetes.io/docs/user-guide/persistent-volumes/#storageclasses) 和[动态卷供给](https://kubernetes.io/docs/user-guide/persistent-volumes/#dynamic)被提升为 *stable*，通过按需创建和删除存储补完了自动化叙事，不再需要预先供给。

这套设计允许集群管理员在集群内定义并暴露多种风味的存储，每种都有自己的参数集。最终用户可以不再操心存储供给的复杂性和细节，同时仍能从多个存储选项中选择。

在 1.6 中，Kubernetes 自带一组内置默认值，把存储供给的整个生命周期完全自动化，让你可以专心做应用。具体来说，Kubernetes 现在[默认](https://kubernetes.io/docs/tasks/administer-cluster/change-default-storage-class/)为 AWS、Azure、GCP、OpenStack 和 VMware vSphere 预装系统定义的 StorageClass 对象。这让这些云厂商上的 Kubernetes 用户无需手工设置 StorageClass 对象，就能享受动态存储供给的好处。这对这些云上的 PVC 对象而言是一次[默认行为的改变](https://kubernetes.io/docs/user-guide/persistent-volumes/index#class-1)。注意默认行为是动态供给的卷以「delete」[回收策略](https://kubernetes.io/docs/user-guide/persistent-volumes#reclaim-policy)创建。这意味着一旦 PVC 被删除，动态供给的卷会自动删除，用户因此少了一步「清理」操作。

此外，我们扩展了整体支持的存储范围，包括：

- ScaleIO Kubernetes [Volume Plugin](https://kubernetes.io/docs/user-guide/persistent-volumes/index#scaleio)，让 Pod 可以无缝访问和使用存在 ScaleIO 卷上的数据。
- Portworx Kubernetes [Volume Plugin](https://kubernetes.io/docs/user-guide/persistent-volumes/index#portworx-volume)，增加了把 Portworx 用作 Kubernetes 集群存储提供商的能力。Portworx 把你的服务器容量池化，把服务器或云实例变成融合的、高可用的计算与存储节点。
- 在使用 [COS 节点镜像](https://cloud.google.com/container-engine/docs/node-image-migration)的集群上支持 NFSv3、NFSv4 和 GlusterFS
- 支持用户自行编写/运行的动态 PV provisioner。golang 库和示例见[这里](http://github.com/kubernetes-incubator/external-storage)。
- 对持久卷的[挂载选项](https://kubernetes.io/docs/user-guide/persistent-volumes/index.md#mount-options)提供 *Beta* 支持

**容器运行时接口、etcd v3 与 DaemonSet 更新**：用户可能不会直接接触容器运行时或 API server 的数据存储，但它们是 Kubernetes 面向用户功能的基础组件。因此社区持续投入扩展这些以及其他系统组件的能力。

- Docker-CRI 实现处于 *beta*，并在 kubelet 中默认启用。对其他运行时的 *Alpha* 支持也已实现：[cri-o](https://github.com/kubernetes-incubator/cri-o/releases/tag/v0.1)、[frakti](https://github.com/kubernetes/frakti/releases/tag/v0.1)、[rkt](https://github.com/coreos/rkt/issues?q=is%3Aopen+is%3Aissue+label%3Aarea%2Fcri)。
- API server 的默认后端存储已经[升级](https://kubernetes.io/docs/admin/upgrade-1-6/)为对新集群默认使用 [etcd v3](https://coreos.com/blog/etcd3-a-new-etcd.html)。如果你从 1.5 集群升级，应当谨慎规划一个数据迁移窗口以保证连续性。
- 节点可靠性得到改善，kubelet 暴露了可由管理员配置的 [Node Allocatable](https://kubernetes.io//docs/admin/node-allocatable.md#node-allocatable) 特性，为系统守护进程预留计算资源。
- [DaemonSet 更新](https://kubernetes.io/docs/tasks/manage-daemon/update-daemon-set/)让你可以对 DaemonSet 执行滚动更新。

**Alpha 特性**：这个版本主要聚焦于把功能做成熟，不过也加入了少量 alpha 特性以支撑路线图：

- [out-of-tree 云厂商](https://kubernetes.io/docs/concepts/overview/components/#cloud-controller-manager)支持新增了一个 cloud-controller-manager 二进制，可用于测试新的、位于核心之外的云厂商流程
- 节点出问题时的 [per-pod eviction](https://kubernetes.io/docs/user-guide/node-selection/#per-pod-configurable-eviction-behavior-when-there-are-node-problems-alpha-feature)，配合 tolerationSeconds，让用户可以调整 Pod 在被判定为有问题的节点上保持绑定的时长
- [Pod 注入策略（Pod Injection Policy）](https://kubernetes.io/docs/user-guide/pod-preset/)新增了 API 资源 PodPreset，可在创建时把 secrets、volumes、volume mounts、环境变量等信息注入 Pod
- Horizontal Pod Autoscaler 中的[自定义指标](https://kubernetes.io/docs/user-guide/horizontal-pod-autoscaling/#support-for-custom-metrics)支持改为使用
- 仅在使用 Docker 运行时时，引入了多块 NVIDIA [GPU 支持](https://vishh.github.io/docs/user-guide/gpus/)

这些只是我们今年第一个版本的部分亮点。完整列表请访问[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG.md#v160)。

**社区**
这个版本得益于我们庞大而开放的社区。我们一起推送了近 5,000 个 commit，来自约 275 位作者。为了把众多布道者聚到一起，社区发起了一个新项目 [K8sPort](http://k8sport.org/)——一个在线枢纽，社区可以参与游戏化挑战，并因自己的贡献获得认可。关于这个项目，[这里](https://kubernetes.io/blog/2017/03/k8sport-engaging-the-kubernetes-community)有更多介绍。

**发布流程**

要特别感谢 1.6 的[发布团队](https://github.com/kubernetes/features/blob/master/release-1.6/release_team.md)（由 CoreOS 的 Dan Gillespie 领导）为让 1.6 面世所做的工作。这个发布团队体现了 Kubernetes 社区对社区治理的承诺。Dan 是第一位非 Google 的发布经理，他与团队其他成员在整个发布周期中（在 1.5 发布经理 Saad Ali 出色工作的基础上）梳理并记录了「部落知识」，把仍然需要特殊权限的工具和流程揭示出来，并优先推进改善 Kubernetes 发布流程的工作。非常感谢这个团队。

**用户采用**

我们看到 Kubernetes 在各个行业和各种规模的企业中持续被快速采用。而且，采用来自全球各地，从美国田纳西州的一家创业公司到中国的一家财富 500 强企业。

- JD.com 是中国最大的互联网公司之一，他们把 Kubernetes 与自己的 OpenStack 部署结合使用。到目前为止，他们已把 20% 的应用迁移到 Kubernetes 上，并且已经每天运行 20,000 个 Pod。关于他们的部署，[这里](https://kubernetes.io/blog/2017/02/inside-jd-com-shift-to-kubernetes-from-openstack)有更多介绍。
- Spire 是一家总部位于田纳西州的创业公司，他们的公有云厂商发生了一次故障，但因为 Kubernetes 能把工作负载迁移到不同的可用区，他们实现了零停机。他们的完整经历见[这里](https://medium.com/spire-labs/mitigating-an-aws-instance-failure-with-the-magic-of-kubernetes-128a44d44c14)。

> *「在 Kubernetes 上，从来没有出现过一刻恐慌，只有看着自动化的故障缓解过程发生时的那种敬畏。」*

- 在[这里](https://docs.google.com/a/google.com/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)与社区分享你的 Kubernetes 用例故事。

**可用性**
Kubernetes 1.6 可在 GitHub 上[这里](https://github.com/kubernetes/kubernetes/releases/tag/v1.6.0)下载，也可通过 [get.k8s.io](http://get.k8s.io/) 获取。想开始使用 Kubernetes，可以试试这些[互动教程](https://kubernetes.io/docs/tutorials/kubernetes-basics/)。

**参与进来**
[CloudNativeCon + KubeCon in Berlin](http://events.linuxfoundation.org/events/cloudnativecon-and-kubecon-europe) 就在本周，2017 年 3 月 29–30 日。我们希望能与社区的大量成员相聚，并在那里分享更多内容！

在我们的每周[社区会议](https://github.com/kubernetes/community/blob/master/communication.md#weekly-meeting)上发出你的声音：

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 关注 Twitter [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Slack](http://slack.k8s.io/) 上与社区交流

非常感谢你的贡献与布道！

***附：阅读这组关于 Kubernetes 1.6 新特性的[深度文章系列](https://kubernetes.io/blog/2017/03/five-days-of-kubernetes-1-6)***

---

## 总结

1. **1.6 的主线是「一个集群给多人多用」**。5,000 节点解决规模，RBAC 解决权限隔离，kubeadm 解决可信集群的快速搭建，动态存储和高级调度解决工作负载落地，联邦解决规模外的边界。单看任何一项都不足以支撑多租户。
2. **升级前必须处理两件事**：一是 RBAC 默认角色作用域收紧，从 1.5 升上来的自定义策略要按指南核对；二是 etcd v3 成为新集群默认后端，已有 1.5 集群升级需要规划数据迁移窗口。这两点都不是「升完再说」的类型。
3. **默认值变化是最隐蔽的风险**：五个云厂商预装默认 StorageClass 后，不写 `storageClassName` 的 PVC 从「等待人工匹配 PV」变成「自动建卷」，账单会随之变化；同时动态供给的卷默认 `delete` 回收策略意味着删 PVC 就丢数据。
4. **分清 stable 与 beta 的边界**。这个版本真正 stable 的只有动态存储供给；RBAC、kubefed、kubeadm、全部调度特性、Docker-CRI 都是 beta，alpha 的 4 项（out-of-tree cloud provider、per-pod eviction、PodPreset、HPA 自定义指标）不适合放进生产契约。
5. **两个用户案例指向不同的价值**。JD.com 讲的是迁移路径（OpenStack + Kubernetes，20% 应用、每天 20,000 Pod），Spire 讲的是故障域带来的韧性（云厂商故障但零停机）——前者是采用规模，后者是可用性，别混为一谈。
6. **发布流程本身也是一条信息**：第一位非 Google 的 release manager 出现，且团队把「部落知识」显性化，说明项目治理在这一年已经从「Google 主导」转向「社区轮值」。

一句话概括：1.6 是 Kubernetes 从「能跑」走向「能给多人放心用」的转折版本，代价是一批默认行为随之改变，升级的动作清单比新特性清单更值得先读。
