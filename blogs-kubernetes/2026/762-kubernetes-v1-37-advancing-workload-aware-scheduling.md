# Kubernetes v1.37：工作负载感知调度的进展

> 原文标题：Kubernetes v1.37: Advancing Workload-Aware Scheduling
> 原文链接：https://kubernetes.io/blog/2026/09/08/kubernetes-v1-37-advancing-workload-aware-scheduling/
> 发布日期：2026-09-08
> 原文作者：Antoni Zawodny（Google）、Bartosz Rejman（Google）、Heba Elayoty（Microsoft）、Jon Huhn（Microsoft）、Maciej Skoczeń（Google）、Maciej Wyrzuc（Google）、Matt Matejczyk（Google）

---

## 核心要点

- 核心的 Workload / PodGroup API 与 gang scheduling 在 v1.37 **整体晋升 Beta**（`scheduling.k8s.io/v1beta1`），同时 `v1alpha2` 被 `v1alpha3` 完全取代，`disruptionMode` 字段命名重构（`PodGroup` → `all`、`Pod` → `single`）。
- 新增 **CompositePodGroup API**（`v1alpha3`）：用树形层级表达多级拓扑约束、层级 gang 与抢占策略，让 JobSet、LeaderWorkerSet 这类高阶编排器有了原生调度支撑。
- gang 的 `minCount` 变为**可变**，控制器可以在运行中调整一个 gang 的最小规模，弹性工作负载得以优雅降级或扩张而不打断已调度的 Pod。
- `WorkloadAwarePreemption` 门控**并入 `GenericWorkload`**；优化后的抢占把「对每个受害者重跑一次调度算法」改成只跑一次，并让默认抢占开始尊重 PodGroup 的 `disruptionMode`。
- 新增 **controller integration API** 与 `workloadbuilder` Go 库，让 out-of-tree 控制器用同一套 building block 描述调度意图；Job API 由此获得显式 `.spec.scheduling` 字段。
- 所有 Beta 与 Alpha 特性**默认关闭**：`GenericWorkload`、`DRAWorkloadResourceClaims`、`TopologyAwareWorkloadScheduling`、`CompositePodGroup`、`WorkloadWithJob`、`PodGroupPreemptionPolicy` 需分别打开，且各门控要求启用的组件不同。

## 导读

AI/ML 训练与复杂批处理工作负载一直在推着 Kubernetes 调度往前走。v1.36 把「模板」和「运行时状态」拆开、给了调度器一个面向整组的调度周期；v1.37 做的是把这套机制**推向可用**：Workload / PodGroup 与 gang scheduling 进入 Beta，抢占并入主门控并被重写，新增 CompositePodGroup 解决多层级问题，再补一套控制器集成 API 让 Job controller 真正吃得下这些能力。这篇文章顺着「API → 调度算法 → 拓扑 → 控制器集成 → DRA」的顺序逐层讲了变更点、YAML 长什么样、以及每个特性要开哪个门控。

---

AI/ML 与复杂批处理工作负载持续推动着 Kubernetes 调度的边界。承接此前版本引入的工作负载中心（workload-centric）基础增强，Kubernetes v1.37 交付了工作负载感知调度（Workload-Aware Scheduling，WAS）进程中的下一个重要里程碑。在这个版本里，支撑 gang scheduling 的核心 Workload 与 PodGroup API，连同工作负载感知抢占（Workload-Aware Preemption，WAP）以及面向 PodGroup 的共享 DRA ResourceClaim，全部晋升 Beta，进一步巩固了它们在 Kubernetes 生态中的位置。

为应对现代高性能分布式工作负载的层级化调度需求，v1.37 引入了全新的 [CompositePodGroup](https://kubernetes.io/docs/concepts/workloads/compositepodgroup-api/) API。这个新 API 允许为复杂、异构的 Pod 组表达多级拓扑约束、gang scheduling 与抢占策略。关键在于，这次架构扩展为那些通常由高阶扩展 API（例如 JobSet 与 LeaderWorkerSet（LWS））管理的先进工作负载结构，打开了原生调度支持的大门。

除了这些 API 新增之外，v1.37 还着眼于简化采纳路径，引入了一组新的*控制器集成 API*（controller integration API）以及 `workloadbuilder` Go 库。它们提供了标准化的 building block，显著简化了 out-of-tree 控制器接入 WAS 能力的方式。借助这些新工具，原生 Job controller 的集成也升级为完整消费扩展后的 WAS API——从而为标准批处理工作负载带来高级调度策略、灵活的中断模式与拓扑感知调度。

## Gang scheduling 与 Workload / PodGroup API

Kubernetes v1.37 交付了一个重要里程碑：[Workload](https://kubernetes.io/docs/concepts/workloads/workload-api/) / [PodGroup](https://kubernetes.io/docs/concepts/workloads/podgroup-api/) API 与 *gang scheduling* 正式晋升 Beta。这次晋升意味着，面向工作负载的原生「全有或全无」调度正在固化为可供更广泛采纳的能力。

本次发布对 API 与 gang scheduling 算法的关键更新包括：

### Beta 晋升与 API 版本变化

核心的 Workload 与 PodGroup API 已晋升到 `v1beta1`，也就是说它们距离 General Availability（GA）只差一步。对于一直在测试这些特性的早期使用者，请注意 alpha 版本的变化：`v1alpha2` 已被 `v1alpha3` 完全取代。这次过渡带来了破坏性变更，目的是清理围绕 `disruptionMode` 的 API 结构。

### PodGroup 原生入队

v1.37 中一项重要的底层改进，是让 PodGroup 成为调度队列中的一等公民。此前，即使某个 Pod 属于某个 PodGroup，所有成员 Pod 也都是各自独立入队的。现在只有顶层的 PodGroup 对象入队。这确保所有 Pod 共享同一套入队行为，也为未来更高级的 PodGroup 入队策略打下基础。

> 💡 **译注**：这一改动影响的是「排队」而不只是「调度」。逐 Pod 入队时，同一个 gang 的成员会在队列里被拆散——队头可能是 A 组的最后一个 Pod 和 B 组的第一个 Pod 交错，抢占与退避的判定因此只能看到局部。改成顶层 PodGroup 入队后，队列里的一项就代表一个完整的调度单位，退避、重试、公平性都按组计算，这也是 CompositePodGroup 那种多层级结构能够成立的前提。

### 通过 minCount 可变实现动态弹性

在更早的迭代中，`minCount` 字段——它决定了要成功调度一个 PodGroup 至少需要多少个 Pod——是严格不可变的。在 v1.37 中，`minCount` 变为可变。这项 API 变化为弹性工作负载解锁了灵活性。控制器现在可以在运行过程中动态调整一个 gang 的最小规模，让工作负载能够优雅降级或扩张，而不打断已经调度好的 Pod。

## 工作负载感知抢占

在 Kubernetes v1.37 中，用于*工作负载感知抢占*的独立 `WorkloadAwarePreemption` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)被并入 `GenericWorkload` 特性门控，成为 gang scheduling 工作的核心组成部分。

工作负载感知抢占的核心概念保持不变，但 v1.36 与 v1.37 之间存在一些差异：

### 性能与最优性

为了确认抢占者能否借助抢占在集群中容身，调度器会模拟移除所有潜在受害者，然后重新运行调度算法；在此之后，它会尝试尽可能多地赦免（reprieve）受害者。在 v1.36 中，每一次赦免都会重新跑一遍调度算法，以验证在赦免该受害者的情况下，算法是否仍能为抢占者找到合法落点。在 v1.37 中，调度算法只运行一次，并基于其输出假定抢占者 Pod 已完成放置；随后赦免检查只验证「在假定抢占者已放置的前提下，该受害者是否仍能在原处运行」。

### 把 PodGroup 当作受害者

v1.36 的一个局限是，针对单个 Pod 的默认抢占并不感知 PodGroup，也不会尊重它们的 `disruptionMode` 字段——即使某个 PodGroup 设置了 `disruptionMode: {all: {}}`，它的单个 Pod 仍然可能被打断。Kubernetes v1.37 移除了这个限制：默认抢占现在会尊重 PodGroup 的 `disruptionMode` 字段。

### `disruptionMode` 字段重命名

在这次 API 晋升 Beta 的过程中，`disruptionMode` 字段被改造，使其命名与 PodGroup 对象解耦，从而在 PodGroup 与 CompositePodGroup 之间保持一致的命名。各模式的变更如下：`PodGroup` 变为 `all`，`Pod` 变为 `single`。

### 对 `preemptionPolicy` 的支持

在 v1.36 中，PodGroup 没有 `preemptionPolicy` 字段。只要组内没有任何 Pod 设置 `preemptionPolicy: Never`，这个 PodGroup 就能执行抢占。在 v1.37 中，启用 [`PodGroupPreemptionPolicy`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#PodGroupPreemptionPolicy) 特性门控后，PodGroup 也拥有了 `preemptionPolicy` 字段。它成为判断一个 PodGroup 能否执行抢占的权威字段。

## CompositePodGroup API

在 Kubernetes v1.36 中，工作负载感知调度已经在静态工作负载模板（Workload）与运行时组状态（PodGroup）之间建立了清晰的分工，但支持的调度策略仅限于单一的扁平分组。Kubernetes v1.37 引入的 CompositePodGroup API 把这个模型扩展到支持层级化的调度需求。

这个 API 允许其消费者以树形层级组织工作负载来表达多级调度需求——层级由 CompositePodGroup 与 PodGroup 对象构成。每个 CompositePodGroup 携带的策略与约束作用于其他组（CompositePodGroup 和/或 PodGroup），这与 PodGroup 为一个扁平 Pod 组管理调度行为的方式类似。调度器会把这样一棵层级树当作一个单一的调度单位，并力求满足该层级内每一个组所指定的要求。

下图是一个两级工作负载里各对象的引用关系：

![Workload 只存模板；控制器据此铸造出运行时对象：根 CompositePodGroup 通过 workloadRef 指向根模板，两个子 PodGroup 用 parentCompositePodGroupName 挂到根上，各自再指向自己的叶子模板。整棵树在调度器眼里是一个单位。](/images/posts/kubernetes/762-kubernetes-v1-37-advancing-workload-aware-scheduling/01-hierarchy.svg)

### 定义工作负载层级

要表达多级调度需求，你需要在 Workload 对象中定义一套模板层级。随后控制器会依据该层级创建对应的 CompositePodGroup 与 PodGroup 对象。

为此，Workload API 扩展了 `spec.compositePodGroupTemplates` 字段。每个 CompositePodGroupTemplate 定义一个父 CompositePodGroup 的模板，并直接嵌套它的子组所派生自的模板（`podGroupTemplates` 和/或 `compositePodGroupTemplates`）。

下面是一个定义了**两级模板层级**的 Workload 对象示例：

```
apiVersion: scheduling.k8s.io/v1beta1
kind: Workload
metadata:
  name: example-workload
  annotations:
    kubernetes.io/description: "Two-level workload hierarchy requiring 4 worker Pods and 1 driver Pod to schedule together."
spec:
  compositePodGroupTemplates:
    - name: workload-root
      schedulingPolicy:
        gang:
          minGroupCount: 2
      podGroupTemplates:
        - name: workers
          schedulingPolicy:
            gang:
              minCount: 4
        - name: driver
          schedulingPolicy:
            gang:
              minCount: 1
```

创建 `example-workload` 之后，控制器可以基于这些模板铸造出对应的运行时组对象：

1. 一个根 CompositePodGroup，引用 `example-workload` 中的 `workload-root` 模板，并携带它的组级调度策略（`minGroupCount: 2` 的 gang scheduling）：

   ```
   apiVersion: scheduling.k8s.io/v1alpha3
   kind: CompositePodGroup
   metadata:
     name: example-root-group
     annotations:
       kubernetes.io/description: "Root group coordinating gang scheduling across child worker and driver PodGroups."
   spec:
     workloadRef:
       workloadName: example-workload
       templateName: workload-root
     schedulingPolicy:
       gang:
         minGroupCount: 2
   ```
2. 两个子 PodGroup 对象（`example-workload-workers` 与 `example-workload-driver`），它们引用 `example-workload` 中各自的叶子模板，并通过 `parentCompositePodGroupName` 链接到根组：

   ```
   apiVersion: scheduling.k8s.io/v1beta1
   kind: PodGroup
   metadata:
     name: example-workload-workers
     annotations:
       kubernetes.io/description: "Worker group requiring at least 4 Pods to be scheduled together."
   spec:
     parentCompositePodGroupName: example-root-group
     workloadRef:
       workloadName: example-workload
       templateName: workers
     schedulingPolicy:
       gang:
         minCount: 4
   ---
   apiVersion: scheduling.k8s.io/v1beta1
   kind: PodGroup
   metadata:
     name: example-workload-driver
     annotations:
       kubernetes.io/description: "Driver group requiring 1 Pod to schedule alongside the workers."
   spec:
     parentCompositePodGroupName: example-root-group
     workloadRef:
       workloadName: example-workload
       templateName: driver
     schedulingPolicy:
       gang:
         minCount: 1
   ```

### 多级 gang scheduling 如何工作

要调度一个层级化的工作负载，`kube-scheduler` 会把整棵组树当作一个统一的调度单位来评估：

- **递归评估**：调度器从根 CompositePodGroup 向下遍历到叶子 PodGroup 对象。在每一层，一个父 CompositePodGroup 只有在它的子组满足其调度策略时（例如使用 gang 策略时至少放置 `minGroupCount` 个子组）才被视为可调度；而每个叶子 PodGroup 必须满足自己的 Pod 级策略（例如使用 gang 策略时至少放置 `minCount` 个成员 Pod）。
- **全有或全无**：一旦找到一组满足根 CompositePodGroup 要求的合法子组组合，整个层级内的 Pod 会被原子地调度并绑定。如果根组无法满足它的策略约束，整个层级都保持不可调度，不会有任何 Pod 被绑定，从而避免部署到一半和死锁。

### 面向 CompositePodGroup API 的工作负载感知抢占

Kubernetes v1.37 把工作负载感知抢占扩展到也支持 CompositePodGroup 层级。具体来说，如果一个 CompositePodGroup 因集群容量不足而无法被调度，调度器可以发起抢占，驱逐优先级更低的工作负载，以便为属于该 CompositePodGroup 的 Pod 腾出空间。

CompositePodGroup 本身也可以被选为抢占对象。为了指定抢占期间期望的行为，工作负载所有者可以在 CompositePodGroup 的 spec 中设置合适的 `disruptionMode`：

- **`single`**：允许 CompositePodGroup 内部的各个子组被独立抢占和打断。这是未设置 `disruptionMode` 时的行为。
- **`all`**：在整个 CompositePodGroup 层级上强制「全有或全无」的中断语义。如果后代子树中有任何 Pod 必须被抢占，调度器会把整个层级内的所有 Pod 一并驱逐。

## 拓扑感知调度

在 Kubernetes v1.37 中，拓扑感知调度扩展到支持复杂的多级工作负载层级，同时也为现有的单层部署带来了性能改进。

### 多级拓扑感知调度

在 Kubernetes v1.36 中，我们引入了基础性的拓扑感知调度，允许直接在 PodGroup 上定义同置（co-location）约束。这对单层分组是有效的，但复杂的分布式工作负载——例如大规模 AI/ML 训练、JobSet 部署，或借助 LeaderWorkerSet（LWS）实现的分离式推理——往往需要同时在多个层级的集群基础设施上做同置。

例如，整个工作负载可能需要运行在同一个可用区内，而该工作负载的不同部分（例如特定的 worker 组或 driver 进程）又需要在特定机架内严格同置。

在 Kubernetes v1.37 中，伴随着全新的 CompositePodGroup API（`scheduling.k8s.io/v1alpha3`），拓扑感知调度扩展为支持*多级拓扑感知调度*。你现在可以通过在组层级的不同层次上指定拓扑约束，来表达复杂的同置需求。

### 自顶向下的拓扑约束求解

在层级化调度过程中，`kube-scheduler` 以**自顶向下**的方式求解多级拓扑约束。具体来说，调度某个子组时被纳入考虑的拓扑域，被限制在父组所处位置对应的那个拓扑域之内。

下图是「可用区 → 机架」的两级求解过程：

![根组在 zone 维度选出候选可用区，各子组的 rack 约束只在这个已选中的 zone 内展开搜索；候选 zone 逐个试，直到某一组合同时满足根组的 minGroupCount 和两个子组的 minCount。](/images/posts/kubernetes/762-kubernetes-v1-37-advancing-workload-aware-scheduling/02-tas-topdown.svg)

### 配置与运行时执行

使用更新后的 Workload API（`scheduling.k8s.io/v1beta1`），你可以直接在 `compositePodGroupTemplates` 中配置多级拓扑约束。在下面的例子里，父模板把整个工作负载约束到单一可用区（`topology.kubernetes.io/zone`），而 `workers` 与 `driver` 两个子模板把各自的 Pod 约束到所选可用区内的机架（`topology.example.com/rack`）：

```
apiVersion: scheduling.k8s.io/v1beta1
kind: Workload
metadata:
  name: multi-level-tas-workload
  namespace: job-ns
  annotations:
    kubernetes.io/description: "Workload defining zone-level co-location for the root group and rack-level co-location for child groups."
spec:
  compositePodGroupTemplates:
  - name: root
    schedulingPolicy:
      gang:
        minGroupCount: 2
    schedulingConstraints:
      topology:
      - key: topology.kubernetes.io/zone
    podGroupTemplates:
    - name: workers
      schedulingPolicy:
        gang:
          minCount: 8
      schedulingConstraints:
        topology:
        - key: topology.example.com/rack
    - name: driver
      schedulingPolicy:
        gang:
          minCount: 1
      schedulingConstraints:
        topology:
        - key: topology.example.com/rack
```

当控制器在运行时创建该工作负载的实例时，它会基于这些模板派生出对应的运行时对象：

1. 引用 `root` 模板的根 CompositePodGroup，携带可用区拓扑约束与层级 gang 调度策略。
2. 两个子 PodGroup 对象（`tas-workload-workers` 与 `tas-workload-driver`），各自通过 spec 中的 `parentCompositePodGroupName` 字段把根 CompositePodGroup 指定为自己的父组：

```
apiVersion: scheduling.k8s.io/v1alpha3
kind: CompositePodGroup
metadata:
  name: tas-workload-root
  namespace: job-ns
  annotations:
    kubernetes.io/description: "Root group constraining the entire workload to a single availability zone."
spec:
  workloadRef:
    workloadName: multi-level-tas-workload
    templateName: root
  schedulingPolicy:
    gang:
      minGroupCount: 2
  schedulingConstraints:
    topology:
    - key: topology.kubernetes.io/zone
---
apiVersion: scheduling.k8s.io/v1beta1
kind: PodGroup
metadata:
  name: tas-workload-workers
  namespace: job-ns
  annotations:
    kubernetes.io/description: "Worker group requiring 8 Pods co-located within a single rack in the selected zone."
spec:
  parentCompositePodGroupName: tas-workload-root
  workloadRef:
    workloadName: multi-level-tas-workload
    templateName: workers
  schedulingPolicy:
    gang:
      minCount: 8
  schedulingConstraints:
    topology:
    - key: topology.example.com/rack
---
apiVersion: scheduling.k8s.io/v1beta1
kind: PodGroup
metadata:
  name: tas-workload-driver
  namespace: job-ns
  annotations:
    kubernetes.io/description: "Driver group requiring 1 Pod placed in a rack within the selected zone."
spec:
  parentCompositePodGroupName: tas-workload-root
  workloadRef:
    workloadName: multi-level-tas-workload
    templateName: driver
  schedulingPolicy:
    gang:
      minCount: 1
  schedulingConstraints:
    topology:
    - key: topology.example.com/rack
```

在调度过程中，调度器会为 `tas-workload-root` 在集群中评估多个候选可用区。对每一个候选可用区，它会按机架拓扑细分节点，从而严格在该可用区之内为 `tas-workload-workers` 与 `tas-workload-driver` 探索可行的机架落点，在做出调度决策之前系统地评估跨可用区与机架的多种组合。

通过允许以层级方式建模拓扑约束，Kubernetes v1.37 提供了一种结构化方法来表达复杂集群基础设施上的多级同置需求。

> 💡 **译注**：这里的关键词是「候选 × 候选」。单层拓扑只需在一种拓扑域里找落点；两级之后，搜索空间变成 zone 候选与 rack 候选的乘积。自顶向下求解的价值在于剪枝：一旦某个 zone 被根组选中，子组就不必再去别的 zone 里试 rack，搜索规模从「全局组合」降到「单个 zone 内的组合」。反过来说，如果根组的候选 zone 很多、每个 zone 的 rack 又很多，评估成本依然可观——这也正是下一节要谈的性能优化为何必要。

### 单层 TAS 的性能改进

除多级层级的 Alpha 引入之外，Kubernetes v1.37 还降低了现有单层拓扑感知调度的落点评估成本。我们正在持续优化 `kube-scheduler` 中落点评估算法的效率，并计划在未来版本带来进一步的性能改进。

## 控制器集成 API

Kubernetes v1.37 引入了新的标准 building block，让每个控制器都能在自己的 API 中暴露相同的调度原语，并共享把它们翻译成调度对象的同一套逻辑。这些原语表达特定的调度行为——例如策略或中断逻辑——同时让字段命名对每个控制器保持灵活。最典型的例子就是原生 Job controller，我们在下一节详细介绍。

以 `WorkloadPodGroup` 为前缀的类型描述一个叶子 Pod 组；以 `WorkloadCompositePodGroup` 为前缀的类型描述一个「组的组」。控制器把它们原样嵌入自己的 API，字段名取什么由自己的领域决定：

- `WorkloadPodGroupSchedulingPolicy`——要么是 `basic`（即标准的逐 Pod 调度），要么是带 `minCount` 的 `gang`。复合变体则接收 `minGroupCount`。
- `WorkloadPodGroupSchedulingConstraints`——该组的 Pod 必须同置于其中的拓扑约束（`topology[].key`）。
- `WorkloadPodGroupDisruptionMode`——`single` 或 `all`，抢占语义如本文前面所述。
- `WorkloadPodGroupResourceClaim`——在该组内共享的 ResourceClaim。

只有「形状」是共享的，因此控制器对自己 API 中这些字段如何命名、如何嵌套保留完全自主权。

下图是这套分层关系：

![控制器自己的 API 只嵌入 building block 的形状；workloadbuilder 负责把 WorkloadItem 树编译成 Workload 模板并铸造出 CompositePodGroup / PodGroup，校验在控制器自己的字段路径上报错。](/images/posts/kubernetes/762-kubernetes-v1-37-advancing-workload-aware-scheduling/03-controller-integration.svg)

**`workloadbuilder` 库**把这些意图变成调度对象。控制器把工作负载描述为一棵 `WorkloadItem` 节点树——有子节点的节点编译成 `CompositePodGroupTemplate`，没有子节点的编译成 `PodGroupTemplate`——并在每个节点上附加自己的默认值与用户提供的 building block。此后，`Validate()` 会把问题按控制器自己 API 中的确切字段路径报回来，`BuildWorkload()` 把树编译成一个 Workload，`NewPodGroup()` 与 `NewCompositePodGroup()` 铸造出运行时组对象。

校验是「默认拒绝」的：控制器通过 `AllowedPolicies` 与 `AllowedDisruptionModes` 声明它实际支持哪些策略与中断模式，任何超出这些列表的内容都会被拒绝。因此，未来版本新增的 building block 会一直不可用，直到某个控制器显式选择支持它。

对于父控制器持有 Workload、并把组的创建委托给子控制器的层级化工作负载，`NewBuilderFromExistingWorkload` 让子控制器只从父级的 Workload 中物化出自己的 PodGroup。

无论是 building block 还是这个库，都没有自己的特性门控；它们通过采纳它们的控制器变成用户可见的能力。原生 Job controller 是第一个这么做的，我们在下一节详细介绍。

## 与 Job controller 的集成

基于新的*控制器集成* API，Job API 现在有了显式的 `.spec.scheduling` 字段，因此你可以直接声明一个 Job 应当如何被调度，而不必依赖 Job controller 从 Job 的形状去推断。这使支持范围远远超出了静态、带索引以及完全并行这三类 Job。

`.spec.scheduling` 由前面描述的 building block 组成：

- `schedulingPolicy`——`basic` 表示标准的逐 Pod 调度，`gang` 表示全有或全无的调度。
- `schedulingConstraints`——Job 的 Pod 必须同置于其中的拓扑域。
- `disruptionMode`——Job 的 Pod 是允许被单独抢占（`single`），还是只能作为整体被抢占（`all`）。
- `resourceClaims`——由 Job 的所有 Pod 共享的 ResourceClaim。

例如：

```
apiVersion: batch/v1
kind: Job
metadata:
  name: distributed-training-job
  annotations:
    kubernetes.io/description: "Distributed Job using explicit WAS scheduling with gang policy and zone topology constraints."
spec:
  parallelism: 8
  completions: 8
  scheduling:
    schedulingPolicy:
      gang: {}                # minCount omitted → defaults to parallelism (8)
    schedulingConstraints:
      topology:
      - key: topology.kubernetes.io/zone
    disruptionMode:
      all: {}
  template:
    spec:
      containers:
      ...
```

省略 `.spec.scheduling`，或者在其中省略 `schedulingPolicy`，都会选中 `basic` 策略——其行为与今天标准的 Job 调度完全一致。

对于它管理的每一个 Job，控制器都会把这份配置编译成一个 Workload 以及一个由该 Job 拥有的 PodGroup，并在它创建的每个 Pod 上设置 `.spec.schedulingGroup.podGroupName`，使调度器把它们当作一个组来处理。创建之后，`.spec.scheduling` 是不可变的，只有一个例外：`schedulingPolicy.gang.minCount` 可以更新，让你能够调整一个正在运行的 gang 的规模。

## 面向工作负载的 DRA ResourceClaim 支持

随着核心 WAS API 逐渐成熟，它们与 [Dynamic Resource Allocation](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/)（DRA）的集成也在成熟。Kubernetes v1.36 引入了 [`DRAWorkloadResourceClaims`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#DRAWorkloadResourceClaims) 特性门控。该特性允许 [ResourceClaim](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-api/#resourceclaims-templates) 被复制并预留给整个 PodGroup，由该组的所有成员 Pod 共享：

```
apiVersion: scheduling.k8s.io/v1beta1
kind: PodGroup
metadata:
  name: training-job-workers-pg
spec:
  ...
  resourceClaims:
    - name: pg-claim
      resourceClaimTemplateName: my-claim-template
---
apiVersion: v1
kind: Pod
metadata:
  name: topology-aware-workers-pg-pod
spec:
  ...
  schedulingGroup:
    podGroupName: training-job-workers-pg
  resourceClaims:
    - name: pg-claim
      resourceClaimTemplateName: my-claim-template
```

在 Kubernetes v1.37 中，`DRAWorkloadResourceClaims` 特性门控晋升 Beta。

这个特性的 API 与核心功能保持不变，但有一处改动消除了关闭该特性时可能出现的一些意外行为。此前，当一个 Pod 的 `spec.resourceClaims` 引用了某个 ResourceClaimTemplate、并且匹配到它所属 PodGroup 的 `spec.resourceClaims` 中同名条目，而 `DRAWorkloadResourceClaims` 特性门控被**关闭**时，系统会为该 Pod（而不是 PodGroup）创建一个 ResourceClaim。在 v1.37 的这种场景下，完全不会创建任何 ResourceClaim。这项改动避免了 Kubernetes 从一个 ResourceClaimTemplate 创建出大量 ResourceClaim、进而可能耗尽 DRA 资源的情况——原本打算由整个 PodGroup 共享的 claim，不该为组内每个 Pod 各复制一份。

更多信息见[特性文档](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-api/#workload-resource-claims)。

## 接下来

[工作负载感知调度工作组](https://www.kubernetes.dev/community/community-groups/wg/workload-aware-scheduling/)（WG WAS）目前正在敲定 Kubernetes v1.38 发布周期的计划。虽然路线图仍在成形中（敬请期待！），以下关键举措已经确定：

- **Workload 与 PodGroup API 晋升 GA**：把工作负载感知调度的核心基础固化为稳定的 Kubernetes API。
- **拓扑感知调度（TAS）与 CompositePodGroup（CPG）晋升 Beta**：把这两项高级落点与层级调度特性带到 Beta 稳定性。
- **控制器集成 building block 晋升 Beta**：进一步打磨集成 API，确保稳固的开发者体验。
- **扩大采纳与集成**：把工作负载感知调度与其他控制器集成，扩展生态，重点关注 [JobSet](https://github.com/kubernetes-sigs/jobset) 这类层级编排器。
- **Kueue 集成**：推动 WAS 与 [Kueue](https://kueue.sigs.k8s.io/) 更紧密地对齐。近期目标是确保 Kueue 充分理解 WAS 特性以实现无缝互操作；长期来看，我们设想 Kueue 把 WAS 作为 gang scheduling 与拓扑感知落点等能力的底层引擎。

## 快速开始

许多工作负载感知调度的改进现在在 v1.37 中以 Beta 特性提供，而新的高级能力以 Alpha 引入。这里的 Beta 与 Alpha 特性都默认关闭，需要手动启用。

**Beta 特性：**

- **Workload API、gang scheduling 与抢占**：[`GenericWorkload`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#GenericWorkload) 特性门控（现在已整合 gang scheduling 与工作负载感知抢占）为 Beta，在 `kube-apiserver`、`kube-controller-manager` 与 `kube-scheduler` 上默认关闭。请确保你的 manifest 已更新为使用 `scheduling.k8s.io/v1beta1` [API 组](/docs/concepts/overview/kubernetes-api/#api-groups-and-versioning "A set of related paths in the Kubernetes API.")。
- **面向工作负载的 DRA ResourceClaim 支持**：在 `kube-apiserver`、`kube-controller-manager`、`kube-scheduler` 与 `kubelet` 上启用 [`DRAWorkloadResourceClaims`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#DRAWorkloadResourceClaims) 特性门控。

**Alpha 特性：**

- **拓扑感知调度**：在 `kube-apiserver` 与 `kube-scheduler` 上启用 [`TopologyAwareWorkloadScheduling`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#TopologyAwareWorkloadScheduling) 特性门控。
- **CompositePodGroup API**：在 `kube-apiserver`、`kube-controller-manager` 与 `kube-scheduler` 上启用 [`CompositePodGroup`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#CompositePodGroup) 特性门控，并确保 `scheduling.k8s.io/v1alpha3` API 版本已启用。注意，在 `kube-controller-manager` 上启用 `CompositePodGroup` 还要求同时启用 [`TopologyAwareWorkloadScheduling`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#TopologyAwareWorkloadScheduling) 特性门控。
- **Workload API 与 Job controller 的集成**：在 `kube-apiserver` 与 `kube-controller-manager` 上启用 [`WorkloadWithJob`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#WorkloadWithJob) 特性门控。
- **PodGroup 的 `preemptionPolicy`**：在 `kube-apiserver` 与 `kube-scheduler` 上启用 [`PodGroupPreemptionPolicy`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#PodGroupPreemptionPolicy) 特性门控。

**控制器集成 API：**

新的 `workloadbuilder` 库可供希望集成 WAS 的 out-of-tree 与 in-tree 控制器开发者使用。它不需要特性门控。你可以在 [`kubernetes/component-helpers`](https://github.com/kubernetes/component-helpers/tree/master/scheduling/schedulingv1/workloadbuilder) 仓库中直接浏览这个库并找到使用示例。

我们鼓励你在测试集群中试用工作负载感知调度，并分享你的经验，帮助塑造 Kubernetes 调度的未来。你可以通过以下方式发送反馈：

- 通过 [Slack（#wg-workload-aware-scheduling）](https://kubernetes.slack.com/archives/C0AHLJ0EAEL)联系我们。
- 参加 [WG Workload-Aware Scheduling](https://www.kubernetes.dev/community/community-groups/wg/workload-aware-scheduling/) 或 [SIG Scheduling](https://www.kubernetes.dev/community/community-groups/sigs/scheduling/#meetings) 的会议。
- 在 Kubernetes 仓库提交新的 [issue](https://github.com/kubernetes/kubernetes/issues)。

## 了解更多

要深入了解这些特性的架构与设计，请阅读相关 KEP：

- [KEP-4671：Kubernetes 中的 Gang Scheduling 支持](https://www.kubernetes.dev/resources/keps/4671/)
- [KEP-5710：工作负载感知抢占](https://www.kubernetes.dev/resources/keps/5710/)
- [KEP-5732：拓扑感知工作负载调度](https://www.kubernetes.dev/resources/keps/5732/)
- [KEP-6012：CompositePodGroup API](https://www.kubernetes.dev/resources/keps/6012/)
- [KEP-6089：WAS 控制器集成 API](https://www.kubernetes.dev/resources/keps/6089/)
- [KEP-5547：WAS 把 Workload API 与 Job controller 集成](https://www.kubernetes.dev/resources/keps/5547/)
- [KEP-5729：DRA 面向工作负载的 ResourceClaim 支持](https://www.kubernetes.dev/resources/keps/5729/)

---

## 总结

- **主线是「从单层到层级」**：v1.36 把模板与运行时状态分开，v1.37 把「一个扁平的组」扩展成「一棵组树」。CompositePodGroup 不是又一个新 API，而是让 JobSet / LWS 这类本来就有层级结构的工作负载能在调度器原生表达，不必再靠扩展组件做二次编排。
- **`minCount` 可变是弹性化的关键**：gang 一旦不可变，任何扩容都意味着「整套拆了重建」。可变之后，控制器可以在不打断已调度 Pod 的前提下调整 gang 规模，这是分布式训练弹性伸缩的前提条件。
- **抢占的改动是三件事叠加**：门控并入 `GenericWorkload`（部署简化）、算法从「每次赦免重跑」改成「跑一次 + 假定抢占者」（性能）、默认抢占开始尊重 `disruptionMode`（语义正确）。三者缺一都会在实践中出问题。
- **`disruptionMode` 的改名必须同步改 YAML**：`PodGroup` → `all`、`Pod` → `single`，这是 v1alpha2 → v1alpha3 的破坏性变更之一。旧文档里的 manifest 迁移时得逐个字段核一遍，`{all: {}}` 与 `{single: {}}` 的语义差别直接决定抢占时是整组一起走还是逐个走。
- **控制器集成才是采纳的杠杆**：只有原生 API 而没有让 out-of-tree 控制器接入的标准路径，生态不会动。`workloadbuilder` 的「默认拒绝」校验设计值得注意：控制器不显式声明支持，新能力就一直不可用，这避免了升级后行为静默改变。
- **门控清单要按组件核对**：`GenericWorkload` 要三个组件、`DRAWorkloadResourceClaims` 要四个、`CompositePodGroup` 在 controller-manager 上还依赖 `TopologyAwareWorkloadScheduling`。只开一半会得到「API 存在但调度器不认」这类难以归因的现象。
