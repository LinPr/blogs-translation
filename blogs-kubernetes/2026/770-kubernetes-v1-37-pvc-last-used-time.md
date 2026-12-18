# Kubernetes v1.37：追踪 PersistentVolumeClaim 最后一次被使用的时间（Beta）

> 原文标题：Kubernetes v1.37: Tracking When a PersistentVolumeClaim Was Last Used (Beta)
> 原文链接：https://kubernetes.io/blog/2026/09/21/kubernetes-v1-37-pvc-last-used-time/
> 发布日期：2026-09-21
> 原文作者：Roman Bednář (Red Hat)

---

## 核心要点

- `PersistentVolumeClaimUnusedSinceTime` 特性门控在 v1.37 晋升 Beta 并**默认开启**，每个 PVC 都会自动获得一个由 PVC protection controller 管理的 `Unused` 条件。
- 条件只有两种取值：没有任何非终态 Pod 引用该 PVC 时为 `Unused=True`（reason `NoPodsUsingPVC`）；至少有一个 running 或 pending 的 Pod 引用时为 `Unused=False`（reason `PodUsingPVC`）。
- 已结束的 Pod（`Succeeded` / `Failed`）不再算占用，`restartPolicy: Never` 的批处理 Job 跑完后 PVC 会正常变回 `Unused=True`；但**不可调度的 pending Pod 也算占用**——使用意图就足够。
- 复用条件自带的 `lastTransitionTime` 即可知道 PVC 从何时开始闲置，不再需要自己维护计时器。
- 配合 `jq` 一行命令就能列出全集群闲置超过 30 天的 PVC，用来定位孤儿卷、压低云存储成本。
- v1.36 是 Alpha（需手动开门控），v1.37 的 Beta 版本默认开启且补齐了端到端测试覆盖。

## 导读

Kubernetes 不会在 Pod 删除时自动删除 PVC——这是为了防数据丢失，但代价是集群里会慢慢堆积一批没人用的孤儿卷，静默吃存储、抬高云账单。在 v1.37 之前，判断一个 PV 是否闲置很容易，判断一个 PVC 是否还有人用却要跨 Pod、PV、PVC 做时间窗口内的对账，管理员往往得自己写监控 pipeline 或脚本。`PersistentVolumeClaimUnusedSinceTime` 把答案直接放进了 PVC 的 `.status.conditions`：一个 `Unused` 条件，加上标准的 `lastTransitionTime`，就同时回答了「有没有人在用」和「闲置多久了」。条件的语义边界（哪些 Pod 算占用、哪些不算）、与 Alpha 的差别、可直接照跑的验证步骤，以及那条找出闲置 30 天以上 PVC 的查询命令，都在正文里。

---

Kubernetes v1.37 把 `PersistentVolumeClaimUnusedSinceTime` 特性门控晋升为 Beta（默认开启）。有了这个特性，PersistentVolumeClaim（PVC）保护控制器会给每个 PVC 添加一个 `Unused` 条件，告诉你当前是否有运行中的 Pod 引用它——不需要任何自定义工具，也不需要交叉比对。

PVC 条件的 API 定义见 [PersistentVolumeClaim API reference](https://kubernetes.io/docs/reference/kubernetes-api/core/persistent-volume-claim-v1/#PersistentVolumeClaimCondition)。下面介绍 `Unused` 条件如何工作、以及怎么使用它。

## 为什么要追踪 PVC 使用情况？

在大型 Kubernetes 集群里，用户创建 PVC、随后删除相关 Pod 却不清理存储是很常见的，因为 Kubernetes 不会在 Pod 被移除时自动删除 PVC（以避免意外的数据丢失）。随着时间推移，这些*孤儿* PVC 会不断累积，静默占用存储容量，推高云成本。

在 Kubernetes v1.37 之前，识别一个未被使用的 PersistentVolume 很容易，但判断一个 PVC 是否仍在使用要难得多。这需要在可能很长的时间窗口内交叉比对 Pod、PersistentVolume 和 PVC。管理员常常退回到自定义的监控 pipeline 或脚本，去回答一个看似简单的问题：*「到底有没有东西在用这个卷？」*

`PersistentVolumeClaimUnusedSinceTime` 特性把答案原生地放进了 PVC 状态。特性一旦启用，每个 PVC 都会获得一个由 PVC protection controller 管理的 `Unused` 条件。

### 用户故事

- **存储管理员**：「我想知道集群里哪些 PVC 没有被任何 Pod 使用，这样我就能安全地识别孤儿卷并安排删除。」
- **DevOps 工程师**：「我想列出 `Unused` 条件为 `True` 的 PVC，以便在开发环境中自动执行清理。」

## 它是怎么工作的？

PVC protection controller 本来就在 watch Pod，以实现 [storage object in use protection](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#storage-object-in-use-protection)，现在它同时负责管理 PVC 上新增的 `Unused` 条件。

条件的行为如下：

| 场景 | 条件状态 | Reason |
| --- | --- | --- |
| 没有任何非终态 Pod 引用该 PVC | `Unused=True` | `NoPodsUsingPVC` |
| 至少有一个 running 或 pending 的 Pod 引用该 PVC | `Unused=False` | `PodUsingPVC` |

几个值得注意的细节：

- **已终止的 Pod 不算占用**：一个已完成（phase 为 `Succeeded` 或 `Failed`）的 Pod 不会让 PVC 继续保持「使用中」。这意味着 `restartPolicy: Never` 的批处理 Job 跑完之后，PVC 会变成 `Unused=True`。
- **Pending 的 Pod 算占用**：即使是一个不可调度的 Pod（例如 node selector 不可能满足的 Pod），也仍然算在使用该 PVC。使用这个卷的意图就足够了。
- **多个 Pod 的情况**：如果多个 Pod 引用同一个 PVC，只有在**最后**一个非终态 Pod 被移除或终止之后，条件才会转为 `Unused=True`。

### 用 `lastTransitionTime` 找出 PVC 何时开始空闲

和每个 Kubernetes 条件一样，`Unused` 条件带有标准的 `lastTransitionTime` 字段。这意味着你白拿一个有用的副产品：当条件从 `False` 转为 `True` 时，`lastTransitionTime` 精确记录了 PVC 开始空闲的时刻。你可以用这个时间戳回答*「这个 PVC 闲置多久了？」*这类问题——例如找出闲置超过 30 天的 PVC（见下文「在全集群范围内查找未被使用的 PVC」）。

> 💡 **译注**：这条「白拿」的时间戳，正是把 PVC 闲置检测从「状态」升级成「可执行的清理策略」的关键。只有一个布尔式的「有没有人用」，你没法区分「刚回收的卷」和「忘了三年的卷」，一视同仁地删就会误伤；有了 `lastTransitionTime`，清理动作才能设一个安全的宽限期（比如 30 天），并把决策留给运维而不是控制器。这也是为什么这个 KEP 的命名里带的是 `UnusedSinceTime` 而不是 `Unused`。

![两个状态之间只有一条翻越条件：只要还有 running 或 pending 的 Pod 引用就停在 False，最后一个非终态 Pod 消失才翻成 True，并在此刻刷新 lastTransitionTime——闲置时长从这里算起。](/images/posts/kubernetes/770-kubernetes-v1-37-pvc-last-used-time/01-condition-state.svg)

## 从 Alpha 到 Beta 有什么变化？

Kubernetes v1.36 将该特性作为 Alpha 引入，当时你必须显式启用 `PersistentVolumeClaimUnusedSinceTime` 特性门控。v1.37 的 Beta 版本默认启用了该门控，并且特性有了完整的端到端测试覆盖。

## 怎么用

由于该特性在 Kubernetes v1.37 中是 Beta 且默认开启，`Unused` 条件会自动出现在 PVC 上。下面是一段可以照着走的演练：

1. 创建一个 PVC：

   ```
   apiVersion: v1
   kind: PersistentVolumeClaim
   metadata:
     name: my-data
   spec:
     accessModes:
     - ReadWriteOnce
     resources:
       requests:
         storage: 1Gi
   ```
2. 稍等片刻，查看 PVC 条件：

   ```
   kubectl get pvc my-data -o jsonpath='{.status.conditions[*]}' | jq .
   ```

   你应该看到一个 `Unused` 条件，status 为 `True`、reason 为 `NoPodsUsingPVC`：

   ```
   {
     "lastProbeTime": null,
     "lastTransitionTime": "2026-09-14T12:03:11Z",
     "message": "No pods are currently referencing this PVC",
     "reason": "NoPodsUsingPVC",
     "status": "True",
     "type": "Unused"
   }
   ```
3. 创建一个使用该 PVC 的 Pod：

   ```
   apiVersion: v1
   kind: Pod
   metadata:
     name: my-app
   spec:
     containers:
     - name: app
       image: busybox
       command: ["sleep", "3600"]
       volumeMounts:
       - name: data
         mountPath: /data
     volumes:
     - name: data
       persistentVolumeClaim:
         claimName: my-data
   ```
4. 再次检查条件——现在应该显示 `Unused=False`：

   ```
   kubectl get pvc my-data -o jsonpath='{.status.conditions[?(@.type=="Unused")].status}'
   ```

   输出：

   ```
   False
   ```
5. 删除 Pod，等待条件转回 `Unused=True`：

   ```
   kubectl delete pod my-app
   kubectl get pvc my-data -o jsonpath='{.status.conditions[?(@.type=="Unused")]}'
   ```

   条件应再次显示 `Unused=True`，reason 为 `NoPodsUsingPVC`。

### 在全集群范围内查找未被使用的 PVC

要列出所有闲置超过 30 天的 PVC，可以用类似这样的命令：

#### 注意：

该命令使用了 [`jq`](https://jqlang.org/)，一个命令行 JSON 处理器。

```
kubectl get pvc -A -o json | jq -r '
  .items[]
  | select(.status.conditions[]? | select(.type=="Unused" and .status=="True"))
  | select(
      (.status.conditions[] | select(.type=="Unused") | .lastTransitionTime) as $t
      | (now - ($t | fromdateiso8601)) > (30 * 86400)
    )
  | "\(.metadata.namespace)/\(.metadata.name) unused since \(.status.conditions[] | select(.type=="Unused") | .lastTransitionTime)"
'
```

## 接下来呢？

取决于反馈和采用情况，Kubernetes 项目计划在未来的版本中把该特性晋升为 General Availability（GA）。如果你对该特性有反馈，请在 [kubernetes/kubernetes](https://github.com/kubernetes/kubernetes) 仓库中开 issue。

想进一步了解该增强，请参阅 [KEP-5541: PersistentVolumeClaim last used time](https://www.kubernetes.dev/resources/keps/5541/)。

## 参与进来

Kubernetes 项目始终欢迎新的贡献者。如果你想参与，欢迎加入 [SIG Storage](https://www.kubernetes.dev/community/community-groups/sigs/storage/)。

如果想分享反馈，可以在我们的[公开 Slack 频道](https://kubernetes.slack.com/messages/sig-storage)留言（需要邀请的话访问 <https://slack.k8s.io/>）。

特别感谢参与该特性设计与实现的贡献者（按字母顺序）：

- Arvind Parekh ([ArvindParekh](https://github.com/ArvindParekh))
- Hemant Kumar ([gnufied](https://github.com/gnufied))
- Jan Šafránek ([jsafrane](https://github.com/jsafrane))
- Kevin Hannon ([kannon92](https://github.com/kannon92))
- Roman Bednář ([RomanBednar](https://github.com/RomanBednar))

---

## 总结

- **答案现在写在 PVC 自己身上。** `.status.conditions` 里的 `Unused` 条件替代了跨 Pod / PV / PVC 的手工对账，`kubectl get pvc` 就能看到。
- **「占用」的口径比直觉更宽也更窄。** pending（含不可调度）Pod 算占用，已 `Succeeded` / `Failed` 的 Pod 不算——判断清理时机时这两条最容易反。
- **`lastTransitionTime` 才是真正的价值点。** 只在 `Unused=True` 时读它，得到的是 PVC 开始闲置的时刻；清理脚本应当基于这个时间戳设宽限期，而不是看到 `Unused=True` 就删。
- **默认开启意味着不需要做任何事。** Beta 版门控默认打开、端到端测试已补齐，v1.36 需要手动开的 Alpha 门控在 v1.37 可以直接省掉。
- **它只报告，不清理。** 该特性不会删除任何 PVC，也不会阻止 PVC 被删除；删除决策仍由运维或自定义控制器承担——这也是它不破坏「PVC 不随 Pod 自动删除」这条既有保护的原因。
