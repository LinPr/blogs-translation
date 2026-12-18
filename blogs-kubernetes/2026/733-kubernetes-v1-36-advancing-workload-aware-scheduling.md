# Kubernetes v1.36：工作负载感知调度的进展

> 原文标题：Kubernetes v1.36: Advancing Workload-Aware Scheduling
> 原文链接：https://kubernetes.io/blog/2026/05/13/kubernetes-v1-36-advancing-workload-aware-scheduling/
> 发布日期：2026-05-13
> 原文作者：Maciej Skoczeń（Google）、Antoni Zawodny（Google）、Matt Matejczyk（Google）、Bartosz Rejman（Google）、Jon Huhn（Microsoft）、Maciej Wyrzuc（Google）、Heba Elayoty（Microsoft）

---

## 核心要点

- v1.36 把 `v1alpha1` 拆成两个 API 并整体替换：**Workload 只做静态模板**，新增的 **PodGroup 承载运行时状态**，二者合在 `scheduling.k8s.io/v1alpha2`。Pod 里的 `workloadRef` 字段被 `schedulingGroup` 取代。
- kube-scheduler 新增**PodGroup 调度周期**：一次取快照、整组评估、原子提交。要么整组绑上去，要么整组退回队列退避重试，不再逐 Pod 串行预留。
- 首次引入**拓扑感知调度**（`PlacementGenerate` / `PlacementScore` 两个新扩展点）与**工作负载感知抢占**（以整个 PodGroup 为抢占者，可跨节点同时腾空间）。
- **DRA 的 ResourceClaim 支持 PodGroup**：一个 `ResourceClaimTemplate` 对整个组只生成一份 `ResourceClaim`，`status.reservedFor` 不再受 256 项上限约束。
- Job controller 与这套 API 打通（`WorkloadWithJob`），但仅限**固定形状**的 Job：`parallelism > 1`、`completionMode: Indexed`、`completions == parallelism`、Pod 模板未设 `schedulingGroup`。
- 全部为 Alpha，需要依次打开 `GenericWorkload`、`GangScheduling`、`TopologyAwareWorkloadScheduling`、`WorkloadAwarePreemption`、`DRAWorkloadResourceClaims`、`WorkloadWithJob` 等门控。

## 导读

AI/ML 训练和批处理任务没法按单 Pod 调度：一个训练 Job 的多个 worker 必须同时就位，否则先起来的几个只是白占资源、还可能把后来者堵死。v1.35 迈出第一步，把 Workload API 和 gang scheduling 做出来；v1.36 做的是架构修正——把「模板」和「运行时状态」彻底拆开，并给调度器一个真正面向整组的调度周期，在此基础上叠了拓扑感知、工作负载感知抢占、DRA 共享和 Job 集成。这篇文章逐项讲了新模型、调度周期的成功/失败语义、算法的已知局限，以及各特性的启用方式。

---

AI/ML 与批处理工作负载带来了超越简单「逐 Pod 调度」的独特挑战。在 Kubernetes v1.35 中，我们推出了第一批*工作负载感知调度*（workload-aware scheduling）改进，包括基础性的 Workload API、构建在 Pod 框架之上的基础 *gang scheduling* 支持，以及用于高效处理相同 Pod 的*机会式批处理*（opportunistic batching）特性。

Kubernetes v1.36 带来了一次显著的架构演进：清晰地分离 API 关注点——Workload API 充当静态模板，而新的 PodGroup API 负责运行时状态。为支撑这一点，`kube-scheduler` 新增了一个*PodGroup 调度周期*，使工作负载的原子化处理成为可能，并为未来的增强打下基础。本次发布还首次推出*拓扑感知调度*与*工作负载感知抢占*的初版实现，以推进调度能力。此外，*面向工作负载的 ResourceClaim 支持*为 PodGroup 解锁了*动态资源分配（[DRA](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/)）*。最后，为了展示真实环境的就绪度，v1.36 交付了 Job controller 与新 API 之间集成的第一阶段。

## Workload 与 PodGroup API 更新

Workload API 现在作为静态模板，而新的 PodGroup API 描述运行时对象。Kubernetes v1.36 在 `scheduling.k8s.io/v1alpha2` [API 组](/docs/concepts/overview/kubernetes-api/#api-groups-and-versioning "A set of related paths in the Kubernetes API.")中引入 Workload 与 PodGroup API，完全取代了此前的 `v1alpha1` API 版本。

在 v1.35 中，Pod 组及其运行时状态是嵌在 Workload 资源内部的。新模型把这些概念解耦：Workload 现在是静态模板对象，而 PodGroup 管理运行时状态。这种分离还提升了性能与可扩展性，因为 PodGroup API 允许状态更新按副本（per-replica）分片。

由于 Workload API 仅作为模板存在，`kube-scheduler` 的逻辑被简化了。调度器可以直接读取 PodGroup——它包含调度器所需的全部信息——而无需 watch 或解析 Workload 对象本身。

下面是更新后的配置示例。工作负载控制器（例如 Job controller）定义 Workload 对象，后者现在充当 Pod 组的静态模板：

```
apiVersion: scheduling.k8s.io/v1alpha2
kind: Workload
metadata:
  name: training-job-workload
  namespace: some-ns
spec:
  # Pod groups are now defined as templates,
  # which contains the PodGroup objects' spec fields.
  podGroupTemplates:
  - name: workers
    schedulingPolicy:
      gang:
        # The gang is schedulable only if 4 pods can run at once
        minCount: 4
```

随后控制器会基于这些模板铸造出运行时的 PodGroup 实例。PodGroup 运行时对象持有真正的调度策略，并引用它由之创建的那个模板。它还带有包含 conditions 的 status，这些 conditions 镜像单个 Pod 的状态，从而反映整个组的整体调度状态：

```
apiVersion: scheduling.k8s.io/v1alpha2
kind: PodGroup
metadata:
  name: training-job-workers-pg
  namespace: some-ns
spec:
  # The PodGroup references the Workload template it originated from.
  # In comparison, .metadata.ownerReferences points to the "true" workload object,
  # e.g., a Job. 
  podGroupTemplateRef:
    workload:
      workloadName: training-job-workload
      podGroupTemplateName: workers
  # The actual scheduling policy is placed inside the runtime PodGroup
  schedulingPolicy:
    gang:
      minCount: 4
status:
  # The status contains conditions mirroring individual Pod conditions.
  conditions:
  - type: PodGroupScheduled
    status: "True"
    lastTransitionTime: 2026-04-03T00:00:00Z
```

最后，为了把新架构与单个 Pod 连接起来，Pod API 中的 `workloadRef` 字段已被 `schedulingGroup` 字段取代。创建 Pod 时，你把它们直接链接到运行时的 PodGroup：

```
apiVersion: v1
kind: Pod
metadata:
  name: worker-0
  namespace: some-ns
spec:
  # The workloadRef field has been replaced by schedulingGroup
  schedulingGroup:
    podGroupName: training-job-workers-pg
  ...
```

通过让 Workload 保持静态模板、同时把 PodGroup 提升为一等独立 API，我们为在未来的 Kubernetes 版本中构建更高级的工作负载调度能力打下了坚实基础。

![三层职责：Workload 是控制器写下的静态模板，PodGroup 是调度器真正读取的运行时对象，Pod 通过 schedulingGroup 挂到 PodGroup 上。ownerReferences 指向的仍是 Job 这类「真正的」工作负载对象。](/images/posts/kubernetes/733-kubernetes-v1-36-advancing-workload-aware-scheduling/01-api-layers.svg)

> 💡 **译注**：为什么要费劲把模板和运行时状态拆开？在 v1alpha1 里，一个 Workload 对象既要当控制器声明的期望形状（会被 watch、被各种 controller 解析），又要在每次调度、每个 Pod 状态变化时被写入——写入就会 bump `resourceVersion`，所有 watch 该对象的组件都会被唤醒。JobSet、LeaderWorkerSet 这类上层控制器可能有上千个副本组，状态写放大直接变成 API server 的压力。拆开之后，模板是几乎只读的，状态写落在可分片的 PodGroup 上，读写两条路径彻底解耦。

## PodGroup 调度周期与 gang scheduling

为了高效管理这类工作负载，kube-scheduler 现在有了一个专门的*PodGroup 调度周期*。调度器不再逐 Pod 顺序评估并预留资源（那有调度死锁的风险），而是把整组当作一次统一操作来评估。

当调度器从调度队列中弹出一个 PodGroup 成员时，无论该组采用哪种具体策略，它都会取回该组其余排队中的 Pod，以确定性的方式对它们排序，然后执行一次原子调度周期：

1. 调度器对集群状态取单次快照，以防止竞态条件，并确保在评估整组时的一致性。
2. 然后它使用 PodGroup 调度算法为组内所有 Pod 寻找有效的 Node 放置，该算法复用标准的基于 Pod 的过滤（filtering）与打分（scoring）阶段。
3. 根据算法的结果，调度决策对整个 PodGroup 原子地生效。

   - 成功：如果找到了放置方案并满足组约束，可调度的成员 Pod 会一起直接进入绑定阶段。其余暂时无法调度的 Pod 会退回调度队列，等待资源可用，以便加入已经调度好的 Pod。

     （注意：如果在其他 Pod 已调度之后又有新 Pod 加入 PodGroup，该周期在评估新 Pod 时会一并考虑已有的 Pod。关键点是，已经分配到 Node 上的 Pod 会保持运行。即使该组在后续周期中无法满足自身要求，调度器也不会取消分配或驱逐它们。）
   - 失败：如果该组无法满足自身要求，整组被视为不可调度。没有任何 Pod 会被绑定，它们会退回调度队列，在退避期之后重试。

这个周期是 *gang scheduling* 的基础。当你的工作负载需要严格的*全有或全无*（all-or-nothing）放置时，`gang` 策略就利用这个周期来避免部分部署——部分部署会导致资源浪费和潜在死锁。

虽然调度器仍会把 Pod 留在 `PreEnqueue` 状态直至满足 `minCount` 要求，但真正的调度阶段现在完全依赖新的 PodGroup 周期。具体来说，在算法执行期间，调度器会校验可调度的 Pod 数量是否满足 `minCount`。如果集群无法容纳所需的最小数量，则没有任何 Pod 被绑定。该组失败，并等待足够资源释放。

![PodGroup 调度周期的五个阶段：聚齐整组后只取一次集群快照，用同一份状态评估所有成员，最后原子提交。任何一步不满足 minCount，整组一起退回队列。](/images/posts/kubernetes/733-kubernetes-v1-36-advancing-workload-aware-scheduling/02-scheduling-cycle.svg)

### 局限性

PodGroup 调度周期的第一个版本带有若干限制：

- 对于基础的*同构*（homogeneous）Pod 组（即所有 Pod 具有相同调度需求，且不存在 Pod 间依赖，如 affinity、anti-affinity 或 topology spread constraint），算法只要存在放置方案就能找到。
- 对于*异构*（heterogeneous）Pod 组，即使解看起来显而易见，也不保证能在存在放置方案时找到它。
- 对于带*Pod 间依赖*的 Pod 组，不保证能在存在放置方案时找到它。

除上述情况外，对于涉及*组内依赖*的场景（例如某个 Pod 的可调度性通过 Pod 间 affinity 依赖另一个组成员），由于算法采用确定性的处理顺序，无论集群状态如何，它都可能找不到放置方案。

## 拓扑感知调度

对于 AI/ML 训练或批处理这类复杂的分布式工作负载，把 Pod 随机铺在集群上会引入显著网络延迟，并拖累整体性能。

拓扑感知调度通过允许你直接在 PodGroup 上定义拓扑约束来解决这个问题，确保其 Pod 被共置于特定的物理或逻辑域内：

```
apiVersion: scheduling.k8s.io/v1alpha2
kind: PodGroup
metadata:
  name: topology-aware-workers-pg
spec:
  schedulingPolicy:
    gang:
      minCount: 4
  # Enforce that the pods are co-located based on the rack topology
  schedulingConstraints:
    topology:
      - key: topology.kubernetes.io/rack
```

在这个例子中，`kube-scheduler` 尝试把 Pod 调度到满足 `rack` 拓扑约束的各种 Node 组合上。然后它根据 PodGroup 利用资源的效率、以及在该域内能成功调度多少 Pod，选择最优的放置方案。

为实现这一点，调度器用一个基于放置（placement）的专用算法扩展了 PodGroup 调度周期，该算法包含三个阶段：

1. 基于组的调度约束生成候选放置（理论上对该 PodGroup 的分配可行的 Node 子集）。拓扑感知调度插件使用新的 `PlacementGenerate` 扩展点来创建这些放置。
2. 评估每个候选放置，确认整个 PodGroup 是否真的能装进去。
3. 对所有可行放置打分，为 PodGroup 选出最合适的那个。拓扑感知调度插件使用新的 `PlacementScore` 扩展点来给这些放置打分。

目前，拓扑感知调度不会为了满足约束而触发 Pod 抢占。不过我们计划在下一个版本中把工作负载感知抢占与拓扑约束集成起来。

Kubernetes v1.36 交付了这个基础版本的拓扑感知调度，而 Kubernetes 项目计划很快扩展其能力。未来的更新将引入多层级拓扑支持、软约束（偏好）、与动态资源分配（DRA）更深度的集成，以及与 `basic` 调度策略配合时更健壮的行为。

## 工作负载感知抢占

为了支持新的 PodGroup 调度周期，Kubernetes v1.36 引入了一种新类型的抢占机制，称为*工作负载感知抢占*（workload-aware preemption）。当一个 PodGroup 无法被调度时，调度器用该机制尝试让这个 PodGroup 的调度变得可能。

与标准逐 Pod 调度周期中使用的默认抢占相比，这个新机制把整个 PodGroup 当作单一的抢占者（preemptor）单位。它不是在每个 Node 上分别评估抢占受害者，而是在整个集群范围内搜索。这允许调度器同时从多个 Node 上抢占 Pod，从而腾出足够空间供之后调度整个 PodGroup。

工作负载感知抢占还直接在 PodGroup API 上引入了两个额外概念：

- PodGroup `priority`，它覆盖组成该 PodGroup 的各个 Pod 自身的优先级。
- PodGroup `disruptionMode`，它决定 PodGroup 内的 Pod 能否被独立抢占，还是必须以*全有或全无*的方式被一起抢占。

在 Kubernetes v1.36 中，这些字段只被工作负载感知抢占机制尊重。参与这组特性的人们希望在未来版本中把这些字段的支持扩展到其他中断源，包括逐 Pod 调度周期中使用的默认抢占。

![默认抢占以单个 Pod 为单位、逐节点寻找受害者，凑不齐整组需要的空间；workload-aware 抢占把 PodGroup 整体当抢占者，可以跨节点同时腾空间。](/images/posts/kubernetes/733-kubernetes-v1-36-advancing-workload-aware-scheduling/03-preemption-compare.svg)

```
apiVersion: scheduling.k8s.io/v1alpha2
kind: PodGroup
metadata:
  name: victim-pg
spec:
  priorityClassName: high-priority
  priority: 1000
  disruptionMode: PodGroup
```

在这个例子中，当调度器在一次工作负载感知抢占周期中把 `victim-pg` 评估为潜在的抢占受害者时，它会用 1000 作为其优先级，并以严格的*全有或全无*方式抢占该 PodGroup。

## 面向工作负载的 DRA ResourceClaim 支持

自 Kubernetes v1.34 正式可用以来，[DRA](/docs/concepts/resource-management/dynamic-resource-allocation/ "A Kubernetes feature for requesting and sharing resources, like hardware accelerators, among Pods.") 已能让 Pod 对 [device](/docs/reference/glossary/?all=true#term-device "Any resource that's directly or indirectly attached your cluster's nodes, like GPUs or circuit boards.")（如 GPU、TPU、NIC）发起细粒度请求。被请求的 device 可以被多个按名称请求同一个 [ResourceClaim](/docs/concepts/resource-management/dynamic-resource-allocation/dra-api/#resourceclaims-templates "Describes the resources that a workload needs, such as devices. ResourceClaims can request devices from DeviceClasses.") 的 Pod 共享。其他请求可以通过 [ResourceClaimTemplate](/docs/concepts/resource-management/dynamic-resource-allocation/dra-api/#resourceclaims-templates "Defines a template for Kubernetes to create ResourceClaims. Used to provide per-Pod or per-PodGroup access to separate, similar resources.") 复制，Kubernetes 会为每个引用该模板的 Pod 生成一个名称不确定的 ResourceClaim。然而，那些需要让特定 Pod 共享特定 device 的大规模工作负载，目前只能自己管理这些独立 ResourceClaim 的创建。

现在，除了 Pod 之外，PodGroup 也可以作为 ResourceClaimTemplate 的可复制单位。对于被某个 PodGroup 的 `spec.resourceClaims` 引用的 ResourceClaimTemplate，Kubernetes 会为整个 PodGroup 生成一个 ResourceClaim，无论组内有多少个 Pod。当某个 Pod 的 `spec.resourceClaims` 中的某个 ResourceClaimTemplate 与其 PodGroup 的 `spec.resourceClaims` 中的某一项匹配时，该 Pod 的 claim 会解析为为 PodGroup 生成的那个 ResourceClaim，而不会再为这个单独的 Pod 生成 ResourceClaim。Workload 对象中的单个 PodGroupTemplate 可以表达这样的资源请求：既为每个不同的 PodGroup 各复制一份，又能在每个组内的 Pod 之间共享。

下面的例子展示了两个 Pod 请求同一个由它们 PodGroup 的 ResourceClaimTemplate 生成的 ResourceClaim：

```
apiVersion: scheduling.k8s.io/v1alpha2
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
  name: topology-aware-workers-pg-pod-1
spec:
  ...
  schedulingGroup:
    podGroupName: training-job-workers-pg
  resourceClaims:
    - name: pg-claim
      resourceClaimTemplateName: my-claim-template
---
apiVersion: v1
kind: Pod
metadata:
  name: topology-aware-workers-pg-pod-2
spec:
  ...
  schedulingGroup:
    podGroupName: training-job-workers-pg
  resourceClaims:
    - name: pg-claim
      resourceClaimTemplateName: my-claim-template
```

此外，被 PodGroup 引用的 ResourceClaim——无论是通过 `resourceClaimName` 还是由 `resourceClaimTemplateName` 生成的 claim——都会为整个 PodGroup 保留。此前，kube-scheduler 只能在 ResourceClaim 的 `status.reservedFor` 字段里列出单个 Pod，而该字段被限制为 256 项。现在，`status.reservedFor` 中的一个 PodGroup 引用可以代表远超 256 个 Pod，从而实现高基数（high-cardinality）的 device 共享。

这些改动合在一起，使得具有复杂拓扑的大规模工作负载能够利用 DRA 做可扩展的 device 管理。

> 💡 **译注**：`reservedFor` 的 256 项上限不是随意定的——它是 etcd 单个对象大小与调度器写放大之间的折衷；每次抢占或绑定都要重写这个列表，列表越长，一次调度要写的字节越多、冲突与重试越多。把一个 PodGroup 塞进这个列表，本质上是把「N 次小写」压成「1 次写」，这是 256 这个数字能被突破的真正原因，而不是把上限调大了。

## 与 Job controller 的集成

在 Kubernetes v1.36 中，Job controller 可以代你创建并管理 Workload 与 PodGroup 对象，使那些代表紧耦合并行应用（例如分布式 AI 训练）的 Job 无需任何额外工具就能被 gang 调度。没有这项集成时，你得自己创建 Workload 和 PodGroup，并把它们的引用接进 Pod 模板。现在，Job controller 原生地自动化了这个过程。

当 [`WorkloadWithJob`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#WorkloadWithJob) 特性门控启用时，Job controller 会自动：

- 为每个符合条件的 Job 创建一个 Workload 以及对应的运行时 PodGroup；
- 在该 Job 创建的每个 Pod 上设置 `.spec.schedulingGroup`，从而让调度器把它们当作一个 gang；
- 把该 Job 设为所生成对象的 owner，以便 Job 被删除时它们被垃圾回收。

### 集成在什么情况下生效？

为了让第一个特性迭代保持可预测，Job controller 只在 Job 具有明确定义的固定形状时才创建 Workload 和 PodGroup：

- `.spec.parallelism` 大于 1
- [`.spec.completionMode`](https://kubernetes.io/docs/concepts/workloads/controllers/job/#completion-mode) 为 `Indexed`
- `.spec.completions` 等于 `.spec.parallelism`
- Pod 模板上尚未设置 `schedulingGroup`

这些条件描述的正是 gang 调度能够推理的那一类 Job：每个 Pod 有稳定身份（`Indexed`），gang 大小在准入时就已知且固定（`parallelism` == `completions`），并且没有其他控制器已经声明调度职责（`schedulingGroup` 字段未设置）。不满足这些条件的 Job 会像以前一样逐 Pod 调度。

如果你自己（例如因为某个上层控制器在管理该工作负载）在 Pod 模板上设置了 `schedulingGroup`，Job controller 就不会动这个 Pod 模板，也不会创建自己的 Workload 或 PodGroup。这让该特性可以安全地在已经使用外部批处理系统的集群中启用。

下面是一个符合 gang 调度条件的 Job 示例：

```
apiVersion: batch/v1
kind: Job
metadata:
  name: training-job
  namespace: job-ns
spec:
  completionMode: Indexed
  parallelism: 4
  completions: 4
  template:
    spec:
      restartPolicy: Never
      containers:
      - name: worker
        image: registry.example/trainer:latest
```

Job controller 会创建一个由该 Job 拥有的 Workload 与 PodGroup，并且它创建的每个 Pod 都带有一个 `.spec.schedulingGroup`，指向生成的 PodGroup。随后这些 Pod 会在能够同时放置全部四个时，通过本文前面描述的 PodGroup 调度周期被一起调度。

### 尚未覆盖的部分

当前约束把这项集成限制在静态的、Indexed 的、完全并行（fully-parallel）的 Job 上。对其他工作负载形状（包括弹性 Job 与其他内置控制器）的支持，记录在 [KEP-5547](https://kep.k8s.io/5547) 中。

在未来的 Kubernetes 版本中，这项集成会扩展到支持更多工作负载控制器，并且当前对 Job 的约束可能会放宽。

## 接下来是什么？

工作负载感知调度的旅程不会就此停止。在 v1.37 中，社区正在积极推进：

- **把 Workload 与 PodGroup API 推进到 Beta**：我们的首要目标是让 Workload 与 PodGroup API 成熟到 Beta 阶段，巩固它们在 Kubernetes 生态中的基础性角色。作为这个毕业过程的一部分，我们还计划引入 `minCount` 的可变性（mutability），以解锁弹性 Job，并让动态工作负载能够高效伸缩。
- **多层级 Workload 层次结构**：为了支持 JobSet 或通过 LeaderWorkerSet（LWS）实现 Disaggregated Inference 这样的复杂现代 AI 工作负载，我们正在扩展架构以支持多层级层次结构。我们打算引入一个新的 API，允许把多个 PodGroup 归组为层级结构，直接映射真实世界工作负载控制器的组织方式。
- **让高级调度特性毕业**：我们专注于推动更广泛的工作负载感知调度生态走向成熟。这包括把拓扑感知调度、工作负载感知抢占等既有特性推进到 Beta 阶段。
- **统一的控制器集成 API**：为了简化采纳，我们正在设计一个控制器集成 API。它将为真实世界的工作负载控制器提供一个统一、标准化的方式来消费工作负载感知调度能力。

这些重点领域的优先级与实现顺序可能会变化。请关注后续更新。

## 快速上手

下面所有工作负载感知调度的改进在 v1.36 中都以 Alpha 特性提供。要尝试它们，你必须配置以下内容：

- 前置条件：Workload 与 PodGroup API 支持。在 `kube-apiserver` 与 `kube-scheduler` 上都启用 [`GenericWorkload`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#GenericWorkload) 特性门控，并确保 `scheduling.k8s.io/v1alpha2` [API 组](/docs/concepts/overview/kubernetes-api/#api-groups-and-versioning "A set of related paths in the Kubernetes API.")已启用。

满足前置条件后，你可以启用具体的特性：

- Gang scheduling：在 `kube-scheduler` 上启用 [`GangScheduling`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#GangScheduling) 特性门控。
- 拓扑感知调度：在 `kube-scheduler` 上启用 [`TopologyAwareWorkloadScheduling`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#TopologyAwareWorkloadScheduling) 特性门控。
- 工作负载感知抢占：在 `kube-scheduler` 上启用 [`WorkloadAwarePreemption`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#WorkloadAwarePreemption) 特性门控（同时需要启用 `GangScheduling`）。
- 面向工作负载的 DRA ResourceClaim 支持：在 `kube-apiserver`、`kube-controller-manager`、`kube-scheduler` 和 `kubelet` 上启用 [`DRAWorkloadResourceClaims`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#DRAWorkloadResourceClaims) 特性门控。
- Workload API 与 Job controller 的集成：在 `kube-apiserver` 与 `kube-controller-manager` 上启用 [`WorkloadWithJob`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#EnableWorkloadWithJob) 特性门控。

我们鼓励你在测试集群中试用工作负载感知调度，并分享你的经验，帮助塑造 Kubernetes 调度的未来。你可以通过以下方式发送反馈：

- 通过 [Slack（#workload-aware-scheduling）](https://kubernetes.slack.com/archives/C0AHLJ0EAEL)联系我们。
- 参加 [SIG Scheduling](https://www.kubernetes.dev/community/community-groups/sigs/scheduling/#meetings) 的会议。
- 在 Kubernetes 仓库提交新的 [issue](https://github.com/kubernetes/kubernetes/issues)。

## 了解更多

要深入了解这些特性的架构与设计，请阅读相关 KEP：

- [Workload API 与 gang scheduling](https://kep.k8s.io/4671)
- [拓扑感知调度](https://kep.k8s.io/5732)
- [工作负载感知抢占](https://kep.k8s.io/5710)
- [面向工作负载的 DRA ResourceClaim 支持](https://kep.k8s.io/5729)
- [Job controller 中的 Workload API 支持](https://kep.k8s.io/5547)

---

## 总结

- **架构变化是主线**：v1.36 真正有价值的不是多出的几个特性，而是把「模板」与「运行时状态」拆开。模板近乎只读，状态写落在可分片的 PodGroup 上——这是后续支持 JobSet、LWS 这类多层级工作负载的前提。
- **调度语义更硬**：PodGroup 周期把 gang 从「靠 PreEnqueue 卡住 + 逐 Pod 预留」升级为「整组评估 + 原子提交」。成功则整组进 binding，失败则整组退回退避，不会留下半启动的资源浪费。
- **已知局限要认**：算法对同构、无 Pod 间依赖的组最可靠；异构组和带组内依赖的组不保证能找到存在的解。上生产前先用真实拓扑做一次可调度性验证，别假设「YAML 写对了就一定能调度」。
- **拓扑感知与抢占是第一版**：拓扑约束目前只有硬约束、不支持多层级，也不触发抢占；`priority` 与 `disruptionMode` 目前只被 workload-aware 抢占读取，其他中断源还不认。
- **Job 集成有明确的适用面**：只有 `parallelism > 1` + `Indexed` + `completions == parallelism` + Pod 模板未设 `schedulingGroup` 的 Job 才会被自动接管。弹性 Job、其他内置控制器尚未覆盖，不要指望现有 CronJob 一开就变成 gang。
- **落地顺序**：先 `GenericWorkload`，再按需叠加 `GangScheduling` → `TopologyAwareWorkloadScheduling` / `WorkloadAwarePreemption`；`DRAWorkloadResourceClaims` 需要四个组件同步打开，`WorkloadWithJob` 需要 apiserver 与 controller-manager 同步打开。版本不一致的混搭会得到各种难以解释的行为。
