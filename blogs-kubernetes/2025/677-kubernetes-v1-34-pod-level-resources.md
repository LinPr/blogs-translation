# Kubernetes v1.34：Pod 级资源晋升 Beta

> 原文标题：Kubernetes v1.34: Pod Level Resources Graduated to Beta
> 原文链接：https://kubernetes.io/blog/2025/09/22/kubernetes-v1-34-pod-level-resources/
> 发布日期：2025-09-22
> 原文作者：Dixita Narang (Google)

---

## 核心要点

- Pod 级资源（Pod Level Resources）在 Kubernetes v1.34 晋升 **Beta 并默认启用**，可以在 Pod spec 的 `resources` 字段上直接声明整个 Pod 的 CPU、内存与 hugepages。
- 同时设置 Pod 级与容器级资源时，**Pod 级 requests/limits 优先**：调度器按 Pod 级 request 选节点，Pod 级 limit 是所有容器合计用量的硬上限，即使各容器 limit 之和更大也无法突破。
- 最大收益是 Pod 内资源可以互相借：sidecar 撞到自己的 CPU limit 不再拖慢整个 Pod，只要 Pod 总预算还有余量，突发流量下「要么整个 Pod 被限流，要么所有容器都正常跑」。
- Pod 级资源在决定 QoS class 时具有优先权，Linux 节点上的 OOM score 调整也会同时考虑 Pod 级与容器级 request。
- 限制同样明确：v1.34 **不支持** Pod 级资源的原地调整（in-place resize），也不支持 Windows Pod；Topology Manager、Memory Manager、CPU Manager 目前都不识别 Pod 级资源。
- 只有 CPU、memory、hugepages 三类资源能声明在 Pod 级。

## 导读

在此之前，想给一个多容器 Pod 设定「总预算」，只能在每个容器上重复计算、反复调参，结果往往是 sidecar 被自己的 limit 卡死而主容器还很空闲。Pod 级资源把「整个 Pod 的资源信封」变成一等公民：调度按信封走，运行时限流也按信封走，信封内部则由容器自由竞争。这篇来自 SIG Node 的公告解释了它与容器级资源的优先级关系、对 QoS 与 OOM 的影响，以及 1.34 里还不能做什么。

---

代表 Kubernetes 社区，我很高兴地宣布：Pod 级资源（Pod Level Resources）特性在 Kubernetes v1.34 中晋升为 Beta，并且默认启用！这个重要的里程碑为定义和管理 Pod 的资源分配引入了新一层的灵活性。这份灵活性来自「以整个 Pod 为单位指定 CPU 和内存资源」的能力。Pod 级资源可以与容器级规格组合使用，从而精确表达你的应用所需的资源请求与限制。

## Pod 级的资源规格

直到不久前，适用于 Pod 的资源规格主要还是定义在单个容器层面。这种方式虽然有效，但有时需要在同一个 Pod 内的多个容器之间重复填写或精心计算资源需求。作为 Beta 特性，Kubernetes 允许你在 Pod 级指定 CPU、memory 和 hugepages 资源。这意味着你现在可以为整个 Pod 定义资源 requests 和 limits，在不需要逐容器精细管理的场景下更轻松地实现资源共享。

## 为什么 Pod 级规格值得关注？

该特性通过在 Pod 级和容器级同时提供*灵活的资源管理*，增强了 Kubernetes 的资源管理能力。

- 它提供了一种集约化的资源声明方式，减少了对逐容器精细管理的需求，对多容器 Pod 尤其如此。
- Pod 级资源让 Pod 内的容器可以共享彼此未使用的资源，提升 Pod 内部的利用率。举例来说，它避免了 sidecar 容器成为性能瓶颈。在此之前，一个 sidecar（比如日志采集 agent 或服务网格代理）撞上自己的 CPU limit 就会被限流，进而拖慢整个 Pod——即使主应用容器还有大量空闲 CPU。有了 Pod 级资源，sidecar 与主容器可以共享 Pod 的资源预算，从而在流量高峰时保持平稳运行：要么整个 Pod 一起被限流，要么所有容器都正常干活。
- 当 Pod 级与容器级资源同时指定时，Pod 级的 requests 和 limits 优先。这为你和集群管理员提供了一种强有力的手段，用来对 Pod 施加整体资源边界。

  在调度方面，如果显式定义了 Pod 级 request，调度器会用这个具体值去找合适的节点，而不是各容器 request 的累加值。在运行时，Pod 级 limit 充当所有容器合计资源用量的硬天花板。关键在于，这个 Pod 级 limit 是最终的约束者：即使各容器 limit 之和更高，总资源消耗也永远不能超过 Pod 级 limit。
- 在影响 Pod 的 QoS（Quality of Service）class 时，Pod 级资源具有**优先权**。
- 对运行在 Linux 节点上的 Pod，Out-Of-Memory（OOM）score 的调整计算会同时考虑 Pod 级和容器级的资源 request。
- Pod 级资源**在设计上与现有 Kubernetes 功能兼容**，可以平滑融入你现有的工作流。

下图示意 Pod 级信封与容器级 request 的嵌套关系：

![Pod 级 limits 是所有容器合计用量的绝对上限，Pod 级 requests 决定调度与 QoS；容器级 request 只在信封内部充当资源竞争时的优先级排序。](/images/posts/kubernetes/677-kubernetes-v1-34-pod-level-resources/01-pod-envelope.svg)

> 💡 **译注**：为什么要让 Pod 级优先，而不是「取两者较大值」？因为这两种声明回答的是不同问题：Pod 级 limit 回答「这个 Pod 最多可以从节点拿走多少」，容器级 request 回答「Pod 内部资源紧张时谁先被满足」。如果按最大值合并，只要有人在某个容器上写了很高的 limit，就等于悄悄抬高了整 Pod 的天花板，管理员基于 Pod 级设置的整体边界就失效了。所以 Kubernetes 选择「Pod 级即真理」，容器级只在信封内做相对排序——这也解释了为什么原地修改 Pod 级资源会被直接拒绝：那等于在运行中重画边界。

## 如何为整个 Pod 指定资源

使用 `PodLevelResources` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/) 要求所有集群组件都运行 Kubernetes v1.34 或更高版本，包括控制面和每个节点。该特性门控处于 Beta，在 v1.34 中默认启用。

### 示例 manifest

你可以在 Pod spec manifest 的 `resources` 字段上，直接为整个 Pod 指定 CPU、memory 和 hugepages 资源。

下面这个例子展示了一个在 Pod 级同时定义 CPU 和内存 requests、limits 的 Pod：

```
apiVersion: v1
kind: Pod
metadata:
  name: pod-resources-demo
  namespace: pod-resources-example
spec:
  # The 'resources' field at the Pod specification level defines the overall
  # resource budget for all containers within this Pod combined.
  resources: # Pod-level resources
    # 'limits' specifies the maximum amount of resources the Pod is allowed to use.
    # The sum of the limits of all containers in the Pod cannot exceed these values.
    limits:
      cpu: "1" # The entire Pod cannot use more than 1 CPU core.
      memory: "200Mi" # The entire Pod cannot use more than 200 MiB of memory.
    # 'requests' specifies the minimum amount of resources guaranteed to the Pod.
    # This value is used by the Kubernetes scheduler to find a node with enough capacity.
    requests:
      cpu: "1" # The Pod is guaranteed 1 CPU core when scheduled.
      memory: "100Mi" # The Pod is guaranteed 100 MiB of memory when scheduled.
  containers:
  - name: main-app-container
    image: nginx
    ...
    # This container has no resource requests or limits specified.
  - name: auxiliary-container
    image: fedora
    command: ["sleep", "inf"]
    ...
    # This container has no resource requests or limits specified.
```

在这个例子里，`pod-resources-demo` 这个 Pod 整体请求 1 CPU 与 100 MiB 内存，并被限制在 1 CPU 与 200 MiB 内存以内。其中的容器将在这些 Pod 级整体约束下运行，下一节会解释具体机制。

### 与容器级 resource requests / limits 的交互

当 Pod 级与容器级资源同时指定时，**Pod 级的 requests 和 limits 优先**。这意味着节点会依据 Pod 级规格来分配资源。

考虑一个有两个容器的 Pod，其中定义了 Pod 级 CPU 和内存的 requests 与 limits，而只有一个容器有自己的显式资源配置：

```
apiVersion: v1
kind: Pod
metadata:
  name: pod-resources-demo
  namespace: pod-resources-example
spec:
  resources:
    limits:
      cpu: "1"
      memory: "200Mi"
    requests:
      cpu: "1"
      memory: "100Mi"
  containers:
  - name: main-app-container
    image: nginx
    resources:
      requests:
        cpu: "0.5"
        memory: "50Mi"
  - name: auxiliary-container
    image: fedora
    command: [ "sleep", "inf"]
    # This container has no resource requests or limits specified.
```

- **Pod 级 limits**：Pod 级 limit（`cpu: "1"`、`memory: "200Mi"`）为整个 Pod 建立了绝对边界。所有容器消耗资源的总和被限制在这个天花板以下，无法被突破。
- **资源共享与突发**：容器可以动态借用任何未使用的容量，按需突发，只要 Pod 的合计用量仍处于整体 limit 之内。
- **Pod 级 requests**：Pod 级 request（`cpu: "1"`、`memory: "100Mi"`）是整个 Pod 的基础资源保证。这个值会参与调度器的放置决策，并代表在节点级资源争抢时 Pod 可以依赖的最小资源量。
- **容器级 requests**：容器级 request 在 Pod 已获保证的预算内建立了优先级体系。因为 `main-app-container` 有显式 request（`cpu: "0.5"`、`memory: "50Mi"`），在资源压力下它对自身那份资源享有优先于 `auxiliary-container` 的地位，后者没有这样的显式声明。

## 限制

- 首先要说明：[原地调整](https://kubernetes.io/docs/concepts/workloads/pods/#pod-update-and-replacement) Pod 级资源在 Kubernetes v1.34（及更早版本）中**不受支持**。尝试修改运行中 Pod 的*Pod 级*资源 limits 或 requests 会返回错误：该调整被拒绝。v1.34 的 Pod 级资源实现侧重于允许在初始声明时给出一个适用于**整个 Pod** 的整体资源信封。这与原地 Pod 调整（in-place pod resize）是两回事——后者（尽管名字容易让人误解）允许你在*运行中*的 Pod 内动态调整*容器*的资源 requests 和 limits，并且可能不需要重启容器。原地调整本身也还不是稳定特性，它在 v1.33 进入 Beta。
- 只有 CPU、memory 和 hugepages 资源可以在 Pod 级指定。
- Windows Pod 不支持 Pod 级资源。如果 Pod spec 显式以 Windows 为目标（例如设置了 `spec.os.name: "windows"`），API server 会在校验阶段拒绝该 Pod。如果 Pod 未显式标记为 Windows，但被调度到了 Windows 节点（例如通过 nodeSelector），该 Windows 节点上的 kubelet 会在准入过程中拒绝这个 Pod。
- Topology Manager、Memory Manager 和 CPU Manager 不会依据 Pod 级资源来做 Pod 与容器的对齐，因为这些资源管理器目前不支持 Pod 级资源。

#### 上手与反馈

准备好探索 *Pod 级资源*特性了吗？你需要一个运行 1.34 或更高版本的 Kubernetes 集群。记得在控制面和所有节点上启用 `PodLevelResources` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)。

在这个特性走向 Beta 的过程中，你的反馈非常宝贵。请通过 Kubernetes 的标准沟通渠道报告问题或分享使用体验：

- Slack：[#sig-node](https://kubernetes.slack.com/messages/sig-node)
- [邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)
- [社区 Issues/PRs](https://github.com/kubernetes/community/labels/sig%2Fnode)

---

## 总结

- **Pod 级资源是「信封」，不是「替代品」**：容器级 request 仍然有用——它决定信封内部资源紧张时的优先级；但决定调度与硬上限的，始终是 Pod 级。
- **sidecar 场景是最大受益者**：日志采集、服务网格代理这类容器对 CPU 敏感但用量波动大，把预算提到 Pod 级后，它们可以与主容器互通有无，不再各自为战。
- **QoS 判定向 Pod 级倾斜**：设了 Pod 级 request/limit 后，QoS class 主要由它决定，评估 Guaranteed / Burstable 时不要再只看容器。
- **不要指望在线改**：v1.34 修改运行中 Pod 的 Pod 级资源会被拒绝，需要重建 Pod；需要在线调整的是容器级资源，那是另一条特性线。
- **异构集群先确认边界**：Windows Pod 会直接被拒，Topology/CPU/Memory Manager 也不会按 Pod 级资源做 NUMA 与绑核对齐，对延迟敏感的负载仍应显式写在容器级。
