# Loki 的 GA 之路：查询优化（二）

> 原文标题：Loki’s Path to GA: Query Optimization, Part Two
> 原文链接：https://grafana.com/blog/lokis-path-to-ga-query-optimization-part-two/
> 发布日期：2019-08-20

---

## 核心要点

- Loki 的 chunk 处理建立在 Iterator 模式上，把「遍历」「去重」「过滤」拆成可自由串联的组件，`NonOverlappingIterator` 做顺序遍历、`HeapIterator` 用堆结构对 distributor 副本造成的重复行去重。
- 关键差异：Cortex 的 chunk 小，可以一次全取；Loki 的 chunk 大，一次全取会吃光当前节点内存。
- Loki 的 index 不存 label 名和值，只存 label set 的哈希（series ID），因此**无法用标签预过滤 chunk**，只能先把可能用不到的 chunk 取回来。
- 解法是两步：Cortex 改为返回「chunk 引用」而非完整 chunk，Loki 据此实现 lazy iterator，每个 series ID 只先取一个 chunk 用来判断是否匹配 selector。
- 但对 `{cluster="eu-west1"}`、`{level="error"}` 这类高基数查询，六小时以上仍会触及约 1.2 万条 stream，querier 还是会 OOM——所以又加了 chunk batch iterator，按 `min_time`/`max_time` 排序后每批 50 个。
- 最后移除了 iterator 里的全部递归：Go 不会优化尾递归，递归会迫使运行时复制栈来扩容 goroutine 栈。

## 导读

第二篇接着第一篇的内存话题往下走，问题落到 iterator 这一层：为什么 Loki 查一个六小时的 `{level="error"}` 会把 querier 打爆，以及怎么在不改变「index 只存 series ID」这个前提的情况下把内存封顶。作者的结论是两级过滤——先用 chunk 引用按时间边界剪枝，再按 50 个一批拉取，让同时驻留内存的 chunk 数量可控。读完你会理解 lazy iterator 与 batch iterator 各自解决了什么问题，以及为什么「删掉递归」在这套代码里是性能问题而不只是风格问题。

---

Loki 于去年 12 月在 KubeCon 北美站发布，它是一个[受 Prometheus 启发的服务](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/)，针对存储、搜索与聚合做优化，同时让日志能在 Grafana 里被原生地轻松探索。Loki 被设计成[既可作为微服务、也可作为单体运行](https://grafana.com/blog/2019/04/15/how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths/)，并且[把日志与指标关联起来](https://grafana.com/blog/2019/05/06/how-loki-correlates-metrics-and-logs--and-saves-you-money/)为用户省钱。

不到一年，Loki 在 GitHub 上已有近 6,500 颗星，如今正[快速逼近 GA](https://grafana.com/blog/2019/05/23/grafana-labs-at-kubecon-lokis-march-toward-ga/)。在 Grafana Labs，我们一直在为实现这一目标而开发关键特性。接下来几周，我们会陆续介绍其中一些。在[本系列关于查询优化的第一篇](https://grafana.com/blog/2019/08/15/lokis-path-to-ga-query-optimization-part-one/)里，我们聚焦于 benchmark、对象池与内存泄漏的排查。本篇讲 iterator。

## Iterator

Loki 的 chunk 处理是用 [Iterator 模式](https://en.wikipedia.org/wiki/Iterator_pattern)搭起来的。这个模式非常适合把不同算法解耦、再把它们串联起来。（这是[我们的接口](https://github.com/grafana/loki/blob/master/pkg/iter/iterator.go#L15)。）

值得一提的 iterator 包括 [NonOverlappingIterator](https://github.com/grafana/loki/blob/master/pkg/iter/iterator.go#L351)——它顺序遍历收到的所有 iterator（例如各个 chunk），以及 [HeapIterator](https://github.com/grafana/loki/blob/master/pkg/iter/iterator.go#L111)——它用[堆数据结构](https://en.wikipedia.org/wiki/Heap_(data_structure))对 distributor 复制造成的重复日志行做去重。

### 拉取 chunk

我们遇到的第一个问题是拉取 chunk。在 Cortex 里 chunk 很小，所以可以一次性全部取回。但在 Loki 里 chunk 很大，一次性全部取回很容易耗尽当前节点的全部内存。

需要强调的是，Loki 的 index 并不存储 label 的名字和值，只存一个 series ID——也就是标签集合的唯一哈希。这意味着我们不得不拉取一些可能根本用不上的 chunk，因为无法用标签做预过滤。

我的 Grafana Labs 同事 [Goutham Veeramachaneni](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/) [改造了 Cortex，使其返回 chunk 引用](https://github.com/cortexproject/cortex/pull/1345)——index 被解析好、随时可以从云存储拉取——而不是返回完整的 chunk。借助新的 chunk 引用，我们实现了一个 [lazy iterator](https://github.com/grafana/loki/pull/435)：它先取出所有 index，然后对每个 series ID 只取一个 chunk，这样我们就能过滤掉所有不匹配查询 selector 的 series（以及对应的 chunk）。最后，我们把剩余的所有引用转成 lazy iterator，这些 iterator 会随着处理进度逐个加载 chunk。

下图是这条链路的两级过滤结构：

![index 只存 series ID，所以第一层过滤只能靠 chunk 引用里的时间边界做剪枝，第二层才是按批真正解压并逐行过滤。](/images/posts/grafana/245-lokis-path-to-ga-query-optimization-part-two/01-flow.svg)

这次改动显著改善了内存占用，但高基数查询——例如 `{cluster=”eu-west1”}` 或 `{level=”error”}` 覆盖六小时以上的时间范围——仍然会让 querier 内存耗尽。因为这类查询很容易触及约 1.2 万条 stream（series），所以我们还是得拉 1.2 万个 chunk。如果像我们这样每天多次部署，情况会更糟：频繁部署会推高 [instance 标签](https://prometheus.io/docs/concepts/jobs_instances/)的基数。最终，即便回答查询请求的行数（默认 1000 行）可能只需要几个 chunk，我们仍会加载几 GB 的 chunk。

> 💡 **译注**：这里是 Loki 与 Prometheus 系最大的结构性差异所在。Prometheus 的索引里存着完整的 label 名和值，查询时可以直接在索引层把不匹配的 series 排除掉；Loki 为了压低索引体积，索引里只有 `series ID = hash(label set)`，所以要判断「这条 series 是否匹配 `{level="error"}`」必须拿到数据本身。这也解释了为什么后面第三篇要把 label 查询从「读 chunk」改成「读 index」——那是同一个取舍的另一面。

### Chunk batch iterator

为了解决这个问题，我们实现了 [chunk batch iterator](https://github.com/grafana/loki/pull/782)：它利用 chunk 引用（其中包含 chunk 的时间边界，即 chunk 内样本的 `min_time` 与 `max_time`）对 chunk 排序，然后每 50 个一批地处理。处理逻辑与 lazy iterator 相同——在这一批内，对每个唯一 stream 先取一个 chunk，用来过滤掉不匹配的 chunk。

最终，这个方案保证我们对「同时处理与拉取的 chunk 数量」设了上限，从而把单次查询的内存占用压得很低。

把这两种取法放在一起对比，差异很明显：

![同一套「把 chunk 读进来」的逻辑，在 chunk 体积放大两个数量级后必须改成按批拉取，否则内存由 chunk 总数而不是结果行数决定。](/images/posts/grafana/245-lokis-path-to-ga-query-optimization-part-two/02-compare.svg)

### 移除递归

最后，我们移除了 iterator 里用到的所有递归。

递归很慢，而且会增大 Go 的 goroutine 栈。因此它可能迫使 Go 运行时去增大当前 goroutine 的栈（否则就是著名的栈溢出），而这个过程是通过复制来完成的。复制期间你的 goroutine 会被搁置。Uber 的[这篇博文](https://eng.uber.com/optimizing-m3/)很好地解释了 goroutine 栈增长的这个问题。

同样值得注意的是，虽然某些编译器能够通过去掉栈复制、复用前一个栈帧来优化[尾递归](https://en.wikipedia.org/wiki/Tail_call)，但 Go 并不会这么做。

有时递归是唯一显而易见的算法，要找到替代方案并不总是容易。我推荐读一读 [ThoughtWorks 的这篇文章](https://www.refactoring.com/catalog/replaceRecursionWithIteration.html)，它讲了为什么要移除递归以及如何移除。

我曾听说有家公司，如果候选人用递归解决测试题就不予录用。我不太认同这种做法，但它多少能让你感受到递归有多糟糕——尽管递归写起来往往更清晰。

*顺带一提：如果你在面试中使用递归，请让面试官知道，大概率存在更好、更快的解法。你可以借此为自己加分，并解释为什么递归是有害的。*

在第三篇里，我们会谈摄取数据的保留与 label 查询。

## 更多关于 Loki

在其他博文里，我们介绍了 Loki 的几个关键特性，包括[loki-canary 对日志缺失的早期发现](https://grafana.com/blog/2019/07/18/lokis-path-to-ga-loki-canary-early-detection-for-missing-logs/)、[Docker 日志驱动插件与对 systemd 的支持](https://grafana.com/blog/2019/07/15/lokis-path-to-ga-docker-logging-driver-plugin-support-for-systemd/)，以及用 [pipeline stage](https://grafana.com/blog/2019/07/25/lokis-path-to-ga-adding-structure-to-unstructured-logs/) 给非结构化日志加上结构。欢迎回来查看更多[关于 Loki 的内容](https://grafana.com/categories/loki/)。

## 总结

- Iterator 模式本身不省内存，它只是让「先剪枝、再加载、再过滤」这些步骤能被自由组合；内存上限取决于最前面那一步取了多少数据。
- 因为 index 里只有 series ID，Loki 无法在拉取前按标签排除 chunk，这是所有后续优化的约束条件，不是可绕过的实现细节。
- lazy iterator 解决的是「每个 series 先只取一个 chunk 做判断」，batch iterator 解决的是「同时在内存里的 chunk 数量封顶」，两者叠加才把高基数查询压住。
- 判断「一批 50 个」这类参数是否合理，要看单 chunk 解压后的实际体积与 querier 的内存上限，而不是看批次数。
- 删除递归在 Go 里是实打实的性能项：尾递归不被优化，栈扩容靠复制，迭代器这种深调用链上代价会被放大。
- 高基数标签（尤其是频繁部署推高的 `instance`）会同时伤害查询与索引，治理它比调大 querier 内存更根本。
