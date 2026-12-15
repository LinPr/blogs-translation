# Fountain 如何在 ClickHouse Cloud 上重建数据平面，支撑前沿劳动力超级智能 Cue

> 原文标题：How Fountain rebuilt its data plane on ClickHouse Cloud to power Cue, the Frontline Superintelligence
> 原文链接：https://clickhouse.com/blog/fountain-agentic-ai-for-high-volume-hiring
> 发布日期：2026-09-22
> 原文作者：ClickHouse

---

## 核心要点

- Fountain 的智能体 AI 平台 Cue 跑在由 **ClickPipes + ClickHouse Cloud** 构成的实时数据平面上，服务零售、物流、餐饮、医疗、酒店等行业的 hourly 劳动力招聘。
- 从 BigQuery + S3/Iceberg 的多供应商批处理栈迁到 ClickHouse Cloud 后，分析延迟从 **3 小时降到 2 分钟以内**（大多数查询亚秒返回），成本下降约 **66%**。
- Postgres 与 MongoDB 通过 ClickPipes 托管 CDC 直接流入 ClickHouse：**15 个部署、84.8 亿行**（8.48B 行）、**2,000+ 增量物化视图**、1,550 张表、约 **953 GiB** 压缩后数据。
- 原生 **JSON** 类型替代了逐字段 `JSONExtract`，Mongo 的深层嵌套文档可按需点号取值，且内部按列式子结构存储，显著节省 CPU 与内存。
- 把窗口计算搬进增量物化视图（`lagInFrame` + `ASOF JOIN` + `coalesce`），在 8.38 亿行的 transition 表上把单查询内存从 **778 MiB 降到 153 MiB（-80%）**，同类改法普遍省 **60–98%** 内存。
- 安全模型完全落在数据平面：Cue 的服务用户本身无权限，靠时间戳版本化的 RBAC role + 会话变量 + 行策略注入租户约束，LLM **完全不知道**安全模型，注入攻击也拿不到跨租户数据。

## 导读

这篇文章回答的是「当 AI 智能体要在几分钟内对招聘信号做出反应时，数据底座该长什么样」。Fountain 原来的三小时批处理链路横跨三个供应商、两种中间格式，产生了四张账单，而且上千用户并发下查询延迟根本压不进 10 秒。它们把整条链路换成 ClickPipes 托管 CDC 直连 ClickHouse Cloud，让转换在写入瞬间由增量物化视图完成，从此数据路径上没有调度器。读完之后你能拿到的不仅是「快了多少、省了多少」，还包括四个具体手法：原生 JSON 存嵌套文档、用物化视图预计算窗口函数、用 SharedReplacingMergeTree 承接 CDC 去重、以及把权限收在数据库层而不是交给 LLM。

## 摘要

- Fountain 用 ClickPipes 和 ClickHouse Cloud 构建的实时数据平面来运行其面向一线招聘的智能体 AI 平台 Cue。
- 从多供应商的 BigQuery 与 S3/Iceberg 批处理栈迁移到 ClickHouse Cloud 后，分析延迟从三小时降到两分钟以内（大多数查询在一秒内返回），成本降低约 66%。
- Postgres 与 MongoDB 通过 ClickPipes 托管 CDC 直接流入 ClickHouse（15 个部署合计约 84.8 亿行、2,000 多个增量物化视图）。

[Fountain](https://www.fountain.com/) 为一线劳动力构建解决方案——零售、物流、餐饮、医疗和酒店业里的小时工，构成了全球劳动力的主体。自 2014 年以来，Fountain 的平台已处理超过 **9,100 万**份申请和 **1,400 万**次入职，10 款产品服务 75 个以上国家的客户。

作为一家从投递到上岗全流程支撑一线招聘的全球公司，Fountain 是 7×24 运转的，依赖它的公司（以及它们的员工）也是。「一线不打烊，」Fountain 数据平台负责人 Alex Norton 说，「我们的客户在几千个门店里 7×24 地招聘、入职、排班。」

过去 Fountain 依赖三小时一轮的批处理作业。「这根本服务不了我们的客户，他们需要**立刻**做决策，」Alex 说。于是他们构建了 [Cue Frontline Superintelligence](https://www.fountain.com/news/fountain-launches-cue-to-run-frontline-hiring-and-workforce-operations)——支撑一线运营的智能体 AI 平台。有了 Cue，一线招聘经理可以在早上 9:02 看到一个信号，9:05 就做出决策。

> 「一线候选人的半衰期是分钟级，不是小时级。借助 ClickPipes 把刷新周期从三小时降到两分钟以内，这对我们的客户群是真正的变革。」
>
> —— Alex Norton，Fountain 数据平台负责人

在 [Open House SF 2026](https://clickhouse.com/openhouse/san-francisco) 上，Alex 和高级分析工程师 Cecily Storey 讲述了他们如何构建 Cue：从被放弃的多供应商批处理架构，到在 AWS 上用 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 和 [ClickHouse Cloud](https://clickhouse.com/cloud) 搭建的精简系统，以及这套系统如何帮他们做到亚秒级查询、成本降低约三分之二。

## 旧技术栈走到尽头的五个理由

Fountain 原来的分析架构采用传统批处理模型。数据从源数据库（13 个 Postgres 生产库和 4 个 MongoDB 库）经第三方复制供应商进入 S3，落成 Iceberg 和 Parquet，再进 BigQuery 和 ClickHouse（用 [s3 表函数](https://clickhouse.com/docs/sql-reference/table-functions/s3)）做分析。

![](https://clickhouse.com/uploads/fountain_sep2026_image3_aec6a983ad.png)

*Fountain 的旧批处理架构：昂贵、脆弱、对一线需求来说太慢*

「对我们三小时刷新一次的管道来说，这还凑合，」Alex 说，「但即便那样，它也变贵、变脆了。」团队要跨多个供应商和云管理一条管道；MongoDB 一进来，对 Fountain 这个不大的数据团队就成了麻烦。「维护它花了很多时间，而那些时间本可以用来创新，」他说。

Alex 总结了最终迫使重建的五项约束。第一是**新鲜度**：三小时的节奏与「几分钟内就要行动的智能体」根本不兼容。第二是**成本**：一次逻辑上的跳转产生了四张独立账单——复制、S3 存储、仓库摄入、分析计算。「即便只是三小时刷新一次，成本也失控了，」他说。

第三是**复杂度**：三个供应商、两种中间格式，意味着每个接缝处都会发生 schema 漂移。第四是**基数**：100 亿行级别的表和状态转换窗口呈指数膨胀。第五是**并发**：十几个租户、几千名用户打同一套数据平面，Alex 说，「把查询延迟压到 10 秒以下是一场硬仗……压到 1 秒以下是不可能的。」

## 用 ClickPipes 和 ClickHouse Cloud 重建

Alex 把新架构讲得很简单：「我们以 ClickPipes 打头，其他一切都在它之上。」Fountain 没有把复制、对象存储和仓库缝成一条长链，而是用 ClickPipes 托管 CDC 把 Postgres 和 MongoDB 直接流进 ClickHouse Cloud。「一个供应商，每个源库一条连接，零胶水代码。」

![](https://clickhouse.com/uploads/fountain_sep2026_image2_a8a396c9e8.png)

*Fountain 基于 ClickHouse 的新架构：一个供应商、一次跳转、没有调度器*

[原生 JSON](https://clickhouse.com/docs/sql-reference/data-types/newjson) 让 Fountain 无需字符串解析就能处理 MongoDB 的深层嵌套文档；而在旧系统里，Alex 说这一步「成本很高，尤其是在近实时场景下」。[增量物化视图](https://clickhouse.com/docs/materialized-view/incremental-materialized-view) 在 ClickPipes 写入批次的那一刻就完成转换，因此数据路径上没有编排器。行级访问控制则让每个客户的数据在构造上就是隔离的，而不是依赖某个人记得在查询里写过滤条件。

结果就是两条对称的管道——一条给 Postgres，一条给 MongoDB——各自走同样短的路径：源、ClickPipes、物化视图、Cue。旧架构是两次跳转、四张账单、接缝处 schema 漂移；新架构是一个分析平台、一次跳转、没有调度器。

> 「与其维护多个分析平台，用户可以依赖 ClickHouse 作为我们的实时分析平台。我们把成本降了 66%，维护也简单得多。」
>
> —— Alex Norton，Fountain 数据平台负责人

## 深入 Fountain 的新架构

随后 Alex 把话筒交给了 Cecily Storey——Fountain 实时引擎的主力开发者，她逐一讲了数据平面依赖的四项 ClickHouse 能力：ClickPipes、原生 JSON、增量物化视图、基于角色的访问控制。

## ClickPipes

「ClickPipes 是关键，」Cecily 说，「如果要我从 Alex 和我讲的内容里只保留一项能力，那就是 ClickPipes 让我们的实时模型变得简单而可扩展。」

今天，Fountain 运行着 15 个以上 connector，为 2,000 多个增量物化视图供数。在 Postgres 一侧，11 个生产部署持续复制进按 Postgres 主键键控的 [SharedReplacingMergeTree](https://clickhouse.com/docs/cloud/reference/shared-merge-tree) 表。每行都带两列由 ClickPipes 自己打上的标记：`_peerdb_synced_at` 和 `_peerdb_is_deleted`。「没有别的要监控，也没有别的要付费，」Cecily 说，「没有 Iceberg 层，没有 S3 桶。」

MongoDB 源也遵循同样的模式，4 个数据库支撑着 Fountain 的劳动力产品。每个文档落进一个原生 JSON 类型的单列。「ClickPipes 的 Mongo 加上原生 JSON 这个组合，才真正让我们能为 Mongo 源提供近实时能力，」Cecily 说。总计，CDC 层在约 **953 GiB**（压缩后）里存着 **1,550 张表、84.8 亿行**。

## 原生 JSON

在旧的批处理集群上，每个 MongoDB 字段都得从字符串列里用 `JSONExtract` 调用取出来。「这很啰嗦，」Cecily 说，「而且对你要解析的每一行的每一个字段，解析成本都很高。」

ClickHouse 原生的 [JSON 数据类型](https://clickhouse.com/docs/sql-reference/data-types/newjson) 用简单的点号记法替换了这一切。一个字段就是 `doc.companyUuid::String` 或 `doc.homeAddress.city::String`，能按需要伸进文档的任意深度，不需要任何提取函数。「不用每次都写 `JSONExtract` 和 `JSONValue`，这挺爽的，」Cecily 说。

因为它是读时 schema（schema-on-read），新增一个 MongoDB 字段只是对下游 ReplacingMergeTree 做一行 SQL 改动。「没有 DDL，没有 schema registry，」Cecily 说，「我们也不必回填 ClickPipe 本身，因为需要的数据本来就在那一个 doc 字段里。」嵌套数组以 dynamic 值数组的形式到达，可以顺畅地和 ClickHouse 的 [数组函数](https://clickhouse.com/docs/sql-reference/functions/array-functions)（`arrayMap`、`arrayJoin`、`arrayFirst`、`arrayLast`）配合。

最关键的是，ClickHouse 在内部把 JSON 存成列式子结构，而不是每次读取都重新解析字符串。「这在规模上是一个显著的胜利，」Cecily 说，「它在 CPU 和内存消耗上都帮我们省下了大量资源。」

## 增量物化视图

「架构的心脏」是转换发生的方式。CDC 源下游的每个物化视图，都会在 ClickPipes 向原始表写入一个批次的那一刻触发。「就像级联一样，」Cecily 说，「你改动其中一个，它就级联到下一个。」

Fountain 用这种方式在 15 个部署里各跑 100 多个模型，用 dbt 编写，直接构建进 ClickHouse。多数落在 [ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree)（对 transition log 这类不可变记录则用普通 [MergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree)），转换刻意保持浅层，让查询保持快速。「没有 Dagster，没有 Airflow，没有 cron，」Cecily 说，「设好就不用管了。刷新是存储引擎的一个属性。」

![](https://clickhouse.com/uploads/fountain_sep2026_image4_b4ce2d6ae0.png)

*无编排的转换：ClickPipes 向原始 CDC 表写入一个批次，物化视图触发，去重后的行落进 ReplacingMergeTree——全程没有调度器*

这种写入时模型还释放了团队「最大的一次性能胜利」。为了回答一个常见问题（「申请人在某个阶段待了多久？」），他们需要每次状态转换的前一个和后一个时间戳。他们没有在查询时对整表跑窗口函数，而是把这项计算搬进了物化视图，把 ClickHouse 的 [`lagInFrame` 函数](https://clickhouse.com/docs/sql-reference/window-functions/lagInFrame) 与 [`ASOF JOIN`](https://clickhouse.com/docs/sql-reference/statements/select/join#asof-join-usage) 配对。`lagInFrame` 处理当前批次内的记录，`ASOF JOIN` 回溯到已经存储的数据，再用 [`coalesce`](https://clickhouse.com/docs/sql-reference/functions/functions-for-nulls#coalesce) 在批次内有值时取批次内值，否则回退到已存储值。

在 8.38 亿行的 transition 表上于写入时算一次，就把单次查询内存从 **778 MiB** 降到 **153 MiB**，减少 80%。把同样的模式推广到各种查询形态，普遍能省 **60–98%** 内存。「把昂贵的形态搬进你的增量物化视图，」Cecily 这样总结这条经验，「让你的查询保持廉价。」

## 安全与治理

最后一块拼图也许是最新颖的：确保 Cue 的 LLM 永远看不到、也影响不了安全模型。「解这个问题我玩得很开心，」Cecily 说。

按 Cecily 的解释，Cue 的每条分析查询都以一个按部署划分的服务用户身份运行：「我们把它们设计成基本上是空容器，自身没有任何权限。」权限来自一个**时间戳版本化**的 RBAC role，它携带 `SELECT` 授权，以及一组默认值为空的会话变量。Fountain 的后端 MCP 在每条查询开始时，根据「谁在问、他被允许看什么」来设置这些变量，同时每张表上的行策略按租户键过滤。

![](https://clickhouse.com/uploads/fountain_sep2026_image1_634502dda3.png)

*租户安全的分析：Cue 设置按调用方划分的权限变量，服务用户的 role 路由查询，行策略按租户键过滤，而 LLM 全程不知道安全模型*

因此安全完全活在数据平面里，而不是活在模型构造的某个 `WHERE` 子句里。「我们的 LLM 对安全模型零知识，」Cecily 说，「即使有人尝试对我们的智能体做提示注入，他们也无法泄漏跨客户数据，也无法访问他们本不该看到的产品数据，因为控制这一切的变量都在数据库层面，由我们的 MCP 在智能体 LLM 之外完全指定。」

而且这个设计是「安全失败」的。如果权限变量缺失或非法、如果 role 没被应用、如果某张新表没进 RBAC 配置，Cue 看到的是**没有数据**，而不是太多数据。用 Cecily 的话说，「这是一种内在安全的状态行为。」

> 💡 **译注**：这里值得停下来想想「为什么把权限放在数据库层，而不是在 prompt 或应用代码里加一句 where」这个设计选择。把租户过滤交给 LLM 生成 SQL 时，安全边界就变成了「模型每次都记得写对」——而模型不保证确定性，提示注入正是专门攻击这一点。ClickHouse 的做法是把授权下沉成三个在 LLM 视野之外的机制：会话变量由后端 MCP 按调用方身份设置、role 决定可访问哪些对象、行策略在存储层强制过滤。副作用是「失败方向」被设计成拒绝而非放行：变量缺失等于零权限，新表未登记等于查不到，代价是运维上必须保证配置同步，收益是攻击面不再包含「模型是否会写错 SQL」。这也是为什么文章强调 role 是「时间戳版本化」的——权限变更需要可回滚、可审计，而不是就地改写。

## 结果：更快、更便宜、为扩展而建

所有这一切都是为了驱动 Cue——Fountain 的智能体分析与行动层。用 Alex 的话说，「我们从『监控那些汇总了数小时甚至数天前采集信号的仪表盘，然后主动浏览这些仪表盘去找信号』，变成了『把这一切实时化，让 Cue 去识别洞察并采取行动』。」

Cecily 给出了这次转变背后的数字：「我们从三小时变成了远低于两分钟，而现实中，对绝大多数查询来说，实时路径上更接近亚秒级。」

总计，这套系统现在承载 **84.8 亿**行由 ClickPipes 持续复制的 CDC 数据，以及分布在 15 个部署上的 **103 亿**行分析数据，由 **2,000 多个**增量物化视图服务。窗口函数预物化把内存降低了 60–98%。与 Fountain 旧的批处理流程相比，构建在 ClickHouse Cloud 上的新平台运行成本低约 **66%**。

## 把引擎转向内部

为客户构建了 Cue 之后，Alex 说他们现在打算「把这台引擎转向内部，用在 Fountain 自己的团队上」。利用 [ClickHouse 的 remote MCP](https://clickhouse.com/docs/cloud/features/ai-ml/remote-mcp)，公司会把实时语义模型通过 Claude Desktop（打包成一个带 skills 的插件）开放给内部相关方，这样任何 Fountaineer 都能直接查询数据模型，而不必向数据团队提需求。「这对我们的产品团队将是变革性的，让他们与数据的距离前所未有地近，」他说。

最初只是修一条跟不上的管道，如今成了整个公司开始在其上构建的地基。「我们用 ClickHouse 构建的近实时管道，不仅在改变小时工劳动力以及它的管理方式，」Alex 说，「也在改变我们如何构建产品、进一步服务一线工作者。」

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟就能用上 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-2251-get-started-today-sign-up&utm_blogctaid=2251)

---

## 总结

- **延迟是产品能力，不是性能指标**：一线招聘的信号半衰期是分钟级，三小时刷新等于把可决策窗口整个丢掉；从 3 小时到 2 分钟的差距直接决定了 Cue 这种智能体产品能不能成立。
- **省掉中间层比优化中间层更有效**：去掉第三方复制供应商、S3、Iceberg、BigQuery 之后，四张账单变一张、两次跳转变一次、接缝处的 schema 漂移随之消失，总成本降 66%。
- **CDC 的默认搭档是 ReplacingMergeTree**：用 `SharedReplacingMergeTree` 按源库主键承接 CDC，配合 ClickPipes 自带的 `_peerdb_synced_at` / `_peerdb_is_deleted`，去重与软删除不用自己写。
- **嵌套文档用原生 JSON，不要手工解析**：schema-on-read + 点号取值让加字段变成一行 SQL，且内部列式存储使 CPU/内存开销远低于逐行 `JSONExtract`。
- **把昂贵计算前移到写入时**：窗口函数（`lagInFrame` + `ASOF JOIN`）在物化视图里算一次，能换来 60–98% 的查询内存下降；这条经验对任何「每次查询都重算上一行」的负载都适用。
- **授权优先级：数据库 > 应用 > 模型**：让 LLM 生成 `WHERE` 做租户隔离是把安全押在模型行为上；把权限放进 role、会话变量和行策略，才能做到「注入成功也拿不到数据」。
