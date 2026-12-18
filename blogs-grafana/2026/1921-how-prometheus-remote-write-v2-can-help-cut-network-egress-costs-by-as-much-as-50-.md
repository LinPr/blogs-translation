# Prometheus Remote Write v2 如何帮助把网络出口成本降低多达 50%

> 原文标题：How Prometheus Remote Write v2 can help cut network egress costs by as much as 50%
> 原文链接：https://grafana.com/blog/how-prometheus-remote-write-v2-can-help-cut-network-egress-costs-by-as-much-as-50-/
> 发布日期：2026-02-03

---


## 核心要点

- 在这篇博客中，我们将解释 v2 的好处，并演示如何在 Alloy 中启用它
- remote write v1 协议在发送指标 sample 方面做得很好，但它设计的年代，指标元数据（metric type、unit、help text）还没有今天这样必要
- 下图对比 v1 与 v2 的传输差异
- "我们即将在原子性和批处理上做的大量工作，将让我们能在 remote write 请求里引入符号表（symbol table），从而降低带宽占用
- 近五年之后，我们很高兴看到改进这些带宽约束的工作正在见效

## 导读

早在 2021 年，Grafana Labs CTO Tom Wilkie（时任产品副总裁）就[在 PromCON 上演讲](https://grafana.com/blog/2021/05/26/the-future-of-prometheus-remote-write/?pg=how-prometheus-remote-write-v2-can-help-cut-network-egress-costs-by-as-much-as-50&plcmt=in-text)，谈到 Prometheus 的 remote write 能力亟需改进。（全文分 1 个小节展开。）

---

"通过 remote write 发送时，我们每个 sample 用 10 到 2 个字节，而 Prometheus 在本地磁盘上每个 sample 只占 1 到 2 个字节，所以改进空间非常大，"Wilkie 当时说。"我们即将在原子性和批处理上做的大量工作，将让我们能在 remote write 请求里引入符号表（symbol table），从而降低带宽占用。"

近五年之后，我们很高兴看到改进这些带宽约束的工作正在见效。Prometheus Remote Write v2 于 2024 年被提出，即便目前仍处于实验状态，我们已经看到 Prometheus 后端和遥测采集器中的采用者收获了值得关注的收益（也就是显著的成本节省！）。

在这篇博客中，我们将解释 v2 的好处，并演示如何在 Alloy 中启用它。我们还会让你感受一下我们在出口（egress）成本上看到的巨大改进，以及你如何为自己的组织解锁类似的成本节省。

## 什么是 remote write，v2 好在哪？

当你想把指标发送到 Prometheus 后端时，你使用 [Prometheus Remote Write](https://prometheus.io/docs/specs/prw/remote_write_spec/)。remote write v1 协议在发送指标 sample 方面做得很好，但它设计的年代，指标元数据（metric type、unit、help text）还没有今天这样必要。同时，它也不是最高效的线路协议——每个 sample 都发送大量重复文本，累积起来会造就非常庞大的 payload。

下图对比 v1 与 v2 的传输差异：

```
  remote write v1
  ┌──────────────────────────────────────────────┐
  │ sample1: __name__="http_requests_total",     │
  │          job="api", instance="10.0.0.1:9090" │  ← 重复文本随每个
  │ sample2: __name__="http_requests_total",     │    sample 反复发送
  │          job="api", instance="10.0.0.1:9090" │
  └──────────────────────────────────────────────┘

  remote write v2（符号表）
  ┌──────────────────────────────────────────────┐
  │ symbol table: [0]=__name__ [1]=http_...      │
  │               [2]=job [3]=api ...            │
  ├──────────────────────────────────────────────┤
  │ sample1: 0→1, 2→3, 4→5                       │  ← 只传符号引用
  │ sample2: 0→1, 2→3, 4→5                       │
  └──────────────────────────────────────────────┘
```

> 💡 **译注**：这里的关键是"字符串重复传输"的成本。指标名、label 名和 label 值在时间序列里高度重复，v1 每发一个 sample 都要把这些字符串重新发一遍；v2 借用类似字典编码的思路，在同一批次内建立符号表，后续只发索引。因此压缩率取决于批次的重复度——label 基数越大、批次越小，收益越明显。文中提到的 "10 到 2 个字节" 指 v1 每 sample 的线路占用，而本地磁盘仅 1–2 字节，这个差距正是"出口成本"（egress cost）的来源：从自建环境跨区、跨云发往托管后端时，按流量计费会把差距直接换算成钱。

---

## 总结

**关键结论**

- 在这篇博客中，我们将解释 v2 的好处，并演示如何在 Alloy 中启用它
- remote write v1 协议在发送指标 sample 方面做得很好，但它设计的年代，指标元数据（metric type、unit、help text）还没有今天这样必要
- 下图对比 v1 与 v2 的传输差异

**行文脉络**

- 什么是 remote write，v2 好在哪？

*（本段由正文结构与核心要点自动整理。）*
