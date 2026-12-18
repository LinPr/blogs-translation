# 少即是多：Grafana Mimir 如何用更少的索引让查询更快、更省成本

> 原文标题：Less is more: How Grafana Mimir queries run faster and more cost efficiently with fewer indexes
> 原文链接：https://grafana.com/blog/less-is-more-how-grafana-mimir-queries-run-faster-and-more-cost-efficiently-with-fewer-indexes/
> 发布日期：2023-08-22

---


## 核心要点

- 然后我们会介绍如何利用 Prometheus TSDB 的结构来避免一部分倒排索引查找，并在部分集群中把 store-gateway 的内存用量降低了多达 64%
- 该指标基数相对较低，这个列表只包含 1200 个序列 ID
- 你可能已经猜到了，导致 OOM 的元凶就是在第 4 步把那 8000 万个序列 ID 装进内存
- 对单条查询做这件事大概还行，但当一条用户查询被拆分、分片成数百条部分查询时，那 640MB 的影响会被放大，很容易导致内存不足错误
- 开源的持续性能分析平台——每 15 秒抓取并存储一次 store-gateway 的内存 profile

## 导读

过去六个月里，我们一直在优化 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)（用于长期指标存储的开源 TSDB）的查询性能。首先，我们通过流式返回结果解决了 Mimir store-gateway 组件中的大部分内存不足（OOM）错误，这在[之前的博客](https://grafana.com/blog/2023/07/06/breaking-the-memory-barrier-how-grafana-mimirs-store-gateway-overcame-out-of-memory-errors/?pg=blog&plcmt=body-txt)中讨论过。我们也写过[我们如何从 store-gateway 中移除 mmap](https://grafana.com/blog/2023/07/17/improving-query-performance-in-grafana-mimir-why-we-dropped-mmap-from-the-store-gateway/?pg=less-is-more-how-grafana-mimir-queries-run-faster-and-more-cost-efficiently-with-fewer-indexes&plcmt=in-text)，结果健康检查超时基本消失了。（全文分 3 个小节展开。）

---

但即便做了这些改动，我们仍然看到 Mimir 中的内存使用出现尖峰。这推动我们开始了新一轮排查。借助持续性能分析和查询执行分析，我们发现这些问题的根源，最终推翻了我们关于「什么让一个 Prometheus 查询变贵」的基本假设。我们把大量内存消耗定位到了我们原以为查询中**资源开销最小**的阶段——找出查询所选择的那批序列。

本文中，我们将深入 Mimir store-gateway 如何为一条查询选择序列。然后我们会介绍如何利用 Prometheus TSDB 的结构来避免一部分倒排索引查找，并在部分集群中把 store-gateway 的内存用量降低了多达 64%。

## 追踪 OOM

找到 OOM 错误的原因可能相当棘手。与正确性 bug 不同，OOM 错误由多种因素共同造成：当前有多少用户正在查询、他们的查询触及多长时间范围、触及多少条序列、Mimir 集群中当前可用的冗余 store-gateway 副本数、对象存储提供方的延迟、store-gateway 所用内存缓存的状态，以及众多其他变量——有些在我们掌控之内，很多则不然。这使得 OOM 极难复现，除非投入大量时间精力去完美重现生产中出现的确切条件。

此外，在查看 store-gateway 的指标时，我们没能发现任何与每秒查询数、每秒查询块数、每秒返回序列数相关的、可能促成 OOM 的相关性。这意味着问题出在**单条查询**及其查询数据的方式上，而不是查询的数量或它们查询的数据量。

为了应对这种不确定性，我们用了两种技术：持续性能分析（continuous profiling）与活跃查询跟踪（active queries tracking）。我们分别看看各自发现了什么。

### 用持续性能分析定位 OOM

我们使用 [Grafana Pyroscope](https://github.com/grafana/pyroscope)——这个[开源的持续性能分析平台](https://grafana.com/blog/2023/03/15/pyroscope-grafana-phlare-join-for-oss-continuous-profiling/?pg=less-is-more-how-grafana-mimir-queries-run-faster-and-more-cost-efficiently-with-fewer-indexes&plcmt=in-text)——每 15 秒抓取并存储一次 store-gateway 的内存 profile。这帮助我们看到代码中哪些函数占用了最多的在用内存，因而对 OOM 贡献最大。

我们拿不到 OOM 发生那一刻的内存使用状态。但我们可以分析 OOM 之前的内存使用情况，以及其他只是内存使用出现尖峰、而没有真正 OOM 的 store-gateway 副本的内存使用情况。

我们的发现令人惊讶。高达 95% 的内存被序列 ID（也叫 "postings"）占据——它们是 64 位整数，用于在 TSDB block 中标识一条时间序列。（关于它们在 Prometheus 查询中扮演什么角色，详见[之前的博客](https://grafana.com/blog/2023/07/06/breaking-the-memory-barrier-how-grafana-mimirs-store-gateway-overcame-out-of-memory-errors/?pg=less-is-more-how-grafana-mimir-queries-run-faster-and-more-cost-efficiently-with-fewer-indexes&plcmt=in-text)。）

序列 ID 本应相比序列标签与样本 chunk 的大小可以忽略不计，但出于某种原因并非如此。下面的 profile 显示，在一个 store-gateway 副本中，函数 `fetchPostings` 占用了总 16GiB 堆内存中的 15.2GiB。同样重要的是要注意，抓取到的序列 ID 并不只是查询实际返回的那些序列的 ID，它们还包括查询执行中间步骤抓取的 ID，后面我们会更详细地看到。

### Mimir 的活跃查询跟踪器

Mimir 有一个特性，可以让我们看到某个进程崩溃时正在执行哪些查询。这个特性叫**活跃查询跟踪器（active queries tracker）**，对于准确看到 store-gateway OOM 时正在执行哪些查询特别有用。

Mimir 会把所有进来的查询写入一个文件，并在查询完成时从文件中删除。如果 Mimir 正常退出，文件里就不应有任何活跃查询。如果 Mimir 崩溃，那么文件里就包含崩溃时正在执行的所有查询。Mimir 启动时会检查文件中是否有未完成的查询，把它们打印到标准输出，我们可以在 Loki 里查询它们。

当我们查看崩溃时的活跃查询，其中很多都长这样：

```promql
sum(avg_over_time(successful_requests_total:rate5m{service="cortex", slo="writes request error", cluster=~".+"}[5m15s]))
```

上面这条是 Grafana Labs 工程师使用的一个 SLO 仪表盘里的查询。它计算五分钟内成功请求的平均速率。乍看之下，里面没有任何东西显得特别昂贵。事实上，整个查询只选出 38 条序列，并返回一条序列。

## 简单的 Prometheus 查询如何变成最贵的那种

现在看看 store-gateway 为了执行上面这条查询都得做什么。store-gateway 的职责是抓取所有匹配 `successful_requests_total:rate5m{service="cortex", slo="writes request error", cluster=~".+"}` 的序列，并把它们返回给 querier 以完成完整的 PromQL 求值。

下面是 store-gateway 做这件事的高层流程：

1. 找出所有匹配指标名 `successful_requests_total:rate5m` 的序列 ID。

   - 这是该指标所有序列的一个单一 ID 列表。
   - 该指标基数相对较低，这个列表只包含 1200 个序列 ID。
2. 找出所有匹配 `service="cortex"` 的序列 ID。

   - 这大约匹配 6483 条序列。
3. 找出所有匹配 `slo="writes request error"` 的序列 ID。

   - 这是更窄的一个集合，只匹配 798 条序列。
4. 找出所有匹配 `cluster=~".+"` 的序列 ID。这涉及找出 `cluster` 的所有可能取值，并把各取值对应的序列 ID 做并集。

   - 由于这些是 `cluster` 标签的全部可能取值，而几乎所有时间序列都有这个标签，这两个集合的并集实际上几乎和 TSDB block 中所有序列 ID 的列表一样大。在我们的场景里，那是**8000 万条序列**的量级。
5. 对上面四步的序列 ID 求交集，找出同时匹配查询中全部四个匹配器（matcher）的序列 ID。（指标名本身也是一个匹配器。）

   - 对于这条查询，最终交集选出 38 条时间序列。
6. 对交集中的每个序列 ID，抓取该时间序列的标签与 chunk。

   - 平均而言，每条序列在每 24 小时 block 中有 1KB 到 2KB 的 chunk，其标签通常低于 1KB。也就是说 38 条序列宽松算也只占不到 200KB 的标签与 chunk。
   - 这通常是工作量的主体，但为简洁起见此处省略。
7. 把标签与 chunk 返回给 querier。

重要的是要理解，匹配器**不是**像 SQL 数据库里的顺序扫描那样逐条过滤序列的。在 Mimir（以及 Prometheus）中，序列是通过倒排索引查找的：匹配器只被用来分别找出匹配每个匹配器的序列集合，然后这些集合再求交集。

你可能已经猜到了，导致 OOM 的元凶就是在第 4 步把那 8000 万个序列 ID 装进内存。每个占 8 字节，8000 万个 ID 就占 640MB 内存。相比之下，选出的那 38 条序列的标签与 chunk 只占不到 200KB。对单条查询做这件事大概还行，但当一条用户查询被拆分、分片成数百条部分查询时，那 640MB 的影响会被放大，很容易导致内存不足错误。

更让人恼火的是，对于上面这条查询，`cluster=~".+"` 匹配器实际上并没有过滤掉任何序列。换句话说，即使用户不带这个匹配器去跑那条查询，结果也是一样的。我们把这类匹配器称为"**宽匹配器（broad matchers）**"。特别是这个 `cluster` 匹配器，它带来 640MB 的成本，却完全没改变查询结果。

除此之外，查询有时会带上多个宽匹配器（例如 `namespace=~".+"` 与 `pod=~".+"`）。它们通常是从 Grafana 仪表盘的[模板变量](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=less-is-more-how-grafana-mimir-queries-run-faster-and-more-cost-efficiently-with-fewer-indexes&plcmt=in-text#templates)里溜进来的——那些变量被设成了包含所有取值。有时这些宽匹配器一条序列都过滤不掉，有时能过滤掉几条。

那么，当查询里出现宽匹配器时，我们该如何优化 Mimir？

### 优化带宽匹配器的查询

如果我们事先知道某个匹配器会是宽匹配器，就可以避免加载它所匹配的那份序列 ID 列表。这样我们就能把该宽匹配器从倒排索引查找中排除，只把它应用到通过其余匹配器得到的序列集合上。在这种情况下，我们会多抓一些序列，其中一些可能并不匹配 `cluster=~".+"`，把该匹配器应用上去筛掉它们，然后返回结果。然而，我们无法精确预知每条用户查询中每个匹配器的选择性，因为我们无法预测用户会发来什么匹配器。

虽然无法预测匹配器的选择性，但我们可以对它会选出多少条序列做一个有依据的估计。换句话说，如果匹配器 A 选出少量序列、匹配器 B 选出大量序列，我们就可以只查倒排索引找出 A 匹配的序列并抓取它们，然后逐条对抓取到的序列应用匹配器 B。

这正是我们所做的。

利用 [Prometheus TSDB 中倒排索引的布局](https://ganeshvernekar.com/blog/prometheus-tsdb-persistent-block-and-its-index/)，我们可以在加载之前推断出每个序列 ID 列表的字节大小。由于列表包含定长条目，这立刻就能给出一个列表包含多少条序列。

如果我们把所有匹配器看作它们各自选出的序列集合，就能为整个查询选出的序列数给出一个上界。在上面的例子里，我们知道查询 `successful_requests_total:rate5m{service="cortex", slo="writes request error", cluster=~".+"}` 选出的序列不会超过 798 条，因为最窄的匹配器 `slo="writes request error"` 只选出这么多。

用每条序列所占字节数的估计值，我们算出这个查询不应选出超过 10MB 的数据。换个角度看：如果我们只用 `slo` 匹配器、抓取它选出的全部 798 条序列，那么我们抓取的数据不会超过 10MB。然后我们可以在这些 798 条序列上应用其余匹配器，把它们收窄到用户原本想要的 38 条。

在实践中，这项优化首先分析每个匹配器的基数并估算其内存占用。然后，它把所有「会导致更高内存占用」的匹配器从倒排索引查找中排除——与「多抓一些序列、之后再被排除的匹配器筛掉」的内存足迹相比。最后，它为通过倒排索引找到的序列抓取标签，并过滤掉不匹配那些被事先排除的匹配器的序列。

> 💡 **译注**：这篇的核心洞察，是把「匹配器」重新理解成一个**成本与收益不对称**的对象。传统倒排索引的思路是「每个条件都用索引精确执行」，但索引查找本身要付内存代价，而这个代价与它筛掉了多少序列无关：
>
> ```
>   考察一个匹配器 matcher 的两个属性
>
>   ┌─────────────────────┬──────────────────────┐
>   │ ① 选择性（selectivity）│ ② 索引查找的内存成本 │
>   │    "能筛掉多少"        │    "要装多少 ID 进内存"│
>   └─────────────────────┬──────────────────────┴───┐
>                         │                          │
>        窄匹配器 ◀────────┴────────▶ 宽匹配器
>        service="cortex"            cluster=~".+"
>        798 条 → 很值                8000 万条 → 纯亏
>
>   决策规则：
>   若 ② > "多抓的序列的标签+chunk 大小"  →  不用索引，改成事后过滤
>   否则                                 →  正常走倒排索引
> ```
>
> 文中那条查询的荒谬之处正在于此：`cluster=~".+"` 这个匹配器**既几乎不筛掉任何序列（收益≈0），又要装 8000 万个 ID（成本 640MB）**。它的性价比是负的。而反直觉的地方在于——把索引查找「优化掉」之后，查询反而更快了，因为变成了「用窄匹配器抓 798 条序列的标签，再在内存里逐条比对 `cluster` 字段」。
>
> 这就是「少即是多」这个标题的含义：**少做一次索引查找**，换来更少的内存与更快的查询。
>
> 另外两个工程细节值得记住：
>
> | 手段 | 解决的问题 | 为什么有效 |
> |------|-----------|-----------|
> | 依赖倒排索引的**定长条目布局**估算列表大小 | 无法预知匹配器选择性 | 不读内容也能算出「这个列表有多少条」——零成本预判 |
> | 用**最窄匹配器的基数**作为上界 | 无法预知整个查询会选出多少 | 交集不可能比最小的那个集合更大（集合论保证，不用猜） |
> | 排除宽匹配器后**事后过滤** | 索引查找成本与筛除收益不匹配 | 代价从「8000 万 ID」变成「798 条序列的标签」 |
>
> 这套思路的普适性很强：任何「先用索引定位、再精确过滤」的系统里，都该问一句「这个索引查找筛掉了多少东西？它的成本与筛掉的东西成比例吗？」。宽匹配器（正则 `.+`、空值、未指定的模板变量）就是这类系统里最常见的「付费却什么也没买到」的地方。

### 结果

我们实现了这一方案，起初在离线环境测试，重放某个内部 Mimir 集群一天内跑过的所有查询。下面是优化前后每分钟抓取数据量的对比。最初的测试结果非常有希望。我们看到 store-gateway 处理的数据总量最多降低了 69.6%，尖峰也显著下降。

在 dev 与 staging Mimir 集群上做了更多测试后，我们把它推到了生产。我们观察到生产环境中 store-gateway 内存使用尖峰与 OOM 错误大幅减少。下面是其中一个生产集群的例子：我们只在 store-gateway-zone-a 上部署了这项优化，zone b 与 zone c 的 store-gateway（未启用优化）Go 堆用量飙到 32GiB，而 zone a 只略高于 2GiB。

在 Grafana Labs，我们把所有 Mimir 集群跑在 Kubernetes 上。为了管理 store-gateway 的计算资源，我们使用 resource limits 与 requests。内存 request 是每个 store-gateway 容器预留的内存量。由于每个 store-gateway 申请的內存是专供自己使用的，内存 request 是 store-gateway 所需计算内存实际成本的一个很好的代理指标。

减少由序列 ID 列表引起的内存尖峰，不仅改善了 Mimir store-gateway 的查询性能与稳定性，还让我们能在部分集群中把 store-gateway 的内存 request 降低多达 64%，从而降低了 Mimir 的总拥有成本（TCO）。在所有 Mimir 集群上铺开这项改动并测量效果之后，**我们发现能够把 store-gateway 的内存 request 降低 30%**。换句话说，store-gateway 现在平均只需少 30% 的内存，就能承担同样的负载。

## Grafana Mimir 中的更多优化

在我们关于 Grafana Mimir 优化的博客系列中，我们展示了如何通过在 store-gateway（负责查询长期存储的组件）上的工作来改善 Grafana Mimir 的查询体验。

第一篇博客中，我们介绍了[结果流式返回](https://grafana.com/blog/2023/07/06/breaking-the-memory-barrier-how-grafana-mimirs-store-gateway-overcame-out-of-memory-errors/?pg=blog&plcmt=body-txt)，它显著缓解了 store-gateway 中查询的内存复杂度。这项工作之后，store-gateway 能服务大得多的查询，其内存占用也不再是响应大小的函数。

接下来，我们处理了 [store-gateway 如何从磁盘读取文件](https://grafana.com/blog/2023/07/17/improving-query-performance-in-grafana-mimir-why-we-dropped-mmap-from-the-store-gateway/?pg=less-is-more-how-grafana-mimir-queries-run-faster-and-more-cost-efficiently-with-fewer-indexes&plcmt=in-text)。我们消除了 golang 中 mmap 的不可预测行为，最终让 store-gateway 的性能更一致，并减少了并发用户查询之间的相互干扰。

最后，正如本文所描述的，我们优化了一类特定的查询——它们最终被证明比我们预想的更耗资源。我们利用 Prometheus TSDB block 索引的特定布局，优化了 store-gateway 使用倒排索引的方式，消除了不必要的查找。

随着我们继续打磨 Grafana Mimir 的查询体验，我们已经识别出一些工作，要让 querier 组件中的 PromQL 求值以流式方式完成。这与 store-gateway 中的流式化工作类似，但还会改善对最近摄入样本的查询方式，并把查询的内存足迹与其结果大小解耦。敬请期待未来 Mimir 版本中的更多改进！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)** 是上手指标、日志、追踪与仪表盘最简便的方式。我们有一个慷慨的永久免费层级，以及适配各种用例的付费方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 然后我们会介绍如何利用 Prometheus TSDB 的结构来避免一部分倒排索引查找，并在部分集群中把 store-gateway 的内存用量降低了多达 64%
- 该指标基数相对较低，这个列表只包含 1200 个序列 ID
- 你可能已经猜到了，导致 OOM 的元凶就是在第 4 步把那 8000 万个序列 ID 装进内存

**行文脉络**

- 追踪 OOM
- 简单的 Prometheus 查询如何变成最贵的那种
- Grafana Mimir 中的更多优化

*（本段由正文结构与核心要点自动整理。）*
