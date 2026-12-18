# Kubernetes v1.30：Uwubernetes

> 原文标题：Kubernetes v1.30: Uwubernetes
> 原文链接：https://kubernetes.io/blog/2024/04/17/kubernetes-v1-30-release/
> 发布日期：2024-04-17
> 原文作者：Kubernetes v1.30 Release Team

---

## 核心要点

- 本版本共包含 **45 项增强**：其中 **17 项转为 Stable**、**18 项进入 Beta**、**10 项进入 Alpha**。
- **Pod Scheduling Readiness**（KEP-3521）转 Stable，`.spec.schedulingGates` 正式成为 Pod API 的一部分，可让调度器跳过「资源还没准备好」的 Pod。
- **Contextual Logging**升为 Beta，通过 `WithValues` / `WithName` 把 service name、事务 ID 等上下文字段注入日志，便于跨分布式系统关联排查。
- **结构化认证配置**与**结构化授权配置**同时进入 Beta，授权链可串联多个 webhook、失败时显式 Deny，还能用 CEL 预过滤请求。
- SELinux 挂载选项从仅支持 ReadWriteOncePod 扩展到**所有卷**（Alpha，`SELinuxMount`），可为海量小文件卷省掉递归打标签的开销。
- 发布周期为 14 周（1 月 8 日至 4 月 17 日），共有来自 **863 家公司、1391 位个人**的贡献。

## 导读

这是 Kubernetes v1.30 的正式发布公告，代号 Uwubernetes。公告把 45 项增强按成熟度分成三段：已转 Stable 的、进 Beta 的、新进 Alpha 的，每项都点名对应的 SIG 与功能语义。真正值得升级前关注的是两处行动项：卷恢复时的 volume mode 转换现在默认被拒，需要外部组件配套升级；`SecurityContextDeny` 准入插件被移除，要换用 Pod Security Admission。公告后半段照例给出发布团队致谢、社区活跃度数据与后续活动安排。

---

正式宣布 Kubernetes v1.30 发布：Uwubernetes，史上最可爱的版本！

与以往各个版本一样，Kubernetes v1.30 引入了新的 Stable、Beta 与 Alpha 特性。这些高质量版本的持续交付，体现了我们开发周期的强劲，也体现了社区充满活力的支持。

本版本共包含 45 项增强。其中 17 项已转为 Stable，18 项进入 Beta，10 项进入 Alpha。

## 发布主题与 Logo

Kubernetes v1.30：*Uwubernetes*

Kubernetes v1.30 让你的集群更可爱！

Kubernetes 由来自世界各地、各行各业成千上万的人共同构建与发布。大多数贡献者做这些事并没有报酬；我们构建它，是为了好玩、为了解决问题、为了学点东西，或者只是单纯喜欢这个社区。我们中的许多人在这里找到了归属、朋友和职业方向。发布团队很荣幸能成为 Kubernetes 持续成长的一部分。

献给构建它的人、发布它的人，以及那些守护着我们所有集群在线的 furry 们——我们向你呈上 Kubernetes v1.30：Uwubernetes，迄今为止最可爱的版本。这个名字是「kubernetes」与「UwU」的混成词，后者是一种用来表达开心或可爱的颜文字。我们在这里找到了快乐，也把各自生活里的快乐带了进来，正是这些让这个社区如此古怪、美好而包容。我们非常高兴能与你分享我们的工作成果。

UwU ♥️

## 在 Kubernetes v1.30 中转 Stable 的改进

*以下挑选了 v1.30 发布后已转为 Stable 的部分改进。*

### kubelet 重启后更健壮的 VolumeManager 重建（[SIG Storage](https://github.com/kubernetes/community/tree/master/sig-storage)）

这是一次卷管理器的重构，让 kubelet 在启动过程中能够填充关于现有卷是如何挂载的更多信息。总体而言，这让 kubelet 重启或机器重启后的卷清理变得更健壮。

这对用户和集群管理员没有任何行为变化。我们使用了特性流程和特性门控 `NewVolumeManagerReconstruction`，以便在出问题时回退到旧行为。现在该特性已 Stable，特性门控被锁定，无法再禁用。

### 卷恢复过程中阻止未授权的 volume mode 转换（[SIG Storage](https://github.com/kubernetes/community/tree/master/sig-storage)）

从 Kubernetes v1.30 起，将快照恢复到 PersistentVolume 时，控制面会始终阻止未授权的 volume mode 变更。作为集群管理员，如果你确实需要在恢复时允许这类变更，必须给适当的主体身份授予权限（例如代表某个存储集成的 ServiceAccount）。

#### 警告：

**升级前必须采取行动。** `prevent-volume-mode-conversion` 特性标志在 external-provisioner `v4.0.0` 与 external-snapshotter `v7.0.0` 中默认启用。从 VolumeSnapshot 创建 PVC 时，volume mode 变更将被拒绝，除非你按 [external-provisioner 4.0.0](https://github.com/kubernetes-csi/external-provisioner/releases/tag/v4.0.0) 与 [external-snapshotter v7.0.0](https://github.com/kubernetes-csi/external-snapshotter/releases/tag/v7.0.0) 的「Urgent Upgrade Notes」章节执行相应步骤。

关于该特性的更多信息，另见[转换快照的 volume mode](https://kubernetes.io/docs/concepts/storage/volume-snapshots/#convert-volume-mode)。

### Pod 调度就绪度（[SIG Scheduling](https://github.com/kubernetes/community/tree/master/sig-scheduling)）

*Pod scheduling readiness* 在本次发布中转为 Stable——它此前在 Kubernetes v1.27 升为 Beta。

这个如今已 Stable 的特性让 Kubernetes 避免去尝试调度一个已经定义好的 Pod，而集群尚未准备好实际把它绑定到节点所需的资源。这并不是唯一的使用场景；对「一个 Pod 是否允许被调度」的自定义控制还能实现配额机制、安全控制等等。

关键在于，把这些 Pod 标记为免于调度，可以减少调度器本来要做的工作——不必反复折腾那些无法、或不愿意落到集群现有节点上的 Pod。如果你启用了[集群自动扩缩](https://kubernetes.io/docs/concepts/cluster-administration/cluster-autoscaling/)，使用调度门控不仅降低调度器负载，还能省钱：没有调度门控时，autoscaler 可能启动一个根本不需要启动的节点。

在 Kubernetes v1.30 中，通过指定（或移除）Pod 的 `.spec.schedulingGates`，你可以控制一个 Pod 何时才被认为可以被调度。这是一个 Stable 特性，如今已正式成为 Pod 的 Kubernetes API 定义的一部分。

> 💡 **译注**：调度门控之所以能省钱，是因为 autoscaler 的扩缩决策依赖「Pending 且不可调度」的 Pod。门控没打开时，这个 Pod 根本不该被算进扩容需求；否则 autoscaler 会为一组还在等外部依赖（比如数据卷、某个 Job 的上游）的 Pod 先买机器，等门控打开、Pod 真正跑起来之后这些机器又闲置。把「还不能调度」显式表达出来，等于给扩缩器一个准确的信号。

### PodTopologySpread 的 min domains（[SIG Scheduling](https://github.com/kubernetes/community/tree/master/sig-scheduling)）

PodTopologySpread 约束的 `minDomains` 参数在本次发布中转为 Stable，它允许你定义最小的域（domain）数量。该特性设计上与 Cluster Autoscaler 配合使用。

如果你此前尝试使用它，而当时已有的域数量不足，Pod 会被标记为不可调度。随后 Cluster Autoscaler 会在新的域中创建节点，最终你的 Pod 就会分散到足够多的域上。

### k/k 使用 Go workspaces（[SIG Architecture](https://github.com/kubernetes/community/tree/master/sig-architecture)）

Kubernetes 仓库现在使用 Go workspaces。这对最终用户应无任何影响，但对下游项目的开发者有影响。切换到 workspaces 导致 [k8s.io/code-generator](https://github.com/kubernetes/code-generator) 系列工具的若干标志（flag）出现破坏性变更。下游使用者应查看 [`staging/src/k8s.io/code-generator/kube_codegen.sh`](https://github.com/kubernetes/code-generator/blob/master/kube_codegen.sh) 了解这些变化。

关于变更的完整细节以及引入 Go workspaces 的原因，请阅读[在 Kubernetes 中使用 Go workspaces](https://www.kubernetes.dev/blog/2024/03/19/go-workspaces-in-kubernetes/)。

## 在 Kubernetes v1.30 中进入 Beta 的改进

*以下挑选了 v1.30 发布后已进入 Beta 的部分改进。*

### 节点日志查询（[SIG Windows](https://github.com/kubernetes/community/tree/master/sig-windows)）

为了帮助调试节点上的问题，Kubernetes v1.27 引入了一个特性，允许抓取节点上运行的服务的日志。要使用该特性，请确保该节点启用了 `NodeLogQuery` 特性门控，并且 kubelet 配置项 `enableSystemLogHandler` 与 `enableSystemLogQuery` 都设为 true。

v1.30 发布后，该特性进入 Beta（不过你仍然需要启用它才能使用）。

在 Linux 上，前提假定是服务日志可通过 journald 获取。在 Windows 上，前提假定是服务日志可在 application log provider 中获取。日志也可以通过读取 `/var/log/`（Linux）或 `C:\var\log\`（Windows）下的文件获得。更多信息见[日志查询](https://kubernetes.io/docs/concepts/cluster-administration/system-logs/#log-query)文档。

### CRD 校验棘轮（[SIG API Machinery](https://github.com/kubernetes/community/tree/master/sig-api-machinery)）

你需要启用 `CRDValidationRatcheting` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)才能使用该行为，启用后它作用于集群中所有 CustomResourceDefinition。

只要你启用了该特性门控，Kubernetes 就会为 CustomResourceDefinition 实现*校验棘轮*（validation ratcheting）。API server 愿意接受这样的资源更新：更新之后资源不合法，但前提是资源中每一个校验失败的部分都没有被本次更新改动。换句话说，资源中任何仍然不合法的部分必须是本来就已不合法。你不能用这个机制把合法资源更新成不合法的。

该特性让 CRD 作者能够在一定条件下放心地往 OpenAPIV3 schema 里添加新校验。用户可以安全地更新到新 schema，而不必提升对象的版本，也不会打断现有工作流。

### 上下文日志（[SIG Instrumentation](https://github.com/kubernetes/community/tree/master/sig-instrumentation)）

上下文日志（Contextual Logging）在本次发布中升为 Beta，让开发者和运维人员能够通过 `WithValues` 与 `WithName`，把 service name、事务 ID 这类可定制、可关联的上下文细节注入日志。这项增强简化了跨分布式系统的日志数据关联与分析，显著提升了排障效率。通过更清晰地呈现 Kubernetes 环境的运行情况，上下文日志让运维难题更易掌控，标志着 Kubernetes 可观测性向前迈出了显著一步。

> 💡 **译注**：这里的重点是「日志本身携带定位信息」。传统做法是在日志行里手动拼上 Pod 名或请求 ID，一旦调用链跨了几个组件就对不上；上下文日志把结构化字段挂在 context 上随调用传递，日志输出时自动带上，等于把关联性做进了 API 而不是靠约定。

### 让 Kubernetes 了解 LoadBalancer 的行为（[SIG Network](https://github.com/kubernetes/community/tree/master/sig-network)）

`LoadBalancerIPMode` 特性门控现在为 Beta，并已默认启用。该特性允许你为 `type` 设为 `LoadBalancer` 的 Service 设置 `.status.loadBalancer.ingress.ipMode`。`.status.loadBalancer.ingress.ipMode` 规定了负载均衡器 IP 的行为方式。它只能在与 `.status.loadBalancer.ingress.ip` 字段同时指定时设置。关于[指定负载均衡器状态的 IPMode](https://kubernetes.io/docs/concepts/services-networking/service/#load-balancer-ip-mode) 的更多细节见文档。

### 结构化认证配置（[SIG Auth](https://github.com/kubernetes/community/tree/master/sig-auth)）

*结构化认证配置*（Structured Authentication Configuration）在本次发布中转为 Beta。

Kubernetes 长期以来都需要一个更灵活、更可扩展的认证系统。现有系统虽然强大，但存在一些限制，使其在某些场景下难以使用。例如，无法使用多个同类型的认证器（比如多个 JWT 认证器），也无法在不重启 API server 的情况下修改配置。结构化认证配置特性是解决这些限制的第一步，它为 Kubernetes 的认证配置提供了一种更灵活、更可扩展的方式。更多细节见[结构化认证配置](https://kubernetes.io/docs/reference/access-authn-authz/authentication/#using-authentication-configuration)。

### 结构化授权配置（[SIG Auth](https://github.com/kubernetes/community/tree/master/sig-auth)）

*结构化授权配置*（Structured Authorization Configuration）在本次发布中转为 Beta。

Kubernetes 持续演进，以满足系统管理员和开发者各自复杂的需求。API server 授权是 Kubernetes 保障集群安全与完整性的关键一环。直到最近，kube-apiserver 中授权链的配置还相当刻板：仅限一组命令行标志，且授权链中只允许一个 webhook。这种方式虽然可用，却限制了集群管理员定义复杂、细粒度授权策略所需的灵活性。最新的结构化授权配置特性旨在彻底改变这一点：它引入一种更具结构、更通用的方式来配置授权链，重点在于支持多个 webhook 并提供显式的控制机制。更多细节见[结构化授权配置](https://kubernetes.io/docs/reference/access-authn-authz/authorization/#configuring-the-api-server-using-an-authorization-config-file)。

## 新的 Alpha 特性

### 加速递归 SELinux 标签变更（[SIG Storage](https://github.com/kubernetes/community/tree/master/sig-storage)）

从 v1.27 发布开始，Kubernetes 就已经包含一项优化：以常数时间给卷的内容设置 SELinux 标签。Kubernetes 通过一个挂载选项实现这种加速。较慢的旧行为要求容器运行时递归遍历整个卷，对每个文件和目录单独应用 SELinux 标签；当卷包含大量文件和目录时，这一差异尤其明显。

Kubernetes v1.27 将该特性转为 Beta，但仅限于 ReadWriteOncePod 卷。对应的特性门控是 `SELinuxMountReadWriteOncePod`。它在 v1.30 中仍默认启用，并保持 Beta。

Kubernetes v1.30 以 Alpha 形式把 SELinux 挂载选项的支持扩展到**所有**卷，使用一个单独的特性门控：`SELinuxMount`。当多个使用不同 SELinux 标签的 Pod 共享同一个卷时，该特性门控引入了行为变化。细节见 [KEP](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/1710-selinux-relabeling#behavioral-changes)。

我们强烈建议在启用 SELinux 的 Kubernetes 上运行的用户测试该特性，并在 [KEP issue](https://kep.k8s.io/1710) 上提供反馈。

| 特性门控 | v1.30 中的阶段 | 是否有行为变化 |
| --- | --- | --- |
| SELinuxMountReadWriteOncePod | Beta | 否 |
| SELinuxMount | Alpha | 是 |

要在所有卷上测试该特性，`SELinuxMountReadWriteOncePod` 与 `SELinuxMount` 两个特性门控都必须启用。

该特性对 Windows 节点、以及不支持 SELinux 的 Linux 节点没有影响。

### 递归只读（RRO）挂载（[SIG Node](https://github.com/kubernetes/community/tree/master/sig-node)）

本次发布以 Alpha 形式引入递归只读（Recursive Read-Only，RRO）挂载，为你的数据带来一层新的安全保障。该特性让你把卷及其子挂载都设为只读，防止意外修改。设想你部署了一个数据完整性至关重要的关键应用——RRO 挂载确保数据不被触碰，为集群安全加上一道额外保险。在管控严格的环境中，哪怕最细微的改动都可能带来重大影响，这一点尤为关键。

### Job 成功/完成策略（[SIG Apps](https://github.com/kubernetes/community/tree/master/sig-apps)）

从 Kubernetes v1.30 开始，索引 Job 支持 `.spec.successPolicy`，用于定义 Job 在什么条件下可以基于已成功的 Pod 判定为成功。它允许你定义两类判据：

- `succeededIndexes` 表示：当这些索引成功时，即使其他索引失败，Job 也可以被判定为成功。
- `succeededCount` 表示：当成功的索引数量达到该判据时，Job 可以被判定为成功。

Job 满足成功策略之后，Job 控制器会终止残留的 Pod。

### Service 的流量分布（[SIG Network](https://github.com/kubernetes/community/tree/master/sig-network)）

Kubernetes v1.30 以 Alpha 形式在 Service 中引入 `spec.trafficDistribution` 字段。它让你表达「流量应如何路由到 Service 端点」的偏好。[流量策略](https://kubernetes.io/docs/reference/networking/virtual-ips/#traffic-policies)关注的是严格的语义保证，而流量分布允许你表达*偏好*（例如优先路由到拓扑上更近的端点）。这有助于在性能、成本或可靠性上做优化。你可以在集群及其所有节点上启用 `ServiceTrafficDistribution` 特性门控来使用该字段。在 Kubernetes v1.30 中，支持以下字段值：

`PreferClose`：表示偏好将流量路由到与客户端拓扑上邻近的端点。「拓扑上邻近」的解释可能因实现而异，可以涵盖同一节点、同一机架、同一可用区、甚至同一区域内的端点。设置该值等于允许实现做出不同的权衡，例如优先考虑邻近性，而不是负载的均匀分布。如果这类权衡不可接受，你就不应设置该值。

如果该字段未设置，实现（如 kube-proxy）将采用其默认路由策略。

更多细节见[流量分布](https://kubernetes.io/docs/reference/networking/virtual-ips/#traffic-distribution)。

### 存储版本迁移（[SIG API Machinery](https://github.com/kubernetes/community/tree/master/sig-api-machinery)）

Kubernetes v1.30 引入了一个新的内置 API：*StorageVersionMigration*。Kubernetes 依赖 API 数据被主动重写，以支撑与静态存储（at rest storage）相关的某些维护活动。两个典型例子是存储资源的版本化 schema（即某个资源的首选存储 schema 从 v1 变为 v2）与静态加密（即根据数据加密方式的变化重写陈旧数据）。

StorageVersionMigration 是 Alpha API，此前以[树外（out of tree）](https://github.com/kubernetes-sigs/kube-storage-version-migrator)形式提供。

更多细节见[存储版本迁移](https://kubernetes.io/docs/tasks/manage-kubernetes-objects/storage-version-migration/)。

## Kubernetes v1.30 的转正、弃用与移除

### 转为 Stable

这里列出所有转为 Stable（也称为*正式可用*，general availability）的特性。包含新特性与 Alpha 转 Beta 的完整更新列表见[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.30.md)。

本版本共有 17 项增强升为 Stable：

- [基于容器资源的 Pod 自动扩缩](https://kep.k8s.io/1610)
- [从 KCCM 的 service controller 中移除临时节点谓词](https://kep.k8s.io/3458)
- [k/k 使用 Go workspaces](https://kep.k8s.io/4402)
- [减少基于 Secret 的 Service Account Token](https://kep.k8s.io/2799)
- [用于准入控制的 CEL](https://kep.k8s.io/3488)
- [基于 CEL 的准入 webhook 匹配条件](https://kep.k8s.io/3716)
- [Pod 调度就绪度](https://kep.k8s.io/3521)
- [PodTopologySpread 的 min domains](https://kep.k8s.io/3022)
- [卷恢复过程中阻止未授权的 volume mode 转换](https://kep.k8s.io/3141)
- [API Server 链路追踪](https://kep.k8s.io/647)
- [云上双栈的 --node-ip 处理](https://kep.k8s.io/3705)
- [AppArmor 支持](https://kep.k8s.io/24)
- [kubelet 重启后更健壮的 VolumeManager 重建](https://kep.k8s.io/3756)
- [kubectl delete：新增交互式（-i）标志](https://kep.k8s.io/3895)
- [指标基数限制](https://kep.k8s.io/2305)
- [为 Pod 新增 `status.hostIPs` 字段](https://kep.k8s.io/2681)
- [聚合发现（Aggregated Discovery）](https://kep.k8s.io/3352)

### 弃用与移除

#### 移除 SecurityContextDeny 准入插件（自 v1.27 起已弃用）

（[SIG Auth](https://github.com/kubernetes/community/tree/master/sig-auth)、[SIG Security](https://github.com/kubernetes/community/tree/master/sig-security) 与 [SIG Testing](https://github.com/kubernetes/community/tree/master/sig-testing)）
随 SecurityContextDeny 准入插件被移除，建议改用自 v1.25 起可用的 Pod Security Admission 插件。

## 发布说明

在[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.30.md)中查看 Kubernetes v1.30 的完整细节。

## 可用性

Kubernetes v1.30 可在 [GitHub](https://github.com/kubernetes/kubernetes/releases/tag/v1.30.0) 下载。要开始使用 Kubernetes，可以浏览这些[交互式教程](https://kubernetes.io/docs/tutorials/)，或用 [minikube](https://minikube.sigs.k8s.io/) 在本地运行 Kubernetes 集群。你也可以用 [kubeadm](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm/) 方便地安装 v1.30。

## 发布团队

Kubernetes 的诞生离不开社区的支持、投入与辛勤工作。每个发布团队都由投入的社区志愿者组成，他们一起构建构成你所依赖的 Kubernetes 版本的众多组成部分。这需要来自社区各个角落的人的专业技能，从代码本身到文档和项目管理。

我们要感谢整个[发布团队](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.30/release-team.md)，为把 Kubernetes v1.30 交付给社区所付出的日日夜夜。发布团队的成员从初次参与 shadow 的新人，到历经多个发布周期磨炼、再度回归的团队负责人都有。特别感谢我们的发布负责人 Kat Cosgrove，感谢她支持我们走完一个成功的发布周期、为我们发声、确保我们每个人都能以最好的方式做出贡献，并推动我们改进发布流程。

## 项目活跃度

CNCF 的 K8s DevStats 项目汇总了许多与 Kubernetes 及各子项目活跃度相关的有趣数据点，涵盖从个人贡献到参与公司数量等方方面面，展示了为演进这一生态所投入努力的深度与广度。

在 v1.30 发布周期中（历时 14 周，1 月 8 日至 4 月 17 日），我们看到来自 [863 家公司](https://k8s.devstats.cncf.io/d/9/companies-table?orgId=1&var-period_name=v1.29.0%20-%20now&var-metric=contributions)和 [1391 位个人](https://k8s.devstats.cncf.io/d/66/developer-activity-counts-by-companies?orgId=1&var-period_name=v1.29.0%20-%20now&var-metric=contributions&var-repogroup_name=Kubernetes&var-repo_name=kubernetes%2Fkubernetes&var-country_name=All&var-companies=All)的贡献。

## 活动更新

- KubeCon + CloudNativeCon China 2024 将于 2024 年 8 月 21 日至 23 日在香港举行！会议与注册的更多信息见[活动网站](https://events.linuxfoundation.org/kubecon-cloudnativecon-open-source-summit-ai-dev-china/)。
- KubeCon + CloudNativeCon North America 2024 将于 2024 年 11 月 12 日至 15 日在美国犹他州盐湖城举行！会议与注册的更多信息见[活动网站](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/)。

## 即将举行的发布网络研讨会

欢迎在 2024 年 5 月 23 日（星期四）太平洋时间上午 9 点，与 Kubernetes v1.30 发布团队成员一起了解本版本的主要特性，以及有助于规划升级的弃用与移除事项。更多信息与注册方式，请访问 CNCF Online Programs 站点上的[活动页面](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cncf-live-webinar-kubernetes-130-release/)。

## 参与进来

参与 Kubernetes 最简单的方式，是加入与你兴趣相符的众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）之一。有什么想向 Kubernetes 社区广播的内容？在我们每周的[社区会议](https://github.com/kubernetes/community/tree/master/communication)以及下面的渠道分享你的声音。感谢你持续的反馈与支持。

- 在 𝕏 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 上参与社区讨论
- 在 [Slack](http://slack.k8s.io/) 上加入社区
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)
- 在[博客](https://kubernetes.io/blog/)上了解更多 Kubernetes 正在发生的事
- 进一步了解 [Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)

*本博客于 2024 年 4 月 19 日更新，补充了最初未包含在发布博客中的两项变更。*

---

## 总结

- **升级前必须处理两件事**：卷恢复时的 volume mode 转换默认被拒（需升级 external-provisioner 至 v4.0.0、external-snapshotter 至 v7.0.0 并按升级说明授权）；`SecurityContextDeny` 准入插件被移除，改用 Pod Security Admission。
- **调度侧的两个 Stable 都指向「减少无效劳动」**：Pod Scheduling Readiness 让调度器跳过资源未就绪的 Pod，`minDomains` 让 PodTopologySpread 与 Cluster Autoscaler 配合时能先扩容再满足分布约束。
- **认证与授权的可配置性显著提升**：结构化认证配置解决「多个同类型认证器、改配置需重启」；结构化授权配置解决「只能一个 webhook、只能用命令行标志」。
- **安全增强走的是「减少特权落差」路线**：SELinux 挂载选项扩展到所有卷，避免递归打标签的开销；RRO 挂载让子挂载也真正只读。
- **存储与 API 层的长期负担被显式化**：StorageVersionMigration 把树外的迁移控制器收进内置 API，用于 schema 变更与静态加密重写这类必须主动重写数据的维护活动。

一句话概括：v1.30 没有颠覆性变化，但把「资源就绪」「授权链」「卷只读语义」这些长期靠约定兜住的地方，逐一变成了 API 里可声明的东西。
