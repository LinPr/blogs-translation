# Kubernetes 1.22：Windows 上的 CSI 支持（借助 CSI Proxy）正式 GA

> 原文标题：Kubernetes 1.22: CSI Windows Support (with CSI Proxy) reaches GA
> 原文链接：https://kubernetes.io/blog/2021/08/09/csi-windows-support-with-csi-proxy-reaches-ga/
> 发布日期：2021-08-09

---

## 核心要点

- 面向 Windows 的 CSI Proxy 随 Kubernetes 1.22 一同发布 **v1.0.0（GA）**，让运行在 Windows 节点上的容器化 CSI Driver 也能执行特权存储操作。
- CSI Proxy 采用 client/server 架构，CSI Driver 通过 **命名管道（named pipe）** 上的 **gRPC** 接口向宿主侧预装的 `csi-proxy.exe` 发起特权调用。
- 本次将 **Disk、Filesystem、SMB、Volume** 四个 API group 从 v1beta 提升到 **v1**；System API（v1alpha1）与 iSCSI API（v1alpha2）仍是 alpha。
- 兼容性靠自动生成的转换层保证：GA 的 `csi-proxy.exe` 可以直接处理 **v1betaX** 客户端请求，并配有集成测试与连接回退（connection fallback）机制应对版本漂移。
- AWS EBS、Azure Disk、GCE PD、SMB 等 CSI Driver 已经接入 CSI Proxy v1；未来计划在 Windows HostProcess 容器就绪后，把 CSI Proxy 改造成 CSI Driver 直接引用的库。

## 导读

Windows 节点上的容器长期无法执行挂盘、格式化、挂载这类特权操作，CSI Proxy 就是为补上这块能力而生的中间层。这篇文章回顾了它的背景：CSI 自 1.13 起成为 Kubernetes 存储的标准接口，但 node plugin 必须接触宿主机，而 Windows 容器做不到。随后解释了 CSI Proxy 如何在命名管道上暴露 gRPC 接口，让容器里的驱动「隔空」调用宿主侧的二进制。最后交代 GA 做了哪些收敛（API 审查、v1 提升、向后兼容、版本漂移处理）、谁已经在用，以及后续方向。读者读完能理解 Windows 上持久化存储到底是怎么被打通的。

---

## 背景

面向 Kubernetes 的 Container Storage Interface（CSI）在 Kubernetes 1.13 发布时进入 GA。CSI 已经成为在 Kubernetes 这类容器编排系统（Container Orchestration systems，COs）上向容器化工作负载暴露块存储和文件存储的标准。它让第三方存储提供商可以编写和部署插件，而无需改动 Kubernetes 核心代码库。旧的 in-tree 驱动已被弃用，新的存储特性都在 CSI 中引入，因此让 CSI Driver 在 Windows 上可用就变得很重要。

Kubernetes 中的 CSI Driver 有两个主要组件：运行在控制平面的 controller plugin，以及运行在每个节点上的 node plugin。

- controller plugin 通常不需要直接访问宿主机，它的所有操作都可以通过 Kubernetes API 和外部控制平面服务完成。
- 然而 node plugin 需要直接访问宿主机，才能为 Kubernetes 的 kubelet 提供块设备和/或文件系统。由于 Windows 节点上的容器尚不具备执行特权操作的能力，[CSI Proxy 在 Kubernetes 1.18 中以 alpha 形式被引入](https://kubernetes.io/blog/2020/04/03/kubernetes-1-18-feature-windows-csi-support-alpha/)，作为让容器执行特权存储操作的一种途径。这使得容器化的 CSI Driver 得以运行在 Windows 节点上。

## CSI Proxy 是什么，CSI Driver 如何与它交互？

当一个使用持久卷的工作负载被调度时，它会经历 [CSI Spec](https://github.com/container-storage-interface/spec/blob/master/spec.md) 中定义的一系列步骤。首先，工作负载被调度到某个节点上运行。然后 CSI Driver 的 controller 组件会把持久卷 attach 到该节点。最后 CSI Driver 的 node 组件会在节点上挂载这个持久卷。

要支持 Windows 工作负载，CSI Driver 的 node 组件就需要运行在 Windows 节点上。目前还无法从运行在 Windows 节点上的容器化应用中执行各种特权操作，比如扫描磁盘设备、挂载文件系统等（Kubernetes 1.22 中以 alpha 引入的 [Windows HostProcess 容器](https://github.com/kubernetes/enhancements/issues/1981) 可以提供需要宿主机访问权限的能力，比如前面提到的这些操作）。不过，我们可以通过预先安装在 Windows 节点上的一个二进制程序（CSI Proxy）来执行这些操作。CSI Proxy 采用 client-server 架构，允许 CSI Driver 通过 gRPC 接口发起特权存储操作，该接口暴露在 CSI Proxy 启动时创建的命名管道（named pipe）之上。

下图示意了 Windows 节点上一次卷挂载请求的经过：

{{< figure src="/images/posts/kubernetes/391-csi-windows-support-with-csi-proxy-reaches-ga/01-csi-proxy-arch.svg"
    caption="Windows 节点上 CSI Driver 的 node plugin 通过命名管道上的 gRPC 调用宿主侧 csi-proxy.exe，由后者代替容器执行特权存储操作。" >}}

> 💡 **译注**：为什么非要绕一层 CSI Proxy？根因是 Windows 容器模型在 1.22 之前不提供「特权容器」——server silo 隔离下的容器进程没有宿主机文件系统与设备的管理员权限，无法调用 `Format-Volume`、`Mount-DiskImage` 这类 Win32/Storage API。把特权操作搬到宿主上常驻的 `csi-proxy.exe` 里，让容器只做 RPC 调用，是当时在不改动 Windows 容器隔离模型的前提下唯一可行的解法。这也是为什么后来 Windows HostProcess 容器一出现，社区就打算把 CSI Proxy 改成库直接链进驱动。

## CSI Proxy 进入 GA

CSI Proxy 开发团队与存储厂商密切合作，其中许多厂商早在 CSI Proxy 设计提案阶段就开始把它集成进自己的 CSI Driver 并反馈意见。这种合作暴露了需要新增 API 的使用场景、发现了 bug，也指出了文档待改进之处。

CSI Proxy 的设计 [KEP](https://github.com/kubernetes/enhancements/pull/2737) 已更新，以反映当前的 CSI Proxy 架构。同时补充了[开发文档](https://github.com/kubernetes-csi/csi-proxy/blob/master/docs/DEVELOPMENT.md)，供有兴趣参与新特性或 bug 修复的贡献者参考。

在达到 GA 之前，我们希望确保 API 既简单又一致。我们对 v1beta API group 做了大范围的 API 审查，确认 CSI Proxy 的 API 方法和消息与 [CSI Spec](https://github.com/container-storage-interface/spec/blob/master/spec.md) 中定义的命名约定保持一致。作为这项工作的一部分，我们把 [Disk](https://github.com/kubernetes-csi/csi-proxy/blob/master/docs/apis/disk_v1.md)、[Filesystem](https://github.com/kubernetes-csi/csi-proxy/blob/master/docs/apis/filesystem_v1.md)、[SMB](https://github.com/kubernetes-csi/csi-proxy/blob/master/docs/apis/smb_v1.md) 和 [Volume](https://github.com/kubernetes-csi/csi-proxy/blob/master/docs/apis/volume_v1.md) 这几个 API group 提升到 v1。

此外，用于从 Windows 节点获取系统信息的额外 Windows 系统 API，以及在 Windows 节点上挂载 iSCSI target 的支持，仍以 alpha API 形式提供，分别位于 [System API](https://github.com/kubernetes-csi/csi-proxy/tree/v1.0.0/client/api/system/v1alpha1) 和 [iSCSI API](https://github.com/kubernetes-csi/csi-proxy/tree/v1.0.0/client/api/iscsi/v1alpha2)。这些 API 在提升到 v1 之前还会继续改进。

CSI Proxy v1 与之前所有 v1betaX 版本兼容。GA 的 `csi-proxy.exe` 二进制能够处理来自 v1betaX 客户端的请求，这得益于自动生成的转换层——它把任意版本的客户端请求转换成与版本无关的请求，供 server 处理。针对所有即将提升到 v1 的 API group 的所有 API 版本，我们都补充了[集成测试](https://github.com/kubernetes-csi/csi-proxy/tree/v1.0.0/integrationtests)，以确保 CSI Proxy 向后兼容。

CSI Proxy 与和它交互的 CSI Driver 之间的版本漂移问题也被仔细考虑过。我们提供了一套[连接回退机制](https://github.com/kubernetes-csi/csi-proxy/pull/124)，让 CSI Driver 能处理多个版本的 CSI Proxy，从而平滑升级到 v1。这使得 CSI Driver（例如 GCE PD CSI Driver）可以[识别当前运行的是哪个版本的 CSI Proxy 二进制](https://github.com/kubernetes-sigs/gcp-compute-persistent-disk-csi-driver/pull/738)，并处理节点上部署的多个 CSI Proxy 二进制版本。

CSI Proxy v1 已经被许多 CSI Driver 使用，包括 [AWS EBS CSI Driver](https://github.com/kubernetes-sigs/aws-ebs-csi-driver/pull/966)、[Azure Disk CSI Driver](https://github.com/kubernetes-sigs/azuredisk-csi-driver/pull/919)、[GCE PD CSI Driver](https://github.com/kubernetes-sigs/gcp-compute-persistent-disk-csi-driver/pull/738) 和 [SMB CSI Driver](https://github.com/kubernetes-csi/csi-driver-smb/pull/319)。

## 未来计划

我们对 CSI Proxy 的未来非常期待。随着即将到来的 [Windows HostProcess 容器](https://github.com/kubernetes/enhancements/issues/1981)，我们正在考虑把 CSI Proxy 改造成一个由 CSI Driver 引用的库，作为现有 client/server 设计的补充。这样我们迭代新特性的速度会更快，因为不再需要 `csi-proxy.exe` 二进制。

> 💡 **译注**：从「独立进程 + RPC」变成「链进驱动的库」，收益不只是省一个二进制：少一次跨进程序列化、少一层版本协商、部署时也不用再单独安装和升级宿主侧组件。代价是特权逻辑会随驱动进入容器，因此它依赖 HostProcess 容器提供的宿主机访问能力。

## 如何参与？

这个项目和 Kubernetes 的所有项目一样，是来自不同背景的众多贡献者共同努力的成果。有兴趣参与 CSI Proxy 或 Kubernetes 存储系统任一部分设计与开发的人，可以加入 Kubernetes Storage Special Interest Group（SIG）。我们正在快速成长，始终欢迎新的贡献者。

如果想了解更多关于 Windows 上 CSI 支持的细节，请在 Kubernetes Slack 的 [#csi-windows](https://kubernetes.slack.com/messages/csi-windows) 频道联系我们。

## 致谢

CSI-Proxy 收到了来自 Kubernetes 社区成员的大量贡献。我们感谢所有为 CSI Proxy 做出贡献的人——无论是设计评审、bug 报告、bug 修复，还是一路以来对这个里程碑的持续支持：

- [Andy Zhang](https://github.com/andyzhangx)
- [Dan Ilan](https://github.com/jmpfar)
- [Deep Debroy](https://github.com/ddebroy)
- [Humble Devassy Chirammal](https://github.com/humblec)
- [Jing Xu](https://github.com/jingxu97)
- [Jean Rougé](https://github.com/wk8)
- [Jordan Liggitt](https://github.com/liggitt)
- [Kalya Subramanian](https://github.com/ksubrmnn)
- [Krishnakumar R](https://github.com/kkmsft)
- [Manuel Tellez](https://github.com/manueltellez)
- [Mark Rossetti](https://github.com/marosset)
- [Mauricio Poppe](https://github.com/mauriciopoppe)
- [Matthew Wong](https://github.com/wongma7)
- [Michelle Au](https://github.com/msau42)
- [Patrick Lang](https://github.com/PatrickLang)
- [Saad Ali](https://github.com/saad-ali)
- [Yuju Hong](https://github.com/yujuhong)

---

## 总结

- **问题定位**：Windows 容器没有特权能力，而 CSI 的 node plugin 必须接触宿主机设备与文件系统，二者冲突；CSI Proxy 用「宿主侧常驻二进制 + 容器侧 RPC」把冲突解开。
- **接口形式**：CSI Driver 通过命名管道上的 gRPC 调用 `csi-proxy.exe`，驱动本身不需要任何 Windows 特权。
- **GA 的实际内容**：Disk / Filesystem / SMB / Volume 四组 API 冻结为 v1；System 与 iSCSI 仍是 alpha，说明「查询系统信息」和「挂 iSCSI」这两块还在演进，生产使用时不要当作稳定接口。
- **兼容性是重点**：自动生成的版本转换层让 v1 服务端能吃 v1betaX 请求，连接回退机制让驱动能同时应付节点上的新旧版本——升级节点侧组件时不需要跟驱动严格对齐版本。
- **演进方向**：等 Windows HostProcess 容器成熟后，CSI Proxy 会从独立进程降级为被驱动引用的库，从而去掉额外的二进制与 RPC 层。
- **一句话概括**：CSI Proxy GA 意味着 Windows 节点上的持久化存储从「能用但要打补丁」变成了受支持的正式路径。
