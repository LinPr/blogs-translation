# 第 08 讲 · Koordinator QoS 源码：压制公式与内存回收

> 源码依据：`koordinator-sh/koordinator`（2026-12-16）
> - `pkg/koordlet/qosmanager/plugins/cpusuppress/cpu_suppress.go`
>   - `suppressBypassQuotaDeltaRatio = 0.01`（**L52**）
>   - `calculateBESuppressCPU()`（**L136–172**，含公式注释 L155）
> - `pkg/koordlet/qosmanager/plugins/memoryevict/memory_evict.go`
>   - `memoryNeedRelease` 计算（**L289–304**）
>   - 冷却逻辑（`evictCoolingInterval`）
>
> 本讲是混部最硬的一讲：**两个算法，一个公式，一个决策链。**

---

## 上一讲留下的问题

第 07 讲说 `koordlet` 会「算 BE 该被压到多少核」，但没说怎么算。

这个问题不是随便定个值就行的。如果压制量写死（比如「BE 永远只能用 30%」），
那在线服务晚高峰时 BE 还在占 30%，可能就不够；凌晨在线空闲时 BE 也只能用 30%，浪费。

所以正确的做法是：**压制量必须随在线服务的实际用量动态变化。**

源码里这段计算只有三十几行，但设计上非常讲究。

---

## 一、CPU 压制公式

![BE 可用 CPU 的计算](/images/posts/k8s-sched/ch08/01-suppress-formula.svg)

`cpu_suppress.go:155` 的注释把公式写得一清二楚（这是源码自带，不是我推的）：

```
suppress(BE) := node.Capacity * SLOPercent
                - pod(non-BE).Used
                - max(system.Used, node.anno.reserved, node.kubelet.reserved)
```

翻成中文：

> **BE 可用的核数 = 节点总核数 × 策略百分比 − 非 BE 的实际用量 − 系统保留量**

代码实现（`L136–172`）：

```go
func (r *CPUSuppress) calculateBESuppressCPU(node *corev1.Node, nodeMetric float64,
    podMetrics map[string]float64, podMetas []*statesinformer.PodMeta,
    hostApps []slov1alpha1.HostApplicationSpec, hostAppMetrics map[string]float64,
    beCPUUsedThreshold int64, beCPUMinThreshold *int64) *resource.Quantity {

    nodeReserved := helpers.GetNodeResourceReserved(node)
    nodeReservedCPU := float64(nodeReserved.Cpu().MilliValue()) / 1000

    // 算出「非 BE」用了多少：LS + LSR + LSE + SYSTEM + hostApp
    podNonBEUsedCPU, hostAppNonBEUsedCPU, systemUsedCPU := helpers.CalculateFilterPodsUsed(...)

    // nodeBESuppress := capacity × threshold% − pod(non-BE).Used − system.Used
    nodeBESuppress := resource.NewMilliQuantity(
        node.Status.Capacity.Cpu().MilliValue()*beCPUUsedThreshold/100, resource.DecimalSI)
    nodeBESuppress.Sub(*podNonBEUsed)
    nodeBESuppress.Sub(*hostAppNonBEUsed)
    nodeBESuppress.Sub(*systemUsed)
    ...
}
```

### 这个公式的三个设计决策

**决策一：用「容量 × 百分比」而不是「剩余量」**

直觉写法是「BE 用剩下的就行」：
`BE = capacity - LS用量`。

但源码用了 `capacity × 60% - LS用量`。为什么？

因为**要留缓冲**。如果 BE 吃满所有剩余核，在线服务一涨就没空间。
`SLOPercent`（默认常见配 60–65%）是「允许 BE 用到的天花板」，
剩下的 35–40% 是**给在线服务的预留空间 + 缓冲**。

> 💡 **补充**：这个参数是混部调优的第一个旋钮。
> 调大（如 80%）：利用率高，但在线峰值时更容易挤压、SLO 风险大。
> 调小（如 50%）：安全，但 BE 跑得慢、收益小。
>
> 实践中的做法是**按节点分组配不同值**：
> 给核心业务的节点配 50%，给批处理节点配 80%。

**决策二：减的是「实际用量」而不是「requests」**

这一点是混部的核心，也是它和普通 super-sell 的分水岭。

- 用 `requests`：LS 声明 4 核就必须留 4 核，哪怕它只用了 1 核 → 和没混部一样
- 用**实际用量**：LS 用了 1.2 核，剩下的 2.8 核立刻借给 BE → 真正的动态共享

所以 `CalculateFilterPodsUsed` 读的是**监控数据**（`podMetrics`），不是 `Spec`。

**决策三：`max(system.Used, reserved)` 取最大值**

系统组件（kubelet、运行时、CNI）的用量要么用实测值，要么用配置的保留值，
**取大的那个**。这防止系统组件突然涨用量时把 BE 的空间算多了。

---

## 二、为什么不每次都压：1% 规则

源码里有一个很不起眼的常量（`L52`）：

```go
// if destQuota - currentQuota < suppressMinQuotaDeltaRatio * totalCpu; then bypass;
suppressBypassQuotaDeltaRatio = 0.01
```

意思是：**如果这次要调整的幅度小于总核数的 1%，就直接跳过，不做调整。**

为什么？因为改 `cpuset.cpus` 是有代价的：

| 代价 | 原因 |
|---|---|
| cache 失效 | 进程被搬到新核，L1/L2 cache 不在那 |
| TLB shootdown | 换核要刷新地址转换缓存 |
| 调度迁移 | 内核要把进程从旧核迁到新核 |

如果每 15 秒都做一次微小调整（比如从 30 核改成 30.2 核），
就会**持续抖动**，性能反而下降。

> 💡 **补充**：这个 1% 规则是个典型的「工程折扣」——
> 理论上应该精确跟随，实践上必须有死区（deadband）避免震荡。
> 这和温控器的原理一样：温度在目标 ±0.5 度内就不启动压缩机。
>
> 对应到混部：**BE 的实际可用核数会有 1% 的误差**。
> 所以容量规划时不能用「BE 恰好用完 60%」来算，要留出这部分余量。

---

## 三、压制循环

![压制执行链](/images/posts/k8s-sched/ch08/02-suppress-loop.svg)

`cpu_suppress.go:101` 起，`koordlet` 启动一个定时循环：

```go
go wait.Until(r.suppressBECPU, r.interval, stopCh)
```

每一轮做四步：

### 第 1 步：读数据

从 `metricCache` 拿节点和 Pod 的最新用量（不是实时读 `/proc`，而是读缓存，
因为 `koordlet` 有独立的采集循环，频率更高）。

### 第 2 步：算目标

用上面的公式算 `nodeBESuppress`。

### 第 3 步：判是否要调整

- 如果 `目标 - 当前 < 1%` → 跳过
- 如果目标比当前**大**（可以放宽）→ 也要检查，因为放宽后可能马上又要收紧
- 如果碰到 `beCPUMinThreshold`（最小阈值）→ 不低于这个值

### 第 4 步：写 cgroup

```go
func (r *CPUSuppress) applyBESuppressCPUSet(beCPUSet []int32, oldCPUSet []int32) error {
    nodeTopo := r.statesInformer.GetNodeTopo()
    ...
}
```

这一步的关键是 **NUMA 感知**：不是随便选几个核，而是按节点拓扑选，
避免跨 NUMA 访问内存（延迟高很多）。

> 💡 **补充**：NUMA 感知是混部性能的关键细节，也是最容易出问题的地方。
> 如果给 BE 分配了跨 NUMA node 的核，它的内存访问会有一部分走远端（延迟 2–3 倍）。
> 结果就是「BE 明明分到了 30 核，但只跑出 15 核的性能」。
> 这是混部环境里一个经典的「资源给了但没用」现象。

---

## 四、`QoS` 分级的真实差别

![QoS 分级与 cpuset](/images/posts/k8s-sched/ch08/04-qos-cpuset.svg)

第 06 讲列了五个 QoS 类，但它们的差别**不在优先级数字**，而在**cpuset 怎么切**。

| QoS | cpuset 策略 | 受什么影响 |
|---|---|---|
| `LSE` | **独占核**（exclusive） | 完全不受 BE 影响 |
| `LSR` | 独占核，但可被更高级抢占 | 基本不受影响 |
| `LS` | 共享池（shared），与 BE 共用同一批核 | 会受 BE 影响（存在竞争） |
| `BE` | 动态 cpuset，由压制算法决定 | **被压制** |
| `SYSTEM` | 独占核 | 完全保护 |

**关键洞察：`LSE` 和 `LS` 的差别不是「优先级更高」，而是「物理核是否隔离」。**

- `LSE` 的 Pod 跑在专属核上，BE 的 cpuset **不包含**这些核 → 物理无干扰
- `LS` 的 Pod 和 BE 在同一批核上靠 CFS 权重区分 → 有竞争，只是权重不同

> 💡 **补充**：这个差别直接决定了容量。
> `LSE` 的 Pod 会「占着核不用」——即使它只用 10%，那些核也不能给 BE。
> 所以 `LSE` 用得越多，混部收益越小。
>
> 实践原则：**只用 `LSE` 保护真正不能抖的服务**（支付、鉴权、网关），
> 其他都降到 `LS` / `LSR`。很多团队一开始全标 `LSE`，
> 结果发现混部根本没省资源——因为都被独占核锁死了。

### 代码里怎么实现

在 `ResourceQOSStrategy`（`apis/slo/v1alpha1/nodeslo_types.go`）里配置：

```yaml
resourceQOSStrategy:
  lsClass:            # 对应 LS
    cpuQOS:
      enable: true
      cpuPolicy: "None"      # 不独占，走共享
  lsrClass:
    cpuQOS:
      cpuPolicy: "Static"    # 独占核
  lseClass:
    cpuQOS:
      cpuPolicy: "Static"    # 独占核
  beClass:
    cpuQOS:
      cpuPolicy: "None"      # 受压制算法控制
```

`cpuPolicy: Static` 就是「独占」，`None` 就是「共享」。
**这是整个混部策略的核心配置项。**

---

## 五、内存回收：为什么只能杀 Pod

![内存回收的决策链](/images/posts/k8s-sched/ch08/03-memory-evict.svg)

CPU 可以通过「缩小核集合」压制，因为 CPU 是可分时复用的。
**内存不行**——已经分配给进程的内存页，无法「强制拿回来」。

所以在内存压力下，唯一的手段是：**杀掉一些 Pod**。

### 真实算法（`memory_evict.go:283–304`）

```go
nodeMemoryUsed, err := helpers.CollectorNodeMetricLast(m.metricCache, queryMeta, m.metricCollectInterval)
nodeMemoryUsage := int64(nodeMemoryUsed) * 100 / memoryCapacity

// 低于阈值：不动
if nodeMemoryUsage < *thresholdPercent {
    return
}
// 高于阈值：算要释放多少
memoryNeedRelease := memoryCapacity * (nodeMemoryUsage - lowerPercent) / 100
```

翻成公式：

> **要释放的量 = 容量 × （当前使用率 − 目标下限）/ 100**

举例：容量 100Gi，当前用 88%，下限配 70%：

```
要释放 = 100 × (88 - 70)/100 = 18Gi
```

然后挑 BE Pod，凑够 18Gi 就停。

### 三个关键参数

| 参数 | 作用 | 默认倾向 |
|---|---|---|
| `thresholdPercent` | 触发回收的水位 | 常见 85% |
| `lowerPercent` | 回收到这个水位以下 | 常见 70% |
| `evictCoolingInterval` | 两次回收之间的冷却 | 避免连环杀 |

为什么要有 `lowerPercent`？因为如果只回收到 84%（刚好低于 85%），
下一轮马上又超标，形成**反复驱逐**。

> 💡 **补充**：这个「高压线 + 回差」的设计（hysteresis）在所有自控系统里都有：
> 空调 26 度启动、24 度停止。
> 没有回差，系统会在边界上疯狂震荡——对应到混部就是
> 「不停杀 BE Pod、不停重启、集群看起来在抽风」。
>
> 排查这类问题时，看 `kubectl get events` 里驱逐事件的**时间分布**，
> 如果密集且周期性，就是回差配得太小。

### 只杀 BE，不杀 LS

`KillAndEvictPods` 的候选列表是按 QoS 过滤的，**只包含 BE**。

这个保护是硬编码的安全边界：
即使内存 99%，也不会因为「BE 不够杀」而去杀 LS。

代价是：如果真的没有 BE 可杀，节点会 OOM（内核杀，随机）。
所以生产上要**确保节点上始终有一定量的 BE**，或者在 OOM 前触发 `kubelet` 的驱逐。

---

## 六、这一讲最该记住的三个数

| 数值 | 位置 | 含义 |
|---|---|---|
| **60–65%** | `beCPUUsedThreshold` | BE 可用 CPU 的天花板 |
| **1%** | `suppressBypassQuotaDeltaRatio` | 小于这个幅度不调整（防空转） |
| **85% / 70%** | `thresholdPercent` / `lowerPercent` | 内存回收的触发线 / 目标线 |

这三个数是混部调优的**全部旋钮**。其他参数都是辅助。

> 💡 **补充**：调优顺序很重要。常见错误是一上来就调 `beCPUUsedThreshold`。
> 正确的顺序是：
> 1. 先调 `lowerPercent`（决定回收力度），观察 BE 重启频率
> 2. 再调 `thresholdPercent`（决定何时触发），保证有缓冲
> 3. 最后才动 CPU 的 `beCPUUsedThreshold`
>
> 因为 CPU 压制是**平滑的**（可以慢慢调），内存回收是**突发的**（杀 Pod）。
> 先保证内存侧稳定，再优化 CPU 利用率。

---

## 七、小结

1. **CPU 压制公式**：`capacity × SLOPercent − 非BE实际用量 − max(system, reserved)`
2. **减的是实际用量不是 requests**，这是混部与 super-sell 的分水岭
3. **1% 规则**是防空转的工程折扣，代价是 1% 的精度误差
4. **QoS 差别在 cpuset 是否独占**，不在优先级数字
5. **内存只能杀不能压**，靠「高压线 + 回差」避免震荡

---

## 下一讲

混部这条线到这里讲完了。回到调度本身。

前面五讲（Kueue）讲的是「K8s 原生的队列能力不够」。但还有另一条完全不同的路线：

> **如果不用 K8s 原生的调度模型，而是按 YARN 的方式重做一遍呢？**

YuniKorn 就是这条路线。它带着 Hadoop/YARN 的血统，
用**队列树**（而不是平面队列）表达组织层级，用**公平分享**（而不是配额上限）分配资源。

第 09 讲会讲清：

- 队列树怎么表达「部门 → 团队 → 项目」
- 公平分享的权重怎么算（和 Kueue 的配额是两种不同思路）
- YuniKorn 为什么要自己实现调度器（和 Koordinator 一样 fork，但动机不同）
- 它的 `Queue` CRD 和 Kueue 的 `ClusterQueue` 差别在哪

这是理解「调度模型」最重要的一讲，因为它展示了一个**完全不同的设计哲学**。
