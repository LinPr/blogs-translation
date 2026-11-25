# Kubernetes v1.33：细粒度 SupplementalGroups 控制晋级 Beta

> 原文标题：Kubernetes v1.33: Fine-grained SupplementalGroups Control Graduates to Beta
> 原文链接：https://kubernetes.io/blog/2025/05/06/kubernetes-v1-33-fine-grained-supplementalgroups-control-beta/
> 发布日期：2025-05-06
> 原文作者：Shingo Omura（LY Corporation）

---

## 核心要点

- 新字段 `supplementalGroupsPolicy` 在 v1.31 作为需显式开启的 alpha 引入，v1.33 晋级 beta，特性门控 `SupplementalGroupsPolicy` 现在默认启用。
- 默认行为（`Merge`）会把容器镜像 `/etc/group` 里为容器主用户定义的组成员关系，与 Pod 中声明的组信息**静默合并**，这些 GID 在 Pod manifest 里查不到。
- 示例：Pod 声明 `runAsUser=1000`、`runAsGroup=3000`、`supplementalGroups=[4000]`，`id` 却输出 `uid=1000 gid=3000 groups=3000,4000,50000`，`50000` 来自镜像内的 `/etc/group`。
- `Strict` 策略只附加 `fsGroup`、`supplementalGroups`、`runAsGroup` 中声明的 GID，输出变为 `groups=3000,4000`；策略引擎因此可以审计到底授予了哪些组。
- Beta 引入行为变更：节点不支持该特性时不再静默回退到 `Merge`，而是由 kubelet 拒绝该 Pod，并产生 `reason=SupplementalGroupsPolicyNotSupported` 的 Warning 事件。
- `Strict` 需要较新的 CRI runtime：containerd v2.0+ 或 CRI-O v1.31+；节点能力可从 `.status.features.supplementalGroupsPolicy` 读出。

## 导读

容器里的进程究竟带着哪些 GID，这个问题在 v1.33 之前没有确定答案：Kubernetes 会把你没写过的组偷偷并进来，来源是镜像里的 `/etc/group`。这在卷访问上会变成真实的越权——文件权限只认 UID/GID，而策略引擎看不到这些隐式组。v1.33 把这个行为变成可选项，并让 Pod 状态能自证身份。文章给了 `Merge` 与 `Strict` 的对照示例、kubelet 的新拒绝行为，以及升级时需要提前准备的 CRI runtime 版本。

---

新字段 `supplementalGroupsPolicy` 是在 Kubernetes v1.31 中作为需显式开启的 alpha 特性引入的，在 v1.33 中晋级 beta；对应的特性门控（`SupplementalGroupsPolicy`）现在默认启用。该特性让你能对容器中的补充组（supplemental groups）实施更精确的控制，从而增强安全态势，特别是在访问卷的场景下。此外，它还提升了容器内 UID/GID 细节的透明度，带来更好的安全监管能力。

请注意，这个 beta 版本包含若干破坏性的行为变更。详见下文「Beta 中引入的行为变更」与「升级注意事项」两节。

## 动机：容器镜像 `/etc/group` 中隐式定义的组成员关系

尽管大多数 Kubernetes 集群管理员/用户可能并未意识到，Kubernetes 默认会把 Pod 中的组信息与容器镜像内 `/etc/group` 中定义的信息*合并*。

看一个例子，下面的 Pod manifest 在 Pod 的 security context 中指定了 `runAsUser=1000`、`runAsGroup=3000` 和 `supplementalGroups=4000`。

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

`ctr` 容器里 `id` 命令的结果是什么？输出应该类似这样：

```
uid=1000 gid=3000 groups=3000,4000,50000
```

补充组（`groups` 字段）里的组 ID `50000` 是从哪来的？Pod manifest 里根本没有定义 `50000`。答案是容器镜像里的 `/etc/group` 文件。

查看容器镜像中 `/etc/group` 的内容，应该会看到：

```
user-defined-in-image:x:1000:
group-defined-in-image:x:50000:user-defined-in-image
```

这说明容器的主用户 `1000` 属于最后一条记录中的组 `50000`。

于是，容器镜像 `/etc/group` 中为容器主用户定义的组成员关系，被*隐式*合并进了来自 Pod 的信息。请注意，这是当前 CRI 实现从 Docker 继承下来的设计决定，社区直到现在才真正重新审视它。

### 这样做有什么问题？

从容器镜像 `/etc/group` 隐式合并来的组信息带来安全风险。这些隐式 GID 无法被策略引擎检测或校验，因为它们在 Pod manifest 里没有任何记录。这可能导致意料之外的访问控制问题，尤其是在访问卷的时候（详见 [kubernetes/kubernetes#112879](https://issue.k8s.io/112879)），因为 Linux 下的文件权限由 UID/GID 控制。

## Pod 中的细粒度补充组控制：`supplementaryGroupsPolicy`

为解决上述问题，Pod 的 `.spec.securityContext` 现在包含 `supplementalGroupsPolicy` 字段。

该字段让你控制 Kubernetes 如何计算 Pod 内容器进程的补充组。可用的策略有：

- *Merge*：容器主用户在 `/etc/group` 中定义的组成员关系会被合并进来。若未指定，就应用该策略（也就是说，这是保持后向兼容的既有行为）。
- *Strict*：只有 `fsGroup`、`supplementalGroups` 或 `runAsGroup` 中指定的组 ID 会被作为补充组附加到容器进程上。容器主用户在 `/etc/group` 中定义的组成员关系被忽略。

下面看看 `Strict` 策略如何工作。下面的 Pod manifest 指定了 `supplementalGroupsPolicy: Strict`：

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

`ctr` 容器里 `id` 命令的结果应该类似这样：

```
uid=1000 gid=3000 groups=3000,4000
```

可以看到 `Strict` 策略能把组 `50000` 从 `groups` 里排除掉！

因此，确保 `supplementalGroupsPolicy: Strict`（由某种策略机制强制）有助于阻止 Pod 中出现隐式的补充组。

{{< figure src="/images/posts/kubernetes/638-kubernetes-v1-33-fine-grained-supplementalgroups-control-beta/01-merge-vs-strict.svg" caption="同一份 Pod manifest 在两种策略下的 gid 与 groups 结果：Merge 会把镜像 /etc/group 中的 50000 并进来，Strict 只保留 manifest 里显式声明的组。" >}}

> 💡 **译注**：为什么这个隐式组会真的导致越权，而不只是「多了一个数字」？因为 Linux 判断文件访问权限时看的是进程的 GID 集合，而不是这个 GID 从哪来。挂载进来的卷（尤其是 `fsGroup` 与 Secret/ConfigMap）一旦对某个组开放了读写，镜像里某个无关的组 `50000` 就自动获得了同样的权限——而这一切在 Pod 的 YAML 里完全不可见，审计与准入策略都无从下手。这也是为什么该特性强调的是「可观测」与「可控」两件事。

#### 注意：

拥有足够权限的容器可以改变自己的进程身份。`supplementalGroupsPolicy` 只影响初始的进程身份。详见下一节。

## Pod 状态中附加的进程身份

该特性还会通过 `.status.containerStatuses[].user.linux` 字段，暴露附加到容器第一个进程上的进程身份。这对确认是否有隐式组 ID 被附加进来很有帮助。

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

请注意，`status.containerStatuses[].user.linux` 字段里的值是*最先附加*到容器第一个进程上的进程身份。如果容器拥有足够权限去调用与进程身份相关的系统调用（例如 [`setuid(2)`](https://man7.org/linux/man-pages/man2/setuid.2.html)、[`setgid(2)`](https://man7.org/linux/man-pages/man2/setgid.2.html) 或 [`setgroups(2)`](https://man7.org/linux/man-pages/man2/setgroups.2.html) 等），容器进程就可以改变自己的身份。因此*实际的*进程身份是动态的。

## `Strict` 策略需要较新的 CRI 版本

实际上，CRI runtime（例如 containerd、CRI-O）在计算要附加到容器上的补充组 ID 这件事上扮演核心角色。因此，`SupplementalGroupsPolicy=Strict` 需要一个支持该特性的 CRI runtime（`SupplementalGroupsPolicy: Merge` 可以在不支持该特性的 CRI runtime 上工作，因为该策略完全向后兼容）。

以下是一些支持该特性的 CRI runtime，以及你需要运行的版本：

- containerd：v2.0 或更高
- CRI-O：v1.31 或更高

另外，你可以从 Node 的 `.status.features.supplementalGroupsPolicy` 字段看到该特性是否被支持。

```
apiVersion: v1
kind: Node
...
status:
  features:
    supplementalGroupsPolicy: true
```

## Beta 中引入的行为变更

在 alpha 版本中，当一个设置了 `supplementalGroupsPolicy: Strict` 的 Pod 被调度到不支持该特性的节点（即 `.status.features.supplementalGroupsPolicy=false`）时，该 Pod 的补充组策略会静默回退到 `Merge`。

在 v1.33 中，进入 beta 后会更严格地执行该策略：kubelet 会拒绝那些所在节点无法保证指定策略的 Pod。如果你的 Pod 被拒绝，你会看到 `reason=SupplementalGroupsPolicyNotSupported` 的警告事件，如下所示：

```
apiVersion: v1
kind: Event
...
type: Warning
reason: SupplementalGroupsPolicyNotSupported
message: "SupplementalGroupsPolicy=Strict is not supported in this node"
involvedObject:
  apiVersion: v1
  kind: Pod
  ...
```

## 升级注意事项

如果你已经在使用该特性，尤其是 `supplementalGroupsPolicy: Strict` 策略，我们假定你集群的 CRI runtime 已经支持该特性。这种情况下，你无需担心上面描述的 Pod 被拒绝的问题。

不过，如果你的集群：

- 使用了 `supplementalGroupsPolicy: Strict` 策略，但是
- 其 CRI runtime 尚不支持该特性（即 `.status.features.supplementalGroupsPolicy=false`），

那么你在升级集群时需要为这些行为变更（Pod 被拒绝）做好准备。

我们建议了几种避免意外 Pod 拒绝的方法：

- 与 Kubernetes 一起升级集群的 CRI runtime，或者在升级之前先升级 CRI runtime
- 给你的节点打上标签，说明其 CRI runtime 是否支持该特性，同时给使用 `Strict` 策略的 Pod 加上标签选择器以选择这类节点（不过这种情况下，你需要监控 `Pending` 状态的 Pod 数量，而不是关注 Pod 被拒绝）

## 参与其中

该特性由 [SIG Node](https://github.com/kubernetes/community/tree/master/sig-node) 社区推动。欢迎加入我们，与社区建立联系，分享你关于上述特性以及更广泛话题的想法与反馈。我们期待听到你的声音！

## 如何进一步了解？

- [为 Pod 或容器配置 Security Context](/docs/tasks/configure-pod-container/security-context/)：`supplementalGroupsPolicy` 的更多细节
- [KEP-3619: Fine-grained SupplementalGroups control](https://github.com/kubernetes/enhancements/issues/3619)

## 总结

- 这个特性的价值一半在安全、一半在审计：`Strict` 让「进程最终拿到哪些 GID」变成 manifest 里可穷举的集合，准入策略与合规检查才第一次能对补充组下判断。
- 默认值仍是 `Merge`，升级不会改变现有 Pod 的行为；真正的风险来自那些显式设置了 `Strict` 的 Pod，它们所在的节点可能根本没有能力兑现。
- beta 里最该记住的变化是「不再静默回退」：从 alpha 的「悄悄降级」变成「直接拒绝 Pod」，前者是安全漏洞，后者是可观测的失败，但要提前用标签选择器或 CRI 升级来避免 `Pending`。
- `supplementalGroupsPolicy` 只管初始身份，管不了之后：容器如果以高权限调用了 `setuid`/`setgroups`，`.status.containerStatuses[].user.linux` 就只是一个历史快照，不能当作运行时的授权凭证。
- 判断节点是否具备能力，看 `.status.features.supplementalGroupsPolicy`，而不是凭 CRI runtime 的版本号猜。
