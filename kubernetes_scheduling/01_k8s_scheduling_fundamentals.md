# 第 01 讲 · K8s 调度基础：一个 Pod 是怎么被放到节点上的

> 源码依据：`kubernetes/kubernetes` master，`staging/src/k8s.io/api/core/v1/types.go`
> （PodPhase 常量 L3859–3865，PodSpec 调度字段 L4619–4722，ResourceRequirements 注释）
>
> 本讲目标：把「调度」这个词从黑盒拆成可观测的五步，
> 并纠正三个几乎人人都踩过的误解。

---

## 上一讲我们留下了什么

上一讲把调度问题分成了三层（L1 准入 / L2 放置 / L3 执行），并说排查第一步是看
**Pod 有没有 `FailedScheduling` 事件**。

这一讲就扎进 L2：**当一个 Pod 已经有 `FailedScheduling` 事件时，它到底在哪一步被拒的？**

要回答这个问题，得先知道调度器在整条链路的**哪一段**上。

---

## 一、调度只占整条链路的一小段

![Pod 从创建到 Running 的路径](/images/posts/k8s-sched/ch01/01-pod-lifecycle.svg)

一个 Pod 从 `kubectl apply` 到 `Running`，要经过五个阶段：

| 阶段 | 谁在做 | Pod 的 phase | 常见卡点 |
|---|---|---|---|
| 1. 写入 etcd | API Server | `Pending` | 准入 webhook 拒绝、配额超了 |
| 2. 等调度 | kube-scheduler | `Pending` | **没有可用的节点**（本讲主题） |
| 3. 绑定节点 | kube-scheduler 写 `spec.nodeName` | `Pending` | Binding 失败（少见） |
| 4. 拉起容器 | 目标节点的 kubelet | `ContainerCreating` | 镜像拉不到、卷挂不上、沙箱起不来 |
| 5. 就绪 | kubelet + 探针 | `Running` | 探针不过 → 一直不 Ready |

**关键事实：调度只发生在第 2–3 步。** 一旦 `spec.nodeName` 被写入，调度器就再也不管这个 Pod 了。

> 💡 **补充**：这条边界解释了一类非常常见的误判——
> 「Pod 已经 Running 了，为什么服务还是不通？」
> 因为 Running 只表示**容器进程起来了**，不表示**探针通过**、**Service 有端点**、
> 或者**应用已经预热完**。
>
> 排查顺序应该是：`phase` → `Ready` 条件 → `Endpoints` 是否有地址。
> 三者任何一个不满足，问题都不在调度器。

### 为什么调度器不负责「跑起来」

这是有意的设计：调度器是**纯决策组件**，它只写一个字段（`nodeName`），不做任何实际动作。
真正的动作由目标节点的 kubelet 执行。

好处是：调度器可以无状态、可以多副本、可以随时重启——它不需要持有任何运行时状态。
代价是：**调度成功 ≠ 服务可用**，中间还有一段它管不着的路。

---

## 二、五道门：节点是怎么被筛掉的

![一个节点要过的五道门](/images/posts/k8s-sched/ch01/02-five-gates.svg)

调度器给一个 Pod 选节点时，对**每个**节点依次判断五类条件。
任何一条不过，该节点就被排除，最终形成 `0/48 nodes are available: ...` 里那句统计。

下面按「最容易误解」的顺序讲。

### 2.1 第一道门：nodeSelector（最简单，但最容易写错）

```yaml
spec:
  nodeSelector:
    disktype: ssd
```

语义极简：**节点必须有这个标签，且值完全相等**。

源码里它是 `PodSpec.NodeSelector map[string]string`（`staging/src/k8s.io/api/core/v1/types.go:4619`），
就是一个 map，所以**只支持精确匹配**，不支持 `>=`、`in` 这类表达。

容易踩的两个坑：

1. **标签拼写错了不报错**，只是 Pod 永远 Pending，事件里写 `node(s) didn't match Pod's node affinity/selector`
2. **改了节点标签不会触发重调度**——已经运行的 Pod 不会动，只有新建的才受影响

> 💡 **补充**：`nodeSelector` 是「硬」的，没有「偏好」的写法。
> 需要「最好在这些节点、实在不行别的也行」时，必须用 `nodeAffinity` 的 `preferredDuringScheduling`。

### 2.2 第二道门：nodeAffinity（支持软硬两档）

`PodSpec.Affinity *Affinity`（同文件 `:4690`）下面挂了三类亲和性：

```yaml
affinity:
  nodeAffinity:            # 跟节点标签比
    requiredDuringSchedulingIgnoredDuringExecution:   # 硬：必须满足
      nodeSelectorTerms: [...]
    preferredDuringSchedulingIgnoredDuringExecution:  # 软：打分成权重
      - weight: 80
        preference: {...}
  podAffinity: {...}       # 跟「已有 Pod 所在的节点」比
  podAntiAffinity: {...}   # 排斥
```

名字长，但拆开很好记：**`required` / `preferred`** × **`Scheduling` / `IgnoredDuringExecution`**。

- `required...`：不满足就不调度（硬过滤，在 Filter 阶段）
- `preferred...`：满足加分（软偏好，在 Score 阶段）
- `IgnoredDuringExecution`：**只影响调度那一刻**。节点标签后来改了，已运行的 Pod 不会被驱逐

最后这点特别重要，它是理解「为什么需要 descheduler」的关键：
**K8s 的调度决策是一次性的，不持续校正。**

> 💡 **补充**：实际生产里，`podAntiAffinity` 是最容易把集群搞成「大面积 Pending」的字段。
> 比如你写了「同一个 Deployment 的 Pod 不要在同一节点」，但副本数超过节点数——
> 后一半 Pod 永远 Pending。
> 这类问题在事件里只看到 `node(s) didn't match pod anti-affinity rules`，
> 但根因是**副本数 > 可用域数量**，需要改拓扑或改用 `topologySpreadConstraints`。

### 2.3 第三道门：taint / toleration（节点主动拒绝）

方向跟前面相反：前面是 **Pod 挑节点**，这是 **节点拒 Pod**。

```yaml
# 节点上（kubectl taint node n1 gpu=no:NoSchedule）
# Pod 上
spec:
  tolerations:
    - key: "gpu"
      operator: "Equal"
      value: "no"
      effect: "NoSchedule"
```

`Toleration` 的 `effect` 决定「忍受到什么程度」：

| effect | 含义 |
|---|---|
| `NoSchedule` | 新 Pod 不能上来（已在跑的不动） |
| `PreferNoSchedule` | 尽量别来（软约束） |
| `NoExecute` | **已在跑的也要被驱逐**（这是唯一会赶走 Pod 的） |

初学者最常问的：**为什么我加了 toleration，Pod 还是跑到别的节点去了？**

因为 **toleration 只是「允许」，不是「指定」**。
它表示「我能忍受这个污点」，不表示「我要去那台机器」。
要让 Pod 一定去，还得配 `nodeAffinity` 或 `nodeSelector`。

> 💡 **补充**：这个「允许 vs 指定」的差别，是所有 K8s 亲和性配置里最反直觉的一点。
> 记住一句话：**taint/toleration 控制「能不能」，affinity 控制「想不想」。**
> 只加 toleration 不加 affinity，等于「哪儿都能去」，调度器会按自己的评分选。

### 2.4 第四道门：requests 够不够

这一道门是「集群明明有空闲 CPU 却调度失败」的直接原因，值得单独讲。

![requests 与 limits 的分工](/images/posts/k8s-sched/ch01/03-requests-vs-limits.svg)

源码注释写得很明确（`ResourceRequirements.Requests`）：

> requests describes the **minimum** amount of compute resources required.
> **If Requests is omitted for a container, it defaults to Limits** if that is explicitly
> specified, otherwise to an implementation-defined value.

三个要点：

**① 调度只看 requests，完全不看 limits。**
所以「节点还剩 4 核，我 limits 写了 8 核也能跑」——是的，能跑，但调度器只按 requests 算。

**② 不写 requests 时，它默认等于 limits。**
这解释了一类诡异现象：有人只写了 `limits: cpu: 8`，以为很宽松，
结果 Pod 被判成要 8 核，在 4 核节点上永远 Pending。

**③ requests 是「预占」，不是「实际用量」。**
节点上被占用的额度 = 所有 Pod 的 requests 之和，与进程真实吃掉多少无关。
这就是为什么监控显示节点 CPU 使用率 15%，但调度器说「Insufficient cpu」。

> 💡 **补充**：这条是「集群利用率低」的头号原因。
> 大量团队为了安全，把 requests 设成峰值的 2–3 倍；一旦预占满了，
> 后面的 Pod 就排不上，尽管机器闲着。
> 混部（第 06 讲）在经济上成立，本质就是在解决这个「预占与实际用量脱节」的问题——
> 让离线任务去填这些被预占但没用的空洞，同时用节点级隔离保证在线服务不受影响。

### 2.5 第五道门：拓扑与其他插件

剩下的约束由各种插件补齐，常见的有：

- `topologySpreadConstraints`：按拓扑域（zone/hostname）均衡分布
- `PodTopologySpread`：同上的调度器插件实现
- `InterPodAffinity`：Pod 之间的亲和/反亲和
- `NodeUnschedulable`：排除被 `cordon` 的节点
- `TaintToleration`：上面 2.3 的实现
- `VolumeBinding`：有本地卷/PVC 时校验卷能不能挂上（这个很关键，见下）

> 💡 **补充**：`VolumeBinding` 是最容易被忽略的一道门。
> 用 `local` 类型 PV 时，卷已经绑在某个节点上，Pod 只能去那台机器。
> 这时候「CPU 够」但「卷不在这个节点」，报错却是
> `node(s) had volume node affinity conflict`，与 CPU 无关。
> 排查时如果看到这条，别去加机器，去查 PVC 的节点亲和。

---

## 三、三个必须纠正的误解

### 误解一：「调度器会持续优化集群」

**不会。** 调度是**一次性决策**：Pod 绑定后就固定了，除非：
- 你手动删除重建
- 有东西驱逐它（`NoExecute` 污点、抢占、节点压力）
- 你装了 descheduler 主动打散

所以「昨天很均衡，今天全挤在一台机器上」是正常的——
因为新 Pod 是按**当下**的评分选的，而评分是贪心的，不保证全局均衡。

### 误解二：「节点资源够就能调度上」

不够。资源只是五道门里的一道。还有：
- 标签/亲和性（2.1、2.2）
- 污点（2.3）
- 卷的节点亲和（2.5）
- 端口冲突（`hostPort`）

`0/48 nodes are available` 后面那串统计，就是**所有门各自挡掉了多少节点**。
读它的技巧是：**找数字最大的那一条**，那通常才是主因。

### 误解三：「Pending 一定是调度问题」

不一定。区分方法：**看有没有 `FailedScheduling` 事件**。

| 现象 | 说明 |
|---|---|
| 有 `FailedScheduling` | 到了调度器，卡在放置（L2） |
| **没有任何事件**，Pod 一直 Pending | 卡在准入（L1）——可能是 Kueue 的 Workload 没被准入、Quota 不够、或 webhook 拒绝 |
| `ContainerCreating` 卡住 | 已经调度成功，卡在 kubelet（拉镜像/挂卷） |

第二种情况正是第 03 讲要讲的——**当集群引入了队列系统后，Pod 可能根本到不了调度器**。

---

## 四、小结与一个前瞻

本讲建立了三件事：

1. **调度的位置**：只在 Pending → Binding 之间，之后的失败都与它无关
2. **五道门**：selector / affinity / taint / requests / 拓扑与卷，任一不过即出局
3. **三个误解**：不持续优化、资源够也可能调度不上、Pending 不等于调度问题

还留下一个悬念：上面讲的都是「单个 Pod 怎么找节点」。
但真实调度器里，这个过程被拆成了**十几个可插拔的扩展点**（Filter、Score、Reserve、Permit……），
每个扩展点都允许第三方代码介入。

**为什么要拆这么细？** 因为不同场景要在不同时机介入：

- 想在「分配资源前」改主意 → 用 `Reserve`
- 想在「多个候选节点间」排序 → 用 `Score`
- 想在「调度失败后」尝试驱逐别人 → 用 `PostFilter`

这套机制叫 **Scheduling Framework**，是第 02 讲的主题。
理解了它，才能看懂 Kueue、Volcano、Koordinator 这些项目到底是「插入到哪一步」的。

---

## 动手练习

在任意 K8s 集群上（kind/minikube 都行）验证本讲的三个事实：

```bash
# 1) 复现「资源够但排不上」：造一个 requests 超大的 Pod
kubectl run big --image=nginx --overrides='{"spec":{"containers":[{"name":"c","image":"nginx","resources":{"requests":{"cpu":"100"}}}]}}'
kubectl describe pod big | grep -A2 "FailedScheduling"   # 看统计

# 2) 验证 toleration ≠ 指定：给节点打 taint，Pod 加 toleration
#    观察它是否仍可能跑到别的节点

# 3) 验证「调度决策不持续」：改节点标签后，已运行 Pod 不迁移
kubectl label node <node> disktype=ssd --overwrite
kubectl get pod -o wide    # 已运行的没动
```

第 3 个实验的结论，就是 descheduler 存在的理由。

---

## 下一讲

上面留了一个悬念：五道门只是「过滤」，但真实调度器里还有「打分」和「预留」。

具体来说，一个 Pod 从 `Pending` 到绑定，要经过十几个可插拔的扩展点：
`PreFilter` / `Filter` / `PostFilter` / `PreScore` / `Score` / `Reserve` / `Permit` / `PreBind` / `Bind`。

**为什么 K8s 要把一个简单的「选节点」拆成十几步？**

因为不同场景要在不同时机介入：

- 想在「分配资源前」改主意 → `Reserve`
- 想在「多个候选节点间」排序 → `Score`
- 想在「调度失败后」尝试驱逐别人 → `PostFilter`
- 想「等所有 Pod 都到齐再放行」→ `Permit`（这是 gang 调度的唯一挂钩点）

这套机制叫 **Scheduling Framework**。理解了它，才能看懂后面 Kueue、Volcano、
Koordinator 各自「插入到哪一步」——这是第 02 讲的主题。
