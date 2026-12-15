# ClickHouse 2024 年 9 月通讯

> 原文标题：September 2024 newsletter
> 原文链接：https://clickhouse.com/blog/202409-newsletter
> 发布日期：2024-09-19
> 原文作者：ClickHouse

---

## 核心要点

- **24.8 LTS** 带来期待已久的 **JSON 数据类型**（处于 experimental 模式），同一版本还引入可存储 Prometheus 数据的 **TimeSeries** 表引擎，以及支持 exactly-once 事件处理的 Kafka 表引擎。
- ClickHouse **首篇研究论文**在 **VLDB 2024** 发表，该会议在数百份投稿中的接收率通常约 **20%**，论文简述了让 ClickHouse 如此之快的架构与系统设计。
- ClickHouse Cloud **BYOC（Bring Your Own Cloud）on AWS** 进入 **Private Preview**：把全托管的 ClickHouse Cloud 部署进用户自己的 AWS 账户，解决此前 SaaS 模式在数据驻留与合规上的障碍。
- **ClickPy** 背后的数据可直接查询：Cody Peterson 用 **Ibis** 连接 ClickPy，分析了 `clickhouse-connect` 包下载量的周内与月内季节性，再用 **plot.ly** 可视化并封装成 **Shiny** 应用。
- chDB 新版本查询 Pandas DataFrame 比最初版本快 **87 倍**。
- 社区成员 **Eric Abis**（beehiiv）用一年多时间把数据操作从 Postgres 迁到 ClickHouse Cloud，采集的是邮件从处理、投递到打开、点击的每一个事件。

## 导读

9 月通讯的信息密度偏高：一边是产品面（24.8 LTS 的 JSON 类型、TimeSeries 引擎、Kafka 引擎的 exactly-once），一边是「被学术界看见」（首篇 VLDB 论文），还有部署形态的关键一步（BYOC 让 ClickHouse Cloud 跑进客户自己的 AWS 账户）。三条线其实指向同一件事——ClickHouse 正在从「快得离谱的分析库」变成「可以承担合规责任的数据平台」。文中的 JSON 类型是目前最值得动手试的一项：它改变了半结构化数据在列式存储里的落盘方式。

---

欢迎阅读 9 月的 ClickHouse 通讯，这里汇总过去一个月实时数据仓库领域发生的事。本月内容包括期待已久的 JSON 数据类型、我们的第一篇 ClickHouse 研究论文、AWS 上 BYOC 的 Private Preview、用 Ibis 做出更好的 PyPI 统计，以及更多内容！

## 本期内容 {#inside-this-issue}

- [本月精选社区成员](https://clickhouse.com/blog/202409-newsletter#featured-community-member)
- [近期活动](https://clickhouse.com/blog/202409-newsletter#upcoming-events)
- [VLDB 2024：ClickHouse 首篇研究论文](https://clickhouse.com/blog/202409-newsletter#vldb-2024-first-clickhouse-research-paper)
- [Reco 如何利用高级分析检测复杂的 SaaS 威胁](https://clickhouse.com/blog/202409-newsletter#how-reco-leverages-advanced-analytics-to-detect-sophisticated-saas-threats)
- [24.8 LTS 版本](https://clickhouse.com/blog/202409-newsletter#248-lts-release)
- [用 Ibis、ClickHouse 与 Shiny 做出更好的 PyPI 统计](https://clickhouse.com/blog/202409-newsletter#better-pypi-stats-with-ibis-clickhouse-and-shiny)
- [ClickHouse Cloud：BYOC AWS 进入 Private Preview](https://clickhouse.com/blog/202409-newsletter#clickhouse-cloud-byoc-aws-in-private-preview)
- [快速阅读](https://clickhouse.com/blog/202409-newsletter#quick-reads)
- [本月最佳帖子](https://clickhouse.com/blog/202409-newsletter#post-of-the-month)

## 本月精选社区成员 {#featured-community-member}

![sep2024featuredmember.png](https://clickhouse.com/uploads/sep2024featuredmember_eec8525999.png)

beehiiv 是一个通讯平台，帮助创作者、出版方与企业构建并增长他们的邮件受众。他们会采集各类事件，记录每一封邮件被处理的时刻、进入收件箱的时刻、被延迟的时刻、被退回的时刻，以及每一次打开、每一次点击等等。

Eric 在 beehiiv 工作刚满一年，负责把数据操作从 Postgres 迁到 ClickHouse Cloud。他和团队做的这件事有[一篇用户故事](https://clickhouse.com/blog/data-hive-the-story-of-beehiivs-journey-from-postgres-to-clickhouse)，他也在夏天的[纽约见面会](https://clickhouse.com/videos/transistion-from-postgres-to-clickhouse)上做过分享。

Eric 此前在 Arthur.ai 担任 Tech Lead，负责架构并搭建了公司的数据摄入管道、存储以及大部分后端基础设施。

[在 LinkedIn 上关注 Eric](https://www.linkedin.com/in/eric-abis-30a03a13)

## 近期活动 {#upcoming-events}

**全球活动**

- [ClickHouse Cloud 线上更新](https://clickhouse.com/company/events/202409-cloud-update-live) —— 9 月 24 日
- [24.9 版本社区电话会议](https://clickhouse.com/company/events/v24-9-community-release-call) —— 9 月 26 日

**免费培训**

- [ClickHouse 查询优化工作坊](https://clickhouse.com/company/events/202409-amer-query-optimization) —— 9 月 25 日
- [线下 ClickHouse 工作坊](https://clickhouse.com/company/events/202410-apj-singapore-inperson-training) —— 新加坡 —— 10 月 3 日

**EMEA 活动**

- [特拉维夫见面会](https://www.meetup.com/clickhouse-meetup-israel/events/303095121) —— 9 月 22 日
- [马德里见面会](https://www.meetup.com/clickhouse-spain-user-group/events/303096564) —— 10 月 22 日
- [巴塞罗那见面会](https://www.meetup.com/clickhouse-spain-user-group/events/303096876/?eventOrigin=network_page) —— 10 月 29 日
- [奥斯陆见面会](https://www.meetup.com/open-source-real-time-data-warehouse-real-time-analytics/events/302938622/) —— 10 月 31 日
- [根特见面会](https://www.meetup.com/clickhouse-belgium-user-group/events/303049405) —— 11 月 19 日
- [迪拜见面会](https://www.meetup.com/clickhouse-dubai-meetup-group/events/303096989/) —— 11 月 21 日
- [巴黎见面会](https://www.meetup.com/clickhouse-france-user-group/events/303096434) —— 11 月 26 日

**亚太活动**

- [DataEngBytes - 悉尼](https://clickhouse.com/company/events/202409-dataengbytes-sydney) —— 9 月 24 日
- [DataEngBytes - 珀斯](https://clickhouse.com/company/events/202409-dataengbytes-perth) —— 9 月 27 日
- [DataEngBytes - 墨尔本](https://clickhouse.com/company/events/202410-dataengbytes-melbourne) —— 10 月 1 日
- [DataEngBytes - 奥克兰](https://clickhouse.com/company/events/202410-dataengbytes-auckland) —— 10 月 4 日
- [Big Data & AI World Asia](https://www.bigdataworldasia.com/2024-conference-programme/how-open-source-is-re-shaping-the-cloud-data-warehouse-landscape) —— 10 月 10 日
- [Cloud Excellence Summit NSW](https://clickhouse.com/company/events/202410-cloudexcellence-summit-sydney) —— 10 月 17 日
- [Data & AI Summit VIC](https://clickhouse.com/company/events/202410-dataai-summit-vic-melbourne) —— 10 月 22 日

## VLDB 2024：ClickHouse 首篇研究论文 {#vldb-2024-first-clickhouse-research-paper}

![vldbpaper.png](https://clickhouse.com/uploads/vldbpaper_2172677f18.png)

这件事酝酿了将近一年，8 月底，我们在 **VLDB 2024** 上发表了第一篇研究论文。

VLDB——国际超大规模数据库会议——被广泛认为是数据管理领域的顶级会议之一。在数百份投稿中，VLDB 的接收率通常在 **20%** 左右。

这篇论文简洁地描述了 ClickHouse 最有趣的架构与系统设计组件，正是它们让 ClickHouse 如此之快。我们把论文的 PDF 嵌在了下面链接的博客里。

[阅读这篇博客](https://clickhouse.com/blog/first-clickhouse-research-paper-vldb-lightning-fast-analytics-for-everyone)

> 💡 **译注**：论文对工程团队的价值和博客不同——博客可以只讲结论，论文必须交代取舍在哪、代价是多少。一篇文章能进 VLDB，意味着它的设计不是「测出来快」，而是能被同行按可复现的标准审阅：例如稀疏主索引为什么用 granule 首值而不是每行索引，向量化执行如何处理短路逻辑，merge 后台任务如何影响查询延迟。读它的正确姿势是先看瓶颈假设，再看对应机制，最后看作者承认的边界。

## Reco 如何利用高级分析检测复杂的 SaaS 威胁 {#how-reco-leverages-advanced-analytics}

Reco 是一个覆盖 SaaS 全生命周期的安全解决方案，它把 ClickHouse 作为其高级分析系统的底座。Nir Barak 解释了 ClickHouse 如何让他们获得跨多个层级的统一数据视图，从而发现离群点与异常。

[阅读这篇博客](https://www.reco.ai/blog/how-reco-leverages-advanced-analytics-to-detect-sophisticated-saas-threats)

## 24.8 LTS 版本 {#248-lts-release}

![release24.8.png](https://clickhouse.com/uploads/release24_8_346c30e897.png)

24.8 版本来了，它带来一个我（以及你们中很多人）期待已久的功能——新的 **JSON 数据类型**！

它目前处于 experimental 模式，但这不妨碍我们拿它跑一遍完整流程：在足球比赛的事件结构化数据上做探索。

这个版本还引入了 **TimeSeries** 表引擎，可以存储 Prometheus 数据；以及一个新的 Kafka 表引擎，支持 exactly-once 事件处理。

[阅读版本发布帖](https://clickhouse.com/blog/clickhouse-release-24-08)

> 💡 **译注**：半结构化数据在列式库里一直是个难题。把 JSON 存成单个 `String` 列最省事，但查询时每行都要解析，路径过滤拿不到任何列裁剪收益；把每个字段摊成独立列则要求 schema 先行，遇到上游新增字段就得改表。新的 JSON 类型走的是中间路线：写入时按路径动态生成「子列」（dynamic subcolumns），没有出现的路径就不占空间，查询时按路径命中具体子列，从而恢复列式存储的裁剪能力。代价是子列数量会随数据多样性膨胀，因此需要类型提示（type hint）来约束哪些路径值得独立成列。

## 用 Ibis、ClickHouse 与 Shiny 做出更好的 PyPI 统计 {#better-pypi-stats-with-ibis-clickhouse-and-shiny}

![pypistats.png](https://clickhouse.com/uploads/pypistats_67a959ca27.png)

[ClickPy](https://clickpy.clickhouse.com) 是一个由 ClickHouse 支撑的应用，用于分析发布在 PyPI 上的 Python 包的下载情况。除了前端应用，你还可以直接查询底层的表——Cody Peterson 正是这么做的。

Cody 演示了如何用 [Ibis](https://clickhouse.com/blog/introduction-to-ibis) 连接 ClickPy，然后按星期几与月份分析 `clickhouse-connect` 包下载量的季节性规律。结果用 [plot.ly](http://plot.ly) 可视化，最后 Cody 把所有东西封装进一个 [Shiny](https://shiny.posit.co/py) 应用。

[阅读这篇博客](https://ibis-project.org/posts/better-pypi-stats)

## ClickHouse Cloud：BYOC AWS 进入 Private Preview {#clickhouse-cloud-byoc-aws-in-private-preview}

![byoc.png](https://clickhouse.com/uploads/byoc_943e12d96d.png)

ClickHouse Cloud [已经运行了将近两年](https://clickhouse.com/blog/clickhouse-cloud-generally-available)，支持所有主流云平台：AWS、Azure 与 GCP。到目前为止，它一直是一种完全跑在 ClickHouse 自己云账户上的 SaaS 服务，这让它对那些有严格数据驻留与合规要求的用户来说根本无法采用。

因此我们很高兴地宣布 **Bring Your Own Cloud（BYOC）on AWS** 进入 Private Preview。BYOC 是把完全托管的 ClickHouse Cloud 服务部署到你自己的 AWS 账户里。

等候名单现已开放，欢迎注册，我们会联系你为你开通。

[加入等候名单](https://clickhouse.com/cloud/bring-your-own-cloud)

> 💡 **译注**：SaaS 与 BYOC 的差别不在功能，而在责任边界与数据流向。SaaS 模式下数据存在厂商账户，控制面与数据面都在对方手里，金融、医疗这类受监管行业常因此一票否决；BYOC 把数据面放进客户账户，数据不跨账户流动，客户可以用自己的 KMS、VPC 策略与审计链路，厂商则保留控制面做升级运维。代价是客户要为计算与存储资源自己付费、并接受一定的网络与权限配置成本——这也是为什么它先以 Private Preview 形式推出。

## 快速阅读 {#quick-reads}

- Heng Ma 演示了如何[构建一个用商品详情丰富购物车事件的系统](https://risingwave.com/blog/real-time-data-enrichment-and-analytics-with-risingwave-and-clickhouse)。他使用 RisingWave 把 Kafka 事件流与商品目录做 join，再通过 RisingWave-ClickHouse 连接器把丰富后的事件写入 ClickHouse。
- Auxten 发布了 [chDB 的新版本](https://clickhouse.com/blog/chdb-pandas-dataframes-87x-faster)——chDB 是 ClickHouse 的进程内嵌版本，新版本查询 Pandas DataFrame 比最初版本快 **87 倍**。
- 我很喜欢 Jess Archer 在 Laracon US 2024 演讲的[这段视频](https://www.youtube.com/watch?v=_jjvaFWWKqg)。它是一份出色的 ClickHouse 入门材料，讲清了它在哪些地方优于 MySQL。
- Sai Srirampur [分享了面向 Postgres 用户的 ClickHouse 数据建模技巧](https://clickhouse.com/blog/postgres-to-clickhouse-data-modeling-tips)。他解释了使用 `ReplacingMergeTree` 表引擎时处理重复数据的各种策略、如何处理 null 值，以及排序键的重要性。

## 本月最佳帖子 {#post-of-the-month}

本月我们最喜欢的帖子来自 [Michael Driscoll](https://x.com/medriscoll)，讲的是新的 JSON 数据类型：

![tweet_1831900730254582115_20240919_134823_via_10015_io.png](https://clickhouse.com/uploads/tweet_1831900730254582115_20240919_134823_via_10015_io_b20a8a502c.png)

## 总结

- **JSON 类型是本期唯一需要动手验证的功能**：它用动态子列把「schema 灵活」和「列式裁剪」两个目标合并，但目前是 experimental，子列膨胀与类型提示策略需要按自己的数据分布实测后再决定是否上生产。
- **TimeSeries 表引擎与 Kafka exactly-once 是同一个方向的延伸**：前者让 ClickHouse 直接承担 Prometheus 长期存储的角色，后者把「至少一次」的常见语义提升到「恰好一次」，两者都在减少外部组件的必要性。
- **BYOC 打开的是采购门槛而不是技术门槛**：功能与 SaaS 一致，变的是数据驻留、密钥管理与审计责任落在客户账户内；受监管行业要评估的重点是自己的资源账单与权限运维成本。
- **VLDB 论文值得读原文**：它是目前对 ClickHouse 设计取舍最系统的一份公开说明，比零散博客更适合用来理解「为什么这样设计」。
- chDB 查询 DataFrame 快 **87 倍**这个数字要放在具体版本对比里看——它衡量的是相比自身最初版本，不是与其他 DataFrame 引擎的横向基准。
