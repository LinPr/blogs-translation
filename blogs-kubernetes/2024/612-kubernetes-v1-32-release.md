# Kubernetes v1.32：Penelope

> 原文标题：Kubernetes v1.32: Penelope
> 原文链接：https://kubernetes.io/blog/2024/12/11/kubernetes-v1-32-release/
> 发布日期：2024-12-11
> 原文作者：Kubernetes v1.32 Release Team

---

## 核心要点

- v1.32 共纳入 **44 项增强**：13 项升入 Stable、12 项进入 Beta、19 项进入 Alpha；代号 **Penelope**，是 Kubernetes 第一个十年里的最后一个版本。
- 13 项 Stable 中含 Memory Manager、Topology Manager 多 NUMA 对齐、StatefulSet 创建的 PVC 自动回收、自定义资源字段选择器、带节点名的 ServiceAccount token 等。
- **旧的 DRA 实现被整体移除**，KEP-4381 的 Structured Parameter 成为唯一底座；核心部分在这一版进入 Beta，调度器与 Cluster Autoscaler 可无第三方驱动模拟 claim 分配。
- Alpha 亮点三件套：**异步抢占**（把删 Pod 的 API 调用移出调度主路径）、**CEL 驱动的 MutatingAdmissionPolicy**（替代 mutating webhook）、**Pod 级资源规格**（整 Pod 共享一份 requests/limits）。
- 唯一 API 移除是 `flowcontrol.apiserver.k8s.io/v1beta3`（FlowSchema / PriorityLevelConfiguration），请改用 v1.29 起可用的 v1。
- 14 周发布周期（9 月 9 日至 12 月 11 日）内，**125 家公司、559 名个人**向 Kubernetes 提交贡献；整个云原生生态为 433 家公司、2441 名贡献者，贡献量环比 +7%。

## 导读

这是 Kubernetes 第 32 个大版本，也是它十周年之年的收官版本。文章要回答的是：这一版里哪些东西真的改变了集群的默认行为，哪些还只是尝鲜开关。结论是稳定性工作集中在节点侧（Memory Manager GA、多 NUMA 对齐、内存卷按 Pod 限额伸缩），而 DRA 则经历了一次彻底换底座——老实现被删、Structured Parameter 顶上；Alpha 侧最能影响未来架构的是异步抢占与 CEL 变更准入。读完你能判断升级前必须检查哪些字段、以及哪些新特性值得提前在测试集群验证。

---

宣布 Kubernetes v1.32 发布：Penelope！

与往次发布一致，Kubernetes v1.32 引入了新的 Stable、Beta 与 Alpha 特性。持续交付高质量版本，印证了我们开发周期的强度与社区充满活力的支持。本次发布共包含 44 项增强。其中 13 项毕业为 Stable，12 项进入 Beta，19 项进入 Alpha。

## 发布主题与徽标

Kubernetes v1.32 的发布主题是「Penelope」。

如果说 Kubernetes 在古希腊语中意为「舵手」，那么在这个版本里我们从这个源头出发，回望 Kubernetes 的过去十年与我们的成就：每个发布周期都是一段旅程，就像《奥德赛》里的 Penelope，织了十年——每晚拆掉白天织好的部分——每个版本也都在增加新特性、移除另一些，只不过这里的目的清晰得多：持续改进 Kubernetes。v1.32 是 Kubernetes 迎来第一个十年纪念的年内最后一个版本，我们想借此致敬所有加入这支全球 Kubernetes 船员的人——他们在云原生的海面上穿行，历经艰险与挑战：愿我们继续共同编织 Kubernetes 的未来。

## 近期关键特性的更新

### 关于 DRA 增强的说明

本次发布与上一版一样，Kubernetes 项目继续为 Dynamic Resource Allocation（DRA）提出一系列增强，它是 Kubernetes 资源管理体系的关键组件。这些增强旨在提升对需要专用硬件（如 GPU、FPGA 与网络适配器）的工作负载进行资源分配的灵活性与效率。这些特性对机器学习或高性能计算这类用例尤其有用。让 DRA 得以运转的核心部分——结构化参数支持——已升入 Beta（详见下文的「结构化参数支持」）。

### 节点侧的体验改进与 sidecar 容器更新

[SIG Node](https://github.com/kubernetes/community/tree/master/sig-node) 在 KEP 之外还有以下亮点：

1. systemd watchdog 能力现在被用于在 kubelet 健康检查失败时重启它，同时限制给定时间窗口内的最大重启次数。这提升了 kubelet 的可靠性。更多细节见 PR [#127566](https://github.com/kubernetes/kubernetes/pull/127566)。
2. 遇到镜像拉取退避（image pull back-off）错误时，Pod 状态里显示的消息被改进得更易读，并指出 Pod 处于该状态的具体原因。发生镜像拉取退避时，错误会被追加到 Pod 规格的 `status.containerStatuses[*].state.waiting.message` 字段，`reason` 字段为 `ImagePullBackOff`。这个改动给你更多上下文，帮你定位问题根因。更多细节见 PR [#127918](https://github.com/kubernetes/kubernetes/pull/127918)。
3. sidecar 容器特性的目标是在 v1.33 毕业为 Stable。想了解剩余工作项与用户反馈，见 issue [#753](https://github.com/kubernetes/enhancements/issues/753#issuecomment-2350136594) 中的评论。

## 毕业为 Stable 的特性亮点

*以下是从 v1.32 发布后已稳定的改进中选取的一部分。*

### 自定义资源字段选择器

自定义资源字段选择器允许开发者为自定义资源添加字段选择器，与内置 Kubernetes 对象已有的能力保持一致。这让自定义资源的过滤更高效、更精确，也促进了更好的 API 设计实践。

这项工作由 [SIG API Machinery](https://github.com/kubernetes/community/tree/master/sig-api-machinery) 作为 [KEP #4358](https://github.com/kubernetes/enhancements/issues/4358) 的一部分完成。

### 支持为内存支撑的卷指定大小

这个特性让内存支撑的卷（memory-backed volume）可以按 Pod 的资源限额动态设定大小，提升了工作负载的可移植性与整体节点资源利用率。

这项工作由 [SIG Node](https://github.com/kubernetes/community/tree/master/sig-node) 作为 [KEP #1967](https://github.com/kubernetes/enhancements/issues/1967) 的一部分完成。

### 绑定 ServiceAccount token 的改进

在 ServiceAccount token 的 claims 中加入节点名，允许用户在授权与准入（ValidatingAdmissionPolicy）阶段使用这份信息。此外，这项改进还能防止 ServiceAccount 凭据成为节点的权限提升路径。

这项工作由 [SIG Auth](https://github.com/kubernetes/community/tree/master/sig-auth) 作为 [KEP #4193](https://github.com/kubernetes/enhancements/issues/4193) 的一部分完成。

### 结构化授权配置

可以在 API server 中配置多个 authorizer，以支持结构化的授权决策，并且在 webhook 中支持 CEL 匹配条件。这项工作由 [SIG Auth](https://github.com/kubernetes/community/tree/master/sig-auth) 作为 [KEP #3221](https://github.com/kubernetes/enhancements/issues/3221) 的一部分完成。

### 自动回收 StatefulSet 创建的 PVC

由 StatefulSet 创建的 PersistentVolumeClaim（PVC）在不再需要时会被自动删除，同时确保在 StatefulSet 更新与节点维护期间数据仍然持久。这个特性简化了 StatefulSet 的存储管理，降低了 PVC 成为孤儿的风险。

这项工作由 [SIG Apps](https://github.com/kubernetes/community/tree/master/sig-apps) 作为 [KEP #1847](https://github.com/kubernetes/enhancements/issues/1847) 的一部分完成。

## 毕业为 Beta 的特性亮点

*以下是从 v1.32 发布后已进入 beta 的改进中选取的一部分。*

### Job API 的 managed-by 机制

Job 的 `managedBy` 字段在 v1.32 中升入 beta。这个特性让外部控制器（例如 [Kueue](https://kueue.sigs.k8s.io/)）能够管理 Job 的同步，为与高级工作负载管理系统集成提供了更大的灵活性。

这项工作由 [SIG Apps](https://github.com/kubernetes/community/tree/master/sig-apps) 作为 [KEP #4368](https://github.com/kubernetes/enhancements/issues/4368) 的一部分完成。

### 仅对已配置的端点允许匿名认证

这个特性让管理员可以指定哪些端点允许匿名请求。例如，管理员可以选择只允许匿名访问 `/healthz`、`/livez`、`/readyz` 这类健康检查端点，同时确保即使有人误配了 RBAC，其他集群端点或资源也不会被匿名访问。

这项工作由 [SIG Auth](https://github.com/kubernetes/community/tree/master/sig-auth) 作为 [KEP #4633](https://github.com/kubernetes/enhancements/issues/4633) 的一部分完成。

### kube-scheduler 中用于精确重新入队的逐插件回调函数

这个特性通过逐插件的回调函数（QueueingHint）做出更高效的调度重试决策，从而提升调度吞吐。所有插件现在都有了 QueueingHint。

这项工作由 [SIG Scheduling](https://github.com/kubernetes/community/tree/master/sig-scheduling) 作为 [KEP #4247](https://github.com/kubernetes/enhancements/issues/4247) 的一部分完成。

### 从卷扩容失败中恢复

这个特性让用户可以在卷扩容失败后，改用更小的目标容量重试从而恢复。这项增强让卷扩容更有韧性、更可靠，降低了过程中数据丢失或损坏的风险。

这项工作由 [SIG Storage](https://github.com/kubernetes/community/tree/master/sig-storage) 作为 [KEP #1790](https://github.com/kubernetes/enhancements/issues/1790) 的一部分完成。

### 卷组快照

这个特性引入了 VolumeGroupSnapshot API，让用户可以把多个卷作为一个整体做快照，确保这些卷之间的数据一致性。

这项工作由 [SIG Storage](https://github.com/kubernetes/community/tree/master/sig-storage) 作为 [KEP #3476](https://github.com/kubernetes/enhancements/issues/3476) 的一部分完成。

### 结构化参数支持

Dynamic Resource Allocation（DRA）的核心部分——结构化参数支持——升入 beta。这让 kube-scheduler 与 Cluster Autoscaler 可以直接模拟 claim 分配，而不需要第三方驱动。这些组件现在可以基于集群当前状态预测资源请求是否可以被满足，而不必真的提交分配。通过消除对第三方驱动验证或测试分配的需求，这个特性改善了资源分布的规划与决策，让调度与扩缩容流程更高效。

> 💡 **译注**：这里的关键词是「模拟」。老版 DRA 下，驱动是唯一知道设备能否分配的实体，调度器要做一次「预分配」就只能真的调 API 去试，失败了再回滚——集群规模的扩缩容会被这一来一回的往返拖慢。改成结构化参数后，参数是纯数据（如「需要一块型号 X 的 GPU」），调度器在内存里就能判断能不能满足，CA 也才能算出「再加一台机器是否够用」。这也是老实现必须删除的原因：两种模型对资源可用性的可见性根本不同。

这项工作由 WG Device Management（一个由 [SIG Node](https://github.com/kubernetes/community/tree/master/sig-node)、[SIG Scheduling](https://github.com/kubernetes/community/tree/master/sig-scheduling) 与 [SIG Autoscaling](https://github.com/kubernetes/community/tree/master/sig-autoscaling) 组成的跨职能团队）作为 [KEP #4381](https://github.com/kubernetes/enhancements/issues/4381) 的一部分完成。

### 标签与字段选择器授权

标签与字段选择器现在可以参与授权决策。node authorizer 会自动利用这一点，把节点限制为只能 list 或 watch 自己的 Pod。Webhook authorizer 也可以更新为基于所用的标签或字段选择器来限制请求。

这项工作由 [SIG Auth](https://github.com/kubernetes/community/tree/master/sig-auth) 作为 [KEP #4601](https://github.com/kubernetes/enhancements/issues/4601) 的一部分完成。

## 新增 Alpha 特性的亮点

*以下是从 v1.32 引入的 alpha 特性中选取的关键改进。*

### Kubernetes 调度器中的异步抢占

Kubernetes 调度器增强了异步抢占（Asynchronous Preemption），通过在后台异步处理抢占操作来提升调度吞吐。抢占通过驱逐低优先级 Pod 确保高优先级 Pod 拿到所需资源，但这个流程过去包含删 Pod 的 API 调用等重量级操作，会拖慢调度器。有了这项增强，这类任务现在被并行处理，调度器可以无延迟地继续调度其他 Pod。在高 Pod 周转率或调度频繁失败的集群里，这项改进尤其有价值，能让调度过程更高效、更有韧性。

这项工作由 [SIG Scheduling](https://github.com/kubernetes/community/tree/master/sig-scheduling) 作为 KEP [#4832](https://github.com/kubernetes/enhancements/issues/4832) 的一部分完成。

### 使用 CEL 表达式的变更型准入策略

这个特性利用了 CEL 的对象实例化与 JSON Patch 策略，结合 Server Side Apply 的合并算法。它简化了策略定义、减少了变更冲突、提升了准入控制性能，同时为 Kubernetes 里更健壮、更可扩展的策略框架打下基础。

Kubernetes API server 现在支持基于 Common Expression Language（CEL）的变更型准入策略（Mutating Admission Policy），为变更型准入 webhook 提供了一个轻量、高效的替代方案。有了这项增强，管理员可以用 CEL 声明变更，例如设置标签、为字段提供默认值、注入 sidecar，只需简单的声明式表达式。这种方式降低了运维复杂度、免去了 webhook 的需求，并直接集成在 kube-apiserver 内，提供更快、更可靠的进程内变更处理。

这项工作由 [SIG API Machinery](https://github.com/kubernetes/community/tree/master/sig-api-machinery) 作为 [KEP #3962](https://github.com/kubernetes/enhancements/issues/3962) 的一部分完成。

### Pod 级资源规格

这项增强通过在 Pod 级别设置资源 requests 与 limits，为 Pod 内所有容器创建一份可动态共享的资源池，从而简化 Kubernetes 中的资源管理。对于容器资源需求波动较大或存在突发性的工作负载，这尤其有价值，因为它能把过度配置降到最低，提升整体资源效率。

通过在 Pod 级别利用 Linux cgroup 设置，Kubernetes 确保这些资源限额被强制执行，同时让紧耦合的容器更有效地协作而不撞上人为设定的限制。重要的是，这个特性对现有的容器级资源配置保持向后兼容，用户可以逐步采用，不打断当前工作流或已有配置。

对多容器 Pod 来说这是显著的改进，因为它降低了跨容器管理资源分配的运维复杂度。对紧耦合的应用（例如 sidecar 架构，其中容器共享工作负载或依赖彼此可用性才能达到最佳表现）来说，它也带来了性能提升。

这项工作由 [SIG Node](https://github.com/kubernetes/community/tree/master/sig-node) 作为 [KEP #2837](https://github.com/kubernetes/enhancements/issues/2837) 的一部分完成。

### 允许 PreStop hook 的 sleep 动作为零值

这项增强让 Kubernetes 中 PreStop 生命周期钩子的 sleep 时长可以设为零秒，为资源校验与定制提供一个更灵活的空操作选项。此前尝试为 sleep 动作定义零值会导致校验错误，限制了它的使用。有了这次更新，用户可以把零秒时长配置为合法的 sleep 设置，在需要时实现立即执行与终止的行为。

这项增强是向后兼容的，作为由 `PodLifecycleSleepActionAllowZero` 特性门控控制的选入特性引入。对于需要用 PreStop hook 做校验或准入 webhook 处理、但并不需要真正 sleep 的场景，这个改动尤其有益。通过与 Go 的 `time.After` 函数的能力对齐，这次更新简化了配置，也扩展了 Kubernetes 工作负载的可用性。

这项工作由 [SIG Node](https://github.com/kubernetes/community/tree/master/sig-node) 作为 [KEP #4818](https://github.com/kubernetes/enhancements/issues/4818) 的一部分完成。

### DRA：资源 claim 状态的标准化网络接口数据

这项增强新增了一个字段，允许驱动为 ResourceClaim 中每个已分配对象上报特定的设备状态数据。它还确立了一种表示网络设备信息的标准化方式。

这项工作由 [SIG Network](https://github.com/kubernetes/community/tree/master/sig-network) 作为 [KEP #4817](https://github.com/kubernetes/enhancements/issues/4817) 的一部分完成。

### 核心组件新增 statusz 与 flagz 端点

你可以为核心组件启用两个新的 HTTP 端点：`/statusz` 与 `/flagz`。它们通过让人了解组件运行的版本（例如 Golang 版本）、运行时长细节，以及该组件启动时使用的命令行参数，提升了集群的可调试性，让运行时问题与配置问题都更容易诊断。

这项工作由 [SIG Instrumentation](https://github.com/kubernetes/community/tree/master/sig-instrumentation) 作为 [KEP #4827](https://github.com/kubernetes/enhancements/issues/4827) 与 [KEP #4828](https://github.com/kubernetes/enhancements/issues/4828) 的一部分完成。

### Windows 反击！

Kubernetes 集群中 Windows 节点的优雅关机支持已经加上。在此版本之前，Kubernetes 为 Linux 节点提供了优雅节点关机功能，但缺少 Windows 上的对等支持。这项增强让 Windows 节点上的 kubelet 能正确处理系统关机事件，从而确保跑在 Windows 节点上的 Pod 被优雅终止，让工作负载可以在不中断的情况下被重新调度。这项改进提升了包含 Windows 节点的集群的可靠性与稳定性，在计划内维护或任何系统更新期间尤其如此。

此外，Windows 节点也获得了 CPU 与内存亲和性支持，涉及对 CPU manager、memory manager 与 topology manager 的改进。

这项工作分别由 [SIG Windows](https://github.com/kubernetes/community/tree/master/sig-windows) 作为 [KEP #4802](https://github.com/kubernetes/enhancements/issues/4802) 与 [KEP #4885](https://github.com/kubernetes/enhancements/issues/4885) 的一部分完成。

## 1.32 中的毕业、弃用与移除

### 毕业为 Stable

这里列出所有毕业为 stable（也被称为*普遍可用*）的特性。包含新特性与 alpha 到 beta 毕业的完整更新列表，请见发布说明。

本次发布共有 13 项增强升入 Stable：

- [结构化授权配置](https://github.com/kubernetes/enhancements/issues/3221)
- [绑定 ServiceAccount token 改进](https://github.com/kubernetes/enhancements/issues/4193)
- [自定义资源字段选择器](https://github.com/kubernetes/enhancements/issues/4358)
- [重试生成名称（Retry Generate Name）](https://github.com/kubernetes/enhancements/issues/4420)
- [让 Kubernetes 感知 LoadBalancer 行为](https://github.com/kubernetes/enhancements/issues/1860)
- [为 Pod 新增 `status.hostIPs` 字段](https://github.com/kubernetes/enhancements/issues/2681)
- [kubectl debug 的自定义 profile](https://github.com/kubernetes/enhancements/issues/4292)
- [Memory Manager](https://github.com/kubernetes/enhancements/issues/1769)
- [支持为内存支撑的卷指定大小](https://github.com/kubernetes/enhancements/issues/1967)
- [改进 Topology Manager 中的多 NUMA 对齐](https://github.com/kubernetes/enhancements/issues/3545)
- [把 Job 创建时间戳加入 Job 注解](https://github.com/kubernetes/enhancements/issues/4026)
- [为 StatefulSet 与 Indexed Job 添加 Pod 索引标签](https://github.com/kubernetes/enhancements/issues/4017)
- [自动回收 StatefulSet 创建的 PVC](https://github.com/kubernetes/enhancements/issues/1847)

### 弃用与移除

随着 Kubernetes 的发展与成熟，为了项目整体健康，一些特性可能被弃用、移除或替换为更好的方案。关于这个流程的更多细节，请见 Kubernetes 的[弃用与移除策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)。

#### 撤回旧的 DRA 实现

增强 [#3063](https://github.com/kubernetes/enhancements/issues/3063) 在 Kubernetes 1.26 中引入了 Dynamic Resource Allocation（DRA）。

然而在 Kubernetes v1.32 中，这套 DRA 方案会有重大变化。与原始实现相关的代码将被移除，留下 KEP [#4381](https://github.com/kubernetes/enhancements/issues/4381) 作为「新」的基础功能。

做出更换现有方案的决定，源于它与集群自动扩缩容不兼容——资源可用性是不透明的，让 Cluster Autoscaler 与控制器的决策变得复杂。新增的结构化参数模型取代了原有功能。

这次移除让 Kubernetes 能更可预测地处理新的硬件需求与资源 claim，绕过与 kube-apiserver 之间反复 API 调用的复杂性。

更多信息见增强 issue [#3063](https://github.com/kubernetes/enhancements/issues/3063)。

#### API 移除

[Kubernetes v1.32](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#v1-32) 中有一项 API 移除：

- FlowSchema 与 PriorityLevelConfiguration 的 `flowcontrol.apiserver.k8s.io/v1beta3` API 版本已被移除。为此做准备，你可以编辑现有 manifest，并重写客户端软件改用自 v1.29 起可用的 `flowcontrol.apiserver.k8s.io/v1` API 版本。所有已持久化的对象都可以通过新 API 访问。`flowcontrol.apiserver.k8s.io/v1beta3` 中值得注意的变化包括：PriorityLevelConfiguration 的 `spec.limited.nominalConcurrencyShares` 字段在未指定时只默认取 30，而显式写 0 不会被改成 30。

更多信息请参阅 [API 弃用指南](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#v1-32)。

### 发布说明与升级所需操作

在[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.32.md)中查看 Kubernetes v1.32 发布的完整细节。

## 可用性

Kubernetes v1.32 可在 [GitHub](https://github.com/kubernetes/kubernetes/releases/tag/v1.32.0) 或 [Kubernetes 下载页](https://kubernetes.io/releases/download/)下载。

想开始使用 Kubernetes，可以看这些[交互式教程](https://kubernetes.io/docs/tutorials/)，或用 [minikube](https://minikube.sigs.k8s.io/) 跑本地集群。你也可以用 [kubeadm](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm/) 轻松安装 v1.32。

## 发布团队

Kubernetes 的存在离不开社区的支助、投入与辛勤工作。每个发布团队都由专注的社区志愿者组成，他们共同构建构成你所依赖的 Kubernetes 发布版本的各个部分。这需要来自社区各个角落的专业技能，从代码本身到文档与项目管理。

我们要感谢整个[发布团队](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.32/release-team.md)为向社区交付 Kubernetes v1.32 所付出的时间与努力。发布团队的成员从第一次担任 shadow 的新人，到历经多个发布周期磨练的资深团队负责人都有。特别感谢我们的发布负责人 Frederico Muñoz，他以如此优雅的方式带领发布团队，以最审慎的态度处理一切事宜，确保这次发布顺利高效地执行。最后但同样重要的是，感谢所有发布成员——负责人与 shadow 一视同仁——以及以下 SIG 在这 14 周发布工作中取得的出色成果：

- [SIG Docs](https://github.com/kubernetes/community/tree/master/sig-docs)——在文档与博客评审方面提供基础支持，并与发布 Comms 与 Docs 持续协作；
- [SIG k8s Infra](https://github.com/kubernetes/community/tree/master/sig-k8s-infra) 与 [SIG Testing](https://github.com/kubernetes/community/tree/master/sig-testing)——在保持测试框架受控以及所有必要基础设施组件方面的出色工作；
- [SIG Release](https://github.com/kubernetes/community/tree/master/sig-release) 与所有发布经理——在整个发布编排过程中提供的难以置信的支持，以优雅而及时的方式处理哪怕最具挑战性的问题。

## 项目速度

CNCF 的 K8s [DevStats 项目](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&var-period=m&var-repogroup_name=All)汇总了与 Kubernetes 及各子项目速度相关的若干有趣数据点。这包括从个人贡献到参与公司数量的方方面面，展示了演进这个生态所投入努力的深度与广度。

在持续 14 周的 v1.32 发布周期中（9 月 9 日至 12 月 11 日），截至本文写作时，我们看到多达 125 家不同公司与 559 名个人向 Kubernetes 提交了贡献。

在整个云原生生态中，这个数字上升到 433 家公司、共 2441 名贡献者。与[上一个发布](https://kubernetes.io/blog/2024/08/13/kubernetes-v1-31-release/#project-velocity)周期相比，总贡献量增加了 7%，参与公司数量增加了 14%，显示出云原生项目背后强烈的兴趣与社区活力。

数据来源：

- [向 Kubernetes 贡献的公司](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&from=1725832800000&to=1733961599000&var-period=d28&var-repogroup_name=Kubernetes&var-repo_name=kubernetes%2Fkubernetes)
- [生态整体贡献](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&from=1725832800000&to=1733961599000&var-period=d28&var-repogroup_name=All&var-repo_name=kubernetes%2Fkubernetes)

这里的「贡献」指有人提交 commit、做代码评审、发表评论、创建 issue 或 PR、评审 PR（包括博客与文档），或对 issue 与 PR 发表评论。

如果你有兴趣贡献，请访问贡献者网站上的[入门](https://www.kubernetes.dev/docs/guide/#getting-started)。

查看 [DevStats](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&var-period=m&var-repogroup_name=All) 以了解更多关于 Kubernetes 项目与社区整体速度的信息。

## 活动更新

探索 2025 年 3 月至 6 月即将举行的 Kubernetes 与云原生活动，包括 KubeCon 与 KCD。保持了解，并与 Kubernetes 社区互动。

**2025 年 3 月**

- [**KCD - Kubernetes Community Days：中国北京**](https://www.cncf.io/kcds/)：3 月 | 中国北京
- [**KCD - Kubernetes Community Days：墨西哥瓜达拉哈拉**](https://www.cncf.io/kcds/)：2025 年 3 月 16 日 | 墨西哥瓜达拉哈拉
- [**KCD - Kubernetes Community Days：巴西里约热内卢**](https://www.cncf.io/kcds/)：2025 年 3 月 22 日 | 巴西里约热内卢

**2025 年 4 月**

- [**KubeCon + CloudNativeCon Europe 2025**](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe)：2025 年 4 月 1–4 日 | 英国伦敦
- [**KCD - Kubernetes Community Days：匈牙利布达佩斯**](https://www.cncf.io/kcds/)：2025 年 4 月 23 日 | 匈牙利布达佩斯
- [**KCD - Kubernetes Community Days：印度金奈**](https://www.cncf.io/kcds/)：2025 年 4 月 26 日 | 印度金奈
- [**KCD - Kubernetes Community Days：新西兰奥克兰**](https://www.cncf.io/kcds/)：2025 年 4 月 28 日 | 新西兰奥克兰

**2025 年 5 月**

- [**KCD - Kubernetes Community Days：芬兰赫尔辛基**](https://www.cncf.io/kcds/)：2025 年 5 月 6 日 | 芬兰赫尔辛基
- [**KCD - Kubernetes Community Days：美国旧金山**](https://www.cncf.io/kcds/)：2025 年 5 月 8 日 | 美国旧金山
- [**KCD - Kubernetes Community Days：美国奥斯汀**](https://community.cncf.io/events/details/cncf-kcd-texas-presents-kcd-texas-austin-2025/)：2025 年 5 月 15 日 | 美国奥斯汀
- [**KCD - Kubernetes Community Days：韩国首尔**](https://www.cncf.io/kcds/)：2025 年 5 月 22 日 | 韩国首尔
- [**KCD - Kubernetes Community Days：土耳其伊斯坦布尔**](https://www.cncf.io/kcds/)：2025 年 5 月 23 日 | 土耳其伊斯坦布尔
- [**KCD - Kubernetes Community Days：哥斯达黎加埃雷迪亚**](https://www.cncf.io/kcds/)：2025 年 5 月 31 日 | 哥斯达黎加埃雷迪亚
- [**KCD - Kubernetes Community Days：美国纽约**](https://www.cncf.io/kcds/)：5 月 | 美国纽约

**2025 年 6 月**

- [**KCD - Kubernetes Community Days：斯洛伐克布拉迪斯拉发**](https://www.cncf.io/kcds/)：2025 年 6 月 5 日 | 斯洛伐克布拉迪斯拉发
- [**KCD - Kubernetes Community Days：印度班加罗尔**](https://www.cncf.io/kcds/)：2025 年 6 月 6 日 | 印度班加罗尔
- [**KubeCon + CloudNativeCon China 2025**](https://events.linuxfoundation.org/kubecon-cloudnativecon-china/)：2025 年 6 月 10–11 日 | 香港
- [**KCD - Kubernetes Community Days：危地马拉安提瓜**](https://www.cncf.io/kcds/)：2025 年 6 月 14 日 | 危地马拉安提瓜
- [**KubeCon + CloudNativeCon Japan 2025**](https://events.linuxfoundation.org/kubecon-cloudnativecon-japan)：2025 年 6 月 16–17 日 | 日本东京
- [**KCD - Kubernetes Community Days：非洲尼日利亚**](https://www.cncf.io/kcds/)：2025 年 6 月 19 日 | 非洲尼日利亚

## 即将举行的发布网络研讨会

欢迎在 **2025 年 1 月 9 日（周四）17:00（UTC）** 与 Kubernetes v1.32 发布团队成员一起，了解本次发布的亮点，以及为规划升级所需的弃用与移除信息。更多信息与注册请访问 CNCF Online Programs 站点上的[活动页面](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cncf-live-webinar-kubernetes-132-release/)。

## 参与进来

参与 Kubernetes 最简单的方式，是加入与你兴趣相符的众多[特别兴趣小组](https://www.kubernetes.dev/community/community-groups/#special-interest-groups)（SIG）。

有什么想向 Kubernetes 社区广播的吗？在我们的每周[社区会议](https://github.com/kubernetes/community/tree/master/communication)上，或通过以下渠道分享你的声音。感谢你持续的反馈与支持。

- 在 Bluesky 上关注 [@Kubernetes.io](https://bsky.app/profile/did:plc:kyg4uikmq7lzpb76ugvxa6ul) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 上参与社区讨论
- 在 [Slack](http://slack.k8s.io/) 上加入社区
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)
- 在[博客](https://kubernetes.io/blog/)上了解更多 Kubernetes 的动态
- 了解[Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)的更多信息

---

## 总结

- **升级前只有一件必须做的事**：把 `flowcontrol.apiserver.k8s.io/v1beta3` 的 FlowSchema / PriorityLevelConfiguration 迁到 `v1`。这是本版唯一的 API 移除，其余都是增量。
- **DRA 换底座是这版最大的架构变动**：老实现（KEP-3063）被删，Structured Parameter（KEP-4381）成为唯一路径，其核心部分进 Beta。上生产前务必确认所用驱动已适配新模型，旧 CRD 里的字段不会自动迁移。
- **节点侧是这一版的稳定性主战场**：Memory Manager GA、多 NUMA 对齐、内存卷按 Pod 限额伸缩、Windows 优雅关机——都是「不改变 API 表面但减少边缘失败」的改动。
- **Alpha 里最值得关注的是「把重活移出关键路径」**：异步抢占把删 Pod 的 API 调用并行化，CEL 变更准入把 webhook 调用换成进程内求值，两者都在压调度与准入的尾延迟。
- **Pod 级资源规格改变的是多容器 Pod 的建模方式**：从「每个容器各自申请」变成「整 Pod 一个共享池」，对 sidecar 架构收益最大，但依赖实现方正确使用 Pod 级 cgroup。
- **社区规模仍然是 Kubernetes 的核心资产**：125 家公司、559 人参与贡献，云原生生态整体贡献量环比 +7%，这个数字比任何单项特性都更能说明项目的健康度。
