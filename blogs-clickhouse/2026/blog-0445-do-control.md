# DoControl 如何用 ClickHouse Cloud 与 MCP 交付实时、AI 驱动的 SaaS 安全洞察

> 原文标题：How DoControl delivers real-time, AI-driven SaaS security insights with ClickHouse Cloud and MCP
> 原文链接：https://clickhouse.com/blog/do-control
> 发布日期：2026-01-30
> 原文作者：ClickHouse

---

## 核心要点

- DoControl 用 ClickHouse Cloud 支撑面向 SaaS 安全的实时分析，治理文件访问、权限与第三方应用；客户资产规模达到**数十亿**。
- 原先的分析引擎完全跑在 Postgres 上，接入 Google Drive 等 SaaS 平台的**数千万个资产**后撞到上限：建几十个索引、跑聚合都撑不住，也不再有可用的分析系统。
- 换到 ClickHouse 后**删掉了所有索引**，写入反而比之前更快；哪怕在数千万文件中查单个资产、在数十亿条权限中过滤，也能实时返回。
- 部署横跨 **AWS 与 GCP** 两家云，实例规模从 **100 GB 到数 TB**；ClickHouse Cloud 的多云支持让工作负载能放在最合适的位置。
- 他们把 ClickHouse MCP 接进 AI 安全助手 **Dot**：主 agent 把自然语言问题路由给事件、身份两类子 agent，各自通过 MCP 生成 SQL 并实时返回结果。
- Dot 自行发现了 ClickHouse 内置的 `greatCircleDistance` 函数来解决「不可能旅行」检测，说明 MCP 让 agent 能组合出团队没有预先设计的分析路径。

## 导读

这篇文章是一个 SaaS 安全厂商的迁移记录，回答「当资产规模从百万涨到数十亿，Postgres 还能不能当实时分析引擎」这个问题。DoControl 的答案是不能——不是因为 Postgres 不好，而是因为它的事务型设计在「几十个索引 + 大规模聚合」的组合下走不通。文章讲了三个阶段的取舍：为什么必须把分析负载从 Postgres 拆出去，ClickHouse 在写入与复杂过滤上换来了什么，以及他们如何把这套数据和 AI agent 用 MCP 连起来。对正在考虑「让 agent 直接查数仓」的团队，最后一部分关于索引与实时性的讨论尤其值得读。

---

## 摘要

DoControl 用 ClickHouse Cloud 为 SaaS 安全提供实时分析，治理文件访问、权限与第三方应用。在撞到 Postgres 的上限之后，他们迁移到 ClickHouse Cloud，以获得更快的写入、复杂的过滤与企业规模下的实时查询。他们最近发布了 AI 驱动的安全助手 Dot，用 ClickHouse MCP 把自然语言查询翻译成实时分析工作流。

SaaS 工具的兴起让团队协作前所未有地容易，但它也带来了一类新的安全挑战。敏感文件一次点击就能共享出去；第三方应用在没有监管的情况下泛滥；工作场所的生产力或许因此腾飞，但组织往往完全不知道自己继承了多少风险。

[DoControl](https://www.docontrol.io/) 做的事就是找出并处理这些盲区。公司成立于 2020 年，目标是让现代 SaaS 环境重新可控；这个平台帮助组织治理访问权限、检测错误配置、管理第三方集成，并对 Google Workspace、Microsoft 365、Slack 等工具上的问题自动执行修复。

对很多客户来说，效果是立刻可见的。「当他们终于能准确看清自己暴露面的时候，会有一个『哇』的时刻，」工程总监 Amit Fidler 说。「看到数百万资产与应用上的暴露规模与风险——董事会材料、薪酬数据、竞争情报、离职员工仍保留的访问权等等——他们会很震惊。」

DoControl 让组织能在不牺牲业务生产力的前提下，于数秒内发现、定位并修复这些风险。但随着采用量增长、公司开始接入拥有数十亿资产的《财富》500 强客户，他们遇到了一个新挑战：规模。

我们与 Amit 和 DoControl 团队聊了聊他们如何超出 Postgres 的承载能力、迁移到 [ClickHouse Cloud](https://clickhouse.com/cloud)，以及如何用 [ClickHouse MCP](https://clickhouse.com/blog/integrating-clickhouse-mcp) 在规模上交付 AI 驱动的洞察。

## Postgres 的成长烦恼

最初，DoControl 的分析引擎完全跑在 Postgres 上。对大多数用例它工作得不错，但随着公司扩张、开始从 Google Drive 和其他 SaaS 平台接入数千万个资产，局限很快显现出来。

「Postgres 是个挺好的数据库，」技术负责人 Bar Ifrah 说。「但问题在于，当你要建几十个索引或者跑聚合时，它就是做不到。」

即使建了索引，这个事务型数据库依然难以跟上事件量和查询的复杂度。「这不只是聚合的问题，」Bar 补充道。「一旦开始接入企业级客户，我们就无法以所需的规模和速度写入他们的全部数据。我们根本没有一套好用的分析系统。」

Postgres 继续作为身份信息与按 ID 过滤的系统记录（system of record）保留下来，但它不再适合充当实时分析的地基。团队开始寻找替代方案，最终在 [ClickHouse Cloud](https://clickhouse.com/cloud) 上找到了答案。

「能开始用 ClickHouse 让我们非常兴奋，」Amit 说。「在服务全球最大公司这件事上，它是改变游戏规则的一步，没有任何竞品方案能比。」

## 用 ClickHouse 打造新的分析引擎

对 DoControl 来说，ClickHouse Cloud 的好处立刻就能看到。

「它比 Postgres 快得多，」Bar 说。「把 ClickHouse 加进架构之后，我们可以把所有索引都删掉，写入却比之前快了很多。」

「现在我们能快速接入数千万个文件、实时做复杂分析，」Amit 补充道。「即便是在数千万文件中查询单个资产、在数十亿条权限中做过滤，也都是实时的，这太棒了。」

今天，产品里的每一条分析工作流都由 ClickHouse 驱动。从面向客户的仪表盘到内部调查，那些曾经把 Postgres 逼到极限的查询现在都跑得很顺。无论是应用数据、审计日志还是共享事件，团队都能实时查询，并在产品界面里即时呈现洞察。

「这是我们用之前的数据库做不到的，」Amit 说。

「我们允许客户跑的过滤器非常复杂，」Bar 补充。「ClickHouse 在短时间内处理大量数据的能力，是改变游戏规则的东西。」

DoControl 目前在 AWS 和 GCP 上都运行着 ClickHouse 实例，这套架构同时支撑内部要求和客户需求。ClickHouse Cloud 的多云支持让团队可以把工作负载放在最合理的地方。

两家云上的实例规模从 100 GB 到数 TB 不等，DoControl 由此建起了一层既稳固又足够灵活的实时分析层，既能支撑不断增长的用户群，也为接下来的事打好基础。

> 💡 **译注**：这里「删掉所有索引反而更快」并不矛盾，关键在于两种引擎的取舍方向相反。Postgres 的索引是为**点查与事务**服务的：每多一个索引，写入就要多维护一棵 B-tree，几十个索引下来写入被拖垮。ClickHouse 走的是**列存 + 稀疏主键索引 + 全列扫描**的路子，过滤靠的是扫描时的向量化执行与低基数编码，而不是为每个过滤字段预建索引。所以业务上「过滤条件非常复杂、事先不知道用户会怎么筛」时，列存反而更合适——代价是它不适合频繁的单行更新。

## Agent、AI 与 ClickHouse MCP

在展望未来时，团队有一件事非常确信：下一代用户交互不会发生在传统 UI 里，而会发生在对话里，由 AI agent 充当新的前端。

于是他们做了 [Dot](https://www.docontrol.io/lp/dot)——一个 AI 驱动的安全助手，帮用户调查事件、回答关于其环境的问题。Dot 使用 [ClickHouse MCP](https://clickhouse.com/blog/integrating-clickhouse-mcp)（Model Context Protocol）直接与 ClickHouse 交互：把自然语言问题翻译成 SQL，执行「非常有意思且复杂的聚合」，并实时返回结果。

「它真的打开了一大片用例空间，也改变了我们对数据的思考方式，」Amit 说。「因为一旦你把世界上所有关于 ClickHouse 的知识——这些我们从 AI 那里得到——和你的数据结合起来，你就能做出惊人的东西。」

举一个例子：团队想检测「不可能旅行」事件——在很短的时间窗口内从两个相距很远的地点登录。他们没有自己写定制逻辑，而是让 Dot 自己去解决这个问题。这个 agent 自行发现了 ClickHouse 内置的 [`greatCircleDistance` 函数](https://clickhouse.com/docs/sql-reference/functions/geo/coordinates)——它计算两个坐标之间的距离。这正好说明 ClickHouse MCP 能如何打开通向强大新工作流的大门。

Dot 背后的架构轻量且可扩展。一个 supervisor agent 与 UI 交互，并把查询路由给专门化的子 agent——一个负责事件，一个负责身份。每个 agent 都用 ClickHouse MCP 发起查询并返回结果。

「像 Postgres 那样维护一大堆索引，对 AI 来说不可行，因为你其实不知道用户要跑什么过滤或聚合，光靠猜是不够的，」Bar 解释。「你需要一个像 ClickHouse 这样的实时分析引擎，具备非常快的过滤能力，因为用户不会坐在那儿盯着聊天窗口等十分钟。」

团队现在正在试验多 agent 编排、跨数据库查询，甚至把这套系统通过聊天应用暴露出去。正如 Amit 所说：「我们相信未来大多数用户交互不会发生在应用本身里，而会发生在那些聊天应用里。」

## DoControl 与 ClickHouse 的下一步

随着 AI 用例扩张、客户需求持续增长，DoControl 团队正努力推进他们的基础设施。这包括在 ClickHouse Cloud 上落地[存储计算分离](https://clickhouse.com/docs/guides/separation-storage-compute)，让他们能更灵活地隔离工作负载、支撑大规模写入与查询。「这是我们做过的最好的几步之一，」Amit 说。

往前看，他们的重点放在开放新界面、扩展到支撑更多企业数据，以及深化 AI 能力上。作为一家工程驱动的公司，他们为成为 [ClickHouse MCP server](https://clickhouse.com/blog/integrating-clickhouse-mcp) 这类技术的早期采用者而自豪。

「我们一直在寻找用最先进技术满足业务需求的办法，」DoControl 研发副总裁 Itai Birenshtok 说。「这包括成为最早在生产中使用 ClickHouse MCP 的公司之一。」

团队始终在探索下一步，始终在寻找把前沿基础设施与业务价值结合起来的方式。无论是为客户降低安全风险、接入数十亿事件，还是构建下一代 AI 驱动的助手，DoControl 都全力押注现代实时分析。而 ClickHouse 正是其中的核心。

---

## 想看看 ClickHouse MCP 实际怎么用？

想看看 ClickHouse 在你的数据上如何工作？几分钟内就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-50-want-to-see-clickhouse-mcp-in-action-sign-up&utm_blogctaid=50)

---

## 总结

- **Postgres 作为 system of record 与分析引擎是两种负载**：DoControl 把身份与按 ID 查找留在 Postgres，把分析迁到 ClickHouse——拆开的依据是访问模式，而不是「哪个数据库更强」。
- **迁移的收益点不是「更快的索引」而是「不再需要索引」**：几十个索引在事务库上是写入负担，在列存里由扫描 + 向量化执行替代，于是写入更快、复杂过滤依然实时。
- **多云的动机是部署灵活性**：AWS 与 GCP 双跑、实例从 100 GB 到数 TB，让不同客户与不同工作负载落在最合适的位置。
- **MCP 的价值在于「不必预先设计每种分析」**：Dot 自行发现 `greatCircleDistance` 解决「不可能旅行」检测，说明 agent 能组合出团队没有写死的查询路径；但这依赖底层引擎能对未知过滤条件实时响应。
- **给 agent 当后端，实时性是硬约束**：用户不会在聊天窗口等十分钟，所以「猜不准用户要什么过滤」就不能靠预建索引，只能靠引擎本身的过滤速度。
