# Kubernetes v1.36：挂起的 Job 支持可变 Pod 资源（Beta）

> 原文标题：Kubernetes v1.36: Mutable Pod Resources for Suspended Jobs (beta)
> 原文链接：https://kubernetes.io/blog/2026/04/27/kubernetes-v1-36-mutable-pod-resources-for-suspended-jobs/
> 发布日期：2026-04-27
> 原文作者：Kevin Hannon（Red Hat）

---

## 核心要点

- v1.36 把「挂起 Job 的 Pod 模板资源可改」晋级 Beta，`MutablePodResourcesForSuspendedJobs` 特性门控**默认启用**，API server 无需任何额外配置。
- 可变字段只有四个：`containers[*]` 与 `initContainers[*]` 的 `resources.requests` 和 `resources.limits`。
- 改动前提有两条：Job 的 `spec.suspend` 为 `true`；若 Job 曾运行后又被挂起，则 `status.active` 必须为 0（所有活跃 Pod 已终止）。
- 没有引入新 API 类型，只是放宽了 API server 对 suspend 状态下 Job 模板的不可变性校验。
- 动机是批处理与 ML 负载：资源需求在创建 Job 时往往估不准，队列控制器（如 Kueue）此前只能删掉重建 Job，丢掉 metadata、status 与历史。
- 边界：DRA 的 `resourceClaimTemplates` 仍然不可变，需要改动只能单独重建。

## 导读

「Job 的 Pod 模板不可变」是 Kubernetes 里一条非常硬的规则，因为调度与配额都建立在「提交时的资源声明」之上。但批处理场景恰恰相反：一个 ML 训练任务到底该给几张 GPU，往往要等队列控制器看过当前集群容量才知道。v1.36 的做法不是放开不可变性，而是在「挂起」这个安全窗口里开一道口子：Job 没有活跃 Pod 时，允许改 CPU/内存/GPU/扩展资源的 requests 与 limits。本文讲清这个窗口为什么是安全的、四个可变字段与两条前置条件、beta 之后的默认行为，以及与 DRA、`podReplacementPolicy` 交互时的注意事项。

---

Kubernetes v1.36 把「修改挂起 Job 的 Pod 模板中容器资源 requests 与 limits」这一能力晋级为 Beta。该特性在 v1.35 首次以 Alpha 引入，允许队列控制器与集群管理员在 Job 处于挂起状态时——也就是它开始运行或恢复运行之前——调整 CPU、内存、GPU 与扩展资源的配置。

## 为什么挂起的 Job 需要可变的 Pod 资源？

批处理与机器学习工作负载的资源需求，在创建 Job 时往往并不精确已知。最优的资源分配取决于当前集群容量、队列优先级，以及 GPU 之类专用硬件的可得性。

在该特性之前，Job 的 Pod 模板中的资源需求一旦设定便不可变。如果一个像 [Kueue](https://kueue.sigs.k8s.io/) 这样的队列控制器判断某个挂起的 Job 应以不同的资源配置运行，唯一的选择就是删除并重建该 Job，从而丢失所有相关的 metadata、status 或历史。该特性还提供了一种方式：在集群负载很重时，让 CronJob 的某个具体 Job 实例以缩减后的资源缓慢推进，而不是干脆运行不起来。

设想一个最初申请 4 张 GPU 的机器学习训练 Job：

```
apiVersion: batch/v1
kind: Job
metadata:
  name: training-job-example-abcd123
  labels:
    app.kubernetes.io/name: trainer
spec:
  suspend: true
  template:
    metadata:
      annotations:
        kubernetes.io/description: "ML training, ID abcd123"
    spec:
      containers:
      - name: trainer
        image: example-registry.example.com/training:2026-04-23T150405.678
        resources:
          requests:
            cpu: "8"
            memory: "32Gi"
            example-hardware-vendor.com/gpu: "4"
          limits:
            cpu: "8"
            memory: "32Gi"
            example-hardware-vendor.com/gpu: "4"
      restartPolicy: Never
```

一个管理集群资源的队列控制器可能判断只有 2 张 GPU 可用。有了该特性，控制器可以在恢复该 Job 之前更新它的资源 requests：

```
apiVersion: batch/v1
kind: Job
metadata:
  name: training-job-example-abcd123
  labels:
    app.kubernetes.io/name: trainer
spec:
  suspend: true
  template:
    metadata:
      annotations:
        kubernetes.io/description: "ML training, ID abcd123"
    spec:
      containers:
      - name: trainer
        image: example-registry.example.com/training:2026-04-23T150405.678
        resources:
          requests:
            cpu: "4"
            memory: "16Gi"
            example-hardware-vendor.com/gpu: "2"
          limits:
            cpu: "4"
            memory: "16Gi"
            example-hardware-vendor.com/gpu: "2"
      restartPolicy: Never
```

一旦资源更新完成，控制器把 `spec.suspend` 置为 `false` 以恢复该 Job，随后新建的 Pod 会带着调整后的资源规格创建出来。

## 工作原理

Kubernetes API server 专门针对挂起状态的 Job，放宽了 Pod 模板资源字段上的不可变性约束。没有引入新的 API 类型；既有的 Job 与 Pod 模板结构通过放宽校验来容纳这一变化。

可变字段包括：

- `spec.template.spec.containers[*].resources.requests`
- `spec.template.spec.containers[*].resources.limits`
- `spec.template.spec.initContainers[*].resources.requests`
- `spec.template.spec.initContainers[*].resources.limits`

资源更新在满足以下条件时才被允许：

1. Job 的 `spec.suspend` 为 `true`。
2. 对曾经运行过、之后才被挂起的 Job，所有活跃 Pod 必须都已终止（`status.active` 等于 0），资源变更才会被接受。

标准的资源校验依然适用。例如，资源 limits 必须大于或等于 requests；在要求为整数的场合，扩展资源必须以整数指定。

下图是一个 Job 在生命周期中哪些时刻允许改资源：

{{< figure src="/images/posts/kubernetes/722-kubernetes-v1-36-mutable-pod-resources-for-suspended-jobs/01-suspend-window.svg" caption="只有 suspend 且 status.active 为 0 时才接受资源变更；改动只对新创建的 Pod 生效，运行中的 Pod 不会被就地改资源。" >}}

关键点在于「挂起」这个窗口：此时没有任何活跃 Pod 引用该模板，改动不会让正在运行的 Pod 与其声明产生不一致。

> 💡 **译注**：为什么 Kubernetes 对 Pod 模板这么保守，宁可让用户删掉重建 Job？因为资源 requests 不只是个数字，它是调度器的输入，也是配额（ResourceQuota）与优先级（PriorityClass）计费的依据。一旦某个 Pod 已经按 8 核被调度到节点上，再把它声明的 8 核改成 4 核，节点上就会凭空多出 4 核的「幽灵占用」——账实不符。所以「不可变」保护的不是字段本身，而是「调度决策与声明一致」这个不变量。v1.36 的做法是在不破坏这个不变量的前提下放开：只在 `suspend: true` 且 `status.active=0` 时允许改，此刻没有任何 Pod 已经按旧资源被调度，不变量天然成立。理解这一点，就能理解为什么第二条前置条件（等活跃 Pod 全部终止）是必需的而不是保守——它正是把这个窗口重新关严的动作。

## Beta 中有什么新东西

随着在 Kubernetes v1.36 中晋级 Beta，`MutablePodResourcesForSuspendedJobs` 特性门控默认启用。这意味着运行 v1.36 的集群无需在 API server 上做任何额外配置即可使用该特性。

## 试一试

如果你的集群运行 Kubernetes v1.36 或更高版本，该特性默认可用。对 v1.35 集群，需要在 `kube-apiserver` 上启用 `MutablePodResourcesForSuspendedJobs` [特性门控](/docs/reference/command-line-tools-reference/feature-gates/)。

你可以创建一个挂起的 Job、用 `kubectl edit` 或控制器更新其容器资源，然后恢复该 Job 来测试它：

```
# 创建一个挂起的 Job
kubectl apply -f my-job.yaml --server-side

# 编辑资源 requests
kubectl edit job training-job-example-abcd123

# 恢复该 Job
kubectl patch job training-job-example-abcd123 -p '{"spec":{"suspend":false}}'
```

## 注意事项

### 运行中的 Job 被挂起

如果你挂起一个已经在运行的 Job，必须等该 Job **所有**活跃 Pod 终止后才能修改资源。当 `status.active` 大于零时，API server 会拒绝资源变更。这避免了运行中的 Pod 与更新后的 Pod 模板之间出现不一致。

### Pod 替换策略

在可能产生失败 Pod 的 Job 上使用该特性时，考虑设置 `podReplacementPolicy: Failed`。这确保替换用的 Pod 只在前一批 Pod 完全终止之后才被创建，避免新旧 Pod 重叠造成资源争抢。

### ResourceClaim

Dynamic Resource Allocation（DRA）的 `resourceClaimTemplates` 仍然不可变。如果你的工作负载使用 DRA，必须单独重建 claim 模板，才能与资源变更相匹配。

## 参与进来

该特性由 [SIG Apps](https://www.kubernetes.dev/community/community-groups/sigs/apps/) 开发，并得到 [WG Batch](https://www.kubernetes.dev/community/community-groups/wg/batch/) 的输入。随着该特性向 stable 推进，两个小组都欢迎反馈。

你可以通过以下渠道联系：

- Slack 频道 [#sig-apps](https://kubernetes.slack.com/archives/C18NZM5K9)。
- Slack 频道 [#wg-batch](https://kubernetes.slack.com/archives/C032ZE66A2X)。
- [KEP-5440](https://kep.k8s.io/5440) 跟踪议题。

---

## 总结

- **放开的是校验，不是不变量**：没有新 API 类型，只是 API server 在 `suspend: true` 时不再拒绝模板资源变更。「调度决策与声明一致」这条不变量靠「没有活跃 Pod」来保证，而不是靠永久禁止修改。
- **窗口判定很具体**：`spec.suspend == true`，且（若曾运行过）`status.active == 0`。想改资源却收到拒绝，先查 `status.active` 而不是怀疑特性没开。
- **典型使用者是队列控制器**：Kueue 这类系统先挂起、按实际容量重算 requests、再恢复，从此不必删建 Job，Job 的 metadata 与历史得以保留；CronJob 的单个实例也可以降配慢跑而不是直接失败。
- **DRA 不在覆盖范围内**：`resourceClaimTemplates` 仍不可变，涉及 DRA 的工作负载需要另行重建 claim 模板，这部分不会随资源字段一起更新。
- **配合 `podReplacementPolicy: Failed`**：新旧 Pod 不重叠，避免降配后资源账目出现短暂争抢。
- 一句话概括：v1.36 让「资源需求」从提交时的一次性输入，变成队列控制器可以在挂起窗口内重新协商的参数。
