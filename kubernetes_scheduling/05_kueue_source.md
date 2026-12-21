# 第 05 讲 · Kueue 源码走读：一个调度器循环里的六步与一张快照

> 源码依据：`kubernetes-sigs/kueue`，`pkg/scheduler/scheduler.go`
> - `schedule()` 主循环 **L394–470**（代码里自带 1–6 步注释，不是我的编号）
> - `nominate()` **L1050**、`nominateWorkload()` **L1085–1117**
> - `pkg/cache/scheduler/snapshot.go`（`Snapshot` 结构 **L58** 起）
>
> 本讲目标：把第 04 讲的对象模型，落到「代码每轮到底做了什么」。

---

## 上一讲的问题

第 04 讲讲了五个对象和两阶段准入，但留下一个核心问题：

> **Kueue 到底怎么判断「配额够不够」？**

答案在 `schedule()` 这个函数里。它有 **60 行左右**，但把整套机制说清了。

---

## 一、六步主循环

![schedule() 的六步](/images/posts/k8s-sched/ch05/01-six-steps.svg)

`pkg/scheduler/scheduler.go:394` 起，代码里自带编号注释。
下面按源码的六步走，每步说清「做什么」和「为什么必须在这一步」。

### 第 1 步：取队头

```go
// 1. Get the heads from the queues, including their desired clusterQueue.
// This operation blocks while the queues are empty.
heads := s.queues.Heads(ctx)
if len(heads) == 0 {
    return wait.KeepGoing
}
```

`Heads()` 返回**每个 ClusterQueue 当前的队头 Workload**。

注意注释里的 **blocks while the queues are empty**——这是个**阻塞调用**：
没有活干时调度器就挂在这儿，不空转。这是为什么 Kueue 空闲时 CPU 几乎为 0。

> 💡 **补充**：`Heads()` 返回的是「每个队列一个」，不是「所有 Workload 排个序」。
> 这个设计直接决定了后面的公平性语义：**Kueue 不是在全局排序，而是每轮给每个队列一个机会**。
> 如果你觉得「为什么我的作业没按优先级全局排序」，就是这个原因——
> 优先级只在**队列内**生效，跨队列靠 quota 和 borrowing 调节。

### 第 2 步：拍快照

```go
// 2. Take a snapshot of the cache and the PreemptionLimits.
snapshot, err := s.cache.Snapshot(ctx, snapshotOpts...)
```

![为什么需要快照](/images/posts/k8s-sched/ch05/02-why-snapshot.svg)

快照是这个调度器最重要的设计。它解决三个问题：

**① 决策自洽**
调度进行中，集群状态在变（别的控制器在创建/删除 Pod）。
如果没有快照，会出现「前半个 Workload 判断够、后半个判断不够」。

**② 可模拟**
快照是一份**只读副本**，所以可以「假装再放一个进去」看会不会超配额。
这就是借用（borrowing）判断的实现方式——**试算**。

**③ 可插拔节点可行性**
看 `snapshot.go:58` 的真实字段：

```go
type Snapshot struct {
    hierarchy.Manager[*ClusterQueueSnapshot, *CohortSnapshot]
    ResourceFlavors          map[kueue.ResourceFlavorReference]*kueue.ResourceFlavor
    InactiveClusterQueueSets sets.Set[kueue.ClusterQueueReference]

    // ShallowSimulator serves KubeSchedulerShallowIntegration.
    ShallowSimulator simulator.SchedulerSimulator
    // DeepSimulator serves the WAS planner, with KubeSchedulerDeepIntegration.
    DeepSimulator       simulator.SchedulerSimulator
    NativeNodeEvaluator simulator.NodeFeasibilityEvaluator
    DRAChecker          *schddra.Checker
```

这暴露了一个**2026 年版本的重要变化**：Kueue 不再自己实现「节点装不装得下」，
而是通过 `ShallowSimulator` / `DeepSimulator` **模拟 kube-scheduler 的判断**。

> 💡 **补充**：这个设计解决了一个长期痛点——Kueue 和 kube-scheduler 对「资源够不够」
> 的理解不一致。比如 Kueue 认为够，但 kube-scheduler 因为节点亲和性、污点、
> 拓扑约束放不下，Pod 就卡住。
>
> 现在 Kueue 可以**调用 kube-scheduler 的 Filter 插件**（shallow）甚至跑一次完整模拟（deep），
> 在准入阶段就排除掉「注定调度不上」的 Workload。
> 这对 GPU 作业特别有用——能避免「配额给了但卡在碎片」。
> 代价是准入变慢，所以它是可选的（看 `KubeSchedulerIntegration` 配置）。

### 第 3 步：提名（nominate）

```go
// 3. Calculate requirements (resource flavors, borrowing) for admitting workloads.
entries, inadmissibleEntries := s.nominate(ctx, heads, snapshot)
```

这一步做的是**试算**：给每个队头算「要用哪个 flavor、够不够、能不能借到」。
不通过的被分到 `inadmissibleEntries`。

`:1050` 的 `nominate()` 遍历所有 heads，对每个调用 `nominateWorkload()`（`L1085`）。

### 第 4 步：建迭代器

```go
// 4. Create iterator which returns ordered entries.
iterator := makeIterator(ctx, entries, s.workloadOrdering, fairsharing.Enabled(s.fairSharing))
```

把通过的 entries 排成**可迭代的顺序**。排序依据是 `workloadOrdering`，
可以按优先级，也可以按公平分享。

### 第 5 步：逐个准入

```go
// 5. Admit entries, ensuring that no more than one workload gets
// admitted by a cohort (if borrowing).
for iterator.hasNext() {
    e := iterator.pop()
    s.processEntry(ctx, e, snapshot, preemptedWorkloads, skippedPreemptions)
    refill.afterEntryProcessed(ctx, e)
}
```

**注释里那句是关键**：

> ensuring that no more than one workload gets admitted by a cohort (if borrowing)

为什么要这么限制？因为借用是共享的，如果同时给多个队列放行，
它们会各自认为「有额度可借」，结果**加起来超了**。

所以 Kueue 的策略是：**一个 cohort 一次只放一个**，放完再看下一个。
这个顺序由 `refill` 机制处理（`newRefillPass`）。

> 💡 **补充**：这是典型的「避免并发超额」模式，跟数据库的
> 「先锁再检查再更新」是同一思路，只是这里用串行化代替了锁。
> 代价是准入慢：如果一个 cohort 里有 100 个队列，一轮要走 100 次。
> 但相比「超额」导致的抢占和重跑，这个代价是值得的。

### 第 6 步：收尾

```go
// 6. Requeue the heads that were not scheduled.
for i := range entries {
    if s.finishEntry(ctx, log, &entries[i]) {
        result = metrics.AdmissionResultSuccess
    }
}
```

`finishEntry` 对每个 entry：
- 成功的 → 调 API 更新 Workload 状态（`QuotaReserved=true`）
- 失败的 → **放回队列**，并按退避策略延迟重试

最后根据结果返回 `wait.SlowDown`（有失败，慢点转）或 `wait.KeepGoing`（继续）。

---

## 二、`nominateWorkload()`：一段能直接对照排障的代码

这是全讲最实用的部分。`L1085–1117` 是一个 if-else 链，
**每个分支都直接对应一个 `QuotaReservedReason`**——就是第 04 讲那张表。

```go
func (s *Scheduler) nominateWorkload(...) (entry, bool) {
    e := entry{Head: h}
    e.clusterQueueSnapshot = snap.ClusterQueue(h.ClusterQueue)

    if workload.HasRetryChecks(h.Obj) || workload.HasRejectedChecks(h.Obj) {
        e.inadmissibleMsg = "The workload has failed admission checks"
        e.quotaReservedReason = kueue.WorkloadQuotaReservedReasonPendingEvaluation
    } else if snap.InactiveClusterQueueSets.Has(h.ClusterQueue) {
        e.inadmissibleMsg = fmt.Sprintf("ClusterQueue %s is inactive", h.ClusterQueue)
        e.quotaReservedReason = kueue.WorkloadQuotaReservedReasonSuspended
    } else if e.clusterQueueSnapshot == nil {
        e.inadmissibleMsg = fmt.Sprintf("ClusterQueue %s not found", h.ClusterQueue)
        e.quotaReservedReason = kueue.WorkloadQuotaReservedReasonMisconfigured
    } else if err := workload.ValidateAdmissibility(...); err != nil {
        ...
        e.quotaReservedReason = kueue.WorkloadQuotaReservedReasonMisconfigured
    } else if result, err := s.getAssignments(ctx, log, &e.Info, snap); err != nil {
        e.inadmissibleMsg = appendCandidateSearchMessage(err.Error(), result.candidateSearchFailed)
        e.quotaReservedReason = kueue.WorkloadQuotaReservedReasonAssignmentError
    } else {
        e.recordAssignment(result)
        return e, true        // ← 通过
    }
    return e, false           // ← 被拒
}
```

把它翻成排查表：

| 代码里的分支 | `QuotaReserved` reason | 你看到的现象 | 该查什么 |
|---|---|---|---|
| `HasRetryChecks` / `HasRejectedChecks` | `PendingEvaluation` | 卡在检查 | `kubectl get admissioncheck` |
| `InactiveClusterQueueSets` | `Suspended` | 队列被停用 | `ClusterQueue.spec.stopPolicy` |
| `clusterQueueSnapshot == nil` | `Misconfigured` | 队列不存在 | 名字拼写、是否删了 |
| `ValidateAdmissibility` 失败 | `Misconfigured` | 命名空间不匹配 | `ClusterQueue.spec.namespaceSelector` |
| `getAssignments` 失败 | `AssignmentError` | 找不到合适 flavor | `ResourceFlavor` 的 nodeSelector |
| 走 else | （无，成功） | `QuotaReserved=true` | — |

注意一个细节：**`Misconfigured` 出现了两次**，对应两种完全不同的原因
（队列不存在 vs 命名空间不匹配）。所以看到这个 reason 时，
**必须去看 `message` 字段**，不能只看 reason。

> 💡 **补充**：这就是为什么第 04 讲强调「排查要看 `conditions` 里的 message」。
> Kueue 的 reason 是粗分类，message 才是具体原因。
> 一个实用命令：
> `kubectl get workload -A -o jsonpath='{range .items[?(@.status.conditions)]}{.metadata.namespace}/{.metadata.name}{"\t"}{.status.conditions[?(@.type=="QuotaReserved")].reason}{"\t"}{.status.conditions[?(@.type=="QuotaReserved")].message}{"\n"}{end}'`

---

## 三、抢占：发生在哪一步

第 04 讲说「配额不够会触发抢占」，具体在哪？

不在 `nominate` 里。`nominate` 只判断**够不够**，不够就标记为 `inadmissible`。
抢占发生在 **`processEntry`** 里，也就是第 5 步。

流程大致是：

```
processEntry
  ├─ 尝试直接准入（有额度）→ 成功
  └─ 没额度
      ├─ 看是否允许抢占（ClusterQueue.spec.preemption）
      ├─ 找受害者（preemptor 在快照上模拟）
      └─ 记录 preemptedWorkloads，等它们真正退出
```

关键点：**抢占不是立刻驱逐**。Kueue 只是记录「这个 Workload 需要抢占谁」，
然后等那些 Workload 真的被删掉，下一轮循环才准入。

这也解释了第 04 讲的 `WaitingForPreemptedWorkloads` 这个 reason：
**你看到的不是「抢占失败」，而是「抢占正在进行，等待退出」**。

> 💡 **补充**：这个「异步抢占」设计很关键，因为它避免了级联驱逐。
> 如果抢占是同步的（立刻驱逐然后立刻准入），可能出现
> 「A 抢占 B，B 被驱逐，B 的 Workload 重新排队又抢占 C」这样的连锁反应。
> 异步 + 分轮，让每轮只有一次决策，便于观察和限流。

---

## 四、怎么读这些日志

Kueue 的日志在 `-v=3` 时会打印每一步的耗时：

```
Scheduling cycle starts
Obtained heads                     headCount=3
Snapshot taken                     duration=120µs
Nomination done                    entries=2 inadmissibleEntries=1
Workload processing done           duration=800µs
```

排查「Kueue 很慢」时，看这四行的时间分布：

| 哪步慢 | 可能原因 |
|---|---|
| `Obtained heads` | 队列锁竞争，或 Workload 太多 |
| `Snapshot taken` | ClusterQueue/Cohort 太多，或用量账本太大 |
| `Nomination done` | flavor 多、借用层级深、或在跑 deep simulation |
| `Workload processing done` | 抢占计算复杂，或 API 调用慢 |

开启方式：给 Kueue controller 加 `-v=3`（或通过 `Configuration` 的 `clientConnection` 调）。

---

## 五、小结

1. **主循环六步，代码自带编号**：取队头 → 快照 → 提名 → 排序 → 逐个准入 → 收尾
2. **快照是核心**：保证一致性、支持试算、支持节点级模拟
3. **`nominateWorkload` 的 if-else 链就是排障表**，reason 是粗分类，message 才是真相
4. **一个 cohort 一次只放一个**，用串行化换「不超额」
5. **抢占是异步的**，`WaitingForPreemptedWorkloads` 是正常中间态

---

## 下一讲

Kueue 这条线到这里基本走完：对象模型 + 调度循环。

但第 03 讲列了**四个缺口**，Kueue 只补了前两个（配额、队列）。
后面两个——**作业原子性**和**作业粒度的抢占**——Kueue 补不了，
因为它们的判断必须发生在「节点选择」那一刻，而 Kueue 在调度器之外。

所以第 06 讲换一条完全不同的路线：**混部**。

为什么突然跳到混部？因为混部要解决的问题和前五讲**方向相反**：

> 前面五讲都在问「怎么**公平分配**有限的资源」。
> 混部问的是「怎么**安全地超额使用**资源」。

这两者的前提、手段、风险都不同。第 06 讲会先把这个转折讲清楚，
再进入在线/离线的核心矛盾。
