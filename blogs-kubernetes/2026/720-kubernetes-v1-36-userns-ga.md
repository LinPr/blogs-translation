# Kubernetes v1.36：User Namespaces 终于 GA

> 原文标题：Kubernetes v1.36: User Namespaces in Kubernetes are finally GA
> 原文链接：https://kubernetes.io/blog/2026/04/23/kubernetes-v1-36-userns-ga/
> 发布日期：2026-04-23
> 原文作者：Rodrigo Campos Catelin（Amutable）、Giuseppe Scrivano（Red Hat）

---

## 核心要点

- 经过多年开发，User Namespaces 支持在 Kubernetes v1.36 达到正式可用（GA），仅支持 Linux。
- 用法仍是 Alpha 阶段的那个接口：Pod spec 里设 `hostUsers: false`，镜像与配置都不用改。
- 有了用户命名空间，容器内 UID 0 被映射到宿主机上的非特权 UID，进程逃逸后不再等于宿主机 root。
- `hostUsers: false` 时 `CAP_NET_ADMIN` 这类 capability 变成**受命名空间限制**的，只作用于容器本地资源，因此「既要特权又要隔离」第一次能同时成立。
- 真正的引擎是 *ID-mapped mounts*（Linux 5.12 引入）：卷挂载时由内核透明重映射 UID/GID，替代递归 `chown`，复杂度从 O(n) 降到 **O(1)**。
- 从首个 KEP（10 年前）到 GA，核心团队持续投入约 6 年。

## 导读

容器里的 root 和宿主机的 root 在很长一段时间里是同一个东西：内核看到的进程身份没有变，安全措施再多也只是在「用途」上加限制，没改「身份」本身。User Namespaces 改的正是身份——把容器内的 UID 0 映射到宿主机上一段无特权 UID 范围。v1.36 的 GA 意味着这条路终于可以默认用于生产，而且顺带解锁了一个此前矛盾的需求：容器既持有 `CAP_NET_ADMIN` 这类特权，又被关在用户命名空间里。本文讲清 UID 0 的原始问题、ID-mapped mounts 为何是关键的使能技术，以及怎么用一行字段打开它。

---

经过数年开发，Kubernetes 中的 User Namespaces 支持随 v1.36 发布达到正式可用（GA）。这是一个仅限 Linux 的特性。

对我们这些做底层容器运行时与 rootless 技术的人来说，这是一个等待已久的里程碑。我们终于走到了这一步：「rootless」的安全隔离可以用于 Kubernetes 工作负载了。

该特性还解锁了一个关键模式：以特权方式运行工作负载，同时仍被限制在用户命名空间之内。当设置 `hostUsers: false` 时，像 `CAP_NET_ADMIN` 这样的 capability 会变成**受命名空间限制**的，也就是说它们授予的是对容器本地资源的管理权，而不会影响宿主机。这实际上让一些此前只能靠运行完全特权容器才能实现的新场景成为可能。

## UID 0 的问题

一个在容器内以 root 运行的进程，在内核眼中也是宿主机上的 root。如果攻击者设法逃逸出容器——无论是通过内核漏洞还是配置错误的挂载——他就是宿主机上的 root。

虽然运行容器时已经部署了许多安全措施，但这些措施并不改变进程的底层身份，它仍旧拥有 root 的某些「部分」。

> 💡 **译注**：为什么这些既有的安全措施不够用？因为 Linux 的安全模块（SELinux/AppArmor/seccomp）、capability 裁剪、只读根文件系统等，都是在「这个身份能做什么」这一层做减法；而内核在做权限判定时，第一顺位仍是那个数字 UID。数字是 0，那么任何一处策略遗漏（一个新 syscall、一条未覆盖的路径、一次挂载配置失误）都会直接退化成宿主机 root。User Namespaces 之所以被视为「修根」，是因为它把 UID 这个最底层的输入改了：容器里那个 0，在宿主机内核看来是一个无特权的普通 UID（比如 100000）。逃逸之后攻击者拿到的仍然只是这个无特权身份。这也是为什么它被归为纵深防御的一层，而不是替代品——逃逸本身还得防，只是逃逸成功之后的后果被压小了。

## 引擎：ID-mapped mounts

通往 GA 的路不只是 Kubernetes API 的事，还要让内核为我们所用。在早期阶段，最大的阻碍之一是卷的所有权。如果你把容器映射到一段高位 UID 区间，kubelet 就必须对已挂载卷里的每个文件递归执行 `chown`，容器才能读写它们。对大型卷来说，这个操作昂贵到足以摧毁启动性能。

关键的使能者是 *ID-mapped mounts*（在 Linux 5.12 引入，后续版本中进一步完善）。它不在磁盘上重写文件所有权，而是由内核在挂载时完成重映射。

当启用了 User Namespaces 的 Pod 挂载卷时，内核会对 UID（user id）与 GID（group id）做透明转换。在容器看来，这些文件的属主是 UID 0；而在磁盘上，文件所有权没有任何变化——不需要 `chown`。这是一个 `O(1)` 操作，瞬时且高效。

下图对比了卷所有权处理的两种路径：

![旧的递归 chown 开销随卷内文件数增长；ID-mapped mounts 在挂载时由内核重映射 UID/GID，卷内文件在磁盘上原封不动，代价恒为 O(1)。](/images/posts/kubernetes/720-kubernetes-v1-36-userns-ga/01-idmapped-mounts.svg)

## 在 Kubernetes v1.36 中使用

使用用户命名空间很直接：你只需要在 Pod spec 中设置 `hostUsers: false`。无需改动容器镜像，无需复杂配置。接口与 Alpha 阶段引入的仍是同一个。在 Pod（或 PodTemplate）的 `spec` 中，你显式选择退出宿主机用户命名空间：

```
apiVersion: v1
kind: Pod
metadata:
  name: isolated-workload
spec:
  hostUsers: false
  containers:
  - name: app
    image: fedora:42
    securityContext:
      runAsUser: 0
```

关于用户命名空间在实践中的工作方式，以及被评为 HIGH 的 CVE 被缓解的演示，请参阅之前的博客文章：[User Namespaces alpha](https://kubernetes.io/blog/2022/10/03/userns-alpha/)、[User Namespaces stateful pods in alpha](https://kubernetes.io/blog/2023/09/13/userns-alpha/)、[User Namespaces beta](https://kubernetes.io/blog/2024/04/22/userns-beta/) 与 [User Namespaces enabled by default](https://kubernetes.io/blog/2025/04/25/userns-enabled-by-default/)。

## 参与进来

如果你对用户命名空间感兴趣，或想参与贡献，这里有一些有用的链接：

- [User Namespaces 文档](https://kubernetes.io/docs/concepts/workloads/pods/user-namespaces/)
- [KEP-127: Support User Namespaces](https://kep.k8s.io/127)
- [SIG Node](https://github.com/kubernetes/community/tree/master/sig-node)

## 致谢

这个特性是多年积累的结果：第一个 KEP 由其他贡献者在 10 年前提出，而我们持续投入了最近 6 年。我们要感谢所有在 SIG Node、各容器运行时与 Linux 内核上做出贡献的人。特别感谢各位 reviewer 与早期采用者，你们通过多轮 Alpha 与 Beta 周期帮助塑造了这套设计。

---

## 总结

- **改的是身份，不是权限**：`hostUsers: false` 把容器内的 UID 0 映射到宿主机非特权 UID，逃逸后攻击者拿到的身份不再是宿主机 root；这也是它被称为纵深防御而非边界替代的原因。
- **capability 从「全节点」缩到「容器本地」**：在用户命名空间内，`CAP_NET_ADMIN` 等能力只对容器本地资源生效，因此「需要特权网络操作」不再等价于「需要特权容器」。
- **ID-mapped mounts 是能落地的关键**：卷挂载时由内核透明重映射 UID/GID，替代递归 `chown`，把启动开销从与文件数成正比变成 O(1)。没有这项内核能力，GA 无从谈起。
- **接口零成本，但前提是 Linux**：Pod spec 一个字段即可开启，无需改镜像；非 Linux 节点不适用。对已有 `runAsUser: 0` 的负载，这是一次几乎没有改造量的加固机会。
- 一句话概括：v1.36 之后，「容器里的 root」终于可以只是容器里的 root。
