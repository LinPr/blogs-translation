# Kubernetes 中的 PersistentVolume 最后阶段转换时间

> 原文标题：PersistentVolume Last Phase Transition Time in Kubernetes
> 原文链接：https://kubernetes.io/blog/2023/10/23/persistent-volume-last-phase-transition-time/
> 发布日期：2023-10-23
> 原文作者：Roman Bednář (Red Hat)

---

## 核心要点

- Kubernetes v1.28 引入 alpha 特性，为 PV 的 `.status` 新增 `lastPhaseTransitionTime` 字段，用于记录 PV 上一次发生阶段变更的时间点。
- 该特性由 `PersistentVolumeLastPhaseTransitionTime` 特性门控制，默认关闭，需要在 `kube-apiserver` 与 `kube-controller-manager` 上同时启用。
- 字段只在 PV 被更新、且阶段真正发生变更时写入：`Pending` → `Bound`、`Bound` → `Released` 等每一次转换都会被记录；新建 PV 进入 `Pending` 时同样会记录。
- 两个直接用途：按 `Released` 停留时长执行保留策略（例如删除已释放一周的 PV），以及用异常长的 `Pending` 时长发现存储 provisioner 的问题。
- 启用特性门不会回溯历史数据，已有 PV 要等到下一次阶段变更才会有该字段值。
- 按官方规划，该字段最早可能在 v1.32 走完 GA，大约对应 2025 年初。

## 导读

存储资源的生命周期一直有个尴尬之处：PV 的 `status.phase` 只告诉你「现在是什么状态」，却不告诉你「在这个状态里待了多久」。管理员想做清理、做告警，只能靠外部脚本自己记录时间戳。v1.28 补上的字段 `lastPhaseTransitionTime` 就是为了补这个缺口：它记录了阶段最后一次变更的时刻，也让「按停留时长做清理」第一次成为能直接查出来的事。读完你会清楚三件事：这个字段不是「最后使用时间」而是「最后状态变更时间」，它默认不开启，以及它不会为存量 PV 补历史值。

---

在最近发布的 Kubernetes v1.28 中，我们（SIG Storage）引入了一个新的 alpha 特性，目标是改进 PersistentVolume（PV）的存储管理，帮助集群管理员更好地洞察 PV 的生命周期。随着 `lastPhaseTransitionTime` 字段被加入 PV 的 status，集群管理员现在可以追踪 PV 上一次转换到不同[阶段](/docs/concepts/storage/persistent-volumes/#phase)的时间，从而实现更高效、更有依据的资源管理。

## 为什么需要新的 PV 字段？

Kubernetes 中的 PersistentVolume 在为集群内运行的工作负载提供存储资源方面扮演着关键角色。然而，要有效地管理这些 PV 并不容易，尤其是在需要判断 PV 上一次在不同阶段之间转换的时间时——这些阶段包括 `Pending`、`Bound`、`Released` 等。管理员经常需要知道一个 PV 最近一次被使用、或最近一次转换到某个阶段的时间；例如，为了实施保留策略、执行清理，或者监控存储健康状况。

过去，Kubernetes 用户在使用 `Delete` 保留策略时曾遭遇数据丢失问题，不得不退回到更安全的 `Retain` 策略。在规划引入 `lastPhaseTransitionTime` 字段这项工作时，我们希望提供一个更通用的解法，能够服务于多种场景，包括基于卷最后使用时间的手动清理，或者基于阶段转换时间生成告警。

> 💡 **译注**：这里的分歧点在于「PV 阶段」本身携带的信息量太少。`Released` 只说明 PVC 已删除、PV 尚未回收，但一个刚释放的 PV 和一个半年前就释放、没人管的 PV 在 `status` 里长得完全一样。没有时间戳，保留策略就只能要么由人肉巡检、要么由外部脚本维护一份影子数据。这也解释了为什么这个字段选择「阶段变更时间」而不是「最后使用时间」：前者是 apiserver 完全掌握的事实，后者需要额外的访问追踪，成本高得多。

## lastPhaseTransitionTime 如何提供帮助

只要你已启用特性门（参见[如何使用](#如何使用)一节），PersistentVolume（PV）的 `.status.lastPhaseTransitionTime` 字段就会在 PV 每次从一个阶段转换到另一个阶段时被更新。无论是 `Pending` 到 `Bound`、`Bound` 到 `Released`，还是任何其他阶段转换，`lastPhaseTransitionTime` 都会被记录。对于新建的 PV，阶段会被设为 `Pending`，`lastPhaseTransitionTime` 同样会被记录。

下图是 PV 的阶段状态机，以及每条边上写入时间戳的时机：

{{< figure src="/images/posts/kubernetes/544-persistent-volume-last-phase-transition-time/01-phase-machine.svg"
    caption="PV 的五个阶段与主要迁移路径：每一次跨阶段迁移（含新建进 Pending、回收后回到 Available）都会刷新 .status.lastPhaseTransitionTime，而停留在同一阶段内的其他更新不会。" >}}

这个特性让集群管理员可以：

1. 实施保留策略

   借助 `lastPhaseTransitionTime`，管理员现在可以追踪 PV 上一次被使用、或转换到 `Released` 阶段的时间。这个信息对于实施保留策略至关重要——比如清理那些已经在 `Released` 阶段停留了特定时长的资源。举例来说，现在写一个脚本或策略、删除所有已在 `Released` 阶段停留一周的 PV，是件很轻松的事。
2. 监控存储健康状况

   通过分析 PV 的阶段转换时间，管理员可以更有效地监控存储健康状况。例如，他们可以找出停留在 `Pending` 阶段时间异常长的 PV，这往往意味着存储 provisioner 存在底层问题。

## 如何使用

`lastPhaseTransitionTime` 字段从 Kubernetes v1.28 起处于 alpha 阶段，因此需要启用 `PersistentVolumeLastPhaseTransitionTime` 特性门。

如果你想在这个特性还处于 alpha 时试用它，需要在 `kube-controller-manager` 和 `kube-apiserver` 上启用该特性门。

使用 `--feature-gates` 命令行参数：

```
--feature-gates="...,PersistentVolumeLastPhaseTransitionTime=true"
```

请记住，启用特性并不会立即生效；新字段会在 PV 被更新、且在阶段之间转换时被填充。管理员随后可以通过 PV 的 status 访问这个新字段，既可以用标准的 Kubernetes API 调用获取，也可以通过 Kubernetes 客户端库获取。

下面是一个用 `kubectl` 命令行工具获取某个特定 PV 的 `lastPhaseTransitionTime` 的例子：

```
kubectl get pv <pv-name> -o jsonpath='{.status.lastPhaseTransitionTime}'
```

> 💡 **译注**：为什么强调「不会立即生效」？特性能否写入这个字段，取决于 apiserver 在**处理 PV 更新请求**时是否带上该字段，而不是一次性的批量回填。因此集群里那些长期停留在 `Bound`、再也不会发生阶段变更的 PV，会一直保持空值——`Released` 时间戳缺失并不等于「没有释放过」，用这个字段做逻辑判断时必须容忍空值，别把 `null` 当成「刚刚转换」。

## 后续展望

这个特性最初是作为 alpha 特性引入的，位于一个默认关闭的特性门之后。在 alpha 阶段，我们（Kubernetes SIG Storage）会收集来自最终用户社区的反馈，并处理发现的问题与改进点。

一旦收到足够的反馈，或者没有收到抱怨，这个特性就可以进入 beta。beta 阶段将让我们进一步验证实现并确保其稳定性。

从该字段晋级到 beta 的那个版本，到该字段晋级到正式可用（GA）的那个版本之间，至少会经历两个 Kubernetes 版本。这意味着该字段最早可能在 Kubernetes 1.32 中正式可用，而 1.32 大概率安排在 2025 年初。

## 参与其中

我们始终欢迎新的贡献者，如果你想参与，可以加入我们的 [Kubernetes Storage Special-Interest-Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。

如果你想分享反馈，可以在我们的[公开 Slack 频道](https://app.slack.com/client/T09NY5SBT/C09QZFCE5)上提出。如果你还没有加入那个 Slack 工作区，可以访问 <https://slack.k8s.io/> 获取邀请。

特别感谢所有提供了细致评审、分享了宝贵见解、并帮助实现这个特性的贡献者（按字母顺序排列）：

- Han Kang ([logicalhan](https://github.com/logicalhan))
- Jan Šafránek ([jsafrane](https://github.com/jsafrane))
- Jordan Liggitt ([liggitt](https://github.com/liggitt))
- Kiki ([carlory](https://github.com/carlory))
- Michelle Au ([msau42](https://github.com/msau42))
- Tim Bannister ([sftim](https://github.com/sftim))
- Wojciech Tyczynski ([wojtek-t](https://github.com/wojtek-t))
- Xing Yang ([xing-yang](https://github.com/xing-yang))

---

## 总结

- **它记录的是「状态变更时间」，不是「最后使用时间」**：字段语义严格绑定在 `status.phase` 的迁移上，因此用它实现「闲置多久就删」的策略时，要看的是进入 `Released` 的时间戳，而不是任何读写访问记录。
- **两个旋钮都要开**：只在 apiserver 打开特性门还不够写入、只在 controller-manager 打开也不够，两者都要带 `PersistentVolumeLastPhaseTransitionTime=true`，否则字段会一直是空的。
- **存量 PV 没有历史值**：启用后不回溯，长期 `Bound` 的卷永远拿不到时间戳；基于该字段写的清理脚本必须先处理 `lastPhaseTransitionTime` 缺失的情况，否则可能误删。
- **`Pending` 时长是最便宜的存储健康信号**：`Pending` 长期不迁移通常指向 provisioner 或 `StorageClass` 配置问题，比等到 Pod 一直 `Pending` 才发现要早得多。
- **GA 时间表要按「至少两个版本」来算**：v1.28 alpha，最早 v1.32 GA（约 2025 年初），中间不要在生产环境的核心回收流程里依赖一个 alpha 字段。
