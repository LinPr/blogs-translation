# SELinux 卷标签变更转 GA（以及对 v1.37 的可能影响）

> 原文标题：SELinux Volume Label Changes goes GA (and likely implications in v1.37)
> 原文链接：https://kubernetes.io/blog/2026/04/22/breaking-changes-in-selinux-volume-labeling/
> 发布日期：2026-04-22
> 原文作者：Jan Šafránek（Red Hat）、Swathi Rao（Independent）

---

## 核心要点

- 如果你的节点在 SELinux enforcing 模式下运行 Kubernetes，需要提前规划：预计 **v1.37** 会默认开启 `SELinuxMount` 特性门控，v1.36 是审计并修好/退出的合适窗口。
- `SELinuxMount` 把「容器运行时递归给卷里每个文件重打标签」换成挂载时的 `mount -o context=<label>`，挂载耗时恒定、与文件数量无关。
- **破坏性变化**：同一卷以前可以给不同 SELinux 标签的 Pod 共用（靠不同 `subPath`，或特权/非特权混用），新模型下后到的一方会卡在 `ContainerCreating`，直到先到的一方被终止。
- Pod 新增 stable 字段 `spec.securityContext.seLinuxChangePolicy`，三个取值：不设置（默认）、`Recursive`（退出）、`MountOption`（显式要求挂载选项）。
- v1.36 新增可选的 `selinux-warning-controller`，通过 `--controllers=*,selinux-warning-controller` 启用，能提前把潜在冲突以 Event 和指标 `selinux_warning_controller_selinux_volume_conflict` 暴露出来。
- 升级前应同时看两个指标：`selinux_warning_controller_selinux_volume_conflict`（潜在冲突，带完整 Pod 名）与 `volume_manager_selinux_volume_context_mismatch_warnings_total`（真实会失败的 Pod 数，不带名字）。

## 导读

SELinux 卷标签这件事，性能收益和破坏性风险来自同一个设计选择：把「逐文件打标签」换成「整卷挂载时打标签」。前者能以 `subPath` 为粒度让不同标签的 Pod 共享一个卷，后者做不到——整卷只有一个标签视图，所以共享卷的 Pod 一旦标签不同，就会有一方永远起不来。这篇文章是 v1.36 的 GA 公告，但真正的重点在 v1.37：`SELinuxMount` 门控即将默认开启，作者给出了完整的五条件判定、三种 `seLinuxChangePolicy` 取值，以及一条「先开 warning controller、再查两个指标、最后升级」的路径。如果你的集群不用 SELinux，这篇文章可以直接跳过。

---

如果你在 Linux 上以 SELinux enforcing 模式运行 Kubernetes，请提前规划：未来某个版本（预计是 v1.37）会把 `SELinuxMount` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)默认打开。这让大多数工作负载的卷设置变快，但**它可能以微妙的方式破坏**那些仍依赖旧递归重标模型的应用程序（例如在同一节点上让特权 Pod 与非特权 Pod 共享一个卷）。Kubernetes v1.36 正是审计集群、修好问题或选择退出的合适版本。

如果你的节点不使用 SELinux，那对你没有任何变化：当 SELinux 在内核中不可用或被禁用时，kubelet 会跳过整套 SELinux 逻辑。你完全可以跳过这篇文章。

本文延续了更早那篇 [Kubernetes 1.27: Efficient SELinux Relabeling (Beta)](https://kubernetes.io/blog/2023/04/18/kubernetes-1-27-efficient-selinux-relabeling-beta/) 中描述的工作，那里介绍的是 `SELinuxMountReadWriteOncePod` 特性门控。要解决的问题依然相同，只不过本文把同一套思路扩展到了所有卷。

## 问题

启用了 Security Enhanced Linux（SELinux）的 Linux 系统，通过在对象（例如文件和网络套接字）上附加标签来做访问控制决策。历史上，容器运行时负责给 Pod 及其所有卷应用 SELinux 标签。Kubernetes 只是把 Pod `securityContext` 字段里的 SELinux 标签传给容器运行时。

随后容器运行时递归地修改 Pod 容器可见的所有文件上的 SELinux 标签。如果卷上有很多文件，这会相当耗时，尤其当卷位于远程文件系统上时。

#### 注意：

如果容器使用卷的 `subPath`，那么只有该卷的这个 `subPath` 会被重标。这使得两个拥有不同 SELinux 标签的 Pod 可以共用同一个卷，只要它们使用该卷的不同 subpath。

如果 Pod 在 Kubernetes API 中没有分配任何 SELinux 标签，容器运行时会分配一个唯一的随机标签，这样万一有进程逃逸出容器边界，也无法访问宿主机上其他容器的数据。容器运行时仍然会用这个随机 SELinux 标签递归地重标 Pod 的所有卷。

## Kubernetes 在改进什么

在栈支持的前提下，kubelet 可以用 `-o context=<label>` 挂载卷，让内核为该挂载点上所有 inode 应用正确的标签，而无需递归遍历 inode。这条路径受特性开关控制，并且要求 Pod 暴露出足够的 SELinux 标签信息（例如 `spec.securityContext.seLinuxOptions.level`），同时要求卷驱动显式启用（对 CSI 来说是 CSIDriver 的 `spec.seLinuxMount: true`）。

项目分阶段推出了这个能力：

- `ReadWriteOncePod` 卷在 `SELinuxMountReadWriteOncePod` 特性门控下处理，该门控自 v1.28 起默认开启，并在 v1.36 GA。
- 更广的覆盖范围在 `SELinuxMount` 开关下处理，并与 Pod 上的 `spec.securityContext.seLinuxChangePolicy` 字段配合。

如果 Pod 及其卷满足**以下全部**条件，Kubernetes 就会直接用正确的 SELinux 标签挂载该卷。这样的挂载在恒定时间内完成，容器运行时也无需递归重标其上的任何文件。要发生这样的挂载：

1. 操作系统必须支持 SELinux。如果没有检测到 SELinux 支持，kubelet 和容器运行时在 SELinux 方面什么都不做。
2. [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/) `SELinuxMountReadWriteOncePod` 必须启用。如果你运行的是 Kubernetes v1.36，该特性已无条件启用。
3. Pod 必须使用带合适 `accessModes` 的 PersistentVolumeClaim：

   - 要么卷的 `accessModes` 为 `["ReadWriteOncePod"]`
   - 要么卷可以使用任何其他 access mode，前提是特性门控 `SELinuxChangePolicy` 与 `SELinuxMount` 都已启用，**并且** Pod 的 `spec.securityContext.seLinuxChangePolicy` 被设为 nil（默认值）或 `MountOption`。

   特性门控 `SELinuxMount` 在 Kubernetes 1.36 中处于 Beta 且默认关闭。其余所有与 SELinux 相关的特性门控现在都是 General Availability（GA）。

   只要其中任何一个特性门控被禁用，SELinux 标签就始终由容器运行时通过递归遍历卷（或其 subPath）来应用。
4. Pod 必须在[安全上下文](https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/pod-v1/#security-context)中至少设置了 `seLinuxOptions.level`，或者该 Pod 中所有容器都在各自容器级[安全上下文](https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/pod-v1/#security-context-1)中设置了它。Kubernetes 会从操作系统默认值中读取默认的 `user`、`role` 和 `type`（通常是 `system_u`、`system_r` 和 `container_t`）。

   如果 Kubernetes 至少不知道 SELinux 的 `level`，容器运行时会在卷挂载之后分配一个随机的 level。这种情况下容器运行时仍会递归重标这些卷。
5. 负责该卷的卷插件或 CSI 驱动支持用 SELinux 挂载选项挂载。

   以下 in-tree 卷插件支持用 SELinux 挂载选项挂载：`fc` 和 `iscsi`。

   支持 SELinux 挂载选项的 CSI 驱动必须在其 [CSIDriver](https://kubernetes.io/docs/reference/kubernetes-api/config-and-storage-resources/csi-driver-v1/) 实例中通过设置 `seLinuxMount` 字段来声明这一能力。

   由其他卷插件管理、或由未设置 `seLinuxMount: true` 的 CSI 驱动管理的卷，仍会由容器运行时递归重标。

![kubelet 的判定路径：上面五项条件全部满足才用挂载选项一次性打标签（恒定时间），任意一项不满足就退回容器运行时的递归重标。](/images/posts/kubernetes/718-breaking-changes-in-selinux-volume-labeling/01-decision.svg)

## 破坏性变化

`SELinuxMount` 特性门控以一种微妙的方式改变了哪些卷可以在多个 Pod 之间共享。

下面两种情况在递归重标下都能工作：

1. 两个 SELinux 标签不同的 Pod 共享同一个卷，但各自使用该卷的不同 `subPath`。
2. 一个特权 Pod 和一个非特权 Pod 共享同一个卷。

当 SELinux 生效时，上述场景在 Kubernetes 现代化的目标挂载行为下不会工作。相反，其中一方 Pod 会卡在 `ContainerCreating`，直到另一方 Pod 被终止。

第一种情况非常小众，实践中尚未见到。虽然第二种情况也仍然相当罕见，但已有应用被观察到使用这种配置。Kubernetes v1.36 提供指标和事件来识别这些 Pod，并允许集群管理员通过 Pod 字段 `spec.securityContext.seLinuxChangePolicy` 退出挂载选项。

![两种模型的差异不在「快慢」，而在「标签的作用域」：递归重标可以按文件、按 subPath 区分标签，挂载选项只能给整个卷一个标签视图，因此共享卷的异标签 Pod 必然有一方让路。](/images/posts/kubernetes/718-breaking-changes-in-selinux-volume-labeling/02-models.svg)

### `seLinuxChangePolicy`

新的 Pod 字段 `spec.securityContext.seLinuxChangePolicy` 指定 SELinux 标签如何应用到该 Pod 的所有卷上。在 Kubernetes v1.36 中，这个字段属于 stable 的 Pod API。

共有三种选择：

*未设置该字段*（默认）
:   在 Kubernetes v1.36 中，行为取决于 `SELinuxMount` 特性门控是否启用。默认该门控未启用，SELinux 标签会递归应用。如果你在集群中启用了该门控，并且[其他所有条件](#what-kubernetes-is-improving)都满足，标签将通过挂载选项应用。

`Recursive`
:   SELinux 标签递归应用。这是退出使用挂载选项的方式。

`MountOption`
:   SELinux 标签通过挂载选项应用，前提是[其他所有条件](#what-kubernetes-is-improving)都满足。只有在 `SELinuxMount` 特性门控启用时该选择才可用。

## SELinux 警告控制器（可选）

Kubernetes v1.36 在控制平面内提供了一个新控制器 `selinux-warning-controller`。该控制器运行在 kube-controller-manager 之中。要使用它，你需要在 kube-controller-manager 命令行上传入 `--controllers=*,selinux-warning-controller`；同时你还必须没有把 `SELinuxChangePolicy` 特性门控显式覆盖为禁用。

该控制器监听集群中所有 Pod，当发现两个 Pod 以与 `SELinuxMount` 特性门控不兼容的方式共享同一个卷时，就发出一个 Event。所有此类冲突 Pod 都会收到事件，例如：

```
SELinuxLabel "system_u:system_r:container_t:s0:c98,c99" conflicts with pod my-other-pod that uses the same volume as this pod with SELinuxLabel "system_u:system_r:container_t:s0:c0,c1". If both pods land on the same node, only one of them may access the volume.
```

当冲突 Pod 位于不同 namespace 时，实际的 Pod 名可能被打码，以防止跨 namespace 边界泄露信息。

即使这些 Pod 当前不在同一节点上运行，控制器也会上报这样的事件，以确保无论 Kubernetes 调度器如何决策所有 Pod 都能正常工作——它们下一次可能会落到同一节点上。

此外，控制器还输出指标 `selinux_warning_controller_selinux_volume_conflict`，列出当前所有 Pod 之间的冲突。该指标带有标签用于标识冲突的 Pod 及其 SELinux 标签，例如：

```
selinux_warning_controller_selinux_volume_conflict{pod1_name="my-other-pod",pod1_namespace="default",pod1_value="system_u:object_r:container_file_t:s0:c0,c1",pod2_name="my-pod",pod2_namespace="default",pod2_value="system_u:object_r:container_file_t:s0:c0,c2",property="SELinuxLabel"} 1
```

启用这个需主动开启的控制器会带来一个安全后果：它可能暴露 namespace 名称，而 namespace 在指标中总是存在的。Kubernetes 项目假定只有集群管理员能访问 kube-controller-manager 的指标。

> 💡 **译注**：为什么一个「警告控制器」还要额外处理跨 namespace 的信息泄露？因为这个控制器的输入天然是「两个 Pod 共享了同一个卷」，而卷往往是跨 namespace 共享的（同一个 PVC 被两个团队引用）。要把冲突讲清楚，事件里就必须点名对方是谁；而一旦点名，A namespace 的 Pod owner 就能知道 B namespace 里存在某个 Pod——这在多租户集群里是实打实的信息泄露。所以作者才把「Pod 名可能打码」和「指标里 namespace 一定存在」这两点单独拎出来说明：前者是默认行为，后者要求你把 kube-controller-manager 的指标端点当成管理员级资产对待。

## 建议的升级路径

为了确保从 v1.36 平滑升级到启用 `SELinuxMount` 的版本（预计是 v1.37），我们建议按以下步骤操作：

1. 在 kube-controller-manager 中启用 selinux-warning-controller。
2. 检查 `selinux_warning_controller_selinux_volume_conflict` 指标。它展示 Pod 之间所有*潜在*冲突。对每个冲突的 Pod（Deployment、StatefulSet 等），要么应用退出设置（把 Pod 的 `spec.securityContext.seLinuxChangePolicy: Recursive` 设上），要么重新设计应用以消除这类冲突。例如，你的 Pod 真的需要以特权身份运行吗？
3. 检查 `volume_manager_selinux_volume_context_mismatch_warnings_total` 指标。该指标由 kubelet 在它真正启动一个「在 `SELinuxMount` 禁用时能运行、但 `SELinuxMount` 启用后起不来」的 Pod 时输出。这个指标列出了将会遇到真实冲突的 Pod 数量。遗憾的是，该指标并不以标签形式暴露确切的 Pod 名。完整的 Pod 名只在 `selinux_warning_controller_selinux_volume_conflict` 指标中可用。
4. 两个指标都处理完之后，再升级到启用了 `SELinuxMount` 的 Kubernetes 版本。

可以考虑使用 [MutatingAdmissionPolicy](https://kubernetes.io/docs/reference/access-authn-authz/mutating-admission-policy/)、[mutating webhook](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/#what-are-admission-webhooks_)，或 [Kyverno](https://github.com/kyverno/kyverno/)、[Gatekeeper](https://github.com/open-policy-agent/gatekeeper) 这类策略引擎，把退出设置应用到某个 namespace 或整个集群的所有 Pod 上。

当 `SELinuxMount` 启用后，kubelet 会输出指标 `volume_manager_selinux_volume_context_mismatch_errors_total`，其值为因 SELinux 标签与使用同一卷的既有 Pod 冲突而无法启动的 Pod 数量。如果启用了 selinux-warning-controller，确切的 Pod 名仍应能在 `selinux_warning_controller_selinux_volume_conflict` 指标中找到。

## 扩展阅读

- KEP：[Speed up SELinux volume relabeling using mounts](https://kep.k8s.io/1710)
- [SELinux Volume Relabeling Feature Gates](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/#feature-gates)
- [Story 3: cluster upgrade](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/1710-selinux-relabeling#story-3-cluster-upgrade)
- [Configure a security context for a Pod](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/) —— 高效的 SELinux 卷重标与 selinux-warning-controller

## 致谢

如果你遇到问题、有反馈，或者想贡献代码，可以在 Kubernetes Slack 的 `#sig-node` 和 `#sig-storage` 找到我们，或参加 [SIG Node](https://github.com/kubernetes/community/tree/main/sig-node)、[SIG Storage](https://github.com/kubernetes/community/tree/main/sig-storage) 的会议。

---

## 总结

- **收益和风险同源**：用 `mount -o context=<label>` 打标签，把「遍历每个 inode」变成「挂载时一次性生效」，性能从 O(文件数) 变成 O(1)；代价是整卷共享一个标签视图，无法再按 subPath 分标签。
- **v1.36 是准备期，v1.37 才是切换点**。v1.36 里 `SELinuxMount` 仍是 Beta 且默认关闭，`seLinuxChangePolicy` 已进入 stable；趁着门控没开，把冲突清理掉。
- **两类冲突要分开看**：一是不同标签的 Pod 共用同一卷的不同 subPath（极其小众，实践中几乎见不到）；二是特权与非特权 Pod 共用同一个卷（罕见但确实存在）。
- **退出是合法选项，但要显式写出来**。`seLinuxChangePolicy: Recursive` 让单个 Pod 保留旧行为；如果整个集群还没准备好，用 MutatingAdmissionPolicy、mutating webhook 或 Kyverno/Gatekeeper 批量下发。
- **观测要先于升级**。`selinux_warning_controller_selinux_volume_conflict` 给的是「潜在冲突 + 完整 Pod 名」，kubelet 的 `volume_manager_selinux_volume_context_mismatch_warnings_total` 给的是「真实会失败的 Pod 数」——前者用于定位，后者用于判断严重程度。
- **不用 SELinux 的集群无需关心**。SELinux 在内核不可用或被禁用时，kubelet 直接跳过整套逻辑，这些门控、指标、事件都不会产生实际影响。
