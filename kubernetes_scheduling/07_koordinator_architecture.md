# 第 07 讲 · Koordinator 架构：为什么它必须有两个组件

> 源码依据：`koordinator-sh/koordinator`（2026-12-16）
> - `cmd/` 下的组件清单（koord-scheduler / koordlet / koord-manager / koord-descheduler / koord-runtime-proxy / koord-device-daemon）
> - `apis/slo/v1alpha1/nodemetric_types.go`（`NodeMetricSpec`）
> - `apis/slo/v1alpha1/nodeslo_types.go`（`NodeSLOSpec` 字段）
> - `apis/extension/qos.go:23–28`
>
> 本讲目标：搞清「调度期决策」和「运行期执行」为什么要分开，
> 以及它们之间靠什么传递信息。

---

## 上一讲的悬念

第 06 讲说混部需要三层，第三层是「节点压制」。
但压制有一个前提：**调度器得知道节点上现在有多满。**

这个信息在原生 K8s 里是**拿不到的**。`Node.Status` 只说「已分配 requests 多少」，
不说「实际用了多少」，更不说「BE 占了多少」。

所以 Koordinator 必须自己造一条信息通路。这就决定了它的架构形态。

---

## 一、不是两个组件，是六个

![Koordinator 的组件](/images/posts/k8s-sched/ch07/01-components.svg)

先澄清一个常见误解：Koordinator 不是「一个调度器插件 + 一个 agent」。
看 `cmd/` 目录能看到六个组件：

| 组件 | 角色 | 是否必需 |
|---|---|---|
| `koord-scheduler` | 调度器（原生调度器的**增强版**） | 核心 |
| `koordlet` | 节点 agent，改 cgroup | 核心 |
| `koord-manager` | controller，管 CRD、下发配置 | 核心 |
| `koord-descheduler` | 主动打散/重调度 | 可选 |
| `koord-runtime-proxy` | 容器运行时 hook（改容器配置） | 可选 |
| `koord-device-daemon` | 设备（GPU）拓扑上报 | 可选 |

前三个是必需的核心，后三个按需。

> 💡 **补充**：`koord-scheduler` 容易误解成「挂在原生调度器上的插件」。
> 实际上它是**一个独立的调度器进程**——fork 了 kube-scheduler 的代码，
> 加了自己的插件，然后以「另一个 schedulerName」的身份部署。
>
> 这意味着：**它是一个完整的替代品，不是插件**。
> 你的 Pod 要么用 `default-scheduler`（原生），要么用 `koord-scheduler`，不能同时。
> 这也是为什么 Koordinator 必须跟进 K8s 版本——它维护着一份调度器的 fork。

---

## 二、为什么必须有 `koordlet`

这是本节的核心问题：**节点级隔离为什么不能只靠调度器？**

### 调度器能给的最多是「放在哪」

调度器能做的：
- 决定这个 Pod 去哪台节点
- 决定它和哪些 Pod 做邻居

调度器**做不到**：
- 决定这个 Pod 运行时能用几个核
- 在运行中动态改变它的 CPU 额度
- 在内存压力时杀掉它

这三个都需要**改内核的 cgroup**，而调度器不在节点上。

### `koordlet` 具体在做什么

它是个 DaemonSet，在每个节点上跑，做三件事：

**① 采集**

读 `/proc`、`/sys/fs/cgroup`、cgroup v2 的 `cpu.stat`、`memory.current` 等，
得到每个 Pod 的**实际用量**（不是 requests）。
然后汇总成 `NodeMetric` CRD 上报。

**② 计算**

按策略算出「BE 现在应该被压到多少核」「内存超了多少需要回收几个 Pod」。

**③ 执行**

写 cgroup 文件：
- `cpuset.cpus`（改核集合）
- `cpu.max` / `cpu.cfs_quota_us`（改限额）
- 通过 eviction 接口杀 Pod

> 💡 **补充**：这三步里，**「执行」是最危险的**。
> 改 `cpuset.cpus` 会把进程从一个核集合搬到另一个，如果新集合里没有它的数据，
> 会造成 cache 失效、TLB shootdown，**瞬时性能抖动**。
> 所以 Koordinator 有个 `suppressBypassQuotaDeltaRatio = 0.01` 的常量
> （`cpusuppress/cpu_suppress.go:52`）：如果调整幅度小于总核数的 1%，就直接跳过，避免频繁抖动。
> 这类细节只能从源码里看到，文档不会写。

### 为什么不用 `cgroup` 之外的方案

有人问：能不能用 Kubernetes 原生的 `requests/limits` + HPA 实现混部？

不能，原因是**时间尺度不匹配**：

| 手段 | 生效时间 | 粒度 |
|---|---|---|
| HPA 改副本数 | 秒级到分钟级 | 整个 Deployment |
| VPA 改 requests | 需要重建 Pod | 单个 Pod |
| **cgroup 改额度** | **毫秒级** | 单个容器 |

混部需要在「在线流量涨了」的**毫秒到秒级**内压缩离线。
只有直接写 cgroup 能做到。

---

## 三、`koord-manager`：那些 CRD 是谁在管

`koordlet` 采集的数据不能只存在本地，因为**调度器要用**（跨节点决策）。

所以需要一个中心化的 CRD 存储 + 控制器。这就是 `koord-manager`。

### 两个关键 CRD

**`NodeMetric`**（`apis/slo/v1alpha1/nodemetric_types.go`）

```go
type NodeMetricSpec struct {
    CollectPolicy *NodeMetricCollectPolicy   // 采集策略（间隔、聚合方式）
}
```

它的重点是 **status**（用量数据），spec 只用来配采集策略。

调度器通过读 `NodeMetric`，知道每台节点的**真实负载**，而不是只看 `requests`。

**`NodeSLO`**（`apis/slo/v1alpha1/nodeslo_types.go`）

```go
type NodeSLOSpec struct {
    ResourceUsedThresholdWithBE *ResourceThresholdStrategy  // BE 用量阈值
    ResourceQOSStrategy         *ResourceQOSStrategy        // QoS 策略（cgroup 参数）
    CPUBurstStrategy            *CPUBurstStrategy           // CPU burst 策略
    SystemStrategy              *SystemStrategy             // 系统组件策略
    Extensions                  *ExtensionsMap
    HostApplications            []HostApplicationSpec       // 非容器进程也纳入管理
}
```

这个 CRD 是**策略下发通道**：你在这里配「BE 最多用 60%」，`koordlet` 读它并执行。

> 💡 **补充**：这两个 CRD 的设计揭示了一个重要架构选择——
> **Koordinator 把「策略」和「数据」都放在 K8s API 里，而不是自己的配置中心。**
>
> 好处：可以用 `kubectl` 直接改、可以被 RBAC 控制、可以被 GitOps 管。
> 代价：`NodeMetric` 的数据量大（每节点每 15 秒一条），会给 etcd 压力，
> 所以它只保留最新值（status 被覆盖），不做历史存储。
> 需要历史数据时要另配 Prometheus——这也是为什么 Koordinator 的监控依赖外部 TSDB。

---

## 四、数据流：一次压制是怎么发生的

把组件串起来，走一遍完整链路：

```
1. koordlet 采集
   ├─ 读 /proc、cgroup
   ├─ 得到：node 总用量、每个 Pod 实际用量
   └─ 判断 Pod 的 QoS（从 label 或 Pod 注解读）

2. koordlet 上报
   └─ 写 NodeMetric.status（通过 API Server）

3. koordlet 计算
   ├─ 读 NodeSLO（策略：BE 上限 60%）
   ├─ 算：BE 可用的 cpuset = capacity × 60% − 非BE实际用量 − system
   └─ 若当前 cpuset 比算出来的大 → 需要压制

4. koordlet 执行
   ├─ 写 cgroup：cpuset.cpus（改核集合）
   └─ 或触发 eviction：删 BE Pod（内存场景）

5. koord-scheduler 使用
   ├─ 调度新 Pod 时读 NodeMetric
   ├─ 发现某节点 BE 已占 55%（接近阈值）
   └─ 给这个节点的评分降低 → 尽量不往这放 LS
```

**关键点：这是一个闭环。**

- 调度器根据节点负载决定放不放（前馈）
- `koordlet` 根据实际用量压制 BE（反馈）
- 两者通过 `NodeMetric` 连接

> 💡 **补充**：这个闭环有一个**时间差**风险——`NodeMetric` 有采集间隔（默认 15 秒）。
> 在这 15 秒内，调度器看到的是旧数据，可能把 LS 放到一台刚刚满载的机器上。
>
> 所以混部环境下，**LS 的调度必须留余量**。
> 实践中通常不会把节点的 LS 利用率配到 100%，而是留 10–20% 缓冲，
> 用来吸收这个时间差。

---

## 五、和原生调度器的关系：fork 的代价

这节讲一个不太愉快但必须知道的事实。

`koord-scheduler` 是**原生调度器的 fork**，这意味着：

| 好处 | 代价 |
|---|---|
| 能做原生做不到的事（如按 NodeMetric 打分） | 每个 K8s 版本都要 rebase |
| 完全控制调度逻辑 | 原生调度的新特性要等跟进 |
| 可以用原生插件 | 调试时要区分「原生行为」和「Koordinator 加的」 |

> 💡 **补充**：这个 fork 模式是 Koordinator 与 Kueue 最大的架构差异。
> Kueue **完全不碰调度器**，所以它永远不会因为 K8s 升级而挂；
> 但代价是它做不了节点级的事。
>
> 选型时这是个真实权衡：
> - 只要配额/队列 → Kueue（零维护成本）
> - 要混部/节点级 → 必须 fork（接受 rebase 成本）
>
> 没有「既深入又零成本」的选项。

---

## 六、部署形态

实际部署时（看 Helm chart 或官方文档），你通常会看到：

```yaml
# koordlet：DaemonSet，每个节点一个
kind: DaemonSet
name: koordlet
  # 需要 privileged + hostPID + 挂载 /sys、/proc

# koord-scheduler：Deployment
kind: Deployment
name: koord-scheduler
  # 注意：它和 kube-scheduler 可以共存
  # 通过 schedulerName 区分谁来调度

# koord-manager：Deployment
kind: Deployment
name: koord-manager
  # 管 CRD、webhook、节点状态
```

**关键配置：`schedulerName`。**

```yaml
spec:
  schedulerName: koord-scheduler    # 这个 Pod 由 Koordinator 调度
```

不写 `schedulerName` 的 Pod 仍由原生调度器处理。
所以混部可以**渐进式上线**：先让一部分 Pod 走 `koord-scheduler` 验证。

> 💡 **补充**：渐进上线时有个坑——**同一个节点上如果既有 `default-scheduler` 调的 Pod，
> 又有 `koord-scheduler` 调的，两个调度器会各自记账**，
> 可能都以为节点还有空间，导致超卖失控。
>
> 所以实践上要么全切、要么用节点标签把两类节点分开。

---

## 七、小结

1. **Koordinator 是六个组件**，核心三个：scheduler / koordlet / manager
2. **`koordlet` 不可替代**：只有它能改 cgroup，做到毫秒级压制
3. **`NodeMetric` + `NodeSLO`** 是数据与策略的通道，都放在 K8s API 里
4. **闭环有时间差**（默认 15 秒采集间隔），所以 LS 要留余量
5. **fork 调度器是必要代价**：要节点级能力，就得跟进 K8s 版本

---

## 下一讲

架构清楚了，但最关键的问题还没答：

> **`koordlet` 到底怎么算「BE 该被压到多少核」？**

这不是拍脑袋，而是一个有明确公式的计算，而且公式里有个反直觉的设计：
**压制量不是固定的，它跟着在线服务的实际用量动态变化**。

第 08 讲会走读这段代码（`cpusuppress/cpu_suppress.go:136–172`），
并解释：

- 公式里为什么有 `SLOPercent` 而不是直接用「剩余量」
- 为什么要有 `suppressBypassQuotaDeltaRatio`（1% 跳过阈值）
- 内存回收为什么用「驱逐 Pod」而不是「压缩内存」
- `LSR` / `LSE` / `BE` 在 cgroup 参数上的真实差异

这一讲会看到混部最硬的那部分实现。
