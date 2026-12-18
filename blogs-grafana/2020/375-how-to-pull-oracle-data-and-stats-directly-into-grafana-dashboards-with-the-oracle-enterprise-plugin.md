# 用 Oracle Enterprise 插件把 Oracle 数据与指标直接拉进 Grafana 面板

> 原文标题：How to pull Oracle data and stats directly into Grafana dashboards with the Oracle Enterprise plugin
> 原文链接：https://grafana.com/blog/how-to-pull-oracle-data-and-stats-directly-into-grafana-dashboards-with-the-oracle-enterprise-plugin/
> 发布日期：2020-03-25

---

## 核心要点

- Oracle data source plugin 基于 GoLang 的 oci8 库，让 Grafana 直接对 Oracle 实例发 SQL，不需要先把数据抽取加载进「又一个数据仓库」。
- 同一份面板可以只连一个库看孤立数据，也可以把 Oracle 与 MSSQL、MySQL、Maria、Postgres、RDS 等其他数据源混合查询，在几分钟内找出相关性。
- 面板里放一个 `Oracle_Instance` 变量，就能在多实例之间切换；也可以只做一块面板、把所有实例的同一指标聚合在一格里。
- 查询编辑器区分两类返回：关系表数据（配 table 可视化）与时序数据（配 graph 可视化），并提供 SQL 自动补全与简化日期范围过滤的 macros。
- 装上 Oracle data source 后配合 graph panel 即可建 Grafana 告警，例如「blocked users 计数大于 0」；插件依赖 Oracle Instant Client。
- 该插件仅对 Grafana Cloud 账户或 Grafana Enterprise 授权用户开放。

## 导读

这篇是 Grafana Labs 解决方案工程团队对 Oracle Enterprise 数据源的动手介绍，回答的是「不用 ETL、不建新数仓，能不能把 Oracle 里的业务数据和系统指标直接做成面板」。答案是可以：插件用 GoLang oci8 直连实例，两块数据（业务表 + Oracle DB Prometheus Exporter 抓的系统时序）能拼进同一块 DevOps 面板，开发者自己就能看查询对数据库造成了什么影响，不必再向 DBA 提工单。读完后你会知道这个插件能查什么、怎么配、两类数据分别该用哪种可视化，以及拿表数据做告警和清洗列的几个实操细节。

---

> *本文已更新，以反映 Oracle data source 对 Grafana Cloud 用户开放情况的变化。*

*你好！我是 Grafana Labs 解决方案工程团队的 Eldin Nikocevic。在之前的文章里，你可能读过 Grafana 的 [Splunk](https://grafana.com/blog/2020/02/18/everything-you-need-to-know-about-the-splunk-plugin-for-grafana/?pg=how-to-pull-oracle-data-and-stats-directly-into-grafana-dashboards-with-the-oracle-enterprise-plugin&plcmt=in-text) 或 [ServiceNow](https://grafana.com/blog/2020/02/03/introducing-the-new-servicenow-plugin-for-grafana/?pg=how-to-pull-oracle-data-and-stats-directly-into-grafana-dashboards-with-the-oracle-enterprise-plugin&plcmt=in-text) 插件。本周的文章里，我来介绍 [Aengus Rooney](https://grafana.com/blog/2019/12/13/meet-the-grafana-labs-team-aengus-rooney/?pg=how-to-pull-oracle-data-and-stats-directly-into-grafana-dashboards-with-the-oracle-enterprise-plugin&plcmt=in-text)，由他来讲我们的 Oracle Enterprise 数据源。—— Eldin*

Grafana 的[插件](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)是扩展 Grafana 面板与数据源的一条快捷通道。借助 GoLang 的 oci8 库，[Oracle 数据源插件](https://grafana.com/grafana/plugins/grafana-oracle-datasource/?pg=blog&plcmt=body-txt)让你把 Oracle 的数据和指标直接拉进 Grafana 面板——不必把数据抽取并加载到「又一个数据仓库」——这意味着你既可以孤立地看单个数据库的数据，也可以把它与其他数据源混合（例如其他 Oracle 库、其他数据库技术、MSSQL、MySQL、Maria、Postgres、RDS 等）。这样一来，几分钟内就能发现并可视化数据中的相关性与协变性。

作为一个过去和很多数据库打过交道的人，我觉得这个插件在易用性、可扩展性，以及实时跨库混合查询上的能力，让它成为分析与可视化工具箱里一件很有力的工具。

## 用 Oracle 插件能可视化什么

除了可视化业务数据，我们还可以用多种方式可视化系统数据。首先，我们可以查询 Oracle 的系统表，把系统健康度、登录与会话、被阻塞的用户、CPU、内存和 IO 一次看全，做出类似原文配图那样的 DevOps 面板：

请记住：如果你跑着多个 Oracle 实例，并不需要多块面板。只要展开 `Oracle_Instance` 变量列表、选中要监控的实例，就能在实例之间切换。另一种做法是只跑一块面板，把所有实例上的同一指标聚合进同一个 panel！

我们还可以通过 [Oracle DB Prometheus Exporter](https://prometheus.io/docs/instrumenting/exporters/) 导出 OS 层的数据，它提供数据库利用率方面的统计，例如数据库 up/down、用户活动、资源利用率、表空间容量利用率、会话活动与进程数。

把这两类数据（系统数据和业务数据）放在一起，就是一个很有说服力的混合 DevOps 面板示例。比如原文配图里那块面板，我们把一份 HR sample schema 和 Oracle Database 通过 Oracle DB Prometheus Exporter 自发生成的系统时序放在了一起。开发者现在可以自己查看他们的查询和应用对数据库造成了什么影响，而不必再向 DBA 团队提工单索取这些信息！

借助这个快速视图，我们可以从数据库里取得状态、活跃会话、用户提交数、等待时间和业务表数据。而且每个「快速视图」panel 都可以链接到承载更详细数据的其他 panel。

下面这张图示意一次查询的完整走向：

![Oracle 查询链路：面板把 SQL 直接发到 Oracle 实例，结果集回到 Grafana 渲染，中间没有 ETL 或数据仓库这一跳。](/images/posts/grafana/375-how-to-pull-oracle-data-and-stats-directly-into-grafana-dashboards-with-the-oracle-enterprise-plugin/01-query-path.svg)

## 配置 Oracle 插件

那么，怎么把这一切跑起来？在 Grafana 服务器上[装好 data source](https://grafana.com/grafana/plugins/grafana-oracle-datasource/installation/?pg=blog&plcmt=body-txt) 之后，我们需要在 Configuration 区块里把它加进 Grafana 的数据源：`Configuration` => `Datasources` => `Add`。找到 Oracle 数据源，填完连接信息：

*（注意：安装该 data source 有一些依赖，例如 [Oracle Instant Client](https://www.oracle.com/uk/database/technologies/instant-client/downloads.html)。）*

> 💡 **译注**：oci8 是 Oracle 官方的 C 语言调用接口，Go 通过 cgo 绑定它；cgo 又要靠 Oracle Instant Client 提供 `libclntsh` 等动态库，所以 Grafana 进程所在机器必须先装 Instant Client——这不是「可选依赖」，缺了连驱动都加载不起来。这也解释了为什么这个数据源要以插件形式分发、而不是塞进 Grafana 主程序：把对 Oracle 原生库和授权条款的依赖关在插件里，不用它的人不受影响。

数据源装好之后，你就可以用 Oracle Database 作为查询来源新建面板，并用 SQL 查询编辑器写查询。编辑器里，针对你想查询和展示的数据类型有两种选项：关系表数据（用于表数据可视化）或时序数据（用于 graph 可视化）。

查询编辑器还有一个很好用的 SQL 语句自动补全：

现在，让我们用几个查询来试试这个插件。在插件页面上，[我们提供了一些 macros](https://grafana.com/docs/plugins/grafana-oracle-datasource/latest/?pg=blog&plcmt=body-txt)，可以用来简化语法，并支持日期范围过滤这类动态片段。

## 设置数据库告警

有了 Oracle 数据源和 graph panel，你就能在 Grafana 里设置告警。你可以像下面这个例子那样设置阈值，也可以拖动滑块来基于数据设置告警。更多内容请阅读 [Grafana 中的 unified alerting](https://grafana.com/blog/2021/06/14/the-new-unified-alerting-system-for-grafana-everything-you-need-to-know/?pg=how-to-pull-oracle-data-and-stats-directly-into-grafana-dashboards-with-the-oracle-enterprise-plugin&plcmt=in-text)，并查看我们的[文档](https://grafana.com/docs/grafana/latest/alerting/rules/?pg=blog&plcmt=body-txt)！

举例来说，对 Blocked Users 或 Sessions 做告警是非常有用的能力，而配置它只要几秒钟！在 panel 的 alert 视图里，把 blocked users 计数设为「大于零」，再设置规则触发时要发出的通知——搞定！

最后一个技巧：处理表格时，我的习惯做法是把不相关的列藏起来：

原文配图中，一组是所有列的输出，另一组是稍微清理之后的样子：

进入 `Options` 区块，为你想隐藏的列添加几条规则：

## 了解更多

好了，今天的时间就到这里。Oracle 插件对拥有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账户或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 授权的用户可用。更多信息或想要上手，请查看 [Oracle 解决方案页面](https://grafana.com/solutions/oracle-database/visualize/?pg=blog&plcmt=body-txt)或[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=Oracle&pg=blog&plcmt=body-txt)。

也欢迎[在 Twitter 上找我们](https://twitter.com/grafana)，告诉我们你接下来想听哪个插件。祝你面板愉快，下次见！

*如果你还没在用 Grafana Cloud——上手可观测性最简单的途径——**[现在就注册 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt&cta=Oracle)**，包含无限 metrics、logs、traces 和用户，长期保留，并可访问一个 Enterprise 插件。*

---

## 总结

- **插件解决的是「少一跳」**：Oracle 数据进 Grafana 不需要经过抽取—加载到数仓，面板发 SQL、拿结果集，查询时延里省掉了整条 ETL 链路，也省掉了数据新鲜度的争论。
- **业务数据与系统指标要分开取**：业务表用插件直查，OS 层指标走 Oracle DB Prometheus Exporter，两者在同一块面板里合并才有「业务影响了数据库多少」的解释力；只查其中一边都得不到这个结论。
- **多实例不要多面板**：`Oracle_Instance` 变量让一块面板覆盖全部实例，维护成本随实例数增长的部分基本为零，这是被最多人忽略的一点。
- **告警容易配，但边界要认清**：基于 graph panel 的阈值告警是「看一个查询结果是否越线」，不是数据库侧的持续监控；被阻塞用户数这类瞬时指标，采样间隔与告警评估间隔的错配会造成漏报。
- **两处硬约束别忘了**：Grafana 所在机器必须装 Oracle Instant Client，插件本身不包含在 OSS 版里，需要 Grafana Cloud 账户或 Grafana Enterprise 授权。
- 一句话：这个插件的价值不在「能连 Oracle」，而在「把 DBA 才看得到的数据库内部状态搬到开发者自己的面板上」。
