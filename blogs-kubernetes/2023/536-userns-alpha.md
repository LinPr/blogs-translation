# User Namespace：现在支持运行有状态 Pod（Alpha）

> 原文标题：User Namespaces: Now Supports Running Stateful Pods in Alpha!
> 原文链接：https://kubernetes.io/blog/2023/09/13/userns-alpha/
> 发布日期：2023-09-13
> 原文作者：Rodrigo Campos Catelin (Microsoft), Giuseppe Scrivano (Red Hat), Sascha Grunert (Red Hat)

---

## 核心要点

- Kubernetes v1.25 只为无状态 Pod 引入 user namespace 支持，v1.28 在 v1.27 的设计调整之后取消了这一限制，有状态 Pod 也可以用了。
- 启用方式只是 Pod spec 里的一个 bool，**大多数**应用无需改动；换来的是容器隔离性的大幅提升，可以缓解被评为 HIGH 和 CRITICAL 的 CVE。
- 核心机制是把容器内的 UID/GID 映射到宿主机上**互不重叠的非特权** UID/GID，因此即便逃逸，容器内 root 在节点上也没有任何特权。
- 节点侧要求 Linux 6.3+（依赖 idmap mounts 对 tmpfs 的支持）；CRI-O 1.28.1 + crun 1.9 已支持，CRI-O + runc 尚不支持，containerd 目标版本是 2.0。
- 特性门从 `UserNamespacesStatelessPodsSupport` 更名为 `UserNamespacesSupport`，名称变化反映的是「不再限无状态」。
- 文中演示了 CVE-2022-0492：没有 user namespace 时可从无特权容器读写宿主机任意路径并以 root 起进程，启用后该利用链失效。

## 导读

user namespace 在 Kubernetes 里躺了很久——v1.25 只敢给无状态 Pod 用，因为它对卷的处理还有限制。1.28 把这个限制摘掉了，代价是节点内核和容器运行时都要跟上。这篇文章的第一句话就很说明问题：这个特性「采纳起来很轻」（一个 bool），但「对现有应用几乎没有要求」，而收益是安全边界直接挪了一层。作者先讲清楚 UID 映射到底挡住了什么，再用一个真实的 HIGH 级 CVE 演示启用前后的差别，最后老实交代节点要求和 containerd 当前的坑（启动时要改镜像内所有文件的属主，既有存储开销也有启动延迟）。如果你的集群跑的是 1.28 且节点内核够新，这是一篇能直接照着做的文章。

---

Kubernetes v1.25 引入的 user namespace 支持只能用于无状态 Pod。
在 v1.27 完成若干设计调整之后，Kubernetes 1.28 取消了这一限制。

这个特性的妙处在于：

- 采纳成本极低（你只需要在 Pod spec 里设一个 bool）
- 对**大多数**应用不需要任何改动
- 通过*大幅*增强容器隔离性、缓解被评为 HIGH 和 CRITICAL 的 CVE，提升了安全性。

本文介绍 user namespace 的基础知识，并展示：

- 近期 Kubernetes v1.28 版本带来的变化
- 一个被评为 **HIGH** 的漏洞演示，该漏洞在启用 user namespace 后无法利用
- 使用这一特性对运行时的要求
- 未来版本中关于 user namespace 你可以期待什么。

## 什么是 user namespace？

user namespace 是 Linux 的一项特性，它把容器内的用户和组标识符（UID 和 GID）与宿主机上的隔离开。容器内的标识符可以按某种方式映射到宿主机上的标识符，使得不同容器所用的宿主机 UID/GID 永不重叠。更进一步，这些标识符还可以映射到宿主机上*非特权*、互不重叠的 UID 和 GID。这基本意味着两件事：

- 由于不同容器的 UID 和 GID 映射到了宿主机上不同的 UID 和 GID，即使容器突破了容器边界，它想攻击其他容器也更困难。举例来说，如果容器 A 在宿主机上以与容器 B 不同的 UID 和 GID 运行，那么它能对容器 B 的文件和进程做的操作是受限的：只能读写「其他人」权限允许的文件，因为它永远拿不到属主或属组的权限（不同容器在宿主机上的 UID/GID 保证不同）。
- 由于 UID 和 GID 映射到了宿主机上的非特权用户，即使容器突破了容器边界，哪怕它在容器内以 root 运行，在宿主机上也没有任何特权。这极大地限制了它能读写哪些宿主机文件、能向哪些进程发信号，等等。

此外，授予的 capabilities 只在 user namespace 内有效，在宿主机上无效。

不使用 user namespace 时，以 root 运行的容器一旦发生容器逃逸，就在节点上拥有 root 特权。而如果给容器授予了某些 capabilities，这些 capabilities 在宿主机上同样有效。使用 user namespace 之后，以上全都不成立（当然，不考虑 bug 的情况下 🙂）。

下图是一次具体映射的展开——注意映射的粒度是「每个容器一段区间」：

{{< figure src="/images/posts/kubernetes/536-userns-alpha/01-uid-mapping.svg"
    caption="容器 A 和容器 B 内部的 UID 0 都是 root，但在宿主机上分别是 100000 和 200000，两段区间互不重叠。所以「容器 A 的 root 能碰容器 B 的文件」这件事，在宿主机权限检查这一关就断了。" >}}

## 1.28 的变化

如前所述，从 1.28 开始，Kubernetes 支持有状态 Pod 使用 user namespace。这意味着启用 user namespace 的 Pod 可以使用任意类型的卷，不再像之前那样只限于少数几种卷类型。

启用该特性的特性门被重命名了，不再是 `UserNamespacesStatelessPodsSupport`，从 1.28 起应当使用 `UserNamespacesSupport`。这期间做了大量改动，节点宿主机上的要求也变了，因此 Kubernetes 1.28 重命名了这个特性开关以反映这一点。

## 演示

Rodrigo 做了一个演示，利用 [CVE 2022-0492](https://unit42.paloaltonetworks.com/cve-2022-0492-cgroups/) 并展示了在未启用 user namespace 时漏洞是如何被利用的。他也演示了在容器使用了该特性的 Pod 里，无法利用这个漏洞。

这个漏洞被评为 **HIGH**，允许**一个没有任何特殊权限的容器读写宿主机上的任意路径**，并且还能在宿主机上以 root 启动进程。

如今容器里的大多数应用都以 root 运行，或者以一个大致可预测的非 root 用户运行（用户 ID 65534 是个比较流行的选择）。当你运行一个容器使用 userns 的 Pod 时，Kubernetes 会以非特权用户来运行这些容器，而你的应用无需任何改动。

这意味着两个都以用户 65534 运行的容器，在宿主机上实际会映射到不同的用户；一旦发生逃逸，它们能对彼此做的事就被限制了；而如果它们以 root 运行，在宿主机上的特权也会被降到一个非特权用户的水平。

> 💡 **译注**：为什么这个特性被反复强调成「几乎零成本」？因为容器里的进程绝大多数并不真的需要 root——它们只是习惯了以 root 启动，然后做几件其实可以在非特权下完成的事（读挂载进来的配置、绑一个 >1024 的端口）。user namespace 不需要你改 Dockerfile 或应用代码，它只是把「容器内是 root」这件事实重新解释成「在宿主机上是别人」。这也解释了为什么它对 CVE 有效：多数容器逃逸利用的是「逃逸之后拥有宿主机 root」这个前提，一旦这个前提被拆掉，漏洞本身可能还在，但利用链的后半段没东西可拿了。

{{< figure src="/images/posts/kubernetes/536-userns-alpha/02-escape-privileges.svg"
    caption="同一个 HIGH 级 CVE，在两种配置下的后果不在一个量级。左列是当前多数集群的默认状态：容器内 root 就是宿主机 root，授予的 capability 也在宿主机上生效。" >}}

## 节点系统要求

使用该特性对 Linux 内核版本和容器运行时都有要求。

在 Linux 上你需要 Linux 6.3 或更高版本。这是因为该特性依赖一个名为 idmap mounts 的内核特性，而在 tmpfs 上使用 idmap mounts 的支持是在 Linux 6.3 才合入的。

如果你使用 CRI-O 配 crun，这在 [CRI-O
1.28.1](https://github.com/cri-o/cri-o/releases/tag/v1.28.1) 和 crun 1.9 或更高版本中已支持。如果你使用 CRI-O 配 runc，这仍然不被支持。

containerd 的支持目前计划在 containerd 2.0 提供；届时无论配 crun 还是 runc，很可能都不影响。

请注意，containerd 1.7 增加了对 Kubernetes 1.25 和 1.26 中实现的 user namespace 的*实验性*支持。1.27 做的设计重做不被 containerd 1.7 支持，因此在 user namespace 支持这一点上，它只能配合 Kubernetes 1.25 和 1.26 使用。

containerd 1.7 存在一个限制：它需要在 Pod 启动期间更改容器镜像内每一个文件和目录的属主。这意味着它带来存储开销，并且可能显著影响容器启动延迟。containerd 2.0 很可能包含一个能消除新增启动延迟和存储开销的实现。如果你打算在生产环境中用 containerd 1.7 配 user namespace，请把这一点考虑进去。

这些 containerd 限制都不适用于 [CRI-O 1.28](https://github.com/cri-o/cri-o/releases/tag/v1.28.1)。

## 下一步是什么？

展望 Kubernetes 1.29，计划是与 SIG Auth 合作，把 user namespace 集成进 Pod Security Standards（PSS）和 Pod Security Admission。目前的想法是：在使用 user namespace 时放宽 PSS 策略中的检查。这意味着在使用 user namespace 的情况下，`spec[.*].securityContext` 中的 `runAsUser`、`runAsNonRoot`、`allowPrivilegeEscalation` 和 `capabilities` 字段不会触发违规。这一行为很可能会通过 API Server 的特性门来控制，例如 `UserNamespacesPodSecurityStandards` 或类似名称。

## 我如何参与？

你可以通过多种方式联系 SIG Node：

- Slack：[#sig-node](https://kubernetes.slack.com/messages/sig-node)
- [邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)
- [开放的社区 Issue/PR](https://github.com/kubernetes/community/labels/sig%2Fnode)

你也可以直接联系我们：

- GitHub：@rata @giuseppe @saschagrunert
- Slack：@rata @giuseppe @sascha

---

## 总结

- **1.28 解除的限制针对「卷」，隔离机制本身没变。** 此前 userns Pod 只能用部分卷类型，现在任意卷类型都可以；UID/GID 映射、capabilities 只在 namespace 内有效这些行为与 1.25 时一致。
- **门槛在节点，不在集群。** 判断能不能用，先看节点内核是否 ≥ 6.3、运行时是否 CRI-O 1.28.1+/crun 1.9+（或等 containerd 2.0），而不是先看 Kubernetes 版本号。
- **containerd 1.7 的启动开销是真实的。** 它在 Pod 启动时递归 `chown` 镜像内的所有文件，对大镜像的启动延迟和节点磁盘占用都有可观影响，生产使用前务必压测。
- **特性门改名是信号。** `UserNamespacesStatelessPodsSupport` → `UserNamespacesSupport` 不只是删掉一个词，而是宣布「有状态工作负载也是一等公民」，升级时记得改配置里的门名。
- **下一步是让它与 PSS 和平共处。** 目前 PSS 会因为 `runAsNonRoot`、`allowPrivilegeEscalation` 等字段报违规，即便 userns 已经把这些风险消掉了；1.29 计划按 userns 是否启用放宽这些检查。
