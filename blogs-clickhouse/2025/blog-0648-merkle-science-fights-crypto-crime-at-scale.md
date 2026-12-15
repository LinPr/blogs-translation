# Merkle Science 如何用 ClickHouse Cloud 大规模打击加密货币犯罪

> 原文标题：How Merkle Science fights crypto crime at scale with ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/merkle-science-fights-crypto-crime-at-scale
> 发布日期：2025-11-13

---

## 核心要点

- Merkle Science 每周摄入约 **1.5 TB** 数据、执行 **1800 万+** 次查询，压缩后数据量约 **130 TB**；迁移到 ClickHouse Cloud 后这套负载无需自行运维。
- 自建时代：**4 个 ClickHouse 集群 + 3 个 ZooKeeper 节点 + 7 台虚拟机**，小团队维护成本近乎全职，新增一条链（数 TB 数据）就会让成本跳涨。
- 迁移发生在 **2024 年 3 月**，托管后 CPU 扩容只需在 UI 里点几下；团队估计即使明年数据量涨 **4–5 倍**也不必担心架构。
- 数据导入从「5 TB 需要 20+ 工程师小时」降到 **6–7 小时**，提速三倍以上，且不再需要人工盯守。
- 关键踩坑是照搬自建时代的做法：手动给 distributed 表加 sharding 反而让性能变差，移除后交给 ClickHouse Cloud 管理分区才恢复。
- 预聚合表上的后台 merge 曾出现延迟、影响查询新鲜度，通过与官方支持团队及文档协作解决。

## 导读

这是一篇客户案例，回答的问题是：一支精益团队在自建 ClickHouse 跑得动、但运维吃光人力时，把集群交出去能换回什么。答案不只是省钱，而是导入时间从「工程师小时」变成「小时」、扩容从「一次项目」变成「几次点击」、以及敢让数据量涨 4–5 倍的底气。文中还记录了一处反直觉的迁移教训——照搬自建时代的 sharding 反而拖慢性能，读完能避开一个常见的上云误区。

---

阻止加密货币犯罪，起点是看见全貌。[Merkle Science](https://www.merklescience.com/) 的哲学正是如此：这是一个由 AI 驱动的区块链分析与预测性风险平台，帮助监管机构、执法部门、金融机构和加密企业检测、追踪并阻止 Web3 生态中的非法活动。

随着区块链采用加速，链上数据的规模与复杂度都达到了前所未有的水平。每周，Merkle Science 摄入约 1.5 TB 数据，执行超过 1800 万次查询。从交易监控、钱包归属识别，到跨链取证与全生态威胁检测，他们能否扩展、能否跑得快、能否实时暴露风险，都取决于底层数据基础设施是否合手。

"Merkle Science 的很多数据就放在 ClickHouse 里，"Merkle Science 首席数据工程师 Akshay Gupta 说，"它是我们架构中非常核心的一块。"

我们与 Akshay 和高级数据工程师 Priyanshu Sehgal 聊了聊：迁移到 [ClickHouse Cloud](https://clickhouse.com/cloud) 如何让团队跑得更快、扩得更轻松，并把精力集中在那些帮客户领先于不断演化的威胁的功能上。

## 管理基础设施的痛苦

2021 年 Akshay 加入 Merkle Science 时，公司已经在自建 ClickHouse。吸引他们的是它"介于 OLAP 与 OLTP 之间的混合数据库"定位——既能做点查，也能承担大规模聚合。

"ClickHouse 的延迟和性能一直很好，"他补充道，"它踩在一个甜点上，意味着我们不必维护两套数据库。"

但这套设置虽然性能一流，也带来了包袱。最初的一个集群膨胀成 4 个 ClickHouse 集群、3 个 ZooKeeper 节点和 7 台虚拟机。对一支小团队来说，把这些全部维持运转几乎是一份全职工作。

![Merkle Science User Story Issue 1200 (2).png](https://clickhouse.com/uploads/Merkle_Science_User_Story_Issue_1200_2_3ee70ec7af.png)
*图示为 Merkle Science 自建 ClickHouse 的架构*

"基础设施焦虑一直存在，"Akshay 说，"作为一家创业公司和一支精简团队，我们更希望把精力放在做功能上，而不是对付基础设施。"

即使有了自动化，他们花在管理集群和收拾 ZooKeeper 上的时间仍多于写代码。存储成本也是一根常绷着的弦。"如果我想加一条新链——比如多出几 TB 数据——成本就会跳上去，"Akshay 说。扩容也不轻松："技术上能做到，但很痛苦，而且太费人力。"

到 2023 年，他们准备变了。ClickHouse 依然是对的工具，但他们需要一个不会拖慢自己的版本。所幸，这个理想的托管服务[刚刚上市](https://clickhouse.com/blog/building-clickhouse-cloud-from-scratch-in-a-year)，并承诺了更轻松的旅程。

## 顺利驶向云端

2024 年 3 月，团队迁移到 [ClickHouse Cloud](https://clickhouse.com/cloud)。托管服务的好处很清楚——少花时间管基础设施，多花时间做功能——但 Akshay 承认自己起初是有疑虑的。"我以为既然底层是 S3，性能会打折扣，"他说，"但完全不是这样。"

从第一天起，系统就感觉快而灵敏，也没有他们习惯的那套运维负担。"现在如果我想加 CPU 或者做其他调整，在 ClickHouse Cloud 的 UI 里点几下就行，"Akshay 说。

和任何迁移一样，这次也有学习曲线。自建环境里的一些做法——比如手动给 [distributed 表](https://clickhouse.com/docs/engines/table-engines/special/distributed)做分片——在云上没有按预期工作。"我们一开始加了分片，性能并不好，"Priyanshu 说，"但把它去掉、让 ClickHouse Cloud 在后台管理[分区](https://clickhouse.com/docs/observability/managing-data)之后，情况好了很多。"

他们还在预聚合表上遇到过[后台 merge](https://clickhouse.com/docs/merges) 的一些延迟，影响了查询的新鲜度。但在 ClickHouse 支持团队与文档的帮助下，团队很快适应了。"这些问题我们可以在运行中顺手解决，"Priyanshu 说。

"对我们来说整个过程非常顺畅，"Akshay 补充道。在自建管理了多年之后，团队终于能安心于「基础设施有人管」。

## 把时间还给真正重要的事

在 2025 年 10 月的 Open House Bangalore 路演上，他们分享了这次成功迁移的历程：迁到 ClickHouse Cloud 之后，Merkle Science 在性能、稳定性和开发效率上都有大幅提升。

<iframe width="768" height="432" src="https://www.youtube.com/embed/FgRHSc9Xmls?si=IHuWBw_KMbYzSRJQ" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

Priyanshu 特别强调数据摄入是一项大胜利。在自建时期，团队只能一个文件一个文件地导入 CSV 或 Parquet，导入 5 TB 数据可能要花掉 20 个以上工程师小时。现在依靠 ClickHouse Cloud 的 S3 支撑架构，同样的任务 6 到 7 小时就能完成——快了三倍以上，而且几乎不需要人盯着。

"我们不再需要员工守着数据导入过程了，"Priyanshu 说，"这是很大的效率提升，因为那些时间可以用在更有价值的事上。"

Akshay 也认同，并指出团队的效率提升带动了整体开发速度。"我们交付东西快得多得多，因为我们不必操心会不会崩、基础设施会不会撑不住，"他说。

ClickHouse Cloud 也让测试和部署新功能更容易。"以前我们得找 DevOps 团队开一套 dev 环境再去测，"Priyanshu 说，"现在拉起 dev 环境很容易，准备好就上生产。"

Akshay 还把 UI 列为加分项，它让监控变得简单。"UI 非常非常整洁，"他说，"我可以按用户搜索、查看 P99、看到性能瓶颈在哪、立刻调试问题。这对我们是个巨大巨大的提升。"

他们还体会到 [materialized views](https://clickhouse.com/docs/materialized-views) 的后台 merge 更顺、[备份更简单](https://clickhouse.com/docs/cloud/manage/backups)、[MergeTree 表](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree)更好打理——这些以前需要大量手动投入的事，现在在云上轻松完成。

## 无上限地创新

基础设施从手上卸下之后，Merkle Science 团队可以全职投入构建与创新。他们不再担心集群会不会撑不住、任务会不会失败，而是把这份精力用来解决客户的问题。"ClickHouse 是我们的首选工具，因为我们了解它的能力，也知道该怎么发挥它，"Akshay 说。

这份信心很有价值。切换到 ClickHouse Cloud 之后，Merkle Science 的数据规模已增长到约 130 TB 压缩数据，每周新增 1.5 TB。他们每周已经在跑超过 1800 万次查询，Akshay 补充说："这个数字只会继续涨，因为我们在加越来越多依赖 ClickHouse 的功能。"

随着区块链采用持续升温，Akshay 知道团队已经准备好了。"哪怕明年数据量涨 4 倍、5 倍，我们真的不用操心。我们架构对了、技术栈对了，最终平台也对了。"

> 💡 **译注**：案例里最值得记的一点是「手动 sharding 反而更慢」。自建 ClickHouse 时，分片是提升并行度的必需手段；但 ClickHouse Cloud 的存算分离架构已经替你处理了数据分布与分区，再叠加一层应用侧手工分片，等于让查询先跨分片聚合一次、再走平台自身的并行，路径变长、延迟变高。上云时把「为了绕过某个瓶颈而加的补丁」逐条重新验证，比整体平移更省事。

---

## 总结

- **迁移的收益主要是人力，不是单价**：4 个集群、3 个 ZooKeeper 节点、7 台 VM 带来的不只是账单，还有一支小团队被运维吃掉的产能；真正被买回来的是「写功能的工程师小时」。
- **「S3 支撑会变慢」是常见误判**：Akshay 的顾虑代表了很多人对存算分离的第一反应，但托管层的缓存与本地盘调度让实际体感从第一天起就很快。
- **不要照搬自建时代的补丁**：手动 sharding 是自建时代为绕开单机瓶颈做的补偿，在托管平台上是重复劳动甚至负优化，移交给平台管理分区后性能才恢复。
- **后台 merge 会直接影响查询新鲜度**：预聚合表上 merge 落后时，读者看到的是旧聚合结果；在写量与聚合并存的可观测场景里，这块值得单独监控。
- **适用边界**：这套结论成立的前提是团队愿意接受平台侧的分区与 merge 策略。若业务必须对 compaction 节奏、分片布局做像素级控制，托管会先带来约束再带来便利。
- **一句话**：把 ZooKeeper 和集群扩容从日程表上删掉之后，一支精益团队才能真正把「每周 1.5 TB、每周 1800 万次查询」变成增长曲线而不是负担。
