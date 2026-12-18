# Kubernetes v1.33：HorizontalPodAutoscaler 的可配置容差

> 原文标题：Kubernetes v1.33: HorizontalPodAutoscaler Configurable Tolerance
> 原文链接：https://kubernetes.io/blog/2025/04/28/kubernetes-v1-33-hpa-configurable-tolerance/
> 发布日期：2025-04-28
> 原文作者：Jean-Marc François（Google）

---

## 核心要点

- Kubernetes v1.33 引入 Alpha 特性 `HPAConfigurableTolerance`（KEP-4951），把 HPA 的 10% 容差从「全局写死」变成可按 HPA 对象单独配置。
- 容差配置在 `spec.behavior.scaleDown` 与 `spec.behavior.scaleUp` 两处，取值是小数（如 `0.05` 表示 5%），上下扩缩可以不同。
- 容差的本质是**迟滞（hysteresis）**：当前指标与目标指标的偏离不超过容差时，HPA 不动作，避免指标小幅抖动就反复增删副本。
- 10% 的默认值在小集群够用，但在副本数以十计的大规模部署上，10% 就意味着几十个 Pod 的摆动幅度——这正是社区长期要求可调的原因。
- 推荐模式：扩缩容方向给更小的容差（快速响应尖峰），缩容方向给更大的容差（避免抖动导致反复增删）。
- 该特性默认关闭，必须在 v1.33 集群上启用 feature gate 后才能使用。

## 导读

HPA 的扩缩容公式很简单，真正决定「集群稳不稳」的往往是那个不起眼的 10% 容差：它挡掉了指标噪声，也把大集群的动作粒度锁死在了「10% 副本」上。v1.33 把这个值下放到单个 HPA 对象，并允许扩缩容方向分别设置。这篇文章用 50 副本、CPU 目标 75% 的例子把公式、迟滞判定和新字段串起来讲清楚，篇幅不长但把「为什么需要它」和「怎么配」都交代了。读完你能判断自己的 HPA 该不该调这个值，以及该往哪个方向调。

---

本文介绍**水平 Pod 自动扩缩的可配置容差**，这是 Kubernetes 1.33 中首次提供的一个新的 Alpha 特性。

## 它是什么？

[Horizontal Pod Autoscaling](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/) 是一个广为人知的 Kubernetes 特性：它让你的工作负载根据资源利用率自动增加或删除副本来调整规模。

假设你在一个 Kubernetes 集群里跑着一个 Web 应用，有 50 个副本。你把 HorizontalPodAutoscaler（HPA）配置为基于 CPU 利用率扩缩容，目标利用率为 75%。现在设想所有副本当前的 CPU 利用率是 90%，高于期望的 75%。HPA 会用下面的公式计算所需副本数：

```
desiredReplicas = ceil(currentReplicas × currentMetricValue / desiredMetricValue)
```

在这个例子里：

```
50 × (90 / 75) = 60
```

所以 HPA 会把副本数从 50 增加到 60，以降低每个 Pod 的负载。类似地，如果 CPU 利用率降到 75% 以下，HPA 会相应地缩容。Kubernetes 文档里有一份[扩缩容算法的详细说明](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/#algorithm-details)。

为了避免指标稍有波动就创建或删除副本，Kubernetes 施加了一种迟滞（hysteresis）：只有当当前指标值与期望指标值的差异超过 10% 时，才会改变副本数。在上面的例子里，当前指标与期望指标的比值是 90/75，比目标高 20%，超过了 10% 的容差，所以扩容动作会执行。

这个 10% 的默认容差是集群范围的；在更早的 Kubernetes 版本中，它无法被细化调整。对大多数使用场景来说这是个合适的值，但对大规模部署来说太粗了——在这些部署里，10% 的容差代表着几十个 Pod。因此社区长期以来一直在[要求](https://github.com/kubernetes/kubernetes/issues/116984)能够调整这个值。

在 Kubernetes v1.33 中，这已经可以做到了。

下图说明容差在扩缩容判定中的作用位置：

![HPA 每个同步周期取一次指标，算出期望副本数后先做容差判定：偏离在容差内就什么都不做，超出才真正调整副本数。v1.33 让这个容差可以按 HPA、按扩缩容方向分别设置。](/images/posts/kubernetes/632-kubernetes-v1-33-hpa-configurable-tolerance/01-tolerance-loop.svg)

> 💡 **译注**：为什么容差要放在「算出期望副本数之后」而不是「取指标之前」？因为迟滞比较的是*比值*而不是绝对值。把 `current/desired` 与 `1 ± tolerance` 相比，意味着容差天然是「相对误差」，与工作负载规模无关——这是它能被安全默认成 10% 的原因。也正因为它是相对量，同样的 10% 在 50 副本上是 5 个 Pod，在 5000 副本上就是 500 个 Pod，绝对幅度随规模线性放大，这才是大集群必须把它调小的根本原因。

## 我怎么用？

在你的 Kubernetes v1.33 集群上启用 `HPAConfigurableTolerance` [feature gate](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/) 之后，就可以为 HorizontalPodAutoscaler 对象添加你想要的容差了。

容差出现在 `spec.behavior.scaleDown` 和 `spec.behavior.scaleUp` 字段下，因此扩容与缩容的容差可以不同。一种典型用法是：扩容时指定一个较小的容差（以便快速响应尖峰），缩容时指定较大的容差（避免因指标小幅波动而过快地增删副本）。

例如，一个缩容容差为 5%、扩容不设容差的 HPA 看起来是这样：

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: my-app
spec:
  ...
  behavior:
    scaleDown:
      tolerance: 0.05
    scaleUp:
      tolerance: 0
```

## 我想了解所有细节！

阅读 [KEP-4951](https://github.com/kubernetes/enhancements/tree/master/keps/sig-autoscaling/4951-configurable-hpa-tolerance) 获取全部技术细节，并关注 [issue 4951](https://github.com/kubernetes/enhancements/issues/4951) 以获得该特性晋级状态的通知。

---

## 总结

- **它解决的是一个规模问题**：10% 是相对容差，副本越多，同一个百分比对应的绝对 Pod 数越大；把容差下放到单个 HPA，才可能让大集群的扩缩容粒度回到可接受范围。
- **方向可以不对称**：扩容容差小、缩容容差大是常见组合——扩容慢了会掉请求，缩容快了会来回抖动，两者的权衡方向相反。
- **`tolerance: 0` 不是「禁用容差」，而是「零容差」**，任何偏离都会触发动作；只有在指标非常平稳时才值得这么激进。
- **Alpha 意味着默认关闭**：v1.33 上必须先启用 `HPAConfigurableTolerance` gate，且该字段在后续版本里仍可能变化，生产环境引入前应关注 KEP-4951 的晋级状态。
- **它与 `behavior` 里已有的 `stabilizationWindowSeconds` 是互补关系**：后者按「时间」过滤抖动（一段时间内的建议值取极值），容差按「幅度」过滤抖动，两者可以叠加使用。

一句话概括：v1.33 把 HPA 唯一的全局魔法数字变成了每个工作负载自己的参数，代价是你得自己判断该填多少。
