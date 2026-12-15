# RunReveal 正在用 ClickHouse 打造「快得离谱」的安全数据平台

> 原文标题：RunReveal Is Building The Ridiculously Fast Security Data Platform On ClickHouse
> 原文链接：https://clickhouse.com/blog/runreveal-is-building-the-ridiculously-fast-security-data-platform-on-clickhouse
> 发布日期：2023-11-06

---

## 核心要点

- 作者 Alan Braithwaite 在 Cloudflare 数据团队时试过 Flink、Spark、Druid、Storm、HBase 等一堆方案，最初对 ClickHouse 高度怀疑，结论是自己「错了」。
- 他原本担心 Cloudflare 自研之外的东西扛不住规模，最终判断 ClickHouse 会成为 OLAP 应用的事实标准数据库。
- RunReveal 用 ClickHouse 做安全数据的检测、响应与调查平台，核心卖点是「查询快到不用先算这次查询要花多少钱」。
- 作者在 Segment 把 ClickHouse 上 Kubernetes 时踩到副本内部 DNS 缓存相关的 bug（issue #5287），ClickHouse 团队定位并修复得很快。
- 早期 ClickHouse 是为直连 SSD 的裸金属设计的，对 blob storage 的支持是后来才补上的——这解释了它与云上部署模式的适配过程。
- RunReveal 选择了 ClickHouse Cloud：省掉运维开销，同时保留物化视图等能力，并把它当作支撑 AI/ML 应用的底座。

## 导读

这是一篇来自 RunReveal 创始人 Alan Braithwaite 的客户视角文章，回答的问题不是「ClickHouse 怎么用」，而是「一个从 Cloudflare 到 Segment 一路把 ClickHouse 用过来的人，为什么最后把它做成了产品的地基」。文章从最初的怀疑讲起，经过 LSM Tree 与「自底向上」设计这两个技术解释，再到在 Kubernetes 上部署踩坑、以及物化视图带来的产品差异化。读完你能理解安全数据平台这类「大量日志 + 快速检索」场景为什么天然适合列式数据库，以及选型时真正起作用的往往不是 benchmark，而是运维成本和查询成本的确定性。

---

我第一次读到 ClickHouse 时，是高度怀疑的。当时我在 Cloudflare 的数据团队，为 HTTP 分析找一个更好的聚合方案，已经试过许多分布式数据库和流处理框架。

ClickHouse 在 2016 年出现，承诺高写入吞吐和快速聚合，同时（相对而言）还比较容易运维。在试过 Flink、Spark、Druid、Storm、HBase 等等之后，我严重怀疑任何不是 Cloudflare 自研的东西能否扛住我们需要的规模。

我错了。

对 ClickHouse 了解得越多，我越确信它会成为 OLAP 应用的事实标准数据库。因为 ClickHouse 的作者是用「自底向上」的方式设计这个数据库的，他们能够自由选择数据结构和算法，把现代硬件的潜力吃满。

在 [RunReveal](https://runreveal.com/)，我们用 ClickHouse 构建一个面向各种成熟度安全团队的最快平台，用来检测、响应和调查安全事件。更进一步，因为它的速度和效率，团队可以放开手探索自己的基础设施，而不必额外操心「这条查询要花我多少钱」。Evan 和我本人就有过几次不小心跑出几千美元 Athena 账单的经历，我们不太希望别人再经历一遍。

> 对 ClickHouse 了解得越多，我越确信它会成为 OLAP 应用的事实标准数据库。

相关视频：[ClickHouse 与 RunReveal 的对谈](https://www.youtube.com/watch?v=N2z_a9GnACA)

## 是什么让 ClickHouse 起飞？

日志结构合并树（Log Structured Merge Tree，LSM Tree）由 Patrick O'Neil 于 1991 年发明，是为 ClickHouse 提供速度的基础存储数据结构。许多在 ClickHouse 之前就存在的知名数据库都用了 LSM Tree，比如 [Bigtable](https://en.wikipedia.org/wiki/Bigtable)、[HBase](https://en.wikipedia.org/wiki/HBase)、[LevelDB](https://en.wikipedia.org/wiki/LevelDB)、[Apache Cassandra](https://en.wikipedia.org/wiki/Apache_Cassandra) 和 [InfluxDB](https://en.wikipedia.org/wiki/InfluxDB)。不过，这些数据库没有一个像 ClickHouse 这样容易上手和使用。

> 💡 **译注**：这里作者的说法并不准确，值得澄清一下，因为选型时这一点很关键。ClickHouse 的主力存储引擎是 MergeTree 家族，不是 LSM Tree：写入时按分区键排序后直接落成不可变的 part 文件，后台再定期合并（merge），查询时靠主键稀疏索引 + 跳数索引跳过大量 granule。LSM Tree 的典型形态是内存 memtable + 分层 SSTable + 逐层 compaction，读放大和写放大模型与 MergeTree 并不相同。作者想表达的「不可变文件 + 后台合并」这层直觉是对的，但把 ClickHouse 归到 LSM 名下会引起误解——尤其当你打算按 LSM 的调优经验（比如 compaction 策略）去推断 MergeTree 的行为时，会得到错误结论。

因为 ClickHouse 是用[自底向上的方式](https://presentations.clickhouse.com/bdtc_2019)设计的，它还集成了许多充分利用硬件的优化，比如大量使用 SIMD 指令、确保数据结构对 CPU 缓存友好、用专门为大规模数据处理这一独特问题打造的算法。

![RunReveal1.png](https://clickhouse.com/uploads/Run_Reveal1_c58b4427fd.png)

差别全在「包装」上。ClickHouse 免费上手极其简单：下载就是一个单一二进制或者一个 Docker 镜像。他们优先考虑的是让有关系型/SQL 数据库经验的人感到熟悉，所以相对于现有的 NoSQL/大数据数据库，学习曲线被大幅削平。Bigtable 和 HBase 都有 SQL 接口，但 Bigtable 当然是闭源的，而 HBase 运维起来一团乱麻。

## 我使用 ClickHouse 的经历

我是在 Cloudflare 用 ClickHouse 时看到它的威力的。Cloudflare 是 _非常_ 早期的采用者，几乎在它第一次开源发布时就拿过来试驾了。Cloudflare 在裸金属上跑 ClickHouse，这很合适，因为 ClickHouse 最初就是为运行在直连 SSD 的主机上而设计的。直到后来，他们才开始集成对 blob storage 的支持。

在 Segment，我们有一个用 ClickHouse 的理想场景：为 Segment 的 Protocols 产品构建指标与分析，追踪规则调用、校验失败和转换结果随时间的计数，帮客户更好地理解他们数据的流动。

不过在 Segment 落地 ClickHouse [并不容易](https://www.youtube.com/watch?v=kuDvPz3xLCI)。当时还没有现成的云产品可用。Segment 正在迁往 Kubernetes，而我想把 ClickHouse 部署在 Kubernetes 上，因为 PersistentVolumeClaim 这层抽象能让我们很方便地把存储就近放到本地 SSD 上，用的是 AWS 当时新出的 i3en 实例——带临时性直连 NVMe 盘。如果你还没研究过这个实例类型，它性价比非常高。我强烈推荐在需要快速直连盘的部署里用它。

![RunReveal2.png](https://clickhouse.com/uploads/RunReveal2_70cc7b3c3b.png)

于是项目获批之后，我就动手把 ClickHouse 部署到 Kubernetes 上。虽然我不是第一个这么做的人，但把 ClickHouse 部署在带临时 IP 地址的节点上的案例肯定不多，因为我很快就撞上了 ClickHouse 一个与[副本内部 DNS 缓存](https://github.com/ClickHouse/ClickHouse/issues/5287)相关的 bug。

ClickHouse 团队非常给力、响应很快。在我找到并说明了根因之后，他们迅速定位并修复了这个问题。即便有时感觉有点混乱，他们把项目管理得很好。对一个如此庞大且有野心的项目来说，他们的推进速度快得惊人，而在我个人的经验里，稳定版本很少引发问题或回归。

## ClickHouse + RunReveal = ❤️

ClickHouse 真正让它从竞争中脱颖而出的一大特征，是它的物化视图（materialized view）。和 postgres 里的物化视图类似，ClickHouse 也会把视图查询的结果持久化下来，以此来优化那些能适配任意分析或报表应用的读取。

在 RunReveal，我们存储的是日志数据，这正是 ClickHouse 的完美用例。我们最初确实探索过 ClickHouse 的替代品，但考虑到我对这个数据库已经熟悉，而且他们刚刚推出了 ClickHouse Cloud 服务，答案就变得相当明显了。我们没有运维开销，同时还能享受他们构建的所有优秀特性带来的收益。更进一步，ClickHouse 正在迅速成为一个支撑 AI/ML 应用的优秀基础层，我们完全打算用上这一点。

[RunReveal](https://runreveal.com/) 是一个快得离谱的安全数据平台，用于威胁检测与调查，易于使用，部署模式灵活，能为各种成熟度的公司带来即时价值。如果你的安全组织需要快速检索大量日志，欢迎联系我们（contact@runreveal.com），我们会帮你把安全数据变成可执行的洞察。

相关视频：[RunReveal 产品演示](https://www.youtube.com/watch?v=rVZ9JnbzHTQ)

> 想进一步了解 ClickHouse 如何帮你在提升性能与可扩展性的同时降低成本，[免费试用 ClickHouse Cloud 30 天](https://auth.clickhouse.cloud/u/signup/)。

---

## 总结

- **受过伤的人才会看重查询成本的确定性**：作者强调的不是「快」，而是「快到不用先评估这条查询贵不贵」。对安全调查这类探索性、交互式检索场景，成本可预测性比峰值性能更能决定产品形态。
- **技术解释要核对，别照抄**：原文把 ClickHouse 的速度归因于 LSM Tree，实际上 MergeTree 家族才是主力引擎。客户证言里的架构描述不能当作调优依据，遇到这类归因最好回到官方文档确认。
- **运维负担是选型的分水岭**：作者列出的对比对象（Bigtable、HBase）技术上并非不强，输在「闭源」和「运维一团乱麻」。评价一个 OLAP 系统时，把它放到具体团队的运维能力里看，往往比跑 benchmark 更能预测成败。
- **生态成熟度决定落地速度**：早期在 Kubernetes 上部署 ClickHouse 会遇到副本内部 DNS 缓存这类 bug，需要直接和内核团队打交道；而 ClickHouse Cloud 把这个阶段彻底省掉了。同一套技术，自建与托管的选择本质上是「用工程师时间换钱」。
- **落地边界要认清**：这套方案成立的前提是「大量日志 + 需要快速聚合检索 + 可接受最终一致的物化视图结果」。如果业务要求强事务、频繁点更新或复杂多表 join，列式 + 不可变 part 的模型就不是最优解。
