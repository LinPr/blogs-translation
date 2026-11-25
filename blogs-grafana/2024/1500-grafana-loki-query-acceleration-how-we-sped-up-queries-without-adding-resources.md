# Grafana Loki 查询加速：我们如何在未增加资源的情况下加快查询

> 原文标题：Grafana Loki query acceleration: How we sped up queries without adding resources
> 原文链接：https://grafana.com/blog/grafana-loki-query-acceleration-how-we-sped-up-queries-without-adding-resources/
> 发布日期：2024-05-30

---


## 核心要点

- 峰值查询吞吐从 Loki 1.0 时代的 10 GB/s 增长到 3.0 之前就已超过 1 TB/s
- 换句话说，50% 的被搜索数据返回了空结果！
- 更糟的是，65% 的被处理数据（182 PB）每 100 万条日志最多只返回一条日志行
- 这意味着所有过滤查询都可能从 Bloom 中受益——顺带一提，我们目前观察到 Bloom 的大小约为日志本身的 2%
- 对上例而言，当 n-gram 长度为 3 时，我们需要至少 3 个字符的过滤表达式

## 导读

正如我们在[推出 Grafana Loki 最新大版本](https://grafana.com/blog/2024/04/09/grafana-loki-3.0-release-all-the-new-features/?pg=grafana-loki-query-acceleration-how-we-sped-up-queries-without-adding-resources&plcmt=in-text)时所说，过去五年我们在功能开发与支撑大规模用户之间保持平衡，让这个日志聚合系统不断成长。后者的很大一部分就是让查询快得多——这也是 Loki 3.0 的重点之一。（全文分 4 个小节展开。）

---

我们观察到，峰值查询吞吐从 Loki 1.0 时代的 10 GB/s 增长到 3.0 之前就已超过 1 TB/s。不过，要更进一步，并确保我们始终忠于「对开发者而言成本高效、易于使用」的原则，我们一直在寻找变得更聪明的机会。

例如，我们最近注意到[过滤查询（filter query）](https://grafana.com/docs/loki/latest/query/log_queries/?pg=blog&plcmt=body-txt#line-filter-expression)有个有趣的现象：它们接触了大量本不需要的数据。在一个七天窗口内，Grafana Labs 生产集群处理了 280 PB 日志。在这个总量中，约有 140 PB 被搜索的日志没有匹配任何过滤表达式。换句话说，50% 的被搜索数据返回了空结果！更糟的是，65% 的被处理数据（182 PB）每 100 万条日志最多只返回一条日志行。

当然，我们可以靠堆更多计算资源来解决吞吐问题，但这与我们让 Loki 成本高效、可扩展的愿景不符。相反，我们把这看作一个挑战*兼*机会：如何在保持 Loki 易用性与成本高效原则的同时，改善这些「快速返回」的过滤查询体验？

于是有了查询加速（query acceleration）——Loki 3.0 中包含的实验性功能。

## 我们在 Loki 中如何着手查询加速

在深入之前，先快速介绍本文会用到的两个概念：[n-gram](https://en.wikipedia.org/wiki/N-gram) 与 [Bloom filter](https://en.wikipedia.org/wiki/Bloom_filter)。

- 我们把 **n-gram** 用作子串的排列。例如对字符串 "abcdef"，不同的 trigram（n=3 的 n-gram）是 "abc"、"bcd"、"cde" 和 "def"。
- **Bloom filter** 是支持概率性匹配的数据结构。它允许假阳性，但*不允许*假阴性。它在数据库领域有很长的使用历史。

如前所述，我们观察到大多数数据在查询时是无关的——它们根本没有机会对那个特定查询产生价值。于是我们意识到，识别并排除这些无关数据，本质上等价于只搜索相关数据。更进一步，因为我们选择关注「数据不在哪里」，我们就去找一种空间高效的数据结构，能对「过滤查询的相关数据可能在哪」给出「足够好」的估计，从而让我们可以忽略其余数据。

另一个关键成分是 n-gram。它们让我们得以保持 Loki 如此易用的「结构无感知」（无 schema）。这会产生大量数据，但我们受益于一个事实：*许多日志行含有共同信息*。例如下面高亮为绿色的文本，展示了不同日志中重复出现的文本——也就是所谓的共同信息。

msg="adding item to cart" userID="a4hbfer74g" itemID="jr8fdnasd65u4"

msg="adding item to cart" userID="a4hbfer74g" itemID="78kjasdj4hs21"

msg="adding item to cart" userID="h74jndvys6" itemID="yclk37uzs95j8"

幸运的是，Bloom filter 的特性意味着重复是「免费」的，因此日志行的熵帮助我们解决了空间（成本）问题。

综合起来，我们最终得到如下方案，下一节会进一步展开。这意味着所有过滤查询都可能从 Bloom 中受益——顺带一提，我们目前观察到 Bloom 的大小约为日志本身的 2%。

在以上讨论之外，查询加速还带来了全新的查询分片（query sharding）策略：我们利用 Bloom filter 得出更少、更公平的查询分片。

传统上，Loki 通过分析 TSDB 索引统计信息，取最接近的 2 的幂来把数据切分成理论上大小大致相等的分片。不幸的是，当某些 series 的数据量远大于其他 series 时，往往并不成立。结果就是有些分片要处理比别的分片更多的数据。

现在我们在 query frontend 的规划阶段就直接用 Bloom filter 减少需要处理的 chunk 数量，并让每个分片查询需要处理的 chunk 数量分布均匀。

## Bloom filter 各组件如何工作

我们来深入看看 Bloom filter 是如何创建的，以及如何用于匹配过滤表达式。我们引入了两个新组件：Bloom compactor 与 Bloom gateway。

Bloom compactor 从对象存储中的 chunk 构建 Bloom filter。我们为每个 series 构建一个 Bloom，并聚合到 block 文件中。Bloom block 内的 series 遵循与 Loki [TSDB](https://grafana.com/docs/loki/latest/operations/storage/tsdb/?pg=blog&plcmt=body-txt) 相同的排序方案与分片计算方式。这在查询时带来数据局部性优势，因为同一分片中的 series 很可能位于同一 block。除了 block，compactor 还维护一组元数据文件，其中包含对 Bloom block 及其构建所依据的 TSDB 索引文件的引用。

Bloom compactor 可水平扩展，它们通过 ring 对租户分片，并声明 series key-space 子集的所有权。对某个 series，拥有它的 compactor 会遍历其 chunk 中的所有日志行并构建 Bloom。对每一行日志，我们计算其 n-gram，然后向 Bloom 追加每个 n-gram 的哈希，以及每个 n-gram 加上 chunk 标识符后的哈希。前者让 gateway 可以跳过整个 series，后者用于跳过单个 chunk。

例如，对 chunk "aaf67d" 中的日志行 "abcdef"，我们计算其 n-gram："abc"、"bcd"、"cde"、"def"。然后向该 series 的 Bloom 追加 hash("abc")、hash("abc" + "aaf67d") …… hash("def")、hash("def" + "aaf67d")。

另一端，Bloom gateway 处理来自 index gateway 的 chunk 过滤请求。该服务接收一组 chunk 与一个过滤表达式，把它们与 Bloom filter 匹配，剔除不匹配给定过滤表达式的 chunk。

与 Bloom compactor 一样，新的 gateway 也可水平扩展，并使用 ring 达成与 compactor 相同的目的：对租户与 series key-space 分片。index gateway 通过 ring 决定应把 chunk 过滤请求发给哪个 Bloom gateway，判断依据是这些 chunk 对应的 series 指纹。

由于 compactor 向 Bloom filter 加入的是 n-gram 而不是整行日志，Bloom gateway 可以执行部分匹配。对上例而言，过滤表达式 `|= "abcd"` 会产生两个 n-gram："abc" 与 "bcd"，两者都能在 Bloom 中匹配。

接下来，对 series 内的每个 chunk，我们可以把 chunk ID 附加到 n-gram 上再次查询 Bloom。

下图示意完整的「构建 Bloom」与「用 Bloom 跳过 series / chunk」的流程：

```
  写入侧（Bloom compactor）          查询侧（Bloom gateway）
  ┌──────────────────────┐          ┌──────────────────────────┐
  │ object store chunks  │          │ index gateway            │
  │   log line "abcdef"  │          │  filter: |= "abcd"       │
  └──────────┬───────────┘          └────────────┬─────────────┘
             ▼                                    ▼
  ┌──────────────────────┐          ┌──────────────────────────┐
  │ 计算 n-gram          │          │ 拆成 n-gram              │
  │  abc bcd cde def     │          │  "abc"、"bcd"            │
  └──────────┬───────────┘          └────────────┬─────────────┘
             ▼                                    ▼
  ┌──────────────────────────────┐   ┌──────────────────────────┐
  │ Bloom（每 series 一个）      │   │ 逐 series / chunk 查 Bloom│
  │  hash(gram)                  │◀──│  命中 → 保留             │
  │  hash(gram + chunkID)        │   │  未命中 → 跳过           │
  └──────────┬───────────────────┘   └────────────┬─────────────┘
             ▼                                    ▼
  ┌──────────────────────────────┐   ┌──────────────────────────┐
  │ 聚合为 Bloom block           │   │ 仅对保留的 chunk 真正读盘│
  │ + 元数据（引用 TSDB 索引）   │   │ 剔除 70% ~ 90% 的 chunk  │
  └──────────────────────────────┘   └──────────────────────────┘
```

n-gram 的大小是可配置的。n-gram 越长，需要追加到 Bloom filter 的 token 越少。但过滤表达式也必须足够长才能与 Bloom filter 比对。对上例而言，当 n-gram 长度为 3 时，我们需要至少 3 个字符的过滤表达式。

## 打造良好的用户体验

当然，我们的首要目标是让查询更快返回数据！这种做法对定位具体的「小针」效果更好，比如查找一个 UUID 或其他极少出现的字符串。

Bloom filter 对精确搜索特别有用——例如你想找出所有提到某个特定 customer ID 或某个唯一错误码的日志。我们发现这是开发者与支持工程师使用 Loki 时非常常见的模式。因为 Bloom filter 让 Loki 只处理可能包含这些词的日志，而这些词很可能只出现在极少数日志行中，对搜索耗时的影响非常显著。

而且所有迹象都表明 Bloom filter 确实有效。早期内部测试表明，使用 Bloom filter 后，Loki 在运行查询时可以跳过相当大比例的日志数据。我们的开发环境测试显示，我们现在可以过滤掉过去执行同一查询所需处理 chunk 的 70% 到 90%。

下面是我们在使用 Bloom filter 执行这类「大海捞针」搜索时看到的结果示例。这个查询包含多个过滤条件，代表了我们在客户于 [Grafana Cloud Logs](https://grafana.com/products/cloud/logs/?pg=blog&plcmt=body-txt)（由 Loki 驱动）上运行的典型用例。

### 关于用例的注意事项

在我们当前的实现中，并非每个查询都能从 Bloom filter 受益。下面梳理 Bloom filter 会被调用与不会被调用的条件：

一个查询要使用 Bloom，需满足以下条件：

- 查询中至少包含一个过滤表达式。`{env="prod"} |= "order=17863472" | logfmt` 会使用 Bloom filter，而 `{env="prod"} | logfmt` 不会。

但以下情况会阻止查询利用 Bloom：

- Bloom filter 不用于不等过滤：普通与正则的不等过滤都不用。`!= "debug"` 与 `!~ "(staging|dev)"` 都不会使用 Bloom filter。
- 出现在行格式化表达式之后的过滤表达式不会使用 Bloom filter。例如 `|= \`level="error"\` | logfmt | line_format "ERROR {{.err}}" |= \`traceID="3ksn8d4jj3"\`` 中，`|= \`level="error"\`` 会受益于 Bloom filter，而 `|= \`traceID="3ksn8d4jj3"\`` 不会。
- Bloom block 尚未下载到 Bloom gateway 上的查询。

我们还做到了一点，忠实于 Loki 另一条易用原则：**大规模下无 schema（schemaless at scale）**。因此查询体验看起来完全一样，只是数据返回更快。你仍然用同样的方式写入数据。当我们在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中发布这项能力时，客户端无需任何配置就能使用 Bloom。

## 展望

这是一个非常有前景的实验性功能，但这只是开始。我们已经让它跑起来了：现在是时候让它更简单、更快！想进一步了解查询加速、以及如何在你的 Loki 集群中启用它，请查阅 [Loki 3.0 文档](https://grafana.com/docs/loki/latest/?pg=oss-loki&plcmt=quick-links)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：Bloom filter 只会有假阳性、不会有假阴性，这一点是它能安全用于日志过滤的根本原因——「说没有就一定没有」意味着跳过 chunk 不会漏掉命中结果，最坏情况只是多读了一些本来不需要的 chunk。代价是 Bloom 需要在写入侧额外计算并存储，Loki 因此引入了 Bloom compactor 与 Bloom gateway 两个独立组件，成为 Loki 3.0 中少见的「新增有状态组件」的功能。

---

## 总结

**关键结论**

- 峰值查询吞吐从 Loki 1.0 时代的 10 GB/s 增长到 3.0 之前就已超过 1 TB/s
- 换句话说，50% 的被搜索数据返回了空结果！
- 更糟的是，65% 的被处理数据（182 PB）每 100 万条日志最多只返回一条日志行

**行文脉络**

- 我们在 Loki 中如何着手查询加速
- Bloom filter 各组件如何工作
- 打造良好的用户体验
- 展望

*（本段由正文结构与核心要点自动整理。）*
