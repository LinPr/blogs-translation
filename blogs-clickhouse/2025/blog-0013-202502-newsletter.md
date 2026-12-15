# 2025 年 2 月简报

> 原文标题：February 2025 Newsletter
> 原文链接：https://clickhouse.com/blog/202502-newsletter
> 发布日期：2025-02-20
> 原文作者：Mark Needham

---

## 核心要点

- 本月最大的新闻是 **JSONBench** 上线：一套面向 JSON 分析负载的基准套件，横向对比 ClickHouse、MongoDB、Elasticsearch 等系统。
- ClickHouse Cloud 目前承载 **1000+** 家企业，每天合计执行 **55 亿**次查询，扫描 **3.5 千万亿**条记录，底层数据量达 **100PB**。
- Cloud 架构演进三项重点：compute-compute separation（warehouse）、AWS 迁到 **Graviton** 机型、单副本服务与更灵敏的自动扩缩。
- **25.1** 版本深入优化并行 hash join 的 probe 阶段，并引入表级 MinMax 索引、改进 Merge 表引擎与表函数、支持自增。
- Ryadh Dahimene 提出「面向 AI agent 的分析」这一新用户画像，配套发布 **ClickHouse MCP Server**，可从 Claude Desktop 直接对话数据库。
- Shahar Gvirtz 给出的一个对比数字：同样的日志存在 ClickHouse 里只占它在 Elasticsearch 中体积的 **28%**。

## 导读

2025 年的第二期月报把重心放在「新负载 + 新架构」两侧。负载侧是 JSON：去年 11 月发布的 JSON 类型需要有可复现的证据，于是有了 JSONBench，用同一批文档在多个数据库上跑分析型查询，把「谁更快、存储怎么组织」摆到台面上；同时也是首次系统性地把 AI agent 当作数据库的一类正式用户来讨论。架构侧是 ClickHouse Cloud：compute-compute separation 与 Graviton 机型解决的是「计算与存储解耦之后如何扩缩、如何计价」这类运营问题。读完你能拿到三样东西——JSON 分析该看哪些指标、agent 访问数据库的现成路径（MCP）、以及一份可以直接照着试的 Cloud 架构演进清单。

---

## 精选社区成员：Chris Lawrence

本月的精选社区成员是 Chris Lawrence，[AMP](https://www.linkedin.com/company/use-amp/) 的开发负责人与高级软件工程师。

![1_newsletter202502.png](https://clickhouse.com/uploads/1_newsletter202502_4f144a0657.png)

Chris 此前联合创办了 ReSync Digital，为早期创业公司成功上线了 30 多个产品，并在 Skip-Line, LLC 的工作中积累了机器视觉与 IoT 方案的经验。

Chris Lawrence [在 2024 年 8 月的 ClickHouse 墨尔本 meetup 上做过分享](https://clickhouse.com/videos/amp-from-batch-processing-to-streaming)。他讲了 AMP 采用 ClickHouse Cloud 如何帮助他们把数据管道从批处理改造成实时流式，从而提升分析平台的速度与可靠性。Chris 还在[最近一篇博客文章](https://clickhouse.com/blog/amp-clickhouse-oss-to-clickhouse-cloud)里详细展开了他的演讲内容。

➡️ [在 LinkedIn 上关注 Chris](https://www.linkedin.com/in/chrislawrence121/)

## 即将举行的活动

### 全球活动

- [v25.2 社区电话会议](https://clickhouse.com/company/events/v25-2-community-release-call) —— 2 月 27 日

### 免费培训

- [ClickHouse 基础](https://clickhouse.com/company/events/clickhouse-fundamentals) —— 2 月 26 日与 3 月 19 日
- [Formation ClickHouse en présentiel](https://clickhouse.com/company/events/202503-emea-paris-inperson-clickhousetraining)，巴黎 —— 3 月 4 日
- [ClickHouse 开发者快速通道线下课 — 西雅图](https://clickhouse.com/company/events/202503-amer-seattle-inperson-developer-fast-track) —— 3 月 5 日
- [ClickHouse 查询优化工作坊](https://clickhouse.com/company/events/202503-emea-query-optimization) —— 3 月 12 日
- [ClickHouse 管理员工作坊](https://clickhouse.com/company/events/202503-amer-clickhouse-admin-workshop) —— 3 月 12 日
- [ClickHouse 开发者线下课 — 悉尼](https://clickhouse.com/company/events/202503-apj-sydney-inperson-clickhouse-developer) —— 3 月 24–25 日
- [ClickHouse 开发者线下课 — 墨尔本](https://clickhouse.com/company/events/202503-apj-melbourne-inperson-clickhouse-developer) —— 3 月 27–28 日
- [ClickHouse 开发者快速通道线下课 — 班加罗尔](https://clickhouse.com/company/events/202504-apj-bangalore-inperson-developer-fast-track) —— 4 月 1 日

### AMER 活动

- [与 LA DevOps 合办的 ClickHouse Meetup](https://www.meetup.com/clickhouse-los-angeles-user-group/events/305952193/?slug=clickhouse-los-angeles-user-group&isFirstPublish=true) —— 2 月 20 日
- [西雅图 ClickHouse Meetup](https://www.meetup.com/clickhouse-seattle-user-group/events/305916325/?eventOrigin=your_events) —— 3 月 5 日
- [Scale 22x](https://clickhouse.com/company/events/2025-03-scale-22)，帕萨迪纳 —— 3 月 6–9 日
- [游戏开发者大会](https://clickhouse.com/company/events/03-2025-san-francisco)，旧金山 —— 3 月 17 日
- [ClickHouse Meetup @ Cloudflare](https://www.meetup.com/clickhouse-silicon-valley-meetup-group/events/306046697/?eventOrigin=group_events_list)，旧金山 —— 3 月 19 日
- [ClickHouse Meetup @ Klaviyo](https://www.meetup.com/clickhouse-boston-user-group/events/305882607/?slug=clickhouse-boston-user-group&eventId=300907870&isFirstPublish=true)，波士顿 —— 3 月 25 日
- [ClickHouse Meetup @ Braze](https://www.meetup.com/clickhouse-new-york-user-group/events/305916369/?eventOrigin=group_upcoming_events)，纽约 —— 3 月 26 日
- [Google Next](https://clickhouse.com/company/events/2025-04-google-next)，拉斯维加斯 —— 4 月 9 日
- [Open House 用户大会](https://clickhouse.com/openhouse)，旧金山 —— 5 月 28 日

### EMEA 活动

- [ClickHouse Meetup @ Nexton](https://www.meetup.com/clickhouse-france-user-group/events/305792997/)，巴黎 —— 3 月 4 日
- [KubeCon 2025](https://clickhouse.com/company/events/04-2025-kubecon-london)，伦敦 —— 4 月 1–4 日
- [AWS Summit 2025](https://clickhouse.com/company/events/04-2025-aws-paris)，巴黎 —— 4 月 9 日
- [AWS Summit 2025](https://clickhouse.com/company/events/2025-04-aws-summit-amsterdam)，阿姆斯特丹 —— 4 月 16 日
- [AWS Summit 2025](https://clickhouse.com/company/events/04-2025-aws-london)，伦敦 —— 4 月 30 日

### APAC 活动

- [ClickHouse 新加坡 Meetup](https://www.meetup.com/clickhouse-singapore-meetup-group/events/305917892/) —— 2 月 25 日
- [ClickHouse 上海 Meetup](https://www.huodongxing.com/event/3794544969111?td=3894807410019)，中国 —— 3 月 1 日
- [Data & AI Summit NSW](https://forefrontevents.co/event/data-ai-summit-nsw-2025/)，澳大利亚 —— 3 月 18 日
- [Current Bengaluru](https://current.confluent.io/bengaluru)，印度 —— 3 月 19 日
- [ClickHouse 德里 Meetup](https://www.meetup.com/clickhouse-delhi-user-group/events/306253492/)，印度 —— 3 月 22 日
- [Latency Conference](https://latencyconf.io/)，澳大利亚 —— 4 月 3–4 日
- [TEAMZ Web3/AI Summit](https://web3.teamz.co.jp/en)，日本 —— 4 月 16–17 日

## 推出 JSONBench：十亿文档的 JSON 挑战赛，对手是 MongoDB、Elasticsearch 等

![2_newsletter202502.png](https://clickhouse.com/uploads/2_newsletter202502_fd28c5c96d.png)

[11 月月报](https://clickhouse.com/blog/202411-newsletter#how-we-built-a-new-powerful-json-data-type-for-clickhouse)提到了新的 JSON 数据类型并解释了它的性能优势。为了验证这些说法，我们开发了 [JSONBench](https://jsonbench.com/)，一套面向 JSON 分析的基准套件。

Tom Schreiber 发表了一篇内容详尽的博客，对比不同数据库处理 JSON 数据的方式。分析覆盖了多个系统的性能基准与存储方案，包括 ClickHouse、MongoDB 和 Elasticsearch。

他的结论详细说明了每个数据库在 JSON 数据上执行分析型查询的表现，并剖析了各自底层的 JSON 存储机制。

➡️ [阅读博客文章](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql)

## Shahar Gvirtz：我喜欢 ClickHouse 的 7 个理由

读到社区成员享受使用 ClickHouse 的博客总是很有意思！

我不会把 Shahar 喜欢 ClickHouse 的理由逐条讲一遍，但确实想强调其中一点——ClickHouse 一个被低估的特性：它的数据压缩能力。用 Shahar 的话说：

> 同样的日志存在 ClickHouse 里，只占它们在 Elasticsearch 中体积的 28%。

如果你哪天需要向朋友或同事解释为什么喜欢 ClickHouse，把这篇博客甩给他准没错！

➡️ [阅读博客文章](https://shahargv.medium.com/7-reasons-why-i-like-clickhouse-9cbb11b142d5)

> 💡 **译注**：压缩率不只是省钱，它直接决定查询快慢。ClickHouse 的 MergeTree 按列独立存储，同一列数据类型一致、取值分布集中，低基数或有序的列（时间戳、枚举、重复字符串）压缩比极高；列存 + 压缩意味着扫描同样多的行只需要读更少的字节、走更少的 I/O。所以「日志只占 28% 体积」这件事，落到执行层就是更少的磁盘读取、更高的缓存命中率，而不只是对象存储账单变小。

## 面向 Agent 的分析

![3_newsletter202502.png](https://clickhouse.com/uploads/3_newsletter202502_1727daa7b3.png)

Ryadh Dahimene 写了一篇（在我看来）非常精彩的博客，为[实时分析](https://clickhouse.com/engineering-resources/what-is-real-time-analytics)数据库介绍了一类新的用户画像——AI agent！

Ryadh 先带我们快速回顾了 2022 年 ChatGPT 发布以来 AI 的发展，包括「感知—思考—行动」循环、LLM 对工具调用的支持，以及 OpenAI o1、DeepSeek-R1 等推理模型近期的演进。

接着他探讨了实时分析数据库在 agentic 工作流中的角色，并介绍了 [ClickHouse MCP Server](https://github.com/ClickHouse/mcp-clickhouse/tree/f8cc7e09d71b624691702520a4741e1849b4b4be)。这是我们对 Anthropic 的 Model Context Protocol 服务端实现，意味着你可以从 Claude Desktop 里轻松地与 ClickHouse 数据库对话。

➡️ [阅读博客文章](https://clickhouse.com/blog/agent-facing-analytics)

> 💡 **译注**：为什么「面向 agent」值得单独当作一类负载？传统 BI 的查询由人写、可以反复调试、错一次代价很低；agent 生成的 SQL 是即席的、一次成型、错了要靠下一轮自我纠正，所以对数据库的要求从「能跑复杂查询」变成「响应足够快（让 agent 在上下文预算内多试几轮）+ 错误信息足够可读（能被模型理解并改写）」。这也是 MCP 这类协议的价值：把「有哪些表、字段什么含义、查询怎么写」以结构化方式喂给模型，而不是让它猜。

## ClickHouse 与 Cribl：强大的数据摄入与分析组合

![4_newsletter202502.png](https://clickhouse.com/uploads/4_newsletter202502_08ff7adaee.png)

Cribl Stream 是一个数据处理平台，可对接多种数据源，包括日志、指标、链路这类[遥测数据](https://clickhouse.com/engineering-resources/telemetry-data)。它能在把事件转发到目标端之前做预处理、过滤和转换，从而帮助优化存储占用与查询效率。最近它的受支持输出端列表里新增了对 ClickHouse 的支持。

David Maislin 写了一份详细指南，演示如何配置和使用这个集成。指南包含分步说明：创建 ClickHouse 表、配置 Cribl Stream 目标端、用 Cribl Search 查询数据。它还演示了如何把 ClickHouse 与 Cribl 的数据处理特性搭配使用，并给了用 Cribl 的 Datagen 功能生成测试数据的示例。

➡️ [阅读博客文章](https://cribl.io/blog/clickhouse-and-cribl-a-powerful-data-ingestion-and-analysis-duo/)

## ClickHouse Cloud 演进：compute-compute separation、更强的自动扩缩，以及更多！

![5_newsletter202502.png](https://clickhouse.com/uploads/5_newsletter202502_24dd703b23.png)

ClickHouse Cloud 以创纪录的速度构建并于 2022 年 12 月推向市场。此后已有 1000 多家公司把工作负载迁入我们的托管服务，如今它们每天合计执行 55 亿次查询，在 100PB 数据之上扫描 3.5 千万亿条记录！

过去两年，我们在与用户的紧密合作中获得了宝贵洞察，也显著演进云架构。这篇博客介绍了最新的改进，包括 [compute-compute separation](https://clickhouse.com/blog/introducing-warehouses-compute-compute-separation-in-clickhouse-cloud)、高性能机型（[在 AWS 上迁移到 Graviton](https://clickhouse.com/blog/graviton-boosts-clickhouse-cloud-performance)）、单副本服务，以及响应更灵敏、无感的自动扩缩。

➡️ [阅读博客文章](https://clickhouse.com/blog/evolution-of-clickhouse-cloud-new-features-superior-performance-tailored-offerings)

## 25.1 版本

在 25.1 版本的博客中，Tom Schreiber 深入剖析了并行 hash join 算法 probe 阶段的改进。如果你对数据库内部实现感兴趣，这篇值得一读。

这个版本还引入了表级 MinMax 索引，改进了 Merge 表引擎与表函数，加入了自增（auto-increment）能力，以及一些不错的 CLI 易用性改进。

➡️ [阅读版本发布文章](https://clickhouse.com/blog/clickhouse-release-25-01)

## 有意思的项目

每个月编辑月报时我都会遇到许多基于 ClickHouse 的项目，这个月想分享其中几个。

- [apitally.io](https://apitally.io/) —— 一个面向 Python / Node.js 应用的 API 监控与分析工具。它帮用户理解 API 的使用情况与性能，尽早发现问题，并在出问题时高效排障。创始人提到它用 ClickHouse 存储数据，见[这个 Hacker News 帖子](https://news.ycombinator.com/item?id=42915435)。
- [Openpanel](https://github.com/Openpanel-dev/openpanel) —— 一个开源的 Mixpanel 替代品，用于采集 Web、移动应用和后端服务上的用户行为。它用 ClickHouse 存储事件。
- [Vigilant](https://www.vigilant.run/home) —— 一个管理结构化日志的轻量工具。它可以让你集中管理日志、检索日志并创建告警。[底层使用 ClickHouse](https://news.ycombinator.com/item?id=42814930)。
- [CH-UI](https://github.com/caioricciuti/ch-ui) —— 一个与 ClickHouse Server 交互的用户界面。它提供查询语法高亮，并让你看到实例的可视化指标。

## 视频角

- 正如 Benjamin Wootton [在这个实操视频里演示的](https://clickhouse.com/videos/replicating-data-postgres-clickhouse-cloud)，把事务交给 PostgreSQL、把分析交给 ClickHouse 这种负载拆分方式正越来越流行。他带我们走了两条保持两库同步的路径——使用开源的 [PeerDB](https://github.com/PeerDB-io/peerdb) 工具，或使用 [ClickHouse Cloud 的内置方案](https://clickhouse.com/docs/en/integrations/clickpipes/postgres)。
- 我录了一个视频，演示[如何使用刚发布的 ClickHouse MCP server](https://clickhouse.com/videos/clickhouse-mcp-server)。
- 我还录了一个视频，演示[如何使用内置监控面板](https://clickhouse.com/videos/clickhouse-monitoring-dashboard)来排查一些常见问题。
- Flock Safety 的 Leon Kozlowski 讲解了[他们如何把流量分析系统从缓慢的 Redshift 日报批处理改造成基于 ClickHouse 的实时方案](https://clickhouse.com/videos/real-time-traffic-analytics-flock-safety)。该系统每天要从其监控摄像头网络中处理 10 亿+ 条机器学习预测。
- Derek Chia 与 Karthikayan Muthuramalingam [从技术角度概述了 ClickHouse 与 Kafka 的集成](https://clickhouse.com/videos/maximising-analytics-clickhouse-kafka)，展示这两项技术如何高效配合实现实时数据处理与分析。Derek 讲解了 ClickHouse 作为面向分析优化的开源列式数据库具备哪些能力，Karthikayan 则详述了 Kafka 作为分布式事件流平台的角色。

## 本月最佳帖子

本月我最喜欢的帖子来自 [Jacob Wolf](https://x.com/JacobWolf)，他正在往 ClickHouse 里摄入大量数据。

![6_newsletter202502.png](https://clickhouse.com/uploads/6_newsletter202502_1b466bad33.png)

➡️ [阅读帖子](https://x.com/JacobWolf/status/1884316267093582231)

## 总结

- **JSON 分析有了公共标尺**：JSONBench 用同一套十亿级文档在 ClickHouse、MongoDB、Elasticsearch、DuckDB、PostgreSQL 上跑分析查询，比起厂商自说自话的单点 benchmark，更有参考价值的是它同时公开了各家的 JSON 存储机制——结果差异大多来自「列式抽取 vs 文档存储」，而不是查询引擎的常数项。
- **Cloud 的演进方向是解耦**：compute-compute separation 把计算资源拆成可独立扩缩的 warehouse，配合 Graviton 机型与单副本服务，本质上是在「多负载共享一份存储」的前提下，让每类负载按自己的节奏扩缩与计费。
- **把 agent 当用户**：MCP Server 让 Claude Desktop 之类的客户端能直接访问 ClickHouse；这条路的技术价值不在协议本身，而在于它把 schema 与查询入口标准化成模型可消费的形式。
- **执行层仍在进步**：25.1 把并行 hash join 的 probe 阶段压到接近 100% CPU 利用率，并补齐表级 MinMax 索引、自增等实用能力——这类改进对宽表 join 与自增主键场景收益最直接。
- **容易踩的坑**：月报里的活动日期与链接已过期，YouTube/meetup 链接可能失效；引用具体性能数字（如 28% 存储占比）时应回到原始博文核对测试口径。
