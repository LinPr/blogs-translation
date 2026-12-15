# Klaviyo 如何用 192 节点 ClickHouse 集群支撑实时分群与个性化

> 原文标题：How Klaviyo uses a 192-node ClickHouse cluster for real-time segmentation and personalization
> 原文链接：https://clickhouse.com/blog/how-klaviyo-uses-a-192-node-clickhouse-cluster-for-real-time-segmentation-and-personalization
> 发布日期：2025-08-05
> 原文作者：ClickHouse

---

## 核心要点

- Klaviyo 的分群（segmentation）计算从「大客户一次求值超过 1 小时」降到 **1 秒**，代价是一年期的整体重写：**30 个 epic、117 个 feature、821 个 user story**。
- 主分群集群 **192 个节点**，采用**双层分片**：先按 company ID，再按 profile ID；每天处理数十亿次更新、数百亿次分群成员变更，覆盖数百万个分群。
- 约 **60%** 的分群依赖时间窗口过滤（如「3–5 天前打开过邮件」），这类条件要持续重算，是计算成本的大头。
- 关键优化是把属性存成 **EAV 表 + 物化视图**，并把属性名放进排序键，从而在读取时尽可能把过滤条件下推到存储层，只更新受影响的 profile。
- 更新走**两阶段**：轻量查询先算出需要变更的 profile–segment 对，分块送入消息队列，再由并行 worker 消费——重活这一层可以独立扩缩容。
- 架构从 Python 编排 + MySQL + 大型 Cassandra 预聚合计数器，改为「把分群相关数据全部复制进 ClickHouse，一条 SQL 算完」。

## 导读

这是一篇 Open House 用户大会的访谈整理，ClickHouse 解决方案架构师 Jake Vernon 与 Klaviyo 数据平台组首席软件工程师 Patrick McGrath 对谈。文章回答的问题是：营销平台的分群功能为什么在客户规模变大后必然崩掉，以及换成列式分析库之后到底改了什么。结论是——旧架构的瓶颈不在「算得慢」，而在「预聚合」这个前提本身：先把指标算好、再拼条件，意味着为可能永远用不上的指标付算力，改一个条件甚至要重放上万亿条事件。改成「数据全量进 ClickHouse、一条查询现算」之后，重写一年换来 1 秒出分群。读完能拿到的是：192 节点集群的分片方式、时间窗口过滤的成本结构与下推手法，以及从本地部署迁向云时他最关心的几个特性。

---

如果你曾经收到过一条时机恰到好处的短信或邮件，推荐的正是一件你早就看中的商品，你就知道时机与个性化有多重要。对消费品牌来说，这往往是「错过一次机会」和「拿下这一单」之间的差别。

[Klaviyo](https://www.klaviyo.com/) 的诞生就是为了帮品牌从客户数据里榨出更多价值。今天，Glossier、Vans、Dollar Shave Club 以及将近 17 万家公司在用它，通过邮件、短信、移动推送等渠道投递个性化消息。它的 B2C CRM 把营销、服务和数据分析合到一个平台上，帮品牌拉动营收、建立更牢固的客户关系。

分群是 Klaviyo 最强大的功能之一，也是它最大的技术挑战之一。平台每天要接收数十亿条事件和 profile 更新、计算数百亿条分群成员关系，并在新数据持续流入的同时保持所有结果都是新的。这要求查询跑得快、跑得稳，而且是在极大规模上。

作为 Klaviyo 数据平台组的首席软件工程师，Patrick McGrath 的团队负责构建后端服务和查询基础设施，把原始数据变成实时洞察。他们的使命是：把整个技术栈上的数据统一起来并让它可用，这样品牌才能在正确的时机触达正确的客户。「ClickHouse 就是驱动这件事的引擎，」他说。

在 Open House 上，[Patrick 与 ClickHouse 解决方案架构师 Jake Vernon 坐下来聊了聊](https://clickhouse.com/openhouse#video-klaviyo)：分群的价值在哪、Klaviyo 如何用 ClickHouse 重建系统，以及他最想带回团队的几个 ClickHouse 新特性。

（原文此处嵌入了 Open House 访谈视频：[YouTube 视频播放器](https://www.youtube.com/embed/3K8Cz5dWwl0)）

## 从小时级到秒级

实时分群是 Klaviyo 的招牌能力。品牌靠它发现客户行为中的模式、锁定高价值用户、触发及时且相关的营销活动。不管用户是浏览过某件商品、最近刚注册，还是有一阵子没打开邮件了，个性化说到底就是「看到对的数据，然后快速行动」。

「我们的客户希望能识别自己客户群里的趋势，并且和客户做有意义的互动，」Patrick 说。「这里面很大一部分是定向营销：先圈出符合某些条件的用户分群，再针对他们投放。」

Klaviyo 最早的分群引擎用 Python 编排，逻辑散落在多个系统里，包括 MySQL 数据库和一个存储预聚合事件计数器的巨型 Cassandra 集群。但这套架构有致命限制。对大客户来说，一次分群求值可能要跑一个多小时。预聚合意味着指标必须提前算好——哪怕这些指标从来没被用过。而做一次改动，比如加一个新条件，可能要重放超过一万亿条事件。

更糟的是，Patrick 补充说：「我们当时那套方案还非常贵。」

到 2022 年，团队决定求变。他们开始评估替代方案，最终落在 ClickHouse 上。它的[列式设计](https://clickhouse.com/docs/faq/general/columnar-database)、速度、可扩展性和丰富的 SQL 能力，给了他们需要的灵活性。团队里的工程师本来就有使用经验，这让落地容易了不少。「我们知道它快，也知道它能满足我们的场景，」Patrick 说。

接下来是[一次完整的系统重建](https://clickhouse.com/videos/rebuilding-segmentation-with-clickhouse)——历时一年，30 个 epic、117 个 feature、821 个 user story。现在，逻辑不再散落在各个系统里，Klaviyo 把所有与分群相关的数据复制进 ClickHouse，用一条查询算出成员关系。「我们就是执行那条查询，」Patrick 说，「然后一秒就能算出一个分群。」

## 为实时性能做优化

今天，Klaviyo 在极大规模上跑 ClickHouse。他们的主分群集群横跨 192 个节点，采用[双层分片](https://clickhouse.com/docs/engines/table-engines/special/distributed)：先按 company ID，再按 profile ID。每天，它要在数百万个分群上处理数十亿次更新和数百亿次分群成员关系变更。2023 年描述这次系统重建时，Patrick 说公司靠 ClickHouse 省下了「一大笔基础设施开销」。

但他们的工作并没有停在这里。新系统上线后，团队很快转向性能调优，确保它能随着公司成长而扩展。

正如 Patrick 在 [2025 年 1 月波士顿的 ClickHouse meetup](https://clickhouse.com/videos/klaviyo-boston-meetup) 上所讲的，Klaviyo 的很多分群依赖时间条件，比如「3–5 天前打开过邮件」。这类过滤器不仅常见——大约 **60%** 的分群都在用——而且计算上很贵，因为它们必须随时间不断重新求值。

最初，Klaviyo 按固定调度重算分群，不管有没有东西变了。这造成了大量无用功：同一个 profile 可能连着三天被加进同一个分群，白白烧掉算力。

为了解决这个问题，团队重新思考了 trait 数据的存储与查询方式。他们用[物化视图](https://clickhouse.com/docs/materialized-views)建了一张 entity-attribute-value（EAV）表，并把属性名放进排序键。这样一来，只要定位某个条件（例如生日或事件时间戳）相关的数据就很容易，不必扫整个数据集。

「关键的一课是：读数据时尽可能把条件下推，」Patrick 说。这让更新可以被限定在确实受影响的 profile 上。

系统现在分两个阶段运行。一条轻量查询先找出哪些 profile–segment 对需要更新；结果被分块后推进消息队列，再由并行 worker 取走执行更新。这种拆分让 Klaviyo 可以单独扩缩「重活」阶段，即使数据量增长也能保持敏捷。

## Klaviyo 与 ClickHouse 的下一步

虽然 Klaviyo 目前仍在本地运行 ClickHouse，但 Patrick 认为 [ClickHouse Cloud](https://clickhouse.com/cloud) 的架构很有价值。「能用上对象存储是很大的好处，」他说。「计算与存储分离让你可以弹性扩缩计算。你不用自己管 EBS 和虚拟机。这一点真的很妙。」

在 Open House 上，他还谈了对几个 ClickHouse 新特性的看法，其中包括[对更新的原生支持](https://clickhouse.com/blog/highlights-from-open-house-our-first-user-conference#lightweight-updates)——这是一个被要求了很久的功能，简化了「数据插入后还需要修改」的工作负载。他也特别提到了 [ClickPipes 的 Postgres CDC Connector](https://clickhouse.com/cloud/clickpipes/postgres-cdc-connector)，它支持从 Postgres 实时复制到 ClickHouse。「这打开了一整片查询可能性，」Patrick 说。「你可以在 Postgres 里跑事务型查询，然后在 ClickHouse 里跑极快的分析型查询，这解决了很多需求。」

但最能引起共鸣、也最贴近 Patrick 团队在 Klaviyo 所做工作的，也许是 ClickHouse 新的[模型上下文协议（MCP）](https://clickhouse.com/blog/integrating-clickhouse-mcp)。它为 AI agent 工作流而建，帮助 LLM 用自然语言取回并理解 ClickHouse 里的数据，让 agent 可以即时查询和推理。

「这也是 Klaviyo 感兴趣的方向——让我们客户的数据对他们真正有用，让他们看清自己的客户是谁，」他说。「看到两边有这种相似之处挺有意思的。」

借助 ClickHouse，Patrick 和他的团队正在重新定义实时分群能做到什么。随着平台继续支撑更多产品、功能和品牌，他们已经拥有了在规模上持续创新的基础。

想进一步了解 ClickHouse 的新特性、并提升团队数据操作的速度与可扩展性，可以[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。

> 💡 **译注**：把属性名放进排序键是这套优化的关键，原因是 ClickHouse 的 `MergeTree` 按排序键把行切成 granule（默认 8192 行一个），每个 granule 都有 min/max 索引。`WHERE property_name = 'birthday'` 这类等值条件一旦落在排序键前缀上，就能直接跳过绝大多数 granule；如果属性名只是普通列，引擎仍得逐行读该列来判断。代价是排序键前缀的基数越高、写入时的合并成本越大——所以这招适合「条件种类有限、但每个条件要反复查」的 EAV 场景，而不是把所有维度都塞进排序键。

## 总结

- **瓶颈是「预聚合」这个前提，不是单点性能**。旧架构为可能不被使用的指标提前算好结果，改一个条件就要重放上万亿事件；改成数据全量进 ClickHouse、查询时现算，才把改动成本降下来。
- **一套分群查询替代了跨系统拼装**。此前逻辑散在 Python、MySQL 和 Cassandra 的预聚合计数器里，现在分群相关数据全部复制进 ClickHouse，一条 SQL 出结果，1 秒一个分群。
- **双层分片（company ID → profile ID）是租户隔离与查询局部性的折中**。先按公司分片让单个品牌的分群查询只落在一部分分片上，再按 profile ID 保证片内分布均匀。
- **时间窗口过滤器是成本主因**。约 60% 的分群带「N 天前做过什么」这类条件，它们必须持续重算；用 EAV 表 + 属性名入排序键把条件下推到 granule 级，再配合两阶段更新，才避免「同一 profile 连着三天被重复处理」的浪费。
- **适用边界**：EAV + 排序键的方案吃的是「条件可枚举、查询模式稳定」这一前提。如果属性名近乎无限（自由文本 key），排序键前缀会失去选择性，收益随之消失。
- 一句话概括：**把「算好等人来查」换成「来查时现算」，前提是存储层能按条件跳过数据——这正是列式库的主场。**
