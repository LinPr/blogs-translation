# 2018 年 7 月 3 日柏林 ClickHouse 社区聚会

> 原文标题：ClickHouse Community Meetup in Berlin on July 3, 2018
> 原文链接：https://clickhouse.com/blog/click-house-community-meetup-in-berlin-on-july-3-2018
> 发布日期：2022-07-12

---

## 核心要点

- 2018 年 7 月 3 日的柏林聚会由 Delivery Hero 免费提供总部场地，75 人报名、约 50 人到场，到场率明显高于同类活动。
- 场地成本是制约 ClickHouse Meetup 在全球举办频率的主要因素，Delivery Hero 免费出借场地直接促成了这次活动。
- Spotify 的 Gleb Kanterov 讲了用 ClickHouse 做实验指标：要求百级 QPS、亚秒级延迟、每天每张表数十亿行、成本不变的前提下支撑 10 倍指标数量。
- Spotify 选型时对比了 ClickHouse、Druid、Pinot 等 OLAP 存储，最终以「架构最简单、SQL 方言接近标准 SQL、开箱即用、Superset 与 JDBC/Jooq 集成好」定案。
- Alexey Milovidov 的压轴演讲偏内部实现，现场有大量资深用户留到很晚继续提问。

## 导读

这篇文章讲的是柏林那场规模不大但质量很高的 ClickHouse 聚会。核心内容是 Spotify 的实验指标平台选型：他们列出了 8 条硬性需求，对比过 ClickHouse、Druid、Pinot，最后为什么选 ClickHouse，文中把需求清单和理由都原文列出了。此外还有 Altinity 的入门演讲与 Alexey Milovidov 的内部实现分享。读完之后，你能拿到一份相当具体的「什么场景下 ClickHouse 是正确选择」的判断依据。

---

就在几个月前，Delivery Hero 的 Brenno Oliveira 给我们发来邮件，说他们想在公司总部举办一场 ClickHouse 社区聚会，于是我们一起把它办成了。实际上，租到合适的场地是制约 ClickHouse Meetup 在全球举办频率的主要因素之一，Delivery Hero 免费提供场地实在是很友善的举动。请到有意思的演讲者反倒是容易的部分——越来越多的公司正在采用 ClickHouse 并愿意分享自己的故事。开源产品毕竟有它的好处。75 人报名，约 50 人到场，这个到场率远高于通常水平。

开场由 Altinity 的 Alexander Zaitsev 为还不太熟悉这项技术的听众做 ClickHouse 概览。他用的例子来自个人经验和他们的客户。这里是[幻灯片](https://presentations.clickhouse.com/meetup16/introduction.pdf)，可惜这次没有视频。

Gleb Kanterov 讲解 Spotify 如何用 ClickHouse 支撑实验指标：

![2018-clickhouse-meetup-berlin-1.jpeg](https://clickhouse.com/uploads/2018_clickhouse_meetup_berlin_1_5e03a97583.jpeg)

![2018-clickhouse-meetup-berlin-2.jpeg](https://clickhouse.com/uploads/2018_clickhouse_meetup_berlin_2_0344da3b90.jpeg)

Spotify 高度依赖 Google Cloud Platform 提供的能力，但他们仍然在自家基础设施里找到了一个只有 ClickHouse 才能满足要求的场景。Gleb Kanterov 展示了他们开展实验、并衡量实验是否值得晋升为生产方案的方法。使用 ClickHouse 让他们搭建起一套可扩展到数千个指标的框架，最终使他们推进得更快、出问题的次数更少。强烈建议看看[完整幻灯片](https://presentations.clickhouse.com/meetup16/spotify.pdf)，以下是其中几页的摘录：

-   **需求**
    -   支撑百级 QPS，延迟在亚秒级
    -   我们事先知道查询和数据长什么样
    -   在成本不变的前提下维护 10 倍的指标量
    -   数千个指标
    -   100 多张表中，每张表每天数十亿行
    -   开箱即可使用
    -   尽可能复用既有基础设施
    -   对内部用户隐藏不必要的复杂度
-   **为什么选 ClickHouse？**
    -   用多种 OLAP 存储（ClickHouse、Druid、Pinot……）做了概念验证
    -   ClickHouse 的架构最简单
    -   SQL 方言强大且接近标准 SQL
    -   内置函数与聚合器覆盖全面
    -   开箱即可使用
    -   与 Superset 的集成很好
    -   用 clickhouse-jdbc 和 jooq 查询很方便

> 💡 **译注**：这份理由清单值得逐条对照——「事先知道查询和数据」是 ClickHouse 能省掉大量通用优化开销的前提，它假设查询模式相对固定、可以围绕表结构设计索引和排序键；「架构最简单」在选型里常被低估，因为 Druid、Pinot 这类系统需要额外维护摄入层、协调节点和外部依赖（如 ZooKeeper、HDFS），而 ClickHouse 单机就能跑起来，扩容靠分片与副本，运维面小得多。这也是它在中小团队里扩散更快的原因。

Alexey Milovidov 的最后一场演讲相当技术化，主要面向希望更深入理解 ClickHouse 内部机制的听众，见[幻灯片](https://presentations.clickhouse.com/meetup16/internals.pdf)。现场有不少资深用户，他们并不介意待到很晚来听这些内容、并提出非常切题的问题。实际上，我们不得不远在大家聊完之前就离开那栋楼。

如果你的公司经常举办技术聚会，正在寻找有意思的分享话题，ClickHouse 可能相当受欢迎。如果你有意在自己的城市举办类似活动，欢迎通过[这个表单](https://clickhouse.com)联系 ClickHouse 团队，我们会找到合作方式，并把其他 ClickHouse 社区成员带过来。

## 总结

- **场地是主要瓶颈，不是内容**：官方明确说「请演讲者容易、找场地难」，这解释了为什么当年 Meetup 的密度取决于有没有公司愿意出借场地。
- **商业需求可以被逐条拆解**：Spotify 把选型写成 8 条可验证的需求（QPS、延迟、行数、成本、复用基础设施），而不是「快、好用」这类形容词，这是可复用的选型方法。
- **对比结论有边界**：Spotify 的结论建立在「查询模式已知、指标数量大、单表每天数十亿行」这个前提上；换到即席查询、强事务或高频点更新的场景，同一套理由未必成立。
- **周边生态影响选型**：Superset 集成、clickhouse-jdbc、jooq 这些工程细节被写进理由清单，说明 BI 与查询层能不能直接接上，常是压垮或促成决策的最后一根稻草。
- **到场率高于平均**：75 人报名约 50 人到场，说明受众是真正有需求的人，而不是被活动营销拉来的听众。
