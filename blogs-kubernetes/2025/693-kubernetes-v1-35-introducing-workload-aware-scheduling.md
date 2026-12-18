# Kubernetes v1.35：Workload Aware Scheduling 初探

> 原文标题：Kubernetes v1.35: Introducing Workload Aware Scheduling
> 原文链接：https://kubernetes.io/blog/2025/12/29/kubernetes-v1-35-introducing-workload-aware-scheduling/
> 发布日期：2025-12-29
> 原文作者：Maciej Skoczeń (Google), Dominik Marciński (Google)

---

## 核心要点

- Kubernetes v1.35 引入 `scheduling.k8s.io/v1alpha1` 的 **Workload API**，把多 Pod 应用的调度要求变成结构化、机器可读的对象。
- 首批交付 **gang scheduling**：`podGroups[].policy.gang.minCount` 定义最小成组规模，调度器按 all-or-nothing 语义成组绑定。
- GangScheduling 插件在 `Permit` 关口拦住 Pod，整组找到合法落点才放行；**超时 5 分钟**仍未成组，整组 Pod 全部被拒绝并回到队列。
- **Opportunistic batching** 在 v1.35 已进入 **Beta 且默认开启**，对调度需求完全相同的 Pod 复用可行性计算，无需用户做任何事。
- 启用方式：Workload API 需要 `GenericWorkload` gate（`kube-apiserver` + `kube-scheduler`），gang scheduling 另需 `GangScheduling` gate；batching 若要关掉则用 `OpportunisticBatching` gate。
- 这只是第一阶段：单周期成组调度、workload 级抢占、与 DRA 和 autoscaling 的集成都在路线图上。

## 导读

调度一个 Pod 和调度一整批 Pod，是两件复杂度完全不同的事。训练任务动辄几十个 worker，它们要么同时在同一个机架里跑起来，要么一个都别占资源——半个 gang 跑起来只会浪费 GPU 并可能死锁。过去这类需求要靠自研或外部调度器解决，现在 `kube-scheduler` 开始原生支持。下面讲 Workload API 长什么样、gang 的 Permit 关口如何工作、batching 为什么能白拿性能收益，以及这条路还准备往哪走。

---

调度大型工作负载比调度单个 Pod 复杂且脆弱得多，因为前者往往需要把所有 Pod 放在一起考虑，而不是各送各的。例如调度一个机器学习批处理任务时，你常需要策略性地放置每个 worker，比如放在同一个机架上，才能让整个过程尽可能高效。同时，这类工作负载中的 Pod 在调度视角上通常完全相同，这从根本上改变了调度流程该长什么样。

市面上有很多为高效调度工作负载而定制的调度器，但考虑到工作负载调度对 Kubernetes 用户而言如此普遍和重要，尤其是在 AI 时代用例数量快速增长的背景下，是时候让工作负载成为 `kube-scheduler` 的**一等公民**并原生支持它们了。

## Workload aware scheduling

最近发布的 Kubernetes 1.35 交付了*workload aware scheduling*（工作负载感知调度）改进的第一批内容。这些改进属于一项更大规模的工作，目标是改善工作负载的调度与管理。这项工作会跨越多个 SIG 和多个版本，逐步扩展系统能力，朝向北星目标（north star goal）前进——即在 Kubernetes 中实现无缝的工作负载调度与管理，包括但不限于抢占（preemption）与自动扩缩（autoscaling）。

Kubernetes v1.35 引入了 Workload API，你可以用它描述工作负载的期望形态以及面向调度的要求。同时交付的是 *gang scheduling* 的初始实现，它指示 `kube-scheduler` 以*全有或全无*（all-or-nothing）的方式调度 gang 内的 Pod。最后，我们改进了相同 Pod（通常构成一个 gang）的调度过程，借助 *opportunistic batching* 特性加速这一过程。

> 💡 **译注**：为什么必须把 Workload 做成独立 API，而不是往 Job 上加字段？因为调度的对象是 Pod，而「哪些 Pod 属于同一批、这一批最少要几个」是 Pod 之间的关系，不隶属于某个上层 workload 类型。做成独立的 `scheduling.k8s.io` 资源后，Job、StatefulSet、自定义 CRD 甚至裸 Pod 都能通过 `workloadRef` 指向同一份调度契约，调度器只需理解 Workload 一种抽象。

## Workload API

新的 Workload API 资源属于 `scheduling.k8s.io/v1alpha1` [API 组](/docs/concepts/overview/kubernetes-api/#api-groups-and-versioning "A set of related paths in the Kubernetes API.")。该资源作为多 Pod 应用调度要求的结构化、机器可读定义。面向用户的工作负载（如 Job）定义的是「要运行什么」，而 Workload 资源决定「一组 Pod 应当如何被调度，以及它的放置在其整个生命周期中如何被管理」。

Workload 让你定义一组 Pod 并对它们施加一种调度策略。下面是 gang scheduling 配置的样子：你可以定义一个名为 `workers` 的 `podGroup`，并施加 `gang` 策略，`minCount` 设为 4。

```
apiVersion: scheduling.k8s.io/v1alpha1
kind: Workload
metadata:
  name: training-job-workload
  namespace: some-ns
spec:
  podGroups:
  - name: workers
    policy:
      gang:
        # The gang is schedulable only if 4 pods can run at once
        minCount: 4
```

创建 Pod 时，用新的 `workloadRef` 字段把它们挂到这个 Workload 上：

```
apiVersion: v1
kind: Pod
metadata:
  name: worker-0
  namespace: some-ns
spec:
  workloadRef:
    name: training-job-workload
    podGroup: workers
  ...
```

## gang scheduling 如何工作

`gang` 策略强制*全有或全无*的放置。没有 gang scheduling 时，一个 Job 可能只被部分调度——占着资源却无法真正开跑，导致资源浪费甚至潜在死锁。

当你创建属于某个 gang 调度 pod group 的 Pod 时，调度器的 `GangScheduling` 插件会针对每个 pod group（或称 replica key）独立管理其生命周期：

1. 当你创建 Pod（或由控制器代你创建）时，调度器会阻止它们被调度，直到：
   - 被引用的 Workload 对象已创建。
   - 被引用的 pod group 存在于某个 Workload 中。
   - 该组中处于 pending 状态的 Pod 数量达到你设置的 `minCount`。
2. 一旦足够多的 Pod 到位，调度器尝试为它们寻找落点。但此时它不会立刻绑定到节点，而是让这些 Pod 停在 `Permit` 关口等待。
3. 调度器检查是否已为整个组（至少 `minCount` 个 Pod）找到合法分配：
   - 如果整组都有位置，关口打开，所有 Pod 绑定到节点。
   - 如果在超时时间内（设为 5 分钟）只有一部分组内 Pod 调度成功，调度器会拒绝该组中的**所有** Pod。它们回到队列，把预留的资源让给其他工作负载。

下图示意这条调度路径：

![gang 的关键是 Permit 关口：Pod 已经算好落点但先不绑定，等整组都凑齐才一次性放行，否则在 5 分钟超时后整组回退。](/images/posts/kubernetes/693-kubernetes-v1-35-introducing-workload-aware-scheduling/01-gang-path.svg)

我们想指出：虽然这只是第一个实现，但 Kubernetes 项目坚定地打算在未来版本中改进和扩展 gang scheduling 算法。我们希望能带来的收益包括：为整个 gang 提供单周期（single-cycle）调度阶段、workload 级抢占等等，从而朝北星目标迈进。

## Opportunistic batching

除了显式的 gang scheduling，v1.35 还引入了 *opportunistic batching*。这是一个 Beta 特性，用于降低相同 Pod 的调度延迟。

与 gang scheduling 不同，该特性不需要 Workload API，也不需要用户做任何显式开启动作。它在调度器内部机会性地工作：识别出调度需求完全相同（容器镜像、资源请求、亲和性等）的 Pod。当调度器处理某个 Pod 时，它可以为队列中后续的相同 Pod 复用可行性计算结果，从而显著加速整个过程。

多数用户只要其 Pod 满足下列条件，就能自动受益于这项优化，无需采取任何特殊步骤。

### 限制条件

Opportunistic batching 在特定条件下才生效。`kube-scheduler` 用来寻找落点所涉及的所有字段，在 Pod 之间必须完全相同。此外，使用某些特性会为这些 Pod 关闭 batching 机制，以保证正确性。

注意，你可能需要检查 `kube-scheduler` 的配置，确保它没有在隐式地为你的工作负载关闭 batching。

关于限制条件的更多细节，参见[文档](https://kubernetes.io/docs/concepts/scheduling-eviction/scheduler-perf-tuning/#enabling-opportunistic-batching)。

## 北星愿景

项目有一个宏大的目标：交付 workload aware scheduling。这些新 API 和调度增强只是第一步。在不远的将来，这项工作旨在解决：

- 引入工作负载调度阶段（workload scheduling phase）
- 改进对多节点 [DRA](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/) 和拓扑感知调度的支持
- workload 级抢占
- 改善调度与自动扩缩之间的集成
- 改善与外部工作负载调度器的交互
- 在工作负载的整个生命周期内管理其放置
- 多工作负载调度模拟

以及更多内容。这些重点领域的优先级与实现顺序仍可能变化。请关注后续更新。

## 开始使用

要试用 workload aware scheduling 的改进：

- Workload API：在 `kube-apiserver` 和 `kube-scheduler` 上开启 [`GenericWorkload`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#GenericWorkload) 特性门控，并确保 `scheduling.k8s.io/v1alpha1` [API 组](/docs/concepts/overview/kubernetes-api/#api-groups-and-versioning "A set of related paths in the Kubernetes API.")已启用。
- Gang scheduling：在 `kube-scheduler` 上开启 [`GangScheduling`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#GangScheduling) 特性门控（需要先启用 Workload API）。
- Opportunistic batching：作为 Beta 特性，它在 v1.35 中默认开启。如有需要，可以用 `kube-scheduler` 上的 [`OpportunisticBatching`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#OpportunisticBatching) 特性门控关闭它。

我们鼓励你在测试集群中试用 workload aware scheduling，并分享体验，帮助塑造 Kubernetes 调度的未来。你可以通过以下方式反馈：

- 通过 [Slack（#sig-scheduling）](https://kubernetes.slack.com/archives/C09TP78DV)联系我们。
- 在 [workload aware scheduling 跟踪 issue](https://github.com/kubernetes/kubernetes/issues/132192) 下评论。
- 在 Kubernetes 仓库提交新的 [issue](https://github.com/kubernetes/enhancements/issues)。

## 了解更多

- 阅读 KEP：[Workload API 与 gang scheduling](https://github.com/kubernetes/enhancements/tree/master/keps/sig-scheduling/4671-gang-scheduling) 和 [Opportunistic batching](https://github.com/kubernetes/enhancements/tree/master/keps/sig-scheduling/5598-opportunistic-batching)。
- 关注 [Workload aware scheduling issue](https://github.com/kubernetes/kubernetes/issues/132192) 获取最新进展。

---

## 总结

- **Workload 是调度契约，不是工作负载本体**：它只描述「这组 Pod 怎么调度」，`workloadRef` 把 Pod 挂上去；Job/StatefulSet 依然定义「跑什么」，两者互补而非替代。
- **gang 的代价是尾延迟**：整组必须凑齐才能绑定，意味着最慢的那次落点计算决定整组的启动时间；`minCount` 设得越高，等待和超时回退的概率越大，5 分钟的 Permit 超时是硬边界。
- **batching 是免费的，但可能被配置悄悄关掉**：它是 Beta 默认开启、无需 opt-in 的优化，但要求 Pod 的调度相关字段完全一致，且某些特性会自动为该批 Pod 禁用 batching——发现自己「没享受到加速」时，先查 `kube-scheduler` 配置和文档里的限制清单。
- **版本状态要分清**：Workload API 与 gang scheduling 是 **Alpha**（需 gate），opportunistic batching 是 **Beta**（默认开）；把 Alpha 的东西直接放进生产控制面之前，先确认升级时 API 会变。
- **路线图方向**：接下来是单周期成组调度、workload 级抢占、与 DRA / autoscaling / 外部调度器的集成——目标是让 Kubernetes 原生扛住 AI 训练这类「整批同构 Pod」的调度场景。
