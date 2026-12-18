# 用全新的 Grafana Enterprise SAP HANA® 数据源插件监控你的产线

> 原文标题：Monitor your production line with the new Grafana Enterprise data source plugin for SAP HANA®
> 原文链接：https://grafana.com/blog/monitor-your-production-line-with-the-new-grafana-enterprise-data-source-plugin-for-sap-hana/
> 发布日期：2021-05-19

---

## 核心要点

- Grafana Enterprise 新增 SAP HANA® 数据源插件，把内存数据库里的监控/性能数据直接拉进 Grafana，与日志、指标放在同一视图里。
- 插件自带智能自动补全查询编辑器，支持模板变量、复杂注解（annotations）、告警阈值、数据源权限等 Enterprise 能力。
- 产线案例的主线是四步：配数据源 → 用 SQL 抽变量做多级联动 → 查询画产量/温度曲线 → 用 annotations 把操作日志叠到曲线上定位根因。
- 变量联动靠 SQL 里的 `WHERE "country" IN (${Country})` 实现，时间范围裁剪靠宏 `$__timeFilter`。
- 根因定位的关键不是指标本身：把 operations 表作为 annotation 源叠上去后，才发现问题恰好出现在更换原料之后。

## 导读

这篇回答的是「分析型数据库里的数据，能不能不搬走就直接用于可观测性」。作者的答案是能：SAP HANA® 插件让 Grafana 直接对 HANA 跑 SQL，于是产量、传感器温度、操作日志这些原本困在数仓/数据湖里的数据，和 Prometheus、Loki 的指标日志共享同一个面板和时间轴。读完你会拿到一条可复用的排查路径——从变量定义多级过滤，到用 annotation 把「人做了什么」和「指标怎么变了」对齐，这套方法不依赖 SAP HANA®，换成任何 SQL 数据源都成立。

---

> *本文已更新，以反映 SAP HANA® 数据源插件在 Grafana Cloud 用户中可用性的变化。*

大家好！我是 Solutions Engineering 团队的 Abdelkrim，和我一起的是 Enterprise Plugin 团队的 Sriram。我们俩都是今年二月加入 Grafana Labs 的，现在已经有不少故事可以分享。

我带着大数据与分析的背景来到 Grafana Labs，见过很多公司把监控和性能数据存进各种各样的分析平台（数据湖、数据仓库、云上等等）。遗憾的是，这些分析平台往往与可观测性平台彼此隔离，数据用不上。所以当 Sriram 在内部 Slack 里贴出他为 [SAP HANA®](https://grafana.com/grafana/plugins/grafana-saphana-datasource/?pg=blog&plcmt=body-txt) 写的新 Grafana Enterprise 数据源插件时，我特别兴奋。（*SAP HANA® 是 SAP SE 或其关联公司在德国及其他若干国家的商标或注册商标。*）

SAP HANA® 是一个高性能的内存数据库，专为分析高速事务而设计。凡是需要在海量数据集上做到近乎零查询延迟的场景，它都能胜任。这类实时查询需求，恰好也是 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 的甜点区。

有了 SAP HANA® 数据源插件，你可以在 Grafana 里把 SAP HANA® 的数据和其他所有数据源并排可视化，也能在上下文里查看日志与指标数据。又一个数据孤岛被打破，所有数据汇入单一视图！

这个插件包含内置查询编辑器，并支持变量、复杂注解、设置告警阈值、访问控制与权限等。下面看看我们如何用它来监控一座工厂的产量与质量！

## 配置

配置 SAP HANA® 插件简单直接。首先，从我们的[插件页面](https://grafana.com/grafana/plugins?type=datasource&enterprise=1&pg=monitor-your-production-line-with-the-new-grafana-enterprise-data-source-plugin-for-sap-hana&plcmt=in-text)下载并安装插件。

装好插件后，进入 **Configuration > Data sources > Add data source**，把 SAP HANA® 配置为数据源。选择 SAP HANA®，填入服务器地址、认证凭据，以及你想查询的 schema。SAP HANA® 的 schema 相当于传统 DBMS 里的数据库。你也可以切到 `Permissions` 标签页启用[数据源权限](https://grafana.com/docs/grafana/latest/enterprise/datasource_permissions/?pg=blog&plcmt=body-txt)——这是 Enterprise 特性，用来控制谁能查询该数据源。数据源到这里就绪，可以查询了。

## 添加变量

在我们的场景里，我们要监控分布在多个国家、多座工厂里的多台机器的质量与产能。一旦发现质量问题，厂长需要不断切片切块来定位根因。所以我们先把这些维度抽成模板[变量](https://grafana.com/docs/grafana/latest/variables/?pg=blog&plcmt=body-txt)。

做法就是写出从 SAP HANA® 取数的 SQL 查询。我们需要在「国家/城市/工厂」与「机器」之间建立层级关系：如果选了法国，城市变量里就只该出现法国城市。为此我们在查询里加上 `WHERE "country" IN (${Country})`。

## 查询与宏

现在可以取数据了。我们来可视化机器的产能。产能定义为生产出的零件总数，无论这些零件是否通过了质检。为此我们写下面这条 SQL 查询。查询编辑器是带智能自动补全的编辑器，允许你把数据格式化为 table 或 time series。

注意看 dashboard 的动态过滤：定义变量，并在 SQL 查询里引用它们。我们还在 `timestamp` 列上用了宏 `$__timeFilter`，把分析范围聚焦到 dashboard 上选中的时间段。

> 💡 **译注**：`$__timeFilter` 是 Grafana 的 SQL 宏，渲染时会展开成 `"timestamp" BETWEEN '…' AND '…'` 这样的条件，时间范围取自 dashboard 右上角的时间选择器。它的价值在于让「查询下推」成立——不是把所有数据拉回 Grafana 再过滤，而是在 HANA 里就裁掉无关时间片，对动辄上亿行的内存表差别是「秒级出图」和「超时」。同理，`${Country}` 这类模板变量是文本替换，所以变量值一定要由变量查询从数据库里取，不要允许用户手工输入，否则就是一条注入通道。

整个取数链路的走向如下图：

![SAP HANA® 插件的取数链路：面板上的变量与时间范围在插件里被拼进 SQL，由 HANA 在库内裁掉无关时间片，只有结果集回到 Grafana。](/images/posts/grafana/661-monitor-your-production-line-with-the-new-grafana-enterprise-data-source-plugin-for-sap-hana/01-query-path.svg)

从结果看，有些机器相比其他机器表现吃力。我们再加入一些来自传感器的时序数据，看看发生了什么。现在执行另一条查询，取出机器传感器的温度值及其时间戳。为了展示这些数据，我们把 SQL 编辑器切到 time series 格式。哇！有两台机器的温度明显高过其他机器。但到底是什么触发了这个变化？

## 注解来救场

SAP HANA® 插件支持[注解（annotations）](https://grafana.com/docs/grafana/latest/dashboards/annotations/?pg=blog&plcmt=body-txt)。它会在任意图表上叠加可视化标记，用来把 SAP HANA® 里的事件（例如维护活动）与其他数据源的时序指标（例如传感器数据）在时间上关联起来。把这张表作为 annotations 源加进去，我们就得到了极有洞察力的上下文数据。

幸运的是，机器操作员执行的所有操作都记录在 SAP HANA® 的另一张表里，叫 operations。启用这个 annotation 源后，我们发现：问题恰好从我们给部分机器更换原料之后开始发生。找到原因了！

为了将来能主动发现这类情况，我们可以为 SAP HANA® 的图表设置告警，例如某台机器的平均温度超过某个阈值时触发。

![温度曲线来自 sensor 表，竖线标记来自 operations 表；两条查询汇入同一面板、共享同一时间范围，才看得出「换料」这个动作与温度异常的先后关系。](/images/posts/grafana/661-monitor-your-production-line-with-the-new-grafana-enterprise-data-source-plugin-for-sap-hana/02-annotation-correlation.svg)

## 了解更多

想进一步了解 SAP HANA® 数据源插件（拥有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账户或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 许可的用户可用），可以看 [SAP HANA® 解决方案页](https://grafana.com/solutions/sap-hana/visualize/?pg=blog&plcmt=body-txt)，或者[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=SAPHANA&pg=blog&plcmt=body-txt)。

欢迎在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=monitor-your-production-line-with-the-new-grafana-enterprise-data-source-plugin-for-sap-hana&plcmt=in-text) 上告诉我们你对这个新插件的看法。我们很想知道你用它搭出了什么场景。

如果你想开发下一个插件，或者帮助我们的客户用好它，Grafana Labs [各个方向都在招人](https://grafana.com/about/careers/open-positions/?pg=monitor-your-production-line-with-the-new-grafana-enterprise-data-source-plugin-for-sap-hana&plcmt=in-text)！这篇博客本身就是个证明：在 Grafana Labs 你可以很快产生影响力——Sriram 和我才入职三个月。 :)

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——*[*现在注册即可获得 Grafana Cloud Pro 的 14 天免费试用*](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt&cta=SAPHANA)*，包含不限量的指标、日志、链路和用户，长期保留，并可访问一个 Enterprise 插件。*

## 总结

- **插件的真正卖点是打破孤岛**：SAP HANA® 里的数据往往已经在，缺的只是把它和指标、日志放进同一时间轴的手段；插件没搬数据，只换了查询入口。
- **多级变量是可用性的分水岭**：`WHERE … IN (${Country})` 这类联动让一张 dashboard 服务全球多工厂，否则每座工厂都要复制一份面板。
- **时间过滤必须下推**：`$__timeFilter` 决定查询在 HANA 侧裁时间片，忘掉它就意味着把全表拉回浏览器再筛。
- **annotation 是排障的低成本高回报手段**：把操作日志、发布记录、维护窗口做成注解源，往往比再加一个指标面板更快定位「什么时候变的」。
- **注意可用范围**：这是 Enterprise 插件，仅对 Grafana Cloud 账户或 Grafana Enterprise 许可用户开放。
- 一句话：这篇的方法论与 SAP 无关——任何有 SQL 接口的系统，都可以按「变量联动 + 时间下推 + 注解对齐」三步接进 Grafana。
