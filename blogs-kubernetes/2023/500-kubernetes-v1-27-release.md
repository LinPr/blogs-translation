# Kubernetes v1.27：Chill Vibes

> 原文标题：Kubernetes v1.27: Chill Vibes
> 原文链接：https://kubernetes.io/blog/2023/04/11/kubernetes-v1-27-release/
> 发布日期：2023-04-11
> 原文作者：Kubernetes v1.27 Release Team

---

## 核心要点

- v1.27 是 2023 年第一个版本，共含 **60 项增强**：**18 项**进入 Alpha、**29 项**晋级 Beta、**13 项**晋级 Stable。
- 本次最安静的信号来自流程本身：增强冻结之后**没有收到任何例外（exception）申请**，这是有记录以来第一次；整个周期跑满 **14 周**（1 月 9 日 – 4 月 11 日），收到 **1020 家公司、1603 位个人**的贡献。
- 镜像仓库切换收尾：`k8s.gcr.io` 冻结，v1.27 不再发布到旧仓库，v1.24/1.25/1.26 的补丁版本在 4 月后也停止推送。
- **`SeccompDefault` 晋级 Stable**：kubelet 加 `--seccomp-default` 后默认使用 `RuntimeDefault` 而非 `Unconfined`，安全默认值变成一行开关。
- **9 项**晋级 Stable，包括 CronJob TimeZone、gRPC 探针、可配置的探针 grace period、OpenAPI v3、Node Topology Manager、SSA 未知字段校验、Job 可变调度指令、DownwardAPIHugePages、以及「停留在受支持的 Go 版本」。
- 移除项密集：`storage.k8s.io/v1beta1`、seccomp 注解、`--master-service-namespace` 等一批参数与 `CSI Migration`、`EphemeralContainers` 等 **9 个 feature gate** 被删除，升级前必须逐条核对。

## 导读

版本发布公告通常只有两类信息：哪些能力毕业了，哪些东西被删掉了。v1.27 的特殊之处在于第三类——流程上的变化。发布团队特意把主题定为「Chill Vibes」，因为这是第一个在增强冻结后零例外申请的版本，而这种平静来自幕后的流程改进，不是运气。内容侧的主线则是「安全默认值」和「调度表达力」：seccomp 默认化、`ReadWriteOncePod` 与调度抢占的配合、`matchLabelKeys` 让滚动升级后的拓扑分布不再失衡，以及 SELinux 卷重打标签从递归遍历改为挂载选项。同时这一版删掉的东西也值得逐条核对，尤其是那 9 个 feature gate。

---

宣布 Kubernetes v1.27 发布，这是 2023 年的第一个版本！

本次发布包含 60 项增强。其中 18 项进入 Alpha，29 项晋级 Beta，13 项晋级 Stable。

## 发布主题与 Logo

**Kubernetes v1.27：Chill Vibes**

Kubernetes v1.27 的主题是 *Chill Vibes*（松弛感）。

这听起来有点玩笑意味，但本次发布中确实有一些重要变化启发了这个主题。在一个典型的 Kubernetes 发布周期里，特性需要赶上若干截止时间才能被保留。如果某个特性错过了这些截止时间，还有一个例外（exception）流程可以走。处理这些例外是发布工作的常规部分。但 v1.27 是所有人记忆里第一个在增强冻结之后**没有收到任何例外申请**的版本。即便发布推进下去，事情也比我们习惯的平静得多。

这次能享受一个更平静的发布，有一个具体原因：所有人都在幕后为改进发布管理方式付出了努力。这正是这个主题要致敬的——那些为了让社区变得更好而默默做事的人。

特别感谢 [Britnee Laverack](https://www.instagram.com/artsyfie/) 设计了这个 Logo。Britnee 也是 [Kubernetes 1.24：Stargazer](https://kubernetes.io/blog/2022/05/03/kubernetes-1-24-release-announcement/#release-theme-and-logo) 的 Logo 设计者。

## 新特性（主要主题）

### 冻结 `k8s.gcr.io` 镜像仓库

用已经 GA 数月的 [registry.k8s.io](https://github.com/kubernetes/registry.k8s.io) 取代旧镜像仓库 [k8s.gcr.io](https://cloud.google.com/container-registry/)。`registry.k8s.io` 镜像仓库由 Kubernetes 项目创建并运营，完全由社区掌控。这意味着旧仓库 `k8s.gcr.io` 将被冻结，Kubernetes 及相关子项目不会再向旧仓库发布新镜像。

这次变更对贡献者意味着什么？

- 如果你是某个子项目的 maintainer，需要更新你的 manifest 和 Helm chart 改用新仓库。更多信息请查看这个[项目](https://github.com/kubernetes-sigs/community-images)。

这次变更对最终用户意味着什么？

- Kubernetes `v1.27` 版本不会发布到 `k8s.gcr.io` 仓库。
- `v1.24`、`v1.25`、`v1.26` 的补丁版本在 4 月之后不再发布到旧仓库。
- 从 v1.25 开始，默认镜像仓库已被设为 `registry.k8s.io`。该值在 kubeadm 与 kubelet 中可以覆盖，但把它设成 `k8s.gcr.io` 会让 4 月之后的新版本失败，因为它们不在旧仓库里。
- 如果你想提升集群可靠性、摆脱对社区自有仓库的依赖，或者你的 Kubernetes 运行在外部流量受限的网络中，应考虑自建本地镜像仓库镜像。一些云厂商可能提供托管方案。

### `SeccompDefault` 晋级 Stable

要使用 seccomp 配置默认化，你必须在需要启用它的每个节点上，用 `--seccomp-default` [命令行参数](https://kubernetes.io/docs/reference/command-line-tools-reference/kubelet/) 启动 kubelet。启用后，kubelet 将默认使用由容器运行时定义的 `RuntimeDefault` seccomp 配置，而不是 `Unconfined` 模式（即禁用 seccomp）。这些默认配置的目标是提供一组较强的安全默认值，同时保持工作负载的功能。不同容器运行时及其发布版本之间的默认配置可能有所差异。

关于可能的升级与降级策略的详细信息，可以参阅相关的 Kubernetes 增强提案（KEP）：[Enable seccomp by default](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2413-seccomp-by-default)。

> 💡 **译注**：为什么把 seccomp 默认值从 `Unconfined` 改成 `RuntimeDefault` 值得单独写一节？因为 seccomp 默认关闭时，容器里的进程可以调用宿主机内核暴露的**全部系统调用**；一旦运行时出现内核漏洞，逃逸的攻击面最大。改成 `RuntimeDefault` 后，默认拦掉一大批用不到的系统调用，攻击面显著收窄，而代价只是极少数需要冷门系统调用的工作负载要显式声明自己的 profile。关键是它**默认不开**：kubelet 必须带 `--seccomp-default` 启动，所以升级不会静默改变现有集群的行为。

### Job 的可变调度指令晋级 GA

这个特性在 v1.22 引入，最初是 beta 级别，现在已是 stable。大多数情况下，并行 Job 会希望 Pod 在带约束的条件下运行，比如全部在同一个 zone，或者全部在 GPU 型号 x 或 y 上，而不是两者混用。`suspend` 字段是实现这些语义的第一步。`suspend` 允许自定义队列控制器决定 Job 何时开始。但一旦 Job 被取消挂起，自定义队列控制器就无法影响 Job 的 Pod 最终落到哪里。

这个特性允许在 Job 启动前更新它的调度指令，这给自定义队列控制器提供了影响 Pod 放置位置的能力，同时把实际的 Pod 到节点分配工作交给 kube-scheduler。这只对从未被取消挂起过的、处于挂起状态的 Job 允许。Job 的 Pod 模板中可以更新的字段包括 node affinity、node selector、tolerations、labels、annotations 以及[调度门（scheduling gates）](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-scheduling-readiness/)。更多细节见 KEP：[Allow updating scheduling directives of jobs](https://github.com/kubernetes/enhancements/tree/master/keps/sig-scheduling/2926-job-mutable-scheduling-directives)。

### `DownwardAPIHugePages` 晋级 Stable

在 Kubernetes v1.20 中，[downward API](https://kubernetes.io/docs/concepts/workloads/pods/downward-api/) 增加了对 `requests.hugepages-<pagesize>` 和 `limits.hugepages-<pagesize>` 的支持，以与 cpu、memory、ephemeral storage 等其他资源保持一致。这个特性在本次发布中晋级 Stable。更多细节见 KEP：[Downward API HugePages](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2053-downward-api-hugepages)。

### Pod 调度就绪（Pod Scheduling Readiness）进入 Beta

Pod 创建后即处于可调度状态。Kubernetes 调度器会尽力为所有待处理的 Pod 找到节点。但在真实场景中，一些 Pod 可能长期停留在*缺少必要资源*（missing-essential-resources）状态。这些 Pod 实际上让调度器（以及 Cluster Autoscaler 这样的下游集成方）做了无谓的反复计算。

通过设置/移除 Pod 的 `.spec.schedulingGates`，你可以控制 Pod 何时可以被考虑调度。

`schedulingGates` 字段包含一组字符串，每个字符串字面量被视为一个必须在 Pod 被认为可调度之前满足的条件。该字段只能在 Pod 创建时初始化（由客户端设置，或在准入阶段被 mutate）。创建之后，每个 scheduling gate 可以按任意顺序移除，但不允许添加新的 scheduling gate。

### 通过 Kubernetes API 访问节点日志

这个特性帮助集群管理员调试节点上运行的服务，允许他们查询服务日志。要使用该特性，请确保该节点上启用了 `NodeLogQuery` [feature gate](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)，并且 kubelet 配置项 `enableSystemLogHandler` 和 `enableSystemLogQuery` 都设为 true。在 Linux 上，我们假定服务日志可通过 journald 获取；在 Windows 上，我们假定服务日志在 application log provider 中可用。你也可以从 Linux 的 `/var/log/` 与 Windows 的 `C:\var\log` 目录获取日志。

集群管理员可以在集群的所有节点上试用该 alpha 特性，也可以只在部分节点上试用。

### ReadWriteOncePod 持久卷访问模式进入 Beta

Kubernetes `v1.22` 为[持久卷](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#persistent-volumes)（PV）和[持久卷声明](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#persistentvolumeclaims)（PVC）引入了一个新的访问模式 `ReadWriteOncePod`。该访问模式让你可以把卷的访问限制在集群中的单个 Pod，确保同一时刻只有一个 Pod 可以写入该卷。这对要求单写者访问存储的有状态工作负载尤其有用。

ReadWriteOncePod 的 Beta 版本增加了对使用 ReadWriteOncePod PVC 的 Pod 的[调度器抢占](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/)支持。调度器抢占允许高优先级 Pod 抢占低优先级 Pod。例如，当一个使用 `ReadWriteOncePod` PVC 的 Pod（A）正在被调度时，如果发现另一个 Pod（B）正在使用同一个 PVC 且 Pod（A）优先级更高，调度器会返回 `Unschedulable` 状态并尝试抢占 Pod（B）。更多背景见 KEP：[ReadWriteOncePod PersistentVolume AccessMode](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/2485-read-write-once-pod-pv-access-mode)。

### 滚动升级后仍然遵守 Pod 拓扑分布

`matchLabelKeys` 是一组 Pod 标签键，用于选取参与分布计算的 Pod。这些键被用来从 Pod 标签中查找值；这些键值对标签会与 `labelSelector` 做 AND 运算，从而为即将到来的 Pod 选出用于分布计算的现有 Pod 集合。Pod 标签中不存在的键会被忽略。null 或空列表表示只按 `labelSelector` 匹配。

有了 `matchLabelKeys`，用户不必在不同修订版本之间更新 `pod.spec`。控制器/operator 只需为不同修订版本给同一个 `label` 键设置不同的值，调度器会根据 `matchLabelKeys` 自动获取这些值。例如，如果使用 Deployment，你可以用 Deployment 控制器自动添加的、以 `pod-template-hash` 为键的标签，来区分同一个 Deployment 中的不同修订版本。

### 使用挂载加速 SELinux 卷重打标签

本次发布中，为 Pod 使用的卷设置 SELinux 标签的方式晋级 Beta。这个特性通过以正确的 SELinux 标签挂载卷，而不是递归地修改卷上的每个文件，来加速容器启动。支持 SELinux 的 Linux 内核允许卷的首次挂载使用 `-o context=` 挂载选项为整个卷设置 SELinux 标签。这样一来，所有文件都会在恒定时间内获得指定的标签，无需递归遍历整个卷。

`context` 挂载选项不能应用于 bind mount 或对已挂载卷的重新挂载。对于 CSI 存储，卷的首次挂载由 CSI driver 完成，因此必须由 CSI driver 实际应用这个挂载选项。我们为 CSIDriver 对象新增了 `SELinuxMount` 字段，让 driver 可以声明自己是否支持 `-o context` 挂载选项。

如果 Kubernetes 知道某个 Pod 的 SELinux 标签，**并且**负责该 Pod 卷的 CSI driver 声明了 `SELinuxMount: true`，**并且**该卷的访问模式是 `ReadWriteOncePod`，那么 Kubernetes 会要求 CSI driver 用挂载选项 `context=` 挂载该卷，**并且**会告知容器运行时不要重新给卷内容打标签（因为所有文件已经带有正确的标签）。更多信息见 KEP：[Speed up SELinux volume relabeling using mounts](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/1710-selinux-relabeling)。

### 更健壮的 VolumeManager 重建进入 Beta

这是一次 volume manager 重构，允许 kubelet 在启动时补全关于现有卷如何挂载的额外信息。总体而言，这让卷清理更健壮。如果你在节点上启用 `NewVolumeManagerReconstruction` feature gate，kubelet 启动时就能获得更强的已挂载卷发现能力。

在 Kubernetes v1.25 之前，kubelet 在启动时对已挂载卷的发现使用不同的默认行为。如果你禁用这个 feature gate（默认启用），就会选择旧的发现行为。

在 Kubernetes v1.25 和 v1.26 中，这个行为开关是 `SELinuxMountReadWriteOncePod` feature gate 的一部分。

### 可变 Pod 调度指令进入 Beta

这个特性允许对因调度就绪门（scheduling readiness gate）而阻塞的 Pod，施加更严格的 node affinity/selector。它使得在 Pod 被允许调度之前可以修改其调度指令，让外部资源控制器能够影响 Pod 放置，同时把实际的 Pod 到节点分配交给 kube-scheduler。

这为给 Kubernetes 增加调度特性开辟了一种新模式：构建轻量级调度器来实现 kube-scheduler 不支持的特性，同时依赖现有的 kube-scheduler 支持全部上游特性并处理 Pod 到节点的绑定。如果自定义特性不需要实现调度插件（那意味着要重新构建并维护一个定制 kube-scheduler 二进制），这种模式应当成为首选。

### Kubernetes v1.27 中的特性晋级与废弃

#### 晋级 Stable

本次发布共有 9 项增强晋级 Stable：

- [供 kubectl 使用的默认容器注解](https://github.com/kubernetes/enhancements/issues/2227)
- [CronJob 的时区支持](https://github.com/kubernetes/enhancements/issues/3140)
- [暴露代表 Pod 模型的资源 requests 与 limits 指标](https://github.com/kubernetes/enhancements/issues/1748)
- [服务端未知字段校验（SSA）](https://github.com/kubernetes/enhancements/issues/2885)
- [Node Topology Manager](https://github.com/kubernetes/enhancements/issues/693)
- [为 `Pod.Spec.Container.{Liveness,Readiness,Startup}` 探针增加 gRPC 探针](https://github.com/kubernetes/enhancements/issues/2727)
- [为探针增加可配置的 grace period](https://github.com/kubernetes/enhancements/issues/2238)
- [OpenAPI v3](https://github.com/kubernetes/enhancements/issues/2896)
- [停留在受支持的 Go 版本上](https://github.com/kubernetes/enhancements/issues/3744)

#### 废弃与移除

本次发布移除了一些内容：

- [从 CSIStorageCapacity 中移除 `storage.k8s.io/v1beta1`](https://github.com/kubernetes/kubernetes/pull/108445)
- [移除对已废弃的 seccomp 注解的支持](https://github.com/kubernetes/kubernetes/pull/114947)
- [移除 `--master-service-namespace` 命令行参数](https://github.com/kubernetes/kubernetes/pull/112797)
- [移除 `ControllerManagerLeaderMigration` feature gate](https://github.com/kubernetes/kubernetes/pull/113534)
- [移除 `--enable-taint-manager` 命令行参数](https://github.com/kubernetes/kubernetes/pull/111411)
- [移除 `--pod-eviction-timeout` 命令行参数](https://github.com/kubernetes/kubernetes/pull/113710)
- [移除 `CSI Migration` feature gate](https://github.com/kubernetes/kubernetes/pull/110410)
- [移除 `CSIInlineVolume` feature gate](https://github.com/kubernetes/kubernetes/pull/111258)
- [移除 `EphemeralContainers` feature gate](https://github.com/kubernetes/kubernetes/pull/111402)
- [移除 `LocalStorageCapacityIsolation` feature gate](https://github.com/kubernetes/kubernetes/pull/111513)
- [移除 `NetworkPolicyEndPort` feature gate](https://github.com/kubernetes/kubernetes/pull/110868)
- [移除 `StatefulSetMinReadySeconds` feature gate](https://github.com/kubernetes/kubernetes/pull/110896)
- [移除 `IdentifyPodOS` feature gate](https://github.com/kubernetes/kubernetes/pull/111229)
- [移除 `DaemonSetUpdateSurge` feature gate](https://github.com/kubernetes/kubernetes/pull/111194)

## 发布说明

Kubernetes v1.27 发布的完整细节见[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.27.md)。

## 可用性

Kubernetes v1.27 可在 [GitHub](https://github.com/kubernetes/kubernetes/releases/tag/v1.27.0) 下载。要开始使用 Kubernetes，你可以用 [minikube](https://minikube.sigs.k8s.io/docs/)、[kind](https://kind.sigs.k8s.io/) 等在本地运行集群。也可以用 [kubeadm](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/create-cluster-kubeadm/) 轻松安装 v1.27。

## 发布团队

Kubernetes 的诞生离不开社区的支持、投入与辛勤工作。每个发布团队都由专注的社区志愿者组成，他们协作构建出你所依赖的 Kubernetes 发布版本的各个部分。这需要来自社区各个角落、具备专业技能的人，从代码本身到文档与项目管理。

特别感谢我们的发布负责人 Xander Grzywinski 带领我们完成了一个顺利且成功的发布周期，也感谢发布团队的所有成员互相支持、努力工作，为社区产出了 v1.27 版本。

## 生态动态

- KubeCon + CloudNativeCon Europe 2023 将于 2023 年 4 月 17 – 21 日在荷兰阿姆斯特丹举行！会议与注册的更多信息见[活动站点](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/)。
- cdCon + GitOpsCon 将于 2023 年 5 月 8 日和 9 日在加拿大温哥华举行！会议与注册的更多信息见[活动站点](https://events.linuxfoundation.org/cdcon-gitopscon/)。

## 项目速度

[CNCF K8s DevStats](https://k8s.devstats.cncf.io/d/12/dashboards?orgId=1&refresh=15m) 项目汇聚了许多与 Kubernetes 及各子项目推进速度相关的有趣数据点，从个人贡献到参与贡献的公司数量，展示了演进这个生态所投入努力的深度与广度。

在 [v1.27 发布周期](https://github.com/kubernetes/sig-release/tree/master/releases/release-1.27)（1 月 9 日至 4 月 11 日，持续 14 周）中，我们看到了来自 [1020 家公司](https://k8s.devstats.cncf.io/d/9/companies-table?orgId=1&var-period_name=v1.26.0%20-%20now&var-metric=contributions) 和 [1603 位个人](https://k8s.devstats.cncf.io/d/66/developer-activity-counts-by-companies?orgId=1&var-period_name=v1.26.0%20-%20now&var-metric=contributions&var-repogroup_name=Kubernetes&var-repo_name=kubernetes%2Fkubernetes&var-country_name=All&var-companies=All) 的贡献。

## 即将举行的发布网络研讨会

请于 2023 年 4 月 14 日（星期五）太平洋夏令时间上午 10 点加入 Kubernetes v1.27 发布团队的成员，了解本次发布的主要特性以及废弃与移除项，以便规划升级。更多信息与注册请访问 CNCF Online Programs 站点上的[活动页面](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cncf-live-webinar-kubernetes-v127-release/)。

## 参与进来

参与 Kubernetes 最简单的方式是加入众多与你兴趣相符的[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）。

有想向 Kubernetes 社区广播的内容？在我们的每周[社区会议](https://github.com/kubernetes/community/tree/master/communication)上发声，或通过以下渠道：

- 在 [Kubernetes Contributors 网站](https://www.kubernetes.dev/)了解更多关于为 Kubernetes 做贡献的信息。
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态。
- 在 [Discuss](https://discuss.kubernetes.io/) 上加入社区讨论。
- 在 [Slack](https://communityinviter.com/apps/kubernetes/community) 上加入社区。
- 在 [Server Fault](https://serverfault.com/questions/tagged/kubernetes) 上提问（或回答问题）。
- [分享](https://docs.google.com/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)你的 Kubernetes 故事。
- 在[博客](https://kubernetes.io/blog/)上阅读更多 Kubernetes 动态。
- 了解更多关于 [Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)的信息。

---

## 总结

- **流程比功能更值得记一笔**：增强冻结后零例外申请，说明发布管理的前置工作生效了；对使用者而言，这意味着这一版的特性集合更可预测。
- **升级前先核对移除清单**：9 个 feature gate 被删除，其中 `CSI Migration`、`EphemeralContainers`、`NetworkPolicyEndPort` 等如果你在清单或启动参数里显式写过，升级到 1.27 会直接报错。
- **镜像仓库切换在这一版收尾**：1.27 起 `k8s.gcr.io` 上没有新镜像，1.24–1.26 的补丁版本 4 月后也不再推送，硬编码旧地址的 manifest 需要改。
- **安全默认值在往前挪**：`SeccompDefault` 晋级 Stable 但默认不启用，`ReadWriteOncePod` 与调度抢占打通，SELinux 卷加标签从递归改成挂载，都是「默认更安全、但需要你显式打开」的模式。
- **调度表达力是另一条主线**：`schedulingGates` 与可变调度指令进入 Beta，让「外部控制器决定放不放、kube-scheduler 决定放哪里」成为一种受支持的架构模式，而不必自己 fork 调度器。

一句话概括：v1.27 没有颠覆性变化，它把前几个版本铺开的能力收口成默认值与稳定接口，同时删掉了一批本该删的东西。
