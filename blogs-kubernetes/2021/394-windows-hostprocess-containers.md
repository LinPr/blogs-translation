# v1.22 alpha：Windows HostProcess 容器

> 原文标题：Alpha in v1.22: Windows HostProcess Containers
> 原文链接：https://kubernetes.io/blog/2021/08/16/windows-hostprocess-containers/
> 发布日期：2021-08-16
> 原文作者：Brandon Smith

---

## 核心要点

- Kubernetes v1.22 为含 Windows 节点的集群引入 **alpha** 特性 **HostProcess 容器**，让容器直接跑在宿主机上，行为与权限接近普通进程。
- 实现机制从原来的 **server silo** 换成 Windows **Job Objects**：整组进程作为一个 job 管理，**没有进程与文件系统隔离**，因此能按权限读写宿主机文件系统。
- 附带开启 **host network 模式**，HostProcess 容器可以创建在宿主机的网络命名空间中而不是自己的。
- 它对应的是 Linux 上的特权容器场景（kube-proxy、存储、网络），但 **Pod 安全策略不通用**——用于配置 Linux 特权容器的那套策略对 HostProcess 容器**不生效**。
- 使用前提：Kubernetes 1.22 开启该特性、containerd **1.5.4 及以上**、最新版 hcsshim；通过 `HostProcess Pod` 部署。
- 与 CSI Proxy 等既有方案的区别在于：后者靠宿主侧常驻二进制做 RPC 代理，HostProcess 容器则直接获得宿主机访问权，不再需要绕道。

## 导读

Windows 容器一直缺少 Linux 特权容器的对应物，导致 kube-proxy、存储、网络这些必须接触宿主机的组件在 Windows 上只能靠代理绕路。1.22 的 HostProcess 容器正面解决了这个问题：容器进程与宿主机之间不再有 silo 隔离，权限和普通进程一样。这篇文章说明了它的实现基础（Windows Job Objects）、与 Linux 特权容器的差异（尤其是 Pod 安全策略不通用这一点）、启用所需的版本条件，以及后续参与方式。想在没有 Linux 特权容器等价物的 Windows 上运行集群管理组件的人，这是目前唯一受支持的路径。

---

Kubernetes v1.22 为包含 Windows 节点的集群引入了一个新的 alpha 特性：HostProcess 容器。

HostProcess 容器旨在扩展 Windows 容器模型，以覆盖更广泛的 Kubernetes 集群管理场景。HostProcess 容器直接运行在宿主机上，其行为与访问权限与普通进程相似。借助 HostProcess 容器，用户可以打包并分发那些需要宿主机访问权的管理操作与功能，同时保留容器提供的版本管理与部署方式。这使得 Windows 容器可以用于 Kubernetes 中各类设备插件、存储和网络管理场景。随之而来的还有 host network 模式的启用——允许 HostProcess 容器创建在宿主机的网络命名空间内，而不是它自己的网络命名空间。HostProcess 容器还可以构建在现有的 Windows Server 2019（或更高版本）基础镜像之上，通过 Windows 容器运行时来管理，并以宿主机上或宿主机域内可用的任意用户身份运行。

在 Kubernetes 中，Linux 特权容器目前被用于多种关键场景，包括 kube-proxy（通过 kubeadm）、存储和网络场景。在此之前，要在 Windows 上支持这些场景需要借助代理（proxy）或其他实现来做变通。使用 HostProcess 容器后，集群运维人员不再需要登录到每台 Windows 节点上逐一配置管理任务和 Windows 服务。运维人员现在可以利用容器模型，轻松地把管理逻辑部署到任意数量的集群。

## 它是如何工作的？

Windows HostProcess 容器是用 Windows *Job Objects* 实现的，这与之前使用 server silo 的容器模型不同。Job object 是 Windows 操作系统的一个组件，它提供了把一组进程当作一个组（即 *job*）来管理、并为整个组分配资源约束的能力。Job object 是 Windows 操作系统特有的，与 Kubernetes 的 [Job API](https://kubernetes.io/docs/concepts/workloads/controllers/job/) 没有关系。它们没有进程或文件系统隔离，使得特权负载能够在具备正确权限的前提下查看和修改宿主机文件系统，以及其他宿主机资源。init 进程，以及它启动的或用户显式启动的任何进程，都被归入该容器的 job object。当 init 进程退出或被通知退出时，job 中的所有进程都会被通知退出，job handle 会被关闭，存储也会被卸载。

> 💡 **译注**：这里最关键的一句是「没有进程或文件系统隔离」。server silo 是 Windows 容器的默认隔离边界——它给容器一套自己的对象命名空间视图，容器进程看不到宿主机上的服务、注册表和文件。HostProcess 容器刻意放弃这层边界，只保留 Job Object 的资源记账与生命周期管理（一组进程一起管、一起退、一起限）。所以它本质上不是「更宽松的容器」，而是「用容器镜像分发方式打包的宿主进程」——这也解释了为什么它的 Pod 安全策略必须与 Linux 特权容器分开定义。

HostProcess 容器与 Linux 特权容器支撑着相似的场景，但实现方式差异很大（命名不同正源于此）。HostProcess 容器有自己的一套 pod 安全策略。那些用于配置 Linux 特权容器的策略**不适用**于它。为 Windows 宿主机开启特权访问与 Linux 是完全不同的过程，因此两者在配置和能力上差异显著。下图说明了 Windows HostProcess 容器的整体架构：

![HostProcess 容器跳过 server silo 隔离，与宿主机共享文件系统、网络与用户身份；同一 Job Object 内的所有进程随 init 进程一起退出。](/images/posts/kubernetes/394-windows-hostprocess-containers/01-hostprocess-arch.svg)

## 我该怎么用它？

HostProcess 容器可以在 [HostProcess Pod](https://kubernetes.io/docs/tasks/configure-pod-container/create-hostprocess-pod/) 中运行。在 Kubernetes 1.22 上启用该特性、使用 containerd 1.5.4 或更高版本的容器运行时，以及最新版本的 hcsshim，那么部署一个带有[正确 HostProcess 配置](https://kubernetes.io/docs/tasks/configure-pod-container/create-hostprocess-pod/#before-you-begin)的 pod spec，就能运行 HostProcess 容器。想开始运行 Windows 容器，请参阅 [Windows in Kubernetes](https://kubernetes.io/docs/setup/production-environment/windows/) 的通用指引。

## 我能在哪里了解更多？

- 动手实践 [Create a Windows HostProcess Pod](https://kubernetes.io/docs/tasks/configure-pod-container/create-hostprocess-pod/)
- 阅读 Kubernetes 的 [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/)
- 阅读增强提案 [Windows Privileged Containers and Host Networking Mode](https://github.com/kubernetes/enhancements/tree/master/keps/sig-windows/1981-windows-privileged-container-support)（KEP-1981）

## 我该如何参与？

HostProcess 容器正在积极开发中。SIG Windows 欢迎来自社区的建议。加入 [SIG Windows](https://github.com/kubernetes/community/tree/master/sig-windows) 参与贡献！

---

## 总结

- **它是什么**：一种跑在 Windows 宿主机上的容器，用 Windows Job Objects 而非 server silo 实现，因此没有进程/文件系统隔离，权限等同于同用户的普通进程。
- **补的缺口**：Windows 此前没有 Linux 特权容器的等价物，kube-proxy、存储、网络组件只能靠代理变通；HostProcess 容器让这些组件能直接以容器形式分发。
- **关键差异**：Pod 安全策略与 Linux 特权容器**完全不通用**，为 Linux 写的 privileged 配置不会保护也不会限制 Windows HostProcess 容器，需要单独定义。
- **版本前提**：Kubernetes 1.22 + containerd ≥ 1.5.4 + 最新 hcsshim，三者缺一不可；alpha 阶段接口仍可能变化。
- **风险**：容器内的进程能看到并修改宿主机文件系统、可加入宿主机网络命名空间，一旦镜像被替换后果远超普通容器——这也是它必须与 Linux 特权容器分开做安全模型的原因。
- **一句话概括**：HostProcess 容器让「用容器分发宿主进程」在 Windows 上成为正规做法，代价是必须重新设计一套安全边界。
