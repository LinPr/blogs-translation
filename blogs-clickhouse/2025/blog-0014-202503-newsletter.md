# 2025 年 3 月简报

> 原文标题：March 2025 Newsletter
> 原文链接：https://clickhouse.com/blog/202503-newsletter
> 发布日期：2025-03-17
> 原文作者：Mark Needham

---

## 核心要点

- **ClickPipes 的 Postgres CDC 连接器进入 Public Beta**：并行快照让初始全量加载快 **10 倍**，数据新鲜度接近实时，Beta 期内对所有用户免费。
- **ClickHouse BYOC（Bring Your Own Cloud）在 AWS 上正式可用**：数据全部留在客户自己的 AWS VPC 内，仍是托管服务。
- **25.2** 版本继续加速 join：并行 hash join 进一步优化，目标是把 CPU 核心利用率打到 **100%**；同时引入 Parquet Bloom filter、新备份数据库引擎、Delta Rust Kernel 集成。
- Cresta 从 PostgreSQL 迁移到 ClickHouse 后**存储成本降低 50%**，日处理数千万条记录，用三套独立集群分别承担实时聚合、原始事件存储与可观测性。
- **JSONBench** 之后，Apache Iceberg 支持路线图公布：扩展 catalog 集成、支持 Iceberg/Delta 写入、在 ClickPipes 里做 Iceberg CDC 连接器。
- **Open House 用户大会**定于 **5 月 28–29 日**旧金山举办，是全年规模最大的 ClickHouse 活动。

## 导读

三月的月报主线是「入口与出口」：入口方面，ClickPipes 的 Postgres CDC 连接器进入公测，把 PostgreSQL 增量同步做成几次点击就能完成的事，并用并行快照把初次全量加载提速 10 倍；出口方面，BYOC on AWS 正式可用，意味着企业可以在自己的 VPC 里跑托管版 ClickHouse，把数据主权与运维托管这两件长期互斥的事同时拿到。中间夹着的 25.2 版本继续在 join 上做优化，以及一篇 Cresta 的客户案例给出了很具体的一组数字——存储成本降 50%、三套集群分工。如果你正在评估「怎么把 Postgres 的事务数据搬进 ClickHouse」，或者纠结「能不能既用托管又不把数据交出去」，这一期几乎是为你准备的。

---

## 精选社区成员：Matteo Pelati

本月的精选社区成员是 Matteo Pelati，[LangDB](https://langdb.ai/) 的联合创始人。

![0_march2025.png](https://clickhouse.com/uploads/0_march2025_dea5945f2b.png)

在创办 LangDB 之前，Matteo 在高盛担任全球产品数据工程负责人、在星展银行（DBS Bank）担任数据平台技术执行总监等高级领导职务，其间带领一支 130 多人的工程师团队构建全行级数据平台。

LangDB 是一个功能完备的托管 AI gateway，可即时访问 250+ 个 LLM，并提供企业级特性。它把 ClickHouse 作为基础数据存储，所有 AI gateway 数据、链路追踪与分析结果都存在这里。它还利用 ClickHouse 的自定义 UDF 能力，让用户能直接在 SQL 查询里调用 AI 模型，把结构化数据分析与 AI 能力无缝结合。

Matteo 最近[在 ClickHouse 新加坡 meetup 上介绍了 LangDB](https://clickhouse.com/videos/singapore-meetup-langdb-building-intelligent-applications-with-clickhouse)，演示了组织如何借助这个集成构建复杂的 AI 应用，同时对数据基础设施与分析管道保持完全掌控。

➡️ [在 LinkedIn 上关注 Matteo](https://www.linkedin.com/in/matteopelati/)

## 即将举行的活动

距离我们全年最大的活动只剩两个多月——[Open House，ClickHouse 用户大会](https://clickhouse.com/openhouse?utm_source=marketo&utm_medium=email&utm_campaign=newsletter)，5 月 28–29 日在旧金山举行。

来参加一整天的技术深潜、来自顶级 ClickHouse 用户的案例分享、创始人更新，以及与其他 ClickHouse 用户的交流。无论你是刚接触 ClickHouse 还是老用户，都能找到适合自己的内容。

➡️ [报名 Open House](https://clickhouse.com/openhouse?utm_source=marketo&utm_medium=email&utm_campaign=newsletter)

### 全球活动

- [v25.3 社区电话会议](https://clickhouse.com/company/events/v25-3-community-release-call) —— 3 月 20 日

### 免费培训

- [ClickHouse 开发者线下课 — 悉尼](https://clickhouse.com/company/events/202503-apj-sydney-inperson-clickhouse-developer) —— 3 月 24–25 日
- [ClickHouse 开发者线下培训（葡萄牙语）— 巴西圣保罗](https://clickhouse.com/company/events/202503-latam-sao-paulo-inperson-clickhouse-developer) —— 3 月 25–26 日
- [ClickHouse 开发者线下课 — 墨尔本](https://clickhouse.com/company/events/202503-apj-melbourne-inperson-clickhouse-developer) —— 3 月 27–28 日
- [ClickHouse 开发者快速通道线下课 — 班加罗尔](https://clickhouse.com/company/events/202504-apj-bangalore-inperson-developer-fast-track) —— 4 月 1 日
- [从 BigQuery 迁移到 ClickHouse 工作坊（线上）](https://clickhouse.com/company/events/202504-emea-clickhouse-bigquery-workshop) —— 4 月 1 日
- [ClickHouse 开发者线下培训 — 奥地利维也纳](https://clickhouse.com/company/events/202504-emea-vienna-inperson-clickhouse-developer) —— 4 月 7–8 日
- [用 ClickHouse 做可观测性（线上）](https://clickhouse.com/company/events/202504-apj-clickhouse-observability) —— 4 月 15 日
- [ClickHouse 基础（线上）](https://clickhouse.com/company/events/202504-emea-clickhouse-fundamentals) —— 4 月 22 日

### AMER 活动

- [ClickHouse Meetup @ Klaviyo](https://www.meetup.com/clickhouse-boston-user-group/events/305882607/?slug=clickhouse-boston-user-group&eventId=300907870&isFirstPublish=true)，波士顿 —— 3 月 25 日
- [ClickHouse 圣保罗 Meetup](https://www.meetup.com/clickhouse-brasil-user-group/events/306385974/) —— 3 月 25 日
- [ClickHouse Meetup @ Braze](https://www.meetup.com/clickhouse-new-york-user-group/events/305916369/?eventOrigin=group_upcoming_events)，纽约 —— 3 月 26 日
- [ClickHouse 华盛顿特区 Meetup 首场](https://www.meetup.com/clickhouse-dc-user-group/events/306439995/) —— 3 月 27 日
- [Google Next](https://clickhouse.com/company/events/2025-04-google-next)，拉斯维加斯 —— 4 月 9 日
- [Open House 用户大会](https://clickhouse.com/openhouse?utm_source=marketo&utm_medium=email&utm_campaign=newsletter)，旧金山 —— 5 月 28–29 日

### EMEA 活动

- [ClickHouse 苏黎世 Meetup](https://www.meetup.com/clickhouse-switzerland-meetup-group/events/306435122/) —— 3 月 24 日
- [ClickHouse 布达佩斯 Meetup](https://www.meetup.com/clickhouse-hungary-user-group/events/306435234/) —— 3 月 25 日
- [KubeCon 2025](https://clickhouse.com/company/events/04-2025-kubecon-london)，伦敦 —— 4 月 1–4 日
- [ClickHouse 奥斯陆 Meetup](https://clickhouse.com/company/events/202504-emea-oslo-meetup) —— 4 月 8 日
- [AWS Summit 2025](https://clickhouse.com/company/events/04-2025-aws-paris)，巴黎 —— 4 月 9 日
- [AWS Summit 2025](https://clickhouse.com/company/events/2025-04-aws-summit-amsterdam)，阿姆斯特丹 —— 4 月 16 日
- [AWS Summit 2025](https://clickhouse.com/company/events/04-2025-aws-london)，伦敦 —— 4 月 30 日

### APAC 活动

- [ClickHouse 德里 Meetup](https://www.meetup.com/clickhouse-delhi-user-group/events/306253492/)，印度 —— 3 月 22 日
- [ClickHouse 悉尼 Meetup](https://www.meetup.com/clickhouse-australia-user-group/events/306549810/) —— 4 月 1 日
- [Latency Conference](https://latencyconf.io/)，澳大利亚 —— 4 月 3–4 日
- [TEAMZ Web3/AI Summit](https://web3.teamz.co.jp/en)，日本 —— 4 月 16–17 日

## 25.2 版本

![1_march2025.png](https://clickhouse.com/uploads/1_march2025_efc9bd623e.png)

ClickHouse 25.2 在 join 上带来更多性能提升。并行 hash join 系统经过进一步优化，确保 CPU 核心利用率达到 100%。Tom Schreiber 解释了这是如何做到的。

这个版本还引入了 Parquet Bloom filter、一个新的备份数据库引擎、与 Delta Rust Kernel 的集成、面向实时数据消费的增强 HTTP 流式能力，以及更多内容！

➡️ [阅读版本发布文章](https://clickhouse.com/blog/clickhouse-release-25-02)

> 💡 **译注**：为什么「CPU 核心利用率打满」值得单列一条发布亮点？并行 hash join 通常先构建 hash 表、再并发 probe；只要某个线程分到的键分布不均，就会出现「大多数核心在等少数核心」的长尾，整体耗时由最慢的那一个决定。把利用率做到接近 100%，本质是让 probe 阶段的工作切分足够细、能动态再平衡，从而把墙钟时间压到理论下界的附近——这类优化的收益在多表大 join 上远比单核常数项优化明显。

## ClickPipes 的 Postgres CDC 连接器进入 Public Beta

![2_march2025.png](https://clickhouse.com/uploads/2_march2025_5d2086949f.png)

ClickPipes 的 Postgres CDC 连接器现已进入公测，只需几次点击就能把 PostgreSQL 数据库无缝复制到 ClickHouse Cloud。

该连接器具备高性能特性，包括并行快照（让初次全量加载快 10 倍）以及接近实时的数据新鲜度。

已有一些组织成功落地，例如 Syntage 和 Neon，处理了 TB 级别的迁移。在公测期间，这个强大的集成工具对所有用户免费开放。

➡️ [阅读博客文章](https://clickhouse.com/blog/postgres-cdc-connector-clickpipes-public-beta)

## ClickHouse + Grafana 应对高基数指标

Tomer Ben David 探讨了 ClickHouse 与 Grafana 如何有效应对高基数指标——当你要跨大量唯一维度（比如单个用户会话、容器 ID 或地理位置）追踪数据时，这是常见的难题。

文章详细说明了 ClickHouse 的列式存储、向量化查询执行与高效压缩能力，如何使它成为处理海量细粒度数据的理想选择；Grafana 则提供强大的可视化、模板化能力与告警，让这些数据变得可行动。

Tomer 还给出了管理高基数的实用策略，包括数据聚合技巧、降维，以及在数据源头做预聚合。

➡️ [阅读博客文章](https://medium.com/@Tom1212121/clickhouse-grafana-for-high-cardinality-metrics-4fc3708ba617)

## 与 ClickHouse 一起攀登 Iceberg

![3_march2025.png](https://clickhouse.com/uploads/3_march2025_9f42276fd5.png)

Melvyn Peignon 探讨了 ClickHouse 在数据湖与 lakehouse 生态中不断演进的角色，重点提出三种集成模式：从数据湖加载数据、即席查询，以及高频查询湖上数据。

他还勾勒了 ClickHouse 2025 年在 lakehouse 集成方面的路线图，聚焦三个方向：通过扩展 catalog 集成来改善用户查询数据湖的体验；增强处理数据湖的能力，包括对 Iceberg 与 Delta 格式的写入支持；以及在 ClickPipes 中开发 Iceberg CDC 连接器。

➡️ [阅读博客文章](https://clickhouse.com/blog/climbing-the-iceberg-with-clickhouse)

## Cresta 如何用 ClickHouse 扩展实时洞察

![4_march2025.png](https://clickhouse.com/uploads/4_march2025_1bf99b75a7.png)

Xiaoyi Ge、Daniel Hoske 与 Florin Szilagyi 写了一篇博客，描述 Cresta 如何把 ClickHouse 作为其处理联络中心分析的主要数仓方案。从 PostgreSQL 迁移之后，它在日处理数千万条记录的同时，把存储成本降低了 50%；系统由三套专用集群分别承担实时聚合、原始事件存储与可观测性。

该平台现在为 Cresta 的 Director UI 提供支撑，让企业客户在灵活的时间范围内查询数十亿条记录，同时保持联络中心实时洞察所需的响应性能。

他们还分享了关键的优化策略，包括：让 schema 设计贴合查询模式、用物化视图服务高频查询，以及利用 ClickHouse 的稀疏索引与 bloom filter 加速特定查询。

➡️ [阅读博客文章](https://cresta.com/blog/how-cresta-scales-real-time-insights-with-clickhouse/)

## 宣布 ClickHouse BYOC（Bring Your Own Cloud）在 AWS 上正式可用

![5_march2025.png](https://clickhouse.com/uploads/5_march2025_cd7c95fba4.png)

AWS 上的 BYOC（Bring Your Own Cloud）已正式可用，企业可以在把自己的全部数据保留在自有 AWS VPC 环境内的同时运行 ClickHouse Cloud。

这种部署模式是我们与 AWS 五年战略合作的一部分，让组织在享受 ClickHouse 托管服务能力的同时，保持完整的数据控制权与安全合规性。

➡️ [阅读博客文章](https://clickhouse.com/blog/announcing-general-availability-of-clickhouse-bring-your-own-cloud-on-aws)

> 💡 **译注**：BYOC 与企业版自建的关键差别在「控制面」与「数据面」的归属。BYOC 把计算与存储这些数据面资源放进客户的 VPC 与云账号，数据不出客户边界；但升级、扩缩、监控这些控制面能力仍由厂商托管。这样既满足了金融、医疗等行业「数据不得离开自有网络」的硬性合规要求，又不必让客户自己承担运维一套分布式数据库的成本——这通常才是企业真正纠结的地方，而不是单纯的软件许可。

## Postgres 到 ClickHouse：数据建模技巧 V2

![6_march2025.png](https://clickhouse.com/uploads/6_march2025_461dacaee6.png)

Lionel Palacin 与 Sai Srirampur 提供了一份全面指南，讲如何用变更数据捕获（CDC）把数据从 PostgreSQL 迁移到 ClickHouse。文章解释了 ClickPipes 与 PeerDB 如何持续追踪 Postgres 中的插入、更新与删除，并把它们复制到 ClickHouse 做实时分析，同时借助 ClickHouse 的 ReplacingMergeTree 引擎维持数据一致性。

两位作者详述了若干性能优化策略，包括用 `FINAL` 关键字、视图和物化视图做去重。他们还探讨了进阶话题，例如自定义排序键、JOIN 优化，以及用可刷新物化视图与增量物化视图做反范式化。

➡️ [阅读博客文章](https://clickhouse.com/blog/postgres-to-clickhouse-data-modeling-tips-v2)

## 速读

- Coroot [新增了对 ClickHouse 原生协议与 ZooKeeper 协议的支持](https://coroot.com/blog/engineering/coroot-v1-7-monitoring-clickhouse-and-zookeeper-with-ebpf/)，让观测这些分布式系统变得容易得多。
- Keshav Agrawal 演示了[如何构建一条可扩展的实时数据管道](https://www.akitmcs.com/post/building-a-real-time-data-pipeline-with-go-kafka-clickhouse-and-apache-superset)，把 Go 用于数据生成、Kafka 用于消息队列、ClickHouse 用于高性能存储、Apache Superset 用于可视化，为流式与批处理数据提供了一套完整方案。
- 在发现 Grafana 的 Loki 不适合做 Web 日志分析之后，Scott Laird 记录了[他迁移到 ClickHouse 的过程](https://scottstuff.net/posts/2025/02/27/caddy-logs-in-clickhouse-via-vector/)。他的指南给出分步说明：为 ClickHouse 配置正确的认证、为 Caddy 的 JSON 日志设计合适 schema、把 Vector 配置为数据管道中间层来完成转换并把日志流进 ClickHouse。
- [sateesh.py 的教程](https://sateeshpy.medium.com/building-a-scalable-etl-pipeline-data-warehouse-with-apache-spark-minio-and-clickhouse-0154342872e9)演示了如何构建一条现代 ETL 管道，结合 Apache Spark 做数据处理、MinIO 做 S3 兼容存储、Delta Lake 做数据存储、ClickHouse 做快速分析查询，并附有代码示例。
- Hellmar Becker 演示了[如何用 ClickHouse 的 theta sketch 做访客分群与集合运算](https://blog.hellmar-becker.de/2025/03/09/clickhouse-data-cookbook-visitor-segmentation-with-theta-sketches/%20)，既能高效统计不同内容分段的唯一访客数，也能执行交集、并集等更复杂的运算。

> 💡 **译注**：theta sketch 这类概率数据结构解决的是「精确去重太贵」的问题。`uniqExact` 要在内存里保留全部唯一值，基数上亿时内存与耗时都会失控；theta sketch 则只维护一个固定大小的哈希摘要，在几万分之一误差的量级上给出基数估计，且天然支持并集与交集——多段内容的合并去重不需要重新扫描原始数据。对访客分群这种「只关心量级、不要求逐条精确」的场景，这是标准解法。

## 本月最佳帖子

本月我最喜欢的帖子来自 [Chris Elgee](https://x.com/chriselgee)，他很喜欢 ClickHouse 的压缩能力。

![7_march2025.png](https://clickhouse.com/uploads/7_march2025_5110d40afa.png)

➡️ [阅读帖子](https://x.com/chriselgee/status/1894760925527245261)

## 总结

- **数据入口更顺**：Postgres CDC 连接器进入公测，并行快照带来 10 倍初始加载提速，且 Beta 期免费；与之配套的建模指南（V2）说明了 `ReplacingMergeTree` + `FINAL`/物化视图这套去重与反范式化的组合拳，两者合起来是一份完整的迁移路径。
- **部署形态更灵活**：BYOC on AWS 正式可用，把数据面放在客户 VPC、控制面留在托管侧，适合有数据驻留与合规硬约束的企业；选型时应同时评估网络出口费用与跨 VPC 的延迟。
- **湖仓是 2025 的主攻方向**：路线图三项（扩展 catalog、支持 Iceberg/Delta 写入、ClickPipes 里的 Iceberg CDC）说明 ClickHouse 把湖上表当作一等公民，而不只是外部数据源。
- **执行与成本**：25.2 的并行 join 优化主打 CPU 利用率打满，Cresta 的案例则给出可对照的量化结果——存储成本降 50%、三套集群分别承担实时聚合/原始事件/可观测性，这种按负载用途拆集群的做法值得借鉴。
- **适用边界**：以上均为 2025 年 3 月时的版本与功能状态；Telegram/YouTube/meetup 等活动链接已过期，功能是否 GA 请以当前官方文档为准。
