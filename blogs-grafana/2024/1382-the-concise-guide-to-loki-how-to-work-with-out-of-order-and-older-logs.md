# Loki 简明指南：如何处理乱序与更早的日志

> 原文标题：The concise guide to Loki: How to work with out-of-order and older logs
> 原文链接：https://grafana.com/blog/the-concise-guide-to-loki-how-to-work-with-out-of-order-and-older-logs/
> 发布日期：2024-01-05

---


## 核心要点

- 自从几年前发布的 Loki 2.0 起，我们已经不再使用这些外部 index 类型
- 你可以把这个配置值改大一些，比如 48 小时，这样就能在今天查询昨天的日志
- 但我强烈反对这么做，因为这会迫使 Loki 对所有 48 小时内的查询都去问 ingester
- 技术上说它被定义为 max_chunk_age/2，但你应该像我们在 Grafana Labs 那样把 max_chunk_age 设为两小时（后面会细说）
- 这确实简化了 Loki 的内部实现，但对很多真实场景来说是个很大的不便

## 导读

本周这篇「Loki 简明指南」，我想聚焦 Grafana Loki 历史上的一个有趣话题：摄入乱序日志。（全文分 4 个小节展开。）

---

跟这个项目待久一些的人可能还记得，有一段时期 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 会拒绝任何比它已收到的日志行更早的日志。这确实简化了 Loki 的内部实现，但对很多真实场景来说是个很大的不便。

这个不便如此之大，以致我们几年前决定解决它。当时 Owen Diehl 写了一篇很好的[博客](https://grafana.com/blog/2021/12/03/new-feature-in-loki-2.4-no-more-ordering-constraint/?pg=blog&plcmt=body-txt)，详细说明了解决方案里涉及的工程考量。如果你想了解方案是怎么造出来的细枝末节，那篇很值得一读，但高层总结大致是这样的：工程永远充满取舍，我们试图在性能、运营成本与功能之间找到平衡，从而给出我们认为对 Loki 及其用户最有效的方案。

今天这篇文章我想聊聊这些取舍 —— 不太关注我们*为什么*做这些取舍，而更多关注它们*如何*影响你使用 Loki 的方式。我会用一些动画来帮助可视化它的工作机制，并解释当你把更早的日志摄入 Loki 时应该预期什么。所以系好安全带，准备迎接：「简明排序指南」！

## 乱序摄入如何工作

正如我在[本系列第一篇](https://grafana.com/blog/2023/12/11/open-source-log-monitoring-the-concise-guide-to-grafana-loki/?pg=blog&plcmt=body-txt)中所述，Loki 的设计重点是摄入时高速、低成本。它也一般预期在处理较新的数据（也就是它收到的数据的时间戳在距离当前时间几秒到几分钟之内）。因此，我们做乱序方案的首要目标，是确保 Loki 在合理时间内接受并存储延迟到达的日志。

我们把「合理的时间」定义为一小时。技术上说它被定义为 `max_chunk_age/2`，但你应该像我们在 Grafana Labs 那样把 `max_chunk_age` 设为两小时（后面会细说）。Loki 对乱序日志摄入的规则是这样的：

> 任何在**某个 stream 最近收到的日志**之后一小时内收到的日志都会被接受并存储。任何比**某个 stream 最近收到的日志**早一小时以上的日志都会被拒绝，并返回一条错误信息：「Entry too far behind」。

上面这句话里有两个非常重要的概念，是围绕 Loki 如何接受旧日志产生困惑的主要来源。我把它们都加粗了：`most recent log` 与 `for a stream`。

顾名思义，`most recent log` 指的是 Loki 收到的、时间戳最新的那条日志。听起来很简单，对吧？那么困惑来自哪里呢？当你把它与 `for a stream` 放在一起时就来了。因为 Loki 是逐个 stream 判断「最近日志」的，所以你不能自动假设自己的所有 stream 都对齐在同一时间点。

也许一些做得不那么好的动画在这里会有帮助！先看单个 stream：

现在把这个例子扩展为多个 stream：

希望这能帮助澄清 Loki 是如何接收旧日志的！

## 重要配置

有几个重要配置与 Loki 如何处理日志条目的排序有关，接下来我们看看它们。

### 摄入更早的数据

在 Loki 配置的 [limits\_config](https://grafana.com/docs/loki/latest/configure/?pg=blog&plcmt=body-txt#limits_config) 部分，有两个设置控制旧数据的摄入：


```
reject_old_samples: true
reject_old_samples_max_age: 1w
```

有意思的是，这些默认值很大程度上与 Loki 的历史包袱有关 —— 曾经它可以把 Amazon DynamoDB 用作 index 类型。使用 DynamoDB 时，Loki 会对较旧的表调整吞吐量供给以节省成本，这意味着它不再能接受较旧时间范围的数据。

自从几年前发布的 Loki 2.0 起，我们已经不再使用这些外部 index 类型。如果你想把比一周更早的日志、或者任何时间段的数据发送给 Loki，尽管把 `reject_old_samples: false` 或者把这个窗口调大。

### 乱序窗口

开头我提到乱序数据的窗口是：


```
max_chunk_age / 2
```

`max_chunk_age` 可以在 [ingester 配置](https://grafana.com/docs/loki/latest/configure/?pg=blog&plcmt=body-txt#ingester)中找到。

这里的默认值是两小时。我*强烈不建议*通过提高这个值来扩大乱序窗口。在 Grafana Labs 我们不这么运行 Loki，所以我也没法轻易告诉你你会遇到什么挑战。我建议尝试用 labels 把 stream 分开，让它们能被分别摄入。

如果你决定无视我的建议，那务必把 `query_ingesters_within` 的值提高到与你的 `max_chunk_age` 匹配，以确保这些数据可被查询。

## 摄入旧数据时的查询注意事项

把更早的数据摄入 Loki 时，有一个重要考量需要知晓。具体来说，如果你想让 Loki 摄入早于当前时间两小时以上的数据，**这些数据不会立即被查询到。**

这是因为我们在上一节提到的配置：`query_ingesters_within`。这个配置的名字可能有点让人困惑，但它的本质含义是「只查询距离当前时间这个窗口内的 ingester」。这里默认是三小时；任何针对当前时间三小时以内数据的查询都会被发送到 ingester，超出这个窗口的则不会。

Loki 这样设计，是因为我们知道 ingester 允许的 `max_chunk_age` 是两小时。因此，不去向 ingester 索要我们知道它没有的数据，可以显著减少 ingester 的磨损。换句话说，如果你查询昨天的日志，我们不会向 ingester 要，因为它不该有昨天的日志。

你可能看到的问题在于：如果你*确实*在发送昨天的日志给 Loki，那么这些日志*确实*在 ingester 里，直到它们被 flush 到存储（最多两小时）。在被 flush 之前，它们不会出现在查询结果里。

你*可以*把这个配置值改大一些，比如 48 小时，这样就能在今天查询昨天的日志。但我强烈反对这么做，因为这会迫使 Loki 对所有 48 小时内的查询都去问 ingester。这会让 ingester 做多得多的活，运营成本更高。它还会损害正常场景下的性能 —— 那种场景下 ingester 本不该有任何超过两小时的数据。

如果你是为了回填（backfill）操作而摄入旧数据，我建议干脆等两个小时让它们全部 flush。如果你有一个常规业务流程在摄入更旧的日志、且不想等，那你也许可以考虑修改 `query_ingesters_within`，但要意识到这可能在成本和性能上带来负面的运营取舍。

## 结论

希望这有助于解释 Loki 中乱序日志摄入与旧日志摄入是如何工作的。我们确实努力在「支持 Loki 的典型用例」与「照顾其他用例」之间找到恰当平衡 —— 并且尽量不增加成本、不牺牲性能。

如果你想了解更多，可以看看[我的 Grafana Labs 作者页面](https://grafana.com/author/ed/?pg=the-concise-guide-to-loki-how-to-work-with-out-of-order-and-older-logs&plcmt=in-text)，发现我们 Loki 指南的其他篇目！

下图对比了「在乱序窗口内」与「超出窗口」两种情况的处理结果：

```
  stream A 时间轴 ──────────────────────────────────────▶
    t-90m      t-60m      t-30m      t-10m      now
      │          │          │          │          │
      │          │          │          │          ● 最近收到的日志 (t-10m)
      │          │          │          │
      │          │          │          └─ ✅ 距最近日志 0m   → 接受
      │          │          └──────────── ✅ 距最近日志 30m  → 接受
      │          └─────────────────────── ✅ 距最近日志 50m  → 接受
      └────────────────────────────────── ❌ 距最近日志 80m  → 拒绝
                                              Entry too far behind

  stream B 时间轴 ──────────────────────────────────────▶
    t-90m      t-60m      t-30m      t-10m      now
      │          │          │          │          │
      │          │          │          │          ● 最近收到的日志 (t-10m)
      └──────────┴──────────┴──────────┴────────── 各自独立判断

  注意：A 的「最近日志」不影响 B。两个 stream 的窗口互不相干。
```

关键点在于「最近收到的日志」是逐 stream 计算的，因此判断一条日志是否被拒，取决于它所属的那个 stream 的时间线，不是全局时间线。

> 💡 **译注**：Loki 之所以对乱序这么敏感，是因为它把同一 stream 的日志按时间顺序追加到 chunk 里，chunk 一旦被封存就不可改写。允许任意乱序意味着要么频繁回写已封存的 chunk，要么保留大量开放 chunk，两者都会破坏 Loki「摄入快、成本低」的设计目标。所以它的折中方案是「允许一小时的乱序缓冲」，超过这个范围就只能靠 labels 把数据拆成不同 stream 来绕开。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等能力最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 自从几年前发布的 Loki 2.0 起，我们已经不再使用这些外部 index 类型
- 你可以把这个配置值改大一些，比如 48 小时，这样就能在今天查询昨天的日志
- 但我强烈反对这么做，因为这会迫使 Loki 对所有 48 小时内的查询都去问 ingester

**行文脉络**

- 乱序摄入如何工作
- 重要配置
- 摄入旧数据时的查询注意事项
- 结论

*（本段由正文结构与核心要点自动整理。）*
