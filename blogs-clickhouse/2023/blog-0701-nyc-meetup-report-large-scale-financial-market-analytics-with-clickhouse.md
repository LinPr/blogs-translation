# 纽约 Meetup 纪实：用 ClickHouse 做大规模金融市场分析（Bloomberg）

> 原文标题：NYC Meetup Report: Large Scale Financial Market Analytics with ClickHouse (Bloomberg)
> 原文链接：https://clickhouse.com/blog/nyc-meetup-report-large-scale-financial-market-analytics-with-clickhouse
> 发布日期：2023-03-07

---

## 核心要点

- 2022 年 12 月 6 日，Bloomberg 结构化产品团队工程负责人 Baudouin Giard 在纽约 meetup 上讲了他们的 ClickHouse 用例。
- 优化目标很反直觉：不是「一亿人同时连 Bloomberg」，而是「**一个人同时查询一亿只证券**」，再乘以一千个这样的人。
- 数据集相对不大——**50 亿行、100 列**，用法也很基础（过滤、分组、选列做交互式查询），真正的难点是交互式迭代和稍复杂的计算。
- 选型理由是列式存储：用户通常只关心 100 列里的约 10 列，但偶尔有人要查第 100 列——列存让「不碰的列不进内存」成为可能。
- 他们的优化重心放在**接入**而非查询速度上，因此能做到**一小时内灌入 4 TB 数据**；手段是每次改数据（比如加一列）就新建一张表，并用 buffer 表让数据留在内存里。
- 代价是 ZooKeeper 压力：客户端每次查询都会给它施压，ZooKeeper 挂了整个应用可能一起挂，团队因此在做容灾演练。

## 导读

这篇是 meetup 纪实，但讲的问题很实在：当用户要在「一亿只证券」这个量级上做交互式对比分析时，数据库该怎么选、怎么导入、怎么保证数据质量。Giard 给出的答案在三个地方与常见认知相反——优化的是写入而不是查询、改 schema 的方式是新建表而不是 `ALTER`、以及宁可承担 ZooKeeper 的单点风险也要保住交互体验。读完你能了解一个金融机构在既有硬件与本地存储约束下的真实取舍，以及他们接下来想试的三件事：Kubernetes 部署、内部 S3 后端和 ClickHouse Keeper。

---

（原文此处嵌入了一段 YouTube 视频：[在 YouTube 上观看](https://www.youtube.com/watch?v=HmJTIrGyVls)）

2022 年 12 月 6 日，Bloomberg 结构化产品团队工程负责人 Baudouin Giard 在纽约 meetup 上介绍了他们团队使用 ClickHouse 的用例。

金融行业需要先进的数据管理与分析能力，才能向机构投资者提供准确、及时的信息。作为金融市场的领先数据提供商，Bloomberg 在优化数据接入和查询性能方面面临独特的挑战。ClickHouse 的列式存储、易用性，以及用简单数学写出复杂计算的能力，使它成为 Bloomberg 这个用例的极佳选择。

Bloomberg 的产品包括 Bloomberg Terminal 以及一些企业级 API，持续向机构投资者提供最好的数据。公司的挑战在于：为一小部分人做优化，而这些人会同时查询大约一亿只证券。

「我要优化的不是一亿人同时连上 Bloomberg。我要优化的是一个人查询数据，同时查询大约一亿只证券。然后再想想，如果有一千个人同时做这件事呢？」Giard 说。「人们想看到整个市场的全貌，并且想把自己在做的事和市场平均水平做对比。」

Giard 的团队用 ClickHouse 已经两年了，Bloomberg Terminal 上那个用到 ClickHouse 的具体应用是他们投入最多的项目之一。数据集相对不大，只有 50 亿行、100 列，使用模式也相当基础。用户过滤和分组列，选出的列用于交互式查询，这要求他们不断迭代查询并做稍复杂的计算。

![Bloomberg highlights.png](https://clickhouse.com/uploads/Bloomberg_highlights_20550cb2f5.png)

Giard 解释说，ClickHouse 是他们用例的极佳选择，因为列式存储让用户只查询必要的列，而不会占用过多内存。

「当你的数据集像这样有 100 列时，列式存储是一项非常大的资产。你很快就会发现，人们大概只关心其中 10 列，但时不时会有人想查第 100 列。所以你希望它可用，但你不希望为了这些极少用到的列搞一个吃光内存的全内存数据存储。」Giard 说。

此外，ClickHouse 易于使用，能让用户用简单的数学写出复杂的计算。

![Bloomberg strengths.png](https://clickhouse.com/uploads/Bloomberg_strengths_8b34ba7132.png)

这个团队优化的是数据接入，而不是数据查询的速度，这帮助他们在一小时内灌入了四 TB 数据。每当需要对数据做改动——比如新增一列——Giard 就新建一张 ClickHouse 表。使用 buffer 表有助于确保所有数据都在内存中，让整个过程极为灵活。

数据质量至关重要，Giard 强调了快速更新数据的重要性，以确保客户拿到准确的数据。使用 buffer 表、并为每次变更新建一张表，让流程保持灵活，从而实现快速的数据更新和准确的客户数据。

「这对我来说非常重要，因为当你身处数据行业，尤其是金融数据，你的优势、让你出色的东西，就是你的数据质量。」Giard 说。

> 💡 **译注**：这里「每次改数据就新建一张表」听起来像反模式，但它换到的是**写入路径的可预测性**。MergeTree 的 `ALTER`（尤其是加列、改类型）在大表上要重写 part，跑多久不可控；而新建表 + 灌数 + 切换读取目标，把一次不可控的重写拆成了「并行构建新表、完成后原子切换」两步，失败时旧表还是完整的。配合 buffer 表先把数据攒在内存里，整个链路的延迟因此由批的大小决定，而不是由后台 merge 的运气决定——代价是要自己管多份表与切换逻辑，这也解释了他们为什么把「接入优化」当成主要工作。

Giard 还讲了 ClickHouse 如何通过 MergeTree 表处理不可变文件，这让用户在向表中追加新数据时可以瞬间克隆一张表。然而，客户端执行的每一次查询都会给 ZooKeeper 施加压力，如果 ZooKeeper 挂了，整个应用可能一起宕掉。因此团队一直在做容灾模拟演练，以确保流程可用。

Bloomberg 目前在自己的机房用 ClickHouse，跑在公司提供的默认机器配置上，并用本地存储向客户提供数据服务。不过 Giard 想尝试把 ClickHouse 部署到 Kubernetes 集群上，用他们内部的 S3 后端做存储，并试用 ClickHouse Keeper。

Baudouin Giard 关于 Bloomberg 这个独特 ClickHouse 用例的演讲，为金融行业的其他公司提供了有价值的洞见。Giard 团队优化数据接入而非查询速度的做法，帮助他们高效地灌入海量数据，同时保证数据质量。ClickHouse 的列式存储、易用性，以及用简单数学写出复杂计算的能力，使它成为这个用例的极佳选择。

## 更多细节

- 这场演讲是在 2022 年 12 月 6 日纽约的 [ClickHouse 社区 Meetup](https://www.meetup.com/clickhouse-new-york-user-group/events/289403909/) 上做的
- 演示材料见 [GitHub](https://github.com/ClickHouse/clickhouse-presentations/blob/master/meetup67/ClickHouse%20for%20Financial%20Analytics%20-%20Bloomberg.pdf)

---

## 总结

- **优化目标的表述决定了架构。** 「一个人查一亿只证券」意味着单查询要能扫大范围但只取少数列，这正是列存的用武之地；如果换成「一亿人各查一只证券」，结论会完全不同。
- **列数多不等于要全放内存。** 100 列里约 10 列是热数据，列存让冷列只在被点名时付出代价——这是他们没有选择全内存存储的直接原因。
- **接入侧优化优先于查询侧优化。** 一小时 4 TB 的吞吐靠的是批量写入、buffer 表与「新建表代替 `ALTER`」的组合，代价是表管理和切换逻辑要自己承担。
- **ZooKeeper 是这条链路上的实际单点。** 每次查询都施压意味着元数据层的能力会变成查询能力的上限，容灾演练与迁移到 ClickHouse Keeper 都是围绕这一点。
- **约束条件值得注意。** 这套系统跑在自建机房、默认机型、本地存储上，所以经验更接近「资源受限下如何榨吞吐」，而不是「云上弹性架构」。
