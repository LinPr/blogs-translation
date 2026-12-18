# 什么是基数尖刺（cardinality spikes），它为什么重要？

> 原文标题：What are cardinality spikes and why do they matter?
> 原文链接：https://grafana.com/blog/what-are-cardinality-spikes-and-why-do-they-matter/
> 发布日期：2022-02-16

---

## 核心要点

- 基数（cardinality）在可观测性语境下就是**指标序列（series）的数量**：一个 label 有多少个取值，metric 的基数就按它的组合数放大。
- Grafana Labs 把基数分为三档：低基数约 1:5、标准约 1:80、高基数约 1:10,000；只有到了高基数，资源占用才会真正失控。
- 基数尖刺的典型成因是**埋点时多带了一个高基数 label**（例如 `user_id`），把一个中等基数的 metric 瞬间变成高基数 metric。
- 后果有两层：内存暴涨可能引发 OOM 和系统崩溃；在 Grafana Cloud Metrics 上还会直接推高 Active Series 账单。
- Grafana Cloud 的 Active Series 按「最近 15–30 分钟内仍有数据点写入」来判定，因此一次尖刺即使很短暂，也会真实计费。

## 导读

客户反馈里反复出现的一个诉求是：能不能更好地管理「基数突然暴涨」这件事。本文从最基础的定义讲起——基数就是 label 取值的组合数量，也就是序列数——然后解释尖刺为什么发生（往往是一行埋点代码多带了一个高基数字段），以及它会如何在两个方向上同时造成伤害：可观测性系统自身的稳定性和你的账单。读完之后你会明白，为什么 Grafana 把「基数管理」当成一项独立能力来做，而不是把它当成配置细节。

---

在 Grafana Labs，我们花大量时间与客户交流，很多来自不同规模组织的客户都提到：他们希望能更好地管理突然出现的基数尖刺。

本文会给你一个关于基数的基础概览，说明它为什么是你可观测性体系里的重要因素，尤其是在基数剧烈上涨的时候。

## 什么是基数？

基数的[基本定义](https://www.merriam-webster.com/dictionary/cardinality)是「一个给定集合中元素的数量」。

在 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 和可观测性领域，[label cardinality](https://www.robustperception.io/cardinality-is-key) 极其重要，因为它直接影响监控系统的性能和资源占用。

简单来说：基数是某一个 label 上所有取值的总数。原文配图用的例子是：label `status_code` 的基数是 5，`environment` 的基数是 2，而 metric `server_responses` 的整体基数是 10。

基数可以分成几档：低基数（label 与取值的比例约 1:5）、标准基数（约 1:80）、高基数（约 1:10,000）。

只有当你处于高基数时，你和你的团队才会开始遇到可观测性系统上的难题，比如资源占用过高。

> 💡 **译注**：这里的「比例」指的是「一个 metric 平均对应多少条序列」。Prometheus 的存储模型里，每一条序列由一个 metric 名加一组唯一的 label 组合确定，因此基数不是加法而是乘法关系——多加一个 `user_id` 这样的 label，序列数就从「几个」变成「用户数 × 原有组合数」。

请记住，基数对应的是指标序列的数量。所以在本文中，「序列数量」与「基数」会交替使用。

## 是什么导致了基数尖刺？

客户经常提到的一点是基数的突然尖刺——也就是一个中等或更低基数的 metric，突然变成了高基数的 metric。这个变化会对你可观测性系统的性能产生很大影响，也会影响你的成本。

![可控基数与基数尖刺的对比：同一个 metric，只要某个维度引入海量取值，序列数就会从「可预测」变成「失控」。](/images/posts/grafana/859-what-are-cardinality-spikes-and-why-do-they-matter/01-healthy-vs-spike.svg)

上图对比了两种状态的差别。原文此处是一张活跃序列数随时间变化的折线图，其中曲线左侧有一段小幅下滑——可能是有人改了 relabeling 规则，丢掉了一个不相关的 label。但紧接着你会看到活跃序列数（active series）剧烈飙升。这里发生的情况可能是：有人引入了一个取值数量极多的 label，导致序列数（也就是你的基数）快速攀升。这意味着团队产生的监控数据比之前多得多——或者更可能的是，不小心产生得太多了。

那么这通常是怎么发生的？当你给代码做插桩、新增一个 metric 时，有时你会附上比实际需要更多的上下文。比如说，如果你用了 `user_id` 这个 label：

- user id 会成为该 metric 的一个 label。
- 由于 Prometheus 会为每一种 label 组合创建一条序列，只要用户量大，你就会被单个 metric 拖出大量序列。

你大概会想知道：到底多少条序列算「太多」？答案是要对序列总数量保持敏感性，而我们构建的[基数管理工具](https://grafana.com/docs/grafana-cloud/metrics-control-usage/control-prometheus-metrics-usage/cardinality-management/?pg=blog&plcmt=body-txt)可以帮助你做这些判断。

![一次基数尖刺的完整链路：埋点多带一个高基数 label → 序列数按组合膨胀 → 资源与账单同步上升 → 用限额或重标签把基数拉回可控区间。](/images/posts/grafana/859-what-are-cardinality-spikes-and-why-do-they-matter/02-spike-chain.svg)

上图的链路值得按顺序读一遍：起点几乎总在埋点侧，中间环节是 Prometheus 按 label 组合生成序列，终点才是你肉眼能感知到的现象（面板变慢、查询超时、账单变贵）。这也解释了为什么「治理」要放在链路的末端而不是前端——你通常是在症状出现之后，才回头去查是哪个 label 把基数撑爆的。

## 基数尖刺的代价

当高基数的 metric 被发送到你的可观测性系统时，你会开始占用过多资源，进而可能导致内存错误和系统崩溃。对于那些负责保证公司或应用正常运行的团队来说，这会是非常痛苦的体验。

基数尖刺不只对可观测性系统有负面影响，它还会推高你的开销。

在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中，Grafana Cloud Metrics 按 [Active Series（以及 DPM）](https://grafana.com/docs/grafana-cloud/fundamentals/active-series-and-dpm/?pg=blog&plcmt=body-txt)计费。一条序列在最近 15 到 30 分钟内仍有数据点写入，才算作 active。如果你遭遇了一次基数尖刺，使得发送的指标数量指数级增长，你的账单也会随之增长。所以把基数控制在合理范围内，也能带来实实在在的成本收益。

> 💡 **译注**：为什么是 15–30 分钟而不是「瞬时」？因为计费需要容忍抓取抖动和短暂的空窗，用一段滑动窗口来判定「这条序列还活着」。副作用是：一次持续十几分钟的尖刺就足以让这些序列计入账单，短暂并不等于免费。

## 了解更多

希望本文让你对基数的重要性有了整体认识。我们还有更多资源，帮助你更好地理解和管理自己技术栈中的基数。

关于 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=blog&plcmt=body-txt) 中基数分析配置与仪表盘的文档：[Grafana Enterprise Metrics: Cardinality overview](https://grafana.com/docs/metrics-enterprise/next/tenant-management/cardinality-analysis/?pg=what-are-cardinality-spikes-and-why-do-they-matter&plcmt=in-text)

关于如何在 Grafana Cloud 中使用基数管理仪表盘：[Analyzing metrics usage with cardinality management dashboards](https://grafana.com/docs/grafana-cloud/metrics-control-usage/control-prometheus-metrics-usage/cardinality-management/?pg=what-are-cardinality-spikes-and-why-do-they-matter&plcmt=in-text)

关于如何结合日志与指标来解决基数相关问题：[How to alert on high cardinality data with Grafana Loki](https://grafana.com/blog/2021/05/28/how-to-alert-on-high-cardinality-data-with-grafana-loki/?pg=what-are-cardinality-spikes-and-why-do-they-matter&plcmt=in-text)

关于如何使用 cortex-tools 找出未被使用的高基数指标：[How to quickly find unused metrics and get more value from Grafana Cloud](https://grafana.com/blog/2021/07/02/how-to-quickly-find-unused-metrics-and-get-more-value-from-grafana-cloud/?pg=what-are-cardinality-spikes-and-why-do-they-matter&plcmt=in-text)

---

## 总结

- **基数就是序列数**，而在 Prometheus 的数据模型里序列数由 label 组合决定，是乘法关系，不是加法关系——这是所有基数问题的根源。
- **尖刺的典型成因在埋点侧**：原文举的例子就是 `user_id`——一个「每个用户一个值」的字段被当成 label，metric 就从标准基数跳到高基数，而且通常是误加。
- **代价是双份的**：一份是系统稳定性（内存、查询耗时，极端情况 OOM 崩溃），另一份是真金白银（Grafana Cloud 按 Active Series 与 DPM 计费）。
- **判定窗口决定计费敏感度**：15–30 分钟内有数据点即算 active，所以短时尖刺照样计费，不能指望「抖一下就过去」。
- **治理手段**：从埋点侧减少高基数 label，用 relabeling 丢掉不需要的维度，用基数管理仪表盘定位是哪个 metric / label 在膨胀，必要时用 cortex-tools 找出根本没人查的指标。
- 一句话：基数不是配置细节，而是可观测性系统的成本结构与稳定性边界。
