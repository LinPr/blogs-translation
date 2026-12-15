# 零售数据重构：Increff 如何用 ClickHouse 重建 BI 平台

> 原文标题：Retail data, reimagined: How Increff rebuilt its BI platform with ClickHouse
> 原文链接：https://clickhouse.com/blog/how-increff-rebuilt-bi-platform-with-clickhouse
> 发布日期：2025-01-13
> 原文作者：Increff

---

## 核心要点

- Increff 把 BI 平台从「Pandas 变换 + Serverless SQL 数仓 + Superset 可视化」换成「DuckDB 变换 + ClickHouse Cloud 数仓 + Redis 缓存 + Superset」，两星期 PoC 就验证成功。
- 数据规模从原来的 **2 亿条**上限跃到**约 10 亿条**，查询延迟仍保持**亚秒级**，基准测试结果和更小数据集时一致。
- 数据准备时间缩短 **70%–80%**。
- 建模改用**星型模型 + 事实星座**：按日/周/月建聚合事实表，既降服务器负载又保住分析所需的粒度。
- 分区键取**天、周等时间维度**（高频过滤字段），避免分区倾斜；类别字段用 `LowCardinality`，只含正数的列用无符号整数，提升压缩率与查询速度。
- Superset 侧用 Jinja 模板生成查询、剥掉不必要的 join；执行计划需要时显式加 `PREWHERE`。

## 导读

这是一篇来自 2024 年 9 月班加罗尔 ClickHouse meetup 的客户分享，主角是给 Puma、Adidas、Calvin Klein 等零售品牌做供应链与库存 SaaS 的 Increff。文章回答的问题是：当一个大客户带来的数据量是平台历史峰值的 5 倍时，一个「够用就好」的 BI 架构该怎么重建。结论是不换可视化层、不换业务口径，只把数据变换和数仓换掉——Pandas 换成 DuckDB，数仓换成 ClickHouse Cloud，前面加一层 Redis 缓存。读完能拿到一套可以直接照搬的 ClickHouse 建模清单：事实星座、时间分区、`LowCardinality`、无符号整数、`PREWHERE`。

---

（原文此处嵌入了一段 meetup 演讲视频：[YouTube 视频播放器](https://www.youtube.com/embed/EAXUCL8D62c)）

零售是一场高风险博弈，容错空间极窄。对 Puma、Adidas、Calvin Klein 这类全球品牌来说，保持领先意味着要管理复杂的供应链、优化库存，而且这一切都得实时完成。这正是零售 SaaS 公司 [Increff](https://www.increff.com/) 的用武之地。

凭借 Merchandising Software 和 Omni Solution 这样的旗舰产品，Increff 帮全球领先的零售品牌简化运营、做出更快更聪明的决策。无论是自动化订单履约还是精调库存，Increff 都给企业提供了应对现代零售复杂性的工具。

但每一个聪明决策的背后都是一座数据大山，而管好这座山并不总是容易。Increff 的平台集成了 **90 多个数据源**，从 CRP 系统到云存储，让企业无论数据在哪里都能接入和分析。随着客户群扩大、开始服务目录巨大、客户数以百万计的大品牌，Increff 的 BI 平台开始在数十亿数据点的重压下吃力。

在 [2024 年 9 月的班加罗尔 ClickHouse meetup](https://clickhouse.com/videos/scalable-bi-with-clickhouse-at-increff) 上，首席数据分析师 Navaneet Krishna 分享了 Increff 如何重构 BI 平台——转向 ClickHouse Cloud，搭出一套可扩展、高性能、为未来增长做好准备的数据架构。

## BI 的断裂点

Increff 原来的 BI 系统依赖 Pandas 做数据变换、一个 serverless SQL 数据库做数仓、Superset 做可视化。对 Navaneet 所说的「小规模 BI 负载」——也就是最多 **2 亿条记录**的数据集——这套系统运转良好，但也就到此为止了。

![Increff 的旧 BI 架构](https://clickhouse.com/uploads/incerif_4a1bacf290.png)

*Increff 旧的 BI 架构能用，但在数据集增长和扩展性上很吃力。*

转折点出现在 Increff 接入一家大型时尚零售商时，对方的数据需求是平台此前见过的任何规模的 **5 倍**。系统一下子开始摇晃。「查询性能下降，我们还开始撞上并发上限，形成了瓶颈，」Navaneet 回忆道，「用旧的架构，我们根本处理不了那个量级。」

团队意识到，如果想继续增长、并保证全球零售品牌的使用体验，就需要一套能处理超大数据集、又不牺牲速度或可靠性的架构。他们开始寻找更好的 BI 方案。

## 用 ClickHouse 重建

Navaneet 说，他和团队「关注 ClickHouse 有一阵子了」，这次正是把它拿来实测的好机会。**两周**的概念验证就足以证明它的价值。[ClickHouse Cloud](https://clickhouse.com/cloud) 高效地处理了他们最大的数据集，查询延迟在**亚秒级**。「这是一次成功的落地，」Navaneet 说。

确认了 ClickHouse 的能力后，团队开始重构 BI 平台。他们把大部分基于 Pandas 的数据变换换成了 **DuckDB**，用托管的 ClickHouse 实例做数仓，又加了 **Redis** 缓存来加快仪表盘的响应速度。重构后的系统按可扩展来设计，并且确实做到了。

![Increff 的新 BI 架构](https://clickhouse.com/uploads/increff_v2_f40989caf1.png)

*新架构：变换层换成 DuckDB、数仓换成 ClickHouse Cloud，并在查询前加了 Redis 缓存。*（原文此处图注误抄了上一张图的说明，此处按图意更正。）

「用 ClickHouse Cloud，我们现在处理大约 **10 亿条记录**，而且保持了当初处理更小数据集时的性能基准，」Navaneet 说，「我们还能把数据准备时间缩短 **70% 到 80%**。」

## 再上一层

新架构落地后，Navaneet 和团队一直在微调 BI 系统，把效率和性能再往前推。

第一步是重做数据建模，采用**星型模型加事实星座**设计。通过为日、周、月数据分别建聚合事实表，他们减轻了服务器负载，同时保留了分析所需的粒度。这既优化了存储，也保证查询在任何规模下都能稳定运行。

> 💡 **译注**：「事实星座」（fact constellation）是星型模型的扩展：多个事实表共享同一组维度表，而不是一个事实表配一组维度。这里之所以要按日、周、月建三张聚合事实表，是因为仪表盘的查询粒度相对固定——日活看日表，周报看周表。让查询命中最粗粒度但刚好够用的那张表，能把要扫描的行数砍掉一到两个数量级，而「多粒度并存」正是事实星座解决的问题。

接下来是分区和主键。Navaneet 和团队分析了查询模式，用**天、周等时间维度**做分区——这些列他们确定会被频繁使用。这样数据分布保持均衡，避免了分区倾斜的坑，也把 ClickHouse 列式存储的效率拉到最高。

数据类型同样关键。类别型数据用 [`LowCardinality`](https://clickhouse.com/docs/en/sql-reference/data-types/lowcardinality) 类型来提升压缩率、加快查询；而只含正数的列用无符号整数，能带来不大但确实存在的性能提升。

最后，Navaneet 和团队做了几项查询优化，包括在 Superset 里用 Jinja 模板让查询更灵活、并剥掉不必要的 join。在执行计划需要微调的地方，他们还显式加上了 ClickHouse 的 [`PREWHERE` 子句](https://clickhouse.com/docs/en/sql-reference/statements/select/prewhere)，为查询执行省下宝贵的时间。

> 💡 **译注**：`PREWHERE` 的意义在于**尽早减少要读的列**。ClickHouse 默认会自动把 WHERE 里适合的条件「下推」成 PREWHERE，但优化器的判断并不总是符合你的数据分布；当过滤列很小、而 SELECT 里要读的列很多时，显式写 `PREWHERE` 可以让引擎先只读过滤列、筛出少量 granule，再去读那些宽列，IO 差距可能是几倍。这也是为什么作者说它用于「执行计划需要微调」的场合。

## 明天的 BI

新 BI 系统顺畅运转、天天在改进，Increff 团队已经在往前看了。他们在探索 ClickHouse 的高级特性，比如 [projections](https://clickhouse.com/docs/en/sql-reference/statements/alter/projection) 和[物化视图](https://clickhouse.com/docs/en/materialized-view)，进一步简化查询执行、降低资源消耗，从而继续提升性能。用于高效 join 的[字典](https://clickhouse.com/docs/en/sql-reference/dictionaries)也在他们的关注列表上。

AI 驱动的工具是另一个重点方向。Navaneet 和团队正在做基于 prompt 的数据提取与可视化，目标是简化用户与数据的交互和可视化方式。想象一下：输入一个问题，返回一个成型的仪表盘——这就是他们在努力的方向。

为了最大化灵活性，Increff 正走向**云无关**的实现。这会让他们对部署有更强的控制力，同时减少对特定云厂商的依赖。一个自助式 ETL 工具也在开发中，将来客户端可以直接在 Increff 平台内上传和分析自定义数据集。

## 驱动更聪明的零售决策

不久之前，Increff 还面临一个越来越大的挑战：如何把 BI 平台扩展到能满足全球最大零售品牌的需求。通过与 ClickHouse 合作，他们把这个挑战变成了机会。

今天，由 ClickHouse Cloud 驱动的 Increff BI 系统即使在超大数据集上也能提供亚秒级查询和精简的数据准备流程。通过重构数据架构，他们为未来增长打下了可扩展的基础。最重要的是，依赖 Increff 库存优化与供应链管理方案的全球零售品牌，可以更有信心地做出更快、更明智的决策。

想进一步了解 ClickHouse、看看它能如何改造你公司的数据架构，[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。

## 总结

- **只换两层就够**：Increff 保留了 Superset 作为可视化层，只把变换层（Pandas → DuckDB）和数仓层（serverless SQL → ClickHouse Cloud）替换掉，前面加 Redis 缓存。改造成本低，业务口径不变。
- **10 亿行仍亚秒**：从 2 亿条到约 10 亿条，性能基准不退化，数据准备时间降 70%–80%。
- **建模优先于调参**：星型模型 + 事实星座、日/周/月三档聚合事实表，是把扫描量压下去的第一手段。
- **分区要选高频过滤的时间列**：按天、周分区既均衡又能剪枝；分区键选歪了会出现倾斜，反而拖慢。
- **类型即优化**：`LowCardinality` 提升压缩与查询速度，无符号整数省空间也略提性能——这两条几乎零成本。
- **查询侧还有余量**：Superset 的 Jinja 模板去 join、必要时显式 `PREWHERE`，都是不动数据模型就能拿到的收益。
