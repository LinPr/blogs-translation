# Kubernetes 1.20：更精细地控制卷权限变更

> 原文标题：Kubernetes 1.20: Granular Control of Volume Permission Changes
> 原文链接：https://kubernetes.io/blog/2020/12/14/kubernetes-release-1.20-fsgroupchangepolicy-fsgrouppolicy/
> 发布日期：2020-12-14
> 原文作者：Hemant Kumar（Red Hat）、Christian Huffman（Red Hat）

---

## 核心要点

- Kubernetes 1.20 带来两个相关的 beta 特性，让集群管理员和用户都能控制卷挂载时的权限修改行为：Pod 上的 `fsGroupChangePolicy` 与 CSIDriver 上的 `.spec.fsGroupPolicy`。
- `fsGroupChangePolicy: OnRootMismatch` 让 kubelet 在卷根目录权限已经符合 `fsGroup` 时跳过整个递归 `chown()`/`chmod()`，对「大卷 + 大量小文件」的场景可以显著缩短 Pod 启动时间（对应 issue #69699）。
- `CSIDriver.spec.fsGroupPolicy` 有三个取值：`ReadWriteOnceWithFSType`（默认，等价于旧行为）、`File`（总是修改）、`None`（从不修改），由驱动显式声明自己的卷是否需要这套权限修改。
- 配置成本极低：只需在 CSIDriver 的 `.spec` 里加一个字段，之后挂载的卷自动沿用该策略，不需要额外部署任何组件。
- 这两个特性计划根据反馈与采用情况，在 1.21 或 1.22 推到 GA。

## 导读

`fsGroup` 是 Kubernetes 里「看起来只是一个数字、实际会显著影响 Pod 启动时间」的字段：只要设了它，kubelet 就会在每次挂载时递归修改卷内所有文件的属组和权限，卷越大、文件越多，等待越久。1.20 的两个 beta 特性分别从两端收紧这个行为——Pod 侧可以选择「根目录权限对就跳过」，驱动侧可以声明「这个卷根本不需要改」。文章解释了递归修改为什么会成为问题、`OnRootMismatch` 的判断依据，以及为什么 CSI 驱动必须自己声明策略而不是让 kubelet 猜。读完你会知道在什么存储类型上该用哪个取值。

---

Kubernetes 1.20 带来了两个重要的 beta 特性，让 Kubernetes 管理员和用户都能更恰当地控制卷在 Pod 内挂载时权限是如何被应用的。

### 允许用户跳过挂载时的递归权限变更

传统上，如果你的 Pod 以非 root 用户运行（[你应该这样做](https://twitter.com/thockin/status/1333892204490735617)），就必须在 Pod 的 security context 里指定 `fsGroup`，这样卷才能被 Pod 读写。这一要求[在这里](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/)有更详细的说明。

但设置 `fsGroup` 有一个副作用：每次挂载卷时，Kubernetes 必须递归地对卷内所有文件和目录执行 `chown()` 和 `chmod()`——下文提到的少数例外除外。即使卷的属组已经与请求的 `fsGroup` 一致，这个过程依然会发生；对于文件很多的大卷，这个开销可能相当大，导致 Pod 启动耗时很长。这个场景[长期是一个已知问题](https://github.com/kubernetes/kubernetes/issues/69699)，而在 Kubernetes 1.20 中，我们提供了开关：如果卷已经具有正确的权限，可以选择不做递归的权限变更。

在配置 Pod 的 security context 时，把 `fsGroupChangePolicy` 设为 "OnRootMismatch"，这样如果卷的根目录已经具有正确的权限，就可以跳过递归权限变更。Kubernetes 会确保第一次应用权限时，顶层目录的权限是最后被修改的。

```
securityContext:
  runAsUser: 1000
  runAsGroup: 3000
  fsGroup: 2000
  fsGroupChangePolicy: "OnRootMismatch"
```

你可以在[为 Pod 配置卷权限与属主变更策略](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/#configure-volume-permission-and-ownership-change-policy-for-pods)中了解更多。

> 💡 **译注**：为什么判断依据是「根目录」而不是「扫一遍所有文件」？因为递归检查本身就要遍历整棵树，那和在遍历时顺手 `chown` 一遍的开销处在同一量级，等于没有省。而「根目录权限正确」是一个足够便宜的代理信号：卷在第一次被正确初始化之后，其顶层目录的属组就是 `fsGroup`，此时再全量改一遍通常是无功而返。原文特意提到 kubelet 会保证顶层目录「最后」被修改，正是为了让这个信号可信——如果某次中途失败，根目录权限还没更新，下次挂载就会重新完整执行一遍，不会漏改。

### 允许 CSI 驱动声明支持基于 fsGroup 的权限

尽管上一节暗示了「只要 Pod 有 `fsGroup`，Kubernetes *总是*会递归修改卷的权限」，但这并不严格成立。对某些多写者（multi-writer）类型的卷，例如 NFS 或 Gluster，即使 Pod 设了 `fsGroup`，集群也不会执行递归权限变更。其他卷类型甚至可能根本不支持 `chown()`/`chmod()`，因为这些操作依赖 Unix 风格的权限控制原语。

那么，我们怎么知道什么时候该应用递归权限变更、什么时候不该呢？对于 in-tree 存储驱动，这相对简单。但对于 [CSI](https://kubernetes-csi.github.io/docs/introduction.html#introduction) 驱动——它们可能横跨众多平台和存储类型——这个问题就更棘手了。

以前，每当一个 CSI 卷被挂载到 Pod 上，Kubernetes 都会尝试自动判断是否应修改权限和属主。这些方法并不精确，并且正如我们已经提到的，可能依存储类型的不同而引发问题。

CSIDriver 自定义资源现在有了 `.spec.fsGroupPolicy` 字段，允许存储驱动显式地选择加入或退出这些递归修改。通过让 CSI 驱动为后端卷指定策略，Kubernetes 可以避免无谓的修改尝试。这项优化有助于缩短卷挂载时间，也能减少那些「本来就不可能成功」的修改所导致的误报错误。

{{< figure src="/images/posts/kubernetes/362-kubernetes-release-1.20-fsgroupchangepolicy-fsgrouppolicy/01-two-knobs.svg"
    caption="控制卷权限修改的两个开关：Pod 侧的 fsGroupChangePolicy 决定这次挂载要不要跳过修改，CSIDriver 侧的 fsGroupPolicy 声明这类卷需不需要修改。" >}}

#### CSIDriver FSGroupPolicy API

截至 Kubernetes 1.20，有三个 FSGroupPolicy 取值可用，未来版本还计划增加更多。

- **ReadWriteOnceWithFSType** —— 这是默认策略，在没有定义 `fsGroupPolicy` 时应用；它保持了之前 Kubernetes 版本的行为。每个卷在挂载时都会被检查，以确定是否应递归应用权限。
- **File** —— 无论文件系统类型或 PersistentVolumeClaim 的访问模式如何，总是尝试应用权限修改。
- **None** —— 从不应用权限修改。

#### 我该怎么用？

唯一需要做的配置，就是在 CSIDriver 的 `.spec` 里定义 `fsGroupPolicy`。一旦该字段定义好，之后挂载的任何卷都会自动使用所定义的策略。不需要额外的部署！

#### 接下来是什么？

根据反馈和采用情况，Kubernetes 团队计划在 1.21 或 1.22 中把这些实现推到 GA。

> 💡 **译注**：为什么必须由驱动声明，而不是让 kubelet 继续「猜」？因为判断一个卷是否支持 `chown`/`chmod`、是否天然对所有写入者可见，需要存储后端的语义知识，而这份知识只有驱动作者掌握。kubelet 在挂载点看到的只是一个文件系统，NFS 和本地 ext4 在 `stat` 层面看不出本质差异，但前者改权限往往无效甚至报错。把这份声明权上移到 CSIDriver，本质上是让「谁懂谁声明」，顺带把每次挂载都要做的试探性修改省掉。

### 我怎样才能了解更多？

这个特性在 Kubernetes 项目文档中有更详细的说明：[CSI Driver fsGroup 支持](https://kubernetes-csi.github.io/docs/support-fsgroup.html) 和 [为 Pod 配置卷权限与属主变更策略](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/#configure-volume-permission-and-ownership-change-policy-for-pods)。

### 我该如何参与？

[Kubernetes Slack 的 #csi 频道](https://kubernetes.slack.com/messages/csi)以及任意[标准的 SIG Storage 沟通渠道](https://github.com/kubernetes/community/blob/master/sig-storage/README.md#contact)，都是联系 SIG Storage 和 CSI 团队的好途径。

那些有兴趣参与 CSI 或 Kubernetes 存储系统任何部分的设计与开发的人，欢迎加入 [Kubernetes Storage Special Interest Group（SIG）](https://github.com/kubernetes/community/tree/master/sig-storage)。我们增长很快，永远欢迎新的贡献者。

---

## 总结

- **两个开关，两个层次**：`fsGroupChangePolicy` 在 Pod 的 security context 上，回答「这次挂载能不能跳过递归修改」；`CSIDriver.spec.fsGroupPolicy` 在驱动资源上，回答「这类卷到底需不需要改」。前者是用户/工作负载作者的选择，后者是存储提供方的声明。
- **默认值都是最保守的**：Pod 侧不写就是 `Always`（每次全量递归），驱动侧不写就是 `ReadWriteOnceWithFSType`（挂载时逐个卷判断）。也就是说，不显式配置时，1.20 的行为与之前完全一致，升级本身不会改变现有工作负载的启动耗时。
- **收益集中在特定场景**：`OnRootMismatch` 对「大卷 + 大量小文件」（如含几十万文件的构建缓存卷、模型权重卷）提升最明显；对只有几十个文件的小卷，跳过与否几乎无感，不值得为此调整。
- **`OnRootMismatch` 不是零风险**：它信任「根目录权限正确 ⇒ 子树权限也正确」这个前提。如果有人手工改过卷内某个子目录的属组，或者卷内容是从别处拷贝来的、权限本就不一致，那么跳过会让容器里的进程遇到 `permission denied`。这时应回退到 `Always`。
- **`None` 要慎用**：它适用于 NFS、Gluster 这类多写者卷，或压根不支持 Unix 权限语义的后端；但对普通块存储卷设成 `None`，等于放弃 `fsGroup` 带来的可写性，非 root 容器很可能直接写不进去。
- **配置即生效**：两者都不需要重启组件或额外部署，改 CSIDriver 的 `.spec` 之后新挂载的卷自动按新策略执行——注意「新挂载」，已经在运行的 Pod 不会因此重新挂载。
