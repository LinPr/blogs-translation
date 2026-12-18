# ClickHouse 在 Percona Live 2019

> 原文标题：ClickHouse at Percona Live 2019
> 原文链接：https://clickhouse.com/blog/click-house-at-percona-live-2019
> 发布日期：2022-07-12
> 原文作者：ClickHouse Editor

---

## 核心要点

- [Percona Live](https://www.percona.com/live/19/) 2019 年的美国站办在德克萨斯州奥斯汀的一处滨水场地，天气很热，参会者是开源数据库领域的专家。
- 官方对社区状态给出的判断很直接：ClickHouse 已成为「值得专门讲一场、至少也要拿来比较或引用」的常见数据库产品，而[两年前](https://clickhouse.com/blog/click-house-at-percona-live-2017)大家还在问「ClickHouse 是个啥」。
- 全场与 ClickHouse 相关的演讲覆盖六七个方向：与 MariaDB ColumnStore 的列式对比、ClickHouse 新版本为何更快、入门教程、基于 ClickHouse 源码的 TiFlash、MySQL 数据复制到分析系统、时序存储选型、以及一个真实落地案例。
- VirtualHealth 的 Alexey Rubin 结论：ClickHouse 明显更快，MariaDB ColumnStore 对 MySQL 用户更熟悉。
- PingCAP 的 Ruoxi Sun 介绍 TiFlash——基于 ClickHouse 源码的 TiDB 列式分析扩展，提供类似 [MergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree/) 的表引擎、挂到 TiDB 复制链路、并带面向近期更新的行式内存缓存；当时 PingCAP **没有开源计划**。

## 导读

这是 2019 年 Percona Live 美国站的活动回顾，也是这组文章里信息密度最高的一篇：它不只是列了讲者和照片，还顺手记下了每条演讲的结论。值得注意的是两点——一是 ClickHouse 在这类会议上的角色变了，从「这是什么」变成「默认的比较基准」；二是它开始被别的数据库**当作源码基础**复用（TiFlash），这是开源项目影响力的另一种刻度。读完你会知道 2019 年这个生态里谁在讲什么、两个列式引擎的取舍在哪里，以及 TiFlash 与 ClickHouse 到底是什么关系。

---

今年 [Percona Live](https://www.percona.com/live/19/) 的美国站办在德州奥斯汀一处漂亮的滨水场地，用相当炎热的天气接待了开源数据库领域的专家们。ClickHouse 社区无疑在成长：它已经成为一个常见的数据库产品，人们会专门为它做一场演讲，或者至少在演讲里拿它比较、引用；而[仅仅两年前](https://clickhouse.com/blog/click-house-at-percona-live-2017)，情况更像是「ClickHouse 是个啥？」。

来自 VirtualHealth 的 Alexey Rubin 比较了两个列式数据库：ClickHouse 与 MariaDB Column Store。结论并不意外——ClickHouse 明显更快，而 MariaDB 对 MySQL 用户更熟悉；不过其中的细节很有用。

![2019-percona-live-1.jpeg](https://clickhouse.com/uploads/2019_percona_live_1_af335ac04a.jpeg)

来自 Yandex 的 Alexey Milovidov 演示了 ClickHouse 在最近几个版本里究竟是怎样变得更快。

![2019-percona-live-2.jpeg](https://clickhouse.com/uploads/2019_percona_live_2_65101a2d4b.jpeg)

来自 Altinity 的 Alexander Zaitsev 与 Robert Hodges 做了一场 ClickHouse 入门教程：加载演示数据集，然后在上面跑贴近真实的查询，并额外做了些变化来展示可能的查询优化技巧。[幻灯片](https://www.percona.com/live/19/sites/default/files/slides/Making%20HTAP%20Real%20with%20TiFlash%20--%20A%20TiDB%20Native%20Columnar%20Extension%20-%20FileId%20-%20174070.pdf)。此外，Altinity 还赞助了 Expo Hall 里的 ClickHouse 展台，那里成了对 ClickHouse 感兴趣的人在演讲之外聊天的一个方便去处。

![2019-percona-live-3.jpeg](https://clickhouse.com/uploads/2019_percona_live_3_1e5bfcf029.jpeg)

来自 PingCAP 的 Ruoxi Sun 介绍了 TiFlash——基于 ClickHouse 源码、面向 TiDB 分析场景的列式扩展。基本上，它提供了一个类似 [MergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree/) 的表引擎，该引擎接入了 TiDB 的复制链路，并带有一个面向近期更新的、对行式友好的内存缓存。遗憾的是，PingCAP 当时并没有把 TiFlash 开源的打算。[幻灯片](https://www.percona.com/live/19/sites/default/files/slides/Making%20HTAP%20Real%20with%20TiFlash%20--%20A%20TiDB%20Native%20Columnar%20Extension%20-%20FileId%20-%20174070.pdf)。

![2019-percona-live-4.jpeg](https://clickhouse.com/uploads/2019_percona_live_4_16f9e05dec.jpeg)

来自 Percona 的 Jervin Real 与 Francisco Bordenave 也在演讲中涉及了 ClickHouse，内容是在 MySQL 兼容的存储方案之间搬运与复制数据的综述。[幻灯片](https://www.percona.com/live/19/sites/default/files/slides/Replicating%20MySQL%20Data%20to%20TiDB%20For%20Real-Time%20Analytics%20-%20FileId%20-%20187672.pdf)。

![2019-percona-live-5.jpeg](https://clickhouse.com/uploads/2019_percona_live_5_3d99984c08.jpeg)

来自 Percona 的 Marcos Albe 在一场「关系型之外」的演讲中，由 ClickHouse 代表列式存储系统。

![2019-percona-live-6.jpeg](https://clickhouse.com/uploads/2019_percona_live_6_7300eeb56b.jpeg)

来自 Percona 的 Jervin Real 展示了一个在实践中应用 ClickHouse 的真实案例。该案例大量涉及手工操作分区——希望听众已经理解，这是一种可选项，但对大多数使用场景而言并不算最佳实践。[幻灯片](https://www.percona.com/live/19/sites/default/files/slides/Low%20Cost%20Transactional%20and%20Analytics%20With%20MySQL%20and%20Clickhouse,%20Have%20Your%20Cake%20and%20Eat%20It%20Too!%20-%20FileId%20-%20187674.pdf)。

![2019-percona-live-7.jpeg](https://clickhouse.com/uploads/2019_percona_live_7_d9aed7c2ba.jpeg)

来自 ITSumma 的 Evgeny Potapov 梳理了时序存储的现代可选方案，并再次确认 ClickHouse 在这一领域同样处于领先位置。

![2019-percona-live-8.jpeg](https://clickhouse.com/uploads/2019_percona_live_8_f08808182d.jpeg)

活动地点位于美国中部，这为来自东海岸和西海岸的人提供了同等的机会，而其他国家的参会者也相当显眼。他们带来的内容一如既往地是第一流水准。

![2019-percona-live-9.jpeg](https://clickhouse.com/uploads/2019_percona_live_9_5cc913c105.jpeg)

活动之后的奥斯汀。

![2019-percona-live-10.jpeg](https://clickhouse.com/uploads/2019_percona_live_10_2ce9bb43d8.jpeg)

> 💡 **译注**：TiFlash 为什么要在 TiDB 里塞一个「类似 MergeTree 的表引擎」，而不是直接跑 ClickHouse？关键在于两者的取舍位置不同。TiDB 的存储层是 TiKV，数据按范围分片、以行式存储，天然适合点查与事务，但做大范围聚合扫描时要读出整行，代价极高。TiFlash 的做法是在 TiKV 之上再挂一个列式副本：写入仍然走 Raft 复制链路（所以和 TiKV 保持事务一致），但副本在本地按列组织并另建一套对近期更新友好的行式内存缓存——因为 Raft 日志里频繁的小更新如果直接落成列存文件，会产生大量碎块。这套「列存主体 + 行式增量层」的组合，正是 ClickHouse 的 MergeTree 家族用「分区 → 排序键 → part 合并」来解决的问题，区别只在于 ClickHouse 让后台 merge 慢慢消化，而 TiFlash 需要即时可读。理解了这一点，也就理解了为什么 TiFlash 是「基于 ClickHouse 源码」而不是「调用 ClickHouse」：它复用的是一套列式存储与向量化执行的实现经验，而不是一个可以直接托管的外部服务。

---

## 总结

- 活动基本信息：Percona Live 2019 美国站，德州奥斯汀滨水场地；与 ClickHouse 相关的演讲有六七个方向，覆盖对比、内核、入门、衍生项目与真实案例。
- 社区状态的变化是本文主线：2017 年大家问「ClickHouse 是什么」，2019 年它已默认成为列式分析的比较基准——这个结论由「每场演讲都要提到它」本身支撑，而不是某个跑分。
- 两个列式引擎的取舍：ClickHouse 明显更快，MariaDB ColumnStore 对 MySQL 用户更熟悉；选型时这是「性能」对「迁移成本」的权衡，不是纯技术优劣。
- TiFlash 是基于 ClickHouse 源码、接在 TiDB 复制链路上的列式扩展，提供类 MergeTree 表引擎与行式内存缓存；原文记录当时 PingCAP 无开源计划——这是 2019 年的状态，后续演进请以最新资料为准。
- 官方对「手工操作分区」这个案例给了一个明确的定性：那是可选做法，不是大多数场景的最佳实践。
- 页头发布日期 2022-07-12 是博客归档时间戳，真实活动时间是 2019 年。
