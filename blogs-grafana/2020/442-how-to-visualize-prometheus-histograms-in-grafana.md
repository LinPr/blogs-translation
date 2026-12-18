# 在 Grafana 里可视化 Prometheus histogram

> 原文标题：How to visualize Prometheus histograms in Grafana
> 原文链接：https://grafana.com/blog/how-to-visualize-prometheus-histograms-in-grafana/
> 发布日期：2020-06-24

---

## 核心要点

- Prometheus histogram 由三段构成：`_count` 总样本数、`_sum` 样本值总和、`_bucket{le=...}` 一组累积计数；桶是**累积**的，一个样本会落进所有装得下它的桶。
- 「有多少文件 ≤ 1MB」这类问题不需要任何函数，直接查 `uploaded_image_bytes_bucket{le="1048576"}` 即可，值已经在 TSDB 里。
- 占比用 `桶值 / ignoring(le) _count`；「大于 1MB」用 `_count - ignoring(le) 桶值`；任意区间的数量用「大边界桶 − 小边界桶」。
- 四分位数只能用 `histogram_quantile(0.75, uploaded_image_bytes_bucket)` 近似；估算值超出最大桶（不含 `+Inf`）时，Prometheus 直接返回最大桶的 `le`。
- bar gauge 默认按 *Mean* 计算且按字母序排桶，必须把 Value 改成 *Last*，并把 format 从 `Time series` 改成 `Heatmap`，桶才按数值排序、只显示每桶独立的计数。
- 要看分布随时间的变化，Heatmap 面板还要把 Axes 的 Data Format 改成 `Time series buckets`、查询改成 `sum(increase(...[$__interval])) by (le)`，并把 Max data points 压到 25。

## 导读

Prometheus histogram 是最好用也最容易被误读的指标类型之一：它把「分布」压成一组累积计数器，代价是你得自己会做减法，而且分位数只能近似。这篇教程用一个虚构图床服务的上传体积分布，把常见问题拆成一组具体查询：小于某阈值有多少、占比多少、某个区间有多少、四分位数是多少，然后演示怎么在 Grafana 7.0 里把同一份数据画成柱状分布图和热力图。读完你会清楚每个查询为什么成立、`histogram_quantile` 的精度边界在哪，以及 bar gauge 默认配置为什么会给出错误结果。

---

你手上有一个 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-to-visualize-prometheus-histograms-in-grafana&plcmt=in-text) histogram，也问过自己该怎么在 Grafana 里把它可视化吗？你并不孤单。下面就来讲怎么做。

本文假定你已经对 [Prometheus](https://prometheus.io/docs/visualization/grafana/) 和 [Grafana](https://grafana.com/grafana/?pg=how-to-visualize-prometheus-histograms-in-grafana&plcmt=in-text) 有基本了解，并且会站在 [Grafana 7.0](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/?pg=how-to-visualize-prometheus-histograms-in-grafana&plcmt=in-text) 的视角来看 Prometheus histogram。

如果你想从技术层面理解 Prometheus histogram，应该读 [Björn “Beorn” Rabenstein](https://grafana.com/author/beorn/?pg=how-to-visualize-prometheus-histograms-in-grafana&plcmt=in-text) 那篇 [histogram 如何改变了 Prometheus 时间序列监控](https://grafana.com/blog/2020/04/14/how-histograms-changed-the-game-for-monitoring-time-series-with-prometheus/?pg=how-to-visualize-prometheus-histograms-in-grafana&plcmt=in-text) 的文章，以及配套的演讲。

## 认识我们的数据

我们的数据来自一个虚构图床服务的 histogram。基于这份 histogram，我会提出一系列问题，并给出创建对应面板来回答该问题的步骤。

一个 Prometheus histogram 由三个元素组成：`_count` 统计样本数量；`_sum` 把所有样本的值加总；最后一组多个桶 `_bucket`，带一个 `le` 标签，里面统计的是**所有**值小于或等于 `le` 标签中数值的样本数。

我上面特意强调了「所有」，因为 Prometheus 会把一个样本放进它符合条件的所有桶里，而不只是第一个符合条件的桶。换句话说，桶是累积的。（后面我还会回到这个概念。）

我们的图床站点收到的图片从几字节到几兆字节不等，我们把桶设成 64 字节到 16MB 之间的指数刻度（每个桶是前一个桶的四倍大小）。

```
uploaded_image_bytes_bucket{le="64"}
uploaded_image_bytes_bucket{le="256"}
uploaded_image_bytes_bucket{le="1024"}
uploaded_image_bytes_bucket{le="4096"}
uploaded_image_bytes_bucket{le="16384"}
uploaded_image_bytes_bucket{le="65536"}
uploaded_image_bytes_bucket{le="262144"}
uploaded_image_bytes_bucket{le="1048576"}
uploaded_image_bytes_bucket{le="4194304"}
uploaded_image_bytes_bucket{le="16777216"}
uploaded_image_bytes_bucket{le="+Inf"}
uploaded_image_bytes_total
uploaded_image_bytes_count
```

为了让示例更真实，我在桶之间生成了一份对数正态分布，其中 64KB 和 256KB 两个桶包含的数量几乎相同（中位数在 64KB 附近），相邻的桶则逐渐变小。

下面这张图把累积关系摊开看：每个桶的值都已经包含它左边所有桶的样本，所以任何区间的数量都要靠相减得到。

![Prometheus histogram 的桶是累积计数：le 越大值越大，区间数量只能由两个桶相减得出，而 le=+Inf 恒等于 _count。](/images/posts/grafana/442-how-to-visualize-prometheus-histograms-in-grafana/01-cumulative-buckets.svg)

在继续之前，关于我的数据还有几点说明：

- 我假设这里的 Prometheus 数据不含任何有意义的重置（reset），也不需要我做指标之间的 join。
- 我选的例子只包含正的数值。这意味着我们可以把 `_sum` 当作 counter 来用。
- Go 的 Prometheus client 对大数字使用科学计数法。我在代码示例里没有这么做，这也是截图偶尔会有细微出入的原因。原理是一样的。

## 上传了多少个小于（或等于）1MB 的文件？

这实际上是 Prometheus histogram 的基础问题。答案已经存在时序数据库里了，我们既不需要函数也不需要算术就能回答。

```
uploaded_image_bytes_bucket{le="1048576"}
```

如果 Prometheus 不按累积方式存桶，我们就得把所有小于 1MB 的桶加起来。手工求桶的和既容易出错又复杂，而且就算可以假设有个辅助函数来做这件事，这种操作也意味着连这么简单的查询都得扫描大量不同的时间序列，而理想情况下只需要一条。

要可视化这个查询，你可以用 stat、gauge 或 graph 面板的默认配置。我选了 stat，因为我主要关心的是*当前*有多少文件，而不是随时间的变化（那会用 graph 看）。而当数据不在某个预定义范围内时，gauge 没有意义。

基于这个查询，只要调整同一个可视化的 PromQL，我们还能回答另外几个问题。

### 小于 1MB 的文件占比是多少？

这个问题与上一个问题的区别在于，我们要的是相对总数的比例。获取 histogram 总数有两种方式。

它可以写成 `uploaded_image_bytes_count`，也可以写成 `uploaded_image_bytes_bucket{le="+Inf"}`（即有多少事件小于正无穷——按定义就是全部事件）。

如果我们用小于 1MB 的文件数除以文件总数，就得到两者之间的比例，这正是我们要的。

```
uploaded_image_bytes_bucket{le="1048576"} / ignoring (le) uploaded_image_bytes_count
```

由于展示比例的常规方式是百分比，我们会把单位设为 `Percent (0.0-1.0)`。

### 有多少文件*大于* 1MB？

我们已经知道小于或等于 1MB 的文件数，以及文件总数。用总数减去较小的那部分文件数，就得到较大的文件数。

```
uploaded_image_bytes_count - ignoring(le) uploaded_image_bytes_bucket{le="1048576"}
```

### 256KB 到 1MB 之间有多少文件？

逻辑和上一个查询相同：用较大的边界减去较小的边界，就能得到任意两个桶边界之间的文件数。

```
uploaded_image_bytes_bucket{le="1048576"} - ignoring(le) uploaded_image_bytes_bucket{le="262144"}
```

### 四分之一的文件小于多大的尺寸？

就基础问题而言，这个比其他的复杂。这个问题我们拿不到精确答案。我们可以用 PromQL 的 `histogram_quantile` 函数近似出一个答案。该函数接收一个比例和 histogram 的桶作为输入，返回该比例对应分位点上数值的近似值。（也就是说，如果把最大的文件记为 1、最小的记为 0，那么 0.75 位置上的文件该有多大？）

这个近似基于我们对「有多少值在某个桶之上、多少值在它之下」的精确了解。这意味着我们得到的近似值会落在正确的那个桶里。

如果近似值大于最大的桶（不含 `+Inf` 桶），Prometheus 会放弃估算，直接返回最大桶的 `le` 值。

把这个限制说清之后，我们就可以用下面的查询来近似第三四分位数：

```
histogram_quantile(0.75, uploaded_image_bytes_bucket)
```

**注意：** 谈服务等级（service level）时，分位数估算的精度是相关的。历史上，很多服务被定义成类似「p95 延迟不得超过 0.25 秒」这样的目标。假设我们有一个 `le=0.25` 的桶，我们*确实*能准确回答 p95 延迟有没有超过 0.25。

但由于 p95 的值是近似的，如果没有位于两者之间的桶，我们无法确切判断 p95 究竟是 0.22 还是 0.24。

把同一个要求换个说法，我们就能准确得到「离违反服务等级还有多远」的数字：「延迟超过 0.25 秒的请求占比必须小于 5%。」不再去近似 p95 再看它在 0.25 秒之上还是之下，而是用前面那些方法精确算出超过 0.25 秒的请求占比。

> 💡 **译注**：这里其实是把 SLO 从「分位数」改写成「比例」，这个改写在工程上比看起来重要。分位数是从桶插值出来的，两个桶之间的分布形状它一无所知，桶边界设得越稀、误差越大；而「超过阈值的比例」是一个桶值除以 `+Inf`，只要阈值恰好落在某个 `le` 上就完全精确。所以定 SLO 时更稳妥的写法是「慢于 X 的请求不超过 Y%」而不是「p95 小于 X」——前者可以被精确测量和告警，后者在跨服务聚合时甚至不可加。

### 展示各桶的分布

到目前为止，我们还没用上 Grafana 对 Prometheus histogram 的内建理解。如果我们想在 Grafana 里把整个 histogram 画出来，而不只是从里面取出几个数据点，Grafana 有现成的办法。

如果你创建一个 **bar gauge** 面板，只把 `uploaded_image_bytes_bucket` 放进去，并把 label 设为 `{{le}}`，你会注意到几件事：

- 值可能是错的。这是因为 bar gauge 对收到的数据默认执行的运算是 *Mean*。在 **Panel > Display > Value** 选项里把它改成 *Last* 就能得到正确的值。
- 你可能会注意到桶的顺序乱了，因为它们是按字母序而不是按数值排序的（也就是说，10 排在 2 前面，因为 1 在 2 前面）。
- 你还会再次被提醒 histogram 的累积特性：每个桶都比前一个包含更多元素。

要告诉 Grafana「我在处理一个 histogram，请把桶排序、并且只显示每个桶独立的计数」，有一个选项可以把 Prometheus 数据的 **format** 从 `Time series` 改成 `Heatmap`。

改完格式后，你会发现 histogram 的 bar gauge 面板看起来终于像教科书里的 histogram 示例了。

### 再展示各桶分布随时间的变化

由于 bar gauge 不包含任何时间维度的数据，当我们想在时间上观察同样的可视化时，就得换别的面板。Grafana 有一个 **Heatmap** 面板正是为此准备的。当我们把 histogram 的 bar gauge 配好之后，如果把面板类型切到 **Heatmap**，在热力图正确显示之前还需要做几处调整：

- 我们需要把 **Panel > Axes > Data Format > Format** 选项从 *Time series* 改成 *Time series buckets*，因为我们的桶是预先定义好的。
- 查询也要稍微改一下，用来展示每个 histogram 块内的增量而不是桶的总计数。新的查询是 `sum(increase(image_uploaded_bytes_bucket[$__interval])) by (le)`。当可视化里有了时间维度，让查询利用这个维度是合理的。
- 最后，把 **Query options > Max data points** 设为 25。热力图本身信息密度已经很高，分辨率太高时容易拖慢浏览器。

*注意：* 在录制热力图动画时，我误用了 `rate` 而不是 `increase`。rate 是区间内每秒的平均增量。由于桶之间的相对差异是一样的，最终热力图的观感完全相同。

下图按你要回答的问题，把面板与格式选择分开：

![同一个 histogram 有三种用法：单点取值用 stat、看桶分布用 bar gauge 并改 format、看分布随时间变化用 Heatmap 并改成 Time series buckets。](/images/posts/grafana/442-how-to-visualize-prometheus-histograms-in-grafana/02-panel-choice.svg)

## 结论

关于 histogram 及其可视化，可以说的东西还有一百万件，但希望这篇文章给了你所需的推动力，去拥抱并进一步探索你自己的 histogram。

我很想看到真实世界的 histogram 用例——如果你有的话，请把 Grafana 实例的截图发推特给 [@grafana](https://twitter.com/grafana)，或者贴到我们的社区论坛 [community.grafana.com](https://community.grafana.com?pg=how-to-visualize-prometheus-histograms-in-grafana&plcmt=in-text)。

*用 Grafana 和 Prometheus 几分钟就能上手，配合 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-to-visualize-prometheus-histograms-in-grafana&plcmt=in-text) 更省事。我们有免费和付费的 Grafana Cloud 套餐，适配各种使用场景 —— [现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。*

---

## 总结

- **桶是累积的，这一条决定了其余所有写法**：读单个桶得到的是「≤ le」的数量，区间数量必须相减，`+Inf` 桶等于 `_count`。忘了这一点就会把「1MB 以下」当成「1MB 这一档」。
- **能精确算的就不要近似**：阈值型 SLO（超过 X 秒的请求占比）可以精确计算，分位数只能插值近似，且估算溢出最大桶时会直接返回最大桶的 `le`，看上去像个合理数字、实际毫无意义。
- **Grafana 的默认面板配置会骗人**：bar gauge 默认取 *Mean*、按字母序排桶，未把 format 改成 `Heatmap` 之前，看到的是错误值加错误顺序。这两步是显示正确的前提，不是可选优化。
- **热力图要换成增量而非累计**：直接拿累积桶画时间轴，颜色会单调变深，看不出分布迁移；必须用 `increase()` 求区间增量，并控制 Max data points 避免浏览器卡死。
- **`rate` 与 `increase` 在热力图上观感相似但不能混用**：前者是每秒均值，后者是区间总量，桶间相对比例相同所以图上几乎看不出差别，但一旦要和其他面板对齐或做容量换算就会出错。
