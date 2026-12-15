# ClickHouse 2026 年 9 月通讯

> 原文标题：September 2026 newsletter
> 原文链接：https://clickhouse.com/blog/202609-newsletter
> 发布日期：2026-09-17
> 原文作者：Mark Needham

---

## 核心要点

- **26.8** 版本新增自定义 HTTP handler 与动态查询过滤，让 [ClickHouse 可以作为流式 HTTP API 使用](https://clickhouse.com/blog/clickhouse-streaming-http-api)；同时加入新的 `|>` 运算符，可把[查询写成一串变换](https://clickhouse.com/blog/pipelined-sql-26.8)。
- 26.8 还带来只显示当前用户查询的 `system.user_query_log` 表、URL 数据库引擎，以及 text index 对日文与中文分词的支持。
- **On-Demand Compute** 进入私有预览：把重负载卸载到专用 ClickHouse worker，同时带来新的基于成本的优化器（CBO）与新的分布式查询执行框架。
- CostBench 首轮端到端结果公布：在持续摄入下对比 ClickHouse Cloud、Snowflake、BigQuery 与 Redshift Serverless，比的是**每美元性能**而非单纯速度。
- **WalShadow** 发布：直接从物理 WAL 把 Postgres 数据复制到 ClickHouse 的开源引擎，也可以 [ClickHouse Managed Postgres 私有预览](https://clickhouse.com/cloud/postgres/walshadow)形式使用。
- PromQL 与 TimeSeries 表引擎在 ClickHouse Cloud 进入私有预览：用 Prometheus remote write 写入指标，再在 Grafana、ClickHouse 或 ClickStack 里用 PromQL 查询。

## 导读

这是 ClickHouse 2026 年 9 月的月度通讯。本月最值得关注的是两处「接口形态」的变化：26.8 把 ClickHouse 推向流式 HTTP API 与管道式 SQL，On-Demand Compute 则把计算资源从固定集群里解耦出来——两者都在改变「ClickHouse 该被怎么用」，而不只是「它能做什么」。此外还有 PromQL / TimeSeries 引擎进入预览、WalShadow 与托管 Postgres on GCP 相继发布、CostBench 给出首份端到端每美元性能结果。读完你能判断哪些能力现在就能试、哪些还在预览阶段需要排队。

---

大家好，欢迎阅读又一期 ClickHouse 通讯！

我们又有了一次功能密集的 ClickHouse 版本：自定义 HTTP handler、管道式 SQL，以及 text index 的日文/中文分词器。

其他内容：Mohamed Hussain S 深入复制队列，Tom Schreiber 和 Lionel Palacin 分享 CostBench 的首批端到端结果，Himanshu Pandey 带我们读 ClickHouse 查询计划。

另外我们还有 PromQL、On-Demand Compute、AI 函数，以及 Postgres 到 ClickHouse 亚秒级复制的预览版本。

## 本月精选社区成员：Rory Shanks {#featured-community-member}

本月的精选社区成员是 Rory Shanks，PostHog 的 ClickHouse 工程师。

![](https://clickhouse.com/uploads/sep2026_nl_image1_6de95ac8bc.png)

Rory 的背景是站点可靠性与云平台工程，此前曾在 ENWAY 担任 Staff DevOps Engineer，并在 Inkitt 与 powercloud 担任 Senior Site Reliability Engineer。

Rory 为 8 月底发布的 ClickHouse 26.8 贡献了若干改进。

首先，他加了一个 [让副本直接获取已 mutation 完成的 data part](https://github.com/ClickHouse/ClickHouse/pull/113020) 的选项，从而避免在本地重复做一遍 mutation 工作。此外，他加了 [对 text index 中不存在的 token 做缓存](https://github.com/ClickHouse/ClickHouse/pull/112742)，并通过在转换过程中复用列元数据 [改进了 JSON 子列读取](https://github.com/ClickHouse/ClickHouse/pull/113008)。

➡️ [在 LinkedIn 上与 Rory 建立联系](https://www.linkedin.com/in/rorylshanks/)

> 💡 **译注**：这三处改进指向同一个原则——别做重复的工作。副本已经 mutation 过的 part，本地再算一遍纯属浪费 CPU 与 IO，直接拉过来即可；text index 里查不到的 token 会被反复查询（拼写错误、罕见词），缓存「不存在」这个否定结果就能省下每次的索引扫描；JSON 子列读取的瓶颈常在于反复解析类型元数据，复用一次即可。三者都不是算法层面的突破，而是把重复计算识别出来并消除。

## Open House 路演 {#open_house_roadshow}

[Open House 路演](https://clickhouse.com/company/events?category=Open+House&utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)已经过半，但后面还有[班加罗尔](https://clickhouse.com/company/events/202609-APJ-India-Bangalore-Open-House-Roadshow?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)（9 月 22 日）、[伦敦](https://clickhouse.com/openhouse/london-2026?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)（9 月 30 日）和[慕尼黑](https://clickhouse.com/company/events/202610-munich-open-house?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)（10 月 6 日）三站，别忘了报名！

➡️ [查看所有 Open House 场次](https://clickhouse.com/company/events?category=Open+House&utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)

## 26.8 版本 {#release}

![](https://clickhouse.com/uploads/sep2026_nl_image2_791480bdd7.png)

在上个月那篇超长的 26.7 版本发布帖之后，这个月我们决定换个做法：拆成多篇更小的文章！

26.8 版本包含一系列功能，比如自定义 HTTP handler 与动态查询过滤，让你可以把 [ClickHouse 当作流式 HTTP API](https://clickhouse.com/blog/clickhouse-streaming-http-api?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) 使用。这个版本还加了新的 `|>` 运算符，让我们可以[把查询写成一串变换](https://clickhouse.com/blog/pipelined-sql-26.8?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)。

版本还新增了只显示当前用户查询的 `system.user_query_log` 表、URL 数据库引擎，以及 text index 对日文和中文分词器的支持。

➡️ [阅读版本发布帖](https://clickhouse.com/blog/clickhouse-release-26-08?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)

> 💡 **译注**：`|>` 运算符改变的是 SQL 的可读性结构。传统嵌套子查询或 CTE 把数据流「由内向外」表达，读的时候要在括号之间来回跳；管道写法把同一条变换链「由上向下」排列，每一步的输入都是上一步的输出，和 Unix pipe、jq、KQL 的心智模型一致。它不改变执行语义，但显著降低了长查询的复查成本——尤其是需要在中间某一步插入调试或调整顺序的时候。

## 理解 ClickHouse 中的复制队列 {#replication_queue}

![](https://clickhouse.com/uploads/sep2026_nl_image3_3287f1a43b.png)

Mohamed Hussain S 通过停掉一个副本、观察积压情况，来探究 ClickHouse 的复制队列。

他展示了如何用 `system.replicas` 与 `system.replication_queue` 系统表来诊断问题，并解释了为什么队列非空并不一定意味着出了问题。

➡️ [阅读博客文章](https://dev.to/mohhddhassan/understanding-the-replication-queue-in-clickhouse-gl6)

> 💡 **译注**：复制队列非空是常态而非异常。任何一次 INSERT 或 mutation 都会往队列里排一条待执行记录，副本只要稍有落后就会积压几条。真正需要警惕的是**队列持续增长且不收敛**——那说明某条记录一直失败重试（常见于 part 已被别的副本清理、或副本间网络不通）。所以判断标准不是「队列长度是否为 0」，而是「队列长度是否在回落」，这决定了该不该动手。

## 在持续负载下衡量每美元的实时性能：CostBench 的首批端到端结果 {#costbench_results}

![](https://clickhouse.com/uploads/sep2026_nl_image4_91a192e230.jpg)

Tom Schreiber 和 Lionel Palacin 分享了 [CostBench](https://clickhouse.com/blog/costbench-data-warehouse-cost-performance?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) 的首批端到端结果。CostBench 是一个衡量云数据仓库成本性能的开放基准：看的是每美元性能，而不只是速度。

他们在持续摄入的条件下测试了 ClickHouse Cloud、Snowflake、BigQuery 和 Redshift Serverless，在衡量查询性能的同时，也衡量让新数据保持可查询状态的成本。

在后续文章里，他们[更细致地看了 ClickHouse Cloud 与 Snowflake 的结果](https://clickhouse.com/blog/clickhouse-vs-snowflake-real-time-performance-per-dollar?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)，解释了二者的架构与计费模型如何造成每美元性能上的差距。

➡️ [阅读博客文章](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)

## 发布 On-Demand Compute：为你最密集的负载提供即时算力 {#on_demand_compute}

![](https://clickhouse.com/uploads/sep2026_nl_image5_6883c67807.jpg)

这是我们一直在做的最重磅的功能之一：On-Demand Compute 现在进入[私有预览](https://clickhouse.com/cloud/on-demand-compute-waitlist?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)。

距离把密集负载卸载到专用 ClickHouse worker，你只差一步。而且它不是单独登场的，还带了两伙伴：

• 一个新的基于成本的优化器（CBO）
• 一个新的分布式查询执行框架

对于任何想把即席查询或数据湖查询卸载到专用 worker 的人来说，这就是梦想成真！

想了解更多？Melvyn Peignon 将在 [9 月 24 日的线上研讨会](https://clickhouse.com/company/events/202609-AMER-Webinar-On-Demand-Compute?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)上讲解它如何工作，做现场演示，并介绍未来六个月的路线图。

➡️ [阅读发布公告](https://clickhouse.com/blog/on-demand-compute?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)

> 💡 **译注**：为什么 CBO 和分布式执行框架必须与 On-Demand Compute 一起出现？因为「把查询挪到另一组 worker」这个动作本身要求引擎能判断**该挪哪条查询、以及挪过去之后怎么切分**。旧有的启发式优化器只能按规则选计划，无法估算「在远端 worker 上跑是否更划算」；而查询一旦跨节点，执行框架就得支持算子级的分片与重分区，而不是整条查询原样发出去。三者是一套能力：弹性算力是资源，CBO 决定用不用，分布式执行负责怎么用。

## ClickHouse 26.8 LTS：相对 26.3 的 57 项破坏性变更 {#clickhouse_26_8_lts}

![](https://clickhouse.com/uploads/sep2026_nl_image6_cc65b466a3.png)

Mohamed Hussain S 为 26.8 版本写了一篇替代版本的博客，梳理自上一个 LTS 版本 26.3 以来的变化。

他逐一标出了五个版本中的破坏性变更与新默认值，并给出一份清单：升级前该审计什么、升级后该监控什么。

➡️ [阅读博客文章](https://dev.to/mohhddhassan/clickhouse-268-lts-57-breaking-changes-since-263-3ba9)

## Postgres 汇总 {#postgres_round_up}

![](https://clickhouse.com/uploads/sep2026_nl_image7_fc6aee448d.jpg)

随着周数推移，我们发布的 [Postgres 内容](https://clickhouse.com/blog?search=postgres&utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)越来越多，所以我觉得它值得在通讯里拥有一个独立版块。

* Sai Srirampur 发布了 [WalShadow](https://clickhouse.com/blog/introducing-walshadow?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)——一个直接从物理 WAL 把 Postgres 数据复制到 ClickHouse 的开源引擎。它以开源项目的形态提供，也可以 [ClickHouse Managed Postgres 私有预览](https://clickhouse.com/cloud/postgres/walshadow?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)的形式使用。
* Kunal Gupta 宣布 [ClickHouse Managed Postgres 在 Google Cloud 上线](https://clickhouse.com/blog/postgres-managed-by-clickhouse-gcp-private-preview?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)，目前同样处于[私有预览](https://clickhouse.com/cloud/postgres?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter#gcp-waitlist)阶段。
* David Wheeler 宣布开源 [chdb Postgres 扩展](https://clickhouse.com/blog/introducing-chdb-postgres?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)，它借助 [chDB](https://clickhouse.com/docs/chdb?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) 库扩展了 Postgres 的导入与导出能力。
* Gülçin Yıldırım Jelínek 开始写一系列关于 Postgres 19 的博客。目前她已覆盖[监控](https://clickhouse.com/blog/postgres-19-monitoring-whats-new?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)、[新系统视图](https://clickhouse.com/blog/postgres-19-new-system-views?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)和 [read-your-writes](https://clickhouse.com/blog/postgresql-19-wait-for-read-your-writes?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)。
* Kaushik Iska 解释了 ClickHouse Managed Postgres 如何[保护 Postgres 不受资源消耗型支撑进程的影响](https://clickhouse.com/blog/protect-postgres-from-supporting-processes?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)。
* Sai Srirampur 探讨了[存储选择如何影响 Postgres 性能](https://clickhouse.com/blog/posette-talk-recap-postgres-isnt-slow-your-storage-is?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)。
* Cristina Albu 和 Yashpreet Bathla 走了一遍 [ClickHouse Managed Postgres 的新入门流程](https://clickhouse.com/blog/clickhouse-managed-postgres-onboarding?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)。

## 发布 ClickHouse 新的 TimeSeries 引擎：可直接替换 Prometheus {#promql_timeseries_engine}

![](https://clickhouse.com/uploads/sep2026_nl_image8_6086cc19f9.png)

James Cunningham 介绍了 ClickHouse Cloud 中的 PromQL 与 TimeSeries 表引擎，目前处于[私有预览](https://clickhouse.com/cloud/promql-support-waitlist?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)。

你可以通过 Prometheus remote write 把指标发到 ClickHouse，并在 Grafana、ClickHouse 或 ClickStack 里用 PromQL 查询它们，同时保留现有的采集配置。

➡️ [阅读博客文章](https://clickhouse.com/blog/introducing-promql?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)

> 💡 **译注**：这件事的关键在「不用改建采集侧」。Prometheus 生态里 remote write 是标准出口，只要 ClickHouse 能作为 remote write 的接收端、并支持 PromQL 查询，迁移成本就从「换监控系统」降成「改一个 endpoint」。TimeSeries 表引擎负责的是指标特有的存储布局（按时间序列组织、高效压缩标签与采样点），PromQL 支持负责的是让现有告警规则与看板照常工作——两者缺一，替换都不成立。

## 快讯 {#quick-reads}

* Saarth Soni 用 Quix Streams 与 ClickHouse [对比了维基百科编辑的流式计数与批式计数](https://medium.com/@saarthsoni/wikipulse-what-streaming-and-batch-actually-disagree-about-afbd88e1c267)，探讨同一份数据为什么会得出不同结果。
* Oleksandr Andrushchenko [在短信分析场景下对比了 ClickHouse 与 PostgreSQL](https://medium.com/@oleksandr.andrushchenko1988/clickhouse-vs-postgresql-what-happens-at-billion-row-scale-8506a11f2836)，报告称 ClickHouse 处理的行数高出 10 倍，并探讨了查询形态如何影响性能。
* Himanshu Pandey [解释了如何阅读 ClickHouse 查询计划](https://medium.com/@hp12/reading-a-clickhouse-explain-plan-ffb4e8353098)，以理解查询执行并排查性能问题。
* Andriy Yakovlev 和 George Larionov [介绍了 ClickHouse 的 AI Functions](https://clickhouse.com/blog/ai-functions-in-clickhouse?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)，把 AI 模型带进 SQL，用于文本生成、分类和 embedding 等任务。
* Pete Hampton [展示了如何用 Google 的 MCP Toolbox 与 ClickHouse 构建语义搜索](https://clickhouse.com/blog/mcp-toolbox-clickhouse-vectors?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)，自动把文本转成 embedding 用于存储与检索。
* Lareb Zafar [介绍了 ClickGap](https://clickhouse.com/blog/clickgap-autonomous-qa-for-clickhouse?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter)——一个自主 QA agent，用于测试已合并的 ClickHouse 变更，并把回归追溯到引入它的提交。

## 近期活动 {#upcoming-events}

### 全球线上活动

* 线上研讨会：[What if your most intensive queries could run on more compute? Introducing On-Demand Compute](https://clickhouse.com/company/events/202609-AMER-Webinar-On-Demand-Compute?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 9 月 24 日（AMER）
* 线上研讨会：[What if your most intensive queries could run on more compute? Introducing On-Demand Compute](https://clickhouse.com/company/events/202610-EMEA-Webinar-On-Demand-Compute?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 10 月 7 日（EMEA）

### 线上培训

* [Query Optimization with ClickHouse Workshop](https://clickhouse.com/company/events/202609-APJ-query-optimization-workshop?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 9 月 29 日
* [PostgreSQL and ClickHouse, Better Together](https://clickhouse.com/company/events/202609-AMER-PostgreSQL-ClickHouse-Better-Together?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 10 月 8 日
* [Real-time Analytics with ClickHouse: Level 1](https://clickhouse.com/company/events/202610-APJ-Real-time-Analytics-ClickHouse-Level1?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 10 月 20 日
* [Real-time Analytics with ClickHouse: Level 2](https://clickhouse.com/company/events/202610-APJ-Real-time-Analytics-ClickHouse-Level2?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 10 月 21 日
* [Real-time Analytics with ClickHouse: Level 3](https://clickhouse.com/company/events/202610-APJ-Real-time-Analytics-ClickHouse-Level3?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 10 月 22 日

### AMER 地区活动

* [Rows and Columns summit San Francisco](https://luma.com/clickh-wavw) - 9 月 22 日
* [Google Cloud Summit Brasil](https://cloudonair.withgoogle.com/events/google-cloud-summit-brasil-2026-1) - 2026 年 9 月 23–24 日
* [Runway by RunReveal](https://runway.runreveal.com/) - 旧金山 - 2026 年 9 月 29 日
* [CoreWeave Fully Connected](https://coreweave.com/fully-connected-2026) - 旧金山 - 2026 年 9 月 29 日–10 月 2 日
* [Sao Paulo In-person training - Observabilidade com ClickStack](https://clickhouse.com/company/events/202610-LATAM-SaoPaulo-Observability-with-ClickStack/?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 圣保罗 - 2026 年 10 月 8 日
* Sao Paulo Meetup - Observabilidade de Agentes em Escala: o Case do iFood com Langfuse - 圣保罗 - 2026 年 10 月 8 日

### EMEA 地区活动

* [AI Engineer Paris (Langfuse)](https://ai.engineer/paris/2026) - 2026 年 9 月 22–24 日
* [Stockholm In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202609-EMEA-Stockholm-Real-time-Analytics-w-ClickHouse?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 9 月 23 日
* [AI Builders and Databases Barcelona](https://luma.com/p7td11mb) - 2026 年 9 月 23 日
* [BigDataLondon](https://www.bigdataldn.com/) - 2026 年 9 月 23–24 日
* [Copenhagen In-person training](https://clickhouse.com/company/events/202609-EMEA-Copenhagen-Real-time-Analytics-w-ClickHouse?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 9 月 24 日
* [FabCON](https://espc.tech/conference/fabcon-europe-2026/) - 9 月 28 日–10 月 1 日
* [FabCon Lunch and Learn](https://go2.striim.com/2026-fabcon-ai-roundtable?tracker=clickhouse) - 2026 年 9 月 30 日
* [AI Builders and Databases Paris](https://clickhouse.com/company/events/ai-builders-and-databases-sep-paris-2026?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 9 月 29 日
* [Agentic AI Forum Dubai](https://www.agenticaiforum.net/) - 2026 年 9 月 30 日
* [London In-person training - From 0 to Production: Observing and Improving AI Agents with Langfuse](https://clickhouse.com/company/events/202609-EMEA-London-AI-Agents-w-Langfuse?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 9 月 30 日
* [London In-person training - One Database, Every Workload: A ClickHouse Workshop](https://clickhouse.com/company/events/202609-EMEA-London-One-Database-Every-Workload?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 9 月 30 日
* [Open House Roadshow London](https://clickhouse.com/openhouse/london-2026?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 9 月 30 日
* [Munich In-person training - From 0 to Production: Observing and Improving AI Agents with Langfuse](https://clickhouse.com/company/events/202610-EMEA-Munich-AI-Agents-w-Langfuse?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 10 月 6 日
* [Munich In-person training - One Database, Every Workload: A ClickHouse Workshop](https://clickhouse.com/company/events/202610-EMEA-Munich-One-Database-Every-Workload?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 10 月 6 日
* [Open House Roadshow Munich](https://clickhouse.com/company/events/202610-munich-open-house?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 10 月 6 日
* [World Summit AI Amsterdam](https://worldsummit.ai/) - 2026 年 10 月 7–8 日
* [AI Builders and Databases Stockholm](https://clickhouse.com/company/events/ai-builders-and-databases-oct-stockholm-2026?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 10 月 8 日
* [AI Builders and Databases Tel Aviv](https://clickhouse.com/company/events/ai-builders-and-databases-oct-tel-aviv-2026?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 10 月 12 日
* [SRECon Dublin Happy Hour by the Quay](https://luma.com/clickh-6n6u) - 2026 年 10 月 13 日
* [SRECon Dublin](https://www.usenix.org/conference/srecon25emea) - 2026 年 10 月 13–15 日
* [Data Innovation Summit Dubai](https://datainnovationsummit.com/region/mea/) - 10 月 14–15 日
* [Oslo In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202610-EMEA-Oslo-Real-time-Analytics-w-ClickHouse?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 10 月 14 日
* [PostgreSQL Conference Europe](https://www.postgresql.org/about/event/pgconfeu-2026-2587/) - 2026 年 10 月 20–23 日
* [AWS Cloud Days Riyadh](https://aws.amazon.com/events/cloud-days/riyadh/) - 2026 年 10 月 21 日
* [London In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202610-EMEA-London-Real-time-Analytics-w-ClickHouse?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 10 月 21 日
* [AI Builders and Analytics London](https://clickhouse.com/company/events/ai-builders-and-analytics-oct-london-2026?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 10 月 21 日
* [AI Builders and Databases Dubai](https://luma.com/clickh-vtzf) - 2026 年 10 月 22 日
* [Battle of the Quants London](https://battleofthequants.com/london-2026/) - 2026 年 10 月 22 日
* [Dublin In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202610-EMEA-Dublin-Real-time-Analytics-w-ClickHouse?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 10 月 23 日
* [AI Builders and Databases Madrid](https://luma.com/clickh-1qqg) - 2026 年 11 月 3 日
* [AI Builders and Databases Cyprus](https://clickhouse.com/company/events/ai-builders-and-databases-nov-cyprus-2026?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 利马索尔 - 2026 年 11 月 26 日

### APAC 地区活动

* [Open House Roadshow Bangalore](https://clickhouse.com/company/events/202609-APJ-India-Bangalore-Open-House-Roadshow?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 9 月 22 日
* 新加坡：[From 0 to Production: Observing and Improving AI Agents with Langfuse](https://clickhouse.com/company/events/202609-APJ-Singapore-AI-Agents-w-Langfuse?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 9 月 24 日
* 新加坡：[One Database, Every Workload: A ClickHouse Workshop](https://clickhouse.com/company/events/202609-APJ-Singapore-One-Database-Every-Workload?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 9 月 24 日
* 新加坡：[Build Better LLM Apps](https://clickhouse.com/company/events/build-better-llm-apps-with-langfuse-singapore?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 9 月 29 日
* 奥克兰：[One Database, Every Workload: A ClickHouse Workshop](https://clickhouse.com/company/events/one-database-every-workload-new-zealand?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 10 月 6 日
* 奥克兰：[Build a unified data stack with Postgres and ClickHouse](https://clickhouse.com/company/events/nz-unified-data-stack-postgres-clickhouse?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 10 月 6 日
* 新加坡：[Confluent Financial Services Leaders Summit](https://events.confluent.io/confluent-fsi-singapore-2026) - 2026 年 10 月 9 日
* 悉尼：[Build a unified data stack for real-time AI with Postgres and ClickHouse](https://clickhouse-workshop-syd.innovatusmediaevents.com/) - 2026 年 10 月 13 日
* 墨尔本：[Build Better LLM Apps](https://clickhouse.com/company/events/build-better-llm-apps-with-langfuse-melbourne?utm_source=clickhouse&utm_medium=email&utm_campaign=202609-newsletter&ref=newsletter) - 2026 年 10 月 15 日

## 总结

- **26.8 的两处变化都在改「接口形状」而非「功能清单」**：自定义 HTTP handler 让 ClickHouse 能直接扮演流式 HTTP API，`|>` 让长查询的阅读顺序与数据流方向一致。前者扩展的是 ClickHouse 在系统里扮演的角色，后者降低的是人复查查询的成本。
- **On-Demand Compute 是一整套能力，不是一个开关**：弹性 worker 是资源，新的 CBO 决定「哪条查询值得挪过去」，分布式执行框架负责「挪过去之后怎么切分」。三者必须同时到位，否则把查询发到远端只会更慢。
- **PromQL + TimeSeries 引擎的价值在迁移成本**：Prometheus remote write 与 PromQL 是既有的标准出口与查询语言，只要两者都被支持，从 Prometheus 迁到 ClickHouse 就退化成改一个 endpoint，现有告警规则与看板继续可用。
- **26.8 LTS 的 57 项破坏性变更值得单独当清单用**：跨 LTS 升级的风险从来不在新功能，而在默认值变化与行为变更。升级前按清单审计配置、升级后按清单盯指标，比事后排查便宜得多。
- **复制队列那条最容易被误读**：队列非空是常态，真正要看的是它是否在收敛。判据从「长度是否为零」改成「长度是否在回落」，才能区分正常滞后与卡死重试。
- **WalShadow 与 chdb Postgres 扩展指向同一件事**：Postgres 与 ClickHouse 之间的数据通道正在被产品化。前者替换掉「Debezium + Kafka + 自研 sink」这套自建组装，后者把 chDB 的导入导出能力直接装进 Postgres，两者都在减少「自己拼管道」的必要性。
