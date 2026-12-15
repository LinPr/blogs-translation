# 用 Luzmo 与 ClickHouse 优化面向客户的分析体验

> 原文标题：Optimizing your customer-facing analytics experience with Luzmo and ClickHouse
> 原文链接：https://clickhouse.com/blog/optimizing-your-customer-facing-analytics-experience-with-luzmo-and-clickhouse
> 发布日期：2022-07-11

---

## 核心要点

- 面向客户的分析是双重挑战：既要给最终用户易用、可交互、个性化的体验，又要有一套高性能、免维护的数据架构。
- 嵌入式分析工具是折中点：非技术用户用拖拽 UI 做看板，开发者通过一致的 API 与自有认证体系接入，用户数据不出自己的环境。
- 关系型数据库不适配分析型查询；列式数据库为聚合而生，ClickHouse 因此成为面向客户即席聚合的独立分析层。
- TEIMAS 的平台后端跑 MySQL、分析层用 ClickHouse，已用 Luzmo 提供面向客户的分析三年多；据其 CTO 说法，部分查询 ClickHouse 比 MySQL 快可达 **100 倍**。
- 集成成本很低：Luzmo 侧建看板、服务端签发 SSO token、前端嵌入一段 `<luzmo-dashboard>` 标签即可，不必写任何图表代码。

## 导读

这是一篇 Luzmo 的客座文章，讲的是「SaaS 产品怎么把数据变成用户能直接看的分析」。文章把问题拆成两条并行的工作流——用户体验与数据架构，并给出一个分工明确的答案：可视化与嵌入交给 Luzmo，聚合与即席查询交给 ClickHouse，运维库（MySQL）继续干它擅长的事。文中还带了一个真实客户 TEIMAS 的迁移动机和量化收益。读完之后，你会清楚这套组合的分界线画在哪里，以及为什么「把分析查询压在业务库上」迟早会变成平台的性能瓶颈。

---

我们欢迎 Luzmo 作为客座作者来到我们的博客。继续阅读，看看 Luzmo 如何使用 ClickHouse，让他们的用户能够构建嵌入式、面向客户的分析。

你的软件应用会产生 TB 级的数据。借助这些数据，你的用户可以更快地做出聪明、有把握的决策。但你怎么把这些产品数据全部转成用户看得懂的可视化洞察？

本文讨论如何以 Luzmo 与 ClickHouse 作为构建模块，搭建一套设计良好的现代数据架构，从而在很短时间内构建出有说服力的面向客户的分析。

## 构建面向客户的分析所面临的挑战

在 SaaS 里交付分析是双重挑战，因为你要同时平衡两条工作流：

* 用户体验：你想为最终用户提供易用、可交互、个性化的体验
* 数据架构：你想快速、无痛地构建出一套连贯且高性能的数据架构和量身定制的可视化，而不必投入数周工程时间

通常，你想构建的分析越复杂，开发者维护起来就越难。此外还有数据安全带来的额外复杂性：每个用户只应访问到自己的数据，而不是其他用户的数据。你如何把定制化的洞察扩展到数百甚至数千用户？

[嵌入式分析工具](https://www.luzmo.com/blog/embedded-analytics-tools)正好提供了最佳的折中点。它们把面向非技术用户的易用 UI，与面向开发者的强大且一致的 API 结合起来。你甚至可以把自有认证体系接入看板过滤，让用户数据严格留在自己的环境里。

下面你会看到，如何用 [Luzmo](https://www.luzmo.com) 做可视化、用 ClickHouse 做数据基础设施，搭建一套嵌入式分析方案。

{{< figure src="/images/posts/clickhouse/blog-0726-optimizing-your-customer-facing-analytics-experience-with-luzmo-and-clickhouse/01-flow.svg" caption="嵌入式分析的四段链路：业务应用在服务端签发 SSO token，浏览器里的 Luzmo 嵌入组件带着 token 调 Luzmo API，Luzmo 再用这份用户上下文去查 ClickHouse 里的分析表——认证始终留在你自己的后端。" >}}

## 用 Luzmo 构建嵌入式分析

你的用户想要的是一个有吸引力的[客户分析体验](https://www.luzmo.com/blog/customer-analytics-experience)：

* 个性化报表与看板，一秒钟就呈现出相关洞察
* 可交互探索的看板：让用户过滤、下钻，或在达到某个阈值时收到告警
* 好看且加载快的看板

借助 Luzmo 的[嵌入式分析平台](https://www.luzmo.com/product/embedded-analytics)，你只需一小段代码，就能把上述全部能力注入自己的平台。你一行图表代码都不用写：非技术同事完全可以用 Luzmo 的拖拽式 UI 管理看板的创建。

![Luzmo_1.png](https://clickhouse.com/uploads/Luzmo_1_8b48882836.png)

作为开发者，你更关心的会是 Luzmo 强大的 API。通过使用[嵌入库](https://developer.luzmo.com/#embedding)，你可以把 Luzmo 的分析能力直接接进自己的平台，同时复用你已经在软件里构建好的认证或业务逻辑。这会显著加快你的开发周期，同时让你对分析功能集保留完全控制权。

要跑起来，你只需要在 Luzmo 里创建一个看板，向我们的 API 发一个服务端请求以生成授权 token（或 SSO token），然后把下面这段代码嵌入你的应用。[这篇文章](https://css-tricks.com/embedded-analytics-made-simple-with-cumul-io-integrations)会带你走一遍分步指南！

```
<luzmo-dashboard
  appServer="< Luzmo App server, defaults to https://app.luzmo.com >"
  apiHost="< Luzmo API server, defaults to https://api.luzmo.com >"
  authKey="< SSO authorization key >"
  authToken="< SSO authorization token >"
  dashboardId="< dashboard id you want to embed >"
  dashboardSlug="< instead of dashboardId: a dashboard slug as specified in the Integration. >"
></luzmo-dashboard>
```

下面是嵌入流程的基本示意图：

![Luzmo2.png](https://clickhouse.com/uploads/Luzmo2_26704ae8af.png)

作为开发者，你可以[使用 SSO token](https://academy.luzmo.com/course/bf528f25-2e7b-4544-8255-e08da35a0eb6)为每个用户或用户组设置任意多条附加规则。例如定制看板的样式、根据用户角色显示不同的统计、适配语言或时区等等。所有这些只需几行额外代码。

## 用 ClickHouse 作为嵌入式分析的数据基础设施

任何嵌入式分析方案，只有背后的数据模型足够高性能，才能提供好的体验。

和许多公司一样，你可能已经在用关系型数据库支撑业务运营。关系型数据库的问题在于，它们对分析型查询并不最优。结果是看板加载变慢，让最终用户感到沮丧。

你的数据模型是不是很复杂、有大量 join 或聚合？列式数据库正是为聚合而不是行级查询设计的。对这个用例，ClickHouse 提供了一个高性能、可扩展的数据库方案，用于面向客户的即席聚合与分析。

> 💡 **译注**：行存把一行的所有列放在一起，读「某一行全部字段」很快，但要算「所有行的某一列求和」就得整表扫过去；列存把同一列的值连续排布，聚合时只需读那一列，压缩率还高（同列同类型，重复值多）。这就是为什么把报表查询压在 MySQL 这类行存运维库上，数据一涨就会拖垮整个平台——不是 SQL 写得不好，是存储布局跟访问模式不匹配。真正要解决的是「让分析查询离开业务库」，而不是继续调索引。

[TEIMAS](https://teimas.com/en/)是一家为废弃物管理构建解决方案的软件公司，它用 Luzmo 提供面向客户的分析已经超过 3 年。他们平台的后端跑在 MySQL 上，但随着处理的数据越来越多，他们越发感到需要一个像 ClickHouse 这样的独立分析数据库。

"我们需要直接连到一个分析型数据库，"Teimas 的 CTO Iago Elizechea 说。"不仅是为了提升看板速度，也是为了保障整个平台的性能。"

Elizechea 之所以在他们的架构里开始使用 ClickHouse，是因为它的可获取性。由于是开源的，他们可以轻松把它部署进自己的基础设施。只要架构设计得当，Elizechea 认为 ClickHouse 的性能非常惊人："对某些类型的查询，ClickHouse 比 MySQL 快可达 100 倍。即使数据量巨大，我也能立刻拿到结果。"

## 开始使用 ClickHouse 与 Luzmo

借助 Luzmo 易于部署的可视化能力和 ClickHouse 极快的性能，你可以为客户提供无缝的分析体验，而不用承受笨重部署带来的压力。

如果你想进一步探索，下面是一些资源：
- [Luzmo 免费试用](https://app.luzmo.com/signup)
- [如何在 Luzmo 中连接 ClickHouse](https://academy.luzmo.com/article/ovvkqfo5)
- [关于嵌入的开发者文档](https://developer.luzmo.com/#embedding)
- [如何使用 Luzmo 的拖拽式编辑器](https://academy.luzmo.com/course/a0bf5530-edfb-441e-901b-e1fcb95dfac7)

## 总结

- **分工是这套方案的核心**：MySQL 继续承担事务写入，ClickHouse 单独承接聚合与即席查询，Luzmo 负责可视化与嵌入。三者按访问模式切开，任何一层出问题都不会拖垮另外两层。
- **嵌入的关键在 token 而不是图表**：看板由非技术同事在 Luzmo 里拖拽完成，开发者只需在服务端签发 SSO token，并把用户身份注入过滤条件。数据权限因此仍然掌握在自己后端，不需要把用户表同步给可视化厂商。
- **性能瓶颈往往不在看板工具**：看板慢通常是因为背后的库在做它不擅长的查询。换可视化工具解决不了行存扛聚合的问题，得先把分析负载挪到列式存储。
- **量化收益要看查询形态**：TEIMAS 给出的「部分查询快 100 倍」是特定查询模式下的结果，不是普遍倍率。评估时应拿自己最慢的那批报表查询去实测，而不是套用别人的数字。
- 适用边界：数据量到 TB 级、报表查询以聚合为主、且希望避免为每个客户单独做一套 UI 的 SaaS 产品，最适合这套组合；数据量还小、查询以点查为主的阶段，先加一层分析库反而增加运维成本。
