# ClickHouse 2025 年 5 月简报

> 原文标题：May 2025 Newsletter
> 原文链接：https://clickhouse.com/blog/202505-newsletter
> 发布日期：2025-05-12
> 原文作者：Mark Needham

---

## 核心要点

- **25.4 发布**：lazy materialization 把列数据读取推迟到真正需要时才做；只读磁盘上的 MergeTree 表可以刷新状态、加载新 part，等效于原生的数据湖；新增 CPU slot scheduling 限制并发线程数。
- **Microsoft Clarity 选择 ClickHouse**：原来基于 Elasticsearch + Spark 的概念验证扛不住「数百万项目、数百万亿事件」的规模，写入吞吐低且成本不可承受。
- **CloudQuery 的 UUID range bucketing**：把单次 2600 万行的插入按 UUID 范围拆成 4 个均衡桶，峰值内存下降 **75%** 且不牺牲处理速度。
- **MySQL CDC connector 进入 Private Preview**：几键即可把 MySQL 持续复制或一次性迁移到 ClickHouse Cloud。
- **Vimeo 的观众留存分析**：不存绝对观看数，而存 `+1`/`-1` 的变化量，再用窗口函数算出每秒累计观看数。
- **25.4 的一个实用小改进**：`clickhouse-local` 里 default 数据库的表会持久化保留。

## 导读

2025 年 5 月号的简报围绕 25.4 的三项改动展开，其中 lazy materialization 是主线——它把「读哪些列、读哪一段」的决策再往后推一层，让宽表和稀疏查询不再为没被用到的列付 I/O。围绕这个主题，本期还收录了 Microsoft Clarity 的选型复盘、CloudQuery 解决大插入 OOM 的算法、以及 Vimeo 用增量编码算留存率的做法。读完你会对「ClickHouse 为什么快」有一个更具体的图像：快的不只是列式存储本身，还有把工作推迟、把插入拆小、把计数换成差值这些工程手段。

---

大家好，欢迎阅读 2025 年 5 月的 ClickHouse 简报！

这个月，我们深入剖析 ClickHouse 是如何变得「更懒」的，了解 Microsoft Clarity 分析平台为什么选择 ClickHouse，还有一场 MCP/实时分析的小组讨论、用 ClickHouse 做观众留存指标，以及更多内容！

## 本月精选社区成员：Can Tian {#featured-community-member}

本月的精选社区成员是 Can Tian，DeepL 的高级数据平台工程师。

![featured_may.png](https://clickhouse.com/uploads/featured_may_690bc9b49f.png)

Can Tian 有使用 Python、C++ 和现代基础设施工具构建可扩展云原生数据系统的背景。他在 DeepL、FactoryPal 和 Springer Nature 的经历覆盖了从数据工程到分析、再到平台设计的各个方面。

Can 对 [dbt-clickhouse 做出了很有影响的贡献](https://github.com/ClickHouse/dbt-clickhouse/pulls?q=is:pr+author:canbekley)，包括增加对增量式「microbatch」策略的支持、为分布式增量模型实现 schema 变更处理，以及修复复制数据库中 `ON CLUSTER` 语句相关的关键问题。

➡️ [在 LinkedIn 上关注 Can](https://www.linkedin.com/in/canbekleyici/)

## 即将举行的活动 {#upcoming-events}

距离 5 月 29 日在旧金山举办的 [Open House，ClickHouse 用户大会](https://clickhouse.com/openhouse?utm_source=marketo&utm_medium=email&utm_campaign=newsletter)只剩两周，演讲嘉宾阵容还在不断扩充。

Lyft 的工程师 Jeana Choi 和 Ritesh Varyani 将讲解他们如何用 ClickHouse 做近实时、亚秒级分析，从而支撑快速决策。

[注册 Open House](https://clickhouse.com/openhouse?utm_source=marketo&utm_medium=email&utm_campaign=newsletter)

### 全球活动

* [v25.5 社区电话会议](https://clickhouse.com/company/events/v25-5-community-release-call) - 5 月 22 日

### 免费培训

* [ClickHouse FastTrack 培训](https://clickhouse.com/company/events/202505-emea-amsterdam-inperson-clickhouse-developer-fast-track) - 阿姆斯特丹 - 5 月 12 日
* [ClickHouse 可观测性培训](https://clickhouse.com/company/events/202505-emea-amsterdam-inperson-clickhouse-for-observability) - 阿姆斯特丹 - 5 月 13 日
* [ClickHouse Fundamentals 培训](https://clickhouse.com/company/news-events) - 线上 - 5 月 14 日
* [ClickHouse Developer FastTrack 培训](https://clickhouse.com/company/events/202505-emea-munich-inperson-developer-fast-track) - 慕尼黑 - 5 月 14 日
* [ClickHouse Developer Training - 线上](https://clickhouse.com/company/events/202505-amer-clickhouse-developer) - 5 月 21 日
* [ClickHouse Fundamentals - 线上](https://clickhouse.com/company/events/clickhouse-fundamentals) - 5 月 20 日、5 月 22 日、6 月 11 日
* [ClickHouse Developer Training - 线上](https://clickhouse.com/company/events/202505-amer-clickhouse-developer) - 5 月 21-22 日
* [线下 ClickHouse 查询优化工作坊 - 旧金山](https://clickhouse.com/company/events/202505-open-house-query-optimization) - 5 月 28 日
* [线下 ClickHouse 开发者全天培训 - 旧金山](https://clickhouse.com/company/events/202505-open-house-clickhouse-developer) - 5 月 28 日
* [把你的数据湖接入 ClickHouse - 线上](https://clickhouse.com/company/events/202506-emea-clickhouse-datalake) - 6 月 5 日

### AMER 地区活动

* [奥斯汀 ClickHouse Meetup](https://www.meetup.com/clickhouse-austin-user-group/events/307289908) - 5 月 13 日
* [Microsoft Build - 西雅图](https://clickhouse.com/company/events/2025-05-Amer-Microsoft-Build) - 5 月 19-21 日
* [西雅图 ClickHouse Meetup](https://www.meetup.com/clickhouse-seattle-user-group/events/307622716/) - 5 月 20 日
* [AWS Summit 华盛顿特区](https://clickhouse.com/company/events/2025-07-Amer-AWSSummit-washingtondc) - 6 月 10-11 日
* [华盛顿特区 ClickHouse Meetup](https://www.meetup.com/clickhouse-dc-user-group/events/307622954) - 6 月 12 日
* [Confluent 金融服务领导者峰会，纽约](https://clickhouse.com/company/events/202507-Amer-confluent-financialserviceleaderssummit) - 6 月 10 日
* [亚特兰大 ClickHouse Meetup](https://clickhouse.com/company/events/202503-amer-atl-meetup) - 7 月 8 日
* [纽约 ClickHouse Meetup](https://clickhouse.com/company/events/202503-amer-NY-meetup) - 7 月 15 日
* [AWS Summit 多伦多](https://clickhouse.com/company/events/2025-09-Amer-AWSSummit-Toronto) - 9 月 4 日
* [AWS Summit 洛杉矶](https://clickhouse.com/company/events/2025-09-Amer-AWSSummit-LosAngeles) - 9 月 17 日

### EMEA 地区活动

* [慕尼黑 Happy Hour](https://clickhouse.com/company/events/202505-EMEA-Munich-HappyHour) - 5 月 14 日
* [AWS Summit 迪拜](https://clickhouse.com/company/events/202505-EMEA-Dubai-AWS-Summit) - 5 月 21 日
* [AWS Summit 特拉维夫](https://clickhouse.com/company/events/202505-EMEA-TelAviv-AWS-Summit) - 5 月 28 日
* [AWS Summit 斯德哥尔摩](https://aws.amazon.com/events/summits/stockholm/) - 6 月 4 日
* [AWS Summit 汉堡](https://aws.amazon.com/events/summits/hamburg/) - 6 月 5 日
* [AWS Summit 马德里](https://aws.amazon.com/es/events/summits/madrid/) - 6 月 11 日
* [Tech BBQ 哥本哈根](https://techbbq.dk/) - 8 月 27-28 日
* [AWS Summit 苏黎世](https://aws.amazon.com/events/summits/zurich/) - 9 月 11 日
* [BigData London](https://www.bigdataldn.com/) - 9 月 24-25 日
* [PyData 阿姆斯特丹](https://amsterdam.pydata.org/) - 9 月 24-25 日

### APAC 地区活动

* [DevOpsDays 新加坡](https://clickhouse.com/company/events/2025-05-APJ-Singapore-DevOpsDays) - 5 月 15 日
* [Data Engineering Summit](https://des.analyticsindiamag.com/)，班加罗尔 - 5 月 15-16 日
* [深圳 ClickHouse Meetup](https://www.huodongxing.com/event/7803892350511) - 5 月 17 日
* [AWS Summit 新加坡](https://clickhouse.com/company/events/2025-05-APJ-AWSSummit-Singapore) - 5 月 29 日
* [AWS Summit 悉尼](https://clickhouse.com/company/events/2025-06-APJ-AWSSummit-Sydney) - 6 月 4-5 日
* [东京 Meetup - AI Night！](https://www.meetup.com/clickhouse-tokyo-user-group/events/307689645/) - 6 月 5 日
* [KubeCon + CloudNativeCon 日本](https://clickhouse.com/company/events/2025-06-APJ-Tokyo-KubeCon-Japan) - 6 月 16-17 日
* [AWS Summit 日本](https://clickhouse.com/company/events/2025-06-APJ-AWSSummit-Tokyo) - 6 月 25-26 日

## 25.4 版本 {#release}

![0_may.png](https://clickhouse.com/uploads/0_may_8f18386369.png)

要在 25.4 版本里挑一个最喜欢的功能很难，但硬要选的话，我会选 lazy materialization。这项优化把列数据的读取推迟到真正需要时才做，从而让查询快得多。下一节会详细讲！

只读磁盘上的 MergeTree 表现在可以刷新状态、加载新的数据 part，这实际上让我们能构建 ClickHouse 原生的数据湖。这个版本还包含 CPU slot scheduling，它让你能限制某个工作负载并发运行的线程数。

最后，[clickhouse-local](https://clickhouse.com/docs/operations/utilities/clickhouse-local) 有一个很贴心的易用性更新：default 数据库里的表现在会持久化！

➡️ [阅读发布博客](https://clickhouse.com/blog/clickhouse-release-25-04)

> 💡 **译注**：lazy materialization 之所以能快，是因为 ClickHouse 的读取路径本来分两步——先用主键索引和 granule 的元数据判断「哪些 granule 可能匹配」，再解压并求值表达式。传统执行会在过滤阶段就把 `SELECT` 里所有列都读出来拼成块（block），哪怕最后 `LIMIT` 只留下一行。把物化推迟到过滤之后，意味着被过滤掉的 granule 只读了参与 `WHERE` 的那几列，剩下的宽列一次都没碰。对宽表（几百列）加高选择性过滤（比如按 ID 点查）这种组合，省下的 I/O 可以达到数量级差异；反过来，如果过滤条件本身很宽松、几乎要读全表，推迟就没有收益。

## ClickHouse 变得更懒（也更快）：lazy materialization 简介 {#clickhouse-lazier}

![1_may.png](https://clickhouse.com/uploads/1_may_2efada319d.png)

lazy materialization 这项功能被 Tom Schreiber 好好写了一遍，也就是一篇超深度文章，拆解它如何工作、以及它能帮上哪些用例。

Tom 从 ClickHouse 已有的 I/O 效率构件讲起，让一条真实查询逐层穿过这些构件，直到 lazy materialization 登场、显著优化性能。

➡️ [阅读博客](https://clickhouse.com/blog/clickhouse-gets-lazier-and-faster-introducing-lazy-materialization)

## Microsoft Clarity 为什么选择 ClickHouse {#microsoft-clarity}

![2_may.png](https://clickhouse.com/uploads/2_may_9e6f34ff9b.png)

Microsoft Clarity 是一个免费的分析工具，通过可视化快照和用户交互数据，帮助网站和应用所有者理解用户行为。它提供热力图、会话录制和洞察。

当微软决定把 Clarity 作为免费公共服务提供时，需要重构其基础设施。最初用 Elasticsearch 和 Spark 做的概念验证，无法承受「数百万个项目、数百万亿事件」的预期规模。系统很慢，摄取吞吐低，在这个规模上成本高得不可接受。

他们转向 ClickHouse 作为解决方案。在那篇博客里，他们讲述了为什么做出这个选择、它帮助解决了哪些问题，以及过程中遇到的挑战。

➡️ [阅读博客](https://clarity.microsoft.com/blog/why-microsoft-clarity-chose-clickhouse/)

## AgentHouse 简介 {#agenthouse}

![3_may.png](https://clickhouse.com/uploads/3_may_0f0842e7a2.png)

Dmitry Pavlov 发布了 AgentHouse——一个基于聊天的演示环境，你可以用 Claude Sonnet 大语言模型与 ClickHouse 数据集交互。

它底层用的是 [LibreChat](https://www.librechat.ai/)，这意味着你不仅能得到问题的文字回答，还能得到交互式图表。

➡️ [阅读博客](https://clickhouse.com/blog/agenthouse-demo-clickhouse-llm-mcp)

## 我们如何用 UUID range bucketing 处理数十亿行的 ClickHouse 插入 {#billion-row-inserts}

![4_may.png](https://clickhouse.com/uploads/4_may_f3dcb03f83.png)

CloudQuery 在向 ClickHouse 摄取大批量数据时遇到了挑战，有时单次操作超过 2500 万条记录。这些巨量插入导致内存溢出错误，因为 ClickHouse 会在溢写到磁盘之前把整个数据集物化在内存里。

为了解决这个问题，他们开发了一个「Insert-Splitter」算法，依据 UUID 范围把大插入拆成更小、可控的块。由于 ClickHouse 的 UUID 排序行为，这个方案需要仔细实现。

不过它确实奏效了！把一个 2600 万行的插入拆成 4 个均衡的桶，峰值内存使用降低了 **75%**，而处理速度没有损失。

➡️ [阅读博客](https://www.cloudquery.io/blog/how-we-handle-billion-row-clickhouse-inserts-with-uuid-range-bucketing)

## ClickPipes 的 MySQL CDC 连接器进入 Private Preview {#mysql-cdc-connector}

![5_may.png](https://clickhouse.com/uploads/5_may_6a272d293f.png)

我们最近宣布 ClickPipes 中的 MySQL Change Data Capture（CDC）连接器进入 private preview。

这让客户只需点几下就能把 MySQL 数据库复制到 ClickHouse Cloud，并利用 ClickHouse 做极速分析。无论 MySQL 运行在哪里，它都支持持续复制和一次性迁移。

➡️ [阅读博客](https://clickhouse.com/blog/mysql-cdc-connector-clickpipes-private-preview)

## 用 ClickHouse 做 Bootstrapping {#bootstrapping-clickhouse}

![Bootstrapping with ClickHouse Apr 2025.webp](https://clickhouse.com/uploads/Bootstrapping_with_Click_House_Apr_2025_62bddc39a6.webp)

来自 AB Tasty 的 William Attache 想加速一些使用 bootstrapping 数据的统计算法，做法是直接用 ClickHouse SQL 实现它们。

这篇博客带我们走过他用 ClickHouse 原生函数反复试错的过程，解释了为什么最初的随机数策略失败，以及他最终如何用基于 SQL 的变通办法和 Python 用户定义函数解决问题。

➡️ [阅读博客](https://medium.com/the-ab-tasty-tech-blog/bootstrapping-with-clickhouse-c1750a9ec6d2)

## Vimeo：大规模观众留存分析背后 {#vimeo-viewer-retention-analysis}

![7_may.png](https://clickhouse.com/uploads/7_may_92519b28fd.png)

作为视频创作者，这篇文章让我着迷。观看次数提供的是基础反馈，而理解观众留存——也就是每个时刻仍在观看的观众比例——才能更深入地看到内容表现。

Vimeo 的博客揭示了他们如何用 ClickHouse 构建一套精细的留存分析系统。他们不存绝对观看数，而是通过记录变化量来跟踪观看模式（观众开始看某一段时记 `+1`，停止时记 `-1`），再用窗口函数算出每一秒的累计观看数。

他们还构建了一个 AI 驱动的洞察层，通过窗口平均和游程编码（run-length encoding）预处理留存数据，避免撑爆 AI 的上下文窗口。结合精心设计的 prompt 工程，他们能生成关于观众参与模式的简洁、可执行的洞察。

➡️ [阅读博客](https://medium.com/vimeo-engineering-blog/behind-viewer-retention-analytics-at-scale-8dbbb5ae7ae2)

> 💡 **译注**：这里存 `+1`/`-1` 而不是每秒一个绝对值的做法，本质上是把「按秒展开的稠密时间序列」换成「按事件发生的稀疏增量表」。一段 10 分钟的视频，绝对计数要写 600 行；用增量法，一个观众最多贡献两行（进入、离开）。行数从「秒数 × 观众数」降到「事件数」，存储和写入压力都小了一到两个数量级，而累计观看数在查询时用窗口函数累加即可还原。代价是每次查询都要做一次前缀和，所以适合「按秒/按段看曲线」这类分析场景，不适合直接点查某个瞬间的原值。

## Video Corner {#video-corner}

* Buildkite（一个横向扩展的交付平台）的 Staff Engineer Gordon Chan [分享了他们为测试分析采用 ClickHouse 的历程](https://www.youtube.com/watch?v=iw2kVH-vSH0)。
* Last9 的 Developer Evangelist Prathamesh Sonpatki [分享了他对可观测性挑战与解决方案的见解](https://www.youtube.com/watch?v=AYT0O3Al8-U)，来自构建一个底层使用 ClickHouse 的可观测性平台的经验。
* Ryadh Dahimene 主持了一场关于 [Model Context Protocol（MCP）与实时分析交汇](https://clickhouse.com/videos/mcp-real-time-analytics-panel)的小组讨论，参与者来自多家公司，包括 Anthropic、ClickHouse、RunReveal、Five One 和 A16Z 的代表。
* 我制作了一个视频，演示如何[为已有表回填 Materialized View](https://clickhouse.com/videos/backfill-materialized-view)。
* 我还演示了[如何通过 AWS Glue catalog 查询 Apache Iceberg 表](https://clickhouse.com/videos/iceberg-aws-glue-clickhouse)。
* 最后，我们有一个短视频讲解 [ClickHouse 的 JSON 数据类型](https://clickhouse.com/videos/json-data-type)。

---

## 总结

- **lazy materialization 的收益取决于过滤选择性**：高选择性的点查配合宽表收益最大，几乎全表扫描的查询几乎无收益，别把它当成普适加速。
- **只读磁盘上的 MergeTree 可刷新 part** 是构建「ClickHouse 原生数据湖」的关键一步：冷数据留在廉价存储上，引擎仍能感知新 part。
- **大插入 OOM 的根因是插入路径要先整体物化**，治标的方法是客户端切片（UUID range bucketing 下降 75% 峰值内存），治本是控制单批大小。
- **CPU slot scheduling 提供了工作负载级的并发上限**，比调 `max_threads` 更细，适合多租户或混跑场景。
- **增量编码是时序与留存分析常用的压缩手段**：把稠密绝对值换成稀疏 `+1`/`-1`，查询时用窗口函数还原。
- **MySQL CDC 与 ClickPipes 的组合把迁移门槛降到「几键」**，但 CDC 的取舍仍在延迟、schema 变更与初始快照的一致性上。
