# 2024 年 6 月简报

> 原文标题：June 2024 Newsletter
> 原文链接：https://clickhouse.com/blog/202406-newsletter
> 发布日期：2024-06-19
> 原文作者：ClickHouse

---

## 核心要点

- **24.5** 版本引入 `Dynamic` 类型，继续推进半结构化数据支持；同时改进 `CROSS JOIN` 性能、支持直接读取 S3 上的归档文件。
- 本期社区成员是 Rill Data 联合创始人 Michael Driscoll，他在 FOSDEM 与 ClickHouse CTO Alexey 相遇后**几天内**就让 Rill 跑通了 Wikipedia 流量数据集。
- HyperDX 的 Michael Shi 解释了为什么可观测性数据更适合用 ClickHouse 而非 Elasticsearch：这是分析问题，不是搜索问题。
- Twilio Engage 用**语义分片**（semantic sharding）加 `distributed_group_by_no_merge` 设置，解决了超大数据量下的唯一用户计数问题。
- 其他内容：ClickHouse 的 Python UDF 教程、Tweeq 用 Kafka table engine 搭建的支付数据平台、ClickHouse 在 ETL/ELT 中的几种变换手法。

## 导读

这是 ClickHouse 2024 年 6 月的月度简报，汇总过去一个月实时数仓领域发生的事。内容覆盖一次版本发布（24.5）、一个社区人物、一批社区文章与活动日程。它本身不是技术长文，价值在于把"这个月该看什么"浓缩成一页：半结构化数据的路线图走到哪一步、可观测性场景为什么在往 ClickHouse 迁、以及超大规模去重计数有哪些现成手法。想快速补齐当月动态的话，从这里进入各自的原文最省时间。

---

欢迎阅读 6 月的 ClickHouse 简报，本期汇总过去一个月实时数据仓库领域发生的事情。

本月内容包括：24.5 版本中的 Dynamic 数据类型、HyperDX 为什么为可观测性数据选择 ClickHouse 而不是 Elasticsearch，以及如何用 ClickHouse 在超大规模下统计唯一用户。

## 本期内容

- [本月社区成员](#本月社区成员michael-driscoll)
- [即将举行的活动](#即将举行的活动)
- [24.5 版本](#245-版本)
- [HyperDX 为什么为存可观测性数据选择 ClickHouse 而非 Elasticsearch](#hyperdx-为什么为存可观测性数据选择-clickhouse-而非-elasticsearch)
- [ClickHouse 中的 Python 用户自定义函数](#clickhouse-中的-python-用户自定义函数)
- [Tweeq 数据平台：历程与经验教训——ClickHouse、dbt、Dagster 和 Superset](#tweeq-数据平台历程与经验教训clickhousedbtdagster-和-superset)
- [用 ClickHouse 在超大规模下统计唯一用户](#用-clickhouse-在超大规模下统计唯一用户)
- [ClickHouse 作为 ETL/ELT 流程的一部分](#clickhouse-作为-etlelt-流程的一部分)
- [本月最佳帖子](#本月最佳帖子)

## 本月社区成员：Michael Driscoll

本月社区成员是 Michael Driscoll，Rill Data 的联合创始人兼 CEO。

![june-communitymember.png](https://clickhouse.com/uploads/june_communitymember_a3c139a247.png)

Michael 在科技行业工作了二十年，身份涵盖技术专家、创业者和投资人。多年来他创办了多家公司，其中包括 Metamarkets——一个面向数字广告公司的实时分析平台，2017 年被 Snap, Inc. 收购。

他最新的公司是 Rill，一个面向运营智能的云服务。Rill 与 ClickHouse 两个世界的碰撞发生在今年早些时候的 FOSDEM 上，Michael 在那里遇到了 ClickHouse 联合创始人兼 CTO Alexey。

Alexey 建议在 ClickHouse 驱动的 Wikipedia 流量数据集上跑 Rill。Michael 和团队[几天内就让它跑通了](https://www.rilldata.com/blog/operational-bi-embedded-dashboards-for-clickhouse)，Michael 还参加了 [24.2 社区电话会议](https://clickhouse.com/blog/clickhouse-release-24-02) 分享 Rill 的 ClickHouse 连接器。两周前他也在 [ClickHouse 旧金山 meetup 上做了演讲](https://clickhouse.com/videos/how-rill-powers-fast-exploratory-bi-with-clickhouse)。

[在 LinkedIn 上关注 Michael](https://www.linkedin.com/in/medriscoll/)

## 即将举行的活动

- [ClickHouse Fundamentals](https://clickhouse.com/company/events/clickhouse-fundamentals?utm_source=clickhouse&utm_medium=web&utm_campaign=202406-newsletter) - 6 月 26 日与 27 日
- [AWS Summit D.C.](https://clickhouse.com/company/events/2024-06-aws-summit-dc?utm_source=clickhouse&utm_medium=web&utm_campaign=202406-newsletter) - 6 月 26 日
- [阿姆斯特丹 Meetup](https://www.meetup.com/clickhouse-netherlands-user-group/events/300781068/) - 6 月 27 日
- [ClickHouse 24.6 发布电话会议](https://clickhouse.com/company/events/v24-6-community-release-call?utm_source=clickhouse&utm_medium=web&utm_campaign=202406-newsletter) - 6 月 27 日
- [比利时 Meetup](https://www.meetup.com/clickhouse-belgium-user-group/events/301220649/) - 7 月 4 日
- [ClickHouse Cloud 线上更新](https://clickhouse.com/company/events/202407-cloud-update-live?utm_source=clickhouse&utm_medium=web&utm_campaign=202406-newsletter) - 7 月 9 日
- [巴黎 Meetup](https://www.meetup.com/clickhouse-france-user-group/events/300783448/) - 7 月 9 日
- [纽约 Meetup](https://www.meetup.com/clickhouse-new-york-user-group/events/300595845/) - 7 月 9 日
- [AWS Summit 纽约 Happy Hour](https://docs.google.com/forms/d/e/1FAIpQLSdgfj0RqgUhyWuKWZoFJovMMGRdfm9mEpp4xWFK6nNcJSAklw/viewform) - 7 月 10 日
- [波士顿 Meetup](https://www.meetup.com/clickhouse-boston-user-group/events/300907870/) - 7 月 11 日
- [新加坡 Meetup](https://www.meetup.com/clickhouse-singapore-meetup-group/events/301574841/) - 7 月 11 日

## 24.5 版本

![release-245.png](https://clickhouse.com/uploads/release_245_f1959d6e45.png)

为 ClickHouse 添加半结构化数据类型的旅程继续推进，本次引入 `Dynamic` 类型。这个版本还带来了 `CROSS JOIN` 的性能改进，以及直接读取 S3 上归档文件的能力。

[阅读发布文章](https://clickhouse.com/blog/clickhouse-release-24-05)

## HyperDX 为什么为存可观测性数据选择 ClickHouse 而非 Elasticsearch

Michael Shi 在 HyperDX 工作——一个基于 OpenTelemetry 和 ClickHouse 构建的开源可观测性平台。在这篇博客中，他解释了为什么他们用 ClickHouse 而不是 Elasticsearch，指出可观测性已经更像一个分析问题，而不是搜索问题。他认为 ClickHouse 的列式数据布局和稀疏索引是关键差异点。

> 💡 **译注**：为什么"可观测性更像分析而非搜索"这个判断会直接导向 ClickHouse？日志和 trace 的典型查询不是"找到匹配 abc 的那几条"，而是"过去一小时按 service 分组算 p99 延迟"——也就是先按时间与维度过滤、再在大量行上聚合。Elasticsearch 的倒排索引擅长前者，但聚合时要打开 `doc_values` 逐列扫描，且写入开销大；列式存储天然按列压缩、按列扫描，聚合代价低一个量级。这也是为什么判断的关键不在数据长什么样，而在你主要问它什么问题。

[阅读博客](https://www.hyperdx.io/blog/why-clickhouse-over-elasticsearch-observability)

## ClickHouse 中的 Python 用户自定义函数

Tom Weisner 写了一篇关于在 ClickHouse 中使用 Python 用户自定义函数的教程。他从一个反转字符串的简单函数开始，接着讲一个多参数函数，用来给给定的 DateTime 加上若干分钟或小时。最后他给了一个借助 numpy 和 scipy、在时间序列数据中检测心率异常升高的函数。

[阅读博客](https://towardsdev.com/user-defined-functions-in-clickhouse-with-python-c3f7724bd6de)

## Tweeq 数据平台：历程与经验教训——ClickHouse、dbt、Dagster 和 Superset

Tweeq 是一家金融科技创业公司，从零开始构建一个高度可扩展、灵活的支付平台。ClickHouse 是其中的数据仓库，Tweeq 用 Kafka table engine 摄取数据。在这篇博客中，Atheer Alabdullatif 解释了他们如何选择 ClickHouse，以及构成该数据平台的其他工具。

[阅读博客](https://engineering.tweeq.sa/tweeq-data-platform-journey-and-lessons-learned-clickhouse-dbt-dagster-and-superset-fa27a4a61904)

## 用 ClickHouse 在超大规模下统计唯一用户

![diagram-june2024-nl.png](https://clickhouse.com/uploads/diagram_june2024_nl_204fe63de8.png)

Twilio Engage 是一个全渠道客户互动工具，让用户定义客户的旅程。他们想向用户展示每条旅程的整体统计，并提供更准确的步骤级统计。这对所有用户都工作良好，除了那些存储海量数据的用户。在那篇博客中，他们解释了如何用语义分片和 `distributed_group_by_no_merge` 设置来解决这个问题，同时缩小数据库中分组键的规模。

[阅读博客](https://segment.com/blog/using-clickhouse-to-count-unique-users-at-scale/)

## ClickHouse 作为 ETL/ELT 流程的一部分

Nikolai Potapov 讨论了 ClickHouse 在数据管线中变换数据的几种不同方式。我们会了解到参数化视图、物化视图，以及各种表引擎。

[阅读博客](https://blog.devgenius.io/clickhouse-as-part-of-etl-elt-process-7ef1edf2ae7c)

## 本月最佳帖子

本月我们最喜欢的帖子来自 [Pascal Senn](https://x.com/Pascal_Senn)，他玩 ClickHouse 玩得很开心。

![tweet_1799506036828610991_20240619_135817_via_10015_io.png](https://clickhouse.com/uploads/tweet_1799506036828610991_20240619_135817_via_10015_io_f00c8b12eb.png)

[阅读帖子](https://x.com/Pascal_Senn/status/1799506036828610991)

---

## 总结

- **24.5 的 `Dynamic` 是半结构化数据路线图的又一步。** 它与 `JSON` 类型、`Variant` 共同构成 ClickHouse 处理 schema 不固定数据的工具箱，选型时要按"列是否稀疏""是否需要逐字段索引"来区分。
- **可观测性的存储选型已经偏向分析引擎。** HyperDX 的判断标准值得记住：先看你主要跑的是"找一条"还是"算一片"，前者适合倒排索引，后者适合列存。
- **超大规模去重计数的瓶颈常在网络而非计算。** 语义分片让相同 key 落在同一节点，`distributed_group_by_no_merge` 省掉跨节点合并中间结果，两者必须配合使用才有效。
- **社区生态的入口很分散。** 本期提到的 Python UDF、Kafka table engine、参数化视图分别来自外部博客，官方简报的价值就是把这些线索聚到一处。

