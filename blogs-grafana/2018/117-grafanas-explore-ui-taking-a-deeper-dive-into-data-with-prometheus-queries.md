# Grafana 的 Explore UI：用 Prometheus 查询更深入地挖数据

> 原文标题：Grafana’s Explore UI: Taking a Deeper Dive into Data with Prometheus Queries
> 原文链接：https://grafana.com/blog/grafanas-explore-ui-taking-a-deeper-dive-into-data-with-prometheus-queries/
> 发布日期：2018-09-22

---

## 核心要点

- Explore UI 的定位是「不改动 dashboard 也能快速迭代 Prometheus 查询」：它把 Grafana 从以可视化为中心切到以查询为中心，专为排障与数据探索设计；2018 年 9 月它仍是 "super alpha"，需在 ini 里置 `[explore] enabled = true` 才能开启，预计随 Grafana v6.0 发布。
- 只先做 Prometheus 有数据支撑：186,000+ 个 Grafana 安装里有 54,000 个把 Prometheus 当数据源，同比是三倍。
- 三个降低门槛的交互：指标按前缀分组、点一下自动补全；对单调递增序列一键套 `rate()`；对有 bucket 的指标自动包上正确的 histogram 函数与参数。
- Explore 每次执行两条查询——一条 instant query 用于表格、一条用于图形，图形可关掉只留表格以便更快迭代；点标签即可按该标签过滤下钻。
- 新增查询历史（最近查过什么、24 小时内查了几次、多久之前），并支持 Prometheus 的 recording rules：可在 UI 里展开规则查看定义。
- 支持 split view 对比不同 Prometheus 实例（如 Dev vs Prod），多个查询可画在同一张图上；查询内还提供分面搜索，后一步的标签候选项会随前面的选择收窄。

## 导读

这篇是 David Kaltschmidt 在慕尼黑 PromCon 上演示 Explore UI 的整理稿，回答的问题是：当 Grafana 的 dashboard 已经画好了图，工程师在故障现场想继续追问「那这条曲线到底是哪几个实例贡献的」时，该怎么办。答案是开一个独立的、以查询为中心的界面，让你在不碰（也不担心弄坏）已有 dashboard 的前提下反复改 PromQL。文章把演示拆成几块讲：指标补全与函数提示、查询历史、instant query + graph 双查询机制、recording rules 展开、split view 对比、以及查询内的分面搜索。它还顺手给出了当时 Prometheus 在 Grafana 安装基数里的渗透率数据。读完你能知道 Explore 为什么这样设计、它的能力边界在哪（2018 年还只是 alpha），以及怎么把它打开。

---

> 原文作者：David Kaltschmidt，Grafana Labs UX 总监

出故障的时候，Grafana 往往是琢磨该怎么响应的起点。用户看着一个时间序列面板，形成假设，而在很多情况下，他们想再往里挖一层。

为了让这件事更容易，Grafana Labs 做了 [Explore UI](https://github.com/grafana/grafana/projects/8)：它让你能快速迭代 Prometheus 查询，同时保持你的 dashboard 原封不动。「Grafana 目前正处在从 dashboard 方案向可观测性平台演进的路上，」Grafana Labs UX 总监 David Kaltschmidt 在八月的那场 [PromCon 演讲](https://www.youtube.com/watch?v=YDkCgQ802aY&feature=youtu.be&t=1798)中解释道。

Explore UI 的设计目标，是同时嵌进排障与数据探索这两类工作流。而在 186,000 多个 Grafana 安装中，有 54,000 个把 [Prometheus](https://grafana.com/oss/prometheus/?pg=grafanas-explore-ui-taking-a-deeper-dive-into-data-with-prometheus-queries&plcmt=in-text) 作为数据源——比去年增长了三倍——先聚焦 Prometheus 查询是合理的。

「我们想给查询、给 Grafana 带来多得多的交互性，」Kaltschmidt 说，「我们迭代了几轮，做出了这个更以查询为中心的视图，而不是经典的那种更偏可视化的 Grafana dashboard。」

现在 Grafana 的面板菜单里多了一个 Explore 图标。这个新区域——Kaltschmidt 在 PromCon 上演示过——把焦点放在查询本身。「具体到 Prometheus，我们想让本来就该简单的事情再简单一点，」Kaltschmidt 说，「比如这里有个小小的指标浏览器，它把可用指标按前缀分组，于是跟 Alertmanager 相关的指标都在这里，你点一个，它就填进去了。这挺酷。然后你会想，嗯，这是条单调递增的时间序列，也许该套个 rate 函数，那你就点这个按钮，砰，成了。」尤其是这些查询提示，会在让新手更容易上手 Prometheus 这件事上起很大作用。

Kaltschmidt 接着展示了同样的事如何作用于任何带 bucket 的指标。Explore 能填出「我们希望是适合你这些 bucket 的一个好的默认函数调用」，他说——做法是用正确的 histogram 函数及其参数把表达式包起来。由此得到的表达式是快速起点，你可以在此基础上反复改查询。

新增了历史记录，你能看到诸如最近查过什么、这些查询在过去 24 小时里被查了多少次、以及是多久之前查的。

「它总是执行两条查询，一条是给表格用的 instant query，一条是给图形用的，」Kaltschmidt 说，「你也可以把图形关掉，那就只看表格，如果你想迭代得更快的话。」按标签过滤并下钻只需要点一下标签。

我们已经在支持 Prometheus API 的一个全新特性：recording rules。这意味着它们的定义在 Grafana 里是可得的。「如果你想开始调试一条同时包含 recording rules 的查询，你可以把规则展开，对你查询里所有的 recording rules 都这么干，以防你忘了自己当初写了什么。」

split view 允许你对比不同的 Prometheus 实例，比如 Dev 对 Prod。多个查询也可以显示在同一张图上。

Kaltschmidt 演示的最后一部分，是查询内的分面搜索。从一长串 job 里选一个，比如 Alertmanager，「这基本上就是帮你弄清楚：Alertmanager 这个 job 上究竟有哪些查询可用，」他说。「然后你可以在这里找一个指标，它会完全聚焦到基于前面那些 selector 而可用的标签上。所以你最终得到的建议，都是对前面每一步都成立的。」

Explore UI 仍然「超级 alpha」，Kaltschmidt 最后说，但它在 feature flag 后面，如果你用的是最新 Docker 镜像就能访问。它很可能会随 Grafana v6.0 发布。还有东西要打磨：「补全的支持还需要再做一些。我们想要从 exposition 的 HELP 行拿 Prometheus 指标元数据。Prometheus 的 exposition 格式里带着这段说明，讲一条查询是干什么的；等『预写日志（write-ahead log）』那套东西实现后，我们也许能在 UI 里展示这些查询元数据、时间序列元数据。那会很酷。」

> 💡 **译注**：为什么一个「查询框」值得单独做一个 UI，而不是给 dashboard 加个编辑框？因为两者的约束完全不同。dashboard 是**已发布产物**：它被保存、被分享、被告警引用，任何临时改动都会污染别人的视图，所以传统面板天然不适合「试错」。Explore 把查询状态从 dashboard 里剥离出来，随手改随手丢，这才让「迭代」成立。同理，它每次打两条查询（instant query 取表格、range query 取图形）也不是重复劳动：表格要的是「当前这一刻每个序列的值」，图形要的是「一段时间内的变化」，两者对 PromQL 的求值方式要求不同；而允许关掉图形只留表格，本质是在用「少渲染一条曲线」换更快的反馈回路。至于 recording rules 能在 UI 里展开，是大规模 Prometheus 部署里的关键——真实查询往往是一层层规则叠出来的，看不到中间那层定义就几乎无法排障。

### 观看现场演示：

[下载演讲幻灯片](https://promcon.io/2018-munich/slides/explore-your-prometheus-data-in-grafana.pdf)

## 开启方式

要开启，只需编辑 Grafana 的 config ini 文件：

```
[explore]
enabled = true
```

然后配置一个支持 Explore 的数据源，比如 Prometheus，你就可以开始……Explore 了。欢迎反馈（[@davkals](https://twitter.com/davkals)）！

## 总结

- Explore 解决的是「排障时的试错成本」，不是「画更好看的图」——它的价值在于把查询状态与已发布的 dashboard 解耦。
- 三次「点一下就补」的交互（指标前缀补全、`rate()` 提示、histogram 函数包装）是新手引导，也是 PromQL 学习曲线上的关键台阶。
- instant query 与 range query 双发、以及可关图形看表格，都是为了缩短反馈回路；代价是每次交互都要多打一次 Prometheus。
- recording rules 的展开能力决定了它在大规模环境里是否真能用，因为真实查询多半是规则套规则。
- 边界很明确：2018 年 9 月它还是 super alpha，靠 feature flag 开启，预计随 v6.0 发布；别在当时的版本上把它当生产排障的唯一入口。
