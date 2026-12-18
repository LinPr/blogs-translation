# Kubernetes v1.35：细粒度 supplemental groups 控制正式 GA

> 原文标题：Kubernetes v1.35: Fine-grained Supplemental Groups Control Graduates to GA
> 原文链接：https://kubernetes.io/blog/2025/12/23/kubernetes-v1-35-fine-grained-supplementalgroups-control-ga/
> 发布日期：2025-12-23
> 原文作者：Shingo Omura (LY Corporation)

---

## 核心要点

- Pod 的 `supplementalGroupsPolicy` 字段在 Kubernetes v1.35 晋级 **GA**：v1.31 Alpha、v1.33 Beta、v1.35 Stable。
- 默认行为 `Merge` 会把容器镜像 `/etc/group` 里主用户的组**隐式**并入进程附加组——这些 GID 在 Pod manifest 里完全查不到，策略引擎无法审计。
- 设为 `Strict` 后，只有 `fsGroup`、`supplementalGroups`、`runAsGroup` 声明的 GID 会挂到进程上，镜像里的隐式成员关系被忽略。
- 修的是真实的安全漏洞（`kubernetes/kubernetes#112879`）：额外的隐式 GID 会改变 Linux 文件权限判定，从而影响卷访问。
- `Strict` 依赖 CRI runtime 支持：**containerd v2.0+**、**CRI-O v1.31+**；`Merge` 保持向后兼容，旧 runtime 也能用。
- 节点是否支持可查 `.status.features.supplementalGroupsPolicy`；生效的进程身份可从 `.status.containerStatuses[].user.linux` 读到。

## 导读

`id` 命令输出的 `groups` 字段里冒出一个你没声明过的 GID——这不是 bug，而是 Kubernetes 沿用 Docker 的历史行为：把镜像 `/etc/group` 中的成员关系合并进 Pod。问题在于这个合并是隐式的，Pod 规范里没有记录，准入策略和审计都看不见它，而 Linux 的卷权限恰恰按 GID 判定。1.35 把这个字段做到 GA，给出一个显式的开关来关掉隐式合并。下面讲清两种策略的差异、谁负责执行、升级时会遇到哪些不兼容变更。

---

我代表 Kubernetes SIG Node，很高兴宣布*细粒度 supplemental groups 控制*在 Kubernetes v1.35 中晋级为正式可用（General Availability，GA）！

新的 Pod 字段 `supplementalGroupsPolicy` 最初作为需显式开启的 Alpha 特性在 Kubernetes v1.31 引入，随后在 v1.33 晋级 Beta。现在，该特性已正式可用。它让你能对 Linux 容器中的附加组（supplemental groups）实施更精确的控制，从而强化安全态势——尤其是在访问卷的场景下。此外，它还提升了容器内 UID/GID 细节的透明度，带来更好的安全可观测性。

如果你计划从 v1.32 或更早版本升级集群，请注意自 Beta（v1.33）以来引入了一些行为上的破坏性变更。详情参见上一篇晋级 Beta 的博客中的[「Beta 引入的行为变更」](https://kubernetes.io/blog/2025/05/06/kubernetes-v1-33-fine-grained-supplementalgroups-control-beta/#the-behavioral-changes-introduced-in-beta)和[「升级注意事项」](https://kubernetes.io/blog/2025/05/06/kubernetes-v1-33-fine-grained-supplementalgroups-control-beta/#upgrade-consideration)两节。

## 动机：容器镜像里 `/etc/group` 定义的隐式组成员关系

尽管大多数 Kubernetes 集群管理员/用户可能并未意识到，但默认情况下，Kubernetes 会把 Pod 里的组信息与容器镜像中 `/etc/group` 定义的信息**合并**在一起。

举个例子：下面这份 Pod manifest 在 Pod 的 security context 中指定了 `spec.securityContext.runAsUser: 1000`、`spec.securityContext.runAsGroup: 3000` 和 `spec.securityContext.supplementalGroups: 4000`。

```
apiVersion: v1
kind: Pod
metadata:
  name: implicit-groups-example
spec:
  securityContext:
    runAsUser: 1000
    runAsGroup: 3000
    supplementalGroups: [4000]
  containers:
  - name: example-container
    image: registry.k8s.io/e2e-test-images/agnhost:2.45
    command: [ "sh", "-c", "sleep 1h" ]
    securityContext:
      allowPrivilegeEscalation: false
```

`example-container` 容器里 `id` 命令的输出会是什么样？结果大致如下：

```
uid=1000 gid=3000 groups=3000,4000,50000
```

附加组（`groups` 字段）中的组 ID `50000` 从哪来？Pod 的 manifest 里根本没定义 `50000`。答案在容器镜像的 `/etc/group` 文件里。

查看该容器镜像中 `/etc/group` 的内容，大致是这样：

```
user-defined-in-image:x:1000:
group-defined-in-image:x:50000:user-defined-in-image
```

最后一行表明，容器的主用户 `1000` 属于组 `50000`。

于是，容器镜像 `/etc/group` 中为主用户定义的组成员关系，被*隐式*合并进了 Pod 提供的信息里。请注意，这是当前 CRI 实现从 Docker 继承下来的设计决策，社区此前从未真正重新审视过它，直到现在。

### 这有什么问题？

从容器镜像 `/etc/group` *隐式*合并来的组信息构成安全风险。这些隐式 GID 无法被策略引擎检测或校验，因为 Pod manifest 里没有任何记录。这可能带来意料之外的访问控制问题，尤其是在访问卷时（详见 [kubernetes/kubernetes#112879](https://issue.k8s.io/112879)），因为 Linux 中的文件权限是由 UID/GID 控制的。

下图对比两种策略下同一个 Pod 的组计算结果：

![同一个 Pod manifest 只差 supplementalGroupsPolicy 一个字段：Merge 把镜像 /etc/group 里的 50000 也挂上去，Strict 只保留显式声明的 3000 与 4000。](/images/posts/kubernetes/692-kubernetes-v1-35-fine-grained-supplementalgroups-control-ga/01-merge-vs-strict.svg)

> 💡 **译注**：为什么这算安全漏洞而不是「多给一个组也无所谓」？Linux 的卷权限按 GID 判定，多一个附加组就等于多一把钥匙。更麻烦的是这把钥匙不在 Pod manifest 里，Kyverno、OPA Gatekeeper 这类准入策略看到的是干净的 spec，审计日志里也查不到。所以问题的本质不是「组多」，而是「不可见」。

## Pod 中的细粒度 supplemental groups 控制：`supplementalGroupsPolicy`

为解决这个问题，Pod 的 `.spec.securityContext` 现在包含 `supplementalGroupsPolicy` 字段。

该字段让你控制 Kubernetes 如何为 Pod 内的容器进程计算附加组。可选策略有：

- *Merge*：容器主用户在 `/etc/group` 中定义的组成员关系会被合并进来。未指定该字段时使用此策略（即保持原行为以向后兼容）。
- *Strict*：只有 `fsGroup`、`supplementalGroups` 或 `runAsGroup` 中指定的组 ID 会作为附加组挂到容器进程上。容器主用户在 `/etc/group` 中定义的组成员关系被忽略。

下面解释 `Strict` 策略如何工作。以下 Pod manifest 指定了 `supplementalGroupsPolicy: Strict`：

```
apiVersion: v1
kind: Pod
metadata:
  name: strict-supplementalgroups-policy-example
spec:
  securityContext:
    runAsUser: 1000
    runAsGroup: 3000
    supplementalGroups: [4000]
    supplementalGroupsPolicy: Strict
  containers:
  - name: example-container
    image: registry.k8s.io/e2e-test-images/agnhost:2.45
    command: [ "sh", "-c", "sleep 1h" ]
    securityContext:
      allowPrivilegeEscalation: false
```

`example-container` 容器中 `id` 命令的结果大致如下：

```
uid=1000 gid=3000 groups=3000,4000
```

可以看到，`Strict` 策略把组 `50000` 从 `groups` 中排除掉了！

因此，确保 `supplementalGroupsPolicy: Strict`（并通过某种策略机制强制执行）有助于阻止 Pod 中出现隐式的附加组。

#### 注意：

拥有足够特权的容器可以改变自己的进程身份。`supplementalGroupsPolicy` 只影响初始进程身份。

更多细节请继续往下读。

## Pod 状态中附带的进程身份

该特性还会通过 `.status.containerStatuses[].user.linux` 字段暴露容器第一个进程所附带的进程身份。这对确认是否存在隐式附加的组 ID 很有帮助。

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

#### 注意：

请注意，`status.containerStatuses[].user.linux` 字段中的值是*最先附加*到容器第一个进程上的进程身份。如果容器拥有足够特权去调用与进程身份相关的系统调用（例如 [`setuid(2)`](https://man7.org/linux/man-pages/man2/setuid.2.html)、[`setgid(2)`](https://man7.org/linux/man-pages/man2/setgid.2.html) 或 [`setgroups(2)`](https://man7.org/linux/man-pages/man2/setgroups.2.html) 等），容器进程就可以改变自己的身份。因此*实际*的进程身份是动态的。

有几种方式可以限制容器中的这些权限。我们建议如下简单方案：

- 在容器的 `securityContext` 中设置 `privilege: false` 和 `allowPrivilegeEscalation: false`，或者
- 让你的 Pod 符合 [Pod Security Standard 中的 `Restricted` 策略](https://kubernetes.io/docs/concepts/security/pod-security-standards/#restricted)。

另外，kubelet 无法感知 NRI 插件或容器运行时内部的工作机制。配置节点或拥有本地管理员权限的高度特权工作负载的集群管理员，可以修改任意 Pod 的附加组。不过这超出了 Kubernetes 的控制范围，对于做了安全加固的节点来说不应成为担忧点。

## `Strict` 策略需要较新的容器运行时

高层容器运行时（例如 containerd、CRI-O）在计算要附加给容器的附加组 ID 方面起关键作用。因此，`supplementalGroupsPolicy: Strict` 要求 CRI runtime 支持该特性。旧行为（`supplementalGroupsPolicy: Merge`）在不支持该特性的 CRI runtime 上仍可工作，因为该策略完全向后兼容。

以下是支持该特性的一些 CRI runtime，以及你需要运行的版本：

- containerd：v2.0 或更高版本
- CRI-O：v1.31 或更高版本

另外，你可以通过节点的 `.status.features.supplementalGroupsPolicy` 字段查看该特性是否受支持。请注意，该字段不同于 [KEP-5328: Node Declared Features（原名 Node Capabilities）](https://github.com/kubernetes/enhancements/issues/5328)中引入的 `status.declaredFeatures`。

```
apiVersion: v1
kind: Node
...
status:
  features:
    supplementalGroupsPolicy: true
```

下图示意策略的执行路径：

![kubelet 只负责把 Pod 上的策略转成 CRI 请求，真正计算 GID 集合并调用 setgroups(2) 的是 CRI runtime——所以 Strict 的可用性取决于 runtime 版本。](/images/posts/kubernetes/692-kubernetes-v1-35-fine-grained-supplementalgroups-control-ga/02-runtime-path.svg)

随着容器运行时普遍支持该特性，各种安全策略可能开始把 `Strict` 行为视为更安全的做法并加以强制。最佳实践是确保你的 Pod 已为此做好准备，即所有附加组都透明地在 Pod spec 中声明，而不是藏在镜像里。

## 参与贡献

该增强特性由 [SIG Node](https://github.com/kubernetes/community/tree/master/sig-node) 社区推动。欢迎加入我们，与社区建立联系，并就上述特性及其他话题分享你的想法与反馈。期待你的声音！

## 如何了解更多

- [为 Pod 或容器配置 security context](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/)
  了解 `supplementalGroupsPolicy` 的更多细节
- [KEP-3619: Fine-grained SupplementalGroups control](https://github.com/kubernetes/enhancements/issues/3619)

---

## 总结

- **默认不安全但不破坏兼容**：不写 `supplementalGroupsPolicy` 就是 `Merge`，隐式合并照旧；这也是它能平滑升级的原因——新字段是 opt-in 的，不会因为你升级 API server 就换掉现有 Pod 的组集合。
- **`Strict` 的语义边界**：它只约束「初始进程身份」，特权容器仍可自行 `setgroups(2)` 改身份，所以必须配合 `allowPrivilegeEscalation: false` 或 Pod Security Standards 的 `Restricted` 配置才有实际意义。
- **可用性取决于 runtime，不是 API server**：containerd v2.0+ / CRI-O v1.31+ 才支持，节点上用 `.status.features.supplementalGroupsPolicy` 确认；混版集群里同一个 `Strict` Pod 在不同节点上的行为可能不同。
- **可观测性随特性一起交付**：`.status.containerStatuses[].user.linux` 让你能直接看到实际挂上的 GID 集合，排查「为什么这个文件读不到」时比进容器敲 `id` 更可靠。
- **升级动作**：从 v1.32 及更早版本升上来时，先读 v1.33 Beta 那篇博客里的行为变更与升级注意事项，再决定是否把 `Strict` 纳入准入策略。
