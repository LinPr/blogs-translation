# ClickHouse 2023 年 4 月简报：轻量级删除

> 原文标题：ClickHouse Newsletter April 2023: Lightweight Deletes
> 原文链接：https://clickhouse.com/blog/newsletter_2023_april
> 发布日期：2023-04-25

---

## 核心要点

- v23.3 包含 **22 项新特性、14 项性能优化、61 个 bug 修复**，其中三项被单独点名。
- **Lightweight Deletes 正式 GA**：`DELETE FROM table` 语法成为从 ClickHouse 删除数据的首选方式。
- **Parallel Replicas**：同一个分片的多个副本可以并行处理数据，让查询性能随副本数横向扩展。
- Grafana 插件新版支持用 **Traces Panel** 与 **Explore** 可视化 trace，补齐了可观测性链路的最后一环。
- 本月查询把「增量更新物化模型」讲透：旧做法要完整复制一遍数据再 `EXCHANGE`，新做法用 `DELETE FROM` + `INSERT` 就地更新。
- dbt 的 **Incremental Materializations** 正是这个场景，`dbt-clickhouse` 插件已采用轻量级删除路径。

## 导读

这份 4 月简报的技术核心是「当源表不再只追加时，物化模型怎么增量更新」。传统做法是把目标表和新数据合成一张新表，再用 `EXCHANGE` 换名字——这是一次完整的数据复制，代价随表增长线性上升。轻量级删除 GA 之后，路径变成「先把命中行删掉、再插入新行」，省掉了整表复制。文中用四张流程图把这三种形态（静态、只追加、有更新）的差异摆清楚，并指出 dbt 的 incremental materialization 就是这套逻辑的封装。此外还盘点了 v23.3 的版本构成、当月的 8 场活动与 4 篇阅读材料。

---

你注意到我们的新外观了吗？我们借着这个机会更新了网站、刷新了品牌，而且——目前正在设计周边。留意网站，或者参加你附近的活动，就有机会拿到新的 ClickHouse 装备！

本月简报我们调整了顺序，好让你更快看到「本月查询」，而惯例的阅读清单和近期活动放在最下面。

顺便说一句，如果你是在我们网站上读这篇文章的——你知道每月简报也可以直接投递到你的邮箱吗？[在这里订阅](https://discover.clickhouse.com/newsletter.html?utm_medium=email&utm_source=clickhouse&utm_campaign=newsletter)。

## ClickHouse v23.3

- 22 项新特性。
- 14 项性能优化。
- 61 个 bug 修复。

你可以在 [v23.3 博客文章](https://clickhouse.com/blog/clickhouse-release-23-03)里详细了解所有特性；如果感兴趣，别忘了报名 [23.4 发布电话会](https://clickhouse.com/company/events/v23-4-release-webinar)的直播（欢迎提问）。

**轻量级删除正式 GA（Jianmei Zhang 与 Alexander Gololobov）**

这种删除数据的方式现在是从 ClickHouse 中删除数据**首选、最高效**的途径。它通过 `DELETE FROM table` 语法暴露，用户可以指定条件来删除特定行。

**Grafana 中的 trace**

在我们[最近那篇](https://clickhouse.com/blog/storing-traces-and-spans-open-telemetry-in-clickhouse)关于在 ClickHouse 上构建可观测性方案的博客里，我们聚焦于 trace，并意识到它们在官方 Grafana 插件里的渲染效果可以显著改进。经过少量改动，最新版本现在支持在 Grafana 里用 [Traces Panel](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/traces/) 和 [Explore 视图](https://grafana.com/docs/grafana/latest/explore/)可视化 trace。

**并行副本（Parallel Replicas，Nikita Mikhailov）**

通过[并行副本](https://github.com/ClickHouse/ClickHouse/pull/29279)，数据可以由同一分片的多个副本并行处理。这样一来，不同的数据子集可以被多台 ClickHouse 主机并行处理，从而让查询性能随之扩展。

## 本月查询——「轻量级删除」

轻量级删除有可能从根本上改变用户处理 ClickHouse 中非不可变数据的方式。本月的查询，我们探索在增量更新物化表时如何使用轻量级删除。

我们经常看到用户拥有复杂 schema，需要通过 JOIN 操作把多张表物化到一张新表里，以加速后续查询。在数据仓库场景中，这张表通常代表一个「模型」。这种「反范式化」过程在 ClickHouse 里通常通过 `INSERT INTO SELECT` 查询实现（[链接](https://clickhouse.com/docs/en/sql-reference/statements/insert-into#inserting-the-results-of-select)），也就是把 join 的结果插入目标表。下图展示了这个过程：

![materialized-target.png](https://clickhouse.com/uploads/materialized_target_d864e66596.png)

除了简化后续查询，这种方式还可能大幅提升查询性能。虽然它解决了数据静态不变的情况，但如果源表会发生变化，就需要更多考虑。当源表是只追加（append-only）的时候，反范式表可以很容易地用一条简单的条件来更新，以识别出变化。例如，这可以是源表上一个标识新行的 timestamp 列。有了这个条件，我们就可以通过重新执行 `INSERT INTO SELECT` 把新行流式写入目标表。

![Update-materializedsimple.png](https://clickhouse.com/uploads/Update_materializedsimple_125e068d05.png)

如果源表会发生更新和重复，事情就变得复杂一些。这种情况下，用户可能会把新行流式写入一张临时表（1）。然后目标表可以被流式写入一张新表，同时加一个检查以排除临时表里的结果（2）——这假设存在唯一的行标识符（下面的 `id`）。接着把临时表里的行插入这张新表（3）。这张新表随后可以作为该模型的最新版本对外暴露，例如通过 `EXCHANGE` 语句（[链接](https://clickhouse.com/docs/en/sql-reference/statements/exchange#exchange-tables)）。这个相当复杂的过程如下图所示：

![old-incremental.png](https://clickhouse.com/uploads/old_incremental_10d5efe4be.png)

这个过程需要**对数据做一次完整复制**，才能更新目标表。在历史上，这在 ClickHouse 里比[删除 mutation](https://clickhouse.com/blog/handling-updates-and-deletes-in-clickhouse)更受推荐，因为 mutation 的[资源开销更高](https://clickhouse.com/docs/en/cloud/bestpractices/avoid-mutations)（比简单的追加高）。然而，更轻量的删除的出现，让简化这个过程成为可能。下面展示新行仍然被流式写入临时表（1）。但这张临时表现在可以在插入新行之前，用于从既有目标表中删除行（使用新的 DELETE 语法）。这样就避免了复制数据，提供了一种更快的物化模型更新方式。

![delete-incremental.png](https://clickhouse.com/uploads/delete_incremental_7c3f2d8576.png)

注意：这里的临时表也可能只是一个子查询。使用一张表可以确保这个过程不受内存限制。

上面的逻辑仍然相当复杂：难道没有办法把这一过程封装起来、让它更简单吗？本简报的读者里如果有 dbt 用户，会立刻认出上述用例就是「[增量物化（Incremental Materializations）](https://docs.getdbt.com/docs/build/materializations#incremental)」——dbt 里的一种简单模型类型。因此，[dbt-clickhouse 插件](https://github.com/ClickHouse/dbt-clickhouse)正是使用了上面的流程，而轻量级删除方式现在是推荐做法。

轻量级删除的用例不止于增量模型……有人需要处理 [Kafka tombstone 消息](https://medium.com/@damienthomlutz/deleting-records-in-kafka-aka-tombstones-651114655a16)吗？我们很想听听轻量级删除是怎样改变你的工作流的！

> 💡 **译注**：这里真正省下的不是「删除」这一动作本身，而是「整表复制」。旧方案的第 2 步要把目标表全量读出、过滤、写入一张新表，成本与目标表的体积成正比，而且峰值磁盘占用会短暂翻倍——这也是为什么 `EXCHANGE` 方案在小表上很优雅，到了 TB 级就变成一次昂贵的批量作业。新方案把「覆盖旧行」拆成「标记删除 + 追加新行」两步，写入量只与变更量成正比，代价是把「读时过滤被删行」的开销分摊到后续每一次查询上，需要靠后台 merge 逐步回收。所以判断标准可以这样记：**变更比例低（几 % 以内）用 DELETE 方案；一旦单次变更覆盖了目标表的大部分行，整表重建反而更快**，因为此时过滤开销和 merge 压力会超过复制成本。

## 阅读清单

一些你可能错过、但我们很喜欢的读物：

1. [深入 Apache Parquet 与 ClickHouse——第 1 部分](https://clickhouse.com/blog/apache-parquet-clickhouse-local-querying-writing) 自 2013 年作为 Hadoop 的列式存储发布以来，Parquet 几乎已成为高效存储与检索的文件交换格式的代名词。在这个系列里，我们探索如何用 ClickHouse 读写这种格式，然后再深入 Parquet 的细节。对于更有经验的 Parquet 用户，我们还讨论了用 ClickHouse 写 Parquet 文件时可以采取的一些优化，以最大化压缩率，以及近期一些通过并行化优化读取性能的进展。
2. [我作为连续创业者产品经理的旅程](https://clickhouse.com/blog/my-journey-as-a-serial-startup-product-manager) 在这篇文章里，我们的产品副总裁 Tanya Bragin 分享了她的职业故事。用她自己的话说：「我经常被问到，我是怎么决定在创业公司做产品经理的，以及这些年学到了什么。事实是，我人生中并没有这样的计划——我是有点偶然地进入了产品管理这条职业道路。但这一路上我确实学到了一些东西，我会试着在这篇博客里总结要点。」
3. [加速 ClickHouse 中的 LZ4](https://clickhouse.com/blog/lz4-compression-in-clickhouse) 这篇博客最初发布于 2019 年。为了纪念 LZ 系列算法的作者 Abraham Lempel 与 Jacob Ziv 最近的离世，我们编辑并重新发布了它。人很容易以为每个新特性都是新发明，每次新发布都将改变市场。然而，作为一个行业，我们站在巨人的肩膀上。Jacob 对信息论（不止于压缩算法）的贡献，过去是、现在仍然是几代从业者与研究者的灵感来源。
4. [用 ClickHouse 与 Hex 构建实时分析应用](https://clickhouse.com/blog/building-real-time-applications-with-clickhouse-and-hex-notebook-keeper-engine) 作为世界上最快的分析型数据库，我们一直在寻找能帮用户快速轻松地在 ClickHouse 之上构建应用的理想工具。所以当 Hex.tech 宣布支持 ClickHouse 作为数据源时，我们很兴奋地看到了构建实时应用的可能性。这篇文章里，我们探索如何用 Hex.tech 收集数据，并为我们的应用「ClickHub」构建一个简单的概念验证。

## 即将举行的活动

把以下活动记进日历：

- **ClickHouse v23.4 发布网络研讨会**——4 月 26 日（周三）9 AM PDT / 6 PM CEST，[在这里注册](https://clickhouse.com/company/events/v23-4-release-webinar)。
- **纽约 ClickHouse Cloud 入门工作坊（名额有限！）**——4 月 26 日（周三）10 AM EDT，[在这里注册](https://clickhouse.com/company/events/2023-04-26-clickhouse-workshop-nyc)。
- **曼哈顿 ClickHouse 春季 Meetup**——4 月 26 日（周三）5:30 PM EDT，[在这里注册](https://www.meetup.com/clickhouse-new-york-user-group/events/292517734)。
- **Supabase + ClickHouse：结合 OLTP 与 OLAP 两个世界的优势**——5 月 2 日（周二）8:00 AM PDT，[在这里注册](https://clickhouse.com/company/events/2023-05-02-supabase-webinar)。
- **ClickHouse 入门工作坊 @ AWS 慕尼黑（名额有限！）**——5 月 3 日（周三）9 AM CEST，[在这里注册](https://clickhouse.com/company/events/2023-05-03-clickhouse-workshop-munich)。
- **用 ClickHouse 与 Hex 构建实时分析应用**——5 月 10 日（周三）9 AM PDT / 6 PM CEST，[在这里注册](https://clickhouse.com/company/events/2023-05-10-hex-webinar)。
- **柏林 ClickHouse Meetup**——5 月 16 日（周二）6 PM CEST，[在这里注册](https://www.meetup.com/clickhouse-berlin-user-group/events/292892466)。
- **巴塞罗那 ClickHouse Meetup**——5 月 23 日（周二）6 PM CEST，[在这里注册](https://www.meetup.com/clickhouse-barcelona-user-group/events/292892669)。

感谢阅读，下个月见。

---

## 总结

- **v23.3 的规模**：22 项新特性、14 项性能优化、61 个 bug 修复，其中轻量级删除 GA、并行副本、Grafana trace 可视化被单独点名。
- **轻量级删除 GA 后成为默认推荐路径**：`DELETE FROM table WHERE …` 取代 `ALTER TABLE … DELETE`，不再需要实验性开关。
- **增量更新物化模型的范式变了**：旧方案「全量复制 + `EXCHANGE`」，新方案「DELETE 命中行 + INSERT 新行」，写入成本从「表体积」降为「变更量」。
- **并行副本让查询性能随副本数扩展**：同一分片的多个副本并行处理不同数据子集，代价是更多机器参与同一条查询。
- **dbt 用户不必自己实现这套逻辑**：`dbt-clickhouse` 插件的 incremental materialization 已内置，且默认走轻量级删除。
- **适用边界要记牢**：变更比例低时 DELETE 方案显著更快；变更覆盖大部分行时，整表重建仍是更好的选择，因为过滤与 merge 开销会反超复制成本。
