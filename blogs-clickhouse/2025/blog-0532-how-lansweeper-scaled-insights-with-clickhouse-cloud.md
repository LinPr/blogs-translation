# Lansweeper 如何用 ClickHouse Cloud 扩展 IT、OT 与 IoT 洞察

> 原文标题：How Lansweeper scaled IT, OT, and IoT insights with ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/how-lansweeper-scaled-insights-with-clickhouse-cloud
> 发布日期：2025-07-11
> 原文作者：ClickHouse

---

## 核心要点

- Lansweeper 现在跟踪 **5000 万以上资产、1.5 亿用户、14 亿份软件、55 亿条漏洞**，客户包括 PepsiCo、Nvidia、AstraZeneca，且要求全部可即时查询。
- Elasticsearch 吃掉了 **17% 的云支出**，官方托管版还要贵 **2–3 倍**；换成 ClickHouse 后整体成本降到 OpenSearch 的 **30%**，资产量还多了 **3 倍**。
- 选型基准测试里 ClickHouse「每一项测试都赢过 Elastic」，有时快 **10 倍**，而且是在笔记本上测 ClickHouse、生产机上测 Elastic 的情况下。
- 自建阶段用 Altinity operator 在 Kubernetes 上跑 **3 副本**集群 + 快速 SSD + Zookeeper；真正的痛点是 Zookeeper（OOM、磁盘损坏、节点失联）。
- 迁到 ClickHouse Cloud 几乎零改动：**只换了连接凭据**，新起一个 Kafka consumer，不动 API 层，无停机。
- ClickHouse 当时不支持更新，于是采用**只插入模型**：更新插新行、删除插一行标了 deleted 的，按排序键 + 时间戳取最新版本。

## 导读

这是一篇来自 2025 年比利时根特 ClickHouse meetup 的客户演讲整理，讲 Lansweeper 从 MongoDB 到 Elasticsearch、再到 ClickHouse OSS、最终落到 ClickHouse Cloud 的四段演进。文章回答的问题是：一个做 IT 资产管理的产品，当数据从「资产清单」扩展到「资产 + 用户 + 软件 + 漏洞」的多维交叉分析时，为什么搜索引擎会变成最贵也最难扩展的那一环。结论是 Elasticsearch 的成本结构与「持续更新巨量文档」这个写入模式天然打架，而换成列式库之后不仅查询更灵活，存储成本还降了一个数量级。读完能拿到的是：基准测试的对比方式、只插入模型在没有 UPDATE 的 ClickHouse 上怎么落地、以及自建到托管迁移时「只换凭据」的具体做法。

---

[Lansweeper](https://www.lansweeper.com/) 一路走来，早已不是当初那个简单的清单工具。五年前，它提供的只是一张基础表格——能搜、能排序，别的就没有了。桌面扫描器从网络中的设备上拉取数据发到云端，存在 MongoDB 里。如果用户想知道自己有哪些资产，系统能告诉他。在当时，这已经够了。

但随着 Lansweeper 的[技术资产智能平台](https://www.lansweeper.com/product/)扩展到覆盖 IT、OT 和 IoT 环境，客户的期望变了。他们想要更深入地分析——不只是资产，还有用户、软件和漏洞。他们想自定义视图、施加复杂过滤条件，并实时看到有意义、可行动的洞察。

这带来了新的技术挑战。随着 Lansweeper 收集的数据种类变多，它收集的数据量也变多了——就是字面意义上的变多。今天，这家公司跟踪着 **5000 万以上**资产、**1.5 亿**用户、**14 亿**份软件和 **55 亿**条漏洞。而像 PepsiCo、Nvidia、AstraZeneca 这样的客户，期望这些数据全部都能被即时查询。

在最近一场[比利时根特的 ClickHouse meetup](https://www.youtube.com/watch?v=UOPKB4f_BCA) 上，首席开发者 Juan Carlos Lloret Hernández 分享了 Lansweeper 的演进故事——从一个基础清单工具，到基于 Elasticsearch 的分析流水线，再到 ClickHouse OSS，最终落到由 [ClickHouse Cloud](https://clickhouse.com/cloud) 驱动的高性能架构。

## Elasticsearch 的痛点

到 2023 年初，Lansweeper 在分析场景上已经用不下 MongoDB 了。这个数据库仍然是他们的唯一事实来源，但它本来就不是为「用户要的那种快速、灵活的查询」而建的。「它不是实时分析的最佳方案，」Juan Carlos 说。

于是团队加了一层：Elasticsearch。它足够熟悉、也足够快，能支撑起可定制视图、高级过滤和全文检索这些新功能。不再受限于 UI 里有限的过滤和分组，他们现在可以展示更聪明的汇总——比如有多少资产装了某个软件，或者哪些系统受特定漏洞影响。

![Elasticsearch 流水线](https://cms.clickhouse-dev.com:1337/uploads/461489392_29cc9254_328a_474f_8878_b45a06e9e6ad_21ca6d3a64.png)

*Lansweeper 叠在 MongoDB 之上的 Elasticsearch 流水线：进来的资产数据经 Kafka 进入 enrichment 服务，之后被索引并查询出实时洞察。*

有一段时间它运转良好。但随着使用量增长，Elasticsearch 的成本变得难以辩护。「它非常贵，」Juan Carlos 说。「我们云支出的 **17%** 都花在 Elasticsearch 上。」他们看了 Elastic 官方托管服务，价格更陡：同样的硬件贵 **2–3 倍**。

除此之外，他们在写入和扩展上也撞了墙。平台在持续更新巨大的文档，Elasticsearch 跟不上。「我们想从不同视角去探查漏洞，」Juan Carlos 解释。「那需要创建新的索引，而这件事我们始终没能解决。」

而 Elasticsearch 与 OpenSearch 之间日益加深的割裂也没什么帮助。分叉的许可证和驱动，给一个本已紧绷的系统又添了复杂度。「我们对它已经不再放心了，」Juan Carlos 说。「所以我们开始找替代方案。」

## 用 ClickHouse 扩展

团队评估了一批 OLAP 数据库。在给多个选项做了基准测试之后，有一个脱颖而出。「每一项测试里 ClickHouse 都赢过 Elastic，」Juan Carlos 说。「有时候快 **10 倍**——甚至还是在更慢的硬件上，因为我们是在笔记本上测 ClickHouse、在生产机上测 Elastic。」

这个性能打开了新的可能性。有了 ClickHouse，他们终于能做那些之前啃不下来的功能，比如从资产、用户、软件多个视角去探查漏洞。ClickHouse 也给了他们所需的效率，让成本在数据量持续上升时仍然可控。

团队在他们的 Kubernetes 环境里用 Altinity operator 部署了 ClickHouse OSS，搭起一个 **3 副本**集群，配快速 SSD 和 Zookeeper。架构不需要大改：数据仍然从 Kafka 流向 enrichment 服务，再进 ClickHouse。「迁移相当顺利，」Juan Carlos 说。

![ClickHouse OSS 架构](https://cms.clickhouse-dev.com:1337/uploads/461489391_9bd4ab41_98a4_4df9_a749_c551699e414a_c869871dea.png)

*Lansweeper 的 ClickHouse OSS 部署：富化后的资产数据经 Kafka 和基于 Go 的消费者写入 ClickHouse，同一套 analytics API 继续为用户侧云应用提供洞察。*

还剩一个挑战：实时写入。「我们的资产变化极快、极频繁，而且很大，」他解释。当时 ClickHouse 还不支持更新，于是团队采用了只插入（insert-only）模型。「如果有更新，我们就插一行新数据。如果是删除，我们插一行标了 deleted 的新数据。」最新版本由排序键加时间戳决定。「听起来有点过度设计，但 ClickHouse 真的很快，那为什么不用呢？」

通过精心的 schema 设计——按 client 和 asset key 排序、按日期分区——他们在不牺牲新鲜度的前提下让查询保持高速。即使是有上百万资产的客户，也能拿到近乎即时的结果。

## 从自管到 ClickHouse Cloud

ClickHouse OSS 给了 Lansweeper 需要的性能，但并非没有代价。自己跑集群意味着额外开销。团队选了快速 SSD 来保持高性能，这让搭建变得昂贵。而横向扩展也谈不上轻松。「你可以在本地扩 ClickHouse，但并不容易，」Juan Carlos 说。

真正麻烦的是 Zookeeper。它成了持续的问题来源，从内存溢出到磁盘损坏到节点失联。「Kubernetes 讨厌 JVM，」Juan Carlos 笑着说。「我们出过 Zookeeper 连启动都起不来的事故。」在一次特别痛苦的中断之后，Juan Carlos 和团队决定，他们「不想再管 ClickHouse 基础设施了」。

这时 [ClickHouse Cloud](https://clickhouse.com/cloud) 发布了。对 Lansweeper 来说，时机完美。这是他们第一次当早期采用者，而切换过程不能更简单。「我们什么都没做，」Juan Carlos 说。「不用返工，没有停机。我们只是换了连接凭据。」因为架构本来就是基于 Kafka 的，他们起了一个新的 consumer 开始把数据灌进 ClickHouse Cloud，完全没碰 API 层。

回报是立刻的。以 S3 为基础的存储替换掉 SSD 之后，基础设施成本断崖式下降。「我们现在付的是 OpenSearch 成本的 **30%**，资产量却是 **3 倍**，」Juan Carlos 说。即便算上此后新增的所有功能，ClickHouse Cloud 的开销仍然不到三年前的一半。「而且性能一样，用的硬件比本地部署还少，」他补充。

（原文此处嵌入了根特 meetup 的演讲视频：[YouTube 视频播放器](https://www.youtube.com/embed/UOPKB4f_BCA)）

## 为 IT、OT 与 IoT 洞察而建

ClickHouse Cloud 解决了 Lansweeper 的基础设施和性能难题，但那只是地基。更大的目标是让用户对自己的数据有更多掌控。虽然旧的表格型界面支持过滤和保存的视图，它在探索资产、漏洞、软件之间关系时仍然吃力。清单在一个页面，风险洞察在另一个，报表又在完全不同的地方。

Juan Carlos 和团队想走得更远。最近，他们基于 Luzmo 推出了一套新体验：一层交互式仪表盘，让用户自建图表、下钻到特定细分、把数据集汇到一处。「我们在让客户自己产出洞察，」Juan Carlos 说。

这是很大的一步。用户不再需要导出到 Power BI 这类外部工具，而是可以直接在产品里探索并回答问题。以 ClickHouse Cloud 为骨干，Lansweeper 正从一款清单工具演化为真正的洞察平台，帮客户在瞬息万变的现代 IT 环境里保持领先。

*看看 ClickHouse Cloud 如何在规模上支撑实时分析——[免费试用 30 天](https://clickhouse.com/cloud)。*

> 💡 **译注**：为什么 Elasticsearch 在「资产频繁更新」这个模式上会崩，而只插入模型在 ClickHouse 上可行？Lucene 的段是不可变的，一次文档更新实际是「标记删除 + 写入新文档」，被删的文档要等段合并才真正回收。资产表如果每轮扫描都更新大批文档，写入放大与合并压力会随数据量线性恶化，而旧版本还占着盘。ClickHouse 的 `MergeTree` 同样不可变，但它不假装支持原地更新：直接追加新行，读时用 `ORDER BY (client, asset_key) + 时间戳` 取最新版本，再配合分区裁剪把可扫描范围限住。代价是查询必须显式处理「取最新版本」这层逻辑（`argMax` / `LIMIT 1 BY` / `FINAL`），换来的是写入路径永远只有顺序追加。这也是后来 ClickHouse 补上 lightweight updates 之后，很多团队才敢把这类场景直接迁过去的原因。

## 总结

- **搜索引擎的成本结构与「持续更新巨量文档」天然打架**。Elasticsearch 吃掉 17% 云支出，更新靠「删旧 + 写新」，重度更新场景下写入放大与合并开销会持续恶化。
- **基准测试要在同一量级的硬件上比**。原文的 10 倍差异是在「笔记本跑 ClickHouse vs 生产机跑 Elastic」下测出来的，真实收益应在同规格硬件上重测——但即便打折，成本降到 30% 这个结果也足够说明问题。
- **只插入模型的核心是「把更新变成追加」**。插新行 + 按排序键和时间戳取最新版本，查询侧付出一点复杂度，换取写入路径永远顺序追加；前提是查询能把扫描范围裁剪到合理的分区。
- **自建最贵的往往不是数据库本身，而是周边依赖**。Zookeeper 的 OOM、磁盘损坏、节点失联，最终把团队推向托管服务——而迁移只改了连接凭据，说明「Kafka 在中间缓冲」这个设计本身就为换后端留了退路。
- **适用边界**：只插入模型会让表随时间无限增长，必须靠分区（如按日期）和 TTL 把旧版本清掉，否则存储成本迟早反噬。
- 一句话概括：**选型时先看写入模式，再看查询能力——顺序追加换来的收益，往往比查询优化的收益更大。**
