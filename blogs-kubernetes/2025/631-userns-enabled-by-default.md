# Kubernetes v1.33：user namespace 默认启用！

> 原文标题：Kubernetes v1.33: User Namespaces enabled by default!
> 原文链接：https://kubernetes.io/blog/2025/04/25/userns-enabled-by-default/
> 发布日期：2025-04-25
> 原文作者：Rodrigo Campos Catelin（Microsoft）、Giuseppe Scrivano（Red Hat）、Sascha Grunert（Red Hat）

---

## 核心要点

- Kubernetes v1.33 起，对 user namespace 的支持**默认启用**，不再需要打开任何 feature gate；只要节点侧技术栈满足要求，Pod 即可通过 `spec.hostUsers: false` 选择启用。
- user namespace 把容器内的 UID/GID 映射到节点上互不重叠的**非特权** UID/GID，带来三个收益：阻止横向移动、提升宿主隔离、以安全方式解锁嵌套容器等新用例。
- 容器逃逸后即使容器内是 root，在节点上也只是一个普通用户；授予的 capability 只在 user namespace 内有效，节点上无效。
- 文件系统需要支持 **idmap mount**：`pod.spec.volumes` 里用到的所有文件系统都要支持，`tmpfs` 直到 Linux 6.3 才支持，因此 secret/configmap/projected/downwardAPI 卷以及默认挂载的 service account token 会把内核下限拉到 6.3。
- 运行时侧：CRI-O 开箱可用；containerd 需要 **2.0 或更高**才能在 Kubernetes 中使用 user namespace；其余运行时（含 cri-dockerd）暂不支持。
- 不支持「应用需要节点特权」的场景（例如加载内核模块），那类应用不能使用 user namespace。

## 导读

v1.33 之前，user namespace 一直是一个需要显式打开 feature gate 的 Alpha/Beta 特性；从 v1.33 起它默认启用，`hostUsers: false` 成了唯一需要写的字段。这篇文章是 SIG Node 作者们对社区高频提问的集中回答：从「什么是 user namespace」讲到「内核要多新」「哪些文件系统要支持 idmap mount」「哪些运行时能用」，最后回到「为什么这件事值得做」。它更像一份决策清单——读完你能判断自己集群能不能开、开了会遇到什么坑，以及哪些工作负载注定用不了。

---

在 Kubernetes v1.33 中，对 user namespace 的支持已默认启用。这意味着：当整套技术栈满足前提要求时，Pod 可以选择启用 user namespace。使用这个特性不再需要打开任何 Kubernetes feature flag！

本文回答一些关于 user namespace 的常见问题。不过在深入之前，先回顾一下 user namespace 是什么、以及它为什么重要。

## 什么是 user namespace？

注意：Linux 的 user namespace 与 [Kubernetes namespace](https://kubernetes.io/docs/concepts/overview/working-with-objects/namespaces/) 是两个不同的概念。前者是 Linux 内核特性，后者是 Kubernetes 的特性。

Linux 提供多种 namespace 来隔离进程。例如，一个典型的 Kubernetes Pod 运行在 network namespace 中以隔离网络标识，运行在 PID namespace 中以隔离进程。

有一个过去被落下的 Linux namespace，就是 [user namespace](https://man7.org/linux/man-pages/man7/user_namespaces.7.html)。它把容器的 UID 与 GID 和宿主机上的隔离开。容器内的标识符可以以某种方式映射到宿主机上的标识符，使得宿主机与容器永远不会落在相互重叠的 UID/GID 上。更进一步，这些标识符可以映射到宿主机上非特权的、互不重叠的 UID 和 GID。这带来三个关键收益：

- **阻止横向移动**：由于不同容器的 UID/GID 映射到宿主机上不同的 UID/GID，容器之间互相攻击的难度大大增加，即使它们突破了容器边界也一样。举例来说，假设容器 A 在宿主机上运行的 UID/GID 与容器 B 不同，那么它对容器 B 的文件和进程能做的操作是受限的：只能做「其他用户」被允许的读/写，因为它永远不会拥有文件属主或属组的权限（宿主机上的 UID/GID 对不同容器保证不同）。
- **增强宿主隔离**：由于 UID/GID 被映射到宿主机上的非特权用户，如果容器突破了容器边界，即便它在容器内以 root 运行，在宿主机上也没有任何特权。这极大地限制了它能读写哪些宿主机文件、能给哪些进程发信号等等。此外，授予的 capability 只在 user namespace 内有效、在宿主机上无效，进一步限制了容器逃逸可能造成的影响。
- **解锁新用例**：user namespace 允许容器在自己的 user namespace 内获得某些 capability，而不影响宿主机。这打开了新的可能性，例如运行需要特权操作的应用，却不必在宿主机上授予完整 root 权限。这对运行嵌套容器尤其有用。

> 💡 **译注**：为什么这件事比「加 seccomp / AppArmor / 屏蔽 `/proc` 文件」更值得做？因为后者是打地鼠：攻击面是开放的，你只能一条条列举并关闭已知的危险路径，漏掉一条就前功尽弃。user namespace 换的是权限模型本身——容器内那个 UID 0 在节点上根本不存在对应的高权限实体，实体能力被清零，于是「容器内是 root」不再等于「节点上是 root」。收益不是「少了一个漏洞」，而是「整类提权漏洞的后果被降级」。

下图对比同一个容器在有无 user namespace 时的权限差异：

![左侧：容器内 UID 0 直接对应节点上的 root，逃逸即提权。右侧：容器内 UID 0 映射到节点上一段普通 UID，逃逸后只有普通用户权限，且 capability 不跨命名空间生效。](/images/posts/kubernetes/631-userns-enabled-by-default/01-userns-contrast.svg)

#### user namespace ID 的分配

如果一个以 root 用户运行、且没有使用 user namespace 的 Pod 成功逃逸，它在节点上就拥有 root 特权。如果容器被授予了某些 capability，这些 capability 在宿主机上同样有效。使用 user namespace 时，以上都不成立（当然，前提是不考虑 bug 🙂）。

## 演示

Rodrigo 制作了一些演示，用来展示在启用 user namespace 时某些 CVE 是如何被缓解的。我们之前在[这里](https://kubernetes.io/blog/2023/09/13/userns-alpha/)和[这里](https://kubernetes.io/blog/2024/04/22/userns-beta/)展示过，如果你没看过可以看看：

使用 user namespace 缓解 CVE 2024-21626 的演示（原文在此内嵌视频，译文从略）。

使用 user namespace 缓解 CVE 2022-0492 的演示（原文在此内嵌视频，译文从略）。

## 关于 Kubernetes 中 user namespace，你想知道的一切

下面我们尝试回答一些关于 Kubernetes 中 user namespace 支持的常见提问。

**1. 使用它有什么要求？**

要求记录在[这里](https://kubernetes.io/docs/concepts/workloads/pods/user-namespaces/#before-you-begin)。不过我们会在后面的问题里再展开一些细节。

注意这是仅限 Linux 的特性。

**2. 如何配置一个 Pod 来选择启用？**

完整的分步指南在[这里](https://kubernetes.io/docs/tasks/configure-pod-container/user-namespaces/)。简短版是：在 Pod spec 中设置 `hostUsers: false` 字段。例如这样：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: userns
spec:
  hostUsers: false
  containers:
  - name: shell
    command: ["sleep", "infinity"]
    image: debian
```

是的，就这么简单。应用可以照常运行，不需要任何其他改动（除非你的应用需要那些特权）。

user namespace 允许你在容器内以 root 运行，但在宿主机上没有特权。然而，如果你的应用需要宿主机上的特权，例如需要加载内核模块的应用，那就不能使用 user namespace。

**3. 什么是 idmap mount，为什么所用的文件系统需要支持它？**

idmap mount 是一个 Linux 内核特性：在访问某个挂载点时使用一份 UID/GID 映射表。与 user namespace 结合使用时，它极大简化了对卷的支持，因为你可以完全不用关心 user namespace 用的是哪些宿主机 UID/GID。

具体来说，得益于 idmap mount，我们可以：

- 让每个 Pod 在宿主机上使用不同的 UID/GID 运行。这是前面提到的阻止横向移动的关键。
- 与不使用 user namespace 的 Pod 共享卷。
- 在启用/禁用 user namespace 时，无需对 Pod 的卷做 `chown`。

内核中 idmap mount 的支持是**按文件系统**提供的，不同内核版本陆续为不同文件系统加上了支持。

要查某个文件系统是在哪个内核版本获得支持的，可以看 `mount_setattr` 的 man page，或它的在线版本[这里](https://man7.org/linux/man-pages/man2/mount_setattr.2.html#NOTES)。

大多数主流文件系统都支持，唯一显眼的缺口是 NFS——目前尚不支持。

下图说明卷为什么需要文件系统层的配合：

![idmap mount 在挂载时套用 UID/GID 映射表：卷里文件的属主在节点上是某个普通 UID，进入容器视图后变成容器内期望的 UID，因此不必对卷做 chown。](/images/posts/kubernetes/631-userns-enabled-by-default/02-idmap-mount.svg)

**4. 能否明确说明，究竟是哪些文件系统需要支持 idmap mount？**

需要支持 idmap mount 的文件系统，是 Pod 在 `pod.spec.volumes` 字段中使用的所有文件系统。

也就是说：对 PV/PVC 卷，PV 中使用的文件系统需要支持 idmap mount；对 hostPath 卷，hostPath 所在文件系统需要支持 idmap mount。

那么 secret/configmap/projected/downwardAPI 卷呢？对这类卷，kubelet 会创建一个 `tmpfs` 文件系统。所以你需要 6.3 内核才能使用这些卷（注意：如果把它们用作环境变量则没问题）。

那 emptyDir 卷呢？这类卷默认由 kubelet 创建在 `/var/lib/kubelet/pods/` 下，你也可以为它指定自定义目录。需要支持 idmap mount 的是该目录所在文件系统。

kubelet 还会为容器创建一些额外文件，例如 `/etc/hostname`、`/etc/resolv.conf`、`/dev/termination-log`、`/etc/hosts` 等。这些文件默认也创建在 `/var/lib/kubelet/pods/` 下，所以该目录所在文件系统支持 idmap mount 很重要。

另外，有些容器运行时可能把这些临时卷中的一部分放进 `tmpfs` 文件系统，这种情况下你就需要 `tmpfs` 支持 idmap mount。

**5. 我可以使用比 6.3 更老的内核吗？**

可以，但你必须确保没有使用 `tmpfs` 文件系统。如果你避开了它，用 5.19 很容易（前提是你用到的其他文件系统在该内核上都支持 idmap mount）。

不过，避开 `tmpfs` 可能很棘手，原因正是上面描述的那些。除了要避开那些卷类型，你还得避免挂载 service account token。每个 Pod 默认都会挂载它，而它使用 projected 卷——如前所述，projected 卷使用 `tmpfs` 文件系统。

你甚至可以比 5.19 更低，一路低到 5.12。但是容器的 rootfs 大概率使用 overlayfs 文件系统，而 overlayfs 的支持是在 5.19 加入的。我们不建议使用比 5.19 更老的内核，因为无法对 rootfs 使用 idmap mount 是个很大的限制。如果你确实必须这么做，可以看看 Rodrigo 几年前写的[这篇博客](https://kinvolk.io/blog/2023/11/tips-and-tricks-for-user-namespaces-with-kubernetes-and-containerd)，讲的是在 rootfs 无法支持 idmap mount 时使用 user namespace 的一些技巧。

**6. 如果我的技术栈支持 user namespace，我还需要配置别的东西吗？**

不需要。如果你的技术栈支持它、并且你使用 Kubernetes v1.33，那么没有什么是你*必须*配置的。你应当能直接按这个任务操作：[Use a user namespace with a pod](https://kubernetes.io/docs/tasks/configure-pod-container/user-namespaces/)。

不过，如果你有特定需求，可以配置若干选项。更多信息见[这里](https://kubernetes.io/docs/concepts/workloads/pods/user-namespaces/#set-up-a-node-to-support-user-namespaces)。你也可以启用一个[放宽 PSS 规则的 feature gate](https://kubernetes.io/docs/concepts/workloads/pods/user-namespaces/#integration-with-pod-security-admission-checks)。

**7. 演示是不错，但它还缓解了更多 CVE 吗？**

是的，而且相当多！除了演示里的那些，KEP 里还有[更多 CVE 可以查看](https://github.com/kubernetes/enhancements/blob/b8013bfbceb16843686aebbb2ccffce81a6e772d/keps/sig-node/127-user-namespaces/README.md#motivation)。那份列表并不详尽，实际还有更多。

**8. 你能总结一下 user namespace 为什么重要吗？**

想一想：把某个进程——甚至是不可信的进程——以 root 身份运行，你觉得这安全吗？那如果加上 seccomp 和 apparmor、屏蔽 `/proc` 下的一些文件（免得它把节点搞崩）以及一些其他调整来限制它呢？

与其去打地鼠、穷举 root 可能逃逸的所有路径，为什么不干脆一开始就不给它特权？

这正是 user namespace 做的事，外加一些额外的好处：

- **在宿主机上以非特权用户运行，而无需改动你的应用**。Greg 和 Vinayak 做过一个很好的演讲，讲在没有 user namespace 的情况下尝试以非特权方式运行会遇到的痛苦。痛苦的部分[从这一分钟开始](https://youtu.be/uouH9fsWVIE?feature=shared&t=351)。
- **所有 Pod 都以不同的 UID/GID 运行，显著改善了横向移动问题**。这一点由 user namespace 保证（kubelet 为你挑选）。在同一个演讲中，Greg 和 Vinayak 展示了在没有 user namespace 的情况下要做到同样效果，他们不得不堆出一套相当复杂的自定义方案。这部分[从这一分钟开始](https://youtu.be/uouH9fsWVIE?feature=shared&t=793)。
- **授予的 capability 只在 user namespace 内授予**。这意味着如果 Pod 突破了容器边界，这些 capability 在宿主机上无效。没有 user namespace，我们做不到这一点。
- **它以*安全*的方式解锁新用例**。你可以在**安全的前提下**运行 docker in docker、非特权容器构建、Kubernetes in Kubernetes 等等。此前的大多数方案都需要特权容器，或者让节点处于很高的被攻陷风险中。

**9. 有容器运行时关于 user namespace 的文档吗？**

有，我们有 [containerd 文档](https://github.com/containerd/containerd/tree/b22a302a75d9a7d7955780e54cc5b32de6c8525d/docs/user-namespaces)。其中说明了 containerd 1.7 的各种限制，以及如何在不使用 Kubernetes Pod 的情况下（用 `ctr`）在 containerd 中使用 user namespace。注意：如果你使用 containerd，需要 containerd 2.0 或更高版本，才能在 Kubernetes 中使用 user namespace。

CRI-O 没有专门针对 user namespace 的文档，它开箱即用。

**10. 其他容器运行时呢？**

据我们所知，没有其他容器运行时支持 Kubernetes 的 user namespace。遗憾的是，[cri-dockerd](https://github.com/Mirantis/cri-dockerd/issues/74) 也在其中。

**11. 我想了解更多，有什么推荐？**

Rodrigo 在 KubeCon 2022 做过一个 user namespace 的介绍：

- [Run As "Root", Not Root: User Namespaces In K8s - Marga Manterola, Isovalent & Rodrigo Campos Catelin](https://sched.co/182K0)

另外，前面提到的 KubeCon 2023 演讲可以作为使用 user namespace 的动机参考：

- [Least Privilege Containers: Keeping a Bad Day from Getting Worse - Greg Castle & Vinayak Goyal](https://sched.co/1HyX4)

请留意这些演讲已是几年前的内容，此后有些东西已经改变。以 Kubernetes 文档为准。

如果你想了解 user namespace 的底层细节，可以看 `man 7 user_namespaces` 和 `man 1 unshare`。你可以很容易地创建 namespace 并实验它们的行为。注意 `unshare` 工具非常灵活，也因此提供了构造出不完整配置的选项。

如果你想更深入了解 idmap mount，可以看[它对应的 Linux 内核文档](https://docs.kernel.org/filesystems/idmappings.html)。

## 结论

以 root 运行 Pod 并不理想，而用容器以非 root 运行也很难，因为可能需要对应用做大量改动。user namespace 是一个独特的特性，让你两头的好处都能拿到：以非 root 运行，且不改动应用。

本文覆盖了：什么是 user namespace、它为什么重要、一些被 user namespace 缓解的真实 CVE 案例，以及一些常见问题。希望这篇文章帮你消除了最后的疑虑，你现在会去试试 user namespace（如果你还没试过的话！）。

## 如何参与

你可以通过多种渠道接触 SIG Node：

- Slack：[#sig-node](https://kubernetes.slack.com/messages/sig-node)
- [邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)
- [Open Community Issues/PRs](https://github.com/kubernetes/community/labels/sig%2Fnode)

你也可以直接联系我们：

- GitHub：@rata @giuseppe @saschagrunert
- Slack：@rata @giuseppe @sascha

---

## 总结

- **一句话结论**：v1.33 把 user namespace 从「需要开 gate 的 Beta」变成「默认可用的选择项」，Pod 侧只需一个 `hostUsers: false`。
- **先看内核，再看运行时**：内核 6.3 是「无坑」的实用下限（因为 `tmpfs` 在 6.3 才支持 idmap mount），而默认挂载的 service account token 就是一个 projected 卷，很难绕开；运行时侧只认 containerd 2.0+ 与 CRI-O。
- **文件系统清单要一次列全**：PV/PVC、hostPath、emptyDir、以及 kubelet 写 `/etc/hostname` 之类文件的目录，全都算数；NFS 目前是硬缺口，用 NFS 卷的工作负载开不了。
- **它不是万能的**：需要节点特权（加载内核模块等）的应用无法使用；它防的是「容器内 root 溢出到节点 root」，不是所有逃逸。
- **迁移成本极低但别只看应用**：应用通常无需改动，真正需要改动的是节点内核、运行时版本与卷类型组合——这些必须在节点池层面统一，而不是逐个 Deployment 试。

一句话概括：user namespace 把「以 root 跑」从风险决策降级为实现细节，代价是把你的内核与运行时版本钉在一个较新的基线上。
