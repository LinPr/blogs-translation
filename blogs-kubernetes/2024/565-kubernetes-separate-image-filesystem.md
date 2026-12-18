# Image Filesystem：把容器存储配置到独立文件系统上

> 原文标题：Image Filesystem: Configuring Kubernetes to store containers on a separate filesystem
> 原文链接：https://kubernetes.io/blog/2024/01/23/kubernetes-separate-image-filesystem/
> 发布日期：2024-01-23
> 原文作者：Kevin Hannon (Red Hat)

---

## 核心要点

- 节点磁盘打满是运维最常见的事故之一：容器运行时默认把镜像和容器写在 `/var`（CRI-O 是 `/var/lib/containers`，containerd 是 `/var/lib/containerd`），与 kubelet 数据共用一块盘。
- 把运行时存储迁到独立磁盘后，Kubernetes 会识别出 `nodefs` 与 `imagefs` 两块文件系统，kubelet 同时监控两者，任一侧不足都会触发 DiskPressure。
- 回收顺序是「先 GC 镜像与已退出容器，再驱逐 pod」；`EvictionHard` 一旦越过即刻驱逐、没有宽限期，`EvictionSoft` 才走 grace period。
- 硬性坑：只要给 `EvictionHard` 写了任何一个值，默认值就被整体替换，所以必须把所有信号（含 `imagefs.*`）都显式写全。
- 另一个易混点：ephemeral storage 的容量与用量**始终**按 `nodefs` 统计，可写层即使落在 imagefs 也不算进 pod 的 ephemeral-storage。

## 导读

「节点磁盘满了」这类告警背后往往不是单一原因：镜像越堆越多、日志没轮转、可写层悄悄膨胀，各自落在不同的文件系统上。这篇文章把 Kubernetes 磁盘消耗拆成三类——临时存储、日志、容器运行时——然后说明当运行时被配置到独立磁盘时，kubelet 如何分别监控 `nodefs` 与 `imagefs`，以及驱逐阈值应该怎么写才不会踩坑。文末还点出了一个仍未解决的设计缺口：可写层与只读层没法拆开，这也正是 KEP-4191 要处理的问题。

---

在运行和运维 Kubernetes 集群时，一个常见问题是磁盘空间被用尽。在给节点做配置时，你应该为容器镜像和正在运行的容器预留充足的存储空间。[容器运行时](https://kubernetes.io/docs/setup/production-environment/container-runtimes/)通常写入 `/var`。这个路径可能位于独立分区上，也可能就在根文件系统里。CRI-O 默认把容器和镜像写到 `/var/lib/containers`，而 containerd 写到 `/var/lib/containerd`。

这篇博客想提请注意的是：你可以把容器运行时配置成把内容存放在默认分区之外。这为配置 Kubernetes 提供了更大的灵活性，也支持在保持默认文件系统不动的前提下，为容器存储额外挂一块更大的磁盘。

还有一个需要更多解释的地方：Kubernetes 到底往磁盘上写了什么、写到了哪里。

## 理解 Kubernetes 的磁盘使用

Kubernetes 有持久数据和临时数据。kubelet 以及本地 Kubernetes 专属存储的基础路径是可配置的，但通常默认假定为 `/var/lib/kubelet`。在 Kubernetes 文档中，这有时被称为根文件系统或节点文件系统（root/node filesystem）。这些数据的主体可以归为三类：

- 临时存储（ephemeral storage）
- 日志
- 容器运行时

这与大多数 POSIX 系统不同：根/节点文件系统不是 `/`，而是 `/var/lib/kubelet` 所在的那块磁盘。

### 临时存储

Pod 和容器在运行过程中可能需要临时或瞬态的本地存储。临时存储的生命周期不会超出单个 Pod 的生命周期，也不能跨 Pod 共享。

### 日志

默认情况下，Kubernetes 会把每个运行中容器的日志以文件形式存放在 `/var/log` 下。这些日志是临时的，由 kubelet 监控，确保它们在 Pod 运行期间不会长得过大。

你可以为每个节点自定义[日志轮转](https://kubernetes.io/docs/concepts/cluster-administration/logging/#log-rotation)设置来控制这些日志的大小，并配置日志外发（使用第三方方案），从而不必依赖节点本地存储。

### 容器运行时

容器运行时的容器与镜像存储分为两个不同区域。

- 只读层：镜像通常被称为只读层，因为容器运行时它们不会被修改。只读层可以由多层组成，这些层合并成一个只读层。容器之上还有一层薄薄的层，当容器向文件系统写入时，为容器提供临时存储。
- 可写层：取决于你的容器运行时，本地写入可能以分层写机制实现（例如 Linux 上的 `overlayfs` 或 Windows 上的 CimFS）。这被称为可写层。本地写入也可以使用一个以容器镜像完整克隆初始化出来的可写文件系统；某些基于 hypervisor 虚拟化的运行时会这样做。

容器运行时的文件系统同时包含只读层与可写层。在 Kubernetes 文档中，这被称为 `imagefs`。

下图示意两块文件系统各自承载什么：

![把运行时存储挪到独立磁盘后，nodefs 与 imagefs 各管一段；kubelet 的 eviction manager 同时观测两侧的 available 与 inodesfree，任一侧不足都算 DiskPressure。](/images/posts/kubernetes/565-kubernetes-separate-image-filesystem/01-nodefs-vs-imagefs.svg)

## 容器运行时配置

### CRI-O

CRI-O 使用 TOML 格式的存储配置文件，让你控制容器运行时如何存放持久数据和临时数据。CRI-O 依赖 [storage 库](https://github.com/containers/storage)。有些 Linux 发行版为存储提供了手册页（`man 5 containers-storage.conf`）。存储的主要配置位于 `/etc/containers/storage.conf`，你可以控制临时数据的位置和根目录。根目录是 CRI-O 存放持久数据的地方。

```
[storage]
# Default storage driver
driver = "overlay"
# Temporary storage location
runroot = "/var/run/containers/storage"
# Primary read/write location of container storage 
graphroot = "/var/lib/containers/storage"
```

- `graphroot`
  - 容器运行时存放的持久数据
  - 若启用了 SELinux，这里必须与 `/var/lib/containers/storage` 匹配
- `runroot`
  - 容器的临时读写访问
  - 建议放在临时文件系统上

这里有一个快捷方法，可以把你的 graphroot 目录重新打上标签，使其匹配 `/var/lib/containers/storage`：

```
semanage fcontext -a -e /var/lib/containers/storage <YOUR-STORAGE-PATH>
restorecon -R -v <YOUR-STORAGE-PATH>
```

### containerd

containerd 运行时使用 TOML 配置文件来控制持久数据与临时数据的存放位置。配置文件的默认路径是 `/etc/containerd/config.toml`。

与 containerd 存储相关的字段是 `root` 和 `state`。

- `root`
  - containerd 元数据的根目录
  - 默认为 `/var/lib/containerd`
  - 如果你的操作系统需要，`root` 也需要 SELinux 标签
- `state`
  - containerd 的临时数据
  - 默认为 `/run/containerd`

## Kubernetes 节点压力驱逐

如果容器文件系统与节点文件系统是分开的，Kubernetes 会自动检测到。当两者分离时，Kubernetes 负责同时监控节点文件系统和容器运行时文件系统。Kubernetes 文档把节点文件系统和容器运行时文件系统分别称为 nodefs 与 imagefs。如果 nodefs 或 imagefs 任一方磁盘空间不足，整个节点就被认为存在磁盘压力。

Kubernetes 会先通过删除未使用的容器和镜像来回收空间，然后才会退而驱逐 Pod。在一个同时有 nodefs 与 imagefs 的节点上，kubelet 会在 imagefs 上[垃圾回收](https://kubernetes.io/docs/concepts/architecture/garbage-collection/#containers-images)未使用的容器镜像，并从 nodefs 上移除已死亡的 Pod 及其容器。如果只有 nodefs，那么 Kubernetes 的垃圾回收范围包括已死亡的容器、已死亡的 Pod 和未使用的镜像。

Kubernetes 允许更多配置来决定磁盘是否已满。kubelet 内的驱逐管理器（eviction manager）有一些配置项，让你控制相关阈值。对文件系统来说，相关的度量指标是 `nodefs.available`、`nodefs.inodesfree`、`imagefs.available` 和 `imagefs.inodesfree`。如果没有为容器运行时准备专用磁盘，imagefs 会被忽略。

用户可以直接沿用现有默认值：

- `memory.available` < 100MiB
- `nodefs.available` < 10%
- `imagefs.available` < 15%
- `nodefs.inodesFree` < 5%（Linux 节点）

Kubernetes 允许你在 kubelet 配置文件的 `EvictionHard` 与 `EvictionSoft` 中设置自定义值。

`EvictionHard`
:   定义限制；一旦越过这些限制，Pod 会被驱逐且没有任何宽限期。

`EvictionSoft`
:   定义限制；一旦越过这些限制，Pod 会按每个信号可单独设置的宽限期被驱逐。

如果你为 `EvictionHard` 指定了任何值，它会**替换**默认值。这意味着必须在配置中把所有信号都写上。

下图是空间不足时的处理顺序：

![越过阈值后先做无损的 GC（删未使用的镜像与已退出容器），空间仍不足才驱逐 Pod；EvictionSoft 走宽限期，EvictionHard 一到就直接驱逐。](/images/posts/kubernetes/565-kubernetes-separate-image-filesystem/02-reclaim-order.svg)

例如，下面这份 kubelet 配置可用于设置[驱逐信号](https://kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/#eviction-signals-and-thresholds)与宽限期选项。

```
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
address: "192.168.0.8"
port: 20250
serializeImagePulls: false
evictionHard:
    memory.available:  "100Mi"
    nodefs.available:  "10%"
    nodefs.inodesFree: "5%"
    imagefs.available: "15%"
    imagefs.inodesFree: "5%"
evictionSoft:
    memory.available:  "100Mi"
    nodefs.available:  "10%"
    nodefs.inodesFree: "5%"
    imagefs.available: "15%"
    imagefs.inodesFree: "5%"
evictionSoftGracePeriod:
    memory.available:  "1m30s"
    nodefs.available:  "2m"
    nodefs.inodesFree: "2m"
    imagefs.available: "2m"
    imagefs.inodesFree: "2m"
evictionMaxPodGracePeriod: 60s
```

### 常见问题

Kubernetes 项目建议：要么沿用驱逐的默认设置，要么把所有驱逐字段都设置齐全。你可以使用默认设置，也可以指定自己的 `evictionHard` 设置。如果你漏掉某个信号，Kubernetes 就不会监控那项资源。管理员或用户常踩的一个配置错误，是把新文件系统挂载到 `/var/lib/containers/storage` 或 `/var/lib/containerd`。Kubernetes 会检测到这是一块独立的文件系统，所以如果你这么做了，一定要确认 `imagefs.inodesfree` 与 `imagefs.available` 符合你的需求。

另一个容易混淆的地方是：即使你为节点定义了镜像文件系统，临时存储的上报也不会改变。镜像文件系统（`imagefs`）用于存放容器镜像层；如果容器写入自己的根文件系统，这次本地写入不计入容器镜像的大小。容器运行时存放这些本地修改的位置由运行时定义，但通常就是镜像文件系统。如果 Pod 中的某个容器写入由文件系统支撑的 `emptyDir` 卷，那么它消耗的是 `nodefs` 文件系统的空间。kubelet 始终基于 `nodefs` 所代表的文件系统上报临时存储的容量与分配量；当临时写入实际上落到了镜像文件系统时，这会令人困惑。

### 未来工作

为了修复临时存储上报的这些限制，并为容器运行时提供更多配置选项，SIG Node 正在推进 [KEP-4191](http://kep.k8s.io/4191)。在 KEP-4191 中，Kubernetes 将能检测可写层是否与只读层（镜像）分离。这将使我们能把所有临时存储——包括可写层——放在同一块磁盘上，同时也能为镜像单独准备一块磁盘。

> 💡 **译注**：这里要区分「镜像大小」和「容器写入量」。`imagefs` 这个名字容易让人以为它只装只读镜像，实际上容器的可写层（overlayfs 的 upper dir）默认也在这块盘上。于是「容器往自己的根文件系统写 10 GB」这件事，既不算进镜像大小，也不算进 pod 的 ephemeral-storage——它悄悄吃掉了 imagefs 的空间，只有 `imagefs.available` 这条阈值能拦住它。这也是为什么给 `EvictionHard` 只写 `memory.available` 是危险的：`imagefs` 上的可写层膨胀将完全没有监控。

### 参与其中

如果你想参与，可以加入 [Kubernetes Node Special-Interest-Group](https://github.com/kubernetes/community/tree/master/sig-node)（SIG）。

如果你想反馈意见，可以在我们的 [#sig-node](https://kubernetes.slack.com/archives/C0BP8PW9G) Slack 频道提出。如果你还不在那个 Slack 工作区，可以访问 <https://slack.k8s.io/> 获取邀请。

特别感谢所有提供了出色评审、分享宝贵见解或提出该选题的贡献者：

- Peter Hunt
- Mrunal Patel
- Ryan Phillips
- Gaurav Singh

---

## 总结

- **先决定盘怎么分，再谈阈值。** 把 `graphroot` / `root` 挪到独立磁盘只是第一步；挪完之后必须同步检查 `imagefs.available` 与 `imagefs.inodesfree`，否则新盘上的压力不会被任何阈值覆盖。
- **`EvictionHard` 是整体替换，不是增量覆盖。** 写了任何一项就丢掉全部默认值，遗漏的信号等于放弃监控。这是本文最容易造成生产事故的一句。
- **可写层落在 imagefs 但计入谁的账，是个已知缺口。** ephemeral-storage 只反映 nodefs，容器写根文件系统的量既不进镜像大小也不进 pod 用量，只有 imagefs 阈值能兜住。KEP-4191 要解决的就是把它拆开。
- **`emptyDir` 与容器可写层不是一回事。** 基于文件系统的 `emptyDir` 吃掉 nodefs 空间，可写层默认吃 imagefs，两者在容量规划时要分开估算。
- 一句话：容器存储的独立磁盘配置不难，难的是配置完之后阈值、上报口径与 GC 行为三者的一致性。
