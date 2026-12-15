# ClickHouse 在 Analysys A10 2018 大会

> 原文标题：ClickHouse at Analysys A10 2018
> 原文链接：https://clickhouse.com/blog/click-house-at-analysys-a10-2018
> 发布日期：2022-07-12
> 原文作者：ClickHouse Editor

---

## 核心要点

- Analysys A10 是 2018 年 10 月 26–27 日在北京举办的大数据会议，ClickHouse 团队首次以参会方身份与技术管理者、分析师和企业 IT 从业者同场。
- 连续第二年，Sundy Li（李本旺）与 Winter Zhang（张健）组成的同一支队伍在 Analysys OLAP 大赛中获胜，方案核心就是 ClickHouse，赛题是尽可能快地计算复杂营销漏斗。
- 会议第二天有两场 ClickHouse 技术演讲：Alexey Milovidov 讲内部实现，Sundy Li 讲他们如何用 ClickHouse 赢下 OLAP 大赛。
- 这是官方归档的一篇活动流水记录，原文只有四段文字与四张现场照片，没有技术细节。
- 会后第二天在北京还有一场专门的 ClickHouse 社区 meetup，官方表示会另写一篇回顾。

## 导读

这是一篇 2018 年的活动回顾，篇幅很短：Analysys A10 大会在北京办了两天，ClickHouse 团队摆了展台、做了两场演讲，而一对中国开发者连续两年用 ClickHouse 拿下了同场的 OLAP 竞赛冠军。它的价值不在技术细节——原文也没给——而在于它记录了 ClickHouse 进入中国市场早期的一个具体场景：一个开源分析数据库是先在竞赛和线下交流里被一部分开发者验证、才逐渐扩散开来的。读完你会知道这次活动发生了什么，以及为什么「同一个组合连着两年赢同一道题」比任何基准测试都更有说服力。

---

[Analysys A10](https://event.analysys.cn/pc/2018/index.html) 是一场大型大数据会议，于 10 月 26–27 日在北京举行。中国人口规模巨大，因此产生的数据量也大，大数据产业需求非常旺盛。ClickHouse 团队很荣幸能参与这场活动，与来自中国各家企业的管理者、分析师和 IT 从业者同场交流。

每年 Analysys 还会组织 OLAP 竞赛。连续第二年，由 Sundy Li（李本旺）和 Winter Zhang（张健）组成的同一支队伍以 ClickHouse 作为方案核心赢下了比赛。他们的赛题是：尽可能快地计算出复杂的营销漏斗。

Sundy Li（李本旺）从 William Kwok（郭炜）手中接过 Analysys OLAP 大赛 2018 的获奖证书：

![2018-analysys-a10-1.jpeg](https://clickhouse.com/uploads/2018_analysys_a10_1_3961e7477b.jpeg)

会议第一天我们主要在 ClickHouse 展台与来访者交流，第二天则有两场关于 ClickHouse 的技术演讲。

Alexey Milovidov 演示 ClickHouse 及其内部工作原理：

![2018-analysys-a10-2.jpeg](https://clickhouse.com/uploads/2018_analysys_a10_2_a6f5ae16c0.jpeg)

Sundy Li（李本旺）向听众讲解他们如何用 ClickHouse 赢下 OLAP 竞赛：

![2018-analysys-a10-3.jpeg](https://clickhouse.com/uploads/2018_analysys_a10_3_59783e577d.jpeg)

> 💡 **译注**：为什么「营销漏斗」会成为 OLAP 竞赛的题面？因为漏斗计算几乎是分析型数据库最难的组合拳之一：它要求按用户 ID 做去重计数（`uniq` 类聚合），又要按时间窗口和步骤顺序做条件过滤，中间还常常要 join 用户属性表——每一步都会放大计算量和内存压力。同一支队伍连续两年用同一套技术栈赢下同一道题，比任何「每秒多少行」的基准都更能说明问题：它证明的不是某个峰值指标，而是这套引擎在**真实业务查询形态**下的稳定表现。这也是 ClickHouse 早期在中国传播的典型路径——先在竞赛和线下交流里被一小批开发者亲手验证，再通过口碑扩散，而不是靠厂商的市场投放。

A10 之后第二天，北京还有一场专门的 ClickHouse 社区 meetup，不过那值得单独写一篇回顾。

Analysys A10 会后派对：

![2018-analysys-a10-4.jpeg](https://clickhouse.com/uploads/2018_analysys_a10_4_ad74c56050.jpeg)

---

## 总结

- 事件本身只有三件事：2018 年 10 月 26–27 日北京 Analysys A10 大会、ClickHouse 展台与两场演讲、以及同场 OLAP 竞赛的冠军方案基于 ClickHouse。
- **连续两年同一组合夺冠**是这篇短文的全部技术含量所在：营销漏斗这类查询同时压去重、窗口与 join，能稳定赢下它说明引擎在真实业务形态下可复现，而不是某次跑分。
- 原文没有给出任何查询、Schema 或耗时数字，任何补充的性能结论都属于编造，读的时候要守住这条线。
- 文中的中文姓名按原文给出的「英文名（中文名）」形式保留，这是当年国内开发者常用的署名方式。
- 这篇属于活动流水记录，价值在于为 ClickHouse 进入中国市场的早期时间线提供一个可核对的锚点。
