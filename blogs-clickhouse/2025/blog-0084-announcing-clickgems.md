# 宣布 ClickGems：为 RubyGems 提供免费分析

> 原文标题：Announcing ClickGems: Free analytics for RubyGems
> 原文链接：https://clickhouse.com/blog/announcing-clickgems
> 发布日期：2025-10-02
> 原文作者：The ClickHouse, Ruby Central and Metabase teams

---

## 核心要点

- ClickGems（[clickgems.clickhouse.com](https://clickgems.clickhouse.com/)）正式上线，为 RubyGems 生态提供免费分析。
- 覆盖 **20 万+ 个 gem**，数据从 **2017 年至今**，累计 **2000 亿+ 次下载**。
- 站点复用了 ClickPy 的代码库，开发工作放在 `ClickHouse/clickpy` 仓库的 `clickgems` 分支上。
- 每一个可视化背后都是一条 SQL：点图表右上角的链接图标即可跳到 SQL Playground，看到查询并直接对原始数据运行。
- 查询速度靠 **Materialized View** 在写入时预聚合来保证。
- 与 Metabase 合作新增「可分享图表」：任意 gem 或包页面都能把图表导出并嵌入网站、文档或博客；ClickGems、ClickPy、SQL Playground 等共用一个 ClickHouse Cloud 部署，靠 **compute-compute separation** 隔离资源。

## 导读

Ruby Central 团队此前问 ClickHouse 能否把公开的 RubyGems 下载统计放进一个公开的 ClickHouse 实例，让开源社区自己分析这些数据；ClickHouse 帮了忙，再往前一步，就有了 ClickGems 这个专门的分析站点。这篇博文交代了站点的规模（20 万+ gem、2000 亿+ 下载）、它与 ClickPy 的代码复用关系、性能怎么来的（写入时预聚合的 Materialized View），以及新加的 Metabase 可分享图表。读完之后你能知道这套公开分析应用是怎么搭起来的，也能顺着图表背后的 SQL 自己动手改。

---

几个月前，Ruby Central 团队受到我们在 [ClickPy](https://clickpy.clickhouse.com/) 上所做工作的启发，问我们能否把公开的 RubyGems 下载统计加载到一个公开的 ClickHouse 实例里。目标很简单：让开源社区更容易分析这些数据。[我们很乐意帮忙](https://clickhouse.com/blog/announcing-ruby-gem-analytics-powered-by-clickhouse)——支持开源项目一直是我们的优先事项，而我们也喜欢处理那些能展示 ClickHouse 能力的大规模真实数据集。

把这个数据集搬进我们的 [SQL Playground](https://sql.clickhouse.com/?query_id=HVMKR3JXFT4DA8NMAPGXKM) 之后，我们决定再往前走一步，为 RubyGems 社区做一个专门的分析站点。

今天，我们推出 [ClickGems](https://clickgems.clickhouse.com/)——一个为 RubyGems 提供分析能力的新平台。你可以在这里浏览 20 多万个 gem 的下载统计，数据覆盖 2017 年至今，下载总量超过 2000 亿次。

## ClickGems 是什么？

ClickGems 是一个网站，目标是让 Ruby 开发者能对自己常用的 gem 做深入分析。

![clickgems-1.png](https://clickhouse.com/uploads/clickgems_1_7d1b56c822.png)

ClickGems 与 ClickPy 的目标一致，所以我们决定复用同一套代码库。目前开发工作放在 ClickPy GitHub 仓库的一个[专门分支](https://github.com/ClickHouse/clickpy/tree/clickgems)上，如果日后有必要，我们可能会把它 fork 出来。

如果你用过 ClickPy，ClickGems 会让你觉得很熟悉——设计风格和功能是一样的。首页展示全局统计，比如热门 gem 最近的发版情况、以及排名靠前的仓库。

从这里点击任意一个 gem 就能打开它的详情页。每个 gem 页面都包含图表和指标，例如随时间变化的下载量、按国家划分的下载量。

![clickgems-2.png](https://clickhouse.com/uploads/clickgems_2_0bf618d631.png)

## 我们如何构建可视化

每个可视化都由一条 SQL 查询驱动，点击右上角的链接图标就能看到这条查询。这会打开 SQL Playground，你可以在那里查看查询、并把它对原始数据跑一遍。你可以拿它当起点，构建自己的可视化。

为了保证执行速度，我们使用 ClickHouse 的 Materialized View，在数据写入时就做预聚合。关于我们如何为 ClickGems 搭建这些 Materialized View 来加速查询，细节见我们[上一篇博文](https://clickhouse.com/blog/announcing-ruby-gem-analytics-powered-by-clickhouse#materialized-views)。

![CleanShot 2025-10-02 at 21.16.22@2x.png](https://clickhouse.com/uploads/Clean_Shot_2025_10_02_at_21_16_22_2x_fd970c0daa.png)

> 💡 **译注**：为什么这里一定要用 Materialized View 而不是「查询时现算」？因为 ClickGems 面向的是无登录的公开流量，任何一个访客点开任意 gem 详情页都会触发一串聚合查询，按天、按国家拆分的下载量如果每次都在原始明细上扫一遍，2000 亿行的体量再快也会把交互体验拖垮。Materialized View 把聚合从「读取时」挪到了「写入时」——数据落盘的时候顺手把天级、国家级的结果算好，读的时候只查一张小得多的目标表。代价是写入路径变重、且只能回答你预先定义好的问题，这正是公开分析站点愿意做的取舍：查询模式高度可预测，就用空间换延迟。

## 新功能：可分享的图表

在构建 ClickGems 的过程中，我们有机会与 [Metabase](https://www.metabase.com/) 合作，它提供了在任何地方托管和嵌入图表的能力。在他们的支持下，我们把这套功能同时加到了 ClickGems 和 ClickPy 上。

现在，从任意 gem 或包的页面出发，你都可以导出一张图表，直接嵌进自己的网站、文档、博客或项目主页。分享使用趋势、展示你喜欢的库带来了什么影响，变得很容易。

![clickgems-gif.gif](https://clickhouse.com/uploads/clickgems_gif_03e56b5954.gif)

## ClickGems 的运行基础

ClickGems 和 ClickPy，以及其他公开演示（比如我们的 SQL Playground 和 AgentHouse），都由同一个 ClickHouse Cloud 部署支撑。

这套统一的基础设施让我们能在管理海量数据和多种用例的同时，把基础设施与维护成本压得相当低。ClickHouse 既能吞下大规模写入、又能同时处理大量并行查询，这才让这种做法成立。

我们还决定利用 ClickHouse Cloud 的 [compute-compute separation（计算与计算分离）](https://clickhouse.com/blog/introducing-warehouses-compute-compute-separation-in-clickhouse-cloud)，为 ClickPy 和 ClickGems 网站各分配专用资源。这个架构决策保证了某个服务的用量高峰——比如 ClickGems 查询量突然暴涨——不会影响其他服务（如 ClickPy 或我们其他公开演示）的性能与可用性。这让所有分析平台上的用户都能获得流畅一致的体验。

下面是这套部署的高层概览。

![clickgems-diagram.jpg](https://clickhouse.com/uploads/clickgems_diagram_c7822f23bd.jpg)

> 💡 **译注**：compute-compute separation 在这里解决的不是「省钱」，而是「噪声邻居」。多个公开演示共用一个部署时，共享存储和元数据很划算，但计算资源如果也共享，一个被刷屏的站点会把 CPU 和内存吃光，连累其他站点。把计算拆成互相独立的 warehouse、只共享底层的对象存储与 catalog，就得到一种中间态：数据不用复制多份，但每个服务有自己的算力水位，可以单独扩缩、单独暂停。

## 试试 ClickGems！

看到 ClickHouse、Ruby Central 和 Metabase 三个组织走到一起，为开源社区提供一个功能完整的分析应用，这很让人兴奋。

我们邀请你现在就去 [ClickGems](https://clickgems.clickhouse.com/) 看看你常用的 gem 表现如何。我们也非常欢迎反馈和贡献——如果有问题、建议或想法，随时在 ClickPy 的 GitHub 仓库里开一个 [issue](https://github.com/ClickHouse/clickpy/issues)。

---

## 总结

- **规模**：20 万+ gem、2017 年至今、2000 亿+ 次下载，全部可交互查询，无需登录。
- **复用而非重写**：ClickGems 直接在 ClickPy 的代码库上开分支，UI、指标口径与交互逻辑完全一致，省掉了重复开发。
- **性能来自写入时预聚合**：Materialized View 把按天、按国家的聚合提前算好，代价是写入变重、且只能回答预设好的问题——对查询模式可预测的公开分析站点来说是合算的取舍。
- **一张图就是一条 SQL**：每个 chart 都能跳转到 SQL Playground 看到原始查询，可视化和数据之间没有黑箱。
- **共享部署 + 计算隔离**：多个公开演示共用一套 ClickHouse Cloud 和同一份数据，靠 compute-compute separation 隔离算力，避免一个站点的流量高峰拖垮其它站点。
- **边界**：这是面向社区的免费工具，不承诺 SLA；想自己复刻的话，数据集接入方式和 Materialized View 定义都在上一篇博文里有说明。
