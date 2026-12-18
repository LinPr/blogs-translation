# Kubernetes v1.31：PersistentVolume 的 Last Phase Transition Time 晋级 GA

> 原文标题：Kubernetes v1.31: PersistentVolume Last Phase Transition Time Moves to GA
> 原文链接：https://kubernetes.io/blog/2024/08/14/last-phase-transition-time-ga/
> 发布日期：2024-08-14
> 原文作者：Roman Bednář (Red Hat)

---

## 核心要点

- PersistentVolume 的 `.status.lastTransitionTime` 字段在 Kubernetes v1.31 晋级 **GA**，它是卷最近一次相位切换的时间戳。
- 该特性在 v1.28 以 alpha 引入，v1.31 起可以假定**每个** PV 对象都带这个字段。
- 字段值会在 PV 每次相位切换（`Pending`、`Bound`、`Released`）时被覆写为当前时间，由 API server 的更新策略自动填充。
- 取值不是立刻补齐的：升级到 v1.31 后，要等某个 PV **第一次**真正切换相位时，它的时间戳才会被填上；升级前就存在的旧 PV 该字段为空。
- 用户可以手工写这个字段，但下一次相位切换时会被覆盖——它是观测结果，不是期望状态。
- 实际用途是回答「这个卷是什么时候变成现在这个状态的」，用于排查卡在 `Released` 的卷、统计供给/释放耗时。

## 导读

在 v1.31 之前，想知道一个 PersistentVolume 处于当前相位多久了，只能靠猜：PV 的 `status.phase` 有值，但没有时间戳说明它是什么时候进入这个相位的。这让「卷卡在 Released 多久了」「绑定花了多长时间」这类问题无法用现成字段回答。`lastTransitionTime` 补上了这一格，且在 v1.31 正式 GA。这篇文章很短，讲清字段的语义、填充时机，以及升级后为什么不会立刻对所有 PV 生效。

---

在此宣布：PersistentVolume 的 `lastTransitionTime` 状态字段在 Kubernetes v1.31 中正式可用（General Availability，GA）！

Kubernetes SIG Storage 团队很高兴地宣布，「PersistentVolumeLastPhaseTransitionTime」这一特性在 Kubernetes v1.28 中以 alpha 形式引入，如今已达到 GA 状态，正式成为 Kubernetes v1.31 发行版的一部分。这项增强帮助 Kubernetes 用户了解一个 [PersistentVolume](https://kubernetes.io/docs/concepts/storage/persistent-volumes/) 是在何时于不同相位之间切换的，从而支持更高效、更有依据的资源管理。

对于 v1.31 集群，你现在可以假定每个 PersistentVolume 对象都带有 `.status.lastTransitionTime` 字段，其中保存着该卷最近一次切换相位的时间戳。这一变化不是立即生效的：新字段会在某个 PersistentVolume 被更新、并在升级到 Kubernetes v1.31 之后**首次**发生相位切换（`Pending`、`Bound` 或 `Released`）时被填充。

## 变更了什么？

更新 PersistentVolume 对象的 API 策略已经修改：每当 PersistentVolume 切换相位，就用当前时间戳填充 `.status.lastTransitionTime` 字段。如有需要，用户也可以手工设置该字段，但当 PersistentVolume 再次切换相位时，它会被覆盖。

下图展示了 PV 的相位流转以及每一步写入的时间戳：

![每次相位变化时，API server 把当前时间写入 .status.lastTransitionTime；因此这个字段记录的是「最近一次变化」，而不是「创建时间」。](/images/posts/kubernetes/592-last-phase-transition-time-ga/01-phase-transitions.svg)

> 💡 **译注**：为什么升级后不能给所有存量 PV 一次性补上时间戳？因为「上一次相位切换发生在何时」这个信息在旧数据里根本不存在——补任何值都是编造。Kubernetes 选择让字段保持为空，直到该卷下一次真实发生相位切换。这意味着升级后如果你立刻去查一个挂了几个月没动过的 PV，会得到空值，这不是 bug。要判断「这个卷在当前相位待了多久」，需要同时处理「字段为空」这种情况。

更多细节请阅读 Kubernetes 文档中的[相位切换时间戳](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#phase-transition-timestamp)一节。你也可以阅读此前那篇[博客文章](https://kubernetes.io/blog/2023/10/23/persistent-volume-last-phase-transition-time)，它宣布了该特性在 v1.28 中以 alpha 形式引入。

如需提供反馈，请加入我们的 [Kubernetes Storage 特别兴趣小组](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG），或参与我们的[公共 Slack 频道](https://app.slack.com/client/T09NY5SBT/C09QZFCE5)中的讨论。

---

## 总结

- **字段语义是「最近一次切换」而非「创建时间」**：名字里的 last 很关键，它回答的是「这个卷什么时候进入当前相位」，不是「这个卷存在多久了」。要算总寿命得用 `metadata.creationTimestamp`。
- **升级不等于立刻生效**：存量 PV 的字段为空，直到它们各自下一次发生真实的相位切换。任何依赖该字段的巡检脚本、报表、告警都必须先处理空值，否则升级后第一轮就会拿到一堆空时间。
- **写入方是 API server，用户可读可写但会被覆盖**：所谓「用户可手工设置」只是接口允许，不代表这是推荐用法；把它当成只读的观测字段更安全。
- **三个相位才是重点**：`Pending`（已创建、等待供给或绑定）、`Bound`（已绑定到 PVC）、`Released`（PVC 已删除，卷待回收）。想定位「卷泄漏」类问题，看 `Released` 的时间戳往往比看事件更直接。
- **一句话**：这是一个小而实用的可观测性补丁，价值不在字段本身，而在于让「卷在某个状态里待了多久」第一次可以被查询而不是被推测。
