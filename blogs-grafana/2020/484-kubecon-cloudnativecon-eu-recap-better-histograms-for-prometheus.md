# \[KubeCon + CloudNativeCon EU 回顾\] 为 Prometheus 打造更好的 histogram

> 原文标题：\[KubeCon + CloudNativeCon EU recap\] Better histograms for Prometheus
> 原文链接：https://grafana.com/blog/kubecon-cloudnativecon-eu-recap-better-histograms-for-prometheus/
> 发布日期：2020-08-25

---

## 核心要点

- 核心设想是「桶数量实际上无限」的 histogram：按高分辨率的规则对数（logarithmic）分桶，靠稀疏编码让空桶不占任何资源。
- 方案基于 Grafana Labs Cortex 集群的真实生产数据做验证，而不是纸面推演。
- 演讲里的愿望清单「几乎」可以全部满足，只有最后一项还需要更多研究才能判断实现能有多高效。
- instrumentation 与 exposition 格式、TSDB 内的编码都已有 proof-of-concept，作者对这两块最有信心；「如何有意义地查询」和「存储/查询到底多贵」仍待解决。
- 落地意味着 Prometheus 整条栈都要改：instrumentation → exposition → 存储 → 查询，缺一层都跑不通。

## 导读

这篇是 KubeCon EU 2020 演讲《Better Histograms for Prometheus》的文字版回顾，回答的是「Prometheus histogram 那些众所周知的老毛病，到底有没有可能一次性解决」。结论是：用高分辨率对数分桶 + 稀疏编码，可以把桶做到事实上无限，且大部分诉求都能满足；但方案要贯穿 instrumentation、exposition、存储和查询四层一起改，成本和查询语义还没定。读完你能拿到这个提案的设计思路、当前验证到什么程度，以及它还缺哪几块拼图。

---

四个月前我才刚写过一篇[关于 Prometheus histogram 的博客](https://grafana.com/blog/2020/04/14/how-histograms-changed-the-game-for-monitoring-time-series-with-prometheus/?pg=kubecon-cloudnativecon-eu-recap-better-histograms-for-prometheus&plcmt=in-text)。当时我预告了准备在（线上的）KubeCon Europe 2020 做的演讲。8 月 20 日，这场演讲终于讲完了。它也补全了上一篇博客里提到的 histogram 演讲三部曲。推荐的观看顺序如下：

1. [Secret History of Prometheus Histograms](https://fosdem.org/2020/schedule/event/histograms/)。FOSDEM，比利时布鲁塞尔。
2. [Prometheus Histograms – Past, Present, and Future](https://promcon.io/2019-munich/talks/prometheus-histograms-past-present-and-future/)。PromCon，德国慕尼黑。
3. [Better Histograms For Prometheus](https://kccnceu20.sched.com/event/ZekL/better-histograms-for-prometheus-bjorn-rabenstein-grafana-labs)。KubeCon EU，线上，任何地方。

这场演讲谈的是 [Prometheus](https://grafana.com/oss/prometheus/?pg=kubecon-cloudnativecon-eu-recap-better-histograms-for-prometheus&plcmt=in-text) histogram 一个（但愿是）光明的未来——在那个未来里，我们许多人再熟悉不过的那些现存问题都已经被解决。为了拿出一个「更好的 histogram」方案，我基于 Grafana Labs Cortex 集群的真实生产数据做了相当认真的研究。目前我正在把提案整理成一份干净的文稿，准备提交给 Prometheus 社区做进一步讨论。在此之前，你可以在 [YouTube](https://www.youtube.com/watch?v=HG7uzON-IDM) 上看我的 KubeCon 演讲，或者看看[这个 GitHub 仓库](https://github.com/beorn7/histogram_experiments)——我把结果以粗略的形式收集在那里。

在演讲里，我列了一份愿望清单，写的是我们希望新 histogram 具备哪些性质。

我们真的能全部拿到吗？剧透一下：除最后一项之外，其余愿望的答案都是「几乎可以」；最后一项还需要更多研究，才能看清实现究竟能做到多高效。

基本思路是做一个桶数量**事实上无限**的 histogram，桶按相当高分辨率的规则对数 schema 排列。你可能会问：桶无限多怎么处理？答案是高效地处理稀疏性，也就是保证空桶不占用任何资源。这个想法一点也不新，以各种变体在其他系统里已经用了相当长一段时间。不过，有理由怀疑这种做法跟 Prometheus 采集指标、求值查询的模型配合得不好。

> 💡 **译注**：这里的「配合不好」不是性能调优问题，而是模型层面的冲突。传统 Prometheus histogram 的每一个桶（`le` 上界一个取值）都是一条独立的 time series，桶数直接乘进 series 基数里——固定 12 个桶就是 12 条 series，桶一旦「无限多」，series 数就没法收敛了。所以稀疏编码不只是省空间的小优化，它是让「无限桶」在 Prometheus 里成立的前提：只有空桶真的不产生 series、不产生 chunk，这个设计才可能落地。

因此我的第一项任务，就是搞清楚这些问题是能不能被克服的。到现在，我相当确信可以。下一步，我为 instrumentation 部分做了 proof-of-concept 实现，也做了新 histogram 在 exposition 格式里、以及在 Prometheus 内部时序数据库里如何编码的 PoC。同样，在这块我也已经有了相当高的信心，相信自己做的事情能成。

新 histogram 该怎么查询才算「有意义」，这一点仍然需要细化。然后还有一个让人发怵的问题：最终存储和查询这些 histogram 到底会有多贵。

引入新的稀疏、高分辨率 histogram，会要求整个 Prometheus 栈都做改动：从 instrumentation，到 exposition，再到存储，一直到查询。不过我认为这些投入是值得的。我抱有希望：Prometheus 社区很快会拿出一份计划，说清我们为了达到那个目标需要做什么。

原文说这项改动要「从 instrumentation 经 exposition 和存储一直到查询」贯穿整条栈，画出来是这样——新 histogram 不是某一个组件的局部改动：

![新 histogram 的改动范围：instrumentation、exposition、TSDB 存储与查询任何一层没跟上，稀疏编码的收益就传不到终点。](/images/posts/grafana/484-kubecon-cloudnativecon-eu-recap-better-histograms-for-prometheus/01-stack.svg)

*在 Grafana Labs 社区里了解更多关于 [Prometheus](https://grafana.com/categories/prometheus/?pg=kubecon-cloudnativecon-eu-recap-better-histograms-for-prometheus&plcmt=in-text) 的内容，并在[这里](https://grafana.com/blog/2020/08/14/kubecon--cloudnativecon-preview-grafana-labs-team-members-talk-about-prometheus-cortex-and-openmetrics/?pg=kubecon-cloudnativecon-eu-recap-better-histograms-for-prometheus&plcmt=in-text)了解 Grafana Labs 在 KubeCon + CloudNativeCon EU 上的全部演讲。*

---

## 总结

- **瓶颈在编码，不在想法**：稀疏 + 高分辨率对数分桶在其他系统早就有了；难点是让它在 Prometheus「每个桶一条 series」的模型下不炸开，稀疏编码正是为了解这个而存在。
- **验证走到了哪一步**：instrumentation、exposition 编码、TSDB 编码都有 PoC，作者的信心主要来自这三块；查询语义和最终成本（存储、查询开销）仍是未决项。
- **不要期待单点升级**：这是跨 instrumentation → exposition → 存储 → 查询的协议级变更，会出现「库已支持但服务端还不认」的过渡期。
- **愿望清单不是承诺**：文中明确只给出「几乎可以」，且清单最后一项需要更多研究；把 PoC 当成路线图来规划会踩坑。
- 一句话：这是一份「问题可以解决」的可行性结论，还不是可上线的设计。
