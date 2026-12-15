# ClickHouse 2025 年 11 月简报

> 原文标题：November 2025 newsletter
> 原文链接：https://clickhouse.com/blog/202511-newsletter
> 发布日期：2026-07-30
> 原文作者：Mark Needham

---

## 核心要点

- ClickHouse 收购开源 AI 聊天平台 **LibreChat**，组合成「Agentic Data Stack」；自家 AI 数据仓库已为 200+ 用户承接 **70%** 的查询。
- **25.10** 集中优化 JOIN：延迟列复制、bloom filter 优化、复杂条件下推，部分场景快 **24 倍**；SQL 侧新增 `<=>`（IS NOT DISTINCT FROM）、负 limit/offset、`LIMIT BY ALL`。
- AB Tasty 用一张自定义视图 join 多张 system 表，把异步插入从请求、flush 查询到 part 合并的全生命周期串起来，并靠改用 **RowBinary** 格式显著降本。
- 新增 **QBit** 列类型，把浮点数按 bit plane 存储，查询时可选择读取多少位，从而在不改数据的前提下调节向量检索的召回率与性能。
- Viralo 在 PostgreSQL 上 dashboard 加载超过 **30 分钟**、CPU 打满 **80%** 以上，迁到 ClickHouse Cloud 后查询降到 **30 秒**以内。
- 用增量物化视图写入一张由 **URL 引擎**支撑的表，把 ClickHouse 自身查询 span 推到 OpenTelemetry collector，打通端到端链路追踪。

## 导读

这是 ClickHouse 每月一期的社区简报，2025 年 11 月号最重头的消息是收购 LibreChat——它把「多 LLM 聊天界面」和「ClickHouse 的查询速度」拼在一起，指向一个能用自然语言查数据的 Agentic Data Stack。技术侧的主角是 25.10 版本，这轮围绕 JOIN 的一揽子优化在部分场景拿到 24 倍加速，SQL 语法也补了几处实用缺口。其余篇幅是几篇相当具体的工程记录：怎么监控异步插入的完整生命周期、怎么在查询时调向量检索精度、怎么把 ClickHouse 的查询 span 送进 OTel collector。读完你能判断哪些做法可以立刻搬到自己集群上。

---

大家好，欢迎阅读 2025 年 11 月的 ClickHouse 简报！

这个月的大新闻是收购 LibreChat，另有一位数据分析师用 AI 搭起数据仓库的经历、把日志压缩到 170 倍的技术，以及把 trace 自动导出到 OpenTelemetry 的做法。

## 本月精选社区成员：Kiyose Ryu {#featured-community-member}

本月的精选社区成员是 Smartnews, Inc. 的工程经理 Kiyose Ryu。

![nov2025_image1.png](https://cms.clickhouse-dev.com:1337/uploads/nov2025_image1_44b9d11f45.png)

Kiyose Ryu 在 Smartnews 工作了五年，期间参与用 ClickHouse 构建实时聚合系统。

Smartnews 从 2020 年开始引入 ClickHouse，到 2021 年已把所有广告主报告转为实时。广告主需要最新数据才能有效管理投放，这也是 Smartnews 优先保证报告实时且准确的原因。Kiyose Ryu 在 [ClickHouse 东京 meetup](https://clickhouse.com/ja/videos/tokyo-meetup-smartnews-15apr25) 上分享了他们的实现细节。

➡️ [进一步了解 Smartnews](https://about.smartnews.com/ja/)

## 即将举行的活动 {#upcoming-events}

### 全球线上活动

* [F45 如何把 10 亿+ 数据点转化为 70% 更高的会员满意度](https://clickhouse.com/company/events/webinar-f45-fiveonefour-clickhouse) - 11 月 20 日
* [v25.11 社区电话会议](https://clickhouse.com/company/events/v25-11-community-release-call) - 11 月 25 日

### 线上培训

**实时分析**

* [用 ClickHouse 做实时分析：Level 1](https://clickhouse.com/company/events/202511-AMER-Real-time-Analytics-with-ClickHouse-Level1) - 11 月 19 日
* [用 ClickHouse 做实时分析：Level 1](https://clickhouse.com/company/events/202511-APJ-Real-time-Analytics-with-ClickHouse-Level1)（APJ 友好时段）- 11 月 25 日
* [用 ClickHouse 做实时分析：Level 2](https://clickhouse.com/company/events/202511-APJ-Real-time-Analytics-with-ClickHouse-Level2)（APJ 友好时段）- 11 月 26 日
* [用 ClickHouse 做实时分析：Level 3](https://clickhouse.com/company/events/202511-APJ-Real-time-Analytics-with-ClickHouse-Level3)（APJ 友好时段）- 11 月 27 日
* [用 ClickHouse 做实时分析：Level 1](https://clickhouse.com/company/events/202512-AMER-Real-time-Analytics-with-ClickHouse-Level1) - 12 月 2 日
* [用 ClickHouse 做实时分析：Level 2](https://clickhouse.com/company/events/202512-AMER-Real-time-Analytics-with-ClickHouse-Level2) - 12 月 3 日
* [用 ClickHouse 做实时分析：Level 3](https://clickhouse.com/company/events/202512-AMER-Real-time-Analytics-with-ClickHouse-Level3) - 12 月 4 日
* [用 ClickHouse 做实时分析：Level 1](https://clickhouse.com/company/events/202512-AMER-Real-time-Analytics-with-ClickHouse-Level1) - 12 月 9 日
* [用 ClickHouse 做实时分析：Level 2](https://clickhouse.com/company/events/202512-AMER-Real-time-Analytics-with-ClickHouse-Level2) - 12 月 10 日
* [用 ClickHouse 做实时分析：Level 3](https://clickhouse.com/company/events/202512-AMER-Real-time-Analytics-with-ClickHouse-Level3) - 12 月 11 日

**可观测性**

* [用 ClickStack 做大规模可观测性](https://clickhouse.com/company/events/202511-EMEA-Observability-at-Scale-with-ClickStack) - 11 月 26 日
* [用 ClickStack 做大规模可观测性](https://clickhouse.com/company/events/202512-AMER-Observability-at-Scale-with-ClickStack) - 12 月 3 日
* [用 ClickStack 做可观测性：Level 2](https://clickhouse.com/company/events/202512-AMER-Observability-with-ClickStack) - 12 月 17 日

### AMER 地区活动

* [House Party, The SQL](https://clickhouse.com/houseparty/the-sql)，拉斯维加斯 - 12 月 3 日

### EMEA 地区活动

* [ForwardData 巴黎（Data&AI）](https://www.forward-data-conference.com/en) - 11 月 24 日
* [巴黎 Monitoring Day](https://www.be4data.com/) - 11 月 25 日
* [ClickHouse Meetup 华沙](https://www.meetup.com/clickhouse-poland-user-group/events/311309076/?eventOrigin=network_page) - 11 月 26 日
* [特拉维夫 ClickHouse Meetup](https://clickhouse.com/company/events/202512-EMEA-TelAviv-meetup) - 12 月 29 日

### APAC 地区活动

* [孟买线下培训 - 用 ClickHouse 做实时分析：Level 1](https://clickhouse.com/company/events/202511-in-person-Mumbai-Real-time-Analytics-with-ClickHouse-Level1) - 11 月 21 日
* [ClickHouse + AWS 曼谷 Meetup](https://www.meetup.com/clickhouse-thailand-meetup-group/events/311852739/) - 11 月 25 日
* [Open Source Summit Japan](https://clickhouse.com/company/events/2025-12-APJ-Tokyo-OpenSourceSummitJapan) - 12 月 8 日
* [雅加达线下培训 - 用 ClickHouse 做实时分析：Level 1](https://clickhouse.com/company/events/202512-in-person-Jakarta-Real-time-Analytics-with-ClickHouse-Level1) - 12 月 9 日
* [ClickHouse 雅加达 Meetup](https://www.meetup.com/clickhouse-indonesia-user-group/events/311988089/) - 12 月 9 日
* [ClickHouse 东京 Meetup 暨年终聚会](https://www.meetup.com/clickhouse-tokyo-user-group/events/311974739/) - 12 月 15 日
* [AI Engineering Summit 东京](https://clickhouse.com/company/events/2025-12-APJ-Tokyo-AIEngineeringSummitJapan) - 12 月 16 日

## 25.10 版本 {#release}

![nov2025_image2.png](https://cms.clickhouse-dev.com:1337/uploads/nov2025_image2_d724343f36.png)

ClickHouse 25.10 是一组 JOIN 性能优化的集合，包括延迟列复制（lazy column replication）、bloom filter 优化，以及把复杂条件下推做得更聪明，部分场景的查询快了 **24 倍**。

SQL 语法上也有若干新增，包括 `<=>`（`IS NOT DISTINCT FROM`）运算符、负的 limit 与 offset（很适合「取最近 n 条但按升序返回」这种需求），以及 `LIMIT BY ALL`。

最后是我个人最喜欢的：从 ClickHouse 25.10 起，我们可以用 ClickHouse 的 Arrow Flight 客户端去查询 ClickHouse Arrow Flight 服务端。

## ClickHouse 欢迎 LibreChat 加入：开源 Agentic Data Stack 问世 {#librechat}

![nov2025_image3.png](https://cms.clickhouse-dev.com:1337/uploads/nov2025_image3_cdd181698e.png)

我们收购了领先的开源 AI 聊天平台 LibreChat，以此来打造「Agentic Data Stack」——把 LibreChat 的多 LLM 界面与 ClickHouse 的分析速度结合，让用户用自然语言就能查询数据。

Shopify、Daimler Truck、cBioPortal 等公司已经在使用这套栈来推动数据访问的民主化，而我们[自己的 AI 数据仓库](https://clickhouse.com/blog/ai-first-data-warehouse)目前为 200+ 用户承接了 **70%** 的查询。

LibreChat 仍然以 MIT 许可证保持 100% 开源，我们计划在保留平台灵活性的同时，实现更深层的原生集成。

➡️ [阅读公告](https://clickhouse.com/blog/librechat-open-source-agentic-data-stack)

## ClickHouse 中的流式异步插入监控 {#streaming-asynchronous-inserts-monitoring-in-clickhouse}

![nov2025_image4.png](https://cms.clickhouse-dev.com:1337/uploads/nov2025_image4_bcbf17b7d3.png)

AB Tasty 的 William Attache 讲述了团队如何构建一套完整的监控系统，端到端追踪 ClickHouse 异步插入——从最初的请求，经过 flush 查询，一直到最终的 part 合并。他们创建了一张自定义视图，把多张 system 表的数据 join 起来，从而可视化流式插入的完整生命周期。

在此过程中，他们还通过把数据格式从 JSON 换成 RowBinary，以及依据 ClickHouse 实际创建与合并 part 的方式来优化批大小，省下了可观的成本。

> 💡 **译注**：异步插入的可观测性之所以要跨多张 system 表拼，是因为一条数据在 `async_insert` 路径上会依次出现在不同位置：`system.asynchronous_inserts`（内存缓冲区里排队待 flush 的批次）、`system.query_log`（flush 时真正执行的那条 `INSERT`）、`system.part_log`（落到磁盘上的 NewPart / MergeParts 事件）。单看任何一张表都只能看到片段、看不出「延迟到底卡在哪一段」，所以 AB Tasty 的做法是把它们 join 成一条时间线。至于 RowBinary 比 JSON 便宜，原因在于它省掉了服务端的逐字段解析——JSON 每列都要先解析文本再转成内部表示，行数一多这部分 CPU 就不可忽略。

➡️ [阅读博文](https://medium.com/the-ab-tasty-tech-blog/streaming-asynchronous-inserts-monitoring-in-clickhouse-c1378bd8b159)

## 我们做了一个能在查询时选择精度的向量检索引擎 {#we-built-a-vector-search-engine-that-lets-you-choose-precision-at-query-time}

![nov2025_image5.png](https://cms.clickhouse-dev.com:1337/uploads/nov2025_image5_178fcf89ba.png)

Raufs Dunamalijevs 为 ClickHouse 增加了 QBit，这是一种把浮点数按 bit plane 存储的列类型。它允许你在向量检索时选择读取多少位，从而在不改动数据的前提下调节召回率与性能。

➡️ [阅读博文](https://clickhouse.com/blog/qbit-vector-search)

## 从 0 到 1：用 ClickHouse 搭起数据仓库，支撑自助分析与大规模可观测性 {#from-0-1-building-our-data-warehouse-with-clickhouse-to-enable-self-serve-analytics-and-observability-at-scale}

![nov2025_image6.png](https://cms.clickhouse-dev.com:1337/uploads/nov2025_image6_ea0a2450fb.png)

Viralo 的用户量达到 **1000 万**后，原来的 PostgreSQL 分析方案崩了：dashboard 要加载 **30 分钟**以上，CPU 打满超过 **80%**，查询开始失败。他们迁到 ClickHouse Cloud 并落地了[medallion 架构](https://clickhouse.com/blog/building-a-medallion-architecture-with-clickhouse)，所有数据转换都用 SQL 完成而不是依赖外部 ETL 工具，把查询时间压到了 **30 秒**以内。

值得注意的是，Shubham Bhardwaj 的团队用低代码方式构建了整个仓库，借助 Claude Sonnet 做代码辅助，从而省掉了编排工具的成本，也证明了创新的架构加上 AI 工具可以有效地替代复杂的数据栈。

➡️ [阅读博文](https://medium.com/@shubhamb957/from-0-1-building-our-data-warehouse-with-clickhouse-to-enable-self-serve-analytics-and-f5fbe2cd7e3a)

## 追踪不可见之物：在实时流式管道中构建端到端可观测性 {#tracing-the-invisible-building-end-to-end-observability-in-a-real-time-streaming-pipeline}

![nov2025_image7.png](https://cms.clickhouse-dev.com:1337/uploads/nov2025_image7_919adb86b2.png)

在为实时指标管道构建端到端可观测性时，Pranav Mehta 的团队遇到一个独特的挑战：ClickHouse 内部会存储查询 span，但它无法像应用服务那样用 SDK 把 trace 推给 OpenTelemetry collector。

他们想出一个巧妙的办法：用一个增量物化视图写入一张由 URL 引擎支撑的表，而这张表指向 OTel collector 的 API。

现在他们可以追踪一次请求的完整路径——从应用出发，穿过 NATS JetStream，进入 ClickHouse 的查询执行——并在一个视图里看到全貌。

{{< figure src="/images/posts/clickhouse/blog-0022-202511-newsletter/01-flow.svg" caption="把 ClickHouse 自己的查询 span 送进 OTel 的思路：增量物化视图在写入时逐行触发，把 span 行发往 URL 引擎指向的 collector 接口，于是链路在应用、消息队列与数据库之间连成一条。" >}}

> 💡 **译注**：这个绕法的关键在于「谁主动发」的责任划分。常规链路里 SDK 在进程内组装 span 再主动 OTLP 上报，但 ClickHouse 作为数据库，查询执行发生在服务端内部，你没法往里塞一个 SDK。增量物化视图恰好提供了一个「数据一落表就执行一段动作」的钩子，而 `URL` 表引擎本身就能对外发 HTTP 请求——两者组合起来，等于在数据库侧实现了一个被动的 span 导出器。代价是每一批插入都会触发一次 HTTP 调用，所以适合低频的查询元数据，不适合高基数的业务数据。

➡️ [阅读博文](https://medium.com/@pranavmehta94/tracing-the-invisible-building-end-to-end-observability-in-a-real-time-streaming-pipeline-eccc91524e24)

## ClickHouse 与 Japan Cloud 合作成立 ClickHouse K.K.，加速日本市场增长 {#clickhouse-partners-with-japan-cloud-to-establish-clickhouse-k-k-and-accelerate-growth-in-japan}

![nov2025_image8.png](https://cms.clickhouse-dev.com:1337/uploads/nov2025_image8_c644ce69a0.png)

本月早些时候，ClickHouse 宣布通过与 Japan Cloud 的战略合作，成立日本子公司 ClickHouse K.K.。

➡️ [阅读博文](https://clickhouse.com/blog/japan-cloud)

## 快速阅读 {#quick-reads}

* Alexey Milovidov 用三角函数与色彩映射，[从 ClickHouse 中的飞机遥测数据推导并可视化实时天气](https://clickhouse.com/blog/planes-weather)（风向、风速与气压）。
* Nisarg Pipaliy 写了一篇[面向初学者的 ClickHouse 表引擎拆解](https://medium.com/@nisargpipaliya2402/clickhouse-explained-simply-why-its-different-and-when-to-use-it-9b298406485d)，说明 MergeTree、ReplacingMergeTree、SummingMergeTree 等不同引擎如何赋予表截然不同的「性格」，分别擅长去重、聚合与复制。这也让 ClickHouse 与传统行式数据库（如 PostgreSQL）的根本差异变得清晰。
* Julian Virguez [把 ClickHouse 直接接进了 Salesforce](https://medium.com/@julianvirguez/real-time-product-sentiment-wiring-clickhouse-data-into-sf-ui-557812267d29)：用 Lightning Web Component 在不到一秒内查询 1.5 亿行 Amazon 评论数据。
* Lionel Palacin 演示了[如何把 Nginx 日志压缩到 170 倍以上](https://clickhouse.com/blog/log-compression-170x)：把原始文本转成结构化列，配以优化的数据类型和讲究的排序键。随后他又写了一篇，展示[如何自动把相似的日志消息分组、并抽取可变字段成列](https://clickhouse.com/blog/improve-compression-log-clustering)，在保持日志完全可查询、可重建的前提下拿到接近 **50 倍**的压缩。
* Andrii K 完整走了一遍[搭建 CDC 管道的过程](https://medium.com/@andriikrymus/streaming-postgresql-data-changes-to-clickhouse-with-debezium-kafka-18dbebb8f29a)：用 Debezium 捕获 PostgreSQL 变更，经 Avro 序列化流经 Kafka，最终汇入 ClickHouse。

## 视频角 {#video-corner}

* Mark Needham 演示了 [ClickHouse MCP 服务器新增的 chDB 模式](https://clickhouse.com/videos/mcp-server-chdb)：它能在进程内执行 ClickHouse 查询，不需要起服务端。
* 在 Web Summit 2025 上，[Alexey Milovidov 演示了把海量公开数据集导入 ClickHouse 再跑实时分析](https://clickhouse.com/videos/web-summit-2025-alexey-milovidov)：比如比较不同领域的写作风格、追踪 Reddit 上的热点，以及做出一张标出地球上每个位置「最佳照片」的交互地图。
* 在 [OpenHouse 班加罗尔 2025](https://clickhouse.com/openhouse/bangalore) 上，HighLevel 的 Kiran Raparti 和 Pragnesh Bhavsar 讲解了[他们如何把四个关键用例从 MySQL、Elasticsearch 和 MongoDB 迁到 ClickHouse](https://clickhouse.com/videos/open-house-bangalore-highlevel)。

## 总结

- **LibreChat 收购的意义不在聊天，而在入口**：把自然语言界面架在 ClickHouse 之上，等于给分析型数据库换了一种交互方式；文中「自家仓库承接 70% 查询、200+ 用户」这个数字，才是这套栈可用的证据。
- **25.10 是 JOIN 专项版本**：延迟列复制、bloom filter、复杂条件下推三件事叠加才有 24 倍，单独拆开收益会小得多；`<=>`、负 limit/offset、`LIMIT BY ALL` 属于日常写 SQL 时立刻能用上的补齐。
- **异步插入的监控必须跨表拼接**：`system.asynchronous_inserts` 看排队、`system.query_log` 看 flush、`system.part_log` 看落盘与合并，只有 join 成时间线才知道延迟卡在哪一段。
- **QBit 把「精度」变成查询期参数**：数据按 bit plane 存一次，检索时决定读多少位，意味着不必为不同召回率要求复制多份数据，代价是读放大与精度之间的显式权衡。
- **数据库自身也可以当被观测对象**：用增量物化视图 + `URL` 表引擎把查询 span 推到 OTel collector，是「没有 SDK 时怎么接入」的一个可复用范式，但要接受每批插入一次 HTTP 调用的开销。
- **迁移的触发点往往是具体的失败**：Viralo 是 dashboard 30 分钟加载、CPU 打满 80%，AB Tasty 是成本，触发点不同，选型结论才是可信的。

一句话概括：11 月是「把 ClickHouse 接到别的东西上」的一个月——接 LLM 界面、接 OpenTelemetry、接 Arrow Flight、接 Salesforce，方向都是让数据更靠近使用它的人。
