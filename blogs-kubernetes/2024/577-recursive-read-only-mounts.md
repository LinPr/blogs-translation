# Kubernetes 1.30：只读卷挂载终于可以真正做到只读

> 原文标题：Kubernetes 1.30: Read-only volume mounts can be finally literally read-only
> 原文链接：https://kubernetes.io/blog/2024/04/23/recursive-read-only-mounts/
> 发布日期：2024-04-23
> 原文作者：Akihiro Suda (NTT)

---

## 核心要点

- 只读卷挂载在 Kubernetes 里一直存在，但在 Linux 上并不真的完全只读：`readOnly: true` **不覆盖卷下面已有的子挂载**（submounts）。
- v1.30 引入新的挂载字段 `recursiveReadOnly`，取值 `Enabled` / `IfPossible` / `Disabled`，以 Alpha 形式提供。
- 实现依赖 Linux 5.12 加入的 `mount_setattr(2)`：用 `AT_RECURSIVE` 标志一次性对整个挂载子树应用 `MOUNT_ATTR_RDONLY`。
- `recursiveReadOnly` **不替代** `readOnly`，必须与 `readOnly: true` 同时使用才能得到真正的递归只读。
- 启用门槛：K8s ≥ v1.30 且开启 `RecursiveReadOnlyMounts` 特性门控、containerd ≥ 2.0、runc ≥ 1.1 或 crun ≥ 1.8.6、内核 ≥ 5.12。
- 该字段默认值将长期保持 `Disabled`，以保持向后兼容。

## 导读

这篇文章讲一个容易被忽略的语义漏洞：在 Pod 里写 `readOnly: true`，只保证挂载点本身只读，卷里如果还嵌着别的挂载（比如宿主机上的某个 NFS 目录），那些子挂载照样可写。v1.30 用 `recursiveReadOnly` 把这个漏洞补上。作者给出了最小复现、实现原理（`mount_setattr(2)` 加 `AT_RECURSIVE`）、完整的组件版本矩阵，以及为什么新字段不取代旧字段而是要求两个都写。

---

只读卷挂载从一开始就是 Kubernetes 的特性。令人意外的是，在 Linux 上某些情况下只读挂载并不是完全只读的。从 v1.30 起，借助对*递归只读挂载*的 Alpha 支持，它们可以被做成完全只读。

## 默认情况下，只读卷挂载并不真的只读

卷挂载可能比看起来复杂得多。

你也许以为下面这个 manifest 会让容器内 `/mnt` 之下的所有内容都只读：

```
---
apiVersion: v1
kind: Pod
spec:
  volumes:
    - name: mnt
      hostPath:
        path: /mnt
  containers:
    - volumeMounts:
        - name: mnt
          mountPath: /mnt
          readOnly: true
```

然而 `/mnt` 下面的任何子挂载仍然可能是可写的！举例来说，假设 `/mnt/my-nfs-server` 在宿主机上是可写的。那么在容器内，对 `/mnt/*` 的写入会被拒绝，但对 `/mnt/my-nfs-server/*` 的写入仍然可写。

下图示意这个差异发生在哪一层：

![readOnly: true 只作用于 /mnt 这个挂载点本身；/mnt/my-nfs-server 是宿主机上独立的另一个挂载，容器内的写入会绕过只读标志直达该子挂载。](/images/posts/kubernetes/577-recursive-read-only-mounts/01-submount.svg)

## 新的挂载选项：recursiveReadOnly

Kubernetes 1.30 新增了挂载选项 `recursiveReadOnly`，用于让子挂载也递归只读。

该选项可以这样启用：

```
---
apiVersion: v1
kind: Pod
spec:
  volumes:
    - name: mnt
      hostPath:
        path: /mnt
  containers:
    - volumeMounts:
        - name: mnt
          mountPath: /mnt
          readOnly: true
          # NEW
          # Possible values are `Enabled`, `IfPossible`, and `Disabled`.
          # Needs to be specified in conjunction with `readOnly: true`.
          recursiveReadOnly: Enabled
```

它的实现方式是：使用 Linux 内核 v5.12 引入的 [`mount_setattr(2)`](https://man7.org/linux/man-pages/man2/mount_setattr.2.html)，配合 `AT_RECURSIVE` 标志应用 `MOUNT_ATTR_RDONLY` 属性。

为了向后兼容，`recursiveReadOnly` 字段并不是 `readOnly` 的替代品，而是与它*配合*使用。要得到正确的递归只读挂载，你必须同时设置这两个字段。

> 💡 **译注**：为什么非要两个字段都写？因为 `readOnly` 早已是 CDI、CSI、Helm chart 里到处存在的既有语义，把它直接改成「递归」会静默改变大量现存工作负载的行为——某些用户正是依赖子挂载可写来跑起来的。新增一个默认 `Disabled` 的字段，等于把「要不要更严格」变成一次显式选择，代价是配置稍显啰嗦。

## 特性可用性

要启用 `recursiveReadOnly` 挂载，必须使用以下组件：

- Kubernetes：v1.30 或更高，并启用 `RecursiveReadOnlyMounts`
  [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)。
  截至 v1.30，该门控标记为 Alpha。
- CRI 运行时：

  - containerd：v2.0 或更高
- OCI 运行时：

  - runc：v1.1 或更高
  - crun：v1.8.6 或更高
- Linux 内核：v5.12 或更高

## 下一步

Kubernetes SIG Node 希望——也预期——该特性会在未来的 Kubernetes 版本中升为 Beta，最终达到正式可用（GA），这样用户就不必再手动启用特性门控。

出于向后兼容考虑，`recursiveReadOnly` 的默认值仍将保持 `Disabled`。

## 如何进一步了解？

关于 `recursiveReadOnly` 挂载的更多细节，请查看[文档](https://kubernetes.io/docs/concepts/storage/volumes/#read-only-mounts)。

## 如何参与？

该特性由 SIG Node 社区推动。欢迎加入我们，与社区建立联系，并就上述特性以及更多话题分享你的想法与反馈。我们期待听到你的声音！

---

## 总结

- **只读的粒度问题**：`readOnly: true` 是挂载点级的标志，不是子树级的；只要卷下面还有别的挂载，那些挂载不受影响。
- **新字段解决的是递归性**：`recursiveReadOnly: Enabled` 配合 `readOnly: true`，才让整棵挂载子树带上只读属性。
- **实现靠内核原语**：`mount_setattr(2)` 的 `AT_RECURSIVE` 一次调用改完整棵子树，不需要运行时逐层遍历，因此开销与文件数量无关。
- **典型受影响场景**：`hostPath` 指向的目录下挂了 NFS、容器内又自行挂载了 emptyDir 或 configmap 的地方——这些子挂载此前都可能绕过只读。
- **升级是渐进的**：字段默认 `Disabled`，现有工作负载行为不变；要享受新语义必须显式打开特性门控并写两个字段。
- **门槛集中在运行时侧**：内核 5.12 早已普及，真正的阻塞点通常是 containerd 2.0 与 runc 1.1 / crun 1.8.6。
