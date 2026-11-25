# Kubernetes v1.37：用 HorizontalPodAutoscaler 把工作负载缩到零

> 原文标题：Kubernetes v1.37: Scale Workloads to Zero with HorizontalPodAutoscaler
> 原文链接：https://kubernetes.io/blog/2026/09/02/kubernetes-v1-37-hpa-scale-to-zero-beta/
> 发布日期：2026-09-02
> 原文作者：Johannes Würbach

---

## 核心要点

- Kubernetes v1.37 为 HPA 加上原生「缩到零副本」能力，`HPAScaleToZero` 特性门控在 `kube-apiserver` 与 `kube-controller-manager` 上**默认开启**，无需 add-on。
- 缩到零只能用 *object metric* 或 *external metric*：CPU / memory 来自运行中的 Pod，副本数为 0 时没有任何可测信号。
- 控制器用 `ScaledToZero` 状态条件区分「自己缩到零」和「运维手动暂停」：前者为 `ScaledToZero=True`，只有它会继续评估指标并自动扩回。
- 默认缩容稳定窗口仍是 5 分钟，可通过 `spec.behavior.scaleDown` 调整，避免队列短暂变短就把 worker 全清掉。
- `minReplicas: 0` 的 HPA 若只含 CPU / memory 这类 resource metric，API server 会直接拒绝。
- 回退或关闭特性门控前，必须先把相关 HPA 改成 `minReplicas: 1` 或更高，并把处于 0 副本的工作负载拉起。

## 导读

队列消费者、批处理 worker 在没活干的时候仍然占着 Pod，如果每个 Pod 都预留了独占 CPU 或 GPU，这笔闲置成本相当可观。v1.37 把「缩到零」做进了 HPA 本身：只要指标来自工作负载之外（例如队列长度），HPA 就能在 0 副本状态下继续观测并自动扩回。这篇文章讲清了为什么必须换指标类型、`ScaledToZero` 条件如何把「自动缩容」和「手动暂停」区分开、冷启动与请求缓冲的代价，以及升级 / 回滚时的注意事项。

---

Kubernetes v1.37 加入了把工作负载水平缩容到零副本的 API 支持。该特性现已进入 Beta 并默认启用。使用合适的*对象指标*（object metric）或*外部指标*（external metric）的 [HorizontalPodAutoscaler](/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/)（HPA）现在可以把工作负载缩到零副本，并在指标变化时把它重新拉起来。

在 v1.37 之前，要做到从零扩容，你需要一个 add-on、外部组件，或者手动启用 Alpha 特性门控。现在它已经是 Kubernetes 核心的一部分。

缩到零会移除队列消费者、批处理处理器这类工作负载中最后一个空闲的 Pod。当每个 Pod 都预留了昂贵资源（包括独占 CPU 或 GPU）时，节省最为显著。

代价是冷启动时间：HPA 必须观测到指标、调度一个 Pod、再启动应用。当工作可以停在持久化队列里等待时，这套机制运行良好。

Kubernetes Service 在没有任何 Pod 就绪时不会缓冲请求，因此 HTTP 以及其他请求驱动型工作负载需要一个单独的缓冲层。

## 为什么从零扩容需要换一种指标

HPA 通常按 CPU 或内存用量伸缩。这两种指标都来自运行中的 Pod。一旦副本数降到零，就没有 Pod 可供测量，也就没有任何信号能通知 HPA 扩回去。

对象指标和外部指标没有这个限制。以队列长度为例，它独立于消费它的 worker 而存在。即使没有任何 worker 在运行，HPA 依然可以持续读取队列长度。

下图对比了两类指标在副本数为零时的处境：

{{< figure src="/images/posts/kubernetes/759-kubernetes-v1-37-hpa-scale-to-zero-beta/01-metric-compare.svg" caption="resource metric 由 kubelet 从运行中的 Pod 采集，副本数为 0 时采集源消失，HPA 拿不到任何信号；external metric（如队列长度）由适配器直接从 Prometheus 等外部系统读取，与副本数无关。" >}}

下面的例子用外部指标把一个队列消费者在零副本与多副本之间来回伸缩。

> 💡 **译注**：这里的「外部」指的是指标的数据源在工作负载之外，而不是指它在集群之外。Prometheus Adapter 把 Prometheus 里的任意序列包装成 `external.metrics.k8s.io` API，HPA 只负责从这个 API 读数、再按目标值换算副本数。因此缩到零的前提是：这条序列在 0 副本时依然存在——如果是「每个 worker 上报自己的处理速率」这类由 Pod 产生的指标，Pod 一消失指标也会跟着消失，同样救不了场。

## 配置外部指标

下面的例子使用一个名为 `queue_consumer_lag` 的 Prometheus 指标。它假定 Prometheus 已经在采集类似这样的一条序列：

```
queue_consumer_lag{namespace="default",name="worker_tasks"}
```

Kubernetes 需要一个 metrics adapter 才能让这个值通过 External Metrics API 暴露出来。其中一种实现是 [Prometheus Adapter](https://github.com/kubernetes-sigs/prometheus-adapter)，它可以用一条 `externalRules` 配置把该序列暴露出去：

```
externalRules:
- seriesQuery: '{__name__="queue_consumer_lag",name!=""}'
  metricsQuery: sum(<<.Series>>{<<.LabelMatchers>>}) by (name)
  resources:
    overrides:
      namespace:
        resource: namespace
```

具体的 adapter 安装方式与发现规则取决于你的监控栈。完整配置选项见 Prometheus Adapter 的[外部指标](https://github.com/kubernetes-sigs/prometheus-adapter/blob/v0.12.0/docs/externalmetrics.md)指南。

在创建 HPA 之前，可以先确认 Kubernetes 能读到这个指标：

```
kubectl get --raw \
  '/apis/external.metrics.k8s.io/v1beta1/namespaces/default/queue_consumer_lag?labelSelector=name%3Dworker_tasks'
```

这个请求应当返回 `worker_tasks` 的当前值。如果拿不到，请先把指标链路修好，再去配置 HPA。指标不可用时，HPA 无法从零扩容。

## 配置 HPA

下面的 HPA 以名为 `queue-worker` 的 Deployment 为目标。它允许 0 到 10 个副本，每 30 个排队任务请求 1 个副本：

```
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: queue-worker
  annotations:
    kubernetes.io/description: "Scales queue-worker based on the number of queued tasks"
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: queue-worker
  minReplicas: 0
  maxReplicas: 10
  metrics:
  - type: External
    external:
      metric:
        name: queue_consumer_lag
        selector:
          matchLabels:
            name: worker_tasks
      target:
        type: Value
        value: "30"
```

队列为空时，HPA 可以把 Deployment 缩到零副本。任务到达时，外部指标依然可读，HPA 会重新计算副本数，并由 `maxReplicas` 封顶在 10。

请以至少一个副本启动 Deployment。手动把 Deployment 设成 0 一直都会暂停自动伸缩。HPA 保留这一行为：它不会唤醒一个不是自己缩下去的工作负载。

正常的 HPA 行为仍然适用。特别是默认的缩容稳定窗口是 5 分钟。这个窗口防止队列长度短暂下降时立刻撤掉所有 worker。如果工作负载需要不同的行为，可以通过 `spec.behavior.scaleDown` 配置该窗口。

下图是 0 与 N 之间一个完整的伸缩回合：

{{< figure src="/images/posts/kubernetes/759-kubernetes-v1-37-hpa-scale-to-zero-beta/02-scale-cycle.svg" caption="缩到零后 HPA 进入「持有零态」的循环：继续读外部指标，但受 5 分钟稳定窗口约束不急着扩；指标持续上升才调度 Pod 并启动应用，冷启动时间就发生在这最后一步。" >}}

## HPA 如何区分「零」与「暂停」

缩到零引入了一个歧义。副本数为零，可能意味着 HPA 把工作负载缩下去了，也可能意味着运维手动暂停了它。

控制器用一个 `ScaledToZero` 状态条件来消解这个歧义。当 HPA 把一个工作负载从 1 个及以上副本缩到 0 时，它会记录 `ScaledToZero=True`。这个条件告诉后续的协调循环：零态归控制器所有，应当继续评估对象指标或外部指标。

在工作负载被扩回之后，控制器把该条件改为 `ScaledToZero=False`，原因是 `NotScaledToZero`。一个处于零副本但没有 `ScaledToZero=True` 条件的工作负载，仍然被视为已暂停。

可以用下面的命令查看这些条件：

```
kubectl describe hpa queue-worker
```

如果 adapter 无法返回配置的指标，HPA 会报告 `ScalingActive=False`，原因类似 `FailedGetExternalMetric`。此时需要恢复指标，或者手动把工作负载扩起来以恢复容量。

## 升级或回滚之前

在 Kubernetes v1.37 中，`HPAScaleToZero` 特性门控在 `kube-apiserver` 与 `kube-controller-manager` 上都默认开启。API server 接受 `minReplicas: 0`；controller manager 执行基于条件的伸缩。

在控制面版本不一致（version skew）的升级过程中，要等两个组件都支持该特性并且都已启用，再去创建带 `minReplicas: 0` 的 HPA。一个关闭了该特性的 controller manager 会把 `replicas: 0` 当作手动暂停，从而可能把工作负载留在零副本上。

在关闭特性门控、或降级到没有基于条件实现的版本之前：

- 把受影响的 HPA 改成 `minReplicas: 1` 或更高。
- 把当前处于零副本的工作负载扩到至少一个副本。

`minReplicas: 0` 还要求至少有一个对象指标或外部指标。API server 会拒绝只包含 CPU、内存这类 resource metric 的 HPA。

## 从 Alpha 到 Beta

第一个 Alpha 实现随 Kubernetes v1.16 发布。Kubernetes v1.36 加入了 `ScaledToZero` 条件，以及区分「自动缩容」与「手动暂停」所需的控制器行为。

Kubernetes v1.37 在为「从外部指标缩到零、再扩回来」补上集成测试与端到端覆盖之后，将该特性默认开启。下一步是在考虑晋升 GA 之前收集运维反馈。

> 💡 **译注**：从 v1.16 到 v1.37 中间隔了二十多个版本，卡住的从来不是「把副本数设成 0」这一步，而是语义归属——调度器必须能确定「这个 0 是我干的，所以我该继续管」。`ScaledToZero` 条件就是这份「所有权凭据」，也是它让这个特性得以默认开启：没有凭据时，任何一次误扩都可能把运维刻意停掉的工作负载重新拉起来。

## 我可以在哪里了解更多？

- 阅读[缩到零与从零扩起](/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/#scaling-to-and-from-zero)的文档。
- 阅读 [KEP-2021：HPA 支持为对象指标和外部指标在零 Pod 与多 Pod 之间伸缩](https://kep.k8s.io/2021)。
- 了解如何为外部指标配置 [Prometheus Adapter](https://github.com/kubernetes-sigs/prometheus-adapter/blob/v0.12.0/docs/externalmetrics.md)。

## 如何参与

该特性由 [SIG Autoscaling](https://www.kubernetes.dev/community/community-groups/sigs/autoscaling/) 负责。加入 [Kubernetes Slack](https://slack.k8s.io/) 的 [`#sig-autoscaling` 频道](https://kubernetes.slack.com/archives/C09R1LV8S)，分享 Beta 阶段的使用反馈。

## 致谢

感谢 SIG Autoscaling 的贡献者，他们把这个特性从 v1.16 的初版实现一路带到基于条件的重新设计并晋升 Beta。也感谢 [Guy Templeton](https://github.com/gjtempleton) 与 [Adrian Moisey](https://github.com/adrianmoisey) 审阅 KEP，以及为 Kubernetes v1.37 做准备的 release、文档与生产就绪性评审者。

---

## 总结

- **前提是换指标源**：缩到零只对 object metric 和 external metric 成立，因为它们在副本数为零时依然可读。为 Pod 自身上报的指标（含 CPU / memory）在零副本时天然失效，不要在 HPA 里混用后指望它能扩回来。
- **零态有主**：`ScaledToZero=True` 是控制器「持有零态」的凭据。只有带这个条件的零副本工作负载会被自动唤醒；手动 `kubectl scale --replicas=0` 的工作负载依旧是暂停状态。
- **代价在冷启动与请求缓冲**：从指标变化到 Pod 就绪的时间必须能被上游容忍。队列驱动型工作负载天然合适；HTTP 请求型必须先加一层缓冲（队列或网关），因为 Service 不会在没有就绪 Pod 时暂存请求。
- **默认 5 分钟缩容窗口要留意**：它保护的是「队列一时变短」而不是「队列真的空了」。对突发型负载可以按需调 `spec.behavior.scaleDown`，但调短会增加抖动。
- **升级要成对**：`kube-apiserver` 与 `kube-controller-manager` 必须同时支持并启用该特性。混搭状态下 controller manager 会把 0 副本读成手动暂停，工作负载就再也起不来。
- **一条 HPA 只能有一个真相**：`minReplicas: 0` 必须至少配一条对象或外部指标，否则 API server 直接拒绝——这个校验本身就是对「零态下无信号」的防御。
