# ClickHouse 2026 年 1 月通讯

> 原文标题：January 2026 newsletter
> 原文链接：https://clickhouse.com/blog/202601-newsletter
> 发布日期：2026-01-15
> 原文作者：Mark Needham

---

## 核心要点

- **25.12** 版本从三条路径提速：数据跳过索引加速 Top-N 查询、重新设计的 lazy reading 执行模型快 **75 倍**、更强的 DPsize join 重排算法。
- **chDB v4.0** 实现与 Pandas DataFrame 的真正零拷贝：去掉序列化步骤，让 ClickHouse 与 NumPy 直接共享内存，原先要 **30 秒**的查询降到 **1 秒以内**。
- **WKRP** 把 RuneScape 追踪插件从 TimescaleDB 迁到 ClickHouse：位置数据从 **4.28 GiB 压到 592 MiB（-87%）**，XP 追踪数据从 **872 MiB 压到 168 MiB（-81%）**。
- **Uber、Cloudflare、Instacart、GitLab、Lyft、Microsoft、Contentsquare** 七家都叠了同一套四层抽象，平台团队一次性吸收 schema 优化知识，换来「人数随数据量增长而非随用户数增长」的次线性扩张。
- Advent of Code 2025 的 12 道算法题全部用纯 ClickHouse SQL 解出，靠递归 CTE 寻路、`arrayFold` 写状态机、`intervalLengthSum` 处理几何。
- 用 ClickHouse 的 Kafka 表引擎 + Materialized View + MergeTree 可以替掉 Apache Flink：省掉外部流处理器这一层。

## 导读

这是 ClickHouse 2026 年 1 月的月度通讯，把上个月实时分析生态里的动静收在一处。硬件和版本层面有两件大事：25.12 的 lazy reading 把一部分查询快了 75 倍，chDB 4.0 把 Pandas 的零拷贝真正做通了。架构层面则有两条互相印证的观察——七家超大规模用户不约而同叠了同样的四层抽象，以及有人用 ClickHouse 原生的 Kafka 集成替掉了 Flink。读完你能快速判断哪些条目值得回原站深读，以及它们共同指向的趋势：把计算从查询时挪到写入时、把复杂度从用户挪到平台层。

---

大家好，欢迎阅读 2026 年 1 月的 ClickHouse 通讯！

本月我们介绍 chDB 如何实现对 Pandas DataFrame 的真正零拷贝集成，WKRP 如何把他们的 RuneScape 追踪插件从 TimescaleDB 迁移到 ClickHouse、并用 ClickHouse 的 Kafka 引擎替掉 Apache Flink，还有更多内容！

## 本月精选社区成员：lgbo {#featured-community-member}

本月的精选社区成员是 lgbo。

![jan20026_image5.png](https://clickhouse.com/uploads/jan20026_image5_7e4ba288f9.png)

lgbo 就职于 BIGO，他们在实时数据管道里使用 ClickHouse，每天处理数百亿条消息。

lgbo 提交了多个 pull request 来解决性能问题，包括降低窗口函数的内存占用、减少哈希表遍历时的 cache miss、优化 `CROSS JOIN`。

lgbo 还通过避免在非函数列上做多余运算提升了短路执行的性能，新增了用于子串字典序比较的 `stringCompare` 函数，并修好了一个 bug：类型推导过程中命名 tuple 的元素名没有被正确保留。

➡️ [在 GitHub 上关注 lgbo](https://github.com/lgbo-ustc)

## 25.12 版本 {#release}

![jan20026_image6.png](https://clickhouse.com/uploads/jan20026_image6_a0edc2e602.png)

ClickHouse 25.12 在查询性能上带来了全面改进。我们通过数据跳过索引让 Top-N 查询更快，重新设计了 lazy reading 执行模型，快 75 倍，还带来了更强的 DPsize join 重排算法。

➡️ [阅读版本发布帖](https://clickhouse.com/blog/clickhouse-release-25-12)

> 💡 **译注**：lazy reading 之所以能快 75 倍，关键在于它改变了「读多少」而不是「读多快」。传统执行路径会先把需要的列按 granule 整体解压、再交给上层过滤，即使查询只用得上其中几行；lazy reading 把解压和谓词求值交错起来，一旦某个 granule 里已经凑够所需行数就立刻停手。对于 `ORDER BY ... LIMIT` 这类「只要前 N 条」的查询，这意味着绝大多数 granule 只被碰了个开头，省下的是 IO 和解压 CPU，而不是某一处微优化的累积。

## 零拷贝之路：chDB 如何成为 Pandas DataFrame 上最快的 SQL 引擎 {#chdb}

![jan20026_image7.png](https://clickhouse.com/uploads/jan20026_image7_1d3f81a67a.png)

chDB v4.0 实现了与 Pandas DataFrame 的真正零拷贝集成。它消除了序列化步骤，并在 ClickHouse 与 NumPy 之间实现直接内存共享，原先要跑 30 秒的查询现在不到 1 秒就能完成。

➡️ [阅读博客文章](https://clickhouse.com/blog/chdb-journey-to-zero-copy)

## 小项目视角的 ClickHouse 评测 {#clickhouse_review}

WKRP 把他们的 RuneScape 追踪插件从 TimescaleDB 迁移到了 ClickHouse，效果相当可观。存储占用大幅改善：位置数据从 4.28 GiB 压缩到 592 MiB（减少 87%），XP 追踪数据从 872 MiB 降到 168 MiB（减少 81%）。除了存储，这次迁移还简化了运维——升级现在通过包管理器完成，不需要协调停机窗口。

他们的结论是：「Timescale 表现不错，但 ClickHouse 提供了更好的性能，也让服务运行起来更轻松。」

➡️ [阅读博客文章](https://www.wkrp.xyz/a-small-time-review-of-clickhouse/)

## 用 ClickHouse 解掉那些「不可能」：Advent of Code 2025 {#advent_of_code}

![jan20026_image1.png](https://clickhouse.com/uploads/jan20026_image1_245b4653d7.png)

是的，都一月中旬了我们还在这儿聊圣诞，但 Zach Naimon 那篇「全程用 ClickHouse SQL 解 Advent of Code 2025」的深度长文值得这份迟到的庆祝。

在严格的约束下（只用纯 SQL、使用原始输入、单条查询），Zach 啃下了全部 12 道算法题——这些题通常需要 Python、Rust 或 C++ 才能做。解法展示了 ClickHouse 的多面性：用递归 CTE 做寻路，用 `arrayFold` 实现状态机，用 `intervalLengthSum` 这类专用函数处理几何问题。

这证明了：只要工具选对，「不可能」的问题不过是另一种数据挑战。

➡️ [阅读博客文章](https://clickhouse.com/blog/clickhouse-advent-of-code-2025)

## 七家公司，同一个模式：为什么每个规模化的 ClickHouse 部署都长一个样 {#seven_companies}

Luke Reilly 解释了为什么 Uber、Cloudflare、Instacart、GitLab、Lyft、Microsoft 和 Contentsquare 都在 ClickHouse 之上搭了同样的四层抽象栈：因为它改变了成本曲线。

平台团队通过语义层与查询翻译引擎，把 schema 优化知识一次性吸收下来，从而实现次线性扩张——人数随数据量增长，而不是随用户数增长。

现在 AI 正在成为第五层：ClickHouse.ai 和 MCP server 这类工具在这些语义定义之上又加了一层自然语言接口。

➡️ [阅读博客文章](https://medium.com/@lureilly1/seven-companies-one-pattern-why-every-scaled-clickhouse-deployment-looks-the-same-d2ba68606ad6)

> 💡 **译注**：这里说的「四层」不是 ClickHouse 内部的组件分层，而是组织层面的成本分摊结构：最底下是 ClickHouse 集群本身，往上依次是负责 schema 与索引策略的平台层、把业务语义翻译成 SQL 的语义层、以及只写业务查询的上层用户。关键洞察在于「知识只被吸收一次」——如果没有语义层，每个新分析师都要重新学一遍分区键怎么选、`ORDER BY` 怎么定，那么人力成本会随用户数线性甚至超线性增长，而数据量增长反而是便宜的那一项。这也是为什么它被称作「改变成本曲线」而不是「提升性能」。

## 你的 AI SRE 需要更好的可观测性，而不是更大的模型 {#ai_sre}

![jan20026_image2.png](https://clickhouse.com/uploads/jan20026_image2_f3bbf2f869.png)

结合自己在 Confluent 把可用性从 99.9% 提升到 99.95% 的经验，Manveer Chawla 解释了为什么 AI SRE copilot 应该优先做「调查」而不是「自动修复」。多数 AI SRE 工具失败，是因为它们建在保留期短、丢掉高基数维度、查询又慢的可观测性平台之上。

解法是什么？重新设计可观测性架构。Manveer 给了一套基于 ClickHouse 的参考架构，说明 AI copilot 的效果取决于更好的数据基础，而不是更大的模型。

➡️ [阅读博客文章](https://clickhouse.com/blog/ai-sre-observability-architecture)

## 简化实时数据管道：我们如何用 ClickHouse 替掉 Kafka Streams 上的 Flink {#kafka_streams}

![jan20026_image4.png](https://clickhouse.com/uploads/jan20026_image4_df92d08407.png)

Ashkan Goleh Pour 详细走了一遍如何用 ClickHouse 原生的 Kafka 集成替掉 Apache Flink 来做实时流处理。

这套架构用 ClickHouse 的 Kafka 表引擎直接消费事件，用 Materialized View 做持续的 SQL 变换，用 MergeTree 表持久化状态，从而不再需要外部流处理器。

➡️ [阅读博客文章](https://medium.com/towards-data-engineering/simplifying-real-time-data-pipelines-how-clickhouse-replaced-flink-for-our-kafka-streams-13f6f4e1e097)

> 💡 **译注**：Flink 与「Kafka 引擎 + Materialized View」的差别在于状态放在哪。Flink 把算子状态留在自己的内存/checkpoint 里，你需要额外运维一套作业集群、处理 savepoint 与版本升级；而 ClickHouse 这条路径把状态直接落成 MergeTree 表，变换逻辑就是一条 SQL 定义，重启、扩容、回放都退化成普通的表操作。代价是表达能力——跨事件的复杂窗口、乱序处理、精确一次语义这些 Flink 的强项，需要你按 ClickHouse 的语义自己设计。

## 快讯 {#quick-reads}

* Georgii Baturin 写了一个多篇系列，讲[如何在 ClickHouse 上使用 dbt](https://medium.com/hands-on-dbt-with-clickhouse/hands-on-dbt-with-clickhouse-7-why-tests-matter-and-why-a-green-build-does-not-prove-anything-by-c15f1cb1264d)。
* Shuva Jyoti Kar 演示了[如何构建一个自主 AI agent 系统](https://medium.com/@shuva.jyoti.kar.87/the-speed-of-thought-real-time-analytics-meets-agentic-ai-1864e1ed6165)：用 Model Context Protocol（MCP）把 ClickHouse 和 Google 的 Gemini CLI 连起来。
* Gulled Hayder 展示了[如何在 Linux 上搭好 ClickHouse](https://medium.com/@aagulled/getting-clickhouse-ready-for-web-traffic-analysis-6bec9867e1ee)：用 Python 安装并配置数据库与正确的认证方式，生成 100 万行合成的网络流量数据，再灌进 MergeTree 表做分析。
* ByteBoss [从零搭了一条实时加密货币行情数据管道](https://medium.com/@ByteBosss/building-a-real-time-cryptocurrency-market-data-pipeline-from-scratch-9c81acf3f75b)：连接交易所 WebSocket（Binance/Coinbase），把两边不同的数据格式归一化，经 Kafka/Redpanda 流转，用 ClickHouse materialized view 自动处理，最后在 Grafana dashboard 里可视化实时交易数据。

## 有趣的项目 {#interesting-projects}

* [DoomHouse](https://github.com/arniwesth/DoomHouse) - 一个实验性的「Doom 式」游戏引擎，3D 图形完全用 ClickHouse SQL 渲染。
* [genezhang/clickgraph](https://hub.docker.com/r/genezhang/clickgraph) - 面向 ClickHouse 的无状态、只读图查询引擎，使用 Cypher。
* [clickspectre](https://github.com/ppiankov/clickspectre) - 一个「谱分析」式的 ClickHouse 分析器，追踪哪些表真的被用、被谁用。

## 近期活动 {#upcoming-events}

### 线上培训

* [ClickHouse Admin Workshop](https://clickhouse.com/company/events/202602-amer-clickhouse-admin-workshop) - 2 月 12 日
* [ClickHouse Query Optimization Workshop](https://clickhouse.com/company/events/202602-amer-emea-query-optimization) - 2 月 19 日

**实时分析**

* [Real-time Analytics with ClickHouse: Level 2](https://clickhouse.com/company/events/202601-EMEA-Real-time-Analytics-with-ClickHouse-Level2) - 1 月 21 日
* [Real-time Analytics with ClickHouse: Level 3](https://clickhouse.com/company/events/202601-EMEA-Real-time-Analytics-with-ClickHouse-Level3) - 1 月 28 日

**可观测性**

* [Observability with ClickStack: Level 1](https://clickhouse.com/company/events/202601-APJ-Observability-with-ClickStack-Level1)（APJ 时区）- 1 月 27 日
* [Observability with ClickStack: Level 2](https://clickhouse.com/company/events/202601-APJ-Observability-with-ClickStack-Level2)（APJ 时区）- 1 月 29 日
* [Observability with ClickStack: Level 1](https://clickhouse.com/company/events/202602-AMER-Observability-with-ClickStack-Level1) - 2 月 4 日
* [Observability with ClickStack: Level 2](https://clickhouse.com/company/events/202602-AMER-Observabiity-with-ClickStackLevel2) - 2 月 5 日

### AMER 地区活动

* [Iceberg Meetup in Menlo Park](https://luma.com/abggijbh) - 1 月 21 日
* [Iceberg Meetup in NYC](https://luma.com/ifxnj82q) - 1 月 23 日
* [New York Meetup](https://luma.com/iicnlq41) - 1 月 26 日
* [The True Cost of Speed: What Query Performance Really Costs at Scale](https://clickhouse.com/company/events/webinar-true-cost-of-speed) - 2 月 3 日
* [AI Night SF](https://luma.com/j2ck1sbz) - 2 月 11 日
* [Toronto Meetup](https://www.meetup.com/clickhouse-toronto-user-group/events/312881151/?slug=clickhouse-toronto-user-group&eventId=310164482&isFirstPublish=true) - 2 月 19 日
* [Seattle Meetup](https://luma.com/jsctpwoa) - 2 月 26 日
* [LA Meetup](https://luma.com/wbkqmaqk) - 3 月 6 日

### EMEA 地区活动

* [Data & AI Paris Meetup](https://luma.com/3szhmv9h) - 1 月 22 日
* [The Agentic Data Stack: The Future is Conversational](https://clickhouse.com/company/events/agentic-data-stack-ams)（阿姆斯特丹）- 1 月 27 日
* [ClickHouse Meetup in Paris](https://clickhouse.com/company/events/202601-EMEA-Paris-meetup) - 1 月 28 日
* [Apache Iceberg™ Meetup Belgium: FOSDEM Edition](https://luma.com/yx3lhqu9) - 1 月 30 日
* [FOSDEM Community Dinner Brussels](https://luma.com/czvs584m) - 1 月 31 日
* [ClickHouse Meetup in Barcelona](https://clickhouse.com/company/events/202602-EMEA-Barcelona-meetup) - 2 月 5 日
* [ClickHouse Meetup in London](https://clickhouse.com/company/events/202602-EMEA-London-meetup) - 2 月 10 日
* [ClickHouse Meetup in Tbilisi Georgia](https://www.meetup.com/clickhouse-georgia-meetup-group/events/312852206/) - 2 月 24 日

### APAC 地区活动

* [ClickHouse Singapore Meetup](https://clickhouse.com/company/events/202601-APJ-Singapore-Meetup) - 1 月 27 日
* [Boot Camp: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202601-APJ-Real-time-Analytics-w-ClickHouse) - 1 月 27 日
* [ClickHouse Seoul Meetup](https://clickhouse.com/company/events/202601-apj-seoul-meetup) - 1 月 29 日

### 在 ClickHouse meetup 上演讲

想在 ClickHouse meetup 上演讲？[在这里申请！](https://docs.google.com/forms/d/e/1FAIpQLSdpYbh0k3hmLOQ7JLXrubvEbiIul4TxJDp1AVewXHSdzHcmzA/viewform)

以下是近期开放征稿（CFP）的活动：

* [Iceberg Summit SF](https://sessionize.com/iceberg-summit-2026/) - 4 月 6–8 日
* [AI Council SF](https://aicouncil.com/apply-to-speak) - 5 月 12–14 日
* [Observability Summit Minneapolis](https://sessionize.com/observability-summit-2026) - 5 月 21–22 日
* [Kubecon India Mumbai](https://events.linuxfoundation.org/kubecon-cloudnativecon-india/program/cfp/) - 6 月 18–19 日
* [GrafanaCon Barcelona](https://pretalx.com/grafanacon-2026/cfp) - 4 月 20–22 日
* [We Are Developers Berlin](https://sessionize.com/weare-developers-world-congress-2026-europe) - 7 月 8–10 日

## 总结

- **25.12 的三个卖点分别对应三种查询瓶颈**：数据跳过索引治「扫得太多」，lazy reading 治「读得太早」，DPsize join 重排治「连接顺序选错」。它们叠加起来才构成「全面提速」，单独看任何一项都只是局部收益。
- **chDB 4.0 的零拷贝是这条产品线最关键的一步**：Pandas 用户流失的从来不是功能，而是「导出—导入」这一步的数据搬运成本。去掉序列化之后，ClickHouse 才真正成为 dataframe 计算的执行引擎而不只是一个外部数据库。
- **WKRP 那 87% 的压缩收益值得当作经验值参考**：位置与时间序列这类数据在 ClickHouse 的列式编码下通常能拿到一个数量级的压缩，而 TimescaleDB 的行式存储在同类负载上很难做到——这也是「同一份数据换个引擎」最直观的收益。
- **七家公司同一套四层抽象、以及 Flink 被 Kafka 引擎替掉，指向同一个方向**：复杂度从用户往平台层下沉。前者是组织上的下沉，后者是技术栈上的下沉，评判标准都是「一次投入能否被反复复用」。
- **AI SRE 那条最容易误读**：文章说的是「数据基础不够时，更大的模型救不了你」——保留期短和高基数维度被丢，等于把调查所需的证据提前扔掉了，这不是推理能力的问题。
- 通讯本身是索引而不是正文：lazy reading 的执行模型、chDB 的内存共享机制、Kafka 引擎与 Flink 的语义差异，都值得顺着链接回原始文章读细节。
