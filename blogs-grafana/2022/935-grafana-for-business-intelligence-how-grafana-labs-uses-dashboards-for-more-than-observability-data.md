# Grafana 用于商业智能：Grafana Labs 如何让仪表盘承载可观测性之外的数据

> 原文标题：Grafana for business intelligence: How Grafana Labs uses dashboards for more than observability data
> 原文链接：https://grafana.com/blog/grafana-for-business-intelligence-how-grafana-labs-uses-dashboards-for-more-than-observability-data/
> 发布日期：2022-06-01

---

## 核心要点

- Grafana Labs 内部的「现代数据栈」由 7 个 SaaS／自托管组件拼成：Fivetran（ELT）、Rudderstack（事件流）、BigQuery（数仓）、dbt CLI（转换）、Prefect（编排）、Hightouch（反向 ETL）、Grafana Cloud（可视化）。
- 选 Grafana 做 BI 的四个理由是：dogfooding、复用工程师每天已经在用的界面、把「SQL 即数据语言」从 BigQuery/dbt 一路延到可视化层、以及开箱即用的交互式面板。
- 职责分离是这套栈的关键：dbt 负责对原始数据建模，Grafana 面板里的 SQL 只负责「取出来画」，不再承担转换逻辑。
- 官方 BigQuery 数据源插件让面板直接用 SQL 查数，查询能力不再依赖任何专有 BI 语义层。
- 治理与发现靠 Grafana 原生功能补齐：Teams 管权限、Dashboard tags 做归类、Custom homepage 做入口、Annotations 标事件、team presence 做协作。
- demo 全部跑在免费额度上：BigQuery 公共数据集 + dbt Cloud 免费开发者版 + Grafana Cloud 永久免费层。

## 导读

这是一篇「我们自己也这么干」的实践说明：作者是 Grafana Labs 最早的数据与分析岗之一，需要为一个小团队搭一套既能快速见效、又撑得住后续扩张的数据栈。结论是把 BI 的可视化层交给 Grafana，理由是数据栈其余部分都在讲 SQL，而 Grafana 原生讲 SQL，不必再引入一个语义层。文中给出了完整的组件清单、数据流图、以及一个基于纽约 Citi Bike 公开数据的可交互 demo。读完你能判断这套「现代数据栈」组合是否适合自己，也知道 Grafana 在 BI 场景里到底补的是哪一环。

---

作为 Grafana Labs 最早一批数据与分析岗的员工，入职头几个月我把大部分时间都花在一件事上：我们的数据栈该怎么搭，才能既快速见到价值，又让这支很小的数据团队将来能扩张。

我们当时面临的挑战，正好对得上「[现代数据栈](https://blog.getdbt.com/future-of-the-modern-data-stack/)」（modern data stack，MDS）这套说法。这是数据与分析领域近年出现的概念，泛指一批云原生工具：它们把过去自建数据管道、数据仓库、数据转换时那套基础设施的活儿接了过去，让分析师和工程师能把更多时间花在交付业务价值上。

下面就是我们如何在 Grafana Labs 落地现代数据栈，尤其是为什么决定让 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 承担商业智能的可视化层。

## 开始之前……先说说 Grafana 是什么

Grafana 是一个[开源可视化工具](https://github.com/grafana/grafana)，用户可以查询、做仪表盘、配告警，并理解自己的数据——不管数据存在哪儿。这种「[大帐篷](https://grafana.com/blog/2022/04/04/welcome-to-grafanas-big-tent-a-podcast-about-people-community-tech-and-tools-around-observability/?pg=blog&plcmt=body-txt)」哲学，也就是无论你的数据存在 Grafana 还是别家厂商那儿，我们都力求解法互通，已经写进了[我们的文化与公司价值观](https://grafana.com/blog/2020/12/09/the-7-cultural-values-that-drive-grafana-labs/?pg=blog&plcmt=body-txt)。

[Grafana 的起点](https://grafana.com/blog/2019/10/04/grafana-labs-at-5-how-we-got-here-and-where-were-going/?pg=blog&plcmt=body-txt)主要在可观测性领域，给开发者和 DevOps 工程师提供分析、可视化和告警系统数据的工具。但作为一个可扩展的多数据源查询平台，我们一直看到客户会把相关的业务指标拉进来，和可观测性数据放在一起看：

- [Grafana Enterprise 如何帮 Utilita 点亮销售数据、改善客户体验](https://grafana.com/success/utilita/?pg=blog&plcmt=body-txt)
- [可视化那些真正对业务重要的数据](https://grafana.com/blog/2019/04/25/how-to-visualize-data-that-really-matters-to-business-with-grafana-and-mysql/?pg=blog&plcmt=body-txt)
- [学者们如何用 Grafana 做出一块追踪罗马尼亚 COVID-19 影响的进阶仪表盘](https://grafana.com/blog/2021/07/01/using-grafana-academics-created-a-next-level-dashboard-tracking-the-impact-of-covid-19-in-romania/?pg=blog&plcmt=body-txt)

在 Grafana Labs 内部，我们决定把这个说起来很玄的「单一玻璃窗格」（single pane of glass）做到极致，直接让 Grafana 承担商业智能，作为主要方案。

*原文配图：我们用 dbt、BigQuery 和 Grafana Cloud 做的[演示仪表盘](https://play.grafana.org/d/krY2rty7z/citibike-example?orgId=1)，数据是纽约 Citi Bike 的使用情况。细节见下文。*

## 为什么 Grafana Labs 用 Grafana 做商业智能

1. **吃自己的狗粮。** 在 Grafana Labs，我们经常用自家产品，拿 Grafana 做商业智能也不例外。这让我们能检验产品能力，并针对 Grafana 面板和数据源给出反馈。
2. **在用户已经在的地方等他们。** 我们的工程团队本来每天就在用 Grafana 看系统数据，于是把这种「单一玻璃窗格」的做法顺势延伸到业务数据上。
3. **和我们的现代数据栈契合。** 用 Grafana 做商业智能，等于把「SQL 是数据的语言」这条线从 BigQuery 和 dbt 一路延到可视化层。
4. **开箱即用的交互式仪表盘。** Grafana 的面板默认就带交互（悬停提示、拖拽选时间范围、显示/隐藏序列），还可以用 dashboard variables 轻松扩展。

### Grafana Labs 现代数据栈背后的架构

在 Grafana Labs，我们选现代数据栈的理由和其他团队差不多：它让我们只用最初的这支小团队就能快速跑起来、证明价值。同时它又给了我们扩张数据与分析实践的良好地基：统一的数据定义、版本控制与测试、模块化的代码、可迭代改进。

我们的现代数据栈包含：

- **ELT/ETL（抽取、转换、加载）：** Fivetran
- **事件流：** Rudderstack（自托管开源版）
- **数据仓库：** BigQuery
- **数据转换：** dbt CLI（自托管开源版）
- **编排：** Prefect（自托管开源版）
- **反向 ETL：** Hightouch
- **可视化：** Grafana Cloud

下图是这条数据流的大致走向：

![Grafana Labs 的现代数据栈：埋点事件经 Rudderstack 汇入，Fivetran 负责把各类 SaaS 数据搬进 BigQuery；dbt 在仓库内完成建模，Prefect 负责调度；最后一跳由 Grafana Cloud 用 SQL 直查 BigQuery 出图，Hightouch 则把建模结果反向推回业务系统。](/images/posts/grafana/935-grafana-for-business-intelligence-how-grafana-labs-uses-dashboards-for-more-than-observability-data/01-data-stack.svg)

图里值得注意的一点是反向 ETL 的存在：Hightouch 把数仓里已经建模好的结果写回 CRM、营销工具之类的业务系统，让「分析结果」不只停留在仪表盘上，而是参与业务流程。这也是现代数据栈区别于传统 BI 的地方——BI 只是终点之一，不是唯一终点。

## Grafana 如何与我们的现代数据栈集成

我们的「大帐篷」哲学鼓励用户接入自己的数据，不管数据放在哪里。在这套现代数据栈里，我们用 BigQuery 做数据仓库，因此用了我们新近发布的 [Grafana BigQuery 数据源](https://grafana.com/grafana/plugins/grafana-bigquery-datasource/?pg=blog&plcmt=body-txt)把数据带进面板。

*原文配图：Grafana 的 BigQuery 数据源让用户用 SQL 把数据取来可视化。*

此外，把 Grafana 用作可视化层还让我们有了清晰的「职责分离」——让 dbt 发挥它在原始数据建模上的长处，而 Grafana 里的 SQL 只专注在数据可视化上。

最后，Grafana 还有一批我们用来做数据治理与发现的功能：

- [Teams](https://grafana.com/docs/grafana/latest/manage-users/manage-teams/?pg=blog&plcmt=body-txt)——管理用户权限与仪表盘文件夹的访问
- [Dashboard tags](https://grafana.com/docs/grafana/latest/visualizations/dashboard-list-panel/?pg=blog&plcmt=body-txt)——给仪表盘分组，便于发现（比如把相关仪表盘归到一起）
- [自定义首页](https://grafana.com/docs/grafana/latest/administration/preferences/change-home-dashboard/?pg=blog&plcmt=body-txt)——一个统一起点，快速进入精选的商业智能仪表盘
- [Annotations](https://grafana.com/docs/grafana/latest/dashboards/annotations/?pg=blog&plcmt=body-txt)——方便把值得注意的注解标在时间轴上
- [team presence](https://grafana.com/docs/grafana/latest/enterprise/usage-insights/presence-indicator/?pg=blog&plcmt=body-txt) 之类的协作功能

> 💡 **译注**：为什么这里要强调「dbt 建模、Grafana 只出图」的分工？因为 BI 工具最容易腐化的地方就是转换逻辑散落在几百个面板的 SQL 里——同一份「活跃用户」定义在十块面板里有十种写法，数字对不上时没人说得清谁对。dbt 把这类定义收拢成带测试、进版本库的模型，面板只做 `SELECT ... FROM 模型`，口径就只有一个来源。这条边界一旦守住，换可视化工具的成本也变得极低，这正是「大帐篷」哲学在工程上的具体形态。

## 演示仪表盘

如果你想直接上手看我们做的演示仪表盘，它[托管在 Grafana Play](https://play.grafana.org/d/play-bigquery-1/citibike-example-overview?from=2017-04-01T00:00:00.000Z&to=2018-05-31T23:59:59.000Z&refresh=) 上——那是我们对外公开的演示 Grafana 实例。

### 数据集：纽约 Citi Bike

这个演示仪表盘我们用了 BigQuery 的免费层和公共数据集（`bigquery-public-data.new_york_citibike`）、dbt Cloud 的免费开发者层，以及 [Grafana Cloud 的永久免费套餐](https://grafana.com/auth/sign-up/?pg=blog&post=mds&plcmt=in-text)。

这块仪表盘展示了纽约 Citi Bike 项目在 2017 年 4 月到 2018 年 5 月之间的一些高层指标，目的是展示 Grafana 仪表盘能带来的部分功能与交互能力。

摘自 [Google 的 BigQuery 文档](https://cloud.google.com/bigquery/docs/geospatial-get-started)：

*「Citi Bike 是全国最大的共享单车项目，在曼哈顿、布鲁克林、皇后区和泽西城共有 10,000 辆车、600 个站点。该数据集包含 Citi Bike 自 2013 年 9 月上线以来的骑行记录，每日更新。数据由 Citi Bike 处理过，剔除了员工为维护和检查系统而进行的骑行，以及时长不足 60 秒、被视为误启动的骑行。」*

### 演示的工作原理

*原文配图：演示仪表盘的搭建过程示意。*

如果你想看仪表盘搭建的更多细节，[托管版本](https://play.grafana.org/d/krY2rty7z/citibike-example?orgId=1)允许你进入编辑模式，查看我们用的 SQL 和所选配置项。此外你也可以参考这个 [dbt 项目](https://github.com/chs820/grafana_blog_bi)。

## 我们很想听听你的反馈

最后，我们很想听到你的声音！Grafana 是[开源](https://github.com/grafana/grafana)的，我们非常鼓励社区参与。另外，我们的 BigQuery 插件刚刚发布，正在积极收集用户反馈并安排访谈。如果你愿意聊聊，欢迎来 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=blog&plcmt=body-txt) 的 #business-intelligence 频道找我们。

## 总结

- **Grafana 做 BI 的前提是「数据栈已经把 SQL 说清楚了」。** 如果数仓和 dbt 层已经统一了口径，可视化层直接用 SQL 查是最短路径；反过来，如果口径还散在各处，先补建模层，再谈换 BI 工具。
- **现代数据栈的价值在「小团队先跑通」。** 七个组件里四个是托管服务、三个是自托管开源版，作者团队规模很小却能覆盖采集、入库、转换、编排、反向 ETL、可视化全链路。
- **职责分离比分工具更重要。** dbt 管建模、Grafana 管呈现，这条边界让面板 SQL 保持只读语义，也让工具替换成本变低。
- **治理功能是「能不能长期用下去」的分水岭。** Teams、tags、自定义首页、Annotations 都不是炫技功能，而是让几十上百块仪表盘在组织里可被找到、可被授权、可被解释的基础设施。
- **成本可以压到零来验证。** BigQuery 公共数据集 + dbt Cloud 免费层 + Grafana Cloud 永久免费层，就足以搭出一个真实可交互的 demo，用来向业务方证明价值。

一句话概括：这套栈的关键不是选了哪七个工具，而是让「建模」和「呈现」各归其位，Grafana 只是那条链路上最靠外、也最容易被所有人看见的一环。
