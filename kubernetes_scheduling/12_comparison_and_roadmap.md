# 第 12 讲 · 选型决策树、故障对照表与源码阅读法

> 本讲不再引入新概念，只做三件事：
> **收敛选型**、**给排障表**、**指一条自己读源码的路**。
>
> 所有结论都来自前 11 讲的推导，不再重复论证。

---

## 一、第一问就决定了方向

![第一问：限制还是透支](/images/posts/k8s-sched/ch12/01-decision-first.svg)

很多人选型时列一张「功能对照表」，然后比谁的勾多。这个方法通常是错的，
因为**两个项目解决的根本不是同一类问题**。

真正有效的第一问是：

> **你的目标是「限制谁用多少」，还是「安全地超额使用」？**

| 答案 | 说明 | 方向 |
|---|---|---|
| **限制** | 资源不够，要保证公平/隔离/不超卖 | Kueue、YuniKorn |
| **透支** | 资源其实够，但被预占而闲置，想用起来 | Koordinator |

这一问就把候选砍掉一半。而且两者的失败模式完全不同：

- 限制做错了 → 有人排不上队（可见、可忍）
- 透支做错了 → **线上 SLO 崩**（不可见、难容忍）

所以如果你不确定，**先做限制**。透支是更高阶的优化。

---

## 二、五个问题，按顺序问

![五个问题](/images/posts/k8s-sched/ch12/02-five-questions.svg)

### 问题 1：限制，还是透支？

见上。

### 问题 2：负载是「服务」还是「批」？

| | 服务（长期运行） | 批（跑完就退） |
|---|---|---|
| 关心 | 隔离、延迟稳定 | 吞吐、gang、排队 |
| 典型 | API、网关、数据库 | 训练、Spark、CI |
| 合适 | Kueue（配额）、Koordinator（混部） | YuniKorn、Volcano、KAI、Armada |

### 问题 3：要不要 gang？

「要么全起要么全不起」这个需求，直接排除纯准入方案。

- Kueue **单独使用时不做 gang**（它只管准入，Pod 起来后归调度器）
- 要 gang 必须引入：Volcano / YuniKorn / KAI（或 Kueue + Volcano 组合）

### 问题 4：规模是否极端？

| 极端点 | 触发 | 方案 |
|---|---|---|
| GPU 不可切分 | 一张卡要分给多个小任务 | KAI（FractionalGpu） |
| 百万级短任务 | API 压力超过调度压力 | Armada |
| 层级组织结构 | 部门 → 团队 → 项目 | YuniKorn（队列树） |

### 问题 5：能接受 fork 调度器吗？

这条是**维护成本**的分水岭：

| 方案 | 是否 fork | 升级成本 |
|---|---|---|
| Kueue | ❌ | 极低（纯 CRD + 控制器） |
| YuniKorn | ✅ 自己实现 | 中（跟 K8s API 变化） |
| Volcano | ✅ fork 框架 | 中 |
| Koordinator | ✅ fork 调度器 | 中高（要跟 K8s 版本） |
| KAI | ✅ 自己实现 | 中 |
| Armada | ❌ 绕开（自己一套执行器） | 低（但自建组件多） |

> 💡 **补充**：如果团队里没人能维护一个 fork 的调度器，那**再合适也不要选**。
> 调度器出问题是集群级故障，不是单个服务降级。
> 这是我见过最多的「选型后悔」原因——按功能选了最合适的，但没人能维护。

---

## 三、常见组合（已经被验证过的）

单打独斗很少见，实践中多数是组合：

| 组合 | 场景 | 怎么接 |
|---|---|---|
| **Kueue + 原生调度** | 多租户配额，无 gang | 默认，最省事 |
| **Kueue + Volcano** | 配额 + gang | 要改 `schedulerName` 或 `PodSets` 映射 |
| **Kueue + KAI** | 配额 + GPU 共享 | KAI 有自己的 queue 集成 |
| **Koordinator 全家桶** | 混部 + 配额 | 用 `koord-scheduler` 统一接管 |
| **Volcano + Koordinator** | gang + 混部 | 需确认两者对节点的记账是否一致 |

最后一个组合要特别小心：**两个系统都要改调度决策，容易冲突**。
Volcano 认为节点还有空间，Koordinator 认为该压制了，两者各自记账。
实践上要么用统一的调度器，要么用节点标签把职责分开。

---

## 四、故障对照表：现象 → 原因 → 查哪个组件

这张表是把前 11 讲的排障知识汇总。**按现象查，不要按组件查。**

![排查路径](/images/posts/k8s-sched/ch12/03-troubleshoot-path.svg)

| 现象 | 最可能的原因 | 查什么 |
|---|---|---|
| Pod Pending，**无任何事件** | 卡在准入（Kueue 未放行） | `kubectl get workload -A`，看 conditions |
| Pod Pending，有 `FailedScheduling` | 卡在放置 | 看事件里统计数字最大的那一类 |
| → `Insufficient cpu` | requests 之和超了（不是实际用量） | `kubectl describe node` 看 Allocated resources |
| → `didn't match node affinity` | 标签/亲和性不匹配 | 节点标签、`nodeAffinity` 的 operator |
| → `had untolerated taint` | 缺 toleration | 节点 taint、Pod tolerations |
| → `volume node affinity conflict` | 本地卷绑在别的节点 | PVC 的 `volume.kubernetes.io/selected-node` |
| → `didn't match pod anti-affinity` | 副本数 > 可用域数 | 副本数、`topologyKey` |
| 调度成功但一直 `ContainerCreating` | kubelet 层（不是调度） | 镜像、卷挂载、CNI |
| `Running` 但 `Ready=false` | 探针不过 | `kubectl describe pod` 看 probe 失败 |
| 作业反复重启（被驱逐） | 混部内存回收挑中了它 | `kubectl get events` 找 Evicted；查 `NodeSLO` 阈值 |
| 训练 step 时间抖动 | CPU 被压制，cpuset 变化 | `koordlet` 日志；`NodeMetric` 的 BE 用量 |
| 分到 GPU 但性能只有一半 | 跨 NUMA / 跨 NVLink 域 | GPU 拓扑（`nvidia-smi topo -m`） |
| Kueue 显示 admitted 但 Pod 没起 | AdmissionCheck 卡住 | `kubectl get admissioncheck -A` |
| 队列明明有配额，作业还是等 | quota 被 `QuotaReserved` 但未 admitted 的作业占着 | 查 `QuotaReserved=true, Admitted=false` 的 workload |

> 💡 **补充**：最后一条是我实际遇到过的最隐蔽的问题。
> 一个作业卡在 `AdmissionCheck`（云上开节点很慢），配额一直被它占着，
> 但集群里看不到任何 Pod。**从 Pod 视角完全排不出来**，必须从 Workload 视角看。

---

## 五、怎么自己读这些项目的源码

这套讲义给了你地图，但真要改代码或深入某个机制，还得自己读。
以下是按经验给的建议。

### 5.1 读源码的顺序（通用）

```
1. 从 CRD 类型开始        →  apis/**/*_types.go
   （先知道有哪些字段，再看字段怎么被用）

2. 找主循环               →  搜 "for {" 或 "func.*Reconcile" 或 "func.*schedule"
   （一个项目通常只有一个主循环，其余都是它的辅助函数）

3. 顺着主循环读调用链     →  只读一层，不展开
   （先建立「谁调谁」的骨架，细节留到需要时）

4. 挑一个具体场景追下去   →  比如「一个 Workload 从创建到 Pod 起来」
   （跟着数据流走，比按目录读有效得多）

5. 跳过的东西             →  zz_generated.*、*_test.go、vendor/、client-go/
```

**关键原则：不要按目录顺序读。** 按「一个对象的一生」来读。

### 5.2 各项目的入口文件

| 项目 | 从哪开始 |
|---|---|
| Kueue | `apis/kueue/v1beta2/workload_types.go` → `pkg/scheduler/scheduler.go`（`schedule()`） |
| Koordinator | `apis/extension/qos.go` → `pkg/koordlet/koordlet.go` → `qosmanager/plugins/cpusuppress/cpu_suppress.go` |
| YuniKorn | `pkg/scheduler/objects/queue.go` → `pkg/scheduler/partition.go` |
| Volcano | `pkg/scheduler/actions/factory.go`（8 个 action）→ `plugins/gang/gang.go` |
| KAI | `pkg/scheduler/actions/factory.go` → `pkg/scheduler/gpu_sharing/gpuSharing.go` |
| Armada | `internal/scheduler/`（主循环）→ `internal/executor/` |

### 5.3 三个读源码的技巧

**技巧一：从「日志」反推代码位置**

大部分项目在关键路径有日志。先跑起来，`-v=3` 看日志，
再 `grep` 日志字符串找到代码位置。这比盲翻目录快十倍。

**技巧二：用好 `git log -S`**

想知道「这个字段为什么存在」，用它找引入的提交：

```bash
git log -S "FractionalGpuGroups" --oneline
```

提交信息和 PR 讨论通常解释了设计动机。

**技巧三：看测试用例当文档**

`*_test.go` 里的构造函数调用，比文档准确得多：

```bash
grep -A 30 "func TestSchedule" pkg/scheduler/scheduler_test.go
```

---

## 六、五个最小可用配置

从零搭起来时，最小配置是什么（避免一上来开太多开关）：

### Kueue（只做配额）

```yaml
1. 装 Kueue（含 CRD + controller）
2. 建 ResourceFlavor（可选，不建则用默认）
3. 建 ClusterQueue（配额）
4. 建 LocalQueue（命名空间内）
5. Job 里写 queueName
```

不需要动调度器，不需要改 kubelet。

### Koordinator（只做混部）

```yaml
1. 装 koordlet（DaemonSet）+ koord-manager
2. 装 koord-scheduler
3. 给节点打 label 允许混部
4. 给 Pod 打 QoS label（LS / BE）
5. 配 NodeSLO（BE 上限、内存阈值）
6. Pod 的 schedulerName 改成 koord-scheduler
```

最小验证：只让一个 BE 和一个 LS 跑同节点，观察 BE 的 cpuset 变化。

### Volcano（只做 gang）

```yaml
1. 装 Volcano（含 CRD + scheduler）
2. 建 Queue
3. 作业用 volcano Job（或原生 Job + PodGroup）
4. PodGroup.spec.minMember = N
5. Pod 的 schedulerName 改成 volcano
```

不要一开始就开 `drf` + `proportion` + `binpack` 三个插件。

### YuniKorn（只做队列树）

```yaml
1. 装 yunikorn-core + k8s-shim
2. 写队列配置（queues.yaml），先用 queueconfigchecker 校验
3. Pod 打 label 指定队列
4. schedulerName 改成 yunikorn
```

### KAI（只做 GPU 共享）

```yaml
1. 装 KAI（含 GPU operator 依赖）
2. 建 Queue
3. Pod 声明 GPU 份额（fractional）
4. 选 gpupack 或 gpuspread 之一
```

---

## 七、一张总结图：三层与六个项目

回到第 00 讲的分层，把六个项目放回去：

```
L1 准入层（能不能跑）
  ├── Kueue           配额 + 队列 + 两阶段准入
  └── YuniKorn        队列树（也管 L2）

L2 放置层（放哪）
  ├── kube-scheduler  原生 + Framework 插件
  ├── Volcano         Action + Plugin（gang、DRF）
  ├── YuniKorn        完整调度器（队列树 + gang）
  ├── KAI             GPU 份额 + 拓扑
  └── Armada          绕开 K8s 的批量匹配

L3 执行层（跑起来怎样）
  └── Koordinator      QoS 压制 + 内存回收
```

**读这张图的方法**：
- 你要解决「谁能跑」→ 只看 L1
- 「放哪」→ 看 L2
- 「跑起来互相干扰」→ 看 L3
- **跨层的问题，单个项目都解决不了**

---

## 八、最后：三个判断

学完这套讲义，如果只记三句话，我希望是这三句：

**第一，调度问题的报错是扁平的，原因是分层的。**
拿到任何 Pending，先问「它在哪一层」，而不是「哪个参数配错了」。

**第二，所有调度器都是贪心的，因此都需要补丁。**
K8s 逐个 Pod 决策 → 需要抢占、重调度、gang；
队列按轮决策 → 需要公平、借用、超时。
理解「贪心在哪」和「补了什么」，比记 API 有用。

**第三，选型的约束是「能不能维护」，不是「功能全不全」。**
fork 调度器的维护成本是真实成本。团队撑不住的话，
Kueue 这种「不碰调度器」的方案，往往比功能最全的方案更合适。

---

## 附：本套讲义引用的源码版本

| 项目 | 提交日期 | 关键文件 |
|---|---|---|
| Kueue | 2026-12-21 | `pkg/scheduler/scheduler.go`、`apis/kueue/v1beta2/`、`pkg/cache/scheduler/snapshot.go` |
| Koordinator | 2026-12-16 | `pkg/koordlet/qosmanager/plugins/`、`apis/extension/qos.go`、`apis/slo/v1alpha1/` |
| YuniKorn | 2026-12-21 | `pkg/scheduler/objects/queue.go`、`pkg/scheduler/partition.go` |
| Volcano | 2026-12-21 | `pkg/scheduler/actions/factory.go`、`pkg/scheduler/plugins/gang/gang.go` |
| KAI Scheduler | 2026-12-21 | `pkg/scheduler/actions/factory.go`、`pkg/scheduler/gpu_sharing/gpuSharing.go` |
| Armada | 2026-12-21 | `internal/scheduler/`、`internal/executor/` |

> 调度器项目迭代快，API 版本会变。对照源码时以具体提交为准，
> 不要相信任何「永久有效」的字段名。
