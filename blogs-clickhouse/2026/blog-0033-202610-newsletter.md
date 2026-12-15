# ClickHouse 2026 年 10 月通讯

> 原文标题：October 2026 newsletter
> 原文链接：https://clickhouse.com/blog/202610-newsletter
> 发布日期：2026-10-15
> 原文作者：Mark Needham

---

## 核心要点

- **26.9** 给 `LIMIT` 子句加了 `AFTER` 与 `UNTIL` 边界条件，按有序结果里的值决定从哪里开始、到哪里停止输出，日志分析因此可以「一条查询取回某条报错及其后紧跟的请求」；同版本还带来 append-only 物化视图的增量刷新、`CREATE TOKEN` 限时凭证、可落盘（spill to disk）的 `DISTINCT`。
- CostBench 把 **1132 亿**条股票行情在边写边查的条件下压进两套系统：ClickHouse Cloud 每美元端到端性能比 Databricks 好 **752 倍**，比 BigQuery 好 **438 倍**（Capacity 定价）或 **512 倍**（On-demand 定价）。
- 差距的直接来源是「排序与预聚合发生在什么时候」：Databricks 侧的准备开销为 **695.60 美元**，ClickHouse 侧为 **28.69 美元**；BigQuery 的查询总耗时 **49.36 分钟**，ClickHouse 为 **58.29 秒**。
- 可执行 UDF（executable UDF）在 ClickHouse Cloud 的 AWS、GCP、Azure 三个云上正式 GA，beta 之后新增了 Rust、Go、C++、JavaScript 二进制的原生运行时、出站网络访问，以及能让查询缓存命中的 `deterministic` 标记。
- Apache Airflow 官方 provider `apache-airflow-providers-clickhousedb` 发布，基于 ClickHouse Connect，ClickHouse 内部数据仓库用它每天搬运约 **60 亿**行。
- 本月社区成员 Hoang Minh V 自 5 月起已合入 **100 多个** PR，其中 **48 个**进了 26.9，集中在 PromQL 与 `TimeSeries` 引擎的执行路径优化。

## 导读

这一期的信息主线是「同一份实时数据，不同系统的账单差多少」——CostBench 系列同时拿 Databricks 和 BigQuery 做了对照，结论不是「ClickHouse 更快」这么简单，而是把差距拆成了准备开销与查询耗时两笔账，可以逐项对上。产品侧 26.9 的两个改动值得关注：`LIMIT` 的 `AFTER`/`UNTIL` 让「按时间顺序截取一段日志」不必再靠窗口函数或自连接，可执行 UDF 则把用户自定义逻辑从 SQL 表达式推进到真正的二进制进程。生态侧，Airflow provider 与 chDB Durable Layer 分别解决了调度侧和智能体记忆侧的持久化问题。读完你能判断哪些能力现在就能用，哪些数字需要在你自己负载形状下重新验证。

---

大家好，欢迎阅读又一期 ClickHouse 通讯！

本月 CostBench 系列又更新了两篇：Tom Schreiber 与 Lionel Palacin 让 BigQuery 和 Databricks 在同一个实时分析负载上跑了一遍。

26.9 版本给 `LIMIT` 子句增加了新的边界条件，让日志分析更省事；同时新增了用于限时凭证的 `CREATE TOKEN` 语句。

此外，可执行用户自定义函数（executable UDF）已在 ClickHouse Cloud 上正式 GA；Postgres 方面则有两篇深入文章，分别讲内存安全与在本地 NVMe 上运行。

## 本月精选社区成员：Hoang Minh V {#featured-community-member}

本月精选社区成员是 Hoang Minh V，shyftplan 的高级软件开发工程师。

![](https://clickhouse.com/uploads/oct2026_nl_image1_126e4b6e6d.png)

Hoang 毕业于慕尼黑工业大学（TU Munich），自 5 月以来已有 100 多个 pull request 合入 ClickHouse，其中 48 个进入了 26.9 版本。

他在 26.9 里的工作很大一部分落在 [PromQL 与 `TimeSeries` 引擎](https://clickhouse.com/blog/introducing-promql)上。他为带空 `by()` 修饰符的 PromQL 聚合（例如 `sum by() (m)`）加了一条快路径，跳过对每条输入序列的标签变换。他还加速了 `TimeSeries` 读取与 `timeSeries*ToGrid` 系列聚合函数，修正了 PromQL 把连续 `NaN` 采样算作变化的问题，并为分组修饰符中带引号的标签名增加了支持。

在 PromQL 之外，他让 `LIMIT BY` 在常量分组键达到上限后立刻停止读取输入，并修掉了数组、字符串和 URL 函数里十几个边界情况。

➡️ [在 LinkedIn 上与 Hoang 建立联系](https://www.linkedin.com/in/hmv-io/)

## 26.9 版本 {#release}

![](https://clickhouse.com/uploads/oct2026_nl_image2_22fff01e9d.png)

ClickHouse 26.9 为 `LIMIT` 子句扩展了 `AFTER` 与 `UNTIL` 两种边界条件，根据有序结果中的值决定从哪里开始输出、到哪里停止输出。

这个能力让日志分析轻松了很多——现在一条查询就能取回每一条服务端错误，以及紧随其后的那些请求。

本版本还为 append-only 物化视图增加了增量刷新，新增了用于限时凭证的 `CREATE TOKEN`、可以落盘到磁盘的 `DISTINCT`，以及更多内容！

➡️ [阅读版本发布帖](https://clickhouse.com/blog/clickhouse-release-26-09)

> 💡 **译注**：`LIMIT ... AFTER` 补的是日志分析里一个长期靠变通解决的问题：日志是顺序流，读者关心的往往不是「第几行」，而是「某个事件之后的一段时间」。没有这个语法时，要取「错误之后紧跟的 20 条请求」，只能用窗口函数先把错误的时间戳标出来再过滤，或者按同样的时间范围查第二次再拼起来——两种做法都要多扫一遍数据。边界条件把「定位锚点」和「取多少行」合成一次扫描，代价只是结果必须有序，而日志表的时间排序本来就是 `ORDER BY` 的默认形态。

## 我为什么给自己的 Web 分析工具选了 ClickHouse {#web_analytics_lienks}

![](https://clickhouse.com/uploads/oct2026_nl_image3_5408048ab7.png)

Philip 讲了他为什么为 Lienks 这个注重隐私的 Web 分析工具选择 ClickHouse。PostgreSQL 存应用数据，例如用户、工作空间和计费，而页面浏览量与自定义事件存在 ClickHouse 里。

Philip 指出，以 Lienks 当前的规模，PostgreSQL 完全能撑住，但他一开始就选了 ClickHouse，因为他希望规模能长到几十亿事件，而到那时不想再做一次迁移。

➡️ [阅读博客文章](https://dev.to/philipkpz/why-i-use-clickhouse-for-my-web-analytics-tool-1ig0)

## 为什么 Databricks 在实时分析上比不过 ClickHouse Cloud {#costbench_databricks}

![](https://clickhouse.com/uploads/oct2026_nl_image4_fc87049c80.jpg)

上个月，Tom Schreiber 与 Lionel Palacin 介绍了 [CostBench](https://clickhouse.com/blog/costbench-real-time-performance-per-dollar)：一个衡量跨云数据仓库实时分析端到端性能与成本的基准。他们随后展示了 [Snowflake 在实时分析上比不过 ClickHouse Cloud](https://clickhouse.com/blog/clickhouse-vs-snowflake-real-time-performance-per-dollar)。

本月他们让 Databricks 也过了一遍：在查询持续运行的同时摄入 1132 亿条股票行情。ClickHouse Cloud 的每美元端到端性能好 752 倍。

ClickHouse 用增量物化视图在插入时保持预聚合结果最新，而 Databricks 把这份工作拆到了摄入、异步聚簇和物化视图刷新三处。结果是 Databricks 的准备成本达到 695.60 美元，而 ClickHouse 为 28.69 美元。

➡️ [阅读博客文章](https://clickhouse.com/blog/clickhouse-vs-databricks-real-time-performance-per-dollar)

> 💡 **译注**：这里「准备成本」之所以能被单列出来，是因为 CostBench 计的是端到端费用：摄入、维护、查询三段的总账单。预聚合放在插入时做，写入链路会多花一点 CPU，但查询时数据已经是目标形态；放到查询时做，写入看起来便宜，账单却挪到了每一次查询——同一个聚合被查 20 次就付 20 次。所以 752 倍这个数字不是引擎快 752 倍，而是「同一份整理工作只做一次」与「每次都重做」的差距，它随查询频率线性放大，也随查询次数减少而缩小。

## 为什么 BigQuery 在实时分析上比不过 ClickHouse Cloud {#costbench_bigquery}

![](https://clickhouse.com/uploads/oct2026_nl_image5_cfbec2e833.jpg)

Tom 与 Lionel 还拿 BigQuery 跑了 CostBench，同样是在查询运行期间摄入 1132 亿条行情。

ClickHouse Cloud 在 BigQuery 的 Capacity 定价下每美元性能好 438 倍，在 On-demand 定价下好 512 倍。

ClickHouse 在插入时就排序并预聚合，而 BigQuery 把补课工作留到了查询时。查询总运行时间上，ClickHouse 是 58.29 秒，BigQuery 是 49.36 分钟。

➡️ [阅读博客文章](https://clickhouse.com/blog/clickhouse-vs-bigquery-real-time-performance-per-dollar)

## 也可以自己算一遍

CostBench 发现 ClickHouse Cloud 在实时分析上的每美元性能比 Databricks 好 752 倍。你可以用自己的数据试一遍，并领取 300 美元免费额度。

[免费开始](https://console.clickhouse.cloud/signUp?loc=202610-newsletter&utm_blogctaid=2646)

## 可执行 UDF 现已在 ClickHouse Cloud 正式 GA {#executable_udfs_ga}

![](https://clickhouse.com/uploads/oct2026_nl_image6_9d8e41db12.png)

可执行 UDF 让你上传自己的函数并在 SQL 里调用，现在已在 AWS、GCP 和 Azure 上的 ClickHouse Cloud 正式 GA。

从 beta 到现在，他们新增了针对预编译 Rust、Go、C++ 和 JavaScript 二进制的原生运行时、出站网络访问，以及一个 `deterministic` 标记——带上它之后，查询缓存就能为调用该 UDF 的查询服务。

博客文章里演示了一个在插入时统计 LLM token 数的 Rust UDF，以及一个调用 Claude 给采样补全结果打分的 Python UDF。

➡️ [阅读博客文章](https://clickhouse.com/blog/executable-udfs-generally-available-on-clickhouse-cloud)

## Postgres 月度汇总 {#postgres_round_up}

![](https://clickhouse.com/uploads/oct2026_nl_image7_5ea62fbef0.jpg)

Postgres 汇总栏目进入第二个月。这次有 Postgres Summit US、PGDay Lowlands 和 Percona Live Amsterdam 的现场记录，也有关于内存安全与在本地 NVMe 上运行 Postgres 的深入文章。

* David Wheeler [回顾了在纽约举办的 Postgres Summit US 2026](https://clickhouse.com/blog/postgres-summit-us-2026)，他在会上演示了四个连接 Postgres 与 ClickHouse 的工具，包括 `pg_clickhouse` 和 `pg_stat_ch`。
* Gülçin Yıldırım Jelínek [分享了 PGDay Lowlands 与 Percona Live Amsterdam 的笔记](https://clickhouse.com/blog/postgres-week-in-the-netherlands-pgday-lowlands-percona-live-2026)，她在会上讲了 `pg_clickhouse`、`pg_stat_ch` 以及 PostgreSQL 19 的监控。
* Philip Dubé [解释了 ClickHouse 的 Postgres 扩展如何安全地混用 C 与 C++](https://clickhouse.com/blog/memory-safety-postgres-extensions-c-cpp)，各扩展走的路子不同，从彻底去掉 C++ 到把 C++ 放进单独的辅助进程里运行都有。
* David Wheeler [过了一遍 `pg_clickhouse` 与 chdb 扩展的最新版本](https://clickhouse.com/blog/pg_clickhouse-chdb)，这些版本增加了字符编码检查，并改进了对嵌套数据、JSON 和类型映射的支持。
* Kevin Biju Kizhake Kanichery [测试了 Postgres 服务商如何应对一条耗尽内存的查询](https://clickhouse.com/blog/can-your-postgres-survive-a-bad-query)，并解释了为什么 ClickHouse Managed Postgres 选择让这条查询失败，而不是让整个数据库挂掉。
* Kaushik Iska [论证说慢的 Postgres 往往是慢的存储](https://clickhouse.com/blog/postgres-on-nvme)，展示了当工作集超出内存后本地 NVMe 能帮上什么忙，以及在哪些地方分析负载仍然需要 ClickHouse。

## Apache Airflow 官方 ClickHouse provider 现已可用 {#airflow_provider}

![](https://clickhouse.com/uploads/oct2026_nl_image8_20a1fc97e4.jpg)

Aditya Chidurala、Bentsi Leviav 和 Alex Francoeur 介绍了 `apache-airflow-providers-clickhousedb`，即 Apache Airflow 的官方 ClickHouse provider。

它构建在 ClickHouse Connect 之上，让你用 Airflow 标准的 `SQLExecuteQueryOperator` 执行 DDL、DML 和分析查询。需要更细的控制时，provider 的 `ClickHouseHook` 给出对 ClickHouse 客户端的直接访问，其中包括用于快速列式插入的 `bulk_insert_rows` 方法。ClickHouse 内部的数据仓库正是用这个 provider 每天搬运约 60 亿行。

➡️ [阅读博客文章](https://clickhouse.com/blog/clickhouse-airflow-provider)

## 面向 agent 记忆的 chDB Durable Layer {#chdb_durable_layer}

![](https://clickhouse.com/uploads/oct2026_nl_image9_89084720cd.jpg)

Changshuo Chen 介绍了 chDB Durable Layer，它让 agent 的记忆能够在其创建它的那台机器消亡之后继续存在。

你照旧查询本地那份快速副本，而事实来源放在你自己拥有的对象存储桶里，无论是 S3、GCS 还是 Azure Blob。这意味着换一台新笔记本、换一个 CI 任务，或者换一个用完即弃的沙箱，都能从上一个环境停下的地方接着干。

➡️ [阅读博客文章](https://clickhouse.com/blog/chdb-durable-layer-for-agent-memory)

## Open House 视频 {#open_house_videos}

Open House 路演已经结束，演讲视频都放到了官网上。以下是纽约与悉尼的几场精选。

* Polymarket 高级数据工程师 Matt Scanlin [讲了用 ClickHouse Cloud 替换 MongoDB](https://clickhouse.com/videos/openhouse-nyc-polymarket)之后，他们的流动性激励计算从几天缩短到几分钟。
* OpenRouter 的数据工程师 Sho [展示了 ClickHouse 如何支撑从用户 dashboard、公开模型榜单到内部 Slack agent 的一切](https://clickhouse.com/videos/openhouse-nyc-openrouter)，OpenRouter 现在每周处理超过 110 万亿 token。
* Buildkite 首席工程师 Paul [解释了 Test Engine 如何用 ClickHouse Cloud 做 flaky 测试检测与测试拆分](https://clickhouse.com/videos/open-house-sydney-buildkite-real-time-analytics)，仅 7 月一个月就摄入了 1000 亿次测试执行。
* Sergey Iakovlev 与 Sahil Bahl [分享了 Canva 的 AI 客服 agent 如何在约两分钟内解决工单](https://clickhouse.com/videos/open-house-sydney-canva-langfuse)，用的是构建在 ClickHouse 之上的 Langfuse，做 tracing、prompt 管理和评测。
* Xero 高级首席工程师 Trevor Preston [解释了 Xero 如何让网络变得可观测](https://clickhouse.com/videos/open-house-sydney-xero-observability)：把 VPC flow log 和 CDN 日志加载进 ClickStack，其中 flow log 压缩率达到 22 倍。

➡️ [观看全部 Open House 视频](https://clickhouse.com/videos?category=open-house)

## 近期活动 {#upcoming-events}

### 全球线上活动

* 网络研讨会 [Introdução a ClickHouse: analytics, observabilidade e IA em um só lugar](https://clickhouse.com/pt-BR/company/events/Intro-CH-PT) - 2026 年 10 月 20 日
* 网络研讨会 [El loop de los agentes de IA: de trazas a evaluaciones con Langfuse](https://clickhouse.com/es/company/events/AI-Agents-Langfuse-ES) - 2026 年 10 月 21 日

### 线上培训

* [Real-time Analytics with ClickHouse: Level 3](https://clickhouse.com/company/events/202610-APJ-Real-time-Analytics-ClickHouse-Level3) - 2026 年 10 月 16 日
* [ClickHouse Fundamentals](https://clickhouse.com/company/events/202611-AMER-ClickHouse-Fundamentals) - 2026 年 11 月 4 日
* [Observability with ClickStack Fundamentals](https://clickhouse.com/company/events/202611-AMER-EMEA-Observability-with-ClickStack) - 2026 年 11 月 11 日

### AMER 地区活动

* [DevOpsDays Bogotá](https://devopsdays.org/events/2026-bogota/welcome/) - 哥伦比亚波哥大 - 2026 年 10 月 23 日
* [AI Builders Night New York @ Modal](https://clickhouse.com/company/events/202611nycmodal) - 纽约 - 2026 年 11 月 3 日
* [LibreChat Meetup New York](https://clickhouse.com/company/events/202611librechatnyc) - 布鲁克林 - 2026 年 11 月 5 日
* [Observability with ClickStack Fundamentals Kubecon Training](https://clickhouse.com/company/events/202611slckubecon) - 盐湖城 - 2026 年 11 月 9 日
* [AI Builders Night](https://clickhouse.com/company/events/20261109SF) - 旧金山 - 2026 年 11 月 9 日
* [KubeCon + CloudNativeCon North America](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/) - 盐湖城 - 2026 年 11 月 10 日
* [SuperComputing 2026](https://sc26.supercomputing.org/) - 2026 年 11 月 15 日
* [San Francisco Data Engineering Meetup](https://clickhouse.com/company/events/202611sfdemeetup) - 旧金山 - 2026 年 11 月 17 日
* [Toronto Data Engineering Meetup](https://clickhouse.com/company/events/202611toronoto) - 多伦多 - 2026 年 11 月 18 日
* [AWS re:Invent](https://reinvent.awsevents.com/) - 拉斯维加斯 - 2026 年 11 月 30 日

### EMEA 地区活动

* [Hayadata Israel](https://www.google.com/search?q=hayadata+tel+aviv) - 2026 年 10 月 20 日
* [PostgreSQL Conference Europe](https://www.postgresql.org/about/event/pgconfeu-2026-2587/) - 2026 年 10 月 20–23 日
* [AWS Cloud Days Riyadh](https://aws.amazon.com/events/cloud-days/riyadh/) - 2026 年 10 月 21 日
* [VDS Startup Valencia](https://vds.tech/) - 2026 年 10 月 21–22 日
* [London In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202610-EMEA-London-Real-time-Analytics-w-ClickHouse) - 2026 年 10 月 21 日
* [AI Builders and Analytics London](https://clickhouse.com/company/events/ai-builders-and-analytics-oct-london-2026) - 2026 年 10 月 21 日
* [AI Builders and Databases Dubai](https://luma.com/clickh-vtzf) - 2026 年 10 月 22 日
* [Battle of the Quants London](https://battleofthequants.com/london-2026/) - 2026 年 10 月 22 日
* [Dublin In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202610-EMEA-Dublin-Real-time-Analytics-w-ClickHouse) - 2026 年 10 月 23 日
* [CDO Frankfurt](https://thenetwork-group.com/dach-chief-data-officer-network/) - 2026 年 11 月 2–3 日
* [AI Builders and Databases Madrid](https://luma.com/clickh-1qqg) - 2026 年 11 月 3 日
* [Krakow 2-day In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202611-EMEA-Krakow-Real-time-Analytics-w-ClickHouse) - 克拉科夫 - 2026 年 11 月 3 日
* [AI Builders and Databases Krakow](https://luma.com/clickh-az0n) - 克拉科夫 - 2026 年 11 月 4 日
* [Forward Data Paris](https://forward-data-conference.com/en/) - 2026 年 11 月 16 日
* [Paris 2-day In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202611-EMEA-Paris-Real-time-Analytics-w-ClickHouse) - 巴黎 - 2026 年 11 月 25 日
* [AI Builders and Databases Cyprus](https://clickhouse.com/company/events/ai-builders-and-databases-nov-cyprus-2026) - 利马索尔 - 2026 年 11 月 26 日
* [Data TLV Israel](https://datatlv.com/Home.html) - 2026 年 11 月 26 日

### APAC 与日本地区活动

* [Build a unified data stack for real-time AI with Postgres and ClickHouse](https://clickhouse.com/company/events/202610-APJ-Webinar-Build-a-unified-data-stack-Postgres-and-ClickHouse) - 网络研讨会 - 2026 年 10 月 22 日
* [The Agentic Data Stack - Melbourne](https://clickhouse.com/company/events/202611-APJ-Melbourne-The-Agentic-Data-Stack) - 墨尔本 - 2026 年 11 月 5 日
* [The Agentic Data Stack - Sydney](https://clickhouse.com/company/events/202611-APJ-Sydney-The-Agentic-Data-Stack) - 悉尼 - 2026 年 11 月 10 日
* [The Agentic Data Stack - Brisbane](https://clickhouse.com/company/events/202611-APJ-Brisbane-The-Agentic-Data-Stack) - 布里斯班 - 2026 年 11 月 11 日
* [The Agentic Data Stack - Bengaluru](https://clickhouse.com/company/events/202611-APJ-Bengaluru-The-Agentic-Data-Stack) - 班加罗尔 - 2026 年 11 月 12 日
* [The Agentic Data Stack - Auckland](https://clickhouse.com/company/events/202611-APJ-Auckland-The-Agentic-Data-Stack) - 奥克兰 - 2026 年 11 月 17 日
* [The Agentic Data Stack - Wellington](https://clickhouse.com/company/events/202611-APJ-Wellington-The-Agentic-Data-Stack) - 惠灵顿 - 2026 年 11 月 18 日

## 总结

- **CostBench 的真正信息量在拆分账本，而不是那个倍数**：752 倍、438 倍、512 倍都是「每美元端到端性能」的比值，随查询频率放大。要把结论用到自己身上，得先回答「同一份预聚合结果被查多少次」；查询频率低的场景，差距会明显收窄。
- **`LIMIT ... AFTER/UNTIL` 是日志分析体验层面的改进**：它把「锚定一条事件、再取随后的上下文」从两次扫描加拼装变成一次扫描，前提是结果有序，也就是日志表按时间做 `ORDER BY`。
- **可执行 UDF 的 `deterministic` 标记容易被忽略但很关键**：它决定了带 UDF 的查询能不能进查询缓存。对不变的纯函数（比如 token 计数、正则归一化）标上它，同一个查询第二次就便宜得多。
- **26.9 里 Hoang 那批 PR 说明 PromQL 支持已经进入「抠执行路径」的阶段**：空 `by()` 走快路径、`NaN` 不再被计为变化、`LIMIT BY` 提前停止读取，这些都是语义不变但资源消耗下降的改动。
- **agent 记忆的持久化是 chDB Durable Layer 想解决的问题**：本地副本负责快，对象存储负责活得比机器久，两者分工让「换环境继续」不再需要导数据。

一句话概括：这一期没有颠覆性的新东西，但 26.9 的 `LIMIT` 扩展、可执行 UDF 的 GA，加上 CostBench 把「写入时预聚合」的账算清，正好覆盖了实时分析从查询写法到成本结构的三个层面。
