# Prometheus 的 summary 指标是如何工作的

> 原文标题：How summary metrics work in Prometheus
> 原文链接：https://grafana.com/blog/how-summary-metrics-work-in-prometheus/
> 发布日期：2022-03-02

---

## 核心要点

- summary 的分位数是在**客户端库**里算的，抓取时只暴露几个已经算好的数字，Prometheus 服务端不做聚合。
- 底层算法是 2005 年的 CKMS：不保存全部观测值，而是维护一张压缩后的样本表，用 `g`（与前一个样本最小 rank 的差）和 `delta`（rank 的不确定区间）增量编码。
- 允许误差是**相对 rank** 的：`quantile(0.95, 0.01)` 意味着结果落在 0.94–0.96 分位之间，而不是「值误差 1%」。
- 压缩率极高：插入 1,000 到 100,000,000 个随机值，压缩后样本数**绝大多数情况下稳定在 100 以下**，不随输入规模增长。
- 两个硬伤：summary **无法跨实例聚合**；误差是 rank 相对误差，在长尾分布上可能把 120ms 和 2343ms 混为一谈。
- 解法是改用 histogram + `histogram_quantile()`，代价是必须**事先**定义 bucket 边界。

## 导读

大多数人用 summary 只是照着文档抄一行 `.quantile(0.95, 0.01)`，并不清楚这个 0.01 到底约束了什么。这篇文章把 CKMS 算法拆成「精确分位数为什么不可行 → 压缩样本表怎么表示 → 误差上界怎么定 → 插入与合并怎么做」四步，用最少的数学把实现讲穿。读完你会明白两件事：为什么 summary 不能跨实例相加，以及为什么 0.95 分位上的 ±1% 误差在长尾延迟上可能是几十倍的偏差。

---

**summary** 是 [Prometheus](https://prometheus.io) 里的一种指标类型，用来监控延迟（或请求大小之类的其他分布）。举例来说，监控一个 REST 端点时，你可以用一个 summary，把它配置成提供延迟的第 95 百分位。如果这个分位值是 120ms，意思是 95% 的调用快于 120ms，5% 慢于 120ms。

summary 指标由 Prometheus 的客户端库实现，比如 [client\_golang](https://github.com/prometheus/client_golang) 或 [client\_java](https://github.com/prometheus/client_java)。你在自己的 REST 应用里调用这个库，库会替你算出分位数。

{{< figure src="/images/posts/grafana/867-how-summary-metrics-work-in-prometheus/01-flow.svg"
    caption="summary 的全链路：应用调用 observe() 后，分位数在进程内由客户端库算好，Prometheus 每次抓取只搬走几个已经算完的数字。" >}}

理解这些库底层用的算法并不容易。你会看到代码注释引用一篇研究论文，叫[《Effective computation of biased quantiles over data streams》](http://dimacs.rutgers.edu/~graham/pubs/html/CormodeKornMuthukrishnanSrivastava05.html)，作者是 Graham *Cormode*、Flip *Korn*、S. *Muthukrishnan* 和 Divesh *Srivastava*。按四位作者姓氏首字母，它通常被简称为 *CKMS*。如果你跟我一样，会觉得那篇论文很难读。

这篇博客是想用通俗的语言把 CKMS 算法概括一遍。

## 我**真的**需要懂这些吗？

不需要。你完全可以在不了解内部实现的情况下使用 summary 指标。测量延迟时还有别的东西值得了解，比如[什么时候用 summary、什么时候用 histogram](https://prometheus.io/docs/practices/histograms/)，但计算分位数用的算法不在此列。

不过，往引擎盖底下看一眼还是挺有意思的；而且理解 CKMS 算法怎么工作，能帮你在监控[延迟](/blog/2019/11/27/kubecon-recap-how-to-include-latency-in-slo-based-alerting/?pg=how-summary-metrics-work-in-prometheus&plcmt=in-text)或其他分布时避开几个常见的坑。

## 术语

*percentile*（百分位）和 *quantile*（分位数）这两个词基本上是一回事：

- *percentile* 用 0 到 100 之间的百分比表示。比如「某个延迟分布的第 95 百分位是 120ms」，意思是该分布中 95% 的观测值快于 120ms，5% 慢于 120ms。
- *φ-quantile (0 ≤ φ ≤ 1)* 用 0 到 1 之间的值表示。比如某个延迟分布的 0.95 φ-quantile，就等同于该延迟分布的第 95 百分位。

本文沿用 CKMS 论文里的叫法，把 *φ-quantile* 简称为 *quantile*。

## 精确分位数

计算精确分位数本身很简单，但非常吃内存，因为你需要把所有延迟观测值都存在一个有序列表里。先引入几个变量：

- *n*：观测值总数（也就是有序列表的长度）。
- *rank*：某个观测值在有序列表中的位置。

> 💡 **译注**：为什么这里揪着 *rank* 不放？因为分位数本质上就是「第几个」的问题，而不是「多大的值」的问题。CKMS 的全部取舍都发生在 rank 这个维度上——它敢放宽的是 rank 的精度，因此 0.95 分位的真实含义变成「第 95% 个位置 ± 1% 的位置」，落到具体毫秒值上偏差多大，完全取决于分布的形状。长尾分布的尾部很平，rank 上差一点点，值上就能差十几倍，这就是后文「坑」一节的技术根因。

给定一个完整排序的观测值列表，找分位数很容易。比如你要找 0.95 分位，只需要取 *rank = 0.95\*n* 的那个元素（也就是位置为 *0.95\*n* 向上取整的那个元素）。

## 压缩列表的数据模型

在真实应用里，保存完整的延迟观测列表显然太占内存。因此 CKMS 算法定义了一个 *compress* 函数，从列表里丢弃观测值，只保留少量样本。

代价是我们不再能知道样本的精确 rank：把一个新的观测值插入样本列表时，无法确定它在完整列表里究竟会落在哪个位置。

不过，我们可以追踪每个样本**可能 rank 的最小值和最大值**：

注意这些可能 rank 的区间是相互重叠的。但是，每个样本的最小可能 rank 总是至少比它前一个样本的最小可能 rank 大 1。

实践上，为每个样本存绝对的最小/最大可能 rank 并不方便，因为插入一个新样本时，它右侧所有样本的 rank 都要加 1。

因此 CKMS 算法存的是增量而不是绝对值：

- *g*：本样本的最小 rank 与前一个样本的最小 rank 之差。
- *delta*：区间大小，即最大可能 rank 减去最小可能 rank。

用这种编码方式，上面那张样本表的节点就长这样：

{{< figure src="/images/posts/grafana/867-how-summary-metrics-work-in-prometheus/03-data-model.svg"
    caption="压缩样本表的数据模型：每个节点只存 value、g、delta，插入新值时只改相邻节点的 g，不必把右侧所有 rank 全部加 1。" >}}

用这种表示，我们插入新样本时不需要更新列表里已有的节点。

要算某个样本的最小可能 rank，把它的 *g* 值加上列表中所有前驱的 *g* 值之和即可。最大可能 rank 就是最小值加上 *delta*。

## 限制误差：给 delta 一个上界

Prometheus 客户端库的 summary API 允许用户定义允许的误差范围。比如在 [client\_java](https://github.com/prometheus/client_java) 里，API 长这样：

```
Summary.build("name", "help message")
    .quantile(0.95, 0.01)
    .register();
```

这个例子里，0.01 的允许误差意味着：我们的目标是 0.95 分位，但结果落在 0.94 分位到 0.96 分位之间我们都能接受。

为了保证结果落在这个范围内，我们需要给 *delta* 设一个上界，也就是限制每个样本可能 rank 值区间的宽度。

一个朴素的上界可以这样推：如果我们想待在 0.94 和 0.96 分位之间，那么最小允许 rank 是观测总数的 0.94 倍，最大允许 rank 是观测总数的 0.96 倍。用 *max - min* 一减，就得到 *delta* 的一个上界。

但 CKMS 算法比这更聪明：我们只需要在 0.95 分位附近保持这么严格的界。我们不关心其他分位，所以可以在别的分位处放宽约束。

CKMS 算法定义了一个误差函数：在目标分位上保持严格上界，但越往左或往右，误差范围放得越宽。

{{< figure src="/images/posts/grafana/867-how-summary-metrics-work-in-prometheus/02-error-function.svg"
    caption="误差函数：目标分位点 0.95 处只允许 ±0.01 的 rank 误差，越靠近两端允许误差越大——尾部宽松正是压缩率的来源。" >}}

上图展示了目标分位为 0.95、允许误差为 0.01 时的误差函数。也就是说，实际结果会落在 0.94 分位到 0.96 分位之间。

再看一个例子：目标分位为 0.5（中位数）、允许误差为 0.02。这意味着实际结果会落在 0.48 分位到 0.52 分位之间。

有意思的是，你可以把这些函数组合起来，同时追踪多个分位。

```
Summary.build("name", "help message")
    .quantile(0.95, 0.01)
    .quantile(0.5, 0.02)
    .register();
```

组合后的误差函数同时保证：0.5 分位的允许误差为 0.02，0.95 分位的允许误差为 0.01。

## 算法

算法本身很直白：它定义了 *insert* 和 *compress* 两个函数，并保证这两个函数都不会让 *delta* 超过误差函数允许的范围。

### 插入

样本列表按观测值排序。插入一个新值时，先找到它在有序列表中的位置，然后添加一个新条目，其取值如下：

- *g=1*：最小 rank 至少比前驱的最小 rank 大 1。
- *delta = 前驱允许的最大误差 - 1*：新条目 rank 的不确定性，至少比新元素插入前前驱允许的最大不确定性小 1。

当我们在列表开头、列表末尾或空列表插入样本时，设 *g=1*、*delta=0*。

### 压缩

每隔一段时间会调用 *compress* 从列表中删除条目。举例来说，[client\_java](https://github.com/prometheus/client_java) 每 128 次插入就定期调用一次 *compress*。

compress 函数扫描列表，在不违反误差函数的前提下合并相邻节点。合并后的节点按如下方式初始化：

- *value*：取右节点的 *value*，丢弃左节点的值。
- *g*：取左右节点 *g* 之和。由于我们取了右节点的值，合并后节点的最小 rank 与其前驱之差，就是两个被合并节点的最小距离之和。
- *delta*：取右节点的 *delta*。

下面是合并前两个节点的例子：

## 实测

压缩率惊人。我插入了 1,000 到 100,000,000 个随机值，并分别按追踪一个、两个、三个分位重复了这套测试。每次运行结束时，压缩列表中的样本数在绝大多数情况下都远低于 100，而且不随输入规模增长而增加。

实测用的是 [client\_java](https://github.com/prometheus/client_java) 实现，评测代码在[这里](https://gist.github.com/fstab/f1f90633ffc3659f99372a1df06e58c1)。

## 坑

CKMS 这套做法有几个坑：

- **不能跨多个实例聚合。** 比如你有一个 summary 表示在服务器 A 上观测到的延迟，另一个 summary 表示在服务器 B 上观测到的延迟，那么没有任何办法把这两个各自算出的 summary 合并起来。
- **误差范围是相对 *rank* 的，不是相对观测值的。** 对长尾延迟分布来说，这可能造成巨大差异。比如 0.94 分位可能是 120ms，但 0.96 分位可能远在 2343ms。接受 0.94 到 0.96 分位之间的任意值，就等于接受 120ms 到 2343ms 之间的任意值。

这两个问题都可以通过改用 histogram 来解决：用 Prometheus 查询语言的 `histogram_quantile()` 函数从 histogram 算出分位数。但是，summary 可以在对你所要监控的分布毫无先验知识的情况下使用，而目前 Prometheus 的 histogram 要求事先定义 bucket 边界。

## 说明与实现细节

本文的目标是给你一个高层概览，讲清 Prometheus 客户端库里 summary 指标的实现内部是怎么工作的。为了让文章更好读，我略去了一些细节：

- 论文里用于 *delta* 的上界其实不是针对 *delta*，而是针对 *g+delta*。这让计算过度保守，但更紧的界有助于给出精度保证。
- 插入是批量实现的。比如 [client\_java](https://github.com/prometheus/client_java) 先在缓冲区里收集 128 个值，缓冲区满了（或 Prometheus 服务器来抓取）时才把值刷进压缩列表。
- 你不会想要应用整个运行期的延迟指标，你想看的是合理时间区间内的数据。比如 [client\_java](https://github.com/prometheus/client_java) 实现了一个可配置的滑动窗口，默认 10 分钟。

## 相关工作

CKMS 算法发表于 2005 年，相对较老（这不意味着它不好用）。更新的分位数研究包括：

- [Space- and Time-Efficient Deterministic Algorithms for Biased Quantiles over Data Streams](http://dimacs.rutgers.edu/~graham/pubs/html/CormodeKornMuthukrishnanSrivastava06.html)，CKMS 同作者的一篇新论文。
- [Computing Extremely Accurate Quantiles Using t-Digests](https://arxiv.org/abs/1902.04023)，自带 Java 参考实现，另有独立的 Go 和 Python 实现。它允许把分别算出的 summary 合并起来而精度不损失。

## 总结

- **summary 的分位数在客户端算，服务端只存快照。** 这意味着它天然是「每实例一份」的，Prometheus 无法把多个 pod 的 0.95 分位合并成一个全局 0.95 分位。
- **0.01 是 rank 相对误差，不是值相对误差。** 在长尾分布上，「0.94–0.96 分位」可能是 120ms 到 2343ms，这个坑在延迟监控里非常致命。
- **压缩靠的是「只对目标分位严格」。** 误差函数在目标点收紧、两端放宽，所以样本表能稳定在几十到一百个节点，与插入量无关。
- **要跨实例聚合、要可合并，就用 histogram。** 代价是 bucket 边界必须事先定好，而 summary 不需要先验知识——这是它唯一剩下的、但很实在的优势。
- **实现细节值得记一笔：** 批量插入（client_java 缓冲 128 个值）+ 默认 10 分钟滑动窗口，意味着 summary 反映的是「近期」分布，而不是进程生命周期内的全部观测。
