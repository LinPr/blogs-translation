# 优化 Kubernetes Vertical Pod Autoscaler 的响应速度

> 原文标题：Optimizing Kubernetes Vertical Pod Autoscaler responsiveness
> 原文链接：https://www.cncf.io/blog/2023/02/24/optimizing-kubernetes-vertical-pod-autoscaler-responsiveness/
> 发布日期：2023-02-24
> 原文作者：川井拓真（Takuma Kawai），Miraxia

---

## 核心要点

- 默认 VPA（vertical-pod-autoscaler-0.11.0）的推荐区间会被「历史长度」放大：只有 3 分钟历史、实测 0.6 cpu 时，推荐区间是 `[0.27 cpu, 289 cpu]`，Pod 怎么用都不会触发调整。
- 想让它几分钟内反应，必须改两处：调小 `--recommender-interval` 与 `--updater-interval`，并削弱 `confidenceMultiplier` 对区间的放大效应。
- 只把 interval 调到 `10s` 还不够——决定区间宽度的系数（`0.001`、`-2.0` 等）在源码里是硬编码的，改了 interval 仍然等不到动作。
- 作者最终把代码改成固定 ±30% 的区间（`LowerLimit = 实测值 × 0.7`、`UpperLimit = 实测值 × 1.3`），并注释掉上下限的 confidence multiplier，这样演示中 5–10 分钟内必能观察到 VPA 反应。
- `--cpu-histogram-decay-half-life=10s`、`--recommender-interval=10s` 这类值只适合演示，原文明确警告不要照抄到生产集群。
- 根本原因是设计取向：VPA 就是被设计成「不要频繁改 resource requests」，想让它按分钟级响应，只能改源码。

## 导读

VPA 是 Kubernetes 里少数需要「删 Pod 才能改资源」的控制器，因此它天然保守：推荐算法会随着观测历史变长而收窄区间，避免因为短期尖峰就把 Pod 反复杀掉重建。这篇文章讲的是相反的需求——作者所在公司要做一个 5 到 10 分钟的现场演示，需要 VPA 在演示时间内明显动起来。文章先拆解 VPA 的三个组件和推荐算法，再逐项说明改哪些参数、为什么只改参数不够、最后如何在源码里把区间固定成 ±30%。读完你会清楚 VPA 的响应速度到底被什么卡住，以及哪些旋钮根本不在配置里。

---

几周前，我一直在想办法优化 [Vertical Pod Autoscaler](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler) 的性能。公司里正在筹备一场演讲，时长 5 到 10 分钟，而 VPA 的默认行为对我们来说太慢了。最后我不得不修改它的源码，才能在几分钟这个量级上动态改变 Pod 的 resource requests。

本文介绍 VPA 的工作原理，以及一种优化其性能的方法，包括代码修改。

## 什么是 Vertical Pod Autoscaler？

[Vertical Pod Autoscaler](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler)（VPA）让我们可以动态定义 [resource requests](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/)。它观察 Pod 的 CPU 与内存利用率，并在运行时更新这些 [resource requests](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/)。

## Vertical Pod Autoscaler 如何工作？

VPA 由以下三个组件构成：

- [admission-controller](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/admission-controller)
- [recommender](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender)
- [updater](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/updater)

[admission-controller](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/admission-controller) 注册一个 [admission webhook](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/)，用来修改 Pod 的创建请求。

[recommender](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender) 检查目标 Pod 的资源用量，估算推荐的 resource requests，然后更新与目标 Pod 关联的 VPA 对象。这个过程周期性执行。

[updater](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/updater) 检查 VPA 对象里记录的推荐 resource requests；如果目标 Pod 的*当前* resource requests 与该推荐值不匹配，它就删除这个 Pod。

当 Deployment 或 ReplicaSet 的某个 Pod 被 [updater](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/updater) 删除后，ReplicaSet 控制器会发现 Pod 数量不足，并尝试创建新 Pod。Pod 创建请求被发送到 api-server，api-server 调用 [admission-controller](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/admission-controller) 注册的 webhook。[admission-controller](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/admission-controller) 根据推荐的 resource requests 值修改 Pod 创建请求。最终新 Pod 带着合适的 resource requests 被创建出来。

下图示意四个角色之间的闭环关系：

{{< figure src="/images/posts/cncf/320-optimizing-kubernetes-vertical-pod-autoscaler-responsiveness/01-control-loop.svg"
    caption="VPA 的控制回路：recommender 周期性算推荐并写回 VPA 对象，updater 发现实际 requests 与推荐不符就删 Pod，重建时由 admission webhook 把新值注入。" >}}

> 💡 **译注**：为什么 VPA 只能靠「删 Pod」来改资源？因为在 `vertical-pod-autoscaler-0.11.0` 的时代，`spec.containers[].resources` 对运行中的容器是**不可变**的——Kubernetes 没有原地修改容器 cgroup 限额的能力（In-place Pod Vertical Scaling 当时还只是 KEP 草案）。所以 VPA 的「调整」必然表现为一次重建，而重建意味着中断。这也是它默认做得如此保守的原因：每一次调整都有业务代价。

## 修改周期性任务的执行频率

[admission-controller](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/admission-controller) 在 Pod 创建请求发生时同步工作，所以本文可以不用管它。它永远不会影响 VPA 的响应速度。

由于 [recommender](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender) 与 [updater](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/updater) 是周期性工作的，它们的执行频率就很重要。这可以通过 [`--recommender-interval`](https://github.com/kubernetes/autoscaler/blob/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender/main.go#L39) 和 [`--updater-interval`](https://github.com/kubernetes/autoscaler/blob/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/updater/main.go#L43) 两个选项修改。

你可以修改 [`recommender-deployment.yaml`](https://github.com/kubernetes/autoscaler/blob/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/deploy/recommender-deployment.yaml) 和 [`updater-deployment.yaml`](https://github.com/kubernetes/autoscaler/blob/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/deploy/updater-deployment.yaml) 来修改这些选项，如下所示：

```
Patch license: Apache-2.0 (same as original autoscaler)
https://github.com/kubernetes/autoscaler

diff --git a/vertical-pod-autoscaler/deploy/recommender-deployment.yaml b/vertical-pod-autoscaler/deploy/recommender-deployment.yaml
index f45d87127..739c35da6 100644
--- a/vertical-pod-autoscaler/deploy/recommender-deployment.yaml
+++ b/vertical-pod-autoscaler/deploy/recommender-deployment.yaml
@@ -38,3 +38,9 @@ spec:
         ports:
         - name: prometheus
           containerPort: 8942
+        command:
+        - /recommender
+        - --v=4
+        - --stderrthreshold=info
+        - --prometheus-address=http://prometheus.monitoring.svc
+        - --recommender-interval=10s
diff --git a/vertical-pod-autoscaler/deploy/updater-deployment.yaml b/vertical-pod-autoscaler/deploy/updater-deployment.yaml
index a97478a8e..b367f1a04 100644
--- a/vertical-pod-autoscaler/deploy/updater-deployment.yaml
+++ b/vertical-pod-autoscaler/deploy/updater-deployment.yaml
@@ -43,3 +43,7 @@ spec:
           ports:
             - name: prometheus
               containerPort: 8943
+          args:
+          - --v=4
+          - --stderrthreshold=info
+          - --updater-interval=10s
```

其余选项 `--v`、`--stderrthreshold` 和 `--recommender-interval` 是 [`recommender/Dockerfile`](https://github.com/kubernetes/autoscaler/blob/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender/Dockerfile#L22) 与 [`updater/Dockerfile`](https://github.com/kubernetes/autoscaler/blob/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/updater/Dockerfile#L23) 中定义的默认值。

警告：`--recommender-interval=10s` 和 `--updater-interval=10s` 对正常用例来说过于频繁。不要直接复制粘贴到你的真实集群！

## 推荐算法

尽管 [updater](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/updater) 的响应速度只靠 [`--updater-interval`](https://github.com/kubernetes/autoscaler/blob/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/updater/main.go#L43) 就能控制，但对 [recommender](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender) 我们还需要更多修改。要提升 [recommender](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender) 的响应速度，我们必须理解推荐算法。

[recommender](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender) 为 Pod 定义 [resource requests](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) 的上下限，而 [updater](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/updater) 检查 Pod 的*当前* [resource requests](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) 是否落在推荐区间内。问题在于，如果 Pod 的资源利用率变化很快，[recommender](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender) 的设计就是把这组上下限放得更宽。对真实场景来说这个设计是合理的，但在我们的演示里，我希望它们反应得更快。

[recommender](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender) 记录目标 Pod 的资源利用率历史，如果波动性过高，就把推荐区间放得更宽。你可以用 [`--cpu-histogram-decay-half-life`](https://github.com/kubernetes/autoscaler/blob/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender/main.go#L68) 选项削弱这种波动性的影响。

```
Patch license: Apache-2.0 (same as original autoscaler)
https://github.com/kubernetes/autoscaler

diff --git a/vertical-pod-autoscaler/deploy/recommender-deployment.yaml b/vertical-pod-autoscaler/deploy/recommender-deployment.yaml
index 739c35da6..09113a02e 100644
--- a/vertical-pod-autoscaler/deploy/recommender-deployment.yaml
+++ b/vertical-pod-autoscaler/deploy/recommender-deployment.yaml
@@ -44,3 +44,4 @@ spec:
         - --stderrthreshold=info
         - --prometheus-address=http://prometheus.monitoring.svc
         - --recommender-interval=10s
+        - --cpu-histogram-decay-half-life=10s
```

警告：`--cpu-histogram-decay-half-life=10s` 对正常用例来说太快了。不要直接复制粘贴到你的真实集群！

另一个把推荐区间放得更宽的因素，是资源利用率历史的长度。

根据 [`CreatePodResourceRecommender`](https://github.com/kubernetes/autoscaler/blob/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender/logic/recommender.go#L101-L149) 的实现，它组合了下面这几个[*估算器*](https://github.com/kubernetes/autoscaler/blob/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender/logic/estimator.go)：

- [`percentileEstimator`](https://github.com/kubernetes/autoscaler/blob/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender/logic/estimator.go#L97-L104)：返回实际的资源利用率
- [`marginEstimator`](https://github.com/kubernetes/autoscaler/blob/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender/logic/estimator.go#L138-L146)：给推荐值加上[安全边际](https://github.com/kubernetes/autoscaler/blob/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender/logic/recommender.go#L26)
- [`confidenceMultiplier`](https://github.com/kubernetes/autoscaler/blob/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender/logic/estimator.go#L127-L136)：根据资源利用率历史的长度把推荐区间放得更宽

[`confidenceMultiplier`](https://github.com/kubernetes/autoscaler/blob/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender/logic/estimator.go#L127-L136) 按如下公式把推荐区间放得更宽：

```
LowerLimit = MeasuredResourceUtilization / (1 + 0.001 / HistoryLengthInDays)^2
UpperLimit = MeasuredResourceUtilization * (1 + 1 / HistoryLengthInDays)
```

如果我们只有 3 分钟长的历史，且 MeasuredResourceUtilization = 0.6 cpu，[`confidenceMultiplier`](https://github.com/kubernetes/autoscaler/blob/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender/logic/estimator.go#L127-L136) 会这样计算（3 分钟即 0.002 天）：

```
LowerLimit = 0.6cpu / (1 + 0.001/0.002)^2 = (1/2.1904) * 0.6cpu = 0.27cpu
UpperLimit = 0.6cpu * (1 + 1/0.002)          = 481 * 0.6cpu     = 289cpu
```

在这种情况下，只要 Pod 的 `resources.requests.cpu` 落在 `[0.27 cpu, 289 cpu]` 区间内，什么都不会发生。换句话说，[updater](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/updater) 会判断「啊，这个 Pod 请求的资源在建议区间内，暂时不用管它」。

由于这个建议区间是以「天」为量级变化的，只要我用默认实现，在 5 到 10 分钟的演讲里就永远看不到 VPA 有任何反应。

请注意，本节描述得略不精确，因为我没有解释[资源利用率直方图](https://github.com/kubernetes/autoscaler/blob/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender/model/aggregate_container_state.go)，但我认为结论大体上是正确的。

下图把两种区间算法并排对比：

{{< figure src="/images/posts/cncf/320-optimizing-kubernetes-vertical-pod-autoscaler-responsiveness/02-range-compare.svg"
    caption="左边是默认行为：历史只有 3 分钟时，上限被放大到实测值的 481 倍，几乎不可能被触发；右边是作者改造后：区间固定为实测值的 ±30%，Pod 一超界就重建。" >}}

## 修改推荐算法

不幸的是，[决定推荐区间宽度的参数是硬编码的](https://github.com/kubernetes/autoscaler/blob/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler/pkg/recommender/logic/recommender.go#L118-L143)。所以我决定改代码。

我们这次演示的需求是……

- 推荐上下限不应受历史长度影响
- 推荐值应反映实测的资源利用率
- 我们应当能够在几分钟内把实际资源用量操纵到推荐区间之外

我按照这些需求做了如下新设计。对手工操纵来说，越简单越好。

```
LowerLimit = MeasuredResourceUtilization * 0.7
UpperLimit = MeasuredResourceUtilization * 1.3
```

这个新设计可以按下面的方式实现。

```
Patch license: Apache-2.0 (same as original autoscaler)
https://github.com/kubernetes/autoscaler

diff --git a/vertical-pod-autoscaler/pkg/recommender/logic/recommender.go b/vertical-pod-autoscaler/pkg/recommender/logic/recommender.go
index bc2320cca..cdce617fd 100644
--- a/vertical-pod-autoscaler/pkg/recommender/logic/recommender.go
+++ b/vertical-pod-autoscaler/pkg/recommender/logic/recommender.go
@@ -111,9 +111,9 @@ func CreatePodResourceRecommender() PodResourceRecommender {
 	lowerBoundEstimator := NewPercentileEstimator(lowerBoundCPUPercentile, lowerBoundMemoryPeaksPercentile)
 	upperBoundEstimator := NewPercentileEstimator(upperBoundCPUPercentile, upperBoundMemoryPeaksPercentile)

-	targetEstimator = WithMargin(*safetyMarginFraction, targetEstimator)
-	lowerBoundEstimator = WithMargin(*safetyMarginFraction, lowerBoundEstimator)
-	upperBoundEstimator = WithMargin(*safetyMarginFraction, upperBoundEstimator)
+	targetEstimator = WithMargin(0, targetEstimator)
+	lowerBoundEstimator = WithMargin(-0.3, lowerBoundEstimator)
+	upperBoundEstimator = WithMargin(0.3, upperBoundEstimator)

 	// Apply confidence multiplier to the upper bound estimator. This means
 	// that the updater will be less eager to evict pods with short history
@@ -126,7 +126,7 @@ func CreatePodResourceRecommender() PodResourceRecommender {
 	// 12h history    : *3    (force pod eviction if the request is > 3 * upper bound)
 	// 24h history    : *2
 	// 1 week history : *1.14
-	upperBoundEstimator = WithConfidenceMultiplier(1.0, 1.0, upperBoundEstimator)
+	// upperBoundEstimator = WithConfidenceMultiplier(1.0, 1.0, upperBoundEstimator)

 	// Apply confidence multiplier to the lower bound estimator. This means
 	// that the updater will be less eager to evict pods with short history
@@ -140,7 +140,7 @@ func CreatePodResourceRecommender() PodResourceRecommender {
 	// 5m history   : *0.6 (force pod eviction if the request is < 0.6 * lower bound)
 	// 30m history  : *0.9
 	// 60m history  : *0.95
-	lowerBoundEstimator = WithConfidenceMultiplier(0.001, -2.0, lowerBoundEstimator)
+	// lowerBoundEstimator = WithConfidenceMultiplier(0.001, -2.0, lowerBoundEstimator)

 	return &podResourceRecommender{
 		targetEstimator,
```

> 💡 **译注**：注意 `WithMargin(-0.3, ...)` 这个写法——安全边际在这里被「反向」使用了。原本 margin 是给推荐值留余量（+fraction），保证资源够用；这里给下限传负数，等于把下限压到实测值的 70%，给上限传正数，把上限抬到 130%。于是「推荐区间」从安全缓冲区变成了一个**触发器**：只要利用率跑出 ±30%，updater 就会动手。这也解释了为什么作者要注释掉两个 `WithConfidenceMultiplier`——它们会再乘一层与历史长度相关的系数，把刚收窄的区间重新放大，让前面的改造失效。

## 结论

- [Vertical Pod Autoscaler](https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler) 的设计取向就是不要过于频繁地修改 [resource requests](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/)
- 不幸的是，决定修改频率的参数是硬编码的
- 想让它按分钟量级响应资源利用率的变化，你必须修改源码

## 其他人的相关工作

- In-place Pod Vertical Scaling 特性（进行中）

## 参考资料

- <https://github.com/kubernetes/autoscaler/tree/vertical-pod-autoscaler-0.11.0/vertical-pod-autoscaler>
- <https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/>
- <https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/>
- [其他公司的商标与注册商标](https://www.miraxia.com/policy-e/)

---

## 总结

- **VPA 慢不是 bug，是设计。** 它用「历史越长、区间越窄」的 confidence multiplier 把短期尖峰挡在门外，代价是新 Pod 上线后的头几分钟里，推荐区间宽到几乎不可能被触发。3 分钟历史、0.6 cpu 的实测值换来 `[0.27, 289] cpu` 的区间，就是这个设计的直接体现。
- **配置能改的只有频率，改不了宽度。** `--recommender-interval`、`--updater-interval`、`--cpu-histogram-decay-half-life` 都只影响「多久算一次」「历史衰减多快」，而决定区间宽度的 `0.001`、`-2.0`、`1.0` 这些系数写死在 `recommender.go` 里。
- **±30% 固定区间的适用边界很窄。** 这种改造把 VPA 从「资源推荐器」变成了「阈值触发器」，适合演示与受控实验；生产环境里频繁删 Pod 会造成持续的中断和调度压力，原文也明确警告不要照抄那组 10 秒级的参数。
- **真正的解法是原地扩缩容。** 作者在「其他人的相关工作」里指向 In-place Pod Vertical Scaling——只有容器资源限额能在不重建 Pod 的前提下修改，VPA 才可能既快又安全。这也是后来 Kubernetes 社区推进该特性的动机之一。
- **一句话概括：** 想验证 VPA 行为，改 interval；想改变它的响应速度，只能改源码，而且要同时拆掉 confidence multiplier。
