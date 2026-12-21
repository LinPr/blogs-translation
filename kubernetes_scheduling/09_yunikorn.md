# 第 09 讲 · YuniKorn：YARN 血统的队列树与公平调度

> 源码依据：`apache/yunikorn-core`（2026-12-21）
> - `pkg/scheduler/objects/queue.go`（`Queue` 结构体：`QueuePath` / `children` / `applications` / `sortType`）
> - `pkg/scheduler/objects/sorters.go`（排序策略）
> - `pkg/scheduler/partition.go`（调度主体）
> - `cmd/queueconfigchecker`（队列配置校验）
>
> 本讲目标：理解**另一种资源分配哲学**——不是「配额上限」，而是「按比例公平」。

---

## 一个完全不同的起点

前面八讲，无论是 Kueue 还是 Koordinator，都建立在 K8s 的世界观上：
**Pod 是最小单位，调度器逐个处理。**

YuniKorn 不是。它来自 Hadoop 生态，世界观是：

> **应用（Application）是单位，调度器同时看一整批应用，按队列分配资源。**

这两个世界观的差别不是实现细节，而是**根本假设**：

| | K8s 世界观 | YARN 世界观 |
|---|---|---|
| 调度单位 | Pod | Application（可能包含多个容器） |
| 排队方式 | 扁平队列 | **层级队列树** |
| 资源分配 | 配额（quota） | **公平份额**（fair share） |
| 谁保证公平 | 配额隔离 | **调度器动态计算** |
| 批量作业 | 需要额外组件（如 Volcano） | 原生支持 |

> 💡 **补充**：这个差别解释了为什么 YuniKorn 在「大数据平台」里更常见，
> 而在「微服务平台」里少见。
> 大数据作业天然是「批」的（Spark Application、Flink Job），
> 需要 gang 调度和队列公平；微服务是「长期跑」的，更关心隔离和配额。
>
> 选型时先问：**你的负载是「批」还是「服务」？** 这一问就决定了方向。

---

## 一、队列是一棵树，不是一张表

![YuniKorn 的队列树](/images/posts/k8s-sched/ch09/01-queue-tree.svg)

这是 YuniKorn 最核心的数据结构。看 `queue.go` 的真实字段：

```go
type Queue struct {
    QueuePath string            // 全限定路径，如 "root.dept-a.team-1"
    Name      string            // 队列名

    children       map[string]*Queue       // 只有父队列有：直接子队列
    childPriorities map[string]int32        // 子队列优先级缓存

    applications   map[string]*Application  // 只有叶子队列有：应用
    appPriorities  map[string]int32         // 应用优先级缓存

    sortType       policies.SortPolicy      // 这个队列怎么排序
    prioritySortEnabled bool
    priorityPolicy policies.PriorityPolicy

    pending           *resources.Resource   // 队列内待处理资源
    allocatedResource *resources.Resource   // 队列内已分配
    preemptingResource *resources.Resource  // 抢占中
}
```

### 三个关键设计

**① `QueuePath` 是点分路径**

```
root
├── dept-a
│   ├── team-1
│   └── team-2
└── dept-b
    └── team-3
```

对应的 `QueuePath` 是 `root.dept-a.team-1`。
这个设计让「查找祖先」变成字符串操作（`strings.Split`），比递归查 parent 快。

**② `children` 和 `applications` 是互斥的**

- 父队列：有 `children`，`applications` 为空
- 叶子队列：有 `applications`，`children` 为空

这是**树的不变量**，源码里通过 `IsLeaf()` / `IsManaged()` 等方法保证。

**③ 资源在每一层都记账**

`pending` / `allocatedResource` / `preemptingResource` **每个节点都有**。
这意味着：从根到叶子，每一层都能回答「我这里用了多少」。

> 💡 **补充**：这个「每层记账」的设计是公平调度的基础。
> 因为公平性判断需要「这个子树总共用了多少」，
> 如果只在叶子记账，每次判断都要遍历整棵子树，复杂度是 O(n)。
>
> 当然代价是**更新成本**：一个 Pod 分配出去，要沿路径更新所有祖先的 `allocatedResource`。
> 树深 k 层就要更新 k 次。YuniKorn 的树通常只有 3–4 层，所以这个代价可以接受。

---

## 二、两种资源分配哲学

![配额 vs 公平份额](/images/posts/k8s-sched/ch09/02-quota-vs-fairshare.svg)

这是本讲最重要的对比，也是理解「为什么有两种调度器」的关键。

### Kueue 的模型：配额上限

```yaml
# ClusterQueue
resourceGroups:
  - coveredResources: ["cpu"]
    flavors:
      - name: default
        resources:
          - name: cpu
            nominalQuota: 100      # ← 明确额度
```

语义：

- 每个队列有**明确的额度**
- 用超了要**借**（Cohort），借来的可被**抢占**
- 额度是**承诺**：只要不超，就一定能用

**优点**：可预测。团队知道自己最多能用多少。
**缺点**：需要精确配置。配多了浪费，配少了不够。

### YuniKorn 的模型：公平份额

```yaml
# Queue 配置
queues:
  - name: dept-a
    resources:
      guaranteed:        # 保底（可选）
        cpu: 50
    # 没有 max 字段 —— 没有硬上限！
```

语义：

- 队列按**权重**（weight）分享资源，**没有固定额度**
- 空闲时，一个队列可以占**全部**资源
- 繁忙时，按权重比例分配

**优点**：不需要精确配置，自适应。
**缺点**：不可预测。一个队列可能突然被「挤压」。

### 关键差别：承诺的是什么

| | Kueue | YuniKorn |
|---|---|---|
| 承诺 | **额度**（你最多用 100 核） | **比例**（你占 30% 的资源） |
| 空闲时 | 你不能超过额度 | 你可以用 100% |
| 繁忙时 | 别人借不到你的额度 | 你的份额被压缩到 30% |
| 需要配置 | 每个队列的额度 | 每个队列的权重 |

> 💡 **补充**：这个差别在**组织层面**有真实后果。
>
> Kueue 的模型适合「预算制」：A 部门有 100 核预算，用不用都在那儿。
> YuniKorn 的模型适合「共享制」：大家按权重分享一个大池子，谁闲谁多用。
>
> 前者更适合**成本中心**（每个部门要为额度付费），
> 后者更适合**共享平台**（一个中央团队运营，按权重服务各部门）。
>
> 选哪个不是技术问题，是**组织怎么算账**的问题。

---

## 三、排序是递归的

![递归排序](/images/posts/k8s-sched/ch09/03-recursive-sort.svg)

这是 YuniKorn 相对 K8s 原生调度最有意思的设计。

在 K8s 里，排序是**一次性的**：所有 Pending Pod 排成一个队列，按优先级。

YuniKorn 不是。它**每一层都排序**：

```
root 的子队列排序      → 决定先看哪个部门
  dept-a 的子队列排序   → 决定先看哪个团队
    team-1 的应用排序   → 决定先调度哪个应用
```

`sorter.go` 里定义了三种策略（`policies.SortPolicy`）：

| 策略 | 行为 | 适用 |
|---|---|---|
| `FIFO` | 按提交时间 | 简单、可预测 |
| `Fair` | 按公平份额（用量/权重） | 共享平台 |
| `Priority` | 按优先级 + FIFO | 混合负载 |

**关键：`sortType` 配在队列上，沿树逐层生效。**

比如：

```yaml
queues:
  - name: root
    sortPolicy: fair          # 部门之间按公平
  - name: dept-a
    sortPolicy: fifo          # 团队内部先进先出
```

这意味着：**同一个集群里，不同层级可以用不同的公平策略。**

> 💡 **补充**：这个能力在实践中有个很有用的场景——
> **部门之间要公平（怕一个部门霸占），部门内部要 FIFO（保证提交顺序）。**
>
> K8s 原生做不到这一点：它只有一个全局队列，只能选一种策略。
> 这是 YuniKorn 相对 Kueue 的一个真实优势（Kueue 的 `QueueingStrategy` 也是队列级的，
> 但 ClusterQueue 是平面的，没有「父亲的公平 + 儿子的 FIFO」这种嵌套）。

### 递归排序的代价

复杂度：每一层都要排序，总复杂度是 O(树深 × 每层节点数 × log)。

但更重要的是**语义复杂度**：调试时你要能回答
「为什么这个应用没被调度？」——答案可能在任意一层。

YuniKorn 为此提供了 `queueconfigchecker`（`cmd/queueconfigchecker`），
一个独立工具，用来**静态校验队列配置**是否合法（比如循环引用、权重不合理）。

> 💡 **补充**：这个工具的存在本身就说明问题——**层级队列的配置很容易出错**，
> 所以必须有专门的检查器。
> 实践建议：把 `queueconfigchecker` 加到 CI 里，每次改配置都跑一遍。

---

## 四、YuniKorn 怎么和 K8s 集成

`yunikorn-core` 是**调度核心**，它不直接跟 K8s API 打交道。
中间有一层 `yunikorn-k8s-shim`（另一个仓库）：

```
K8s API Server
     ↕ （watch Pod、创建 Pod）
yunikorn-k8s-shim        ← 适配层：把 Pod 翻译成 Application
     ↕
yunikorn-core            ← 调度核心：队列树、公平、gang
     ↕
K8s API Server（Binding）
```

**这是和 Koordinator 不同的集成方式**：

| | Koordinator | YuniKorn |
|---|---|---|
| 调度器 | fork kube-scheduler | **自己实现** |
| 集成 | 直接调 K8s API | 通过 shim 适配层 |
| 好处 | 复用原生插件 | 完全自主（支持非 K8s 场景） |
| 代价 | 跟进 K8s 版本 | 要自己实现所有调度逻辑 |

> 💡 **补充**：YuniKorn 的 shim 架构有个实际好处——
> **同一个 core 可以对接多种资源管理器**（K8s、YARN）。
> 这对「混合部署」场景有用：既有 K8s 又有 YARN 集群时，用同一套队列策略。
>
> 但也带来一个坑：**shim 层的语义转换有损耗**。
> 比如 K8s 的 `Pod` 和 YuniKorn 的 `Application` 不是一一对应，
> 一个 Spark Application 可能对应多个 Pod，shim 要做聚合。
> 这个聚合出问题时，现象是「YuniKorn 显示作业在跑，但 K8s 里 Pod 没起来」。

---

## 五、gang 调度：YuniKorn 的原生能力

第 03 讲说过「作业原子性」是原生调度的缺口。YuniKorn 怎么补？

**它在 core 里原生支持**，不需要插件：

- 一个 `Application` 有多个 `Task`（对应多个 Pod）
- 调度时，整个 `Application` 要么全部获得资源，要么都不获得
- 这通过「**预留 + 提交**」实现：先为所有 task 预留，全部成功才提交

这和 K8s 的 `Permit` 扩展点思路一样，但 YuniKorn 是**在自己的调度循环里做的**，
不需要等 kube-scheduler 的扩展点。

> 💡 **补充**：gang 调度有个经典问题——**死锁**。
> 假设两个 gang 作业各需要 4 个核，集群只有 6 核。
> 如果 A 先拿到 3 个、B 也拿到 3 个，两个都凑不齐，就死锁了。
>
> 解决办法是**要么全给要么不给**（原子分配），YuniKorn 和 Volcano 都是这么做的。
> 但这样会降低利用率——因为要考虑「未来会不会凑齐」。
> 这也是为什么 gang 调度通常配**超时**：等不到就放弃，释放已占资源。

---

## 六、什么时候选 YuniKorn

综合前面的分析，给一个判断表：

| 你的场景 | 选 YuniKorn？ |
|---|---|
| 大数据平台（Spark/Flink 为主） | ✅ 原生支持批和 gang |
| 需要「部门 → 团队」层级公平 | ✅ 队列树是核心能力 |
| 混合 K8s + YARN 部署 | ✅ shim 架构支持 |
| 微服务 + 少量批作业 | ⚠️ 可能过重（Kueue 更轻） |
| 需要精确的成本归因 | ⚠️ 公平份额难算钱（没有固定额度） |
| 团队小、只有一两个队列 | ❌ 层级队列是负担 |

---

## 七、小结

1. **YuniKorn 的世界观是 YARN 的**：应用为单位、队列树、公平份额
2. **队列树每层记账**，让公平判断是 O(1) 而不是遍历子树
3. **配额 vs 公平份额**是两种资源哲学，选择取决于组织怎么算账
4. **递归排序**支持「部门公平 + 团队 FIFO」这种嵌套策略
5. **shim 架构**让它能对接多种资源管理器，但语义转换有损耗

---

## 下一讲

YuniKorn 和 Volcano 经常被放在一起比较——都是「批处理调度器」，都支持 gang。

但它们的设计差异很大：

- YuniKorn 是**一个完整的调度器**（有队列树、公平、gang 全都在 core 里）
- Volcano 是**一个调度框架**（`Action` + `Plugin`，按阶段可插拔）

第 10 讲会讲清：

- Volcano 的 `Action` 和 K8s 的 `Extension Point` 有什么区别
- 为什么 Volcano 要拆成 8 个 action（enqueue / allocate / backfill / preempt / reclaim / ...）
- `gang` 插件怎么保证「要么全起要么全不起」
- Volcano 的 `Queue` + `PodGroup` 和 YuniKorn 的 `Queue` + `Application` 有什么不同

这一讲会看到「调度框架」这个概念能做到多灵活。
