# 如何用 Grafana Cloud 的开箱即用 dashboard 管理基数

> 原文标题：How to manage cardinality with out-of-the-box dashboards in Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-manage-cardinality-with-out-of-the-box-dashboards-in-grafana-cloud/
> 发布日期：2022-03-01

---

## 核心要点

- Grafana Labs 推出**三块**基数管理 dashboard（Overview / Metrics / Labels），面向 Grafana Cloud 的 **Pro 与 Advanced** 用户，用来跟踪 metrics 基数。
- 使用路径是「先看总览再下钻」：Overview 展示所选数据源在 metrics 与 labels 两个维度上的基数，点击指标名或标签名可直接跳到对应明细 dashboard。
- 每个被审视的对象只有三个处置选项：**保留**（确实在用）、**删除**（不需要，或信息已存在/可迁移到日志）、**减少取值**（例如把 HTTP status code 从约 50 个收敛到 5 个类，或只留 6 个常用值、其余归为 `other`）。
- 把高基数细节搬进 **Grafana Loki** 往往是更优解：日志里仍可与指标关联、仍能聚合出带完整信息的面板，但不再计入 series 基数。
- Labels dashboard 能看出系列来源的分布，例如发现 **50%** 的 series 来自 dev 环境、`application-1` 贡献了 **90%** 的 series、`team-a` 的 series 是 `team-b` 的 **5 倍**。
- 文章用一个 3 标签、每标签 10 值的指标做示例：理论上 **10×10×10 = 1000** 条 series，按上述方法逐项处理即可看到基数、业务影响与成本的差异。

## 导读

基数爆炸的麻烦在于它既突发又噪声大，最后表现为账单或查询变慢。Grafana Labs 的办法不是让你背 PromQL，而是给三块层层下钻的 dashboard：先看哪个数据源、哪个指标、哪个标签最占 series，再决定保留、删除还是收敛取值。这篇短文的核心是一套决策流程，以及「把细粒度信息挪到日志里」这个常被忽略的降基数手段。

---

当出现[基数爆炸（cardinality explosion）](https://grafana.com/blog/2022/02/15/what-are-cardinality-spikes-and-why-do-they-matter/?pg=how-to-manage-cardinality-with-out-of-the-box-dashboards-in-grafana-cloud&plcmt=in-text)时，它会带来一系列问题：来得突然、全是噪声，还可能推高成本或造成系统性能退化。

过去一年里，我们改进了[时间序列存储系统](https://grafana.com/blog/2021/02/10/how-the-new-time-series-panel-brings-major-performance-improvements-and-new-visualization-features-to-grafana-7.4/?pg=how-to-manage-cardinality-with-out-of-the-box-dashboards-in-grafana-cloud&plcmt=in-text)，因此在正常使用下，高基数已经不再是问题。但作为可观测性平台的运维者，你手上应该有一套工具来帮助保护这套基础设施。

这就是 Grafana Labs 做出**基数管理 dashboard** 的原因：一组 3 块 dashboard，帮助 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 用户（Pro 与 Advanced）跟踪其 metrics 基数。

我们的[基数管理 dashboard](https://grafana.com/docs/grafana-cloud/metrics-control-usage/control-prometheus-metrics-usage/cardinality-management/?pg=blog&plcmt=body-txt)让你能从一个宽泛的视角切入，再逐步收窄到更有针对性的视图。这套 dashboard 的思路是先看 overview，再下钻到具体指标或标签的详细信息。这个工具共有三块 dashboard：

- Overview dashboard（总览）
- Metrics dashboard（指标）
- Labels dashboard（标签）

“一块 dashboard 胜过千言万语，基数管理 dashboard 确实如此。”雀巢技术负责人 Reza Farshkaran 说，“这些 dashboard 不仅提供了监控和管理基数的好办法，还帮我向同事解释清楚了基数是什么。”

## Overview dashboard

Overview dashboard 展示所选单个数据源在 metrics 与 labels 两个维度上的基数信息。你可以用它来判断某个数据源是否有过多的 series，也能大致看出该从哪里开始追查高基数的源头。在这块 dashboard 上，指标名和标签名都是可点击的，分别会跳转到该指标、该标签专属的 dashboard。

![Overview dashboard：所选数据源的指标与标签基数总览，指标名与标签名可直接点击下钻](https://a-us.storyblok.com/f/1022730/0ce47ae38d/cardinality-dashboard-overview.png)

先想想你的 top 10 指标和 top 10 标签，然后问自己：有些标签提供的信息你其实没在用（也就是你不按这些标签分组或过滤，将来也不打算这么做），那能不能把它们丢掉？接着，对整条指标问同样的问题——这条指标是让你怦然心动，还是只在柜子里积灰？

![用「是否让你怦然心动」的方式审视指标，判断该保留还是清理](https://a-us.storyblok.com/f/1022730/792b26da64/cardinality-dashboard-kondo.png)

从标签的角度看，减少每个标签的取值数量可能值得考虑。举个例子，假设你有一个返回各种 [HTTP 状态码](https://developer.mozilla.org/en-US/docs/Web/HTTP/Status)的 Web 服务，状态码大约有 50 个。虽然你多半永远遇不到全部，但你甚至可能不需要知道完整细节，可以针对具体用例只存状态码的类别，这样取值就降到 5 个。或者你只存自己关心的 6 个最常见具体状态码，其余统一归到一个取值为 `other` 的标签里。

想进一步减少每个标签的取值、或者干脆去掉整个标签，还有一个更好的办法：把这类数据作为日志存进 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)。这样你就能彻底去掉该标签甚至整条指标来降低基数，同时仍能把信息与其他指标关联起来，并把信息聚合起来做出包含完整信息的指标 dashboard，成本却划算得多。

> 💡 **译注**：为什么「减少某个标签的取值」和「把细节搬进日志」是两种不同性质的降基数？因为 series 数量是按**标签组合的全集**计算的：一次 `10×10×10` 的取值收敛到 `5×10×10`，省的是这一条指标的乘法因子，其它指标不受影响；而迁到 Loki 是把这类高基数维度整个从指标模型里移出去，代价是它与指标之间不再共享同一套标签索引，跨信号的关联需要靠 trace ID 或时间窗口另做。所以顺序上应先收敛取值（成本最低、语义不丢），再考虑删除，最后才把细节搬去日志。

总结一下，你有 3 个选项：

- 保留这条指标/标签，因为你确实在意它。
- 删除这条指标/标签，要么因为不需要，要么因为该信息在日志里已有、或可以放到日志里。
- 减少某个标签的取值数量。

下图是这套决策的流程：

![从 Overview 进入后，指标与标签两条下钻路径分别回答「这条指标占多少 series」和「这个标签的取值分布如何」，最终都收敛到保留、删除、减少取值三种处置。](/images/posts/grafana/866-how-to-manage-cardinality-with-out-of-the-box-dashboards-in-grafana-cloud/01-cardinality-drilldown.svg)

## Metrics dashboard

这块 dashboard 帮你理解单条指标的基数。在 dashboard 顶部，你可以选择一个数据源和一条想探究的指标。

![Metrics dashboard：选中数据源与指标后，查看该指标的基数明细](https://a-us.storyblok.com/f/1022730/91a418dab1/cardinality-dashboard-metrics.png)

还是拿上面 HTTP 状态码的例子：你可能会发现记录状态码取值的那个标签基数特别高，于是按前面说的三种方式之一处理：保留、删除或减少。

## Labels dashboard

这块 dashboard 展示所选标签的基数报告。给定数据源和标签名，它会告诉你哪些标签值附着在最多的 series 上，也会给出某个「标签=取值」组合下基数最高的指标。

Labels dashboard 尤其适合用来查看最常见或最重要的标签值。它还能帮你发现某个标签值在用到它的所有指标上分布不均的情况。你可能已经决定保留某个标签而不减少其取值，因为它在特定用例中对你很重要；然而在 Labels dashboard 里，你可能会发现某些用到该标签的指标对你**没有**价值。那就考虑删掉整条指标、或只删掉这条特定指标上的该标签，最终把基数降下来。

![Labels dashboard：给定标签，看出哪些取值附着在最多 series 上，以及该标签值下基数最高的指标](https://a-us.storyblok.com/f/1022730/9345410c26/cardinality-dashboard-labels.png)

这块 dashboard 的另一个用途，是从宏观上理解你的 series 从哪来。假设你所有指标上都用 `environment` 这个常见标签来标明它们来自 `production`、`test` 还是 `development` 环境。用 Labels dashboard 去看 `environment` 标签，你就能看到 prod、test、dev 各自产生了多大比例的 series。也许你发现 50% 的 series 来自 dev——这出乎你的意料，那你就可以把重点放在裁剪 dev 的指标上。

其他组织可能会用 `application`、`team` 或 `job` 这类标签来标识指标来源。同样，用这块 dashboard 看这些标签，有助于理解 series 的分布。也许你会发现 `application-1` 贡献了 90% 的 series；或者 `team-a` 发出的 series 是 `team-b` 的 5 倍，而 team-a 的规模只有 team-b 的一半。

## 把基数控制住

要把基数控制住，最重要的是弄清哪些指标和标签对你和你的团队有用。不要存超过需要的信息。如果将来发现需要更多信息，随时可以再引入一个新标签或新取值。这三块基数 dashboard 帮你轻松挖到这些信息，给你做「保留、删除、减少」决策所需的数据。

最后用一个把所学内容合在一起的例子收尾。假设有一条带 3 个标签的指标。现实场景中，常见的情况是某个标签值只允许另一个标签取特定值；为了让例子简单，这里假设每个标签有 10 个取值，且这 3×10 个标签值的所有组合都可能出现。这样理论上就有 10 × 10 × 10 = 1000 条 series。按本文描述的方法有条理地使用基数 dashboard，我们可以做几件事。下表列出了一些动作示例，以及它们对基数的影响、对业务的影响，还有这条指标因这些动作省下的成本。

![示例表格：不同处置动作对基数、业务影响与成本的影响](https://a-us.storyblok.com/f/1022730/d8981b9f4e/cardinality-dashboard-table.png)

虽然这是个相当泛化的例子，但你仍能看出：小的改动也能带来相当大的影响。

希望 Grafana 新的基数 dashboard 对你有用。我们也期待听到你的反馈：你是怎么用它们的、觉得它们还能怎么改进，才更能帮你把基数控制住。

*如果你还没用上 Grafana Cloud——开始做可观测性最省事的方式——[现在注册即可获得 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)，包含不限量的 metrics、logs、traces 和用户席位、长期保留，以及高级团队协作功能。*

## 总结

- 基数的治理动作只有三种：保留、删除、减少取值。前两者靠「是否真的在用」判断，第三者靠「能否降级为粗粒度」判断，比如把状态码收敛成类别。
- 三块 dashboard 的设计是把「定位问题」和「处置问题」分开：Overview 回答「哪里多」，Metrics 与 Labels 回答「为什么多」。
- 最能省钱的一招往往不是删标签，而是把高基数细节迁到 Loki：信息不丢、仍可与指标关联，但不再按 series 计费。
- 观察 `environment`、`application`、`team` 这类来源标签的分布，常能发现意料之外的贡献者——dev 环境、单个应用、单个 team 都有可能。
- 宁可少存、需要时再加，是对的方向：事后补一个标签的成本，远低于长期为无用 series 付费并承担查询性能损耗。
