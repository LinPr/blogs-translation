# Kubernetes 1.27：高效的 SELinux 卷重打标签（Beta）

> 原文标题：Kubernetes 1.27: Efficient SELinux volume relabeling (Beta)
> 原文链接：https://kubernetes.io/blog/2023/04/18/kubernetes-1-27-efficient-selinux-relabeling-beta/
> 发布日期：2023-04-18
> 原文作者：Jan Šafránek (Red Hat)

---

## 核心要点

- 传统做法是容器运行时**递归**改写卷上每个文件的 SELinux 标签，耗时随文件数线性增长，远端文件系统上尤其明显——Kubernetes 1.27 让这一步变成挂载时的一次性操作。
- 新路径把 `-o context=<SELinux label>` 作为挂载选项交给卷插件或 CSI driver，内核在 mount 时给整个卷（含此后新增的文件）定标签，耗时**与文件数无关**。
- 启用需**同时满足**五个条件：OS 支持 SELinux；启用 `ReadWriteOncePod` 与 `SELinuxMountReadWriteOncePod` 两个 feature gate；Pod 至少设置了 `seLinuxOptions.level`；PV 访问模式为 `ReadWriteOncePod`；卷插件或 CSI driver 声明支持 SELinux 挂载选项。
- 支持的 in-tree 插件只有 **`fc`、`iscsi`、`rbd`**；CSI driver 必须在 CSIDriver 对象里设置 `seLinuxMount` 字段来声明能力。
- 关键限制：**不支持 `subPath` 场景**——整卷被一次性打标签，因此无法让两个不同 SELinux 标签的 Pod 各自使用同一卷的不同子路径。
- 用不上这套机制时行为完全不变：运行时仍回退到递归 relabel，所以升级不会造成静默破坏。

## 导读

SELinux 给容器带来的隔离靠的是给文件打标签：Pod 只能读写与自己 SELinux 上下文匹配的内容。问题是这个「打」的动作一直在最贵的位置上做——容器运行时拿着 kubelet 透传来的标签，遍历卷上的每一个文件逐个改写。本地盘上还能忍，NFS 上几千个文件就是启动慢几秒到几十秒的区别。v1.27 的改法很直接：既然 Linux 内核支持在挂载时用 `-o context=` 给整个卷定标签，那就让 kubelet 把这个选项传下去，让内核在挂载那一刻把标签定死。代价是灵活性——整卷只有一个标签，`subPath` 那套「一卷多租户」的用法暂时不兼容。这篇文章交代了条件、边界，以及 CSI driver 侧必须做的声明工作。

---

## 问题

在启用了 Security-Enhanced Linux（SELinux）的 Linux 上，传统上是由容器运行时为 Pod 及其所有卷应用 SELinux 标签。Kubernetes 只把 Pod `securityContext` 字段中的 SELinux 标签传递给容器运行时。

随后容器运行时递归地修改 Pod 容器可见的所有文件上的 SELinux 标签。如果卷上有很多文件，这会非常耗时，尤其是卷位于远端文件系统上的时候。

#### 说明

如果容器使用卷的 `subPath`，则只有整个卷中的那个 `subPath` 会被重打标签。这允许两个具有不同 SELinux 标签的 Pod 使用同一个卷，只要它们使用该卷的不同子路径。

如果某个 Pod 在 Kubernetes API 中没有被分配任何 SELinux 标签，容器运行时会分配一个唯一的随机标签，这样即使进程逃逸出容器边界，也无法访问宿主机上任何其他容器的数据。容器运行时仍会用这个随机 SELinux 标签递归地给所有 Pod 卷重打标签。

下图对比了这两条路径：左边的成本是 O(文件数)，右边的成本是 O(1)。

![递归 relabel 由容器运行时逐文件执行，文件越多越慢且远端存储的每次写入都要走网络；挂载时用 context= 则把这件事下推给内核与卷驱动，在 mount 那一刻一次性完成，此后新写入的文件也自动继承标签。](/images/posts/kubernetes/502-kubernetes-1-27-efficient-selinux-relabeling-beta/01-relabel-paths.svg)

## 使用挂载选项的改进

如果 Pod 及其卷满足以下**全部**条件，Kubernetes 会直接用正确的 SELinux 标签**挂载**该卷。这样的挂载在恒定时间内完成，容器运行时也无需递归地给卷上的任何文件重打标签。

1. 操作系统必须支持 SELinux。

   如果没有检测到 SELinux 支持，kubelet 和容器运行时不会对 SELinux 做任何处理。
2. [feature gate](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/) `ReadWriteOncePod` 和 `SELinuxMountReadWriteOncePod` 必须启用。这些 feature gate 在 Kubernetes 1.27 中是 Beta，在 1.25 中是 Alpha。

   只要其中任何一个 feature gate 被禁用，SELinux 标签就始终由容器运行时通过递归遍历卷（或其 subPath）来应用。
3. Pod 必须在其 [Pod Security Context](https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/pod-v1/#security-context) 中至少设置了 `seLinuxOptions.level`，或者所有 Pod 容器都在各自的 [Security Context](https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/pod-v1/#security-context-1) 中设置了它。Kubernetes 会从操作系统默认值中读取默认的 `user`、`role` 和 `type`（通常是 `system_u`、`system_r` 和 `container_t`）。

   如果 Kubernetes 连 SELinux 的 `level` 都不知道，容器运行时会在卷挂载**之后**分配一个随机的 level。这种情况下容器运行时仍会递归地给卷重打标签。
4. 卷必须是访问模式为 [Access Mode](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#access-modes) `ReadWriteOncePod` 的持久卷。

   这是初始实现的限制。如前所述，两个 Pod 可以有不同的 SELinux 标签，同时仍然使用同一个卷，只要它们使用该卷不同的 `subPath`。当卷被**挂载**并带上 SELinux 标签时，这个用例不可能实现，因为整个卷都被挂载了，而大多数文件系统不支持把单个卷以多个 SELinux 标签多次挂载。

   如果你的部署中确实需要运行两个具有不同 SELinux 上下文、使用同一个卷不同 `subPath` 的 Pod，请在 [KEP](https://github.com/kubernetes/enhancements/issues/1710) issue 中留言（或给已有的留言点赞——最好不要重复留言）。当该特性扩展到覆盖所有卷访问模式时，这类 Pod 可能无法运行。
5. 负责该卷的卷插件或 CSI driver 支持使用 SELinux 挂载选项进行挂载。

   以下 in-tree 卷插件支持使用 SELinux 挂载选项进行挂载：`fc`、`iscsi` 和 `rbd`。

   支持使用 SELinux 挂载选项进行挂载的 CSI driver 必须在其 [CSIDriver](https://kubernetes.io/docs/reference/kubernetes-api/config-and-storage-resources/csi-driver-v1/) 实例中设置 `seLinuxMount` 字段来声明这一点。

   由其他卷插件或不设置 `seLinuxMount: true` 的 CSI driver 管理的卷，将由容器运行时递归地重打标签。

> 💡 **译注**：为什么「知道 `level`」是硬条件，而不是「知道完整标签」？因为 SELinux 上下文由 user:role:type:level 四段组成，前三段在容器场景下基本是固定的系统默认值（`system_u:system_r:container_t`），真正区分不同 Pod 的只有最后那段 MCS/MLS 的 `level`（形如 `s0:c123,c456`）。挂载选项必须在挂载那一刻就能算出完整标签，所以只要 Pod 显式给了 `level`，Kubernetes 就能拼出完整上下文并提前挂载；反之运行时只能等到挂载之后再随机分配——那时卷已经挂上了，只能回退到递归改写。这条要求的意义在于把「标签何时确定」提前到调度与挂载之前。

### 使用 SELinux 上下文挂载

当上述所有条件都满足时，kubelet 会把 `-o context=<SELinux label>` 挂载选项传给卷插件或 CSI driver。CSI driver 厂商必须确保自己的 CSI driver 支持该挂载选项，必要时由 CSI driver 追加让 `-o context` 生效所需的其他挂载选项。

例如，NFS 可能需要 `-o context=<SELinux label>,nosharecache`，这样从同一个 NFS 服务器挂载的每个卷才能拥有不同的 SELinux 标签值。类似地，CIFS 可能需要 `-o context=<SELinux label>,nosharesock`。

在 CSIDriver 实例中设置 `seLinuxMount: true` 之前，应由 CSI driver 厂商在启用了 SELinux 的环境中测试自己的 CSI driver。

## 如何了解更多

容器中的 SELinux：请参阅 Daniel J Walsh 编写的出色[可视化 SELinux 指南](https://opensource.com/business/13/11/selinux-policy-guide)。注意该指南比 Kubernetes 更早，它以虚拟机为例描述了*多类别安全*（Multi-Category Security，MCS）模式，但容器使用的是类似概念。

关于容器运行时究竟如何为容器应用 SELinux，请参阅一系列博客文章：

- [How SELinux separates containers using Multi-Level Security](https://www.redhat.com/en/blog/how-selinux-separates-containers-using-multi-level-security)
- [Why you should be using Multi-Category Security for your Linux containers](https://www.redhat.com/en/blog/why-you-should-be-using-multi-category-security-your-linux-containers)

阅读 KEP：[Speed up SELinux volume relabeling using mounts](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/1710-selinux-relabeling)

---

## 总结

- **收益量级取决于文件数与存储介质**：本地盘上可能只省下几百毫秒，远端文件系统上几千个文件的递归改写才是这套机制真正要解决的问题。
- **五个条件必须同时成立**，缺一条就静默回退到递归 relabel——它不会报错，只会「没有变快」，所以排查性能问题时要按这五条逐一核对。
- **`ReadWriteOncePod` 是当前实现的硬边界**：整卷挂载意味着整卷只有一个 SELinux 标签，`subPath` 那种「一卷给多个不同标签的 Pod 共享」的用法暂时用不了。
- **CSI 生态是落地关键**：in-tree 只有 `fc`/`iscsi`/`rbd` 支持，其余存储要靠 driver 自己声明 `seLinuxMount: true` 并在 SELinux 环境下测过；云厂商驱动没声明就享受不到这个优化。
- **NFS/CIFS 需要额外挂载选项**：`nosharecache` / `nosharesock` 用来保证同一服务器挂载出的不同卷可以有不同的上下文，driver 负责补齐这些选项。

一句话概括：把「逐文件改标签」换成「挂载时定标签」，用一点灵活性换来与文件数无关的启动时间。
