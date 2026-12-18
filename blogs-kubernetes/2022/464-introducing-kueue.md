# 初识 Kueue

> 原文标题：Introducing Kueue
> 原文链接：https://kubernetes.io/blog/2022/10/04/introducing-kueue/
> 发布日期：2022-10-04
> 原文作者：Abdullah Gharaibeh (Google), Aldo Culquicondor (Google)

---

## 核心要点

- Kueue 是 SIG 孵化的开源 Job 排队控制器，把「一批 Pod」当成一个整体来做配额与准入，Pod 级调度仍交给 kube-scheduler、Job 生命周期仍交给 job-controller。
- 它不替换任何现有稳定组件，只借助 Job API 的两个能力落地：`suspend` 字段（决定何时启动）与可变调度指令（在启动前改写 `nodeSelector`，决定落在哪类资源上）。
- 资源模型分三层：ResourceFlavor（label 集合，对应节点类型）、ClusterQueue（真正的资源池与配额）、LocalQueue（namespace 内的指针）。
- 准入只需要对 Job 对象发**一次** update，同时把 `suspend` 置 false 并写入 `nodeSelector`，因此不会把控制面拖垮。
- 选择 spot 还是 on-demand 靠 ClusterQueue 里 flavor 的**顺序**决定，除非 Job 显式声明了对某个 flavor 的亲和性。
- 当时版本要求 Kubernetes v1.22 以上；preemption（抢占）、分层配额、budget 都在路线图上。

## 导读

批处理场景真正的痛点不是「Pod 能不能调度」，而是「谁先用、能用到多少、什么时候该等」。原生 Kubernetes 只给了 ResourceQuota，而配额是在创建时硬性拦截、没有排队概念。Kueue 补的正是这一段：它在 Job 创建后立刻挂起它，等到队首、等到配额能容下，才用一次更新放行。这篇文章讲清它的三条 API 怎么配合、为什么坚持不替换 kube-scheduler，以及一个 spot 与 on-demand 混合的完整例子。

---

无论是在本地还是在云端，集群出于资源使用、配额与成本管理的考虑，总会面临实实在在的约束。不管自动扩缩容能力多强，集群的容量总是有限的。因此，用户希望有一种简单的方式，能够公平且高效地共享资源。

本文介绍 [Kueue](https://github.com/kubernetes-sigs/kueue/tree/main/docs#readme)，一个开源 Job 排队控制器，它把批处理 Job 当作一个整体来管理。Kueue 把 Pod 级编排留给 Kubernetes 中已有的稳定组件，原生支持 Kubernetes [Job](https://kubernetes.io/docs/concepts/workloads/controllers/job/) API，并为集成其他为批处理 Job 自定义的 API 提供了挂载点。

## 为什么需要 Kueue？

Job 排队是在本地与云环境中大规模运行批处理负载的关键能力。Job 排队的主要目标是管理多个租户共享的有限资源池的访问权。它决定哪些 Job 应当等待、哪些可以立即开始，以及它们能使用哪些资源。

最受期待的一些 Job 排队需求包括：

- 用配额与预算来控制谁能用、用什么、上限多少。这不仅在资源固定的本地集群里需要，在云环境中同样需要，以控制开销或控制稀缺资源的使用量。
- 租户之间公平共享资源。为了最大化利用可用资源，分配给闲置租户的未使用配额，应被允许在活跃租户之间公平共享。
- 根据资源可用情况，把 Job 灵活安置到不同资源类型上。这在拥有异构资源的云环境中很重要，比如不同的架构（GPU 或 CPU 型号）以及不同的供给模式（spot 与 on-demand）。
- 支持资源可按需供给的自动扩缩环境。

原生 Kubernetes 并没有解决上面这些需求。一般情况下，Job 一旦创建，job-controller 会立刻创建 Pod，kube-scheduler 则持续尝试把 Pod 分配到节点上。规模一大，这种情况会把控制面拖到崩溃。而且目前也没有好的办法在 Job 级别控制哪些 Job 先拿到哪些资源，无法表达顺序或公平共享。现有的 ResourceQuota 模型不适配这些需求，因为配额是在资源创建时强制实施的，并不存在请求排队。ResourceQuota 的本意是提供一个内建的可靠性机制，让管理员用策略保护集群、避免崩溃。

在 Kubernetes 生态里，已有若干 Job 调度的解决方案。但我们发现这些替代方案存在以下问题中的一个或几个：

- 它们替换了 Kubernetes 已有的稳定组件，例如 kube-scheduler 或 job-controller。这不仅从运维角度有问题，Job API 的重复还会造成生态碎片化、降低可移植性。
- 它们不与自动扩缩集成，或者
- 它们缺少对资源灵活性的支持。

## Kueue 如何工作

在 Kueue 上，我们决定对 Kubernetes 的 Job 排队采取一种不同的思路，它围绕以下几个方面：

- 不重复 Kubernetes 既有稳定组件已经提供的 Pod 调度、自动扩缩与 Job 生命周期管理功能。
- 为现有组件补上缺失的关键特性。例如我们投入改进 Job API，以覆盖更多用例，比如 [IndexedJob](https://kubernetes.io/blog/2021/04/19/introducing-indexed-jobs)，并[修复了长期存在的 Pod 跟踪相关问题](https://kubernetes.io/docs/concepts/workloads/controllers/job/#job-tracking-with-finalizers)。这条路径让特性落地更慢，但我们相信它是更可持续的长期方案。
- 确保与计算资源弹性、异构的云环境兼容。

要让这个思路可行，Kueue 需要一些旋钮来影响这些既有组件的行为，从而有效地管理 Job 何时、在何处启动。我们以两个特性的形式把旋钮加进了 Job API：

- [Suspend 字段](https://kubernetes.io/docs/concepts/workloads/controllers/job/#suspending-a-job)，让 Kueue 能向 job-controller 发出启动或停止 Job 的信号。
- [可变调度指令（Mutable scheduling directives）](https://kubernetes.io/docs/concepts/workloads/controllers/job/#mutable-scheduling-directives)，让 Kueue 能在启动 Job 之前更新它的 `.spec.template.spec.nodeSelector`。这样 Kueue 可以控制 Pod 的安置，同时仍把实际的 Pod-to-node 调度委托给 kube-scheduler。

需要注意，任何自定义的 Job API，只要具备上述两项能力，都能被 Kueue 管理。

> 💡 **译注**：这两个旋钮的分工值得多想一层。`suspend` 管的是**时间**——Job 在队列里时它的 Pod 根本不存在，因此不占调度器资源、也不产生无意义的 Pending 事件；`nodeSelector` 管的是**地点**——Kueue 只写偏好，真正把 Pod 落到节点的仍是 kube-scheduler。这解释了为什么 Kueue 能和一个普通集群共存：它不参与打分和绑定，只是把「还没该启动的」冻住、「该在哪种资源上跑」标注清楚。相比之下，那些自带调度器的排队方案必须接管整个调度循环，这才是运维负担的来源。

### 资源模型

Kueue 定义了新的 API 来满足本文开头提到的需求。三个主要 API 是：

- ResourceFlavor：集群级 API，用于定义可供消费的资源类型（flavor），例如某种 GPU 型号。本质上，ResourceFlavor 是一组 label，镜像了提供这类资源的节点上的 label。
- ClusterQueue：集群级 API，通过为一个或多个 ResourceFlavor 设定配额，来定义资源池。
- LocalQueue：namespace 级 API，用于分组和管理单个租户的 Job。最简单的形式下，LocalQueue 就是指向某个 ClusterQueue 的指针，租户（以 namespace 建模）通过它来启动自己的 Job。

更多细节请查看 [API 概念文档](https://sigs.k8s.io/kueue/docs/concepts)。这三个 API 看起来可能有点多，但 Kueue 的大部分操作都围绕 ClusterQueue 展开；ResourceFlavor 和 LocalQueue 主要是组织性的包装。

![Kueue 的三层资源模型：LocalQueue 是租户入口，ClusterQueue 承载配额与 flavor 顺序，ResourceFlavor 用 label 对应到节点。](/images/posts/kubernetes/464-introducing-kueue/02-resource-model.svg)

### 一个示例用例

设想在云端 Kubernetes 集群上运行批处理负载的如下配置：

- 集群里安装了 [cluster-autoscaler](https://github.com/kubernetes/autoscaler/tree/master/cluster-autoscaler)，用于自动调整集群规模。
- 有两类自动扩缩的节点组，供给策略不同：spot 与 on-demand。每个组的节点通过 label `instance-type=spot` 或 `instance-type=ondemand` 区分。此外，由于不是所有 Job 都能容忍跑在 spot 节点上，这些节点被打上了 `spot=true:NoSchedule` 的 taint。
- 为了在成本与资源可用性之间取得平衡，设想你希望 Job 最多先用掉 1000 核的 on-demand 节点，然后再用掉最多 2000 核的 spot 节点。

作为批处理系统的管理员，你定义两个 ResourceFlavor 来代表这两类节点：

```yaml
---
apiVersion: kueue.x-k8s.io/v1alpha2
kind: ResourceFlavor
metadata:
  name: ondemand
  labels:
    instance-type: ondemand
---
apiVersion: kueue.x-k8s.io/v1alpha2
kind: ResourceFlavor
metadata:
  name: spot
  labels:
    instance-type: spot
taints:
- effect: NoSchedule
  key: spot
  value: "true"
```

然后通过创建一个 ClusterQueue 来定义配额：

```yaml
apiVersion: kueue.x-k8s.io/v1alpha2
kind: ClusterQueue
metadata:
  name: research-pool
spec:
  namespaceSelector: {}
  resources:
  - name: "cpu"
    flavors:
    - name: ondemand
      quota:
        min: 1000
    - name: spot
      quota:
        min: 2000
```

注意 ClusterQueue 资源里 flavor 的**顺序**很重要：除非 Job 显式声明了对特定 flavor 的亲和性，否则 Kueue 会按这个顺序尝试把 Job 装进可用的配额。

为每个 namespace 定义一个指向上面那个 ClusterQueue 的 LocalQueue：

```yaml
apiVersion: kueue.x-k8s.io/v1alpha2
kind: LocalQueue
metadata:
  name: training
  namespace: team-ml
spec:
  clusterQueue: research-pool
```

管理员只需创建一次上述配置。批处理用户可以通过列出自己 namespace 中的 LocalQueue，找到被允许提交的队列。命令类似：`kubectl get -n my-namespace localqueues`

要提交工作，创建一个 Job 并设置 `kueue.x-k8s.io/queue-name` 注解：

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  generateName: sample-job-
  annotations:
    kueue.x-k8s.io/queue-name: training
spec:
  parallelism: 3
  completions: 3
  template:
    spec:
      tolerations:
      - key: spot
        operator: "Exists"
        effect: "NoSchedule"
      containers:
      - name: example-batch-workload
        image: registry.example/batch/calculate-pi:3.14
        args: ["30s"]
        resources:
          requests:
            cpu: 1
      restartPolicy: Never
```

Job 一创建，Kueue 就会介入把它挂起。等这个 Job 到了 ClusterQueue 的队首，Kueue 会检查 Job 请求的资源能否装进可用配额，从而判断它是否可以启动。

在上面的例子里，该 Job 能容忍 spot 资源。如果此前已被准入的 Job 占满了现有的 on-demand 配额，但 spot 配额还有剩余，Kueue 就会用 spot 配额来准入这个 Job。Kueue 做到这一点只需对 Job 对象发起一次更新：

- 把 `.spec.suspend` 标志改为 false
- 把 `instance-type: spot` 这个 term 加到 Job 的 `.spec.template.spec.nodeSelector` 中，这样当 job-controller 创建出 Pod 时，这些 Pod 只能调度到 spot 节点上。

最后，如果有匹配 nodeSelector 条件的空闲节点，kube-scheduler 会直接调度这些 Pod。如果没有，kube-scheduler 会先把 Pod 标记为不可调度，从而触发 cluster-autoscaler 供给新节点。

![Kueue 的准入路径：Job 一创建就被挂起，只有等到队首且配额能容下时，才用一次 update 同时放行并写入资源偏好。](/images/posts/kubernetes/464-introducing-kueue/01-admission-flow.svg)

## 后续工作与参与方式

上面的例子只是展示了 Kueue 部分能力，包括配额支持、资源灵活性以及与 cluster autoscaler 的集成。Kueue 还支持公平共享（fair-sharing）、Job 优先级以及不同的排队策略。想了解这些特性以及如何使用 Kueue，请查看 [Kueue 文档](https://github.com/kubernetes-sigs/kueue/tree/main/docs)。

我们有一系列计划加入 Kueue 的特性，例如分层配额（hierarchical quota）、预算（budgets），以及对动态规模 Job 的支持。在更近的将来，我们专注于加入 Job 抢占（preemption）支持。

最新的 [Kueue 版本](https://github.com/kubernetes-sigs/kueue/releases)已在 GitHub 上发布；如果你在 Kubernetes 上跑批处理负载，欢迎试用（需要 v1.22 或更新的版本）。这个项目还处在早期阶段，我们欢迎任何程度的反馈，无论大小，请不必客气。我们也欢迎更多贡献者，无论是修 bug、报 bug，还是帮忙添加新特性或撰写文档。你可以通过[代码仓库](http://sigs.k8s.io/kueue)、[邮件列表](https://groups.google.com/a/kubernetes.io/g/wg-batch)或 [Slack](https://kubernetes.slack.com/messages/wg-batch) 联系我们。

最后，感谢所有[贡献者](https://github.com/kubernetes-sigs/kueue/graphs/contributors)，是你们让这个项目成为可能！

---

## 总结

- **定位**：Kueue 是「Job 级排队 + 配额」的控制器，不是调度器。它把 pod 调度、自动扩缩、Job 生命周期全部委托给既有组件，因而可以增量引入而不改变现有运维模型。
- **两个关键旋钮**：`suspend` 控制时间维度（Job 在队列里时不产生 Pod），可变 `nodeSelector` 控制资源维度（决定落到 spot 还是 on-demand）。
- **三层 API 的心智模型**：ResourceFlavor ≈ 节点类型，ClusterQueue ≈ 资源池与配额，LocalQueue ≈ 租户入口。日常操作发生在 ClusterQueue 上。
- **flavor 顺序即优先级**：ClusterQueue 里 flavor 的排列决定试算顺序，这是「先用 on-demand、再用 spot」这类策略的实现方式，除非 Job 显式声明亲和性。
- **易错点**：Job 用了 spot 但没有对应 toleration，Pod 仍会因 taint 无法调度；准入只保证配额够，不保证节点空闲，后者靠 kube-scheduler 与 cluster-autoscaler。
- **当时的状态**：v1alpha2 API、要求 K8s 1.22+，抢占与分层配额尚未落地。
