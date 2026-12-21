# 第 02 讲 · 调度框架：为什么 K8s 要把调度拆成十几个扩展点

> 源码依据：`kubernetes/kubernetes` master
> - `pkg/scheduler/schedule_one.go`（`schedulingAlgorithm` L288、`prepareForBindingCycle` L229、
>   `RunPreScorePlugins` L689、`RunScorePlugins` L695、`RunPermitPlugins` L244、
>   `RunPostFilterPlugins` L334、`RunPreBindPlugins` L425、`RunBindPlugins` L795）
> - `staging/src/k8s.io/kube-scheduler/framework/interface.go`（`Code` 枚举 L44 起）
>
> 本讲目标：把这套机制从「一堆名词」变成「一张能推演的时间线」，
> 并说清为什么 Kueue / Volcano / Koordinator 都要挂到它上面。

---

## 上一讲的悬念

第 01 讲说的是「单个 Pod 怎么找到节点」，那是一道道门的过滤过程。

但真实调度器里，这个过程被切成了十几段，每一段都允许第三方代码插手。
问题是：**为什么不直接写死在代码里，非要留这么多口子？**

答案藏在三个具体需求里。我先摆出来，再看框架怎么解决。

| 需求 | 天然的介入时机 |
|---|---|
| 训练任务要「8 个 Pod 同时起」，否则别起 | 在**真正分配资源前**就要拦住 |
| GPU 要按拓扑分配，不是有卡就行 | 在**过滤**阶段按拓扑排除节点 |
| 作业要先过配额检查再进调度 | 在**进队列之前**就拒绝 |

三个需求对应三个完全不同的时机。如果只留一个「插件入口」，就得在每个插件里
写一堆 `if 现在是哪个阶段`——这正是旧版 **Extender** 机制的困境。

---

## 一、旧机制 Extender 为什么被淘汰

在 Framework 之前，扩展调度器有两条路：

1. **Fork 整个调度器**，改了再编译
2. **配置 Extender**：调度器在固定几个点通过 **HTTP 回调**外部服务

Extender 的问题很具体：

| 问题 | 后果 |
|---|---|
| 走 HTTP | 每次调度要发多次网络请求，延迟累加 |
| 只能拿「瘦」信息 | 回调只能传一部分数据，插件看不到完整缓存 |
| 无法共享状态 | 不同 Extender 之间不能传递中间结果 |
| 扩展点少且固定 | 只有 `Filter` / `Prioritize` / `Bind` 等几个点 |
| 不能参与「预留」 | 无法在分配资源前做原子判断 |

> 💡 **补充**：Extender 最致命的不是性能，而是**无法实现 gang 调度**。
> 「8 个 Pod 要么全起，要么都不起」要求在「分配资源但还没绑定」这个瞬时窗口里做判断，
> 而 Extender 没有这个时机——它的回调总是发生在资源已经算好之后。
> 这就是为什么 Volcano、YuniKorn 早期都选择**自己写一整套调度器**，而不是挂 Extender。

Framework 的核心改进就一句话：**把调度器的内部生命周期显式暴露成一串扩展点，
让插件在进程内、带完整上下文、按顺序介入。**

---

## 二、扩展点的时间线

![扩展点执行顺序](/images/posts/k8s-sched/ch02/01-extension-points.svg)

按 `schedule_one.go` 的实际调用顺序，一个 Pod 会经过这些点：

| 阶段 | 扩展点 | 能做什么 | 源码位置 |
|---|---|---|---|
| 入队 | `PreEnqueue` | 拒绝这个 Pod 进队列 | `interface.go`（队列层） |
| 调度循环 | `PreFilter` | 预筛节点、准备状态；可**剪枝** | `RunPreFilterPlugins` |
| 调度循环 | `Filter` | 逐节点判断能不能放（**最贵的一步**） | `findNodesThatFitPod` |
| 调度循环 | `PostFilter` | 全部节点都不行时救火（主要用途：**抢占**） | `RunPostFilterPlugins` L334 |
| 调度循环 | `PreScore` | 为打分准备数据 | `RunPreScorePlugins` L689 |
| 调度循环 | `Score` | 给每个候选节点 0–100 分 | `RunScorePlugins` L695 |
| 调度循环 | `NormalizeScore` | 归一化（插件内部的分数校准） | 由 Score 插件实现 |
| 调度循环 | `Reserve` | **预留**资源；失败要 `Unreserve` 回滚 | `RunReservePluginsReserve` |
| 绑定循环 | `Permit` | **可以阻塞等待**（gang 调度的关键） | `RunPermitPlugins` L244 |
| 绑定循环 | `PreBind` | 绑定前的准备工作（如挂卷） | `RunPreBindPlugins` L425 |
| 绑定循环 | `Bind` | 真正写 `nodeName` | `RunBindPlugins` L795 |
| 绑定循环 | `PostBind` | 收尾、清理状态 | 异步 |

**读这张表的方法**：不要记名字，记三类时机：

1. **过滤类**（PreFilter/Filter）：回答「能不能」
2. **排序类**（PreScore/Score）：回答「哪个更好」
3. **承诺类**（Reserve/Permit/Bind）：回答「什么时候算数」

---

## 三、两个循环：为什么要拆

![调度循环与绑定循环](/images/posts/k8s-sched/ch02/02-two-cycles.svg)

源码里有个非常清晰的分界：`schedulingCycle()`（L171）和 `bindingCycle()`（L353）。

- **Scheduling Cycle 是串行的**：一个 Pod 走完，才处理下一个。它持有调度器的状态锁。
- **Binding Cycle 是异步的**：可以和下一个 Pod 的调度并行。

为什么这么拆？因为后半段有**可能很慢**的操作：

| 慢操作 | 发生在哪个点 | 耗时量级 |
|---|---|---|
| 等 PVC 绑定 | `PreBind` | 秒级到分钟级 |
| 等 gang 其他成员到齐 | `Permit` | 秒级 |
| 写 etcd（Binding） | `Bind` | 毫秒级但需网络 |

如果这些都放在串行循环里，一个等卷的 Pod 会把整个集群的调度卡住。

> 💡 **补充**：`Permit` 是**唯一一个可以主动阻塞**的扩展点，这是 gang 调度的核心机制。
> 它的语义是：插件返回 `Wait` 状态，调度器就把这个 Pod 挂起（最多等到超时），
> 期间**其他 Pod 的调度照常进行**。
>
> 这正是「8 个 Pod 要么全起要么都不起」的实现基础：
> 前 7 个 Pod 走到 `Permit` 时全部返回 `Wait`，第 8 个到达时满足条件，
> 插件把这 8 个一起放行（`Allow`）。如果超时，全部 `Reject` 并回滚 `Reserve`。

---

## 四、Reserve 与 Unreserve：为什么要「先占后绑」

这是最容易被忽略、但对理解 gang 调度最关键的一对。

**Reserve 的语义**：我打算把这个节点给这个 Pod 了，请把资源先记我账上。

注意用词——**打算**，不是**已经**。此时 `nodeName` 还没写，Pod 还可能在后面的 `Permit` 被拒。

所以框架必须提供回滚：`Unreserve`。

调用链是这样的（`schedule_one.go`）：

```
schedulingAlgorithm()
  ├─ PreFilter / Filter / Score      ← 选出节点
  ├─ Reserve                          ← 占额度（失败则 Unreserve）
  └─ 交给 bindingCycle
       ├─ Permit   ← 可能等待；Reject 则 Unreserve
       ├─ PreBind  ← 可能失败；失败则 Unreserve
       └─ Bind
```

> 💡 **补充**：这个「乐观占位 + 失败回滚」的模式，在分布式系统里非常常见
> （数据库的 2PC、事务的 pre-commit 都是同一思路）。
> 它的价值是：**在不确定的阶段提前锁定资源，避免多人竞争同一份资源**。
>
> 代价是：任何一步失败都必须能干净回滚。所以写调度插件时，
> **`Reserve` 里做的事必须在 `Unreserve` 里对称撤销**——
> 这是插件开发最容易出 bug 的地方（漏了回滚会导致资源泄漏，集群「莫名其妙少了几核」）。

---

## 五、Kueue / Volcano / Koordinator 各挂在哪

这是本讲最实用的部分：知道了扩展点，就能看懂每个项目插在哪。

| 项目 | 主要挂钩 | 为什么挂这里 |
|---|---|---|
| **Kueue** | 基本**不进调度链路**，走 `PreEnqueue` + 自己的准入控制 | 它管的是「作业要不要跑」，不是「跑在哪」 |
| **Volcano** | 自己实现整套调度器（`Actions` + `Plugins`） | 需要 gang、DRF、队列，原生框架表达不了 |
| **Koordinator** | Framework 插件（`Filter`/`Score`）+ 节点 agent | 混部要在「选节点」时考虑节点实际负载 |

这里有个重要判断：**Kueue 不属于「调度器插件」，它是「调度前的准入层」**。

看源码就明白：Kueue 的产出是「把 Workload 标记为 admitted 并**创建 Pod**」。
Pod 一旦创建，后续交给原生调度器（或其他调度器）去放置。

> 💡 **补充**：这个分工解释了第 03 讲要讲的核心问题——
> **为什么 Pod 会一直 Pending 却没有任何 `FailedScheduling` 事件？**
> 因为 Kueue 还没准入，Pod 根本不存在。
> 很多人第一次遇到这个现象会以为是调度器坏了，实际是队列层在等配额。

---

## 六、一次完整的推演

把上面的知识串起来，走一遍「一个训练作业申请 8 张 GPU」的完整路径：

```
1. 用户创建 Job（8 个 Pod 的模板）
2. Kueue 的 controller 发现这个 Job
   → 创建 Workload 对象（Kueue 自己的 CRD）
   → Workload 进 ClusterQueue 排队        ← L1 准入
3. 配额够 → Workload 标记 admitted
   → Kueue 创建真正的 Pod
4. Pod 进入调度器队列                      ← 到这里才进 L2
   → PreEnqueue：没问题
   → PreFilter：按 GPU 型号筛掉一半节点
   → Filter：逐节点检查 8 卡是否够、拓扑是否合适
   → Score：按碎片率打分，选最不碎的那个
   → Reserve：占住 8 张卡
5. Permit：如果是 gang 插件，这里等待其他 7 个 Pod
   → 8 个都到了 → Allow → 一起进入 Bind
6. Bind：写 nodeName
7. kubelet 拉起容器
8. （如果做了混部）Koordlet 在节点上设 cgroup，压制离线任务   ← L3 执行
```

对照第 00 讲的三层模型：**2–3 是 L1，4–6 是 L2，8 是 L3。**

---

## 七、小结

1. **Framework 的价值是把生命周期显式化**，让插件在正确时机介入，
   而不是像 Extender 那样只能在外面打补丁
2. **记忆方法是三类时机**：过滤、排序、承诺
3. **两个循环分离**是为了让慢操作不阻塞调度主流程
4. **Reserve/Permit 是 gang 调度唯一可行的挂钩点**
5. **不是所有项目都挂 Framework**——Kueue 在它之前，Volcano 干脆替换它

---

## 下一讲

从第 03 讲开始进入 L1（作业层），回答一个更根本的问题：

> **原生调度器已经能排队了，为什么还需要 Kueue、YuniKorn 这些「队列系统」？**

答案不是「因为原生不支持优先级」——原生支持 `PriorityClass`。
真正的缺口在另外几个地方，第 03 讲会用三个具体场景说明：

- 为什么 `PriorityClass` 无法表达「团队配额」
- 为什么「先到先得」会让大作业饿死
- 为什么「公平」这个词在调度里至少有三种不同含义

理解了这些缺口，才能理解 Kueue 为什么长成那个样子。
