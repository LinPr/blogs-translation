# 监控 Kubernetes 的各个层次：必须掌握的关键指标

> 原文标题：Monitoring Kubernetes layers: Key metrics to know
> 原文链接：https://grafana.com/blog/monitoring-kubernetes-layers-key-metrics-to-know/
> 发布日期：2023-01-26

---

## 核心要点

- 只看集群级指标会掩盖问题：一个容器内存泄漏、没设 limit 时，集群整体内存使用率可能只显示约 50%，看不出异常。
- Kubernetes 指标来自三处，职责不同：Metrics Server 提供资源利用率（来自 kubelet，经 Metrics API 暴露）、`kube-state-metrics` 提供对象**状态**、cAdvisor 提供容器的使用与性能指标。
- 值得监控的是五层：cluster、control plane、node、pod、application；每降一层，定位精度就提高一档。
- Control plane 层重点看 `apiserver_request_latencies_count` / `_sum`、`scheduler_e2e_scheduling_duration_seconds`、`etcd_server_has_leader`。
- 应用层用 RED 指标：request rate、error rate、duration；pod 在跑不等于里面的进程在正常工作。

## 导读

Kubernetes 监控的难点不在于指标太少，而在于指标分属不同层次，混在一起看就会得出错误结论。这篇文章用一个「单容器内存泄漏」的小例子说明：为什么集群级的 50% 看起来很正常，而问题其实在某一层的某个容器里。随后它按 cluster、control plane、node、pod、application 五层给出具体指标名和各自的采集来源（Metrics Server、`kube-state-metrics`、cAdvisor），最后落到 RED 方法。读完你会有两张清单：每层该看哪几个指标，以及该去哪个组件取。

---

Kubernetes 监控可能既困难又复杂。要判断项目在每一层的健康状况——从应用到操作系统再到基础设施——你需要监控所有不同层次与组件中的指标：service、container、pod、deployment、node 和 cluster。

Kubernetes 指标的力量来自 `kube-state-metrics` 这个服务：它监听 Kubernetes 控制平面 / API server，并生成关于所涉及资源或对象的指标。与其他类型的监控一样，你可以用收集到的信息就系统内部正在发生的事向团队告警。针对特定指标创建告警，还能提前警告即将发生的故障，从而帮助缩短平均恢复时间（time to resolution）。

本文会介绍在你的可观测性策略中应当重点关注的若干组件指标，包括：

- Kubernetes cluster 指标
- Control plane 指标
- Kubernetes node 指标
- Pod 指标
- Application 指标

Kubernetes 监控是一个庞大的话题——远不是一篇文章能覆盖的。不过，下面这些关键指标会为你监控 Kubernetes 集群的所有层次打下扎实基础，那我们就开始吧！

## 为什么要区分 Kubernetes 的层次？

监控 Kubernetes 集群指标能让你深入了解集群健康状态、资源利用率、部署情况等等。然而，集群级指标提供的信息不足以有效管理集群。为什么？看下面这个例子。

下图是一个 Kubernetes 集群，包含一个主节点（控制平面）与两个工作节点：

```
                          ┌──────────────────────────────┐
                          │Control plane (main node)     │
                          └──────────────────────────────┘
                                          │
                   ┌─────────────────────────────────────────────┐
                   ▼                                             ▼
┌──────────────────────────────────┐            ┌──────────────────────────────────┐
│  Worker node 1                   │            │  Worker node 2                   │
│    pod A                         │            │    pod C                         │
│      └ 3 × container             │            │      └ 1 × container             │
│                                  │            └──────────────────────────────────┘
│    pod B                         │
└──────────────────────────────────┘
```

如图所示，这个集群由一个主节点（控制平面）和两个工作节点组成。其中一个节点运行两个 pod，其中一个 pod 承载三个容器。假设其中一个容器发生了内存泄漏，而且没有设 limit，于是它吃光了整个节点的内存。

在这个场景下，监控集群指标会显示大约 50% 的内存使用率。这不是很有用的信息，也不足以引起警觉。但如果你往下走一层、监控每个节点的指标呢？那样其中一个节点会显示 100% 的内存使用——这揭示了问题存在，却没有指出根源。再往下走一层到 pod 指标，你会更接近问题；再往下走到容器指标，就能定位到内存泄漏的元凶。

这个简单的例子说明了监控每一层 Kubernetes 指标的价值。是的，集群范围指标提供了 Kubernetes 部署性能的高层概览，但你需要那些更低层的指标来识别问题、获得有用的洞察，从而帮助你管理集群并优化资源。

话虽如此，你还需要知道每一层的指标从哪里获取。在 Kubernetes 中，用 [Metrics Server](https://github.com/kubernetes-sigs/metrics-server) 获取 pod、node、deployment、service 等 Kubernetes 对象的资源利用率实时信息。Metrics Server 从 [kubelet](https://kubernetes.io/docs/reference/command-line-tools-reference/kubelet/) 获取指标，并通过 [Metrics API](https://github.com/kubernetes/metrics) 暴露，这样 [Horizontal Pod Autoscaler](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/)、[Vertical Pod Autoscaler](https://github.com/kubernetes/autoscaler/tree/master/vertical-pod-autoscaler/) 与 kubectl 命令行工具（通过 [`kubectl top`](https://kubernetes.io/docs/reference/kubectl/cheatsheet/#interacting-with-running-pods) [命令](https://kubernetes.io/docs/reference/kubectl/cheatsheet/#interacting-with-running-pods)）就能使用它们。

如果你想了解 Kubernetes 对象的*状态*，[`kube-state-metrics`](https://github.com/kubernetes/kube-state-metrics/tree/master/docs) 就是那个监听 Kubernetes API 并生成指标的服务。虽然 Metrics Server 和 `kube-state-metrics` 看起来提供同样的信息，但「展示资源利用率指标（如内存使用量）」与「展示对象的状态（如期望副本数）」之间有本质差别。

另一个指标来源是 [cAdvisor](https://github.com/google/cadvisor)，它暴露容器的使用与性能指标。

值得说明的是，这里引用的各个组件所暴露的指标虽然并不相同，但依然密切相关，因为它们各自提供了每一层的不同视角。回到前面的内存泄漏例子，你可以用 cAdvisor 采集某个特定容器的总内存使用量指标。不过要走到那一步，你得先用 `kube-state-metrics` 的信息确定该容器属于哪个节点、哪个 pod。

虽然 `kube-state-metrics` [暴露了大量指标](https://github.com/kubernetes/kube-state-metrics/tree/master/docs#exposed-metrics)，但并非所有指标都能方便地用 `kubectl` 分析。要在每一层抓取这些指标，一个有效的方案是 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)，它可以配合 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 做分析与可视化。

下图是这三类指标来源各自负责的层次，以及它们汇聚到 Prometheus + Grafana 的路径：

```
┌────────────────────────┐      ┌────────────────────────┐      ┌────────────────────────┐
│  Metrics Server        │      │  kube-state-metrics    │      │  cAdvisor              │
│  资源利用率            │      │  对象状态              │      │  容器使用 / 性能       │
│  (来自 kubelet)        │      │  (来自 API server)     │      │  (来自 kubelet)        │
└────────────────────────┘      └────────────────────────┘      └────────────────────────┘
            │                             │                             │
            │                             │                             │
            └─────────────────────────────┬─────────────────────────────┘
                                          ▼ scrape
                             ┌────────────────────────┐      ┌────────────────────────┐
                             │  Prometheus            │      │  Grafana               │
                             │  抓取与存储            │      │  分析与可视化          │
                             └────────────────────────┘      └────────────────────────┘
```

三者不是替代关系：要回答「这个容器为什么吃光内存」，需要先用 `kube-state-metrics` 找到「哪个 pod 在哪个节点」，再用 cAdvisor 取到那个容器的用量。

## 要监控的 5 类 Kubernetes 指标

以下是 Kubernetes 各层值得监控的关键指标。

![Kubernetes 的五层监控：cluster、control plane、node、pod、application。每降一层定位精度提高一档，单看集群层会被聚合平均值掩盖问题。](/images/posts/grafana/1105-monitoring-kubernetes-layers-key-metrics-to-know/01-layers.svg)

### 1. Kubernetes cluster 指标

集群指标位于最高、也是最重要的一层，能提供对环境中所发生事情的完整可见性。它们涵盖从 pod 到 deployment，再到集群上内存与磁盘使用量的所有内容。由于这些指标提供的是集群的高层概览，用可视化平台来监控集群最重要的资源（如内存、磁盘与 CPU 使用）是理想做法。

这一层其他值得监控的指标是 node 与 deployment 的状态，因为它们能暴露节点或 deployment 不可用之类的问题。你可以分别用 `kubectl get nodes` 和 `kubectl get deployments` 命令监控这些状态。

`kubectl get nodes` 的输出大致如下：

```
NAME                   STATUS   ROLES                  AGE     VERSION
lima-rancher-desktop   Ready    control-plane,master   3h57m   v1.23.6+k3s1
```

注意，节点状态也可以直接从 `kube-state-metrics` 里通过查询 `kube_node_status_condition` 获得。这个状态能帮你快速了解集群中所有节点的状况。如果你把 Grafana 作为 Kubernetes 管理的一部分，就可以创建一个中心化的 dashboard 来监控集群。例如，你可以创建包含这些有价值指标的 dashboard：

- `kube_deployment_status_replicas_unavailable`，表示某个 deployment 中不可用的 pod 数量
- `kube_deployment_spec_replicas`，让你监控某个 deployment 中正在运行的 pod 数量

总的来说，这一层让你对集群性能与节点状态有一个总体认识。

### 2. Control plane 指标

下一步是往下走一层，分析 control plane 指标。Control plane 由[若干层](https://kubernetes.io/docs/concepts/overview/components/#control-plane-components)组成，你都需要它们的指标，包括：

- API server
- 数据存储（etcd）
- scheduler，负责为 pod 调度节点
- controller manager，负责管理 Kubernetes controller

要正确地运营一个 Kubernetes 集群，你必须监控 control plane。上面列出的所有组件都是让 control plane 正常工作的必要条件，因此每一个都需要特别关注。

以下是这一层暴露的一些关键指标，适合放进你的 dashboard：

- `apiserver_request_latencies_count` 展示针对特定资源（pod、deployment、service 等）对 API server 发起的请求数。它有助于监控是否有某个资源发来了过多 API server 调用。
- `apiserver_request_latencies_sum` 展示特定资源或 verb 的总延迟。与 `apiserver_request_latencies_count` 结合使用时，它能让你了解集群是否已满载并开始出现延迟。
- `scheduler_e2e_scheduling_duration_seconds` 展示在节点上调度一个负载时的延迟。它有助于判断是否有一个或多个节点已没有足够资源运行更多 pod，也有助于优化延迟。
- `etcd_server_has_leader` 是一个有价值的指标，可检测集群是否失去了 leader 节点——这通常由网络故障引起。

### 3. Kubernetes node 指标

在讲 Kubernetes cluster 指标时，我们已经讨论过一个与节点状态相关的指标。还有更多有价值的指标：

- `kube_node_status_capacity` 表示节点上不同资源的容量，让你能定位节点上可用的资源。
- `kubelet_running_container_count` 展示节点上当前正在运行的容器数量。
- `kubelet_runtime_operations_latency_microseconds` 以微秒为单位表示各类型操作的延迟。与其他延迟指标一样，它对优化与瓶颈定位很有用。

作为可观测性策略的一部分，必须包含节点专属指标，让你能盯住系统负载、内存使用、磁盘 I/O、可用磁盘空间、网络流量等等——简言之，就是你在传统虚拟机上会监控的那些常规指标。为此，你可以使用预定义的 dashboard，例如 Grafana 上的 [Kubernetes Node Dashboard](https://grafana.com/grafana/dashboards/3140-nodes/?pg=blog&plcmt=body-txt)。

### 4. Pod 指标

Pod 指标从资源角度监控 pod 的表现。如果运行在 pod 中的应用收到比平常更多的请求，它可能需要横向扩容。如果某个 pod 的利用率需求不断上升，那么是时候给 CPU 与内存扩配额 / 速率限制了。

对于 [DaemonSet](https://github.com/kubernetes/kube-state-metrics/blob/main/docs/metrics/workload/daemonset-metrics.md)、[deployment](https://github.com/kubernetes/kube-state-metrics/blob/main/docs/metrics/workload/deployment-metrics.md) 和 [pod](https://github.com/kubernetes/kube-state-metrics/blob/main/docs/metrics/workload/pod-metrics.md)，都有特定的指标路径。

### 5. Application 指标

应用指标衡量应用的表现。一个 pod 可能在运行、并按预期工作，但这并不必然意味着 pod 里跑的二进制 / 应用也按预期工作。因此，你需要考虑 RED 指标：request rate（请求速率）、error rate（错误率）与 duration（时延）。

思考应用端点暴露了哪些指标同样有意义。例如，如果它是一个 Web 应用，你可能需要判断前端是否仍然可达。

*如果你有兴趣监控自己的 Kubernetes 集群，但又不想全部自己动手，我们提供* *[Grafana Cloud 中的 Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)* *—— 覆盖各层级 Kubernetes 使用场景的完整方案，开箱即用地提供 Kubernetes 基础设施的指标、日志与 Kubernetes 事件，以及预构建的 dashboard 与告警。Kubernetes Monitoring 对所有* *[Grafana Cloud](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt)* *用户开放，包括我们慷慨的免费套餐用户。如果你还没有 Grafana Cloud 账号，可以* *[今天注册一个免费账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)* *！*

## 总结

- **聚合会掩盖根因，这是分层监控的根本理由。** 内存泄漏的容器把节点吃满时，集群层只显示 50%，node 层显示 100%，容器层才能定位到具体那一个——所以每一层都要有指标，不能只留最上面一层。
- **三个指标来源别混用。** Metrics Server 给资源利用率的实时值（HPA / VPA / `kubectl top` 的数据源），`kube-state-metrics` 给对象状态（期望副本数、可用副本数、节点状况），cAdvisor 给容器级使用与性能数据。
- **control plane 要单独看。** `apiserver_request_latencies_count` 与 `_sum` 结合能判断集群是否满载，`scheduler_e2e_scheduling_duration_seconds` 暴露调度瓶颈，`etcd_server_has_leader` 是 etcd 失去 leader 的第一信号。
- **node 层沿用传统 VM 的思路。** 系统负载、内存、磁盘 I/O、可用空间、网络流量，这些传统虚拟机上要看的指标在 Kubernetes 节点上一样要看；现成的 Node Dashboard 可以直接用。
- **pod 在跑 ≠ 应用健康。** 最后一层必须用 RED（request rate、error rate、duration）补齐，否则「pod Running」会给你虚假的安全感。

> 💡 **译注**：为什么 `kube-state-metrics` 和 Metrics Server 看起来都在讲「资源」，却必须分开部署？因为它们回答的是两个不同的问题：Metrics Server 读的是 kubelet 的 `stats/summary`，反映**实际用量**（当前用了多少 CPU、内存），数据来自运行时；`kube-state-metrics` 读的是 API server 里的对象定义与 status，反映**期望状态与观测状态**（`spec.replicas` 想要 3 个，`status.availableReplicas` 只有 2 个）。前者是「用量」类指标，适合做 HPA 与容量规划；后者是「状态」类指标，适合做 `PodCrashLooping`、`DeploymentReplicasMismatch` 这类告警。把两者混为一谈，就会出现「CPU 明明不高，为什么副本起不来」这种排查死胡同——因为副本起不来是状态问题，跟用量无关。
