# 为 Query Insights 构建一个界面

> 原文标题：Building a UI for Query Insights
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-query-log-insights-ui
> 发布日期：2024-07-01
> 原文作者：Bucky Schwarz

---

## 核心要点

- ClickHouse Cloud 上线了 **Query Insights** 的初版，把原本需要手写 SQL 才能读的 `system.query_log` 变成开箱可用的可观测界面，所有 Cloud 用户可用。
- 之所以必须做界面：`system.query_log` 有 **70 多个字段**，且每条查询会产生**两条以上记录**，直接 `select *` 基本看不出结论。
- Cloud 每个服务至少两个副本，各自持有一份自己的 query log，所以查看全貌必须用 `clusterAllReplicas()`——这个函数对不熟悉 ClickHouse 的用户并不直观。
- 首版只做四个目标里的前两个（可读性、顶层指标），并刻意用「窄范围 + 快速反馈」的方式迭代：早期做过的「慢查询」视图上线后被判定没意义，改成了 **p50 / p90 / p99 分位延迟**。
- 界面分三层：顶部指标卡、三条按 query kind 拆分的时序图（查询量、延迟、错误率）、以及按 normalized query hash + user 聚合的最近查询表，点击单条可下钻到执行历史。

## 导读

这篇文章回答一个具体问题：`system.query_log` 里全是宝，但为什么绝大多数用户读不出来，以及一个数据库厂商该怎么把这个表翻译成人能看懂的东西。作者先讲清楚三个摩擦点（字段太多、每条查询多行记录、多副本要看 `clusterAllReplicas()`），再用四个目标给功能划边界，最后讲初版长什么样、以及一个入职三个月的新人是怎么把它做出来的。读完你能拿到的不只是一个 Cloud 功能的使用说明，还有一套「先做窄、再靠真实使用改」的产品迭代思路，以及「为什么可读性本身就是一个工程问题」的例子。

---

我们最近发布了 Query Insights 的初版实现，它给 ClickHouse Cloud 用户提供了一种开箱即用的方式来查看和解读 query log。这个功能对所有 ClickHouse Cloud 用户可用，本文讲讲它做了什么，以及我们是怎么构建它的。

## 为什么要做一个 query log 界面？

ClickHouse 实例里的 `system.query_log` 表包含了很有价值的数据，能帮用户看清这些事：

* 查询性能与异常；
* 错误及相关启发式信息（exception code、错误消息、settings、profile events 等）；以及
* 时序查询指标（读写吞吐、数据量、随时间变化的延迟）。

然而收集这些信息本身就有个问题——`system.query_log` 目前有 70 多个字段（完整列表见[这里](https://clickhouse.com/docs/en/operations/system-tables/query_log)），而且每条查询会产生两条或更多记录。因此解读 query log 数据可能相当困难，对不太熟悉 ClickHouse 的用户尤其如此。

为了说明这一点，我们来看看在 CLI 里执行一句简单的 `select * from system.query_log` 会输出什么：

![query_insights_ui_01.png](https://cms.clickhouse-dev.com:1337/uploads/query_insights_ui_01_9fcf7c7c28.png)

ClickHouse Cloud 里的 SQL console 对此稍有改善（至少视觉上是这样），但除非你事先就清楚自己要找什么信息，否则体验仍然很不直观：

![query_insights_ui_02.png](https://cms.clickhouse-dev.com:1337/uploads/query_insights_ui_02_271c05ebb5.png)

再稍微增加一点复杂度：每个 ClickHouse Cloud 服务至少包含两个副本，每个副本都有自己那份与副本相关的 query log，这意味着单纯执行 `select * from system.query_log` 只会返回处理这条查询的那个副本上的结果。于是每当一个 ClickHouse Cloud 用户（或者更宽泛地说，任何运行多副本部署的 ClickHouse 用户）想查看 query log，都必须使用 `clusterAllReplicas()` 函数，而这同样对经验较少的用户不直观。这就引出了我们对 query log 界面的第一个（也是最明显的）顶层目标：

* **目标 #1** —— 让 query log 数据更容易解读、更容易获取。

如前所述，query log 是查询优化、故障排查、以及监控整体集群健康与性能的关键信息来源。除了提升 query log 数据的可获取性，思考「query log 在什么时候、以什么方式有用」也塑造了这个新功能的其他顶层目标：

* **目标 #2** —— 暴露重要的顶层查询指标
* **目标 #3** —— 简化那些依赖 query log 的查询调试与优化流程
* **目标 #4** —— 从 query log 中给出基于上下文的「智能」建议与洞察，进一步简化查询调试与优化

{{< figure src="/images/posts/clickhouse/blog-0246-clickhouse-cloud-query-log-insights-ui/01-flow.svg" caption="Query Insights 的读取链路：每条查询在每个副本各写一份记录，界面这一层统一用 clusterAllReplicas() 聚合后再渲染成指标与图表。" >}}

## 采取迭代式的做法

当我们开始为这个功能划定范围时，我们判断上面列的前两个目标可以相当快地完成，并且能解决用户相当一部分的摩擦点。另一方面，后两个目标当时（现在也还是）比较模糊，需要更多研究、需要对「不同的 query log 指标/信号在何时重要」有更深的理解。于是我们决定尽快发布一个初版，先解决目标 #1 和 #2，并为朝目标 #3、#4 的增量改进打好底子。**重要的是，后续的迭代工作将以用户反馈为前提。如果你正在读这篇文章，请试用一下我们新的 Query Insights 界面并把反馈给我们！**

## Query Insights V1

选择一个服务之后，左侧边栏的 monitoring 导航项应当展开，露出一个新的「Query insights」子项。点击这个选项就会打开新的 Query insights 页面：

![query_insights_ui_03.png](https://cms.clickhouse-dev.com:1337/uploads/query_insights_ui_03_898f130541.png)

### 顶层指标

顶部的统计卡片代表所选时间段内一些基本的顶层查询指标。在它下面，我们给出了三张时序图，分别在所选时间窗口内按 query kind（select、insert、other）拆解查询量、延迟和错误率。延迟图还可以进一步调整，用于展示 p50、p90 和 p99 延迟：

![query_insights_ui_04.png](https://cms.clickhouse-dev.com:1337/uploads/query_insights_ui_04_c8ecc7d6fa.png)

### 最近查询

在顶层指标之下，一张表格展示所选时间窗口内的 query log 条目（按 normalized query hash 和 user 聚合）：

![query_insights_ui_05.png](https://cms.clickhouse-dev.com:1337/uploads/query_insights_ui_05_b27dd0d9ac.png)

最近查询可以按任意可用字段过滤和排序，表格也可以配置显示/隐藏额外字段（tables、p90 和 p99 延迟）。

### 查询下钻

在最近查询表里选中一条查询，会打开一个浮出面板，里面是这条查询专属的指标与信息：

![query_insights_ui_06.png](https://cms.clickhouse-dev.com:1337/uploads/query_insights_ui_06_1047015bf1.png)

从这个浮出面板可以看到，这条特定的查询在过去 24 小时里被执行了 3000 多次。面板里「query info」标签页中的所有指标都是聚合值，但我们也可以通过选择「Query history」标签页来查看单次执行的指标：

![query_insights_ui_07.png](https://cms.clickhouse-dev.com:1337/uploads/query_insights_ui_07_d6845c13ad.png)

## 幕后一瞥

Query insights 是我二月底加入 ClickHouse 之后有机会参与的第一个真正的项目。在被告知来做这个功能之前，我花了几周时间做小任务、修 bug，以熟悉代码库和流程。这也说明团队对我、以及对我们的招聘流程有怎样的信任与信心——招聘上的高标准让我们能确信，被招进来的人有能力承担交给他们的工作，并且能立刻上手。

这个功能以及它要达成什么，已经被相当好地定义和设计过了，但细节和实现留给了我。我参照的是一份 Figma 设计稿，它画的是一个相当通用的图表，以及用来展示不同类型数据（比如 All Queries、Errors 和 Slow queries）的交互元素。实现上主要是把查询与可视化代码分离开，中间用一些定义良好的接口衔接。这些接口让传进查询的数据（比如时间范围、我们是在查延迟还是查错误）可以变化，而不影响图表渲染代码。

到职业生涯的这个阶段，我已经明白：把一个功能画成原型，和看它真正跑起来是两回事；而且我们对软件需要什么的集体理解会随时间改变。基于这一点，我在做这个项目时尽量把初稿的范围压到最窄（但仍然可用），然后把功能演示给内部和外部的各类用户——这是开发 Web 应用相当标准的方式。这样一来，任何将要发生的改动都比较容易实现。我前面提到了 Slow queries；在早期干系人使用过一段时间之后，我们判断「慢查询」这个概念没太大意义，于是砍掉它，换成了 p99、p90 和 p50 延迟。我们还发现，点击表格时弹出的浮出面板效果不太好，所以它几乎被完全重新设计。这些都不算大事，因为这个功能在开发时就预期会变，所以抽象和接口都已经就位，让这些改动可以无痛发生。

> 💡 **译注**：为什么「慢查询」这个概念在 ClickHouse 的语境里反而没意义？因为「慢」是一个没有基准的相对判断——同一条查询在开发服务上跑 3 秒算慢，在跑全量扫描的生产服务上跑 3 秒很可能是正常。而 p50/p90/p99 分位是**自相对**的：它衡量的是同一条（按 normalized hash 归一化后的）查询自身在不同执行之间的离散度。离散度高说明这条查询对数据分布或缓存状态敏感，这才是可操作的信息；「超过某个固定秒数」则只会不断误报。

## 自己试一试！

这个功能现在对所有现有 ClickHouse Cloud 用户开放，位置是 Monitoring >> Query Insights。如果你还没在用 ClickHouse Cloud，今天就可以[在这里](https://clickhouse.cloud/signUp)注册 30 天试用，含 $300 免费额度。

## 总结

- **可读性本身就是工程问题**：`system.query_log` 的信息量不是问题，70+ 字段 × 每条查询多行才是问题。界面的价值主要来自「聚合与筛选」，而不是「把表格画得更好看」。
- **多副本是容易被忽略的前提**：Cloud 每个服务至少两个副本，直接查 `system.query_log` 只能看到当前副本。任何基于 query log 的自建看板，第一步都该是确认自己有没有用 `clusterAllReplicas()`。
- **聚合维度决定结论质量**：按 normalized query hash + user 分组，才能把「同一条查询的 3000 次执行」看成一个对象；否则你看到的只是 3000 条互相独立的噪声记录。
- **先窄后宽比一次做完更划算**：初版只交付目标 #1 和 #2，把 #3（调试/优化流程）和 #4（智能建议）留给后续迭代——因为后两者依赖对「哪些指标在什么场景重要」的理解，而那只能从真实使用里长出来。
- **愿意删掉自己刚做的东西**：Slow queries 视图上线后被判定无效并替换为分位延迟，浮出面板也被重做。前提是接口隔离做对了，删改的成本才低。
