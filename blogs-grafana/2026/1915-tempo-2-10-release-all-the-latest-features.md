# Tempo 2.10 发布：新的 TraceQL 功能、面向 LLM 优化的 API 响应、vParquet5 等

> 原文标题：Tempo 2.10 release: new TraceQL features, LLM-optimized API responses, vParquet5, and more
> 原文链接：https://grafana.com/blog/tempo-2-10-release-all-the-latest-features/
> 发布日期：2026-01-29

---


## 核心要点

- 位于 30 万 active series 的黄色水平线是 tempo_metrics_generator_registry_max_active_series
- 然而，如果你把最大 active series 设为比如 30 万，你就无从知道有多少序列被丢弃、也不知道 active series 的总需求是多少
- 了解更多请见该 PR、12 月的 Tempo 社区电话会议以及 Tempo API 文档
- 该值默认为零，表示无限制
- 所谓 cardinality，指的是集合中唯一元素的个数，在这里就是唯一指标序列的数量

## 导读

位于 30 万 active series 的黄色水平线是 tempo_metrics_generator_registry_max_active_series；然而，如果你把最大 active series 设为比如 30 万，你就无从知道有多少序列被丢弃、也不知道 active series 的总需求是多少；了解更多请见该 PR、12 月的 Tempo 社区电话会议以及 Tempo API 文档。全文分 1 个小节展开。

---

如果你想看原始 JSON，只要去掉这个头部再对比即可。

*注：这种新的响应格式是实验性的，可能还会变化。*

了解更多请见[该 PR](https://github.com/grafana/tempo/pull/5962/changes)、[12 月的 Tempo 社区电话会议](https://www.youtube.com/watch?v=w7NmzKfU734&list=PLDGkOdUX1Ujqe8WZ8T1h2pNjpll0t-KLw&index=2)以及 [Tempo API 文档](https://grafana.com/docs/tempo/latest/api_docs/?pg=tempo-2-10-release-all-the-latest-features&plcmt=in-text)。

## metrics-generator 的增强

[metrics-generator](https://grafana.com/docs/tempo/latest/metrics-from-traces/metrics-generator/?pg=tempo-2-10-release-all-the-latest-features&plcmt=in-text) 是一个可选的 Tempo 组件，从摄入的 span 中派生指标。它内部运行一组 processor，每个 processor 摄入 span 并产出指标。metrics-generator 生成的指标既能提供 [RED（Rate/Error/Duration）指标](https://grafana.com/docs/tempo/latest/metrics-from-traces/metrics-queries/?pg=tempo-2-10-release-all-the-latest-features&plcmt=in-text#red-metrics-traceql-and-promql)，也能提供服务图（service graphs），展示服务之间的关系。这些能力依赖一组生成的 [span metrics](https://grafana.com/docs/tempo/latest/metrics-from-traces/span-metrics/?pg=tempo-2-10-release-all-the-latest-features&plcmt=in-text) 和服务指标。

Tempo 2.10 中的以下功能，为调整 span metrics 与服务图的规模和调优提供了新手段，并且在你受限于 cardinality、需要设置最大 [active series](https://grafana.com/docs/tempo/latest/metrics-from-traces/metrics-generator/active-series/?pg=tempo-2-10-release-all-the-latest-features&plcmt=in-text#active-series) 时，仍能尽可能榨取价值。

### 估算 active series 需求

随着生成的指标序列越来越多，它们占用的存储空间也越多，成本会很高。你可以用 `tempo_metrics_generator_registry_max_active_series` 设置生成指标序列的上限，超过上限的新序列会被拒绝。该值默认为零，表示无限制。然而，如果你把最大 [active series](https://grafana.com/docs/tempo/latest/metrics-from-traces/metrics-generator/active-series/?pg=tempo-2-10-release-all-the-latest-features&plcmt=in-text#active-series) 设为比如 30 万，你就无从知道有多少序列被丢弃、也不知道 active series 的总需求是多少。

为此，我们新增了 `tempo_metrics_generator_registry_active_series_demand_estimate`——一个用于估算 active series 需求的新指标。

这在 active series 达到上限时尤其有用。该指标使用 [HyperLogLog](https://en.wikipedia.org/wiki/HyperLogLog) 算法，以每租户极低的内存开销来估算 [cardinality](https://grafana.com/blog/what-is-high-cardinality-and-is-it-as-scary-as-people-make-it-out-to-be-/?pg=tempo-2-10-release-all-the-latest-features&plcmt=in-text)，而无需把被拒绝的序列存在内存里。所谓 cardinality，指的是集合中唯一元素的个数，在这里就是唯一指标序列的数量。对运维者来说，这个指标尤其有用，因为它能显示租户正在尝试创建、却创建不了多少条序列。

下图有助于说明这一点：

- 位于 30 万 active series 的黄色水平线是 `tempo_metrics_generator_registry_max_active_series`
- 被最大值截顶的蓝线是 `tempo_metrics_generator_registry_active_series`
- 在最大值上下都能延展的绿线是 `tempo_metrics_generator_registry_active_series_demand_estimate`

下图示意这三个指标之间的关系：

```
  序列数
    ▲
    │                    ╱ 绿线：demand_estimate（真实需求）
    │        ╱──────────╱   黄线：max_active_series（上限）
    │   ╱───╱      ╱
    │ ╱        ╱  ← 蓝线被截顶，超出部分被拒绝
    │╱────────╱
    └──────────────────────────────▶ 时间
      需求 < 上限   需求 > 上限
```

> 💡 **译注**：这个指标解决的是"限流后盲区"问题。指标序列数一旦被 cap 住，你看到的曲线就永远是一条贴着天花板的直线，既不知道超了多少，也不知道该不该调高上限、该找哪个租户谈。HyperLogLog 的价值在于：它用固定的极小内存估算去重后的数量，因此可以在**不保存被拒绝序列**的前提下，告诉你"如果没有上限，这个租户本会创建多少条"。运维据此判断是容量不足还是租户配置有问题。

---

## 总结

**关键结论**

- 位于 30 万 active series 的黄色水平线是 tempo_metrics_generator_registry_max_active_series
- 然而，如果你把最大 active series 设为比如 30 万，你就无从知道有多少序列被丢弃、也不知道 active series 的总需求是多少
- 了解更多请见该 PR、12 月的 Tempo 社区电话会议以及 Tempo API 文档

**行文脉络**

- metrics-generator 的增强

*（本段由正文结构与核心要点自动整理。）*
