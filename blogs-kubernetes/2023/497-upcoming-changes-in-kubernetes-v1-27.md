# Kubernetes v1.27 中的移除项与重大变更

> 原文标题：Kubernetes Removals and Major Changes In v1.27
> 原文链接：https://kubernetes.io/blog/2023/03/17/upcoming-changes-in-kubernetes-v1-27/
> 发布日期：2023-03-17
> 原文作者：Harshita Sao

---

## 核心要点

- v1.27 **只移除一个 API 版本**：`CSIStorageCapacity` 的 `storage.k8s.io/v1beta1`，改用自 v1.24 起可用的 `storage.k8s.io/v1`。
- 移除的 12 个特性门控全部对应**已经 GA 的功能**：CSIMigration、CSIInlineVolume、EphemeralContainers、LocalStorageCapacityIsolation、NetworkPolicyEndPort、StatefulSetMinReadySeconds、IdentifyPodOS、DaemonSetUpdateSurge、ControllerManagerLeaderMigration，以及三个卷扩容门控。
- 4 个命令行参数被删：`--master-service-namespace`（kube-apiserver）、`--enable-taint-manager` 与 `--pod-eviction-timeout`（kube-controller-manager）、`--container-runtime`（kubelet）。
- seccomp 的 alpha 注解 `seccomp.security.alpha.kubernetes.io/pod` 与 `container.seccomp.security.alpha.kubernetes.io` 被彻底删除，Pod 必须改用 `securityContext.seccompProfile`。
- v1.27 的镜像不会发布到 `k8s.gcr.io`；从 4 月起 v1.24、v1.25、v1.26 的补丁版本也不再推旧仓库。
- 提前预告：v1.29 将不再提供 `flowcontrol.apiserver.k8s.io/v1beta2` 版本的 FlowSchema 与 PriorityLevelConfiguration。

## 导读

Kubernetes 每个版本都会发一篇这样的「移除清单」，它的价值不在于读一遍，而在于**在升级窗口之前**用来核对自己的清单、Helm chart 与启动参数。v1.27 的特点是「只删 API、不动功能」：唯一消失的 API 版本是已经弃用三个版本之久的 `CSIStorageCapacity/v1beta1`，剩下全是功能早已 GA、门控留着没意义的技术债清理。因此这篇文章真正会咬人的地方在两类东西上：一是如果你显式写了某个 `--feature-gates=XXX=false` 或 `--container-runtime=remote`，v1.27 会直接启动失败；二是如果你的 Pod 模板还在用 seccomp 注解而不是 `securityContext.seccompProfile`，注解现在会被静默忽略，安全策略可能悄悄失效。

---

随着 Kubernetes 的演进与成熟，为了项目的整体健康，一些特性会被弃用、移除，或被更好的方案取代。基于 v1.27 发布流程当前阶段可获得的信息——该流程仍在进行中，可能还会引入额外变更——本文梳理并描述 v1.27 发布计划中的部分变更。

## 关于 k8s.gcr.io 重定向到 registry.k8s.io 的说明

Kubernetes 项目使用一个社区自有的镜像仓库 `registry.k8s.io` 来托管容器镜像。**3 月 20 日，来自已过时的 [k8s.gcr.io](https://cloud.google.com/container-registry/) 仓库的全部流量将被重定向到 [registry.k8s.io](https://github.com/kubernetes/registry.k8s.io)**。已废弃的 `k8s.gcr.io` 仓库最终会被淘汰。

### 这项变更意味着什么

- 如果你是某个子项目的 maintainer，必须更新自己的清单和 Helm chart 以使用新仓库。
- Kubernetes v1.27 版本不会发布到旧仓库。
- 从 4 月起，v1.24、v1.25 和 v1.26 的补丁版本将不再发布到旧仓库。

关于这项变更以及受影响的用户该怎么做，我们有一篇[博客](https://kubernetes.io/blog/2023/03/10/image-registry-redirect/)写清了全部信息。

## Kubernetes API 的移除与弃用流程

Kubernetes 项目为特性制定了有据可查的[弃用策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)。该策略规定：稳定 API 只有在同一 API 的更新稳定版本可用时才可被弃用，且各稳定性级别的 API 都有最短存活期。被弃用的 API 已被标记为将在未来某个 Kubernetes 版本中移除，在真正移除前它仍然可用（至少自弃用起一年），但使用时会显示警告。已移除的 API 在当版本中不再可用，此时你必须迁移到替代方案。

- 正式可用（GA）或稳定 API 版本可以被标记为弃用，但不得在 Kubernetes 的同一个大版本内移除。
- Beta 或预发布 API 版本在弃用后必须继续支持 3 个版本。
- Alpha 或实验性 API 版本可以在任何版本中被移除，且无需事先的弃用公告。

无论 API 的移除是因为某个特性从 beta 晋升为稳定，还是因为这个 API 本身就没成功，所有移除都遵守这套弃用策略。每次移除 API 时，文档中都会说明迁移方案。

## Kubernetes v1.27 的 API 移除与其他变更

v1.27 的移除项可以按「形态」归成四类：API 版本、特性门控、命令行参数、注解。它们共同的背景是弃用策略对每一档稳定性级别给出的最短存活期：

![v1.27 的每一项移除都落在弃用策略的三档稳定性级别之内：唯一的 API 移除是已弃用三个版本的 CSIStorageCapacity/v1beta1，其余都是功能早已 GA 之后的技术债清理。](/images/posts/kubernetes/497-upcoming-changes-in-kubernetes-v1-27/01-removal-lifecycle.svg)

### 从 `CSIStorageCapacity` 移除 `storage.k8s.io/v1beta1`

[CSIStorageCapacity](https://kubernetes.io/docs/reference/kubernetes-api/config-and-storage-resources/csi-storage-capacity-v1/) API 通过 CSIStorageCapacity 对象对外暴露当前可用的存储容量，并改善使用延迟绑定（late binding）CSI 卷的 Pod 调度。CSIStorageCapacity 的 `storage.k8s.io/v1beta1` API 版本在 v1.24 被弃用，v1.27 起不再提供。

请把清单和 API 客户端迁移到 `storage.k8s.io/v1` API 版本，它自 v1.24 起可用。所有已持久化的对象都可以通过新 API 访问。

更多信息请参阅 [Storage Capacity Constraints for Pod Scheduling KEP](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/1472-storage-capacity-tracking)。

Kubernetes v1.27 不再移除其他 API；不过还有若干其他方面的东西将被移除。请继续往下读。

### 不再支持已弃用的 seccomp 注解

在 Kubernetes v1.19 中，[seccomp](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/135-seccomp)（secure computing mode）支持晋升为正式可用（GA）。这个特性通过限制 Pod（作用于其所有容器）或单个容器的系统调用来提升工作负载安全性。

对 alpha 阶段 seccomp 注解 `seccomp.security.alpha.kubernetes.io/pod` 和 `container.seccomp.security.alpha.kubernetes.io` 的支持自 v1.19 起就被弃用，现在已被彻底移除。创建带有 seccomp 注解的 Pod 时，seccomp 字段不再被自动填充。Pod 应改用对应的 Pod 或容器级别的 `securityContext.seccompProfile` 字段。

> 💡 **译注**：这里「不再自动填充」比「注解失效」更值得警惕。注解机制的工作方式是：准入阶段把注解翻译成 `seccompProfile` 字段。字段被去掉之后，注解就成了一段无人理会的字符串——Pod 仍能正常创建，也不会报错，但本来该被内核拦住的系统调用一个都不会被拦。这类「静默降级」是安全配置里最危险的一种，升级后必须用 `kubectl get pod -o yaml` 确认 `securityContext.seccompProfile` 真实存在，而不是假设旧注解还在生效。

### 移除若干卷扩容相关的特性门控

以下用于[卷扩容](https://github.com/kubernetes/enhancements/issues/284) GA 特性的特性门控将被移除，且不得再出现在 `--feature-gates` 参数中：

`ExpandCSIVolumes`
:   启用 CSI 卷扩容。

`ExpandInUsePersistentVolumes`
:   启用对使用中 PVC 的扩容。

`ExpandPersistentVolumes`
:   启用持久卷扩容。

### 移除 `--master-service-namespace` 命令行参数

kube-apiserver 接受一个已弃用的命令行参数 `--master-service-namespace`，用于指定在何处创建代表 API server 的、名为 `kubernetes` 的 Service。Kubernetes v1.27 将移除该参数，它自 v1.26 版本起已被弃用。

### 移除 `ControllerManagerLeaderMigration` 特性门控

[Leader Migration](https://github.com/kubernetes/enhancements/issues/2436) 提供一种机制：HA 集群在升级多副本控制平面时，可以通过两个组件之间的共享资源锁，在 `kube-controller-manager` 与 `cloud-controller-manager` 之间安全地迁移「云相关」控制器。

`ControllerManagerLeaderMigration` 特性自 v1.24 起为 GA，被无条件启用；v1.27 发布时将移除该特性门控选项。如果你显式设置过这个门控，需要把它从命令行参数或配置文件中删掉。

### 移除 `--enable-taint-manager` 命令行参数

kube-controller-manager 的命令行参数 `--enable-taint-manager` 已被弃用，将在 Kubernetes v1.27 中移除。它支持的特性——[基于污点的驱逐](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/#taint-based-evictions)——已经默认启用，在该参数移除后仍会隐式保持启用。

### 移除 `--pod-eviction-timeout` 命令行参数

已弃用的命令行参数 `--pod-eviction-timeout` 将从 kube-controller-manager 中移除。

### 移除 `CSI Migration` 特性门控

[CSI 迁移](https://github.com/kubernetes/enhancements/issues/625)计划允许从树内（in-tree）卷插件迁移到树外（out-of-tree）CSI 驱动。CSI 迁移自 Kubernetes v1.16 起正式可用，与之相关的 `CSIMigration` 特性门控将在 v1.27 中移除。

### 移除 `CSIInlineVolume` 特性门控

[CSI 临时卷（Ephemeral Volume）](https://github.com/kubernetes/kubernetes/pull/111258)特性允许在 Pod 规约中直接声明 CSI 卷，用于临时场景。借助挂载卷，它们可以把任意状态——配置、密钥、身份、变量或其他类似信息——直接注入 Pod 内部。该特性在 v1.25 晋升为 GA。因此 `CSIInlineVolume` 特性门控将在 v1.27 发布中移除。

### 移除 `EphemeralContainers` 特性门控

[临时容器（Ephemeral Container）](https://kubernetes.io/docs/concepts/workloads/pods/ephemeral-containers/)在 v1.25 晋升为 GA。这类容器生命周期短暂，运行在既有 Pod 的 namespace 内。临时容器通常由用户发起，用于观察其他 Pod 与容器的状态，以便排查与调试。对于 Kubernetes v1.27，临时容器的 API 支持被无条件启用，`EphemeralContainers` 特性门控将被移除。

### 移除 `LocalStorageCapacityIsolation` 特性门控

[本地临时存储容量隔离（Local Ephemeral Storage Capacity Isolation）](https://github.com/kubernetes/kubernetes/pull/111513)特性在 v1.25 转为 GA。该特性支持在 Pod 之间对本地临时存储（例如 `emptyDir` 卷）做容量隔离，从而对 Pod 消耗共享资源的行为施加硬限制。当本地临时存储的用量超过配置上限时，kubelet 会驱逐 Pod。该特性门控 `LocalStorageCapacityIsolation` 将在 v1.27 发布中移除。

### 移除 `NetworkPolicyEndPort` 特性门控

Kubernetes v1.25 把 NetworkPolicy 中的 `endPort` 晋升为 GA。支持 `endPort` 字段的 NetworkPolicy 提供方可以用它指定一个端口范围来应用网络策略。在此之前，每条 NetworkPolicy 只能针对单个端口。因此 `NetworkPolicyEndPort` 特性门控将在本版本中移除。

请注意 `endPort` 字段必须由 Network Policy 提供方支持。如果你的提供方不支持 `endPort`，而你在 Network Policy 中写了这个字段，该 Network Policy 仍会被创建，但只覆盖 port 字段（即单个端口）。

### 移除 `StatefulSetMinReadySeconds` 特性门控

对于属于某个 StatefulSet 的 Pod，只有在该 Pod 至少在你通过 [`minReadySeconds`](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/#minimum-ready-seconds) 指定的时长内都处于可用（并通过各类检查）状态，Kubernetes 才会把它标记为就绪。该特性在 Kubernetes v1.25 正式可用，`StatefulSetMinReadySeconds` 特性门控将被锁定为 true 并在 v1.27 发布中移除。

### 移除 `IdentifyPodOS` 特性门控

你可以为 Pod 指定操作系统，该特性的支持自 v1.25 发布起已稳定。Kubernetes v1.27 将移除 `IdentifyPodOS` 特性门控。

### 移除 `DaemonSetUpdateSurge` 特性门控

Kubernetes v1.25 还稳定了 DaemonSet Pod 的 surge 支持，其实现在于尽量缩短 DaemonSet 在滚动更新期间的停机时间。`DaemonSetUpdateSurge` 特性门控将在 Kubernetes v1.27 中移除。

### 移除 `--container-runtime` 命令行参数

kubelet 接受一个已弃用的命令行参数 `--container-runtime`，在 dockershim 代码被移除后，它唯一有效的取值是 `remote`。Kubernetes v1.27 将移除该参数，它自 v1.24 发布起已被弃用。

## 展望后续

计划在 Kubernetes v1.29 中进行的 [API 移除](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#v1-29)官方列表包括：

- FlowSchema 与 PriorityLevelConfiguration 的 `flowcontrol.apiserver.k8s.io/v1beta2` API 版本将在 v1.29 中不再提供。

## 想了解更多

弃用信息会在 Kubernetes 发布说明中公告。你可以查看以下版本的发布说明中关于待处理弃用的公告：

- [Kubernetes v1.23](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.23.md#deprecation)
- [Kubernetes v1.24](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.24.md#deprecation)
- [Kubernetes v1.25](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.25.md#deprecation)
- [Kubernetes v1.26](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.26.md#deprecation)

我们将随该版本的 CHANGELOG 正式公告 [Kubernetes v1.27](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.27.md#deprecation) 带来的弃用项。

关于弃用与移除流程的信息，请查看 Kubernetes 官方的[弃用策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/#deprecating-parts-of-the-api)文档。

---

## 总结

- **升级前的检查顺序**：先 grep 启动参数与 kubelet 配置里的 `--feature-gates`，把已删除的门控去掉；再检查 `--container-runtime`、`--master-service-namespace`、`--enable-taint-manager`、`--pod-eviction-timeout` 这四个参数——它们不会「自动兼容」，写了就是启动失败。
- **唯一需要改 YAML 的地方是 CSIStorageCapacity**：`storage.k8s.io/v1beta1` 不再提供服务，`kubectl get csistoragecapacities.v1beta1.storage.k8s.io` 会直接失败；必须先迁移到 `v1`，否则相关的延迟绑定调度链路会断。
- **seccomp 要主动核验**：注解被删后不会报错，只会静默失效。升级后用 `seccompProfile` 字段做一次实际校验，比信任旧清单安全得多。
- **「特性门控被移除」不等于「功能被移除」**：这 12 个门控对应的功能全部处于 GA 且默认开启，删门控只是防止有人把它关掉。反过来说，如果你依赖过 `--feature-gates=CSIInlineVolume=false` 这类关闭动作，v1.27 之后没有替代手段。
- **下一站是 v1.29**：`flowcontrol.apiserver.k8s.io/v1beta2` 已进入倒计时，用到 APF 自定义 FlowSchema 的集群应尽早迁到 `v1beta3`/`v1`。
