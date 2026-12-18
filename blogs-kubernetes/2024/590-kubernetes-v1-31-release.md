# Kubernetes v1.31：Elli

> 原文标题：Kubernetes v1.31: Elli
> 原文链接：https://kubernetes.io/blog/2024/08/13/kubernetes-v1-31-release/
> 发布日期：2024-08-13
> 原文作者：Kubernetes v1.31 Release Team

---

## 核心要点

- v1.31 共包含 **45 项增强**：**11 项转为 Stable**、**22 项进入 Beta**、**12 项进入 Alpha**；发布周期 14 周（5 月 7 日至 8 月 13 日），共有来自 **113 家公司、528 位个人**的贡献，是项目庆祝十周年后的首个版本。
- AppArmor 支持正式 GA，从此用容器 `securityContext` 中的 `appArmorProfile.type` 字段声明，取代 v1.30 之前的注解方式。
- kube-proxy 的 **nftables 后端**进入 Beta 并默认启用（`NFTablesProxyMode`），只在 Linux 节点、内核 5.13+ 上可用，与部分网络插件尚不兼容。
- **多 Service CIDR** 进入 Beta（默认关闭），首次让 Service 网段可以零停机在线扩缩，解决长期困扰大集群的 IP 耗尽问题。
- DRA（动态资源分配）改为以**结构化参数**为主，调度器在调度阶段完成分配；旧的 controller 分配模式改称「classic DRA」，需显式开启 `DRAControlPlaneController`。
- **cgroup v1 进入维护模式**：不再新增特性，关键安全修复仍会提供，bug 修复转为尽力而为。

## 导读

这是 Kubernetes v1.31「Elli」的正式发布公告。公告的骨架和历次版本一致：先给出 45 项增强的成熟度分布，再分「转 Stable」「进 Beta」「新进 Alpha」三段挑重点逐个点评，最后列出弃用与移除、必需的升级动作、下载方式、发布团队致谢与社区数据。本版本真正需要动手的地方集中在两处：cgroup v1 退居维护模式，以及 kube-proxy 若切换到 nftables 后端需先确认网络插件与 NodePort 行为；而 DRA 的重构与多 Service CIDR 的 Beta，则预示着后续版本里资源与网络模型会继续演进。

---

**编辑：** Matteo Bianchi、Yigit Demirbas、Abigail McCarthy、Edith Puclla、Rashan Smith

正式宣布 Kubernetes v1.31 发布：Elli！

与以往各版本类似，Kubernetes v1.31 引入了新的 Stable、Beta 与 Alpha 特性。高质量版本的持续交付，体现了我们开发周期的强劲，也体现了社区充满活力的支持。

本版本共包含 45 项增强。其中 11 项已转为 Stable，22 项进入 Beta，12 项进入 Alpha。

![v1.31 的 45 项增强在三个成熟度上的分布：Stable 意味着行为从此固定，Beta 允许回退，Alpha 则需要显式开启且随时可能调整。](/images/posts/kubernetes/590-kubernetes-v1-31-release/01-release-mix.svg)

## 发布主题与 Logo

Kubernetes v1.31 的发布主题是「Elli」。

Kubernetes v1.31 的 Elli 是一只可爱、开朗的狗，有颗金子般的心，还戴着一顶漂亮的水手帽——这是对庞大而多元的 Kubernetes 贡献者家庭的一次俏皮致意。

Kubernetes v1.31 是项目成功庆祝[第一个十年](https://kubernetes.io/blog/2024/06/06/10-years-of-kubernetes/)之后的第一个版本。自诞生以来，Kubernetes 已经走了很远，而且每个版本仍在朝着令人兴奋的新方向前进。十年之后，回望无数贡献者为此付出的努力、奉献、技艺、智慧与辛劳，令人敬畏。

然而，尽管运行这个项目需要极其艰巨的付出，愿意一次又一次出现、带着热情、微笑以及为社区做贡献的骄傲感的人，却从来不缺。我们在新老贡献者身上看到的这种「精神」，是一个充满活力的社区——如果我们可以这么说的话，一个「快乐」的社区——的标志。

Kubernetes v1.31 的 Elli 正是为了庆祝这种美好的精神！敬 Kubernetes 的下一个十年！

## 转为 Stable 的特性精选

*以下挑选了 v1.31 发布后已转为 Stable 的部分改进。*

### AppArmor 支持已稳定

Kubernetes 对 AppArmor 的支持现在已是 GA。通过在容器 `securityContext` 中设置 `appArmorProfile.type` 字段，即可用 AppArmor 保护你的容器。请注意，在 Kubernetes v1.30 之前，AppArmor 是通过注解控制的；从 v1.30 起改为使用字段控制。建议你从注解迁移出来，开始使用 `appArmorProfile.type` 字段。

想了解更多，请阅读 [AppArmor 教程](https://kubernetes.io/docs/tutorials/security/apparmor/)。这项工作由 [SIG Node](https://github.com/kubernetes/community/tree/master/sig-node) 作为 [KEP #24](https://github.com/kubernetes/enhancements/issues/24) 的一部分完成。

### 提升 kube-proxy 的入站连接可靠性

kube-proxy 提升入站连接可靠性的特性在 v1.31 中已稳定。Kubernetes 中负载均衡器的一个常见问题，是各参与组件之间的同步，以避免流量丢失。该特性在 kube-proxy 中实现了一套机制，让负载均衡器能够对 `type: LoadBalancer` 且 `externalTrafficPolicy: Cluster` 的 Service 所暴露的、正在终止的 Node 执行连接排空（connection draining），并为云厂商与 Kubernetes 负载均衡器实现确立了一些最佳实践。

要使用该特性，kube-proxy 需要作为集群上默认的 service proxy 运行，并且负载均衡器需要支持连接排空。使用该特性无需任何特定改动，它自 v1.30 起在 kube-proxy 中默认启用，并在 v1.31 晋升为稳定。

关于该特性的更多细节，请访问[虚拟 IP 与 Service 代理文档页](https://kubernetes.io/docs/reference/networking/virtual-ips/#external-traffic-policy)。

这项工作由 [SIG Network](https://github.com/kubernetes/community/tree/master/sig-network) 作为 [KEP #3836](https://github.com/kubernetes/enhancements/issues/3836) 的一部分完成。

### PersistentVolume 的最后阶段转换时间

PersistentVolume 最后阶段转换时间特性在 v1.31 中转为 GA。该特性新增了一个 `PersistentVolumeStatus` 字段，用于保存 PersistentVolume 最近一次转换到不同阶段的时间戳。启用该特性后，每个 PersistentVolume 对象都会有新字段 `.status.lastTransitionTime`，保存该卷最近一次阶段转换的时间戳。这一变化不是即时生效的：在升级到 Kubernetes v1.31 之后，新字段会在 PersistentVolume 被更新、且首次发生阶段变更（`Pending`、`Bound` 或 `Released`）时被填充。这让你可以测量 PersistentVolume 从 `Pending` 变为 `Bound` 所花的时间，也可用于提供指标与 SLO。

关于该特性的更多细节，请访问 [PersistentVolume 文档页](https://kubernetes.io/docs/concepts/storage/persistent-volumes/)。

这项工作由 [SIG Storage](https://github.com/kubernetes/community/tree/master/sig-storage) 作为 [KEP #3762](https://github.com/kubernetes/enhancements/issues/3762) 的一部分完成。

## 进入 Beta 的特性精选

*以下挑选了 v1.31 发布后已进入 Beta 的部分改进。*

### kube-proxy 的 nftables 后端

nftables 后端在 v1.31 中进入 Beta，位于 `NFTablesProxyMode` 特性门控之后，该门控现在默认启用。

nftables API 是 iptables API 的后继者，设计目标是比 iptables 提供更好的性能与可扩展性。`nftables` 代理模式能够比 `iptables` 模式更快、更高效地处理 Service 端点变化，也能更高效地在内核中处理数据包（不过这只有在拥有数万个 Service 的集群中才明显）。

截至 Kubernetes v1.31，`nftables` 模式仍相对较新，可能无法与所有网络插件兼容；请查阅你所使用网络插件的文档。该代理模式只在 Linux 节点上可用，且要求内核 5.13 或更高版本。迁移之前请注意，某些特性（尤其是 NodePort Service 相关特性）在 nftables 模式下的实现与 iptables 模式并不完全一致。请查看[迁移指南](https://kubernetes.io/docs/reference/networking/virtual-ips/#migrating-from-iptables-mode-to-nftables)以确认是否需要覆盖默认配置。

这项工作由 [SIG Network](https://github.com/kubernetes/community/tree/master/sig-network) 作为 [KEP #3866](https://github.com/kubernetes/enhancements/issues/3866) 的一部分完成。

> 💡 **译注**：从 iptables 切到 nftables 的真实收益取决于 Service 规模。iptables 模式下，每个 Service 都要生成一条链，规则总数随 Service 数量线性增长，kube-proxy 每次同步都要重写整张表；数万 Service 时同步时间会进入秒级甚至分钟级，期间新端点生效迟缓。nftables 支持集合（set）与原子更新，一批变更可以一次性提交。所以「只有在数万 Service 的集群里才明显」并非保守说法，小集群切过去主要收益是未来的可扩展性，而不是当下的延迟。

### PersistentVolume 回收策略的变更

「始终遵守 PersistentVolume 回收策略」特性在 Kubernetes v1.31 中晋升为 Beta。该增强确保即使关联的 PersistentVolumeClaim（PVC）已被删除，PersistentVolume（PV）的回收策略依然会被遵守，从而防止卷泄漏。

在该特性之前，与 PV 关联的回收策略在特定条件下可能被忽略，取决于 PV 与 PVC 谁先被删除。结果就是外部基础设施中对应的存储资源可能不会被删除，即使回收策略被设为 `Delete`。这会导致潜在的不一致与资源泄漏。

随着该特性的引入，Kubernetes 现在保证 `Delete` 回收策略会被强制执行，确保无论 PV 与 PVC 的删除顺序如何，底层存储对象都会从后端基础设施中被删除。

这项工作由 [SIG Storage](https://github.com/kubernetes/community/tree/master/sig-storage) 作为 [KEP #2644](https://github.com/kubernetes/enhancements/issues/2644) 的一部分完成。

### 绑定 ServiceAccount Token 的改进

`ServiceAccountTokenNodeBinding` 特性在 v1.31 中晋升为 Beta。该特性允许请求一个仅绑定到节点、而不绑定到 Pod 的 token，它会在 token 的 claims 中包含节点信息，并在 token 被使用时校验该节点是否存在。更多信息请阅读[绑定 ServiceAccount Token 文档](https://kubernetes.io/docs/reference/access-authn-authz/service-accounts-admin/#bound-service-account-tokens)。

这项工作由 [SIG Auth](https://github.com/kubernetes/community/tree/master/sig-auth) 作为 [KEP #4193](https://github.com/kubernetes/enhancements/issues/4193) 的一部分完成。

### 多 Service CIDR

对多 Service CIDR 集群的支持在 v1.31 中进入 Beta（默认关闭）。

Kubernetes 集群中有多个组件会消耗 IP 地址：Node、Pod 与 Service。Node 与 Pod 的 IP 段可以动态改变，因为它们分别依赖基础设施与网络插件。然而 Service 的 IP 段是在集群创建时确定的，以硬编码参数的形式写在 kube-apiserver 里。对于长期运行或规模较大的集群，IP 耗尽一直是个问题——管理员需要扩展、缩小甚至完全替换已分配的 Service CIDR 段。这些操作从来不被原生支持，只能通过复杂而精细的维护操作完成，往往导致集群停机。这个新特性让用户和集群管理员能够以零停机的方式动态修改 Service CIDR 段。

关于该特性的更多细节，请访问[虚拟 IP 与 Service 代理](https://kubernetes.io/docs/reference/networking/virtual-ips/#ip-address-objects)文档页。

这项工作由 [SIG Network](https://github.com/kubernetes/community/tree/master/sig-network) 作为 [KEP #1880](https://github.com/kubernetes/enhancements/issues/1880) 的一部分完成。

### Service 的流量分布

Service 的流量分布在 v1.31 中进入 Beta 并默认启用。

在为 Service 网络寻找最佳用户体验与流量工程能力方面经过多轮迭代后，SIG Network 在 Service 规范中实现了 `trafficDistribution` 字段，它作为底层实现做路由决策时的指导原则。

关于该特性的更多细节，请阅读 [1.30 发布博客](https://kubernetes.io/blog/2024/04/17/kubernetes-v1-30-release/#traffic-distribution-for-services-sig-network-https-github-com-kubernetes-community-tree-master-sig-network)，或访问 [Service](https://kubernetes.io/docs/concepts/services-networking/service/#traffic-distribution) 文档页。

这项工作由 [SIG Network](https://github.com/kubernetes/community/tree/master/sig-network) 作为 [KEP #4444](https://github.com/kubernetes/enhancements/issues/4444) 的一部分完成。

### Kubernetes VolumeAttributesClass ModifyVolume

[VolumeAttributesClass](https://kubernetes.io/docs/concepts/storage/volume-attributes-classes/) API 在 v1.31 中进入 Beta。VolumeAttributesClass 提供了一个通用的、Kubernetes 原生的 API，用于修改预配 IO 之类的动态卷参数。如果厂商支持，它允许工作负载在线纵向扩展卷，以平衡成本与性能。该特性自 Kubernetes 1.29 起处于 Alpha。

这项工作由 [SIG Storage](https://github.com/kubernetes/community/tree/master/sig-storage) 主导，作为 [KEP #3751](https://github.com/kubernetes/enhancements/issues/3751) 的一部分完成。

## Alpha 中的新特性

*以下挑选了 v1.31 发布后已进入 Alpha 的部分改进。*

### 为加速器与其他硬件管理提供的新 DRA API

Kubernetes v1.31 带来了更新后的动态资源分配（DRA）API 与设计。此次更新的主要焦点是**结构化参数**（structured parameters），因为它们让资源信息与资源请求对 Kubernetes 和客户端都变得透明，并让集群自动扩缩之类的特性得以实现。

kubelet 中的 DRA 支持也被更新，使得 kubelet 与控制面之间可以存在版本偏差。在使用结构化参数时，调度器在调度 Pod 的过程中分配 ResourceClaim。由 DRA 驱动控制器完成分配的方式仍然受支持，现在被称为「classic DRA」。

在 Kubernetes v1.31 中，classic DRA 有一个名为 `DRAControlPlaneController` 的独立特性门控，需要你显式启用。有了这样的控制面控制器，DRA 驱动就可以实现那些目前尚无法通过结构化参数表达的分配策略。

这项工作由 [SIG Node](https://github.com/kubernetes/community/tree/master/sig-node) 作为 [KEP #3063](https://github.com/kubernetes/enhancements/issues/3063) 的一部分完成。

下图对比了结构化参数下的分配路径：

![结构化参数把分配动作从控制器搬回调度阶段：调度器在调度 Pod 时即完成 ResourceClaim 分配，kubelet 只负责在节点上准备设备，因此允许控制面与 kubelet 之间存在版本偏差。](/images/posts/kubernetes/590-kubernetes-v1-31-release/02-dra-alloc.svg)

> 💡 **译注**：这次重构的关键不是「多了一个 API」，而是**分配决策的时机与位置变了**。controller 模式下，Pod 先在某个节点上跑起来，由一个运行在集群里的驱动控制器事后决定给它哪块设备，于是「调度器以为节点有余量，实际没有」这类问题只能靠重试兜底。结构化参数把设备容量当作可被调度器直接读取的节点资源，让「是否放得下」在调度前就能算清——这也是集群自动扩缩能正确工作的前提。

### 支持镜像卷

Kubernetes 社区正在朝着在未来满足更多人工智能（AI）与机器学习（ML）用例的方向前进。

满足这些用例的要求之一，是支持把符合 Open Container Initiative（OCI）规范的镜像与制品（统称 OCI 对象）直接作为原生卷源。这让用户能够以 OCI 标准为中心，并使他们能够用 OCI registry 存储和分发任意内容。

因此 v1.31 新增了一个 Alpha 特性，允许在 Pod 中把 OCI 镜像用作卷。该特性让用户可以在 Pod 中把镜像引用指定为卷，并在容器内将其复用为卷挂载。你需要启用 `ImageVolume` 特性门控才能试用。

这项工作由 [SIG Node](https://github.com/kubernetes/community/tree/master/sig-node) 与 [SIG Storage](https://github.com/kubernetes/community/tree/master/sig-storage) 作为 [KEP #4639](https://github.com/kubernetes/enhancements/issues/4639) 的一部分完成。

### 通过 Pod 状态暴露设备健康信息

通过 Pod 状态暴露设备健康信息，作为新的 Alpha 特性在 v1.31 中加入，默认关闭。

在 Kubernetes v1.31 之前，要判断某个 Pod 是否关联到出故障的设备，需要使用 [PodResources API](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/device-plugins/#monitoring-device-plugin-resources)。

启用该特性后，每个 Pod 的 `.status` 中会为每个容器状态新增 `allocatedResourcesStatus` 字段。`allocatedResourcesStatus` 字段会报告分配给该容器的每个设备的健康信息。

这项工作由 [SIG Node](https://github.com/kubernetes/community/tree/master/sig-node) 作为 [KEP #4680](https://github.com/kubernetes/enhancements/issues/4680) 的一部分完成。

### 基于选择器的更细粒度授权

该特性允许 webhook 授权器以及未来的（但目前尚未设计的）in-tree 授权器，在请求使用标签和/或字段选择器时，允许 **list** 与 **watch** 请求。例如，现在授权器可以表达：该用户不能列出所有 Pod，但可以列出 `.spec.nodeName` 匹配某个特定值的所有 Pod。又如，允许用户 watch 某个命名空间下所有*未*被标记为 `confidential: true` 的 Secret。结合 CRD 字段选择器（在 v1.31 中也进入 Beta），就可以写出更安全的按节点扩展。

这项工作由 [SIG Auth](https://github.com/kubernetes/community/tree/master/sig-auth) 作为 [KEP #4601](https://github.com/kubernetes/enhancements/issues/4601) 的一部分完成。

### 对匿名 API 访问的限制

通过启用特性门控 `AnonymousAuthConfigurableEndpoints`，用户现在可以用认证配置文件来配置匿名请求可以访问哪些端点。这让用户能够保护自己免受 RBAC 配置错误的影响——这类错误可能给匿名用户带来对集群的广泛访问权限。

这项工作由 [SIG Auth](https://github.com/kubernetes/community/tree/master/sig-auth) 作为 [KEP #4633](https://github.com/kubernetes/enhancements/issues/4633) 的一部分完成。

## 1.31 中的晋级、弃用与移除

### 晋级为 Stable

这里列出所有晋级为 Stable（也称为*正式可用*）的特性。包含新特性以及从 Alpha 晋级到 Beta 的完整更新列表，请参阅发布说明。

本版本共有 11 项增强晋升为 Stable：

- [PersistentVolume 最后阶段转换时间](https://github.com/kubernetes/enhancements/issues/3762)
- [指标基数强制约束](https://github.com/kubernetes/enhancements/issues/2305)
- [kube-proxy 入站连接可靠性提升](https://github.com/kubernetes/enhancements/issues/3836)
- [在设备插件 API 中加入 CDI 设备](https://github.com/kubernetes/enhancements/issues/4009)
- [cgroup v1 支持进入维护模式](https://github.com/kubernetes/enhancements/issues/4569)
- [AppArmor 支持](https://github.com/kubernetes/enhancements/issues/24)
- [PodDisruptionBudget 的 PodHealthyPolicy](https://github.com/kubernetes/enhancements/issues/3017)
- [Job 的可重试与不可重试 Pod 失败](https://github.com/kubernetes/enhancements/issues/3329)
- [弹性索引 Job](https://github.com/kubernetes/enhancements/issues/3715)
- [允许 StatefulSet 控制起始副本序号](https://github.com/kubernetes/enhancements/issues/3335)
- [ReplicaSet 缩容时随机选择 Pod](https://github.com/kubernetes/enhancements/issues/2185)

### 弃用与移除

随着 Kubernetes 不断发展成熟，为了项目整体的健康度，一些特性会被弃用、移除，或被更好的实现替代。关于这一流程的更多细节，请参阅 Kubernetes 的[弃用与移除策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)。

#### cgroup v1 进入维护模式

随着 Kubernetes 持续演化并适应容器编排不断变化的格局，社区决定在 v1.31 中把 cgroup v1 支持移入维护模式。这一转变与整个行业向 [cgroup v2](https://kubernetes.io/docs/concepts/architecture/cgroups/) 迁移的方向一致，后者提供更好的功能、可扩展性以及更一致的接口。Kubernetes 的维护模式意味着不会再有新特性被加入 cgroup v1 支持。关键的安全修复仍会提供，但 bug 修复现在属于尽力而为——重大问题若可行会被修复，但有些问题可能一直悬而未决。

建议你尽早开始切换到 cgroup v2。这一迁移取决于你的架构，包括确认底层操作系统与容器运行时支持 cgroup v2，以及测试工作负载以验证工作负载和应用在 cgroup v2 下运行正常。

请通过提交 [issue](https://github.com/kubernetes/kubernetes/issues/new/choose) 报告你遇到的任何问题。

这项工作由 [SIG Node](https://github.com/kubernetes/community/tree/master/sig-node) 作为 [KEP #4569](https://github.com/kubernetes/enhancements/issues/4569) 的一部分完成。

#### 关于 SHA-1 签名支持的说明

在 [go1.18](https://go.dev/doc/go1.18#sha1)（2022 年 3 月发布）中，`crypto/x509` 库开始拒绝使用 SHA-1 哈希函数签名的证书。尽管 SHA-1 已被公认不安全、且公共信任的证书颁发机构自 2015 年起就不再签发 SHA-1 证书，但在 Kubernetes 场景中仍可能存在这样的情况：用户自备的证书由私有 CA 使用 SHA-1 签名，并被用于 Aggregated API Server 或 webhook。如果你此前依赖 SHA-1 证书，必须在环境中显式设置 `GODEBUG=x509sha1=1` 才能重新启用该支持。

考虑到 Go 对 GODEBUG 的[兼容性策略](https://go.dev/blog/compat)，`x509sha1` 这个 GODEBUG 以及对 SHA-1 证书的支持将在 **go1.24** 中[彻底消失](https://tip.golang.org/doc/go1.23)，该版本计划于 2025 年上半年发布。如果你依赖 SHA-1 证书，请现在就开始迁移。

关于 SHA-1 支持终止的时间线、Kubernetes 计划何时采用 go1.24，以及如何通过指标和审计日志检测 SHA-1 证书的使用，请参阅 [Kubernetes issue #125689](https://github.com/kubernetes/kubernetes/issues/125689)。

#### 弃用 Node 的 `status.nodeInfo.kubeProxyVersion` 字段（[KEP 4004](https://github.com/kubernetes/enhancements/issues/4004)）

Node 的 `.status.nodeInfo.kubeProxyVersion` 字段在 Kubernetes v1.31 中已被弃用，并将在后续版本中移除。弃用的原因是这个字段的值过去（现在也一样）并不准确：该字段由 kubelet 设置，而 kubelet 并没有关于 kube-proxy 版本、甚至 kube-proxy 是否在运行的可靠信息。

`DisableNodeKubeProxyVersion` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)在 v1.31 中默认置为 `true`，kubelet 将不再尝试为其对应的 Node 设置 `.status.kubeProxyVersion` 字段。

#### 移除所有云厂商的 in-tree 集成

正如[此前一篇文章](https://kubernetes.io/blog/2024/05/20/completing-cloud-provider-migration/)所强调的，v1.31 发布已移除最后残留的云厂商 in-tree 集成支持。这并不意味着你无法再与云厂商集成，而是你现在**必须**采用推荐的外部集成方式。有些集成属于 Kubernetes 项目本身，有些则是第三方软件。

这个里程碑标志着所有云厂商集成从 Kubernetes 核心外部化的过程（[KEP-2395](https://github.com/kubernetes/enhancements/blob/master/keps/sig-cloud-provider/2395-removing-in-tree-cloud-providers/README.md)）已经完成——该过程始于 Kubernetes v1.26。这一变更让 Kubernetes 更接近一个真正厂商中立的平台。

关于云厂商集成的更多细节，请阅读我们的 [v1.29 云厂商集成特性博客](https://kubernetes.io/blog/2023/12/14/cloud-provider-integration-changes/)。关于 in-tree 代码移除的更多背景，建议查看 [v1.29 弃用博客](https://kubernetes.io/blog/2023/11/16/kubernetes-1-29-upcoming-changes/#removal-of-in-tree-integrations-with-cloud-providers-kep-2395-https-kep-k8s-io-2395)。

后一篇博客还包含了对需要迁移到 v1.29 及更高版本的用户有用的信息。

#### 移除 in-tree 厂商特性门控

在 Kubernetes v1.31 中，以下 Alpha 特性门控已被移除：`InTreePluginAWSUnregister`、`InTreePluginAzureDiskUnregister`、`InTreePluginAzureFileUnregister`、`InTreePluginGCEUnregister`、`InTreePluginOpenStackUnregister` 与 `InTreePluginvSphereUnregister`。这些特性门控的引入，是为了便于测试「把 in-tree 卷插件从代码库中移除」的场景，而无需真正移除它们。由于 Kubernetes 1.30 已弃用这些 in-tree 卷插件，这些门控变得冗余、不再有意义。唯一仍在的 CSI 迁移门控是 `InTreePluginPortworxUnregister`，它将继续保持 Alpha，直到 Portworx 的 CSI 迁移完成、其 in-tree 卷插件可以移除。

#### 移除 kubelet `--keep-terminated-pod-volumes` 命令行参数

kubelet 的 `--keep-terminated-pod-volumes` 参数早在 2017 年就被弃用，v1.31 发布已将其移除。

更多细节见 PR [#122082](https://github.com/kubernetes/kubernetes/pull/122082)。

#### 移除 CephFS 卷插件

[CephFS 卷插件](https://kubernetes.io/docs/concepts/storage/volumes/#cephfs)在本版本中被移除，`cephfs` 卷类型不再可用。

建议改用 [CephFS CSI 驱动](https://github.com/ceph/ceph-csi/)作为第三方存储驱动。如果你在把集群升级到 v1.31 之前使用了 CephFS 卷插件，必须重新部署应用以使用新驱动。

CephFS 卷插件在 v1.28 中已被正式标记为弃用。

#### 移除 Ceph RBD 卷插件

v1.31 发布移除了 [Ceph RBD 卷插件](https://kubernetes.io/docs/concepts/storage/volumes/#rbd)及其 CSI 迁移支持，`rbd` 卷类型不再可用。

建议在集群中改用 [RBD CSI 驱动](https://github.com/ceph/ceph-csi/)。如果你在把集群升级到 v1.31 之前使用了 Ceph RBD 卷插件，必须重新部署应用以使用新驱动。

Ceph RBD 卷插件在 v1.28 中已被正式标记为弃用。

#### 弃用 kube-scheduler 中的非 CSI 卷限制插件

v1.31 发布将弃用所有非 CSI 的卷限制调度插件，并从[默认插件](https://kubernetes.io/docs/reference/scheduling/config/)中移除若干早已弃用的插件，包括：

- `AzureDiskLimits`
- `CinderLimits`
- `EBSLimits`
- `GCEPDLimits`

建议改用 `NodeVolumeLimits` 插件，因为上述卷类型都已完成 CSI 迁移，`NodeVolumeLimits` 能够承担与被移除插件相同的功能。如果你在[调度器配置](https://kubernetes.io/docs/reference/scheduling/config/)中显式使用了这些插件，请替换为 `NodeVolumeLimits`。`AzureDiskLimits`、`CinderLimits`、`EBSLimits`、`GCEPDLimits` 将在未来版本中被移除。

这些插件自 Kubernetes v1.14 起就已弃用，因此将从默认调度器插件列表中移除。

### 发布说明与必需的升级操作

在[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.31.md)中查看 Kubernetes v1.31 发布的完整细节。

#### 启用 `SchedulerQueueingHints` 时调度器现在使用 QueueingHint

调度器新增了支持，开始使用为 Pod/Updated 事件注册的 QueueingHint，来判断对先前不可调度 Pod 的更新是否已使其变为可调度。该新支持在特性门控 `SchedulerQueueingHints` 启用时生效。

此前，当不可调度的 Pod 被更新时，调度器总是把 Pod 放回队列（`activeQ` / `backoffQ`）。然而并非所有对 Pod 的更新都能让 Pod 变得可调度，尤其是考虑到如今许多调度约束是不可变的。在新行为下，一旦不可调度的 Pod 被更新，调度队列会用 QueueingHint(s) 检查该更新是否可能让 Pod 变得可调度，并且只有在至少一个 QueueingHint 返回 `Queue` 时才把它们重新入队到 `activeQ` 或 `backoffQ`。

下图对比两种行为：

![开启 SchedulerQueueingHints 后，不可调度 Pod 的更新不再无条件入队，而是先经过 QueueingHint 判断——判断依据从「有更新」变成「更新可能有用」。](/images/posts/kubernetes/590-kubernetes-v1-31-release/03-queueing-hint.svg)

**自定义调度器插件开发者需要采取的行动**：
如果插件对 Pod 的拒绝可以通过更新未调度的 Pod 本身来解除，那么插件必须为 Pod/Update 事件实现 QueueingHint。举例：假设你开发了一个自定义插件，它拒绝带有 `schedulable=false` 标签的 Pod。由于带有 `schedulable=false` 标签的 Pod 在该标签被移除后就变得可调度，这个插件就应为 Pod/Update 事件实现 QueueingHint，在未调度 Pod 上发生此类标签变更时返回 Queue。更多细节见 PR [#122234](https://github.com/kubernetes/kubernetes/pull/122234)。

#### 移除 kubelet --keep-terminated-pod-volumes 命令行参数

kubelet 的 `--keep-terminated-pod-volumes` 参数早在 2017 年就被弃用，v1.31 发布已将其移除。

更多细节见 PR [#122082](https://github.com/kubernetes/kubernetes/pull/122082)。

## 可用性

Kubernetes v1.31 可在 [GitHub](https://github.com/kubernetes/kubernetes/releases/tag/v1.31.0) 或 [Kubernetes 下载页](https://kubernetes.io/releases/download/)下载。

想开始使用 Kubernetes，请查看这些[交互式教程](https://kubernetes.io/docs/tutorials/)，或使用 [minikube](https://minikube.sigs.k8s.io/) 运行本地 Kubernetes 集群。你也可以用 [kubeadm](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm/) 轻松安装 v1.31。

## 发布团队

Kubernetes 之所以可能，离不开社区的支持、承诺与辛勤工作。每个发布团队都由专注的社区志愿者组成，他们协同工作，构建出你所依赖的 Kubernetes 发布中的各个部分。这需要来自社区各个角落的专业技能，从代码本身到文档与项目管理。

我们要感谢整个[发布团队](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.31/release-team.md)，感谢他们为向社区交付 Kubernetes v1.31 发布而付出的无数小时的努力。发布团队的成员从第一次担任 shadow 的新人，到经历过多个发布周期锤炼的资深团队负责人都有。特别感谢我们的发布负责人 Angelos Kolaitis，感谢他支持我们走过一个成功的发布周期、为我们发声、确保我们每个人都能以最好的方式做出贡献，并推动我们改进发布流程。

## 项目活跃度

CNCF 的 K8s DevStats 项目汇总了许多与 Kubernetes 及各子项目活跃度相关的有趣数据点。这涵盖从个人贡献到参与贡献的公司数量，展示了为演进这一生态所投入努力的深度与广度。

在 v1.31 发布周期（共 14 周，5 月 7 日至 8 月 13 日）中，我们看到来自 113 家不同公司、528 位个人对 Kubernetes 的贡献。

在整个云原生生态中，我们有 379 家公司、共 2268 位贡献者——这意味着相比上一个发布周期，个人贡献者数量增长了惊人的 63%！

数据来源：

- [为 Kubernetes 做贡献的公司](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&from=1715032800000&to=1723586399000&var-period=d28&var-repogroup_name=Kubernetes&var-repo_name=kubernetes%2Fkubernetes)
- [整体生态贡献](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&from=1715032800000&to=1723586399000&var-period=d28&var-repogroup_name=All&var-repo_name=kubernetes%2Fkubernetes)

我们所说的贡献，是指某人提交 commit、做代码评审、发表评论、创建 issue 或 PR、评审 PR（包括博客与文档），或对 issue 和 PR 发表评论。

如果你有兴趣贡献，请访问[这一页](https://www.kubernetes.dev/docs/guide/#getting-started)开始。

[查看 DevStats](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&var-period=m&var-repogroup_name=All) 以进一步了解 Kubernetes 项目与社区的整体活跃度。

## 活动更新

探索 2024 年 8 月至 11 月即将举行的 Kubernetes 与云原生活动，包括 KubeCon、KCD 以及其他全球知名会议。保持关注，与 Kubernetes 社区互动。

**2024 年 8 月**

- [**KubeCon + CloudNativeCon + Open Source Summit China 2024**](https://events.linuxfoundation.org/kubecon-cloudnativecon-open-source-summit-ai-dev-china/)：2024 年 8 月 21–23 日 | 香港
- [**KubeDay Japan**](https://events.linuxfoundation.org/kubeday-japan/)：2024 年 8 月 27 日 | 日本东京

**2024 年 9 月**

- [**KCD Lahore - Pakistan 2024**](https://community.cncf.io/events/details/cncf-kcd-lahore-presents-kcd-lahore-pakistan-2024/)：2024 年 9 月 1 日 | 巴基斯坦拉合尔
- [**KuberTENes Birthday Bash Stockholm**](https://community.cncf.io/events/details/cncf-stockholm-presents-kubertenes-birthday-bash-stockholm-a-couple-of-months-late/)：2024 年 9 月 5 日 | 瑞典斯德哥尔摩
- [**KCD Sydney '24**](https://community.cncf.io/events/details/cncf-kcd-australia-presents-kcd-sydney-24/)：2024 年 9 月 5–6 日 | 澳大利亚悉尼
- [**KCD Washington DC 2024**](https://community.cncf.io/events/details/cncf-kcd-washington-dc-presents-kcd-washington-dc-2024/)：2024 年 9 月 24 日 | 美国华盛顿特区
- [**KCD Porto 2024**](https://community.cncf.io/events/details/cncf-kcd-porto-presents-kcd-porto-2024/)：2024 年 9 月 27–28 日 | 葡萄牙波尔图

**2024 年 10 月**

- [**KCD Austria 2024**](https://community.cncf.io/events/details/cncf-kcd-austria-presents-kcd-austria-2024/)：2024 年 10 月 8–10 日 | 奥地利维也纳
- [**KubeDay Australia**](https://events.linuxfoundation.org/kubeday-australia/)：2024 年 10 月 15 日 | 澳大利亚墨尔本
- [**KCD UK - London 2024**](https://community.cncf.io/events/details/cncf-kcd-uk-presents-kubernetes-community-days-uk-london-2024/)：2024 年 10 月 22–23 日 | 英国大伦敦

**2024 年 11 月**

- [**KubeCon + CloudNativeCon North America 2024**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/)：2024 年 11 月 12–15 日 | 美国盐湖城
- [**Kubernetes on EDGE Day North America**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/kubernetes-on-edge-day/)：2024 年 11 月 12 日 | 美国盐湖城

## 即将举行的发布网络研讨会

欢迎在 2024 年 9 月 12 日（星期四）太平洋时间上午 10 点，与 Kubernetes v1.31 发布团队成员一起了解本版本的主要特性，以及有助于规划升级的弃用与移除事项。更多信息与注册方式，请访问 CNCF Online Programs 站点上的[活动页面](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cncf-live-webinar-kubernetes-131-release/)。

## 参与进来

参与 Kubernetes 最简单的方式，是加入与你兴趣相符的众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）之一。有什么想向 Kubernetes 社区广播的内容？在我们每周的[社区会议](https://github.com/kubernetes/community/tree/master/communication)以及下面的渠道分享你的声音。感谢你持续的反馈与支持。

- 在 X 上关注 [@Kubernetesio](https://x.com/kubernetesio) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 上参与社区讨论
- 在 [Slack](http://slack.k8s.io/) 上加入社区
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)
- 在[博客](https://kubernetes.io/blog/)上了解更多 Kubernetes 正在发生的事
- 进一步了解 [Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)

---

## 总结

- **45 项增强、11 项 Stable**，但真正会影响日常运维的不是数量，而是两处默认值变化：cgroup v1 退入维护模式，以及 nftables 后端在 kube-proxy 中默认启用。前者要求操作系统与运行时侧做好切换，后者要求网络插件兼容性与 NodePort 行为先做验证。
- **存储与网络的「在线变更」能力在补齐**：多 Service CIDR 让 Service 网段可以零停机扩缩，VolumeAttributesClass 让卷的 IO 参数可以线上调整。这些过去都要靠重建集群或迁移数据才能完成。
- **DRA 的重构是本次最重要的一次模型变更**：结构化参数把分配决策搬到调度阶段，使「设备是否够用」成为调度器可计算的事实，也让控制面与 kubelet 允许版本偏差；classic DRA 退到 `DRAControlPlaneController` 门控之后。
- **安全侧的改动都是「缩小默认攻击面」**：匿名访问端点可配置、授权器可按标签/字段选择器放行 list 与 watch、`ServiceAccountTokenNodeBinding` 让 token 可以只绑定到节点而非 Pod。三者都在减少「过度授权」的可能性。
- **升级前必查清单**：确认 cgroup v2 是否已就绪、CephFS / Ceph RBD 卷是否已迁移到 CSI、调度器配置里是否还残留非 CSI 卷限制插件、监控是否还在读已被弃用的 `kubeProxyVersion`。
- **社区数据值得注意**：云原生生态的个人贡献者同比增加 63%，而 Kubernetes 仓库本身是 113 家公司、528 位个人——增长更多发生在周边生态而非主干仓库。

一句话概括：v1.31 没有颠覆性变化，但它把「资源分配」「Service 网段」「卷参数」这些原本只能静态规划的维度，逐项改成了可以在线调整的对象。
