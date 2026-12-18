# 即将到来：为 Metrictank 提供无缝且低成本的 meta tags

> 原文标题：Coming Soon: Seamless and Cost-Effective Meta Tags for Metrictank
> 原文链接：https://grafana.com/blog/coming-soon-seamless-and-cost-effective-meta-tags-for-metrictank/
> 发布日期：2019-07-17

---

## 核心要点

- Metrictank（Grafana Labs 的大规模 Graphite 方案）正在做 meta tags 特性，去年立项，目标是在几个月内发布，由 Bloomberg 赞助。
- 要解决的问题是冗余：一个机房标签覆盖「1000 台主机 × 每台 1000 个指标 = 100 万条 series」，逐条存标签会撑爆索引、吃光 RAM 与磁盘并拖慢查询。
- 解法是把这类标签单独存储，用规则关联到指标，查询时透明地「补」成普通标签；用户不会感知到后台发生了什么。
- 概念上借用 Metrics 2.0 的区分：描述指标身份的标签是 intrinsic（Metrictank 的常规 tag），不描述身份的是 extrinsic（meta tag）。
- 相比 Prometheus 的 series joining，meta tags 不需要用户显式写 join，而且能给**旧的** series 补加标签——这是 Prometheus 做不到的。
- v1 在集群内的一致性上选择了放宽的最终一致模型：规则下发过程中，查询会陆续看到更多结果，而不是一次性全出现。

## 导读

2019 年，Metrictank 要回答一个很实际的问题：当十万台主机、上千万条 series 共享同一个「机房」「操作系统」标签时，标签该存在哪？传统做法是每条 series 都存一份，成本按 series 数线性膨胀。这篇官方博文介绍了 meta tags——把这些高冗余标签从 series 身份里剥离出来、单独存储、按规则关联的方案，以及它的实现路线与一致性取舍。读完你能理解 intrinsic/extrinsic 的划分为什么是关键、它和 Prometheus series joining 的差别在哪，以及为什么 v1 敢用最终一致。

---

我们正在为 [Metrictank](https://github.com/grafana/metrictank/)——我们的大规模 Graphite 方案——推进的重点项目之一，就是 meta tags 特性。它去年启动，目标是在几个月后发布。

很多人没有意识到，[Graphite 支持标签](https://grafana.com/blog/2018/01/11/graphite-1.1-teaching-an-old-dog-new-tricks/)已经一年多了。Metrictank 的使命是提供一个更可扩展的 Graphite 版本，所以引入 meta tags 是合乎逻辑的下一步。

meta tags 特性由 Bloomberg 赞助，它是 [Metrictank 规模最大的用户之一](https://grafana.com/blog/2018/06/28/evolution-of-telemetry-at-bloomberg/)，有数万台主机被监控，每个 Metrictank 实例的索引里有 400 万条 series。

## 问题

*（图：大规模基础设施）*

Bloomberg 团队希望能给自己的指标加上大量标签——比如数据中心、主机操作系统或 unit——以便按这些维度查询。

正如 Bloomberg 遥测负责人 Stig Sorensen 所说：「目标是在 Grafana/Metrictank 里提供更好的过滤与 group by 能力，做法是用额外的标签/元数据来增强核心标签，而这些标签在 Grafana 里应当表现得和任何一等公民标签一样。」

但会有非常多的指标共享同一个标签值。如果你每台主机有一千个指标，一个数据中心里有一千台主机，那就意味着有一百万个指标都来自同一个数据中心。

而如果你要把这些标签加到每一条指标上——比如给这一百万条指标都打上某个特定的数据中心值——开销会非常大。

这些标签的冗余度太高了，如果必须为每一条指标单独存储它们，索引体积就会膨胀。我们会用掉过多的 RAM 与磁盘空间，最终还会拖慢整体速度。

![meta tags 的核心是把「存一百万份同样的值」换成「存一份值加一条关联规则」，索引体积的增长于是从跟 series 数成正比，变成跟规则数成正比。](/images/posts/grafana/225-coming-soon-seamless-and-cost-effective-meta-tags-for-metrictank/01-compare.svg)

## 解法

我们的想法是利用这种冗余：把这些标签单独存储，并配上某种更聪明的关联方式。本质上，所有这些主机会自动「声称」自己拥有这个额外标签，比如说它位于哪个数据中心。这样，你就能给成千上万的指标加上一堆不同的标签，而不必逐条存储。

它还应该是一种无缝体验：作为最终用户，你在按操作系统、unit 或数据中心查询自己的所有指标时，甚至不需要意识到后台在做这些腾挪。而当指标返回给你时，你会看到与之关联的所有标签，无论这些标签是和指标本身存在一起的，还是以 meta tag 形式存在的——用户体验完全一样。

## Extrinsic 与 Intrinsic

理解 meta tags 的另一种方式，是借用 [Metrics 2.0](http://metrics20.org/) 里的一些想法。有些标签是内在于指标身份的：一旦改变它们，你指的就是另一个指标了。但另一些标签并不属于指标身份的一部分，改变它们之后，你看到的仍然可以是同一个指标。这类标签被称为 extrinsic。

Metrictank 的常规标签是 intrinsic，而 meta tags 是 extrinsic——因为它们与指标身份并非紧耦合。你可以改它们，但你处理的仍是同一批指标。

> 💡 **译注**：这个区分决定了存储位置。intrinsic 标签参与「这个指标是谁」的定义，所以必须进 series 的指纹（fingerprint），变更就意味着写入一条新 series；extrinsic 标签只参与「怎么筛选、怎么分组」，可以放在别处、按规则解析，因此一份值可以服务上百万条 series。换句话说，判定标准不是标签重要不重要，而是**删掉它之后这条 series 还是不是同一条 series**。

## 与 [Prometheus](https://grafana.com/oss/prometheus/) series joining 的对比

meta tags 的功能，与 Prometheus 里通过 series joining 能达到的效果有可比性。要在 Prometheus 里加标签，你必须另外有一个 series 来声明这些额外标签。举例来说，你会有一条带 host 值的 series，然后另有一条 series 专门给这台主机打上某个数据中心和操作系统的标签。

查询数据时，你得写出「我要在只带 host 标签的指标，和另一条带相同 host 标签的元数据 series 之间做一次 join」，然后通过 series join 把这些额外标签拉进来。

而我们的特性提供了更透明的方案，让这些标签用起来像是原生标签——用于过滤、分组、自动补全等等。与 Prometheus 的 series joining 不同，用户不需要做任何显式操作。此外，在 Prometheus 里你无法回填外部标签；而用 Metrictank 的 meta tags，你可以给旧 series 加上新标签。

## 实现

我们目前的标签索引相当标准，用 postings list 把标签的 key/value 关联到指标元数据。查询求值时，会按代价（cardinality）给各个查询组件排序，然后以流水线方式执行，并带有一定程度的并行。

在 meta tags 项目里，我们增加了 postings list，用来把 meta tag 的 key/value 关联到「metarecord」——一条 meta record 定义了应当加上哪些（meta）标签，以及针对哪个查询表达式。这样一来，命中 meta tags 的查询模式可以复用同一套查询执行系统，只是多了一个步骤：先在 meta tags 的 postings list 上执行查询，再在常规 postings list 上执行它对应的标签查询，以及剩余的查询组件，从而解析出指标元数据。

至于如何无缝地返回数据，我们有一个「enrichment」（增强）步骤：把 meta tags 作为常规标签加到返回的 series 上，从而对用户透明。这一部分很可能会配一个缓存，用来加速那些被频繁查询的 series 的 enrichment。

所有 meta tag 操作都基于 API，因此你可以通过向集群中任意节点发起一次 API 调用，来添加、删除、管理和更新所有关联（该节点会把变更传播到其他节点），规则也会被安全地持久化。

[设计文档](https://docs.google.com/document/d/1Kk3QYd3X1yIEUcRFigEjdx23dgZMEH2lM4pmka9oAcc/edit#heading=h.4h32hax3yfmx)涵盖了各种有趣的边界情况与设计约束。我觉得特别有意思的一点是：如何在 Metrictank 集群范围内让 meta tag 规则的更新生效。我们权衡了多种一致性取舍，最终决定至少对 v1 来说，一个放宽的、最终一致的模型就足够了。

举个例子：如果你有一千台主机、每台一千条 series，然后你加一条规则说「这一千台主机都属于这个数据中心」，这意味着当这条规则被应用、你去查询那个数据中心时，你并不会一次性看到这一百万条 series。随着标签关联在集群中逐步铺开，你会逐步看到越来越多的结果。如果以后有需要，我们可以再重新审视这个模型。

更多细节可以看 [GitHub 上的讨论](https://github.com/grafana/metrictank/issues/660)或[设计文档](https://docs.google.com/document/d/1Kk3QYd3X1yIEUcRFigEjdx23dgZMEH2lM4pmka9oAcc/edit#heading=h.4h32hax3yfmx)。

![命中 meta tag 的查询并不走一条新的执行路径：它先在 meta tags 的 postings list 上解析出规则，再回到常规 postings list 解析指标元数据，最后在返回前把 meta 标签补成普通标签，对用户透明。](/images/posts/grafana/225-coming-soon-seamless-and-cost-effective-meta-tags-for-metrictank/02-flow.svg)

## 结论

meta tags 将成为 Metrictank 一个无缝且强大的特性。它是「用可扩展的方式给海量 series 补充冗余标签」的下一步，但成本只是传统标签的一小部分，并且用的是便捷的 API 来管理关联，而不必去改动指标的写入源。它们会与常规标签无缝共存。已经有若干客户提出过这类需求，我们很高兴能在 Bloomberg 朋友的帮助下把它带给 Metrictank。

## 总结

- 判断标准很简单：改了这个标签还看不看同一条 series——不看就是 intrinsic，还看就是 extrinsic，extrinsic 才适合做成 meta tag。
- 收益来自冗余折叠：标签值只存一份加一条规则，索引增长从跟 series 数走变成跟规则数走。
- 相比 Prometheus series joining，用户不需要写显式 join，而且能给历史 series 回填标签。
- v1 是最终一致：规则下发期间查询结果会逐渐变多，做容量评估或验收时不要用「加完规则立刻查全量」来判定失败。
- enrichment 步骤会成为查询热路径上的额外成本，官方计划用缓存兜住高频 series。
