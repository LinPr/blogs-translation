# PromQL 向量匹配：它是什么，以及它如何影响你的 Prometheus 查询

> 原文标题：PromQL vector matching: what it is and how it affects your Prometheus queries
> 原文链接：https://grafana.com/blog/promql-vector-matching-what-it-is-and-how-it-affects-your-prometheus-queries/
> 发布日期：2024-12-14

---


## 核心要点

- 其中水属性的约占我们 285 只总数的 5.26%
- 这正是第一个例子显示 100% 的原因——Prometheus 在两侧向量间找到了一对匹配，那就是带 type=water 标签的那条；其余查询结果没有匹配上，于是被丢弃了
- 验证一下，water 属性的占比是 5.26%，与我们之前算的一致
- 你可以把瞬时向量看作一个 (v1, t1) 的「值—时间」对，而区间向量是一个数组 [(v1, t1), (v2, t2), (v3, t3), …]
- 此外还有一种标量（scalar）类型，是单个浮点值，不带任何时间含义——例如 v1

## 导读

*Dawid Dębowski 是 [G2A.COM](http://G2A.COM) 的软件工程师，也是一位 Grafana Champion。他拥有计算机科学硕士学位，在可观测性方面的主要兴趣是 PromQL 与用 Grafana 做数据可视化。*（全文分 5 个小节展开。）

---

你是否曾写过一条自认为很棒的 PromQL 查询，期待它返回你想要的精确结果，运行时却只得到「No data」？如果是，那你可能掉进了 PromQL 向量匹配（vector matching）的陷阱。

本文将概述 PromQL 中的向量是什么，包括不同类型以及它们为什么重要。我们还会解释向量匹配的概念，并用 Prometheus 和 Grafana 走一个实例。

> *注：如果你想更深入了解 PromQL 查询的整体机制，也可以看看[这篇博客](https://grafana.com/blog/2024/10/08/inside-promql-a-closer-look-at-the-mechanics-of-a-prometheus-query/?pg=promql-vector-matching-what-it-is-and-how-it-affects-your-prometheus-queries&plcmt=in-text)。*

## Prometheus 向量概述

在 Prometheus 中，几乎每个查询都会返回一个*向量*，即一组时间序列数据点。它要么是*瞬时向量（instant vector）*，要么是*区间向量（range vector）*。

你可以把[瞬时向量](https://prometheus.io/docs/prometheus/latest/querying/basics/#instant-vector-selectors)看作一个 `(v1, t1)` 的「值—时间」对，而[区间向量](https://prometheus.io/docs/prometheus/latest/querying/basics/#range-vector-selectors)是一个数组 `[(v1, t1), (v2, t2), (v3, t3), …]`。每个向量还可以带标签，标签不同即意味着是不同的向量。

此外还有一种*标量（scalar）*类型，是单个浮点值，不带任何时间含义——例如 `v1`。这些关于向量和标量的定义之所以重要，是因为二元运算。如你所想，标量除以标量很简单，向量除以标量也简单（向量的每个元素的值都除以该标量）。但向量除以向量呢？

在 PromQL 中，算术二元运算只为瞬时向量定义（试图用区间向量除以区间向量会报错）。[按照 Prometheus 文档](https://prometheus.io/docs/prometheus/latest/querying/operators/#arithmetic-binary-operators)的说法，对两个瞬时向量做二元运算，等于把二元运算符分别作用于左侧向量的每个元素与它在右侧向量中的匹配元素。

看起来很复杂，对吧？我们用一个例子把它讲清楚。

## 搭建环境

假设我们部署了一个简单的抓宝可梦（Pokémon）应用。该应用暴露 `pokemon_caught_total` 指标（一个简单的 counter），带一个 `type` 标签表示宝可梦属性。抓取指标用 Prometheus，可视化用 Grafana。

先来一条简单查询：`pokemon_caught_total{type="water"}`，它显示应用自生命周期开始以来累计抓到的 `water` 属性宝可梦数量。

可以看到，这是个瞬时向量——它有时间位置，也有值。另一条快速查询显示，我们目前一共抓了 285 只宝可梦。其中水属性的约占我们 285 只总数的 `5.26%`。

看看 Prometheus 会说什么：

好吧，这……出乎意料。等等，我们忘了在除数外面加 `sum`。这样应该就行了！

还是没结果。那到底发生了什么？

## 向量匹配

[Prometheus 文档](https://prometheus.io/docs/prometheus/latest/querying/operators/#vector-matching)中有关于元素匹配的说明。当两个瞬时向量之间做算术运算时，Prometheus 会比较两个向量中的全部标签，试图在它们之间找到匹配。未匹配上的向量会被从结果中丢弃。这正是第一个例子显示 100% 的原因——Prometheus 在两侧向量间找到了一对匹配，那就是带 `type=water` 标签的那条；其余查询结果没有匹配上，于是被丢弃了。同样，第二个例子返回 `No data` 也是这个原因，尽管两侧都有数据：`sum` 的结果是一个没有任何标签的向量，所以 Prometheus 无法把「有标签」匹配到「无标签」。

这就是为什么在两个向量之间使用二元运算时要格外留心——有时结果看起来是对的，其实不对，因为 Prometheus 并没有匹配到它本该匹配的所有向量。

## 解决办法

最简单的解决办法是让左右两侧向量拥有一致的标签。在计算 `water` 属性宝可梦占比这个例子里，只需把左侧运算的标签剥掉：

既然我们在左侧查询了所有感兴趣的宝可梦，我们也可以对左侧用 `sum` 得到各序列的总和。现在两侧都没有标签，Prometheus 就能匹配它们了。然而，如果我们想画一张「已抓各属性宝可梦占比」的图呢？

在聚合上使用分组（grouping）会让我们回到原点：

如果我们想在同一张图上对比这些数据，创建多个图表或使用 [Grafana 变量](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=promql-vector-matching-what-it-is-and-how-it-affects-your-prometheus-queries&plcmt=in-text)都不是选项。幸运的是，PromQL 提供了几个关键字，让我们能匹配标签集合不同的向量：`on` 和 `ignoring`。用这些关键字，我们告诉 Prometheus 应按哪些标签 `on` 做向量匹配，或匹配时应 `ignoring`（忽略）哪些标签。如果你用的是一对一匹配（一侧的每个向量必须精确匹配另一侧的一个向量），只需在二元运算符后面加上其中一个关键字即可。

回到计算 `water` 属性宝可梦占比：

可以看到，我们让 Prometheus `on` 一个空标签集来做匹配，因为两侧的公共标签集是空的。同时，因为左侧恰好只有一个向量匹配右侧的一个向量，这是一对一匹配，`on` 关键字就够了。

但当我们要把左侧的多个向量匹配到右侧的一个向量时呢？如你所见，这里报错了：

左侧有许多向量，却只匹配右侧的一个向量——这就是多对一匹配。这种情况下，我们必须用 `group_left` 或 `group_right` 关键字告诉 Prometheus 我们希望标签来自哪一侧（哪一侧代表「多」）。想保留左侧的标签时用 `group_left`，想保留右侧的时用 `group_right`：

现在我们就得到了所有宝可梦属性的占比。验证一下，`water` 属性的占比是 `5.26%`，与我们之前算的一致。

下图归纳了匹配的三种情形：

```
  一对一（one-to-one）           多对一（many-to-one）
  ┌────┐  ┌────┐               ┌────┐ ┐
  │ A  │─▶│ A' │               │ A  │ │
  └────┘  └────┘               ├────┤ │ 左侧「多」
  ┌────┐  ┌────┐               │ B  │ ├─▶  ┌────┐
  │ B  │─▶│ B' │               ├────┤ │    │ Σ  │ 右侧「一」
  └────┘  └────┘               │ C  │ │    └────┘
    标签须完全一致              └────┘ ┘
    或写 on(...) / ignoring(...)    需 group_left 保留左侧标签
                                    需 group_right 保留右侧标签
                                    → 否则报错
```

*注：[Prometheus 文档](https://prometheus.io/docs/prometheus/latest/querying/operators/#group-modifiers)提到 group_* 属于高级用法，应审慎考虑。*

## 小结

现在你知道向量之间的二元运算并不像表面看起来那么直白！如果你想拿这些指标和示例宝可梦应用玩一玩，可以访问这个 [GitHub 仓库](https://github.com/Davenury/PromQL-Vector-Matching-Demo)。

你也可以在这些 [PromQL 文档](https://prometheus.io/docs/prometheus/latest/querying/basics/#time-series-selectors)中了解更多向量的内容，算术运算的逻辑在[这里](https://prometheus.io/docs/prometheus/latest/querying/operators/#arithmetic-binary-operators)有详细描述。本文讨论的例子可以轻松迁移到真实场景，例如 HTTP 响应时间或 HTTP 状态码——比如用来计算全部流量中错误状态码的占比。

这次就到这里，感谢你的阅读！

> 💡 **译注**：向量匹配的坑在实践里最常见的两个表现：一是「No data」，二是一个看起来合理但其实是错的数值（本文第一个例子里返回 100% 就是典型）。原因都一样——Prometheus 只保留标签能对上的配对。记住这条经验法则：**参与运算的两个向量，其标签集必须在业务上表示「同一个东西」**。`sum(...)` 去掉标签后变成一条无标签序列，与带 `pod`、`type` 等标签的序列天然无法匹配。另外 `group_left` 在语义上做的是「把右侧单个值广播到左侧的多个序列」，并顺带把右侧某些标签复制过来（`group_left(info)` 这种写法），这跟 SQL 里的 JOIN 借字段很像——只不过它不是关系代数，无法保证一一对应，所以多对一必须显式声明。

*想了解 Grafana Cloud？[免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)* *即可获得永久免费层。*

---

## 总结

**关键结论**

- 其中水属性的约占我们 285 只总数的 5.26%
- 这正是第一个例子显示 100% 的原因——Prometheus 在两侧向量间找到了一对匹配，那就是带 type=water 标签的那条；其余查询结果没有匹配上，于是被丢弃了
- 验证一下，water 属性的占比是 5.26%，与我们之前算的一致

**行文脉络**

- Prometheus 向量概述
- 搭建环境
- 向量匹配
- 解决办法
- 小结

*（本段由正文结构与核心要点自动整理。）*
