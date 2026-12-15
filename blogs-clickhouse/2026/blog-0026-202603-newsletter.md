# ClickHouse 2026 年 3 月通讯

> 原文标题：March 2026 newsletter
> 原文链接：https://clickhouse.com/blog/202603-newsletter
> 发布日期：2026-03-19
> 原文作者：Mark Needham

---

## 核心要点

- **26.2** 版本最受关注的能力是面向流式数据的**基于时间的 block 刷写**：可以按时间间隔而不是行数攒批插入，适合 Wikimedia 最近变更这类低吞吐数据源；同版本还带来 GA 的 text index 与 `QBit` 数据类型、**3.2 倍**更快的 RIGHT/FULL JOIN、以及内嵌的 ClickStack。
- 全文检索正式 **GA**：用原生倒排索引做大规模 token 过滤，取代字符串匹配上的 Bloom filter，结果确定性无假阳性，扫描 granule 数量最多减少 **96%**。
- Hookdeck 把 webhook payload 搜索从 **30 秒以上**压到 **400 毫秒以内**（**60 倍**）：把值哈希进带类型的 bucket 列，配合按时间窗口迭代扫描、凑够结果就停。
- **chDB 4** 新增 Pandas 兼容的 DataStore API，底层在 ClickHouse 引擎上执行、惰性编排成优化后的 pipeline，并已原生进入 Hex notebook。
- Trigger.dev 用 **TRQL** 给多租户共享集群开 SQL 权限：危险操作在语法上就不可能写出来，租户过滤在编译期注入。
- TTL 的关键心智模型：**TTL 在后台 merge 时执行，不在插入时执行**；配合按 TTL 时间单位分区 + `ttl_only_drop_parts=1` 才能干净地整 part 删除。

## 导读

这是 ClickHouse 2026 年 3 月的月度通讯，本月的主线是「把长期在 preview 的能力推到生产可用」：全文检索 GA、text index 与 `QBit` 进 26.2、chDB 4 带着 Pandas 兼容 API 落地。另一条主线是企业级实践——Cloudflare 每天处理 1.61 千万亿条事件、Hookdeck 的 60 倍搜索优化、Trigger.dev 的多租户 SQL 隔离、以及一篇踩过 97% 磁盘水位后写出的 TTL 操作手册。读完你能判断这几件事里哪些是可以立刻试用的能力，哪些是需要提前设计才能避免的坑。

---

大家好，欢迎阅读 2026 年 3 月的 ClickHouse 通讯！

本月内容包括：Geospatial 能力综述、chDB 4 发布、Hookdeck 如何把 payload 搜索变快 60 倍、The Agentic Data Stack，还有更多！

## 本月精选社区成员：Jamie Herre {#featured-community-member}

本月的精选社区成员是 Jamie Herre，Cloudflare 的工程高级总监。

![](https://clickhouse.com/uploads/mar2026_nl_image4_2c5abe927e.png)

Jamie 负责 Cloudflare 分析基础设施的工程工作——这套建在 ClickHouse 之上的系统每天在 300 多个全球数据中心处理超过 1.61 千万亿条事件。

在 [2025 年 8 月的 ClickHouse meetup](https://clickhouse.com/blog/cloudflare) 上，Jamie 分享了他的团队如何同时为「爆炸式增长」和「灾难性故障」做设计。在一次现场演示中，单条查询在 2 秒内扫描了 96 万亿条事件——与此同时，一次模拟的北美故障让欧洲集群悄无声息地接住了全部负载，没有出现任何中断。

➡️ [在 LinkedIn 上与 Jamie 建立联系](https://www.linkedin.com/in/jherre/)

> 💡 **译注**：这里「同时为增长和故障设计」不是修辞。高基数、持续增长的写入量会推着你去做分片和预聚合，而灾难容灾会推着你去做多区域冗余，这两件事的资源预算通常是互相挤压的——多一份副本就少一份可用于扩容的算力。Cloudflare 那次演示真正证明的是「容量余量被设计成了可转移的」：欧洲集群平时并不需要扛住全球流量，但拓扑和路由让它能在北美整体消失时接管，这比单纯的副本数更能说明架构弹性。至于「2 秒扫描 96 万亿条事件」这种数字，注意它是被扫描而不是被返回，靠的是列裁剪与跳过索引，不是把数据全部读进内存。

## 近期活动 {#upcoming-events}

### 全球线上活动 {#global-virtual-events}

* [v26.3 Community Call](https://clickhouse.com/company/events/v26-3-community-release-call) - 2026 年 3 月 26 日
* [CDC ClickPipes: 데이터베이스를 ClickHouse로 복제하는 가장 빠른 방법](https://clickhouse.com/company/events/202604-APJ-Korea-Webinar-CDC-ClickPipes) - 2026 年 4 月 1 日
* [Under-the-Hood: ClickHouse Incremental Materialized Views and Dictionaries](https://clickhouse.com/company/events/202603-AMER-Webinar-MaterializedViews) - 2026 年 4 月 9 日
* [Combining Postgres & ClickHouse to Build a Unified Data Stack](https://clickhouse.com/company/events/202604-APJ-Webinar-Unified-Data-Stack-ClickHouse-Postgres) - 2026 年 4 月 22 日

### 线上培训 {#virtual-training}

* [Observability with ClickStack: Level 3](https://clickhouse.com/company/events/202603-AMER-EMEA-Observabiity-with-ClickStackLevel3) - 2026 年 3 月 25 日
* [Observability with ClickStack: Level 2](https://clickhouse.com/company/events/202604-AMER-EMEA-Observabiity-with-ClickStackLevel2) - 2026 年 4 月 7 日
* [Query Optimization with ClickHouse Workshop](https://clickhouse.com/company/events/202604-APJ-query-optimization) - 2026 年 4 月 7 日

### AMER 地区活动 {#events-in-amer}

* [SRECon](https://clickhouse.com/company/events/20250325) - 西雅图 - 2026 年 3 月 25 日
* [Bay Area Iceberg Meetup: RSA Edition](https://clickhouse.com/company/events/20260324RSA) - 旧金山 - 2026 年 3 月 24 日
* [Seattle Observability Meetup](https://clickhouse.com/company/events/20260326OBS) - 西雅图 - 2026 年 3 月 26 日
* Fireside Chat in San Francisco: Column Stores & the Evolution of Observability - 旧金山 - 2026 年 3 月 31 日
* [Seattle Startup Summit](https://clickhouse.com/company/events/20260401Start) - 西雅图 - 2026 年 4 月 1 日
* [Iceberg Summit](https://clickhouse.com/company/events/2026048ICEY) - 旧金山 - 2026 年 4 月 8 日
* [AI Demo Night](https://clickhouse.com/company/events/20260409SF) - 旧金山 - 2026 年 4 月 9 日
* [Google Cloud Next 2026](https://clickhouse.com/company/events/google-cloud-next-2026) - 拉斯维加斯 - 2026 年 4 月 22 日
* [House Party, Google Cloud Next](https://clickhouse.com/company/events/2026-houseparty-google-next) - 拉斯维加斯 - 2026 年 4 月 22 日
* [Open House](https://clickhouse.com/company/events/202605-global-open-house) - 旧金山 - 2026 年 5 月 26 日

### EMEA 地区活动 {#events-in-emea}

* [ClickHouse Meetup Munich](https://clickhouse.com/company/events/202603-EMEA-Munich-meetup) - 慕尼黑 - 2026 年 3 月 19 日
* [KubeCon EU](https://talk.clickhouse.com/MjM4LUZQQy0zMTcAAAGgUzZGmrCsh9LwlOhfQ5S4NuJ8xeCq3mUb8G5BcC77kIWCSLiIIgxcRMEPPICfZJY68i42uok=) - 阿姆斯特丹，3 月 23–26 日 - 2 号馆 261 号展位
* [DW&BI](https://talk.clickhouse.com/MjM4LUZQQy0zMTcAAAGgUzZGmmaesRMWlmOCJFDfP-dRMIF62KX7wSNwW7XuKDPuAZhovJEFU7vmLZKWfQhES_NXQvg=) - 乌得勒支，3 月 24 日
* [ClickHouse x Apache Kafka x AWS](https://clickhouse.com/company/events/202603-EMEA-Milan-meetup) - 米兰 - 2026 年 3 月 26 日
* [ClickHouse x AWS x DoiT - Gaming and Betting AI Workshop](https://ti.to/maltaawsusergroup/gen-a-i-day-malta/with/lpqxlepi9ww) - 马耳他 - 2026 年 3 月 26 日
* [Lunch & Learn with ClickHouse](https://clickhouse.com/company/events/202603-EMEA-Benelux-Amsterdam-LunchandLearn) - 阿姆斯特丹 - 2026 年 3 月 31 日
* [AWS Summit Paris](https://aws.amazon.com/events/summits/paris/) - 巴黎，4 月 1 日 - Level 1（G3 附近）
* [Amsterdam In-Person Training: Observability with ClickStack](https://clickhouse.com/company/events/202604-EMEA-Observability-with-ClickStack) - 阿姆斯特丹 - 2026 年 4 月 8 日
* [CTO Networking Event with ClickHouse, AWS, Confluent & DoiT](https://events.confluent.io/awsstartupexchangevienna2026) - 维也纳 - 2026 年 4 月 9 日
* [Scaling the Enterprise AI Operating Model](https://luma.com/wjv3v1tn) - 柏林 - 2026 年 4 月 14 日
* [Paris In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202604-EMEA-Paris-Real-time-Analytics-w-ClickHouse) - 巴黎 - 2026 年 4 月 15 日
* [ClickHouse Meetup in Dublin](https://www.meetup.com/clickhouse-ireland-user-group/events/313793261) - 都柏林 - 2026 年 4 月 16 日
* [GrafanaCON](https://grafana.com/events/grafanacon/) - 巴塞罗那 - 2026 年 4 月 20–22 日
* [Barcelona In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202604-EMEA-Barcelona-Real-time-Analytics-w-ClickHouse) - 巴塞罗那 - 2026 年 4 月 20 日
* [AWS Summit London](https://aws.amazon.com/events/summits/london/) - 伦敦 - 4 月 22 日 - G18 展位
* [Rise of AI Berlin](https://riseof.ai/conference-2026/) - 柏林 - 2026 年 5 月 5–6 日
* [AWS Summit Tel Aviv](https://aws.amazon.com/events/summits/tel-aviv/) - 特拉维夫 - 2026 年 5 月 6 日
* [Data Innovation Summit](https://datainnovationsummit.com/) - 斯德哥尔摩 - 2026 年 5 月 6–8 日
* [Gartner Data & Analytics](http://gartner.com/en/data-analytics) - 伦敦 - 2026 年 5 月 11–13 日
* [Revolution Banking](https://www.revolutionbanking.es/) - 马德里 - 2026 年 5 月 12 日
* [Platforma 2026](https://www.platfor-ma.com/) - 特拉维夫 - 2026 年 5 月 20 日
* [AWS Summit Hamburg](https://aws.amazon.com/events/summits/hamburg/) - 汉堡 - 2026 年 5 月 20 日
* [London 2-day In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202605-EMEA-London-Real-time-Analytics-w-ClickHouse) - 伦敦 - 2026 年 5 月 19 日
* [ClickHouse Meetup London](https://www.meetup.com/clickhouse-london-user-group/events/313759007/) - 伦敦 - 2026 年 5 月 19 日
* [Google Summit Madrid](https://cloudonair.withgoogle.com/events/cloud-ai-live-madrid-2026) - 马德里 - 2026 年 5 月 28 日

### APAC 地区活动 {#events-in-apac}

* [Python Asia 2026](https://2026.pythonasia.org/) - 马尼拉 - 2026 年 3 月 21–22 日
* [Postgres + ClickHouse: Building a Real-Time Open-Source Data Stack](https://clickhouse.com/company/events/meetup-nz-23mar2026) - 奥克兰 - 2026 年 3 月 23 日
* [DataEngBytes Auckland](https://dataengbytes.com/2026/auckland) - 2026 年 3 月 24 日
* [Wellington Data Eng Meetup](https://clickhouse.com/company/events/meetup-nz-25mar2026) - 惠灵顿 - 2026 年 3 月 25 日
* [ClickHouse Shenzhen Meetup](https://clickhouse.com/company/events/202603-apj-shenzhen-meetup) - 深圳 - 2026 年 3 月 28 日
* [Korean Webinar: CDC ClickPipes: 데이터베이스를 ClickHouse로 복제하는 가장 빠른 방법](https://clickhouse.com/company/events/202604-APJ-Korea-Webinar-CDC-ClickPipes) - 2026 年 4 月 1 日
* [Data Streaming World Mumbai](https://events.confluent.io/dswt2026mumbai) - 2026 年 4 月 13 日
* [Data Streaming World Bangalore](https://events.confluent.io/dswt2026bangalore) - 2026 年 4 月 16 日
* [Taipei Open Source Meetup](https://clickhouse.com/company/events/taipei-open-source-meetup) - 台北 - 2026 年 4 月 16 日
* [Bangalore Meetup with Alexey Milovidov](https://www.meetup.com/clickhouse-bangalore-user-group/events/313739871/) - 2026 年 4 月 18 日
* [Data Streaming World Jakarta](https://events.confluent.io/dswt2026jakarta) - 2026 年 4 月 21 日
* [APJ Webinar: Combining Postgres & ClickHouse to Build a Unified Data Stack](https://clickhouse.com/company/events/202604-APJ-Webinar-Unified-Data-Stack-ClickHouse-Postgres) - 2026 年 4 月 22 日
* [Ho Chi Minh In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202604-APJ-HoChiMinh-Real-time-Analytics-with-ClickHouse) - 胡志明市 - 2026 年 4 月 22 日
* [AWS Summit Bengaluru](https://aws.amazon.com/events/summits/bengaluru/) - 2026 年 4 月 22–23 日

## 26.2 版本 {#26-2-release}

![](https://clickhouse.com/uploads/mar2026_nl_image9_00d00cbf75.png)

ClickHouse 26.2 版本里我最喜欢的能力，是面向流式数据的**基于时间的 block 刷写**。它让你按时间间隔而不是按行数攒批插入，对 Wikimedia 最近变更这类低吞吐数据源很有用。

这个版本还带来了生产可用的 text index 与 `QBit` 数据类型、快 3.2 倍的 RIGHT/FULL JOIN，以及内嵌在产品里的 ClickStack 可观测性。

➡️ [阅读版本发布帖](https://clickhouse.com/blog/clickhouse-release-26-02)

> 💡 **译注**：按行数攒批的隐含前提是「写入速率稳定」。低频数据源恰恰破坏这个前提：如果一条 feed 一分钟只来几十行，等攒够一万行意味着数据要在内存里躺上几十分钟，实时性就没了；反过来如果为了实时性把阈值调到很低，又退化成小批量写入、part 数量爆炸。改成按时间间隔刷写，等于把「新鲜度」变成可以直接声明的 SLA——最长等多久一定落盘——而写入量的大小交给时间窗自然调节。`QBit` 则走另一个方向：它是为向量检索设计的位切片量化类型，用更少的比特存近似向量，在召回率与内存之间换取一个可调的档位。

## 在 ClickHouse Cloud 中构建企业级 Postgres 服务 {#building-towards-an-enterprise-grade-postgres-service}

![](https://clickhouse.com/uploads/mar2026_nl_image3_b4e4cebe10.jpg)

Sai Srirampur 介绍了即将登陆 ClickHouse Cloud 的企业级 Postgres 服务，带来跨可用区高可用、时间点恢复（PITR）、自动备份，以及面向 ClickHouse 集成的故障切换安全 CDC slot。

在另一条 Postgres 消息里，Kaushik Iska 介绍了 [pg_stat_ch](https://clickhouse.com/blog/pg_stat_ch-postgres-extension-stats-to-clickhouse)——一个开源 Postgres 扩展，把查询指标直接流进 ClickHouse，用于延迟分析与错误追踪，同时不影响生产性能。

➡️ [阅读博客文章](https://clickhouse.com/blog/enterprise-postgres-service-in-clickhouse-cloud)

## 发布 chDB 4：写 Pandas，跑 ClickHouse，现已登陆 Hex {#announcing-chdb-4}

![](https://clickhouse.com/uploads/mar2026_nl_image10_d4f00e1d08.png)

Ryadh Dahimene 和 Auxten Wang 介绍了 chDB 4，它新增了 Pandas 兼容的 DataStore API，底层在 ClickHouse 引擎上执行。

操作会以惰性的方式编排成一条优化后的 pipeline，并在 ClickHouse 与 Pandas 两个引擎之间自动路由，现在它已经原生可用在 Hex notebook 里。

➡️ [阅读版本发布帖](https://clickhouse.com/blog/chdb.4-0-pandas-hex)

## Trigger.dev 如何在 ClickHouse 之上构建自定义 SQL 语言 {#how-trigger-dev-built-a-custom-sql-language}

![](https://clickhouse.com/uploads/mar2026_nl_image6_3d154dfd7b.png)

Trigger.dev 的 CEO Matt Aitken 解释了他们是怎样在不冒数据泄漏风险的前提下，让用户用 SQL 访问同一个多租户 ClickHouse 集群的。

他们的方案是 TRQL：一门 SQL 风格的 DSL，编译成租户隔离的 ClickHouse 查询——危险操作在语法层面就不可能写出来，租户过滤条件在编译期注入。

➡️ [阅读博客文章](https://trigger.dev/blog/how-trql-works)

> 💡 **译注**：多租户共享集群最难的从来不是「怎么加 `WHERE tenant_id = ?`」，而是「怎么保证没人漏加」。靠代码评审和 SQL 解析器做白名单，等于把所有路径的正确性押在「每次都记得」上；而把租户过滤放进编译期注入，并且让 `DROP`、跨表 join 这类操作在文法里就没有对应产生式，就把这条约束抬到了「写不出来」的层级。这也是它叫 DSL 而不叫 SQL 代理的原因——表达能力的收窄是刻意付出的代价，换来的是审计时只需检查编译器本身。

## 宣布 ClickHouse 全文检索正式可用 {#announcing-general-availability-of-full-text-search}

![](https://clickhouse.com/uploads/mar2026_nl_image7_a3a43dd469.png)

Melvyn Peignon 宣布 ClickHouse 全文检索正式 GA，它使用原生倒排索引，能在大规模数据上做快速的基于 token 的过滤。

这个实现取代了字符串匹配场景下的 Bloom filter，给出确定性结果、没有假阳性，并让扫描的 granule 数量最多减少 96%。

想看实际效果，Lionel Palacin 构建了 [GitTrends](https://clickhouse.com/blog/gittrends)：一个开源 demo，实时检索并聚合近 100 亿条 GitHub 事件，还带一个对比工具，现场展示全文检索、Bloom filter 与全表扫描之间的性能差异。

➡️ [阅读博客文章](https://clickhouse.com/blog/full-text-search-ga-release)

## 我们如何把 ClickHouse 里的 payload 搜索变快 60 倍 {#how-we-made-payload-search-60x-faster}

![](https://clickhouse.com/uploads/mar2026_nl_image5_7eaefa6d9a.png)

Hookdeck 的 Maurice Kherlakian 讲述了在数百万条半结构化 JSON 记录上做 webhook payload 搜索时，查询会超时到 30 秒以上，让调试几乎无法进行。

解法是：把值哈希进带类型的 bucket 列，使查询只扫一个 bucket 而不是全部；再结合按时间窗口的迭代扫描，凑够结果就停下，把延迟降到 400 毫秒以内。

➡️ [阅读博客文章](https://hookdeck.com/blog/how-we-made-payload-search-60x-faster-in-clickhouse)

> 💡 **译注**：这两招都在「减少扫描量」而不是「加快扫描」。JSON payload 的搜索条件通常是「某个字段等于某个值」，但字段名和路径都不固定，没法直接给原始列建索引；把它哈希成固定数量的 bucket 列之后，等值查询就退化成一次 `WHERE bucket_col = hash(v)` 的精确匹配，跳过索引立刻生效——代价是多列存储与哈希碰撞（命中 bucket 后仍需回表精确比对，但那是极少量行）。第二招更巧：把「一次查全时段」改成「从最近的时间窗往前翻，凑够 N 条就停」，因为调试场景下的用户几乎总在找最近发生的事，越老的数据越少被翻到。

## The Agentic Data Stack {#the-agentic-data-stack}

![](https://clickhouse.com/uploads/mar2026_nl_image1_9d8086f2d3.png)

Dustin Healy 勾勒了一套开源 agentic 数据栈：AI agent 可以通过自然语言直接查询 ClickHouse，用实时的对话式访问替代 dashboard 与数据工单。

这套架构把 ClickHouse 的 MCP server 与开源 LLM 界面、以及用于可观测性的 Langfuse 组合起来，让数据和基础设施始终掌握在用户手里。

➡️ [阅读博客文章](https://clickhouse.com/blog/the-agentic-data-stack)

## 生产环境中的 ClickHouse TTL：数据保留与磁盘优化的安全策略 {#clickhouse-ttl-in-production}

![](https://clickhouse.com/uploads/mar2026_nl_image8_5f21853f75.png)

Aliakbar Hosseinzadeh 在自己的集群磁盘使用率达到 97% 之后，分享了一份实施 ClickHouse TTL 策略的生产操作手册，其中最核心的心智模型转变是：**TTL 在后台 merge 时执行，而不是在插入时执行**。

制胜组合是让分区策略与 TTL 的时间单位对齐，并设置 `ttl_only_drop_parts=1`——这样 ClickHouse 可以干净地整 part 丢弃，而不触发昂贵的 mutation 式重写。

➡️ [阅读博客文章](https://medium.com/@aliakbarhosseinzadeh/clickhouse-ttl-in-production-a-safe-strategy-for-data-retention-and-disk-optimization-9f1546fe673f)

> 💡 **译注**：为什么这条心智模型能救命：如果以为 TTL 是「插入时打标记、到期自动消失」，就会把分区粒度设得比 TTL 时间单位更细，结果是每个 part 里都混着过期与未过期的行，到期时 ClickHouse 只能逐行重写整个 part——一次 mutation 的代价可能比它释放的空间还大，磁盘反而先被打满。反过来，若分区粒度与 TTL 对齐（按天 TTL 就按天分区），过期数据整整齐齐落在整 part 里，`ttl_only_drop_parts=1` 允许直接 unlink 文件，成本接近零。这也解释了为什么「分区是数据管理功能而不是性能功能」——它的真正价值在这里兑现。

## 快讯 {#quick-reads}

* Mark Needham [综述了 2026 年 ClickHouse 在 geospatial 数据上能做的一切](https://clickhouse.com/blog/state-of-geospatial-march-2026)——从 `Geometry` 类型与空间操作，到在 1000 万行数据上比包围盒查询快 12 倍的 H3 网格分析。
* Fiona J. Sylvester 展示了如何[直接在 ClickHouse 里跑基于 STL 的异常检测](https://medium.com/@fiona.j.sylvester/wait-you-can-do-anomaly-detection-directly-inside-a-database-ba6ec8dceb8c)，捕捉像交易量静默下滑 4% 这种固定阈值会漏掉的细微偏离。
* Parade 认为[微软 Fabric 的共享容量模型会造成不可预测的性能](https://medium.com/@parade4940/stop-calling-it-saas-why-you-should-dump-microsoft-fabric-and-use-clickhouse-for-data-analytics-62e73b3cffbe)与失控的成本，把分析引擎换成 ClickHouse 可以保持 Power BI 不动，同时把账单从每月数万美元降到数百到数千美元量级。
* Tom Schreiber [解释了 `CLONE AS` 命令](https://clickhouse.com/blog/table-cloning)如何通过硬链接不可变数据 part 而不是复制字节，为任意大小的表创建即时副本，从而在生产规模的数据上安全地做实验，几乎零额外存储开销。
* Shuva Jyoti Kar [构建了一个 SecOps agent](https://medium.com/google-cloud/agentic-threat-hunting-conversational-telemetry-with-clickhouse-the-new-mcp-java-sdk-and-google-bb3d98aff1f3)，用 Google 的 MCP Toolbox 与 ClickHouse 让分析师用自然语言查询数百万行安全遥测数据，同时不暴露 schema、也不让 LLM 直接写原始 SQL。
* Mohamed Hussain S 解释了[理解两个 ClickHouse 内部机制](https://medium.com/@mohhddhassan/the-clickhouse-mental-model-most-engineers-miss-c1f39b18f46f)——聚合状态（aggregation states）与 `argMax`——如何解锁更简单、更强大的查询设计，而这些在传统 SQL 数据库里要靠子查询和 join 才能实现。

## 总结

- **本期的真正主题是「preview 转 GA」**：全文检索、text index、`QBit` 三件事同时落地，意味着 ClickHouse 在「字符串与向量检索」这块从「能凑合」进入「可以当作主路径」的阶段；而 96% 的 granule 扫描减少与「无假阳性」是配套的承诺，缺一个都不敢上生产。
- **26.2 的时间驱动刷写值得所有接低吞吐数据源的人留意**：它把「新鲜度」从一个需要靠调阈值猜的参数，变成可以直接写进 SLA 的时间上界。
- **Cloudflare 那组数字要带着上下文读**：1.61 千万亿条/天、单查询 2 秒扫 96 万亿条，靠的是列裁剪与跳过索引而不是暴力全扫；而「模拟北美故障、欧洲静默接管」说明容量余量被设计成可转移的，这比副本数更能说明弹性。
- **Hookdeck 的 60 倍是「换索引结构」而不是「调优」**：哈希进 bucket 列让等值查询重新适配跳过索引，时间窗口迭代扫描利用「用户总在找最近的事」这一分布特征。两者都建立在业务语义上，换一个场景未必成立。
- **Trigger.dev 的 TRQL 与 The Agentic Data Stack 是同一枚硬币的两面**：前者用收窄表达能力的 DSL 换安全，后者用 MCP 放开自然语言换易用。真要把两者放在同一个集群上，护栏（查询预算、只暴露 view、编译期注入租户过滤）就是唯一的缓冲。
- **TTL 那篇是最该收藏的一篇**：97% 磁盘水位是很多人都会遇到的天花板，而「按 TTL 单位分区 + `ttl_only_drop_parts=1`」这个组合几乎不需要额外成本，却能把清理从「逐行重写」变成「整 part 丢弃」。
