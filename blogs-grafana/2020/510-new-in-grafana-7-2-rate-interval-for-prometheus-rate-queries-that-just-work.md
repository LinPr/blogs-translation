# Grafana 7.2 新特性：让 Prometheus rate 查询「开箱即用」的 $__rate_interval

> 原文标题：New in Grafana 7.2: $__rate_interval for Prometheus rate queries that just work
> 原文链接：https://grafana.com/blog/new-in-grafana-7-2-rate-interval-for-prometheus-rate-queries-that-just-work/
> 发布日期：2020-09-29

---

## 核心要点

- Grafana 7.2（2020-09-23 发布）新增 `$__rate_interval` 变量，画 `rate` 查询时直接把它填进 range 即可，绝大多数场景开箱即用。
- 它解决的问题一：`rate` 的 range 至少要 4 倍 scrape interval，而 `$__interval` 在放大时间范围时会退化成 15s，导致面板直接显示 “No data”。
- 它解决的问题二：`$__interval` 的窗口首尾严格相接，两次 `rate` 之间恰好被裁掉的那次计数器增长会凭空消失，慢速计数器因此看不到峰值。
- 定义是 `max($__interval + Scrape interval, 4 * Scrape interval)`，其中 scrape interval 优先取面板的 *Min step*，否则取数据源里的配置（默认 15s）。
- Prometheus 本身不保存历史数据所用的 scrape interval，所以 Grafana 只能相信数据源配置；全组织统一 scrape interval 是这套机制成立的前提。

## 导读

这篇文章回答的是 PromQL 里被问得最多的那个问题：`rate()` 的 range 到底该填多少。作者的答案分两层：一是「至少 4 倍 scrape interval」这条老规矩，二是 Grafana 7.2 用一个新变量把这条规矩和「窗口要重叠」这两个约束一起自动满足。读完你会明白为什么把时间范围放大到 1 小时后面板会突然变成 “No data”，为什么手动填 *Min step* 的老办法有代价，以及 `$__rate_interval` 那个看起来有点奇怪的公式是怎么来的。

---

用 `rate()` 时该选多大的 range？这不仅是 [Robust Perception 博客](https://www.robustperception.io/what-range-should-i-use-with-rate)里那篇经典文章的主题，也是 PromQL——[Prometheus](https://grafana.com/oss/prometheus/?pg=new-in-grafana-7-2-rate-interval-for-prometheus-rate-queries-that-just-work&plcmt=in-text) 的查询语言——被问得最多的问题之一。我把它做成了自己在 [GrafanaCONline 2020 演讲](https://grafana.com/go/grafanaconline/prometheus-rate-queries-in-grafana/?pg=new-in-grafana-7-2-rate-interval-for-prometheus-rate-queries-that-just-work&plcmt=in-text)的主题，如果你还没看过，欢迎去看。

先说好消息：[上周三刚发布的 Grafana 7.2](https://grafana.com/blog/2020/09/23/grafana-v7.2-released-with-custom-date-formats-new-transforms-and-overrides/?pg=new-in-grafana-7-2-rate-interval-for-prometheus-rate-queries-that-just-work&plcmt=in-text) 引入了一个新变量 `$__rate_interval`。在绝大多数画 `rate` 查询的场景里，直接把它当作 range 就是正确选择。

下面我们深入一点，看看 `$__rate_interval` 是怎么选出正确的 range 的。

> 💡 **译注**：为什么 range 必须是 scrape interval 的 4 倍，而不是 2 倍？`rate()` 要算「区间内最后一个样本减第一个样本，再除以两者之间的时间差」，而 PromQL 的 range selector 只取**严格落在区间内**的样本。抓取有抖动、样本对齐也有误差，窗口太窄时经常只框进一两个样本，甚至一个都框不进去，于是这个点直接无数据。取 4 倍是留出冗余：四个抓取周期里正常能拿到三到四个样本，即便丢掉一个边界样本，还剩两次以上可以做差。这也解释了后面放大时间范围为什么反而更糟——`$__interval` 会随缩放变小，range 缩到 15s 时窗口里只剩一个样本。

在我的演讲和 RP 的那篇博客里，你会看到两个重要的结论：

1. `rate` 查询里的 range 至少应该是 scrape interval 的四倍。
2. 用 Grafana 画图时，`$__interval` 变量对指定 `rate` 查询的 range 非常有用。

那么我们建一个带典型 `rate` 查询的 Grafana 面板，比如看看 Prometheus 服务器每秒摄入了多少样本（我很喜欢用 Prometheus 监控 Prometheus）：

这样跑得挺好。但如果大幅放大时间范围会怎样？把上面的两天改成只显示一小时。

结果很让人失望：“No data”！原因是我们违反了上面列出的第一条结论。`$__interval` 变量会展开成图上两个数据点之间的时长。Grafana 很贴心地在面板编辑器里把这个值显示出来，也就是上图中标出的位置。你可以看到，这个 interval 只有 15s。我们的 Prometheus 服务器配置的 scrape interval 是 15s，所以 `rate` 查询里的 range 至少要用 1m。但这里我们只用了 15s，于是 range selector 在大多数情况下只覆盖一个样本，这不足以计算 `rate`。

那我们通过把 *Min step* 设成 scrape interval 的四倍（也就是 1m）来修正这个问题：

这种做法遵循了迄今为止推荐的最佳实践，效果也相当不错，但它有两个问题：

1. 它要求你在每一个使用 `rate` 查询的面板里都填一遍 *Min step*。
2. 它限制了 Grafana 向 Prometheus 请求评估结果的分辨率。有人可能会说，用高于每分钟一个点的分辨率去请求 1m 窗口的 `rate` 本身就不太合理——更高的分辨率本质上相当于一条移动平均线。但这恰恰是部分用户想要的。

新的 `$__rate_interval` 变量同时解决了上面两个问题。我们把 *Min step* 那一条删掉，然后把 `$__interval` 换成 `$__rate_interval`：

现在一切又都正常了。前面提到的移动平均效应甚至揭示出了一些之前看不到的高分辨率结构。（小技巧：如果你想把原来那条更平滑的曲线找回来，别绝望，只要打开 *Query options* 并把 *Min interval* 设成 1m 即可。）

那么 `$__rate_interval` 背后的魔法是什么？它只是保证无论什么情况都至少是 scrape interval 的四倍。可它怎么知道 scrape interval 是多少？这其实是个非常好的问题，因为 Prometheus 自己只知道当前配置的 scrape interval，并不在任何地方保存历史数据所用的 scrape interval。（也许将来会变，但那是另一个故事了。）Grafana 只能依赖它在 Prometheus 数据源里配置的那个 scrape interval。如果你打开某个 Prometheus 数据源的设置，会在下半部分找到 *Scrape interval* 字段：

建议你在整个组织内使用相同的 scrape interval。如果做到了，在这里填一下就够了。（顺便说，默认值是 15s。）但如果你有某个指标是用不同的 scrape interval 抓的，该怎么办？这种情况下，用 *Min step* 字段填上那个特殊的 scrape interval，一切就又能正常工作。（小技巧：注意 *Query options* 里的 *Min interval* 设置不会改变 `$__rate_interval` 计算所用的 scrape interval。你可以用它来获得更低分辨率的图，同时不改变假定的 scrape interval。）

但这还不是全部。`$__rate_interval` 还解决了另一个问题。如果你观察一个变化很慢的计数器，有时会看到一个奇怪的现象。我们拿 `prometheus_tsdb_head_truncations_total` 作为又一个 Prometheus 暴露的自身指标。Prometheus 的 head truncation 每两小时发生一次，直接画出原始计数器就能清楚看到。

由于我们看的是相当长的时间范围，旧的 `$__interval` 理应开箱即用。试一下：

这很出人意料。我们本来期望每两小时出现一个 `rate` 峰值。峰值消失的原因很微妙：PromQL 里的 range selector 只会看严格位于指定区间内的样本。用 `$__interval` 时，各个区间是完美对齐的，也就是一个数据点区间的末端正好是下一个数据点区间的起点。然而这意味着，一个区间里最后一个样本与下一个区间里第一个样本之间的增量，永远不会被任何一次 `rate` 计算考虑进去。运气不好的话，恰好是你关心的那一次重要计数器增长，就这样被这个效应吞掉了。在我前面提到的那场[演讲](https://grafana.com/go/grafanaconline/prometheus-rate-queries-in-grafana/?pg=new-in-grafana-7-2-rate-interval-for-prometheus-rate-queries-that-just-work&plcmt=in-text)结尾，你可以看到一个更详细的解释；而正如演讲中所承诺的，新的 `$__rate_interval` 又一次提供了解决方案：

再看一眼就会发现，这个魔法其实也很简单。`$__rate_interval` 在通常的 `$__interval` 之上多扩展了一个 scrape interval，好让相邻区间恰好重叠那么一点，从而保证完整覆盖所有计数器增长。（给高手的备注：这只在抓取确实发生在预期时间点时才成立。抖动越大，你越容易重新遇到问题。对于抓取延迟或缺失，很遗憾没有单一的「最优解」。这又是另一个故事了……）

精彩的 [Grafana 文档](https://grafana.com/docs/grafana/latest/features/datasources/prometheus/?pg=new-in-grafana-7-2-rate-interval-for-prometheus-rate-queries-that-just-work&plcmt=in-text#using-__rate_interval-variable)把这篇博客的全部内容总结得很简洁：“`$__rate_interval` 变量被定义为 max( `$__interval` + *Scrape interval*, 4 \* *Scrape interval*)，其中 *Scrape interval* 是 *Min step* 设置（如果有设置的话），否则就是 Prometheus 数据源里设置的 *Scrape interval*（但忽略任何 *Min interval* 设置）。”

下图把这条公式所针对的两个失败模式串起来看：

![$__rate_interval 的取窗逻辑：面板的 range 先要满足「至少 4 倍 scrape interval」才能凑齐两个样本，还要比 $__interval 多出一个 scrape interval 才能覆盖相邻窗口交界处的计数器增长。](/images/posts/grafana/510-new-in-grafana-7-2-rate-interval-for-prometheus-rate-queries-that-just-work/01-range-window.svg)

`$__rate_interval` 的好处在于：即使你没有完全理解它的每一个细节，大多数情况下它也能“开箱即用”。如果你仍然遇到奇怪的问题，那希望你已把这篇博客收藏起来，回头再看一遍、加深理解。

*[今天就可以下载 Grafana 7.2，或在云端试用](https://grafana.com/get/?utm_source=blog&utm_campaign=v72&pg=new-in-grafana-7-2-rate-interval-for-prometheus-rate-queries-that-just-work&plcmt=in-text)**。*

## 总结

- **`$__rate_interval` 是默认答案，不是万能答案**：它把「至少 4×scrape interval」和「窗口需重叠」两条约束都自动满足，所以画 `rate` 时优先用它。
- **先确认数据源里的 scrape interval 填对了**：Grafana 无法从 Prometheus 查到历史数据的真实抓取间隔，这个值只来自数据源配置或面板 *Min step*，填错则一切失效。
- **`Min step` 是「异常指标」的逃生口**：个别指标用了不同抓取间隔时，在对应面板填 *Min step*，其余面板保持不动。
- **`Min interval` 与 `Min step` 不是一回事**：前者只改请求分辨率（用来让曲线更平滑），后者会改变 `$__rate_interval` 假定的 scrape interval。
- **抖动与缺失抓取仍会破坏重叠假设**：`$__rate_interval` 只保证窗口在时间轴上足够宽，不保证抓取真的落在预期时刻；抓取抖动大时仍会漏峰值。
- 一句话：忘掉手算 range，把 scrape interval 配对，其余交给 `$__rate_interval`。
