# Kubernetes 的 Windows CSI 支持进入 Alpha

> 原文标题：Introducing Windows CSI support alpha for Kubernetes
> 原文链接：https://kubernetes.io/blog/2020/04/03/kubernetes-1-18-feature-windows-csi-support-alpha/
> 发布日期：2020-04-03
> 原文作者：Deep Debroy [Docker], Jing Xu [Google], Krishnakumar R (KK) [Microsoft]

---

## 核心要点

- CSI Proxy 的 alpha 版本随 Kubernetes 1.18 发布，让 Windows 上的容器也能执行特权存储操作，从而跑起 CSI Driver。
- 关键约束是 Windows 当时不支持特权容器（privileged containers）：CSI node plugin 原本必须以特权容器访问主机磁盘，这条路在 Windows 上走不通。
- 解法是把 CSI node plugin 改成以非特权 Pod 运行，特权操作通过 Windows named pipe 上的 gRPC 调用交给主机上的 CSI Proxy 进程代理执行。
- alpha 版本覆盖四组 API：Filesystem、Disk、Volume、SMB，每组的管道形如 `\.\pipe\csi-proxy-filesystem-v1alpha1`。
- 一次 `NodeStageVolume` 会展开为一串代理调用：定位磁盘（`ListDiskLocations` 或 `GetDiskNumberByName`）→ 必要时 `PartitionDisk` → `ListVolumesOnDisk`、`FormatVolume`、`MountVolume`。
- 当时只有 Azure 与 GCE 两家云厂商提供 Windows 上的 CSI Driver alpha 支持；beta 阶段的重点是 Windows 下的构建与 CI/CD，以及用 Go 调用替代 Powershell 以提升性能。

## 导读

CSI 在 Kubernetes 1.13 就已 GA，但 Windows 节点一直是空白：node plugin 需要直接访问主机来暴露块设备与文件系统，而 Windows 不支持特权容器。CSI Proxy 用一个跑在主机上的代理进程填上了这个缺口——它把特权操作封装成经命名管道暴露的 gRPC 服务，node plugin 因此能以普通 Pod 的身份完成建卷、分区、格式化、挂载。这篇文章交代了背景约束、代理的分层结构、API 分组与一次 `NodeStageVolume` 的完整控制流，也说明了 alpha 阶段的能力边界与后续计划。读完你能判断在 Windows 集群上引入 CSI 存储的可行路径与限制。

---

> CSI Proxy for Windows 的 alpha 版本随 Kubernetes 1.18 一同发布。CSI proxy 让 Windows 上的容器可以执行特权存储操作，从而在 Windows 上启用 CSI Driver。

## 背景

面向 Kubernetes 的 Container Storage Interface（CSI）在 Kubernetes 1.13 版本进入 GA。CSI 已成为在 Kubernetes 这类容器编排系统（CO）上向容器化工作负载暴露块存储与文件存储的标准方式。它让第三方存储提供商能够编写和部署插件，而无需改动 Kubernetes 核心代码库。所有新的存储特性都将基于 CSI 实现，因此让 CSI driver 在 Windows 上正常工作非常重要。

Kubernetes 中的一个 CSI driver 有两个主要组件：controller plugin 和 node plugin。controller plugin 通常不需要直接访问主机，它可以通过 Kubernetes API 和外部控制平面服务（例如云存储服务）完成所有操作。但 node plugin 需要直接访问主机，以便为 Kubernetes kubelet 提供块设备和/或文件系统。在 Windows 上，容器此前无法做到这一点。随着 [CSIProxy](https://github.com/kubernetes-csi/csi-proxy) 的发布，CSI driver 现在可以在节点上执行存储操作，进而让容器化的 CSI Driver 能够运行在 Windows 上。

> 💡 **译注**：问题的根源不在 CSI 规范，而在 Windows 的容器隔离模型。Linux 上 node plugin 以 `privileged: true` 运行，就能拿到主机的设备节点并直接 `mount`；Windows 的容器与宿主之间没有等价的特权逃逸通道，容器进程根本没有权限调用主机侧的存储 API。于是「特权」这件事必须被搬出容器——由一个以主机进程身份、形态类似 kubelet 的 CSI Proxy 来承接，容器侧只剩下发 RPC 的权利。

## Windows 集群上的 CSI 支持

CSI driver（例如 AzureDisk、GCE PD 等）推荐以容器方式部署。CSI driver 的 node plugin 通常以 DaemonSet 形式运行在集群的每个工作节点上。node plugin 容器需要以提权方式运行才能执行存储相关操作。然而 Windows 目前不支持特权容器。为解决这个问题，[CSIProxy](https://github.com/kubernetes-csi/csi-proxy) 让 node plugin 现在可以作为非特权 Pod 部署，然后借助代理在节点上执行特权存储操作。

## Node plugin 与 CSIProxy 的交互

CSI proxy 的设计记录在这份 [KEP](https://github.com/kubernetes/enhancements/blob/master/keps/sig-windows/20190714-windows-csi-support.md) 中。下面这张图描绘了 CSI node plugin 与 CSI proxy 的交互关系。

CSI proxy 以进程形式直接运行在每个 Windows 节点的主机上——与 kubelet 非常类似。kubelet 中的 CSI 代码与 [node driver registrar](https://kubernetes-csi.github.io/docs/node-driver-registrar.html) 组件以及 CSI node plugin 交互。node driver registrar 是一个由社区维护的 CSI 项目，负责处理厂商特定 node plugin 的注册。如图所示，kubelet 会向 node plugin 发起 `NodeStageVolume`、`NodePublishVolume` 等 CSI gRPC 调用。node plugin 则与 CSIProxy 进程对接，执行本地主机操作系统层面的存储操作，例如创建/枚举卷、挂载/卸载等。

从分层角度看，这条链路上真正有特权的是最下面的两层，容器只负责发起调用：

{{< figure src="/images/posts/kubernetes/328-kubernetes-1-18-feature-windows-csi-support-alpha/01-csiproxy-layers.svg"
    caption="Windows 节点上的 CSI 调用分层：kubelet 发起 CSI gRPC 调用，非特权的 node plugin 把特权操作经命名管道交给主机上的 CSI Proxy，最终由 Host API 层落到 Windows 操作系统。" >}}

## CSI proxy 的架构与实现

在 alpha 版本中，CSIProxy 支持以下 API 组：

1. Filesystem
2. Disk
3. Volume
4. SMB

CSI proxy 通过一个 Windows 命名管道（named pipe）暴露每个 API 组。通信是在这些管道之上通过 gRPC 完成的。CSI proxy 项目提供的客户端库使用这些管道与 CSI proxy 的 API 交互。例如，filesystem 相关 API 通过类似 `\.\pipe\csi-proxy-filesystem-v1alpha1` 的管道暴露，volume 相关 API 则在 `\.\pipe\csi-proxy-volume-v1alpha1` 之下，以此类推。

从每个 API 组服务出发，调用会被路由到 host API 层。host API 通过 Powershell 或 Go 标准库调用进入宿主 Windows 操作系统。例如，当 filesystem API [Rmdir](https://github.com/kubernetes-csi/csi-proxy/blob/master/client/api/filesystem/v1alpha1/api.proto) 被调用时，API 组服务会解码 gRPC 结构 [RmdirRequest](https://github.com/kubernetes-csi/csi-proxy/blob/master/client/api/filesystem/v1alpha1/api.pb.go)，找出待删除的目录，并调用 Host API 层；最终形成一次对 [os.Remove](https://github.com/kubernetes-csi/csi-proxy/blob/master/internal/os/filesystem/api.go) 的调用——一个 Go 标准库调用——来完成删除操作。

## 控制流细节

下面这张图以 CSI 调用 `NodeStageVolume` 为例，解释 kubelet、CSI plugin 与 CSI proxy 在为一个新卷做供给时的交互。node plugin 收到 CSI RPC 调用后，会相应地发起若干次 CSI Proxy 调用。作为 `NodeStageVolume` 调用的结果，首先通过以下 Disk API 调用之一确定所需的磁盘：`ListDiskLocations`（AzureDisk driver 中）或 `GetDiskNumberByName`（GCE PD driver 中）。如果磁盘尚未分区，则调用 `PartitionDisk`（Disk API 组）。随后调用 `ListVolumesOnDisk`、`FormatVolume`、`MountVolume` 等 Volume API 调用，完成其余所需操作。`NodeUnstageVolume`、`NodePublishVolume`、`NodeUnpublishedVolume` 等场景也执行类似的操作。

{{< figure src="/images/posts/kubernetes/328-kubernetes-1-18-feature-windows-csi-support-alpha/02-nodestage-flow.svg"
    caption="一次 NodeStageVolume 的控制流：node plugin 先经 Disk API 定位目标磁盘，未分区时调用 PartitionDisk，最后用 Volume API 依次格式化并挂载。" >}}

## 当前支持情况

CSI proxy 现已作为 alpha 版本提供。你可以在 [CSIProxy](https://github.com/kubernetes-csi/csi-proxy) GitHub 仓库中找到更多细节。目前有两家云厂商为 Windows 上的 CSI driver 提供 alpha 支持：Azure 和 GCE。

## 后续计划

beta 阶段的一个重点方向是搭建基于 Windows 的构建与 CI/CD 流程，以提升代码库的稳定性和质量。另一个方向是直接使用基于 Go 的调用而非 Powershell commandlet，以改善性能。增强可调试性与补充更多测试也是团队将着手的方向。

## 如何参与

与所有 Kubernetes 项目一样，这个项目是众多背景各异的贡献者共同努力的成果。有兴趣参与 CSI Proxy 或 Kubernetes 存储系统任一部分的设计与开发的人，可以加入 [Kubernetes Storage Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。我们正在快速成长，始终欢迎新的贡献者。

想了解更详细的信息，[CSIProxy](https://github.com/kubernetes-csi/csi-proxy) GitHub 仓库是一个不错的起点。此外，Kubernetes Slack 上的 [#csi-windows](https://kubernetes.slack.com/messages/csi-windows) 频道可用于讨论 Windows 上 CSI 的具体问题。

## 致谢

我们要感谢 Michelle Au 在这段通往 alpha 的旅程中给予我们的指导。感谢 Jean Rougé 在 CSI proxy 早期工作中的贡献。感谢 Saad Ali 在项目方面的全部指导，以及对本文草稿的审阅与反馈。感谢 Patrick Lang 和 Mark Rossetti 帮助我们解答 Windows 相关的具体问题与细节。特别感谢 Andy Zhang 在 AzureDisk 与 Azurefile 工作上给予的审阅与指导。非常感谢 Paul Burt 和 Karen Chu 对改进本文的审阅与建议。

最后同样重要的是，我们要感谢在整个项目的每一步都做出贡献的更广泛的 Kubernetes 社区。

## 总结

- **约束决定架构**：Windows 不支持特权容器，这一条硬约束直接推出「把特权下沉到主机进程」的 CSI Proxy 设计，而不是给容器打补丁。
- **代理的边界很清楚**：CSI Proxy 只代理主机侧的特权存储原语（四个 API 组），CSI 的语义、卷生命周期编排仍在 kubelet 与 node plugin 这一侧，职责没有被混在一起。
- **管道即接口**：每个 API 组一条命名管道，且版本号写进管道名（`...-v1alpha1`），意味着不同 API 组的版本可以独立演进，客户端库按管道路径寻址。
- **alpha 的适用面**：当时只有 Azure 与 GCE 提供了 Windows CSI driver 支持，且 API 还是 `v1alpha1`，不适合作为生产存储的唯一路径来规划。
- **性能与可调试性是已知短板**：通过 Powershell commandlet 落地的调用开销偏大，改走 Go 标准库是 beta 的明确目标；这也是评估 Windows 存储性能时应当预期到的变化点。
- **一句话**：CSI Proxy 补的是「Windows 容器拿不到主机权限」这一块地基，地基铺好了，Windows 存储生态才有可能复用 CSI 这套已经 GA 的标准。
