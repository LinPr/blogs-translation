# 从 traces 生成 metrics 并控制基数：细看 Tempo 中的 HyperLogLog

> 原文标题：Generating metrics from traces with cardinality control: A closer look at HyperLogLog in Tempo
> 原文链接：https://grafana.com/blog/generating-metrics-from-traces-with-cardinality-control-a-closer-look-at-hyperloglog-in-tempo/
> 发布日期：2026-03-04

---


## 核心要点

- 在我们的场景里，我们发现只需要 5KB，每租户内存减少 99.9%，而且不需要在内存里存储被拒绝的序列
- 这意味着，举例来说，一个生成 50 万条序列的租户会在 metrics-generator 里消耗 8MB 内存
- 更重要的是，估算值相对真实数字只有 3% 的误差
- 要算出精确基数，每条序列需要 16 字节：8 字节用一个 64 位哈希标识每条唯一序列，另外 8 字节存一个时间戳，记录该序列最后一次更新的时间，以便我们能剔除过期序列
- 假设你把上限设为 500,000

## 导读

假设你把上限设为 500,000。一旦达到这个上限，就不再生成新的序列。但这有个盲点：你无法知道有多少序列被丢弃，也不知道活跃序列的总需求是多少。（全文分 1 个小节展开。）

---

我们解决这个问题的第一种方法是计算真实基数，但这被证明不可持续。要算出精确基数，每条序列需要 16 字节：8 字节用一个 64 位哈希标识每条唯一序列，另外 8 字节存一个时间戳，记录该序列最后一次更新的时间，以便我们能剔除过期序列。这意味着，举例来说，一个生成 50 万条序列的租户会在 metrics-generator 里消耗 8MB 内存。考虑到有数千个租户，内存占用很快就会达到 GB 量级。

这就是 HyperLogLog 登场的地方。

## HyperLogLog 来救场

[HyperLogLog](https://en.wikipedia.org/wiki/HyperLogLog) 是一种概率型数据结构，能用极少的内存估算基数。在我们的场景里，我们发现只需要 5KB，每租户内存减少 99.9%，而且不需要在内存里存储被拒绝的序列。更重要的是，估算值相对真实数字只有 3% 的误差。

如果你看[代码](https://github.com/grafana/tempo/blob/main/modules/generator/registry/cardinality.go)，可以看到我们在 metrics-generator 里对 HyperLogLog 算法的实现，以及关于其工作原理的一些注释。要点是：我们并没有使用单个 HyperLogLog 实例（通常称为 sketch）；相反，我们使用的是一组 HyperLogLog sketch 构成的滑动窗口。原因是 HyperLogLog 非常擅于计数，但一旦元素被计入，就无法从中减去。这是该数据结构本身的局限。

下图对比精确计数与 HyperLogLog 估算的内存代价：

```
  精确计数（每条活跃序列 16 字节）
  ┌──────────────────────────────────────────────┐
  │ series hash (8B) + last-updated ts (8B)      │
  │ 50 万序列 ≈ 8 MB / 租户                      │
  │ 数千租户 → GB 级内存                         │
  └──────────────────────────────────────────────┘

  HyperLogLog（滑动窗口 sketch）
  ┌──────────────────────────────────────────────┐
  │ 仅估算基数，不保留序列成员                   │
  │ 约 5 KB / 租户（↓99.9%）                     │
  │ 误差约 3%                                    │
  │ 滑动窗口：新 sketch 进入，旧 sketch 过期丢弃 │
  │ → 绕开「HLL 无法减元素」的限制               │
  └──────────────────────────────────────────────┘
```

> 💡 **译注**：这段解释了两个设计取舍。第一，为什么不用精确集合：精确基数需要为每条序列保存哈希与时间戳（16 字节），规模上去后内存不可控，因此用概率估算换取数量级的内存下降，代价是 3% 误差——对于"判断是否接近上限"这类用途，3% 完全够用。第二，为什么要用滑动窗口而不是单个 sketch：HyperLogLog 只支持插入不支持删除，若要统计"最近一段时间内的活跃序列数"，就必须让旧数据自然过期——于是按时间切片维护多个 sketch，窗口向前滑动时丢弃最老的整个 sketch，这样就以"只能整体丢弃一个时间片"的粒度近似实现了减法。这个题目也正是 Grafana Tempo 2.10 中新增 `tempo_metrics_generator_registry_active_series_demand_estimate` 指标的基础。

---

## 总结

**关键结论**

- 在我们的场景里，我们发现只需要 5KB，每租户内存减少 99.9%，而且不需要在内存里存储被拒绝的序列
- 这意味着，举例来说，一个生成 50 万条序列的租户会在 metrics-generator 里消耗 8MB 内存
- 更重要的是，估算值相对真实数字只有 3% 的误差

**行文脉络**

- HyperLogLog 来救场

*（本段由正文结构与核心要点自动整理。）*
