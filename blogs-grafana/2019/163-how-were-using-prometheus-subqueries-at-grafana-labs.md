# 我们在 Grafana Labs 如何使用 Prometheus 子查询

> 原文标题：How We’re Using Prometheus Subqueries at Grafana Labs.
> 原文链接：https://grafana.com/blog/how-were-using-prometheus-subqueries-at-grafana-labs/
> 发布日期：2019-04-02

---

## 核心要点

- Prometheus 2.7 引入的 subquery 允许对「函数输出」再取 range vector，写法是 `expr[范围:步长]`，把原本必须两级表达式才能完成的计算压进一条查询。
- 计费场景从「recording rule 预先算好 `rate`，再查 `quantile_over_time(0.95, …[30d])`」合并成 `quantile_over_time(0.95, sum by (…) (rate(…[5m]))[30d:])` 一条查询。
- 真正的收益不是少写一行，而是摆脱 recording rule：recording rule 必须事先声明、改动不会回溯生效，导致「需要函数结果的 range vector」的临时探索几乎无法进行。
- 产能规划场景用同一条套路：把 cAdvisor 的 CPU 用量 counter 先 `rate` 再 `[7d:]` 取 P95，与 kube-state-metrics 的 `cpu requests` 做比较，找出超配的 Pod。
- 子查询没有改变 PromQL 的基本禁忌：仍然必须先 `rate` 后 `sum`，`rate((success+failure)[1m])` 是错的，应写成 `rate(success[1m]) + rate(failure[1m])`。
- 当年禁止这类查询的两条理由中，「性能太差」已随 2.0 新存储引擎失效，只剩「防止你写出 rate-of-sum」这一条，最终在 PromCon 后的 dev summit 上决定放开。

## 导读

这篇短文回答的是一个很具体的工程问题：Prometheus 为什么长期不允许对函数结果取 range vector，2.7 放开之后在真实生产里到底能换来什么。作者给出的两个例子——Grafana Cloud 的按量计费和全球多集群的 CPU request 定容——的共同点在于，它们都需要「先对时间序列做一次瞬时计算，再对计算结果做长时间窗口的聚合」。在子查询之前，这条路只能靠 recording rule 铺好，而 recording rule 的「先声明、不回溯」特性会掐死一切临时探索。读完你能掌握 subquery 的语法位置、知道它替代的是哪一类 recording rule，也能看清放开这个能力时 Prometheus 团队权衡的到底是什么。

---

在 [Prometheus 2.7 版本](https://github.com/prometheus/prometheus/releases/tag/v2.7.0)中，Ganesh Vernekar 加了一个叫 "Subqueries"（子查询）的特性。Ganesh 在 Prometheus 博客上[写过一篇子查询用法说明](https://prometheus.io/blog/2019/01/28/subquery-support/)。本文分享我们在 Grafana Labs 使用它的两个真实例子。

子查询让某一类查询可以以 ad hoc 的方式打到 [Prometheus](/oss/prometheus/?pg=how-were-using-prometheus-subqueries-at-grafana-labs&plcmt=in-text) 上。在此之前，Prometheus 不允许你对一个函数的输出取 [range vector](https://prometheus.io/docs/prometheus/latest/querying/basics/#range-vector-selectors)，你只能对时间序列选择器取 range vector。我们当初主要用两条理由来为这个限制辩护：(1) 我们认为这类查询的性能会很差；(2) 它顺带阻止了你去算 [rate of a sum——这在 Prometheus 里是绝对不该做的事](https://www.robustperception.io/rate-then-sum-never-sum-then-rate)。

但过去几年变了很多。Prometheus 2.0 引入了新的存储引擎，查询性能也做了大量改进，所以理由 (1) 已经不成立了——于是在去年 8 月的 [PromCon 之后的 dev summit](https://groups.google.com/forum/#!topic/prometheus-developers/NdvpnJnttRo) 上，我们决定是时候把子查询加进来。

> 💡 **译注**：range vector（范围向量）与 instant vector（瞬时向量）的区别，是理解子查询的关键。普通查询 `rate(x[5m])` 里的 `[5m]` 只是「取最近 5 分钟的原始样本」，属于时间序列选择器；而子查询的 `[30d:]` 是把「某个表达式在每一个 step 上的求值结果」当成一条新的时间序列，再取它最近 30 天的点。也就是说，Prometheus 会先把内层表达式按 step 反复求值一遍（相当于临时生成一堆 recording rule 样本），外层函数再对这些点做聚合。方括号里 `范围:步长` 的步长可以省略，省略时用查询的全局 step。

下图把这条求值链拆开画：

{{< figure src="/images/posts/grafana/163-how-were-using-prometheus-subqueries-at-grafana-labs/01-subquery-eval.svg" caption="子查询的执行顺序是「由内向外」：内层表达式按 step 逐点求值生成中间序列，方括号把它重采样成 range vector，外层 _over_time 函数再对其聚合。" >}}

## 计费

我们在 Grafana Labs 使用子查询的第一个例子是计费。Grafana Cloud 采用按量计费，其中一部分基于你每分钟的 P95 数据点数量。在 Prometheus 2.7 和子查询之前，我们需要用一条 recording rule 来算摄取速率：

```
record: id_namespace:cortex_distributor_received_samples_total:sum_rate
expr: sum by (id, namespace) (rate(cortex_distributor_received_samples_total[5m]))
```

……然后再用一条单独的查询，借 [quantile\_over\_time](https://prometheus.io/docs/prometheus/latest/querying/functions/#aggregation_over_time) 函数算出它的 P95：

```
quantile_over_time(0.95, id_namespace:cortex_distributor_received_samples_total:sum_rate[30d])
```

有了子查询，我们可以把这一切合并成一条：

```
quantile_over_time(0.95, sum by (id, namespace) (rate(cortex_distributor_received_samples_total[5m]))[30d:])
```

这里最大的好处是我们不再需要 recording rule。recording rule 必须提前声明，而且对它的修改不会回溯生效，这使得「需要函数结果的 range vector」的临时查询实验变得非常困难。

## 容量规划

我们在 Grafana Labs 使用子查询的第二个例子是容量规划。我们在全球一组 Kubernetes 集群上运行 Grafana Cloud。我们需要确保自己的作业拥有足够资源，以便在延迟目标内服务流量；同时又不希望在利用率不足的机器上白花钱。因此我们紧盯 Pod 的 CPU 利用率，并确保把容器的 CPU requests 定得合适。

为了拿到好的利用率，我们按 CPU 使用量的 P95 来设置容器的 CPU requests。每容器的 CPU 使用量由 cAdvisor 以 counter 形式导出。要算出每秒 CPU 使用量，你必须套上 `rate` 函数：

```
record: container_name_pod_name_namespace:container_cpu_usage_seconds_total:sum_rate_5m
expr: sum by (container_name, pod_name, namespace) (rate(container_cpu_usage_seconds_total{namespace="cortex-ops", container_name!="POD"}[5m]))
```

而要看最近 7 天的 P95 CPU 使用量：

```
quantile_over_time(0.95, container_name_pod_name_namespace:container_cpu_usage_seconds_total:sum_rate_5m[7d])
```

有了子查询，我们现在可以把它合成单条查询：

```
quantile_over_time(0.95,
  sum by (container_name, pod_name, namespace) (
    rate(container_cpu_usage_seconds_total{namespace="cortex-ops", container_name!="POD"}[5m])
  )[7d:]
)
```

额外的好处是，你可以用 [kube-state-metrics](https://github.com/kubernetes/kube-state-metrics) 把配置好的 CPU requests 也导出成一个指标（需要一点小手段让标签与 cAdvisor 对齐）：

```
sum by (container_name, pod_name, namespace) (
  label_join(
    label_join(
      kube_pod_container_resource_requests_cpu_cores,
      "pod_name", "", "pod"
    ),
    "container_name", "", "container"
  )
)
```

再把两条查询组合起来，找出配额不足的 Pod：

```
  quantile_over_time(0.95,
    sum by (container_name, pod_name, namespace) (
      rate(container_cpu_usage_seconds_total{namespace="cortex-ops", container_name!="POD"}[5m])
    )[7d:]
  )
>
  sum by (container_name, pod_name, namespace) (
    label_join(
      label_join(
        kube_pod_container_resource_requests_cpu_cores,
        "pod_name", "", "pod"
      ),
      "container_name", "", "container"
    )
  )
```

> 💡 **译注**：这里两次 `label_join` 是为了解决「指标同名不同源」的对齐问题。cAdvisor 的指标用 `pod_name` / `container_name` 标签，而 kube-state-metrics 用的是 `pod` / `container`，两边的标签名不同就无法用 `by` 对齐，`label_join` 把旧标签的值复制到一个新标签上（分隔符为空串），从而让两侧的聚合维度一致。这也是 Prometheus 里做「资源配额 vs 实际用量」类查询的标准前置动作。

## 容易踩的坑

和「普通」查询一样，用子查询时你也绝不能在 `rate` 之前做 `sum`。例如，不能写 `rate((success+failure)[1m])`，而必须写 `rate(success[1m]) + rate(failure[1m])`。这是因为 `rate` 函数需要对 counter 重置做特殊处理，而一旦你先把这个 counter 与另一个 counter 聚合过，它就没法再做这件事了。别为了化简而掉进去。

## 总结

- 子查询的语法位置是「表达式后面直接跟 `[范围:步长]`」，它把内层表达式的逐 step 求值结果当成一条新时间序列，再交给外层 `_over_time` 之类的函数聚合。
- 它真正替代的是「为了拿函数结果的 range vector 而不得不长期维护的 recording rule」，不是「所有 recording rule」。真正高频、跨多个仪表盘复用的中间结果，用 recording rule 预计算仍然更划算。
- recording rule 的两个性质——必须事先声明、修改不回溯——决定了它只适合稳定指标，不适合 ad hoc 探索；子查询补的正是这块空白。
- 放开这个能力的前提是存储与查询性能已经足够好；在 Prometheus 2.0 之前，「性能会很差」这条理由是成立的。
- 子查询不豁免 PromQL 的语义约束：counter 的 `rate` 必须先做，再聚合。`rate((a+b)[1m])` 这类写法在子查询里依然是错的，而且比以前更容易被写出来。
