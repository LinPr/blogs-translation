# 如何用 KEDA 自动扩缩 Grafana Loki 查询

> 原文标题：How to autoscale Grafana Loki queries using KEDA
> 原文链接：https://grafana.com/blog/how-to-autoscale-grafana-loki-queries-using-keda/
> 发布日期：2022-10-21

---

## 核心要点

- Grafana Cloud Logs 每天摄取**数百 TB**、查询**数 PB** 数据，服务**数千个租户**，人工扩缩 querier 已不可行。
- 扩缩依据是 `cortex_query_scheduler_inflight_requests`——一个 **summary** 类型指标，等于「排队中查询 + 正在跑的查询」，用分位数规避短时尖峰。
- 阈值取 **4**：每个 querier 跑 6 个 worker，只用到 75%（`floor(6 × 0.75) = 4`）；公式为 `desiredReplicas = ceil[currentReplicas * (currentMetricValue / threshold)]`。
- ScaledObject 配置为 **10–50 个副本**、轮询 30s、取 P75、`max_over_time` 窗口 2 分钟。
- 加上 `scaleDown.stabilizationWindowSeconds: 1800`（30 分钟）后，副本数量的 **flapping 明显减少**；尽管上限比手工扩缩时更高，**平均副本数反而更低**，p90 查询延迟没有退化。

## 导读

Loki 的 querier 是读路径上真正干活的组件，而它的负载在一天之内会大幅波动：按峰值配容量浪费钱，按均值配容量扛不住。这篇文章完整记录 Grafana Labs 把 querier 从手工扩缩改成 KEDA 驱动的过程——为什么不用原生 HPA、为什么选这个指标、阈值怎么算出来、用 k6 怎么验证、上线后 flapping 怎么治理，以及最后用一条告警兜住「扩到上限了」这种情况。它是一份可以直接照着做的实操记录，而不是一篇 KEDA 简介。

---

[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 是 Grafana Labs 的开源日志聚合系统，灵感来自 [Prometheus](https://prometheus.io/)。Loki 可水平扩展、高可用、支持多租户。此外，[Grafana Cloud Logs](https://grafana.com/logs/?pg=blog&plcmt=body-txt) 是我们在 Grafana Loki 之上构建的全托管、轻量、高性价比日志聚合系统，为个人、团队和大型企业提供免费与付费方案。

我们以极大规模运营 Grafana Cloud Logs，集群分布在不同的区域和云平台上，比如 AWS、Microsoft Azure 和 Google Cloud。我们的云服务每天在数千个租户之间摄取数百 TB 数据、查询数 PB 数据。更麻烦的是，一天之内资源消耗会有很大的起伏，这让手工扩缩集群变得极其困难——既要对用户有响应性，又要对我们有成本效益。

本文介绍 Grafana Labs 的工程师如何用基于 Kubernetes 的事件驱动自动扩缩器（[KEDA](https://keda.sh/)）来更好地处理后端 Loki 查询。

## 为什么需要自动扩缩

Loki 读路径上负责处理 Grafana Cloud Logs 查询的组件之一是 *querier*，也就是把 [LogQL](https://grafana.com/docs/loki/latest/logql/?pg=blog&plcmt=body-txt) 查询匹配到日志上的组件。可以想见，要达到这么高的吞吐量，我们需要大量 querier。然而这个需求在一天中会随集群负载的显著变化而波动。直到最近，我们都是按负载手工扩缩 querier，但这个做法有三个主要问题：

1. 负载上升时，扩缩 querier 会滞后。
2. 我们可能过度配置集群，让 querier 长时间空转。
3. 它带来[运维苦役](https://sre.google/sre-book/eliminating-toil/)（operational toil），因为我们得手动把 querier 扩上去、缩下来。

为了解决这些问题，我们决定给 Kubernetes 里的 querier deployment 加上自动扩缩能力。

## 为什么选 KEDA

Kubernetes 自带一个水平扩缩 Pod 的方案：[HorizontalPodAutoscaler](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/)（HPA）。你可以用 HPA 基于 Kubernetes [metrics server](https://kubernetes.io/docs/tasks/debug-application-cluster/resource-metrics-pipeline/#metrics-server) 提供的指标，为 StatefulSet、Deployment 这类组件配置自动扩缩。metrics server 开箱即暴露 Pod 的 CPU 与内存用量，需要的话也可以给它喂更多指标。

CPU 和内存用量通常足以判断何时扩缩，但可能还有别的指标或事件需要考虑。在我们这个场景里，我们想基于一些 Prometheus 指标来扩缩。从 Kubernetes 1.23 起，HPA 就支持[外部指标](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/#scaling-on-custom-metrics)了，所以我们本可以选择 Prometheus adapter 来基于 Prometheus 指标扩缩。但 KEDA 让这件事更简单。

KEDA 是一个最初由 Microsoft 和 Red Hat 开发的开源项目，我们在 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 的类似场景里已经在内部使用它了。除了熟悉之外，我们选它是因为它更成熟，而且它允许基于来自不同数据源（例如 Prometheus）的事件和指标来扩缩任意 Pod。KEDA 构建在 HPA 之上，并暴露一个新的 Kubernetes metrics server，把新指标提供给由 KEDA 创建的 HPA。

下图是这几个组件的连接关系——关键点在于 KEDA 并没有取代 HPA，而是给 HPA 供数：

![KEDA 的定位：query-scheduler 暴露 inflight 指标给 Prometheus，KEDA 的 metrics server 把它转成 HPA 可消费的外部指标，HPA 再决定 querier Deployment 的副本数。](/images/posts/grafana/1035-how-to-autoscale-grafana-loki-queries-using-keda/01-keda-architecture.svg)

## 我们如何在 querier 上使用 KEDA

querier 从 query scheduler 队列里拉取查询，在 querier worker 上处理。因此，基于以下两点来扩缩是合理的：

- scheduler 队列长度
- querier 中正在运行的查询数

除此之外，我们希望避免因为短时负载尖峰而扩容。那种情况下，查询处理完的速度很可能比扩容还快。

基于这个思路，我们按「已入队查询数 + 正在运行的查询数」来扩缩，我们把这称为 **inflight requests**。query scheduler 组件会暴露一个新指标 `cortex_query_scheduler_inflight_requests`，它用 [summary](https://grafana.com/blog/2022/03/01/how-summary-metrics-work-in-prometheus/?pg=blog&plcmt=body-txt) 来跟踪 inflight 请求的分位数。使用分位数，我们就可以在指标出现短时尖峰时不去扩容。

有了这个指标，我们就能用查询里的 quantile（Q）和 range（R）参数来微调扩缩行为。Q 越高，指标对短时尖峰越敏感。R 增大时，我们降低了指标随时间的变化幅度。R 值更大有助于防止 autoscaler 过于频繁地改动副本数。

```
sum(
  max_over_time(
    cortex_query_scheduler_inflight_requests{namespace="%s", quantile=""}[]
  )
)
```

然后我们需要设定一个阈值，这样才能从指标值算出期望副本数。querier worker 从队列处理查询，每个 querier 配置为运行 6 个 worker。我们希望给尖峰留一些余量，所以目标是只用到这些 worker 的 75%。因此阈值取每个 querier 6 个 worker 的 75% 向下取整，也就是 4 个 worker。

下面这个等式定义了如何从当前副本数、指标值和配置的阈值算出期望副本数：

`desiredReplicas = ceil[currentReplicas * ( currentMetricValue / threshold )]`

举例来说，如果有 1 个副本、20 个 inflight 请求，而目标是用到每个 querier 6 个 worker 中的 75%（即 4 个），那么新的期望副本数就是 5：

`desiredReplicas = ceil[1 * (20 / 4)] = 5`

基于这个思路，我们现在可以创建 KEDA ScaledObject 来控制 querier 的自动扩缩。下面的资源定义配置 KEDA 从 [http://prometheus.default:9090/prometheus](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 拉取指标。它最多扩到 50 个 querier、最少缩到 10 个 querier，使用 inflight 请求指标的第 75 百分位，并在两分钟内聚合其最大值。扩缩阈值仍然是每个 querier 4 个 worker。

```yaml
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
    name: querier
    namespace: <REDACTED INTERNAL DEV ENV>
spec:
    maxReplicaCount: 50
    minReplicaCount: 10
    pollingInterval: 30
    scaleTargetRef:
        kind: Deployment
        name: querier
    triggers:
        - metadata:
              metricName: querier_autoscaling_metric
              query: sum(max_over_time(cortex_query_scheduler_inflight_requests{namespace=~"REDACTED", quantile="0.75"}[2m]))
              serverAddress: http://prometheus.default:9090/prometheus
              threshold: "4"
          type: prometheus
```

> 💡 **译注**：为什么阈值是 4 而不是 6？`desiredReplicas = ceil(currentReplicas × currentMetricValue / threshold)` 的本质是「每个副本应该承担阈值那么多的指标量」。如果把阈值设成 6（worker 满打满算），只要负载稍微超过预期，查询就会在 querier 里排队，延迟立刻恶化；留 25% 余量相当于用一点额外成本换一个缓冲池，让突增的查询有 worker 可接。这也解释了上文为什么要用 summary 的分位数而不是平均值：平均值会把尖峰摊平，导致阈值触发得太晚；而 `max_over_time` 窗又要配上 `quantile="0.75"`，就是为了「宁可早扩一点、不要晚扩一步」。

## 用 Grafana k6 测试

在把方案部署到内部和生产环境之前，我们做了若干实验和基准测试来验证它。要做基准测试，还有什么比 [Grafana k6](https://k6.io/) 更合适？

借助 [k6 的 Grafana Loki 扩展](https://grafana.com/blog/2022/06/08/a-quick-guide-to-load-testing-grafana-loki-with-grafana-k6/?pg=blog&plcmt=body-txt)，我们[写了一个 k6 测试](https://gist.github.com/salvacorts/7f6fe8e53dcbdfc38606f3892918cfcc)，由多个虚拟用户（VU；实际上就是 runner 线程）向 Loki 开发集群迭代发送不同类型的查询。我们尝试用下面的序列来模拟真实世界中的可变流量：

1. 用两分钟从 5 个 VU 增加到 50 个。
2. 保持 50 个 VU 一分钟。
3. 在 30 秒内从 50 个 VU 增加到 100 个 VU，再用 30 秒回到 50 个，制造一次负载尖峰。
4. 重复上一次尖峰。
5. 最后，在两分钟内从 50 个 VU 降到 0。

在下面的图中，可以看到这次测试在云服务里的样子，以及测试期间 inflight 请求数和 querier 副本数的变化。一开始 querier 随负载上升而扩容，最后在测试结束后几分钟缩回去。

一旦验证了方案按预期工作，下一步就是用真实负载来试。

## 部署与调优

为了验证实现在真实场景下满足需求，我们把 autoscaler 部署到了内部环境。在此之前，所有实验都在隔离环境中进行，负载全部由 k6 产生。接下来，我们得估算最大和最小副本数的合适取值。

对于最小副本数，我们检查了过去 7 天里 75% 时间点的平均 inflight 请求数，目标是让 querier 的利用率达到 75%。

```
clamp_min(ceil(
    avg(
        avg_over_time(cortex_query_scheduler_inflight_requests{namespace=~"REDACTED", quantile="0.75"}[7d])
    ) / scalar(floor(vector(6 * 0.75)))
), 2)
```

对于最大副本数，我们把当前副本数与「处理过去 7 天 inflight 请求第 50 百分位所需的 querier 数」结合起来。由于每个 querier 运行 6 个 worker，我们把 inflight 请求数除以 6。

```
clamp_min(ceil(
    (
        max(
            max_over_time(cortex_query_scheduler_inflight_requests{namespace=~"REDACTED", quantile="0.5"}[7d])
        ) / 6
        >
        max (kube_deployment_spec_replicas{namespace=~"REDACTED", deployment="querier"})
    )
    or
    max(
        kube_deployment_spec_replicas{namespace=~"REDACTED", deployment="querier"}
    )
), 20)
```

估算出合适的最小与最大副本数之后，我们把 autoscaler 部署到内部环境。从下图可以看到，我们达到了预期效果：querier 随负载上升而扩容，负载下降后再缩回去。

你可能会注意到副本数有频繁的波动——也叫 [flapping](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/#flapping)——这是因为扩缩指标值一直在变。如果在刚扩容之后很快就缩掉大量 Pod，你会在 Kubernetes 里为调度这些 Pod 消耗很多资源。而且这可能影响查询延迟，因为我们需要频繁拉起新的 querier 来处理这些查询。幸运的是，HPA 提供了配置[稳定窗口](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/#stabilization-window)的机制来缓解这种频繁波动，你可能也猜到了，KEDA 同样支持。

`spec.advanced.horizontalPodAutoscalerConfig.behavior.scaleDown.stabilizationWindowSeconds` 参数让你配置从 0 秒（立即缩容）到 3,600 秒（一小时）之间的冷却期，默认值 300 秒（五分钟）。算法很简单：我们用一个覆盖所配置时长的滑动窗口，把副本数设为该时间窗内出现过的最大值。在我们的场景里，配置了 30 分钟的稳定窗口：

```yaml
spec:
    advanced:
        horizontalPodAutoscalerConfig:
            behavior:
                scaleDown:
                    stabilizationWindowSeconds: 1800
```

下图显示副本数的曲线形状现在更均匀了。仍有一些情况是在缩容后不久又扩容，但总会有这样的边缘情况。我们还需要为这个参数找一个适合自身负载形状的好取值，但总体上看尖峰变少了。

而且，尽管我们配置的最大副本数比手工扩缩 Loki 时高出不少，加上 autoscaler 之后的平均副本数反而更低。平均副本数更低，意味着 querier deployment 的持有成本更低。

此外，可以看到没有出现自动扩缩导致查询延迟退化的迹象。下图是 7 月 21 日 12:00 UTC 启用自动扩缩前后查询与范围查询的 p90 延迟（单位：秒）。

最后，我们需要一种方式来判断何时该提高最大副本数。为此我们创建了一条告警，当 autoscaler 长时间运行在所配置的最大副本数时触发。下面的代码片段包含这个指标，如果它在至少三小时内都求值为真就会触发。

```
name: LokiAutoscalerMaxedOut
expr: kube_horizontalpodautoscaler_status_current_replicas{namespace=~"REDACTED"} == kube_horizontalpodautoscaler_spec_max_replicas{namespace=~"REDACTED"}
for: 3h
labels:
severity: warning
annotations:
description: HPA {{ $labels.namespace }}/{{ $labels.horizontalpodautoscaler }} has been running at max replicas for longer than 3h; this can indicate underprovisioning.
summary: HPA has been running at max replicas for an extended time
```

## 了解更多关于 Grafana Loki 自动扩缩的内容

Loki 文档中新增了一份[自动扩缩运维指南](https://grafana.com/docs/loki/next/operations/autoscaling_queriers/?pg=blog&plcmt=body-txt)。我们期待继续提升 Loki 的易用性、让它更具成本效益。希望这篇博客对你有用，也欢迎看看我们更多[关于 Loki 的内容](https://grafana.com/tags/loki/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 和 dashboard 最省事的方式。我们有慷慨的永久免费额度，以及适配各种场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **选 KEDA 而非 Prometheus adapter**：KEDA 复用 HPA 的算法、只负责喂外部指标，且团队在 Mimir 上已有生产经验——成熟度和熟悉度比「少一个组件」更重要。
- **指标设计比阈值更重要**：用 summary 的 P75 而非均值，再叠加 `max_over_time` 窗口，目的是对「真实负载」而非「瞬时抖动」做反应。
- **阈值 = 单副本容量 × 目标利用率**：6 个 worker × 75% ≈ 4，留出的 25% 是给突增查询的缓冲，不是浪费。
- **flapping 是必然后果，稳定窗口是解药**：`stabilizationWindowSeconds` 取窗口内最大值，代价是缩容变慢；30 分钟是起点，不是标准答案。
- **上下限要由历史数据推出来**：下限取 7 天内 75% 分位时间的均值，上限取 7 天 P50 峰值所需副本数与当前副本数的较大者，再用 `clamp_min` 兜底。
- **必须配一条「已到上限」告警**：`LokiAutoscalerMaxedOut` 持续 3 小时即说明上限设低了，否则你只会看到延迟慢慢变差而不知道为什么。
