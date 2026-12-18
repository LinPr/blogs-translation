# 直方图如何改变了 Prometheus 时序监控的玩法

> 原文标题：How histograms changed the game for monitoring time series with Prometheus
> 原文链接：https://grafana.com/blog/how-histograms-changed-the-game-for-monitoring-time-series-with-prometheus/
> 发布日期：2020-04-15

---

## 核心要点

- Prometheus 2013 年起步时只有 counter 和 gauge 两种指标类型，要表达分布只能靠带预计算分位数的 summary。
- summary 的致命缺陷有两个：分位数参数在埋点时就写死、事后无法更改；预计算的分位数无法按任意维度再做聚合。
- 2015 年引入的 histogram 解决了上述大部分问题，但残余问题属于「设计如此」（by design），并非待修 bug。
- 另有一批问题是 Prometheus 生态里别处的历史设计选择间接造成的：文本 exposition 格式、Prometheus v2 的改进、OpenMetrics 标准化。
- 这条历史线被作者讲成三部曲：PromCon EU 2019 讲「现在与未来」，FOSDEM 2020 讲「前传」，KubeCon EU 2020 的 *Better Histograms for Prometheus* 讲下一步。

## 导读

这篇是一支技术演讲的导览，回答的问题是：Prometheus 的直方图为什么长成今天这样，明明不够好，却又不全是 bug。作者从 Git log 里挖出 2013 年的 counter/gauge 起点、早期 summary 的预计算分位数，以及 2015 年 histogram 的引入，把「遗留缺陷」拆成两类——一类是设计本身带来的，另一类是生态中其他历史决策（文本格式、v2、OpenMetrics）间接造成的。读完你会明白为什么「Instrument first, ask questions later」这条原则在 summary 上做不到，也能理解为什么 Prometheus 的直方图改造是个跨版本、跨项目的长期工程。

---

直方图是我在 [Prometheus](https://grafana.com/oss/prometheus/) 世界里最喜欢的主题之一。去年十一月，我在 [PromCon EU 2019](https://promcon.io/2019-munich/) 做了一场题为 [Prometheus Histograms – Past, Present, and Future](https://promcon.io/2019-munich/talks/prometheus-histograms-past-present-and-future/) 的演讲。

由于时间限制，只有讲「过去」的那部分被砍掉了。但我承诺过要让关于直方图历史的那场演讲复活，我兑现了承诺。

二月，我在 [FOSDEM 2020](https://fosdem.org/2020/) 首讲了 [Secret History of Prometheus Histograms](https://fosdem.org/2020/schedule/event/histograms/)。

效仿流行文化里各种电影三部曲的做法，我把这场演讲定位为 PromCon EU 那场的「前传」。PromCon 那场讲的是重要议题：Prometheus 直方图今天能做好什么、哪里还有待改进。

FOSDEM 的前传则讲述我们是怎么走到这一步的、为什么。它像一次有趣的考古发掘，挖的是 Prometheus 开源项目的 Git log，不只涉及它 2013 年如何以广为人知的 counter 和 gauge 起步，也涉及早期版本如何提供带预计算分位数的 summary 来表示分布。

但对于预计算的分位数，某些参数必须在代码埋点（instrumentation）时就设定好，事后无法更改。更糟的是，预计算出来的分位数之后无法按你选择的维度再做聚合。因此 summary 无法兑现我那份 [Prometheus 谚语集](https://docs.google.com/presentation/d/132VaYPCf8-nGC7tdGoVLgj_ZhxkK29sMnC4mZG5bQj0/edit?usp=sharing)里的第一条谚语：「Instrument first, ask questions later.」（先埋点，之后再提问。）

> 💡 **译注**：这条谚语的重量在于它定义了指标系统的「可回溯性」。counter 之所以被推荐，是因为原始计数可以事后做任意 rate、sum、按任意标签聚合，问题可以等你想清楚了再问；而 summary 的 `0.5`、`0.9`、`0.99` 分位是在进程内用流式算法算出来再上报的，一旦写进代码就成了既定事实——你三个月后想知道 p99.9 或者把两个实例的分位数合成一个，数据里已经没有这个信息了。这就是 Prometheus 后来把 histogram 作为一等公民、并在多年后还要重做直方图的根本动因。

![两种表达分布的方式：summary 在进程内算好分位数再上报，事后既改不了分位点也合并不了；histogram 上报各 bucket 的累计计数，rate/sum 与跨实例聚合都留到查询时做。](/images/posts/grafana/390-how-histograms-changed-the-game-for-monitoring-time-series-with-prometheus/01-summary-vs-histogram.svg)

2015 年直方图的引入解决了其中很多问题，但不是全部。剩下的问题是「有意为之」留下的。换句话说，它们是我们设计直方图的方式所固有的。（那些问题以及未来可能的解法，都在 PromCon EU 那场演讲里讲了。）

然而，FOSDEM 那场演讲重点讲的是另一类问题——那些由 Prometheus 世界里别处的历史设计决策造成、间接影响直方图的问题。这让人想起一出莎士比亚式悲剧：这些设计决策对直方图如此不友好，但另一方面，它们又为 Prometheus 的巨大成功和进步做出了实质贡献。登场的是那个诱人地简单的文本格式、Prometheus v2 发布带来的那些备受赞誉的改进，以及最后同样重要的——[OpenMetrics](https://openmetrics.io/) 项目把类 Prometheus 的 exposition 格式标准化的努力。

我希望你喜欢这场带点悲剧色彩的演讲。但我不会让你空手而归：我正在积极为 Prometheus 做更好的直方图，而这正是我计划在 [KubeCon + CloudNativeCon Europe 2020](https://kccnceu20.sched.com/event/ZekL/better-histograms-for-prometheus-bjorn-rabenstein-grafana-labs) 上讲的题目。由于当前 COVID-19 疫情迫使许多公司限制员工[居家办公](https://grafana.com/blog/2020/03/12/how-to-work-from-home-effectively-tips-from-the-remote-first-grafana-labs-team/)，会议目前推迟到八月。但这只意味着我能展示更多研究成果。敬请期待直方图三部曲的第三部！

*想了解更多 Grafana Labs 在 FOSDEM 2020 的内容，可以看我们关于 [Tanka](https://grafana.com/blog/2020/01/09/introducing-tanka-our-way-of-deploying-to-kubernetes/)——Grafana Labs 基于 jsonnet 的新项目——如何[改善 Kubernetes 使用](https://grafana.com/blog/2020/03/11/how-the-jsonnet-based-project-tanka-improves-kubernetes-usage/)的演讲，以及如何配置 [Grafana as code](https://grafana.com/blog/2020/02/26/how-to-configure-grafana-as-code/)。*

---

## 总结

- **能不能「事后提问」是分水岭**：summary 上报的是分位数这个终值，histogram 上报的是分布本身（bucket 计数），后者才允许任意维度的聚合与再计算。
- **两类缺陷要分清**：一类是 histogram 设计本身带来的（by design，需要新方案才能解），另一类是文本格式、v2、OpenMetrics 等外部决策的间接后果——后者往往更隐蔽、更难改。
- **埋点参数是不可逆成本**：分位点、bucket 边界一旦写进代码并开始上报，历史数据就定型了；选型时按未来最坏的查询需求来设，而不是按今天的面板需求。
- **文本 exposition 格式是隐形约束**：一个为可读性优化的格式，在建议、解析与 cardinality 上都会反过来限制指标模型，这也是最终要做新直方图的背景之一。
- 一句话：Prometheus 直方图今天的形状，是 2013 年至今一连串「当时合理」的决策叠加的结果，理解这条历史才能理解它为什么非改不可。
