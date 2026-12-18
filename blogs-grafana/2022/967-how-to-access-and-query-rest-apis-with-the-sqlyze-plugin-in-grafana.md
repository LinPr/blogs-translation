# 如何在 Grafana 里用 Sqlyze 插件访问并查询 REST API

> 原文标题：How to access and query REST APIs with the Sqlyze plugin in Grafana
> 原文链接：https://grafana.com/blog/how-to-access-and-query-rest-apis-with-the-sqlyze-plugin-in-grafana/
> 发布日期：2022-07-13

---

## 核心要点

- 关键认知：REST API 可以被当成数据库表——用 ODBC 驱动把 HTTP 接口映射成关系型表，再用 SQL 查，Grafana 只看到普通数据源。
- 走通的最小路径共 5 步：装 ODBC 驱动 → 下载数据源的 profile → 拿 API token → 在 Grafana 建 Sqlyze 数据源（填驱动路径、profile 路径、API Key）→ 建 dashboard 写查询。
- 例子用 [CData API Driver](https://www.cdata.com/apidriver/) 连 ClickUp；ClickUp 的数据是层级结构 `Team > Space > Folder > List > Tasks`，刚好适合用模板变量逐层下钻。
- 查询里可以直接注入 Grafana 模板变量：`select Name, CreatorEmail, DateCreated, DueDate, Priority from Tasks t where t.ListId = $list`，把 `$list` 换成用户在 dashboard 上选的那个 List。
- Sqlyze Enterprise 插件不限于关系型库，SQL、NoSQL、文档库、REST API 都能查；它是 Grafana Enterprise 许可下的功能。

## 导读

这篇文章演示了一个反直觉但很实用的组合：把 ClickUp 这类 SaaS 的 REST API 当成 SQL 表，在 Grafana 里做下钻式 dashboard。路径是 CData 的 ODBC API Driver 加 Sqlyze Enterprise 插件，全程不写代码，只填几个路径和一个 token。真正有意思的是第二步：一旦 REST 资源变成表，模板变量、table panel、stat panel 这些 Grafana 原语就全部可用，项目管理数据也就和监控数据用同一套方式呈现了。

---

几个月前，我[写过一篇文章](https://grafana.com/blog/2022/05/18/monitoring-covid-19-virus-levels-in-wastewater-using-grafana-databricks-and-the-sqlyze-plugin/?pg=blog&plcmt=body-txt)，讲怎么在 Grafana 里用 [Sqlyze 数据源插件](https://grafana.com/grafana/plugins/grafana-odbc-datasource/?pg=blog&plcmt=body-txt)去查 [Databricks](https://databricks.com/) 上的 [COVID-19 污水监测数据](https://covid.cdc.gov/covid-data-tracker/#wastewater-surveillance)。

你知道用 Sqlyze Enterprise 插件，还可以访问 REST API（Web 服务）、把它们当成数据库表、并用 SQL 来查吗？你可以用任何喜欢的 ODBC 驱动，而且不局限于关系型数据库——NoSQL 和文档型数据库也能查。

这篇文章里，我会走一遍如何用 [CData api driver](https://www.cdata.com/apidriver/) 去连接生产力/项目管理工具 [ClickUp](https://clickup.com/) 的一些 REST API。

（在这个方案里，另一个可用的项目管理工具选项是 [Jira 的 Enterprise 插件](https://grafana.com/solutions/jira/visualize/?pg=how-to-access-and-query-rest-apis-with-the-sqlyze-plugin-in-grafana&plcmt=in-text)——一个用于规划、跟踪和发布软件的流行工具，[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 许可的用户可以使用。更多信息与上手方式，见 [Jira 插件页面](https://grafana.com/grafana/plugins/grafana-jira-datasource/?pg=how-to-access-and-query-rest-apis-with-the-sqlyze-plugin-in-grafana&plcmt=in-text) 或[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=Jira&pg=blog&plcmt=body-txt)。）

## 开始配置！

**第 1 步：安装驱动**

ODBC 驱动会针对你选择的操作系统/架构提供安装程序。在这个例子里，我拿到了 MacOS 版的 [CData API 驱动](https://www.cdata.com/apidriver/)并完成了安装。

**第 2 步：下载 profile**

CData 为一些数据源提供了预制的「profile」。对于没有预制 profile 的数据源，你可以自己创建。这个例子里我们用 [ClickUp 的 profile](https://www.cdata.com/download/profiles/?id=clickup)。

**第 3 步：拿到你的 [ClickUp API token](https://project-management.relokia.com/help/find-api-key-clickup/)**

**第 4 步：在 Grafana 里新建一个 Sqlyze 数据源，设置 Driver path、profile path 和 API Key**

![在 Grafana 中配置 Sqlyze 数据源的三个路径与 API Key](https://a-us.storyblok.com/f/1022730/82cec679bf/sqlyze2.png/m/filters:format(webp):quality(90)/)

**第 5 步：创建 dashboard 并跑几个查询！**

在 ClickUp 里，数据是层级式的。要做一个展示 ClickUp 任务的 dashboard，层级关系是 `Team > Space > Folder > List > Tasks`。

你可以添加[模板变量](https://grafana.com/docs/grafana/latest/variables/?pg=blog&plcmt=body-txt)，让你选择要查看哪个 Team、哪个 Space 下的任务。

在下面这张图的底部，你能看到在哪里添加一个 Query 类型的模板变量来选择 Teams。然后，你就可以像查一张 SQL 表那样，从 Teams 的 REST API 里查询。（要为 Space、Folder 和 List 创建模板变量，照同样的做法即可。）

![用 Query 类型的模板变量从 Teams REST API 取值](https://a-us.storyblok.com/f/1022730/7d438840d4/sqlyze5.png/m/filters:format(webp):quality(90)/)

回到 dashboard，我们可以逐层选择 Team、Space、Folder 和 List，下钻查看 Tasks。

![逐层选择后下钻到 Tasks](https://a-us.storyblok.com/f/1022730/fed85db71a/sqlyze4.png/m/filters:format(webp):quality(90)/)

现在我们加一个 [table panel](https://grafana.com/docs/grafana/latest/visualizations/table/?pg=blog&plcmt=body-txt)，用 ClickUp 数据源查 Tasks。对于 Tasks 这个 REST API，ListID 是必填的，所以在查询里我们可以把自己的 `list` 变量注进去。

```
select Name, CreatorEmail, DateCreated, DueDate, Priority
from Tasks t where t.ListId = $list
```

跑完查询后，我们就能在 Table panel 里看到任务列表，像这样：

![Table panel 中展示的 ClickUp 任务列表](https://a-us.storyblok.com/f/1022730/d9eb65f6b0/sqlyze1.png/m/filters:format(webp):quality(90)/)

我们还可以加几个 [stat panel](https://grafana.com/docs/grafana/latest/visualizations/stat-panel/?pg=blog&plcmt=body-txt)，分别展示全部任务数、已逾期任务数和高优先级任务数。

![用 stat panel 展示任务总数、逾期数与高优先级数](https://a-us.storyblok.com/f/1022730/9b57b99737/sqlyze6.png/m/filters:format(webp):quality(90)/)

下图是这条链路上各层的分工——REST 的资源在驱动层被映射成表，Grafana 侧只认 SQL：

![CData API Driver 负责把 ClickUp 的 REST 资源暴露成 ODBC 表，Sqlyze 数据源执行 SQL，Grafana 面板把结果当普通查询结果渲染。](/images/posts/grafana/967-how-to-access-and-query-rest-apis-with-the-sqlyze-plugin-in-grafana/01-rest-as-table.svg)

## 就这么简单！

短短几分钟，我们就用 SQL 语法查询了 REST API，并用 Sqlyze Enterprise 插件把 ClickUp 到 Grafana 的集成做出来了。

记住，用 Sqlyze Enterprise 插件，你可以查 SQL、NoSQL、文档库、REST API，以及更多。这次就到这里，后面还会有更多例子！感谢阅读。

*Sqlyze Enterprise 插件面向拥有 Grafana Enterprise 许可的用户。更多信息与上手方式，见* *[Sqlyze 插件页面](https://grafana.com/grafana/plugins/grafana-odbc-datasource/?pg=how-to-access-and-query-rest-apis-with-the-sqlyze-plugin-in-grafana&plcmt=in-text)* *或* *[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=sqlyze&pg=blog&plcmt=body-txt)**。*

> 💡 **译注**：为什么这条路要用「驱动」而不是在 Grafana 里写个 HTTP 数据源？因为把 REST 变成表这件事的核心难点不在发请求，而在**谓词下推**——你在 SQL 里写的 `where t.ListId = $list` 必须被翻译成对应的 query 参数（ClickUp 的 Tasks 接口就要求 ListID），否则驱动只能把整棵资源树拉下来再本地过滤，数据量一大就不可用。预制的 profile 之所以关键，正是因为它预先描述了「哪个资源对应哪张表、哪些字段可以映射成 where 条件」，这层元数据决定了 SQL 能不能被高效翻译。

## 总结

- **把 REST 当表查，前提是有一层会做映射的驱动。** Sqlyze 本身只是 ODBC 到 Grafana 的桥，真正干活的是 CData 的 API Driver 与它针对具体 SaaS 的 profile。
- **profile 决定查询能不能被高效下推。** 有预制 profile 的数据源几乎零配置；没有的话要自己描述资源与字段映射，否则 `where` 条件退化成本地过滤。
- **模板变量是这套方案的价值放大器。** ClickUp 的 `Team > Space > Folder > List > Tasks` 层级天然适配逐层下钻，`$list` 注入查询后，一个 dashboard 就能覆盖所有项目。
- **一旦数据变成表，Grafana 的原语全部可用。** table panel 看明细、stat panel 看总数/逾期/高优先级，不需要为 SaaS 数据另造一套展示方式。
- **注意许可边界。** Sqlyze Enterprise 与 Jira 插件都在 Grafana Enterprise 许可下，Cloud 与 Enterprise 用户可直接用，OSS 用户需要另行确认。
