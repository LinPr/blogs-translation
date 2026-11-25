# Kubernetes 1.25：以 Alpha 支持运行使用用户命名空间的 Pod

> 原文标题：Kubernetes 1.25: alpha support for running Pods with user namespaces
> 原文链接：https://kubernetes.io/blog/2022/10/03/userns-alpha/
> 发布日期：2022-10-03
> 原文作者：Rodrigo Campos (Microsoft), Giuseppe Scrivano (Red Hat)

---

## 核心要点

- Kubernetes v1.25 以 Alpha 形式引入用户命名空间（user namespace）支持，默认关闭，需要在 Pod spec 里显式写 `hostUsers: false` 才生效。
- 启用后每个 Pod 只能使用节点 UID/GID 空间里的一小段映射区间，Pod 内看起来是 root 的进程，在节点上只是一个普通的非特权 ID。
- Linux 上单个进程最多可用的 UID/GID 数量是 4294967296（2^32），用户命名空间把这段空间切成互不重叠的映射窗口。
- 在新 user namespace 里获得的 capability 不会作用于节点的初始命名空间，所以「以 root 运行」的风险被关在 Pod 内部。
- 三个前置条件：开启特性门控 `UserNamespacesStatelessPodsSupport`、运行时支持（CRI-O v1.25 已有，containerd 计划在 1.7 提供）、以及 `cri-dockerd` 目前明确不支持。

## 导读

一直以来，容器里 uid 0 就等于节点上的 uid 0，只要容器逃逸一步，拿到的就是节点上的真 root——这是 Kubernetes 多租户场景里最难绕开的一层风险。用户命名空间把这张「身份表」拆成两份：Pod 里看到的是自己的 ID 空间，节点上看到的是另一套非特权 ID。这篇文章讲清楚映射是怎么做的、为什么 capability 不会溢出到节点、以及 v1.25 里怎样把它打开（包括必须同时满足的运行时条件）。

---

Kubernetes v1.25 引入了对用户命名空间的支持。

这是 Kubernetes 上运行安全负载的一次重要改进。每个 Pod 只能访问系统中可用 UID 和 GID 的一个受限子集，从而多了一层安全隔离，保护它不受同一系统上其他 Pod 的影响。

## 它是如何工作的？

Linux 上运行的进程最多可以使用 4294967296 个不同的 UID 和 GID。

用户命名空间（user namespace）是 Linux 的一项特性，它允许把容器内的一组用户映射到主机上的另一组用户，从而限制进程实际能使用的 ID 范围。此外，在新的用户命名空间中授予的 capability，不会在主机初始命名空间中生效。

## 为什么它很重要？

用户命名空间重要的原因主要有两个：

- 提升安全性：它们限制了 Pod 可以使用的 ID，因此每个 Pod 都能在独立的环境中、用自己的唯一 ID 运行。
- 让以 root 身份运行的工作负载更安全。

在用户命名空间里，我们可以把 Pod 内的 root 用户映射到容器外的非零 ID：容器认为自己是以 root 运行，而从主机视角看它只是一个普通的非特权 ID。

进程可以保留那些通常只授予特权 Pod 的 capability，而且是以安全的方式保留——因为在新用户命名空间中授予的 capability 不会作用于主机初始命名空间。

{{< figure src="/images/posts/kubernetes/463-userns-alpha/01-uid-mapping.svg"
    caption="用户命名空间切断的是「身份重叠」：同一进程在 Pod 内仍是 uid 0 与特权身份，在节点侧则只是一个非特权 ID，capability 也被限制在 Pod 自己的 namespace 内。" >}}

> 💡 **译注**：关键在「权限判定发生在哪个命名空间」。Linux 检查权限时看的是进程所在 user namespace 里的 capability 集合，而内核对象（节点上的某个文件、某块网卡）归属于创建它的那个 namespace。于是 Pod 里的 uid 0 即便握着 `CAP_NET_ADMIN`，也只能动自己 namespace 内的资源，碰不到节点初始命名空间里的东西。这就是「看着像 root、实际不是」的机制基础，也是它比单纯 drop capabilities 更强的地方：能力仍在，但作用域被缩小了。

## 如何启用用户命名空间？

目前用户命名空间支持是需要主动开启的（opt-in），你必须在 Pod spec 中把 `hostUsers` 设为 `false`：

```yaml
apiVersion: v1
kind: Pod
spec:
  hostUsers: false
  containers:
  - name: nginx
    image: docker.io/nginx
```

该特性位于特性门控之后，所以在使用这项新功能前，请确认已启用 `UserNamespacesStatelessPodsSupport` 门控。

> 💡 **译注**：门控名字里的 `StatelessPods` 标出了初版的范围——只有无状态 Pod 能享受这层隔离。带卷、需要宿主机路径、或者依赖 `hostNetwork` 的负载，其 ID 映射会牵涉到文件属主与设备访问，无法只靠一次映射搞定，所以没有放进第一个 Alpha。

运行时也必须支持用户命名空间：

- containerd：支持计划在 1.7 版本提供。详见 containerd issue [#7063](https://github.com/containerd/containerd/issues/7063)。
- CRI-O：v1.25 已支持用户命名空间。

`cri-dockerd` 对此的支持[尚未列入计划](https://github.com/Mirantis/cri-dockerd/issues/74)。

## 如何参与？

你可以通过以下几种方式联系 SIG Node：

- Slack：[#sig-node](https://kubernetes.slack.com/messages/sig-node)
- [邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)
- [开放的社区 Issue/PR](https://github.com/kubernetes/community/labels/sig%2Fnode)

也可以直接联系我们：

- GitHub / Slack：@rata @giuseppe

---

## 总结

- **它解决什么**：容器内 uid 0 与节点 uid 0 重叠的问题。用户命名空间把 Pod 的 ID 空间另起一套，逃逸出去拿到的也只是非特权 ID。
- **机制要点**：映射区间必须是节点 ID 空间里未被占用的窗口；capability 的效力被限定在新 namespace 内，不溢出到初始 namespace。
- **怎么开**：Pod spec 写 `hostUsers: false`，同时 kubelet 侧开启特性门控 `UserNamespacesStatelessPodsSupport`。
- **前置条件别忽略**：只改 Pod spec 不生效——运行时得支持。CRI-O v1.25 可用，containerd 要到 1.7，`cri-dockerd` 没有计划。
- **边界**：v1.25 的 Alpha 只覆盖无状态 Pod；映射关系在 Pod 启动时确定，之后 Pod 内看到的就是自己那套 ID。
