# Picnic 如何用 ClickHouse 支撑 20 多个履约中心、100 万家「独立店铺」的实时分析

> 原文标题：How Picnic uses ClickHouse for real-time analytics across 20+ fulfillment centers and 1 million unique stores
> 原文链接：https://clickhouse.com/blog/picnic-real-time-analytics
> 发布日期：2026-05-14

---

## 核心要点

- Picnic 用 ClickHouse Cloud 支撑 **20 多个**高度自动化履约中心与数百万条独立购物旅程的实时分析，此前跑在 TimescaleDB 上。
- 平台名为 RTI（real-time insights），链路是：Java 服务、移动端点击流与缓慢变化的维度数据 → RabbitMQ / Kafka / 偶发 HTTP → 自研 Java 摄入服务 → ClickHouse → Grafana。
- 所有事件**一律先过一个物化视图**再落到下游表；复杂聚合用 refreshable materialized view，原始 payload 因早于 `JSON` 类型仍以字符串存储。
- 数据模型即代码：分析师用 dbt 定义模型、走 GitHub PR，自动检查校验 schema、业务规则与下游依赖，Slack 通知闭环——采用率因此与「要不要找工程师」解耦。
- 迁移两年后数据量与 dbt 模型数同步陡增；GDPR 的行级权限用 `getClientHTTPHeader` + Grafana 的 Keycloak 集成 + row policy 拼出来。
- 下一步：用 RabbitMQ / Kafka 表引擎 + 物化视图把 ClickHouse 变成流处理器，以及用 ClickHouse MCP server + Claude Code 辅助 dbt 建模。

## 导读

这是一篇来自阿姆斯特丹 Open House Roadshow 的客户分享：Picnic 的软件工程师 Max Sumrall 讲他们如何用 ClickHouse 支撑一张「百万家微型超市」式的供应链。它回答的问题很具体——当 20 多个仓库各有各的布局、商品结构和排班，而每个订单又承诺 20 分钟送达窗口时，实时分析平台该怎么建，才能让仓库团队自己定义看板而不必排队等工程师。文中的架构并不复杂（事件溯源 → 消息队列 → 摄入服务 → ClickHouse → Grafana），真正值得抄的是「数据模型即代码」和「先过物化视图」这两个决定：前者把采用率从工程能力里解耦出来，后者把解析成本挪到写入侧。读者能从中拿到一套可直接对照的自助式实时分析骨架，以及从 TimescaleDB 迁移时该盯住什么。

---

## 摘要

Picnic 用 ClickHouse Cloud 支撑 20 多个高度自动化的履约中心与数百万条独立购物旅程上的实时分析。他们从 TimescaleDB 迁移而来，降低了运维复杂度，并通过自助式 dbt 模型与基于 SQL 的仪表盘实现了广泛采用。今天，这个平台支撑着数千个 Grafana 视图、持续的事件摄入，以及仓库分析与应用分析两侧快速增长的 dbt 模型。

如果你最近去过荷兰、德国或法国，大概见过 [Picnic](https://picnic.app/) 的小电动车穿梭在街区里。这家公司自称「线上百货全能店」，但实际上它的运作方式更像一百万家微型超市——每位顾客一家。

正如软件工程师 Max Sumrall 所解释的，人们不会一年来一次 Picnic 买台新笔记本或电视。他们每周都来，往往只花几分钟，下单那一刻正好匹配自己生活的纸尿裤、蔬菜、零食和点心的精确组合。「有人可能只想订纯素食品，也可能有人特别爱汉堡，」他说。「你得为每个人单独定制这套电商体验。」

这不只是要解析海量顾客数据，整个体验还跑在一条编排紧密的供应链上。Picnic 是一个完全一体化的运营体，配有高度自动化的履约中心，每个中心都有数公里长的传送带和负责拣货的机械臂，更不用说一支 5000 多辆车的车队承担最后一公里。而且他们不是只说「我们下午到」。正如 Max 所说：「我们承诺的是一个具体的 20 分钟送达窗口。为了保证准时到达，有大量数据要跟踪。」

在我们阿姆斯特丹的 Open House Roadshow 上，Max 完整讲了一遍 Picnic 如何在 20 多个履约中心之间协调这一切信息，以及他们如何用 [ClickHouse Cloud](https://clickhouse.com/cloud) 支撑一个让整条运营链路按计划运行的实时分析平台。

## 为什么实时性对 Picnic 至关重要

Picnic 的履约中心是各自独立的生态：布局、商品组合、人员结构、甚至各种古怪的本地习惯都不一样。但有一点它们共享——*压力*。订单必须足够快地完成拣货、打包、装车和发运，才能落进那些指定的送达窗口。仓库现场永远不缺问题：我们准点还是落后了？哪些商品有货？哪些缺货？谁在哪个区域干活？哪些订单正在进行，哪些现在就需要人管？

「所有人都在为把订单履约出去而工作，」Max 说。「我们需要实时分析来确保这个过程准点发生。」

对 Picnic 来说，主要挑战是规模与差异性。从乌得勒支到奥伯豪森，每个仓库都有自己的要求，尤其在数据方面。「要让每个仓库跑起来都需要大量定制，」Max 说。「让一支工程团队为每一个仓库做定制方案是不可持续的。因为我们不在仓库现场，我们并不确切知道他们需要什么。」

于是 Max 和团队建了一个自助平台，提供供应链运营的实时信息。他们称之为实时洞察（real-time insights，RTI）平台——一个从业务各处摄入运营事件、把它们变成指标和看板的系统，仓库团队无需开发者支持即可使用。

分析师和现场团队可以自己定义需要的视图，追踪的内容从「对比预测订单量的完成进度」到「冷藏区与常温区的分区级表现」。这些看板给团队逐班次的即时反馈：是超前还是落后，接下来该盯什么。

## Picnic 基于 ClickHouse 的架构

RTI 平台的架构「算不上什么火箭科学」，Max 说。即便如此，它给了 Picnic 一个可扩展、可靠的基础，把持续不断的事件流转成覆盖整个履约网络的实时洞察。

![Picnic 实时数据管道](https://clickhouse.com/uploads/Picnic_User_Story_Issue_1220_2_56adc0da5a.jpg)

*Picnic 的实时数据管道：事件在 ClickHouse 中处理，在 Grafana 中可视化。*

{{< figure src="/images/posts/clickhouse/blog-0746-picnic-real-time-analytics/01-flow.svg" caption="Picnic RTI 平台的数据流：运营事件经 RabbitMQ / Kafka 汇聚，由自研 Java 摄入服务统一落表，在 ClickHouse 内先过物化视图完成解析与聚合，最后经 SQL 供 Grafana 自助看板消费。" >}}

链路从事件溯源层开始。这一层包括发出运营事件的 Java 后端服务、发送点击流的移动应用，以及跟踪商品组合、车辆信息、仓库布局等内容的缓慢变化维度数据。

接下来是传输层，基于 RabbitMQ 与 Apache Kafka 构建，偶尔在那就是最简单的做法时用直接 HTTP 调用。Picnic 没有把每个应用都直连 ClickHouse，而是跑了一个专门的 Java 摄入服务（Max 称它「本质上是我们自己的 [ClickPipes](https://clickhouse.com/cloud/clickpipes)」，并补充「也许哪天我们会换掉」），它知道如何从每个队列、topic 或端点读取，并把数据一致地落到 ClickHouse。

数据进入 ClickHouse 后，由事件处理层完成原始事件的转换与聚合。正如 Max 所解释的，[物化视图](https://clickhouse.com/docs/materialized-views) 起到「数据库触发器」的作用——数据落到源表，视图立刻把一份解析好、可直接查询的版本插入下游表。「每个事件一定先经过一个 [物化视图](https://clickhouse.com/docs/materialized-views)，」他说。因为这套系统早于 ClickHouse 的 [JSON 数据类型](https://clickhouse.com/docs/sql-reference/data-types/newjson)，原始 payload 目前仍以字符串存储。更复杂的转换与聚合，Picnic 用 [refreshable materialized view](https://clickhouse.com/docs/materialized-view/refreshable-materialized-view)。

> 💡 **译注**：把物化视图当「触发器」用，是 ClickHouse 里最常见也最容易被误解的架构选择，原因在于 ClickHouse 的物化视图本质上是一个**插入触发器**：源表每写入一个 block，视图就对这批数据跑一次 `SELECT` 并写入目标表，查询时并不会「顺便」重算。这样做的收益是把解析、字段提取、类型转换的成本摊到写入路径上，查询侧拿到的已经是扁平、可索引的列，Grafana 面板不必每次在 JSON 字符串上做正则。代价是视图只看得到「新写入的 block」，历史数据不会自动回填——这也解释了 Picnic 为什么还需要 refreshable materialized view，以及为什么能在需要时从 Kafka 的保留期重放整条管线。

ClickHouse 同时充当服务层，针对不同任务选用不同的[表引擎](https://clickhouse.com/docs/engines/table-engines)。考虑到团队对 Postgres 和 Snowflake 的熟悉程度，他们很快就上手了。「ClickHouse 是用 SQL 写的，分析师上手真的很容易，」Max 说。「它非常适合实验性场景，适合人们临时试新查询，同时也撑得住我们所有已经上线、对运营至关重要的用例。」

再往上是可视化层。Grafana 直连 ClickHouse，团队用 SQL 建面板。「我们用 Grafana 做运营看板，盯着正在发生什么，」Max 说。「它相当能干，[和 ClickHouse 的集成](https://clickhouse.com/docs/observability/grafana)也很好用。」

为了让平台保持自助，Picnic 把所有数据模型都当作代码。分析师在 dbt 里定义新模型，通过 GitHub pull request 提交，自动检查校验 schema、业务规则和下游依赖。「我们想要的是业务分析师自己能用的东西，而不是必须由工程师维护的东西，」Max 说。他还补充，[dbt 与 ClickHouse](https://clickhouse.com/docs/integrations/dbt)「配合得非常好」，这让团队可以重新部署模型，甚至在需要时从 Kafka 的保留数据重放整条管线。Slack 通知补上最后一环，在模型部署完成或出现数据质量问题时提醒分析师。

## ClickHouse 的优势

Picnic 的 RTI 平台其实并不是从 ClickHouse 起步的。第一版跑在 TimescaleDB 上，Max 称它「很快，查询性能很好」。但他说：「它的启动非常复杂，作为平台用起来也很难，因为你得有很多专业经验。」

ClickHouse 提供了他们需要的那种组合：性能、成本效率与可用性。用 Max 的话说：「ClickHouse 非常容易运维。它非常划算，比如 TTL 这类东西。用 ClickHouse Cloud 扩缩容真的很简单。我们对它非常满意。」

两年前围绕 ClickHouse 重建之后，采用率飙升。「它基本上把采用率从『需要开发者支持』里解放了出来，」Max 说。「你从我们存在 ClickHouse 里的数据量对比 Timescale 就能看出来，一换过去就起飞了。」

![Picnic 的 dbt 模型数量增长](https://clickhouse.com/uploads/Picnic_User_Story_Issue_1220_5730066c08.jpg)

*在采用 ClickHouse 做实时分析后，Picnic 的 dbt 模型数量急剧加速增长。*

![ClickHouse 释放了 dbt 模型的快速增长](https://clickhouse.com/uploads/Picnic_User_Story_Issue_1220_1_edea0aa714.jpg)

*ClickHouse 释放了仓库分析与应用分析两类负载上 dbt 模型的快速增长。*

ClickHouse 的灵活性也被证明是一项优势。比如当 Picnic 需要细粒度访问控制来满足 GDPR 时，团队把 [getClientHTTPHeader 函数](https://clickhouse.com/docs/sql-reference/functions/other-functions#getclienthttpheader) 与 Grafana 的 Keycloak 集成、以及 ClickHouse 的[行级策略（row policy）](https://clickhouse.com/docs/sql-reference/statements/create/row-policy)组合起来用。用户身份通过 HTTP header 流入；[字典](https://clickhouse.com/docs/sql-reference/dictionaries)与策略把它翻译成表级和行级权限。这是个不太常见的模式，但 ClickHouse 恰好已经具备支持它的各个部件。

> 💡 **译注**：这个模式之所以成立，关键在于「谁在向 ClickHouse 发查询」这件事被显式化了。Grafana 通过 Keycloak 完成登录后，会把用户身份作为 HTTP header 转发，`getClientHTTPHeader` 于是在 SQL 里就能读到「当前是谁」；再配合一个把身份映射到仓库、区域等维度的字典，行级策略就能表达「乌得勒支的班组长只看得到乌得勒支」。换作只有静态账号的数据库，这种「同一条查询、不同人看到不同行」就只能靠应用层拆查询来实现——而拆查询意味着每条看板 SQL 都得复制一份权限逻辑。

「ClickHouse 有意思的地方在于，这些年他们攒了很多零碎的小东西，」Max 说。「当你需要某个功能时，去 GitHub 的 pull request 和 issue 里搜一搜，就会看到 Alexey 和其他工程师十年前的一长串讨论，然后你发现：『哦，原来有工具能做这个。』」

## Picnic 实时平台的下一步

今天 ClickHouse 负责摄入与聚合事件；明天它可能还要做流处理器。Picnic 团队目前正在试验把 [RabbitMQ](https://clickhouse.com/docs/engines/table-engines/integrations/rabbitmq) 与 [Kafka 表引擎](https://clickhouse.com/docs/engines/table-engines/integrations/kafka)接上[物化视图](https://clickhouse.com/docs/materialized-views)，由视图转换事件，并把输出写回下游的 Kafka topic。在那个模型里，ClickHouse 既是分析平台的大脑，也是事件驱动工作流中的活跃参与者。「如果这事跑成了，我们可能得向 ClickHouse 团队提些需求，」Max 笑着说。

团队也在探索 AI 如何在 Picnic 的工作流里支持开发者和分析师。一个新实验把 dbt 丰富的元数据（模型、依赖、示例等）与 ClickHouse 数据结合起来，用的是 [ClickHouse MCP server](https://clickhouse.com/blog/integrating-clickhouse-mcp) 和一个由 Claude Code 驱动的 GitHub action。正如 Max 所解释的：「你可以把所有 dbt 模型的上下文交给 AI，看它能不能帮你生成新模型、校验你想建的模型，或者为查询给出建议答案。」

他说，这些新举措是 Picnic 已经建成的东西的「自然延伸」：一个强大的实时分析平台，让 20 多个履约中心的运营顺畅运转，而 ClickHouse 处在它的核心。

---

## 准备好扩展团队的数据运维了吗？

想看看 ClickHouse 在你的数据上表现如何？几分钟就能在 ClickHouse Cloud 上开始，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-590-ready-to-scale-your-team-s-data-operations-sign-up&utm_blogctaid=590)

---

## 总结

- **这个案例的价值在组织层面，不在引擎特性。**Picnic 的架构（消息队列 + 摄入服务 + 物化视图 + Grafana）几乎没有任何「黑科技」，真正让 20 多个仓库都用起来的是「数据模型即代码」：分析师走 dbt + PR + 自动校验，采用率就与工程排期解耦了。
- **物化视图是插入触发器，不是查询缓存。**每个事件先进物化视图、再落下游表，等于把解析成本前置到写入侧；代价是历史数据不会自动回填，必须靠 refreshable materialized view 或从 Kafka 重放来补。
- **改动成本最低的做法是「不提前用新特性」。**因为系统早于 `JSON` 类型，payload 一直以字符串存储；这是一个技术债，但它让团队在引擎能力成熟前不必阻塞业务——迁移时可以把这类取舍写进设计文档，而不是当成疏漏。
- **权限可以下沉到数据库。**`getClientHTTPHeader` 读身份、字典做映射、row policy 做过滤，三者拼出「同一条 SQL、不同人看到不同行」，比在应用层复制权限逻辑更不容易漏。
- **选型时「好运维」比「跑分快」更值钱。**Max 对 TimescaleDB 的评价是「快，但启动复杂、当平台用很难」；换到 ClickHouse 后他强调的是 TTL、Cloud 扩缩容和上手成本。对一支要为几十个仓库供数的团队来说，这些才是采用率的分水岭。
- 一句话概括：Picnic 建的不是一个更快的数据库查询层，而是一个「仓库团队自己能改」的实时数据产品——ClickHouse 只是让它跑得动。
