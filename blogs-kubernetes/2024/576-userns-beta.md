# Kubernetes 1.30：Pod 用户命名空间支持进入 Beta

> 原文标题：Kubernetes 1.30: Beta Support For Pods With User Namespaces
> 原文链接：https://kubernetes.io/blog/2024/04/22/userns-beta/
> 发布日期：2024-04-22
> 原文作者：Rodrigo Campos Catelin (Microsoft), Giuseppe Scrivano (Red Hat), Sascha Grunert (Red Hat)

---

## 核心要点

- Pod 的 user namespace（用户命名空间）支持在 **Kubernetes 1.30 进入 Beta**：v1.25 只支持无状态 Pod，v1.28 解除该限制，v1.30 转 Beta。
- 核心价值是**降低容器逃逸的影响面**：容器内可以是 root，但对宿主机只有非特权用户的权限，且不同容器的 UID/GID 在宿主机上互不重叠。
- 1.30 新增两项能力：kubelet 可使用**自定义 UID/GID 映射范围**；运行时若不支持 user namespace，创建 Pod 会**明确报错**而不是静默降级。
- 节点要求：**Linux 6.3 或更高**（依赖 idmap mounts，其 tmpfs 支持在 6.3 合入）。
- 运行时要求：CRI-O 1.30 + crun 1.9 及以上；containerd 侧目标是 **2.0**；用 runc 的 CRI-O / containerd 均**尚不支持**。
- containerd 1.7 的实验性支持只适配 K8s 1.25/1.26 的旧设计，且启动时要改容器镜像内每个文件的所有者，有存储开销与启动延迟。

## 导读

这篇文章讲的是 Linux user namespace 在 Kubernetes 里的落地进度：它如何把容器内的 UID/GID 与宿主机隔离开，从而在容器逃逸时把攻击者的权限压到「非特权用户」级别。作者用 CVE-2024-21626（评分 8.6）做演示——同一个逃逸手法，不开 user namespace 就能读写节点上任意路径和其他 Pod 的文件，开了之后影响被大幅削减。文章随后给出 v1.30 的具体变化、内核与运行时的版本门槛，以及 containerd 1.7 那条「能用但别上生产」的路径。

---

Linux 提供了多种命名空间来隔离进程。例如，一个典型的 Kubernetes Pod 运行在 network namespace 中以隔离网络标识，运行在 PID namespace 中以隔离进程。

有一个被落下很久的 Linux 命名空间：[user namespace](https://man7.org/linux/man-pages/man7/user_namespaces.7.html)。这个命名空间让我们可以把容器内使用的用户与组标识符（UID 与 GID）与宿主机上的隔离开。

这是一个强大的抽象，它让我们能以「root」身份运行容器：我们在容器内是 root，可以在 Pod 内做 root 能做的任何事，但我们与宿主机的交互被限制在非特权用户所能做的范围内。这对限制容器逃逸的影响非常有用。

容器逃逸指的是容器内的进程利用容器运行时或内核中某个未修补的漏洞逃到宿主机上，从而能够访问或修改宿主机上或其他容器中的文件。如果我们以 user namespace 运行 Pod，容器对宿主机其余部分的权限会被削减，它能访问的容器外文件也会受到限制。

在 Kubernetes v1.25 中，我们只针对无状态 Pod 引入了 user namespace 支持。Kubernetes 1.28 解除了这一限制，而现在，到 Kubernetes 1.30，我们把它推进到 Beta！

## 什么是 user namespace？

注意：Linux 的 user namespace 与 [Kubernetes namespace](https://kubernetes.io/docs/concepts/overview/working-with-objects/namespaces/) 是不同的概念。前者是 Linux 内核特性，后者是 Kubernetes 特性。

user namespace 是一项 Linux 特性，它把容器的 UID 与 GID 与宿主机上的隔离开。容器内的标识符可以映射到宿主机上的标识符，映射方式保证不同容器所使用的宿主机 UID/GID 永不重叠。更进一步，这些标识符可以映射到宿主机上非特权的、互不重叠的 UID 与 GID。这带来两个关键好处：

- *阻止横向移动*：由于不同容器的 UID 与 GID 映射到宿主机上不同的 UID 与 GID，即便容器突破了容器边界，容器之间互相攻击也更困难。举例来说，假设容器 A 在宿主机上使用的 UID 与 GID 与容器 B 不同，那么 A 对 B 的文件和进程能做的操作是受限的：只能做文件对「其他人」所允许的读写，因为它永远不会拥有属主或组权限（不同容器在宿主机上的 UID/GID 保证不同）。
- *增强宿主机隔离*：由于 UID 与 GID 被映射为宿主机上的非特权用户，如果容器突破了容器边界，即使它在容器内以 root 运行，它在宿主机上也没有任何特权。这极大地保护了它能读写哪些宿主机文件、能向哪些进程发信号等等。此外，授予的 capability 仅在 user namespace 内有效，在宿主机上无效，从而限制了容器逃逸可能造成的影响。

#### User namespace 的 ID 分配

不使用 user namespace 时，一个以 root 运行的容器在发生容器逃逸的情况下拥有节点上的 root 权限。如果该容器被授予了某些 capability，这些 capability 在宿主机上同样有效。使用 user namespace 时，这些都不成立（当然，漏洞除外 🙂）。

下图对比两种情形下「容器内 root」在宿主机上实际拥有的权限：

![不开 user namespace 时容器内 root 直接对应宿主机 root，逃逸即拿到节点权限，且 capability 在宿主机上依然有效；开启后容器 UID/GID 被映射到宿主机非特权且互不重叠的范围，逃逸只能拿到普通用户的权限。](/images/posts/kubernetes/576-userns-beta/01-userns-mapping.svg)

## 1.30 中的变化

在 Kubernetes 1.30 中，除了把 user namespace 推进到 Beta，参与该特性的贡献者还：

- 引入了让 kubelet 为 UID/GID 映射使用自定义范围的方式
- 增加了让 Kubernetes 强制校验运行时是否支持 user namespace 所需全部特性的方式。如果运行时不支持，Kubernetes 在尝试创建带 user namespace 的 Pod 时会给出明确错误。在 1.30 之前，如果容器运行时不支持 user namespace，Pod 仍会在没有 user namespace 的情况下被创建出来。
- 补充了更多测试，包括 [cri-tools](https://github.com/kubernetes-sigs/cri-tools/pull/1354) 仓库中的测试。

关于如何为映射配置自定义范围，可以查看 user namespace 的[文档](https://kubernetes.io/docs/concepts/workloads/pods/user-namespaces/#set-up-a-node-to-support-user-namespaces)。

> 💡 **译注**：「静默降级」在这里是最危险的行为。1.30 之前，即使运行时不支持，Pod 照样会被创建——只是没带上 user namespace，而调用方从 Pod 状态里看不出区别，等于安全边界悄悄消失了。改成明确报错，意义在于让「我以为有隔离」和「实际有隔离」不再可能分叉。

## 演示

几个月前，[CVE-2024-21626](https://github.com/opencontainers/runc/security/advisories/GHSA-xr7r-f8xq-vfvv) 被披露。该**漏洞评分 8.6（HIGH）**。它允许攻击者逃逸容器，并**读写节点上任意路径以及同节点上的其他 Pod**。

Rodrigo 做了一个演示，利用 [CVE 2024-21626](https://github.com/opencontainers/runc/security/advisories/GHSA-xr7r-f8xq-vfvv)，展示该利用手法在没有 user namespace 时可用，而**在使用 user namespace 时被缓解**。

请注意，启用 user namespace 后，攻击者仍然可以在宿主机文件系统上做「其他人」权限位所允许的操作。因此该 CVE 并未被完全阻止，但影响被大幅削减。

## 节点系统要求

使用该特性对 Linux 内核版本和容器运行时都有要求。

在 Linux 上，你需要 Linux 6.3 或更高版本。这是因为该特性依赖一个名为 idmap mounts 的内核特性，而「在 tmpfs 上使用 idmap mounts」的支持是在 Linux 6.3 合入的。

假设你使用 [CRI-O](https://cri-o.io/) 搭配 crun；一如往常，你可以期待 CRI-O 1.30 支持 Kubernetes 1.30。请注意你还需要 [crun](https://github.com/containers/crun) 1.9 或更高版本。如果你使用 CRI-O 搭配 [runc](https://github.com/opencontainers/runc/)，这仍然不受支持。

containerd 的支持目前目标是 [containerd](https://containerd.io/) 2.0，crun 版本要求相同。如果你使用 containerd 搭配 runc，这仍然不受支持。

请注意，containerd 1.7 针对 user namespace 增加了*实验性*支持，对应 Kubernetes 1.25 与 1.26 中的实现。我们在 Kubernetes 1.27 中做了重新设计，这需要容器运行时配合改动。那些改动不在 containerd 1.7 中，因此它只能配合 Kubernetes 1.25 与 1.26 的 user namespace 支持使用。

containerd 1.7 的另一个限制是：它在 Pod 启动期间需要修改容器镜像内每个文件和目录的所有者。这带来存储开销，并可能显著影响容器启动延迟。containerd 2.0 很可能会包含一个能消除这些额外启动延迟与存储开销的实现。如果你计划在生产中使用 containerd 1.7 配合 user namespace，请把这一点考虑进去。

这些 containerd 1.7 的限制都不适用于 CRI-O。

## 如何参与？

你可以通过多种方式联系 SIG Node：

- Slack：[#sig-node](https://kubernetes.slack.com/messages/sig-node)
- [邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)
- [开放的社区 Issue/PR](https://github.com/kubernetes/community/labels/sig%2Fnode)

你也可以直接联系我们：

- GitHub：@rata @giuseppe @saschagrunert
- Slack：@rata @giuseppe @sascha

---

## 总结

- **能力边界**：user namespace 让容器内 root 在宿主机上退化为非特权用户，capability 只在 namespace 内有效；它削减的是逃逸的「后果」，不是逃逸本身。
- **版本门槛是三层的**：内核 ≥ 6.3、CRI 运行时（CRI-O 1.30 或 containerd 2.0）、OCI 运行时（crun ≥ 1.9），缺一层就跑不起来。
- **runc 不在支持范围内**：无论 CRI-O 还是 containerd，底层用 runc 都还不支持，必须换 crun。
- **containerd 1.7 是陷阱**：它对应的是 1.25/1.26 的旧设计，与 1.27 之后的重设计不兼容；且启动时递归改文件所有者，存储与延迟都有代价。
- **升级到 1.30 要注意行为变化**：运行时缺少支持时，创建带 user namespace 的 Pod 会直接失败，而不是静默创建一个没有隔离的 Pod。
- **自定义范围**：1.30 允许 kubelet 指定 UID/GID 映射范围，便于与节点上已有的 ID 分配策略对齐。
