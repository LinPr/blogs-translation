# Kubernetes v1.34：从存储卷扩容失败中恢复（GA）

> 原文标题：Kubernetes v1.34: Recovery From Volume Expansion Failure (GA)
> 原文链接：https://kubernetes.io/blog/2025/09/19/kubernetes-v1-34-recover-expansion-failure/
> 发布日期：2025-09-19
> 原文作者：Hemant Kumar (Red Hat)

---

## 核心要点

- 「自动从存储扩容失败中恢复」在 Kubernetes v1.34 转为 **GA**，从提出到成熟用了将近 5 年。
- 扩容写错数字（比如该写 `2TB` 却写了 `20TiB`）不必再找集群管理员：直接把 PVC 的 `spec.resources.requests.storage` 改小即可，只要目标值仍大于 `.status.capacity` 里的原始大小。
- 前提是「扩容到错误尺寸的操作尚未完成」；一旦底层 PV 真的扩到那个尺寸，就再也无法缩回，因为 Kubernetes 不支持缩小 PV。
- 失败的扩容占用的配额会自动退还，PV 最终会被调整成你最后一次指定的尺寸，全程无需管理员介入。
- 新增可观测字段：`pvc.status.allocatedResourceStatus['storage']` 反映扩容阶段（`ControllerResizeInProgress` / `NodeResizePending` / `NodeResizeInProgress`，失败则为 `ControllerResizeInfeasible` / `NodeResizeInfeasible`），`pvc.status.allocatedResources` 反映目标尺寸。
- 扩容错误现在以 `ControllerResizeError` / `NodeResizeError` 条件持久记录在 `pvc.status.conditions` 上，不再像 event 那样转瞬即逝；重试节奏也被放慢，减少对存储系统和 apiserver 的请求量。

## 导读

这是一篇关于「把踩坑成本降下来」的公告。存储扩容一旦手抖多打一个零，在旧版本里需要集群管理员手工介入、改一堆对象状态才能收拾，而 1.34 让用户自己把 PVC 尺寸改回去就行。文章用「10TB 误写成 1000TB」的完整例子走了一遍恢复流程，并解释了为什么这个看似很小的改动，实际上要求把扩容的底层实现几乎重写一遍。最后给出新的状态字段与错误条件，让你能看见扩容卡在哪一步。

---

你在 Kubernetes 里扩容持久卷时打错过字吗？想写 `2TB`，结果写成了 `20TiB`？这个看起来无伤大雅的问题以前相当难修——项目花了将近 5 年才解决。[从存储扩容失败中自动恢复](/docs/concepts/storage/persistent-volumes/#recovering-from-failure-when-expanding-volumes) 已经在 beta 阶段存在了一段时间；随着 v1.34 发布，这项能力正式**转为 GA**。

虽然从失败的扩容中恢复一直可以手工完成，但通常需要集群管理员权限，而且操作繁琐（详见上面链接中的说明）。

那如果你犯了错，并且立刻意识到呢？在 Kubernetes v1.34 中，你可以把 PersistentVolumeClaim（PVC）的请求尺寸调小，只要「扩容到之前请求的尺寸」这件事还没完成，你就能修正请求的尺寸。Kubernetes 会自动把它纠正过来。失败扩容占用的配额会退还给你，关联的 PersistentVolume 会被调整成你最后指定的尺寸。

下面我用一个例子把这套流程走一遍。

## 调小 PVC 尺寸以从失败的扩容中恢复

设想某台数据库服务器的磁盘快满了，你想把 PVC 从原先指定的 `10TB` 扩到 `100TB`——结果打错字，写成了 `1000TB`：

```
kind: PersistentVolumeClaim
apiVersion: v1
metadata:
  name: myclaim
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 1000TB # newly specified size - but incorrect!
```

这时你的磁盘阵列可能已经没空间了，或者云厂商那边的配额已经用尽。总之，假设扩到 `1000TB` 永远不可能成功。

在 Kubernetes v1.34 中，你可以直接改正错误、请求一个新的 PVC 尺寸——它小于写错的那个值，但仍大于实际 PersistentVolume 的原始尺寸即可：

```
kind: PersistentVolumeClaim
apiVersion: v1
metadata:
  name: myclaim
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 100TB # Corrected size; has to be greater than 10TB.
                     # You cannot shrink the volume below its actual size.
```

全程不需要管理员介入。更棒的是，你临时占用的多余 Kubernetes 配额会被自动退还。

这套故障恢复机制有个前提：你给 PVC 指定的新尺寸**必须**仍然高于 `.status.capacity` 中的原始尺寸。由于 Kubernetes 不支持缩小 PV 对象，你永远不能低于 PVC 请求最初分配到的尺寸。

下图是扩容失败与恢复过程里，PVC 状态字段的流转：

{{< figure src="/images/posts/kubernetes/676-kubernetes-v1-34-recover-expansion-failure/01-resize-states.svg" caption="误写成 1000TB 时扩容进入 Infeasible 状态并上报错误条件；把 PVC 改成 100TB 后重新进入扩缩容流程，完成后 allocatedResourceStatus 变为空。" >}}

> 💡 **译注**：为什么「调小 PVC」需要等到 v1.34，而不是在 1.28 加个字段就行？因为 PVC 的 `spec.resources.requests.storage` 在早期实现里被当作**单调递增**的期望值：控制器只会朝「更大」的方向推进，从不回退。要允许下调，就必须让扩容变成一套有状态机的流程——记录目标尺寸、区分「控制面已扩容」与「节点侧待扩容」两个阶段、失败时能回滚配额。这也是文章说「几乎要把扩容实现重写一遍」的原因：表面是一个字段的校验放宽，底下是把整个 workflow 改成可恢复的。

## 扩容的错误处理与可观测性改进

实现这个看似不大的改动，也要求我们几乎完全重做 Kubernetes 内部扩容的运作方式。PVC 对象上新增了一些 API 字段，你可以监控它们来观察扩容进度。

### 更清晰的「扩容进行中」可观测性

你可以查询 PVC 的 `.status.allocatedResourceStatus['storage']` 来监控扩容操作的进度。对典型的块设备卷，它应当在 `ControllerResizeInProgress`、`NodeResizePending` 和 `NodeResizeInProgress` 之间流转，并在扩容完成后变为 nil 或空。

如果因某种原因，扩容到请求的尺寸不可行，它应当相应地处于 `ControllerResizeInfeasible` 或 `NodeResizeInfeasible` 这类状态。

你也可以通过观察 `pvc.status.allocatedResources` 来了解 Kubernetes 正在朝哪个尺寸努力。

### 改进的错误处理与上报

Kubernetes 现在会以更低的频率重试失败的扩容，因此对存储系统和对 Kubernetes apiserver 的请求都会更少。

扩容过程中观察到的错误现在会作为 PVC 对象上的 condition 上报，并且会持久存在，不像 event 那样转瞬即逝。当扩容失败时，Kubernetes 会把错误键 `ControllerResizeError` 或 `NodeResizeError` 填充进 `pvc.status.conditions`。

### 修复了扩缩容流程中长期存在的 bug

这个特性也让我们得以修复扩容流程中长期存在的 bug，比如 [Kubernetes issue #115294](https://github.com/kubernetes/kubernetes/issues/115294)。如果你发现哪里不对劲，请把 bug 报到 [https://github.com/kubernetes/kubernetes/issues](https://github.com/kubernetes/kubernetes/issues/new/choose)，并附上复现问题的详细信息。

这个特性从立项走到 GA 的过程颇具挑战，如果没有 [@msau42](https://github.com/msau42)、[@jsafrane](https://github.com/jsafrane) 和 [@xing-yang](https://github.com/xing-yang) 的反馈，它不可能走到 GA。

参与这项工作的所有贡献者也感谢 [@thockin](https://github.com/thockin) 和 [@liggitt](https://github.com/liggitt) 在历次 Kubernetes contributor summit 上提出的意见。

---

## 总结

- **能用，但有硬边界**：下调 PVC 尺寸只在「扩容尚未完成」时有意义；`ControllerResizeInfeasible` 这类状态是你唯一能安全回退的窗口，一旦底层卷真的变大，就只能靠迁移数据重建卷。
- **新尺寸的下界是 `.status.capacity`**：很多人会误以为可以改回历史申请值，实际上下界是 PV 当前真实容量——缩容在 Kubernetes 里依然不存在。
- **配额会跟着回滚**：误写的大尺寸会临时占掉 ResourceQuota，恢复后这部分额度自动归还，不需要单独去改 quota 对象。
- **排障请先看 status 而不是 event**：`allocatedResourceStatus['storage']` 告诉你卡在控制器侧还是节点侧，`conditions` 里的 `ControllerResizeError` / `NodeResizeError` 则给出持久的失败原因。
- **重试变慢是有意为之**：如果你习惯了「失败后立刻重试」，升级后会感觉节奏拖慢，这是为了减轻存储系统与 apiserver 的重复压力。
