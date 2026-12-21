# 第 10 讲 · Volcano：Action + Plugin 模型与 gang 调度

> 源码依据：`volcano-sh/volcano`（2026-12-21）
> - `pkg/scheduler/actions/factory.go:36–43`（**8 个 Action 的注册顺序**）
> - `pkg/scheduler/plugins/gang/gang.go:58–79`（`CheckTaskValid` / `CheckSubJobValid`）
> - `pkg/scheduler/actions/`（各 action 实现目录）
> - `pkg/scheduler/plugins/`（23 个插件）
>
> 本讲目标：理解「调度框架」这个概念的**另一种粒度**，
> 以及 gang 调度真正难在哪。

---

## 和 YuniKorn 的分岔口

上一讲说 YuniKorn 是「一个完整调度器」，队列、公平、gang 都长在 core 里。

Volcano 也是完整调度器（它 fork 自 kube-scheduler 的框架，但改成批处理模型），
但它做了一个不同的选择：**把「一轮调度」拆成 8 个 Action，中间留出插件位置。**

这个设计不是「更灵活」这么简单，它解决了一个 YuniKorn 不太擅长的问题：
**同一轮里，不同阶段需要完全不同的策略。**

---

## 一、8 个 Action：一轮调度到底做了什么

![8 个 Action 的注册顺序](/images/posts/k8s-sched/ch10/01-eight-actions.svg)

`factory.go` 里的注册顺序就是执行顺序（**源码就是这么排在 36–43 行**）：

| # | Action | 干什么 | 为什么必须在这个位置 |
|---|---|---|---|
| 1 | `reclaim` | 按队列上限，收回超额的资源 | **必须先收再分**，否则账面超过上限 |
| 2 | `allocate` | 分配（最核心） | 主流程 |
| 3 | `backfill` | 填补 allocate 留下的空隙 | 提高利用率 |
| 4 | `preempt` | 单作业抢占 | 分配不下时救急 |
| 5 | `gangpreempt` | 整组抢占 | 避免「打散别人的 gang」 |
| 6 | `gangreclaim` | 整组回收 | 回收时也要整组 |
| 7 | `enqueue` | 把 Pending 的作业放进队列 | 周期性补充 |
| 8 | `shuffle` | 打散 Pod 顺序 | 防止某些作业总排前面 |

> 💡 **补充**：这个顺序里有两个设计值得注意。
>
> **① `reclaim` 在最前。** 因为队列有上限（`spec.capability`），
> 如果上一轮某个队列超了，这一轮必须先收回，否则「账面已经超过上限」，
> 后续 allocate 会算错。这是账本一致性要求。
>
> **② `preempt` 和 `gangpreempt` 分开。** 单 Pod 抢占会打散别人的 gang：
> 为了放下 8 个 Pod，从别人的 gang 里抢 1 个，导致对方整个作业挂掉。
> `gangpreempt` 专门处理「要么整组抢，要么不抢」。

### `backfill` 为什么单独存在

这是最容易忽略但最实用的一个。

`allocate` 是「按顺序给每个作业分配」。如果作业 A 需要 8 核，集群只剩 4 核，
`allocate` 会跳过 A，去看 B。但跳过之后，那 4 核可能**一直空着**——
因为后面的作业可能都需要超过 4 核。

`backfill` 就是回填这些空隙：找小的作业塞进去。

> 💡 **补充**：这和 K8s 的 `BestEffortFIFO` 策略是同类优化（第 04 讲提过）。
> 收益实测很可观：在混合大小的负载里，backfill 能把利用率从 40% 提到 70%+。
>
> 代价是**顺序不再严格**：小作业会插队。
> 所以如果你的作业有依赖顺序（流水线），要关掉 backfill 或用 `StrictFIFO`。

---

## 二、Action 和 Extension Point 的粒度差异

![两种扩展模型](/images/posts/k8s-sched/ch10/02-action-vs-plugin.svg)

第 02 讲讲的是 K8s 的 Extension Point。这里的 Action 看起来类似，但**粒度完全不同**：

| | K8s Extension Point | Volcano Action |
|---|---|---|
| 作用范围 | **一个 Pod** 的调度过程 | **一整轮**调度 |
| 能看到什么 | 这个 Pod + 所有节点的快照 | **所有队列、所有作业** |
| 能改什么 | 这个 Pod 放哪 | **这一轮处理哪些作业、给谁多少** |
| 典型用途 | 加过滤条件、改打分 | 改变调度顺序、整组决策 |

**一句话概括**：Extension Point 扩展「怎么调度一个 Pod」，Action 扩展「整轮调度做什么」。

这就是为什么 Volcano 能实现 gang、DRF、队列公平这些 K8s 框架表达不了的东西——
因为它们都是**跨作业**的决策。

### 插件系统的结构

Volcano 的调度器有三层：

```
Session（一轮调度）
  ├─ Actions（8 个，按顺序跑）
  │    └─ 每个 Action 里调 Plugin
  └─ Plugins（23 个，按需启用）
       ├─ gang         ← gang 校验
       ├─ drf          ← 主资源公平
       ├─ proportion   ← 队列比例
       ├─ binpack      ← 装箱
       ├─ capacity     ← 容量
       ├─ deviceshare  ← GPU 共享
       ├─ nodeorder    ← 节点排序
       └─ ...
```

看 `pkg/scheduler/plugins/` 能确认这 23 个插件的存在（`binpack` / `capacity` / `cdp` /
`conformance` / `deviceshare` / `drf` / `extender` / `fairshare` / `gang` /
`group-topology-affinity` / `network-topology-aware` / `nodegroup` / `nodeorder` /
`numaaware` / `overcommit` / `pdb` / `predicates` / ...）。

> 💡 **补充**：插件这么多，实践中的配置反而是个负担。
> 尤其是 `drf` 和 `proportion` 同时启用时，两者的排序逻辑会**叠加**，
> 结果可能不是你预期的。
>
> 经验：**先只开 `gang` + `proportion`，跑稳了再加 `drf`**。
> 一次开一堆插件，出问题时根本分不清是哪个插件导致的。

---

## 三、gang 调度：难在哪

![PodGroup 的作用](/images/posts/k8s-sched/ch10/03-podgroup.svg)

这是 Volcano 存在的核心理由，也是最容易理解错的部分。

### `PodGroup` 补上了 K8s 缺的那一块

K8s 原生的 `Job` 只有 `completions` 和 `parallelism`，没有「最少几个才能跑」的概念。

Volcano 的 `PodGroup` 补上了：

```yaml
apiVersion: scheduling.volcano.sh/v1beta1
kind: PodGroup
metadata:
  name: training-job
spec:
  minMember: 8            # ← 关键：至少 8 个才能跑
  queue: research
  priorityClassName: high
```

`minMember` 就是 gang 的语义：**不足 8 个，一个都不启动。**

### 校验在 `gang.go` 里怎么做的

`plugins/gang/gang.go:58–79` 的真实逻辑：

```go
validJobFn := func(obj interface{}) *api.ValidateResult {
    job, ok := obj.(*api.JobInfo)
    ...
    if valid := job.CheckTaskValid(); !valid {
        return &api.ValidateResult{
            Pass:    false,
            Message: "Not enough valid pods of each task for gang-scheduling",
        }
    }
    if valid := job.CheckSubJobValid(); !valid {
        return &api.ValidateResult{
            Pass:    false,
            Message: "Not enough valid subGroups of each task for gang-scheduling",
        }
    }
    ...
}
```

**两个校验**：

1. `CheckTaskValid()`：每个 task（Pod 模板）的可用 Pod 数够不够
2. `CheckSubJobValid()`：子组（比如 Parameter Server + Worker 分别成组）够不够

第二个校验对应一个实际场景：**异构 gang**。
一个训练作业可能要求「1 个 PS + 8 个 Worker」，两者比例固定。
`SubJob` 就是表达这个的。

> 💡 **补充**：`CheckTaskValid` 这个名字有点误导——它检查的不是「Pod 是否合法」，
> 而是「**这个 task 现在有多少个可调度的 Pod**」。
> 卡在 gang 校验时的现象是：Pod 全部 Pending，但 `volcano` 日志说
> `Not enough valid pods of each task`。
>
> 排查方向不是资源，而是**为什么这个 task 的 Pod 没到齐**：
> 可能有节点亲和性把一部分 Pod 排除了、或者镜像拉取失败的 Pod 被算作 invalid。

### gang 的真实难题：为什么必须有超时

gang 有两个失败模式，都必须有应对：

**模式一：永远等不齐（饿死）**

作业要 8 卡，集群里永远只有 4 卡空闲。如果不超时，它会永远占着那 4 卡不放，
其他人也用不了——**死锁**。

所以 Volcano 的 gang 插件有 `gang-scheduling-timeout`（默认 1 分钟），
超时后**放弃这个 gang**，释放已占资源，进入下一轮。

**模式二：凑齐了但起不来**

8 个 Pod 都分到资源了，但其中一个因为镜像问题一直起不来。
这时候其他 7 个占着资源空转。

Volcano 的解法是 `PodGroup` 的 `Running` 状态判定 + 驱逐：
如果到 `Running` 超时，整个 gang 被标记为失败。

> 💡 **补充**：这两个超时的关系很容易搞混：
> - `gang-scheduling-timeout`：**调度阶段**（等资源）
> - `PodGroup` 的 `runningTimeout`（或类似）：**运行阶段**（等 Pod ready）
>
> 前者超时 → 资源释放，重新排队；
> 后者超时 → 作业失败，可能触发重试。
> 排查「作业反复重启」时，先确认是哪个超时。

---

## 四、`drf`：主资源公平

这是 Volcano 和 YuniKorn 共享的一个概念，值得单独讲，因为它解释「公平」的第三种含义。

**主导资源公平（DRF, Dominant Resource Fairness）**：

> 每个用户/队列的「资源占用」定义为它**最紧张的那个资源的占比**。

例子：

| 队列 | CPU 用 | 内存用 | 集群总量 | 主导占比 |
|---|---|---|---|---|
| A | 80/100 核 | 20/400 Gi | — | **80%**（CPU） |
| B | 20/100 核 | 200/400 Gi | — | **50%**（内存） |

按 DRF，A 的主导份额是 80%，B 是 50%。
所以调度器应该**优先给 B**，让它的主导占比追上来。

**为什么需要 DRF**：因为简单的「按 CPU 公平」会让内存密集型应用占尽便宜
（CPU 用得少，但内存吃满），而「按内存公平」反之。DRF 用「最难满足的那一项」
作为统一标尺，避免某个维度被耗尽。

> 💡 **补充**：DRF 有个已知的局限——**它假设资源可替代**。
> 但 GPU 不能替代 CPU：一个用 8 张 GPU 的作业，CPU 用得再少，
> 也不能说它「占得少」。
>
> 所以 GPU 场景下 DRF 需要改造（把 GPU 当成独立维度，或按机型分层）。
> KAI Scheduler 就是专门做这件事的（第 11 讲）。

---

## 五、Volcano vs YuniKorn vs Kueue 的定位

趁热做个对比，第 12 讲会展开成决策树：

| 维度 | Kueue | YuniKorn | Volcano |
|---|---|---|---|
| 定位 | 准入/配额层 | 完整调度器 | 完整调度器 |
| 替换 K8s 调度器？ | ❌ 不碰 | ✅ 替换 | ✅ 替换 |
| 队列模型 | 平面（ClusterQueue） | 树 | 树 + proportion |
| 公平机制 | 配额 + cohort 借用 | 公平份额 | DRF + proportion |
| gang | ❌ | ✅ 原生 | ✅ 核心 |
| 集成方式 | CRD + 控制器 | shim 适配层 | fork 调度框架 |
| 学习曲线 | 低 | 中 | 中高 |

> 💡 **补充**：一个常见的组合是 **Kueue + Volcano**：
> Kueue 管「谁能进、配额多少」，Volcano 管「gang 怎么起」。
> 但要注意第 03 讲提过的坑：Kueue 创建的 Pod 默认用 `default-scheduler`，
> 要让 Volcano 接管必须改 `schedulerName` 或配 `PodSets` 映射。

---

## 六、小结

1. **8 个 Action 是一个流水线**，顺序有语义（先 reclaim 保证账本一致，gang 抢占单独成步）
2. **Action 的粒度是「一轮调度」，不是「一个 Pod」**——这是它能做跨作业决策的原因
3. **`PodGroup.minMember` 是 gang 的灵魂**，K8s 原生没有这个概念
4. **gang 必须配超时**，否则要么饿死要么空转
5. **DRF 用主导资源占比定义公平**，但 GPU 场景需要改造

---

## 下一讲

到这里，三条主线都走完了：

- **Kueue**：准入层的配额
- **YuniKorn**：YARN 血统的队列公平
- **Volcano**：批处理调度框架
- **Koordinator**：节点级混部

还有两个在特定场景下更合适的东西：

**KAI Scheduler（原 Run:ai）**：专做 GPU 共享。
为什么 GPU 需要专门的调度器？因为 GPU 不可分割、有拓扑、且通信模式特殊。

**Armada**：Grafana 的大规模短批调度。
为什么它要绕开 K8s 调度器？因为百万级短任务的吞吐需求，K8s 的 API 扛不住。

第 11 讲会讲这两个「专项调度器」，重点是：

- GPU 为什么不能像 CPU 那样切片（时间和空间两个维度）
- KAI 的「弹性 gang」是什么意思
- Armada 的「队列 + 批聚合」怎么把 API 压力降下来

这两个案例会说明：**当负载形态极端时，通用调度器的抽象会成为瓶颈。**
