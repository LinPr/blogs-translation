# 原始块设备卷（Raw Block Volume）进入 Beta

> 原文标题：Raw Block Volume support to Beta
> 原文链接：https://kubernetes.io/blog/2019/03/07/raw-block-volume-support-to-beta/
> 发布日期：2019-03-07

---

## 核心要点

- Kubernetes **v1.13** 把 raw block volume 支持推进到 beta：持久卷可以直接以**块设备**的形式暴露进容器，而不是挂载好的文件系统。
- API 只有两处差异：PVC/PV 上设 `volumeMode: "Block"`；Pod 里用 `volumeDevices` / `devicePath` 代替 `volumeMounts` / `mountPath`。
- **卷模式必须匹配**：`Block` 类型的 PVC 只能绑定 `Block` 类型的 PV，`Filesystem` 类型的只能绑 `Filesystem` 类型的。
- 截至发文，支持 raw block 的 in-tree 卷类型有 9 种：AWS EBS、Azure Disk、Cinder、Fibre Channel、GCE PD、iSCSI、Local volumes、RBD（Ceph）、vSphere。
- 面向数据库与软件定义存储这类「自带存储逻辑」的应用，绕过文件系统层能省掉不必要的开销。
- CSI 驱动的 raw block 支持当时仍是 **alpha**；另外在容器内发 SCSI 命令需要给安全上下文加 `SYS_RAWIO` capability。

## 导读

这篇文章解释 Kubernetes 为什么要在「挂载文件系统」之外再提供「直接给块设备」这条路，以及具体怎么声明和使用。答案指向一类特殊应用：数据库和软件定义存储系统宁愿自己管理底层存储的布局，不愿意让文件系统层插手。文章给出了 PVC 与 Pod 两段最小 YAML、支持该特性的卷插件清单，以及两个容易被忽略的坑——卷模式不匹配导致绑定失败，以及容器内实际拿到的设备类型没有保证。

---

Kubernetes v1.13 把 raw block volume 支持推进到 beta。这个特性允许持久卷以块设备的形式暴露在容器内部，而不是作为挂载的文件系统。

## 什么是块设备？

块设备支持以固定大小的块为单位随机访问数据。硬盘、SSD、CD-ROM 驱动器都是块设备的例子。

典型情况下，持久存储是以分层方式实现的：文件系统（比如 ext4）位于块设备（比如机械硬盘或 SSD）之上。应用随后读写的是文件，而不是直接操作块。操作系统负责使用指定的文件系统，把文件的读写以块的形式落到下层设备上。

值得注意的是，整块磁盘是块设备，磁盘分区也是块设备，存储区域网络（SAN）设备提供的 LUN 同样是块设备。

## 为什么要给 Kubernetes 加上 raw block 卷？

有一些专用应用需要直接访问块设备，比如因为文件系统层引入了不必要的开销。最常见的场景是数据库，它们更愿意把数据直接组织在底层存储上。任何自身实现了某种存储服务的软件（软件定义存储系统）也普遍使用裸块设备。

从程序员的角度看，块设备就是一个非常大的字节数组，通常对读写有某种最小粒度要求，往往是 512 字节，但也常见 4K 或更大。

随着在 Kubernetes 里运行数据库软件和存储基础设施软件变得越来越普遍，Kubernetes 对裸块设备支持的需求也越来越重要。

## 哪些卷插件支持 raw block？

截至本文发布，以下 in-tree 卷类型支持 raw block：

- AWS EBS
- Azure Disk
- Cinder
- Fibre Channel
- GCE PD
- iSCSI
- Local volumes
- RBD (Ceph)
- Vsphere

Out-of-tree 的 [CSI 卷驱动](https://kubernetes.io/blog/2019/01/15/container-storage-interface-ga/)也可能支持 raw block 卷。Kubernetes 对 raw block 卷的 CSI 支持目前是 alpha。参见[这份文档](https://kubernetes-csi.github.io/docs/raw-block.html)。

## Kubernetes raw block 卷 API

raw block 卷与普通卷有大量共同点。两者都通过创建绑定到 `PersistentVolume` 的 `PersistentVolumeClaim` 对象来申请，并通过把卷放进 `PodSpec` 的 volumes 数组挂到 Pod 上。

不过有两个重要差异。第一，要申请 raw block 的 `PersistentVolumeClaim`，你必须在 `PersistentVolumeClaimSpec` 里设置 `volumeMode = "Block"`。留空 `volumeMode` 等同于指定 `volumeMode = "Filesystem"`，也就是传统行为。`PersistentVolume` 在其 `PersistentVolumeSpec` 里也有 `volumeMode` 字段，`"Block"` 类型的 PVC 只能绑定 `"Block"` 类型的 PV，`"Filesystem"` 的 PVC 只能绑定 `"Filesystem"` 的 PV。

第二，在 Pod 里使用 raw block 卷时，你必须在 `PodSpec` 的 Container 部分指定 `VolumeDevice` 而不是 `VolumeMount`。`VolumeDevices` 用的是 `devicePaths` 而不是 `mountPaths`，在容器内部，应用会在该路径看到一个设备，而不是一个挂载好的文件系统。

应用在容器内打开、读写这个设备节点，和在非容器化或虚拟化环境里与系统中任何块设备交互的方式一样。

![两条路径的分叉点只有两处：PVC/PV 上的 volumeMode，以及 Pod 里用 volumeDevices 还是 volumeMounts；卷模式不匹配会导致绑定失败。](/images/posts/kubernetes/265-raw-block-volume-support-to-beta/01-filesystem-vs-block.svg)

## 创建新的 raw block PVC

首先，确认你选择的 StorageClass 关联的 provisioner 支持 raw block。然后创建 PVC。

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: my-pvc
spec:
  accessModes:
    - ReadWriteMany
  volumeMode: Block
  storageClassName: my-sc
  resources:
    requests:
    storage: 1Gi
```

## 使用 raw block PVC

当你在 pod 定义里使用这个 PVC 时，你选择的是块设备的 device path，而不是文件系统的 mount path。

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: my-pod
spec:
  containers:
    - name: my-container
      image: busybox
      command:
        - sleep
        - "3600"
      volumeDevices:
        - devicePath: /dev/block
          name: my-volume
      imagePullPolicy: IfNotPresent
  volumes:
    - name: my-volume
      persistentVolumeClaim:
        claimName: my-pvc
```

## 作为存储厂商，我如何给自己的 CSI 插件加上 raw block 设备支持？

CSI 插件的 raw block 支持仍然是 alpha，但今天就可以加。 [CSI 规范](https://github.com/container-storage-interface/spec/blob/master/spec.md)详细说明了如何处理带有 `BlockVolume` 能力而非 `MountVolume` 能力的卷请求。CSI 插件可以同时支持两种卷，也可以只支持其中一种。更多细节见[这份文档](https://kubernetes-csi.github.io/docs/raw-block.html)。

## 问题与坑

因为块设备确实是设备，所以有可能在容器内部对它们做那些文件系统卷上做不到的底层操作。例如，实际上就是 SCSI 磁盘的块设备，支持用 Linux ioctl 向设备发送 SCSI 命令。

不过默认情况下，Linux 不允许容器从内部向磁盘发送 SCSI 命令。要做到这一点，你必须给容器的安全上下文授予 `SYS_RAWIO` capability。参见[这份文档](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/#set-capabilities-for-a-container)。

另外，虽然 Kubernetes 保证把某个块设备交付给容器，但并不保证它实际上就是 SCSI 磁盘，或者任何别的特定类型磁盘。用户必须自己确保期望的磁盘类型与 pod 匹配，或者只部署能处理多种块设备类型的应用。

> 💡 **译注**：`volumeMode` 是 **PVC 与 PV 之间**的绑定约束，不是容器的挂载方式。这意味着即使 Pod 侧写对了 `volumeDevices`，只要 PVC 是 `Filesystem` 模式，绑定仍然会失败。反过来，一个已绑定为 `Block` 的 PV 也不能被当成目录挂载——卷模式在绑定那一刻就定死了，这也是升级既有工作负载时最容易忽略的地方。

## 我能从哪里了解更多？

查看关于该特性的更多文档：[Raw Block Volume Support](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#raw-block-volume-support)

我怎么参与？

加入 Kubernetes storage SIG 与 CSI 社区，帮我们加上更多出色的特性、改进 raw block storage 这类现有特性！

<https://github.com/kubernetes/community/tree/master/sig-storage>
<https://github.com/container-storage-interface/community/blob/master/README.md>

特别感谢所有帮助把块卷支持加入 Kubernetes 的贡献者，包括：

- Ben Swartzlander (<https://github.com/bswartz>)
- Brad Childs (<https://github.com/childsb>)
- Erin Boyd (<https://github.com/erinboyd>)
- Masaki Kimura (<https://github.com/mkimuram>)
- Matthew Wong (<https://github.com/wongma7>)
- Michelle Au (<https://github.com/msau42>)
- Mitsuhiro Tanino (<https://github.com/mtanino>)
- Saad Ali (<https://github.com/saad-ali>)

---

## 总结

- **什么时候该用 Block 模式：** 应用自己就要管底层布局——数据库、软件定义存储，或者任何会跳过文件系统直接做 I/O 的软件。普通无状态服务用不上它。
- **两个必改点，缺一不可：** PVC/PV 的 `volumeMode: "Block"`，以及 Pod 里的 `volumeDevices` + `devicePath`。只改一半就会在绑定阶段失败。
- **Beta 不代表到处可用。** in-tree 支持 9 种类型，但 CSI 侧当时还是 alpha；升级到云厂商的 CSI 驱动时，要确认该驱动已经实现 `BlockVolume` 能力。
- **设备类型是用户的责任。** Kubernetes 只保证「给了一个块设备」，不保证它是 SCSI 盘还是 NVMe；需要发 SCSI 命令这类操作时还得显式授予 `SYS_RAWIO`，这会放大容器权限，属于要谨慎评估的边界。
- **一句话概括：** 这是把文件系统层从存储路径上摘掉的一把开关，省下了开销，也把「设备到底是什么」的判断权交回给应用。
