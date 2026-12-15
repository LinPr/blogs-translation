# 西雅图 Meetup 纪要：微软最大规模网站资产如何用 ClickHouse 做自助式数据分析

> 原文标题：Seattle Meetup Report: Self-Service Data Analytics for Microsoft’s Biggest Web Properties with ClickHouse
> 原文链接：https://clickhouse.com/blog/self-service-data-analytics-for-microsofts-biggest-web-properties
> 发布日期：2023-03-27

---

## 核心要点

- 2023 年 1 月 18 日微软在雷德蒙德办公室举办 ClickHouse 社区 meetup，WebXT 团队展示了两个基于 ClickHouse 的分析产品：Titan 与 Microsoft Clarity。
- Titan 已开发 **两年半**，月活用户超过 **2,500 人**，每天接收 **10 万+ 次查询**，用来给微软内部数千名员工提供自助分析。
- 用 ClickHouse + Apache Superset 替换 Adobe Analytics、Interana（Scuba）等商业与自研工具组合，为团队**每年省下数百万美元的许可费**。
- Titan 的架构分三层：数据源引擎（Cosmos、Azure、实时流三种输入）、API 层（鉴权、防打爆、缓存）、Superset 驱动的交互式可视化。
- 关键优化都在查询侧：Joiner Optimizer 解决大数据 join，带来 **10 倍**查询提升；条件优化器先跑 `WHERE` 缩小数据量；时区优化器先选时间范围再套时间戳。
- 存储侧用 ZSTD 编码在部分表上省下 **50%** 空间，代价是查询变慢；删除用基于角色的回收/删除标记来记录待删数据，避免影响系统性能。

## 导读

这是一篇会议纪要，记录的是微软 WebXT 团队（Edge、Bing、MSN、Microsoft Advertising、Maps 等资产的家）在内部用 ClickHouse 搭建自助分析平台 Titan 的实践。它没有讲 ClickHouse 内部原理，讲的是「一个 2,500 人规模、每天 10 万次查询的内部工具，为什么要换掉商业产品、换掉之后赚到了什么」。对正在评估「自研分析平台 vs 买商业产品」的团队，这篇里的成本对比、需求清单和四个查询优化器能直接当作参考。

---

> 演讲视频：[ClickHouse Seattle Meetup —— Titan 与 Microsoft Clarity](https://www.youtube.com/watch?v=r1ZqjU8ZbNs)

2023 年 1 月 18 日，微软举办了一场 ClickHouse 社区 meetup，WebXT 团队在会上展示了两个使用 ClickHouse 的分析产品：Titan 和 Microsoft Clarity。团队分享了他们如何能在几秒内分析 PB 级数据，以及如何用几次点击就创建出自定义仪表盘。

数据与分析高级总监 Satish Manivannan 介绍了这两个产品，并讲述了 Titan 的愿景——为微软内部数千名员工提供自助式分析。

## Titan：微软的自助分析工具

WebXT 负责微软旗下一些规模最大的网站资产，包括 Edge 浏览器、Bing 搜索、MSN、Microsoft Advertising、Maps 等。这些资产产生 PB 级数据，分析对它们的成功至关重要。

WebXT 团队开发了 Titan，这是一个内部数据分析工具，能以高效灵活的方式支持自助式交互数据分析。Titan 已开发两年半，每月有超过 2,500 人使用，每天接收超过 10 万次查询。

团队选择 ClickHouse 作为分析方案的引擎，并搭配 Apache Superset 作为数据可视化工具。ClickHouse 和 Superset 都是开源技术，Manivannan 解释了为什么他们把这看作一项竞争优势。「我们不只是为微软的技术做贡献，我们还非常积极地拥抱开源社区，这样才能最好地与强劲的对手竞争。当然，我认为正是在这里，我们在众多方案中选中了 ClickHouse 这块金子。」Manivannan 说。

历史上团队一直在混用自研和第三方分析工具。切换到 ClickHouse 为团队省下了数百万美元的许可费。「我们用过 Adobe Analytics，也用过 Interana，也就是 Scuba。」Manivannan 解释说这些工具本身运行良好，但他们的需求在持续增长。「我们需要一个能自研的东西，这样才能更快地创新，跟上团队正在做的创新节奏。」

![image 1.png](https://clickhouse.com/uploads/image_1_968291e4d8.png)
_Titan 为微软数千名员工提供交互式分析，替换 Adobe Analytics 等第三方工具，省下数百万美元。_

## Titan 的高层需求

Titan 的核心目标是提供响应时间在秒级的自助分析。这样人们就能交互式地对数据切片、切块，并保存成仪表盘。这个工具还需要支持自定义指标、过滤器和列。用户分析、cohort 分析、A/B 测试、灵活的数据保留期等高级分析同样是重要需求。Manivannan 讨论了自由形式查询分析的挑战，并强调需要可扩展、高性能、高可用的基础设施。

![Microsoft Titan image 2.png](https://clickhouse.com/uploads/image_2_f073986f73.png)
_ClickHouse 之所以被选为 Titan 的引擎，是因为它满足了全部高层需求。_

Manivannan 解释说，ClickHouse 在满足其中许多需求上是非常出色的选择，因为它的速度快、成本效益高。「ClickHouse 满足其中很多条。它确实快。我们还做了一些自定义优化。所以我们主要的标语是：更快、更便宜……ClickHouse 承担了很大一部分，满足了我们对数据的多样化需求。」

他还特别提到 ClickHouse 内置的 telemetry 能力，让监控数据用量和存储变得更方便。

![Microsoft Titan image 3.png](https://clickhouse.com/uploads/image_3_bb933869cc.png)
_Titan 平台包含数千个追踪 KPI 的仪表盘、自定义 issue 构建、用户分析功能和 A/B 测试能力。_

## ClickHouse 作为 Titan 的数据引擎

WebXT 团队首席软件工程经理 Lin Tang 介绍了 Titan 架构的高层概览：由数据源引擎、API，以及 Superset 驱动的交互式可视化组成。数据源引擎有三个主要输入：Cosmos、Azure 和实时流式场景。

Bing 有大量多样化且昂贵的查询，为此配置了由数百台机器组成的集群来支撑查询需求。ClickHouse 被用作数据引擎，他们搭了多个集群，并用 ZooKeeper 做 ClickHouse 集群管理。

{{< figure src="/images/posts/clickhouse/blog-0825-self-service-data-analytics-for-microsofts-biggest-web-properties/01-flow.svg" caption="Titan 的四段串联：三类数据源汇入数据源引擎，交由 ClickHouse 集群执行查询，API 层负责鉴权、限流与缓存（低峰期预缓存），最终由 Superset 呈现为交互式仪表盘。" >}}

![Microsoft Titan image 4.png](https://clickhouse.com/uploads/Microsoft_Titan_image_4_8e9ae8f7a0.png)
_Titan 架构由数据源引擎、API 和 Superset 驱动的交互式可视化组成。_

API 的职责是提供鉴权，并避免请求洪水冲垮后端数据库。他们还查询微软内部 API 来获取实验场景的信息。为了避免每个查询都打到后端数据库，他们实现了缓存：在低负载时段预缓存数据，然后在自定义仪表盘上直接展示。

Tang 接着讲了他们如何改造 Superset，加入查询构建器和可视化，其中包括一个采样功能，让用户可以在采样数据和原始数据之间轻松切换。

## ClickHouse 的优化技巧

演讲也覆盖了围绕 ClickHouse 的优化，包括一条准实时管道（从生产服务采集信号）以及内置的查询优化器（用于提升查询性能）。Joiner Optimizer 用来应对大数据 join 的挑战，带来了 **10 倍**的查询提升。条件优化器先执行一次 "where" 预筛选条件，缩小数据规模、缩短处理时间。时区优化器先选出数据范围，再套用时间戳，对查询性能有很好的改善。

![Microsoft Titan image 5.png](https://clickhouse.com/uploads/Microsoft_Titan_image_5_14cd6743c6.png)
_Titan 基于 ClickHouse 的准实时数据管道。_

存储效率也被讨论到，需要优化存储以提升性能。Tang 解释说 Titan 用基于角色的回收与删除来记录哪些数据需要被删除，从而在不影响系统性能的前提下高效完成删除。ClickHouse 丰富的编码选项同样被提到，实测 ZSTD 在部分表上带来 **50%** 的空间节省，代价是查询性能变慢。

> 💡 **译注**：这里的取舍逻辑值得记下——压缩率与查询速度不是可以同时优化的两个指标。ZSTD 级别越高，扫描时要解压的 CPU 开销越大，所以「省 50% 空间」的收益必须拿具体表的使用频率来换：冷表、按分区整体过期的表适合上高压缩；热表、被高频点查的表反而应该降级编码，用空间换 CPU。同理，删除走「标记 + 后台回收」而不是同步删，也是在把成本从写路径挪到后台，保持前台查询稳定。

这场在微软举办的 ClickHouse 社区 meetup，让人看到了 Titan 和 Microsoft Clarity 这两个基于 ClickHouse 的产品是如何成功落地的。活动也凸显了数据对微软成功的重要性，并展示了自助分析如何为组织创造价值。

## 更多信息

- 这场演讲发表于 2023 年 1 月 18 日在雷德蒙德微软办公室举办的 [ClickHouse 社区 Meetup](https://www.meetup.com/clickhouse-seattle-user-group/events/290310025/)。
- 想了解 ClickHouse 如何在 Microsoft Clarity（面向网站所有者的免费行为分析产品）中发挥作用，可以看我们的[另一篇 meetup 纪要](https://www.clickhouse.com/blog/petabyte-scale-website-behavior-analytics-using-clickhouse)。

## 总结

- **自研 vs 采购的判据是「需求还会不会涨」**：Adobe Analytics 和 Scuba 本身没坏，是需求增长的速度超过了外部产品的迭代节奏。当分析能力变成产品竞争力的一部分时，能自己改的引擎比功能更全的引擎更有价值。
- **规模数字值得记住**：2,500 月活、每天 10 万+ 查询、PB 级数据、秒级响应——这套组合说明 ClickHouse 在「内部 BI 工具」这个场景里的容量远高于常见认知。
- **API 层是必要的缓冲，不是多余的中间件**：鉴权、防打爆、低峰期预缓存，这三件事都不该由数据库承担，但它们直接决定数据库能不能稳定。
- **四个优化器的共同思路是「先缩小输入」**：join 重排、条件前置、时区先选范围，本质都是在执行前砍掉不必要的数据量，而不是在执行中提速。
- **编码与删除策略都是成本转移**：ZSTD 用 CPU 换空间，角色化删除用后台任务换前台稳定，两者都要按表的冷热分别决策。
- **适用边界**：这是一篇会议纪要，讲的是结论和数字，没有给出可复现的配置或 schema 细节；要落地这些优化器思路，应当结合官方文档中的数据跳过索引与 join 算法选型章节。
