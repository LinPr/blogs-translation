# 第 04 讲 · Kueue 架构：五个对象如何表达「配额 + 队列 + 借用」

> 源码依据：`kubernetes-sigs/kueue`（2026-12-21 提交），API 版本 **`v1beta2`**
> - `apis/kueue/v1beta2/clusterqueue_types.go`（`ClusterQueueSpec` 字段）
> - `apis/kueue/v1beta2/localqueue_types.go`（`LocalQueueSpec`）
> - `apis/kueue/v1beta2/workload_types.go`（`WorkloadSpec`、条件常量）
>
> ⚠️ 网上大量教程还停在 `v1beta1`，字段名和语义都有差异，对照源码时以 `v1beta2` 为准。

---

## 上一讲留下的问题

第 03 讲证明了四个缺口，其中两个是「配额」和「队列」。
Kueue 补这两个，但它做了一个很关键的选择：

> **不替换调度器，也不改调度器代码，只加 CRD + 控制器。**

这个选择的直接后果是：**Kueue 必须在「Pod 创建之前」就完成所有判断**。
因为 Pod 一旦创建，就进了调度器，Kueue 就管不着了。

理解这一点，五个对象的设计动机就都清楚了。

---

## 一、五个对象与它们的引用关系

![Kueue 五个对象的引用关系](/images/posts/k8s-sched/ch04/01-objects.svg)

先看全貌，再逐个说：

| 对象 | 作用域 | 一句话作用 |
|---|---|---|
| `Workload` | 命名空间 | 一个**作业**的抽象（不是一个 Pod） |
| `LocalQueue` | 命名空间 | 团队/命名空间**入口** |
| `ClusterQueue` | 集群 | **配额池**（资源 + 限额） |
| `ResourceFlavor` | 集群 | 节点**分组**（按 GPU 型号、机型等） |
| `Cohort`（不是 CRD） | 集群 | 一组 ClusterQueue 的**借用域** |

> 💡 **补充**：`Cohort` 不是独立 CRD，它只是 `ClusterQueue.spec.cohortName` 里填的一个字符串。
> 多个 ClusterQueue 填同一个名字，它们就自动组成一个借用域。
> 这个设计很轻，但也是坑——**名字写错不会报错**，只是借用关系静默失效。

---

## 二、为什么需要 `Workload`：Pod 太小，Job 太大

这是 Kueue 最重要的一个抽象，值得单独讲。

原生调度的单位是 **Pod**。但批处理场景里，用户提交的是 **Job**（8 个 Pod）。
中间这一层是空的。

Kueue 插进来，把「Job」翻译成 `Workload`：

```yaml
apiVersion: kueue.x-k8s.io/v1beta2
kind: Workload
spec:
  podSets:                       # 关键：一个 Workload 可以有多个 PodSet
    - name: main
      count: 8                   # 8 个副本
      template:
        spec:
          containers: [...]
  queueName: team-a-queue        # 从哪排队
  priority: 100                  # 队列内优先级
```

`podSets` 是复数，这个设计支持了**异构作业**：
一个作业里既有 8 个 worker，又有 1 个 driver，两者资源需求不同。

```yaml
podSets:
  - name: worker
    count: 8
    template: {...}        # 8 卡 GPU
  - name: driver
    count: 1
    template: {...}        # 4 核 CPU
```

**为什么这个抽象重要**：因为 gang 调度的前提就是「作业是一个整体」。
Kueue 用 `Workload` 把整体性建立起来，后面才能做「要么全放行，要么都不放行」。

> 💡 **补充**：`Workload` 不是给用户直接创建的（虽然可以）。
> 正常流程是：Kueue 的 controller 监听 Job/JobSet/MPIJob 等，自动为它们创建 `Workload`，
> 并通过 ownerReference 关联。
> 所以**排查时第一件事是 `kubectl get workload -A`**，看你的 Job 有没有对应的 Workload。
> 没有 → 说明 Kueue 没识别这个 Job 类型（可能是没装对应的 integration）。

---

## 三、两阶段准入：`QuotaReserved` ≠ `Admitted`

![两阶段准入](/images/posts/k8s-sched/ch04/02-two-phase-admission.svg)

这是最容易误解的一点。很多人以为「准入」是一个状态，其实是**两个独立条件**。

源码里 `Workload` 的条件常量（`workload_types.go`）明确了这一点：

```go
WorkloadQuotaReserved = "QuotaReserved"    // 占到了配额
WorkloadAdmitted      = "Admitted"         // 真正可创建 Pod
```

而 `QuotaReserved` 又有一堆细分的 reason，这些就是**排障时的直接线索**：

| Reason | 含义 | 你该做什么 |
|---|---|---|
| `WaitingForQuota` | 配额不够，在排队 | 等，或提优先级，或加配额 |
| `NoMatchingFlavor` | 没有匹配的 ResourceFlavor | 查 flavor 的 nodeSelector 是否覆盖到节点 |
| `ExceedsMaxQuota` | 超过该队列的硬上限 | 改配额或拆作业 |
| `WaitingForPreemptedWorkloads` | 等被抢占的作业退出 | 观察抢占是否卡住 |
| `TopologyPlacementFailed` | 拓扑感知放置失败 | 查拓扑约束 |
| `Misconfigured` | 配置错了 | 看 Kueue 日志，通常是引用不存在的队列 |

### 为什么要有两个阶段

因为中间可以插入**检查**（`AdmissionCheck`）：

```
QuotaReserved（占住额度）
      ↓
AdmissionCheck 1（比如：ProvisioningRequest 去云上开节点）
AdmissionCheck 2（比如：检查依赖的存储是否就绪）
      ↓
Admitted（全部通过）
```

**关键设计**：`QuotaReserved` 在检查**之前**。

为什么？因为如果先检查再占额度，检查期间额度可能被抢走，导致「检查通过但没额度了」。
先占住再检查，是典型的**乐观预留**（和第 02 讲的 `Reserve` 同一个思路）。

> 💡 **补充**：这个设计带来一个运维注意点：
> 如果 `AdmissionCheck` 卡住（比如云上开节点很慢），**配额会一直被占着**，
> 但 Pod 还没起来。这时候集群看起来「有配额但没跑东西」。
> 排查命令：`kubectl get workload -A -o wide`，看 `QuotaReserved` 是 true 但 `Admitted` 是 false 的。
> 这类 workload 有超时保护（`MaximumExecutionTimeSeconds`），但默认很长。

---

## 四、`ClusterQueue` 的配额怎么表达

看 `ClusterQueueSpec` 的真实字段（`clusterqueue_types.go`）：

```go
type ClusterQueueSpec struct {
    ResourceGroups            []ResourceGroup       // 配额定义（按 flavor 分组）
    CohortName                CohortReference       // 借用域
    QueueingStrategy          QueueingStrategy      // BestEffortFIFO / StrictFIFO
    NamespaceSelector         *metav1.LabelSelector // 哪些命名空间能用
    FlavorFungibility         *FlavorFungibility    // 多 flavor 时的回退策略
    Preemption                *ClusterQueuePreemption
    AdmissionChecksStrategy   *AdmissionChecksStrategy
    StopPolicy                *StopPolicy           // Hold / None
    FairSharing               *FairSharing          // 公平分享（新）
    AdmissionScope            *AdmissionScope
    ConcurrentAdmissionPolicy *ConcurrentAdmissionPolicy
}
```

挑三个最常用的讲。

### 4.1 `ResourceGroups`：配额是按 flavor 分组的

```yaml
resourceGroups:
  - coveredResources: ["cpu", "memory", "nvidia.com/gpu"]
    flavors:
      - name: a100
        resources:
          - name: cpu
            nominalQuota: 100
          - name: memory
            nominalQuota: 400Gi
          - name: nvidia.com/gpu
            nominalQuota: 16
      - name: t4
        resources:
          - name: nvidia.com/gpu
            nominalQuota: 32
```

结构是三层：`ResourceGroup` → `FlavorQuotas` → `ResourceQuota`。

**为什么按 flavor 分组**：因为不同节点组的资源不可互换。
A100 的 1 张卡和 T4 的 1 张卡，配额不能相加（虽然都叫 `nvidia.com/gpu`）。

> 💡 **补充**：`coveredResources` 是个容易搞错的字段。
> 它声明「这个 group 管哪些资源」，**每个 flavor 都必须给这些资源都配上配额**。
> 少配一个，Kueue 会报 `Misconfigured`，而不是默默给 0。

### 4.2 `QueueingStrategy`：两种排队语义

| 值 | 行为 | 什么时候用 |
|---|---|---|
| `BestEffortFIFO`（默认） | 队首的作业放不下时，**跳过它试后面的** | 吞吐优先，允许小作业插队 |
| `StrictFIFO` | 队首放不下就**卡住整队** | 顺序敏感（如流水线） |

这个选择很关键：`BestEffortFIFO` 能提高利用率，但会导致**大作业饿死**
（和第 03 讲的问题一样）。`StrictFIFO` 保证顺序，但队首一个超大作业会堵住所有人。

### 4.3 `Cohort`：借用的实现

这是 Kueue 最有价值也最难理解的机制。

```yaml
# ClusterQueue A
spec:
  cohortName: shared-pool
  resourceGroups:
    - coveredResources: ["cpu"]
      flavors:
        - name: default
          resources:
            - name: cpu
              nominalQuota: 100      # A 的保底额度

# ClusterQueue B
spec:
  cohortName: shared-pool          # 同一个 cohort
  resourceGroups:
    - coveredResources: ["cpu"]
      flavors:
        - name: default
          resources:
            - name: cpu
              nominalQuota: 50       # B 的保底额度
```

**行为**：

- A 只用 10 核时，B 可以借用 **140 核**（100+50 减去 A 用的 10）
- A 突然要用满 100 核 → **触发抢占**，把 B 的部分作业赶走
- 如果 B 设了 `reclaimable: false` 之类（取决于版本配置），A 可能借不到

**这样设计的收益**：集群总利用率上去了（闲的额度能被用）。
**代价**：被抢占的作业要重跑。

> 💡 **补充**：`Cohort` 的借用是**双向**的，没有「优先级队列」的概念。
> 如果两个队列都想借，谁先到谁先得——这会导致「吵闹邻居」问题。
> 所以生产上通常配合 `FairSharing` 使用，或者把关键业务放在独立 cohort 里（不参与借用）。

---

## 五、`LocalQueue` 为什么要有

看起来 `LocalQueue` 只是 `ClusterQueue` 的一个别名，为什么要多一层？

```yaml
apiVersion: kueue.x-k8s.io/v1beta2
kind: LocalQueue
metadata:
  namespace: team-a
spec:
  clusterQueue: shared-pool      # 指向集群级队列
```

三个理由：

1. **命名空间隔离**：Pod 只能引用**同命名空间**的 `LocalQueue`。
   `ClusterQueue` 是集群级的，不能让每个团队随便引用（否则谁都能用别人的配额）
2. **权限边界**：给团队 `LocalQueue` 的创建权限，但不给 `ClusterQueue` 的
3. **默认队列**：可以标注 `kueue.x-k8s.io/default-queue: "true"`，
   没写 `queueName` 的 Workload 自动落到这个队列

> 💡 **补充**：如果 Pod 没写 `schedulerName` 也没写 `queueName`，
> Kueue 的行为取决于配置（有 `manageJobsWithoutQueueName` 开关）。
> 默认情况下，**不写 queueName 的 Job 不受 Kueue 管理**——直接创建 Pod。
> 这是「我装了 Kueue 但好像没生效」的头号原因。

---

## 六、一个完整的排查路径

把上面的知识串成一张决策表。当你发现「作业不跑」时：

```
1. kubectl get workload -A
   ├─ 没有 Workload
   │   → Kueue 没识别这个 Job 类型
   │   → 查：Job 的 queueName 写了吗？对应的 integration 装了吗？
   └─ 有 Workload
       ↓
2. kubectl get workload <name> -o yaml | grep -A5 conditions
   ├─ QuotaReserved=false, reason=WaitingForQuota
   │   → 配额不够，正常排队
   │   → 查：kubectl get clusterqueue <cq> -o yaml 看 usage vs quota
   ├─ QuotaReserved=false, reason=NoMatchingFlavor
   │   → flavor 的 nodeSelector 没覆盖到节点
   │   → 查：kubectl get resourceflavor -o yaml
   ├─ QuotaReserved=false, reason=Misconfigured
   │   → 引用了不存在的队列/flavor
   └─ QuotaReserved=true, Admitted=false
       → 卡在 AdmissionCheck
       → 查：kubectl get admissioncheck -A 看状态
```

这张表覆盖了 90% 的「Kueue 不工作」问题。

---

## 七、小结

1. **`Workload` 是核心抽象**——把「作业」从「Pod」里拉出来，这是 gang 调度的前提
2. **准入是两阶段的**：`QuotaReserved`（占额度）→ 检查 → `Admitted`（可建 Pod）
3. **配额按 flavor 分组**，因为不同节点组的资源不可互换
4. **`Cohort` 是借用的实现**，收益是利用率，代价是抢占重跑
5. **`LocalQueue` 是权限边界**，不是多余的一层

---

## 下一讲

对象模型讲完了，但有一个问题还没答：

> **Kueue 到底是怎么「判断配额够不够」的？**

它的调度循环长什么样？快照（snapshot）是干什么的？
为什么它需要一个「缓存」来跟踪用量？

第 05 讲会走读 `pkg/scheduler/` 和 `pkg/cache/`，回答：

- `schedule()` 主循环的每一步在做什么（`scheduler.go:394`）
- `nominate()` 和 `nominateWorkload()` 的区别（L1050、L1085）
- 为什么 Kueue 要维护一份「集群资源快照」
- 抢占是怎么选受害者的

这一讲会看到 Kueue 最核心的那几百行代码。
