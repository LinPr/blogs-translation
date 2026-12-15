# 2018 年 1 月 27 日北京 ClickHouse 社区聚会

> 原文标题：ClickHouse Community Meetup in Beijing on January 27, 2018
> 原文链接：https://clickhouse.com/blog/click-house-community-meetup-in-beijing-on-january-27-2018
> 发布日期：2022-07-12

---

## 核心要点

- 首届中国 ClickHouse 社区聚会于 2018 年 1 月 27 日在北京举办，到场人数超过 150 人。
- 起因是一场由 Analysys（易观）在中国组织的 OLAP 算法竞赛，冠军团队以 ClickHouse 作为方案核心，成绩公布后引发国内开发者对 ClickHouse 的关注。
- 主会场连续进行了 6 个多小时，是当时全球历次 ClickHouse Meetup 中强度最高的一场，另有会前会和会后派对。
- 议题覆盖 ClickHouse 入门与 Yandex 内部历史、生产环境迁移经验、稀疏索引等内部实现、中国本地公司的落地案例，以及 Splunk 生态集成。
- 本地公司代表的演讲使用中文，因为中国 IT 从业者的英文阅读能力通常强于听说能力，语言障碍是这场聚会刻意绕开的问题。

## 导读

这篇文章记录了 ClickHouse 在中国第一次社区聚会的前因后果。它先交代动机——一场国内 OLAP 算法竞赛让 ClickHouse 进入公众视野，再逐场回顾议题内容：从 Alexey Milovidov 的入门与历史，到 Alexander Zaitsev 的迁移实战，再到 Sina、Dataliance、Splunk 等公司的真实用法。读者能从中看到 2018 年初 ClickHouse 在中国的采用程度、关注点分布，以及官方团队当时公布的路线图方向。

---

去年，Analysys 在中国组织了一场 OLAP 算法竞赛。在比赛中取得最好成绩并夺冠的队伍，正是把 ClickHouse 作为方案核心的那一支。其他队伍大多使用不同的技术栈，当时对 ClickHouse 了解并不多。最终结果公布后，许多参与过或关注过这场竞赛的国内开发者都迫切想进一步了解 ClickHouse。正是这股兴趣的升温，最终促成了第一届中国 ClickHouse 社区聚会，地点设在北京。

Analysys 的 CTO William Kwok 致欢迎辞——他个人在促成这次活动上发挥了巨大作用：

![2018-clickhouse-meetup-beijing-1.jpeg](https://clickhouse.com/uploads/2018_clickhouse_meetup_beijing_1_90596ae46f.jpeg)

与之前全球各地的聚会相比，这大概是强度最高的一场 ClickHouse Meetup。主体环节连续进行了 6 个多小时，同一天还安排了会前会和会后派对。周六当天到场的人数远超 150 人。

听众正在听 Alexey Milovidov 介绍 ClickHouse：

![2018-clickhouse-meetup-beijing-2.jpeg](https://clickhouse.com/uploads/2018_clickhouse_meetup_beijing_2_1a78270668.jpeg)

Alexey Milovidov 以一段关于 ClickHouse 的入门演讲开启了主会场环节，内容涉及它在 Yandex 内部的使用情况，以及它如何一步步发展为开源分析型 DBMS（[幻灯片](https://presentations.clickhouse.com/meetup12/introduction/)）。

Alexander Zaitsev 关于迁移到 ClickHouse 的实战演讲：

![2018-clickhouse-meetup-beijing-3.jpeg](https://clickhouse.com/uploads/2018_clickhouse_meetup_beijing_3_ee7e8d2dc2.jpeg)

Alexander Zaitsev 分享了他迁移到 ClickHouse 的大量经验。他当时就职的广告公司 LifeStreet，是 Yandex 之外最早在生产环境中从其他分析型 DBMS 切换到 ClickHouse 的公司之一。后来 Alexander 还联合创办了 Altinity，这家公司专门帮助其他企业迁移到 ClickHouse，并有效地用它达成业务目标。演讲覆盖了许多具体话题，对正处于迁移过程中或仅是在考虑迁移的团队都相当重要（[幻灯片](https://presentations.clickhouse.com/meetup12/migration.pptx)）。

Alexey Zatelepin 讲解 ClickHouse 稀疏索引的工作方式及其他实现细节：

![2018-clickhouse-meetup-beijing-4.jpeg](https://clickhouse.com/uploads/2018_clickhouse_meetup_beijing_4_5176b12961.jpeg)

Alexey Zatelepin 的技术演讲着重让工程师理解：ClickHouse 在 OLAP 负载下为什么这么快，以及如何利用它的设计和核心特性——主索引（primary index）、副本（replication）和分布式表（distributed tables）——来获得出色的性能与可靠性（[幻灯片](https://presentations.clickhouse.com/meetup12/internals.pdf)）。

Jack Gao 用中文对 ClickHouse 及其使用场景做了全面梳理：

![2018-clickhouse-meetup-beijing-5.jpeg](https://clickhouse.com/uploads/2018_clickhouse_meetup_beijing_5_9100d1f029.jpeg)

在这次聚会以及整个商务行程的其余时间里我们了解到，实际上中国已经有很多公司在使用或认真评估 ClickHouse，用于自家产品的一部分，或用于内部数据分析。其中有三家做得足够久、足够深入，可以完整地讲一讲他们的进展和经验。

在中国，总体而言，尤其是在北京，英语能力的普及程度并不高。从事 IT 行业的中国人必须掌握足够的英语来读文档，但这并不意味着他们能流畅地进行英文对话或听懂英文口语。因此，本地公司代表的演讲都使用中文。

Jack Gao 曾是 DBA，现在是新浪（国内主要社交网络之一）的分析师。他把演讲的相当一部分用于梳理对大多数 ClickHouse 用户都至关重要的基础话题。这部分内容与前面的演讲有一定重叠，但这次是用中文讲的。此外，他不仅讲了 ClickHouse 在新浪的使用场景，也介绍了其他公司公开的案例。从现场反应看，这是整场聚会中最有用的一场演讲——内容普适、没有语言障碍、呈现也极为出色。我们甚至不得不牺牲原定的短暂休息，好给 Jack 多留一些时间（[幻灯片](https://presentations.clickhouse.com/meetup12/power_your_data.pdf)）。

来自 Dataliance / UltraPower 的 Yang Xujun 介绍了他们为什么决定放弃「在 Apache Hadoop / Spark 上离线生成报表再导出到 MySQL」的做法，转向 ClickHouse。简而言之：Hadoop 太慢、太笨重（[幻灯片](https://presentations.clickhouse.com/meetup12/telecom.pdf)）。这家公司为中国的电信企业提供外包数据分析平台。

> 💡 **译注**：这条迁移路径在 2018 年前后非常典型——Hadoop/Spark 擅长批量离线计算，但端到端延迟以小时计，且运维链路长；把结果导回 MySQL 又受限于单机写入和查询并发。ClickHouse 把「预聚合结果」换成「原始明细列存 + 向量化扫描」，省掉了导出环节，代价是必须接受它的 SQL 子集和批量写入模型。

这听起来可能理所当然，但中国庞大的人口产生了海量的待存储、待处理数据。因此，主要服务中国本地市场的 IT 公司，其处理的数据量往往能与全球最大的那些公司相提并论。

来自 Splunk 上海研发中心的 Kent Wang 展示了 ClickHouse 与 Splunk 生态集成的现状。基本上，他们通过 JDBC 驱动把 ClickHouse 接入了自家系统，使得 ClickHouse 中的数据可以在 Splunk UI 和仪表盘中方便地访问。去年春天，ClickHouse 团队还友好地拜访了 Splunk 旧金山办公室，讨论可能的交互点并交流经验，因此听到这个方向上有实际进展，我们非常高兴（[幻灯片](https://presentations.clickhouse.com/meetup12/splunk.pdf)）。

最后一场演讲留给最有耐心的 ClickHouse 用户。Alexey Milovidov 公布了一些近期发布的功能与改进，并分享了短期和长期将要推出的内容（[幻灯片](https://presentations.clickhouse.com/meetup12/news_and_plans/)）。

以下是主会场环节超过 5 小时的视频录像：

[视频录像：ClickHouse 北京 Meetup 主会场（YouTube）](https://www.youtube.com/watch?v=UXw8izZGPGk)

如果你来自中国，或者至少能读中文，可以考虑加入 **[中文 ClickHouse 用户组](http://www.clickhouse.com.cn/)**。

会前会：演讲者与中国最活跃的 ClickHouse 用户：

![2018-clickhouse-meetup-beijing-6.jpeg](https://clickhouse.com/uploads/2018_clickhouse_meetup_beijing_6_7b970ec3a5.jpeg)

ClickHouse 社区聚会会后派对：

![2018-clickhouse-meetup-beijing-7.jpeg](https://clickhouse.com/uploads/2018_clickhouse_meetup_beijing_7_8b2f23a271.jpeg)

## 总结

- **起因是竞赛而非推广**：Analysys 的 OLAP 算法竞赛让 ClickHouse 在国内技术圈获得了第一批关注者，第一届北京聚会由此自然生长出来，官方团队更多是顺势参与。
- **强度创纪录**：主体环节连续 6 小时、到场超过 150 人，加上会前会和会后派对，是当时全球 ClickHouse Meetup 中密度最高的一场。
- **议题结构值得借鉴**：入门 + 迁移实战 + 内部实现 + 本地落地案例 + 生态集成 + 路线图，这套组合后来成为 ClickHouse Meetup 的默认议程模板。
- **语言是被认真对待的工程问题**：本地公司演讲一律用中文，官方团队明确承认「能读文档」不等于「能听说」，绕开语言障碍直接提升了内容密度和现场反馈。
- **中国市场的体量被反复强调**：只服务国内市场的公司，其数据规模已经可以与全球最大的公司相比——这正是 ClickHouse 在国内落地快的客观基础。
- **落地形态已经分化**：新浪的自建分析、Dataliance 的电信外包报表、Splunk 的 JDBC 集成，说明 2018 年初 ClickHouse 已不只是「评估中」，而是进入了多种生产形态。
