# 如何用 Grafana 和 BigQuery 的 cohort 表可视化业务表现

> 原文标题：How to visualize your business performance with cohort tables using Grafana and BigQuery
> 原文链接：https://grafana.com/blog/how-to-visualize-your-business-performance-with-cohort-tables-using-grafana-and-bigquery/
> 发布日期：2021-07-17

---

## 核心要点

- Grafana 能看的不只是系统指标：面向业务的数据源已覆盖 Salesforce、SAP HANA、Oracle（三者仅 Enterprise 版）、SQLite、MySQL、PostgreSQL、Google Sheets、Google BigQuery。
- Grafana 团队自己判断业务健康度的入口就是 BigQuery，再用 Grafana 面板做可视化；文中给的例子是「我们是否在把 Grafana Cloud 做得越来越好」。
- cohort 表 = 把同一时间段内具有共同特征的用户分到一组，再横向看每组随时间的行为变化，因此能回答「新用户组的体验有没有变好」这类问题，而总量指标答不了。
- 采集链路是：博客前端埋点脚本 → RudderStack（带匿名 `anonymousId`）→ BigQuery 表 → Grafana 的 BigQuery 插件用自定义 SQL 查询。
- 落地只需两步配置：面板可视化类型从 Time series 改成 Table，然后用 Thresholds + 单元格显示模式 `Color background (gradient)` 上色；阈值用绝对小数（0.0–1.0）表示百分比。
- 实例数据：2021 年 6 月 5 日那一周首次访问 Grafana 博客的用户，超过 2/3 会回访，其中 22% 回访超过 5 次——那一周恰好是 GrafanaCONline 2021 开幕。

## 导读

这篇文章回答的是客户最常问的一个问题：Grafana 除了看系统，能不能看业务？能，而且做法比想象中轻——把业务数据放进 BigQuery，用 Grafana 的 BigQuery 插件写一段 SQL，再把面板切成表格、按阈值上色，就是一张 cohort 表。文中以 Grafana 官方博客的访问数据为例，完整走了「埋点采集 → RudderStack 转发 → BigQuery 落表 → Grafana 查询 → 阈值配色」这条链路，并给出 6 月那一周的具体数字作为验证。读完你能自己复现这套流程，也能理解 cohort 表相对总量指标到底多回答了什么、以及它的边界（它只能告诉你「变了没有」，不能告诉你「为什么变」）。

---

Grafana 提供的是最通用的工具之一，用来可视化和理解系统的实时表现与可靠性——无论你的数据存放在哪里。但客户经常问我们一个问题：「我能用 Grafana 来了解*业务*的健康度和表现吗？」

我们的答案大多数情况下是**能**。过去几年里，Grafana 和 Grafana 社区开发了不少新的数据源，让深入挖掘业务数据变得更快、更容易。其中面向业务的数据源包括：

- [Salesforce](https://grafana.com/grafana/plugins/grafana-salesforce-datasource/?pg=how-to-visualize-your-business-performance-with-cohort-tables-using-grafana-and-bigquery&plcmt=in-text)（仅 Enterprise 版）
- [SAP HANA](https://grafana.com/grafana/plugins/grafana-saphana-datasource/?pg=how-to-visualize-your-business-performance-with-cohort-tables-using-grafana-and-bigquery&plcmt=in-text)（仅 Enterprise 版）
- [Oracle Database](https://grafana.com/grafana/plugins/grafana-oracle-datasource/?pg=how-to-visualize-your-business-performance-with-cohort-tables-using-grafana-and-bigquery&plcmt=in-text)（仅 Enterprise 版）
- [SQLite](https://grafana.com/grafana/plugins/frser-sqlite-datasource/?pg=how-to-visualize-your-business-performance-with-cohort-tables-using-grafana-and-bigquery&plcmt=in-text)
- [MySQL](https://grafana.com/grafana/plugins/mysql/?pg=how-to-visualize-your-business-performance-with-cohort-tables-using-grafana-and-bigquery&plcmt=in-text)
- [PostgreSQL](https://grafana.com/grafana/plugins/postgres/?pg=how-to-visualize-your-business-performance-with-cohort-tables-using-grafana-and-bigquery&plcmt=in-text)
- [Google Sheets](https://grafana.com/grafana/plugins/grafana-googlesheets-datasource/?pg=how-to-visualize-your-business-performance-with-cohort-tables-using-grafana-and-bigquery&plcmt=in-text)
- [Google BigQuery](https://grafana.com/grafana/plugins/doitintl-bigquery-datasource/?pg=how-to-visualize-your-business-performance-with-cohort-tables-using-grafana-and-bigquery&plcmt=in-text)

你可能会想：「这些数据源里，Grafana 团队自己用哪个？」

我们大部分业务数据最终都落在 BigQuery 里。所以当我们要问「我们的举措对业务产生了什么影响」时，通常就是去查 BigQuery。

尤其是在我们开始做 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-to-visualize-your-business-performance-with-cohort-tables-using-grafana-and-bigquery&plcmt=in-text) 这个产品的过程中，我们发现有些问题是我们自己会定期问的——而这些问题，只要把业务的某些部分可视化出来，就能轻松回答。

其中一些关键问题是：

- 「访问我们注册页的访客，是否以预期的比例转化成了注册用户？」
- 「我们的邮件打开率是否处在一个健康的水平？」
- 「我们能确定自己在随着时间推移为用户打造更好的体验吗？」

本文会解释我们如何用 Grafana dashboard 回答最后一个问题：我们怎么知道自己在把 Grafana Cloud 做得越来越好？

具体来说，我们会讲清楚如何通过对一个数据集构建 cohort 表，来可视化业务随时间变化的表现。最终你可以复刻我们的做法，开始用 Grafana 可视化自己的业务表现，并理解如何用 Grafana 和 BigQuery 分析客户 cohort 的行为。

## 用 Grafana 构建 cohort 表

什么是 cohort 表？cohort 表是对数据集做 [cohort 分析](https://en.wikipedia.org/wiki/Cohort_analysis)的结果。

换句话说，cohort 表按「在某个明确划定的时间跨度内具有共同特征」把我们关心的对象分组展示——在这个例子里，对象就是 Grafana Cloud 用户（[在这里注册 Grafana Cloud 免费试用](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)）。通过按时间跨度给用户分组，cohort 表能揭示：我们挑选的那个行为是否在随时间改善，以及某个 cohort 里的用户要花多久才能完成期望的行为。

现在，让我们设想一个场景：我们分析访问 Grafana 博客的 Grafana Cloud 用户 cohort。举例来说，我们相信如果一个 Grafana Cloud 用户多次访问我们的博客去寻找我们定期发布的[更新与教程](https://grafana.com/tags/grafana-cloud/?pg=how-to-visualize-your-business-performance-with-cohort-tables-using-grafana-and-bigquery&plcmt=in-text)，那么 Grafana 博客就在帮助用户学习、让用户更了解 Grafana 这件事上，为整体的 Grafana Cloud 体验做出了贡献。

**采集数据**

在「统计 Grafana 博客访客」这个例子里，我们需要把匿名的页面浏览数据保存下来，以便之后查询。我们目前采集 pageview 数据的实现是这样的：

我们在博客上安装了一个前端埋点脚本，它把 pageview 事件发送给 RudderStack，事件里带有一个针对每个独立访客的匿名 `anonymousId`。[RudderStack](https://rudderstack.com/) 接收我们发出的事件，然后把事件路由到流行的营销、分析和数据仓库工具，比如 BigQuery。（想进一步了解 RudderStack 基于事件的追踪 schema，可以看 RudderStack 的[文档](https://docs.rudderstack.com/stream-sources/rudderstack-sdk-integration-guides/rudderstack-javascript-sdk#3-3-page)。）

从 RudderStack 出来，pageview 事件被转发到 BigQuery，在那里被保存并存储到一张表里，方便下游分析直接查询。

整条链路如下：

![pageview 事件从博客埋点脚本经 RudderStack 转发进 BigQuery 表，Grafana 的 BigQuery 插件用自定义 SQL 把同一周首访的用户分成 cohort，输出到 Table 面板。](/images/posts/grafana/703-how-to-visualize-your-business-performance-with-cohort-tables-using-grafana-and-bigquery/01-cohort-pipeline.svg)

**创建 cohort 表**

> 前置条件：在直接用 Grafana 创建 cohort 表之前，你需要确认已安装 BigQuery 插件。访问 [BigQuery 插件页面](https://grafana.com/grafana/plugins/doitintl-bigquery-datasource/?pg=how-to-visualize-your-business-performance-with-cohort-tables-using-grafana-and-bigquery&plcmt=in-text)，在你的 Grafana Cloud 实例上安装 BigQuery。

接下来我们掸一掸 SQL 技能上的灰，进入 Grafana，写一组查询，最终得到一张正好展示我们关心的 cohort 数据的表格。在 Grafana 里创建 cohort 表的步骤如下：

**1. 新建一个空白面板**

**2. 在右侧把可视化类型从「Time series」改为「Table」**

**3. 在 Query editor 里：**

- 选择你的 BigQuery 连接作为数据源
- 把「Format as」从「Time series」改为「Table」
- 在 query editor 里点击「Edit SQL」，以便添加自定义 SQL 查询
- 把你的 SQL 查询复制粘贴进编辑器

**4. 点击右上角附近的 Refresh 按钮，让 Grafana 执行查询**

为简单起见，我们按用户首次访问的那一周来分 cohort，然后看每个 cohort 里有多少用户有超过一次的页面访问。如果我们在博客上持续输出有价值的内容、持续把社区唤回来，那么随着时间推移，越早的周 cohort 应该会「烘焙」出更多 pageview。

接下来我们对 SQL 做一处小改动：不再是看绝对数字，而是计算每一列占该行总访客数的百分比。这样我们就不用在自己脑子里做心算了。（完整 SQL 查询可以在 GitHub 上[这里](https://gist.github.com/jmarbach/31d33593ea49704d2a244cce495af872)查看。）

然后就成了！这是在 Grafana 面板里得到的结果：

## 给 cohort 表做样式

现在 cohort 表已经有了，最后一步是给表格单元格加上基于阈值的背景色，这样在 dashboard 上扫一眼就能看懂数据。

我推荐用不透明的绿色表示成功的用户结果，用一个更亮、对比度更高的颜色表示结果很少的 cohort。这样一来，你就能看到随着用户与博客互动，cohort 是如何从（在这个例子里）亮黄色「烘焙」成实心绿色的。这可能会揭示：某一周发布或推广的内容，在驱动用户互动上比其他周更好或更差。

要添加基于阈值的背景色，滚动到「Panel options」的右下角，直到看到「Thresholds」。

由于我们的数据是由表示百分比的小数构成的，你需要把阈值设为 0.0 到 1.0 之间的绝对小数值。例如，看下面这 6 个阈值：

接下来，在「Table」选项下，务必把「Cell display mode」设为「Color background (gradient)」。

最后，取决于你的具体数据值，你可能需要给列加 override：把计算列的 unit 类型改成 Percent，同时你可能还需要把表格的前两列排除掉，让它们不受背景色阈值影响。

以下是我这张 cohort 表上的列 override：

来看看我们加了样式的 cohort 表最终长什么样：

你会注意到，在 2021 年 6 月 5 日那一周，Grafana 博客的互动量特别高。那一周首次访问 Grafana 博客的 Grafana Cloud 用户中，超过 2/3 后来又有回访，其中 22% 回访超过 5 次。这不是巧合：[GrafanaCONline 2021](https://grafana.com/about/events/grafanacon/2021/?pg=how-to-visualize-your-business-performance-with-cohort-tables-using-grafana-and-bigquery&plcmt=in-text) 正是在那一周开幕，而这样的结果证明了这段时间里 Grafana 博客上发布的那些[新闻和更新](https://grafana.com/blog/2021/06/08/grafana-8.0-unified-grafana-and-prometheus-alerts-live-streaming-new-visualizations-and-more/?pg=how-to-visualize-your-business-performance-with-cohort-tables-using-grafana-and-bigquery&plcmt=in-text)确实有吸引力。

就这样！如果你读到了这里，请给自己点个赞。你已经在用 Grafana 为自己的组织交付出色的商业智能结果的路上走得很远了。

> 💡 **译注**：cohort 表真正的价值在于「按行归一化」——一旦每一行都用该 cohort 自身的人数做分母，不同规模的 cohort 才能横向比较，时间维度的趋势才不会被「这周注册的人多所以数字大」这种总量效应盖住。这也是为什么示例里要把绝对值改成百分比：绝对值看的是「规模在长」，百分比看的是「体验在变好」，而后者才是「我们是否在做更好的产品」这个问题的答案。代价是你丢掉了量级信息，所以实践中两张表往往要并排放：一张看绝对量（判断影响力），一张看百分比（判断质量趋势）。

---

## 总结

- **cohort 表回答的是「新用户组的体验有没有变好」，不是「总量涨没涨」**：分组维度是首访时间，观察维度是后续行为，所以它天然带时间对齐，适合评估产品迭代而不是评估营销投放。
- **链路里每个环节都可以换**：RudderStack 换成 Kafka、Segment、自建埋点都行；BigQuery 换成 PostgreSQL、ClickHouse 也行；不变的是「匿名 ID 落到一张可查询的表里」这个前提，没有它就是无米之炊。
- **Grafana 侧只需要两处配置**：可视化类型选 Table，Cell display mode 选 Color background (gradient)，再加上 Thresholds。模板变量、unit override 都是锦上添花。
- **阈值别用百分比字符串**：面板拿到的是小数，所以阈值必须写成 0.0–1.0 的绝对小数，否则整张表会全部落到同一个颜色档位，看起来像「什么都没发生」。
- **前两列记得排除**：cohort 名称和人数这类标识列如果也被阈值染色，读者会把「人数多」误读成「效果好」，图表的可读性反而下降。
