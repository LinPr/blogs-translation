# Kubernetes 1.27：HorizontalPodAutoscaler 的 ContainerResource 类型指标晋升 Beta

> 原文标题：Kubernetes 1.27: HorizontalPodAutoscaler ContainerResource type metric moves to beta
> 原文链接：https://kubernetes.io/blog/2023/05/02/hpa-container-resource-metric/
> 发布日期：2023-05-02
> 原文作者：Kensei Nakada (Mercari)

---

## 核心要点

- `ContainerResource` 类型指标在 Kubernetes 1.27 进入 Beta，对应的特性门控 `HPAContainerMetrics` 默认开启，可直接使用。
- 它与老 `Resource` 类型指标的关键差别在于「分母」：`Resource` 用整个 Pod 的 `sum(usage)/sum(request)` 混合计算，`ContainerResource` 只算指定容器。
- 混合口径会被 sidecar 稀释——日志转发、认证代理这类辅助容器的使用率不随主容器负载增长，容易让 HPA 判定「不用扩容」。
- 当某个 sidecar 没有设置 resource request 时，基于利用率的伸缩会失效，HPA 只能退化成按绝对用量伸缩；`ContainerResource` 可以绕开这个限制。
- 1.27 同时给 kube-controller-manager 增加了 4 个 HPA 指标（`metric_computation_total`、`metric_computation_duration_seconds`、`reconciliations_total`、`reconciliation_duration_seconds`），并带有 `action`、`error`、`metric_type` 标签。
- `SuccessfulRescale` 事件的消息也改了措辞，以便区分这次伸缩到底是由 resource 指标还是 container resource 指标触发的。

## 导读

多容器 Pod 普及之后，HPA 的老指标口径开始出现系统性偏差：它算的是「整个 Pod 的平均利用率」，而真正决定要不要扩容的往往只是其中一个容器。当一个忙碌的应用容器旁边躺着一个几乎空闲的日志 sidecar，两者相加取平均，水位被硬生生摊薄，扩容信号就此消失，直到应用真的被压垮。这篇短文解释了 1.27 把这个指标类型推入 Beta 的原因，给出两种口径的公式对比与适用边界，并顺带补上了 HPA 控制器此前几乎缺失的可观测性——4 个新指标，能回答「伸缩慢在哪一步」。

---

Kubernetes 1.20 在 HorizontalPodAutoscaler（HPA）中引入了 [`ContainerResource` 类型指标](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/#container-resource-metrics)。

在 Kubernetes 1.27 中，该特性进入 Beta，相应的特性门控（`HPAContainerMetrics`）默认启用。

下图对比了同一个 Pod 在两种口径下的计算结果：

![同一组示例数字，两种口径给出相反的结论：Resource 类型把空闲 sidecar 的大 request 算进分母，混合利用率被摊薄到 60% 目标值以下，扩容被抑制。](/images/posts/kubernetes/508-hpa-container-resource-metric/01-resource-vs-containerresource.svg)

## 什么是 ContainerResource 类型指标

`ContainerResource` 类型指标让我们可以基于**单个容器**的资源使用情况来配置自动伸缩。

在下面这个例子中，HPA 控制器会伸缩目标对象，使得所有 Pod 中 `application` 容器的 CPU 平均利用率维持在 60% 左右。（期望副本数到底怎么算，见[算法细节](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/#algorithm-details)。）

```
type: ContainerResource
containerResource:
  name: cpu
  container: application
  target:
    type: Utilization
    averageUtilization: 60
```

## 与 Resource 类型指标的区别

HPA 早就有了 [Resource 类型指标](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/#support-for-resource-metrics)。

你可以像下面这样定义目标资源利用率，然后 HPA 会依据当前利用率对副本数做扩缩容。

```
type: Resource
resource:
  name: cpu
  target:
    type: Utilization
    averageUtilization: 60
```

但是，这个 Resource 类型指标指的是 **Pod** 的平均利用率。

当一个 Pod 里有多个容器时，利用率的计算方式是：

```
sum{每个容器的资源用量} / sum{每个容器的资源 request}
```

而各个容器自身的资源利用率之间未必有直接相关性，负载变化时它们也可能以不同的速率增长。

举例来说：

- 某个 sidecar 容器只提供辅助服务，比如日志转发。如果应用并不频繁打日志，或者日志不在热路径上产生，那么日志转发器的用量就不会增长。
- 某个 sidecar 容器提供认证能力。由于大量缓存的存在，当主容器的负载上升时，它的用量只会略微增加。在现有的混合计算方式下，这通常导致 HPA 不扩容 Deployment，因为混合后的利用率仍然很低。
- 某个 sidecar 可能是被注入的、且没有设置 resource，这会使得基于利用率的伸缩无法进行。在现有逻辑下，当 resource request 未设置时，HPA 控制器只能按 Pod 的绝对资源用量来伸缩。

于是在这类情况下，如果只有一个容器的资源利用率变高，Resource 类型指标可能并不会建议扩容。

因此，为了获得准确的自动伸缩结果，对于这类 Pod，你可能更想用 `ContainerResource` 类型指标。

> 💡 **译注**：为什么「混合口径」这个问题在云原生环境里被放大？因为 sidecar 是一种**默认被注入**的部署模式——服务网格、日志采集、监控 agent 都以 sidecar 形式塞进业务 Pod，用户往往既不控制它的资源设置，也不希望它影响业务伸缩。而 HPA 的混合公式把 sidecar 的 request 永久计入分母，等于给业务容器加了一个恒定的「稀释项」：sidecar 的 request 越大，业务容器的真实负载越难触发扩容。这也解释了为什么这个特性最终按「容器」而不是「进程」来切分——容器是 Kubernetes 里有独立 request/limit 的最小边界。

## Beta 带来了什么

对 Kubernetes v1.27 而言，正如本文开头所述，`ContainerResource` 类型指标默认可用。（你仍然可以通过 `HPAContainerMetrics` 特性门控把它关掉。）

此外，我们还改进了 HPA 控制器的可观测性，从 kube-controller-manager 暴露了一些指标：

- `metric_computation_total`：指标计算的次数。
- `metric_computation_duration_seconds`：HPA 控制器计算一次指标所花的时间。
- `reconciliations_total`：HPA 控制器的 reconcile 次数。
- `reconciliation_duration_seconds`：HPA 控制器完成一次 HPA 对象 reconcile 所花的时间。

这些指标带有 `action`（`scale_up`、`scale_down`、`none`）和 `error`（`spec`、`internal`、`none`）标签。除此之外，前两个指标还带有 `metric_type` 标签，它对应 HorizontalPodAutoscaler 的 `.spec.metrics[*].type`。

所有指标对 HPA 控制器的常规监控都很有用：你能更深入地看到是哪一部分出了问题、时间花在哪里、你的集群在什么时段倾向于发生多少次伸缩，等等。

还有一处小改动：我们调整了 `SuccessfulRescale` 事件的消息措辞，让每个人都能看出该事件是来自 resource 指标还是 container resource 指标（见[相关 PR](https://github.com/kubernetes/kubernetes/pull/116045)）。

## 参与进来

该特性由 [SIG Autoscaling](https://github.com/kubernetes/community/tree/master/sig-autoscaling) 负责。欢迎加入我们并分享反馈，期待你的声音！

## 想了解更多

- [ContainerResource 类型指标的官方文档](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/#container-resource-metrics)
- [KEP-1610: Container Resource based Autoscaling](https://github.com/kubernetes/enhancements/tree/master/keps/sig-autoscaling/1610-container-resource-autoscaling)

---

## 总结

- **先看分母**：`Resource` 的分母是整个 Pod 的 request 之和，`ContainerResource` 的分母是指定容器的 request，两者算出的水位可能差一倍以上。
- **多容器 Pod 优先用新指标**：只要存在使用率不随主负载变化的 sidecar（日志、认证、代理），老口径就有系统性低估。
- **它还解决了「sidecar 没设 request」的死角**：没有 request 就无法算利用率，`ContainerResource` 让伸缩可以只盯住那个真正设置了 request 的业务容器。
- **升级无痛**：Beta 意味着默认开启，已有 HPA 的 `Resource` 配置行为不变，新指标是按需添加的。
- **新指标值得接进监控**：`metric_computation_duration_seconds` 与 `reconciliation_duration_seconds` 能直接回答「HPA 为什么反应慢」，此前只能靠翻控制器日志。
- **注意标签维度**：`action` 与 `error` 两个标签足以区分「是不该扩」还是「扩不出去」，排障时优先看 `error=spec` 这一类配置错误。