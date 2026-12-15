# ClickHouse Cloud Dashboards：追踪一个新功能被采纳的过程

> 原文标题：ClickHouse Cloud Dashboards: Tracking the adoption of a new feature
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-dashboards-tracking-the-adoption-of-a-new-feature
> 发布日期：2025-06-18
> 原文作者：Mihir Gokhale

---

## 核心要点

- ClickHouse Cloud Dashboards 正式 GA：去年 12 月 beta，经过 6 个月反馈迭代，补齐了共享等能力。
- 上线动机很具体——SQL Console 要求用户必须写 SQL 才能看数据，非技术角色被挡在门外；内部此前只能靠自建 Superset 顶替。
- 埋点方案只有两张表：全部前端事件写进单表 `forensics_v2`，组织维度信息另存一表，查询时 join，**唯一一次 ETL 就是把前端日志导进 ClickHouse**。
- 规模数据：追踪查询扫描 **1.44 亿行 < 1.5 秒**；统计「建过 dashboard 的用户数」单条查询读了 **189.9 亿行（254.48 GB）**、耗时 3.748 秒。
- beta 期间浮现三类主用例：简单可视化、基于 system 表的监控面板、面向日志/事件的产品分析；后续路线是更强可视化、AI 分析助手、可嵌入/公开面板。

## 导读

这是一篇「用自家功能分析自家功能」的案例：ClickHouse Cloud Dashboards 从 beta 走到 GA，团队把产品埋点直接写进 ClickHouse，再用 Dashboards 画出来，看谁在建面板、谁在看面板、谁在跑查询。文章的价值有两层——想知道 Dashboards 能干什么的读者可以看功能与三类典型用例；关心「产品分析该怎么做」的读者可以看它的成本结构：一个宽事件表 + 一个组织维度表，不建聚合层，每次打开看板都现算。读完你会明白为什么在 ClickHouse 上，"不预聚合"反而是可行的默认选择。

---

ClickHouse Cloud Dashboards 现已正式可用（Generally Available）。去年 12 月，我们在 ClickHouse Cloud 控制台里[宣布了 Dashboards 的 beta 版本](https://clickhouse.com/blog/reinvent-2024-product-announcements#dashboards-beta)——这个功能让用户可以创建可视化看板、汇集洞察，并把保存的查询所生成的可视化分享出去。发布之后的六个月里，我们一直在积极收集用户反馈、分析功能采纳情况，并陆续交付了共享等新能力。

在这篇博客里，我会分享我们是如何用自家的 dashboards 功能去追踪这个功能的采纳情况，并勾画我们对 ClickHouse Cloud Dashboards 未来的设想。

## 我们解决的问题

ClickHouse 是卓越的分析型数据库，而 ClickHouse Cloud 提供了部署它的最佳方式。虽然 ClickHouse Cloud 控制台多年来一直提供 [SQL console](https://clickhouse.com/docs/integrations/sql-clients/sql-console)，但它有一个显著的局限：用户必须编写并执行 SQL 查询才能访问自己的数据。

这给组织内部的广泛使用造成了障碍。在 ClickHouse 内部，我们把 ClickHouse Cloud 当作数据仓库，但很多团队成员——尤其是非技术角色——不想写 SQL，甚至不想看到 SQL 代码，只想看数据。为了解决这个问题，我们在自己的 ClickHouse Cloud 服务上部署了 [Superset](https://superset.apache.org/)，并为团队制作看板。

核心问题很清楚：很多用户不习惯写 SQL，他们期待的是基于看板的数据访问方式。此外，我们的 SQL console 无法把多个查询的结果并排查看。

## Dashboards 是怎么工作的

从根基上说，dashboard 是 `SELECT` 查询的可视化呈现——我们的 dashboards 功能就是围绕这一原则设计的。要[创建 dashboard](https://clickhouse.com/docs/cloud/manage/dashboards#create-a-dashboard)，用户只需从表里 `SELECT` 数据并保存该查询。通过 Dashboards，用户可以选择已保存的查询（或写新查询），并基于这些查询创建可视化。

![ClickHouse Cloud 中的一个 dashboard](https://cms.clickhouse-dev.com:1337/uploads/dashboard_screen_61497407be.png)

*一个由 "Events over time" 查询驱动的 dashboard。*

Dashboards 依赖 [Vizhouse](https://github.com/ClickHouse/viz-house)——这是支撑所有 ClickHouse Cloud 前端应用的图表库。Vizhouse 支持多种可视化类型，包括表格、柱状图、折线图、饼图等。我们还加了间隔条（spacer bar）和文本框之类的辅助元素，帮用户组织与注释自己的看板。

借助 ClickHouse 的查询参数（Query Parameters），dashboard 可以做成可交互的。另外，在大量用户要求之后，我们引入了三档权限级别，让 dashboard 创建者可以把成果分享给只有查看权限的用户。

## 追踪发布与采纳

发布 Dashboards 时，我们优先保证了细致的遥测，以便理解用户行为。而我们只用两张表就做到了。

我们用 ClickHouse 存储前端日志，捕捉点击、查询执行、dashboard 创建、可视化创建等等。所有事件都存在一张名为 `forensics_v2` 的 ClickHouse 表里：

```sql
CREATE TABLE forensics_v2
(
    `created_at` DateTime('UTC') DEFAULT now(),
    `environment` LowCardinality(String),
    `session_id` Nullable(String),
    `request_id` Nullable(String),
    `server_ip` Nullable(IPv4),
    `org_id` Nullable(UUID),
    `user_id` Nullable(String),
    `namespace` Nullable(String),
    `component` Nullable(String),
    `event` String,
    `interaction` LowCardinality(String),
    `payload` Nullable(String),
    `message` Nullable(String)
)
ORDER BY created_at;
```

另一张表存放每个组织的用户画像信息（demographic），我们在查询时把它 join 到事件表上，从而补充客户名称、用户队列（cohort）等属性。这次功能发布的产品分析，主要就靠这两张表。

分析规模本身就体现了 ClickHouse 的能力。我们的查询追踪看板，其查询在**不到 1.5 秒**内扫描 **1.44 亿行**。整个流程唯一需要的 ETL 是把前端日志导入 ClickHouse——之后再没有别的处理，所有加工都由每次打开看板时执行的简单 `SELECT` 查询完成。

```sql
SELECT uniq(user_id)
FROM forensics_v2
WHERE namespace = 'dashboards'
AND component = 'general'
AND event = 'createDashboard';
```

*用于计算创建过 dashboard 的用户总数的查询：`Read: 18,992,795,602 rows (254.48 GB); Elapsed: 3.748s.`*

我们确定了几个要追踪的关键绩效指标（KPI），包括创建 dashboard 的用户数、浏览 dashboard 的用户数，以及查询执行次数。我们用 SQL 定义这些 KPI 并保存为查询，以此支撑我们的数据模型。

{{< figure src="/images/posts/clickhouse/blog-0232-clickhouse-cloud-dashboards-tracking-the-adoption-of-a-new-feature/01-flow.svg" caption="采纳分析的链路：前端事件写入单表 forensics_v2，查询时 join 组织属性表做富化，KPI 由保存的 SELECT 在每次打开看板时现算，最后用 Dashboards 本身呈现。" >}}

查询就位之后，我创建了一个 dashboard 来可视化这些 KPI，并识别出最活跃的 dashboard 用户。这些数据帮我们排定路线图优先级，也让我们能主动联系重度用户、收集有针对性的反馈。

## 常见用例

在六个月的 beta 期间，浮现出三类主要用例：

- **简单可视化**：dashboard 让用户能创建直观的数据视图，通常只有一两个可视化。用户发现 dashboard 比在 SQL console 里跑查询更方便地访问数据。

- **监控**：ClickHouse 的 system 表本身就是强大的监控工具。很多用户针对这些 system 表写查询，为自己的 ClickHouse 服务[构建监控看板](https://clickhouse.com/blog/essential-monitoring-queries-creating-a-dashboard-in-clickHouse-cloud)，作为既有监控工具的补充。

![基于 system 表的监控看板](https://cms.clickhouse-dev.com:1337/uploads/dashboard_gif_24b25599e2.gif)

- **功能使用分析**：与我们自己的采纳分析类似，很多用户把 Dashboards 用在日志与事件数据的产品分析上。那些习惯写 SQL 的用户发现，用它可以更容易地把洞察分享给不熟悉 SQL 的同事。

## 未来路线图

展望未来，我们的 dashboard 路线图聚焦三个方向：

- **更强的可视化**：我们在改进 dashboard 的核心体验，增加维度（dimensions）之类的可视化选项，并扩展图表类型。

- **AI 集成**：考虑到 AI 在 SQL 上的能力，以及目前已经可以把 MCP 与 ClickHouse 配合使用，我们计划集成一个智能的「业务分析师」能力，能在 SQL console 里创建并分析 dashboard。

- **可嵌入 / 公开 dashboard**：我们正在开发让用户把 dashboard 直接嵌入自家应用的功能。

> 💡 **译注**：为什么「只有两张表、不建聚合层」在这里行得通？传统产品分析（如用 Postgres 或数仓分层的方案）必须预先做日粒度聚合表，否则每次看板刷新都要扫几亿行，界面转不动。ClickHouse 的列式存储 + 稀疏主键索引让「全表扫描 + 现场聚合」在秒级完成，于是可以省掉整条聚合与回填链路——代价转移到了查询时刻，换来的是**新指标随时可加、不用改管道也不用回填历史**。这也是为什么作者特意强调了那串 `Read: 18,992,795,602 rows (254.48 GB); Elapsed: 3.748s`：它证明「不预聚合」在这里不是偷懒，而是被性能允许的架构选择。反过来，如果你把它搬到行式数据库上，同样的做法会立刻变成事故。

## 总结

- **Dashboards 补齐的是「不写 SQL 也能看数据」这一段路**。此前团队只能在 ClickHouse Cloud 上自建 Superset，现在同一件事在控制台内完成，还支持多查询结果并排查看——这正是 SQL console 的老短板。
- **产品埋点的最小可用方案是「一张宽事件表 + 一张维度表」**。`forensics_v2` 用 `LowCardinality` 压低枚举列成本，`ORDER BY created_at` 让时间范围查询走索引，组织信息靠 join 在查询时补——没有中间层。
- **性能数据说明方案可扩展**：1.44 亿行 1.5 秒内出结果；单条去重计数扫 254 GB 用 3.7 秒。真要做高频看板，可以把这类重查询物化成表或用物化视图，但现阶段没必要。
- **三类用例决定了产品走向**：简单可视化（入门）、system 表监控（ClickHouse 用户的刚需）、日志/事件的产品分析（把 SQL 能力转成团队共享的洞察）。MCP 与 AI 分析助手的方向，本质上是把"会写 SQL 的人"这一稀缺资源进一步放大。
- 适用边界：dashboard 的根基是保存下来的 `SELECT`，所以数据新鲜度等于查询执行时刻的数据状态，没有额外缓存层；对延迟极敏感或并发极高的场景，需要自行控制查询成本。
