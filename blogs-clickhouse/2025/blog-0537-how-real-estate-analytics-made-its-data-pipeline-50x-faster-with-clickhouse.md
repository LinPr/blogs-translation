# Real Estate Analytics 如何用 ClickHouse 让数据管道快 50 倍

> 原文标题：How Real Estate Analytics made its data pipeline 50x faster with ClickHouse
> 原文链接：https://clickhouse.com/blog/how-real-estate-analytics-made-its-data-pipeline-50x-faster-with-clickhouse
> 发布日期：2025-04-22
> 原文作者：Yi Sam Lee

---

## 核心要点

- REA 的数据集超过 200 列、行数在 300 万到 2000 万之间，且这些列需要被**频繁调整**
- 在 MongoDB 上，每多一个索引大约让刷新时间增加 10%，一次全表刷新要 25–30 分钟
- 换到 ClickHouse 后，同样的全表刷新从半小时降到 30 秒以内，约 50 倍；聚合查询快 10 倍
- 新管道省掉了 Kafka 加容器化 consumer 的中间层，改成「数据落 S3 → ClickHouse 直接读」
- 靠 globs 与 path 函数、免解压读 zip、S3 表函数、原生 JSON 与正则解析，把 ETL 工作内化到 SQL 里
- 三处已知短板：Date 默认只支持 1970 年之后（DateTime64 下限 1900），缺原生 WKT 支持，当时没有自增 ID

## 导读

REA 是一家在新加坡成立、业务覆盖澳大利亚、香港和马来西亚的房地产数据公司。他们的困境很典型：产品经理希望用户能自由选择要切哪些列，于是 200 多列的数据集需要频繁变更，而 MongoDB 每加一个索引就要多付约 10% 的刷新时间，一次全表刷新要半小时。这篇文章是 REA 数据负责人 Yi Sam Lee 在 2025 年 2 月新加坡 meetup 上的分享整理，讲了他怎么从「只想让 MongoDB 好一点」变成整体换到 ClickHouse，并顺带把 Kafka 那层中间管道也拆掉。读完能拿到两个具体数字基准——刷新快 50 倍、聚合快 10 倍——以及一份很诚实的短板清单。

---

[Real Estate Analytics（REA）](https://rea-global.com/) 的使命是改造亚洲的房地产市场。这家公司 2019 年成立于新加坡，业务覆盖澳大利亚、香港和马来西亚，运用先进的数据科学与机器学习，为政府、金融机构、开发商、房地产从业者等提供解决方案。

但随着他们的数据集不断增长——超过 200 列、最多 2000 万行——REA 基于 MongoDB 的架构开始难以支撑。表刷新要 30 分钟，查询性能滞后，很难向客户交付实时洞察。

在 [2025 年 2 月新加坡的 ClickHouse meetup](https://clickhouse.com/videos/singapore-meetup-real-estate-analytics-clickhouse-journey) 上，REA 的数据负责人 Yi Sam Lee 分享了团队如何转向 ClickHouse 来突破这些瓶颈。「ClickHouse 替我们省掉了相当多的头疼事」，他说。「而且让我们惊喜的是，它实际做到的比我们需要的还多。」

（原文此处嵌入该场分享的视频，可在 meetup 录像页观看：[Singapore Meetup: Real Estate Analytics' ClickHouse Journey](https://clickhouse.com/videos/singapore-meetup-real-estate-analytics-clickhouse-journey)）

## MongoDB 的设计局限

2024 年初，Sam 的一位产品经理带着一个需求来找他。这位 PM 不想为客户的查询预定义列，而是希望 REA 的用户能自己决定查哪些列——这意味着 REA 需要把 200 多列都开放出来供切片和切块。Sam 说，这个数据集「有点吓人但还管得住」，行数从 300 万到 2000 万。他解释说，更大的问题在于**更新的频率**。

「在这 200 列里，我们想改掉其中一些，而且改得挺频繁」，Sam 回忆那位 PM 的话。「就是从那时起，我的噩梦开始成形。」

当时，REA 的架构以 MongoDB 作为主数据库。它在带索引的点查询上表现不错，但在聚合和大规模更新上吃力。更糟的是，每多一个索引，刷新时间就增加大约 10%。面对 REA 这样复杂的数据集，一次全表刷新要花 25 到 30 分钟——对于一个以「可交互、频繁更新」为卖点的产品来说，Sam 说这「显然不可接受」。

Sam 和团队已经把数据库优化到极限，还和 MongoDB 的工程师一起调优性能。但无论怎么调，根本问题依然存在：性能上的取舍无法避免。「如果我们的 PM 太有创意，我们就得花大量时间等表刷新」，Sam 说。

## 用 ClickHouse 快 50 倍

那年 7 月，Sam 参加了新加坡的一场 ClickHouse meetup。他当时并不一定是在找替代数据库——只是想找个办法让 MongoDB 更好用。但当他听其他工程师讨论 ClickHouse 在分析负载上的速度和效率时，他开始想，这是否就是自己问题的答案。

数字很有说服力。ClickHouse 就是为快速聚合和大规模分析而构建的，其[列式架构](https://clickhouse.com/docs/en/faq/general/columnar-database)针对高维数据做了优化。与索引必然带来取舍的 MongoDB 不同，ClickHouse 能高效处理海量数据集，而不必承受 REA 正苦苦应对的性能退化。

那次 meetup 后不久，Sam 和团队做了一个概念验证。第一个测试很简单：ClickHouse 能不能处理 REA 在 MongoDB 里已经优化过的那批聚合查询？答案是响亮的「能」。那些在 MongoDB 里要花好几秒的查询，在 ClickHouse 里快了 10 倍。但真正的突破出现在他们测试表刷新速度时。用 MongoDB，一次全量刷新最多要半小时；在 ClickHouse 里，同样的操作 30 秒内就完成了——提升 50 倍。

这意味着 REA 不再需要在性能和灵活性之间做选择。他们的 PM 可以按需要随时调整可用列，客户也能动态探索数据集，不必等待缓慢的更新。

> 「ClickHouse 的性能足够好，让我们能保留 PM 的愿望清单而不把系统搞坏。」
> ——Yi Sam Lee，REA 数据负责人

> 💡 **译注**：50 倍这个数字之所以出现在「刷新」而不是「查询」上，原因在于 MongoDB 的表刷新本质是重建索引和重写文档，索引数量直接乘进成本；而 ClickHouse 的宽表是列式存储，加一列只是多写一组列文件，不需要为每列维护 B 树索引，也不会反过来影响其他列的读取。换句话说，REA 真正摆脱的不是「慢」，而是「加列就会全局变慢」这个耦合关系——这正是产品经理能自由要列的前提。

## 更高效的管道

切片和切块的问题解决之后，Sam 和 REA 团队把注意力转向用 ClickHouse 优化数据摄入与转换。

他们原先的管道依赖 Apache Kafka 和一系列容器化 consumer，先处理进来的数据再存进 MongoDB。这套方案能用，但 ClickHouse 给了他们更精简的做法——去掉中间处理层。

![REA 新旧管道对比](https://clickhouse.com/uploads/real_estate_analytics_38b7c2f097.png)

*REA 的旧数据管道（左）与基于 ClickHouse 的新管道（右）*

REA 不再让数据经过多个步骤，而是重新设计管道：从 Web 数据源（例如政府数据库、房源列表）拉取数据，存到 S3 桶，再摄入 ClickHouse。

> 「新架构替我们省下了相当多的资源，无论是钱还是开发投入。」
> ——Yi Sam Lee，REA 数据负责人

Sam 特别提到几个让抽取和解析更高效的 ClickHouse 特性。一个是用于批量处理文件的 [globs 和 path 函数](https://clickhouse.com/docs/sql-reference/table-functions/file)。另一个是无需解压就能读取压缩 zip 文件的能力。「我们在 bronze 层存了很多 zip 文件」，Sam 解释。「解压是可以做的，但要花钱。用 ClickHouse，我们可以直接从 zip 文件里读数据而不解压。」

ClickHouse 的 [S3 表函数](https://clickhouse.com/docs/sql-reference/table-functions/s3)在 Sam 看来也「非常趁手」。「你可以直接从 ClickHouse 把数据写到 S3，并高效地组织它，按需要分区成不同文件」，他说。这让 REA 能以结构化方式存储数据，而不需要额外的 ETL 作业。

解析结构化和半结构化数据是 ClickHouse 发挥作用的另一个方面。它对 JSON 解析和基于正则的提取有原生支持，意味着 REA 可以直接在 ClickHouse 里处理原始数据，不再需要外部转换作业。Sam 指出，ClickHouse 基于 SQL 的方式整体上让采用变得容易得多。「这意味着我们更多开发者能立刻上手 ClickHouse」，他说。

## 取舍与用例

虽然 ClickHouse 解决了 REA 的许多挑战，但也有几个缺口需要绕开。一个是历史日期的处理。默认情况下，ClickHouse 的 `Date` 类型只支持 1970 年之后的日期。即便用 `DateTime64`，下限也是 1900 年。这对 REA 是个问题，因为房产记录可以追溯到 1800 年代。

另一个是空间数据支持。房地产分析依赖精确的基于位置的洞察。REA 需要在 ClickHouse 内处理地理数据，但虽然 ClickHouse 对几何查询提供了一些支持，缺乏原生 WKT（Well-Known Text）格式支持，使得在 DBeaver 这类工具里可视化空间数据更困难。

最后，在 Postgres 里，REA 的某些工作流依赖自动递增 ID，而这一特性[当时 ClickHouse 并不原生支持](https://clickhouse.com/blog/clickhouse-release-25-01)。Sam 说这「不算致命」，但意味着他们不得不调整管道里处理唯一标识符的方式。

尽管有这些挑战，Sam 仍很愿意在新加坡 meetup 上分享 REA 的数据历程。他做了三个现场演示来展示 ClickHouse 的实际运用，包括 REA 如何用 ClickHouse 的 URL 引擎抓取并处理房源列表、如何摄入并分析来自 data.gov.sg 等来源的政府开放数据，以及如何把结构化数据集直接存进 ClickHouse 并查询、无需额外的 ETL 步骤。

如果你有兴趣亲眼看这些演示，可以[观看 Sam 演讲的完整录像](https://clickhouse.com/videos/singapore-meetup-real-estate-analytics-clickhouse-journey)，来自 2025 年 2 月新加坡的 ClickHouse meetup。

## 用 ClickHouse 扩展

对 Sam 和团队来说，ClickHouse 从根本上改变了 REA 处理和分析数据的方式。曾经要花半小时的查询现在几秒就跑完，而他们的数据管道更精简、更快、也更省钱。

「ClickHouse 帮了我们，解决了我们很多问题」，Sam 说。与过去 MongoDB 加 Kafka 的方案相比，他觉得 ClickHouse「相当容易搭建，也容易使用」。他还特别称赞了 ClickHouse 的开源社区和文档。「有大量很好的内容在讲怎么用 ClickHouse。我对此非常满意。」

有了更快、更具扩展性的基础，REA 准备继续推动房地产分析的进步。通过让房地产市场数据更易获取、更易据此行动，他们正在帮助企业、政府和房地产从业者做出更明智的决策。而以 ClickHouse 作为技术栈的核心，他们已准备好进一步扩展。

想看看 ClickHouse 如何改变你公司的数据运营？[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。

## 总结

- **换成列式的真正收益是「解耦」**：MongoDB 时代加一列就要维护一份索引、全局变慢；ClickHouse 的宽表里加列只是多一组列文件，PM 的列清单不再和性能互相绑架。
- **刷新从 25–30 分钟降到 30 秒以内（约 50 倍），聚合快 10 倍**：这两个数字要分开看，前者决定了产品能否频繁迭代口径，后者决定了看板的交互体验。
- **管道可以顺势瘦身**：原来 Kafka 加容器化 consumer 的中间层，换成「落 S3 → ClickHouse 直读」，省下的不只是机器成本，还有维护那批 consumer 的开发投入。
- **把 ETL 内化进 SQL 是省事的关键**：globs/path 函数批处理文件、免解压读 zip、`s3()` 表函数直接读写、原生 JSON 与正则解析——这些能力让「外部转换作业」变成一条查询。
- **三个必须提前确认的短板**：`Date` 默认只到 1970 年（`DateTime64` 下限 1900，而房产记录可追到 1800 年代）、缺原生 WKT 导致空间数据可视化不便、当时没有自增 ID。
- **适用边界**：这类「宽表 + 高频改列 + 大规模聚合」的场景是列式库的主场；反过来，如果核心诉求是逐行更新与事务一致性，就不该把它当主库。

一句话概括：REA 换库换来的是「产品经理可以随便要列」的自由，而 50 倍只是这个自由的副产品。
