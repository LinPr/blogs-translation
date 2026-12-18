# 认识 KubeVirt

> 原文标题：Getting to Know Kubevirt
> 原文链接：https://kubernetes.io/blog/2018/05/22/getting-to-know-kubevirt/
> 发布日期：2018-05-22

---

## 核心要点

- KubeVirt 是 Kubernetes 的虚拟机管理 add-on：通过 CRD 增加 `VirtualMachine` 等资源类型，让 VM 和容器跑在同一套集群里，用 `kubectl` 就能管。
- VM 不是跑在 Kubernetes 之外，而是**跑在普通的 Pod 里**——因此它直接获得 Pod 级别的网络与存储，也直接受 Pod 生命周期约束。
- 组件分工是三层：`virt-controller` 在集群级响应 VM 对象并创建 Pod；`virt-handler` 在每个节点上把 VM 规格翻译成 libvirt 域；`virt-launcher` 作为 Pod 的主容器，用容器内的 libvirtd 真正启动、监控并在退出后终止 VM。
- 存储有四种卷：PVC 卷（持久化首选，当时要求 iSCSI 块设备）、Ephemeral 卷（以网络卷为只读后端的写时复制镜像）、Registry Disk 卷（从镜像仓库拉取内嵌 qcow/raw 磁盘）、CloudInit NoCloud 卷（向 guest 注入 cloud-init 配置）。
- 网络无需特殊配置：每个 VM 自动获得与普通 Pod 一致的基础网络能力，对外暴露端口用普通 Kubernetes Service 即可。

## 导读

已经习惯在 Kubernetes 上跑容器的人，迟早会遇到一类「不适合容器化」的负载：遗留应用、需要不同内核版本、甚至需要另一个操作系统的东西。KubeVirt 的思路不是另起一套虚拟化管理平台，而是把 VM 塞进 Pod——于是调度、网络、存储、`kubectl` 全部复用 Kubernetes 已有的那套。这篇文章从组件层面拆解了这件事怎么成立：CRD 定义 VM 对象，`virt-controller` 负责集群级编排，`virt-handler` 落在每个节点上做翻译，`virt-launcher` 在 Pod 里借 libvirtd 拉起真实的 qemu 进程。读完之后你会清楚一个 VM 从 `kubectl apply` 到 domain 启动，中间经过了谁。

---

一旦你习惯了在 Kubernetes 上运行 Linux 容器负载，你可能会希望能在自己的 Kubernetes 集群上运行其他种类的负载。也许你需要运行一个并非为容器架构设计的应用，或者它需要的 Linux 内核版本——乃至完全不同的操作系统——与容器宿主机上可用的版本不一样。

这类负载往往很适合跑在虚拟机（VM）里，而 [KubeVirt](http://www.kubevirt.io/)——一个 Kubernetes 的虚拟机管理 add-on——目标就是让用户能在自己的 Kubernetes 或 OpenShift 集群中，把 VM 和容器放在一起跑。

KubeVirt 通过 Kubernetes 的 [Custom Resource Definitions API](https://kubernetes.io/docs/concepts/api-extension/custom-resources/#customresourcedefinitions)（CRD），为 VM 以及 VM 集合增加资源类型，从而扩展 Kubernetes。KubeVirt 的 VM 运行在普通的 Kubernetes Pod 中，在那里它们能使用标准的 Pod 网络与存储，并且可以用 `kubectl` 这类标准 Kubernetes 工具管理。

与使用 oVirt 或 OpenStack 之类的方案相比，用 Kubernetes 跑 VM 需要一点适应，而理解 KubeVirt 的基本架构是个不错的起点。

在这篇文章里，我们会从较高层面讨论 KubeVirt 涉及的一些组件：CRD、KubeVirt 的 `virt-controller`、`virt-handler` 与 `virt-launcher` 组件、libvirt、存储和网络。

### KubeVirt 组件

### Custom Resource Definitions

Kubernetes 资源是 Kubernetes API 中的端点，用于存储相关的 API 对象集合。例如，内置的 pods 资源包含一组 Pod 对象。Kubernetes 的 [Custom Resource Definition](https://kubernetes.io/docs/concepts/api-extension/custom-resources/#customresourcedefinitions) API 允许用户通过定义具有给定名称与 schema 的新对象来扩展 Kubernetes。一旦你把自定义资源应用到集群，Kubernetes API server 就会为你提供该自定义资源的服务并处理其存储。

KubeVirt 最主要的 CRD 是 `VirtualMachine`（VM）资源，它在 Kubernetes API server 内包含一组 VM 对象。VM 资源定义了虚拟机本身的所有属性，例如机器与 CPU 类型、RAM 与 vCPU 的数量，以及 VM 中可用网卡的数量与类型。

### virt-controller

`virt-controller` 是一个 Kubernetes [Operator](https://coreos.com/operators/)，负责集群范围的虚拟化功能。当新的 VM 对象被提交到 Kubernetes API server 时，`virt-controller` 会注意到它，并创建用于运行该 VM 的 Pod。当 Pod 被调度到某个特定节点后，`virt-controller` 会把节点名写回 VM 对象，并把后续职责交给一个节点级的 KubeVirt 组件——`virt-handler`，集群中每个节点上都运行着它的一个实例。

### virt-handler

与 `virt-controller` 一样，`virt-handler` 也是反应式的：它监听 VM 对象的变化，并执行把 VM 变为所需状态所必需的全部操作。`virt-handler` 读取 VM 规格，并通过 VM 所在 Pod 中的 libvirtd 实例发出创建对应 domain 的信号。当 VM 对象被删除时，`virt-handler` 观察到删除动作并关闭 domain。

### virt-launcher

每个 VM 对象会创建一个 Pod。这个 Pod 的主容器运行 KubeVirt 的 `virt-launcher` 组件。`virt-launcher` Pod 的主要用途，是提供用于承载 VM 进程的 cgroup 与 namespace。

`virt-handler` 通过把 VM 的 CRD 对象传给 `virt-launcher`，来通知它启动 VM。随后 `virt-launcher` 使用其容器内的本地 libvirtd 实例启动 VM。此后 `virt-launcher` 监控 VM 进程，并在 VM 退出后终止。

如果 Kubernetes 运行时试图在 VM 退出之前关闭 `virt-launcher` Pod，`virt-launcher` 会把来自 Kubernetes 的信号转发给 VM 进程，并尽力推迟 Pod 的终止，直到 VM 成功关闭。

```
# kubectl get pods

NAME                                   READY     STATUS        RESTARTS   AGE
virt-controller-7888c64d66-dzc9p   1/1       Running   0          2h
virt-controller-7888c64d66-wm66x   0/1       Running   0          2h
virt-handler-l2xkt                 1/1       Running   0          2h
virt-handler-sztsw                 1/1       Running   0          2h
virt-launcher-testvm-ephemeral-dph94   2/2       Running       0          2h
```

下图示意这些组件各自落在哪一层：

![KubeVirt 的组件分层：API server 里的 VirtualMachine CRD 定义规格，集群级的 virt-controller 建 Pod，节点级的 virt-handler 下发指令，Pod 内的 virt-launcher 与 libvirtd 最终拉起 qemu 进程。](/images/posts/kubernetes/213-getting-to-know-kubevirt/01-components.svg)

### libvirtd

每个 VM Pod 中都存在一个 libvirtd 实例。`virt-launcher` 使用 libvirtd 管理 VM 进程的生命周期。

> 💡 **译注**：为什么 KubeVirt 要绕这么一圈——controller 建 Pod、handler 通知、launcher 再调 libvirtd——而不是让某个进程直接 `qemu-system-x86_64`？因为「VM 活在一个 Pod 里」这个约束要求有人承担 Pod 的 PID 1：`virt-launcher` 就是那个 init 进程，它得保证 VM 的 qemu 进程是 Pod 主容器里的子进程，这样 cgroup 的资源限制、Pod 的 namespace 隔离、以及 `kubectl logs/exec` 才有意义。同时，把「谁来决定」（controller）和「在哪儿执行」（handler/launcher）拆开，才能让 VM 像 Deployment 一样被重新调度——Pod 被驱逐时，新的 launcher Pod 起来后会重新拉起同一个 domain 定义。

### 存储与网络

KubeVirt 的 VM 可以配置磁盘，磁盘由卷支撑。

[Persistent Volume Claim](https://github.com/kubevirt/kubevirt/blob/master/docs/direct-pv-disks.md) 卷把 Kubernetes 的持久卷作为磁盘直接挂到 VM 上。这是为 KubeVirt VM 提供持久化存储的主要方式。目前持久卷必须是 iSCSI 块设备，不过启用[基于文件的 PV 磁盘](https://kubevirt.gitbooks.io/user-guide/disks-and-volumes.html#persistentvolumeclaim)的工作正在进行中。

[Ephemeral Volumes](https://kubevirt.gitbooks.io/user-guide/disks-and-volumes.html#ephemeral-volume) 是本地写时复制镜像，使用一个网络卷作为只读的后端存储。KubeVirt 在 VM 启动时动态生成与该 VM 关联的临时镜像，并在 VM 停止时丢弃它们。目前，临时卷必须由 PVC 卷支撑。

[Registry Disk](https://kubevirt.gitbooks.io/user-guide/disks-and-volumes.html#registrydisk) 卷引用内嵌了 qcow 或 raw 磁盘的 docker 镜像。顾名思义，这些卷是从容器镜像仓库拉取的。与普通的临时容器镜像一样，这些卷中的数据只在 Pod 存活期间保留。

[CloudInit NoCloud](https://kubevirt.gitbooks.io/user-guide/disks-and-volumes.html#cloudinitnocloud) 卷为 VM 提供一个 cloud-init 的 NoCloud user-data 数据源，它作为一个磁盘被加到 VM 上，可供安装了 cloud-init 的 guest 从中获取配置细节。Cloud-init 的具体内容可以用明文提供，也可以是 base64 编码的 UserData 文件，或者通过 Kubernetes secret 提供。

在下面的示例中，配置了一个 Registry Disk 来提供用于启动 VM 的镜像；同时配了一个 cloudInit NoCloud 卷，其中以明文形式在 `userData` 字段里放了一个 ssh-key，用于向 VM 认证：

```yaml
apiVersion: kubevirt.io/v1alpha1
kind: VirtualMachine
metadata:
  name: myvm
spec:
  terminationGracePeriodSeconds: 5
  domain:
    resources:
      requests:
        memory: 64M
    devices:
      disks:
      - name: registrydisk
        volumeName: registryvolume
        disk:
          bus: virtio
      - name: cloudinitdisk
        volumeName: cloudinitvolume
        disk:
          bus: virtio
  volumes:
    - name: registryvolume
      registryDisk:
        image: kubevirt/cirros-registry-disk-demo:devel
    - name: cloudinitvolume
      cloudInitNoCloud:
        userData: |
          ssh-authorized-keys:
            - ssh-rsa AAAAB3NzaK8L93bWxnyp test@test.com
```

与普通 Kubernetes Pod 一样，每个 KubeVirt VM 都会自动获得基础网络能力，特定的 TCP 或 UDP 端口可以通过普通的 Kubernetes Service 暴露给外部世界。不需要特殊的网络配置。

### 参与进来

KubeVirt 的开发正在加速，项目非常欢迎新的贡献者。如果你有兴趣参与，可以看看项目的 [open issues](https://github.com/kubevirt/kubevirt/issues)，以及[项目日历](https://calendar.google.com/embed?src=18pc0jur01k8f2cccvn5j04j1g@group.calendar.google.com)。

如果你需要帮助或想聊聊，可以通过 freenode IRC 的 `#kubevirt` 频道联系团队，或者加入 KubeVirt 的[邮件列表](https://groups.google.com/forum/#!forum/kubevirt-dev)。用户文档在 <https://kubevirt.gitbooks.io/user-guide/>。

---

## 总结

- KubeVirt 的设计选择是「寄生」而非「并存」：VM 是 Pod 的一种用法，而不是与 Kubernetes 平行的第二套调度系统。这决定了它能白拿 Service、PVC、NetworkPolicy 等既有能力。
- 三个组件按作用域分工：`virt-controller` 关心「该不该有这个 Pod」，`virt-handler` 关心「这个节点上的 domain 该是什么状态」，`virt-launcher` 关心「这个 Pod 里的进程别先死」。排查问题时按作用域定位，比按名字猜要快。
- `virt-launcher` 作为 Pod 主容器还承担了优雅终止的职责——它会把 Kubernetes 的终止信号转发给 guest 并尽量等 VM 自己关机，`terminationGracePeriodSeconds` 因此对 VM 同样有效。
- 存储选型要看清生命周期预期：需要跨重启保留选 PVC；一次性根盘用 Registry Disk；需要「每次启动都是干净镜像」用 Ephemeral；首次启动的注入配置走 CloudInit NoCloud。
- 当时的限制要留意：PVC 卷要求 iSCSI 块设备，Ephemeral 卷必须由 PVC 支撑——这两点在 2018 年是硬约束，不是可选项。
