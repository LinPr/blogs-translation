# 2024 年 11 月 ClickHouse 月报

> 原文标题：November 2024 newsletter
> 原文链接：https://clickhouse.com/blog/202411-newsletter
> 发布日期：2024-11-21

---

## 核心要点

- **Refreshable Materialized Views 在 24.10 版本正式可用于生产**，同时带来 `CLONE AS` 子句简化表克隆，以及查询 S3 时非常有用的远程文件缓存。
- ClickHouse 有了**官方 Docker 镜像**（`hub.docker.com/_/clickhouse`），这是本期另一条头条消息。
- 本期社区之星是 Weights & Biases 联合创始人兼 CEO Lukas Biewald，其 Weave 应用把 ClickHouse 用在了 AI 应用链路里。
- 24.8 引入的 `JSON` 数据类型在深度文章中讲清了三个难点：同一 JSON 路径下多种类型、把计算推离查询时、以及避免磁盘上列文件数量爆炸。
- ClickHouse Cloud 的 11 月更新请到 Krithika Balagurunathan 与 Zach Naimon，分别讲 Bring Your Own Cloud 与 Compute-Compute 分离，并现场回答了 FedRAMP、自动扩缩容与迁移路径等问题。
- 本期还汇聚了字典（dictionary）简化查询、Alpha Vantage 金融管道、以及 6 条快速阅读链接。

## 导读

这是 ClickHouse 2024 年 11 月的月度通讯，回答的是「这个月实时数据仓库发生了什么」。本月的主线是**两个「终于」**：刷新式物化视图从实验特性转正，ClickHouse 也有了官方 Docker 镜像——这两件事分别影响「能不能在生产里用」和「第一次跑起来有多容易」。产品侧另有 `CLONE AS` 和远程文件缓存两个实用改进；内容侧最有分量的是 `JSON` 类型的深度解析，它解释了为什么在列式存储里支持半结构化数据远比看上去难。读完你能拿到 24.10 的变更清单、一个关于 `JSON` 类型内部实现的判断框架，以及一批来自社区的真实用例。

---

## 本期内容

- [社区之星](#featured-community-member)
- [即将举行的活动](#upcoming-events)
- [24.10 版本发布](#2410-release)
- [Alexey Milovidov 做客 Data Talks on the Rocks](#alexey-milovidov-on-data-talks-on-the-rocks)
- [用 ClickHouse 字典简化查询](#simplifying-queries-with-clickhouse-dictionaries)
- [用 Alpha Vantage 与 ClickHouse 构建金融数据管道](#building-a-financial-data-pipeline-with-alpha-vantage-and-clickhouse)
- [我们如何为 ClickHouse 打造强大的新 JSON 数据类型](#how-we-built-a-new-powerful-json-data-type-for-clickhouse)
- [ClickHouse Cloud 直播更新：2024 年 11 月](#clickhouse-cloud-live-update-november-2024)
- [快速阅读](#quick-reads)
- [本月最佳帖子](#post-of-the-month)

## 来 AWS re:Invent 找我们

![aws-reinvent-202411.png](https://cms.clickhouse-dev.com:1337/uploads/aws_reinvent_202411_0edd3daa88.png)

你要去 re:Invent 吗？我们也去，很想和你聊聊！

提前写邮件到 sales@clickhouse.com 预约会面，或者直接来我们的 **#1737** 展位：

- 有机会见到[我们三位创始人](https://clickhouse.com/company/our-story)：Aaron、Alexey 和 Yury
- 现场 demo
- 独家周边
- 和 ClickHouse 专家聊一聊

别错过——我们还会和 Chainsmokers 一起办一场 ClickHouse House Party。那会是一个不容错过的夜晚！

![house-party-202411.png](https://cms.clickhouse-dev.com:1337/uploads/house_party_202411_ba778b3256.png)

[报名 Chainsmokers 派对](https://clickhouse.com/houseparty/vegas-2024)

## 社区之星 {#featured-community-member}

本月的社区之星是 Lukas Biewald，[Weights & Biases](https://wandb.ai?utm_source=clickhouse&utm_medium=email&utm_campaign=202411-newsletter) 的联合创始人兼 CEO。

![featured-202411.png](https://cms.clickhouse-dev.com:1337/uploads/featured_202411_c82ec62b60.png)

Lukas 在机器学习领域工作了 20 年，此前与 Chris Van Pelt 共同创立了 Figure Eight，专攻面向机器学习应用的数据标注。该公司于 2019 年 3 月被 Appen 收购。

2018 年，Lukas 联合创立了 Weights & Biases——一个 MLOps 平台，帮助机器学习从业者跟踪实验、管理数据集、协作开发模型。

Lukas 在 9 月的 ClickHouse 旧金山 meetup 上做了[演讲](https://clickhouse.com/videos/ai-developer-platform?utm_source=clickhouse&utm_medium=email&utm_campaign=202411-newsletter)，分享了他构建 AI 应用的经验，以及他们在 Weave 应用里怎么用 ClickHouse。这些内容也写进了[上周发布的一篇博文](https://clickhouse.com/blog/weights-and-biases-scale-ai-development?utm_source=clickhouse&utm_medium=email&utm_campaign=202411-newsletter)。

[在 LinkedIn 上关注 Lukas](https://www.linkedin.com/in/lbiewald?utm_source=clickhouse&utm_medium=email&utm_campaign=202411-newsletter)

## 即将举行的活动 {#upcoming-events}

**全球活动**

- [Release call 24.11](https://clickhouse.com/company/events/v24-11-community-release-call?utm_source=clickhouse&utm_medium=email&utm_campaign=202411-newsletter) —— 11 月 28 日

**免费培训**

- [Migrating from Postgres to ClickHouse Workshop](https://clickhouse.com/company/events/202411-emea-postgres-to-clickhouse-migration?utm_source=clickhouse&utm_medium=email&utm_campaign=202411-newsletter) —— 线上 —— 11 月 27 日
- [ClickHouse Fundamentals](https://clickhouse.com/company/events/clickhouse-fundamentals?utm_source=clickhouse&utm_medium=email&utm_campaign=202411-newsletter) —— 线上 —— 12 月 4 日
- [In-Person ClickHouse Training in Sweden](https://clickhouse.com/company/events/202412-emea-stockholm-inperson-clickhousetraining?utm_source=clickhouse&utm_medium=email&utm_campaign=202411-newsletter) —— 瑞典 —— 12 月 9 日
- [In-Person ClickHouse Training in Denmark](https://clickhouse.com/company/events/202412-emea-copenhagen-inperson-clickhousetraining?utm_source=clickhouse&utm_medium=email&utm_campaign=202411-newsletter) —— 丹麦 —— 12 月 9 日
- [ClickHouse Developer In-Person Training in New York](https://clickhouse.com/company/events/202412-amer-manhattan-inperson-clickhouse-developer?utm_source=clickhouse&utm_medium=email&utm_campaign=202411-newsletter) —— 曼哈顿，纽约 —— 12 月 11–12 日
- [ClickHouse Developer Training](https://clickhouse.com/company/events/202412-global-training-clickhouse-developer?utm_source=clickhouse&utm_medium=email&utm_campaign=202411-newsletter) —— 线上 —— 12 月 18–19 日

**AMER 地区活动**

- [Microsoft Ignite](https://clickhouse.com/company/events/202411-amer-microsoft-ignite?utm_source=clickhouse&utm_medium=email&utm_campaign=202411-newsletter) —— 芝加哥 —— 11 月 19–22 日
- [AWS re:Invent 2024](https://clickhouse.com/company/events/202412-amer-reinvent-meetingrequests?utm_source=clickhouse&utm_medium=email&utm_campaign=202411-newsletter) —— 拉斯维加斯 —— 12 月 2–6 日
- [Meetup in New York](https://www.meetup.com/clickhouse-new-york-user-group/events/304268174) —— 12 月 9 日
- [Meetup in San Francisco](https://www.meetup.com/clickhouse-silicon-valley-meetup-group/events/304286951) —— 12 月 12 日

**EMEA 地区活动**

- [Meetup in Dubai](https://www.meetup.com/clickhouse-dubai-meetup-group/events/303096989/) —— 11 月 21 日
- [Meetup in Paris](https://www.meetup.com/clickhouse-france-user-group/events/303096434) —— 11 月 26 日
- [Meetup in Amsterdam](https://www.meetup.com/clickhouse-netherlands-user-group/events/303638814/) —— 12 月 3 日
- [Meetup in Stockholm](https://www.meetup.com/clickhouse-stockholm-user-group/events/304382411/) —— 12 月 9 日

## 24.10 版本发布 {#2410-release}

![release-24.10.png](https://cms.clickhouse-dev.com:1337/uploads/release_24_10_988ee5facb.png)

**Refreshable Materialized Views 正式可用于生产**！这是 24.10 版本的大新闻。此外我们还用 `CLONE AS` 子句简化了表克隆，并带来了远程文件缓存——在查询 S3 桶的时候非常有用。

[阅读发布说明](https://clickhouse.com/blog/clickhouse-release-24-10)

> 💡 **译注**：这三个特性放在一起看，指向的是同一类提问方式的变化。刷新式物化视图转正，意味着「定时把结果算好落到另一张表」从外部调度器的活儿变成了数据库内建能力，Airflow 那层 DAG 可以少一段；`CLONE AS` 解决的是「复制一张表的结构和数据」这个过去要靠 `CREATE TABLE ... AS` 加 `INSERT SELECT` 两步完成、在超大数据集上还会拉爆 IO 的动作；远程文件缓存则是承认了「数据本来就放在 S3 上」这个事实——反复扫同一个桶时，把远端文件的一部分缓存到本地盘上，避免每次都走网络。三者共同点是：把过去需要外部工具或人工操作的事，收进 ClickHouse 内部。

## Alexey Milovidov 做客 Data Talks on the Rocks {#alexey-milovidov-on-data-talks-on-the-rocks}

![alexey-data talks-202411.png](https://cms.clickhouse-dev.com:1337/uploads/alexey_data_talks_202411_ffc0bfdf7c.png)

Data Talks on the Rocks 是一档访谈节目，邀请思想领袖和创始人讨论数据与分析领域的最新趋势，由 Rill Data 的 CEO 兼联合创始人 Michael Driscoll 主持。

第 4 期的嘉宾正是 ClickHouse 的 CTO 兼联合创始人 Alexey Milovidov。在这场跨度很广的对话里，他们聊了哈希函数在数据库设计中的重要性、AI 未来可能如何影响数据库技术、ClickHouse 新 analyzer 的开发进展等等。

[观看访谈](https://www.rilldata.com/blog/rill-clickhouse-alexey-milovidov-interview)

## 用 ClickHouse 字典简化查询 {#simplifying-queries-with-clickhouse-dictionaries}

[Aggregations.io](https://www.linkedin.com/in/jeffreyneedles/) 创始人 Jeffrey Needles 写了一篇博文，讲如何用字典（dictionary）简化查询。

Jeffrey 带我们过了一遍：为什么要用字典、数据从哪来、如何在演示性能收益之前选对键的类型。

[阅读博文](https://aggregations.io/blog/clickhouse-dictionaries)

> 💡 **译注**：字典在这个语境里不是「数据字典」而是 ClickHouse 的一种**外部键值表**——它把一份维度数据（比如 IP 段到城市、用户 ID 到等级）加载进来常驻内存，查询时用 `dictGet()` 直接查，省掉一次 `JOIN`。为什么这件事值得单独讲？因为 ClickHouse 的 `JOIN` 在很长一段时间里是相对薄弱的一环：右表要构造成内存中的哈希表，大表 join 大表容易把内存打满，而字典走的是完全不同的路径——数据预先加载、结构固定、按 key 单点查询，成本可预测。所以「什么时候该把 join 换成 dictGet」是 ClickHouse 建模里一个反复出现的判断题，Jeffrey 讲的「键类型怎么选」正对应此处的关键：键的基数与类型决定了字典的内存占用和查找成本。

## 用 Alpha Vantage 与 ClickHouse 构建金融数据管道 {#building-a-financial-data-pipeline-with-alpha-vantage-and-clickhouse}

![correlation returns-202411.png](https://cms.clickhouse-dev.com:1337/uploads/correlation_returns_202411_b71341e433.png)

Craig Dickson 用 Alpha Vantage 做数据获取、用 ClickHouse 做数据存储与分析，搭了一条高性能数据管道。

在查询 Alpha Vantage API 拿到数据之后，Craig 先用 Pandas 做清洗，再灌进 ClickHouse Cloud。之后他演示了如何用 Vega-Altair 做出各种数据可视化。

[阅读博文](https://medium.com/@thecraigdickson/building-a-financial-data-pipeline-with-alpha-vantage-and-clickhouse-5860d1e5a4be)

## 我们如何为 ClickHouse 打造强大的新 JSON 数据类型 {#how-we-built-a-new-powerful-json-data-type-for-clickhouse}

![json-data-type-202411.png](https://cms.clickhouse-dev.com:1337/uploads/json_data_type_202411_7b2068bbc1.png)

新的 `JSON` 数据类型是在 8 月随 24.8 版本引入的，我们在[发布说明](https://clickhouse.com/blog/clickhouse-release-24-08)里给过几个例子，但没有深入展开。

这篇博文改变了这一点：Tom Schreiber 和 Pavel Kruglov 讲清了它在内部是怎么工作的。他们解释了新类型如何解决这些难题——同一条 JSON 路径下出现多种数据类型的值、如何避免把计算推到查询时、以及如何防止磁盘上出现列数据文件的「雪崩」。

文中有大量示意图解释这一切。ClickHouse 爱好者必读的一篇！

[阅读博文](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)

## ClickHouse Cloud 直播更新：2024 年 11 月 {#clickhouse-cloud-live-update-november-2024}

Krithika Balagurunathan 和 Zach Naimon 参加了我们最新一期 ClickHouse Cloud 更新直播。他们分别讲了 [Bring Your Own Cloud](https://clickhouse.com/cloud/bring-your-own-cloud) 和 [Compute-Compute 分离](https://clickhouse.com/docs/en/cloud/reference/compute-compute-separation)。

在概述功能和简短 demo 之后，Zach 和 Krithika 主持了一场详细的问答，其中包含这些问题：

BYOC 是否满足 FedRAMP 要求？横向自动扩缩容能否基于资源消耗自动触发？如何把现有集群迁移到 BYOC？能不能让读写节点用高配实例、只读节点用低配实例？

看下面的完整回放，就能听到这些问题以及更多问题的答案！

[观看回放](https://clickhouse.com/videos/clickhouse-cloud-live-november-2024-byoc-compute-compute-separation)

## 快速阅读 {#quick-reads}

- 这条其实不算「快速」，ClickHouse 现在有了[官方 Docker 镜像](https://hub.docker.com/_/clickhouse)！
- Carl Lindesvärd 发了一条 [Twitter 长推，讲他用了六个月 ClickHouse 学到的东西](https://x.com/CarlLindesvard/status/1848706279293763917)。
- Ravindra Elicherla 把 [tick 级的 WebSocket 数据存进了 ClickHouse](https://ravindraelicherla.medium.com/storing-tick-by-tick-webscocket-data-into-clickhouse-f4bbd29d0d65)。
- 我注意到 [Trench](https://github.com/FrigadeHQ/trench)——一个基于 Apache Kafka 和 ClickHouse 构建的事件跟踪系统。它驱动 [Frigade](https://github.com/FrigadeHQ/trench) 的实时事件跟踪管道，能处理大事件量，并提供[实时分析](https://clickhouse.com/engineering-resources/what-is-real-time-analytics)能力。
- MetricFire 团队介绍了[如何用 Telegraf 和 MetricFire 监控 ClickHouse](https://medium.com/@MetricFire/how-to-monitor-clickhouse-with-telegraf-and-metricfire-6b4aef886c49)。
- [Triple Whale](https://www.triplewhale.com/) 的软件工程师 Jesse Grodman 分享了[如何把数据从非分片 ClickHouse 集群迁到分片集群](https://medium.com/@jgrodman/migrating-clickhouse-data-without-adding-load-to-the-db-031d6a868b0e)，同时不给现有集群增加负载。

## 本月最佳帖子 {#post-of-the-month}

本月我们最喜欢的帖子来自 [Steven Tey](https://x.com/steventey/status/1855669066817839116)，讲的是 ClickHouse 的 `arrayIntersect` 函数。

![tweet-202411.png](https://cms.clickhouse-dev.com:1337/uploads/tweet_202411_301f2111e1.png)

[阅读帖子](https://x.com/steventey/status/1855669066817839116)

---

## 总结

- **24.10 是本月真正的分水岭**：Refreshable Materialized Views 从实验走进生产，意味着「定时计算 + 落表」这类需求可以不再依赖外部调度器；`CLONE AS` 与远程文件缓存则是配套的工程便利。
- **官方 Docker 镜像的意义大于它听起来的样子**：过去第一次跑 ClickHouse 要拉第三方镜像或自己构建，官方镜像把「试一下」的成本压到一条 `docker run`，这直接影响新用户转化。
- **`JSON` 类型值得按「内部实现」去理解**，因为它要同时回答三个矛盾：同一路径的类型漂移、查询时不额外计算、以及列文件数量不失控。理解了这三点，才知道什么形状的 JSON 适合放进来、什么形状应该拆成普通列。
- **字典是「用空间换掉一次 join」** 的显式选择：常驻内存、按 key 单点查询、成本可预测，代价是要自己管加载与刷新。键类型选错，收益会立刻变成内存压力。
- **本月的外部内容形成了梯队**：入门看 Carl Lindesvärd 的六个月总结，进阶看 `JSON` 类型的深度解析，生产规模参考 Triple Whale 的非分片到分片迁移。
- **Cloud 侧的关键词是 BYOC 与 Compute-Compute 分离**：前者把数据平面留在客户自己的云账号里以满足合规，后者让读写负载独立伸缩——它们回答的是「大客户为什么不直接上 SaaS」这个问题。
