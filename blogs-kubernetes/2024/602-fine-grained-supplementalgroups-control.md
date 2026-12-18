# Kubernetes 1.31：细粒度的 SupplementalGroups 控制

> 原文标题：Kubernetes 1.31: Fine-grained SupplementalGroups control
> 原文链接：https://kubernetes.io/blog/2024/08/22/fine-grained-supplementalgroups-control/
> 发布日期：2024-08-22
> 原文作者：Shingo Omura (Woven By Toyota)

---

## 核心要点

- Kubernetes 1.31 新增 Pod 字段 `.spec.securityContext.supplementalGroupsPolicy`，取值为 `Merge`（默认，保持向后兼容）或 `Strict`。
- 旧行为会把镜像 `/etc/group` 中「容器主用户所属的组」**隐式合并**进进程的补充组，manifest 里完全看不到；示例中凭空多出 `gid=50000`。
- `Strict` 只附加 `fsGroup`、`supplementalGroups`、`runAsGroup` 显式声明的 gid，示例的 `id` 输出从 `groups=3000,4000,50000` 收窄为 `groups=3000,4000`。
- 隐式 gid 的风险在于：Linux 文件权限按 uid/gid 判定，这些 gid 又能读到某些卷，而它们无法被任何策略引擎检测或校验。
- 该特性在 v1.31 为 **alpha**，需开启 `SupplementalGroupsPolicy` 特性门控，并要求 containerd v2.0+ 或 CRI-O v1.31+。
- 同时新增 `.status.containerStatuses[].user.linux` 字段，暴露容器第一个进程**最初被附加**的进程身份，便于核查是否混入了隐式 gid。

## 导读

这篇文章处理的是一个大多数人从未注意、但在多租户集群里相当危险的行为：Pod 里进程的补充组，并不只来自你写的 manifest。Kubernetes 会把镜像 `/etc/group` 中主用户的组成员关系悄悄合并进来，而策略引擎看不到这些 gid——可它们足以影响某些卷的读写权限。1.31 给出的答案是新增 `supplementalGroupsPolicy` 字段，用 `Strict` 关掉这种隐式合并。文章先复现「`id` 里多出一个 50000」的现象，再说明它为什么是安全问题，最后给出启用方式与一个必须注意的边界：进程自己仍可能改掉身份。

---

本文讨论 Kubernetes 1.31 中一项新特性，它改进了 Pod 内容器对补充组（supplementary groups）的处理方式。

## 动机：容器镜像里 `/etc/group` 定义的隐式组成员关系

尽管这种行为可能不受许多 Kubernetes 集群用户和管理员欢迎，但 Kubernetes 默认会**合并**来自 Pod 的组信息与容器镜像中 `/etc/group` 定义的信息。

来看一个例子。下面的 Pod 在 Pod 的 security context 中指定了 `runAsUser=1000`、`runAsGroup=3000` 和 `supplementalGroups=4000`。

[`implicit-groups.yaml`](https://raw.githubusercontent.com/kubernetes/website/main/content/en/examples/implicit-groups.yaml)

```
apiVersion: v1
kind: Pod
metadata:
  name: implicit-groups
spec:
  securityContext:
    runAsUser: 1000
    runAsGroup: 3000
    supplementalGroups: [4000]
  containers:
  - name: ctr
    image: registry.k8s.io/e2e-test-images/agnhost:2.45
    command: [ "sh", "-c", "sleep 1h" ]
    securityContext:
      allowPrivilegeEscalation: false
```

`ctr` 容器里 `id` 命令的结果是什么？

```
# Create the Pod:
$ kubectl apply -f https://k8s.io/blog/2024-08-22-Fine-grained-SupplementalGroups-control/implicit-groups.yaml

# Verify that the Pod's Container is running:
$ kubectl get pod implicit-groups

# Check the id command
$ kubectl exec implicit-groups -- id
```

输出的结果大致如下：

```
uid=1000 gid=3000 groups=3000,4000,50000
```

补充组（`groups` 字段）里的组 ID `50000` 是从哪来的？Pod 的 manifest 里根本没有定义 `50000`。答案在容器镜像的 `/etc/group` 文件里。

查看容器镜像中 `/etc/group` 的内容，应该能看到：

```
$ kubectl exec implicit-groups -- cat /etc/group
...
user-defined-in-image:x:1000:
group-defined-in-image:x:50000:user-defined-in-image
```

原来如此！容器的主用户 `1000` 最后一条记录里属于组 `50000`。

因此，容器镜像 `/etc/group` 中为容器主用户定义的组成员关系，被**隐式**合并进了来自 Pod 的信息。请注意，这是当前 CRI 实现从 Docker 继承下来的设计决策，社区直到现在才真正重新审视它。

### 这有什么问题？

从容器镜像 `/etc/group` 隐式合并来的组信息可能带来一些隐患，尤其是在访问卷时（详见 [kubernetes/kubernetes#112879](https://issue.k8s.io/112879)），因为 Linux 中文件权限是由 uid/gid 控制的。更糟的是，来自 `/etc/group` 的隐式 gid 无法被任何策略引擎检测或校验，因为 manifest 里没有关于这些隐式组信息的任何线索。这对 Kubernetes 的安全性同样是个隐患。

> 💡 **译注**：为什么这个「隐式」特别危险？因为安全审查的输入是 manifest 与镜像扫描报告。`supplementalGroups` 里写了什么，策略引擎（OPA、Kyverno、Pod Security）能拦；但 `/etc/group` 里那条 `group-defined-in-image:x:50000:user-defined-in-image` 是在**镜像层**的，随镜像一起漂移，准入控制根本看不见。于是一个 pod 可能实际拥有某个共享卷的读权限，而所有审查都显示「它只申请了 3000 和 4000」。这正是 CVE 类问题的典型形态：攻击面不在配置里，而在配置之外。

## Pod 中的细粒度 SupplementalGroups 控制：`SupplementaryGroupsPolicy`

为了解决上述问题，Kubernetes 1.31 在 Pod 的 `.spec.securityContext` 中引入了新字段 `supplementalGroupsPolicy`。

该字段提供了一种控制如何为 Pod 中容器进程计算补充组的方式。可用的策略如下：

- *Merge*：会合并容器镜像 `/etc/group` 中为容器主用户定义的组成员关系。如果未指定，则该策略生效（即保持向后兼容的现状行为）。
- *Strict*：只把 `fsGroup`、`supplementalGroups` 或 `runAsGroup` 字段中显式指定的组 ID 作为容器进程的补充组附加。这意味着不会合并 `/etc/group` 中为容器主用户定义的任何组成员关系。

下面看看 `Strict` 策略如何工作。

[`strict-supplementalgroups-policy.yaml`](https://raw.githubusercontent.com/kubernetes/website/main/content/en/examples/strict-supplementalgroups-policy.yaml)

```
apiVersion: v1
kind: Pod
metadata:
  name: strict-supplementalgroups-policy
spec:
  securityContext:
    runAsUser: 1000
    runAsGroup: 3000
    supplementalGroups: [4000]
    supplementalGroupsPolicy: Strict
  containers:
  - name: ctr
    image: registry.k8s.io/e2e-test-images/agnhost:2.45
    command: [ "sh", "-c", "sleep 1h" ]
    securityContext:
      allowPrivilegeEscalation: false
```

```
# Create the Pod:
$ kubectl apply -f https://k8s.io/blog/2024-08-22-Fine-grained-SupplementalGroups-control/strict-supplementalgroups-policy.yaml

# Verify that the Pod's Container is running:
$ kubectl get pod strict-supplementalgroups-policy

# Check the process identity:
kubectl exec -it strict-supplementalgroups-policy -- id
```

输出应该与下面类似：

```
uid=1000 gid=3000 groups=3000,4000
```

可以看到，`Strict` 策略能够把组 `50000` 从 `groups` 中排除掉！

因此，确保 `supplementalGroupsPolicy: Strict`（并通过某种策略机制强制执行）有助于阻止 Pod 中出现隐式的补充组。

#### 说明：

实际上，这还不够，因为拥有足够权限/能力的容器可以改变自己的进程身份。详情请见下一节。

下图对比两种策略在补充组计算上的差异：

![同一份 Pod manifest：Merge 会把镜像 /etc/group 中主用户的组成员关系合并进来，Strict 只保留 fsGroup / supplementalGroups / runAsGroup 里显式声明的 gid。](/images/posts/kubernetes/602-fine-grained-supplementalgroups-control/01-merge-vs-strict.svg)

## Pod status 中可见的进程身份

该特性还会通过 `.status.containerStatuses[].user.linux` 字段，暴露附加到容器第一个进程上的进程身份。这对确认是否被附加了隐式组 ID 很有帮助。

```
...
status:
  containerStatuses:
  - name: ctr
    user:
      linux:
        gid: 3000
        supplementalGroups:
        - 3000
        - 4000
        uid: 1000
...
```

#### 说明：

请注意，`status.containerStatuses[].user.linux` 字段中的值是**最初附加**到容器中第一个容器进程上的进程身份。如果容器拥有足够的权限去调用与进程身份相关的系统调用（例如 [`setuid(2)`](https://man7.org/linux/man-pages/man2/setuid.2.html)、[`setgid(2)`](https://man7.org/linux/man-pages/man2/setgid.2.html) 或 [`setgroups(2)`](https://man7.org/linux/man-pages/man2/setgroups.2.html) 等），容器进程就能改变自己的身份。因此，**实际**的进程身份是动态变化的。

## 特性可用性

要启用 `supplementalGroupsPolicy` 字段，必须使用以下组件：

- Kubernetes：v1.31 或更高版本，且启用 `SupplementalGroupsPolicy` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)。截至 v1.31，该门控标记为 alpha。
- CRI 运行时：
  - containerd：v2.0 或更高版本
  - CRI-O：v1.31 或更高版本

你可以查看节点的 `.status.features.supplementalGroupsPolicy` 字段，确认该特性是否被支持。

```
apiVersion: v1
kind: Node
...
status:
  features:
    supplementalGroupsPolicy: true
```

## 下一步是什么？

Kubernetes SIG Node 希望——也预期——该特性会在未来的 Kubernetes 版本中晋升为 beta 并最终 GA，这样用户就不必再手动开启特性门控。

为了向后兼容，当未指定 `supplementalGroupsPolicy` 时会应用 `Merge` 策略。

## 如何进一步了解？

- [为 Pod 或容器配置 Security Context](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/)：`supplementalGroupsPolicy` 的更多细节
- [KEP-3619: Fine-grained SupplementalGroups control](https://github.com/kubernetes/enhancements/issues/3619)

## 如何参与？

该特性由 SIG Node 社区推动。欢迎加入我们，与社区建立联系，并就上述特性及其他话题分享你的想法与反馈。期待你的声音！

---

## 总结

- **默认不变**：不写 `supplementalGroupsPolicy` 就是 `Merge`，现有集群升级到 1.31 后行为不会改变，这一点对存量负载很重要。
- **`Strict` 解决了什么**：把补充组收敛到 manifest 显式声明的 `fsGroup` / `supplementalGroups` / `runAsGroup`，让准入策略与实际权限重新对齐。
- **`Strict` 不代表安全闭环**：有权限的进程仍可调用 `setuid` / `setgid` / `setgroups` 改身份，`.status` 里记录的是**初始**身份，不是实时身份。真正的隔离还要靠 `allowPrivilegeEscalation: false`、去掉多余 capability、以及 `readOnlyRootFilesystem` 之类的加固。
- **启用条件**：`SupplementalGroupsPolicy` 门控（v1.31 alpha）+ containerd v2.0+ 或 CRI-O v1.31+，可用节点 `.status.features.supplementalGroupsPolicy` 逐节点确认。
- **迁移建议**：先用 `kubectl exec -- id` 抽样统计现有工作负载实际拿到的 `groups`，找出依赖镜像内隐式 gid 访问卷的服务，再分批切到 `Strict`——否则这些服务会突然读不到数据。
