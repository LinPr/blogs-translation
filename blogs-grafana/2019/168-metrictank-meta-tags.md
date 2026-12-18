# Metrictank 的 meta tags

> 原文标题：Metrictank meta tags
> 原文链接：https://grafana.com/blog/metrictank-meta-tags/
> 发布日期：2019-04-10

---

## 核心要点

- Metrictank 正在做 meta tags：把大量重复的标签（机房、操作系统、机组等）单独存一份，而不是给每条 series 都存一遍，避免索引体积、内存和磁盘被冗余标签撑爆。
- 典型量级来自 Bloomberg：单个 Metrictank 实例监控数万台主机、索引里有 400 万条 series；一万台主机各一千条指标，就意味着一百万条 series 共享同一个机房值。
- 概念上借自 Metrics 2.0：改变后会指向另一条 series 的标签是 intrinsic，改了仍然指向同一条 series 的标签是 extrinsic，meta tags 属于后者。
- 实现上给 meta tag 的 key/value 建一条 postings list 指向"metarecord"，查询先跑 meta postings list，再用其中的表达式去跑常规 postings list，最后做一步 enrichment 把 meta tag 当作普通标签返回给用户。
- 相比 Prometheus 的 series joining：用户不需要显式写 join，而且能给老 series 补打标签；v1 的一致性模型是最终一致，规则下发过程中查询结果会逐步变多。

## 导读

这篇是 Metrictank（Grafana Labs 的大规模 Graphite 方案）meta tags 特性的设计说明，回答的是"当同一批标签在百万条 series 上重复出现时，怎么存才不亏"。结论是：利用冗余本身，把这些标签从 series 身份里拆出来单独存，用查询时的一次解析步骤换回空间。读完你既能理解 intrinsic / extrinsic 这个区分为什么重要，也能看清它与 Prometheus series joining 的差别——尤其是"用户不需要知道自己做了 join"这一点，以及为此付出的一致性代价。

---

## 即将到来：为 Metrictank 提供无缝且省钱的 Meta Tags

我们为 [Metrictank](https://github.com/grafana/metrictank/)——我们的大规模 Graphite 方案——正在推进的主要项目之一，就是 meta tags 特性。这个项目去年启动，目标是几个月后发布。

很多人没意识到，[Graphite 支持标签](https://grafana.com/blog/2018/01/11/graphite-1.1-teaching-an-old-dog-new-tricks/)已经一年多了。Metrictank 的使命是提供一个更具扩展性的 Graphite 版本，所以引入 meta tags 是顺理成章的下一步。

meta tags 特性由 Bloomberg 赞助，它是 [Metrictank 规模最大的用户之一](https://grafana.com/blog/2018/06/28/evolution-of-telemetry-at-bloomberg/)，监控着数万台主机，每个 Metrictank 实例的索引里有 400 万条 series。

## 问题

Bloomberg 团队希望给指标打上大量标签——比如机房、主机操作系统或机组——以便按这些标签查询。

用 Bloomberg 遥测负责人 Stig Sorensen 的话说："目标是在 Grafana/Metrictank 里提供更好的过滤和 group by 能力，办法是能在核心标签之上追加额外的标签/元数据，并且这些标签在 Grafana 里用起来要和一等标签完全一样。"

但会有非常多的指标共享同一个标签值。如果你每台主机有一千条指标，一个机房有一千台主机，那就意味着有一百万条指标全都来自同一个机房。

而如果你要把这些标签加到每一条单独的指标上——比如给这一百万条指标都打上某个机房值——开销会非常大。

这些标签重复度太高，如果必须为每条单独的指标都存一份，索引体积会爆炸。我们会用掉太多内存和磁盘，最终还会拖慢速度。

## 解决方案

我们想到的办法是利用这种冗余：把这些标签单独存起来，用某种更聪明的关联方式。本质上，所有这些主机都自动"假装"自己带有这个额外的标签——比如说明自己在哪个机房。这样一来，你就可以给成千上万甚至上百万条指标加上一大堆不同标签，而不必逐条存储。

体验上它也应当是无缝的：作为最终用户，当你按操作系统、机组或机房查询所有指标时，完全不需要意识到后台在做这些腾挪。而当指标返回给你时，你会看到与它关联的所有标签，无论这些标签是存在指标自身里还是作为 meta tag 存在。用户体验完全一样。

## Extrinsic 与 Intrinsic

理解 meta tags 的另一种方式，是借用 [Metrics 2.0](http://metrics20.org/) 里的一些想法。有些标签是内在于指标身份的：如果你改掉它们，你指的就是另一条指标了。但另一些标签并不属于指标身份，改掉它们，你看到的仍然是同一条指标。这类标签称为 extrinsic。

Metrictank 的常规标签是 intrinsic，而 meta tags 是 extrinsic，因为它们与指标身份并不紧耦合。你可以改动它们，但你处理的仍是同一批指标。

## 与 [Prometheus](https://grafana.com/oss/prometheus/) series joining 的对比

meta tags 的功能，与 Prometheus 里通过 series joining 能达到的效果类似。要在 Prometheus 里加标签，你必须让单独的 series 来声明这些额外标签。举例来说，你会有一条带 host 值的 series，然后另有一条为该主机打上某个机房和操作系统的 series。

查询数据时，你得写出"我要在只带 host 标签的指标与另一条带相同 host 标签的元数据 series 之间做 join"，然后通过 series join 把这些额外标签拉进来。

而我们的特性提供了更透明的方案，让这些标签在过滤、分组、自动补全等方面用起来就像原生标签一样。与 Prometheus 的 series joining 不同，用户不需要做任何显式的操作。此外，用 Prometheus 时你没法回填这些外部标签；用 Metrictank 的 meta tags，你可以给老 series 补加新标签。

## 实现

我们目前的标签索引相当标准：用 postings list 把标签 key/value 关联到指标元数据。查询求值的做法是按代价（cardinality）给各个查询组件排序，再以某种并行度把它们当作流水线执行。

在 meta tags 项目里，我们新增了另一组 postings list，把 meta tag 的 key/value 关联到"metarecord"。一条 meta record 定义了应当追加哪些标签（meta tags），以及作用于哪个查询表达式。这样，命中 meta tag 的查询模式可以复用同一套查询执行系统，只是多一个步骤。（先在 meta tag 的 postings list 上执行查询，再拿它对应的标签查询——连同剩余作用在常规标签上的查询组件——去常规 postings list 上解析指标元数据。）

![带 meta tag 的查询求值多了一步：先在 meta postings list 上解析出 metarecord，再用它给出的标签表达式回到常规 postings list 解析指标，最后把 meta tag 当作普通标签补进返回结果。](/images/posts/grafana/168-metrictank-meta-tags/01-flow.svg)

至于如何以无缝的方式返回数据，我们做了一步"enrichment"：把 meta tags 当作常规标签加到返回的 series 上，让用户察觉不到差别。这部分很可能还会配一个缓存，用来加速对高频查询 series 的 enrichment。

所有 meta tag 操作都基于 API，因此你可以通过向集群任意节点发一次 API 调用，来添加、删除、管理和更新所有关联（该节点再传播到其他节点），规则也会被安全地持久化。

[设计文档](https://docs.google.com/document/d/1Kk3QYd3X1yIEUcRFigEjdx23dgZMEH2lM4pmka9oAcc/edit#heading=h.4h32hax3yfmx)覆盖了各种有意思的边界情况与设计约束。我尤其感兴趣的一点，是如何在整个 Metrictank 集群里让 meta tag 规则的更新生效。我们权衡了各种一致性取舍，最终决定至少在 v1 里，一个宽松的、最终一致的模型就够用了。举个例子：如果你有一千台主机、每台一千条 series，然后加一条规则说"这一千台主机都属于这个机房"，其含义是：当这条规则正在应用时，你按这个机房去查，并不会一次看到这一百万条 series；随着标签关联在集群里逐步部署，你会逐渐拿到越来越多的结果。如果有需要，这个模型以后可以再改。

更多细节可以看 [GitHub 上的讨论](https://github.com/grafana/metrictank/issues/660)或[设计文档](https://docs.google.com/document/d/1Kk3QYd3X1yIEUcRFigEjdx23dgZMEH2lM4pmka9oAcc/edit#heading=h.4h32hax3yfmx)。

## 结果

meta tags 将成为 Metrictank 里一个无缝且强大的特性。它是"用极低成本为海量 series 补上冗余标签"的下一步，成本相比传统标签只是零头，而且可以用方便的 API 管理关联，不必去改指标的产生端。它们会和常规标签无缝共存。已经有好几个客户提出过类似需求，我们很高兴能在 Bloomberg 朋友的帮助下把它带给 Metrictank。

> 💡 **译注**：为什么"把标签单独存"能省，而"存一份映射"不会同样贵？关键在于标签值的重复是高度结构化的：同一机房的一百万条 series 共享同一个值，这个值只需要在一处出现，其余地方只留一条指向它的引用。传统做法是把 `dc=us-east-1` 写进每一条 series 的标签集合里，索引里就多出一百万份同样的字符串与倒排项；meta tags 则把"哪些 series 属于 us-east-1"变成一条规则（metarecord），索引里只多一条规则和它的 postings list。代价从 O(series 数 × 标签数) 降到 O(规则数)，所以省下来的不是常数因子，而是随量级增长的量。

## 总结

- intrinsic / extrinsic 这个区分是整套设计的立足点：只有承认"有些标签不属于指标身份"，才可能把它们从每条 series 里抽出来集中存储，而不改变查询语义。
- 省下来的量与重复度成正比。Bloomberg 这种"一万台主机共享一个机房值"的结构收益最大；如果你的标签本来就每条系列都不一样，meta tags 意义不大。
- 与 Prometheus series joining 的核心差别有两条：用户不必显式写 join（透明），以及能给已存在的旧 series 回填标签（可追溯）。这两点决定了它能不能在已有数据上直接落地。
- 代价落在查询路径上：多一次 postings list 解析和一步 enrichment，所以作者提到要给 enrichment 配缓存。规则写得越泛，这一步带来的膨胀越大。
- v1 选择最终一致是明确的取舍：规则下发期间，按该标签查询只会返回部分结果。做容量规划或告警时要意识到这个窗口，别把"结果变少"误判成"指标消失"。
