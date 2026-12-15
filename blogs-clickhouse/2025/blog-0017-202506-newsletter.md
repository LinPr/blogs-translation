# ClickHouse 2025 年 6 月简报

> 原文标题：June 2025 Newsletter
> 原文链接：https://clickhouse.com/blog/202506-newsletter
> 发布日期：2025-06-17
> 原文作者：Mark Needham

---

## 核心要点

- **发布 ClickStack**：由 ClickHouse 列式存储引擎 + HyperDX 的专用 UI + 原生 OpenTelemetry 集成组成，开箱即用地覆盖 logs、metrics、traces 与 session replay。
- **25.5 发布**：vector similarity index 从 experimental 进入 beta；新增 Hive metastore catalog 支持；Parquet reader 支持 Geo 类型；`clickhouse-local` 用 stdin 时可省略 `FROM` 和 `SELECT`。
- **CloudQuery 用 `ngrambf_v1` 自建全文检索**：不引入 Elasticsearch / MeiliSearch，靠多尺寸 ngram Bloom filter + 加权评分 + 分区，在 **1.5 亿行以上**做到 **亚 400ms** 查询。
- **mark cache 是常被忽略的加速点**：它把「数据块在文件中的偏移」这类元数据常驻内存，避免为了定位数据而扫描或解压整个文件。
- **Vimeo 之外的又一个增量思路**：Snapp! Market 用 Bronze-Silver-Gold 分层数据湖 + 直接查 Parquet，并用 `partial_merge` join 算法把多年数据集的 join 内存压稳。
- **ClickHouse MCP Server 已能撑起 agent 应用**：配合 CopilotKit 与 React/Next.js，把「点筛选器」换成自然语言提问加即时图表。

## 导读

2025 年 6 月号的主事件是 ClickStack 的发布——ClickHouse 不再只卖数据库，而是把存储、UI 和采集协议打包成一个可观测性技术栈，这直接对应它对 HyperDX 的收购。其余内容更像「一个数据库能延伸到多远」的样本集：用 Bloom filter 索引做全文检索、用 mark cache 解释查询延迟、用 MCP Server 把 SQL 变成 LLM 的工具、用 SQL 函数解析 FIX 报文。读完你可以判断哪些需求其实不需要再引入一套专用系统。

---

大家好，欢迎阅读 2025 年 6 月的 ClickHouse 简报！

这个月，我们发布了 ClickStack——我们新的开源可观测性解决方案。我们还了解 mark cache、CloudQuery 团队如何用 ClickHouse 构建全文搜索引擎、用 MCP Server 构建 agent 应用、分析 FIX 数据，以及更多内容！

## 本月精选社区成员：Joe Karlsson {#featured-community-member}

本月的精选社区成员是 Joe Karlsson，CloudQuery 的高级开发者布道师。

![1_june.png](https://clickhouse.com/uploads/1_june_fea80c139d.png)

Joe 是一位资深开发者布道师，有超过 5 年围绕前沿数据技术建设开发者社区的经验，先后在 MongoDB、SingleStore、Tinybird 任职，目前就职于 CloudQuery。他擅长创作技术内容、概念验证和教学资源，帮助开发者有效利用现代数据基础设施工具。

Joe 是[数据工程领域的高产作者](https://www.cloudquery.io/authors/joe-karlsson)，写作覆盖从 Kubernetes 资产追踪到查询云基础设施的过期依赖等主题。他也在[《我们如何用 UUID range bucketing 处理数十亿行 ClickHouse 插入》](https://www.cloudquery.io/blog/how-we-handle-billion-row-clickhouse-inserts-with-uuid-range-bucketing)和[《CloudQuery 使用 ClickHouse 六个月（好的、坏的与意想不到的）》](https://www.cloudquery.io/blog/six-months-with-clickhouse-at-cloudquery)中分享了自己的一手 ClickHouse 经验。

➡️ [在 LinkedIn 上关注 Joe](https://www.linkedin.com/in/joekarlsson/)

## 即将举行的活动 {#upcoming-events}

### 全球活动

* [v25.6 社区电话会议](https://clickhouse.com/company/events/v25-4-community-release-call) - 6 月 26 日

### 免费培训

* [ClickHouse Admin 工作坊（线上）](https://clickhouse.com/company/events/202506-amer-clickhouse-admin-workshop) - 6 月 25 日
* [线下 ClickHouse 查询优化培训 - 班加罗尔](https://clickhouse.com/company/events/202506-apj-bangalore-inperson-query-optimization) - 6 月 26 日
* [ClickHouse Deep Dive 培训（线上）](https://clickhouse.com/company/events/202507-emea-clickhouse-deeep-dive) - 7 月 2 日
* [BigQuery to ClickHouse 工作坊（线上）](https://clickhouse.com/company/events/202507-apj-clickhouse-bigquery-workshop) - 7 月 9 日
* [ClickHouse Deep Dive 培训 - 纽约](https://clickhouse.com/company/events/202507-in-person-clickhouse-deep-dive) - 7 月 15 日
* [ClickHouse 查询优化工作坊（线上）](https://clickhouse.com/company/events/202507-emea-query-optimization) - 7 月 16 日
* [ClickHouse Fundamentals（线上）](https://clickhouse.com/company/events/202507-amer-clickhouse-fundamentals) - 7 月 30 日

### AMER 地区活动

* [ClickHouse @ RheinHaus 丹佛](https://www.meetup.com/clickhouse-denver-user-group/events/308483614) - 6 月 26 日
* [ClickHouse + Docker AI Night 芝加哥](https://www.meetup.com/clickhouse-chicago-meetup-group/events/308463448https://www.meetup.com/clickhouse-chicago-meetup-group/events/308463448) - 7 月 1 日
* [亚特兰大 ClickHouse Meetup](https://clickhouse.com/company/events/202503-amer-atl-meetup) - 7 月 8 日
* [费城 ClickHouse Social](https://clickhouse.com/company/events/202507-amer-PH-meetup) - 7 月 11 日
* [纽约 ClickHouse Meetup](https://clickhouse.com/company/events/202503-amer-NY-meetup) - 7 月 15 日
* [AWS Summit 纽约](https://clickhouse.com/company/events/2025-07-Amer-AWSSummit-NewYork) - 7 月 16 日
* [AWS Summit 多伦多](https://clickhouse.com/company/events/2025-09-Amer-AWSSummit-Toronto) - 9 月 4 日
* [AWS Summit 洛杉矶](https://clickhouse.com/company/events/2025-09-Amer-AWSSummit-LosAngeles) - 9 月 17 日

### EMEA 地区活动

* [阿姆斯特丹 ClickHouse Meetup](https://clickhouse.com/company/events/202506-EMEA-Amsterdam-meetup) - 6 月 25 日
* [Tech BBQ 哥本哈根](https://techbbq.dk/) - 8 月 27-28 日
* [AWS Summit 苏黎世](https://aws.amazon.com/events/summits/zurich/) - 9 月 11 日
* [BigData London](https://www.bigdataldn.com/) - 9 月 24-25 日
* [PyData 阿姆斯特丹](https://amsterdam.pydata.org/) - 9 月 24-25 日

### APAC 地区活动

* [AWS Summit 日本](https://clickhouse.com/company/events/2025-06-APJ-AWSSummit-Tokyo) - 6 月 25-26 日
* [ClickHouse + Netskope + Confluent 班加罗尔 Meetup](https://clickhouse.com/company/events/202506-apj-bangalore-meetup) - 6 月 27 日
* [珀斯 ClickHouse Meetup](https://clickhouse.com/company/events/202507-apj-perth-meetup) - 7 月 2 日
* [DB Tech Showcase 2025 东京](https://clickhouse.com/company/events/202507-APJ-Tokyo-DB-Tech-Showcase) - 7 月 10-11 日
* [DataEngBytes 墨尔本](https://clickhouse.com/company/events/202507-APJ-Melbourne-DataEngBytes)
* [DataEngBytes 悉尼](https://clickhouse.com/company/events/202507-APJ-Sydney-DataEngBytes)

## 25.5 版本 {#release}

![2_june.png](https://clickhouse.com/uploads/2_june_e7ccb54577.png)

ClickHouse 25.5 来了，vector similarity index 已从 experimental 转为 beta。

我们还新增了 Hive metastore catalog 支持，让 clickhouse-local 更好用了一点（通过 stdin 输入时现在可以省略 `FROM` 和 `SELECT`），并让 Parquet reader 能处理 Geo 类型。

➡️ [阅读发布博客](https://clickhouse.com/blog/clickhouse-release-25-05)

> 💡 **译注**：vector similarity index 从 experimental 到 beta，实质变化是存储格式与查询语法趋于稳定——experimental 阶段的功能可能随时改格式甚至移除，生产环境不敢用；进入 beta 后 API 不再随意变动，但仍有性能与边界未定，适合先做非关键业务试点。它底层是 HNSW 类近似最近邻索引，和 ClickHouse 传统的主键稀疏索引不是一回事：后者靠排序裁剪 granule，前者靠图遍历逼近最近邻，精度由召回率参数而非「跳数」决定。

## ClickStack：构建在 ClickHouse 上的高性能开源可观测性技术栈 {#clickstack}

![3_june.png](https://clickhouse.com/uploads/3_june_0b1dc30c38.png)

在最近的 OpenHouse 大会上，Mike Shi 发布了 ClickStack——我们新的开源可观测性解决方案，它基于 ClickHouse 的高性能数据库技术，为 logs、metrics、traces 和 session replay 提供完整、开箱即用的体验。

这次产品发布代表我们在可观测性生态上加大投入。它把 ClickHouse 的列式存储引擎与我们最近收购的公司 HyperDX 提供的专用 UI 结合起来，形成一个易用、统一的可观测性平台。

这个技术栈通过原生 OpenTelemetry 集成补齐最后一环，提供标准化的数据采集，简化来自你所有应用和服务的遥测数据的埋点与摄取。

➡️ [阅读博客](https://clickhouse.com/blog/clickstack-a-high-performance-oss-observability-stack-on-clickhouse)

## CloudQuery 为什么（以及如何）用 ClickHouse 构建全文搜索引擎 {#cloudquery-fts}

![4_june.png](https://clickhouse.com/uploads/4_june_16f5ba31cb.png)

我们的精选社区成员 Joe Karlsson 和他的同事 James Riley 发表了一篇很有洞察力的博客，详细介绍了他们在实现全文检索上的创新做法。

他们没有引入 Elasticsearch 或 MeiliSearch 这类外部搜索基础设施，而是用 `ngrambf_v1` Bloom filter 索引直接在 ClickHouse 内部构建搜索索引。

他们还解释了如何调优性能：使用多尺寸的 ngram Bloom filter、加权评分，以及有讲究的分区设计，从而在超过 **1.5 亿行**上支持**低于 400ms** 的搜索。文章最后总结了经验教训、围绕写入性能的取舍，并预告了基于 LLM 的搜索和增量索引等即将推出的特性。

➡️ [阅读博客](https://www.cloudquery.io/blog/why-and-how-we-built-our-own-full-text-search-engine-with-clickhouse)

> 💡 **译注**：`ngrambf_v1` 是跳数索引（data skipping index）的一种，本质是为每个 granule 存一个 ngram 的 Bloom filter。查询时先用 Bloom filter 判定「这个 granule 里不可能包含该子串」，把整块跳过，只有可能命中的 granule 才会被解压并做真正的子串匹配。所以它加速的是「扫描量」而不是「匹配本身」——选择性越低（词越常见），能跳过的 granule 越少，收益越小。它不提供相关性排序，CloudQuery 提到的「加权评分」是自己额外算的；再用多尺寸 ngram（如 3、6、9）是为了兼顾短词召回与长词精度。

## Mark Cache：你（还）没在用的 ClickHouse 加速技巧 {#mark-cache}

![5_june.png](https://clickhouse.com/uploads/5_june_05a4ae52ad.png)

Anil Inamdar 在 The New Stack 的博客文章中重点介绍了 ClickHouse 的 mark cache。

这个常驻内存的机制存储元数据指针，让 ClickHouse 能快速定位数据，而不必扫描或解压整个文件，从而降低分析型工作负载的查询时间和磁盘 I/O。

Anil 解释了如何配置这个缓存的大小，然后用内置指标监控其性能。

➡️ [阅读博客](https://thenewstack.io/mark-cache-the-clickhouse-speed-hack-youre-not-using-yet/?taid=68474b88a2031300010b4f1a)

## 用 ClickHouse MCP Server 构建 agent 应用 {#agentic-app-clickhouse-mcp}

![10_june.png](https://clickhouse.com/uploads/10_june_3081f67e0c.png)

Lionel Palacin 探讨了由 LLM 驱动的 agent 应用如何改变数据交互方式。用户不必再点筛选器和下拉框，只需问一句「给我看看曼彻斯特过去 10 年的价格变化」，就能拿到即时图表和解释。

Lio 带我们走过用 ClickHouse MCP Server 和 CopilotKit（搭配 React/Next.js）的技术实现，向开发者展示如何构建自己的对话式分析体验。

➡️ [阅读博客](https://clickhouse.com/blog/building-an-agentic-application-with-clickhouse-mcp-server-and-copilotkit)

## 用 ClickHouse 分析 FIX 数据 {#analyzing-fix}

![7_june.png](https://clickhouse.com/uploads/7_june_5a6c35ed64.png)

Benjamin Wootton 展示了如何用 ClickHouse 分析资本市场交易中常见的高吞吐 Financial Information eXchange（FIX）协议数据。

Ben 演示了如何用 ClickHouse 内置的字符串和数组函数解析原始 FIX 报文，创建 Materialized View 来增量处理交易请求与确认。通过把这些数据与市场价格 join、并应用窗口函数，他计算出了交易拒绝对不同银行盈亏头寸的财务影响。

➡️ [阅读博客](https://benjaminwootton.com/insights/analysing-fix-data-with-clickhouse/)

## 用 ClickHouse 和 Airflow 构建可扩展的用户分群管道——第 1 部分：模型训练 {#segmentation-pipeline}

![8_june.png](https://clickhouse.com/uploads/8_june_81f6938436.png)

A/B Tasty 正在用 ClickHouse 和 Apache Airflow 构建一条可扩展、自动化的用户分群管道。在这个两篇系列的第一篇里，Jhon Steven Neira 覆盖了模型训练阶段——它定期从用户行为数据中学习聚类（质心）。

ClickHouse 负责聚合用户行为特征并在 SQL 中执行 K-Means 聚类。Airflow 确保训练按计划运行，并保证每天的推理能用上最新的可用模型、可靠地跑完。

Steven 详细讲解了如何在 ClickHouse 中实现 K-Means 聚类，演示了如何用聚合状态（aggregation states）和 Materialized View 构建高效的分群系统。

➡️ [阅读博客](https://medium.com/the-ab-tasty-tech-blog/building-a-scalable-user-segmentation-pipeline-with-clickhouse-and-airflow-part-1-model-training-75ab9fb59745)

## ClickHouse 实战：Q-Commerce 中数据驱动营销活动的一次奥德赛 {#data-driven-marketing}

![9_june.png](https://clickhouse.com/uploads/9_june_4ff47eee43.png)

Parham Abbasi 分享了 Snapp! Market 如何用 ClickHouse 大规模驱动个性化营销活动。数百万用户按 [MBTI 风格](https://en.wikipedia.org/wiki/Myers%E2%80%93Briggs_Type_Indicator#:~:text=In%20MBTI%20theory%2C%20the%20four,value%20of%20naturally%20occurring%20differences.)的特质画像被刻画出来，这些特质来自真实购买行为，比如冲动程度、健康关注度和价格敏感度。

团队使用了多层数据湖（[Bronze-Silver-Gold](https://clickhouse.com/blog/building-a-medallion-architecture-with-clickhouse)）以及 ClickHouse 直接查询 Parquet 的能力来生成生产可用的画像。他们还用 `partial_merge` join 算法让多年数据集上的内存占用保持稳定，从而能够规模化地交付由 LLM 生成的用户画像。

➡️ [阅读博客](https://medium.com/@prmbas/clickhouse-in-the-wild-an-odyssey-through-our-data-driven-marketing-campaign-in-q-commerce-93c2a2404a39)

## 快速阅读 {#quick-reads}

* Alexei 向我们演示了[如何用 Golang 编写一个用户定义函数来校验邮箱有效性](https://medium.com/@acosetov/building-udfs-in-clickhouse-with-go-a-step-by-step-guide-813076b167f4)。
* Alasdair Brown 和 Mark Needham 写了一篇博客，介绍[为 ClickHouse MCP Server 搭配不同 AI agent 库创建「Hello World」示例](https://clickhouse.com/blog/integrating-clickhouse-mcp)。
* 我们写了一篇[汇总 OpenHouse 上所有发布的博客](https://clickhouse.com/blog/highlights-from-open-house-our-first-user-conference)，包括 ClickPipes 中的 Postgres CDC 连接器正式 GA、Lightweight Updates、join 性能改进等！
* Soumil Shah 演示了[如何用 ClickHouse 查询存储在 S3 上的 Iceberg 表](https://medium.com/@shahsoumil519/learn-how-to-query-s3-tables-with-clickhouse-e81a35f62c27)。
* Kevin Meneses González 讲解了[把原始 Kafka 数据加载进 ClickHouse 的各种技术各自的优缺点](https://medium.com/data-science-collective/how-to-ingest-raw-kafka-data-into-clickhouse-without-wrecking-your-pipeline-731e58a76e7d%20)，前提是不搞坏你的管道。
* Lloyd Armstrong [开发了一个 ClickHouse 的 Terraform IAM 模块](https://medium.com/@lloydarmstrong/terraforming-clickhouse-for-real-world-data-warehousing-f51bf2d8bdcc)，把角色创建和权限授予抽象并简化了。

---

## 总结

- **ClickStack 的意义在于组合而非新组件**：存储用 ClickHouse、UI 用 HyperDX、采集走 OpenTelemetry，卖点是「四类信号一个栈、开箱即用」。
- **索引能把专用系统挡在门外，但有边界**：`ngrambf_v1` 只做跳过、不做排序，写放大与低选择性是其代价，1.5 亿行/400ms 是特定调优条件下的结果而非通用保证。
- **mark cache 摊的是「定位数据」的成本**：它缓存 mark 文件里的偏移信息，命中时省掉读取与解压 mark 的开销，是延迟敏感场景（点查、短范围扫描）的免费加速。
- **MCP Server 把 SQL 暴露成工具**：agent 应用不必自建查询层，但要接受 LLM 生成 SQL 带来的权限与成本风险，需要只读账号、行数上限这类护栏。
- **`partial_merge` join 换的是内存换速度**：它把 join 的构建侧溢写拆分，适合构建侧很大、又不想爆内存的场景，代价是排序与 I/O 增加。
- **`clickhouse-local` 的表持久化**让它从「一次性脚本工具」更像一个本地分析数据库，适合在笔记本上处理 Parquet/CSV 而不动服务器。
