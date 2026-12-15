# ClickHouse 2026 年 8 月通讯

> 原文标题：August 2026 newsletter
> 原文链接：https://clickhouse.com/blog/202608-newsletter
> 发布日期：2026-08-21
> 原文作者：Mark Needham

---

## 核心要点

- **26.7** 版本发布了有史以来最长的版本说明：hash join 通过缩减 probe 侧输入与缩小 build 侧哈希表提效，多表连接的顺序也改由优化器自动决定。
- text index 现在存储 token 位置，这是在 Hacker News 数据集上让短语 `"Google web search"` 查询快 **40 倍**的关键能力。
- `EXPLAIN` 新增成员 `EXPLAIN ANALYZE`：真实执行每个查询处理阶段、丢弃结果行，并用实测数据标注逻辑执行计划树。
- Andy Pavlo 从卡内基梅隆大学（2013 年起任教）加入 ClickHouse，组建 **ClickHouse Labs** 应用研究实验室，同时协助 ClickHouse PostgreSQL 团队把托管服务做成性能与可靠性上的市场领先者。
- Alexey 把 ClickBench 扩展成[交互式 playground](https://benchmark.clickhouse.com/playground)：基于 Firecracker microVM，可在 **100 多套**数据库系统上对 1 亿条记录的 ClickBench 数据集跑即席查询。
- ClickStack 团队用自研 MCP server 与「直接给 agent SQL 访问权」对比：在 5 个可复现场景、数百万条合成日志与 span 上，前者准确率高出 **7–20 个百分点**。

## 导读

这是 ClickHouse 2026 年 8 月的月度通讯。本月三件大事：26.7 版本（连接优化、带位置的 text index、`EXPLAIN ANALYZE`）、Andy Pavlo 加盟并成立 ClickHouse Labs、以及 ClickBench playground 上线。除此之外收了一批实操向的文章：TTL 到期与分区键配置的关系、Postgres 与 ClickHouse 的分工、ClickHouse Managed Postgres 的一轮更新、ClickStack MCP server 的评测框架，以及若干关于向量搜索、WAL 限流与可观测性的快讯。读完你能判断哪些条目属于「现在就该跟进」，哪些只是方向性信号。

---

一个新的数据库研究实验室、一个覆盖 100 多套数据库的交互式 playground、以及我们有史以来最长的版本发布帖——在 ClickHouse 的世界里，这只是一个普通的月份！

本期中，来认识 ClickHouse 团队的新成员 Andy Pavlo，了解 26.7 有什么新东西，并跟进 ClickHouse Managed Postgres、可观测性、向量搜索等领域的最新进展。

另外别忘了报名 Open House 路演——未来六周它将到访六个城市。

## 本月精选社区成员：Manuel Raimann {#featured-community-member}

本月的精选社区成员是 Manuel Raimann，Redact.dev 的工程负责人。

![](https://clickhouse.com/uploads/aug2026_nl_image2_da6d187c72.png)

Manuel 在最近的 ClickHouse 26.7 版本中贡献了一系列性能改进。他的工作把宽整数比较提速最多 **7 倍**、Delta 解压最多 **5 倍**、统计与位运算聚合最多 **4 倍**。他还让数值数组运算与主键索引过滤变快了。

除了给 ClickHouse 贡献代码，他也参与开源项目 [Deadlock API](https://github.com/deadlock-api)——为 Deadlock 提供游戏数据与分析，这是 Valve 即将推出的一款把第三人称射击与 MOBA 玩法结合起来的游戏。

➡️ [在 LinkedIn 上与 Manuel 建立联系](https://www.linkedin.com/in/manuel-raimann/)

## Open House 路演 {#open-house-roadshow}

[Open House 路演](https://clickhouse.com/company/events?category=Open+House)仍在继续，接下来会到访[阿姆斯特丹](https://clickhouse.com/openhouse/amsterdam-2026)（9 月 1 日）、[新加坡](https://clickhouse.com/openhouse/singapore-2026)（9 月 24 日）和[伦敦](https://clickhouse.com/openhouse/london-2026)（9 月 30 日）。

每一站都会有来自 ClickHouse 员工与客户的演讲，以及可选的培训工作坊。

我们还将到访纽约、班加罗尔和慕尼黑。

➡️ [查看所有 Open House 场次](https://clickhouse.com/company/events?category=Open+House)

## 26.7 版本 {#clickhouse-release-26-7}

![](https://clickhouse.com/uploads/aug2026_nl_image3_8a04d0e120.png)

26.7 版本的发布帖是我们迄今为止最长的一篇。简洁当然有价值，但这次我们放自己一马——需要告诉你们的功能实在太多了！

和往常一样，我们有连接（join）优化。hash join 算法通过减少 probe 侧输入、缩小 build 侧哈希表变得更高效。ClickHouse 现在还会自动决定多表查询里 join 的排列顺序。

text index 现在会存储 token 位置，这是高效短语搜索所必需的能力。我们在 Hacker News 数据集上做了测试，查询短语 `"Google web search"` 快了 40 倍。

`EXPLAIN` 子句多了一个新成员：`EXPLAIN ANALYZE`。它会真实执行每一个查询处理阶段，然后丢弃结果行，并用实际执行过程中采集到的测量值来标注逻辑执行计划树。

这只是一小口试味——其余内容留给你们自己去读发布帖！

➡️ [阅读版本发布帖](https://clickhouse.com/blog/clickhouse-release-26-07)

> 💡 **译注**：text index 存不存 token 位置，决定了「词查询」和「短语查询」是两种复杂度。只存「文档里出现过这个词」的倒排表，能快速定位候选文档，但「Google web search」这种相邻短语还得回到原文逐处验证位置关系，代价随候选文档数线性上升。存了位置之后，引擎可以直接对三个词的 postings 做位置偏移求交，在索引层就淘汰掉绝大多数假阳性。40 倍的差距来自这里——不是索引更小或更快，而是少读了大量根本不需要的行。

## Andy Pavlo 加入 ClickHouse，组建 ClickHouse Labs {#andy-pavlo-clickhouse-labs}

![](https://clickhouse.com/uploads/aug2026_nl_image4_a677393785.png)

本月（也许还是今年？）最大的新闻是 Andy Pavlo 加入 ClickHouse 组建 ClickHouse Labs。Andy 此前自 2013 年起在卡内基梅隆大学计算机科学系任教。

ClickHouse Labs 是一个应用研究实验室，将开展具有科学价值的研究，并帮助把其中最好的想法转化为对用户真正重要的技术。

除了为改进 ClickHouse 孵化想法，实验室还将与 ClickHouse PostgreSQL 团队合作，帮助其托管服务在性能与可靠性上成为市场领先者。

➡️ [阅读博客文章](https://clickhouse.com/blog/andy-pavlo-joins-clickhouse)

## 你的 TTL 正在正常工作。这也许正是问题所在。 {#ttl-working-problem}

![](https://clickhouse.com/uploads/aug2026_nl_image5_d9dfb8de97.png)

Amrelboridy 的磁盘一直在被填满，却找不到任何线索。没有孤儿 part，也没有 detached part，数据保留策略看起来也健康。

在这篇文章里，Amrelboridy 解释了当一行的 Time To Live（TTL）到期时 ClickHouse 内部发生了什么，以及为什么配置好分区键能帮你省掉很多麻烦。

➡️ [阅读博客文章](https://medium.com/@amrelboridy7/your-ttl-is-working-that-might-be-the-problem-3ed30cdb1492)

> 💡 **译注**：这里的反直觉之处在于 TTL 的删除粒度。ClickHouse 的 TTL 是在合并（merge）过程中按 part 生效的：只有当某个 part 里**所有**行都过期时，整个 part 才会被直接丢弃；只要有部分行还没到期，引擎就得把整个 part 重写成新 part，把过期行剔掉、把保留行写回去。如果分区键选得让新旧数据混在同一个分区里，那么每次 TTL 触发都意味着「重写近似全量数据」，磁盘占用会在重写期间短暂翻倍——看起来就像「TTL 没生效」。按月分区、让分区边界与 TTL 周期对齐，才能让淘汰退化成一次元数据操作。

## Alexey 为 110 套数据库系统做了个 playground {#clickbench-playground}

![](https://clickhouse.com/uploads/aug2026_nl_image6_9f76946ede.png)

Alexey 扩展了 ClickBench——一个面向分析型数据库的基准测试——加入了[交互式 playground](https://benchmark.clickhouse.com/playground)。你可以在 1 亿条记录的 ClickBench 数据集上对 100 多套数据库系统跑即席查询。

playground 跑在 AWS EC2 实例上的 Firecracker microVM 里；在文章里 Alexey 解释了为什么这是唯一同时满足「强隔离、成本合理、启动快」的方案。

➡️ [阅读博客文章](https://clickhouse.com/blog/clickbench-playground)

> 💡 **译注**：为什么是 microVM 而不是容器？这里要同时满足三个约束：陌生人提交任意 SQL，必须让查询之间以及查询与宿主之间强隔离；100 多套系统不可能常驻，所以实例要能秒级启动；整套东西还要便宜到可以公开给人随便玩。容器共享内核，隔离强度不够；传统虚拟机启动太慢、开销太大。Firecracker 用极简的设备模型把单台 microVM 的内存与启动开销压到接近容器，同时保留硬件虚拟化边界——这三个约束同时被满足，才让这个 playground 在工程上成立。

## Postgres vs ClickHouse 是个错误的问题。我两个都用。 {#postgres-clickhouse-use-both}

![](https://clickhouse.com/uploads/aug2026_nl_image7_6b7745d2de.png)

Artem Senenko 解释说，「Postgres vs ClickHouse」是个错误的问题，因为这两个数据库解决的是不同的问题。

他用 Postgres 存可变数据，比如监控项、故障、团队和配置。但持续增长的、不可变的检查结果流则写入 ClickHouse，以获得高效的存储与快速的分析查询。

文章大部分篇幅在讲优化 ClickHouse 的方法，包括压缩编解码器、带租户感知的排序键、按行的保留期，以及为看板做预聚合的物化视图。

➡️ [阅读博客文章](https://dev.to/slima4/postgres-vs-clickhouse-i-use-both-4-tricks-from-the-split-4420)

## ClickHouse Managed Postgres 有什么新东西：客户通知、更好的可观测性、更快的备份、扩展等等 {#managed-postgres-updates}

![](https://clickhouse.com/uploads/aug2026_nl_image8_83db185c09.jpg)

在最新一期 What's New in ClickHouse Managed Postgres 中，我们带来了更顺畅的入门体验、主动的存储通知、更丰富的可观测性，以及针对 10 TB 以上数据库更快、更可预测的备份。

我们也扩展了扩展（extension）生态：pg_re2 让正则查询快最多 **9 倍**；对 pg_clickhouse 与 pg_stat_ch 的改进，则让 Postgres 与 ClickHouse 之间的分析执行和查询监控更高效。

➡️ [阅读博客文章](https://clickhouse.com/blog/managed-postgres-notifications-observability-backups)

## 我们如何构建并评估面向 SRE agent 的 MCP server {#clickstack-mcp-server-evals}

![](https://clickhouse.com/uploads/aug2026_nl_image9_ea46a1d641.jpg)

Brandon Pereira 解释了 ClickStack 团队如何构建 hdx-evals——一个用于衡量 AI agent 调查生产故障时可靠性的开源框架。

在五个包含数百万条合成日志与 span 的可复现场景中，专门打造的 ClickStack MCP server 比让 agent 通过 ClickHouse MCP server 直接访问 SQL 高出 7–20 个百分点。

Brandon 还探讨了工具 schema、响应设计、可操作的错误信息以及查询速度如何影响 agent 的准确性与一致性。

➡️ [阅读博客文章](https://clickhouse.com/blog/benchmarking-the-clickstack-mcp-server-with-hdx-evals)

> 💡 **译注**：为什么「给 agent 一个专用 MCP server」比「给它 SQL 权限」分数更高？差别在于**决策空间的大小**。裸 SQL 要求模型自己知道表结构、该用哪个字段做时间过滤、如何避免全表扫描——每一步都可能出错，而错误信息又无法指导下一步。专用 MCP server 把常见调查动作（比如「列出某服务最近的错误 span」）封装成带明确参数的单一工具，schema 本身就是使用说明，错误返回也能直接告诉 agent 该改什么。7–20 个百分点的差距，本质上是把「怎么写查询」这段容易失败的推理，换成了「选哪个工具」这段容易成功的判断。

## 快讯 {#quick-reads}

* Kaushik Iska 解释了 [ClickHouse Managed Postgres 如何用分层的、感知 WAL 的写入限流](https://clickhouse.com/blog/wal-backpressure-clickhouse-managed-postgres)：在归档积压填满磁盘之前先让客户端慢下来，给归档进程留出恢复时间，随后自动恢复满吞吐。
* Arsad Tanzim 搭了一个 [ClickHouse、OpenTelemetry 与 Grafana 的原型](https://medium.com/@arsadtanzim/i-tried-replacing-my-logs-metrics-and-traces-stack-with-just-clickhouse-1dbbaa69d083)，把日志、指标和链路统一到一个可以用 SQL 查询的后端里。
* Mohamed Hussain S [实测了 ClickHouse 的向量搜索](https://medium.com/stackademic/can-clickhouse-replace-a-vector-database-i-actually-tested-it-9f0c54f2b036)，结论是：当 embedding 与分析数据放在一起时，它可以替代专用向量数据库；而只有向量、且持续高频写入的负载，仍更适合专用系统。
* Jordan Simonovski [把一台 Gaggia 意式咖啡机变成了接入 OpenTelemetry 的系统](https://clickhouse.com/blog/espresso-machine-observability-with-otel)：ESP32 与家用传感器的数据流进 ClickStack，再用一个 LLM agent 把每一杯萃取变成可执行的冲煮建议。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内即可上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1616-get-started-today-sign-up&utm_blogctaid=1616)

---

## 近期活动 {#upcoming-events}

### 全球线上活动

* [PostgreSQL and ClickHouse, Better Together](https://clickhouse.com/company/events/202608-APJ-PostgreSQL-ClickHouse-Better-Together) - 2026 年 8 月 25 日
* [Data Architecture Blueprints featuring Zappi](https://clickhouse.com/company/events/202608-AMER-Webinar-Data-Architecture-Zappi) - 2026 年 8 月 26 日
* [ClickHouse Managed Postgres 소개: pg_clickhouse로 구현하는 실시간 분석](https://clickhouse.com/company/events/webinar-managed-postgres-korea-sept17) - 2026 年 9 月 17 日

### 线上培训

* [Query Optimization with ClickHouse Workshop](https://clickhouse.com/company/events/202609-APJ-query-optimization-workshop) - 2026 年 9 月 29 日
* [Real-time Analytics with ClickHouse: Level 1](https://clickhouse.com/company/events/202610-APJ-Real-time-Analytics-ClickHouse-Level1) - 2026 年 10 月 20 日
* [Real-time Analytics with ClickHouse: Level 2](https://clickhouse.com/company/events/202610-APJ-Real-time-Analytics-ClickHouse-Level2) - 2026 年 10 月 21 日
* [Real-time Analytics with ClickHouse: Level 3](https://clickhouse.com/company/events/202610-APJ-Real-time-Analytics-ClickHouse-Level3) - 2026 年 10 月 22 日

### AMER 地区活动

* [Fulham Football Club Premier League Watch Party](https://www.premierleague.com/en/coast-to-coast) - 亚特兰大 - 2026 年 8 月 24 日
* [Vancouver Data Engineering Meetup](https://clickhouse.com/company/events/vancouver202608) - 2026 年 8 月 25 日
* [Better Days: A Hackathon — San Francisco](https://clickhouse.com/company/events/sfhackathon202608) - 2026 年 8 月 28 日
* [The Boston Data Party Trivia Night](https://clickhouse.com/company/events/boston202608) - 2026 年 8 月 31 日
* [AWS Summit Sao Paulo](https://aws.amazon.com/pt/events/summits/sao-paulo/) - 2026 年 9 月 3 日
* [DevOpsDays Santiago](https://santiago.devopsdayschile.cl/) - 2026 年 9 月 8–9 日
* [Open House Roadshow New York](https://clickhouse.com/openhouse/nyc-2026) - 9 月 10 日
* [Hands-on training: Building agents with ClickHouse and LibreChat — Boston](https://luma.com/clickh-nw1d) - 9 月 14 日
* [Astronomer Orchestrate Everything](https://www.astronomer.io/events/orchestrate-everything) - 2026 年 9 月 16 日
* [dbt Summit](https://www.getdbt.com/dbt-summit) - 拉斯维加斯 - 2026 年 9 月 15–18 日
* [All In Conference](https://allinevent.ai/) - 蒙特利尔 - 2026 年 9 月 16–17 日
* [Rows and Columns summit San Francisco](https://luma.com/clickh-wavw) - 9 月 22 日
* [Google Cloud Summit Brasil](https://cloudonair.withgoogle.com/events/google-cloud-summit-brasil-2026-1) - 2026 年 9 月 23–24 日
* [Runway by RunReveal](https://runway.runreveal.com/) - 旧金山 - 2026 年 9 月 29 日
* [CoreWeave Fully Connected](https://coreweave.com/fully-connected-2026) - 旧金山 - 2026 年 9 月 29 日–10 月 2 日

### EMEA 地区活动

* [Amsterdam In-person training - From 0 to Production: Observing and Improving AI Agents with Langfuse](https://clickhouse.com/company/events/202609-EMEA-Amsterdam-AI-Agents-w-Langfuse) - 2026 年 9 月 1 日
* [Amsterdam In-person training - One Database, Every Workload: A ClickHouse Workshop](https://clickhouse.com/company/events/202609-EMEA-Amsterdam-One-Database-Every-Workload) - 2026 年 9 月 1 日
* [Open House Roadshow Amsterdam](https://clickhouse.com/company/events/202609-amsterdam-open-house) - 2026 年 9 月 1 日
* [The Agentic Data Stack, Berlin](https://clickhouse.com/company/events/202609-EMEA-DACH-Germany-Berlin-The-Agentic-Data-Stack) - 2026 年 9 月 2 日
* [AWS Summit Tel Aviv](https://aws.amazon.com/events/summits/tel-aviv/) - 2026 年 9 月 10 日
* [Tech Race Warsaw](https://techracesummit.com/) - 2026 年 9 月 10 日
* [The Agentic Data Stack](https://clickhouse.com/company/events/202609-EMEA-UKI-Roundtable-AgenticLLMStack) - 伦敦 - 2026 年 9 月 11 日
* [ClickHouse Amsterdam Meetup @ Adyen](https://clickhouse.com/company/events/ai-builders-and-databases-sep-amsterdam-2026) - 2026 年 9 月 15 日
* [AI Builders and Databases Happy Hour Cape Town](https://clickhouse.com/company/events/ai-builders-and-databases-sep-cape-town-2026) - 2026 年 9 月 15 日
* BigData Paris
* [The Agentic Data Stack - Paris](https://clickhouse.com/company/events/202609-EMEA-France-Paris-The-Agentic-Data-Stack) - 2026 年 9 月 17 日
* [The Agentic Data Stack - Zurich](https://clickhouse.com/company/events/202609-EMEA-DACH-Zurich-The-Agentic-Data-Stack) - 2026 年 9 月 17 日
* IDC Madrid - 2026 年 9 月 22 日
* AI Engineer Paris（Langfuse）- 2026 年 9 月 22–24 日
* [Stockholm In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202609-EMEA-Stockholm-Real-time-Analytics-w-ClickHouse) - 2026 年 9 月 23 日
* [AI Builders and Databases Barcelona](https://luma.com/p7td11mb) - 2026 年 9 月 23 日
* BigDataLondon - 2026 年 9 月 23–24 日
* FabCON - 9 月 28 日–10 月 1 日
* [AI Builders and Databases Paris](https://clickhouse.com/company/events/ai-builders-and-databases-sep-paris-2026) - 2026 年 9 月 29 日
* [Agentic AI Forum Dubai](https://www.agenticaiforum.net/) - 2026 年 9 月 30 日
* [London In-person training - From 0 to Production: Observing and Improving AI Agents with Langfuse](https://clickhouse.com/company/events/202609-EMEA-London-AI-Agents-w-Langfuse) - 2026 年 9 月 30 日
* [London In-person training - One Database, Every Workload: A ClickHouse Workshop](https://clickhouse.com/company/events/202609-EMEA-London-One-Database-Every-Workload) - 2026 年 9 月 30 日
* [Open House Roadshow London](https://clickhouse.com/openhouse/london-2026) - 2026 年 9 月 30 日
* [Munich In-person training - From 0 to Production: Observing and Improving AI Agents with Langfuse](https://clickhouse.com/company/events/202610-EMEA-Munich-AI-Agents-w-Langfuse) - 2026 年 10 月 6 日
* [Munich In-person training - One Database, Every Workload: A ClickHouse Workshop](https://clickhouse.com/company/events/202610-EMEA-Munich-One-Database-Every-Workload) - 2026 年 10 月 6 日
* [Open House Roadshow Munich](https://clickhouse.com/company/events/202610-munich-open-house) - 2026 年 10 月 6 日
* [World Summit AI Amsterdam](https://worldsummit.ai/) - 2026 年 10 月 7–8 日
* [AI Builders and Databases Stockholm](https://clickhouse.com/company/events/ai-builders-and-databases-oct-stockholm-2026) - 2026 年 10 月 8 日
* [AI Builders and Databases Tel Aviv](https://clickhouse.com/company/events/ai-builders-and-databases-oct-tel-aviv-2026) - 2026 年 10 月 12 日
* [SRECon Dublin Happy Hour by the Quay](https://luma.com/clickh-6n6u) - 2026 年 10 月 13 日
* [SRECon Dublin](https://www.usenix.org/conference/srecon25emea) - 2026 年 10 月 13–15 日
* [Data Innovation Summit Dubai](https://datainnovationsummit.com/region/mea/) - 10 月 14–15 日
* [Oslo In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202610-EMEA-Oslo-Real-time-Analytics-w-ClickHouse) - 2026 年 10 月 14 日
* PostgreSQL Conference Europe - 2026 年 10 月 20–23 日
* [AWS Cloud Days Riyadh](https://aws.amazon.com/events/cloud-days/riyadh/) - 2026 年 10 月 21 日
* [London In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202610-EMEA-London-Real-time-Analytics-w-ClickHouse) - 2026 年 10 月 21 日
* [AI Builders and Analytics London](https://clickhouse.com/company/events/ai-builders-and-analytics-oct-london-2026) - 2026 年 10 月 21 日
* [AI Builders and Databases Dubai](https://luma.com/clickh-vtzf) - 2026 年 10 月 22 日
* Battle of the Quants London - 2026 年 10 月 22 日
* [Dublin In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202610-EMEA-Dublin-Real-time-Analytics-w-ClickHouse) - 2026 年 10 月 23 日
* [AI Builders and Databases Madrid](https://luma.com/clickh-1qqg) - 2026 年 11 月 3 日
* [AI Builders and Databases Cyprus](https://clickhouse.com/company/events/ai-builders-and-databases-nov-cyprus-2026) - 利马索尔 - 2026 年 11 月 26 日

### APAC 地区活动

* [ClickHouse Melbourne Meetup - Aug 2026](https://clickhouse.com/company/events/ch-mel-meetup-26aug26) - 2026 年 8 月 26 日
* [NEOZO AI Meetup × ClickHouse: How Modern Data Platforms Power AI](https://clickhouse.com/company/events/ch-bkk-meetup-01sep26) - 曼谷 - 2026 年 9 月 1 日
* [Open House Roadshow Bangalore](https://clickhouse.com/company/events/202609-APJ-India-Bangalore-Open-House-Roadshow) - 2026 年 9 月 22 日
* [Open House Roadshow Singapore](https://clickhouse.com/company/events/202609-APJ-ASEAN-Singapore-Open-House-Roadshow) - 2026 年 9 月 24 日

## 总结

- **26.7 的三项改进各自对应一类真实痛点**：hash join 缩减 probe 与 build 两侧，治的是大表连接的内存与扫描开销；自动 join 顺序重排，治的是人在多表查询里排错顺序；`EXPLAIN ANALYZE` 则把「计划对不对」从推断变成实测——它真的跑一遍再丢掉结果行。
- **带位置的 text index 是短语搜索从「能用」到「好用」的分界线**：只有倒排表时，短语查询要在候选文档里逐处验证位置，代价随命中数增长；存了位置就能在索引层做偏移求交，Hacker News 上的 40 倍差距来自少读的行，而不是更快的比较。
- **ClickHouse Labs 的成立信号意义大于当下功能**：Andy Pavlo 的加入意味着优化器、执行引擎这类基础研究会被产品化，而实验室同时承担托管 Postgres 的性能与可靠性目标——这暗示 Postgres 与 ClickHouse 的协同是长期路线，不是短期集成。
- **TTL 那个案例值得当成排查模板**：磁盘被写满而保留策略「看起来健康」，通常意味着删除粒度与分区边界不对齐，每次过期都要重写整个 part。调 TTL 之前先看分区键，比调 TTL 表达式更有效。
- **MCP server 比裸 SQL 高 7–20 个百分点，说明 agent 的瓶颈在决策空间而不在模型**：把调查动作封装成带明确 schema 的单一工具，等于替模型削掉了「怎么写查询」这段最容易失败的推理。
- **Postgres + ClickHouse 的分工是一条稳定的经验线**：可变、小规模、需要事务与约束的数据留在 Postgres；不可变、持续增长、要做聚合分析的数据流进 ClickHouse。把两者对立起来讨论，反而会错过真正的设计问题——边界画在哪。
