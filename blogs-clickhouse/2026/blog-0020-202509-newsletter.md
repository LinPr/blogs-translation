# 2025 年 9 月简报

> 原文标题：September 2025 newsletter
> 原文链接：https://clickhouse.com/blog/202509-newsletter
> 发布日期：2026-07-30
> 原文作者：Mark Needham

---

## 核心要点

- 25.8 版本最受关注的是全新原生 Parquet reader：具备页级并行（page-level parallelism）与 `PREWHERE` 下推，性能快 **1.8 倍**，扫描数据量少 **99.98%**。
- 同一版本还支持 Hive 风格分区写入、Arrow Flight 集成，并进一步增强了 Data Lake 支持。
- Airbyte 发布一等公民的 ClickHouse 目标端连接器：性能提升 **3 倍以上**，单次同步可承载 **1TB 以上**数据集，并保留正确数据类型。
- Tom Schreiber 的新深度剖析演示并行副本（parallel replicas）如何把 `GROUP BY` 扩到 **8900 核以上**：**1000 亿行**在 **414 毫秒**内处理完。
- Laminar 用 ClickHouse Cloud 为 AI 浏览器 agent 做「飞行记录仪」，把数十亿条 DOM 事件变成像视频一样可回放的调试体验。
- 10 月 Open House 巡展落地四城：悉尼、纽约、班加罗尔、阿姆斯特丹。

## 导读

这是 ClickHouse 2025 年 9 月的月度简报，本月技术含量集中在两处：一是 25.8 的新 Parquet reader，它同时做对了「并行」和「少读」两件事——页级并行解决吞吐，`PREWHERE` 下推解决扫描量；二是并行副本把 `GROUP BY` 这类聚合扩到近万核，关键在于可合并的中间聚合状态。其余内容覆盖 Airbyte 的连接器重写、Laminar 在 AI agent 可观测性上的用法，以及一批社区实践文章。读完你能判断本月哪些能力可以立刻用在数据湖和聚合负载上。

---

你好，欢迎阅读 2025 年 9 月的 ClickHouse 简报！

本月 Tom Schreiber 解释了 `GROUP BY` 在规模化场景下如何工作，我们有了新的 Parquet reader，Airbyte 构建了一等公民的 ClickHouse 连接器，还有 Laminar 的「AI 飞行记录仪」等等！

## 本月社区之星：Gaurav Sen  {#featured-community-member}

本月的社区之星是 InterviewReady 创始人 Gaurav Sen。

![本月社区之星](https://clickhouse.com/uploads/0_september_nl_8aa81341a9.png)

Gaurav Sen 是一位软件工程师与教育者，YouTube 订阅者超过 65 万，以把复杂的系统设计概念讲得让全球开发者都能理解而知名。他先后在 Uber、DirectI 和 Morgan Stanley 有工程经验，积累了构建大规模分布式系统与实时分析平台的实战能力。

Gaurav 最近制作了几期热门视频，讲 ClickHouse 在 [OpenAI](https://www.youtube.com/shorts/ErAqfaa9pgc) 和 [Tesla](https://www.youtube.com/shorts/zyYGhuYzbYY) 的用法。他的视频帮助开发者理解 ClickHouse 如何解决复杂的分析问题，把进阶的数据工程概念讲得对广大软件工程师与系统设计者都友好。

➡️ [在 LinkedIn 上关注 Gaurav](https://www.linkedin.com/in/gkcs/)

## 近期活动  {#upcoming-events}

### Open House 巡展

如果你错过了 5 月的 ClickHouse Open House 大会，我们正在把它带到各地！10 月我们会走访四座城市，希望能见到你。

每场活动都包含主题演讲、深度分享、现场 demo，以及与 ClickHouse 创作者、构建者和用户的 AMA，当然也有和社区交流的机会。

* [Sydney 用户大会](https://clickhouse.com/company/events/202510-sydney-open-house) — 10 月 2 日
* [NYC 用户大会](https://clickhouse.com/company/events/202510-nyc-open-house) — 10 月 6 日
* [Bangalore 用户大会](https://clickhouse.com/company/events/202510-bangalore-open-house) — 10 月 7 日
* [Amsterdam 用户大会](https://clickhouse.com/company/events/202510-amsterdam-open-house) — 10 月 27 日

### 全球活动

* [v25.9 社区电话会议](https://clickhouse.com/company/events/v25-9-community-release-call) — 9 月 25 日
* [Introducing ClickStack: The Future of Observability on ClickHouse](https://clickhouse.com/company/events/introducing-clickstack-apj) — 9 月 23 日

### 线上培训

* [ClickHouse 深度剖析 第一部分](https://clickhouse.com/company/events/202509-emea-clickhouse-deep-dive-part1) — 9 月 24 日
* [用 ClickStack 做规模化可观测性](https://clickhouse.com/company/events/202510-EMEA-Observability-at-Scale-with-ClickStack) — 10 月 1 日
* [用 ClickStack 做规模化可观测性](https://clickhouse.com/company/events/202510-APJ-Observability-at-Scale-with-ClickStack) — 10 月 14 日

### 美洲活动

* [Boston ClickHouse Meetup](https://clickhouse.com/company/events/202509-amer-bo-meetup) — 9 月 19 日
* [Denver Meetup](https://clickhouse.com/company/events/denver56) — 9 月 22 日
* [Iceberg Bay Area Meetup](https://lu.ma/hbt7ahud) — 10 月 1 日
* [Seattle AI Meetup](https://clickhouse.com/company/events/Aimeetupseattle) — 10 月 2 日
* ClickHouse 深度剖析 第一部分 — 线下培训（纽约）— 10 月 7 日
* [Atlanta 线下培训 — 用 ClickStack 做规模化可观测性](https://clickhouse.com/company/events/202511-in-person-Atlanta-Observability-at-Scale-ClickStack) — 11 月 10 日

### 欧洲、中东与非洲活动

* [BigData London](https://www.bigdataldn.com/) — 9 月 24-25 日
* [PyData Amsterdam](https://amsterdam.pydata.org/) — 9 月 24-25 日
* [AWS Cloud Day Riyadh](https://aws.amazon.com/events/cloud-days/)，9 月 29 日
* [ClickHouse Meetup in Madrid](https://clickhouse.com/company/events/202509-EMEA-Madrid-meetup) — 9 月 30 日
* [与 ClickHouse 团队面对面：「实时数据与 AI：在 AWS 与 ClickHouse 上的最佳实践」](https://clickhouse.com/company/events/202509-EMEA-KSA-RoundTable)（沙特阿拉伯利雅得）— 9 月 30 日
* [ClickHouse Meetup in Madrid](https://clickhouse.com/company/events/202509-EMEA-Madrid-meetup) — 9 月 30 日
* [ClickHouse Meetup in Barcelona](https://clickhouse.com/company/events/202510-EMEA-Barcelona-meetup) — 10 月 1 日
* [BigData Paris](https://www.bigdataparis.com/en-gb.html#/) — 10 月 1-2 日
* [气候科技中的 AI 圆桌 — 阿姆斯特丹 C 级高管聚会](https://clickhouse.com/company/events/AI-ClimateTechPanel-Amsterdam) — 10 月 7 日
* [SRE Con Dublin](https://www.usenix.org/conference/srecon25emea) — 10 月 7-9 日
* [ClickHouse Meetup in Zürich](https://clickhouse.com/company/events/202510-EMEA-Zurich-meetup) — 10 月 9 日
* [Gitex Dubai](https://www.gitex.com/) — 10 月 13-17 日
* [ClickHouse Meetup in London](https://clickhouse.com/company/events/202510-EMEA-London-meetup) — 10 月 15 日
* [AWS Community Day Budapest](https://awscommunity.eu/) — 10 月 16 日
* [Amsterdam 用户大会](https://clickhouse.com/company/events/202510-amsterdam-open-house) — 10 月 28 日
* [ClickHouse 深度剖析 第一部分线下培训](https://clickhouse.com/company/events/202510-in-person-clickhouse-deep-dive-part-1)（阿姆斯特丹）— 10 月 28 日
* [BigData & AI World Madrid](https://www.techshowmadrid.es/en/big-data-ai-world) — 10 月 29-30 日
* [Gartner IT Barcelona](https://www.gartner.com/en/conferences/emea/symposium-spain) — 11 月 10-13 日
* ClickHouse Meetup in Cyprus — 11 月 20 日

### 亚太活动

* [ClickHouse Beijing Meetup](https://clickhouse.com/company/events/202509-apj-beijing-meetup) — 9 月 20 日
* [ClickHouse Pune Meetup](https://clickhouse.com/company/events/202509-apj-pune-meetup) — 9 月 20 日
* [Data & AI Summit Singapore](https://forefrontevents.co/event/data-ai-summit-singapore-2025/) — 9 月 24 日
* [ClickHouse Singapore Meetup](https://clickhouse.com/company/events/202509-apj-singapore-meetup) — 9 月 25 日
* [ClickHouse Melbourne Meetup](https://clickhouse.com/company/events/202509-apj-melbourne-meetup) — 9 月 30 日
* ClickHouse（クリックハウス）Tokyo Meetup — 9 月 30 日
* [ClickHouse Fundamentals](https://clickhouse.com/company/events/202509-apj-clickhouse-fundamentals)（日本东京）— 9 月 30 日
* [Sydney 线下培训 — ClickHouse 深度剖析 第一部分](https://clickhouse.com/company/events/202510-sydney-clickhouse-deep-dive-part1) — 10 月 2 日
* [Bangalore 线下培训 — ClickHouse 深度剖析 第一部分](https://clickhouse.com/company/events/202510-bangalore-clickhouse-deep-dive-part1) — 10 月 7 日

## 25.8 版本  {#release}

![25.8 版本](https://clickhouse.com/uploads/6_september_nl_d860f4e5b9.png)

25.8 版本最令人兴奋的特性是全新的原生 Parquet reader，它具备页级并行与 `PREWHERE` 下推，性能快 1.8 倍，同时扫描的数据量少 99.98%。

ClickHouse 现在还能按 Hive 风格分区写出数据，具备 Arrow Flight 集成，Data Lake 支持也更完善。

➡️ [阅读版本发布博客](https://clickhouse.com/blog/clickhouse-release-25-08)

> 💡 **译注**：这两个数字讲的是两件不同的事。「快 1.8 倍」是吞吐指标；「少扫 99.98% 的数据」是指标裁剪的效果——Parquet 每页都带统计信息（min/max 等），`PREWHERE` 下推让过滤条件在页这一级就能生效，不满足的页整页跳过。所以真正的收益来自「不读」，页级并行只是把该读的那一小部分读得更快。评估这类 reader 时，两个数字要分开看，否则容易误判成单纯的 IO 提速。

## Clickhouse Spotlight：Airbyte 如何打造一等公民目标端连接器  {#airbyte}

![Airbyte 连接器](https://clickhouse.com/uploads/2_september_nl_715ef080a6.png)

Airbyte 最近发布了全新的一等公民 ClickHouse 目标端连接器：性能提升超过 3 倍，支持单次同步加载大于 1TB 的数据集，并保留正确的数据类型，让装载结果更干净、更结构化。

➡️ [阅读博客文章](https://airbyte.com/blog/clickhouse-destination-connector)

## ClickHouse 的 4 个常见错误（以及如何修正）  {#4-clickhouse-mistakes}

![4 个常见错误](https://clickhouse.com/uploads/3_september_nl_6e75f98dc0.png)

Nimrod Kir'on 指出四个常让 ClickHouse 新手踩坑的错误——从调参不当到 schema 设计取舍——并给出了从起步就走对方向的实用建议。

➡️ [阅读博客文章](https://engineering.lsports.eu/getting-started-with-clickhouse-4-big-mistakes-any-novice-might-be-doing-when-they-start-working-d7f3b2fe1c59)

## Laminar 如何用 ClickHouse 重新构想 AI 浏览器 agent 的可观测性  {#laminar}

![Laminar](https://clickhouse.com/uploads/4_september_nl_fb8d8a248c.png)

Laminar 打造了一套「AI 飞行记录仪」，记录浏览器 agent 看到什么、做了什么，正面解决当前 AI 开发最热领域之一的[可观测性](https://clickhouse.com/engineering-resources/observability)问题。它用 ClickHouse Cloud 把数十亿条 DOM 事件转成即时、类视频的回放，让调试 AI agent 简单得像看 YouTube。

➡️ [阅读博客文章](https://clickhouse.com/blog/how-laminar-reimagined-observability-for-ai-browser-agents)

## 把 GROUP BY 扩到 8900 核以上：ClickHouse 超快聚合背后的工程  {#scaling-group-by}

![GROUP BY 扩展](https://clickhouse.com/uploads/5_september_nl_44176bc952.png)

又到了 Tom Schreiber 的深度剖析时间！这次 Tom 探讨 ClickHouse 的并行副本特性，以及它如何把 `GROUP BY` 操作扩展到数千个核上。

在最新的技术拆解中，Tom 演示了 ClickHouse 如何在仅仅 414 毫秒内处理 1000 亿行——差不多是你打一个响指的时间。靠的是可合并的部分聚合状态（mergeable partial aggregation states），从而在数千核之间弹性伸缩。

➡️ [阅读博客文章](https://clickhouse.com/blog/clickhouse-group-by-parallel-replicas-8900-cores)

> 💡 **译注**：能在 414 毫秒内算完 1000 亿行，前提不是「核多」，而是每个核产出的是**可合并**的中间聚合状态。`count` / `sum` 这类聚合天然可合并（部分结果直接相加），但只要用到 `uniq` 这种基于 sketch 的聚合，合并语义就必须精确实现，否则并行度越高、误差越大。这也是为什么并行副本能弹性扩缩：它把聚合拆成「各自算部分状态 → 归并」两段，中间结果不依赖单点。

## 快速阅读  {#quick-reads}

* Igor Gorbenko 展示了如何把 CatBoost、公开事故数据集和 ClickHouse 结合，[做出一个「路线安全引擎」](https://python.plainenglish.io/how-we-built-a-route-safety-engine-using-catboost-open-data-and-clickhouse-5f39a046b222)，它评估整段行程的风险，并推荐更安全的路径而不只是更快的路径。
* Himnish Hunma [探讨了 Klaviyo 如何在底层使用 ClickHouse](https://klaviyo.tech/one-more-abstraction-ca8b1761cb6d)，以及为什么加「再一层抽象」反而解锁了他们扩展实时分析所需的灵活性。
* Benjamin Wootton 认为 [ClickHouse Cloud 让团队能把整套现代数据栈压缩进一个强大的引擎](https://benjaminwootton.com/insights/clickhouse-cloud-simplifies-data-stack)，消除多个系统、减少 ETL、降低冗余，并在不牺牲性能的前提下直接从原始数据产出新鲜分析。
* 我们自家的 Mike Shi 被[邀请上 OpenObservability Talks 播客](https://horovits.medium.com/clickstack-clickhouses-new-observability-stack-unveiled-73f129a179a3)，聊 ClickStack——我们几个月前推出的开源可观测性栈，统一日志、指标、链路与会话回放。
* Liza Katz [深入探讨了 ClickHouse 里 polygon dictionary 的微妙之处](https://medium.com/@lizka.k/nuances-of-using-clickhouse-polygon-dictionaries-3beb561e8ba7)，拆解了形状重叠、键布局与查找语义如何在你不留神时把你坑到。

## 总结

- **25.8 的 Parquet reader 是本月最可直接受益的升级**：1.8 倍性能与 99.98% 的扫描削减，直接改善数据湖上的查询成本；如果负载主要在 Parquet/对象存储上，值得优先验证。
- **「少扫」比「扫得快」更值钱**：页级统计 + `PREWHERE` 下推把过滤放在读之前，这是列式格式的真正优势所在；Hive 风格分区写入与 Arrow Flight 则补上了数据湖一侧的互操作性。
- **并行副本的扩展上限取决于聚合状态的可合并性**：1000 亿行 / 414 毫秒这类数字只对可合并聚合成立，选型时要逐条核对聚合函数。
- **AI agent 可观测性出现具体范式**：Laminar 用「记录 DOM 事件 → 回放」把行为观测变成时间线问题，并落到 ClickHouse Cloud 上——这类负载的特点是写入量极大、查询看的是单次会话的时序切片。
- **生态在补齐「最后一公里」**：Airbyte 把目标端连接器重写成一等公民（3 倍性能、1TB 单次同步），说明从外部系统灌数据进 ClickHouse 的路径正在标准化。
