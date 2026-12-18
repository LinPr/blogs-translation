# Kubernetes 1.26：Windows HostProcess 容器正式 GA

> 原文标题：Kubernetes 1.26: Windows HostProcess Containers Are Generally Available
> 原文链接：https://kubernetes.io/blog/2022/12/13/windows-host-process-containers-ga/
> 发布日期：2022-12-13
> 原文作者：Brandon Smith (Microsoft), Mark Rossetti (Microsoft)

---

## 核心要点

- HostProcess 容器在 Kubernetes 1.26 达到 **GA**，它是 Windows 上对应 Linux 特权容器的能力：容器进程直接跑在宿主机上，并以你指定的用户身份执行。
- 它替换掉了「SSH/WinRM 连上 Windows 节点跑 PowerShell」那套运维方式：安装 Windows 服务、改注册表、管理 TLS 证书、调整网络配置、部署 node-exporter，都能用原生 Kubernetes API 完成。
- 实现上不再用 server silo，改用 Windows **Job Objects**：没有进程与文件系统隔离，容器进程组共享宿主机的网络命名空间，可以读写宿主机可见的存储。
- HostProcess 容器有自己的 `PodSecurityContext` 字段，Linux 特权容器那套配置**不适用**，两种「特权」的实现路径完全不同。
- 走向 Stable 之前补了两个能力：以本地用户账户身份运行，以及更简单的卷挂载访问方式。
- 使用限制很明确：同一个 Pod 内不能混用 HostProcess 容器与普通 Windows 容器，且节点需要 containerd v1.7 或更高版本作为容器运行时。

## 导读

一直在等的那一天到了：Windows 上的特权容器 HostProcess 在 1.26 转为 GA。它解决的问题很具体——节点初始化、驱动安装、监控采集这类必须触碰宿主机的活儿，过去只能靠远程登录脚本，现在可以打成镜像、用 Pod 声明、被控制器管理。代价是隔离性：它不像普通 Windows 容器那样把进程关进 silo，而是以 Job Object 的方式直接跑在主机上。读完你会清楚它和 Linux 特权容器差别在哪、什么时候该用、以及为什么不能和普通 Windows 容器塞进同一个 Pod。

---

盼望已久的一天终于来了：HostProcess 容器——Windows 上等同于 Linux 特权容器的能力——终于在 **Kubernetes 1.26 达到 GA**。

HostProcess 容器是什么，它又为什么有用？

集群运维人员常常要在节点交付时做一堆配置：安装 Windows 服务、配置注册表键、管理 TLS 证书、调整网络配置，甚至部署 Prometheus 的 node-exporter 这类监控工具。过去在 Windows 节点上做这些事，通常是通过 SSH 或 WinRM 会话跑 PowerShell 脚本，再配合云厂商的虚拟机管理工具。有了 HostProcess 容器，你可以用 Kubernetes 原生 API 以最小的代价完成这些事，甚至更多。

现在你可以把任意负载打包进容器镜像、在运行时把卷映射进容器，然后像管理其他 Kubernetes 工作负载一样管理它们。你既得到了容器化打包与部署方式带来的全部好处，又降低了管理与开发两方面的成本。集群运维人员需要手工登录 Windows 节点执行管理职责的日子，已经过去了。

[HostProcess 容器](https://kubernetes.io/docs/tasks/configure-pod-container/create-hostprocess-pod/)与常规的 Windows Server 容器差异相当大。它们以进程的形式直接运行在宿主机上，并沿用你所指定的用户的访问策略。HostProcess 容器以 Windows 内置的系统账户运行，或以你定义的某个用户组中的临时用户身份运行。HostProcess 容器还共享宿主机的网络命名空间，并能访问、配置宿主机可见的存储挂载。与之相反，Windows Server 容器高度隔离，位于独立的执行命名空间中；默认情况下，从 Windows Server 容器直接访问宿主机是被明确禁止的。

## 它是怎么工作的？

Windows HostProcess 容器是用 Windows 的 [*Job Objects*](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects) 实现的，这与此前基于 server silo 的容器模型不同。Job Objects 是 Windows 操作系统的一个组件，能够把一组进程当作一个整体（也就是一个 *job*）来管理，并给整个组施加资源约束。Job objects 是 Windows 操作系统特有的，与 Kubernetes 的 [Job API](https://kubernetes.io/docs/concepts/workloads/controllers/job/) 没有任何关系。它们不做进程或文件系统隔离，因此特权负载可以按所需权限查看和修改宿主文件系统，以及其他宿主机资源。init 进程以及它启动的所有进程（包括用户显式启动的进程）都被归入该容器对应的 job object。当 init 进程退出或被通知退出时，job 中所有进程都会被通知退出，job handle 被关闭，存储被卸载。

HostProcess 容器与 Linux 特权容器支持相似的场景，但实现方式差别很大（命名上的差别正是由此而来）。HostProcess 容器有自己的一套 [PodSecurityContext](https://kubernetes.io/docs/reference/generated/kubernetes-api/v1.25/#windowssecuritycontextoptions-v1-core) 字段，用来配置 Linux 特权容器的那些字段对它们**不生效**。为 Windows 宿主机开启特权访问，与 Linux 上的做法在根本上是两件不同的事，因此两者的配置方式和能力集差异显著。下图给出 Windows HostProcess 容器的整体结构，并与常规 Windows Server 容器对比：

![Windows Server 容器靠 server silo 做隔离，HostProcess 容器则用 Job Object 把进程组直接挂在宿主机上，共享宿主网络命名空间、按指定用户身份访问宿主资源。](/images/posts/kubernetes/475-windows-host-process-containers-ga/01-container-model.svg)

在转为 Stable 之前，这个特性补上了两个重要能力：以本地用户账户运行，以及一种更简单的卷挂载访问方式。想了解更多，请阅读[创建一个 Windows HostProcess Pod](https://kubernetes.io/docs/tasks/configure-pod-container/create-hostprocess-pod/)。

> 💡 **译注**：为什么 HostProcess 不复用 Linux 特权容器那套 `securityContext.privileged`，而要另造一套字段？因为两者的权限模型根本不同。Linux 侧是靠 capability、namespace 与 cgroup 在同一个内核里做权限裁剪，容器进程本质仍是宿主机进程，只是被剥掉了大部分能力，所以「提权」= 把 capability 加回去。Windows 侧普通容器跑在 server silo（一种轻量级隔离环境）里，进程与宿主之间有真实的边界；HostProcess 干脆放弃这层边界，改用 Job Object 只做「进程组 + 资源约束」管理。既然没有边界要拆，「特权」这个概念就无从复用，只能单独定义运行身份、卷访问方式这些维度。

## 实际使用中的 HostProcess 容器

Kubernetes SIG Windows 一直在积极使用 HostProcess 容器——甚至在 GA 之前就已经在用。他们很高兴能用 HostProcess 容器来做一批过去很头疼的重要工作。

这里只列出众多用例中的几例，连同示例部署：

- [CNI 方案与 kube-proxy](https://github.com/kubernetes-sigs/sig-windows-tools/tree/master/hostprocess/calico#calico-example)
- [windows-exporter](https://github.com/prometheus-community/windows_exporter/blob/master/kubernetes/windows-exporter-daemonset.yaml)
- [csi-proxy](https://github.com/kubernetes-sigs/sig-windows-tools/tree/master/hostprocess/csi-proxy)
- [Windows-debug 容器](https://github.com/jsturtevant/windows-debug)
- [ETW 事件流](https://github.com/kubernetes-sigs/sig-windows-tools/tree/master/hostprocess/eventflow-logger)

## 我要怎么用？

HostProcess 容器可以用你选定的任意基础镜像构建。不过为了方便，我们做了一个 [HostProcess 容器基础镜像](https://github.com/microsoft/windows-host-process-containers-base-image)。这个镜像只有几 KB 大小，也不继承常规 Windows Server 容器那些兼容性要求，因此它可以在任何 Windows Server 版本上运行。

要使用微软的这个镜像，把它写进你的 `Dockerfile`：

```
FROM mcr.microsoft.com/oss/kubernetes/windows-host-process-containers-base-image:v1.0.0
```

你可以在 [HostProcess Pod](https://kubernetes.io/docs/concepts/workloads/pods/#privileged-mode-for-containers) 里运行 HostProcess 容器。

要开始运行 Windows 容器，请参阅[部署 Windows 节点](https://kubernetes.io/docs/setup/production-environment/windows/)的通用指引。如果你有一个满足条件的节点（例如操作系统为 Windows、容器运行时为 containerd v1.7 或更高版本），就可以部署一个带一个或多个 HostProcess 容器的 Pod。更多信息见[创建一个 Windows HostProcess Pod - 前提条件](https://kubernetes.io/docs/tasks/configure-pod-container/create-hostprocess-pod/#before-you-begin)。

请注意，同一个 Pod 内不能把 HostProcess 容器与普通 Windows 容器混在一起用。

## 我可以从哪里了解更多？

- 动手做一遍[创建一个 Windows HostProcess Pod](https://kubernetes.io/docs/tasks/configure-pod-container/create-hostprocess-pod/)
- 阅读 Kubernetes 的 [Pod 安全标准](https://kubernetes.io/docs/concepts/security/pod-security-standards/)与 [Pod 安全准入](https://kubernetes.io/docs/concepts/security/pod-security-admission/)
- 阅读增强提案 [Windows Privileged Containers and Host Networking Mode](https://github.com/kubernetes/enhancements/tree/master/keps/sig-windows/1981-windows-privileged-container-support)（KEP-1981）
- 观看 KubeCon NA 2022 的演讲 [Windows HostProcess for Configuration and Beyond](https://www.youtube.com/watch?v=LcXT9pVkwvo)

## 我要怎么参与？

加入 [SIG Windows](https://github.com/kubernetes/community/tree/master/sig-windows) 一起贡献！

---

## 总结

- **定位**：HostProcess 容器就是 Windows 上的特权容器，GA 在 1.26。它把「节点级运维操作」纳入 Kubernetes 原生 API，替代 SSH/WinRM + PowerShell 脚本。
- **实现**：基于 Windows Job Objects，而不是 server silo。没有进程与文件系统隔离，共享宿主网络命名空间，按指定用户/组身份运行；因此 init 进程退出时会连带清理整个 job 的进程并卸载存储。
- **与 Linux 特权容器的区别**：场景相似，配置完全不同。HostProcess 用 Windows 专属的 `PodSecurityContext` 字段，`privileged` 那套写法不适用，跨平台清单必须分开写。
- **适用边界**：只做「必须触碰宿主机」的事——CNI、kube-proxy、csi-proxy、node-exporter、ETW 采集、调试容器。普通应用应该继续用 Windows Server 容器，别为了省事放弃隔离。
- **两个硬约束**：同一 Pod 内不能混用两类容器；节点需要 containerd v1.7+。基础镜像只有几 KB 且不挑 Windows Server 版本，这降低了构建侧的门槛。
- **安全提醒**：它本质上等于「以宿主机权限跑容器」，配合 Pod Security Standards 与 Pod Security Admission 使用，别在不受信任的租户集群里随意放开。

一句话概括：HostProcess 容器把 Windows 节点上那些「只能登机器干」的活儿变成了声明式工作负载，代价是你必须自己承担它放弃的那层隔离。
