# 加固 Kubernetes 1.33 的 Pod：用户命名空间隔离带来的实际变化

> 原文标题：Securing Kubernetes 1.33 Pods: The Impact of User Namespace Isolation
> 原文链接：https://www.cncf.io/blog/2025/07/16/securing-kubernetes-1-33-pods-the-impact-of-user-namespace-isolation/
> 发布日期：2025-07-16

---

## 核心要点

- Kubernetes **1.33**（2025-04-23 发布）把用户命名空间（user namespaces）转为**默认启用**，不再需要为 `UserNamespacesSupport` 特性门控手动开关。
- 开启方式只有一个字段：Pod spec 里写 `hostUsers: false`，容器内的 root（UID 0）在宿主机上被重映射为 UID 65536 起的非特权区间。
- 前世今生：`UserNamespacesSupport` 在 **1.28** 作为 Alpha 引入，1.28–1.32 需显式打特性门控，1.33 起默认生效。
- 代价是有一串硬性前提：内核 **≥ 6.3**（idmap mount）、`containerd` ≥ 2.0 或 `CRI-O` ≥ 1.25、`runc` ≥ 1.2 或 `crun` ≥ 1.9（建议 `crun` ≥ 1.13），且 `/var/lib/kubelet/pods/` 所在文件系统必须支持 idmap mount。
- 它直接缓解 CVE-2022-0492 这类通过 cgroups 实现的容器逃逸：即便 Pod 被攻破，攻击者拿到的也只是宿主机上的非特权 UID。

## 导读

用户命名空间不是新东西——Linux 内核早就有了，Kubernetes 1.28 也把它作为 Alpha 引入过。真正的变化发生在 1.33：它从"要自己开门控的试验特性"变成了"默认就开着、你只要在 Pod 里写一行 `hostUsers: false`"的能力。这篇文章来自一位 DevSecOps 团队负责人，讲的是三件工程师最关心的事：重映射到底怎么发生、开了之后挡住了哪类攻击、以及为什么它在生产里并不"免费"。如果你正在评估要不要在集群里批量打开这个开关，前提条件那一节比收益那一节更值得先读。

---

Kubernetes 1.33 于 2025 年 4 月 23 日发布，和往常一样带来了一批修复与新特性。请务必看看[发布说明](https://kubernetes.io/blog/2025/04/23/kubernetes-v1-33-release/)——我保证你不会失望。

作为一个 DevSecOps 团队的负责人，我习惯把注意力放在安全相关的特性上。在本文里，我想重点讲 Pod 对用户命名空间（user namespaces）的新支持。

这个特性并不全新——它最早在 Kubernetes 1.28 作为 Alpha 特性（`UserNamespacesSupport`）引入。但到了 1.33，它已经默认启用，不再需要设置任何 Kubernetes 特性门控。

这意味着这个特性现在用起来容易多了，你完全应该考虑为自己的 Pod 也打开它。

**为什么这件事如此重要？**

这项能力依赖一个 Linux 内核特性，它让 Pod 能够使用"用户命名空间"。一个 Pod 本质上就是跑在 Kubernetes 工作节点上的一个进程（或一组进程），消耗节点的 CPU、内存和存储。

有了用户命名空间，Kubernetes 可以在 Pod 自己的命名空间内重映射它的 UID 和 GID，从而确保它在宿主机上以非特权用户的身份运行。这大幅提升了工作负载的安全性。

用户命名空间影响 Pod UID 重映射的方式如下：

| **宿主机 UID/GID 区间** | **用途** | **容器内 UID/GID 映射** |
| --- | --- | --- |
| 0 – 65535 | 保留给宿主机 | 不适用 |
| 65536 – 131071 | Pod 1 | 0 – 65535（容器内） |
| 131072 – 196607 | Pod 2 | 0 – 65535（容器内） |
| 196608 – 262143 | Pod 3 | 0 – 65535（容器内） |
| … | … | … |

- **Pod 1 内的 root（UID 0）** → **宿主机 UID 65536**
- **Pod 2 内的 root（UID 0）** → **宿主机 UID 131072**

{{< figure src="/images/posts/cncf/1241-securing-kubernetes-1-33-pods-the-impact-of-user-namespace-isolation/01-uid-mapping.svg" caption="同一个 UID 0 在不同 Pod 里被映射到互不重叠的宿主机区间：容器内部看到的一切不变，但落到节点内核上的身份是唯一的、非特权的。" >}}

> 💡 **译注**：为什么起点偏偏是 65536？因为 `0–65535` 是宿主机自己的 UID 空间，必须原封不动地保留；而容器内部又完全可能用到整整 65536 个 UID（0 到 65535），所以内核必须为每个 Pod 划出一段**同等大小、互不重叠**的连续区间，才能把"容器内的 UID 0–65535"一一映射出去。这带来一个容易被忽略的推论：区间是有限资源，每个启用该特性的 Pod 都要占掉一整段，节点能同时跑多少个这样的 Pod 受此约束，而不是只看 CPU 和内存。排查"Pod 起不来但调度正常"时，值得往 kubelet 侧的 idmap 与区间分配日志找，而不是反复看调度器。

**为 Pod 启用用户命名空间的好处**

**进程隔离**：每个 Pod 在宿主机上都以一段唯一的、非特权的 UID/GID 区间运行，即使容器内部是 root 身份。这确保容器内的进程无法意外地（或恶意地）访问宿主机资源或其他 Pod。例如，容器内的 root 用户会映射成宿主机上的非 root UID——正如 Kubernetes 默认的用户命名空间实现所描述的那样。

**阻止横向移动**：通过按 Pod 隔离 UID/GID 区间，一个已经被攻破的容器在攻击相邻 Pod 或宿主机时会遇到明显更高的门槛。即便发生了逃逸，攻击者也只继承了该 Pod 的宿主机非特权身份，从而被限制在它命名空间之外的文件、进程和网络资源上。

**获得特权能力而不承担宿主机风险**：用户命名空间允许容器安全地使用特权能力（例如为 FUSE 挂载使用 `CAP_SYS_ADMIN`），同时不把宿主机暴露出去。这对 CI/CD 流水线尤其有价值——构建容器经常需要提升权限，但不应因此危及底层节点。

{{< figure src="/images/posts/cncf/1241-securing-kubernetes-1-33-pods-the-impact-of-user-namespace-isolation/02-isolation-layers.svg" caption="隔离生效的位置在命名空间这一层：容器内自称 root，但每一次触碰宿主机资源的系统调用，内核都按重映射后的 UID 判权限。" >}}

**如何启用用户命名空间**

从 Kubernetes 1.33 起，对在 Pod spec 里通过 `hostUsers: false` 显式选择加入的 Pod，用户命名空间默认启用。

下面是一个最小示例：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: secured-pod
spec:
  hostUsers: false # Enables user namespace isolation
  containers:
  - name: nginx
    image: nginx:latest
```

**在 Kubernetes 1.33 里，用户命名空间是"免费"的吗？**

虽然 Kubernetes 1.33 默认启用了用户命名空间，但采用这个特性并不是完全"免费"的——它需要特定的基础设施与运行时前提。以下是确保兼容性的关键要求：

**前提条件**

**Kubernetes 集群**

- v1.33+：用户命名空间默认启用。
- v1.28–1.32：需要启用 `UserNamespacesSupport` 特性门控。

**工作节点要求**

- Linux 内核 ≥ 6.3：idmap mount 支持的强制要求。

**容器运行时**

- `containerd` ≥ 2.0 或 `CRI-O` ≥ 1.25
- `runc` ≥ 1.2 或 `crun` ≥ 1.9（建议 `crun` ≥ 1.13）

**存储文件系统**：用于 `/var/lib/kubelet/pods/` 的文件系统必须支持 idmap mount。兼容的选项包括：

| **文件系统** | **说明** |
| --- | --- |
| ext4 | 支持广泛 |
| xfs | 需要 `ftype=1` |
| tmpfs | 适合临时存储 |
| overlayfs | 容器层的默认选择 |

**为什么这些要求很重要**

- **Idmap mount**：确保容器用户与宿主机用户之间的文件属主映射能够无缝工作。没有它，卷（例如 ConfigMap、Secret）可能无法正确挂载。
- **运行时兼容性**：像 `cri-dockerd` 这样的旧运行时不支持用户命名空间，因此必须升级到 `containerd` 或 `CRI-O`。

**安全影响：一次漂亮的改进！**

用户命名空间缓解了 CVE-2022-0492（通过 cgroups 实现的容器逃逸）这类严重漏洞。通过把容器内的 root 映射成宿主机上的非特权 UID，即便 Pod 被攻破也无法在宿主机上提权。

如果想看动手演示，可以看[这个视频](https://www.youtube-nocookie.com/embed/M4a2b4KkXN8)，它展示了用户命名空间如何阻止容器突破。

想深入了解更多，请参考 [Kubernetes 文档](https://kubernetes.io/docs/concepts/workloads/pods/user-namespaces/)或[这篇博客文章](https://kubernetes.io/blog/2025/04/25/userns-enabled-by-default/)。

---

## 总结

- **默认值的改变才是重点**：特性本身在 1.28 就有了，但 1.33 让它默认可用、只需 `hostUsers: false` 一个字段开启，这把它从"专家玩具"变成了"默认安全基线"的候选。
- **它挡的是逃逸之后的提权，不是逃逸本身**：容器仍然可能被攻破，但攻破后拿到的宿主身份是 UID 65536 这类非特权区间，对节点文件、进程、其他 Pod 的访问面被大幅压缩。
- **代价在节点侧，不在 YAML 侧**：内核 ≥ 6.3、新版本 `containerd`/`CRI-O` 与 `runc`/`crun`、能支持 idmap mount 的存储，任何一项不满足都会让 Pod 起不来；`cri-dockerd` 用户则必须先换运行时。
- **易踩的坑是卷挂载**：文件系统不支持 idmap mount 时，ConfigMap、Secret 等卷会静默地挂载失败或属主错乱，报错信息往往不在 Pod 事件里，要往 kubelet 与 CSI 侧找。
- **迁移建议**：先在非关键命名空间里挑一个无状态工作负载用 `hostUsers: false` 验证运行时与存储链路，确认 idmap 区间分配够用之后，再考虑对 CI/CD 构建类 Pod 这类真正需要"能提权但不能伤宿主"的场景铺开。
- 一句话概括：用户命名空间把"容器内的 root"和"宿主机上的 root"彻底拆成两个身份，而 1.33 让这件事的成本从"改门控"降到"写一行字段"。
